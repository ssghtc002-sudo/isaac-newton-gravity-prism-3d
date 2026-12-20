"""armor_contract.py — Pure-Python SSOT for S3-02 `can-knights-armor-stop-bullet` V2 (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "can-knights-armor-stop-bullet"
AUDIO_VERSION = "v1_knights_armor_19s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1140, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 19.00 s

ASSET_IDS: dict[str, str] = {
    "hdri_armory": "studio_small_09",
    "pbr_steel": "Metal009",
    "pbr_stand_steel": "Metal032",
    "pbr_leather": "Leather027",
    "pbr_gambeson": "Fabric026",
    "pbr_stone": "Rock035",
    "pbr_bench_wood": "Wood051",
    "bullet_glb": "bullet_9mm_parabellum.glb",
    "thorax_glb": "zanatomy_thorax.glb",
}

# Physical Hero Dimensions (meters, breastplate impact apex at origin (0, 0, 0), facing -X)
PLATE_WALL_T = 0.0030        # 3.0 mm forged medieval Gothic steel breastplate (solidified strictly +X inward!)
PLATE_DENT_MAX = 0.0165      # 16.5 mm deep concave proof dent (NEVER punches a hole!)
PLATE_FLEX_MAX = 0.0062      # +6.2 mm dynamic inward elastic flex slam in Beat 2B
PLATE_Z0, PLATE_Z1 = -0.165, 0.188
PLATE_HALF_Y = 0.172
PLATE_CURVE_R = 0.315        # Globose convex medieval chest curvature radius

# Tight realistic layer spacing: gambeson compresses physically against Ribs 3-5 during Beat 2B dent flex (gap >= 2.2mm)
GAMBESON_X0, GAMBESON_X1 = 0.0110, 0.0260
TORSO_X0, TORSO_X1 = 0.030, 0.236
TORSO_HALF_Y = 0.156
TORSO_Z0, TORSO_Z1 = -0.185, 0.205
RIBCAGE_FRONT_X = 0.036      # Z-Anatomy sternum/anterior ribs front X right behind compressed gambeson

Z_BENCH_TOP = -0.295
Z_STAND_SHELF = -0.192
BRAND_TEXT = "GOYAL S MO"
# Angled chamfered front-3/4 base plaque strictly PROUD on outside of forged-steel stand chamfer
BRAND_POS = (-0.044, -0.156, -0.228)
BRAND_NORMAL_YAW_DEG = -32.0
BRAND_HALF_W = 0.054

# 9mm Parabellum FMJ Projectile (coaxial along +X aiming dead-center at (0, 0, 0))
BULLET_RADIUS = 0.0046       # 9.2 mm real 9mm caliber
BULLET_LEN = 0.0155          # 15.5 mm projectile length
PANCAKE_REST_POS = (-0.086, -0.072, Z_STAND_SHELF + 0.0038)

# 3-Shot Hook (0-5s) + Single-Scene Continuous Medieval Armory World
BEATS: dict[str, tuple[int, int]] = {
    "B1_HOOK_FLATTEN_DENT": (1, 720),
    "B2_TWIST_XRAY_RIBS": (721, 1060),
    "B3_PAYOFF_DENT_TRAUMA": (1061, 1140),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1A_macro_bullet_approach", 1, 78),
    ("1B_breastplate_impact", 79, 216),
    ("1C_flatten_shockwave", 217, 534),
    ("1D_deep_dent_drop", 535, 720),
    ("2A_false_safety", 721, 840),
    ("2B_xray_rib_trauma", 841, 1060),
    ("3_payoff_intact_glow", 1061, 1140),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 216, 534, 720, 840, 1060)

# IMMUTABLE Event Dictionary (locked +/- 1f to Voice Waveform & Real Studio Foley — DO NOT SHIFT!)
EV: dict[str, int] = {
    "gunshot_fire": 6,
    "hook_bullet_whiz": 14,
    "plate_reveal_cut": 79,
    "bullet_approach_whoosh": 170,
    "bullet_plate_impact": 192,
    "sparks_burst": 193,
    "lead_flatten_start": 218,
    "lead_flatten_peak": 336,
    "shockwave_start": 318,
    "shockwave_spread_peak": 456,
    "dent_reveal_cut": 535,
    "pancake_detach": 556,
    "pancake_land_base": 644,
    "false_safety_cut": 721,
    "bgm_silence_start": 822,
    "bgm_resume": 840,
    "cutaway_slice_open": 841,
    "dent_flex_slam": 872,
    "trauma_wave_hit_ribs": 912,
    "rib_crack_snap": 946,
    "sledgehammer_peak": 992,
    "payoff_pullback": 1061,
    "payoff_settle": 1110,
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (56 words, en-US-BrianNeural, rate=+0%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1a_hook_fires", "start_s": 0.06, "max_end_s": 3.62, "rate": "+0%",
     "text": "A 9mm bullet fires straight at a medieval steel breastplate."},
    {"id": "b1b_curved_flatten", "start_s": 3.68, "max_end_s": 8.94, "rate": "+0%",
     "text": "The curved chest plate is forged thick enough to flatten the soft lead tip and spread the shock sideways."},
    {"id": "b1c_deep_dent", "start_s": 9.00, "max_end_s": 11.96, "rate": "+0%",
     "text": "The bullet never punches through—it only leaves a deep dent."},
    {"id": "b2a_walks_away", "start_s": 12.04, "max_end_s": 13.74, "rate": "+0%",
     "text": "You'd think the knight walks away fine."},
    {"id": "b2b_he_doesnt", "start_s": 14.02, "max_end_s": 14.66, "rate": "+0%",
     "text": "He doesn't."},
    {"id": "b3_sledgehammer", "start_s": 14.72, "max_end_s": 17.78, "rate": "+0%",
     "text": "That impact still slams into his ribs like a sledgehammer."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 390, "outline_px": 4, "shadow_px": 2, "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (36, 138, 196, 336, 444, 620, 780, 916, 986, 1110)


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


def plate_outer_x(y: float, z: float) -> float:
    """Analytic outer surface X(y, z) of the curved Gothic breastplate with crisp medial tapul keel (apex at 0,0,0)."""
    dy = clamp(y, -PLATE_HALF_Y, PLATE_HALF_Y)
    dz = clamp(z, PLATE_Z0, PLATE_Z1)
    cx = PLATE_CURVE_R - math.sqrt(max(1e-6, PLATE_CURVE_R * PLATE_CURVE_R - dy * dy))
    # Globose chest fullness (protruding slightly forward around chest center, receding smoothly toward neck & waist)
    vz = 0.028 * ((dz / 0.188) ** 2)
    # Pronounced Gothic central medial tapul keel ridge peaking at y=0 (exact X=0.000 at y=0, z=0!)
    tapul = 0.0115 * (1.0 - math.exp(-((abs(dy) / 0.036) ** 1.35)))
    return cx + vz + tapul


def dent_displacement_x(r: float, dent_val: float, flex_val: float = 0.0) -> float:
    """Inward (+X) smooth parabolic forged concave proof dent + gentle shoulder roll (ZERO V-kink)."""
    dent_in = PLATE_DENT_MAX * math.exp(-((r / 0.0265) ** 2.0))
    rim_out = -0.0017 * math.exp(-(((r - 0.042) / 0.017) ** 2.0))
    flex_in = PLATE_FLEX_MAX * math.exp(-((r / 0.050) ** 2.0))
    return dent_val * (dent_in + rim_out) + flex_val * flex_in


# ── Deterministic Mechanism Kinematics (Shared across 3D, VFX, Camera & QA) ──

def steel_dent_factor(f: float) -> float:
    """0->1 concave proof dent punched into curved Gothic breastplate (permanent after f=325)."""
    return smoothstep(192.0, 325.0, float(f))


def steel_dent_flex_pulse(f: float) -> float:
    """Dynamic inward elastic flex slam during Beat 2B cutaway blunt-trauma replay (0..1)."""
    f = float(f)
    if f < 855.0 or f > 1055.0:
        return 0.0
    rise = smoothstep(855.0, 892.0, f)
    decay = 1.0 - 0.65 * smoothstep(930.0, 1045.0, f)
    return clamp(rise * decay, 0.0, 1.0)


def bullet_nose_x(f: float) -> float:
    """9mm bullet nose X along flight path, cleanly seated ON TOP of dent front surface (`<= dent_x - 1.5mm`)."""
    f = float(f)
    if f <= 78.0:
        return lerp(-0.138, -0.038, (f - 1.0) / 77.0)
    if f <= 192.0:
        u = clamp((f - 79.0) / 113.0, 0.0, 1.0)
        return lerp(-0.185, -0.0012, u ** 1.08)
    # Track exact concave dent surface minus 1.8mm clearance so splayed pancake NEVER buries into steel!
    dent_x = dent_displacement_x(0.0, steel_dent_factor(f), 0.0)
    return dent_x - 0.0018


def bullet_pancake_factor(f: float) -> float:
    """0->1 smooth mushrooming/pancaking of soft lead-copper 9mm bullet against forged steel."""
    return smoothstep(192.0, 336.0, float(f))


def pancake_world_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return (location, rotation_deg) of the 9mm bullet / flattened pancake across full 19s timeline."""
    f = float(f)
    if f < 556.0:
        if f <= 78.0:
            spin_deg = f * 6.0
        elif f < 192.0:
            spin_deg = 468.0 + (f - 78.0) * 18.0
        else:
            spin_deg = 2520.0 + (f - 192.0) * 4.0 * (1.0 - smoothstep(192.0, 260.0, f))
        return ((bullet_nose_x(f), 0.0, 0.0), (spin_deg, 0.0, 0.0))
    if f < 644.0:
        u = clamp((f - 556.0) / 88.0, 0.0, 1.0)
        p0 = (bullet_nose_x(555.0), 0.0, 0.0)
        p1 = PANCAKE_REST_POS
        x = lerp(p0[0], p1[0], u) - 0.036 * math.sin(math.pi * u)
        y = lerp(p0[1], p1[1], u)
        z = lerp(p0[2], p1[2], u * u) + 0.016 * math.sin(math.pi * u)
        return ((x, y, z), (u * 210.0, u * 82.0, u * 42.0))
    if f < 668.0:
        ub = clamp((f - 644.0) / 24.0, 0.0, 1.0)
        hop = 0.008 * abs(math.sin(math.pi * ub)) * (1.0 - ub)
        return ((PANCAKE_REST_POS[0], PANCAKE_REST_POS[1], PANCAKE_REST_POS[2] + hop), (210.0, 82.0, 42.0))
    return (PANCAKE_REST_POS, (210.0, 82.0, 42.0))


