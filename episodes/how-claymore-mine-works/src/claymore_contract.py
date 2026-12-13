"""claymore_contract.py — Episode #13 `how-claymore-mine-works` Pure-Python SSOT (ZERO `bpy`, <= 300 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-claymore-mine-works"
AUDIO_VERSION = "v1_claymore_mine_26s"
FPS = 60
TOTAL_FRAMES = 1560
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_woodland": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_od_fiberglass": "Plastic017A",
    "pbr_steel": "Metal009",
    "pbr_pine_ground": "brown_mud_leaves_01",
    "pbr_plywood": "plywood",
    "pbr_sandbag": "hessian_230",
    "pbr_bark": "bark_brown_02",
}

# Canonical World Coordinates (M18A1 Claymore facing +X; ground Z=0; safe covered operator along -X)
GROUND_Z, MINE_POS = 0.000, (0.000, 0.000, 0.149)
MINE_W_M, MINE_H_M, MINE_T_M, MINE_CURVE_R_M = 0.216, 0.083, 0.035, 0.360
C4_MASS_G, C4_THICK_M = 680.0, 0.018
NUM_STEEL_BALLS, BALL_ROWS, BALL_COLS, BALL_DIAM_M = 700, 20, 35, 0.0032
FAN_HALF_ANGLE_DEG, FAN_VERT_CENTER_DEG, FAN_VERT_HALF_DEG = 30.0, 6.4, 5.1
CAP_POS = (-0.0075, -0.051, 0.1895)
BRAND_LINE_1, BRAND_LINE_2 = "FRONT TOWARD ENEMY", "GOYAL S MO"
BRAND_MARK, BRAND_POS = BRAND_LINE_1, (0.005, 0.000, 0.144)

# M57 Firing Device ("Clacker"), Raised Sandbag Berm (X=-3.15..-3.35, Z_top~1.05m) & 60-Deg Plywood Arc
BERM_X, SOLDIER_POS, CLACKER_POS = -3.250, (-3.760, 0.000, 0.000), (-3.495, -0.215, 1.032)
TARGET_ARC_R_M = 4.600
TARGET_ANGLES_DEG: tuple[float, ...] = (-26.0, -13.0, 0.0, 13.0, 26.0)
TARGET_POSITIONS: tuple[tuple[float, float, float, float], ...] = tuple(
    (round(TARGET_ARC_R_M * math.cos(math.radians(a)), 3),
     round(TARGET_ARC_R_M * math.sin(math.radians(a)), 3), 0.850, a)
    for a in TARGET_ANGLES_DEG
)

# Continuous Twin Firing Wire Waypoints (rotated M57 pin -> over lowered sandbag notch -> forest floor -> M4 cap)
WIRE_WAYPOINTS: tuple[tuple[float, float, float], ...] = (
    (-3.437, -0.200, 1.028), (-3.350, -0.194, 0.990), (-3.245, -0.188, 0.942),
    (-3.115, -0.184, 0.720), (-3.005, -0.178, 0.290), (-2.880, -0.172, 0.008),
    (-2.420, -0.156, 0.005), (-1.920, -0.168, 0.006), (-1.420, -0.142, 0.005),
    (-0.920, -0.118, 0.006), (-0.460, -0.092, 0.005), (-0.165, -0.070, 0.008),
    (-0.068, -0.060, 0.072), (-0.024, -0.054, 0.162), (-0.0085, -0.051, 0.197),
)

# 4 Cinematic Beats (60 fps, 1560 frames = 26.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_CLACKER_WIRE_CAP": (1, 470),
    "B2_CUTAWAY_C4_CURVE": (471, 984),
    "B3_DIRECTIONAL_DETONATION_FAN": (985, 1244),
    "B4_BACKBLAST_SAFE_SOLDIER": (1245, 1560),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_clacker_squeeze_wire_pulse", 1, 255),
    ("2_claymore_front_blasting_cap", 256, 470),
    ("3_cutaway_c4_700_balls_normals", 471, 984),
    ("4_supersonic_60deg_fan_plywood_rip", 985, 1244),
    ("5_rear_backblast_covered_soldier", 1245, 1560),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (255, 984, 1244)

# Frame-Accurate Event Dictionary (Locked +/- 1f to Voice Words, Foley & BGM)
EV: dict[str, int] = {
    "clacker_squeeze_start": 18, "clacker_click_1": 74, "clacker_click_2": 84,
    "wire_pulse_start": 102, "wire_pulse_arrive": 276, "blasting_cap_snap": 324,
    "cutaway_open": 474, "c4_shock_wave": 528, "normal_vectors_show": 786, "cutaway_seal": 930,
    "bgm_silence_start": 966, "bgm_resume": 984,
    "claymore_detonate": 984, "balls_fan_launch": 986, "plywood_rip_start": 1098, "plywood_rip_peak": 1158,
    "backblast_plume": 1248, "backblast_dissipate": 1368, "soldier_safe_payoff": 1446,
}

# Exact Director-Approved Verbatim Voiceover (74 words, en-US-BrianNeural @ +2%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_clacker_wire", "start_s": 0.08, "max_end_s": 4.32, "rate": "+2%",
     "text": "Squeezing a handheld clacker sends an electric pulse down a long firing wire."},
    {"id": "s2_blasting_cap", "start_s": 4.38, "max_end_s": 7.82, "rate": "+2%",
     "text": "It triggers a tiny blasting cap inside a curved Claymore mine."},
    {"id": "s3_c4_steel_balls", "start_s": 7.90, "max_end_s": 12.56, "rate": "+2%",
     "text": "That shock detonates a curved slab of C-4 packed behind 700 steel balls."},
    {"id": "s4_curved_angles", "start_s": 12.66, "max_end_s": 16.36, "rate": "+2%",
     "text": "Because the front curves outward, every ball launches straight along its angle."},
    {"id": "s5_supersonic_fan", "start_s": 16.46, "max_end_s": 20.38, "rate": "+2%",
     "text": "They rip forward at supersonic speed in a wide 60-degree fan."},
    {"id": "s6_backblast_safe", "start_s": 20.68, "max_end_s": 25.32, "rate": "+2%",
     "text": "Hot gas still blasts backward, yet zero steel balls fly toward the covered soldier."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (78, 210, 330, 590, 820, 1005, 1135, 1460)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def clacker_squeeze_progress(f: float) -> float:
    """M57 lever travel [0..1]: pre-load -> detent click 1 (f=74) -> snap click 2 (f=84) -> release."""
    if f <= 18.0: return 0.0
    if f <= 74.0: return 0.58 * smoothstep(18.0, 74.0, f)
    if f <= 84.0: return lerp(0.58, 1.00, smoothstep(74.0, 84.0, f))
    if f <= 126.0: return 1.00
    return 1.00 - 0.72 * smoothstep(126.0, 185.0, f)


def wire_pulse_progress(f: float) -> float:
    """Normalized [0..1] electric pulse travel from M57 clacker (f=102) to M4 blasting cap (f=276)."""
    if f < 102.0: return 0.0
    if f >= 276.0: return 1.0
    u = (f - 102.0) / 174.0
    return clamp(0.18 * u + 0.82 * smoothstep(0.0, 1.0, u), 0.0, 1.0)


def wire_pulse_pos(f: float) -> tuple[bool, tuple[float, float, float]]:
    """World-space `(visible, xyz)` of electric impulse racing along the firing wire."""
    if f < 100.0 or f > 286.0: return (False, CAP_POS)
    u = wire_pulse_progress(f)
    segs = [math.dist(WIRE_WAYPOINTS[i], WIRE_WAYPOINTS[i + 1]) for i in range(len(WIRE_WAYPOINTS) - 1)]
    target_d, acc = u * (sum(segs) or 1.0), 0.0
    for i, sl in enumerate(segs):
        if acc + sl >= target_d or i == len(segs) - 1:
            return (True, lerp3(WIRE_WAYPOINTS[i], WIRE_WAYPOINTS[i + 1], clamp((target_d - acc) / max(sl, 1e-6), 0.0, 1.0)))
        acc += sl
    return (True, CAP_POS)


def blasting_cap_flash(f: float) -> float:
    """Tiny M4 blasting cap impulse intensity [0..1] peaking at f=324."""
    if f < 320.0 or f > 395.0: return 0.0
    return smoothstep(320.0, 326.0, f) if f <= 326.0 else max(0.0, 1.0 - smoothstep(326.0, 395.0, f))


def cutaway_open_progress(f: float) -> float:
    """Solid CNC casing cutaway [0..1]: opens f=474..522, seals 100% shut f=900..930 before climax."""
    if f <= 474.0 or f >= 930.0: return 0.0
    if f <= 522.0: return smoothstep(474.0, 522.0, f)
    if f <= 900.0: return 1.0
    return 1.0 - smoothstep(900.0, 930.0, f)


def c4_shock_wave_u(f: float) -> float:
    """Normalized [0..1] supersonic detonation ring propagating across curved 680g C-4 slab (f=528..690)."""
    if f <= 528.0: return 0.0
    return smoothstep(528.0, 690.0, f) if f <= 690.0 else 1.0


def normal_vector_glow(f: float) -> float:
    """Diegetic surface-normal launch-angle ray pulse [0..1] across curved front (f=786..918)."""
    if f < 786.0 or f > 918.0: return 0.0
    if f <= 822.0: return smoothstep(786.0, 822.0, f)
    if f <= 882.0: return 1.0
    return 1.0 - smoothstep(882.0, 918.0, f)


def steel_ball_origin_and_dir(ball_idx: int) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Deterministic `(origin_xyz, unit_dir_xyz)` for ball 0..699 on convex M18A1 front (60-deg +X fan)."""
    row, col = (ball_idx // BALL_COLS) % BALL_ROWS, ball_idx % BALL_COLS
    u_col, u_row = (col + 0.5) / float(BALL_COLS) - 0.5, (row + 0.5) / float(BALL_ROWS) - 0.5
    az = math.radians(u_col * 2.0 * FAN_HALF_ANGLE_DEG)
    el = math.radians(FAN_VERT_CENTER_DEG + u_row * 2.0 * FAN_VERT_HALF_DEG)
    y0, z0 = u_col * (MINE_W_M * 0.90), MINE_POS[2] + u_row * (MINE_H_M * 0.84)
    x0 = MINE_POS[0] + 0.014 - (y0 * y0) / (2.0 * MINE_CURVE_R_M)
    return ((x0, y0, z0), (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))


def ball_flight_dist_m(f: float) -> float:
    """Fast-surge supersonic +X travel distance (m): 1.25m out front at f=1005, 4.60m at f=1098 target hit."""
    if f <= 986.0: return 0.0
    u = clamp((f - 986.0) / 112.0, 0.0, 2.2)
    return TARGET_ARC_R_M * (0.56 * (u ** 0.62) + 0.44 * u)


def steel_ball_pose(ball_idx: int, f: float) -> tuple[bool, tuple[float, float, float]]:
    """Ball `(visible, xyz)`: packed on curved C-4 until f=986, then rips strictly +X in 60-deg fan."""
    org, d = steel_ball_origin_and_dir(ball_idx)
    if f <= 986.0: return (True, org)
    jitter = 0.86 + 0.28 * (((ball_idx * 37) % 100) / 100.0)
    dist = ball_flight_dist_m(f) * jitter
    if dist > 9.5: return (False, (org[0] + d[0] * 9.5, org[1] + d[1] * 9.5, org[2] + d[2] * 9.5))
    return (True, (org[0] + d[0] * dist, org[1] + d[1] * dist, max(0.01, org[2] + d[2] * dist)))


def plywood_shred_progress(f: float) -> float:
    """Downrange tactical plywood silhouette splintering [0..1] (f=1098..1188)."""
    return smoothstep(1098.0, 1188.0, f)


def backblast_gas_progress(f: float) -> float:
    """Rear hot-gas backblast plume [0..1] expanding -X behind mine (dissipates safely before berm)."""
    if f < 984.0: return 0.0
    if f <= 1368.0: return smoothstep(984.0, 1368.0, f)
    return max(0.0, 1.0 - 0.42 * smoothstep(1368.0, 1560.0, f))


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 1A: Unobstructed 3/4 over-berm 45mm f/2.0 macro framing gloved hand pressing rotated M57 lever
    (1.0,    (-3.14, -0.76, 1.28), (-3.49, -0.21, 1.02), 45.0, 2.0,  0.6),
    (84.0,   (-3.16, -0.73, 1.26), (-3.49, -0.21, 1.02), 45.0, 2.0,  0.3),
    (165.0,  (-1.80, -0.92, 0.38), (-1.55, -0.15, 0.01), 44.0, 5.6, -0.5),
    (255.0,  (-0.34, -0.88, 0.36), (-0.16, -0.07, 0.02), 44.0, 5.6, -0.2),
    # Beat 1C & Beat 2: M18A1 front (legs cleanly above NDC Y=-0.40!), CNC cutaway & dramatic 3/4 f=820 normal rays
    (256.0,  ( 0.68, -0.68, 0.34), ( 0.00,  0.00, 0.092), 40.0, 7.1,  0.5),
    (330.0,  ( 0.64, -0.66, 0.35), ( 0.00, -0.01, 0.094), 41.0, 7.1,  0.2),
    (470.0,  ( 0.66, -0.64, 0.31), ( 0.00,  0.00, 0.098), 42.0, 8.0,  0.0),
    (471.0,  ( 0.66, -0.64, 0.31), ( 0.00,  0.00, 0.098), 42.0, 8.0,  0.0),
    (610.0,  ( 0.62, -0.62, 0.30), ( 0.00,  0.00, 0.102), 43.0, 8.0, -0.4),
    (820.0,  ( 0.44, -0.58, 0.44), ( 0.055, 0.00, 0.132), 36.0, 7.1, -0.8),
    (984.0,  ( 0.66, -0.66, 0.34), ( 0.01,  0.00, 0.102), 41.0, 8.0,  0.0),
    # Beat 3A/3B: Left-third detonation origin -> close low 3/4 shattering birch silhouettes (45-55% height)
    (985.0,  ( 0.68, -2.85, 0.96), ( 0.52,  0.00, 0.30), 27.0, 5.6, -1.6),
    (1025.0, ( 0.64, -3.35, 1.12), ( 1.05,  0.00, 0.38), 25.0, 5.6, -1.2),
    (1098.0, ( 2.48, -2.68, 0.78), ( 4.42, -0.34, 0.75), 30.5, 5.6, -0.7),
    (1135.0, ( 2.55, -2.62, 0.78), ( 4.42, -0.36, 0.75), 31.0, 5.6, -0.5),
    (1244.0, ( 2.62, -2.56, 0.80), ( 4.42, -0.34, 0.75), 31.0, 5.6,  0.0),
    # Beat 4: Tight low-angle 44-48.5mm telephoto compression — crater+legs foreground right, soldier 20% height center-left
    (1245.0, ( 1.35, -0.44, 0.34), (-1.75, -0.02, 0.38), 44.0, 5.0,  0.3),
    (1360.0, ( 1.56, -0.32, 0.28), (-2.02, -0.02, 0.38), 46.5, 5.0,  0.1),
    (1446.0, ( 1.65, -0.28, 0.26), (-2.10, -0.02, 0.38), 48.0, 5.0,  0.0),
    (1560.0, ( 1.68, -0.27, 0.26), (-2.10, -0.02, 0.38), 48.5, 5.0,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom + clacker/wire-pulse target locks)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS[0:4] if f <= 255.0 else (_CAM_KNOTS[4:11] if f <= 984.0 else (_CAM_KNOTS[11:16] if f <= 1244.0 else _CAM_KNOTS[16:]))
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens, fstop, roll = _catmull(k0[3], k1[3], k2[3], k3[3], t), clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 9.0), _catmull(k0[5], k1[5], k2[5], k3[5], t)
    if f <= 84.0:
        u = smoothstep(1.0, 84.0, f)
        loc = lerp3(_CAM_KNOTS[0][1], _CAM_KNOTS[1][1], u)
        tgt = lerp3(_CAM_KNOTS[0][2], _CAM_KNOTS[1][2], u)
        lens, fstop = 45.0, 2.0
    elif f <= 255.0:
        _, p = wire_pulse_pos(max(102.0, f))
        w = smoothstep(84.0, 102.0, f)
        track_loc = (p[0] + 0.22, p[1] - 0.88, max(0.32, p[2] + 0.30))
        loc = lerp3(_CAM_KNOTS[1][1], track_loc, w)
        tgt = lerp3(_CAM_KNOTS[1][2], p, w)
        lens, fstop = lerp(45.0, 44.0, w), lerp(2.0, 5.6, w)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 96.0: return ((-3.57, -0.27, 0.96), (-3.41, -0.15, 1.09))
    if f <= 255.0:
        _, p = wire_pulse_pos(max(102.0, f))
        return ((p[0] - 0.14, p[1] - 0.08, max(0.0, p[2] - 0.04)), (p[0] + 0.14, p[1] + 0.08, p[2] + 0.08))
    if f <= 984.0: return ((-0.04, -0.115, 0.00), (0.04, 0.115, 0.21))
    if f <= 1055.0: return ((-0.12, -0.55, 0.02), (1.35, 0.55, 0.68))
    if f <= 1244.0: return ((4.40, -1.08, 0.14), (4.65, 0.65, 1.38))
    return ((-3.88, -0.35, 0.18), (-2.85, 0.35, 1.38))
