"""
cinema_camera.py — V5 Hollywood Dynamic 9:16 Portrait Camera Choreography
Episode: `how-bulletproof-vest-works` V5 30s Cinema Master (30.0s, 1800 frames @ 60fps)

Pure-Python at import time (`build_cinema_camera` re-exported from `camera_rig.py` with lazy
`import bpy`) so `verify_framing.py` runs full mathematical projection (including `roll_deg`)
& ray-clearance checks in <0.1s with 0.000 px drift!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import vest_contract as C  # noqa: E402

CAMERA_NAME = "Vest_CinemaCam"
SENSOR_FIT = "VERTICAL"
SENSOR_WIDTH_MM = 36.0
SENSOR_HEIGHT_MM = 36.0
CLIP_START_M = 0.015
CLIP_END_M = 200.0
STAGE1_BULLET_LEN_M = 0.0156 * 2.85  # 2.85x heroic Stage 1 9mm FMJ length (~0.0445 m)

# Hard-cut boundary pre-frames (set CONSTANT interpolation so Cycles motion blur never smears cuts!).
# Smooth continuous transitions (1B->2A bullet-tail chase @ 96/144, 3A->3B @ 445, 4A->4B @ 768,
# 5A->5B @ 1105, 6A->6B->6C @ 1375/1480/1620) are omitted so motion remains silky smooth with zero stutter.
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (54, 238, 294, 582, 854, 954, 1260)


def _v_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_len(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _camera_shake_at(f: float) -> tuple[float, float, float]:
    """Crisp realistic recoil/impact shake on gunshot (f=33..47), vest hit (f=255..269), and chest punch (f=1274..1292)."""
    dx = dy = dz = 0.0
    for f0, dur, amp, freq in (
        (C.EV["gunshot"], 14, 0.0034, 0.31),
        (C.EV["vest_chest_hit"], 14, 0.0038, 0.29),
        (C.EV["defender_punch"], 18, 0.0046, 0.26),
    ):
        dt = f - f0
        if 0.0 <= dt <= dur:
            env = math.exp(-3.2 * dt / dur)
            dx += amp * env * math.sin(2.0 * math.pi * freq * dt)
            dz += amp * env * math.cos(2.0 * math.pi * (freq * 1.17) * dt)
    return (dx, dy, dz)


def _bullet_tail_chase_core(
    f: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float, float]:
    """
    Core Hollywood Bullet-Tail Chase Camera (`f=96..238`, also evaluated for C1-smooth join at `f<96`):
    Swoops dynamically behind & slightly left-below the spinning copper 9mm bullet with subtle lateral
    parallax weave, rising acceleration arc, and +1.8 deg action roll wave so BOTH the foreground bullet
    AND the AAA 4K SWAT Officer's cap, shocked eyes, and black POLICE vest stay razor-sharp simultaneously!
    """
    bx, by, bz, _ = C.stage1_bullet_world_at(f)
    u_chase = C.smoothstep(96.0, 238.0, f)
    swoop_arc = math.sin(math.pi * u_chase)

    pos = (
        bx - C.lerp(0.180, 0.275, u_chase),
        by - C.lerp(0.086, 0.175, u_chase) - 0.014 * swoop_arc,
        bz - C.lerp(0.044, 0.038, u_chase) + 0.008 * swoop_arc,
    )
    tgt = (
        C.lerp(0.40, 0.42, u_chase),
        C.lerp(-0.010, -0.058, u_chase),
        C.lerp(1.410, 1.432, u_chase),
    )
    lens = C.lerp(29.2, 26.2, u_chase)
    fstop = 6.3
    roll_deg = 1.8 * swoop_arc

    # Exact optical diopter midpoint (harmonic mean) between foreground spinning bullet & Officer eyes
    bullet_mid = (bx - 0.5 * STAGE1_BULLET_LEN_M, by, bz)
    d_bullet = _v_len(_v_sub(bullet_mid, pos))
    d_eyes = _v_len(_v_sub(C.TARGET_EYES_REST, pos))
    focus_dist = (2.0 * d_bullet * d_eyes) / max(1e-4, d_bullet + d_eyes)
    return (pos, tgt, lens, fstop, focus_dist, roll_deg)


def camera_pose_at(f: float) -> dict[str, Any]:
    """
    Deterministic V5 Hollywood camera pose `(pos, target, lens_mm, fstop, focus_dist, roll_deg, shot)`
    across all 6 beats for any frame `f in [1..1800]`.
    """
    sh = _camera_shake_at(f)
    roll_deg = 0.0

    # ── 1A (f=1..54, Q1=18, Q2=36): Unobstructed Wide 3/4 Side-Downrange Dual-Hero Action Angle! ──
    if f <= 54.0:
        u = C.smoothstep(1.0, 54.0, f)
        arc = math.sin(math.pi * u)
        pos = (
            C.lerp(-0.855, -0.825, u) + sh[0],
            C.lerp(-0.760, -0.730, u) - 0.012 * arc + sh[1],
            C.lerp(1.310, 1.320, u) + sh[2],
        )
        tgt = (C.lerp(-0.160, -0.135, u), -0.120, C.lerp(1.330, 1.335, u))
        lens, fstop, roll_deg = C.lerp(21.8, 22.6, u), 6.8, C.lerp(2.4, 1.2, u)
        d_gun = _v_len(_v_sub(C.GUN_REST_POS, pos))
        d_off = _v_len(_v_sub(C.TARGET_CHEST_HIT, pos))
        focus_dist = (2.0 * d_gun * d_off) / max(1e-4, d_gun + d_off)
        shot = "1A_gun_aim_fire"

    # ── 1B + 2A (f=55..238, Q3=130, Q4=205): SEAMLESS FORWARD DIVE INTO HOLLYWOOD BULLET-TAIL CHASE CAM! ──
    elif f <= 238.0:
        p_chase, t_chase, l_chase, fs_chase, fd_chase, r_chase = _bullet_tail_chase_core(f)
        if f < 96.0:
            u_sw = C.smoothstep(55.0, 96.0, f)
            p0, t0 = (-0.52, -0.34, 1.34), (0.18, -0.08, 1.35)
            arc_y = -0.022 * math.sin(math.pi * u_sw)
            arc_z = -0.012 * math.sin(math.pi * u_sw)
            pos = (
                C.lerp(p0[0], p_chase[0], u_sw),
                C.lerp(p0[1], p_chase[1], u_sw) + arc_y,
                C.lerp(p0[2], p_chase[2], u_sw) + arc_z,
            )
            tgt = C.lerp3(t0, t_chase, u_sw)
            lens, fstop = C.lerp(34.0, l_chase, u_sw), C.lerp(5.6, fs_chase, u_sw)
            bx_sw, by_sw, bz_sw, _ = C.stage1_bullet_world_at(f)
            bullet_mid_sw = (bx_sw - 0.5 * STAGE1_BULLET_LEN_M, by_sw, bz_sw)
            d_b_sw = _v_len(_v_sub(bullet_mid_sw, pos))
            d_e_sw = _v_len(_v_sub(C.TARGET_EYES_REST, pos))
            focus_dist = (2.0 * d_b_sw * d_e_sw) / max(1e-4, d_b_sw + d_e_sw)
            roll_deg = -4.5 * math.sin(math.pi * u_sw) + C.lerp(0.0, r_chase, u_sw)
            shot = "1B_whip_to_chase"
        else:
            pos, tgt, lens, fstop, focus_dist, roll_deg = p_chase, t_chase, l_chase, fs_chase, fd_chase, r_chase
            shot = "1B_bullet_chase" if f <= 144.0 else "2A_bullet_chase_close"

    # ── 2B (f=239..294, Q5=258): High-Energy Curved Low-Angle Crash Push-In on Direct Vest Hit (f=255) ──
    elif f <= 294.0:
        u = C.smoothstep(239.0, 294.0, f)
        arc = math.sin(math.pi * u)
        pos = (
            C.lerp(-0.04, 0.13, u) + sh[0],
            C.lerp(-0.82, -0.60, u) - 0.022 * arc + sh[1],
            C.lerp(1.20, 1.29, u) + sh[2],
        )
        tgt = (0.36, -0.13, C.lerp(1.315, 1.33, u))
        lens, fstop = C.lerp(52.0, 62.0, u), 4.0
        jolt_env = C.smoothstep(252.0, 258.0, f) * (1.0 - C.smoothstep(266.0, 280.0, f))
        roll_deg = -2.5 * jolt_env
        focus_dist = _v_len(_v_sub(C.TARGET_CHEST_HIT, pos))
        shot = "2B_vest_impact"

    # ── 3A (f=295..445) & 3B (f=446..582, Q6=460): 26->7 deg 3/4 Parallax Crane Orbit Around 6 Vest Layers + 4 Big 2x2 Labels ──
    elif f <= 582.0:
        ox, oy, oz = C.STAGE2_ORIGIN
        u = C.smoothstep(295.0, 582.0, f)
        ang = math.radians(C.lerp(26.0, 7.0, u))
        orbit_r = C.lerp(0.985, 1.020, u)
        tgt_dx = C.lerp(-0.015, -0.004, u)
        tgt = (ox + tgt_dx, oy, oz + C.lerp(0.036, 0.044, u))
        pos = (tgt[0] - orbit_r * math.sin(ang), oy - orbit_r * math.cos(ang), oz + C.lerp(0.064, 0.134, u))
        lens, fstop, roll_deg = C.lerp(39.2, 39.6, u), 6.3, 0.0
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "3A_layers_open" if f <= 445.0 else "3B_layers_labels"

    # ── 4A (f=583..768, Q7=670) & 4B (f=769..854, Q8=815): Undulating Macro Tracking Glide Along Tearing Layers ──
    elif f <= 854.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        t_gap = C.smoothstep(628.0, 656.0, f)
        u_tear = C.smoothstep(656.0, 854.0, f)
        dx_cam = C.lerp(-0.062, 0.050, t_gap) - 0.036 * C.smoothstep(824.0, 854.0, f)
        pos = (
            bx + dx_cam,
            by - C.lerp(0.328, 0.288, u_tear) - 0.014 * math.sin(math.pi * u_tear),
            bz + C.lerp(0.036, 0.012, t_gap) + 0.018 * math.sin(math.pi * u_tear),
        )
        tgt = (bx + C.lerp(0.003, -0.005, t_gap), by, bz)
        lens, fstop, roll_deg = C.lerp(58.0, 66.0, C.smoothstep(583.0, 854.0, f)), 4.2, 2.2
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "4A_tear_l1_l2" if f <= 768.0 else "4B_tear_l3"

    # ── 4C (f=855..954, Q9=905): Dramatic 32-deg Slow-Mo Macro Orbital Push-In Onto Copper Mushroom Flower on L4 ──
    elif f <= 954.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        u = C.smoothstep(855.0, 954.0, f)
        ang = math.radians(C.lerp(62.0, 30.0, u))
        rad = C.lerp(0.178, 0.132, u)
        pos = (bx - rad * math.cos(ang), by - rad * math.sin(ang), bz + C.lerp(0.052, 0.016, u))
        tgt = (bx - 0.008, by, bz)
        lens, fstop, roll_deg = C.lerp(68.0, 80.0, u), 3.8, 2.2
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "4C_mushroom_cu"

    # ── 5A (f=955..1105) & 5B (f=1106..1260, Q10=1120): Sweeping Front-3/4 Macro Glide Into L5 Net Cone + L6 Trauma Foam ──
    elif f <= 1260.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        u = C.smoothstep(955.0, 1260.0, f)
        pos = (
            bx - C.lerp(0.158, 0.110, u),
            by - C.lerp(0.254, 0.334, u) - 0.012 * math.sin(math.pi * u),
            bz + C.lerp(0.058, 0.018, u),
        )
        tgt = (bx + C.lerp(0.006, 0.015, u), by, bz)
        lens, fstop, roll_deg = C.lerp(54.0, 62.0, u), 4.5, C.lerp(1.4, 0.0, u)
        focus_dist = _v_len(_v_sub((bx - 0.004, by, bz), pos))
        shot = "5A_net_stretch" if f <= 1105.0 else "5B_foam_dead_stop"

    # ── 6A (1261..1375), 6B (1376..1480, Q11=1455) & 6C (1481..1800, Q12=1585, END=1765): Punch -> Grab -> Flick -> Hero Push-In! ──
    else:
        if f <= 1375.0:
            u = C.smoothstep(1261.0, 1375.0, f)
            pos = (C.lerp(0.09, 0.02, u) + sh[0], C.lerp(-1.62, -1.44, u) + sh[1], C.lerp(1.38, 1.43, u) + sh[2])
            tgt = (C.lerp(0.34, 0.36, u), C.lerp(-0.08, -0.10, u), C.lerp(1.40, 1.42, u))
            lens, fstop = C.lerp(41.0, 46.0, u), 3.8
            punch_roll = C.smoothstep(1271.0, 1277.0, f) * (1.0 - C.smoothstep(1284.0, 1315.0, f))
            roll_deg = 1.6 * punch_roll
        elif f <= 1480.0:
            u = C.smoothstep(1375.0, 1480.0, f)
            pos = (C.lerp(0.02, -0.015, u), C.lerp(-1.44, -1.28, u), C.lerp(1.43, 1.43, u))
            tgt = (C.lerp(0.36, 0.378, u), C.lerp(-0.10, -0.11, u), C.lerp(1.42, 1.42, u))
            lens, fstop, roll_deg = C.lerp(46.0, 49.0, u), 3.8, 0.0
        elif f <= 1620.0:
            u = C.smoothstep(1480.0, 1590.0, f)
            arc_y = -0.040 * math.sin(math.pi * u)
            pos = (C.lerp(-0.015, -0.355, u), C.lerp(-1.28, -2.02, u) + arc_y, C.lerp(1.43, 1.44, u))
            tgt = (C.lerp(0.378, 0.010, u), C.lerp(-0.11, -0.22, u), C.lerp(1.42, 1.37, u))
            lens, fstop = C.lerp(49.0, 34.0, u), C.lerp(3.8, 4.8, u)
            roll_deg = -1.6 * math.sin(math.pi * C.smoothstep(1480.0, 1620.0, f))
        else:
            u = C.smoothstep(1620.0, 1785.0, f)
            arc_z = -0.024 * math.sin(math.pi * u)
            pos = (C.lerp(-0.355, 0.04, u), C.lerp(-2.02, -1.28, u), C.lerp(1.44, 1.48, u) + arc_z)
            tgt = (C.lerp(0.010, 0.41, u), C.lerp(-0.22, -0.06, u), C.lerp(1.37, 1.46, u))
            lens, fstop, roll_deg = C.lerp(34.0, 50.0, u), C.lerp(4.8, 3.0, u), 0.0

        focus_dist = _v_len(_v_sub(C.TARGET_EYES_REST, pos))
        shot = "6A_vest_punch" if f <= 1375.0 else ("6B_hero_pluck" if f <= 1545.0 else "6C_hero_flick")

    return {
        "pos": pos,
        "target": tgt,
        "lens_mm": lens,
        "fstop": fstop,
        "focus_dist": max(0.05, focus_dist),
        "roll_deg": roll_deg,
        "shot": shot,
    }


from camera_rig import build_cinema_camera  # noqa: E402, F401

__all__ = [
    "CAMERA_NAME",
    "CLIP_END_M",
    "CLIP_START_M",
    "HARD_CUT_PRE_FRAMES",
    "SENSOR_FIT",
    "SENSOR_HEIGHT_MM",
    "SENSOR_WIDTH_MM",
    "STAGE1_BULLET_LEN_M",
    "build_cinema_camera",
    "camera_pose_at",
]
