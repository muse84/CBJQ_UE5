import json
import os
import unreal

EVID = os.path.join(os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5'), 'Evidence', 'team3_rig')
MEL = unreal.MaterialEditingLibrary
REPORT = {'ok': False, 'errors': [], 'warnings': [], 'fixed': [], 'skipped': []}

PBR = '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevUpgradePBR'
SKIN = '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevSkin'
SHADOW = '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevEyeShadow'
WHITE_LIN = '/Game/CBJQ/Generated/Materials/Defaults/T_CBJQ_White_Linear'

pbr = unreal.load_asset(PBR)
skin = unreal.load_asset(SKIN)
shadow = unreal.load_asset(SHADOW)
white_lin = unreal.load_asset(WHITE_LIN)
if not all([pbr, skin, shadow]):
    REPORT['errors'].append('DSH parent material missing')
    raise SystemExit(1)


def get_tex(mi, names):
    for n in names:
        try:
            v = MEL.get_material_instance_texture_parameter_value(mi, n)
        except Exception:
            v = None
        if v is not None:
            return v
    return None


def set_tex(mi, name, tex):
    if tex is None:
        return
    try:
        MEL.set_material_instance_texture_parameter_value(mi, name, tex)
    except Exception as exc:
        REPORT['warnings'].append('%s set_tex %s: %s' % (mi.get_name(), name, exc))


ar = unreal.AssetRegistryHelpers.get_asset_registry()
assets = ar.get_assets_by_path('/Game/CBJQ/Operators/Materials', recursive=False)
for ad in assets:
    name = str(ad.asset_name)
    if not (name.startswith('MI_girl002_') or name.startswith('MI_girl007_')):
        continue
    mi = unreal.load_asset('/Game/CBJQ/Operators/Materials/' + name)
    if mi is None or not isinstance(mi, unreal.MaterialInstanceConstant):
        REPORT['skipped'].append(name)
        continue
    # read the team3-exported values before re-parenting
    diffuse = get_tex(mi, ['DiffuseColor', 'BaseColor', 'DiffuseTex'])
    normal = get_tex(mi, ['NormalMap', 'NormalTex'])
    try:
        specular = float(MEL.get_material_instance_scalar_parameter_value(mi, 'Specular'))
    except Exception:
        specular = 0.5
    row = {'name': name, 'oldParent': str(mi.get_editor_property('parent').get_path_name()), 'diffuse': str(diffuse.get_path_name()) if diffuse else None, 'normal': str(normal.get_path_name()) if normal else None}

    is_face = '_face01_' in name
    is_eye_shadow = '_eye01_shadow_' in name
    try:
        if is_face:
            new_parent = skin
            MEL.set_material_instance_parent(mi, skin)
            set_tex(mi, 'DiffuseTex', diffuse)
            set_tex(mi, 'SubsurfaceTex', diffuse)
            set_tex(mi, 'NormalTex', normal)
            set_tex(mi, 'RoughnessTex', white_lin)
            for k, v in (('SubsurfaceStrength', 0.32), ('RoughnessScale', 1.0), ('NormalStrength', 1.0),
                         ('Metallic', 0.0), ('Specular', max(0.25, specular)), ('RimStrength', 0.03)):
                MEL.set_material_instance_scalar_parameter_value(mi, k, v)
            row['family'] = 'skin'
        elif is_eye_shadow:
            new_parent = shadow
            MEL.set_material_instance_parent(mi, shadow)
            set_tex(mi, 'ShadowTex', diffuse)
            row['family'] = 'eyes_dhadow'
        else:
            new_parent = pbr
            MEL.set_material_instance_parent(mi, pbr)
            set_tex(mi, 'DiffuseTex', diffuse)
            set_tex(mi, 'NormalTex', normal)
            if '_hair' in name:
                rough = 0.46
            elif '_eye01_' in name:
                rough = 0.35
            else:
                rough = 0.55
            MEL.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
            row['family'] = 'pbr'
        MEL.update_material_instance(mi)
        saved = unreal.EditorAssetLibrary.save_loaded_asset(mi)
        row['newParent'] = new_parent.get_path_name()
        row['saved'] = bool(saved)
        REPORT['fixed'].append(row)
    except Exception as exc:
        REPORT['errors'].append('%s: %s' % (name, exc))

REPORT['ok'] = not REPORT['errors']
os.makedirs(EVID, exist_ok=True)
payload = json.dumps(REPORT, ensure_ascii=False, indent=2)
with open(os.path.join(EVID, 'material_fix.json'), 'w', encoding='utf-8') as f:
    f.write(payload)
if os.environ.get('CBJQ_PY_REPORT'):
    os.makedirs(os.path.dirname(os.environ['CBJQ_PY_REPORT']), exist_ok=True)
    with open(os.environ['CBJQ_PY_REPORT'], 'w', encoding='utf-8') as f:
        f.write(payload)
