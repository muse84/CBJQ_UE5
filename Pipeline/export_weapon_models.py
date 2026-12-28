# -*- coding: utf-8 -*-
"""Export wp07a / wp10a weapon meshes + textures from the read-only game PAKs via umodel-snowbreak.
Source read-only: D:/cbjq/_umodel_probe_paks, G:/cbjq_recon/inventory/catalog.tsv.gz, tools/umodel-snowbreak.
Outputs (gitignored Evidence): Evidence/m6/weapon_models/<weapon>/...
Run: python Pipeline/export_weapon_models.py
"""
import gzip
import io
import json
import os
import re
import subprocess
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECON = os.environ.get('CBJQ_RECON', r'G:\cbjq_recon')
OUT = os.path.join(ROOT, 'Evidence', 'm6', 'weapon_models')
EXE = os.path.join(RECON, 'tools', 'umodel-snowbreak', 'umodel_materials.exe')
DOC = os.path.join(RECON, '解包工具实测记录.md')
CATALOG = os.path.join(RECON, 'inventory', 'catalog.tsv.gz')
PAKS = r'D:\cbjq\_umodel_probe_paks'

JOBS = [
    {'weapon': 'wp07a', 'object': 'wp07a_a001a_sm'},
    {'weapon': 'wp10a', 'object': 'wp10a_a001a_s_sm'},
    {'weapon': 'wp10a', 'object': 'wp10a_001a_l_h_sm'},
    {'weapon': 'wp10a', 'object': 'wp10a_magazine001a_s_sm'},
    {'weapon': 'wp10a', 'object': 'wp10a_grip001a_s_sm'},
    {'weapon': 'wp07a', 'object': 'wp07a_attach001a_sm'},
    {'weapon': 'wp07a', 'object': 'wp07a_muzzle001a_sm'},
    {'weapon': 'wp07a', 'object': 'wp07a_trigger001a_sm'},
]


def main():
    key = re.search(r'-aes=(0x[0-9A-Fa-f]+)', io.open(DOC, encoding='utf-8', errors='replace').read()).group(1)
    by_stem = {}
    with gzip.open(CATALOG, 'rt', encoding='utf-8', errors='replace') as f:
        for line in f:
            p = line.split('\t', 1)[0]
            if p.endswith('.uasset'):
                by_stem.setdefault(os.path.splitext(os.path.basename(p))[0], []).append(p)
    results = []
    for j in JOBS:
        obj = j['object']
        dst = os.path.join(OUT, j['weapon'])
        os.makedirs(dst, exist_ok=True)
        src = by_stem.get(obj, [])
        rec = {'weapon': j['weapon'], 'object': obj, 'sources': src, 'outDir': dst}
        if not src:
            rec['error'] = 'object not in catalog'
            results.append(rec)
            print('SKIP', obj, rec['error'])
            continue
        # only the primary package chosen by unique stem; umodel resolves loaded packages via paks
        cmd = [EXE, '-export', '-gltf', '-png', '-game=snow', '-aes=' + key, '-path=' + PAKS, '-out=' + dst, obj]
        t0 = time.monotonic()
        try:
            cp = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, cwd=RECON)
            text = cp.stdout.decode('utf-8', 'replace')
            rec['returncode'] = cp.returncode
        except Exception as exc:
            text = repr(exc)
            rec['returncode'] = -1
        rec['seconds'] = round(time.monotonic() - t0, 1)
        with io.open(os.path.join(OUT, '%s_%s.log' % (j['weapon'], obj)), 'w', encoding='utf-8') as f:
            f.write(text)
        files = []
        for dp, dn, fn in os.walk(dst):
            for f in fn:
                files.append(os.path.relpath(os.path.join(dp, f), dst).replace('\\', '/'))
        rec['files'] = sorted(files)
        rec['ok'] = any(f.lower().endswith('.gltf') and obj.lower() in f.lower() for f in files)
        results.append(rec)
        print(obj, 'rc', rec['returncode'], 'sec', rec['seconds'], 'files', len(files), 'gltf', rec['ok'])
    with io.open(os.path.join(OUT, 'export_report.json'), 'w', encoding='utf-8') as f:
        json.dump({'ok': True, 'results': results}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
