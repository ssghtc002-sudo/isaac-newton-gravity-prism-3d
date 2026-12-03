"""
prd_contract.py — Pure-Python Single Source of Truth (SSOT, ZERO `bpy`)
Episode: `prince-ruperts-drop` — "A Bullet Shatters Against This Glass — Until You Flick Its Tail"
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any


def _ensure_studio_src() -> None:
    here = Path(__file__).resolve().parent
    cands = [here, *(p / "src" for p in here.parents), Path.cwd() / "src", Path("/opt/newton_repo/src")]
    if env_src := os.environ.get("STUDIO_SRC"):
        cands.insert(1, Path(env_src))
    for p in cands:
        if (p / "studio_camera_presets.py").is_file() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_studio_src()
from studio_animation import (  # noqa: E402
    clamp, ease_anticipation_overshoot, lerp, smootherstep, smoothstep,
)
from studio_camera_presets import (  # noqa: E402
    CameraPose, shot_bullet_ride, shot_cutaway_orbit,
    shot_macro_push_in, shot_whip_pan_loop, shot_worms_eye_rise,
)

# ── Core Render, Sensor & Asset Constants ───────────────────────────────────
EPISODE_SLUG = "prince-ruperts-drop"
EPISODE_TITLE = "A Bullet Shatters Against This Glass — Until You Flick Its Tail"
FPS, TOTAL_FRAMES, DURATION_S, AUDIO_VERSION = 60, 1800, 30.0, "v1"
RES_W, RES_H, SENSOR_FIT = 1080, 1920, "VERTICAL"
SENSOR_H_EFF_MM, SENSOR_W_EFF_MM = 36.0, 20.25

ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09",
    "pbr_bench_slate": "slate_floor",
    "pbr_clamp_steel": "metal_plate",
    "blendkit_blowtorch": "1caec4c8-f008-4db1-9b0f-ae150a7bd8b4",
    "blendkit_beaker": "9c18c6cf-7adb-4a8b-8bd2-401895aa4c3d",
    "blendkit_pliers": "dd3d4185-4954-48f0-a847-8858d0929404",
}

# ── Studio Macro Scale (2.5x Physical) World Coordinates ────────────────────
STAGE1_ORIGIN: tuple[float, float, float] = (0.0, 0.0, 0.0)
DROP_CENTER: tuple[float, float, float] = (0.0, 0.0, 0.16)
DROP_NOSE_X, DROP_HEAD_CENTER_X, DROP_HEAD_RADIUS = -0.105, -0.075, 0.030
DROP_TAIL_TIP_X, CLAMP_X = 0.215, 0.055
DROP_LENGTH: float = DROP_TAIL_TIP_X - DROP_NOSE_X  # 0.320 m (320 mm)
DROP_HEAD_CENTER: tuple[float, float, float] = (DROP_HEAD_CENTER_X, 0.0, 0.16)
DROP_TAIL_TIP: tuple[float, float, float] = (DROP_TAIL_TIP_X, 0.0, 0.16)
CLAMP_POS: tuple[float, float, float] = (CLAMP_X, 0.0, 0.16)

STAGE2_ORIGIN: tuple[float, float, float] = (40.0, 0.0, 0.0)
BEAKER_POS: tuple[float, float, float] = (40.0, 0.0, 0.0)
BEAKER_HEIGHT, WATER_SURFACE_Z = 0.24, 0.195
BLOWTORCH_POS: tuple[float, float, float] = (39.84, 0.02, 0.31)
MOLTEN_ROD_POS: tuple[float, float, float] = (40.0, 0.0, 0.30)

# ── Beats, Subshots, Hard Cuts & 60fps Events (1..1800) ─────────────────────
BEATS: dict[str, tuple[int, int]] = {
    "B1": (1, 300), "B2": (301, 600), "B3": (601, 900),
    "B4": (901, 1200), "B5": (1201, 1530), "B6": (1531, 1800),
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A": (1, 78), "1B": (79, 192), "1C": (193, 300),
    "2A": (301, 450), "2B": (451, 600),
    "3A": (601, 750), "3B": (751, 900),
    "4A": (901, 1050), "4B": (1051, 1200),
    "5A": (1201, 1350), "5B": (1351, 1530),
    "6A": (1531, 1716), "6B": (1717, 1800),
}

# Continuous: 1350->1351 (pull-back into climax) & 1716->1717 (whip-pan loop)
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({78, 192, 300, 450, 600, 750, 900, 1050, 1200, 1530})

EV: dict[str, int] = {
    "bullet1_launch": 1, "bullet1_impact": 92, "bullet1_shatter": 96,
    "pliers_tease_in": 210, "molten_drip_start": 355, "water_plunge": 455,
    "skin_freeze_peak": 545, "cutaway_open": 615, "bullet2_impact": 810,
    "tail_zoom_start": 910, "pliers_snap": 1145, "crack_wave_start": 1150,
    "bgm_silence_start": 1332, "head_explode": 1352, "bgm_resume": 1354,
    "powder_settle": 1545, "loop_whip_start": 1717,
}

SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("bullet1_hit", EV["bullet1_impact"], 26, 0.0020, 0.31),
    ("bullet2_hit", EV["bullet2_impact"], 22, 0.0014, 0.27),
    ("pliers_snap", EV["pliers_snap"], 18, 0.0015, 0.34),
    ("head_explode", EV["head_explode"], 38, 0.0024, 0.33),
)

# ── 104-Word Broadcast Narration (0 overlap, ends <= 28.7s for 1.3s loop) ───
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {"id": "beat1", "start_s": 0.05, "end_s": 4.85, "rate": "+4%",
     "text": "A speeding bullet smashes into this glass teardrop and shatters to dust, until you flick its tail."},
    {"id": "beat2", "start_s": 5.05, "end_s": 9.90, "rate": "+4%",
     "text": "Drop hot molten glass into cold water, and the outer skin freezes fast while the core still shrinks."},
    {"id": "beat3", "start_s": 10.05, "end_s": 14.90, "rate": "+4%",
     "text": "That inward pull packs a hundred thousand pounds of surface armor around the head, forcing bullet cracks sideways."},
    {"id": "beat4", "start_s": 15.05, "end_s": 19.90, "rate": "+4%",
     "text": "Now slide down to the hair-thin tail, where that locked tension sits bare. One tiny pinch snaps it."},
    {"id": "beat5", "start_s": 20.05, "end_s": 25.35, "rate": "+5%",
     "text": "A chain reaction rips straight through the core at four thousand miles per hour, blasting solid glass into fine dust."},
    {"id": "beat6", "start_s": 25.50, "end_s": 28.65, "rate": "-2%",
     "text": "Tougher than steel up front, fragile at the tail, and that is why"},
]


# ── Deterministic Pure-Python Kinematics ────────────────────────────────────

def drop_profile_radius(u: float) -> float:
    """Smooth teardrop radius `r(u)` in meters along `u in [0, 1]` (nose to tail tip)."""
    uf = clamp(float(u), 0.0, 1.0)
    u_eq = DROP_HEAD_RADIUS / DROP_LENGTH  # 0.09375 (equator at X=-0.075)
    if uf <= u_eq:
        du = (u_eq - uf) / u_eq
        return DROP_HEAD_RADIUS * math.sqrt(max(0.0, 1.0 - du * du))
    s = (uf - u_eq) / (1.0 - u_eq)
    r_tip = 0.0014
    taper = math.exp(-3.85 * (s ** 1.45)) * (1.0 - 0.18 * s * s)
    return r_tip + (DROP_HEAD_RADIUS - r_tip) * taper


def bullet_pos_at(f: float) -> tuple[float, float, float]:
    """Bullet nose center along `+X` approaching head (`f=1` matches `f=1800`)."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if fi <= float(EV["bullet1_impact"]):
        x = lerp(-0.215, -0.108, (fi - 1.0) / float(EV["bullet1_impact"] - 1))
    elif fi <= 750.0:
        x = -0.108
    elif fi <= float(EV["bullet2_impact"]):
        x = lerp(-0.215, -0.108, (fi - 751.0) / float(EV["bullet2_impact"] - 751))
    elif fi < float(EV["loop_whip_start"]):
        x = -0.108
    else:
        u = (fi - float(EV["loop_whip_start"])) / float(TOTAL_FRAMES - EV["loop_whip_start"])
        x = lerp(-0.340, -0.215, smootherstep(0.0, 1.0, u))
    return (x, 0.0, DROP_CENTER[2])


