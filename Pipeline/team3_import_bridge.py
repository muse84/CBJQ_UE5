"""Team3 (girl001/002/007) offline plan builder and report summarizer.

Runs in normal system Python (uses PIL for MaterialMap channel analysis).
"""
import json
import os
import re
import sys
from PIL import Image, ImageChops, ImageStat

ROOT = r'G:\CBJQ_UE5'
GEN = os.path.join(ROOT, 'Generated')
EVID = os.path.join(ROOT, 'Evidence', 'team3_import')
PLAN_DIR = os.path.join(GEN, 'import_plan')
PLAN_PATH = os.path.join(PLAN_DIR, 'team3_plan.json')
MANIFEST_PATH = os.path.join(GEN, 'characters_team3', 'manifest.json')
TEXMAP_PATH = os.path.join(GEN, 'material_textures', 'textures_map.json')
MASTER_DIR = '/Game/CBJQ/Generated/Materials'
TEX_DEST = '/Game/CBJQ/Operators/Textures'
MI_DEST = '/Game/CBJQ/Operators/Materials'


def load_json(p):
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def norm_pkg(p):
    if not p:
        return ''
    p = p.replace('\\', '/').split('.')[0] if '.' in p.rsplit('/', 1)[-1] else p.replace('\\', '/')
    if p.startswith('Game/Content/'):
        p = '/' + p[len('Game/Content'):]
    elif p.startswith('Game/'):
        p = '/' + p[len('Game/'):]
    elif not p.startswith('/'):
        p = '/' + p
    return p.rstrip('/')


def clean_name(s):
    return re.sub(r'[^A-Za-z0-9_]', '_', s)


def is_gray_material_map(png_path):
    im = Image.open(png_path).convert('RGB').resize((128, 128))
    r, g, b = im.split()
    drg = sum(ImageStat.Stat(ImageChops.difference(r, g)).mean) / 1.0
    dgb = sum(ImageStat.Stat(ImageChops.difference(g, b)).mean) / 1.0
    drb = sum(ImageStat.Stat(ImageChops.difference(r, b)).mean) / 1.0
    mx = max(drg, dgb, drb)
    return mx < 3.0, {'rgDiff': round(drg, 3), 'gbDiff': round(dgb, 3), 'rbDiff': round(drb, 3)}


def collect_mi_jsons():
    out = {}
    for base in ('materials_team3', 'materials_weapons'):
        for root, _, files in os.walk(os.path.join(GEN, base)):
            for fn in files:
                if not fn.lower().endswith('.json'):
                    continue
                try:
                    d = load_json(os.path.join(root, fn))
                except Exception:
                    continue
                if isinstance(d, dict) and 'resolved' in d and 'instanceName' in d:
                    key = norm_pkg(d.get('sourcePackage') or d.get('instancePackage') or d['instanceName'])
                    out[key] = d
                    out['NAME:' + d['instanceName']] = d
    return out


def classify_slot(is_face, slot_name, mi_path):
    s = (slot_name + ' ' + (mi_path or '')).lower()
    if is_face:
        if 'eye01_shadow' in s or ('shadow' in s and 'eye' in s):
            return 'M_CBJQ_FaceDecal', 'face eye shadow decal rule'
        if 'eye' in s:
            return 'M_CBJQ_Eye', 'face eye non-shadow rule'
        if 'face' in s:
            return 'M_CBJQ_Skin', 'face non-eye rule'
        return 'M_CBJQ_Skin', 'fallback face slot default skin'
    if 'face' in s and 'cloth' not in s and 'cloth' not in s:
        return 'M_CBJQ_Skin', 'body slot explicit face rule'
    if 'hair' in s:
        return 'M_CBJQ_Hair', 'body slot hair rule'
    if 'eye01_shadow' in s:
        return 'M_CBJQ_FaceDecal', 'body eye01_shadow rule'
    return 'M_CBJQ_Character', 'body character/clothing default rule'


