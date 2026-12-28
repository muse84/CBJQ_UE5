# -*- coding: utf-8 -*-
"""R1-B2: per-UV-island img2img (ComfyUI RealVisXL + ControlNet Tile 0.85) for girl007a_04 body00 skin.
Modes: dn055 (Tile 0.85, denoise 0.55), dn065 (Tile 0.85, denoise 0.65), noTile (no ControlNet, denoise 0.55).
Reassembles full 1024x1024 textures with feathered island masks; skin islands outside = original pixels.
Outputs: Evidence/m6/realism_pilot/body_v2/tex_src/girl007a_04_body00_d_{dn055,dn065,noTile}.png + workflows/
Run: python Pipeline/body_v2_img2img.py --host http://127.0.0.1:8188
"""
import argparse
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
OUT = os.path.join(EV, 'body_v2')
TEX = os.path.join(OUT, 'tex_src')
CROPS = os.path.join(TEX, 'crops')
WORKFLOWS = os.path.join(TEX, 'workflows')
COMFY_INPUT = os.environ.get('COMFY_INPUT', r'D:\ComfyUI9070\TRF\ComfyUI_windows_portable\ComfyUI\input')
RUN_SIZE = 768
POS = ('photorealistic natural body skin texture, fine pores, subtle micro skin lines, soft natural creases, '
       'natural warm skin tone with very light sun tan, soft subsurface scattering, realistic shading, '
       'no clothing, no jewelry, no accessories, preserve anatomy and skin color, neutral studio lighting, high detail')
NEG = ('cartoon, anime, illustration, painting, 3d render, plastic skin, airbrushed, overly smooth, doll, waxy, '
       'greasy, oily shine, heavy tan, scars, tattoos, clothing, jewelry, accessories, deformed, text, watermark, overexposed')


def api_post(host, path, payload):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(host.rstrip('/') + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def api_get(host, path):
    with urllib.request.urlopen(host.rstrip('/') + path, timeout=60) as r:
        return r.read()


def build_wf(args, image_name, mask_name, mode, prefix):
    denoise = 0.65 if mode == 'dn065' else 0.55
    wf = {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': args.checkpoint}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': POS, 'clip': ['1', 1]}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['1', 1]}},
        '4': {'class_type': 'LoadImage', 'inputs': {'image': image_name}},
        '5': {'class_type': 'LoadImage', 'inputs': {'image': mask_name}},
        '6': {'class_type': 'ImageToMask', 'inputs': {'image': ['5', 0], 'channel': 'red'}},
        '9': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['4', 0], 'vae': ['1', 2]}},
    }
    if mode == 'noTile':
        pos_ref, neg_ref = ['2', 0], ['3', 0]
    else:
        wf['7'] = {'class_type': 'ControlNetLoader', 'inputs': {'control_net_name': args.controlnet}}
        wf['8'] = {'class_type': 'ControlNetApplyAdvanced', 'inputs': {
            'positive': ['2', 0], 'negative': ['3', 0], 'control_net': ['7', 0], 'image': ['4', 0],
            'strength': float(args.tile_strength), 'start_percent': 0.0, 'end_percent': 1.0}}
        pos_ref, neg_ref = ['8', 0], ['8', 1]
    wf['10'] = {'class_type': 'KSampler', 'inputs': {
        'model': ['1', 0], 'positive': pos_ref, 'negative': neg_ref, 'latent_image': ['9', 0],
        'seed': int(args.seed), 'steps': int(args.steps), 'cfg': float(args.cfg),
        'sampler_name': args.sampler, 'scheduler': args.scheduler, 'denoise': denoise}}
    wf['11'] = {'class_type': 'VAEDecode', 'inputs': {'samples': ['10', 0], 'vae': ['1', 2]}}
    wf['12'] = {'class_type': 'ImageCompositeMasked', 'inputs': {
        'destination': ['4', 0], 'source': ['11', 0], 'x': 0, 'y': 0, 'resize_source': False, 'mask': ['6', 0]}}
    wf['13'] = {'class_type': 'SaveImage', 'inputs': {'images': ['12', 0], 'filename_prefix': prefix}}
    return wf


def run_workflow(host, wf, timeout):
    client_id = str(uuid.uuid4())
    resp = api_post(host, '/prompt', {'prompt': wf, 'client_id': client_id})
    pid = resp.get('prompt_id')
    if not pid:
        raise RuntimeError('no prompt_id %r' % (resp,))
    t0 = time.time()
    hist = None
    while time.time() - t0 < timeout:
        try:
            h = json.loads(api_get(host, '/history/' + pid).decode('utf-8'))
        except Exception:
            h = {}
        if pid in h:
            hist = h[pid]
            break
        time.sleep(1.5)
    if hist is None:
        raise RuntimeError('timeout ' + pid)
    outs = []
    for node_out in (hist.get('outputs') or {}).values():
        outs += node_out.get('images') or []
    if not outs:
        raise RuntimeError('no output %r' % (hist.get('status'),))
    im = outs[-1]
    q = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im.get('subfolder', ''), 'type': im.get('type', 'output')})
    return api_get(host, '/view?' + q), pid, round(time.time() - t0, 1)


