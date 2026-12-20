"""pan_contract.py — S3-07 Pure-Python SSOT for `can-frying-pan-stop-bullet` (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "can-frying-pan-stop-bullet"
AUDIO_VERSION = "v1_cast_iron_pan_16s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 984, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 16.40 s (synced verbatim to en-US-BrianNeural)

ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09",
    "pbr_cast_iron": "Metal046B",
    "pbr_steel": "Metal009",
    "pbr_wood": "Wood051",
    "pbr_copper": "Metal048B",
    "vise_glb": "machinist_bench_vise.glb",
    "pistol_glb": "pistol_glock_9mm.glb",
    "bullet_glb": "bullet_9mm_parabellum.glb",
    "camera_glb": "high_speed_camera.glb",
    "tripod_glb": "optical_bench_tripod.glb",
    "flood_glb": "studio_flood_light.glb",
}
CYC_TEAL_LINEAR: tuple[float, float, float] = (0.016, 0.210, 0.286)

# Macro Ballistics Studio Scale (HERO_SCALE = 2.0: 4.5-5.0 mm physical wall = 0.010 m studio world)
HERO_SCALE = 2.0
PAN_BASE_R = 0.1550
PAN_RIM_R = 0.1950
PAN_WALL_T = 0.0100        # X = [0.0000 .. +0.0100] solid cast-iron base wall
PAN_DEPTH = 0.0480         # Flared cooking cavity X = [-0.0480 .. 0.0000]
PAN_HANDLE_Z1 = 0.3600     # Upright contoured handle + teardrop hole at top (+Z)
PAN_LUG_Z0 = -0.2420       # Bottom cast-iron helper tab clamped rigidly in machinist vise
PAN_HOLE_R = 0.0145        # Clean circular punched bore radius (slightly > bullet radius)
Z_BENCH_TOP = -0.4380      # Butcher-block ballistic bench top surface
Z_STUDIO_FLOOR = -1.5200

# 9x19mm FMJ Bullet & Pistol Geometry (bullet travels strictly +X along Y=0, Z=0)
PISTOL_MUZZLE_X = -0.5800
BULLET_RADIUS = 0.0125
BULLET_LEN = 0.0420
BULLET_SPAWN_X = -0.4400
BULLET_IMPACT_X = 0.0000
BULLET_EXIT_X = 0.3050

# 100% In-World 3D Diegetic Channel Branding (ZERO 2D overlay, clear of subtitles)
BRAND_REAR_TEXT = "GOYAL S MO"
BRAND_REAR_POS = (PAN_WALL_T + 0.0006, 0.0, 0.0880)
BRAND_FRONT_TEXT = "GOYAL S MO"
BRAND_FRONT_POS = (-0.0180, -0.1050, -0.2180)

BEATS: dict[str, tuple[int, int]] = {
    "B1A_MACRO_APPROACH": (1, 78),
    "B1B_FRONT_VISE_ESTABLISH": (79, 192),
    "B1C_THICK_ILLUSION_IMPACT": (193, 384),
    "B2_BRITTLE_CUTAWAY": (385, 612),
    "B3_PUNCH_THROUGH_SPALL": (613, 984),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1A_macro_mute_test", 1, 78),
    ("1B_front34_vise_brand", 79, 192),
    ("1C_tension_impact_kiss", 193, 384),
    ("2_cutaway_brittle_veins", 385, 612),
    ("3_rear_punch_spall_cone", 613, 984),
)
# Crisp hard cuts: 1A->1B (78), 1C->Cutaway (384), Cutaway->Sealed Rear Payoff (612)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 384, 612)

# IMMUTABLE Event Dictionary (synced +/- 1f to Voice Waveform & Real Foley)
EV: dict[str, int] = {
    "pistol_fire": 6,
    "bullet_whiz": 24,
    "vise_reveal": 79,
    "close_approach": 240,
    "front_impact": 350,
    "cutaway_enter": 385,
    "stress_veins_ignite": 440,
    "shear_crack_peak": 540,
    "bgm_silence_start": 606,   # 10.10 s — exact 300 ms digital silence begins
    "rear_cut_seal": 613,       # 10.22 s — sealed rear-3/4 angle
    "bgm_resume": 624,          # 10.40 s — exact 300 ms digital silence ends
    "punch_through": 626,       # 10.43 s — clean circular punch-through
    "spall_blast": 760,         # 12.67 s — "and blasts sharp" iron chips blast out rear
    "spall_scatter": 840,       # 14.00 s — "iron chips out the back" tumbling cascade
    "payoff_hold": 902,         # 15.03 s — clean silent visual payoff
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (ZERO fluff/additions)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "s1a_bullet_approach",
        "start_s": 0.08,
        "max_end_s": 3.94,
        "rate": "+0%",
        "text": "A 9mm bullet flies straight at a heavy cast-iron frying pan.",
    },
    {
        "id": "s1b_thick_illusion",
        "start_s": 4.02,
        "max_end_s": 5.70,
        "rate": "+0%",
        "text": "It looks thick enough to stop anything.",
    },
    {
        "id": "s1c_it_isnt",
        "start_s": 5.82,
        "max_end_s": 6.38,
        "rate": "+0%",
        "text": "It isn't.",
    },
    {
        "id": "s2a_hard_brittle",
        "start_s": 6.50,
        "max_end_s": 8.48,
        "rate": "+0%",
        "text": "Cast iron is hard, but it's brittle.",
    },
    {
        "id": "s2b_cant_bend",
        "start_s": 8.58,
        "max_end_s": 10.08,
        "rate": "+0%",
        "text": "It can't bend to absorb the hit.",
    },
    {
        "id": "s3_punch_and_spall",
        "start_s": 10.42,
        "max_end_s": 15.16,
        "rate": "+0%",
        "text": "The bullet punches a clean hole straight through and blasts sharp iron chips out the back.",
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

QA_HERO_FRAMES: tuple[int, ...] = (38, 128, 285, 354, 465, 565, 650, 790, 930)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp3(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def crack_front_progress(f: float) -> float:
    """Normalized 0..1.12 radial/dendritic crack growth across Beat 2 (`~0.42` at f=465, `1.04` at f=565)."""
    ff = float(f)
    if ff < EV["cutaway_enter"]:
        return 0.0
    if ff <= 465.0:
        return lerp(0.08, 0.42, smoothstep(EV["cutaway_enter"], 465.0, ff))
    if ff <= 565.0:
        return lerp(0.42, 1.04, smoothstep(465.0, 565.0, ff))
    return lerp(1.04, 1.12, smoothstep(565.0, 612.0, ff))


def stress_vein_progress(f: float) -> float:
    """Incandescent AgX molten amber-orange fracture vein emission multiplier across Beat 2."""
    ff = float(f)
    if ff < EV["cutaway_enter"] or ff >= EV["rear_cut_seal"]:
        return 0.0
    return clamp(0.65 + 0.40 * smoothstep(EV["cutaway_enter"], EV["shear_crack_peak"], ff), 0.0, 1.05)


def rim_glow_intensity(f: float) -> float:
    """Molten sheared bevel rim cooling multiplier (`~0.85` at f=650 -> `0.09` at f=790 -> exact `0.0` by f=900/930)."""
    ff = float(f)
    if ff < EV["rear_cut_seal"] or ff >= 900.0:
        return 0.0
    if ff < EV["punch_through"]:
        return lerp(0.28, 1.00, smoothstep(EV["rear_cut_seal"], EV["punch_through"], ff))
    if ff <= 650.0:
        return lerp(1.00, 0.85, smoothstep(EV["punch_through"], 650.0, ff))
    if ff <= 790.0:
        return lerp(0.85, 0.09, smoothstep(650.0, 790.0, ff) ** 0.72)
    return lerp(0.09, 0.0, smoothstep(790.0, 900.0, ff))


def spall_progress(f: float) -> float:
    """Normalized 0..1 ballistic spall expansion time after `punch_through`."""
    ff = float(f)
    if ff <= EV["punch_through"]:
        return 0.0
    return clamp((ff - EV["punch_through"]) / float(TOTAL_FRAMES - EV["punch_through"]), 0.0, 1.0)


def bullet_yaw_pitch_deg(f: float) -> tuple[float, float]:
    """Subtle post-penetration yaw/pitch destabilization after punching through cast iron (`f >= 626`)."""
    ff = float(f)
    if ff <= EV["punch_through"]:
        return (0.0, 0.0)
    u = spall_progress(ff)
    e = smoothstep(0.0, 0.45, u)
    return (11.0 * e + 2.0 * math.sin(u * 4.5), -6.5 * e - 1.5 * math.cos(u * 3.8))


def bullet_pose(f: float) -> tuple[float, float, float, float]:
    """Return `(nose_x, rad_scale, len_scale, spin_rad)` across approach, 3.1->8.7mm bite & rear exit."""
    ff = float(f)
    blunt = smoothstep(EV["front_impact"], EV["punch_through"] + 16, ff)
    rad_s, len_s = lerp(1.0, 1.12, blunt), lerp(1.0, 0.89, blunt)
    if ff <= 78.0:
        u = clamp((ff - 1.0) / 77.0, 0.0, 1.0)
        return (lerp(-0.3400, -0.1750, u), 1.0, 1.0, u * 18.0)
    if ff <= EV["front_impact"]:
        u = clamp((ff - 78.0) / float(EV["front_impact"] - 78), 0.0, 1.0)
        u_ease = 0.65 * smoothstep(0.0, 0.72, u) + 0.35 * smoothstep(0.72, 1.0, u)
        return (lerp(-0.1750, 0.0000, u_ease), 1.0, 1.0, 18.0 + u * 24.0)
    if ff <= EV["punch_through"]:
        bx = 0.0112 * (
            0.28 * smoothstep(EV["front_impact"], 465.0, ff)
            + 0.50 * smoothstep(465.0, 565.0, ff)
            + 0.22 * smoothstep(565.0, EV["punch_through"], ff)
        )
        u = clamp((ff - EV["front_impact"]) / float(EV["punch_through"] - EV["front_impact"]), 0.0, 1.0)
        return (bx, rad_s, len_s, 42.0 + u * 6.0)
    u = clamp((ff - EV["punch_through"]) / float(TOTAL_FRAMES - EV["punch_through"]), 0.0, 1.0)
    u_vel = 1.0 - (1.0 - u) ** 1.38
    return (lerp(0.0112, BULLET_EXIT_X, u_vel), rad_s, len_s, 48.0 + u * 28.0)


def _eval_shot_pose(
    f: float, f0: float, f1: float,
    loc0: tuple[float, float, float], loc1: tuple[float, float, float],
    tgt0: tuple[float, float, float], tgt1: tuple[float, float, float],
    lens0: float, lens1: float, fstop0: float, fstop1: float,
    roll0: float, roll1: float, subshot: str,
) -> dict[str, Any]:
    u = smoothstep(f0, f1, f)
    return {
        "loc": lerp3(loc0, loc1, u), "tgt": lerp3(tgt0, tgt1, u),
        "lens": lerp(lens0, lens1, u), "fstop": lerp(fstop0, fstop1, u),
        "roll_deg": lerp(roll0, roll1, u), "subshot": subshot,
    }


def camera_pose_at(f: float) -> dict[str, Any]:
    """Deterministic 9:16 3-Shot Hook + Dynamic Cutaway Push-In + Rear Spall Payoff cinema camera."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff <= 78.0:
        bx, _, _, _ = bullet_pose(ff)
        u = clamp((ff - 1.0) / 77.0, 0.0, 1.0)
        return {
            "loc": (bx - 0.165 + 0.028 * u, -0.530 + 0.025 * u, 0.020 - 0.008 * u),
            "tgt": (bx + 0.002, 0.0, -0.004),
            "lens": lerp(74.0, 70.0, u), "fstop": lerp(4.5, 4.2, u),
            "roll_deg": lerp(0.6, -0.4, u), "subshot": "1A_macro_mute_test",
        }
    if ff <= 192.0:
        return _eval_shot_pose(
            ff, 79.0, 192.0,
            (-0.840, -1.580, 0.068), (-0.740, -1.420, 0.058),
            (-0.035, 0.0, -0.042), (-0.025, 0.0, -0.048),
            50.0, 54.0, 4.2, 4.0, -0.4, 0.2, "1B_front34_vise_brand",
        )
    if ff <= 384.0:
        return _eval_shot_pose(
            ff, 193.0, 384.0,
            (-0.740, -1.420, 0.058), (-0.520, -1.060, 0.044),
            (-0.025, 0.0, -0.048), (-0.014, 0.0, -0.016),
            54.0, 68.0, 4.0, 3.8, 0.2, -0.5, "1C_tension_impact_kiss",
        )
    # Beat 2 (385..612): Dynamic macro push-in across animated brittle fracture propagation
    if ff <= 612.0:
        return _eval_shot_pose(
            ff, 385.0, 612.0,
            (-0.036, -0.635, 0.018), (0.022, -0.495, 0.010),
            (0.002, 0.0, -0.009), (0.006, 0.0, -0.010),
            72.0, 82.0, 5.0, 5.4, -0.5, 0.5, "2_cutaway_brittle_veins",
        )

    # Beat 3A (613..760): Sealed rear-3/4 explosive punch-through & high-speed spall eruption
    if ff <= 760.0:
        return _eval_shot_pose(
            ff, 613.0, 760.0,
            (0.660, -0.920, 0.065), (0.820, -1.240, 0.085),
            (0.035, 0.0, 0.008), (0.115, 0.0, 0.005),
            64.0, 56.0, 3.8, 4.0, -0.7, 0.2,
            "3_rear_punch_spall_cone",
        )

    # Beat 3B (761..984): Heroic slow-mo rear-3/4 pullback showcasing punched bore, spall cone & GOYAL S MO
    return _eval_shot_pose(
        ff, 761.0, float(TOTAL_FRAMES),
        (0.820, -1.240, 0.085), (0.880, -1.480, 0.095),
        (0.115, 0.0, 0.005), (0.085, 0.0, -0.022),
        56.0, 50.0, 4.0, 4.2, 0.2, 0.5,
        "3_rear_punch_spall_cone",
    )


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active focal hero AABB `((x0,y0,z0), (x1,y1,z1))` for 9:16 NDC framing QA."""
    ff = float(f)
    bx, _, ls, _ = bullet_pose(ff)
    if ff <= 78.0:
        # Macro bullet hero box
        return ((bx - BULLET_LEN * ls, -0.018, -0.018), (bx + 0.012, 0.018, 0.018))
    if ff <= 192.0:
        # Full skillet body + vise jaw lock + approaching bullet
        return ((min(bx - 0.04, -0.06), -0.14, -0.22), (0.03, 0.14, 0.22))
    if ff <= 384.0:
        # Skillet impact zone + closing 9mm
        return ((min(bx - 0.03, -0.05), -0.09, -0.14), (0.02, 0.09, 0.14))
    if ff <= 612.0:
        # Cutaway wall + stress fracture zone + biting bullet tip
        return ((-0.038, -0.012, -0.058), (0.024, 0.025, 0.058))
    # Rear punch-through bore + expanding spall cone
    sp = spall_progress(ff)
    x_hi = lerp(0.05, 0.28, sp)
    r_sp = lerp(0.06, 0.14, sp)
    return ((-0.02, -r_sp, -r_sp), (x_hi, r_sp, max(r_sp, 0.11)))
