"""eod_contract.py — Episode #18 `how-bomb-disposal-suit-works` Pure-Python SSOT (ZERO `bpy`, <= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-bomb-disposal-suit-works"
AUDIO_VERSION = "v1_bomb_disposal_suit_32s"
FPS = 60
TOTAL_FRAMES = 1920
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_concrete_pad": "concrete_floor_worn_001",
    "pbr_desert_ground": "aerial_rocks_04",
    "pbr_armor_plate": "Porcelain003",
    "pbr_parkerized_steel": "Metal009",
    "pbr_shrapnel_steel": "Metal032",
    "pbr_suit_fabric": "Fabric031",
    "pbr_kevlar_weave": "hessian_230",
    "pbr_ordnance_steel": "rusty_metal_02",
}

# Canonical World Coordinates (Mode C Sunlit Concrete Desert EOD Proving Pad; Pad Z=0, Tech @ X=0 facing +X)
PAD_Z = 0.0
TECH_POS: tuple[float, float, float] = (0.0, 0.0, 0.0)
TECH_HEIGHT_M = 1.84
TECH_CHEST_POS: tuple[float, float, float] = (0.205, 0.0, 1.30)
TECH_VISOR_POS: tuple[float, float, float] = (0.236, -0.015, 1.655)
TECH_CHEST_HIT_POS: tuple[float, float, float] = (0.227, -0.010, 1.321)
TECH_LUNGS_POS: tuple[float, float, float] = (0.02, 0.0, 1.32)
TECH_EARDRUM_Z = 1.63
TECH_EARDRUM_HALF_Y = 0.082
TECH_SAFE_STANDOFF_POS: tuple[float, float, float] = (-14.5, -1.15, 0.0)

# Live Explosive Ordnance Pedestal (+4.20 m ahead along +X) & EOD-9 Real Dimensions
BOMB_POS: tuple[float, float, float] = (4.20, 0.0, 0.85)
PEDESTAL_TOP_Z = 0.72
SUIT_MASS_LBS = 80.0
CHEST_PLATE_ANGLE_DEG = 20.0
VISOR_THICKNESS_MM = 28.0
BRAND_MARK = "EOD // GOYAL S MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (0.225, 0.0, 1.33)

# 4 Cinematic Beats (60 fps, 1920 frames = 32.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_SUIT_STRAPPING_DETONATION": (1, 510),
    "B2_KEVLAR_VISOR_DEFLECTION": (511, 1008),
    "B3_SUPERSONIC_PRESSURE_WAVE": (1009, 1680),
    "B4_SAFE_DISTANCE_PAYOFF": (1681, 1920),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_armor_strap_macro", 1, 104),
    ("1b_tech_faces_explosive", 105, 276),
    ("1c_detonation_nomex_flash", 277, 510),
    ("2a_kevlar_shrapnel_cutaway", 511, 738),
    ("2b_visor_chest_deflection", 739, 1008),
    ("3a_hidden_threat_buildup", 1009, 1239),
    ("3b_pressure_wave_xray_lungs", 1240, 1680),
    ("4_robot_safe_standoff_payoff", 1681, 1920),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (104, 510, 1680)

# Frame-Accurate Event Dictionary (Locked +/- 1f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "strap_buckle_clink": 12, "visor_latch_lock": 104, "blast_detonation": 295,
    "nomex_flash_block": 360, "thermal_flash_peak": 460, "kevlar_cutaway_open": 519,
    "kevlar_shrapnel_catch": 581, "kevlar_cutaway_close": 732, "visor_shard_ricochet": 767,
    "chest_plate_deflect": 860, "hidden_threat_swell": 1016, "bgm_silence_start": 1221,
    "bgm_resume": 1239, "pressure_wave_hit": 1239, "pressure_wave_pass": 1348,
    "xray_reveal_start": 1348, "lung_squeeze_peak": 1532, "eardrum_rupture_ring": 1621,
    "xray_fade_out": 1676, "robot_standoff_cut": 1681, "robot_servo_roll": 1692,
}

# Exact Director-Approved Verbatim Voiceover (95 words, en-US-BrianNeural @ +9%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_armor_face", "start_s": 0.08, "max_end_s": 4.48, "rate": "+9%",
     "text": "Strapping into 80 pounds of heavy armor, a bomb technician faces a live explosive."},
    {"id": "s2_nomex_flash", "start_s": 4.62, "max_end_s": 8.48, "rate": "+9%",
     "text": "When it blows, fire-resistant Nomex fabric blocks the blistering flash of heat."},
    {"id": "s3_kevlar_catch", "start_s": 8.64, "max_end_s": 12.24, "rate": "+9%",
     "text": "Woven Kevlar layers catch supersonic shrapnel before it can pierce skin."},
    {"id": "s4_visor_plate", "start_s": 12.40, "max_end_s": 16.74, "rate": "+9%",
     "text": "A thick visor and angled chest plate deflect bigger shards away from vital organs."},
    {"id": "s5_hidden_threat", "start_s": 16.92, "max_end_s": 20.34, "rate": "+9%",
     "text": "Yet even full armor cannot stop the explosion's deadliest hidden threat."},
    {"id": "s6_pressure_wave", "start_s": 20.65, "max_end_s": 23.98, "rate": "+9%",
     "text": "An invisible supersonic pressure wave passes straight through the suit."},
    {"id": "s7_lungs_eardrums", "start_s": 24.15, "max_end_s": 28.02, "rate": "+9%",
     "text": "Too close, and it violently squeezes air-filled lungs and ruptures eardrums."},
    {"id": "s8_safe_distance", "start_s": 28.20, "max_end_s": 31.65, "rate": "+9%",
     "text": "That is why bomb techs still rely on safe distance to survive."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (54, 210, 372, 624, 876, 1140, 1554, 1812)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)
def strap_lock_progress(f: float) -> float: return smoothstep(12.0, 104.0, f)


def suit_recoil_pitch_deg(f: float) -> float:
    """Upper-body Y-pitch (deg) about waist pivot: braced (+3.5) -> violent -18 deg blast stagger (295..480) & wind brace (+8.5 @ 1140) -> shock slam (-14.5)."""
    if 105.0 <= f <= 504.0:
        if f < 295.0:
            return 3.5 * smoothstep(105.0, 155.0, f)
        if f <= 324.0:
            return lerp(3.5, -18.2, smoothstep(295.0, 324.0, f))
        if f <= 445.0:
            dt = f - 324.0
            return -15.6 - 2.6 * math.exp(-dt / 54.0) * math.cos(dt * 0.19)
        return lerp(-15.6, 0.0, smoothstep(445.0, 502.0, f))
    if 767.0 <= f <= 800.0:
        u = clamp((f - 767.0) / 33.0, 0.0, 1.0)
        return -2.6 * math.sin(math.pi * (u ** 0.65)) * math.exp(-u * 1.4)
    if 860.0 <= f <= 896.0:
        u = clamp((f - 860.0) / 36.0, 0.0, 1.0)
        return -3.2 * math.sin(math.pi * (u ** 0.65)) * math.exp(-u * 1.5)
    if 1040.0 <= f < 1239.0:
        return 8.5 * smoothstep(1040.0, 1110.0, f)
    if 1239.0 <= f <= 1344.0:
        if f <= 1260.0:
            return lerp(8.5, -14.5, smoothstep(1239.0, 1260.0, f))
        dt = f - 1260.0
        env = 1.0 - smoothstep(1296.0, 1344.0, f)
        return (-9.2 - 5.3 * math.exp(-dt / 28.0) * math.cos(dt * 0.26)) * env
    return 0.0


def suit_recoil_shift(f: float) -> tuple[float, float]:
    """Waist-pivot (-X kickback, -Z knee-crouch absorption) in meters keeping boots 100% bolted flat on Z=0."""
    p = suit_recoil_pitch_deg(f)
    if p < 0.0:
        k = clamp(-p / 18.0, 0.0, 1.0)
        return (-0.105 * k, -0.072 * k)
    if p > 3.6:
        k_w = clamp((p - 3.5) / 5.0, 0.0, 1.0)
        return (0.042 * k_w, -0.048 * k_w)
    return (0.0, 0.0)


def suit_arm_guard_factor(f: float) -> float:
    """Reflexive forearm guard lift (0=braced ready -> 1=forearms thrown up shielding visor/chest during blast & Mach wind)."""
    if 295.0 <= f <= 504.0:
        return smoothstep(295.0, 316.0, f) * (1.0 - smoothstep(442.0, 500.0, f))
    if 1045.0 <= f <= 1344.0:
        wind_brace = 0.68 * smoothstep(1045.0, 1115.0, f) * (1.0 - smoothstep(1296.0, 1344.0, f))
        slam_guard = 0.92 * smoothstep(1239.0, 1255.0, f) * (1.0 - smoothstep(1296.0, 1344.0, f))
        return max(wind_brace, slam_guard)
    return 0.0


def suit_knee_crouch_factor(f: float) -> float:
    """Planted knee-crouch impact absorption morph weight (0..1) while boots remain flat at Z=0.000."""
    dx, dz = suit_recoil_shift(f)
    _ = dx
    return clamp(-dz / 0.072, 0.0, 1.0)


def blast_fireball_radius(f: float) -> float:
    """AgX amber-gold & volcanic-soot explosive fireball radius (m) expanding from BOMB_POS on detonation (f=295)."""
    f0 = float(EV["blast_detonation"])
    if f < f0: return 0.0
    if f <= 510.0:
        u = clamp((f - f0) / max(1.0, 510.0 - f0), 0.0, 1.0)
        return 0.25 + 4.15 * (1.0 - (1.0 - u) ** 2.45)
    return 4.40 * (1.0 - 0.55 * smoothstep(510.0, 980.0, f))


def thermal_flash_intensity(f: float) -> float:
    f0, f_pk = float(EV["blast_detonation"]), float(EV["thermal_flash_peak"])
    if f < f0 or f > 620.0: return 0.0
    return smoothstep(f0, f_pk, f) if f <= f_pk else (1.0 - smoothstep(f_pk, 620.0, f))


def nomex_cutaway_peel(f: float) -> float:
    if f < 511.0 or f > 738.0: return 0.0
    if f <= 558.0: return smoothstep(511.0, 558.0, f)
    return 1.0 if f <= 700.0 else (1.0 - smoothstep(700.0, 738.0, f))


def kevlar_shrapnel_state(f: float) -> dict[str, float]:
    """Deterministic supersonic shrapnel flight X (m) & woven Kevlar fiber tent bulge (m) on flush chest plate."""
    f_open, f_hit = float(EV["kevlar_cutaway_open"]), float(EV["kevlar_shrapnel_catch"])
    x_hit, z_hit = 0.220, 1.277
    if f < f_open: return {"x": 2.05, "z": z_hit, "bulge_m": 0.0, "caught": 0.0}
    if f < f_hit:
        u = clamp((f - f_open) / max(1.0, f_hit - f_open), 0.0, 1.0)
        return {"x": lerp(2.05, x_hit, u), "z": z_hit, "bulge_m": 0.0, "caught": 0.0}
    u_c = clamp((f - f_hit) / 52.0, 0.0, 1.0)
    bulge = 0.024 * math.sin(math.pi * min(1.0, u_c * 1.15)) + 0.009 * smoothstep(0.0, 1.0, u_c)
    return {"x": x_hit - bulge, "z": z_hit, "bulge_m": bulge, "caught": 1.0}


def shard_ricochet_state(f: float) -> dict[str, Any]:
    """Deterministic razor-sharp dark-steel splinters deflecting off 28mm visor & flush chest plate (`TECH_CHEST_HIT_POS`)."""
    fv, fc = float(EV["visor_shard_ricochet"]), float(EV["chest_plate_deflect"])
    ch_hit = TECH_CHEST_HIT_POS
    if f < fv - 36.0: v_pos, v_hit = (2.80, -0.04, 1.64), 0.0
    elif f <= fv:
        v_pos, v_hit = lerp3((2.80, -0.04, 1.64), TECH_VISOR_POS, clamp((f - (fv - 36.0)) / 36.0, 0.0, 1.0)), 0.0
    else:
        u = clamp((f - fv) / 56.0, 0.0, 1.0)
        v_pos, v_hit = lerp3(TECH_VISOR_POS, (1.15, -0.68, 2.55), u), math.exp(-u * 3.2)
    if f < fc - 44.0: c_pos, c_hit = (3.10, 0.05, 1.32), 0.0
    elif f <= fc:
        c_pos, c_hit = lerp3((3.10, 0.05, 1.32), ch_hit, clamp((f - (fc - 44.0)) / 44.0, 0.0, 1.0)), 0.0
    else:
        u = clamp((f - fc) / 62.0, 0.0, 1.0)
        c_pos, c_hit = lerp3(ch_hit, (0.86, -0.58, 1.34), u), math.exp(-u * 2.4)
    return {"visor_pos": v_pos, "visor_spark": v_hit, "chest_pos": c_pos, "chest_spark": c_hit}


def pressure_wave_state(f: float) -> dict[str, float]:
    """Single hyper-clean grounded supersonic Mach shock front + concrete dust scour (faded to 0 by f=1346)."""
    f_pre, f0, f_end = 1040.0, float(EV["pressure_wave_hit"]), 1347.0
    if f < f_pre or f > f_end:
        return {"active": 0.0, "radius_m": 0.0, "front_x": 2.80, "opacity": 0.0, "dust_op": 0.0}
    if f < f0:
        u_pre = clamp((f - f_pre) / max(1.0, f0 - f_pre), 0.0, 1.0)
        front_x = clamp(lerp(1.95, 0.14, u_pre ** 0.74), -0.35, 2.80)
        op_pre = 0.96 * smoothstep(0.0, 0.10, u_pre)
        dust_op = 0.94 * smoothstep(0.04, 0.22, u_pre)
        return {"active": 1.0, "radius_m": clamp(BOMB_POS[0] - front_x, 0.55, 3.35), "front_x": front_x,
                "opacity": op_pre, "dust_op": dust_op}
    u = clamp((f - f0) / max(1.0, f_end - f0), 0.0, 1.0)
    front_x = clamp(lerp(0.14, -0.45, smoothstep(0.0, 0.72, u)), -0.45, 2.80)
    opacity = (1.0 - smoothstep(0.50, 0.96, u)) * (1.0 - smoothstep(1325.0, 1346.0, f))
    dust_op = 0.96 * (1.0 - smoothstep(0.45, 0.96, u)) * (1.0 - smoothstep(1325.0, 1346.0, f))
    return {"active": 1.0 if opacity > 0.001 else 0.0, "radius_m": clamp(BOMB_POS[0] - front_x, 0.55, 3.65),
            "front_x": front_x, "opacity": opacity, "dust_op": dust_op}


def suit_xray_factor(f: float) -> float:
    f_in, f_out = float(EV["xray_reveal_start"]), float(EV["xray_fade_out"])
    if f < f_in or f > f_out: return 0.0
    return smoothstep(f_in, f_in + 32.0, f) * (1.0 - smoothstep(f_out - 24.0, f_out, f))


def lung_compression(f: float) -> float:
    fp = float(EV["lung_squeeze_peak"])
    if f < fp - 54.0 or f > 1680.0: return 0.0
    if f <= fp: return smoothstep(fp - 54.0, fp, f)
    return clamp(math.exp(-(f - fp) / 72.0) * (0.85 + 0.15 * math.cos((f - fp) * 0.28)), 0.0, 1.0)


def eardrum_vibration(f: float) -> float:
    fr = float(EV["eardrum_rupture_ring"])
    if f < 1495.0 or f > 1676.0: return 0.0
    env = (0.55 + 0.45 * smoothstep(1495.0, fr, f)) if f < fr else math.exp(-max(0.0, f - fr) / 52.0)
    return env * math.sin((f - fr) * 1.45)


def robot_pose_at(f: float) -> dict[str, float]:
    if f < 1681.0: return {"x": 1.60, "y": 0.0, "z": 0.0, "arm_pitch_deg": 18.0, "wheel_rad": 0.0}
    u = clamp((f - 1681.0) / max(1.0, float(TOTAL_FRAMES - 1681)), 0.0, 1.0)
    x = lerp(2.15, 2.86, smoothstep(0.0, 1.0, u))
    return {"x": x, "y": 0.0, "z": 0.0, "arm_pitch_deg": lerp(18.0, 36.0, smoothstep(0.12, 0.90, u)), "wheel_rad": (x - 2.15) / 0.18}


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Shot 1A (1..104): Macro Mute Test — flush ceramic plate, anti-reflective 28mm visor & "EOD // GOYAL S MO"
    (1.0,    ( 1.20, -1.78, 1.38), ( 0.14, 0.0, 1.36), 48.0, 16.0, -1.0),
    (104.0,  ( 1.14, -1.72, 1.40), ( 0.14, 0.0, 1.37), 47.0, 16.0, -0.5),
    # Shot 1B-1C (105..510): Tighter Beat 1B (29.5mm ordnance + red LED) -> dramatic grounded blast stagger (28.0mm)
    (105.0,  (-3.55, -3.72, 1.08), ( 1.44, 0.0, 1.03), 29.2,  8.0,  0.0),
    (276.0,  (-3.46, -3.66, 1.06), ( 1.46, 0.0, 1.03), 29.5,  8.0,  0.3),
    (372.0,  (-3.42, -3.82, 1.08), ( 1.50, 0.0, 1.10), 28.0,  8.0, -0.8),
    (510.0,  (-3.36, -3.80, 1.08), ( 1.48, 0.0, 1.10), 28.0,  8.0, -0.4),
    # Shot 2A-2B (511..1008): Tight CNC Kevlar macro (68mm f/22) -> seals 100% -> 56mm visor & chest-plate ricochet
    (511.0,  ( 0.88, -0.94, 1.30), ( 0.19, 0.0, 1.30), 66.0, 20.0,  0.5),
    (624.0,  ( 0.86, -0.92, 1.30), ( 0.19, 0.0, 1.30), 68.0, 22.0,  0.6),
    (738.0,  ( 1.02, -1.48, 1.44), ( 0.18, 0.0, 1.43), 54.0, 18.0,  0.2),
    (876.0,  ( 1.00, -1.42, 1.44), ( 0.19, 0.0, 1.44), 56.0, 20.0, -0.5),
    (1008.0, ( 1.55, -3.52, 1.24), ( 0.62, 0.0, 1.22), 33.0, 12.0, -0.2),
    # Shot 3A-3B (1009..1680): Single hyper-clean Mach shock front (33.5mm) -> Tight 76mm NIH anatomy X-ray (zero thigh cutoff!)
    (1140.0, ( 1.62, -3.55, 1.18), ( 0.65, 0.0, 1.20), 33.5, 11.0,  0.0),
    (1239.0, ( 1.52, -3.38, 1.20), ( 0.56, 0.0, 1.24), 33.5, 12.0, -0.4),
    (1348.0, ( 1.44, -2.68, 1.47), ( 0.04, 0.0, 1.46), 74.0, 22.0, -0.2),
    (1554.0, ( 1.38, -2.56, 1.48), ( 0.03, 0.0, 1.47), 78.0, 22.0,  0.3),
    (1635.0, ( 1.34, -2.50, 1.50), ( 0.03, 0.0, 1.49), 78.0, 22.0,  0.2),
    (1680.0, ( 1.42, -2.64, 1.47), ( 0.04, 0.0, 1.46), 75.0, 22.0,  0.0),
    # Shot 4 (1681..1920): 32mm low-angle 3/4 track — hero multi-mat robot center-left, scorched pedestal right-midground, safe tech upper-left!
    (1681.0, ( 3.92, -5.35, 1.04), ( 2.88, 0.0, 0.58), 31.5,  9.0,  0.0),
    (1812.0, ( 3.85, -5.22, 1.02), ( 2.98, 0.0, 0.58), 32.0,  9.0,  0.2),
    (1920.0, ( 3.80, -5.10, 1.00), ( 3.08, 0.0, 0.58), 32.5,  9.0,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts at 104, 510, 1680)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 104.0: knots = tuple(k for k in _CAM_KNOTS if k[0] <= 104.0)
    elif f <= 510.0: knots = tuple(k for k in _CAM_KNOTS if 105.0 <= k[0] <= 510.0)
    elif f <= 1680.0: knots = tuple(k for k in _CAM_KNOTS if 511.0 <= k[0] <= 1680.0)
    else: knots = tuple(k for k in _CAM_KNOTS if k[0] >= 1681.0)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 5.6, 22.0)
    if 511.0 <= f <= 738.0: fstop = max(fstop, 20.0)
    elif 1340.0 <= f <= 1680.0: fstop = max(fstop, 22.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    if f <= 104.0: return ((-0.08, -0.22, 1.12), (0.31, 0.22, 1.56))
    if f <= 510.0: return ((-0.32, -0.45, 0.05), (4.35, 0.45, 1.86))
    if f <= 738.0: return ((0.15, -0.105, 1.19), (0.26, 0.105, 1.42))
    if f <= 1008.0: return ((0.08, -0.16, 1.24), (0.38, 0.16, 1.66))
    if f <= 1239.0: return ((-0.18, -0.30, 0.72), (1.38, 0.30, 1.76))
    if f <= 1680.0: return ((-0.16, -0.22, 1.18), (0.22, 0.22, 1.74))
    rp = robot_pose_at(f)
    return ((rp["x"] - 0.44, -0.44, 0.0), (rp["x"] + 0.44, 0.44, 0.94))
