"""crossbow_contract.py — Episode #20 `how-crossbow-launches-bolt` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-crossbow-launches-bolt"
AUDIO_VERSION = "v2_crossbow_apple_pierce_26s"
FPS = 60
TOTAL_FRAMES = 1560
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_pine_range": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_pine_ground": "brown_mud_leaves_01",
    "pbr_timber_bench": "stained_pine",
    "pbr_anodized_gunmetal": "Metal038",
    "pbr_brushed_aluminum": "Metal038",
    "pbr_carbon_limb": "Fabric004",
    "pbr_steel_latch": "Metal009",
    "pbr_dyneema_string": "Rope001",
    "pbr_target_straw": "ThatchedRoof001A",
}

# Canonical World Coordinates (Mode C Bright Sunlit Pine Range; Ground Z=0, Crossbow aiming +X)
GROUND_Z = 0.000
SHOOTER_POS: tuple[float, float, float] = (-0.445, 0.000, 0.000)
CROSSBOW_POS: tuple[float, float, float] = (0.000, 0.000, 1.380)
RAIL_Z, RISER_X, LIMB_ROOT_Y = 1.380, 0.440, 0.045
LIMB_CHORD_BRACE_M, LIMB_CHORD_DRAWN_M = 0.385, 0.370
LIMB_ANGLE_BRACE_DEG, LIMB_ANGLE_DRAWN_DEG = 20.0, 43.0
STRING_HALF_LEN_M, STRING_BRACE_X, STRING_LATCH_X = 0.4068, 0.3045, -0.0690
POWER_STROKE_M = STRING_BRACE_X - STRING_LATCH_X
DRAW_WEIGHT_LBS, STORED_ENERGY_J, SEAR_DROP_MS = 200.0, 174.0, 0.8
BOLT_SPEED_MPH, BOLT_LENGTH_M, BOLT_MASS_GRAINS = 305.0, 0.560, 400.0
LATCH_POS: tuple[float, float, float] = (STRING_LATCH_X, 0.000, RAIL_Z)
TRIGGER_POS: tuple[float, float, float] = (-0.128, 0.000, 1.308)
VOLUNTEER_POS: tuple[float, float, float] = (8.400, 0.000, 0.000)
VOLUNTEER_YAW_DEG, APPLE_CROWN_Z, APPLE_RADIUS_M = -64.0, 1.620, 0.056
TARGET_POS: tuple[float, float, float] = (8.400, 0.000, 1.675)  # Glossy red apple center on volunteer's head
TARGET_RADIUS_M = APPLE_RADIUS_M
BRAND_MARK = "GOYAL S MO X-BOW"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (0.108, -0.0315, 1.320)

# 4 Cinematic Beats (60 fps, 1560 frames = 26.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_LIMB_DRAW_ELASTIC_STORE": (1, 444),
    "B2_STEEL_LATCH_CALM_AIM": (445, 890),
    "B3_SEAR_DROP_LIMB_SNAP": (891, 1302),
    "B4_BOLT_AARPAAR_APPLE": (1303, 1560),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_string_draw_limb_bend", 1, 222),
    ("1b_elastic_energy_in_limbs", 223, 444),
    ("2a_cnc_steel_latch_lock", 445, 682),
    ("2b_calm_shooter_aim_hold", 683, 795),
    ("2c_volunteer_apple_tension", 796, 890),
    ("3a_trigger_squeeze_sear_drop", 891, 1090),
    ("3b_limbs_snap_bolt_rail_whip", 1091, 1302),
    ("4_bolt_aarpaar_apple_pierce", 1303, 1560),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (222, 444, 682, 795, 890, 1090, 1195, 1302)

# Frame-Accurate Event Dictionary (Locked +/- 1f to voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "draw_start": 6,               # "Pulling"
    "limb_bend_peak": 90,          # "bends" -> full flex through "tight"
    "elastic_glow_start": 225,     # "That pull"
    "elastic_glow_peak": 282,      # "elastic energy"
    "latch_cutaway_open": 446,     # "The taut string"
    "latch_clack_lock": 486,       # "locks" -> "steel latch"
    "latch_cutaway_close": 676,    # Seals 100% before Beat 2B exterior aim
    "calm_aim_settle": 730,        # "aims calmly"
    "volunteer_tension_cut": 796,  # Cut to nervous volunteer with red apple on head
    "breath_hold_start": 872,      # Tense breath hold right before trigger squeeze
    "trigger_cutaway_open": 891,   # Beat 3A CNC trigger-box macro opens
    "trigger_squeeze_start": 896,  # "Squeezing"
    "bgm_silence_start": 932,      # 15.533s exact start of 300.0ms true 0.00000 silence
    "bgm_resume": 950,             # 15.833s exact 300.0ms (18f) resume right on <1ms sear drop!
    "trigger_sear_drop": 950,      # "drops" -> steel catch clears in <1 ms
    "trigger_cutaway_close": 1084, # Seals 100% before Beat 3B exterior limb snap
    "limb_snap_start": 1134,       # "snap" -> bent fiberglass limbs whip straight
    "bolt_rail_launch": 1142,      # Bolt accelerates violently down the flight rail
    "bolt_muzzle_exit": 1229,      # "bolt" clears rail into 305 mph flight
    "bolt_doppler_pass": 1321,     # "rockets" high-speed Doppler flyby
    "target_bullseye_hit": 1412,   # Bolt tip pierces front skin of red apple ("slicing")
    "apple_aarpaar_peak": 1442,    # Bolt visibly piercing BOTH front & back (aar-paar!) of splitting apple
    "apple_exit_back": 1468,       # Bolt clears back of apple & streaks past into range backstop
    "volunteer_relief_gasp": 1485, # Volunteer opens wide shocked-relieved eyes & exhales
}

# Direct-Script Voiceover (en-US-BrianNeural, rate=+5%, final line matches aar-paar apple pierce!)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_limb_draw", "start_s": 0.08, "max_end_s": 3.60, "rate": "+5%",
     "text": "Pulling a crossbow string back bends two stiff fiberglass limbs tight."},
    {"id": "s2_elastic_limbs", "start_s": 3.74, "max_end_s": 7.28, "rate": "+5%",
     "text": "That pull packs huge elastic energy into the limbs, not the string."},
    {"id": "s3_steel_latch", "start_s": 7.42, "max_end_s": 11.22, "rate": "+5%",
     "text": "The taut string locks behind a steel latch, holding hundreds of pounds still."},
    {"id": "s4_calm_aim", "start_s": 11.42, "max_end_s": 14.62, "rate": "+5%",
     "text": "Now the shooter aims calmly without fighting that heavy draw weight."},
    {"id": "s5_trigger_drop", "start_s": 14.92, "max_end_s": 18.02, "rate": "+5%",
     "text": "Squeezing the trigger drops the steel catch in one millisecond."},
    {"id": "s6_limbs_snap", "start_s": 18.24, "max_end_s": 21.62, "rate": "+5%",
     "text": "The bent limbs snap straight, whipping a steel-tipped bolt down the rail."},
    {"id": "s7_300_mph", "start_s": 21.76, "max_end_s": 25.35, "rate": "+5%",
     "text": "It rockets past 300 miles per hour, slicing clean through the apple."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 8 QA Hero Frames covering bright opening, glowing mechanisms, tense volunteer+apple, aar-paar pierce & relief reaction!
QA_HERO_FRAMES: tuple[int, ...] = (96, 312, 510, 740, 845, 960, 1146, 1442, 1520)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def draw_progress(f: float) -> float:
    """Normalized limb flex / draw factor [0..1] (lock -> slow-mo nut release -> explosive Beat 3B whip snap)."""
    f_draw0, f_lock = float(EV["draw_start"]), float(EV["latch_clack_lock"])
    f_drop, f_snap = float(EV["trigger_sear_drop"]), float(EV["limb_snap_start"])
    f_brace = f_snap + 28.0
    if f <= f_draw0: return 0.0
    if f < f_lock:
        u = clamp((f - f_draw0) / max(1.0, f_lock - f_draw0), 0.0, 1.0)
        return clamp(0.86 * smoothstep(0.0, 0.72, u) + 0.14 * smoothstep(0.72, 1.0, u), 0.0, 1.0)
    if f < f_drop: return 1.0
    if f < f_snap:
        return lerp(1.0, 0.935, smoothstep(f_drop + 1.0, f_drop + 11.0, f))
    if f <= f_brace:
        u = clamp((f - f_snap) / max(1.0, f_brace - f_snap), 0.0, 1.0)
        return max(0.0, 0.935 * ((1.0 - u) ** 2.2))
    dt = (f - f_brace) / float(FPS)
    return max(0.0, 0.055 * math.exp(-dt * 8.5) * abs(math.sin(dt * 58.0)))


def limb_and_string_pose(f: float) -> dict[str, Any]:
    """Exact inextensible-string & cantilevered fiberglass limb tip pose at frame `f`."""
    d = draw_progress(f)
    ang = math.radians(lerp(LIMB_ANGLE_BRACE_DEG, LIMB_ANGLE_DRAWN_DEG, d))
    chord = lerp(LIMB_CHORD_BRACE_M, LIMB_CHORD_DRAWN_M, clamp(d, 0.0, 1.0))
    tip_x, tip_y = RISER_X - chord * math.sin(ang), LIMB_ROOT_Y + chord * math.cos(ang)
    dx_sq = max(0.0, STRING_HALF_LEN_M * STRING_HALF_LEN_M - tip_y * tip_y)
    str_x = tip_x - math.sqrt(dx_sq)
    return {
        "draw": d, "tip_left": (tip_x, +tip_y, RAIL_Z), "tip_right": (tip_x, -tip_y, RAIL_Z),
        "string_center": (str_x, 0.0, RAIL_Z), "limb_angle_deg": math.degrees(ang),
        "draw_lbs": max(0.0, d) * DRAW_WEIGHT_LBS,
    }


def limb_elastic_glow(f: float) -> float:
    """Diegetic internal limb flexural-strain glow [0..1]: blazing amber-gold in Beat 1B & Beat 3B snap."""
    f0, f_snap = float(EV["elastic_glow_start"]), float(EV["limb_snap_start"])
    if f < f0: return 0.0
    if f < 445.0:
        base = smoothstep(f0, float(EV["elastic_glow_peak"]), f)
        return clamp(base * (0.90 + 0.10 * math.sin((f - f0) * 0.24)), 0.0, 1.0)
    if f < 490.0: return lerp(0.92, 0.0, smoothstep(445.0, 490.0, f))
    if f < 1090.0: return 0.0
    if f <= f_snap + 14.0: return lerp(0.35, 1.0, smoothstep(1091.0, f_snap + 8.0, f))
    return max(0.0, 1.0 - smoothstep(f_snap + 14.0, f_snap + 54.0, f))


def string_tension_glow(f: float) -> float:
    """Diegetic hot cyan-gold taut bowstring tension highlight [0..1] across Beat 1B, 2A, 3A & 3B launch."""
    if 223.0 <= f <= 676.0:
        return smoothstep(223.0, 265.0, f) * (1.0 - smoothstep(650.0, 676.0, f))
    if 891.0 <= f <= 1180.0:
        return smoothstep(891.0, 912.0, f) * (1.0 - smoothstep(1152.0, 1180.0, f))
    return 0.0


def trigger_box_cutaway(f: float) -> float:
    """Solid CNC trigger housing cutaway [0..1]: opens Beat 2A & Beat 3A, seals 100% before exterior snap."""
    if float(EV["latch_cutaway_open"]) <= f <= float(EV["latch_cutaway_close"]):
        a = smoothstep(float(EV["latch_cutaway_open"]), float(EV["latch_cutaway_open"]) + 24.0, f)
        b = 1.0 - smoothstep(float(EV["latch_cutaway_close"]) - 24.0, float(EV["latch_cutaway_close"]), f)
        return a * b
    if float(EV["trigger_cutaway_open"]) <= f <= float(EV["trigger_cutaway_close"]):
        a = smoothstep(float(EV["trigger_cutaway_open"]), float(EV["trigger_cutaway_open"]) + 16.0, f)
        b = 1.0 - smoothstep(float(EV["trigger_cutaway_close"]) - 20.0, float(EV["trigger_cutaway_close"]), f)
        return a * b
    return 0.0


def trigger_and_latch_state(f: float) -> dict[str, float]:
    """Hardened 4140 steel rolling-nut rotation (0->+42 deg), sear pawl drop [0..1], and trigger pull [0..1]."""
    f_lock, f_sq, f_drop = float(EV["latch_clack_lock"]), float(EV["trigger_squeeze_start"]), float(EV["trigger_sear_drop"])
    locked = smoothstep(f_lock - 10.0, f_lock, f)
    pull = smoothstep(f_sq, f_drop, f) if f >= f_sq else 0.0
    sear_drop = smoothstep(f_drop, f_drop + 4.0, f) if f >= f_drop else 0.0
    return {"locked": locked * (1.0 - sear_drop), "trigger_pull": pull, "sear_drop": sear_drop, "latch_deg": lerp(0.0, 42.0, sear_drop)}


def bolt_pose_at(f: float) -> dict[str, Any]:
    """Deterministic carbon bolt trajectory: rail launch -> flight -> slow-mo AAR-PAAR apple pierce -> clean exit!"""
    f_snap = float(EV["limb_snap_start"])
    f_brace = f_snap + 28.0
    f_exit = float(EV["bolt_muzzle_exit"])
    f_hit = float(EV["target_bullseye_hit"])
    f_back = float(EV["apple_exit_back"])
    nock_entry = TARGET_POS[0] - APPLE_RADIUS_M - BOLT_LENGTH_M  # tip touches front apple skin at f_hit
    nock_exit_back = TARGET_POS[0] + 0.020                       # nock exits rear of apple at f_back (tip=+0.58m past!)
    if f <= f_brace:
        nock_x = limb_and_string_pose(f)["string_center"][0] + 0.0040
        z = RAIL_Z
        u = clamp((f - f_snap) / max(1.0, f_brace - f_snap), 0.0, 1.0) if f > f_snap else 0.0
        vel_mph, embedded = BOLT_SPEED_MPH * (u ** 0.65), 0.0
    elif f <= f_exit:
        u = clamp((f - f_brace) / max(1.0, f_exit - f_brace), 0.0, 1.0)
        nock_x, z, vel_mph, embedded = lerp(STRING_BRACE_X + 0.0040, 0.560, u), RAIL_Z, BOLT_SPEED_MPH, 0.0
    elif f < f_hit:
        u = clamp((f - f_exit) / max(1.0, f_hit - f_exit), 0.0, 1.0)
        nock_x = lerp(0.560, nock_entry, u)
        z = lerp(RAIL_Z, TARGET_POS[2], u)
        vel_mph, embedded = BOLT_SPEED_MPH * lerp(1.0, 0.96, u), 0.0
    elif f <= f_back:
        # Dramatic slow-motion AAR-PAAR pierce straight through apple center (f=1442 -> nock=-27.5cm front, tip=+28.5cm back!)
        u_p = clamp((f - f_hit) / max(1.0, f_back - f_hit), 0.0, 1.0)
        nock_x = lerp(nock_entry, nock_exit_back, u_p)
        z = TARGET_POS[2]
        vel_mph, embedded = BOLT_SPEED_MPH * 0.92, 0.5
    else:
        # Bolt flies cleanly past the volunteer's head into distant straw backstop (100% aar-paar clear!)
        u_out = clamp((f - f_back) / max(1.0, float(TOTAL_FRAMES) - f_back), 0.0, 1.0)
        nock_x = lerp(nock_exit_back, 10.10, u_out ** 0.72)
        z = TARGET_POS[2] - 0.04 * u_out
        vel_mph, embedded = BOLT_SPEED_MPH * 0.88, 1.0
    return {
        "nock": (nock_x, 0.0, z), "tip": (nock_x + BOLT_LENGTH_M, 0.0, z),
        "center": (nock_x + 0.5 * BOLT_LENGTH_M, 0.0, z), "vel_mph": vel_mph, "embedded": embedded,
    }


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — strictly -Y looking +Y
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Shot 1A (1..222, f=96): Heroic eye-level front-3/4 marksman medium shot drawing crossbow & GOYAL S MO X-BOW!
    (1.0,    ( 1.38, -1.52, 1.45), ( 0.02, 0.00, 1.45), 35.0, 2.8, -0.3),
    (96.0,   ( 1.34, -1.48, 1.45), ( 0.03, 0.00, 1.45), 36.0, 2.8, -0.1),
    (222.0,  ( 1.30, -1.44, 1.45), ( 0.04, 0.00, 1.45), 37.0, 2.8,  0.0),
    # Shot 1B (223..444, f=312): High front-right 3/4 view aimed strictly +X onto glowing limbs & taut string (ZERO shooter slice!)
    (223.0,  ( 0.24, -1.16, 2.02), ( 0.44, -0.01, 1.38), 34.0, 3.8,  0.2),
    (312.0,  ( 0.26, -1.12, 1.98), ( 0.44, -0.01, 1.38), 35.5, 3.8,  0.1),
    (444.0,  ( 0.28, -1.08, 1.94), ( 0.44, -0.01, 1.38), 36.5, 3.8,  0.0),
    # Shot 2A (445..682, f=510): Tight CNC trigger-box cutaway — glowing steel latch holding taut string
    (445.0,  (-0.068, -0.60, 1.392), (-0.072, 0.00, 1.330), 56.0, 4.8,  0.2),
    (530.0,  (-0.068, -0.58, 1.392), (-0.072, 0.00, 1.330), 57.0, 4.8,  0.0),
    (682.0,  (-0.068, -0.62, 1.394), (-0.072, 0.00, 1.332), 55.0, 5.0, -0.2),
    # Shot 2B (683..795, f=740): Clean cinematic OTS past collared field-jacket shoulder down scope & rail
    (683.0,  (-1.74, -1.12, 1.56), ( 0.12, 0.00, 1.40), 50.0, 3.4,  0.2),
    (740.0,  (-1.68, -1.06, 1.55), ( 0.14, 0.00, 1.40), 51.5, 3.4,  0.0),
    (795.0,  (-1.62, -1.02, 1.54), ( 0.16, 0.00, 1.40), 52.5, 3.4, -0.1),
    # Shot 2C (796..890, f=845): True-1.63m girl volunteer full waist-up portrait + life-size red apple in sunlit clearing!
    (796.0,  ( 7.08, -2.22, 1.38), ( 8.40, 0.00, 1.32), 45.0, 3.4,  0.1),
    (845.0,  ( 7.12, -2.16, 1.38), ( 8.40, 0.00, 1.32), 46.0, 3.4,  0.0),
    (890.0,  ( 7.16, -2.10, 1.38), ( 8.40, 0.00, 1.33), 47.0, 3.4, -0.1),
    # Shot 3A (891..1090, f=960): Gloved trigger squeeze -> glowing sear drops + sparks
    (891.0,  (-0.074, -0.61, 1.394), (-0.080, 0.00, 1.326), 55.5, 4.8, -0.2),
    (960.0,  (-0.074, -0.60, 1.394), (-0.080, 0.00, 1.326), 56.5, 4.8,  0.0),
    (1090.0, (-0.074, -0.63, 1.396), (-0.080, 0.00, 1.328), 54.5, 5.0,  0.2),
    # Shot 3B-Launch (1091..1195, f=1146): Explosive limb snap aimed strictly +X onto limbs & bolt (ZERO shooter slice!)
    (1091.0, ( 0.24, -1.16, 2.00), ( 0.46, -0.01, 1.38), 33.5, 3.8, -0.8),
    (1146.0, ( 0.26, -1.12, 1.96), ( 0.46, -0.01, 1.38), 35.0, 3.8, -0.6),
    (1195.0, ( 0.28, -1.08, 1.92), ( 0.47, -0.01, 1.38), 36.0, 3.8, -0.4),
    # Shot 3B-Chase (1196..1302): Dynamic chase cam overridden below
    (1196.0, (-0.15, -0.50, 1.37), ( 1.10, -0.03, 1.37), 31.0, 3.2,  0.0),
    (1302.0, ( 2.65, -0.46, 1.46), ( 3.90, -0.02, 1.46), 32.0, 3.2,  0.0),
    # Shot 4 (1303..1560, f=1442 & f=1520): True-1.63m girl full waist-up hero AAR-PAAR apple pierce & relieved reaction!
    (1303.0, ( 7.04, -2.28, 1.39), ( 8.40, 0.00, 1.33), 44.0, 3.6,  0.2),
    (1442.0, ( 7.08, -2.22, 1.39), ( 8.40, 0.00, 1.33), 45.0, 3.6,  0.0),
    (1520.0, ( 7.14, -2.14, 1.38), ( 8.40, 0.00, 1.32), 46.0, 3.4,  0.0),
    (1560.0, ( 7.18, -2.10, 1.38), ( 8.40, 0.00, 1.32), 46.5, 3.4,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting HARD_CUT_PRE_FRAMES)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    cuts = (0.0, 222.0, 444.0, 682.0, 795.0, 890.0, 1090.0, 1195.0, 1302.0, float(TOTAL_FRAMES))
    lo, hi = 0.0, float(TOTAL_FRAMES)
    for a, b in zip(cuts, cuts[1:]):
        if a < f <= b or (a == 0.0 and f <= b):
            lo, hi = a, b
            break
    knots = tuple(k for k in _CAM_KNOTS if lo < k[0] <= hi or (lo == 0.0 and k[0] <= hi))
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    if 1196.0 <= f <= 1302.0:
        bp = bolt_pose_at(f)
        cx, cz = float(bp["center"][0]), float(bp["center"][2])
        u_c = smoothstep(1196.0, 1302.0, f)
        loc = (cx - lerp(1.38, 1.32, u_c), lerp(-0.52, -0.48, u_c), cz - 0.006)
        tgt = (cx + 0.34, -0.04, cz - 0.008)
        lens, fstop, roll = lerp(30.5, 32.0, u_c), 3.2, 0.0
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per subshot for 8-corner 9:16 framing QA."""
    if f <= 222.0: return ((-0.34, -0.22, 1.22), (0.38, 0.22, 1.66))
    if f <= 444.0: return ((0.22, -0.26, 1.32), (0.58, 0.26, 1.44))
    if f <= 682.0: return ((-0.15, -0.04, 1.26), (0.00, 0.04, 1.40))
    if f <= 795.0: return ((-0.18, -0.12, 1.30), (0.48, 0.12, 1.48))
    if f <= 890.0: return ((8.18, -0.18, 0.98), (8.62, 0.18, 1.74))
    if f <= 1090.0: return ((-0.16, -0.04, 1.25), (-0.01, 0.04, 1.40))
    if f <= 1195.0: return ((0.24, -0.26, 1.31), (0.64, 0.26, 1.43))
    if f <= 1302.0:
        bp = bolt_pose_at(f)
        cx, cz = float(bp["center"][0]), float(bp["center"][2])
        return ((cx - 0.24, -0.02, cz - 0.04), (cx + 0.24, 0.02, cz + 0.04))
    return ((8.14, -0.18, 0.98), (8.66, 0.18, 1.76))
