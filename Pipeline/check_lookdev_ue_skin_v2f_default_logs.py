"""UE skin v2f-default log check: default runs (no -CBJQMainLightScale) must match approved v2f B (lightscale group + default=1
summary tag aside); override1 runs (-CBJQMainLightScale=1) must match legacy v2f A (lights unchanged, lightscale on=0);
old switches off; errors 0."""
import argparse
import io
import json
import os
import re
import hashlib

ROOT = r'G:\CBJQ_UE5'


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-ue-skin-v2f-default')
    ap.add_argument('--ref-dir', default=r'Evidence\quality\2026-12-31-ue-skin-v2f')
    return ap.parse_args()


ARGS = parse_args()
EVID = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
REFDIR = ARGS.ref_dir if os.path.isabs(ARGS.ref_dir) else os.path.join(ROOT, ARGS.ref_dir)
PRESETS = ['full', 'half', 'face']
JOBS = [('default_full', 'default', 'full', 'B'), ('default_half', 'default', 'half', 'B'),
        ('default_face', 'default', 'face', 'B'), ('override1_full', 'override1', 'full', 'A'),
        ('override1_face', 'override1', 'face', 'A')]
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


def norm(kind, b, strip_default=False):
    if kind in ('state_enter', 'lookdev_shot'):
        b = re.sub(r'shot=\S+', 'shot=<path>', b)
    if kind == 'lookdev_space':
        b = re.sub(r'contact_arg=\S+ contact_on=\S+ contact_opacity=\S+', 'contact=<off>', b)
        b = re.sub(r'body_origin=X=\S+ Y=\S+ Z=\S+ body_extent=X=\S+ Y=\S+ Z=\S+ foot_z=\S+ foot_xy=\S+', 'body_pose=<breath_phase>', b)
    if kind in ('cmdline', 'upscaler'):
        b = re.sub(r'-CBJQMainLightScale=\S+', '', b)
        b = re.sub(r'-abslog="[^"]*"|-abslog=\S+', '-abslog=<log>', b)
        b = re.sub(r'-CBJQMainShot="[^"]*"|-CBJQMainShot=\S+', '-CBJQMainShot=<png>', b)
        b = re.sub(r'\s+', ' ', b).strip()
    if kind == 'lookdev_lightscale_summary' and strip_default:
        b = re.sub(r' default=\d+', '', b)
    return b


def load(path):
    with io.open(path, encoding='utf-8', errors='replace') as f:
        lines = [l.rstrip('\r\n') for l in f]
    out = {'log': path, 'lines': len(lines), 'bytes': os.path.getsize(path), 'raw_groups': {}, 'groups': {},
           'groups_norm_summary': {}, 'skin_lines': [], 'errors': {'failed_to_compile': 0, 'log_error': 0, 'material_error': 0}}
    for kind, rx in PATTERNS.items():
        hits = [body(l) for l in lines if rx.search(l)]
        out['raw_groups'][kind] = hits
        out['groups'][kind] = sorted(norm(kind, h) for h in hits)
        out['groups_norm_summary'][kind] = sorted(norm(kind, h, strip_default=True) for h in hits)
        if kind == 'lookdev_skin':
            out['skin_lines'] = hits
    for l in lines:
        if 'Failed to compile' in l:
            out['errors']['failed_to_compile'] += 1
        if re.search(r'Log\w+: Error:', l):
            out['errors']['log_error'] += 1
        if 'LogMaterial' in l and ('Error' in l or 'Warning' in l):
            out['errors']['material_error'] += 1
    return out


LS_RX = re.compile(r'lookdev_lightscale name=(\S+) before=([0-9.]+) scale=([0-9.]+) after=([0-9.]+) runtime=([0-9.]+)')
AFT_RX = re.compile(r'lookdev_light_after name=(\S+) intensity=([0-9.]+) scale=([0-9.]+) target=([0-9.]+)')
LIGHT_RX = re.compile(r'lookdev_light dir=\d+ name=(\S+) .* intensity=([0-9.]+) ')


