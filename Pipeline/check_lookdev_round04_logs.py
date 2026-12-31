"""Round 04 log invariant check: A/B/A2 (full/half/face) must match on lights/PPV/scene/camera/materials/role/
outfit/freeze/animation; only the CBJQ_MAIN lookdev_hair lines (hair Roughness switch) may differ between A/A2 and B."""
import argparse
import io
import json
import os
import re
import hashlib

ROOT = r'G:\CBJQ_UE5'


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-round04-hair-eye')
    ap.add_argument('--roughness', default='0.52')
    return ap.parse_args()


ARGS = parse_args()
EVID = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
ROUGHNESS_S = f'{float(ARGS.roughness):.3f}'
PRESETS = ['full', 'half', 'face']
PHASES = ['A', 'B', 'A2']

PATTERNS = {
    'lookdev_light': re.compile(r'CBJQ_MAIN lookdev_light '),
    'lookdev_ppv': re.compile(r'CBJQ_MAIN lookdev_ppv '),
    'lookdev_scene': re.compile(r'CBJQ_MAIN lookdev_scene '),
    'lookdev_space': re.compile(r'CBJQ_MAIN lookdev_space '),
    'lookdev_cam': re.compile(r'CBJQ_MAIN lookdev_cam'),
    'lookdev_faceclip': re.compile(r'CBJQ_MAIN lookdev_faceclip='),
    'lobby_mat': re.compile(r'CBJQ_MAIN lobby_mat '),
    'apply': re.compile(r'CBJQ_MAIN apply '),
    'state_enter': re.compile(r'CBJQ_MAIN state=enter '),
    'lookdev_shot': re.compile(r'CBJQ_MAIN lookdev_shot '),
    'bg': re.compile(r'CBJQ_MAIN bg='),
    'bg_plane': re.compile(r'CBJQ_MAIN bg_plane '),
    'lookdev_outfit': re.compile(r'CBJQ_MAIN lookdev_outfit '),
    'lookdev_hair': re.compile(r'CBJQ_MAIN lookdev_hair '),
    'character_life': re.compile(r'CBJQ_CHARACTER_LIFE'),
    'house_anim': re.compile(r'CBJQ_HOUSE_ANIM'),
    'skin': re.compile(r'CBJQ_SKIN'),
    'realism_pilot': re.compile(r'CBJQ_REALISM_PILOT'),
}


def body(line):
    m = re.match(r'^\[[^\]]+\]\[[^\]]+\](.*)$', line)
    return (m.group(1) if m else line).strip()


def norm(kind, b):
    # Strip only the output shot path so A/B/A2 can be compared line-for-line.
    if kind in ('state_enter', 'lookdev_shot'):
        b = re.sub(r'shot=\S+', 'shot=<path>', b)
    if kind == 'lookdev_space':
        b = re.sub(r'contact_arg=\S+ contact_on=\S+ contact_opacity=\S+', 'contact=<off>', b)
    return b


def load(phase, preset):
    path = os.path.join(EVID, f'{phase}_{preset}.log')
    with io.open(path, encoding='utf-8', errors='replace') as f:
        lines = [l.rstrip('\r\n') for l in f]
    out = {'log': path, 'bytes': os.path.getsize(path), 'lines': len(lines), 'groups': {}, 'hair_lines': [],
           'errors': {'failed_to_compile': 0, 'log_error': 0, 'material_error': 0}, 'error_samples': []}
    for kind, rx in PATTERNS.items():
        hits = [body(l) for l in lines if rx.search(l)]
        if kind == 'lookdev_hair':
            out['hair_lines'] = hits
        out['groups'][kind] = sorted(norm(kind, h) for h in hits)
    for l in lines:
        if 'Failed to compile' in l:
            out['errors']['failed_to_compile'] += 1
        if re.search(r'Log\w+: Error:', l):
            out['errors']['log_error'] += 1
            if len(out['error_samples']) < 5:
                out['error_samples'].append(l[:300])
        if 'LogMaterial' in l and ('Error' in l or 'Warning' in l):
            out['errors']['material_error'] += 1
            if len(out['error_samples']) < 5:
                out['error_samples'].append(l[:300])
    return out


