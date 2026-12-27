# -*- coding: utf-8 -*-
"""Derive girl020 (卜卜) second-layer maps with the SAME algorithms/seeds style as the three base chars.

Local Python (no UE). Reads only read-only recon source PNGs (copies the 7 source maps to
Evidence/m6/character_girl020/src_tex for provenance) and writes derived PNGs to
Evidence/m6/character_girl020/derived_src/:
  T_Char_girl020_FaceDetail_d, OilMask_r, PoreFine_n, BodyPoreFine_n, HairFine_n  (from make_character_life_textures.py)
  T_Char_girl020_EyeDetail_d, EyeWetMask_r                                       (from make_character_eye_v3_textures.py)
The original textures are never modified. UE import is done by Pipeline/ue/import_girl020.py.
"""
import importlib.util
import json
import os
import shutil

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.environ.get('CBJQ_SOURCE_ROOT', r'G:\cbjq_recon')
EV = os.path.join(ROOT, 'Evidence', 'm6', 'character_girl020')
SRC_TEX = os.path.join(EV, 'src_tex')
OUT = os.path.join(EV, 'derived_src')
GIRL = 'girl020'
SEED_LIFE = 2020
SEED_EYE = 2202

MESHROOT = os.path.join(SRC, 'work', 'characters_unpack', 'meshes', 'girl020')
SRC_COPY = {
    'girl020_face01_d.png': r'girl020_face01_skm\Game\Characters\Girl\girl020\Materials\girl020_face01_d.png',
    'girl020_eye01_d.png': r'girl020_face01_skm\Game\Characters\Girl\girl020\Materials\girl020_eye01_d.png',
    'girl020_eye01_shadow.png': r'girl020_face01_skm\Game\Characters\Girl\girl020\Materials\girl020_eye01_shadow.png',
    'girl020_body00_d.png': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body00_d.png',
    'girl020_body00_n.png': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body00_n.png',
    'girl020_body01_d.png': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_d.png',
    'girl020_body01_n.png': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_body01_n.png',
    'girl020_hair01_d.png': r'girl020_body01_skm\Game\Characters\Girl\girl020\Materials\girl020_hair01_d.png',
}


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    os.makedirs(SRC_TEX, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    copied = []
    for dst, rel in SRC_COPY.items():
        s = os.path.join(MESHROOT, rel)
        d = os.path.join(SRC_TEX, dst)
        shutil.copyfile(s, d)
        copied.append({'src': s, 'dst': d, 'bytes': os.path.getsize(d)})

    life = load_mod('life_tex', os.path.join(ROOT, 'Pipeline', 'ue', 'make_character_life_textures.py'))
    life.SRC = SRC_TEX
    life.OUT = OUT
    life.SEEDS[GIRL] = SEED_LIFE
    summary = {'girl': GIRL, 'seed_life': SEED_LIFE, 'seed_eye': SEED_EYE, 'copied': copied}
    info = {}
    info.update(life.face_detail(GIRL))
    info.update(life.oil_masks(GIRL))
    info.update(life.fine_normals(GIRL))
    info.update(life.hair_fine(GIRL))
    summary['life'] = info

    eye = load_mod('eye_tex', os.path.join(ROOT, 'Pipeline', 'ue', 'make_character_eye_v3_textures.py'))
    eye.SRC = SRC_TEX
    eye.OUT = OUT
    eye.EYE_D[GIRL] = 'girl020_eye01_d.png'
    eye.SEEDS[GIRL] = SEED_EYE
    summary['eye'] = eye.process(GIRL)

    with open(os.path.join(EV, 'derive.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print('derived files:', sorted(x for x in os.listdir(OUT) if x.endswith('.png')))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
