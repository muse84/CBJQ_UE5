# -*- coding: utf-8 -*-
"""Export original main-lobby UI art from the read-only game PAKs via umodel-snowbreak
(same method as export_login_assets.py: APP_Game_UI_0 / Startup / Plot paks under D:\\cbjq\\_umodel_probe_paks).

Objects come from G:\\cbjq_recon\\export\\text\\Settings\\resource\\resource.txt:
  Picture/Main/icon_main_bg001|002|003_1080          original main lobby backgrounds (3)
  Picture/MainGirl/icon_maingirl_bg001..014_1080     original 2D main-girl backgrounds (reference / alternate bg)
  UI/Mainnew/Frames/gui_main01_btn003_02|03|04_png   original main button frames
  UI/Mainnew2/Frames/gui_main05_icon001..009_01_png  original main function icons (9)
  UI/Mainnew2/Frames/gui_main11_other001_04|05_png   original main misc frames
Output: Evidence/m6/mainmenu/orig/exported/**. Writes Evidence/m6/mainmenu/orig/mainui_art_manifest.json."""
import io
import json
import os
import re
import subprocess
import time

ROOT = r'G:\CBJQ_UE5'
RECON = r'G:\cbjq_recon'
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'orig', 'exported')
MANIFEST = os.path.join(ROOT, 'Evidence', 'm6', 'mainmenu', 'orig', 'mainui_art_manifest.json')
EXE = os.path.join(RECON, 'tools', 'umodel-snowbreak', 'umodel_materials.exe')
PAKS = r'D:\cbjq\_umodel_probe_paks'
os.makedirs(OUT, exist_ok=True)


EXTRA_ATLASES = [
    'UI/UI/Common2/Textures/Common',
    'UI/UI/Riki/Textures/Riki',
    'UI/Icon/Props/Props130/Textures/Props130',
    'UI/Icon/Props/Props200/Textures/Props200',
    'UI/Iterative/Icon/Props/130/Textures/Props130',
    'UI/Iterative/Icon/Props/200/Textures/Props200',
    'UI/Icon/PlayerHead/130/Textures/PlayerHead130',
    'UI/Icon/Badge/130/Textures/Badge130',
    'UI/Iterative/Icon/FashionIcon/130/Textures/FashionIcon130',
]


def object_list():
    """All original main-UI frame packages found in the recon catalog (UI/UI/Mainnew*/Frames, pak mount adds the
    extra UI/ prefix in the package path) + the main lobby backgrounds."""
    import gzip
    CATALOG = os.path.join(RECON, 'inventory', 'catalog.tsv.gz')
    objs = []
    with gzip.open(CATALOG, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            c = line.rstrip('\n').split('\t')
            path = c[0]
            if path.endswith('.uasset') and 'Mainnew' in path:
                objs.append('/Game/Content/' + path[:-7])
    for extra in EXTRA_ATLASES:
        objs.append('/Game/Content/' + extra)
    for v in ('001', '002', '003'):
        objs.append('/Game/Content/UI/Picture/Main/icon_main_bg%s_1080' % v)
        objs.append('/Game/Content/Picture/Main/icon_main_bg%s_1080' % v)
    return sorted(set(objs))

def main():
    key = None
    for f in os.listdir(RECON):
        if f.endswith('.md'):
            t = io.open(os.path.join(RECON, f), encoding='utf-8', errors='replace').read()
            m = re.search(r'-aes=(0x[0-9A-Fa-f]+)', t)
            if m:
                key = m.group(1)
                break
    if not key:
        raise RuntimeError('aes key not found in recon docs')
    objs = object_list()
    listfile = os.path.join(OUT, '_objects.txt')
    io.open(listfile, 'w', encoding='utf-8').write('\n'.join(objs) + '\n')
    cmd = [EXE, '-export', '-png', '-game=snow', '-aes=' + key, '-path=' + PAKS, '-out=' + OUT, '-files=' + listfile]
    t0 = time.monotonic()
    cp = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900, cwd=RECON)
    text = cp.stdout.decode('utf-8', 'replace')
    io.open(os.path.join(OUT, '_umodel.log'), 'w', encoding='utf-8').write(text)
    files = []
    for dp, dn, fn in os.walk(OUT):
        for f in fn:
            if f.lower().endswith(('.png', '.jpg', '.tga')):
                files.append(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/'))
    files.sort()
    by_name = {}
    for rel in files:
        by_name[os.path.splitext(os.path.basename(rel))[0]] = rel
    groups = {
        'main_bg': sorted(k for k in by_name if k.startswith('icon_main_bg')),
        'maingirl': sorted(k for k in by_name if k.startswith('icon_maingirl_bg')),
        'main_btn': sorted(k for k in by_name if '_btn' in k),
        'main_icon': sorted(k for k in by_name if '_icon' in k),
        'main_other': sorted(k for k in by_name if ('_other' in k or '_bg' in k) and k.startswith('gui_main')),
    }
    man = {'ok': bool(files), 'objects_requested': len(objs), 'files': files,
           'groups': {k: [by_name[n] for n in v] for k, v in groups.items()},
           'seconds': round(time.monotonic() - t0, 1), 'returncode': cp.returncode}
    json.dump(man, io.open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    missing = [o for o in objs if os.path.splitext(os.path.basename(o))[0] not in by_name]
    print('exported', len(files), 'requested', len(objs), 'missing', len(missing), 'sec', man['seconds'])
    for k, v in groups.items():
        print(k, len(v))
    for m in missing[:12]:
        print('MISS', m)


if __name__ == '__main__':
    main()
