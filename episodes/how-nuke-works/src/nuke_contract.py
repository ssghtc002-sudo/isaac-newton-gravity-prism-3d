"""nuke_contract.py — Pure-Python SSOT (ZERO `bpy`) for `how-nuke-works` (35.0s @ 60fps, 2100f)."""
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
        if (p / "studio_animation.py").is_file() and str(p) not in sys.path:
            sys.path.insert(0, str(p))

_ensure_studio_src()
from studio_animation import clamp, lerp, lerp3, smootherstep, smoothstep  # noqa: E402
from studio_camera_presets import CameraPose  # noqa: E402

EPISODE_SLUG = "how-nuke-works"
FPS = 60
TOTAL_FRAMES = 2100
DURATION_S = TOTAL_FRAMES / FPS  # 35.0s
AUDIO_VERSION = "nuke_v1_direct_35s"
RES_X, RES_Y = 1080, 1920
SENSOR_H_EFF_MM, SENSOR_W_EFF_MM = 36.0, 20.25

# Vertical nose-down bomb geometry coordinates (nose at -Z, tail at +Z, front cutaway faces -Y)
BOMB_ORIGIN: tuple[float, float, float] = (0.0, 0.0, 0.0)
NOSE_TIP_Z = -1.78
ALTIMETER_Z = -1.36
STAGE1_CENTER: tuple[float, float, float] = (0.0, 0.0, -0.58)
CHANNEL_MID_Z = 0.08
STAGE2_CENTER: tuple[float, float, float] = (0.0, 0.0, 0.62)
TAIL_TOP_Z = 1.78
BOMB_MAX_R = 0.48
PIT_BASE_R = 0.165
PIT_CRUSH_SCALE = 0.56

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_metal": "metal_plate",
    "pbr_rust": "rust_coarse_01",
    "pbr_desert": "aerial_rocks_04",
}

BEATS: dict[str, tuple[int, int]] = {
    "B1_DROP_DETONATE": (1, 360),
    "B2_IMPLOSION": (361, 720),
    "B3_CHAIN_REACTION": (721, 1140),
    "B4_TRIGGER_TWIST": (1141, 1440),
    "B5_XRAY_FUSION": (1441, 1860),
    "B6_MICROSECOND_BLAST": (1861, 2100),
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A_sky_drop": (1, 145),
    "1B_cutaway_ignite": (146, 360),
    "2_implosion_squeeze": (361, 720),
    "3_atomic_cascade": (721, 1140),
    "4_trigger_pullback": (1141, 1440),
    "5_xray_fusion_star": (1441, 1860),
    "6_microsecond_blast": (1861, 2100),
}

# Pure single-scene continuous motion (zero jarring cuts)
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset()

EV: dict[str, int] = {
    "drop_start": 1,
    "altimeter_pulse": 128,
    "time_freeze": 145,
    "cutaway_open": 148,
    "cutaway_full": 235,
    "explosives_fire": 250,
    "shockwave_start": 365,
    "pit_crush_start": 415,
    "critical_mass": 685,
    "first_neutron_fire": 745,
    "first_split": 780,
    "gen2_split": 845,
    "gen3_split": 920,
    "cascade_peak": 1060,
    "stage2_reveal": 1240,
    "bgm_silence_start": 1455,
    "xray_race_start": 1460,
    "bgm_resume": 1476,
    "xray_wrap_stage2": 1565,
    "fusion_crush_start": 1575,
    "fusion_star_ignite": 1715,
    "shell_seam_glow": 1890,
    "shell_break_blast": 1970,
    "loop_wipe_start": 2045,
}

SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("explosives", EV["explosives_fire"], 28, 0.0045, 0.34),
    ("critical", EV["critical_mass"], 24, 0.0032, 0.30),
    ("xray", EV["xray_race_start"], 26, 0.0040, 0.36),
    ("fusion", EV["fusion_star_ignite"], 34, 0.0065, 0.38),
    ("blast", EV["shell_break_blast"], 56, 0.0140, 0.42),
)

VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "b1",
        "start_s": 0.10,
        "max_end_s": 6.18,
        "rate": "+6%",
        "text": "When a nuclear bomb drops to detonation altitude, explosives around a hollow plutonium core fire inward all at once.",
    },
    {
        "id": "b2",
        "start_s": 6.32,
        "max_end_s": 11.82,
        "rate": "+2%",
        "text": "This shockwave crushes the metal ball smaller, packing its atoms so tight that they hit critical mass.",
    },
    {
        "id": "b3",
        "start_s": 12.02,
        "max_end_s": 18.78,
        "rate": "+3%",
        "text": "One neutron splits an atom in half, releasing more neutrons that split trillions more in a millionth of a second.",
    },
    {
        "id": "b4",
        "start_s": 19.05,
        "max_end_s": 23.82,
        "rate": "-1%",
        "text": "That's an atomic bomb. But in a hydrogen bomb, that explosion is just the trigger.",
    },
    {
        "id": "b5",
        "start_s": 24.12,
        "max_end_s": 30.82,
        "rate": "+2%",
        "text": "Its X-rays race ahead at light speed, crushing a second capsule of hydrogen until the atoms fuse into a miniature star.",
    },
    {
        "id": "b6",
        "start_s": 31.05,
        "max_end_s": 34.65,
        "rate": "+0%",
        "text": "All of this finishes in one microsecond, before the shell even breaks.",
    },
]
NARRATION_LINES = VOICE_SEGMENTS