def shockwave_progress(f: float) -> float:
    """0->1 radial cyan-amber kinetic shockwave spreading sideways across breastplate curvature (delayed >f=198)."""
    f = float(f)
    if f < 200.0 or f > 534.0:
        return 0.0
    if f < 318.0:
        return 0.20 * smoothstep(200.0, 318.0, f)
    return clamp(0.20 + 0.80 * smoothstep(318.0, 515.0, f), 0.0, 1.0)


def shockwave_intensity(f: float) -> float:
    f = float(f)
    if f < 200.0 or f > 534.0:
        return 0.0
    return smoothstep(200.0, 238.0, f) * (1.0 - smoothstep(485.0, 534.0, f))


def trauma_wave_progress(f: float) -> float:
    """0->1 crimson-amber blunt-trauma shockwave slamming from steel dent through padding into ribs."""
    f = float(f)
    if f < 860.0 or f > 1060.0:
        return 0.0
    return smoothstep(860.0, 1020.0, f)


def rib_crack_factor(f: float) -> float:
    """0->1 inward flex & stress fracture of 3 central anterior ribs (persists into Beat 3 payoff!)."""
    return smoothstep(916.0, 995.0, float(f))


def xray_window_factor(f: float) -> float:
    """Crystal-clear Fresnel X-ray chest portal during Beat 3 payoff showing fractured crimson ribs inside dented steel."""
    return smoothstep(1061.0, 1084.0, float(f))


