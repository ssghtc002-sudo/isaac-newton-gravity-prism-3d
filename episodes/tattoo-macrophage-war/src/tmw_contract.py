"""
tmw_contract.py — Pure-Python Single Source of Truth (SSOT, ZERO `bpy`)
Episode: `tattoo-macrophage-war` — "Your Skin Sheds Every 30 Days — So Why Is a Tattoo Permanent?"
"""
from __future__ import annotations

import math, os, sys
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
from studio_animation import clamp, ease_anticipation_overshoot, lerp, smootherstep, smoothstep  # noqa: E402
from studio_camera_presets import CameraPose, shot_cutaway_orbit, shot_macro_push_in, shot_whip_pan_loop  # noqa: E402

# ── Core Render, Sensor & Verified Real Asset Constants ─────────────────────
EPISODE_SLUG = "tattoo-macrophage-war"
EPISODE_TITLE = "Your Skin Sheds Every 30 Days — So Why Is a Tattoo Permanent?"
FPS, TOTAL_FRAMES, DURATION_S, AUDIO_VERSION = 60, 1800, 30.0, "v1"
RES_W, RES_H, SENSOR_FIT = 1080, 1920, "VERTICAL"
SENSOR_H_EFF_MM, SENSOR_W_EFF_MM = 36.0, 20.25

ASSET_IDS: dict[str, str] = {
    "hdri_clinical": "hospital_room_2",
    "pbr_skin_pores": "leather_red_02",
    "pbr_metal_grip": "metal_plate",
    "printables_tattoo_grip": "488968",
    "blendkit_laser_nozzle": "86116550-5fbb-4891-b3a2-34323383250b",
}

# ── Stage 1: 100x Macro Skin Cross-Section Slab (X = 0 m) ───────────────────
STAGE1_ORIGIN: tuple[float, float, float] = (0.0, 0.0, 0.0)
SKIN_X_HALF, SKIN_Y_HALF, SKIN_CUT_Y = 0.26, 0.14, -0.14
HYPODERMIS_Z, DERMIS_Z, EPIDERMIS_Z = (-0.080, 0.000), (0.000, 0.165), (0.165, 0.200)
NEEDLE_X, NEEDLE_Y = 0.0, -0.1415
PEN_NOZZLE_TIP_Z, NEEDLE_REST_Z, NEEDLE_PUNCH_Z = 0.214, 0.216, 0.095
DERMAL_INK_Z, SURFACE_INK_Z = 0.098, 0.200

# ── Stage 2: 500x Microscopic Dermal Macrophage Arena (X = +40 m) ───────────
STAGE2_ORIGIN: tuple[float, float, float] = (40.0, 0.0, 0.0)
HERO_INK_POS: tuple[float, float, float] = (40.0, 0.0, 0.115)
LASER_NOZZLE_POS: tuple[float, float, float] = (40.0, 0.0, 0.370)
LYMPH_VESSEL_START: tuple[float, float, float] = (40.06, 0.02, 0.075)
LYMPH_VESSEL_END: tuple[float, float, float] = (40.26, 0.02, 0.025)
HERO_INK_RADIUS, SKIN_ROOF_Z, MACROPHAGE_RADIUS = 0.034, 0.245, 0.050

# ── Beats, Subshots, Hard Cuts & 60fps Events (1..1800) ─────────────────────
BEATS: dict[str, tuple[int, int]] = {
    "B1": (1, 300), "B2": (301, 600), "B3": (601, 900),
    "B4": (901, 1200), "B5": (1201, 1530), "B6": (1531, 1800),
}
SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A": (1, 78), "1B": (79, 192), "1C": (193, 300), "2A": (301, 450), "2B": (451, 600),
    "3A": (601, 750), "3B": (751, 900), "4A": (901, 1050), "4B": (1051, 1200),
    "5A": (1201, 1350), "5B": (1351, 1530), "6A": (1531, 1716), "6B": (1717, 1800),
}
# Continuous 1350->1351 (shatter pull-back); hard cut 1716->1717 returns Stage 2 (+40m) -> Stage 1 (0m).
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({78, 192, 300, 450, 600, 750, 900, 1050, 1200, 1530, 1716})

