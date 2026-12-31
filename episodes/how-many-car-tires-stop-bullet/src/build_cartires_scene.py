"""build_cartires_scene.py — Master Blender 5.3.0 Assembler for S3-29 Car Tires vs 9mm V7 Overhaul (<= 230L)."""
from __future__ import annotations

import argparse, math, os, sys, time
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import mpfb_characters as MC  # noqa: E402
import p29_contract as C  # noqa: E402
import p29_cutaway_vfx as P29VFX  # noqa: E402
import p29_env_props_teardown as P29ENV  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_rig_ik as RIG_IK  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402
import studio_wave4_core as W4CORE  # noqa: E402
import studio_wave4_hero as W4HERO  # noqa: E402


def _hero_gaze_target(frame: float) -> tuple[float, float]:
    """Smooth, natural (yaw_deg, pitch_deg) eye gaze — tracks each dropping tire in Beat 3, brief Tire #3 glance -> lens!"""
    f = float(frame)
    if f < 396.0: return (6.0, 2.5)
    if f < 522.0:
        # Look left-down at T1 (396..424), UP at dropping T2 (426..446), UP at dropping T3 (470..492), then confident glance to lens!
        u_up2 = math.sin(math.pi * SA.smoothstep(426.0, 448.0, f))
        u_up3 = math.sin(math.pi * SA.smoothstep(470.0, 494.0, f))
        u_end = SA.smoothstep(498.0, 518.0, f)
        yaw = SA.lerp(-8.0, 3.5, u_end) - 3.0 * u_up3
        pitch = SA.lerp(4.0, 0.5, u_end) - 10.0 * max(u_up2, u_up3)
        return (yaw, pitch)
    if f < 1175.0:
        u_cam = SA.smoothstep(1148.0, 1172.0, f)
        return (SA.lerp(-6.5, 2.0, u_cam), SA.lerp(4.5, 0.5, u_cam))
    return (1.5, 0.2)


def _mechanic_arm_pose(rig: Any, fr: int, pq: dict[str, Any]) -> dict[str, tuple[float, float, float]]:
    """Lively Beat-3 reaction arms + weight shift (active bent elbows 45-68deg, zero stiff A-pose); Beat-5A right-arm pat solved by IK."""
    del rig, pq
    t = (fr - 1) / float(C.FPS)
    br = 0.65 * math.sin(math.tau * 0.28 * t)
    imp = sum(math.exp(-((fr - fh) / 8.5) ** 2.0) for fh in (402.0, 448.0, 494.0))
    b3 = SA.smoothstep(394.0, 400.0, float(fr)) * (1.0 - SA.smoothstep(521.0, 526.0, float(fr)))
    sw = b3 * math.sin(math.tau * (fr - 396.0) / 54.0)
    nod = SA.smoothstep(496.0, 516.0, float(fr)) * (1.0 - SA.smoothstep(521.0, 526.0, float(fr)))
    return {
        "upperarm01.L": (4.0 - 15.0 * b3 - 11.0 * imp + 5.5 * sw + 1.2 * br, 30.0 - 6.0 * b3 - 6.0 * imp + 3.2 * sw + 1.2 * br, 3.0 + 10.0 * b3 + 5.5 * nod),
        "lowerarm01.L": (30.0 - 38.0 * b3 - 16.0 * imp + 9.5 * sw - 10.0 * nod, 0.0, 3.5 + 4.5 * b3),
        "lowerarm02.L": (0.0, 2.0 + 16.0 * b3 + 6.0 * imp, 0.0),
        "upperarm01.R": (5.0 - 18.0 * b3 - 13.0 * imp - 6.0 * sw + 7.5 * nod + 1.0 * br, -31.0 + 7.5 * b3 + 6.5 * imp - 3.5 * sw - 1.1 * br, -4.0 - 11.0 * b3 - 5.5 * nod),
        "lowerarm01.R": (29.0 - 44.0 * b3 - 17.0 * imp - 10.5 * sw - 12.0 * nod, 0.0, -3.5 - 5.0 * b3),
        "lowerarm02.R": (0.0, -2.0 - 18.0 * b3 - 6.0 * imp, 0.0),
    }


