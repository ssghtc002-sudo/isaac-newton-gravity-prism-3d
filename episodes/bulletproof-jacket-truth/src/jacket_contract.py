"""
jacket_contract.py — Pure-Python Single Source of Truth for `bulletproof-jacket-truth` (V16 Forensic Native-4K)
"How a Bulletproof Jacket Actually Works (And the Controversial Flaw Companies Hide)" (60 fps, 1800 frames, 30.0 s).

ZERO `bpy` imports — safely imported by all 3D builders, audio scripts, and `verify_framing.py`!
"""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "bulletproof-jacket-truth"
EPISODE_TITLE = "How a Bulletproof Jacket Actually Works (The Controversial Truth)"
AUDIO_VERSION = "v1_bulletproof_jacket_truth"

FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / float(FPS)

# ── 6 Beat Frame Boundaries (inclusive) ──
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 300),      # 0.0–5.0s: 3-Shot Hook (1A Glock muzzle/trigger -> 1B Officer standoff -> 1C 9mm hit!)
    "beat2": (301, 600),    # 5.0–10.0s: Mode A Teal Macro — 30-layer 3D Kevlar spiderweb catches & mushrooms 9mm
    "beat3": (601, 900),    # 10.0–15.0s: Mode B Clinical OR — Controversy #1: 44mm BFD crater slams & cracks ribs!
    "beat4": (901, 1200),   # 15.0–20.0s: Mode D Dark Satin — Controversy #2: $5 Steel Knife slices straight through Kevlar!
    "beat5": (1201, 1530),  # 20.0–25.5s: Climax 0.08x Slow-Mo — 5.56mm rifle vs 10mm SiC Ceramic Voronoi Shatter!
    "beat6": (1531, 1800),  # 25.5–30.0s: Mode C Lab Finale — Alive Officer holds cracked plate + seamless loop
}

# ── Frame-Accurate Physical & Sonic Event Milestones (synced ±1f to master_audio.wav!) ──
EV: dict[str, int] = {
    "slide_rack": 16,             # 0.27s — Crisp metallic Glock slide chamber click
    "trigger_squeeze": 46,        # 0.77s — Index finger squeezes safe-action trigger blade
    "gun_fire": 58,               # 0.97s — Glock 19 fires! 3-layer muzzle flash + acoustic gunshot blast!
    "casing_eject": 62,           # 1.03s — Brass 9x19mm casing spins out of right ejection port
    "bullet_midflight": 135,      # 2.25s — 9mm streaks across lab toward Officer's chest
    "vest_hit_9mm": 198,          # 3.30s — Point-blank 9mm slams center-chest into NIJ IIIA jacket!
    "officer_recoil_peak": 216,   # 3.60s — Kinetic chest recoil + stunned breath gasp
    "kevlar_catch_start": 345,    # 5.75s — Macro 9mm hits 30-layer golden 3D Kevlar weave
    "bullet_mushroom_peak": 465,  # 7.75s — Lead/copper slug mushrooms flat as weave hits max flex
    "rehook_cut": 601,            # 10.02s — Cut to high-key Clinical OR anatomical cutaway
    "bfd_slam_start": 695,        # 11.58s — Stopped bullet drives 44mm backface crater into ribcage!
    "rib_crack_peak": 755,        # 12.58s — Peak 44mm inward bulge + hairline rib fracture + heart thump
    "knife_reveal_cut": 901,      # 15.02s — Cut to dark satin macro stage (stopped 9mm + incoming knife!)
    "knife_touch": 965,           # 16.08s — Razor steel tip touches inter-yarn weave gap
    "fiber_slice_through": 1040,  # 17.33s — Blade parts & severs golden 3D Kevlar fibers cleanly!
    "knife_full_exit": 1120,      # 18.67s — Blade protrudes +70mm out rear of vest
    "rifle_cut": 1201,            # 20.02s — Cut to Climax dark ballistic range (5.56mm incoming!)
    "bgm_silence_start": 1275,    # 21.25s — V16 Climax 370ms TOTAL BGM SILENCE DROP!
    "ceramic_shatter_hit": 1296,  # 21.60s — CLIMAX: 5.56mm slams 10mm SiC ceramic -> 32-shard Voronoi shatter!
    "bgm_resume": 1297,           # 21.62s — Massive sub-braam + shatter cascade + UHMWPE dust trap
    "uhmwpe_catch_peak": 1390,    # 23.17s — White-cyan UHMWPE backing catches all ceramic & steel fragments
    "lab_finale_cut": 1531,       # 25.52s — Return to Mode C Forensic Lab: survivor Officer + cracked plate
    "plate_reveal": 1565,         # 26.08s — Officer tilts cracked SiC plate toward lens
    "loop_whip_start": 1755,      # 29.25s — Smooth loop whip back toward Glock barrel
}