MASTER_PARAMS = {
    'M_CBJQ_Skin': {
        'tex': ['DiffuseColor', 'NormalMap', 'Ramp_skin'],
        'scalar': ['Roughness', 'Specular', 'SubsurfaceStrength', 'RimLightIntensity', 'RimLightRange', 'NormalStrength', 'RampStrength'],
        'vec': ['BaseColorTint', 'SubsurfaceColor', 'ShadowTint', 'RimTint'],
    },
    'M_CBJQ_Character': {
        'tex': ['DiffuseColor', 'NormalMap', 'RoughnessMap', 'MetallicMap', 'AOMap'],
        'scalar': ['Roughness', 'Metallic', 'Specular', 'NormalStrength'],
        'vec': ['BaseColorTint'],
    },
    'M_CBJQ_Hair': {
        'tex': ['BaseColor', 'NormalMap'],
        'scalar': ['Roughness', 'Specular', 'NormalStrength'],
        'vec': ['BaseColorTint'],
    },
    'M_CBJQ_Eye': {
        'tex': ['DiffuseColor', 'NormalMap'],
        'scalar': ['Roughness', 'Specular', 'NormalStrength'],
        'vec': ['BaseColorTint'],
    },
    'M_CBJQ_FaceDecal': {
        'tex': ['DiffuseColor'],
        'scalar': ['Roughness', 'Specular', 'Opacity'],
        'vec': ['BaseColorTint'],
    },
}


