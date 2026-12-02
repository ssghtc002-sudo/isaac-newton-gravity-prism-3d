"""
vest_contract.py — Pure-Python Single Source of Truth (SSOT)
Episode: `how-bulletproof-vest-works` — "How a Bulletproof Vest Works"

Clean, bright @zackdfilms-style 3D science Short (35.0s, 2100 frames @ 60fps):
  - Bright sky-blue studio cyclorama (#4F98E8 -> #A2D5FF)
  - Real Blendkit Glock 9mm + Blendkit 9mm Parabellum copper round-nose bullet
  - MPFB2 standing character wearing sculpted bulletproof vest (scared -> relieved)
  - 6 separated 3D vest layers: Outer Fabric -> Kevlar 1/2/3 -> Dense Catch Net -> Trauma Foam
  - Line-wise layer tearing -> realistic mushrooming -> net catch & complete dead stop
  - ZERO heart/ribcage drama, ZERO controversy, ZERO fake neon/Mach rings, ZERO floating text plaques
"""
from __future__ import annotations

import math
from typing import Any

# ─────────────────────────────────────────────────────────────────────────────
# 1. Core Specs & Version
# ─────────────────────────────────────────────────────────────────────────────
EPISODE_SLUG = "how-bulletproof-vest-works"
EPISODE_TITLE = "How a Bulletproof Vest Works"
AUDIO_VERSION = "v1.0"
FPS = 60
DURATION_S = 35.0
TOTAL_FRAMES = int(round(DURATION_S * FPS))  # 2100 frames

# Exact 15 Full HD (1080x1920) QA Frames covering every story beat
QA_15_FRAMES: tuple[int, ...] = (
    30,    # F1: Foreground hand + silver-slide Glock aiming against sky-blue studio
    46,    # F2: Gun fires — slide kicked back + brass shell ejecting mid-air
    120,   # F3: Front 3/4 wide — hand+Glock left, scared guy in vest right, bullet flying
    230,   # F4: Character scared close-up (wide eyes, raised brows, hands bracing)
    340,   # F5: Clean macro — round-curved spinning 9mm copper bullet toward blurred vest
    460,   # F6: Bullet closer to vest (pure clean spin, shallow DoF, zero fake VFX)
    600,   # F7: Bulletproof vest 6 layers splitting apart cleanly in 3D
    720,   # F8: Closer 3/4 showcase of separated Outer Nylon + Golden Kevlar + Foam stack
    845,   # F9: Bullet tearing through Layer 1 (Outer Fabric) with radial tear petals
    930,   # F10: Bullet tearing through Layer 2 (Kevlar Sheet 1) — fibers stretching/fraying
    1025,  # F11: Bullet tearing Layer 3 (Kevlar Sheet 2) — copper nose beginning to flatten
    1150,  # F12: Hero macro — mushroomed/flattened copper bullet pressed into Kevlar weave
    1310,  # F13: Deep Kevlar catch net stretching backward like a cone, spreading force
    1490,  # F14: Final dead stop — flattened bullet trapped in Kevlar + foam cushion bulge
    1920,  # F15: Ending — character relieved, looking down at scuffed vest safely stopped
)

# Real 3D Asset IDs (100% Free Blendkit + Poly Haven)
ASSET_IDS: dict[str, str] = {
    "glock_blendkit": "57046a86-0d6b-4253-a105-462afcfe3c26",       # Glock (13.5k faces, exact silhouette)
    "glock_backup_blendkit": "177bc8a2-2f2a-491b-a5cb-797e8504079a",  # Glock 9x19 backup (4.4k faces)
    "bullet_9mm_blendkit": "4f000bdf-e84f-4f94-a880-c105f9ad4560",  # 9mm Parabellum round-nose + brass shell
    "hdri_studio": "studio_small_09",                                # Clean softbox studio reflections (.exr)
    "hdri_fallback": "studio_small_08",
}

