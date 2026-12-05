"""car_airbag_contract.py — Single-Scene Continuous 3D Crash SSOT (ZERO `bpy`, <= 300 lines, 27.0s / 1620f)."""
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
from studio_camera_presets import CameraPose  # noqa: E402

FPS, TOTAL_FRAMES, DURATION_S, AUDIO_VERSION = 60, 1620, 27.0, "v3"
SENSOR_H_EFF_MM, SENSOR_W_EFF_MM = 36.0, 20.25

# ONE SINGLE CONTINUOUS 3D WORLD (ZERO Stage 2 black-void teleport!)
STAGE1_ORIGIN = (0.0, 0.0, 0.0)
STAGE2_ORIGIN = (0.0, 0.0, 0.0)  # Unified into the real car steering wheel hub!
WHEEL_HUB = (-0.38, -0.22, 1.04)
CANISTER_ORIGIN = (-0.38, -0.24, 1.04)  # Literally INSIDE the real steering wheel hub!
DRIVER_POS = (-0.38, 0.21, 0.195)
DRIVER_EYE = (-0.38, 0.11, 1.185)
WRIST_GRIP_L = (-0.205, -0.175, 0.935)
WRIST_GRIP_R = (-0.555, -0.175, 0.935)
PRETENSIONER_POS = (-0.68, 0.34, 0.94)
BUMPER_MEMS = (-0.38, -1.98, 0.58)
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
    "B1": (1, 180),      # 0.0–3.0s: 60 km/h car slams concrete wall -> 10,000 fps freeze!
    "B2": (181, 510),    # 3.0–8.5s: In-place Fresnel X-Ray hood + gold MEMS signal up column
    "B3": (511, 930),    # 8.5–15.5s: Camera dives INSIDE actual steering hub (squib -> pellets -> N2)
    "B4": (931, 1290),   # 15.5–21.5s: Pull-out -> 200 mph H-pattern cover rip & cushion catch
    "B5": (1291, 1620),  # 21.5–27.0s: Rear vents open -> N2 plumes -> safe exhale & Goyal S Mo lab
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1_crash_impact": (1, 180),
    "2_xray_mems_dive": (181, 510),
    "3_hub_internal_blast": (511, 930),
    "4_200mph_rupture": (931, 1290),
    "5_rear_vent_payoff": (1291, 1620),
}

# Smooth unbroken continuous camera flow (ZERO jarring teleports!)
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset()

EV: dict[str, int] = {
    "hook_seam_glow": 24,
    "bumper_impact": 120,
    "pretensioner_fire": 145,
    "mems_pulse_start": 190,
    "squib_spark": 570,
    "rehook_pellet_burn": 630,
    "nitrogen_surge": 720,
    "cover_rupture_start": 905,
    "bgm_silence_start": 912,
    "climax_peak": 932,
    "bgm_resume": 934,
    "no_vent_hit": 1150,
    "rewind_flash": 1280,
    "vent_open": 1320,
    "pillow_cushion": 1400,
    "payoff_exhale": 1470,
    "subtitles_end": 1560,  # 26.00s (clean 1.0s silent breath at end)
}

SHAKE_WINDOWS = (
    ("impact", EV["bumper_impact"], 32, 0.0032, 0.28),
    ("squib", EV["squib_spark"], 14, 0.0012, 0.36),
    ("blast", EV["climax_peak"], 34, 0.0034, 0.26),
)

SCRIPT_BEATS: list[dict[str, Any]] = [
    {"id": "B1", "t0": 0.00, "t1": 3.00, "rate": "+2%",
     "text": "The exact millisecond your car slams a wall, time freezes."},
    {"id": "B2", "t0": 3.15, "t1": 8.40, "rate": "+2%",
     "text": "Inside the crushed bumper, a tiny chip feels twenty Gs and shoots an electric pulse straight up your steering column."},
    {"id": "B3", "t0": 8.60, "t1": 15.10, "rate": "+2%",
     "text": "Right inside your steering wheel, that spark detonates solid rocket fuel, flooding sixty liters of hot nitrogen gas in a fraction of a heartbeat."},
    {"id": "B4", "t0": 15.35, "t1": 21.30, "rate": "+3%",
     "text": "The airbag rips straight through the plastic cover at two hundred miles per hour, catching your head before it hits the wheel."},
    {"id": "B5", "t0": 21.55, "t1": 25.90, "rate": "-1%",
     "text": "Then hidden rear vents instantly deflate it, turning a concrete hit into a soft pillow."},
]


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(x)))


def lerp(a: float, b: float, u: float) -> float:
    t = clamp(u)
    return float(a) + (float(b) - float(a)) * t


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = clamp((float(x) - float(edge0)) / max(1e-6, float(edge1) - float(edge0)))
    return u * u * (3.0 - 2.0 * u)


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], u: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))


