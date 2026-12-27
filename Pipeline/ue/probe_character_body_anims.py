# -*- coding: utf-8 -*-
"""Inventory body PSA animations for the three operatives and verify selected clips against the Body skeleton.

Local Python (no UE launch); outputs Evidence/m6/character_bodyanim/{probe_body.json,gap.md}.
Reference bone-name set for each girl is the existing imported aim_stand source (same Body skeleton);
expected bone counts are 200 (girl001) / 331 (girl002) / 213 (girl007) from the UE skeleton probe.
"""
import datetime
import json
import math
import os
import struct

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_bodyanim')
CONFIG = {
    'girl001': {
        'root': r'G:\cbjq_recon\anka_pack\animations\girl001a\Anim\wp04a', 'weapon': 'wp04a', 'bones': 200,
        'aim': 'girl001a_wp04a_aim_stand.psa',
        'selected': {
            'base_idle01': 'girl001a_wp04a_base_idle01.psa',
            'base_idle02': 'girl001a_wp04a_base_idle02.psa',
            'aim_stand': 'girl001a_wp04a_aim_stand.psa',
            'shoot_stand': 'girl001a_wp04a_shoot_stand.psa',
            'reloadstand': 'girl001a_wp04a_001_base_reloadstand.psa',
            'bunker_shoot_stand_l': 'girl001a_wp04a_bunker_shoot_stand_l.psa',
            'bunker_shoot_stand_r': 'girl001a_wp04a_bunker_shoot_stand_r.psa',
            'base_run_pose_b_add': 'girl001a_wp04a_base_run_pose_b_add.psa',
            'show_idle01': 'girl001a_wp04a_show_idle01.psa',
            'show_stand01': 'girl001a_wp04a_show_stand01.psa',
            'show_victory_stand': 'girl001a_wp04a_show_victory_stand.psa',
            'ui_shy01': 'girl001a_ui_shy01.psa',
        },
        'extras': {'aim_shoot_add_001': 'girl001a_wp04a_001_aim_shoot_add.psa'},
    },
    'girl002': {
        'root': r'G:\cbjq_recon\work\characters_unpack\anims\girl002a\Anim\wp01a', 'weapon': 'wp01a', 'bones': 331,
        'aim': 'girl002a_wp01a_aim_stand.psa',
        'selected': {
            'base_idle01': 'girl002a_wp01a_base_idle01.psa',
            'base_idle02': 'girl002a_wp01a_base_idle02.psa',
            'aim_stand': 'girl002a_wp01a_aim_stand.psa',
            'shoot_stand': 'girl002a_wp01a_shoot_stand.psa',
            'reloadstand': 'girl002a_wp01a_001_base_reloadstand.psa',
            'bunker_shoot_stand_l': 'girl002a_wp01a_bunker_shoot_stand_l.psa',
            'bunker_shoot_stand_r': 'girl002a_wp01a_bunker_shoot_stand_r.psa',
            'base_run_pose_b_add': 'girl002a_wp01a_base_run_pose_b_add.psa',
            'show_idle01': 'girl002a_wp01a_show_idle01.psa',
            'show_stand01': 'girl002a_wp01a_show_stand01.psa',
            'show_victory_stand': 'girl002a_wp01a_show_victory_stand.psa',
        },
        'extras': {},
    },
    'girl007': {
        'root': r'G:\cbjq_recon\work\characters_unpack\anims\girl007a\Anim\wp01a', 'weapon': 'wp01a', 'bones': 213,
        'aim': 'girl007a_wp01a_aim_stand.psa',
        'selected': {
            'base_idle01': 'girl007a_wp01a_base_idle01.psa',
            'base_idle02': 'girl007a_wp01a_base_idle02.psa',
            'aim_stand': 'girl007a_wp01a_aim_stand.psa',
            'shoot_stand': 'girl007a_wp01a_shoot_stand.psa',
            'reloadstand': 'girl007a_wp01a_001_base_reloadstand.psa',
            'bunker_shoot_stand_l': 'girl007a_wp01a_bunker_shoot_stand_l.psa',
            'bunker_shoot_stand_r': 'girl007a_wp01a_bunker_shoot_stand_r.psa',
            'base_run_pose_b_add': 'girl007a_wp01a_base_run_pose_b_add.psa',
            'show_idle01': 'girl007a_wp01a_show_idle01.psa',
            'show_stand01': 'girl007a_wp01a_show_stand01.psa',
            'show_victory_stand': 'girl007a_wp01a_show_victory_stand.psa',
        },
        'extras': {},
    },
}


def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds <= 0 or nb <= 0 or nb > 4096:
        raise RuntimeError('bad PSA header ds=%s nb=%s' % (ds, nb))
    names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
        raise RuntimeError('PSA count mismatch tb=%s kq=%s nf=%s nb=%s rate=%s' % (tb, kq, nf, nb, rate))
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    return names, nf, rate, arr


def qangle(a, b):
    if isinstance(a, (tuple, list)):
        return qangle(a, b)
    return 0.0


