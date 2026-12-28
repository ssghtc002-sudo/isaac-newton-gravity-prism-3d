"""p16_contract.py — Pure-Python V2 SSOT for S3-16 `how-many-mattresses-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-mattresses-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1440, 24.00, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Bedroom, GOYAL S MO ZEV/TTI Glock 9mm & Grounded 3-Mattress Ballistic Geometry (meters, Z-up)
Z_LINE, Y_MUZZLE = 0.960, -1.420
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Muzzle +X rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = Y_MUZZLE - 0.183, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm FMJ
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: Vec3 = (0.0093, Y_MUZZLE - 0.071, Z_LINE - 0.0005)
BRAND_HALF_Y = 0.030

# Flipped Upright Mattresses (grounded on bedroom hardwood floor Z=0.000, ZERO float!)
N_MATTRESSES, MATTRESS_HALF_X, MATTRESS_HEIGHT, MATTRESS_THICK = 3, 0.950, 1.180, 0.280
Z_MATTRESS_BASE = 0.000
Z_MATTRESS_CENTER = Z_MATTRESS_BASE + MATTRESS_HEIGHT * 0.5  # 0.590m
Z_MATTRESS_TOP = Z_MATTRESS_BASE + MATTRESS_HEIGHT           # 1.180m (hero eyes Z=1.310 clear by 130mm!)
Y_SINGLE_MATTRESS = 0.620
Y_SINGLE_FRONT, Y_SINGLE_BACK = Y_SINGLE_MATTRESS - MATTRESS_THICK * 0.5, Y_SINGLE_MATTRESS + MATTRESS_THICK * 0.5
Y_STACK_FRONT = 0.240
Y_M2_FRONT, Y_M3_FRONT = Y_STACK_FRONT + MATTRESS_THICK, Y_STACK_FRONT + 2.0 * MATTRESS_THICK
Y_STACK_BACK = Y_STACK_FRONT + N_MATTRESSES * MATTRESS_THICK  # 1.080m
Y_COIL_CLIP, Y_FOAM_WRAP_START, Y_BULLET_STOP = 0.455, 0.680, 0.985  # Dead stop 95mm inside Mattress #3!
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.042, 1  # 84mm optical portal (+X side -> L-to-R matches Bullet-Cam!)

# Horizontal 3-Mattress Bed Tower + Wooden Ladder Payoff (Beats 6B..6C, swap at hard cut f1249)
TOWER_SWAP_FRAME = 1249
Z_BED_FRAME_TOP = 0.480
Z_TOWER_TOP = Z_BED_FRAME_TOP + N_MATTRESSES * MATTRESS_THICK  # 1.320m (1.44m w/ quilt & pillows)
TOWER_CENTER_XY: tuple[float, float] = (0.0, 1.120)
LADDER_BASE_POS: Vec3 = (1.500, 0.760, 0.000)
LADDER_TOP_POS: Vec3 = (1.500, 0.760, 1.260)
LAMP_POS: Vec3 = (-1.18, 1.55, 0.58)
CLOCK_POS: Vec3 = (-1.02, 1.38, 0.58)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.50, 2.50, -2.60, 2.40, 0.00, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.25, -2.35, 2.15, 0.40, 2.50

Y_HERO_CHEST, Y_HERO_PELVIS = 1.290, 1.380
HERO_CHEST_WORLD: Vec3 = (0.0, Y_HERO_CHEST, Z_LINE)
HERO_EYES_WORLD: Vec3 = (0.0, 1.240, 1.310)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.320, 1.320)
HERO_CROWN_Z = 1.445
HERO_CROWN_WORLD: Vec3 = (0.0, 1.320, HERO_CROWN_Z)

# VO-Locked V1 Event Timeline & 12-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "single_cutaway_on": 168, "mattress1_entry": 336, "spring_clip_1": 356,
    "mattress1_exit": 392, "hero_pass": 442,
    "rewind_start": 506, "rewind_end": 558,
    "stack_start": 564, "stack_lock": 660,
    "shot2_fire": 680, "brass_casing_2": 694, "bullet_cam_2": 698,
    "stack_entry": 742, "xray_start": 744, "coil_clip": 786,
    "tumble_90": 864, "foam_wrap_start": 924, "xray_end": 1170,
    "bgm_silence_start": 1140, "bullet_stop": 1152, "bgm_resume": 1158,  # exact 18f = 300.0ms silence
    "relief_exhale": 1194, "tower_swap": TOWER_SWAP_FRAME,
    "ladder_step_1": 1314, "ladder_step_2": 1348, "ladder_step_3": 1382, "bed_top_flop": 1408,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 78), "1B_FLIPPED_MATTRESS": (79, 162),
    "1C_HOLLOW_SPRINGS": (163, 336), "1D_CLEAN_EXIT": (337, 504),
    "2_REWIND_TRACK": (505, 560), "3_THREE_MATTRESS_STACK": (561, 672),
    "4A_SHOT2_BULLET_CAM": (673, 742), "4B_XRAY_COIL_TUMBLE": (743, 918),
    "5_XRAY_FOAM_STOP": (919, 1176), "6A_SURVIVE_RELIEF": (1177, 1248),
    "6B_LADDER_REVEAL": (1249, 1308), "6C_LADDER_CLIMB": (1309, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 162, 336, 504, 560, 672, 742, 918, 1176, 1248, 1308, 1415)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.560, "max_end_s": 22.88,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 48 frames (every 0.5s across 24.0s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 168, 336, 356, 392, 442, 532, 612, 658, 682,
    726, 740, 786, 864, 924, 1152, 1158, 1194, 1264, 1314, 1408,
]  # 23 distinct non-30-multiple peak frames -> 48 + 23 = 71 QA hero frames total!
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 960, 1290)  # Active VO in subtitles.ass & QA_HERO_FRAMES


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def mattress_stack_y(idx: int) -> float:
    """Center Y of upright stacked mattress `idx` (`0..2`), front-to-back with zero gaps."""
    return Y_STACK_FRONT + (float(max(0, min(N_MATTRESSES - 1, int(idx)))) + 0.5) * MATTRESS_THICK

def stack_mattress_progress(idx: int, f: float) -> float:
    """Mattress #1 anchors early (`561..570`); #2 and #3 glide flush into zero-gap lock (`574..660`)."""
    i = max(0, min(N_MATTRESSES - 1, int(idx)))
    return smoothstep(561.0, 570.0, float(f)) if i == 0 else smoothstep(574.0 + float(i - 1) * 36.0, 624.0 + float(i - 1) * 36.0, float(f))