def bullet_visible_in_flight(f: float) -> bool:
    return 1.0 <= float(f) <= 556.0


# ── Distinct Differentiated 9:16 Cinema Camera Choreography (ZERO Static Holds!) ──

def camera_pose_at(f: float) -> dict[str, Any]:
    """Return continuous non-stop 9:16 camera pose (`cam_y < 0` 180-deg axis strictly preserved)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))

    if f <= 78.0:
        # Shot 1A: 3/4 side-oblique macro tracking rifled copper side profile + ogive nose aiming AT gleaming Gothic steel!
        u = (f - 1.0) / 77.0
        bx = bullet_nose_x(f)
        loc = (lerp(bx - 0.104, bx - 0.092, u), lerp(-0.096, -0.088, u), lerp(0.011, 0.008, u))
        tgt = (lerp(bx + 0.003, bx + 0.001, u), lerp(0.000, 0.000, u), lerp(0.000, -0.001, u))
        return {"loc": loc, "tgt": tgt, "lens": lerp(42.0, 44.5, u), "fstop": 6.0, "roll_deg": lerp(-1.8, -0.4, u)}

    if f <= 216.0:
        # Shot 1B: Dramatic low-angle hero push-in sweeping up toward fluted breastplate & bullet slam at f=192
        u = (f - 79.0) / 137.0
        loc = lerp3((-0.90, -1.08, -0.14), (-0.70, -0.92, -0.06), u)
        tgt = lerp3((0.04, -0.01, -0.04), (0.04, -0.01, -0.04), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(37.0, 42.0, u), "fstop": 6.3, "roll_deg": lerp(-1.4, 0.4, u)}

    if f <= 534.0:
        # Shot 1C: Slow-Mo Macro Orbit — Glossy Copper-Lead Pancake + Razor-Thin Translucent Shockwave (plaque cleanly below!)
        u = (f - 217.0) / 317.0
        ang = lerp(-0.84, -0.26, smoothstep(0.0, 1.0, u))
        rad = lerp(0.70, 0.76, u)
        loc = (rad * math.sin(ang) + 0.01, -rad * math.cos(ang), lerp(0.044, 0.082, math.sin(math.pi * u)))
        tgt = lerp3((0.015, 0.0, 0.002), (0.020, 0.0, 0.006), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(52.0, 52.0, u), "fstop": 5.6, "roll_deg": lerp(-1.2, 1.0, u)}

    if f <= 720.0:
        # Shot 1D: Tighter low tracking tilt following crushed pancake down from deep steel dent onto stand shelf
        u = (f - 535.0) / 185.0
        loc = lerp3((-0.62, -0.88, 0.03), (-0.64, -0.92, -0.10), u)
        tgt = lerp3((0.02, -0.02, -0.03), (0.01, -0.03, -0.08), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(44.0, 40.0, u), "fstop": 6.3, "roll_deg": lerp(0.8, -0.6, u)}

    if f <= 840.0:
        # Shot 2A: Distinct dramatic heroic low-angle tighter front-3/4 showcase of gleaming 16.5mm proof dent into 300ms silence
        u = (f - 721.0) / 119.0
        loc = lerp3((-1.10, -0.72, -0.17), (-0.98, -0.64, -0.12), u)
        tgt = lerp3((0.02, -0.01, -0.062), (0.02, -0.01, -0.056), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(39.0, 42.0, u), "fstop": 6.3, "roll_deg": lerp(1.2, -0.4, u)}

    if f <= 1060.0:
        # Shot 2B: Intimate CNC cutaway + anatomical rib snap (resting pancake & plaque cleanly off-screen!)
        u = (f - 841.0) / 219.0
        loc = lerp3((-0.02, -0.78, 0.036), (0.09, -0.74, 0.022), u)
        tgt = lerp3((0.098, -0.01, -0.002), (0.102, -0.01, -0.004), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(53.0, 55.0, u), "fstop": 5.6, "roll_deg": lerp(0.8, -0.8, u)}

    # Shot 3: Sweeping elevated 3/4 crane pullback — intact dented steel + crystal-clear X-ray rib portal + GOYAL S MO
    u = (f - 1061.0) / max(1.0, float(TOTAL_FRAMES - 1061))
    loc = lerp3((-0.72, -1.02, 0.14), (-0.88, -1.22, 0.24), u)
    tgt = lerp3((0.04, -0.01, -0.055), (0.04, -0.01, -0.055), u)
    return {"loc": loc, "tgt": tgt, "lens": lerp(41.0, 38.0, u), "fstop": 6.3, "roll_deg": lerp(-0.5, 0.0, u)}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active hero mechanism AABB for 8-corner NDC framing QA."""
    f = float(f)
    if f <= 78.0:
        bx = bullet_nose_x(f)
        return ((bx - 0.018, -0.008, -0.008), (bx + 0.010, 0.008, 0.008))
    if 217.0 <= f <= 534.0:
        return ((-0.016, -0.095, -0.095), (0.060, 0.095, 0.095))
    if 841.0 <= f <= 1060.0:
        return ((0.000, -0.090, -0.095), (0.165, 0.090, 0.095))
    if 535.0 <= f <= 720.0:
        return ((-0.056, -0.145, -0.205), (0.175, 0.145, 0.145))
    # Full breastplate + torso + stand collar + brand plaque (Shots 1B, 2A, 3)
    return ((-0.045, -0.158, -0.232), (0.215, 0.158, 0.180))