def car_offset_y_at(f: float) -> float:
    """Real car motion: races from +4.80m (f=1) -> slams concrete wall at 0.0m (f=120) -> frozen in bullet-time."""
    fi = float(f)
    if fi <= 120.0:
        u = (fi - 1.0) / 119.0
        return lerp(4.80, 0.0, u)
    if fi <= 155.0:
        return lerp(0.0, -0.025, smoothstep(120.0, 140.0, fi))
    return -0.025


def car_pitch_rad_at(f: float) -> float:
    """Subtle nose-dive pitch on concrete wall impact (f=120..165)."""
    fi = float(f)
    if fi <= 120.0:
        return 0.0
    if fi <= 165.0:
        return lerp(0.0, 0.018, smoothstep(120.0, 145.0, fi))
    return 0.014


def sim_ms_at(f: float) -> float:
    """Deterministic crash clock (`0.0 -> 65.0 ms`) for the 3D dashboard odometer."""
    fi = float(f)
    if fi <= 120.0:
        return 0.0
    if fi <= 510.0:
        return lerp(0.0, 12.0, (fi - 120.0) / 390.0)
    if fi <= 930.0:
        return lerp(12.0, 24.0, (fi - 510.0) / 420.0)
    if fi <= 1290.0:
        return lerp(24.0, 38.0, (fi - 930.0) / 360.0)
    return lerp(38.0, 65.0, (fi - 1290.0) / 330.0)


def airbag_inflation_at(f: float) -> float:
    """0.0 (folded inside hub) -> 0.30 (cover rip f=905..930) -> 1.0 (200 mph blast) -> 0.38 (vent deflate)."""
    fi = float(f)
    if fi < 905.0:
        return 0.0
    if fi <= 930.0:
        return lerp(0.02, 0.30, smoothstep(905.0, 930.0, fi))
    if fi <= 995.0:
        return lerp(0.30, 1.0, smoothstep(931.0, 988.0, fi))
    if fi <= 1320.0:
        return 1.0
    return lerp(1.0, 0.36, smoothstep(1320.0, 1560.0, fi))


def driver_head_offset_y_at(f: float) -> float:
    """Natural kinetic-chain forward head throw along `-Y` into the inflated cushion."""
    fi = float(f)
    if fi <= 120.0:
        return 0.0
    if fi <= 165.0:
        return lerp(0.0, -0.045, smoothstep(120.0, 145.0, fi)) + 0.020 * smoothstep(145.0, 165.0, fi)
    if fi <= 930.0:
        return -0.025  # Bullet-time freeze!
    if fi <= 1320.0:
        return lerp(-0.025, -0.115, smoothstep(960.0, 1240.0, fi))  # Head glides into inflated pillow
    if fi <= 1460.0:
        return lerp(-0.115, -0.135, smoothstep(1320.0, 1420.0, fi))  # Soft sink as rear vents deflate
    return lerp(-0.135, -0.015, smoothstep(1460.0, 1590.0, fi))      # Safe relief return to headrest


def mems_pulse_pos_at(f: float) -> tuple[float, float, float]:
    """Blazing gold electrical pulse racing inside X-ray hood & steering column from bumper to hub."""
    u = clamp((float(f) - 190.0) / 315.0)
    arc = math.sin(math.pi * u)
    return (
        lerp(BUMPER_MEMS[0], WHEEL_HUB[0], u) - 0.03 * arc,
        lerp(BUMPER_MEMS[1], WHEEL_HUB[1], u) + car_offset_y_at(f),
        lerp(BUMPER_MEMS[2], WHEEL_HUB[2], u) + 0.05 * arc,
    )


