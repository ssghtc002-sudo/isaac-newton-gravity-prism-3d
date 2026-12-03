"""
vest_contract.py — Pure-Python Single Source of Truth (SSOT)
Episode: `how-bulletproof-vest-works` V2 Director's Cut — "How a Bulletproof Vest Works"

Exact User-Directed Flow (36.0s, 2160 frames @ 60fps -> 864 frames @ 24fps):
  - Beat 1 (0.0-2.8s): Realistic 4K Blendkit Glock 9mm gripped tightly in hand -> gunshot ->
      bold 2.85x copper bullet flies toward AAA 4K Blendkit Officer in black bulletproof vest.
  - Beat 2 (2.8-5.8s): Clean spinning 9mm copper bullet rushes in & DIRECTLY STRIKES the
      Officer's bulletproof vest chest (f=305) with impact jolt + spark puff.
  - Beat 3 (5.8-11.0s): Character vanishes -> 6 bulletproof vest layers cleanly split open in 3D
      with crisp readable 3D labels + leader pins (`1. OUTER NYLON`, `2-4. WOVEN KEVLAR`,
      `5. CATCH MESH`, `6. TRAUMA FOAM`).
  - Beat 4 (11.0-19.0s): Labels hide -> bold 2.15x copper bullet tears L1 -> L2 -> L3 line-wise,
      then smashes into L4 flattening into an iconic copper mushroom flower.
  - Beat 5 (19.0-25.0s): Flattened bullet caught in L5 braided Kevlar net cone + L6 Trauma Foam
      cushioning to a complete dead stop (both mushroom bullet & stretched net clearly visible).
  - Beat 6 (25.0-36.0s): Officer returns -> absorbs vest punch -> gloved right hand reaches up,
      plucks the big flattened copper slug right off his vest (f=1735), holds it heroically,
      and flicks/throws it away in badass action-hero style (f=1875)!
"""
from __future__ import annotations

import math
from typing import Any

# ─────────────────────────────────────────────────────────────────────────────
# 1. Core Specs & Version
# ─────────────────────────────────────────────────────────────────────────────
EPISODE_SLUG = "how-bulletproof-vest-works"
EPISODE_TITLE = "How a Bulletproof Vest Works"
AUDIO_VERSION = "v2.0"
FPS = 60
DURATION_S = 36.0
TOTAL_FRAMES = int(round(DURATION_S * FPS))  # 2160 frames

