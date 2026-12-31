"""UE skin v2f log invariant check: A/B/A2 (full/half/face) must match on baseline lights/PPV/scene/camera/materials/
role/outfit/freeze/animation/faceclip/skin switches; only the new lookdev_lightscale / lookdev_lightscale_summary /
lookdev_light_after lines (directional light scale switch) and the normalized cmdline may differ."""
import argparse
import io
import json
import os
import re
import hashlib

ROOT = r'G:\CBJQ_UE5'


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-ue-skin-v2f')
    ap.add_argument('--light-scale', default='0.7')
    return ap.parse_args()


ARGS = parse_args()
EVID = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
LS = float(ARGS.light_scale)
LS_S = f'{LS:.3f}'
PRESETS = ['full', 'half', 'face']
PHASES = ['A', 'B', 'A2']
EXPECTED_BEFORE = sorted([4.4, 1.9, 1.5, 4.2, 2.8, 1.5])

PATTERNS = {
    'lookdev_light': re.compile(r'CBJQ_MAIN lookdev_light '),
    'lookdev_lightscale': re.compile(r'CBJQ_MAIN lookdev_lightscale '),
    'lookdev_lightscale_summary': re.compile(r'CBJQ_MAIN lookdev_lightscale_summary '),
    'lookdev_light_after': re.compile(r'CBJQ_MAIN lookdev_light_after '),
    'lookdev_ppv': re.compile(r'CBJQ_MAIN lookdev_ppv '),
    'lookdev_ppv_override': re.compile(r'CBJQ_MAIN lookdev_ppv_override '),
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
    'lookdev_skin': re.compile(r'CBJQ_MAIN lookdev_skin '),
    'character_life': re.compile(r'CBJQ_CHARACTER_LIFE'),
    'house_anim': re.compile(r'CBJQ_HOUSE_ANIM'),
    'skin': re.compile(r'CBJQ_SKIN'),
    'realism_pilot': re.compile(r'CBJQ_REALISM_PILOT'),
    'cmdline': re.compile(r'LogInit: Command Line:'),
    'console_vars': re.compile(r'LogConfig: Set CVar \[\[r\.SSS\.'),
    'upscaler': re.compile(r'LogInit: Command Line:.*CBJQUpscaler=tsr'),
}

VARIABLE_GROUPS = ('lookdev_lightscale', 'lookdev_lightscale_summary', 'lookdev_light_after', 'cmdline', 'upscaler')


def body(line):
    m = re.match(r'^\[[^\]]+\]\[[^\]]+\](.*)$', line)
    return (m.group(1) if m else line).strip()


def norm(kind, b):
    if kind in ('state_enter', 'lookdev_shot'):
        b = re.sub(r'shot=\S+', 'shot=<path>', b)
    if kind == 'lookdev_space':
        b = re.sub(r'contact_arg=\S+ contact_on=\S+ contact_opacity=\S+', 'contact=<off>', b)
        # body bounds/foot are sampled at 1.5s and follow the idle breathing phase (time-dependent, not a switch effect).
        b = re.sub(r'body_origin=X=\S+ Y=\S+ Z=\S+ body_extent=X=\S+ Y=\S+ Z=\S+ foot_z=\S+ foot_xy=\S+', 'body_pose=<breath_phase>', b)
    if kind in ('cmdline', 'upscaler'):
        b = re.sub(r'-CBJQMainLightScale=\S+', '', b)
        b = re.sub(r'-abslog="[^"]*"|-abslog=\S+', '-abslog=<log>', b)
        b = re.sub(r'-CBJQMainShot="[^"]*"|-CBJQMainShot=\S+', '-CBJQMainShot=<png>', b)
        b = re.sub(r'\s+', ' ', b).strip()
    return b


def load(phase, preset):
    path = os.path.join(EVID, f'{phase}_{preset}.log')
    with io.open(path, encoding='utf-8', errors='replace') as f:
        lines = [l.rstrip('\r\n') for l in f]
    out = {'log': path, 'bytes': os.path.getsize(path), 'lines': len(lines), 'groups': {}, 'skin_lines': [],
           'lightscale_lines': [], 'lightscale_summary_lines': [], 'light_after_lines': [],
           'errors': {'failed_to_compile': 0, 'log_error': 0, 'material_error': 0}, 'error_samples': []}
    for kind, rx in PATTERNS.items():
        hits = [body(l) for l in lines if rx.search(l)]
        if kind == 'lookdev_skin':
            out['skin_lines'] = hits
        if kind == 'lookdev_lightscale':
            out['lightscale_lines'] = hits
        if kind == 'lookdev_lightscale_summary':
            out['lightscale_summary_lines'] = hits
        if kind == 'lookdev_light_after':
            out['light_after_lines'] = hits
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