def _pullback_shot2_tread_approach(scene: Any, cam: Any, C_mod: Any) -> None:
    """Pull Shot-2 Bullet-Cam back & slightly wide on f548..563 so Tire #1 raking-lit tread + garage frame cleanly (ZERO luma=5 slab!)."""
    if cam is None or cam.data is None: return
    use_q = (cam.rotation_mode == "QUATERNION")
    scene.frame_set(547); bpy.context.view_layer.update()
    prev_q = cam.rotation_quaternion.copy() if use_q else cam.rotation_euler.to_quaternion()
    orig: dict[int, tuple[Any, float]] = {}
    for fr in range(548, 564):
        scene.frame_set(fr); bpy.context.view_layer.update()
        orig[fr] = (cam.location.copy(), float(cam.data.lens))
    for fr in range(548, 564):
        w = SA.smoothstep(548.0, 562.0, float(fr))
        bp = Vector(C_mod.bullet_pos_at(float(fr)))
        lo0, ln0 = orig[fr]
        loc = lo0.lerp(Vector((0.175, -0.780, 1.172)), w)
        tgt = bp.lerp(Vector((0.0, C_mod.Y_T1_FRONT, C_mod.Z_LINE)), 0.42 * w)
        q = (tgt - loc).normalized().to_track_quat("-Z", "Y")
        if q.dot(prev_q) < 0.0: q = -q
        prev_q = q.copy(); cam.location = loc; cam.keyframe_insert("location", frame=fr)
        if use_q: cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
        else: cam.rotation_euler = q.to_euler(cam.rotation_mode); cam.keyframe_insert("rotation_euler", frame=fr)
        cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = SA.lerp(ln0, 25.5, w), 7.1, max(0.08, (bp - loc).length)
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam.data.keyframe_insert(dp, frame=fr)
    SA.set_fcurve_interp([cam, cam.data], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp([cam, cam.data], "CONSTANT", frames=list(C_mod.HARD_CUT_PRE_FRAMES))


def _set_flat_open_palm_r(rig: Any, flat_w: float, fr: int, pq: dict[str, Any]) -> None:
    """Relaxed open palm skimming Tire #3 crown (all 4 fingers gently arched flush; thumb world-aligned cleanly inward in IK pass)."""
    for f_idx, c_flat, c_rel, spl in ((2, 3.0, 22.0, 1.4), (3, 3.5, 28.0, 0.3), (4, 4.0, 34.0, -0.5), (5, 4.5, 40.0, -1.4)):
        c = SA.lerp(c_rel, c_flat, flat_w)
        for seg, mult in ((1, 0.42), (2, 0.36), (3, 0.22)):
            bn = f"finger{f_idx}-{seg}.R"
            if bn not in rig.pose.bones or bn not in rig.data.bones: continue
            q = Euler((math.radians(c * mult), 0.0, math.radians((spl * flat_w) if seg == 1 else 0.0)), "XYZ").to_quaternion().normalized()
            RIG_IK._set_pb_quat(rig.pose.bones[bn], q, pq, fr)
    for seg, c_rel in ((1, 6.0), (2, 5.0), (3, 3.0)):
        bn = f"finger1-{seg}.R"
        if bn not in rig.pose.bones or bn not in rig.data.bones: continue
        q = Euler((math.radians(SA.lerp(c_rel, 1.0, flat_w)), 0.0, 0.0), "XYZ").to_quaternion().normalized()
        RIG_IK._set_pb_quat(rig.pose.bones[bn], q, pq, fr)


def _apply_verified_tire3_pat_ik(scene: Any, rig: Any, C_mod: Any) -> dict[str, Any]:
    """World-space 2-bone IK + clavicle reach + 3x3 palm-basis + world-aligned thumb: bent elbow, flush palm & 4 fingers f1140..1210."""
    from mathutils import Quaternion  # type: ignore[import-not-found]
    ctr3 = Vector(C_mod.STACK_TIRE_CENTERS[2])
    z_crown = float(ctr3.z + C_mod.TIRE_RAD + 0.0052)  # 1.4652m exact sculpted top tread crown!
    w_touch = Vector((0.104, 1.474, z_crown + 0.0108))
    w_above = Vector((0.195, 1.535, z_crown + 0.092))
    w_mid_in = Vector((0.145, 1.500, z_crown + 0.068))
    w_lift = Vector((0.235, 1.635, z_crown + 0.072))
    pole_w = rig.matrix_world @ Vector((-0.58, -0.04, 1.04))

    bns = ("clavicle.R", "upperarm01.R", "lowerarm01.R", "lowerarm02.R", "wrist.R")
    f_bns = tuple(f"finger{fi}-{si}.R" for fi in range(1, 6) for si in range(1, 4) if f"finger{fi}-{si}.R" in rig.pose.bones)
    scene.frame_set(1120); bpy.context.view_layer.update()
    rest_q = {bn: rig.pose.bones[bn].rotation_quaternion.copy() for bn in bns if bn in rig.pose.bones}
    rest_w_pos = (rig.matrix_world @ rig.pose.bones["wrist.R"].head).copy()
    V7HH.clear_fcurves_from(rig, 1121, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in bns + f_bns))
    for fr_r in (1122, 1252, 1259):
        for bn, q0 in rest_q.items():
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = q0.copy(); pb.keyframe_insert("rotation_quaternion", frame=fr_r)

    d_nrm = Vector((0.0, 0.05, -0.9987)).normalized()
    d_side = d_nrm.cross(Vector((-0.46, -0.88, 0.02)).normalized()).normalized()
    d_fwd_o = d_side.cross(d_nrm).normalized()
    m_des = Matrix((d_fwd_o, d_side, d_nrm)).transposed()
    d_thumb = (d_fwd_o * 0.92 + Vector((-0.24, -0.10, 0.03))).normalized()
    mr_cl = rig.data.bones["clavicle.R"].matrix_local.to_3x3()
    q_cl_reach = (mr_cl.inverted() @ Euler((math.radians(-6.0), math.radians(4.0), math.radians(15.0)), "XYZ").to_matrix() @ mr_cl).to_quaternion().normalized()

    pq_ik: dict[str, Any] = {bn: q0.copy() for bn, q0 in rest_q.items()}
    min_err = 999.0
    kfs = sorted(set(range(1123, 1251, 2)) | {1123, 1134, 1140, 1145, 1150, 1159, 1168, 1170, 1183, 1192, 1200, 1210, 1224, 1248, 1250})
    for fr in kfs:
        scene.frame_set(fr); bpy.context.view_layer.update()
        ff = float(fr)
        if ff < 1140.0:
            u = SA.smoothstep(1123.0, 1140.0, ff)
            tgt_w = ((1.0 - u) ** 2) * w_above + 2.0 * (1.0 - u) * u * w_mid_in + (u ** 2) * w_touch
            palm_w, rel_w, al_w = SA.smoothstep(1123.0, 1138.0, ff), 1.0, 1.0
        elif ff <= 1210.0:
            lift_pat = 0.0115 * math.exp(-((ff - 1159.0) / 4.2) ** 2.0) + 0.0095 * math.exp(-((ff - 1183.0) / 4.2) ** 2.0)
            tgt_w, palm_w, rel_w, al_w = w_touch + Vector((0.0, 0.0, lift_pat)), 1.0, 1.0, 1.0
        elif ff <= 1226.0:
            u = SA.smoothstep(1210.0, 1226.0, ff)
            tgt_w = w_touch.lerp(w_lift, u) + Vector((0.0, 0.0, 0.032 * math.sin(math.pi * u)))
            palm_w, rel_w, al_w = 1.0 - 0.6 * u, 1.0, 1.0 - SA.smoothstep(1214.0, 1226.0, ff)
        else:
            u = SA.smoothstep(1226.0, 1250.0, ff)
            w_out = Vector((0.285, 1.825, 1.280))
            tgt_w = ((1.0 - u) ** 2) * w_lift + 2.0 * (1.0 - u) * u * w_out + (u ** 2) * rest_w_pos
            palm_w, rel_w, al_w = 0.4 * (1.0 - u), 1.0 - SA.smoothstep(1240.0, 1250.0, ff), 0.0

        if rel_w < 0.01:
            for bn, q0 in rest_q.items(): RIG_IK._set_pb_quat(rig.pose.bones[bn], q0.copy(), pq_ik, fr)
            _set_flat_open_palm_r(rig, 0.0, fr, pq_ik); continue

        q_cl = rest_q["clavicle.R"].slerp(q_cl_reach if rest_q["clavicle.R"].dot(q_cl_reach) >= 0.0 else -q_cl_reach, al_w).normalized()
        RIG_IK._set_pb_quat(rig.pose.bones["clavicle.R"], q_cl, pq_ik, fr); bpy.context.view_layer.update()
        err = RIG_IK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", tgt_w, pole_w, twist_names=("lowerarm02.R",), prev_quats=None, frame=None)
        if fr in (1140, 1145, 1150, 1170, 1200): min_err = min(min_err, err)
        for bn in ("upperarm01.R", "lowerarm01.R"):
            q_ik = rig.pose.bones[bn].rotation_quaternion.copy()
            q_bl = rest_q[bn].slerp(q_ik if rest_q[bn].dot(q_ik) >= 0.0 else -q_ik, rel_w).normalized()
            RIG_IK._set_pb_quat(rig.pose.bones[bn], q_bl, pq_ik, fr)
        q_pro = Quaternion((0.0, 1.0, 0.0), math.radians(-86.0 * al_w)).normalized()
        RIG_IK._set_pb_quat(rig.pose.bones["lowerarm02.R"], rest_q["lowerarm02.R"].slerp(q_pro, al_w).normalized(), pq_ik, fr)
        _set_flat_open_palm_r(rig, palm_w, fr, pq_ik)
        pb_w = rig.pose.bones["wrist.R"]; pb_w.rotation_quaternion = rest_q["wrist.R"].copy(); bpy.context.view_layer.update()
        mw_r = rig.matrix_world; wr_h = mw_r @ pb_w.head
        tip3 = mw_r @ rig.pose.bones["finger3-3.R"].tail if "finger3-3.R" in rig.pose.bones else (mw_r @ pb_w.tail)
        e_fwd = (tip3 - wr_h).normalized(); e_side = (mw_r @ rig.pose.bones["finger2-1.R"].head - wr_h).cross(mw_r @ rig.pose.bones["finger5-1.R"].head - wr_h).normalized().cross(e_fwd).normalized()
        r_d = m_des @ Matrix((e_fwd, e_side, e_fwd.cross(e_side).normalized())); m_w = (mw_r @ pb_w.matrix).to_3x3()
        q_al = (pb_w.rotation_quaternion @ (m_w.inverted() @ r_d @ m_w).to_quaternion()).normalized()
        RIG_IK._set_pb_quat(pb_w, rest_q["wrist.R"].slerp(q_al if rest_q["wrist.R"].dot(q_al) >= 0.0 else -q_al, al_w).normalized(), pq_ik, fr)
        if al_w > 0.05 and "finger1-1.R" in rig.pose.bones and "finger1-3.R" in rig.pose.bones:
            bpy.context.view_layer.update(); pb_t = rig.pose.bones["finger1-1.R"]
            r_th = ((mw_r @ rig.pose.bones["finger1-3.R"].tail) - (mw_r @ pb_t.head)).normalized().rotation_difference(d_thumb).to_matrix(); m_t = (mw_r @ pb_t.matrix).to_3x3()
            q_th = (pb_t.rotation_quaternion @ (m_t.inverted() @ r_th @ m_t).to_quaternion()).normalized()
            RIG_IK._set_pb_quat(pb_t, pb_t.rotation_quaternion.slerp(q_th if pb_t.rotation_quaternion.dot(q_th) >= 0.0 else -q_th, al_w).normalized(), pq_ik, fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=list(C_mod.HARD_CUT_PRE_FRAMES))
    return {"ik_min_err_mm": round(min_err * 1000.0, 2), "pat_target": tuple(round(x, 3) for x in w_touch)}


