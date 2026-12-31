"""Round UE-skin-asset-1 log invariant check: A/B/A2 (full/half/face) must match on lights/PPV/scene/camera/
materials/role/outfit/freeze/animation/faceclip; cmdline differs only by output shot/log paths (no switches passed)."""
import argparse
import io
import json
import os
import re
import hashlib

ROOT = r'G:\CBJQ_UE5'


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', default=r'Evidence\quality\2026-12-31-ue-skin-asset')
    return ap.parse_args()


ARGS = parse_args()
EVID = ARGS.out_dir if os.path.isabs(ARGS.out_dir) else os.path.join(ROOT, ARGS.out_dir)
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
    'cmdline': re.compile(r'LogInit: Command Line:'),
    'console_vars': re.compile(r'LogConfig: Set CVar \[\[r\.SSS\.'),
    'upscaler': re.compile(r'LogInit: Command Line:.*CBJQUpscaler=tsr'),
}

# Only the command line (shot/log paths) may differ; the normalized content must match across A/B/A2.
VARIABLE_GROUPS = ('cmdline', 'upscaler')


def body(line):
    m = re.match(r'^\[[^\]]+\]\[[^\]]+\](.*)$', line)
    return (m.group(1) if m else line).strip()


def norm(kind, b):
    if kind in ('state_enter', 'lookdev_shot'):
        b = re.sub(r'shot=\S+', 'shot=<path>', b)
    if kind == 'lookdev_space':
        b = re.sub(r'contact_arg=\S+ contact_on=\S+ contact_opacity=\S+', 'contact=<off>', b)
    if kind in ('cmdline', 'upscaler'):
        b = re.sub(r'-abslog="[^"]*"|-abslog=\S+', '-abslog=<log>', b)
        b = re.sub(r'-CBJQMainShot="[^"]*"|-CBJQMainShot=\S+', '-CBJQMainShot=<png>', b)
        b = re.sub(r'\s+', ' ', b).strip()
    return b


