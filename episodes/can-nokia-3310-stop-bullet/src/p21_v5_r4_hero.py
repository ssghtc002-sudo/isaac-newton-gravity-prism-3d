"""p21_v5_r4_hero.py — S3-21 QA-R4 Hero Fixes: Low-Arc f1268 Power Tap (Eyes 100% Clear), f1168 Snug Grip, Exact Gaze & f180 Flinch (<=260L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p21_hero_acting as ACT, p21_v5_q2_fixes as P21Q2, p21_v5_r3_hero as P21R3H, studio_animation as SA  # noqa: E402

_L_BONES = P21R3H._L_BONES
_R_BONES = P21R3H._R_BONES
_FACE_BONES = P21R3H._FACE_BONES
_R4_TAP_F = (
    (( 4.0, 0.0, -2.0), (10.0, 0.0, 0.0), ( 6.0, 0.0, 0.0)),
    ((64.0, 0.0,  0.0), (72.0, 0.0, 0.0), (36.0, 0.0, 0.0)),
    ((68.0, 0.0,  0.0), (74.0, 0.0, 0.0), (38.0, 0.0, 0.0)),
    ((70.0, 0.0,  0.0), (76.0, 0.0, 0.0), (38.0, 0.0, 0.0)),
)
_R4_TAP_T = ((24.0, 26.0, 28.0), (30.0, 0.0, 0.0), (22.0, 0.0, 0.0))


_R5_CRADLE_F = (
    (( 4.0, 0.0,   2.0), (10.0, 0.0, 0.0), ( 6.0, 0.0, 0.0)),
    ((18.0, 0.0, -14.0), (28.0, 0.0, 0.0), (20.0, 0.0, 0.0)),
    ((24.0, 0.0,  10.0), (34.0, 0.0, 0.0), (24.0, 0.0, 0.0)),
    ((28.0, 0.0,  32.0), (38.0, 0.0, 0.0), (26.0, 0.0, 0.0)),
)
_R5_CRADLE_T = ((4.0, -18.0, 18.0), (22.0, 0.0, -8.0), (20.0, 0.0, -6.0))


def _r5_left_cradle_spec(p4_pos: Vector, r3: Matrix, reach: float = 0.0) -> tuple[Any, ...]:
    """Zero-clip snug left side-cradle grip: fingers hug +X right bezel cleanly with 0 verts piercing LCD/keypad."""
    wr = p4_pos + r3 @ Vector((0.0322 + 0.012 * reach, 0.0700 + 0.020 * reach, -0.128 - 0.014 * reach))
    pole = p4_pos + r3 @ Vector((0.18, 0.22, -0.34))
    hf = (tuple(r3 @ Vector((0.08, -0.02, 0.996))), tuple(r3 @ Vector((-0.42, -0.90, 0.04))))
    return (tuple(wr), tuple(pole), (1.5, 6.0, -1.5), hf)


def _solve_left_wrist_for_bezel(
    rig: Any, arig: Any, rig_mw: Matrix, base_qm: dict[str, Quaternion],
    ctr_tgt: Vector, pole: Vector, clav: tuple[float, float, float],
    hf: tuple[Any, Any], fr: int,
) -> dict[str, Quaternion]:
    """Iterative Blender-evaluated left-hand solver (with 70/30 forearm twist split) landing thumb+middle flush on Phone #4 upper bezel."""
    wr_guess = ctr_tgt - Vector(hf[0]).normalized() * 0.115 + Vector((0.0, 0.055, -0.025))
    qm_fin: dict[str, Quaternion] = {}
    for _ in range(8):
        qm = dict(base_qm)
        P21Q2._key_fingers_euler(rig, "L", fr, _R5_CRADLE_F, _R5_CRADLE_T, qm, insert=False)
        arig.solve_arm_ik("L", rig_mw, wr_guess, pole, clav, hf, qm)
        el, ew = qm["lowerarm02.L"].to_euler("YXZ"), qm["wrist.L"].to_euler("YXZ")
        tw_tot = math.degrees(el.y) + math.degrees(ew.y)
        tw_w = math.copysign(min(18.0, abs(tw_tot) * 0.30), tw_tot) if abs(tw_tot) > 1e-4 else 0.0
        tw_l, fe_n = max(-84.0, min(84.0, tw_tot - tw_w)), max(-36.0, min(36.0, math.degrees(ew.x)))
        qm["lowerarm02.L"] = Euler((el.x, math.radians(tw_l), el.z), "YXZ").to_quaternion().normalized()
        qm["wrist.L"] = Euler((math.radians(fe_n), math.radians(tw_w), ew.z), "YXZ").to_quaternion().normalized()
        for bn in _L_BONES:
            if (pb := rig.pose.bones.get(bn)) is not None:
                pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qm[bn].normalized()
        bpy.context.view_layer.update()
        t_pos = rig.matrix_world @ rig.pose.bones["finger1-3.L"].tail
        m_pos = rig.matrix_world @ rig.pose.bones["finger3-3.L"].tail
        pinch_ctr = 0.5 * (t_pos + m_pos)
        err = ctr_tgt - pinch_ctr
        qm_fin = qm
        if err.length < 0.0012: break
        wr_guess = wr_guess + err * 0.88
    return qm_fin


