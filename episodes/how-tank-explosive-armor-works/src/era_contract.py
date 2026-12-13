"""era_contract.py — Episode S2-24 `how-tank-explosive-armor-works` V2.2 Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-tank-explosive-armor-works"
AUDIO_VERSION = "v1_era_armor_30s"
FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_desert_ground": "aerial_rocks_04",
    "pbr_armor_steel": "Metal009",
    "pbr_era_paint": "green_metal_rust",
    "pbr_weathered_hull": "Metal049A",
    "pbr_cnc_steel": "Metal032",
    "pbr_concrete_range": "concrete_floor_worn_001",
    "pbr_copper_jet": "Metal047A",
}

# Canonical World Coordinates (Mode C Sunlit Arid Proving Ground; Ground Z=0, Camera on -Y looking +Y)
RANGE_GROUND_Z = 0.0
TANK_HULL_CENTER: tuple[float, float, float] = (0.380, 0.140, 1.350)
MAIN_HULL_FACE_X = 0.121  # Synced to x_local=+0.105m (clean standoff cavity at 60 deg slope)
MAIN_HULL_THICK_M = 0.120  # Thick RHA main tank armor plate underneath ERA
ERA_BRICK_CENTER: tuple[float, float, float] = (0.000, 0.000, 1.350)
ERA_DIMS_M: tuple[float, float, float] = (0.056, 0.130, 0.252)  # Thickness x Width x Length (Kontakt-5 scale)
ERA_SLOPE_DEG = 60.0  # 60° obliquity to horizontal incoming shaped-charge jet
ERA_FLYER_THICK_MM = 12.0  # Bold 12mm chamfered 3D hardened steel flyer plates
ERA_EXPLOSIVE_THICK_MM = 9.6  # High-contrast golden C-4/RDX explosive sheet sandwiched between steel plates
JET_AXIS_Z = 1.350
BEAT1_IMPACT_Z = 1.680  # Strikes sloped M1A2 turret cheek directly (+0.37m above driver periscope, +0.24m clear of barrel!)
RPG_YAW_DEG = 30.0      # Angled +30 deg into +X/+Y directly into sloped turret cheek normal (-0.30, -0.84, +0.45)
BEAT1_HIT_PT: tuple[float, float, float] = (0.3440, -0.0669, 1.6800)
RPG_DIR: tuple[float, float, float] = (0.8660254, 0.5000000, 0.0)
JET_START_X = -4.850  # 4.60m dynamic incoming RPG-7 streak across desert proving ground
JET_IMPACT_X = -0.024
JET_SPEED_MACH = 25.0  # >8,500 m/s solid hypervelocity copper shaped-charge spear
FLYER_VELOCITY_MS = 1000.0  # ~1 km/s violent outward & lateral flyer-plate acceleration across jet path
PROVE_BERM_Y = 16.0

# Beat 1A-1B Heroic Front-3/4 M1A2 Abrams Pose: angled glacis, 120mm gun & sloped turret cheek at BEAT1_HIT_PT
BEAT1_MBT_LOC: tuple[float, float, float] = (0.610, 1.170, 0.000)
BEAT1_MBT_ROT_Z_DEG = -58.0
BEAT1_MBT_SCALE = 0.88
RPG_START_X = -3.640
RPG_STRIKE_X = 0.335

BRAND_MARK = "ERA // GOYAL S MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (-0.0338, 0.000, 0.004)  # Flush flat stencil on bolt-free front armor panel

# 4 Cinematic Beats (60 fps, 1800 frames = 30.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_RPG_COPPER_SPEAR_HOOK": (1, 478),
    "B2_ERA_SANDWICH_CUTAWAY": (479, 900),
    "B3_ERA_BLAST_FLYER_CHOP": (901, 1524),
    "B4_INTACT_MAIN_HULL_PAYOFF": (1525, 1800),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_rpg_mach25_spear_macro", 1, 108),
    ("1b_copper_spear_approach", 109, 268),
    ("1c_ordinary_steel_penetration", 269, 478),
    ("2a_angled_era_bricks_bolted", 479, 688),
    ("2b_era_sandwich_cutaway_reveal", 689, 900),
    ("3a_spear_pierce_era_detonate", 901, 1078),
    ("3b_flyer_plates_launch_sideways", 1079, 1306),
    ("3c_moving_steel_chops_copper", 1307, 1524),
    ("4a_fragments_splatter_main_hull", 1525, 1680),
    ("4b_intact_desert_tank_payoff", 1681, 1800),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (268, 478, 688, 900, 1524)

# Frame-Accurate Event Dictionary (Locked +/- 0f to verified voice_manifest.json word boundaries — DO NOT CHANGE)
EV: dict[str, int] = {
    "rpg_incoming_whine": 20,       # "RPG" (f=20..54) -> incoming rocket warhead screams toward tank
    "rpg_nose_strike": 55,          # "hits" (f=55..68) -> PG-7V piezo nose fuse strikes sloped turret cheek
    "copper_spear_fire": 101,       # "fires" (f=101..124) -> solid-cutaway PG-7V collapses copper liner into Mach-25 spear
    "ordinary_armor_pierce": 326,   # "punches" (f=326..349) -> razor-thin jet melts through thick dark RHA steel
    "era_bricks_reveal": 513,       # "bolt" (f=513..528) -> dark NATO olive Kontakt-5/ERA bricks bolted to outer hull
    "cutaway_open": 691,            # "Each" (f=691..707) -> solid cutaway exposes steel-explosive-steel sandwich
    "sandwich_layers_pulse": 796,   # "between" (f=796..815) -> thin explosive sheet between two flat steel plates
    "outer_plate_pierce": 951,      # "pierces" (f=951..974) -> Mach-25 copper spear pierces outer steel plate
    "bgm_silence_start": 981,       # 16.350s exact start of 300ms (18f) 0.00000 digital BGM silence
    "bgm_resume": 999,              # 16.650s exact 300.0ms resume right on ERA counter-detonation
    "era_detonate": 999,            # "detonates" (f=999..1022) -> hidden explosive charge detonates outward
    "flyer_plates_launch": 1108,    # "hurls" (f=1108..1125) -> BOTH 3D angled steel plates accelerate sideways
    "copper_jet_chop": 1384,        # "chops" (f=1384..1404) -> moving steel continuously shears copper spear into slugs
    "cutaway_close": 1518,          # End of "pieces" (f=1516) -> seals main hull before Beat 4 exterior payoff
    "hull_fragment_splatter": 1586, # "splatter" (f=1586..1605) -> scattered droplets bounce off intact hull
    "intact_hull_reveal": 1689,     # "hull" (f=1689..1704) -> smoke clears revealing intact dark RHA & desert tank
}

# Exact Director-Approved Verbatim Script (89 words, 30.00 s, en-US-BrianNeural, uniform rate=+10%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_rpg_mach25", "start_s": 0.06, "max_end_s": 4.44, "rate": "+10%",
     "text": "An RPG hits a tank and fires a solid copper spear past Mach twenty-five."},
    {"id": "s2_ordinary_steel", "start_s": 4.46, "max_end_s": 7.96, "rate": "+10%",
     "text": "That razor-thin jet punches straight through ordinary steel tank armor."},
    {"id": "s3_bolted_bricks", "start_s": 7.98, "max_end_s": 11.48, "rate": "+10%",
     "text": "So tanks bolt angled explosive bricks right onto their outside hull."},
    {"id": "s4_sandwich_plates", "start_s": 11.50, "max_end_s": 14.96, "rate": "+10%",
     "text": "Each brick sandwiches thin explosive between two flat steel plates."},
    {"id": "s5_pierce_detonate", "start_s": 15.00, "max_end_s": 17.96, "rate": "+10%",
     "text": "When the copper spear pierces in, it detonates that hidden charge."},
    {"id": "s6_flyer_plates", "start_s": 17.98, "max_end_s": 21.76, "rate": "+10%",
     "text": "The blast hurls both angled plates sliding sideways across the jet's path."},
    {"id": "s7_chops_spear", "start_s": 21.78, "max_end_s": 25.40, "rate": "+10%",
     "text": "Moving steel continuously chops the copper spear into scattered pieces."},
    {"id": "s8_intact_hull", "start_s": 25.42, "max_end_s": 29.02, "rate": "+10%",
     "text": "Those broken fragments splatter harmlessly off the thick main hull underneath."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 10 QA Hero Frames covering all 4 beats (incl. sharp Beat 1A f=36/54 & Beat 1B cutaway PG-7V f=120) + 2 Subtitle QA Frames
QA_HERO_FRAMES: tuple[int, ...] = (36, 54, 120, 360, 560, 780, 1008, 1188, 1410, 1710)
QA_SUB_FRAMES: tuple[int, ...] = (560, 1188)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def rpg_nose_pos_at(f: float) -> tuple[float, float, float]:
    """Incoming RPG-7 nose 3D world position streaking directly INTO sloped M1A2 turret cheek (+0.37m above periscope)."""
    f_hit, f_slow = float(EV["rpg_nose_strike"]), 35.0
    if f <= f_slow:
        u = clamp((f - 1.0) / max(1.0, f_slow - 1.0), 0.0, 1.0)
        dist = lerp(4.60, 0.56, u ** 0.92)
    elif f <= f_hit:
        v = clamp((f - f_slow) / max(1.0, f_hit - f_slow), 0.0, 1.0)
        dist = lerp(0.56, 0.016, 1.0 - (1.0 - v) ** 1.25)
    else:
        # Piezo nose seated flush against sloped M1A2 turret cheek while firing Mach-25 hypersonic copper jet (f=55..268)
        dist = lerp(0.016, 0.008, smoothstep(f_hit, 118.0, f))
    hx, hy, hz = BEAT1_HIT_PT
    dx, dy, dz = RPG_DIR
    return (hx - dist * dx, hy - dist * dy, hz - dist * dz)


def rpg_nose_x_at(f: float) -> float:
    return rpg_nose_pos_at(f)[0]


def era_sandwich_and_flyer_state(f: float) -> dict[str, float]:
    """In-place ERA cutaway, bright detonation flash & monotonic 3D twin-flyer travel (ZERO overlap w/ adjacent bricks!)."""
    f_op, f_cl, f_det = float(EV["cutaway_open"]), float(EV["cutaway_close"]), float(EV["era_detonate"])
    cutaway = smoothstep(f_op, f_op + 24.0, f) * (1.0 - smoothstep(f_cl - 24.0, f_cl, f))
    if f < f_det:
        return {
            "cutaway": cutaway, "explosive_flash": 0.0,
            "outer_disp_m": 0.0, "outer_lat_m": 0.0,
            "inner_disp_m": 0.0, "inner_lat_m": 0.0,
            "u_fly": 0.0, "plate_normal_x": -0.866, "plate_normal_z": 0.500,
        }
    dt = (f - f_det) / float(FPS)
    flash = smoothstep(0.0, 0.022, dt) * math.exp(-dt * 3.8)
    u_raw = clamp((f - f_det) / max(1.0, 1524.0 - f_det), 0.0, 1.0)
    u_fly = 1.0 - (1.0 - u_raw) ** 2.15
    return {
        "cutaway": cutaway, "explosive_flash": clamp(flash, 0.0, 1.0),
        "outer_disp_m": 0.435 * u_fly,   # 43.5cm outward normal (-X_loc)
        "outer_lat_m": -0.105 * u_fly,   # -10.5cm along-plane -> 44.8cm total travel sweeping across Z=1.35!
        "inner_disp_m": 0.068 * u_fly,   # 6.8cm inward normal (+X_loc, slams cleanly against recessed RHA face)
        "inner_lat_m": -0.024 * u_fly,   # Strictly inside center brick cavity (ZERO overlap w/ adjacent intact bricks!)
        "u_fly": u_fly, "plate_normal_x": -0.866, "plate_normal_z": 0.500,
    }


def copper_spear_kinematics(f: float) -> dict[str, float]:
    """Mach-25 (8,500 m/s) molten copper spear trajectory across Beats 1B (turret cheek), 1C (RHA bore), and 3 (ERA)."""
    f_fir, f_prc = float(EV["copper_spear_fire"]), float(EV["outer_plate_pierce"])
    f_det, f_chp = float(EV["era_detonate"]), float(EV["copper_jet_chop"])
    if f <= 268.0:
        # Signed travel along RPG_DIR from BEAT1_HIT_PT: fires straight from seated PG-7V nose INTO sloped cheek!
        u = clamp((f - f_fir) / max(1.0, 268.0 - f_fir), 0.0, 1.0)
        tip_s = lerp(0.03, 0.36, u ** 0.65)
        jlen = lerp(0.24, 0.44, smoothstep(f_fir - 3.0, 155.0, f))
        return {"tip_x": tip_s, "jet_len": jlen, "intact": 1.0, "scatter": 0.0}
    if f <= 478.0:
        if f <= 316.0:
            tip_x = lerp(-0.24, 0.050, clamp((f - 269.0) / 47.0, 0.0, 1.0))
        elif f <= 326.0:
            tip_x = lerp(0.050, 0.125, (f - 316.0) / 10.0)
        elif f <= 360.0:
            tip_x = lerp(0.125, 0.295, (f - 326.0) / 34.0)
        else:
            tip_x = lerp(0.295, 0.440, clamp((f - 360.0) / 118.0, 0.0, 1.0))
        return {"tip_x": tip_x, "jet_len": 0.56, "intact": 1.0, "scatter": 0.0}
    if f < f_prc:
        u = clamp((f - 689.0) / max(1.0, f_prc - 689.0), 0.0, 1.0)
        return {"tip_x": lerp(-0.46, JET_IMPACT_X, u), "jet_len": 0.48, "intact": 1.0, "scatter": 0.0}
    if f <= f_det:
        u_in = clamp((f - f_prc) / max(1.0, f_det - f_prc), 0.0, 1.0)
        return {"tip_x": lerp(JET_IMPACT_X, -0.004, u_in), "jet_len": 0.50, "intact": 1.0, "scatter": 0.0}
    od = era_sandwich_and_flyer_state(f)["outer_disp_m"]
    outer_face_x = (-0.019 - od) / 0.8660254
    tip_x = outer_face_x + 0.014
    scatter = smoothstep(f_det + 14.0, f_chp + 40.0, f)
    return {"tip_x": tip_x, "jet_len": 0.52, "intact": 1.0 - 0.35 * scatter, "scatter": scatter}


def hull_payoff_state(f: float) -> dict[str, float]:
    """Beat 4 copper droplet splatter sparks & smoke dissipation revealing unbreached main tank hull."""
    f_spl, f_rev = float(EV["hull_fragment_splatter"]), float(EV["intact_hull_reveal"])
    if f < f_spl - 12.0:
        return {"splatter_sparks": 0.0, "smoke_clear": 0.0, "hull_intact_glow": 0.0}
    dt = max(0.0, (f - f_spl) / float(FPS))
    sparks = smoothstep(f_spl - 6.0, f_spl + 6.0, f) * math.exp(-dt * 1.45)
    smoke_clear = smoothstep(f_rev - 20.0, float(TOTAL_FRAMES) - 18.0, f)
    return {"splatter_sparks": clamp(sparks, 0.0, 1.0), "smoke_clear": smoke_clear, "hull_intact_glow": smoke_clear}


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — strictly -Y looking +Y (SSOT)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 1A-1B (1..268): Tight 65-82mm 3-Plane Macro (RPG streaking into sloped cheek -> piezo strike -> Mach-25 jet!)
    (1.0,    (-4.52, -5.85, 1.62), (-3.88, -2.50, 1.68), 65.0, 3.6, -1.0),
    (35.0,   (-1.02, -3.72, 1.64), (-0.16, -0.34, 1.68), 66.0, 3.6, -0.6),
    (54.0,   (-0.56, -3.12, 1.66), ( 0.14, -0.18, 1.68), 72.0, 3.6, -0.3),
    (108.0,  (-0.32, -2.64, 1.67), ( 0.18, -0.15, 1.68), 78.0, 3.8,  0.0),
    (188.0,  (-0.28, -2.58, 1.67), ( 0.20, -0.14, 1.68), 80.0, 3.8,  0.1),
    (268.0,  (-0.24, -2.52, 1.67), ( 0.22, -0.13, 1.68), 82.0, 3.8,  0.2),
    # Beat 1C (269..478): Thick dark charcoal-gunmetal 140mm RHA plate cutaway + glowing molten bore tunnel & exit slag
    (269.0,  (-0.62, -2.24, 1.46), ( 0.12, 0.00, 1.35), 45.0, 3.6,  0.0),
    (360.0,  (-0.52, -2.02, 1.44), ( 0.14, 0.00, 1.35), 48.0, 3.6, -0.3),
    (478.0,  (-0.42, -1.88, 1.42), ( 0.16, 0.00, 1.35), 50.0, 3.6,  0.2),
    # Beat 2A (479..688): Squarer front-3/4 CARC olive bolted ERA array (all 5 columns framed) + razor-sharp "ERA // GOYAL S MO" stencil!
    (479.0,  (-1.46, -1.68, 1.56), ( 0.03, 0.14, 1.34), 43.0, 4.0,  0.0),
    (560.0,  (-1.38, -1.56, 1.55), ( 0.02, 0.13, 1.34), 45.0, 4.0, -0.2),
    (688.0,  (-1.12, -1.58, 1.48), ( 0.01, 0.06, 1.34), 49.0, 4.0,  0.0),
    # Beat 2B (689..900): Crisp in-place CNC sandwich cutaway (Machined Steel - Glowing Amber Core - Steel)
    (689.0,  (-0.16, -1.64, 1.39), (-0.01, 0.00, 1.34), 60.0, 4.0,  0.3),
    (790.0,  (-0.14, -1.56, 1.38), (-0.01, 0.00, 1.34), 62.0, 4.0,  0.5),
    (900.0,  (-0.14, -1.60, 1.39), (-0.01, 0.00, 1.34), 60.0, 4.0,  0.0),
    # Beat 3 (901..1524): Pierce -> directional amber-gold blast -> volumetric dark smoke + sheared tumbling copper slugs!
    (901.0,  (-0.28, -2.06, 1.42), (-0.08, 0.02, 1.34), 50.0, 3.6, -0.3),
    (1008.0, (-0.54, -2.18, 1.45), (-0.10, 0.02, 1.34), 45.0, 3.8,  0.4),
    (1188.0, (-1.38, -2.22, 1.54), (-0.14, 0.03, 1.32), 40.0, 4.2, -0.3),
    (1380.0, (-1.46, -2.32, 1.54), (-0.14, 0.03, 1.32), 38.0, 4.2,  0.2),
    (1524.0, (-1.52, -2.40, 1.52), (-0.14, 0.03, 1.32), 37.0, 4.2,  0.0),
    # Beat 4 (1525..1800): Heroic front-3/4 sunlit reveal of scorched blown ERA cavity, welded A-frame RHA & CARC M1A2
    (1525.0, (-1.68, -2.48, 1.54), ( 0.10, 0.10, 1.30), 40.0, 3.8, -0.3),
    (1680.0, (-2.04, -2.84, 1.65), ( 0.15, 0.14, 1.32), 38.0, 3.8,  0.2),
    (1800.0, (-2.34, -3.18, 1.76), ( 0.18, 0.16, 1.34), 36.0, 3.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts at 268, 478, 688, 900, 1524)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 268.0:
        knots = tuple(k for k in _CAM_KNOTS if k[0] <= 268.0)
    elif f <= 478.0:
        knots = tuple(k for k in _CAM_KNOTS if 269.0 <= k[0] <= 478.0)
    elif f <= 688.0:
        knots = tuple(k for k in _CAM_KNOTS if 479.0 <= k[0] <= 688.0)
    elif f <= 900.0:
        knots = tuple(k for k in _CAM_KNOTS if 689.0 <= k[0] <= 900.0)
    elif f <= 1524.0:
        knots = tuple(k for k in _CAM_KNOTS if 901.0 <= k[0] <= 1524.0)
    else:
        knots = tuple(k for k in _CAM_KNOTS if k[0] >= 1525.0)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 1.8, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 55.0:
        nx, ny, nz = rpg_nose_pos_at(f)
        return ((nx - 0.34, ny - 0.20, nz - 0.18), (nx + 0.14, ny + 0.08, nz + 0.18))
    if f <= 268.0:
        hx, hy, hz = BEAT1_HIT_PT
        return ((hx - 0.36, hy - 0.22, hz - 0.12), (hx + 0.08, hy + 0.06, hz + 0.12))
    if f <= 478.0:
        return ((-0.16, -0.09, 1.18), (0.38, 0.09, 1.52))
    if f <= 688.0:
        return ((-0.20, -0.10, 1.16), (0.24, 0.14, 1.54))
    if f <= 900.0:
        return ((-0.12, -0.07, 1.21), (0.16, 0.07, 1.49))
    if f <= 1524.0:
        u = era_sandwich_and_flyer_state(f)["u_fly"]
        return ((-0.24 - 0.30 * u, -0.08, 1.18 - 0.16 * u), (0.14, 0.08, 1.52 + 0.10 * u))
    return ((-0.24, -0.34, 0.90), (0.46, 0.44, 1.74))
