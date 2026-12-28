# -*- coding: utf-8 -*-
"""3D face-mesh driven FaceDetail_d / OilMask_r for variants with non-isomorphic face UV.

The 8 outfit variants (girl001b / girl001b_02 / girl002b / girl002b_02 / girl007a /
girl007a_02 / girl007a_04 / girl007a_05) share the exact face surface (same 3D vertex
positions / bounds) as their base girl but store it in a different UV atlas, so the base
UV-space ellipse masks cannot be reused.

Instead of copying base UV positions this module:
  1. calibrates 3D region fields (cheeks / T-zone / nose / eyelids / lips / hairline)
     from the base girl's own face mesh by projecting her base UV mask through the 3D
     vertex positions (weighted mean + covariance Gaussian in head-local (|z|, y, x)),
  2. evaluates those 3D region fields on the variant's own face01_inst vertex positions,
  3. modulates them with the variant's own face albedo (lip redness, dark hair / low luma)
     sampled in the variant's own UV space,
  4. rasterises the per-vertex fields in the variant's own UV atlas, then applies the SAME
     detail / oil formulas and intensities as make_character_life_textures.py.

Outputs: T_Char_<variant>_FaceDetail_d.png and T_Char_<variant>_OilMask_r.png in out_dir.
"""
import glob
import importlib.util
import io
import json
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECON = os.environ.get('CBJQ_SOURCE_ROOT', r'G:\cbjq_recon')
MESHR = os.path.join(RECON, 'work', 'characters_unpack', 'meshes')
REGIONS = ('cheeks', 'tzone', 'nose', 'lids', 'lips', 'hairline')
BASE_OF = {'girl001b': 'girl001', 'girl002b': 'girl002', 'girl007a': 'girl007'}


