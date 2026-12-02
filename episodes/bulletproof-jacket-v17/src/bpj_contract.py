"""
bpj_contract.py — Pure-Python Single Source of Truth (SSOT) for
`bulletproof-jacket-v17` (V17.2 Director's Cut):
"How 1 Inch of Armor Stops an AK-47 Bullet"
(60 fps, 2340 frames, 39.0 s, 9:16 Portrait).

Story Flow (User-Directed Viral Architecture):
  - Beat 1 (`0.0–5.5s`): AK-47 Fire -> 3.3s EPIC Hollywood Slow-Mo Bullet-Tracking Ride -> 1-Inch Hyper-Real Heart Peephole
  - Beat 2 (`5.5–13.0s`): 3D EXPLODED LAYER SHOWCASE FIRST (all 5 armor layers slide apart & highlight in order -> snap shut!)
  - Beat 3 (`13.0–20.5s`): Supersonic Impact! 36-Shard Voronoi Ceramic Shatter + 30-Ply Golden Kevlar Catcher's Mitt Stop
  - Beat 4 (`20.5–27.5s`): 350ms Dead-Silent Heartbeat Climax + Hyper-Real Beating Heart (`652dce3c`) & Trauma Foam Dispersion
  - Beat 5 (`27.5–34.8s`): Ceramic Lifts -> Soft Kevlar Stops 9mm Pistol -> Steel Chef Knife Slips Between Threads
  - Beat 6 (`34.8–39.0s`): Real-Speed Golden-Hour Survivor Bullet-Pluck & Smirk -> Exact Frame-1 Whip-Pan Loop

STRICT ZERO-`bpy` MODULE.
"""
from __future__ import annotations

import math
from typing import Any

# ── Episode Identity & Core Timeline Constants ──
EPISODE_SLUG = "bulletproof-jacket-v17"
SAFE_NAME = "bulletproof_jacket_v17"
EPISODE_TITLE = "How 1 Inch of Armor Stops an AK-47 Bullet"
AUDIO_VERSION = "v17.2"

FPS = 60
DURATION_S = 39.0
TOTAL_FRAMES = 2340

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
    "heart_blendkit": "652dce3c-92cc-4c9c-acce-81c765d810d3",              # Blendkit Photoreal Anatomical Human Heart (18.9k, 4K vessels/fat/aorta!)
    "heart_hra": "3d-vh-m-heart",                                          # NIH HuBMAP Male Heart (.glb fallback)
    "hdri_stage1": "sunset_in_the_chalk_quarry",                           # Golden-Hour Outdoor EXR
    "hdri_stage1_fallback": "kloppenheim_06_puresky",
    "hdri_stage2": "studio_small_09",                                      # Crisp Macro Specular Studio EXR
    "ground_pbr": "stony_dirt_path",                                       # Poly Haven 2K/4K Desert Dirt PBR
}

# ── 6-Beat & 13-Sub-Shot Frame Windows (inclusive, 2340 frames = 39.0 s) ──
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 330),        # 0.00–5.50s:  AK-47 Muzzle Blast -> 3.3s EPIC Bullet Tracking Ride -> 1-Inch Heart Peephole
    "beat2": (331, 780),      # 5.50–13.00s: 3D EXPLODED 5-LAYER WALKTHROUGH FIRST -> Layers Snap Shut!
    "beat3": (781, 1230),     # 13.00–20.50s: Impact! 36-Shard Voronoi Ceramic Shatter + 30-Ply Golden Kevlar Catcher's Mitt
    "beat4": (1231, 1650),    # 20.50–27.50s: 350ms Heartbeat Silence -> 38mm Trauma Bulge vs Ribs & Photoreal Heart
    "beat5": (1651, 2088),    # 27.50–34.80s: Plate Lifts -> Soft Kevlar Stops 9mm -> Kitchen Knife Slips Between Threads
    "beat6": (2089, 2340),    # 34.80–39.00s: Real-Speed Survivor Bullet-Pluck & Smirk -> Seamless Whip-Pan Loop
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A": (1, 60),            # 0.00–1.00s: AK-47 barrel macro + fiery muzzle blast (85mm, f/2.4)
    "1B": (61, 258),          # 1.00–4.30s: EPIC 3.3s Hollywood slow-mo Bullet-Tracking orbit ride across battlefield! (58mm, f/2.2)
    "1C": (259, 330),         # 4.30–5.50s: Bullet freezes 1cm from chest + Peephole reveals photoreal beating heart (78mm, f/3.2)
    "2A": (331, 560),         # 5.50–9.33s: Stage 2 3D Exploded View Pt 1 — Cordura, Ceramic & 30-Ply Kevlar glide apart (52mm, f/7.1)
    "2B": (561, 780),         # 9.33–13.00s: Stage 2 3D Exploded View Pt 2 — UHMWPE & Trauma Foam -> ALL 5 SNAP SHUT! (54mm, f/7.1)
    "3A": (781, 1008),        # 13.00–16.80s: IMPACT! Bullet rips Cordura -> 36-shard Voronoi ceramic shatter flattens tip! (72mm, f/5.6)
    "3B": (1009, 1230),       # 16.80–20.50s: Flattened coin slams 30-ply Golden Kevlar -> catcher's mitt kills spin to 0 RPM (70mm, f/5.6)
    "4A": (1231, 1410),       # 20.50–23.50s: CLIMAX 350ms BGM MUTE — sledgehammer bulge surges toward ribs & photoreal heart (66mm, f/6.3)
    "4B": (1411, 1650),       # 23.50–27.50s: Trauma foam spreads red shock into wide safe cyan wave under 44mm limit (66mm, f/6.3)
    "5A": (1651, 1860),       # 27.50–31.00s: Ceramic lifts upward; blunt 9mm pistol bullet caught dead in soft golden Kevlar (78mm, f/5.6)
    "5B": (1861, 2088),       # 31.00–34.80s: Ultra-macro: mirror-steel Chef Knife parts two golden yarns & slides cleanly through (84mm, f/5.0)
    "6A": (2089, 2285),       # 34.80–38.08s: Stage 1 1.0x payoff: Defender recoils, plucks flat slug, smirks & flicks! (54mm, f/2.4)
    "6B": (2286, 2340),       # 38.08–39.00s: Crisp whip-pan seamless loop back to Frame-1 AK-47 muzzle (`f=2340 == f=1`)
}

