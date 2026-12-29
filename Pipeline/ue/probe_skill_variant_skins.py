# -*- coding: utf-8 -*-
"""Probe the 26 skin variant skeletons vs their owning unit body skeleton (order-sensitive).

For every outfit/skin variant under /Game/CBJQ/Characters/<girl>/Skins/<variant>/Meshes/<variant>_Body
(read its Skeleton asset) compare the ordered bone name list against the owning unit's Body skeleton
(the skeleton used by the unit's skill AnimMontages). Also emits a reachability matrix for the
r.CBJQ.Unit / r.CBJQ.Skin (and -CBJQUnit / -CBJQSkin) entry points.

Run inside UnrealEditor-Cmd:
  Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/probe_skill_variant_skins.py -ReportName m6/skill_anim_variants/run_ue_probe_variants.json -NullRHI
Writes Evidence/m6/skill_anim_variants/{variant_skeleton_probe.json, variant_skeleton_probe.md}.
"""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_variants')
os.makedirs(OUT_DIR, exist_ok=True)
REPORT_PATH = os.path.join(OUT_DIR, 'variant_skeleton_probe.json')
MD_PATH = os.path.join(OUT_DIR, 'variant_skeleton_probe.md')

GIRLS = ['girl001', 'girl002', 'girl007', 'girl020']

# Outfit table mirror (CBJQCharacterUnit.cpp Outfits): (skinId, variant, owning unit)
OUTFITS = {
    'girl001': [
        ('skin01102', 'girl001_02', 'girl001'), ('skin01103', 'girl001_03', 'girl001'),
        ('skin01201', 'girl001a', 'girl001a'), ('skin01202', 'girl001a_02', 'girl001a'), ('skin01203', 'girl001a_03', 'girl001a'),
        ('skin01301', 'girl001b', 'girl001b'), ('skin01302', 'girl001b_02', 'girl001b'),
    ],
    'girl002': [
        ('skin02102', 'girl002_02', 'girl002'), ('skin02103', 'girl002_03', 'girl002'), ('skin02104', 'girl002_04', 'girl002'),
        ('skin02201', 'girl002a', 'girl002a'), ('skin02202', 'girl002a_02', 'girl002a'), ('skin02203', 'girl002a_03', 'girl002a'), ('skin02204', 'girl002a_04', 'girl002a'),
        ('skin02301', 'girl002b', 'girl002b'), ('skin02302', 'girl002b_02', 'girl002b'), ('skin02303', 'girl002b_03', 'girl002b'),
    ],
    'girl007': [
        ('skin07201', 'girl007a', 'girl007a'), ('skin07202', 'girl007a_02', 'girl007a'), ('skin07203', 'girl007a_04', 'girl007a'), ('skin07204', 'girl007a_05', 'girl007a'),
    ],
    'girl020': [
        ('skin20102', 'girl020_02', 'girl020'), ('skin20103', 'girl020_03', 'girl020'), ('skin20104', 'girl020_04', 'girl020'),
        ('skin20201', 'girl020a', 'girl020a'), ('skin20202', 'girl020a_02', 'girl020a'),
    ],
}

# FCBJQCharacterSkin::Entries() as of HEAD 187229b (A.2 will add the 5 girl020 entries).
ENTRIES_BEFORE = [
    ('girl001', 'skin01102', 'girl001_02'), ('girl001', 'skin01103', 'girl001_03'),
    ('girl001', 'skin01201', 'girl001a'), ('girl001', 'skin01202', 'girl001a_02'), ('girl001', 'skin01203', 'girl001a_03'),
    ('girl001', 'skin01301', 'girl001b'), ('girl001', 'skin01302', 'girl001b_02'),
    ('girl002', 'skin02102', 'girl002_02'), ('girl002', 'skin02103', 'girl002_03'), ('girl002', 'skin02104', 'girl002_04'),
    ('girl002', 'skin02201', 'girl002a'), ('girl002', 'skin02202', 'girl002a_02'), ('girl002', 'skin02203', 'girl002a_03'), ('girl002', 'skin02204', 'girl002a_04'),
    ('girl002', 'skin02301', 'girl002b'), ('girl002', 'skin02302', 'girl002b_02'), ('girl002', 'skin02303', 'girl002b_03'),
    ('girl007', 'skin07201', 'girl007a'), ('girl007', 'skin07202', 'girl007a_02'), ('girl007', 'skin07203', 'girl007a_04'), ('girl007', 'skin07204', 'girl007a_05'),
]


