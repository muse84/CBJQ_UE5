# -*- coding: utf-8 -*-
"""Import the outfit/skin mesh variants (skin01102..skin07204) into
/Game/CBJQ/Characters/<girl>/Skins/<variant>/ (Meshes, Textures, Materials, Anims).

Sources (read-only): G:/cbjq_recon/work/characters_unpack/{meshes,anims}/<variant>/
Run inside UnrealEditor-Cmd:
  powershell -File Pipeline/run_ue.ps1 -PythonScript Pipeline/ue/import_character_skins.py -TimeoutSec 3600
Optional env CBJQ_SKINS_FILTER=variant1,variant2 to import a subset.
Idempotent: each variant directory is deleted and rebuilt. Report: Evidence/m6/character_skins/import_report.json
"""
import json
import os
import re
import struct
import time
import traceback

import unreal

ROOT = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
SRC = os.environ.get('CBJQ_SOURCE_ROOT', r'G:\cbjq_recon')
MESHR = os.path.join(SRC, 'work', 'characters_unpack', 'meshes')
ANIMR = os.path.join(SRC, 'work', 'characters_unpack', 'anims')
EVID = os.path.join(ROOT, 'Evidence', 'm6', 'character_skins')
DESTROOT = '/Game/CBJQ/Characters'
SHARED_DERIVED = '/Game/CBJQ/Characters/Shared/Derived'
MATROOT = '/Game/CBJQ/Characters/Materials'

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
SM = unreal.MaterialShadingModel
SAMPLER = unreal.MaterialSamplerType
TC = unreal.TextureCompressionSettings

# (girl, skin_id, variant, display name, combat-complete flag)
SKINS = [
    ('girl001', 'skin01102', 'girl001_02', u'\u4e0d\u706d\u699c\u9996', False),
    ('girl001', 'skin01103', 'girl001_03', u'\u53f6\u836b\u95f2\u8da3', False),
    ('girl001', 'skin01201', 'girl001a', u'\u8f89\u591c', True),
    ('girl001', 'skin01202', 'girl001a_02', u'\u6b21\u5143\u8ffd\u5fc6', True),
    ('girl001', 'skin01203', 'girl001a_03', u'\u4e1c\u6d41\u6620\u8377', True),
    ('girl001', 'skin01301', 'girl001b', u'\u65f6\u4e4b\u91cd\u594f', True),
    ('girl001', 'skin01302', 'girl001b_02', u'\u7f18\u97f3\u56de\u54cd', True),
    ('girl002', 'skin02102', 'girl002_02', u'\u661f\u5b87\u5de1\u6e38', False),
    ('girl002', 'skin02103', 'girl002_03', u'\u5f52\u822a\u4e00\u5fc3', False),
    ('girl002', 'skin02104', 'girl002_04', u'\u4e0d\u706d\u94f6\u661f', False),
    ('girl002', 'skin02201', 'girl002a', u'\u72c2\u730e', True),
    ('girl002', 'skin02202', 'girl002a_02', u'\u5bb5\u5bb4\u7eef\u76cf', True),
    ('girl002', 'skin02203', 'girl002a_03', u'\u971c\u821e\u76db\u5178', True),
    ('girl002', 'skin02204', 'girl002a_04', u'\u8857\u5934\u89c4\u5219', False),
    ('girl002', 'skin02301', 'girl002b', u'\u65e0\u9650\u4e4b\u89c6', True),
    ('girl002', 'skin02302', 'girl002b_02', u'\u7231\u610f\u51dd\u6676', True),
    ('girl002', 'skin02303', 'girl002b_03', u'\u5f15\u98ce\u98a9\u610f', False),
    ('girl007', 'skin07201', 'girl007a', u'\u6096\u8c2c', True),
    ('girl007', 'skin07202', 'girl007a_02', u'\u89c1\u4e60\u4f8d\u5949', True),
    ('girl007', 'skin07203', 'girl007a_04', u'\u9759\u8046\u6f6e\u97f5', False),
    ('girl007', 'skin07204', 'girl007a_05', u'\u6e05\u8377\u96c5\u5f08', True),
    # girl020 (卜卜-小天师 / 卜卜-灵鉴): outfit variants + the 2nd unit base (girl020a)
    ('girl020', 'skin20102', 'girl020_02', u'\u5143\u6c14\u6108\u517b', True),
    ('girl020', 'skin20103', 'girl020_03', u'\u7545\u996e\u72c2\u6b22', True),
    ('girl020', 'skin20104', 'girl020_04', u'\u96e8\u6c81\u8f7b\u886b', False),
    ('girl020', 'skin20201', 'girl020a', u'\u535c\u535c-\u7075\u9274', True),
    ('girl020', 'skin20202', 'girl020a_02', u'\u7eee\u604b\u661f\u7075', False),
]
FILTER = [x.strip() for x in os.environ.get('CBJQ_SKINS_FILTER', '').split(',') if x.strip()]