# ── 5 Spatial Stage Origins (20m apart on +X => ZERO overlap & ZERO light bleed!) ──
STAGE_LAB = (0.00, 0.00, 0.00)           # Beats 1 & 6 — Mode C Forensic Ballistic Lab
STAGE_KEVLAR = (20.00, 0.00, 1.35)       # Beat 2 — Mode A Teal Studio Kevlar Macro
STAGE_CLINICAL = (40.00, 0.00, 1.35)     # Beat 3 — Mode B Clinical OR 44mm BFD Ribcage
STAGE_KNIFE = (60.00, 0.00, 1.35)        # Beat 4 — Mode D Warm-Mauve Satin Knife-vs-Kevlar
STAGE_CERAMIC = (80.00, 0.00, 1.35)      # Beat 5 — Climax Dark Range 5.56mm vs SiC Ceramic

# ── Stage 1: Forensic Lab & Characters (MPFB2 rest-faces -Y => yaw=+90 faces +X, yaw=-80 faces -X/cam) ──
LAB_FLOOR_Z = 0.00
LAB_CEILING_Z = 3.20

SHOOTER_POS = (-1.35, 0.00, 0.00)
SHOOTER_YAW_DEG = 90.0          # Rest -Y rotated +90 deg -> +X (aims straight at Officer!)
SHOOTER_EYES_WORLD = (-1.28, 0.00, 1.62)
SHOOTER_CROWN_WORLD = (-1.32, 0.00, 1.79)

# Glock 19 Gen 5 exact 1:1 metric specs (185mm L x 128mm H x 34mm W)
GLOCK_LEN_M = 0.185
GLOCK_HEIGHT_M = 0.128
GLOCK_WIDTH_M = 0.034
GUN_GRIP_WORLD = (-0.78, 0.00, 1.33)
MUZZLE_WORLD = (-0.60, 0.00, 1.38)
EJECTION_PORT_WORLD = (-0.70, -0.018, 1.39)

OFFICER_POS = (1.10, 0.00, 0.00)
OFFICER_YAW_DEG = -80.0         # Rest -Y rotated -80 deg -> faces -X tilted 10 deg toward -Y camera!
OFFICER_VEST_HIT = (0.95, 0.00, 1.38)
OFFICER_EYES_WORLD = (1.03, -0.02, 1.62)
OFFICER_CHEST_WORLD = (1.02, -0.01, 1.35)
OFFICER_CROWN_WORLD = (1.08, 0.00, 1.79)
OFFICER_PLATE_HOLD_WORLD = (0.78, -0.22, 1.24)  # Beat 6 cracked ceramic plate held up in front-left hand

# ── Deterministic Pure-Python Easing Helpers ──
def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(t: float) -> float:
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(t: float) -> float:
    t = clamp(t)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def beat_id_at(frame: float) -> int:
    """Return active beat number 1..6 for frame `f`."""
    f = float(frame)
    if f <= 300.0:
        return 1
    if f <= 600.0:
        return 2
    if f <= 900.0:
        return 3
    if f <= 1200.0:
        return 4
    if f <= 1530.0:
        return 5
    return 6


# ── Beat 1 Deterministic Gun, Bullet & Officer Recoil Kinematics ──
def glock_recoil_offset_at(frame: float) -> tuple[float, float, float]:
    """Return `(dx, dy, pitch_deg)` for Glock 19 muzzle flip & blowback impulse after `gun_fire` (f=58)."""
    f = float(frame)
    if f < EV["gun_fire"]:
        return (0.0, 0.0, 0.0)
    dt = f - EV["gun_fire"]
    if dt > 36.0:
        return (0.0, 0.0, 0.0)
    env = math.exp(-dt / 8.5) * math.sin(min(1.0, dt / 3.0) * math.pi * 0.5)
    return (-0.024 * env, 0.0, 14.5 * env)


