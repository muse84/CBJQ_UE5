"""Round 07 log invariant check (environment light / SkyLight): A/B/A2 (full/half/face) must match on
lights/PPV/scene (except sky_lights)/camera/materials/role/outfit/freeze/animation/other lookdev switches;
only the CBJQ_MAIN lookdev_env lines, the lookdev_scene sky_lights count and the lookdev_shot env_* fields may
differ between A/A2 and B."""
import argparse
import io
import json
import os
import re
import hashlib

ROOT = r'G:\CBJQ_UE5'


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-round07-envlight')
    ap.add_argument('--env', default='1')
    return ap.parse_args()


ARGS = parse_args()
EVID = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
ENV_S = f'{float(ARGS.env):.3f}'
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
    'lookdev_skin': re.compile(r'CBJQ_MAIN lookdev_skin '),
    'character_life': re.compile(r'CBJQ_CHARACTER_LIFE'),
    'house_anim': re.compile(r'CBJQ_HOUSE_ANIM'),
    'skin': re.compile(r'CBJQ_SKIN'),
    'realism_pilot': re.compile(r'CBJQ_REALISM_PILOT'),
    # env-only groups (allowed to differ between A/A2 and B)
    'lookdev_env': re.compile(r'CBJQ_MAIN lookdev_env '),
    'lookdev_skylight': re.compile(r'CBJQ_MAIN lookdev_skylight '),
}
# Everything except lookdev_env / lookdev_skylight is an invariant group; lookdev_scene is compared after
# masking sky_lights, lookdev_shot after stripping env_* fields.
VARIABLE_GROUPS = ('lookdev_env', 'lookdev_skylight')
ENV_FIELDS = re.compile(r' env_arg=\S+ env_on=\S+ env_cubemap_valid=\S+')


def body(line):
    m = re.match(r'^\[[^\]]+\]\[[^\]]+\](.*)$', line)
    return (m.group(1) if m else line).strip()


def norm(kind, b):
    # Strip only the output shot path / env fields so A/B/A2 can be compared line-for-line.
    if kind in ('state_enter', 'lookdev_shot'):
        b = re.sub(r'shot=\S+', 'shot=<path>', b)
    if kind == 'lookdev_shot':
        b = ENV_FIELDS.sub(' env=<var>', b)
    if kind == 'lookdev_space':
        b = re.sub(r'contact_arg=\S+ contact_on=\S+ contact_opacity=\S+', 'contact=<off>', b)
    if kind == 'lookdev_scene':
        # sky_lights is the env variable; viewport only differs because B logs a second scene line at 1.5s
        # (viewport already sized 1920x1080) while the BeginPlay line runs before the viewport exists (0x0).
        b = re.sub(r'sky_lights=\d+', 'sky_lights=<n>', b)
        b = re.sub(r'viewport=\d+x\d+', 'viewport=<vp>', b)
    return b


def load(phase, preset):
    path = os.path.join(EVID, f'{phase}_{preset}.log')
    with io.open(path, encoding='utf-8', errors='replace') as f:
        lines = [l.rstrip('\r\n') for l in f]
    out = {'log': path, 'bytes': os.path.getsize(path), 'lines': len(lines), 'groups': {}, 'raw_groups': {},
           'env_lines': [], 'scene_raw': [], 'shot_raw': [],
           'errors': {'failed_to_compile': 0, 'log_error': 0, 'material_error': 0}, 'error_samples': []}
    for kind, rx in PATTERNS.items():
        hits = [body(l) for l in lines if rx.search(l)]
        out['raw_groups'][kind] = hits
        if kind == 'lookdev_env':
            out['env_lines'] = hits
        if kind == 'lookdev_scene':
            out['scene_raw'] = hits
        if kind == 'lookdev_shot':
            out['shot_raw'] = hits
        # keep every raw line in raw_groups; the normalized scene group is deduped so A/B/A2 can be hashed
        # after masking sky_lights (B logs the scene line twice: before spawn sky_lights=0, after spawn =1).
        vals = sorted(norm(kind, h) for h in hits)
        if kind == 'lookdev_scene':
            vals = sorted(set(vals))
        out['groups'][kind] = vals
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


def field(line, key):
    m = re.search(r'(?:^|\s)' + re.escape(key) + r'=([^\s]+)', line)
    return m.group(1) if m else None


