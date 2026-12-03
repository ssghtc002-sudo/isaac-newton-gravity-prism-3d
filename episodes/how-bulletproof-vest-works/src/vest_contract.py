"""
vest_contract.py — Pure-Python Single Source of Truth (SSOT)
Episode: `how-bulletproof-vest-works` V5 30s Cinema Master — "How a Bulletproof Vest Works"

Exact User-Directed Flow (30.0s, 1800 frames @ 60fps -> 720 frames @ 24fps):
  - Beat 1 (0.0-2.4s, 1..144): 3/4 Front-Right Low-Angle Action Framing on Tactical Gloved P320
      with seated magazine + bokeh SWAT Officer ahead -> crisp gunshot (f=33) -> bullet-tail chase!
  - Beat 2 (2.4-4.9s, 145..294): Clean spinning 9mm copper bullet rushes in & DIRECTLY STRIKES the
      Officer's bulletproof vest chest (f=255) with impact jolt + spark puff.
  - Beat 3 (4.9-9.7s, 295..582): Character vanishes -> 6 bulletproof vest layers cleanly split open
      in 3D with 4 big readable 2x2 labels (`1. NYLON SHELL`, `2. WOVEN KEVLAR`, `3. CATCH NET`,
      `4. TRAUMA FOAM`).
  - Beat 4 (9.7-15.9s, 583..954): Labels hide -> bold copper bullet tears L1 -> L2 -> L3 line-wise,
      then smashes into L4 flattening into an iconic copper mushroom flower.
  - Beat 5 (15.9-21.0s, 955..1260): Flattened bullet caught in L5 braided Kevlar net cone + L6 Trauma
      Foam cushioning to a complete dead stop.
  - Beat 6 (21.0-30.0s, 1261..1800): Officer returns -> absorbs vest punch -> gloved right hand reaches
      up, plucks the flattened copper slug right off his vest (f=1455), holds it heroically, flicks it
      whizzing past the camera (f=1565), and finishes with a punchy heroic close-up!
"""
from __future__ import annotations

import math
from typing import Any

# ─────────────────────────────────────────────────────────────────────────────
# 1. Core Specs & Version
# ─────────────────────────────────────────────────────────────────────────────
EPISODE_SLUG = "how-bulletproof-vest-works"
EPISODE_TITLE = "How a Bulletproof Vest Works"
AUDIO_VERSION = "v3.0"
FPS = 60
DURATION_S = 30.0
TOTAL_FRAMES = int(round(DURATION_S * FPS))  # 1800 frames

# 12 High-Priority Visual QA Check Frames (covers EVERY V5 user requirement!)
QA_KEY_FRAMES: tuple[int, ...] = (
    18,    # Q1: New 3/4 Front-Right Low-Angle P320 + matte-black tactical gloved grip + flush mag + bokeh Officer!
    36,    # Q2: Dramatic gunfire — volumetric muzzle flame, orange light glow, slide blowback, shell eject!
    130,   # Q3: Bullet-tail chase cam — BIG spinning copper bullet foreground + Officer clearly visible ahead!
    205,   # Q4: Bullet-tail chase closing in fast — spinning bullet + shocked Officer & POLICE vest crystal clear!
    258,   # Q5: Bullet DIRECTLY STRIKES Officer's black POLICE vest chest + spark/dust burst!
    460,   # Q6: Officer vanished — 6 vest-shaped ballistic armor layers split open + 4 big 2x2 labels + poised bullet!
    670,   # Q7: Bullet tearing Layer 1 (Curved Tactical Cordura) + Layer 2 (Kevlar) line-wise
    815,   # Q8: Bullet tearing Layer 3 (Kevlar 2) with golden frayed petals
    905,   # Q9: Hero macro — flattened mushroomed copper flower pressed into Layer 4 Kevlar
    1120,  # Q10: Flattened copper bullet caught in L5 Kevlar net cone + L6 Trauma Foam cushion
    1455,  # Q11: Exact 0.000mm contact grab — Officer's gloved fingers pinching the lodged slug RIGHT OFF his vest!
    1585,  # Q12: Heroic flick/throw — gloved hand flicking flattened copper slug past camera with cool hero gaze!
)

