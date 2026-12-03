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
AUDIO_VERSION = "v5.0"
FPS = 60
DURATION_S = 26.5
TOTAL_FRAMES = int(round(DURATION_S * FPS))  # 1590 frames

# 12 High-Priority V7 Visual QA Check Frames (covers EVERY V7 user upgrade!)
QA_KEY_FRAMES: tuple[int, ...] = (
    18,    # Q1: Wide 3/4 Gun + Front-On Officer aligned directly with bullet path
    36,    # Q2: Gunfire + true FACS fearful wide eyes, knitted inner brows & open terror gasp!
    130,   # Q3: Bullet-tail chase cam — spinning copper bullet + genuinely terrified Officer face!
    258,   # Q4: Bullet STRIKES POLICE vest — real torn Cordura crater + golden Kevlar peek + sparks!
    330,   # Q5: Same POLICE jacket opening in 3D as Officer dissolves cleanly out behind it!
    460,   # Q6: 6 SAPI layers (L1 POLICE carrier -> L2-L4 Kevlar -> L5 net -> L6 3D cellular pad) + sleek labels!
    905,   # Q7: Copper mushroom flower flattened on Layer 4 Kevlar
    1140,  # Q8: Mushroomed slug stopped in L5 net cone + L6 3D cellular trauma pad cushion
    1268,  # Q9: Beat 6A — visible torn smoking vest crater on POLICE chest with lodged flattened slug!
    1388,  # Q10: Beat 6B — Officer lifting flattened slug right into open mouth to swallow!
    1450,  # Q11: Beat 6C — muffled internal belly blast bulge + warm vest glow + comical mouth smoke puff!
    1540,  # Q12: Beat 6D — hilarious bewildered confused awkward half-smile hero close-up!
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
# 2. Story Beats, Sub-Shots & Exact Event Frames (60 fps — Exact 1590 Frames / 26.5s)
# ─────────────────────────────────────────────────────────────────────────────
BEATS: dict[str, tuple[int, int]] = {
    "beat1_shoot_wide": (1, 144),        # 0.0-2.4s: Front-on Gun + Officer fire -> whip into bullet chase
    "beat2_bullet_hit": (145, 294),      # 2.4-4.9s: Spinning bullet -> DIRECT HIT + torn vest crater!
    "beat3_layers_labels": (295, 582),   # 4.9-9.7s: Same POLICE jacket opens in 3D -> 6 layers + sleek labels
    "beat4_tear_mushroom": (583, 954),   # 9.7-15.9s: Line-wise L1->L2->L3 tear + L4 copper mushroom
    "beat5_net_stop": (955, 1206),       # 15.9-20.1s: L5 Kevlar net catch + L6 cellular pad dead stop (ZERO GAP!)
    "beat6_hero_throw": (1207, 1590),    # 20.1-26.5s: Vest crater -> pluck -> swallow -> belly blast -> confused smile!
}

SUB_SHOTS: dict[str, tuple[int, int]] = {
    "1A_gun_aim_fire": (1, 54),          # Wide 3/4 Gloved P320 + Front-on SWAT Officer + gunfire
    "1B_wide_officer": (55, 144),        # Whip around smoking muzzle into low bullet-tail chase
    "2A_bullet_spin": (145, 238),        # Spinning 9mm copper bullet rushing straight into Officer chest
    "2B_vest_impact": (239, 294),        # Real torn Cordura crater + Kevlar peek + sparks on POLICE vest!
    "3A_layers_open": (295, 445),        # Same POLICE jacket opens in 3D as body exits + layers split
    "3B_layers_labels": (446, 582),      # Parallax showcase of 6 layers + sleek voice-synced capsule labels
    "4A_tear_l1_l2": (583, 768),         # Bullet tearing Layer 1 (Nylon) & Layer 2 (Kevlar 1)
    "4B_tear_l3": (769, 854),            # Bullet tearing Layer 3 (Kevlar 2) & starting to flatten
    "4C_mushroom_cu": (855, 954),        # Hero close-up: copper mushroom flower on Layer 4 Kevlar
    "5A_net_stretch": (955, 1086),       # Angled view: mushroom bullet caught in stretching Kevlar net
    "5B_foam_dead_stop": (1087, 1206),   # Dead stop: trapped mushroom bullet + 3D cellular trauma pad cushion
    "6A_vest_punch": (1207, 1284),       # Officer absorbs punch + visible torn smoking crater & lodged slug
    "6B_hero_pluck": (1285, 1416),       # Plucks flattened slug from torn vest, lifts to mouth & swallows!
    "6C_hero_flick": (1417, 1590),       # Muffled internal belly blast + mouth smoke puff -> confused smile!
}

EV: dict[str, int] = {
    "trigger_pull": 30,
    "gunshot": 33,
    "slide_max_back": 38,
    "slide_return": 46,
    "shell_eject_start": 35,
    "shell_eject_end": 140,
    "vest_chest_hit": 255,         # Direct hit + torn Cordura crater on Officer's black vest in Beat 2B!
    "vest_hit_spark_end": 292,
    "layers_split_start": 306,
    "layers_split_full": 392,
    "labels_appear": 362,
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
    "net_stretch_peak": 1098,
    "foam_cushion_peak": 1140,
    "bullet_dead_stop": 1162,
    "bgm_silence_start": 844,      # 333ms pre-mushroom impact silence!
    "bgm_resume": 864,
    "defender_punch": 1218,        # Beat 6A chest punch (right after 20.10s cut!)
    "slug_reach_start": 1288,      # Gloved hand reaches up to torn chest crater
    "slug_pluck": 1336,            # Plucks flattened copper slug out of torn POLICE vest crater!
    "slug_inspect_peak": 1362,     # Brief curious glance at flattened slug
    "slug_mouth": 1386,            # Raises flattened slug right into open mouth!
    "slug_swallow": 1404,          # Head tilts slightly back & swallows bullet (GULP!)
    "slug_flick": 1434,            # Alias -> belly_blast frame for downstream audio/hand compat
    "belly_blast": 1434,           # Muffled internal belly blast! (torso bulge + warm vest glow)
    "smoke_puff": 1444,            # Comical tiny grey-white smoke puff wisps out of lips!
    "confused_smile": 1505,        # Tilted-head puzzled eyebrow + bewildered awkward half-smile!
    "slug_throw_end": 1404,        # Slug hidden cleanly inside mouth right on swallow!
}

# ─────────────────────────────────────────────────────────────────────────────
# 3. Tight 26.5s Broadcast US English Script (ZERO Beat 5->6 Dead Air!)
# ─────────────────────────────────────────────────────────────────────────────
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "beat1",
        "start_s": 0.08,
        "end_s": 2.34,
        "rate": "+6%",
        "text": "Fire a nine-millimeter at a bulletproof vest,",
    },
    {
        "id": "beat2",
        "start_s": 2.46,
        "end_s": 4.82,
        "rate": "+6%",
        "text": "and it slams the chest at eight hundred miles an hour.",
    },
    {
        "id": "beat3",
        "start_s": 4.98,
        "end_s": 9.58,
        "rate": "+5%",
        "text": "Inside aren't steel plates — just tough nylon, woven Kevlar, a catch net, and foam.",
    },
    {
        "id": "beat4",
        "start_s": 9.76,
        "end_s": 15.72,
        "rate": "+6%",
        "text": "The spinning round tears the outer shell and Kevlar sheets, until ultra-strong fibers crush its copper nose into a mushroom.",
    },
    {
        "id": "beat5",
        "start_s": 15.90,
        "end_s": 19.90,
        "rate": "+5%",
        "text": "Now wide and blunt, the Kevlar net catches it, while trauma foam stops it dead.",
    },
    {
        "id": "beat6",
        "start_s": 20.15,
        "end_s": 23.00,
        "rate": "+4%",
        "text": "You just feel a heavy punch — then pull the flattened slug right off.",
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# 4. World Coordinates (Stage 1: Front-On Bullet Lineup | Stage 2: Same-Jacket 6-Layer Cutaway)
# ─────────────────────────────────────────────────────────────────────────────
TARGET_POS: tuple[float, float, float] = (0.48, -0.14, 0.0)
TARGET_FWD_XY: tuple[float, float] = (-0.94, -0.34)  # Squared directly facing incoming +X bullet (20° 3/4 cam readability)
TARGET_HEIGHT_M: float = 1.80
TARGET_CHEST_HIT: tuple[float, float, float] = (0.37, -0.14, 1.32)
TARGET_EYES_REST: tuple[float, float, float] = (0.43, -0.14, 1.64)
TARGET_MOUTH_REST: tuple[float, float, float] = (0.405, -0.14, 1.565)

SHOOTER_POS: tuple[float, float, float] = (-0.98, 0.02, 0.0)
SHOOTER_FWD_XY: tuple[float, float] = (1.0, 0.0)

# P320 positioned in foreground-left pointing +X dead-center at TARGET_CHEST_HIT (y=-0.14)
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
        "label": "3D Cellular Trauma Pad",
        "closed_dx": 0.026,
        "open_dx": 0.115,
        "thickness": 0.0160,
        "width_y": 0.21,
        "height_z": 0.22,
        "kind": "foam",
    },
)