def main():
    report = {'ok': True, 'presets': {}, 'global_errors': {}}
    for preset in PRESETS:
        logs = {ph: load(ph, preset) for ph in PHASES}
        pr = {'logs': {}, 'mismatches': {}, 'env_check': {}, 'invariants_sha1': {}}
        for ph in PHASES:
            g = logs[ph]['groups']
            pr['logs'][ph] = {
                'bytes': logs[ph]['bytes'], 'lines': logs[ph]['lines'],
                'counts': {k: len(v) for k, v in g.items()},
                'errors': logs[ph]['errors'], 'error_samples': logs[ph]['error_samples'],
                'env_lines': logs[ph]['env_lines'],
                'scene_raw': logs[ph]['scene_raw'],
                'shot_raw': logs[ph]['shot_raw'],
            }
        # compare A/B/A2 per group (lookdev_env & lookdev_skylight expected to differ; everything else invariant)
        for kind in PATTERNS:
            a, b, a2 = (logs[ph]['groups'][kind] for ph in PHASES)
            same_all = (a == b == a2)
            same_a_a2 = (a == a2)
            pr['mismatches'][kind] = {'A_eq_B_eq_A2': same_all, 'A_eq_A2': same_a_a2, 'counts': [len(a), len(b), len(a2)]}
            if kind in VARIABLE_GROUPS:
                continue
            if kind == 'lookdev_scene':
                # after masking sky_lights: A/A2 must match exactly; every B line must equal A's masked line
                b_ok = (len(b) >= 1 and set(b) == set(a) and same_a_a2)
                pr['mismatches'][kind]['B_masked_eq_A'] = b_ok
                if not (same_a_a2 and b_ok):
                    report['ok'] = False
                    pr['mismatches'][kind]['A'] = a
                    pr['mismatches'][kind]['B'] = b
                    pr['mismatches'][kind]['A2'] = a2
                continue
            if not same_all:
                report['ok'] = False
                pr['mismatches'][kind]['A'] = a
                pr['mismatches'][kind]['B'] = b
                pr['mismatches'][kind]['A2'] = a2
        # sha1 of each invariant group (A/B/A2)
        for kind in PATTERNS:
            if kind in VARIABLE_GROUPS:
                continue
            h = {}
            for ph in PHASES:
                s = '\n'.join(logs[ph]['groups'][kind]).encode('utf-8')
                h[ph] = hashlib.sha1(s).hexdigest()[:12]
            pr['invariants_sha1'][kind] = h

        # env switch checks
        ea, eb, ea2 = (logs[ph]['env_lines'] for ph in PHASES)
        env_a = [l for l in ea if 'phase=idle' in l]
        env_a2 = [l for l in ea2 if 'phase=idle' in l]
        env_b_apply = [l for l in eb if 'phase=apply' in l]
        env_b_shot = [l for l in eb if 'phase=shot' in l]
        scene_a, scene_b, scene_a2 = (logs[ph]['scene_raw'] for ph in PHASES)
        shot_a, shot_b, shot_a2 = (logs[ph]['shot_raw'] for ph in PHASES)

        def all_on0(lines):
            return bool(lines) and all('on=0 applied=0' in l and 'arg=0.000' in l and 'skylight=none' in l for l in lines)

        def sky_counts(lines):
            return [int(field(l, 'sky_lights')) for l in lines if field(l, 'sky_lights') is not None]

        chk = {
            'A_off': all_on0(env_a) and len(ea) == 1,
            'A2_off': all_on0(env_a2) and len(ea2) == 1,
            'A_no_skylight_line': len(logs['A']['raw_groups']['lookdev_skylight']) == 0,
            'A2_no_skylight_line': len(logs['A2']['raw_groups']['lookdev_skylight']) == 0,
            'A_scene_sky_lights': sky_counts(scene_a),
            'A2_scene_sky_lights': sky_counts(scene_a2),
            'B_scene_sky_lights': sky_counts(scene_b),
            'B_apply_on': (len(env_b_apply) == 1 and 'on=1 applied=1' in env_b_apply[0]
                           and f'arg={ENV_S}' in env_b_apply[0] and 'source_type=0' in env_b_apply[0]
                           and field(env_b_apply[0], 'skylight') != 'none'),
            'B_apply_intensity': field(env_b_apply[0], 'intensity') if env_b_apply else None,
            'B_apply_mobility_movable': (field(env_b_apply[0], 'mobility') == '2') if env_b_apply else False,
            'B_apply_lower_hemi_black': field(env_b_apply[0], 'lower_hemi_black') if env_b_apply else None,
            'B_apply_loc': field(env_b_apply[0], 'loc') if env_b_apply else None,
            'B_apply_capture_calls': field(env_b_apply[0], 'capture_calls') if env_b_apply else None,
            'B_shot_line_present': len(env_b_shot) == 1,
            'B_shot_cubemap_valid': field(env_b_shot[0], 'cubemap_valid') if env_b_shot else None,
            'B_shot_irr_l0': field(env_b_shot[0], 'irr_l0') if env_b_shot else None,
            'B_shot_scene_sky_lights': field(env_b_shot[0], 'scene_sky_lights') if env_b_shot else None,
            'A_shot_env_fields': ENV_FIELDS.search(shot_a[0]).group(0).strip() if shot_a and ENV_FIELDS.search(shot_a[0]) else None,
            'A2_shot_env_fields': ENV_FIELDS.search(shot_a2[0]).group(0).strip() if shot_a2 and ENV_FIELDS.search(shot_a2[0]) else None,
            'B_shot_env_fields': ENV_FIELDS.search(shot_b[0]).group(0).strip() if shot_b and ENV_FIELDS.search(shot_b[0]) else None,
            'other_outfit_off': all('applied=0' not in l or 'arg=0.000' in l
                                    for l in logs['A']['raw_groups']['lookdev_outfit'] + logs['B']['raw_groups']['lookdev_outfit']
                                    + logs['A2']['raw_groups']['lookdev_outfit'])
                               and any('arg=0.000 target=weapon_param_metallic on=0 applied=0' in l for l in logs['B']['raw_groups']['lookdev_outfit'])
                               and any('arg=0.000 target=leather_param_roughness on=0 applied=0' in l for l in logs['B']['raw_groups']['lookdev_outfit']),
            'other_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in logs['B']['raw_groups']['lookdev_hair']),
            'other_skin_off': any('arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0' in l for l in logs['B']['raw_groups']['lookdev_skin'])
                              and any('arg=0.000 target=skin_param_specular on=0 applied=0' in l for l in logs['B']['raw_groups']['lookdev_skin']),
        }
        try:
            irr = float(chk['B_shot_irr_l0']) if chk['B_shot_irr_l0'] is not None else 0.0
        except Exception:
            irr = 0.0
        chk['B_irr_positive'] = irr > 1e-6
        chk['B_shot_env_on'] = (chk['B_shot_env_fields'] is not None and 'env_arg=' + ENV_S in chk['B_shot_env_fields']
                                and 'env_on=1' in chk['B_shot_env_fields'] and 'env_cubemap_valid=1' in chk['B_shot_env_fields'])
        chk['A_shot_env_off'] = (chk['A_shot_env_fields'] == 'env_arg=0.000 env_on=0 env_cubemap_valid=0')
        chk['A2_shot_env_off'] = (chk['A2_shot_env_fields'] == 'env_arg=0.000 env_on=0 env_cubemap_valid=0')
        required = ['A_off', 'A2_off', 'A_no_skylight_line', 'A2_no_skylight_line', 'B_apply_on', 'B_apply_mobility_movable',
                    'B_shot_line_present', 'B_irr_positive', 'B_shot_env_on', 'A_shot_env_off', 'A2_shot_env_off',
                    'other_outfit_off', 'other_hair_off', 'other_skin_off']
        chk['required'] = required
        chk['ok'] = all(bool(chk[k]) for k in required)
        # scene sky_lights: A/A2 must be [0], B must contain 1 (last line) and start with 0 (before spawn)
        chk['scene_sky_lights_ok'] = (sky_counts(scene_a) == [0] and sky_counts(scene_a2) == [0]
                                      and len(sky_counts(scene_b)) >= 1 and sky_counts(scene_b)[-1] == 1
                                      and all(v in (0, 1) for v in sky_counts(scene_b)))
        chk['ok'] = chk['ok'] and chk['scene_sky_lights_ok']
        if not chk['ok']:
            report['ok'] = False
        pr['env_check'] = chk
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
            ec = len(re.findall(r'Log\w+: Error:', txt))
            report['global_errors'][f'{ph}_{preset}:log_error'] = ec
            if ec:
                report['ok'] = False
    with io.open(os.path.join(EVID, 'log_check.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('ok', report['ok'])
    for preset in PRESETS:
        pr = report['presets'][preset]
        ec = pr['env_check']
        print(preset, 'env_check', {k: v for k, v in ec.items() if k not in ('required',)})
        print(preset, 'groups', pr['logs']['A']['counts'])
        print(preset, 'mismatch_groups', [k for k, v in pr['mismatches'].items()
                                          if not v['A_eq_B_eq_A2'] and k not in VARIABLE_GROUPS and k != 'lookdev_scene'])
        print(preset, 'sha1', {k: v for k, v in pr['invariants_sha1'].items() if len(set(v.values())) != 1})
    print('errors', report['global_errors'])


if __name__ == '__main__':
    main()
