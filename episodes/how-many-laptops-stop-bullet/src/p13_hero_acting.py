"""p13_hero_acting.py — S3-13 Standing Hero Rig, Eye Calibration, Catchlight Linking & 11-Beat Acting (<= 350L)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_goyal_hero_master as hero_master  # noqa: E402
import goyal_hero_rig_facs as hero_facs  # noqa: E402
import mpfb_characters as mc  # noqa: E402
import p13_hero_shaders as hero_shaders  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))


def _resolve_master_blend() -> Path:
    for p in (
        _EP_SRC.parent / "assets" / "goyal_hero_master.blend",
        _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
        Path("/opt/newton_repo/episodes/how-many-laptops-stop-bullet/assets/goyal_hero_master.blend"),
        Path("/opt/newton_repo/assets/goyal_hero_master.blend"),
    ):
        if p.is_file():
            return p
    return _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend"


def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None:
        return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0:
        qn = -qn
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = qn.copy(), "QUATERNION", qn
    pb.keyframe_insert("rotation_quaternion", frame=int(f))


def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones:
        return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion()
    _set_q_local(rig, bn, q, f, pq)


def _orient_wrist_frame(rig: Any, s: str, des_fwd: Vector, des_palm: Vector) -> None:
    pb_w, pb_f3, pb_th = rig.pose.bones.get(f"wrist.{s}"), rig.pose.bones.get(f"finger3-1.{s}"), rig.pose.bones.get(f"finger1-1.{s}")
    if pb_w is None or pb_f3 is None or pb_th is None:
        return
    mw, d1 = rig.matrix_world, des_fwd.normalized()
    dp = des_palm - d1 * des_palm.dot(d1)
    if dp.length < 1e-5:
        return
    dp.normalize()
    d3 = dp if s == "L" else -dp
    b_des = Matrix((d1, d3.cross(d1).normalized(), d3)).transposed()
    w0 = mw @ pb_w.head
    c1 = ((mw @ pb_f3.head) - w0).normalized()
    vt = (mw @ pb_th.head) - w0
    c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized()
    m_cur = mw.to_3x3() @ pb_w.matrix.to_3x3()
    q_d = (m_cur.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m_cur).to_quaternion().normalized()
    if (pb_lt := rig.pose.bones.get(f"lowerarm02.{s}")) is not None:
        pb_lt.rotation_mode = "QUATERNION"
        pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, q_d.to_euler("XYZ").y * 0.30, 0.0), "XYZ").to_quaternion()).normalized()
        bpy.context.view_layer.update()
        w0 = mw @ pb_w.head
        c1 = ((mw @ pb_f3.head) - w0).normalized()
        vt = (mw @ pb_th.head) - w0
        c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized()
        m_cur = mw.to_3x3() @ pb_w.matrix.to_3x3()
        q_d = (m_cur.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m_cur).to_quaternion().normalized()
    pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", (pb_w.rotation_quaternion @ q_d).normalized()
    bpy.context.view_layer.update()


def _solve_arm_ik_world(
    rig: Any, side: str, tgt_w: tuple[float, float, float], pole_w: tuple[float, float, float],
    f: int, pq: dict[str, Quaternion], clav_deg: tuple[float, float, float],
    hframe: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
) -> None:
    s = "L" if side.upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, wr = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}"
    _set_q(rig, f"clavicle.{s}", *clav_deg, f, pq)
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, Vector(tgt_w), Vector(pole_w), twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
    bpy.context.view_layer.update()
    if hframe is not None:
        _orient_wrist_frame(rig, s, Vector(hframe[0]), Vector(hframe[1]))
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None:
            _set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)


def _key_beat(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], base_pos: tuple[float, float, float], facs: dict[str, float], **kw: Any) -> None:
    rig.location = Vector(base_pos) + Vector(kw.get("root_off", (0.0, 0.0, 0.0)))
    rig.keyframe_insert("location", frame=int(f))
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        _set_q(rig, f"upperleg01.{side}", -4.0, 0.0, sgn * 3.0, f, pq)
        _set_q(rig, f"lowerleg01.{side}", 7.5, 0.0, 0.0, f, pq)
        _set_q(rig, f"foot.{side}", -3.5, 0.0, 0.0, f, pq)
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0))
    br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(14.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8))
    lid = kw.get("lid", (-3.0, 0.0))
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
    mc.apply_hand_gesture(rig, "l", kw.get("hand_l", "relaxed"), frame=int(f))
    mc.apply_hand_gesture(rig, "r", kw.get("hand_r", "relaxed"), frame=int(f))
    bpy.context.view_layer.update()
    for side, a_spec in (("L", kw["arm_l"]), ("R", kw["arm_r"])):
        _solve_arm_ik_world(rig, side, a_spec[0], a_spec[1], f, pq, a_spec[2], a_spec[3])
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _ap(x: float, y: float, z: float, px: float, py: float, pz: float, clav: tuple[float, float, float], fl: tuple[float, float, float] | None = None, pl: tuple[float, float, float] | None = None) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav
    hl = (fl, pl) if (fl and pl) else None
    hr = ((-fl[0], fl[1], fl[2]), (-pl[0], pl[1], pl[2])) if (fl and pl) else None
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), hl), ((-x, y, z), (-px, py, pz), (cx, cy, cz), hr))


def _blink(f_pk: int, facs: dict[str, float], kw: dict[str, Any]) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    return [(f_pk - 3, facs, kw), (f_pk, {**facs, "FACS_Blink_Both": 0.96}, {**kw, "lid": (14.0, 0.0)}), (f_pk + 5, facs, kw)]


def _build_timeline_beats(C: Any) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    tf = int(getattr(C, "TOTAL_FRAMES", 1440))
    # Arm targets stay clear of workbench (Z>=0.98m), laptops/backpack (|X|>=0.23m or Y>=1.04m) & camera-to-eyes ray!
    a_desk = _ap(0.275, 1.070, 1.005, 0.42, 1.24, 1.02, (2.0, 2.0, 2.5), (-0.10, -0.96, -0.25), (0.0, 0.25, -0.96))
    a_wide = _ap(0.265, 0.920, 1.060, 0.44, 1.18, 1.04, (4.5, 4.0, 4.5), (-0.08, -0.98, -0.10), (-0.98, 0.08, 0.0))
    a_clmp = _ap(0.232, 0.875, 1.065, 0.42, 1.16, 1.04, (5.0, 4.5, 5.0), (-0.05, -0.99, -0.05), (-0.99, 0.05, 0.0))
    a_recl = (
        ((0.355, 1.135, 1.025), (0.48, 1.28, 1.00), (6.0, -4.0, -4.0), ((0.20, -0.92, -0.32), (0.0, 0.30, -0.95))),
        ((-0.310, 1.055, 1.265), (-0.48, 1.18, 1.08), (11.0, 6.0, 6.0), ((-0.25, -0.70, 0.66), (0.12, -0.96, -0.25))),
    )  # Right (-X) hand raised protectively to side, clear of eyes/face; Left (+X) braces low outside cam ray
    a_grab = _ap(0.235, 0.965, 1.035, 0.42, 1.18, 1.00, (4.0, 3.0, 3.0), (-0.08, -0.96, -0.26), (-0.95, 0.10, -0.28))
    a_lift = _ap(0.215, 1.125, 1.265, 0.46, 1.28, 1.08, (11.0, 5.0, 5.0), (-0.10, -0.60, 0.78), (-0.92, 0.32, 0.22))
    a_strp = _ap(0.180, 1.150, 1.200, 0.42, 1.30, 1.02, (5.5, 3.0, 3.0), (-0.08, -0.82, 0.56), (-0.95, 0.25, 0.16))
    a_crck = (
        ((0.145, 1.395, 0.885), (0.43, 1.44, 0.98), (3.0, -5.0, -8.0), ((-0.86, 0.45, -0.22), (0.0, -0.96, 0.25))),
        ((-0.180, 1.145, 1.195), (-0.42, 1.30, 1.02), (6.5, 3.5, 3.5), ((0.08, -0.82, 0.56), (0.95, 0.25, 0.16))),
    )  # Left (+X) reaches cleanly behind lower lumbar; Right (-X) holds heavy strap
    f_alrt = {"FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34, "FACS_BrowUp_Inner": 0.28, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_shk1 = {"FACS_EyeWide_L": 0.76, "FACS_EyeWide_R": 0.76, "FACS_BrowUp_Inner": 0.72, "FACS_BrowUp_Outer": 0.55, "FACS_JawOpen_Gasp": 0.42, "FACS_NeckTension": 0.55}
    f_fire = {"FACS_EyeWide_L": 0.92, "FACS_EyeWide_R": 0.92, "FACS_BrowUp_Inner": 0.94, "FACS_BrowUp_Outer": 0.84, "FACS_JawOpen_Gasp": 0.64, "FACS_NostrilFlare": 0.66, "FACS_NeckTension": 0.80}
    f_focs = {"FACS_BrowFurrow": 0.68, "FACS_LipPress": 0.50, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_NeckTension": 0.52}
    f_stun = {"FACS_EyeWide_L": 0.62, "FACS_EyeWide_R": 0.62, "FACS_BrowUp_Inner": 0.68, "FACS_BrowUp_Outer": 0.48, "FACS_JawOpen_Gasp": 0.34, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_relf = {"FACS_Smile_Big": 0.38, "FACS_Smirk_Cheeky": 0.32, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_heav = {"FACS_BrowFurrow": 0.52, "FACS_LipPress": 0.48, "FACS_NeckTension": 0.68, "FACS_NostrilFlare": 0.42, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16}
    f_crck = {"FACS_BrowFurrow": 0.74, "FACS_BrowUp_Inner": 0.56, "FACS_NoseScrunch": 0.44, "FACS_LipCornerDown": 0.78, "FACS_LipPress": 0.50, "FACS_NeckTension": 0.82, "FACS_EyeWide_L": 0.12, "FACS_EyeWide_R": 0.12, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    p_base = dict(spine=(2.0, 0.0, 0.0), neck=(0.5, 0.0, 0.0), head=(1.5, 0.0, 3.0), jaw=0.0, eye_p=2.5, eye_yaw=-1.5, lid=(-3.0, 0.0), arm_l=a_desk[0], arm_r=a_desk[1], hand_l="relaxed", hand_r="relaxed")
    p_fire = dict(spine=(-8.5, -2.5, -4.0), neck=(-2.5, 0.0, 2.0), head=(-5.0, 2.0, 6.0), jaw=7.2, eye_p=4.5, eye_yaw=-2.0, lid=(-8.5, 1.5), arm_l=a_recl[0], arm_r=a_recl[1], hand_l="relaxed", hand_r="shock", root_off=(0.0, 0.045, -0.015))
    p_focs = dict(spine=(5.5, 0.0, 0.0), neck=(1.5, 0.0, 0.0), head=(4.5, 0.0, 3.5), jaw=0.0, eye_p=5.5, eye_yaw=-1.5, lid=(-2.5, 0.0), arm_l=a_wide[0], arm_r=a_wide[1], hand_l="relaxed", hand_r="relaxed")
    p_relf = dict(spine=(2.5, 0.0, 0.0), neck=(1.0, 0.0, 1.5), head=(5.5, 0.5, 5.0), jaw=0.8, eye_p=8.5, eye_yaw=-2.5, lid=(-3.5, 0.0), arm_l=a_desk[0], arm_r=a_desk[1], hand_l="relaxed", hand_r="relaxed")
    p_crck = dict(spine=(8.5, -9.5, 5.5), neck=(2.0, 4.0, 3.0), head=(4.0, -5.5, 9.5), jaw=2.2, eye_p=1.5, eye_yaw=-4.0, lid=(-1.0, 1.0), arm_l=a_crck[0], arm_r=a_crck[1], hand_l="relaxed", hand_r="grip", root_off=(0.015, 0.025, -0.042))
    beats: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_alrt, {**p_base, "breath": -0.45}), (45, f_alrt, {**p_base, "breath": 0.55}),
        # 1B (73..198): Alert expectant tracking -> f156 Laptop #1 punch reaction
        (73, f_alrt, {**p_base, "breath": -0.50, "eye_p": 1.8}),
        *_blink(116, f_alrt, {**p_base, "breath": 0.65, "eye_p": 3.4, "head": (2.2, 0.0, 3.5)}),
        (152, f_alrt, {**p_base, "breath": -0.55, "eye_p": 4.2}),
        (160, f_shk1, {**p_base, "spine": (-2.5, 0.0, -1.5), "head": (-1.5, 0.8, 4.5), "jaw": 3.6, "eye_p": 4.8, "lid": (-7.0, 1.0), "breath": -0.90}),
        (194, f_shk1, {**p_base, "spine": (-1.5, 0.0, -1.0), "head": (0.8, 0.4, 3.5), "jaw": 2.4, "eye_p": 5.2, "breath": 0.65}),
        # 1C (199..468): Micro-breathing & blinks behind macro shot
        *_blink(256, f_shk1, {**p_base, "breath": -0.50, "jaw": 2.8, "eye_p": 5.6}),
        (330, f_shk1, {**p_base, "breath": 0.65, "jaw": 3.4, "eye_p": 6.0}),
        *_blink(412, f_shk1, {**p_base, "breath": -0.55, "jaw": 3.8, "eye_p": 6.2}),
        # 2A (469..642): Startled lean-back recoil as Li-Ion sparks/smoke/fire erupt (f480..620), jaw <= 8 deg
        (472, f_shk1, {**p_base, "spine": (-2.0, 0.0, -1.0), "jaw": 3.5, "eye_p": 5.8, "breath": 0.50}),
        (486, f_fire, {**p_fire, "spine": (-5.0, -1.2, -2.5), "jaw": 5.4, "breath": -0.85, "root_off": (0.0, 0.022, -0.008)}),
        (528, f_fire, {**p_fire, "jaw": 6.8, "breath": 0.80}),
        *_blink(558, f_fire, {**p_fire, "jaw": 7.0, "breath": -0.75}),
        (586, f_fire, {**p_fire, "spine": (-9.2, -2.8, -4.5), "jaw": 7.4, "breath": 0.85}),
        (638, f_fire, {**p_fire, "spine": (-8.0, -2.0, -3.5), "jaw": 6.2, "breath": -0.60}),
        # 2B (643..706): Smooth rewind recovery back to upright stance
        (674, f_shk1, {**p_base, "spine": (-3.0, -0.8, -1.5), "jaw": 3.2, "breath": 0.45}),
        (704, f_alrt, {**p_base, "breath": -0.35}),
        # 3 (707..774): Leaning forward focused as 3 laptops clamp zero-gap tight
        (712, f_focs, {**p_focs, "breath": 0.60}),
        (742, f_focs, {**p_focs, "spine": (6.2, 0.0, 1.0), "head": (5.2, 0.0, 4.0), "breath": -0.65, "arm_l": a_clmp[0], "arm_r": a_clmp[1]}),
        (770, f_focs, {**p_focs, "spine": (4.8, 0.0, 0.0), "breath": 0.50, "arm_l": a_clmp[0], "arm_r": a_clmp[1]}),
        # 4A..5 (775..1140): Braced focus, micro-breathing, blinks & f1098 dead-stop flinch
        *_blink(840, f_focs, {**p_base, "spine": (1.0, 0.0, 0.0), "breath": -0.50, "eye_p": 4.2}),
        (940, f_focs, {**p_base, "spine": (0.5, 0.0, 0.0), "breath": 0.60, "eye_p": 4.8}),
        *_blink(1020, f_focs, {**p_base, "spine": (0.8, 0.0, 0.0), "breath": -0.55, "eye_p": 5.4}),
        (1098, f_shk1, {**p_base, "spine": (-3.5, 0.0, 0.0), "head": (-2.0, 0.6, 4.5), "jaw": 4.8, "lid": (-8.0, 1.2), "breath": -0.90}),
        (1134, f_stun, {**p_relf, "head": (6.8, 0.0, 4.5), "jaw": 3.6, "eye_p": 9.5, "lid": (-6.8, 0.8), "breath": 0.45}),
        # 6A (1141..1236): Stunned relieved double-take staring down at trapped bullet in Laptop #3 -> amazed half-smile
        (1156, f_stun, {**p_relf, "spine": (3.2, 0.0, 0.0), "head": (7.2, 0.0, 4.8), "jaw": 3.4, "eye_p": 9.8, "lid": (-6.6, 0.6), "breath": -0.55}),
        *_blink(1176, f_stun, {**p_relf, "spine": (2.8, 0.0, 0.0), "head": (6.5, 0.4, 5.2), "jaw": 1.6, "eye_p": 9.0, "breath": 0.65}),
        (1204, f_relf, {**p_relf, "spine": (1.8, 0.0, 0.0), "head": (4.8, 1.0, 5.8), "jaw": 0.8, "eye_p": 8.0, "breath": -0.50}),
        (1234, f_relf, {**p_relf, "spine": (2.2, 0.0, 0.0), "head": (5.0, 0.6, 5.0), "jaw": 0.6, "eye_p": 7.6, "breath": 0.50}),
        # 6B (1237..1440): Hoist heavy 6kg 3-laptop backpack (f1248) -> deadpan lower-back crick wince (f1326..1440)
        (1248, f_heav, {**p_base, "spine": (9.5, 0.0, 0.0), "head": (6.5, 0.0, 3.0), "eye_p": 6.5, "breath": -0.65, "arm_l": a_grab[0], "arm_r": a_grab[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.0, 0.010, -0.024)}),
        (1276, f_heav, {**p_base, "spine": (-4.5, 0.0, 2.5), "head": (-2.0, -1.0, 4.5), "jaw": 1.8, "eye_p": 1.0, "breath": 0.90, "arm_l": a_lift[0], "arm_r": a_lift[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.0, 0.015, -0.010)}),
        (1312, f_heav, {**p_base, "spine": (3.0, 0.0, 1.0), "head": (1.5, 0.0, 5.0), "jaw": 0.5, "eye_p": 1.2, "breath": -0.55, "arm_l": a_strp[0], "arm_r": a_strp[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.0, 0.018, -0.018)}),
        (1324, f_heav, {**p_base, "spine": (3.2, -0.5, 1.2), "head": (1.8, -0.5, 5.5), "jaw": 0.6, "breath": 0.25, "arm_l": a_strp[0], "arm_r": a_strp[1], "hand_l": "grip", "hand_r": "grip", "root_off": (0.0, 0.018, -0.018)}),
        (1330, f_crck, {**p_crck, "breath": -0.90}),
        (1356, f_crck, {**p_crck, "spine": (9.2, -10.2, 6.0), "head": (4.6, -6.2, 10.5), "breath": 0.55}),
        *_blink(1386, f_crck, {**p_crck, "spine": (8.6, -9.6, 5.6), "head": (4.2, -5.8, 10.0), "breath": -0.50}),
        (1416, f_crck, {**p_crck, "spine": (9.0, -10.0, 5.8), "head": (4.5, -6.0, 10.2), "breath": 0.55}),
        (tf, f_crck, {**p_crck, "spine": (8.8, -9.8, 5.6), "head": (4.3, -5.8, 10.0), "breath": -0.40}),
    ]
    return sorted(beats, key=lambda x: x[0])


def build_hero_acting(scene: Any, col: Any, C: Any, env_root: Any = None, eye_ll_col: Any = None) -> dict[str, Any]:
    """Load pre-baked Goyal Hero Master standing behind workbench, apply V22 shaders & bake 11-beat acting."""
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None:
            if hasattr(cc, "shape"):
                cc.shape = "THICK"
            if hasattr(cc, "subdivisions"):
                cc.subdivisions = 2
        if hasattr(scene.render, "hair_type"):
            scene.render.hair_type = "STRAND"
    hero = hero_master.load_goyal_hero_master(col, pos=(0.0, 0.0, 0.0), yaw_rad=0.0, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES):
        hero_facs.build_goyal_facs_shapekeys(body, rig)
    if len(rig.data.bones) < 190:
        hero_facs.upgrade_goyal_hero_rig(rig, body)
    rig_ik.force_rigify_fk_arms(rig)

    # Exact vertical & Y offset from rig rest eye bones -> eyes land right at HERO_EYES_WORLD (0, 1.150, 1.420), crown <= 1.550m
    tgt_eyes = tuple(getattr(C, "HERO_EYES_WORLD", (0.0, 1.150, 1.420)))
    el_d, er_d = rig.data.bones.get("eye.L"), rig.data.bones.get("eye.R")
    eye_loc = (el_d.head_local + er_d.head_local) * 0.5 if (el_d and er_d) else Vector((0.0, -0.1298, 1.6422))
    base_pos = (float(tgt_eyes[0]) - float(eye_loc.x), float(tgt_eyes[1]) - float(eye_loc.y), float(tgt_eyes[2]) - float(eye_loc.z))
    rig.location = Vector(base_pos)
    rig.rotation_mode, rig.rotation_euler = "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    ll_col = bpy.data.collections.get(eye_ll_col) if isinstance(eye_ll_col, str) else (eye_ll_col or bpy.data.collections.get("LL_P13_EyesOnly"))
    eye_ll_linked: list[str] = []
    if ll_col is not None:
        for ob in [eyes] + list(hero.get("tear_meniscus") or ()):
            if ob is not None:
                if ll_col not in ob.users_collection:
                    ll_col.objects.link(ob)
                eye_ll_linked.append(ob.name)

    shader_info = hero_shaders.apply_all_p13_hero_shaders(hero)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"):
            ob.cycles.use_motion_blur = False

    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data:
        body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig]
    for o, _ in saved_vis:
        o.hide_viewport = True
    bpy.context.view_layer.update()
    pq: dict[str, Quaternion] = {}
    beats = _build_timeline_beats(C)
    for fr, facs, kw in beats:
        _key_beat(rig, body, fr, pq, base_pos, facs, **kw)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    sk = getattr(body.data, "shape_keys", None)
    ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    for o, hv in saved_vis:
        o.hide_viewport = hv
    if scene is not None:
        scene.frame_set(96)
    bpy.context.view_layer.update()
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(tgt_eyes)
    if scene is not None:
        scene.frame_set(1)
    return {
        "rig": rig, "body": body, "eyes": eyes, "env_root": env_root, "eye_mid": eye_mid,
        "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
        "pose_info": {"keyframes": len(beats), "base_pos": base_pos},
        "parts": {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")},
    }