# Hard-cut pre-frames (`f_cut` -> `f_cut + 1` receives CONSTANT interpolation so Cycles motion blur never smears)
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({
    60, 258, 330, 780, 1008, 1230, 1410, 1650, 1860, 2088,
})

# ── Frame-Accurate Physical & Sonic Event Milestones (synced ±1f to master_audio.wav!) ──
EV: dict[str, int] = {
    # Beat 1 — Stage 1 AK-47 Fire, Epic 3.3s Bullet Tracking Ride & Heart Peephole (f=1..330)
    "bolt_rack": 8,                   # 0.13s — Crisp metallic AK-47 bolt/hammer click
    "ak47_fire": 20,                  # 0.33s — Supersonic AK-47 muzzle blast, shock ring & brass eject
    "bullet_exit_muzzle": 25,         # 0.42s — Spinning 7.62mm copper round erupts from bore
    "defender_cut": 61,               # 1.02s — Cut to EPIC 3.3s Hollywood Bullet-Tracking Ride!
    "bullet_midflight": 160,          # 2.67s — Bullet-tracking orbit sweep midpoint across golden dust
    "peephole_cut": 259,              # 4.32s — Cut to push-in chest macro
    "vest_surface_touch": 270,        # 4.50s — Bullet freezes 1cm from Cordura
    "peephole_open": 276,             # 4.60s — Circular cyan chest peephole opens revealing photoreal heart!
    "heart_lub_beat1": 294,           # 4.90s — Deep LUB-DUB heart thump in Beat 1C
    # Beat 2 — Stage 2 3D EXPLODED 5-LAYER SHOWCASE FIRST (f=331..780)
    "stage2_enter": 331,              # 5.52s — Enter Stage 2 dark-teal studio: 5 layers smoothly explode apart!
    "explode_peak": 370,              # 6.17s — All 5 layers cleanly separated in 3D Exploded View
    "hl_cordura": 385,                # 6.42s — Highlight 1: 1000D Cordura Shell
    "hl_ceramic": 460,                # 7.67s — Highlight 2: Boron-Carbide Ceramic Plate
    "hl_kevlar": 545,                 # 9.08s — Highlight 3: 30-Ply Woven Golden Kevlar
    "hl_uhmwpe": 630,                 # 10.50s — Highlight 4: Pearlescent UHMWPE Backer
    "hl_foam": 685,                   # 11.42s — Highlight 5: Trauma Foam Cushion
    "layers_snap_shut": 755,          # 12.58s — All 5 layers SNAP BACK TOGETHER (`CLACK!`) into 1-inch stack!
    # Beat 3 — Stage 2 Supersonic Impact: Ceramic Shatter + Golden Kevlar Catcher's Mitt (f=781..1230)
    "cordura_rip": 815,               # 13.58s — Bullet rips through black 1000D Cordura outer fabric
    "ceramic_contact": 855,           # 14.25s — Sharp steel-core tip strikes Boron-Carbide ceramic tile
    "ceramic_shatter_cut": 865,       # 14.42s — Ceramic shatter impact peak
    "ceramic_shatter": 865,           # 14.42s — 36 baked Voronoi ceramic shards explode outward!
    "bullet_flatten_peak": 965,       # 16.08s — Sharp tip fully flattened like a penny on train tracks
    "kevlar_cut": 1009,               # 16.82s — Cut to 30-ply Golden Kevlar weave macro
    "kevlar_impact": 1020,            # 17.00s — Flattened slug slams golden Kevlar spiderweb net!
    "kevlar_wave_peak": 1110,         # 18.50s — 8,000 m/s glowing golden shockwaves engulf weave
    "catcher_mitt_cut": 1110,         # 18.50s — Catcher's mitt cone peak
    "spin_zero_stop": 1185,           # 19.75s — UHMWPE + Kevlar drag spin to 0 RPM (complete dead stop!)
    # Beat 4 — Stage 2 350ms Silence Heartbeat Climax & Trauma Foam (f=1231..1650)
    "bgm_silence_start": 1231,        # 20.52s — CLIMAX: 350ms TOTAL BGM MUTE begins!
    "backface_punch": 1236,           # 20.60s — Sub-bass sledgehammer chest thud + deep LUB-DUB heartbeat!
    "bgm_resume": 1252,               # 20.87s — 350ms BGM mute ends -> tense trauma reveal swell
    "bulge_peak_38mm": 1335,          # 22.25s — Rear liner surges inward to 38mm (6mm shy of 44mm rib fracture!)
    "trauma_foam_cut": 1411,          # 23.52s — Cut to cross-section foam dispersion shot
    "foam_disperse_peak": 1525,       # 25.42s — Red impact cone spreads into safe wide cyan wave across chest
    # Beat 5 — Stage 2 Soft Kevlar vs 9mm & Kitchen Knife Twist (f=1651..2088)
    "twist_cut": 1651,                # 27.52s — Cut to plate-lift soft-Kevlar demonstration
    "ceramic_lift_start": 1658,       # 27.63s — Ceramic plate slides upward out of view
    "pistol_9mm_hit": 1730,           # 28.83s — Blunt 9mm pistol round slams soft Kevlar & stops dead!
    "knife_cut": 1861,                # 31.02s — Cut to ultra-macro weave gap
    "knife_part_threads": 1898,       # 31.63s — Razor <20 deg Chef Knife tip wedges cleanly between golden yarns
    "knife_pierce_peak": 2025,        # 33.75s — Knife blade glides effortlessly 65mm past weave!
    # Beat 6 — Stage 1 Real-Speed Survivor Payoff & Seamless Loop (f=2089..2340)
    "payoff_cut": 2089,               # 34.82s — Snap back to 1.0x Golden-Hour Battlefield!
    "defender_recoil_peak": 2108,     # 35.13s — Defender staggers half-step, catches breath
    "slug_pluck": 2165,               # 36.08s — Gloved right hand plucks smoking flat copper slug from vest!
    "slug_flick": 2245,               # 37.42s — Subtle smirk & flicks flat slug past camera (*ping/whoosh*)
    "loop_whip_start": 2286,          # 38.10s — Rapid whip-pan locks onto Frame-1 AK-47 muzzle (`f=2340 == f=1`)
}

