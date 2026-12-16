"""claymore_contract.py — Episode #13 `how-claymore-mine-works` Pure-Python SSOT (ZERO `bpy`, <= 300 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-claymore-mine-works"
AUDIO_VERSION = "v2_claymore_mine_26s"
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
TARGET_ANGLES_DEG: tuple[float, ...] = (-28.5, -13.5, 0.0, 13.5, 28.5)
TARGET_POSITIONS: tuple[tuple[float, float, float, float], ...] = tuple(
    (round(TARGET_ARC_R_M * math.cos(math.radians(a)), 3),
     round(TARGET_ARC_R_M * math.sin(math.radians(a)), 3), 0.850, a)
    for a in TARGET_ANGLES_DEG
)


def berm_earth_z(px: float, py: float) -> float:
    """SSOT earth-apron elevation at base of sandbag berm (keeps wire & camera strictly above soil!)."""
    ux, uy = (px - (BERM_X + 0.14)) / 0.72, (py - 0.16) / 1.65
    if abs(ux) >= 1.0 or abs(uy) >= 1.0:
        return 0.0
    ex, ey = max(0.0, 1.0 - (ux * 1.02) ** 2), max(0.0, 1.0 - (uy * 1.01) ** 2)
    return max(0.0, 0.34 * (ex ** 1.75) * (ey ** 0.95) - 0.012)


# Continuous Twin Firing Wire Waypoints (cleanly OVER berm crest & earth apron -> raised 3.2cm over sunlit moss -> M4 cap)
WIRE_WAYPOINTS: tuple[tuple[float, float, float], ...] = (
    (-3.435, -0.202, 1.022), (-3.370, -0.206, 1.015), (-3.255, -0.194, 1.055),
    (-3.110, -0.188, 0.985), (-2.990, -0.184, 0.720), (-2.880, -0.178, 0.450),
    (-2.735, -0.172, 0.255), (-2.540, -0.166, 0.112), (-2.340, -0.160, 0.036),
    (-2.050, -0.162, 0.032), (-1.680, -0.156, 0.033), (-1.280, -0.144, 0.032),
    (-0.880, -0.134, 0.033), (-0.480, -0.128, 0.032), (-0.185, -0.140, 0.038),
    (-0.042, -0.144, 0.110), (-0.012, -0.126, 0.192), (-0.008, -0.084, 0.222),
    (-0.0062, -0.052, 0.203), (-0.0062, -0.051, 0.193),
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

# Exact Director-Approved Verbatim Voiceover (70 words, en-US-BrianNeural @ +2%, crisp 10-word finale)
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
    {"id": "s6_backblast_safe", "start_s": 20.68, "max_end_s": 24.40, "rate": "+2%",
     "text": "Hot gas blasts backward, but zero steel hits the soldier."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (78, 155, 210, 330, 590, 820, 1005, 1135, 1460)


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
    """Solid CNC cutaway [0..1]: opens f=474..522, stays open for f=820 curved-matrix fan, seals 100% shut f=892..928."""
    if f <= 474.0 or f >= 928.0: return 0.0
    if f <= 522.0: return smoothstep(474.0, 522.0, f)
    if f <= 892.0: return 1.0
    return 1.0 - smoothstep(892.0, 928.0, f)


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
    # Beat 1A (0078): 35mm f/2.8 sunlit clacker squeeze -> Beat 1B (0155, 0210): open front-right sunlit macro chase (ZERO berm clip!)
    (1.0,    (-2.95, -0.95, 1.32), (-3.49, -0.17, 1.09), 35.0, 2.8,  0.4),
    (84.0,   (-2.96, -0.93, 1.31), (-3.49, -0.17, 1.08), 35.0, 2.8,  0.2),
    (155.0,  (-2.40, -0.78, 0.56), (-2.76, -0.17, 0.28), 38.0, 5.6, -0.4),
    (255.0,  ( 0.16, -0.70, 0.27), (-0.18, -0.14, 0.04), 39.0, 5.6, -0.2),
    # Beat 1C (0330) & Beat 2 (0590 4-layer cutaway, 0820 front-3/4 curved 700-ball matrix + amber-gold 60-deg tracers)
    (256.0,  ( 0.54, -0.54, 0.28), ( 0.00,  0.00, 0.098), 43.0, 7.1,  0.4),
    (330.0,  ( 0.51, -0.53, 0.28), ( 0.00, -0.008, 0.100), 43.0, 7.1,  0.2),
    (470.0,  ( 0.52, -0.52, 0.27), ( 0.00,  0.00, 0.102), 43.5, 8.0,  0.0),
    (471.0,  ( 0.52, -0.52, 0.27), ( 0.00,  0.00, 0.102), 43.5, 8.0,  0.0),
    (610.0,  ( 0.50, -0.51, 0.26), ( 0.00,  0.00, 0.104), 43.5, 8.0, -0.4),
    (727.0,  ( 0.58, -0.74, 0.42), ( 0.14,  0.01, 0.145), 34.0, 7.1, -0.3),
    (820.0,  ( 0.62, -0.92, 0.46), ( 0.22,  0.02, 0.165), 29.0, 6.3, -0.3),
    (984.0,  ( 0.54, -0.54, 0.28), ( 0.01,  0.00, 0.104), 42.5, 8.0,  0.0),
    # Beat 3A (1005) directional +X C4 detonation -> Beat 3B (1135) 3 unclipped birch silhouettes
    (985.0,  ( 0.48, -2.14, 0.48), ( 0.48,  0.00, 0.30), 24.0, 5.6, -1.2),
    (1025.0, ( 0.62, -2.30, 0.52), ( 0.80,  0.00, 0.34), 24.0, 5.6, -0.8),
    (1098.0, ( 2.34, -2.86, 0.78), ( 4.54, -0.34, 0.75), 30.2, 5.6, -0.5),
    (1135.0, ( 2.36, -2.86, 0.78), ( 4.54, -0.34, 0.75), 30.2, 5.6, -0.3),
    (1244.0, ( 2.40, -2.82, 0.80), ( 4.54, -0.32, 0.75), 30.2, 5.6,  0.0),
    # Beat 4: Backblast shockwave past berm (1245..1345) -> Rising Hero Low-Angle Orbit on Tactical Soldier Action (1460..1560)
    (1245.0, ( 1.05, -0.62, 0.44), (-1.85, -0.02, 0.44), 34.0, 5.6,  0.2),
    (1345.0, (-0.88, -1.16, 0.66), (-3.32, -0.02, 0.92), 34.0, 4.5,  0.1),
    (1460.0, (-2.04, -1.36, 0.88), (-3.58, -0.04, 1.14), 31.5, 4.0, -0.3),
    (1560.0, (-1.92, -1.46, 1.04), (-3.58, -0.04, 1.16), 32.0, 4.0, -0.5),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom + sunlit front-right wire-pulse chase)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS[0:4] if f <= 255.0 else (_CAM_KNOTS[4:12] if f <= 984.0 else (_CAM_KNOTS[12:17] if f <= 1244.0 else _CAM_KNOTS[17:]))
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens, fstop, roll = _catmull(k0[3], k1[3], k2[3], k3[3], t), clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 9.0), _catmull(k0[5], k1[5], k2[5], k3[5], t)
    if f <= 84.0:
        u = smoothstep(1.0, 84.0, f)
        loc, tgt = lerp3(_CAM_KNOTS[0][1], _CAM_KNOTS[1][1], u), lerp3(_CAM_KNOTS[0][2], _CAM_KNOTS[1][2], u)
        lens, fstop = 35.0, 2.8
    elif f <= 255.0:
        _, p = wire_pulse_pos(max(102.0, f))
        w = smoothstep(84.0, 102.0, f)
        # Front-right (+X, -Y) elevated macro chase: ALWAYS clear in front of sandbags & high above earth apron (ZERO BLACK!)
        cx, cy = p[0] + 0.36, p[1] - 0.64
        cz = max(0.255, p[2] + 0.22, berm_earth_z(cx, cy) + 0.16)
        loc, tgt = lerp3(_CAM_KNOTS[1][1], (cx, cy, cz), w), lerp3(_CAM_KNOTS[1][2], p, w)
        lens, fstop = lerp(35.0, 34.0, w), lerp(2.8, 5.6, w)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 96.0: return ((-3.57, -0.27, 0.96), (-3.41, -0.15, 1.09))
    if f <= 255.0:
        _, p = wire_pulse_pos(max(102.0, f))
        return ((p[0] - 0.12, p[1] - 0.06, max(0.0, p[2] - 0.04)), (p[0] + 0.12, p[1] + 0.06, p[2] + 0.07))
    if f <= 984.0: return ((-0.04, -0.115, 0.00), (0.04, 0.115, 0.21))
    if f <= 1055.0: return ((-0.12, -0.55, 0.02), (1.35, 0.55, 0.68))
    if f <= 1244.0: return ((4.40, -1.08, 0.14), (4.65, 0.65, 1.38))
    return ((-3.86, -0.34, 0.78), (-3.22, 0.28, 1.56))

