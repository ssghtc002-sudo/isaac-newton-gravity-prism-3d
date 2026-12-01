"""
explainer_contract.py — Pure-Python Single Source of Truth (SSOT) for
`how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
(V16 Forensic Native-4K Standard: 60 fps, 2100 frames, 35.0 s, 9:16 Portrait).

STRICT ZERO-`bpy` MODULE — safely imported by all 3D builders, audio pipelines,
camera choreography, and pure-Python framing verification scripts.
"""
from __future__ import annotations

import math
from typing import Any

# ── Episode Identity & Core Timeline Constants ──
EPISODE_SLUG = "how-bulletproof-jacket-works-explained"
EPISODE_TITLE = "How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
AUDIO_VERSION = "v2.0"

FPS = 60
DURATION_S = 35.0
TOTAL_FRAMES = 2100

# 9:16 Portrait Render & Blender VERTICAL/AUTO Camera Sensor Constants
# In Blender, `1080x1920` (and Native 4K `2160x3840`) with `sensor_fit='VERTICAL'`
# maps the 36.0 mm long-edge vertically (`SENSOR_H_EFF_MM=36.0`)
# and `36.0 * (9/16) = 20.25 mm` horizontally (`SENSOR_W_EFF_MM=20.25`).
RES_W = 1080
RES_H = 1920
ASPECT_W_OVER_H = RES_W / float(RES_H)  # 0.5625 (9/16)
SENSOR_FIT = "VERTICAL"
SENSOR_W_MM = 36.0
SENSOR_H_EFF_MM = 36.0
SENSOR_W_EFF_MM = SENSOR_H_EFF_MM * ASPECT_W_OVER_H  # 20.25 mm

# ── 7-Beat Frame Windows (inclusive, 2100 frames = 35.0 s) ──
# Beats 4, 5, 6 (`f=811..1860`) form ONE continuous, unbroken 17.5s 6-layer cutaway glide!
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 270),        # 0.0–4.5s:  Mast Gunshot (Glock 19 macro, blast, brass eject, slow-mo barrel exit)
    "beat2": (271, 570),      # 4.5–9.5s:  Ultra Slow-Mo Bullet Tracking (5.0s unbroken glide across 2.20m runway)
    "beat3": (571, 810),      # 9.5–13.5s: SWAT Chest Impact, Vest Ripple, Recoil & Push into Smoking Entry
    "beat4": (811, 1110),     # 13.5–18.5s: Stage 2 Cutaway Glide Pt 1 — Layer 1 (Cordura) & Layer 2 (Waterproof TPU)
    "beat5": (1111, 1530),    # 18.5–25.5s: Stage 2 Cutaway Glide Pt 2 — Layer 3 (30-Ply Kevlar Web + Mushrooming CLIMAX)
    "beat6": (1531, 1860),    # 25.5–31.0s: Stage 2 Cutaway Glide Pt 3 — Layer 4 (UHMWPE) + Layer 5 (Foam) + Layer 6 (Mesh)
    "beat7": (1861, 2100),    # 31.0–35.0s: Funny Survivor Payoff (pluck, smirk-flick, shoulder brush) + Exact Frame-1 Loop
}

# Granular Sub-Shot Windows (inclusive)
SUB_SHOTS: dict[str, tuple[int, int]] = {
    "beat1": (1, 270),        # 0.00–4.50s: Macro Glock 19 Gen 5 press-check, trigger, fiery blast, slow-mo bullet exit
    "beat2": (271, 570),      # 4.50–9.50s: Unbroken 5-second slow-mo bullet tracking + cyan air-vortex rings
    "beat3": (571, 810),      # 9.50–13.50s: Front-3/4 SWAT chest impact (f=600), recoil (f=624), push toward vest
    "beat4": (811, 1110),     # 13.50–18.50s: Stage 2 continuous cutaway — Layer 1 Cordura rip & Layer 2 TPU pierce
    "beat5": (1111, 1530),    # 18.50–25.50s: Stage 2 continuous cutaway — Layer 3 30-Ply Kevlar web catch & mushroom
    "beat6": (1531, 1860),    # 25.50–31.00s: Stage 2 continuous cutaway — Layer 4 UHMWPE stop + Layer 5 Foam + Layer 6 Mesh
    "beat7a": (1861, 2045),   # 31.00–34.08s: Funny SWAT survivor (look down -> pluck bullet -> smirk & flick -> shoulder brush)
    "beat7b": (2046, 2100),   # 34.08–35.00s: Crisp rapid whip-pan lock back to exact Frame-1 Glock macro (f=2100 == f=1)
}

# Hard-cut pre-frames (`f_cut` -> `f_cut + 1` receives CONSTANT interpolation so Cycles motion blur never smears)
# ONLY 4 clean cuts across the entire 35-second short!
PRE_CUT_FRAMES: frozenset[int] = frozenset({270, 570, 810, 1860})

# ── Frame-Accurate Physical & Sonic Event Milestones (synced ±1f to master_audio.wav!) ──
EV: dict[str, int] = {
    # Beat 1 — Stage 1 Proving Range: Mast Gunshot (f=1..270)
    "slide_press_check": 20,          # 0.33s — Crisp metallic Glock 19 Gen 5 slide press-check
    "trigger_squeeze": 46,            # 0.77s — Safe-action trigger pull begins (f=46..68)
    "gun_fire": 68,                   # 1.13s — EPIC fiery muzzle fireball + sparks + smoke + punchy gunshot crack!
    "casing_eject": 72,               # 1.20s — Spinning brass casing ejects from right port
    "bullet_barrel_exit": 80,         # 1.33s — Spinning bullet emerges clearly into slow-mo muzzle fireball
    # Beat 2 — Stage 1 Proving Range: 5-Second Ultra Slow-Mo Tracking (f=271..570)
    "tracking_cut": 271,              # 4.52s — Cut to unbroken parallel bullet-tracking shot (-0.78 -> +1.14 m)
    "bullet_midflight": 420,          # 7.00s — Midpoint of 2.20 m proving-range runway, swirling cyan shock rings
    # Beat 3 — Stage 1 Proving Range: Chest Impact & Recoil (f=571..810)
    "impact_cut": 571,                # 9.52s — Cut to front-3/4 SWAT Operator chest impact shot
    "vest_hit_9mm": 600,              # 10.00s — Bullet slams dead-center into SWAT chest vest!
    "operator_recoil_peak": 624,      # 10.40s — Peak kinetic torso recoil, vest impact ripple & gasp
    # Beats 4, 5, 6 — Stage 2 Continuous Unbroken 6-Layer Cutaway Glide (f=811..1860)
    "cutaway_enter": 811,             # 13.52s — Cut to Stage 2 illuminated 6-layer side-cutaway
    "layer1_cordura_rip": 885,        # 14.75s — Layer 1: Bullet rips through 1000D Cordura outer shell (X=30.000)
    "layer2_tpu_pierce": 1010,        # 16.83s — Layer 2: Bullet pierces waterproof Ripstop TPU sleeve (X=30.022)
    "bgm_silence_start": 1132,        # 18.87s — V16 Climax 300 ms TOTAL BGM MUTE (f=1132..1150)!
    "layer3_kevlar_hit": 1140,        # 19.00s — CLIMAX: Bullet slams into Layer 3 30-Ply Woven Golden Kevlar (X=30.044)!
    "bgm_resume": 1150,               # 19.17s — 300 ms mute ends; massive golden web catch & sub-braam swell!
    "stress_wave_peak": 1350,         # 22.50s — Golden tension wave engulfs entire 250+ yarn spiderweb net
    "bullet_mushroom_peak": 1470,     # 24.50s — Bullet spin reaches 0 & nose crushes flat into wide mushroom!
    "layer4_uhmwpe_stop": 1575,       # 26.25s — Layer 4: Flattened bullet STOPS DEAD against UHMWPE backer (X=30.100)!
    "layer5_foam_cushion_peak": 1710, # 28.50s — Layer 5: EVA anti-trauma foam compresses & cushions shockwave bulge
    "layer6_mesh_disperse": 1790,     # 29.83s — Layer 6: 3D hex spacer mesh safely disperses residual shock ripple
    # Beat 7 — Stage 1 Proving Range: Funny Survivor Payoff & Seamless Loop (f=1861..2100)
    "finale_cut": 1861,               # 31.02s — Return to Proving Range: SWAT Operator standing strong
    "funny_look_down": 1880,          # 31.33s — Operator looks down at his smoking chest vest in disbelief
    "funny_pluck_bullet": 1925,       # 32.08s — Right gloved hand plucks the flattened bullet straight out of vest!
    "funny_flick_away": 1972,         # 32.87s — Cocky smirk into camera & casually flicks bullet away (*ding/whoosh*!)
    "funny_shoulder_brush": 2008,     # 33.47s — Casually brushes dust off left shoulder twice ("no big deal!")
    "loop_whip_start": 2045,          # 34.08s — Crisp rapid whip-pan back to exact Frame-1 Glock pose (f=2100 == f=1)!
}

