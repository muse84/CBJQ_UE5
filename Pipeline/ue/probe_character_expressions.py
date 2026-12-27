# -*- coding: utf-8 -*-
"""Verify source PSA expression clips against the 44-bone face skeletons (local, no UE launch).

Outputs Evidence/m6/character_expression/probe_psa.json + gap.md. Mirrors the actorX parser
used by import_team3_faces.py / import_package.py (8 floats per bone/frame: pos3 quat4 time1).
"""
import datetime
import json
import math
import os
import struct

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_expression')
CONFIG = {
    'girl001': {
        'skel_key': 'girl001_face',
        'skel': '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade_Skeleton',
        'mesh': '/Game/Girl001/Upgrade/Face/girl001_face01_skm/SkeletalMeshes/Girl001FaceUpgrade',
        'dlg_dir': r'G:\cbjq_recon\anka_pack\animations\girl001_01\AnimPart00',
        'dlg_prefix': 'girl001_01_house_dialogue_',
        'dlg': ['stand01', 'smile01', 'happy01', 'angry01', 'complain01', 'doubt01', 'serious01', 'talk01', 'rest_idle01', 'amaze'],
        'extra_dlg': [],
        'bc_dir': r'G:\cbjq_recon\anka_pack\animations\girl001a\AnimPart00',
        'bc_prefix': 'girl001a_',
        'bc': ['b_stand01', 'c_stand01'],
        'gacha': [('show01', r'G:\cbjq_recon\anka_pack\animations\girl001a\AnimPart00\girl001a_face_gacha_show01.psa')],
    },
    'girl002': {
        'skel_key': 'girl002_face',
        'skel': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face_Skeleton',
        'mesh': '/Game/CBJQ/Operators/girl002/Meshes/girl002_Face',
        'dlg_dir': r'G:\cbjq_recon\work\characters_unpack\anims\girl002_01\AnimPart00',
        'dlg_prefix': 'girl002_01_house_dialogue_',
        'dlg': ['stand01', 'smile01', 'happy01', 'angry01', 'complain01', 'doubt01', 'serious01', 'talk01', 'rest_idle01', 'amaze'],
        'extra_dlg': ['sluggish_idle01'],
        'bc_dir': r'G:\cbjq_recon\work\characters_unpack\anims\girl002a\AnimPart00',
        'bc_prefix': 'girl002a_',
        'bc': ['b_stand01', 'c_stand01'],
        'gacha': [('show01', r'G:\cbjq_recon\work\characters_unpack\anims\girl002a\AnimPart00\girl002a_face_gacha_show01.psa'),
                  ('show02', r'G:\cbjq_recon\work\characters_unpack\anims\girl002b\AnimPart00\girl002b_face_gacha_show02.psa'),
                  ('show03', r'G:\cbjq_recon\work\characters_unpack\anims\girl002b\AnimPart00\girl002b_face_gacha_show03.psa')],
    },
    'girl007': {
        'skel_key': 'girl007_face',
        'skel': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face_Skeleton',
        'mesh': '/Game/CBJQ/Operators/girl007/Meshes/girl007_Face',
        'dlg_dir': r'G:\cbjq_recon\work\characters_unpack\anims\girl007_01\AnimPart00',
        'dlg_prefix': 'girl007_01_house_dialogue_',
        'dlg': ['stand01', 'smile01', 'happy01', 'angry01', 'complain01', 'doubt01', 'serious01', 'talk01', 'rest_idle01', 'amaze'],
        'extra_dlg': ['satisfy', 'snacks_idle01'],
        'bc_dir': r'G:\cbjq_recon\work\characters_unpack\anims\girl007a\AnimPart00',
        'bc_prefix': 'girl007a_',
        'bc': ['b_stand01', 'c_stand01'],
        'gacha': [('show01', r'G:\cbjq_recon\work\characters_unpack\anims\girl007a\AnimPart00\girl007a_face_gacha_show01.psa'),
                  ('show02', r'G:\cbjq_recon\work\characters_unpack\anims\girl007a\AnimPart00\girl007a_face_gacha_show02.psa'),
                  ('show03', r'G:\cbjq_recon\work\characters_unpack\anims\girl007a\AnimPart00\girl007a_face_gacha_show03.psa')],
    },
}


