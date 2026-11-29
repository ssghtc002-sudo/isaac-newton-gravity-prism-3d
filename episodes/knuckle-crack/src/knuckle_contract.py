"""
knuckle_contract.py — Pure-Python Single Source of Truth for Episode #6 (V14 Visual Overhaul)
"What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames, 30.0 s).

Zero Blender dependency so `verify_framing.py`, `labels_3d.py`, `cinema_camera.py`,
and all audio generators share exact mathematical trajectories, event timings,
joint gap separation, cavitation bubble oscillation, camera-facing `-Y` cutaway bounds,
safe macro lighting budgets, and Blender 5.x slotted-action helpers.
"""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "knuckle-crack"
EPISODE_TITLE = "What Actually Happens When You Crack Your Knuckles"
AUDIO_VERSION = "v1_knuckle_v14_master"

FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / float(FPS)

# Beat frame boundaries (inclusive)
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 285),
    "beat2": (286, 610),
    "beat3": (611, 930),
    "beat4": (931, 1255),
    "beat5": (1256, 1540),
    "beat6": (1541, 1800),
}

# Frame-accurate physical & sonic event milestones (synced to master_audio.wav & subtitles.ass!)
EV: dict[str, int] = {
    "hand_tension_start": 10,
    "hook_crack_snap": 55,
    "xray_sweep_start": 104,
    "dive_into_joint": 286,
    "traction_pull_start": 635,
    "tribonucleation_birth": 825,
    "slowmo_enter": 950,
    "bgm_silence_start": 1039,
    "bubble_collapse_crack": 1050,
    "bgm_resume": 1059,
    "shockwave_peak": 1068,
    "dissolve_timer_start": 1275,
    "dual_hand_reveal": 1545,
}

# Unified Character Stage (Beat 1 Knuckle Crack & Beat 6 Both Hands Raised With X-Ray Scan!)
# Seated 1.77m MPFB2 protagonist: floor_z = -0.34 -> hips Z=0.58, chest Z=1.08, eyes Z=1.31, crown Z=1.43
DESK_Z = 0.76
ACTOR_FLOOR_Z = -0.34
ACTOR_POS = (0.00, 0.34, 0.00)
ACTOR_YAW_DEG = 0.0  # Facing -Y toward camera (+X = Character Left / Screen Right)
ACTOR_EYES_WORLD = (0.00, 0.24, 1.31)

# Beat 1: Real 4K MPFB2 Left & Right hands clasped cracking the left middle knuckle in front of chest/desk
HAND_HERO_WORLD = (0.00, -0.02, 0.96)

# Beat 6: Same real 4K character holding BOTH real hands up symmetrically palms-forward!
# In MPFB2 facing -Y: Screen Left (-X) = Character Right Hand (Control); Screen Right (+X) = Character Left Hand (60 Yrs)
DUAL_STAGE_ORIGIN = (0.00, -0.02, 1.09)
DUAL_RIGHT_HAND_POS = (-0.155, -0.02, 1.09)  # Screen Left (Never cracked control)
DUAL_LEFT_HAND_POS = (+0.155, -0.02, 1.09)   # Screen Right (60 years cracked)

# Stage B (Beats 2-5): Dedicated Full-Finger Anatomical Longitudinal Cutaway (10x macro precision!)
# Local +X = Metacarpal -> Proximal Phalanx; +Z = Dorsal (knuckle folds); -Y = OPEN CUTAWAY TOWARD CAMERA!
JOINT_STAGE_ORIGIN = (6.00, 0.00, 1.20)
CUTAWAY_ARC_DEG = (-85.0, +85.0)  # cos(ang) >= +0.087 > 0 -> 100% strictly behind Y=0 (+Y back wall, -Y OPEN!)
STAGE_B_LIGHT_BUDGET_W = 36.0     # Hard anti-whiteout macro lighting ceiling (actual = 31.0 W vs old blown-out 162 W!)

JOINT_GAP_REST = 0.028            # Resting narrow golden synovial pocket between ice-blue cartilage caps
JOINT_GAP_STRETCH = 0.094         # +2.0mm real traction -> 9.4cm visual gap showing crystal cavitation bubble clearly!
BUBBLE_MAX_RADIUS = 0.048         # Shimmering dark-rimmed refractive CO2 cavitation bubble at peak growth
BUBBLE_RESIDUAL_RADIUS = 0.024    # Post-collapse persistent residual bubble (Kawchuk 2015 + Chandran Suja 2018!)

