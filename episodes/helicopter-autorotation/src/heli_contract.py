"""
heli_contract.py — Unified 1:1 Single-Source-of-Truth Spatial, Timing & Blender 5.3.0 Contract (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock"
(60 fps, 1800 frames, 30.0 s, 9:16 Portrait 1080x1920 -> True 4K 2160x3840).

V3 Unified 1:1 Architecture:
  - ONE single true-to-life 1:1 scale hollow-cabin Airbus H145 Rescue helicopter (`11.5 m` length,
    `10.9 m` 4-blade articulated rotor, stepped skids flush at local `Z = -1.10 m`).
  - BOTH photoreal MPFB2 olive-tactical pilots + full interior cockpit avionics + 12-sprag X-ray clutch
    + interior softbox/caution lights are parented directly inside `Heli_Root`!
  - Act 1 (`f=1..570`, 9.5 s) is ONE continuous seamless single-take camera fly-through:
      Exterior Flaming Turbine -> Through Center Windshield Into Pilots -> Up Through Roof Into X-Ray Clutch!
  - Act 5 (`f=1451..1800`, 5.8 s) is ONE continuous heroic exterior flare-to-touchdown arc onto the
    18 m weathered skyscraper rooftop helipad (`Z = 18.00 m`, `Heli_Root.z = 19.10 m` -> `0.000 mm` flush!).
  - 100% pure-Python safe (zero `bpy` import) for pre-flight mathematical framing & clearance audits.
"""
from __future__ import annotations

import math
from typing import Any

# ==============================================================================
# 1. GLOBAL MASTER TIMING & SEAMLESS 5-ACT ARCHITECTURE (60 fps, 1800 frames)
# ==============================================================================
FPS: int = 60
TOTAL_FRAMES: int = 1800
DURATION_S: float = TOTAL_FRAMES / float(FPS)  # 30.0 s
AUDIO_VERSION: str = "v3_cinema_foley"

B1_EXTERIOR_END: int = 115
B1_COCKPIT_START: int = 116
B5_COCKPIT_END: int = 1450
B5_EXTERIOR_START: int = 1451

BEATS: dict[str, tuple[int, int]] = {
    "B1_HOOK": (1, 240),
    "B2_CLUTCH": (241, 570),
    "B3_AIRFLOW": (571, 960),
    "B4_MAPLE": (961, 1290),
    "B5_FLARE": (1291, 1580),
    "B6_LANDING": (1581, 1800),
}

# Only 4 clean editorial cuts across the entire 30s short!
# Beat 1A -> Beat 1B -> Beat 2 (`1..570`) AND Beat 5B -> Beat 6 (`1451..1800`) are SEAMLESS ONE-TAKES!
HARD_CUT_FRAMES: tuple[int, ...] = (571, 961, 1291, 1451)

# Exact event milestones (1:1 synced with config/timeline.json sfx_cues)
EV: dict[str, int] = {
    "b1_engine_flameout": 18,
    "b1_caution_alarm": 122,
    "b1_collective_slam": 152,
    "b2_xray_sweep": 265,
    "b2_shaft_seize": 345,
    "b2_sprag_unlock": 405,
    "b3_airflow_surge": 600,
    "b3_rotor_windmill": 735,
    "b3_flywheel_charge": 860,
    "b4_maple_spin": 995,
    "b4_vortex_sync": 1130,
    "b5_cockpit_pull": 1345,
    "b5_flare_bite": 1462,
    "b5_cushion_wash": 1522,
    "b6_skid_touchdown": 1685,
    "b6_rotor_coast": 1735,
}

# ==============================================================================
# 2. UNIFIED 1:1 AIRBUS H145 DIMENSIONS & LOCAL-SPACE ANCHORS (Meters)
#    Local Axes on Heli_Root: +X Right, -Y Nose Forward, +Y Tail Aft, +Z Up
# ==============================================================================
HELI_SKID_BOTTOM_LOCAL_Z: float = -1.10
HELI_ROTOR_HUB_LOCAL_POS: tuple[float, float, float] = (0.00, -0.35, 2.48)
HELI_CLUTCH_LOCAL_POS: tuple[float, float, float] = (0.00, -0.35, 1.96)
HELI_TURBINE_LOCAL_POS: tuple[float, float, float] = (0.34, 0.58, 1.96)
HELI_EXHAUST_LOCAL_POS: tuple[float, float, float] = (0.48, 1.38, 1.98)
HELI_ROTOR_RADIUS: float = 5.45  # 10.90 m full-scale 4-blade Airbus H145 main rotor!