# 4 Sleek Modern Rounded-Capsule 3D Callout Labels (Title Case + Numbered Dot + Voice-Synced Staggered Pop-In!)
LAYER_LABEL_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "LBL_Nylon",
        "num": "1",
        "text": "Nylon Shell",
        "sub": "Outer Carrier",
        "layer_indices": (0,),
        "plaque_dx": -0.142,
        "plaque_dz": 0.162,
        "pin_target_dx": -0.105,
        "appear_frame": 362,
        "accent": "silver",
    },
    {
        "id": "LBL_Kevlar",
        "num": "2",
        "text": "Woven Kevlar",
        "sub": "3x Aramid Sheets",
        "layer_indices": (1, 2, 3),
        "plaque_dx": -0.026,
        "plaque_dz": 0.224,
        "pin_target_dx": -0.021,
        "appear_frame": 412,
        "accent": "gold",
    },
    {
        "id": "LBL_Net",
        "num": "3",
        "text": "Catch Net",
        "sub": "Energy Web",
        "layer_indices": (4,),
        "plaque_dx": 0.058,
        "plaque_dz": 0.162,
        "pin_target_dx": 0.065,
        "appear_frame": 452,
        "accent": "cyan",
    },
    {
        "id": "LBL_Foam",
        "num": "4",
        "text": "Trauma Pad",
        "sub": "3D Cellular Foam",
        "layer_indices": (5,),
        "plaque_dx": 0.142,
        "plaque_dz": 0.224,
        "pin_target_dx": 0.115,
        "appear_frame": 496,
        "accent": "lime",
    },
)


# ─────────────────────────────────────────────────────────────────────────────
# 5. Deterministic Math & Kinematics Helpers (re-exported from vest_kinematics)
# ─────────────────────────────────────────────────────────────────────────────
from vest_kinematics import (  # noqa: E402, F401
    beat_span,
    clamp,
    ev_s,
    explode_factor_at,
    glock_recoil_at,
    heroic_slug_throw_offset_at,
    layer_world_x_at,
    lerp,
    lerp3,
    shell_casing_world_at,
    smoothstep,
    stage1_bullet_world_at,
    stage2_bullet_state_at,
    target_body_recoil_at,
)

