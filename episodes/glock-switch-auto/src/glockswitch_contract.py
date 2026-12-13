"""glockswitch_contract.py — Episode #10 Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "glock-switch-auto"
AUDIO_VERSION = "v3_glock_sync"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 960, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS

ASSET_IDS: dict[str, str] = {
    "glock_blendkit_id": "57046a86-0d6b-4253-a105-462afcfe3c26",
    "glock_blendkit_query": "Glock",
    "ammo_blendkit_id": "4f000bdf-e84f-4f94-a880-c105f9ad4560",
    "ammo_blendkit_query": "9mm",
    "hdri_sky": "machine_shop_02",
    "hdri_file": "machine_shop_02_4k.exr",
    "pbr_metal": "metal_plate",
    "pbr_bench": "concrete_floor_worn_001",
}

# Blendkit Glock native bounds (`Box.001`, 22 islands; native -Y=muzzle, +X=up, +Z=right/eject).
# World map: native (-y, -z, +x) * 0.72 -> (+X, -Y, +Z) via XYZ Euler (+90, -90, 0) deg + bore shift.
GLOCK_NATIVE_MIN = (-0.1152, -0.2159, -0.0008)
GLOCK_NATIVE_MAX = (0.0846, 0.0741, 0.0342)
GLOCK_NATIVE_SIZE = (0.1998, 0.2900, 0.0350)
GLOCK_SCALE = 0.72
GLOCK_ALIGN_EULER_DEG = (90.0, -90.0, 0.0)
GLOCK_Y_SHIFT, GLOCK_Z_SHIFT = 0.0130, -0.0465

# Canonical World Coordinates: Pistol upright along +X; Bore at Y=0, Z=0; Right/Cutaway faces -Y.
REAR_TANG_X, BACKPLATE_X, MUZZLE_X, PISTOL_LENGTH_M = -0.0534, -0.0381, 0.1554, 0.2088
CHAMBER_X, EJECT_PORT_X, SLIDE_STROKE_M = 0.0365, 0.0612, -0.0440
BORE_Y, BORE_Z = 0.0, 0.0
EJECT_PORT_POS = (0.0612, -0.0110, 0.0040)
STRIKER_REST_X, STRIKER_FIRED_X, STRIKER_Z = -0.0140, 0.0160, 0.0002
TRIGGER_BAR_REST_Z, TRIGGER_BAR_DROP_M = -0.0108, -0.0036
CONNECTOR_POS = (-0.0185, -0.0052, -0.0108)
SELECTOR_MOUNT_POS = (-0.0432, 0.0, -0.0022)
SEAR_ARM_PIVOT = (-0.0355, -0.0032, -0.0052)
BENCH_BOKEH_Y_RANGE = (1.8, 8.5)
BRAND_MARK = "GOYAL S MO 9MM"
BRAND_POS = (0.0890, -0.01032, -0.0020)

# 4 Continuous One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_SEMI_DISCONNECT": (1, 240),
    "B2_SWITCH_INSTALL": (241, 480),
    "B3_AUTO_SEAR_TRIP": (481, 740),
    "B4_FULL_AUTO_BURST": (741, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_semi_disconnect", 1, 240),
    ("2_switch_install", 241, 480),
    ("3_auto_sear_trip", 481, 740),
    ("4_full_auto_burst", 741, 960),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "semi_shot_fire": 36,
    "semi_slide_back": 58,
    "semi_sear_catch": 142,
    "switch_click_on": 360,
    "auto_shot_1": 502,
    "auto_slide_cycle_1": 532,
    "auto_sear_trip": 636,
    "bgm_silence_start": 735,
    "bgm_resume": 755,
    "burst_1": 762,
    "burst_2": 796,
    "burst_3": 830,
    "burst_4": 864,
}

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_semi_disconnect", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
     "text": "Normally, a pistol fires one round per pull because a lever disconnects."},
    {"id": "b2_switch_install", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
     "text": "Snap a tiny metal switch onto the slide, and one arm drops inside."},
    {"id": "b3_auto_sear_trip", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
     "text": "Each time the slide slams forward, that cam trips the striker automatically."},
    {"id": "b4_full_auto_burst", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
     "text": "One tiny block unleashes twelve hundred rounds a minute nonstop."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (36, 90, 142, 368, 532, 636, 850, 882)

# Beat 4: 20 blistering 1,200 RPM rapid-fire full-auto cycles (f=762..914, 8f cadence -> f=850 & f=882 peak bursts)
_BURST_FIRES: tuple[float, ...] = tuple(762.0 + 8.0 * i for i in range(20))

# Slide cycles: (f_start, f_back_peak, f_hold_end, f_lock_shut)
_SLIDE_CYCLES: tuple[tuple[float, float, float, float], ...] = (
    (38.0,  62.0,  94.0, 138.0),   # Beat 1: semi-auto single shot
    (504.0, 540.0, 554.0, 638.0),  # Beat 3: slow-mo cycle -> Money-Shot auto-sear slam
    (642.0, 678.0, 686.0, 732.0),  # Beat 3: follow-through cycle after auto-sear trip
) + tuple((fb + 0.5, fb + 3.2, fb + 3.8, fb + 7.4) for fb in _BURST_FIRES)

# Shot ignition frames & ejected 9mm brass seeds: (f_eject, dur, vx, vy, vz, wx, wy, wz)
_SHOT_FIRE_FRAMES: tuple[float, ...] = (36.0, 502.0, 640.0) + _BURST_FIRES
_CASING_SEEDS: tuple[tuple[float, float, float, float, float, float, float, float], ...] = (
    (54.0,  112.0, -0.042, -0.115, 0.138, 4.2, -10.5, 5.4),  # Shot 0: Beat 1 semi
    (528.0, 114.0, -0.048, -0.108, 0.142, 4.6, -11.2, 5.8),  # Shot 1: Beat 3 auto 1
    (662.0, 108.0, -0.036, -0.120, 0.146, 3.8, -10.8, 6.2),  # Shot 2: Beat 3 auto trip
) + tuple(
    (
        fb + 2.5,
        76.0,
        -0.068 - 0.056 * ((i * 7) % 5) / 4.0,
        -0.088 - 0.042 * ((i * 3) % 5) / 4.0,
        0.155 + 0.065 * ((i * 5) % 6) / 5.0,
        5.4 + 0.8 * (i % 4),
        -12.6 - 0.9 * (i % 5),
        6.2 + 0.7 * (i % 4),
    )
    for i, fb in enumerate(_BURST_FIRES)
)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def _hold_env(f: float, a0: float, a1: float, b0: float, b1: float, c0: float, c1: float, d0: float, d1: float) -> float:
    if f < a0: return 0.0
    if f <= a1: return smoothstep(a0, a1, f)
    if f <= b0: return 1.0
    if f <= b1: return 1.0 - smoothstep(b0, b1, f)
    if f < c0: return 0.0
    if f <= c1: return smoothstep(c0, c1, f)
    return 1.0 if f <= d0 else 1.0 - smoothstep(d0, d1, f)


def trigger_safety_deg(f: float) -> float:
    """Safe-Action center safety blade depresses flush FIRST (`f=12..22`), held through B1 & B3-B4."""
    return 13.0 * _hold_env(f, 12.0, 22.0, 208.0, 232.0, 478.0, 490.0, 934.0, 956.0)


def trigger_pull_deg(f: float) -> float:
    """Trigger squeeze (`f=13..36` -> 24 deg): visibly forward f=1..12, held rearward in B1 & B3-B4 full-auto."""
    return 24.0 * _hold_env(f, 13.0, 36.0, 205.0, 232.0, 480.0, 502.0, 932.0, 956.0)


def pistol_recoil_kick(f: float) -> tuple[float, float]:
    """Beat 4 (`f=760..930`) crisp slide-slam recoil punch `(dx_m, pitch_deg)`; strictly zero in B1-B3."""
    if 760.0 <= f <= 930.0:
        for fb in _BURST_FIRES:
            dt = f - fb
            if 0.0 <= dt <= 7.8:
                if dt <= 2.6:
                    u = smoothstep(0.0, 2.6, dt)
                    return (-0.0024 * u, -1.65 * u)
                if dt <= 6.2:
                    u = smoothstep(2.6, 6.2, dt)
                    return (lerp(-0.0024, 0.0005, u), lerp(-1.65, 0.45, u))
                u = smoothstep(6.2, 7.8, dt)
                return (lerp(0.0005, 0.0, u), lerp(0.45, 0.0, u))
    return (0.0, 0.0)


def slide_x(f: float) -> float:
    """Reciprocating slide X offset dx in [SLIDE_STROKE_M (-0.044), 0.0] across semi & auto cycles."""
    for f0, fp, fh, f1 in _SLIDE_CYCLES:
        if f0 <= f <= f1:
            if f <= fp:
                return SLIDE_STROKE_M * smoothstep(f0, fp, f)
            return SLIDE_STROKE_M if f <= fh else SLIDE_STROKE_M * (1.0 - smoothstep(fh, f1, f))
    return 0.0


def striker_x(f: float) -> float:
    """Spring-loaded striker lug world X: cocked (-0.014), fired (+0.016), or riding slide recoil."""
    sdx = slide_x(f)
    for f_fire in _SHOT_FIRE_FRAMES:
        win_pre, win_post = (1.5, 3.0) if f_fire >= 750.0 else (3.0, 6.0)
        if f_fire - win_pre <= f <= f_fire + win_post:
            if f <= f_fire:
                return lerp(STRIKER_REST_X, STRIKER_FIRED_X, smoothstep(f_fire - win_pre, f_fire, f))
            return lerp(STRIKER_FIRED_X, STRIKER_REST_X + sdx, smoothstep(f_fire, f_fire + win_post, f))
    if 136.0 <= f <= 152.0:
        return STRIKER_REST_X + 0.0018 * math.sin(clamp((f - 136.0) / 16.0, 0.0, 1.0) * math.pi)
    return STRIKER_REST_X + 0.72 * sdx


def trigger_bar_z(f: float) -> float:
    """Cruciform trigger bar world Z: connector drop -> sear catch (B1); auto-sear drop (B3-B4)."""
    if 46.0 <= f <= 138.0:
        u = smoothstep(46.0, 66.0, f) if f <= 66.0 else (1.0 if f <= 112.0 else 1.0 - smoothstep(112.0, 138.0, f))
        return TRIGGER_BAR_REST_Z - 0.0032 * u
    if 614.0 <= f <= 654.0:
        u = smoothstep(614.0, 636.0, f) if f <= 636.0 else (1.0 - smoothstep(636.0, 654.0, f))
        return TRIGGER_BAR_REST_Z + TRIGGER_BAR_DROP_M * u
    for f_b in _BURST_FIRES:
        if f_b - 2.2 <= f <= f_b + 2.5:
            u = smoothstep(f_b - 2.2, f_b - 0.3, f) if f <= f_b else (1.0 - smoothstep(f_b, f_b + 2.5, f))
            return TRIGGER_BAR_REST_Z + TRIGGER_BAR_DROP_M * u
    return TRIGGER_BAR_REST_Z


def selector_install_z(f: float) -> float:
    """Vertical snap-on travel of crimson/titanium selector block onto rear slide backplate."""
    if f < 244.0:
        return 0.048
    return 0.048 * (1.0 - smoothstep(248.0, 325.0, f)) if f <= 325.0 else 0.0


def selector_pos_y(f: float) -> float:
    """Horizontal selector button Y offset: -0.0065m (semi OFF) -> +0.0065m (auto ON @ f=360)."""
    if f <= 350.0:
        return -0.0065
    return lerp(-0.0065, 0.0065, smoothstep(350.0, 372.0, f)) if f <= 372.0 else 0.0065


def sear_arm_angle_deg(f: float) -> float:
    """Internal spring-loaded rear auto-sear trip arm pivot: 0 deg retracted -> -26 deg engaged."""
    if f <= 356.0:
        return 0.0
    base = -26.0 * smoothstep(356.0, 405.0, f)
    if 618.0 <= f <= 652.0:
        dip = smoothstep(618.0, 636.0, f) if f <= 636.0 else (1.0 - smoothstep(636.0, 652.0, f))
        return base - 6.0 * dip
    for f_b in _BURST_FIRES:
        if f_b - 2.2 <= f <= f_b + 2.4:
            dip = smoothstep(f_b - 2.2, f_b, f) if f <= f_b else (1.0 - smoothstep(f_b, f_b + 2.4, f))
            return base - 5.5 * dip
    return base


def casing_arc_pose(f: float, shot_idx: int) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Deterministic 9mm golden brass casing arc out of ejection port for shot_idx in 0..22."""
    if shot_idx < 0 or shot_idx >= len(_CASING_SEEDS):
        return (False, EJECT_PORT_POS, (0.0, 0.0, 0.0))
    f0, dur, vx, vy, vz, wx, wy, wz = _CASING_SEEDS[shot_idx]
    if f < f0 or f > f0 + dur:
        return (False, EJECT_PORT_POS, (0.0, 0.0, 0.0))
    t = clamp((f - f0) / dur, 0.0, 1.0)
    loc = (EJECT_PORT_POS[0] + vx * t, EJECT_PORT_POS[1] + vy * t, EJECT_PORT_POS[2] + vz * t - 0.165 * t * t)
    return (True, loc, (wx * t, wy * t, wz * t))