# 12 High-Priority Visual QA Check Frames (covers EVERY V3 user requirement!)
QA_KEY_FRAMES: tuple[int, ...] = (
    24,    # Q1: Photoreal tactical handgun + zero-clip locked hand grip (index on trigger)
    44,    # Q2: Dramatic gunfire — volumetric muzzle flame, orange light glow, slide blowback, shell eject!
    155,   # Q3: Bullet-tail chase cam — BIG spinning copper bullet foreground + Officer clearly visible ahead!
    245,   # Q4: Bullet-tail chase closing in fast — spinning bullet + shocked Officer & POLICE vest crystal clear!
    308,   # Q5: Bullet DIRECTLY STRIKES Officer's black POLICE vest chest + spark/dust burst!
    520,   # Q6: Officer vanished — 6 vest-shaped ballistic armor layers split open + crisp welded 3D labels + poised bullet!
    760,   # Q7: Bullet tearing Layer 1 (Curved Tactical Cordura) + Layer 2 (Kevlar) line-wise
    935,   # Q8: Bullet tearing Layer 3 (Kevlar 2) with golden frayed petals
    1075,  # Q9: Hero macro — flattened mushroomed copper flower pressed into Layer 4 Kevlar
    1335,  # Q10: Flattened copper bullet caught in L5 Kevlar net cone + L6 Trauma Foam cushion
    1735,  # Q11: Exact 0.000mm contact grab — Officer's gloved fingers pinching the lodged slug RIGHT OFF his vest!
    1895,  # Q12: Heroic flick/throw — gloved hand flicking flattened copper slug across frame with cool hero gaze!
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
# 2. Story Beats, Sub-Shots & Exact Event Frames (60 fps)
# ─────────────────────────────────────────────────────────────────────────────
BEATS: dict[str, tuple[int, int]] = {
    "beat1_shoot_wide": (1, 168),        # 0.0-2.8s: 4K Glock + hand grip fire -> wide shot Officer
    "beat2_bullet_hit": (169, 348),      # 2.8-5.8s: Spinning bullet macro -> DIRECT HIT on Officer's vest!
    "beat3_layers_labels": (349, 660),   # 5.8-11.0s: Character vanishes -> 6 vest parts + 3D labels
    "beat4_tear_mushroom": (661, 1140),  # 11.0-19.0s: Line-wise L1->L2->L3 tear + L4 copper mushroom
    "beat5_net_stop": (1141, 1500),      # 19.0-25.0s: L5 Kevlar net cone catch + L6 foam dead stop
    "beat6_hero_throw": (1501, 2160),    # 25.0-36.0s: Officer returns -> vest punch -> heroic pluck & flick!
}

SUB_SHOTS: dict[str, tuple[int, int]] = {
    "1A_gun_aim_fire": (1, 66),          # 4K Glock + tight hand grip firing
    "1B_wide_officer": (67, 168),        # Wide front 3/4: Glock left, Officer right, BIG bullet flying
    "2A_bullet_spin": (169, 282),        # Clean BIG spinning 9mm copper bullet macro
    "2B_vest_impact": (283, 348),        # Bullet STRIKES Officer's black bulletproof vest chest!
    "3A_layers_open": (349, 510),        # Character gone -> 6 layers sliding apart + labels popping up
    "3B_layers_labels": (511, 660),      # Smooth showcase orbit of 6 layers + all 4 top labels
    "4A_tear_l1_l2": (661, 885),         # Bullet tearing Layer 1 (Nylon) & Layer 2 (Kevlar 1)
    "4B_tear_l3": (886, 1005),           # Bullet tearing Layer 3 (Kevlar 2) & starting to flatten
    "4C_mushroom_cu": (1006, 1140),      # Hero close-up: copper mushroom flower on Layer 4 Kevlar
    "5A_net_stretch": (1141, 1320),      # Angled view: mushroom bullet caught in stretching Kevlar net
    "5B_foam_dead_stop": (1321, 1500),   # Dead stop: trapped mushroom bullet + foam cushion bulge
    "6A_vest_punch": (1501, 1640),       # Officer returns, takes vest punch & steadies heroically
    "6B_hero_pluck": (1641, 1850),       # Gloved right hand plucks flattened copper slug off vest & holds it
    "6C_hero_flick": (1851, 2160),       # Heroic wrist flick throwing slug away + badass hero finish!
}

EV: dict[str, int] = {
    "trigger_pull": 38,
    "gunshot": 41,
    "slide_max_back": 46,
    "slide_return": 54,
    "shell_eject_start": 43,
    "shell_eject_end": 165,
    "vest_chest_hit": 305,         # Direct hit on Officer's black vest in Beat 2B!
    "vest_hit_spark_end": 344,
    "layers_split_start": 362,
    "layers_split_full": 450,
    "labels_appear": 415,
    "labels_hide": 656,
    "layers_settle_impact": 660,
    "hit_l1": 715,
    "exit_l1": 755,
    "hit_l2": 805,
    "exit_l2": 850,
    "hit_l3": 905,
    "exit_l3": 958,
    "hit_l4_mushroom_start": 1008,
    "mushroom_peak": 1110,
    "hit_l5_net_start": 1145,
    "net_stretch_peak": 1345,
    "foam_cushion_peak": 1395,
    "bullet_dead_stop": 1418,
    "bgm_silence_start": 995,
    "bgm_resume": 1018,
    "defender_punch": 1515,
    "slug_reach_start": 1645,
    "slug_pluck": 1735,            # Right hand pinches flattened copper slug right off black vest!
    "slug_inspect_peak": 1805,     # Holds flattened slug heroically in view
    "slug_flick": 1875,            # Heroic wrist flick launches flattened copper slug out of frame!
    "slug_throw_end": 1985,
}

# ─────────────────────────────────────────────────────────────────────────────
# 3. Updated Clean US English Script (36.0s Voiceover SSOT)
# ─────────────────────────────────────────────────────────────────────────────
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "beat1",
        "start_s": 0.15,
        "end_s": 2.80,
        "rate": "+4%",
        "text": "If you shoot a bullet at a bulletproof vest, it looks like it should punch straight through.",
    },
    {
        "id": "beat2",
        "start_s": 3.05,
        "end_s": 5.75,
        "rate": "+2%",
        "text": "A nine-millimeter round slams straight into the jacket at over eight hundred miles an hour.",
    },
    {
        "id": "beat3",
        "start_s": 6.00,
        "end_s": 10.90,
        "rate": "+1%",
        "text": "Inside the vest aren't solid steel plates. It's outer nylon, tightly woven Kevlar sheets, a catch mesh, and soft trauma foam.",
    },
    {
        "id": "beat4",
        "start_s": 11.20,
        "end_s": 18.85,
        "rate": "+1%",
        "text": "On impact, the spinning bullet rips through the outer fabric and tears the first Kevlar layers one by one, until those ultra-strong fibers crush the copper nose flat like a mushroom.",
    },
    {
        "id": "beat5",
        "start_s": 19.15,
        "end_s": 24.85,
        "rate": "+0%",
        "text": "Now wide and blunt, it gets caught in the Kevlar net, stretching the fibers and spreading the force until the trauma foam cushions it to a dead stop.",
    },
    {
        "id": "beat6",
        "start_s": 25.25,
        "end_s": 34.80,
        "rate": "-2%",
        "text": "You'll feel a serious punch, maybe even a bruise, but the vest catches the slug cold, letting you brush it right off.",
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
    if f < f0:
        return (*GUN_EJECT_PORT, 0.0, 0.0, 0.0)
    if f <= 66.0:
        dt = (f - f0) / FPS
    else:
        dt = (66.0 - f0) / FPS + ((f - 66.0) / FPS) * 0.16
    x = GUN_EJECT_PORT[0] - 0.14 * dt
    y = GUN_EJECT_PORT[1] - 0.24 * dt
    z = GUN_EJECT_PORT[2] + 0.56 * dt - 1.65 * dt * dt
    rx = 22.0 + 980.0 * dt
    ry = -15.0 + 740.0 * dt
    rz = 35.0 + 620.0 * dt
    return (x, y, z, rx, ry, rz)


def stage1_bullet_world_at(f: float) -> tuple[float, float, float, float]:
    """
    Stage 1 bold 2.85x spinning 9mm bullet trajectory:
      - f=41..66: Exits Glock muzzle cleanly
      - f=67..168: Flies across open air toward Officer's chest (wide shot)
      - f=169..305: Spinning macro flight rushing straight into TARGET_CHEST_HIT!
      - f=305..348: DIRECT HIT embedded right against Officer's black vest chest!
    """
    if f < EV["gunshot"]:
        return (GUN_MUZZLE_POS[0] - 0.04, GUN_MUZZLE_POS[1], GUN_MUZZLE_POS[2], 0.0)
    if f <= 66.0:
        u = smoothstep(EV["gunshot"], 66.0, f)
        x = lerp(GUN_MUZZLE_POS[0], -0.15, u)
    elif f <= 168.0:
        u = (f - 66.0) / (168.0 - 66.0)
        x = lerp(-0.15, 0.06, u)
    elif f <= float(EV["vest_chest_hit"]):
        u = (f - 168.0) / (float(EV["vest_chest_hit"]) - 168.0)
        x = lerp(0.06, TARGET_CHEST_HIT[0] + 0.008, u)
    else:
        # Driven slightly into outer vest surface during freeze/recoil on Beat 2B!
        u = smoothstep(float(EV["vest_chest_hit"]), 348.0, f)
        x = lerp(TARGET_CHEST_HIT[0] + 0.008, TARGET_CHEST_HIT[0] + 0.024, u)
    spin_deg = (min(f, float(EV["vest_chest_hit"]) + 10.0) - EV["gunshot"]) * 28.0
    u_z = smoothstep(float(EV["gunshot"]), 180.0, f)
    z = lerp(GUN_MUZZLE_POS[2], TARGET_CHEST_HIT[2], u_z)
    return (x, TARGET_CHEST_HIT[1], z, spin_deg)


def explode_factor_at(f: float) -> float:
    """
    Layer separation factor [0.0..1.0]:
      - 349..362: closed (0.0)
      - 362..450: smoothly opens to 1.0 (full 3D exploded showcase with labels)
      - 450..610: holds wide open at 1.0 for label inspection
      - 610..662: settles smoothly to 0.78 (wide clear cutaway spacing for tearing & net stop!)
      - 662..1500: holds steady at 0.78 throughout Beat 4 & Beat 5
    """
    if f < EV["layers_split_start"]:
        return 0.0
    if f <= EV["layers_split_full"]:
        return smoothstep(EV["layers_split_start"], EV["layers_split_full"], f)
    if f <= 610.0:
        return 1.0
    if f <= 662.0:
        return lerp(1.0, 0.78, smoothstep(610.0, 662.0, f))
    return 0.78


def layer_world_x_at(layer_index: int, f: float) -> float:
    spec = LAYER_SPECS[layer_index]
    ef = explode_factor_at(f)
    return STAGE2_ORIGIN[0] + lerp(spec["closed_dx"], spec["open_dx"], ef)


def stage2_bullet_state_at(f: float) -> dict[str, float]:
    """
    Deterministic Stage 2 bold 2.15x bullet trajectory, axial spin, progressive mushrooming [0..1],
    and per-layer tear / net-stretch / foam-cushion weights!
    """
    x_l1 = layer_world_x_at(0, float(EV["hit_l1"]))
    x_l2 = layer_world_x_at(1, float(EV["hit_l2"]))
    x_l3 = layer_world_x_at(2, float(EV["hit_l3"]))
    x_l4 = layer_world_x_at(3, float(EV["hit_l4_mushroom_start"]))
    x_l5 = layer_world_x_at(4, float(EV["hit_l5_net_start"]))
    x_l6 = layer_world_x_at(5, float(EV["foam_cushion_peak"]))

    if f < 660.0:
        bx = x_l1 - 0.14
        spin_deg = 0.0
    elif f <= EV["hit_l1"]:
        u = (f - 660.0) / (EV["hit_l1"] - 660.0)
        bx = lerp(x_l1 - 0.090, x_l1 - 0.002, u)
        spin_deg = (f - 660.0) * 28.0
    elif f <= EV["hit_l2"]:
        u = (f - EV["hit_l1"]) / (EV["hit_l2"] - EV["hit_l1"])
        bx = lerp(x_l1 - 0.002, x_l2 - 0.002, u)
        spin_deg = 55.0 * 28.0 + (f - EV["hit_l1"]) * 24.0
    elif f <= EV["hit_l3"]:
        u = (f - EV["hit_l2"]) / (EV["hit_l3"] - EV["hit_l2"])
        bx = lerp(x_l2 - 0.002, x_l3 - 0.002, u)
        spin_deg = 55.0 * 28.0 + 90.0 * 24.0 + (f - EV["hit_l2"]) * 18.0
    elif f <= EV["hit_l4_mushroom_start"]:
        u = (f - EV["hit_l3"]) / (EV["hit_l4_mushroom_start"] - EV["hit_l3"])
        bx = lerp(x_l3 - 0.002, x_l4 - 0.003, u)
        spin_deg = 55.0 * 28.0 + 90.0 * 24.0 + 100.0 * 18.0 + (f - EV["hit_l3"]) * 12.0
    elif f <= EV["hit_l5_net_start"]:
        # Flattening hard against Layer 4 -> pushing into Layer 5 catch net
        u = smoothstep(EV["hit_l4_mushroom_start"], EV["hit_l5_net_start"], f)
        bx = lerp(x_l4 - 0.003, x_l5 - 0.004, u)
        spin_deg = 6736.0 + (f - EV["hit_l4_mushroom_start"]) * 6.0 * (1.0 - 0.65 * u)
    elif f <= EV["foam_cushion_peak"]:
        # Pushing deeply into Layer 5 Kevlar net cone -> cushioning against Layer 6 foam!
        u = smoothstep(EV["hit_l5_net_start"], EV["foam_cushion_peak"], f)
        bx = lerp(x_l5 - 0.004, x_l6 - 0.006, u)
        spin_deg = 7200.0 + 180.0 * (1.0 - (1.0 - u) * (1.0 - u))
    elif f <= EV["bullet_dead_stop"] + 28.0:
        # Subtle elastic rebound (5mm) from foam + Kevlar net, then dead stop!
        u = smoothstep(EV["foam_cushion_peak"], EV["bullet_dead_stop"] + 28.0, f)
        bx = lerp(x_l6 - 0.006, x_l6 - 0.012, u)
        spin_deg = 7380.0
    else:
        bx = x_l6 - 0.012
        spin_deg = 7380.0

    mush_mid = smoothstep(EV["hit_l3"] + 15, EV["hit_l4_mushroom_start"] + 35, f)
    mush_flat = smoothstep(EV["hit_l4_mushroom_start"] + 8, EV["mushroom_peak"], f)

    tear_l1 = smoothstep(EV["hit_l1"] - 4, EV["exit_l1"] + 6, f)
    tear_l2 = smoothstep(EV["hit_l2"] - 4, EV["exit_l2"] + 6, f)
    tear_l3 = smoothstep(EV["hit_l3"] - 4, EV["exit_l3"] + 8, f)
    dent_l4 = smoothstep(EV["hit_l4_mushroom_start"] - 4, EV["mushroom_peak"] + 10, f)

    if f <= EV["foam_cushion_peak"]:
        net_stretch = smoothstep(EV["hit_l5_net_start"] - 6, EV["foam_cushion_peak"], f)
    else:
        net_stretch = lerp(1.0, 0.84, smoothstep(EV["foam_cushion_peak"], EV["bullet_dead_stop"] + 28.0, f))

    if f <= EV["foam_cushion_peak"]:
        foam_dent = smoothstep(EV["net_stretch_peak"] - 80, EV["foam_cushion_peak"], f)
    else:
        foam_dent = lerp(1.0, 0.72, smoothstep(EV["foam_cushion_peak"], EV["bullet_dead_stop"] + 28.0, f))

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
    """Crisp realistic chest jolt on Beat 2B impact (f=305) & Beat 6 vest punch (f=1515)."""
    # Beat 2B direct hit jolt (f=305..348)
    if EV["vest_chest_hit"] <= f <= 348.0:
        u = smoothstep(EV["vest_chest_hit"], 340.0, f)
        return (0.042 * u, 0.014 * u, -0.010 * u)
    # Beat 6 real-speed blunt punch recoil & heroic recovery
    if f < EV["defender_punch"]:
        return (0.0, 0.0, 0.0)
    if f <= EV["defender_punch"] + 24.0:
        u = smoothstep(EV["defender_punch"], EV["defender_punch"] + 15.0, f)
        return (0.072 * u, 0.018 * u, -0.016 * u)
    u_rec = 1.0 - smoothstep(EV["defender_punch"] + 24.0, EV["defender_punch"] + 88.0, f)
    return (0.072 * u_rec, 0.018 * u_rec, -0.016 * u_rec)


def heroic_slug_throw_offset_at(f: float) -> tuple[float, float, float, float, float, float]:
    """
    Ballistic throw displacement (dx, dy, dz) + tumble (rx, ry, rz deg) after EV['slug_flick'] (f=1875):
    Flattened copper bullet flings heroically forward-left & slightly up past camera out of frame!
    """
    f0 = float(EV["slug_flick"])
    if f <= f0:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    dt = (f - f0) / float(FPS)
    # Tossed briskly to viewer's left (-X) and slightly toward camera (-Y) with cinematic parabolic arc
    dx = -1.65 * dt
    dy = -0.85 * dt
    dz = 0.82 * dt - 2.60 * dt * dt
    rx = 720.0 * dt
    ry = 540.0 * dt
    rz = 880.0 * dt
    return (dx, dy, dz, rx, ry, rz)
