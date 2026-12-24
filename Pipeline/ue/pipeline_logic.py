# -*- coding: utf-8 -*-
"""Pure (non-unreal) logic for CBJQ UE5.9 asset/material import pipeline.

Kept import-free of `unreal` so it can be unit-tested with standard Python.
"""
from collections import Counter
import hashlib
import json
import os
import re

SCHEMA_VERSION = 1
GENERATED_ROOT = '/Game/CBJQ/Generated'
MASTER_DIR = GENERATED_ROOT + '/Materials'

# Split translucent eye-shadow decals from opaque eyeballs instead of trying to
# switch BlendMode on a MaterialInstanceConstant.
MASTER_PARAMS = {
    'M_CBJQ_Skin': {
        'textures': {'DiffuseColor', 'NormalMap', 'Ramp_skin'},
        'scalars': {'Roughness', 'Specular', 'SubsurfaceStrength', 'RimLightIntensity',
                    'RimLightRange', 'NormalStrength', 'RampStrength'},
        'vectors': {'BaseColorTint', 'SubsurfaceColor', 'ShadowTint', 'RimTint'},
    },
    'M_CBJQ_Character': {
        'textures': {'DiffuseColor', 'NormalMap', 'RoughnessMap', 'MetallicMap', 'AOMap'},
        'scalars': {'Roughness', 'Metallic', 'Specular', 'NormalStrength'},
        'vectors': {'BaseColorTint'},
    },
    'M_CBJQ_Hair': {
        'textures': {'BaseColor', 'NormalMap'},
        'scalars': {'Roughness', 'Anisotropy', 'Specular', 'NormalStrength'},
        'vectors': {'BaseColorTint'},
    },
    'M_CBJQ_Eye': {
        'textures': {'DiffuseColor', 'NormalMap'},
        'scalars': {'Roughness', 'Specular', 'NormalStrength'},
        'vectors': {'BaseColorTint'},
    },
    'M_CBJQ_FaceDecal': {
        'textures': {'DiffuseColor'},
        'scalars': {'Opacity'},
        'vectors': {'BaseColorTint'},
    },
    'M_CBJQ_WorldOpaque': {
        'textures': {'DiffuseColor', 'NormalMap', 'RoughnessMap'},
        'scalars': {'Roughness', 'Metallic', 'Specular', 'NormalStrength'},
        'vectors': {'BaseColorTint'},
    },
    'M_CBJQ_WorldMasked': {
        'textures': {'DiffuseColor', 'NormalMap', 'RoughnessMap'},
        'scalars': {'Roughness', 'Metallic', 'Specular', 'NormalStrength', 'OpacityMask'},
        'vectors': {'BaseColorTint'},
    },
}

# Canonical slot -> candidate master parameter names (ordered by preference).
SLOT_TO_MASTER_PARAM = {
    'DiffuseColor': ('DiffuseColor', 'BaseColor'),
    'Albedo': ('DiffuseColor', 'BaseColor'),
    'BaseColor': ('BaseColor', 'DiffuseColor'),
    'SkinColor': ('DiffuseColor', 'BaseColor', 'BaseColorTint'),
    'Normal': ('NormalMap',),
    'NormalMap': ('NormalMap',),
    'Roughness': ('Roughness', 'RoughnessMap'),
    'Smoothness': ('Roughness', 'RoughnessMap'),
    'RoughnessMap': ('RoughnessMap',),
    'Metallic': ('Metallic',),
    'Metal': ('Metallic',),
    'MetallicMap': ('MetallicMap',),
    'Specular': ('Specular',),
    'Spec': ('Specular',),
    'AO': ('AOMap',),
    'AoMap': ('AOMap',),
    'Occlusion': ('AOMap',),
    'Opacity': ('Opacity', 'OpacityMask'),
    'Alpha': ('Opacity', 'OpacityMask'),
    'OpacityMask': ('OpacityMask', 'Opacity'),
    'NormalStrength': ('NormalStrength',),
    'SSS': ('SubsurfaceStrength',),
    'SubsurfaceStrength': ('SubsurfaceStrength',),
    'SubsurfaceColor': ('SubsurfaceColor',),
    'Anisotropy': ('Anisotropy',),
}