LS_RX = re.compile(r'lookdev_lightscale name=(\S+) before=([0-9.]+) scale=([0-9.]+) after=([0-9.]+) runtime=([0-9.]+)')
AFT_RX = re.compile(r'lookdev_light_after name=(\S+) intensity=([0-9.]+) scale=([0-9.]+) target=([0-9.]+)')


def main():
    report = {'ok': True, 'presets': {}, 'global_errors': {}}
    for preset in PRESETS:
        logs = {ph: load(ph, preset) for ph in PHASES}
        pr = {'logs': {}, 'mismatches': {}, 'light_check': {}, 'invariants_sha1': {}}
        for ph in PHASES:
            g = logs[ph]['groups']
            pr['logs'][ph] = {
                'bytes': logs[ph]['bytes'], 'lines': logs[ph]['lines'],
                'counts': {k: len(v) for k, v in g.items()},
                'errors': logs[ph]['errors'], 'error_samples': logs[ph]['error_samples'],
                'skin_lines': logs[ph]['skin_lines'],
                'lightscale_lines': logs[ph]['lightscale_lines'],
                'lightscale_summary_lines': logs[ph]['lightscale_summary_lines'],
                'light_after_lines': logs[ph]['light_after_lines'],
            }
        for kind in PATTERNS:
            a, b, a2 = (logs[ph]['groups'][kind] for ph in PHASES)
            same_all = (a == b == a2)
            same_a_a2 = (a == a2)
            pr['mismatches'][kind] = {'A_eq_B_eq_A2': same_all, 'A_eq_A2': same_a_a2, 'counts': [len(a), len(b), len(a2)]}
            if kind in VARIABLE_GROUPS:
                continue
            if not same_all:
                report['ok'] = False
                pr['mismatches'][kind]['A'] = a
                pr['mismatches'][kind]['B'] = b
                pr['mismatches'][kind]['A2'] = a2
        for kind in PATTERNS:
            if kind in VARIABLE_GROUPS:
                continue
            h = {}
            for ph in PHASES:
                s = '\n'.join(logs[ph]['groups'][kind]).encode('utf-8')
                h[ph] = hashlib.sha1(s).hexdigest()[:12]
            pr['invariants_sha1'][kind] = h
        oa = logs['A']['skin_lines']; ob = logs['B']['skin_lines']; oa2 = logs['A2']['skin_lines']
        old_targets = ('skin_param_subsurfacestrength', 'skin_param_specular', 'skin_param_roughnessscale',
                       'skin_v2_comp', 'skin_warmtint', 'skin_poretiling')
        old_mid_params = ('SubsurfaceStrength', 'Specular', 'RoughnessScale', 'BloodStrength', 'OilStrength',
                          'WarmTint', 'PoreTiling', 'FinePoreTiling')

        def old_off(lines):
            return (all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in lines) for t in old_targets)
                    and not any(any(f'param={p}' in l for p in old_mid_params) for l in lines))

        def ppv_off(lines_ppv_override):
            return (any('arg=0.000 target=ppv_exposure_bias on=0 applied=0' in l for l in lines_ppv_override)
                    and not any('name=' in l for l in lines_ppv_override))

        sa = logs['A']['lightscale_summary_lines']; sb = logs['B']['lightscale_summary_lines']; sa2 = logs['A2']['lightscale_summary_lines']
        parsed = []
        for l in logs['B']['lightscale_lines']:
            m = LS_RX.search(l)
            if m:
                parsed.append({'name': m.group(1), 'before': float(m.group(2)), 'scale': float(m.group(3)),
                               'after': float(m.group(4)), 'runtime': float(m.group(5))})
        aft = []
        for l in logs['B']['light_after_lines']:
            m = AFT_RX.search(l)
            if m:
                aft.append({'name': m.group(1), 'intensity': float(m.group(2)), 'scale': float(m.group(3)),
                            'target': float(m.group(4))})
        befores = sorted(r['before'] for r in parsed)
        chk = {
            'A_summary_off': any('arg=0.000 target=light_scale on=0 applied=0' in l for l in sa)
                             and len(sa) == 1 and len(logs['A']['lightscale_lines']) == 0,
            'A2_summary_off': any('arg=0.000 target=light_scale on=0 applied=0' in l for l in sa2)
                              and len(sa2) == 1 and len(logs['A2']['lightscale_lines']) == 0,
            'A_no_light_after': len(logs['A']['light_after_lines']) == 0,
            'A2_no_light_after': len(logs['A2']['light_after_lines']) == 0,
            'B_summary_on': any(f'arg={LS_S} target=light_scale on=1 applied=6' in l for l in sb) and len(sb) == 1,
            'B_per_light_count': len(parsed),
            'B_before_matches_baseline': (len(befores) == 6 and all(abs(x - y) < 2e-3 for x, y in zip(befores, EXPECTED_BEFORE))),
            'B_scale_and_after': (len(parsed) == 6 and all(
                abs(r['scale'] - LS) < 1e-4 and abs(r['after'] - r['before'] * LS) < 2e-3
                and abs(r['runtime'] - r['after']) < 2e-3 for r in parsed)),
            'B_parsed': parsed,
            'B_light_after_count': len(aft),
            'B_light_after_matches': (len(aft) == 6 and all(
                abs(r['scale'] - LS) < 1e-4 and abs(r['intensity'] - r['target']) < 2e-3
                and any(p['name'] == r['name'] and abs(r['intensity'] - p['after']) < 2e-3 for p in parsed)
                for r in aft)),
            'B_after_summary': [list(x) for x in aft],
            'A_ppv_off': ppv_off(logs['A']['groups']['lookdev_ppv_override']),
            'B_ppv_off': ppv_off(logs['B']['groups']['lookdev_ppv_override']),
            'A2_ppv_off': ppv_off(logs['A2']['groups']['lookdev_ppv_override']),
            'A_old_skin_switches_off': old_off(oa),
            'B_old_skin_switches_off': old_off(ob),
            'A2_old_skin_switches_off': old_off(oa2),
            'A_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in logs['A']['groups']['lookdev_hair']),
            'B_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in logs['B']['groups']['lookdev_hair']),
            'A2_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in logs['A2']['groups']['lookdev_hair']),
            'A_leather_weapon_off': all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in logs['A']['groups']['lookdev_outfit']) for t in ('leather_param_roughness', 'weapon_param_metallic')),
            'B_leather_weapon_off': all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in logs['B']['groups']['lookdev_outfit']) for t in ('leather_param_roughness', 'weapon_param_metallic')),
            'A2_leather_weapon_off': all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in logs['A2']['groups']['lookdev_outfit']) for t in ('leather_param_roughness', 'weapon_param_metallic')),
            'A_lobby_mat_skinc': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in l for l in logs['A']['groups']['lobby_mat']),
            'B_lobby_mat_skinc': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in l for l in logs['B']['groups']['lobby_mat']),
            'A2_lobby_mat_skinc': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in l for l in logs['A2']['groups']['lobby_mat']),
            'cmdline_A_eq_B_eq_A2_after_norm': (logs['A']['groups']['cmdline'] == logs['B']['groups']['cmdline'] == logs['A2']['groups']['cmdline']),
            'A_skin_lines_eq_A2': oa == oa2,
            'B_skin_lines_eq_A': ob == oa,
        }
        required = ['A_summary_off', 'A2_summary_off', 'A_no_light_after', 'A2_no_light_after', 'B_summary_on',
                    'B_before_matches_baseline', 'B_scale_and_after', 'B_light_after_matches',
                    'A_ppv_off', 'B_ppv_off', 'A2_ppv_off',
                    'A_old_skin_switches_off', 'B_old_skin_switches_off', 'A2_old_skin_switches_off',
                    'A_hair_off', 'B_hair_off', 'A2_hair_off',
                    'A_leather_weapon_off', 'B_leather_weapon_off', 'A2_leather_weapon_off',
                    'A_lobby_mat_skinc', 'B_lobby_mat_skinc', 'A2_lobby_mat_skinc',
                    'cmdline_A_eq_B_eq_A2_after_norm', 'A_skin_lines_eq_A2', 'B_skin_lines_eq_A']
        chk['ok'] = all(chk[k] for k in required)
        if not chk['ok']:
            report['ok'] = False
        pr['light_check'] = chk
        report['presets'][preset] = pr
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
            ec = len(re.findall(r'Log\w+: Error:', txt))
            report['global_errors'][f'{ph}_{preset}:log_error'] = ec
            if ec:
                report['ok'] = False
    with io.open(os.path.join(EVID, 'log_check.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('ok', report['ok'])
    for preset in PRESETS:
        pr = report['presets'][preset]
        print(preset, 'light_check', {k: v for k, v in pr['light_check'].items() if isinstance(v, bool)})
        print(preset, 'groups', pr['logs']['A']['counts'])
        print(preset, 'mismatch_groups', [k for k, v in pr['mismatches'].items() if not v['A_eq_B_eq_A2']])
        print(preset, 'lobby_mat', pr['logs']['A']['counts'].get('lobby_mat'), pr['invariants_sha1'].get('lobby_mat'))
    print('errors', report['global_errors'])


if __name__ == '__main__':
    main()