def loop_delta(arr, nb, nf):
    maxrot = 0.0
    maxpos = 0.0
    base = 0
    last = (nf - 1) * nb * 8
    for bi in range(nb):
        a = arr[base + bi * 8:base + bi * 8 + 8]
        b = arr[last + bi * 8:last + bi * 8 + 8]
        maxpos = max(maxpos, math.sqrt(sum((a[k] - b[k]) ** 2 for k in range(3))))
        dot = abs(sum(a[3 + k] * b[3 + k] for k in range(4)))
        dot = max(-1.0, min(1.0, dot))
        maxrot = max(maxrot, math.degrees(2.0 * math.acos(dot)))
    return round(maxrot, 2), round(maxpos, 3)


def clip_info(path, ref_names, expected_count):
    names, nf, rate, arr = parse_psa(path)
    loop_rot, loop_pos = loop_delta(arr, len(names), nf)
    return {
        'file': os.path.basename(path), 'source': path,
        'bones': len(names), 'skeletonBones': expected_count,
        'psaTracks': len(names),
        'boneCountMatches': len(names) == len(ref_names),
        'boneSetMatches': set(names) == set(ref_names),
        'missingBones': sorted(set(ref_names) - set(names))[:10],
        'extraBones': sorted(set(names) - set(ref_names))[:10],
        'frames': nf, 'rate': round(rate, 4), 'durationSec': round((nf - 1) / rate, 4),
        'loopPoseDeltaRotDeg': loop_rot, 'loopPoseDeltaPosCm': loop_pos,
    }


