"""flamethrower_contract.py — Episode #09 `how-flamethrower-works` Pure-Python SSOT (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-flamethrower-works"
AUDIO_VERSION = "v1_flamethrower_28s"
FPS = 60
TOTAL_FRAMES = 1680
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_dusk": "kloppenheim_06_puresky",
    "hdri_fallback": "industrial_sunset_02",
    "pbr_steel": "metal_plate_02",
    "pbr_tank_enamel": "green_metal_rust",
    "pbr_scorched": "rusty_metal_02",
    "pbr_concrete": "concrete_wall_006",
}

STAGED_ASSETS: dict[str, str] = {
    "wand": "flamethrower_wand_real.glb",
    "regulator": "pressure_regulator_valve_real.glb",
    "gauge": "pressure_gauge_real.glb",
    "brass_nozzle": "brass_torch_nozzle_real.glb",
    "flare_nozzle": "propane_torch_nozzle_real.glb",
    "barrier": "concrete_barrier_real.glb",
}

# Canonical World Coordinates (M2A1-7 along +X; range concrete slab Z=0.0m; cutaway faces -Y)
PACK_X, PACK_Z = -0.620, 1.350
N2_SPHERE_POS, N2_SPHERE_R = (-0.620, 0.020, 1.410), 0.092
TANK_L_POS, TANK_R_POS = (-0.825, 0.000, 1.350), (-0.415, 0.000, 1.350)
TANK_R, TANK_H = 0.088, 0.560
TANK_BOT_Z, TANK_TOP_Z = TANK_L_POS[2] - 0.5 * TANK_H, TANK_L_POS[2] + 0.5 * TANK_H
BRAND_MARK, BRAND_POS = "GOYAL S MO", (-0.415, -0.089, 1.350)

# Hose bolts into bottom manifold fitting at TANK_R and directly into rear brass swivel coupling at wand (0.000mm gap)
HOSE_START, HOSE_END = (-0.415, -0.012, 1.050), (0.022, 0.000, 1.260)
WAND_Z, VALVE_X, BARREL_X0, MUZZLE_X = 1.260, 0.145, 0.240, 0.920
BARREL_ID_M, BARREL_OD_M = 0.024, 0.036
FLARE_IGNITER_POS = (0.925, 0.000, 1.295)

RANGE_LENGTH_M = 30.480  # Exact 100 ft from muzzle (0.92m) -> target concrete wall at X=31.40m
WALL_X, WALL_HIT_Z = MUZZLE_X + RANGE_LENGTH_M, 1.120
WALL_WIDTH_M, WALL_HEIGHT_M = 8.400, 4.600
ARC_APEX_Z = WAND_Z

# 4 Cinematic Beats (60 fps, 1680 frames = 28.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_TRIGGER_HOOK": (1, 245),
    "B2_NITROGEN_ZERO_O2": (246, 714),
    "B3_GEL_VALVE_MUZZLE": (715, 1278),
    "B4_ARC_CONCRETE_PAYOFF": (1279, 1680),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_trigger_macro_to_backpack", 1, 245),
    ("2_nitrogen_twin_tanks_zero_o2", 246, 714),
    ("3_sticky_gel_barrel_muzzle_ignite", 715, 1278),
    ("4_arc_100ft_concrete_splash_burn", 1279, 1680),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voiceover & Real Foley)
EV: dict[str, int] = {
    "trigger_squeeze": 23,
    "valve_clack": 87,
    "gas_myth_reveal": 163,
    "nitrogen_valve_open": 348,
    "gauge_spike": 377,
    "nitrogen_push_peak": 462,
    "zero_o2_seal": 588,
    "gel_reveal": 762,
    "valve_open": 960,
    "gel_surge_start": 975,
    "bgm_silence_start": 1092,  # Exact 300ms digital BGM silence (18.20s..18.50s)
    "bgm_resume": 1110,
    "flare_pop": 1110,
    "muzzle_ignite": 1127,
    "wind_slice_start": 1310,
    "arc_apex": 1380,
    "concrete_splash": 1474,
    "gel_cling_burn": 1562,
    "outro_sizzle": 1644,
}

# Exact Director-Approved Verbatim Voiceover (84 words, en-US-BrianNeural @ +4%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_hook", "start_s": 0.08, "max_end_s": 3.96, "rate": "+4%",
     "text": "When you squeeze a flamethrower's trigger, you aren't actually spraying burning gas."},
    {"id": "s2_nitrogen", "start_s": 4.08, "max_end_s": 8.60, "rate": "+4%",
     "text": "Inside the backpack, pressurized nitrogen pushes down inside twin steel tanks."},
    {"id": "s3_zero_o2", "start_s": 8.72, "max_end_s": 11.78, "rate": "+4%",
     "text": "With zero oxygen, fuel can never burn inside the tanks."},
    {"id": "s4_gel_fuel", "start_s": 11.90, "max_end_s": 15.28, "rate": "+4%",
     "text": "Those tanks hold sticky, jelly-like fuel, not thin gasoline."},
    {"id": "s5_valve_rope", "start_s": 15.42, "max_end_s": 18.20, "rate": "+4%",
     "text": "Squeezing the valve shoots a dense rope straight through the barrel."},
    {"id": "s6_muzzle_flare", "start_s": 18.50, "max_end_s": 21.22, "rate": "+4%",
     "text": "At the muzzle, a blazing flare ignites that rushing stream."},
    {"id": "s7_arc_100ft", "start_s": 21.30, "max_end_s": 24.20, "rate": "+4%",
     "text": "Heavy gel slices through wind, arcing over a hundred feet."},
    {"id": "s8_concrete_stick", "start_s": 24.28, "max_end_s": 27.50, "rate": "+4%",
     "text": "When it splashes onto concrete, it sticks tight and keeps burning."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (72, 210, 420, 620, 840, 1040, 1170, 1520)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def trigger_pull_ratio(f: float) -> float:
    """Wand trigger depression [0..1]: initial hook demo squeeze (f=23..145) + live fire squeeze (f=960..1620)."""
    hook_pull = smoothstep(23.0, 87.0, f) * (1.0 - smoothstep(130.0, 174.0, f))
    live_pull = smoothstep(960.0, 975.0, f) * (1.0 - smoothstep(1590.0, 1635.0, f))
    return clamp(max(hook_pull, live_pull), 0.0, 1.0)


def valve_open_ratio(f: float) -> float:
    """Brass spring-loaded fuel poppet valve lift [0..1] synced to trigger squeeze."""
    hook_crack = 0.28 * smoothstep(32.0, 76.0, f) * (1.0 - smoothstep(126.0, 166.0, f))
    live_open = smoothstep(960.0, 975.0, f) * (1.0 - smoothstep(1596.0, 1638.0, f))
    return clamp(max(hook_crack, live_open), 0.0, 1.0)


def nitrogen_pressure_psi(f: float) -> float:
    """N2 sphere / regulated manifold pressure curve (0 -> 2000 PSI scale reading, spiking at f=377)."""
    if f < 348.0:
        return 260.0 * smoothstep(246.0, 348.0, f)
    ramp = smoothstep(348.0, 462.0, f)
    osc = 65.0 * math.sin((f - 377.0) * 0.18) * math.exp(-max(0.0, f - 377.0) / 80.0) if f >= 377.0 else 0.0
    return clamp(260.0 + 1490.0 * ramp + osc, 0.0, 1950.0)


def zero_o2_seal_glow(f: float) -> float:
    """Airtight zero-oxygen seal gasket emerald-cyan highlight intensity [0..1] peaking at f=620."""
    return clamp(smoothstep(540.0, 588.0, f) * (1.0 - smoothstep(668.0, 720.0, f)), 0.0, 1.0)


def tank_gel_level_z(f: float) -> float:
    """Honey-amber gel surface Z inside twin steel tanks (pushes downward under N2 head pressure when valve opens)."""
    full_z = TANK_BOT_Z + 0.58 * TANK_H
    empty_z = TANK_BOT_Z + 0.22 * TANK_H
    press_dip = 0.032 * smoothstep(370.0, 462.0, f)
    drain = smoothstep(970.0, 1610.0, f)
    return lerp(full_z - press_dip, empty_z, drain)


def barrel_gel_front_x(f: float) -> float:
    """Leading tip X of the dense honey-amber gel rope surging through the cutaway wand barrel (f=975..1110)."""
    if f <= 975.0:
        return VALVE_X
    if f <= 1110.0:
        u = clamp((f - 975.0) / 135.0, 0.0, 1.0)
        return lerp(VALVE_X, MUZZLE_X, 0.25 * u + 0.75 * smoothstep(0.0, 1.0, u))
    return MUZZLE_X


def flare_ignition_intensity(f: float) -> float:
    """Pyrotechnic muzzle flare spark/flame intensity [0..1]: pops at f=1110, blazes through f=1620."""
    if f < 1106.0:
        return 0.0
    pop = smoothstep(1106.0, 1114.0, f)
    flicker = 0.90 + 0.10 * math.sin(f * 0.95) * math.cos(f * 0.43)
    tail = 1.0 - smoothstep(1595.0, 1655.0, f)
    return clamp(pop * flicker * tail, 0.0, 1.0)


def gel_arc_point(u: float) -> tuple[float, float, float]:
    """Straight pressurized horizontal exit at muzzle (dz/du=0 at u=0) with natural downward ballistic droop."""
    u = clamp(u, 0.0, 1.0)
    x = lerp(MUZZLE_X, WALL_X, u)
    y = 0.12 * math.sin(math.pi * u) * (u ** 1.25)
    z_drop = (WAND_Z - WALL_HIT_Z) * (u ** 1.85)
    return (x, y, WAND_Z - z_drop)


def gel_jet_progress(f: float) -> tuple[float, float]:
    """Return `(u_tail, u_head)` in [0..1] along the 100-ft ballistic gel stream (exits f=1127, hits wall f=1474)."""
    if f < 1127.0:
        return (0.0, 0.0)
    u_head = clamp((f - 1127.0) / float(EV["concrete_splash"] - EV["muzzle_ignite"]), 0.0, 1.0)
    u_tail = clamp((f - 1605.0) / 65.0, 0.0, 1.0) if f > 1605.0 else 0.0
    return (u_tail, u_head)


def concrete_splash_state(f: float) -> dict[str, float]:
    """Concrete bunker impact splash radius, vertical cling drip offset, and sustained 2200K fire intensity."""
    if f < float(EV["concrete_splash"]):
        return {"radius_m": 0.0, "drip_m": 0.0, "burn_intensity": 0.0}
    dt = (f - float(EV["concrete_splash"])) / float(FPS)
    radius = 0.14 + 0.64 * (1.0 - math.exp(-dt / 0.38))
    drip = 0.44 * (1.0 - math.exp(-dt / 1.85))
    burn = clamp(smoothstep(1474.0, 1490.0, f) * (0.88 + 0.12 * math.sin(f * 0.72)), 0.0, 1.0)
    return {"radius_m": radius, "drip_m": drip, "burn_intensity": burn}


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
# Dynamic progression: 72 (f/5.4 valve macro) -> 210 (left-3/4 pack) -> 420 (right-3/4 push-in, subtitle-clear) -> 620 -> 840 -> 1040 -> 1170 -> 1520
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    (-0.04, -0.76, 1.28), ( 0.125, 0.004, 1.250), 54.0, 5.2,  1.0),
    (72.0,   (-0.04, -0.78, 1.28), ( 0.125, 0.004, 1.250), 54.0, 5.4,  0.6),
    (155.0,  (-0.52, -1.78, 1.38), (-0.36,  0.00, 1.32), 44.0, 4.4, -0.4),
    (210.0,  (-0.90, -1.96, 1.44), (-0.61,  0.00, 1.36), 44.0, 4.6, -0.9),
    (270.0,  (-0.74, -1.82, 1.42), (-0.62,  0.00, 1.32), 45.0, 4.8, -1.1),
    (420.0,  (-0.28, -1.68, 1.35), (-0.63,  0.00, 1.24), 46.5, 5.2, -1.5),
    (520.0,  (-0.68, -1.32, 1.44), (-0.75,  0.00, 1.38), 50.0, 5.2, -0.4),
    (620.0,  (-1.04, -1.04, 1.48), (-0.81,  0.00, 1.52), 56.0, 5.4,  0.8),
    (730.0,  (-0.96, -0.88, 1.44), (-0.825, 0.00, 1.32), 64.0, 5.8,  0.5),
    (840.0,  (-0.92, -0.82, 1.46), (-0.820, 0.00, 1.28), 66.0, 6.3,  0.3),
    (960.0,  ( 0.18, -0.82, 1.40), ( 0.24,  0.00, 1.26), 46.0, 4.8,  4.0),
    (1040.0, ( 0.84, -0.60, 1.48), ( 0.48,  0.00, 1.26), 38.0, 4.8, 11.5),
    (1110.0, ( 1.46, -1.52, 1.24), ( 1.12,  0.00, 1.26), 36.0, 4.6, -1.5),
    (1170.0, ( 1.74, -1.86, 1.18), ( 1.32,  0.00, 1.24), 34.0, 4.6, -2.5),
    (1245.0, ( 2.55, -3.45, 1.42), ( 2.85,  0.00, 1.25), 38.0, 4.6, -4.0),
    (1320.0, ( 8.80, -9.80, 1.68), (10.80,  0.04, 1.24), 40.0, 4.8,  0.5),
    (1395.0, (17.50, -10.50, 1.66), (18.80, 0.09, 1.20), 42.0, 5.0,  0.0),
    (1476.0, (27.60, -4.35, 1.38), (31.34,  0.00, 1.14), 46.0, 4.4, -0.8),
    (1520.0, (27.95, -3.70, 1.30), (31.34,  0.00, 1.08), 46.0, 4.4, -0.6),
    (1590.0, (28.15, -3.50, 1.28), (31.34,  0.00, 1.05), 48.0, 4.4, -0.3),
    (1680.0, (28.25, -3.40, 1.26), (31.34,  0.00, 1.04), 48.0, 4.4,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """Single-scene continuous 9:16 cinema camera pose (Catmull-Rom, zero void teleports)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    seg = next((i for i in range(len(_CAM_KNOTS) - 1) if f <= _CAM_KNOTS[i + 1][0]), len(_CAM_KNOTS) - 2)
    k0, k1 = _CAM_KNOTS[max(0, seg - 1)], _CAM_KNOTS[seg]
    k2, k3 = _CAM_KNOTS[seg + 1], _CAM_KNOTS[min(len(_CAM_KNOTS) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = clamp(_catmull(k0[3], k1[3], k2[3], k3[3], t), 28.0, 72.0)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 8.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero mechanical/pyro focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 120.0:
        return ((0.00, -0.05, 1.12), (0.24, 0.05, 1.34))
    if f <= 310.0:
        return ((-0.92, -0.12, 1.05), (-0.31, 0.12, 1.66))
    if f <= 520.0:
        return ((-0.92, -0.10, 1.05), (-0.33, 0.10, 1.66))
    if f <= 714.0:
        return ((-0.92, -0.10, 1.36), (-0.68, 0.10, 1.66))
    if f <= 885.0:
        return ((-0.92, -0.10, 1.07), (-0.73, 0.10, 1.58))
    if f <= 955.0:
        return ((-0.72, -0.10, 1.12), (0.24, 0.10, 1.48))
    if f <= 1110.0:
        gx = barrel_gel_front_x(f)
        return ((max(0.06, gx - 0.24), -0.07, 1.16), (min(0.96, gx + 0.22), 0.07, 1.36))
    if f <= 1278.0:
        return ((0.76, -0.22, 1.08), (1.72, 0.22, 1.48))
    if f <= 1465.0:
        _, uh = gel_jet_progress(f)
        px, py, pz = gel_arc_point(max(0.15, uh - 0.08))
        return ((px - 1.60, py - 0.50, pz - 0.70), (px + 1.60, py + 0.50, pz + 0.70))
    return ((30.92, -0.78, 0.45), (31.42, 0.78, 1.82))
