"""
nuclear_contract.py — Pure-Python Single Source of Truth (SSOT) for Episode:
"How a Hole in Your Yard Becomes a Nuclear Power Plant" (15.0 s Full HD @ 60 fps, 900 frames).

Zero `bpy` imports so 3D builders, camera/framing QA (`verify_framing.py`), and all 5 audio
modules (`gen_voice.py`, `gen_subtitles.py`, `gen_sfx.py`, `gen_bgm.py`, `generate_audio.py`)
share identical frame numbers, event milestones, world coordinates, and deterministic kinematics.
"""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "backyard-nuclear-plant"
EPISODE_TITLE = "How a Hole in Your Yard Becomes a Nuclear Power Plant"
AUDIO_VERSION = "v1.0"

FPS: int = 60
DURATION_S: float = 15.0
TOTAL_FRAMES: int = 900  # 15.0s @ 60 fps

RES_X: int = 1080
RES_Y: int = 1920

# ─────────────────────────────────────────────────────────────────────────────
# 1. Beat Windows (1-indexed inclusive frame ranges) & Frame-Accurate Events
# ─────────────────────────────────────────────────────────────────────────────
BEATS: dict[str, tuple[int, int]] = {
    "B1A_CORE_DROP": (1, 90),       # 0.00-1.50s: Macro pit cutaway + control rod plunge
    "B1B_TWO_LOOPS": (91, 195),     # 1.50-3.25s: Cutaway U-tube steam gen + spinning turbine
    "B1C_DOME_SEAL": (196, 345),    # 3.25-5.75s: Pipe burst vapor jet -> 4-ft concrete dome slam
    "B2_CHERENKOV": (346, 525),     # 5.75-8.75s: Deep glass spent-fuel pool electric-blue glow
    "B3A_TOWER_STEAM": (526, 630),  # 8.75-10.50s: Hyperbolic cooling tower rises + white steam
    "B3B_GNOME_PELLET": (631, 735), # 10.50-12.25s: CC0 Garden Gnome + fingertip pellet vs coal
    "B4_TOWN_GRID": (736, 900),     # 12.25-15.00s: Crane pullback, fence, power surge -> town lights
}

EV: dict[str, int] = {
    "rod_drop_start": 12,
    "rod_lock": 68,
    "core_glow_peak": 78,
    "turbine_spin_up": 105,
    "pipe_burst_start": 200,
    "pipe_burst_peak": 225,
    "dome_drop_start": 240,
    "bgm_silence_start": 264,   # 300ms dramatic BGM mute right before dome impact
    "dome_slam": 278,           # Massive 4-ft concrete containment dome locks down!
    "bgm_resume": 284,
    "vapor_sealed": 282,
    "pool_rack_start": 360,
    "pool_splash_glow": 420,
    "cherenkov_peak": 465,
    "tower_rise_start": 528,
    "tower_lock": 584,
    "steam_plume_full": 592,
    "gnome_cut": 631,
    "pellet_glint": 665,
    "fence_rise_start": 742,
    "power_pulse_launch": 768,
    "town_power_on": 818,
}

