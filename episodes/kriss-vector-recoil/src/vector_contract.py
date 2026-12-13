"""vector_contract.py — Episode #8 KRISS Vector Super V Pure-Python SSOT (ZERO `bpy`, <= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "kriss-vector-recoil"
AUDIO_VERSION = "v3_vector_sync"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "studio_small_09",
    "hdri_file": "studio_small_09_4k.exr",
    "pbr_metal": "metal_plate",
    "pbr_concrete": "concrete_floor_worn_001",
    "pbr_steel": "brushed_metal",
}

# Canonical World Coordinates:
# KRISS Vector .45 ACP aligned along +X (stock -X, muzzle +X); low bore axis at Y=0, Z=0;
# Camera side = -Y (180-deg axis, sapphire-glass cutaway side housing faces camera at Y=-0.022m).
STOCK_REAR_X, RECEIVER_REAR_X, RECEIVER_FRONT_X = -0.340, -0.145, 0.115
BARREL_START_X, MUZZLE_X, WEAPON_LENGTH_M = 0.020, 0.245, 0.585
CHAMBER_X, BORE_Y, BORE_Z = 0.005, 0.0, 0.0
BORE_RADIUS_M, BULLET_RADIUS_M, BULLET_LEN_M = 0.00574, 0.00574, 0.0168
RECEIVER_HALF_W, TOP_RAIL_Z, LOWER_HOUSING_BOT_Z = 0.022, 0.068, -0.158
EJECT_PORT_POS = (-0.006, -0.023, 0.006)
GRIP_PIVOT_POS = (-0.115, 0.0, -0.020)

# Super V Recoil Mitigation System Coordinates (vertical track directly behind angled magwell)
BOLT_LOCK_X, BOLT_STROKE_X = -0.018, -0.056
BOLT_REAR_X = BOLT_LOCK_X + BOLT_STROKE_X  # -0.074m
SLIDER_PIVOT_POS = (-0.046, 0.0, -0.022)
SLIDER_REST_DEG, SLIDER_DEFLECT_DEG = 18.0, -48.0
CW_X, CW_Z_TOP, CW_TRAVEL_M = -0.034, -0.038, -0.072
CW_Z_BOT = CW_Z_TOP + CW_TRAVEL_M  # -0.110m (exact -0.072m vertical downward drop)
CW_HALF_H, CW_HALF_W = 0.018, 0.015
SPRING_FLOOR_Z = -0.156
SPRING_REST_LEN = (CW_Z_TOP - CW_HALF_H) - SPRING_FLOOR_Z  # 0.100m
MAG_TOP_POS, MAG_BOT_POS, MAG_CANT_DEG = (0.010, 0.0, -0.018), (0.062, 0.0, -0.225), 14.0

# Dark Tactical Ballistics Range Depth & In-World 3D Branding (ZERO 2D watermark, ZERO floating plaques)
HANGAR_RIG_Y_RANGE = (0.28, 1.40)
HANGAR_BOKEH_Y_RANGE = (1.80, 9.00)
BRAND_MARK = "GOYAL S MO SUPER-V"
BRAND_POS = (-0.020, -0.0232, 0.044)
CYCLIC_RPM = 1200

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_FLAT_SHOT": (1, 240),
    "B2_SUPERV_REVEAL": (241, 480),
    "B3_DOWNWARD_SLAM": (481, 740),
    "B4_BURST_TARGET": (741, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_exterior_flat_shot", 1, 240),
    ("2_sapphire_superv_reveal", 241, 480),
    ("3_slowmo_counterweight_slam", 481, 740),
    ("4_1200rpm_level_burst", 741, 960),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Locked Audio & Foley)
EV: dict[str, int] = {
    "shot1_fire": 42,
    "cam_reveal": 245,
    "shot2_ignite": 492,
    "bolt_rear_start": 516,
    "slider_deflect_down": 548,
    "counterweight_bottom": 632,
    "spring_rebound": 672,
    "bgm_silence_start": 735,
    "bgm_resume": 755,
    "burst_shot_1": 765,
    "burst_shot_2": 816,
    "burst_shot_3": 867,
}

# Beat 1 Immediate Nonstop Action: 4 crisp punchy recoil shots across f=16..238 (ZERO static idle pause!)
B1_FIRE_FRAMES: tuple[float, ...] = (16.0, 72.0, 138.0, 198.0)
B1_SHOT_COUNT = len(B1_FIRE_FRAMES)
HERO_SLOWMO_IDX = B1_SHOT_COUNT
BURST_START_IDX = HERO_SLOWMO_IDX + 1

# Blistering 1,200 RPM Beat 4 Rapid-Fire Burst: 22 violent strokes across f=748.0..926.5 (12.47..15.44s)
# Exact 8.5f period hits burst_shot_1 (765.0), burst_shot_2 (816.0), burst_shot_3 (867.0) with 0.0f drift!
BURST_PERIOD_F = 8.5
BURST_COUNT = 22
BURST_FIRE_FRAMES: tuple[float, ...] = tuple(748.0 + BURST_PERIOD_F * i for i in range(BURST_COUNT))

# Shot schedule: (shot_idx, f_fire, f_muzzle_exit, downrange_m_per_frame) — 27 total .45 ACP shots
SHOT_SPECS: tuple[tuple[int, float, float, float], ...] = (
    *((i, ff, ff + 3.0, 0.0185) for i, ff in enumerate(B1_FIRE_FRAMES)),
    (HERO_SLOWMO_IDX, 492.0, 568.0, 0.0040),
    *((BURST_START_IDX + i, ff, ff + 2.5, 0.0220) for i, ff in enumerate(BURST_FIRE_FRAMES)),
)

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_flat_shot", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
        "text": "Normal guns kick backward and flip upward—but the KRISS Vector cheats physics.",
    },
    {
        "id": "b2_superv_reveal", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
        "text": "Inside sits a slanted track called the Super V recoil reduction system.",
    },
    {
        "id": "b3_downward_slam", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
        "text": "Instead of slamming straight back, curved cams drive the counterweight straight down.",
    },
    {
        "id": "b4_burst_target", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
        "text": "Watch twelve hundred rounds a minute fire flat—zero muzzle climb.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 390,
    "outline_px": 4,
    "shadow_px": 2,
    "max_words": 3,
    "max_chars": 22,
    "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (20, 76, 298, 415, 555, 610, 845, 912)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)

def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def _pulse(f: float, f0: float, f_peak: float, f_hold: float, f_end: float) -> float:
    if f <= f0 or f >= f_end:
        return 0.0
    if f < f_peak:
        return smoothstep(f0, f_peak, f)
    return 1.0 if f <= f_hold else (1.0 - smoothstep(f_hold, f_end, f))

def _rapid_cycle(f: float, f0: float, lag: float = 0.0) -> float:
    t0 = f0 + lag
    return _pulse(f, t0, t0 + 2.3, t0 + 3.5, t0 + 7.9)


def _b1_max(f: float, lag: float = 0.0) -> float:
    """Crisp punchy Beat 1 Super-V strokes across all 4 immediate shots (f=16, 72, 138, 198)."""
    if f > 246.0:
        return 0.0
    best = 0.0
    for f0 in B1_FIRE_FRAMES:
        t0 = f0 + lag
        if t0 <= f <= t0 + 38.0:
            v = _pulse(f, t0, t0 + 7.5, t0 + 11.5, t0 + 36.0)
            if v > best:
                best = v
    return best


def _b2_demo(f: float, lag: float = 0.0, reb_lag: float = 0.0) -> float:
    """Asymmetric Beat 2 slow-mo Super-V demo: plunge (~85% @ f=298) -> dwell -> spring rebound (@ f=415)."""
    f0, f_pk, f_hold, f_end = 244.0 + lag, 312.0 + lag, 334.0 + reb_lag, 462.0 + reb_lag
    return 0.95 * _pulse(f, f0, f_pk, f_hold, f_end)


def _burst_max(f: float, lag: float = 0.0) -> float:
    if f < BURST_FIRE_FRAMES[0] - 1.0 or f > BURST_FIRE_FRAMES[-1] + 10.0:
        return 0.0
    best = 0.0
    for f0 in BURST_FIRE_FRAMES:
        if f0 - 0.5 <= f <= f0 + 10.0:
            v = _rapid_cycle(f, f0, lag=lag)
            if v > best:
                best = v
    return best


def superv_phase(f: float) -> float:
    """Master [0..1] Super-V downward counterweight stroke across Beats 1-4 (ZERO idle pauses)."""
    p_s2 = _pulse(f, 536.0, 632.0, 668.0, 730.0)
    return max(_b1_max(f, lag=1.5), _b2_demo(f, lag=6.0, reb_lag=-6.0), p_s2, _burst_max(f, lag=1.4))


def bolt_x(f: float) -> float:
    """Horizontal delayed-blowback bolt center X (m): -0.018 locked -> -0.074 full rearward stroke."""
    p_s2 = _pulse(f, 516.0, 616.0, 672.0, 730.0)
    u = max(_b1_max(f, lag=0.5), _b2_demo(f, lag=0.0, reb_lag=6.0), p_s2, _burst_max(f, lag=0.5))
    return BOLT_LOCK_X + BOLT_STROKE_X * u


def slider_angle_deg(f: float) -> float:
    """Articulated steel pivot slider arm angle (deg): +18.0 rest -> -48.0 full downward cam deflection."""
    p_s2 = _pulse(f, 526.0, 626.0, 670.0, 730.0)
    u = max(_b1_max(f, lag=1.0), _b2_demo(f, lag=3.0, reb_lag=0.0), p_s2, _burst_max(f, lag=1.0))
    return lerp(SLIDER_REST_DEG, SLIDER_DEFLECT_DEG, u)


def counterweight_z(f: float) -> float:
    """Heavy tungsten/steel counterweight vertical center Z (m): -0.038 top -> -0.110 bottom (-0.072m)."""
    return CW_Z_TOP + CW_TRAVEL_M * superv_phase(f)


def spring_scale_z(f: float) -> float:
    """Vertical coiled recoil spring Z scale [0.28..1.00], locked strictly to counterweight bottom face."""
    cw_bottom_z = counterweight_z(f) - CW_HALF_H
    return clamp((cw_bottom_z - SPRING_FLOOR_Z) / SPRING_REST_LEN, 0.25, 1.0)


def bullet_x(f: float, shot_idx: int = 0) -> float:
    """Dead-level .45 ACP copper bullet center X (m) across all 27 shots."""
    idx = int(clamp(float(shot_idx), 0.0, float(len(SHOT_SPECS) - 1)))
    _, f_fire, f_exit, v_free = SHOT_SPECS[idx]
    if f <= f_fire:
        return CHAMBER_X
    if f <= f_exit:
        u = (f - f_fire) / max(1e-6, f_exit - f_fire)
        return lerp(CHAMBER_X, MUZZLE_X, 0.30 * (u * u) + 0.70 * u)
    return MUZZLE_X + (f - f_exit) * v_free


def muzzle_flash(f: float) -> float:
    """Normalized [0..1] strobing AgX muzzle flash intensity across all 27 .45 ACP shots."""
    peak = 0.0
    for idx, _, f_exit, _ in SHOT_SPECS:
        if idx < B1_SHOT_COUNT:
            t0, t_pk, t_end = f_exit - 1.0, f_exit + 1.0, f_exit + 10.5
        elif idx == HERO_SLOWMO_IDX:
            t0, t_pk, t_end = f_exit - 6.0, f_exit + 4.0, f_exit + 28.0
        else:
            t0, t_pk, t_end = f_exit - 0.8, f_exit + 1.0, f_exit + 5.2
        if t0 < f < t_end:
            val = smoothstep(t0, t_pk, f) if f <= t_pk else (1.0 - smoothstep(t_pk, t_end, f))
            peak = max(peak, val)
    return clamp(peak, 0.0, 1.0)


def chamber_glow(f: float) -> float:
    """Normalized [0..1] molten amber-gold .45 ACP breech ignition glow inside cutaway chamber."""
    peak = 0.0
    for idx, f_fire, _, _ in SHOT_SPECS:
        dur = 48.0 if idx == HERO_SLOWMO_IDX else (14.0 if idx < B1_SHOT_COUNT else 5.8)
        if f_fire <= f <= f_fire + dur:
            t_pk = f_fire + (8.0 if idx == HERO_SLOWMO_IDX else (2.5 if idx < B1_SHOT_COUNT else 1.4))
            val = smoothstep(f_fire, t_pk, f) if f <= t_pk else (1.0 - smoothstep(t_pk, f_fire + dur, f))
            peak = max(peak, val)
    return clamp(peak, 0.0, 1.0)


def cutaway_open(f: float) -> float:
    """Sapphire-glass side cover reveal [0.0 smoked tactical showcase -> 1.0 crystal-clear open Super-V]."""
    return smoothstep(236.0, 282.0, f)


def selector_auto_deg(f: float) -> float:
    """Fire selector lever rotation (deg): 0 deg SEMI -> 45 deg FULL AUTO at f=738 (12.30s audio click)."""
    return 45.0 * smoothstep(736.0, 742.0, f)


def recoil_pitch_deg(f: float) -> float:
    """Micro laser-flat muzzle pitch ripple (<= 0.26 deg) proving Super-V downward recoil cancellation."""
    deg = 0.0
    for idx, f_fire, _, _ in SHOT_SPECS:
        dt = f - f_fire
        win = 40.0 if idx == HERO_SLOWMO_IDX else (28.0 if idx < B1_SHOT_COUNT else 9.0)
        if 0.0 < dt < win:
            amp = 0.24 if idx < B1_SHOT_COUNT else (0.16 if idx == HERO_SLOWMO_IDX else 0.14)
            decay = 0.16 if idx < B1_SHOT_COUNT else (0.12 if idx == HERO_SLOWMO_IDX else 0.34)
            freq = 0.30 if idx < B1_SHOT_COUNT else (0.24 if idx == HERO_SLOWMO_IDX else 0.72)
            deg += amp * math.exp(-dt * decay) * math.sin(dt * freq)
    return clamp(deg, -0.18, 0.28)


# Unique KRISS Vector One-Take Camera (100% Continuous Catmull-Rom, ZERO hard cuts):
# Low Front-3/4 Exterior Flat Shot -> Smooth Side Orbit & Sapphire Cutaway Push-In ->
# Vertical Crane Tracking Downward Counterweight Slam -> Tight Rapid-Fire Cutaway + Muzzle Showcase.
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.855, -0.458, -0.026), ( 0.098, 0.0, -0.056), 41.6, 8.0, -1.0),
    (76.0,  ( 0.862, -0.454, -0.028), ( 0.100, 0.0, -0.056), 41.8, 8.0, -0.6),
    (138.0, ( 0.720, -0.495, -0.034), ( 0.068, 0.0, -0.058), 41.2, 8.4,  0.0),
    (245.0, (-0.064, -0.538, -0.046), (-0.022, 0.0, -0.060), 42.5, 9.0,  1.4),
    (355.0, (-0.018, -0.496, -0.060), (-0.024, 0.0, -0.066), 43.8, 9.0,  0.2),
    (455.0, ( 0.044, -0.494, -0.048), (-0.012, 0.0, -0.062), 44.2, 9.0, -1.0),
    (555.0, (-0.030, -0.492, -0.064), (-0.024, 0.0, -0.070), 43.2, 9.0, -1.4),
    (632.0, (-0.034, -0.498, -0.080), (-0.026, 0.0, -0.078), 43.0, 9.0, -2.0),
    (735.0, ( 0.165, -0.538, -0.048), ( 0.020, 0.0, -0.058), 41.6, 8.5, -0.5),
    (845.0, ( 0.858, -0.456, -0.026), ( 0.098, 0.0, -0.056), 41.8, 7.8, -0.3),
    (960.0, ( 0.892, -0.452, -0.024), ( 0.106, 0.0, -0.056), 42.4, 7.6,  0.3),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous KRISS Vector One-Take Camera (Catmull-Rom, fstop 6.3..9.0, cam_y < 0)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots, seg = _CAM_KNOTS, len(_CAM_KNOTS) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 6.3, 9.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active mechanical focus AABB per beat for 8-corner 9:16 framing & subtitle clearance QA."""
    if f <= 240.0:
        u = smoothstep(85.0, 235.0, f)
        return ((lerp(-0.330, -0.086, u), -0.024, lerp(-0.180, -0.154, u)),
                (lerp(0.335, 0.050, u), 0.024, lerp(0.088, 0.044, u)))
    if f <= 480.0:
        return ((-0.086, -0.024, -0.154), (0.046, 0.024, 0.042))
    if f <= 740.0:
        cw_z = counterweight_z(f)
        return ((-0.086, -0.024, min(-0.148, cw_z - 0.036)), (0.042, 0.024, 0.032))
    u = smoothstep(741.0, 840.0, f)
    return ((lerp(-0.086, -0.330, u), -0.024, lerp(-0.154, -0.180, u)),
            (lerp(0.055, 0.335, u), 0.024, lerp(0.045, 0.088, u)))