def stack_mattress_pos_at(idx: int, f: float) -> Vec3:
    """Grounded 3-mattress upright center: slides cleanly along floor Z=Z_MATTRESS_CENTER (ZERO float!)."""
    i = max(0, min(N_MATTRESSES - 1, int(idx)))
    pr, x_start = stack_mattress_progress(i, f), (0.0 if i == 0 else (-0.42 if i == 1 else 0.42))
    return (x_start * (1.0 - pr), mattress_stack_y(i), Z_MATTRESS_CENTER)

def stack_visible_at(f: float) -> bool:
    """Upright 3-mattress stack visible Beat 3..6A; swaps cleanly to horizontal bed tower at f1249."""
    return float(BEATS["3_THREE_MATTRESS_STACK"][0]) <= float(f) < float(TOWER_SWAP_FRAME)

def tower_visible_at(f: float) -> bool:
    """Horizontal 3-mattress bed tower + wooden ladder visible Beats 6B..6C (`f >= 1249`)."""
    return float(f) >= float(TOWER_SWAP_FRAME)

def ladder_climb_progress(f: float) -> float:
    """Hero full 3-step ladder climb & bed-top flop progression (`0.0 -> 1.0`) across `f1264..1408`."""
    return smoothstep(1264.0, float(EV["bed_top_flop"]), float(f))

def hero_climb_pelvis_at(f: float) -> Vec3:
    """Hero pelvis: floor->Step1(1314)->Step2(1348)->Step3/4(1364)->M3 mount(1380)->vault(1394)->flush supine(1408..1440)."""
    pts = ((1249.0, (1.955, 0.860, 0.935)), (1296.0, (1.975, 0.860, 0.942)), (1314.0, (1.985, 0.860, 0.955)), (1348.0, (1.895, 0.860, 1.185)), (1364.0, (1.795, 0.860, 1.565)), (1372.0, (1.300, 0.870, 1.660)), (1380.0, (0.860, 0.880, 1.620)), (1394.0, (0.480, 1.000, 1.540)), (1408.0, (0.120, 1.060, 1.394)), (1440.0, (0.120, 1.060, 1.394)))
    ff = float(f)
    if ff <= pts[0][0]: return pts[0][1]
    for (f0, p0), (f1, p1) in zip(pts, pts[1:]):
        if ff <= f1: return _lv(p0, p1, smoothstep(f0, f1, ff))
    return pts[-1][1]