# ── Exact 35.0s @zackdfilms 2nd-Person Narration Script (~109 words, ~3.1 wps) ──
# Pure conversational curiosity, zero hype words, drops ~0.95s early before 35.0s,
# and loops grammatically back into Sentence 1 ("...even" -> "If you get shot...")!
VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "seg01_gunshot",
        "beat": "beat1",
        "start_s": 0.05,
        "end_s": 4.40,
        "rate": "+0%",
        "text": "If you get shot while wearing a bulletproof jacket, it doesn't bounce the bullet off like a wall.",
    },
    {
        "id": "seg02_tracking",
        "beat": "beat2",
        "start_s": 4.65,
        "end_s": 9.30,
        "rate": "+0%",
        "text": "Instead, even at nine hundred miles an hour, six hidden layers work together to catch it.",
    },
    {
        "id": "seg03_impact",
        "beat": "beat3",
        "start_s": 9.55,
        "end_s": 13.30,
        "rate": "+2%",
        "text": "The second it hits your chest, the stopping chain starts in less than a millisecond.",
    },
    {
        "id": "seg04_outer_layers",
        "beat": "beat4",
        "start_s": 13.55,
        "end_s": 18.30,
        "rate": "+2%",
        "text": (
            "First, the bullet tears through the tough Cordura shell and pierces the waterproof sleeve "
            "protecting the inside."
        ),
    },
    {
        "id": "seg05_kevlar_net",
        "beat": "beat5",
        "start_s": 18.55,
        "end_s": 25.30,
        "rate": "+1%",
        "text": (
            "Next, thirty woven layers of golden Kevlar stretch like a spiderweb, "
            "grabbing the bullet and crushing it flat."
        ),
    },
    {
        "id": "seg06_backer_cushion",
        "beat": "beat6",
        "start_s": 25.55,
        "end_s": 30.60,
        "rate": "+1%",
        "text": (
            "A rigid polyethylene backing stops it completely, while trauma foam and 3D mesh "
            "cushion the shock across your chest."
        ),
    },
    {
        "id": "seg07_funny_finale",
        "beat": "beat7",
        "start_s": 30.85,
        "end_s": 34.05,
        "rate": "-2%",
        "text": "Leaving you without a scratch—so you can just brush off the dust, even",
    },
]

# ── ONLY 2 Cohesive Spatial Stages (30.0 m separation => ZERO light bleed!) ──
STAGE1_ORIGIN: tuple[float, float, float] = (0.00, 0.00, 0.00)    # Beats 1, 2, 3, 7 — Mode C Ballistic Proving Range
STAGE2_ORIGIN: tuple[float, float, float] = (30.00, 0.00, 1.35)   # Beats 4, 5, 6 — Mode A/D Illuminated 6-Layer Cutaway

# ── Stage 1: Ballistic Proving Range Coordinates (2.20 m slow-mo flight runway; MPFB2 rest-faces -Y) ──
RANGE_FLOOR_Z = 0.00
RANGE_CEILING_Z = 3.40

SHOOTER_POS: tuple[float, float, float] = (-1.65, 0.00, 0.00)
SHOOTER_YAW_DEG = 90.0            # MPFB2 rest -Y rotated +90 deg -> faces +X (aiming down runway)
SHOOTER_EYES_WORLD: tuple[float, float, float] = (-1.57, 0.00, 1.635)
SHOOTER_CROWN_Z = 1.79

# Glock 19 Gen 5 1:1 metric specs (185 mm L x 128 mm H x 34 mm W)
GLOCK_LEN_M = 0.185
GLOCK_HEIGHT_M = 0.128
GLOCK_WIDTH_M = 0.034
GUN_GRIP_WORLD: tuple[float, float, float] = (-1.15, 0.00, 1.33)
MUZZLE_WORLD: tuple[float, float, float] = (-0.97, 0.00, 1.38)
EJECTION_PORT_WORLD: tuple[float, float, float] = (-1.065, -0.017, 1.392)

OPERATOR_POS: tuple[float, float, float] = (1.35, 0.00, 0.00)
OPERATOR_YAW_DEG = -90.0          # MPFB2 rest -Y rotated -90 deg -> faces -X (toward Shooter)
OPERATOR_CHEST_WORLD: tuple[float, float, float] = (1.23, 0.00, 1.35)
OPERATOR_EYES_WORLD: tuple[float, float, float] = (1.35, 0.00, 1.635)
OPERATOR_LEFT_SHOULDER_WORLD: tuple[float, float, float] = (1.31, -0.17, 1.48)  # Camera-facing shoulder for Beat 7 brush!
OPERATOR_CROWN_Z = 1.79
OPERATOR_HELMET_CROWN_Z = 1.835   # FAST ballistic helmet outer shell crown

# ── Stage 2: Illuminated 6-Layer Ballistic Jacket Side-Cutaway (`STAGE2_ORIGIN = (30.0, 0.0, 1.35)`) ──
LAYER_ORDER: tuple[str, ...] = (
    "cordura_1000d",
    "ripstop_tpu",
    "kevlar_30ply",
    "uhmwpe_backer",
    "trauma_foam",
    "spacer_mesh_3d",
)

# Relative X offsets (m) from STAGE2_ORIGIN[0] = 30.000 m, with crisp 12–16 mm illuminated cutaway gaps
SIX_LAYERS: dict[str, dict[str, Any]] = {
    "cordura_1000d": {
        "index": 1,
        "label": "1. 1000D CORDURA",
        "description": "Jet-Black 1000D Cordura Outer Shell",
        "rel_x": 0.000,
        "world_x": 30.000,
        "thickness_mm": 3.0,
        "highlight_window": (840, 985),
    },
    "ripstop_tpu": {
        "index": 2,
        "label": "2. WATERPROOF TPU",
        "description": "Waterproof Ripstop TPU Sealed Sleeve",
        "rel_x": 0.022,
        "world_x": 30.022,
        "thickness_mm": 2.0,
        "highlight_window": (985, 1115),
    },
    "kevlar_30ply": {
        "index": 3,
        "label": "3. 30-PLY KEVLAR",
        "description": "30-Ply Woven Golden Kevlar Web (250+ 3D Splines)",
        "rel_x": 0.044,
        "world_x": 30.044,
        "thickness_mm": 12.0,
        "max_cone_m": 0.056,
        "highlight_window": (1120, 1530),
    },
    "uhmwpe_backer": {
        "index": 4,
        "label": "4. UHMWPE BACKER",
        "description": "Cross-Plied Pearlescent UHMWPE Backing Stop",
        "rel_x": 0.106,
        "world_x": 30.106,
        "thickness_mm": 10.0,
        "max_bulge_m": 0.018,
        "highlight_window": (1535, 1665),
    },
    "trauma_foam": {
        "index": 5,
        "label": "5. TRAUMA FOAM",
        "description": "Perforated Closed-Cell EVA Anti-Trauma Foam Pad",
        "rel_x": 0.128,
        "world_x": 30.128,
        "thickness_mm": 10.0,
        "highlight_window": (1665, 1765),
    },
    "spacer_mesh_3d": {
        "index": 6,
        "label": "6. 3D SPACER MESH",
        "description": "Breathable 3D Hexagonal Spacer-Mesh Comfort Liner",
        "rel_x": 0.148,
        "world_x": 30.148,
        "thickness_mm": 7.0,
        "highlight_window": (1765, 1860),
    },
}

