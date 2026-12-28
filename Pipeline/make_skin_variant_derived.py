# -*- coding: utf-8 -*-
"""Per-variant derived textures for imported outfit variants (task: variant derived maps).

For every variant in Evidence/m6/character_skins/import_report.json:
  - checks UV layout isomorphism of the variant face01/body01 meshes against its base girl (glTF TEXCOORD_0 histogram)
  - regenerates the 7 derived maps with the SAME algorithms/parameters as the base characters:
      FaceDetail_d / OilMask_r / PoreFine_n / BodyPoreFine_n / HairFine_n  (make_character_life_textures.py, per-variant seed)
      EyeDetail_d / EyeWetMask_r                                        (make_character_eye_v3_textures.py, variant eye diffuse)
    using the variant's own source textures, written to
      Evidence/m6/character_skins/derived_work/<variant>/T_Char_<variant>_*.png
  - when the face UV layout is not isomorphic, FaceDetail_d / OilMask_r are baked in the variant's own UV
    from its 3D face geometry (3D-Gaussian region fields calibrated on the base face) + its own face albedo
    cues via Pipeline/ue/make_variant_face_masks.py (no base UV positions reused; still falls back only if
    generation fails).
UE import + MI re-pointing is done by Pipeline/ue/apply_skin_variant_derived.py.
Run: python Pipeline/make_skin_variant_derived.py
"""
import importlib.util
import io
import json
import os
import shutil
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECON = os.environ.get('CBJQ_SOURCE_ROOT', r'G:\cbjq_recon')
MESHR = os.path.join(RECON, 'work', 'characters_unpack', 'meshes')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_skins')
WORK = os.path.join(EVID, 'derived_work')
GIRL_OF = {'girl001': 'girl001', 'girl002': 'girl002', 'girl007': 'girl007', 'girl020': 'girl020'}


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def find_gltf(variant, part):
    root = os.path.join(MESHR, variant)
    best = None
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.gltf') and ('%s_%s' % (variant.lower(), part)) in f.lower():
                return os.path.join(dp, f)
    return best


def find_tex(variant, key, prefer_variant=True):
    """key e.g. 'face01_d' -> path of a png whose basename contains key."""
    root = os.path.join(MESHR, variant)
    cands = []
    for dp, dn, fn in os.walk(root):
        for f in fn:
            fl = f.lower()
            if fl.endswith('.png') and key in fl:
                p = os.path.join(dp, f)
                if p.endswith('shadowmap_new.png') or 'normal.png' in fl:
                    continue
                cands.append(p)
    if not cands:
        return None
    # prefer textures owned by the variant (not shared base girl dir / Engine)
    cands.sort(key=lambda p: (0 if os.path.basename(p).lower().startswith(('girl020', 'girl01', 'girl007', 'girl002')) else 1, len(os.path.basename(p))))
    return cands[0]


def load_uv(gltf_path):
    d = json.load(io.open(gltf_path, encoding='utf-8'))
    bin_path = os.path.join(os.path.dirname(gltf_path), d['buffers'][0]['uri'])
    data = open(bin_path, 'rb').read()
    out = []
    for m in d.get('meshes', []):
        for p in m.get('primitives', []):
            acc_i = (p.get('attributes') or {}).get('TEXCOORD_0')
            if acc_i is None:
                continue
            acc = d['accessors'][acc_i]
            if acc.get('componentType') != 5126 or acc.get('type') != 'VEC2':
                continue
            bv = d['bufferViews'][acc['bufferView']]
            off = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
            stride = bv.get('byteStride') or 8
            n = acc['count']
            step = max(1, n // 20000)
            for i in range(0, n, step):
                o = off + i * stride
                u, v = struct.unpack_from('<ff', data, o)
                out.append((u, v))
    return out


def uv_stats(uv):
    if not uv:
        return None
    n = len(uv)
    mu = sum(u for u, v in uv) / n
    mv = sum(v for u, v in uv) / n
    hist = [[0] * 16 for _ in range(16)]
    for u, v in uv:
        iu = min(15, max(0, int(u * 16)))
        iv = min(15, max(0, int(v * 16)))
        hist[iu][iv] += 1
    flat = [c / n for row in hist for c in row]
    return {'n': n, 'mean_u': round(mu, 4), 'mean_v': round(mv, 4), 'hist': flat}


def uv_cosine(a, b):
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a['hist'], b['hist']))
    na = sum(x * x for x in a['hist']) ** 0.5
    nb = sum(y * y for y in b['hist']) ** 0.5
    return dot / (na * nb) if na and nb else 0.0


