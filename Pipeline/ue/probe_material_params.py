import json
import os
import unreal

EVID = os.path.join(os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5'), 'Evidence', 'team3_rig')
MEL = unreal.MaterialEditingLibrary
out = {'ok': False, 'errors': [], 'mats': {}, 'mis': {}}


def pn(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def dump_mat(p):
    a = unreal.load_asset(p)
    row = {'loaded': a is not None}
    if a:
        row['textures'] = [str(x) for x in MEL.get_texture_parameter_names(a)]
        row['scalars'] = [str(x) for x in MEL.get_scalar_parameter_names(a)]
        row['vectors'] = [str(x) for x in MEL.get_vector_parameter_names(a)]
        row['usedSkel'] = bool(a.get_editor_property('used_with_skeletal_mesh'))
    out['mats'][p] = row


def dump_mi(p):
    a = unreal.load_asset(p)
    row = {'loaded': a is not None}
    if a:
        row['parent'] = pn(a.get_editor_property('parent'))
        row['textures'] = {}
        for n in MEL.get_texture_parameter_names(a):
            try:
                row['textures'][str(n)] = pn(MEL.get_material_instance_texture_parameter_value(a, n))
            except Exception as exc:
                row['textures'][str(n)] = 'ERR:' + str(exc)
        row['scalars'] = {}
        for n in MEL.get_scalar_parameter_names(a):
            try:
                row['scalars'][str(n)] = float(MEL.get_material_instance_scalar_parameter_value(a, n))
            except Exception as exc:
                row['scalars'][str(n)] = 'ERR:' + str(exc)
        row['vectors'] = {}
        for n in MEL.get_vector_parameter_names(a):
            try:
                row['vectors'][str(n)] = str(MEL.get_material_instance_vector_parameter_value(a, n))
            except Exception as exc:
                row['vectors'][str(n)] = 'ERR:' + str(exc)
    out['mis'][p] = row


for p in (
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevUpgradePBR',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevSkin',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevEyeShadow',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevLitDiffuse',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Character',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Hair',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Skin',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_Eye',
    '/Game/CBJQ/Generated/Materials/M_CBJQ_FaceDecal',
):
    dump_mat(p)

for p in (
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_body00_inst',
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_hair01_inst',
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_face01_inst',
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_eye01_inst',
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_eye01_shadow_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_body00_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_hair01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_face01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_eye01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_eye01_shadow_inst',
):
    dump_mi(p)

out['ok'] = not out['errors']
os.makedirs(EVID, exist_ok=True)
payload = json.dumps(out, ensure_ascii=False, indent=2)
with open(os.path.join(EVID, 'material_params.json'), 'w', encoding='utf-8') as f:
    f.write(payload)
if os.environ.get('CBJQ_PY_REPORT'):
    with open(os.environ['CBJQ_PY_REPORT'], 'w', encoding='utf-8') as f:
        f.write(payload)
