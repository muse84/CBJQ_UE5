# -*- coding: utf-8 -*-
"""R1-B3 Plan 2: whole-texture single-pass img2img for girl007a_04 body00 (no island split -> no island seams).
Inputs: body_v2/tex_src/girl007a_04_body00_d.png (1024²) + body00_skinmask.png (skin=white)
Modes: tile085_dn055 (Tile 0.85, denoise 0.55), tile085_dn065 (Tile 0.85, denoise 0.65), noTile_dn055 (no CN, 0.55)
ImageCompositeMasked pastes generated result only inside mask; outside = original pixels.
Outputs: Evidence/m6/realism_pilot/body_v3/tex_src/girl007a_04_body00_d_<mode>.png + workflow_<mode>.json
Run: python Pipeline/body_v3_img2img.py --host http://127.0.0.1:8188
"""
import argparse
import io
import json
import os
import time
import urllib.parse
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
B2 = os.path.join(EV, 'body_v2')
B3 = os.path.join(EV, 'body_v3')
TEX = os.path.join(B3, 'tex_src')
COMFY_INPUT = os.environ.get('COMFY_INPUT', r'D:\ComfyUI9070\TRF\ComfyUI_windows_portable\ComfyUI\input')
POS = ('photorealistic natural body skin texture, fine pores, subtle micro skin lines, soft natural creases, '
       'natural warm skin tone with very light sun tan, soft subsurface scattering, realistic shading, '
       'no clothing, no jewelry, no accessories, preserve anatomy and skin color, neutral studio lighting, high detail')
NEG = ('cartoon, anime, illustration, painting, 3d render, plastic skin, airbrushed, overly smooth, doll, waxy, '
       'greasy, oily shine, heavy tan, scars, tattoos, clothing, jewelry, accessories, deformed, text, watermark, overexposed')
MODES = {'tile085_dn055': (0.85, 0.55), 'tile085_dn065': (0.85, 0.65), 'noTile_dn055': (0.0, 0.55)}


def api_post(host, path, payload):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(host.rstrip('/') + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def api_get(host, path):
    with urllib.request.urlopen(host.rstrip('/') + path, timeout=60) as r:
        return r.read()


def build_wf(args, img_name, mask_name, mode, prefix):
    tile, denoise = MODES[mode]
    wf = {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': args.checkpoint}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': POS, 'clip': ['1', 1]}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': NEG, 'clip': ['1', 1]}},
        '4': {'class_type': 'LoadImage', 'inputs': {'image': img_name}},
        '5': {'class_type': 'LoadImage', 'inputs': {'image': mask_name}},
        '6': {'class_type': 'ImageToMask', 'inputs': {'image': ['5', 0], 'channel': 'red'}},
        '9': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['4', 0], 'vae': ['1', 2]}},
    }
    if tile <= 0.0:
        pos_ref, neg_ref = ['2', 0], ['3', 0]
    else:
        wf['7'] = {'class_type': 'ControlNetLoader', 'inputs': {'control_net_name': args.controlnet}}
        wf['8'] = {'class_type': 'ControlNetApplyAdvanced', 'inputs': {
            'positive': ['2', 0], 'negative': ['3', 0], 'control_net': ['7', 0], 'image': ['4', 0],
            'strength': float(tile), 'start_percent': 0.0, 'end_percent': 1.0}}
        pos_ref, neg_ref = ['8', 0], ['8', 1]
    wf['10'] = {'class_type': 'KSampler', 'inputs': {
        'model': ['1', 0], 'positive': pos_ref, 'negative': neg_ref, 'latent_image': ['9', 0],
        'seed': int(args.seed), 'steps': int(args.steps), 'cfg': float(args.cfg),
        'sampler_name': args.sampler, 'scheduler': args.scheduler, 'denoise': float(denoise)}}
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='http://127.0.0.1:8188')
    ap.add_argument('--checkpoint', default='RealVisXL_V5.0_fp16.safetensors')
    ap.add_argument('--controlnet', default='TTPLANET_Controlnet_Tile_realistic_v1_fp16.safetensors')
    ap.add_argument('--steps', default='28')
    ap.add_argument('--cfg', default='4.5')
    ap.add_argument('--sampler', default='dpmpp_2m')
    ap.add_argument('--scheduler', default='karras')
    ap.add_argument('--seed', default='20261228')
    ap.add_argument('--modes', default='tile085_dn055,tile085_dn065,noTile_dn055')
    ap.add_argument('--timeout', type=int, default=420)
    args = ap.parse_args()
    os.makedirs(TEX, exist_ok=True)
    os.makedirs(COMFY_INPUT, exist_ok=True)
    src_img = os.path.join(B2, 'tex_src', 'girl007a_04_body00_d.png')
    src_mask = os.path.join(B2, 'tex_src', 'body00_skinmask.png')
    img_name = 'b3_body00_in.png'
    mask_name = 'b3_body00_mask.png'
    if not os.path.isfile(os.path.join(COMFY_INPUT, img_name)):
        open(os.path.join(COMFY_INPUT, img_name), 'wb').write(open(src_img, 'rb').read())
    if not os.path.isfile(os.path.join(COMFY_INPUT, mask_name)):
        open(os.path.join(COMFY_INPUT, mask_name), 'wb').write(open(src_mask, 'rb').read())
    runs = []
    for mode in [m.strip() for m in args.modes.split(',') if m.strip()]:
        tile, denoise = MODES[mode]
        stamp = time.strftime('%Y%m%d_%H%M%S')
        wf = build_wf(args, img_name, mask_name, mode, 'bodyv3/%s_%s' % (mode, stamp))
        data, pid, sec = run_workflow(args.host, wf, args.timeout)
        out_path = os.path.join(TEX, 'girl007a_04_body00_d_%s.png' % mode)
        open(out_path, 'wb').write(data)
        wf_path = os.path.join(TEX, 'workflow_%s.json' % mode)
        with io.open(wf_path, 'w', encoding='utf-8') as f:
            json.dump({'workflow': wf, 'prompt_id': pid, 'mode': mode, 'tile_strength': tile, 'denoise': denoise,
                       'steps': args.steps, 'cfg': args.cfg, 'sampler': args.sampler, 'scheduler': args.scheduler,
                       'seed': args.seed, 'input': src_img, 'mask': src_mask}, f, ensure_ascii=False, indent=1)
        runs.append({'mode': mode, 'tile_strength': tile, 'denoise': denoise, 'output': out_path, 'workflow': wf_path, 'sec': sec, 'prompt_id': pid})
        print(mode, 'ok', sec, 's', out_path, flush=True)
    with io.open(os.path.join(B3, 'img2img_runs.json'), 'w', encoding='utf-8') as f:
        json.dump({'checkpoint': args.checkpoint, 'controlnet': args.controlnet, 'steps': args.steps, 'cfg': args.cfg,
                   'sampler': args.sampler, 'scheduler': args.scheduler, 'seed': args.seed, 'runs': runs}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