# ── Explicit 3D Obsidian Layer Plaques (Stage 2 Cutaway ONLY — Beats 1, 2, 3, 7 stay 100% plaque-free!) ──
# Per AGENTS.md Section 3 (Obsidian Plaque Fallback on f/8.0 blueprint cutaway cuts):
#   - All 6 plaques sit at Y = -0.02 m (within ±0.05 m of focal plane!) at f/8.0 for razor sharpness.
#   - Staggered cleanly above & below the cutaway stack with thin 3D leader pins to each exact layer X.
#   - Strictly clear of -0.567 subtitles (`-0.44 <= NDC Y <= +0.74`, `|NDC X| <= 0.84`, `char_h_ndc >= 0.032`).
PLAQUE_Y_WORLD = -0.020
PLAQUE_CHAR_H_M = 0.0165   # ~16.5 mm physical caps -> char_h_ndc ≈ 0.040–0.044 (>= 0.032!)

LABELS: tuple[tuple[str, str, tuple[int, int]], ...] = (
    ("layer1_cordura", "1. 1000D CORDURA",  (840, 985)),
    ("layer2_tpu",     "2. WATERPROOF TPU", (985, 1115)),
    ("layer3_kevlar",  "3. 30-PLY KEVLAR",  (1120, 1530)),
    ("layer4_uhmwpe",  "4. UHMWPE BACKER",  (1535, 1665)),
    ("layer5_foam",    "5. TRAUMA FOAM",    (1665, 1765)),
    ("layer6_mesh",    "6. 3D SPACER MESH", (1765, 1860)),
)

LAYER_PLAQUES: tuple[dict[str, Any], ...] = (
    {
        "key": "layer1_cordura",
        "layer_key": "cordura_1000d",
        "text": "1. 1000D CORDURA",
        "stagger": "top",
        "pin_world": (30.000, 0.000, 1.460),
        "plaque_world": (30.004, PLAQUE_Y_WORLD, 1.545),
        "char_h_m": PLAQUE_CHAR_H_M,
        "window": (840, 985),
    },
    {
        "key": "layer2_tpu",
        "layer_key": "ripstop_tpu",
        "text": "2. WATERPROOF TPU",
        "stagger": "bottom",
        "pin_world": (30.022, 0.000, 1.240),
        "plaque_world": (30.024, PLAQUE_Y_WORLD, 1.165),
        "char_h_m": PLAQUE_CHAR_H_M,
        "window": (985, 1115),
    },
    {
        "key": "layer3_kevlar",
        "layer_key": "kevlar_30ply",
        "text": "3. 30-PLY KEVLAR",
        "stagger": "top",
        "pin_world": (30.052, 0.000, 1.465),
        "plaque_world": (30.062, PLAQUE_Y_WORLD, 1.565),
        "char_h_m": PLAQUE_CHAR_H_M,
        "window": (1120, 1530),
    },
    {
        "key": "layer4_uhmwpe",
        "layer_key": "uhmwpe_backer",
        "text": "4. UHMWPE BACKER",
        "stagger": "bottom",
        "pin_world": (30.106, 0.000, 1.240),
        "plaque_world": (30.102, PLAQUE_Y_WORLD, 1.155),
        "char_h_m": PLAQUE_CHAR_H_M,
        "window": (1535, 1665),
    },
    {
        "key": "layer5_foam",
        "layer_key": "trauma_foam",
        "text": "5. TRAUMA FOAM",
        "stagger": "top",
        "pin_world": (30.128, 0.000, 1.460),
        "plaque_world": (30.118, PLAQUE_Y_WORLD, 1.545),
        "char_h_m": PLAQUE_CHAR_H_M,
        "window": (1665, 1765),
    },
    {
        "key": "layer6_mesh",
        "layer_key": "spacer_mesh_3d",
        "text": "6. 3D SPACER MESH",
        "stagger": "bottom",
        "pin_world": (30.148, 0.000, 1.240),
        "plaque_world": (30.132, PLAQUE_Y_WORLD, 1.165),
        "char_h_m": PLAQUE_CHAR_H_M,
        "window": (1765, 1860),
    },
)

STAGE2_KEVLAR_MAX_CONE_M = 0.056
STAGE2_UHMWPE_MAX_BULGE_M = 0.018
STAGE2_STRESS_WAVE_MAX_R_M = 0.135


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
    if ff <= 270.0:
        return 1
    if ff <= 570.0:
        return 2
    if ff <= 810.0:
        return 3
    if ff <= 1110.0:
        return 4
    if ff <= 1530.0:
        return 5
    if ff <= 1860.0:
        return 6
    return 7


def stage_id_at(f: float) -> int:
    """Return active spatial stage index (`1` = Proving Range, `2` = 6-Layer Cutaway)."""
    b = beat_id_at(f)
    return 2 if b in (4, 5, 6) else 1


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


# ── Stage 1 Kinematics (Beats 1, 2, 3, 7): Glock, Tracked Bullet, SWAT Operator ──
def glock_trigger_pull_at(f: float) -> float:
    """Crisp safe-action Glock trigger squeeze `0.0 -> 1.0` across `f=46..68`, releasing cleanly after firing."""
    ff = float(f)
    if ff <= EV["trigger_squeeze"]:
        return 0.0
    if ff <= EV["gun_fire"]:
        return smootherstep((ff - EV["trigger_squeeze"]) / float(EV["gun_fire"] - EV["trigger_squeeze"]))
    return 1.0 - smoothstep((ff - EV["gun_fire"]) / 18.0)


def glock_slide_travel_m_at(f: float) -> float:
    """
    Glock 19 Gen 5 slide rearward travel (-X) in meters:
      - Press-check at `f=20..38`: crisp 0.011 m chamber peek & snap forward
      - Recoil blowback at `f=68..88`: punchy full 0.036 m blowback & battery return
    """
    ff = float(f)
    pc_dt = ff - EV["slide_press_check"]
    if 0.0 < pc_dt < 18.0:
        if pc_dt < 7.0:
            return 0.011 * smoothstep(pc_dt / 7.0)
        return 0.011 * (1.0 - smoothstep((pc_dt - 7.0) / 11.0))

    dt = ff - EV["gun_fire"]
    if dt <= 0.0 or dt >= 20.0:
        return 0.0
    if dt < 4.5:
        return 0.036 * smoothstep(dt / 4.5)
    return 0.036 * (1.0 - smoothstep((dt - 4.5) / 15.5))


