"""
bpj_contract.py — Pure-Python Single Source of Truth (SSOT) for
`bulletproof-jacket-v17`: "How 1 Inch of Armor Stops an AK-47 Bullet"
(V17 Real-Asset & Native-4K Standard: 60 fps, 2280 frames, 38.0 s, 9:16 Portrait).

STRICT ZERO-`bpy` MODULE — imported by all 3D builders, audio scripts,
camera choreography, and pure-Python framing verification (`verify_framing.py`).
"""
from __future__ import annotations

import math
from typing import Any

# ── Episode Identity & Core Timeline Constants ──
EPISODE_SLUG = "bulletproof-jacket-v17"
SAFE_NAME = "bulletproof_jacket_v17"
EPISODE_TITLE = "How 1 Inch of Armor Stops an AK-47 Bullet"
AUDIO_VERSION = "v17.1"

FPS = 60
DURATION_S = 38.0
TOTAL_FRAMES = 2280

# 9:16 Portrait Render & Blender VERTICAL Camera Sensor Constants
RES_W = 1080
RES_H = 1920
ASPECT_W_OVER_H = RES_W / float(RES_H)  # 0.5625 (9/16)
SENSOR_FIT = "VERTICAL"
SENSOR_W_MM = 36.0
SENSOR_H_EFF_MM = 36.0
SENSOR_W_EFF_MM = SENSOR_H_EFF_MM * ASPECT_W_OVER_H  # 20.25 mm

# ── Verified V17 Real-Asset Catalog Registry (`src/cc0_assets.py`) ──
ASSET_IDS: dict[str, str] = {
    "hero_defender_blendkit": "b176584e-0412-4876-80b2-1143545e09b6",      # PKO Studio 4K Rigify SWAT/Police Officer (141k faces)
    "shooter_soldier_blendkit": "cd70a399-0cc5-4829-85f6-902239bd6bcb",    # PKO Studio 4K Rigify Tactical Soldier (152k faces)
    "ak47_blendkit": "2fc872a8-9b94-48d4-acb7-748991c98b1f",               # Blendkit AK-47 (32k faces)
    "ak47_blendkit_fallback": "e549b9bd-84fb-40ae-b045-d1a9892bab9b",      # Blendkit AK-47 High-Poly (258k faces)
    "pistol_9mm_blendkit": "4f000bdf-e84f-4f94-a880-c105f9ad4560",         # Blendkit 9mm Parabellum cartridge
    "chef_knife_blendkit": "9382faab-cff6-436f-8680-3acf49139fa2",         # Blendkit Steel Chef Knife
    "heart_hra": "3d-vh-m-heart",                                          # NIH HuBMAP Male Heart (.glb)
    "lung_left_hra": "3d-vh-m-lung-left",                                  # NIH HuBMAP Male Left Lung (.glb)
    "lung_right_hra": "3d-vh-m-lung-right",                                # NIH HuBMAP Male Right Lung (.glb)
    "hdri_stage1": "sunset_in_the_chalk_quarry",                           # Golden-Hour Outdoor EXR
    "hdri_stage1_fallback": "kloppenheim_06_puresky",
    "hdri_stage2": "studio_small_09",                                      # Crisp Macro Specular Studio EXR
    "ground_pbr": "stony_dirt_path",                                       # Poly Haven 2K/4K Desert Dirt PBR
}

# ── 6-Beat & 13-Sub-Shot Frame Windows (inclusive, 2280 frames = 38.0 s) ──
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 300),        # 0.00–5.00s:  AK-47 Muzzle Blast -> Soldier Brace -> 1-Inch Beating Heart Peephole
    "beat2": (301, 750),      # 5.00–12.50s: Bullet-Ride Entry -> 36-Shard Ceramic Shatter ("Penny on Train Tracks")
    "beat3": (751, 1182),     # 12.50–19.70s: 30-Ply Golden Kevlar Shockwaves -> Catcher's Mitt Stop (3000->0 RPM)
    "beat4": (1183, 1608),    # 19.70–26.80s: 350ms Heartbeat Silence -> Sledgehammer 38mm Bulge vs Ribs & Trauma Foam
    "beat5": (1609, 2040),    # 26.80–34.00s: Plate Lifts -> Soft Kevlar Catches 9mm -> Kitchen Knife Slips Between Threads
    "beat6": (2041, 2280),    # 34.00–38.00s: Real-Speed Survivor Bullet-Pluck & Smirk -> Seamless Whip-Pan Loop
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A": (1, 84),            # 0.00–1.40s: AK-47 barrel/muzzle blast macro (85mm, f/1.8)
    "1B": (85, 186),          # 1.40–3.10s: Front-3/4 Hero Defender bracing in golden-hour dust (62mm, f/2.0)
    "1C": (187, 300),         # 3.10–5.00s: Bullet kisses vest + live chest X-Ray Peephole showing heart 25mm away (88mm, f/2.2)
    "2A": (301, 492),         # 5.00–8.20s: Stage 2 bullet-POV dive tearing past Cordura into Ceramic plate (95mm, f/2.8)
    "2B": (493, 750),         # 8.20–12.50s: 36-shard Voronoi ceramic shatter flattens sharp rifle tip (92mm, f/3.2)
    "3A": (751, 972),         # 12.50–16.20s: Flattened coin hits 30-ply Golden Kevlar; golden shockwaves race sideways (96mm, f/2.8)
    "3B": (973, 1182),        # 16.20–19.70s: Rear-3/4 catcher's-mitt cone kills spin 3000 -> 0 RPM (82mm, f/3.2)
    "4A": (1183, 1350),       # 19.70–22.50s: CLIMAX 350ms BGM MUTE — sledgehammer bulge surges toward sternum & heart (78mm, f/3.2)
    "4B": (1351, 1608),       # 22.50–26.80s: Trauma foam spreads shockwave safely under 44mm (capped at 38mm) (80mm, f/3.5)
    "5A": (1609, 1812),       # 26.80–30.20s: Ceramic lifts upward; 9mm pistol bullet caught cleanly by soft Kevlar (100mm, f/2.8)
    "5B": (1813, 2040),       # 30.20–34.00s: Ultra-macro: Steel Chef Knife parts golden yarns and slides through (110mm, f/2.4)
    "6A": (2041, 2225),       # 34.00–37.08s: Stage 1 1.0x payoff: Defender recoils, plucks flat slug, smirks & flicks (54mm, f/2.0)
    "6B": (2226, 2280),       # 37.08–38.00s: Whip-pan seamless loop match back to Frame-1 AK-47 muzzle (54->85mm)
}