EV: dict[str, int] = {
    "needle_punch_start": 1, "needle_deep_peak": 52, "ink_deposit_1": 90,
    "cutaway_reveal": 195, "shed_wave_start": 310, "surface_ink_flake_off": 430,
    "shed_complete": 560, "m1_approach_start": 610, "m1_engulf_start": 700,
    "m1_engulf_complete": 785, "m1_strain_peak": 860, "m1_apoptosis_start": 945,
    "m1_burst_release": 1035, "m2_lunge_start": 1055, "m2_recapture_lock": 1140,
    "laser_charge_start": 1220, "bgm_silence_start": 1326, "laser_fire": 1338,
    "ink_shatter": 1348, "bgm_resume": 1350, "lymph_sweep_start": 1545,
    "lymph_drain_peak": 1650, "loop_whip_start": 1717,
}
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("needle_punch", EV["needle_deep_peak"], 22, 0.0014, 0.30),
    ("m1_burst", EV["m1_burst_release"], 14, 0.0016, 0.34),
    ("laser_recoil", EV["laser_fire"], 10, 0.0018, 0.36),
    ("ink_shatter", EV["ink_shatter"], 38, 0.0024, 0.32),
)

# ── 88-Word Broadcast Narration (0 overlap, ends <= 28.55s for 1.45s loop) ───
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {"id": "beat1", "start_s": 0.05, "end_s": 4.85, "rate": "+8%",
     "text": "Every thirty days your outer skin sheds away, yet a tattoo needle punches ink right past it."},
    {"id": "beat2", "start_s": 5.05, "end_s": 9.90, "rate": "+8%",
     "text": "Surface ink flakes off with dead skin, while deeper ink lands inside your stable dermis below."},
    {"id": "beat3", "start_s": 10.05, "end_s": 14.90, "rate": "+9%",
     "text": "Immune cells called macrophages rush in and swallow it, then stall because the ink is too huge."},
    {"id": "beat4", "start_s": 15.05, "end_s": 19.90, "rate": "+9%",
     "text": "Even when that cell dies and bursts open, a fresh neighbor lunges in and grabs the ink right back."},
    {"id": "beat5", "start_s": 20.05, "end_s": 25.35, "rate": "+10%",
     "text": "Only a picosecond laser breaks the loop, firing through skin to shatter those ink boulders into tiny dust."},
    {"id": "beat6", "start_s": 25.50, "end_s": 28.55, "rate": "+4%",
     "text": "Now macrophages flush it away, ending the relay that beats how"},
]


# ── Pure-Python Deterministic Kinematics ────────────────────────────────────

def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def pen_body_z_at(f: float) -> float:
    """Tattoo pen nozzle tip Z: ALWAYS stays safely above skin (`>= 0.212 m`), exact `f=1 == f=1800`."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if fi <= 192.0:
        vib = 0.0014 * math.sin(2.0 * math.pi * (fi - 1.0) / 11.0) * smoothstep(6.0, 24.0, fi) * (1.0 - smoothstep(182.0, 192.0, fi))
        settle = lerp(0.012, 0.0, smootherstep(1.0, 32.0, fi))
        return PEN_NOZZLE_TIP_Z + settle + vib
    if fi <= 242.0:
        return lerp(PEN_NOZZLE_TIP_Z, PEN_NOZZLE_TIP_Z + 0.068, smootherstep(192.0, 242.0, fi))
    if fi >= float(EV["loop_whip_start"]):
        return lerp(PEN_NOZZLE_TIP_Z + 0.042, PEN_NOZZLE_TIP_Z + 0.012, smootherstep(float(EV["loop_whip_start"]), float(TOTAL_FRAMES), fi))
    return PEN_NOZZLE_TIP_Z + 0.068


def needle_z_at(f: float) -> float:
    """Independent 7-needle piston tip Z (exact `f=1 == f=1800`, 5 brisk punches in 1B)."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    rest1 = PEN_NOZZLE_TIP_Z + 0.010
    if fi <= 52.0:
        return lerp(rest1, NEEDLE_PUNCH_Z, smootherstep(8.0, 52.0, fi))
    if fi <= 78.0:
        return lerp(NEEDLE_PUNCH_Z, 0.208, smootherstep(52.0, 78.0, fi))
    if fi <= 192.0:
        wave = 0.5 * (1.0 - math.cos(2.0 * math.pi * 5.0 * (fi - 78.0) / 114.0))
        return lerp(0.208, NEEDLE_PUNCH_Z, wave)
    if fi <= 242.0:
        return lerp(0.208, PEN_NOZZLE_TIP_Z + 0.066, smootherstep(192.0, 242.0, fi))
    if fi >= float(EV["loop_whip_start"]):
        return lerp(PEN_NOZZLE_TIP_Z + 0.040, rest1, smootherstep(float(EV["loop_whip_start"]), float(TOTAL_FRAMES), fi))
    return PEN_NOZZLE_TIP_Z + 0.066


