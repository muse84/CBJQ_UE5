# -*- coding: utf-8 -*-
"""Build the skill text table (C audit): 10 units x 3 skills = 30 rows.
Reads (read-only) skill_describe.txt / skill_tips.txt / skill.txt and local unit_skills.json +
Evidence/m6/skill_anim_b/{montage_report_v2.json, probe_skill_anims_v2.json, import_report_v2.json}.
Writes Evidence/m6/skill_anim_c/{skill_text.json, skill_text.md}."""
import csv
import io
import json
import os
import re

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
RECON = r'G:\cbjq_recon'
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_c')
os.makedirs(OUT, exist_ok=True)
TB = os.path.join(ROOT, 'Evidence', 'm6', 'skill_anim_b')


def load_table(path):
    rows = {}
    with io.open(path, 'r', encoding='utf-8-sig', errors='replace', newline='') as f:
        lines = f.read().splitlines()
    # header row contains Key + zh_CN
    hdr_idx = 0
    for i, l in enumerate(lines[:6]):
        if l.startswith('Key\t'):
            hdr_idx = i
            break
    rdr = csv.reader(lines[hdr_idx:], delimiter='\t', quoting=csv.QUOTE_NONE)
    hdr = next(rdr)
    for parts in rdr:
        if not parts:
            continue
        key = parts[0].strip()
        if not key or key.startswith('xxx_'):
            continue
        rec = {}
        for i, h in enumerate(hdr):
            rec[h] = parts[i] if i < len(parts) else ''
        rows[key] = rec
    return rows


def strip_tags(s):
    if not s:
        return ''
    s = s.replace('\\n', '\n')
    s = re.sub(r'<[^>]*>', '', s)
    return s.strip()


