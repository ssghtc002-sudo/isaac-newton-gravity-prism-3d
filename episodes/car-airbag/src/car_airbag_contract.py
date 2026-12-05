"""car_airbag_contract.py — Pure-Python SSOT (ZERO `bpy`, <= 310 lines) for `car-airbag` V5 (32.0s, 1920f)."""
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
from studio_camera_presets import (  # noqa: E402
    CameraPose,
    shot_cutaway_orbit,
    shot_macro_push_in,
    shot_whip_pan_loop,
)

FPS, TOTAL_FRAMES, DURATION_S, AUDIO_VERSION = 60, 1920, 32.0, "v2"
SENSOR_H_EFF_MM, SENSOR_W_EFF_MM = 36.0, 20.25

# Two isolated stages (+40m separation -> zero lighting/geometry cross-bleed)
STAGE1_ORIGIN = (0.0, 0.0, 0.0)
STAGE2_ORIGIN = (40.0, 0.0, 0.0)
WHEEL_HUB = (-0.38, -0.22, 1.04)
# Calibrated seated coordinates: pelvis centered on Volvo cushion, 5 cm clean headroom below roof rail!
DRIVER_POS = (-0.38, 0.21, 0.195)
DRIVER_EYE = (-0.38, 0.11, 1.185)
# Exact 9 & 3 o'clock wrist IK targets derived from 0.38m rim (+20-deg tilt) minus 0.065m wrist->knuckle offset
WRIST_GRIP_L = (-0.205, -0.175, 0.935)
WRIST_GRIP_R = (-0.555, -0.175, 0.935)
PRETENSIONER_POS = (-0.68, 0.34, 0.94)
BUMPER_MEMS = (-0.38, -1.98, 0.58)
CANISTER_ORIGIN = (40.0, 0.0, 1.00)
HERO_ORIGIN = WHEEL_HUB

ASSET_IDS: dict[str, str] = {
    "hdri_lab": "kloppenheim_06_puresky",
    "hdri_macro": "studio_small_09",
    "pbr_asphalt": "asphalt_pit_lane",
    "polyhaven_barrier": "concrete_road_barrier",
    "polyhaven_lamp": "street_lamp_01",
    "blendkit_sedan": "b501e06a-f9fa-47b3-a164-de6300c64ac9",
    "blendkit_wheel": "7a7fb30d-0de7-4f34-b20f-483ca9e2e742",
}

BEATS: dict[str, tuple[int, int]] = {
    "B1": (1, 330),
    "B2": (331, 588),
    "B3": (589, 900),
    "B4": (901, 1260),
    "B5": (1261, 1704),
    "B6": (1705, 1920),
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A_hook_macro": (1, 90),
    "1B_apillar_impact": (91, 210),
    "1C_sensor_dive": (211, 330),
    "2_canister_squib": (331, 588),
    "3_nitrogen_surge": (589, 900),
    "4A_cover_rupture": (901, 1014),
    "4B_200mph_blast": (1015, 1260),
    "5_vent_rewind_twist": (1261, 1704),
    "6A_payoff_exhale": (1705, 1848),
    "6B_loop_return": (1849, 1920),
}

HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({90, 210, 330, 588, 900, 1014, 1260, 1704})

EV: dict[str, int] = {
    "hook_seam_glow": 32,
    "bumper_impact": 100,
    "pretensioner_fire": 160,
    "mems_pulse_start": 216,
    "squib_spark": 455,
    "rehook_pellet_burn": 589,
    "nitrogen_surge": 660,
    "cover_rupture_start": 901,
    "bgm_silence_start": 1015,
    "climax_peak": 1033,
    "bgm_resume": 1035,
    "no_vent_hit": 1335,
    "rewind_flash": 1428,
    "vent_open": 1465,
    "pillow_cushion": 1575,
    "payoff_exhale": 1730,
    "subtitles_end": 1852,
}