def skin_indent_at(f: float) -> tuple[float, float]:
    """Return `(push_in, pull_up)` in `[0, 1]` driving elastic epidermal dimple & withdrawal tenting."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if fi <= 10.0 or fi >= 205.0:
        return (0.0, 0.0)
    z0, z1 = needle_z_at(max(1.0, fi - 1.0)), needle_z_at(fi)
    depth = clamp((0.202 - z1) / (0.202 - NEEDLE_PUNCH_Z), 0.0, 1.0)
    dz = z1 - z0
    push = (depth ** 0.72) * (1.0 if dz <= 0.0 else 0.72)
    pull = clamp(dz * 85.0, 0.0, 1.0) * smoothstep(0.115, 0.175, z1) * (1.0 - smoothstep(0.195, 0.214, z1))
    return (clamp(push, 0.0, 1.0), clamp(pull, 0.0, 0.85))


def shed_progress_at(f: float) -> float:
    """Epidermal shedding lift/drift progress `0.0 -> 1.0` across Beat 2."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if fi <= float(EV["shed_wave_start"]) or fi > 600.0:
        return 0.0
    if fi >= float(EV["shed_complete"]):
        return 1.0
    return smootherstep(float(EV["shed_wave_start"]), float(EV["shed_complete"]), fi)


def macrophage_m1_pos_at(f: float) -> tuple[float, float, float]:
    """Macrophage M1 world position on Stage 2 (`X = +40 m`)."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    p_start, p_touch = (39.845, 0.004, 0.118), (39.948, 0.002, 0.115)
    if fi <= float(EV["m1_approach_start"]):
        return p_start
    if fi <= float(EV["m1_engulf_start"]):
        return _lerp3(p_start, p_touch, smootherstep(float(EV["m1_approach_start"]), float(EV["m1_engulf_start"]), fi))
    if fi <= float(EV["m1_engulf_complete"]):
        return _lerp3(p_touch, HERO_INK_POS, smootherstep(float(EV["m1_engulf_start"]), float(EV["m1_engulf_complete"]), fi))
    if fi <= float(EV["m1_burst_release"]):
        env = smoothstep(785.0, 845.0, fi) * (1.0 - 0.35 * smoothstep(945.0, 1035.0, fi))
        return (HERO_INK_POS[0] + 0.0022 * env * math.sin(0.55 * (fi - 785.0)), HERO_INK_POS[1],
                HERO_INK_POS[2] + 0.0018 * env * math.cos(0.42 * (fi - 785.0)))
    return HERO_INK_POS


def m1_state_at(f: float) -> dict[str, Any]:
    """Full Macrophage M1 kinematic state: `pos`, `scale`, `alpha`, `engulf_t`, `fade_t`."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    engulf_t = smootherstep(float(EV["m1_engulf_start"]), float(EV["m1_engulf_complete"]), fi)
    apop_t = smootherstep(float(EV["m1_apoptosis_start"]), float(EV["m1_burst_release"]), fi)
    fade_t = smootherstep(float(EV["m1_burst_release"]), float(EV["m1_burst_release"] + 38), fi)
    strain = 0.045 * smoothstep(785.0, float(EV["m1_strain_peak"]), fi) * (1.0 - apop_t) * math.sin(0.32 * fi)
    scale = (1.0 + 0.06 * engulf_t + strain + 0.24 * apop_t) * (1.0 + 0.35 * fade_t)
    return {"pos": macrophage_m1_pos_at(fi), "scale": scale, "alpha": clamp(1.0 - fade_t, 0.0, 1.0),
            "engulf_t": engulf_t, "fade_t": fade_t}


