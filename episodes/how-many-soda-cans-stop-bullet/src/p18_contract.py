"""p18_contract.py — Pure-Python V1 SSOT for S3-18 `how-many-soda-cans-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-soda-cans-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1440, 24.00, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked S3-18 Outdoor Shooting Bench, GOYAL S MO ZEV/TTI Glock 9mm & 12-Can Ballistic Geometry
Z_TABLE_TOP = 0.900
CAN_RAD, CAN_DIAM, CAN_HEIGHT, CAN_PITCH = 0.0330, 0.0660, 0.1220, 0.0680  # 12oz 355mL aluminum can
N_CANS = 12
Z_LINE = Z_TABLE_TOP + CAN_HEIGHT * 0.5  # 0.961m (exact mid-height of sealed 12oz cans!)
Z_CAN_FLOOR = Z_TABLE_TOP + 0.012        # 0.912m (dropped dead bullet resting inside Can #11 base)

Y_MUZZLE = -1.100
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # +X muzzle rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.283, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: Vec3 = (0.0093, Y_MUZZLE - 0.071, Z_LINE - 0.0005)
BRAND_HALF_Y = 0.030

Y_CAN_FIRST_FRONT = 0.000
Y_CAN1_CENTER = Y_CAN_FIRST_FRONT + CAN_RAD                       # 0.033m
Y_CAN9_BACK = Y_CAN_FIRST_FRONT + 8.0 * CAN_PITCH + CAN_DIAM      # 0.610m
Y_CAN10_BACK = Y_CAN_FIRST_FRONT + 9.0 * CAN_PITCH + CAN_DIAM     # 0.678m
Y_CAN11_FRONT = Y_CAN_FIRST_FRONT + 10.0 * CAN_PITCH              # 0.680m
Y_CAN11_CENTER = Y_CAN11_FRONT + CAN_RAD                          # 0.713m
Y_CAN11_BACK = Y_CAN11_FRONT + CAN_DIAM                           # 0.746m
Y_BULLET_STOP = Y_CAN11_BACK - 0.008                              # 0.738m (dead stop inside Can #11!)
Y_CAN12_FRONT = Y_CAN_FIRST_FRONT + 11.0 * CAN_PITCH              # 0.748m (intact & sealed!)
Y_CAN12_CENTER = Y_CAN12_FRONT + CAN_RAD                          # 0.781m
Y_CAN12_BACK = Y_CAN12_FRONT + CAN_DIAM                           # 0.814m
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.036, 1  # 72mm circular optical X-ray portal on +X side

TABLE_X_HALF, TABLE_Y_MIN, TABLE_Y_MAX = 0.420, -0.220, 1.020
HERO_TORSO_WORLD: Vec3 = (0.0, 1.320, 1.240)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.280, 1.570)
HERO_EYES_WORLD: Vec3 = (0.0, 1.210, 1.560)
HERO_NOSE_WORLD: Vec3 = (0.0, 1.190, 1.520)
HERO_CROWN_Z = 1.710
HERO_CROWN_WORLD: Vec3 = (0.0, 1.280, HERO_CROWN_Z)

# VO-Locked V1 Event Timeline & 10-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "can1_hit": 204, "can_burst_start": 294, "can9_burst": 414,
    "rewind_start": 436, "rewind_end": 526,
    "shot2_fire": 540, "brass_casing_2": 554, "bullet_cam_2": 558,
    "can1_reentry": 624, "xray_start": 640, "xray_mid": 882, "xray_end": 1008,
    "can11_entry": 1024,
    "bgm_silence_start": 1119, "bullet_stop": 1131, "bgm_resume": 1137,  # exact 18f = 300.0ms silence
    "bullet_drop_floor": 1164,
    "can12_hero": 1186, "payoff_cut": 1255, "hero_blink": 1344, "drip_nose": 1368,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 84),
    "1B_TWELVE_CANS_LINEUP": (85, 288),
    "1C_NINE_CANS_EXPLODE": (289, 432),
    "2_REWIND_TRACK": (433, 536),
    "3_BULLET_CAM_ENTRY": (537, 636),
    "4A_XRAY_SHOCKWAVE": (637, 882),
    "4B_XRAY_MUSHROOM_DRAG": (883, 1014),
    "5_CAN11_DEAD_STOP": (1015, 1182),
    "6A_CAN12_SEALED": (1183, 1254),
    "6B_DRENCHED_HERO_PAYOFF": (1255, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (84, 288, 432, 536, 636, 882, 1014, 1182, 1254)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573, "max_end_s": 22.65,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 48 frames (every 0.5s across 24.0s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 204, 294, 344, 384, 414, 436, 484, 526, 542,
    588, 624, 642, 740, 882, 954, 1024, 1126, 1131, 1164, 1196,
]  # 23 exact action-peak frames -> 48 + 23 = 71 QA frames total!
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 750, 1290)


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return float(a) + (float(b) - float(a)) * float(t)


def _lv(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))


def can_center_y(idx: int) -> float:
    """World Y center of soda can `idx` (`0..11`, front-to-back)."""
    i = max(0, min(N_CANS - 1, int(idx)))
    return Y_CAN_FIRST_FRONT + CAN_RAD + float(i) * CAN_PITCH


def can_pos(idx: int) -> Vec3:
    """Resting world position `(0.0, y, Z_TABLE_TOP)` of soda can `idx` (`0..11`)."""
    return (0.0, can_center_y(idx), Z_TABLE_TOP)


def can_hit_frame_pass1(idx: int) -> float:
    """Exact frame when Shot 1 hits can `idx` (`0..8` explode in domino chain `f204..414`)."""
    i = max(0, min(N_CANS - 1, int(idx)))
    if i == 0:
        return float(EV["can1_hit"])
    return _lerp(float(EV["can_burst_start"]), float(EV["can9_burst"]), (i - 1) / 7.0) if i <= 8 else 420.0 + (i - 8) * 8.0


def can_burst_weight(idx: int, f: float) -> float:
    """Can detonation progress `[0..1]`: erupts in Pass 1, rewinds cleanly to `0`, then erupts in Pass 2 X-ray."""
    i, ff = max(0, min(N_CANS - 1, int(idx))), float(f)
    if i == 11:
        return 0.0  # Can #12 stays 100% sealed!
    if ff < float(EV["rewind_start"]):
        if i > 8:
            return 0.0
        fh = can_hit_frame_pass1(i)
        return 0.0 if ff < fh else smoothstep(fh, fh + 22.0, ff)
    if ff <= float(EV["rewind_end"]):
        if i > 8:
            return 0.0
        u_rev = smoothstep(float(EV["rewind_start"]), float(EV["rewind_end"]), ff)
        return clamp01(1.0 - smoothstep(0.0, 0.92, u_rev + (8 - i) * 0.06 - 0.25))
    if ff < float(EV["can1_reentry"]):
        return 0.0
    can_y = can_center_y(i)
    by = _bullet_y_at(ff)
    if i == 10:
        return 0.35 * smoothstep(Y_CAN11_FRONT, Y_BULLET_STOP, by)
    return 0.0 if by < can_y - 0.015 else smoothstep(can_y - 0.015, can_y + 0.065, by)


def bullet_flatten_at(f: float) -> float:
    """9mm copper-lead mushrooming/flattening factor `[0..1]` across Cans #1..#11 in Pass 2."""
    ff = float(f)
    if ff < float(EV["can1_reentry"]):
        return 0.0
    return clamp01(smoothstep(float(EV["can1_reentry"]), float(EV["bullet_stop"]), ff) ** 1.15)


