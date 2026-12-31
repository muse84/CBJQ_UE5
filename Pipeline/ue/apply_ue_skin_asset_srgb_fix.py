# -*- coding: utf-8 -*-
"""Round UE-skin-asset-1: set srgb=False on the five girl001 SkinC/weak mask textures and save the assets.
Writes asset_modify_result.json (before/after property per asset, saved flag). Backup is done at file level before."""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT_DIR = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-ue-skin-asset')
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, 'asset_modify_result.json')
LOG = os.path.join(OUT_DIR, 'asset_modify_lines.txt')
TARGETS = [
    '/Game/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_FaceRoughC_weak_r',
    '/Game/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_BodyRoughC_weak_r',
    '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_FaceBlood_r',
    '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_BodyBlood_r',
    '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_OilMask_r',
]
R = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'assets': {}}
LINES = []


def log(m):
    s = str(m)
    LINES.append(s)
    unreal.log('CBJQ_SKIN_ASSET ' + s)


def main():
    for path in TARGETS:
        row = {'path': path}
        try:
            t = unreal.load_asset(path)
            if not t:
                row['error'] = 'not_found'
                R['assets'][path] = row
                log('MISSING %s' % path)
                R['errors'].append('not_found ' + path)
                continue
            row['class'] = t.get_class().get_name()
            row['srgb_before'] = str(t.get_editor_property('srgb'))
            t.set_editor_property('srgb', False)
            row['srgb_after_set'] = str(t.get_editor_property('srgb'))
            # PostEditChange if exposed (rebuilds resource in editor); ignore if unavailable.
            for fn in ('post_edit_change', 'post_edit_change_property'):
                if hasattr(t, fn):
                    try:
                        if fn == 'post_edit_change':
                            getattr(t, fn)()
                        else:
                            getattr(t, fn)('srgb')
                        row[fn] = 'ok'
                    except Exception as e:
                        row[fn] = 'ERR:%r' % (e,)
            saved = False
            for call in ('save_loaded', 'save_asset'):
                try:
                    if call == 'save_loaded':
                        saved = bool(unreal.EditorAssetLibrary.save_loaded_asset(t, False))
                    else:
                        saved = bool(unreal.EditorAssetLibrary.save_asset(path, False))
                except Exception as e:
                    row['save_%s_err' % call] = repr(e)
                if saved:
                    row['save_via'] = call
                    break
            row['saved'] = saved
            # re-read property on the same object after save
            try:
                row['srgb_after_save'] = str(t.get_editor_property('srgb'))
            except Exception as e:
                row['srgb_after_save'] = 'ERR:%s' % e
            R['assets'][path] = row
            log('%s before=%s after_set=%s after_save=%s saved=%s via=%s' % (
                path.split('/')[-1], row['srgb_before'], row['srgb_after_set'],
                row.get('srgb_after_save'), saved, row.get('save_via')))
            if str(t.get_editor_property('srgb')) != 'False' or not saved:
                R['errors'].append('failed ' + path)
        except Exception as e:
            row['error'] = repr(e)
            R['assets'][path] = row
            R['errors'].append('%s: %r' % (path, e))
            log('ERROR %s %r' % (path, e))
    R['ok'] = len(R['errors']) == 0


try:
    main()
except Exception:
    R['errors'].append(traceback.format_exc())
finally:
    R['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    with open(LOG, 'w', encoding='utf-8') as f:
        f.write('\n'.join(LINES) + '\n')
    rep = os.environ.get('CBJQ_PY_REPORT')
    if rep:
        with open(rep, 'w', encoding='utf-8') as f:
            json.dump({'ok': R['ok'], 'errors': R['errors'], 'out': OUT}, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
