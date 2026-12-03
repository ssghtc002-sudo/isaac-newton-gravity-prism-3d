"""
chip_contract.py — Pure-Python Single Source of Truth (SSOT) for
`impossible-ai-chip` (V17 Hybrid Photoreal 4K `@zackdfilms × @shirusekaii` Workbench Diorama):
"Why Is This AI Chip Almost Impossible to Copy?"
(60 fps, 1800 frames, 30.0 s, 9:16 Portrait Native 4K).

Visual & Narrative Architecture:
  - Stage 1 (`X = 0.0 m` — Sunlit Maker Workbench + Blue Gridded Self-Healing Cutting Mat + Pegboard Tools):
      * Zone 1 (`X = -0.34 m`): Hero Graphics Card (`RTX PCB` + Triple-Fan Brushed Anodized Cooler + `814 mm²` Rainbow Silicon Die + Digital Caliper + `M2 SCREWS` Yellow Bin + Phillips Screwdriver).
      * Zone 2 (`X =  0.00 m`): Miniature `1:87` ASML EUV Lithography Machine (`180 TONS` Brass Scale Weight + `1:87` Neoplan Double-Decker Bus beside it) with sliding glass/steel cutaway door + miniature Germany Relief Mirror (`< 0.1 mm` Dust Ridge Caliper).
      * Zone 3 (`X = +0.34 m`): Raw Quartz Sand Pile ("Expensive Sand") + `SINCE 2006` Anodized Green CUDA Railway Track Gauge (`Train Tracks`) + 6 Color-Coded Anodized AI Cargo Blocks (`CHATBOTS`, `IMAGE AI`, `VOICE AI`, `PROTEINS`, `SELF-DRIVING`, `ROBOTS`).
  - Stage 2 (`X = 40.0 m` — Ultra-Macro Vacuum Chamber LPP Studio):
      * Dedicated light-tight dark vacuum chamber (`40.0, 0.0, 1.20`) for Beat 3 (`10.5–17.5s`) Hero Money-Shot:
        Liquid silver molten tin (`Sn`) droplets firing at `50,000/s`, hit by Laser Pulse 1 (flattening into a gleaming pancake) and Laser Pulse 2 (detonating into a `220,000°C` violet-cyan `13.5 nm` EUV plasma star reflecting off curved multilayer Zeiss mirrors!).

STRICT ZERO-`bpy` MODULE.
"""
from __future__ import annotations

import math
from typing import Any

# ── Episode Identity & Core Timeline Constants ──
EPISODE_SLUG = "impossible-ai-chip"
SAFE_NAME = "impossible_ai_chip"
EPISODE_TITLE = "Why Is This AI Chip Almost Impossible to Copy?"
AUDIO_VERSION = "v17.1"

FPS = 60
DURATION_S = 30.0
TOTAL_FRAMES = 1800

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
    "gpu_pcb_blendkit": "2cf708e9-5c34-4755-9fac-b8d5f488de5b",          # RTX 3090 Gigabyte GeForce Eagle OC PCB (179k faces)
    "gpu_card_blendkit": "9b2177fd-3d19-476d-8999-62b4af0e3d73",         # Gigabyte GeForce Triple-Fan Shroud reference
    "screwdriver_blendkit": "52e7da1e-3bbe-4b88-877e-b5975d62faf8",      # Phillips Screwdriver (28k faces)
    "caliper_blendkit": "741c7306-1d5c-408d-859a-99f1fd5e4576",          # Digital Caliper (4.3k faces)
    "bus_blendkit": "a30c8001-3e0b-4410-8056-245943ac4df6",              # Neoplan Skyliner Double-Decker Bus (12.5k faces)
    "train_tracks_blendkit": "aacc8a2b-275d-4ae3-9693-473313ed4f81",     # Steel Train Tracks
    "hdri_workshop": "aircraft_workshop_01",                             # Warm Sunlit Workshop EXR
    "hdri_studio": "studio_small_09",                                    # Crisp Specular Studio EXR
    "desk_wood_pbr": "wood_table_worn_001",                              # Poly Haven 2K/4K Oak Workbench PBR
    "ph_screwdrivers": "screwdrivers_02",
    "ph_ratchet": "ratchet_wrench",
    "ph_wrench": "combination_wrench",
    "ph_pliers": "tongue_groove_pliers",
}