def unit_skeleton_path(unit):
    g = unit[:7]
    if unit == g:
        if g == 'girl001':
            return '/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary_Skeleton'
        return '/Game/CBJQ/Operators/%s/Meshes/%s_Body_Skeleton' % (g, g)
    return '/Game/CBJQ/Characters/%s/Skins/%s/Meshes/%s_Body_Skeleton' % (g, unit, unit)


def variant_mesh_path(girl, variant):
    return '/Game/CBJQ/Characters/%s/Skins/%s/Meshes/%s_Body' % (girl, variant, variant)


def bone_names(skel):
    if skel is None:
        return None
    try:
        pose = skel.get_reference_pose()
        names = pose.get_bone_names()
        return [str(n) for n in names]
    except Exception:
        return None


def compare(mesh_bones, anim_bones):
    if mesh_bones is None or anim_bones is None:
        return {'sameOrder': False, 'sameSet': False, 'matched': 0, 'meshTotal': len(mesh_bones or []), 'animTotal': len(anim_bones or [])}
    aset = set(anim_bones)
    mset = set(mesh_bones)
    matched = sum(1 for b in mesh_bones if b in aset)
    same_order = (len(mesh_bones) == len(anim_bones)) and all(a == b for a, b in zip(mesh_bones, anim_bones))
    same_set = (len(mesh_bones) == len(anim_bones)) and (mset == aset)
    missing = [b for b in anim_bones if b not in mset]
    extra = [b for b in mesh_bones if b not in aset]
    first_diff = None
    if not same_order:
        for i in range(min(len(mesh_bones), len(anim_bones))):
            if mesh_bones[i] != anim_bones[i]:
                first_diff = {'index': i, 'mesh': mesh_bones[i], 'anim': anim_bones[i]}
                break
    return {'sameOrder': same_order, 'sameSet': same_set, 'matched': matched,
            'meshTotal': len(mesh_bones), 'animTotal': len(anim_bones),
            'missingCount': len(missing), 'extraCount': len(extra),
            'missingSample': missing[:8], 'extraSample': extra[:8], 'firstDiff': first_diff}


def outfit_reachable(unit, variant, mod):
    """CBJQCharacterUnit: -CBJQUnit=<unit> + -CBJQSkin=<skinId|variant|index>. Returns list of tokens."""
    g = unit[:7]
    tokens = [variant]
    for sg, sid, var, ow in [(a, b, c, d) for gg in GIRLS for (a, b, c, d) in [(x[0], x[1], x[2], x[2]) for x in []]]:
        pass
    # find skin id for this variant inside the unit's outfits
    for gg in GIRLS:
        for sid, var, ow in OUTFITS[gg]:
            if ow == unit and var == variant:
                tokens.append(sid)
    return sorted(set(tokens))