def _apply_converged_eye_gaze(scene: Any, rig: Any, cam: Any, C_mod: Any) -> None:
    """True-iris binocular gaze across Beat 5A (f1122..1259, +pitch=DOWN, zero zombie roll-up!) preserving f1260..1332 verbatim."""
    V7HH.clear_fcurves_from(rig, 1120, ('pose.bones["eye.L"].rotation_quaternion', 'pose.bones["eye.R"].rotation_quaternion'))
    pq_e: dict[str, Any] = {}
    tf = int(C_mod.TOTAL_FRAMES)
    m_hd_inv = rig.data.bones["head"].matrix_local.to_3x3().inverted()
    pat_p = Vector(C_mod.HERO_PAT_TARGET) + Vector((0.08, 0.02, 0.03))
    for fr in sorted(set(range(1122, tf + 1, 2)) | {tf}):
        scene.frame_set(fr); bpy.context.view_layer.update()
        cam_p = cam.matrix_world.translation.copy()
        if fr < 1260:
            u_cam = SA.smoothstep(1152.0, 1178.0, float(fr))
            tgt_w = pat_p.lerp(cam_p - Vector((0.0, 0.0, 0.02)), u_cam)
            r_hd = rig.matrix_world.to_3x3() @ rig.pose.bones["head"].matrix.to_3x3() @ m_hd_inv
            h_fwd, h_left, h_up = (r_hd @ Vector((0.0, -1.0, 0.0))).normalized(), (r_hd @ Vector((1.0, 0.0, 0.0))).normalized(), (r_hd @ Vector((0.0, 0.0, 1.0))).normalized()
            for bn in ("eye.L", "eye.R"):
                des_w = (tgt_w - (rig.matrix_world @ rig.pose.bones[bn].head)).normalized()
                d_f, d_l, d_u = des_w.dot(h_fwd), des_w.dot(h_left), des_w.dot(h_up)
                yaw = SA.clamp(math.degrees(math.atan2(d_l, max(1e-4, d_f))), -16.0, 16.0)
                pitch = SA.clamp(math.degrees(math.atan2(-d_u, max(1e-4, math.hypot(d_f, d_l)))), 1.2, 9.5)
                W4HERO._set_bone_q(rig, bn, pitch, 0.0, yaw, fr, pq_e)
        else:
            tgt_w = cam_p + Vector((0.0, 0.0, 0.04 * SA.smoothstep(1263.0, 1270.0, float(fr))))
            for bn in ("eye.L", "eye.R"):
                pb = rig.pose.bones[bn]; eye_w = rig.matrix_world @ pb.head
                cur_w = (rig.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
                r_delta = cur_w.rotation_difference((tgt_w - eye_w).normalized()).to_matrix()
                m_w = (rig.matrix_world @ pb.matrix).to_3x3()
                RIG_IK._set_pb_quat(pb, (pb.rotation_quaternion @ (m_w.inverted() @ r_delta @ m_w).to_quaternion()).normalized(), pq_e, fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=set(C_mod.HARD_CUT_PRE_FRAMES))


def _configure_engine(scene: Any, engine: str, samples: int, animatic: bool) -> str:
    req = (engine or "CYCLES").strip().upper()
    avail = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
    eng = next((c for c in (req, "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if c in avail), "CYCLES") if "EEVEE" in req else (req if req in avail else "CYCLES")
    scene.render.engine = eng
    if "EEVEE" in eng and hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = min(max(1, int(samples)), 8) if animatic else max(1, int(samples))
        if animatic: scene.render.use_motion_blur = False
    elif hasattr(scene, "cycles"):
        scene.cycles.samples = max(1, int(samples))
        if animatic: scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces = 4, 2, 2
    return eng


def build_scene(
    samples: int = 36, scale_pct: int = 100, use_8bit: bool = True,
    out_blend: str = "", animatic: bool = False, engine: str = "CYCLES", **kwargs: Any,
) -> dict[str, Any]:
    """Build S3-29 (`how-many-car-tires-stop-bullet`) V7 Overhaul Blender 5.3 scene (1332f / 22.20s @ 60fps)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene.frame_start, scene.frame_end, scene.render.fps = 1, tf, fps
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42
    if hasattr(scene.render, "motion_blur_position"): scene.render.motion_blur_position = "START"
    col = scene.collection

    props = P29ENV.build_p29_env_and_props(scene, col, C)
    gun = W4CORE.build_wave4_gun_and_bullet(
        scene, col, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_scale_at,
        bullet_vis_ranges=((2, 392), (526, 1122)),
        table_z=C.Z_BENCH, prefix="P29", add_mushroom_sk="Mushroom",
    )
    P29VFX.upgrade_bullet_mushroom_and_tumble(gun["bullet"], gun["bullet_tracker"], C)

    dense_w = [(1, 86), (107, 165), (348, 395), (522, 570), (732, 765), (915, 938), (945, 1122), (1123, 1225)]
    cam = W4CORE.build_wave4_camera(scene, col, C, dense_windows=dense_w, name="Camera_P29")
    _pullback_shot2_tread_approach(scene, cam, C)

    for fr, sh in ((1, 0.42), (22, 0.55), (106, 0.55), (107, 0.42), (348, 0.22), (396, 0.42), (544, 0.55),
                   (564, 0.08), (1122, 0.08), (1123, 0.42), (1260, 0.14), (1269, 0.42), (tf, 0.42)):
        scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=fr)
    SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("render.motion_blur_shutter",))

    macro_lights = P29VFX.build_continuous_cutaway_lights(
        scene, col, gun["bullet_tracker"], props["steel_belts"] + props["peel_wires"], tf, cut_tires=props["cut_tires"],
    )

    expr_beats = (
        (1, "curious"),
        (396, "curious", {"head": (2.5, -2.0, -15.0), "neck": (1.0, 0.0, -6.5), "spine": (2.5, -1.5, -3.5)}),
        (404, "tense", {"head": (-2.0, -2.5, -13.0), "neck": (-1.0, 0.0, -5.5), "spine": (-2.5, -1.0, -3.0)}),
        (436, "curious", {"head": (-9.5, 1.5, -10.5), "neck": (-4.0, 0.0, -4.5), "spine": (0.8, 0.5, -2.0)}),
        (448, "flinch", {"head": (-2.5, -2.5, -10.0), "neck": (-1.5, 0.0, -4.0), "spine": (-4.5, -2.0, -2.5)}),
        (478, "tense", {"head": (-10.5, 2.0, -16.0), "neck": (-4.5, 0.0, -6.5), "spine": (1.5, 1.0, -3.5)}),
        (494, "flinch", {"head": (-1.5, -3.0, -12.0), "neck": (-1.2, 0.0, -5.0), "spine": (-5.0, -2.5, -3.0)}),
        (512, "relief_smirk", {"head": (3.2, 2.0, 4.5), "neck": (1.2, 0.0, 2.0), "spine": (2.2, 1.0, 1.5)}),
        (1074, "relief"),
        (1123, "relief", {"head": (3.2, -1.0, -5.5), "neck": (1.5, 0.0, -2.5), "spine": (6.5, -1.0, -6.5)}),
        (1145, "relief_smirk", {"head": (2.2, -0.5, -4.0), "neck": (0.8, 0.0, -1.8), "spine": (6.0, -0.5, -5.5)}),
        (1176, "smirk", {"head": (-0.6, 1.2, 2.5), "neck": (0.2, 0.0, 1.0), "spine": (4.5, 0.0, -2.5)}),
        (1224, "smirk", {"head": (-0.8, 1.4, 3.0), "neck": (0.2, 0.0, 1.2)}),
        (1256, "smirk", {"head": (-0.8, 1.4, 3.0), "neck": (0.2, 0.0, 1.2)}),
    )
    hero = W4HERO.build_wave4_hero_with_headshot(
        scene, col, C,
        hero_pos=C.HERO_POS, archetype="rugged_chestnut", shirt_rgb=(0.07, 0.13, 0.24),
        gaze_fn=_hero_gaze_target, expr_beats=expr_beats, arm_pose_fn=_mechanic_arm_pose,
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam,
        keep_prop_objs=(props["tire3_top"],), yaw_rad=math.radians(C.HERO_YAW_DEG),
    )
    ik_info = _apply_verified_tire3_pat_ik(scene, hero["rig"], C)
    hs_pol = P29VFX.polish_headshot_climax(scene, hero["rig"], cam, C.EV["headshot_fire"], tf)
    _apply_converged_eye_gaze(scene, hero["rig"], cam, C)
    P29ENV.apply_beat5a_face_fill_sculpt(tf)

    fin = W4CORE.finalize_wave4_render(scene, samples=samples, scale_pct=scale_pct, look="AgX - Punchy", vignette=0.14)
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1": scene.render.image_settings.compression = 0
    eng = _configure_engine(scene, engine, samples, animatic)
    # Final hard-cut CONSTANT lock (recovers cuts clobbered by climax BEZIER pass; preserves f1259 & f1201..1332 verbatim!)
    if hasattr(scene.render, "motion_blur_position"): scene.render.motion_blur_position = "START"
    SA.set_fcurve_interp([cam, cam.data], "CONSTANT", frames=set(C.HARD_CUT_PRE_FRAMES))
    scene.frame_end = tf; scene.frame_set(1); bpy.context.view_layer.update()

    if (save_path := out_blend or str(kwargs.get("save_blend", ""))):
        bp = Path(save_path).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    print(f"[Build DONE] S3-29 V7 `{C.EPISODE_SLUG}` ({tf}f/{C.DURATION_S:.2f}s) engine={eng} ray={gun['ray_err_mm']:.4f}mm hs_ray={bool(hero['headshot'].get('ray_hit'))} pat_ik={ik_info['ik_min_err_mm']}mm coax={hs_pol['coax_max_deg']}deg in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "props": props, "gun": gun, "camera": cam, "hero": hero, "macro_lights": macro_lights, "ik_info": ik_info, "hs_pol": hs_pol, "render": fin, "engine": eng}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    return sorted({f for t in csv_str.split(",") if (s := t.strip()) for f in (range(int(s.split("-", 1)[0]), int(s.split("-", 1)[1]) + 1) if "-" in s else (int(s),)) if 1 <= f <= max_frame})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", "--save-blend", dest="out_blend", default=""); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--samples", type=int, default=36); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True); ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--animatic", action="store_true", default=False); ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--qa-frames", action="store_true"); ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0); ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p29_cartires_frames")
    args = ap.parse_args(argv)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit, out_blend=args.out_blend, animatic=args.animatic, engine=args.engine)
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0): return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time(); scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True); print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