def glock_recoil_offset_at(f: float) -> tuple[float, float, float]:
    """Return `(dx_m, dy_m, pitch_deg)` for punchy Glock 19 muzzle flip after `gun_fire` (`f=68`)."""
    ff = float(f)
    dt = ff - EV["gun_fire"]
    if dt < 0.0 or dt > 30.0:
        return (0.0, 0.0, 0.0)
    env = math.exp(-dt / 8.5) * math.sin(min(1.0, dt / 3.0) * math.pi * 0.5)
    fade = 1.0 - smoothstep((dt - 24.0) / 6.0) if dt > 24.0 else 1.0
    e = env * fade
    return (-0.025 * e, 0.0, 15.5 * e)


def _stage1_flight_z_for_x(x: float) -> float:
    """Linear ballistic Z line from `MUZZLE_WORLD` (`-0.97, 1.38`) to `OPERATOR_CHEST_WORLD` (`+1.23, 1.35`)."""
    u = clamp((x - MUZZLE_WORLD[0]) / float(OPERATOR_CHEST_WORLD[0] - MUZZLE_WORLD[0]))
    return lerp(MUZZLE_WORLD[2], OPERATOR_CHEST_WORLD[2], u)


def bullet_9mm_stage1_world_at(f: float) -> tuple[float, float, float]:
    """
    Stage 1 bullet world `(x, y, z)` along the 2.20 m proving-range runway:
      - `f <= 68`: inside barrel at `MUZZLE_WORLD` (`-0.97, 0.0, 1.38`)
      - `f = 68..270` (Beat 1): dramatic slow-mo barrel exit (`-0.97 -> -0.78 m`)
      - `f = 270..570` (Beat 2): 5-second unbroken slow-mo tracking flight (`-0.78 -> +1.14 m`)
      - `f = 570..600` (Beat 3): final 90 mm approach (`+1.14 -> +1.23 m`), slamming chest at `f=600`
      - `f >= 600` (Beat 3): lodged in vest recoiling with `operator_recoil_m_at(f)`
    """
    ff = float(f)
    if ff <= EV["gun_fire"]:
        return MUZZLE_WORLD
    if ff <= 270.0:
        t = clamp((ff - EV["gun_fire"]) / float(270 - EV["gun_fire"]))
        # Crisp muzzle punch clearing fireball quickly, then hypnotic slow-mo glide to -0.78 m
        t_shaped = 0.68 * t + 0.32 * (1.0 - (1.0 - t) ** 2.2)
        x = lerp(MUZZLE_WORLD[0], -0.78, t_shaped)
        return (x, 0.0, _stage1_flight_z_for_x(x))
    if ff <= 570.0:
        t = clamp((ff - 270.0) / 300.0)
        t_shaped = 0.94 * t + 0.06 * smoothstep(t)
        x = lerp(-0.78, 1.14, t_shaped)
        return (x, 0.0, _stage1_flight_z_for_x(x))
    if ff < EV["vest_hit_9mm"]:
        t = clamp((ff - 570.0) / float(EV["vest_hit_9mm"] - 570))
        x = lerp(1.14, OPERATOR_CHEST_WORLD[0], t)
        return (x, 0.0, _stage1_flight_z_for_x(x))
    if ff <= 810.0:
        rx = operator_recoil_m_at(ff)
        return (OPERATOR_CHEST_WORLD[0] + rx, OPERATOR_CHEST_WORLD[1], OPERATOR_CHEST_WORLD[2])
    return beat7_plucked_bullet_world_at(ff)


# Clean alias matching caliber-neutral naming
bullet_stage1_world_at = bullet_9mm_stage1_world_at


def operator_recoil_m_at(f: float) -> float:
    """
    SWAT Operator torso stagger (+X) in meters following chest hit (`f=600`):
      - `0.000 -> 0.072 m` peak at `EV["operator_recoil_peak"]=624`
      - settles smoothly to `0.024 m` by `f=695`, holding steady through Beat 3 end (`f=810`)
      - `0.0` in Beat 7 (standing tall & composed)
    """
    ff = float(f)
    if ff < EV["vest_hit_9mm"] or ff > 810.0:
        return 0.0
    dt = ff - EV["vest_hit_9mm"]
    peak_dt = float(EV["operator_recoil_peak"] - EV["vest_hit_9mm"])  # 24 frames
    if dt <= peak_dt:
        return 0.072 * smootherstep(dt / peak_dt)
    return 0.072 - 0.048 * smoothstep((dt - peak_dt) / 70.0)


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


def beat7_plucked_bullet_world_at(f: float) -> tuple[float, float, float]:
    """
    Deterministic world `(x, y, z)` of the flattened mushroomed bullet in Beat 7 (`f=1861..2100`):
      - `f=1861..1925`: lodged visibly in the smoking chest vest `(1.222, 0.000, 1.350)`
      - `f=1925..1972`: pinched by SWAT Operator's right gloved hand and lifted cleanly into
        camera view `(1.060, -0.150, 1.445)` as he smirks into the lens!
      - `f=1972..2045`: flicked playfully away toward `-Y/+Z/-X` along a crisp parabolic arc
        clearing off-screen before the Beat 7B whip-pan (`f=2045`).
    """
    ff = float(f)
    chest_pt = (OPERATOR_CHEST_WORLD[0] - 0.008, 0.000, OPERATOR_CHEST_WORLD[2])
    pinch_pt = (1.060, -0.150, 1.445)
    if ff <= EV["funny_pluck_bullet"]:
        return chest_pt
    if ff <= EV["funny_flick_away"]:
        t = smootherstep((ff - EV["funny_pluck_bullet"]) / float(EV["funny_flick_away"] - EV["funny_pluck_bullet"]))
        # Subtle outward pull arc so fingers clearly extract the bullet forward before lifting it up
        p = v_lerp(chest_pt, pinch_pt, t)
        lift_arc = 0.018 * math.sin(t * math.pi)
        return (p[0] - 0.015 * math.sin(t * math.pi), p[1], p[2] + lift_arc)
    dt_s = max(0.0, (ff - EV["funny_flick_away"]) / float(FPS))
    return (
        pinch_pt[0] - 0.52 * dt_s,
        pinch_pt[1] - 0.78 * dt_s,
        pinch_pt[2] + 0.92 * dt_s - 0.5 * 4.4 * (dt_s * dt_s),
    )


# ── Stage 2 Kinematics (Beats 4, 5, 6 — f=811..1860): Continuous 6-Layer Cutaway ──
def stage2_bullet_x_at(f: float) -> float:
    """
    Continuous unbroken Stage 2 bullet nose world X (`STAGE2_ORIGIN[0] = 30.000`):
      - `f=811..885`:   incoming approach (`29.945 -> 30.000`) to Layer 1 Cordura
      - `f=885..1010`:  rips Layer 1 Cordura & glides to Layer 2 TPU (`30.000 -> 30.022`)
      - `f=1010..1140`: pierces Layer 2 TPU & races to Layer 3 30-Ply Kevlar (`30.022 -> 30.044`)
      - `f=1140..1575`: caught inside stretching golden Kevlar cone (`30.044 -> 30.100`)
      - `f=1575..1860`: STOPS DEAD against Layer 4 UHMWPE backer (`30.100 m`, zero penetration!)
    """
    ff = float(f)
    sx = STAGE2_ORIGIN[0]  # 30.000
    x1 = SIX_LAYERS["cordura_1000d"]["world_x"]    # 30.000
    x2 = SIX_LAYERS["ripstop_tpu"]["world_x"]      # 30.022
    x3 = SIX_LAYERS["kevlar_30ply"]["world_x"]     # 30.044
    x_stop = x3 + STAGE2_KEVLAR_MAX_CONE_M         # 30.100 (right against UHMWPE front 30.106!)

    if ff <= EV["layer1_cordura_rip"]:
        t = clamp((ff - 811.0) / float(EV["layer1_cordura_rip"] - 811))
        return lerp(sx - 0.055, x1, t)
    if ff <= EV["layer2_tpu_pierce"]:
        t = clamp((ff - EV["layer1_cordura_rip"]) / float(EV["layer2_tpu_pierce"] - EV["layer1_cordura_rip"]))
        return lerp(x1, x2, 0.88 * t + 0.12 * smoothstep(t))
    if ff <= EV["layer3_kevlar_hit"]:
        t = clamp((ff - EV["layer2_tpu_pierce"]) / float(EV["layer3_kevlar_hit"] - EV["layer2_tpu_pierce"]))
        return lerp(x2, x3, 0.90 * t + 0.10 * smoothstep(t))
    if ff <= EV["layer4_uhmwpe_stop"]:
        t = clamp((ff - EV["layer3_kevlar_hit"]) / float(EV["layer4_uhmwpe_stop"] - EV["layer3_kevlar_hit"]))
        # Strong progressive deceleration as 30-ply golden Kevlar net absorbs kinetic energy
        t_decel = 1.0 - (1.0 - t) ** 2.35
        return lerp(x3, x_stop, t_decel)
    # Dead stop against Layer 4 UHMWPE backer with tiny elastic settle (+0.002 m press -> 0.0)
    dt = ff - EV["layer4_uhmwpe_stop"]
    press = 0.0025 * math.sin(min(1.0, dt / 60.0) * math.pi) * math.exp(-dt / 120.0)
    return x_stop + press


