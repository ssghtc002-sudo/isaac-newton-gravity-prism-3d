"""p16_hero_acting.py — S3-16 Hero Master Acting: Crouched Mattress Grip, Recoil, Ladder Climb & 10:30 Catchlight (<= 350L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs  # noqa: E402
import mpfb_characters as mc, p16_contract as C, p16_hero_shaders as hero_shaders  # noqa: E402
import studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_VISIBLE_RANGES: tuple[tuple[int, int], ...] = ((79, 162), (337, 504), (561, 672), (1177, C.TOTAL_FRAMES))


def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
              Path("/opt/newton_repo/episodes/how-many-mattresses-stop-bullet/assets/goyal_hero_master.blend"), Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
        if p.is_file(): return p
    return _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend"


def _rig_loc_for_pelvis(pelvis_w: tuple[float, float, float], yaw_deg: float, root_local: Vector) -> Vector:
    return Vector(pelvis_w) - (Euler((0.0, 0.0, math.radians(float(yaw_deg))), "XYZ").to_matrix() @ root_local)
def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn
    pb.keyframe_insert("rotation_quaternion", frame=int(f))
def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    _set_q_local(rig, bn, (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion(), f, pq)
def _orient_wrist_frame(rig: Any, s: str, des_fwd: Vector, des_palm: Vector) -> None:
    pb_w, pb_f3, pb_th = rig.pose.bones.get(f"wrist.{s}"), rig.pose.bones.get(f"finger3-1.{s}"), rig.pose.bones.get(f"finger1-1.{s}")
    if pb_w is None or pb_f3 is None or pb_th is None: return
    mw, d1 = rig.matrix_world, des_fwd.normalized(); dp = des_palm - d1 * des_palm.dot(d1)
    if dp.length < 1e-5: return
    dp.normalize(); d3 = dp if s == "L" else -dp; b_des = Matrix((d1, d3.cross(d1).normalized(), d3)).transposed()
    def _delta() -> Quaternion:
        w0 = mw @ pb_w.head; c1 = ((mw @ pb_f3.head) - w0).normalized(); vt = (mw @ pb_th.head) - w0
        c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized(); m_cur = mw.to_3x3() @ pb_w.matrix.to_3x3()
        return (m_cur.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m_cur).to_quaternion().normalized()
    q_d = _delta()
    if (pb_lt := rig.pose.bones.get(f"lowerarm02.{s}")) is not None:
        pb_lt.rotation_mode = "QUATERNION"
        pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, q_d.to_euler("XYZ").y * 0.40, 0.0), "XYZ").to_quaternion()).normalized()
        bpy.context.view_layer.update(); q_d = _delta()
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", (pb_w.rotation_quaternion @ q_d).normalized()
    bpy.context.view_layer.update()


def _solve_arm_ik(rig: Any, side: str, tgt: tuple[float, float, float], pole: tuple[float, float, float], f: int, pq: dict[str, Quaternion], clav: tuple[float, float, float], hframe: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None) -> None:
    s = "L" if side.upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, wr = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}"
    _set_q(rig, f"clavicle.{s}", *clav, f, pq)
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, Vector(tgt), Vector(pole), twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
    bpy.context.view_layer.update()
    if hframe is not None: _orient_wrist_frame(rig, s, Vector(hframe[0]), Vector(hframe[1]))
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: _set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)


def _solve_leg_ik(rig: Any, side: str, foot_tgt: tuple[float, float, float], knee_pole: tuple[float, float, float], foot_pitch: float, f: int, pq: dict[str, Quaternion], foot_yaw: float = 0.0) -> None:
    s = "L" if side.upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, ft = f"upperleg01.{s}", f"upperleg02.{s}", f"lowerleg01.{s}", f"lowerleg02.{s}", f"foot.{s}"
    for bn in (up, up_tw, lo, lo_tw, ft):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    rig_ik.solve_two_bone_ik_world(rig, up, lo, ft, Vector(foot_tgt), Vector(knee_pole), twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
    bpy.context.view_layer.update()
    for bn in (up, up_tw, lo, lo_tw):
        if (pb := rig.pose.bones.get(bn)) is not None: _set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)
    if (pb_f := rig.pose.bones.get(ft)) is not None:
        m_cur = (rig.matrix_world @ pb_f.matrix).to_3x3()
        m_des = Euler((0.0, 0.0, math.radians(foot_yaw)), "XYZ").to_matrix() @ rig.matrix_world.to_3x3() @ rig.data.bones[ft].matrix_local.to_3x3() @ Euler((math.radians(foot_pitch), 0.0, 0.0), "XYZ").to_matrix()
        _set_q_local(rig, ft, (m_cur.inverted() @ m_des).to_quaternion(), f, pq)


def _apply_hand(rig: Any, side: str, mode: str, f: int) -> None:
    presets = {
        "mattress_grip": (22.0, 25.0, 27.0, 29.0, 14.0, (1.8, 0.4, -0.5, -1.8), -9.0),
        "mattress_flat": (14.0, 16.0, 18.0, 20.0, 8.0, (1.8, 0.4, -0.5, -1.8), -6.0),
        "rung_grip": (46.0, 50.0, 52.0, 54.0, 34.0, (0.8, 0.0, -0.4, -0.8), -14.0),
        "quilt_rest": (12.0, 14.0, 16.0, 18.0, 8.0, (2.0, 0.5, -0.6, -2.0), -6.0),
        "knee_rest": (6.0, 7.0, 8.0, 9.0, 4.0, (1.8, 0.5, -0.5, -1.8), -6.0),
        "soft": (24.0, 28.0, 32.0, 36.0, 18.0, (1.5, 0.4, -0.4, -1.5), -8.0),
    }
    if mode not in presets:
        mc.apply_hand_gesture(rig, side.lower(), mode, frame=int(f)); return
    s, sgn = ("L", 1.0) if side.upper().startswith("L") else ("R", -1.0)
    i_c, m_c, r_c, p_c, t_c, spl, t_yaw = presets[mode]
    for slot, fi in enumerate((2, 3, 4, 5)):
        bc, sp = (i_c, m_c, r_c, p_c)[slot], spl[slot] * sgn
        for seg, mul in ((1, 0.82), (2, 1.04), (3, 0.80)):
            if (pb := rig.pose.bones.get(f"finger{fi}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(bc * mul), 0.0, math.radians(sp) if seg == 1 else 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=int(f))
    for seg, rx, rz in ((1, t_c * 0.60, t_yaw * sgn), (2, t_c * 0.92, 0.0), (3, t_c * 0.82, 0.0)):
        if (pb := rig.pose.bones.get(f"finger1-{seg}.{s}")) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(rx), 0.0, math.radians(rz)), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=int(f))


def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float], pl: tuple[float, float, float]) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), (fl, pl)), ((-x, y, z), (-px, py, pz), (cx, cy, cz), ((-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2]))))


def _blink(f_pk: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f_pk - 3, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)}), (f_pk + 5, facs, kw)]


def _key_beat(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], crouch_pos: Vector, root_local: Vector, facs: dict[str, float], kw: dict[str, Any]) -> None:
    yaw = float(kw.get("yaw", 0.0))
    rig.location = _rig_loc_for_pelvis(kw["pelvis_w"], yaw, root_local) if "pelvis_w" in kw else (crouch_pos + Vector(kw.get("root_off", (0.0, 0.0, 0.0))))
    rig.rotation_mode, rig.rotation_euler = "XYZ", Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
    rig.keyframe_insert("location", frame=int(f)); rig.keyframe_insert("rotation_euler", frame=int(f))
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0))
    br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(10.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec, lid = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8)), kw.get("lid", (-1.5, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))),
        ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0),
        ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ):
        _set_q(rig, bn, rx, ry, rz, f, pq)
    leg_mode = kw.get("leg_mode", "crouch")
    if leg_mode == "crouch":
        for side, sgn in (("L", 1.0), ("R", -1.0)):
            _set_q(rig, f"upperleg01.{side}", -50.0, -sgn * 3.5, sgn * 7.5, f, pq); _set_q_local(rig, f"upperleg02.{side}", _Q_ID, f, pq)
            _set_q(rig, f"lowerleg01.{side}", 96.0, 0.0, 0.0, f, pq); _set_q_local(rig, f"lowerleg02.{side}", _Q_ID, f, pq)
            _set_q(rig, f"foot.{side}", -46.0, 0.0, 0.0, f, pq)
    _apply_hand(rig, "L", kw.get("hand_l", "soft"), f); _apply_hand(rig, "R", kw.get("hand_r", "soft"), f)
    bpy.context.view_layer.update()
    if leg_mode == "ik":
        for side, lspec in (("L", kw["leg_l"]), ("R", kw["leg_r"])): _solve_leg_ik(rig, side, lspec[0], lspec[1], lspec[2], f, pq, float(lspec[3]) if len(lspec) > 3 else 0.0)
    for side, aspec in (("L", kw["arm_l"]), ("R", kw["arm_r"])): _solve_arm_ik(rig, side, aspec[0], aspec[1], f, pq, aspec[2], aspec[3])
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _build_timeline_beats() -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    ym1_top, ym3_top, z_top, z_plm, y_lad = C.Y_SINGLE_BACK, C.Y_STACK_BACK, C.Z_MATTRESS_TOP + 0.017, C.Z_MATTRESS_TOP + 0.015, float(C.LADDER_BASE_POS[1])
    rungs = ((1.014, 0.228), (0.986, 0.471), (0.958, 0.713), (0.930, 0.956), (0.902, 1.198), (0.874, 1.441))
    a_m1 = _ap(0.36, ym1_top - 0.068, z_plm, 0.52, 1.06, 0.98, (3.5, 2.5, 3.0), (0.0, -0.960, -0.280), (0.0, 0.280, -0.960))
    a_m1_t = _ap(0.36, ym1_top - 0.064, z_plm + 0.002, 0.53, 1.07, 0.99, (4.5, 3.0, 3.5), (0.0, -0.960, -0.280), (0.0, 0.280, -0.960))
    a_m1_34 = (((0.38, ym1_top - 0.056, z_plm), (0.56, 1.12, 1.00), (4.0, -2.5, -3.0), ((-0.18, -0.945, -0.270), (0.05, 0.270, -0.960))),
               ((-0.24, ym1_top - 0.062, z_plm), (-0.42, 1.06, 1.00), (4.0, 2.5, 3.0), ((0.18, -0.945, -0.270), (-0.05, 0.270, -0.960))))
    a_flinch = (((0.32, 1.32, 1.15), (0.52, 1.50, 0.98), (7.5, -4.5, -4.5), ((0.22, -0.78, 0.58), (0.28, -0.45, -0.84))),
                ((-0.28, 1.24, 1.14), (-0.46, 1.44, 0.96), (7.5, 4.5, 4.5), ((-0.15, -0.80, 0.58), (-0.24, -0.48, -0.84))))
    a_m3 = _ap(0.34, ym3_top - 0.056, z_top, 0.50, 1.28, 1.02, (4.0, 2.5, 3.0), (0.0, -0.965, -0.260), (0.0, 0.260, -0.965))
    a_m3_b = _ap(0.33, ym3_top - 0.052, z_top + 0.002, 0.49, 1.30, 1.03, (5.5, 3.2, 3.6), (0.0, -0.965, -0.260), (0.0, 0.260, -0.965))
    a_m3_r = (((0.26, ym3_top - 0.062, z_plm), (0.42, 1.26, 1.00), (2.5, -2.0, -2.0), ((0.0, -0.965, -0.260), (0.0, 0.260, -0.965))),
              ((-0.22, ym3_top - 0.062, z_plm), (-0.36, 1.26, 1.00), (2.5, 2.0, 2.0), ((0.0, -0.965, -0.260), (0.0, 0.260, -0.965))))

    def _rung_arm(ri: int, s: str, inward: bool = False) -> tuple[Any, ...]:
        xr, zr = rungs[ri]; sgn = -1.0 if s == "L" else 1.0
        if s == "R" and inward: return ((xr + 0.088, y_lad - 0.010, zr + 0.042), (xr + 0.36, y_lad + 0.06, zr - 0.16), (4.5, 3.0, 3.5), ((-0.92, 0.0, -0.39), (-0.39, 0.0, -0.92)))
        return ((xr + 0.088, y_lad + sgn * 0.095, zr + 0.042), (xr + 0.34, y_lad + sgn * 0.28, zr - 0.14), (4.5, sgn * 3.0, sgn * 3.5), ((-0.92, 0.0, -0.39), (-0.39, 0.0, -0.92)))
    def _rung_leg(ri: int, s: str, fl_xy: tuple[float, float] = (1.26, 0.70), fyaw: float = -8.0) -> tuple[Any, ...]:
        sgn = -1.0 if s == "L" else 1.0
        if ri < 0: return ((fl_xy[0], fl_xy[1], 0.089), (fl_xy[0] - 0.25, fl_xy[1] + sgn * 0.14, 0.50), 0.0, 0.0)
        xr, zr = rungs[ri]; y = y_lad + (-0.075 if s == "L" else 0.085)
        return ((xr + 0.180, y, zr + 0.103), (xr - 0.45, y_lad + sgn * 0.54, zr + 0.42), 0.0, fyaw)
    a_6b_l = ((1.36, 0.56, 0.99), (1.48, 0.72, 1.14), (2.0, -2.5, -2.5), ((-0.45, -0.70, -0.55), (-0.55, 0.65, -0.52)))
    a_6b_r = ((1.30, 1.06, 0.96), (1.46, 1.16, 1.12), (2.0, 2.5, 2.5), ((-0.65, -0.55, -0.52), (-0.42, -0.42, -0.80)))
    a_top_br = (((0.52, 0.68, 1.50), (0.76, 0.52, 1.62), (4.0, -3.0, -3.0), ((-0.82, -0.25, -0.51), (-0.48, 0.12, -0.87))),
                ((0.56, 1.02, 1.50), (0.76, 1.22, 1.62), (4.0, 3.0, 3.0), ((-0.82, 0.25, -0.51), (-0.48, -0.12, -0.87))))
    a_perch = (((0.412, 0.595, 1.620), (0.68, 0.84, 1.66), (-1.5, -3.0, -2.5), ((0.12, -0.975, -0.20), (-0.04, -0.20, -0.979))),
               ((0.185, 0.575, 1.630), (-0.12, 0.80, 1.64), (-1.5, 3.0, 2.5), ((0.06, -0.975, -0.22), (0.04, -0.22, -0.975))))
    legs_perch = {"leg_mode": "ik", "leg_l": ((0.44, 0.37, 0.950), (0.46, 0.06, 1.48), -10.0, 0.0), "leg_r": ((0.20, 0.34, 0.950), (0.20, 0.04, 1.48), -10.0, 0.0)}

    f_fear = {"FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_BrowUp_Inner": 0.88, "FACS_BrowUp_Outer": 0.48, "FACS_JawOpen_Gasp": 0.68, "FACS_NostrilFlare": 0.52, "FACS_NeckTension": 0.62, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shock = {"FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_BrowUp_Inner": 0.94, "FACS_BrowUp_Outer": 0.68, "FACS_JawOpen_Gasp": 0.72, "FACS_NostrilFlare": 0.60, "FACS_NeckTension": 0.78, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_flinch = {"FACS_Blink_Both": 0.74, "FACS_BrowFurrow": 0.92, "FACS_CheekSquint_L": 0.58, "FACS_CheekSquint_R": 0.58, "FACS_LipPress": 0.62, "FACS_NostrilFlare": 0.68, "FACS_NeckTension": 0.86, "FACS_JawOpen_Gasp": 0.16}
    f_focus = {"FACS_BrowFurrow": 0.62, "FACS_LipPress": 0.42, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_NeckTension": 0.48, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_stun = {"FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34, "FACS_BrowUp_Inner": 0.66, "FACS_BrowUp_Outer": 0.42, "FACS_JawOpen_Gasp": 0.30, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_deadp = {"FACS_Smirk_Cheeky": 0.22, "FACS_Smile_Big": 0.26, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.16, "FACS_BrowUp_Outer": 0.14, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_climb = {"FACS_BrowFurrow": 0.28, "FACS_LipPress": 0.34, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    p_m1 = dict(spine=(18.0, 0.0, 0.0), neck=(-3.5, 0.0, 0.0), head=(-6.5, 0.0, 5.0), jaw=8.5, eye_p=2.0, eye_yaw=-3.0, lid=(-5.5, 0.4), arm_l=a_m1[0], arm_r=a_m1[1], hand_l="mattress_grip", hand_r="mattress_grip", root_off=(0.0, -0.15, 0.02))
    p_m3 = dict(spine=(6.0, 0.0, 0.0), neck=(-1.0, 0.0, 0.0), head=(-2.0, 0.0, 3.0), jaw=0.0, eye_p=2.5, eye_yaw=-2.5, lid=(-1.8, 0.0), arm_l=a_m3[0], arm_r=a_m3[1], hand_l="mattress_grip", hand_r="mattress_grip")
    p_6b = dict(pelvis_w=(1.32, 0.84, 0.89), yaw=-38.0, leg_mode="ik", leg_l=_rung_leg(-1, "L", (1.30, 0.68)), leg_r=_rung_leg(-1, "R", (1.38, 0.96)), spine=(2.0, 0.0, 0.0), neck=(-2.0, 0.0, 8.0), head=(-6.0, 0.0, 16.0), eye_p=-4.0, eye_yaw=6.0, jaw=0.6, arm_l=a_6b_l, arm_r=a_6b_r, hand_l="soft", hand_r="soft")
    p_perch = dict(pelvis_w=(0.26, 0.74, 1.460), yaw=14.0, **legs_perch, spine=(5.5, -1.5, -2.0), neck=(-1.2, 1.2, -1.5), head=(1.2, 2.0, 4.0), jaw=0.2, eye_p=0.5, eye_yaw=2.5, lid=(-1.6, 0.0), arm_l=a_perch[0], arm_r=a_perch[1], hand_l="mattress_flat", hand_r="mattress_flat")

    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_fear, {**p_m1, "breath": -0.45}), (79, f_fear, {**p_m1, "breath": -0.60, "head": (-7.0, 0.0, 4.5)}),
        (90, f_fear, {**p_m1, "breath": 0.40, "head": (-6.0, -0.4, 5.5), "arm_l": a_m1_t[0], "arm_r": a_m1_t[1]}),
        *_blink(126, f_fear, {**p_m1, "breath": -0.45, "head": (-6.5, 0.4, 5.0)}),
        (158, f_fear, {**p_m1, "breath": 0.85, "arm_l": a_m1_t[0], "arm_r": a_m1_t[1]}),
        (337, f_fear, {**p_m1, "yaw": 28.0, "spine": (12.0, 0.0, 4.0), "head": (-4.0, 0.5, 10.0), "eye_yaw": 4.0, "breath": -0.60, "arm_l": a_m1_34[0], "arm_r": a_m1_34[1], "root_off": (-0.01, -0.02, 0.02)}),
        (392, f_shock, {**p_m1, "yaw": 32.0, "spine": (6.0, -1.0, 5.0), "head": (-1.5, 1.2, 12.0), "jaw": 7.5, "lid": (-5.5, 0.5), "breath": -0.95, "arm_l": a_m1_34[0], "arm_r": a_m1_34[1], "root_off": (-0.02, 0.01, 0.01)}),
        (434, f_flinch, {**p_m1, "yaw": 34.0, "spine": (-6.0, -2.5, 6.0), "neck": (2.5, 1.0, 5.0), "head": (5.5, 3.5, 15.0), "jaw": 2.6, "lid": (8.5, 2.5), "breath": -1.0, "arm_l": a_flinch[0], "arm_r": a_flinch[1], "hand_l": "shock", "hand_r": "shock", "root_off": (-0.03, 0.06, -0.01)}),
        (442, f_flinch, {**p_m1, "yaw": 35.0, "spine": (-8.5, -3.0, 6.5), "neck": (3.0, 1.5, 6.0), "head": (6.5, 4.5, 16.5), "jaw": 2.2, "eye_p": 3.5, "eye_yaw": 5.0, "lid": (9.2, 2.8), "breath": -1.1, "arm_l": a_flinch[0], "arm_r": a_flinch[1], "hand_l": "shock", "hand_r": "shock", "root_off": (-0.04, 0.08, -0.015)}),
        (472, f_stun, {**p_m1, "yaw": 26.0, "spine": (-4.5, -1.5, 3.5), "head": (2.0, 1.0, 10.0), "jaw": 4.5, "lid": (-4.2, 0.4), "breath": 0.65, "arm_l": a_flinch[0], "arm_r": a_flinch[1], "hand_l": "soft", "hand_r": "soft", "root_off": (-0.02, 0.05, -0.01)}),
        (504, f_stun, {**p_m1, "yaw": 16.0, "spine": (-2.0, -0.8, 1.5), "head": (0.5, 0.4, 6.0), "jaw": 2.4, "breath": -0.45, "arm_l": a_m1[0], "arm_r": a_m1[1], "root_off": (0.0, 0.02, 0.0)}),
        (561, f_focus, {**p_m3, "head": (3.0, 0.0, 6.0), "eye_yaw": 4.0, "breath": -0.50}),
        (604, f_focus, {**p_m3, "spine": (8.0, 0.8, -2.5), "head": (4.0, -0.8, -4.5), "eye_yaw": -4.0, "breath": 0.70, "arm_l": a_m3_b[0], "arm_r": a_m3_b[1]}),
        *_blink(626, f_focus, {**p_m3, "spine": (7.0, 0.0, 1.5), "head": (2.0, 0.4, 3.0), "breath": -0.55, "arm_l": a_m3_b[0], "arm_r": a_m3_b[1]}),
        (660, {**f_focus, "FACS_BrowFurrow": 0.78}, {**p_m3, "spine": (4.0, 0.0, 0.0), "head": (-1.5, 0.0, 2.0), "jaw": 1.0, "breath": -0.80, "arm_l": a_m3_b[0], "arm_r": a_m3_b[1]}),
        (672, f_focus, {**p_m3, "spine": (3.0, 0.0, 0.0), "head": (-1.0, 0.0, 2.0), "breath": 0.35, "arm_l": a_m3_b[0], "arm_r": a_m3_b[1]}),
        (1177, f_stun, {**p_m3, "spine": (2.0, 0.0, 0.0), "head": (1.5, 0.0, 5.0), "jaw": 3.2, "eye_p": 4.5, "lid": (-4.5, 0.4), "breath": 0.80, "arm_l": a_m3_r[0], "arm_r": a_m3_r[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat"}),
        (1194, {**f_stun, "FACS_JawOpen_Gasp": 0.16, "FACS_BrowUp_Inner": 0.38}, {**p_m3, "spine": (-1.5, 0.0, 0.0), "head": (-1.0, 0.4, 5.5), "jaw": 1.8, "eye_p": 2.5, "lid": (-2.2, 0.0), "breath": -0.95, "arm_l": a_m3_r[0], "arm_r": a_m3_r[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat"}),
        *_blink(1210, f_deadp, {**p_m3, "spine": (-1.0, 0.0, 0.0), "head": (-0.5, 0.6, 6.0), "jaw": 0.8, "eye_p": 1.2, "breath": 0.50, "arm_l": a_m3_r[0], "arm_r": a_m3_r[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat"}),
        (1248, f_deadp, {**p_m3, "spine": (-0.8, 0.0, 0.0), "head": (0.0, 0.8, 6.5), "jaw": 0.6, "eye_p": 1.0, "breath": -0.45, "arm_l": a_m3_r[0], "arm_r": a_m3_r[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat"}),
        (1249, f_deadp, {**p_6b, "breath": -0.45}),
        *_blink(1278, f_deadp, {**p_6b, "head": (-5.0, 0.0, 18.0), "breath": 0.55}),
        (1308, f_climb, {**p_6b, "pelvis_w": (1.36, 0.80, 0.89), "yaw": -54.0, "spine": (8.0, 0.0, 0.0), "head": (-5.0, 0.0, 16.0), "arm_l": _rung_arm(4, "L"), "arm_r": _rung_arm(4, "R"), "hand_l": "rung_grip", "hand_r": "rung_grip", "breath": -0.50}),
        (1314, f_climb, {"pelvis_w": (1.40, 0.78, 0.94), "yaw": -72.0, "leg_mode": "ik", "leg_l": _rung_leg(0, "L", fyaw=-18.0), "leg_r": _rung_leg(-1, "R", (1.36, 0.90)), "spine": (13.0, 1.0, 2.0), "neck": (-1.5, 0.0, 8.0), "head": (-4.5, 0.0, 22.0), "eye_p": -3.0, "breath": 0.55, "arm_l": _rung_arm(4, "L"), "arm_r": _rung_arm(4, "R"), "hand_l": "rung_grip", "hand_r": "rung_grip"}),
        (1332, f_climb, {"pelvis_w": (1.43, 0.78, 1.05), "yaw": -80.0, "leg_mode": "ik", "leg_l": _rung_leg(0, "L", fyaw=-10.0), "leg_r": ((1.19, 0.87, 0.44), (0.65, 1.24, 0.82), 0.0, -10.0), "spine": (14.0, -1.0, 4.0), "neck": (-1.5, 0.0, 10.0), "head": (-4.0, 0.0, 26.0), "eye_p": -2.5, "breath": -0.55, "arm_l": _rung_arm(4, "L"), "arm_r": _rung_arm(4, "R", True), "hand_l": "rung_grip", "hand_r": "rung_grip"}),
        (1348, f_climb, {"pelvis_w": (1.44, 0.78, 1.13), "yaw": -82.0, "leg_mode": "ik", "leg_l": _rung_leg(0, "L", fyaw=-8.0), "leg_r": _rung_leg(1, "R", fyaw=-8.0), "spine": (15.0, -1.0, 5.0), "neck": (-1.5, 0.0, 10.0), "head": (-3.5, 0.0, 28.0), "eye_p": -2.0, "breath": 0.60, "arm_l": _rung_arm(5, "L"), "arm_r": _rung_arm(4, "R", True), "hand_l": "rung_grip", "hand_r": "rung_grip"}),
        (1350, f_climb, {"pelvis_w": (1.44, 0.78, 1.13), "yaw": -82.0, "leg_mode": "ik", "leg_l": _rung_leg(0, "L", fyaw=-8.0), "leg_r": _rung_leg(1, "R", fyaw=-8.0), "spine": (15.0, -1.0, 5.0), "neck": (-1.5, 0.0, 10.0), "head": (-3.5, 0.0, 28.0), "eye_p": -2.0, "breath": 0.65, "arm_l": _rung_arm(5, "L"), "arm_r": _rung_arm(4, "R", True), "hand_l": "rung_grip", "hand_r": "rung_grip"}),
        (1366, f_climb, {"pelvis_w": (1.39, 0.78, 1.33), "yaw": -78.0, "leg_mode": "ik", "leg_l": _rung_leg(2, "L", fyaw=-12.0), "leg_r": _rung_leg(1, "R", fyaw=-12.0), "spine": (14.0, 1.0, 4.0), "neck": (-1.5, 0.0, 10.0), "head": (-3.0, 0.0, 26.0), "eye_p": -1.0, "breath": -0.60, "arm_l": _rung_arm(5, "L"), "arm_r": _rung_arm(5, "R", True), "hand_l": "rung_grip", "hand_r": "rung_grip"}),
        (1382, f_climb, {"pelvis_w": (0.86, 0.86, 1.50), "yaw": -28.0, "leg_mode": "ik", "leg_l": ((0.64, 0.62, 1.30), (0.56, 0.44, 1.58), -10.0, 0.0), "leg_r": _rung_leg(3, "R", fyaw=-48.0), "spine": (8.0, 0.0, 3.0), "head": (-1.0, 0.0, 14.0), "eye_p": 1.0, "breath": 0.70, "arm_l": a_top_br[0], "arm_r": a_top_br[1], "hand_l": "quilt_rest", "hand_r": "quilt_rest"}),
        (1396, f_deadp, {"pelvis_w": (0.38, 0.78, 1.468), "yaw": 8.0, **legs_perch, "spine": (5.5, -1.4, -1.6), "head": (1.6, 1.4, 6.0), "jaw": 0.2, "eye_p": 0.6, "breath": -0.45, "arm_l": a_perch[0], "arm_r": a_perch[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat"}),
        (1408, f_deadp, {**p_perch, "spine": (5.2, -1.5, -2.0), "breath": -0.65}),
        *_blink(1422, f_deadp, {**p_perch, "spine": (5.8, -1.6, -2.2), "head": (1.6, 1.8, 3.5), "breath": 0.50}),
        (C.TOTAL_FRAMES, f_deadp, {**p_perch, "spine": (5.5, -1.5, -2.0), "head": (1.2, 2.2, 4.2), "breath": -0.40}),
    ]
    return sorted(beats, key=lambda x: x[0])


def _set_cut_constant(obj: Any, cut_frame: int) -> None:
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in fc.keyframe_points:
            if abs(float(kp.co.x) - float(cut_frame)) < 0.25: kp.interpolation = "CONSTANT"


def _setup_and_track_catchlight(scene: Any, col: Any, rig: Any, eyes: Any, tear_m: list[Any], eye_catchlight: Any, eyes_only_col: Any) -> tuple[Any, list[str]]:
    """Link eye meshes to eyes_only_col & keyframe 155W eye_catchlight at off-axis 10:30 tracking live eye coords."""
    ll_col = bpy.data.collections.get(eyes_only_col) if isinstance(eyes_only_col, str) else eyes_only_col
    if ll_col is None: ll_col = bpy.data.collections.get("LL_P16_EyesOnly") or bpy.data.collections.new("LL_P16_EyesOnly")
    linked = []
    for ob in [eyes] + list(tear_m or ()):
        if ob is not None:
            if ll_col not in ob.users_collection: ll_col.objects.link(ob)
            linked.append(ob.name)
    l_eye = eye_catchlight or bpy.data.objects.get("L_P16_EyeCatchlight")
    if l_eye is None:
        l_eye = bpy.data.objects.new("L_P16_EyeCatchlight", bpy.data.lights.new("L_P16_EyeCatchlight", type="AREA"))
        col.objects.link(l_eye)
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 155.0, (0.98, 0.99, 1.00), "SQUARE", 0.032
    if hasattr(ld, "spread"): ld.spread = math.radians(48.0)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.0
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    if hasattr(l_eye, "visible_transmission"): l_eye.visible_transmission = False
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear()
    sample_fs = sorted({79, 90, 120, 162, 337, 392, 442, 472, 504, 561, 612, 672, 1177, 1194, 1248, 1249, 1264, 1278, 1308, 1309, 1314, 1332, 1348, 1350, 1366, 1382, 1396, 1408, 1410, 1424, C.TOTAL_FRAMES})
    el, er, up = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R"), Vector((0.0, 0.0, 1.0))
    for fr in sample_fs:
        if scene is not None: scene.frame_set(int(fr))
        bpy.context.view_layer.update()
        eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(C.HERO_EYES_WORLD)
        v_cam = Vector(C.camera_pose_tuple(fr)[0]) - eye_mid
        v_xy = Vector((v_cam.x, v_cam.y, 0.0))
        v_xy = v_xy.normalized() if v_xy.length > 1e-4 else Vector((0.6, -0.8, 0.0)).normalized()
        cam_left = up.cross(-v_xy).normalized()
        l_eye.location = eye_mid + v_xy * 0.56 + cam_left * 0.36 + Vector((0.0, 0.0, 0.24))
        l_eye.rotation_mode, l_eye.rotation_euler = "XYZ", (eye_mid - l_eye.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED")
    for cut_f in (162, 504, 672, C.TOWER_SWAP_FRAME - 1, 1308): _set_cut_constant(l_eye, cut_f)
    return l_eye, linked


def build_hero_acting(scene: Any, col: Any, eye_catchlight: Any = None, eyes_only_col: Any = None) -> dict[str, Any]:
    """Load Goyal Hero Master, apply S3-16 shaders, animate bedroom/ladder beats, hide macro beats & track catchlight."""
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None:
            if hasattr(cc, "shape"): cc.shape = "THICK"
            if hasattr(cc, "subdivisions"): cc.subdivisions = 2
        if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"
    hero = hero_master.load_goyal_hero_master(col, pos=(0.0, 0.0, 0.0), yaw_rad=0.0, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES):
        hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190: hero_facs.upgrade_goyal_hero_rig(rig, body)
    rig_ik.force_rigify_fk_arms(rig)

    el_d, er_d, rt_b = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R"), rig.data.bones.get("root")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    root_local = Vector(rt_b.head_local[:]) if rt_b is not None else Vector((0.0, 0.0607, 0.9304))
    crouch_pos = Vector((float(C.HERO_EYES_WORLD[0]) - float(eye_loc.x), float(C.HERO_EYES_WORLD[1]) - float(eye_loc.y), float(C.HERO_EYES_WORLD[2]) - float(eye_loc.z)))
    rig.location, rig.rotation_mode, rig.rotation_euler = crouch_pos.copy(), "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    shader_info = hero_shaders.apply_hero_shaders(hero, col)
    hero_shaders.hide_legacy_meshes(hero)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False

    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig and not hero_shaders.is_perm_hidden(o)]
    for o, _ in saved_vis: o.hide_viewport = True
    bpy.context.view_layer.update()

    pq, beats = {}, _build_timeline_beats()
    for fr, facs, kw in beats: _key_beat(rig, body, fr, pq, crouch_pos, root_local, facs, kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    _set_cut_constant(rig, C.TOWER_SWAP_FRAME - 1)
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
                if abs(float(kp.co.x) - float(C.TOWER_SWAP_FRAME - 1)) < 0.25: kp.interpolation = "CONSTANT"
    for o, hv in saved_vis: o.hide_viewport = hv
    for ob_h in (hero.get("shirt"), hero.get("pockets")):
        if ob_h and ob_h.data.shape_keys and (kb := ob_h.data.shape_keys.key_blocks.get("SeatedHemLift")):
            for fr, vl in ((1, 0.0), (1380, 0.0), (1396, 1.0), (C.TOTAL_FRAMES, 1.0)): kb.value = vl; kb.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(ob_h.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    hero_vis_objs = {o for o in ([rig, body, eyes] + list(hero.get("objects") or ()) + list(rig.children_recursive)) if o is not None and not o.hide_render and not hero_shaders.is_perm_hidden(o)}
    for o in hero_vis_objs: SA.keyframe_visibility(o, list(_VISIBLE_RANGES), total_frames=C.TOTAL_FRAMES)
    hero_shaders.hide_legacy_meshes(hero)

    l_eye, eye_ll_linked = _setup_and_track_catchlight(scene, col, rig, eyes, list(hero.get("tear_meniscus") or ()), eye_catchlight, eyes_only_col)
    if scene is not None: scene.frame_set(90)
    bpy.context.view_layer.update()
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(C.HERO_EYES_WORLD)
    if scene is not None: scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "eye_mid": eye_mid, "eye_catchlight": l_eye, "eye_ll_linked": eye_ll_linked,
        "shader_info": shader_info, "pose_info": {"keyframes": len(beats), "crouch_pos": tuple(crouch_pos)},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")},
    }