# Narration lines synced tightly to visual beats (~49 words across 14.4s = ~3.4 wps)
NARRATION_LINES: list[dict[str, Any]] = [
    {
        "id": "L1",
        "beat": "B1A_CORE_DROP",
        "t0": 0.12,
        "t1": 2.75,
        "text": "Drop uranium rods into a pit in your yard,",
    },
    {
        "id": "L2",
        "beat": "B1C_DOME_SEAL",
        "t0": 2.88,
        "t1": 5.55,
        "text": "boil sealed water loops, then pour a four-foot concrete dome.",
    },
    {
        "id": "L3",
        "beat": "B2_CHERENKOV",
        "t0": 5.75,
        "t1": 8.60,
        "text": "Sink spent fuel underwater—it blocks radiation and glows electric blue.",
    },
    {
        "id": "L4",
        "beat": "B3A_TOWER_STEAM",
        "t0": 8.75,
        "t1": 12.10,
        "text": "Vent clean steam up a cooling tower—one fingertip pellet equals a ton of coal.",
    },
    {
        "id": "L5",
        "beat": "B4_TOWN_GRID",
        "t0": 12.28,
        "t1": 14.55,
        "text": "Wire the town—you just built a nuclear plant.",
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# 2. World Layout Coordinates (Meters, Z=0.0 is backyard lawn surface, -Y=camera)
# ─────────────────────────────────────────────────────────────────────────────
PIT_X_MIN: float = -8.2
PIT_X_MAX: float = 3.2
PIT_Y_FRONT: float = -2.6   # Clean open cross-section face toward -Y camera!
PIT_Y_BACK: float = 2.6
PIT_Z_FLOOR: float = -3.8

RPV_POS: tuple[float, float, float] = (-1.65, 0.0, PIT_Z_FLOOR)
RPV_RADIUS: float = 0.92
RPV_HEIGHT: float = 3.35

STEAM_GEN_POS: tuple[float, float, float] = (0.95, 0.0, PIT_Z_FLOOR)
STEAM_GEN_RADIUS: float = 0.84
STEAM_GEN_HEIGHT: float = 4.65  # Rises +0.85m above lawn just like viral cutaway

PUMP_POS: tuple[float, float, float] = (-0.35, -0.10, -3.15)
BURST_NOZZLE_POS: tuple[float, float, float] = (0.08, -0.18, -2.35)

DOME_POS: tuple[float, float, float] = (-0.35, 0.0, PIT_Z_FLOOR)
DOME_OUTER_R: float = 3.18
DOME_INNER_R: float = 2.68      # 0.50m thick cutaway wall (~4ft visual silhouette)
DOME_CYL_H: float = 5.55        # Cylinder top at Z = +1.75m
DOME_PEAK_Z: float = PIT_Z_FLOOR + DOME_CYL_H + DOME_OUTER_R  # +4.93m

TURBINE_POS: tuple[float, float, float] = (5.35, 0.45, 0.0)
GENERATOR_POS: tuple[float, float, float] = (7.15, 0.45, 0.0)
DIESEL_GEN_POS: tuple[float, float, float] = (8.95, -0.95, 0.0)

POOL_POS: tuple[float, float, float] = (-5.95, -0.15, PIT_Z_FLOOR)
POOL_WIDTH: float = 3.55
POOL_DEPTH_Y: float = 3.70
POOL_HEIGHT: float = 3.80       # Rim flush at Z = 0.0
POOL_WATER_Z: float = -0.22

TOWER_POS: tuple[float, float, float] = (7.60, 9.60, 0.0)
TOWER_BASE_R: float = 3.35
TOWER_WAIST_R: float = 2.08
TOWER_TOP_R: float = 2.42
TOWER_HEIGHT: float = 11.40

GNOME_POS: tuple[float, float, float] = (-5.65, 5.40, 0.0)
GNOME_HEIGHT: float = 0.72
PELLET_POS: tuple[float, float, float] = (-5.36, 5.18, 0.34)
COAL_PILE_POS: tuple[float, float, float] = (-6.42, 5.58, 0.0)

PYLON_POS: tuple[float, float, float] = (2.85, 8.60, 0.0)

HOUSE_SPECS: tuple[dict[str, Any], ...] = (
    {"name": "SuburbanHouse_Left", "pos": (-12.5, 22.0, 0.0), "yaw": 0.06, "scale": 1.05},
    {"name": "SuburbanHouse_Center", "pos": (-0.6, 23.5, 0.0), "yaw": -0.04, "scale": 1.12},
    {"name": "SuburbanHouse_Right", "pos": (12.8, 22.2, 0.0), "yaw": -0.08, "scale": 1.00},
)

# ─────────────────────────────────────────────────────────────────────────────
# 3. Deterministic Easing & Kinematics (Shared by 3D, Camera, Audio, QA)
# ─────────────────────────────────────────────────────────────────────────────

def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def smoothstep(t: float) -> float:
    t = clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_quad(t: float) -> float:
    t = clamp01(t)
    return t * t


def control_rod_z_offset_at(frame: int) -> float:
    """Control rods start +2.2m raised and plunge smoothly into the core by f=68."""
    t = (frame - EV["rod_drop_start"]) / float(EV["rod_lock"] - EV["rod_drop_start"])
    return 2.25 * (1.0 - ease_out_cubic(t))


def core_emission_at(frame: int) -> float:
    """Reactor uranium core ramps from warm idle to vivid pressurized glow."""
    t = smoothstep((frame - 8) / 70.0)
    pulse = 0.25 * math.sin(frame * 0.18)
    return 2.2 + 7.5 * t + pulse


def turbine_angle_rad_at(frame: int) -> float:
    """Smooth ramp-up of multi-stage steam turbine rotor (radians)."""
    if frame < EV["turbine_spin_up"]:
        return 0.0
    dt = (frame - EV["turbine_spin_up"]) / float(FPS)
    ramp = min(1.0, dt / 0.8)
    return 18.0 * dt * (0.35 + 0.65 * ramp)


def vapor_burst_factor_at(frame: int) -> float:
    """Pipe burst vapor jet intensity: shoots up f=200..278, sealed rapidly by dome at f=282."""
    if frame < EV["pipe_burst_start"] or frame > EV["vapor_sealed"] + 12:
        return 0.0
    if frame <= EV["pipe_burst_peak"]:
        return ease_out_cubic((frame - EV["pipe_burst_start"]) / float(EV["pipe_burst_peak"] - EV["pipe_burst_start"]))
    if frame <= EV["dome_slam"]:
        return 1.0
    return 1.0 - smoothstep((frame - EV["dome_slam"]) / 14.0)


def dome_z_offset_at(frame: int) -> float:
    """4-ft concrete containment dome hidden high above until f=240, drops & slams at f=278."""
    if frame < EV["dome_drop_start"]:
        return 18.0
    if frame >= EV["dome_slam"]:
        # Micro settle bounce after impact (2 frames)
        dt = frame - EV["dome_slam"]
        if dt < 10:
            return 0.08 * math.exp(-dt * 0.45) * abs(math.sin(dt * 0.9))
        return 0.0
    t = (frame - EV["dome_drop_start"]) / float(EV["dome_slam"] - EV["dome_drop_start"])
    return 16.0 * (1.0 - ease_in_quad(t))


def dome_visible_at(frame: int) -> bool:
    return frame >= EV["dome_drop_start"] - 2


def pool_rack_z_offset_at(frame: int) -> float:
    """Spent fuel assembly lowers smoothly into the Cherenkov pool during f=360..455."""
    if frame <= EV["pool_rack_start"]:
        return 3.10
    t = (frame - EV["pool_rack_start"]) / 95.0
    return 3.10 * (1.0 - smoothstep(t))


def cherenkov_strength_at(frame: int) -> float:
    """Electric-blue Cherenkov radiation bloom intensifies as fuel sinks deep underwater."""
    if frame < 340:
        return 2.5
    t = smoothstep((frame - 370) / 95.0)
    shimmer = 0.35 * math.sin(frame * 0.22)
    return 3.0 + 11.5 * t + shimmer


def tower_z_offset_at(frame: int) -> float:
    """Hyperbolic cooling tower rises smoothly out of the backyard lawn during f=528..584."""
    if frame < EV["tower_rise_start"]:
        return -12.5
    t = (frame - EV["tower_rise_start"]) / float(EV["tower_lock"] - EV["tower_rise_start"])
    return -12.5 * (1.0 - ease_out_cubic(t))


def steam_plume_scale_at(frame: int) -> float:
    """Volumetric white cooling tower steam plume emerges once tower locks in place."""
    if frame < EV["tower_lock"] - 10:
        return 0.01
    t = smoothstep((frame - (EV["tower_lock"] - 10)) / 36.0)
    return 0.01 + 0.99 * t


def fence_z_offset_at(frame: int) -> float:
    """Security fence & power pylon rise during Beat 4."""
    if frame < EV["fence_rise_start"]:
        return -4.5
    t = (frame - EV["fence_rise_start"]) / 38.0
    return -4.5 * (1.0 - ease_out_cubic(t))


def town_window_emission_at(frame: int) -> float:
    """Suburban house windows flip to warm golden glow when power pulse hits at f=818."""
    if frame < EV["town_power_on"]:
        return 0.05
    t = smoothstep((frame - EV["town_power_on"]) / 24.0)
    return 0.05 + 8.5 * t


def power_pulse_t_at(frame: int) -> float:
    """0..1 travel progress of glowing electrical pulses along overhead power lines."""
    if frame < EV["power_pulse_launch"]:
        return -1.0
    return ((frame - EV["power_pulse_launch"]) / 48.0) % 1.0


# ─────────────────────────────────────────────────────────────────────────────
# 4. Deterministic 9:16 Portrait Camera Rig (Single Source for Blender & QA)
# ─────────────────────────────────────────────────────────────────────────────

def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp3(p0: tuple[float, float, float], p1: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (_lerp(p0[0], p1[0], t), _lerp(p0[1], p1[1], t), _lerp(p0[2], p1[2], t))


def camera_pose_at(frame: int) -> dict[str, Any]:
    """
    Return exact 9:16 portrait camera pose (`loc`, `target`, `lens_mm`, `fstop`, `focus_dist`, `beat`).
    Every beat keeps hero targets comfortably inside NDC Y in [-0.24, +0.58] and well above
    the pixel-locked subtitle zone (`NDC Y = -0.562`).
    """
    f = max(1, min(TOTAL_FRAMES, int(frame)))

    # Micro dome-slam impact shake (spring-damped, f=278..298)
    shake_x = 0.0
    shake_z = 0.0
    if EV["dome_slam"] <= f <= EV["dome_slam"] + 20:
        dt = f - EV["dome_slam"]
        amp = 0.16 * math.exp(-dt * 0.22)
        shake_x = amp * math.sin(dt * 2.4)
        shake_z = amp * math.cos(dt * 3.1)

    if f <= BEATS["B1A_CORE_DROP"][1]:
        # Beat 1A (0.0-1.5s): Crisp medium-close into excavated pit & cutaway reactor core
        t = smoothstep((f - 1) / 89.0)
        loc = _lerp3((-2.55, -8.80, -0.35), (-1.95, -7.85, -0.65), t)
        tgt = _lerp3((-1.55, 0.00, -1.95), (-1.55, 0.00, -2.15), t)
        lens = 48.0
        fstop = 2.8
        beat = "B1A_CORE_DROP"
    elif f <= BEATS["B1B_TWO_LOOPS"][1]:
        # Beat 1B (1.5-3.25s): Glide across glowing U-tube steam generator -> unobstructed spinning turbine
        t = smoothstep((f - 91) / 104.0)
        loc = _lerp3((0.40, -9.80, 0.15), (3.85, -10.40, 1.35), t)
        tgt = _lerp3((1.05, 0.15, -1.25), (4.65, 0.45, 0.45), t)
        lens = 40.0
        fstop = 3.5
        beat = "B1B_TWO_LOOPS"
    elif f <= BEATS["B1C_DOME_SEAL"][1]:
        # Beat 1C (3.25-5.75s): Pull back for pipe burst vapor jet + massive 4-ft dome drop slam
        t = smoothstep((f - 196) / 149.0)
        loc = _lerp3((-0.10, -13.60, 1.35), (-0.40, -15.80, 2.35), t)
        tgt = _lerp3((-0.15, 0.00, -0.60), (-0.35, 0.00, 0.25), t)
        lens = 35.0
        fstop = 4.2
        beat = "B1C_DOME_SEAL"
    elif f <= BEATS["B2_CHERENKOV"][1]:
        # Beat 2 (5.75-8.75s): Hero Money-Shot — Deep Cherenkov electric-blue spent fuel pool
        t = smoothstep((f - 346) / 179.0)
        loc = _lerp3((-6.45, -9.40, -0.40), (-5.55, -8.25, -0.85), t)
        tgt = _lerp3((-5.95, -0.25, -1.85), (-5.95, -0.25, -2.15), t)
        lens = 46.0
        fstop = 2.6
        beat = "B2_CHERENKOV"
    elif f <= BEATS["B3A_TOWER_STEAM"][1]:
        # Beat 3A (8.75-10.50s): Rising crane hero reveal of hyperbolic cooling tower & white steam
        t = smoothstep((f - 526) / 104.0)
        loc = _lerp3((2.40, -11.50, 3.20), (1.80, -14.20, 5.80), t)
        tgt = _lerp3((6.60, 8.80, 4.60), (7.10, 9.40, 7.60), t)
        lens = 30.0
        fstop = 5.0
        beat = "B3A_TOWER_STEAM"
    elif f <= BEATS["B3B_GNOME_PELLET"][1]:
        # Beat 3B (10.50-12.25s): Unobstructed hero macro on CC0 Garden Gnome + fingertip pellet vs coal (past pool rail Y=1.52!)
        t = smoothstep((f - 631) / 104.0)
        loc = _lerp3((-5.65, 2.45, 0.62), (-5.92, 2.85, 0.56), t)
        tgt = _lerp3((-5.88, 5.38, 0.34), (-5.92, 5.42, 0.34), t)
        lens = 34.0
        fstop = 2.6
        beat = "B3B_GNOME_PELLET"
    else:
        # Beat 4 (12.25-15.00s): Grand rising crane pull-back revealing full backyard nuclear plant & lit town
        t = smoothstep((f - 736) / 164.0)
        loc = _lerp3((-1.20, -18.50, 5.20), (-2.20, -24.50, 10.20), t)
        tgt = _lerp3((0.80, 5.50, 2.40), (0.60, 8.20, 3.20), t)
        lens = 28.0
        fstop = 5.6
        beat = "B4_TOWN_GRID"

    loc = (loc[0] + shake_x, loc[1], loc[2] + shake_z)
    dx = tgt[0] - loc[0]
    dy = tgt[1] - loc[1]
    dz = tgt[2] - loc[2]
    focus_dist = math.sqrt(dx * dx + dy * dy + dz * dz)

    return {
        "frame": f,
        "beat": beat,
        "loc": loc,
        "target": tgt,
        "lens_mm": lens,
        "fstop": fstop,
        "focus_dist": focus_dist,
    }
