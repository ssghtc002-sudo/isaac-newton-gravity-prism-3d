"""cardoor_contract.py — Pure-Python SSOT for S3-06 `can-car-door-stop-bullet` (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG, AUDIO_VERSION = "can-car-door-stop-bullet", "v1_car_door_18s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1080, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 18.00 s (synced to verbatim en-US-BrianNeural VO)

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "kloofendal_48d_partly_cloudy_puresky", "pbr_dirt": "dirt_floor",
    "pbr_rocks": "aerial_rocks_04", "pbr_rust": "rusty_metal_02",
    "pbr_steel": "Metal009", "pbr_cast_iron": "Metal032", "pbr_aluminum": "Metal038",
    "pbr_copper": "Metal048B", "pbr_lead": "Metal046B", "pbr_rubber": "Rubber004",
    "pbr_paint_metal": "PaintedMetal006", "pistol_glb": "pistol_glock_9mm.glb",
    "bullet_glb": "bullet_9mm_parabellum.glb", "cartridge_glb": "cartridge_9mm_parabellum.glb",
    "barrel_glb": "range_steel_barrel_01.glb", "rock_glb": "desert_boulder_rock.glb",
    "barrier_glb": "concrete_blast_barrier.glb",
}

# Station 1: Metallic Sedan Car Door on Steel Proving Stand (X = 0.000..0.145, Y = -0.34..0.78, Z = 0.54..1.42)
DOOR_X_OUTER, DOOR_X_INNER, DOOR_Y0, DOOR_Y1 = 0.0000, 0.1450, 0.0000, 0.7800
DOOR_Z_BOT, DOOR_Z_BELT, DOOR_Z_TOP, DOOR_HIT_Z, DOOR_WINDOW_X = 0.5400, 1.1600, 1.4200, 0.9400, 0.0640
DOOR_MOTOR_POS: tuple[float, float, float] = (0.0920, 0.1700, 0.8050)
DOOR_GLASS_HIT_FRAME, DOOR_INNER_PIERCE_FRAME = 424, 630

# Coaxial 9mm Glock Firing Rig aimed +X at (DOOR_X_OUTER, 0.0, DOOR_HIT_Z)
PISTOL_MUZZLE_X, PISTOL_MACRO_SCALE, PISTOL_SLIDE_STROKE_M = -0.6800, 1.650, -0.0680
PISTOL_ALIGN_EULER_DEG: tuple[float, float, float] = (90.0, -90.0, 0.0)
PISTOL_FIRE_START, PISTOL_MUZZLE_EXIT, PISTOL_FIRE_END = 10, 14, 30

# Hero 9mm Bullet Dimensions (optically crisp macro-ballistic 9:16 readability)
BULLET_RADIUS, BULLET_LEN = 0.0115, 0.0340
BULLET_COIN_RAD_MAX, BULLET_COIN_LEN_MIN = 2.35, 0.13

# Station 2: Open Front Car Engine Bay & Cast-Iron V8 Engine Block (SAME desert world, right beside door)
ENGINE_BAY_X, ENGINE_HIT_X, ENGINE_HIT_Y, ENGINE_HIT_Z = 2.2500, 2.0400, -0.0200, 0.9600
ENGINE_TRAY_Z, ENGINE_BULLET_START_X = 0.8520, 1.6600
COIN_REST_POS: tuple[float, float, float] = (1.9450, -0.5000, ENGINE_TRAY_Z)

# 100% In-World 3D Diegetic Channel Branding (bolted flush to proving-stand crossbeam & rear firewall)
DOOR_BRAND_TEXT, DOOR_BRAND_POS = "GOYAL S MO", (0.0720, -0.0260, 1.4720)
ENGINE_BRAND_TEXT, ENGINE_BRAND_POS = "GOYAL S MO", (2.2300, 0.4950, 1.4300)

BEATS: dict[str, tuple[int, int]] = {
    "B1A_HOOK_APPROACH": (1, 78), "B1B_IMPACT_CUTAWAY": (79, 305),
    "B2A_HOLLOW_CAVITY": (306, 630), "B2B_PUNCH_THROUGH": (631, 765), "B3_ENGINE_STOP_PAYOFF": (766, 1080),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1A_macro_approach", 1, 78), ("1B_impact_cutaway", 79, 305),
    ("2A_hollow_cavity", 306, 630), ("2B_exit_punch", 631, 765), ("3_engine_block_stop", 766, 1080),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Immutable Event Dictionary (synced +/- 1f to Voice Waveform & Foley — DO NOT SHIFT!)
EV: dict[str, int] = {
    "gun_fire": 14, "bullet_whiz": 32, "door_outer_hit": 78, "cutaway_start": 165, "cutaway_open": 245,
    "outer_punch": 288, "cavity_glide": 420, "motor_highlight": 585, "door_inner_exit": 675,
    "pan_to_engine": 775, "engine_shot_fire": 885,
    "bgm_silence_start": 927, "engine_impact": 942, "bgm_resume": 945,
    "coin_bounce": 1018, "payoff_hold": 1045,
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (56 words, zero fluff, natural +0% delivery)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1a_hook_hit", "start_s": 0.08, "max_end_s": 2.15, "rate": "+0%",
     "text": "A 9mm bullet hits a car door."},
    {"id": "b1b_myth_bust", "start_s": 2.22, "max_end_s": 5.15, "rate": "+0%",
     "text": "Most people think the steel door will stop it. It won't."},
    {"id": "b2a_hollow_inside", "start_s": 5.25, "max_end_s": 10.48, "rate": "+0%",
     "text": "Inside, a car door is mostly empty air, just two thin sheets of metal and a window motor."},
    {"id": "b2b_punch_through", "start_s": 10.55, "max_end_s": 12.85, "rate": "+0%",
     "text": "The bullet punches straight through both sides."},
    {"id": "b3_engine_block", "start_s": 13.30, "max_end_s": 16.65, "rate": "+0%",
     "text": "Only one part of a car stops bullets: the solid engine block."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (24, 62, 92, 265, 445, 595, 695, 835, 948, 1045)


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


def pistol_slide_dx(f: float) -> float:
    f = float(f)
    if f < 16.0 or f > 48.0:
        return 0.0
    if f <= 26.0:
        return PISTOL_SLIDE_STROKE_M * (smoothstep(16.0, 26.0, f) ** 0.78)
    return PISTOL_SLIDE_STROKE_M * (1.0 - smoothstep(26.0, 48.0, f))


def casing_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    f = float(f)
    p0 = (PISTOL_MUZZLE_X - 0.145, -0.020, DOOR_HIT_Z + 0.015)
    if f <= 18.0:
        return (p0, (0.0, 0.0, 0.0))
    t = (f - 18.0) / float(FPS)
    return (
        (p0[0] - 0.12 * t, p0[1] - 0.42 * t, max(0.02, p0[2] + 1.35 * t - 3.60 * t * t)),
        (t * 28.0, t * 44.0, t * 18.0),
    )


def door_cutaway_open(f: float) -> float:
    """0.0 = solid seamless closed exterior door (f < 165); 1.0 = CNC cutaway revealing hollow cavity."""
    return smoothstep(float(EV["cutaway_start"]), float(EV["cutaway_open"]), float(f))


def door_outer_dent(f: float) -> float:
    return smoothstep(float(EV["door_outer_hit"]), float(EV["door_outer_hit"] + 28), float(f))


def door_entry_peel(f: float) -> float:
    """Forward (+X) inward petaling on outer door skin as bullet punches through (active cleanly by f=265)."""
    return smoothstep(238.0, 300.0, float(f))


def door_exit_peel(f: float) -> float:
    """Forward (+X) outward petaling on inner steel & upholstery starting strictly at pierce frame 630."""
    return smoothstep(float(DOOR_INNER_PIERCE_FRAME), float(EV["door_inner_exit"] + 16), float(f))


def door_bullet_pose(f: float) -> dict[str, Any]:
    """Deterministic trajectory of Bullet #1 through the hollow car door along Y=0, Z=DOOR_HIT_Z."""
    f = float(f)
    if f < float(PISTOL_MUZZLE_EXIT):
        return {"nose_x": PISTOL_MUZZLE_X - 0.02, "spin": 0.0, "visible": False}
    if f <= float(EV["door_outer_hit"]):
        u = clamp((f - PISTOL_MUZZLE_EXIT) / float(EV["door_outer_hit"] - PISTOL_MUZZLE_EXIT), 0.0, 1.0)
        return {"nose_x": lerp(PISTOL_MUZZLE_X, DOOR_X_OUTER, u ** 0.94), "spin": u * 24.0, "visible": True}
    if f <= float(EV["outer_punch"]):
        u = smoothstep(float(EV["door_outer_hit"]), float(EV["outer_punch"]), f)
        return {"nose_x": lerp(DOOR_X_OUTER, DOOR_X_OUTER + 0.024, u), "spin": 24.0 + 6.0 * u, "visible": True}
    if f <= float(EV["door_inner_exit"]):
        c_knots = ((288.0, 0.024), (356.0, 0.043), (424.0, 0.064), (445.0, 0.082), (520.0, 0.106), (595.0, 0.125), (630.0, 0.138), (675.0, DOOR_X_INNER + 0.005))
        seg = len(c_knots) - 2
        for i in range(len(c_knots) - 1):
            if f <= c_knots[i + 1][0]:
                seg = i
                break
        k0, k1 = c_knots[max(0, seg - 1)], c_knots[seg]
        k2, k3 = c_knots[seg + 1], c_knots[min(len(c_knots) - 1, seg + 2)]
        tc = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
        nx = clamp(_catmull(k0[1], k1[1], k2[1], k3[1], tc), 0.024, DOOR_X_INNER + 0.005)
        u = clamp((f - float(EV["outer_punch"])) / float(EV["door_inner_exit"] - EV["outer_punch"]), 0.0, 1.0)
        return {"nose_x": nx, "spin": 30.0 + 22.0 * u, "visible": True}
    if f <= 775.0:
        u = clamp((f - float(EV["door_inner_exit"])) / (775.0 - float(EV["door_inner_exit"])), 0.0, 1.0)
        return {"nose_x": lerp(DOOR_X_INNER + 0.005, 0.960, u ** 1.15), "spin": 52.0 + 20.0 * u, "visible": True}
    return {"nose_x": 1.080, "spin": 72.0, "visible": False}