def stage2_bullet_spin_rate_at(f: float) -> float:
    """
    Normalized bullet spin rate `1.0 -> 0.0`:
      - Full rifling spin (`1.0`) through Layers 1 & 2 (`f <= 1140`)
      - Smoothly killed to `0.0` by 30-ply Kevlar fiber friction across `f=1140..1470`
    """
    ff = float(f)
    if ff <= EV["layer3_kevlar_hit"]:
        return 1.0
    if ff >= EV["bullet_mushroom_peak"]:
        return 0.0
    u = (ff - EV["layer3_kevlar_hit"]) / float(EV["bullet_mushroom_peak"] - EV["layer3_kevlar_hit"])
    return (1.0 - u) * (1.0 - u)


def stage2_bullet_spin_rad_at(f: float) -> float:
    """
    Exact analytical cumulative bullet spin angle (radians) in Stage 2:
    monotonically increasing, smoothly decelerating to a dead halt at `f=1470` (zero spin reversal!).
    """
    ff = max(811.0, float(f))
    omega_per_frame = (2.0 * math.pi * 1.65) / float(FPS)  # 1.65 slow-mo rev/s
    f_hit = float(EV["layer3_kevlar_hit"])
    f_stop = float(EV["bullet_mushroom_peak"])
    if ff <= f_hit:
        return omega_per_frame * (ff - 811.0)
    base_rad = omega_per_frame * (f_hit - 811.0)
    span = f_stop - f_hit
    u = clamp((ff - f_hit) / span)
    # Exact integral of (1 - s)^2 from 0..u is (1 - (1 - u)^3) / 3
    decel_rad = omega_per_frame * span * ((1.0 - (1.0 - u) ** 3) / 3.0)
    return base_rad + decel_rad


def stage2_mushroom_factor_at(f: float) -> float:
    """
    Progressive bullet nose mushrooming factor `0.0` (intact ogive) -> `1.0` (crushed flat pancake):
      - `0.0` through Layer 1 & Layer 2 (`f <= 1140`)
      - Crushes smoothly `0.0 -> 1.0` across `layer3_kevlar_hit` (`1140`) .. `bullet_mushroom_peak` (`1470`)
      - Holds `1.0` flat against UHMWPE backer (`f >= 1470`)
    """
    ff = float(f)
    if ff <= EV["layer3_kevlar_hit"]:
        return 0.0
    if ff >= EV["bullet_mushroom_peak"]:
        return 1.0
    t = (ff - EV["layer3_kevlar_hit"]) / float(EV["bullet_mushroom_peak"] - EV["layer3_kevlar_hit"])
    return smootherstep(t)


def stage2_layer1_tear_at(f: float) -> float:
    """Layer 1 (1000D Cordura) fabric tear opening `0.0 -> 1.0` across `f=885..935`."""
    return _range_smoother(float(EV["layer1_cordura_rip"]), float(EV["layer1_cordura_rip"]) + 50.0, float(f))


def stage2_layer2_pierce_at(f: float) -> float:
    """Layer 2 (Waterproof Ripstop TPU) puncture opening `0.0 -> 1.0` across `f=1010..1055`."""
    return _range_smoother(float(EV["layer2_tpu_pierce"]), float(EV["layer2_tpu_pierce"]) + 45.0, float(f))


def stage2_kevlar_cone_m_at(f: float) -> float:
    """
    Layer 3 (30-Ply Woven Golden Kevlar) catching spiderweb cone stretch (+X) in meters:
      - `0.000 -> 0.056 m` locked precisely to bullet penetration across `f=1140..1575`
      - Subtle damped elastic settle after `layer4_uhmwpe_stop` (`f=1575`)
    """
    ff = float(f)
    if ff <= EV["layer3_kevlar_hit"]:
        return 0.0
    x3 = SIX_LAYERS["kevlar_30ply"]["world_x"]
    if ff <= EV["layer4_uhmwpe_stop"]:
        return clamp(stage2_bullet_x_at(ff) - x3, 0.0, STAGE2_KEVLAR_MAX_CONE_M)
    dt = ff - EV["layer4_uhmwpe_stop"]
    ripple = 0.0020 * math.sin(dt * 0.14) * math.exp(-dt / 85.0)
    return STAGE2_KEVLAR_MAX_CONE_M + ripple


def stage2_stress_wave_radius_m_at(f: float) -> float:
    """
    Golden radial tension wave racing outward across the 250+ woven Kevlar threads (`0.000 -> 0.135 m`):
      - Ignites at `layer3_kevlar_hit` (`f=1140`), engulfs full weave by `stress_wave_peak` (`f=1350`)
      - Gentle resonant energy shimmer thereafter (`f > 1350`)
    """
    ff = float(f)
    if ff <= EV["layer3_kevlar_hit"]:
        return 0.0
    if ff >= EV["stress_wave_peak"]:
        dt = ff - EV["stress_wave_peak"]
        return STAGE2_STRESS_WAVE_MAX_R_M + 0.004 * math.sin(dt * 0.10)
    t = (ff - EV["layer3_kevlar_hit"]) / float(EV["stress_wave_peak"] - EV["layer3_kevlar_hit"])
    return STAGE2_STRESS_WAVE_MAX_R_M * (0.45 * math.sqrt(clamp(t)) + 0.55 * smoothstep(t))


def stage2_backer_bulge_m_at(f: float) -> float:
    """
    Layer 4 (UHMWPE Backer) backface catch bulge (+X) in meters (`0.000 -> 0.018 m`):
      - Begins rising as the mushroomed slug transfers load (`f=1540..1575`)
      - Peaks at `0.018 m` at `layer5_foam_cushion_peak` (`f=1710`)
      - Gently relaxes to `0.014 m` as energy disperses safely across foam & 3D mesh (`f=1710..1860`)
    """
    ff = float(f)
    if ff <= 1540.0:
        return 0.0
    if ff <= EV["layer5_foam_cushion_peak"]:
        t = (ff - 1540.0) / float(EV["layer5_foam_cushion_peak"] - 1540)
        return STAGE2_UHMWPE_MAX_BULGE_M * smootherstep(t)
    dt = (ff - EV["layer5_foam_cushion_peak"]) / float(1860 - EV["layer5_foam_cushion_peak"])
    return lerp(STAGE2_UHMWPE_MAX_BULGE_M, 0.014, smoothstep(dt))


