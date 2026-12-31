"""p30_acting_camera_polish.py — S3-30 Closed-Loop Finger Dip/Tap IK, Shot-2 Anti-Crash & Preserved-Tank Climax (<= 240L)."""
from __future__ import annotations

import math
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA  # type: ignore[import-not-found]
import studio_rig_ik as RIG_IK  # type: ignore[import-not-found]
import studio_v7_headhole as V7HH  # type: ignore[import-not-found]


def _set_bone_xyz(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any]) -> None:
    """Rig-space axis rotation (for head/spine/forearm pronation/wrist)."""
    if bn not in rig.pose.bones or bn not in rig.data.bones:
        return
    pb, mr = rig.pose.bones[bn], rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def _set_bone_local_xyz(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any]) -> None:
    """Pure bone-local Euler -> Quaternion flexion (matches MakeHuman/MPFB2 finger curl axes!)."""
    if bn not in rig.pose.bones:
        return
    pb = rig.pose.bones[bn]
    q = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def _set_finger_dip_gesture(rig: Any, C: Any, w_point: float, fr: int, pq: dict[str, Any], side: str = "R") -> None:
    """True anatomical bone-local pointing gesture: extended straight index, deeply curled thumb/middle/ring/pinky!"""
    wp = C.clamp01(w_point)
    # Index (finger2): relaxed 18-26deg <-> extended straight 3-5deg
    for bn, rx_r, rx_p in ((f"finger2-1.{side}", 18.0, 3.0), (f"finger2-2.{side}", 24.0, 4.0), (f"finger2-3.{side}", 16.0, 2.0)):
        _set_bone_local_xyz(rig, bn, C.lerp(rx_r, rx_p, wp), 0.0, 0.0, fr, pq)
    # Middle, Ring, Pinky (finger3..5): deeply curled INTO palm so ZERO digits splay toward dish/tank rim!
    for f_i, ex in ((3, 0.0), (4, 5.0), (5, 9.0)):
        for seg, r0, r1 in ((1, 24.0, 74.0), (2, 32.0, 92.0), (3, 20.0, 62.0)):
            _set_bone_local_xyz(rig, f"finger{f_i}-{seg}.{side}", C.lerp(r0, r1 + ex, wp), 0.0, 0.0, fr, pq)
    # Thumb (finger1): tucked cleanly inward toward curled middle finger
    _set_bone_local_xyz(rig, f"finger1-1.{side}", C.lerp(10.0, 24.0, wp), C.lerp(0.0, 10.0, wp), C.lerp(0.0, -14.0, wp), fr, pq)
    _set_bone_local_xyz(rig, f"finger1-2.{side}", C.lerp(14.0, 42.0, wp), 0.0, 0.0, fr, pq)
    _set_bone_local_xyz(rig, f"finger1-3.{side}", C.lerp(12.0, 34.0, wp), 0.0, 0.0, fr, pq)