def main():
    rep = json.load(io.open(os.path.join(EVID, 'import_report.json'), encoding='utf-8'))
    variants = list(rep['skins'].keys())
    life = load_mod('life_tex', os.path.join(ROOT, 'Pipeline', 'ue', 'make_character_life_textures.py'))
    eye = load_mod('eye_tex', os.path.join(ROOT, 'Pipeline', 'ue', 'make_character_eye_v3_textures.py'))
    fmask = load_mod('face_masks_3d', os.path.join(ROOT, 'Pipeline', 'ue', 'make_variant_face_masks.py'))
    base_uv = {}
    for g in ('girl001', 'girl002', 'girl007', 'girl020'):
        base_uv[g] = {}
        for part in ('face01', 'body01'):
            p = find_gltf(g, part)
            if p:
                base_uv[g][part] = uv_stats(load_uv(p))
    manifest = {'variants': {}}
    for v in variants:
        rec = rep['skins'][v]
        girl = rec['girl']
        out = os.path.join(WORK, v)
        os.makedirs(out, exist_ok=True)
        src = os.path.join(out, 'src_tex')
        os.makedirs(src, exist_ok=True)
        info = {'girl': girl, 'skin_id': rec['skin_id'], 'files': {}, 'fallback_base': [], 'uv': {}}
        # UV isomorphism vs base girl
        iso = {}
        for part in ('face01', 'body01'):
            gp = find_gltf(v, part)
            uv = uv_stats(load_uv(gp)) if gp else None
            buv = base_uv.get(girl, {}).get(part)
            cos = uv_cosine(uv, buv) if uv and buv else 0.0
            dmu = abs(uv['mean_u'] - buv['mean_u']) if uv and buv else 9.0
            dmv = abs(uv['mean_v'] - buv['mean_v']) if uv and buv else 9.0
            same = bool(uv and buv and cos >= 0.93 and dmu <= 0.05 and dmv <= 0.05)
            iso[part] = {'cosine': round(cos, 4), 'mean_u': uv['mean_u'] if uv else None, 'mean_v': uv['mean_v'] if uv else None,
                         'base_mean_u': buv['mean_u'] if buv else None, 'base_mean_v': buv['mean_v'] if buv else None,
                         'dmu': round(dmu, 4), 'dmv': round(dmv, 4), 'isomorphic': same, 'samples': uv['n'] if uv else 0}
        info['uv'] = iso
        # seeds: deterministic per variant
        seed_life = 1000 + (zlib.crc32(v.encode('utf-8')) % 8000) + 2000
        seed_eye = 5000 + (zlib.crc32((v + '_eye').encode('utf-8')) % 4000) + 2000
        life.SRC = src
        life.OUT = out
        life.SEEDS[v] = seed_life
        fm = {}
        try:
            fm.update(life.face_detail(v))
        except Exception as exc:
            info.setdefault('errors', []).append('face_detail: %r' % exc)
        try:
            fm.update(life.oil_masks(v))
        except Exception as exc:
            info.setdefault('errors', []).append('oil: %r' % exc)
        try:
            fm.update(life.fine_normals(v))
        except Exception as exc:
            info.setdefault('errors', []).append('fine_normals: %r' % exc)
        try:
            fm.update(life.hair_fine(v))
        except Exception as exc:
            info.setdefault('errors', []).append('hair_fine: %r' % exc)
        info['seed_life'] = seed_life
        info['seed_eye'] = seed_eye
        info['life_metrics'] = fm
        # eye maps: variant eye diffuse copied as src_tex/eye01_d.png
        eye_src = find_tex(v, 'eye01_d')
        info['eye_source'] = eye_src
        if eye_src:
            shutil.copyfile(eye_src, os.path.join(src, 'eye01_d.png'))
            eye.SRC = src
            eye.OUT = out
            eye.EYE_D[v] = 'eye01_d.png'
            eye.SEEDS[v] = seed_eye
            try:
                info['eye_metrics'] = eye.process(v)
            except Exception as exc:
                info.setdefault('errors', []).append('eye: %r' % exc)
        else:
            info['fallback_base'] += ['EyeDetail_d', 'EyeWetMask_r']
            info.setdefault('errors', []).append('eye01_d texture not found')
        # face UV-dependent maps: non-isomorphic faces get masks baked in their own UV from 3D geometry + own albedo
        if not iso['face01']['isomorphic']:
            try:
                info['face_masks_3d'] = fmask.generate(v, out, seed_life)
            except Exception as exc:
                info.setdefault('errors', []).append('face_masks_3d: %r' % exc)
                info['fallback_base'] += ['FaceDetail_d', 'OilMask_r']
                for f in ('T_Char_%s_FaceDetail_d.png' % v, 'T_Char_%s_OilMask_r.png' % v):
                    fp = os.path.join(out, f)
                    if os.path.exists(fp):
                        os.remove(fp)
        for fn in sorted(os.listdir(out)):
            if fn.lower().endswith('.png'):
                info['files'][fn] = os.path.getsize(os.path.join(out, fn))
        manifest['variants'][v] = info
        print(v, 'iso face/body', iso['face01']['isomorphic'], iso['body01']['isomorphic'],
              'cos', iso['face01']['cosine'], iso['body01']['cosine'], 'fallback', info['fallback_base'], 'files', len(info['files']))
    with io.open(os.path.join(EVID, 'derived_work_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