TEXTURE_KINDS = {'color', 'normal', 'mask', 'linear'}


class ManifestError(ValueError):
    """Raised when package_manifest.json violates schema v1."""


def _norm(name):
    return re.sub(r'[^a-z0-9]', '', str(name or '').lower())


def resolve_master_name(master, material=None):
    """Resolve user-facing master name/alias (including combined eye name)."""
    material = material or {}
    m = str(master or material.get('master') or '').strip()
    aliases = {
        'skin': 'M_CBJQ_Skin', 'character': 'M_CBJQ_Character', 'body': 'M_CBJQ_Character',
        'hair': 'M_CBJQ_Hair', 'eye': 'M_CBJQ_Eye', 'face_decal': 'M_CBJQ_FaceDecal',
        'facedecal': 'M_CBJQ_FaceDecal', 'world_opaque': 'M_CBJQ_WorldOpaque',
        'opaque': 'M_CBJQ_WorldOpaque', 'world_masked': 'M_CBJQ_WorldMasked',
        'masked': 'M_CBJQ_WorldMasked',
    }
    if m in MASTER_PARAMS:
        return m
    if m == 'M_CBJQ_EyeAndFaceDecal':
        blend = str(material.get('blendMode') or material.get('blend') or '').lower()
        return 'M_CBJQ_FaceDecal' if ('trans' in blend or material.get('isEyeShadow')) else 'M_CBJQ_Eye'
    low = m.lower().replace('-', '_')
    if low in aliases:
        return aliases[low]
    # Fall back on family hints from MaterialPipeline metadata.
    prof = str(material.get('profile') or material.get('family') or material.get('category') or '').lower()
    blob = (m + ' ' + prof).lower()
    if 'skin' in blob:
        return 'M_CBJQ_Skin'
    if 'hair' in blob:
        return 'M_CBJQ_Hair'
    if 'eye' in blob and ('shadow' in blob or 'decal' in blob or 'overlay' in blob):
        return 'M_CBJQ_FaceDecal'
    if 'eye' in blob:
        return 'M_CBJQ_Eye'
    if 'mask' in blob or material.get('masked'):
        return 'M_CBJQ_WorldMasked'
    return 'M_CBJQ_WorldOpaque' if 'world' in blob or 'pbr' in blob else 'M_CBJQ_Character'


def _semantic_candidates(original, category):
    n = _norm(original)
    if category == 'textures':
        if 'normal' in n and 'strength' not in n:
            return ['NormalMap']
        if 'rough' in n or 'smooth' in n:
            return ['RoughnessMap']
        if 'metal' in n:
            return ['MetallicMap']
        if n in ('ao', 'aomap', 'ambientocclusion') or 'occlusion' in n:
            return ['AOMap']
        if 'ramp' in n:
            return ['Ramp_skin'] if 'skin' in n or 'ramp' in n else []
        if 'subsurface' in n or 'sss' in n:
            return []
        if any(k in n for k in ('diffuse', 'albedo', 'basecolor', 'skincolor', 'color', 'map')):
            return ['DiffuseColor', 'BaseColor']
    elif category == 'scalars':
        if 'smooth' in n or 'rough' in n:
            return ['Roughness']
        if 'normal' in n and 'strength' in n:
            return ['NormalStrength']
        if 'metal' in n:
            return ['Metallic']
        if 'spec' in n:
            return ['Specular']
        if 'opacity' in n or n == 'alpha':
            return ['Opacity', 'OpacityMask']
        if n in ('sss', 'subsurface', 'subsurfacestrength'):
            return ['SubsurfaceStrength']
    elif category == 'vectors':
        if 'subsurface' in n or 'sss' in n:
            return ['SubsurfaceColor']
        if 'shadow' in n:
            return ['ShadowTint']
        if any(k in n for k in ('tint', 'color', 'basecolor', 'diffuse')):
            return ['BaseColorTint', 'SubsurfaceColor']
    return []


def _allowed(master_name, category):
    return MASTER_PARAMS[resolve_master_name(master_name)][category]


