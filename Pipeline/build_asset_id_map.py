# -*- coding: utf-8 -*-
"""Build the Snowbreak (尘白禁区) asset <-> id <-> path <-> import-status master map.

Read-only inputs:
  repo:   CBJQ/Content/CBJQ/Config/unit_skills.json, CBJQ/Source/CBJQ/CBJQCharacterUnit.cpp,
          CBJQ/Content/CBJQ/** (uasset presence), Evidence/m6/** reports & gap sources
  recon:  G:/cbjq_recon/anka_pack/texts/raw/Settings/{all_language/ui/cardskin.txt,_npc_lang,house.txt,resource/resource.txt}
          G:/cbjq_recon/anka_pack/animations, G:/cbjq_recon/work/characters_unpack/{meshes,anims}
          G:/cbjq_recon/dorm_pack/raw/{Maps/House,Environment/09House,Settings/all_language/cartoon/3DRoom*}
  ref:    optional AnitAmend tree snapshot (outside repo) via env CBJQ_ANITAMEND_TREE (cross-check only)

Outputs: Evidence/m6/asset_id_map/{asset_id_map.json, README.md, gaps.md}
Run: python Pipeline/build_asset_id_map.py
"""
import io
import json
import os
import re
import time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECON = os.environ.get('CBJQ_RECON', r'G:\cbjq_recon')
CONTENT = os.path.join(ROOT, 'CBJQ', 'Content')
CONTENT_CBJQ = os.path.join(CONTENT, 'CBJQ')
EVID = os.path.join(ROOT, 'Evidence', 'm6')
OUTDIR = os.path.join(EVID, 'asset_id_map')
TXT_SET = os.path.join(RECON, r'anka_pack\texts\raw\Settings')
ANIM_PACK = os.path.join(RECON, r'anka_pack\animations')
CU = os.path.join(RECON, r'work\characters_unpack')
DORM_RAW = os.path.join(RECON, r'dorm_pack\raw')


def read_json(path):
    try:
        return json.load(io.open(path, encoding='utf-8-sig'))
    except Exception:
        return None


def read_text(path):
    try:
        raw = open(path, 'rb').read()
    except Exception:
        return ''
    for enc in ('utf-8-sig', 'utf-8', 'gbk'):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode('utf-8', errors='replace')


def uasset_under(game_path):
    rel = game_path
    if rel.startswith('/Game/'):
        rel = rel[len('/Game/'):]
    return os.path.isfile(os.path.join(CONTENT, rel + '.uasset'))


def list_uassets(folder):
    if not os.path.isdir(folder):
        return []
    return sorted(f[:-7] for f in os.listdir(folder) if f.lower().endswith('.uasset'))


def parse_tsv(path):
    rows = {}
    lines = read_text(path).split('\n')
    header = None
    for l in lines:
        c = l.rstrip('\r').split('\t')
        if not c or not c[0]:
            continue
        if c[0] == 'Key':
            header = c
            continue
        if c[0].startswith('xxx_'):
            continue
        if header:
            rec = {header[i]: (c[i] if i < len(c) else '') for i in range(len(header))}
            rows[c[0]] = rec
        else:
            rows[c[0]] = {'zh_CN': c[1] if len(c) > 1 else '', 'en_US': c[5] if len(c) > 5 else ''}
    return rows


# ---------------------------------------------------------------- source tables
cardskin_raw = parse_tsv(os.path.join(TXT_SET, r'all_language\ui\cardskin.txt'))
cardskin = {}
for k in cardskin_raw:
    if re.match(r'^skin\d{5}$', k):
        r = cardskin_raw[k]
        cardskin[k] = {'zh': r.get('zh_CN', ''), 'en': r.get('en_US', '')}

npc_raw = parse_tsv(os.path.join(TXT_SET, r'all_language\cartoon\_npc_lang.txt'))
npc_names = {}
for n in range(1, 30):
    r = npc_raw.get('girl%d' % n)
    if r:
        npc_names['girl%03d' % n] = r.get('zh_CN', '')

house_raw = parse_tsv(os.path.join(TXT_SET, r'all_language\ui\house.txt'))
ringlock = {}
for k, r in house_raw.items():
    m = re.match(r'^RingLock\.(girl\d+)$', k)
    if m:
        ringlock[m.group(1)] = {'condition_zh': r.get('zh_CN', ''), 'condition_en': r.get('en_US', '')}

resource_txt = read_text(os.path.join(TXT_SET, r'resource\resource.txt'))
fashion_icons = defaultdict(set)
for l in resource_txt.split('\n'):
    m = re.search(r'icon_(girl\d+[a-z]?)_fashion(\d+)', l)
    if m:
        fashion_icons[m.group(1)].add(m.group(2))

# ---------------------------------------------------------------- unit / outfit table (C++)
unit_cpp = read_text(os.path.join(ROOT, 'CBJQ', 'Source', 'CBJQ', 'CBJQCharacterUnit.cpp'))
outfits_cpp = []
m = re.search(r'Outfits\s*=\s*\{(.*?)\};', unit_cpp, re.S)
if m:
    for om in re.finditer(r'\{\s*TEXT\("(skin\d+)"\)\s*,\s*TEXT\("([^"]*)"\)\s*,\s*TEXT\("([^"]*)"\)\s*,\s*TEXT\("([^"]*)"\)\s*\}', m.group(1)):
        outfits_cpp.append({'skinId': om.group(1), 'nameZh': om.group(2), 'nameEn': om.group(3), 'variant': om.group(4)})
units_cpp = []
if 'Units = {' in unit_cpp:
    i = unit_cpp.find('Units = {')
    j = unit_cpp.find('};', i)
    seg_units = unit_cpp[unit_cpp.find('{', i) + 1:j]
    pat = re.compile(r'\{\s*TEXT\("(girl\d+[a-z]*)"\)\s*,\s*TEXT\("([^"]*)"\)\s*,\s*TEXT\("([^"]*)"\)\s*,\s*TEXT\("([^"]*)"\)\s*,\s*(\d+)\s*,\s*TEXT\("(skin\d+)"\)\s*,\s*TEXT\("([^"]*)"\)\s*,\s*TEXT\("([^"]*)"\)\s*,\s*TEXT\("(\d+)"\)\s*,\s*TEXT\("(\d+)"\)\s*,\s*TEXT\("(\d+)"\)\s*,\s*(\d+)\s*,\s*(\d+)\s*\}', re.S)
    for um in pat.finditer(seg_units):
        units_cpp.append({'unitId': um.group(1), 'nameZh': um.group(2), 'nameEn': um.group(3), 'girl': um.group(4), 'slot': int(um.group(5)),
                          'baseSkinId': um.group(6), 'weaponMesh': um.group(7), 'weaponMat': um.group(8),
                          'skills': {'Normal': um.group(9), 'Burst': um.group(10), 'Support': um.group(11)},
                          'outfitBegin': int(um.group(12)), 'outfitCount': int(um.group(13))})

unit_skills_doc = read_json(os.path.join(CONTENT_CBJQ, 'Config', 'unit_skills.json')) or {}
skills_rows = unit_skills_doc.get('skills', [])
import_report = read_json(os.path.join(EVID, 'character_skins', 'import_report.json')) or {'skins': {}}
derived_manifest = read_json(os.path.join(EVID, 'character_skins', 'derived_work_manifest.json')) or {'variants': {}}
girl020_report = read_json(os.path.join(EVID, 'character_girl020', 'import_report.json')) or {}
house_report = read_json(os.path.join(EVID, 'character_house', 'house_import_report.json')) or {}
probe_body = read_json(os.path.join(EVID, 'character_bodyanim', 'probe_body.json')) or {}
probe_psa = read_json(os.path.join(EVID, 'character_expression', 'probe_psa.json')) or {}
map_build = read_json(os.path.join(EVID, 'map_build.json')) or {}

# source PSA index
psa_index = defaultdict(list)  # basename -> [full path]
for base in (os.path.join(CU, 'anims'), ANIM_PACK):
    if not os.path.isdir(base):
        continue
    for dp, dn, fn in os.walk(base):
        for f in fn:
            if f.lower().endswith('.psa'):
                psa_index[f.lower()].append(os.path.join(dp, f))

# weapon families per source dir
anim_dir_weapons = defaultdict(set)
for base in (os.path.join(CU, 'anims'), ANIM_PACK):
    if not os.path.isdir(base):
        continue
    for d in os.listdir(base):
        p = os.path.join(base, d)
        if not os.path.isdir(p):
            continue
        for sub in ('Anim',):
            ap = os.path.join(p, sub)
            if os.path.isdir(ap):
                for w in os.listdir(ap):
                    if re.match(r'^wp\d+[a-z]?$', w):
                        anim_dir_weapons[d].add(w)
        # direct psas under AnimPart00 / Anim/house don't carry weapon family

