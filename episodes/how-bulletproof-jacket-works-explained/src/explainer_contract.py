"""
explainer_contract.py — Pure-Python Single Source of Truth (SSOT) for
`how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Actually Works (All 7 Layers Explained)"
(V16 Forensic Native-4K Standard: 60 fps, 2700 frames, 45.0 s, 9:16 Portrait).

STRICT ZERO-`bpy` MODULE — safely imported by all 3D builders, audio pipelines,
camera choreography, and pure-Python framing verification scripts.
"""
from __future__ import annotations

import math
from typing import Any

# ── Episode Identity & Core Timeline Constants ──
EPISODE_SLUG = "how-bulletproof-jacket-works-explained"
EPISODE_TITLE = "How a Bulletproof Jacket Actually Works (All 7 Layers Explained)"
AUDIO_VERSION = "v1.0"

FPS = 60
DURATION_S = 45.0
TOTAL_FRAMES = 2700

# 9:16 Portrait Render & Blender VERTICAL/AUTO Camera Sensor Constants
# In Blender, `1080x1920` with `sensor_fit='VERTICAL'` (identical to portrait `'AUTO'`
# with `sensor_width=36.0`) maps the 36.0 mm long-edge vertically (`SENSOR_H_EFF_MM=36.0`)
# and `36.0 * (9/16) = 20.25 mm` horizontally (`SENSOR_W_EFF_MM=20.25`).
RES_W = 1080
RES_H = 1920
ASPECT_W_OVER_H = RES_W / float(RES_H)  # 0.5625 (9/16)
SENSOR_FIT = "VERTICAL"
SENSOR_W_MM = 36.0
SENSOR_H_EFF_MM = 36.0
SENSOR_W_EFF_MM = SENSOR_H_EFF_MM * ASPECT_W_OVER_H  # 20.25 mm

# V16 Zero-Plaque Diegetic Compliance: ZERO floating 3D dark text plaques!
LABELS: list[tuple[str, str, tuple[int, int]]] = []

# ── 7-Beat Frame Windows (inclusive, 2700 frames = 45.0 s) ──
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 300),        # 0.0–5.0s:  3-Shot Hook (1A Glock macro -> 1B 9mm standoff -> 1C chest hit & recoil)
    "beat2": (301, 720),      # 5.0–12.0s: Exploded 7-Layer Floating Engineering Bench (Mode A Cobalt-Teal)
    "beat3": (721, 1230),     # 12.0–20.5s: SIGNATURE MONEY-SHOT — 7,500 m/s Supersonic Aramid Stress-Wave
    "beat4": (1231, 1680),    # 20.5–28.0s: Mushrooming 9mm + Trauma Foam + 3D Mesh + NIJ Clay 34mm / 44mm Caliper
    "beat5": (1681, 2070),    # 28.0–34.5s: Rifle Failure (5A 5.56mm slices Kevlar -> 5B AR500 steel upward spall)
    "beat6": (2071, 2520),    # 34.5–42.0s: CLIMAX — Level IV SiC Ceramic Dwell + 36-Shard Voronoi Shatter + UHMWPE Catch
    "beat7": (2521, 2700),    # 42.0–45.0s: Proving Range SWAT Survivor + Exact Frame-1 Seamless Loop Whip
}

# Granular Sub-Shot Windows (inclusive)
SUB_SHOTS: dict[str, tuple[int, int]] = {
    "beat1a": (1, 84),        # 0.00–1.40s: Macro Glock 19 Gen 5 (press-check f=18, trigger f=48, fire f=60)
    "beat1b": (85, 198),      # 1.40–3.30s: Supersonic 9mm bullet-ride / front-3/4 SWAT standoff
    "beat1c": (199, 300),     # 3.30–5.00s: Point-blank 9mm chest hit (f=204) + operator recoil & vest ripple
    "beat2": (301, 720),      # 5.00–12.00s: Exploded 7-layer floating bench + sequential edge-highlight sweep
    "beat3": (721, 1230),     # 12.00–20.50s: Macro 240+ 3D woven Kevlar yarns + 7,500 m/s radial stress-wave
    "beat4": (1231, 1680),    # 20.50–28.00s: Side cutaway mushrooming 9mm + 34mm Roma Plastilina clay dent
    "beat5a": (1681, 1875),   # 28.00–31.25s: 5.56mm M855 green-tip slices clean through soft Kevlar
    "beat5b": (1876, 2070),   # 31.25–34.50s: 5.56mm hits raw AR500 steel -> fiery upward spall past witness neck
    "beat6": (2071, 2520),    # 34.50–42.00s: Level IV SiC ceramic dwell -> 36-shard Voronoi shatter -> UHMWPE catch
    "beat7a": (2521, 2640),   # 42.00–44.00s: SWAT operator survivor holding cracked SiC ceramic plate
    "beat7b": (2641, 2700),   # 44.00–45.00s: Smooth whip-return lock to exact Frame-1 Glock macro (f=2700 == f=1)
}

# Hard-cut pre-frames (`f_cut` -> `f_cut + 1` receives CONSTANT interpolation so Cycles motion blur never smears)
PRE_CUT_FRAMES: frozenset[int] = frozenset({84, 198, 300, 720, 1230, 1680, 1875, 2070, 2520})

