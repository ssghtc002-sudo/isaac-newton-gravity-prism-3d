"""mudplug_contract.py — Episode S2-30 `what-happens-plug-gun-barrel-mud` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "what-happens-plug-gun-barrel-mud"
AUDIO_VERSION = "v1_mudplug_26p50s"
FPS = 60
TOTAL_FRAMES = 1590
DURATION_S = TOTAL_FRAMES / FPS  # 26.50 s exact (636 exact frames @ 24fps)
RES_X, RES_Y = 1080, 1920

# Smooth Verified 2K PBR & 4K HDRI Asset IDs (synced with assets/ASSET_MANIFEST.json)
ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_gun_steel": "Metal009",
    "pbr_brushed_metal": "Metal038",
    "pbr_cnc_cutaway": "Metal049A",
    "pbr_vise_olive": "PaintedMetal006",
    "pbr_copper_jacket": "Metal047A",
    "pbr_wet_mud": "brown_mud_leaves_01",
    "pbr_mud_plug": "brown_mud_02",
    "pbr_wood_bench": "wood_plank_wall",
    "pbr_concrete_pad": "concrete_floor_02",
    "pbr_proving_ground": "aerial_rocks_04",
    "pbr_sandbag": "hessian_230",
    "pbr_shirt_cloth": "rough_linen",
    "pbr_pants_denim": "denim_fabric_06",
    "pbr_boots_leather": "Leather034D",
    "pbr_lanyard_rope": "Rope001",
    "pbr_stock_plastic": "Plastic012A",
}

# Canonical World Coordinates (Mode C Sunlit Muddy Tactical Proving Range; Rifle along +X; Camera -Y looking +Y)
GROUND_Z = 0.000
BENCH_TOP_Z = 0.880
VISE_POS: tuple[float, float, float] = (-0.080, 0.000, 0.960)
BORE_Y = 0.000
BORE_Z = 1.060
BORE_R = 0.00395             # 7.90 mm (.308 Win groove diameter)
RECEIVER_X: tuple[float, float] = (-0.360, -0.140)
CHAMBER_X: tuple[float, float] = (-0.140, -0.068)
BARREL_X: tuple[float, float] = (-0.068, 0.420)
MUZZLE_X = 0.420
BARREL_BREECH_OD = 0.0300    # Thick reinforced chamber/breech OD (30.0 mm)
BARREL_MUZZLE_OD = 0.0206    # Heavy tactical tapered muzzle OD (20.6 mm -> 6.1 mm steel wall)
MUD_PLUG_X: tuple[float, float] = (0.3946, 0.4200)  # Exact 25.4 mm (1.00 inch) dense wet clay plug
MUD_TROUGH_POS: tuple[float, float, float] = (0.425, 0.000, 0.895)
TRIGGER_POS: tuple[float, float, float] = (-0.342, 0.000, 1.022)
PEEL_ZONE_X: tuple[float, float] = (0.280, 0.420)
PEEL_STRIPS = 4              # 4 asymmetric thick banana-peel steel strips curling outward
SHIELD_X = -1.650            # Polycarbonate ballistic safety glass shield
OPERATOR_POS: tuple[float, float, float] = (-2.300, 0.220, 0.000)  # Remote-lanyard operator well clear behind shield

# Verified Ballistic Physics (.308 Win / 7.62x51mm Obstructed Muzzle Yield)
CHAMBER_PRESSURE_PSI = 60000.0   # Peak burning-powder chamber pressure (~60,000 PSI)
TRAILING_GAS_PSI = 10500.0       # Trailing hot propellant gas pressure behind bullet
SPIKE_PRESSURE_PSI = 95000.0     # Reflected shockwave + trailing gas head-on collision spike
MUZZLE_YIELD_PSI = 75000.0       # Thinner muzzle steel hoop-stress yield limit
BULLET_SPEED_MPS = 840.0         # Supersonic rifle bullet (~2,750 ft/s)
MUD_PLUG_INCHES = 1.00           # Exact one-inch dense wet range mud plug

# Official Channel Branding (100% physical in-world laser engraving; Emission=0.0, ZERO 2D overlay)
BRAND_MARK = "GOYAL  S  MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (-0.238, -0.0245, 1.046)

# 4 Cinematic Beats (60 fps, 1590 frames = 26.50 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_MUD_PLUG_HOOK": (1, 222),
    "B2_CHAMBER_BLAST_AIR_CRUSH": (223, 680),
    "B3_SHOCKWAVE_BANANA_PEEL": (681, 1326),
    "B4_STARTLED_SHOOTER_PAYOFF": (1327, 1590),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_muzzle_mud_dip_macro", 1, 109),
    ("1b_plugged_crown_vise_lock", 110, 222),
    ("2a_60k_psi_chamber_blast", 223, 470),
    ("2b_bullet_crushes_trapped_air", 471, 680),
    ("3a_mud_impact_reflected_wave", 681, 900),
    ("3b_headon_gas_shock_collision", 901, 1089),
    ("3c_steel_banana_peel_rupture", 1090, 1326),
    ("4a_shredded_smoking_barrel", 1327, 1433),
    ("4b_startled_shooter_payoff", 1434, 1590),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (222, 680, 1089, 1326, 1433)

# Frame-Accurate Event Dictionary (Locked +/-0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "mud_dip_squelch": 4,          # "When" (f=4..17) -> muzzle dips into thick wet brown range mud
    "mud_plug_pack": 55,           # "mud" (f=55..67, "plugs" f=68..84) -> 1-inch dense clay plug packs crown
    "vise_lanyard_click": 132,     # "firing" (f=132..153) -> vise locks level & remote lanyard pulls taut
    "cutaway_open": 223,           # "Burning" (f=223..242) -> CNC lengthwise steel barrel cutaway opens cleanly
    "trigger_pull_fire": 243,      # "powder" (f=243..264) -> remote trigger sear click & firing pin strike
    "powder_blast_60k": 265,       # "blasts" (f=265..287) -> 60,000 PSI amber blast launches copper bullet
    "air_crush_squeeze": 547,      # "crushes" (f=547..570) -> bullet crushes trapped air into dense mud plug
    "mud_plug_impact": 695,        # "impact" (f=695..720) -> bullet + compressed air slam into wet mud plug
    "shockwave_rebound": 761,      # "shockwave" (f=761..793) -> glowing reflected pressure wave rebounds back
    "headon_gas_collision": 911,   # "slams" (f=911..930) -> reflected wave slams head-on into roaring gas
    "steel_bulge_groan": 1115,     # "spikes" (f=1115..1136) -> pressure exceeds thin muzzle yield, steel bulges
    "bgm_silence_start": 1204,     # 20.067s exact start of 300ms (18f) 0.00000 digital silence on "limit"
    "bgm_resume": 1222,            # 20.367s exact 300.0ms resume right on "peeling" & banana-peel rupture!
    "banana_peel_rupture": 1222,   # "peeling" (f=1222..1241) -> 4 curled steel strips peel open spraying mud
    "cutaway_close": 1324,         # Post-"banana" (f=1314) -> CNC cutaway seals cleanly before Beat 4 payoff
    "shredded_smoke_reveal": 1376, # "shredded" (f=1376..1396) -> wide reveal of smoking banana-peeled rifle
    "shooter_jump_startle": 1467,  # "startled" (f=1467..1489) -> remote operator jumps backward behind shield
}

# Exact Director-Approved Verbatim Spoken Script (83 words, en-US-BrianNeural, uniform rate=+8%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_mud_plug_hook", "start_s": 0.06, "max_end_s": 3.64, "rate": "+8%",
     "text": "When one inch of wet mud plugs a rifle barrel, firing turns catastrophic."},
    {"id": "s2_60k_psi_blast", "start_s": 3.70, "max_end_s": 7.78, "rate": "+8%",
     "text": "Burning powder blasts the bullet forward with sixty thousand PSI behind it."},
    {"id": "s3_trapped_air_mud", "start_s": 7.84, "max_end_s": 11.26, "rate": "+8%",
     "text": "Ahead, the speeding bullet crushes trapped air into that dense mud plug."},
    {"id": "s4_reflected_shockwave", "start_s": 11.34, "max_end_s": 14.92, "rate": "+8%",
     "text": "On impact, a reflected shockwave bounces straight back down the bore."},
    {"id": "s5_headon_gas_slam", "start_s": 15.00, "max_end_s": 18.06, "rate": "+8%",
     "text": "It slams head-on into roaring powder gas rushing right behind."},
    {"id": "s6_banana_peel_steel", "start_s": 18.16, "max_end_s": 21.98, "rate": "+8%",
     "text": "Pressure spikes past the thin muzzle's limit, peeling steel open like a banana."},
    {"id": "s7_startled_shooter", "start_s": 22.10, "max_end_s": 25.28, "rate": "+8%",
     "text": "All that's left is a shredded rifle, and one very startled shooter."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 9 QA Hero Frames covering all 4 beats & every subshot (1A, 1B, 2A, 2B, 3A, 3B, 3C, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (54, 166, 330, 565, 775, 960, 1258, 1385, 1500)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cutaway_state(f: float) -> float:
    """Smooth CNC lengthwise barrel cutaway [0..1]; 100% sealed BEFORE Beat 3C rupture (f>=1090) & Beat 4."""
    f_op, f_cl = float(EV["cutaway_open"]), 1090.0
    return smoothstep(f_op, f_op + 24.0, f) * (1.0 - smoothstep(f_cl - 12.0, f_cl, f))


def muzzle_dip_pitch_deg(f: float) -> float:
    """Beat 1A rifle dip angle into wet mud trough (-18.0 deg) returning smoothly to level (0 deg) in vise."""
    dip_in = smoothstep(4.0, 38.0, f)
    lift_out = smoothstep(68.0, 132.0, f)
    return -18.0 * dip_in * (1.0 - lift_out)


def ballistic_state(f: float) -> dict[str, float]:
    """Deterministic bullet travel, compressed air cushion, reflected shockwave, and banana-peel rupture."""
    f_fire = float(EV["powder_blast_60k"])
    f_imp = float(EV["mud_plug_impact"])
    f_reb = float(EV["shockwave_rebound"])
    f_col = float(EV["headon_gas_collision"])
    f_blg = float(EV["steel_bulge_groan"])
    f_pel = float(EV["banana_peel_rupture"])

    bullet_u = smoothstep(f_fire, f_imp, f)
    bullet_x = lerp(-0.088, MUD_PLUG_X[0] - 0.015, bullet_u)
    air_compress = smoothstep(float(EV["air_crush_squeeze"]) - 42.0, f_imp, f)
    gas_front_x = lerp(-0.115, MUD_PLUG_X[0] - 0.030, smoothstep(f_fire, f_imp, f))
    shock_back_x = lerp(MUD_PLUG_X[0] - 0.035, 0.312, smoothstep(f_reb - 14.0, f_col, f)) if f >= f_reb - 14.0 else MUD_PLUG_X[0] - 0.035
    collision_glow = smoothstep(f_col - 6.0, f_col + 16.0, f) * (1.0 - smoothstep(f_pel + 48.0, f_pel + 100.0, f))
    # Unmistakable radial hoop-stress bulge begins on head-on collision (0.45 @ f=960) and swells to 1.0 by rupture
    bulge = 0.45 * smoothstep(f_col - 10.0, 960.0, f) + 0.55 * smoothstep(f_blg - 35.0, f_pel, f)
    peel = smoothstep(f_pel, f_pel + 68.0, f)
    peel_curl_deg = 128.0 * peel
    mud_eject = smoothstep(f_pel, f_pel + 54.0, f)
    shooter_jump = math.sin(math.pi * clamp((f - float(EV["shooter_jump_startle"])) / 38.0, 0.0, 1.0))
    return {
        "bullet_x": bullet_x,
        "air_compress": air_compress,
        "gas_front_x": gas_front_x,
        "shock_back_x": shock_back_x,
        "collision_glow": collision_glow,
        "muzzle_bulge": bulge,
        "peel_progress": peel,
        "peel_curl_deg": peel_curl_deg,
        "mud_eject": mud_eject,
        "shooter_jump": max(0.0, shooter_jump),
    }


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — strictly -Y looking +Y
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 1 (1..222): Macro Mute Test — muzzle dips into wet mud -> lifts with 1-in plug -> vise & "TEST-30 // GOYAL S MO"
    (1.0,    ( 0.56, -0.58, 0.99), ( 0.42, 0.0, 0.96), 95.0, 1.8, -0.6),
    (109.0,  ( 0.46, -0.46, 1.07), ( 0.40, 0.0, 1.06), 92.0, 2.0,  0.0),
    (222.0,  ( 0.04, -1.08, 1.08), ( 0.04, 0.0, 1.05), 58.0, 2.2,  0.4),
    # Beat 2 (223..680): CNC lengthwise barrel cutaway — 60,000 PSI chamber blast -> bullet crushes trapped air into mud
    (223.0,  (-0.12, -0.52, 1.07), (-0.10, 0.0, 1.06), 75.0, 2.0,  0.0),
    (470.0,  ( 0.14, -0.50, 1.07), ( 0.16, 0.0, 1.06), 78.0, 2.0, -0.3),
    (680.0,  ( 0.34, -0.42, 1.07), ( 0.36, 0.0, 1.06), 88.0, 1.8,  0.2),
    # Beat 3A+3B (681..1089): Impact -> reflected glowing shockwave bounces back -> head-on collision with roaring gas
    (681.0,  ( 0.38, -0.40, 1.07), ( 0.37, 0.0, 1.06), 90.0, 1.8, -0.4),
    (900.0,  ( 0.30, -0.46, 1.07), ( 0.30, 0.0, 1.06), 82.0, 2.0,  0.3),
    (1089.0, ( 0.34, -0.52, 1.07), ( 0.33, 0.0, 1.06), 76.0, 2.0,  0.0),
    # Beat 3C (1090..1326): Super slow-mo steel bulge & 4-strip banana-peel muzzle rupture spraying mud & sparks!
    (1090.0, ( 0.44, -0.58, 1.09), ( 0.34, 0.0, 1.06), 70.0, 2.0, -0.8),
    (1222.0, ( 0.50, -0.66, 1.11), ( 0.34, 0.0, 1.06), 64.0, 2.2,  0.5),
    (1326.0, ( 0.46, -0.74, 1.12), ( 0.30, 0.0, 1.06), 60.0, 2.4,  0.0),
    # Beat 4A (1327..1433): Centered shredded smoking banana-barrel hero reveal
    (1327.0, ( 0.30, -0.98, 1.11), ( 0.33, 0.0, 1.05), 48.0, 3.2,  0.0),
    (1433.0, ( 0.32, -0.92, 1.11), ( 0.33, 0.0, 1.05), 50.0, 3.2,  0.0),
    # Beat 4B (1434..1590): Cinematic 3/4 knee-up PPE operator behind polycarbonate shield + outer brass pulley
    (1434.0, (-2.02, -2.54, 1.39), (-2.08, 0.16, 1.29), 44.5, 2.8, -0.15),
    (1590.0, (-2.06, -2.60, 1.40), (-2.10, 0.16, 1.30), 44.0, 2.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    ranges = ((1.0, 222.0), (223.0, 680.0), (681.0, 1089.0), (1090.0, 1326.0), (1327.0, 1433.0), (1434.0, float(TOTAL_FRAMES)))
    lo, hi = next((r for r in ranges if r[0] <= f <= r[1]), ranges[-1])
    knots = tuple(k for k in _CAM_KNOTS if lo <= k[0] <= hi)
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
    if f <= 109.0:
        return ((0.30, -0.08, 0.88), (0.50, 0.08, 1.12))
    if f <= 222.0:
        return ((-0.38, -0.06, 0.96), (0.44, 0.06, 1.14))
    if f <= 680.0:
        return ((-0.16, -0.05, 1.00), (0.43, 0.05, 1.12))
    if f <= 1326.0:
        return ((0.20, -0.09, 0.96), (0.46, 0.09, 1.16))
    return ((-2.35, -0.35, 0.85), (0.45, 0.45, 1.78))