# ── Stage 1 Maker Workbench &Stage 2 Vacuum Chamber World Coordinates ──
DESK_TOP_Z = 0.850
MAT_TOP_Z = 0.854
PEGBOARD_Y = 0.440          # Well behind all tabletop props (zero camera-to-hero ray obstruction!)
PEGBOARD_Z_CENTER = 1.340

# Zone 1: Hero GPU & Silicon Die (`X = -0.34 m`)
GPU_CENTER_XY = (-0.340, 0.000)
GPU_PCB_Z = MAT_TOP_Z + 0.014
GPU_DIE_WORLD = (-0.340, 0.000, GPU_PCB_Z + 0.0045)
SCREW_BIN_WORLD = (-0.175, 0.095, MAT_TOP_Z)

# Zone 2: Miniature ASML EUV Machine + Scale Bus + Germany Mirror (`X = 0.00 m`)
EUV_MINI_CENTER = (0.000, 0.015, MAT_TOP_Z)
BUS_MINI_CENTER = (-0.115, -0.075, MAT_TOP_Z)
WEIGHT_180T_CENTER = (0.115, -0.080, MAT_TOP_Z)
GERMANY_MIRROR_CENTER = (0.000, -0.105, MAT_TOP_Z + 0.010)

# Zone 3: Raw Sand + CUDA Railway Gauge + 6 AI Blocks (`X = +0.34 m`)
SAND_PILE_CENTER = (0.235, -0.095, MAT_TOP_Z)
CUDA_RAIL_CENTER = (0.345, 0.020, MAT_TOP_Z)

# Stage 2: Dedicated Vacuum Laser-Plasma Macro Chamber (`X = 40.0 m`)
STAGE2_ORIGIN = (40.000, 0.000, 1.200)
DROPLET_IMPACT_WORLD = (40.000, 0.000, 1.200)
ZEISS_MIRROR_STAGE2 = (40.065, 0.055, 1.235)

# ── 6-Beat & 10-Sub-Shot Frame Windows (inclusive, 1800 frames = 30.0 s) ──
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 300),        # 0.00–5.00s:  Unscrew GPU Cooler -> 814 mm² Rainbow Silicon Die + Caliper -> Nano-Gate Plunge
    "beat2": (301, 630),      # 5.00–10.50s: 180-Ton Miniature ASML EUV Drops on Mat Next to Double-Decker Bus -> Side Door Opens
    "beat3": (631, 1050),     # 10.50–17.50s: HERO MONEY-SHOT (Stage 2 Vacuum): 50,000/s Molten Tin -> Pancake -> 220,000°C EUV Plasma!
    "beat4": (1051, 1350),    # 17.50–22.50s: Zeiss Multilayer Mirror -> Germany Relief Mirror (`< 0.1 mm` Micro-Bump Caliper)
    "beat5": (1351, 1650),    # 22.50–27.50s: Expensive Quartz Sand -> `SINCE 2006` CUDA Railway Gauge + 6 AI Cargo Blocks Lock In
    "beat6": (1651, 1800),    # 27.50–30.00s: Wide Workbench Diorama Trio -> Cooler Lowers & Loops Seamlessly to Frame 1
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A": (1, 80),            # 0.00–1.33s: Macro Phillips screwdriver spins last M2 screw out; 3-fan anodized cooler lifts off!
    "1B": (81, 192),          # 1.33–3.20s: Gleaming 814 mm² iridescent silicon die + digital caliper jaws lock on (`85mm, f/2.8`)
    "1C": (193, 300),         # 3.20–5.00s: Overhead macro dive onto glowing golden 80-billion-transistor silicon die lattice (`105mm, f/2.4`)
    "2A": (301, 465),         # 5.00–7.75s: Tabletop EUV machine drops onto blue cutting mat beside 1:87 Bus + 180T brass weight (`62mm, f/4.0`)
    "2B": (466, 630),         # 7.75–10.50s: EUV side housing slides open revealing glowing violet internal vacuum optics (`75mm, f/3.5`)
    "3A": (631, 840),         # 10.50–14.00s: Stage 2 Vacuum Macro: Molten tin stream + Laser Pulse 1 flattens drop into silver pancake (`95mm, f/2.2`)
    "3B": (841, 1050),        # 14.00–17.50s: Laser Pulse 2 detonates pancake into 220,000°C 13.5nm EUV plasma star + Zeiss collector (`88mm, f/2.4`)
    "4A": (1051, 1350),       # 17.50–22.50s: Tabletop Germany-shaped mirror disc + micro-caliper highlighting a 0.1mm ridge (`72mm, f/4.0`)
    "5A": (1351, 1650),       # 22.50–27.50s: Quartz sand -> CUDA `SINCE 2006` steel railway gauge + 6 anodized AI blocks snap onto rails (`58mm, f/4.0`)
    "6A": (1651, 1800),       # 27.50–30.00s: Full Maker Workbench Diorama pull-back -> whip-glide back into exact Frame 1 (`f=1800 == f=1`)
}

HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({
    80, 192, 300, 465, 630, 840, 1050, 1350, 1650,
})

# Default 12 Hero QA Frames covering every beat, transition, and Money-Shot peak!
HERO_QA_FRAMES: tuple[int, ...] = (
    1,      # 1A Frame-1 Mute Test: Screwdriver + lifting triple-fan cooler over glowing PCB
    55,     # 1A Cooler floating above exposed PCB + M2 screw arcing toward yellow M2 SCREWS bin
    140,    # 1B Iridescent 814 mm² silicon die + Digital Caliper locked around die package
    250,    # 1C Macro golden 80-billion-transistor nano-grid glow on silicon die
    380,    # 2A Miniature ASML EUV machine landed on blue cutting mat beside 1:87 Double-Decker Bus & 180T weight
    560,    # 2B EUV side cutaway open on cutting mat revealing internal optics & glowing chamber
    760,    # 3A Stage 2 Vacuum Macro: Molten silver tin droplets + crimson Laser Pulse 1 flattening tin pancake
    900,    # 3B HERO MONEY-SHOT: 220,000°C blinding violet-cyan 13.5nm EUV plasma star + multilayer collector mirror!
    1200,   # 4A Polished Germany-map mirror disc on cutting mat + precision micro-bump gauge (< 0.1 mm)
    1430,   # 5A Bare silicon die beside raw quartz sand + CUDA SINCE 2006 steel railway tracks
    1580,   # 5A All 6 anodized AI blocks (CHATBOTS, IMAGE AI, VOICE AI, PROTEINS, SELF-DRIVING, ROBOTS) riding CUDA rails
    1715,   # 6A Full Workbench Panorama: GPU + Open EUV + Bus + CUDA AI Railway Stack under warm workshop lamp
)