def molten_drop_z_at(f: float) -> float:
    """Stage 2 molten globule Z (`0.30 -> 0.08 m`) with gravity in air + water drag."""
    fi = float(f)
    f_drip, f_plunge, f_rest = float(EV["molten_drip_start"]), float(EV["water_plunge"]), 540.0
    if fi <= f_drip:
        return MOLTEN_ROD_POS[2]
    if fi <= f_plunge:
        u = (fi - f_drip) / (f_plunge - f_drip)
        return lerp(MOLTEN_ROD_POS[2], WATER_SURFACE_Z, u * u)
    if fi <= f_rest:
        u = (fi - f_plunge) / (f_rest - f_plunge)
        return lerp(WATER_SURFACE_Z, 0.08, 1.0 - (1.0 - u) ** 2.2)
    return 0.08


def pliers_grip_at(f: float) -> float:
    """Steel Pliers jaw closure (`0.0` open -> `1.0` snapped at `EV['pliers_snap']`)."""
    fi = float(f)
    if 193.0 <= fi <= 300.0:
        u = clamp((fi - float(EV["pliers_tease_in"])) / 72.0, 0.0, 1.0)
        return 0.72 * smootherstep(0.0, 1.0, u)
    if 1051.0 <= fi <= 1200.0:
        f_snap = float(EV["pliers_snap"])
        if fi <= f_snap:
            u = clamp((fi - 1065.0) / (f_snap - 1065.0), 0.0, 1.0)
            return clamp(ease_anticipation_overshoot(u, anticipate=0.06, overshoot=0.0), 0.0, 1.0)
        return 1.0
    return 0.0


