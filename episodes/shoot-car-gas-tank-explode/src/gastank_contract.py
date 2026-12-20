"""gastank_contract.py — Pure-Python SSOT for S3-10 `shoot-car-gas-tank-explode` (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "shoot-car-gas-tank-explode"
AUDIO_VERSION = "v1_gastank_17p5s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1050, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 17.50 s

ASSET_IDS: dict[str, str] = {
    "hdri_outdoor": "kloppenheim_06_puresky",
    "pbr_concrete_pad": "concrete_floor_worn_001",
    "pbr_asphalt": "asphalt_pit_lane",
    "pbr_barrier": "Concrete033",
    "pbr_tank_steel": "Metal009",
    "pbr_cradle_steel": "Metal009",
    "pbr_copper": "Metal048B",
    "pbr_rubber": "Rubber004",
    "bullet_glb": "bullet_9mm_parabellum.glb",
    "pistol_glb": "pistol_glock_9mm.glb",
}

# Canonical World Coordinates (1:1 automotive meters; ground concrete pad at Z = 0.0)
Z_GROUND = 0.0
TANK_CENTER = (0.0, 0.0, 0.850)
TANK_HALF_X, TANK_HALF_Y, TANK_HALF_Z = 0.330, 0.195, 0.175  # 660 x 390 x 350 mm stamped automotive steel tank
TANK_WALL_T = 0.009  # Authentic beveled steel wall thickness on CNC cutaway
TANK_X0, TANK_X1 = -TANK_HALF_X, TANK_HALF_X
TANK_Y0, TANK_Y1 = -TANK_HALF_Y, TANK_HALF_Y
TANK_Z0, TANK_Z1 = TANK_CENTER[2] - TANK_HALF_Z, TANK_CENTER[2] + TANK_HALF_Z  # 0.675 .. 1.025 m
BAFFLE_X = 0.180  # Stamped galvanized steel anti-slosh baffle plate position (always oblique to Beat 2 camera)

# Interior fluid & vapor geometry (65% crystal-clear golden-amber gasoline below, 35% hydrocarbon vapor headspace above)
FUEL_Z_BOT = TANK_Z0 + 0.012
FUEL_Z_TOP = TANK_Z0 + 0.012 + 0.65 * (2.0 * TANK_HALF_Z - 0.024)  # 0.8989 m
VAPOR_Z_TOP = TANK_Z1 - 0.011

# Bullet & hole geometry (9x19mm realistically scaled ~1.85x relative to automotive fuel pump)
BULLET_SCALE = 1.85
BULLET_RADIUS = 0.00451 * BULLET_SCALE  # 0.00834 m (~16.7 mm dia)
BULLET_LEN = 0.01520 * BULLET_SCALE     # 0.02812 m (~28.1 mm len)
HOLE_Y = -0.020
BULLET_GLIDE_Y = -0.115  # Cutaway slow-mo glide plane cleanly in -Y foreground of pump/float for unobstructed clarity
HOLE_Z = 0.835  # 64 mm below 0.899 m liquid line -> real hydrostatic gravity leak in Beat 3
HOLE_POS = (TANK_X0, HOLE_Y, HOLE_Z)
HOLE_RADIUS = BULLET_RADIUS * 1.18

# Off-left proving-ground pistol stand aiming +X straight at HOLE_POS
PISTOL_MUZZLE_X = -1.420
BULLET_SPAWN_X = -1.360
BULLET_IMPACT_X = TANK_X0
BULLET_REST_X = 0.152

# Parabolic leak stream & sunlit wet concrete puddle geometry
LEAK_EXIT_POS = (TANK_X0 - 0.004, HOLE_Y, HOLE_Z)
LEAK_V0 = (-0.94, -0.08, 0.04)  # Horizontal exit velocity from hydrostatic head (m/s)
GRAVITY_Z = 9.81
LEAK_FLIGHT_T = math.sqrt(2.0 * max(0.05, HOLE_Z - Z_GROUND) / GRAVITY_Z)  # ~0.413 s
LEAK_HIT_FRAME = 846  # Stream strikes concrete 22 frames (0.37s) after f=824 -> wet puddle visibly spreading by f=868!
PUDDLE_CENTER = (
    LEAK_EXIT_POS[0] + LEAK_V0[0] * LEAK_FLIGHT_T,
    LEAK_EXIT_POS[1] + LEAK_V0[1] * LEAK_FLIGHT_T,
    Z_GROUND + 0.0020,
)
PUDDLE_MAX_RADIUS = 0.340

# In-world 3D channel branding stenciled cleanly onto welded steel test cradle front plate (ZERO 2D overlay)
BRAND_TEXT = "GOYAL S MO"
BRAND_POS = (0.0, -0.222, 0.624)

BEATS: dict[str, tuple[int, int]] = {
    "B1_HOOK_IMPACT_SILENCE": (1, 319),
    "B2_CUTAWAY_LIQUID_VAPOR_COLD": (320, 760),
    "B3_SEAL_LEAK_PUDDLE_PAYOFF": (761, 1050),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1A_macro_bullet_rip", 1, 78),
    ("1B_impact_dead_silence", 79, 319),
    ("2A_cutaway_liquid_zone", 320, 476),
    ("2B_vapor_and_cold_bullet", 477, 760),
    ("3_seal_and_gas_leak", 761, 1050),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78,)

# Event Dictionary (locked +/- 1f to voiceover & real CC0 Foley — DO NOT alter audio timestamps!)
EV: dict[str, int] = {
    "pistol_fire": 6,
    "bullet_whiz": 24,
    "cut_to_impact": 79,
    "bullet_impact": 128,
    "hole_punched": 132,
    "fireball_expect": 182,
    "bgm_silence_start": 249,   # 4.150 s — exact 350 ms digital silence (0.00000)
    "bgm_resume": 270,          # 4.500 s — solo cello enters on "Nothing happens."
    "nothing_happens": 270,
    "cutaway_open_start": 322,
    "cutaway_open_end": 366,
    "liquid_highlight_peak": 408,
    "vapor_highlight_peak": 540,
    "bullet_cold_glide": 655,
    "bullet_plunge_liquid": 708,
    "cutaway_close_start": 762,
    "cutaway_close_end": 800,
    "leak_stream_start": 824,
    "puddle_hit": 860,
    "payoff_settle": 940,
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (52 words, en-US-BrianNeural, rate=+0%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_bullet_rip", "start_s": 0.08, "max_end_s": 2.55, "rate": "+0%",
     "text": "A bullet rips straight into a car's gas tank."},
    {"id": "s2_expect_fireball", "start_s": 2.65, "max_end_s": 4.20, "rate": "+0%",
     "text": "You expect a massive fireball."},
    {"id": "s3_nothing_happens", "start_s": 4.50, "max_end_s": 5.45, "rate": "+0%",
     "text": "Nothing happens."},
    {"id": "s4_liquid_cant_burn", "start_s": 5.58, "max_end_s": 7.82, "rate": "+0%",
     "text": "Liquid gasoline cannot burn on its own."},
    {"id": "s5_vapor_and_spark", "start_s": 7.95, "max_end_s": 10.72, "rate": "+0%",
     "text": "It needs the right mix of gas vapor and a hot spark."},
    {"id": "s6_lead_no_spark", "start_s": 10.84, "max_end_s": 12.88, "rate": "+0%",
     "text": "A normal lead bullet makes no spark."},
    {"id": "s7_punches_leaks", "start_s": 13.00, "max_end_s": 15.80, "rate": "+0%",
     "text": "It just punches a hole, and the gas quietly leaks out."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (36, 128, 260, 408, 540, 695, 868, 990)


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


def cutaway_open_factor(f: float) -> float:
    """0.0 = 100% solid sealed exterior steel tank; 1.0 = clean CNC front cutaway open."""
    ff = float(f)
    o = smoothstep(EV["cutaway_open_start"], EV["cutaway_open_end"], ff)
    c = smoothstep(EV["cutaway_close_start"], EV["cutaway_close_end"], ff)
    return clamp(o * (1.0 - c), 0.0, 1.0)


def hole_open_factor(f: float) -> float:
    """0.0 before bullet strike (f < 128); 1.0 crisp punched 9mm entry hole after f=132."""
    return smoothstep(EV["bullet_impact"], EV["hole_punched"], float(f))


def liquid_highlight_factor(f: float) -> float:
    """Subtle diegetic amber liquid highlight during Beat 2A ('Liquid gasoline cannot burn')."""
    ff = float(f)
    return clamp(smoothstep(350.0, 396.0, ff) * (1.0 - smoothstep(452.0, 488.0, ff)), 0.0, 1.0)


def vapor_highlight_factor(f: float) -> float:
    """Subtle diegetic vapor-pocket shimmer highlight during Beat 2B ('mix of gas vapor')."""
    ff = float(f)
    return clamp(smoothstep(486.0, 534.0, ff) * (1.0 - smoothstep(612.0, 650.0, ff)), 0.0, 1.0)


def bullet_pose(f: float) -> tuple[tuple[float, float, float], float, bool]:
    """Return `(nose_pos_xyz, spin_rad, visible)` for the spinning 9mm FMJ copper-lead bullet."""
    ff = float(f)
    if ff < 4.0:
        return ((BULLET_SPAWN_X, HOLE_Y, HOLE_Z), 0.0, False)
    # Shot 1A (4..78): supersonic approach toward stamped steel wall
    if ff <= 78.0:
        u = clamp((ff - 4.0) / 74.0, 0.0, 1.0)
        x = lerp(BULLET_SPAWN_X, -0.620, u ** 0.94)
        return ((x, HOLE_Y, HOLE_Z), u * 18.0, True)
    # Shot 1B (79..128): slams cleanly into steel tank wall at X = TANK_X0
    if ff <= EV["bullet_impact"]:
        u = clamp((ff - 78.0) / float(EV["bullet_impact"] - 78), 0.0, 1.0)
        x = lerp(-0.620, BULLET_IMPACT_X, u ** 0.95)
        return ((x, HOLE_Y, HOLE_Z), 18.0 + u * 10.0, True)
    # Penetrates inside tank & hides while tank is sealed (129..619)
    if ff < 620.0:
        u = smoothstep(EV["bullet_impact"], EV["bullet_impact"] + 24, ff)
        x = lerp(BULLET_IMPACT_X, -0.170, u)
        return ((x, HOLE_Y, HOLE_Z), 28.0 + u * 3.0, ff <= EV["bullet_impact"] + 12)
    # Beat 2B Slow-Mo Internal Replay (620..760): hydrodynamic drag glide -> unobstructed open amber chamber at f=695!
    if ff <= 760.0:
        u = smoothstep(620.0, 748.0, ff)
        drag = 1.0 - (1.0 - u) ** 2.25
        x = lerp(TANK_X0 + 0.045, BULLET_REST_X, drag)
        y = lerp(HOLE_Y, BULLET_GLIDE_Y, smoothstep(620.0, 638.0, ff))
        z = lerp(HOLE_Z - 0.004, HOLE_Z - 0.048, smoothstep(638.0, 748.0, ff))
        return ((x, y, z), 31.0 + u * 7.0, True)
    # Resting harmlessly on tank floor after cutaway closes
    return ((BULLET_REST_X, BULLET_GLIDE_Y, FUEL_Z_BOT + BULLET_RADIUS), 38.0, False)


def leak_stream_progress(f: float) -> float:
    """0.0 before leak starts (f=824); reaches 1.0 right as amber gasoline strikes concrete pad (f=846)."""
    return smoothstep(EV["leak_stream_start"], float(LEAK_HIT_FRAME), float(f))


def leak_stream_point(u: float, f: float = 900.0) -> tuple[float, float, float]:
    """Parabolic trajectory along leaking gasoline stream `u in [0, 1]` from bullet hole to puddle."""
    t = clamp(u, 0.0, 1.0) * LEAK_FLIGHT_T
    wob = 0.0026 * math.sin(float(f) * 0.24 - u * 8.5) * (u ** 0.8)
    x = LEAK_EXIT_POS[0] + LEAK_V0[0] * t
    y = LEAK_EXIT_POS[1] + LEAK_V0[1] * t + wob
    z = max(Z_GROUND + 0.002, LEAK_EXIT_POS[2] + LEAK_V0[2] * t - 0.5 * GRAVITY_Z * t * t)
    return (x, y, z)


def puddle_radius_at(f: float) -> float:
    """Expanding wet gasoline puddle radius (physical sqrt-area spread; already ~0.13m at f=868, ~0.32m at f=990)."""
    u = clamp((float(f) - float(LEAK_HIT_FRAME)) / 165.0, 0.0, 1.0)
    if u <= 0.0:
        return 0.0
    return PUDDLE_MAX_RADIUS * (u ** 0.48)


# 9:16 Cinema Camera Knots: (frame, loc, tgt, lens_mm, fstop, roll_deg)
# Non-stop dynamic choreography in EVERY beat (ZERO frozen tripod holds!), strict 180-deg axis (cam_y < 0), 1 cut at f=78->79.
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Shot 1A (1..78): Tight supersonic macro tracking spinning 1.85x 9mm bullet + pointed Mach-rim (0.55 shutter blur)
    (1.0,    (-1.285, -0.520, 0.852), (-1.375, -0.020, 0.835), 92.0, 4.0, -1.5),
    (36.0,   (-0.942, -0.495, 0.849), (-1.032, -0.020, 0.835), 96.0, 4.0, -0.9),
    (78.0,   (-0.550, -0.475, 0.846), (-0.640, -0.020, 0.835), 100.0, 4.0, -0.3),
    # Shot 1B (79..319): Unclipped full galvanized tank at impact (0128) -> wider recoil push-in with unclipped baseplates (0260)
    (79.0,   (-0.520, -2.440, 1.005), ( 0.015,  0.000, 0.825), 37.2, 3.8,  0.8),
    (128.0,  (-0.460, -2.320, 0.985), ( 0.015,  0.000, 0.825), 38.0, 3.6,  0.5),
    (195.0,  (-0.750, -2.200, 0.895), ( 0.010,  0.000, 0.785), 37.8, 3.5, -0.2),
    (260.0,  (-0.980, -2.140, 0.805), ( 0.005,  0.000, 0.745), 37.2, 3.4, -0.7),
    (319.0,  (-0.360, -1.780, 0.830), (-0.025,  0.000, 0.785), 38.0, 4.2,  0.2),
    # Beat 2 (320..760): Strictly monotonic slow push-in + subtle lateral glide at consistent level elevation (ZERO baseplate pop-in!)
    (366.0,  (-0.285, -1.535, 0.812), (-0.045,  0.000, 0.838), 38.0, 4.5,  0.4),
    (408.0,  (-0.235, -1.500, 0.815), (-0.042,  0.000, 0.842), 38.2, 4.6,  0.3),
    (476.0,  (-0.180, -1.475, 0.817), (-0.038, -0.015, 0.845), 38.5, 4.7,  0.0),
    (540.0,  (-0.125, -1.455, 0.818), (-0.034, -0.030, 0.848), 38.7, 4.8, -0.2),
    (618.0,  (-0.080, -1.440, 0.818), (-0.032, -0.060, 0.844), 38.9, 4.9, -0.2),
    (660.0,  (-0.058, -1.432, 0.818), (-0.030, -0.080, 0.842), 39.0, 5.0, -0.2),
    (695.0,  (-0.035, -1.425, 0.818), (-0.028, -0.095, 0.840), 39.1, 5.0, -0.2),
    (742.0,  ( 0.000, -1.435, 0.818), (-0.020, -0.080, 0.840), 38.8, 4.8, -0.2),
    (760.0,  (-0.080, -1.960, 0.835), (-0.020, -0.020, 0.790), 36.2, 4.5,  0.0),
    # Beat 3 (761..1050): Cutaway seals -> dynamic low-angle orbit tracking turbulent pouring fuel arc & organic wet puddle!
    (810.0,  (-0.740, -2.260, 0.855), (-0.170, -0.020, 0.680), 34.0, 4.6,  0.4),
    (868.0,  (-1.080, -2.380, 0.785), (-0.215, -0.020, 0.560), 32.0, 4.8,  0.6),
    (935.0,  (-0.800, -2.460, 0.650), (-0.230, -0.020, 0.515), 31.0, 5.0, -0.2),
    (990.0,  (-0.480, -2.520, 0.535), (-0.240, -0.020, 0.495), 30.0, 5.2, -0.8),
    (1050.0, (-0.340, -2.580, 0.495), (-0.245, -0.020, 0.485), 29.5, 5.4, -0.9),
)


def _catmull_val(p0: float, p1: float, p2: float, p3: float, u: float) -> float:
    return 0.5 * (
        (2.0 * p1) + (-p0 + p2) * u + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * (u * u)
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * (u * u * u)
    )


def camera_pose_at(f: float) -> dict[str, Any]:
    """Evaluate smooth 9:16 camera pose at frame `f` with clean hard cut across `f=78 -> 79`."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    seg_knots = [k for k in _CAM_KNOTS if (k[0] <= 78.0 if ff <= 78.0 else k[0] >= 79.0)]
    if ff <= seg_knots[0][0]:
        k = seg_knots[0]
        return {"loc": k[1], "tgt": k[2], "lens": k[3], "fstop": k[4], "roll_deg": k[5]}
    if ff >= seg_knots[-1][0]:
        k = seg_knots[-1]
        return {"loc": k[1], "tgt": k[2], "lens": k[3], "fstop": k[4], "roll_deg": k[5]}
    idx = 0
    for i in range(len(seg_knots) - 1):
        if seg_knots[i][0] <= ff <= seg_knots[i + 1][0]:
            idx = i
            break
    k0, k1 = seg_knots[max(0, idx - 1)], seg_knots[idx]
    k2, k3 = seg_knots[idx + 1], seg_knots[min(len(seg_knots) - 1, idx + 2)]
    u = clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    us = u * u * (3.0 - 2.0 * u)
    loc = tuple(_catmull_val(k0[1][j], k1[1][j], k2[1][j], k3[1][j], u) for j in range(3))
    tgt = tuple(_catmull_val(k0[2][j], k1[2][j], k2[2][j], k3[2][j], u) for j in range(3))
    return {
        "loc": loc,
        "tgt": tgt,
        "lens": lerp(k1[3], k2[3], us),
        "fstop": lerp(k1[4], k2[4], us),
        "roll_deg": lerp(k1[5], k2[5], us),
    }


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active hero focal AABB `(min_xyz, max_xyz)` for 9:16 8-corner framing QA."""
    ff = float(f)
    if ff <= 78.0:
        bpos, _, _ = bullet_pose(ff)
        return (
            (bpos[0] - BULLET_LEN * 1.15, HOLE_Y - 0.025, HOLE_Z - 0.030),
            (bpos[0] + 0.015, HOLE_Y + 0.025, HOLE_Z + 0.030),
        )
    if ff <= 165.0:
        return ((TANK_X0 - 0.02, TANK_Y0 - 0.02, TANK_Z0 - 0.01), (TANK_X1 + 0.10, TANK_Y1 + 0.02, TANK_Z1 + 0.12))
    if ff <= 319.0:
        return ((TANK_X0 - 0.02, TANK_Y0 - 0.02, 0.60), (0.14, 0.08, TANK_Z1 + 0.02))
    if ff <= 476.0:
        return ((-0.16, -0.15, FUEL_Z_BOT), (0.15, 0.08, FUEL_Z_TOP + 0.06))
    if ff <= 610.0:
        return ((-0.14, -0.14, FUEL_Z_TOP - 0.08), (0.16, 0.08, VAPOR_Z_TOP + 0.01))
    if ff <= 755.0:
        bpos, _, _ = bullet_pose(ff)
        return (
            (max(TANK_X0 + 0.01, bpos[0] - 0.12), BULLET_GLIDE_Y - 0.03, bpos[2] - 0.045),
            (min(TANK_X1 - 0.01, bpos[0] + 0.03), BULLET_GLIDE_Y + 0.03, bpos[2] + 0.045),
        )
    if ff <= 823.0:
        return ((TANK_X0 - 0.02, TANK_Y0 - 0.02, 0.60), (TANK_X1 + 0.02, TANK_Y1 + 0.02, TANK_Z1 + 0.02))
    return ((-0.78, -0.24, 0.02), (0.35, 0.21, TANK_Z1 + 0.04))
