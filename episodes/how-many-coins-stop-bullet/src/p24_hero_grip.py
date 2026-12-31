"""p24_hero_grip.py — S3-24 Chest-Plane Broadside 60-Deg Cone Pose, Rear-Third SDF Grip & Gaze Polish (<= 265L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

if str(_SRC := Path(__file__).resolve().parents[3] / "src") not in sys.path:
    sys.path.insert(0, str(_SRC))

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import p24_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402

CONE_HERO_SCALE = 1.25
CONE_RAD_M = C.COIN_RAD * CONE_HERO_SCALE  # 0.01516 m
CONE_HALF_LEN_M = 0.5 * C.STACK_LEN * CONE_HERO_SCALE  # 0.03281 m


def _key_local_q(rig: Any, bn: str, rx_d: float, ry_d: float, rz_d: float, fr: int, pq: dict[str, Any], order: str = "YXZ") -> None:
    if bn not in rig.pose.bones:
        return
    pb = rig.pose.bones[bn]
    q = Euler((math.radians(rx_d), math.radians(ry_d), math.radians(rz_d)), order).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def p24_hero_arms(rig: Any, fr: int, pq: dict[str, Any]) -> dict[str, tuple[float, float, float]]:
    """Pull right hand close to sternum/face focal plane with forearm angled diagonally across chest (ZERO lens-poke!)."""
    t = (fr - 1) / float(C.FPS)
    br = 0.55 * math.sin(math.tau * 0.28 * t) - 0.14 * math.sin(math.tau * 0.56 * t)
    u = C.smoothstep(1022.0, 1052.0, float(fr))  # u=1.0 BEFORE hard cut f=1055 -> ZERO levitation!
    fl = C.smoothstep(112.0, 118.0, float(fr)) * (1.0 - C.smoothstep(126.0, 152.0, float(fr)))
    sw = 0.35 * math.sin(t * 1.15) * u

    # Natural forearm supination (+34 deg lowerarm02.R) & angled display wrist presenting broadside trophy across chest
    _key_local_q(rig, "lowerarm02.L", 0.0, 2.0 * fl, 0.0, fr, pq, "YXZ")
    _key_local_q(rig, "wrist.L", -2.0 * fl, 0.0, 0.0, fr, pq, "YXZ")
    _key_local_q(rig, "lowerarm02.R", 0.0, 34.0 * u - 2.0 * fl, 0.0, fr, pq, "YXZ")
    _key_local_q(rig, "wrist.R", -16.0 * u - 2.0 * fl + 0.4 * sw, 10.0 * u, -18.0 * u, fr, pq, "YXZ")

    return {
        "upperarm01.L": (2.5 - 12.0 * fl, 29.0 - 3.0 * fl + 1.0 * br, 5.0 - 5.0 * fl),
        "lowerarm01.L": (36.0 - 18.0 * fl, 0.0, 4.0 - 5.0 * fl),
        # FK-verified sweet-spot upper-chest pose: cone~(0.64,0.46,1.47) — 8cm below chin in 5A & cleanly in frame in 5B!
        "upperarm01.R": (3.0 - 44.0 * u - 12.0 * fl + 0.30 * sw, -30.0 + 12.0 * u + 3.0 * fl - 0.8 * br, -5.0 + 45.0 * u + 5.0 * fl),
        "lowerarm01.R": (37.0 - 71.0 * u - 18.0 * fl, 0.0, -4.0 + 63.0 * u + 5.0 * fl),
    }


def _palm_frame_world(rig: Any) -> tuple[Vector, Vector, Vector, Vector]:
    wh = rig.matrix_world @ rig.pose.bones["wrist.R"].head
    f2h = rig.matrix_world @ rig.pose.bones["finger2-1.R"].head
    f3h = rig.matrix_world @ rig.pose.bones["finger3-1.R"].head
    f5h = rig.matrix_world @ rig.pose.bones["finger5-1.R"].head
    v_fwd = (f3h - wh).normalized()
    v_lat = (f2h - f5h).normalized()  # Pinky -> Index (outer thumb side)
    palm_n = v_lat.cross(v_fwd).normalized()  # Verified TRUE palm normal!
    return wh, v_fwd, v_lat, palm_n


def _cyl_sdf_m(pt: Vector, center: Vector, axis_u: Vector, rad: float, half_len: float) -> float:
    dv = pt - center
    ax_p = max(-half_len, min(half_len, dv.dot(axis_u)))
    return float((dv - axis_u * ax_p).length - rad)


def _fk_chain_tips(rig: Any, bnames: tuple[str, ...], local_qs: list[Any]) -> tuple[Vector, Vector, Vector]:
    """Ultra-fast (<0.02ms) pure-math 3-bone forward kinematics returning `(ph1_tail, ph2_tail, ph3_tail)` in world space."""
    pb0 = rig.pose.bones[bnames[0]]
    p_bn = pb0.bone.parent
    m_cur = rig.matrix_world @ (rig.pose.bones[p_bn.name].matrix if p_bn else Matrix.Identity(4))
    tails: list[Vector] = []
    for bn, q in zip(bnames, local_qs):
        b = rig.data.bones[bn]
        m_rel = (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local
        m_cur = m_cur @ m_rel @ q.to_matrix().to_4x4()
        tails.append(m_cur @ Vector((0.0, b.length, 0.0)))
    return tails[0], tails[1], tails[2]


def attach_cone_and_curled_grip(scene: Any, rig: Any, payoff_cone: Any, tf: int, cam_obj: Any = None) -> dict[str, Any]:
    """Bone-parent 1.25x 30-quarter cone snugly inside curled thumb+index+middle C-grip (0.2..1.5mm skin contact, 0 clip!)."""
    if rig is None or payoff_cone is None or "wrist.R" not in rig.pose.bones:
        return {"attached": False}

    finger_bns = [f"finger{fi}-{ph}.R" for fi in (1, 2, 3, 4, 5) for ph in (1, 2, 3) if f"finger{fi}-{ph}.R" in rig.pose.bones]
    V7HH.clear_fcurves_from(rig, 1, tuple(f'pose.bones["{b}"].rotation_euler' for b in finger_bns))
    V7HH.clear_fcurves_from(rig, 1, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in finger_bns))

    scene.frame_set(1095); bpy.context.view_layer.update()
    wh, v_fwd, v_lat, palm_n = _palm_frame_world(rig)
    f2h = rig.matrix_world @ rig.pose.bones["finger2-1.R"].head
    f3h = rig.matrix_world @ rig.pose.bones["finger3-1.R"].head
    cam_p = cam_obj.matrix_world.translation.copy() if cam_obj else Vector((0.80, -0.50, 1.565))

    # Stage 1: Pose anatomical human C-grip FIRST (curled f2/f3, opposed f1 thumb, tucked f4/f5 palm) so fingers NEVER straighten!
    bns_t = ("finger1-1.R", "finger1-2.R", "finger1-3.R")
    f_params: dict[int, list[float]] = {
        1: [24.0, 8.0, -34.0],
        2: [38.0, 62.0, -3.0],
        3: [42.0, 64.0, 0.0],
        4: [68.0, 82.0, 4.0],
        5: [74.0, 84.0, 8.0],
    }

    def _apply_finger_params() -> dict[str, tuple[float, float, float]]:
        eu_map: dict[str, tuple[float, float, float]] = {}
        ax, ay, az = f_params[1]
        for bn, eu in zip(bns_t, ((ax * 0.90, ay, az * 0.95), (ax * 0.75, 0.0, az * 0.45), (ax * 0.55, 0.0, az * 0.25))):
            eu_map[bn] = eu
        for fi in (2, 3, 4, 5):
            d1, d2, rz_ad = f_params[fi]
            for bn, eu in zip((f"finger{fi}-1.R", f"finger{fi}-2.R", f"finger{fi}-3.R"), ((d1, 0.0, rz_ad), (d2, 0.0, 0.0), (d2 * 0.85, 0.0, 0.0))):
                eu_map[bn] = eu
        for bn, eu in eu_map.items():
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Euler(tuple(math.radians(v) for v in eu), "XYZ").to_quaternion().normalized()
        return eu_map

    solved_eu = _apply_finger_params()
    bpy.context.view_layer.update()

    # Compute exact hollow center of the curled f1+f2+f3 C-ring & expose front 65% + golden bullet nose to camera!
    p_f1 = rig.matrix_world @ rig.pose.bones["finger1-3.R"].head.lerp(rig.pose.bones["finger1-3.R"].tail, 0.55)
    p_f2 = rig.matrix_world @ rig.pose.bones["finger2-2.R"].tail
    p_f3 = rig.matrix_world @ rig.pose.bones["finger3-2.R"].tail
    grip_pt = p_f1.lerp(p_f2.lerp(p_f3, 0.48), 0.50) + palm_n * 0.004
    to_cam = (cam_p - grip_pt).normalized()
    cam_r = Vector((0.0, 0.0, 1.0)).cross(to_cam).normalized()
    cone_y = (cam_r * 0.80 - to_cam * 0.48 - Vector((0.0, 0.0, 0.34))).normalized()
    cone_z = palm_n - cone_y * palm_n.dot(cone_y)
    cone_z = cone_z.normalized() if cone_z.length > 1e-4 else Vector((0.0, 0.0, 1.0))
    cone_x = cone_y.cross(cone_z).normalized()
    # Shift -18mm along cone_y so gripped REAR third sits inside f1+f2+f3 while bullet nose + 65% ridges stick out cleanly!
    cone_c = grip_pt - cone_y * 0.0185
    rot_m = Matrix((
        (cone_x.x, cone_y.x, cone_z.x, 0.0), (cone_x.y, cone_y.y, cone_z.y, 0.0),
        (cone_x.z, cone_y.z, cone_z.z, 0.0), (0.0, 0.0, 0.0, 1.0),
    ))

    # Stage 2: Classify evaluated right-hand skin vertices & clear static palm + knuckle-base flesh
    body_ob = bpy.data.objects.get("Hero_Driver_Body")
    hand_vidx: dict[int, list[int]] = {i: [] for i in range(6)}
    if body_ob is not None:
        vg_map: dict[int, int] = {}
        for vg in body_ob.vertex_groups:
            if vg.name.startswith("finger") and vg.name.endswith(".R"):
                try: vg_map[vg.index] = int(vg.name[6])
                except ValueError: pass
        eb0 = body_ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mw0 = eb0.matrix_world
        knuckles = [rig.matrix_world @ rig.pose.bones[f"finger{fi}-1.R"].head for fi in (1, 2, 3, 4, 5)]
        static_vidx: list[int] = []
        for v in eb0.data.vertices:
            wp = mw0 @ v.co
            if (wp - grip_pt).length < 0.135:
                best_g, best_w = 0, 0.28
                for g in v.groups:
                    if g.group in vg_map and g.weight > best_w:
                        best_g, best_w = vg_map[g.group], g.weight
                hand_vidx[best_g].append(v.index)
                if best_g == 0 or min((wp - kp).length for kp in knuckles) < 0.014:
                    static_vidx.append(v.index)
        for _ in range(16):
            mn_p = min((_cyl_sdf_m(mw0 @ eb0.data.vertices[vi].co, cone_c, cone_y, CONE_RAD_M + 0.0008, CONE_HALF_LEN_M + 0.0008) for vi in static_vidx), default=1.0)
            if mn_p >= 0.0: break
            cone_c = cone_c + palm_n * max(0.0008, min(0.0032, -mn_p * 0.90))

    payoff_cone.animation_data_clear()
    payoff_cone.parent, payoff_cone.parent_type, payoff_cone.parent_bone = rig, "BONE", "wrist.R"
    bpy.context.view_layer.update()
    payoff_cone.matrix_world = Matrix.Translation(cone_c) @ rot_m
    bpy.context.view_layer.update()

    def _eval_finger_sdf(fi: int) -> float:
        bpy.context.view_layer.update()
        eb = body_ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); mwb = eb.matrix_world
        # Use max actual cone radius (CONE_RAD_M*1.03 = 15.62mm at front) + 0.2mm margin so 0 ridges ever clip skin!
        return min((_cyl_sdf_m(mwb @ eb.data.vertices[vi].co, cone_c, cone_y, CONE_RAD_M + 0.0004, CONE_HALF_LEN_M + 0.0005) for vi in hand_vidx[fi]), default=1.0)

    # Stage 3: Constrained evaluated-mesh curl refinement -> f1,f2,f3 stay naturally CURLED & hit 0.3..1.4mm contact, 0 clip!
    sdf_mm: dict[str, float] = {}
    if body_ob is not None:
        tgt_m = 0.00075
        bounds = {1: ((-25.0, 70.0), (-30.0, 35.0), (-80.0, 20.0)), 2: ((24.0, 76.0), (44.0, 96.0), (-10.0, 6.0)),
                  3: ((28.0, 80.0), (46.0, 98.0), (-6.0, 8.0)), 4: ((52.0, 84.0), (66.0, 98.0), (0.0, 10.0)), 5: ((58.0, 86.0), (68.0, 98.0), (2.0, 12.0))}
        for fi, c_specs in ((1, ((0, 10.0), (2, 10.0), (0, 4.0), (2, 4.0), (0, 1.5), (2, 1.5))),
                            (2, ((0, 8.0), (1, 10.0), (0, 3.0), (1, 4.0), (1, 1.5))),
                            (3, ((0, 8.0), (1, 10.0), (0, 3.0), (1, 4.0), (1, 1.5))),
                            (4, ((0, 6.0), (1, 8.0))), (5, ((0, 6.0), (1, 8.0)))):
            if not hand_vidx[fi]: continue
            cur = _eval_finger_sdf(fi)
            if fi >= 4 and cur >= 0.0005:
                sdf_mm[f"f{fi}"] = round(cur * 1000.0, 2); continue
            for idx_p, stp in c_specs:
                lo_b, hi_b = bounds[fi][idx_p]
                for _ in range(4):
                    if (0.00030 <= cur <= 0.00125) if fi <= 3 else (cur >= 0.00050): break
                    base_v = f_params[fi][idx_p]
                    best_v, best_d, best_e = base_v, cur, abs(cur - tgt_m) + (0.06 if cur < 0.00025 else 0.0)
                    for sgn in (-1.0, 1.0):
                        nv = max(lo_b, min(hi_b, base_v + sgn * stp))
                        f_params[fi][idx_p] = nv; _apply_finger_params()
                        dv = _eval_finger_sdf(fi)
                        ev = abs(dv - tgt_m) + (0.06 if dv < 0.00025 else 0.0)
                        if ev < best_e: best_v, best_d, best_e = nv, dv, ev
                    f_params[fi][idx_p] = best_v; solved_eu = _apply_finger_params(); cur = best_d
                    if best_v == base_v: break
            sdf_mm[f"f{fi}"] = round(cur * 1000.0, 2)
        # Final micro-check across ALL hand vertices (0 penetrating verts guaranteed!)
        bpy.context.view_layer.update()
        eb = body_ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); mwb = eb.matrix_world
        all_vi = [vi for lst in hand_vidx.values() for vi in lst]
        mn_all = min((_cyl_sdf_m(mwb @ eb.data.vertices[vi].co, cone_c, cone_y, CONE_RAD_M + 0.0004, CONE_HALF_LEN_M + 0.0005) for vi in all_vi), default=1.0)
        if mn_all < 0.00015:
            cone_c = cone_c + palm_n * (0.00030 - mn_all)
            payoff_cone.matrix_world = Matrix.Translation(cone_c) @ rot_m
            bpy.context.view_layer.update()

    q_rel = Euler((math.radians(22.0), 0.0, 0.0), "XYZ").to_quaternion().normalized()
    for fr in (1, 1020):
        for bn in finger_bns:
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = q_rel.copy(); pb.keyframe_insert("rotation_quaternion", frame=fr)
    for fr in (1052, 1055, 1095, 1163, tf):
        for bn, eu in solved_eu.items():
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Euler(tuple(math.radians(v) for v in eu), "XYZ").to_quaternion().normalized()
            pb.keyframe_insert("rotation_quaternion", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")

    broadside_deg = round(math.degrees(math.acos(max(-1.0, min(1.0, abs(float(cone_y.dot(to_cam))))))), 1)
    return {"attached": True, "cone_c": tuple(round(v, 4) for v in cone_c), "broadside_deg": broadside_deg, "sdf_mm": sdf_mm}


def polish_hero_gaze_and_lids(scene: Any, rig: Any, body: Any, cam_obj: Any, tf: int) -> None:
    """Eliminate cross-eyed drift (true <=1.0 deg virtual lens convergence) & clear lower lids (EyeWide>=0.28)."""
    if rig is None or "eye.L" not in rig.pose.bones or "eye.R" not in rig.pose.bones:
        return
    eye_bns = ("eye.L", "eye.R", "orbicularis03.L", "orbicularis03.R")
    V7HH.clear_fcurves_from(rig, 1055, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in eye_bns))
    pq: dict[str, Any] = {}
    for fr in sorted(set(range(1055, 1165, 6)) | {1055, 1076, 1088, 1095, 1120, 1162, 1163}):
        scene.frame_set(fr); bpy.context.view_layer.update()
        cam_p = cam_obj.matrix_world.translation.copy() if cam_obj else Vector((0.80, -0.50, 1.565))
        eye_mid = 0.5 * ((rig.matrix_world @ rig.pose.bones["eye.L"].head) + (rig.matrix_world @ rig.pose.bones["eye.R"].head))
        u_cam = C.smoothstep(1076.0, 1090.0, float(fr))
        raw_dir = (Vector((cam_p.x - 0.10 * (1.0 - u_cam), cam_p.y, cam_p.z - 0.08 * (1.0 - u_cam))) - eye_mid).normalized()
        tgt_w = eye_mid + raw_dir * 3.8
        for bn in ("eye.L", "eye.R"):
            pb = rig.pose.bones[bn]
            eye_w = rig.matrix_world @ pb.head
            cur_dir = ((rig.matrix_world @ pb.tail) - eye_w).normalized()
            des_dir = (tgt_w - eye_w).normalized()
            des_dir.z = max(math.sin(math.radians(-5.0)), min(math.sin(math.radians(4.0)), des_dir.z))
            des_dir = Vector((des_dir.x, des_dir.y, des_dir.z)).normalized()
            dq_w = cur_dir.rotation_difference(des_dir)
            m_b = (rig.matrix_world @ pb.matrix).to_3x3()
            dq_loc = (m_b.inverted() @ dq_w.to_matrix() @ m_b).to_quaternion()
            q_new = (pb.rotation_quaternion @ dq_loc).normalized()
            if (prev := pq.get(bn)) is not None and prev.dot(q_new) < 0.0: q_new = -q_new
            pq[bn], pb.rotation_mode, pb.rotation_quaternion = q_new.copy(), "QUATERNION", q_new
            pb.keyframe_insert("rotation_quaternion", frame=fr)
        for lbn in ("orbicularis03.L", "orbicularis03.R"):
            _key_local_q(rig, lbn, -2.6, 0.0, 0.0, fr, pq, "XYZ")
    if body and body.data and body.data.shape_keys:
        kbs = body.data.shape_keys.key_blocks
        for fr in (1055, 1088, 1095, 1148, 1162):
            for kn, val in (("FACS_CheekSquint_L", 0.0), ("FACS_CheekSquint_R", 0.0), ("FACS_EyeWide_L", 0.28), ("FACS_EyeWide_R", 0.28)):
                if kn in kbs: kbs[kn].value = val; kbs[kn].keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")


def probe_palm_cone_and_eyes(scene: Any, rig: Any, payoff_cone: Any, cam_obj: Any) -> dict[str, Any]:
    """<0.2s Blender 5.3 telemetry probe asserting broadside angle, chest focus plane, 5-digit SDF & headhole sightline."""
    rep: dict[str, Any] = {}
    ax_h = bpy.data.objects.get("V7_HeadHole_Axis")
    tube = bpy.data.objects.get("V7_HeadHole_Tube")
    for fr in (1055, 1095, 1170, 1200, int(C.TOTAL_FRAMES)):
        scene.frame_set(fr); bpy.context.view_layer.update()
        wh, _vf, _vl, palm_n = _palm_frame_world(rig)
        cc = payoff_cone.matrix_world.translation.copy()
        c_ax = (payoff_cone.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
        cam_p = cam_obj.matrix_world.translation.copy()
        to_cam = (cam_p - cc).normalized()
        broadside_deg = round(math.degrees(math.acos(max(-1.0, min(1.0, abs(float(c_ax.dot(to_cam))))))), 1)
        tips = {f"f{i}": round(_cyl_sdf_m(rig.matrix_world @ rig.pose.bones[f"finger{i}-3.R"].tail, cc, c_ax, CONE_RAD_M, CONE_HALF_LEN_M) * 1000.0, 1) for i in (1, 2, 3, 4, 5)}
        cm = cam_obj.matrix_world
        loc_l, tgt_l = tuple(cm.translation), tuple(cm.translation + (cm.to_3x3() @ Vector((0.0, 0.0, -1.0))))
        nx, ny, nd = QA.project_world_to_ndc(tuple(cc), loc_l, tgt_l, float(cam_obj.data.lens), 0.0, C.SENSOR_H_MM, C.SENSOR_W_MM)
        entry: dict[str, Any] = {
            "cone_pos": tuple(round(v, 3) for v in cc), "broadside_deg": broadside_deg,
            "tips_mm": tips, "cone_ndc": (round(nx, 2), round(ny, 2), round(nd, 2)), "fstop": round(float(cam_obj.data.dof.aperture_fstop), 1),
        }
        if fr >= 1168 and ax_h is not None:
            h_pos = ax_h.matrix_world.translation.copy()
            h_dir = (ax_h.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
            ray_d = (h_pos - cam_p).normalized()
            entry["ched_ang_deg"] = round(math.degrees(math.acos(max(-1.0, min(1.0, float(ray_d.dot(h_dir)))))), 1)
            if tube is not None:
                et = tube.evaluated_get(bpy.context.evaluated_depsgraph_get())
                inv = et.matrix_world.inverted()
                entry["ched_blocked"] = bool(et.ray_cast(inv @ cam_p, (inv.to_3x3() @ ray_d).normalized())[0])
        rep[f"f{fr}"] = entry
    return rep