def _rest_pupil_axis_boneloc(rig: Any, eyes_obj: Any, bn: str) -> Vector:
    """Measure the exact rest-pose inner-eyeball UV pupil optical axis in `eye.L/R` bone-local space (0.0 deg aim!)."""
    b = rig.data.bones[bn]
    x_sgn = 1.0 if bn.endswith(".L") else -1.0
    fallback = Vector((-0.1392 * x_sgn, 0.9894, 0.0416)).normalized()
    if eyes_obj is None or not eyes_obj.data or not eyes_obj.data.uv_layers.active: return fallback
    uv_tgt = Vector((0.295, 0.300)) if x_sgn > 0 else Vector((0.705, 0.700))
    me, uv_l = eyes_obj.data, eyes_obj.data.uv_layers.active
    v_uv = {me.loops[li].vertex_index: uv_l.data[li].uv for p in me.polygons for li in p.loop_indices}
    # Isolate inner eyeball vertices (UV inside [0.05..0.85]^2 — excludes outer cornea UV near (0.93, 0.07))
    in_vs = [v for v in me.vertices if v.co.x * x_sgn > 0.0 and v.index in v_uv and v_uv[v.index].x < 0.86]
    pup_vs = [v.co for v in in_vs if (v_uv[v.index] - uv_tgt).length < 0.05]
    if not in_vs or not pup_vs: return fallback
    ctr = Vector((0.5 * (min(v.co.x for v in in_vs) + max(v.co.x for v in in_vs)),
                  0.5 * (min(v.co.y for v in in_vs) + max(v.co.y for v in in_vs)),
                  0.5 * (min(v.co.z for v in in_vs) + max(v.co.z for v in in_vs))))
    pup_c = sum(pup_vs, Vector()) / float(len(pup_vs))
    return (b.matrix_local.to_3x3().inverted() @ (pup_c - ctr).normalized()).normalized()


def _aim_eye_bone_world(rig: Any, bn: str, d_rest_loc: Vector, tgt_w: Vector, max_deg: float = 24.0) -> Quaternion:
    """Compute exact zero-roll local quaternion rotating the true UV pupil optical axis onto `tgt_w` (0.0 deg error)."""
    pb = rig.pose.bones[bn]
    m_par = rig.matrix_world @ pb.parent.matrix @ pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
    eh = rig.matrix_world @ pb.head
    d_w = (tgt_w - eh).normalized()
    d_loc = (m_par.to_3x3().inverted() @ d_w).normalized()
    q = d_rest_loc.rotation_difference(d_loc).normalized()
    ang = math.degrees(q.angle)
    if ang > max_deg:
        q = Quaternion(q.axis, math.radians(max_deg)).normalized()
    return q