def drop_speed_factor_at(f: float) -> float:
    """1.0 during free-fall (f<=125), smooth freeze to 0.0 at f=145, unfreezes at f=1970."""
    if f <= 125.0:
        return 1.0
    if f < 148.0:
        return 1.0 - smootherstep(125.0, 148.0, f)
    if f < 1965.0:
        return 0.0
    return smootherstep(1965.0, 2005.0, f)


def cutaway_open_at(f: float) -> float:
    """0.0 = sealed shell, 1.0 = full 132-deg open cutaway; smoothly re-seals during pullback (f=1812..1865)."""
    if f < 146.0:
        return 0.0
    if f <= 238.0:
        return smootherstep(146.0, 238.0, f)
    if f < 1812.0:
        return 1.0
    if f <= 1865.0:
        return 1.0 - smootherstep(1812.0, 1865.0, f)
    return 0.0


def pit_scale_at(f: float) -> float:
    """Plutonium core radius multiplier: 1.0 -> 0.56 during Beat 2 implosion."""
    if f <= 415.0:
        return 1.0
    if f <= 685.0:
        u = smootherstep(415.0, 685.0, f)
        return lerp(1.0, PIT_CRUSH_SCALE, u)
    if f <= 1060.0:
        return PIT_CRUSH_SCALE
    if f <= 1220.0:
        return lerp(PIT_CRUSH_SCALE, 0.85, smootherstep(1060.0, 1220.0, f))
    return 0.85


def pit_xray_at(f: float) -> float:
    """Local-space Fresnel X-ray fade on plutonium pit so Beat 3 atomic lattice is crystal clear."""
    if f < 695.0:
        return 0.0
    if f <= 748.0:
        return smootherstep(695.0, 748.0, f)
    if f < 1125.0:
        return 1.0
    if f <= 1185.0:
        return 1.0 - smootherstep(1125.0, 1185.0, f)
    return 0.0


def xray_front_z_at(f: float) -> float:
    """Speed-of-light violet X-ray wavefront Z position racing from Stage 1 up through Stage 2."""
    if f < 1460.0:
        return -0.34
    u = clamp((f - 1460.0) / 115.0, 0.0, 1.0)
    return lerp(-0.34, 1.06, u ** 0.72)


def debris_front_z_at(f: float) -> float:
    """Slower physical primary blast plasma lagging behind the light-speed X-rays."""
    if f < 1460.0:
        return -0.38
    u = clamp((f - 1460.0) / 360.0, 0.0, 1.0)
    return lerp(-0.38, 0.24, smoothstep(0.0, 1.0, u))


def stage2_radial_scale_at(f: float) -> float:
    """Stage-2 fusion cylinder radial X/Y compression under X-ray radiation pressure."""
    if f < 1575.0:
        return 1.0
    if f <= 1715.0:
        return lerp(1.0, 0.50, smootherstep(1575.0, 1715.0, f))
    return lerp(0.50, 0.92, smootherstep(1715.0, 1850.0, f))


def fusion_star_radius_at(f: float) -> float:
    """Miniature star plasma core radius inside Stage 2."""
    if f < 1710.0:
        return 0.005
    if f <= 1855.0:
        return lerp(0.02, 0.40, smootherstep(1710.0, 1855.0, f))
    return lerp(0.40, 0.62, smootherstep(1855.0, 1965.0, f))


def fireball_radius_at(f: float) -> float:
    """Mid-air spherical plasma fireball expansion in Beat 6."""
    if f < 1965.0:
        return 0.01
    u = clamp((f - 1965.0) / 85.0, 0.0, 1.0)
    return lerp(0.22, 4.80, u ** 0.65)


def _orbit_cam(
    tgt: tuple[float, float, float], dist: float, az_deg: float, el_deg: float,
    lens: float, fstop: float, roll_deg: float = 0.0,
) -> CameraPose:
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    cam = (
        tgt[0] + dist * math.cos(el) * math.sin(az),
        tgt[1] - dist * math.cos(el) * math.cos(az),
        tgt[2] + dist * math.sin(el),
    )
    return (cam, tgt, lens, fstop, dist, roll_deg)


