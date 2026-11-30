"""
airplane_contract.py — Pure-Python Single Source of Truth for Episode #17 (V14 Master Cinema)
"What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames, 30.0 s).

Zero Blender dependency so `verify_framing.py`, `labels_3d.py`, `cinema_camera.py`,
`plug_door_asset.py`, `passenger_character.py`, `cabin_env.py`, and all audio scripts
share exact world coordinates, plug-door geometry, inward-pull & outward-swing kinematics,
pressure-differential curves (8.2 PSI @ 35,000 ft -> 0.1 PSI @ 700 ft), 5-SUV scale formation,
lightning flashes, hurricane wind intensity, and Blender 5.x Slotted Action helpers.
"""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "airplane-door"
EPISODE_TITLE = "What Happens If You Pull an Airplane Exit Door Mid-Flight?"
AUDIO_VERSION = "v2_airplane_door_original_controversy"

FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / float(FPS)

# 6 Beat frame boundaries (inclusive)
BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 300),      # 0.0–5.0s: 35,000 ft storm hook — passenger yanks crimson handle, won't budge!
    "beat2": (301, 600),    # 5.0–10.0s: X-Ray cutaway reveals oversized wedge plug door + 12 titanium stops
    "beat3": (601, 900),    # 10.0–15.0s: 8.2 PSI = 20,000 lbs (5 translucent wireframe SUVs vs 150 lbs pull)
    "beat4": (901, 1200),   # 15.0–20.0s: Controversy re-hook — descent to 700 ft, 5 SUVs dissolve/vanish
    "beat5": (1201, 1530),  # 20.0–25.5s: 700 ft approach (0.1 PSI) — 180° handle snap, door pops open into 170 mph wind!
    "beat6": (1531, 1800),  # 25.5–30.0s: Exterior-to-cabin showcase + deployed slide + seamless loop back to 35,000 ft
}

# Frame-accurate physical & sonic event milestones (synced ±1f to master_audio.wav!)
EV: dict[str, int] = {
    "lightning_1": 18,            # 0.30s — Frame-1 storm flash outside oval porthole
    "handle_grab": 28,            # 0.47s — Both hands lock onto crimson handle
    "handle_yank_1": 66,          # 1.10s — First desperate tug (metallic clank, stops hold!)
    "lightning_2": 144,           # 2.40s — Second bright cobalt lightning flash
    "handle_yank_2": 212,         # 3.53s — Second full-weight yank (handle trembles, zero movement)
    "xray_sweep_start": 308,      # 5.13s — Fuselage dissolves into cyan Fresnel X-ray cutaway
    "pressure_surge": 612,        # 10.20s — 8.2 PSI amber-cyan pressure arrows flood against door
    "suv_lock_1": 672,            # 11.20s — Wireframe SUVs lock into formation (5-SUV hydraulic impact)
    "suv_lock_5": 756,            # 12.60s — All 5 SUVs pressing flat against exterior door
    "rehook_whoosh": 906,         # 15.10s — Controversy twist whip-dive down through clouds
    "suv_shatter": 996,           # 16.60s — Pressure equalizes -> 5 SUVs evaporate into cyan mist
    "outflow_hiss": 1110,         # 18.50s — Cabin pressure equalization hiss as jet nears 700 ft
    "bgm_silence_start": 1275,    # 21.25s — V14 Climax 350ms total BGM mute before door unseal!
    "handle_unlock_snap": 1284,   # 21.40s — Crimson handle snaps smoothly 180° upward!
    "door_pop_open": 1296,        # 21.60s — CLIMAX: 12 stops clear, door pops inward then blasts outward!
    "bgm_resume": 1297,           # 21.62s — Hurricane windstorm + soaring orchestral tension resumes
    "slide_deploy_pop": 1545,     # 25.75s — Emergency yellow slide pack visible in exterior showcase
    "loop_whip_start": 1765,      # 29.42s — Seamless loop transition cue
}

# ── Shared World Coordinate System (Commercial Narrow-Body Cabin: Airbus A321 / Boeing 737) ──
# Floor = Z=0.0, Fuselage Longitudinal Axis = Y (-aft .. +fwd), Door on Port Side at X = -1.68 m
CABIN_FLOOR_Z = 0.00
FUSELAGE_CENTER_X = 0.00
FUSELAGE_CENTER_Z = 1.15
FUSELAGE_RADIUS_IN = 1.84
FUSELAGE_RADIUS_OUT = 1.98
CABIN_CEILING_Z = 2.48
CABIN_AISLE_HALF_W = 0.28