# ── Frame-Accurate Physical & Sonic Event Milestones (synced ±1f to master_audio.wav!) ──
EV: dict[str, int] = {
    # Beat 1 — Stage 1 Proving Range (f=1..300)
    "slide_press_check": 18,         # 0.30s — Crisp metallic Glock 19 Gen 5 slide press-check click
    "trigger_squeeze": 48,           # 0.80s — Safe-action trigger blade pulled back
    "gun_fire": 60,                  # 1.00s — 9mm fires! 3-layer muzzle flash + acoustic gunshot blast
    "casing_eject": 64,              # 1.07s — Spinning brass 9x19mm casing ejects from right port
    "bullet_midflight": 140,         # 2.33s — Supersonic 9mm bullet-ride streaking toward SWAT Operator
    "vest_hit_9mm": 204,             # 3.40s — Point-blank 9mm slams center-chest into MOLLE vest
    "operator_recoil_peak": 224,     # 3.73s — Kinetic torso recoil peak + vest impact ripple
    # Beat 2 — Stage 2 Exploded 7-Layer Floating Bench (f=301..720)
    "explode_cut": 301,              # 5.02s — Cut to Cobalt-Teal floating engineering bench
    "explode_start": 324,            # 5.40s — All 7 vest layers begin gliding apart along +X
    "layer_sweep_cordura": 360,      # 6.00s — Edge-highlight pulse on Layer 1 (Cordura 1000D)
    "layer_sweep_tpu": 435,          # 7.25s — Edge-highlight pulse on Layer 2 (Waterproof Ripstop TPU)
    "explode_peak": 468,             # 7.80s — Full 0.60m exploded separation reached
    "layer_sweep_kevlar": 525,       # 8.75s — Edge-highlight pulse on Layer 3 (30-Ply Woven Kevlar)
    "layer_sweep_inner": 615,        # 10.25s — Edge-highlight pulse sweeping Layers 4–7 (UHMWPE/SiC/Foam/Mesh)
    # Beat 3 — Stage 3 Macro Aramid Stress-Wave Money-Shot (f=721..1230)
    "stress_wave_cut": 721,          # 12.02s — Re-hook #1 cut to dark satin macro Kevlar weave
    "stage3_kevlar_touch": 780,      # 13.00s — Spinning 9mm copper ogive contacts golden 3D Kevlar yarn
    "stress_wave_launch": 786,       # 13.10s — Supersonic 7,500 m/s radial stress-wave ignites (20x bullet speed!)
    "stress_wave_peak": 1050,        # 17.50s — Radial stress-wave engulfs entire 240+ yarn spiderweb grid
    "kevlar_cone_max": 1170,         # 19.50s — Transverse pyramid cone reaches full catch depth
    # Beat 4 — Stage 3 Side Cutaway Mushrooming & NIJ Ballistic Clay (f=1231..1680)
    "clay_cut": 1231,                # 20.52s — Cut to side cutaway showing mushrooming 9mm + NIJ clay block
    "clay_dent_start": 1320,         # 22.00s — Backface impulse drives EVA foam + 3D mesh into clay
    "mushroom_peak": 1350,           # 22.50s — 9mm lead/copper slug fully mushrooms wide flat pancake
    "clay_dent_peak": 1500,          # 25.00s — NIJ Roma Plastilina #1 clay reaches exact 34 mm (< 44 mm limit)
    # Beat 5 — Stage 4A Soft Kevlar Fail & Stage 4B AR500 Steel Spall (f=1681..2070)
    "rifle_pivot_cut": 1681,         # 28.02s — Re-hook #2 cut: 5.56mm M855 green-tip vs soft Kevlar
    "soft_kevlar_pierce": 1764,      # 29.40s — Sharp 950 m/s 5.56mm penetrates soft Kevlar fibers cleanly
    "soft_kevlar_exit": 1818,        # 30.30s — 5.56mm exits clean out rear of soft panel
    "steel_spall_cut": 1876,         # 31.27s — Cut to Stage 4B angled raw AR500 steel plate
    "steel_spall_hit": 1944,         # 32.40s — 5.56mm explodes into fiery upward (+Z) spall off AR500 steel
    "steel_spall_neck_pass": 1992,   # 33.20s — Razor-hot spall streaks past witness mannequin neck/chin
    # Beat 6 — Stage 4C CLIMAX Level IV SiC Ceramic Dwell & Voronoi Shatter (f=2071..2520)
    "ceramic_climax_cut": 2071,      # 34.52s — Cut to Stage 4C Level IV ESAPI multi-layer stack
    "ceramic_dwell_start": 2148,     # 35.80s — 5.56mm tip strikes 10mm SiC: Dwell & Tip Erosion sparks begin!
    "bgm_silence_start": 2160,       # 36.00s — V16 Climax 320 ms TOTAL BGM MUTE (f=2160..2179)!
    "ceramic_shatter_hit": 2178,     # 36.30s — CLIMAX: 36-shard Voronoi SiC ceramic shatter cone detonates!
    "bgm_resume": 2179,              # 36.32s — Massive sub-braam + shatter cascade resume!
    "uhmwpe_catch_peak": 2280,       # 38.00s — UHMWPE + Foam + 3D Mesh bulge 18 mm & trap 100% of shards!
    # Beat 7 — Stage 1 Survivor & Seamless Loop (f=2521..2700)
    "finale_cut": 2521,              # 42.02s — Return to Proving Range: SWAT operator survivor + cracked plate
    "plate_tilt": 2560,              # 42.67s — SWAT operator tilts fractured ceramic strike plate toward lens
    "loop_whip_start": 2640,         # 44.00s — Smooth whip-return lock back to exact Frame-1 Glock macro!
}

# ── Exact 45.0s US-English Narration Script (~135 words, ~3.05 wps, 1–4 word subtitle-ready) ──
# Deliberate 200ms pre-twist pauses before 12.0s & 28.0s, 150ms silence into 36.3s climax,
# ending at 44.20s (0.8s early drop) so final clause loops grammatically into Sentence 1!
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "seg01_hook",
        "beat": "beat1",
        "start_s": 0.05,
        "end_s": 4.85,
        "rate": "+0%",
        "text": "A nine-millimeter slams this jacket point-blank. It never bounces off a solid wall.",
    },
    {
        "id": "seg02_seven_layers",
        "beat": "beat2",
        "start_s": 5.05,
        "end_s": 11.80,
        "rate": "+2%",
        "text": (
            "Inside sit seven engineered layers: tough Cordura fabric, a waterproof sleeve, "
            "and thirty tightly woven sheets of golden Kevlar fibers."
        ),
    },
    {
        "id": "seg03_rehook_wave_a",
        "beat": "beat3",
        "start_s": 12.00,
        "end_s": 16.30,
        "rate": "+3%",
        "text": "Now watch what really happens. The instant copper touches one thread, a stress wave",
    },
    {
        "id": "seg04_rehook_wave_b",
        "beat": "beat3",
        "start_s": 16.35,
        "end_s": 20.35,
        "rate": "+2%",
        "text": "races outward at twenty times bullet speed, turning thousands of yarns into a catching net.",
    },
    {
        "id": "seg05_clay_caliper",
        "beat": "beat4",
        "start_s": 20.55,
        "end_s": 27.80,
        "rate": "+1%",
        "text": (
            "As the slug mushrooms flat, trauma foam and 3D spacer mesh spread the punch into clay, "
            "keeping the dent safely under forty-four millimeters."
        ),
    },
    {
        "id": "seg06_rifle_pierce",
        "beat": "beat5",
        "start_s": 28.00,
        "end_s": 31.15,
        "rate": "+4%",
        "text": "But a pointed rifle round slices straight through soft Kevlar.",
    },
    {
        "id": "seg07_steel_spall",
        "beat": "beat5",
        "start_s": 31.30,
        "end_s": 34.35,
        "rate": "+4%",
        "text": "Raw steel stops it, yet blasts deadly shrapnel toward your neck.",
    },
    {
        "id": "seg08_ceramic_intro",
        "beat": "beat6",
        "start_s": 34.55,
        "end_s": 36.15,
        "rate": "+2%",
        "text": "Instead, Level Four uses ceramic.",
    },
    {
        "id": "seg09_ceramic_climax",
        "beat": "beat6",
        "start_s": 36.35,
        "end_s": 41.80,
        "rate": "-2%",
        "text": (
            "Silicon-carbide grinds the steel tip flat, shatters into a cone, "
            "and lets backing layers trap every shard."
        ),
    },
    {
        "id": "seg10_loop_finale",
        "beat": "beat7",
        "start_s": 42.00,
        "end_s": 44.20,
        "rate": "-3%",
        "text": "And all seven layers work together when",
    },
]

