"""p16_v5q3_climax_lookdev.py — S3-16 QA-R3 Zero-Clip Ladder Climb, 100% Flush Supine Bed Flop & Ceiling Glance Orchestrator (<= 220L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import goyal_hero_rig_facs as hero_facs, p16_hero_acting as ACT, p16_v4_upgrade as V4UP  # noqa: E402
import p16_v5_climax_xray as CLX, p16_v5q3_duvet_ceiling as Q3DC  # noqa: E402
import studio_animation as SA, studio_rig_ik as rig_ik, studio_v4_character as V4CHAR  # noqa: E402

_LADDER_Q3_POS, _LADDER_Q3_ROT_Z = Vector((1.34, 0.86, 0.0)), 88.0
_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))


def _solve_leg_ik_flat(rig: Any, side: str, foot_tgt: tuple[float, float, float], knee_pole: tuple[float, float, float], foot_pitch: float, f: int, pq: dict[str, Quaternion], world_yaw: float) -> None:
    """2-bone leg IK with WORLD-HORIZONTAL flat sole orientation (zero double-yaw & zero forward-lean sole tilt on ladder or duvet!)."""
    s = "L" if side.upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, ft = f"upperleg01.{s}", f"upperleg02.{s}", f"lowerleg01.{s}", f"lowerleg02.{s}", f"foot.{s}"
    for bn in (up, up_tw, lo, lo_tw, ft):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    rig_ik.solve_two_bone_ik_world(rig, up, lo, ft, Vector(foot_tgt), Vector(knee_pole), twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
    bpy.context.view_layer.update()
    for bn in (up, up_tw, lo, lo_tw):
        if (pb := rig.pose.bones.get(bn)) is not None: ACT._set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)
    if (pb_f := rig.pose.bones.get(ft)) is not None:
        m_cur = (rig.matrix_world @ pb_f.matrix).to_3x3()
        m_des = Euler((0.0, 0.0, math.radians(world_yaw)), "XYZ").to_matrix() @ rig.data.bones[ft].matrix_local.to_3x3() @ Euler((math.radians(foot_pitch), 0.0, 0.0), "XYZ").to_matrix()
        ACT._set_q_local(rig, ft, (m_cur.inverted() @ m_des).to_quaternion(), f, pq)


def _key_climax_beat_q3(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], root_local: Vector, facs: dict[str, float], kw: dict[str, Any]) -> None:
    rx_r, ry_r, rz_r = (math.radians(float(v)) for v in kw["rot_xyz"])
    rot_e = Euler((rx_r, ry_r, rz_r), "XYZ")
    rig.location = Vector(kw["pelvis_w"]) - (rot_e.to_matrix() @ root_local)
    rig.rotation_mode, rig.rotation_euler = "XYZ", rot_e
    rig.keyframe_insert("location", frame=int(f)); rig.keyframe_insert("rotation_euler", frame=int(f))
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0))
    br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(10.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec, lid = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8)), kw.get("lid", (-2.0, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))),
        ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0),
        ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ): CLX._set_euler_bone(rig, bn, rx, ry, rz, f, pq)
    lmode = kw.get("leg_mode", "ik_flat")
    if lmode == "vault":
        for side, ul, ll, ft in (("L", (-52.0, -8.0, 12.0), (88.0, 0.0, 0.0), (14.0, 0.0, 0.0)), ("R", (-46.0, 8.0, -10.0), (82.0, 0.0, 0.0), (14.0, 0.0, 0.0))):
            CLX._set_euler_bone(rig, f"upperleg01.{side}", *ul, f, pq); ACT._set_q_local(rig, f"upperleg02.{side}", _Q_ID, f, pq)
            CLX._set_euler_bone(rig, f"lowerleg01.{side}", *ll, f, pq); ACT._set_q_local(rig, f"lowerleg02.{side}", _Q_ID, f, pq)
            CLX._set_euler_bone(rig, f"foot.{side}", *ft, f, pq)
    ACT._apply_hand(rig, "L", kw.get("hand_l", "soft"), f); ACT._apply_hand(rig, "R", kw.get("hand_r", "soft"), f)
    bpy.context.view_layer.update()
    if lmode in ("ik_flat", "ik_supine"):
        for side, ls in (("L", kw["leg_l"]), ("R", kw["leg_r"])): _solve_leg_ik_flat(rig, side, ls[0], ls[1], ls[2], f, pq, float(ls[3]))
    for side, aspec in (("L", kw["arm_l"]), ("R", kw["arm_r"])): ACT._solve_arm_ik(rig, side, aspec[0], aspec[1], f, pq, aspec[2], aspec[3])
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _upgrade_climax_climb_and_supine_q3(scene: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Zero-clip 3-step ladder climb (rot_z=88, flat soles inside Rungs 1/2/3, knees/pelvis clear) + 100% FLUSH supine flop & ceiling glance."""
    rig, body, swap_f = hero["rig"], hero["body"], int(C.TOWER_SWAP_FRAME)
    if (lad := bpy.data.objects.get("V4_P16_BK_Stepladder")) is not None:
        lad.location, lad.rotation_mode = _LADDER_Q3_POS.copy(), "XYZ"
        V4UP._clear_keys_from(lad, 1, paths={"location", "rotation_euler"})
        for fr, rx, ry in ((swap_f, 0.0, 0.0), (1378, 0.0, 0.0), (1382, 0.45, -0.35), (1387, -0.40, 0.30), (1393, 0.25, -0.20), (1402, 0.0, 0.0), (tf, 0.0, 0.0)):
            lad.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(_LADDER_Q3_ROT_Z)), "XYZ"); lad.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(lad, "BEZIER", handle_type="AUTO_CLAMPED")

    V4UP._clear_keys_from(rig, swap_f)
    if body.data.shape_keys: V4UP._clear_keys_from(body.data.shape_keys, swap_f)
    rt_b = rig.data.bones.get("root"); root_local = Vector(rt_b.head_local[:]) if rt_b else Vector((0.0, 0.0607, 0.9304))

    a_rlo = (((1.44, 0.71, 1.05), (1.84, 0.44, 1.24), (3.0, -2.5, -2.5), ((-0.92, 0.06, -0.38), (-0.38, 0.04, -0.92))),
             ((1.44, 1.00, 1.05), (1.84, 1.27, 1.24), (3.0, 2.5, 2.5), ((-0.92, -0.06, -0.38), (-0.38, -0.04, -0.92))))
    a_rmd = (((1.39, 0.72, 1.18), (1.78, 0.45, 1.38), (3.0, -2.5, -2.5), ((-0.92, 0.06, -0.38), (-0.38, 0.04, -0.92))),
             ((1.39, 0.99, 1.18), (1.78, 1.26, 1.38), (3.0, 2.5, 2.5), ((-0.92, -0.06, -0.38), (-0.38, -0.04, -0.92))))
    a_rhi = (((1.33, 0.74, 1.29), (1.70, 0.46, 1.52), (3.5, -2.5, -2.5), ((-0.92, 0.06, -0.38), (-0.38, 0.04, -0.92))),
             ((1.33, 0.98, 1.29), (1.70, 1.26, 1.52), (3.5, 2.5, 2.5), ((-0.92, -0.06, -0.38), (-0.38, -0.04, -0.92))))
    a_cap = (((1.26, 0.75, 1.34), (1.60, 0.48, 1.66), (4.0, -3.0, -3.0), ((-0.90, 0.04, -0.44), (-0.44, 0.02, -0.90))),
             ((1.26, 0.97, 1.34), (1.60, 1.24, 1.66), (4.0, 3.0, 3.0), ((-0.90, -0.04, -0.44), (-0.44, -0.02, -0.90))))
    a_edg = (((0.94, 0.72, 1.40), (1.34, 0.46, 1.68), (4.0, -3.0, -3.0), ((-0.94, -0.04, -0.34), (-0.34, 0.02, -0.94))),
             ((0.94, 1.00, 1.40), (1.34, 1.26, 1.68), (4.0, 3.0, 3.0), ((-0.94, 0.04, -0.34), (-0.34, -0.02, -0.94))))
    a_vlt = (((0.42, 0.80, 1.42), (0.68, 0.56, 1.68), (3.0, -2.0, -2.0), ((-0.70, -0.48, -0.52), (-0.28, 0.04, -0.96))),
             ((0.76, 1.14, 1.42), (0.86, 1.40, 1.68), (3.0, 2.0, 2.0), ((0.40, 0.68, -0.60), (-0.20, 0.04, -0.98))))
    a_sup = (((0.04, 1.38, 1.418), (-0.20, 1.54, 1.46), (2.0, -2.0, -2.0), ((0.97, -0.18, 0.16), (0.04, 0.02, -0.99))),
             ((0.06, 0.76, 1.440), (-0.22, 0.64, 1.47), (2.0, 2.0, 2.0), ((0.94, 0.16, 0.28), (0.04, -0.02, -0.99))))

    l_fl_l, l_fl_r = ((1.98, 0.798, 0.089), (1.64, 0.78, 0.52), 0.0, -90.0), ((2.00, 0.908, 0.089), (1.66, 0.92, 0.52), 0.0, -90.0)
    l_s1_l = ((1.824, 0.798, 0.3480), (1.44, 0.79, 0.76), 0.0, -90.0)
    l_s2_r = ((1.744, 0.904, 0.5570), (1.38, 0.88, 0.96), 0.0, -90.0)
    l_s3_l, l_s3_r = ((1.646, 0.798, 0.7685), (1.30, 0.80, 1.16), 0.0, -90.0), ((1.646, 0.902, 0.7685), (1.30, 0.90, 1.16), 0.0, -90.0)
    l_sp_l, l_sp_r = ((0.62, 1.18, 1.454), (0.42, 1.16, 1.98), 2.0, 82.0), ((0.64, 0.90, 1.454), (0.40, 0.88, 1.96), 2.0, 74.0)

    f_idle = {"FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20, "FACS_BrowUp_Inner": 0.24, "FACS_LipPress": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_climb = {"FACS_BrowFurrow": 0.34, "FACS_LipPress": 0.32, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_vert = {"FACS_EyeWide_L": 0.32, "FACS_EyeWide_R": 0.32, "FACS_BrowUp_Inner": 0.82, "FACS_BrowUp_Outer": 0.48, "FACS_JawOpen_Gasp": 0.24, "FACS_NeckTension": 0.46, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_flop = {"FACS_EyeWide_L": 0.28, "FACS_EyeWide_R": 0.28, "FACS_BrowUp_Inner": 0.50, "FACS_JawOpen_Gasp": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_ceil = {"FACS_Smirk_Cheeky": 0.34, "FACS_Smile_Big": 0.08, "FACS_EyeWide_L": 0.28, "FACS_EyeWide_R": 0.28, "FACS_BrowUp_Inner": 0.58, "FACS_BrowUp_Outer": 0.44, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    p_fl = dict(pelvis_w=(1.96, 0.854, 0.93), rot_xyz=(3.0, 0.0, -90.0), leg_mode="ik_flat", leg_l=l_fl_l, leg_r=l_fl_r, spine=(6.0, 0.0, 0.0), neck=(-2.0, 0.0, 8.0), head=(-8.0, 1.0, 16.0), eye_p=-6.0, eye_yaw=6.0, jaw=0.5, arm_l=a_rlo[0], arm_r=a_rlo[1], hand_l="rung_grip", hand_r="rung_grip")
    p_sp = dict(pelvis_w=(0.12, 1.06, 1.394), rot_xyz=(-90.0, 0.0, 78.0), leg_mode="ik_supine", leg_l=l_sp_l, leg_r=l_sp_r, spine=(0.0, 0.0, 0.0), neck=(5.0, 0.0, -3.0), head=(6.0, 2.0, -6.0), eye_p=-13.0, eye_yaw=-1.5, jaw=0.6, lid=(-2.8, 0.0), arm_l=a_sup[0], arm_r=a_sup[1], hand_l="quilt_rest", hand_r="quilt_rest")
    beats = [
        (1249, f_idle, {**p_fl, "breath": -0.35}), *ACT._blink(1274, f_idle, {**p_fl, "head": (-7.0, 0.8, 18.0), "breath": 0.45}),
        (1296, f_climb, {**p_fl, "pelvis_w": (1.96, 0.854, 0.95), "leg_l": ((1.90, 0.798, 0.26), (1.56, 0.78, 0.66), 0.0, -90.0), "head": (-4.0, 0.0, 16.0), "eye_p": 1.0, "breath": -0.45}),
        (1314, f_climb, {**p_fl, "pelvis_w": (1.98, 0.854, 0.965), "rot_xyz": (4.0, 0.0, -90.0), "leg_l": l_s1_l, "leg_r": ((1.96, 0.908, 0.089), (1.64, 0.92, 0.54), 0.0, -90.0), "spine": (8.0, 0.5, 2.0), "arm_l": a_rmd[0], "arm_r": a_rmd[1], "head": (-3.0, 0.0, 18.0), "eye_p": 1.0, "breath": 0.55}),
        (1332, f_climb, {**p_fl, "pelvis_w": (1.94, 0.854, 1.14), "rot_xyz": (6.0, 0.0, -90.0), "leg_l": l_s1_l, "leg_r": ((1.82, 0.904, 0.45), (1.46, 0.89, 0.88), 0.0, -90.0), "spine": (10.0, -0.5, 2.0), "arm_l": a_rhi[0], "arm_r": a_rhi[1], "head": (-2.5, 0.0, 18.0), "breath": -0.50}),
        (1348, f_climb, {**p_fl, "pelvis_w": (1.93, 0.854, 1.21), "rot_xyz": (7.0, 0.0, -90.0), "leg_l": l_s1_l, "leg_r": l_s2_r, "spine": (11.0, -0.5, 2.0), "arm_l": a_rhi[0], "arm_r": a_rhi[1], "head": (-2.0, 0.0, 18.0), "breath": 0.60}),
        (1364, f_climb, {**p_fl, "pelvis_w": (1.85, 0.854, 1.37), "rot_xyz": (10.0, 0.0, -90.0), "leg_l": ((1.75, 0.798, 0.68), (1.40, 0.79, 1.08), 0.0, -90.0), "leg_r": l_s2_r, "spine": (12.0, 0.5, 2.0), "arm_l": a_cap[0], "arm_r": a_cap[1], "hand_l": "mattress_flat", "hand_r": "rung_grip", "breath": -0.55}),
        (1378, f_vert, {"pelvis_w": (1.78, 0.854, 1.54), "rot_xyz": (15.0, -0.5, -90.0), "leg_mode": "ik_flat", "leg_l": l_s3_l, "leg_r": l_s3_r, "spine": (12.0, -0.5, 2.0), "neck": (2.0, 0.5, 6.0), "head": (8.0, 1.0, 16.0), "eye_p": 8.0, "eye_yaw": 4.0, "jaw": 1.8, "lid": (-3.2, 0.0), "arm_l": a_cap[0], "arm_r": a_cap[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.40}),
        (1382, f_vert, {"pelvis_w": (1.76, 0.854, 1.54), "rot_xyz": (16.0, -1.0, -90.0), "leg_mode": "ik_flat", "leg_l": l_s3_l, "leg_r": l_s3_r, "spine": (13.0, -1.0, 2.0), "neck": (3.0, 0.5, 6.0), "head": (10.0, 1.5, 16.0), "eye_p": 9.5, "eye_yaw": 5.0, "jaw": 2.2, "lid": (-3.6, 0.0), "arm_l": a_cap[0], "arm_r": a_cap[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.65}),
        (1388, f_vert, {"pelvis_w": (1.60, 0.860, 1.52), "rot_xyz": (22.0, 1.0, -90.0), "leg_mode": "ik_flat", "leg_l": l_s3_l, "leg_r": l_s3_r, "spine": (12.0, 0.8, 2.0), "neck": (1.0, 0.0, 4.0), "head": (5.0, 1.0, 12.0), "eye_p": 4.0, "eye_yaw": 2.0, "jaw": 1.4, "lid": (-2.8, 0.0), "arm_l": a_edg[0], "arm_r": a_edg[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": 0.55}),
        (1396, f_climb, {"pelvis_w": (0.72, 1.02, 1.56), "rot_xyz": (-24.0, -8.0, 8.0), "leg_mode": "vault", "spine": (2.0, 0.0, 0.0), "neck": (-2.0, 0.0, -2.0), "head": (-3.0, 0.5, -4.0), "eye_p": -4.0, "eye_yaw": 0.0, "jaw": 1.0, "arm_l": a_vlt[0], "arm_r": a_vlt[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.60}),
        (1402, f_flop, {**p_sp, "pelvis_w": (0.28, 1.04, 1.46), "rot_xyz": (-68.0, -4.0, 56.0), "head": (10.0, 1.0, -4.0), "eye_p": -4.0, "jaw": 1.6, "breath": -0.70}),
        (1408, f_flop, {**p_sp, "pelvis_w": (0.12, 1.06, 1.388), "head": (10.0, 1.5, -5.0), "eye_p": -4.0, "jaw": 1.6, "breath": -0.85}),
        (1415, f_ceil, {**p_sp, "pelvis_w": (0.12, 1.06, 1.398), "head": (5.5, 2.0, -7.0), "eye_p": -13.0, "eye_yaw": -1.5, "jaw": 0.8, "breath": 0.55}),
        (1422, f_ceil, {**p_sp, "pelvis_w": (0.12, 1.06, 1.394), "head": (4.5, 2.5, -8.0), "eye_p": -13.5, "eye_yaw": -2.0, "breath": -0.35}),
        *ACT._blink(1428, f_ceil, {**p_sp, "pelvis_w": (0.12, 1.06, 1.396), "head": (5.0, 2.2, -7.5), "eye_p": -13.0, "eye_yaw": -1.5, "breath": 0.42}),
        (tf, f_ceil, {**p_sp, "pelvis_w": (0.12, 1.06, 1.394), "head": (6.0, 1.2, -6.0), "eye_p": -13.0, "eye_yaw": -1.0, "breath": -0.40}),
    ]
    beats.sort(key=lambda x: x[0])

    ad = rig.animation_data; saved_act, saved_slot = (ad.action, getattr(ad, "action_slot", None)) if ad else (None, None)
    solved, tmp_acts = [], []
    with V4UP._fast_eval_scope({"P16_Hero_Acting", "P16_Bedroom_Env"}, rig=rig):
        if ad: ad.action = None
        try:
            for pb in rig.pose.bones: pb.rotation_mode, pb.rotation_quaternion, pb.rotation_euler, pb.location = "QUATERNION", _Q_ID.copy(), Euler((0.0, 0.0, 0.0), "XYZ"), Vector()
            bpy.context.view_layer.update(); pq: dict[str, Quaternion] = {}
            for fr, facs, kw in beats:
                _key_climax_beat_q3(rig, body, fr, pq, root_local, facs, kw)
                solved.append((fr, rig.location.copy(), rig.rotation_euler.copy(), {pb.name: (pb.rotation_mode, pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.copy()) for pb in rig.pose.bones}))
                if rig.animation_data and rig.animation_data.action not in (None, saved_act): tmp_acts.append(rig.animation_data.action); rig.animation_data.action = None
        finally:
            if ad:
                ad.action = saved_act
                if saved_slot is not None and hasattr(ad, "action_slot"): ad.action_slot = saved_slot
            for ta in set(tmp_acts): bpy.data.actions.remove(ta, do_unlink=True)
        for fr, loc, rot, bpose in solved:
            rig.location, rig.rotation_mode, rig.rotation_euler = loc, "XYZ", rot; rig.keyframe_insert("location", frame=fr); rig.keyframe_insert("rotation_euler", frame=fr)
            for bn, (rm, val) in bpose.items():
                pb = rig.pose.bones[bn]; pb.rotation_mode = rm
                if rm == "QUATERNION": pb.rotation_quaternion = val; pb.keyframe_insert("rotation_quaternion", frame=fr)
                else: pb.rotation_euler = val; pb.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(rig, swap_f - 1)
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(body.data.shape_keys, swap_f - 1)

    V4CHAR.add_v4_living_micro_motion(rig, swap_f, tf, breath_amp=0.62, intensity=0.48, seed=116)
    V4UP._set_cut_const(rig, swap_f - 1)
    rom = CLX.rebalance_forearm_twist_and_rom(rig, C)

    el, er, up = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R"), Vector((0.0, 0.0, 1.0))
    l_eye = bpy.data.objects.get("V5_EyeCatchlight")
    remb = {k: bpy.data.objects.get(nm) for k, nm in (("key", "V4_Rembrandt_Key"), ("fill", "V4_Rembrandt_Fill"), ("rim", "V4_Rembrandt_Rim"))}
    hrim = bpy.data.objects.get("L_V5_HeroCoolRim")
    for lo in [l_eye, *remb.values(), hrim]:
        if lo is not None: V4UP._clear_keys_from(lo, swap_f)
    frs = sorted({swap_f, 1274, 1296, 1308, 1309, 1314, 1332, 1348, 1366, 1382, 1396, 1402, 1408, 1415, 1422, 1428, tf})
    pq_e = None
    with V4UP._fast_eval_scope({"P16_Hero_Acting", "P16_Camera"}, rig=rig):
        for fr in frs:
            scene.frame_set(fr); bpy.context.view_layer.update()
            em = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((-0.54, 1.20, 1.52))
            if l_eye is not None and scene.camera is not None:
                v_cam = (scene.camera.matrix_world.translation - em).normalized()
                v_xy = Vector((v_cam.x, v_cam.y, 0.0))
                cam_l = up.cross(-v_xy.normalized()).normalized() if v_xy.length > 1e-4 else Vector((1.0, 0.0, 0.0))
                lp = em + v_cam * 0.42 + cam_l * 0.16 + Vector((0.0, 0.0, 0.34))
                q = (em - lp).normalized().to_track_quat("-Z", "Y")
                if pq_e is not None and pq_e.dot(q) < 0.0: q = -q
                pq_e, l_eye.location, l_eye.rotation_mode, l_eye.rotation_quaternion = q.copy(), lp, "QUATERNION", q
                l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_quaternion", frame=fr)
            for k, off in (("key", Vector((0.72, -0.78, 0.72))), ("fill", Vector((-1.05, -0.72, 0.32))), ("rim", Vector((-0.72, 0.88, 0.58)))):
                if (lo := remb.get(k)) is not None:
                    lo.location, lo.rotation_euler = em + off, (em - (em + off)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
                    lo.keyframe_insert("location", frame=fr); lo.keyframe_insert("rotation_euler", frame=fr)
            if hrim is not None and fr in (swap_f, 1382, 1408, tf):
                hl = Vector((-0.42, 1.95, 2.48)) if fr < 1408 else Vector((-1.08, 1.88, 2.28))
                hrim.location, hrim.rotation_euler = hl, (em - hl).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
                hrim.keyframe_insert("location", frame=fr); hrim.keyframe_insert("rotation_euler", frame=fr)
    for lo in [l_eye, *remb.values(), hrim]:
        if lo is not None: SA.set_fcurve_interp(lo, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(lo, swap_f - 1)
    return {"climax_beats_q3": len(beats), "rom": rom}


def apply_p16_v5q3_climax_lookdev(scene: Any, col: Any, env: dict[str, Any], props: dict[str, Any], hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Master QA-R3 pass for quilted duvet, zero-clip ladder climb, flush supine bed flop, clean ceiling & Beat 1D/3 key trim."""
    _ = col; tf = int(C.TOTAL_FRAMES)
    return {**Q3DC.fix_duvet_and_pillows_q3(props, C, tf), **_upgrade_climax_climb_and_supine_q3(scene, hero, C, tf), **Q3DC.polish_ceiling_and_hero_lighting_q3(env, C, tf)}
