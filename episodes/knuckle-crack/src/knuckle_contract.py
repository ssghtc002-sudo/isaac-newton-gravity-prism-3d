"""
knuckle_contract.py — Pure-Python Single Source of Truth for Episode #6
"What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames, 30.0 s).

Zero Blender dependency so `verify_framing.py`, `labels_3d.py`, `cinema_camera.py`,
and all audio generators share exact mathematical trajectories, event timings,
joint gap separation, cavitation bubble oscillation, and Blender 5.x slotted-action helpers.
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

# Frame-accurate physical & sonic event milestones
EV: dict[str, int] = {
    "hand_tension_start": 48,
    "xray_sweep_start": 135,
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

# 3 Distinct Clean Studio Stages (zero scene clutter, perfect lighting isolation!)
# Stage A (Beat 1): Desk + Seated Protagonist + Hero Two-Handed Knuckle Crack Pose
DESK_Z = 0.76
ACTOR_POS = (0.00, 0.34, 0.00)
ACTOR_YAW_DEG = 0.0  # Facing -Y toward camera
HAND_HERO_WORLD = (0.00, -0.06, 0.94)

# Stage B (Beats 2-5): Dedicated 1:1 Macro Synovial Chamber (scaled 10x = 1 cm -> 0.10 m for razor Cycles precision!)
# Local +X = Metacarpal -> Phalanx axis (Left = Metacarpal Head, Right = Proximal Phalanx Base)
JOINT_STAGE_ORIGIN = (6.00, 0.00, 1.20)
# Resting joint center at (6.00, 0.00, 1.20); metacarpal head center at X=-0.16, phalanx base center at X=+0.16
JOINT_GAP_REST = 0.032       # ~0.9 mm real -> scaled 3.2 cm in macro stage
JOINT_GAP_STRETCH = 0.098    # +2.0 mm traction widening -> 9.8 cm visual gap for crystal-clear cavitation bubble!
BUBBLE_MAX_RADIUS = 0.056    # Shimmering CO2 cavitation cavity at peak nucleation
BUBBLE_RESIDUAL_RADIUS = 0.026  # Post-collapse persistent bubble (Kawchuk 2015 + Chandran Suja 2018!)

# Stage C (Beat 6): Side-by-Side 60-Year Left vs Right Hand X-Ray Comparison (Dr. Donald Unger study)
DUAL_STAGE_ORIGIN = (-6.00, 0.00, 1.15)
DUAL_LEFT_HAND_POS = (-6.16, 0.00, 1.15)
DUAL_RIGHT_HAND_POS = (-5.84, 0.00, 1.15)

# V14 Action-First Plaque Discipline:
# Beat 1 (Hook) & Beat 4 (Climax Crack) have ZERO floating 3D plaques (f/2.0-2.1 pure cinema bokeh!).
# Only 4 concise 1-3 word dark-obsidian plaques on dedicated scientific diagram beats (f/7.5-8.0).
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
    """Beat 1 finger flexion progress (0=relaxed -> 1=taut knuckle press, then subtle settle)."""
    t_press = smootherstep(35.0, 215.0, f)
    micro_pulse = 0.04 * math.sin(max(0.0, f - 180.0) * 0.14) if f > 180.0 else 0.0
    return clamp(t_press + micro_pulse, 0.0, 1.0)


def xray_sweep_at(f: float) -> float:
    """Beat 1 skin-to-Fresnel-X-ray sweep (0=photoreal skin -> 1=hollow ice-cyan X-ray showing intact bones)."""
    return smootherstep(132.0, 245.0, f)


def joint_gap_at(f: float) -> float:
    """
    Macro MCP joint separation distance in meters (Stage B):
      - Beat 2 (286..610): resting narrow synovial pocket (0.032 m) with tiny micro-breathing.
      - Beat 3 (611..930): progressive traction pull widening gap sharply at tribonucleation (f=825).
      - Beat 4 (931..1255): holds stretched during 0.08x slow-mo collapse (f=1050), then rebounds slightly.
      - Beat 5 (1256..1540): relaxes partway as residual gas slowly dissolves.
    """
    if f < 610.0:
        return JOINT_GAP_REST + 0.002 * math.sin(f * 0.04)
    if f < 825.0:
        # Elastic capsule resistance before snap separation
        u = smootherstep(635.0, 825.0, f)
        return lerp(JOINT_GAP_REST, JOINT_GAP_REST + 0.024, u)
    if f < 950.0:
        # Tribonucleation abrupt separation (Kawchuk 2015: ~310 ms snap!)
        u = smootherstep(825.0, 885.0, f)
        return lerp(JOINT_GAP_REST + 0.024, JOINT_GAP_STRETCH, u)
    if f < 1140.0:
        # Tiny recoil jitter right at partial bubble collapse (f=1050)
        recoil = -0.009 * math.exp(-0.07 * max(0.0, f - 1050.0)) * math.sin(max(0.0, f - 1050.0) * 0.55) if f >= 1050.0 else 0.0
        return JOINT_GAP_STRETCH + recoil
    # Beat 5 gradual relaxation while residual bubble persists
    u_rel = smootherstep(1180.0, 1460.0, f)
    return lerp(JOINT_GAP_STRETCH, JOINT_GAP_REST + 0.028, u_rel)


def bubble_state_at(f: float) -> dict[str, float]:
    """
    Verified Kawchuk 2015 + Chandran Suja & Barakat 2018 cavitation bubble physics:
      - f < 825: no macroscopic bubble yet (gas still dissolved in synovial fluid).
      - 825..1038: rapid tribonucleation cavity growth to BUBBLE_MAX_RADIUS (0.056 m).
      - 1038..1055: violent microsecond PARTIAL COLLAPSE (shrinks rapidly with damped high-freq oscillation,
                    firing acoustic shockwave at f=1050!).
      - 1055..1255: settles into a persistent residual gas cavity (~0.032 m) — NEVER vanishes instantly!
      - 1256..1540: 20-minute refractory dissolve timelapse — shrinks smoothly down to 0.004 m.
    """
    if f < 822.0:
        return {"radius": 0.0001, "visible": 0.0, "glow": 0.0, "collapse_impulse": 0.0, "dissolve_u": 0.0}
    if f < 1038.0:
        u_grow = smootherstep(825.0, 965.0, f)
        shimmer = 1.0 + 0.035 * math.sin((f - 825.0) * 0.25)
        r = lerp(0.003, BUBBLE_MAX_RADIUS, u_grow) * shimmer
        return {"radius": r, "visible": 1.0, "glow": lerp(0.4, 1.35, u_grow), "collapse_impulse": 0.0, "dissolve_u": 0.0}
    if f < 1135.0:
        # Violent partial collapse peaking at f=1050 (Chandran Suja & Barakat 2018!)
        dt = f - 1038.0
        if f <= 1050.0:
            u_c = smootherstep(1038.0, 1050.0, f)
            r = lerp(BUBBLE_MAX_RADIUS, 0.021, u_c)
            imp = u_c
        else:
            dt_post = f - 1050.0
            ring = 0.011 * math.exp(-0.085 * dt_post) * math.cos(dt_post * 0.72)
            r = max(0.018, BUBBLE_RESIDUAL_RADIUS + 0.007 + ring)
            imp = math.exp(-0.09 * dt_post)
        glow = 1.35 + 2.40 * imp
        return {"radius": r, "visible": 1.0, "glow": glow, "collapse_impulse": imp, "dissolve_u": 0.0}
    # Beat 5: 20-minute refractory period dissolve timelapse
    u_dis = smootherstep(1275.0, 1525.0, f)
    r = lerp(BUBBLE_RESIDUAL_RADIUS + 0.006, 0.005, u_dis)
    glow = lerp(1.05, 0.25, u_dis)
    return {"radius": r, "visible": 1.0 if r > 0.003 else 0.0, "glow": glow, "collapse_impulse": 0.0, "dissolve_u": u_dis}


def shockwave_ring_state(f: float, ring_idx: int) -> dict[str, float]:
    """5 delicate translucent cyan toroidal acoustic shockwave rings radiating from f=1050 collapse."""
    t_start = 1050.0 + ring_idx * 4.5
    dur = 58.0
    if f < t_start or f > t_start + dur:
        return {"scale": 0.001, "alpha": 0.0, "visible": 0.0}
    u = (f - t_start) / dur
    sc = lerp(0.022, 0.28 + ring_idx * 0.032, 1.0 - (1.0 - u) ** 2.2)
    alpha = math.sin(math.pi * clamp(u, 0.0, 1.0)) ** 0.7 * (1.0 - 0.14 * ring_idx)
    return {"scale": sc, "alpha": clamp(alpha, 0.0, 1.0), "visible": 1.0}


def active_stage_at(f: float) -> str:
    if f <= BEATS["beat1"][1]:
        return "desk_hand"
    if f <= BEATS["beat5"][1]:
        return "macro_joint"
    return "dual_hands"