def xray_weight_at(f: float) -> float:
    """72mm circular optical X-ray portal visibility weight across Beat 4A..4B."""
    ff = float(f)
    return clamp01(smoothstep(float(EV["xray_start"]) - 4.0, float(EV["xray_start"]) + 2.0, ff)
                   * (1.0 - smoothstep(float(EV["xray_end"]), float(EV["xray_end"]) + 6.0, ff)))


def is_rewind_frame(f: float) -> bool:
    return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])


def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m) on `shot1_fire=2` and `shot2_fire=540`."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 5.0, 28.0), (float(EV["shot2_fire"]), float(EV["shot2_fire"]) + 3.0, float(EV["shot2_fire"]) + 24.0)):
        if f0 <= ff < fe:
            return -0.036 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180),
    (8.0, 84.0, Y_MUZZLE + 0.180, -0.460),
    (84.0, 204.0, -0.460, Y_CAN_FIRST_FRONT),
    (204.0, 294.0, Y_CAN_FIRST_FRONT, can_center_y(1)),
    (294.0, 414.0, can_center_y(1), Y_CAN9_BACK),
    (414.0, 432.0, Y_CAN9_BACK, Y_CAN10_BACK),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (436.0, 468.0, Y_CAN10_BACK, can_center_y(4)),
    (468.0, 498.0, can_center_y(4), Y_CAN_FIRST_FRONT),
    (498.0, 526.0, Y_CAN_FIRST_FRONT, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_CAN_FIRST_FRONT - Y_MUZZLE) / float(EV["can1_reentry"] - EV["shot2_fire"])