def map_material_parameters(master_name, params, category, param_map=None):
    """Map a category dict ('textures'|'scalars'|'vectors') to master parameters.

    Priority: explicit param_map -> exact master parameter name ->
    SLOT_TO_MASTER_PARAM -> semantic alias rules -> unmapped.

    Returns {'mapped': {masterParam: value}, 'details': [...], 'unmapped': {orig: value}}.
    """
    master = resolve_master_name(master_name)
    allowed = MASTER_PARAMS[master][category]
    explicit = param_map or {}
    out = {'mapped': {}, 'details': [], 'unmapped': {}}
    for original, raw_value in (params or {}).items():
        value = unwrap_param_value(raw_value)
        target = None
        rule = None
        # 1. Explicit per-call / manifest override.
        cand = explicit.get(original)
        if cand is None:
            for k, v in explicit.items():
                if _norm(k) == _norm(original):
                    cand = v
                    break
        if cand and str(cand) in allowed:
            target, rule = str(cand), 'explicit'
        # 2. Exact parameter name (case-insensitive as fallback).
        if target is None and original in allowed:
            target, rule = original, 'exact'
        if target is None:
            for name in allowed:
                if _norm(name) == _norm(original):
                    target, rule = name, 'exact_ci'
                    break
        # 3. SLOT_TO_MASTER_PARAM table.
        if target is None:
            table = SLOT_TO_MASTER_PARAM.get(original)
            if table is None:
                for k, v in SLOT_TO_MASTER_PARAM.items():
                    if _norm(k) == _norm(original):
                        table = v
                        break
            for c in (table or ()):  # candidate list
                if c in allowed:
                    target, rule = c, 'slot_table'
                    break
        # 4. Semantic alias.
        if target is None:
            for c in _semantic_candidates(original, category):
                if c in allowed:
                    target, rule = c, 'semantic_alias'
                    break
        if target is None:
            out['unmapped'][original] = value
            continue
        transform = None
        mapped_value = value
        if category == 'scalars' and _norm(original) == 'smoothness' and target == 'Roughness':
            mapped_value = 1.0 - float(value)
            transform = '1-smoothness'
        out['mapped'][target] = mapped_value
        out['details'].append({'source': original, 'target': target, 'rule': rule,
                              **({'transform': transform} if transform else {})})
    return out


def unwrap_param_value(value):
    if isinstance(value, dict):
        for key in ('ParameterValue', 'value', 'Value', 'assetPath', 'path'):
            if key in value:
                return unwrap_param_value(value[key])
    return value


def texture_ref_keys(ref):
    """Candidate lookup keys for a texture reference from MaterialPipeline JSON."""
    ref = unwrap_param_value(ref)
    if ref is None:
        return []
    s = str(ref).strip()
    if not s or s == 'None':
        return []
    clean = s.split('.')[0] if "'" not in s else s
    short_pkg = clean.rsplit('/', 1)[-1]
    short_obj = s.split('.')[-1].strip("'\"")
    keys = []
    for k in (s, s.strip("'\""), clean, short_pkg, short_obj):
        if k and k not in keys:
            keys.append(k)
    return keys


def merge_parent_layers(layers):
    """Merge MaterialPipeline layers (index 0 = child) root->child; child wins."""
    merged = {k: {} for k in ('scalars', 'textures', 'vectors', 'staticSwitches', 'basePropertyOverrides')}
    cats = [('scalars', 'scalarParameterValues'), ('textures', 'textureParameterValues'),
            ('vectors', 'vectorParameterValues'), ('staticSwitches', 'staticSwitchParameters')]
    for layer in reversed(list(layers or [])):
        if not isinstance(layer, dict):
            continue
        for dst, src in cats:
            vals = layer.get(src) if src in layer else layer.get(dst)
            if isinstance(vals, dict):
                merged[dst].update(vals)
        bov = layer.get('basePropertyOverrides')
        if isinstance(bov, dict):
            merged['basePropertyOverrides'].update(bov)
    return merged