def crack_wave_x_at(f: float) -> float:
    """Mach-5 crack wavefront racing `-X` from tail (`+0.215`) to nose (`-0.105`)."""
    fi = float(f)
    f0, f1 = float(EV["crack_wave_start"]), float(EV["head_explode"])
    if fi <= f0:
        return DROP_TAIL_TIP_X
    if fi >= f1:
        return DROP_NOSE_X
    return lerp(DROP_TAIL_TIP_X, DROP_NOSE_X, ((fi - f0) / (f1 - f0)) ** 1.35)


def cutaway_factor_at(f: float) -> float:
    """Polariscope cutaway visibility (`1.0` during Beat 3 & 4A, `0.0` elsewhere)."""
    fi = float(f)
    if fi < 601.0 or fi > 1050.0:
        return 0.0
    if fi < float(EV["cutaway_open"]):
        return smoothstep(601.0, float(EV["cutaway_open"]), fi)
    if fi > 1035.0:
        return 1.0 - smoothstep(1035.0, 1050.0, fi)
    return 1.0


def _crack_wave_pos(f: float) -> tuple[float, float, float]:
    return (crack_wave_x_at(f), 0.0, DROP_CENTER[2])


# ── 9:16 Cinema Camera Choreography (180-deg Axis, Macro-DoF Safe, <1e-9 Loop)

def _pose_5a(fi: float) -> CameraPose:
    t = smootherstep(0.0, 1.0, clamp((fi - 1201.0) / 149.0, 0.0, 1.0))
    # Negative offset_side keeps `-X` travel strictly on the `-Y` audience hemisphere.
    return shot_bullet_ride(
        _crack_wave_pos, fi,
        offset_side=-0.68, offset_back=0.14, offset_z=0.10,
        lead_ahead=0.01, lens_mm=lerp(46.0, 42.0, t), fstop=7.1, roll_deg=lerp(0.0, -5.0, t),
    )


def _pose_6a(fi: float) -> CameraPose:
    return shot_worms_eye_rise(
        (0.02, 0.0, 0.08), (0.02, 0.0, 0.24), dist=0.92, az_deg=-10.0,
        z_start=0.06, z_end=0.22, lens_mm=36.0, fstop=6.3, u=clamp((fi - 1531.0) / 185.0, 0.0, 1.0),
    )