_HYDRO_DRAG_POW = 1.75


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff < 436.0:
        return Y_CAN10_BACK
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff < float(EV["shot2_fire"]):
        return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(526.0, 536.0, ff))
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["can1_reentry"]), float(EV["bullet_stop"])
    if ff <= f_ent:
        return Y_MUZZLE + _SHOT2_AIR_V * (ff - f_s2)
    if ff <= f_stp:
        u = clamp01((ff - f_ent) / (f_stp - f_ent))
        return Y_CAN_FIRST_FRONT + (Y_BULLET_STOP - Y_CAN_FIRST_FRONT) * (1.0 - (1.0 - u) ** _HYDRO_DRAG_POW)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3:
    """Deterministic world-space 9mm FMJ position: flies along `Z_LINE`, then drops dead inside Can #11."""
    ff = float(f)
    z = Z_LINE
    if ff > float(EV["bullet_stop"]):
        u_drop = smoothstep(float(EV["bullet_stop"]), float(EV["bullet_drop_floor"]), ff)
        z = _lerp(Z_LINE, Z_CAN_FLOOR, u_drop * u_drop)
    return (0.0, _bullet_y_at(ff), z)


def bullet_visible_at(f: float) -> bool:
    ff = float(f)
    return (2.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= 1254.0)