# Real Free 3D Asset IDs (100% Blendkit + Poly Haven, zero boxy bmesh!)
ASSET_IDS: dict[str, str] = {
    "p320_tactical_blendkit": "78f8c399-3f03-4ea8-b58f-da40b42c6b7f",  # Photoreal worn tactical P320 9mm (primary!)
    "glock_4k_blendkit": "177bc8a2-2f2a-491b-a5cb-797e8504079a",       # 63 MB 4K textured Glock 9x19 (backup)
    "p320_backup_blendkit": "78f8c399-3f03-4ea8-b58f-da40b42c6b7f",    # Compat alias
    "glock_clean_blendkit": "57046a86-0d6b-4253-a105-462afcfe3c26",    # Clean Glock fallback
    "bullet_9mm_blendkit": "4f000bdf-e84f-4f94-a880-c105f9ad4560",     # 9mm Parabellum reference
    "hero_officer_blendkit": "b176584e-0412-4876-80b2-1143545e09b6",   # 141k-face 4K Rigify SWAT/Police Officer in black vest!
    "hdri_studio": "studio_small_09",                                  # Clean softbox studio reflections (.exr)
    "hdri_fallback": "studio_small_08",
}

# ─────────────────────────────────────────────────────────────────────────────
# 2. Story Beats, Sub-Shots & Exact Event Frames (60 fps — Exact 1800 Frames / 30.0s)
# ─────────────────────────────────────────────────────────────────────────────
BEATS: dict[str, tuple[int, int]] = {
    "beat1_shoot_wide": (1, 144),        # 0.0-2.4s: 3/4 Front-Right Gloved P320 fire -> whip into bullet chase
    "beat2_bullet_hit": (145, 294),      # 2.4-4.9s: Spinning bullet chase -> DIRECT HIT on Officer's vest!
    "beat3_layers_labels": (295, 582),   # 4.9-9.7s: Character vanishes -> 6 vest parts + 4 big 3D labels
    "beat4_tear_mushroom": (583, 954),   # 9.7-15.9s: Line-wise L1->L2->L3 tear + L4 copper mushroom
    "beat5_net_stop": (955, 1260),       # 15.9-21.0s: L5 Kevlar net cone catch + L6 foam dead stop
    "beat6_hero_throw": (1261, 1800),    # 21.0-30.0s: Officer returns -> vest punch -> heroic pluck, flick & closeup!
}

SUB_SHOTS: dict[str, tuple[int, int]] = {
    "1A_gun_aim_fire": (1, 54),          # 3/4 Front-Right Low-Angle Gloved P320 + bokeh Officer + gunfire
    "1B_wide_officer": (55, 144),        # Whip around smoking muzzle into low bullet-tail chase
    "2A_bullet_spin": (145, 238),        # Clean BIG spinning 9mm copper bullet + Officer ahead
    "2B_vest_impact": (239, 294),        # Bullet STRIKES Officer's black bulletproof vest chest!
    "3A_layers_open": (295, 445),        # Character gone -> 6 layers sliding apart + labels popping up
    "3B_layers_labels": (446, 582),      # Smooth 22-deg parallax crane orbit of 6 layers + 4 big top labels
    "4A_tear_l1_l2": (583, 768),         # Bullet tearing Layer 1 (Nylon) & Layer 2 (Kevlar 1)
    "4B_tear_l3": (769, 854),            # Bullet tearing Layer 3 (Kevlar 2) & starting to flatten
    "4C_mushroom_cu": (855, 954),        # Hero close-up: copper mushroom flower on Layer 4 Kevlar
    "5A_net_stretch": (955, 1105),       # Angled view: mushroom bullet caught in stretching Kevlar net
    "5B_foam_dead_stop": (1106, 1260),   # Dead stop: trapped mushroom bullet + foam cushion bulge
    "6A_vest_punch": (1261, 1375),       # Officer returns, takes vest punch & steadies heroically
    "6B_hero_pluck": (1376, 1545),       # Gloved right hand plucks flattened copper slug off vest & holds it
    "6C_hero_flick": (1546, 1800),       # Heroic wrist flick whizzing slug past camera + badass hero close-up!
}