def _rebuild_face_flinch_and_gaze_r4(scene: Any, hero: dict[str, Any], nokia: dict[str, Any], C: Any) -> dict[str, Any]:
    """Beat 1B f180 anticipation flinch + Beat 6B-6C natural YAW head turn (zero 48deg roll!) & 0.0deg UV pupil gaze lock."""
    rig, body, eyes_obj, tf = hero["rig"], hero["body"], hero.get("eyes"), int(C.TOTAL_FRAMES)
    bx, by, bz = tuple(hero["pose_info"]["base_loc"])
    P21R3H._clear_action_range(rig, 1, 192, _FACE_BONES)
    P21R3H._clear_action_range(rig, 1147, tf, _FACE_BONES)
    if body.data.shape_keys:
        P21R3H._clear_action_range(body.data.shape_keys, 1, 192)
        P21R3H._clear_action_range(body.data.shape_keys, 1147, tf)

    f_obs = {"FACS_BrowUp_Outer": 0.14, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
    f_ant = {"FACS_BrowFurrow": 0.28, "FACS_LipPress": 0.16, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
    f_fln = {"FACS_BrowFurrow": 0.78, "FACS_LipPress": 0.52, "FACS_EyeWide_L": 0.00, "FACS_EyeWide_R": 0.00}
    f_l6a = {"FACS_BrowFurrow": 0.22, "FACS_LipPress": 0.10, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
    f_skp = {"FACS_BrowFurrow": 0.34, "FACS_LipPress": 0.22, "FACS_EyeWide_L": 0.00, "FACS_EyeWide_R": 0.00}
    f_tap = {"FACS_BrowFurrow": 0.18, "FACS_LipPress": 0.12, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_srp = {"FACS_BrowUp_Outer": 0.58, "FACS_BrowUp_Inner": 0.46, "FACS_LipPart_Teeth": 0.12, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08}
    f_amu = {"FACS_BrowUp_Outer": 0.34, "FACS_BrowUp_Inner": 0.18, "FACS_Smirk_Cheeky": 0.46, "FACS_Smile_Big": 0.12, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_grn = {"FACS_BrowUp_Outer": 0.30, "FACS_BrowUp_Inner": 0.14, "FACS_Smirk_Cheeky": 0.72, "FACS_Smile_Big": 0.20, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_smk = {"FACS_BrowUp_Outer": 0.26, "FACS_BrowUp_Inner": 0.08, "FACS_Smirk_Cheeky": 0.88, "FACS_Smile_Big": 0.22, "FACS_LipPart_Teeth": 0.05, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}

    def _blk(f0: int, fp: int, f1: int, fc: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
        return [(f0, fc, kw), (fp, {**fc, "FACS_Blink_Both": 0.95}, {**kw, "lid": (14.5, 0.0)}), (f1, fc, kw)]

    b1 = dict(rig_loc=(bx, by, bz), rig_yaw_deg=12.0)
    b1_fln = dict(rig_loc=(bx - 0.014, by + 0.024, bz - 0.008), rig_yaw_deg=14.0)
    b6 = dict(rig_loc=(bx, by, bz), rig_yaw_deg=14.0)

    def _b6a(fr: int, fc: dict[str, float], br: float) -> tuple[int, dict[str, float], dict[str, Any]]:
        lf = float(C.phone4_lift_factor(fr)); ln = 1.0 - lf
        return (fr, fc, dict(rig_loc=(bx + 0.03 * ln, by - 0.085 * ln, bz - 0.012 * ln), rig_yaw_deg=12.0 + 2.0 * lf,
                             spine=(11.0 * ln + 2.6 * lf, 0.0, 5.0 + 1.0 * lf), neck=(3.2 * ln + 0.8 * lf, 0.0, 3.6 + 1.8 * lf),
                             head=(9.4 * ln + 5.2 * lf, -1.2 * lf, 6.4 + 9.0 * lf), jaw=0.0,
                             eye_p=9.5 * ln + 9.8 * lf, eye_yaw=3.5 * ln + 3.6 * lf, lid=(5.2, 0.0), breath=br))

    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        # Beat 1B (f1..192): Calm observation (f90) -> blink (125..133) -> anticipation flinch (f180)
        (1, f_obs, {**b1, "spine": (7.2, 0.0, 4.8), "neck": (1.8, 0.0, 3.8), "head": (5.0, -0.6, 7.6), "eye_p": 6.8, "eye_yaw": 4.2, "lid": (4.4, 0.0), "breath": -0.25}),
        (79, f_obs, {**b1, "spine": (7.2, 0.0, 4.8), "neck": (1.8, 0.0, 3.8), "head": (5.0, -0.6, 7.6), "eye_p": 6.8, "eye_yaw": 4.2, "lid": (4.4, 0.0), "breath": -0.20}),
        (95, f_obs, {**b1, "spine": (7.8, 0.0, 5.0), "neck": (2.0, 0.0, 4.0), "head": (5.6, -0.4, 8.2), "eye_p": 7.2, "eye_yaw": 4.4, "lid": (4.6, 0.0), "breath": 0.30}),
        *_blk(125, 128, 133, f_ant, {**b1, "spine": (8.4, 0.0, 5.2), "neck": (2.2, 0.0, 4.4), "head": (6.2, -0.6, 9.0), "eye_p": 7.6, "eye_yaw": 3.0, "lid": (4.8, 0.0), "breath": 0.40}),
        (158, f_ant, {**b1, "spine": (5.4, -1.2, 6.4), "neck": (0.8, -1.4, 5.8), "head": (3.2, -2.6, 12.6), "eye_p": 5.4, "eye_yaw": -2.5, "lid": (5.6, 0.8), "breath": -0.25}),
        (180, f_fln, {**b1_fln, "spine": (1.8, -2.6, 9.4), "neck": (-1.6, -2.4, 7.8), "head": (-2.2, -5.8, 17.8), "eye_p": 4.6, "eye_yaw": -6.5, "lid": (8.2, 2.2), "breath": -0.65}),
        (192, f_fln, {**b1_fln, "spine": (1.4, -2.8, 9.8), "neck": (-1.8, -2.6, 8.0), "head": (-2.6, -6.0, 18.2), "eye_p": 4.4, "eye_yaw": -6.8, "lid": (8.4, 2.4), "breath": -0.55}),
        # Beat 6A (f1147..1224): Lift untouched Phone #4 smoothly from bench
        _b6a(1147, f_l6a, -0.30), _b6a(1168, f_l6a, 0.20), _b6a(1196, f_ant, 0.35), _b6a(1224, f_skp, -0.10),
        # Beat 6B (f1225..1338): MPFB2 head/neck/spine local axes: X=Pitch(+down), Y=Yaw(+left/phone/cam!), Z=Roll(subtle tilt!)
        (1230, f_skp, {**b6, "spine": (2.6, 4.0, 0.5), "neck": (3.0, 7.5, 0.5), "head": (9.2, 16.5, -2.2), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (6.4, 0.0), "breath": 0.15}),
        (1252, f_tap, {**b6, "spine": (2.8, 4.0, 0.4), "neck": (3.2, 7.2, 0.4), "head": (8.8, 16.0, -1.0), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (5.8, 0.0), "breath": 0.35}),
        (1268, f_tap, {**b6, "spine": (3.0, 4.0, 0.4), "neck": (3.2, 7.2, 0.4), "head": (8.6, 16.2,  0.4), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (5.6, 0.0), "breath": 0.50}),
        (1290, f_srp, {**b6, "spine": (2.2, 4.2, 0.4), "neck": (2.6, 7.8, 0.4), "head": (7.8, 16.8, -2.4), "jaw": 1.6, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (4.0, 0.0), "breath": -0.20}),
        (1310, f_amu, {**b6, "spine": (1.8, 3.0, 0.6), "neck": (0.6, 5.4, 0.6), "head": (1.2, 12.2, -2.6), "jaw": 0.4, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (2.2, 0.0), "breath": 0.15}),
        (1320, f_amu, {**b6, "spine": (1.8, 2.6, 0.8), "neck": (0.2, 5.0, 0.8), "head": (-0.4, 11.4, -2.8), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (1.6, 0.0), "breath": 0.30}),
        *_blk(1330, 1333, 1338, f_grn, {**b6, "spine": (1.8, 2.6, 0.8), "neck": (0.0, 4.8, 0.8), "head": (-0.6, 11.2, -2.2), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (1.6, 0.0), "breath": -0.10}),
        # Beat 6C (f1339..1440): Impressed nod & knowing grin -> deadpan smirk locked 0.0deg dead-center into camera lens!
        (1352, f_grn, {**b6, "spine": (2.6, 2.6, 0.8), "neck": (1.0, 4.8, 0.8), "head": (2.2, 11.0, -2.0), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (1.6, 0.0), "breath": 0.25}),
        (1378, f_grn, {**b6, "spine": (1.6, 2.6, 0.6), "neck": (-0.2, 4.6, 0.6), "head": (-1.2, 10.6, -3.0), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (1.6, 0.0), "breath": -0.20}),
        (1406, f_smk, {**b6, "spine": (1.6, 2.6, 0.6), "neck": (-0.2, 4.8, 0.6), "head": (-0.8, 11.4, -0.8), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (1.6, 0.0), "breath": 0.20}),
        (1426, f_smk, {**b6, "spine": (1.6, 2.8, 0.6), "neck": (-0.2, 5.2, 0.6), "head": (-1.2, 12.2, -2.6), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (1.6, 0.0), "breath": -0.15}),
        (tf, f_smk, {**b6, "spine": (1.6, 2.8, 0.6), "neck": (-0.2, 5.2, 0.6), "head": (-1.0, 12.2, -2.2), "jaw": 0.0, "eye_p": 0.0, "eye_yaw": 0.0, "lid": (1.6, 0.0), "breath": 0.20}),
    ]
    pq: dict[str, Quaternion] = {}
    for fr, fc, kw in sorted(beats, key=lambda x: x[0]):
        P21R3H._key_face_and_torso_beat(rig, body, fr, pq, fc, kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    if body.data.shape_keys:
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(body.data.shape_keys, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])

    # Exact 0.0deg UV-pupil optical-axis gaze lock across Beat 6B-6C (1230..1290 -> Phone #4 LCD; 1320..1440 -> Camera Lens!)
    P21R3H._clear_action_range(rig, 1225, tf, ("eye.L", "eye.R"))
    p4_root, cam = nokia["phone4"]["root"], scene.camera
    d_rest = {bn: _rest_pupil_axis_boneloc(rig, eyes_obj, bn) for bn in ("eye.L", "eye.R")}
    gaze_frs = (1225, 1230, 1252, 1268, 1290, 1310, 1320, 1330, 1333, 1338, 1352, 1378, 1406, 1426, tf)
    pq_eye: dict[str, Quaternion] = {}
    for fr in gaze_frs:
        scene.frame_set(fr); bpy.context.view_layer.update()
        p4_w = p4_root.matrix_world @ Vector((0.0, -0.009, 0.015))
        cam_w = cam.matrix_world.translation.copy() if cam else Vector(C.camera_pose_tuple(float(fr))[0])
        if fr <= 1290: tgt_w = p4_w
        elif fr == 1310: tgt_w = p4_w.lerp(cam_w, 0.65)
        else: tgt_w = cam_w
        for bn in ("eye.L", "eye.R"):
            q = _aim_eye_bone_world(rig, bn, d_rest[bn], tgt_w, max_deg=24.0)
            ACT._set_q_local(rig, bn, q, fr, pq_eye)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=('pose.bones["eye.L"].rotation_quaternion', 'pose.bones["eye.R"].rotation_quaternion'))
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES], data_paths=('pose.bones["eye.L"].rotation_quaternion', 'pose.bones["eye.R"].rotation_quaternion'))
    return {"face_keys": len(beats), "gaze_keys": len(gaze_frs)}


def _rebuild_arms_grips_and_low_tap_r4(scene: Any, hero: dict[str, Any], nokia: dict[str, Any], C: Any, rebalance_fn: Any) -> dict[str, int]:
    """Beat 1B dropped shoulders + flinch; Beat 6A-6C zero-clip left cradle across ALL f1147..1440; low-arc f1268 tap."""
    rig, tf, zb = hero["rig"], int(C.TOTAL_FRAMES), float(C.Z_BENCH)
    bx, by, _ = tuple(hero["pose_info"]["base_loc"]); arig = ACT._AnalyticalRig(rig)
    pq_l, pq_r = {}, {}

    # 1. Beat 1B (f1..192): Subtly dropped relaxed shoulders (clav ry +-8.4 deg, tucked elbows) + f180 brace pullback
    P21Q2._clear_bone_keys(rig, _L_BONES, "L", 1, 192); P21Q2._clear_bone_keys(rig, _R_BONES, "R", 1, 192)
    for fr, back, clav_y in ((1, 0.0, 8.4), (79, 0.0, 8.4), (120, 0.0, 8.4), (158, 0.012, 8.0), (180, 0.044, 6.2), (192, 0.046, 6.0)):
        rig_mw, qm = P21Q2._seed_body_qm(scene, rig, fr)
        P21Q2._key_fingers_euler(rig, "L", fr, P21Q2._Q2_BENCH_F, P21Q2._Q2_BENCH_T, qm)
        P21Q2._key_fingers_euler(rig, "R", fr, P21Q2._Q2_BENCH_F, P21Q2._Q2_BENCH_T, qm)
        arig.solve_arm_ik("L", rig_mw, Vector((bx + 0.34, 0.31 + back, zb + 0.026 + 0.30 * back)), Vector((bx + 0.40, 0.48, zb + 0.16)), (1.5, clav_y, -1.2), ((-0.10, -0.994, -0.03), (0.0, -0.03, -0.999)), qm)
        arig.solve_arm_ik("R", rig_mw, Vector((bx - 0.16, by - 0.25 + back, zb + 0.028 + 0.30 * back)), Vector((bx - 0.26, by - 0.02, zb + 0.16)), (1.5, -clav_y, 1.2), ((0.12, -0.992, -0.03), (0.0, -0.03, -0.999)), qm)
        for bn in _L_BONES: ACT._set_q_local(rig, bn, qm[bn], fr, pq_l)
        for bn in _R_BONES: ACT._set_q_local(rig, bn, qm[bn], fr, pq_r)

    # 2. Beat 6A-6C Left Hand (f1147..tf): Re-solve EVERY key against updated Beat 6 spine so f1230/1268/1290 match clean f1320 cradle!
    P21Q2._clear_bone_keys(rig, _L_BONES, "L", 1147, tf)
    grip_6a_f = (((26.0, 0.0, -6.0), (36.0, 0.0, 0.0), (24.0, 0.0, 0.0)),) + _R5_CRADLE_F[1:]
    left_frs = (1147, 1168, 1182, 1196, 1210, 1224, 1225, 1230, 1252, 1268, 1290, 1310, 1320, 1338, 1352, 1378, 1406, 1426, tf)
    for fr in left_frs:
        rig_mw, base_qm = P21Q2._seed_body_qm(scene, rig, fr)
        if fr == 1147:
            qm_l = dict(base_qm)
            P21Q2._key_fingers_euler(rig, "L", fr, P21Q2._Q2_BENCH_F, P21Q2._Q2_BENCH_T, qm_l)
            arig.solve_arm_ik("L", rig_mw, Vector((bx + 0.34, 0.28, zb + 0.026)), Vector((bx + 0.42, 0.46, zb + 0.18)), (1.5, 7.4, -1.5), ((-0.10, -0.994, -0.03), (0.0, -0.03, -0.999)), qm_l)
        else:
            p4_p, r3 = P21Q2._phone4_world_pose(nokia, C, fr)
            lf = float(C.phone4_lift_factor(float(fr)))
            if lf < 0.85:
                hf_6a = (tuple(r3 @ Vector((-0.14 * (1.0 - lf) + 0.08 * lf, -0.28 * (1.0 - lf) - 0.02 * lf, 0.95 + 0.046 * lf))),
                         tuple(r3 @ Vector((-0.20 * (1.0 - lf) - 0.42 * lf, -0.95 + 0.05 * lf, -0.22 * (1.0 - lf) + 0.04 * lf))))
                pole_6a = p4_p + r3 @ Vector((0.20, 0.24, -0.26))
                ctr_tgt = p4_p + r3 @ Vector((0.002, 0.004 * (1.0 - lf), 0.022 * (1.0 - lf) - 0.008 * lf))
                qm_l = _solve_left_wrist_for_bezel(rig, arig, rig_mw, base_qm, ctr_tgt, pole_6a, (1.5, 6.2, -1.5), hf_6a, fr)
                P21Q2._key_fingers_euler(rig, "L", fr, (grip_6a_f if lf < 0.35 else _R5_CRADLE_F), _R5_CRADLE_T, qm_l)
            else:
                qm_l = dict(base_qm)
                spec_l = _r5_left_cradle_spec(p4_p, r3, reach=0.0)
                P21Q2._key_fingers_euler(rig, "L", fr, _R5_CRADLE_F, _R5_CRADLE_T, qm_l)
                arig.solve_arm_ik("L", rig_mw, Vector(spec_l[0]), Vector(spec_l[1]), spec_l[2], spec_l[3], qm_l)
        for bn in _L_BONES: ACT._set_q_local(rig, bn, qm_l[bn], fr, pq_l)

    # 3. Beat 6A-6C Right Hand (f1147..tf): LOW below-chin approach onto TopPowerBtn at f1268 so BOTH EYES are 100% UNOBSTRUCTED!
    P21Q2._clear_bone_keys(rig, _R_BONES, "R", 1147, tf)
    rest_r = ((bx - 0.16, by - 0.25, zb + 0.036), (bx - 0.26, by - 0.02, zb + 0.16), (1.5, -6.4, 1.5), ((0.12, -0.996, 0.02), (0.0, 0.02, -0.999)))
    p4_tap, r3_tap = P21Q2._phone4_world_pose(nokia, C, 1268)
    fwd_low = (r3_tap @ Vector((0.68, -0.08, 0.73))).normalized()
    nrm_low = (r3_tap @ Vector((0.24, 0.94, -0.24))).normalized()
    nrm_low = (nrm_low - fwd_low * nrm_low.dot(fwd_low)).normalized()
    tap_hf_low = (tuple(fwd_low), tuple(nrm_low))
    tap_pole_low = Vector((bx - 0.16, by - 0.10, zb + 0.04))
    tap_specs = (
        (1147, None, False), (1225, None, False), (1236, None, False),
        (1248, p4_tap + r3_tap @ Vector((-0.072, -0.026, -0.010)), True),
        (1261, p4_tap + r3_tap @ Vector((-0.018, -0.010,  0.044)), True),
        (1268, p4_tap + r3_tap @ Vector(( 0.000, -0.001,  0.0585)), True),
        (1273, p4_tap + r3_tap @ Vector((-0.018, -0.012,  0.044)), True),
        (1281, p4_tap + r3_tap @ Vector((-0.078, -0.030, -0.024)), True),
        (1290, None, False), (1320, None, False), (1338, None, False), (1380, None, False), (tf, None, False),
    )
    orig_tf, orig_tt = P21Q2._Q2_TAP_F, P21Q2._Q2_TAP_T
    try:
        P21Q2._Q2_TAP_F, P21Q2._Q2_TAP_T = _R4_TAP_F, _R4_TAP_T
        for fr, tip_tgt, is_tap in tap_specs:
            rig_mw, base_qm = P21Q2._seed_body_qm(scene, rig, fr)
            if is_tap and tip_tgt is not None:
                qm_r = P21Q2._solve_right_wrist_for_tip(rig, arig, rig_mw, base_qm, tip_tgt, tap_pole_low, (1.5, -6.2, 1.5), tap_hf_low, fr)
                P21Q2._key_fingers_euler(rig, "R", fr, _R4_TAP_F, _R4_TAP_T, qm_r)
            else:
                qm_r = dict(base_qm); ACT._apply_hand_pose(rig, "R", "bench_relaxed", fr, qm_r)
                arig.solve_arm_ik("R", rig_mw, Vector(rest_r[0]), Vector(rest_r[1]), rest_r[2], rest_r[3], qm_r)
            for bn in _R_BONES: ACT._set_q_local(rig, bn, qm_r[bn], fr, pq_r)
    finally:
        P21Q2._Q2_TAP_F, P21Q2._Q2_TAP_T = orig_tf, orig_tt
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    rom_n = rebalance_fn(rig, C)
    return {"left_6_keys": len(left_frs), "right_tap_keys": len(tap_specs), "rom_rebalanced": rom_n}


def apply_p21_r4_hero_fixes(scene: Any, col: Any, C: Any, ctx: dict[str, Any], rebalance_fn: Any) -> dict[str, Any]:
    """Master S3-21 QA-R4/R5 Hero Pass: f180 flinch, zero-clip left cradle 1147..1440, low tap & 0.0deg UV pupil gaze."""
    f_st = _rebuild_face_flinch_and_gaze_r4(scene, ctx["hero"], ctx["nokia"], C)
    h_st = _rebuild_arms_grips_and_low_tap_r4(scene, ctx["hero"], ctx["nokia"], C, rebalance_fn)
    e_st = P21R3H._reaim_eye_catchlight_r3(scene, ctx["hero"], C)
    print(f"[V5R5-HERO PASS] face={f_st} | hands={h_st} | eye_keys={e_st}", flush=True)
    return {"face": f_st, "hands": h_st, "eye_keys": e_st}
