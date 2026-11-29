"""
painkiller_contract.py — Pure-Python Single Source of Truth for Episode #7 (V14 Master Cinema)
"How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames, 30.0 s).

Zero Blender dependency so `verify_framing.py`, `labels_3d.py`, `cinema_camera.py`,
and all audio generators share exact world coordinates, 3-stage layout, capsule handoff
kinematics, arterial pulse math, COX-2 lock-and-key physics, nerve excitation curves,
exposure budgets, and Blender 5.x Slotted Action helpers.
"""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "painkiller-pain"
EPISODE_TITLE = "How a Painkiller 'Knows' Where Your Pain Is"
AUDIO_VERSION = "v1_painkiller_v14_master"

FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / float(FPS)

# 6 Beat frame boundaries (inclusive)
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 276),
    "beat2": (277, 588),
    "beat3": (589, 900),
    "beat4": (901, 1248),
    "beat5": (1249, 1536),
    "beat6": (1537, 1800),
}

# Frame-accurate physical & sonic event milestones (synced ±1f to master_audio.wav!)
EV: dict[str, int] = {
    "blister_foil_pop": 14,
    "water_glass_lift": 88,
    "pill_swallow": 112,
    "xray_throat_dive": 186,
    "capsule_dissolve_burst": 315,
    "artery_highway_rush": 415,
    "cox2_alarm_ignite": 640,
    "slowmo_lock_approach": 920,
    "bgm_silence_start": 1052,
    "lock_and_key_slam": 1068,
    "bgm_resume": 1071,
    "nerve_power_down": 1255,
    "relief_exhale": 1565,
}

# ── Stage A (Beats 1 & 6): Warm Evening Living Room / Kitchen Counter at X = 0.0 ──
# Seated 1.77m photoreal MPFB2 protagonist: floor_z = -0.34 -> hips Z=0.58, chest Z=1.08, mouth Z=1.24, eyes Z=1.31
DESK_Z = 0.76
ACTOR_FLOOR_Z = -0.34
ACTOR_POS = (0.00, 0.34, 0.00)
ACTOR_YAW_DEG = 0.0  # Facing -Y toward camera (+X = Character Left / Screen Right)
ACTOR_EYES_WORLD = (0.00, 0.24, 1.31)
ACTOR_MOUTH_WORLD = (0.00, 0.21, 1.245)
ACTOR_THROAT_WORLD = (0.00, 0.25, 1.155)
ACTOR_CHEST_WORLD = (0.00, 0.26, 1.035)

# Beat 1 Hero Foreground Coordinates (zero-clipping calibrated to right hand pinch & water tumbler)
PILL_HOLD_WORLD = (-0.075, -0.045, 1.145)   # Pinched cleanly between right thumb & index in Frame-1 macro!
GLASS_REST_WORLD = (0.195, -0.110, DESK_Z)  # Crystal borosilicate tumbler resting flush on oak table!
TEMPLE_RUB_WORLD = (0.068, 0.215, 1.325)    # Left fingertips gently pressing throbbing temple in Beat 1A!

# ── Stage B (Beat 2): Organic Arterial Bloodstream Highway at X = +6.0 m ──
ARTERY_STAGE_ORIGIN = (6.00, 0.00, 1.20)
ARTERY_RADIUS = 0.34
ARTERY_LENGTH = 3.20
STAGE_B_LIGHT_BUDGET_W = 42.0

# ── Stage C (Beats 3, 4, 5): Molecular COX-2 Enzyme & Nociceptor Nerve Arena at X = +12.0 m ──
MOLECULAR_STAGE_ORIGIN = (12.00, 0.00, 1.20)
COX2_HERO_POS = (12.00, 0.02, 1.16)       # Center of the hero dimeric COX-2 catalytic active-site pocket!
NERVE_AXON_Z = 1.36                       # Curved sapphire nociceptor axon sweeping directly above COX-2!
STAGE_C_LIGHT_BUDGET_W = 40.0