# Hard-cut pre-frames (`f_cut` -> `f_cut + 1` receives CONSTANT interpolation so motion blur never smears across cuts)
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({
    84, 186, 300, 492, 750, 972, 1182, 1350, 1608, 1812, 2040,
})

# ── Frame-Accurate Physical & Sonic Event Milestones (synced ±1f to master_audio.wav!) ──
EV: dict[str, int] = {
    # Beat 1 — Stage 1 Golden-Hour Tactical Range (f=1..300)
    "bolt_rack": 10,                  # 0.17s — Crisp metallic AK-47 bolt/hammer click
    "ak47_fire": 28,                  # 0.47s — Huge supersonic AK-47 muzzle flash, shock ring & brass eject
    "bullet_exit_muzzle": 34,         # 0.57s — Spinning 7.62mm copper round leaves barrel in 0.08x slow-mo
    "defender_cut": 85,               # 1.42s — Cut to front-3/4 Hero Defender bracing in golden dust
    "peephole_cut": 187,              # 3.12s — Cut to push-in chest macro
    "vest_surface_touch": 204,        # 3.40s — Bullet nose kisses outer Cordura; time slows 10,000x
    "peephole_open": 212,             # 3.53s — Live circular chest X-ray opens revealing beating heart 25mm behind!
    "heart_lub_beat1": 236,           # 3.93s — First audible deep heart thump in Beat 1C
    # Beat 2 — Stage 2 Ceramic Sacrifice (f=301..750)
    "stage2_enter": 301,              # 5.02s — Cut to Stage 2 living-chest armor cutaway
    "cordura_rip": 365,               # 6.08s — Bullet rips through black 1000D Cordura outer fabric
    "ceramic_contact": 455,           # 7.58s — Sharp steel-core tip strikes 8mm Boron-Carbide ceramic tile
    "ceramic_shatter_cut": 493,       # 8.22s — Cut to side-3/4 shatter macro
    "ceramic_shatter": 498,           # 8.30s — 36 baked Voronoi ceramic shards explode outward!
    "bullet_flatten_peak": 640,       # 10.67s — Bullet tip fully mushrooms flat like a penny on train tracks
    # Beat 3 — Stage 2 30-Ply Golden Kevlar Web (f=751..1182)
    "kevlar_cut": 751,                # 12.52s — Cut to 3-plane golden weave macro
    "kevlar_impact": 768,             # 12.80s — Flattened slug slams into 30-ply golden Kevlar net
    "kevlar_wave_peak": 885,          # 14.75s — 8,000 m/s glowing golden tension ripples engulf weave
    "catcher_mitt_cut": 973,          # 16.22s — Cut to rear-3/4 catcher's-mitt cone
    "spin_zero_stop": 1110,           # 18.50s — UHMWPE + Kevlar drag spin to 0 RPM (complete dead stop!)
    # Beat 4 — Stage 2 350ms Silence Heartbeat Climax & Trauma Foam (f=1183..1608)
    "bgm_silence_start": 1183,        # 19.72s — CLIMAX: 350ms TOTAL BGM MUTE begins!
    "backface_punch": 1188,           # 19.80s — Sub-bass sledgehammer chest thud + deep LUB-DUB heartbeat!
    "bgm_resume": 1204,               # 20.07s — 350ms BGM mute ends -> tense trauma reveal swell
    "bulge_peak_38mm": 1280,          # 21.33s — Rear liner surges inward to 38mm (6mm shy of 44mm rib fracture!)
    "trauma_foam_cut": 1351,          # 22.52s — Cut to cross-section foam dispersion shot
    "foam_disperse_peak": 1465,       # 24.42s — Red impact cone spreads into safe wide cyan wave across chest
    # Beat 5 — Stage 2 Soft Kevlar vs 9mm & Kitchen Knife Twist (f=1609..2040)
    "twist_cut": 1609,                # 26.82s — Cut to plate-lift soft-Kevlar demonstration
    "ceramic_lift_start": 1615,       # 26.92s — Ceramic plate slides upward out of view
    "pistol_9mm_hit": 1685,           # 28.08s — Blunt 9mm pistol round slams soft Kevlar & stops dead!
    "knife_cut": 1813,                # 30.22s — Cut to ultra-macro weave gap
    "knife_part_threads": 1855,       # 30.92s — Razor <20 deg Chef Knife tip wedges cleanly between golden yarns
    "knife_pierce_peak": 1975,        # 32.92s — Knife blade glides effortlessly 65mm past weave!
    # Beat 6 — Stage 1 Real-Speed Survivor Payoff & Seamless Loop (f=2041..2280)
    "payoff_cut": 2041,               # 34.02s — Snap back to 1.0x Golden-Hour Battlefield!
    "defender_recoil_peak": 2060,     # 34.33s — Defender staggers half-step, catches breath
    "slug_pluck": 2115,               # 35.25s — Gloved right hand plucks smoking flat copper slug from vest!
    "slug_flick": 2190,               # 36.50s — Subtle smirk & flicks flat slug past camera (*ping/whoosh*)
    "loop_whip_start": 2226,          # 37.10s — Rapid whip-pan locks onto Frame-1 AK-47 muzzle (f=2280 == f=1)
}

