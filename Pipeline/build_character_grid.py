# -*- coding: utf-8 -*-
"""Build character_grid sheets + stats.json (local Python).

Reads screenshots produced by run_character_life_shots.ps1 / HUD run into
Evidence/m6/character_grid; writes 5x2 expression grids, 3x3 body sheet, showcase sheet, stats.json.
"""
import json
import os
import re

from PIL import Image

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
EV = os.path.join(ROOT, 'Evidence', 'm6', 'character_grid')
GIRLS = ['girl001', 'girl002', 'girl007']
EXPR_ROW0 = ['stand01', 'smile01', 'happy01', 'angry01', 'complain01']
EXPR_ROW1 = ['doubt01', 'serious01', 'talk01', 'rest_idle01', 'amaze']
BODY_COLS = [('idle', 'base_idle01'), ('shoot', 'shoot_stand'), ('victory', 'show_victory_stand')]
SHOWCASE = []
for sn in ('realistic', 'original'):
    SHOWCASE += [sn + '_team_idle', sn + '_team_victory', sn + '_wide', sn + '_gacha_show01_slot1', sn + '_gacha_show01_slot2']


def info(base, expect_style=None, expect_anim=None, expect_state_prefix=None):
    png = os.path.join(EV, base + '.png')
    js = os.path.join(EV, base + '.json')
    lg = os.path.join(EV, base + '.log')
    row = {'name': base, 'png': png, 'ok': False, 'exists': os.path.exists(png)}
    if os.path.exists(js):
        try:
            d = json.load(open(js, encoding='utf-8-sig'))
            row.update({'ok': bool(d.get('ok')), 'exit': d.get('exit'), 'res': d.get('res'), 'style': d.get('style'),
                        'wallSeconds': d.get('wallSeconds'), 'closeup': d.get('closeup'),
                        'faceExpr': d.get('faceExpr'), 'bodyAnim': d.get('bodyAnim'), 'wide': d.get('wide')})
        except Exception as e:
            row['jsonError'] = str(e)
    if os.path.exists(png) and not row.get('res'):
        try:
            im = Image.open(png); row['res'] = '%dx%d' % im.size
        except Exception:
            pass
    t = ''
    if os.path.exists(lg):
        t = open(lg, encoding='utf-8', errors='ignore').read()
    row['missing'] = len(re.findall(r'CBJQ_FACE_EXPR_ANIM_MISSING|CBJQ_BODY_ANIM_ANIM_MISSING|ANIM_MISSING|_INVALID', t))
    row['compileFail'] = len(re.findall(r'Failed to compile', t))
    row['faceLines'] = len(re.findall(r'CBJQ_FACE_EXPR', t))
    row['bodyLines'] = len(re.findall(r'CBJQ_BODY_ANIM', t))
    row['updater'] = (re.findall(r'CBJQ_UPSCALER backend=(\w+)', t) or [None])[0]
    if expect_style is not None and 'style' in row:
        if row['style'] != expect_style:
            row['ok'] = False
            row['styleMismatch'] = [row['style'], expect_style]
    return row, t


def make_grid(files, cols, rows, cell_w, cell_h, out, labels=None):
    sheet = Image.new('RGB', (cell_w * cols, cell_h * rows), (18, 18, 18))
    for r in range(rows):
        for c in range(cols):
            p = files[r * cols + c]
            if not os.path.exists(p):
                continue
            im = Image.open(p).convert('RGB').resize((cell_w, cell_h), Image.LANCZOS)
            sheet.paste(im, (c * cell_w, r * cell_h))
    sheet.save(out, quality=90)
    return sheet.size