SHAKE_WINDOWS = (
    ("impact", EV["bumper_impact"], 26, 0.0024, 0.30),
    ("pretensioner", EV["pretensioner_fire"], 14, 0.0014, 0.36),
    ("squib", EV["squib_spark"], 16, 0.0012, 0.38),
    ("blast", EV["climax_peak"], 34, 0.0032, 0.28),
    ("novent", EV["no_vent_hit"], 20, 0.0026, 0.30),
)

SCRIPT_BEATS: list[dict[str, Any]] = [
    {"id": "B1A", "t0": 0.00, "t1": 3.15, "rate": "+2%",
     "text": "You're sitting inches from a literal bomb right now."},
    {"id": "B1B", "t0": 3.30, "t1": 9.65, "rate": "+2%",
     "text": "The millisecond you crash, a tiny chip feels twenty Gs, and fires a live spark straight into your steering wheel."},
    {"id": "B3", "t0": 9.85, "t1": 14.95, "rate": "+3%",
     "text": "That spark detonates solid rocket fuel, blasting sixty liters of hot nitrogen gas in a fraction of a heartbeat."},
    {"id": "B4", "t0": 15.15, "t1": 20.90, "rate": "+3%",
     "text": "The airbag rips straight through the plastic cover at two hundred miles per hour, faster than your eyes can even blink."},
    {"id": "B5", "t0": 21.15, "t1": 28.25, "rate": "+1%",
     "text": "Wait, if that bag stayed full, it would shatter your face like concrete. So hidden rear vents instantly deflate it the exact millisecond your head arrives."},
    {"id": "B6", "t0": 28.45, "t1": 30.80, "rate": "-2%",
     "text": "And that's why, every single time you drive..."},
]


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(x)))


def lerp(a: float, b: float, u: float) -> float:
    t = clamp(u)
    return float(a) + (float(b) - float(a)) * t


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = clamp((float(x) - float(edge0)) / max(1e-6, float(edge1) - float(edge0)))
    return u * u * (3.0 - 2.0 * u)


def sim_ms_at(f: float) -> float:
    """Deterministic crash clock (`0.0 -> 65.0 ms`) for the 3D tabular millisecond odometer."""
    fi = float(f)
    if fi <= 100.0:
        return 0.0
    if fi <= 210.0:
        return lerp(0.0, 12.0, (fi - 100.0) / 110.0)
    if fi <= 330.0:
        return lerp(12.0, 15.0, (fi - 210.0) / 120.0)
    if fi <= 588.0:
        return lerp(15.0, 17.5, (fi - 330.0) / 258.0)
    if fi <= 900.0:
        return lerp(17.5, 24.5, (fi - 588.0) / 312.0)
    if fi <= 1260.0:
        return lerp(24.5, 32.0, (fi - 900.0) / 360.0)
    if fi <= 1410.0:
        return lerp(32.0, 52.0, (fi - 1260.0) / 150.0)
    if fi <= 1450.0:
        return lerp(52.0, 34.0, (fi - 1410.0) / 40.0)  # optical micro-rewind!
    if fi <= 1704.0:
        return lerp(34.0, 65.0, (fi - 1450.0) / 254.0)
    return 65.0


def airbag_inflation_at(f: float) -> float:
    """0.0 (folded) -> 0.34 (4A cover rupture) -> 1.0 (200 mph pillow) -> 0.44 (vent-cushioned deflate)."""
    fi = float(f)
    if fi < 925.0:
        return 0.0
    if fi < 1015.0:
        return lerp(0.02, 0.34, smoothstep(925.0, 1014.0, fi))
    if fi <= 1080.0:
        return lerp(0.34, 1.0, smoothstep(1015.0, 1068.0, fi))
    if fi <= 1410.0:
        return 1.0
    if fi <= 1450.0:
        return lerp(1.0, 0.92, (fi - 1410.0) / 40.0)
    if fi <= 1704.0:
        return lerp(0.96, 0.44, smoothstep(1465.0, 1675.0, fi))
    if fi <= 1848.0:
        return lerp(0.44, 0.24, smoothstep(1704.0, 1848.0, fi))
    return 0.0