# ─────────────────────────────────────────────────────────────────────────────
# 2. Story Beats & Exact Event Frames (60 fps)
# ─────────────────────────────────────────────────────────────────────────────
BEATS: dict[str, tuple[int, int]] = {
    "beat1_shoot_scared": (1, 270),      # 0.0-4.5s: Gun fires + standing guy scared
    "beat2_bullet_macro": (271, 510),    # 4.5-8.5s: Clean spinning round-nose 9mm bullet
    "beat3_layers_open": (511, 780),     # 8.5-13.0s: Jacket splits open into 6 clean 3D layers
    "beat4_tear_mushroom": (781, 1200),  # 13.0-20.0s: Line-wise layer tearing + copper mushrooming
    "beat5_net_stop": (1201, 1560),      # 20.0-26.0s: Kevlar net cone stretch + foam dead stop
    "beat6_relief": (1561, 2100),        # 26.0-35.0s: Character recoil & relieved ending
}

SUB_SHOTS: dict[str, tuple[int, int]] = {
    "1A_gun_aim_fire": (1, 72),          # Hand + Glock aiming & firing (Screenshot 1)
    "1B_wide_scared": (73, 192),         # Wide shot: hand+Glock + scared guy in vest (Screenshot 2)
    "1C_scared_cu": (193, 270),          # Scared guy close-up flinching
    "2A_bullet_spin": (271, 510),        # Clean round-nose spinning bullet macro (Screenshot 3)
    "3A_layers_split": (511, 660),       # 6 layers sliding apart cleanly in 3D
    "3B_layers_inspect": (661, 780),     # Closer 3/4 orbit across separated Kevlar & foam
    "4A_tear_l1_l2": (781, 975),         # Bullet tearing Layer 1 (Nylon) & Layer 2 (Kevlar 1)
    "4B_tear_l3": (976, 1080),           # Bullet tearing Layer 3 (Kevlar 2) & starting to flatten
    "4C_mushroom_cu": (1081, 1200),      # Hero close-up: mushroomed copper bullet on Layer 4 (Screenshot 4)
    "5A_net_stretch": (1201, 1380),      # Dense Kevlar net catching & stretching backward
    "5B_foam_dead_stop": (1381, 1560),   # Foam pad cushioning + bullet dead stop
    "6A_vest_punch": (1561, 1740),       # Standing guy takes vest punch & steps back slightly
    "6B_relieved_end": (1741, 2100),     # Relieved expression looking down at stopped slug
}

EV: dict[str, int] = {
    "trigger_pull": 40,
    "gunshot": 42,
    "slide_max_back": 46,
    "slide_return": 54,
    "shell_eject_start": 44,
    "shell_eject_end": 185,
    "scared_flinch_start": 50,
    "scared_flinch_peak": 115,
    "layers_split_start": 525,
    "layers_split_full": 615,
    "layers_settle_impact": 780,
    "hit_l1": 825,
    "exit_l1": 860,
    "hit_l2": 900,
    "exit_l2": 945,
    "hit_l3": 990,
    "exit_l3": 1045,
    "hit_l4_mushroom_start": 1085,
    "mushroom_peak": 1185,
    "hit_l5_net_start": 1205,
    "net_stretch_peak": 1395,
    "foam_cushion_peak": 1445,
    "bullet_dead_stop": 1465,
    "bgm_silence_start": 1072,
    "bgm_resume": 1094,
    "defender_punch": 1572,
    "defender_relief_start": 1755,
}