def extract_material_values(mat_entry):
    """Return (textures, scalars, vectors, baseOverrides) from manifest material."""
    if isinstance(mat_entry.get('resolved'), dict):
        r = mat_entry['resolved']
        return (r.get('textures') or {}, r.get('scalars') or {}, r.get('vectors') or {},
                r.get('basePropertyOverrides') or {})
    if isinstance(mat_entry.get('layers'), list):
        r = merge_parent_layers(mat_entry['layers'])
        return r['textures'], r['scalars'], r['vectors'], r['basePropertyOverrides']
    t = mat_entry.get('textures') or mat_entry.get('maps') or {}
    s = mat_entry.get('scalars') or {}
    v = mat_entry.get('vectors') or {}
    b = mat_entry.get('basePropertyOverrides') or {}
    return t, s, v, b


def _canonical_family(entry):
    skind = str(entry.get('skeletonKind') or entry.get('skeleton_kind') or '').lower()
    if entry.get('isFace') or skind in ('face', 'face44', 'facial', 'head'):
        return 'face'
    return 'body'


def skeleton_group_key(entry_or_bones):
    """Stable grouping key: face vs body never share, identical bone hash shares."""
    if isinstance(entry_or_bones, (list, tuple)):
        entry = {'boneNames': list(entry_or_bones)}
    else:
        entry = dict(entry_or_bones or {})
    family = _canonical_family(entry)
    explicit_hash = entry.get('skeletonHash') or entry.get('bonesHash')
    bones = entry.get('boneNames') or entry.get('bones')
    if explicit_hash:
        digest = str(explicit_hash)
    elif isinstance(bones, list) and bones:
        digest = hashlib.sha256('\n'.join(str(b) for b in bones).encode('utf-8')).hexdigest()
    elif entry.get('skeletonGroup'):
        digest = 'group:' + str(entry['skeletonGroup'])
    elif entry.get('skeleton'):
        digest = 'skel:' + str(entry['skeleton'])
    else:
        digest = 'mesh:' + str(entry.get('name') or id(entry))
    return '%s|%s' % (family, digest)


def resolve_source_material_index(slot_name, slot_index, mesh_entry, num_materials):
    """Resolve imported material slot -> manifest material index.

    Priority: slotMaterialIndexes[slot_index] -> exact material/slot name ->
    Slot_<n>/trailing integer with strict bounds.
    """
    arr = mesh_entry.get('slotMaterialIndexes')
    n = int(num_materials)
    if n <= 0:
        raise ValueError('num_materials must be > 0')
    if arr is not None:
        if not arr or slot_index < 0 or slot_index >= len(arr):
            raise ValueError('slot_index %r out of range for slotMaterialIndexes (len=%d)' % (slot_index, len(arr or [])))
        orig = int(arr[slot_index])
        if not 0 <= orig < n:
            raise ValueError('slotMaterialIndexes maps to out-of-range material %d' % orig)
        return orig
    name = str(slot_name or '')
    mat_names = [str(x.get('name')) if isinstance(x, dict) else str(x) for x in (mesh_entry.get('materials') or [])]
    slot_names = [str(x) for x in (mesh_entry.get('slotNames') or mesh_entry.get('slotInterfaces') or [])]
    for i, s in enumerate(mat_names):
        if name and name == s:
            return i
    for i, s in enumerate(slot_names):
        short = s.rsplit('.', 1)[-1]
        if name and (name == s or name == short):
            return i
    m = re.search(r'(\d+)\s*$', name)
    if m:
        k = int(m.group(1))
        if 0 <= k < n:
            return k
        raise ValueError('slot %r trailing index %d out of range [0,%d)' % (name, k, n))
    if slot_index < n and not mat_names and not slot_names:
        return slot_index
    raise ValueError('cannot map slot %r (position %r) to %d materials' % (name, slot_index, n))


def safe_asset_name(name):
    s = re.sub(r'[^A-Za-z0-9_]', '_', str(name or '').strip())
    s = s.strip('_') or 'Asset'
    return s if not s[0].isdigit() else 'A_' + s