# V14 Action-First Plaque Discipline:
# Beat 1 (Hook) & Beat 4 (Climax 0.08x Lock-Snap) are 100% PLAQUE-FREE!
# Exactly 4 concise obsidian plaques strictly on f/7.6 explanatory beats.
LABELS: tuple[tuple[str, str, tuple[int, int]], ...] = (
    ("bloodstream_flood", "BLOODSTREAM FLOOD", (350, 560)),
    ("cox2_enzyme", "COX-2 PAIN ENZYME", (650, 870)),
    ("signal_blocked", "SIGNAL BLOCKED", (1290, 1505)),
    ("relief_onset", "20\u201330 MIN RELIEF", (1585, 1770)),
)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def iter_action_fcurves(action: Any):
    """Blender 5.x Slotted Action + legacy Action F-Curve iterator (AGENTS.md Section 7)."""
    if action is None:
        return
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            for fc in action.fcurves:
                yield fc
            return
        except Exception:
            pass
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", ()):
                for cb in getattr(strip, "channelbags", ()):
                    for fc in getattr(cb, "fcurves", ()):
                        yield fc


def pill_world_pos_at(f: float) -> tuple[float, float, float]:
    """
    Exact continuous world-space pill trajectory across Beat 1 (`f=1..276`):
      - f=1..82:   Pinched clearly in foreground between right thumb & index (`PILL_HOLD_WORLD`) with tiny breathing hover.
      - f=82..112: Smooth arc from foreground pinch cleanly to lips (`ACTOR_MOUTH_WORLD`).
      - f=112..276: Descends smoothly down translucent X-ray esophagus (`ACTOR_MOUTH_WORLD` -> `ACTOR_CHEST_WORLD`).
    """
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    px, py, pz = PILL_HOLD_WORLD
    mx, my, mz = ACTOR_MOUTH_WORLD
    tx, ty, tz = ACTOR_THROAT_WORLD
    cx, cy, cz = ACTOR_CHEST_WORLD

    if ff <= 82.0:
        bob = 0.0025 * math.sin(ff * 0.075)
        return (px, py, pz + bob)
    if ff <= 112.0:
        u = smootherstep(82.0, 112.0, ff)
        arc_z = 0.022 * math.sin(math.pi * u)
        return (lerp(px, mx, u), lerp(py, my - 0.015, u), lerp(pz, mz, u) + arc_z)
    if ff <= 190.0:
        u = smootherstep(112.0, 190.0, ff)
        return (lerp(mx, tx, u), lerp(my, ty, u), lerp(mz, tz, u))
    u = smootherstep(190.0, 276.0, ff)
    return (lerp(tx, cx, u), lerp(ty, cy, u), lerp(tz, cz - 0.06, u))


def throat_xray_at(f: float) -> float:
    """Beat 1 throat/chest hollow cyan Fresnel X-ray activation (`0 -> 0.94` across `f=140..215`)."""
    if f <= BEATS["beat1"][1]:
        return smootherstep(140.0, 215.0, f) * 0.94
    return 0.0


def whole_body_xray_at(f: float) -> float:
    """Beat 6 subtle whole-body golden relief X-ray pulse (`f=1560..1710`, cleanly fades back to 0.0 showcase!)."""
    if f < BEATS["beat6"][0]:
        return 0.0
    fade_in = smootherstep(1560.0, 1610.0, f)
    fade_out = 1.0 - smootherstep(1695.0, 1755.0, f)
    return fade_in * fade_out * 0.72


def artery_pulse_at(f: float) -> float:
    """72 BPM rhythmic cardiac arterial pulse factor (`0.0..1.0`)."""
    t_s = (float(f) - 1.0) / float(FPS)
    phase = (t_s * 1.20) % 1.0
    systole = math.exp(-((phase - 0.14) / 0.075) ** 2)
    dicrotic = 0.35 * math.exp(-((phase - 0.36) / 0.095) ** 2)
    return clamp(systole + dicrotic, 0.0, 1.0)