def muzzle_flash(f: float) -> float:
    """Normalized [0..1] crisp strobing molten-amber muzzle-flash envelope at every ignition event."""
    peak = 0.0
    for f_fire in _SHOT_FIRE_FRAMES:
        pre, post = (0.8, 4.6) if f_fire >= 750.0 else (1.5, 8.0)
        if f_fire - pre <= f <= f_fire + post:
            val = smoothstep(f_fire - pre, f_fire, f) if f <= f_fire else (1.0 - smoothstep(f_fire, f_fire + post, f))
            peak = val if val > peak else peak
    return peak


# Unique Glock-Switch One-Take Camera: Front-3/4 Sapphire Cutaway -> Rear Backplate Orbital Swing ->
# Tight Rear Auto-Sear Money-Shot -> Hero Pull-Back 4-Casing Brass Ribbon Full-Auto Reveal.
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.042, -0.382, -0.008), ( 0.032, 0.0, -0.016), 37.5, 5.8,  1.2),
    (52.0,  ( 0.032, -0.372, -0.002), ( 0.025, 0.0, -0.015), 38.0, 6.0,  0.6),
    (95.0,  ( 0.002, -0.345,  0.003), (-0.004, 0.0, -0.013), 40.5, 6.1,  0.1),
    (165.0, (-0.022, -0.270,  0.006), (-0.016, 0.0, -0.012), 46.5, 6.3, -0.6),
    (255.0, (-0.112, -0.220,  0.010), (-0.028, 0.0, -0.009), 50.0, 6.4, -2.4),
    (360.0, (-0.140, -0.210,  0.008), (-0.034, 0.0, -0.008), 51.0, 6.5, -2.8),
    (460.0, (-0.100, -0.248,  0.004), (-0.036, 0.0, -0.010), 47.0, 6.5, -1.2),
    (532.0, (-0.068, -0.292,  0.002), (-0.046, 0.0, -0.011), 44.0, 6.5,  0.3),
    (580.0, (-0.052, -0.285,  0.003), (-0.042, 0.0, -0.011), 45.0, 6.5,  0.6),
    (636.0, (-0.026, -0.245,  0.004), (-0.022, 0.0, -0.012), 49.0, 6.8,  1.0),
    (725.0, ( 0.068, -0.585,  0.026), ( 0.066, 0.0, -0.014), 36.0, 6.2,  0.5),
    (775.0, ( 0.120, -0.768,  0.038), ( 0.116, 0.0, -0.014), 34.0, 6.0,  0.2),
    (875.0, ( 0.129, -0.785,  0.040), ( 0.125, 0.0, -0.014), 34.0, 5.8,  0.1),
    (960.0, ( 0.131, -0.790,  0.042), ( 0.125, 0.0, -0.014), 34.0, 5.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous One-Take Camera (Catmull-Rom, fstop 5.8..6.8, 9:16 safe bounds)."""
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
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 5.8, 6.8)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smooth continuous active mechanical focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 240.0:
        u1 = smoothstep(1.0, 120.0, f)
        u2 = smoothstep(120.0, 240.0, f)
        x0 = lerp(lerp(-0.036, -0.048, u1), -0.052, u2)
        x1 = lerp(lerp(0.104, 0.045, u1), -0.006, u2)
        return ((x0, -0.013, lerp(-0.054, -0.026, u2)), (x1, 0.013, 0.014))
    if f <= 480.0:
        return ((-0.054, -0.013, -0.026), (-0.008, 0.013, 0.014))
    if f <= 665.0:
        sx = min(0.0, slide_x(f))
        return ((-0.049 + sx, -0.013, -0.030), (0.014, 0.013, 0.014))
    u = smoothstep(665.0, 755.0, f)
    return ((lerp(-0.049, -0.054, u), -0.014, lerp(-0.030, -0.115, u)), (lerp(0.014, 0.250, u), 0.014, lerp(0.014, 0.036, u)))