def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """10-beat S3-18 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    bx, by, bz = bullet_pos_at(ff)

    if ff <= 84.0:  # 1A: ZEV/TTI Glock 9mm macro live-fire + GOYAL S MO embossed slide
        u = (ff - 1.0) / 83.0
        k = math.exp(-(ff - 2.0) * 0.42) * math.sin((ff - 2.0) * 2.5) if 2.0 <= ff <= 16.0 else 0.0
        loc = (_lerp(0.98, 0.92, u), _lerp(-1.50, -1.44, u) - 0.004 * k, _lerp(0.95, 0.96, u) + 0.005 * k)
        tgt = (0.0, _lerp(-1.148, -1.175, u), _lerp(0.925, 0.930, u) + 0.002 * k)
        return (loc, tgt, _lerp(58.0, 62.0, u), 1.4, math.dist(loc, (0.0, -1.168, 0.945)), 0.0)
    if ff <= 288.0:  # 1B: Front-3/4 stakes down 12 gleaming sealed soda cans + hero behind Can #12
        return _lin_cam((ff - 85.0) / 203.0, (1.14, -1.24, 1.40), (1.08, -1.14, 1.38), (0.0, 0.44, 1.15), (0.0, 0.46, 1.16), 24.0, 26.0, 1.2, 1.2, (0.0, 0.36, Z_LINE))
    if ff <= 432.0:  # 1C: Dynamic side-3/4 domino explosions of Cans #1..#9 like tiny grenades
        return _lin_cam((ff - 289.0) / 143.0, (1.60, -0.14, 1.20), (1.56, 0.20, 1.22), (0.0, 0.30, 1.06), (0.0, 0.36, 1.08), 24.0, 25.5, 1.3, 1.3, (0.0, 0.35, 1.00))
    if ff <= 536.0:  # 2: Coaxial high-speed rewind tracking bullet & imploding soda back to Glock muzzle
        u = (ff - 433.0) / 103.0
        y_tgt = max(-1.180, min(Y_CAN10_BACK, by - 0.08 * (u ** 1.3)))
        loc = (_lerp(1.48, 1.04, u), max(-1.58, min(0.10, y_tgt - 0.72)), _lerp(1.14, 0.98, u))
        tgt = (0.0, y_tgt, Z_LINE)
        return (loc, tgt, _lerp(28.0, 46.0, u), 8.0, math.dist(loc, (0.0, by, Z_LINE)), -3.0 * math.sin(math.pi * u))
    if ff <= 636.0:  # 3: Shot 2 -> locked 3/4 side-profile Bullet-Cam clearing Can #1 cleanly!
        lock_loc: Vec3 = (0.175, by - 0.195, Z_LINE + 0.042)
        lock_tgt: Vec3 = (-0.008, by + 0.020, Z_LINE - 0.006)
        if ff < 558.0:
            w, u0 = smoothstep(540.0, 558.0, ff), clamp01((ff - 537.0) / 3.0)
            loc = _lv((_lerp(0.68, 0.65, u0), _lerp(-1.54, -1.52, u0), Z_LINE + 0.02), lock_loc, w)
            tgt = _lv((0.0, _lerp(-1.17, -1.15, u0), Z_LINE - 0.02), lock_tgt, w)
            return (loc, tgt, _lerp(42.0, 52.0, w), _lerp(11.0, 14.0, w), math.dist(loc, (0.0, by, Z_LINE)), 0.0)
        return (lock_loc, lock_tgt, 52.0, 14.0, math.dist(lock_loc, (0.0, by, Z_LINE)), 0.0)
    if ff <= 882.0:  # 4A: Hero Money-Shot 72mm optical X-ray portal across Cans #1..#6 (radial shockwaves)
        u = (ff - 637.0) / 245.0
        d_x, lens_mm = _lerp(0.640, 0.600, u), _lerp(96.0, 104.0, u)
        return ((d_x, by, Z_LINE), (0.0, by, Z_LINE), lens_mm, _lerp(18.0, 22.0, u), d_x, 0.0)
    if ff <= 1014.0:  # 4B: Macro X-ray tracking decelerating flattened slug across Cans #7..#10
        u = (ff - 883.0) / 131.0
        d_x, lens_mm = _lerp(0.580, 0.520, u), _lerp(106.0, 118.0, u)
        return ((d_x, by, Z_LINE), (0.0, by, Z_LINE), lens_mm, 22.0, d_x, 0.0)
    if ff <= 1182.0:  # 5: Macro cutaway on Can #11 & Can #12 -> 300ms silence -> flattened slug drops dead!
        u = (ff - 1015.0) / 167.0
        loc = (_lerp(0.58, 0.54, u), _lerp(0.68, 0.70, u), _lerp(1.005, 0.990, u))
        tgt = (0.0, _lerp(0.742, 0.748, u), _lerp(0.954, 0.946, u))
        return (loc, tgt, _lerp(44.0, 48.0, u), 11.0, math.dist(loc, (0.0, Y_BULLET_STOP, bz)), 0.0)
    if ff <= 1254.0:  # 6A: Crisp rack-focus macro onto glistening sealed Can #12
        return _lin_cam((ff - 1183.0) / 71.0, (0.45, 0.58, 1.02), (0.41, 0.61, 1.01), (0.0, Y_CAN12_CENTER, 0.935), (0.0, Y_CAN12_CENTER, 0.938), 46.0, 50.0, 4.0, 3.5, (0.0, Y_CAN12_CENTER, Z_LINE))
    # 6B: Front-3/4 pull-back (~26 deg off -Y face normal) -> hero holding Can #12 drenched in sticky soda!
    return _lin_cam((ff - 1255.0) / 185.0, (0.56, 0.14, 1.56), (0.52, 0.20, 1.54), (0.0, 1.24, 1.43), (0.0, 1.24, 1.44), 38.5, 41.0, 1.4, 1.2, HERO_EYES_WORLD)


camera_pose = camera_pose_tuple


def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}


def dof_dist_at(f: float) -> float:
    return camera_pose_tuple(f)[4]


def dof_fstop_at(f: float) -> float:
    return camera_pose_tuple(f)[3]


def focus_distance_at(f: float, cam_loc: Vec3, tgt: Vec3) -> float:
    return camera_pose_tuple(f)[4]


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff = float(f)
    _, by, bz = bullet_pos_at(ff)
    if ff <= 84.0:
        return ((-0.015, Y_GUN_REAR, 0.840), (0.015, Y_MUZZLE + 0.015, 0.985))
    if ff <= 288.0:
        return ((-0.120, Y_CAN_FIRST_FRONT, Z_TABLE_TOP), (0.120, Y_CAN12_BACK, HERO_CROWN_Z))
    if ff <= 432.0:
        return ((-0.160, Y_CAN_FIRST_FRONT, Z_TABLE_TOP), (0.160, Y_CAN10_BACK, Z_TABLE_TOP + 0.420))
    if ff <= 536.0:
        return ((-0.045, by - 0.045, Z_LINE - 0.045), (0.045, by + 0.045, Z_LINE + 0.045))
    if ff <= 636.0:
        if ff <= 544.0:
            return ((-0.015, Y_GUN_REAR, 0.845), (0.015, max(Y_MUZZLE, by), 0.985))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 1014.0:
        return ((-0.015, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.015, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1182.0:
        return ((-CAN_RAD, Y_CAN11_FRONT, Z_TABLE_TOP), (CAN_RAD, Y_CAN12_BACK, Z_TABLE_TOP + CAN_HEIGHT))
    if ff <= 1254.0:
        return ((-CAN_RAD, Y_CAN12_FRONT, Z_TABLE_TOP), (CAN_RAD, Y_CAN12_BACK, Z_TABLE_TOP + CAN_HEIGHT))
    return ((-0.140, 1.160, 1.240), (0.140, 1.360, HERO_CROWN_Z))


if __name__ == "__main__":
    assert SLUG == "how-many-soda-cans-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1440 and AUDIO_VERSION == "v1"
    assert N_CANS == 12 and abs(Y_CAN12_BACK - 0.814) < 1e-6 and Y_BULLET_STOP < Y_CAN11_BACK < Y_CAN12_FRONT
    assert len(QA_HERO_FRAMES) == 71 and EV["bgm_resume"] - EV["bgm_silence_start"] == 18
    assert can_burst_weight(11, 1440) == 0.0 and bullet_flatten_at(EV["bullet_stop"]) == 1.0
    assert abs(bullet_pos_at(4)[1] - (Y_MUZZLE + 0.060)) < 1e-6 and abs(bullet_pos_at(EV["bullet_drop_floor"])[2] - Z_CAN_FLOOR) < 1e-6
    print(f"[p18_contract V1 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | 12 cans Y=[{Y_CAN_FIRST_FRONT:.3f},{Y_CAN12_BACK:.3f}] | qa={len(QA_HERO_FRAMES)}")