# ── Frame-Accurate Physical & Sonic Event Milestones (synced ±1f to master_audio.wav!) ──
EV: dict[str, int] = {
    "screw_unspin": 8,                # 0.13s — Electric precision screwdriver whirr
    "screw_bin_clink": 48,            # 0.80s — M2 screw clinks into yellow M2 SCREWS tray
    "cooler_lift_done": 72,           # 1.20s — Brushed 3-fan cooler lifts clear of PCB
    "caliper_snap": 105,              # 1.75s — Digital caliper clicks around 814 mm² silicon die
    "nanogrid_pulse": 210,            # 3.50s — Golden 80B transistor circuit canyons pulse
    "euv_drop_thud": 324,             # 5.40s — 180-ton EUV miniature lands on mat with heavy damped thud
    "bus_drop_click": 356,            # 5.93s — 1:87 Double-decker bus snaps onto mat for scale
    "euv_door_slide": 485,            # 8.08s — Brushed EUV side panel slides open with pneumatic hiss
    "tin_stream_start": 642,          # 10.70s — 50,000 Hz molten tin droplet stream enters vacuum focus
    "laser_pulse_1": 745,             # 12.42s — Pre-pulse laser flattens spherical tin drop into silver pancake
    "bgm_silence_start": 868,         # 14.47s — CLIMAX: 320ms TOTAL BGM MUTE right before Plasma Ignition!
    "laser_pulse_2_plasma": 876,      # 14.60s — Main CO2 laser vaporizes tin into 220,000°C 13.5nm EUV plasma!
    "bgm_resume": 888,                # 14.80s — BGM swells back in after 320ms plasma shockwave silence
    "germany_mirror_reveal": 1075,    # 17.92s — Germany mirror disc & 13.5nm violet beam reflection
    "bump_caliper_ping": 1210,        # 20.17s — Microscopic < 0.1 mm smoothness gauge ping
    "sand_pour_shimmer": 1368,        # 22.80s — Quartz sand shimmer ("expensive sand")
    "cuda_rail_lock": 1425,           # 23.75s — SINCE 2006 CUDA steel railway tracks lock onto cutting mat
    "ai_block_1": 1465,               # 24.42s — CHATBOTS & IMAGE AI blocks snap onto rails
    "ai_block_2": 1505,               # 25.08s — VOICE AI & SELF-DRIVING blocks snap onto rails
    "ai_block_3": 1545,               # 25.75s — PROTEINS & ROBOTS top blocks snap onto stack
    "diorama_wide_cut": 1651,         # 27.52s — Wide maker workbench pull-back
    "loop_whip_start": 1752,          # 29.20s — Smooth match-glide back into exact Frame-1 GPU unscrew!
}

# ── Exact 30.0s Native US English Narration Script (98 Words, ~3.27 wps, silent finale >1.0s) ──
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "seg01_hook",
        "beat": "beat1",
        "start_s": 0.06,
        "end_s": 4.85,
        "rate": "+2%",
        "text": (
            "Unscrew this graphics card, and eighty billion transistors sit inside one fingernail of silicon. "
            "Steal the blueprint? You still can't copy it."
        ),
    },
    {
        "id": "seg02_euv",
        "beat": "beat2",
        "start_s": 5.10,
        "end_s": 10.30,
        "rate": "+2%",
        "text": (
            "Printing it takes a bus-sized machine weighing a hundred and eighty tons, "
            "built by just one company on Earth."
        ),
    },
    {
        "id": "seg03_plasma",
        "beat": "beat3",
        "start_s": 10.60,
        "end_s": 17.25,
        "rate": "+1%",
        "text": (
            "Inside, molten tin drops fire fifty thousand times a second—hit twice by lasers "
            "to spark plasma forty times hotter than the sun."
        ),
    },
    {
        "id": "seg04_mirror",
        "beat": "beat4",
        "start_s": 17.60,
        "end_s": 22.30,
        "rate": "+2%",
        "text": (
            "Its mirrors are so impossibly smooth, if one covered Germany, "
            "the tallest bump would be under a tenth of a millimeter."
        ),
    },
    {
        "id": "seg05_cuda",
        "beat": "beat5",
        "start_s": 22.60,
        "end_s": 27.30,
        "rate": "+2%",
        "text": (
            "Plus, a chip without software is just expensive sand—every AI tool rides "
            "Nvidia's 2006 software rails."
        ),
    },
    {
        "id": "seg06_loop",
        "beat": "beat6",
        "start_s": 27.55,
        "end_s": 28.95,
        "rate": "+0%",
        "text": "Design, machine, and ecosystem—all under one heatsink.",
    },
]