# ── Exact 39.0s Native US English Narration Script (118 Words, ~3.10 wps) ──
# Beat 2 EXPLAINS ALL 5 LAYERS IN 3D EXPLODED VIEW FIRST -> Beat 3 SHOWS THE IMPACT!
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "seg01_hook",
        "beat": "beat1",
        "start_s": 0.05,
        "end_s": 5.35,
        "rate": "+0%",
        "text": "When an AK-47 fires at your chest, a supersonic bullet screams straight toward your beating heart.",
    },
    {
        "id": "seg02_layers",
        "beat": "beat2",
        "start_s": 5.60,
        "end_s": 12.80,
        "rate": "+1%",
        "text": (
            "Inside a modern vest, five hidden layers stand in its way: tough Cordura, "
            "a diamond-hard ceramic plate, thirty layers of Kevlar, a rigid backer, and trauma foam."
        ),
    },
    {
        "id": "seg03_impact",
        "beat": "beat3",
        "start_s": 13.05,
        "end_s": 20.30,
        "rate": "+1%",
        "text": (
            "On impact, the ceramic shatters to flatten that sharp tip like a penny—"
            "then woven Kevlar catches it tight like a giant catcher's mitt."
        ),
    },
    {
        "id": "seg04_trauma",
        "beat": "beat4",
        "start_s": 20.88,
        "end_s": 27.30,
        "rate": "+0%",
        "text": (
            "Even stopped cold, that leftover punch still slams inward like a sledgehammer—"
            "until trauma foam spreads the shock before your ribs crack."
        ),
    },
    {
        "id": "seg05_knife",
        "beat": "beat5",
        "start_s": 27.55,
        "end_s": 34.60,
        "rate": "+1%",
        "text": (
            "Here's the wild part: remove that hard plate, and soft Kevlar still stops pistol bullets—"
            "yet a kitchen knife slips right between its threads."
        ),
    },
    {
        "id": "seg06_payoff",
        "beat": "beat6",
        "start_s": 34.85,
        "end_s": 38.00,
        "rate": "-3%",
        "text": "Stacking all five turns a fatal shot into just a bruise...",
    },
]