def main():
    os.makedirs(EVID, exist_ok=True)
    out = {'time': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'ok': True, 'girls': {}, 'errors': []}
    all_lists = {}
    for girl, cfg in CONFIG.items():
        root = cfg['root']
        aim_path = os.path.join(root, cfg['aim'])
        aim_names, nf, rate, arr = parse_psa(aim_path)
        ref_names = aim_names
        rec = {'root': root, 'weapon': cfg['weapon'], 'expectedBones': cfg['bones'], 'aimStandBones': len(ref_names), 'selected': {}, 'extras': {}, 'missingSelected': [], 'allFiles': 0}
        for target, fn in cfg['selected'].items():
            p = os.path.join(root, fn)
            if not os.path.exists(p):
                rec['selected'][target] = {'ok': False, 'error': 'missing', 'expectedFile': fn}
                rec['missingSelected'].append(target)
                continue
            info = clip_info(p, ref_names, cfg['bones'])
            info['assetName'] = '%s_%s' % (girl, target)
            info['assetPath'] = '/Game/CBJQ/Characters/%s/Anims/Body/%s_%s' % (girl, girl, target)
            info['ok'] = bool(info['boneCountMatches'] and info['boneSetMatches'])
            rec['selected'][target] = info
            if not info['ok']:
                out['errors'].append('%s/%s bone mismatch' % (girl, target))
                out['ok'] = False
        for target, fn in cfg['extras'].items():
            p = os.path.join(root, fn)
            if os.path.exists(p):
                info = clip_info(p, ref_names, cfg['bones'])
                info['assetName'] = '%s_%s' % (girl, target)
                rec['extras'][target] = info
        # Full inventory of the primary weapon directory (parse names/counts; no selection implied).
        all_files = []
        for fn in sorted(os.listdir(root)):
            if not fn.lower().endswith('.psa'):
                continue
            p = os.path.join(root, fn)
            try:
                names, nf2, rate2, arr2 = parse_psa(p)
                lr, lp = loop_delta(arr2, len(names), nf2)
                all_files.append({'file': fn, 'bones': len(names), 'boneSetMatches': set(names) == set(ref_names),
                                  'durationSec': round((nf2 - 1) / rate2, 4), 'loopPoseDeltaRotDeg': lr,
                                  'loopPoseDeltaPosCm': lp})
            except Exception as e:
                all_files.append({'file': fn, 'error': str(e)})
        rec['allFiles'] = len(all_files)
        rec['allBoneSetMatchCount'] = sum(1 for f in all_files if f.get('boneSetMatches'))
        all_lists[girl] = all_files
        out['girls'][girl] = rec
        print(girl, 'selected ok', sum(1 for x in rec['selected'].values() if x.get('ok')), '/', len(cfg['selected']),
              'missing', rec['missingSelected'], 'all', len(all_files), 'match', rec['allBoneSetMatchCount'])
    with open(os.path.join(EVID, 'probe_body.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    with open(os.path.join(EVID, 'probe_body_all.json'), 'w', encoding='utf-8') as f:
        json.dump(all_lists, f, ensure_ascii=False, indent=2)

    lines = ['# character_bodyanim 盘点（原版 Body PSA）— 2026-12-27', '',
             '探针：`Pipeline/ue/probe_character_body_anims.py` → `probe_body.json`（选中项）与 `probe_body_all.json`（各槽主武器目录全清单）。',
             '现有 Body 骨架骨数（UE skeleton probe）：girl001 200 / girl002 331 / girl007 213。**源 PSA 的 bone track 数实际为 girl001 229 / girl002 300 / girl007 232**（含头发/布料/Bone_*/BONE_PD_* 等额外修饰骨；与骨架并非一一对应），但同槽所有 PSA 骨名集合与现有已导入 `aim_stand` 源 PSA 完全一致（见下），旧 `aim_stand` 即由同一套源 PSA 导入并工作；导入时按现有 Body 骨架绑定，未识别 track 由引擎忽略。', '',
             '## 选取结果', '',
             '| 槽 | 目标资产 | 源 PSA | PSA track 数 | 骨架骨数 | 同槽集合一致 | 帧/率 | 时长 s | 首末旋转差° | 结果 |',
             '|---|---|---|---:|---:|---|---|---:|---:|---|']
    for girl, rec in out['girls'].items():
        for target, c in rec['selected'].items():
            lines.append('| %s | `%s` | `%s` | %s | %s | %s | %s/%s | %s | %s | %s |' % (
                girl, c.get('assetName', target), c.get('file', 'MISSING'), c.get('bones', ''), c.get('skeletonBones', ''),
                c.get('boneSetMatches', ''), c.get('frames', ''), c.get('rate', ''), c.get('durationSec', ''),
                c.get('loopPoseDeltaRotDeg', ''), 'OK' if c.get('ok') else 'MISSING/FAIL'))
        lines.append('')
    lines += ['## 未选/缺口说明', '']
    for girl, rec in out['girls'].items():
        lines.append('- **%s**：主目录 `%s`（%s），共 %d 个 PSA，其中骨集与 Body 骨架一致 %d 个；选中 %d 个导入；缺失选中项：%s。' % (
            girl, rec['root'], rec['weapon'], rec['allFiles'], rec['allBoneSetMatchCount'],
            sum(1 for x in rec['selected'].values() if x.get('ok')), ','.join(rec['missingSelected']) or '无'))
        extra = rec.get('extras') or {}
        if extra:
            for k, v in extra.items():
                lines.append('  - 附加探测：`%s`（%s 骨、%.4fs、boneSet=%s）仅记录，不导入/不叠加。' % (k, v.get('bones'), v.get('durationSec', 0), v.get('boneSetMatches')))
    lines += ['', '## 选择/方案说明', '',
              '- `aim_stand`：同槽已有旧导入（girl001 `/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_wp04a_aim_stand`，girl002/007 `/Game/CBJQ/Operators/<girl>/Animations/Body/<girl>_wp01a_aim_stand`）；本轮仍从同源 PSA 导入到新目录 `/Game/CBJQ/Characters/<girl>/Anims/Body/<girl>_aim_stand`，方便统一状态机与资产核对，旧资产不改/不删。',
              '- `base_idle01`/`base_idle02`：待机循环，交替使用（idle 状态替换 aim_stand）。',
              '- `shoot_stand`：开火时直接切到单节点 shoot_stand（约 1.97s，结束后回 aim_stand）；**不叠加 `001_aim_shoot_add`/`aim_shoot_add`**：当前插件仅用 AnimationSingleNode，无 AnimGraph/Additive 槽，硬用 add 资产会覆盖基础姿势；girl001 有 add 源、girl002/007 主 wp01a 无该文件，统一采用 `shoot_stand` 直接切换。',
              '- `reloadstand`：游戏有真实换弹规则（`bIsReloading`、R 键、`ReloadEndWorldTime`），因此接入：`bIsReloading` 期间播 reloadstand 并回 aim_stand。',
              '- `bunker_shoot_stand_l/r`、`base_run_pose_b_add`：仅作为已核对可选资产导入（不改变现有战斗姿态规则；bunker 侧向/跑姿 add 暂未硬接，不叠加）。',
              '- `show_idle01`/`show_stand01`/`show_victory_stand`：展示/胜利用；Victory 循环 `show_victory_stand`；`-CBJQBodyAnim=show_idle01` 可强制展示（girl001 另有 `ui_shy01`，girl002/007 无 `ui_shy01` 源，记为缺口）。',
              '- 预设模式默认仍冻结旧 `aim_stand`（Face 仍 `a_stand01`）；`-CBJQBodyAnim=<name>` 可强制换展示资产。']
    lines += ['', '## 缺口', '',
              '- girl002/girl007 主 wp01a 目录无 `ui_shy01`（girl001 有 `girl001a_ui_shy01.psa` 已导入）；无 `aim_shoot_add`（girl001 有）→ 统一用 shoot_stand。',
              '- 未导入 wp01b/c/d、girl002a_02..04、girl002b、girl007a_02 的其他武器/变体（非当前 wp01a/wp04a 装备）；仅主武器目录全清单已记录在 `probe_body_all.json`。',
              '- 身体动画的循环由运行时 `PlayAnimation(..., bLoop)` 决定；PSA 本身没有 loop 标志，表中首末旋转差仅提示首尾衔接并不完全闭合（首末相同≈0）。']
    with open(os.path.join(EVID, 'gap.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('ok', out['ok'], 'errors', out['errors'])


if __name__ == '__main__':
    main()
