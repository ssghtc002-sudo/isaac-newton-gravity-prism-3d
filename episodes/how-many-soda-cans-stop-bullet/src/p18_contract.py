"""p18_contract.py — Pure-Python V6 SSOT for S3-18 `how-many-soda-cans-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-soda-cans-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1344, 22.40, 1080, 1920
AUDIO_VERSION = "v6"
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

# VO-Locked V6 Event Timeline & 11-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "can1_hit": 204, "can_burst_start": 294, "can9_burst": 414,
    "rewind_start": 436, "rewind_end": 526,
    "shot2_fire": 540, "brass_casing_2": 554, "bullet_cam_2": 558,
    "can1_reentry": 624, "xray_start": 640, "xray_mid": 882, "xray_end": 1008,
    "can11_entry": 1024,
    "bgm_silence_start": 1119, "bullet_stop": 1131, "bgm_resume": 1137,  # exact 18f = 300.0ms silence
    "bullet_drop_floor": 1164,
    "can12_hero": 1186, "payoff_cut": 1255,
    "headshot_fire": 1264, "headshot_impact": 1268, "headshot_exit": 1272,
    "hero_blink": 1308, "drip_nose": 1326,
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
    "6B_DRENCHED_HERO_PAYOFF": (1255, 1263),
    "6C_SHOCK_HEADSHOT_CAN_BOOM": (1264, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (84, 288, 432, 536, 636, 882, 1014, 1182, 1254)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573, "max_end_s": 20.95,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 44 frames (every 0.5s across 22.4s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 204, 294, 344, 384, 414, 436, 484, 526, 542,
    588, 624, 642, 740, 882, 954, 1024, 1126, 1131, 1164, 1196, 1265, 1270, 1326, 1344,
]  # 27 action-peak & V6 headshot frames -> 44 + 27 = 71 QA frames total, all <= 1344!
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 750, 1200)


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def can_center_y(idx: int) -> float:
    """World Y center of soda can `idx` (`0..11`, front-to-back)."""
    return Y_CAN_FIRST_FRONT + CAN_RAD + float(max(0, min(N_CANS - 1, int(idx)))) * CAN_PITCH


def can_pos(idx: int) -> Vec3:
    """Resting world position `(0.0, y, Z_TABLE_TOP)` of soda can `idx` (`0..11`)."""
    return (0.0, can_center_y(idx), Z_TABLE_TOP)


def can_hit_frame_pass1(idx: int) -> float:
    """Exact frame when Shot 1 hits can `idx` (`0..8` staggered domino chain: Cans #1-3 erupting by f294, Can #9 @ f414)."""
    i = max(0, min(N_CANS - 1, int(idx)))
    if i == 0: return float(EV["can1_hit"])
    if i == 1: return 256.0
    if i == 2: return 278.0
    return _lerp(float(EV["can_burst_start"]), float(EV["can9_burst"]), (i - 3) / 5.0) if i <= 8 else 420.0 + (i - 8) * 8.0


def can_burst_weight(idx: int, f: float) -> float:
    """Can detonation progress `[0..1]`: erupts in Pass 1, rewinds cleanly to `0`, then erupts in Pass 2 X-ray."""
    i, ff = max(0, min(N_CANS - 1, int(idx))), float(f)
    if i == 11: return 0.0  # Can #12 stays 100% sealed!
    if ff < float(EV["rewind_start"]):
        if i > 8: return 0.0
        fh = can_hit_frame_pass1(i)
        return 0.0 if ff < fh else smoothstep(fh, fh + 22.0, ff)
    if ff <= float(EV["rewind_end"]):
        if i > 8: return 0.0
        u_rev = smoothstep(float(EV["rewind_start"]), float(EV["rewind_end"]), ff)
        return clamp01(1.0 - smoothstep(0.0, 0.92, u_rev + (8 - i) * 0.06 - 0.25))
    if ff < float(EV["can1_reentry"]): return 0.0
    can_y, by = can_center_y(i), _bullet_y_at(ff)
    if i == 10: return 0.35 * smoothstep(Y_CAN11_FRONT, Y_BULLET_STOP, by)
    return 0.0 if by < can_y - 0.015 else smoothstep(can_y - 0.015, can_y + 0.065, by)


def bullet_flatten_at(f: float) -> float:
    """9mm copper-lead mushrooming/flattening factor `[0..1]` across Cans #1..#11 in Pass 2."""
    ff = float(f)
    return 0.0 if ff < float(EV["can1_reentry"]) else clamp01(smoothstep(float(EV["can1_reentry"]), float(EV["bullet_stop"]), ff) ** 1.15)


def xray_weight_at(f: float) -> float:
    """72mm circular optical X-ray portal visibility weight across Beat 4A..4B."""
    ff = float(f)
    return clamp01(smoothstep(float(EV["xray_start"]) - 4.0, float(EV["xray_start"]) + 2.0, ff)
                   * (1.0 - smoothstep(float(EV["xray_end"]), float(EV["xray_end"]) + 6.0, ff)))


def is_rewind_frame(f: float) -> bool: return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])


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
    return (2.0 <= ff <= 84.0) or (199.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= 1254.0)