def main():
    us = json.load(open(os.path.join(ROOT, 'CBJQ', 'Content', 'CBJQ', 'Config', 'unit_skills.json'), encoding='utf-8'))
    desc = load_table(os.path.join(RECON, 'export', 'text', 'Settings', 'all_language', 'ui', 'skill_describe.txt'))
    tips = load_table(os.path.join(RECON, 'export', 'text', 'Settings', 'all_language', 'ui', 'skill_tips.txt'))
    mont = json.load(open(os.path.join(TB, 'montage_report_v2.json'), encoding='utf-8'))
    probe = json.load(open(os.path.join(TB, 'probe_skill_anims_v2.json'), encoding='utf-8'))
    imp = json.load(open(os.path.join(TB, 'import_report_v2.json'), encoding='utf-8'))

    out = []
    for s in us['skills']:
        uid = s['id']
        role = s['role']
        unit = s['unitId']

        def pick(tbl, suffix):
            r = tbl.get('%s_%s' % (uid, suffix))
            if not r:
                return None
            return {'zh_CN': r.get('zh_CN', ''), 'en_US': r.get('en_US', '')}

        nm = pick(desc, 'name') or pick(tips, 'name') or {}
        des = pick(desc, 'des') or pick(tips, 'des') or {}
        brief = pick(desc, 'brief') or pick(tips, 'brief') or {}
        value = pick(desc, 'value') or pick(tips, 'value') or {}
        mr = mont['units'].get(unit, {}).get('roles', {}).get(role, {})
        pr = probe['units'].get(unit, {}).get('roles', {}).get(role, {})
        probe_clips = {c['base']: c for c in pr.get('clips', [])}
        segs = []
        for seg, ts in zip(mr.get('segments', []), mr.get('trackSegments', [])):
            pc = probe_clips.get(seg.get('base'), {})
            segs.append({
                'src': seg.get('src'), 'base': seg.get('base'), 'assetPath': seg.get('assetPath'),
                'playLength': seg.get('playLength'), 'startPos': ts.get('startPos'), 'animEndTime': ts.get('animEndTime'),
                'sourcePath': pc.get('path'), 'sourceDurationSec': pc.get('durationSec'), 'frames': pc.get('frames'),
                'rootBoneFirstLastDelta': pc.get('rootBoneFirstLastDelta'), 'loopByFirstLast': pc.get('loopByFirstLast'),
            })
        row = {
            'unit': unit, 'role': role, 'skillId': uid,
            'name_zh': strip_tags(nm.get('zh_CN', '')) or s.get('name'),
            'des_zh': strip_tags(des.get('zh_CN', '')),
            'brief_zh': strip_tags(brief.get('zh_CN', '')),
            'value_zh': strip_tags(value.get('zh_CN', '')),
            'name_en': strip_tags(nm.get('en_US', '')),
            'des_en': strip_tags(des.get('en_US', '')),
            'brief_en': strip_tags(brief.get('en_US', '')),
            'textFound': {'name': bool(nm), 'des': bool(des), 'brief': bool(brief), 'value': bool(value)},
            'unit_skills': {'name': s.get('name'), 'montage': s.get('montage'), 'montageLength': s.get('montageLength'),
                            'bCanMove': s.get('bCanMove'), 'turnType': s.get('turnType'), 'costKind': s.get('costKind'),
                            'cdTimes': s.get('cdTimes'), 'costValues': s.get('costValues'), 'cdTypeRaw': s.get('cdTypeRaw')},
            'montage': {'path': mr.get('montagePath'), 'ok': mr.get('ok'), 'numSegments': mr.get('numSegments'),
                        'rateScale': mr.get('rateScale'), 'playLength': mr.get('playLength'), 'effectiveLength': mr.get('effectiveLength'),
                        'targetLength': mr.get('targetLength'), 'numSections': mr.get('numSections'),
                        'slotNames': mr.get('slotNames')},
            'segments': segs,
            'probeMain': pr.get('main'),
            'probePlanNote': pr.get('planNote'),
            'probeCandidateClips': [{'base': c['base'], 'durationSec': c.get('durationSec'), 'frames': c.get('frames'),
                                      'rootBoneFirstLastDelta': c.get('rootBoneFirstLastDelta'), 'loopByFirstLast': c.get('loopByFirstLast')}
                                     for c in pr.get('clips', [])],
        }
        out.append(row)

    json.dump({'ok': True, 'rows': out}, open(os.path.join(OUT, 'skill_text.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    L = ['# 技能文案 × 现 Montage 段表（10 角色 × 3 技能 = 30）', '',
         '数据源（只读）：`skill_describe.txt`（zh_CN/en_US，去 `<span>` 标签）、`skill_tips.txt`、本地 `unit_skills.json`、'
         '`Evidence/m6/skill_anim_b/{montage_report_v2.json, probe_skill_anims_v2.json}`。', '',
         '> 描述中的 `{1}` 等仅为占位符，不含秒数/帧号；时长真值仍仅 girl001 base 3 技能（0.9667/4.2333/0.7808s）。', '']
    cur_unit = None
    for r in out:
        if r['unit'] != cur_unit:
            cur_unit = r['unit']
            L.append('## %s' % cur_unit)
            L.append('')
        m = r['montage']
        L.append('### %s / %s  `%s`  「%s」' % (r['unit'], r['role'], r['skillId'], r['name_zh']))
        L.append('- **文案 _des（zh_CN）**：%s' % (r['des_zh'].replace('\n', ' / ') if r['des_zh'] else '（无）'))
        L.append('- **_brief**：%s' % (r['brief_zh'].replace('\n', ' / ') if r['brief_zh'] else '（无）'))
        L.append('- **_value**：%s' % (r['value_zh'][:160] if r['value_zh'] else '（无）'))
        L.append('- **en_US _des**：%s' % (r['des_en'].replace('\n', ' / ')[:400] if r['des_en'] else '（无）'))
        L.append('- **现 montage**：`%s` segs=%s rate=%s playLength=%s effectiveLength=%s target=%s sections=%s slots=%s' % (
            m['path'], m['numSegments'], m['rateScale'], m['playLength'], m['effectiveLength'], m['targetLength'], m['numSections'], m['slotNames']))
        for i, sg in enumerate(r['segments']):
            L.append('  - seg%d `%s` start=%s end=%s len=%s | src dur=%s frames=%s rootD=%s loop=%s | `%s`' % (
                i + 1, sg['base'], sg['startPos'], sg['animEndTime'], sg['playLength'],
                sg['sourceDurationSec'], sg['frames'], sg['rootBoneFirstLastDelta'], sg['loopByFirstLast'], sg['sourcePath']))
        L.append('- **probe 候选**：%s' % ', '.join('%s(%.3fs)' % (c['base'].split('_wp')[-1] if '_wp' in c['base'] else c['base'], c['durationSec']) for c in r['probeCandidateClips']))
        L.append('')
    open(os.path.join(OUT, 'skill_text.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('rows', len(out), 'des missing', sum(1 for r in out if not r['des_zh']))


if __name__ == '__main__':
    main()