def engine_bullet_pose(f: float) -> dict[str, Any]:
    """Deterministic trajectory of Bullet #2 slamming V8 boss (~20mm contact), flattening & seating FLAT on rail."""
    f = float(f)
    f_fire = float(EV["engine_shot_fire"])
    f_imp = float(EV["engine_impact"])
    f_bnc = float(EV["coin_bounce"])
    rx, ry, rz = COIN_REST_POS
    if f < f_fire:
        return {
            "pos": (ENGINE_BULLET_START_X, ENGINE_HIT_Y, ENGINE_HIT_Z),
            "rad_s": 1.0, "len_s": 1.0, "mushroom": 0.0, "rot": (0.0, 0.0, 0.0), "visible": False,
        }
    if f <= f_imp:
        u = clamp((f - f_fire) / max(1.0, f_imp - f_fire), 0.0, 1.0)
        return {
            "pos": (lerp(ENGINE_BULLET_START_X, ENGINE_HIT_X, u ** 0.95), ENGINE_HIT_Y, ENGINE_HIT_Z),
            "rad_s": 1.0, "len_s": 1.0, "mushroom": 0.0, "rot": (u * 22.0, 0.0, 0.0), "visible": True,
        }
    mush = smoothstep(f_imp, f_imp + 9.0, f)
    rad_s = lerp(1.0, BULLET_COIN_RAD_MAX, mush)
    len_s = lerp(1.0, BULLET_COIN_LEN_MIN, mush)
    if f <= f_imp + 12.0:
        u = smoothstep(f_imp, f_imp + 12.0, f)
        # Pressed directly against cast-iron impact crater (`x = ENGINE_HIT_X - 0.002`) during f=942..954!
        return {
            "pos": (lerp(ENGINE_HIT_X - 0.001, ENGINE_HIT_X - 0.004, u), ENGINE_HIT_Y, ENGINE_HIT_Z),
            "rad_s": rad_s, "len_s": len_s, "mushroom": mush, "rot": (22.0, -0.08 * u, 0.05 * u), "visible": True,
        }
    if f <= f_bnc:
        u = clamp((f - (f_imp + 12.0)) / max(1.0, f_bnc - (f_imp + 12.0)), 0.0, 1.0)
        px = lerp(ENGINE_HIT_X - 0.004, rx + 0.008, u)
        py = lerp(ENGINE_HIT_Y, ry + 0.028, u)
        arc = 0.052 * math.sin(math.pi * u)
        pz = lerp(ENGINE_HIT_Z, rz + 0.004, u * u) + arc
        # Rotate smoothly toward flat horizontal rest `(0.0, -pi/2, 0.35)` so hammered lead face faces +Z!
        return {
            "pos": (px, py, pz), "rad_s": rad_s, "len_s": len_s, "mushroom": 1.0,
            "rot": (lerp(22.0, 0.0, u), lerp(-0.08, -0.5 * math.pi, u), lerp(0.05, 0.35, u)), "visible": True,
        }
    dt = (f - f_bnc) / float(FPS)
    fade = 1.0 - smoothstep(1030.0, 1039.0, f)
    hop = 0.015 * math.exp(-dt * 8.2) * abs(math.sin(dt * 12.5)) * fade
    u_set = smoothstep(f_bnc, 1036.0, f)
    px = lerp(rx + 0.008, rx, u_set)
    py = lerp(ry + 0.028, ry, u_set)
    # 100% FLAT seated under gravity on top of steel crossmember rail (`min_z == ENGINE_TRAY_Z`, ZERO levitation/tilt!)
    return {
        "pos": (px, py, rz + hop), "rad_s": rad_s, "len_s": len_s, "mushroom": 1.0,
        "rot": (0.0, -0.5 * math.pi, 0.35), "visible": True,
    }


