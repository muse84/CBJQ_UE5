"""UE-internal formal import for girl001/girl002/girl007 (run inside UnrealEditor-Cmd)."""
import json
import os
import re
import traceback
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()

PLAN_PATH = r'G:\CBJQ_UE5\Generated\import_plan\team3_plan.json'
EVID_DIR = r'G:\CBJQ_UE5\Evidence\team3_import'
STAGING_ROOT = '/Game/CBJQ/Operators/_Staging'
PROBE_DIR = '/Game/CBJQ/Generated/_ProbeImport'

plan = json.load(open(PLAN_PATH, encoding='utf-8'))
report = {
    'ok': False, 'errors': [], 'unmappedSummary': {}, 'groups': {},
    'texturesImported': 0, 'materialsCreated': 0, 'materialDetails': {},
    'warnings': [], 'unmappedNote': 'unsupported source custom parameters recorded per material in plan/materialDetails',
}

extra_reports = [
    os.path.join(EVID_DIR, 'report.json'),
    os.path.join(EVID_DIR, 'team3_import_result.json'),
]


def write_reports():
    os.makedirs(EVID_DIR, exist_ok=True)
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    targets = []
    if os.environ.get('CBJQ_PY_REPORT'):
        targets.append(os.environ['CBJQ_PY_REPORT'])
    targets.extend(extra_reports)
    for p in targets:
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(payload)
        except Exception:
            pass


def pkg_path(obj):
    return obj.get_path_name().split('.')[0]


def load_obj(p):
    o = unreal.load_asset(p)
    if o is None and '.' in p.rsplit('/', 1)[-1]:
        o = unreal.load_asset(p.split('.')[0])
    return o


def save_asset_obj(obj, path=None):
    p = path or pkg_path(obj)
    try:
        return bool(eal.save_loaded_asset(obj, False))
    except Exception:
        try:
            return bool(eal.save_asset(p, False))
        except Exception:
            return False


def import_glb(src, dest_dir, dest_name):
    before = set(str(x) for x in eal.list_assets(dest_dir, recursive=True, include_folder=False))
    task = unreal.AssetImportTask()
    task.filename = src
    task.destination_path = dest_dir
    task.destination_name = dest_name
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = True
    task.save = True
    task.factory = None
    task.options = None
    at.import_asset_tasks([task])
    paths = list(task.get_editor_property('imported_object_paths') or [])
    after = set(str(x) for x in eal.list_assets(dest_dir, recursive=True, include_folder=False))
    cand = paths + sorted(after - before)
    objs, seen = [], set()
    for p in cand:
        o = load_obj(str(p))
        if o is not None and o.get_path_name() not in seen:
            seen.add(o.get_path_name())
            objs.append(o)
    return objs, [str(x) for x in paths]


def move_asset(obj, new_pkg_path):
    old_p = pkg_path(obj)
    if old_p == new_pkg_path:
        save_asset_obj(obj, new_pkg_path)
        return eal.load_asset(new_pkg_path) or obj
    if eal.does_asset_exist(new_pkg_path):
        eal.delete_asset(new_pkg_path)
    ok = eal.rename_asset(old_p, new_pkg_path)
    if not ok:
        eal.delete_asset(new_pkg_path)
        ok = eal.rename_asset(old_p, new_pkg_path)
    if not ok:
        raise RuntimeError('rename_asset failed: %s -> %s' % (old_p, new_pkg_path))
    loaded = eal.load_asset(new_pkg_path)
    if loaded is None:
        raise RuntimeError('reload after rename failed: ' + new_pkg_path)
    save_asset_obj(loaded, new_pkg_path)
    return loaded