def stage2_foam_compress_at(f: float) -> float:
    """Layer 5 (EVA Anti-Trauma Foam) compression ratio `0.0..1.0`, peaking cleanly at `f=1710`."""
    ff = float(f)
    if ff <= EV["layer4_uhmwpe_stop"]:
        return 0.0
    if ff <= EV["layer5_foam_cushion_peak"]:
        return smootherstep((ff - EV["layer4_uhmwpe_stop"]) / float(EV["layer5_foam_cushion_peak"] - EV["layer4_uhmwpe_stop"]))
    return lerp(1.0, 0.35, smoothstep((ff - EV["layer5_foam_cushion_peak"]) / float(1860 - EV["layer5_foam_cushion_peak"])))


def stage2_mesh_disperse_at(f: float) -> float:
    """Layer 6 (3D Hex Spacer Mesh) safe wide-area dispersion wave `0.0..1.0`, peaking at `f=1790`."""
    ff = float(f)
    if ff <= 1640.0:
        return 0.0
    if ff <= EV["layer6_mesh_disperse"]:
        return smootherstep((ff - 1640.0) / float(EV["layer6_mesh_disperse"] - 1640))
    return lerp(1.0, 0.40, smoothstep((ff - EV["layer6_mesh_disperse"]) / float(1860 - EV["layer6_mesh_disperse"])))


def stage2_layer_highlight_at(f: float) -> dict[str, float]:
    """Return subtle in-world edge-highlight intensity `0.0..1.0` for each of the 6 layers across Beats 4–6."""
    ff = float(f)
    out: dict[str, float] = {}
    for key in LAYER_ORDER:
        f0, f1 = SIX_LAYERS[key]["highlight_window"]
        if ff <= f0 or ff >= f1:
            out[key] = 0.0
        else:
            # Smooth 12-frame fade-in and fade-out plateau
            fade_in = _range_smooth(float(f0), float(f0) + 14.0, ff)
            fade_out = 1.0 - _range_smooth(float(f1) - 14.0, float(f1), ff)
            out[key] = clamp(min(fade_in, fade_out))
    return out


def stage2_plaque_alpha_at(key: str, f: float) -> float:
    """Return smooth visibility/alpha `0.0..1.0` for Stage 2 3D obsidian plaque `key` at frame `f`."""
    ff = float(f)
    for spec in LAYER_PLAQUES:
        if spec["key"] == key:
            f0, f1 = spec["window"]
            if ff < f0 or ff > f1:
                return 0.0
            fade_in = _range_smooth(float(f0), float(f0) + 10.0, ff)
            fade_out = 1.0 - _range_smooth(float(f1) - 10.0, float(f1), ff)
            return clamp(min(fade_in, fade_out))
    return 0.0


def stage2_plaque_dims_m(spec: dict[str, Any]) -> tuple[float, float]:
    """Return physical `(plaque_width_m, plaque_height_m)` for a 3D obsidian layer plaque."""
    ch = float(spec["char_h_m"])
    text = str(spec["text"])
    text_w = ch * (len(text) * 0.62 + 0.55)
    return (text_w + ch * 1.15, ch * 2.05)


# ── Deterministic Camera Choreography & 9:16 Projection SSOT ──
# Frame-1 Exact Starting Pose (reused identically at f=2100 for 0.000 mm seamless YouTube Shorts loop!)
FRAME1_CAM: tuple[float, float, float] = (-0.70, -0.94, 1.400)
FRAME1_TGT: tuple[float, float, float] = (-1.04, 0.00, 1.365)
FRAME1_LENS_MM: float = 80.0
FRAME1_FSTOP: float = 1.9
FRAME1_ROLL_DEG: float = -1.5