EV: dict[str, int] = {
    "trigger_pull": 30,
    "gunshot": 33,
    "slide_max_back": 38,
    "slide_return": 46,
    "shell_eject_start": 35,
    "shell_eject_end": 140,
    "vest_chest_hit": 255,         # Direct hit on Officer's black vest in Beat 2B!
    "vest_hit_spark_end": 290,
    "layers_split_start": 306,
    "layers_split_full": 385,
    "labels_appear": 355,
    "labels_hide": 578,
    "layers_settle_impact": 582,
    "hit_l1": 628,
    "exit_l1": 664,
    "hit_l2": 706,
    "exit_l2": 744,
    "hit_l3": 786,
    "exit_l3": 826,
    "hit_l4_mushroom_start": 858,
    "mushroom_peak": 936,
    "hit_l5_net_start": 960,
    "net_stretch_peak": 1128,
    "foam_cushion_peak": 1170,
    "bullet_dead_stop": 1192,
    "bgm_silence_start": 844,      # 333ms pre-mushroom impact silence!
    "bgm_resume": 864,
    "defender_punch": 1274,
    "slug_reach_start": 1380,
    "slug_pluck": 1455,            # Right hand pinches flattened copper slug right off black vest!
    "slug_inspect_peak": 1510,     # Holds flattened slug heroically in view
    "slug_flick": 1565,            # Heroic wrist flick launches flattened copper slug past camera!
    "slug_throw_end": 1655,
}

# ─────────────────────────────────────────────────────────────────────────────
# 3. Upgraded Punchy 30.0s US English Script (89 Words — Zero Filler!)
# ─────────────────────────────────────────────────────────────────────────────
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "beat1",
        "start_s": 0.10,
        "end_s": 2.35,
        "rate": "+6%",
        "text": "Fire a nine-millimeter bullet point-blank at a bulletproof vest,",
    },
    {
        "id": "beat2",
        "start_s": 2.48,
        "end_s": 4.85,
        "rate": "+6%",
        "text": "and it slams straight into the chest at eight hundred miles an hour.",
    },
    {
        "id": "beat3",
        "start_s": 5.00,
        "end_s": 9.65,
        "rate": "+5%",
        "text": "Inside aren't steel plates — it's outer nylon, tightly woven Kevlar, a catch net, and trauma foam.",
    },
    {
        "id": "beat4",
        "start_s": 9.80,
        "end_s": 15.85,
        "rate": "+6%",
        "text": "The spinning round shreds the outer shell and tears the first Kevlar sheets one by one, until ultra-strong fibers crush its copper nose into a mushroom.",
    },
    {
        "id": "beat5",
        "start_s": 16.00,
        "end_s": 20.90,
        "rate": "+5%",
        "text": "Now wide and blunt, the Kevlar net catches it mid-air, spreading the shockwave as trauma foam stops it dead.",
    },
    {
        "id": "beat6",
        "start_s": 21.10,
        "end_s": 26.85,
        "rate": "+3%",
        "text": "You'll still take a heavy punch, maybe a bruise — then pluck the flattened slug right off and flick it away.",
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# 4. World Coordinates (Stage 1: Bright Studio | Stage 2: Macro 6-Layer Stack)
# ─────────────────────────────────────────────────────────────────────────────
TARGET_POS: tuple[float, float, float] = (0.48, 0.0, 0.0)
TARGET_FWD_XY: tuple[float, float] = (-0.52, -0.85)  # Front-3/4 facing camera & left toward gun
TARGET_HEIGHT_M: float = 1.80
TARGET_CHEST_HIT: tuple[float, float, float] = (0.37, -0.14, 1.32)
TARGET_EYES_REST: tuple[float, float, float] = (0.43, -0.10, 1.64)

SHOOTER_POS: tuple[float, float, float] = (-0.98, 0.02, 0.0)
SHOOTER_FWD_XY: tuple[float, float] = (1.0, 0.0)

# Glock positioned in foreground-left pointing +X straight at TARGET_CHEST_HIT
GUN_REST_POS: tuple[float, float, float] = (-0.42, -0.14, 1.30)
GUN_MUZZLE_POS: tuple[float, float, float] = (-0.31, -0.14, 1.344)
GUN_EJECT_PORT: tuple[float, float, float] = (-0.40, -0.15, 1.352)

# Stage 2 (Macro 6-Layer Cutaway in same bright sky-blue studio)
STAGE2_ORIGIN: tuple[float, float, float] = (30.0, 0.0, 1.35)
STAGE2_IMPACT_YZ: tuple[float, float] = (0.0, 1.35)

# 6 Vest Layers (X offsets relative to STAGE2_ORIGIN[0] = 30.0)
LAYER_SPECS: tuple[dict[str, Any], ...] = (
    {
        "key": "L1_OuterFabric",
        "label": "Outer Ballistic Fabric",
        "closed_dx": -0.018,
        "open_dx": -0.105,
        "thickness": 0.0038,
        "width_y": 0.21,
        "height_z": 0.22,
        "kind": "nylon",
    },
    {
        "key": "L2_Kevlar1",
        "label": "Kevlar Layer 1",
        "closed_dx": -0.011,
        "open_dx": -0.063,
        "thickness": 0.0038,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_1",
    },
    {
        "key": "L3_Kevlar2",
        "label": "Kevlar Layer 2",
        "closed_dx": -0.004,
        "open_dx": -0.021,
        "thickness": 0.0038,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_2",
    },
    {
        "key": "L4_Kevlar3",
        "label": "Kevlar Layer 3",
        "closed_dx": 0.003,
        "open_dx": 0.021,
        "thickness": 0.0040,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_3",
    },
    {
        "key": "L5_CatchMesh",
        "label": "Dense Kevlar Catch Mesh",
        "closed_dx": 0.012,
        "open_dx": 0.065,
        "thickness": 0.0055,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_net",
    },
    {
        "key": "L6_TraumaFoam",
        "label": "Trauma Foam Pad",
        "closed_dx": 0.026,
        "open_dx": 0.115,
        "thickness": 0.0160,
        "width_y": 0.21,
        "height_z": 0.22,
        "kind": "foam",
    },
)

# 4 Big, Crisp, Mobile-Readable 3D Callout Labels ABOVE the 6 separated vest layers (f=415..656 ONLY!)
# Alternating Low/High layout guarantees >=19mm clearance on EVERY plaque & EVERY pin (ZERO overlap, ZERO pin crossing!):
LAYER_LABEL_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "LBL_Nylon",
        "text": "1. NYLON SHELL",
        "layer_indices": (0,),
        "plaque_dx": -0.142,
        "plaque_dz": 0.162,
        "pin_target_dx": -0.105,
        "accent": "silver",
    },
    {
        "id": "LBL_Kevlar",
        "text": "2. WOVEN KEVLAR",
        "layer_indices": (1, 2, 3),
        "plaque_dx": -0.044,
        "plaque_dz": 0.222,
        "pin_target_dx": -0.063,
        "accent": "gold",
    },
    {
        "id": "LBL_Net",
        "text": "3. CATCH NET",
        "layer_indices": (4,),
        "plaque_dx": 0.040,
        "plaque_dz": 0.162,
        "pin_target_dx": 0.065,
        "accent": "cyan",
    },
    {
        "id": "LBL_Foam",
        "text": "4. TRAUMA FOAM",
        "layer_indices": (5,),
        "plaque_dx": 0.144,
        "plaque_dz": 0.222,
        "pin_target_dx": 0.115,
        "accent": "silver",
    },
)