# ── 4 Non-Overlapping Spatial Stages (25m separation => ZERO light bleed!) ──
STAGE1_ORIGIN = (0.00, 0.00, 0.00)           # Beats 1 & 7 — Mode C Ballistic Proving Range
STAGE2_ORIGIN = (25.00, 0.00, 1.35)          # Beat 2 — Mode A Cobalt-Teal Exploded 7-Layer Bench
STAGE3_ORIGIN = (50.00, 0.00, 1.35)          # Beats 3 & 4 — Mode D Dark Satin Stress-Wave & NIJ Clay Stage
STAGE4_SOFT_ORIGIN = (75.00, 0.00, 1.35)     # Beat 5A — Rifle Lab Sub-bench 4A (5.56mm vs Soft Kevlar)
STAGE4_STEEL_ORIGIN = (75.00, 0.90, 1.35)    # Beat 5B — Rifle Lab Sub-bench 4B (AR500 Steel Upward Spall)
STAGE4_CERAMIC_ORIGIN = (75.00, -0.95, 1.35) # Beat 6 — Rifle Lab Sub-bench 4C (Level IV SiC Ceramic Climax)

# ── Stage 1: Ballistic Proving Range Coordinates (MPFB2 rest-faces -Y) ──
RANGE_FLOOR_Z = 0.00
RANGE_CEILING_Z = 3.40

SHOOTER_POS = (-1.28, 0.00, 0.00)
SHOOTER_YAW_DEG = 90.0            # MPFB2 rest -Y rotated +90 deg -> faces +X (aiming at SWAT Operator)
SHOOTER_EYES_WORLD = (-1.20, 0.00, 1.635)
SHOOTER_CROWN_Z = 1.79

# Glock 19 Gen 5 1:1 metric specs (185 mm L x 128 mm H x 34 mm W)
GLOCK_LEN_M = 0.185
GLOCK_HEIGHT_M = 0.128
GLOCK_WIDTH_M = 0.034
GUN_GRIP_WORLD = (-0.78, 0.00, 1.33)
MUZZLE_WORLD = (-0.60, 0.00, 1.38)
EJECTION_PORT_WORLD = (-0.695, -0.017, 1.392)

OPERATOR_POS = (1.15, 0.00, 0.00)
OPERATOR_YAW_DEG = -90.0          # MPFB2 rest -Y rotated -90 deg -> faces -X (toward Shooter)
OPERATOR_CHEST_WORLD = (1.03, 0.00, 1.35)
OPERATOR_EYES_WORLD = (1.15, 0.00, 1.635)
OPERATOR_CROWN_Z = 1.79
OPERATOR_HELMET_CROWN_Z = 1.835   # FAST ballistic helmet outer shell crown
OPERATOR_PLATE_HOLD_WORLD = (0.86, -0.20, 1.28)  # Beat 7 cracked Level IV SiC plate held up

# ── Stage 2: 7 Real Bulletproof Jacket Layers Specification ──
LAYER_ORDER: tuple[str, ...] = (
    "cordura_1000d",
    "ripstop_tpu",
    "kevlar_30ply",
    "uhmwpe_dyneema",
    "sic_ceramic",
    "eva_trauma_foam",
    "spacer_mesh_3d",
)

# Relative X offsets (m) from STAGE2_ORIGIN[0] = 25.00m
# Assembled thickness ~47.3 mm centered at X=25.00; exploded span = 0.60 m (-0.30..+0.30)
SEVEN_LAYERS: dict[str, dict[str, Any]] = {
    "cordura_1000d": {
        "index": 1,
        "label": "1000D Cordura Nylon Outer Carrier",
        "thickness_mm": 1.5,
        "assembled_x": -0.0225,
        "exploded_x": -0.300,
        "highlight_window": (345, 420),
    },
    "ripstop_tpu": {
        "index": 2,
        "label": "Waterproof Ripstop TPU Sealed Sleeve",
        "thickness_mm": 0.8,
        "assembled_x": -0.0195,
        "exploded_x": -0.200,
        "highlight_window": (420, 495),
    },
    "kevlar_30ply": {
        "index": 3,
        "label": "30-Ply Woven Kevlar Aramid Catcher",
        "thickness_mm": 12.0,
        "assembled_x": -0.0115,
        "exploded_x": -0.095,
        "highlight_window": (495, 595),
    },
    "uhmwpe_dyneema": {
        "index": 4,
        "label": "Unidirectional UHMWPE Dyneema Stack",
        "thickness_mm": 10.0,
        "assembled_x": 0.0005,
        "exploded_x": 0.005,
        "highlight_window": (595, 640),
    },
    "sic_ceramic": {
        "index": 5,
        "label": "Silicon-Carbide (SiC) Level IV Ceramic Insert",
        "thickness_mm": 10.0,
        "assembled_x": 0.0110,
        "exploded_x": 0.105,
        "highlight_window": (620, 665),
    },
    "eva_trauma_foam": {
        "index": 6,
        "label": "Closed-Cell EVA Anti-Trauma Foam",
        "thickness_mm": 8.0,
        "assembled_x": 0.0205,
        "exploded_x": 0.205,
        "highlight_window": (645, 690),
    },
    "spacer_mesh_3d": {
        "index": 7,
        "label": "3D Hexagonal Spacer Mesh Liner",
        "thickness_mm": 5.0,
        "assembled_x": 0.0275,
        "exploded_x": 0.300,
        "highlight_window": (665, 715),
    },
}

# ── Stage 3: Stress-Wave & NIJ 0101.07 Roma Plastilina #1 Clay Geometry Constants ──
STAGE3_KEVLAR_FRONT_X = 50.000
STAGE3_CLAY_FRONT_X = 50.036
STAGE3_CLAY_BACK_X = 50.180
STAGE3_CALIPER_Z = 1.495           # Bare surgical 44 mm NIJ limit caliper directly above clay dent
NIJ_BFD_LIMIT_M = 0.044            # 44 mm NIJ 0101.07 maximum backface signature
STAGE3_CLAY_PEAK_DENT_M = 0.034    # 34 mm safe measured dent in Roma Plastilina #1 clay

# ── Stage 4: Rifle Test Chamber Coordinates ──
STAGE4_MANNEQUIN_NECK_WORLD = (75.02, 0.90, 1.56)
STAGE4_MANNEQUIN_CROWN_Z = 1.74
STAGE4C_CERAMIC_FRONT_X = 75.000
STAGE4C_CERAMIC_THICK_M = 0.010    # 10 mm monolithic SiC ceramic tile
STAGE4C_UHMWPE_FRONT_X = 75.012
STAGE4C_UHMWPE_MAX_BULGE_M = 0.018 # 18 mm UHMWPE + EVA + 3D mesh backface catch bulge