def _load_life():
    spec = importlib.util.spec_from_file_location(
        'life_tex', os.path.join(ROOT, 'Pipeline', 'ue', 'make_character_life_textures.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LIFE = _load_life()


def base_girl_of(variant):
    for k, g in BASE_OF.items():
        if variant.startswith(k):
            return g
    return variant[:7]


def find_gltf(variant, part='face01'):
    root = os.path.join(MESHR, variant)
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.gltf') and ('%s_%s' % (variant.lower(), part)) in f.lower():
                return os.path.join(dp, f)
    return None


def find_tex(variant, key):
    root = os.path.join(MESHR, variant)
    cands = []
    for dp, dn, fn in os.walk(root):
        for f in fn:
            fl = f.lower()
            if fl.endswith('.png') and key in fl and 'normal.png' not in fl and 'shadowmap' not in fl:
                cands.append(os.path.join(dp, f))
    if not cands:
        return None
    cands.sort(key=lambda p: (0 if os.path.basename(p).lower().startswith(variant[:7].lower()) else 1,
                              len(os.path.basename(p))))
    return cands[0]


def load_face_mesh(gltf_path):
    d = json.load(io.open(gltf_path, encoding='utf-8'))
    data = open(os.path.join(os.path.dirname(gltf_path), d['buffers'][0]['uri']), 'rb').read()

    def acc(i):
        a = d['accessors'][i]
        bv = d['bufferViews'][a['bufferView']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = {5126: 'f4', 5123: 'u2', 5125: 'u4', 5121: 'u1'}[a['componentType']]
        return np.frombuffer(data, dtype=dt, count=a['count'] * nc, offset=off).reshape(a['count'], nc)

    for m in d.get('meshes', []):
        for pr in m.get('primitives', []):
            mat = d['materials'][pr['material']]['name']
            if mat.endswith('_face01_inst'):
                at = pr['attributes']
                return (acc(at['POSITION']).astype(np.float32),
                        acc(at['TEXCOORD_0']).astype(np.float32),
                        acc(pr['indices']).reshape(-1, 3).astype(np.int64))
    raise RuntimeError('face01_inst primitive not found in ' + gltf_path)


def ellipse(uv, cx, cy, sx, sy):
    u, v = uv[..., 0], uv[..., 1]
    return np.exp(-(((u - cx) / sx) ** 2 + ((v - cy) / sy) ** 2))


def base_uv_masks(uv):
    """Exact copy of make_character_life_textures.face_masks evaluated at uv (wrapped 0..1)."""
    uv = uv % 1.0
    cheeks = 0.5 * (ellipse(uv, 0.26, 0.47, 0.11, 0.12) + ellipse(uv, 0.74, 0.47, 0.11, 0.12))
    tzone = np.clip(0.75 * ellipse(uv, 0.50, 0.27, 0.075, 0.20) + 0.65 * ellipse(uv, 0.50, 0.10, 0.24, 0.07), 0, 1)
    nose = ellipse(uv, 0.50, 0.47, 0.045, 0.055)
    lids = 0.5 * (ellipse(uv, 0.355, 0.315, 0.075, 0.055) + ellipse(uv, 0.645, 0.315, 0.075, 0.055))
    lips = np.clip(ellipse(uv, 0.50, 0.625, 0.115, 0.07) + 0.9 * ellipse(uv, 0.50, 0.665, 0.075, 0.04), 0, 1)
    hairline = np.clip((0.17 - uv[..., 1]) / 0.10, 0, 1)
    return {'cheeks': cheeks, 'tzone': tzone, 'nose': nose, 'lids': lids, 'lips': lips, 'hairline': hairline}


def _unwrap_tri(uv_tri):
    uv = uv_tri.copy()
    if uv[:, 0].max() - uv[:, 0].min() > 0.5:
        uv[:, 0] = np.where(uv[:, 0] < 0.5, uv[:, 0] + 1.0, uv[:, 0])
    return uv


def raster_attrs(P, UV, I, vals, size):
    """Rasterise per-vertex attribute dict vals (name -> (N,) or (N,C)) into UV atlas."""
    names = list(vals.keys())
    out = {k: np.zeros((size, size) + (vals[k].shape[1:] if vals[k].ndim > 1 else ()), np.float32)
           for k in names}
    hit = np.zeros((size, size), bool)
    for tri in I:
        uv = _unwrap_tri(UV[tri])
        X = uv[:, 0] * size - 0.5
        Y = uv[:, 1] * size - 0.5
        x0 = max(0, int(np.floor(X.min()))); x1 = min(size - 1, int(np.ceil(X.max())))
        y0 = max(0, int(np.floor(Y.min()))); y1 = min(size - 1, int(np.ceil(Y.max())))
        if x1 < x0 or y1 < y0:
            continue
        den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
        if abs(den) < 1e-9:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        a = ((Y[1] - Y[2]) * (xs - X[2]) + (X[2] - X[1]) * (ys - Y[2])) / den
        b = ((Y[2] - Y[0]) * (xs - X[2]) + (X[0] - X[2]) * (ys - Y[2])) / den
        c = 1.0 - a - b
        m = (a >= -0.002) & (b >= -0.002) & (c >= -0.002)
        if not m.any():
            continue
        yy, xx = np.nonzero(m); yy += y0; xx += x0
        aa = a[m][:, None]; bb = b[m][:, None]; cc = c[m][:, None]
        for k in names:
            v = vals[k]
            if v.ndim == 1:
                out[k][yy, xx] = v[tri[0]] * aa[:, 0] + v[tri[1]] * bb[:, 0] + v[tri[2]] * cc[:, 0]
            else:
                out[k][yy, xx] = v[tri[0]] * aa + v[tri[1]] * bb + v[tri[2]] * cc
        hit[yy, xx] = True
    return hit, out


def calibrate_3d(base_gltf, size=384):
    """Fit per-region 3D Gaussians in head-local (|z| lateral, y up, x depth) from base UV mask."""
    P, UV, I = load_face_mesh(base_gltf)
    hit, out = raster_attrs(P, UV, I, {'p': P, 'uv': UV}, size)
    pos = out['p'][hit]
    uv = out['uv'][hit]
    F = np.stack([np.abs(pos[:, 2]), pos[:, 1], pos[:, 0]], axis=1)
    M = base_uv_masks(uv)
    cal = {}
    for k in REGIONS:
        w = M[k]
        s = w > 0.35
        if int(s.sum()) < 20:
            s = w > 0.15
        ww = w[s].astype(np.float64)
        fs = F[s].astype(np.float64)
        mu = (fs * ww[:, None]).sum(0) / ww.sum()
        cov = ((fs - mu) * ww[:, None]).T @ (fs - mu) / ww.sum() + np.eye(3) * 1e-8
        inv = np.linalg.inv(cov)
        # amplitude: match the base mask's weighted mean over the face texels
        w_all = w.astype(np.float64)
        g = np.exp(-0.5 * np.einsum('ni,ij,nj->n', F - mu, inv, F - mu))
        amp = (w_all * g).sum() / max((g * g).sum(), 1e-9)
        cal[k] = {'mu': mu.tolist(), 'inv': inv.tolist(), 'amp': float(amp),
                  'sd': np.sqrt(np.diag(cov)).tolist(), 'n': int(s.sum()),
                  'fit_cos': float((w_all * g).sum() / np.sqrt((w_all * w_all).sum() * (g * g).sum() + 1e-9))}
    return cal


def _field(cal, k, F):
    p = cal[k]
    mu = np.asarray(p['mu'], np.float64); inv = np.asarray(p['inv'], np.float64)
    g = np.exp(-0.5 * np.einsum('ni,ij,nj->n', F - mu, inv, F - mu))
    return np.clip(g * p['amp'], 0.0, 1.0).astype(np.float32)


def _load_albedo(variant, gltf_path, size):
    """Texture actually bound to face01_inst (read material props), else own/base face01_d png."""
    gltf_dir = os.path.dirname(gltf_path)
    mat_name = variant + '_face01_inst'
    for dp, dn, fn in os.walk(gltf_dir):
        for f in fn:
            if f.lower() == (mat_name + '.props.txt').lower():
                try:
                    txt = io.open(os.path.join(dp, f), encoding='utf-8', errors='ignore').read()
                    for line in txt.splitlines():
                        if line.strip().startswith('TextureName') and 'face01_d' in line:
                            tname = line.split('=', 1)[1].strip()
                            for d2, _, fn2 in os.walk(os.path.join(MESHR, variant)):
                                if tname + '.png' in fn2:
                                    p = os.path.join(d2, tname + '.png')
                                    im = Image.open(p).convert('RGB')
                                    if im.size != (size, size):
                                        im = im.resize((size, size), Image.LANCZOS)
                                    return np.asarray(im).astype(np.float32) / 255.0, p
                except Exception:
                    pass
    tex = find_tex(variant, 'face01_d')
    if not tex:
        return None, None
    im = Image.open(tex).convert('RGB')
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0, tex


def _mesh_coverage(P, UV, I, size=256):
    hit, _ = raster_attrs(P, UV, I, {'z': np.zeros(len(P), np.float32)}, size)
    return hit


def generate(variant, out_dir, seed_life):
    size = 1024
    base = base_girl_of(variant)
    cal = calibrate_3d(find_gltf(base))
    calc_gltf = find_gltf(variant)
    P, UV, I = load_face_mesh(calc_gltf)
    F = np.stack([np.abs(P[:, 2]), P[:, 1], P[:, 0]], axis=1).astype(np.float64)
    vfields = {k: _field(cal, k, F) for k in REGIONS}
    hit, rast = raster_attrs(P, UV, I, vfields, size)
    alb, tex_path = _load_albedo(variant, calc_gltf, size)
    cover = float(hit.mean())
    # --- own face albedo cues in variant UV space (relative to this variant's skin stats) ---
    lip_red = np.zeros((size, size), np.float32)
    hair_dark = np.zeros((size, size), np.float32)
    if alb is not None:
        r, g, b = alb[..., 0], alb[..., 1], alb[..., 2]
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        rd = r - 0.5 * (g + b)
        hsm = _mesh_coverage(P, UV, I, 256)
        luma_s = np.asarray(Image.fromarray(np.clip(luma * 255, 0, 255).astype(np.uint8)).resize((256, 256), Image.BILINEAR)).astype(np.float32) / 255.0
        rd_s = np.asarray(Image.fromarray(np.clip((rd + 0.5) * 255, 0, 255).astype(np.uint8)).resize((256, 256), Image.BILINEAR)).astype(np.float32) / 255.0 - 0.5
        med_luma = float(np.median(luma_s[hsm])) if hsm.any() else 0.6
        med_rd = float(np.median(rd_s[hsm])) if hsm.any() else 0.2
        lip_red = np.clip((rd - (med_rd + 0.015)) / 0.06, 0.0, 1.0)
        hair_dark = np.clip((0.72 * med_luma - luma) / (0.35 * med_luma), 0.0, 1.0)
        lip_red = np.asarray(Image.fromarray((lip_red * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255.0
        hair_dark = np.asarray(Image.fromarray((hair_dark * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255.0
    cheeks = rast['cheeks']; tzone = rast['tzone']; nose = rast['nose']
    lids = rast['lids']; lips = rast['lips']; hairline = rast['hairline']
    # albedo modulation: lip redness reinforces lips mask, dark low-luma along hairline is darker
    lips = np.clip(lips * (0.80 + 0.40 * lip_red), 0.0, 1.0)
    hairline = np.clip(hairline * (0.75 + 0.50 * hair_dark), 0.0, 1.0)
    # --- same formulas / intensities as base life face_detail ---
    mott = (LIFE.fbm(size, 7, 3, seed_life + 1) - 0.5) * 0.030
    blot = np.clip((LIFE.fbm(size, 4, 2, seed_life + 2) - 0.55) * 2.0, 0, 1) * 0.020
    freckle_n = LIFE.fbm(size, 96, 2, seed_life + 3)
    freckles = LIFE.blur(np.clip((freckle_n - 0.60) / 0.10, 0, 1), 1.1) * np.clip(0.55 * cheeks + 0.35 * nose + 0.15, 0, 1)
    dr = 0.055 * cheeks + 0.040 * lids + 0.070 * freckles + 0.025 * lips + mott + blot - 0.060 * hairline
    dg = -0.022 * cheeks - 0.016 * lids - 0.026 * freckles - 0.010 * lips + 0.6 * mott + 0.6 * blot - 0.060 * hairline
    db = -0.018 * cheeks - 0.012 * lids - 0.020 * freckles - 0.008 * lips + 0.5 * mott + 0.5 * blot - 0.055 * hairline
    diff = np.stack([dr, dg, db], axis=-1).astype(np.float32)
    diff -= diff.reshape(-1, 3).mean(axis=0, keepdims=True)
    diff = np.clip(diff, -0.11, 0.11)
    detail = 0.5 + diff
    oil = np.clip(0.60 * tzone + 0.55 * nose + 0.30 * lids + 0.45 * lips, 0, 1)

    os.makedirs(out_dir, exist_ok=True)
    old_out = LIFE.OUT
    LIFE.OUT = out_dir
    try:
        LIFE.save_png(detail, 'T_Char_%s_FaceDetail_d.png' % variant, gamma_encode=True)
        LIFE.save_png(oil, 'T_Char_%s_OilMask_r.png' % variant, gamma_encode=True)
    finally:
        LIFE.OUT = old_out
    return {
        'base': base,
        'albedo_source': tex_path,
        'uv_cover': round(cover, 4),
        'face_vertices': int(len(P)),
        'detail_mean_linear': [round(float(x), 6) for x in detail.reshape(-1, 3).mean(axis=0)],
        'detail_min_linear': [round(float(x), 4) for x in detail.min(axis=(0, 1))],
        'detail_max_linear': [round(float(x), 4) for x in detail.max(axis=(0, 1))],
        'freckle_frac': round(float((freckles > 0.2).mean()), 4),
        'oil_mean': round(float(oil.mean()), 4),
        'oil_max': round(float(oil.max()), 4),
        'oil_mean_on_mesh': round(float(oil[hit].mean()), 4),
        'albedo_lip_red_mean': round(float(lip_red[hit].mean()), 4),
        'albedo_hair_dark_mean': round(float(hair_dark[hit].mean()), 4),
        'region_mean_on_mesh': {k: round(float(rast[k][hit].mean()), 4) for k in REGIONS},
        'calibration': {k: {'mu': [round(x, 4) for x in cal[k]['mu']], 'sd': [round(x, 4) for x in cal[k]['sd']],
                            'amp': round(cal[k]['amp'], 3), 'fit_cos': round(cal[k]['fit_cos'], 3)} for k in REGIONS},
    }


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        v = sys.argv[1]
        out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'Evidence', 'm6', 'character_skins', 'derived_work', v)
        import zlib
        seed = 1000 + (zlib.crc32(v.encode('utf-8')) % 8000) + 2000
        print(json.dumps(generate(v, out, seed), ensure_ascii=False, indent=1))