def glock_slide_travel_m_at(frame: float) -> float:
    """Return Glock slide blowback travel (-X) in meters (`0.000 .. 0.036 m`)."""
    f = float(frame)
    dt = f - EV["gun_fire"]
    if dt <= 0.0 or dt >= 16.0:
        return 0.0
    if dt < 4.0:
        return 0.036 * smoothstep(dt / 4.0)
    return 0.036 * (1.0 - smoothstep((dt - 4.0) / 12.0))


def beat1_bullet_pos_at(frame: float) -> tuple[float, float, float]:
    """9mm bullet world position in Stage 1 from `MUZZLE_WORLD` (f=58) -> `OFFICER_VEST_HIT` (f=198)."""
    f = float(frame)
    t = clamp((f - EV["gun_fire"]) / float(EV["vest_hit_9mm"] - EV["gun_fire"]))
    # Slight slow-mo stretch around midflight so Beat 1B clearly shows glowing copper slug + vortex rings!
    x = MUZZLE_WORLD[0] + (OFFICER_VEST_HIT[0] - MUZZLE_WORLD[0]) * t
    return (x, 0.0, MUZZLE_WORLD[2])


def officer_recoil_x_at(frame: float) -> float:
    """Officer torso stagger (+X) after point-blank 9mm impact at f=198 (`0.000 -> 0.065 m -> settles 0.025 m`)."""
    f = float(frame)
    if f < EV["vest_hit_9mm"] or f > 300.0:
        return 0.0
    dt = f - EV["vest_hit_9mm"]
    if dt <= 18.0:
        return 0.065 * smoothstep(dt / 18.0)
    return 0.065 - 0.040 * smoothstep((dt - 18.0) / 48.0)


def officer_eyes_world_at(frame: float) -> tuple[float, float, float]:
    rx = officer_recoil_x_at(frame)
    return (OFFICER_EYES_WORLD[0] + rx, OFFICER_EYES_WORLD[1], OFFICER_EYES_WORLD[2])


# ── Beat 2 Deterministic Kevlar Spiderweb Catch & 9mm Mushroom Kinematics (Stage 2) ──
def beat2_kevlar_depth_at(frame: float) -> float:
    """Inward (+X) trampoline deflection of the 30-layer golden Kevlar web in meters (`0.0 .. 0.058 m`)."""
    f = float(frame)
    if f < EV["kevlar_catch_start"] or f > 600.0:
        return 0.0
    t = clamp((f - EV["kevlar_catch_start"]) / float(EV["bullet_mushroom_peak"] - EV["kevlar_catch_start"]))
    # Fast catch + gentle elastic rebound ripple
    if f <= EV["bullet_mushroom_peak"]:
        return 0.058 * smootherstep(t)
    dt = f - EV["bullet_mushroom_peak"]
    return 0.058 - 0.014 * smoothstep(dt / 55.0) + 0.004 * math.sin(dt * 0.28) * math.exp(-dt / 45.0)


def beat2_bullet_world_at(frame: float) -> tuple[float, float, float]:
    """Macro 9mm world position at Stage 2 (`X = 20.0` is front face of golden Kevlar weave)."""
    f = float(frame)
    sx, sy, sz = STAGE_KEVLAR
    if f < EV["kevlar_catch_start"]:
        t = clamp((f - 301.0) / float(EV["kevlar_catch_start"] - 301.0))
        return (sx - 0.24 * (1.0 - t), sy, sz)
    depth = beat2_kevlar_depth_at(f)
    return (sx + depth, sy, sz)


def beat2_bullet_mushroom_at(frame: float) -> float:
    """Progressive deformation factor `0.0` (intact ogive) -> `1.0` (flattened mushroom pancake)."""
    f = float(frame)
    if f <= EV["kevlar_catch_start"]:
        return 0.0
    return smootherstep((f - EV["kevlar_catch_start"]) / float(EV["bullet_mushroom_peak"] - EV["kevlar_catch_start"]))


# ── Beat 3 Deterministic 44mm Backface Deformation (BFD) Clinical Ribcage Kinematics (Stage 3) ──
def beat3_bfd_mm_at(frame: float) -> float:
    """Backface crater depth in millimeters (`0.0 .. 44.0 mm`) peaking at `rib_crack_peak` (f=755)."""
    f = float(frame)
    if f < EV["bfd_slam_start"] or f > 900.0:
        return 0.0
    if f <= EV["rib_crack_peak"]:
        return 44.0 * smootherstep((f - EV["bfd_slam_start"]) / float(EV["rib_crack_peak"] - EV["bfd_slam_start"]))
    dt = f - EV["rib_crack_peak"]
    return 44.0 - 9.0 * smoothstep(dt / 90.0)