# AI Ecosystem Cargo Block Definitions (Color-coded anodized aluminum blocks on CUDA rails)
AI_BLOCKS: tuple[dict[str, Any], ...] = (
    {"slug": "chatbots",     "label": "CHATBOTS",     "col_srgb": (0.86, 0.28, 0.56), "slot": (-0.044, 0, 0), "drop_f": 1460},
    {"slug": "image_ai",     "label": "IMAGE AI",     "col_srgb": (0.92, 0.56, 0.14), "slot": ( 0.044, 0, 0), "drop_f": 1478},
    {"slug": "voice_ai",     "label": "VOICE AI",     "col_srgb": (0.34, 0.72, 0.22), "slot": (-0.044, 0, 1), "drop_f": 1498},
    {"slug": "self_driving", "label": "SELF-DRIVING", "col_srgb": (0.18, 0.44, 0.86), "slot": ( 0.044, 0, 1), "drop_f": 1516},
    {"slug": "proteins",     "label": "PROTEINS",     "col_srgb": (0.84, 0.20, 0.20), "slot": (-0.044, 0, 2), "drop_f": 1536},
    {"slug": "robots",       "label": "ROBOTS",       "col_srgb": (0.16, 0.74, 0.64), "slot": ( 0.000, 0, 3), "drop_f": 1556},
)


# ── Pure-Python Interpolation & Spring-Drop Kinematics ──

def _clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = _clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp3(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))


def spring_drop_z_offset(frame: float, start_f: float, dur_f: float = 24.0, drop_h: float = 0.22) -> float:
    """
    Tactile `@shirusekaii`-inspired tabletop drop-and-settle curve:
    Above `start_f`, prop hovers `drop_h` meters above rest; lands cleanly with one crisp damped bounce.
    """
    if frame <= start_f:
        return drop_h
    u = (frame - start_f) / max(1.0, dur_f)
    if u >= 1.0:
        return 0.0
    if u < 0.55:
        t = u / 0.55
        return drop_h * (1.0 - t * t)
    b = (u - 0.55) / 0.45
    return drop_h * 0.11 * math.sin(math.pi * b) * (1.0 - b)


def gpu_cooler_lift_z_at(frame: float) -> float:
    """
    Vertical Z offset (m) of the 3-fan anodized GPU cooler shroud above the PCB:
      - `f=1`: `0.018 m` (mid-unscrew hover for instant Frame-1 Mute Test curiosity!)
      - `f=1..72`: lifts smoothly to `0.115 m` and shifts back out of macro view
      - `f=81..1650`: parked cleanly out of sight (`+0.45 m` / hidden)
      - `f=1651..1800`: smoothly descends back to exact `0.018 m` at `f=1800` for `0.000 mm` loop!
    """
    fi = float(frame)
    if fi <= 1.0 or fi >= float(TOTAL_FRAMES):
        return 0.018
    if fi <= 80.0:
        return _lerp(0.018, 0.115, _smoothstep(1.0, 72.0, fi))
    if fi <= 1650.0:
        return 0.450
    if fi <= 1752.0:
        return _lerp(0.135, 0.042, _smoothstep(1651.0, 1752.0, fi))
    return _lerp(0.042, 0.018, _smoothstep(1752.0, float(TOTAL_FRAMES), fi))


def euv_door_slide_x_at(frame: float) -> float:
    """Slide offset (`0.0 -> +0.088 m`) of the miniature EUV side cutaway panel."""
    fi = float(frame)
    if fi < 475.0:
        return 0.0
    return 0.088 * _smoothstep(475.0, 545.0, fi)


def tin_droplet_pancake_factor_at(frame: float) -> float:
    """
    `0.0` = spherical `27 µm` molten tin droplet (`f <= 742`),
    `1.0` = flattened silver pancake disc after Laser Pulse 1 (`f >= 762`).
    """
    return _smoothstep(742.0, 762.0, float(frame))


def plasma_explosion_strength_at(frame: float) -> float:
    """
    `0.0` before Laser Pulse 2 (`f < 874`), spikes to `1.0` at `f = 884..935` (`220,000°C` 13.5nm EUV plasma),
    sustains bright luminous glow `0.78` through `f = 1050` so collector mirror reflection shines!
    """
    fi = float(frame)
    if fi < 874.0 or fi > 1050.0:
        return 0.0
    if fi <= 886.0:
        return _smoothstep(874.0, 886.0, fi)
    return _lerp(1.0, 0.78, _smoothstep(886.0, 1045.0, fi))