# ── Pure-Python Math & Vector Helpers ──
def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def v_add(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a: tuple[float, float, float], s: float) -> tuple[float, float, float]:
    return (a[0] * s, a[1] * s, a[2] * s)


def v_lerp(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def v_dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a: tuple[float, float, float]) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def v_norm(a: tuple[float, float, float]) -> tuple[float, float, float]:
    length = v_len(a)
    if length <= 1e-12:
        return (0.0, 0.0, 0.0)
    inv = 1.0 / length
    return (a[0] * inv, a[1] * inv, a[2] * inv)


def _range_smooth(f0: float, f1: float, f: float) -> float:
    span = f1 - f0
    if abs(span) < 1e-9:
        return 1.0 if f >= f1 else 0.0
    return smoothstep((f - f0) / span)


def _range_smoother(f0: float, f1: float, f: float) -> float:
    span = f1 - f0
    if abs(span) < 1e-9:
        return 1.0 if f >= f1 else 0.0
    return smootherstep((f - f0) / span)


def beat_id_at(f: float) -> int:
    """Return active beat number `1..7` for frame `f`."""
    ff = float(f)
    if ff <= 300.0:
        return 1
    if ff <= 720.0:
        return 2
    if ff <= 1230.0:
        return 3
    if ff <= 1680.0:
        return 4
    if ff <= 2070.0:
        return 5
    if ff <= 2520.0:
        return 6
    return 7


def stage_id_at(f: float) -> int:
    """Return active spatial stage index `1..4` for frame `f`."""
    b = beat_id_at(f)
    if b in (1, 7):
        return 1
    if b == 2:
        return 2
    if b in (3, 4):
        return 3
    return 4


# ── Blender 5.3 Slotted-Action Helper (Safe without `bpy`) ──
def iter_action_fcurves(action: Any):
    """Iterate FCurves seamlessly across Blender 4.x legacy Actions and Blender 5.3 Slotted Actions."""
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


# ── Stage 1 Kinematics (Beats 1 & 7): Glock, 9mm Bullet, SWAT Operator ──
def glock_slide_travel_m_at(f: float) -> float:
    """
    Glock 19 Gen 5 slide rearward travel (-X) in meters:
      - Press-check at `f=18..36`: crisp 0.011 m chamber peek & snap forward
      - Recoil blowback at `f=60..76`: full 0.036 m cycle & battery return
    """
    ff = float(f)
    # Press-check pulse (f=18..36)
    pc_dt = ff - EV["slide_press_check"]
    if 0.0 < pc_dt < 18.0:
        if pc_dt < 7.0:
            return 0.011 * smoothstep(pc_dt / 7.0)
        return 0.011 * (1.0 - smoothstep((pc_dt - 7.0) / 11.0))

    # Full firing blowback (f=60..76)
    dt = ff - EV["gun_fire"]
    if dt <= 0.0 or dt >= 16.0:
        return 0.0
    if dt < 4.0:
        return 0.036 * smoothstep(dt / 4.0)
    return 0.036 * (1.0 - smoothstep((dt - 4.0) / 12.0))


def glock_recoil_offset_at(f: float) -> tuple[float, float, float]:
    """Return `(dx_m, dy_m, pitch_deg)` for Glock 19 muzzle flip after `gun_fire` (f=60)."""
    ff = float(f)
    dt = ff - EV["gun_fire"]
    if dt < 0.0 or dt > 24.0:
        return (0.0, 0.0, 0.0)
    env = math.exp(-dt / 7.5) * math.sin(min(1.0, dt / 3.0) * math.pi * 0.5)
    return (-0.022 * env, 0.0, 13.5 * env)


def bullet_9mm_stage1_world_at(f: float) -> tuple[float, float, float]:
    """
    9mm FMJ world position in Stage 1 traveling from `MUZZLE_WORLD` (`f=60`)
    to `OPERATOR_CHEST_WORLD` (`f=204`) with subtle bullet-time stretch in Beat 1B.
    """
    ff = float(f)
    if ff <= EV["gun_fire"]:
        return MUZZLE_WORLD
    if ff >= EV["vest_hit_9mm"]:
        rx = operator_recoil_m_at(ff)
        return (OPERATOR_CHEST_WORLD[0] + rx, OPERATOR_CHEST_WORLD[1], OPERATOR_CHEST_WORLD[2])

    t = clamp((ff - EV["gun_fire"]) / float(EV["vest_hit_9mm"] - EV["gun_fire"]))
    # Slight S-curve pacing so bullet rockets out fast in 1A, glides legibly in 1B, slams chest in 1C
    t_shaped = 0.85 * t + 0.15 * smoothstep(t)
    return v_lerp(MUZZLE_WORLD, OPERATOR_CHEST_WORLD, t_shaped)


def operator_recoil_m_at(f: float) -> float:
    """
    SWAT Operator torso stagger (+X) in meters following point-blank 9mm chest hit (`f=204`):
    `0.000 -> 0.068 m` peak at `f=224` -> settles cleanly to `0.022 m` by `f=280`. Zero in Beat 7.
    """
    ff = float(f)
    if ff < EV["vest_hit_9mm"] or ff > 300.0:
        return 0.0
    dt = ff - EV["vest_hit_9mm"]
    peak_dt = float(EV["operator_recoil_peak"] - EV["vest_hit_9mm"])  # 20 frames
    if dt <= peak_dt:
        return 0.068 * smootherstep(dt / peak_dt)
    return 0.068 - 0.046 * smoothstep((dt - peak_dt) / 56.0)


def operator_chest_world_at(f: float) -> tuple[float, float, float]:
    """SWAT Operator chest center world position at frame `f`."""
    rx = operator_recoil_m_at(f)
    return (OPERATOR_CHEST_WORLD[0] + rx, OPERATOR_CHEST_WORLD[1], OPERATOR_CHEST_WORLD[2])


def operator_eyes_world_at(f: float) -> tuple[float, float, float]:
    """SWAT Operator eye-line world position at frame `f` (includes kinetic recoil lag & breathing)."""
    ff = float(f)
    rx = operator_recoil_m_at(ff) * 0.85
    breath_z = 0.0035 * math.sin((ff / float(FPS)) * 2.1)
    return (OPERATOR_EYES_WORLD[0] + rx, OPERATOR_EYES_WORLD[1], OPERATOR_EYES_WORLD[2] + breath_z)