def apply_real_finger_dip_and_tap_ik(scene: Any, rig: Any, body: Any, C: Any) -> dict[str, Any]:
    """Closed-loop 2-bone IK: vertical dish-center dip, smooth f=340..376 exit, +4cm tank wrist & continuous f=1260..1344 arms."""
    if rig is None or rig.type != "ARMATURE":
        return {}
    tf, f_imp = int(C.TOTAL_FRAMES), int(C.EV["headshot_fire"]) + 3
    arm_bns = (
        "upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L",
        "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R",
        "finger1-1.R", "finger1-2.R", "finger1-3.R", "finger2-1.R", "finger2-2.R", "finger2-3.R",
        "finger3-1.R", "finger3-2.R", "finger3-3.R", "finger4-1.R", "finger4-2.R", "finger4-3.R",
        "finger5-1.R", "finger5-2.R", "finger5-3.R",
        "finger1-1.L", "finger1-2.L", "finger1-3.L", "finger2-1.L", "finger2-2.L", "finger2-3.L",
        "finger3-1.L", "finger3-2.L", "finger3-3.L", "finger4-1.L", "finger4-2.L", "finger4-3.L",
        "finger5-1.L", "finger5-2.L", "finger5-3.L",
    )
    ad = getattr(rig, "animation_data", None)
    if ad and ad.action:
        dps = {f'pose.bones["{b}"].rotation_quaternion' for b in arm_bns} | {f'pose.bones["{b}"].rotation_euler' for b in arm_bns}
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path in dps:
                for kp in reversed(list(fc.keyframe_points)):
                    fc.keyframe_points.remove(kp)
                fc.update()

    # Relaxed standing wrist targets (>= 5.5cm above Z_BENCH=0.880, outside torso & well clear behind tank rear rim Y=0.174!)
    rest_wL, rest_pL = Vector((0.525, 0.560, 1.045)), Vector((0.680, 0.720, 1.140))
    rest_wR, rest_pR = Vector((0.142, 0.580, 1.042)), Vector((0.015, 0.755, 1.135))
    pq: dict[str, Any] = {}
    probe_pts: dict[str, tuple[float, float, float]] = {}

    tucked_kfs = sorted(set(range(1, 183, 24)) | set(range(377, 1143, 48)) | {1, 76, 182, 377, 546, 593, 1142})
    active_kfs = sorted(
        set(range(183, 377, 5)) | set(range(196, 224, 3)) | set(range(316, 377, 3))
        | set(range(1143, 1265, 3)) | set(range(1265, tf + 1, 3))
        | {183, 195, 204, 240, 252, 253, 270, 320, 340, 360, 375, 376, 1143, 1164, 1170, 1200, 1215, 1222, 1230, 1245, 1260, 1271, 1272, 1275, 1280, 1305, 1320, tf}
    )

    saved_mods = [(m, m.show_viewport) for o in bpy.data.objects if o.type == "MESH" for m in o.modifiers]
    saved_cv = [(o, o.hide_viewport) for o in bpy.data.objects if o.type == "CURVES"]
    try:
        for m, _ in saved_mods:
            m.show_viewport = False
        for o, _ in saved_cv:
            o.hide_viewport = True
        scene.frame_set(1); bpy.context.view_layer.update()
        RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.L", "lowerarm01.L", "wrist.L", rest_wL, rest_pL, twist_names=("upperarm02.L", "lowerarm02.L"))
        RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", rest_wR, rest_pR, twist_names=("upperarm02.R", "lowerarm02.R"))
        _set_bone_local_xyz(rig, "wrist.L", 4.0, 0.0, 0.0, 1, pq); _set_bone_local_xyz(rig, "wrist.R", 4.0, 0.0, 0.0, 1, pq)
        bpy.context.view_layer.update()
        rest_q = {bn: rig.pose.bones[bn].rotation_quaternion.copy().normalized() for bn in ("upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R") if bn in rig.pose.bones}

        for fr in tucked_kfs:
            for bn, qb in rest_q.items():
                pb, q = rig.pose.bones[bn], qb.copy()
                if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
                    q = -q
                pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
                pb.keyframe_insert("rotation_quaternion", frame=int(fr))
            _set_finger_dip_gesture(rig, C, 0.0, fr, pq, "R")
            _set_finger_dip_gesture(rig, C, 0.0, fr, pq, "L")

        last_w_b2, last_w_b6 = None, None
        for fr in active_kfs:
            scene.frame_set(fr); bpy.context.view_layer.update()
            ff = float(fr)
            fl_env = 0.0
            if ff >= float(f_imp):
                dt = (ff - float(f_imp)) / 60.0
                fl_env = math.exp(-3.2 * dt) * math.sin(min(math.pi, dt * 16.0)) + 0.35 * (1.0 - math.exp(-5.0 * dt))
            br_l = 0.004 * math.sin(ff * 0.045)
            wL_cur = rest_wL + Vector((0.018 * fl_env, -0.010 * fl_env, 0.022 * fl_env + br_l))
            RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.L", "lowerarm01.L", "wrist.L", wL_cur, rest_pL, twist_names=("upperarm02.L", "lowerarm02.L"), prev_quats=pq, frame=fr)
            _set_bone_local_xyz(rig, "wrist.L", 4.0 - 6.0 * fl_env, 0.0, 0.0, fr, pq)
            _set_finger_dip_gesture(rig, C, 0.0, fr, pq, "L")

            if fr <= 376:
                # Beat 2: Relaxed natural elbow BELOW shoulder + vertical index dip into dish center + smooth exit!
                w_in = C.smoothstep(183.0, 198.0, ff)
                w_out = C.smoothstep(340.0, 376.0, ff)
                w_act = w_in * (1.0 - w_out)
                dip_d = C.dip_depth_at(ff)
                glide = math.sin(math.pi * C.clamp01((ff - 210.0) / 106.0)) if 210.0 <= ff <= 316.0 else 0.0
                z_tip = C.lerp(C.DISH_LIQUID_Z + 0.062, C.DISH_LIQUID_Z - 0.010, dip_d)
                tip_tgt = Vector((C.DISH_DIP_PT[0] - 0.008 * glide, C.DISH_DIP_PT[1] - 0.006 * glide, z_tip))
                _set_finger_dip_gesture(rig, C, w_act, fr, pq, "R")
                pole_w = Vector((-0.10, 0.42, 1.24))  # Strictly below shoulder height!
                if w_out > 0.01:
                    w0 = last_w_b2 if last_w_b2 is not None else (tip_tgt + Vector((0.005, 0.055, 0.140)))
                    w_lift = Vector((C.DISH_DIP_PT[0] + 0.010, C.DISH_DIP_PT[1] + 0.130, C.DISH_LIQUID_Z + 0.215))
                    u_mid, u_end = C.smoothstep(340.0, 358.0, ff), C.smoothstep(354.0, 376.0, ff)
                    w_cur = w0.lerp(w_lift, u_mid).lerp(rest_wR, u_end)
                    p_cur = pole_w.lerp(rest_pR, u_end)
                    RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", w_cur, p_cur, twist_names=("upperarm02.R", "lowerarm02.R"), prev_quats=pq, frame=fr)
                    _set_bone_local_xyz(rig, "lowerarm02.R", 0.0, -10.0 * w_act, 0.0, fr, pq)
                    _set_bone_local_xyz(rig, "wrist.R", C.lerp(4.0, -28.0, w_act), 0.0, 0.0, fr, pq)
                else:
                    w_tgt = tip_tgt + Vector((0.005, 0.055, 0.145))
                    for _it in range(5):
                        RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", w_tgt, pole_w, twist_names=("upperarm02.R", "lowerarm02.R"), prev_quats=pq, frame=fr)
                        _set_bone_local_xyz(rig, "lowerarm02.R", 0.0, -10.0 * w_act, 0.0, fr, pq)
                        _set_bone_local_xyz(rig, "wrist.R", -28.0 * w_act, 0.0, 0.0, fr, pq)
                        bpy.context.view_layer.update()
                        err = tip_tgt - (rig.matrix_world @ rig.pose.bones["finger2-3.R"].tail)
                        if err.length < 0.0012:
                            break
                        w_tgt = Vector((w_tgt.x + err.x * 0.85, w_tgt.y + err.y * 0.85, max(1.035, w_tgt.z + err.z * 0.85)))
                    last_w_b2 = w_tgt.copy()
            elif fr <= 1262:
                # Beat 6A: Elbow STRICTLY BELOW shoulder (Z~1.24m), finger in oobleck center through f=1218, high-arc withdrawal clear of rear rim at f=1230!
                w_in = C.smoothstep(1143.0, 1154.0, ff)
                w_ret = C.smoothstep(1220.0, 1260.0, ff)
                w_curl = 1.0 - C.smoothstep(1218.0, 1230.0, ff)
                w_act = w_in * w_curl
                tap_d = C.tank_tap_depth_at(ff)
                glide6 = 0.006 * math.sin(math.pi * C.clamp01((ff - 1164.0) / 54.0)) if 1164.0 <= ff <= 1218.0 else 0.0
                z_tip = C.lerp(C.Z_LIQUID_TOP + 0.048, C.Z_LIQUID_TOP - 0.009, tap_d)
                tip_tgt = Vector((C.TANK_TAP_PT[0] - glide6, C.TANK_TAP_PT[1] + 0.004 * glide6, z_tip))
                _set_finger_dip_gesture(rig, C, w_act, fr, pq, "R")
                pole_t = Vector((-0.18, 0.34, 1.10))  # Natural relaxed elbow strictly <= 1.32m (well BELOW shoulder 1.40m!)
                if w_ret > 0.01:
                    w0 = last_w_b6 if last_w_b6 is not None else Vector((tip_tgt.x + 0.012, tip_tgt.y + 0.080, 1.235))
                    # Stage 1 (1220..1234): Lift cleanly UP above rear rim (Z=1.280) BEFORE moving past Y=0.172!
                    w_up = Vector((0.020, 0.095, 1.280))
                    # Stage 2 (1232..1248): Sweep cleanly OVER rear glass rim (Z=1.255 at Y=0.30, >=70mm clear of post!)
                    w_over = Vector((0.105, 0.300, 1.255))
                    u1, u2, u3 = C.smoothstep(1220.0, 1232.0, ff), C.smoothstep(1228.0, 1244.0, ff), C.smoothstep(1242.0, 1260.0, ff)
                    w_cur = w0.lerp(w_up, u1).lerp(w_over, u2).lerp(rest_wR, u3)
                    p_cur = pole_t.lerp(rest_pR, u2 * 0.5 + u3 * 0.5)
                    RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", w_cur, p_cur, twist_names=("upperarm02.R", "lowerarm02.R"), prev_quats=pq, frame=fr)
                    _set_bone_local_xyz(rig, "lowerarm02.R", 0.0, -8.0 * w_act, 0.0, fr, pq)
                    _set_bone_local_xyz(rig, "wrist.R", C.lerp(8.0, -24.0, w_act), 0.0, 0.0, fr, pq)
                else:
                    w_tgt = Vector((tip_tgt.x + 0.012, tip_tgt.y + 0.080, max(1.200, tip_tgt.z + 0.132)))
                    for _it in range(6):
                        RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", w_tgt, pole_t, twist_names=("upperarm02.R", "lowerarm02.R"), prev_quats=pq, frame=fr)
                        _set_bone_local_xyz(rig, "lowerarm02.R", 0.0, -8.0 * w_act, 0.0, fr, pq)
                        _set_bone_local_xyz(rig, "wrist.R", -24.0 * w_act, 0.0, 0.0, fr, pq)
                        bpy.context.view_layer.update()
                        err = tip_tgt - (rig.matrix_world @ rig.pose.bones["finger2-3.R"].tail)
                        if err.length < 0.0012:
                            break
                        w_tgt = Vector((w_tgt.x + err.x * 0.85, w_tgt.y + err.y * 0.85, max(1.195, w_tgt.z + err.z * 0.85)))
                    last_w_b6 = w_tgt.copy()
            else:
                wR_cur = rest_wR + Vector((-0.018 * fl_env, -0.010 * fl_env, 0.022 * fl_env + br_l))
                RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", wR_cur, rest_pR, twist_names=("upperarm02.R", "lowerarm02.R"), prev_quats=pq, frame=fr)
                _set_bone_local_xyz(rig, "wrist.R", 4.0 - 6.0 * fl_env, 0.0, 0.0, fr, pq)
                _set_finger_dip_gesture(rig, C, 0.0, fr, pq, "R")

            if fr in (240, 270, 1170, 1215, 1230, 1271, 1272, 1320):
                bpy.context.view_layer.update()
                tp = rig.matrix_world @ rig.pose.bones["finger2-3.R"].tail
                probe_pts[f"f{fr}"] = (round(tp.x, 4), round(tp.y, 4), round(tp.z, 4))
    finally:
        for m, sv in saved_mods:
            m.show_viewport = sv
        for o, hv in saved_cv:
            o.hide_viewport = hv

    # Attach glossy wet oobleck fingertip glaze shell rigidly to finger2-3.R (f=204..360 & f=1162..1234)!
    if "finger2-3.R" in rig.pose.bones:
        import bmesh, p30_shaders_optics as P30SH  # type: ignore[import-not-found]
        if (old_wc := bpy.data.objects.get("P30_FingerWetCoat")) is not None:
            bpy.data.objects.remove(old_wc, do_unlink=True)
        bm_wc = bmesh.new()
        n_r, n_s, rings_w = 14, 24, []
        for ir in range(n_r):
            u = ir / float(n_r - 1)
            yv = -0.002 + 0.022 * u
            # Smooth teardrop wet oobleck fingertip coat hugging distal phalanx + subtle drip bead at tip
            rad = 0.0086 * math.sin(max(0.06, min(0.96, u)) * math.pi * 0.82) * (1.08 - 0.14 * u)
            rings_w.append([bm_wc.verts.new((rad * math.cos(math.tau * k / n_s), yv, rad * 0.88 * math.sin(math.tau * k / n_s))) for k in range(n_s)])
        for ir in range(n_r - 1):
            for k in range(n_s):
                bm_wc.faces.new((rings_w[ir][k], rings_w[ir][(k + 1) % n_s], rings_w[ir + 1][(k + 1) % n_s], rings_w[ir + 1][k]))
        bm_wc.faces.new(list(reversed(rings_w[0]))); bm_wc.faces.new(rings_w[-1])
        me_wc = bpy.data.meshes.new("Mesh_P30_FingerWetCoat")
        m_wc = P30SH.build_finger_wet_coat_mat("Mat_P30_FingerWetCoat")
        me_wc.materials.append(m_wc)
        for f_bm in bm_wc.faces: f_bm.smooth = True
        bmesh.ops.recalc_face_normals(bm_wc, faces=list(bm_wc.faces)); bm_wc.to_mesh(me_wc); bm_wc.free()
        ob_wc = bpy.data.objects.new("P30_FingerWetCoat", me_wc)
        ob_wc.parent, ob_wc.parent_type, ob_wc.parent_bone = rig, "BONE", "finger2-3.R"
        ob_wc.location = Vector((0.0, -0.015, 0.0))
        ob_wc.visible_shadow = False
        scene.collection.objects.link(ob_wc)
        SA.keyframe_visibility(ob_wc, [(204, 360), (1162, 1232)], total_frames=tf)

    # Natural somatic blinks in Beat 2A (f=216..224, distinct from f=195/240!) & Beat 6A (f=1188..1196)
    if body and body.data and body.data.shape_keys and "FACS_Blink_Both" in body.data.shape_keys.key_blocks:
        kb_bl = body.data.shape_keys.key_blocks["FACS_Blink_Both"]
        for b0 in (216, 1188):
            for fr_b, val_b in ((b0 - 1, 0.0), (b0 + 2, 0.94), (b0 + 4, 0.45), (b0 + 8, 0.0)):
                kb_bl.value = val_b; kb_bl.keyframe_insert("value", frame=fr_b)
            for bn in ("orbicularis03.L", "orbicularis03.R"):
                for fr_b, rx_b in ((b0 - 1, 0.3), (b0 + 2, 14.0), (b0 + 8, 0.3)):
                    _set_bone_xyz(rig, bn, rx_b, 0.0, 0.0, fr_b, pq)

    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[c for c in C.HARD_CUT_PRE_FRAMES if c != 1271])
    return probe_pts