def key_lock_progress_at(f: float) -> float:
    """
    Hero golden ibuprofen molecular key lock-in progress (`0.0` approaching -> `1.0` locked flush in COX-2 pocket):
      - Beats 3 (`f < 901`): 0.0 (approaching from arterial inlet)
      - Beat 4 (`f=901..1068`): 0.08x cinematic slow-mo alignment -> explosive final magnetic SNAP into `1.0` at `f=1068`!
      - Post-slam (`f >= 1068`): damped mechanical micro-recoil settling firmly locked at `1.0`!
    """
    ff = float(f)
    if ff < 901.0:
        return 0.0
    if ff < 1042.0:
        # 0.08x slow-motion dramatic hover & orientation alignment (`0.00 -> 0.74`)
        return 0.74 * smootherstep(901.0, 1042.0, ff)
    if ff <= 1068.0:
        # Crisp final magnetic lock-in acceleration (`0.74 -> 1.00` right on climax frame 1068!)
        u = clamp((ff - 1042.0) / 26.0, 0.0, 1.0)
        return lerp(0.74, 1.00, u * u * (2.0 - u))
    dt = ff - 1068.0
    recoil = -0.022 * math.exp(-0.22 * dt) * math.sin(dt * 1.35)
    return clamp(1.0 + recoil, 0.94, 1.02)


def cox2_heat_at(f: float) -> float:
    """
    COX-2 inflammatory crimson heat intensity (`0.0` silenced -> `1.0` raging pain alarm):
      - Ramps angrily across Beat 3 (`f=600..880`)
      - Peaks at `1.0` through early Beat 4 until `f=1068` lock-slam
      - Sharply quenches (`1.0 -> 0.10`) immediately after the golden key jams the catalytic pocket shut!
    """
    ff = float(f)
    if ff < 589.0:
        return 0.15
    if ff < 1068.0:
        ramp = smootherstep(595.0, 740.0, ff)
        throb = 0.08 * math.sin(ff * 0.24)
        return clamp(0.25 + 0.75 * ramp + throb, 0.0, 1.0)
    quench = smootherstep(1068.0, 1210.0, ff)
    return lerp(1.0, 0.08, quench)


def nerve_pain_at(f: float) -> float:
    """
    Nociceptor electric pain-lightning excitation (`0.0` tranquil cyan -> `1.0` white-hot frantic pain firing):
      - Peaks across Beat 3 & Beat 4 up to `f=1090`
      - Smoothly extinguishes across Beat 5 (`f=1120..1360`) as prostaglandin sparks disappear!
    """
    ff = float(f)
    if ff < 589.0:
        return 0.10
    if ff < 1095.0:
        return clamp(0.30 + 0.70 * smootherstep(610.0, 770.0, ff), 0.0, 1.0)
    calm = smootherstep(1095.0, 1365.0, ff)
    return lerp(1.0, 0.04, calm)


def lock_ring_state(f: float, ring_idx: int) -> dict[str, float]:
    """4 delicate golden-cyan toroidal lock-in shockwave rings radiating outward from `f=1068` slam."""
    t_start = 1068.0 + ring_idx * 4.0
    dur = 52.0
    if f < t_start or f > t_start + dur:
        return {"scale": 0.001, "alpha": 0.0, "visible": 0.0}
    u = clamp((f - t_start) / dur, 0.0, 1.0)
    sc = lerp(0.025, 0.28 + ring_idx * 0.035, 1.0 - (1.0 - u) ** 2.3)
    alpha = (math.sin(math.pi * u) ** 0.72) * (1.0 - 0.16 * ring_idx)
    return {"scale": sc, "alpha": clamp(alpha, 0.0, 1.0), "visible": 1.0}


def active_stage_at(f: float) -> str:
    if f <= BEATS["beat1"][1] or f >= BEATS["beat6"][0]:
        return "living_room"
    if f <= BEATS["beat2"][1]:
        return "bloodstream"
    return "molecular_arena"
