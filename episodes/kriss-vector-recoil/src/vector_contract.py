"""vector_contract.py — Episode #8 KRISS Vector Super V Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "kriss-vector-recoil"
AUDIO_VERSION = "v1_kriss_vector_recoil_16s"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "hangar_interior",
    "hdri_file": "hangar_interior_4k.exr",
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
EJECT_PORT_POS = (-0.008, -0.022, 0.004)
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

# Hangar Environment Depth & In-World 3D Branding (ZERO 2D watermark, ZERO floating plaques)
HANGAR_RIG_Y_RANGE = (0.28, 1.40)
HANGAR_BOKEH_Y_RANGE = (1.80, 9.00)
BRAND_MARK = "GOYAL S MO SUPER-V"
BRAND_POS = (-0.012, -0.023, 0.048)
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

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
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

# Shot schedule: (shot_idx, f_fire, f_muzzle_exit, downrange_m_per_frame)
SHOT_SPECS: tuple[tuple[int, float, float, float], ...] = (
    (0, 42.0, 56.0, 0.0085),
    (1, 492.0, 568.0, 0.0038),
    (2, 765.0, 781.0, 0.0020),
    (3, 816.0, 832.0, 0.0020),
    (4, 867.0, 883.0, 0.0020),
)

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_flat_shot", "start_s": 0.08, "max_end_s": 3.92, "rate": "+10%",
        "text": "Normal guns kick backward and flip your muzzle toward the sky — but the KRISS Vector breaks that rule.",
    },
    {
        "id": "b2_superv_reveal", "start_s": 4.02, "max_end_s": 7.88, "rate": "+4%",
        "text": "Inside its chunky frame sits a slanted steel track called the Super V system.",
    },
    {
        "id": "b3_downward_slam", "start_s": 7.98, "max_end_s": 12.18, "rate": "+8%",
        "text": "When the bolt slams backward, curved cams force a heavy steel counterweight straight down behind the magazine.",
    },
    {
        "id": "b4_burst_target", "start_s": 12.52, "max_end_s": 15.92, "rate": "+10%",
        "text": "By redirecting recoil straight down instead of up, twelve hundred rounds a minute stay dead on target.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 390,
    "outline_px": 4,
    "shadow_px": 2,
    "max_words": 4,
    "max_chars": 24,
    "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (18, 48, 285, 420, 555, 632, 818, 912)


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
    """Smooth [0..1] mechanical stroke pulse: rise f0->f_peak, dwell f_peak->f_hold, return f_hold->f_end."""
    if f <= f0 or f >= f_end:
        return 0.0
    if f < f_peak:
        return smoothstep(f0, f_peak, f)
    if f <= f_hold:
        return 1.0
    return 1.0 - smoothstep(f_hold, f_end, f)


def _burst_cycle(f: float, f0: float, lag: float = 0.0) -> float:
    """Crisp 1,200 RPM slow-mo Super-V cycle pulse (47 frames per round)."""
    return _pulse(f, f0 + lag, f0 + lag + 16.0, f0 + lag + 21.0, f0 + lag + 44.0)


def superv_phase(f: float) -> float:
    """Master [0..1] Super-V downward counterweight stroke phase across Shots 1, 2, and 3-round burst."""
    p_s1 = _pulse(f, 48.0, 68.0, 74.0, 112.0)
    p_s2 = _pulse(f, 536.0, 632.0, 668.0, 730.0)
    p_b1 = _burst_cycle(f, 765.0, lag=4.0)
    p_b2 = _burst_cycle(f, 816.0, lag=4.0)
    p_b3 = _burst_cycle(f, 867.0, lag=4.0)
    return max(p_s1, p_s2, p_b1, p_b2, p_b3)


def bolt_x(f: float) -> float:
    """Horizontal delayed-blowback bolt center X (m): -0.018 locked -> -0.074 full rearward stroke."""
    p_s1 = _pulse(f, 44.0, 64.0, 74.0, 110.0)
    p_s2 = _pulse(f, 516.0, 616.0, 672.0, 730.0)
    p_b1 = _burst_cycle(f, 765.0, lag=2.0)
    p_b2 = _burst_cycle(f, 816.0, lag=2.0)
    p_b3 = _burst_cycle(f, 867.0, lag=2.0)
    u = max(p_s1, p_s2, p_b1, p_b2, p_b3)
    return BOLT_LOCK_X + BOLT_STROKE_X * u


def slider_angle_deg(f: float) -> float:
    """Articulated steel pivot slider arm angle (deg): +18.0 rest -> -48.0 full downward cam deflection."""
    p_s1 = _pulse(f, 46.0, 66.0, 74.0, 111.0)
    p_s2 = _pulse(f, 526.0, 626.0, 670.0, 730.0)
    p_b1 = _burst_cycle(f, 765.0, lag=3.0)
    p_b2 = _burst_cycle(f, 816.0, lag=3.0)
    p_b3 = _burst_cycle(f, 867.0, lag=3.0)
    u = max(p_s1, p_s2, p_b1, p_b2, p_b3)
    return lerp(SLIDER_REST_DEG, SLIDER_DEFLECT_DEG, u)


def counterweight_z(f: float) -> float:
    """Heavy tungsten/steel counterweight vertical center Z (m): -0.038 top -> -0.110 bottom (-0.072m)."""
    return CW_Z_TOP + CW_TRAVEL_M * superv_phase(f)


def spring_scale_z(f: float) -> float:
    """Vertical coiled recoil spring Z scale [0.28..1.00], locked strictly to counterweight bottom face."""
    cw_bottom_z = counterweight_z(f) - CW_HALF_H
    return clamp((cw_bottom_z - SPRING_FLOOR_Z) / SPRING_REST_LEN, 0.25, 1.0)


def bullet_x(f: float, shot_idx: int = 0) -> float:
    """Dead-level .45 ACP copper bullet center X (m) for shot_idx in {0, 1, 2, 3, 4}."""
    idx = int(clamp(float(shot_idx), 0.0, float(len(SHOT_SPECS) - 1)))
    _, f_fire, f_exit, v_free = SHOT_SPECS[idx]
    if f <= f_fire:
        return CHAMBER_X
    if f <= f_exit:
        u = (f - f_fire) / max(1e-6, f_exit - f_fire)
        return lerp(CHAMBER_X, MUZZLE_X, 0.30 * (u * u) + 0.70 * u)
    return MUZZLE_X + (f - f_exit) * v_free


def muzzle_flash(f: float) -> float:
    """Normalized [0..1] muzzle flash & gas bloom intensity across all 5 .45 ACP shots."""
    peak = 0.0
    for idx, f_fire, f_exit, _ in SHOT_SPECS:
        t0 = f_exit - (1.5 if idx != 1 else 6.0)
        t_pk = f_exit + (1.5 if idx != 1 else 4.0)
        t_end = f_exit + (14.0 if idx != 1 else 28.0)
        if t0 < f < t_end:
            val = smoothstep(t0, t_pk, f) if f <= t_pk else (1.0 - smoothstep(t_pk, t_end, f))
            peak = max(peak, val)
    return clamp(peak, 0.0, 1.0)


def chamber_glow(f: float) -> float:
    """Normalized [0..1] molten amber-gold .45 ACP breech ignition glow inside cutaway chamber."""
    peak = 0.0
    for idx, f_fire, f_exit, _ in SHOT_SPECS:
        dur = 48.0 if idx == 1 else 16.0
        if f_fire <= f <= f_fire + dur:
            t_pk = f_fire + (8.0 if idx == 1 else 3.0)
            val = smoothstep(f_fire, t_pk, f) if f <= t_pk else (1.0 - smoothstep(t_pk, f_fire + dur, f))
            peak = max(peak, val)
    return clamp(peak, 0.0, 1.0)


def cutaway_open(f: float) -> float:
    """Sapphire-glass side housing reveal [0.0 opaque exterior -> 1.0 crystal-clear Super-V cutaway]."""
    return smoothstep(236.0, 282.0, f)


def recoil_pitch_deg(f: float) -> float:
    """Micro laser-flat muzzle pitch ripple (<= 0.32 deg) proving Super-V downward recoil cancellation."""
    deg = 0.0
    for idx, f_fire, _, _ in SHOT_SPECS:
        dt = f - f_fire
        if 0.0 < dt < 42.0:
            amp = 0.32 if idx != 1 else 0.18
            # Tiny initial upward nudge immediately canceled downward by counterweight inertia
            deg += amp * math.exp(-dt * 0.11) * math.sin(dt * 0.24)
    return clamp(deg, -0.20, 0.35)


# Unique KRISS Vector One-Take Camera (100% Continuous Catmull-Rom, ZERO hard cuts):
# Low Front-3/4 Exterior Flat Shot -> Smooth Side Orbit & Sapphire Cutaway Push-In ->
# Vertical Crane Tracking Downward Counterweight Slam -> Wide Level-Burst Hero Pull-Back.
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.320, -0.940, -0.026), ( 0.045, 0.0, -0.048), 36.0, 8.0, -1.8),
    (56.0,  ( 0.285, -0.910, -0.028), ( 0.048, 0.0, -0.048), 37.0, 8.0, -1.4),
    (155.0, ( 0.130, -0.820, -0.036), ( 0.015, 0.0, -0.054), 39.0, 8.0, -0.4),
    (245.0, (-0.012, -0.530, -0.048), (-0.018, 0.0, -0.062), 43.0, 9.0,  0.8),
    (360.0, (-0.024, -0.505, -0.052), (-0.022, 0.0, -0.064), 43.0, 9.0,  1.0),
    (480.0, (-0.024, -0.500, -0.052), (-0.022, 0.0, -0.066), 43.0, 9.0,  0.5),
    (560.0, (-0.030, -0.495, -0.064), (-0.025, 0.0, -0.072), 43.0, 9.0, -1.2),
    (632.0, (-0.032, -0.505, -0.078), (-0.026, 0.0, -0.078), 43.0, 9.0, -2.0),
    (735.0, (-0.022, -0.540, -0.058), (-0.016, 0.0, -0.064), 42.0, 8.5, -0.5),
    (835.0, ( 0.095, -0.960, -0.034), ( 0.090, 0.0, -0.054), 35.0, 7.1,  0.0),
    (960.0, ( 0.175, -1.240, -0.026), ( 0.165, 0.0, -0.052), 32.0, 6.3,  0.0),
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
        u = smoothstep(115.0, 240.0, f)
        return ((lerp(-0.125, -0.088, u), -0.025, lerp(-0.158, -0.156, u)),
                (lerp(0.220, 0.055, u), 0.025, lerp(0.068, 0.048, u)))
    if f <= 480.0:
        return ((-0.088, -0.024, -0.156), (0.048, 0.024, 0.045))
    if f <= 740.0:
        cw_z = counterweight_z(f)
        return ((-0.086, -0.024, min(-0.148, cw_z - 0.036)), (0.042, 0.024, 0.032))
    u = smoothstep(741.0, 925.0, f)
    return ((lerp(-0.088, -0.110, u), -0.026, -0.158), (lerp(0.060, 0.440, u), 0.026, 0.068))
