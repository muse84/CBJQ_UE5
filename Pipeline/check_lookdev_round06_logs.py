"""Round 06 log invariant check: A (TSR 100) vs B (TSR 67), full x3 each + face x1 each.

Invariants (lights / PPV / scene / camera / materials / role / outfit / freeze / animation) must be identical
within each preset group after normalizing only the shot path and screenpct. The only expected differences are
screenpct (100 vs 67) and the CBJQ_MAIN perf line. Also checks: perf line exists in every log, vsync=0,
screenpct matches the requested phase value, upscaler backend=tsr in all logs, all earlier round switches off,
and Failed to compile / LogMaterial Error / LogX: Error: counts are zero in all 8 logs.
"""
import argparse
import hashlib
import io
import json
import os
import re

ROOT = r'G:\CBJQ_UE5'

PRESETS = {
    'full': ['A_full_1', 'A_full_2', 'A_full_3', 'B_full_1', 'B_full_2', 'B_full_3'],
    'face': ['A_face_1', 'B_face_1'],
}
PHASE_SCREEPCT = {'A': 100.0, 'B': 67.0}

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
    'lookdev_skin': re.compile(r'CBJQ_MAIN lookdev_skin '),
    'character_life': re.compile(r'CBJQ_CHARACTER_LIFE'),
    'house_anim': re.compile(r'CBJQ_HOUSE_ANIM'),
    'skin': re.compile(r'CBJQ_SKIN'),
    'realism_pilot': re.compile(r'CBJQ_REALISM_PILOT'),
    'upscaler': re.compile(r'CBJQ_UPSCALER '),
    'perf': re.compile(r'CBJQ_MAIN perf '),
}

# Groups allowed to vary in normalized content between A and B (handled separately below).
VARIABLE_GROUPS = ('perf',)


def body(line):
    m = re.match(r'^\[[^\]]+\]\[[^\]]+\](.*)$', line)
    return (m.group(1) if m else line).strip()


def norm(kind, b):
    if kind in ('state_enter', 'lookdev_shot', 'shot'):
        b = re.sub(r'shot=\S+', 'shot=<path>', b)
    if kind == 'lookdev_scene':
        b = re.sub(r'screenpct=[0-9.]+', 'screenpct=<sp>', b)
        b = re.sub(r'viewport=\d+x\d+', 'viewport=<vp>', b)
    if kind == 'lookdev_shot':
        b = re.sub(r'screenpct=[0-9.]+', 'screenpct=<sp>', b)
        b = re.sub(r'viewport=\d+x\d+', 'viewport=<vp>', b)
    if kind == 'lookdev_space':
        b = re.sub(r'contact_arg=\S+ contact_on=\S+ contact_opacity=\S+', 'contact=<off>', b)
    return b


def parse_kv(s):
    out = {}
    for tok in s.split():
        if '=' in tok:
            k, v = tok.split('=', 1)
            if re.fullmatch(r'-?\d+', v):
                out[k] = int(v)
            else:
                try:
                    out[k] = float(v)
                except ValueError:
                    out[k] = v
    return out