def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds != 120 or nb <= 0:
        raise RuntimeError('unexpected PSA layout ds=%s nb=%s' % (ds, nb))
    names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
        raise RuntimeError('PSA count mismatch tb=%s kq=%s nf=%s nb=%s rate=%s' % (tb, kq, nf, nb, rate))
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    frames = [[arr[f * nb * 8 + b * 8:f * nb * 8 + b * 8 + 8] for b in range(nb)] for f in range(nf)]
    return names, nf, rate, frames


def qangle(a, b):
    dot = abs(sum(x * y for x, y in zip(a, b)))
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def analyze(path, expected_names):
    if not os.path.exists(path):
        return {'ok': False, 'error': 'missing source file'}
    names, nf, rate, frames = parse_psa(path)
    missing = sorted(set(expected_names) - set(names))
    extra = sorted(set(names) - set(expected_names))
    duration = (nf - 1) / rate
    # first/last pose delta (loopability hint; engine loop is explicit PlayAnimation flag anyway)
    loop_pos = 0.0
    loop_rot = 0.0
    for bi in range(len(names)):
        a, b = frames[0][bi], frames[-1][bi]
        loop_pos = max(loop_pos, math.sqrt(sum((a[k] - b[k]) ** 2 for k in range(3))))
        loop_rot = max(loop_rot, qangle(a[3:7], b[3:7]))
    lids = [bi for bi, n in enumerate(names) if n.startswith('upperLidMain') or n.startswith('lowerLidMain')]
    lid_motion = 0.0
    lid_moving = 0
    for bi in lids:
        dmax = 0.0
        for f in range(1, nf):
            dmax = max(dmax, qangle(frames[0][bi][3:7], frames[f][bi][3:7]))
        lid_motion = max(lid_motion, dmax)
        if dmax > 1.0:
            lid_moving += 1
    jaw_motion = 0.0
    for bi, n in enumerate(names):
        if n == 'JawJoint_M':
            for f in range(1, nf):
                jaw_motion = max(jaw_motion, qangle(frames[0][bi][3:7], frames[f][bi][3:7]))
    return {
        'ok': len(missing) == 0 and len(extra) == 0 and nf > 1,
        'bones': len(names), 'frames': nf, 'rate': rate, 'durationSec': round(duration, 4),
        'missingBones': missing, 'extraBones': extra,
        'loopPoseDeltaPosCm': round(loop_pos, 4), 'loopPoseDeltaRotDeg': round(loop_rot, 2),
        'eyelidBones': len(lids), 'eyelidMovingBones': lid_moving,
        'eyelidMaxMotionDeg': round(lid_motion, 2), 'jawMaxMotionDeg': round(jaw_motion, 2),
        'source': path,
    }


