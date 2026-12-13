"""bunker_contract.py — Episode #23 `how-bunker-buster-bomb-works` Pure-Python SSOT (ZERO `bpy`, <= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-bunker-buster-bomb-works"
AUDIO_VERSION = "v1_bunker_buster_34s"
FPS = 60
TOTAL_FRAMES = 2040
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_desert_rock": "aerial_rocks_04",
    "pbr_bunker_concrete": "concrete_floor_worn_001",
    "pbr_concrete_layers": "concrete_layers_02",
    "pbr_cracked_concrete": "cracked_concrete_wall",
    "pbr_interior_concrete": "concrete_wall_006",
    "pbr_forged_steel": "Metal009",
    "pbr_dark_steel": "Metal038",
    "pbr_cnc_steel": "Metal038",
    "pbr_mk82_paint": "PaintedMetal006",
    "pbr_bedrock_strata": "rock_face_03",
    "pbr_bedrock_cliff": "Rock051",
    "pbr_bedrock_deep": "dark_rock",
}

# Canonical World Coordinates (Mode C Sunlit Rocky Mountain Desert -> Mode D Subterranean Cutaway)
# Ground Z = 0.0 m; camera strictly on -Y looking +Y (180-deg axis); vertical penetrator along X=0, Y=0.
SURFACE_Z = 0.0
NORMAL_BOMB_X = -2.20          # Beat 1A split-contrast ordinary thin-skin bomb impact on roof apron
ROOF_SLAB_TOP_Z = 0.15         # Exposed reinforced concrete bunker cap top
ROOF_CONCRETE_BOT_Z = -4.20    # 14 ft heavily rebar-laced concrete slab bottom
BEDROCK_BOT_Z = -6.10          # 20 ft total overburden bottom (concrete + stratified bedrock)
FLOOR1_AIR_Z = (-6.10, -9.10)  # Floor 1 hollow room air gap (3.0 m)
FLOOR1_SLAB_Z = (-9.10, -10.10)
FLOOR2_AIR_Z = (-10.10, -13.10)  # Floor 2 hollow room air gap (3.0 m)
FLOOR2_SLAB_Z = (-13.10, -14.10)
VAULT_AIR_Z = (-14.10, -18.50)   # Floor 3 deepest sealed command vault (4.4 m tall, X=-5.5..+5.5 m)
VAULT_FLOOR_Z = -18.50
VAULT_STOP_NOSE_Z = -18.02     # 480 mm above vault floor -> full 3.88m penetrator (-18.02..-14.14m) & HTVSF inside Vault
VAULT_DETONATION_POS: tuple[float, float, float] = (0.0, 0.0, -16.40)

# GBU-28 Hardened Nickel-Cobalt Steel Penetrator Dimensions (meters, local Z=0 at nose tip)
BOMB_LEN_M = 3.88
BOMB_RADIUS_M = 0.184          # 14.5 in (0.368 m) forged steel casing diameter
NOSE_SOLID_STEEL_M = 0.38      # Foot-thick+ solid forged steel alloy nose cone
SIDE_WALL_THICK_M = 0.065      # ~2.5 inch hardened steel alloy side walls
TAIL_FUZE_LOCAL_Z = 3.35       # Hardened Tail Void-Sensing Fuze (HTVSF) microchip bay
BRAND_MARK = "GBU-28 // GOYAL S MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (0.0, -0.186, 1.55)

# 4 Cinematic Beats (60 fps, 2040 frames = 34.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_SURFACE_DUD_AND_STEEL_CASING": (1, 414),
    "B2_CONCRETE_REBAR_PENETRATION": (415, 648),
    "B3_SMART_TAIL_FUZE_VOID_COUNT": (649, 1560),
    "B4_DEEP_VAULT_DETONATION_COLLAPSE": (1561, 2040),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_normal_bomb_roof_scorch", 1, 210),
    ("1b_gbu28_dive_stencil_casing", 211, 414),
    ("2a_forged_nose_concrete_rebar", 415, 648),
    ("3a_tail_smart_fuze_cutaway", 649, 846),
    ("3b_open_air_decel_drop", 847, 1068),
    ("3c_void_count_floor_1_2_3", 1069, 1560),
    ("4a_vault_fuze_trigger_silence", 1561, 1649),
    ("4b_buried_shockwave_collapse", 1650, 2040),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (210, 648, 1649)

# Frame-Accurate Event Dictionary (Locked +/- 0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "normal_bomb_whistle": 4,       # "Drop" (f=4..21) — ordinary bomb drops
    "normal_roof_explode": 138,     # "explodes" (f=138..168) on bunker roof
    "gbu28_dive_start": 214,        # "Instead" (f=214..242) — GBU-28 supersonic dive
    "casing_cutaway_open": 290,     # "thick" (f=290..304) -> "casing of hardened steel alloy"
    "concrete_impact": 455,         # "punches" (f=455..479) -> roof slab impact
    "rebar_snap_crunch": 555,       # "concrete" (f=555..585) -> rebar snap & bedrock shear
    "tail_fuze_zoom": 654,          # "Inside" (f=654..677) -> tail smart accelerometer cutaway
    "shockwave_measure": 797,       # "shockwave" (f=797..831) — G-load spike telemetry
    "open_air_drop": 924,           # "open" (f=924..943) -> concrete breaks into hollow room
    "decel_drop_beep": 1029,        # "drops" (f=1029..1053) — sudden zero-G deceleration drop
    "floor_1_ping": 1296,           # "one" (f=1296..1311) — Floor 1 green microchip ping
    "floor_2_ping": 1350,           # "two" (f=1350..1369) — Floor 2 green microchip ping
    "floor_3_ping": 1408,           # "three" (f=1408..1424) — Floor 3 green microchip ping
    "fuze_amber_arm": 1574,         # "triggers" (f=1574..1595) -> "the warhead" (1602..1627)
    "bgm_silence_start": 1632,      # 27.200s exact start of 300ms (18f) 0.00000 digital silence
    "bgm_resume": 1650,             # 27.500s exact 300.0ms resume into subterranean vault blast
    "vault_detonation": 1650,       # 27.500s delayed buried command-vault detonation
    "wall_shock_bounce": 1752,      # "bounces" (f=1752..1778) off thick concrete walls
    "bunker_collapse": 1844,        # "collapsing" (f=1844..1872) entire fortress from within
}

# Exact Director-Approved Verbatim Spoken Script (100 words exact, 34.00s, en-US-BrianNeural, uniform rate=+10%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_normal_bomb", "start_s": 0.06, "max_end_s": 3.45, "rate": "+10%",
     "text": "Drop a normal bomb on an underground bunker, and it explodes on the roof."},
    {"id": "s2_thick_casing", "start_s": 3.55, "max_end_s": 6.80, "rate": "+10%",
     "text": "Instead, this bomb wears a thick casing of hardened steel alloy."},
    {"id": "s3_punches_concrete", "start_s": 6.92, "max_end_s": 10.75, "rate": "+10%",
     "text": "That heavy nose punches straight through dozens of feet of concrete without breaking."},
    {"id": "s4_smart_fuse", "start_s": 10.88, "max_end_s": 14.05, "rate": "+10%",
     "text": "Inside the tail sits a smart fuse measuring every shockwave."},
    {"id": "s5_decel_drops", "start_s": 14.18, "max_end_s": 17.75, "rate": "+10%",
     "text": "When concrete gives way to open air, deceleration suddenly drops."},
    {"id": "s6_counts_floors", "start_s": 17.88, "max_end_s": 21.15, "rate": "+10%",
     "text": "The tiny computer counts each empty floor it smashes straight through."},
    {"id": "s7_floor_count", "start_s": 21.28, "max_end_s": 23.95, "rate": "+10%",
     "text": "Floor one. Floor two. Floor three."},
    {"id": "s8_triggers_warhead", "start_s": 24.08, "max_end_s": 27.28, "rate": "+10%",
     "text": "Waiting until the deepest command vault, it finally triggers the warhead."},
    {"id": "s9_collapse_within", "start_s": 27.60, "max_end_s": 32.95, "rate": "+10%",
     "text": "Trapped underground, the shockwave bounces off concrete walls, collapsing the entire fortress from within."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 8 QA Hero Frames covering all 4 beats (1A, 1B, 2A, 3A, 3B, 3C, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (148, 318, 520, 740, 960, 1360, 1605, 1850)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def normal_bomb_state(f: float) -> dict[str, Any]:
    """Beat 1A thin-skin normal bomb dropping onto roof at X=-2.2m and detonating harmlessly on surface."""
    f_imp = float(EV["normal_roof_explode"])
    if f <= f_imp:
        u = clamp(f / max(1.0, f_imp), 0.0, 1.0)
        z = lerp(24.0, ROOF_SLAB_TOP_Z + 0.12, u * u)
        return {"pos": (NORMAL_BOMB_X, 0.0, z), "intact": 1.0, "flash": 0.0, "scorch": 0.0}
    dt = (f - f_imp) / float(FPS)
    flash = smoothstep(0.0, 0.03, dt) * math.exp(-dt * 4.4)
    scorch = smoothstep(0.0, 0.12, dt)
    return {"pos": (NORMAL_BOMB_X, 0.0, ROOF_SLAB_TOP_Z), "intact": 0.0, "flash": flash, "scorch": scorch}


def gbu28_penetrator_state(f: float) -> dict[str, Any]:
    """Hero GBU-28 vertical nose-tip Z (m), velocity (m/s), cutaway factor [0..1], and intact flag."""
    f_dive, f_imp = float(EV["gbu28_dive_start"]), float(EV["concrete_impact"])
    f_air = float(EV["open_air_drop"])
    f_f1, f_f2, f_f3 = float(EV["floor_1_ping"]), float(EV["floor_2_ping"]), float(EV["floor_3_ping"])
    f_det = float(EV["vault_detonation"])
    if f < f_dive:
        z, vel = 36.0, 340.0
    elif f <= f_imp:
        u = clamp((f - f_dive) / max(1.0, f_imp - f_dive), 0.0, 1.0)
        z, vel = lerp(30.0, ROOF_SLAB_TOP_Z, u), 340.0
    elif f <= f_air:
        u = clamp((f - f_imp) / max(1.0, f_air - f_imp), 0.0, 1.0)
        z, vel = lerp(ROOF_SLAB_TOP_Z, BEDROCK_BOT_Z, u), lerp(340.0, 185.0, u)
    elif f <= f_f1:
        u = clamp((f - f_air) / max(1.0, f_f1 - f_air), 0.0, 1.0)
        z, vel = lerp(BEDROCK_BOT_Z, -7.80, u), 180.0
    elif f <= f_f2:
        u = clamp((f - f_f1) / max(1.0, f_f2 - f_f1), 0.0, 1.0)
        z, vel = lerp(-7.80, -11.60, u), 145.0
    elif f <= f_f3:
        u = clamp((f - f_f2) / max(1.0, f_f3 - f_f2), 0.0, 1.0)
        z, vel = lerp(-11.60, -15.40, u), 115.0
    else:
        u = smoothstep(f_f3, f_det - 18.0, f)
        z, vel = lerp(-15.40, VAULT_STOP_NOSE_Z, u), lerp(115.0, 10.0, u)

    f_op, f_cl = float(EV["casing_cutaway_open"]), float(EV["bgm_silence_start"]) - 10.0
    cutaway = smoothstep(f_op, f_op + 22.0, f) * (1.0 - smoothstep(f_cl - 22.0, f_cl, f))
    intact = 0.0 if f >= f_det + 4.0 else 1.0
    return {"nose_pos": (0.0, 0.0, z), "vel_mps": vel, "cutaway": cutaway, "intact": intact}


def smart_fuze_state(f: float) -> dict[str, Any]:
    """HTVSF tail accelerometer G-load, void count [0..3], green ping pulse, and amber arming flash."""
    z = gbu28_penetrator_state(f)["nose_pos"][2]
    in_slab = (
        (BEDROCK_BOT_Z <= z <= ROOF_SLAB_TOP_Z)
        or (FLOOR1_SLAB_Z[1] <= z <= FLOOR1_SLAB_Z[0])
        or (FLOOR2_SLAB_Z[1] <= z <= FLOOR2_SLAB_Z[0])
    )
    decel_g = 8400.0 if in_slab else 12.0
    pings = (float(EV["floor_1_ping"]), float(EV["floor_2_ping"]), float(EV["floor_3_ping"]))
    void_count = sum(1 for pf in pings if f >= pf)
    green_pulse = max((math.exp(-max(0.0, f - pf) / 14.0) if f >= pf else 0.0) for pf in pings)
    f_arm, f_det = float(EV["fuze_amber_arm"]), float(EV["vault_detonation"])
    amber_arm = smoothstep(f_arm - 10.0, f_arm + 6.0, f) * (1.0 - smoothstep(f_det, f_det + 8.0, f))
    return {"decel_g": decel_g, "void_count": void_count, "green_pulse": green_pulse, "amber_arm": amber_arm}


def vault_collapse_state(f: float) -> dict[str, float]:
    """Beat 4 trapped underground blast wave reflection, column buckling, and inward slab collapse."""
    f_det, f_bnc = float(EV["vault_detonation"]), float(EV["wall_shock_bounce"])
    if f < f_det:
        return {"blast_r": 0.0, "blast_glow": 0.0, "wall_bounce": 0.0, "slab_drop_m": 0.0, "surface_vent": 0.0}
    dt = (f - f_det) / float(FPS)
    blast_r = 0.35 + 5.6 * (1.0 - math.exp(-dt * 4.5))
    blast_glow = smoothstep(0.0, 0.04, dt) * math.exp(-dt * 0.72)
    wall_bounce = 0.5 + 0.5 * math.sin(dt * 26.0) * math.exp(-dt * 1.05)
    # Inward collapse initiates right after wall_shock_bounce (f=1768) -> ~1.28m Floor-2 drop by f=1850
    u_col = smoothstep(f_bnc + 16.0, float(TOTAL_FRAMES), f)
    slab_drop_m = 2.40 * (u_col ** 0.72)
    surface_vent = smoothstep(0.35, 1.4, dt) * (1.0 - 0.25 * u_col)
    return {
        "blast_r": blast_r,
        "blast_glow": blast_glow,
        "wall_bounce": wall_bounce,
        "slab_drop_m": slab_drop_m,
        "surface_vent": surface_vent,
    }


def camera_pose_at(f: float) -> dict[str, Any]:
    """Delegate directly to `cinema_camera.camera_pose_at` (zero stale `_CAM_KNOTS`, pure-Python SSOT)."""
    import cinema_camera

    return cinema_camera.camera_pose_at(f)


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Delegate directly to `cinema_camera.hero_focus_aabb_at` (pure-Python SSOT)."""
    import cinema_camera

    return cinema_camera.hero_focus_aabb_at(f)