# ── 2 Cohesive Spatial Stages (40.0 m separation along +X => ZERO light bleed!) ──
STAGE1_ORIGIN: tuple[float, float, float] = (0.00, 0.00, 0.00)
STAGE2_ORIGIN: tuple[float, float, float] = (40.00, 0.00, 1.37)

# Stage 1 World Anchors
SHOOTER_POS: tuple[float, float, float] = (-1.65, 0.00, 0.00)
AK47_MUZZLE_WORLD: tuple[float, float, float] = (-0.88, 0.00, 1.37)
AK47_EJECT_WORLD: tuple[float, float, float] = (-1.16, -0.02, 1.39)

DEFENDER_POS: tuple[float, float, float] = (1.35, 0.00, 0.00)
DEFENDER_CHEST_HIT_WORLD: tuple[float, float, float] = (1.235, -0.088, 1.365)
DEFENDER_HEART_WORLD: tuple[float, float, float] = (1.335, -0.010, 1.355)
DEFENDER_EYES_WORLD: tuple[float, float, float] = (1.31, -0.04, 1.665)
DEFENDER_CROWN_Z = 1.805

# Stage 2 Living-Chest Armor Cross-Section Anchors (assembled combat stack + Beat 2 exploded offsets!)
PANEL_HEIGHT_M = 0.28
PANEL_WIDTH_M = 0.26
STAGE2_CENTER_Z = 1.37

LAYER_X: dict[str, float] = {
    "cordura_shell": 40.000,   # 3mm 1000D black nylon
    "ceramic_plate": 40.007,   # 8mm Boron-Carbide strike tile
    "kevlar_weave": 40.018,    # 10mm 30-ply golden Kevlar (260 3D splines)
    "uhmwpe_backer": 40.030,   # 8mm pearlescent Dyneema composite backer
    "trauma_foam": 40.041,     # 10mm EVA anti-trauma foam + 3D hex spacer mesh
    "rib_limit_44mm": 40.062,  # NIJ 44mm backface limit reference plane
    "sternum_ribs": 40.064,    # Real Z-Anatomy clean skeletal sternum & ribs
    "beating_heart": 40.102,   # Real Blendkit Photoreal Human Heart (`652dce3c`) pulsing behind ribs!
}

# Beat 2 Exploded-View X-offsets (meters) added smoothly during f=331..780 so every layer reads crystal clear!
LAYER_EXPLODE_DX: dict[str, float] = {
    "cordura_shell": -0.105,
    "ceramic_plate": -0.058,
    "kevlar_weave": -0.008,
    "uhmwpe_backer": +0.044,
    "trauma_foam": +0.094,
    "sternum_ribs": +0.132,
    "beating_heart": +0.132,
}

LAYER_CALLOUT_SPECS: list[dict[str, Any]] = [
    {"key": "cordura_shell", "label": "1. CORDURA SHELL", "window": (360, 448), "z_off": +0.172, "plaque_x": 39.965},
    {"key": "ceramic_plate", "label": "2. CERAMIC PLATE", "window": (448, 535), "z_off": +0.172, "plaque_x": 39.988},
    {"key": "kevlar_weave",  "label": "3. 30-PLY KEVLAR", "window": (535, 620), "z_off": +0.172, "plaque_x": 40.010},
    {"key": "uhmwpe_backer", "label": "4. UHMWPE BACKER", "window": (620, 680), "z_off": +0.172, "plaque_x": 40.035},
    {"key": "trauma_foam",   "label": "5. TRAUMA FOAM",   "window": (680, 742), "z_off": +0.172, "plaque_x": 40.055},
]

# Beat 5 Comparison Z-Lanes on Soft Kevlar (`X = 40.018`)
PISTOL_9MM_Z = 1.415
CHEF_KNIFE_Z = 1.330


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


# ── Deterministic Kinematics Functions ──

def explode_factor_at(f: float) -> float:
    """Beat 2 3D Exploded-View expansion [0=snapped tight stack .. 1=expanded 5-layer showcase]."""
    if f < 331 or f >= 780:
        return 0.0
    if f <= 372:
        return _smoothstep(331.0, 372.0, f)
    if f <= 728:
        return 1.0
    # Crisp, mechanical snap-shut right before Beat 3 impact!
    return 1.0 - _smoothstep(728.0, 760.0, f)


def layer_world_x_at(layer_key: str, f: float) -> float:
    """World X of any Stage 2 armor layer/organ (includes Beat 2 exploded showcase offset)."""
    base_x = LAYER_X[layer_key]
    dx = LAYER_EXPLODE_DX.get(layer_key, 0.0)
    return base_x + dx * explode_factor_at(f)


