"""hero_shotgun_target.py — Beat-4 Tactical Range Target Male, 9-Pellet Plate-Carrier Slam & Comedic Ballistic Ragdoll."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_shotgun_target_fx as TFX
import hero_shotgun_target_gear as TGR
import shotgun_contract as C
import studio_animation as SA
import studio_framing_qa as QA
import studio_rig_ik as RIK


def _purge_widgets() -> int:
    n = 0
    for o in list(bpy.data.objects):
        up = o.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(o, do_unlink=True); n += 1
    return n


def _slim_athletic_torso(body_obj: Any) -> None:
    if body_obj is None or body_obj.type != "MESH":
        return
    for v in body_obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        if 0.90 <= z <= 1.46 and abs(x) <= 0.23:
            wb, wc = math.exp(-(((z - 1.16) / 0.145) ** 2)), math.exp(-(((z - 1.35) / 0.095) ** 2))
            wx = max(0.0, 1.0 - (abs(x) / 0.23) ** 2)
            if y < 0.060:
                v.co.y = y + (0.036 * wb + 0.015 * wc) * wx * C.clamp((0.060 - y) / 0.18, 0.0, 1.0)
            v.co.x = x * (1.0 - 0.055 * wb - 0.020 * wc)
    body_obj.data.update()


def _force_rigify_fk_all_limbs(arm: Any) -> int:
    """Force BOTH Rigify arms AND legs to FK (`IK_FK=1.0`), stripping leg/arm IK drivers so boots fly free."""
    fixed, leg_toks = RIK.force_rigify_fk_arms(arm), ("thigh", "shin", "foot", "toe", "leg")
    for pb in arm.pose.bones:
        if any(t in pb.name.lower() for t in leg_toks):
            for k, val in (("IK_FK", 1.0), ("FK_limb_follow", 0.0), ("IK_Stretch", 0.0)):
                if k in pb.keys():
                    pb[k] = val
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in leg_toks):
                try:
                    ad.drivers.remove(drv); fixed += 1
                except Exception:  # noqa: BLE001
                    pass
    for pb in arm.pose.bones:
        if not any(t in pb.name.lower() for t in leg_toks):
            continue
        for con in pb.constraints:
            sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
            if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn):
                con.influence, con.mute = 0.0, True; fixed += 1
            elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn):
                con.influence, con.mute = 1.0, False; fixed += 1
    return fixed


def _set_rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)


def _set_loc(arm: Any, bname: str, dx: float, dy: float, dz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is not None:
        pb.location = Vector((dx, dy, dz)); pb.keyframe_insert("location", frame=f)


def _animate_comedic_ragdoll(actor_root: Any, arm: Any) -> None:
    """Animate natural startled flinch -> 9-pellet vest slam -> airborne launch -> unobstructed wide-eyed dazed flop."""
    _force_rigify_fk_all_limbs(arm)
    kfs = sorted(
        set(range(691, C.TOTAL_FRAMES + 1, 5))
        | {691, 745, 775, 795, 808, 812, 818, 820, 821, 822, 823, 824, 828, 835, 850, 862, 875, 895, 915, 924, 935, 945, 955, C.TOTAL_FRAMES}
    )
    com_local = Vector((0.0, 0.0, C.TARGET_COM_Z_LOCAL))
    prev_q: dict[str, Any] = {}

    for f in kfs:
        ff = float(f)
        st = C.target_ragdoll_state(ff)
        eul_r = Euler(st["euler_rad"], "XYZ")
        actor_root.rotation_mode, actor_root.rotation_euler = "XYZ", eul_r
        actor_root.location = Vector(st["com"]) - (eul_r.to_matrix() @ com_local)
        actor_root.keyframe_insert("location", frame=f)
        actor_root.keyframe_insert("rotation_euler", frame=f)

        startle = C.smoothstep(774.0, 804.0, ff)
        slam = C.smoothstep(808.0, 822.0, ff) * (1.0 - 0.50 * C.smoothstep(855.0, 915.0, ff))
        punch = math.exp(-(((ff - 822.0) / 1.6) ** 2))
        air = C.smoothstep(828.0, 862.0, ff) * (1.0 - C.smoothstep(906.0, 922.0, ff))
        flop = C.smoothstep(913.0, 932.0, ff)
        breath = math.sin(ff * 0.08) * (1.0 - startle)

        # Spine & chest: natural flinch twist at f=795 -> crisp 1-2f vest punch at f=822 -> mid-air arch -> propped flop
        flinch_only = startle * (1.0 - slam)
        _set_rot(arm, "torso", -3.0 * flinch_only - 2.0 * slam + 6.0 * flop, 0.0, 10.0 * flinch_only - 8.0 * flop, f)
        _set_rot(arm, "chest", -6.0 * flinch_only - 5.5 * slam - 5.0 * punch - 18.0 * air + 15.0 * flop + 1.5 * breath, 0.0, 8.0 * flinch_only - 3.0 * slam + 7.0 * air - 6.0 * flop, f)
        _set_rot(arm, "spine_fk.003", -3.5 * slam - 2.5 * punch - 9.0 * air + 10.0 * flop, 0.0, 0.0, f)

        # Head & neck: startled turn -> 4f impact whip -> lifted head turned squarely toward camera at f=935!
        slam_lag = C.smoothstep(812.0, 826.0, ff) * (1.0 - 0.45 * C.smoothstep(865.0, 915.0, ff))
        head_rx = -5.0 * startle - 16.0 * slam_lag + 4.5 * punch - 8.0 * air + 28.0 * flop
        head_ry = 14.0 * startle - 10.0 * air + 32.0 * flop
        head_rz = 8.0 * startle - 14.0 * air + 16.0 * flop
        _set_rot(arm, "neck", -4.0 * slam_lag + 20.0 * flop, 10.0 * flop, 4.0 * flop, f)
        _set_rot(arm, "head", head_rx, head_ry, head_rz, f)

        # Facial comedy: shocked gasp -> hilarious WIDE-EYED DAZED slack-jaw stare on floor (jaw <= 13.8°)
        jaw_deg = C.clamp(7.5 * startle + 6.3 * C.smoothstep(808.0, 820.0, ff) - 4.8 * flop, 0.0, 13.8)
        _set_rot(arm, "jaw_master", jaw_deg, 0.0, 0.0, f)
        lid_open = 0.0044 * startle * (1.0 - flop) + 0.0028 * flop
        brow_up = 0.0072 * C.smoothstep(778.0, 820.0, ff) * (1.0 - 0.55 * flop)
        for s in ("L", "R"):
            daze_asym = 0.0020 if (s == "L" and flop > 0.2) else (-0.0006 if flop > 0.2 else 0.0)
            _set_loc(arm, f"lid.T.{s}.002", 0.0, 0.0, lid_open + daze_asym * flop, f)
            _set_loc(arm, f"lid.B.{s}.002", 0.0, 0.0, -0.0022 * startle * (1.0 - flop) - 0.0012 * flop, f)
            for bi in ("001", "002", "003"):
                _set_loc(arm, f"brow.T.{s}.{bi}", 0.0, 0.0, brow_up + daze_asym * flop, f)
        _set_loc(arm, "lip.L", 0.0062 * startle, 0.0028 * startle, -0.0020 * startle, f)
        _set_loc(arm, "lip.R", -0.0062 * startle, 0.0028 * startle, -0.0020 * startle, f)

        # Shoulders & analytical 2-bone IK arms:
        # - f=795: natural startled flinch (bent elbows! R hand recoils up near chest/collar, L hand pulls back near hip)
        # - f=935: camera-near L arm rests cleanly DOWN & OUT near hip/dirt (ZERO face occlusion!), far R arm waves!
        _set_rot(arm, "shoulder.L", -10.0 - 14.0 * (slam + air) + 8.0 * flop, 0.0, -14.0 * (slam + air), f)
        _set_rot(arm, "shoulder.R", -10.0 - 14.0 * (slam + air) - 6.0 * flop, 0.0, 14.0 * (slam + air), f)
        bpy.context.view_layer.update()
        mw = actor_root.matrix_world

        w_l = math.sin((ff - 820.0) * 0.34)
        w_r = math.cos((ff - 820.0) * 0.30)
        wave_r = math.sin((ff - 920.0) * 0.36) * C.smoothstep(918.0, 926.0, ff) * (1.0 - C.smoothstep(946.0, 958.0, ff))
        if ff <= 774.0:
            lh_loc, rh_loc = Vector((0.30, -0.06, 0.91)), Vector((-0.30, -0.05, 0.91))
            lp_loc, rp_loc = Vector((0.46, 0.16, 1.18)), Vector((-0.46, 0.16, 1.18))
        elif ff <= 810.0:
            u = C.smoothstep(774.0, 810.0, ff)
            lh_loc = Vector((0.30, -0.06, 0.91)).lerp(Vector((0.36, -0.14, 1.14)), u)
            rh_loc = Vector((-0.30, -0.05, 0.91)).lerp(Vector((-0.20, -0.22, 1.38)), u)
            lp_loc = Vector((0.46, 0.16, 1.18)).lerp(Vector((0.48, 0.24, 1.12)), u)
            rp_loc = Vector((-0.46, 0.16, 1.18)).lerp(Vector((-0.46, 0.06, 1.14)), u)
        elif ff <= 915.0:
            u = C.smoothstep(810.0, 855.0, ff)
            lh_loc = Vector((0.36, -0.14, 1.14)).lerp(Vector((0.52 + 0.12 * w_l, -0.16 + 0.22 * w_r, 1.78 + 0.15 * w_l)), u)
            rh_loc = Vector((-0.20, -0.22, 1.38)).lerp(Vector((-0.54 - 0.12 * w_r, -0.14 + 0.22 * w_l, 1.82 + 0.14 * w_r)), u)
            lp_loc, rp_loc = Vector((0.60, 0.14, 1.50)), Vector((-0.60, 0.14, 1.50))
        else:
            u = C.smoothstep(915.0, 934.0, ff)
            # L arm (camera-near +X_local): drops cleanly DOWN & OUT near hip/dirt so face sightline is 100% OPEN!
            lh_loc = Vector((0.52, -0.16, 1.78)).lerp(Vector((0.56, 0.08, 0.94)), u)
            lp_loc = Vector((0.60, 0.14, 1.50)).lerp(Vector((0.48, 0.16, 1.18)), u)
            # R arm (camera-far -X_local): comical weak dazed wave behind upper torso (zero face blocking!)
            rh_loc = Vector((-0.54, -0.14, 1.82)).lerp(Vector((-0.56 - 0.08 * wave_r, -0.14 - 0.14 * abs(wave_r), 1.44 + 0.14 * abs(wave_r))), u)
            rp_loc = Vector((-0.60, 0.14, 1.50)).lerp(Vector((-0.58, 0.18, 1.36)), u)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", mw @ lh_loc, mw @ lp_loc, prev_quats=prev_q, frame=f)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", mw @ rh_loc, mw @ rp_loc, prev_quats=prev_q, frame=f)

        # FK kicking legs -> comical floor flop
        kick_l = math.sin((ff - 835.0) * 0.32) * air
        kick_r = math.cos((ff - 835.0) * 0.28) * air
        flop_l_drop = C.smoothstep(934.0, 958.0, ff)
        tl_rx = -18.0 * slam - (62.0 + 18.0 * kick_l) * air - (40.0 * (1.0 - 0.72 * flop_l_drop)) * flop
        tr_rx = -10.0 * slam - (44.0 + 20.0 * kick_r) * air - 12.0 * flop
        sl_rx = 26.0 * slam + (72.0 - 22.0 * kick_l) * air + (56.0 * (1.0 - 0.65 * flop_l_drop)) * flop
        sr_rx = 14.0 * slam + (58.0 + 22.0 * kick_r) * air + 16.0 * flop
        _set_rot(arm, "thigh_fk.L", tl_rx, 0.0, 12.0 * air + 18.0 * flop, f)
        _set_rot(arm, "thigh_fk.R", tr_rx, 0.0, -14.0 * air - 16.0 * flop, f)
        _set_rot(arm, "shin_fk.L", sl_rx, 0.0, 0.0, f)
        _set_rot(arm, "shin_fk.R", sr_rx, 0.0, 0.0, f)
        _set_rot(arm, "foot_fk.L", 16.0 * air + 22.0 * flop, 0.0, 0.0, f)
        _set_rot(arm, "foot_fk.R", -12.0 * air + 28.0 * flop, 0.0, 0.0, f)

    SA.set_fcurve_interp(actor_root, interp="LINEAR", data_paths=("location", "rotation_euler"))
    ad = getattr(arm, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def build_shotgun_target(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build Beat-4 tactical range male (0 suits, 3-zone gear + plate carrier), comedic ragdoll & gossamer/spark VFX."""
    hero_parent = local_roots.get("hero")
    actor_root = cc0.load_blendkit_model(C.ASSET_IDS["actor_blendkit_id"], root_name="Shotgun_Target_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    purged = _purge_widgets()
    actor_root.parent = hero_parent
    actor_root.rotation_mode = "XYZ"
    actor_root.location, actor_root.rotation_euler = Vector(C.TARGET_STAND_POS), Euler((0.0, 0.0, math.radians(C.TARGET_YAW_DEG)), "XYZ")
    bpy.context.view_layer.update()

    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None:
        raise RuntimeError("Blendkit Rigify target import produced no armature!")
    body_obj = next((o for o in meshes if o.name.lower() == "human"), None)
    _slim_athletic_torso(body_obj)
    meshes = TFX.purge_hair_and_paint_buzzcut(meshes, body_obj)
    meshes = TGR.delete_suit_and_equip_tactical_gear(meshes, body_obj, arm, actor_root, col)
    eyebrows = TFX.build_sculpted_eyebrows(arm, col, meshes)
    meshes.extend(eyebrows)
    _animate_comedic_ragdoll(actor_root, arm)
    for m in meshes:
        if "eyebrow" not in m.name.lower():
            SA.keyframe_visibility(m, [(691, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    light_fx = TFX.build_target_lights(col)
    vest_obj = next((o for o in meshes if "platecarrier" in o.name.lower()), None)
    imp_fx = TFX.build_impact_and_flop_vfx(col, mats, vest_obj=vest_obj)
    print(f"[Target] Built Beat-4 tactical ragdoll male ({len(meshes)} meshes, purged {purged} WGTs, suits=0, hair=0).", flush=True)
    return {"actor_root": actor_root, "armature": arm, "meshes": meshes, "eyebrows": eyebrows, "vest": vest_obj, **light_fx, **imp_fx}


def audit_target_dry_run(scene: Any) -> dict[str, Any]:
    """Assert 0 hair/suits/discs/potatoes, valid ground PBR, vest fit+shoulder gap<2.5cm, spark<0.03m, bench sep & DoF<0.02m."""
    names = [o.name for o in bpy.data.objects]
    assert not [n for n in names if any(k in n.lower() for k in ("afro", "hair", "dread", "wig"))], "Hair survived"
    assert not [n for n in names if "suit" in n.lower()], "Suit survived"
    assert not [n for n in names if "ripple" in n.lower() or "impact_disc" in n.lower()], "Black impact discs survived"
    assert not [n for n in names if "impact_dust" in n.lower() or "flop_dust" in n.lower()], "Solid dust potatoes survived"

    gnd = bpy.data.objects["BG_AutumnRange_Earth"]
    assert gnd.data.polygons[0].normal.z > 0.5, f"Ground normal inverted: {gnd.data.polygons[0].normal}"
    g_imgs = [n.image.name for n in gnd.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None]
    assert any("brown_mud_leaves_01" in nm and "diff" in nm for nm in g_imgs) and any("brown_mud_leaves_01" in nm and "nor" in nm for nm in g_imgs), f"Missing ground PBR: {g_imgs}"

    arm = next(o for o in bpy.data.objects["Shotgun_Target_Root"].children_recursive if o.type == "ARMATURE")
    body = next(o for o in bpy.data.objects["Shotgun_Target_Root"].children_recursive if o.name.lower() == "human")
    sw, sh = 36.0 * (float(C.RES_X) / float(C.RES_Y)), 36.0
    print(f"[TARGET AUDIT] hair=0 suit=0 discs=0 potatoes=0 | Ground PBR={g_imgs[:3]} Nz={gnd.data.polygons[0].normal.z:+.3f} (PASS)", flush=True)

    cam_obj = bpy.data.objects["Cinema_Camera"]
    max_dof_delta = 0.0
    for f in (795, 822, 875, 935):
        scene.frame_set(f); bpy.context.view_layer.update()
        deps_f = bpy.context.evaluated_depsgraph_get()
        head_w, chest_w = arm.matrix_world @ arm.pose.bones["head"].tail, arm.matrix_world @ arm.pose.bones["spine_fk.003"].tail
        foot_l, foot_r = arm.matrix_world @ arm.pose.bones["foot_fk.L"].head, arm.matrix_world @ arm.pose.bones["foot_fk.R"].head
        c_loc = cam_obj.evaluated_get(deps_f).matrix_world.translation.copy()
        dof_d = abs(cam_obj.data.dof.focus_distance - (c_loc - chest_w).length)
        max_dof_delta = max(max_dof_delta, dof_d)
        assert dof_d < 0.020, f"f={f} dof_delta={dof_d:.4f}m >= 0.020m"
        p = C.camera_pose_at(float(f))
        proj = lambda v: QA.project_world_to_ndc((v.x, v.y, v.z), p["loc"], p["tgt"], float(p["lens"]), float(p["roll_deg"]), sh, sw)
        hn, cn, fln = proj(head_w), proj(chest_w), proj(foot_l)
        pns = [QA.project_world_to_ndc(C.pellet_pos(float(f), i), p["loc"], p["tgt"], float(p["lens"]), float(p["roll_deg"]), sh, sw) for i in range(C.PELLET_COUNT)]
        assert f != 935 or (head_w.z >= C.FLOOR_Z and chest_w.z >= C.FLOOR_Z), f"f=935 clipped floor: headZ={head_w.z:.3f}"
        print(f"  f={f}: headZ={head_w.z:+.2f}m chestZ={chest_w.z:+.2f}m footLZ={foot_l.z:+.2f}m footRZ={foot_r.z:+.2f}m | NDC head=({hn[0]:+.2f},{hn[1]:+.2f}) chest=({cn[0]:+.2f},{cn[1]:+.2f}) footL=({fln[0]:+.2f},{fln[1]:+.2f}) pelsX=[{min(q[0] for q in pns):+.2f},{max(q[0] for q in pns):+.2f}] dof_d={dof_d:.4f}m", flush=True)

    assert len(body.data.materials) == 1, f"Body has {len(body.data.materials)} material slots (must be 1 skin-only!)"
    mod_names = [m.name for m in body.modifiers]
    assert "UnderClothes_Shrink" in mod_names and mod_names.index("UnderClothes_Shrink") < mod_names.index("Armature"), f"Bad modifier order: {mod_names}"
    shirt, pants = bpy.data.objects["Target_MHCLO_CombatShirt"], bpy.data.objects["Target_MHCLO_CargoPants"]
    boots, belt = bpy.data.objects["Target_MHCLO_TacticalBoots"], bpy.data.objects["Target_Tactical_Belt"]
    print(f"[MHCLO PASS] body_mats=1 mods={mod_names[:3]} | shirt={len(shirt.data.vertices)}v pants={len(pants.data.vertices)}v boots={len(boots.data.vertices)}v belt={len(belt.data.vertices)}v", flush=True)

    vest = bpy.data.objects["Tactical_PlateCarrier_Vest"]
    assert any(m.type == "ARMATURE" for m in vest.modifiers), "Vest missing ARMATURE modifier!"
    max_sh_gap = 0.0
    for cf in (795, 822):
        scene.frame_set(cf); bpy.context.view_layer.update()
        deps_c = bpy.context.evaluated_depsgraph_get()
        ev_v, ev_s = vest.evaluated_get(deps_c), shirt.evaluated_get(deps_c)
        v_inv, me_v, me_s = ev_v.matrix_world.inverted(), ev_v.to_mesh(), ev_s.to_mesh()
        v_front_y = min(v.co.y for v in me_v.vertices if abs(v.co.x) <= 0.11 and 1.15 <= v.co.z <= 1.44)
        s_in_v = [v_inv @ (ev_s.matrix_world @ v.co) for v in me_s.vertices]
        s_core = [p for p in s_in_v if abs(p.x) <= 0.11 and 1.15 <= p.z <= 1.44 and p.y < 0.0]
        pokes = [p for p in s_core if p.y < v_front_y + 0.004]
        v_straps = [v.co for v in me_v.vertices if 0.095 <= abs(v.co.x) <= 0.155 and v.co.z > 1.49]
        s_traps = [p for p in s_in_v if 0.095 <= abs(p.x) <= 0.155 and p.z > 1.44]
        sh_gap = (max(p.z for p in v_straps) - max(p.z for p in s_traps)) if (v_straps and s_traps) else 0.0
        max_sh_gap = max(max_sh_gap, abs(sh_gap))
        ev_v.to_mesh_clear(); ev_s.to_mesh_clear()
        assert len(pokes) == 0, f"f={cf} shirt poked through vest front ({len(pokes)} verts)"
        assert abs(sh_gap) < 0.025, f"f={cf} vest-to-shoulder gap={sh_gap*100:+.2f}cm >= 2.5cm"
        print(f"[VEST PASS] f={cf}: 0 front pokes | outer_clr={(min(p.y for p in s_core)-v_front_y)*100:+.2f}cm | shoulder_gap={sh_gap*100:+.2f}cm (<2.5cm)", flush=True)

    v_fc822, _, _, _ = TFX.eval_vest_front_frame(vest, 822)
    deps822 = bpy.context.evaluated_depsgraph_get()
    sp822 = [o.evaluated_get(deps822).matrix_world.translation.copy() for o in bpy.data.objects if o.name.startswith("Target_Impact_Spark_") and not o.hide_render]
    w822 = [o.evaluated_get(deps822).matrix_world.translation.copy() for o in bpy.data.objects if o.name.startswith("Target_Gossamer_ChestWisp_") and not o.hide_render]
    d_sp = (sum(sp822, Vector()) / max(1, len(sp822)) - v_fc822).length
    d_w = (sum(w822, Vector()) / max(1, len(w822)) - v_fc822).length
    assert d_sp < 0.030 and d_w < 0.040, f"f=822 FX off-chest: spark_d={d_sp:.3f}m wisp_d={d_w:.3f}m"
    print(f"[FX LOCK PASS] f=822 spark_ctr_d={d_sp:.4f}m (<0.030m) | wisp_ctr_d={d_w:.4f}m | n_sparks={len(sp822)} n_wisps={len(w822)}", flush=True)

    scene.frame_set(875); bpy.context.view_layer.update()
    deps875, p875 = bpy.context.evaluated_depsgraph_get(), C.camera_pose_at(875.0)
    proj875 = lambda v: QA.project_world_to_ndc((v.x, v.y, v.z), p875["loc"], p875["tgt"], float(p875["lens"]), float(p875["roll_deg"]), sh, sw)
    rag_ws = []
    for o in (body, shirt, pants, boots, vest):
        ev = o.evaluated_get(deps875); me = ev.to_mesh()
        rag_ws.extend(ev.matrix_world @ v.co for i, v in enumerate(me.vertices) if i % 4 == 0)
        ev.to_mesh_clear()
    bch_ws = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.name.startswith("BG_Bench_") for c in o.bound_box]
    rag_ndc, bch_ndc = [proj875(v) for v in rag_ws], [proj875(v) for v in bch_ws]
    bench_clr = min(v.y for v in bch_ws) - max(v.y for v in rag_ws)
    sep_x, sep_y = min(q[0] for q in rag_ndc) - max(q[0] for q in bch_ndc), min(q[1] for q in rag_ndc) - max(q[1] for q in bch_ndc)
    assert bench_clr >= 0.55 and (sep_x > 0.15 or sep_y > 0.02), f"f=875 bench overlap: clr={bench_clr:.3f}m sepX={sep_x:+.3f} sepY={sep_y:+.3f}"
    print(f"[SILHOUETTE+DOF PASS] f=875 bench_clr={bench_clr:.3f}m | rag_ndcY=[{min(q[1] for q in rag_ndc):+.3f},{max(q[1] for q in rag_ndc):+.3f}] bch_ndcY=[{min(q[1] for q in bch_ndc):+.3f},{max(q[1] for q in bch_ndc):+.3f}] sepX={sep_x:+.3f} sepY={sep_y:+.3f} | max_dof_delta={max_dof_delta:.4f}m (<0.020m)", flush=True)

    scene.frame_set(935); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    cam_pos = cam_obj.evaluated_get(deps).matrix_world.translation.copy()
    face_pt = arm.matrix_world @ (arm.pose.bones["DEF-spine.006"].matrix @ Vector((0.0, 0.055, 0.098)))
    ev_b = body.evaluated_get(deps); me_b = ev_b.to_mesh()
    arm_vg = {g.index for g in body.vertex_groups if any(k in g.name.lower() for k in ("upper_arm", "forearm", "hand", "palm", "thumb", "f_index", "f_middle", "f_ring", "f_pinky"))}
    arm_verts = {i for i, v in enumerate(body.data.vertices) if sum(g.weight for g in v.groups if g.group in arm_vg) >= 0.35}
    verts_w = [ev_b.matrix_world @ v.co for v in me_b.vertices]
    arm_polys = [poly.vertices[:] for poly in me_b.polygons if any(vi in arm_verts for vi in poly.vertices)]
    ev_b.to_mesh_clear()
    ray_v = face_pt - cam_pos
    hit_loc, _, _, hit_dist = BVHTree.FromPolygons(verts_w, arm_polys).ray_cast(cam_pos, ray_v.normalized(), ray_v.length)
    assert hit_loc is None, f"f=935 FACE OCCLUDED BY ARM at d={hit_dist:.3f}m (face d={ray_v.length:.3f}m, hit={hit_loc})!"
    print(f"[FACE RAYCAST PASS] f=935 camera->face ray ({ray_v.length:.2f}m) 100% CLEAR of arms/hands!", flush=True)
    return {"body_mats": 1, "shoulder_gap_cm": max_sh_gap * 100.0, "spark_d_822": d_sp, "bench_clr_875": bench_clr, "dof_delta": max_dof_delta, "face_ray_clear": True}
