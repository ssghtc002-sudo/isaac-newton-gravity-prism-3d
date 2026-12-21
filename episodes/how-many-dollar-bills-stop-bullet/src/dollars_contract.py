"""dollars_contract.py — Pure-Python SSOT for S3-01 `how-many-dollar-bills-stop-bullet` V3 (ZERO `bpy`, <= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-many-dollar-bills-stop-bullet"
AUDIO_VERSION = "v2_dollars_bullet_25s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1500, 1080, 1920
DURATION_S = TOTAL_FRAMES / float(FPS)  # 25.00 s

# Mode A Matte Teal Ballistics Studio + real cached CC0 assets
CYC_TEAL_LINEAR: tuple[float, float, float] = (0.016, 0.210, 0.286)
ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09", "pbr_walnut": "wood_table_001", "pbr_walnut_alt": "Wood051",
    "pbr_steel": "Metal046B", "pbr_gunmetal": "Metal009", "pbr_copper": "Metal048B", "pbr_linen": "rough_linen",
    "bullet_glb": "bullet_9mm_parabellum.glb", "pistol_glb": "pistol_glock_9mm.glb",
    "camera_glb": "high_speed_camera.glb", "tripod_glb": "optical_bench_tripod.glb", "flood_glb": "studio_flood_light.glb",
    "bill_front_png": "dollar_bill_front.png", "bill_edge_png": "dollar_bill_edge.png", "bill_strap_png": "dollar_strap_100.png",
}

# 700-Bill US $1 Brick Geometry (bullet travels +X along Y=0, Z=0)
N_BILLS, N_STRAPS = 700, 7
STACK_X0, STACK_X1 = 0.0000, 0.3500  # 0.050m per 100 bills -> 600 bills = 0.3000m
STACK_LEN_X, STACK_CX = STACK_X1 - STACK_X0, 0.5 * (STACK_X0 + STACK_X1)
X_STOP_600 = 0.3000  # Exact 600-bill mark (100 pristine untouched bills remain 0.3000..0.3500)
X_SCALE_600 = STACK_X0 + (600.0 / float(N_BILLS)) * STACK_LEN_X  # 0.3000m exact SSOT match

BILL_W_Y, BILL_H_Z = 0.2600, 0.1300
BILL_HALF_W, BILL_HALF_H = 0.5 * BILL_W_Y, 0.5 * BILL_H_Z
Y_CUT, BORE_HALF_Z, BORE_SLOT_Z = -0.0080, 0.0205, 0.0245

# Heavy Brushed-Steel Ballistic Compression Clamp & Walnut Bench
CLAMP_X0, CLAMP_X1, CLAMP_Y_HALF = -0.0240, 0.3740, 0.1520
CLAMP_Z_BOT, CLAMP_Z_TOP, CLAMP_WHEEL_TOP_Z = -0.1550, 0.0980, 0.1740
Z_BENCH_TOP, Z_STUDIO_FLOOR = CLAMP_Z_BOT, -1.1500

# 9mm Parabellum FMJ Projectile (true scale ratio to bill height; dead-stop nose == X_SCALE_600!)
PISTOL_MUZZLE_X, BULLET_SPAWN_X = -0.4400, -0.1450
BULLET_RADIUS, BULLET_LEN, BULLET_STOP_X = 0.0120, 0.0380, X_SCALE_600

# 100% In-World 3D Diegetic Branding (bolted neutral matte-silver stencil on lower clamp base front)
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: tuple[float, float, float] = (STACK_CX, -CLAMP_Y_HALF - 0.0045, -0.1330)
BRAND_PLATE_HALF_X, BRAND_PLATE_HALF_Z = 0.0960, 0.0140

# Beats, Subshots & Editorial Hard Cuts (CONSTANT interpolation on pre-cut frames)
BEATS: dict[str, tuple[int, int]] = {
    "B1A_MACRO_APPROACH": (1, 78), "B1B_FRONT34_IMPACT": (79, 258),
    "B2A_CUTAWAY_LAYERS": (259, 625), "B2B_FIBER_MUSHROOM": (626, 964),
    "B3A_CONFETTI_SQUEEZE": (965, 1120), "B3B_CLIMAX_STOP_600": (1121, 1500),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_macro_bullet_approach", 1, 78), ("1b_front34_clamped_impact", 79, 258),
    ("2a_cutaway_cotton_linen", 259, 625), ("2b_fiber_wrap_mushroom", 626, 964),
    ("3a_confetti_explosion", 965, 1120), ("3b_climax_stop_600_deep", 1121, 1500),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 258)

# Event Dictionary (locked +/-1f to verbatim BrianNeural rate=+0% voiceover & real Foley)
EV: dict[str, int] = {
    "pistol_fire": 4, "bullet_whiz": 14,
    "front_impact": 84,         # "slams straight into" (t=1.40s)
    "front_confetti_1": 90,     # Front bills erupt on initial hit
    "cutaway_open": 259,        # "Dollar bills aren't paper—" (t=4.32s)
    "hl_cotton": 362,           # "75% cotton" (t=6.03s)
    "hl_linen": 474,            # "25% linen" (t=7.90s)
    "hl_fabric": 566,           # "just like fabric" (t=9.43s)
    "fiber_wrap_start": 650,    # "wraps tough fibers around the nose" (t=10.83s)
    "fiber_wrap_peak": 735,
    "mushroom_mid": 870,        # "as the bullet mushrooms wider" (t=14.50s)
    "confetti_burst_2": 992,    # "The front bills explode into confetti" (t=16.53s)
    "stack_grip": 1110,         # "then the stack grabs it tighter and tighter" (t=18.50s)
    "bgm_silence_start": 1316,  # 21.933s -> 22.233s = exact 300ms digital silence (peak=0.00000)
    "bullet_dead_stop": 1326,   # 22.100s — dead center inside 300ms silence!
    "bgm_resume": 1334,         # 22.233s — right on "at 600 dollar bills."
    "payoff_settle": 1445,
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (en-US-BrianNeural, rate=+0%, ZERO additions/fluff)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_hook", "start_s": 0.06, "max_end_s": 4.28, "rate": "+0%",
     "text": "A 9mm bullet slams straight into a stack of one-dollar bills."},
    {"id": "b2_cotton", "start_s": 4.36, "max_end_s": 10.44, "rate": "+0%",
     "text": "Dollar bills aren't paper—they're 75% cotton and 25% linen, just like fabric."},
    {"id": "b2_fibers", "start_s": 10.50, "max_end_s": 16.16, "rate": "+0%",
     "text": "Every single bill wraps tough fibers around the nose, draining energy as the bullet mushrooms wider."},
    {"id": "b3_confetti", "start_s": 16.22, "max_end_s": 22.02, "rate": "+0%",
     "text": "The front bills explode into confetti, then the stack grabs it tighter and tighter until it finally stops—"},
    {"id": "b3_600", "start_s": 22.24, "max_end_s": 24.30, "rate": "+0%",
     "text": "at 600 dollar bills."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 390, "outline_px": 4, "shadow_px": 2, "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (28, 66, 98, 175, 290, 415, 515, 740, 890, 1020, 1340, 1465)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def scale_mark_x(bill_num: int) -> float:
    """Exact world X coordinate of etched depth tick `bill_num` (`100..700`)."""
    return STACK_X0 + (float(bill_num) / float(N_BILLS)) * STACK_LEN_X


def mushroom_factor(f: float) -> float:
    """Progressive 6-petal copper split & faceted lead mushrooming from entry through 600-bill dead stop."""
    ff = float(f)
    return clamp(
        0.10 * smoothstep(84.0, 260.0, ff)
        + 0.22 * smoothstep(320.0, 640.0, ff)
        + 0.44 * smoothstep(665.0, 950.0, ff)
        + 0.24 * smoothstep(970.0, 1326.0, ff),
        0.0,
        1.0,
    )


def bullet_pose(f: float) -> tuple[float, float, float, float]:
    """Return `(nose_x, rad_scale, len_scale, spin_rad)` with realistic ballistic deceleration (400@f740, 500@f890, 600@f1326)."""
    ff = float(f)
    mf = mushroom_factor(ff)
    rad_s = lerp(1.0, 1.78, mf)
    len_s = lerp(1.0, 0.62, mf)

    if ff <= 4.0:
        return (BULLET_SPAWN_X, 1.0, 1.0, 0.0)
    if ff <= 78.0:
        u = (ff - 4.0) / 74.0
        return (lerp(BULLET_SPAWN_X, -0.0100, u ** 0.96), 1.0, 1.0, u * 34.0)
    if ff <= 84.0:
        u = (ff - 78.0) / 6.0
        return (lerp(-0.0100, 0.0080, u), rad_s, len_s, 34.0 + 3.0 * u)
    if ff <= 258.0:
        u = smoothstep(84.0, 258.0, ff)
        return (lerp(0.0080, 0.0740, u), rad_s, len_s, 37.0 + 7.5 * u)
    if ff <= 625.0:
        u = (ff - 258.0) / 367.0
        s = 1.0 - ((1.0 - clamp(u, 0.0, 1.0)) ** 1.18)
        return (lerp(0.0740, 0.1740, s), rad_s, len_s, 44.5 + 8.5 * s)
    if ff <= 964.0:
        u = (ff - 625.0) / 339.0
        s = 1.0 - ((1.0 - clamp(u, 0.0, 1.0)) ** 1.25)
        return (lerp(0.1740, 0.2680, s), rad_s, len_s, 53.0 + 5.5 * s)
    if ff <= 1120.0:
        u = smoothstep(964.0, 1120.0, ff)
        return (lerp(0.2680, 0.2860, u), rad_s, len_s, 58.5 + 2.2 * u)
    if ff <= 1326.0:
        u = smoothstep(1120.0, 1326.0, ff)
        return (lerp(0.2860, BULLET_STOP_X + 0.0008, u ** 0.68), rad_s, len_s, 60.7 + 0.65 * u)
    dt = (ff - 1326.0) / float(FPS)
    env = 1.0 - smoothstep(1332.0, 1336.0, ff)
    recoil = 0.0008 * math.exp(-dt * 18.0) * math.cos(dt * 24.0) * env
    return (BULLET_STOP_X + recoil, rad_s, len_s, 61.35)


def bullet_nose_x(f: float) -> float:
    """Exact world X coordinate of the physical bullet nose tip at frame `f`."""
    return float(bullet_pose(f)[0])


def bullet_bill_depth(f: float) -> float:
    """Current penetration depth in US $1 bills (`0..600`)."""
    return clamp((bullet_nose_x(f) - STACK_X0) / STACK_LEN_X * float(N_BILLS), 0.0, 600.0)


def scale_pass_frame(bill_num: int) -> int:
    """Return exact frame when `int(bullet_bill_depth // 100) * 100 >= bill_num` (`600` strictly at `1326`)."""
    if bill_num >= 700:
        return TOTAL_FRAMES + 100
    if bill_num == 600:
        return EV["bullet_dead_stop"]
    for fr in range(1, TOTAL_FRAMES + 1):
        if int(bullet_bill_depth(float(fr)) // 100) * 100 >= bill_num:
            return fr
    return TOTAL_FRAMES + 100


def scale_mark_glow(bill_num: int, f: float) -> float:
    """Live diegetic progress weight [0..1] locked to `int(bullet_bill_depth // 100) * 100`; `600` only at `f=1326+`."""
    ff = float(f)
    if bill_num >= 700:
        return 0.0
    if bill_num == 600:
        return 0.0 if ff < float(EV["bullet_dead_stop"]) else smoothstep(1326.0, 1334.0, ff)
    fp = float(scale_pass_frame(bill_num))
    return 0.0 if ff < fp else smoothstep(fp, fp + 8.0, ff)


def fiber_highlight_weights(f: float) -> dict[str, float]:
    """Diegetic weave pulses: `f=360..470` Cotton 75% (cyan-white), `f=472..565` Linen 25% (amber-gold)."""
    ff = float(f)

    def _pulse(t0: float, pk0: float, pk1: float, t1: float) -> float:
        return clamp(smoothstep(t0, pk0, ff) * (1.0 - smoothstep(pk1, t1, ff)), 0.0, 1.0)

    cotton = max(_pulse(354.0, 372.0, 456.0, 471.0), 0.65 * _pulse(564.0, 580.0, 614.0, 636.0))
    linen = max(_pulse(471.0, 488.0, 552.0, 567.0), 0.65 * _pulse(564.0, 580.0, 614.0, 636.0))
    wrap = _pulse(642.0, 680.0, 918.0, 965.0)
    return {"cotton": cotton, "linen": linen, "wrap": wrap}


def weave_scan_x(f: float, kind: str) -> float:
    """Directional travelling luminous scan-wave X position across the 700-bill stack during Beat 2A."""
    ff = float(f)
    if kind == "cotton":
        u = clamp((ff - 356.0) / 112.0, 0.0, 1.0) if ff < 555.0 else clamp((ff - 564.0) / 64.0, 0.0, 1.0)
    else:
        u = clamp((ff - 472.0) / 94.0, 0.0, 1.0) if ff < 562.0 else clamp((ff - 564.0) / 64.0, 0.0, 1.0)
    return lerp(STACK_X0 + 0.015, STACK_X1 - 0.015, u)


def bill_compression_bulge(f: float) -> float:
    """[0..1] forward elastic-plastic compression bulge of bills immediately ahead of the bullet nose."""
    ff = float(f)
    return clamp(0.36 * smoothstep(259.0, 420.0, ff) + 0.64 * smoothstep(640.0, 1326.0, ff), 0.0, 1.0)


# Continuous Non-Stop 9:16 Cinema Camera Knots: (frame, loc, tgt, lens_mm, fstop, roll_deg)
_SHOT_KNOTS: tuple[tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...], ...] = (
    (
        (1.0,  (-0.340, -1.040, 0.036), (-0.092, 0.000, -0.004), 76.0, 4.5, -0.5),
        (39.0, (-0.250, -0.975, 0.028), (-0.054, 0.000, -0.004), 78.0, 4.5, -0.2),
        (78.0, (-0.172, -0.925, 0.022), (-0.022, 0.000, -0.004), 76.0, 4.5,  0.1),
    ),
    (
        (79.0,  (-0.520, -1.620, 0.116), (0.172, 0.000, -0.015), 48.0, 5.0,  0.4),
        (168.0, (-0.365, -1.560, 0.098), (0.174, 0.000, -0.015), 49.0, 5.0,  0.1),
        (258.0, (-0.220, -1.520, 0.084), (0.176, 0.000, -0.015), 49.5, 5.0, -0.2),
    ),
    (
        (259.0,  ( 0.195, -1.520, 0.096), (0.175, 0.000, -0.014), 46.5,  5.6, -0.2),
        (415.0,  ( 0.190, -1.275, 0.078), (0.176, 0.000, -0.011), 49.0,  5.6,  0.0),
        (515.0,  ( 0.210, -1.340, 0.074), (0.176, 0.000, -0.010), 47.5,  5.6,  0.2),
        (625.0,  ( 0.045, -0.820,  0.084), (0.194, 0.000, -0.024),  86.0, 12.0,  0.2),
        (740.0,  ( 0.212, -0.770,  0.020), (0.212, 0.000, -0.0285), 121.5, 64.0,  0.1),
        (815.0,  ( 0.234, -0.760,  0.021), (0.234, 0.000, -0.0285), 120.5, 64.0,  0.1),
        (890.0,  ( 0.254, -0.750,  0.022), (0.254, 0.000, -0.0285), 119.5, 64.0,  0.1),
        (965.0,  (-0.180, -1.460,  0.112), (0.168, 0.000, -0.015),  48.0,  5.0, -0.3),
        (1020.0, (-0.270, -1.530,  0.118), (0.165, 0.000, -0.015),  47.5,  5.0, -0.4),
        (1120.0, (-0.020, -1.420,  0.094), (0.195, 0.000, -0.016),  49.5,  5.6,  0.0),
        (1260.0, ( 0.286, -0.660,  0.018), (0.294, 0.000, -0.036),  47.0, 48.0,  0.1),
        (1320.0, ( 0.2995,-0.445, -0.006), (0.300, 0.000, -0.0485), 44.3, 82.0,  0.1),
        (1340.0, ( 0.300, -0.440, -0.006), (0.300, 0.000, -0.0485), 44.5, 84.0,  0.1),
        (1360.0, ( 0.2995,-0.445, -0.006), (0.300, 0.000, -0.0485), 44.3, 82.0,  0.1),
        (1388.0, ( 0.282, -0.860,  0.070), (0.265, 0.000, -0.004),  57.5, 32.0,  0.1),
        (1425.0, ( 0.255, -1.240,  0.088), (0.215, 0.000, -0.014),  50.0,  5.6,  0.0),
        (1465.0, ( 0.215, -1.480,  0.096), (0.175, 0.000, -0.015),  47.0,  5.0, -0.1),
        (1500.0, ( 0.175, -1.520,  0.100), (0.175, 0.000, -0.015),  46.5,  5.0, -0.2),
    ),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _eval_shot_knots(knots: tuple[Any, ...], f: float) -> dict[str, Any]:
    n = len(knots)
    seg = n - 2
    for i in range(n - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(n - 1, seg + 2)]
    u = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    return {
        "loc": tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], u) for j in range(3)),
        "tgt": tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], u) for j in range(3)),
        "lens": _catmull(k0[3], k1[3], k2[3], k3[3], u),
        "fstop": _catmull(k0[4], k1[4], k2[4], k3[4], u),
        "roll_deg": _catmull(k0[5], k1[5], k2[5], k3[5], u),
    }


def camera_pose_at(f: float) -> dict[str, Any]:
    """Deterministic 9:16 continuous camera pose across 3 editorial shots (hard cuts at f=78, 258)."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff <= 78.0:
        return _eval_shot_knots(_SHOT_KNOTS[0], ff)
    if ff <= 258.0:
        return _eval_shot_knots(_SHOT_KNOTS[1], ff)
    return _eval_shot_knots(_SHOT_KNOTS[2], ff)