BODY_SUFFIXES = ['aim_stand', 'base_idle01', 'base_idle02', 'shoot_stand', 'reloadstand', 'show_victory_stand']
# partial outfit variants only ship a reduced clip set (fight_base_idle01/02 instead of base_idle01/02 etc.)
BODY_ALT = {
    'base_idle01': ['fight_base_idle01'],
    'base_idle02': ['fight_base_idle02'],
    'show_victory_stand': ['show_victory_stand', 'show_victory'],
}
# face suffix -> (asset suffix, source name candidates)
FACE_SUFFIXES = [
    ('a_stand01', 'a_stand01', ['a_stand01', 'face_a_stand01']),
    ('rest_idle01', 'dlg_rest_idle01', ['rest_idle01', 'face_rest_idle01']),
    ('gacha_show01', 'gacha_show01', ['face_gacha_show01', 'gacha_show01']),
    ('gacha_show02', 'gacha_show02', ['face_gacha_show02', 'gacha_show02']),
    ('gacha_show03', 'gacha_show03', ['face_gacha_show03', 'gacha_show03']),
]
for _n in ['smile01', 'happy01', 'doubt01', 'stand01', 'serious01', 'angry01', 'complain01', 'talk01', 'amaze', 'satisfy']:
    FACE_SUFFIXES.append((_n, 'dlg_' + _n, [_n, 'face_' + _n]))

EYE_SCALARS = [('CatchlightStrength', 0.02), ('DetailStrength', 0.65), ('WetStrength', 0.35), ('WetSpecBoost', 0.10),
               ('ParallaxStrength', 0.5), ('Specular', 0.85), ('IrisGlow', 0.06), ('ClearCoat', 0.6), ('ClearCoatRoughness', 0.06)]
HAIR_SCALARS = [('HairFineTiling', 1.0), ('HairFineStrength', 0.45), ('BacklightStrength', 0.06), ('Roughness', 0.34), ('Specular', 0.6)]
METAL_SCALARS = [('MetalAmount', 0.95), ('DesatAmount', 0.62), ('Brightness', 1.12), ('RoughSpan', 0.20), ('RoughMin', 0.25), ('Specular', 0.50)]
CLOTH_SCALARS = [('DetailTiling', 4.2), ('DetailNormalStrength', 0.38), ('DetailRoughStrength', 0.32), ('Specular', 0.45),
                 ('FuzzBoost', 1.15), ('ClothWeight', 0.45), ('Roughness', 0.55)]
LEATHER_SCALARS = [('DetailTiling', 3.0), ('DetailNormalStrength', 0.32), ('DetailRoughStrength', 0.32), ('Specular', 0.5), ('Roughness', 0.55)]
WHITE = (1.0, 1.0, 1.0, 1.0)

REPORT = {'ok': False, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'errors': [], 'warnings': [], 'skins': {}}


def log(msg):
    unreal.log('CBJQ_SKIN_IMPORT ' + str(msg))


def save(obj):
    try:
        unreal.EditorLoadingAndSavingUtils.save_packages([obj.get_outermost()], False)
        return True
    except Exception:
        try:
            return bool(eal.save_loaded_asset(obj, False))
        except Exception:
            return False


def base_derived(girl, name):
    return '/Game/CBJQ/Characters/%s/Derived/%s' % (girl, name)


# ----------------------------------------------------------------------------- source scanning
def find_variant_gltfs(variant):
    root = os.path.join(MESHR, variant)
    body = None
    face = None
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if not f.lower().endswith('.gltf'):
                continue
            stem = f[:-5].lower()
            p = os.path.join(dp, f)
            if 'body01' in stem and body is None:
                body = p
            elif stem.endswith('face01_skm') and face is None:
                face = p
            elif 'body' in stem and body is None and 'face' not in stem:
                body = p
    return body, face