# ── Stage 2 Kinematics (Beat 2): Exploded 7-Layer Floating Engineering Bench ──
def stage2_explode_factor_at(f: float) -> float:
    """
    Smooth separation factor `0.0` (assembled jacket) -> `1.0` (all 7 layers exploded along +X)
    across `EV["explode_start"]` (`f=324`) .. `EV["explode_peak"]` (`f=468`).
    """
    ff = float(f)
    if ff <= EV["explode_start"]:
        return 0.0
    if ff >= EV["explode_peak"]:
        return 1.0
    return smootherstep((ff - EV["explode_start"]) / float(EV["explode_peak"] - EV["explode_start"]))


def stage2_layer_x_offsets_at(f: float) -> dict[str, float]:
    """
    Return exact X offsets (in meters relative to `STAGE2_ORIGIN[0] = 25.0 m`) for all 7 jacket layers.
    """
    e = stage2_explode_factor_at(f)
    ff = float(f)
    # Subtle micro-levitation shimmer once exploded
    shimmer_amp = 0.0025 * e
    out: dict[str, float] = {}
    for idx, key in enumerate(LAYER_ORDER):
        spec = SEVEN_LAYERS[key]
        base_x = lerp(spec["assembled_x"], spec["exploded_x"], e)
        shimmer = shimmer_amp * math.sin((ff * 0.045) + idx * 0.9)
        out[key] = base_x + shimmer
    return out


def stage2_layer_highlight_at(f: float) -> dict[str, float]:
    """Return glowing edge-highlight intensity `0.0..1.0` for each of the 7 layers in Beat 2."""
    ff = float(f)
    out: dict[str, float] = {}
    for key in LAYER_ORDER:
        f0, f1 = SEVEN_LAYERS[key]["highlight_window"]
        if ff <= f0 or ff >= f1:
            out[key] = 0.0
        else:
            u = (ff - f0) / float(f1 - f0)
            out[key] = math.sin(u * math.pi)
    return out


# ── Stage 3 Kinematics (Beats 3 & 4): Micro Stress-Wave & NIJ Ballistic Clay ──
def stage3_bullet_x_at(f: float) -> float:
    """
    Stage 3 9mm bullet nose world X (`STAGE3_ORIGIN[0] = 50.000` is front Kevlar weave):
      - `f=721..780`: incoming approach `49.840 -> 50.000`
      - `f=780..1230`: caught inside transverse Kevlar cone `50.000 -> 50.032`
      - `f=1231..1680`: side-cutaway mushrooming & driving trauma foam/clay `50.014 -> 50.036`
    """
    ff = float(f)
    sx = STAGE3_KEVLAR_FRONT_X
    if ff < EV["stage3_kevlar_touch"]:
        t = clamp((ff - 721.0) / float(EV["stage3_kevlar_touch"] - 721.0))
        return sx - 0.160 * (1.0 - t)
    if ff <= 1230.0:
        return sx + stage3_kevlar_cone_depth_m_at(ff)
    # Beat 4: bullet is embedded at nose of compressed Kevlar cone driving into clay block
    t_b4 = _range_smoother(1231.0, float(EV["clay_dent_peak"]), ff)
    return sx + lerp(0.016, 0.036, t_b4)


def stage3_mushroom_factor_at(f: float) -> float:
    """
    Progressive 9mm FMJ copper/lead mushrooming factor `0.0` (intact ogive) -> `1.0` (flat pancake):
      - Ramps `0.0 -> 0.55` during Beat 3 catch (`f=780..1170`)
      - Completes `0.55 -> 1.00` crisply during Beat 4 cutaway (`f=1231..1350`)
    """
    ff = float(f)
    if ff <= EV["stage3_kevlar_touch"]:
        return 0.0
    if ff <= 1230.0:
        return 0.55 * smootherstep((ff - EV["stage3_kevlar_touch"]) / float(EV["kevlar_cone_max"] - EV["stage3_kevlar_touch"]))
    return lerp(0.55, 1.0, _range_smoother(1231.0, float(EV["mushroom_peak"]), ff))


def stage3_kevlar_cone_depth_m_at(f: float) -> float:
    """
    Transverse Kevlar pyramid cone inward deflection (+X) in meters (`0.000 -> 0.032 m`),
    with subtle damped elastic spring ripple after `kevlar_cone_max` (`f=1170`).
    """
    ff = float(f)
    if ff <= EV["stage3_kevlar_touch"]:
        return 0.0
    if ff <= EV["kevlar_cone_max"]:
        t = (ff - EV["stage3_kevlar_touch"]) / float(EV["kevlar_cone_max"] - EV["stage3_kevlar_touch"])
        return 0.032 * smootherstep(t)
    if ff <= 1230.0:
        dt = ff - EV["kevlar_cone_max"]
        return 0.032 + 0.0022 * math.sin(dt * 0.35) * math.exp(-dt / 30.0)
    # Beat 4 maintains cone depth synchronized with clay dent
    return 0.018 + 0.55 * stage3_clay_dent_m_at(ff)


def stage3_stress_wave_radius_m_at(f: float) -> float:
    """
    Supersonic `7,500 m/s` longitudinal stress-wave radial expansion (meters) across the 3D Kevlar weave:
    races outward from `0.000 m` at `f=786` to `0.125 m` (full weave span) by `f=1050` (~20x bullet speed).
    """
    ff = float(f)
    if ff <= EV["stress_wave_launch"]:
        return 0.0
    if ff >= EV["stress_wave_peak"]:
        # Gentle resonant pulse hold after reaching outer frame
        dt = ff - EV["stress_wave_peak"]
        return 0.125 + 0.004 * math.sin(dt * 0.12)
    t = (ff - EV["stress_wave_launch"]) / float(EV["stress_wave_peak"] - EV["stress_wave_launch"])
    # Fast explosive radial acceleration (sqrt-like front) matching acoustic wave propagation
    return 0.125 * (0.45 * math.sqrt(clamp(t)) + 0.55 * smoothstep(t))


def stage3_clay_dent_m_at(f: float) -> float:
    """
    NIJ 0101.07 Roma Plastilina #1 ballistic clay backface indentation in meters:
    smoothly deforms `0.000 -> 0.034 m` (`34 mm`, safely below the `44 mm` NIJ caliper!),
    holding permanent plastic deformation (clay does not spring back!).
    """
    ff = float(f)
    if ff < EV["clay_dent_start"]:
        # Small pre-load impression at Beat 4 opening
        if ff >= 1231.0:
            return 0.004 * _range_smooth(1231.0, float(EV["clay_dent_start"]), ff)
        return 0.0
    if ff >= EV["clay_dent_peak"]:
        return STAGE3_CLAY_PEAK_DENT_M
    t = (ff - EV["clay_dent_start"]) / float(EV["clay_dent_peak"] - EV["clay_dent_start"])
    return lerp(0.004, STAGE3_CLAY_PEAK_DENT_M, smootherstep(t))