def xray_weight_at(f: float) -> float:
    """Circular optical X-ray cutaway visibility weight across `xray_start=744..xray_end=1170`."""
    ff = float(f)
    return clamp01(smoothstep(740.0, 746.0, ff) * (1.0 - smoothstep(1166.0, 1174.0, ff)))

def single_cutaway_weight_at(f: float) -> float:
    """In-place hollow-air + thin-spring cutaway weight on single upright mattress (`164..336`)."""
    ff = float(f)
    return clamp01(smoothstep(162.0, 172.0, ff) * (1.0 - smoothstep(328.0, 336.0, ff)))

def is_rewind_frame(f: float) -> bool: return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])

def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m) on `shot1_fire=2` and `shot2_fire=680`."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 5.0, 28.0), (float(EV["shot2_fire"]), float(EV["shot2_fire"]) + 3.0, float(EV["shot2_fire"]) + 24.0)):
        if f0 <= ff < fe:
            return -0.036 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0

def bullet_tumble_yaw_deg(f: float) -> float:
    """Spinning 9mm yaw angle (deg): `0 deg` nose-first until `coil_clip=786`, then tumbles to `88 deg` flat-side!"""
    ff = float(f)
    if ff < float(EV["coil_clip"]): return 0.0
    if ff <= float(EV["tumble_90"]): return 88.0 * smoothstep(float(EV["coil_clip"]), float(EV["tumble_90"]), ff)
    if ff <= float(EV["bullet_stop"]): return 88.0 + 6.0 * math.sin((ff - float(EV["tumble_90"])) * 0.04) * (1.0 - smoothstep(980.0, float(EV["bullet_stop"]), ff))
    return 88.0

def foam_wrap_at(f: float) -> float:
    """Dense memory-foam billowing & wrap compression around the flat tumbling slug (`924..1152`)."""
    return smoothstep(float(EV["foam_wrap_start"]), float(EV["bullet_stop"]), float(f))


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180), (8.0, 78.0, Y_MUZZLE + 0.180, -0.780),
    (78.0, 162.0, -0.780, -0.100), (162.0, 336.0, -0.100, Y_SINGLE_FRONT),
    (336.0, 392.0, Y_SINGLE_FRONT, Y_SINGLE_BACK), (392.0, 442.0, Y_SINGLE_BACK, Y_HERO_CHEST),
    (442.0, 504.0, Y_HERO_CHEST, 1.720),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (506.0, 516.0, 1.720, Y_SINGLE_BACK), (516.0, 526.0, Y_SINGLE_BACK, Y_SINGLE_FRONT),
    (526.0, 544.0, Y_SINGLE_FRONT, -0.520), (544.0, 558.0, -0.520, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_STACK_FRONT - Y_MUZZLE) / float(EV["stack_entry"] - EV["shot2_fire"])
_XRAY_DRAG_POW = 1.95


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff < float(EV["rewind_start"]):
        return 1.720
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 560.0:
        return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(558.0, 560.0, ff))
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["stack_entry"]), float(EV["bullet_stop"])
    if ff < f_s2:
        return Y_BULLET_CHAMBER
    if ff <= f_ent:
        return Y_MUZZLE + _SHOT2_AIR_V * (ff - f_s2)
    if ff <= f_stp:
        u = clamp01((ff - f_ent) / (f_stp - f_ent))
        return Y_STACK_FRONT + (Y_BULLET_STOP - Y_STACK_FRONT) * (1.0 - (1.0 - u) ** _XRAY_DRAG_POW)
    return Y_BULLET_STOP

def bullet_pos_at(f: float) -> Vec3:
    """Deterministic world-space 9mm FMJ bullet center `(0.0, y, Z_LINE)`."""
    return (0.0, _bullet_y_at(f), Z_LINE)