def main():
    recs = []
    errors = []

    # Original expression 5x2 grids
    for g in GIRLS:
        names = ['original_expr/%s_%s' % (g, e) for e in EXPR_ROW0 + EXPR_ROW1]
        for n, e in zip(names, EXPR_ROW0 + EXPR_ROW1):
            r, _ = info(n, expect_style=1)
            r['group'] = 'original_expr'; r['expectedExpr'] = e; recs.append(r)
        out = os.path.join(EV, 'original_expr', '%s_expressions_5x2_original.jpg' % g)
        size = make_grid([os.path.join(EV, n + '.png') for n in names], 5, 2, 640, 360, out)
        recs.append({'name': os.path.relpath(out, EV), 'group': 'grid', 'ok': os.path.exists(out), 'res': '%dx%d' % size})

    # Original body 3x3
    for g in GIRLS:
        for col, anim in BODY_COLS:
            n = 'original_body/%s_%s' % (g, col)
            r, _ = info(n, expect_style=1)
            r['group'] = 'original_body'; r['expectedBodyAnim'] = anim; recs.append(r)
    body_files = [os.path.join(EV, 'original_body', '%s_%s.png' % (g, col)) for g in GIRLS for col, _ in BODY_COLS]
    out = os.path.join(EV, 'original_body', 'body_states_girls_3x3_original.jpg')
    size = make_grid(body_files, 3, 3, 640, 360, out)
    recs.append({'name': os.path.relpath(out, EV), 'group': 'grid', 'ok': os.path.exists(out), 'res': '%dx%d' % size})

    # Showcase
    for n in SHOWCASE:
        style = 0 if n.startswith('realistic') else 1
        r, _ = info('showcase/' + n, expect_style=style)
        r['group'] = 'showcase'; recs.append(r)
    out = os.path.join(EV, 'showcase', '_showcase_all.jpg')
    size = make_grid([os.path.join(EV, 'showcase', n + '.png') for n in SHOWCASE], 5, 2, 640, 360, out)
    recs.append({'name': os.path.relpath(out, EV), 'group': 'grid', 'ok': os.path.exists(out), 'res': '%dx%d' % size})

    # HUD
    hud_png = os.path.join(EV, 'hud', 'hud_realistic_opensr.png')
    hud_log = os.path.join(EV, 'hud', 'hud_realistic_opensr.log')
    hud_rep = os.path.join(EV, 'hud', 'hud_realistic_opensr.report.json')
    hrow = {'name': 'hud/hud_realistic_opensr', 'group': 'hud', 'ok': False, 'exists': os.path.exists(hud_png)}
    t = open(hud_log, encoding='utf-8', errors='ignore').read() if os.path.exists(hud_log) else ''
    if os.path.exists(hud_png):
        im = Image.open(hud_png); hrow['res'] = '%dx%d' % im.size
    if os.path.exists(hud_rep):
        try:
            rep = json.load(open(hud_rep, encoding='utf-8-sig'))
            hrow['reportOk'] = bool(rep.get('ok'))
            hrow['logicalSeconds'] = rep.get('logicalSeconds')
            hrow['kills'] = rep.get('kills')
            hrow['hudPaintCount'] = rep.get('hudPaintCount')
            hrow['materialFallbackCount'] = rep.get('materialFallbackCount')
            hrow['timeScale'] = rep.get('timeScale')
            hrow['lightingPreset'] = rep.get('lightingPreset')
        except Exception as e:
            errors.append('hud report: %s' % e)
    hrow['hudShotLog'] = len(re.findall(r'CBJQ_M6_HUD_SHOT', t))
    hrow['updater'] = (re.findall(r'CBJQ_UPSCALER backend=(\w+)', t) or [None])[0]
    hrow['opensrContext'] = len(re.findall(r'OpenSR context READY', t))
    hrow['faceLines'] = len(re.findall(r'CBJQ_FACE_EXPR', t))
    hrow['bodyLines'] = len(re.findall(r'CBJQ_BODY_ANIM', t))
    hrow['blendLines'] = len(re.findall(r'CBJQ_ANIM_BLEND', t))
    hrow['missing'] = len(re.findall(r'ANIM_MISSING|_INVALID', t))
    hrow['compileFail'] = len(re.findall(r'Failed to compile', t))
    hrow['faceStates'] = sorted(set(re.findall(r'CBJQ_FACE_EXPR.*?state=(\w+)', t)))
    hrow['bodyStates'] = sorted(set(re.findall(r'CBJQ_BODY_ANIM.*?state=(\w+)', t)))
    # Default-on confirmation: no -CBJQNoFaceExpr / -CBJQNoBodyAnim in report/log file list (auto run uses defaults).
    hrow['defaultFaceBodyOn'] = ('state=' in t and 'CBJQ_FACE_EXPR' in t and 'CBJQ_BODY_ANIM' in t)
    hrow['ok'] = bool(hrow.get('exists') and hrow.get('reportOk') and hrow.get('hudShotLog', 0) >= 1 and
                      hrow.get('updater') == 'opensr' and hrow.get('opensrContext', 0) >= 1 and
                      hrow.get('missing', 0) == 0 and hrow.get('compileFail', 0) == 0)
    recs.append(hrow)

    # Overall ok: every entry ok
    all_ok = all(r.get('ok') for r in recs)
    shots = [r for r in recs if r.get('group') != 'grid']
    stats = {
        'ok': all_ok,
        'totalEntries': len(recs),
        'shots': len(shots),
        'shotsOk': sum(1 for r in shots if r.get('ok')),
        'grids': [r['name'] for r in recs if r.get('group') == 'grid'],
        'resolutions': sorted(set(str(r.get('res')) for r in shots if r.get('res'))),
        'errors': errors,
        'failed': [r['name'] for r in recs if not r.get('ok')],
        'entries': recs,
    }
    with open(os.path.join(EV, 'stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print('ok', all_ok, 'entries', len(recs), 'shots', len(shots), 'shotsOk', stats['shotsOk'], 'res', stats['resolutions'])
    for r in recs:
        if not r.get('ok'):
            print('FAIL', r.get('name'), {k: r.get(k) for k in ('exists', 'exit', 'res', 'style', 'missing', 'compileFail', 'reportOk', 'hudShotLog', 'updater', 'opensrContext', 'updater')})


if __name__ == '__main__':
    main()