def parse_lights(log):
    parsed = []
    for l in log['raw_groups']['lookdev_lightscale']:
        m = LS_RX.search(l)
        if m:
            parsed.append({'name': m.group(1), 'before': float(m.group(2)), 'scale': float(m.group(3)),
                           'after': float(m.group(4)), 'runtime': float(m.group(5))})
    aft = []
    for l in log['raw_groups']['lookdev_light_after']:
        m = AFT_RX.search(l)
        if m:
            aft.append({'name': m.group(1), 'intensity': float(m.group(2)), 'scale': float(m.group(3)),
                        'target': float(m.group(4))})
    base = {}
    for l in log['raw_groups']['lookdev_light']:
        m = LIGHT_RX.search(l)
        if m:
            base[m.group(1)] = float(m.group(2))
    return parsed, aft, base


def switch_checks(log):
    skin = log['skin_lines']
    old_targets = ('skin_param_subsurfacestrength', 'skin_param_specular', 'skin_param_roughnessscale',
                   'skin_v2_comp', 'skin_warmtint', 'skin_poretiling')
    old_mid_params = ('SubsurfaceStrength', 'Specular', 'RoughnessScale', 'BloodStrength', 'OilStrength',
                      'WarmTint', 'PoreTiling', 'FinePoreTiling')
    chk = {
        'old_skin_switches_off': (all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in skin) for t in old_targets)
                                   and not any(any(f'param={p}' in l for p in old_mid_params) for l in skin)),
        'ppv_override_off': (any('arg=0.000 target=ppv_exposure_bias on=0 applied=0' in l for l in log['groups']['lookdev_ppv_override'])
                             and not any('name=' in l for l in log['groups']['lookdev_ppv_override'])),
        'hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in log['groups']['lookdev_hair']),
        'leather_weapon_off': all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in log['groups']['lookdev_outfit'])
                                  for t in ('leather_param_roughness', 'weapon_param_metallic')),
        'lobby_mat_skinc': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in l for l in log['groups']['lobby_mat']),
    }
    chk['ok'] = all(chk.values())
    return chk