def camera_pose_at(f: float) -> CameraPose:
    """ONE UNBROKEN continuous camera path (0s -> 27s): crash -> X-Ray column -> inside hub -> pull-out -> vents."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    cy = car_offset_y_at(fi)

    # Waypoints in car-relative/world space for buttery C1-smooth continuous camera motion!
    # 1. Crash impact tracking (1..180): low front-3/4 beside speeding car slamming barrier
    if fi <= 180.0:
        u = smoothstep(1.0, 180.0, fi)
        cam = (lerp(-2.35, -1.72, u), cy + lerp(-1.45, -2.55, u), lerp(0.92, 0.98, u))
        tgt = (-0.25, cy + lerp(-1.55, -1.92, u), lerp(0.72, 0.64, u))
        return (cam, tgt, lerp(30.0, 36.0, u), 5.6, math.dist(cam, tgt), lerp(-2.0, 3.0, smoothstep(115.0, 150.0, fi)))

    # 2. Seamless X-Ray glide (181..510): follow gold MEMS pulse from bumper straight up X-ray steering column!
    if fi <= 510.0:
        u = smoothstep(181.0, 510.0, fi)
        p = mems_pulse_pos_at(fi)
        c0, t0 = (-1.72, cy - 2.55, 0.98), (-0.25, cy - 1.92, 0.64)
        c1, t1 = (-0.72, cy + 0.14, 1.12), (WHEEL_HUB[0], cy + WHEEL_HUB[1], WHEEL_HUB[2])
        cam = lerp3(c0, c1, u)
        tgt = lerp3(t0, p, smoothstep(181.0, 260.0, fi)) if fi < 430.0 else lerp3(p, t1, smoothstep(430.0, 510.0, fi))
        return (cam, tgt, lerp(36.0, 50.0, u), 7.1, math.dist(cam, tgt), lerp(3.0, 0.0, u))

    # 3. Inside ACTUAL Steering Wheel Hub (511..930): macro orbit right inside the X-ray wheel hub!
    if fi <= 930.0:
        u = smoothstep(511.0, 930.0, fi)
        hub = (WHEEL_HUB[0], cy + WHEEL_HUB[1] - 0.02, WHEEL_HUB[2])
        ang = lerp(math.radians(-42.0), math.radians(-18.0), u)
        rad = lerp(0.46, 0.36, smoothstep(511.0, 720.0, fi)) + 0.10 * smoothstep(840.0, 930.0, fi)
        cam = (hub[0] + rad * math.sin(ang), hub[1] + rad * math.cos(ang), hub[2] + lerp(0.08, 0.05, u))
        return (cam, hub, lerp(50.0, 52.0, smoothstep(511.0, 760.0, fi)), 11.0, math.dist(cam, hub), 0.0)

    # 4. Pull-Out -> 200 mph Cover Rip & Cushion Catch (931..1290): reverse glide to side-3/4 cockpit profile
    if fi <= 1290.0:
        u = smoothstep(931.0, 1050.0, fi)
        u2 = smoothstep(1050.0, 1290.0, fi)
        c_hub = (WHEEL_HUB[0] + 0.46 * math.sin(math.radians(-18.0)), cy + WHEEL_HUB[1] - 0.02 + 0.46 * math.cos(math.radians(-18.0)), WHEEL_HUB[2] + 0.05)
        c_mid = (-1.44, cy + 0.04, 1.13)
        c_end = (-1.46, cy - 0.18, 1.14)
        cam = lerp3(c_hub, c_mid, u) if fi <= 1050.0 else lerp3(c_mid, c_end, u2)
        tgt = (-0.38, cy + lerp(-0.24, 0.02, u), lerp(1.04, 1.08, u))
        return (cam, tgt, lerp(52.0, 30.0, u), 11.0, math.dist(cam, tgt), lerp(0.0, -2.5, u) * (1.0 - u2))

    # 5. Rear-Vent Orbit & Safe Exhale Payoff (1291..1560) -> smooth loop return (1561..1620)
    if fi <= 1560.0:
        u = smoothstep(1291.0, 1560.0, fi)
        cam = (lerp(-1.46, -1.68, u), cy + lerp(-0.18, -0.58, u), lerp(1.14, 1.22, u))
        tgt = (-0.38, cy + lerp(0.02, -0.06, u), lerp(1.08, 1.09, u))
        return (cam, tgt, lerp(30.0, 28.0, u), 9.0, math.dist(cam, tgt), 0.0)
    from studio_camera_presets import shot_whip_pan_loop
    return shot_whip_pan_loop(camera_pose_at(1560.0), camera_pose_at(1.0), (fi - 1560.0) / 60.0)


def _box(c: tuple[float, float, float], r: float, depth_span: float | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"min": (c[0] - r, c[1] - r, c[2] - r), "max": (c[0] + r, c[1] + r, c[2] + r), "hero_pt": c}
    if depth_span is not None:
        out["depth_span_m"] = depth_span
    return out


SUBSHOT_AABBS: dict[str, Any] = {
    "1_crash_impact": lambda f: _box(camera_pose_at(f)[1], 0.16),
    "2_xray_mems_dive": lambda f: _box(camera_pose_at(f)[1], 0.04, depth_span=0.02),
    "3_hub_internal_blast": lambda f: _box(camera_pose_at(f)[1], 0.025, depth_span=0.016),
    "4_200mph_rupture": lambda f: _box(camera_pose_at(f)[1], lerp(0.028, 0.14, smoothstep(931.0, 1050.0, f)), depth_span=0.022),
    "5_rear_vent_payoff": lambda f: _box(camera_pose_at(f)[1], 0.12 if f <= 1560 else 0.02, depth_span=0.02),
}