# ── Stage 4 Kinematics (Beats 5 & 6): 5.56mm Soft Fail, AR500 Spall & Level IV Ceramic Climax ──
def stage4a_556_x_at(f: float) -> float:
    """
    Stage 4A (`X = 75.0, Y = 0.0`): Sharp `5.56mm` M855 green-tip (`950 m/s`) slices straight
    through soft Kevlar (`74.68 -> 75.000` at `f=1764` -> exits `75.020` at `f=1818` -> `75.32`).
    """
    ff = float(f)
    sx = STAGE4_SOFT_ORIGIN[0]
    if ff <= EV["soft_kevlar_pierce"]:
        t = clamp((ff - 1681.0) / float(EV["soft_kevlar_pierce"] - 1681.0))
        return lerp(sx - 0.320, sx, t)
    if ff <= EV["soft_kevlar_exit"]:
        # Slight drag while slicing through 30 soft Kevlar plies
        t = clamp((ff - EV["soft_kevlar_pierce"]) / float(EV["soft_kevlar_exit"] - EV["soft_kevlar_pierce"]))
        return lerp(sx, sx + 0.045, smoothstep(t))
    t = clamp((ff - EV["soft_kevlar_exit"]) / float(1875.0 - EV["soft_kevlar_exit"]))
    return lerp(sx + 0.045, sx + 0.320, t)


def stage4b_556_x_at(f: float) -> float:
    """
    Stage 4B (`X = 75.0, Y = +0.90`): `5.56mm` M855 strikes raw AR500 steel plate at `f=1944` (`X = 75.000`)
    and flattens/fragments against the strike face (`X = 75.002`).
    """
    ff = float(f)
    sx = STAGE4_STEEL_ORIGIN[0]
    if ff <= EV["steel_spall_hit"]:
        t = clamp((ff - 1876.0) / float(EV["steel_spall_hit"] - 1876.0))
        return lerp(sx - 0.300, sx, t)
    return sx + 0.002 * _range_smooth(float(EV["steel_spall_hit"]), float(EV["steel_spall_hit"]) + 6.0, ff)


def stage4b_spall_progress_at(f: float) -> float:
    """
    Fiery upward (`+Z`) AR500 steel spall spray expansion progress `0.0 -> 1.0`:
    ignites at `steel_spall_hit` (`f=1944`), streaks past witness mannequin neck at `f=1992` (~0.45),
    and clears above head by `f=2060`.
    """
    ff = float(f)
    if ff <= EV["steel_spall_hit"]:
        return 0.0
    return clamp((ff - EV["steel_spall_hit"]) / 116.0)


def stage4c_556_x_at(f: float) -> float:
    """
    Stage 4C (`X = 75.0, Y = -0.95`): Level IV SiC Ceramic Climax!
      - `f=2071..2148`: high-speed approach `74.58 -> 75.000` (slowing into 0.08x bullet-time)
      - `f=2148..2178`: **Dwell & Tip Erosion** (`75.000 -> 75.003 m`) as 2,800 HV SiC grinds hardened tip flat!
      - `f=2178..2280`: penetrates Voronoi shatter cone `75.003 -> 75.024 m` and stops dead inside UHMWPE!
    """
    ff = float(f)
    sx = STAGE4C_CERAMIC_FRONT_X
    if ff <= EV["ceramic_dwell_start"]:
        t = clamp((ff - 2071.0) / float(EV["ceramic_dwell_start"] - 2071.0))
        t_slow = 0.72 * t + 0.28 * (1.0 - (1.0 - t) ** 2.4)
        return lerp(sx - 0.420, sx, t_slow)
    if ff <= EV["ceramic_shatter_hit"]:
        # Dwell phase: projectile tip erodes flat at strike face before fracture cone opens!
        t = (ff - EV["ceramic_dwell_start"]) / float(EV["ceramic_shatter_hit"] - EV["ceramic_dwell_start"])
        return sx + 0.003 * smoothstep(t)
    t = clamp((ff - EV["ceramic_shatter_hit"]) / float(EV["uhmwpe_catch_peak"] - EV["ceramic_shatter_hit"]))
    return sx + 0.003 + 0.021 * smootherstep(t)


def stage4c_dwell_factor_at(f: float) -> float:
    """
    Ceramic interface dwell & plasma tip-erosion intensity `0.0..1.0`:
    ramps sharply at `ceramic_dwell_start` (`f=2148`), peaks during `f=2156..2178`,
    then fades smoothly as the 36-shard Voronoi shatter cone releases energy (`f=2178..2210`).
    """
    ff = float(f)
    if ff < EV["ceramic_dwell_start"] or ff > 2215.0:
        return 0.0
    if ff <= EV["ceramic_shatter_hit"]:
        return smootherstep((ff - EV["ceramic_dwell_start"]) / 10.0)
    return 1.0 - smoothstep((ff - EV["ceramic_shatter_hit"]) / 37.0)


def stage4c_uhmwpe_bulge_m_at(f: float) -> float:
    """
    UHMWPE + EVA Trauma Foam + 3D Spacer Mesh backface catch bulge (+X) in meters:
    ramps `0.000 -> 0.018 m` (`18 mm`) cleanly across `ceramic_shatter_hit` (`f=2178`) .. `uhmwpe_catch_peak` (`f=2280`).
    """
    ff = float(f)
    if ff <= EV["ceramic_shatter_hit"]:
        return 0.0
    if ff >= EV["uhmwpe_catch_peak"]:
        dt = ff - EV["uhmwpe_catch_peak"]
        return STAGE4C_UHMWPE_MAX_BULGE_M - 0.002 * smoothstep(dt / 90.0)
    t = (ff - EV["ceramic_shatter_hit"]) / float(EV["uhmwpe_catch_peak"] - EV["ceramic_shatter_hit"])
    return STAGE4C_UHMWPE_MAX_BULGE_M * smootherstep(t)


# ── Deterministic Camera Choreography & 9:16 Projection SSOT ──
# Frame-1 Exact Starting Pose (reused identically at f=2700 for 0.000 mm seamless YouTube Shorts loop!)
FRAME1_CAM: tuple[float, float, float] = (-0.34, -0.96, 1.40)
FRAME1_TGT: tuple[float, float, float] = (-0.68, 0.00, 1.365)
FRAME1_LENS_MM: float = 85.0
FRAME1_FSTOP: float = 1.9
FRAME1_ROLL_DEG: float = -1.5

# Spring-damped impulse shakes strictly bounded inside each shot (zero bleed across cuts or loop ends!)
_IMPULSE_SHAKES: tuple[tuple[str, float, float, float, float, float, float, float], ...] = (
    ("gun_fire",            0.0075, 0.0025, 0.0060, 0.26, 2.30, 2.85, 18.0),  # f=60..78 (< cut 84)
    ("vest_hit_9mm",        0.0150, 0.0055, 0.0120, 0.16, 1.95, 2.45, 36.0),  # f=204..240
    ("steel_spall_hit",     0.0085, 0.0030, 0.0075, 0.19, 2.10, 2.65, 28.0),  # f=1944..1972
    ("ceramic_shatter_hit", 0.0125, 0.0045, 0.0105, 0.12, 2.15, 2.70, 46.0),  # f=2178..2224
)