def main():
    report = {'ok': True, 'jobs': {}, 'cross_checks': {}, 'global_errors': {}}
    logs = {}
    for name, group, preset, refkey in JOBS:
        path = os.path.join(EVID, name + '.log')
        ref_path = os.path.join(REFDIR, f'{refkey}_{preset}.log')
        lg = load(path)
        rg = load(ref_path)
        logs[name] = (lg, rg)
        parsed, aft, base = parse_lights(lg)
        rparsed, raft, rbase = parse_lights(rg)
        befores = sorted(r['before'] for r in parsed)
        chk = {}
        if group == 'default':
            chk = {
                'summary_default_on': any('arg=0.700 target=light_scale on=1 applied=6 default=1' in l for l in lg['raw_groups']['lookdev_lightscale_summary'])
                                     and len(lg['raw_groups']['lookdev_lightscale_summary']) == 1,
                'per_light_count': len(parsed),
                'before_matches_baseline': len(befores) == 6 and all(abs(x - y) < 2e-3 for x, y in zip(befores, EXPECTED_BEFORE)),
                'scale_after_ok': len(parsed) == 6 and all(
                    abs(r['scale'] - 0.7) < 1e-4 and abs(r['after'] - r['before'] * 0.7) < 2e-3
                    and abs(r['runtime'] - r['after']) < 2e-3 for r in parsed),
                'light_after_count': len(aft),
                'light_after_ok': len(aft) == 6 and all(
                    abs(r['scale'] - 0.7) < 1e-4 and abs(r['intensity'] - r['target']) < 2e-3
                    and any(p['name'] == r['name'] and abs(r['intensity'] - p['after']) < 2e-3 for p in parsed) for r in aft),
                'matches_v2f_B_lightscale_lines': (lg['raw_groups']['lookdev_lightscale'] == rg['raw_groups']['lookdev_lightscale']
                                                   and lg['raw_groups']['lookdev_light_after'] == rg['raw_groups']['lookdev_light_after']),
            }
        else:
            chk = {
                'summary_override1_off': any('arg=1.000 target=light_scale on=0 applied=0 default=0' in l for l in lg['raw_groups']['lookdev_lightscale_summary'])
                                            and len(lg['raw_groups']['lookdev_lightscale_summary']) == 1,
                'no_per_light': len(parsed) == 0,
                'no_light_after': len(aft) == 0,
                'baseline_lights_unchanged': (len(base) == 6 and sorted(base.values()) == sorted(EXPECTED_BEFORE)),
            }
        sc = switch_checks(lg)
        chk.update(sc)
        chk['errors_zero'] = all(v == 0 for v in lg['errors'].values())
        report['jobs'][name] = {
            'log': path, 'ref_log': ref_path, 'light_check': chk, 'parsed': parsed, 'after': aft,
            'baseline_light': base, 'errors': lg['errors'],
            'counts': {k: len(v) for k, v in lg['groups'].items()},
        }
    # cross checks: default vs v2f B (all invariants equal; lightscale summary equal after stripping default=), override1 vs v2f A
    for name, group, preset, refkey in JOBS:
        lg, rg = logs[name]
        mism = []
        for kind in PATTERNS:
            if kind in VARIABLE_GROUPS:
                continue
            if lg['groups'][kind] != rg['groups'][kind]:
                mism.append(kind)
        var_ok = {}
        if group == 'default':
            var_ok = {
                'lightscale_lines_eq_refB': lg['raw_groups']['lookdev_lightscale'] == rg['raw_groups']['lookdev_lightscale'],
                'light_after_eq_refB': lg['raw_groups']['lookdev_light_after'] == rg['raw_groups']['lookdev_light_after'],
                'summary_eq_refB_after_strip_default': lg['groups_norm_summary']['lookdev_lightscale_summary'] == rg['groups_norm_summary']['lookdev_lightscale_summary'],
                'cmdline_eq_refB_after_norm': lg['groups']['cmdline'] == rg['groups']['cmdline'],
            }
        else:
            var_ok = {
                'no_lightscale_lines': len(lg['raw_groups']['lookdev_lightscale']) == 0,
                'no_light_after': len(lg['raw_groups']['lookdev_light_after']) == 0,
                'cmdline_eq_refA_after_norm': lg['groups']['cmdline'] == rg['groups']['cmdline'],
            }
        ok = (len(mism) == 0) and all(var_ok.values())
        report['cross_checks'][name] = {'ref': f'{refkey}_{preset}', 'invariant_mismatches_vs_ref': mism,
                                        'variable_checks': var_ok, 'ok': ok}
        if not ok:
            report['ok'] = False
        if not report['jobs'][name]['light_check']['ok']:
            report['ok'] = False
    # override1 (same preset) invariants must equal default run invariants (only lightscale/cmdline may differ)
    for preset in ('full', 'face'):
        ld = logs[f'default_{preset}'][0]
        lo = logs[f'override1_{preset}'][0]
        mism = [k for k in PATTERNS if k not in VARIABLE_GROUPS and ld['groups'][k] != lo['groups'][k]]
        ok = len(mism) == 0
        report['cross_checks'][f'override1_{preset}_vs_default_{preset}'] = {'invariant_mismatches': mism, 'ok': ok}
        if not ok:
            report['ok'] = False
    # sha1 of invariant groups per job and error scan
    for name, group, preset, refkey in JOBS:
        lg = logs[name][0]
        for kind in PATTERNS:
            if kind in VARIABLE_GROUPS:
                continue
            h = hashlib.sha1('\n'.join(lg['groups'][kind]).encode('utf-8')).hexdigest()[:12]
            report['jobs'][name].setdefault('invariants_sha1', {})[kind] = h
    for name, group, preset, refkey in JOBS:
        lg = logs[name][0]
        for k, v in lg['errors'].items():
            report['global_errors'][f'{name}:{k}'] = v
            if v:
                report['ok'] = False
    with io.open(os.path.join(EVID, 'log_check.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('ok', report['ok'])
    for name, group, preset, refkey in JOBS:
        j = report['jobs'][name]
        print(name, 'light_check_ok', j['light_check']['ok'], 'errors', j['errors'])
        print('   cross', report['cross_checks'][name])
    print('cross override vs default', {k: v for k, v in report['cross_checks'].items() if 'vs_default' in k})
    print('errors', report['global_errors'])


if __name__ == '__main__':
    main()
