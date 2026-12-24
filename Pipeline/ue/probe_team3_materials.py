import json
import os
import unreal

EVID = os.path.join(os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5'), 'Evidence', 'team3_rig')
report = {'ok': False, 'errors': [], 'materials': {}, 'assets': {}}


def try_path(x):
    try:
        return x.get_path_name() if x else None
    except Exception:
        return str(x)


def inspect(mi_path, params):
    row = {'path': mi_path}
    mi = unreal.load_asset(mi_path)
    row['loaded'] = mi is not None
    if mi:
        row['class'] = mi.get_class().get_name()
        row['parent'] = try_path(mi.get_editor_property('parent'))
        row['parentLoads'] = try_path(unreal.load_asset(row['parent'])) if row['parent'] else None
        for p in params:
            try:
                v = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi, p)
                row.setdefault('textures', {})[p] = try_path(v)
            except Exception as exc:
                row.setdefault('textures', {})[p] = 'ERR:' + str(exc)
    report['materials'][mi_path.rsplit('/', 1)[-1]] = row


for p in (
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_body00_inst',
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradePBR_girl001_hair01_inst',
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_face01_inst',
    '/Game/Girl001/ColorLookdev/Materials/MI_UpgradeFace_girl001_eye01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_body00_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_hair01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_body01_metal_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_face01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_eye01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl007_eye01_shadow_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl002_body00_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl002_hair01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl002_face01_inst',
    '/Game/CBJQ/Operators/Materials/MI_girl002_eye01_inst',
):
    inspect(p, ['DiffuseColor', 'NormalMap', 'Ramp', 'Ramp_skin', 'Ramp_equip', 'LightingCurves', 'SkinMap', 'Light_Curve'])

for p in (
    '/Game/CBJQ/Operators/Textures/girl007_body00_d',
    '/Game/CBJQ/Operators/Textures/Ramp_skin',
    '/Game/CBJQ/Operators/Textures/girl001_face01_d',
    '/Game/Characters/Girl/girl007/girl007_body00_d',
    '/Game/Materials/Character/character_skin_mat',
    '/Game/Materials/Character/character_main_mat',
    '/Game/Materials/Character/character_hair_mat',
    '/Game/Materials/Character/Ramp/Ramp_skin',
    '/Game/Materials/Character/Texture/Light_Curve',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevUpgradePBR',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevSkin',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevEyeShadow',
    '/Game/Girl001/ColorLookdev/Materials/M_GirlLookdevLitDiffuse',
):
    a = unreal.load_asset(p)
    report['assets'][p] = {
        'loaded': a is not None,
        'class': a.get_class().get_name() if a else None,
        'usedSkel': bool(a.get_editor_property('used_with_skeletal_mesh')) if a and isinstance(a, unreal.Material) else None,
    }
    if a and isinstance(a, unreal.Material):
        try:
            report['assets'][p]['expressions'] = int(unreal.MaterialEditingLibrary.get_num_material_expressions(a))
        except Exception as exc:
            report['assets'][p]['expressions'] = 'ERR:' + str(exc)

report['ok'] = not report['errors']
os.makedirs(EVID, exist_ok=True)
payload = json.dumps(report, ensure_ascii=False, indent=2)
with open(os.path.join(EVID, 'material_probe.json'), 'w', encoding='utf-8') as f:
    f.write(payload)
if os.environ.get('CBJQ_PY_REPORT'):
    os.makedirs(os.path.dirname(os.environ['CBJQ_PY_REPORT']), exist_ok=True)
    with open(os.environ['CBJQ_PY_REPORT'], 'w', encoding='utf-8') as f:
        f.write(payload)
