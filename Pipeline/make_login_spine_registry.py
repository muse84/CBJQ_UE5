# -*- coding: utf-8 -*-
"""Build login_spine_registry.json (v2: per-version bg picture + ordered Spine layers + optional extraSpines).
Sources (all read-only / Evidence):
  Evidence/m6/login/orig/spine/login_spine_manifest.json  (Spine atlas/skel/png files)
  Evidence/m6/login/orig/exported/Game/Plot/CgPlot/Login_Plots/PoltAsset/Bg  (background pictures, relative to BgRel)
Run: python Pipeline/make_login_spine_registry.py [--bg002 <bgfile>] [--order002 <layers order, e.g. 01,02>]"""
import argparse
import json
import os

ROOT = r'G:\CBJQ_UE5'
SP = os.path.join(ROOT, 'Evidence', 'm6', 'login', 'orig', 'spine')
BG_REL = '../exported/Game/Plot/CgPlot/Login_Plots/PoltAsset/Bg/'
REG = os.path.join(SP, 'login_spine_registry.json')

# version key -> (main spine asset safe name, background picture in Bg/)
PAIRS = {
    '001': ('sp_login_bg001__sp_login_bg001', 'bg_PlotLogin_001.png'),
    # 002 tested: bg_Login_bg002_01 (tech hall) fits the Spine character/branch lighting better than bg_PlotLogin_002 (dark snow);
    # layers order 01 (scene, with bj slot) -> 02 (character + branch) kept.
    '002': ('sp_login_bg002_02__pic_login_bg002', 'bg_Login_bg002_01.png'),
    '004': ('sp_login_bg004_01__sp_pic_dlc03_01', 'bg_login_bg004_01.png'),
    '005': ('sp_login_bg005__sp_login_bg005', 'bg_Login_bg005_01.png'),
    '006': ('sp_login_bg006__sp_login_bg006', 'bg_login_bg006_01.png'),
    '007': ('sp_login_bg007__sp_login_bg007', 'bg_Login_bg007_01.png'),
    '008': ('sp_login_bg008__sp_login_bg008', 'bg_login_bg008_01.png'),
    '009': ('sp_login_bg009_01__pic_login_bg009_01', 'bg_login_bg009_01.png'),
    '010': ('sp_login_bg010__sp_login_bg010', 'bg_login_bg010_01.png'),
    '011': ('sp_pic_login_bg011__sp_pic_login_bg011', 'bg_Login_bg011_01.png'),
    '012': ('sp_pic_login_bg012__sp_login_bg012', 'bg_Login_bg012_01.png'),
    '013': ('sp_pic_login_bg013__sp_login_bg013', 'bg_Login_bg013_01.png'),
    '014': ('sp_pic_login_bg014__sp_login_bg014', 'bg_Login_bg014_01.png'),
    '015': ('sp_login_bg015__sp_login_bg015', 'bg_Login_bg015_01.png'),
    '016': ('sp_pic_login_bg016__sp_login_bg016_01', 'bg_login_bg016.png'),
    '017': ('sp_pic_login_bg017__sp_login_bg017', 'bg_login_bg017.png'),
    '018': ('sp_login_bg018__sp_login_bg018', 'bg_login_bg018.png'),
    '019': ('sp_login_bg019__sp_login_bg019', 'bg_login_bg019.png'),
    '020': ('pic_login_bg020__pic_login_bg020', 'pic_login_bg020.png'),
    '021': ('sp_login_bg021__sp_login_bg021', 'pic_login_bg021.png'),
    '022': ('sp_login_bg022__sp_login_bg022_01', 'pic_login_bg022.png'),
    '023': ('sp_login_bg023__sp_login_bg023', 'pic_login_bg023.png'),
    '024': ('sp_login_bg024__sp_login_bg024', 'pic_login_bg024_01.png'),
    '025': ('sp_login_bg025__sp_login_bg025', 'pic_login_bg025_01.png'),
    'dlc01': (None, 'login_dlc01_01_01.png'),   # atlas/png from -atlas asset, skel from -data asset
    'dlc03': ('sp_login_bg004_01__sp_pic_dlc03_01', 'bg_login_bg004_01.png'),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bg002', default='bg_Login_bg002_01.png')
    ap.add_argument('--order002', default='01,02')
    args = ap.parse_args()
    man = json.load(open(os.path.join(SP, 'login_spine_manifest.json'), encoding='utf-8'))['assets']

    def lay(safe):
        rec = man.get(safe) or {}
        out = {}
        for f in rec.get('files', []):
            if f.endswith('.atlas'): out['atlas'] = safe + '/' + f
            elif f.endswith(('.skel', '.json')): out['skel'] = safe + '/' + f
            elif f.endswith('.png'): out['png'] = safe + '/' + f
        return out or None

    versions = {}
    for key, (safe, bg) in PAIRS.items():
        if key == '002':
            bg = args.bg002
        layers = []
        if key == 'dlc01':
            a = lay('sp_cgdlc01__sp_cgdlc01-atlas')
            d = lay('sp_cgdlc01__sp_cgdlc01-data')
            if a and d:
                layers.append({'atlas': a['atlas'], 'skel': d['skel'], 'png': a['png']})
        elif key == '002':
            order = [x.strip() for x in args.order002.split(',') if x.strip()]
            for which in order:
                l = lay('sp_login_bg002_%s__pic_login_bg002' % which)
                if l: layers.append(l)
        else:
            l = lay(safe)
            if l and all(k in l for k in ('atlas', 'skel', 'png')): layers.append(l)
        if not layers:
            print('MISSING', key)
            continue
        ent = {'bg': bg, 'layers': layers}
        ent.update(layers[0])  # v1 compatibility (first layer)
        versions[key] = ent
    reg = {'ok': True, 'root': SP.replace('\\', '/'), 'bgRoot': BG_REL, 'versions': versions}
    json.dump(reg, open(REG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('registry versions', len(versions), 'total layers', sum(len(v['layers']) for v in versions.values()),
          '002 bg', versions['002']['bg'], '002 layers', [l['atlas'].split('/')[0] for l in versions['002']['layers']])


if __name__ == '__main__':
    main()
