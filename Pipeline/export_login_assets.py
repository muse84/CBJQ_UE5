# -*- coding: utf-8 -*-
"""Export original login art from the read-only game PAKs via umodel-snowbreak:
 - logo: Startup/UI/Localization/gui_login_icon01_00_Mul (resource id 1008000 = Login.nLogoImage),
 - per-version login backgrounds: Plot/CgPlot/Login_Plots/PoltAsset/Bg/* (static pictures bg_/pic_login_bgXXX,
   animated frame sequences e_login_bg002_001..015 / e_login_bg011_001..006, etc.),
 - Startup/UI/Picture/pic_login* if present.
Read-only sources: D:\\cbjq\\_umodel_probe_paks + G:\\cbjq_recon\\inventory\\catalog.tsv.gz.
Output: Evidence/m6/login/orig/exported/**. Writes Evidence/m6/login/orig/login_art_manifest.json."""
import gzip
import io
import json
import os
import re
import subprocess
import time

ROOT = r'G:\CBJQ_UE5'
RECON = r'G:\cbjq_recon'
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'orig', 'exported')
MANIFEST = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'orig', 'login_art_manifest.json')
EXE = os.path.join(RECON, 'tools', 'umodel-snowbreak', 'umodel_materials.exe')
DOC = os.path.join(RECON, '解包工具实测记录.md')
CATALOG = os.path.join(RECON, 'inventory', 'catalog.tsv.gz')
PAKS = r'D:\cbjq\_umodel_probe_paks'
os.makedirs(OUT, exist_ok=True)


def main():
    key = re.search(r'-aes=(0x[0-9A-Fa-f]+)', io.open(DOC, encoding='utf-8', errors='replace').read()).group(1)
    objs = []
    with gzip.open(CATALOG, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            c = line.rstrip('\n').split('\t')
            path = c[0]
            if not path.endswith('.uasset'):
                continue
            if (path.startswith('Plot/CgPlot/Login_Plots/PoltAsset/Bg/')
                or path in ('Startup/UI/Localization/gui_login_icon01_00_Mul.uasset',)
                or re.match(r'Startup/UI/Picture/(pic_login|gui_login)', path)):
                objs.append('/Game/Content/' + path[:-7])
    objs = sorted(set(objs))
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
    # group by base name
    by_name = {}
    for rel in files:
        stem = os.path.splitext(os.path.basename(rel))[0]
        by_name[stem] = rel
    # version groups from bg names: bg_Login_bgXXX_YY / pic_login_bgXXX / e_login_bgXXX_NNN / login_dlc01_01_NN / bg_PlotLogin_XXX
    versions = {}
    for stem, rel in by_name.items():
        m = re.search(r'login[_]?bg(\d+)', stem, re.I) or re.search(r'login_bg(\d+)', stem, re.I)
        if m:
            versions.setdefault(m.group(1), []).append(rel)
        else:
            m2 = re.search(r'login_dlc(\d+)_(\d+)', stem, re.I)
            if m2:
                versions.setdefault('dlc%s_%s' % (m2.group(1), m2.group(2)), []).append(rel)
            elif 'plotlogin' in stem.lower():
                versions.setdefault('plotlogin', []).append(rel)
    man = {'ok': bool(files), 'objects_requested': len(objs), 'files': files, 'logo': by_name.get('gui_login_icon01_00_Mul'),
           'versions': {k: sorted(v) for k, v in sorted(versions.items())}, 'seconds': round(time.monotonic() - t0, 1),
           'returncode': cp.returncode}
    json.dump(man, open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('exported', len(files), 'versions', len(versions), 'logo', man['logo'], 'sec', man['seconds'])


if __name__ == '__main__':
    main()