def find_texture_map(variant):
    root = os.path.join(MESHR, variant)
    m = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.png'):
                m.setdefault(os.path.splitext(f)[0].lower(), os.path.join(dp, f))
    return m


def find_props_map(variant):
    root = os.path.join(MESHR, variant)
    m = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.props.txt'):
                m.setdefault(f[:-len('.props.txt')], os.path.join(dp, f))
    return m


PARENT_RE = re.compile(r"/Game/[^'\"]*?/([A-Za-z0-9_]+)[.'\"]")
TEX_RE = re.compile(r"Name\s*=\s*([A-Za-z0-9_]+)\s*\}\s*ParameterValue\s*=\s*Texture2D'([^']+)'", re.S)


def parse_props(path):
    try:
        txt = open(path, 'r', encoding='utf-8', errors='ignore').read()
    except Exception:
        return {'parent': '', 'textures': {}}
    m = PARENT_RE.search(txt)
    parent = m.group(1) if m else ''
    texs = {}
    for pm in TEX_RE.finditer(txt):
        obj = pm.group(2)
        nm = obj.rsplit('/', 1)[-1].split('.')[0]
        texs[pm.group(1)] = nm
    return {'parent': parent, 'textures': texs}


def gltf_slots(path):
    try:
        d = json.load(open(path, 'r', encoding='utf-8'))
        return [m.get('name', '') for m in d.get('materials', [])]
    except Exception:
        return []


def psa_index(variant):
    root = os.path.join(ANIMR, variant)
    out = []
    if not os.path.isdir(root):
        return out
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.psa'):
                full = os.path.join(dp, f)
                out.append((os.path.relpath(full, root).replace('\\', '/').lower(), full))
    return out


def pick_psa(psas, variant, cands, prefer_part00):
    v = variant.lower()
    best = None
    for suffix in cands:
        target = '_' + suffix.lower() + '.psa'
        for rel, full in psas:
            base = rel.rsplit('/', 1)[-1]
            if not base.startswith(v + '_') or not base.endswith(target):
                continue
            is_p00 = 'animpart' in rel
            rank = (0 if is_p00 == prefer_part00 else 1, len(base), rel)
            if best is None or rank < best[0]:
                best = (rank, full)
        if best is not None and best[0][0] == 0:
            break
    return best[1] if best else None


# ----------------------------------------------------------------------------- import helpers
def import_file(src_file, dest_dir, dest_name, replace=True):
    task = unreal.AssetImportTask()
    task.filename = src_file
    task.destination_path = dest_dir
    task.destination_name = dest_name
    task.automated = True
    task.replace_existing = replace
    task.replace_existing_settings = replace
    task.save = True
    at.import_asset_tasks([task])
    try:
        return [str(p) for p in task.get_editor_property('imported_object_paths')]
    except Exception:
        return []


def list_assets(directory):
    try:
        return [str(p) for p in eal.list_assets(directory, recursive=True, include_folder=False)]
    except Exception:
        return []


def setup_texture(name, asset_path, imported):
    t = unreal.load_asset(asset_path)
    if t is None:
        return None
    low = name.lower()
    try:
        if low.endswith('_n') or low.endswith('_normal'):
            t.set_editor_property('compression_settings', TC.TC_NORMALMAP)
            t.set_editor_property('srgb', False)
        elif low.endswith('_r') or low.endswith('_a') or low.endswith('_m') or low.endswith('_n3'):
            t.set_editor_property('compression_settings', TC.TC_MASKS)
            t.set_editor_property('srgb', False)
        elif low.endswith('_d') or low.endswith('_d2'):
            t.set_editor_property('compression_settings', TC.TC_DEFAULT)
            t.set_editor_property('srgb', True)
        if imported:
            save(t)
    except Exception as exc:
        REPORT['warnings'].append('tex settings %s: %r' % (name, exc))
    return t


def tex_param(mi, pname, asset_path):
    if not asset_path:
        return False
    t = unreal.load_asset(asset_path)
    if t is None:
        return False
    try:
        mel.set_material_instance_texture_parameter_value(mi, pname, t)
        return True
    except Exception as exc:
        REPORT['warnings'].append('tex param %s on %s: %r' % (pname, mi.get_name(), exc))
        return False


