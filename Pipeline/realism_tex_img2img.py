# -*- coding: utf-8 -*-
"""R1 texture realism pilot: SDXL + ControlNet Tile img2img via a running ComfyUI HTTP API.
Read-only inputs -> copies input/mask to ComfyUI/input, queues prompt, fetches /history, downloads result.
Outputs to Evidence/m6/realism_pilot/tex_src/<name>_dn<ddd>.png (mask-composited inside workflow).
Run: python Pipeline/realism_tex_img2img.py --input ... --mask ... --name girl001_face01_d --denoise 0.30,0.45 --host http://127.0.0.1:8188
"""
import argparse
import io
import json
import os
import shutil
import time
import urllib.parse
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'Evidence', 'm6', 'realism_pilot')
TEX = os.path.join(EV, 'tex_src')
COMFY_INPUT = os.environ.get('COMFY_INPUT', r'D:\ComfyUI9070\TRF\ComfyUI_windows_portable\ComfyUI\input')
DEFAULT_POS = ('photorealistic natural human skin texture, fine detailed pores, subtle micro skin lines, '
               'natural warm skin tone, soft subsurface scattering, realistic shading, preserve the exact face/body shape, '
               'keep identity and makeup unchanged, neutral studio lighting, high detail')
DEFAULT_NEG = ('cartoon, anime, illustration, painting, 3d render, plastic skin, airbrushed, overly smooth, doll, waxy, '
               'greasy, oily shine, color shift, extra features, deformed, text, watermark, overexposed, harsh shadows')


def api_post(host, path, payload):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(host.rstrip('/') + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def api_get(host, path):
    with urllib.request.urlopen(host.rstrip('/') + path, timeout=60) as r:
        return r.read()


def build_workflow(args, image_name, mask_name, denoise, prefix, seed):
    wf = {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': args.checkpoint}},
        '2': {'class_type': 'CLIPTextEncode', 'inputs': {'text': args.prompt, 'clip': ['1', 1]}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'text': args.negative, 'clip': ['1', 1]}},
        '4': {'class_type': 'LoadImage', 'inputs': {'image': image_name}},
        '5': {'class_type': 'LoadImage', 'inputs': {'image': mask_name}},
        '6': {'class_type': 'ImageToMask', 'inputs': {'image': ['5', 0], 'channel': 'red'}},
        '7': {'class_type': 'ControlNetLoader', 'inputs': {'control_net_name': args.controlnet}},
        '8': {'class_type': 'ControlNetApplyAdvanced', 'inputs': {
            'positive': ['2', 0], 'negative': ['3', 0], 'control_net': ['7', 0], 'image': ['4', 0],
            'strength': float(args.strength), 'start_percent': 0.0, 'end_percent': 1.0}},
        '9': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['4', 0], 'vae': ['1', 2]}},
        '10': {'class_type': 'KSampler', 'inputs': {
            'model': ['1', 0], 'positive': ['8', 0], 'negative': ['8', 1], 'latent_image': ['9', 0],
            'seed': int(seed), 'steps': int(args.steps), 'cfg': float(args.cfg),
            'sampler_name': args.sampler, 'scheduler': args.scheduler, 'denoise': float(denoise)}},
        '11': {'class_type': 'VAEDecode', 'inputs': {'samples': ['10', 0], 'vae': ['1', 2]}},
        '12': {'class_type': 'ImageCompositeMasked', 'inputs': {
            'destination': ['4', 0], 'source': ['11', 0], 'x': 0, 'y': 0, 'resize_source': False, 'mask': ['6', 0]}},
        '13': {'class_type': 'SaveImage', 'inputs': {'images': ['12', 0], 'filename_prefix': prefix}},
    }
    return wf