def main():
    os.makedirs(EVID, exist_ok=True)
    bones_doc = json.load(open(os.path.join(ROOT, 'Evidence', 'm6', 'character_life', 'probe_bones_names.json'), encoding='utf-8'))
    out = {'time': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'ok': True, 'girls': {}, 'errors': [], 'warnings': []}
    for girl, cfg in CONFIG.items():
        expected = bones_doc['skeletons'][cfg['skel_key']]['bones']
        rec = {'skeleton': cfg['skel'], 'expectedBones': len(expected), 'animDir': '/Game/CBJQ/Characters/%s/Anims/Face' % girl, 'clips': []}
        items = []
        for suffix in cfg['dlg'] + cfg['extra_dlg']:
            items.append(('dlg', '%s_dlg_%s' % (girl, suffix), os.path.join(cfg['dlg_dir'], cfg['dlg_prefix'] + suffix + '.psa')))
        for suffix in cfg['bc']:
            items.append(('stand', '%s_dlg_%s' % (girl, suffix), os.path.join(cfg['bc_dir'], cfg['bc_prefix'] + suffix + '.psa')))
        for suffix, path in cfg['gacha']:
            items.append(('gacha', '%s_gacha_%s' % (girl, suffix), path))
        for group, asset, path in items:
            row = {'group': group, 'asset': asset, 'assetPath': rec['animDir'] + '/' + asset}
            try:
                row.update(analyze(path, expected))
            except Exception as e:
                row.update({'ok': False, 'error': '%s: %s' % (type(e).__name__, e), 'source': path})
            rec['clips'].append(row)
            if not row.get('ok'):
                out['ok'] = False
                out['errors'].append('%s: %s' % (asset, row.get('error') or 'bone mismatch'))
            print(girl, asset, 'ok', row.get('ok'), 'bones', row.get('bones'), 'dur', row.get('durationSec'),
                  'loopRot', row.get('loopPoseDeltaRotDeg'), 'lidMove', row.get('eyelidMovingBones'), row.get('eyelidMaxMotionDeg'))
        out['girls'][girl] = rec
    with open(os.path.join(EVID, 'probe_psa.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    lines = ['# character_expression 盘点 — 原版 44 骨表情 PSA（2026-12-27）', '',
             '探针：`Pipeline/ue/probe_character_expressions.py` → `probe_psa.json`。期望骨骼集合取自 `Evidence/m6/character_life/probe_bones_names.json` 的三槽 Face 骨架（各 44 骨）。',
             '', 'PSA 格式没有 loop 标志；循环由 UE 运行时 `PlayAnimation(anim, true)` 显式决定。`loopPoseDeltaRotDeg` 是首末帧最大骨骼旋转差（仅作首尾衔接提示）；`eyelidMovingBones` 是 16 根眼睑骨中帧间旋转 >1° 的骨数（用于判断动画自带眨眼/眼睑运动）。', '']
    for girl, rec in out['girls'].items():
        lines += ['## %s（期望 %d 骨，目标 `%s/`）' % (girl, rec['expectedBones'], rec['animDir']), '',
                  '| 组 | 资产名 | 源 PSA | 骨数 | 帧/率 | 时长 s | 首末旋转差° | 眼睑动骨/16 | 眼睑最大° | 颌最大° | 结果 |',
                  '|---|---|---|---:|---|---:|---:|---:|---:|---:|---|']
        for c in rec['clips']:
            lines.append('| %s | `%s` | `%s` | %s | %s/%s | %s | %s | %s | %s | %s | %s |' % (
                c.get('group'), c.get('asset'), os.path.basename(c.get('source', '')), c.get('bones', ''),
                c.get('frames', ''), c.get('rate', ''), c.get('durationSec', ''), c.get('loopPoseDeltaRotDeg', ''),
                c.get('eyelidMovingBones', ''), c.get('eyelidMaxMotionDeg', ''), c.get('jawMaxMotionDeg', ''),
                'OK' if c.get('ok') else ('ERR ' + str(c.get('error')))))
        lines.append('')
    lines += ['## 结论/缺口', '',
              '- 三槽所有列入的表情与 b/c/gacha show 均按 44 骨解析；bone 名集合与现有 Face 骨架完全一致才可导入（逐项见上表/JSON）。',
              '- 导入目标：`/Game/CBJQ/Characters/<girl>/Anims/Face/<girl>_dlg_* / <girl>_gacha_show0N`；不重导网格/骨架，不改贴图/材质。',
              '- 当前实际播放 `a_stand01` 来自 `Game/Girl001/Upgrade/Face/Animations/FA_a_stand01`（girl001）与 `Game/CBJQ/Operators/<girl>/Animations/Face/<girl>_a_stand01`（002/007）；保留作开场/展示与预设默认。',
              '- `rest_idle01` 等 idle 是否自带眨眼以表中 `eyelidMovingBones > 0` 为准；运行时播放任何表情时关闭程序化 blink，避免二次旋转。',
              '- girl002 的 gacha show02/03 取自 `anims/girl002b/AnimPart00/girl002b_face_gacha_show02/03.psa`（源目录存在；背景提到 girl002b_02 但实际目录是 girl002b，脚本按实际存在的文件验证；缺则记录）。',
              '- 头部/眼睑骨名沿用原版 PSA；不含 MorphTarget；若未来播放 Body 全身动画需关闭程序化 Body idle（本轮不播 Body 表情资产）。']
    if out['errors']:
        lines += ['', '## 未通过项', ''] + ['- ' + e for e in out['errors']]
    with open(os.path.join(EVID, 'gap.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('probe_psa ok=', out['ok'], 'errors=', len(out['errors']))


if __name__ == '__main__':
    main()
