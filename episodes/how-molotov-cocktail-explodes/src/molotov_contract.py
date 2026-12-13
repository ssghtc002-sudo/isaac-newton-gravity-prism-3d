"""molotov_contract.py — Episode #21 `how-molotov-cocktail-explodes` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-molotov-cocktail-explodes"
AUDIO_VERSION = "v1_molotov_26s"
FPS = 60
TOTAL_FRAMES = 1560
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_dusk": "qwantani_dusk_2_puresky",
    "hdri_fallback": "kloppenheim_02_puresky",
    "pbr_concrete_wall": "cracked_concrete_wall",
    "pbr_concrete_pilaster": "concrete_wall_006",
    "pbr_range_pad": "concrete_floor_worn_001",
    "pbr_asphalt": "asphalt_02",
    "pbr_launcher_steel": "Metal049A",
    "pbr_launcher_machined": "Metal038",
    "pbr_wick_cloth": "rough_linen",
    "pbr_sandbag": "rough_linen",
}

# Canonical World Coordinates (Mode D Twilight Concrete Proving Yard; Slab Z=0, Launcher @ X=0 facing +X)
SLAB_GROUND_Z = 0.0
LAUNCHER_POS: tuple[float, float, float] = (0.0, 0.0, 1.32)
BOTTLE_HOLD_POS: tuple[float, float, float] = (0.0, 0.0, 1.32)
BOTTLE_H_M = 0.298              # Standard 750 mL Bordeaux emerald-green glass bottle height
BOTTLE_R_M = 0.0373             # 74.6 mm outer body diameter (`molotov_bottle.glb`)
BOTTLE_NECK_R_M = 0.0135        # 27 mm outer neck diameter (tightly plugged by cloth wick)
BOTTLE_WALL_M = 0.0038          # 3.8 mm solid CNC cutaway glass wall thickness
FUEL_LEVEL_Z_LOCAL = 0.185      # Liquid gasoline/gel fill height inside bottle (65% full)
WICK_TOP_Z_LOCAL = 0.410        # Soaked cotton wick extending cleanly above 0.298m neck rim

# Verified Combustion Science Constants (100% educational third-person physics; zero DIY instructions)
GASOLINE_FLASH_POINT_C = -43.0  # Liquid gasoline itself cannot burn; only vapor in air ignites
VAPOR_LEL_PCT = 1.4             # Lower Explosive Limit (1.4% vapor-to-air concentration)
VAPOR_UEL_PCT = 7.6             # Upper Explosive Limit (7.6% — rich headspace crowds out oxygen)
IMPACT_SPEED_MPS = 14.5         # Proving-yard robotic arm toss velocity (~32 mph)

# Reinforced Concrete Test Wall (downrange along +X; camera strictly on -Y looking +Y)
WALL_X = 6.20
WALL_THICKNESS_M = 0.45
WALL_WIDTH_M = 7.60
WALL_HEIGHT_M = 4.20
WALL_IMPACT_POS: tuple[float, float, float] = (WALL_X - 0.045, 0.0, 1.48)

BRAND_MARK = "GOYAL S MO"
BRAND_BOTTLE_LOCAL: tuple[float, float, float] = (0.0, -0.0375, 0.146)
BRAND_WALL_STENCIL = "GOYAL S MO\nTEST WALL 04"
BRAND_WALL_POS: tuple[float, float, float] = (WALL_X - 0.0005, -0.35, 2.88)

# 3 Cinematic Beats (60 fps, 1560 frames = 26.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_WICK_HOOK_OXYGEN_SEAL": (1, 828),
    "B2_TOSS_BULLET_TIME_SHATTER": (829, 1323),
    "B3_VAPOR_IGNITION_FIREBALL_PAYOFF": (1324, 1560),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_wick_flame_emboss_macro", 1, 194),
    ("1b_transparent_glass_vapor_seal", 195, 540),
    ("1c_vapor_air_trapped_flame", 541, 828),
    ("2a_proving_yard_toss_arc", 829, 873),
    ("2b_bullet_time_glass_shatter", 874, 1110),
    ("2c_vapor_cloud_bloom_silence", 1111, 1323),
    ("3a_wick_graze_flash_ignite", 1324, 1408),
    ("3b_molten_fireball_wall_payoff", 1409, 1560),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (828, 1323)

# Frame-Accurate Event Dictionary (Locked +/- 0..1f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "wick_flame_hook": 4,           # "Fire" (f=4..27, 0.072s) — macro amber-gold wick flame & emboss
    "wont_explode_beat": 157,       # "won't" (f=157..167) -> "explode" (f=167..194)
    "cutaway_open": 210,            # "Inside" (f=210..233, 3.492s) — solid glass neck cross-section opens
    "vapor_crowds_o2": 356,         # "crowds" (f=356..378) — gasoline vapor crowds out blue oxygen
    "liquid_inert_beat": 439,       # "Liquid" (f=439..457) — liquid fuel never burns alone
    "vapor_air_rule": 542,          # "Only" (f=542..559) — only vapor mixed with air catches fire
    "flame_trapped_wick": 684,      # "flame" (f=684..700) — stays trapped outside on soaked cloth wick
    "cutaway_close": 822,           # Seals 100% solid glass right at end of "wick" (f=821)
    "bottle_toss": 834,             # Robotic proving-yard launcher flings bottle toward concrete wall
    "glass_shatter": 874,           # "smashes" (f=874..903, 14.562s) — Voronoi glass shatter on wall
    "mist_atomize": 953,            # "blasts" (f=953..978, 15.882s) — 1/50x radial mist droplet shear
    "vapor_cloud_bloom": 1157,      # "evaporate" (f=1157..1189, 19.289s) — oxygen-rich vapor halo blooms
    "bgm_silence_start": 1305,      # 21.750s exact start of 300ms (18f) 0.00000 digital BGM silence
    "bgm_resume": 1323,             # 22.050s exact 300.0ms resume into flash-vapor ignition climax
    "wick_vapor_touch": 1342,       # "touch" (f=1342..1356, 22.365s) — tumbling flaming rag grazes cloud
    "fireball_ignite": 1409,        # "ignites" (f=1409..1428, 23.490s) — AgX molten fireball shock-whoosh
    "wall_gel_burn": 1453,          # "fireball" (f=1453..1485, 24.222s) — clinging flames roar on wall
}

# Exact Director-Approved Verbatim Script (78 words, 26.00s, en-US-BrianNeural, uniform rate=+10%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_wick_hook", "start_s": 0.06, "max_end_s": 3.40, "rate": "+10%",
     "text": "Fire burns right on a Molotov wick, yet the bottle won't explode."},
    {"id": "s2_neck_vapor", "start_s": 3.48, "max_end_s": 7.22, "rate": "+10%",
     "text": "Inside the tightly plugged neck, gasoline vapor crowds out the oxygen."},
    {"id": "s3_liquid_alone", "start_s": 7.30, "max_end_s": 8.94, "rate": "+10%",
     "text": "Liquid fuel never burns alone."},
    {"id": "s4_vapor_air", "start_s": 9.02, "max_end_s": 11.00, "rate": "+10%",
     "text": "Only vapor mixed with air catches fire."},
    {"id": "s5_flame_trapped", "start_s": 11.10, "max_end_s": 13.86, "rate": "+10%",
     "text": "So the flame stays trapped outside on the soaked cloth wick."},
    {"id": "s6_bottle_smashes", "start_s": 14.00, "max_end_s": 17.78, "rate": "+10%",
     "text": "When the bottle smashes, shattering glass blasts fuel into a fine mist."},
    {"id": "s7_vapor_cloud", "start_s": 17.85, "max_end_s": 21.74, "rate": "+10%",
     "text": "Those tiny droplets instantly evaporate into an oxygen-rich vapor cloud."},
    {"id": "s8_fireball_ignite", "start_s": 22.08, "max_end_s": 24.92, "rate": "+10%",
     "text": "One touch from the tumbling rag ignites a roaring fireball."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 8 QA Hero Frames covering all 3 beats (1A, 1B, 1C, 2A, 2B, 2C, 3A, 3B)
QA_HERO_FRAMES: tuple[int, ...] = (54, 300, 620, 855, 960, 1215, 1368, 1485)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cutaway_and_headspace_state(f: float) -> dict[str, float]:
    """Solid glass neck cutaway [0..1], headspace vapor density, blue O2 repulsion & slosh phase (deg)."""
    f_op, f_cl = float(EV["cutaway_open"]), float(EV["cutaway_close"])
    cut = smoothstep(f_op - 18.0, f_op + 12.0, f) * (1.0 - smoothstep(f_cl - 24.0, f_cl, f))
    vapor_vis = cut * smoothstep(215.0, 296.0, f)
    o2_repel = cut * smoothstep(255.0, 385.0, f)
    t_s = f / float(FPS)
    slosh_deg = 2.6 * math.sin(t_s * 2.4) * (1.0 - smoothstep(f_cl - 12.0, float(EV["bottle_toss"]), f))
    return {"cutaway": cut, "vapor_density": vapor_vis, "o2_repel": o2_repel, "slosh_deg": slosh_deg}


# Exact measured solidified Molotov_Bottle_Glass inner wall radius (m) vs local Z (m)
_BOTTLE_INNER_PROF: tuple[tuple[float, float], ...] = (
    (0.015, 0.0308), (0.020, 0.0321), (0.060, 0.0327), (0.120, 0.0334), (0.160, 0.0339),
    (0.180, 0.0340), (0.190, 0.0323), (0.195, 0.0302), (0.200, 0.0274), (0.205, 0.0235),
    (0.210, 0.0188), (0.215, 0.0152), (0.220, 0.0120), (0.230, 0.0110), (0.250, 0.0105),
    (0.270, 0.0096), (0.285, 0.0090), (0.295, 0.0079), (0.300, 0.0079),
)


def bottle_inner_radius(z: float) -> float:
    """Exact solidified inner glass radius (m) at bottle-local height `z`."""
    if z <= _BOTTLE_INNER_PROF[0][0]: return _BOTTLE_INNER_PROF[0][1]
    for i in range(len(_BOTTLE_INNER_PROF) - 1):
        z0, r0 = _BOTTLE_INNER_PROF[i]
        z1, r1 = _BOTTLE_INNER_PROF[i + 1]
        if z <= z1:
            return lerp(r0, r1, (z - z0) / max(1e-6, z1 - z0))
    return _BOTTLE_INNER_PROF[-1][1]


def bottle_outer_radius(z: float) -> float:
    """Exact outer glass wall radius (m) at bottle-local height `z`."""
    return bottle_inner_radius(z) + 0.0026


def tumble_slosh_state(f: float) -> dict[str, float]:
    """Dynamic internal fuel meniscus tilt & centrifugal surge along the bottle tumble vector (`f=834..873`)."""
    f_toss, f_hit = float(EV["bottle_toss"]), float(EV["glass_shatter"])
    if f < f_toss:
        return {"tilt": clamp(cutaway_and_headspace_state(f)["slosh_deg"] / 3.0, -0.9, 0.9), "surge": 0.0}
    u = clamp((f - f_toss) / max(1.0, f_hit - f_toss), 0.0, 1.0)
    rad = math.radians(lerp(-18.0, -745.0, u))
    tilt = clamp(math.sin(rad) * 1.15 + 0.35 * math.sin(u * 10.5), -1.0, 1.0)
    surge = smoothstep(0.0, 0.22, u) * (0.68 + 0.32 * abs(math.cos(rad)))
    return {"tilt": tilt, "surge": clamp(surge, 0.0, 1.0)}


def bottle_kinematics_at(f: float) -> dict[str, Any]:
    """Molotov bottle world pose (m), tumble pitch (deg), intact flag, and proving-yard arm angle (deg)."""
    f_toss, f_hit = float(EV["bottle_toss"]), float(EV["glass_shatter"])
    if f < f_toss:
        arm_deg = -18.0 * smoothstep(f_toss - 24.0, f_toss - 6.0, f)
        rad = math.radians(arm_deg)
        pos = (0.300 * math.sin(rad), 0.0, 1.02 + 0.300 * math.cos(rad))
        return {"pos": pos, "pitch_deg": arm_deg, "intact": True, "arm_deg": arm_deg}
    if f < f_hit:
        u = clamp((f - f_toss) / max(1.0, f_hit - f_toss), 0.0, 1.0)
        rad0 = math.radians(-18.0)
        p0 = (0.300 * math.sin(rad0), 0.0, 1.02 + 0.300 * math.cos(rad0))
        x = lerp(p0[0], WALL_IMPACT_POS[0], u)
        z = lerp(p0[2], WALL_IMPACT_POS[2], u) + 0.64 * math.sin(math.pi * u)
        pitch = lerp(-18.0, -745.0, u)  # Dramatic ~2-turn toss (-40 deg diagonal at f=855)
        arm_deg = lerp(-18.0, 42.0, smoothstep(0.0, 0.28, u))
        return {"pos": (x, 0.0, z), "pitch_deg": pitch, "intact": True, "arm_deg": arm_deg}
    return {"pos": WALL_IMPACT_POS, "pitch_deg": -745.0, "intact": False, "arm_deg": 42.0}


def bottle_center_at(f: float) -> tuple[float, float, float]:
    """World-space geometric midpoint of the bottle body (z_local = 0.145m) for 1:1 velocity-locked tracking."""
    bk = bottle_kinematics_at(f)
    p, rad = bk["pos"], math.radians(bk["pitch_deg"])
    return (p[0] + 0.145 * math.sin(rad), p[1], p[2] + 0.145 * math.cos(rad))


def shatter_and_vapor_cloud_state(f: float) -> dict[str, float]:
    """1/50x bullet-time glass shard radius (m), liquid mist spread (m), vapor halo radius (m) & opacity."""
    f_hit, f_vap, f_ign = float(EV["glass_shatter"]), float(EV["vapor_cloud_bloom"]), float(EV["fireball_ignite"])
    if f < f_hit:
        return {"shard_r_m": 0.0, "mist_r_m": 0.0, "vapor_r_m": 0.0, "vapor_op": 0.0, "time_scale": 1.0}
    u_sh = clamp((f - f_hit) / max(1.0, float(EV["bgm_resume"]) - f_hit), 0.0, 1.0)
    shard_r = 0.11 + 0.94 * (1.0 - (1.0 - u_sh) ** 1.85)
    mist_r = 0.05 + 0.78 * smoothstep(0.0, 0.55, u_sh)
    u_vp = smoothstep(1010.0, 1130.0, f)
    vapor_r = 0.32 + 1.02 * smoothstep(1010.0, 1280.0, f)
    vapor_op = u_vp * (1.0 - smoothstep(f_ign - 14.0, f_ign + 16.0, f))
    time_scale = 0.02 if f < float(EV["bgm_resume"]) else lerp(0.02, 1.0, smoothstep(float(EV["bgm_resume"]), f_ign, f))
    return {"shard_r_m": shard_r, "mist_r_m": mist_r, "vapor_r_m": vapor_r, "vapor_op": vapor_op, "time_scale": time_scale}


def tumbling_wick_state(f: float) -> dict[str, Any]:
    """Tumbling flaming rag rebounds cleanly to front-left vapor rim (5.06,-0.32,1.48) at f=1215, then plunges into cloud at f=1342."""
    f_hit, f_tch, f_ign = float(EV["glass_shatter"]), float(EV["wick_vapor_touch"]), float(EV["fireball_ignite"])
    if f < f_hit:
        bk = bottle_kinematics_at(f)
        p, rad = bk["pos"], math.radians(bk["pitch_deg"])
        return {"pos": (p[0] + BOTTLE_H_M * math.sin(rad), 0.0, p[2] + BOTTLE_H_M * math.cos(rad)), "rot_deg": bk["pitch_deg"], "flame_gain": 1.0}
    rad0 = math.radians(-745.0)
    wx0, wz0 = min(WALL_X - 0.16, WALL_IMPACT_POS[0] + 0.10 * math.sin(rad0)), WALL_IMPACT_POS[2] + 0.10 * math.cos(rad0)
    # Rebound cleanly to outer edge of golden vapor cloud (5.06, -0.32, 1.48) at f=1215, then plunge into cloud core (5.64, -0.02, 1.38) at f=1342
    if f <= 1215.0:
        u1 = clamp((f - f_hit) / max(1.0, 1215.0 - f_hit), 0.0, 1.0)
        wx = lerp(wx0, 5.06, 1.0 - (1.0 - u1) ** 1.55)
        wy = lerp(0.0, -0.32, smoothstep(0.0, 0.85, u1))
        wz = lerp(wz0, 1.48, u1) + 0.15 * math.sin(math.pi * u1)
    else:
        u2 = clamp((f - 1215.0) / max(1.0, f_tch - 1215.0), 0.0, 1.25)
        wx = lerp(5.06, 5.64, smoothstep(0.0, 1.0, u2))
        wy = lerp(-0.32, -0.02, smoothstep(0.0, 1.0, u2))
        wz = lerp(1.48, 1.38, u2) + 0.04 * math.sin(math.pi * clamp(u2, 0.0, 1.0))
    w_b2c = smoothstep(1080.0, 1200.0, f) * (1.0 - smoothstep(1260.0, f_tch, f))
    wx, wy, wz = wx + 0.14 * w_b2c, wy + 0.04 * w_b2c, wz - 0.07 * w_b2c
    u = clamp((f - f_hit) / max(1.0, f_ign - f_hit), 0.0, 1.0)
    rot = -745.0 - 245.0 * u
    gain = 1.0 + 0.45 * smoothstep(f_tch - 12.0, f_ign, f)
    return {"pos": (wx, wy, wz), "rot_deg": rot, "flame_gain": gain}


def fireball_and_wall_burn_state(f: float) -> dict[str, float]:
    """Mid-air vapor ignition at f=1342 expanding to roaring wall/floor fireball (ZERO pre-ignition wall fire!)."""
    f_tch, f_ign = float(EV["wick_vapor_touch"]), float(EV["fireball_ignite"])
    if f < f_tch:
        return {"flash_front_u": 0.0, "fireball_r_m": 0.0, "rise_z_m": 0.0, "emission": 0.0, "wall_gel_burn": 0.0}
    flash_u = smoothstep(f_tch, f_ign + 8.0, f)
    if f < f_ign:
        gel = 0.28 * smoothstep(f_tch + 12.0, f_ign, f)
        return {"flash_front_u": flash_u, "fireball_r_m": 0.44 * flash_u, "rise_z_m": 0.06 * flash_u, "emission": 0.84 * flash_u, "wall_gel_burn": gel}
    u = clamp((f - f_ign) / max(1.0, float(TOTAL_FRAMES) - f_ign), 0.0, 1.0)
    fb_r = 0.48 + 0.70 * (1.0 - (1.0 - u) ** 2.0)
    rise_z = 0.24 * (u ** 1.1)
    em = 0.96 * (1.0 - 0.14 * u)
    gel = smoothstep(f_tch + 12.0, float(EV["wall_gel_burn"]) + 20.0, f)
    return {"flash_front_u": flash_u, "fireball_r_m": fb_r, "rise_z_m": rise_z, "emission": em, "wall_gel_burn": gel}


# 9:16 Cinema Camera Knots synced 100% with `cinema_camera._SHOT_KNOTS` — strictly -Y looking +Y
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 1 (1..828): Establishing (82mm) -> Full Cutaway (78mm @ f=300) -> Dramatic Bottleneck/Wick Macro (92mm @ f=620) -> Pullback (72mm @ 828)
    (1.0,    ( 0.04, -1.66, 1.505), ( 0.00, 0.0, 1.495), 82.0, 2.8, -0.4),
    (120.0,  (-0.02, -1.66, 1.508), ( 0.00, 0.0, 1.496), 81.5, 3.0, -0.1),
    (194.0,  (-0.06, -1.72, 1.512), ( 0.00, 0.0, 1.498), 80.0, 3.2,  0.2),
    (300.0,  (-0.14, -1.84, 1.515), ( 0.00, 0.0, 1.500), 78.0, 3.6,  0.6),
    (540.0,  (-0.06, -1.82, 1.518), ( 0.00, 0.0, 1.502), 78.0, 3.6,  0.2),
    (595.0,  ( 0.11, -1.06, 1.648), ( 0.00, 0.0, 1.635), 88.0, 5.6, -0.6),
    (620.0,  ( 0.14, -1.02, 1.652), ( 0.00, 0.0, 1.638), 88.0, 5.6, -0.8),
    (725.0,  ( 0.12, -1.06, 1.646), ( 0.00, 0.0, 1.634), 86.0, 5.6, -0.5),
    (828.0,  ( 0.08, -1.86, 1.495), ( 0.04, 0.0, 1.478), 72.0, 3.4,  0.0),
    # Shot 2A–2C (829..1323): 72mm tighter hero track -> shatter (f=960) -> aerosol vapor cloud & wick (f=1215)
    (829.0,  (-0.12, -2.02, 1.50), (-0.06, 0.0, 1.46), 72.0, 4.4, -0.4),
    (874.0,  ( 5.42, -3.55, 1.54), ( 5.88, 0.0, 1.48), 58.0, 3.4,  0.4),
    (960.0,  ( 5.46, -3.65, 1.52), ( 5.86, 0.0, 1.47), 60.0, 3.4,  0.6),
    (1157.0, ( 5.06, -5.05, 1.58), ( 5.62, 0.0, 1.58), 50.0, 3.4,  0.3),
    (1323.0, ( 4.86, -5.35, 1.58), ( 5.58, 0.0, 1.60), 46.0, 3.6,  0.0),
    # Shot 3A–3B (1324..1560): Incandescent vapor flash -> grounded roaring wall/asphalt inferno & unclipped stencil
    (1324.0, ( 4.78, -5.45, 1.54), ( 5.52, 0.0, 1.50), 46.0, 3.6,  0.2),
    (1409.0, ( 4.10, -6.25, 1.48), ( 5.42, 0.0, 1.42), 42.0, 3.8, -0.3),
    (1485.0, ( 3.45, -7.35, 1.44), ( 5.34, 0.0, 1.38), 38.0, 4.0, -0.2),
    (1560.0, ( 3.10, -7.95, 1.46), ( 5.26, 0.0, 1.40), 36.0, 4.2,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts at 828, 1323; unbroken Beat 1 glide)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 828.0:
        knots = tuple(k for k in _CAM_KNOTS if k[0] <= 828.0)
    elif f <= 1323.0:
        knots = tuple(k for k in _CAM_KNOTS if 829.0 <= k[0] <= 1323.0)
    else:
        knots = tuple(k for k in _CAM_KNOTS if k[0] >= 1324.0)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 8.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 194.0:
        return ((-0.055, -0.050, 1.32), (0.055, 0.050, 1.70))
    if f <= 540.0:
        return ((-0.052, -0.046, 1.32), (0.052, 0.046, 1.76))
    if f <= 760.0:
        return ((-0.032, -0.030, 1.56), (0.032, 0.030, 1.75))
    if f <= 828.0:
        return ((-0.052, -0.048, 1.34), (0.052, 0.048, 1.72))
    if f <= 873.0:
        p = bottle_center_at(f)
        return ((p[0] - 0.17, -0.07, p[2] - 0.14), (p[0] + 0.12, 0.07, p[2] + 0.18))
    if f <= 1323.0:
        r = max(0.28, shatter_and_vapor_cloud_state(f)["vapor_r_m"] * 0.62)
        return ((5.68 - r, -r * 0.60, 1.48 - r * 0.66), (6.20, r * 0.60, 1.48 + r * 0.72))
    fb = fireball_and_wall_burn_state(f)
    r = max(0.42, fb["fireball_r_m"] * 0.72)
    cz = 1.54 + fb["rise_z_m"] * 0.50
    return ((max(3.95, 5.88 - r), -r * 0.70, max(0.42, cz - r * 0.72)), (6.22, r * 0.70, cz + r * 0.80))