def run_one(args, image_path, mask_path, image_name, mask_name, denoise):
    stamp = time.strftime('%Y%m%d_%H%M%S')
    tag = ('dn%03d' % int(round(float(denoise) * 100)))
    prefix = 'realism/%s_%s_%s' % (args.name, tag, stamp)
    wf = build_workflow(args, image_name, mask_name, denoise, prefix, args.seed)
    client_id = str(uuid.uuid4())
    resp = api_post(args.host, '/prompt', {'prompt': wf, 'client_id': client_id})
    pid = resp.get('prompt_id')
    if not pid:
        raise RuntimeError('no prompt_id: %r' % (resp,))
    t0 = time.time()
    hist = None
    while time.time() - t0 < args.timeout:
        try:
            h = json.loads(api_get(args.host, '/history/' + pid).decode('utf-8'))
        except Exception:
            h = {}
        if pid in h:
            hist = h[pid]
            break
        time.sleep(2.0)
    if hist is None:
        raise RuntimeError('timeout waiting for %s' % pid)
    outs = []
    for node_out in (hist.get('outputs') or {}).values():
        for im in (node_out.get('images') or []):
            outs.append(im)
    if not outs:
        raise RuntimeError('no output images: %r' % (hist.get('status'),))
    im = outs[-1]
    q = urllib.parse.urlencode({'filename': im['filename'], 'subfolder': im.get('subfolder', ''), 'type': im.get('type', 'output')})
    data = api_get(args.host, '/view?' + q)
    os.makedirs(args.outdir, exist_ok=True)
    dst = os.path.join(args.outdir, '%s_%s.png' % (args.name, tag))
    with open(dst, 'wb') as f:
        f.write(data)
    wf_path = os.path.join(args.outdir, '%s_%s_workflow.json' % (args.name, tag))
    with io.open(wf_path, 'w', encoding='utf-8') as f:
        json.dump({'workflow': wf, 'prompt_id': pid, 'denoise': denoise, 'seed': args.seed, 'input': image_path, 'mask': mask_path}, f, ensure_ascii=False, indent=1)
    return {'name': args.name, 'denoise': float(denoise), 'tag': tag, 'output': dst, 'prompt_id': pid,
            'wall_sec': round(time.time() - t0, 1), 'workflow_path': wf_path, 'comfy_output': im}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='http://127.0.0.1:8188')
    ap.add_argument('--input', required=True)
    ap.add_argument('--mask', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('--denoise', default='0.30,0.45')
    ap.add_argument('--outdir', default=TEX)
    ap.add_argument('--checkpoint', default='RealVisXL_V5.0_fp16.safetensors')
    ap.add_argument('--controlnet', default='TTPLANET_Controlnet_Tile_realistic_v1_fp16.safetensors')
    ap.add_argument('--strength', default='1.0')
    ap.add_argument('--steps', default='28')
    ap.add_argument('--cfg', default='4.5')
    ap.add_argument('--sampler', default='dpmpp_2m')
    ap.add_argument('--scheduler', default='karras')
    ap.add_argument('--seed', default='20261228')
    ap.add_argument('--prompt', default=DEFAULT_POS)
    ap.add_argument('--negative', default=DEFAULT_NEG)
    ap.add_argument('--timeout', type=int, default=420)
    args = ap.parse_args()
    os.makedirs(COMFY_INPUT, exist_ok=True)
    image_name = os.path.basename(args.input)
    mask_name = os.path.basename(args.mask)
    if os.path.abspath(args.input) != os.path.abspath(os.path.join(COMFY_INPUT, image_name)):
        shutil.copy2(args.input, os.path.join(COMFY_INPUT, image_name))
    if os.path.abspath(args.mask) != os.path.abspath(os.path.join(COMFY_INPUT, mask_name)):
        shutil.copy2(args.mask, os.path.join(COMFY_INPUT, mask_name))
    results = []
    for dn in [x.strip() for x in args.denoise.split(',') if x.strip()]:
        rec = run_one(args, args.input, args.mask, image_name, mask_name, float(dn))
        results.append(rec)
        print(rec['name'], rec['tag'], 'ok', rec['wall_sec'], 's', rec['output'])
    rep = os.path.join(args.outdir, '_img2img_%s.json' % args.name)
    old = []
    if os.path.isfile(rep):
        try:
            old = json.load(io.open(rep, encoding='utf-8'))
            if isinstance(old, dict):
                old = old.get('runs', [])
        except Exception:
            old = []
    with io.open(rep, 'w', encoding='utf-8') as f:
        json.dump({'runs': old + results}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
