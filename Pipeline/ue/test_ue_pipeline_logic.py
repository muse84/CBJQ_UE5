# -*- coding: utf-8 -*-
import unittest

from pipeline_logic import (
    ManifestError, MASTER_PARAMS, extract_material_values, map_material_parameters,
    merge_parent_layers, resolve_master_name, resolve_source_material_index,
    skeleton_group_key, summarize_report, texture_ref_keys,
    update_default_engine_ini, validate_manifest,
)


def valid_manifest():
    return {
        'schemaVersion': 1,
        'textures': [{'name': 'T_Skin_D', 'source': 'D.png', 'kind': 'color'}],
        'materials': [{'name': 'M_Test', 'master': 'M_CBJQ_Skin'}],
        'meshes': [],
        'animations': [],
    }


class MappingTests(unittest.TestCase):
    def test_explicit_param_map_beats_exact_and_alias(self):
        r = map_material_parameters('M_CBJQ_Skin', {'DiffuseColor': 'T.png', 'Albedo': 'A.png'},
                                    'textures', {'Albedo': 'DiffuseColor'})
        # Exact DiffuseColor wins its own slot; explicit Albedo targets DiffuseColor too.
        self.assertEqual(r['mapped']['DiffuseColor'], 'A.png')
        self.assertEqual({d['source']: d['rule'] for d in r['details']},
                         {'DiffuseColor': 'exact', 'Albedo': 'explicit'})

    def test_priority_exact_before_slot_table_before_semantic(self):
        r = map_material_parameters('M_CBJQ_Character', {'NormalMap': 'n', 'DiffuseColor': 'd'},
                                    'textures')
        rules = {d['source']: d['rule'] for d in r['details']}
        self.assertEqual(rules, {'NormalMap': 'exact', 'DiffuseColor': 'exact'})
        r2 = map_material_parameters('M_CBJQ_Hair', {'DiffuseColor': 'd'}, 'textures')
        self.assertEqual(r2['mapped'], {'BaseColor': 'd'})
        self.assertEqual(r2['details'][0]['rule'], 'slot_table')
        r3 = map_material_parameters('M_CBJQ_Skin', {'skin_base_color_custom': 's'}, 'textures')
        self.assertEqual(r3['details'][0]['rule'], 'semantic_alias')

    def test_unknown_parameter_goes_to_unmapped_not_dropped(self):
        r = map_material_parameters('M_CBJQ_Character',
                                    {'Roughness': 0.5, 'EnableComplexWetnessSwitchValue': 0.7},
                                    'scalars')
        self.assertEqual(r['mapped'], {'Roughness': 0.5})
        self.assertEqual(r['unmapped'], {'EnableComplexWetnessSwitchValue': 0.7})
        self.assertNotIn('EnableComplexWetnessSwitchValue', r['mapped'])

    def test_smoothness_scalar_converted_to_roughness(self):
        r = map_material_parameters('M_CBJQ_Character', {'Smoothness': 0.75}, 'scalars')
        self.assertAlmostEqual(r['mapped']['Roughness'], 0.25)
        self.assertEqual(r['details'][0]['transform'], '1-smoothness')

    def test_smoothness_texture_maps_to_roughness_map_where_supported(self):
        r = map_material_parameters('M_CBJQ_Character', {'SmoothnessTex': 'r.png'}, 'textures')
        self.assertEqual(r['mapped'], {'RoughnessMap': 'r.png'})

    def test_subsurface_and_opacity_aliases(self):
        s = map_material_parameters('M_CBJQ_Skin', {'SSS': 0.4}, 'scalars')
        self.assertEqual(s['mapped'], {'SubsurfaceStrength': 0.4})
        f = map_material_parameters('M_CBJQ_FaceDecal', {'Alpha': 0.6}, 'scalars')
        self.assertEqual(f['mapped'], {'Opacity': 0.6})

    def test_combined_eye_master_resolves_by_layer(self):
        self.assertEqual(resolve_master_name('M_CBJQ_EyeAndFaceDecal', {'blend': 'Translucent'}),
                         'M_CBJQ_FaceDecal')
        self.assertEqual(resolve_master_name('M_CBJQ_EyeAndFaceDecal', {}), 'M_CBJQ_Eye')