def feather(mask_u8, radius):
    im = Image.fromarray(mask_u8.astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im).astype(np.float32) / 255.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='http://127.0.0.1:8188')
    ap.add_argument('--checkpoint', default='RealVisXL_V5.0_fp16.safetensors')
    ap.add_argument('--controlnet', default='TTPLANET_Controlnet_Tile_realistic_v1_fp16.safetensors')
    ap.add_argument('--tile-strength', default='0.85')
    ap.add_argument('--steps', default='28')
    ap.add_argument('--cfg', default='4.5')
    ap.add_argument('--sampler', default='dpmpp_2m')
    ap.add_argument('--scheduler', default='karras')
    ap.add_argument('--seed', default='20261228')
    ap.add_argument('--modes', default='dn055,dn065,noTile')
    ap.add_argument('--limit-groups', default='0')
    ap.add_argument('--timeout', type=int, default=300)
    args = ap.parse_args()
    os.makedirs(WORKFLOWS, exist_ok=True)
    os.makedirs(COMFY_INPUT, exist_ok=True)
    man = json.load(io.open(os.path.join(OUT, 'islands.json'), encoding='utf-8'))
    full = Image.open(os.path.join(TEX, 'girl007a_04_body00_d.png')).convert('RGB')
    W, H = full.size
    orig = np.asarray(full).astype(np.float32) / 255.0
    # group islands by identical crop_rect_global (mirrored UV islands share the same UV region)
    groups = {}
    for isl in man['islands']:
        key = (tuple(isl['crop_rect_global']), isl['crop_size'])
        groups.setdefault(key, []).append(isl)
    glist = list(groups.items())
    if int(args.limit_groups) > 0:
        glist = glist[:int(args.limit_groups)]
    modes = [m.strip() for m in args.modes.split(',') if m.strip()]
    results = {m: orig.copy() for m in modes}
    run_log = []
    for gi, ((rect, side), isls) in enumerate(glist):
        gid = 'g%02d_%s' % (gi, isls[0]['region'])
        # union mask in crop space
        union = np.zeros((side, side), dtype=np.uint8)
        for isl in isls:
            mm = Image.open(os.path.join(CROPS, isl['id'] + '_mask.png')).convert('L')
            union = np.maximum(union, np.asarray(mm))
        crop = Image.open(os.path.join(CROPS, isls[0]['id'] + '_crop.png')).convert('RGB')
        crop_in = crop.resize((RUN_SIZE, RUN_SIZE), Image.LANCZOS)
        mask_in = Image.fromarray(union, 'L').resize((RUN_SIZE, RUN_SIZE), Image.LANCZOS)
        in_name = 'b2_%s_in.png' % gid
        mk_name = 'b2_%s_mask.png' % gid
        crop_in.save(os.path.join(COMFY_INPUT, in_name))
        mask_in.save(os.path.join(COMFY_INPUT, mk_name))
        # feather mask at full crop size (8-16 px rule at texture res)
        feath = feather(union, 10.0)
        for mode in modes:
            stamp = time.strftime('%H%M%S')
            prefix = 'bodyv2/%s_%s_%s' % (gid, mode, stamp)
            wf = build_wf(args, in_name, mk_name, mode, prefix)
            try:
                data, pid, sec = run_workflow(args.host, wf, args.timeout)
            except Exception as exc:
                print('ERR', gid, mode, repr(exc), flush=True)
                run_log.append({'group': gid, 'mode': mode, 'error': repr(exc)})
                continue
            out_im = Image.open(io.BytesIO(data)).convert('RGB')
            # resize back to crop side
            out_crop = np.asarray(out_im.resize((side, side), Image.LANCZOS)).astype(np.float32) / 255.0
            x0, y0, x1, y1 = rect
            # paste into full using feathered mask, clipping to texture bounds
            fx0, fy0 = max(0, x0), max(0, y0)
            fx1, fy1 = min(W, x1), min(H, y1)
            sx0, sy0 = fx0 - x0, fy0 - y0
            m = feath[sy0:sy0 + (fy1 - fy0), sx0:sx0 + (fx1 - fx0), None]
            c = out_crop[sy0:sy0 + (fy1 - fy0), sx0:sx0 + (fx1 - fx0)]
            dst = results[mode]
            dst[fy0:fy1, fx0:fx1] = dst[fy0:fy1, fx0:fx1] * (1.0 - m) + c * m
            wf_path = os.path.join(WORKFLOWS, '%s_%s.json' % (gid, mode))
            with io.open(wf_path, 'w', encoding='utf-8') as f:
                json.dump({'workflow': wf, 'prompt_id': pid, 'denoise': 0.65 if mode == 'dn065' else 0.55,
                           'tile_strength': (0.0 if mode == 'noTile' else float(args.tile_strength)),
                           'seed': args.seed, 'steps': args.steps, 'cfg': args.cfg}, f, ensure_ascii=False, indent=1)
            run_log.append({'group': gid, 'islands': [i['id'] for i in isls], 'mode': mode, 'sec': sec, 'prompt_id': pid, 'workflow': wf_path,
                            'crop_rect': list(rect), 'crop_size': side})
            print(gid, mode, 'ok', sec, 's', flush=True)
    for mode in modes:
        out_path = os.path.join(TEX, 'girl007a_04_body00_d_%s.png' % mode)
        Image.fromarray(np.clip(results[mode] * 255.0 + 0.5, 0, 255).astype(np.uint8), 'RGB').save(out_path)
    with io.open(os.path.join(OUT, 'img2img_runs.json'), 'w', encoding='utf-8') as f:
        json.dump({'groups': len(glist), 'modes': modes, 'tileStrength': float(args.tile_strength), 'steps': args.steps,
                   'cfg': args.cfg, 'sampler': args.sampler, 'scheduler': args.scheduler, 'seed': args.seed, 'runs': run_log}, f, ensure_ascii=False, indent=1)
    print('DONE groups', len(glist), 'modes', modes)


if __name__ == '__main__':
    main()