# Spring-damped impulse shakes strictly bounded inside each shot (zero bleed across cuts or loop endpoints!)
_IMPULSE_SHAKES: tuple[tuple[str, float, float, float, float, float, float, float], ...] = (
    ("gun_fire",           0.0095, 0.0030, 0.0075, 0.22, 2.35, 2.90, 26.0),  # f=68..94 (<< cut 270)
    ("vest_hit_9mm",       0.0155, 0.0055, 0.0125, 0.16, 1.95, 2.45, 38.0),  # f=600..638 (<< cut 810)
    ("layer3_kevlar_hit",  0.0060, 0.0020, 0.0048, 0.18, 2.10, 2.65, 30.0),  # f=1140..1170
    ("layer4_uhmwpe_stop", 0.0045, 0.0015, 0.0036, 0.22, 2.00, 2.55, 22.0),  # f=1575..1597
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
    Return `(pos, target, lens_mm, fstop, roll_deg, focus_dist)` for frame `f` (`1..2100`).
    Enforces:
      - Strict 180-degree action axis (`cam_y < -0.35 m` facing `+Y` across ALL 2100 frames)
      - Exact loop lock: `camera_pose_at(2100) == camera_pose_at(1)` (`< 1e-6` error!)
      - Constant hard-cut boundaries strictly matching `PRE_CUT_FRAMES = {270, 570, 810, 1860}`
      - Beats 4–6 (`f=811..1860`): ONE continuous unbroken glide at `f/8.0` so all 6 layers +
        all 6 staggered 3D obsidian plaques stay 100% razor-sharp!
    """
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    roll_deg = 0.0
    focus_pt: tuple[float, float, float] | None = None

    if ff <= 270.0:
        # Beat 1 (1..270): Macro Glock 19 Gen 5 -> press-check -> fiery blast -> slow-mo bullet exit
        if ff <= 68.0:
            t = _range_smooth(1.0, 68.0, ff)
            pos = v_lerp(FRAME1_CAM, (-0.66, -0.92, 1.400), t)
            tgt = v_lerp(FRAME1_TGT, (-1.01, 0.00, 1.370), t)
            lens_mm = lerp(FRAME1_LENS_MM, 78.0, t)
            fstop = lerp(FRAME1_FSTOP, 1.95, t)
            roll_deg = lerp(FRAME1_ROLL_DEG, -0.8, t)
            focus_pt = v_lerp(EJECTION_PORT_WORLD, MUZZLE_WORLD, t * 0.75)
        else:
            t = _range_smoother(68.0, 270.0, ff)
            pos = v_lerp((-0.66, -0.92, 1.400), (-0.54, -0.96, 1.395), t)
            tgt = v_lerp((-1.01, 0.00, 1.370), (-0.85, 0.00, 1.376), t)
            lens_mm = lerp(78.0, 74.0, t)
            fstop = lerp(1.95, 2.0, t)
            roll_deg = lerp(-0.8, -0.2, t)
            b_pos = bullet_9mm_stage1_world_at(ff)
            focus_pt = v_lerp(MUZZLE_WORLD, b_pos, smoothstep(t))

    elif ff <= 570.0:
        # Beat 2 (271..570): 5-Second UNBROKEN Ultra Slow-Mo Bullet Tracking (-0.78 -> +1.14 m)
        t = clamp((ff - 271.0) / 299.0)
        ts = smoothstep(t)
        b_pos = bullet_9mm_stage1_world_at(ff)
        cam_y = lerp(-0.58, -0.72, ts)
        cam_x = b_pos[0] + lerp(-0.06, -0.10, ts)
        cam_z = lerp(1.378, 1.372, ts)
        # Look slightly ahead (+X) of bullet so bullet sits at NDC X ≈ -0.14..+0.04 while SWAT vest looms on right!
        tgt_x = b_pos[0] + lerp(0.011, -0.005, ts)
        tgt_z = b_pos[2] - 0.004
        pos = (cam_x, cam_y, cam_z)
        tgt = (tgt_x, 0.00, tgt_z)
        lens_mm = lerp(72.0, 56.0, ts)
        fstop = 2.0
        roll_deg = lerp(-1.8, -0.4, ts)
        focus_pt = b_pos

    elif ff <= 810.0:
        # Beat 3 (571..810): Front-3/4 SWAT Chest Impact (f=600) + Recoil (f=624) + Push toward Smoking Vest
        rx = operator_recoil_m_at(ff)
        if ff <= 660.0:
            t = _range_smooth(571.0, 660.0, ff)
            pos = v_lerp((0.72, -1.72, 1.46), (0.76, -1.62, 1.45), t)
            tgt = (lerp(1.22, 1.25, t) + rx * 0.45, 0.00, lerp(1.43, 1.42, t))
            lens_mm = lerp(46.0, 48.0, t)
            fstop = 2.0
            roll_deg = 0.0
        else:
            t = _range_smoother(660.0, 810.0, ff)
            pos = v_lerp((0.76, -1.62, 1.45), (0.84, -1.42, 1.43), t)
            tgt = (lerp(1.25, 1.24, t) + rx * 0.45, 0.00, lerp(1.42, 1.41, t))
            lens_mm = lerp(48.0, 51.0, t)
            fstop = 2.0
            roll_deg = 0.0
        focus_pt = operator_chest_world_at(ff)

    elif ff <= 1860.0:
        # Beats 4, 5, 6 (811..1860): ONE CONTINUOUS UNBROKEN 17.5s 6-Layer Cutaway Glide (`f/8.0`)!
        # Smoothly tracks the bullet & active layers left-to-right from Layer 1 (30.000) to Layer 6 (30.148),
        # framing ALL 6 staggered 3D obsidian plaques cleanly inside |NDC X| <= 0.84, -0.44 <= NDC Y <= +0.74!
        t_all = clamp((ff - 811.0) / float(1860 - 811))
        # Piecewise-smooth X tracking synced to the active layer windows without ANY discontinuity!
        if ff <= 1110.0:
            # Beat 4 (Layers 1 & 2): X glides 29.992 -> 30.036
            u = _range_smoother(811.0, 1110.0, ff)
            track_x = lerp(29.992, 30.036, u)
        elif ff <= 1530.0:
            # Beat 5 (Layer 3 Kevlar Web Climax): X glides 30.036 -> 30.088
            u = _range_smoother(1110.0, 1530.0, ff)
            track_x = lerp(30.036, 30.088, u)
        else:
            # Beat 6 (Layers 4, 5, 6 Backer + Foam + 3D Mesh): X glides 30.088 -> 30.132
            u = _range_smoother(1530.0, 1860.0, ff)
            track_x = lerp(30.088, 30.132, u)

        # Gentle pull-back & focal glide so all active layers & top/bottom plaques stay razor-sharp
        cam_y = lerp(-1.06, -1.14, smoothstep(t_all))
        cam_x = track_x - lerp(0.035, 0.015, smoothstep(t_all))
        cam_z = lerp(1.318, 1.312, smoothstep(t_all))
        pos = (cam_x, cam_y, cam_z)
        tgt = (track_x, 0.00, 1.308)
        lens_mm = lerp(47.5, 45.5, smoothstep(t_all))
        fstop = 8.0
        roll_deg = 0.0
        # Focal plane locked cleanly on cutaway/plaque plane (Y = -0.01 m) -> plaques at Y=-0.02 & layers at Y=0 within ±0.01 m!
        focus_pt = (track_x, -0.010, STAGE2_ORIGIN[2])

    elif ff <= 2045.0:
        # Beat 7A (1861..2045): Stage 1 Funny SWAT Survivor (look down -> pluck -> smirk-flick -> shoulder brush)
        # Front-3/4 wide enough (39..41 mm) to frame face + chest + plucked bullet + left shoulder strictly above -0.52!
        t = _range_smoother(1861.0, 2045.0, ff)
        pos = v_lerp((0.58, -1.78, 1.46), (0.56, -1.74, 1.46), t)
        tgt = v_lerp((1.22, -0.06, 1.43), (1.20, -0.08, 1.44), t)
        lens_mm = lerp(39.0, 41.0, t)
        fstop = 2.0
        roll_deg = 0.0
        focus_pt = v_lerp(OPERATOR_EYES_WORLD, OPERATOR_CHEST_WORLD, 0.45)

    else:
        # Beat 7B (2045..2100): Crisp Rapid Whip-Pan Lock back to exact Frame-1 Glock Macro (f=2100 == f=1!)
        t = _range_smoother(2045.0, 2100.0, ff)
        pos = v_lerp((0.56, -1.74, 1.46), FRAME1_CAM, t)
        tgt = v_lerp((1.20, -0.08, 1.44), FRAME1_TGT, t)
        lens_mm = lerp(41.0, FRAME1_LENS_MM, t)
        fstop = lerp(2.0, FRAME1_FSTOP, t)
        roll_deg = lerp(0.0, FRAME1_ROLL_DEG, t)
        focus_pt = v_lerp(
            v_lerp(OPERATOR_EYES_WORLD, OPERATOR_CHEST_WORLD, 0.45),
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
    matching Blender's `1080x1920` / `2160x3840` `sensor_fit='VERTICAL'` camera with `36.0 mm`
    long-edge sensor (`SENSOR_H_EFF_MM = 36.0`, `SENSOR_W_EFF_MM = 20.25`) and camera local Z roll.
    """
    fwd = v_norm(v_sub(cam_tgt, cam_pos))
    if v_len(fwd) <= 1e-9:
        return (0.0, 0.0, 0.0)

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


if __name__ == "__main__":
    import sys

    errors: list[str] = []

    def check(name: str, cond: bool, msg: str) -> None:
        status = "PASS" if cond else "FAIL"
        print(f"[{status}] {name}: {msg}")
        if not cond:
            errors.append(f"{name}: {msg}")

    # 1. Zero bpy & Timeline / EV bounds
    check("ZeroBpy", "bpy" not in sys.modules, f"bpy_in_modules={'bpy' in sys.modules}")
    ev_in_range = all(1 <= v <= TOTAL_FRAMES for v in EV.values())
    check("EV_Bounds", ev_in_range, f"count={len(EV)} range=[{min(EV.values())}..{max(EV.values())}]")
    bgm_ms = (EV["bgm_resume"] - EV["bgm_silence_start"]) * 1000.0 / FPS
    check("BGM_ClimaxMute", 250.0 <= bgm_ms <= 400.0, f"{EV['bgm_silence_start']}..{EV['bgm_resume']} = {bgm_ms:.1f} ms")

    # 2. Exact seamless loop f=2100 == f=1 (< 1e-6)
    p1, t1, l1, fs1, r1, fd1 = camera_pose_at(1, include_shake=True)
    pN, tN, lN, fsN, rN, fdN = camera_pose_at(TOTAL_FRAMES, include_shake=True)
    loop_err = max(
        v_len(v_sub(pN, p1)),
        v_len(v_sub(tN, t1)),
        abs(lN - l1),
        abs(fsN - fs1),
        abs(rN - r1),
        abs(fdN - fd1),
    )
    check("ExactLoopLock", loop_err < 1e-6, f"max_err={loop_err:.2e}")

    # 3. Strict 180-degree axis across ALL 2100 frames (cam_y < -0.35 m facing +Y)
    max_cam_y = -999.0
    worst_f = 1
    facing_ok = True
    for fi in range(1, TOTAL_FRAMES + 1):
        cp, ct, _l, _fs, _r, fd = camera_pose_at(fi, include_shake=True)
        if cp[1] > max_cam_y:
            max_cam_y = cp[1]
            worst_f = fi
        if cp[1] >= -0.35 or ct[1] <= cp[1] or fd <= 0.15:
            facing_ok = False
    check("Strict180Axis", facing_ok and max_cam_y < -0.35, f"max_cam_y={max_cam_y:+.3f}m at f={worst_f}")

    # 4. Beat 1: Glock 19 Gen 5 + exiting bullet NDC framing
    for fi in (1, 46, 68, 120, 260):
        cp, ct, l, fs, r, _fd = camera_pose_at(fi, include_shake=False)
        mx, my, md = project_world_to_ndc(MUZZLE_WORLD, cp, ct, l, r)
        bx, by, bd = project_world_to_ndc(bullet_9mm_stage1_world_at(fi), cp, ct, l, r)
        ok = md > 0.3 and bd > 0.3 and abs(bx) <= 0.85 and -0.45 <= by <= 0.65 and 1.8 <= fs <= 2.2
        check(f"Beat1_f{fi}", ok, f"muzzle=({mx:+.3f},{my:+.3f}) bullet=({bx:+.3f},{by:+.3f}) L={l:.1f}mm f/{fs:.2f}")

    # 5. Beat 2: 5-second slow-mo bullet tracking (NDC X ≈ -0.14..+0.05, NDC Y ≈ +0.02)
    b2_min_x, b2_max_x, b2_min_y, b2_max_y = 9.0, -9.0, 9.0, -9.0
    for fi in range(271, 571, 10):
        cp, ct, l, fs, r, _fd = camera_pose_at(fi, include_shake=False)
        bx, by, bd = project_world_to_ndc(bullet_9mm_stage1_world_at(fi), cp, ct, l, r)
        b2_min_x, b2_max_x = min(b2_min_x, bx), max(b2_max_x, bx)
        b2_min_y, b2_max_y = min(b2_min_y, by), max(b2_max_y, by)
    ok_b2 = -0.22 <= b2_min_x and b2_max_x <= 0.12 and -0.10 <= b2_min_y and b2_max_y <= 0.15
    check("Beat2_BulletTrack", ok_b2, f"ndc_x=[{b2_min_x:+.3f},{b2_max_x:+.3f}] ndc_y=[{b2_min_y:+.3f},{b2_max_y:+.3f}]")

    # 6. Beat 3: SWAT Operator Chest Impact & Recoil (crown <= 0.65 during impact, vest above -0.48)
    for fi in (580, 600, 624, 720, 800):
        cp, ct, l, fs, r, _fd = camera_pose_at(fi, include_shake=False)
        rx = operator_recoil_m_at(fi)
        ex, ey, _ = project_world_to_ndc(operator_eyes_world_at(fi), cp, ct, l, r)
        _, hy, _ = project_world_to_ndc((OPERATOR_POS[0] + rx * 0.85, 0.0, OPERATOR_HELMET_CROWN_Z), cp, ct, l, r)
        vx, vy, _ = project_world_to_ndc(operator_chest_world_at(fi), cp, ct, l, r)
        crown_lim = 0.65 if fi <= 660 else 0.88
        ok = abs(vx) <= 0.60 and -0.45 <= vy <= 0.45 and hy <= crown_lim
        check(f"Beat3_f{fi}", ok, f"eyes=({ex:+.3f},{ey:+.3f}) helm_y={hy:+.3f}(<={crown_lim}) vest=({vx:+.3f},{vy:+.3f})")

    # 7. Beats 4, 5, 6: Continuous Cutaway + Bullet + ALL 6 Staggered 3D Layer Plaques!
    for spec in LAYER_PLAQUES:
        f0, f1 = spec["window"]
        pw, ph = stage2_plaque_dims_m(spec)
        px_c, py_c, pz_c = spec["plaque_world"]
        worst_ax, worst_miny, worst_maxy, min_ch_ndc = 0.0, 9.0, -9.0, 9.0
        fstop_ok = True
        for fi in (f0, (f0 + f1) // 2, f1):
            cp, ct, l, fs, r, fd = camera_pose_at(fi, include_shake=False)
            if abs(fs - 8.0) > 1e-6:
                fstop_ok = False
            # Check focal plane proximity (within ±0.05 m)
            _, _, depth_p = project_world_to_ndc((px_c, py_c, pz_c), cp, ct, l, r)
            half_h_p = depth_p * (0.5 * SENSOR_H_EFF_MM / l)
            ch_ndc = float(spec["char_h_m"]) / half_h_p
            min_ch_ndc = min(min_ch_ndc, ch_ndc)
            for dx in (-0.5 * pw, 0.5 * pw):
                for dz in (-0.5 * ph, 0.5 * ph):
                    nx, ny, _d = project_world_to_ndc((px_c + dx, py_c, pz_c + dz), cp, ct, l, r)
                    worst_ax = max(worst_ax, abs(nx))
                    worst_miny = min(worst_miny, ny)
                    worst_maxy = max(worst_maxy, ny)
        ok_p = fstop_ok and worst_ax <= 0.84 and worst_miny >= -0.44 and worst_maxy <= 0.74 and min_ch_ndc >= 0.032
        check(
            f"Plaque_{spec['key']}",
            ok_p,
            f"f={f0}..{f1} |x|<={worst_ax:.3f} y=[{worst_miny:+.3f},{worst_maxy:+.3f}] char_h_ndc={min_ch_ndc:.4f}",
        )

    # Check Stage 2 bullet framing & spin monotonicity
    prev_rad = -1.0
    spin_mono = True
    b_stage2_ok = True
    for fi in range(811, 1861, 15):
        rad = stage2_bullet_spin_rad_at(fi)
        if rad < prev_rad - 1e-9:
            spin_mono = False
        prev_rad = rad
        cp, ct, l, fs, r, _fd = camera_pose_at(fi, include_shake=False)
        bx, by, bd = project_world_to_ndc((stage2_bullet_x_at(fi), 0.0, STAGE2_ORIGIN[2]), cp, ct, l, r)
        if bd <= 0.3 or abs(bx) > 0.65 or by < -0.35 or by > 0.45:
            b_stage2_ok = False
    check("Stage2_BulletAndSpin", spin_mono and b_stage2_ok, f"spin_mono={spin_mono} bullet_in_hero={b_stage2_ok}")

    # 8. Beat 7A: Funny SWAT Survivor framing (eyes, crown, chest, plucked bullet, left shoulder)
    for fi in (1880, 1925, 1965, 1985, 2020):
        cp, ct, l, fs, r, _fd = camera_pose_at(fi, include_shake=False)
        ex, ey, _ = project_world_to_ndc(operator_eyes_world_at(fi), cp, ct, l, r)
        _, hy, _ = project_world_to_ndc((OPERATOR_POS[0], 0.0, OPERATOR_HELMET_CROWN_Z), cp, ct, l, r)
        vx, vy, _ = project_world_to_ndc(operator_chest_world_at(fi), cp, ct, l, r)
        sx, sy, _ = project_world_to_ndc(OPERATOR_LEFT_SHOULDER_WORLD, cp, ct, l, r)
        px, py, pd = project_world_to_ndc(beat7_plucked_bullet_world_at(fi), cp, ct, l, r)
        ok = hy <= 0.65 and vy >= -0.45 and sy >= -0.45 and abs(sx) <= 0.80 and abs(ex) <= 0.80
        if fi <= 1985:
            ok = ok and pd > 0.3 and abs(px) <= 0.85 and -0.45 <= py <= 0.70
        check(
            f"Beat7A_f{fi}",
            ok,
            f"eyes=({ex:+.2f},{ey:+.2f}) helm={hy:+.2f} chest=({vx:+.2f},{vy:+.2f}) shldr=({sx:+.2f},{sy:+.2f}) bull=({px:+.2f},{py:+.2f})",
        )

    print(f"\nTOTAL: {len(errors)} failures")
    if errors:
        sys.exit(1)