def load(phase, preset):
    path = os.path.join(EVID, f'{phase}_{preset}.log')
    with io.open(path, encoding='utf-8', errors='replace') as f:
        lines = [l.rstrip('\r\n') for l in f]
    out = {'log': path, 'bytes': os.path.getsize(path), 'lines': len(lines), 'groups': {}, 'skin_lines': [],
           'cmdline_raw': [], 'errors': {'failed_to_compile': 0, 'log_error': 0, 'material_error': 0}, 'error_samples': []}
    for kind, rx in PATTERNS.items():
        hits = [body(l) for l in lines if rx.search(l)]
        if kind == 'lookdev_skin':
            out['skin_lines'] = hits
        if kind == 'cmdline':
            out['cmdline_raw'] = hits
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
        pr = {'logs': {}, 'mismatches': {}, 'asset_check': {}, 'invariants_sha1': {}}
        for ph in PHASES:
            g = logs[ph]['groups']
            pr['logs'][ph] = {
                'bytes': logs[ph]['bytes'], 'lines': logs[ph]['lines'],
                'counts': {k: len(v) for k, v in g.items()},
                'errors': logs[ph]['errors'], 'error_samples': logs[ph]['error_samples'],
                'skin_lines': logs[ph]['skin_lines'],
                'cmdline_normalized': g['cmdline'],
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
        # asset-level round: no runtime skin switch allowed; all skin/outfit/hair switches must be off
        cmd_ok = True
        common_ok = True
        for ph in PHASES:
            raw = '\n'.join(logs[ph]['cmdline_raw'])
            if re.search(r'-CBJQMainSkin|-CBJQMainOutfitWeaponMetallic|-CBJQMainOutfitLeatherRoughness|-CBJQMainOutfitHairRoughness|-CBJQMainFillScale|-CBJQMainContactShadow|-CBJQMainEnvLight|-CBJQMainPerfLog|-CBJQPilotSkinD', raw):
                cmd_ok = False
            normline = '\n'.join(logs[ph]['groups']['cmdline'])
            for tok in ('-ResX=1920', '-ResY=1080', '-CBJQUpscaler=tsr', 'r.ScreenPercentage=100', '-CBJQMainUnit=girl001',
                        '-CBJQMainOutfit=skin01101', '-CBJQMainBg=001', '-CBJQMainShotNoUI', '-CBJQMainFreezePose=0.8',
                        '-CBJQCharacterFreezePose=0.8', '-CBJQMainFaceClip=dlg_stand01', f'-CBJQMainCamPreset={preset}'):
                if tok not in normline:
                    common_ok = False
        chk = {
            'A_no_runtime_skin_switch': not re.search(r'-CBJQMainSkin', '\n'.join(logs['A']['cmdline_raw'] or [''])),
            'B_no_runtime_skin_switch': not re.search(r'-CBJQMainSkin', '\n'.join(logs['B']['cmdline_raw'] or [''])),
            'A2_no_runtime_skin_switch': not re.search(r'-CBJQMainSkin', '\n'.join(logs['A2']['cmdline_raw'] or [''])),
            'no_experimental_switches_any_phase': cmd_ok,
            'common_args_present': common_ok,
            'A_all_skin_switches_off': any('arg=0.000 target=skin_v2_comp on=0 applied=0' in l for l in logs['A']['skin_lines'])
                and any('arg=0.000 target=skin_param_roughnessscale on=0 applied=0' in l for l in logs['A']['skin_lines'])
                and any('arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0' in l for l in logs['A']['skin_lines'])
                and any('arg=0.000 target=skin_param_specular on=0 applied=0' in l for l in logs['A']['skin_lines']),
            'B_all_skin_switches_off': any('arg=0.000 target=skin_v2_comp on=0 applied=0' in l for l in logs['B']['skin_lines'])
                and any('arg=0.000 target=skin_param_roughnessscale on=0 applied=0' in l for l in logs['B']['skin_lines'])
                and any('arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0' in l for l in logs['B']['skin_lines'])
                and any('arg=0.000 target=skin_param_specular on=0 applied=0' in l for l in logs['B']['skin_lines']),
            'A2_all_skin_switches_off': any('arg=0.000 target=skin_v2_comp on=0 applied=0' in l for l in logs['A2']['skin_lines'])
                and any('arg=0.000 target=skin_param_roughnessscale on=0 applied=0' in l for l in logs['A2']['skin_lines'])
                and any('arg=0.000 target=skin_param_subsurfacestrength on=0 applied=0' in l for l in logs['A2']['skin_lines'])
                and any('arg=0.000 target=skin_param_specular on=0 applied=0' in l for l in logs['A2']['skin_lines']),
            'A_no_skin_mid_lines': not any(('param=RoughnessScale' in l or 'param=BloodStrength' in l or 'param=OilStrength' in l or 'param=SubsurfaceStrength' in l or 'param=Specular' in l) for l in logs['A']['skin_lines']),
            'B_no_skin_mid_lines': not any(('param=RoughnessScale' in l or 'param=BloodStrength' in l or 'param=OilStrength' in l or 'param=SubsurfaceStrength' in l or 'param=Specular' in l) for l in logs['B']['skin_lines']),
            'A2_no_skin_mid_lines': not any(('param=RoughnessScale' in l or 'param=BloodStrength' in l or 'param=OilStrength' in l or 'param=SubsurfaceStrength' in l or 'param=Specular' in l) for l in logs['A2']['skin_lines']),
            'A_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in logs['A']['groups']['lookdev_hair']),
            'B_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in logs['B']['groups']['lookdev_hair']),
            'A2_hair_off': any('arg=0.000 target=hair_param_roughness on=0 applied=0' in l for l in logs['A2']['groups']['lookdev_hair']),
            'A_leather_weapon_off': all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in logs['A']['groups']['lookdev_outfit']) for t in ('leather_param_roughness', 'weapon_param_metallic')),
            'B_leather_weapon_off': all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in logs['B']['groups']['lookdev_outfit']) for t in ('leather_param_roughness', 'weapon_param_metallic')),
            'A2_leather_weapon_off': all(any(f'arg=0.000 target={t} on=0 applied=0' in l for l in logs['A2']['groups']['lookdev_outfit']) for t in ('leather_param_roughness', 'weapon_param_metallic')),
            'A_lobby_mat_skinc': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in l for l in logs['A']['groups']['lobby_mat']),
            'B_lobby_mat_skinc': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in l for l in logs['B']['groups']['lobby_mat']),
            'A2_lobby_mat_skinc': any('lobby_mat applied=3 unit=girl001 outfit=skin01101 source=SkinC/weak' in l for l in logs['A2']['groups']['lobby_mat']),
            'A_skin_line_count': len(logs['A']['skin_lines']), 'B_skin_line_count': len(logs['B']['skin_lines']), 'A2_skin_line_count': len(logs['A2']['skin_lines']),
            'cmdline_A_eq_B_eq_A2_after_norm': (logs['A']['groups']['cmdline'] == logs['B']['groups']['cmdline'] == logs['A2']['groups']['cmdline']),
        }
        required = ['A_no_runtime_skin_switch', 'B_no_runtime_skin_switch', 'A2_no_runtime_skin_switch',
                    'no_experimental_switches_any_phase', 'common_args_present',
                    'A_all_skin_switches_off', 'B_all_skin_switches_off', 'A2_all_skin_switches_off',
                    'A_no_skin_mid_lines', 'B_no_skin_mid_lines', 'A2_no_skin_mid_lines',
                    'A_hair_off', 'B_hair_off', 'A2_hair_off', 'A_leather_weapon_off', 'B_leather_weapon_off', 'A2_leather_weapon_off',
                    'A_lobby_mat_skinc', 'B_lobby_mat_skinc', 'A2_lobby_mat_skinc']
        chk['ok'] = all(chk[k] for k in required) and chk['cmdline_A_eq_B_eq_A2_after_norm']
        if not chk['ok']:
            report['ok'] = False
        pr['asset_check'] = chk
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
        print(preset, 'asset_check', {k: v for k, v in pr['asset_check'].items() if isinstance(v, bool)})
        print(preset, 'groups', pr['logs']['A']['counts'])
        print(preset, 'mismatch_groups', [k for k, v in pr['mismatches'].items() if not v['A_eq_B_eq_A2']])
        print(preset, 'lobby_mat', pr['logs']['A']['counts'].get('lobby_mat'), pr['invariants_sha1'].get('lobby_mat'))
    print('errors', report['global_errors'])


if __name__ == '__main__':
    main()