# ── Exact 38.0s Native US English Narration Script (115 Words, ~3.11 wps) ──
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "seg01_hook",
        "beat": "beat1",
        "start_s": 0.05,
        "end_s": 4.85,
        "rate": "+0%",
        "text": "When an AK-47 fires at your chest, barely one inch of vest protects your beating heart.",
    },
    {
        "id": "seg02_ceramic",
        "beat": "beat2",
        "start_s": 5.10,
        "end_s": 12.40,
        "rate": "+1%",
        "text": (
            "Kevlar alone can't stop a rifle round. First, a diamond-hard ceramic plate "
            "shatters—flattening that sharp tip like a penny on train tracks."
        ),
    },
    {
        "id": "seg03_kevlar",
        "beat": "beat3",
        "start_s": 12.65,
        "end_s": 19.55,
        "rate": "+1%",
        "text": (
            "Now wide and blunt, it slams into thirty layers of Kevlar—"
            "locking thousands of fibers tight like a giant catcher's mitt."
        ),
    },
    {
        "id": "seg04_trauma",
        "beat": "beat4",
        "start_s": 20.02,
        "end_s": 26.60,
        "rate": "+0%",
        "text": (
            "Even stopped cold, that leftover force punches inward like a sledgehammer—"
            "until trauma foam spreads the blow before your ribs crack."
        ),
    },
    {
        "id": "seg05_knife",
        "beat": "beat5",
        "start_s": 26.85,
        "end_s": 33.85,
        "rate": "+1%",
        "text": (
            "Here's the wild part: without that hard plate, soft Kevlar still stops pistol bullets—"
            "yet a kitchen knife slides right between its threads."
        ),
    },
    {
        "id": "seg06_payoff",
        "beat": "beat6",
        "start_s": 34.10,
        "end_s": 37.05,
        "rate": "-3%",
        "text": "Stacking both turns a dead-center hit into just a bruise...",
    },
]

# ── 2 Cohesive Spatial Stages (40.0 m separation along +X => ZERO light bleed!) ──
STAGE1_ORIGIN: tuple[float, float, float] = (0.00, 0.00, 0.00)     # Golden-Hour Tactical Range (Beats 1 & 6)
STAGE2_ORIGIN: tuple[float, float, float] = (40.00, 0.00, 1.37)    # Living-Chest Armor Cutaway (Beats 2, 3, 4 & 5)

# Stage 1 World Anchors (Left-to-Right -X -> +X along Y=0; cameras always at Y <= -0.32 facing +Y)
SHOOTER_POS: tuple[float, float, float] = (-1.65, 0.00, 0.00)
AK47_MUZZLE_WORLD: tuple[float, float, float] = (-0.88, 0.00, 1.37)
AK47_EJECT_WORLD: tuple[float, float, float] = (-1.16, -0.02, 1.39)

DEFENDER_POS: tuple[float, float, float] = (1.35, 0.00, 0.00)
DEFENDER_CHEST_HIT_WORLD: tuple[float, float, float] = (1.235, -0.088, 1.365)
DEFENDER_HEART_WORLD: tuple[float, float, float] = (1.335, -0.010, 1.355)
DEFENDER_EYES_WORLD: tuple[float, float, float] = (1.31, -0.04, 1.665)
DEFENDER_CROWN_Z = 1.805