# Cockpit & Crew coordinates strictly INSIDE Heli_Root local frame!
CREW: dict[str, Any] = {
    "pilot_pos": (0.42, -1.52, 0.00),
    "pilot_yaw_deg": 0.0,
    "pilot_eye_z": 1.36,
    "copilot_pos": (-0.42, -1.52, 0.00),
    "copilot_yaw_deg": 0.0,
    "copilot_eye_z": 1.36,
}

STAGE: dict[str, Any] = {
    # Full-scale 18 m diameter skyscraper rooftop helipad (Z = 18.00 m above street canyon floor)
    "helipad_z": 18.00,
    "helipad_center": (0.00, 0.00, 18.00),
    "helipad_radius": 9.20,
    # Exact flush touchdown root (19.10 - 1.10 = 18.000 m == 0.000 mm skid error!)
    "b6_touchdown_root": (0.00, 0.00, 19.10),
    # Cockpit interior local anchors (inside Heli_Root!)
    "cockpit_caution_local": (0.00, -2.26, 0.99),
    "cockpit_rpm_gauge_local": (0.00, -2.30, 0.89),
    "cockpit_collective_pivot_local": (0.10, -1.72, 0.54),
    "cockpit_collective_grip_local": (0.10, -1.98, 0.80),
    "cockpit_cyclic_pivot_local": (0.42, -1.96, 0.34),
}

# ==============================================================================
# 3. 3D ENGINEERING CALLOUTS (6 Ultra-Short 1-3 Word Labels, V12 Razor-Sharp)
# ==============================================================================
LABELS: tuple[tuple[str, str, tuple[int, int]], ...] = (
    ("engine_dead", "ENGINE DEAD", (26, 92)),
    ("sprag_clutch", "SPRAG CLUTCH", (295, 550)),
    ("upward_airflow", "UPWARD AIRFLOW", (615, 940)),
    ("maple_seed_lift", "MAPLE SEED LIFT", (1000, 1272)),
    ("flare_30ft", "30 FT FLARE", (1466, 1572)),
    ("zero_engine", "ZERO ENGINE", (1625, 1782)),
)


# ==============================================================================
# 4. MATH, SMOOTHING, LOCAL-TO-WORLD TRANSFORM & BLENDER 5.3.0 HELPERS
# ==============================================================================
def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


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