def bind_skm_materials(skm, slot_plans):
    mats = list(skm.get_editor_property('materials') or [])
    ue_names = [str(m.get_editor_property('material_slot_name')) for m in mats]
    plan_by_slot = {s['slot_name']: s for s in slot_plans}
    info = {'ueSlotNames': ue_names, 'plannedSlotNames': [s['slot_name'] for s in slot_plans],
            'bindings': [], 'method': 'slot_name', 'boundCount': 0, 'noneSlots': []}
    matched_idx = set()
    if len(mats) == len(slot_plans) and sum(1 for n in ue_names if n in plan_by_slot) == 0:
        pairs = [(i, i) for i in range(len(mats))]
        info['method'] = 'index_order'
    else:
        pairs = []
        used_plan = set()
        for i, n in enumerate(ue_names):
            if n in plan_by_slot:
                pairs.append((i, n))
                used_plan.add(n)
        remaining_m = [i for i in range(len(mats)) if i not in [p[0] for p in pairs]]
        remaining_p = [s['slot_name'] for s in slot_plans if s['slot_name'] not in used_plan]
        if remaining_m and len(remaining_m) == len(remaining_p):
            for i, sn in zip(remaining_m, remaining_p):
                pairs.append((i, sn))
            if remaining_m:
                info['method'] = 'slot_name_plus_index'
        elif remaining_m or remaining_p:
            raise RuntimeError('Unmatched material slots: ue=%s plan=%s' % (ue_names, list(plan_by_slot)))
    # resolve MI from provided slot_plans list by slot name
    p_by_sn = {s['slot_name']: s for s in slot_plans}
    for mi_idx, sn in pairs:
        mp = p_by_sn[sn]['miUePath']
        mi_obj = eal.load_asset(mp)
        if mi_obj is None:
            raise RuntimeError('MI not loadable: ' + mp)
        mats[mi_idx].set_editor_property('material_interface', mi_obj)
        matched_idx.add(mi_idx)
        info['bindings'].append({'ueIndex': mi_idx, 'ueSlot': ue_names[mi_idx], 'sourceSlot': sn, 'mi': mp})
    skm.set_editor_property('materials', mats)
    rb = list(skm.get_editor_property('materials') or [])
    info['boundCount'] = sum(1 for m in rb if m.get_editor_property('material_interface') is not None)
    for i, m in enumerate(rb):
        if m.get_editor_property('material_interface') is None:
            info['noneSlots'].append(i)
    info['unmatchedUeIndices'] = sorted(set(range(len(mats))) - matched_idx)
    return info