# Stage 2 Living-Chest Armor Cross-Section Anchors (panel H=0.28 m, W=0.26 m, centered at Y=0.0, Z=1.37)
PANEL_HEIGHT_M = 0.28
PANEL_WIDTH_M = 0.26
STAGE2_CENTER_Z = 1.37

LAYER_X: dict[str, float] = {
    "cordura_shell": 40.000,   # 3mm 1000D black nylon
    "ceramic_plate": 40.007,   # 8mm Boron-Carbide strike tile (lifts upward in Beat 5)
    "kevlar_weave": 40.018,    # 10mm 30-ply golden Kevlar (260 3D splines; stretches +0.024m cone)
    "uhmwpe_backer": 40.030,   # 8mm pearlescent Dyneema composite backer
    "trauma_foam": 40.041,     # 10mm EVA anti-trauma foam + 3D hex spacer mesh (bulges to 40.056m = 38mm)
    "rib_limit_44mm": 40.062,  # NIJ 44mm backface limit reference plane
    "sternum_ribs": 40.064,    # Real Z-Anatomy sternum & anterior ribs
    "beating_heart": 40.102,   # Real NIH HRA Male Heart pulsing right behind sternum!
}

# Beat 5 Comparison Z-Lanes on Soft Kevlar (`X = 40.018`)
PISTOL_9MM_Z = 1.415   # +45mm above center — caught cleanly by soft Kevlar
CHEF_KNIFE_Z = 1.330   # -40mm below center — slides through weave gap to X=40.058

# ── Pure-Python Math Helpers ──

def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def subshot_at(f: float) -> str:
    fi = int(round(f))
    for k, (f0, f1) in SUBSHOTS.items():
        if f0 <= fi <= f1:
            return k
    return "6B"


# ── Deterministic Kinematics Functions (Shared by 3D Builders, Camera & QA) ──

def stage1_bullet_world_at(f: float) -> tuple[float, float, float]:
    """7.62mm rifle round traveling from AK-47 muzzle (-0.88) to Defender chest (1.17) in Beat 1."""
    if f < EV["bullet_exit_muzzle"]:
        return AK47_MUZZLE_WORLD
    if f <= 84:
        t = _smoothstep(EV["bullet_exit_muzzle"], 84.0, f)
        x = _lerp(AK47_MUZZLE_WORLD[0], -0.42, t)
        return (x, 0.0, 1.37)
    if f <= 186:
        t = (f - 85.0) / (186.0 - 85.0)
        x = _lerp(0.18, 1.125, t)
        return (x, 0.0, 1.37)
    if f <= EV["vest_surface_touch"]:
        t = _smoothstep(187.0, float(EV["vest_surface_touch"]), f)
        x = _lerp(1.125, DEFENDER_CHEST_HIT_WORLD[0], t)
        return (x, 0.0, 1.37)
    # Time frozen 10,000x during Beat 1C peephole (creeping 2mm into Cordura)
    t = _smoothstep(float(EV["vest_surface_touch"]), 300.0, f)
    return (_lerp(DEFENDER_CHEST_HIT_WORLD[0], DEFENDER_CHEST_HIT_WORLD[0] + 0.0025, t), 0.0, 1.37)


def peephole_open_factor_at(f: float) -> float:
    """Live circular chest X-Ray Peephole openness [0..1] in Beat 1C revealing real HRA heart & ribs."""
    if f < 204 or f > 300:
        return 0.0
    return _smoothstep(206.0, 236.0, f)


def stage2_rifle_bullet_world_at(f: float) -> tuple[float, float, float]:
    """Hero 7.62mm copper rifle bullet traveling through Stage 2 armor layers (Beats 2, 3 & 4)."""
    if f < 301:
        return (39.960, 0.0, STAGE2_CENTER_Z)
    if f <= 455:
        # 2A: rips through Cordura (40.000) to Boron-Carbide ceramic strike face (40.004)
        t = _smoothstep(301.0, 455.0, f)
        x = _lerp(39.962, LAYER_X["ceramic_plate"] - 0.003, t)
    elif f <= 750:
        # 2B: ceramic shatters (f=498) & crushes tip flat as slug pushes through ceramic zone
        t = _smoothstep(455.0, 750.0, f)
        x = _lerp(LAYER_X["ceramic_plate"] - 0.003, LAYER_X["kevlar_weave"] - 0.002, t)
    elif f <= 972:
        # 3A: flattened coin slams into 30-ply golden Kevlar, driving spiderweb cone forward
        t = _smoothstep(751.0, 972.0, f)
        x = _lerp(LAYER_X["kevlar_weave"] - 0.002, LAYER_X["uhmwpe_backer"] - 0.002, t)
    elif f <= 1110:
        # 3B: decelerates smoothly to complete dead stop against UHMWPE catcher's mitt
        t = _smoothstep(973.0, 1110.0, f)
        x = _lerp(LAYER_X["uhmwpe_backer"] - 0.002, LAYER_X["uhmwpe_backer"] + 0.008, t)
    elif f <= 1608:
        # 4A/4B: trapped slug rides the backface bulge gently, then settles back
        bulge = backface_bulge_m_at(f)
        x = LAYER_X["uhmwpe_backer"] + 0.008 + bulge * 0.22
    else:
        # Parked off-axis during Beat 5 (9mm & Chef Knife comparison)
        x = LAYER_X["uhmwpe_backer"] + 0.008
    return (x, 0.0, STAGE2_CENTER_Z)


