"""v21_hero_poses.py — S3-11 V21 Seated Bathroom Comedy Acting, Closed-Loop Arm IK & FACS Choreography (<= 330 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import goyal_hero_rig_facs as hero_facs, mpfb_characters as mc, studio_animation as SA, studio_rig_ik as rig_ik, v21_tp_contract as C  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_TUBE_CENTER, _TUBE_TAP_SURF, _TUBE_TAP_ROCK, _TUBE_HOVER_SURF = (
    Vector((0.140, 0.525, -0.4315)), Vector((0.140, 0.5115, -0.4130)),
    Vector((0.140, 0.5145, -0.4125)), Vector((0.140, 0.488, -0.378)),
)
_STACK_FRAMES = (472, 476, 480, 485, 488, 491, 494, 502, 506, 510, 515, 520, 522, 525, 528, 530, 534, 539, 544, 547, 550, 554, 558, 563, 570, 574, 582)


def set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    """Keyframe quaternion with hemisphere continuity to prevent 360-degree flips."""
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn] = qn.copy(); pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qn; pb.keyframe_insert("rotation_quaternion", frame=int(f))


def set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    """Roll-proof character-space bone rotation via rest-matrix conjugation."""
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    set_q_local(rig, bn, (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion(), f, pq)


def pose_seated_legs(rig: Any, f: int, pq: dict[str, Quaternion], brace: float = 0.0, spread: float = 0.0) -> None:
    """Keep both legs naturally seated on Toilet_Seat_Ring (Z=-0.820) & boots flat on BATH_FLOOR_Z (-1.250)."""
    th_rx, sh_rx, sp = -87.0 + float(brace), 89.0 - float(brace), 7.0 + float(spread)
    ft_rx = -(th_rx + sh_rx)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        set_q(rig, f"upperleg01.{side}", th_rx, 0.0, sgn * sp, f, pq); set_q_local(rig, f"upperleg02.{side}", _Q_ID, f, pq)
        set_q(rig, f"lowerleg01.{side}", sh_rx, 0.0, 0.0, f, pq); set_q_local(rig, f"lowerleg02.{side}", _Q_ID, f, pq); set_q(rig, f"foot.{side}", ft_rx, 0.0, 0.0, f, pq)


def solve_arm_ik_world(
    rig: Any, side: str, target_world: tuple[float, float, float], pole_world: tuple[float, float, float],
    f: int, pq: dict[str, Quaternion], clav_deg: tuple[float, float, float] = (2.0, 0.0, 0.0), aim_tip: bool = True, wrist_roll_deg: float = 0.0,
) -> float:
    """Closed-loop analytical 2-bone IK + wrist aim/roll placing fingertip/wrist accurately at target_world."""
    s = "L" if str(side).upper().startswith("L") else "R"
    up, up_tw, lo, lo_tw, wr, tip_bn = f"upperarm01.{s}", f"upperarm02.{s}", f"lowerarm01.{s}", f"lowerarm02.{s}", f"wrist.{s}", f"finger2-3.{s}"
    set_q(rig, f"clavicle.{s}", *clav_deg, f, pq)
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    tgt, pole = Vector(target_world), Vector(pole_world)
    sh_w = rig.matrix_world @ rig.pose.bones[up].head
    d_sh = (tgt - sh_w).normalized() if (tgt - sh_w).length > 1e-5 else Vector((-1.0, 0.0, 0.0))
    wrist_tgt, pb_w = tgt - d_sh * (0.165 if aim_tip else 0.0), rig.pose.bones[wr]
    for _ in range(6 if aim_tip else 1):
        rig_ik.solve_two_bone_ik_world(rig, up, lo, wr, wrist_tgt, pole, twist_names=(up_tw, lo_tw), prev_quats=None, frame=None)
        pb_w.rotation_mode, pb_w.rotation_quaternion = "QUATERNION", _Q_ID.copy(); bpy.context.view_layer.update()
        if aim_tip and tip_bn in rig.pose.bones:
            if abs(wrist_roll_deg) > 1e-3:
                pb_w.rotation_quaternion = Euler((0.0, math.radians(wrist_roll_deg), 0.0), "XYZ").to_quaternion().normalized(); bpy.context.view_layer.update()
            w_w, t_w = rig.matrix_world @ pb_w.head, rig.matrix_world @ rig.pose.bones[tip_bn].tail
            r_d = (t_w - w_w).normalized().rotation_difference((tgt - w_w).normalized()).to_matrix()
            m_cur = rig.matrix_world.to_3x3() @ pb_w.matrix.to_3x3()
            pb_w.rotation_quaternion = (pb_w.rotation_quaternion @ (m_cur.inverted() @ r_d @ m_cur).to_quaternion()).normalized(); bpy.context.view_layer.update()
            wrist_tgt = wrist_tgt + (tgt - (rig.matrix_world @ rig.pose.bones[tip_bn].tail)) * 0.90
        elif abs(wrist_roll_deg) > 1e-3:
            if (pb_lt := rig.pose.bones.get(lo_tw)) is not None:
                pb_lt.rotation_quaternion = (pb_lt.rotation_quaternion @ Euler((0.0, math.radians(wrist_roll_deg * 0.55), 0.0), "XYZ").to_quaternion()).normalized()
            pb_w.rotation_quaternion = Euler((0.0, math.radians(wrist_roll_deg * 0.45), 0.0), "XYZ").to_quaternion().normalized(); bpy.context.view_layer.update()
    for bn in (up, up_tw, lo, lo_tw, wr):
        if (pb := rig.pose.bones.get(bn)) is not None: set_q_local(rig, bn, pb.rotation_quaternion.copy(), f, pq)
    end_w = rig.matrix_world @ (rig.pose.bones[tip_bn].tail if (aim_tip and tip_bn in rig.pose.bones) else pb_w.head)
    return float((end_w - tgt).length)


def _apply_finger_preset(rig: Any, side: str, mode: str, f: int) -> None:
    """Apply expressive finger pose ('relaxed', 'present', 'shock', 'phone', 'grab', 'tap', 'knee_rest') on MPFB2 hand."""
    s = "L" if str(side).upper().startswith("L") else "R"
    if mode in ("relaxed", "present", "point", "shock"): mc.apply_hand_gesture(rig, s, mode, frame=int(f)); return
    curls = {"phone": (24.0, 30.0, 38.0, 44.0, 18.0), "grab": (58.0, 62.0, 66.0, 70.0, 40.0), "tap": (10.0, 28.0, 54.0, 60.0, 24.0), "knee_rest": (12.0, 15.0, 18.0, 22.0, 10.0)}.get(mode, (24.0, 30.0, 36.0, 42.0, 16.0))
    for d_slot, fi in enumerate((2, 3, 4, 5)):
        for seg, mult in ((1, 0.78), (2, 1.06), (3, 0.72)):
            if (pb := rig.pose.bones.get(f"finger{fi}-{seg}.{s}")) is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(curls[d_slot] * mult), 0.0, 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))
    for seg, mult in ((1, 0.45), (2, 0.90), (3, 0.85)):
        if (pb := rig.pose.bones.get(f"finger1-{seg}.{s}")) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(curls[4] * mult), 0.0, 0.0), "XYZ"); pb.keyframe_insert("rotation_euler", frame=int(f))


def _key_beat(
    rig: Any, body: Any, f: int, pq: dict[str, Quaternion], facs: dict[str, float] | None = None, *,
    spine: tuple[float, float, float] = (0.0, 0.0, 0.0), breath: float = 0.0, dist_back: bool = False,
    neck: tuple[float, float, float] = (0.0, 0.0, 0.0), head: tuple[float, float, float] = (0.0, 0.0, 0.0),
    jaw: float = 0.0, eye_p: float = 0.0, eye_yaw: float = 0.0, eye_conv: float = 0.7,
    lid_l: tuple[float, float] = (-3.5, 0.0), lid_r: tuple[float, float] = (-3.5, 0.0),
    arm_l: tuple[Any, ...] | None = None, arm_r: tuple[Any, ...] | None = None,
    fk_clav: float = 1.5, fk_lift: float = 0.0, fk_ua: tuple[float, float] = (14.0, 35.0), fk_la: float = 18.0,
    leg_brace: float = 0.0, leg_spread: float = 0.0, hand_l: str | None = None, hand_r: str | None = None,
) -> None:
    """Keyframe complete seated body, waist-hinged spine, neck/head, eyes, jaw (<=14 deg), arms (IK/FK), hands & FACS."""
    pose_seated_legs(rig, f, pq, brace=leg_brace, spread=leg_spread)
    sx, sy, sz = spine
    if sx > 6.0:
        s5x, s4x, s3x, s2x = sx * 0.35, sx * 0.35 + breath * 0.25, sx * 0.20 + breath * 0.85, sx * 0.10 + breath * 0.45
    elif sx < 0.0 and dist_back:
        s5x, s4x, s3x, s2x = 0.0, sx * 0.25 + breath * 0.25, sx * 0.35 + breath * 0.85, sx * 0.40 + breath * 0.45
    else:
        s5x, s4x, s3x, s2x = 0.0, breath * 0.25, breath * 0.85, sx + breath * 0.45
    for bn, rx, ry, rz in (
        ("spine05", s5x, 0.0, sz * 0.25), ("spine04", s4x, 0.0, sz * 0.25),
        ("spine03", s3x, sy * 0.5, sz * 0.30), ("spine02", s2x, sy * 0.5, sz * 0.20),
        ("spine01", 0.0, 0.0, 0.0), ("neck01", *neck), ("head", *head),
        ("jaw", max(0.0, min(14.0, float(jaw))), 0.0, 0.0),
        ("eye.L", eye_p, 0.0, max(-18.0, min(18.0, eye_yaw - eye_conv))), ("eye.R", eye_p, 0.0, max(-18.0, min(18.0, eye_yaw + eye_conv))),
        ("orbicularis03.L", lid_l[0], 0.0, 0.0), ("orbicularis04.L", lid_l[1], 0.0, 0.0),
        ("orbicularis03.R", lid_r[0], 0.0, 0.0), ("orbicularis04.R", lid_r[1], 0.0, 0.0),
    ):
        set_q(rig, bn, rx, ry, rz, f, pq)
    if hand_l is not None: _apply_finger_preset(rig, "L", hand_l, f)
    if hand_r is not None: _apply_finger_preset(rig, "R", hand_r, f)
    bpy.context.view_layer.update()
    for side, sgn, spec in (("L", 1.0, arm_l), ("R", -1.0, arm_r)):
        if spec is not None:
            tgt, pole, clav, aim_tip, roll = spec; solve_arm_ik_world(rig, side, tgt, pole, f, pq, clav_deg=clav, aim_tip=aim_tip, wrist_roll_deg=roll)
        else:
            set_q(rig, f"clavicle.{side}", fk_clav, -sgn * fk_lift, -sgn * 2.0, f, pq)
            set_q(rig, f"upperarm01.{side}", fk_ua[0], sgn * fk_ua[1], 0.0, f, pq); set_q(rig, f"lowerarm01.{side}", fk_la, 0.0, 0.0, f, pq)
            for bn in (f"upperarm02.{side}", f"lowerarm02.{side}", f"wrist.{side}"): set_q_local(rig, bn, _Q_ID, f, pq)
    src = facs or {}
    hero_facs.keyframe_facs_values(body, {k: float(src.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _build_pack_stack_beats() -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    """Generate tray-safe 16-roll stack build beats (f=472..582) w/ zero forward lean while caddy mounted & clear Pack 4 grip."""
    out: list[tuple[int, dict[str, float], dict[str, Any]]] = []
    for idx, fr in enumerate(_STACK_FRAMES):
        lp, rp, active_p = C.active_pack_hand_targets(float(fr))
        f_eff = {"FACS_BrowFurrow": 0.56 + 0.04 * (idx % 3), "FACS_LipPress": 0.72, "FACS_NostrilFlare": 0.44 + 0.05 * (idx % 2),
                 "FACS_CheekSquint_L": 0.24, "FACS_CheekSquint_R": 0.24, "FACS_NeckTension": 0.56 + 0.06 * (idx % 2)}
        if active_p >= 0:
            pf, pl = C.stack_roll_pos(active_p * 4, float(fr)), C.stack_roll_pos(active_p * 4 + 3, float(fr))
            is_push = float(fr) > float(C._PACK_T0S[active_p]) + float(C.PACK_PLACE_F)
            mid_y, zc = 0.5 * (pf[1] + pl[1]), 0.5 * (pf[2] + pl[2])
            if is_push:
                xp = min(0.245, pl[0] + C.ROLL_RAD + 0.008)
                arm_l = ((xp, -0.026, 0.004), (0.36, -0.36, -0.46), (5.5, -5.5, -9.0), True, 0.0)
                arm_r = ((xp, 0.026, 0.004), (0.32, 0.44, -0.34), (5.5, 5.5, 9.0), True, 0.0)
                kw = dict(spine=(-2.8, 0.0, -4.0), dist_back=True, breath=-0.8, neck=(-1.0, 0.0, 0.0), head=(-1.2, 0.0, 8.0), jaw=0.0, eye_p=-3.5, eye_yaw=-1.5,
                          eye_conv=1.2, lid_l=(-3.0, 0.5), lid_r=(-3.0, 0.5), arm_l=arm_l, arm_r=arm_r, hand_l="present", hand_r="present", leg_brace=-1.2)
            elif mid_y < -0.03 or zc < -0.10:
                f_eff["FACS_EyeWide_L"] = f_eff["FACS_EyeWide_R"] = 0.22
                gl = (pf[0] - 0.044, pf[1] - 0.016, pf[2] - 0.008)
                gr = (pl[0] + 0.044, pl[1] + 0.016, pl[2] - 0.008)
                arm_l = (gl, (0.34, -0.46, -0.68), (6.5, -5.0, -12.0), True, -6.0)
                arm_r = (gr, (0.34, 0.46, -0.58), (6.5, 5.0, 12.0), True, 6.0)
                kw = dict(spine=(-3.2, -3.0, -8.0), dist_back=True, breath=-0.6, neck=(-1.2, 0.0, 0.0), head=(0.5, -1.0, 4.0), jaw=0.0, eye_p=11.0, eye_yaw=-8.0,
                          eye_conv=1.0, lid_l=(-2.0, 0.0), lid_r=(-2.0, 0.0), arm_l=arm_l, arm_r=arm_r, hand_l="grab", hand_r="grab", leg_brace=-1.0)
            else:
                sy, sz = max(-10.0, min(0.0, -mid_y * 42.0)), max(-14.0, min(-2.0, -4.0 - mid_y * 38.0))
                lean_c = -4.5
                gl = (pf[0] - 0.018, pf[1] - 0.038, pf[2] + 0.018) if (active_p == 3 and zc > -0.06) else (pf[0] - 0.043, pf[1] - 0.008, pf[2] - 0.002)
                gr = (pl[0] + 0.043, pl[1] + 0.008, pl[2] - 0.002)
                arm_l, arm_r = (gl, (0.34, -0.36, -0.46), (6.5, -6.0, -12.0), True, -6.0), (gr, (0.34, 0.44, -0.36), (5.5, 5.5, 10.0), True, 6.0)
                kw = dict(spine=(lean_c, sy, sz), dist_back=True, breath=-1.1, neck=(-1.8, 0.0, 0.0), head=(-1.6, 0.0, 8.0), jaw=0.0,
                          eye_p=max(-5.5, min(6.0, -3.0 - zc * 14.0)), eye_yaw=max(-12.0, min(8.0, -mid_y * 32.0)),
                          eye_conv=1.2, lid_l=(-3.5, 0.5), lid_r=(-3.5, 0.5), arm_l=arm_l, arm_r=arm_r, hand_l="grab", hand_r="grab", leg_brace=-1.0)
        elif fr < 558:
            arm_l, arm_r = ((-0.28, 0.22, -0.58), (0.30, -0.34, -0.64), (11.0, -5.0, -20.0), True, 0.0), ((-0.06, 0.26, -0.58), (0.38, 0.44, -0.58), (6.5, -5.5, 12.0), True, 0.0)
            kw = dict(spine=(-3.2, -3.0, -8.0), dist_back=True, breath=-0.5, neck=(-1.2, 0.0, 0.0), head=(0.5, -1.0, 4.0), jaw=0.0, eye_p=11.0, eye_yaw=-8.0, arm_l=arm_l, arm_r=arm_r, hand_l="grab", hand_r="grab", leg_brace=-0.8)
        else:
            arm_l, arm_r = ((0.20, -0.14, -0.18), (0.42, -0.36, -0.46), (3.0, -2.5, -4.0), False, 0.0), ((0.20, 0.14, -0.18), (0.42, 0.36, -0.46), (3.0, 2.5, 4.0), False, 0.0)
            kw = dict(spine=(-2.5, 0.0, 1.5), dist_back=True, breath=-0.7, neck=(0.0, 0.0, 0.0), head=(0.5, 0.0, 4.5), jaw=0.0, eye_p=-4.0, arm_l=arm_l, arm_r=arm_r, hand_l="relaxed", hand_r="relaxed", leg_brace=-0.8)
        out.append((fr, f_eff, kw))
    return out


def _build_timeline_beats(total_f: int) -> list[tuple[int, dict[str, float], dict[str, Any]]]:
    """Return full beat-by-beat comedic acting schedule (f=1..1440) synced to v21_tp_contract.EV."""
    bx, by = float(C.BULK_BOX_POS[0]), float(C.BULK_BOX_POS[1])
    ph_l, ph_r = ((0.238, -0.084, -0.512), (0.38, -0.17, -0.68), (1.5, 1.5, -4.0), False, -24.0), ((0.238, 0.084, -0.512), (0.38, 0.17, -0.68), (1.5, -1.5, 4.0), False, 24.0)
    pan_l, pan_r = ((0.175, -0.255, -0.240), (0.48, -0.38, -0.60), (4.0, -8.5, -4.0), False, 0.0), ((0.175, 0.255, -0.240), (0.48, 0.38, -0.60), (4.0, 8.5, 4.0), False, 0.0)
    cow_l, cow_r = ((0.200, -0.195, -0.225), (0.49, -0.40, -0.56), (5.5, -9.5, -5.0), False, -18.0), ((0.228, 0.230, -0.305), (0.51, 0.37, -0.64), (3.5, 6.5, 3.0), False, 24.0)
    low_l, low_r = ((0.180, -0.220, -0.595), (0.48, -0.36, -0.70), (1.5, 0.0, -2.0), False, 0.0), ((0.275, 0.235, -0.380), (0.48, 0.38, -0.64), (3.0, 3.0, 2.0), False, 0.0)
    fln_l, fln_r = ((0.265, -0.210, -0.345), (0.50, -0.40, -0.58), (10.5, -10.5, -6.0), False, -14.0), ((0.298, 0.255, -0.255), (0.52, 0.42, -0.54), (11.0, 10.5, 6.5), False, 18.0)
    def_l = ((0.235, -0.230, -0.455), (0.48, -0.38, -0.64), (3.0, -4.5, -3.0), False, 0.0)
    lap_l, lap_r = ((0.135, -0.178, -0.572), (0.44, -0.36, -0.56), (0.5, 1.5, -1.5), False, -6.0), ((0.155, 0.188, -0.578), (0.36, 0.24, -0.64), (0.5, -1.5, 1.5), False, 6.0)
    knee_l, knee_r = ((0.124, -0.176, -0.591), (0.36, -0.26, -0.86), (0.5, 1.5, -1.5), False, 86.0), ((0.125, 0.178, -0.598), (0.36, 0.26, -0.86), (0.5, -1.5, 1.5), False, -86.0)
    knee_l_1185 = ((0.124, -0.176, -0.599), (0.36, -0.26, -0.86), (1.0, 2.0, -2.0), False, 86.0)
    brc_l, brc_r = ((0.175, -0.162, -0.580), (0.44, -0.36, -0.55), (8.0, -9.0, -5.0), False, 24.0), ((0.175, 0.162, -0.580), (0.44, 0.36, -0.55), (8.0, 9.0, 5.0), False, -24.0)
    grab_r, pull_r = ((0.140, 0.505, -0.415), (0.54, 0.34, -0.60), (3.0, -7.0, 14.0), True, 0.0), ((0.120, 0.240, -0.180), (0.48, 0.36, -0.55), (4.0, -5.0, 8.0), False, 0.0)
    toss_r = ((0.095, 0.175, -0.085), (0.44, 0.36, -0.52), (5.5, -7.0, 12.0), False, 78.0)
    rip_l0, rip_r0 = ((bx + 0.185, by - 0.110, -0.740), (0.26, -0.28, -0.64), (7.5, -6.0, -18.0), True, 0.0), ((bx + 0.185, by + 0.090, -0.740), (0.34, 0.44, -0.64), (7.5, -6.5, 16.0), True, 0.0)
    rip_l1, rip_r1 = ((bx + 0.184, by - 0.114, -0.652), (0.24, -0.38, -0.86), (14.0, -8.0, -30.0), True, 0.0), ((bx + 0.175, by + 0.098, -0.658), (0.30, 0.44, -0.86), (13.0, -8.0, 26.0), True, 0.0)
    stl_l, stl_r = ((0.160, -0.165, -0.440), (0.44, -0.36, -0.58), (2.0, -1.0, -2.0), False, 0.0), ((0.160, 0.165, -0.440), (0.44, 0.36, -0.58), (2.0, 1.0, 2.0), False, 0.0)
    rch_104 = ((0.185, 0.445, -0.370), (0.48, 0.38, -0.44), (4.5, -5.5, 13.0), True, -12.0)
    rch_mid, tap_clear = ((0.108, 0.505, -0.372), (0.48, 0.38, -0.44), (4.5, -5.5, 13.0), True, -4.0), ((0.220, 0.440, -0.345), (0.55, 0.34, -0.58), (2.5, -5.0, 10.0), True, -6.0)
    _pad = Vector((0.0, 0.0007, -0.0010))
    tap_dn = (tuple(_TUBE_TAP_SURF + _pad), (0.55, 0.34, -0.58), (3.0, -7.0, 14.0), True, -6.0)
    tap_rk = (tuple(_TUBE_TAP_ROCK + _pad), (0.55, 0.34, -0.58), (3.0, -7.0, 14.0), True, -6.0)
    tap_up = (tuple(_TUBE_HOVER_SURF), (0.55, 0.34, -0.58), (3.0, -7.0, 14.0), True, -6.0)
    drp_r = ((0.185, 0.245, -0.535), (0.47, 0.34, -0.60), (1.5, -3.0, 5.0), False, 0.0)

    f_chill = {"FACS_Smirk_Cheeky": 0.35, "FACS_CheekSquint_L": 0.14}
    f_pop = {"FACS_EyeWide_L": 1.12, "FACS_EyeWide_R": 1.12, "FACS_BrowUp_Inner": 1.18, "FACS_BrowUp_Outer": 1.12, "FACS_JawOpen_Gasp": 1.10, "FACS_NostrilFlare": 0.88, "FACS_NeckTension": 0.94}
    f_toss = {"FACS_BrowFurrow": 0.65, "FACS_EyeWide_L": 0.78, "FACS_EyeWide_R": 0.78, "FACS_JawOpen_Gasp": 0.62, "FACS_NostrilFlare": 0.64, "FACS_NeckTension": 0.72}
    f_cower = {"FACS_EyeWide_L": 1.05, "FACS_EyeWide_R": 1.05, "FACS_BrowUp_Inner": 1.12, "FACS_BrowUp_Outer": 1.00, "FACS_JawOpen_Gasp": 1.00, "FACS_NostrilFlare": 0.85, "FACS_NeckTension": 0.94}
    f_hole = {"FACS_EyeWide_L": 1.05, "FACS_EyeWide_R": 1.05, "FACS_BrowUp_Inner": 1.00, "FACS_BrowUp_Outer": 0.90, "FACS_JawOpen_Gasp": 0.95, "FACS_NostrilFlare": 0.85, "FACS_NeckTension": 0.85}
    f_flinch = {"FACS_EyeWide_L": 1.18, "FACS_EyeWide_R": 1.18, "FACS_BrowUp_Inner": 1.28, "FACS_BrowUp_Outer": 1.18, "FACS_JawOpen_Gasp": 1.18, "FACS_NostrilFlare": 0.98, "FACS_NeckTension": 1.12, "FACS_NoseScrunch": 0.35, "FACS_CheekSquint_L": 0.25, "FACS_CheekSquint_R": 0.25}
    f_rip = {"FACS_BrowFurrow": 0.80, "FACS_LipPress": 0.45, "FACS_EyeWide_L": 0.42, "FACS_EyeWide_R": 0.42, "FACS_JawOpen_Gasp": 0.18, "FACS_NostrilFlare": 0.56, "FACS_NeckTension": 0.72}
    f_brace = {"FACS_BrowFurrow": 0.90, "FACS_CheekSquint_L": 0.85, "FACS_CheekSquint_R": 0.85, "FACS_NoseScrunch": 0.72, "FACS_LipPart_Teeth": 0.45, "FACS_LipPress": 0.0, "FACS_NostrilFlare": 0.78, "FACS_NeckTension": 1.02}
    f_s2_fln = {"FACS_Blink_Both": 0.85, "FACS_BrowFurrow": 0.94, "FACS_CheekSquint_L": 0.90, "FACS_CheekSquint_R": 0.90, "FACS_NoseScrunch": 0.78, "FACS_LipPart_Teeth": 0.50, "FACS_LipPress": 0.0, "FACS_NostrilFlare": 0.88, "FACS_NeckTension": 1.12}
    f_sq975 = {"FACS_BrowFurrow": 0.72, "FACS_CheekSquint_L": 0.55, "FACS_CheekSquint_R": 0.55, "FACS_NoseScrunch": 0.42, "FACS_EyeWide_L": 0.15, "FACS_EyeWide_R": 0.15, "FACS_JawOpen_Gasp": 0.36, "FACS_NostrilFlare": 0.78, "FACS_NeckTension": 0.96}
    f_catch = {"FACS_EyeWide_L": 0.52, "FACS_EyeWide_R": 0.52, "FACS_CheekSquint_L": 0.28, "FACS_CheekSquint_R": 0.28, "FACS_BrowUp_Inner": 1.10, "FACS_BrowUp_Outer": 0.75, "FACS_BrowFurrow": 0.12, "FACS_JawOpen_Gasp": 0.52, "FACS_LipPress": 0.0, "FACS_NostrilFlare": 0.78, "FACS_NeckTension": 0.88}
    f_exhale = {"FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_BrowUp_Inner": 0.20, "FACS_JawOpen_Gasp": 0.22, "FACS_NostrilFlare": 0.24, "FACS_NeckTension": 0.12}
    f_grin = {"FACS_Smile_Big": 0.62, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_LipPart_Teeth": 0.42, "FACS_LipPress": 0.0, "FACS_BrowUp_Inner": 0.22, "FACS_BrowUp_Outer": 0.30}
    f_grin_tap = {"FACS_Smile_Big": 0.94, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_LipPart_Teeth": 0.56, "FACS_LipPress": 0.0, "FACS_BrowUp_Inner": 0.22, "FACS_BrowUp_Outer": 0.30}
    f_d1 = {"FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34, "FACS_BrowUp_Inner": 0.66, "FACS_LipCornerDown": 0.44, "FACS_LipPress": 0.50}
    f_d2 = {"FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_BrowFurrow": 0.22, "FACS_BrowUp_Inner": 0.58, "FACS_LipCornerDown": 0.48, "FACS_LipPress": 0.48}
    f_d3 = {"FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34, "FACS_BrowFurrow": 0.10, "FACS_BrowUp_Inner": 0.42, "FACS_LipCornerDown": 0.28, "FACS_LipPress": 0.40}
    f_d4 = {"FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_BrowFurrow": 0.10, "FACS_BrowUp_Inner": 0.35, "FACS_LipCornerDown": 0.30, "FACS_LipPress": 0.38}

    p_chill = dict(spine=(5.0, 0.0, 0.0), neck=(5.5, 0.0, 0.0), head=(20.0, 0.0, 0.0), eye_p=7.0, eye_conv=1.8, lid_l=(6.0, 0.0), lid_r=(6.0, 0.0), arm_l=ph_l, arm_r=ph_r, leg_spread=-4.0)
    p_coax = dict(spine=(0.0, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(-2.3, 0.0, 0.0), jaw=10.8, eye_p=-7.5, eye_conv=0.5, lid_l=(-8.0, 2.0), lid_r=(-8.0, 2.0), arm_l=low_l, arm_r=low_r, leg_brace=-1.2)
    p_catch = dict(spine=(0.0, 0.0, 0.0), neck=(0.0, 0.0, 0.0), head=(0.0, 0.0, 14.0), jaw=5.8, eye_yaw=-14.0, eye_p=-5.0, eye_conv=3.5, lid_l=(1.5, 1.5), lid_r=(1.5, 1.5), arm_l=lap_l, arm_r=lap_r, leg_brace=-1.5)
    p_grin = dict(spine=(2.2, 0.0, 10.0), neck=(-0.4, 0.0, 15.0), head=(-0.2, 0.2, 43.5), jaw=3.8, eye_yaw=3.8, eye_p=-2.2, eye_conv=1.6, lid_l=(-3.8, 0.0), lid_r=(-3.8, 0.0), arm_l=knee_l, arm_r=knee_r)
    p_tap = dict(spine=(3.2, 0.0, 0.0), neck=(-0.4, 0.0, 7.0), head=(-1.8, -1.5, 22.0), jaw=3.4, eye_yaw=14.0, eye_p=-1.5, eye_conv=0.4, lid_l=(-3.5, 0.0), lid_r=(-3.5, 0.0), arm_l=lap_l, arm_r=lap_r)
    p_dead = dict(spine=(0.6, 0.0, 4.0), neck=(0.0, 0.0, 12.0), head=(-0.2, 0.0, 26.0), jaw=0.0, eye_yaw=7.8, eye_p=-0.9, eye_conv=0.7, lid_l=(-2.0, 0.5), lid_r=(-2.0, 0.5), arm_l=knee_l, arm_r=knee_r)

    return [
        (1, f_chill, {**p_chill, "breath": 0.0, "hand_l": "phone", "hand_r": "phone"}), (46, f_chill, {**p_chill, "breath": 0.7}),
        (50, {**f_chill, "FACS_Blink_Both": 1.0}, {**p_chill, "lid_l": (26.0, 0.0), "lid_r": (26.0, 0.0)}),
        (54, f_chill, {**p_chill, "breath": 0.4}), (60, f_chill, {**p_chill, "breath": -0.3, "hand_l": "phone", "hand_r": "phone"}), (72, f_chill, {**p_chill, "breath": 0.3}),
        (74, {"FACS_BrowUp_Inner": 0.45, "FACS_EyeWide_L": 0.52, "FACS_EyeWide_R": 0.52}, {**p_chill, "head": (6.0, 0.0, 0.0), "eye_p": -6.5, "lid_l": (-6.5, 1.5), "lid_r": (-6.5, 1.5)}),
        (78, {"FACS_EyeWide_L": 0.90, "FACS_EyeWide_R": 0.90, "FACS_BrowUp_Inner": 0.92, "FACS_JawOpen_Gasp": 0.72}, dict(spine=(-1.5, 0.0, 0.0), neck=(-0.8, 0.0, 0.0), head=(-2.5, 0.0, 0.0), jaw=8.0, eye_p=-7.0, lid_l=(-8.5, 3.5), lid_r=(-8.5, 3.5), arm_l=pan_l, arm_r=pan_r, hand_l="shock", hand_r="shock")),
        (82, f_pop, dict(spine=(-2.8, 0.0, 0.0), neck=(-1.4, 0.0, 0.0), head=(-5.5, 0.0, 0.0), jaw=12.8, eye_p=-7.5, eye_conv=0.3, lid_l=(-9.8, 4.0), lid_r=(-9.8, 4.0), arm_l=pan_l, arm_r=pan_r, leg_brace=-1.8)),
        (92, f_pop, dict(spine=(-3.2, 0.0, 0.0), neck=(-1.6, 0.0, 0.0), head=(-6.0, 0.0, 0.0), jaw=13.4, eye_p=-7.5, eye_conv=0.3, lid_l=(-10.5, 4.5), lid_r=(-10.5, 4.5), arm_l=pan_l, arm_r=pan_r, leg_brace=-2.0, hand_l="shock", hand_r="shock")),
        (100, {**f_pop, "FACS_JawOpen_Gasp": 0.88}, dict(spine=(-2.0, 0.0, 0.0), neck=(-1.0, 0.0, 0.0), head=(-4.0, 0.0, 0.0), jaw=10.2, eye_p=-7.0, lid_l=(-8.5, 3.5), lid_r=(-8.5, 3.5), arm_l=pan_l, arm_r=pan_r, leg_brace=-1.4)),
        (104, f_toss, dict(spine=(-1.0, 0.0, -4.0), neck=(0.0, 0.0, -4.0), head=(-2.0, 0.0, -8.0), jaw=7.0, eye_yaw=-15.0, eye_p=2.0, lid_l=(-7.0, 1.5), lid_r=(-7.0, 1.5), arm_l=def_l, arm_r=rch_104)),
        (108, f_toss, dict(spine=(1.5, 0.0, -10.0), neck=(1.0, 0.0, -6.0), head=(3.0, 0.0, -16.0), jaw=6.5, eye_yaw=-12.0, eye_p=4.0, lid_l=(-6.5, 1.0), lid_r=(-6.5, 1.0), arm_l=def_l, arm_r=grab_r, hand_l="shock", hand_r="grab")),
        (112, f_toss, dict(spine=(1.5, 0.0, -9.0), neck=(0.5, 0.0, -5.0), head=(2.0, 0.0, -12.0), jaw=6.8, eye_yaw=-6.0, eye_p=0.0, lid_l=(-6.5, 1.0), lid_r=(-6.5, 1.0), arm_l=def_l, arm_r=grab_r, hand_r="grab")),
        (116, f_toss, dict(spine=(0.5, 0.0, -3.0), neck=(0.0, 0.0, 0.0), head=(-1.0, 0.0, -3.0), jaw=7.2, eye_p=-7.0, lid_l=(-7.0, 1.5), lid_r=(-7.0, 1.5), arm_l=def_l, arm_r=pull_r, hand_r="grab")),
        (128, f_toss, dict(spine=(-1.8, -1.5, 8.0), neck=(-0.6, 0.0, 2.0), head=(-3.5, 0.0, 4.0), jaw=7.5, eye_p=-7.5, lid_l=(-8.5, 2.5), lid_r=(-8.5, 2.5), arm_l=def_l, arm_r=toss_r, hand_l="shock", hand_r="present", leg_brace=-1.4)),
        (150, f_cower, dict(spine=(-3.8, -1.8, -3.5), neck=(-1.2, 0.5, 0.0), head=(-5.2, 2.2, -3.0), jaw=11.6, eye_p=-8.0, lid_l=(-9.5, 4.0), lid_r=(-9.5, 4.0), arm_l=cow_l, arm_r=cow_r, hand_l="shock", hand_r="present", leg_brace=-2.2)),
        (172, {**f_hole, "FACS_BrowFurrow": 0.55}, {**p_coax, "jaw": 8.0, "arm_l": low_l, "arm_r": cow_r}), (200, f_hole, {**p_coax, "jaw": 8.4}), (218, f_hole, {**p_coax, "jaw": 9.2}),
        (224, f_flinch, {**p_coax, "spine": (0.0, 0.0, 0.0), "neck": (0.0, 0.0, 0.0), "head": (-2.3, 0.0, 0.0), "jaw": 14.0, "lid_l": (-11.5, 5.2), "lid_r": (-11.5, 5.2), "arm_l": fln_l, "arm_r": fln_r, "hand_l": "shock", "hand_r": "shock", "leg_brace": -2.8}),
        (246, f_hole, {**p_coax, "jaw": 11.0}), (256, f_hole, {**p_coax, "jaw": 11.2, "hand_l": "shock", "hand_r": "shock"}), (336, f_hole, p_coax),
        (366, {**f_hole, "FACS_JawOpen_Gasp": 0.65}, {**p_coax, "jaw": 7.5, "eye_conv": 12.0, "eye_p": -10.0, "arm_r": lap_r}),
        (370, {"FACS_EyeWide_L": 0.55, "FACS_EyeWide_R": 0.55, "FACS_BrowUp_Inner": 0.45}, {**p_coax, "jaw": 3.5, "eye_conv": 3.0, "arm_r": lap_r}),
        (386, {"FACS_Blink_Both": 1.0}, dict(spine=(0.0, 0.0, 0.0), head=(0.0, 0.0, 0.0), lid_l=(27.0, 0.0), lid_r=(27.0, 0.0), arm_l=lap_l, arm_r=lap_r, hand_l="relaxed", hand_r="relaxed")),
        (392, {"FACS_BrowFurrow": 0.35}, dict(spine=(0.0, 0.0, 0.0), head=(0.0, 0.0, -4.0), eye_yaw=-10.0, eye_p=5.0, arm_l=lap_l, arm_r=lap_r)),
        (436, {"FACS_BrowFurrow": 0.35}, dict(spine=(0.0, 0.0, 0.0), head=(0.0, 0.0, -4.0), eye_yaw=-10.0, eye_p=5.0, arm_l=lap_l, arm_r=lap_r, hand_l="relaxed", hand_r="relaxed")),
        (448, f_rip, dict(spine=(20.0, -14.0, -15.0), neck=(1.5, -1.5, 2.0), head=(6.5, -1.5, 11.0), jaw=1.8, eye_yaw=-4.0, eye_p=5.5, arm_l=rip_l0, arm_r=rip_r0, hand_l="grab", hand_r="grab")),
        (455, f_rip, dict(spine=(38.0, -18.0, -22.0), neck=(1.5, -1.5, 2.0), head=(5.5, -1.5, 14.0), jaw=1.6, eye_yaw=-3.5, eye_p=5.0, arm_l=rip_l1, arm_r=rip_r1, hand_l="grab", hand_r="grab")),
        (464, f_rip, dict(spine=(15.0, -13.0, -14.0), breath=-0.6, neck=(1.0, -1.5, -2.0), head=(4.5, -1.0, 4.0), jaw=1.0, eye_yaw=-5.0, eye_p=4.5, arm_l=((bx + 0.16, by - 0.06, -0.640), (0.32, -0.28, -0.64), (5.5, -4.5, -12.0), True, 0.0), arm_r=((bx + 0.16, by + 0.08, -0.640), (0.40, 0.40, -0.64), (5.5, -5.5, 14.0), True, 0.0), hand_l="grab", hand_r="grab")),
        *_build_pack_stack_beats(),
        (590, f_brace, dict(spine=(-2.5, 0.0, 0.0), breath=-0.8, neck=(-0.6, 0.0, 0.0), head=(-0.5, 0.0, 8.0), jaw=1.2, eye_p=-4.0, lid_l=(7.5, 2.5), lid_r=(7.5, 2.5), arm_l=stl_l, arm_r=stl_r, leg_brace=-1.6, leg_spread=-2.0)),
        (596, f_brace, dict(spine=(-3.6, 0.0, 0.0), breath=-0.9, neck=(-1.2, 0.0, 0.0), head=(-1.5, 0.0, 11.5), jaw=2.0, eye_p=-4.5, lid_l=(9.5, 4.0), lid_r=(9.5, 4.0), arm_l=brc_l, arm_r=brc_r, hand_l="grab", hand_r="grab", leg_brace=-2.0, leg_spread=-4.0)),
        (600, f_brace, dict(spine=(-4.5, 0.0, 0.0), breath=-1.0, neck=(-1.5, 0.0, 0.0), head=(-2.0, 0.0, 14.0), jaw=2.5, eye_yaw=-6.0, eye_p=-4.5, lid_l=(11.0, 5.0), lid_r=(11.0, 5.0), arm_l=brc_l, arm_r=brc_r, hand_l="grab", hand_r="grab", leg_brace=-2.4, leg_spread=-4.0)),
        (602, f_brace, dict(spine=(-4.5, 0.0, 0.0), breath=-1.0, neck=(-1.5, 0.0, 0.0), head=(-2.0, 0.0, 14.0), jaw=2.5, eye_yaw=-7.0, eye_p=-4.5, lid_l=(11.0, 5.0), lid_r=(11.0, 5.0), arm_l=brc_l, arm_r=brc_r, hand_l="grab", hand_r="grab", leg_brace=-2.4, leg_spread=-4.0)),
        (608, f_brace, dict(spine=(-5.0, 1.5, 2.0), breath=-1.1, neck=(-1.8, 0.0, 0.0), head=(-2.4, 0.0, 12.0), jaw=2.5, eye_yaw=-7.5, eye_p=-4.5, lid_l=(10.5, 4.5), lid_r=(10.5, 4.5), arm_l=brc_l, arm_r=brc_r, hand_l="grab", hand_r="grab", leg_brace=-2.6, leg_spread=-4.0)),
        (611, f_s2_fln, dict(spine=(-8.5, 7.5, 6.0), breath=-1.4, neck=(-2.5, 1.5, 0.0), head=(-4.0, 2.0, 12.0), jaw=3.0, eye_yaw=-5.0, eye_p=-5.0, lid_l=(22.0, 6.0), lid_r=(22.0, 6.0), arm_l=brc_l, arm_r=brc_r, hand_l="grab", hand_r="grab", leg_brace=-2.8, leg_spread=-4.0)),
        (618, f_sq975, dict(spine=(-4.5, 2.5, 3.0), breath=-0.9, neck=(-1.2, 0.0, 0.0), head=(-1.8, 0.0, 10.0), jaw=4.2, eye_yaw=-9.0, eye_p=-5.0, eye_conv=2.5, lid_l=(6.5, 3.0), lid_r=(6.5, 3.0), arm_l=brc_l, arm_r=brc_r, leg_brace=-2.0, leg_spread=-3.0)),
        (876, f_sq975, {**p_catch, "breath": -0.40, "eye_conv": 3.0, "jaw": 4.2, "lid_l": (6.5, 3.0), "lid_r": (6.5, 3.0)}),
        (975, f_sq975, {**p_catch, "breath": -0.38, "eye_conv": 3.3, "jaw": 4.2, "lid_l": (6.5, 3.0), "lid_r": (6.5, 3.0)}),
        (1008, f_catch, {**p_catch, "breath": -0.38}), (1042, f_catch, {**p_catch, "breath": -0.34, "jaw": 6.0}),
        (1062, f_catch, {**p_catch, "head": (0.0, 0.0, 14.5), "eye_yaw": -14.5, "breath": -0.35, "leg_brace": -1.8}),
        (1086, f_catch, {**p_catch, "head": (0.0, 0.0, 14.5), "eye_yaw": -14.0, "breath": -0.40, "leg_brace": -1.5}),
        (1092, f_exhale, {**p_catch, "head": (0.8, 0.0, 14.5), "jaw": 4.2, "eye_yaw": -12.5, "eye_p": -4.0, "eye_conv": 2.4, "lid_l": (-1.5, 0.0), "lid_r": (-1.5, 0.0), "breath": -0.95, "leg_brace": -0.6}),
        (1095, f_exhale, {**p_catch, "head": (1.0, 0.0, 14.5), "jaw": 4.6, "eye_yaw": -12.0, "eye_p": -3.5, "eye_conv": 2.2, "lid_l": (-1.0, 0.0), "lid_r": (-1.0, 0.0), "breath": -1.10, "leg_brace": -0.4}),
        (1106, f_exhale, {**p_catch, "head": (0.5, 0.0, 15.0), "jaw": 2.6, "eye_yaw": -7.5, "eye_p": -2.5, "eye_conv": 1.6, "lid_l": (-1.5, 0.0), "lid_r": (-1.5, 0.0), "breath": -0.80, "leg_brace": -0.2}),
        (1109, {"FACS_Blink_Both": 1.0, "FACS_Smile_Big": 0.52, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}, {**p_grin, "neck": (0.0, 0.0, 10.0), "head": (0.0, 0.0, 26.0), "jaw": 2.4, "lid_l": (26.5, 0.0), "lid_r": (26.5, 0.0), "breath": -0.4, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1114, {**f_grin, "FACS_Smile_Big": 0.58}, {**p_grin, "neck": (-0.3, 0.0, 13.0), "head": (-0.2, 0.2, 38.0), "breath": 0.2, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1120, f_grin, {**p_grin, "eye_yaw": 3.8, "breath": 0.4, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1155, f_grin, {**p_grin, "spine": (3.8, 1.5, 6.0), "head": (3.0, 3.2, 36.0), "eye_yaw": 6.5, "eye_p": -2.5, "breath": -0.6, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1164, f_grin, {**p_grin, "spine": (3.2, -1.0, 3.0), "neck": (0.0, 0.0, 11.0), "head": (-0.2, 0.0, 36.0), "eye_yaw": 9.5, "breath": -0.2, "arm_r": knee_r, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1185, {**f_grin, "FACS_Smile_Big": 0.52, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0, "FACS_LipPart_Teeth": 0.34, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22}, {**p_grin, "spine": (5.5, -3.0, -6.0), "neck": (4.0, 0.0, 2.0), "head": (12.0, -1.0, 6.0), "jaw": 2.6, "eye_yaw": -16.0, "eye_p": 4.5, "eye_conv": 1.4, "lid_l": (-3.5, 0.0), "lid_r": (-3.5, 0.0), "breath": 0.1, "arm_l": knee_l_1185, "arm_r": rch_mid, "hand_l": "knee_rest", "hand_r": "relaxed"}),
        (1206, f_grin_tap, {**p_tap, "spine": (1.8, 0.0, -5.0), "head": (-1.0, 0.0, 12.0), "arm_r": tap_clear, "hand_r": "tap"}),
        (1220, f_grin_tap, {**p_tap, "spine": (1.8, 0.0, -5.0), "head": (-1.0, 0.0, 12.0), "arm_r": tap_clear, "hand_r": "tap"}),
        (1228, f_grin_tap, {**p_tap, "arm_r": tap_up, "hand_r": "tap"}), (1240, f_grin_tap, {**p_tap, "arm_r": tap_dn, "hand_r": "tap"}),
        (1244, {**f_grin_tap, "FACS_Smile_Big": 0.42}, {**p_tap, "arm_r": tap_rk, "hand_r": "tap"}),
        (1248, {"FACS_Smile_Big": 0.16, "FACS_BrowUp_Inner": 0.35, "FACS_LipPress": 0.72}, {**p_tap, "jaw": 0.0, "lid_l": (-1.0, 0.0), "lid_r": (-1.0, 0.0), "arm_r": tap_up, "hand_r": "tap"}),
        (1254, {"FACS_BrowUp_Inner": 0.52, "FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_LipPress": 0.72}, {**p_tap, "jaw": 0.0, "lid_l": (-2.0, 0.5), "lid_r": (-2.0, 0.5), "arm_r": tap_dn, "hand_r": "tap"}),
        (1258, {"FACS_BrowUp_Inner": 0.60, "FACS_EyeWide_L": 0.42, "FACS_EyeWide_R": 0.42, "FACS_LipPress": 0.70}, {**p_tap, "jaw": 0.0, "lid_l": (-2.5, 0.5), "lid_r": (-2.5, 0.5), "arm_r": tap_rk, "hand_r": "tap"}),
        (1266, f_d1, {**p_tap, "head": (-1.0, 0.0, 12.0), "jaw": 0.0, "eye_yaw": 4.0, "eye_p": -3.5, "lid_l": (-2.0, 0.5), "lid_r": (-2.0, 0.5), "arm_r": tap_up, "hand_r": "relaxed"}),
        (1275, f_d1, {**p_dead, "spine": (0.8, 0.0, 0.0), "neck": (2.0, 0.0, -4.0), "head": (5.0, 1.0, -10.0), "eye_yaw": -6.0, "eye_p": 4.0, "arm_r": drp_r, "hand_r": "relaxed"}),
        (1288, f_d1, {**p_dead, "spine": (0.8, 0.0, 1.5), "neck": (1.5, 0.0, 2.0), "head": (2.5, 0.5, 4.0), "eye_yaw": 2.0, "eye_p": 1.5, "arm_r": knee_r, "hand_r": "knee_rest"}),
        (1296, f_d1, {**p_dead, "neck": (0.5, 0.0, 8.0), "head": (0.5, 0.0, 18.0), "eye_yaw": 10.0, "eye_p": -1.2, "arm_r": knee_r, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1305, f_d1, {**p_dead, "eye_yaw": 7.8, "eye_conv": 1.6, "breath": 0.1, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1335, f_d2, {**p_dead, "spine": (0.8, 0.0, 4.5), "head": (0.4, 0.4, 27.5), "eye_p": -1.4, "eye_yaw": 6.6, "eye_conv": 1.8, "lid_l": (-3.6, 0.0), "lid_r": (-3.6, 0.0), "breath": 0.2, "hand_l": "knee_rest", "hand_r": "knee_rest"}),
        (1360, f_d3, {**p_dead, "spine": (1.0, 0.0, 4.5), "head": (0.6, 0.8, 28.5), "eye_p": -1.6, "eye_yaw": 6.5, "eye_conv": 1.9, "lid_l": (-5.2, 0.0), "lid_r": (-5.2, 0.0), "breath": 0.0}),
        (1386, f_d4, {**p_dead, "spine": (1.1, 0.0, 4.5), "head": (0.7, 0.85, 29.3), "eye_p": -1.8, "eye_yaw": 6.6, "eye_conv": 2.0, "lid_l": (-5.5, 0.0), "lid_r": (-5.5, 0.0), "breath": -0.2}),
        (1390, {**f_d4, "FACS_Blink_Both": 1.0}, {**p_dead, "spine": (1.15, 0.0, 4.5), "head": (0.75, 0.88, 29.5), "eye_p": -1.8, "eye_yaw": 6.6, "eye_conv": 2.0, "lid_l": (26.0, 0.0), "lid_r": (26.0, 0.0)}),
        (1392, {**f_d4, "FACS_Blink_Both": 1.0}, {**p_dead, "spine": (1.15, 0.0, 4.5), "head": (0.75, 0.88, 29.5), "eye_p": -1.8, "eye_yaw": 6.6, "eye_conv": 2.0, "lid_l": (26.0, 0.0), "lid_r": (26.0, 0.0)}),
        (1398, f_d4, {**p_dead, "spine": (1.18, 0.0, 4.5), "head": (0.78, 0.9, 29.8), "eye_p": -1.8, "eye_yaw": 6.7, "eye_conv": 2.05, "lid_l": (-5.5, 0.0), "lid_r": (-5.5, 0.0), "breath": 0.1}),
        (1415, f_d4, {**p_dead, "spine": (1.2, 0.0, 4.5), "head": (0.8, 0.9, 30.0), "eye_p": -1.8, "eye_yaw": 6.7, "eye_conv": 2.1, "lid_l": (-5.5, 0.0), "lid_r": (-5.5, 0.0), "breath": 0.0}),
        (total_f, f_d4, {**p_dead, "spine": (1.2, 0.0, 4.5), "head": (0.8, 0.9, 30.0), "eye_p": -1.8, "eye_yaw": 6.8, "eye_conv": 2.1, "lid_l": (-5.5, 0.0), "lid_r": (-5.5, 0.0), "breath": 0.0}),
    ]


def animate_v21_hero_timeline(rig: Any, body: Any, total_f: int | None = None, mute_objs: list[Any] | None = None) -> dict[str, Any]:
    """Bake full V21 seated comedic acting, closed-loop IK contacts & FACS timeline onto Hero_MPFB_Driver_Rig."""
    tf = int(total_f or C.TOTAL_FRAMES); rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    saved_vis = [(o, o.hide_viewport) for o in (mute_objs or []) if o is not None and o != rig]
    for o, _ in saved_vis: o.hide_viewport = True
    bpy.context.view_layer.update()
    pq: dict[str, Quaternion] = {}; beats = _build_timeline_beats(tf)
    for fr, facs, kw in beats: _key_beat(rig, body, fr, pq, facs, **kw)
    rig.location = Vector(C.CHAR_POS); rig.keyframe_insert("location", frame=1); rig.keyframe_insert("location", frame=tf)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    sk = getattr(body.data, "shape_keys", None); ad = getattr(sk, "animation_data", None) if sk is not None else None
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation, kp.handle_left_type, kp.handle_right_type = "BEZIER", "AUTO_CLAMPED", "AUTO_CLAMPED"
    for o, hv in saved_vis: o.hide_viewport = hv
    bpy.context.view_layer.update()
    return {"keyframes": len(beats), "tube_tap_surface": tuple(_TUBE_TAP_SURF), "tube_center": tuple(_TUBE_CENTER)}
