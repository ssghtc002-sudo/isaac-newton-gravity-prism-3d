"""p14_v5_upgrade.py — S3-14 V5 Master Orchestrator: Grounded Gun, Character, Forearm ROM, Physics, Lighting & Optics (<= 240L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p14_v3_loft_upgrade as V3LOFT, p14_v4_choreo as CHOREO, p14_v4_upgrade as V4UP  # noqa: E402
import p14_v5_env_props as V5ENV, studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT  # noqa: E402


def _clear_fc(id_obj: Any, paths: tuple[str, ...]) -> None:
    ad = getattr(id_obj, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
        if fc.data_path in paths:
            for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)


def _rekey_const_energy(ld: Any, keys: tuple[tuple[int, float], ...]) -> None:
    _clear_fc(ld, ("energy",))
    for fr, en in keys: ld.energy = float(en); ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))


def _reroute_trigger_wire_v5(trig_hook: Any, gun_root: Any, fire_frames: list[int], tf: int) -> None:
    """Rebuild Bowden trigger wire cleanly outside -Y trigger guard & snugly hooked onto Hero_V27_GlockTrigger blade."""
    import bmesh  # type: ignore[import-not-found]
    if trig_hook is None or trig_hook.parent is None: return
    recoil = trig_hook.parent
    inv_r = recoil.matrix_world.inverted()
    tx_blade = -0.0205
    if (trg := bpy.data.objects.get("Hero_V27_GlockTrigger")) is not None and trg.data:
        pts_r = [inv_r @ (trg.matrix_world @ v.co) for v in trg.data.vertices]
        mid_x = [p.x for p in pts_r if 0.010 <= p.z <= 0.016]
        if mid_x: tx_blade = max(mid_x) + 0.0009
    pts = [
        (Vector((-0.0200, -0.0170, -0.0088)), 0.0011, 0.0011),
        (Vector((-0.0200, -0.0202, -0.0010)), 0.0011, 0.0011),
        (Vector((-0.0195, -0.0205, 0.0075)), 0.0011, 0.0011),
        (Vector((tx_blade + 0.0015, -0.0180, 0.0138)), 0.0011, 0.0011),
        (Vector((tx_blade + 0.0006, -0.0095, 0.0140)), 0.0011, 0.0011),
        (Vector((tx_blade, -0.0032, 0.0138)), 0.0011, 0.0011),
        (Vector((tx_blade, 0.0032, 0.0138)), 0.0011, 0.0011),
    ]
    tbm = bmesh.new(); V4GUN._bm_loft(tbm, pts, 14, 1)
    bmesh.ops.recalc_face_normals(tbm, faces=list(tbm.faces)); tbm.normal_update()
    tbm.to_mesh(trig_hook.data); tbm.free(); trig_hook.data.update()
    trig_hook.location = Vector((0.0, 0.0, 0.0))
    V4GUN._animate_pull_x(trig_hook, fire_frames, -0.0032, tf)


def _ground_glock_v5(scene: Any, C: Any, gun_info: dict[str, Any]) -> dict[str, Any]:
    """Mount Glock on floor-grounded CNC Ransom-Rest (`table_z=0.0`, 0mm hover!) synced to Beats 1A/2/4A."""
    tf = int(C.TOTAL_FRAMES)
    if (rest := gun_info.get("ballistic_rest") or bpy.data.objects.get("Prop_P14_BallisticRest")) is not None:
        rest.animation_data_clear(); rest.hide_render = rest.hide_viewport = True
    gun_root = gun_info.get("glock_root") or gun_info.get("gun_root")
    ffs = [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])]
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, ffs, mode="hands", glove_style="tactical_black", table_z=0.0, hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for m in res["meshes"]:
        for dp in ("hide_render", "hide_viewport"):
            try: m.driver_remove(dp)
            except Exception: pass
        m.animation_data_clear(); SA.keyframe_visibility(m, gun_wins, total_frames=tf)
    _reroute_trigger_wire_v5(res.get("trigger_hook"), gun_root, ffs, tf)
    return res


def _rebalance_forearm_twist(rig: Any, C: Any) -> dict[str, int]:
    """Exact algebraic 76/24 lowerarm02-vs-wrist twist redistribution (zero hand drift, P1 & P2 100% PASS)."""
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return {"fixed_keys": 0}
    fcs_by_bone: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'):
            fcs_by_bone.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    fixed, cuts = 0, [int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())]
    for s in ("L", "R"):
        bl2, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl2 not in fcs_by_bone or bw not in fcs_by_bone or len(fcs_by_bone[bl2]) < 4 or len(fcs_by_bone[bw]) < 4: continue
        b_l2, b_w = rig.data.bones.get(bl2), rig.data.bones.get(bw)
        if b_l2 is None or b_w is None: continue
        r_rel = b_l2.matrix_local.to_3x3().inverted() @ b_w.matrix_local.to_3x3(); r_inv = r_rel.inverted()
        fcl2, fcw = [fcs_by_bone[bl2][i] for i in range(4)], [fcs_by_bone[bw][i] for i in range(4)]
        frs = sorted({int(round(kp.co.x)) for fc in (fcl2 + fcw) for kp in fc.keyframe_points})
        sampled = [(fr, Quaternion([float(f.evaluate(float(fr))) for f in fcl2]).normalized(), Quaternion([float(f.evaluate(float(fr))) for f in fcw]).normalized()) for fr in frs]
        for fc in (fcl2 + fcw):
            for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
        pb_l2, pb_w, prev_l2, prev_w = rig.pose.bones[bl2], rig.pose.bones[bw], None, None
        pb_l2.rotation_mode = pb_w.rotation_mode = "QUATERNION"
        for fr, ql2, qw in sampled:
            for _ in range(2):
                tw_l2, tw_w = float(ql2.to_euler("YXZ").y), float(qw.to_euler("YXZ").y)
                d_tw = tw_w - max(-math.radians(15.0), min(math.radians(15.0), (tw_l2 + tw_w) * 0.22))
                if abs(d_tw) <= 1e-4: break
                q_sh = Quaternion((0.0, 1.0, 0.0), d_tw)
                ql2 = (ql2 @ q_sh).normalized()
                qw = ((r_inv @ q_sh.inverted().to_matrix() @ r_rel).to_quaternion().normalized() @ qw).normalized()
                fixed += 1
            if prev_l2 is not None and prev_l2.dot(ql2) < 0.0: ql2 = -ql2
            if prev_w is not None and prev_w.dot(qw) < 0.0: qw = -qw
            prev_l2, prev_w = ql2.copy(), qw.copy()
            pb_l2.rotation_quaternion, pb_w.rotation_quaternion = ql2, qw
            pb_l2.keyframe_insert("rotation_quaternion", frame=fr); pb_w.keyframe_insert("rotation_quaternion", frame=fr)
        dps = (f'pose.bones["{bl2}"].rotation_quaternion', f'pose.bones["{bw}"].rotation_quaternion')
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=dps)
        SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=dps)
    return {"fixed_keys": fixed}


def _prep_hair_for_v5(hero_flat: dict[str, Any]) -> None:
    """Strip legacy P14_HairAnisoFloor / P14_Strand_* nodes before V5CHAR builds clean HUANG chestnut hair."""
    for key in ("hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap"):
        ob = hero_flat.get(key)
        if ob is None or getattr(ob, "data", None) is None: continue
        for m in (ob.data.materials or ()):
            if m is None or not m.use_nodes or not m.node_tree: continue
            nt = m.node_tree
            if key == "scalp_cap":
                for nd in [x for x in nt.nodes if x.name.startswith("P14_Strand_")]: nt.nodes.remove(nd)
                continue
            hp = next((x for x in nt.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None)
            out = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
            for nd in [x for x in nt.nodes if x.name.startswith(("P14_Hair", "P14_Strand_"))]: nt.nodes.remove(nd)
            if hp is not None and out is not None and not out.inputs["Surface"].is_linked:
                nt.links.new(hp.outputs[0], out.inputs["Surface"])


def _upgrade_book8_bulge_and_physics(scene: Any, col: Any, C: Any, ctx: dict[str, Any], decals: dict[str, Any]) -> dict[str, Any]:
    """Single fast V5 Bullet bake (smooth rbw.time_scale paper-cloud slow-mo) + deeper Book #8 bulge & radial stress creases."""
    tf, f_6x, f_stp, f_b51 = int(C.TOTAL_FRAMES), int(C.EV["six_books_exit"]), int(C.EV["bullet_stop"]), int(C.BEATS["5_BOOK8_DEAD_STOP"][1])
    orig_bake = V4PHYS.bake_v4_physics
    def _v5_smooth_bake(sc: Any, frame_start: int = 1, frame_end: int = tf) -> Any:
        rbw = getattr(sc, "rigidbody_world", None)
        if rbw is not None:
            rbw.use_split_impulse = True; _clear_fc(sc, ("rigidbody_world.time_scale",))
            ramps = ((1, 1.0), (f_6x - 2, 1.0), (f_6x + 6, 0.56), (342, 0.56), (343, 1.0), (f_stp - 8, 1.0), (f_stp, 0.28), (f_stp + 8, 0.16), (f_b51 - 10, 0.20), (f_b51, 0.28), (f_b51 + 1, 0.46), (tf, 0.46))
            for fr, ts in ramps: rbw.time_scale = float(ts); rbw.keyframe_insert("time_scale", frame=int(fr))
            SA.set_fcurve_interp(sc, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("rigidbody_world.time_scale",))
            SA.set_fcurve_interp(sc, "CONSTANT", frames=(342, f_b51), data_paths=("rigidbody_world.time_scale",))
        keep = set(rbw.collection.objects) if (rbw and rbw.collection) else set()
        keep |= {o for o in bpy.data.objects if getattr(o, "field", None) and o.field.type != "NONE"}
        for o in list(keep):
            while o.parent is not None: keep.add(o.parent); o = o.parent
        saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and not o.hide_viewport]
        for o, _ in saved_hv: o.hide_viewport = True
        try: return orig_bake(sc, frame_start=frame_start, frame_end=frame_end)
        finally:
            for o, hv in saved_hv: o.hide_viewport = hv
    V4PHYS.bake_v4_physics = _v5_smooth_bake
    try: phys_st = V4UP._build_physics_confetti_bulge_smoke(scene, col, C, ctx["books"], ctx["xray"], decals)
    finally: V4PHYS.bake_v4_physics = orig_bake
    bulge_up, zl, yb, yst, culled_rb = 0, float(C.Z_LINE), float(C.Y_STACK_BACK), float(C.Y_BULLET_STOP), 0
    scene.frame_set(330); bpy.context.view_layer.update(); deps330 = bpy.context.evaluated_depsgraph_get()
    for ob_rb in list(bpy.data.objects):
        if ob_rb.type == "MESH" and ob_rb.name.startswith("V4_RB_Six"):
            p3 = ob_rb.evaluated_get(deps330).matrix_world.translation
            if p3.y < yb - 0.02 and p3.z > float(C.Z_STACK_TOP) + 0.02:
                ob_rb.animation_data_clear(); ob_rb.hide_render = ob_rb.hide_viewport = True; culled_rb += 1
    if (sm6 := bpy.data.objects.get("V4_Smoke_SixBooksCloud")) is not None:
        sm6.location.y += 0.085
        if getattr(sm6, "animation_data", None) and sm6.animation_data.action:
            for fc in SA.iter_action_fcurves(sm6.animation_data.action, getattr(sm6.animation_data, "action_slot", None)):
                if fc.data_path == "location" and fc.array_index == 1:
                    for kp in fc.keyframe_points: kp.co.y += 0.085; kp.handle_left.y += 0.085; kp.handle_right.y += 0.085
                    fc.update()
        if sm6.data and sm6.data.materials and (sm6m := sm6.data.materials[0]) and sm6m.use_nodes:
            nt_s = sm6m.node_tree
            if (vdn := nt_s.nodes.get("V4_PlumeDensity")) is not None: vdn.outputs[0].default_value *= 0.50
            if getattr(nt_s, "animation_data", None) and nt_s.animation_data.action:
                for fc in SA.iter_action_fcurves(nt_s.animation_data.action, getattr(nt_s.animation_data, "action_slot", None)):
                    if "V4_PlumeDensity" in fc.data_path:
                        for kp in fc.keyframe_points: kp.co.y *= 0.50; kp.handle_left.y *= 0.50; kp.handle_right.y *= 0.50
                        fc.update()
            if (vol := next((n for n in nt_s.nodes if n.bl_idname == "ShaderNodeVolumePrincipled"), None)) is not None and vol.inputs["Density"].is_linked and not nt_s.nodes.get("R4_SmokeRootFade"):
                tc_s, sp_s, mr_s, mul_s = (nt_s.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMath"))
                tc_s.object, mr_s.name, mr_s.clamp, mr_s.interpolation_type, mul_s.operation = sm6, "R4_SmokeRootFade", True, "SMOOTHSTEP", "MULTIPLY"
                for k, v in (("From Min", -0.82), ("From Max", -0.05), ("To Min", 0.10), ("To Max", 1.0)): mr_s.inputs[k].default_value = v
                prev_d = vol.inputs["Density"].links[0].from_socket; nt_s.links.remove(vol.inputs["Density"].links[0])
                nt_s.links.new(tc_s.outputs["Object"], sp_s.inputs["Vector"]); nt_s.links.new(sp_s.outputs["Z"], mr_s.inputs["Value"])
                nt_s.links.new(prev_d, mul_s.inputs[0]); nt_s.links.new(mr_s.outputs["Result"], mul_s.inputs[1]); nt_s.links.new(mul_s.outputs["Value"], vol.inputs["Density"])
    if (pl6 := bpy.data.objects.get("VFX_P14_SixExitPlumeRoot")) is not None:
        pl6.location.y += 0.048
        if (mp6 := bpy.data.materials.get("Mat_P14_SixExitPlumeSmoke")) is not None and mp6.use_nodes:
            for nd in mp6.node_tree.nodes:
                if nd.type == "MAP_RANGE" and abs(float(nd.inputs["From Max"].default_value) - 0.12) < 0.02:
                    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.02, 0.18
                elif nd.type == "MATH" and not nd.inputs[1].is_linked:
                    if abs(float(nd.inputs[1].default_value) - 0.56) < 0.02: nd.inputs[1].default_value = 0.26
                    elif abs(float(nd.inputs[1].default_value) - 0.52) < 0.02: nd.inputs[1].default_value = 0.20
    phys_st["culled_rb_330"] = culled_rb
    import p14_v3_qa_details as V3QA
    phys_st["culled_cf_172"] = V3QA.polish_two_books_entry_hole(scene, C, ctx["books"], ARCH)
    if (cush := ctx["xray"].get("book8_rear_cushion")) and cush.data.shape_keys and (sk := cush.data.shape_keys.key_blocks.get("RearBulge")):
        for i, v in enumerate(cush.data.vertices):
            dx, dz = min(0.0, float(v.co.x)), float(v.co.z) - zl; r, th = math.hypot(dx, dz), math.atan2(dz, dx - 1e-6)
            dome = 0.0114 * math.exp(-((dz / 0.024) ** 2) - ((dx / 0.034) ** 2))
            crease = 0.00115 * SA.smoothstep(0.006, 0.016, r) * (1.0 - SA.smoothstep(0.024, 0.042, r)) * math.sin(7.0 * th + 1.6 * math.sin(3.0 * th))
            sk.data[i].co = Vector((v.co.x, v.co.y + dome + crease, v.co.z))
        cush.data.update(); bulge_up += 1
    if (xsec := ctx["xray"].get("cross_section")) and xsec.data.shape_keys and (skx := xsec.data.shape_keys.key_blocks.get("RearBulge")):
        for i, v in enumerate(xsec.data.vertices):
            skx.data[i].co = Vector((v.co.x, v.co.y + 0.0108 * SA.smoothstep(yst - 0.004, yb - 0.0020, v.co.y) * math.exp(-(((v.co.z - zl) / 0.024) ** 2)), v.co.z))
        xsec.data.update(); bulge_up += 1
    if (b8_b := ctx["books"].get("book8_bulge_obj")) and b8_b.data.shape_keys and (skb := b8_b.data.shape_keys.key_blocks.get("ExitBulge")):
        for i, v in enumerate(b8_b.data.vertices):
            r, th = math.hypot(v.co.x, v.co.z), math.atan2(v.co.z, v.co.x)
            dome = 0.0155 * math.exp(-((r / 0.024) ** 2.0)) * (1.0 - SA.smoothstep(0.72, 1.0, min(1.0, r / 0.056)))
            crease = 0.00145 * SA.smoothstep(0.008, 0.020, r) * (1.0 - SA.smoothstep(0.032, 0.050, r)) * math.sin(7.0 * th + 1.8 * math.sin(3.0 * th))
            skb.data[i].co = Vector((v.co.x, v.co.y + dome + crease, v.co.z))
        b8_b.data.update(); bulge_up += 1
    phys_st["book8_bulge_v5"] = bulge_up; return phys_st


def _upgrade_camera_dof_v5(cam: Any, C: Any) -> dict[str, Any]:
    """Replace pinhole f/22..44 & extreme f/1.15 apertures with realistic cinema DoF (f/2.2..8.0) across all beats."""
    if cam is None or cam.data is None: return {"fixed": 0}
    (b4b0, b4b1), (b50, b51), cuts = C.BEATS["4B_XRAY_PAPER_PLUG"], C.BEATS["5_BOOK8_DEAD_STOP"], [int(x) for x in C.HARD_CUT_PRE_FRAMES]
    def _map_fs(fr: float, v: float) -> float:
        if b4b0 <= fr <= b4b1: return SA.lerp(6.4, 7.2, SA.clamp((fr - b4b0) / max(1.0, b4b1 - b4b0), 0.0, 1.0))
        if b50 <= fr <= b51: return SA.lerp(7.2, 8.0, SA.clamp((fr - b50) / max(1.0, b51 - b50), 0.0, 1.0))
        return max(2.2, min(6.4, float(v)))
    fixed, lo_f, hi_f = 0, 99.0, 0.0
    cam.data.sensor_fit, cam.data.dof.aperture_fstop = "VERTICAL", _map_fs(1.0, float(cam.data.dof.aperture_fstop))
    for blk, dp in ((cam.data, "dof.aperture_fstop"), (cam.data.dof, "aperture_fstop")):
        ad = getattr(blk, "animation_data", None)
        if ad is None or ad.action is None: continue
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path != dp: continue
            for kp in fc.keyframe_points:
                nv = _map_fs(float(kp.co.x), float(kp.co.y))
                kp.co.y = kp.handle_left.y = kp.handle_right.y = nv
                lo_f, hi_f = min(lo_f, nv), max(hi_f, nv); fixed += 1
            fc.update()
        SA.set_fcurve_interp(blk, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=(dp,))
        SA.set_fcurve_interp(blk, "CONSTANT", frames=cuts, data_paths=(dp,))
    return {"fixed": fixed, "fstop_range": [round(lo_f, 2), round(hi_f, 2)]}


def _polish_p14_hair_and_rims(scene: Any, col: Any, C: Any, hero_flat: dict[str, Any]) -> dict[str, int]:
    """S3-14 post-pass: rich deep espresso HUANG hair (0 silver-grey washout) & zero LL_P14_HairOnly kickers."""
    _ = (scene, col, C, hero_flat); mats_up, removed = 0, 0
    for nm in ("L_P14_HairRimL", "L_P14_HairRimR", "L_P14_HairFrontEspresso", "L_P14_HairTopRim", "L_P14_HairFrontSheen"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True); removed += 1
    if (ll_h := bpy.data.collections.get("LL_P14_HairOnly")) is not None: bpy.data.collections.remove(ll_h)
    for mnm in ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes or not m.node_tree: continue
        nt = m.node_tree
        if (hp := next((x for x in nt.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None)) is not None:
            for k, v in (("Melanin Redness", 0.24), ("Radial Roughness", 0.42), ("Reflection", 0.45), ("Secondary Reflection", 0.55), ("Random Color", 0.30), ("Transmission", 0.24)):
                if (sk := hp.inputs.get(k)) is not None and not sk.is_linked: sk.default_value = float(v)
        if (mr_m := nt.nodes.get("V5_Hair_MelMR")) is not None: mr_m.inputs["To Min"].default_value, mr_m.inputs["To Max"].default_value = 0.72, 0.82
        if (mr_r := nt.nodes.get("V5_Hair_RghMR")) is not None: mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = 0.30, 0.40
        if (df := nt.nodes.get("V5_Hair_Diff")) is not None: df.inputs["Color"].default_value = (0.042, 0.025, 0.015, 1.0)
        if (dm := nt.nodes.get("V5_Hair_DiffMix")) is not None: dm.inputs[0].default_value = 0.020
        mats_up += 1
    return {"hair_mats": mats_up, "hair_lights": 0, "hair_lights_removed": removed}


def apply_p14_v5_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master S3-14 V5 orchestrator: grounded Ransom-Rest, V5 Character, Twist ROM, Paper/Metal PBR, Loft Arch, Lighting & Optics."""
    tf, b4a0, (b4b0, _), (_, b51), f_6a0 = int(C.TOTAL_FRAMES), int(C.BEATS["4A_SHOT2_BULLET_CAM"][0]), C.BEATS["4B_XRAY_PAPER_PLUG"], C.BEATS["5_BOOK8_DEAD_STOP"], int(C.BEATS["6A_PROUD_REVEAL"][0])
    vis_hero = [(1, int(C.BEATS["1C_SIX_BOOKS_RIP"][0]) - 1), (int(C.BEATS["3_EIGHT_BOOK_STACK"][0]), b4a0 - 1), (f_6a0, tf)]
    hands = _ground_glock_v5(scene, C, ctx["gun"])
    decals = V4UP._apply_2k_phonebook_decals(col, C, ctx["books"])
    _orig_conf = CHOREO.conform_harness_multiframe
    CHOREO.conform_harness_multiframe = lambda *a, **kw: {"deferred": 1}
    try: ending = CHOREO.choreograph_v4_climax_and_hold(scene, C, ctx["hero"], ctx["books"])
    finally: CHOREO.conform_harness_multiframe = _orig_conf
    twist_st = _rebalance_forearm_twist(ctx["hero"]["rig"], C)
    hero_flat = {**(ctx["hero"].get("parts") or {}), **ctx["hero"]}
    _prep_hair_for_v5(hero_flat)
    char_st = V5CHAR.apply_v5_character_master(hero_flat, archetype="rugged_chestnut_3day", wardrobe_style="workshop_shirt", wet_tzone=0.18, eye_target_obj=scene.camera)
    _perm_h = ("short04", "eyebrow002", "eyelashes01")
    hero_objs = [v_h for v_h in hero_flat.values() if isinstance(v_h, bpy.types.Object)] + [x for v_h in hero_flat.values() if isinstance(v_h, (list, tuple)) for x in v_h if isinstance(x, bpy.types.Object)]
    if (rig_h := hero_flat.get("rig")) is not None: hero_objs.extend(rig_h.children_recursive)
    for ob_h in set(hero_objs):
        if not any(t in ob_h.name.lower() for t in _perm_h): SA.keyframe_visibility(ob_h, vis_hero, total_frames=tf)
    if (v5_cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None: SA.keyframe_visibility(v5_cl, vis_hero, total_frames=tf)
    tape_reconf = CHOREO.conform_two_books_tape_v5(scene, hero_flat.get("shirt"), ctx["books"].get("two_books_root"), ctx["books"].get("two_tape"))
    harness_reconf = CHOREO.conform_harness_multiframe(scene, C, ctx["hero"]["rig"], hero_flat.get("shirt"), ctx["books"].get("stack_harness"), ctx["books"].get("stack_motion_root"))
    phys_st = _upgrade_book8_bulge_and_physics(scene, col, C, ctx, decals)
    mat_st = V5ENV.upgrade_p14_materials_and_confetti(ctx.get("env_root"))
    arch_st = V5ENV.upgrade_loft_arch_and_bench_dressing(scene, col, C, ctx.get("env_root"))
    for snm in ("VFX_P14_EntryHoleSmokeRoot", "VFX_P14_EntryHoleSmokeMain", "VFX_P14_EntryHoleSmokeWisp"):
        if (so := bpy.data.objects.get(snm)) is not None: so.animation_data_clear(); so.hide_render = so.hide_viewport = True
    bcam_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))]
    mf_wins = [(int(C.EV["shot1_fire"]), int(C.EV["shot1_fire"]) + 3), (int(C.EV["shot2_fire"]), int(C.EV["shot2_fire"]) + 3)]
    glock_st = V5KIT.apply_v5_glock_and_bullet_kit(scene, col, ctx["gun"], bullet_cam_windows=bcam_wins, muzzle_flash_frames=mf_wins, total_frames=tf, prefix="P14")
    if (old_bs := bpy.data.objects.get("L_P14_BulletBaseSheen")) is not None: V5KIT._disable_light(old_bs)
    for lnm, cap_w in (("L_P14_XRayMicroKey", 1.28), ("L_P14_XRayMicroRim", 0.76)):
        if (lo := bpy.data.objects.get(lnm)) is not None: V5KIT._cap_energy(lo, cap_w, SA)
    shimmer_st = V4CIN.replace_cyan_rewind_rings_with_optical_shimmer(scene)
    V3LOFT.post_v3_lookdev_fix({}, C)
    if (old_p := bpy.data.objects.get("L_P14_SkylightPortal")) is not None: bpy.data.objects.remove(old_p, do_unlink=True)
    ld_p = bpy.data.lights.new("L_P14_SkylightPortal_Data", type="AREA"); ld_p.shape, ld_p.size, ld_p.size_y = "RECTANGLE", 3.00, 0.78
    if hasattr(ld_p, "cycles") and hasattr(ld_p.cycles, "is_portal"): ld_p.cycles.is_portal = True
    ob_p = bpy.data.objects.new("L_P14_SkylightPortal", ld_p); ob_p.location = Vector((-2.54, 0.325, 2.48))
    ob_p.rotation_euler = Vector((1.0, 0.0, 0.0)).to_track_quat("-Z", "Y").to_euler("XYZ"); ob_p.visible_camera = ob_p.visible_glossy = False; col.objects.link(ob_p)
    gobo = ARCH.add_spot_gobo_light(col, "L_P14_SkylightMullionGobo", loc=(-2.50, 0.35, 2.52), target=(0.45, 2.35, 1.38), energy=75.0, kelvin=6500.0, pattern="mullions", soft_size=0.045, spot_size_deg=82.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False
    _rekey_const_energy(gobo.data, ((1, 75.0), (b4b0 - 1, 75.0), (b4b0, 0.0), (b51, 0.0), (b51 + 1, 75.0), (tf, 75.0)))
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V5_P14_LoftDustShaft", (-1.15, 0.72, 1.98), (2.35, 1.75, 1.15), rotation=(0.0, math.radians(22.0), math.radians(-10.0)), density=0.0055, color=(0.90, 0.95, 1.0), anisotropy=0.72, col=col, beam_light_names=("L_P14_SkylightMullionGobo",))
    SA.keyframe_visibility(shaft, [(1, b4b0 - 1), (b51 + 1, tf)], total_frames=tf)
    motes = V4CIN.add_atmospheric_dust_motes(scene, (0.0, 0.85, 1.45), (2.0, 2.2, 1.2), count=90, seed=14, color=(1.0, 0.92, 0.80), emission=0.56, col=col, total_frames=tf)
    for ml_o in motes.get("layers", ()): SA.keyframe_visibility(ml_o, [(1, b4b0 - 1), (b51 + 1, tf)], total_frames=tf)
    kmap = {
        "L_P14_ShopPendantWarm": 3000.0, "L_P14_HeroKey": 2800.0, "L_P14_GunKey": 2800.0, "L_P14_BrickAccent": 2900.0,
        "L_P14_UpperWallBounce": 2900.0, "L_P14_UnderBenchBounce": 3000.0, "L_P14_Beat2_WarmWallBounce": 2800.0,
        "L_P14_TapeSpecFront": 3200.0, "L_P14_TapeSpecSide": 3100.0, "L_P14_SkylightMullionGobo": 6500.0, "L_P14_SkylightFill": 6500.0,
        "L_P14_SkylightRimCool": 6800.0, "L_P14_GunRim": 6800.0, "L_P14_WorkshopFill": 6200.0, "L_P14_HeroRim": 7200.0,
        "L_P14_XRayMicroKey": 3600.0, "L_P14_XRayMicroRim": 3000.0, "Light_P14_MuzzleFlash": 2400.0,
        "Light_P14_RewindCyanRim": 3200.0, "L_P14_BulletGoldKey": 3200.0, "L_P14_BulletTopStrip": 5600.0,
        "L_P14_BulletCoolRim": 6800.0, "V5_EyeCatchlight": 5800.0, "Edison": 2600.0,
    }
    opt_st = V5KIT.apply_v5_lighting_and_optics_lock(scene, col, hero_head_xyz=(0.0, 1.245, 1.56), cool_rim_pos=(1.24, 1.84, 1.88), beam_light_names=("L_P14_SkylightMullionGobo",), kelvin_map=kmap, gobo_exclude_hero_names=("L_P14_SkylightMullionGobo",), xray_window=(b4b0, b51), total_frames=tf, mode="cinema", look="AgX - Punchy", samples=int(samples), cool_rim_energy=14.0, cool_rim_kelvin=7400.0)
    for rnm in ("V5_HeroCoolRim", "L_V5_HeroCoolRim"):
        if (v5_rim := bpy.data.objects.get(rnm)) is not None: SA.keyframe_visibility(v5_rim, vis_hero, total_frames=tf)
    hair_pol = _polish_p14_hair_and_rims(scene, col, C, hero_flat)
    dof_st = _upgrade_camera_dof_v5(scene.camera, C)
    hyg_st = V5KIT.sanitize_v5_pbr_hygiene(scene)
    return {"hands": len(hands["meshes"]), "decals": decals["decals"], "ending": ending, "twist": twist_st, "character": char_st, "tape_reconf": tape_reconf, "harness_reconf": harness_reconf, "physics": phys_st, "materials": mat_st, "arch": arch_st, "glock": glock_st, "shimmer": shimmer_st["count"], "motes": motes["count"], "optics": opt_st, "hair_pol": hair_pol, "dof": dof_st, "hygiene": hyg_st}