def main():
    out = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [],
           'units': {}, 'variants': {}, 'summary': {}}
    rep = unreal.EditorAssetLibrary
    unit_skels = {}
    unit_bones = {}
    for g in GIRLS:
        for sid, var, unit in OUTFITS[g]:
            if unit in unit_bones:
                continue
            p = unit_skeleton_path(unit)
            sk = unreal.load_asset(p) if rep.does_asset_exist(p) else None
            b = bone_names(sk)
            unit_skels[unit] = {'path': p, 'exists': sk is not None, 'boneCount': len(b) if b else 0}
            unit_bones[unit] = b
            if not b:
                out['errors'].append('unit skeleton bones unavailable: %s (%s)' % (unit, p))
    out['units'] = unit_skels

    entries_after = list(ENTRIES_BEFORE) + [
        ('girl020', 'skin20102', 'girl020_02'), ('girl020', 'skin20103', 'girl020_03'), ('girl020', 'skin20104', 'girl020_04'),
        ('girl020', 'skin20201', 'girl020a'), ('girl020', 'skin20202', 'girl020a_02'),
    ]
    ent_before_keys = set((g, v) for g, s, v in ENTRIES_BEFORE)
    ent_after_keys = set((g, v) for g, s, v in entries_after)

    summary = {'total': 0, 'sameOrder': 0, 'mismatch': 0, 'unitVariants': 0, 'outfitVariants': 0,
               'skinEntryBeforeMissing': [], 'skinEntryAfterMissing': []}
    for g in GIRLS:
        for sid, var, unit in OUTFITS[g]:
            summary['total'] += 1
            is_unit_variant = (var == unit)
            summary['unitVariants' if is_unit_variant else 'outfitVariants'] += 1
            mp = variant_mesh_path(g, var)
            mesh = unreal.load_asset(mp) if rep.does_asset_exist(mp) else None
            vskel = None
            if mesh is not None:
                try:
                    vskel = mesh.get_editor_property('skeleton')
                except Exception:
                    vskel = None
            vb = bone_names(vskel)
            cmp = compare(vb, unit_bones.get(unit))
            vskel_path = vskel.get_path_name() if vskel else None
            if vb is None:
                out['errors'].append('variant skeleton bones unavailable: %s %s (mesh=%s)' % (g, var, mp))
            # reachability
            unit_tokens = outfit_reachable(unit, var, None)
            can_unit_skin = bool(unit_tokens)
            in_entries_before = (g, var) in ent_before_keys
            in_entries_after = (g, var) in ent_after_keys
            # r.CBJQ.Skin without unit: token resolves variant in entry table; unit resolved from outfit
            if not in_entries_before:
                summary['skinEntryBeforeMissing'].append({'girl': g, 'variant': var, 'unit': unit, 'skinId': sid})
            if not in_entries_after:
                summary['skinEntryAfterMissing'].append({'girl': g, 'variant': var, 'unit': unit, 'skinId': sid})
            out['variants']['%s/%s' % (g, var)] = {
                'girl': g, 'variant': var, 'owningUnit': unit, 'skinId': sid, 'isUnitVariant': is_unit_variant,
                'mesh': mp, 'meshLoaded': mesh is not None, 'skeleton': vskel_path,
                'unitSkeleton': unit_skeleton_path(unit), 'compare': cmp,
                'reachable': {
                    'unitPlusSkinTokens': unit_tokens,
                    'viaUnitSkin': can_unit_skin,
                    'viaSkinEntriesBefore': in_entries_before,
                    'viaSkinEntriesAfter': in_entries_after,
                },
            }
            if cmp['sameOrder'] and cmp['sameSet']:
                summary['sameOrder'] += 1
            else:
                summary['mismatch'] += 1
    out['summary'] = summary
    out['ok'] = bool(not out['errors'])
    out['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')

    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    L = []
    L.append('# Skill variant skeleton probe (26 skin variants vs owning unit body skeleton)')
    L.append('')
    L.append('- generated: %s' % out['finished'])
    L.append('- total=%d sameOrder+sameSet=%d mismatch=%d (unit variants=%d, non-unit outfit variants=%d)' % (
        summary['total'], summary['sameOrder'], summary['mismatch'], summary['unitVariants'], summary['outfitVariants']))
    L.append('- Skin entries before A.2 missing: %s' % ', '.join('%s/%s(%s)' % (x['girl'], x['variant'], x['skinId']) for x in summary['skinEntryBeforeMissing']))
    L.append('- Skin entries after A.2 missing: %s' % (', '.join('%s/%s' % (x['girl'], x['variant']) for x in summary['skinEntryAfterMissing']) or 'none'))
    L.append('')
    for g in GIRLS:
        L.append('## %s' % g)
        L.append('| variant | owning unit | skinId | bones | sameOrder | sameSet | matched/total | first diff | via Unit+Skin | via Skin entries (before -> after) |')
        L.append('|---|---|---|---|---|---|---|---|---|---|')
        for sid, var, unit in OUTFITS[g]:
            rec = out['variants']['%s/%s' % (g, var)]
            c = rec['compare']
            fd = c.get('firstDiff')
            fds = ('#%d mesh=%s anim=%s' % (fd['index'], fd['mesh'], fd['anim'])) if fd else '-'
            L.append('| %s | %s | %s | %d | %s | %s | %d/%d | %s | %s | %s -> %s |' % (
                var, unit, sid, c['meshTotal'], 'Y' if c['sameOrder'] else 'N', 'Y' if c['sameSet'] else 'N',
                c['matched'], max(c['meshTotal'], c['animTotal']), fds,
                'Y' if rec['reachable']['viaUnitSkin'] else 'N',
                'Y' if rec['reachable']['viaSkinEntriesBefore'] else 'N',
                'Y' if rec['reachable']['viaSkinEntriesAfter'] else 'N'))
        L.append('')
    with open(MD_PATH, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))
    unreal.log('CBJQ_SKILL_VARIANT_PROBE done same=%d mismatch=%d' % (summary['sameOrder'], summary['mismatch']))


try:
    main()
except Exception:
    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump({'ok': False, 'errors': [traceback.format_exc()]}, f, indent=1)
finally:
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