def bullet_visible_at(f: float) -> bool:
    """Bullet visible across Shot 1 + Rewind (`2..558`) and Shot 2 + X-Ray Stop (`680..1176`)."""
    ff = float(f)
    return (2.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= 1176.0)

def bullet_hero_scale_at(f: float) -> float:
    """S3-01 V38 1.38x Hero Bullet scale in open-air flight, exact 1.00x inside X-ray coils & foam stop."""
    return SBC.v38_bullet_hero_scale(float(f), [(2, 78), (505, 560), (680, 742)], hero_scale=1.38)


_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (337.0, 0.0065), (392.0, 0.0070), (660.0, 0.0075), (786.0, 0.0022), (1152.0, 0.0024),
)


def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0,
    orbit_deg: float = 0.0, dolly_m: float = 0.0, arc_z: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    if orbit_deg != 0.0 or dolly_m != 0.0 or arc_z != 0.0:
        loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orbit_deg, dolly_m=dolly_m, arc_z=arc_z)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def _base_camera_pose(ff: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    by = _bullet_y_at(ff)
    if ff <= 78.0:  # 1A: Zero-gap V38 Shot-1 Glock fire (f1..12) -> whip (f12..22) -> Rear-3/4 Hero Bullet-Cam (f22..78)
        return SBC.v38_shot1_cam_blend(ff, (1.02, -1.82, 0.95), (0.0, -1.49, 0.915), 62.0, 11.0, bullet_pos_at, 78, f_fire=2, f_whip0=12, f_whip1=22, lens_bc=29.0, fstop_bc=6.3, side_off=0.050, back_off=0.138)
    if ff <= 162.0:  # 1B: Sweeping front-3/4 orbital dolly on panicked hero face + plush mattress top
        return _lin_cam((ff - 79.0) / 83.0, (0.66, -1.88, 1.38), (0.60, -1.80, 1.37), (0.0, 0.82, 0.62), (0.0, 0.84, 0.64), 37.0, 38.2, 4.5, 4.5, HERO_EYES_WORLD, orbit_deg=7.5, dolly_m=0.14, arc_z=0.02)
    if ff <= 336.0:  # 1C: In-place single mattress cutaway (empty air + thin wire springs) orbital push
        return _lin_cam((ff - 163.0) / 173.0, (1.58, 0.14, 1.10), (1.50, 0.24, 1.08), (0.0, 0.62, 0.72), (0.0, 0.64, 0.74), 26.0, 28.0, 8.0, 8.0, (0.0, Y_SINGLE_MATTRESS, Z_LINE), orbit_deg=8.0, dolly_m=0.16, arc_z=0.02)
    if ff <= 504.0:  # 1D: Tighter rear-3/4 exit arc raising full hero cleanly above NDC Y=-0.52 subtitles (zero shin/knee cut!)
        return _lin_cam((ff - 337.0) / 167.0, (1.80, 1.02, 1.14), (1.76, 1.12, 1.15), (0.0, 1.08, 0.64), (0.0, 1.16, 0.65), 20.6, 21.2, 8.0, 8.0, HERO_EYES_WORLD, orbit_deg=6.5, dolly_m=0.08, arc_z=0.02)
    if ff <= 560.0:  # 2: Coaxial time-rewind with smooth -4.5 deg Hollywood banked roll
        u = (ff - 505.0) / 55.0
        y_tgt = max(-1.50, min(1.74, by + 0.09 * math.sin(math.pi * u)))
        loc = (_lerp(1.58, 1.16, u), max(-1.78, min(1.10, y_tgt - 0.72)), _lerp(1.14, 0.98, u))
        return (loc, (0.0, y_tgt, Z_LINE), _lerp(50.0, 62.0, u), 11.0, math.dist(loc, (0.0, by, Z_LINE)), SBC.v38_rewind_bank_deg(ff, 505, 560, peak_deg=-4.5))
    if ff <= 672.0:  # 3: Elevated front-3/4 orbital sweep on grounded 3-mattress zero-gap stack slam
        return _lin_cam((ff - 561.0) / 111.0, (1.96, -1.26, 1.82), (1.88, -1.14, 1.78), (0.0, 0.72, 0.56), (0.0, 0.74, 0.58), 20.5, 21.5, 8.0, 8.0, HERO_EYES_WORLD, orbit_deg=8.0, dolly_m=0.20, arc_z=0.02)
    if ff <= 742.0:  # 4A: Crisp 0682 Shot-2 Glock fire (680..688) -> 10f whip (688..698) -> Rear-3/4 Hero Bullet-Cam Chase
        u0 = clamp01((ff - 673.0) / 15.0)
        return SBC.v38_shot2_cam_blend(ff, (_lerp(0.70, 0.67, u0), _lerp(-1.90, -1.87, u0), Z_LINE + 0.02), (0.0, _lerp(-1.50, -1.48, u0), Z_LINE - 0.03), 40.0, 11.0, bullet_pos_at, EV["shot2_fire"], f_whip_delay=8, whip_frames=10, lens_bc=25.5, fstop_bc=7.1, side_off=0.098, back_off=0.132)
    if ff <= 918.0:  # 4B: Centered macro X-ray on +X side: steel coil clip sparks + 0->88deg sideways tumble
        u = (ff - 743.0) / 175.0
        d_x, lens_mm = _lerp(0.740, 0.680, u), _lerp(106.0, 114.0, u)
        dz = 0.05 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, _lerp(22.0, 24.0, u), d_x, 0.0)
    if ff <= 1176.0:  # 5: Tighter macro X-ray into Mattress #3: dense foam wrap & dead stop (f1152)
        u = (ff - 919.0) / 257.0
        d_x, lens_mm = _lerp(0.670, 0.610, u), _lerp(114.0, 120.0, u)
        dz = 0.04 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, _lerp(22.0, 26.0, u), d_x, 0.0)
    if ff <= 1248.0:  # 6A: Front-3/4 stunned deadpan relief orbital push over untouched rear of Mattress #3
        return _lin_cam((ff - 1177.0) / 71.0, (0.86, -0.36, 1.49), (0.82, -0.30, 1.47), (-0.03, 1.22, 1.25), (-0.03, 1.24, 1.26), 32.0, 33.0, 5.6, 5.6, HERO_EYES_WORLD, orbit_deg=7.5, dolly_m=0.16, arc_z=0.02)
    if ff <= 1308.0:  # 6B: Wide bedroom orbital reveal of horizontal 3-mattress skyscraper bed + stepladder + full hero
        return _lin_cam((ff - 1249.0) / 59.0, (1.76, -2.24, 1.38), (1.72, -2.20, 1.42), (0.58, 0.88, 0.74), (0.60, 0.88, 0.78), 15.4, 15.8, 8.0, 8.0, (1.40, 0.78, 1.24), orbit_deg=3.0, dolly_m=0.05, arc_z=0.015)
    if ff >= 1416.0:  # 6C-MCU: Clean hard cut into true chest-up front-left 3/4 MCU (54..55.5mm, thighs/knees 100% BELOW frame!)
        u_hl = clamp01((ff - 1416.0) / 24.0)
        loc = _lv((0.38, 0.86, 2.48), (0.34, 0.85, 2.46), u_hl)
        tgt = _lv((-0.47, 1.16, 1.54), (-0.48, 1.16, 1.54), u_hl)
        return (loc, tgt, _lerp(54.0, 55.5, u_hl), 3.6, math.dist(loc, (-0.54, 1.18, 1.59)), 0.0)
    px, py, pz = hero_climb_pelvis_at(ff)  # 6C: 3-step ladder climb -> f1408..1415 wide supine bed flop
    u_c, u_fl, u_post = clamp01((ff - 1309.0) / 77.0), smoothstep(1386.0, 1408.0, ff), clamp01((ff - 1408.0) / 7.0)
    l_cl, t_cl = _lv((1.72, -2.20, 1.42), (1.64, -2.06, 1.54), u_c), _lv((0.72, 0.88, 0.80), (0.68, 0.90, 1.18), u_c)
    l_fl, t_fl = _lv((0.04, -0.78, 1.88), (0.01, -0.74, 1.87), u_post), (-0.14, 1.12, 1.52)
    loc, tgt = _lv(l_cl, l_fl, u_fl), _lv(t_cl, t_fl, u_fl)
    lens, fstop = _lerp(_lerp(15.8, 16.4, u_c), 25.0, u_fl), _lerp(8.0, 4.5, u_fl)
    foc = _lv((px, py - 0.10, pz + 0.56), (-0.54, 1.18, 1.58), u_fl)
    return (loc, tgt, lens, fstop, math.dist(loc, foc), 0.0)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """12-beat V3 S3-01-V38 9:16 camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = _base_camera_pose(ff)
    dl, dt = SBC.v38_damped_shakes(ff, _SHAKE_EVENTS)
    if dl != (0.0, 0.0, 0.0) or dt != (0.0, 0.0, 0.0):
        loc, tgt = (loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2]), (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2])
    return (loc, tgt, lens_mm, fstop, focus_dist, roll_deg)

camera_pose = camera_pose_tuple
def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}
def dof_dist_at(f: float) -> float: return camera_pose_tuple(f)[4]
def dof_fstop_at(f: float) -> float: return camera_pose_tuple(f)[3]
def focus_distance_at(f: float, cam_loc: Vec3, tgt: Vec3) -> float: return camera_pose_tuple(f)[4]

def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff, by = float(f), _bullet_y_at(f)
    if ff <= 78.0:
        if ff <= 16.0: return ((-0.015, Y_GUN_REAR, 0.840), (0.015, Y_MUZZLE + 0.015, 0.985))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 162.0: return ((-0.450, Y_SINGLE_FRONT, 0.200), (0.450, Y_HERO_PELVIS, HERO_CROWN_Z))
    if ff <= 336.0: return ((-0.320, Y_SINGLE_FRONT, 0.560), (0.320, Y_SINGLE_BACK, 1.180))
    if ff <= 504.0: return ((-0.220, Y_SINGLE_BACK, 0.020), (0.220, Y_HERO_PELVIS, HERO_CROWN_Z))
    if ff <= 560.0: return ((-0.045, by - 0.045, Z_LINE - 0.045), (0.045, by + 0.045, Z_LINE + 0.045))
    if ff <= 672.0: return ((-0.520, Y_STACK_FRONT, 0.050), (0.520, Y_HERO_PELVIS, HERO_CROWN_Z))
    if ff <= 742.0:
        if ff <= 688.0: return ((-0.015, Y_GUN_REAR, 0.840), (0.015, Y_MUZZLE + 0.015, 0.985))
        if ff <= 692.0: return ((-0.015, Y_MUZZLE - 0.100, 0.880), (0.015, Y_MUZZLE + 0.020, 0.985))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 1176.0: return ((-0.012, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.012, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1248.0: return ((-0.120, Y_STACK_BACK, 1.080), (0.120, Y_HERO_PELVIS, HERO_CROWN_Z))
    if ff <= 1308.0: return ((-0.880, 0.450, 0.000), (2.060, 1.720, 1.780))
    if ff >= 1416.0: return ((-0.62, 1.07, 1.48), (-0.36, 1.25, 1.61))
    if ff >= 1404.0: return ((-0.66, 0.92, 1.32), (0.24, 1.30, 1.70))
    px, py, pz = hero_climb_pelvis_at(ff)
    return ((px - 0.24, py - 0.18, max(0.00, pz - 0.94)), (px + 0.24, py + 0.18, pz + 0.82))

if __name__ == "__main__":
    assert SLUG == "how-many-mattresses-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1440 and AUDIO_VERSION == "v1"
    assert N_MATTRESSES == 3 and abs(Y_STACK_BACK - (Y_STACK_FRONT + N_MATTRESSES * MATTRESS_THICK)) < 1e-9
    assert len(QA_HERO_FRAMES) == 71 and EV["bgm_resume"] - EV["bgm_silence_start"] == 18
    assert abs(bullet_hero_scale_at(42) - 1.38) < 1e-6 and abs(bullet_hero_scale_at(864) - 1.0) < 1e-6
    assert Y_M3_FRONT < Y_BULLET_STOP < Y_STACK_BACK - 0.08
    assert bullet_tumble_yaw_deg(760) == 0.0 and bullet_tumble_yaw_deg(864) >= 87.9
    assert not stack_visible_at(TOWER_SWAP_FRAME) and tower_visible_at(TOWER_SWAP_FRAME)
    assert Z_MATTRESS_BASE == 0.0 and HERO_EYES_WORLD[2] > Z_MATTRESS_TOP + 0.10
    print(f"[p16_contract V3 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | hero_sc(42)={bullet_hero_scale_at(42):.2f} | qa={len(QA_HERO_FRAMES)}")
