"""sub_contract.py — Episode #15 `how-submarine-dives-surfaces` Pure-Python SSOT (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-submarine-dives-surfaces"
AUDIO_VERSION = "v1_submarine_dives_surfaces_33s"
FPS = 60
TOTAL_FRAMES = 1980
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_surface": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_sub_hull": "rubber_tiles",
    "pbr_pressure_hull": "metal_plate_02",
    "pbr_ballast_grates": "rusty_painted_metal",
    "pbr_seabed": "aerial_rocks_04",
}

# Canonical World Coordinates (Waterline Z=0.0m, Bow +X, Stern -X, Camera strictly on starboard -Y looking +Y)
WATERLINE_Z, SEABED_Z = 0.0, -90.0
SUB_LEN_M, SUB_BEAM_M, SUB_RADIUS_M = 110.0, 10.4, 5.20
PRESSURE_HULL_R = 3.85
SAIL_X, SAIL_Z_BASE, SAIL_Z_TOP, SAIL_CHORD_M, SAIL_THICK_M = 16.0, 5.20, 12.40, 12.5, 2.80
CUTAWAY_X0, CUTAWAY_X1 = -15.8, 14.5
VENT_XS: tuple[float, ...] = (-13.5, -9.2, -5.0, -0.8, 3.4, 7.6)
DIVING_PLANE_X, DIVING_PLANE_Z, DIVING_PLANE_SPAN_M = 34.0, 0.50, 13.2
BRAND_MARK, BRAND_LOCAL_POS = "GOYAL S MO SSN-01", (15.10, -1.734, 10.35)

# 4 Cinematic Beats (60 fps, 1980 frames = 33.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_SURFACE_BALLAST_AIR": (1, 432),
    "B2_VENT_AIR_FLOOD_TANKS": (433, 1008),
    "B3_SUBMERGE_DIVING_PLANES": (1009, 1482),
    "B4_AIR_BLOW_SURFACE_BREACH": (1483, 1980),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_surface_buoyant_cutaway", 1, 432),
    ("2a_top_vents_macro", 433, 625),
    ("2b_air_eruption_plumes", 626, 790),
    ("3_bottom_grates_seawater_flood", 791, 1008),
    ("4_submerge_diving_planes_dive", 1009, 1482),
    ("5_vent_slam_4500psi_air_blow", 1483, 1756),
    ("6_emergency_ocean_surface_breach", 1757, 1980),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (1756, 432, 625, 790)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Natural +0% en-US-BrianNeural Voice & Real CC0/PD Foley)
EV: dict[str, int] = {
    "surface_cruise": 12,
    "sonar_ping_1": 78,
    "cutaway_open_1": 150,
    "dive_klaxon": 438,
    "top_vents_open": 489,
    "air_eruption": 666,
    "seawater_flood": 878,
    "cutaway_close_1": 1008,
    "submerge_slip": 1152,
    "diving_planes_tilt": 1324,
    "sonar_ping_2": 1446,
    "cutaway_open_2": 1515,
    "top_vents_slam": 1552,
    "bgm_silence_start": 1635,
    "bgm_resume": 1653,
    "air_blow_blast": 1653,
    "cutaway_close_2": 1740,
    "buoyant_surge": 1776,
    "surface_breach": 1863,
    "breach_splashdown": 1926,
}

# Exact Director-Approved Verbatim Voiceover (100 words, en-US-BrianNeural @ +0%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_surface_ballast", "start_s": 0.06, "max_end_s": 4.44, "rate": "+0%",
     "text": "Floating on the surface, a submarine keeps giant outer ballast tanks packed with air."},
    {"id": "s2_lighter_water", "start_s": 4.48, "max_end_s": 7.05, "rate": "+0%",
     "text": "That air makes the whole sub lighter than the water around it."},
    {"id": "s3_open_top_vents", "start_s": 7.20, "max_end_s": 10.56, "rate": "+0%",
     "text": "To dive, the crew opens wide vents along the top of the tanks."},
    {"id": "s4_air_erupts", "start_s": 10.60, "max_end_s": 13.12, "rate": "+0%",
     "text": "Trapped air erupts upward in foamy white sprays."},
    {"id": "s5_seawater_floods", "start_s": 13.22, "max_end_s": 16.68, "rate": "+0%",
     "text": "Meanwhile, heavy seawater floods up through open grates underneath."},
    {"id": "s6_loses_buoyancy", "start_s": 16.82, "max_end_s": 20.58, "rate": "+0%",
     "text": "Soon, the flooded sub loses buoyancy and slips beneath the waves."},
    {"id": "s7_diving_planes", "start_s": 20.66, "max_end_s": 24.50, "rate": "+0%",
     "text": "Forward diving planes then tilt the nose downward into the dark ocean."},
    {"id": "s8_surface_air_blow", "start_s": 24.72, "max_end_s": 28.86, "rate": "+0%",
     "text": "To surface, top vents slam shut and high-pressure air blasts water back out."},
    {"id": "s9_rockets_upward", "start_s": 29.08, "max_end_s": 32.34, "rate": "+0%",
     "text": "Instantly buoyant again, the submarine rockets straight upward."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (90, 280, 540, 720, 940, 1210, 1380, 1680, 1895)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cutaway_open(f: float) -> float:
    """Solid CNC starboard ballast-tank cutaway [0..1]; 100% sealed before submergence & surface breach."""
    if 148.0 <= f <= 1044.0:
        if f <= 188.0:
            return smoothstep(148.0, 188.0, f)
        if f <= 1004.0:
            return 1.0
        return 1.0 - smoothstep(1004.0, 1044.0, f)
    if 1510.0 <= f <= 1752.0:
        if f <= 1542.0:
            return smoothstep(1510.0, 1542.0, f)
        if f <= 1720.0:
            return 1.0
        return 1.0 - smoothstep(1720.0, 1752.0, f)
    return 0.0


def top_vent_open(f: float) -> float:
    """Dorsal hydraulic MBT vent valve opening [0..1]: opens on dive command, slams shut before 4,500 PSI blow."""
    o0 = float(EV["top_vents_open"])
    s0 = float(EV["top_vents_slam"])
    if f < o0 - 4.0 or f > s0 + 14.0:
        return 0.0
    if f <= o0 + 36.0:
        return smoothstep(o0 - 4.0, o0 + 36.0, f)
    if f < s0 - 2.0:
        return 1.0
    return 1.0 - smoothstep(s0 - 2.0, s0 + 12.0, f)


def ballast_water_fill(f: float) -> float:
    """Main Ballast Tank seawater fill fraction [0.04..0.96]: dry air-packed -> ~47% mid-flood (f=940) -> blown dry."""
    fl0 = float(EV["seawater_flood"]) - 58.0
    bl0 = float(EV["air_blow_blast"])
    if f < fl0:
        return 0.04
    if f <= 1070.0:
        return lerp(0.04, 0.96, smoothstep(fl0, 1070.0, f))
    if f < bl0:
        return 0.96
    u_b = smoothstep(bl0, bl0 + 72.0, f)
    return lerp(0.96, 0.04, max(0.0, u_b) ** 0.55)


def air_eruption_intensity(f: float) -> float:
    """Foamy white trapped-air geyser erupting upward from open dorsal vents (f=650..940)."""
    e0 = float(EV["air_eruption"])
    if f < e0 - 16.0 or f > 945.0:
        return 0.0
    return smoothstep(e0 - 16.0, e0 + 24.0, f) * (1.0 - smoothstep(845.0, 945.0, f))


def seawater_flood_intensity(f: float) -> float:
    """Rushing dense seawater inflow surging upward through bottom keel grates (f=836..1125)."""
    fl0 = float(EV["seawater_flood"])
    if f < fl0 - 42.0 or f > 1125.0:
        return 0.0
    return smoothstep(fl0 - 42.0, fl0 + 14.0, f) * (1.0 - smoothstep(1035.0, 1125.0, f))


def air_blow_intensity(f: float) -> float:
    """4,500 PSI compressed air flask blast expelling seawater downward out of bottom grates (f=1653..1805)."""
    b0 = float(EV["air_blow_blast"])
    if f < b0 - 2.0 or f > 1805.0:
        return 0.0
    return smoothstep(b0 - 2.0, b0 + 12.0, f) * (1.0 - smoothstep(1735.0, 1805.0, f))


def diving_plane_deg(f: float) -> float:
    """Forward hydroplane angle in degrees: 0° surface -> -22° dive -> +25° emergency ascent."""
    t0 = float(EV["diving_planes_tilt"])
    b0 = float(EV["air_blow_blast"])
    if f < t0 - 10.0:
        return 0.0
    if f < 1520.0:
        return lerp(0.0, -22.0, smoothstep(t0 - 10.0, t0 + 38.0, f))
    if f < b0 + 35.0:
        return lerp(-22.0, 0.0, smoothstep(1520.0, b0 + 35.0, f))
    if f < 1920.0:
        return lerp(0.0, 25.0, smoothstep(b0 + 35.0, 1785.0, f))
    return lerp(25.0, 4.0, smoothstep(1920.0, float(TOTAL_FRAMES), f))


def sub_pose(f: float) -> dict[str, Any]:
    """Submarine 6-DOF kinematics: sunlit surface ride -> submerge -> deep dive -> buoyant rocket breach."""
    bob = 0.22 * math.sin(f * 0.042) * (1.0 - smoothstep(1040.0, 1160.0, f))
    pitch_bob = 0.75 * math.cos(f * 0.036) * (1.0 - smoothstep(1040.0, 1160.0, f))
    # Depth trajectory (Z = hull centerline; surface ride Z=-1.60m keeps dorsal deck & sail proud of Z=0.0m)
    if f < 1040.0:
        sink_pre = -0.85 * smoothstep(860.0, 1040.0, f)
        z, pitch_deg, x = -1.60 + sink_pre + bob, pitch_bob, 0.0
    elif f < 1315.0:
        u = smoothstep(1040.0, 1315.0, f)
        z = lerp(-2.45, -11.80, u ** 1.45)
        pitch_deg = lerp(0.0, -4.5, u)
        x = lerp(0.0, 8.0, u)
    elif f < 1545.0:
        u = smoothstep(1315.0, 1545.0, f)
        z = lerp(-11.80, -30.50, u)
        pitch_deg = lerp(-4.5, -18.5, smoothstep(1315.0, 1400.0, f)) + 2.5 * smoothstep(1470.0, 1545.0, f)
        x = lerp(8.0, 24.0, u)
    elif f < 1750.0:
        u = smoothstep(1545.0, 1750.0, f)
        z = lerp(-30.50, -25.20, smoothstep(1653.0, 1750.0, f))
        pitch_deg = lerp(-16.0, 8.0, u)
        x = lerp(24.0, 30.0, u)
    else:
        # Rocket emergency ascent -> colossal bow-high ocean surface breach (EV['surface_breach']=1863)
        u_rise = smoothstep(1750.0, 1918.0, f)
        u_splash = smoothstep(1918.0, float(TOTAL_FRAMES), f)
        z = lerp(-25.20, 7.80, 1.0 - (1.0 - u_rise) ** 1.55) - 9.40 * (u_splash ** 1.65)
        pitch_deg = lerp(8.0, 34.0, smoothstep(1750.0, 1868.0, f)) - 29.0 * smoothstep(1885.0, float(TOTAL_FRAMES), f)
        x = lerp(30.0, 52.0, smoothstep(1750.0, float(TOTAL_FRAMES), f))

    roll_deg = (
        1.2 * math.sin(f * 0.028) * (1.0 - smoothstep(1040.0, 1140.0, f))
        + 3.2 * smoothstep(1060.0, 1210.0, f) * (1.0 - smoothstep(1260.0, 1340.0, f))
        - 3.8 * smoothstep(1820.0, 1900.0, f) * (1.0 - 0.5 * smoothstep(1930.0, float(TOTAL_FRAMES), f))
    )
    br0 = float(EV["surface_breach"])
    breach_spray = smoothstep(br0 - 12.0, br0 + 24.0, f) * (1.0 - 0.35 * smoothstep(1945.0, float(TOTAL_FRAMES), f))
    return {
        "loc": (x, 0.0, z),
        "pitch_rad": math.radians(pitch_deg),
        "roll_rad": math.radians(roll_deg),
        "prop_rot_rad": (f / float(FPS)) * 18.0,
        "breach_spray": clamp(breach_spray, 0.0, 1.0),
    }


# 9:16 Cinema Camera Knots per continuous shot (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_S1: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 44.0, -56.0,   6.8), ( 16.5,  0.0,   5.2), 70.0, 5.2,  0.0),
    (118.0, ( 42.0, -55.5,   6.4), ( 16.2,  0.0,   4.8), 70.0, 5.0,  0.2),
    (195.0, ( 32.5, -24.0,   6.0), (  3.2, -1.5,  -0.6), 28.5, 5.2,  0.3),
    (280.0, ( 32.0, -24.8,   6.4), (  6.4, -1.8,  -0.2), 26.2, 5.2,  0.2),
    (432.0, ( 30.8, -24.6,   6.6), (  5.0, -1.8,   0.0), 25.6, 5.2,  0.0),
)
_CAM_S2A: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (433.0, ( 17.8, -19.8,   5.8), (  3.0, -2.4,   1.3), 35.0, 5.8, -0.4),
    (540.0, ( 16.8, -19.6,   5.4), (  3.2, -2.4,   1.4), 35.4, 5.8, -0.6),
    (625.0, ( 16.4, -19.8,   5.4), (  3.4, -2.4,   1.5), 34.4, 5.8, -0.7),
)
_CAM_S2B: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (626.0, (-15.2, -40.0,   3.5), ( -2.4, -2.0,   3.4), 24.8, 5.0, -0.5),
    (720.0, (-14.2, -39.8,   3.4), ( -2.2, -2.0,   3.8), 24.8, 5.0, -0.5),
    (790.0, (-13.0, -40.2,   3.2), ( -2.0, -2.0,   3.6), 24.4, 5.0, -0.3),
)
_CAM_S3_5: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (791.0,  ( 28.8, -38.8,  -4.8), (  4.8, -1.6,  -1.8), 23.8, 4.8,  0.2),
    (935.0,  ( 30.6, -19.5,  -9.8), (  3.8, -2.0,  -2.5), 31.6, 5.4,  0.5),
    (1154.0, ( 38.0, -50.0,   2.8), ( 20.0,  0.0,   0.5), 32.0, 4.8,  0.6),
    (1360.0, ( 56.0, -50.0, -11.5), ( 35.5,  0.0, -20.5), 27.5, 4.6,  1.0),
    (1545.0, ( 45.0, -42.5, -27.2), ( 27.6, -1.5, -31.8), 24.0, 4.4,  0.0),
    (1685.0, ( 48.8, -44.2, -26.8), ( 30.8, -1.8, -32.2), 23.4, 5.0, -0.6),
    (1756.0, ( 50.0, -45.2, -24.5), ( 31.8, -1.5, -28.0), 23.2, 5.0, -0.4),
)
# Cut to heroic worm's-eye above-waterline ocean breach angle (~18% closer, f/7.6 crisp foreground ocean)
_CAM_KNOTS_POST: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1757.0, ( 60.0,  -87.0,  3.6), ( 44.0, 0.0,  -6.5), 24.4, 7.6,  0.0),
    (1863.0, ( 71.0,  -85.0,  4.2), ( 53.0, 0.0,   5.2), 25.0, 7.6, -1.0),
    (1926.0, ( 78.0,  -87.5,  4.8), ( 62.5, 0.0,   6.8), 25.0, 7.6, -1.2),
    (1980.0, ( 82.0,  -88.0,  4.4), ( 66.0, 0.0,   2.8), 24.8, 7.6, -0.5),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting clean cuts at f=432, 625, 790, 1756)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_S1 if f <= 432.0 else (_CAM_S2A if f <= 625.0 else (_CAM_S2B if f <= 790.0 else (_CAM_S3_5 if f <= 1756.0 else _CAM_KNOTS_POST)))
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    if f <= 125.0:
        tgt = (tgt[0], min(0.0, tgt[1]), tgt[2])
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 3.8, 8.2)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def _rot_local_aabb(
    pose: dict[str, Any], lx0: float, lx1: float, ly0: float, ly1: float, lz0: float, lz1: float, min_z: float | None = None,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    sx, _, sz = pose["loc"]
    cp, sp = math.cos(pose["pitch_rad"]), math.sin(pose["pitch_rad"])
    xs, zs = [], []
    for lx in (lx0, lx1):
        for lz in (lz0, lz1):
            xs.append(sx + lx * cp - lz * sp)
            zs.append(sz + lx * sp + lz * cp)
    z0 = max(min_z, min(zs)) if min_z is not None else min(zs)
    return ((min(xs), ly0, z0), (max(xs), ly1, max(zs)))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active focal hero assembly AABB per beat (pitch-rotated) for hard 8-corner 9:16 framing QA."""
    pose = sub_pose(f)
    if f <= 150.0:
        return _rot_local_aabb(pose, 10.5, 22.5, -2.5, 2.0, 1.5, 11.8)
    if f <= 432.0:
        return _rot_local_aabb(pose, -15.8, 14.5, -4.8, -1.2, -3.9, 4.85)
    if f <= 625.0:
        return _rot_local_aabb(pose, -1.6, 8.4, -3.4, -1.6, 2.0, 5.6)
    if f <= 790.0:
        return _rot_local_aabb(pose, -14.2, 9.5, -4.5, -1.5, -2.5, 15.5)
    if f <= 1008.0:
        return _rot_local_aabb(pose, -15.8, 14.5, -4.8, -1.2, -4.4, 4.85)
    if f <= 1482.0:
        u_dp = smoothstep(1250.0, 1315.0, f)
        return _rot_local_aabb(
            pose,
            lerp(6.0, 14.5, u_dp),
            lerp(24.0, 41.0, u_dp),
            lerp(-4.6, -7.8, u_dp),
            lerp(4.6, 7.8, u_dp),
            lerp(0.8, -4.8, u_dp),
            lerp(11.4, 9.0, u_dp),
        )
    if f <= 1756.0:
        return _rot_local_aabb(pose, -15.8, 14.5, -4.8, -1.2, -4.2, 4.85)
    return _rot_local_aabb(pose, -14.0, 40.0, -5.5, 5.5, -5.0, 11.8, min_z=-18.0)