def _spring_impulse_offset(ff: float) -> tuple[float, float, float]:
    sx = sy = sz = 0.0
    for ev_key, ax, ay, az, decay, fa, fb, max_dur in _IMPULSE_SHAKES:
        dt = ff - float(EV[ev_key])
        if 0.0 <= dt <= max_dur:
            env = math.exp(-dt * decay) * math.sin(min(1.0, dt / 2.2) * math.pi * 0.5)
            fade_out = 1.0 - smoothstep((dt - (max_dur - 4.0)) / 4.0) if dt > (max_dur - 4.0) else 1.0
            e = env * fade_out
            sx += ax * e * math.sin(dt * fa)
            sy += ay * e * math.cos(dt * (fa * 0.85))
            sz += az * e * math.sin(dt * fb + 0.8)
    return (sx, sy, sz)


def camera_pose_at(
    f: float,
    include_shake: bool = True,
) -> tuple[
    tuple[float, float, float],
    tuple[float, float, float],
    float,
    float,
    float,
    float,
]:
    """
    Return `(pos, target, lens_mm, fstop, roll_deg, focus_dist)` for frame `f` (`1..2700`).
    Enforces:
      - Strict 180-degree action axis (`cam_y < -0.25 m` across ALL 2700 frames)
      - Exact loop lock: `camera_pose_at(2700) == camera_pose_at(1)` (`< 1e-6` error!)
      - Constant hard-cut boundaries matching `PRE_CUT_FRAMES`
    """
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    roll_deg = 0.0
    focus_pt: tuple[float, float, float] | None = None

    if ff <= 84.0:
        # Beat 1A (1..84): Frame-1 Macro Glock 19 Gen 5 (press-check f=18, trigger f=48, fire f=60)
        t = _range_smooth(1.0, 84.0, ff)
        pos = v_lerp(FRAME1_CAM, (-0.30, -0.88, 1.405), t)
        tgt = v_lerp(FRAME1_TGT, (-0.64, 0.00, 1.375), t)
        lens_mm = lerp(FRAME1_LENS_MM, 82.0, t)
        fstop = lerp(FRAME1_FSTOP, 2.0, t)
        roll_deg = lerp(FRAME1_ROLL_DEG, -0.5, t)
        focus_pt = v_lerp(EJECTION_PORT_WORLD, MUZZLE_WORLD, t * 0.7)

    elif ff <= 198.0:
        # Beat 1B (85..198): Supersonic 9mm bullet-ride / front-3/4 SWAT Operator standoff
        t = _range_smoother(85.0, 198.0, ff)
        pos = v_lerp((0.30, -2.55, 1.46), (0.52, -1.78, 1.45), t)
        tgt = v_lerp((0.56, 0.00, 1.42), (0.98, 0.00, 1.44), t)
        lens_mm = lerp(26.0, 42.0, t)
        fstop = lerp(2.2, 2.4, t)
        roll_deg = lerp(-1.5, 0.0, t)
        b_pos = bullet_9mm_stage1_world_at(ff)
        focus_pt = v_lerp(b_pos, OPERATOR_CHEST_WORLD, smoothstep(t))

    elif ff <= 300.0:
        # Beat 1C (199..300): Point-blank 9mm chest impact (f=204) + SWAT recoil & vest ripple
        t = _range_smooth(199.0, 300.0, ff)
        rx = operator_recoil_m_at(ff)
        pos = v_lerp((0.58, -1.66, 1.44), (0.68, -1.56, 1.45), t)
        tgt = (lerp(1.05, 1.11, t) + rx * 0.45, 0.00, lerp(1.44, 1.45, t))
        lens_mm = lerp(46.0, 49.0, t)
        fstop = 2.0
        roll_deg = 0.0
        focus_pt = operator_chest_world_at(ff)

    elif ff <= 720.0:
        # Beat 2 (301..720): Stage 2 Exploded 7-Layer Floating Engineering Bench (Mode A Cobalt-Teal)
        t = _range_smoother(301.0, 720.0, ff)
        e = stage2_explode_factor_at(ff)
        # Smooth 3/4 orbital sweep on -Y side from front-left to front-right showing all 7 floating layers
        pos = (
            lerp(24.52, 25.44, t),
            lerp(-1.58, -1.86, smoothstep(e)) - 0.06 * math.sin(t * math.pi),
            lerp(1.46, 1.42, t),
        )
        tgt = (lerp(24.99, 25.01, t), 0.00, 1.35)
        lens_mm = lerp(52.0, 45.0, smoothstep(e))
        fstop = 4.0
        roll_deg = lerp(-1.5, 1.5, t)
        focus_pt = STAGE2_ORIGIN

    elif ff <= 1230.0:
        # Beat 3 (721..1230): Stage 3 SIGNATURE MONEY-SHOT — Macro 240+ 3D Kevlar & 7,500 m/s Stress-Wave
        t_in = _range_smooth(721.0, 810.0, ff)
        t_out = _range_smoother(810.0, 1230.0, ff)
        pos = v_lerp(
            v_lerp((49.64, -0.66, 1.37), (49.69, -0.72, 1.37), t_in),
            (49.74, -1.04, 1.39),
            t_out,
        )
        tgt = v_lerp((49.96, 0.00, 1.35), (50.005, 0.00, 1.35), _range_smooth(721.0, 960.0, ff))
        lens_mm = lerp(84.0, 70.0, t_out)
        fstop = lerp(2.0, 2.5, t_out)
        roll_deg = lerp(-2.5, 0.5, t_out)
        focus_pt = (stage3_bullet_x_at(ff), 0.00, STAGE3_ORIGIN[2])

    elif ff <= 1680.0:
        # Beat 4 (1231..1680): Stage 3 Side Cutaway — Mushrooming 9mm + NIJ Clay 34mm / 44mm Caliper
        t = _range_smoother(1231.0, 1680.0, ff)
        pos = v_lerp((50.06, -1.00, 1.37), (50.085, -0.92, 1.39), t)
        tgt = v_lerp((50.068, 0.00, 1.355), (50.075, 0.00, 1.365), t)
        lens_mm = lerp(62.0, 65.0, t)
        fstop = 3.2
        roll_deg = 0.0
        focus_pt = (STAGE3_CLAY_FRONT_X + stage3_clay_dent_m_at(ff) * 0.5, 0.00, STAGE3_ORIGIN[2])

    elif ff <= 1875.0:
        # Beat 5A (1681..1875): Stage 4A — Sharp 5.56mm M855 Slices Straight Through Soft Kevlar
        t = _range_smooth(1681.0, 1875.0, ff)
        pos = v_lerp((74.88, -1.04, 1.38), (75.10, -0.96, 1.37), t)
        tgt = v_lerp((74.96, 0.00, 1.35), (75.08, 0.00, 1.35), t)
        lens_mm = lerp(64.0, 66.0, t)
        fstop = 2.4
        roll_deg = -2.0
        focus_pt = (clamp(stage4a_556_x_at(ff), 74.82, 75.18), 0.00, STAGE4_SOFT_ORIGIN[2])

    elif ff <= 2070.0:
        # Beat 5B (1876..2070): Stage 4B (Y=+0.90) — AR500 Steel Plate Fiery Upward Spall Past Witness Neck
        # Camera stays strictly on cam_y < -0.45 m for global 180-degree axis compliance!
        t = _range_smoother(1876.0, 2070.0, ff)
        pos = v_lerp((74.82, -0.54, 1.44), (74.92, -0.48, 1.49), t)
        tgt = v_lerp((74.98, 0.90, 1.44), (75.02, 0.90, 1.50), t)
        lens_mm = lerp(56.0, 58.0, t)
        fstop = 2.8
        roll_deg = lerp(0.0, 2.5, t)
        focus_pt = v_lerp(STAGE4_STEEL_ORIGIN, STAGE4_MANNEQUIN_NECK_WORLD, smoothstep(t))

    elif ff <= 2520.0:
        # Beat 6 (2071..2520): Stage 4C (Y=-0.95) — CLIMAX Level IV SiC Ceramic Dwell + 36-Shard Voronoi Shatter
        if ff <= 2178.0:
            t = _range_smoother(2071.0, 2178.0, ff)
            pos = v_lerp((74.74, -1.98, 1.38), (74.90, -1.88, 1.37), t)
            tgt = v_lerp((74.94, -0.95, 1.35), (75.01, -0.95, 1.35), t)
            lens_mm = lerp(76.0, 84.0, t)
            fstop = 2.2
            roll_deg = lerp(-2.5, -0.5, t)
        else:
            t = _range_smoother(2178.0, 2520.0, ff)
            pos = v_lerp((74.90, -1.88, 1.37), (75.12, -2.08, 1.40), t)
            tgt = v_lerp((75.01, -0.95, 1.35), (75.03, -0.95, 1.35), t)
            lens_mm = lerp(84.0, 66.0, t)
            fstop = lerp(2.2, 2.8, t)
            roll_deg = lerp(-0.5, 1.0, t)
        focus_pt = (stage4c_556_x_at(ff), STAGE4_CERAMIC_ORIGIN[1], STAGE4_CERAMIC_ORIGIN[2])

    elif ff <= 2640.0:
        # Beat 7A (2521..2640): Stage 1 Proving Range — SWAT Operator Survivor Holding Cracked Ceramic Plate
        t = _range_smoother(2521.0, 2640.0, ff)
        pos = v_lerp((0.58, -1.64, 1.46), (0.54, -1.58, 1.46), t)
        tgt = v_lerp((1.02, -0.05, 1.45), (1.00, -0.06, 1.45), t)
        lens_mm = lerp(47.0, 49.0, t)
        fstop = 2.4
        roll_deg = 0.0
        focus_pt = v_lerp(OPERATOR_EYES_WORLD, OPERATOR_PLATE_HOLD_WORLD, 0.40)

    else:
        # Beat 7B (2640..2700): Exact Seamless Loop Whip back to Frame-1 Glock Macro (f=2700 == f=1!)
        t = _range_smoother(2640.0, 2700.0, ff)
        pos = v_lerp((0.54, -1.58, 1.46), FRAME1_CAM, t)
        tgt = v_lerp((1.00, -0.06, 1.45), FRAME1_TGT, t)
        lens_mm = lerp(49.0, FRAME1_LENS_MM, t)
        fstop = lerp(2.4, FRAME1_FSTOP, t)
        roll_deg = lerp(0.0, FRAME1_ROLL_DEG, t)
        focus_pt = v_lerp(
            v_lerp(OPERATOR_EYES_WORLD, OPERATOR_PLATE_HOLD_WORLD, 0.40),
            EJECTION_PORT_WORLD,
            t,
        )

    if include_shake:
        sx, sy, sz = _spring_impulse_offset(ff)
        if abs(sx) > 1e-12 or abs(sy) > 1e-12 or abs(sz) > 1e-12:
            pos = (pos[0] + sx, pos[1] + sy, pos[2] + sz)
            tgt = (tgt[0] + sx * 0.30, tgt[1] + sy * 0.30, tgt[2] + sz * 0.30)

    focus_dist = v_len(v_sub(focus_pt if focus_pt is not None else tgt, pos))
    return (pos, tgt, lens_mm, fstop, roll_deg, focus_dist)