class MergeAndSkeletonTests(unittest.TestCase):
    def test_parent_chain_merge_child_overrides_root(self):
        layers = [
            {'scalarParameterValues': {'Roughness': 0.2}, 'textureParameterValues': {'N': 'child_n'}},
            {'scalarParameterValues': {'Roughness': 0.9, 'Metallic': 1.0},
             'textureParameterValues': {'N': 'root_n', 'D': 'root_d'}},
        ]
        merged = merge_parent_layers(layers)
        self.assertEqual(merged['scalars'], {'Roughness': 0.2, 'Metallic': 1.0})
        self.assertEqual(merged['textures'], {'N': 'child_n', 'D': 'root_d'})
        tex, sc, vec, _ = extract_material_values({'layers': layers})
        self.assertEqual(tex['N'], 'child_n')
        self.assertEqual(sc['Roughness'], 0.2)

    def test_skeleton_hash_groups_identical_body_but_separates_face(self):
        a = {'name': 'BodyA', 'boneNames': ['root', 'pelvis'], 'skeletonKind': 'body'}
        b = {'name': 'BodyB', 'boneNames': ['root', 'pelvis'], 'skeletonKind': 'body'}
        c = {'name': 'Face', 'boneNames': ['root', 'pelvis'], 'skeletonKind': 'face44'}
        d = {'name': 'BodyD', 'boneNames': ['root', 'spine_01']}
        self.assertEqual(skeleton_group_key(a), skeleton_group_key(b))
        self.assertNotEqual(skeleton_group_key(a), skeleton_group_key(c))
        self.assertNotEqual(skeleton_group_key(a), skeleton_group_key(d))
        self.assertTrue(skeleton_group_key(c).startswith('face|'))


class ManifestAndSlotTests(unittest.TestCase):
    def test_valid_manifest_accepted(self):
        self.assertTrue(validate_manifest(valid_manifest()))

    def test_bad_schema_version_and_missing_source_rejected(self):
        m = valid_manifest()
        m['schemaVersion'] = 99
        m['textures'][0].pop('source')
        with self.assertRaises(ManifestError):
            validate_manifest(m)

    def test_bad_material_and_smi_types_rejected(self):
        m = valid_manifest()
        m['materials'] = [{'name': 'NoMaster'}]
        m['meshes'] = [{'name': 'SKM', 'source': 'a.fbx', 'slotMaterialIndexes': ['0']}]
        with self.assertRaises(ManifestError):
            validate_manifest(m)
        with self.assertRaises(ManifestError):
            validate_manifest([])

    def test_slot_material_indexes_priority_over_names(self):
        entry = {'slotMaterialIndexes': [2, 0], 'materials': ['A', 'B', 'C']}
        self.assertEqual(resolve_source_material_index('Slot_1', 0, entry, 3), 2)
        self.assertEqual(resolve_source_material_index('Slot_0', 1, entry, 3), 0)
        with self.assertRaises(ValueError):
            resolve_source_material_index('Slot_0', 5, entry, 3)

    def test_slot_fallback_name_and_trailing_index(self):
        entry = {'materials': ['MatA', 'MatB'], 'slotNames': ['MatA', 'Slot_1']}
        self.assertEqual(resolve_source_material_index('MatB', 0, entry, 2), 1)
        self.assertEqual(resolve_source_material_index('Slot_1', 0, entry, 2), 1)
        with self.assertRaises(ValueError):
            resolve_source_material_index('Slot_9', 0, entry, 2)

    def test_texture_ref_keys_include_object_and_package(self):
        keys = texture_ref_keys('/Game/Char/T_Skin_D.T_Skin_D')
        self.assertIn('/Game/Char/T_Skin_D', keys)
        self.assertIn('T_Skin_D', keys)


class IniAndReportTests(unittest.TestCase):
    def test_default_engine_ini_update_and_insert_preserves_unrelated(self):
        text = '[/Script/EngineSettings.GameMapsSettings]\nGameDefaultMap=/Game/Old.Old\nEditorStartupMap=/Game/Old.Old\nServerDefaultMap=/Game/Keep.Keep\n[/Script/Other]\nX=1\n'
        out = update_default_engine_ini(text)
        self.assertEqual(out.count('GameDefaultMap='), 1)
        self.assertIn('GameDefaultMap=/Game/Maps/L_Dev_Lookdev\n', out)
        self.assertIn('EditorStartupMap=/Game/Maps/L_Dev_Lookdev\n', out)
        self.assertIn('ServerDefaultMap=/Game/Keep.Keep', out)
        self.assertIn('X=1', out)
        out2 = update_default_engine_ini('', '/Game/Maps/L_Dev_Lookdev')
        self.assertIn('EditorStartupMap=/Game/Maps/L_Dev_Lookdev', out2)

    def test_report_ok_false_when_errors_present(self):
        rep = {'errors': [{'stage': 'x'}], 'unmapped_parameters': {'Z': 1, 'A': 3}}
        summarize_report(rep)
        self.assertFalse(rep['ok'])
        self.assertEqual(rep['unmapped_top'][0]['parameter'], 'A')
        self.assertEqual(rep['unmapped_total'], 4)
        ok_rep = summarize_report({'errors': [], 'unmapped_parameters': {}})
        self.assertTrue(ok_rep['ok'])

    def test_all_declared_master_params_have_categories(self):
        for name, spec in MASTER_PARAMS.items():
            self.assertTrue(spec['textures'] | spec['scalars'])


if __name__ == '__main__':
    unittest.main()
