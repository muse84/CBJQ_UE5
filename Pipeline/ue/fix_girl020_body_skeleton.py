"""Repair: /Game/CBJQ/Operators/girl020/Meshes/girl020_Body lost its Skeleton reference
(skeleton property == None), so single-node PlayAnimation() was a no-op for the girl020 base
outfit (LogAnimation: "has no skeleton"). This re-links the existing girl020_Body_Skeleton asset
without re-importing any mesh/skeleton/texture. Repeatable; no-op when already linked.
Env CBJQ_SKILL_ROLLBACK=1 only reports (does not save)."""
import unreal, json, os

WORK = os.environ.get('CBJQ_WORK_ROOT', r'G:\CBJQ_UE5')
ROOT = os.path.join(WORK, 'Evidence', 'm6', 'skill_anim', 'fix_girl020_skeleton_report.json')
RAW = os.environ.get('CBJQ_PY_REPORT', '')

MESH_PATH = '/Game/CBJQ/Operators/girl020/Meshes/girl020_Body'
SKEL_PATH = '/Game/CBJQ/Operators/girl020/Meshes/girl020_Body_Skeleton'

rep = {'ok': False, 'errors': [], 'warnings': [], 'mesh': MESH_PATH, 'skeleton': SKEL_PATH}


def write_report():
    for p in [ROOT, RAW]:
        if not p:
            continue
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(rep, f, indent=1)
        except Exception as e:
            rep['warnings'].append('report_write:%s:%s' % (p, e))


try:
    if os.environ.get('CBJQ_SKILL_ROLLBACK') == '1':
        rep['ok'] = True
        rep['skipped'] = 'rollback'
        write_report()
        unreal.SystemLibrary.quit_editor()
        raise SystemExit(0)

    mesh = unreal.load_asset(MESH_PATH)
    skel = unreal.load_asset(SKEL_PATH)
    if not mesh or not skel:
        raise RuntimeError('mesh_or_skeleton_missing mesh=%s skel=%s' % (mesh, skel))
    before = mesh.get_editor_property('skeleton')
    rep['before'] = before.get_path_name() if before else None
    if before is None:
        # SkeletalMesh.skeleton is read-only from Python; call the C++ BlueprintCallable helper.
        linked = unreal.CBJQSkillAnimRepairLibrary.link_mesh_skeleton(mesh, skel)
        if not linked:
            raise RuntimeError('link_mesh_skeleton_returned_false')
        saved = False
        try:
            saved = bool(unreal.EditorLoadingAndSavingUtils.save_packages([mesh.get_outermost()], False))
        except Exception as e:
            rep['warnings'].append('save_packages:%s' % e)
        if not saved:
            try:
                saved = bool(unreal.EditorLoadingAndSavingUtils.save_loaded_asset(mesh, False))
            except Exception as e:
                rep['warnings'].append('save_loaded_asset:%s' % e)
        rep['saved'] = saved
        if not saved:
            raise RuntimeError('save_failed')
        reloaded = unreal.load_asset(MESH_PATH)
        after = reloaded.get_editor_property('skeleton') if reloaded else None
        rep['after'] = after.get_path_name() if after else None
        rep['changed'] = True
        if rep['after'] != skel.get_path_name():
            raise RuntimeError('after_mismatch after=%s' % rep['after'])
    else:
        rep['after'] = rep['before']
        rep['changed'] = False
        rep['saved'] = False
    rep['ok'] = True
except SystemExit:
    raise
except Exception as e:
    rep['errors'].append(str(e))
finally:
    write_report()
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception:
        pass