def bullet_mushroom_factor_at(f: float) -> float:
    """Progressive copper-petal mushroom flattening [0=sharp rifle tip .. 1=flat penny coin]."""
    if f < 460:
        return 0.0
    if f <= 660:
        return _smoothstep(460.0, 660.0, f)
    return 1.0


def bullet_spin_deg_at(f: float) -> float:
    """Cumulative roll angle (degrees) slowing from 3,000 RPM to 0 RPM at f=1110."""
    if f <= 300:
        return f * 18.0
    if f <= 750:
        return 300.0 * 18.0 + (f - 300.0) * 14.0
    if f <= 1110:
        t = (f - 750.0) / 360.0
        # Integral of (1 - t) over t in [0, 1] => smooth spin-down to zero velocity
        return 300.0 * 18.0 + 450.0 * 14.0 + 360.0 * 14.0 * (t - 0.5 * t * t)
    return 300.0 * 18.0 + 450.0 * 14.0 + 360.0 * 7.0


def kevlar_cone_depth_m_at(f: float) -> float:
    """30-ply golden Kevlar cone deflection depth (meters, peak 24mm)."""
    if f < 758:
        return 0.0
    if f <= 1110:
        return 0.024 * _smoothstep(758.0, 1110.0, f)
    if f <= 1608:
        # Slight elastic rebound after peak impulse
        return 0.024 - 0.005 * _smoothstep(1320.0, 1560.0, f)
    # Resets cleanly for Beat 5 (9mm soft-Kevlar test)
    if f < 1685:
        return 0.0
    if f <= 1812:
        return 0.015 * _smoothstep(1685.0, 1775.0, f)
    return 0.014


def backface_bulge_m_at(f: float) -> float:
    """Rear trauma-liner inward displacement toward ribs (meters, capped at 0.015m visual bulge -> 38mm NIJ)."""
    if f < 1183:
        return 0.0
    if f <= 1280:
        return 0.015 * _smoothstep(1183.0, 1280.0, f)
    if f <= 1608:
        return _lerp(0.015, 0.005, _smoothstep(1350.0, 1580.0, f))
    return 0.0


def shock_dispersion_factor_at(f: float) -> float:
    """Trauma foam lateral shock-spread transition [0=concentrated crimson .. 1=wide safe cyan]."""
    if f < 1351:
        return 0.0
    return _smoothstep(1355.0, 1540.0, f)


def ceramic_lift_z_at(f: float) -> float:
    """Upward lift offset (m) of Boron-Carbide plate in Beat 5 to expose bare soft Kevlar."""
    if f < 1609:
        return 0.0
    return 0.34 * _smoothstep(1612.0, 1660.0, f)


def pistol_9mm_world_at(f: float) -> tuple[float, float, float]:
    """Blunt 9mm pistol bullet entering soft Kevlar at Z=1.415 in Beat 5A and getting caught."""
    if f < 1609:
        return (39.920, 0.0, PISTOL_9MM_Z)
    if f <= 1685:
        t = _smoothstep(1635.0, 1685.0, f)
        x = _lerp(39.945, LAYER_X["kevlar_weave"] - 0.002, t)
    elif f <= 1785:
        t = _smoothstep(1685.0, 1785.0, f)
        x = _lerp(LAYER_X["kevlar_weave"] - 0.002, LAYER_X["kevlar_weave"] + 0.014, t)
    else:
        x = LAYER_X["kevlar_weave"] + 0.014
    return (x, 0.0, PISTOL_9MM_Z)


def chef_knife_tip_world_at(f: float) -> tuple[float, float, float]:
    """Razor steel Chef Knife tip pressing between two Kevlar yarns at Z=1.330 in Beat 5B."""
    if f < 1813:
        return (39.930, 0.0, CHEF_KNIFE_Z)
    if f <= 1855:
        t = _smoothstep(1813.0, 1855.0, f)
        x = _lerp(39.972, LAYER_X["kevlar_weave"] - 0.001, t)
    elif f <= 1985:
        t = _smoothstep(1855.0, 1985.0, f)
        x = _lerp(LAYER_X["kevlar_weave"] - 0.001, LAYER_X["kevlar_weave"] + 0.044, t)
    else:
        x = LAYER_X["kevlar_weave"] + 0.044
    return (x, 0.0, CHEF_KNIFE_Z)


