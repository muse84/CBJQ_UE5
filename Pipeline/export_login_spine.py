# -*- coding: utf-8 -*-
"""Step 1 of login Spine (route A): export all original login Spine assets from the read-only paks.
umodel-snowbreak `-export -spine -png` works directly on the Spine data objects (same as recon doc §5.3):
 -> <name>.atlas (text atlas), <name>.skel (Spine JSON text, 3.8.x), <name>.png (atlas page).
Enumerates Plot/CgPlot/Login_Plots/PoltAsset/Spine/**/*.uasset excluding Textures/ and Effect/.
Output: Evidence/m6/login/orig/spine/<asset>/... ; manifest login_spine_manifest.json."""
import gzip
import io
import json
import os
import re
import subprocess
import time

ROOT = r'G:\CBJQ_UE5'
RECON = r'G:\cbjq_recon'
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'orig', 'spine')
MANIFEST = os.path.join(OUT, 'login_spine_manifest.json')
EXE = os.path.join(RECON, 'tools', 'umodel-snowbreak', 'umodel_materials.exe')
DOC = os.path.join(RECON, '解包工具实测记录.md')
CATALOG = os.path.join(RECON, 'inventory', 'catalog.tsv.gz')
PAKS = r'D:\cbjq\_umodel_probe_paks'
os.makedirs(OUT, exist_ok=True)
PREFIX = 'Plot/CgPlot/Login_Plots/PoltAsset/Spine/'


def main():
    key = re.search(r'-aes=(0x[0-9A-Fa-f]+)', io.open(DOC, encoding='utf-8', errors='replace').read()).group(1)
    objs = []
    with gzip.open(CATALOG, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            c = line.rstrip('\n').split('\t')
            path = c[0]
            if not path.startswith(PREFIX) or not path.endswith('.uasset'):
                continue
            rel = path[len(PREFIX):-7]
            parts = rel.split('/')
            if any(p in ('Textures', 'Effect') for p in parts[:-1]):
                continue
            objs.append(rel)
    objs = sorted(set(objs))
    rep = {'ok': True, 'count': len(objs), 'assets': {}, 'started': time.strftime('%Y-%m-%d %H:%M:%S')}
    for rel in objs:
        safe = rel.replace('/', '__')
        dst = os.path.join(OUT, safe)
        os.makedirs(dst, exist_ok=True)
        obj = '/Game/Content/' + PREFIX + rel
        cmd = [EXE, '-export', '-spine', '-png', '-game=snow', '-aes=' + key, '-path=' + PAKS, '-out=' + dst, obj]
        t0 = time.monotonic()
        cp = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, cwd=RECON)
        text = cp.stdout.decode('utf-8', 'replace')
        io.open(os.path.join(dst, '_umodel.log'), 'w', encoding='utf-8').write(text)
        files = []
        for dp, dn, fn in os.walk(dst):
            for f in fn:
                if f.lower().endswith(('.atlas', '.skel', '.json', '.png')) and not f.startswith('_'):
                    files.append(os.path.relpath(os.path.join(dp, f), dst).replace('\\', '/'))
        files.sort()
        info = {'src': obj, 'rel': rel, 'files': files, 'seconds': round(time.monotonic() - t0, 1)}
        for f2 in files:
            p = os.path.join(dst, f2)
            if f2.lower().endswith(('.skel', '.json')):
                try:
                    j = json.load(io.open(p, 'r', encoding='utf-8', errors='replace'))
                    info['spineVersion'] = (j.get('skeleton') or {}).get('spine')
                    info['bones'] = len(j.get('bones') or [])
                    info['slots'] = len(j.get('slots') or [])
                    info['skins'] = len(j.get('skins') or [])
                    info['animations'] = list((j.get('animations') or {}).keys())
                except Exception as e:
                    info['parseError'] = repr(e)
            if f2.lower().endswith('.atlas'):
                info['atlasFile'] = f2
                try:
                    lines = io.open(p, encoding='utf-8', errors='replace').read().splitlines()
                    info['atlasHead'] = lines[:6]
                    info['atlasPages'] = [l.strip() for l in lines if l.strip().lower().endswith('.png')]
                except Exception:
                    pass
            if f2.lower().endswith('.png'):
                info.setdefault('pngFiles', []).append(f2)
        rep['assets'][safe] = info
        if not any(f.lower().endswith(('.skel', '.json')) for f in files):
            rep['ok'] = False
        print(safe, '->', len(files), 'files', info.get('spineVersion'), 'anim', info.get('animations'), 'sec', info['seconds'], flush=True)
    rep['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    json.dump(rep, open(MANIFEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('DONE ok', rep['ok'], 'assets', rep['count'])


if __name__ == '__main__':
    main()