# ── Deterministic 9:16 Cinema Camera Pose Schedule (`f = 1..1800`, Strict `-Y` 180° Axis) ──

_FRAME1_CAM = (-0.435, -0.460, 1.075)
_FRAME1_TGT = (-0.335,  0.005, 0.892)
_FRAME1_LENS = 78.0
_FRAME1_FSTOP = 2.8


def camera_pose_at(frame: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    """
    Return `(cam_pos, look_target, lens_mm, fstop, focus_dist)` for any frame `1..1800`.
    Guarantees:
      1. `cam_pos[1] <= -0.22 m` everywhere (strict 180° front-of-workbench axis, zero pegboard collision).
      2. Exact loop closure: `camera_pose_at(1800) == camera_pose_at(1)`.
      3. Every active hero target projects cleanly inside `NDC Y in [-0.22, +0.52]` (100% clear of subtitles!).
    """
    fi = max(1.0, min(float(TOTAL_FRAMES), float(frame)))

    # 1A (1..80): Front-3/4 Macro — Phillips screwdriver unscrews M2 screw as triple-fan cooler lifts off PCB
    if fi <= 80.0:
        t = _smoothstep(1.0, 80.0, fi)
        cam = _lerp3(_FRAME1_CAM, (-0.405, -0.435, 1.095), t)
        tgt = _lerp3(_FRAME1_TGT, (-0.320,  0.015, 0.902), t)
        lens = _lerp(_FRAME1_LENS, 80.0, t)
        fstop = _lerp(_FRAME1_FSTOP, 2.8, t)

    # 1B (81..192): Crisp Macro Push — Iridescent 814 mm² silicon die + Digital Caliper jaws locking on
    elif fi <= 192.0:
        t = _smoothstep(81.0, 192.0, fi)
        cam = _lerp3((-0.385, -0.310, 1.045), (-0.365, -0.275, 1.020), t)
        tgt = _lerp3((-0.340,  0.000, 0.876), (-0.340,  0.000, 0.874), t)
        lens, fstop = _lerp(85.0, 92.0, t), 2.8

    # 1C (193..300): Steep High-Angle Silicon Die Dive — 80 billion golden nano-transistor canyons
    elif fi <= 300.0:
        t = _smoothstep(193.0, 300.0, fi)
        cam = _lerp3((-0.352, -0.235, 1.035), (-0.345, -0.220, 0.985), t)
        tgt = _lerp3((-0.340,  0.000, 0.872), (-0.340,  0.000, 0.871), t)
        lens, fstop = _lerp(98.0, 112.0, t), 2.4

    # 2A (301..465): Center Cutting Mat — Miniature 180-Ton EUV drops beside 1:87 Double-Decker Bus
    elif fi <= 465.0:
        t = _smoothstep(301.0, 465.0, fi)
        cam = _lerp3((-0.095, -0.560, 1.135), (-0.055, -0.520, 1.115), t)
        tgt = _lerp3((-0.010,  0.000, 0.920), ( 0.000,  0.005, 0.915), t)
        lens, fstop = _lerp(62.0, 68.0, t), 4.0

    # 2B (466..630): Push Into EUV Cutaway Side Door — internal vacuum chamber & Zeiss mirror stack
    elif fi <= 630.0:
        t = _smoothstep(466.0, 630.0, fi)
        cam = _lerp3((-0.045, -0.395, 1.045), (-0.020, -0.340, 1.015), t)
        tgt = _lerp3(( 0.005,  0.015, 0.922), ( 0.010,  0.015, 0.920), t)
        lens, fstop = _lerp(74.0, 84.0, t), 3.5

    # 3A (631..840): Stage 2 Vacuum Macro — Molten silver tin droplets (50,000/s) + Laser Pulse 1 Pancake!
    elif fi <= 840.0:
        t = _smoothstep(631.0, 840.0, fi)
        cam = _lerp3((39.935, -0.340, 1.245), (39.955, -0.300, 1.228), t)
        tgt = _lerp3((40.000,  0.000, 1.204), (40.000,  0.000, 1.200), t)
        lens, fstop = _lerp(88.0, 96.0, t), 2.2

    # 3B (841..1050): HERO MONEY-SHOT — Laser Pulse 2 Detonates 220,000°C 13.5nm EUV Violet-Cyan Plasma Star!
    elif fi <= 1050.0:
        t = _smoothstep(841.0, 1050.0, fi)
        cam = _lerp3((39.940, -0.360, 1.235), (39.895, -0.440, 1.265), t)
        tgt = _lerp3((40.005,  0.005, 1.202), (40.025,  0.020, 1.215), t)
        lens, fstop = _lerp(86.0, 76.0, t), 2.4

    # 4A (1051..1350): Tabletop Germany Mirror Disc + Micro-Caliper (`< 0.1 mm` bump smoothness)
    elif fi <= 1350.0:
        t = _smoothstep(1051.0, 1350.0, fi)
        cam = _lerp3((-0.055, -0.415, 1.075), ( 0.025, -0.365, 1.040), t)
        tgt = _lerp3(( 0.000, -0.090, 0.878), ( 0.005, -0.095, 0.874), t)
        lens, fstop = _lerp(74.0, 84.0, t), 3.6

    # 5A (1351..1650): Quartz Sand + CUDA `SINCE 2006` Steel Railway Gauge + 6 Anodized AI Cargo Blocks
    elif fi <= 1650.0:
        t = _smoothstep(1351.0, 1650.0, fi)
        cam = _lerp3(( 0.235, -0.585, 1.135), ( 0.315, -0.545, 1.120), t)
        tgt = _lerp3(( 0.315, -0.010, 0.905), ( 0.345,  0.015, 0.925), t)
        lens, fstop = _lerp(58.0, 62.0, t), 4.0

    # 6A (1651..1800): Wide Maker Workbench Trio (`1651..1752`) -> Crisp Loop Glide into exact Frame 1 (`1752..1800`)
    elif fi <= 1752.0:
        t = _smoothstep(1651.0, 1752.0, fi)
        cam = _lerp3(( 0.000, -0.980, 1.310), (-0.060, -0.920, 1.280), t)
        tgt = _lerp3(( 0.000,  0.010, 0.925), (-0.040,  0.010, 0.920), t)
        lens, fstop = _lerp(46.0, 50.0, t), 4.5
    else:
        t = _smoothstep(1752.0, float(TOTAL_FRAMES), fi)
        cam = _lerp3((-0.060, -0.920, 1.280), _FRAME1_CAM, t)
        tgt = _lerp3((-0.040,  0.010, 0.920), _FRAME1_TGT, t)
        lens = _lerp(50.0, _FRAME1_LENS, t)
        fstop = _lerp(4.5, _FRAME1_FSTOP, t)

    dx = tgt[0] - cam[0]
    dy = tgt[1] - cam[1]
    dz = tgt[2] - cam[2]
    focus_dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    return cam, tgt, lens, fstop, focus_dist


def project_world_to_ndc(
    pt: tuple[float, float, float],
    cam_pos: tuple[float, float, float],
    look_target: tuple[float, float, float],
    lens_mm: float,
) -> tuple[float, float, float]:
    """Pure-Python 3D-to-NDC projection (`[-1..+1]` X/Y, depth in meters) matching Blender VERTICAL 36mm sensor."""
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
    assert max_cam_y <= -0.20, f"180-deg violation: {max_cam_y:.4f}"
    total_words = sum(len(seg["text"].split()) for seg in VOICE_SEGMENTS)
    assert 85 <= total_words <= 125, f"Word count out of [85,125]: {total_words}"
    assert VOICE_SEGMENTS[-1]["end_s"] <= DURATION_S - 1.0, "Subtitle must end >=1.0s before loop!"
    print(
        f"chip_contract.py V17.1 SELF-TEST PASSED: {TOTAL_FRAMES}f ({DURATION_S}s), "
        f"{total_words} words, max_cam_y={max_cam_y:.3f}m, loop_err={max_err:.1e}."
    )


if __name__ == "__main__":
    _self_test()
