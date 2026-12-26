# -*- coding: utf-8 -*-
"""Export character source textures to PNG for inspection/derived masks (read-only on assets)."""
import json
import os
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'character_materials', 'src_tex')
os.makedirs(OUT, exist_ok=True)

TEX = []
g1 = '/Game/Girl001/ColorLookdev/Textures/'
for n in ('T_girl001_face01_d', 'T_girl001_face01_skin_n', 'T_girl001_face01_skin_rm',
          'T_girl001_body00_d', 'T_girl001_body00_n', 'T_girl001_body01_d',
          'T_girl001_hair01_d', 'T_girl001_eye01_d'):
    TEX.append((g1 + n, n))
g2 = '/Game/CBJQ/Operators/Textures/'
for cid in ('girl002', 'girl007'):
    for n in (cid + '_face01_d', cid + '_body00_d', cid + '_body00_n', cid + '_body01_d', cid + '_body01_n',
              cid + '_hair01_d', cid + '_eye01_d'):
        TEX.append((g2 + n, n))

rep = {'ok': False, 'exported': [], 'errors': []}
try:
    for path, stem in TEX:
        a = unreal.load_asset(path)
        if a is None:
            rep['errors'].append('missing ' + path)
            continue
        fn = os.path.join(OUT, stem + '.png')
        task = unreal.AssetExportTask()
        task.set_editor_property('object', a)
        task.set_editor_property('filename', fn)
        task.set_editor_property('automated', True)
        task.set_editor_property('replace_identical', True)
        task.set_editor_property('prompt', False)
        try:
            task.set_editor_property('exporter', unreal.TextureExporterPNG())
        except Exception as e:
            rep['errors'].append('exporter %s: %s' % (stem, e))
        try:
            res = unreal.Exporter.run_asset_export_task(task)
            rep['exported'].append({'stem': stem, 'file': fn, 'ok': bool(res), 'exists': os.path.exists(fn),
                                    'size': os.path.getsize(fn) if os.path.exists(fn) else 0})
        except Exception as e:
            rep['errors'].append('%s: %s' % (stem, e))
    rep['ok'] = len(rep['errors']) == 0
except Exception:
    rep['errors'].append(traceback.format_exc())
with open(os.path.join(OUT, '_export.json'), 'w', encoding='utf-8') as f:
    json.dump(rep, f, ensure_ascii=False, indent=2)
unreal.log('CBJQ_CHARMAT_EXPORT ok=%s n=%d errors=%d' % (rep['ok'], len(rep['exported']), len(rep['errors'])))