def euler_xyz_rotate(pt: tuple[float, float, float], rot_deg: tuple[float, float, float]) -> tuple[float, float, float]:
    """Pure-Python XYZ Euler rotation matching Blender's default 'XYZ' rotation_euler."""
    rx, ry, rz = (math.radians(a) for a in rot_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    x, y, z = pt
    # Rotate X
    y1 = y * cx - z * sx
    z1 = y * sx + z * cx
    x1 = x
    # Rotate Y
    x2 = x1 * cy + z1 * sy
    z2 = -x1 * sy + z1 * cy
    y2 = y1
    # Rotate Z
    x3 = x2 * cz - y2 * sz
    y3 = x2 * sz + y2 * cz
    z3 = z2
    return (x3, y3, z3)


def heli_local_to_world(local_pt: tuple[float, float, float], f: float) -> tuple[float, float, float]:
    """Transform any Heli_Root local 3D coordinate into exact world space at frame `f`."""
    hpos, hrot = heli_pose_at(f)
    rx, ry, rz = euler_xyz_rotate(local_pt, hrot)
    return (hpos[0] + rx, hpos[1] + ry, hpos[2] + rz)


def iter_action_fcurves(action: Any) -> list[Any]:
    """Blender 5.3.0 safe Slotted Action FCurve iterator (falls back gracefully to legacy .fcurves)."""
    if action is None:
        return []
    fcurves: list[Any] = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", ()):
                for bag in getattr(strip, "channelbags", ()):
                    fcurves.extend(list(getattr(bag, "fcurves", ())))
    if not fcurves and hasattr(action, "fcurves"):
        fcurves.extend(list(action.fcurves))
    return fcurves


def get_mix_sockets(mix_node: Any) -> tuple[Any, Any, Any]:
    """Blender 5.3.0 safe `ShaderNodeMix` socket resolver -> (Factor, A, B) from inputs[2:]."""
    dtype = getattr(mix_node, "data_type", "FLOAT")
    fac = mix_node.inputs[0]
    if dtype == "FLOAT":
        return fac, mix_node.inputs[2], mix_node.inputs[3]
    if dtype == "VECTOR":
        return fac, mix_node.inputs[4], mix_node.inputs[5]
    if dtype == "RGBA":
        return fac, mix_node.inputs[6], mix_node.inputs[7]
    typed = [s for s in list(mix_node.inputs)[2:] if s.type == dtype]
    if len(typed) >= 2:
        return fac, typed[0], typed[1]
    return fac, mix_node.inputs[2], mix_node.inputs[3]


# ==============================================================================
# 5. SHARED HERO KINEMATICS, TELEMETRY & SEAMLESS X-RAY / WINDSHIELD CURVES
# ==============================================================================
def engine_rpm_pct_at(f: float) -> float:
    """Engine turbine N2 RPM percentage: 100% -> crashes violently to 0% inside Beat 1B cockpit!"""
    if f <= 18.0:
        return 100.0
    if f <= 115.0:
        return lerp(100.0, 32.0, smootherstep(18.0, 115.0, f))
    if f <= 172.0:
        return lerp(32.0, 0.0, smootherstep(116.0, 172.0, f))
    return 0.0


def rotor_rpm_pct_at(f: float) -> float:
    """Main rotor NR RPM percentage: stays safely in green arc (98-104%) once collective slams down!"""
    if f <= 115.0:
        return lerp(100.0, 90.0, smoothstep(18.0, 115.0, f))
    if f <= 240.0:
        return lerp(90.0, 102.0, smootherstep(145.0, 215.0, f))
    if f <= 1450.0:
        return 103.0
    if f <= 1685.0:
        return lerp(103.0, 72.0, smootherstep(1465.0, 1685.0, f))
    return lerp(72.0, 20.0, smootherstep(1685.0, 1800.0, f))


def radar_alt_ft_at(f: float) -> float:
    """Radar altimeter altitude (feet) for Beat 5A cockpit HUD & Beat 5B/6 touchdown."""
    if f <= 1290.0:
        return 185.0
    if f <= 1450.0:
        return lerp(128.0, 31.0, smootherstep(1291.0, 1450.0, f))
    if f <= 1685.0:
        return lerp(31.0, 0.0, smootherstep(1451.0, 1685.0, f))
    return 0.0


def collective_level_at(f: float) -> float:
    """Normalized collective pitch lever height in [0.0 (full down), 1.0 (full up)]."""
    if f <= 120.0:
        return 0.72
    if f <= 240.0:
        return lerp(0.72, 0.05, smootherstep(138.0, 178.0, f))
    if f <= 1290.0:
        return 0.08
    if f <= 1450.0:
        return lerp(0.08, 0.94, smootherstep(1335.0, 1418.0, f))
    if f <= 1580.0:
        return lerp(0.94, 0.96, smoothstep(1451.0, 1545.0, f))
    return lerp(0.96, 0.14, smootherstep(1680.0, 1765.0, f))


def blade_pitch_deg_at(f: float) -> float:
    return lerp(-4.0, 14.0, collective_level_at(f))


def blade_coning_deg_at(f: float) -> float:
    """Aerodynamic upward blade coning flex (+1.3 deg cruise -> +4.4 deg high-G flare -> 0.2 deg parked!)."""
    if f <= 1450.0:
        return 1.4
    if f <= 1580.0:
        return lerp(1.4, 4.4, smootherstep(1455.0, 1545.0, f))
    return lerp(4.4, 0.2, smootherstep(1610.0, 1735.0, f))


def windshield_opacity_at(f: float) -> float:
    """
    Automatic front windshield camera-ray opacity fade during seamless fly-through & interior shots:
      - 1.00 outside (subtle grazing sky reflections showing pilots clearly inside!)
      - 0.00 during Beat 1B windshield pass-through/interior (`92..258`) and Beat 5A interior (`1280..1460`)
    """
    fade_b1 = smoothstep(92.0, 112.0, f) * (1.0 - smoothstep(236.0, 258.0, f))
    fade_b5 = smoothstep(1280.0, 1292.0, f) * (1.0 - smoothstep(1448.0, 1460.0, f))
    return clamp(1.0 - max(fade_b1, fade_b5), 0.0, 1.0)


def cowling_xray_t(f: float) -> float:
    """Local-space hollow Fresnel X-ray progress across Beat 2 (0.0 solid -> 1.0 crystal X-ray)."""
    if f < 238.0 or f > 570.0:
        return 0.0
    sweep_in = smootherstep(248.0, 302.0, f)
    sweep_out = 1.0 - smoothstep(545.0, 570.0, f)
    return sweep_in * sweep_out


def sprag_unlock_t(f: float) -> float:
    """Sprag clutch cam-roller decoupling progress (0.0 locked to engine -> 1.0 freewheeling open)."""
    if f < 241.0:
        return smoothstep(138.0, 175.0, f)
    if f <= 570.0:
        return smootherstep(388.0, 432.0, f)
    return 1.0


def rotor_angle_rad_at(f: float) -> float:
    """Cumulative main rotor azimuth angle (radians) across 1..1800 @ 60 fps."""
    t = (f - 1.0) / float(FPS)
    base_omega = 16.5
    if f <= 570.0:
        return base_omega * t
    if f <= 1290.0:
        t3 = (f - 570.0) / float(FPS)
        return base_omega * (569.0 / float(FPS)) + (base_omega * 1.15) * t3
    if f <= 1685.0:
        t5 = (f - 1290.0) / float(FPS)
        ang_1290 = base_omega * (569.0 / float(FPS)) + (base_omega * 1.15) * (720.0 / float(FPS))
        return ang_1290 + (base_omega * 1.08) * t5 - 0.14 * (t5 * t5)
    t_td = (1685.0 - 1290.0) / float(FPS)
    ang_1290 = base_omega * (569.0 / float(FPS)) + (base_omega * 1.15) * (720.0 / float(FPS))
    ang_td = ang_1290 + (base_omega * 1.08) * t_td - 0.14 * (t_td * t_td)
    omega_td = max(5.8, base_omega * 1.08 - 0.28 * t_td)
    dt = (f - 1685.0) / float(FPS)
    return ang_td + omega_td * (1.0 - math.exp(-0.78 * dt)) / 0.78


def engine_shaft_angle_rad_at(f: float) -> float:
    """Turbine engine drive shaft angle in Beat 2 macro X-ray: spins -> sputters -> SEIZES DEAD at f=345!"""
    if f <= 241.0:
        return 0.0
    if f <= 345.0:
        u = (f - 241.0) / 104.0
        return 24.0 * (u - 0.5 * u * u)
    shudder = 0.05 * math.exp(-0.26 * (f - 345.0)) * math.sin((f - 345.0) * 2.2)
    return 12.0 + shudder


def heli_pose_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """
    Unified 1:1 World-Space (position_xyz, euler_deg_xyz) of `Heli_Root` across ALL 1800 frames:
      - Act 1 (1..570): Single continuous high-altitude flight above golden-hour skyline (`Z = 48 -> 41 m`)
        with violent compressor-stall jolt at `f=18` while camera flies seamlessly Outside -> Cockpit -> X-Ray!
      - Act 2 (571..960): Smooth golden-hour autorotation descent (`Z = 42 -> 31 m`) with upward airflow ribbons!
      - Act 3 (961..1290): Right-hand mid-ground 1:1 autorotation glide matched to foreground-left Maple Seed!
      - Act 4 (1291..1450): Final descent toward rooftop (`Z = 31 -> 26 m`) viewed from inside cockpit (`f/3.6`)!
      - Act 5 (1451..1800): ONE uninterrupted heroic flare-to-touchdown arc (`Z = 27.2 -> 19.10 m`),
        pitching nose-up `+22°` at 30 ft then settling to exact `0.000 mm` flush contact on `Z = 18.00 m` pad!
    """
    # Act 1 (1..570): Continuous flight for Seamless Exterior -> Windshield -> Roof X-Ray Single-Take!
    if f <= 570.0:
        u = smootherstep(1.0, 570.0, f)
        jolt = 0.0
        if 18.0 <= f <= 105.0:
            dt = f - 18.0
            jolt = smoothstep(18.0, 23.0, f) * math.exp(-0.055 * dt) * math.sin(dt * 0.28)
        pos = (
            lerp(-2.5, 2.5, u),
            lerp(2.0, -2.0, u),
            lerp(48.0, 42.5, u) - 0.14 * max(0.0, jolt),
        )
        # Level slightly during interior cockpit & X-ray so crew & clutch read cleanly!
        rot = (
            lerp(-4.0, -6.5, smoothstep(1.0, 120.0, f)) * (1.0 - 0.5 * smoothstep(230.0, 310.0, f)) + 1.4 * jolt,
            lerp(-6.0, -2.0, smoothstep(100.0, 260.0, f)) + 1.8 * jolt,
            lerp(-28.0, -18.0, u) - 1.2 * jolt,
        )
        return pos, rot

    # Act 2 (571..960): Wide Golden-Hour Autorotation Glide past Glass Skyscrapers!
    if f <= 960.0:
        u = smootherstep(571.0, 960.0, f)
        pos = (
            lerp(-3.2, 2.4, u),
            lerp(3.5, -1.5, u),
            lerp(43.5, 33.5, u),
        )
        rot = (
            lerp(-9.5, -7.5, u),
            lerp(-11.0, -6.0, u),
            lerp(-34.0, -22.0, u),
        )
        return pos, rot

    # Act 3 (961..1290): Right Mid-Ground 1:1 Autorotation Glide (Paired w/ Foreground-Left Maple Seed!)
    if f <= 1290.0:
        u = smootherstep(961.0, 1290.0, f)
        pos = (
            lerp(3.8, 3.2, u),
            lerp(2.0, 0.5, u),
            lerp(36.0, 29.5, u),
        )
        rot = (
            lerp(-7.5, -5.5, u),
            lerp(-12.0, -8.5, u),
            lerp(-22.0, -14.0, u),
        )
        return pos, rot

    # Act 4 (1291..1450): Final Rooftop Approach (Viewed from Inside Cockpit at f/3.6!)
    if f <= float(B5_COCKPIT_END):
        u = smootherstep(1291.0, float(B5_COCKPIT_END), f)
        flare_pre = smootherstep(1345.0, 1450.0, f)
        pos = (
            lerp(-4.5, -3.2, u),
            lerp(4.0, 2.5, u),
            lerp(31.0, 26.8, u),
        )
        rot = (
            lerp(-6.0, 10.0, flare_pre),
            lerp(-6.0, -2.0, u),
            lerp(-20.0, -14.0, u),
        )
        return pos, rot

    # Act 5 (1451..1800): ONE Uninterrupted Heroic 30-Foot Nose-Up Flare -> Exact 0.000 mm Flush Touchdown!
    if f <= 1580.0:
        u = smootherstep(1451.0, 1580.0, f)
        flare_u = smootherstep(1455.0, 1550.0, f)
        pos = (
            lerp(-3.8, -0.35, u),
            lerp(2.4, 0.20, u),
            lerp(26.6, 21.4, u),
        )
        rot = (
            lerp(-2.0, 22.0, flare_u),
            lerp(-8.0, -2.0, flare_u),
            lerp(-22.0, -14.0, u),
        )
        return pos, rot

    td_u = smootherstep(1580.0, 1685.0, f)
    settle_u = smootherstep(1685.0, 1715.0, f)
    skid_flex = -0.045 * math.sin(math.pi * settle_u) if 1685.0 <= f <= 1715.0 else 0.0
    pos = (
        lerp(-0.35, 0.00, td_u),
        lerp(0.20, 0.00, td_u),
        lerp(21.4, 19.10, td_u) + skid_flex,
    )
    rot = (
        lerp(22.0, 0.0, td_u),
        lerp(-2.0, 0.0, td_u),
        lerp(-14.0, -18.0, smoothstep(1580.0, 1765.0, f)),
    )
    return pos, rot


def maple_seed_pose_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """
    Forced-Perspective Macro 3D Botanical Maple Samara Pose during Beat 4 (`961..1290`).
    Positioned cleanly ~2.6 m in front-left of the Beat 4 camera so its ~0.46 m sculpted veined wing
    matches the visual scale of the 11.5 m full-scale 1:1 Airbus H145 gliding at ~17 m on the right!
    """
    u = smootherstep(961.0, 1290.0, f)
    sway = 0.045 * math.sin((f - 961.0) * 0.055)
    pos = (
        lerp(-1.12, -1.04, u) + sway,
        lerp(-13.85, -14.25, u),
        lerp(35.85, 29.40, u),
    )
    spin_deg = (f - 961.0) * 14.5
    rot = (18.0, 10.0, spin_deg)
    return pos, rot
