"""revolver_contract.py — Episode #5 Double-Action Clockwork Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "revolver-cylinder-timing"
AUDIO_VERSION = "v3_revolver_sync"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "revolver_blendkit_id": "afe58ec8-01fc-41bb-8c82-544abe48b441",
    "revolver_blendkit_query": "Revolver",
    "actor_blendkit_id": "a748124d-1a85-41f8-859f-77b2f457ac05",
    "hdri_sky": "quarry_02", "hdri_res": "4k",
    "pbr_metal": "metal_plate", "pbr_wood": "wood_plank_wall", "pbr_rock": "aerial_rocks_04",
}

# Verified Blendkit Revolver native bounds (/tmp/batch2_mesh_report.json, 10 parts, 7,672 verts).
# Native (-X=muzzle, +Y=up, -Z=right sideplate) -> World (+X, +Y, +Z) via XYZ Euler (+90, 0, +180) deg.
REVOLVER_NATIVE_MIN = (-0.1646, -0.0932, -0.0232)
REVOLVER_NATIVE_MAX = (0.1646, 0.0932, 0.0232)
REVOLVER_NATIVE_SIZE = (0.3292, 0.1864, 0.0464)
REVOLVER_ALIGN_EULER_DEG = (90.0, 0.0, 180.0)
REVOLVER_BORE_Z_SHIFT = -0.0751

# Canonical World Coordinates: Revolver upright along +X; Bore at Y=0, Z=0; Sideplate faces -Y camera.
GRIP_REAR_X, MUZZLE_X, REVOLVER_LENGTH_M = -0.1646, 0.1646, 0.3292
BORE_Y, BORE_Z = 0.0, 0.0
BORE_RADIUS_M, CARTRIDGE_CASE_R_M, CARTRIDGE_LEN_M = 0.00454, 0.00482, 0.0404
BULLET_NOSE_OFFSET_M = 0.0102  # Local +X tip of Hero_Active_Bullet_357

# 6-Chamber Fluted Cylinder & 0.15 mm Cylinder-to-Forcing-Cone Gap
CYL_REAR_X, CYL_FRONT_X, CYL_CENTER_X, CYL_LEN_M = -0.0442, 0.0110, -0.0166, 0.0552
CYL_AXIS_Z, CYL_OUTER_R, CYL_PITCH_R = -0.0128, 0.0229, 0.0128
CYL_CHAMBERS, CYL_STEP_DEG = 6, 60.0
CYL_GAP_X, CYL_GAP_M, FORCING_CONE_X = 0.0111, 0.00015, 0.0112
PRIMER_X, BULLET_SEAT_X = -0.0442, -0.0050

# Swiss-Watch Double-Action Internal Clockwork Landmarks (World Space)
TRIGGER_PIVOT, HAMMER_PIVOT = (-0.0420, 0.0, -0.0460), (-0.0780, 0.0, -0.0360)
TRANSFER_BAR_X, STAR_RATCHET_X, STAR_RATCHET_R = -0.0520, -0.0455, 0.0072
HAND_PIVOT_BASE, STOP_BOLT_X = (-0.0480, -0.0030, -0.0410), -0.0166
STOP_BOLT_LOCKED_Z, STOP_BOLT_WALL_Z, STOP_BOLT_DROPPED_Z = -0.0352, -0.0382, -0.0408

# In-World 3D Diegetic Branding on Solid Unslotted Barrel Underlug (ZERO floating plaques, ZERO 2D watermark)
BRAND_MARK, BRAND_POS = "GOYAL S MO .357", (0.0955, -0.0091, -0.0218)

# Beat 5 Downrange Comedic Target Character (strictly hidden on f=1..858; forehead aligned on bore axis Z=0.0!)
TARGET_SHOW_FRAME, HEAD_IMPACT_FRAME, CAP_LAUNCH_FRAME, RAGDOLL_THUD_FRAME = 859, 896, 897, 940
TARGET_FOREHEAD_X, TARGET_FOREHEAD_Y, TARGET_FOREHEAD_Z = 1.280, 0.0, 0.0
TARGET_ACTOR_YAW_DEG = -64.0  # Facing -X toward incoming .357 bullet, 26 deg 3/4 turn toward -Y camera

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00 s; f=1..870 100% LOCKED!)
BEATS: dict[str, tuple[int, int]] = {
    "B1_CLOCKWORK_REVEAL": (1, 240), "B2_HAND_STAR_ROTATE": (241, 480),
    "B3_LOCKUP_HAMMER": (481, 740), "B4_GAP_MUZZLE_FIRE": (741, 960),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_clockwork_reveal", 1, 240), ("2_onetake_hand_star_rotate", 241, 480),
    ("3_onetake_lockup_hammer", 481, 740), ("4a_onetake_gap_muzzle_fire", 741, 870),
    ("4b_comedic_headshot_ragdoll", 871, 960),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "trigger_start": 180, "stop_drop": 250, "hand_engage": 285,
    "cyl_rotate_start": 300, "cyl_rotate_end": 475, "bolt_snap_lock": 555,
    "hammer_release": 685, "bgm_silence_start": 735, "bgm_resume": 755,
    "primer_strike": 756, "gap_flash": 782, "muzzle_exit": 842,
    "head_impact": HEAD_IMPACT_FRAME, "cap_launch": CAP_LAUNCH_FRAME, "ragdoll_thud": RAGDOLL_THUD_FRAME,
}

# Direct Word-1 Mechanism Script (4 beats, 0.0..16.0 s, ZERO meta-intros — LOCKED!)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_clockwork_reveal", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
     "text": "Pull a revolver trigger, and hidden clockwork wakes up inside the steel."},
    {"id": "b2_hand_star_rotate", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
     "text": "A metal hand pushes the star gear, spinning six .357 rounds sixty degrees."},
    {"id": "b3_lockup_hammer", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
     "text": "Before the hammer drops, a locking bolt snaps the chamber dead center."},
    {"id": "b4_gap_muzzle_fire", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
     "text": "No gas tubes, no magazines—just pure mechanical timing that never jams."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (24, 195, 390, 558, 788, 818, 856, 892, 902, 928, 952)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def sideplate_cutaway_alpha(f: float) -> float:
    """Solid CNC cutaway stays open throughout mechanism & barrel firing for crystal-clear interior visibility."""
    ff = float(f)
    if ff <= 110.0:
        return 0.0
    return smoothstep(110.0, 215.0, ff) if ff <= 215.0 else 1.0


def trigger_angle(f: float) -> float:
    """Double-action trigger rearward pivot (deg): 0 -> 30 deg across f=180..685, held through firing."""
    ff = float(f)
    if ff <= 180.0:
        return 0.0
    if ff <= 475.0:
        return 22.0 * smoothstep(180.0, 475.0, ff)
    return lerp(22.0, 30.0, smoothstep(475.0, 685.0, ff)) if ff <= 685.0 else 30.0


def hammer_angle(f: float) -> float:
    """Spur hammer angle (deg): 0 rest -> 42 deg full cock (f=685) -> violent strike (f=756) + rebound."""
    ff = float(f)
    if ff <= 185.0:
        return 0.0
    if ff <= 670.0:
        return 42.0 * smoothstep(185.0, 670.0, ff)
    if ff <= 685.0:
        return 42.0
    if ff <= 756.0:
        u = clamp((ff - 685.0) / 71.0, 0.0, 1.0)
        return 42.0 * (1.0 - (u * u * (0.35 + 0.65 * u)))
    if ff <= 778.0:
        u = (ff - 756.0) / 22.0
        return 1.4 * math.sin(u * math.pi) * math.exp(-3.2 * u)
    return 0.0


def hand_lift(f: float) -> float:
    """Rising ratchet hand / pawl vertical lift (m): engages star @ f=285, drives 60 deg turn f=300..475."""
    ff = float(f)
    if ff <= 185.0:
        return 0.0
    if ff <= 285.0:
        return 0.0028 * smoothstep(185.0, 285.0, ff)
    return lerp(0.0028, 0.0118, smoothstep(300.0, 475.0, ff)) if ff <= 475.0 else 0.0118


def stop_bolt_z(f: float) -> float:
    """Spring-loaded cylinder stop bolt Z (m): locked -> drops clear @ f=250 -> snaps into notch @ f=555."""
    ff = float(f)
    if ff <= 228.0:
        return STOP_BOLT_LOCKED_Z
    if ff <= 250.0:
        return lerp(STOP_BOLT_LOCKED_Z, STOP_BOLT_DROPPED_Z, smoothstep(228.0, 250.0, ff))
    if ff <= 480.0:
        return STOP_BOLT_DROPPED_Z
    if ff <= 536.0:
        return lerp(STOP_BOLT_DROPPED_Z, STOP_BOLT_WALL_Z, smoothstep(480.0, 536.0, ff))
    if ff <= 555.0:
        return lerp(STOP_BOLT_WALL_Z, STOP_BOLT_LOCKED_Z, smoothstep(536.0, 555.0, ff))
    if ff <= 575.0:
        u = (ff - 555.0) / 20.0
        return STOP_BOLT_LOCKED_Z - 0.00022 * math.sin(u * math.pi * 2.0) * math.exp(-3.5 * u)
    return STOP_BOLT_LOCKED_Z


def lockup_pulse(f: float) -> float:
    """Diegetic golden highlight pulse on stop bolt & locking notch peaking at `bolt_snap_lock=555`."""
    ff = float(f)
    if ff < 538.0 or ff > 625.0:
        return 0.0
    return smoothstep(538.0, 555.0, ff) if ff <= 555.0 else max(0.0, 1.0 - smoothstep(555.0, 625.0, ff))


def cylinder_angle_deg(f: float) -> float:
    """Exact 6-shot cylinder index angle (deg): smooth S-curve 0.0 -> 60.0 deg across f=300..475."""
    ff = float(f)
    if ff <= 300.0:
        return 0.0
    return CYL_STEP_DEG if ff >= 475.0 else CYL_STEP_DEG * smoothstep(300.0, 475.0, ff)


def bullet_x(f: float) -> float:
    """Active .357 bullet world X (m): Beats 1-4 (f<=870) LOCKED; f=871..896 slow-mo into forehead; f>896 ricochet."""
    ff = float(f)
    if ff <= 756.0:
        return BULLET_SEAT_X
    if ff <= 782.0:
        u = clamp((ff - 756.0) / 26.0, 0.0, 1.0)
        return lerp(BULLET_SEAT_X, CYL_GAP_X, 0.30 * u + 0.70 * (u * u))
    if ff <= 842.0:
        u = clamp((ff - 782.0) / 60.0, 0.0, 1.0)
        return lerp(CYL_GAP_X, MUZZLE_X, 0.32 * u + 0.68 * (u ** 1.25))
    if ff <= 870.0:
        return MUZZLE_X + (ff - 842.0) * 0.00175
    x870, x_hit = MUZZLE_X + 28.0 * 0.00175, TARGET_FOREHEAD_X - BULLET_NOSE_OFFSET_M
    if ff <= float(HEAD_IMPACT_FRAME):
        u = clamp((ff - 870.0) / float(HEAD_IMPACT_FRAME - 870), 0.0, 1.0)
        return lerp(x870, x_hit, 1.0 - ((1.0 - u) ** 1.12))
    dt = (ff - float(HEAD_IMPACT_FRAME)) / float(FPS)
    return x_hit - 0.42 * dt


def bullet_pos_rot_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """World (pos, euler_rad) for active .357 bullet: bore flight (f<=896) + comedic upward ricochet spin (f>896)."""
    ff, bx = float(f), bullet_x(f)
    spin_x = max(0.0, bx - FORCING_CONE_X) * (2.0 * math.pi / 0.476)
    if ff <= float(HEAD_IMPACT_FRAME):
        return (bx, BORE_Y, BORE_Z), (spin_x, 0.0, 0.0)
    dt = (ff - float(HEAD_IMPACT_FRAME)) / float(FPS)
    pos = (bx, -0.10 * dt, 1.38 * dt - 1.55 * dt * dt)
    rot = (spin_x + 32.0 * dt, -22.0 * dt, 16.0 * dt)
    return pos, rot


def gap_flash_intensity(f: float) -> float:
    """Incandescent amber-gold flash jetting radially out the 0.15 mm cylinder gap (peaks f=782..794)."""
    ff = float(f)
    if ff < 772.0 or ff > 868.0:
        return 0.0
    if ff <= 782.0:
        return smoothstep(772.0, 782.0, ff)
    return 1.0 if ff <= 794.0 else max(0.0, 1.0 - smoothstep(794.0, 868.0, ff)) ** 1.45


def muzzle_flash_intensity(f: float) -> float:
    """Hollow-core fiery .357 Magnum muzzle crown intensity (peaks f=842..856, clears fast for bullet flight)."""
    ff = float(f)
    if ff < 835.0 or ff > 932.0:
        return 0.0
    if ff <= 842.0:
        return smoothstep(835.0, 842.0, ff)
    return 1.0 if ff <= 854.0 else max(0.0, 1.0 - smoothstep(854.0, 932.0, ff)) ** 1.50


# LOCKED Beats 1-4 Camera Knots (f=1..870 bit-for-bit preserved!): (frame, loc, tgt, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.140, -0.710, -0.032), ( 0.008, 0.0, -0.056), 36.0, 6.8, -2.5),
    (115.0, ( 0.032, -0.660, -0.025), (-0.010, 0.0, -0.048), 36.5, 7.0, -0.8),
    (220.0, (-0.038, -0.370, -0.028), (-0.035, 0.0, -0.030), 42.0, 7.8,  1.5),
    (350.0, (-0.050, -0.355, -0.024), (-0.035, 0.0, -0.028), 43.0, 8.2,  2.6),
    (475.0, (-0.036, -0.350, -0.036), (-0.032, 0.0, -0.028), 43.0, 8.2,  1.4),
    (558.0, (-0.015, -0.340, -0.048), (-0.026, 0.0, -0.026), 43.0, 8.2, -1.2),
    (685.0, (-0.072, -0.355, -0.014), (-0.044, 0.0, -0.020), 42.0, 8.0,  2.4),
    (756.0, (-0.036, -0.360, -0.006), (-0.022, 0.0, -0.014), 42.0, 7.8,  1.0),
    (788.0, ( 0.046, -0.360, -0.004), ( 0.034, 0.0, -0.008), 42.0, 7.8, -1.2),
    (820.0, ( 0.114, -0.375, -0.002), ( 0.100, 0.0, -0.006), 42.0, 7.8, -1.8),
    (856.0, ( 0.192, -0.450,  0.004), ( 0.160, 0.0, -0.010), 40.0, 7.4, -2.4),
    (905.0, ( 0.258, -0.505,  0.008), ( 0.222, 0.0, -0.012), 38.5, 7.2, -2.0),
    (960.0, ( 0.230, -0.660,  0.012), ( 0.140, 0.0, -0.034), 35.0, 6.8, -1.0),
)

# Beat 5 Downrange Comedic Headshot & Funny Ragdoll Camera Knots (f > 870, anchored cleanly to exact f=870 seam)
_CAM_KNOTS_B5: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (856.0, ( 0.1920, -0.4500,  0.0040), ( 0.1600,  0.000, -0.0100), 40.00, 7.40, -2.40),
    (870.0, ( 0.2145, -0.4643,  0.0053), ( 0.1818,  0.000, -0.0101), 39.59, 7.33, -2.38),
    (883.0, ( 0.9400, -0.9400, -0.0140), ( 1.0200, -0.010, -0.0320), 37.60, 3.60, -1.60),
    (890.0, ( 1.2450, -1.1400, -0.0180), ( 1.2980, -0.022, -0.0340), 36.60, 3.40, -0.90),
    (894.0, ( 1.2650, -1.1650, -0.0180), ( 1.3040, -0.022, -0.0360), 36.50, 3.40, -0.60),
    (902.0, ( 1.4600, -1.5800, -0.0260), ( 1.5000, -0.012, -0.0680), 35.20, 3.40,  1.80),
    (928.0, ( 1.5600, -3.2800, -0.5800), ( 1.6000,  0.000, -0.9400), 30.80, 3.00,  0.80),
    (960.0, ( 1.6400, -3.5200, -0.6600), ( 1.6800,  0.000, -1.2800), 29.80, 2.80,  0.00),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def _eval_knots(knots: tuple[Any, ...], ff: float, lens_lo: float = 34.0, fstop_lo: float = 6.0) -> dict[str, Any]:
    seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = clamp(_catmull(k0[3], k1[3], k2[3], k3[3], t), lens_lo, 46.0)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), fstop_lo, 8.6)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= ff <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def camera_pose_at(f: float) -> dict[str, Any]:
    """Continuous One-Take Camera: f<=870 100% LOCKED Beats 1-4; f>870 sweeps to Beat 5 comedic headshot."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    return _eval_knots(_CAM_KNOTS, ff) if ff <= 870.0 else _eval_knots(_CAM_KNOTS_B5, ff, lens_lo=28.0, fstop_lo=2.4)