def macrophage_m2_pos_at(f: float) -> tuple[float, float, float]:
    """Neighbor Macrophage M2 world position (lunge recapture -> laser hold -> lymph sweep)."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    p_wait = (40.175, -0.004, 0.118)
    if fi <= float(EV["m2_lunge_start"]):
        return p_wait
    if fi <= float(EV["m2_recapture_lock"]):
        u = (fi - float(EV["m2_lunge_start"])) / float(EV["m2_recapture_lock"] - EV["m2_lunge_start"])
        return _lerp3(p_wait, HERO_INK_POS, clamp(ease_anticipation_overshoot(u, 0.05, 0.04), 0.0, 1.05))
    if fi <= float(EV["ink_shatter"]):
        return HERO_INK_POS
    if fi <= float(EV["lymph_sweep_start"]):
        u = clamp((fi - float(EV["ink_shatter"])) / 60.0, 0.0, 1.0)
        return (HERO_INK_POS[0], HERO_INK_POS[1], HERO_INK_POS[2] - 0.009 * math.sin(math.pi * u) * math.exp(-2.8 * u))
    if fi <= 1605.0:
        return _lerp3(HERO_INK_POS, LYMPH_VESSEL_START, smootherstep(float(EV["lymph_sweep_start"]), 1605.0, fi))
    if fi <= 1716.0:
        return _lerp3(LYMPH_VESSEL_START, LYMPH_VESSEL_END, smootherstep(1605.0, 1716.0, fi))
    return LYMPH_VESSEL_END


def m2_state_at(f: float) -> dict[str, Any]:
    """Full Macrophage M2 kinematic state: `pos`, `scale`, `alpha`, `engulf_t`, `sweep_t`."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    engulf_t = smootherstep(float(EV["m2_lunge_start"] + 25), float(EV["m2_recapture_lock"]), fi)
    sweep_t = smootherstep(float(EV["lymph_sweep_start"]), 1716.0, fi)
    pulse = 0.14 * math.exp(-0.08 * max(0.0, fi - float(EV["ink_shatter"]))) if fi >= float(EV["ink_shatter"]) else 0.0
    scale = lerp(1.0 + 0.05 * engulf_t + pulse, 0.72, sweep_t)
    alpha = clamp(1.0 - 0.18 * smoothstep(1665.0, 1716.0, fi), 0.0, 1.0)
    return {"pos": macrophage_m2_pos_at(fi), "scale": scale, "alpha": alpha, "engulf_t": engulf_t, "sweep_t": sweep_t}


def laser_pulse_intensity_at(f: float) -> float:
    """Razor-sharp `1064 nm` picosecond laser flash peaking at `EV['laser_fire']..EV['ink_shatter']+6`."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    f_chg, f_fire, f_shat = float(EV["laser_charge_start"]), float(EV["laser_fire"]), float(EV["ink_shatter"])
    if fi < f_chg or fi > f_shat + 18.0:
        return 0.0
    if fi < f_fire:
        return 0.18 * smoothstep(f_chg, f_fire, fi)
    if fi <= f_shat + 6.0:
        return 1.0
    return 1.0 - smootherstep(f_shat + 6.0, f_shat + 18.0, fi)


def shatter_progress_at(f: float) -> float:
    """Ink boulder Voronoi fragmentation (`0.0 -> 0.70`) & lymphatic sweep (`0.70 -> 1.0`)."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    f_shat = float(EV["ink_shatter"])
    if fi < f_shat or fi > 1716.0:
        return 0.0
    if fi <= 1530.0:
        u = clamp((fi - f_shat) / float(1530.0 - f_shat), 0.0, 1.0)
        return 0.70 * (1.0 - (1.0 - u) ** 2.6)
    return lerp(0.70, 1.0, smootherstep(1530.0, 1716.0, fi))