def driver_head_offset_y_at(f: float) -> float:
    """Forward head throw along `-Y` (meters, negative = toward steering wheel)."""
    fi = float(f)
    if fi <= 100.0:
        return 0.0
    if fi <= 160.0:
        return lerp(0.0, -0.05, smoothstep(100.0, 160.0, fi))
    if fi <= 210.0:
        return lerp(-0.05, -0.015, smoothstep(160.0, 190.0, fi))
    if fi < 1261.0:
        return -0.02
    if fi <= 1410.0:
        hit = smoothstep(1261.0, 1334.0, fi)
        snap = smoothstep(1336.0, 1390.0, fi)
        return -0.02 - 0.105 * hit + 0.085 * snap
    if fi <= 1450.0:
        return lerp(-0.04, -0.02, (fi - 1410.0) / 40.0)
    if fi <= 1704.0:
        return lerp(-0.02, -0.135, smoothstep(1465.0, 1620.0, fi))
    return lerp(-0.11, -0.01, smoothstep(1705.0, 1830.0, fi))


def mems_pulse_pos_at(f: float) -> tuple[float, float, float]:
    """Blazing gold electrical pulse racing cleanly inside X-ray chassis rail & steering column to hub."""
    u = clamp((float(f) - 211.0) / 119.0)
    arc = math.sin(math.pi * u)
    return (
        lerp(BUMPER_MEMS[0], WHEEL_HUB[0], u) - 0.04 * arc,
        lerp(BUMPER_MEMS[1], WHEEL_HUB[1], u),
        lerp(BUMPER_MEMS[2], WHEEL_HUB[2], u) + 0.06 * arc,
    )