_HERO_SCALE_WINS: tuple[tuple[int, int], ...] = ((2, 84), (433, 536), (540, 636))
_IMPACT_SHAKES: tuple[tuple[float, float], ...] = (
    (float(EV["can1_hit"]), 0.012), (float(EV["can_burst_start"]), 0.008), (float(EV["can9_burst"]), 0.008),
    (float(EV["bullet_stop"]), 0.0045), (float(EV["bullet_drop_floor"]), 0.0030), (float(EV["headshot_impact"]), 0.010),
)


def bullet_hero_scale_at(f: float) -> float:
    """V6: 1.38x Shot-1/Rewind, 1.70x BIG HEROIC bullet across post-9s teardown (f540..1014), 1.48x Can-11 cutaway."""
    ff = float(f)
    if 540.0 <= ff <= 1014.0:
        return _lerp(1.0, 1.70, smoothstep(540.0, 548.0, ff))
    if 1014.0 < ff <= 1182.0:
        return _lerp(1.70, 1.48, smoothstep(1014.0, 1020.0, ff))
    return SBC.v38_bullet_hero_scale(ff, ((2, 84), (433, 536)), hero_scale=1.38)


def _add3(a: Vec3, b: Vec3) -> Vec3: return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _orbit_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, odeg: float, dm: float, az: float,
    foc: Vec3 | None = None, sh: tuple[Vec3, Vec3] = ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
) -> tuple[Vec3, Vec3, float, float, float, float]:
    tgt = _lv(t0, t1, u)
    loc = _add3(SBC.v38_enhance_orbit_dolly(_lv(l0, l1, u), tgt, u, orbit_deg=odeg, dolly_m=dm, arc_z=az), sh[0])
    tgt_s = _add3(tgt, sh[1])
    return (loc, tgt_s, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt_s if foc is None else foc), 0.0)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """11-beat S3-18 V6 9:16 cinema choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    _, by, bz = bullet_pos_at(ff)
    sh = SBC.v38_damped_shakes(ff, _IMPACT_SHAKES)

    if ff <= 84.0:  # 1A: Zero-gap V38 Shot 1 (f1..12 full Glock+RansomRest -> f12..22 whip -> f22..84 f/7.1 Hero Bullet-Cam)
        return SBC.v38_shot1_cam_blend(
            ff, (1.14, -1.58, 0.942), (0.0, -1.192, 0.922), 45.0, 1.8,
            bullet_pos_at, 84, f_fire=2, f_whip0=12, f_whip1=22, fstop_bc=7.1, side_off=0.056, back_off=0.154,
        )
    if ff <= 288.0:  # 1B: Sweeping front-3/4 orbit down 12 sealed cans + hero behind Can #12 + can1_hit shake
        return _orbit_cam((ff - 85.0) / 203.0, (1.14, -1.24, 1.40), (1.08, -1.14, 1.38), (0.0, 0.44, 1.15), (0.0, 0.46, 1.16), 24.0, 26.0, 1.2, 1.2, 8.0, 0.18, 0.024, (0.0, 0.36, Z_LINE), sh)
    if ff <= 432.0:  # 1C: Dynamic side-3/4 orbit across exploding Cans #1..#9
        return _orbit_cam((ff - 289.0) / 143.0, (1.60, -0.14, 1.20), (1.56, 0.20, 1.22), (0.0, 0.30, 1.06), (0.0, 0.36, 1.08), 24.0, 25.5, 1.3, 1.3, 9.0, 0.20, 0.025, (0.0, 0.35, 1.00), sh)
    if ff <= 536.0:  # 2: Coaxial rewind framing full 12-can row inside |NDC X|<=0.84 (-4.5 deg bank) then tracking to Glock+Rest
        u_can, w_gun = smoothstep(433.0, 492.0, ff), smoothstep(488.0, 508.0, ff)
        y_can = _lerp(0.42, 0.36, u_can)
        y_tgt = _lerp(y_can, max(-1.20, by - 0.08 * smoothstep(508.0, 526.0, ff)), w_gun)
        z_tgt = _lerp(Z_LINE + 0.125, Z_LINE - 0.005, w_gun)
        w_tr = smoothstep(492.0, 526.0, ff)
        loc = (_lerp(_lerp(1.68, 1.58, u_can), 1.22, w_tr), _lerp(y_can - 0.34, max(-1.66, y_tgt - 0.48), w_gun), _lerp(_lerp(1.22, 1.17, u_can), 0.99, w_tr))
        lens = _lerp(_lerp(27.5, 29.0, u_can), 39.0, smoothstep(496.0, 528.0, ff))
        return (loc, (0.0, y_tgt, z_tgt), lens, 8.0, math.dist(loc, (0.0, by, Z_LINE)), SBC.v38_rewind_bank_deg(ff, 433, 536, -4.5))
    if ff <= 636.0:  # 3: Zero-gap V38 Shot 2 (k2 recoil at f540 -> 10f whip -> Hero Bullet-Cam framing 12-can fan)
        return SBC.v38_shot2_cam_blend(
            ff, (0.82, -1.62, Z_LINE + 0.02), (0.0, -1.19, Z_LINE - 0.02), 39.5, 2.5, bullet_pos_at,
            f_fire=int(EV["shot2_fire"]), f_whip_delay=8, whip_frames=10,
            lens_bc=27.0, fstop_bc=7.1, side_off=0.068, back_off=0.192, up_off=0.036,
        )
    if ff <= 882.0:  # 4A: V6 Tight Macro Teardown tracking 1.70x Hero Bullet (standoff 0.495->0.450m, 92->100mm)
        u = (ff - 637.0) / 245.0
        d_x = _lerp(0.495, 0.450, u)
        return ((d_x, by - 0.011, Z_LINE + 0.014), (0.0, by - 0.011, Z_LINE + 0.002), _lerp(92.0, 100.0, u), _lerp(18.0, 22.0, u), d_x, 0.0)
    if ff <= 1014.0:  # 4B: V6 Tight Macro Teardown tracking decelerating flattened 1.70x slug (0.450->0.415m, 100->108mm)
        u = (ff - 883.0) / 131.0
        d_x = _lerp(0.450, 0.415, u)
        return ((d_x, by - 0.011, Z_LINE + 0.012), (0.0, by - 0.011, Z_LINE + 0.002), _lerp(100.0, 108.0, u), 22.0, d_x, 0.0)
    if ff <= 1182.0:  # 5: Macro cutaway orbit on Can #11 & #12 + damped stop & floor-clink shakes
        return _orbit_cam((ff - 1015.0) / 167.0, (0.58, 0.68, 1.005), (0.54, 0.70, 0.990), (0.0, 0.742, 0.954), (0.0, 0.748, 0.946), 44.0, 48.0, 11.0, 11.0, 7.5, 0.14, 0.018, (0.0, Y_BULLET_STOP, bz), sh)
    if ff <= 1254.0:  # 6A: Sweeping rack-focus macro orbit onto glistening sealed Can #12
        return _orbit_cam((ff - 1183.0) / 71.0, (0.45, 0.58, 1.02), (0.41, 0.61, 1.01), (0.0, Y_CAN12_CENTER, 0.935), (0.0, Y_CAN12_CENTER, 0.938), 46.0, 50.0, 4.0, 3.5, 8.5, 0.14, 0.020, (0.0, Y_CAN12_CENTER, Z_LINE))
    # 6B..6C: Chest-up medium shot -> f1264..1272 shock headshot & Can #12 boom + impact shake + handheld drift (f1255..1344)
    loc, tgt, ln, fs, fd, rl = _orbit_cam((ff - 1255.0) / float(TOTAL_FRAMES - 1255), (0.13, -0.060, 1.432), (0.11, -0.045, 1.434), (0.004, 1.22, 1.422), (0.004, 1.22, 1.428), 61.5, 63.0, 5.0, 5.0, 3.0, 0.032, 0.005, (-0.015, 1.125, 1.448), sh)
    if ff >= float(EV["headshot_impact"]):
        wh, th = smoothstep(float(EV["headshot_impact"]), float(EV["headshot_impact"]) + 10.0, ff), (ff - float(EV["headshot_impact"])) / float(FPS)
        loc = (loc[0] + wh * (0.0024 * math.sin(2.1 * th) + 0.0010 * math.cos(4.7 * th)), loc[1] + wh * 0.0022 * math.sin(1.4 * th), loc[2] + wh * (0.0028 * math.sin(1.65 * th + 0.4) + 0.0012 * math.cos(3.7 * th)))
        rl = wh * (0.18 * math.sin(1.85 * th + 0.3) + 0.07 * math.cos(3.9 * th))
    return (loc, tgt, ln, fs, fd, rl)


camera_pose = camera_pose_tuple
def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}
def dof_dist_at(f: float) -> float: return camera_pose_tuple(f)[4]
def dof_fstop_at(f: float) -> float: return camera_pose_tuple(f)[3]
def focus_distance_at(f: float, cam_loc: Vec3, tgt: Vec3) -> float: return camera_pose_tuple(f)[4]


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff = float(f)
    _, by, _ = bullet_pos_at(ff)
    sc = bullet_hero_scale_at(ff)
    br, bl = BULLET_RAD * sc, BULLET_LEN * sc
    if ff <= 84.0:
        return ((-0.015, Y_GUN_REAR, 0.840), (0.015, Y_MUZZLE + 0.015, 0.985)) if ff <= 12.0 else ((-br, by - bl, Z_LINE - br), (br, by, Z_LINE + br))
    if ff <= 288.0: return ((-0.120, Y_CAN_FIRST_FRONT, Z_TABLE_TOP), (0.120, Y_CAN12_BACK, HERO_CROWN_Z))
    if ff <= 432.0: return ((-0.160, Y_CAN_FIRST_FRONT, Z_TABLE_TOP), (0.160, Y_CAN10_BACK, Z_TABLE_TOP + 0.420))
    if ff <= 536.0: return ((-0.045, by - 0.045, Z_LINE - 0.045), (0.045, by + 0.045, Z_LINE + 0.045))
    if ff <= 636.0:
        return ((-0.015, Y_GUN_REAR, 0.845), (0.015, max(Y_MUZZLE, by), 0.985)) if ff <= 548.0 else ((-br, by - bl, Z_LINE - br), (br, by, Z_LINE + br))
    if ff <= 1014.0: return ((-br - 0.008, by - bl - 0.006, Z_LINE - br - 0.008), (br + 0.008, by + 0.006, Z_LINE + br + 0.008))
    if ff <= 1182.0: return ((-CAN_RAD, Y_CAN11_FRONT, Z_TABLE_TOP), (CAN_RAD, Y_CAN12_BACK, Z_TABLE_TOP + CAN_HEIGHT))
    if ff <= 1254.0: return ((-CAN_RAD, Y_CAN12_FRONT, Z_TABLE_TOP), (CAN_RAD, Y_CAN12_BACK, Z_TABLE_TOP + CAN_HEIGHT))
    return ((-0.115, 1.180, 1.305), (0.115, 1.320, 1.682))


if __name__ == "__main__":
    assert SLUG == "how-many-soda-cans-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1344 and abs(DURATION_S - 22.40) < 1e-6 and AUDIO_VERSION == "v6"
    assert N_CANS == 12 and abs(Y_CAN12_BACK - 0.814) < 1e-6 and Y_BULLET_STOP < Y_CAN11_BACK < Y_CAN12_FRONT
    assert (EV["headshot_fire"], EV["headshot_impact"], EV["headshot_exit"]) == (1264, 1268, 1272) and BEATS["6C_SHOCK_HEADSHOT_CAN_BOOM"] == (1264, 1344)
    assert len(QA_HERO_FRAMES) == 71 and max(QA_HERO_FRAMES) <= 1344 and all(f in QA_HERO_FRAMES for f in (1265, 1270, 1326)) and abs(SUBTITLE_SPEC["max_end_s"] - 20.95) < 1e-6
    assert EV["bgm_resume"] - EV["bgm_silence_start"] == 18 and can_burst_weight(11, TOTAL_FRAMES) == 0.0 and bullet_flatten_at(EV["bullet_stop"]) == 1.0
    assert abs(bullet_hero_scale_at(48) - 1.38) < 1e-6 and all(abs(bullet_hero_scale_at(f) - 1.70) < 1e-6 for f in (588, 660, 750, 954)) and abs(bullet_hero_scale_at(1131) - 1.48) < 1e-6
    print(f"[p18_contract V6 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | 12 cans | qa={len(QA_HERO_FRAMES)}")