def stage1_bullet_world_at(f: float) -> tuple[float, float, float]:
    """7.62mm rifle round flying from AK-47 muzzle (-0.88) to Defender chest (1.21) across Beat 1."""
    if f < EV["bullet_exit_muzzle"]:
        return AK47_MUZZLE_WORLD
    if f <= 60:
        t = _smoothstep(float(EV["bullet_exit_muzzle"]), 60.0, f)
        return (_lerp(AK47_MUZZLE_WORLD[0], -0.62, t), 0.0, 1.37)
    if f <= 258:
        # 1B: 3.3-second EPIC unbroken Hollywood bullet-tracking runway (-0.62 -> +1.12)!
        t = (f - 61.0) / (258.0 - 61.0)
        x = _lerp(-0.62, 1.12, t)
        y = _lerp(0.0, -0.078, t * t)
        return (x, y, _lerp(1.37, 1.365, t))
    if f <= EV["vest_surface_touch"]:
        t = _smoothstep(259.0, float(EV["vest_surface_touch"]), f)
        return (_lerp(1.12, DEFENDER_CHEST_HIT_WORLD[0] - 0.012, t), _lerp(-0.078, DEFENDER_CHEST_HIT_WORLD[1], t), 1.365)
    # Time frozen 10,000x during Beat 1C peephole
    t = _smoothstep(float(EV["vest_surface_touch"]), 330.0, f)
    return (_lerp(DEFENDER_CHEST_HIT_WORLD[0] - 0.012, DEFENDER_CHEST_HIT_WORLD[0] - 0.004, t), DEFENDER_CHEST_HIT_WORLD[1], 1.365)


def peephole_open_factor_at(f: float) -> float:
    """Live circular chest X-Ray Peephole openness [0..1] in Beat 1C revealing photoreal beating heart."""
    if f < 270 or f > 330:
        return 0.0
    return _smoothstep(272.0, 298.0, f)


def stage2_rifle_bullet_world_at(f: float) -> tuple[float, float, float]:
    """Hero 7.62mm copper rifle bullet slamming through Stage 2 assembled armor stack in Beats 3 & 4!"""
    if f < 781:
        return (39.920, 0.0, STAGE2_CENTER_Z)
    if f <= 855:
        # 3A entry: rips Cordura (40.000) to Boron-Carbide ceramic strike face (40.004)
        t = _smoothstep(781.0, 855.0, f)
        x = _lerp(39.948, LAYER_X["ceramic_plate"] - 0.003, t)
    elif f <= 1008:
        # 3A shatter: ceramic explodes (f=865) & crushes tip flat as slug pushes to Kevlar
        t = _smoothstep(855.0, 1008.0, f)
        x = _lerp(LAYER_X["ceramic_plate"] - 0.003, LAYER_X["kevlar_weave"] - 0.002, t)
    elif f <= 1185:
        # 3B catcher's mitt: flattened coin drives 30-ply Kevlar cone & stops dead against UHMWPE!
        t = _smoothstep(1009.0, 1185.0, f)
        x = _lerp(LAYER_X["kevlar_weave"] - 0.002, LAYER_X["uhmwpe_backer"] + 0.008, t)
    elif f <= 1650:
        bulge = backface_bulge_m_at(f)
        x = LAYER_X["uhmwpe_backer"] + 0.008 + bulge * 0.22
    else:
        x = LAYER_X["uhmwpe_backer"] + 0.008
    return (x, 0.0, STAGE2_CENTER_Z)


def bullet_mushroom_factor_at(f: float) -> float:
    """Progressive copper-petal mushroom flattening [0=sharp rifle tip .. 1=flat penny coin]."""
    if f < 855:
        return 0.0
    if f <= 985:
        return _smoothstep(855.0, 985.0, f)
    return 1.0


def bullet_spin_deg_at(f: float) -> float:
    """Cumulative roll angle (degrees) slowing from 3,000 RPM to 0 RPM at f=1185."""
    if f <= 780:
        return f * 18.0
    if f <= 1008:
        return 780.0 * 18.0 + (f - 780.0) * 14.0
    if f <= 1185:
        t = (f - 1008.0) / 177.0
        return 780.0 * 18.0 + 228.0 * 14.0 + 177.0 * 14.0 * (t - 0.5 * t * t)
    return 780.0 * 18.0 + 228.0 * 14.0 + 177.0 * 7.0


def kevlar_cone_depth_m_at(f: float) -> float:
    """30-ply golden Kevlar cone deflection depth (meters, peak 24mm)."""
    if f < 1012:
        return 0.0
    if f <= 1185:
        return 0.024 * _smoothstep(1012.0, 1185.0, f)
    if f <= 1650:
        return 0.024 - 0.005 * _smoothstep(1380.0, 1600.0, f)
    if f < 1730:
        return 0.0
    if f <= 1860:
        return 0.015 * _smoothstep(1730.0, 1820.0, f)
    return 0.014