def focus_distance_at(f: float, cam_loc: tuple[float, float, float], tgt: tuple[float, float, float]) -> float:
    """Optical focus: harmonic midpoint between Y_CUT & rail during Beat 2B (740/890) and Beat 3B (1340)."""
    ff = float(f)
    d_tgt = max(0.05, math.dist(cam_loc, tgt))
    w2b = smoothstep(640.0, 700.0, ff) * (1.0 - smoothstep(910.0, 955.0, ff))
    if w2b > 0.0:
        d_c2 = max(0.05, math.dist(cam_loc, (tgt[0], Y_CUT, 0.0)))
        d_r2 = max(0.05, math.dist(cam_loc, (tgt[0], -CLAMP_Y_HALF - 0.0026, -0.0825)))
        d_tgt = lerp(d_tgt, (2.0 * d_c2 * d_r2) / (d_c2 + d_r2), w2b)
    w3b = smoothstep(1200.0, 1270.0, ff) * (1.0 - smoothstep(1360.0, 1410.0, ff))
    if w3b <= 0.0:
        return d_tgt
    d_cut = max(0.05, math.dist(cam_loc, (X_SCALE_600, Y_CUT, 0.0)))
    d_rail = max(0.05, math.dist(cam_loc, (X_SCALE_600, -CLAMP_Y_HALF - 0.0026, -0.0825)))
    return lerp(d_tgt, (2.0 * d_cut * d_rail) / (d_cut + d_rail), w3b)


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active focal hero AABB `(min_xyz, max_xyz)` for 9:16 NDC 8-corner framing QA."""
    ff = float(f)
    if ff <= 78.0:
        bx = bullet_nose_x(ff)
        return ((bx - BULLET_LEN, -0.052, -0.052), (max(bx + 0.012, 0.012), 0.052, 0.052))
    if ff <= 370.0:
        return ((CLAMP_X0, -CLAMP_Y_HALF, CLAMP_Z_BOT), (CLAMP_X1, CLAMP_Y_HALF, CLAMP_WHEEL_TOP_Z))
    if ff <= 575.0:
        # Pushed-in Beat 2A cutaway bills + scale + GOYAL S MO hero focus
        return ((STACK_X0 + 0.015, -0.020, -0.095), (STACK_X1 - 0.015, 0.040, BILL_HALF_H))
    if ff <= 935.0:
        bx = bullet_nose_x(ff)
        return ((max(0.0, bx - 0.036), -0.022, -0.032), (min(STACK_X1, bx + 0.024), 0.022, 0.032))
    if ff <= 1180.0:
        return ((CLAMP_X0, -CLAMP_Y_HALF, CLAMP_Z_BOT), (CLAMP_X1, CLAMP_Y_HALF, CLAMP_WHEEL_TOP_Z))
    if ff <= 1390.0:
        # Tight zero-parallax dead-stop hero focus: wedged 6-petal bullet + pristine 600..700 buffer wall
        return ((0.252, -0.028, -0.055), (STACK_X1 - 0.002, 0.028, 0.062))
    return ((CLAMP_X0, -CLAMP_Y_HALF, CLAMP_Z_BOT), (CLAMP_X1, CLAMP_Y_HALF, CLAMP_WHEEL_TOP_Z))