def heart_beat_phase_at(f: float) -> float:
    """Physiological double-peak LUB-DUB cardiac contraction pulse [0..1] (~78 bpm, slower in 10,000x slow-mo)."""
    t_s = f / float(FPS)
    # Slowed dramatic thump during Beat 1C & Beat 4A climax
    if 187 <= f <= 300:
        cyc = ((f - 205.0) / 56.0) % 1.0
    elif 1183 <= f <= 1350:
        cyc = ((f - 1186.0) / 50.0) % 1.0
    else:
        cyc = (t_s * 1.25) % 1.0
    lub = math.exp(-((cyc - 0.14) / 0.055) ** 2)
    dub = 0.62 * math.exp(-((cyc - 0.34) / 0.065) ** 2)
    return _clamp(lub + dub, 0.0, 1.0)


def defender_recoil_offset_at(f: float) -> tuple[float, float, float]:
    """Subtle kinetic chest-impact stagger (+X = backward away from shooter) in Beat 6A."""
    if f < 2041 or f > 2280:
        return (0.0, 0.0, 0.0)
    # Quick 5.5cm backward jolt at f=2041..2060, then recovers forward to upright confidence
    hit = _smoothstep(2041.0, 2060.0, f) * (1.0 - _smoothstep(2062.0, 2112.0, f))
    return (0.055 * hit, 0.0, -0.012 * hit)


def plucked_slug_world_at(f: float) -> tuple[float, float, float]:
    """Smoking flattened copper slug plucked from Defender's vest in Beat 6A and flicked away."""
    vest_pt = (1.230, -0.095, 1.365)
    hold_pt = (1.125, -0.215, 1.415)
    if f < 2115:
        return vest_pt
    if f <= 2158:
        t = _smoothstep(2115.0, 2158.0, f)
        return _lerp3(vest_pt, hold_pt, t)
    if f <= 2190:
        return hold_pt
    # Flicked toward camera-left past lens (`f=2190..2225`)
    t = _clamp((f - 2190.0) / 35.0, 0.0, 1.0)
    return (
        hold_pt[0] - 0.95 * t,
        hold_pt[1] - 0.55 * t,
        hold_pt[2] + 0.14 * t - 0.32 * t * t,
    )


# ── Master Camera Choreography (`camera_pose_at(f)`) ──
# Strict 180-Degree Axis: EVERY camera frame stays at `cam_y <= -0.32 m` looking toward `+Y`!
# Exact Loop Lock: `camera_pose_at(2280) == camera_pose_at(1)`!

_FRAME1_CAM = (-0.98, -0.62, 1.39)
_FRAME1_TGT = (-0.86, 0.00, 1.37)
_FRAME1_LENS = 85.0
_FRAME1_FSTOP = 2.4