# ── 9:16 Cinema Camera Choreography (180-deg Axis, Macro-DoF Safe, 0.0 Loop) ─

def _pose_5a(fi: float) -> CameraPose:
    t = smootherstep(1201.0, 1350.0, fi)
    tgt = (40.0, 0.0, lerp(0.235, 0.130, t))
    cam = (lerp(39.92, 39.97, t), lerp(-0.86, -0.78, t), lerp(0.32, 0.21, t))
    return (cam, tgt, lerp(42.0, 44.0, t), 7.1, math.dist(cam, tgt), lerp(0.0, -4.0, t))


def _pose_6a(fi: float) -> CameraPose:
    t = smootherstep(1531.0, 1716.0, fi)
    tgt = (lerp(40.03, 40.16, t), 0.01, lerp(0.098, 0.058, t))
    cam = (lerp(39.98, 40.18, t), lerp(-0.88, -0.84, t), lerp(0.18, 0.16, t))
    return (cam, tgt, 42.0, 6.3, math.dist(cam, tgt), 0.0)


def camera_pose_at(f: float) -> CameraPose:
    """Canonical 6-tuple `(cam, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    fi = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if fi <= 78.0:  # 1A: Macro Mute Test — rotary pen hovering + 7-needle punching elastic skin
        return shot_macro_push_in((0.0, -0.11, 0.165), 0.72, 0.62, -12.0, 10.0, 46.0, 8.0, (fi - 1.0) / 77.0)
    if fi <= 192.0:  # 1B: Cutaway orbit — brisk 5-stroke needle piston & dermal ink wicking
        return shot_cutaway_orbit((0.0, -0.11, 0.145), 0.68, -16.0, 14.0, 7.5, 46.0, 8.0, (fi - 79.0) / 113.0)
    if fi <= 300.0:  # 1C: Cutaway reveal — pen lifts clear, 4-layer anatomical skin cutaway
        return shot_macro_push_in((0.0, -0.11, 0.125), 0.78, 0.68, 10.0, 7.0, 44.0, 8.0, (fi - 193.0) / 107.0)
    if fi <= 450.0:  # 2A: Epidermal shedding wave — paper-thin keratin sheets peeling off
        t = smootherstep(301.0, 450.0, fi)
        tgt = (lerp(-0.035, 0.035, t), -0.10, lerp(0.184, 0.194, t))
        cam = (lerp(-0.095, 0.085, t), lerp(-0.76, -0.72, t), lerp(0.285, 0.300, t))
        return (cam, tgt, 46.0, 8.0, math.dist(cam, tgt), 0.0)
    if fi <= 600.0:  # 2B: Spotless renewed epidermis vs permanent deep dermal pigment
        return shot_cutaway_orbit((0.0, -0.11, 0.135), 0.76, 16.0, -14.0, 8.5, 44.0, 8.0, (fi - 451.0) / 149.0)
    if fi <= 750.0:  # 3A: Stage 2 dermal cavern — amoebic macrophage M1 gliding to ink boulder
        return shot_cutaway_orbit((39.96, 0.0, 0.115), 0.78, -16.0, 10.0, 9.0, 46.0, 8.0, (fi - 601.0) / 149.0)
    if fi <= 900.0:  # 3B: Macro push-in — M1 pseudopods wrap boulder & stall on oversized ink
        return shot_macro_push_in(HERO_INK_POS, 0.72, 0.64, 12.0, 8.0, 46.0, 8.0, (fi - 751.0) / 149.0)
    if fi <= 1050.0:  # 4A: Apoptosis orbit — M1 swells, blebs & bursts open
        return shot_cutaway_orbit(HERO_INK_POS, 0.68, 16.0, -14.0, 10.0, 46.0, 8.0, (fi - 901.0) / 149.0)
    if fi <= 1200.0:  # 4B: Relay recapture — fresh M2 lunges from +X & swallows boulder
        return shot_macro_push_in((40.04, 0.0, 0.115), 0.78, 0.68, -12.0, 9.0, 46.0, 8.0, (fi - 1051.0) / 149.0)
    if fi <= 1350.0:  # 5A: Vertical tilt-down from clinical laser handpiece through skin roof -> blast
        return _pose_5a(fi)
    if fi <= 1530.0:  # 5B: Continuous pull-back CLIMAX — Voronoi shatter & double shock ring
        p_end: CameraPose = ((40.04, -0.92, 0.24), (40.01, 0.0, 0.115), 38.0, 6.3,
                             math.dist((40.04, -0.92, 0.24), (40.01, 0.0, 0.115)), 0.0)
        return shot_whip_pan_loop(_pose_5a(1350.0), p_end, (fi - 1350.0) / 180.0)
    if fi <= 1716.0:  # 6A: Stage 2 tracking reveal — M2 sweeps dust into lymph vessel
        return _pose_6a(fi)
    # 6B: Hard cut back to Stage 1 + C2 glide into exact Frame 1 (loop_err == 0.0)
    p_6b_start: CameraPose = ((0.12, -0.88, 0.25), (0.0, -0.11, 0.155), 42.0, 7.1,
                              math.dist((0.12, -0.88, 0.25), (0.0, -0.11, 0.155)), 0.0)
    return shot_whip_pan_loop(p_6b_start, camera_pose_at(1.0), (fi - 1717.0) / float(TOTAL_FRAMES - 1717))


# ── 8-Corner Framing & Macro-DoF Verification AABBs ─────────────────────────

def _aabb(c: tuple[float, float, float], hx: float, hy: float, hz: float) -> dict[str, Any]:
    return {"min": (c[0] - hx, c[1] - hy, c[2] - hz), "max": (c[0] + hx, c[1] + hy, c[2] + hz), "hero_pt": c}


def _aabb_2a(f: float) -> dict[str, Any]:
    t = smootherstep(301.0, 450.0, float(f))
    return _aabb((lerp(-0.035, 0.035, t), -0.10, lerp(0.184, 0.194, t)), 0.065, 0.030, 0.034)


def _aabb_5a(f: float) -> dict[str, Any]:
    t = smootherstep(1201.0, 1350.0, float(f))
    return _aabb((40.0, 0.0, lerp(0.235, 0.130, t)), 0.055, 0.034, 0.080)


def _aabb_5b(f: float) -> dict[str, Any]:
    t = smootherstep(1350.0, 1530.0, float(f))
    return _aabb((lerp(40.0, 40.01, t), 0.0, 0.115), lerp(0.055, 0.095, t), lerp(0.034, 0.044, t), lerp(0.055, 0.075, t))


def _aabb_6a(f: float) -> dict[str, Any]:
    t = smootherstep(1531.0, 1716.0, float(f))
    return _aabb((lerp(40.03, 40.16, t), 0.01, lerp(0.098, 0.058, t)), 0.090, 0.038, 0.052)


SUBSHOT_AABBS: dict[str, Any] = {
    "1A": _aabb((0.0, -0.11, 0.165), 0.048, 0.030, 0.052),
    "1B": _aabb((0.0, -0.11, 0.145), 0.052, 0.030, 0.052),
    "1C": _aabb((0.0, -0.11, 0.125), 0.072, 0.034, 0.065),
    "2A": _aabb_2a,
    "2B": _aabb((0.0, -0.11, 0.135), 0.068, 0.034, 0.062),
    "3A": _aabb((39.96, 0.0, 0.115), 0.082, 0.036, 0.050),
    "3B": _aabb(HERO_INK_POS, 0.050, 0.034, 0.050),
    "4A": _aabb(HERO_INK_POS, 0.056, 0.036, 0.056),
    "4B": _aabb((40.04, 0.0, 0.115), 0.082, 0.036, 0.050),
    "5A": _aabb_5a,
    "5B": _aabb_5b,
    "6A": _aabb_6a,
    "6B": _aabb((0.0, -0.11, 0.160), 0.052, 0.030, 0.052),
}