def move_actor_off_firing_line(rig: Any, C: Any) -> None:
    """Keep actor safely off the firing line during Bullet-Cam & non-hero beats (f1..182, f377..1142 — zero head slice!)."""
    if rig is None:
        return
    off_p, on_p, tf = Vector(C.HERO_OFFLINE_POS), Vector(C.HERO_ROOT_POS), int(C.TOTAL_FRAMES)
    for fr, p in ((1, off_p), (182, off_p), (183, on_p), (376, on_p), (377, off_p), (1142, off_p), (1143, on_p), (tf, on_p)):
        rig.location = p
        rig.keyframe_insert("location", frame=fr)
    V7HH.set_const_fcurves(rig, ("location",))


def refine_shot2_bullet_cam(scene: Any, cam_obj: Any, C: Any) -> None:
    """Prevent Shot-2 Bullet-Cam (f=576..593) from crashing straight into a flat tank face (zero whiteout!)."""
    if cam_obj is None or cam_obj.data is None:
        return
    use_q = cam_obj.rotation_mode == "QUATERNION"
    scene.frame_set(575); bpy.context.view_layer.update()
    loc0, lens0 = cam_obj.location.copy(), float(cam_obj.data.lens)
    tgt0 = Vector(C.bullet_pos_at(575.0)) + Vector((0.0, 0.14, -0.01))
    prev_q = cam_obj.rotation_quaternion.copy() if use_q else None
    prev_e = cam_obj.rotation_euler.copy() if not use_q else None

    for fr in range(576, 594):
        u = C.smoothstep(576.0, 592.0, float(fr))
        bp = Vector(C.bullet_pos_at(float(fr)))
        loc = loc0.lerp(Vector((0.24, -0.60, 1.115)), u)
        tgt = tgt0.lerp(Vector((0.0, C.Y_TANK_FRONT + 0.018, C.Z_LINE)), u)
        q = (tgt - loc).normalized().to_track_quat("-Z", "Y")
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q, cam_obj.location = q.copy(), loc
        cam_obj.keyframe_insert("location", frame=fr)
        if use_q:
            cam_obj.rotation_quaternion = q; cam_obj.keyframe_insert("rotation_quaternion", frame=fr)
        else:
            eu = q.to_euler(cam_obj.rotation_mode, prev_e) if prev_e is not None else q.to_euler(cam_obj.rotation_mode)
            prev_e, cam_obj.rotation_euler = eu.copy(), eu; cam_obj.keyframe_insert("rotation_euler", frame=fr)
        cam_obj.data.lens, cam_obj.data.dof.aperture_fstop = C.lerp(lens0, 34.0, u), 5.6
        cam_obj.data.dof.focus_distance = max(0.15, (bp - loc).length)
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"):
            cam_obj.data.keyframe_insert(dp, frame=fr)
    V7HH.set_const_fcurves(cam_obj, ("location", "rotation_euler", "rotation_quaternion"), {593})
    V7HH.set_const_fcurves(cam_obj.data, ("lens", "dof.aperture_fstop", "dof.focus_distance"), {593})