# Hero Type-I Wedge Plug Door (Port/Left Side at X = -1.68 m, Y = 0.0 m)
DOOR_X_CLOSED = -1.68
DOOR_Y_CENTER = 0.00
DOOR_Z_BOTTOM = 0.04
DOOR_Z_TOP = 1.88
DOOR_Z_CENTER = 0.96
DOOR_WIDTH_OUTER = 0.82        # Flush outer fuselage opening width (Y = -0.41..+0.41)
DOOR_HEIGHT_OUTER = 1.84       # Flush outer fuselage opening height (Z = 0.04..1.88)
DOOR_WIDTH_INNER = 0.96        # Oversized inner wedge flange (+7 cm per side -> unmistakable cork/plug!)
DOOR_HEIGHT_INNER = 1.96       # Oversized inner wedge height (+6 cm top/bottom)
DOOR_THICKNESS = 0.14

# Articulated Hinge Post (forward edge of door frame, swings door outward into +Y/-X exterior)
DOOR_HINGE_WORLD = (-1.78, +0.46, DOOR_Z_CENTER)

# Interior Crimson Exit Handle (attached to interior face of door at X = -1.53 m when closed)
HANDLE_PIVOT_CLOSED = (-1.53, -0.08, 1.18)
HANDLE_BAR_LEN = 0.28
HANDLE_GRIP_CLOSED = (-1.52, +0.08, 1.18)   # Center of grip bar where both hands grab!
PORTHOLE_CENTER_CLOSED = (-1.62, 0.00, 1.48)
EXIT_SIGN_POS = (-1.42, 0.00, 2.04)

# ── 4K MPFB2 Passenger Character (Standing in Door Vestibule facing -X directly at the exit door!) ──
# MPFB2 yaw_deg = -90.0 rotates -Y (char forward) -> -X (straight at door!).
# Character Left (+X rest) -> -Y (aft); Character Right (-X rest) -> +Y (forward).
ACTOR_FLOOR_Z = 0.00
ACTOR_POS = (-0.96, +0.02, 0.00)
ACTOR_YAW_DEG = -90.0
ACTOR_HEIGHT_M = 1.78
ACTOR_EYES_WORLD = (-1.01, +0.02, 1.62)
ACTOR_CHEST_WORLD = (-0.98, +0.02, 1.32)
ACTOR_CROWN_WORLD = (-0.98, +0.02, 1.78)

# ── 5-SUV Exterior Scale Formation (Beat 3: 5 translucent wireframe SUVs = 20,000 lbs pressing door) ──
# Arranged in a dramatic tiered vertical/staggered wedge outside the fuselage (-X side),
# facing +X directly toward the exit door so camera from (-7.8, -4.2, 1.8) sees all 5 clearly!
SUV_FORMATIONS: tuple[tuple[float, float, float, float], ...] = (
    # (x, y, z, lock_frame)
    (-3.35, -0.05, 0.85, 672.0),   # Lead SUV #1 — nose pressing directly against door force field!
    (-4.55, -0.95, 1.45, 694.0),   # Upper-aft SUV #2
    (-4.55, +0.90, 1.45, 714.0),   # Upper-fwd SUV #3
    (-5.55, -0.55, 2.35, 735.0),   # High-aft SUV #4
    (-5.55, +0.55, 2.35, 756.0),   # High-fwd SUV #5
)

# ── V14 Action-First Plaque Discipline ──
# Beats 1 (Hook), 4 (Controversy Twist), 5B (Climax Door Pop), and 6 (Finale) are 100% PLAQUE-FREE!
# Exactly 3 concise obsidian plaques strictly on dedicated f/7.5+ explanatory beats.
LABELS: tuple[tuple[str, str, tuple[int, int]], ...] = (
    ("plug_door", "WEDGE PLUG DOOR", (340, 565)),
    ("pressure_lock", "20,000 LBS  =  5 SUVs", (635, 875)),
    ("low_alt_unlock", "700 FT  \u2022  0.1 PSI", (1215, 1280)),
)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def iter_action_fcurves(action: Any):
    """Blender 5.x Slotted Action + legacy Action F-Curve iterator (AGENTS.md Section 7)."""
    if action is None:
        return
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            for fc in action.fcurves:
                yield fc
            return
        except Exception:
            pass
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", ()):
                for cb in getattr(strip, "channelbags", ()):
                    for fc in getattr(cb, "fcurves", ()):
                        yield fc


# ── Deterministic Physics & Animation Curves ──