def _lerp_aabb(a: tuple[tuple[float, float, float], tuple[float, float, float]], b: tuple[tuple[float, float, float], tuple[float, float, float]], t: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (lerp3(a[0], b[0], t), lerp3(a[1], b[1], t))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly blended active focal hero AABB (min_xyz, max_xyz) for 8-corner 9:16 framing QA."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    b_ext = ((-0.125, -0.024, -0.135), (0.145, 0.024, 0.020))
    b_clk = ((-0.088, -0.024, -0.068), (0.018, 0.024, 0.015))
    b_lck = ((-0.075, -0.024, -0.056), (0.022, 0.024, 0.016))
    b_ham = ((-0.095, -0.024, -0.052), (0.018, 0.024, 0.022))
    b_gap = ((-0.028, -0.024, -0.042), (0.105, 0.024, 0.022))
    b_bar = (( 0.020, -0.024, -0.040), (0.170, 0.024, 0.024))
    b_muz = (( 0.075, -0.030, -0.048), (0.245, 0.030, 0.036))
    b_mid = (( 0.680, -0.080, -0.220), (1.060, 0.080, 0.140))
    b_aim = (( 1.190, -0.130, -0.340), (1.510, 0.130, 0.160))
    b_hit = (( 1.240, -0.150, -0.420), (1.720, 0.150, 0.340))
    b_rag = (( 0.860, -0.450, -1.720), (2.540, 0.450, -0.950))
    if ff <= 220.0:
        return _lerp_aabb(b_ext, b_clk, smoothstep(65.0, 215.0, ff))
    if ff <= 490.0:
        return b_clk
    if ff <= 610.0:
        return _lerp_aabb(b_clk, b_lck, smoothstep(490.0, 540.0, ff))
    if ff <= 756.0:
        return _lerp_aabb(b_lck, b_ham, smoothstep(610.0, 685.0, ff))
    if ff <= 796.0:
        return _lerp_aabb(b_ham, b_gap, smoothstep(756.0, 788.0, ff))
    if ff <= 832.0:
        return _lerp_aabb(b_gap, b_bar, smoothstep(796.0, 822.0, ff))
    if ff <= 870.0:
        return _lerp_aabb(b_bar, b_muz, smoothstep(832.0, 858.0, ff))
    if ff <= 882.0:
        return _lerp_aabb(b_muz, b_mid, smoothstep(870.0, 882.0, ff))
    if ff <= 892.0:
        return _lerp_aabb(b_mid, b_aim, smoothstep(882.0, 892.0, ff))
    if ff <= 908.0:
        return _lerp_aabb(b_aim, b_hit, smoothstep(892.0, 904.0, ff))
    return _lerp_aabb(b_hit, b_rag, smoothstep(908.0, 946.0, ff))