def refine_headshot_tank_and_flash(scene: Any, cam_obj: Any, C: Any) -> None:
    """Seamless continuous single-take Beat 6A->6B camera across f=1271->1272 (ZERO micro jump-cut!) + f=1275 impact shake."""
    f_shot, tf = int(C.EV["headshot_fire"]), int(C.TOTAL_FRAMES)
    f_imp = min(tf, f_shot + 3)
    if (br := bpy.data.objects.get("L_V6_HeadBulletRim")) is not None and br.data:
        br.data.energy = 2.8
    if cam_obj is None or cam_obj.data is None:
        return
    f_pre, use_q = f_shot - 1, (cam_obj.rotation_mode == "QUATERNION")
    scene.frame_set(f_pre); bpy.context.view_layer.update()
    prev_q = cam_obj.rotation_quaternion.copy() if use_q else None
    prev_e = cam_obj.rotation_euler.copy() if not use_q else None
    V7HH.clear_fcurves_from(cam_obj, f_shot, ("location", "rotation_euler", "rotation_quaternion"))
    V7HH.clear_fcurves_from(cam_obj.data, f_shot, ("lens", "dof.focus_distance", "dof.aperture_fstop"))
    # Ensure f_pre itself uses smooth BEZIER (NOT CONSTANT) so 1271->1272 has ZERO jump-cut!
    for fr in sorted(set(range(f_shot, min(tf, f_imp + 16) + 1)) | {min(tf, f_imp + 26), tf}):
        loc_t, tgt_t, lens, fs, foc, _roll = C._raw_camera_pose(float(fr))
        loc_b, tgt_b = Vector(loc_t), Vector(tgt_t)
        fwd = (tgt_b - loc_b).normalized()
        q = fwd.to_track_quat("-Z", "Y")
        if f_imp <= fr <= f_imp + 12:
            dt = float(fr - f_imp); u = dt / 12.0; env = math.exp(-3.1 * u) * (1.0 - u)
            sx, sy, sz, sr = 0.009 * env * math.sin(dt * 1.95 + 0.4), 0.007 * env * math.sin(dt * 2.55 + 1.3), -0.006 * env * math.sin(dt * 1.45), 0.008 * env * math.sin(dt * 2.2)
            loc_b = loc_b + (q @ Vector((1, 0, 0))) * sx + (q @ Vector((0, 1, 0))) * sy + fwd * sz
            q = (Matrix.Rotation(sr, 3, fwd).to_quaternion() @ q).normalized()
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q, cam_obj.location = q.copy(), loc_b
        cam_obj.keyframe_insert("location", frame=fr)
        if use_q:
            cam_obj.rotation_quaternion = q; cam_obj.keyframe_insert("rotation_quaternion", frame=fr)
        else:
            eu = q.to_euler(cam_obj.rotation_mode, prev_e) if prev_e is not None else q.to_euler(cam_obj.rotation_mode)
            prev_e, cam_obj.rotation_euler = eu.copy(), eu; cam_obj.keyframe_insert("rotation_euler", frame=fr)
        cam_obj.data.lens, cam_obj.data.dof.aperture_fstop, cam_obj.data.dof.focus_distance = float(lens), float(fs), max(0.25, float(foc))
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"):
            cam_obj.data.keyframe_insert(dp, frame=fr)
    SA.set_fcurve_interp(cam_obj, "BEZIER", handle_type="AUTO_CLAMPED", frames=[f_pre, f_shot])
    SA.set_fcurve_interp(cam_obj.data, "BEZIER", handle_type="AUTO_CLAMPED", frames=[f_pre, f_shot])
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
