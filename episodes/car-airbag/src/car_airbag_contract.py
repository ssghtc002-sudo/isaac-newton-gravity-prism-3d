"""car_airbag_contract.py — Pure-Python SSOT (ZERO `bpy`, <= 260 lines) for `car-airbag`."""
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

FPS, TOTAL_FRAMES, DURATION_S, AUDIO_VERSION = 60, 1800, 30.0, "v1"
SENSOR_H_EFF_MM, SENSOR_W_EFF_MM = 36.0, 20.25

# Two isolated stages (+40m separation -> zero lighting/geometry cross-bleed)
STAGE1_ORIGIN = (0.0, 0.0, 0.0)
STAGE2_ORIGIN = (40.0, 0.0, 0.0)
WHEEL_HUB = (-0.38, -0.22, 1.04)
DRIVER_POS = (-0.38, 0.21, 0.24)
DRIVER_EYE = (-0.38, 0.11, 1.23)
PRETENSIONER_POS = (-0.68, 0.34, 0.98)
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
    "B1": (1, 300),
    "B2": (301, 570),
    "B3": (571, 870),
    "B4": (871, 1230),
    "B5": (1231, 1620),
    "B6": (1621, 1800),
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A_hook_macro": (1, 78),
    "1B_apillar_impact": (79, 192),
    "1C_sensor_dive": (193, 300),
    "2_canister_squib": (301, 570),
    "3_nitrogen_surge": (571, 870),
    "4A_cover_rupture": (871, 975),
    "4B_200mph_blast": (976, 1230),
    "5_vent_rewind_twist": (1231, 1620),
    "6A_payoff_exhale": (1621, 1735),
    "6B_loop_return": (1736, 1800),
}

HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({78, 192, 300, 570, 870, 975, 1230, 1620})

EV: dict[str, int] = {
    "hook_seam_glow": 28,
    "bumper_impact": 85,
    "pretensioner_fire": 145,
    "mems_pulse_start": 198,
    "squib_spark": 440,
    "rehook_pellet_burn": 571,
    "nitrogen_surge": 640,
    "cover_rupture_start": 871,
    "bgm_silence_start": 976,
    "climax_peak": 994,
    "bgm_resume": 996,
    "no_vent_hit": 1300,
    "rewind_flash": 1380,
    "vent_open": 1415,
    "pillow_cushion": 1510,
    "payoff_exhale": 1640,
    "subtitles_end": 1740,
}

SHAKE_WINDOWS = (
    ("impact", EV["bumper_impact"], 26, 0.0024, 0.30),
    ("pretensioner", EV["pretensioner_fire"], 14, 0.0014, 0.36),
    ("squib", EV["squib_spark"], 16, 0.0012, 0.38),
    ("blast", EV["climax_peak"], 34, 0.0032, 0.28),
    ("novent", EV["no_vent_hit"], 20, 0.0026, 0.30),
)