def scalar_params(mi, pairs):
    for n, v in pairs:
        try:
            mel.set_material_instance_scalar_parameter_value(mi, n, float(v))
        except Exception as exc:
            REPORT['warnings'].append('scalar %s on %s: %r' % (n, mi.get_name(), exc))


def vector_param(mi, n, rgba):
    try:
        mel.set_material_instance_vector_parameter_value(mi, n, unreal.LinearColor(*rgba))
    except Exception as exc:
        REPORT['warnings'].append('vector %s on %s: %r' % (n, mi.get_name(), exc))


def base_mi_candidates(girl, suffix):
    if girl == 'girl001':
        return ['/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_' + suffix,
                '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_' + suffix]
    return ['/Game/CBJQ/Operators/Materials/MI_%s_%s' % (girl, suffix)]


def new_mi(dest_dir, name, parent):
    path = dest_dir + '/' + name
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mi = at.create_asset(name, dest_dir, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if mi is None:
        raise RuntimeError('create MI failed: ' + path)
    if parent is None:
        raise RuntimeError('missing parent MI for ' + path)
    mel.set_material_instance_parent(mi, parent)
    return mi


def build_mi(girl, variant, slot, props, tex_assets, derived, dest_dir):
    """Create the MI for one material slot. Returns (mi_path, parent description)."""
    if slot.startswith(variant + '_'):
        suffix = slot[len(variant) + 1:]
    elif slot.startswith(girl + '_'):
        suffix = slot[len(girl) + 1:]
    else:
        suffix = slot
    low = suffix.lower()
    ptex = props.get('textures', {})
    parent = props.get('parent', '')

    def ta(param, default_name=None):
        nm = default_name or ptex.get(param)
        if nm and nm.lower() in tex_assets:
            return tex_assets[nm.lower()]
        return None

    # eye / hair shadow mats: inherit from the matte base MI directly when it exists
    if 'eye01_shadow' in low or 'hair01_shadow' in low:
        for bp in base_mi_candidates(girl, suffix):
            b = unreal.load_asset(bp) if eal.does_asset_exist(bp) else None
            if b is not None:
                mi = new_mi(dest_dir, slot, b)
                mel.update_material_instance(mi)
                save(mi)
                return dest_dir + '/' + slot, 'base:' + bp
        REPORT['warnings'].append('%s/%s: no base shadow MI, building from %s' % (variant, slot, parent))

    if 'eye01' in low:
        mi = new_mi(dest_dir, slot, unreal.load_asset(MATROOT + '/M_Char_Eye_V3'))
        tex_param(mi, 'DiffuseTex', ta('DiffuseColor'))
        tex_param(mi, 'DetailAlbedoTex', base_derived(girl, 'T_Char_%s_EyeDetail_d' % girl))
        tex_param(mi, 'WetMaskTex', base_derived(girl, 'T_Char_%s_EyeWetMask_r' % girl))
        scalar_params(mi, EYE_SCALARS)
        vector_param(mi, 'Tint', WHITE)
        mel.update_material_instance(mi)
        save(mi)
        return dest_dir + '/' + slot, 'M_Char_Eye_V3'

    if 'hair01' in low:
        mi = new_mi(dest_dir, slot, unreal.load_asset(MATROOT + '/M_Char_Hair_V2'))
        tex_param(mi, 'DiffuseTex', ta('DiffuseColor'))
        nt = ta('NormalMap')
        if nt:
            tex_param(mi, 'NormalTex', nt)
        tex_param(mi, 'FineNormalTex', base_derived(girl, 'T_Char_%s_HairFine_n' % girl))
        scalar_params(mi, HAIR_SCALARS)
        vector_param(mi, 'Tint', WHITE)
        mel.update_material_instance(mi)
        save(mi)
        return dest_dir + '/' + slot, 'M_Char_Hair_V2'

    if low.startswith('body00') or low.startswith('face'):
        mi = new_mi(dest_dir, slot, unreal.load_asset(MATROOT + '/M_Char_Skin_V2'))
        tex_param(mi, 'DiffuseTex', ta('DiffuseColor'))
        nt = ta('NormalMap')
        if nt:
            tex_param(mi, 'NormalTex', nt)
        tex_param(mi, 'DetailAlbedoTex', base_derived(girl, 'T_Char_%s_FaceDetail_d' % girl))
        tex_param(mi, 'OilMaskTex', base_derived(girl, 'T_Char_%s_OilMask_r' % girl))
        if low.startswith('body00'):
            tex_param(mi, 'FinePoreNormalTex', base_derived(girl, 'T_Char_%s_BodyPoreFine_n' % girl))
            scalar_params(mi, [('DetailStrength', 0.55), ('OilStrength', 0.15), ('OilSpecBoost', 0.05), ('FinePoreStrength', 0.432), ('FinePoreTiling', 11.0)])
        else:
            tex_param(mi, 'FinePoreNormalTex', base_derived(girl, 'T_Char_%s_PoreFine_n' % girl))
            scalar_params(mi, [('DetailStrength', 0.45), ('OilStrength', 0.15), ('OilSpecBoost', 0.10), ('FinePoreStrength', 0.48), ('FinePoreTiling', 9.0)])
        vector_param(mi, 'Tint', WHITE)
        mel.update_material_instance(mi)
        save(mi)
        return dest_dir + '/' + slot, 'M_Char_Skin_V2'

    if 'metal' in low:
        mi = new_mi(dest_dir, slot, unreal.load_asset(MATROOT + '/M_Char_Outfit_Metal'))
        tex_param(mi, 'DiffuseTex', ta('DiffuseColor'))
        nt = ta('NormalMap')
        if nt:
            tex_param(mi, 'NormalTex', nt)
        tex_param(mi, 'MetalRoughTex', ta('MaterialMap'))
        scalar_params(mi, METAL_SCALARS)
        vector_param(mi, 'Tint', WHITE)
        mel.update_material_instance(mi)
        save(mi)
        return dest_dir + '/' + slot, 'M_Char_Outfit_Metal'

    if parent == 'character_main_mat':
        mi = new_mi(dest_dir, slot, unreal.load_asset(MATROOT + '/M_Char_Outfit_Cloth'))
        tex_param(mi, 'DiffuseTex', ta('DiffuseColor'))
        nt = ta('NormalMap')
        if nt:
            tex_param(mi, 'NormalTex', nt)
        tex_param(mi, 'DetailRoughTex', ta('MaterialMap'))
        tex_param(mi, 'DetailNormalTex', SHARED_DERIVED + '/T_Char_ClothWeave_n')
        scalar_params(mi, CLOTH_SCALARS)
        vector_param(mi, 'Tint', WHITE)
        mel.update_material_instance(mi)
        save(mi)
        return dest_dir + '/' + slot, 'M_Char_Outfit_Cloth'

    mi = new_mi(dest_dir, slot, unreal.load_asset(MATROOT + '/M_Char_Outfit_V2'))
    tex_param(mi, 'DiffuseTex', ta('DiffuseColor'))
    nt = ta('NormalMap')
    if nt:
        tex_param(mi, 'NormalTex', nt)
    tex_param(mi, 'DetailRoughTex', ta('MaterialMap'))
    tex_param(mi, 'DetailNormalTex', SHARED_DERIVED + '/T_Char_LeatherGrain_n')
    scalar_params(mi, LEATHER_SCALARS)
    vector_param(mi, 'Tint', WHITE)
    mel.update_material_instance(mi)
    save(mi)
    return dest_dir + '/' + slot, 'M_Char_Outfit_V2(parent=%s)' % (parent or '?')


def bind_materials(skm, mi_dir, slot_names, warnings):
    mats = list(skm.get_editor_property('materials'))
    bound = []
    for m in mats:
        sn = str(m.get_editor_property('material_slot_name'))
        mi = unreal.load_asset(mi_dir + '/' + sn) if eal.does_asset_exist(mi_dir + '/' + sn) else None
        if mi is None:
            warnings.append('no MI for slot %s' % sn)
            continue
        m.set_editor_property('material_interface', mi)
        bound.append(sn)
    skm.set_editor_property('materials', mats)
    save(skm)
    return bound


# ----------------------------------------------------------------------------- PSA import
def parse_psa(path):
    d = open(path, 'rb').read()
    ds, nb = struct.unpack_from('<ii', d, 56)
    if ds <= 0 or nb <= 0 or nb > 4096:
        raise RuntimeError('bad PSA header ds=%s nb=%s' % (ds, nb))
    names = [d[64 + i * ds:64 + i * ds + min(ds, 64)].split(b'\0', 1)[0].decode('ascii', 'ignore') for i in range(nb)]
    aoff = 64 + ds * nb
    o = aoff + 32
    tb, ri, kcs, kq, kr = struct.unpack_from('<5i', d, o + 128)
    tt, rate, sb, frf, nf = struct.unpack_from('<ffiii', d, o + 148)
    if not (tb == nb and kq == nf * nb and nf > 1 and rate > 0):
        raise RuntimeError('PSA count mismatch tb=%s kq=%s nf=%s nb=%s rate=%s' % (tb, kq, nf, nb, rate))
    ko = aoff + 32 + 168 + 32
    arr = struct.unpack_from('<%df' % (kq * 8), d, ko)
    return names, nf, rate, arr


def is_hair_track_name(name):
    n = name.lower()
    if 'lod0_hair' in n or 'bone_hair' in n or n == 'hair_bone':
        return True
    return ('_hair' in n) and not n.startswith('bip001')


def is_collapsed_hair_track(arr, names, bi, nf):
    nb = len(names)
    for f in range(nf):
        k = arr[f * nb * 8 + bi * 8:f * nb * 8 + bi * 8 + 7]
        if (k[0] * k[0] + k[1] * k[1] + k[2] * k[2]) ** 0.5 > 0.01:
            return False
        if abs(k[6]) < 0.999 or abs(k[3]) > 0.01 or abs(k[4]) > 0.01 or abs(k[5]) > 0.01:
            return False
    return True


def import_psa(asset_path, src, skel, mesh):
    arec = {'asset': asset_path, 'source': src, 'ok': False}
    try:
        names, nf, rate, arr = parse_psa(src)
        if eal.does_asset_exist(asset_path):
            eal.delete_asset(asset_path)
        asset_name = asset_path.rsplit('/', 1)[-1]
        anim_dir = asset_path.rsplit('/', 1)[0]
        fac = unreal.AnimSequenceFactory()
        fac.set_editor_property('target_skeleton', skel)
        seq = at.create_asset(asset_name, anim_dir, unreal.AnimSequence, fac)
        if seq is None:
            raise RuntimeError('create_asset returned None')
        ctrl = seq.controller
        ue_frames = max(1, int(round(nf * 30.0 / rate)))
        ctrl.open_bracket('CBJQ skin PSA ' + asset_name, False)
        ctrl.set_frame_rate(unreal.FrameRate(numerator=30, denominator=1), False)
        ctrl.set_number_of_frames(unreal.FrameNumber(value=ue_frames), False)
        kept = []
        skipped_hair = 0
        for bi, bn in enumerate(names):
            if is_hair_track_name(bn) and is_collapsed_hair_track(arr, names, bi, nf):
                skipped_hair += 1
                continue
            try:
                if ctrl.add_bone_curve(bn, False):
                    kept.append(bi)
            except Exception:
                pass
        tracked = 0
        for bi in kept:
            bn = names[bi]
            pos, rot = [], []
            for f in range(nf):
                k = arr[f * len(names) * 8 + bi * 8:f * len(names) * 8 + bi * 8 + 8]
                pos.append(unreal.Vector(x=float(k[0]), y=-float(k[1]), z=float(k[2])))
                rot.append(unreal.Quat(x=float(k[3]), y=-float(k[4]), z=float(k[5]), w=float(k[6])))
            scl = [unreal.Vector(x=1.0, y=1.0, z=1.0)] * nf
            try:
                if ctrl.set_bone_track_keys(bn, pos, rot, scl, False):
                    tracked += 1
            except Exception:
                pass
        ctrl.close_bracket(False)
        try:
            seq.set_preview_skeletal_mesh(mesh)
        except Exception:
            pass
        saved = save(seq)
        re = unreal.load_asset(asset_path)
        plen = round(float(re.get_play_length()), 4) if re is not None else 0.0
        arec.update({'added': len(kept), 'tracked': tracked, 'skippedCollapsedHair': skipped_hair, 'frames': nf,
                     'rate': rate, 'saved': saved, 'playLength': plen})
        arec['ok'] = bool(tracked >= 1 and saved and re is not None and plen > 0.0)
    except Exception:
        arec['error'] = traceback.format_exc().splitlines()[-1]
    return arec


# ----------------------------------------------------------------------------- per-variant import
def import_variant(girl, skin_id, variant, name, full):
    rec = {'girl': girl, 'skin_id': skin_id, 'variant': variant, 'name': name, 'full': full, 'errors': [], 'warnings': []}
    dest = '%s/%s/Skins/%s' % (DESTROOT, girl, variant)
    mesh_dir = dest + '/Meshes'
    tex_dir = dest + '/Textures'
    mat_dir = dest + '/Materials'
    body_anim_dir = dest + '/Anims/Body'
    face_anim_dir = dest + '/Anims/Face'
    rec['dest'] = dest
    try:
        if eal.does_directory_exist(dest):
            eal.delete_directory(dest)
        body_gltf, face_gltf = find_variant_gltfs(variant)
        rec['bodyGltf'] = body_gltf
        rec['faceGltf'] = face_gltf
        if not body_gltf or not face_gltf:
            raise RuntimeError('missing gltf body=%s face=%s' % (body_gltf, face_gltf))
        texmap = find_texture_map(variant)
        propmap = find_props_map(variant)
        slots = []
        for s in gltf_slots(body_gltf) + gltf_slots(face_gltf):
            if s and s not in slots:
                slots.append(s)
        rec['slots'] = slots
        props = {}
        for s in slots:
            pf = propmap.get(s)
            props[s] = parse_props(pf) if pf else {'parent': '', 'textures': {}}

        # 1) textures
        need = {}
        for s in slots:
            for pn, tn in props[s]['textures'].items():
                tl = tn.lower()
                if tl in texmap and tl.startswith('girl') and tl not in need:
                    need[tl] = tn
        tex_assets = {}
        rec['textures'] = {}
        import unreal as _u
        for tl, tn in sorted(need.items()):
            src = texmap[tl]
            ap = tex_dir + '/' + tn
            try:
                imp = import_file(src, tex_dir, tn)
                t = setup_texture(tn, ap, True)
                if t is not None:
                    tex_assets[tl] = ap
                    rec['textures'][tn] = ap
                    rec.setdefault('textureImportPaths', {})[tn] = imp
                else:
                    rec['warnings'].append('texture import failed: %s (%s)' % (tn, src))
            except Exception as exc:
                rec['warnings'].append('texture %s: %r' % (tn, exc))

        # 2) meshes
        rec['meshImportPaths'] = {}
        rec['meshImportPaths']['body'] = import_file(body_gltf, mesh_dir, variant + '_Body')
        rec['meshImportPaths']['face'] = import_file(face_gltf, mesh_dir, variant + '_Face')
        # relocate the gltf importer's nested outputs to a stable flat layout:
        #   Meshes/<variant>_Body (+ _Skeleton, _PhysicsAsset), Meshes/<variant>_Face (+ ...)
        found = {'body': {}, 'face': {}}
        for ap in list_assets(mesh_dir):
            a = unreal.load_asset(ap)
            if a is None:
                continue
            pkg = ap.split('.')[0]
            nm = pkg.rsplit('/', 1)[-1].lower()
            kind = 'body' if ('_body' in nm and variant.lower() in nm) else ('face' if ('_face' in nm and variant.lower() in nm) else None)
            if not kind:
                continue
            if isinstance(a, unreal.SkeletalMesh):
                found[kind]['skm'] = pkg
            elif isinstance(a, unreal.Skeleton):
                found[kind]['skel'] = pkg
            elif isinstance(a, unreal.PhysicsAsset):
                found[kind]['phys'] = pkg
        for kind, suffix in (('body', 'Body'), ('face', 'Face')):
            f = found[kind]
            if 'skm' not in f:
                raise RuntimeError('mesh import failed for %s' % kind)
            for sub, tail in (('skm', ''), ('skel', '_Skeleton'), ('phys', '_PhysicsAsset')):
                if sub in f:
                    dst = '%s/%s_%s%s' % (mesh_dir, variant, suffix, tail)
                    if f[sub] != dst and eal.does_asset_exist(dst):
                        eal.delete_asset(dst)
                    if f[sub] != dst:
                        eal.rename_asset(f[sub], dst)
                    f[sub] = dst
            rec[kind + 'Mesh'] = f['skm']
            rec[kind + 'Skeleton'] = f.get('skel')
        # drop the importer's nested folders (unused material stubs etc)
        for sub in sorted(set(ap.split('.')[0][len(mesh_dir) + 1:].split('/')[0] for ap in list_assets(mesh_dir)
                              if '/' in ap.split('.')[0][len(mesh_dir) + 1:])):
            sd = mesh_dir + '/' + sub
            if eal.does_directory_exist(sd):
                eal.delete_directory(sd)
        body_skm = unreal.load_asset(rec['bodyMesh'])
        face_skm = unreal.load_asset(rec['faceMesh'])
        if body_skm is None or face_skm is None:
            raise RuntimeError('relocated mesh load failed body=%s face=%s' % (body_skm, face_skm))
        rec['bodySkel'] = body_skm.get_editor_property('skeleton').get_path_name()
        rec['faceSkel'] = face_skm.get_editor_property('skeleton').get_path_name()

        # 3) material instances
        rec['materials'] = {}
        for s in slots:
            try:
                mp, desc = build_mi(girl, variant, s, props[s], tex_assets, None, mat_dir)
                if mp:
                    rec['materials'][s] = {'mi': mp, 'parent': desc}
            except Exception as exc:
                rec['errors'].append('MI %s: %r' % (s, exc))
        rec['boundBody'] = bind_materials(body_skm, mat_dir, slots, rec['warnings'])
        rec['boundFace'] = bind_materials(face_skm, mat_dir, slots, rec['warnings'])

        # 4) anims
        psas = psa_index(variant)
        rec['bodyAnims'] = {}
        rec['faceAnims'] = {}
        body_skel = body_skm.get_editor_property('skeleton')
        face_skel = face_skm.get_editor_property('skeleton')
        for suf in BODY_SUFFIXES:
            src = pick_psa(psas, variant, [suf] + BODY_ALT.get(suf, []), False)
            if not src:
                rec['bodyAnims'][suf] = {'ok': False, 'missing': True}
                continue
            r = import_psa(body_anim_dir + '/' + variant + '_' + suf, src, body_skel, body_skm)
            rec['bodyAnims'][suf] = r
        for suf, asset_suf, cands in FACE_SUFFIXES:
            src = pick_psa(psas, variant, cands, True)
            if not src:
                rec['faceAnims'][asset_suf] = {'ok': False, 'missing': True}
                continue
            r = import_psa(face_anim_dir + '/' + variant + '_' + asset_suf, src, face_skel, face_skm)
            rec['faceAnims'][asset_suf] = r
        rec['psaCount'] = len(psas)
        rec['ok'] = not rec['errors']
    except Exception:
        rec['errors'].append(traceback.format_exc())
        rec['ok'] = False
    return rec


def main():
    if not os.path.isdir(EVID):
        os.makedirs(EVID)
    prev = os.path.join(EVID, 'import_report.json')
    if FILTER and os.path.exists(prev):
        try:
            old = json.load(open(prev, encoding='utf-8'))
            REPORT['skins'].update(old.get('skins', {}))
        except Exception:
            pass
    for girl, skin_id, variant, name, full in SKINS:
        if FILTER and variant not in FILTER:
            continue
        log('START %s %s %s' % (girl, skin_id, variant))
        rec = import_variant(girl, skin_id, variant, name, full)
        REPORT['skins'][variant] = rec
        ok_body = sum(1 for v in rec.get('bodyAnims', {}).values() if v.get('ok'))
        ok_face = sum(1 for v in rec.get('faceAnims', {}).values() if v.get('ok'))
        log('DONE %s ok=%s bodyAnims=%d faceAnims=%d mats=%d tex=%d errors=%s' % (
            variant, rec.get('ok'), ok_body, ok_face, len(rec.get('materials', {})), len(rec.get('textures', {})), len(rec.get('errors', []))))
        if not rec.get('ok'):
            REPORT['errors'].append('%s: %s' % (variant, '; '.join(str(e).splitlines()[-1] for e in rec['errors'])))
    REPORT['ok'] = not REPORT['errors']
    log('ALL DONE ok=%s skins=%d errors=%d' % (REPORT['ok'], len(REPORT['skins']), len(REPORT['errors'])))


try:
    main()
except Exception:
    REPORT['errors'].append(traceback.format_exc())
finally:
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S')
    if not os.path.isdir(EVID):
        os.makedirs(EVID)
    with open(os.path.join(EVID, 'import_report.json'), 'w', encoding='utf-8') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=2)
    pry = os.environ.get('CBJQ_PY_REPORT')
    if pry:
        with open(pry, 'w', encoding='utf-8') as f:
            json.dump({'ok': REPORT['ok'], 'errors': REPORT['errors'][:20]}, f, ensure_ascii=False, indent=2)
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