try:
    # Clean rebuild of our managed /Game/CBJQ/Operators scope only (never touch master materials).
    try:
        eal.delete_directory('/Game/CBJQ/Operators')
    except Exception:
        pass
    ops_disk = r'G:\CBJQ_UE5\CBJQ\Content\CBJQ\Operators'
    if os.path.isdir(ops_disk):
        import shutil
        shutil.rmtree(ops_disk, ignore_errors=True)
    slot_plans_map = None
    # 1) Textures
    tex_path_by_uepath = {}
    for t in plan['textures']:
        objs, raw_paths = import_glb(t['png'], plan['textureDest'], t['assetName'])
        texs = [o for o in objs if isinstance(o, unreal.Texture2D)]
        if not texs:
            raise RuntimeError('Texture import produced no Texture2D for ' + t['png'])
        tpkg = pkg_path(texs[0])
        tex = eal.load_asset(tpkg)
        tex.set_editor_property('srgb', bool(t['srgb']))
        cs = getattr(unreal.TextureCompressionSettings, t['compression'], None)
        if cs is not None:
            tex.set_editor_property('compression_settings', cs)
        try:
            tex.update_resource()
        except Exception:
            pass
        save_asset_obj(tex, tpkg)
        tex_path_by_uepath[t['uePath']] = tpkg
        report['texturesImported'] += 1
    report['textureRealPaths'] = tex_path_by_uepath

    # 2) Material instances (deduped already by plan)
    report['unmappedSummary'] = {}
    for mplan in plan['materials']:
        master = eal.load_asset(mplan['masterPath'])
        if master is None:
            raise RuntimeError('Master material missing: ' + mplan['masterPath'])
        mi_path = mplan['uePath']
        mi = eal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else None
        if mi is None:
            factory = unreal.MaterialInstanceConstantFactoryNew() if hasattr(unreal, 'MaterialInstanceConstantFactoryNew') else unreal.MaterialFactoryNew()
            mi = at.create_asset(mplan['assetName'], plan['materialDest'], unreal.MaterialInstanceConstant, factory)
        mel.set_material_instance_parent(mi, master)
        failures = []
        for pname, tinfo in mplan['textures'].items():
            tex = eal.load_asset(tex_path_by_uepath.get(tinfo['path']) or tinfo['path'])
            ok = mel.set_material_instance_texture_parameter_value(mi, pname, tex)
            rb = mel.get_material_instance_texture_parameter_value(mi, pname)
            if not ok or rb is None or pkg_path(rb) != pkg_path(tex):
                failures.append({'param': pname, 'kind': 'texture', 'setOk': bool(ok)})
        for pname, val in mplan['scalars'].items():
            ok = mel.set_material_instance_scalar_parameter_value(mi, pname, float(val))
            rb = mel.get_material_instance_scalar_parameter_value(mi, pname)
            if not ok or abs(float(rb) - float(val)) > 1e-4:
                failures.append({'param': pname, 'kind': 'scalar', 'setOk': bool(ok), 'readback': float(rb) if rb is not None else None})
        for pname, rgba in mplan['vectors'].items():
            col = unreal.LinearColor(float(rgba[0]), float(rgba[1]), float(rgba[2]), float(rgba[3]))
            ok = mel.set_material_instance_vector_parameter_value(mi, pname, col)
            if not ok:
                failures.append({'param': pname, 'kind': 'vector', 'setOk': bool(ok)})
        save_asset_obj(mi, mi_path)
        report['materialsCreated'] += 1
        report['materialDetails'][mplan['instanceName']] = {
            'uePath': mi_path, 'realPath': pkg_path(mi), 'master': mplan['master'],
            'texturesSet': len(mplan['textures']), 'scalarsSet': len(mplan['scalars']), 'vectorsSet': len(mplan['vectors']),
            'unmappedCount': len(mplan['unmapped']), 'unmapped': mplan['unmapped'][:60],
            'parameterFailures': failures, 'assumptions': mplan['assumptions'],
        }
        if failures:
            report['errors'].append({'type': 'mi_parameter_failure', 'mi': mplan['instanceName'], 'failures': failures})

    # 3) Per-group meshes, weapons, animations
    for g in plan['groups']:
        gn = g['group']
        gres = {'errors': [], 'animations': {}, 'materialBinding': {}}
        report['groups'][gn] = gres
        try:
            gstage = STAGING_ROOT + '/' + gn
            # body mesh
            bobjs, _ = import_glb(g['bodyGlb'], gstage + '/body_mesh', gn + '_body_mesh')
            bskms = [o for o in bobjs if isinstance(o, unreal.SkeletalMesh)]
            if not bskms:
                raise RuntimeError('No body SkeletalMesh imported')
            bskm = move_asset(bskms[0], '/Game/CBJQ/Operators/%s/Meshes/%s_Body' % (gn, gn))
            bskel = bskm.get_editor_property('skeleton')
            if bskel is None:
                raise RuntimeError('Body skeleton is None')
            bskel_formal = move_asset(bskel, '/Game/CBJQ/Operators/%s/Meshes/%s_Body_Skeleton' % (gn, gn))
            bphys = bskm.get_editor_property('physics_asset')
            if bphys is not None and STAGING_ROOT in pkg_path(bphys):
                move_asset(bphys, '/Game/CBJQ/Operators/%s/Meshes/%s_Body_Physics' % (gn, gn))
            save_asset_obj(bskm)
            bskm = eal.load_asset(pkg_path(bskm))
            bskel = bskm.get_editor_property('skeleton')
            bslot_map = {s['slot_name']: s for s in g['bodySlots']}
            binfo = bind_skm_materials(bskm, g['bodySlots'])
            save_asset_obj(bskm)
            gres['materialBinding']['body'] = binfo

            # face mesh
            fobjs, _ = import_glb(g['faceGlb'], gstage + '/face_mesh', gn + '_face_mesh')
            fskms = [o for o in fobjs if isinstance(o, unreal.SkeletalMesh)]
            if not fskms:
                raise RuntimeError('No face SkeletalMesh imported')
            fskm = move_asset(fskms[0], '/Game/CBJQ/Operators/%s/Meshes/%s_Face' % (gn, gn))
            fskel = fskm.get_editor_property('skeleton')
            if fskel is None:
                raise RuntimeError('Face skeleton is None')
            fskel_formal = move_asset(fskel, '/Game/CBJQ/Operators/%s/Meshes/%s_Face_Skeleton' % (gn, gn))
            fphys = fskm.get_editor_property('physics_asset')
            if fphys is not None and STAGING_ROOT in pkg_path(fphys):
                move_asset(fphys, '/Game/CBJQ/Operators/%s/Meshes/%s_Face_Physics' % (gn, gn))
            save_asset_obj(fskm)
            fskm = eal.load_asset(pkg_path(fskm))
            fskel = fskm.get_editor_property('skeleton')
            finfo = bind_skm_materials(fskm, g['faceSlots'])
            save_asset_obj(fskm)
            gres['materialBinding']['face'] = finfo

            # weapon
            wobjs, _ = import_glb(g['weaponGlb'], gstage + '/weapon', gn + '_weapon_sm')
            sms = [o for o in wobjs if isinstance(o, unreal.StaticMesh)]
            if not sms:
                raise RuntimeError('No weapon StaticMesh imported')
            wsm = move_asset(sms[0], '/Game/CBJQ/Operators/%s/Weapons/SM_%s_Weapon' % (gn, gn))
            wp_mi = eal.load_asset(g['weaponMaterialPath'])
            smats = list(wsm.get_editor_property('static_materials') or [])
            for sm in smats:
                sm.set_editor_property('material_interface', wp_mi)
            wsm.set_editor_property('static_materials', smats)
            save_asset_obj(wsm, pkg_path(wsm))
            wsm = eal.load_asset(pkg_path(wsm))
            wmat_ok = all(m.get_editor_property('material_interface') is not None for m in wsm.get_editor_property('static_materials'))

            gres.update({
                'bodyMesh': pkg_path(bskm), 'bodySkeleton': pkg_path(bskel),
                'faceMesh': pkg_path(fskm), 'faceSkeleton': pkg_path(fskel),
                'weaponStaticMesh': pkg_path(wsm),
                'skeletonsDistinct': pkg_path(bskel) != pkg_path(fskel),
                'weaponMaterialBound': bool(wmat_ok),
            })

            # animations
            def do_anims(kind, glb_file, dest_name, clips, canonical_skel_pkg, sub):
                # FBX round-trip: temp GLB AnimSequence -> UE FBX export -> FbxFactory import with canonical Skeleton.
                aobjs, raw_paths = import_glb(glb_file, gstage + '/' + kind, dest_name)
                seqs = [o for o in aobjs if isinstance(o, unreal.AnimSequence)]
                by_name = {}
                for s in seqs:
                    by_name.setdefault(s.get_name(), []).append(s)
                used = set()
                assigned = []
                for c in clips:
                    cn = c['clip_name']
                    pick = None
                    for nm in [dest_name + cn, cn]:
                        for cand in by_name.get(nm, []):
                            if cand.get_path_name() not in used:
                                pick = cand
                                break
                        if pick is not None:
                            break
                    if pick is None:
                        for cand in seqs:
                            if cand.get_path_name() not in used and cand.get_name().endswith(cn):
                                pick = cand
                                break
                    if pick is None:
                        raise RuntimeError('%s clip unmatched: %s (imported names sample=%s)' % (kind, cn, [s.get_name() for s in seqs[:8]]))
                    used.add(pick.get_path_name())
                    assigned.append((c, pick.get_name(), float(pick.get_play_length())))
                unmatched_left = [s.get_name() for s in seqs if s.get_path_name() not in used]
                out_dir = '/Game/CBJQ/Operators/%s/Animations/%s' % (gn, sub)
                fbx_work = os.path.join(r'G:\CBJQ_UE5\Generated\import_plan\fbx', gn, kind)
                os.makedirs(fbx_work, exist_ok=True)
                entries = []
                all_skel_ok = True
                max_dur_delta = 0.0
                src_by_name = {s.get_name(): s for s in seqs}
                for idx, (c, src_name, src_plen) in enumerate(assigned):
                    clean_cn = re.sub(r'[^A-Za-z0-9_]', '_', c['clip_name'])
                    final_p = out_dir + '/' + clean_cn
                    src_obj = src_by_name[src_name]
                    fbx_file = os.path.join(fbx_work, 'clip_%03d.fbx' % idx)
                    if os.path.exists(fbx_file):
                        os.remove(fbx_file)
                    et = unreal.AssetExportTask()
                    et.object = src_obj
                    et.filename = fbx_file
                    et.automated = True
                    et.prompt = False
                    et.exporter = unreal.AnimSequenceExporterFBX()
                    ok_exp = unreal.Exporter.run_asset_export_task(et)
                    if not ok_exp or not os.path.exists(fbx_file):
                        raise RuntimeError('FBX export failed for clip ' + c['clip_name'])
                    ui = unreal.FbxImportUI()
                    ui.set_editor_property('import_mesh', False)
                    ui.set_editor_property('import_animations', True)
                    ui.set_editor_property('import_materials', False)
                    ui.set_editor_property('import_textures', False)
                    csk = eal.load_asset(canonical_skel_pkg)
                    ui.set_editor_property('skeleton', csk)
                    asd = unreal.FbxAnimSequenceImportData()
                    asd.set_editor_property('snap_to_closest_frame_boundary', True)
                    asd.set_editor_property('use_default_sample_rate', False)
                    asd.set_editor_property('custom_sample_rate', 30)
                    ui.set_editor_property('anim_sequence_import_data', asd)
                    if eal.does_asset_exist(final_p):
                        eal.delete_asset(final_p)
                    it = unreal.AssetImportTask()
                    it.filename = fbx_file
                    it.destination_path = out_dir
                    it.destination_name = clean_cn
                    it.automated = True
                    it.replace_existing = True
                    it.replace_existing_settings = True
                    it.save = True
                    it.factory = unreal.FbxFactory()
                    it.options = ui
                    at.import_asset_tasks([it])
                    imported = [load_obj(str(p)) for p in (it.get_editor_property('imported_object_paths') or [])]
                    new_seqs = [o for o in imported if isinstance(o, unreal.AnimSequence)]
                    if not new_seqs and eal.does_asset_exist(final_p):
                        cand = eal.load_asset(final_p)
                        if isinstance(cand, unreal.AnimSequence):
                            new_seqs = [cand]
                    if len(new_seqs) != 1:
                        raise RuntimeError('Expected 1 AnimSequence from FBX for %s, got %d' % (c['clip_name'], len(new_seqs)))
                    seq_m = new_seqs[0]
                    if pkg_path(seq_m) != final_p:
                        seq_m = move_asset(seq_m, final_p)
                    save_asset_obj(seq_m, final_p)
                    seq_m = eal.load_asset(final_p)
                    rb_skel2 = seq_m.get_editor_property('skeleton')
                    skel_ok2 = rb_skel2 is not None and pkg_path(rb_skel2) == canonical_skel_pkg
                    all_skel_ok = all_skel_ok and skel_ok2
                    plen = float(seq_m.get_play_length())
                    dur_delta = abs(plen - float(c['duration_s'])) if c.get('duration_s') is not None else None
                    if dur_delta is not None:
                        max_dur_delta = max(max_dur_delta, dur_delta)
                    entries.append({'clip': c['clip_name'], 'assetName': seq_m.get_name(), 'path': pkg_path(seq_m),
                                    'skeleton': pkg_path(rb_skel2) if rb_skel2 else None, 'skeletonOk': skel_ok2,
                                    'srcPlayLength': src_plen, 'playLength': plen, 'durationDelta': dur_delta,
                                    'durationOk': (dur_delta is None or dur_delta < 0.08)})
                bad_dur = [e['clip'] for e in entries if not e['durationOk']]
                return {
                    'importedRawCount': len(seqs), 'unmatchedLeftovers': unmatched_left,
                    'expected': len(clips), 'imported': len(entries), 'entries': entries,
                    'allCanonicalSkeleton': all_skel_ok and canonical_skel_pkg in set(e['skeleton'] for e in entries),
                    'allPlayLengthPositive': all(e['playLength'] > 0 for e in entries),
                    'maxDurationDelta': max_dur_delta, 'durationMismatches': bad_dur,
                    'canonicalSkeleton': canonical_skel_pkg,
                }

            b_anim_res = do_anims('anim_body', g['bodyAnimGlb'], gn + '_anim_body', g['bodyClips'], pkg_path(bskel), 'Body')
            f_anim_res = do_anims('anim_face', g['faceAnimGlb'], gn + '_anim_face', g['faceClips'], pkg_path(fskel), 'Face')
            gres['animations'] = {
                'bodyImported': b_anim_res['imported'], 'bodyExpected': b_anim_res['expected'],
                'bodyAllCanonicalSkeleton': b_anim_res['allCanonicalSkeleton'],
                'bodyAllPlayLengthPositive': b_anim_res['allPlayLengthPositive'],
                'faceImported': f_anim_res['imported'], 'faceExpected': f_anim_res['expected'],
                'faceAllCanonicalSkeleton': f_anim_res['allCanonicalSkeleton'],
                'faceAllPlayLengthPositive': f_anim_res['allPlayLengthPositive'],
                'bodyDetails': b_anim_res, 'faceDetails': f_anim_res,
            }
            gres['maxDurationDelta'] = max(b_anim_res['maxDurationDelta'], f_anim_res['maxDurationDelta'])

            # Pose sampling on canonical meshes
            pose = {'attempted': True, 'sampled': False, 'maxBoneDelta': 0.0, 'perAnim': [], 'note': ''}
            actor = None
            try:
                actor = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, -50000), unreal.Rotator(0, 0, 0))
                comp = actor.get_editor_property('skeletal_mesh_component')
                for label, skm_obj, detail, count in (('body', bskm, b_anim_res, 3), ('face', fskm, f_anim_res, 2)):
                    if hasattr(comp, 'set_skeletal_mesh_asset'):
                        comp.set_skeletal_mesh_asset(skm_obj)
                    else:
                        comp.set_skeletal_mesh(skm_obj)
                    for e in detail['entries'][:count]:
                        seq = eal.load_asset(e['path'])
                        comp.play_animation(seq, False)
                        pose['compPoseMethods'] = sorted(m for m in dir(comp) if any(w in m.lower() for w in ('refresh', 'pose', 'position', 'tick', 'update')) and not m.startswith('_'))
                        bone_names = []
                        nb = comp.get_num_bones()
                        for bi in range(0, nb, max(1, nb // 40)):
                            bone_names.append(str(comp.get_bone_name(bi)))
                        snaps = []
                        for frac in (0.13, 0.47):
                            t = float(seq.get_play_length()) * frac
                            comp.set_position(t, False)
                            for rm in ('refresh_bone_transforms', 'refresh_pose'):
                                if hasattr(comp, rm):
                                    try:
                                        getattr(comp, rm)()
                                    except Exception:
                                        pass
                            cur = {}
                            for bn in bone_names:
                                tr = comp.get_socket_transform(bn, unreal.RelativeTransformSpace.RTS_COMPONENT)
                                tr = tr.translation
                                cur[bn] = (tr.x, tr.y, tr.z)
                            snaps.append(cur)
                        md = 0.0
                        for bn, v0 in snaps[0].items():
                            v1 = snaps[1].get(bn, v0)
                            d = ((v1[0]-v0[0])**2 + (v1[1]-v0[1])**2 + (v1[2]-v0[2])**2) ** 0.5
                            md = max(md, d)
                        pose['perAnim'].append({'kind': label, 'clip': e['clip'], 'maxBoneTranslationDeltaCm': round(md, 5)})
                        pose['maxBoneDelta'] = max(pose['maxBoneDelta'], md)
                pose['sampled'] = True
                if pose['maxBoneDelta'] <= 1e-4:
                    pose['note'] = 'Sampled transforms but delta <= 1e-4; editor component pose evaluation may require scene tick'
            except Exception as ex:
                pose['note'] = 'Bone transform time sampling unavailable in this UE python context: %s; verified AnimSequence non-empty, play_length>0 and canonical Skeleton references' % str(ex)
            finally:
                if actor is not None:
                    try:
                        unreal.EditorLevelLibrary.destroy_actor(actor)
                    except Exception:
                        pass
            gres['poseSampling'] = pose

            # group pass/fail logic
            gres['checks'] = {
                'pathsExist': all(eal.does_asset_exist(gres[k]) for k in ('bodyMesh', 'bodySkeleton', 'faceMesh', 'faceSkeleton', 'weaponStaticMesh')),
                'skeletonsDistinct': gres['skeletonsDistinct'],
                'bodySlotsBound': binfo['boundCount'] > 0 and not binfo['noneSlots'],
                'faceSlotsBound': finfo['boundCount'] > 0 and not finfo['noneSlots'],
                'bodyAnimOk': (b_anim_res['imported'] == b_anim_res['expected'] and b_anim_res['allCanonicalSkeleton'] and b_anim_res['allPlayLengthPositive'] and not b_anim_res['durationMismatches'] and not b_anim_res['unmatchedLeftovers']),
                'faceAnimOk': (f_anim_res['imported'] == f_anim_res['expected'] and f_anim_res['allCanonicalSkeleton'] and f_anim_res['allPlayLengthPositive'] and not f_anim_res['durationMismatches'] and not f_anim_res['unmatchedLeftovers']),
                'weaponMatOk': wmat_ok,
            }
            gres['ok'] = all(gres['checks'].values())
            if not gres['ok']:
                report['errors'].append({'group': gn, 'failedChecks': [k for k, v in gres['checks'].items() if not v]})
        except Exception:
            gres['errors'].append(traceback.format_exc())
            report['errors'].append({'group': gn, 'exception': traceback.format_exc()})

    # 4) Cleanup staging and probe folder
    for dpath, key in ((STAGING_ROOT, 'stagingDirectoryStillExists'), (PROBE_DIR, 'probeDirectoryStillExists')):
        try:
            if eal.does_directory_exist(dpath) or eal.list_assets(dpath, recursive=True, include_folder=False):
                eal.delete_directory(dpath)
        except Exception:
            report['warnings'].append('delete_directory warning for %s: %s' % (dpath, traceback.format_exc()))
        report[key] = bool(eal.does_directory_exist(dpath))
    report['stagingDiskPath'] = r'G:\CBJQ_UE5\CBJQ\Content\CBJQ\Operators\_Staging'
    report['stagingDiskExists'] = os.path.exists(report['stagingDiskPath'])
    fbx_root = r'G:\CBJQ_UE5\Generated\import_plan\fbx'
    try:
        import shutil
        if os.path.isdir(fbx_root):
            shutil.rmtree(fbx_root, ignore_errors=True)
    except Exception:
        pass
    report['probeDiskExists'] = os.path.exists(r'G:\CBJQ_UE5\CBJQ\Content\CBJQ\Generated\_ProbeImport')
    # Final reload check of formal meshes
    report['finalReloadOk'] = True
    for gn, gres in report['groups'].items():
        for k in ('bodyMesh', 'bodySkeleton', 'faceMesh', 'faceSkeleton', 'weaponStaticMesh'):
            o = eal.load_asset(gres.get(k, ''))
            if o is None:
                report['finalReloadOk'] = False
                report['errors'].append({'finalReloadFailed': gn + ':' + k})
    if report['probeDirectoryStillExists']:
        report['errors'].append('ProbeImport directory still exists after delete_directory')
    report['ok'] = (not report['errors']) and len(report['groups']) == 3 and all(g.get('ok') for g in report['groups'].values()) and report['finalReloadOk']
except Exception:
    report['errors'].append({'fatal': traceback.format_exc()})
finally:
    write_reports()
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
