# -*- coding: utf-8 -*-
"""Inventory eye bones / expression eye motion + current eye material slots for Eye V3 (local Python)."""
import json
import math
import os
import struct

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.path.join(ROOT, 'Evidence', 'm6', 'character_expression', 'probe_psa.json')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_eye_v3')
BONES = json.load(open(os.path.join(ROOT, 'Evidence', 'm6', 'character_life', 'probe_bones_names.json'), encoding='utf-8'))
EXTRA_A = {
    'girl001': r'G:\cbjq_recon\anka_pack\animations\girl001a\AnimPart00\girl001a_a_stand01.psa',
    'girl002': r'G:\cbjq_recon\work\characters_unpack\anims\girl002a\AnimPart00\girl002a_a_stand01.psa',
    'girl007': r'G:\cbjq_recon\work\characters_unpack\anims\girl007a\AnimPart00\girl007a_a_stand01.psa',
}


def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    return names, nf, rate, arr


def qang(a, b):
    dot = abs(sum(x * y for x, y in zip(a, b)))
    dot = max(-1.0, min(1.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def eye_motion(path):
    names, nf, rate, arr = parse_psa(path)
    nb = len(names)
    out = {}
    for bi, n in enumerate(names):
        if 'EyeJoint' in n or 'IrisJoint' in n or 'PupilJoint' in n:
            mx = 0.0
            for f in range(1, nf):
                a = arr[bi * 8 + 3:bi * 8 + 7]
                b = arr[f * nb * 8 + bi * 8 + 3:f * nb * 8 + bi * 8 + 7]
                mx = max(mx, qang(a, b))
            out[n] = round(mx, 3)
    return out, round((nf - 1) / rate, 4)


def main():
    os.makedirs(EVID, exist_ok=True)
    probe = json.load(open(SRC, encoding='utf-8'))
    out = {'ok': True, 'eye_bones': {}, 'clips': {}, 'current_materials': {}, 'errors': []}
    for g in ('girl001', 'girl002', 'girl007'):
        key = g + '_face'
        names = BONES['skeletons'][key]['bones']
        eye_bones = [n for n in names if any(t in n for t in ('Eye', 'Iris', 'Pupil'))]
        out['eye_bones'][g] = eye_bones
        clips = []
        for c in probe['girls'][g]['clips']:
            motion, dur = eye_motion(c['source'])
            emax = max(motion.values()) if motion else 0.0
            clips.append({'asset': c['asset'], 'source': os.path.basename(c['source']), 'durationSec': dur,
                          'eyeMaxDeg': emax, 'eyeBoneMax': motion, 'drivesEye': emax > 0.5})
        p = EXTRA_A.get(g)
        if p and os.path.exists(p):
            motion, dur = eye_motion(p)
            emax = max(motion.values()) if motion else 0.0
            clips.append({'asset': g + '_a_stand01_legacy_source', 'source': os.path.basename(p), 'durationSec': dur,
                          'eyeMaxDeg': emax, 'eyeBoneMax': motion, 'drivesEye': emax > 0.5})
        out['clips'][g] = clips

    out['current_materials'] = {
        'master': '/Game/CBJQ/Characters/Materials/M_Char_Eye (ClearCoat 0.6 / ClearCoatRoughness 0.06, Specular 0.85, IrisGlow 0.06, CatchlightStrength 0.10, Fresnel catchlight, partition EyeRough)',
        'mi': {
            'girl001': '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_eye01_inst',
            'girl002': '/Game/CBJQ/Operators/Materials/MI_girl002_eye01_inst',
            'girl007': '/Game/CBJQ/Operators/Materials/MI_girl007_eye01_inst',
        },
        'textures': 'DiffuseTex=eye01_d, RoughnessTex=T_Char_<girl>_EyeRough_r, Normal none; no EyeDetail/Wet mask in cc791e5',
    }
    with open(os.path.join(EVID, 'probe_eye.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    lines = ['# character_eye_v3 盘点 — 眼骨 / 表情 eye 轨 / 当前材质（2026-12-27）', '',
             '探针：`Pipeline/ue/probe_character_eye_v3.py` → `probe_eye.json`。源表情来自 `Evidence/m6/character_expression/probe_psa.json`（46 个）+ a_stand01 源 PSA。', '',
             '## 眼骨', '']
    for g, bs in out['eye_bones'].items():
        lines.append('- **%s**：%s' % (g, ', '.join('`%s`' % x for x in bs)))
    lines += ['', '## 当前材质（ec89c9a）', '',
              '- 母材质 `/Game/CBJQ/Characters/Materials/M_Char_Eye`：MSM_CLEAR_COAT；ClearCoat 0.6 / ClearCoatRoughness 0.06；Specular 0.85；IrisGlow 0.06；Fresnel×CatchlightStrength 0.10 进 Emissive；RoughnessTex 分区 EyeRough（虹膜 0.09–0.12 / 瞳孔 0.06 / 巩膜 0.20 / 眼睑周边 0.30）。',
              '- MI：girl001 `MI_UpgradeFace_girl001_eye01_inst`；girl002 `MI_girl002_eye01_inst`；girl007 `MI_girl007_eye01_inst`；均挂 `DiffuseTex=eye01_d`、`RoughnessTex=T_Char_<g>_EyeRough_r`。',
              '- 贴图 UV 布局（512）：中央大圆为虹膜/瞳孔，左下大白块为巩膜；无 limbus 暗环/巩膜血丝/泪线湿润 mask。', '',
              '## 各表情 eye 骨最大旋转（帧内相对首帧，单位°；>0.5° 记为 drivesEye）', '',
              '| 槽 | 资产 | 源 | 时长 s | EyeJoint/Iris/Pupil 最大° | drivesEye |', '|---|---|---|---:|---:|---|']
    for g, clips in out['clips'].items():
        for c in clips:
            lines.append('| %s | `%s` | `%s` | %s | %s | %s |' % (
                g, c['asset'], c['source'], c['durationSec'], c['eyeMaxDeg'], 'YES' if c['drivesEye'] else 'no'))
        lines.append('')
    # Key decision lines
    lines += ['## 结论与 saccade 冲突规则', '']
    for g, clips in out['clips'].items():
        by = {c['asset'].split('_')[-1] if 'legacy' not in c['asset'] else 'a_stand01': c for c in clips}
        rest = next((c for c in clips if c['asset'].endswith('rest_idle01')), None)
        a = next((c for c in clips if c['asset'].endswith('a_stand01_legacy_source')), None)
        lights = [c for c in clips if any(c['asset'].endswith('_' + x) for x in ('smile01', 'happy01', 'doubt01', 'stand01'))]
        lines.append('- **%s**：rest_idle01 eye 最大 %.3f°（drivesEye=%s）；a_stand01 源 %.3f°（%s）；轻表情 smile/happy/doubt/stand01 max %s°。' % (
            g, rest['eyeMaxDeg'] if rest else -1, rest['drivesEye'] if rest else '?', a['eyeMaxDeg'] if a else -1, a['drivesEye'] if a else '?',
            '/'.join('%.2f' % c['eyeMaxDeg'] for c in lights)))
    lines += ['', '- 因此 saccade 仅在 face 状态为 `idle`（`rest_idle01`，且 CVar 开启、非 preset/forced）时启用；`idle_light` 轻表情若 `drivesEye=true` 则同样关闭；任何 `dlg_*`/`a_stand01`/gacha/预设/强制表情 saccade=0，避免与 eye 骨已有旋转叠加（细化规则由 C++ `EyeSaccadeAllowed` 与探针数据给出）。',
              '- 实现将旋转 `EyeJoint_L/R` 的子树（共轭同向 yaw/pitch，±1–2°），不改 blink；眼睑与眼球子树互不覆盖。']
    with open(os.path.join(EVID, 'gap.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('ok', out['ok'])
    for g, clips in out['clips'].items():
        rest = next((c for c in clips if c['asset'].endswith('rest_idle01')), None)
        a = next((c for c in clips if c['asset'].endswith('a_stand01_legacy_source')), None)
        lights = [(c['asset'].split('_')[-1], c['eyeMaxDeg']) for c in clips if any(c['asset'].endswith('_' + x) for x in ('smile01', 'happy01', 'doubt01', 'stand01'))]
        print(g, 'rest', rest['eyeMaxDeg'] if rest else None, 'a', a['eyeMaxDeg'] if a else None, 'lights', lights)


if __name__ == '__main__':
    main()