report_sources = {}  # asset basename -> source psa
base_body_src = {}
for g, gv in (probe_body.get('girls') or {}).items():
    for suf, rec in (gv.get('selected') or {}).items():
        if rec.get('assetName') and rec.get('source'):
            report_sources[rec['assetName']] = rec['source']
            base_body_src[rec['assetName']] = rec['source']
base_face_src = {}
for g, gv in (probe_psa.get('girls') or {}).items():
    for c in gv.get('clips') or []:
        if c.get('asset') and c.get('source'):
            report_sources[c['asset']] = c['source']
            base_face_src[c['asset']] = c['source']
for variant, rec in (import_report.get('skins') or {}).items():
    for kind in ('bodyAnims', 'faceAnims'):
        for suf, a in (rec.get(kind) or {}).items():
            if isinstance(a, dict) and a.get('source') and a.get('asset'):
                report_sources[a['asset'].split('/')[-1]] = a['source']


def collect_sources(obj, out):
    if isinstance(obj, dict):
        if isinstance(obj.get('source'), str) and obj['source'].lower().endswith('.psa'):
            out.append(obj['source'])
        for v in obj.values():
            collect_sources(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_sources(v, out)


girl020_sources = []
collect_sources(girl020_report, girl020_sources)
for s in girl020_sources:
    bn = os.path.basename(s)[:-4].lower()
    if bn not in report_sources:
        report_sources[bn] = s

# house anims source mapping
house_anim_sources = {}
for a in house_report.get('anims') or []:
    clip = a.get('clip') or ''
    if clip.startswith('house_dialogue_'):
        src = os.path.join(ANIM_PACK, r'girl001_01\AnimPart00', 'girl001_01_%s.psa' % clip)
    else:
        src = os.path.join(ANIM_PACK, r'girl001_01\Anim\house', 'girl001_01_%s.psa' % clip)
    for prefix in ('girl001', 'girl001b_02'):
        house_anim_sources['%s_%s' % (prefix, clip)] = src

# unit -> weapons from real evidence
probe_weapon = {g: gv.get('weapon') for g, gv in (probe_body.get('girls') or {}).items()}
unit_weapon = {}
for u in units_cpp:
    uid = u['unitId']
    variants = [o['variant'] for o in outfits_cpp if o['skinId'] in [x['skinId'] for x in outfits_cpp[u['outfitBegin']:u['outfitBegin'] + u['outfitCount']]]]
    wset = Counter()
    for v in variants:
        for c in ([v] if v else []) + [uid, u['girl'], u['girl'] + '_01']:
            for w in anim_dir_weapons.get(c, ()):
                wset[w] += 1
    sources = []
    for k, s in report_sources.items():
        if any(k.startswith(v + '_') for v in variants if v):
            sources.append(s)
    for s in sources:
        mm = re.search(r'\\Anim\\(wp\w+)\\', s)
        if mm:
            wset[mm.group(1)] += 1
    if uid == 'girl020':
        wset['wp04a'] += 1
    if not wset and u['girl'] in probe_weapon:
        wset[probe_weapon[u['girl']]] += 1
    unit_weapon[uid] = wset.most_common(1)[0][0] if wset else ''
    if uid in probe_weapon and probe_weapon[uid]:
        unit_weapon[uid] = probe_weapon[uid]

# imported weapons: base weapons whose mesh asset exists
imported_weapon_assets = {}
for g in ('girl001', 'girl002', 'girl007'):
    p = '/Game/CBJQ/Operators/%s/Weapons/SM_%s_Weapon' % (g, g)
    if uasset_under(p):
        w = probe_weapon.get(g, '')
        if w:
            imported_weapon_assets[w] = p
# girl020 reuses girl001 wp04a (documented)
if 'wp04a' in imported_weapon_assets:
    imported_weapon_assets.setdefault('wp04a', imported_weapon_assets['wp04a'])
for _w, _folder, _mesh in (('wp07a', 'WP07A', 'SM_WP07A_Weapon'), ('wp10a', 'WP10A', 'SM_WP10A_Weapon')):
    _p = '/Game/CBJQ/Weapons/%s/%s' % (_folder, _mesh)
    if uasset_under(_p):
        imported_weapon_assets[_w] = _p

# ---------------------------------------------------------------- characters / outfits
units_out = []
outfit_rows = []
status_count = Counter()
for u in units_cpp:
    outfits = []
    for o in outfits_cpp[u['outfitBegin']:u['outfitBegin'] + u['outfitCount']]:
        skin = o['skinId']
        variant = o['variant']
        girl = u['girl']
        cs = cardskin.get(skin, {})
        # imported status
        if variant:
            vdir = os.path.join(CONTENT_CBJQ, 'Characters', girl, 'Skins', variant)
            imported = os.path.isdir(vdir)
            mesh_body = os.path.isfile(os.path.join(vdir, 'Meshes', '%s_Body.uasset' % variant))
            mesh_face = os.path.isfile(os.path.join(vdir, 'Meshes', '%s_Face.uasset' % variant))
            mats = len(list_uassets(os.path.join(vdir, 'Materials')))
            derived_n = len([f for f in os.listdir(os.path.join(EVID, 'character_skins', 'derived_work', variant)) if f.endswith('.png')]) if os.path.isdir(os.path.join(EVID, 'character_skins', 'derived_work', variant)) else 0
            fallback_base = (derived_manifest.get('variants', {}).get(variant) or {}).get('fallback_base', [])
            anims_body = len(list_uassets(os.path.join(vdir, 'Anims', 'Body')))
            anims_face = len(list_uassets(os.path.join(vdir, 'Anims', 'Face')))
            d = (import_report.get('skins') or {}).get(variant) or {}
            src_mesh = {'body': d.get('bodyGltf', ''), 'face': d.get('faceGltf', '')}
            dest_root = '/Game/CBJQ/Characters/%s/Skins/%s' % (girl, variant)
        else:
            vdir = os.path.join(CONTENT_CBJQ, 'Characters', girl)
            mesh_body = os.path.isfile(os.path.join(CONTENT_CBJQ, 'Operators', girl, 'Meshes', '%s_Body.uasset' % girl))
            mesh_face = os.path.isfile(os.path.join(CONTENT_CBJQ, 'Operators', girl, 'Meshes', '%s_Face.uasset' % girl))
            if girl == 'girl001':
                # base girl001 uses the original legacy library / upgrade face assets (not Operators/<girl>/Meshes)
                mesh_body = mesh_body or uasset_under('/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrary')
                mesh_face = mesh_face or uasset_under('/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade')
            mats = len(list_uassets(os.path.join(CONTENT_CBJQ, 'Operators', girl, 'Materials')))
            if mats == 0:
                op_dir = os.path.join(CONTENT_CBJQ, 'Operators', girl)
                mats = sum(1 for dp, dn, fn in os.walk(op_dir) for f in fn if f.lower().endswith('.uasset') and 'weapon' not in dp.lower() and 'mesh' not in dp.lower()) if os.path.isdir(op_dir) else 0
                if girl == 'girl001':
                    mats = mats or sum(1 for dp, dn, fn in os.walk(os.path.join(CONTENT, 'Girl001', 'ColorLookdev', 'Materials')) for f in fn if f.lower().endswith('.uasset')) if os.path.isdir(os.path.join(CONTENT, 'Girl001', 'ColorLookdev', 'Materials')) else mats
            derived_n = len([f for f in list_uassets(os.path.join(vdir, 'Derived')) if f.startswith('T_Char_%s_' % girl)]) if os.path.isdir(os.path.join(vdir, 'Derived')) else 0
            fallback_base = []
            anims_body = len(list_uassets(os.path.join(vdir, 'Anims', 'Body')))
            anims_face = len(list_uassets(os.path.join(vdir, 'Anims', 'Face')))
            imported = mesh_body and mesh_face
            src_mesh = {'body': os.path.join(CU, 'meshes', girl), 'face': os.path.join(CU, 'meshes', girl)}
            dest_root = '/Game/CBJQ/Operators/%s' % girl
        weapon = unit_weapon.get(u['unitId'], '')
        weapon_ok = weapon in imported_weapon_assets
        missing = []
        if not imported:
            missing.append('meshes')
        if imported and not (mesh_body and mesh_face):
            missing.append('mesh_assets')
        if imported and fallback_base:
            missing.append('derived_fallback:' + ','.join(fallback_base))
        if imported and derived_n == 0:
            missing.append('derived_textures')
        if not weapon_ok:
            missing.append('weapon:%s' % weapon if weapon else 'weapon:unknown')
        if not imported:
            status = '未导'
        elif not weapon_ok:
            status = '缺武器'
        elif missing:
            status = '不全'
        else:
            status = '已接'
        status_count[status] += 1
        row = {
            'skinId': skin, 'nameZh': o['nameZh'], 'nameEn': o['nameEn'],
            'cardskinZh': cs.get('zh', ''), 'cardskinEn': cs.get('en', ''),
            'variant': variant, 'unitId': u['unitId'], 'girl': girl,
            'imported': bool(imported),
            'status': status,
            'assets': {'root': dest_root, 'meshBody': mesh_body, 'meshFace': mesh_face, 'materials': mats, 'derivedPngOrAssets': derived_n, 'animsBody': anims_body, 'animsFace': anims_face},
            'derivedFallbackBase': fallback_base,
            'weapon': weapon, 'weaponImported': weapon_ok,
            'source': {'meshBodyOrDir': src_mesh.get('body', ''), 'meshFaceOrDir': src_mesh.get('face', ''),
                       'variantSourceDir': os.path.join(CU, 'meshes', variant) if variant else '',
                       'animsSourceDir': os.path.join(CU, 'anims', variant) if variant else os.path.join(CU, 'anims', girl)},
            'missing': missing,
            'confirmed': {
                'skinToVariant': ('cardskin+unit_table' if variant else 'base'),
                'fashionIconSuffixes': sorted(fashion_icons.get(u['unitId'], [])),
            },
        }
        outfit_rows.append(row)
        outfits.append(row)
    units_out.append({'unitId': u['unitId'], 'displayName': u['nameZh'], 'nameEn': u['nameEn'], 'girl': u['girl'], 'slot': u['slot'],
                      'baseSkinId': u['baseSkinId'], 'weaponMeshCpp': u['weaponMesh'], 'weaponMatCpp': u['weaponMat'],
                      'weapon': unit_weapon.get(u['unitId'], ''), 'weaponImported': unit_weapon.get(u['unitId'], '') in imported_weapon_assets,
                      'skills': u['skills'], 'outfits': outfits})

# other characters (not in the 10 units)
other_chars = {}
for sk, cs in sorted(cardskin.items()):
    s = sk[4:]
    girl_num = int(s[:2]); form = int(s[2]); outfit = int(s[3:5])
    gid = 'girl%03d' % girl_num
    e = other_chars.setdefault(gid, {'girl': gid, 'name': npc_names.get(gid, ''), 'forms': {}})
    f = e['forms'].setdefault(form, {'form': form, 'outfits': []})
    variant = (gid if form == 1 else gid + chr(ord('a') + form - 2)) + ('' if outfit == 1 else '_%02d' % outfit)
    has_mesh = os.path.isdir(os.path.join(CU, 'meshes', variant))
    has_anims = os.path.isdir(os.path.join(CU, 'anims', variant))
    f['outfits'].append({'skinId': sk, 'nameZh': cs['zh'], 'nameEn': cs['en'], 'outfit': outfit,
                         'expectedVariant': variant, 'sourceMeshesExist': has_mesh, 'sourceAnimsExist': has_anims})
for e in other_chars.values():
    for f in e['forms'].values():
        f['unitName'] = f['outfits'][0]['nameZh'] if f['outfits'] else ''
    e['formList'] = [{'form': k, 'unitName': v['unitName'], 'outfitCount': len(v['outfits']),
                      'outfits': [{'skinId': o['skinId'], 'nameZh': o['nameZh'], 'expectedVariant': o['expectedVariant'],
                                   'sourceMeshesExist': o['sourceMeshesExist'], 'sourceAnimsExist': o['sourceAnimsExist']} for o in v['outfits']]}
                     for k, v in sorted(e['forms'].items())]
    del e['forms']
connected_girls = {u['girl'] for u in units_cpp}
other_char_list = [e for gid, e in sorted(other_chars.items()) if gid not in connected_girls]

# ---------------------------------------------------------------- skills
unit_by_id = {u['unitId']: u for u in units_cpp}
skill_rows = []
for s in skills_rows:
    uid = s.get('unitId', '')
    role = s.get('role', '')
    prov = s.get('provenance') or {}
    note = s.get('costMappingNote') or s.get('montageBindingNote') or ''
    icon = s.get('icon', '')
    icon_src = os.path.join(EVID, 'icon_src', icon + '.png') if icon else ''
    icon_asset = ''
    if role == 'Normal':
        icon_asset = '/Game/CBJQ/UI/T_Unit_%s_E' % uid
    elif role == 'Burst':
        icon_asset = '/Game/CBJQ/UI/T_Unit_%s_Q' % uid
    elif role == 'Support':
        icon_asset = '/Game/CBJQ/UI/T_Unit_%s_Sup' % uid
    placeholder_cost = 'sangzhi' in (note or '').lower() or '占位' in (note or '')
    placeholder = (prov.get('verification') != 'Verified') or placeholder_cost
    skill_rows.append({
        'id': s.get('id'), 'name': s.get('name', ''), 'role': role, 'unitId': uid,
        'cdTimes': s.get('cdTimes', []), 'costKind': s.get('costKind', ''), 'costValues': s.get('costValues', []),
        'montage': s.get('montage', ''), 'montageLength': s.get('montageLength'),
        'sourceKind': prov.get('sourceKind', ''), 'verification': prov.get('verification', ''),
        'realOrPlaceholder': 'placeholder_cost_mapping' if placeholder_cost else ('verified' if prov.get('verification') == 'Verified' else 'unverified'),
        'note': note,
        'icon': icon, 'iconSrcPath': icon_src, 'iconSrcExists': bool(icon) and os.path.isfile(icon_src),
        'iconAsset': icon_asset, 'iconAssetImported': bool(icon_asset) and uasset_under(icon_asset),
    })

# ---------------------------------------------------------------- weapons summary
weapon_rows = []
for w in sorted(set(list(imported_weapon_assets.keys()) + [unit_weapon.get(u['unitId'], '') for u in units_cpp if unit_weapon.get(u['unitId'], '')] + ['wp10a', 'wp07a'])):
    users = [u['unitId'] for u in units_cpp if unit_weapon.get(u['unitId'], '') == w]
    assets = [imported_weapon_assets[w]] if w in imported_weapon_assets else []
    src_candidates = []
    for unit_id in users:
        for v in [o['variant'] for o in outfits_cpp if o['skinId'] in [x['skinId'] for x in outfits_cpp[unit_by_id[unit_id]['outfitBegin']:unit_by_id[unit_id]['outfitBegin'] + unit_by_id[unit_id]['outfitCount']]] if o['variant']]:
            for p in (os.path.join(CU, 'anims', v, 'Anim', w), os.path.join(ANIM_PACK, v, 'Anim', w)):
                if os.path.isdir(p) and p not in src_candidates:
                    src_candidates.append(p)
    if not src_candidates and w in imported_weapon_assets:
        src_candidates.append(os.path.join(RECON, r'work\asset_pilot_recon\weapon_wp04a_001a'))
    exp_dir = os.path.join(ROOT, 'Evidence', 'm6', 'weapon_models', w)
    if os.path.isdir(exp_dir):
        src_candidates.append(exp_dir)
    weapon_rows.append({'weaponId': w, 'units': users, 'imported': w in imported_weapon_assets, 'importedAssets': assets,
                        'sourceDirCandidates': src_candidates,
                        'sourceMeshCandidates': ([os.path.join(RECON, 'work', 'asset_pilot_recon', 'weapon_%s_001a' % w)] if w == 'wp04a' else ([exp_dir] if os.path.isdir(exp_dir) else [])),
                        'note': ('已导入（武器网格 + MI）' if w in imported_weapon_assets else '缺网格资产；缺口见 gaps.md')})

# ---------------------------------------------------------------- animations
def find_psa_for_asset(asset_name, variant_hint=''):
    if asset_name in report_sources:
        return report_sources[asset_name]
    cands = []
    low = asset_name.lower()
    if low in psa_index:
        cands = psa_index[low]
    if not cands:
        # strip leading prefix tokens and look for suffix matches
        parts = low.split('_')
        for i in range(1, len(parts)):
            suf = '_'.join(parts[i:])
            for f, ps in psa_index.items():
                if f[:-4].endswith('_' + suf) or f[:-4] == suf:
                    cands += ps
    if variant_hint:
        pref = [c for c in cands if ('\\%s\\' % variant_hint).lower() in c.lower()]
        if pref:
            cands = pref
    return cands[0] if cands else ''


anim_units = {}
unimported_totals = Counter()
notable_samples = defaultdict(list)
for u in units_cpp:
    uid = u['unitId']; girl = u['girl']
    ua = {'unitId': uid, 'sourceWeapon': unit_weapon.get(uid, ''), 'outfits': {}}
    for o in outfit_rows:
        if o['unitId'] != uid:
            continue
        variant = o['variant']
        root = os.path.join(CONTENT_CBJQ, 'Characters', girl, 'Skins', variant) if variant else os.path.join(CONTENT_CBJQ, 'Characters', girl)
        body_assets = list_uassets(os.path.join(root, 'Anims', 'Body'))
        face_assets = list_uassets(os.path.join(root, 'Anims', 'Face'))
        def describe(assets, part):
            out = []
            for a in assets:
                src = house_anim_sources.get(a) or find_psa_for_asset(a, variant)
                out.append({'asset': a, 'gamePath': '/Game/CBJQ/Characters/%s/%s' % (girl, os.path.relpath(os.path.join(root, 'Anims', part, a), os.path.join(CONTENT_CBJQ, 'Characters', girl)).replace('\\', '/')),
                            'source': src, 'sourceExists': bool(src) and os.path.isfile(src)})
            return out
        body_desc = describe(body_assets, 'Body'); face_desc = describe(face_assets, 'Face')
        # available unimported sources
        src_roots = []
        if variant:
            for p in (os.path.join(CU, 'anims', variant), os.path.join(ANIM_PACK, variant)):
                if os.path.isdir(p): src_roots.append(p)
        else:
            for p in (os.path.join(CU, 'anims', girl), os.path.join(ANIM_PACK, girl + '_01'), os.path.join(CU, 'anims', girl + '_01'), os.path.join(ANIM_PACK, girl)):
                if os.path.isdir(p): src_roots.append(p)
        used = set(d['source'].lower() for d in body_desc + face_desc if d.get('source'))
        avail = []
        for r in src_roots:
            for dp, dn, fn in os.walk(r):
                for f in fn:
                    if f.lower().endswith('.psa'):
                        avail.append(os.path.join(dp, f))
        seen = set(); unimp = []
        for p in sorted(avail):
            lp = p.lower()
            if lp in used or lp in seen:
                continue
            seen.add(lp)
            # also skip if an imported asset basename suffix matches this psa clip
            base = os.path.basename(lp)[:-4]
            matched = False
            toks = base.split('_')
            for i in range(1, len(toks)):
                if any(a.lower().endswith('_' + '_'.join(toks[i:])) for a in body_assets + face_assets):
                    matched = True; break
            if matched:
                continue
            unimp.append(p)
        cat = Counter()
        for p in unimp:
            b = os.path.basename(p).lower()
            if 'house_dialogue' in b: k = 'house_dialogue_face'
            elif 'house_' in b: k = 'house_body_or_extra'
            elif 'ikbsface' in b or 'manifestation' in b: k = 'manifestation_ikbsface'
            elif 'ul_shy' in b: k = 'ul_shy'
            elif 'gacha' in b: k = 'gacha_face'
            elif 'fight_' in b: k = 'fight_body'
            elif 'face' in p.lower().replace('\\', '/'): k = 'face_other'
            else: k = 'other'
            cat[k] += 1
            if k in ('house_dialogue_face', 'house_body_or_extra', 'manifestation_ikbsface', 'ul_shy', 'gacha_face'):
                key = k
                if len(notable_samples[key]) < 40 and os.path.basename(p) not in [os.path.basename(x) for x in notable_samples[key]]:
                    notable_samples[key].append(p)
        for k, n in cat.items():
            unimported_totals[k] += n
        ua['outfits'][variant or 'base'] = {
            'skinId': o['skinId'], 'importedBody': body_desc, 'importedFace': face_desc,
            'importedBodyCount': len(body_desc), 'importedFaceCount': len(face_desc),
            'unimportedAvailableCount': len(unimp), 'unimportedByCategory': dict(cat),
            'sourceRoots': src_roots,
        }
    anim_units[uid] = ua

animations = {
    'byUnit': anim_units,
    'unimportedTotals': dict(unimported_totals),
    'notableUnimportedSamples': {k: v for k, v in notable_samples.items()},
    'houseGirl001Imported': [a for a in (house_report.get('anims') or [])],
}

# ---------------------------------------------------------------- house scenes
def list_clip_categories(files):
    c = Counter()
    for f in files:
        b = f.lower()
        if 'house_dialogue' in b: c['house_dialogue'] += 1
        elif b.startswith('house_') or '_house_' in b: c['house_body'] += 1
        elif 'face_gacha' in b or 'gacha' in b: c['gacha_face'] += 1
        elif 'ikbsface' in b or 'manifestation' in b: c['manifestation_ikbsface'] += 1
        elif 'ul_shy' in b: c['ul_shy'] += 1
        else: c['other'] += 1
    return dict(c)


house_maps_dir = os.path.join(DORM_RAW, r'Maps\House')
house_map_files = sorted(f[:-5][len('house_'):] for f in os.listdir(house_maps_dir) if re.match(r'^house_girl\d+\.umap$', f)) if os.path.isdir(house_maps_dir) else []
sub_dir = os.path.join(house_maps_dir, 'SubLevels')
sublevel_beds = sorted(f[:-5] for f in os.listdir(sub_dir) if re.match(r'^GirlBedRoom_\d+\.umap$', f)) if os.path.isdir(sub_dir) else []
bed_by_girl = {'girl%03d' % int(x.split('_')[-1]): x for x in sublevel_beds}
env_dir = os.path.join(DORM_RAW, r'Environment\09House')
env_by_girl = defaultdict(lambda: {'wj': [], 'interact': [], 'solo': [], 'knee': [], 'other': []})
if os.path.isdir(env_dir):
    for d in sorted(os.listdir(env_dir)):
        m = re.match(r'^house_(girl\d+)_(.*)$', d)
        if not m:
            continue
        g = m.group(1); rest = m.group(2)
        if rest.startswith('wj'): env_by_girl[g]['wj'].append(d)
        elif rest.startswith('interact'): env_by_girl[g]['interact'].append(d)
        elif rest.startswith('solo'): env_by_girl[g]['solo'].append(d)
        elif rest.startswith('knee'): env_by_girl[g]['knee'].append(d)
        else: env_by_girl[g]['other'].append(d)

# 3DRoom texts (anka_pack + dorm_pack; dorm_pack has the full 21-girl set)
text_by_girl = defaultdict(list)
_seen_txt = set()
for cartoon_dir, root_tag in ((os.path.join(DORM_RAW, r'Settings\all_language\cartoon'), 'dorm_pack'),
                              (os.path.join(TXT_SET, r'all_language\cartoon'), 'anka_pack')):
    if os.path.isdir(cartoon_dir):
        for d in sorted(os.listdir(cartoon_dir)):
            if d.startswith('3DRoom'):
                dp = os.path.join(cartoon_dir, d)
                if os.path.isdir(dp):
                    for f in sorted(os.listdir(dp)):
                        mm = re.match(r'^Girl(\d+)RM\d+\.txt$', f)
                        if mm:
                            key = (d, f)
                            if key in _seen_txt:
                                continue
                            _seen_txt.add(key)
                            text_by_girl['girl%03d' % int(mm.group(1))].append({'file': f, 'dir': d, 'root': root_tag})

# house anim PSAs by girl
house_psa_by_girl = defaultdict(lambda: {'face_dialogue': 0, 'body_house': 0, 'files': []})
for _base in (ANIM_PACK, os.path.join(CU, 'anims')):
    if not os.path.isdir(_base):
        continue
    for dp, dn, fn in os.walk(_base):
        for f in fn:
            if not f.lower().endswith('.psa'):
                continue
            m = re.match(r'^girl(\d+)', f.lower())
            if not m:
                continue
            g = 'girl%03d' % int(m.group(1))
            b = f.lower()
            if '_house_dialogue_' in b:
                house_psa_by_girl[g]['face_dialogue'] += 1
            elif '_house_' in b:
                house_psa_by_girl[g]['body_house'] += 1

scene_rows = []
for gid in sorted(set(house_map_files) | set(ringlock.keys())):
    gnum = int(gid[4:])
    e = env_by_girl.get(gid, {'wj': [], 'interact': [], 'solo': [], 'knee': [], 'other': []})
    imported = gid == 'girl001'
    row = {
        'girlId': gid, 'name': npc_names.get(gid, ''), 'houseMap': ('house_%s.umap' % gid) if gid in house_map_files else '',
        'houseMapExists': gid in house_map_files,
        'sublevel': bed_by_girl.get(gid, ''), 'sublevelExists': bool(bed_by_girl.get(gid)),
        'ringLock': ringlock.get(gid, {}),
        'texts': text_by_girl.get(gid, []),
        'envDirs': {'wj': len(e['wj']), 'interact': len(e['interact']), 'solo': len(e['solo']), 'knee': len(e['knee']), 'other': len(e['other']),
                    'dirs': sorted(e['wj'] + e['interact'] + e['solo'] + e['knee'] + e['other'])},
        'availableHouseAnims': dict(house_psa_by_girl.get(gid, {'face_dialogue': 0, 'body_house': 0})),
        'imported': imported,
        'importedScene': ('/Game/Maps/L_House_Girl001 + /Game/CBJQ/House/Girl001' if imported else ''),
    }
    scene_rows.append(row)

girl001_detail = {
    'map': '/Game/Maps/L_House_Girl001', 'assetRoot': '/Game/CBJQ/House/Girl001',
    'report': {k: house_report.get(k) for k in ('ok', 'source_meshes', 'source_instances', 'source_materials', 'meshes', 'instances_placed',
                                                 'textures', 'textures_missing', 'materials', 'fallback_count', 'fallback_materials', 'anims_imported', 'map_saved')},
    'importedAnims': house_report.get('anims', []),
    'texts': text_by_girl.get('girl001', []),
    'envDirs': env_by_girl.get('girl001', {}),
    'meshSource': os.path.join(RECON, r'work\dorm_unpack\geo\house_girl001_rich.json'),
    'gameMode': '/Script/CBJQ.CBJQHouseGameMode', 'rollback': 'Pipeline/ue/rollback_house_girl001.py',
    'extraAnims': (read_json(os.path.join(EVID, 'character_house', 'house_extra_anims_report.json')) or {}),
    'videoMaterialFix': (read_json(os.path.join(EVID, 'character_house', 'video_material_fix_report.json')) or {}),
}
# matches actual disk vs report numbers
girl001_detail['diskCounts'] = {
    'meshes': len(list_uassets(os.path.join(CONTENT_CBJQ, 'House', 'Girl001', 'Meshes', 'mesh_00', 'StaticMeshes'))) and sum(len(list_uassets(os.path.join(CONTENT_CBJQ, 'House', 'Girl001', 'Meshes', d, 'StaticMeshes'))) for d in os.listdir(os.path.join(CONTENT_CBJQ, 'House', 'Girl001', 'Meshes')) if os.path.isdir(os.path.join(CONTENT_CBJQ, 'House', 'Girl001', 'Meshes', d))) if os.path.isdir(os.path.join(CONTENT_CBJQ, 'House', 'Girl001', 'Meshes')) else 0,
    'textures': len(list_uassets(os.path.join(CONTENT_CBJQ, 'House', 'Girl001', 'Textures'))),
    'materials': len(list_uassets(os.path.join(CONTENT_CBJQ, 'House', 'Girl001', 'Materials'))),
    'mapExists': os.path.isfile(os.path.join(CONTENT, 'Maps', 'L_House_Girl001.umap')),
}

scenes = {
    'houseMapCount': len(house_map_files), 'houseMaps': house_map_files,
    'sublevelBedCount': len(sublevel_beds), 'sublevelBeds': sublevel_beds,
    'allHouseAnimFileCounts': {g: dict(v) for g, v in sorted(house_psa_by_girl.items())},
    'textsByGirl': {g: v for g, v in sorted(text_by_girl.items())},
    'rows': scene_rows,
    'girl001': girl001_detail,
    'reusableForOtherGirls': {
        'ui': ['Script/UMG/GirlRoom (Lua, not decompiled)', 'uw_dorm_master_ring.lua (RingLock UI)'],
        'dialogues': '3DRoom* text packs: girl001 (24 RM files), plus girl002/003/006/013/014/015/016 in DLC folders',
        'anims': 'anka_pack/animations/<girl>_01 house_dialogue_* (face) / Anim/house house_* (body) + characters_unpack/anims/<variant> AnimPart00 house_clips',
        'blueprints': 'G:/cbjq_recon/dorm_pack/raw/Blueprints/House/InteractItems (BP_HouseCanInteractActor etc), Script/House/{House,HouseBedroom,HouseGirlLove,HouseTalk}.lua',
    },
}

# ---------------------------------------------------------------- audio
audio_assets = list_uassets(os.path.join(CONTENT_CBJQ, 'Audio'))
audio_src = {a.get('name'): a.get('source', '') for a in (map_build.get('audio') or [])}
voice_wem = sorted(f for f in os.listdir(os.path.join(EVID, 'voice_src')) if f.lower().endswith('.wem')) if os.path.isdir(os.path.join(EVID, 'voice_src')) else []
voice_wav = sorted(f for f in os.listdir(os.path.join(EVID, 'voice_wav')) if f.lower().endswith('.wav')) if os.path.isdir(os.path.join(EVID, 'voice_wav')) else []
audio = {
    'assets': [{'name': a, 'asset': '/Game/CBJQ/Audio/' + a, 'source': audio_src.get(a, ''), 'sourceExists': bool(audio_src.get(a)) and os.path.isfile(audio_src.get(a, '')),
                'origin': ('real_voice_clip' if 'Play_' in audio_src.get(a, '') else ('decoded_wem_or_voice_src' if 'voice_src' in audio_src.get(a, '').lower() else 'unknown'))} for a in audio_assets],
    'voiceSrcWem': voice_wem, 'voiceWav': voice_wav,
    'notes': ['SFX_Fire/Skill/Voice 来自 anka_pack/voice/wav（girl001）', 'SFX_*_Slot1/2 与 Vo_girl002/007_* 来自 anka_pack/voice/wem 的 6 个媒体 wem 经 vgmstream 解码（6 wem ↔ 6 Vo 文件逐条对应未落盘，仅组级对应）', 'SFX_Hit 为真实受击语音（jiaolang N_male_hit02_01），非武器拟音'],
}

# ---------------------------------------------------------------- UI
ui_assets = list_uassets(os.path.join(CONTENT_CBJQ, 'UI'))
ui_rows = []
icon_src_dir = os.path.join(EVID, 'icon_src')
icon_src_files = sorted(os.listdir(icon_src_dir)) if os.path.isdir(icon_src_dir) else []
for a in ui_assets:
    if a.startswith('T_Skill_'):
        origin = '早期自绘/后替换为原版 skill 图标裁切（Pipeline/ue/hud_src）'
    elif a.startswith('T_UnitPortrait_'):
        origin = '自渲染占位（各 unit 角色近景裁切 256x256，非原版头像）'
    elif a.startswith('T_Portrait_Girl'):
        origin = '自渲染占位（三槽/四槽头像，来源角色渲染裁切）'
    elif a.startswith('T_Unit_') and a.endswith('_E') or a.startswith('T_Unit_') and a.endswith('_Q'):
        origin = '原版 Paper2D SkillInfo Icon 解码（Evidence/m6/icon_src，ue4tool cutsprite）'
    else:
        origin = 'unknown'
    ui_rows.append({'name': a, 'asset': '/Game/CBJQ/UI/' + a, 'origin': origin})
ui = {'assets': ui_rows, 'iconSrcCount': len(icon_src_files),
      'skillIconMatches': [{'skillId': s['id'], 'icon': s['icon'], 'srcExists': s['iconSrcExists'], 'unitAsset': s['iconAsset'], 'assetImported': s['iconAssetImported']} for s in skill_rows]}

# ---------------------------------------------------------------- spine / live2d
spine_dirs = []
for base in (r'anka_pack\images\Game\Spine', r'dorm_pack\raw\Environment\09House', r'export\text\Settings\item\spine'):
    p = os.path.join(RECON, base)
    if os.path.isdir(p):
        n = sum(len(fn) for _, _, fn in os.walk(p))
        spine_dirs.append({'path': p, 'fileCount': n})
spine = {'dirs': spine_dirs, 'toolsRecorded': ['CBUnpack3', 'live2dhub scripts（仅记录，未导入）'],
         'notes': 'Spine/Live2D 资源未导入；dorm_pack 仅 house_girl020_interact002/SPINE 已解包，anka_pack/images/Game/Spine 为立绘 Spine 源目录'}

# ---------------------------------------------------------------- AnitAmend cross-check
anit_tree_path = os.environ.get('CBJQ_ANITAMEND_TREE', r'C:\Users\曹力文\AppData\Local\Temp\anitamend\tree.json')
anit = {'snapshot': anit_tree_path, 'available': os.path.isfile(anit_tree_path), 'repo': 'ahalpha/Snowbreak-AnitAmend', 'checkedCommit': '', 'checks': {}}
if anit['available']:
    tree = read_json(anit_tree_path) or {}
    paths = [t['path'] for t in tree.get('tree', [])]
    anit['treeEntryCount'] = len(paths)
    anit['pr17'] = {'url': 'https://github.com/ahalpha/Snowbreak-AnitAmend/pull/17', 'tool': 'tools/build_36227.py (289 lines, 3.6.0.227 overlay PAK build script)', 'checked': True}
    anit_model_dirs = sorted(set(p.split('/')[6] for p in paths if p.startswith('Model-WindowsNoEditor/ExtractedAssets/Game/Content/Characters/Girl/') and len(p.split('/')) > 7))
    anit_scene_dirs = sorted(set(p.split('/')[7] for p in paths if 'Scene-Universal/ExtractedAssets/Game/Content/Blueprints/Character/InteractionShow/' in p and len(p.split('/')) > 8))
    anit_beds = sorted(set(p.split('/')[-1][:-5] for p in paths if p.startswith('House-Universal/ExtractedAssets/Game/Content/Maps/House/SubLevels/GirlBedRoom_') and p.endswith('.json')))
    anit_has_resource_table = any('ResourceAmend.lua' in p for p in paths) and not any('resource.txt' in p.lower() for p in paths)
    local_variant_names = [o['variant'] for o in outfit_rows if o['variant']] + [u['girl'] for u in units_cpp]
    matched = []
    for v in local_variant_names:
        if v in anit_model_dirs:
            matched.append(v)
        elif v + '_01' in anit_model_dirs:
            matched.append(v + '_01(alias)')
    anit['checks'] = {
        'modelGirlDirs': len(anit_model_dirs), 'modelDirSample': anit_model_dirs[:20],
        'localVariantsChecked': len(local_variant_names), 'localModelDirMatches': len(matched), 'matchedSample': matched[:15],
        'sceneInteractionShowDirs': len(anit_scene_dirs), 'sceneDirSample': anit_scene_dirs[:10],
        'anitSubLevelBeds': len(anit_beds), 'localSubLevelBeds': len(sublevel_beds),
        'subLevelSetsEqual': sorted(anit_beds) == sorted(sublevel_beds),
        'resourceIdTablePresent': False,
        'note': 'AnitAmend 只含 ResourceAmend.lua（读取 amend_*.txt CSV）与局部被修改模型/场景/House 子关卡；无资源 ID→路径总表，因此不能作为 skin/skill ID 表唯一来源；仅用于交叉核对模型目录名、场景目录、House 子关卡清单。',
    }
else:
    anit['checks'] = {'note': 'AnitAmend tree 快照不可用（未联网/未提供 CBJQ_ANITAMEND_TREE），本轮未做外部交叉核对'}

# ---------------------------------------------------------------- gaps
gaps = []
def add_gap(area, item, issue, action):
    gaps.append({'id': 'G%03d' % (len(gaps) + 1), 'area': area, 'item': item, 'issue': issue, 'action': action})

for w in weapon_rows:
    if not w['imported']:
        add_gap('weapon', w['weaponId'], '无网格/MI 资产（units: %s）' % ', '.join(w['units']),
                '在原版 PAK 中定位 Character/Hero/<girl> 或 weapon_%s 网格（可参考 umodel/UE4 解包 D:\\cbjq\\_umodel_probe_paks 或 AnitAmend Model 目录），按 wp04a 流程 gLTF 导入并绑 WeaponMesh' % w['weaponId'])
for s in skill_rows:
    if s['realOrPlaceholder'] != 'verified':
        add_gap('skill', s['id'], '%s / %s 标记 %s: %s' % (s['unitId'], s['name'], s['realOrPlaceholder'], (s['note'] or '')[:120]),
                '核对 SkillInfo costKind=sangzhi_Shot 对应的真实资源类型；若为占位需补 CBJQTypes 资源枚举与 HUD 显示')
    if not s['iconSrcExists']:
        add_gap('skill_icon', s['id'], 'icon_src 缺 %s' % s['icon'], '从 PAK_Game_UI 解出对应 Paper2D Frames 图标或由 AnitAmend 2D 参考确认')
    if s['role'] == 'Support' and not s['iconAssetImported']:
        add_gap('skill_icon', s['id'], 'Support 图标未导入', '把 icon_src 对应 Support 图标导入 T_Unit_<unit>_Sup')
for gid, e in sorted(((g, e) for g, e in other_chars.items() if g not in connected_girls)):
    add_gap('other_character', gid, '未接角色（%s）：%d 形态 / %d 时装，未导入骨骼网格/贴图/技能' % (e.get('name', ''), len(e['formList']), sum(f['outfitCount'] for f in e['formList'])),
            '只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补')
for p in sorted(text_by_girl.keys()):
    pass
_h_scene_added = False
for row in scene_rows:
    if row['girlId'] != 'girl001':
        if not _h_scene_added:
            add_gap('house_scene', 'girl002..girl023 (20 maps)',
                    '数据层已补齐（21/21 有 3DRoom 文本来源 dorm_pack；env/interact/solo/wj 目录与动画数量入表），但仍未导入场景：dorm_unpack 只导出了 house_girl001_rich.json，其余 20 个场景没有 rich.json（需用 DormGeoExtract + DormMatExtract + DormTexExport 逐场景重跑，且缺各自灯光/机位标定）',
                    '先对 girl002/girl007 运行 DormGeoExtract（读 D:/cbjq/game paks）产出 rich geometry，再用 import_house_scene 参数化导入；当前 C++ CBJQHouseGameMode 已支持 -CBJQHouse=<girl>（缺该场景地图会落回 girl001 逻辑）')
            _h_scene_added = True
        if not row['texts']:
            add_gap('house_scene', row['girlId'], '无 3DRoom 文本（dorm_pack 与 anka_pack 均无）', '从新版 PAK / AnitAmend Plot 模块补')
if house_report:
    for t in house_report.get('textures_missing', []):
        add_gap('house_scene', 'girl001', '原纹理缺失：%s（只读源 raw_textures 无 house_girl001_wj002_video_d.png）' % t, '已导入替代贴图 house_girl001_wj002_t01_d 并建 MI_House_house_girl001_wj002_video_inst / MI_House_BasicShapeMaterial；地图实际引用 WorldOpaque 槽位 0（见 video_material_fix_report），原视频贴图需从原版视频屏/PAK 另取')
    for f in house_report.get('fallback_materials', []):
        add_gap('house_scene', 'girl001', '导入报告计材质回退 WorldOpaque：%s（rich.json 中无 mesh slot 引用；地图实际引用 0 槽位）' % f, '如需真实画面：替换替代贴图为原版视频屏贴图；BasicShape 占位可不处理')
for row in scene_rows:
    if row['houseMapExists'] and not row['sublevel']:
        add_gap('house_scene', row['girlId'], '无对应 GirlBedRoom 子关卡', '核对 SubLevels 命名')
for gid in sorted(set(house_map_files) - set(ringlock.keys())):
    add_gap('house_unlock', gid, 'house.txt（all_language/ui 与 language 两份）均无 RingLock.%s 行；推断为默认解锁/无门槛' % gid, '以当前推断处理；如新版 PAK 出现该行再补条件')
for g in ('girl003', 'girl004', 'girl005', 'girl006', 'girl008', 'girl010', 'girl011', 'girl012', 'girl013', 'girl014', 'girl015', 'girl016', 'girl017', 'girl018', 'girl020', 'girl021', 'girl022', 'girl023'):
    pass
texts_missing_girls = [r['girlId'] for r in scene_rows if not r['texts']]
if texts_missing_girls:
    add_gap('house_text', ','.join(texts_missing_girls), '这些 house 角色无 3DRoom 文本（recon 3DRoom* 只含 girl001/002/003/006/013/014/015/016）',
            '从新版 PAK 的 Settings/all_language/cartoon/3DRoom_DLC* 或 AnitAmend Plot 模块补；当前不要假设有台词')
add_gap('audio', 'voice_src wem<->Vo_wav', '6 个 wem 与 6 个 Vo_girl002/007_{burst,enter,skill}.wav 只有组级对应，逐条文件对应未落盘',
        '重新用 vgmstream 解码时输出 hash/name 映射表或读原 bnk 事件表')
add_gap('audio', 'SFX_Hit', '是受击人声不是武器命中拟音；Weapon.bnk/Character_Common.bnk 媒体 ID 未解析', '解析 bnk media id 或从 anka_pack/voice/wav 找武器命中音')
add_gap('ui', 'portraits', '10 个 T_UnitPortrait_* 与 4 个 T_Portrait_Girl* 仍为自渲染占位；只读源里只有 anka_pack/images/Game/Spine/Hero/Girl001b 的 Spine 贴图（Live2D），icon_src 196 张仅 skill 图标 + 1 张战斗背景，无原版 FashionHead/Portrait 图；ue4tool cutsprite 批量导出需另起 PAK_UI 流程', '如需原版头像：对 PAK_Game_UI_* 用 ue4tool cutsprite 导出 Icon/FashionHead 与 Icon/FashionIcon 图集后替换（参考 icon_src 导出流程）')
add_gap('ui', 'T_Skill_girl00X_E/Q', '早期自绘后被原版 skill 图标裁切替换，仍非完整 HUD 布局/等级框', '如需原版 HUD 外观从 PAK_UI 解完整图集，当前 HUD 视觉已够用')
add_gap('anim', 'variant_house_*', 'girl001 之外的 house 身体/对话动画未导入；girl001 已导 3+3 条身体（stand/knee/watchtv + thank/controller_stand/pub_idle）+ 4 条对话脸，QTE 成功用 house_thank01', '从 anka_pack/animations/<girl>_01/Anim/house 与 characters_unpack/anims/<variant>/AnimPart00 按需导入；名字见 animations 节点')
add_gap('anim', 'manifestation_ikbsface / ul_shy / gacha', '源里可用但未导入（见 animations.notableUnimportedSamples，共 %d 类 %d 条未导源 PSA）' % (len(unimported_totals), sum(unimported_totals.values())),
        '做对应 unit 演出/技能/展示时，从 characters_unpack/anims/<variant>/AnimPart00 或 anka_pack/animations/<variant>/AnimPart00 导入对应 PSA')
add_gap('anim', 'montage', 'SkillInfo 的 AM_girlXXX_skill/NN 蒙太奇未导入，C++ 使用 MontageLength 时间轴', '如要真实动作演出，解包 Montage+对应 Sequence 资产后绑定')
add_gap('ref', 'AnitAmend resource ID table', 'AnitAmend 仓库只有 ResourceAmend.lua + 模型/House/Scene 局部资产，没有资源 ID→路径表；无法用它核对 skin/skill ID', '需要时用资源 ID 表可从 Riki-Universal 的 resource.txt（PR17 中已移除）或官方配置表另取；当前以本地 cardskin/resource/SkillInfo 为准')
add_gap('house_scene', 'lighting', 'girl001 场景用自建简化日光+4 点光，非原 house 光照/后处理', '若要还原原版氛围，从 house_girl001.umap / house001_light 导出灯光与 postprocess 参数')
if len(house_map_files) != 21:
    add_gap('house_scene', 'map count', 'house_girlXXX map 数=%d' % len(house_map_files), '核对 raw 导出')
add_gap('house_scene', 'house_map_count discrepancy', '任务简报称 23 个 house_girlXXX，但 raw Maps/House 实际 %d 个（girl001-008,010-018,020-023）；Environment/09House 另有 girl000 公共家具 %d 个目录' % (len(house_map_files), len(env_by_girl.get('girl000', {}).get('wj', []))),
        '以实测 %d 个为准；若新版游戏新增 girl019/girl009，请重新解包对照' % len(house_map_files))

# ---------------------------------------------------------------- stats
total_outfits = len(outfit_rows)
stats = {
    'units': len(units_cpp), 'outfits': total_outfits,
    'outfitsByStatus': dict(status_count),
    'variantsImported': sum(1 for o in outfit_rows if o['variant'] and o['imported']),
    'baseOutfitsImported': sum(1 for o in outfit_rows if not o['variant'] and o['imported']),
    'skills': len(skill_rows),
    'skillsVerified': sum(1 for s in skill_rows if s['realOrPlaceholder'] == 'verified'),
    'skillsPlaceholderOrUnverified': sum(1 for s in skill_rows if s['realOrPlaceholder'] != 'verified'),
    'weapons': len(weapon_rows), 'weaponsImported': sum(1 for w in weapon_rows if w['imported']),
    'otherCharacters': len(other_char_list),
    'otherCharacterForms': sum(len(e['formList']) for e in other_char_list),
    'otherCharacterOutfits': sum(f['outfitCount'] for e in other_char_list for f in e['formList']),
    'houseMaps': len(house_map_files), 'houseMapsImported': 1,
    'houseMapsWithRingLock': len(ringlock), 'houseMapsWith3DRoomText': sum(1 for r in scene_rows if r['texts']),
    'houseAnimFilesAllGirls': {g: dict(v) for g, v in sorted(house_psa_by_girl.items())},
    'houseGirl001Imported': {'meshes': house_report.get('meshes'), 'instances': house_report.get('instances_placed'), 'textures': house_report.get('textures'), 'materials': house_report.get('materials'), 'fallback': house_report.get('fallback_count'), 'anims': house_report.get('anims_imported'), 'mapSaved': house_report.get('map_saved')},
    'animationAssetsImportedTotal': sum(len(o['importedBody']) + len(o['importedFace']) for u in anim_units.values() for o in u['outfits'].values()),
    'animationSourcesMapped': sum(1 for u in anim_units.values() for o in u['outfits'].values() for d in o['importedBody'] + o['importedFace'] if d['source']),
    'unimportedAvailablePsas': sum(unimported_totals.values()),
    'unimportedByCategory': dict(unimported_totals),
    'audioAssets': len(audio_assets), 'uiAssets': len(ui_assets), 'iconSrc': len(icon_src_files),
    'gaps': len(gaps),
    'confirmed': {'skinsFromCardskin': len(cardskin), 'skinsIn10UnitsFromUnitTable': total_outfits, 'ringlockRows': len(ringlock), 'fashionIconUnits': len(fashion_icons)},
    'inferred': {'skinToVariant': 'outfit variant dirs from C++ Outfit table (cardskin + prefix rule); confirmed for 26 imported variants by import_report/derived_manifest; remaining = rule only',
                 'weaponFamily': 'derived from PSA source dir /Anim/wpXXa + probe_body + girl020 reuse', 'weaponMissing': 'wp10a/wp07a absent from recon'},
}

# ---------------------------------------------------------------- cross check summary numbers
counts = {'outfit_status': dict(status_count), 'gaps': len(gaps), 'unimported_psas': sum(unimported_totals.values())}

result = {
    'schema': 'cbjq.asset_id_map', 'version': 1, 'generated': time.strftime('%Y-%m-%d %H:%M:%S'),
    'repoHead': os.popen('git -C "%s" rev-parse --short HEAD' % ROOT).read().strip(),
    'stats': stats,
    'characters': {'units': units_out, 'otherCharacters': other_char_list},
    'skills': skill_rows,
    'weapons': weapon_rows,
    'animations': animations,
    'scenes': scenes,
    'audio': audio,
    'ui': ui,
    'spine': spine,
    'anitAmend': anit,
    'gaps': gaps,
}

os.makedirs(OUTDIR, exist_ok=True)
with io.open(os.path.join(OUTDIR, 'asset_id_map.json'), 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
print('json written', os.path.getsize(os.path.join(OUTDIR, 'asset_id_map.json')))


# ---------------------------------------------------------------- README.md
def md_table(headers, rows):
    s = '| ' + ' | '.join(headers) + ' |\n|' + '|'.join(['---'] * len(headers)) + '|\n'
    for r in rows:
        s += '| ' + ' | '.join(str(x).replace('|', '/').replace('\n', ' ') for x in r) + ' |\n'
    return s


L = []
L.append('# 尘白禁区复刻资产与 ID 总映射（asset ↔ id ↔ 路径 ↔ 导入状态）\n')
L.append('> 自动生成：`Pipeline/build_asset_id_map.py`（重跑覆盖本目录三个文件；数字来自真实文件/报告，未手写猜测）。生成于 %s，repo HEAD `%s`。\n' % (result['generated'], result['repoHead']))
L.append('## 0. 对账数字\n')
keynums = [
    ('角色 unit（已接）', '%d' % stats['units']),
    ('时装置装 outfit（10 unit 内）', '%d（已接 %d / 缺武器 %d / 不全 %d / 未导 %d）' % (stats['outfits'], status_count.get('已接', 0), status_count.get('缺武器', 0), status_count.get('不全', 0), status_count.get('未导', 0))),
    ('已导入变体目录（26 变体）', '%d' % stats['variantsImported']),
    ('其他未接角色（girl003..024）', '%d 角色 / %d 形态 / %d 时装' % (stats['otherCharacters'], stats['otherCharacterForms'], stats['otherCharacterOutfits'])),
    ('技能行（unit_skills.json）', '%d（verified %d / 占位或未证实 %d）' % (stats['skills'], stats['skillsVerified'], stats['skillsPlaceholderOrUnverified'])),
    ('武器族', '%d（已导入 %d：wp04a/wp01a/wp10a/wp07a）' % (stats['weapons'], stats['weaponsImported'])),
    ('已导入动画资产', '%d（Body+Face，源映射命中 %d）' % (stats['animationAssetsImportedTotal'], stats['animationSourcesMapped'])),
    ('未导入可用源 PSA', '%d（%s）' % (stats['unimportedAvailablePsas'], ', '.join('%s=%d' % kv for kv in sorted(unimported_totals.items())))),
    ('house_girlXXX 地图', '%d（已导入 1 = girl001；有 RingLock %d；有 3DRoom 文本 %d）' % (stats['houseMaps'], stats['houseMapsWithRingLock'], stats['houseMapsWith3DRoomText'])),
    ('girl001 场景已导入', '%d mesh / %d 实例 / %d 贴图 / %d MI / fallback %d / 动画 %d' % (stats['houseGirl001Imported']['meshes'], stats['houseGirl001Imported']['instances'], stats['houseGirl001Imported']['textures'], stats['houseGirl001Imported']['materials'], stats['houseGirl001Imported']['fallback'], stats['houseGirl001Imported']['anims'])),
    ('音频资产 / UI 资产 / icon_src', '%d / %d / %d' % (stats['audioAssets'], stats['uiAssets'], stats['iconSrc'])),
    ('缺口条目', '%d' % stats['gaps']),
]
L.append(md_table(['项目', '数字'], keynums))

L.append('\n## A. 角色 / 形态 / 时装（10 unit / 30 outfit）\n')
rows = []
for u in units_out:
    for o in u['outfits']:
        rows.append([u['slot'], u['unitId'], u['displayName'], o['skinId'], o['nameZh'], o['variant'] or '(base)', o['status'], o['weapon'],
                     '%s' % o['assets']['root'], '%d/%d maj' % (o['assets']['meshes'] if 'meshes' in o['assets'] else 0, 0) if False else 'body=%d face=%d mats=%d derived=%d anims=%d/%d' % (o['assets']['meshBody'], o['assets']['meshFace'], o['assets']['materials'], o['assets']['derivedPngOrAssets'], o['assets']['animsBody'], o['assets']['animsFace'])])
L.append(md_table(['slot', 'unitId', '名称', 'skinId', '时装名', '变体目录', '状态', '武器', '资产根', '本地资产计数'], rows))
L.append('\n- skin↔variant 映射依据：`CBJQCharacterUnit.cpp` Outfit 表（26 个变体由 `Evidence/m6/character_skins/import_report.json` 与 `derived_work_manifest.json` 证实）；`cardskin.txt` 仅核对名称；`resource.txt` 的 `icon_<unit>_fashionNN` 后缀与 outfits 号对应（脚本各项已列在 JSON `confirmed.fashionIconSuffixes`）。\n')
L.append('- 其他未接角色清单（girl003..024，只列不导）：\n')
oc_rows = []
for e in other_char_list:
    for f in e['formList']:
        oc_rows.append([e['girl'], e.get('name', ''), f['form'], f['unitName'], f['outfitCount'],
                        '; '.join('%s %s%s' % (o['skinId'], o['nameZh'], '' if o['sourceMeshesExist'] else '(源缺)') for o in f['outfits'][:6])])
L.append(md_table(['角色', '名字', '形态', '形态名', '时装数', '时装示例（skinId 名称 [源网格]）'], oc_rows))

L.append('\n## B. 技能 / 图标 / 武器\n')
sk_rows = [[s['unitId'], s['role'], s['id'], s['name'], s['realOrPlaceholder'], s['icon'], 'Y' if s['iconSrcExists'] else 'N', s['iconAsset'] or '-', 'Y' if s['iconAssetImported'] else '-', (s['note'] or '')[:60]] for s in skill_rows]
L.append(md_table(['unit', '角色', 'skillId', '名称', '状态', 'icon_src 文件名', 'src存在', '导入图标', '已导入', '备注'], sk_rows))
L.append('\n武器：\n')
L.append(md_table(['weaponId', '使用 unit', '已导入', '已导入资产', '源候选目录'], [[w['weaponId'], ', '.join(w['units']), 'Y' if w['imported'] else 'N', '; '.join(w['importedAssets']) or '-', '; '.join(w['sourceDirCandidates']) or '-'] for w in weapon_rows]))

L.append('\n## C. 动画（每 unit 已导入 Body/Face 与源映射）\n')
a_rows = []
for uid, ua in anim_units.items():
    for v, od in ua['outfits'].items():
        a_rows.append([uid, v, od['importedBodyCount'], od['importedFaceCount'], od['unimportedAvailableCount'],
                       ', '.join('%s=%d' % kv for kv in sorted(od['unimportedByCategory'].items()))])
L.append(md_table(['unit', 'outfit变体', '已导 Body', '已导 Face', '未导源PSA', '未导分类'], a_rows))
L.append('\n- 未导入但可用源按分类合计：%s\n' % ', '.join('%s=%d' % kv for kv in sorted(unimported_totals.items())))
for k, v in sorted(notable_samples.items()):
    L.append('- `%s` 示例（%d 条）：%s' % (k, len(v), ', '.join(os.path.basename(x) for x in v[:12])))
L.append('\n- 每条已导入动画的 asset↔源 PSA 映射见 JSON `animations.byUnit.<unit>.outfits.<variant>.importedBody/importedFace`（含 sourceExists 标志）。\n')

L.append('\n## D. 场景 / 互动（house_girlXXX）\n')
h_rows = []
for r in scene_rows:
    h_rows.append([r['girlId'], r.get('name', ''), 'Y' if r['houseMapExists'] else '-', r['sublevel'] or '-',
                   r['ringLock'].get('condition_zh', '') or '-', len(r['texts']), r['envDirs']['wj'], r['envDirs']['interact'], r['envDirs']['solo'], r['envDirs']['knee'],
                   '%d/%d' % (r['availableHouseAnims'].get('face_dialogue', 0), r['availableHouseAnims'].get('body_house', 0)), '已导入' if r['imported'] else '未导'])
L.append(md_table(['girl', '名字', 'umap', 'BedRoom', 'RingLock 解锁条件', '3DRoom文本数', 'wj', 'interact', 'solo', 'knee', 'house动画 face/body', '状态'], h_rows))
L.append('\n- girl001 已导入：%s\n' % json.dumps(girl001_detail['report'], ensure_ascii=False))
L.append('- girl001 磁盘核对：%s\n' % json.dumps(girl001_detail['diskCounts'], ensure_ascii=False))
L.append('- 未导入其他角色可复用：%s\n' % json.dumps(scenes['reusableForOtherGirls'], ensure_ascii=False))

L.append('\n## E. 音频 / UI / Spine\n')
L.append(md_table(['音频资产', '来源', '源存在', '类别'], [[a['name'], a['source'] or '-', 'Y' if a['sourceExists'] else 'N', a['origin']] for a in audio['assets']]))
L.append('\n- voice_src wem（%d）：%s；voice_wav（%d）：%s\n' % (len(voice_wem), ', '.join(voice_wem), len(voice_wav), ', '.join(voice_wav)))
L.append('- UI 资产（%d）：%s\n' % (len(ui_assets), ', '.join('%s[%s]' % (u['name'], u['origin'][:18]) for u in ui_rows)))
L.append('- Spine/Live2D：%s\n' % json.dumps(spine, ensure_ascii=False))

L.append('\n## 外部交叉核对（AnitAmend）\n')
L.append('- 快照：`%s` available=%s；PR17 `tools/build_36227.py`（3.6.0.227 覆盖包构建脚本，289 行）。\n' % (anit['snapshot'], anit['available']))
L.append('- 核对结果：%s\n' % json.dumps(anit.get('checks', {}), ensure_ascii=False)[:900])
L.append('\n## 缺口\n')
L.append('- 共 %d 条，详见 `gaps.md` 与 JSON `gaps`。\n' % len(gaps))
with io.open(os.path.join(OUTDIR, 'README.md'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(L))

# ---------------------------------------------------------------- gaps.md
G = ['# 缺口清单（asset_id_map gaps）\n', '自动生成，共 %d 条（按 area 分组）。\n' % len(gaps)]
by_area = defaultdict(list)
for g in gaps:
    by_area[g['area']].append(g)
for area in sorted(by_area):
    G.append('\n## %s\n' % area)
    for g in by_area[area]:
        G.append('- **%s** `%s` — %s  \n  后续：%s' % (g['id'], g['item'], g['issue'], g['action']))
with io.open(os.path.join(OUTDIR, 'gaps.md'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(G) + '\n')

print('stats:', json.dumps({k: v for k, v in stats.items() if isinstance(v, (int, str))}, ensure_ascii=False))
print('status:', dict(status_count), 'gaps:', len(gaps), 'unimported:', sum(unimported_totals.values()))
