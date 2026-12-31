# -*- coding: utf-8 -*-
"""Small follow-up probe: constant node values, Fresnel props, texture import settings for skin MIs."""
import json
import os
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
OUT = os.path.join(ROOT, 'Evidence', 'quality', '2026-12-31-ue-skin-v2', 'skin_graph_probe2.json')
MEL = unreal.MaterialEditingLibrary
R = {'ok': False, 'errors': [], 'started': time.strftime('%Y-%m-%d %H:%M:%S')}


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def main():
    mat = unreal.load_asset('/Game/CBJQ/RealismPilot/SkinC/M_Char_Skin_CWeak')
    consts = {}
    for e in MEL.get_material_expressions(mat):
        cn = e.get_class().get_name()
        if cn in ('MaterialExpressionConstant', 'MaterialExpressionFresnel', 'MaterialExpressionTextureCoordinate'):
            row = {'class': cn}
            for p in ('r', 'exponent', 'base_reflect_fraction', 'coordinate_index', 'u_tiling', 'v_tiling'):
                try:
                    row[p] = str(e.get_editor_property(p))
                except Exception:
                    pass
            consts[e.get_name()] = row
    R['consts'] = consts
    # texture import settings for the 8 skin textures used by face MI
    tex_props = {}
    paths = {
        'T_girl001_face01_d': '/Game/Girl001/ColorLookdev/Textures/T_girl001_face01_d',
        'T_Char_girl001_FaceBlood_r': '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_FaceBlood_r',
        'T_Char_girl001_FaceDetail_d': '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_FaceDetail_d',
        'T_Char_girl001_FaceRoughC_weak_r': '/Game/CBJQ/Characters/girl001/Derived/RealismC/T_Char_girl001_FaceRoughC_weak_r',
        'T_Char_girl001_OilMask_r': '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_OilMask_r',
        'T_girl001_face01_skin_n': '/Game/Girl001/ColorLookdev/Textures/T_girl001_face01_skin_n',
        'T_Char_girl001_Pore_n': '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_Pore_n',
        'T_Char_girl001_PoreFine_n': '/Game/CBJQ/Characters/girl001/Derived/T_Char_girl001_PoreFine_n',
    }
    for k, p in paths.items():
        row = {}
        try:
            t = unreal.load_asset(p)
            row['loaded'] = bool(t)
            if t:
                row['class'] = t.get_class().get_name()
                for pr in ('srgb', 'compression_settings', 'lod_group', 'filter', 'mip_gen_settings',
                           'lod_bias', 'never_stream', 'virtual_texture_streaming'):
                    try:
                        row[pr] = str(t.get_editor_property(pr))
                    except Exception as ex:
                        row[pr] = 'ERR:%s' % ex
                try:
                    row['size'] = [int(t.blueprint_get_size_x()), int(t.blueprint_get_size_y())]
                except Exception:
                    pass
        except Exception as e:
            row['error'] = repr(e)
        tex_props[k] = row
    R['textures'] = tex_props
    R['ok'] = not R['errors']


try:
    main()
except Exception:
    R['errors'].append(traceback.format_exc())
finally:
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    rep = os.environ.get('CBJQ_PY_REPORT')
    if rep:
        with open(rep, 'w', encoding='utf-8') as f:
            json.dump({'ok': R['ok'], 'errors': R['errors'], 'out': OUT}, f, ensure_ascii=False, indent=1)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