def validate_manifest(manifest):
    """Validate package_manifest schema v1; raises ManifestError on problems."""
    errs = []
    if not isinstance(manifest, dict):
        raise ManifestError('manifest root must be a JSON object')
    ver = manifest.get('schemaVersion', manifest.get('version'))
    if ver != SCHEMA_VERSION:
        errs.append('schemaVersion/version must be %d (got %r)' % (SCHEMA_VERSION, ver))
    collections = {}
    for key in ('textures', 'materials', 'meshes', 'animations'):
        val = manifest.get(key, [])
        if not isinstance(val, list):
            errs.append('%s must be a list' % key)
            val = []
        collections[key] = val
    if not any(collections.values()):
        errs.append('manifest must contain at least one non-empty asset list')
    for key, items in collections.items():
        seen = set()
        for i, item in enumerate(items):
            tag = '%s[%d]' % (key, i)
            if not isinstance(item, dict):
                errs.append(tag + ' must be an object')
                continue
            name = item.get('name')
            if not isinstance(name, str) or not name.strip():
                errs.append(tag + '.name must be a non-empty string')
            elif name in seen:
                errs.append('%s duplicate name %r' % (key, name))
            seen.add(name)
            if key != 'materials' and not (item.get('source') or item.get('file')):
                errs.append(tag + ' requires source (or file) path')
            if key == 'materials' and not (item.get('master') or item.get('profile') or item.get('family') or item.get('category')):
                errs.append(tag + ' requires master (or profile/family/category hint)')
            if key == 'textures' and item.get('kind', 'color') not in TEXTURE_KINDS:
                errs.append('%s.kind must be one of %s' % (tag, sorted(TEXTURE_KINDS)))
            if key == 'meshes' and item.get('slotMaterialIndexes') is not None:
                smi = item['slotMaterialIndexes']
                if not isinstance(smi, list) or not all(isinstance(x, int) and not isinstance(x, bool) for x in smi):
                    errs.append(tag + '.slotMaterialIndexes must be a list of integers')
    if errs:
        raise ManifestError('; '.join(errs))
    return True


def update_default_engine_ini(text, map_path='/Game/Maps/L_Dev_Lookdev'):
    """Update GameDefaultMap and EditorStartupMap in GameMapsSettings section."""
    lines = (text or '').splitlines()
    section = '[/Script/EngineSettings.GameMapsSettings]'
    sec_idx = next((i for i, l in enumerate(lines) if l.strip().lower() == section.lower()), None)
    if sec_idx is None:
        if lines and lines[-1].strip():
            lines.append('')
        lines.append(section)
        sec_idx = len(lines) - 1
    end = len(lines)
    for i in range(sec_idx + 1, len(lines)):
        if lines[i].strip().startswith('[') and lines[i].strip().endswith(']'):
            end = i
            break
    wanted = {'gamedefaultmap': 'GameDefaultMap', 'editorstartupmap': 'EditorStartupMap'}
    found = set()
    for i in range(sec_idx + 1, end):
        s = lines[i].strip()
        if not s or s.startswith(';') or s.startswith('#') or '=' not in s:
            continue
        k = s.split('=', 1)[0].strip().lower()
        if k in wanted:
            lines[i] = '%s=%s' % (wanted[k], map_path)
            found.add(k)
    insert = sec_idx + 1
    for k, prop in wanted.items():
        if k not in found:
            lines.insert(insert, '%s=%s' % (prop, map_path))
            insert += 1
            end += 1
    return '\n'.join(lines) + '\n'


def summarize_report(report):
    """Fill ok flag and summary counts consistently; errors non-empty => ok=False."""
    errors = report.get('errors') or []
    report['errors'] = errors
    report['ok'] = len(errors) == 0
    unmapped = report.get('unmapped_parameters') or {}
    top = sorted(unmapped.items(), key=lambda kv: (-kv[1], kv[0]))[:20]
    report['unmapped_top'] = [{'parameter': k, 'count': v} for k, v in top]
    report['unmapped_total'] = sum(unmapped.values())
    return report


def merge_unmapped_counter(counter, mapping_result):
    for key in mapping_result['unmapped']:
        counter[key] += 1


def read_json(path):
    with open(path, 'r', encoding='utf-8-sig') as f:
        return json.load(f)


def write_json_atomic(path, obj):
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp.%d' % os.getpid()
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
    return path