def backface_bulge_m_at(f: float) -> float:
    """Rear trauma-liner inward displacement toward ribs (meters, peak 15mm visual bulge -> 38mm NIJ)."""
    if f < 1231:
        return 0.0
    if f <= 1335:
        return 0.015 * _smoothstep(1231.0, 1335.0, f)
    if f <= 1650:
        return _lerp(0.015, 0.005, _smoothstep(1410.0, 1620.0, f))
    return 0.0


def shock_dispersion_factor_at(f: float) -> float:
    """Trauma foam lateral shock-spread transition [0=concentrated crimson .. 1=wide safe cyan]."""
    if f < 1411:
        return 0.0
    return _smoothstep(1415.0, 1590.0, f)


def ceramic_lift_z_at(f: float) -> float:
    """Upward lift offset (m) of Boron-Carbide plate in Beat 5 to expose bare soft Kevlar."""
    if f < 1651:
        return 0.0
    return 0.34 * _smoothstep(1656.0, 1705.0, f)


def pistol_9mm_world_at(f: float) -> tuple[float, float, float]:
    """Blunt 9mm pistol bullet entering soft Kevlar at Z=1.415 in Beat 5A and getting caught."""
    if f < 1651:
        return (39.920, 0.0, PISTOL_9MM_Z)
    if f <= 1730:
        t = _smoothstep(1680.0, 1730.0, f)
        x = _lerp(39.945, LAYER_X["kevlar_weave"] - 0.002, t)
    elif f <= 1830:
        t = _smoothstep(1730.0, 1830.0, f)
        x = _lerp(LAYER_X["kevlar_weave"] - 0.002, LAYER_X["kevlar_weave"] + 0.014, t)
    else:
        x = LAYER_X["kevlar_weave"] + 0.014
    return (x, 0.0, PISTOL_9MM_Z)


def chef_knife_tip_world_at(f: float) -> tuple[float, float, float]:
    """Razor steel Chef Knife tip pressing between two Kevlar yarns at Z=1.330 in Beat 5B."""
    if f < 1861:
        return (39.930, 0.0, CHEF_KNIFE_Z)
    if f <= 1898:
        t = _smoothstep(1861.0, 1898.0, f)
        x = _lerp(39.972, LAYER_X["kevlar_weave"] - 0.001, t)
    elif f <= 2030:
        t = _smoothstep(1898.0, 2030.0, f)
        x = _lerp(LAYER_X["kevlar_weave"] - 0.001, LAYER_X["kevlar_weave"] + 0.044, t)
    else:
        x = LAYER_X["kevlar_weave"] + 0.044
    return (x, 0.0, CHEF_KNIFE_Z)


def heart_beat_phase_at(f: float) -> float:
    """Physiological double-peak LUB-DUB cardiac contraction pulse [0..1]."""
    t_s = f / float(FPS)
    if 259 <= f <= 330:
        cyc = ((f - 270.0) / 48.0) % 1.0
    elif 1231 <= f <= 1410:
        cyc = ((f - 1234.0) / 50.0) % 1.0
    else:
        cyc = (t_s * 1.28) % 1.0
    lub = math.exp(-((cyc - 0.14) / 0.055) ** 2)
    dub = 0.62 * math.exp(-((cyc - 0.34) / 0.065) ** 2)
    return _clamp(lub + dub, 0.0, 1.0)


def defender_recoil_offset_at(f: float) -> tuple[float, float, float]:
    """Subtle kinetic chest-impact stagger (+X = backward away from shooter) in Beat 6A."""
    if f < 2089 or f > TOTAL_FRAMES:
        return (0.0, 0.0, 0.0)
    hit = _smoothstep(2089.0, 2108.0, f) * (1.0 - _smoothstep(2110.0, 2160.0, f))
    return (0.055 * hit, 0.0, -0.012 * hit)


def plucked_slug_world_at(f: float) -> tuple[float, float, float]:
    """Smoking flattened copper slug plucked from Defender's vest in Beat 6A and flicked away."""
    vest_pt = (1.230, -0.095, 1.365)
    hold_pt = (1.125, -0.215, 1.415)
    if f < 2165:
        return vest_pt
    if f <= 2208:
        t = _smoothstep(2165.0, 2208.0, f)
        return _lerp3(vest_pt, hold_pt, t)
    if f <= 2245:
        return hold_pt
    t = _clamp((f - 2245.0) / 35.0, 0.0, 1.0)
    return (
        hold_pt[0] - 0.95 * t,
        hold_pt[1] - 0.55 * t,
        hold_pt[2] + 0.14 * t - 0.32 * t * t,
    )


# ── Master Camera Choreography (`camera_pose_at(f)`) ──
# Strict 180-Degree Axis: EVERY camera frame stays at `cam_y <= -0.32 m` looking toward `+Y`!
# Exact Loop Lock: `camera_pose_at(2340) == camera_pose_at(1)`!

