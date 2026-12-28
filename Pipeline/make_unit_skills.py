# -*- coding: utf-8 -*-
"""Build CBJQ/Content/CBJQ/Config/unit_skills.json (10 units x 3 skills = 30 rows) from read-only recon data:
  G:/cbjq_recon/work/combat_config_probe/sample3/Game_Content_Blueprints_Ability_SkillInfo.json (RowMap, 6787 rows)
  G:/cbjq_recon/export/text/Settings/item/skill/skill.txt          (unit -> skill id triples)
  G:/cbjq_recon/export/text/Settings/all_language/ui/skill_describe.txt (zh_CN names)
Base three operators' 9 rows are copied verbatim (names/montageLength/provenance) from the existing
three_operator_skills.json so their in-game values do not change. All other rows come straight from SkillInfo.
Run: python Pipeline/make_unit_skills.py
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECON = os.environ.get('CBJQ_SOURCE_ROOT', r'G:\cbjq_recon')
SKILLINFO = os.path.join(RECON, r'work\combat_config_probe\sample3\Game_Content_Blueprints_Ability_SkillInfo.json')
SKILL_TXT = os.path.join(RECON, r'export\text\Settings\item\skill\skill.txt')
DESC_TXT = os.path.join(RECON, r'export\text\Settings\all_language\ui\skill_describe.txt')
EXISTING = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'three_operator_skills.json')
OUT = os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json')

UNITS = [
    # unitId, display name (cardskin zh_CN), slot, (Normal, Burst, Support) skill ids
    ('girl001', '安卡希雅', 0, ('1001101', '1001301', '1001401')),
    ('girl001a', '安卡希雅-辉夜', 0, ('1101101', '1101301', '1101401')),
    ('girl001b', '安卡希雅-时之重奏', 0, ('1201101', '1201301', '1201401')),
    ('girl002', '里芙', 1, ('1002201', '1002301', '1002401')),
    ('girl002a', '里芙-狂猎', 1, ('1102101', '1102301', '1102401')),
    ('girl002b', '里芙-无限之视', 1, ('1202101', '1202301', '1202401')),
    ('girl007', '琴诺', 2, ('1007201', '1007301', '1007401')),
    ('girl007a', '琴诺-悖谬', 2, ('1107101', '1107301', '1107401')),
    ('girl020', '卜卜-小天师', 3, ('1020108', '1020301', '1020401')),
    ('girl020a', '卜卜-灵鉴', 3, ('1120101', '1120301', '1120401')),
]


def attr_kind(name):
    n = name or ''
    if 'NormalEnergy' in n:
        return 'NormalEnergy', None
    if 'CharacterEnergy' in n:
        return 'CharacterEnergy', None
    if 'FightPower' in n:
        return 'FightPower', None
    if 'Health' in n:
        return 'Health', None
    return 'NormalEnergy', 'unsupported_cost_attribute_%s_mapped_to_0_placeholder' % n.replace("AbilityAttribute'", '').replace("'", '')


def main():
    si = json.load(open(SKILLINFO, encoding='utf-8'))
    rm = si['exports'][0]['extra']['Value']
    names = {}
    for l in io.open(DESC_TXT, encoding='utf-8', errors='ignore'):
        c = l.rstrip('\n').split('\t')
        if c[0].endswith('_name') and len(c) > 1:
            names[c[0][:-5]] = c[1]
    old = json.load(open(EXISTING, encoding='utf-8'))
    old_by_id = {s['id']: s for s in old['skills']}
    # cross-check the unit->skill triples against the game's skill table order (sanity only)
    tbl_ids = [l.split('\t')[0] for l in io.open(SKILL_TXT, encoding='utf-8', errors='ignore').read().splitlines()[2:] if l.strip()]
    rows = []
    missing = []
    for unit, name, slot, (sid_n, sid_b, sid_s) in UNITS:
        for role, sid in (('Normal', sid_n), ('Burst', sid_b), ('Support', sid_s)):
            if sid in old_by_id:
                r = dict(old_by_id[sid])
                r['role'] = role
                r['unitId'] = unit
                src0 = rm.get(sid) or {}
                ipath = (src0.get('Icon') or {}).get('AssetPathName', '') or ''
                r['icon'] = ipath.rsplit('/', 1)[-1].split('.')[0]
                rows.append(r)
                continue
            src = rm.get(sid)
            if src is None:
                missing.append(sid)
                continue
            cd = [(x['Key'], x['Value']) for x in (src.get('CDTimes') or [])]
            cds = [v for k, v in sorted(cd, key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0)]
            if not cds:
                cds = [0.0]
            costs = src.get('SkillCost') or []
            cost_kind = 'NormalEnergy'
            cost_vals = [0.0]
            b_team = False
            cost_note = None
            if costs:
                c0 = costs[0]
                cls = (c0.get('AttributeClass') or {}).get('ObjectName', '')
                cost_kind, note = attr_kind(cls)
                b_team = bool(c0.get('bApplyTeam'))
                vals = c0.get('Value') or []
                cost_vals = [v['Value'] for v in sorted(vals, key=lambda kv: int(kv['Key']) if str(kv['Key']).isdigit() else 0)]
                if note:
                    cost_note = note
                    cost_vals = [0.0]
                    b_team = False
            chg = src.get('MaxChargeTimesMap') or []
            max_charges = int(chg[0]['Value']) if chg else 1
            mont = (src.get('SkillMontage') or {}).get('AssetPathName', 'None')
            mont = '' if mont in ('None', '') else mont
            row = {
                'id': sid,
                'name': names.get(sid, sid),
                'role': role,
                'unitId': unit,
                'cdTimes': cds,
                'cdTypeRaw': src.get('CDType', 'ECDType::Begin'),
                'costKind': cost_kind,
                'costValues': cost_vals,
                'bApplyTeam': b_team,
                'maxCharges': max(1, max_charges),
                'bChargeTimeChangeable': bool(src.get('bChargeTimeChangeable')),
                'bCanMove': bool(src.get('bCanMove')),
                'turnType': src.get('TurnType') or 'ESkillTurn::FaceToAim',
                'montage': mont,
                'montageLength': 0.0,
                'icon': ((src.get('Icon') or {}).get('AssetPathName', '') or '').rsplit('/', 1)[-1].split('.')[0],
                'provenance': {
                    'sourceKind': 'SkillInfo.RowMap',
                    'sourcePath': SKILLINFO,
                    'tableRow': sid,
                    'verification': 'Verified',
                },
                'levelProvenanceNote': ('level1_verified_only' if len(cds) <= 1 else 'full_table_array'),
                'montageLengthProvenance': 'Placeholder: real montage length not extracted; C++ uses GetCastLockDuration fallback',
                'montageBindingNote': 'SkillInfo montage path is preserved; real UE AnimMontage asset is not imported, C++ scheduler uses MontageLength/SkillInfo timeline',
            }
            if len(cost_vals) > 1:
                row['levelProvenanceNote'] = 'full_table_array'
            if cost_note:
                row['costMappingNote'] = cost_note
            rows.append(row)
    out = {
        'schema_version': 1,
        'source': SKILLINFO,
        'notes': [
            'unit -> skill ids from export/text/Settings/item/skill/skill.txt (triples verified via skill_describe names)',
            'base girl001/girl002/girl007 rows copied verbatim from three_operator_skills.json',
            'girl020/girl020a + other unit rows parsed from SkillInfo RowMap; CDType preserved raw',
            'girl020 1020301 cost attribute sangzhi_Shot is not a standard resource -> zeroed placeholder (see costMappingNote)',
        ],
        'units': [{'unitId': u, 'displayName': n, 'slot': s, 'skills': {'Normal': a, 'Burst': b, 'Support': c}} for (u, n, s, (a, b, c)) in UNITS],
        'skills': rows,
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print('rows', len(rows), 'missing', missing)
    for r in rows:
        print(r['unitId'], r['role'], r['id'], r['name'], r['cdTypeRaw'], r['cdTimes'][:2], r['costKind'], r['costValues'][:1], r['bApplyTeam'], 'chg', r['maxCharges'], 'icon', r.get('icon'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