def camera_pose_at(f: float) -> CameraPose:
    """Canonical 6-tuple `(cam, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if fi <= 78.0:  # 1A: Macro Mute Test — crystal head & approaching bullet
        return shot_macro_push_in((-0.085, 0.0, 0.16), 0.68, 0.62, -14.0, 10.0, 46.0, 8.0, (fi - 1.0) / 77.0)
    if fi <= 192.0:  # 1B: Impact — bullet flattens & shatters on intact head
        return shot_cutaway_orbit((-0.085, 0.0, 0.16), 0.66, -18.0, 12.0, 9.0, 48.0, 7.1, (fi - 79.0) / 113.0)
    if fi <= 300.0:  # 1C: Whip-cut macro tease to tail tip & steel Pliers
        return shot_macro_push_in((0.185, 0.0, 0.16), 0.64, 0.56, 14.0, 11.0, 48.0, 8.0, (fi - 193.0) / 107.0)
    if fi <= 450.0:  # 2A: Stage 2 Blowtorch melting molten glass drip
        t = smootherstep(0.0, 1.0, (fi - 301.0) / 149.0)
        tgt = (lerp(39.96, 40.00, t), 0.0, lerp(0.285, 0.215, t))
        cam = (lerp(39.86, 40.08, t), lerp(-0.88, -0.82, t), lerp(0.38, 0.30, t))
        return (cam, tgt, 42.0, 6.3, math.dist(cam, tgt), 0.0)
    if fi <= 600.0:  # 2B: Stage 2 Underwater quench inside Lab Beaker
        return shot_cutaway_orbit((40.0, 0.0, 0.125), 0.72, -16.0, 18.0, 7.0, 46.0, 7.1, (fi - 451.0) / 149.0)
    if fi <= 750.0:  # 3A: Polariscope 100,000 PSI cyan/crimson cutaway
        return shot_cutaway_orbit((-0.055, 0.0, 0.16), 0.72, -18.0, 16.0, 12.0, 46.0, 7.1, (fi - 601.0) / 149.0)
    if fi <= 900.0:  # 3B: Slow-mo replay of sideways surface crack deflection
        return shot_macro_push_in((-0.085, 0.0, 0.16), 0.68, 0.60, -10.0, 8.0, 46.0, 8.0, (fi - 751.0) / 149.0)
    if fi <= 1050.0:  # 4A: Macro lateral slide down thin tail fuse
        t = smootherstep(0.0, 1.0, (fi - 901.0) / 149.0)
        tgt = (lerp(0.04, 0.185, t), 0.0, 0.16)
        cam = (lerp(0.01, 0.22, t), lerp(-0.62, -0.56, t), lerp(0.25, 0.23, t))
        return (cam, tgt, 48.0, 7.1, math.dist(cam, tgt), 0.0)
    if fi <= 1200.0:  # 4B: Steel Pliers clamp tail tip -> SNAP!
        return shot_macro_push_in((0.195, 0.0, 0.16), 0.64, 0.56, 12.0, 10.0, 48.0, 8.0, (fi - 1051.0) / 149.0)
    if fi <= 1350.0:  # 5A: Mach-5 crack wavefront ride along tail -> head
        return _pose_5a(fi)
    if fi <= 1530.0:  # 5B: Continuous pull-back CLIMAX head powder explosion
        p_end: CameraPose = ((-0.02, -0.96, 0.28), (-0.03, 0.0, 0.16), 38.0, 6.3,
                             math.dist((-0.02, -0.96, 0.28), (-0.03, 0.0, 0.16)), 0.0)
        return shot_whip_pan_loop(_pose_5a(1350.0), p_end, (fi - 1350.0) / 180.0)
    if fi <= 1716.0:  # 6A: Rising hero reveal of settled dust & intact drop
        return _pose_6a(fi)
    # 6B: Seamless C2 whip-pan loop back to exact Frame 1 (loop_err == 0.0)
    return shot_whip_pan_loop(_pose_6a(1716.0), camera_pose_at(1.0), (fi - 1716.0) / float(TOTAL_FRAMES - 1716))


# ── 8-Corner Framing & Macro-DoF Verification AABBs ─────────────────────────

def _aabb(c: tuple[float, float, float], hx: float, hy: float, hz: float) -> dict[str, Any]:
    return {"min": (c[0] - hx, c[1] - hy, c[2] - hz), "max": (c[0] + hx, c[1] + hy, c[2] + hz), "hero_pt": c}


def _aabb_2a(f: float) -> dict[str, Any]:
    return _aabb((40.0, 0.0, clamp(molten_drop_z_at(f), 0.19, 0.30)), 0.060, 0.035, 0.045)


def _aabb_4a(f: float) -> dict[str, Any]:
    t = smootherstep(0.0, 1.0, (float(f) - 901.0) / 149.0)
    return _aabb((lerp(0.04, 0.185, t), 0.0, 0.16), 0.035, 0.015, 0.018)


def _aabb_5a(f: float) -> dict[str, Any]:
    return _aabb((crack_wave_x_at(f), 0.0, 0.16), 0.035, 0.025, 0.028)


def _aabb_5b(f: float) -> dict[str, Any]:
    t = smootherstep(0.0, 1.0, (float(f) - 1350.0) / 180.0)
    return _aabb((lerp(-0.080, -0.035, t), 0.0, 0.16), lerp(0.035, 0.075, t), lerp(0.030, 0.045, t), lerp(0.030, 0.050, t))


SUBSHOT_AABBS: dict[str, Any] = {
    "1A": _aabb((-0.082, 0.0, 0.16), 0.035, 0.030, 0.030),
    "1B": _aabb((-0.085, 0.0, 0.16), 0.038, 0.030, 0.032),
    "1C": _aabb((0.185, 0.0, 0.16), 0.030, 0.020, 0.022),
    "2A": _aabb_2a,
    "2B": _aabb((40.0, 0.0, 0.125), 0.045, 0.035, 0.055),
    "3A": _aabb((-0.055, 0.0, 0.16), 0.055, 0.032, 0.032),
    "3B": _aabb((-0.085, 0.0, 0.16), 0.038, 0.030, 0.030),
    "4A": _aabb_4a,
    "4B": _aabb((0.195, 0.0, 0.16), 0.028, 0.020, 0.022),
    "5A": _aabb_5a,
    "5B": _aabb_5b,
    "6A": _aabb((0.02, 0.0, 0.16), 0.135, 0.035, 0.050),
    "6B": _aabb((-0.04, 0.0, 0.16), 0.040, 0.030, 0.030),
}