def main():
    report = {'ok': True, 'presets': {}, 'global_errors': {}}
    for preset in PRESETS:
        logs = {ph: load(ph, preset) for ph in PHASES}
        pr = {'logs': {}, 'mismatches': {}, 'hair_check': {}, 'invariants_sha1': {}}
        for ph in PHASES:
            g = logs[ph]['groups']
            pr['logs'][ph] = {
                'bytes': logs[ph]['bytes'], 'lines': logs[ph]['lines'],
                'counts': {k: len(v) for k, v in g.items()},
                'errors': logs[ph]['errors'], 'error_samples': logs[ph]['error_samples'],
                'hair_lines': logs[ph]['hair_lines'],
            }
        # compare A/B/A2 per group (lookdev_hair expected to differ; everything else invariant)
        for kind in PATTERNS:
            a, b, a2 = (logs[ph]['groups'][kind] for ph in PHASES)
            same_all = (a == b == a2)
            same_a_a2 = (a == a2)
            pr['mismatches'][kind] = {'A_eq_B_eq_A2': same_all, 'A_eq_A2': same_a_a2, 'counts': [len(a), len(b), len(a2)]}
            if kind == 'lookdev_hair':
                continue
            if not same_all:
                report['ok'] = False
                pr['mismatches'][kind]['A'] = a
                pr['mismatches'][kind]['B'] = b
                pr['mismatches'][kind]['A2'] = a2
        # sha1 of each invariant group (A/B/A2)
        for kind in PATTERNS:
            if kind == 'lookdev_hair':
                continue
            h = {}
            for ph in PHASES:
                s = '\n'.join(logs[ph]['groups'][kind]).encode('utf-8')
                h[ph] = hashlib.sha1(s).hexdigest()[:12]
            pr['invariants_sha1'][kind] = h
        # hair switch checks: B must override Roughness on all three hair slots only; A/A2 must stay off
        oa = logs['A']['hair_lines']; ob = logs['B']['hair_lines']; oa2 = logs['A2']['hair_lines']
        hair_a = [l for l in oa if 'hair_param_roughness' in l or 'param=Roughness' in l]
        hair_a2 = [l for l in oa2 if 'hair_param_roughness' in l or 'param=Roughness' in l]
        hair_b = [l for l in ob if 'hair_param_roughness' in l or 'param=Roughness' in l]
        slots = [
            ('girl001_hair01_inst', 'MI_UpgradePBR_girl001_hair01_inst'),
            ('girl001_hair01_inst_2', 'MI_UpgradePBR_girl001_hair01_inst_2'),
            ('girl001_hair01_shadow_inst', 'MI_UpgradePBR_girl001_hair01_shadow_inst'),
        ]
        chk = {
            'A_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in oa)
                     and not any('param=Roughness' in l for l in oa),
            'A2_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in oa2)
                      and not any('param=Roughness' in l for l in oa2),
            'B_summary': any(f'arg={ROUGHNESS_S} target=hair_param_roughness on=1 applied=3' in l for l in ob),
            'B_no_failure': not any('applied=0' in l for l in hair_b) and len(hair_b) == 4,
            'A_leather_off': any('arg=0.000 target=leather_param_roughness on=0 applied=0' in l for l in logs['A']['groups']['lookdev_outfit']),
            'B_leather_off': any('arg=0.000 target=leather_param_roughness on=0 applied=0' in l for l in logs['B']['groups']['lookdev_outfit']),
            'A_weapon_off': any('arg=0.000 target=weapon_param_metallic on=0 applied=0' in l for l in logs['A']['groups']['lookdev_outfit']),
            'B_weapon_off': any('arg=0.000 target=weapon_param_metallic on=0 applied=0' in l for l in logs['B']['groups']['lookdev_outfit']),
            'A_hair_line_count': len(hair_a), 'A2_hair_line_count': len(hair_a2),
            'B_line_count': len(ob), 'A_line_count': len(oa), 'A2_line_count': len(oa2),
        }
        for slot, mi in slots:
            chk[f'B_{slot}'] = any(f'slot={slot} mi={mi} param=Roughness before=0.360 after={ROUGHNESS_S} runtime=mid applied=1' in l for l in ob)
        required = ['A_off', 'A2_off', 'B_summary', 'B_no_failure', 'A_leather_off', 'B_leather_off',
                    'A_weapon_off', 'B_weapon_off'] + [f'B_{s}' for s, _ in slots]
        chk['ok'] = all(chk[k] for k in required)
        if not chk['ok']:
            report['ok'] = False
        pr['hair_check'] = chk
        report['presets'][preset] = pr
    # global error scan across all 9 logs
    for preset in PRESETS:
        for ph in PHASES:
            path = os.path.join(EVID, f'{ph}_{preset}.log')
            with io.open(path, encoding='utf-8', errors='replace') as f:
                txt = f.read()
            for key, pat in (('failed_to_compile', 'Failed to compile'), ('LogMaterial_error', 'LogMaterial: Error')):
                c = txt.count(pat)
                report['global_errors'][f'{ph}_{preset}:{key}'] = c
                if c:
                    report['ok'] = False
            # total LogX: Error: count
            ec = len(re.findall(r'Log\w+: Error:', txt))
            report['global_errors'][f'{ph}_{preset}:log_error'] = ec
            if ec:
                report['ok'] = False
    with io.open(os.path.join(EVID, 'log_check.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('ok', report['ok'])
    for preset in PRESETS:
        pr = report['presets'][preset]
        print(preset, 'hair_check', {k: v for k, v in pr['hair_check'].items() if isinstance(v, bool)})
        print(preset, 'groups', pr['logs']['A']['counts'])
        print(preset, 'mismatch_groups', [k for k, v in pr['mismatches'].items() if not v['A_eq_B_eq_A2']])
    print('errors', report['global_errors'])


if __name__ == '__main__':
    main()