def load(name):
    path = os.path.join(EVID, f'{name}.log')
    with io.open(path, encoding='utf-8', errors='replace') as f:
        lines = [l.rstrip('\r\n') for l in f]
    out = {'log': path, 'bytes': os.path.getsize(path), 'lines': len(lines), 'groups': {},
           'perf': None, 'scene_lines': [], 'shot_lines': [], 'upscaler_lines': [],
           'errors': {'failed_to_compile': 0, 'log_error': 0, 'material_error': 0}, 'error_samples': []}
    for kind, rx in PATTERNS.items():
        hits = [body(l) for l in lines if rx.search(l)]
        if kind == 'perf':
            if hits:
                out['perf'] = parse_kv(hits[-1].split('CBJQ_MAIN perf ', 1)[1])
                out['perf']['raw'] = hits[-1]
            continue
        if kind == 'lookdev_scene':
            out['scene_lines'] = hits
        if kind == 'lookdev_shot':
            out['shot_lines'] = hits
        if kind == 'upscaler':
            out['upscaler_lines'] = hits
        out['groups'][kind] = sorted(norm(kind, h) for h in hits)
    # extra raw scans
    out['raw_scene'] = [norm('lookdev_scene', h) for h in out['scene_lines']]
    out['raw_shot'] = [norm('lookdev_shot', h) for h in out['shot_lines']]
    out['raw_upscaler'] = out['upscaler_lines']
    out['scene_screenpct'] = []
    for l in out['scene_lines']:
        m = re.search(r'screenpct=([0-9.]+)', l)
        if m:
            out['scene_screenpct'].append(float(m.group(1)))
    out['shot_screenpct'] = []
    for l in out['shot_lines']:
        m = re.search(r'screenpct=([0-9.]+)', l)
        if m:
            out['shot_screenpct'].append(float(m.group(1)))
    out['shot_viewport'] = []
    for l in out['shot_lines']:
        m = re.search(r'viewport=(\d+x\d+)', l)
        if m:
            out['shot_viewport'].append(m.group(1))
    out['shots'] = sorted(set(norm('state_enter', h) for h in out['groups'].get('state_enter', [])))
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
    global EVID
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-round06-perf')
    args = ap.parse_args()
    EVID = args.out_dir if os.path.isabs(args.out_dir) else os.path.join(ROOT, args.out_dir)

    report = {'ok': True, 'presets': {}, 'global_errors': {}, 'perf_checks': {}}
    logs_all = {}
    for preset, names in PRESETS.items():
        logs = {n: load(n) for n in names}
        logs_all.update(logs)
        pr = {'logs': {}, 'mismatches': {}, 'invariants_sha1': {}}
        for n, lg in logs.items():
            pr['logs'][n] = {
                'bytes': lg['bytes'], 'lines': lg['lines'],
                'counts': {k: len(v) for k, v in lg['groups'].items()},
                'errors': lg['errors'], 'error_samples': lg['error_samples'],
                'perf': lg['perf'], 'upscaler': lg['upscaler_lines'],
                'scene_screenpct': lg['scene_screenpct'], 'shot_screenpct': lg['shot_screenpct'],
                'shot_viewport': lg['shot_viewport'],
            }
        # invariant groups: identical across all runs in this preset group
        for kind in PATTERNS:
            if kind in VARIABLE_GROUPS:
                continue
            vals = {n: logs[n]['groups'].get(kind, []) for n in names}
            # lookdev_scene / lookdev_shot are normalized on screenpct/viewport/shot; scene viewport at 1.5s is 0x0
            uniq = {json.dumps(v, ensure_ascii=False) for v in vals.values()}
            same = len(uniq) == 1
            pr['mismatches'][kind] = {'all_equal': same, 'counts': [len(vals[n]) for n in names]}
            if not same:
                report['ok'] = False
                pr['mismatches'][kind]['values'] = vals
            else:
                h = hashlib.sha1('\n'.join(vals[names[0]]).encode('utf-8')).hexdigest()[:12]
                pr['invariants_sha1'][kind] = h
        # upscaler backend must be tsr in all runs
        for n in names:
            up = logs[n]['raw_upscaler']
            if not any('backend=tsr' in x for x in up):
                report['ok'] = False
                pr['mismatches'].setdefault('upscaler_tsr', {})[n] = up
        # perf checks
        for n in names:
            ph = n[0]
            lg = logs[n]
            p = lg['perf']
            exp_sp = PHASE_SCREEPCT[ph]
            c = {'perf_present': p is not None}
            if p:
                c['frames_gt0'] = p.get('frames', 0) > 0
                c['vsync_zero'] = p.get('vsync', -1) == 0
                c['screenpct_expected'] = abs(float(p.get('screenpct', -999)) - exp_sp) < 0.01
                c['viewport_1920x1080'] = p.get('viewport') == '1920x1080'
                c['fps_consistent'] = p.get('avg_ms', 0) > 0 and abs(1000.0 / p['avg_ms'] - p.get('fps', 0)) < 0.6
                c['render_est_expected'] = (
                    (p.get('render_est') == ('1920x1080' if ph == 'A' else '1286x724')))
            c['scene_screenpct_expected'] = (
                bool(lg['scene_screenpct']) and all(abs(x - exp_sp) < 0.01 for x in lg['scene_screenpct']))
            c['shot_screenpct_expected'] = (
                bool(lg['shot_screenpct']) and all(abs(x - exp_sp) < 0.01 for x in lg['shot_screenpct']))
            c['ok'] = all(v for v in c.values() if isinstance(v, bool))
            report['perf_checks'][n] = c
            if not c['ok']:
                report['ok'] = False
        # all earlier-round switches off + expected baseline values
        for n in names:
            g = logs[n]['groups']
            checks = {
                'lobby_mat_skinc_weak': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in x for x in g.get('lobby_mat', [])),
                'lookdev_weapon_off': any('arg=0.000 target=weapon_param_metallic on=0 applied=0' in x for x in g.get('lookdev_outfit', [])),
                'lookdev_leather_off': any('arg=0.000 target=leather_param_roughness on=0 applied=0' in x for x in g.get('lookdev_outfit', [])),
                'lookdev_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in x for x in g.get('lookdev_hair', [])),
                'lookdev_sub_off': any('arg=0.000 target=skin_param_subsurfacestength on=0 applied=0' in x for x in g.get('lookdev_skin', []))
                    or any('arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0' in x for x in g.get('lookdev_skin', [])),
                'lookdev_spec_off': any('arg=0.000 target=skin_param_specular on=0 applied=0' in x for x in g.get('lookdev_skin', [])),
                'fill_scale_1': all('fill_scale=1.000' in x for x in g.get('lookdev_shot', [])),
                'contact_off': all(('contact_arg=0.000 contact_on=0' in x) for x in [re.sub(r'shot=\S+', 'shot=<path>', y) for y in g.get('lookdev_shot', [])]),
                'faceclip_dlg_stand01': any('dlg_stand01' in x for x in g.get('lookdev_faceclip', [])),
            }
            checks['ok'] = all(checks.values())
            pr['logs'][n]['switch_checks'] = checks
            if not checks['ok']:
                report['ok'] = False
                pr.setdefault('switch_failures', {})[n] = {k: v for k, v in checks.items() if v is False}
        report['presets'][preset] = pr
    # global error scan across all 8 logs
    for n, lg in logs_all.items():
        for key in ('failed_to_compile', 'material_error', 'log_error'):
            report['global_errors'][f'{n}:{key}'] = lg['errors'][key]
            if lg['errors'][key]:
                report['ok'] = False
    with io.open(os.path.join(EVID, 'log_check.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('ok', report['ok'])
    for preset, pr in report['presets'].items():
        print(preset, 'groups', pr['logs'][list(pr['logs'])[0]]['counts'])
        print(preset, 'mismatch_groups', [k for k, v in pr['mismatches'].items() if not v['all_equal']])
        print(preset, 'lobby_mat', {n: pr['logs'][n]['counts'].get('lobby_mat') for n in pr['logs']})
        print(preset, 'invariants', pr['invariants_sha1'])
    print('perf_checks', {n: c['ok'] for n, c in report['perf_checks'].items()})
    print('errors', report['global_errors'])


if __name__ == '__main__':
    main()
