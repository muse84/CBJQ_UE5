# -*- coding: utf-8 -*-
"""Analyze a CUE4Parse UWidgetBlueprint export JSON (umg_main.json etc.).

Builds the WidgetTree hierarchy from slot Outer / Content links, computes canvas rects from
FAnchorData, and lists image brush refs + text blocks (font/size/color) so the offline lobby
can rebuild the original layout numerically.
Usage: python Pipeline/v5_probe/analyze_umg.py <json> [--tsv out.tsv] [--images] [--texts]
"""
import json
import re
import sys

PATH_RE = re.compile(r'\.(\d+)$')


def ref_index(v):
    if isinstance(v, dict):
        op = v.get('ObjectPath') or ''
        m = PATH_RE.search(op)
        if m:
            return int(m.group(1))
    return None


def ref_name(v):
    if isinstance(v, dict):
        on = v.get('ObjectName') or ''
        m = re.search(r"[A-Za-z0-9_]+'([^']+)'", on)
        if m:
            return m.group(1).split('/')[-1]
        return on
    return ''


def main():
    src = sys.argv[1]
    d = json.load(open(src, encoding='utf-8'))
    n = len(d)
    # full path per export: Outer path + '.' + Name
    outer_idx = [ref_index(e.get('Outer')) for e in d]
    full = [''] * n

    def path_of(i, seen=None):
        if full[i]:
            return full[i]
        o = outer_idx[i]
        nm = d[i].get('Name', '')
        if o is not None and 0 <= o < n and o != i:
            p = path_of(o) + '.' + nm
        else:
            p = nm
        full[i] = p
        return p

    for i in range(n):
        path_of(i)

    # find WidgetTree export
    wt_idx = None
    for i, e in enumerate(d):
        if e.get('Type') == 'WidgetTree' or (e.get('Class') or '').endswith("WidgetTree'"):
            wt_idx = i
            break
    # widgets: exports whose Slot prop refs a slot, or RootWidget
    slot_of = {}
    parent_of = {}
    widgets = {}
    for i, e in enumerate(d):
        t = e.get('Type') or ''
        if t in ('Function', 'FunctionImport') or t.endswith('Slot') or t.startswith('MovieScene') or t in ('WidgetAnimation',):
            continue
        p = e.get('Properties') or {}
        if not isinstance(p, dict):
            continue
        if 'Slot' in p or 'RootWidget' in p or (e.get('Class') or '').startswith('WidgetBlueprintGeneratedClass'):
            widgets[i] = e
    # root from WidgetTree.RootWidget
    root = None
    if wt_idx is not None:
        p = d[wt_idx].get('Properties') or {}
        root = ref_index(p.get('RootWidget'))
    # slot -> content widget
    slot_content = {}
    for i, e in enumerate(d):
        if (e.get('Type') or '').endswith('Slot'):
            p = e.get('Properties') or {}
            c = ref_index(p.get('Content'))
            if c is not None:
                slot_content[i] = c
    for wi, e in widgets.items():
        p = e.get('Properties') or {}
        si = ref_index(p.get('Slot'))
        if si is not None:
            slot_of[wi] = si
            par = outer_idx[si]
            # parent export is the panel containing the slot (Outer of slot = panel widget)
            if par is not None:
                parent_of[wi] = par
    if root is None:
        # root = the widget whose parent is WidgetTree
        for wi in widgets:
            if parent_of.get(wi) == wt_idx:
                root = wi
                break

    children = {}
    for wi, par in parent_of.items():
        children.setdefault(par, []).append(wi)
    for k in children:
        children[k].sort(key=lambda x: (ref_name(d[x].get('Properties', {}).get('Slot')) if False else x))

    def slot_data(wi):
        si = slot_of.get(wi)
        if si is None:
            return None
        p = d[si].get('Properties') or {}
        return p

    def rect_for(wi, psize):
        """Return (x, y, w, h) in parent's pixel space for CanvasPanelSlot (approx), else None."""
        sd = slot_data(wi)
        if not sd or 'LayoutData' not in sd:
            return None
        ld = sd['LayoutData']
        off = ld.get('Offsets') or {}
        an = ld.get('Anchors') or {}
        al = ld.get('Alignment') or {}
        amin = an.get('Minimum') or {'X': 0, 'Y': 0}
        amax = an.get('Maximum') or {'X': 0, 'Y': 0}
        L = float(off.get('Left', 0)); T = float(off.get('Top', 0)); R = float(off.get('Right', 0)); B = float(off.get('Bottom', 0))
        px, py = psize
        ax0 = amin.get('X', 0) * px; ax1 = amax.get('X', 0) * px
        ay0 = amin.get('Y', 0) * py; ay1 = amax.get('Y', 0) * py
        if abs(ax1 - ax0) < 1e-6 and abs(ay1 - ay0) < 1e-6:
            w = R; h = B
            x = ax0 + L - al.get('X', 0) * w
            y = ay0 + T - al.get('Y', 0) * h
        else:
            w = (ax1 - ax0) + R + L
            h = (ay1 - ay0) + B + T
            x = ax0 + L - al.get('X', 0) * w
            y = ay0 + T - al.get('Y', 0) * h
        return (x, y, w, h)

    rows = []

    def walk(wi, depth, psize, px, py):
        e = d[wi]
        t = e.get('Type') or ''
        p = e.get('Properties') or {}
        rect = rect_for(wi, psize) if psize else None
        if rect:
            ax, ay, rw, rh = px + rect[0], py + rect[1], rect[2], rect[3]
        else:
            ax, ay, rw, rh = px, py, psize[0] if psize else 0, psize[1] if psize else 0
        info = {
            'i': wi, 'depth': depth, 'name': full[wi].replace('umg_main_C:WidgetTree.', ''), 'type': t,
            'rect': [round(ax, 1), round(ay, 1), round(rw, 1), round(rh, 1)],
            'vis': p.get('Visibility', ''),
        }
        # image brush
        for key in ('Brush', 'BrushImage', 'NormalImage', 'SourceImage', 'Style'):
            if key in p and isinstance(p[key], dict):
                b = p[key]
                # brush may be nested
                res = ref_name(b.get('ResourceObject')) or b.get('ResourceObjectName') or ''
                info['brush_' + key] = '%s draw=%s margin=%s uv=%s tint=%s' % (
                    res, b.get('DrawAs'), b.get('Margin'), b.get('UVRegion'), (b.get('TintColor') or {}).get('SpecifiedColor'))
                break
        if 'Text' in p:
            tx = p['Text']
            info['text_key'] = tx.get('Key') if isinstance(tx, dict) else str(tx)
            info['text_src'] = tx.get('SourceString') if isinstance(tx, dict) else ''
            info['text_loc'] = tx.get('LocalizedString') if isinstance(tx, dict) else ''
        if 'Font' in p and isinstance(p['Font'], dict):
            f = p['Font']
            info['font'] = '%s/%s/%s' % (ref_name(f.get('FontObject')), f.get('TypefaceFontName'), f.get('Size'))
        if 'ColorAndOpacity' in p:
            info['color'] = json.dumps(p['ColorAndOpacity'])[:120]
        rows.append(info)
        # children: widget children (from any panel whose parent is wi) OR slot content (slot Outer == wi)
        kids = list(children.get(wi, []))
        if not kids:
            # direct children via slots whose Outer == wi (non-widget panels like CanvasPanel might not be in widgets map)
            for si, cw in slot_content.items():
                if outer_idx[si] == wi:
                    kids.append(cw)
        for k in kids:
            walk(k, depth + 1, (rw, rh), ax, ay)

    if root is not None and wt_idx is not None:
        wtp = d[wt_idx].get('Properties') or {}
        psize = (1920.0, 1080.0)
        # try DesiredSize / explicit override of root slot
        walk(root, 0, psize, 0.0, 0.0)

    print('exports', n, 'widgets', len(widgets), 'root', root, full[root] if root is not None else None, 'rows', len(rows))
    out_tsv = None
    if '--tsv' in sys.argv:
        out_tsv = sys.argv[sys.argv.index('--tsv') + 1]
    if out_tsv:
        keys = ['depth', 'name', 'type', 'rect', 'vis', 'brush_Brush', 'brush_BrushImage', 'brush_NormalImage', 'brush_SourceImage',
                'brush_Style', 'text_loc', 'text_src', 'font', 'color']
        with open(out_tsv, 'w', encoding='utf-8') as f:
            f.write('depth\tname\ttype\trect\tvis\tbrush\ttext\tfont\tcolor\n')
            for r in rows:
                br = ''
                for k in ('brush_Brush', 'brush_BrushImage', 'brush_NormalImage', 'brush_SourceImage', 'brush_Style'):
                    if k in r:
                        br = r[k]
                f.write('%d\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' % (
                    r['depth'], r['name'], r['type'], r['rect'], r.get('vis', ''), br,
                    r.get('text_loc', '') or r.get('text_src', ''), r.get('font', ''), r.get('color', '')))
    if '--images' in sys.argv:
        for r in rows:
            if any(k.startswith('brush_') for k in r):
                print('IMG', r['depth'], r['name'], r['type'], r['rect'], [r[k] for k in r if k.startswith('brush_')][0][:160])
    if '--texts' in sys.argv:
        for r in rows:
            if 'text_src' in r:
                print('TXT', r['depth'], r['name'], r['rect'], r.get('font', ''), r.get('text_loc', '')[:40], '|', r.get('text_src', '')[:40])


if __name__ == '__main__':
    main()