SCRIPT_BEATS: list[dict[str, Any]] = [
    {"id": "B1A", "t0": 0.00, "t1": 3.00, "rate": "+1%",
     "text": "Your steering wheel hides a live explosive."},
    {"id": "B1B", "t0": 3.15, "t1": 9.10, "rate": "+1%",
     "text": "It has thirty milliseconds to save you. At impact, a chip feels twenty Gs and fires a spark."},
    {"id": "B3", "t0": 9.30, "t1": 14.30, "rate": "+2%",
     "text": "That spark ignites rocket-fuel pellets, flooding sixty liters of nitrogen gas in a single heartbeat."},
    {"id": "B4", "t0": 14.50, "t1": 20.25, "rate": "+3%",
     "text": "The bag rips through the cover at two hundred miles per hour, faster than you can blink."},
    {"id": "B5", "t0": 20.50, "t1": 26.85, "rate": "-1%",
     "text": "But here's the twist: a sealed bag would hit like concrete. So hidden rear vents deflate it before your head arrives."},
    {"id": "B6", "t0": 27.05, "t1": 28.95, "rate": "-3%",
     "text": "Without that split-second blast..."},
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
    if fi <= 85.0:
        return 0.0
    if fi <= 192.0:
        return lerp(0.0, 12.0, (fi - 85.0) / 107.0)
    if fi <= 300.0:
        return lerp(12.0, 15.0, (fi - 192.0) / 108.0)
    if fi <= 570.0:
        return lerp(15.0, 17.5, (fi - 300.0) / 270.0)
    if fi <= 870.0:
        return lerp(17.5, 24.5, (fi - 570.0) / 300.0)
    if fi <= 1230.0:
        return lerp(24.5, 32.0, (fi - 870.0) / 360.0)
    if fi <= 1365.0:
        return lerp(32.0, 52.0, (fi - 1230.0) / 135.0)
    if fi <= 1400.0:
        return lerp(52.0, 34.0, (fi - 1365.0) / 35.0)  # micro-rewind!
    if fi <= 1620.0:
        return lerp(34.0, 65.0, (fi - 1400.0) / 220.0)
    return 65.0


def airbag_inflation_at(f: float) -> float:
    """0.0 (folded in hub) -> 0.28 (4A cover rupture bulge) -> 1.0 (200 mph pillow) -> 0.42 (vent deflate)."""
    fi = float(f)
    if fi < 895.0:
        return 0.0
    if fi < 976.0:
        return lerp(0.02, 0.34, smoothstep(895.0, 975.0, fi))  # 4A macro horn-cover rupture!
    if fi <= 1045.0:
        return lerp(0.34, 1.0, smoothstep(976.0, 1028.0, fi))
    if fi <= 1365.0:
        return 1.0  # Beat 4B peak + Beat 5A sealed brick-wall demo
    if fi <= 1400.0:
        return lerp(1.0, 0.92, (fi - 1365.0) / 35.0)
    if fi <= 1620.0:
        return lerp(0.96, 0.46, smoothstep(1415.0, 1595.0, fi))  # real rear-vent cushion deflate
    if fi <= 1735.0:
        return lerp(0.46, 0.25, smoothstep(1620.0, 1735.0, fi))
    return 0.0


def driver_head_offset_y_at(f: float) -> float:
    """Forward head throw along `-Y` (meters, negative = toward steering wheel)."""
    fi = float(f)
    if fi <= 85.0:
        return 0.0
    if fi <= 145.0:
        return lerp(0.0, -0.05, smoothstep(85.0, 145.0, fi))
    if fi <= 192.0:
        return lerp(-0.05, -0.015, smoothstep(145.0, 175.0, fi))  # pretensioner yanks back!
    if fi < 1231.0:
        return -0.03
    if fi <= 1365.0:
        # Sealed rock-hard bag: forehead slams rigid front face at f=1300 (-0.11m) then snaps sharply back!
        hit = smoothstep(1231.0, 1299.0, fi)
        snap = smoothstep(1301.0, 1348.0, fi)
        return -0.02 - 0.105 * hit + 0.085 * snap
    if fi <= 1400.0:
        return lerp(-0.04, -0.02, (fi - 1365.0) / 35.0)
    if fi <= 1620.0:
        # Real vented bag: head sinks softly forward into deflating cushion (-0.13m), zero whiplash rebound
        return lerp(-0.02, -0.135, smoothstep(1410.0, 1555.0, fi))
    return lerp(-0.11, -0.01, smoothstep(1621.0, 1720.0, fi))


def mems_pulse_pos_at(f: float) -> tuple[float, float, float]:
    """Blazing gold electrical pulse racing cleanly inside X-ray frame rail & steering column to wheel hub."""
    u = clamp((float(f) - 193.0) / 107.0)
    arc = math.sin(math.pi * u)
    return (
        lerp(BUMPER_MEMS[0], WHEEL_HUB[0], u) - 0.04 * arc,
        lerp(BUMPER_MEMS[1], WHEEL_HUB[1], u),
        lerp(BUMPER_MEMS[2], WHEEL_HUB[2], u) + 0.06 * arc,
    )


def camera_pose_at(f: float) -> CameraPose:
    """Canonical 6-tuple `(cam, tgt, lens_mm, fstop, focus_dist, roll_deg)` with `<1e-9` loop."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))

    # 1A (1..78): Steering-wheel hub & leather rim macro with glowing scored tear-seam
    if fi <= 78.0:
        u = (fi - 1.0) / 77.0
        return shot_macro_push_in(WHEEL_HUB, 0.56, 0.46, 168.0, 12.0, 56.0, 8.0, u)

    # 1B (79..192): Unobstructed IIHS open-door cutaway cockpit POV (driver seated forward + wheel + dash)
    if fi <= 192.0:
        u = (fi - 79.0) / 113.0
        cam = (-1.18 + 0.06 * u, -0.42 + 0.08 * u, 1.19 - 0.02 * u)
        tgt = (-0.38, 0.04, 1.11)
        return (cam, tgt, lerp(25.0, 28.0, u), 5.6, math.dist(cam, tgt), lerp(-2.5, 4.0, smoothstep(85.0, 140.0, fi)))

    # 1C (193..300): Exterior front-3/4 X-ray hood cutaway + MEMS signal dive inside frame rail to wheel
    if fi <= 300.0:
        u = (fi - 193.0) / 107.0
        tgt = mems_pulse_pos_at(fi)
        cam = (tgt[0] - lerp(1.18, 0.78, u), tgt[1] - lerp(0.92, 0.62, u), tgt[2] + lerp(0.42, 0.24, u))
        return (cam, tgt, lerp(30.0, 44.0, u), 6.3, math.dist(cam, tgt), 0.0)

    # 2 (301..570): Stage 2 Macro Cutaway of steel inflator canister + electric squib spark
    if fi <= 570.0:
        u = (fi - 301.0) / 269.0
        return shot_cutaway_orbit(CANISTER_ORIGIN, lerp(0.46, 0.36, u), -28.0, 22.0, 22.0, 66.0, 11.0, u)

    # 3 (571..870): Stage 2 Propellant pellet eruption + cyan N2 gas jet surge upward
    if fi <= 870.0:
        u = (fi - 571.0) / 299.0
        tgt = (CANISTER_ORIGIN[0], CANISTER_ORIGIN[1], CANISTER_ORIGIN[2] + 0.05 * u)
        return shot_cutaway_orbit(tgt, lerp(0.44, 0.56, u), 24.0, -30.0, 16.0, 56.0, 9.0, u)

    # 4A (871..975): 10,000 FPS Macro Horn-Cover Rupture (flaps bulge & rip open as nylon bag erupts!)
    if fi <= 975.0:
        u = (fi - 871.0) / 104.0
        tgt = (WHEEL_HUB[0], WHEEL_HUB[1] + lerp(0.02, 0.05, u), WHEEL_HUB[2] + 0.005)
        cam = (WHEEL_HUB[0] - lerp(0.28, 0.34, u), WHEEL_HUB[1] + lerp(0.24, 0.28, u), WHEEL_HUB[2] + lerp(0.07, 0.04, u))
        return (cam, tgt, lerp(48.0, 42.0, u), 7.1, math.dist(cam, tgt), lerp(-2.0, -5.0, u))

    # 4B (976..1230): 200 mph Rupture Climax (full driver head + reactive hands + exploding airbag centered!)
    if fi <= 1230.0:
        u = (fi - 976.0) / 254.0
        cam = (lerp(-1.46, -1.40, u), lerp(0.00, 0.06, u), lerp(1.16, 1.18, u))
        tgt = (-0.38, 0.02, 1.10)
        return (cam, tgt, lerp(28.0, 31.0, u), 9.0, math.dist(cam, tgt), lerp(0.0, -3.0, u))

    # 5 (1231..1620): Late Twist — No-vent concrete hit -> optical rewind -> Rear-vent pillow deflation!
    if fi <= 1620.0:
        u = (fi - 1231.0) / 389.0
        cam = (lerp(-1.46, -1.44, u), lerp(0.10, -0.34, u), lerp(1.18, 1.16, u))
        tgt = (-0.38, lerp(0.04, -0.02, u), 1.10)
        return (cam, tgt, lerp(31.0, 34.0, u), 11.0, math.dist(cam, tgt), 0.0)

    # 6A (1621..1735): Calm safe exhale inside open-cutaway cockpit (full driver face + slumped pillow!)
    if fi <= 1735.0:
        u = (fi - 1621.0) / 114.0
        cam = (lerp(-1.34, -1.16, u), lerp(-0.14, -0.38, u), lerp(1.19, 1.16, u))
        tgt = (-0.38, lerp(0.06, -0.04, u), lerp(1.15, 1.07, u))
        return (cam, tgt, lerp(29.0, 36.0, u), 9.0, math.dist(cam, tgt), 0.0)

    # 6B (1736..1800): Smooth whip-pan match-cut returning with <1e-9 exact closure onto f=1.0
    return shot_whip_pan_loop(camera_pose_at(1735.0), camera_pose_at(1.0), (fi - 1735.0) / 65.0)


def _box(c: tuple[float, float, float], r: float, depth_span: float | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"min": (c[0] - r, c[1] - r, c[2] - r), "max": (c[0] + r, c[1] + r, c[2] + r), "hero_pt": c}
    if depth_span is not None:
        out["depth_span_m"] = depth_span
    return out


SUBSHOT_AABBS: dict[str, Any] = {
    "1A_hook_macro": _box(WHEEL_HUB, 0.025, depth_span=0.016),
    "1B_apillar_impact": _box((-0.38, 0.08, 1.13), 0.15),
    "1C_sensor_dive": lambda f: _box(mems_pulse_pos_at(f), 0.10),
    "2_canister_squib": _box(CANISTER_ORIGIN, 0.024, depth_span=0.015),
    "3_nitrogen_surge": _box((40.0, 0.0, 1.03), 0.036, depth_span=0.022),
    "4A_cover_rupture": _box((WHEEL_HUB[0], WHEEL_HUB[1] + 0.03, WHEEL_HUB[2]), 0.032, depth_span=0.022),
    "4B_200mph_blast": _box((-0.38, 0.02, 1.10), 0.16),
    "5_vent_rewind_twist": _box((-0.38, 0.02, 1.10), 0.12),
    "6A_payoff_exhale": lambda f: _box(camera_pose_at(f)[1], 0.12, depth_span=0.05),
    "6B_loop_return": lambda f: _box(camera_pose_at(f)[1], 0.014, depth_span=0.014),
}
