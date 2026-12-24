import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
base = Path(r'G:\CBJQ_UE5\Evidence\m4_opensr')
names = ['lineup_static', 'closeup_girl001', 'pan_right', 'switch_slot0', 'switch_slot1', 'switch_slot2']
out = {}
for n in names:
    p1 = base / 'tsr' / 'shots' / ('m4_tsr_%s.png' % n)
    p2 = base / 'opensr' / 'shots' / ('m4_opensr_%s.png' % n)
    im1 = Image.open(p1).convert('RGB'); im2 = Image.open(p2).convert('RGB')
    a = np.asarray(im1, dtype=np.int16); b = np.asarray(im2, dtype=np.int16)
    d = np.abs(a - b); mse = float((d.astype(np.float64) ** 2).mean())
    out[n] = {
        'tsrSize': list(im1.size), 'opensrSize': list(im2.size),
        'tsrBytes': p1.stat().st_size, 'opensrBytes': p2.stat().st_size,
        'mae': round(float(d.mean()), 3),
        'psnr': 99.0 if mse == 0 else round(float(10.0 * np.log10((255.0 ** 2) / mse)), 3),
        'gt8': round(float((d > 8).mean()), 4), 'gt32': round(float((d > 32).mean()), 4),
        'identical': bool((a == b).all()),
    }
(base / 'analysis_2560_screens.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
print(json.dumps(out, indent=2))