# ─────────────────────────────────────────────────────────────────────────────
# 3. Updated Clean US English Script (Voiceover SSOT)
# ─────────────────────────────────────────────────────────────────────────────
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "beat1",
        "start_s": 0.15,
        "end_s": 4.35,
        "rate": "+2%",
        "text": "If you shoot a bullet at a bulletproof vest, it looks like it should punch straight through.",
    },
    {
        "id": "beat2",
        "start_s": 4.60,
        "end_s": 8.40,
        "rate": "+0%",
        "text": "A nine-millimeter round spins out of the barrel at over eight hundred miles an hour.",
    },
    {
        "id": "beat3",
        "start_s": 8.65,
        "end_s": 12.90,
        "rate": "+0%",
        "text": "Inside the jacket aren't solid metal plates. It's layers of tightly woven Kevlar backed by a soft foam pad.",
    },
    {
        "id": "beat4",
        "start_s": 13.15,
        "end_s": 19.90,
        "rate": "+1%",
        "text": "On impact, the bullet rips through the outer fabric and tears the first few Kevlar layers one by one. But those super-strong fibers grip the spinning nose and squash it flat like a mushroom.",
    },
    {
        "id": "beat5",
        "start_s": 20.15,
        "end_s": 25.90,
        "rate": "-1%",
        "text": "Now wide and blunt, it gets caught like a ball in a net, stretching the deeper fibers and spreading the energy until the foam cushions it to a complete stop.",
    },
    {
        "id": "beat6",
        "start_s": 26.25,
        "end_s": 33.80,
        "rate": "-2%",
        "text": "You'll still feel a nasty punch, maybe even a bruise, but the vest stops the bullet cold.",
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# 4. World Coordinates (Stage 1: Bright Studio | Stage 2: Macro 6-Layer Stack)
# ─────────────────────────────────────────────────────────────────────────────
# Stage 1 (Human + Glock in bright sky-blue studio)
TARGET_POS: tuple[float, float, float] = (0.44, 0.0, 0.0)
TARGET_FWD_XY: tuple[float, float] = (-0.52, -0.85)  # Front-3/4 facing camera & left toward gun
TARGET_HEIGHT_M: float = 1.80
TARGET_CHEST_HIT: tuple[float, float, float] = (0.32, -0.14, 1.33)
TARGET_EYES_REST: tuple[float, float, float] = (0.39, -0.10, 1.65)

SHOOTER_POS: tuple[float, float, float] = (-0.98, 0.04, 0.0)
SHOOTER_FWD_XY: tuple[float, float] = (1.0, 0.0)

# Glock positioned in foreground-left pointing +X straight at TARGET_CHEST_HIT
GUN_REST_POS: tuple[float, float, float] = (-0.42, -0.14, 1.31)
GUN_MUZZLE_POS: tuple[float, float, float] = (-0.31, -0.14, 1.335)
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
        "open_dx": -0.100,
        "thickness": 0.0036,
        "width_y": 0.21,
        "height_z": 0.22,
        "kind": "nylon",
    },
    {
        "key": "L2_Kevlar1",
        "label": "Kevlar Layer 1",
        "closed_dx": -0.011,
        "open_dx": -0.060,
        "thickness": 0.0036,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_1",
    },
    {
        "key": "L3_Kevlar2",
        "label": "Kevlar Layer 2",
        "closed_dx": -0.004,
        "open_dx": -0.020,
        "thickness": 0.0036,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_2",
    },
    {
        "key": "L4_Kevlar3",
        "label": "Kevlar Layer 3",
        "closed_dx": 0.003,
        "open_dx": 0.020,
        "thickness": 0.0038,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_3",
    },
    {
        "key": "L5_CatchMesh",
        "label": "Dense Kevlar Catch Mesh",
        "closed_dx": 0.012,
        "open_dx": 0.062,
        "thickness": 0.0055,
        "width_y": 0.205,
        "height_z": 0.215,
        "kind": "kevlar_net",
    },
    {
        "key": "L6_TraumaFoam",
        "label": "Trauma Foam Pad",
        "closed_dx": 0.026,
        "open_dx": 0.112,
        "thickness": 0.0150,
        "width_y": 0.21,
        "height_z": 0.22,
        "kind": "foam",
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
    # Slow-mo time dilation after f=72 so casing stays dramatically visible in Beat 1B!
    if f <= 72.0:
        dt = (f - f0) / FPS
    else:
        dt = (72.0 - f0) / FPS + ((f - 72.0) / FPS) * 0.14
    x = GUN_EJECT_PORT[0] - 0.14 * dt
    y = GUN_EJECT_PORT[1] - 0.24 * dt
    z = GUN_EJECT_PORT[2] + 0.58 * dt - 1.65 * dt * dt
    rx = 22.0 + 980.0 * dt
    ry = -15.0 + 740.0 * dt
    rz = 35.0 + 620.0 * dt
    return (x, y, z, rx, ry, rz)


def stage1_bullet_world_at(f: float) -> tuple[float, float, float, float]:
    """Stage 1 clean spinning 9mm bullet world pos (x, y, z) and axial spin angle (deg)."""
    if f < EV["gunshot"]:
        return (GUN_MUZZLE_POS[0] - 0.04, GUN_MUZZLE_POS[1], GUN_MUZZLE_POS[2], 0.0)
    if f <= 72.0:
        # Leaves muzzle cleanly in Beat 1A
        u = smoothstep(EV["gunshot"], 72.0, f)
        x = lerp(GUN_MUZZLE_POS[0], -0.18, u)
    elif f <= 270.0:
        # Flies across gap toward scared character in Beat 1B/1C
        u = (f - 72.0) / (270.0 - 72.0)
        x = lerp(-0.18, 0.03, u)
    else:
        # Beat 2 (f=271..510): Ultra-clean slow-mo macro flight toward blurred vest!
        u = clamp((f - 270.0) / (510.0 - 270.0), 0.0, 1.0)
        x = lerp(0.03, 0.245, u)
    # Smooth rifling rotation (~26 deg/frame in slow-mo so metallic speculars visibly spin)
    spin_deg = (f - EV["gunshot"]) * 26.0
    return (x, GUN_MUZZLE_POS[1], GUN_MUZZLE_POS[2], spin_deg)


def explode_factor_at(f: float) -> float:
    """
    Layer separation factor [0.0..1.0]:
      - 511..525: closed (0.0)
      - 525..615: smoothly opens to 1.0 (full 3D exploded showcase)
      - 615..735: holds wide open at 1.0 for Beat 3 inspection
      - 735..785: settles to 0.72 (crisp cutaway spacing for line-wise tearing & net stop!)
      - 785..1560: holds steady at 0.72 throughout Beat 4 & Beat 5
    """
    if f < EV["layers_split_start"]:
        return 0.0
    if f <= EV["layers_split_full"]:
        return smoothstep(EV["layers_split_start"], EV["layers_split_full"], f)
    if f <= 735.0:
        return 1.0
    if f <= 785.0:
        return lerp(1.0, 0.72, smoothstep(735.0, 785.0, f))
    return 0.72


def layer_world_x_at(layer_index: int, f: float) -> float:
    spec = LAYER_SPECS[layer_index]
    ef = explode_factor_at(f)
    return STAGE2_ORIGIN[0] + lerp(spec["closed_dx"], spec["open_dx"], ef)


def stage2_bullet_state_at(f: float) -> dict[str, float]:
    """
    Deterministic Stage 2 bullet trajectory, axial spin, progressive mushrooming [0..1],
    and per-layer tear / net-stretch / foam-cushion weights!
    """
    # Layer X positions during impact (explode = 0.72):
    # L1=29.9228, L2=29.9537, L3=29.9845, L4=30.0152, L5=30.0480, L6=30.0879
    x_l1 = layer_world_x_at(0, 825.0)
    x_l2 = layer_world_x_at(1, 900.0)
    x_l3 = layer_world_x_at(2, 990.0)
    x_l4 = layer_world_x_at(3, 1085.0)
    x_l5 = layer_world_x_at(4, 1205.0)
    x_l6 = layer_world_x_at(5, 1445.0)

    # Piecewise-smooth decelerating X trajectory (nose position)
    if f < 780.0:
        bx = x_l1 - 0.14
        spin_deg = 0.0
    elif f <= EV["hit_l1"]:
        u = (f - 780.0) / (EV["hit_l1"] - 780.0)
        bx = lerp(x_l1 - 0.085, x_l1 - 0.002, u)
        spin_deg = (f - 780.0) * 28.0
    elif f <= EV["hit_l2"]:
        u = (f - EV["hit_l1"]) / (EV["hit_l2"] - EV["hit_l1"])
        bx = lerp(x_l1 - 0.002, x_l2 - 0.002, u)
        spin_deg = (EV["hit_l1"] - 780.0) * 28.0 + (f - EV["hit_l1"]) * 24.0
    elif f <= EV["hit_l3"]:
        u = (f - EV["hit_l2"]) / (EV["hit_l3"] - EV["hit_l2"])
        bx = lerp(x_l2 - 0.002, x_l3 - 0.002, u)
        spin_deg = 28.0 * 45.0 + 24.0 * 75.0 + (f - EV["hit_l2"]) * 18.0
    elif f <= EV["hit_l4_mushroom_start"]:
        u = (f - EV["hit_l3"]) / (EV["hit_l4_mushroom_start"] - EV["hit_l3"])
        bx = lerp(x_l3 - 0.002, x_l4 - 0.003, u)
        spin_deg = 28.0 * 45.0 + 24.0 * 75.0 + 18.0 * 90.0 + (f - EV["hit_l3"]) * 12.0
    elif f <= EV["hit_l5_net_start"]:
        # Flattening hard against Layer 4 -> pushing toward Layer 5 catch net
        u = smoothstep(EV["hit_l4_mushroom_start"], EV["hit_l5_net_start"], f)
        bx = lerp(x_l4 - 0.003, x_l5 - 0.004, u)
        spin_deg = 4680.0 + (f - EV["hit_l4_mushroom_start"]) * 6.0 * (1.0 - 0.65 * u)
    elif f <= EV["foam_cushion_peak"]:
        # Pushing deeply into Layer 5 Kevlar net cone -> cushioning into Layer 6 foam!
        u = smoothstep(EV["hit_l5_net_start"], EV["foam_cushion_peak"], f)
        bx = lerp(x_l5 - 0.004, x_l6 - 0.005, u)
        spin_deg = 5150.0 + 180.0 * (1.0 - (1.0 - u) * (1.0 - u))
    elif f <= EV["bullet_dead_stop"] + 25.0:
        # Tiny elastic rebound (4mm) from foam + Kevlar net, then dead stop!
        u = smoothstep(EV["foam_cushion_peak"], EV["bullet_dead_stop"] + 25.0, f)
        bx = lerp(x_l6 - 0.005, x_l6 - 0.011, u)
        spin_deg = 5330.0
    else:
        bx = x_l6 - 0.011
        spin_deg = 5330.0

    # Progressive mushroom deformation [0..1] (begins at L3, peaks strongly at L4 -> Screenshot 4!)
    mush_mid = smoothstep(EV["hit_l3"] + 15, EV["hit_l4_mushroom_start"] + 35, f)
    mush_flat = smoothstep(EV["hit_l4_mushroom_start"] + 10, EV["mushroom_peak"], f)

    # Layer-by-layer tear weights [0..1]
    tear_l1 = smoothstep(EV["hit_l1"] - 4, EV["exit_l1"] + 6, f)
    tear_l2 = smoothstep(EV["hit_l2"] - 4, EV["exit_l2"] + 6, f)
    tear_l3 = smoothstep(EV["hit_l3"] - 4, EV["exit_l3"] + 8, f)
    dent_l4 = smoothstep(EV["hit_l4_mushroom_start"] - 4, EV["mushroom_peak"] + 10, f)

    # Layer 5 net cone stretch + slight elastic rebound
    if f <= EV["foam_cushion_peak"]:
        net_stretch = smoothstep(EV["hit_l5_net_start"] - 6, EV["foam_cushion_peak"], f)
    else:
        net_stretch = lerp(1.0, 0.84, smoothstep(EV["foam_cushion_peak"], EV["bullet_dead_stop"] + 25.0, f))

    # Layer 6 trauma foam cushion dent + gentle rebound
    if f <= EV["foam_cushion_peak"]:
        foam_dent = smoothstep(EV["net_stretch_peak"] - 80, EV["foam_cushion_peak"], f)
    else:
        foam_dent = lerp(1.0, 0.72, smoothstep(EV["foam_cushion_peak"], EV["bullet_dead_stop"] + 25.0, f))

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
    """Subtle realistic body flinch in Beat 1 and vest punch jolt in Beat 6."""
    if f < EV["scared_flinch_start"]:
        return (0.0, 0.0, 0.0)
    if f <= 270.0:
        u = smoothstep(EV["scared_flinch_start"], EV["scared_flinch_peak"], f)
        return (0.035 * u, 0.015 * u, -0.018 * u)
    if f < EV["defender_punch"]:
        return (0.0, 0.0, 0.0)
    if f <= EV["defender_punch"] + 28.0:
        u = smoothstep(EV["defender_punch"], EV["defender_punch"] + 16.0, f)
        return (0.065 * u, 0.01 * u, -0.015 * u)
    u_rec = 1.0 - smoothstep(EV["defender_punch"] + 28.0, EV["defender_relief_start"] + 40.0, f)
    return (0.065 * u_rec, 0.01 * u_rec, -0.015 * u_rec)
