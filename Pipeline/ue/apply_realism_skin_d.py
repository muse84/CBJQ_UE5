# -*- coding: utf-8 -*-
"""R1-D low-risk skin pilot (v8 #3): clone /Game/CBJQ/RealismPilot/SkinC/weak/* MIs to SkinD/weak/*
and nudge a few scalars toward original MI values (original skin MI Specular=1.0, SSS driven by Ramp/LightingCurves):
  Specular 0.46 -> 0.62, SubsurfaceStrength 0.70 -> 0.82, OilSpecBoost_body 0.08 -> 0.12.
Default OFF (C++ CVar r.CBJQ.PilotSkinD or -CBJQPilotSkinD selects SkinD/weak in the lobby)."""
import io, json, os, time, traceback
import unreal

ROOT = r'G:\CBJQ_UE5'
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'materials', 'skin_d_pilot.json')
SRC = '/Game/CBJQ/RealismPilot/SkinC/weak'
DST = '/Game/CBJQ/RealismPilot/SkinD/weak'
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'mis': []}
mel = unreal.MaterialEditingLibrary

def save(a):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([a.get_outermost()], False)
        return True
    except Exception as e:
        REPORT['warnings'].append('save %r' % e)
        return False

def main():
    eal = unreal.EditorAssetLibrary
    assets = eal.list_assets(SRC, recursive=False, include_folder=False)
    for p in assets:
        name = p.rsplit('/', 1)[-1].split('.')[0]
        dst = DST + '/' + name
        if eal.does_asset_exist(dst):
            eal.delete_asset(dst)
        mic = eal.duplicate_asset(p, dst)
        if mic is None:
            REPORT['errors'].append('dup failed ' + p)
            continue
        part = 'face' if 'face' in name else ('body' if 'body' in name else 'other')
        overrides = {'Specular': 0.62, 'SubsurfaceStrength': 0.82}
        if part == 'body':
            overrides['OilSpecBoost'] = 0.12
        applied = {}
        for k, v in overrides.items():
            try:
                mel.set_material_instance_scalar_parameter_value(mic, k, float(v))
                applied[k] = v
            except Exception as e:
                REPORT['warnings'].append('%s %s: %r' % (name, k, e))
        try:
            mel.update_material_instance(mic)
        except Exception:
            pass
        save(mic)
        REPORT['mis'].append({'mi': dst, 'source': p, 'part': part, 'applied': applied})
    REPORT['ok'] = len(REPORT['mis']) > 0 and not REPORT['errors']

try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with io.open(OUT, 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
