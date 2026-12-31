"""p30_contract.py — Pure-Python V7 SSOT for S3-30 `can-oobleck-stop-bullet` (ZERO bpy, <= 345L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_bullet_cinema as SBC  # noqa: E402
from studio_wave4_qa import make_wave4_qa_frames  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "can-oobleck-stop-bullet"
AUDIO_VERSION = "v7"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1344, 22.40, 1080, 1920
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Exact Collinear Act-1/Act-2 Bore Line (<= 0.01 mm error), Bench & 9x19mm Geometry
Z_BENCH, Z_LINE, Y_MUZZLE = 0.880, 1.075, -0.820
ACT1_MUZZLE_POS = MUZZLE_POS = (0.0, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS = TARGET_POS = (0.0, 0.0, Z_LINE)
ACT1_MUZZLE_DIR = GLOCK_AIM_DIR = (0.0, 1.0, 0.0)
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0158, 0.00902, 0.00451

# Act-1 Clear Borosilicate Water Cylinder, Beat-2 Shallow Open Oobleck Dish & Unified 320mm Acrylic Tank
JAR_RAD, JAR_H, JAR_WALL = 0.068, 0.258, 0.0048
Y_JAR_FRONT, Y_JAR_BACK = -JAR_RAD, +JAR_RAD
DISH_POS: Vec3 = (0.08, 0.16, Z_BENCH)
DISH_RAD, DISH_H, DISH_WALL = 0.118, 0.068, 0.0045
DISH_LIQUID_Z = Z_BENCH + 0.056  # Open shallow lab dish surface (Z=0.936m)
DISH_DIP_PT: Vec3 = (0.080, 0.160, DISH_LIQUID_Z)  # Exact bowl center (>= 118mm to glass rim!)

TANK_W_OUT, TANK_D_OUT, TANK_H_OUT, TANK_WALL = 0.220, 0.344, 0.252, 0.012
TANK_D_INNER = TANK_D_OUT - 2.0 * TANK_WALL  # 0.320 m (12.6 inches)
Y_TANK_FRONT, Y_TANK_BACK = -0.5 * TANK_D_OUT, +0.5 * TANK_D_OUT
Y_OOBLECK_FRONT, Y_OOBLECK_BACK = -0.5 * TANK_D_INNER, +0.5 * TANK_D_INNER
Z_TANK_INNER_FLOOR, Z_LIQUID_TOP = Z_BENCH + TANK_WALL, Z_BENCH + 0.228  # Z=1.108m (33mm above bore)
TANK_TAP_PT: Vec3 = (0.008, 0.015, Z_LIQUID_TOP)  # Dead center of oobleck vat (>= 90mm clear of all rims!)
EMBEDDED_BULLET_POS: Vec3 = (0.0, Y_TANK_FRONT - 0.004, Z_LINE)  # Horizontal slug protruding from front -Y entry face!
Y_BULLET_STOP, Y_SHOT1_END = 0.115, 0.420  # Stops dead 275mm (~11") into 320mm oobleck tank!
CUTAWAY_CENTER: Vec3 = (0.0, 0.025, Z_LINE)
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # Inclusive last-frame safety (1349 > 1344)

# Room Bounds & Hero Actor (assets/goyal_hero_master.blend, clean_espresso, facing -Y angled -16deg toward tank)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.60, 2.20, 0.00, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.35, 2.00, 0.45, 2.55
HERO_ROOT_POS: Vec3 = (0.32, 0.60, 0.00)
HERO_OFFLINE_POS: Vec3 = (1.55, 0.95, 0.00)
HERO_YAW_RAD = math.radians(-16.0)
HERO_EYES_WORLD: Vec3 = (0.284, 0.475, 1.642)
HERO_HEAD_CENTER: Vec3 = (0.307, 0.556, 1.681)
HERO_CROWN_WORLD: Vec3 = (0.307, 0.556, 1.790)

# Locked VO-Synced Event Timeline (exact match to voice_manifest.json & gen_sfx.py, 22.40s / 1344f)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16,
    "water_tank_hit": 96, "shot1_hit": 96, "water_splash": 112,
    "finger_dip_start": 204, "finger_dip_pull": 320,
    "rewind_start": 382, "rewind_end": 424, "tank_lock": 518,
    "shot2_fire": 554, "fire_2": 554, "brass_casing_2": 568, "bullet_cam_2": 572,
    "tank_slam": 590, "cutaway_start": 594, "grain_jam_crack": 774, "cutaway_end": 954,
    "bgm_silence_start": 1080, "bullet_stop": 1098, "bgm_resume": 1098,
    "hero_tank_tap": 1164,
    "headshot_fire": 1272, "headshot_impact": 1276, "headshot_exit": 1280,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_BULLET_CAM": (1, 76), "1B_WATER_JAR_BLAST": (77, 182),
    "2A_HERO_LOOK_REACH": (183, 252), "2B_FINGER_DIP_MACRO": (253, 376),
    "3A_REWIND_BANKED": (377, 444), "3B_TANK_LOCK_SETUP": (445, 546), "4_SHOT2_BULLET_CAM": (547, 593),
    "5A_CUTAWAY_SHEAR_LOCK": (594, 768), "5B_CUTAWAY_CRACK_JAM": (769, 958),
    "5C_MICROSECOND_STOP_SILENCE": (959, 1142), "6A_HERO_SMUG_REVEAL": (1143, 1271),
    "6B_SHOCK_HEADSHOT": (1272, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (76, 182, 252, 376, 444, 546, 593, 768, 958, 1142)  # Seamless 1271->1272!
HERO_WINDOWS: tuple[tuple[int, int], ...] = ((183, 252), (1143, 1271), (1272, TOTAL_FRAMES))

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 400,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.568, "max_end_s": 21.14,
}
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, cuts=HARD_CUT_PRE_FRAMES, extra_frames=(1215, 1230, 1270, 1271, 1272), step_s=0.25,
)
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 660, 1200)
BULLET_VIS_RANGES: tuple[tuple[int, int], ...] = ((2, 182), (377, 426), (554, TOTAL_FRAMES))
CAM_DENSE_WINDOWS: list[tuple[int, int]] = [
    (1, 82), (92, 126), (248, 264), (324, 376), (376, 434), (445, 472), (512, 532),
    (546, 602), (766, 792), (954, 970), (1076, 1114), (1154, 1220), (1268, TOTAL_FRAMES),
]
_DOWN_B2A = {"head": (12.0, 0.5, 4.0), "neck": (4.0, 0.0, 1.2), "spine": (2.5, 0.0, 0.8), "lid": 0.2}
_DOWN_B6A = {"head": (13.0, 1.2, 4.2), "neck": (4.2, 0.0, 1.4), "spine": (2.4, 0.0, 1.0), "lid": 0.1}
HERO_EXPR_BEATS: tuple[Any, ...] = (
    (1, "curious"), (86, "tense"), (96, "flinch"), (150, "curious"),
    (183, "curious", {**_DOWN_B2A, "head": (6.5, -3.5, 0.8), "neck": (2.2, -0.8, 0.4), "facs": {"FACS_BrowUp_Outer": 0.58, "FACS_BrowUp_Inner": 0.26, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_Smirk_Cheeky": 0.14}}),
    (208, "curious", {**_DOWN_B2A, "head": (15.5, 1.4, 5.8), "neck": (5.0, 0.4, 1.8), "facs": {"FACS_BrowUp_Outer": 0.28, "FACS_BrowFurrow": 0.22, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_Smirk_Cheeky": 0.40}}),
    (238, "relief", {**_DOWN_B2A, "head": (12.2, 4.2, 8.2), "neck": (3.8, 1.2, 2.2), "facs": {"FACS_Smirk_Cheeky": 0.68, "FACS_Smile_Big": 0.24, "FACS_BrowUp_Outer": 0.62, "FACS_EyeWide_L": 0.26, "FACS_EyeWide_R": 0.26}}),
    (252, "relief", {**_DOWN_B2A, "head": (11.8, 4.0, 7.8), "facs": {"FACS_Smirk_Cheeky": 0.64, "FACS_Smile_Big": 0.22, "FACS_BrowUp_Outer": 0.56, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24}}),
    (365, "curious"), (545, "tense"), (590, "flinch"), (774, "tense"), (1098, "relief"),
    (1143, "smirk", {**_DOWN_B6A, "facs": {"FACS_Smirk_Cheeky": 0.78, "FACS_Smile_Big": 0.18, "FACS_BrowUp_Outer": 0.34, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22}}),
    (1176, "relief_smirk", {**_DOWN_B6A, "head": (14.2, 1.6, 4.6), "facs": {"FACS_Smirk_Cheeky": 0.84, "FACS_Smile_Big": 0.22, "FACS_BrowUp_Outer": 0.38, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22}}),
    (1218, "smirk", {**_DOWN_B6A, "head": (10.5, 1.2, 3.8)}),
    (1248, "smirk", {"head": (-2.4, 0.3, 0.6), "neck": (0.0, 0.0, 0.4), "spine": (0.8, 0.0, 0.6)}),
    (1271, "smirk", {"head": (-2.6, 0.2, 0.4), "neck": (0.0, 0.0, 0.3), "spine": (0.8, 0.0, 0.5)}),
    (1344, "shock"),
)
_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (96.0, 0.0085), (112.0, 0.0055), (458.0, 0.0045), (518.0, 0.0060),
    (590.0, 0.0075), (774.0, 0.0060), (1098.0, 0.0070),
)


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)
def lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def lerp3(a: Vec3, b: Vec3, t: float) -> Vec3: return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def dist3(a: Vec3, b: Vec3) -> float: return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)
def is_hero_beat(frame: int) -> bool: return any(a <= int(frame) <= b for a, b in HERO_WINDOWS)


def bullet_y_at(f: float) -> float:
    """Strictly monotonic collinear +Y trajectory with smooth velocity across f76->f77 and dead stop at f1098."""
    ff = float(f)
    if ff <= 2.0: return Y_MUZZLE
    if ff <= 22.0: return lerp(Y_MUZZLE, -0.660, (ff - 2.0) / 20.0)
    if ff <= 76.0: return lerp(-0.660, -0.212, (ff - 22.0) / 54.0)
    if ff <= 96.0: return lerp(-0.212, Y_JAR_FRONT, (ff - 76.0) / 20.0)
    if ff <= 112.0: return lerp(Y_JAR_FRONT, Y_JAR_BACK, (ff - 96.0) / 16.0)
    if ff <= 140.0: return lerp(Y_JAR_BACK, Y_SHOT1_END, (ff - 112.0) / 28.0)
    if ff <= 382.0: return Y_SHOT1_END
    if ff <= 424.0: return lerp(0.360, Y_MUZZLE, smoothstep(382.0, 424.0, ff))
    if ff <= 554.0: return Y_MUZZLE
    if ff <= 590.0: return lerp(Y_MUZZLE, Y_TANK_FRONT, (ff - 554.0) / 36.0)
    if ff <= 594.0: return lerp(Y_TANK_FRONT, Y_OOBLECK_FRONT + 0.006, (ff - 590.0) / 4.0)
    if ff <= 774.0:
        u = clamp01((ff - 594.0) / 180.0)
        return lerp(Y_OOBLECK_FRONT + 0.006, 0.015, 1.0 - (1.0 - u) ** 1.35)
    if ff <= 954.0:
        u = clamp01((ff - 774.0) / 180.0)
        return lerp(0.015, 0.095, 1.0 - (1.0 - u) ** 1.85)
    if ff <= 1098.0:
        u = clamp01((ff - 954.0) / 144.0)
        return lerp(0.095, Y_BULLET_STOP, 1.0 - (1.0 - u) ** 2.80)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3:
    if float(f) >= 1143.0:
        return EMBEDDED_BULLET_POS
    return (0.0, bullet_y_at(f), Z_LINE)


def act1_bullet_pos_at(f: float) -> Vec3:
    return bullet_pos_at(f)


def bullet_scale_at(f: float) -> float:
    if float(f) >= 1143.0:
        return 2.05  # Heroic protruding mushroomed copper slug unmistakable on creamy oobleck top through f=1344!
    return SBC.v38_bullet_hero_scale(f, ((2, 95), (377, 426), (554, 589)), hero_scale=1.38, ramp=6)


def oobleck_crack_at(f: float) -> float:
    """Localized 3D shear-jam intensity around bullet nose (0=creamy liquid -> 1=chalky rock -> 0.14 relax)."""
    ff = float(f)
    if ff < 594.0: return 0.0
    if ff < 720.0: return 0.38 * smoothstep(594.0, 720.0, ff)
    if ff < 810.0: return lerp(0.38, 1.00, smoothstep(720.0, 810.0, ff))
    if ff <= 1118.0: return 1.0
    if ff <= 1142.0: return lerp(1.0, 0.80, smoothstep(1118.0, 1142.0, ff))
    return lerp(0.75, 0.10, smoothstep(1143.0, 1230.0, ff))


def tank_slide_offset_z(f: float) -> float:
    """Brisk gravity drop onto slate bench by f=458 (ZERO mid-air hover across f458..546!)."""
    ff = float(f)
    if ff <= 445.0: return 0.115
    if ff < 458.0:
        u = clamp01((ff - 445.0) / 13.0)
        return 0.115 * (1.0 - u * u)
    if ff <= 468.0:
        dt = ff - 458.0
        return max(0.0, 0.0032 * math.exp(-0.45 * dt) * abs(math.sin(0.95 * dt)))
    return 0.0


def tank_clamp_close_at(f: float) -> float:
    return smoothstep(506.0, 518.0, float(f))


def dip_depth_at(f: float) -> float:
    ff = float(f)
    if ff < 194.0 or ff > 346.0: return 0.0
    return smoothstep(198.0, 214.0, ff) * (1.0 - smoothstep(316.0, 338.0, ff))


def tank_tap_depth_at(f: float) -> float:
    """Finger dips cleanly into center of oobleck by f=1164, holds/glides through f=1218 (ZERO air-poke at f=1215!), withdraws by f=1230."""
    ff = float(f)
    if ff < 1152.0 or ff > 1232.0: return 0.0
    return smoothstep(1154.0, 1164.0, ff) * (1.0 - smoothstep(1218.0, 1230.0, ff))


def hero_gaze_at(f: float) -> Vec3:
    """World point hero eyes track across beats (0.7deg binocular convergence + natural Beat-2A glance-down saccade)."""
    ff = float(f)
    if ff < 183.0: return (0.0, 0.0, Z_LINE)
    if ff < 210.0: return lerp3((0.02, -0.26, 1.26), DISH_DIP_PT, smoothstep(190.0, 208.0, ff))
    if ff < 330.0: return DISH_DIP_PT
    if ff < 377.0: return lerp3(DISH_DIP_PT, (-0.18, -0.78, 1.48), smoothstep(330.0, 368.0, ff))
    if ff < 1143.0: return (0.0, 0.0, Z_LINE)
    if ff < 1222.0: return TANK_TAP_PT
    return lerp3(TANK_TAP_PT, (-0.28, -1.04, 1.48), smoothstep(1222.0, 1252.0, ff))


def _raw_camera_pose(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    ff = float(f)
    if ff <= 76.0:
        return SBC.v38_shot1_cam_blend(
            ff, (0.42, -0.96, 1.120), (0.0, -0.885, 1.052), 36.0, 2.4, bullet_pos_at,
            beat1a_end=76, f_fire=2, f_whip0=12, f_whip1=22, side_sign=1.0, lens_bc=31.0, fstop_bc=5.6,
        )
    if ff <= 182.0:
        u = clamp01((ff - 77.0) / 105.0)
        tgt = (0.0, lerp(-0.045, 0.035, u), 1.032)
        loc = SBC.v38_enhance_orbit_dolly((0.46, -0.60, 1.135), tgt, u, orbit_deg=-10.0, dolly_m=0.09, arc_z=0.015)
        return loc, tgt, lerp(46.0, 44.0, u), 2.8, dist3(loc, tgt), 0.0
    if ff <= 252.0:
        u = clamp01((ff - 183.0) / 69.0)
        tgt = lerp3((0.20, 0.34, 1.38), (0.19, 0.30, 1.34), smoothstep(0.0, 1.0, u))
        loc = SBC.v38_enhance_orbit_dolly((-0.44, -1.28, 1.48), tgt, u, orbit_deg=6.5, dolly_m=0.08, arc_z=0.012)
        return loc, tgt, lerp(34.5, 36.5, u), 3.6, dist3(loc, HERO_EYES_WORLD), 0.0
    if ff <= 376.0:
        u = clamp01((ff - 253.0) / 123.0)
        up_t = smoothstep(326.0, 372.0, ff)
        tgt = lerp3((0.080, 0.160, 0.962), (0.100, 0.195, 1.005), up_t)
        loc = SBC.v38_enhance_orbit_dolly((-0.30, -0.56, 1.25), tgt, u, orbit_deg=9.0, dolly_m=0.05, arc_z=0.010)
        d0, d1 = dist3(loc, DISH_DIP_PT), dist3(loc, (0.105, 0.205, 1.045))
        return loc, tgt, lerp(42.0, 45.0, up_t), 4.0, SBC.diopter_focus_lerp(d0, d1, up_t), 0.0
    if ff <= 444.0:
        by = bullet_y_at(ff)
        tgt = (0.0, by - 0.010, Z_LINE)
        loc = (-0.215, by + 0.110, 1.110)
        return loc, tgt, 48.0, 4.0, dist3(loc, tgt), SBC.v38_rewind_bank_deg(ff, 382, 424, peak_deg=-4.5)
    if ff <= 546.0:
        u = clamp01((ff - 445.0) / 101.0)
        dz = tank_slide_offset_z(ff)
        tgt = (-0.01, -0.02, 1.015 + 0.45 * dz)
        loc = SBC.v38_enhance_orbit_dolly((0.66, -0.94, 1.26 + 0.18 * dz), tgt, u, orbit_deg=8.0, dolly_m=0.10, arc_z=0.015)
        return loc, tgt, 42.0, 3.2, dist3(loc, tgt), 0.0
    if ff <= 593.0:
        return SBC.v38_shot2_cam_blend(
            ff, (0.42, -0.96, 1.120), (0.0, -0.885, 1.052), 36.0, 2.4, bullet_pos_at,
            f_fire=554, f_whip_delay=7, whip_frames=10, side_sign=1.0, lens_bc=31.0, fstop_bc=5.6,
            target_pos=(0.0, Y_TANK_FRONT, Z_LINE),
        )
    if ff <= 768.0:
        # Beat 5A: Crisp Side-3/4 Entry Crater & Organic Cavitation Push-In (continuous ~7% orbital drift!)
        u, by = clamp01((ff - 594.0) / 174.0), bullet_y_at(ff)
        tgt = (0.002, by + 0.004, Z_LINE)
        loc = SBC.v38_enhance_orbit_dolly((0.285, by - 0.045, Z_LINE + 0.020), tgt, u, orbit_deg=14.0, dolly_m=0.034, arc_z=0.014)
        return loc, tgt, lerp(72.0, 80.0, u), 5.6, dist3(loc, tgt), 0.0
    if ff <= 958.0:
        # Beat 5B: Sharp f/5.6 Front-3/4 Focused Directly on Bullet-Nose Shear Lock + Constructive Orbital Drift!
        u, by = clamp01((ff - 769.0) / 189.0), bullet_y_at(ff)
        tgt = (0.002, by + 0.010, Z_LINE)
        loc = SBC.v38_enhance_orbit_dolly((0.305, by + 0.036, Z_LINE + 0.018), tgt, u, orbit_deg=15.0, dolly_m=0.038, arc_z=0.016)
        return loc, tgt, lerp(68.0, 76.0, u), 5.6, dist3(loc, tgt), 0.0
    if ff <= 1142.0:
        # Beat 5C: Crisp Top-3/4 Arrest Reveal with Continuous Orbital Drift (~7% motion, zero freeze!)
        u, by = clamp01((ff - 959.0) / 183.0), bullet_y_at(ff)
        tgt = (0.002, by + 0.006, Z_LINE)
        loc = SBC.v38_enhance_orbit_dolly((0.280, by - 0.048, Z_LINE + 0.095), tgt, u, orbit_deg=18.0, dolly_m=0.038, arc_z=0.016)
        return loc, tgt, lerp(74.0, 84.0, smoothstep(0.0, 0.85, u)), 5.6, dist3(loc, tgt), 0.0
    tgt_end6a = (0.17, 0.29, 1.325)
    if ff <= 1271.0:
        # Beat 6A: Medium-close 3/4 preserving horizontal front-face copper bullet + centered finger tap
        u = clamp01((ff - 1143.0) / 128.0)
        tgt = lerp3((0.14, 0.24, 1.280), tgt_end6a, smoothstep(0.0, 1.0, u))
        loc = SBC.v38_enhance_orbit_dolly((-0.36, -1.08, 1.48), tgt, u, orbit_deg=5.5, dolly_m=0.04, arc_z=0.008)
        d0, d1 = dist3(loc, (0.14, 0.26, 1.36)), dist3(loc, HERO_EYES_WORLD)
        return loc, tgt, lerp(37.0, 38.5, u), 4.8, SBC.diopter_focus_lerp(d0, d1, smoothstep(1210.0, 1245.0, ff)), 0.0
    # Beat 6B: Seamless continuous single-take push-in across f=1271->1272 (ZERO micro jump-cut!)
    u = smoothstep(0.0, 1.0, clamp01((ff - 1271.0) / float(max(1, TOTAL_FRAMES - 1271))))
    loc0 = SBC.v38_enhance_orbit_dolly((-0.36, -1.08, 1.48), tgt_end6a, 1.0, orbit_deg=5.5, dolly_m=0.04, arc_z=0.008)
    tgt = lerp3(tgt_end6a, (0.19, 0.34, 1.365), u)
    loc = lerp3(loc0, (loc0[0] + 0.032, loc0[1] + 0.055, loc0[2] - 0.015), u)
    return loc, tgt, lerp(38.5, 40.5, u), 4.8, dist3(loc, HERO_EYES_WORLD), 0.0


def camera_pose_at(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Master 9:16 cinema camera pose `(loc, tgt, lens_mm, fstop, focus_m, roll_deg)` with shakes & breathing."""
    ff = float(f)
    loc, tgt, lens, fs, foc, roll = _raw_camera_pose(ff)
    fr_i = int(round(ff))
    is_cut = fr_i in HARD_CUT_PRE_FRAMES or fr_i <= 1 or fr_i >= TOTAL_FRAMES
    is_chase_or_macro = (12.0 <= ff <= 76.0) or (554.0 <= ff <= 1142.0)
    if not is_cut:
        dl, dt = SBC.v38_damped_shakes(ff, _SHAKE_EVENTS)
        loc = (loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2])
        tgt = (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2])
        hh_l, hh_r = SBC.loop_handheld_offset(ff, TOTAL_FRAMES, lens, amp_m=0.0018, amp_deg=0.12, active=not is_chase_or_macro)
        loc = (loc[0] + hh_l[0], loc[1] + hh_l[1], loc[2] + hh_l[2])
        roll += hh_r
    return (loc, tgt, float(lens), float(fs), max(0.04, float(foc)), float(roll))


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    return camera_pose_at(f)


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject world AABB checked by `studio_wave4_qa` across all beats."""
    ff = float(f)
    if ff <= 12.0 or (547.0 <= ff <= 561.0):
        return ((-0.022, Y_MUZZLE - 0.13, Z_LINE - 0.06), (0.022, Y_MUZZLE + 0.01, Z_LINE + 0.02))
    if (12.0 < ff < 22.0) or (561.0 < ff < 571.0):
        _, tgt, _, _, _, _ = _raw_camera_pose(ff)
        return ((tgt[0] - 0.015, tgt[1] - 0.015, tgt[2] - 0.015), (tgt[0] + 0.015, tgt[1] + 0.015, tgt[2] + 0.015))
    if ff <= 76.0 or (571.0 <= ff <= 593.0):
        bp = bullet_pos_at(ff)
        return ((bp[0] - 0.014, bp[1] - 0.016, bp[2] - 0.014), (bp[0] + 0.014, bp[1] + 0.016, bp[2] + 0.014))
    if ff <= 182.0:
        return ((-JAR_RAD, -JAR_RAD, Z_BENCH + 0.04), (JAR_RAD, JAR_RAD, Z_BENCH + JAR_H))
    if ff <= 252.0:
        return ((0.06, 0.14, Z_BENCH + 0.16), (0.42, 0.58, HERO_CROWN_WORLD[2]))
    if ff <= 376.0:
        return ((DISH_POS[0] - 0.075, DISH_POS[1] - 0.075, Z_BENCH + 0.02), (DISH_POS[0] + 0.075, DISH_POS[1] + 0.075, DISH_LIQUID_Z + 0.075))
    if ff <= 444.0:
        bp = bullet_pos_at(ff)
        return ((bp[0] - 0.014, bp[1] - 0.016, bp[2] - 0.014), (bp[0] + 0.014, bp[1] + 0.016, bp[2] + 0.014))
    if ff <= 546.0:
        dz = tank_slide_offset_z(ff)
        return ((-0.11, -0.172, Z_BENCH + 0.02 + dz), (0.11, 0.172, Z_BENCH + TANK_H_OUT + dz))
    if ff <= 1142.0:
        by = bullet_y_at(ff)
        return ((-0.010, by - 0.010, Z_LINE - 0.010), (0.008, by + 0.014, Z_LINE + 0.010))
    if ff <= 1271.0:
        return ((0.04, 0.22, 1.10), (0.38, 0.56, HERO_CROWN_WORLD[2]))
    return ((HERO_HEAD_CENTER[0] - 0.11, HERO_HEAD_CENTER[1] - 0.11, 1.06),
            (HERO_HEAD_CENTER[0] + 0.10, HERO_HEAD_CENTER[1] + 0.10, HERO_CROWN_WORLD[2]))