# V14 Action-First Plaque Discipline:
# Beat 1 (Hook) & Beat 4 (Climax Crack) have ZERO floating 3D plaques!
# Only 4 concise 1-3 word dark-obsidian plaques on dedicated scientific diagram beats (f/7.6).
LABELS: tuple[tuple[str, str, tuple[int, int]], ...] = (
    ("synovial_fluid", "SYNOVIAL FLUID", (360, 585)),
    ("pressure_drop", "\u22120.8 ATM DROP", (685, 910)),
    ("recharge_timer", "20:00 RECHARGE", (1290, 1515)),
    ("zero_arthritis", "60 YRS: 0 ARTHRITIS", (1585, 1775)),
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


def hand_bend_at(f: float) -> float:
    """Beat 1 finger flexion progress (0=relaxed -> 1=taut knuckle press peaking at f=55 crack)."""
    t_press = smootherstep(6.0, 56.0, f)
    micro_pulse = 0.05 * math.exp(-0.18 * max(0.0, f - 55.0)) * math.sin(max(0.0, f - 55.0) * 1.1) if f > 55.0 else 0.0
    return clamp(t_press + micro_pulse, 0.0, 1.0)


def xray_sweep_at(f: float) -> float:
    """Beat 1 left-hand skin-to-Fresnel-X-ray sweep (0=photoreal 4K skin -> 1=hollow cyan X-ray)."""
    if f <= BEATS["beat1"][1]:
        return smootherstep(104.0, 195.0, f)
    if f >= BEATS["beat6"][0]:
        return smootherstep(1548.0, 1585.0, f) * 0.94
    return 0.0


def joint_gap_at(f: float) -> float:
    """
    Macro MCP joint separation distance in meters (Stage B):
      - Beat 2 (286..610): resting narrow synovial pocket (0.028 m) with subtle living micro-breathing.
      - Beat 3 (611..930): progressive traction pull widening gap sharply at tribonucleation (f=825).
      - Beat 4 (931..1255): holds stretched during 0.08x slow-mo collapse (f=1050), then rebounds slightly.
      - Beat 5 (1256..1540): relaxes partway as residual gas slowly dissolves.
    """
    if f < 610.0:
        return JOINT_GAP_REST + 0.0018 * math.sin(f * 0.04)
    if f < 825.0:
        u = smootherstep(635.0, 825.0, f)
        return lerp(JOINT_GAP_REST, JOINT_GAP_REST + 0.024, u)
    if f < 950.0:
        u = smootherstep(825.0, 885.0, f)
        return lerp(JOINT_GAP_REST + 0.024, JOINT_GAP_STRETCH, u)
    if f < 1140.0:
        recoil = (
            -0.0085 * math.exp(-0.07 * max(0.0, f - 1050.0)) * math.sin(max(0.0, f - 1050.0) * 0.55)
            if f >= 1050.0
            else 0.0
        )
        return JOINT_GAP_STRETCH + recoil
    u_rel = smootherstep(1180.0, 1460.0, f)
    return lerp(JOINT_GAP_STRETCH, JOINT_GAP_REST + 0.024, u_rel)


def bubble_state_at(f: float) -> dict[str, float]:
    """
    Verified Kawchuk 2015 + Chandran Suja & Barakat 2018 cavitation bubble physics:
      - f < 822: no macroscopic bubble yet (gas dissolved in golden synovial fluid).
      - 825..1038: rapid tribonucleation cavity growth to BUBBLE_MAX_RADIUS (0.048 m).
      - 1038..1055: violent microsecond PARTIAL COLLAPSE firing acoustic shockwave at f=1050!
      - 1055..1255: settles into a persistent residual gas cavity (~0.028 m) — NEVER vanishes instantly!
      - 1256..1540: 20-minute refractory dissolve timelapse — shrinks smoothly down to 0.005 m.
    """
    if f < 822.0:
        return {"radius": 0.0001, "visible": 0.0, "glow": 0.0, "collapse_impulse": 0.0, "dissolve_u": 0.0}
    if f < 1038.0:
        u_grow = smootherstep(825.0, 965.0, f)
        shimmer = 1.0 + 0.032 * math.sin((f - 825.0) * 0.25)
        r = lerp(0.003, BUBBLE_MAX_RADIUS, u_grow) * shimmer
        return {"radius": r, "visible": 1.0, "glow": lerp(0.35, 1.05, u_grow), "collapse_impulse": 0.0, "dissolve_u": 0.0}
    if f < 1135.0:
        if f <= 1050.0:
            u_c = smootherstep(1038.0, 1050.0, f)
            r = lerp(BUBBLE_MAX_RADIUS, 0.019, u_c)
            imp = u_c
        else:
            dt_post = f - 1050.0
            ring = 0.009 * math.exp(-0.085 * dt_post) * math.cos(dt_post * 0.72)
            r = max(0.016, BUBBLE_RESIDUAL_RADIUS + 0.005 + ring)
            imp = math.exp(-0.09 * dt_post)
        glow = 1.05 + 1.85 * imp
        return {"radius": r, "visible": 1.0, "glow": glow, "collapse_impulse": imp, "dissolve_u": 0.0}
    u_dis = smootherstep(1275.0, 1525.0, f)
    r = lerp(BUBBLE_RESIDUAL_RADIUS + 0.004, 0.005, u_dis)
    glow = lerp(0.85, 0.22, u_dis)
    return {"radius": r, "visible": 1.0 if r > 0.003 else 0.0, "glow": glow, "collapse_impulse": 0.0, "dissolve_u": u_dis}


def shockwave_ring_state(f: float, ring_idx: int) -> dict[str, float]:
    """5 delicate translucent cyan toroidal acoustic shockwave rings radiating from f=1050 collapse."""
    t_start = 1050.0 + ring_idx * 4.5
    dur = 58.0
    if f < t_start or f > t_start + dur:
        return {"scale": 0.001, "alpha": 0.0, "visible": 0.0}
    u = (f - t_start) / dur
    sc = lerp(0.020, 0.24 + ring_idx * 0.028, 1.0 - (1.0 - u) ** 2.2)
    alpha = math.sin(math.pi * clamp(u, 0.0, 1.0)) ** 0.7 * (1.0 - 0.14 * ring_idx)
    return {"scale": sc, "alpha": clamp(alpha, 0.0, 1.0), "visible": 1.0}


def active_stage_at(f: float) -> str:
    if f <= BEATS["beat1"][1]:
        return "desk_hand"
    if f <= BEATS["beat5"][1]:
        return "macro_joint"
    return "dual_hands"