def camera_pose_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    """Return `(cam_pos, look_target, lens_mm, fstop, focus_dist_m)` for any frame `f in 1..2280`."""
    fi = float(f)

    # 1A (1..84): AK-47 muzzle blast macro — tight 85mm tracking barrel exit
    if fi <= 84.0:
        t = _smoothstep(1.0, 84.0, fi)
        bx = stage1_bullet_world_at(fi)[0]
        cam = (bx - 0.10 * (1.0 - t) - 0.04 * t, _lerp(-0.62, -0.66, t), _lerp(1.39, 1.38, t))
        tgt = (bx + 0.02 * (1.0 - t), 0.00, 1.37)
        lens, fstop = _lerp(_FRAME1_LENS, 76.0, t), _lerp(_FRAME1_FSTOP, 2.6, t)

    # 1B (85..186): Front-3/4 Golden-Hour Defender bracing as spinning 7.62mm streaks in
    elif fi <= 186.0:
        t = _smoothstep(85.0, 186.0, fi)
        cam = _lerp3((0.46, -1.68, 1.44), (0.64, -1.46, 1.43), t)
        tgt = _lerp3((1.16, -0.02, 1.46), (1.22, -0.02, 1.44), t)
        lens, fstop = _lerp(56.0, 62.0, t), 2.4

    # 1C (187..300): Push-in chest macro -> bullet kisses Cordura & chest X-Ray Peephole reveals heart INSIDE torso
    elif fi <= 300.0:
        t = _smoothstep(187.0, 300.0, fi)
        cam = _lerp3((0.76, -0.96, 1.385), (0.86, -0.74, 1.375), t)
        tgt = _lerp3((1.24, -0.05, 1.365), (1.26, -0.04, 1.360), t)
        lens, fstop = _lerp(76.0, 84.0, t), 3.2

    # 2A (301..492): Stage 2 oblique front-3/4 Bullet-POV dive ripping Cordura into Boron-Carbide ceramic plate
    elif fi <= 492.0:
        t = _smoothstep(301.0, 492.0, fi)
        bx = stage2_rifle_bullet_world_at(fi)[0]
        cam = _lerp3((39.72, -0.38, 1.405), (39.77, -0.35, 1.392), t)
        tgt = (bx + 0.010, 0.015, STAGE2_CENTER_Z)
        lens, fstop = _lerp(72.0, 76.0, t), 5.6

    # 2B (493..750): Front-3/4 Ceramic Sacrifice — 36 Voronoi shards explode & flatten tip like a penny
    elif fi <= 750.0:
        t = _smoothstep(493.0, 750.0, fi)
        cam = _lerp3((39.76, -0.38, 1.400), (39.80, -0.36, 1.388), t)
        tgt = _lerp3((40.008, 0.015, STAGE2_CENTER_Z), (40.014, 0.015, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(70.0, 74.0, t), 5.6

    # 3A (751..972): Front-3/4 30-Ply Golden Kevlar Weave Macro — glowing 8,000 m/s shockwaves race across threads
    elif fi <= 972.0:
        t = _smoothstep(751.0, 972.0, fi)
        cam = _lerp3((39.75, -0.38, 1.395), (39.79, -0.36, 1.385), t)
        tgt = _lerp3((40.018, 0.015, STAGE2_CENTER_Z), (40.025, 0.015, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(72.0, 76.0, t), 5.6

    # 3B (973..1182): Rear-3/4 Catcher's Mitt Cone — Kevlar + UHMWPE lock tight & kill spin to 0 RPM
    elif fi <= 1182.0:
        t = _smoothstep(973.0, 1182.0, fi)
        cam = _lerp3((40.16, -0.40, 1.392), (40.18, -0.42, 1.385), t)
        tgt = _lerp3((40.024, 0.015, STAGE2_CENTER_Z), (40.032, 0.015, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(68.0, 72.0, t), 5.6

    # 4A (1183..1350): CLIMAX 350ms SILENCE — Side Thoracic X-Ray showing 38mm bulge surging toward ribs & heart
    elif fi <= 1350.0:
        t = _smoothstep(1183.0, 1350.0, fi)
        cam = _lerp3((40.02, -0.54, 1.385), (40.04, -0.50, 1.378), t)
        tgt = _lerp3((40.064, 0.010, STAGE2_CENTER_Z), (40.072, 0.010, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(66.0, 70.0, t), 6.3

    # 4B (1351..1608): Trauma Foam + 3D Hex Mesh compressing & spreading shockwave safely across chest
    elif fi <= 1608.0:
        t = _smoothstep(1351.0, 1608.0, fi)
        cam = _lerp3((40.00, -0.52, 1.390), (40.04, -0.56, 1.380), t)
        tgt = _lerp3((40.058, 0.010, STAGE2_CENTER_Z), (40.070, 0.010, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(66.0, 70.0, t), 6.3

    # 5A (1609..1812): Front-3/4 Soft Kevlar vs 9mm — Ceramic Plate lifts upward; blunt 9mm caught in golden weave
    elif fi <= 1812.0:
        t = _smoothstep(1609.0, 1812.0, fi)
        cam = _lerp3((39.74, -0.38, 1.428), (39.78, -0.35, 1.422), t)
        tgt = _lerp3((40.014, 0.010, PISTOL_9MM_Z), (40.022, 0.010, PISTOL_9MM_Z), t)
        lens, fstop = _lerp(76.0, 80.0, t), 5.6

    # 5B (1813..2040): Front-3/4 Ultra-Macro Kitchen Knife Paradox — steel tip parts two golden yarns & slides cleanly through
    elif fi <= 2040.0:
        t = _smoothstep(1813.0, 2040.0, fi)
        cam = _lerp3((39.78, -0.35, 1.350), (39.84, -0.33, 1.342), t)
        tgt = _lerp3((40.018, 0.010, CHEF_KNIFE_Z), (40.032, 0.010, CHEF_KNIFE_Z), t)
        lens, fstop = _lerp(82.0, 88.0, t), 5.0

    # 6A (2041..2225): Golden-Hour Survivor Payoff — Defender recoils, plucks smoking flat slug, smirks & flicks!
    elif fi <= 2225.0:
        t = _smoothstep(2041.0, 2225.0, fi)
        cam = _lerp3((0.52, -1.58, 1.44), (0.64, -1.42, 1.46), t)
        tgt = _lerp3((1.24, -0.02, 1.46), (1.26, -0.02, 1.48), t)
        lens, fstop = _lerp(52.0, 56.0, t), 2.4

    # 6B (2226..2280): Crisp Whip-Pan Match Loop back to exact Frame-1 AK-47 muzzle (`f=2280 == f=1`)
    else:
        t = _smoothstep(2226.0, float(TOTAL_FRAMES), fi)
        cam = _lerp3((0.64, -1.42, 1.46), _FRAME1_CAM, t)
        tgt = _lerp3((1.26, -0.02, 1.48), _FRAME1_TGT, t)
        lens = _lerp(56.0, _FRAME1_LENS, t)
        fstop = _lerp(2.4, _FRAME1_FSTOP, t)

    dx = tgt[0] - cam[0]
    dy = tgt[1] - cam[1]
    dz = tgt[2] - cam[2]
    focus_dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return cam, tgt, lens, fstop, focus_dist


# ── Pure-Python 3D-to-NDC Camera Projection (`verify_framing.py` SSOT) ──

def project_world_to_ndc(
    pt: tuple[float, float, float],
    cam_pos: tuple[float, float, float],
    look_target: tuple[float, float, float],
    lens_mm: float,
) -> tuple[float, float, float]:
    """
    Project a 3D world point onto Blender 9:16 VERTICAL-fit camera NDC coordinates:
      `ndc_x in [-1, +1]`, `ndc_y in [-1, +1]`, `depth_m > 0` in front of lens.
    """
    fx = look_target[0] - cam_pos[0]
    fy = look_target[1] - cam_pos[1]
    fz = look_target[2] - cam_pos[2]
    fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1e-9
    fwd = (fx / fl, fy / fl, fz / fl)

    # World Z-up camera right = normalize(fwd x (0, 0, 1))
    rx, ry, rz = fwd[1], -fwd[0], 0.0
    rl = math.sqrt(rx * rx + ry * ry) or 1e-9
    right = (rx / rl, ry / rl, 0.0)

    # Camera up = right x fwd
    up = (
        right[1] * fwd[2] - right[2] * fwd[1],
        right[2] * fwd[0] - right[0] * fwd[2],
        right[0] * fwd[1] - right[1] * fwd[0],
    )

    vx = pt[0] - cam_pos[0]
    vy = pt[1] - cam_pos[1]
    vz = pt[2] - cam_pos[2]

    depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if depth <= 1e-6:
        return (999.0, 999.0, depth)

    cx = vx * right[0] + vy * right[1] + vz * right[2]
    cy = vx * up[0] + vy * up[1] + vz * up[2]

    half_h = (SENSOR_H_EFF_MM * 0.5) / lens_mm
    half_w = (SENSOR_W_EFF_MM * 0.5) / lens_mm

    ndc_x = (cx / depth) / half_w
    ndc_y = (cy / depth) / half_h
    return (ndc_x, ndc_y, depth)


def _self_test() -> None:
    # 1. Exact seamless loop lock check
    c1 = camera_pose_at(1)
    c_end = camera_pose_at(TOTAL_FRAMES)
    max_err = max(
        max(abs(a - b) for a, b in zip(c1[0], c_end[0])),
        max(abs(a - b) for a, b in zip(c1[1], c_end[1])),
        abs(c1[2] - c_end[2]),
        abs(c1[3] - c_end[3]),
    )
    assert max_err < 1e-9, f"Seamless loop mismatch: {max_err}"

    # 2. Strict 180-degree axis across all 2280 frames
    max_cam_y = max(camera_pose_at(f)[0][1] for f in range(1, TOTAL_FRAMES + 1))
    assert max_cam_y <= -0.32, f"180-degree axis violation: max cam_y={max_cam_y:.4f}"

    # 3. Voice script word count & timing sanity
    total_words = sum(len(seg["text"].split()) for seg in VOICE_SEGMENTS)
    assert 95 <= total_words <= 140, f"Unexpected word count: {total_words}"
    assert VOICE_SEGMENTS[-1]["end_s"] <= DURATION_S - 0.85, "Final subtitle must drop >= 0.85s early"

    # 4. Hero target framing & Defender crown headroom check across all 13 sub-shots
    for sname, (f0, f1) in SUBSHOTS.items():
        fm = (f0 + f1) // 2
        cam, tgt, lens, fstop, fdist = camera_pose_at(fm)
        nx, ny, depth = project_world_to_ndc(tgt, cam, tgt, lens)
        assert abs(nx) < 1e-4 and abs(ny) < 1e-4 and depth > 0.25, f"{sname} center projection failed"
        if sname in ("1B", "6A"):
            _, crown_ny, _ = project_world_to_ndc((DEFENDER_POS[0], 0.0, DEFENDER_CROWN_Z), cam, tgt, lens)
            _, eyes_ny, _ = project_world_to_ndc(DEFENDER_EYES_WORLD, cam, tgt, lens)
            assert crown_ny <= 0.86, f"{sname} Defender crown clipped: NDC Y={crown_ny:.3f}"
            assert -0.20 <= eyes_ny <= 0.62, f"{sname} Defender eyes out of zone: NDC Y={eyes_ny:.3f}"
            print(f"  [{sname} f={fm:4d}] Defender eyes NDC_Y={eyes_ny:+.3f}, crown NDC_Y={crown_ny:+.3f} (<=0.86 OK)")
        else:
            print(f"  [{sname} f={fm:4d}] cam={tuple(round(x,3) for x in cam)} lens={lens:.1f}mm f/{fstop:.1f} depth={depth:.3f}m OK")

    print(
        f"bpj_contract.py SELF-TEST PASSED: {TOTAL_FRAMES} frames ({DURATION_S}s @ {FPS}fps), "
        f"{total_words} US English words, max_cam_y={max_cam_y:.3f}m, loop_err={max_err:.1e}."
    )


if __name__ == "__main__":
    _self_test()