def beat3_shockwave_phase_at(frame: float) -> float:
    """Expanding `TexWave` shockwave radius progress `0.0 -> 1.0` across ribs & sternum."""
    f = float(frame)
    if f < EV["bfd_slam_start"]:
        return 0.0
    return clamp((f - EV["bfd_slam_start"]) / 130.0)


# ── Beat 4 Deterministic $5 Knife-vs-Kevlar Penetration Kinematics (Stage 4) ──
def beat4_knife_tip_x_at(frame: float) -> float:
    """
    Knife blade tip world X at Stage 4 (`X = 60.0` is Kevlar front face, `X = 60.022` is rear face).
    Drives from `59.84` (poised) -> `60.00` (`knife_touch`, f=965) -> `60.095` (`knife_full_exit`, f=1120).
    """
    f = float(frame)
    sx = STAGE_KNIFE[0]
    if f < EV["knife_touch"]:
        t = smoothstep((f - 901.0) / float(EV["knife_touch"] - 901.0))
        return sx - 0.16 * (1.0 - t)
    t_stab = smootherstep((f - EV["knife_touch"]) / float(EV["knife_full_exit"] - EV["knife_touch"]))
    return sx + 0.095 * t_stab


def beat4_fiber_parting_at(frame: float) -> float:
    """How wide the golden 3D Kevlar weave parts/severs around the razor blade (`0.0 -> 1.0`)."""
    f = float(frame)
    if f < EV["knife_touch"]:
        return 0.0
    return smootherstep((f - EV["knife_touch"]) / float(EV["fiber_slice_through"] - EV["knife_touch"]))


# ── Beat 5 Deterministic 5.56mm Rifle vs SiC Ceramic Plate Kinematics (Stage 5) ──
def beat5_rifle_round_world_at(frame: float) -> tuple[float, float, float]:
    """5.56mm NATO green-tip round approaching Stage 5 ceramic plate (`X = 80.0` front strike face)."""
    f = float(frame)
    sx, sy, sz = STAGE_CERAMIC
    if f <= EV["ceramic_shatter_hit"]:
        t = clamp((f - 1201.0) / float(EV["ceramic_shatter_hit"] - 1201.0))
        # Subtle speed-ramp slowdown just before impact (0.08x feel during BGM silence drop!)
        t_slow = 0.78 * t + 0.22 * (1.0 - (1.0 - t) ** 2.2)
        return (sx - 0.42 * (1.0 - t_slow), sy, sz)
    # Pulverizes right inside ceramic fracture cone (`80.000 -> 80.018 m`)
    dt = clamp((f - EV["ceramic_shatter_hit"]) / 24.0)
    return (sx + 0.018 * smoothstep(dt), sy, sz)


def beat5_uhmwpe_bulge_m_at(frame: float) -> float:
    """UHMWPE backer flex (`0.0 -> 0.018 m`) catching shattered ceramic & pulverized steel tip."""
    f = float(frame)
    if f < EV["ceramic_shatter_hit"]:
        return 0.0
    return 0.018 * smootherstep((f - EV["ceramic_shatter_hit"]) / float(EV["uhmwpe_catch_peak"] - EV["ceramic_shatter_hit"]))


# ── Zero-Plaque Diegetic Audit Contract ──
# Per V16 `@zackdfilms` standard: ZERO floating dark 3D text plaques!
LABELS: tuple[tuple[str, str, tuple[int, int]], ...] = ()


# ── Blender 5.3 Slotted-Action & Mix-Node Helpers (Safe even without bpy imported) ──
def iter_action_fcurves(action: Any):
    """Iterate FCurves seamlessly across both Blender 4.x legacy Actions and Blender 5.x Slotted Actions."""
    if action is None:
        return
    if hasattr(action, "layers") and len(action.layers) > 0:
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    for fc in getattr(cb, "fcurves", []):
                        yield fc
    elif hasattr(action, "fcurves"):
        for fc in action.fcurves:
            yield fc