def highlight_weights(f: float) -> dict[str, float]:
    """Sequential diegetic Fresnel rim pulses (0265 outer steel -> 0445 glass -> 0595 window motor -> 0695 exit)."""
    f = float(f)
    def _pulse(a: float, b: float) -> float:
        return smoothstep(a, a + 14.0, f) * (1.0 - smoothstep(b - 14.0, b, f))
    return {
        "outer_skin": _pulse(235.0, 335.0) + _pulse(490.0, 555.0),
        "glass_pane": _pulse(395.0, 495.0),
        "inner_skin": _pulse(540.0, 745.0),
        "window_motor": _pulse(555.0, 625.0),
        "upholstery_exit": _pulse(635.0, 745.0),
        "engine_block": 0.0,
    }


# Continuous One-Take 9:16 Camera Knots: (frame, loc, tgt, lens_mm, fstop, roll_deg)
# Strict 180-deg axis (cam_y < 0 ALWAYS); targets centered vertically above subtitle zone.
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    (-1.050, -1.780, 0.990), (-0.540,  0.000, 0.920), 66.0, 2.8,  0.3),
    (24.0,   (-0.920, -1.820, 0.990), (-0.540,  0.000, 0.920), 66.0, 2.6,  0.2),
    (42.0,   (-0.560, -1.720, 0.990), (-0.320,  0.000, 0.920), 72.0, 2.4,  0.0),
    (62.0,   (-0.220, -1.580, 0.985), (-0.090,  0.000, 0.920), 76.0, 2.2, -0.3),
    (78.0,   (-0.360, -1.620, 1.020), ( 0.000,  0.040, 0.940), 66.0, 2.6, -0.5),
    (105.0,  (-0.620, -2.050, 1.120), ( 0.070,  0.100, 1.040), 54.0, 3.2, -0.4),
    (175.0,  (-0.560, -2.180, 1.140), ( 0.070,  0.100, 1.050), 52.0, 3.2,  0.1),
    (245.0,  (-0.220, -1.420, 1.000), ( 0.065,  0.050, 0.920), 64.0, 2.8,  0.4),
    (305.0,  (-0.080, -1.240, 0.970), ( 0.070,  0.050, 0.905), 66.0, 2.8,  0.4),
    (445.0,  ( 0.080, -1.160, 0.955), ( 0.075,  0.070, 0.900), 64.0, 2.8,  0.0),
    (595.0,  ( 0.140, -1.180, 0.920), ( 0.085,  0.090, 0.875), 62.0, 2.8, -0.4),
    (695.0,  ( 0.280, -1.180, 0.960), ( 0.155,  0.040, 0.915), 60.0, 2.6, -0.6),
    (765.0,  ( 0.720, -1.680, 1.040), ( 0.740,  0.040, 0.940), 52.0, 3.2, -0.2),
    (835.0,  ( 1.560, -2.280, 1.160), ( 2.120,  0.040, 0.980), 48.0, 3.6,  0.3),
    (900.0,  ( 1.580, -1.780, 1.040), ( 2.040, -0.010, 0.950), 58.0, 2.8,  0.5),
    (948.0,  ( 1.640, -1.160, 1.075), ( 2.035, -0.015, 0.955), 74.0, 2.8, -0.3),
    (1015.0, ( 1.690, -1.290, 0.985), ( 2.065, -0.005, 0.935), 52.0, 3.8, -0.1),
    (1045.0, ( 1.725, -1.320, 0.985), ( 2.090,  0.015, 0.940), 47.0, 4.2,  0.1),
    (1080.0, ( 1.715, -1.350, 0.990), ( 2.095,  0.020, 0.945), 46.0, 4.2,  0.2),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """Continuous 9:16 outdoor desert ballistics cinema camera across Door & V8 Engine Block."""
    f, knots = clamp(float(f), 1.0, float(TOTAL_FRAMES)), _CAM_KNOTS
    seg = len(knots) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = clamp(_catmull(k0[3], k1[3], k2[3], k3[3], t), 42.0, 92.0)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 5.6)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def _lerp_aabb(
    a: tuple[tuple[float, float, float], tuple[float, float, float]],
    b: tuple[tuple[float, float, float], tuple[float, float, float]],
    t: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (lerp3(a[0], b[0], t), lerp3(a[1], b[1], t))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Focal hero AABB per beat for 9:16 8-corner framing & subtitle-clearance QA."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    b_gun = ((-0.74, -0.03, 0.80), (-0.34, 0.04, 1.05))
    b_mid = ((-0.46, -0.03, 0.82), (-0.18, 0.04, 1.05))
    b_whiz = ((-0.22, -0.03, 0.83), (0.04, 0.04, 1.04))
    b_door = ((-0.08, -0.02, 0.76), (0.20, 0.22, 1.38))
    b_cavity = ((-0.02, -0.01, 0.77), (0.16, 0.14, 1.08))
    b_motor = ((0.00, 0.00, 0.75), (0.17, 0.18, 1.04))
    b_exit = ((0.05, -0.02, 0.80), (0.28, 0.10, 1.05))
    b_pan = ((0.55, -0.04, 0.80), (0.95, 0.10, 1.08))
    b_eng_wide = ((1.86, -0.10, 0.76), (2.40, 0.18, 1.24))
    b_eng_hit = ((1.92, -0.05, 0.82), (2.16, 0.06, 1.05))
    # 2-plane hero payoff AABB: foreground gleaming coin + V8 silver impact gouge focal zone
    b_eng_payoff = ((1.89, -0.52, 0.83), (2.10, 0.02, 1.08))
    if f <= 24.0:
        return b_gun
    if f <= 46.0:
        return _lerp_aabb(b_gun, b_mid, smoothstep(24.0, 42.0, f))
    if f <= 66.0:
        return _lerp_aabb(b_mid, b_whiz, smoothstep(46.0, 62.0, f))
    if f <= 165.0:
        return _lerp_aabb(b_whiz, b_door, smoothstep(66.0, 105.0, f))
    if f <= 285.0:
        return _lerp_aabb(b_door, b_cavity, smoothstep(185.0, 260.0, f))
    if f <= 520.0:
        return b_cavity
    if f <= 640.0:
        return _lerp_aabb(b_cavity, b_motor, smoothstep(520.0, 585.0, f))
    if f <= 720.0:
        return _lerp_aabb(b_motor, b_exit, smoothstep(640.0, 690.0, f))
    if f <= 785.0:
        return _lerp_aabb(b_exit, b_pan, smoothstep(720.0, 765.0, f))
    if f <= 855.0:
        return _lerp_aabb(b_pan, b_eng_wide, smoothstep(785.0, 835.0, f))
    if f <= 965.0:
        return _lerp_aabb(b_eng_wide, b_eng_hit, smoothstep(875.0, 935.0, f))
    return _lerp_aabb(b_eng_hit, b_eng_payoff, smoothstep(975.0, 1030.0, f))