def build_plan():
    os.makedirs(PLAN_DIR, exist_ok=True)
    os.makedirs(EVID, exist_ok=True)
    m = load_json(MANIFEST_PATH)
    mi_by_key = collect_mi_jsons()
    tm = load_json(TEXMAP_PATH)
    tex_by_pkg = {}
    for t in tm['textures']:
        if t.get('ok') and t.get('file') and os.path.exists(t['file']):
            tex_by_pkg[norm_pkg(t['package'])] = t

    materials = {}   # norm instance path -> material plan entry
    needed_tex = {}  # norm pkg -> texture plan entry
    missing_tex = []

    def reg_tex(src_pkg, role):
        np = norm_pkg(src_pkg)
        if np not in tex_by_pkg:
            missing_tex.append({'package': src_pkg, 'role': role})
            return None
        if np not in needed_tex:
            t = tex_by_pkg[np]
            name = clean_name(t['leaf'])
            needed_tex[np] = {
                'package': np, 'leaf': t['leaf'], 'assetName': name,
                'uePath': TEX_DEST + '/' + name, 'png': t['file'],
                'srgb': True, 'compression': 'TC_DEFAULT', 'roles': [],
            }
        entry = needed_tex[np]
        if role not in entry['roles']:
            entry['roles'].append(role)
        if role == 'NormalMap':
            entry['srgb'] = False
            entry['compression'] = 'TC_NORMALMAP'
        elif role == 'RoughnessMap':
            entry['srgb'] = False
            entry['compression'] = 'TC_MASKS'
        elif role == 'Ramp_skin':
            entry['srgb'] = True
            entry['compression'] = 'TC_DEFAULT'
        return entry['uePath']

    def plan_material(mi_path, master, slot_ctx):
        key = norm_pkg(mi_path)
        src = mi_by_key.get(key) or mi_by_key.get('NAME:' + key.rsplit('/', 1)[-1])
        if src is None:
            raise RuntimeError('MI json not found for ' + mi_path)
        ikey = norm_pkg(src.get('sourcePackage')) or key
        if ikey in materials:
            return materials[ikey]
        inst = src['instanceName']
        res = src.get('resolved', {})
        st = res.get('textures', {}) or {}
        ss = res.get('scalars', {}) or {}
        sv = res.get('vectors', {}) or {}
        allowed = MASTER_PARAMS[master]
        tex_params, scalar_params, vec_params, unmapped, assumptions = {}, {}, {}, [], []
        notes = []

        for pname, val in st.items():
            target = None
            role = None
            if master == 'M_CBJQ_Skin':
                if pname in ('DiffuseColor', 'NormalMap'):
                    target, role = pname, pname
                elif pname == 'Ramp' and val and norm_pkg(val).endswith('/Ramp_skin'):
                    target, role = 'Ramp_skin', 'Ramp_skin'
                elif pname == 'Ramp':
                    unmapped.append({'param': pname, 'reason': 'ramp_leaf_not_Ramp_skin', 'value': val})
                    continue
            elif master == 'M_CBJQ_Character':
                if pname in ('DiffuseColor', 'NormalMap'):
                    target, role = pname, pname
                elif pname == 'MaterialMap':
                    np = norm_pkg(val)
                    if np in tex_by_pkg:
                        gray, diff = is_gray_material_map(tex_by_pkg[np]['file'])
                        notes.append({'materialMapChannelCheck': np, 'grayscale': gray, **diff})
                        if gray:
                            target, role = 'RoughnessMap', 'RoughnessMap'
                        else:
                            unmapped.append({'param': pname, 'reason': 'packedMaterialMap_unverified_channels', 'channelDiff': diff})
                            continue
                    else:
                        unmapped.append({'param': pname, 'reason': 'packedMaterialMap_texture_png_missing'})
                        continue
            elif master == 'M_CBJQ_Hair':
                if pname == 'DiffuseColor':
                    target, role = 'BaseColor', 'BaseColor'
                elif pname == 'NormalMap':
                    target, role = 'NormalMap', 'NormalMap'
            elif master in ('M_CBJQ_Eye', 'M_CBJQ_FaceDecal'):
                if pname == 'DiffuseColor':
                    target, role = 'DiffuseColor', 'DiffuseColor'
                elif pname == 'NormalMap' and master == 'M_CBJQ_Eye':
                    target, role = 'NormalMap', 'NormalMap'
            if target:
                ue_tex = reg_tex(val, role)
                if ue_tex:
                    tex_params[target] = {'path': ue_tex, 'source': val, 'role': role}
                else:
                    unmapped.append({'param': pname, 'reason': 'texture_png_not_in_export_map', 'value': val})
            elif target is None and not (master == 'M_CBJQ_Character' and pname == 'MaterialMap'):
                unmapped.append({'param': pname, 'reason': 'texture_not_supported_by_' + master})

        for pname, val in ss.items():
            if pname in allowed['scalar']:
                if pname in ('Roughness', 'Metallic', 'Specular', 'Opacity', 'NormalStrength') and not (0.0 <= float(val) <= 1.0):
                    unmapped.append({'param': pname, 'reason': 'value_outside_0_1_kept_default', 'value': val})
                else:
                    scalar_params[pname] = float(val)
            else:
                reason = 'scalar_not_in_master_parameters'
                if pname == 'RoughnessScale':
                    reason = 'RoughnessScale_not_exact_Roughness_and_master_multiplies_map_by_scalar'
                unmapped.append({'param': pname, 'reason': reason, 'value': val})
        if master == 'M_CBJQ_FaceDecal':
            if 'Opacity' not in scalar_params:
                op = ss.get('OpacityScale', 0.5)
                scalar_params['Opacity'] = float(op)
                assumptions.append('Opacity sourced from OpacityScale' if 'OpacityScale' in ss else 'Opacity fallback 0.5 assumption')
            if 'OpacityScale' in ss and 'OpacityScale' not in [u['param'] for u in unmapped]:
                unmapped.append({'param': 'OpacityScale', 'reason': 'consumed_into_Opacity', 'value': ss['OpacityScale']})
        if master == 'M_CBJQ_Character' and 'Roughness' not in scalar_params:
            unmapped.append({'param': 'Roughness', 'reason': 'source_has_no_exact_Roughness_scalar_master_default_0.55_kept'})

        for pname, val in sv.items():
            if pname in allowed['vec']:
                vec_params[pname] = [float(val.get('R', 1)), float(val.get('G', 1)), float(val.get('B', 1)), float(val.get('A', 1))]
            else:
                unmapped.append({'param': pname, 'reason': 'vector_not_supported_by_' + master})

        entry = {
            'key': ikey, 'instanceName': inst, 'assetName': 'MI_' + clean_name(inst),
            'uePath': MI_DEST + '/MI_' + clean_name(inst), 'master': master,
            'masterPath': MASTER_DIR + '/' + master, 'parentMaterialSource': src.get('parentMaterial'),
            'textures': tex_params, 'scalars': scalar_params, 'vectors': vec_params,
            'unmapped': unmapped, 'assumptions': assumptions, 'notes': notes, 'contexts': [slot_ctx],
        }
        materials[ikey] = entry
        return entry

    groups_out = []
    for g in m['groups']:
        gn = g['group']
        by_type = {}
        for a in g['assets']:
            by_type.setdefault(a.get('type'), []).append(a)
        gdir = os.path.join(GEN, 'characters_team3', gn)
        weapon_glb = None
        for root, _, files in os.walk(gdir):
            for fn in files:
                if fn.endswith('_weapon_static_ref.glb'):
                    weapon_glb = os.path.join(root, fn)
        wp_mi = 'wp04a_a001a_inst' if gn == 'girl001' else 'wp01a_a001a_inst'
        wp_json = mi_by_key.get('NAME:' + wp_mi)
        wp_mat = plan_material(norm_pkg(wp_json['sourcePackage']), 'M_CBJQ_Character', gn + '_weapon')

        def abs_glb(p):
            return p if os.path.isabs(p) else os.path.abspath(os.path.join(os.path.dirname(MANIFEST_PATH), p))

        ginfo = {
            'group': gn,
            'bodyGlb': abs_glb(by_type['body_mesh'][0]['file']),
            'faceGlb': abs_glb(by_type['face_mesh'][0]['file']),
            'bodyAnimGlb': abs_glb(by_type['anim_body'][0]['file']),
            'faceAnimGlb': abs_glb(by_type['anim_face'][0]['file']),
            'bodyClips': [{'clip_name': c['clip_name'], 'duration_s': c.get('duration_s')} for c in by_type['anim_body'][0]['clips']],
            'faceClips': [{'clip_name': c['clip_name'], 'duration_s': c.get('duration_s')} for c in by_type['anim_face'][0]['clips']],
            'weaponGlb': weapon_glb, 'weaponMaterialPath': wp_mat['uePath'],
            'bodySlots': [], 'faceSlots': [],
        }
        for is_face, atype, outk in ((False, 'body_mesh', 'bodySlots'), (True, 'face_mesh', 'faceSlots')):
            for s in by_type[atype][0].get('material_slots', []):
                sn = s['slot_name']
                mip = s.get('material_instance_path') or ''
                master, reason = classify_slot(is_face, sn, mip)
                mat = plan_material(mip, master, gn + ':' + atype + ':' + sn)
                ginfo[outk].append({
                    'slot_name': sn, 'material_instance_path': mip, 'miKey': mat['key'],
                    'miUePath': mat['uePath'], 'master': master, 'classifyReason': reason,
                })
        groups_out.append(ginfo)

    plan = {
        'ok': True, 'groups': groups_out,
        'materials': list(materials.values()),
        'textures': list(needed_tex.values()),
        'missingTextures': missing_tex,
        'textureDest': TEX_DEST, 'materialDest': MI_DEST,
    }
    with open(PLAN_PATH, 'w', encoding='utf-8') as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)
    summary = {
        'plan': PLAN_PATH, 'materialCount': len(plan['materials']), 'textureCount': len(plan['textures']),
        'missingTextures': missing_tex,
        'mastersUsed': {mname: sum(1 for x in plan['materials'] if x['master'] == mname)
                        for mname in MASTER_PARAMS},
        'materialMapGrayscaleNotes': [n for x in plan['materials'] for n in x['notes'] if 'materialMapChannelCheck' in n][:6],
        'unmappedTotal': sum(len(x['unmapped']) for x in plan['materials']),
    }
    with open(os.path.join(EVID, 'bridge_plan_summary.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def write_readme():
    rp = os.path.join(EVID, 'report.json')
    r = load_json(rp) if os.path.exists(rp) else load_json(os.path.join(ROOT, 'Evidence', 'team3_import_result.json'))
    lines = ['# Team3 正式导入结果摘要', '',
             '- 总体结果 ok: **%s**' % r.get('ok'),
             '- 错误数: %d' % len(r.get('errors', [])),
             '- 报告 JSON: `G:/CBJQ_UE5/Evidence/team3_import/report.json`', '',
             '## 各组资产与验证', '']
    for gn, g in (r.get('groups') or {}).items():
        lines.append('### %s' % gn)
        for k in ('bodyMesh', 'bodySkeleton', 'faceMesh', 'faceSkeleton', 'weaponStaticMesh'):
            lines.append('- %s: `%s`' % (k, g.get(k)))
        bm = g.get('materialBinding', {})
        lines.append('- 材质绑定: body %s 槽 (%s), face %s 槽 (%s)' % (
            bm.get('bodyBoundCount'), bm.get('bodyBindingMethod'), bm.get('faceBoundCount'), bm.get('faceBindingMethod')))
        an = g.get('animations', {})
        lines.append('- 动作: body %s/%s 全部指向正片骨骼=%s；face %s/%s 全部指向正片骨骼=%s' % (
            an.get('bodyImported'), an.get('bodyExpected'), an.get('bodyAllCanonicalSkeleton'),
            an.get('faceImported'), an.get('faceExpected'), an.get('faceAllCanonicalSkeleton')))
        lines.append('- 动作非静态采样: %s' % json.dumps(g.get('poseSampling'), ensure_ascii=False))
        lines.append('- 时长校验最大误差: %s s' % g.get('maxDurationDelta'))
        lines.append('')
    lines += ['## 清理验证', '',
              '- `_ProbeImport` 目录仍存在: %s' % r.get('probeDirectoryStillExists'),
              '- 临时 staging 目录仍存在: %s' % r.get('stagingDirectoryStillExists'),
              '- 贴图导入数 / 材质实例数: %s / %s' % (r.get('texturesImported'), r.get('materialsCreated')),
              '- 未映射参数仅记录在 unmapped（不支持的原自定义参数），未硬塞母材质。', '']
    with open(os.path.join(EVID, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print('README written')


if __name__ == '__main__':
    if '--readme' in sys.argv:
        write_readme()
    else:
        build_plan()