# ─────────────────────────────────────────────────────────────────────────────
# 5. Deterministic Math & Kinematics Helpers
# ─────────────────────────────────────────────────────────────────────────────

def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 1.0 if x >= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp3(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def beat_span(name: str) -> tuple[float, float]:
    f0, f1 = BEATS[name]
    return ((f0 - 1) / FPS, f1 / FPS)


def ev_s(name: str) -> float:
    return (EV[name] - 1) / FPS


def glock_recoil_at(f: float) -> dict[str, float]:
    """Deterministic Glock slide blowback (m), muzzle kick pitch (deg), and recoil X kick (m)."""
    if f < EV["gunshot"]:
        return {"slide_dx": 0.0, "pitch_deg": 0.0, "kick_dx": 0.0}
    if f <= EV["slide_max_back"]:
        u = smoothstep(EV["gunshot"], EV["slide_max_back"], f)
        return {"slide_dx": -0.032 * u, "pitch_deg": 9.5 * u, "kick_dx": -0.018 * u}
    if f <= EV["slide_return"] + 16:
        u_slide = 1.0 - smoothstep(EV["slide_max_back"], EV["slide_return"], f)
        u_kick = 1.0 - smoothstep(EV["slide_max_back"], EV["slide_return"] + 16, f)
        return {"slide_dx": -0.032 * u_slide, "pitch_deg": 9.5 * u_kick, "kick_dx": -0.018 * u_kick}
    return {"slide_dx": 0.0, "pitch_deg": 0.0, "kick_dx": 0.0}


def shell_casing_world_at(f: float) -> tuple[float, float, float, float, float, float]:
    """Ejecting 9mm brass casing world pos (x,y,z) + tumble Euler deg (rx,ry,rz)."""
    f0 = float(EV["shell_eject_start"])
    f_1a_end = float(SUB_SHOTS["1A_gun_aim_fire"][1])  # 54
    if f < f0:
        return (*GUN_EJECT_PORT, 0.0, 0.0, 0.0)
    if f <= f_1a_end:
        dt = (f - f0) / FPS
    else:
        dt = (f_1a_end - f0) / FPS + ((f - f_1a_end) / FPS) * 0.16
    x = GUN_EJECT_PORT[0] - 0.14 * dt
    y = GUN_EJECT_PORT[1] - 0.24 * dt
    z = GUN_EJECT_PORT[2] + 0.56 * dt - 1.65 * dt * dt
    rx = 22.0 + 980.0 * dt
    ry = -15.0 + 740.0 * dt
    rz = 35.0 + 620.0 * dt
    return (x, y, z, rx, ry, rz)


def stage1_bullet_world_at(f: float) -> tuple[float, float, float, float]:
    """
    Stage 1 bold 2.85x spinning 9mm bullet trajectory (V5 30s timing):
      - f=33..54: Exits P320 muzzle cleanly
      - f=55..144: Flies across open air toward Officer's chest
      - f=145..255: Spinning macro flight rushing straight into TARGET_CHEST_HIT!
      - f=255..294: DIRECT HIT embedded right against Officer's black vest chest!
    """
    f_1a_end = float(SUB_SHOTS["1A_gun_aim_fire"][1])       # 54
    f_b1_end = float(BEATS["beat1_shoot_wide"][1])          # 144
    f_b2_end = float(BEATS["beat2_bullet_hit"][1])          # 294
    f_hit = float(EV["vest_chest_hit"])                     # 255
    if f < EV["gunshot"]:
        return (GUN_MUZZLE_POS[0] - 0.04, GUN_MUZZLE_POS[1], GUN_MUZZLE_POS[2], 0.0)
    if f <= f_1a_end:
        u = smoothstep(float(EV["gunshot"]), f_1a_end, f)
        x = lerp(GUN_MUZZLE_POS[0], -0.15, u)
    elif f <= f_b1_end:
        u = (f - f_1a_end) / max(1.0, f_b1_end - f_1a_end)
        x = lerp(-0.15, 0.06, u)
    elif f <= f_hit:
        u = (f - f_b1_end) / max(1.0, f_hit - f_b1_end)
        x = lerp(0.06, TARGET_CHEST_HIT[0] + 0.008, u)
    else:
        # Driven slightly into outer vest surface during freeze/recoil on Beat 2B!
        u = smoothstep(f_hit, f_b2_end, f)
        x = lerp(TARGET_CHEST_HIT[0] + 0.008, TARGET_CHEST_HIT[0] + 0.024, u)
    spin_deg = (min(f, f_hit + 10.0) - float(EV["gunshot"])) * 32.0
    u_z = smoothstep(float(EV["gunshot"]), 152.0, f)
    z = lerp(GUN_MUZZLE_POS[2], TARGET_CHEST_HIT[2], u_z)
    return (x, TARGET_CHEST_HIT[1], z, spin_deg)


def explode_factor_at(f: float) -> float:
    """
    Layer separation factor [0.0..1.0] (V5 30s timing):
      - 295..306: closed (0.0)
      - 306..385: smoothly opens to 1.0 (full 3D exploded showcase with labels)
      - 385..540: holds wide open at 1.0 for label inspection
      - 540..584: settles smoothly to 0.78 (wide clear cutaway spacing for tearing & net stop!)
      - 584..1260: holds steady at 0.78 throughout Beat 4 & Beat 5
    """
    f_settle_end = float(EV["layers_settle_impact"]) + 2.0  # 584.0
    f_settle_start = f_settle_end - 44.0                    # 540.0
    if f < EV["layers_split_start"]:
        return 0.0
    if f <= EV["layers_split_full"]:
        return smoothstep(float(EV["layers_split_start"]), float(EV["layers_split_full"]), f)
    if f <= f_settle_start:
        return 1.0
    if f <= f_settle_end:
        return lerp(1.0, 0.78, smoothstep(f_settle_start, f_settle_end, f))
    return 0.78


def layer_world_x_at(layer_index: int, f: float) -> float:
    spec = LAYER_SPECS[layer_index]
    ef = explode_factor_at(f)
    return STAGE2_ORIGIN[0] + lerp(spec["closed_dx"], spec["open_dx"], ef)


def stage2_bullet_state_at(f: float) -> dict[str, float]:
    """
    Deterministic Stage 2 bold 2.15x bullet trajectory, axial spin, progressive mushrooming [0..1],
    and per-layer tear / net-stretch / foam-cushion weights (V5 30s timing)!
    """
    f_b3_end = float(BEATS["beat3_layers_labels"][1])  # 582.0
    x_l1 = layer_world_x_at(0, float(EV["hit_l1"]))
    x_l2 = layer_world_x_at(1, float(EV["hit_l2"]))
    x_l3 = layer_world_x_at(2, float(EV["hit_l3"]))
    x_l4 = layer_world_x_at(3, float(EV["hit_l4_mushroom_start"]))
    x_l5 = layer_world_x_at(4, float(EV["hit_l5_net_start"]))
    x_l6 = layer_world_x_at(5, float(EV["foam_cushion_peak"]))

    dt1 = float(EV["hit_l1"]) - f_b3_end
    dt2 = float(EV["hit_l2"] - EV["hit_l1"])
    dt3 = float(EV["hit_l3"] - EV["hit_l2"])
    dt4 = float(EV["hit_l4_mushroom_start"] - EV["hit_l3"])
    s1 = dt1 * 28.0
    s2 = s1 + dt2 * 24.0
    s3 = s2 + dt3 * 18.0
    s4 = s3 + dt4 * 12.0

    if f < f_b3_end:
        bx = x_l1 - 0.14
        spin_deg = 0.0
    elif f <= EV["hit_l1"]:
        u = (f - f_b3_end) / max(1.0, dt1)
        bx = lerp(x_l1 - 0.090, x_l1 - 0.002, u)
        spin_deg = (f - f_b3_end) * 28.0
    elif f <= EV["hit_l2"]:
        u = (f - EV["hit_l1"]) / max(1.0, dt2)
        bx = lerp(x_l1 - 0.002, x_l2 - 0.002, u)
        spin_deg = s1 + (f - EV["hit_l1"]) * 24.0
    elif f <= EV["hit_l3"]:
        u = (f - EV["hit_l2"]) / max(1.0, dt3)
        bx = lerp(x_l2 - 0.002, x_l3 - 0.002, u)
        spin_deg = s2 + (f - EV["hit_l2"]) * 18.0
    elif f <= EV["hit_l4_mushroom_start"]:
        u = (f - EV["hit_l3"]) / max(1.0, dt4)
        bx = lerp(x_l3 - 0.002, x_l4 - 0.003, u)
        spin_deg = s3 + (f - EV["hit_l3"]) * 12.0
    elif f <= EV["hit_l5_net_start"]:
        # Flattening hard against Layer 4 -> pushing into Layer 5 catch net
        u = smoothstep(float(EV["hit_l4_mushroom_start"]), float(EV["hit_l5_net_start"]), f)
        bx = lerp(x_l4 - 0.003, x_l5 - 0.004, u)
        spin_deg = s4 + (f - EV["hit_l4_mushroom_start"]) * 6.0 * (1.0 - 0.65 * u)
    elif f <= EV["foam_cushion_peak"]:
        # Pushing deeply into Layer 5 Kevlar net cone -> cushioning against Layer 6 foam!
        s5 = s4 + float(EV["hit_l5_net_start"] - EV["hit_l4_mushroom_start"]) * 4.05
        u = smoothstep(float(EV["hit_l5_net_start"]), float(EV["foam_cushion_peak"]), f)
        bx = lerp(x_l5 - 0.004, x_l6 - 0.006, u)
        spin_deg = s5 + 180.0 * (1.0 - (1.0 - u) * (1.0 - u))
    elif f <= EV["bullet_dead_stop"] + 24.0:
        # Subtle elastic rebound (5mm) from foam + Kevlar net, then dead stop!
        s5 = s4 + float(EV["hit_l5_net_start"] - EV["hit_l4_mushroom_start"]) * 4.05
        u = smoothstep(float(EV["foam_cushion_peak"]), float(EV["bullet_dead_stop"]) + 24.0, f)
        bx = lerp(x_l6 - 0.006, x_l6 - 0.012, u)
        spin_deg = s5 + 180.0
    else:
        s5 = s4 + float(EV["hit_l5_net_start"] - EV["hit_l4_mushroom_start"]) * 4.05
        bx = x_l6 - 0.012
        spin_deg = s5 + 180.0

    mush_mid = smoothstep(float(EV["hit_l3"] + 12), float(EV["hit_l4_mushroom_start"] + 28), f)
    mush_flat = smoothstep(float(EV["hit_l4_mushroom_start"] + 6), float(EV["mushroom_peak"]), f)

    tear_l1 = smoothstep(float(EV["hit_l1"] - 4), float(EV["exit_l1"] + 5), f)
    tear_l2 = smoothstep(float(EV["hit_l2"] - 4), float(EV["exit_l2"] + 5), f)
    tear_l3 = smoothstep(float(EV["hit_l3"] - 4), float(EV["exit_l3"] + 6), f)
    dent_l4 = smoothstep(float(EV["hit_l4_mushroom_start"] - 4), float(EV["mushroom_peak"] + 8), f)

    if f <= EV["foam_cushion_peak"]:
        net_stretch = smoothstep(float(EV["hit_l5_net_start"] - 5), float(EV["foam_cushion_peak"]), f)
    else:
        net_stretch = lerp(1.0, 0.84, smoothstep(float(EV["foam_cushion_peak"]), float(EV["bullet_dead_stop"] + 24), f))

    if f <= EV["foam_cushion_peak"]:
        foam_dent = smoothstep(float(EV["net_stretch_peak"] - 65), float(EV["foam_cushion_peak"]), f)
    else:
        foam_dent = lerp(1.0, 0.72, smoothstep(float(EV["foam_cushion_peak"]), float(EV["bullet_dead_stop"] + 24), f))

    return {
        "x": bx,
        "y": STAGE2_IMPACT_YZ[0],
        "z": STAGE2_IMPACT_YZ[1],
        "spin_deg": spin_deg,
        "mush_mid": mush_mid,
        "mush_flat": mush_flat,
        "tear_l1": tear_l1,
        "tear_l2": tear_l2,
        "tear_l3": tear_l3,
        "dent_l4": dent_l4,
        "net_stretch": net_stretch,
        "foam_dent": foam_dent,
    }


def target_body_recoil_at(f: float) -> tuple[float, float, float]:
    """Crisp realistic chest jolt on Beat 2B impact (f=255) & Beat 6 vest punch (f=1274)."""
    f_b2_end = float(BEATS["beat2_bullet_hit"][1])  # 294.0
    if EV["vest_chest_hit"] <= f <= f_b2_end:
        u = smoothstep(float(EV["vest_chest_hit"]), f_b2_end - 6.0, f)
        return (0.042 * u, 0.014 * u, -0.010 * u)
    # Beat 6 real-speed blunt punch recoil & heroic recovery
    if f < EV["defender_punch"]:
        return (0.0, 0.0, 0.0)
    if f <= EV["defender_punch"] + 20.0:
        u = smoothstep(float(EV["defender_punch"]), float(EV["defender_punch"] + 13.0), f)
        return (0.072 * u, 0.018 * u, -0.016 * u)
    u_rec = 1.0 - smoothstep(float(EV["defender_punch"] + 20.0), float(EV["defender_punch"] + 74.0), f)
    return (0.072 * u_rec, 0.018 * u_rec, -0.016 * u_rec)


def heroic_slug_throw_offset_at(f: float) -> tuple[float, float, float, float, float, float]:
    """
    Ballistic throw displacement (dx, dy, dz) + tumble (rx, ry, rz deg) after EV['slug_flick'] (f=1565):
    Flattened copper bullet flings heroically forward-left & toward camera lens out of frame!
    """
    f0 = float(EV["slug_flick"])
    if f <= f0:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    dt = (f - f0) / float(FPS)
    # Tossed briskly to viewer's left (-X) and toward camera (-Y) with cinematic parabolic arc!
    dx = -1.78 * dt
    dy = -1.05 * dt
    dz = 0.85 * dt - 2.65 * dt * dt
    rx = 820.0 * dt
    ry = 620.0 * dt
    rz = 960.0 * dt
    return (dx, dy, dz, rx, ry, rz)