def altitude_ft_at(f: float) -> float:
    """35,000 ft cruise (Beats 1–3) -> steep descent through clouds (Beat 4) -> 700 ft approach (Beats 5–6)."""
    if f <= 900.0:
        return 35000.0
    if f <= 1200.0:
        u = smootherstep(900.0, 1200.0, f)
        return lerp(35000.0, 700.0, u)
    if f <= 1765.0:
        return lerp(700.0, 420.0, smootherstep(1200.0, 1765.0, f))
    return 420.0


def pressure_diff_psi_at(f: float) -> float:
    """Cabin pressure differential: 8.2 PSI at 35,000 ft -> drops cleanly to 0.1 PSI at 700 ft."""
    if f <= 900.0:
        return 8.2
    if f <= 1200.0:
        u = smootherstep(900.0, 1185.0, f)
        return lerp(8.2, 0.1, u)
    return 0.1


def fuselage_xray_at(f: float) -> float:
    """Translucent cyan Fresnel cutaway intensity for the fuselage wall & door frame."""
    if f < 301.0:
        return 0.0
    if f <= 355.0:
        return smootherstep(301.0, 355.0, f) * 0.92
    if f <= 900.0:
        return 0.92
    if f <= 1020.0:
        return lerp(0.92, 0.0, smootherstep(915.0, 1020.0, f))
    return 0.0


def pressure_arrows_alpha_at(f: float) -> float:
    """Glowing 8.2 PSI force vectors visible in Beat 2B–Beat 4A, dissolving as pressure equalizes."""
    if f < 460.0:
        return 0.0
    if f <= 540.0:
        return smootherstep(460.0, 540.0, f) * 0.45
    if f <= 640.0:
        return lerp(0.45, 1.0, smootherstep(595.0, 640.0, f))
    if f <= 940.0:
        return 1.0
    if f <= 1060.0:
        return lerp(1.0, 0.0, smootherstep(940.0, 1060.0, f))
    return 0.0


def suv_visibility_at(f: float, suv_idx: int) -> float:
    """Individual visibility / shatter opacity of each of the 5 wireframe SUVs (Beats 3–4)."""
    if f < 650.0 or f > 1085.0:
        return 0.0
    lock_f = SUV_FORMATIONS[suv_idx][3]
    in_u = smootherstep(lock_f - 28.0, lock_f, f)
    out_u = 1.0 - smootherstep(975.0 + suv_idx * 14.0, 1030.0 + suv_idx * 12.0, f)
    return clamp(in_u * out_u, 0.0, 1.0)


def handle_rot_deg_at(f: float) -> float:
    """
    Crimson exit handle rotation (degrees upward around X-axis pivot):
      - Beat 1: Straining twitches (0° -> 15° -> 4° -> 18° -> 3°) — physically jammed by 20,000 lbs!
      - Beat 2–4: Locked flat at 0° (slight quiver during Beat 3 pull comparison).
      - Beat 5 (`f=1260..1290`): Smooth decisive 180° upward unlock rotation!
      - Beat 5B–6: Remains fully unlocked at 180°.
    """
    if f < 45.0:
        return 0.0
    if f <= 135.0:
        # First desperate pull peak at f=66..95 with trembling vibration
        u = math.sin(math.pi * clamp((f - 45.0) / 90.0, 0.0, 1.0))
        vib = 1.8 * math.sin(f * 1.45) * u
        return max(0.0, 14.5 * u + vib)
    if f <= 195.0:
        return 2.5 * math.sin(math.pi * clamp((f - 135.0) / 60.0, 0.0, 1.0))
    if f <= 290.0:
        # Second massive full-body yank peak at f=212..255
        u = math.sin(math.pi * clamp((f - 195.0) / 95.0, 0.0, 1.0))
        vib = 2.4 * math.sin(f * 1.75) * u
        return max(0.0, 18.0 * u + vib)
    if f <= 1252.0:
        # Beat 3 slight tension quiver while demonstrating 150 lbs vs 20,000 lbs
        if 720.0 <= f <= 850.0:
            u = math.sin(math.pi * clamp((f - 720.0) / 130.0, 0.0, 1.0))
            return 8.5 * u + 1.2 * math.sin(f * 1.6) * u
        return 0.0
    if f <= 1292.0:
        # Beat 5: Clean 180° unlock snap at 700 ft!
        return 180.0 * smootherstep(1252.0, 1292.0, f)
    return 180.0


