"""p12_hero_acting.py — S3-12 V21 Bedroom Hero Master Loader, Bed-Propped Rig & 9-Beat Comedy Acting (<= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs  # noqa: E402
import mpfb_characters as mc, p12_hero_shaders as hero_shaders  # noqa: E402
import studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
# Calibrated so pelvis rests cleanly on mattress (0, 1.32, 0.580), forehead sits at (0, 1.160, 1.280),
# eyes sit at (0, 1.19..1.28, 1.28..1.295) & legs sit inside Z=[0.55, 0.62] under the quilted duvet!
_DEFAULT_RIG_POS = (0.0, 1.323, -0.364)


def _resolve_master_blend() -> Path:
    for p in (
        _EP_SRC.parent / "assets" / "goyal_hero_master.blend",
        _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend",
        Path("/opt/newton_repo/episodes/how-many-pillows-stop-bullet/assets/goyal_hero_master.blend"),
        Path("/opt/newton_repo/assets/goyal_hero_master.blend"),
    ):
        if p.is_file():
            return p
    return _EP_SRC.parent / "assets" / "goyal_hero_master.blend"


def _configure_cycles_curves(scene: Any) -> None:
    if scene is None:
        return
    if (cc := getattr(scene, "cycles_curves", None)) is not None:
        if hasattr(cc, "shape"): cc.shape = "THICK"
        if hasattr(cc, "subdivisions"): cc.subdivisions = 2
    if hasattr(scene.render, "hair_type"):
        scene.render.hair_type = "STRAND"


def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None:
        return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0:
        qn = -qn
    pq[bn] = qn.copy()
    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qn
    pb.keyframe_insert("rotation_quaternion", frame=int(f))


def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones:
        return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    q_loc = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion()
    _set_q_local(rig, bn, q_loc, f, pq)


def _pose_bed_legs(rig: Any, f: int, pq: dict[str, Quaternion], tense: float = 0.0) -> None:
    """Keep legs extended forward (-Y) on mattress under quilted duvet w/ gentle knee bend (ZERO mattress/duvet poke)."""
    th_rx, sh_rx, ft_rx = -92.0 - 1.5 * float(tense), 6.5 + 1.5 * float(tense), 32.0
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        _set_q(rig, f"upperleg01.{side}", th_rx, -sgn * 2.5, sgn * 4.5, f, pq)
        _set_q_local(rig, f"upperleg02.{side}", _Q_ID, f, pq)
        _set_q(rig, f"lowerleg01.{side}", sh_rx, 0.0, 0.0, f, pq)
        _set_q_local(rig, f"lowerleg02.{side}", _Q_ID, f, pq)
        _set_q(rig, f"foot.{side}", ft_rx, 0.0, 0.0, f, pq)


def _solve_arm_ik_world(
    rig: Any, side: str, target_world: tuple[float, float, float], pole_world: tuple[float, float, float],
    f: int, pq: dict[str, Quaternion], clav_deg: tuple[float, float, float] = (2.0, 0.0, 0.0),
    aim_tip: bool = False, wrist_roll_deg: float = 0.0,
) -> float:
    """Closed-loop analytical 2-bone IK + clavicle coupling & wrist orientation placing hands accurately on pillows/duvet."""
    s = "L" if str(side).upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, wr, tip_bn = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}", f"finger2-3.{s}"
    _set_q(rig, f"clavicle.{s}", *clav_deg, f, pq)
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    tgt, pole = Vector(target_world), Vector(pole_world)
    sh_w = rig.matrix_world @ rig.pose.bones[up].head
    d_sh = (tgt - sh_w).normalized() if (tgt - sh_w).length > 1e-5 else Vector((0.0, -1.0, 0.0))
    wrist_tgt, pb_w = tgt - d_sh * (0.145 if aim_tip else 0.0), rig.pose.bones[wr]
    for _ in range(4 if aim_tip else 1):
        rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, wrist_tgt, pole, twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
        pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", _Q_ID.copy()
        bpy.context.view_layer.update()
        if aim_tip and tip_bn in rig.pose.bones:
            if abs(wrist_roll_deg) > 1e-3:
                pb_w.rotation_quaternion = Euler((0.0, math.radians(wrist_roll_deg), 0.0), "XYZ").to_quaternion().normalized()
                bpy.context.view_layer.update()
            w_w, t_w = rig.matrix_world @ pb_w.head, rig.matrix_world @ rig.pose.bones[tip_bn].tail
            r_d = (t_w - w_w).normalized().rotation_difference((tgt - w_w).normalized()).to_matrix()
            m_cur = rig.matrix_world.to_3x3() @ pb_w.matrix.to_3x3()
            pb_w.rotation_quaternion = (pb_w.rotation_quaternion @ (m_cur.inverted() @ r_d @ m_cur).to_quaternion()).normalized()
            bpy.context.view_layer.update()
            wrist_tgt = wrist_tgt + (tgt - (rig.matrix_world @ rig.pose.bones[tip_bn].tail)) * 0.85
        elif abs(wrist_roll_deg) > 1e-3:
            if (pb_lt := rig.pose.bones.get(lo_tw)) is not None:
                pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, math.radians(wrist_roll_deg * 0.55), 0.0), "XYZ").to_quaternion()).normalized()
            pb_w.rotation_quaternion = Euler((0.0, math.radians(wrist_roll_deg * 0.45), 0.0), "XYZ").to_quaternion().normalized()
            bpy.context.view_layer.update()
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None:
            _set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)
    end_w = rig.matrix_world @ (rig.pose.bones[tip_bn].tail if (aim_tip and tip_bn in rig.pose.bones) else pb_w.head)
    return float((end_w - tgt).length)


def _apply_finger_preset(rig: Any, side: str, mode: str, f: int) -> None:
    s = "L" if str(side).upper().startswith("L") else "R"
    if mode in ("relaxed", "present", "point", "shock"):
        mc.apply_hand_gesture(rig, s.lower(), mode, frame=int(f))
        return
    curls = {"grab": (56.0, 60.0, 64.0, 68.0, 38.0), "duvet_tuck": (36.0, 42.0, 46.0, 50.0, 24.0)}.get(mode, (24.0, 30.0, 36.0, 42.0, 16.0))
    for d_slot, fi in enumerate((2, 3, 4, 5)):
        for seg, mult in ((1, 0.78), (2, 1.06), (3, 0.72)):
            if (pb := rig.pose.bones.get(f"finger{fi}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(curls[d_slot] * mult), 0.0, 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=int(f))
    for seg, mult in ((1, 0.45), (2, 0.90), (3, 0.85)):
        if (pb := rig.pose.bones.get(f"finger1-{seg}.{s}")) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(curls[4] * mult), 0.0, 0.0), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=int(f))


def _key_beat(
    rig: Any, body: Any, f: int, pq: dict[str, Quaternion], facs: dict[str, float] | None = None, *,
    spine: tuple[float, float, float] = (0.0, 0.0, 0.0), breath: float = 0.0,
    neck: tuple[float, float, float] = (0.0, 0.0, 0.0), head: tuple[float, float, float] = (0.0, 0.0, 0.0),
    jaw: float = 0.0, eye_p: float = 0.0, eye_yaw: float = 0.0, eye_conv: float = 0.8,
    lid: tuple[float, float] = (-3.5, 0.0), arm_l: tuple[Any, ...], arm_r: tuple[Any, ...],
    hand_l: str = "relaxed", hand_r: str = "relaxed", leg_tense: float = 0.0,
) -> None:
    """Keyframe bed-propped hero: spine wave, neck/head, clamped jaw (<=14 deg), gaze, lids, IK arms, fingers & FACS."""
    _pose_bed_legs(rig, f, pq, tense=leg_tense)
    sx, sy, sz = spine
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.30, 0.0, sz * 0.25), ("spine04", sx * 0.28 + breath * 0.25, 0.0, sz * 0.25),
        ("spine03", sx * 0.24 + breath * 0.85, sy * 0.5, sz * 0.30), ("spine02", sx * 0.18 + breath * 0.45, sy * 0.5, sz * 0.20),
        ("spine01", 0.0, 0.0, 0.0), ("neck01", *neck), ("head", *head),
        ("jaw", max(0.0, min(14.0, float(jaw))), 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, float(eye_p))), 0.0, max(-18.0, min(18.0, float(eye_yaw) - float(eye_conv)))),
        ("eye.R", max(-14.0, min(14.0, float(eye_p))), 0.0, max(-18.0, min(18.0, float(eye_yaw) + float(eye_conv)))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0),
        ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ):
        _set_q(rig, bn, rx, ry, rz, f, pq)
    _apply_finger_preset(rig, "L", hand_l, f)
    _apply_finger_preset(rig, "R", hand_r, f)
    bpy.context.view_layer.update()
    for side, spec in (("L", arm_l), ("R", arm_r)):
        tgt, pole, clav, aim_tip, roll = spec
        _solve_arm_ik_world(rig, side, tgt, pole, f, pq, clav_deg=clav, aim_tip=aim_tip, wrist_roll_deg=roll)
    src = facs or {}
    hero_facs.keyframe_facs_values(body, {k: float(src.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _arm_pair(x: float, y: float, z: float, px: float = 0.44, py: float = 1.15, pz: float = 0.88,
              clav: tuple[float, float, float] = (3.0, 4.0, 4.0), aim: bool = False, roll: float = 0.0) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    cx, cy, cz = clav
    return (((x, y, z), (px, py, pz), (cx, -cy, -cz), aim, -roll), ((-x, y, z), (-px, py, pz), (cx, cy, cz), aim, roll))


def _build_timeline_beats(total_f: int, y_p1: float, z_line: float) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    """Full 9-beat bedroom comedy acting timeline (f=1..1350, QA-frame blink-safe, CheeksSquint=0 on smiles/down-gaze)."""
    # Key symmetrical arm IK anchors (L=+X, R=-X; hero faces -Y)
    a_sleep = _arm_pair(0.22, 0.90, 0.72, 0.42, 1.24, 0.78, (1.0, 1.5, 2.0), False, 14.0)
    a_reach = _arm_pair(0.28, 0.94, 1.04, 0.46, 1.16, 0.90, (5.5, 5.5, 6.0), False, 10.0)
    a_p1 = _arm_pair(0.24, y_p1 + 0.02, z_line - 0.04, 0.46, 1.06, 0.96, (7.0, 7.5, 8.0), True, 20.0)
    a_p1_ov = _arm_pair(0.23, y_p1, z_line - 0.02, 0.47, 1.04, 0.98, (7.5, 8.0, 8.5), True, 22.0)
    a_recoil = _arm_pair(0.32, y_p1 + 0.14, z_line - 0.08, 0.50, 1.18, 0.94, (9.0, 8.5, 6.0), False, 8.0)
    a_ready = _arm_pair(0.24, 0.96, 0.96, 0.44, 1.18, 0.88, (3.0, 3.0, 4.0), False, 12.0)
    a_grab_s = _arm_pair(0.35, 0.96, 1.06, 0.50, 1.18, 0.92, (6.0, 6.5, 7.0), True, 14.0)
    a_slam_f = _arm_pair(0.25, 0.84, 1.20, 0.46, 1.08, 0.96, (7.5, 7.0, 9.0), True, 18.0)
    a_comp = _arm_pair(0.26, 0.93, 1.20, 0.46, 1.12, 0.96, (6.5, 6.5, 8.0), True, 16.0)
    a_p8 = _arm_pair(0.28, 1.02, 1.19, 0.48, 1.18, 0.94, (7.5, 7.0, 6.0), False, 18.0)
    a_p8_bk = _arm_pair(0.29, 1.06, 1.18, 0.48, 1.20, 0.94, (8.0, 7.5, 5.5), False, 18.0)
    a_duv0 = _arm_pair(0.21, 0.88, 0.78, 0.42, 1.22, 0.82, (2.0, 2.0, 3.0), False, 18.0)
    a_duv1 = _arm_pair(0.18, 1.02, 0.98, 0.44, 1.20, 0.90, (4.5, 4.5, 5.0), False, 24.0)
    a_duv2 = _arm_pair(0.15, 1.11, 1.12, 0.43, 1.20, 0.96, (5.5, 5.0, 5.0), False, 28.0)
    a_chin = _arm_pair(0.14, 1.13, 1.14, 0.42, 1.22, 0.95, (4.5, 4.0, 4.0), False, 26.0)

    # Calibrated FACS presets (FACS_CheekSquint=0 on smiles & downward gaze; BrowFurrow for determined furrow!)
    f_sleep = {"FACS_Blink_Both": 1.0, "FACS_Smile_Big": 0.08, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_panic = {"FACS_EyeWide_L": 0.85, "FACS_EyeWide_R": 0.85, "FACS_BrowUp_Inner": 0.75, "FACS_BrowUp_Outer": 0.72, "FACS_JawOpen_Gasp": 0.62, "FACS_NostrilFlare": 0.60, "FACS_NeckTension": 0.68}
    f_shock = {"FACS_EyeWide_L": 1.12, "FACS_EyeWide_R": 1.12, "FACS_BrowUp_Inner": 1.05, "FACS_BrowUp_Outer": 0.92, "FACS_JawOpen_Gasp": 0.96, "FACS_NostrilFlare": 0.86, "FACS_NeckTension": 0.98}
    f_stack = {"FACS_BrowFurrow": 0.48, "FACS_LipPress": 0.52, "FACS_NostrilFlare": 0.36, "FACS_NeckTension": 0.50, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16}
    f_brace = {"FACS_EyeWide_L": 0.35, "FACS_EyeWide_R": 0.35, "FACS_BrowFurrow": 0.62, "FACS_LipPress": 0.54, "FACS_CheekSquint_L": 0.14, "FACS_CheekSquint_R": 0.14, "FACS_NeckTension": 0.72, "FACS_NostrilFlare": 0.48}
    f_fln = {"FACS_Blink_Both": 0.72, "FACS_BrowFurrow": 0.78, "FACS_LipPress": 0.50, "FACS_NeckTension": 0.85}
    f_stare = {"FACS_EyeWide_L": 0.68, "FACS_EyeWide_R": 0.68, "FACS_BrowUp_Inner": 0.74, "FACS_BrowUp_Outer": 0.56, "FACS_JawOpen_Gasp": 0.36, "FACS_NostrilFlare": 0.46, "FACS_NeckTension": 0.42, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_clock = {"FACS_BrowUp_Inner": 0.30, "FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20, "FACS_LipPress": 0.32, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_dead = {"FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_BrowUp_Inner": 0.26, "FACS_LipPress": 0.22, "FACS_LipCornerDown": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_cozy = {"FACS_Blink_Both": 1.0, "FACS_Smile_Big": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    p_slp = dict(spine=(-8.0, 0.0, 0.0), neck=(-1.5, 1.0, 0.0), head=(3.8, 3.0, -3.5), jaw=0.5, eye_p=2.0, lid=(26.5, 0.0), arm_l=a_sleep[0], arm_r=a_sleep[1], hand_l="relaxed", hand_r="relaxed")
    p_pan = dict(spine=(0.5, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.0, 0.0, 0.0), jaw=8.0, eye_p=-1.5, eye_conv=1.2, lid=(-8.5, 2.2), arm_l=a_p1[0], arm_r=a_p1[1], hand_l="grab", hand_r="grab", leg_tense=0.6)
    p_brc = dict(spine=(-3.5, 0.0, 0.0), neck=(2.5, 0.0, 0.0), head=(4.5, 1.2, -1.5), jaw=0.8, eye_p=1.5, eye_conv=1.6, lid=(3.8, 1.2), arm_l=a_p8[0], arm_r=a_p8[1], hand_l="grab", hand_r="grab", leg_tense=0.8)
    p_str = dict(spine=(-2.0, 0.0, 0.0), neck=(0.5, 0.0, 0.0), head=(1.5, 0.0, 0.0), jaw=4.2, eye_p=4.0, eye_conv=3.0, lid=(-7.5, 1.0), arm_l=a_p8_bk[0], arm_r=a_p8_bk[1], hand_l="grab", hand_r="grab", leg_tense=0.4)
    p_clk = dict(spine=(-3.0, 0.0, -5.0), neck=(2.0, 0.0, -10.0), head=(7.5, -2.0, -18.0), jaw=0.0, eye_yaw=-14.0, eye_p=8.0, eye_conv=1.0, lid=(-2.5, 0.0), arm_l=a_duv0[0], arm_r=a_duv0[1], hand_l="grab", hand_r="grab")

    return [
        # Beat 1 (f1..72): Peaceful half-asleep leaning against headboard, slow rhythmic breathing
        (1, f_sleep, {**p_slp, "breath": -0.5}), (24, f_sleep, {**p_slp, "breath": 0.75}),
        (48, f_sleep, {**p_slp, "breath": -0.55}), (70, f_sleep, {**p_slp, "breath": 0.35}), (72, f_sleep, {**p_slp, "breath": 0.4}),
        # Beat 2 (f73..165): Shot 1 startle! Eyes snap WIDE OPEN, torso jolts upright, arms grab Single Pillow #1
        (76, f_panic, {**p_pan, "spine": (-3.0, 0.0, 0.0), "head": (-2.5, 0.0, 0.0), "jaw": 6.5, "arm_l": a_reach[0], "arm_r": a_reach[1], "hand_l": "shock", "hand_r": "shock"}),
        (82, f_panic, {**p_pan, "spine": (2.4, 0.0, 0.0), "head": (-1.5, 0.0, 0.0), "arm_l": a_p1_ov[0], "arm_r": a_p1_ov[1]}),
        (92, f_panic, {**p_pan, "breath": 0.4}), (120, f_panic, {**p_pan, "spine": (0.8, 0.5, 0.0), "breath": -0.5}),
        (148, {**f_panic, "FACS_EyeWide_L": 0.96, "FACS_EyeWide_R": 0.96, "FACS_JawOpen_Gasp": 0.78}, {**p_pan, "spine": (-1.0, 0.0, 0.0), "jaw": 9.5, "breath": -0.8}),
        (165, f_shock, {**p_pan, "spine": (-1.2, 0.0, 0.0), "jaw": 10.2}),
        # Beat 3 (f166..255): Head Pass-Through — anticipation dip (f198) -> -6 deg backward head snap (f200..228)
        (196, f_shock, {**p_pan, "spine": (-1.0, 0.0, 0.0), "head": (0.5, 0.0, 0.0), "jaw": 11.2, "lid": (-10.0, 3.2)}),
        (199, f_shock, {**p_pan, "spine": (-0.4, 0.0, 0.0), "head": (1.2, 0.0, 0.0), "jaw": 11.6, "lid": (-10.2, 3.5)}),
        (206, f_shock, {**p_pan, "spine": (-3.6, 0.0, 0.0), "neck": (-1.5, 0.0, 0.0), "head": (-4.5, 1.0, -1.5), "jaw": 12.6, "lid": (-10.8, 4.0), "arm_l": a_recoil[0], "arm_r": a_recoil[1], "hand_l": "shock", "hand_r": "shock", "leg_tense": 1.0}),
        (214, f_shock, {**p_pan, "spine": (-5.5, 0.0, 0.0), "neck": (-2.2, 0.0, 0.0), "head": (-6.5, 1.4, -2.0), "jaw": 13.0, "lid": (-11.0, 4.2), "arm_l": a_recoil[0], "arm_r": a_recoil[1], "hand_l": "shock", "hand_r": "shock", "leg_tense": 1.0}),
        (228, f_shock, {**p_pan, "spine": (-4.2, 0.0, 0.0), "neck": (-1.6, 0.0, 0.0), "head": (-5.8, 1.0, -1.2), "jaw": 12.2, "lid": (-10.5, 3.6), "arm_l": a_recoil[0], "arm_r": a_recoil[1], "hand_l": "shock", "hand_r": "shock"}),
        (255, f_shock, {**p_pan, "spine": (-4.0, 0.0, 0.0), "neck": (-1.5, 0.0, 0.0), "head": (-5.2, 0.8, -1.0), "jaw": 11.5, "lid": (-10.0, 3.2), "arm_l": a_recoil[0], "arm_r": a_recoil[1], "hand_l": "shock", "hand_r": "shock"}),
        # Beat 4 (f256..345): Smooth reverse-time rewind back to alert upright pose
        (274, f_shock, {**p_pan, "spine": (-5.2, 0.0, 0.0), "neck": (-2.0, 0.0, 0.0), "head": (-6.2, 1.2, -1.8), "jaw": 12.6, "arm_l": a_recoil[0], "arm_r": a_recoil[1], "hand_l": "shock", "hand_r": "shock"}),
        (296, f_panic, {**p_pan, "spine": (-1.0, 0.0, 0.0), "head": (0.0, 0.0, 0.0), "jaw": 8.2}),
        (325, {"FACS_EyeWide_L": 0.42, "FACS_EyeWide_R": 0.42, "FACS_BrowUp_Inner": 0.35}, {**p_pan, "spine": (-1.2, 0.0, 0.0), "jaw": 2.4, "lid": (-4.5, 0.0), "arm_l": a_ready[0], "arm_r": a_ready[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_tense": 0.2}),
        (338, {"FACS_Blink_Both": 1.0}, {**p_pan, "spine": (-1.5, 0.0, 0.0), "jaw": 0.8, "lid": (26.0, 0.0), "arm_l": a_ready[0], "arm_r": a_ready[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_tense": 0.1}),
        (345, f_stack, {**p_pan, "spine": (-1.0, 0.0, 0.0), "jaw": 0.0, "eye_p": 0.0, "lid": (-3.0, 0.0), "arm_l": a_ready[0], "arm_r": a_ready[1], "hand_l": "grab", "hand_r": "grab", "leg_tense": 0.2}),
        # Beat 5 (f346..495): Active 8-pillow fortress stack slam & two-hand compression w/ determined BrowFurrow
        (358, f_stack, dict(spine=(4.0, -2.0, 3.5), neck=(0.5, 0.0, 0.0), head=(1.0, 0.0, -2.0), jaw=0.0, eye_p=2.0, lid=(-2.0, 0.5), arm_l=a_grab_s[0], arm_r=a_grab_s[1], hand_l="grab", hand_r="grab", leg_tense=0.4)),
        (376, f_stack, dict(spine=(5.2, 1.5, -2.0), neck=(0.0, 0.0, 0.0), head=(0.5, 0.0, 1.5), jaw=0.0, eye_p=1.0, lid=(-2.5, 0.5), arm_l=a_slam_f[0], arm_r=a_slam_f[1], hand_l="present", hand_r="present", leg_tense=0.5)),
        (398, f_stack, dict(spine=(3.2, 2.0, -3.5), neck=(0.5, 0.0, 0.0), head=(1.2, 0.0, 2.0), jaw=0.0, eye_p=2.0, lid=(-2.0, 0.5), arm_l=a_grab_s[0], arm_r=a_grab_s[1], hand_l="grab", hand_r="grab", leg_tense=0.4)),
        (418, f_stack, dict(spine=(5.0, -1.5, 2.0), neck=(0.0, 0.0, 0.0), head=(0.5, 0.0, -1.5), jaw=0.0, eye_p=1.0, lid=(-2.5, 0.5), arm_l=a_slam_f[0], arm_r=a_slam_f[1], hand_l="present", hand_r="present", leg_tense=0.5)),
        (442, f_stack, dict(spine=(3.6, -1.5, 2.5), neck=(0.5, 0.0, 0.0), head=(1.0, 0.0, -1.0), jaw=0.0, eye_p=1.5, lid=(-2.0, 0.5), arm_l=a_grab_s[0], arm_r=a_grab_s[1], hand_l="grab", hand_r="grab", leg_tense=0.4)),
        (466, f_stack, dict(spine=(4.5, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.5, 0.0, 0.0), jaw=0.0, eye_p=0.5, lid=(-2.0, 0.5), arm_l=a_comp[0], arm_r=a_comp[1], hand_l="present", hand_r="present", leg_tense=0.6)),
        (482, {**f_stack, "FACS_BrowFurrow": 0.58}, dict(spine=(2.2, 0.0, 0.0), neck=(0.5, 0.0, 0.0), head=(1.5, 0.0, 0.0), jaw=0.0, eye_p=0.5, lid=(-1.0, 0.8), arm_l=a_comp[0], arm_r=a_comp[1], hand_l="present", hand_r="present", leg_tense=0.7)),
        (495, f_brace, {**p_brc, "breath": -0.4}),
        # Beat 6 (f496..860): Shot 2 fires & tense duck/brace gripping Pillow #8 edges (Y=1.02, X=+-0.28)
        (506, f_fln, {**p_brc, "spine": (-5.5, 0.0, 0.0), "head": (2.5, 2.0, -2.5), "lid": (17.5, 3.0), "breath": -0.9}),
        (528, f_brace, {**p_brc, "breath": -0.5}), (620, f_brace, {**p_brc, "breath": 0.35}),
        (740, f_brace, {**p_brc, "spine": (-4.0, 0.0, 0.0), "breath": -0.55}), (835, f_brace, {**p_brc, "spine": (-4.4, 0.0, 0.0), "breath": -0.7}),
        (860, {**f_brace, "FACS_EyeWide_L": 0.48, "FACS_EyeWide_R": 0.48}, {**p_brc, "spine": (-4.8, 0.0, 0.0), "lid": (-1.0, 1.0)}),
        # Beat 7 (f861..1141): Pillow #8 Bulge Stop -> wide-eyed cross-eyed stare (eye_p=+4.0, conv=3.0) 1 inch from nose!
        (872, f_stare, {**p_str, "spine": (-5.4, 0.0, 0.0), "head": (-1.5, 0.0, 0.0), "jaw": 5.2, "eye_p": 3.5, "eye_conv": 2.6, "lid": (-8.2, 1.2)}),
        (884, f_stare, {**p_str, "spine": (-2.2, 0.0, 0.0), "head": (1.5, 0.0, 0.0), "breath": -0.4}),
        (950, f_stare, {**p_str, "spine": (-1.2, 0.0, 0.0), "head": (2.0, 0.4, 0.0), "breath": 0.25}),
        (1008, f_stare, {**p_str, "spine": (-1.5, 0.0, 0.0), "head": (1.8, 0.2, 0.0), "breath": -0.25}),
        (1062, {**f_stare, "FACS_Blink_Both": 1.0}, {**p_str, "lid": (25.5, 0.0), "jaw": 3.0}),  # QA-safe blink (between 1045 & 1080)
        (1068, f_stare, {**p_str, "jaw": 2.6, "breath": -0.5}),
        (1115, {**f_stare, "FACS_EyeWide_L": 0.46, "FACS_EyeWide_R": 0.46, "FACS_JawOpen_Gasp": 0.14}, {**p_str, "spine": (-2.4, 0.0, 0.0), "jaw": 1.4, "lid": (-5.0, 0.0), "arm_l": a_duv0[0], "arm_r": a_duv0[1], "hand_l": "relaxed", "hand_r": "relaxed", "leg_tense": 0.1}),
        (1138, f_clock, {**p_str, "spine": (-2.6, 0.0, 0.0), "head": (1.0, 0.0, 0.0), "jaw": 0.4, "eye_p": 2.0, "eye_conv": 1.2, "lid": (-3.0, 0.0), "arm_l": a_duv0[0], "arm_r": a_duv0[1], "hand_l": "grab", "hand_r": "grab", "leg_tense": 0.0}),
        # Beat 8 (f1142..1225): Check Nightstand Clock at (-0.92, 1.40, 0.58) — EYES LEAD 5f AHEAD -> head turns -28 deg (-X right)!
        (1142, f_clock, {**p_clk, "spine": (-2.6, 0.0, 0.0), "neck": (0.5, 0.0, 0.0), "head": (1.5, 0.0, 0.0), "eye_yaw": -15.0, "eye_p": 5.5}),
        (1147, f_clock, {**p_clk, "spine": (-2.8, 0.0, -2.0), "neck": (1.0, 0.0, -4.0), "head": (3.5, -0.8, -8.0), "eye_yaw": -15.5, "eye_p": 7.0}),
        (1162, f_clock, {**p_clk, "breath": 0.2}), (1195, f_clock, {**p_clk, "head": (8.0, -2.2, -18.5), "breath": -0.3}),
        (1220, f_clock, {**p_clk, "eye_yaw": 10.0, "eye_p": 0.0}),  # Eyes dart back to camera 5f before head turns!
        # Beat 9 (f1226..1350): Turn back to camera -> deadpan shrug-blink -> lift duvet to chin (1230..1285) -> peaceful sleep (1280..1350)!
        (1230, f_dead, dict(spine=(-3.0, 0.0, -1.5), neck=(0.5, 0.0, -3.0), head=(1.5, 0.4, -5.0), jaw=0.0, eye_yaw=4.0, eye_p=-0.5, eye_conv=1.2, lid=(-3.5, 0.0), arm_l=a_duv0[0], arm_r=a_duv0[1], hand_l="grab", hand_r="grab")),
        (1245, f_dead, dict(spine=(-3.2, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.5, 1.8, 0.0), jaw=0.0, eye_yaw=0.0, eye_p=-1.0, eye_conv=1.2, lid=(-3.8, 0.0), arm_l=a_duv1[0], arm_r=a_duv1[1], hand_l="grab", hand_r="grab")),
        (1259, {**f_dead, "FACS_Blink_Both": 1.0}, dict(spine=(-3.8, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(1.2, 2.2, -0.5), jaw=0.0, eye_yaw=0.0, eye_p=-0.5, lid=(26.5, 0.0), arm_l=a_duv1[0], arm_r=a_duv1[1], hand_l="grab", hand_r="grab")),  # QA-safe deadpan blink
        (1265, f_dead, dict(spine=(-4.8, 0.0, 0.0), neck=(-0.4, 0.4, 0.0), head=(1.8, 2.4, -1.2), jaw=0.2, eye_yaw=0.0, eye_p=0.5, eye_conv=1.2, lid=(-1.5, 0.0), arm_l=a_duv2[0], arm_r=a_duv2[1], hand_l="duvet_tuck", hand_r="duvet_tuck")),
        (1275, {"FACS_Blink_Both": 0.18, "FACS_Smile_Big": 0.10, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}, dict(spine=(-6.0, 0.0, 0.0), neck=(-0.8, 0.8, 0.0), head=(2.5, 2.8, -2.0), jaw=0.3, eye_p=1.5, lid=(4.0, 0.0), arm_l=a_duv2[0], arm_r=a_duv2[1], hand_l="duvet_tuck", hand_r="duvet_tuck")),
        (1285, {"FACS_Blink_Both": 0.55, "FACS_Smile_Big": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}, dict(spine=(-7.2, 0.0, 0.0), neck=(-1.2, 1.0, 0.0), head=(3.2, 3.2, -2.8), jaw=0.4, eye_p=2.0, lid=(14.5, 0.0), arm_l=a_chin[0], arm_r=a_chin[1], hand_l="relaxed", hand_r="relaxed")),
        (1300, f_cozy, dict(spine=(-8.2, 0.0, 0.0), breath=0.45, neck=(-1.5, 1.2, 0.0), head=(3.8, 3.6, -3.5), jaw=0.4, eye_p=2.0, lid=(26.5, 0.0), arm_l=a_chin[0], arm_r=a_chin[1], hand_l="relaxed", hand_r="relaxed")),
        (1325, f_cozy, dict(spine=(-8.4, 0.0, 0.0), breath=-0.55, neck=(-1.6, 1.3, 0.0), head=(4.0, 3.8, -3.8), jaw=0.4, eye_p=2.0, lid=(26.5, 0.0), arm_l=a_chin[0], arm_r=a_chin[1], hand_l="relaxed", hand_r="relaxed")),
        (total_f, f_cozy, dict(spine=(-8.5, 0.0, 0.0), breath=-0.25, neck=(-1.6, 1.3, 0.0), head=(4.0, 3.8, -3.8), jaw=0.4, eye_p=2.0, lid=(26.5, 0.0), arm_l=a_chin[0], arm_r=a_chin[1], hand_l="relaxed", hand_r="relaxed")),
    ]


def build_hero_character(scene: Any, col: Any, C: Any, eye_ll_col: Any = None) -> dict[str, Any]:
    """Load pre-baked Goyal Hero Master in bed, link eye catchlight collection, patch V21 shaders & bake 9-beat acting."""
    _configure_cycles_curves(scene)
    total_f = int(getattr(C, "TOTAL_FRAMES", 1350))
    y_p1 = float(getattr(C, "Y_SINGLE_PILLOW", 0.78))
    z_line = float(getattr(C, "Z_LINE", 1.28))
    rig_pos = getattr(C, "CHAR_POS", None)
    if rig_pos is None or float(rig_pos[2]) >= 0.0:
        rig_pos = _DEFAULT_RIG_POS
    yaw_rad = float(getattr(C, "CHAR_YAW_RAD", 0.0))

    hero = hero_master.load_goyal_hero_master(col, pos=rig_pos, yaw_rad=yaw_rad, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES):
        hero_facs.build_goyal_facs_shapekeys(body, rig)
    rig_ik.force_rigify_fk_arms(rig)

    # Hide ankle boots in bed (barefoot under quilted duvet prevents boot-toe pokes!)
    if (boots := hero.get("boots")) is not None:
        boots.hide_render = boots.hide_viewport = True

    # Link eye mesh(es) & tear meniscus into off-axis 10:30 pinpoint catchlight collection
    ll_col = bpy.data.collections.get(eye_ll_col) if isinstance(eye_ll_col, str) else eye_ll_col
    eye_ll_linked: list[str] = []
    if ll_col is not None:
        for ob in [eyes] + list(hero.get("tear_meniscus") or ()):
            if ob is not None:
                if ll_col not in ob.users_collection:
                    ll_col.objects.link(ob)
                eye_ll_linked.append(ob.name)

    shader_info = hero_shaders.apply_all_p12_hero_shaders(hero)
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"):
            ob.cycles.use_motion_blur = False

    # Bake full 1..1350 comedy acting keyframes (BEZIER AUTO_CLAMPED)
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data:
        body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (hero.get("objects") or ()) if o is not None and o != rig]
    for o, _ in saved_vis:
        o.hide_viewport = True
    bpy.context.view_layer.update()
    pq: dict[str, Quaternion] = {}
    beats = _build_timeline_beats(total_f, y_p1, z_line)
    for fr, facs, kw in beats:
        _key_beat(rig, body, fr, pq, facs, **kw)
    rig.location = Vector(rig_pos)
    rig.keyframe_insert("location", frame=1)
    rig.keyframe_insert("location", frame=total_f)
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
        scene.frame_set(92)
    bpy.context.view_layer.update()
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((0.0, 1.26, 1.30))
    if scene is not None:
        scene.frame_set(1)
    parts = {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")}
    return {
        "rig": rig, "body": body, "eyes": eyes, "parts": parts, "eye_mid": eye_mid,
        "eye_ll_linked": eye_ll_linked, "shader_info": shader_info,
        "pose_info": {"keyframes": len(beats), "rig_pos": tuple(rig_pos)}, "is_goyal_master": True,
    }