def camera_pose_at(f: float) -> CameraPose:
    """Canonical 6-tuple `(cam, tgt, lens_mm, fstop, focus_dist, roll_deg)` with `<1e-9` loop."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))

    # 1A (1..90): Symmetrical centered steering-wheel hub & leather rim macro with glowing tear-seam
    if fi <= 90.0:
        u = (fi - 1.0) / 89.0
        return shot_macro_push_in(WHEEL_HUB, 0.56, 0.46, 180.0, 12.0, 56.0, 8.0, u)

    # 1B (91..210): Unobstructed IIHS open-door cutaway cockpit POV (perfect seated headroom & 9&3 grip)
    if fi <= 210.0:
        u = (fi - 91.0) / 119.0
        cam = (-1.20 + 0.06 * u, -0.42 + 0.08 * u, 1.15 - 0.02 * u)
        tgt = (-0.38, 0.03, 1.07)
        return (cam, tgt, lerp(25.0, 28.0, u), 6.3, math.dist(cam, tgt), lerp(-2.5, 4.0, smoothstep(100.0, 155.0, fi)))

    # 1C (211..330): Exterior front-3/4 translucent Fresnel X-Ray hood + blazing gold MEMS signal dive
    if fi <= 330.0:
        u = (fi - 211.0) / 119.0
        tgt = mems_pulse_pos_at(fi)
        cam = (tgt[0] - lerp(1.16, 0.78, u), tgt[1] - lerp(0.90, 0.62, u), tgt[2] + lerp(0.42, 0.24, u))
        return (cam, tgt, lerp(30.0, 44.0, u), 6.3, math.dist(cam, tgt), 0.0)

    # 2 (331..588): Stage 2 Macro Cutaway of steel inflator canister + electric squib spark
    if fi <= 588.0:
        u = (fi - 331.0) / 257.0
        return shot_cutaway_orbit(CANISTER_ORIGIN, lerp(0.46, 0.36, u), -28.0, 22.0, 22.0, 66.0, 11.0, u)

    # 3 (589..900): Stage 2 Propellant pellet eruption + electric-cyan N2 gas jet surge upward
    if fi <= 900.0:
        u = (fi - 589.0) / 311.0
        tgt = (CANISTER_ORIGIN[0], CANISTER_ORIGIN[1], CANISTER_ORIGIN[2] + 0.05 * u)
        return shot_cutaway_orbit(tgt, lerp(0.44, 0.56, u), 24.0, -30.0, 16.0, 56.0, 9.0, u)

    # 4A (901..1014): 10,000 FPS Macro Horn-Cover Rupture (flaps bulge & rip open as nylon erupts!)
    if fi <= 1014.0:
        u = (fi - 901.0) / 113.0
        tgt = (WHEEL_HUB[0], WHEEL_HUB[1] + lerp(0.02, 0.05, u), WHEEL_HUB[2] + 0.005)
        cam = (WHEEL_HUB[0] - lerp(0.28, 0.34, u), WHEEL_HUB[1] + lerp(0.24, 0.28, u), WHEEL_HUB[2] + lerp(0.07, 0.04, u))
        return (cam, tgt, lerp(48.0, 42.0, u), 7.1, math.dist(cam, tgt), lerp(-2.0, -5.0, u))

    # 4B (1015..1260): 200 mph Rupture Climax (full rugged driver head + reactive hands + exploding airbag)
    if fi <= 1260.0:
        u = (fi - 1015.0) / 245.0
        cam = (lerp(-1.46, -1.40, u), lerp(0.00, 0.06, u), lerp(1.13, 1.15, u))
        tgt = (-0.38, 0.02, 1.07)
        return (cam, tgt, lerp(28.0, 31.0, u), 9.0, math.dist(cam, tgt), lerp(0.0, -3.0, u))

    # 5 (1261..1704): Late Twist — Sealed concrete hit -> optical rewind -> Rear-vent pillow deflation!
    if fi <= 1704.0:
        u = (fi - 1261.0) / 443.0
        cam = (lerp(-1.46, -1.44, u), lerp(0.10, -0.34, u), lerp(1.15, 1.13, u))
        tgt = (-0.38, lerp(0.04, -0.02, u), 1.07)
        return (cam, tgt, lerp(31.0, 34.0, u), 11.0, math.dist(cam, tgt), 0.0)

    # 6A (1705..1848): Calm safe exhale inside open-cutaway cockpit (full driver face + slumped pillow)
    if fi <= 1848.0:
        u = (fi - 1705.0) / 143.0
        cam = (lerp(-1.34, -1.16, u), lerp(-0.14, -0.38, u), lerp(1.16, 1.13, u))
        tgt = (-0.38, lerp(0.06, -0.04, u), lerp(1.12, 1.06, u))
        return (cam, tgt, lerp(29.0, 36.0, u), 9.0, math.dist(cam, tgt), 0.0)

    # 6B (1849..1920): Smooth whip-pan match-cut returning with <1e-9 exact closure onto f=1.0
    return shot_whip_pan_loop(camera_pose_at(1848.0), camera_pose_at(1.0), (fi - 1848.0) / 72.0)


def _box(c: tuple[float, float, float], r: float, depth_span: float | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"min": (c[0] - r, c[1] - r, c[2] - r), "max": (c[0] + r, c[1] + r, c[2] + r), "hero_pt": c}
    if depth_span is not None:
        out["depth_span_m"] = depth_span
    return out


SUBSHOT_AABBS: dict[str, Any] = {
    "1A_hook_macro": _box(WHEEL_HUB, 0.025, depth_span=0.016),
    "1B_apillar_impact": _box((-0.38, 0.06, 1.08), 0.14),
    "1C_sensor_dive": lambda f: _box(mems_pulse_pos_at(f), 0.10),
    "2_canister_squib": _box(CANISTER_ORIGIN, 0.024, depth_span=0.015),
    "3_nitrogen_surge": _box((40.0, 0.0, 1.03), 0.036, depth_span=0.022),
    "4A_cover_rupture": _box((WHEEL_HUB[0], WHEEL_HUB[1] + 0.03, WHEEL_HUB[2]), 0.032, depth_span=0.022),
    "4B_200mph_blast": _box((-0.38, 0.02, 1.07), 0.16),
    "5_vent_rewind_twist": _box((-0.38, 0.02, 1.07), 0.12),
    "6A_payoff_exhale": lambda f: _box(camera_pose_at(f)[1], 0.12, depth_span=0.05),
    "6B_loop_return": lambda f: _box(camera_pose_at(f)[1], 0.014, depth_span=0.014),
}