_FRAME1_CAM = (-0.98, -0.62, 1.39)
_FRAME1_TGT = (-0.86, 0.00, 1.37)
_FRAME1_LENS = 85.0
_FRAME1_FSTOP = 2.4


def camera_pose_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    """Return `(cam_pos, look_target, lens_mm, fstop, focus_dist_m)` for any frame `f in 1..2340`."""
    fi = float(f)

    # 1A (1..60): AK-47 muzzle blast macro — tight 85mm tracking barrel exit
    if fi <= 60.0:
        t = _smoothstep(1.0, 60.0, fi)
        bx = stage1_bullet_world_at(fi)[0]
        cam = (bx - 0.10 * (1.0 - t) - 0.04 * t, _lerp(-0.62, -0.58, t), _lerp(1.39, 1.38, t))
        tgt = (bx + 0.02 * (1.0 - t), 0.00, 1.37)
        lens, fstop = _lerp(_FRAME1_LENS, 78.0, t), _lerp(_FRAME1_FSTOP, 2.4, t)

    # 1B (61..258): EPIC 3.3-SECOND HOLLYWOOD BULLET-TRACKING ORBIT RIDE!
    # Camera flies 0.34m alongside spinning copper bullet, arcing from front-3/4 to rear-3/4 as SWAT looms ahead!
    elif fi <= 258.0:
        t = (fi - 61.0) / (258.0 - 61.0)
        bx, by, bz = stage1_bullet_world_at(fi)
        # Smooth cinema orbit around bullet from front-right (+0.16 X) to trailing-left (-0.20 X) so Defender looms ahead!
        orbit_dx = _lerp(+0.18, -0.24, _smoothstep(0.0, 1.0, t))
        orbit_dy = _lerp(-0.34, -0.44, math.sin(t * math.pi * 0.65))
        orbit_dz = _lerp(+0.035, +0.015, t)
        cam = (bx + orbit_dx, by + orbit_dy, bz + orbit_dz)
        # Aim slightly ahead of bullet tip so both gleaming bullet + looming Defender stay dramatically framed
        tgt = (bx + _lerp(-0.01, +0.06, t), by, bz)
        lens, fstop = _lerp(64.0, 52.0, t), _lerp(2.2, 2.6, t)

    # 1C (259..330): Push-in chest macro -> bullet freezes 1cm from vest & Peephole reveals photoreal heart!
    elif fi <= 330.0:
        t = _smoothstep(259.0, 330.0, fi)
        cam = _lerp3((0.76, -0.94, 1.385), (0.86, -0.72, 1.372), t)
        tgt = _lerp3((1.25, -0.05, 1.365), (1.27, -0.04, 1.360), t)
        lens, fstop = _lerp(76.0, 84.0, t), 3.2

    # 2A (331..560): Stage 2 3D EXPLODED LAYER SHOWCASE Pt 1 (Cordura -> Ceramic -> 30-Ply Kevlar!)
    elif fi <= 560.0:
        t = _smoothstep(331.0, 560.0, fi)
        cam = _lerp3((39.70, -0.84, 1.445), (39.78, -0.80, 1.432), t)
        tgt = _lerp3((40.00, 0.04, STAGE2_CENTER_Z + 0.012), (40.02, 0.04, STAGE2_CENTER_Z + 0.012), t)
        lens, fstop = _lerp(46.0, 48.0, t), 7.1

    # 2B (561..780): Stage 2 3D EXPLODED LAYER SHOWCASE Pt 2 (UHMWPE -> Trauma Foam -> SNAP SHUT!)
    elif fi <= 780.0:
        t = _smoothstep(561.0, 780.0, fi)
        cam = _lerp3((39.78, -0.80, 1.432), (39.76, -0.64, 1.412), t)
        tgt = _lerp3((40.02, 0.04, STAGE2_CENTER_Z + 0.012), (40.03, 0.03, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(48.0, 58.0, t), 7.1

    # 3A (781..1008): IMPACT! Front-3/4 Ceramic Sacrifice — bullet rips Cordura & shatters 36 Voronoi shards!
    elif fi <= 1008.0:
        t = _smoothstep(781.0, 1008.0, fi)
        cam = _lerp3((39.74, -0.38, 1.402), (39.80, -0.36, 1.388), t)
        tgt = _lerp3((40.004, 0.015, STAGE2_CENTER_Z), (40.014, 0.015, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(72.0, 74.0, t), 5.6

    # 3B (1009..1230): Front-3/4 30-Ply Golden Kevlar Catcher's Mitt — glowing shockwaves & dead stop!
    elif fi <= 1230.0:
        t = _smoothstep(1009.0, 1230.0, fi)
        cam = _lerp3((39.75, -0.38, 1.395), (40.14, -0.40, 1.388), t)
        tgt = _lerp3((40.018, 0.015, STAGE2_CENTER_Z), (40.030, 0.015, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(72.0, 70.0, t), 5.6

    # 4A (1231..1410): CLIMAX 350ms SILENCE — Side Thoracic X-Ray showing 38mm bulge vs ribs & photoreal heart!
    elif fi <= 1410.0:
        t = _smoothstep(1231.0, 1410.0, fi)
        cam = _lerp3((40.02, -0.52, 1.385), (40.04, -0.48, 1.378), t)
        tgt = _lerp3((40.068, 0.010, STAGE2_CENTER_Z), (40.078, 0.010, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(66.0, 72.0, t), 6.3

    # 4B (1411..1650): Trauma Foam spreading red shock into wide safe cyan wave right before ribs & heart
    elif fi <= 1650.0:
        t = _smoothstep(1411.0, 1650.0, fi)
        cam = _lerp3((40.00, -0.50, 1.390), (40.05, -0.54, 1.380), t)
        tgt = _lerp3((40.060, 0.010, STAGE2_CENTER_Z), (40.076, 0.010, STAGE2_CENTER_Z), t)
        lens, fstop = _lerp(66.0, 70.0, t), 6.3

    # 5A (1651..1860): Front-3/4 Soft Kevlar vs 9mm — Ceramic Plate lifts upward; blunt 9mm caught in golden weave
    elif fi <= 1860.0:
        t = _smoothstep(1651.0, 1860.0, fi)
        cam = _lerp3((39.74, -0.38, 1.428), (39.78, -0.35, 1.422), t)
        tgt = _lerp3((40.014, 0.010, PISTOL_9MM_Z), (40.022, 0.010, PISTOL_9MM_Z), t)
        lens, fstop = _lerp(76.0, 80.0, t), 5.6

    # 5B (1861..2088): Front-3/4 Ultra-Macro Kitchen Knife Paradox — steel tip parts two golden yarns & slides cleanly through
    elif fi <= 2088.0:
        t = _smoothstep(1861.0, 2088.0, fi)
        cam = _lerp3((39.78, -0.35, 1.350), (39.84, -0.33, 1.342), t)
        tgt = _lerp3((40.018, 0.010, CHEF_KNIFE_Z), (40.032, 0.010, CHEF_KNIFE_Z), t)
        lens, fstop = _lerp(82.0, 88.0, t), 5.0

    # 6A (2089..2285): Golden-Hour Survivor Payoff — Defender recoils, plucks smoking flat slug, smirks & flicks!
    elif fi <= 2285.0:
        t = _smoothstep(2089.0, 2285.0, fi)
        cam = _lerp3((0.52, -1.58, 1.44), (0.64, -1.42, 1.46), t)
        tgt = _lerp3((1.24, -0.02, 1.46), (1.26, -0.02, 1.48), t)
        lens, fstop = _lerp(52.0, 56.0, t), 2.4

    # 6B (2286..2340): Crisp Whip-Pan Match Loop back to exact Frame-1 AK-47 muzzle (`f=2340 == f=1`)
    else:
        t = _smoothstep(2286.0, float(TOTAL_FRAMES), fi)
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
    fx = look_target[0] - cam_pos[0]
    fy = look_target[1] - cam_pos[1]
    fz = look_target[2] - cam_pos[2]
    fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1e-9
    fwd = (fx / fl, fy / fl, fz / fl)

    rx, ry, rz = fwd[1], -fwd[0], 0.0
    rl = math.sqrt(rx * rx + ry * ry) or 1e-9
    right = (rx / rl, ry / rl, 0.0)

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

    return ((cx / depth) / half_w, (cy / depth) / half_h, depth)


def _self_test() -> None:
    c1 = camera_pose_at(1)
    c_end = camera_pose_at(TOTAL_FRAMES)
    max_err = max(
        max(abs(a - b) for a, b in zip(c1[0], c_end[0])),
        max(abs(a - b) for a, b in zip(c1[1], c_end[1])),
        abs(c1[2] - c_end[2]),
        abs(c1[3] - c_end[3]),
    )
    assert max_err < 1e-9, f"Loop mismatch: {max_err}"
    max_cam_y = max(camera_pose_at(f)[0][1] for f in range(1, TOTAL_FRAMES + 1))
    assert max_cam_y <= -0.32, f"180-deg violation: {max_cam_y:.4f}"
    total_words = sum(len(seg["text"].split()) for seg in VOICE_SEGMENTS)
    assert VOICE_SEGMENTS[-1]["end_s"] <= DURATION_S - 0.90
    print(f"bpj_contract.py V17.2 SELF-TEST PASSED: {TOTAL_FRAMES}f ({DURATION_S}s), {total_words} words, max_cam_y={max_cam_y:.3f}m, loop_err={max_err:.1e}.")


if __name__ == "__main__":
    _self_test()