# Continuous camera keyframe spine: (frame, tgt, dist, az_deg, el_deg, lens_mm, fstop, roll_deg)
_CAM_KEYS: tuple[tuple[float, tuple[float, float, float], float, float, float, float, float, float], ...] = (
    (1.0,    (0.0, 0.0, -0.34), 6.40, -18.0,   7.0, 32.0,  6.3,  -2.5),
    (145.0,  (0.0, 0.0, -0.36), 6.00, -10.0,   4.0, 33.0,  6.3,  -1.0),
    (210.0,  (0.0, 0.0, -0.56), 3.60,  -8.0,   3.0, 38.0,  6.3,   0.0),
    (360.0,  (0.0, 0.0, -0.60), 2.75, -14.0,   4.0, 40.0,  6.3,   0.0),
    (540.0,  (0.0, 0.0, -0.62), 2.25,  14.0,   3.0, 42.0,  7.1,   0.0),
    (720.0,  (0.0, 0.0, -0.60), 2.15,   6.0,   2.0, 42.0,  8.0,   0.0),
    (775.0,  (0.0, 0.0, -0.59), 0.72,  -4.0,   1.0, 48.0, 16.0,   0.0),
    (950.0,  (0.0, 0.0, -0.59), 0.68,  12.0,   2.0, 50.0, 18.0,   0.0),
    (1080.0, (0.0, 0.0, -0.58), 0.88,  10.0,   2.0, 46.0, 16.0,   0.0),
    (1140.0, (0.0, 0.0, -0.26), 5.05,  -4.0,   3.0, 33.0,  7.1,   0.0),
    (1300.0, (0.0, 0.0, -0.22), 5.30, -12.0,   4.0, 33.0,  7.1,   0.0),
    (1440.0, (0.0, 0.0, -0.18), 5.05,  10.0,   3.0, 34.0,  7.1,   0.0),
    (1545.0, (0.0, 0.0,  0.34), 3.30,  14.0,   4.0, 38.0,  6.3,   0.0),
    (1680.0, (0.0, 0.0,  0.54), 2.35, -14.0,   4.0, 40.0,  7.1,   0.0),
    (1795.0, (0.0, 0.0,  0.52), 2.55,   8.0,   4.0, 38.0,  7.1,   0.0),
    (1860.0, (0.0, 0.0, -0.30), 6.20, -10.0,   5.0, 30.0,  6.3,  -1.5),
    (1955.0, (0.0, 0.0, -0.32), 6.50, -14.0,   6.0, 29.0,  6.3,  -2.2),
    (2035.0, (0.0, 0.0, -0.34), 7.10, -16.0,   7.0, 28.0,  6.3,  -3.0),
    (2100.0, (0.0, 0.0, -0.34), 6.40, -18.0,   7.0, 32.0,  6.3,  -2.5),
)


def camera_pose_at(f: float) -> CameraPose:
    """Continuous 6-tuple `(cam, tgt, lens_mm, fstop, focus_dist, roll_deg)` with exact f=1==f=2100 loop."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    for i in range(len(_CAM_KEYS) - 1):
        k0, k1 = _CAM_KEYS[i], _CAM_KEYS[i + 1]
        if k0[0] <= fi <= k1[0]:
            u = smootherstep(k0[0], k1[0], fi)
            tgt = lerp3(k0[1], k1[1], u)
            dist = lerp(k0[2], k1[2], u)
            az = lerp(k0[3], k1[3], u)
            el = lerp(k0[4], k1[4], u)
            lens = lerp(k0[5], k1[5], u)
            fstop = lerp(k0[6], k1[6], u)
            roll = lerp(k0[7], k1[7], u)
            return _orbit_cam(tgt, dist, az, el, lens, fstop, roll)
    k = _CAM_KEYS[-1]
    return _orbit_cam(k[1], k[2], k[3], k[4], k[5], k[6], k[7])


def _box(c: tuple[float, float, float], rx: float, rz: float, span: float = 0.0) -> dict[str, Any]:
    out: dict[str, Any] = {
        "min": (c[0] - rx, c[1] - rx, c[2] - rz),
        "max": (c[0] + rx, c[1] + rx, c[2] + rz),
        "hero_pt": c,
    }
    if span > 0.0:
        out["depth_span_m"] = span
    return out


SUBSHOT_AABBS: dict[str, Any] = {
    "1A_sky_drop": _box((0.0, 0.0, -0.05), 0.42, 1.30),
    "1B_cutaway_ignite": _box((0.0, 0.0, -0.52), 0.34, 0.48),
    "2_implosion_squeeze": _box(STAGE1_CENTER, 0.28, 0.28),
    "3_atomic_cascade": _box(STAGE1_CENTER, 0.08, 0.08, span=0.05),
    "4_trigger_pullback": _box((0.0, 0.0, 0.02), 0.42, 1.05),
    "5_xray_fusion_star": _box(STAGE2_CENTER, 0.28, 0.34),
    "6_microsecond_blast": _box((0.0, 0.0, -0.02), 0.50, 1.30),
}