def project_world_to_ndc(
    world_pt: tuple[float, float, float],
    cam_pos: tuple[float, float, float],
    cam_tgt: tuple[float, float, float],
    lens_mm: float,
    roll_deg: float = 0.0,
) -> tuple[float, float, float]:
    """
    Project a 3D world point into 9:16 portrait NDC `(ndc_x, ndc_y, depth_m)` in `[-1, +1]`,
    matching Blender's `1080x1920` `sensor_fit='VERTICAL'` (or `'AUTO'`) camera with `36.0 mm`
    long-edge sensor (`SENSOR_H_EFF_MM = 36.0`, `SENSOR_W_EFF_MM = 20.25`) and camera local Z roll.
    """
    fwd = v_norm(v_sub(cam_tgt, cam_pos))
    if v_len(fwd) <= 1e-9:
        return (0.0, 0.0, 0.0)

    # World-up right vector perpendicular to forward
    right0 = v_norm((fwd[1], -fwd[0], 0.0))
    if v_len(right0) <= 1e-9:
        right0 = (1.0, 0.0, 0.0)
    up0 = v_cross(right0, fwd)

    if abs(roll_deg) > 1e-9:
        rad = math.radians(roll_deg)
        c = math.cos(rad)
        s = math.sin(rad)
        right = v_add(v_scale(right0, c), v_scale(up0, s))
        up = v_add(v_scale(up0, c), v_scale(right0, -s))
    else:
        right = right0
        up = up0

    rel = v_sub(world_pt, cam_pos)
    depth = v_dot(rel, fwd)
    if depth <= 1e-5:
        return (0.0, 0.0, depth)

    px = v_dot(rel, right)
    py = v_dot(rel, up)

    half_w = depth * (0.5 * SENSOR_W_EFF_MM / float(lens_mm))
    half_h = depth * (0.5 * SENSOR_H_EFF_MM / float(lens_mm))
    return (px / half_w, py / half_h, depth)