def door_inward_m_at(f: float) -> float:
    """
    Plug-door inward pull distance (+X into cabin, meters) before clearing the 12 stops:
      - Beats 1–4: 0.000m (wedged rock-solid; microscopic 2mm rattle on Beat 1 yanks).
      - Beat 5 (`f=1292..1318`): Pulls smoothly +0.145 m INWARD to clear wedge bevel & 12 stops!
      - Beat 5B–6 (`f=1318..1410`): Retracts back to 0 as articulated hinge arm swings door outward!
    """
    if f <= 300.0:
        # Microscopic 2mm vibration under desperate yanks
        if 60.0 <= f <= 115.0 or 208.0 <= f <= 265.0:
            return 0.0025 * abs(math.sin(f * 1.55))
        return 0.0
    if f < 1292.0:
        return 0.0
    if f <= 1320.0:
        return 0.145 * smootherstep(1292.0, 1320.0, f)
    if f <= 1375.0:
        return lerp(0.145, 0.0, smootherstep(1320.0, 1375.0, f))
    return 0.0


def door_swing_deg_at(f: float) -> float:
    """
    Outward swing angle (degrees around vertical hinge post at DOOR_HINGE_WORLD) after clearing stops:
      - f <= 1318: 0.0° (closed / pulling inward).
      - f = 1318..1365: 0.08x cinematic slow-mo unseal pop (0° -> 26°).
      - f = 1365..1440: Snaps back to 1.0x speed blasting fully open to 84° against exterior gust lock!
      - f = 1440..1800: Held open at 84° with high-speed 170-mph aerodynamic buffet (±1.6°).
    """
    if f <= 1318.0:
        return 0.0
    if f <= 1365.0:
        # 0.08x slow-mo dramatic unseal!
        return 26.0 * smootherstep(1318.0, 1365.0, f)
    if f <= 1440.0:
        # Snap back to full speed blasting wide open!
        return lerp(26.0, 84.0, smootherstep(1365.0, 1440.0, f))
    buffet = 1.6 * math.sin((f - 1440.0) * 0.28) + 0.7 * math.cos((f - 1440.0) * 0.63)
    return 84.0 + buffet


def windstorm_intensity_at(f: float) -> float:
    """170-mph hurricane windstream bursting into the open cabin (`0.0 -> 1.0` after `f=1318`)."""
    if f < 1315.0:
        return 0.0
    if f <= 1395.0:
        return smootherstep(1315.0, 1395.0, f)
    if f <= 1690.0:
        return 1.0
    return lerp(1.0, 0.45, smootherstep(1690.0, 1800.0, f))


def lightning_flash_at(f: float) -> float:
    """Sharp double-pulse cobalt lightning strikes at 35,000 ft storm altitude."""
    total = 0.0
    for peak_f, dur in ((18.0, 9.0), (29.0, 6.0), (144.0, 10.0), (156.0, 6.0), (268.0, 8.0), (520.0, 9.0)):
        d = abs(f - peak_f)
        if d < dur:
            total = max(total, math.exp(-((d / (dur * 0.38)) ** 2)))
    return clamp(total, 0.0, 1.0)


def sky_sunset_blend_at(f: float) -> float:
    """0.0 = 35,000 ft indigo storm night (Beats 1–3) -> 1.0 = 700 ft golden-hour runway approach (Beats 5–6)."""
    if f <= 930.0:
        return 0.0
    if f <= 1180.0:
        return smootherstep(930.0, 1180.0, f)
    return 1.0


def handle_grip_world_at(f: float) -> tuple[float, float, float]:
    """Exact world-space position of the crimson handle grip center for 0.000mm character hand IK lock!"""
    inw = door_inward_m_at(f)
    rot_rad = math.radians(handle_rot_deg_at(f))
    # Handle rotates upward (+Z) around pivot X-axis from +Y horizontal bar
    px, py, pz = HANDLE_PIVOT_CLOSED
    bar_r = 0.16  # Distance from pivot to grip center
    gx = px + inw
    gy = py + bar_r * math.cos(rot_rad)
    gz = pz + bar_r * math.sin(rot_rad)

    # Apply outward door swing around DOOR_HINGE_WORLD if door is swinging open
    swing_rad = math.radians(door_swing_deg_at(f))
    if abs(swing_rad) > 1e-5:
        hx, hy, _hz = DOOR_HINGE_WORLD
        dx = gx - hx
        dy = gy - hy
        # Outward swing rotates door (-X side, aft of hinge) outward toward -X/+Y (clockwise around +Z -> -swing_rad)
        ca, sa = math.cos(-swing_rad), math.sin(-swing_rad)
        gx = hx + dx * ca - dy * sa
        gy = hy + dx * sa + dy * ca
    return (gx, gy, gz)
