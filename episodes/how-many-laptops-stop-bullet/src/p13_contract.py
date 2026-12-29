"""p13_contract.py — Pure-Python V6 SSOT for S3-13 `how-many-laptops-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-laptops-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1308, 21.80, 1080, 1920
AUDIO_VERSION = "v6"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked Mode-C Modern Tech Studio, GOYAL S MO ZEV/TTI Glock 9mm & 3-Laptop Ballistic Geometry
Z_DESK, Z_LAPTOP_BASE = 0.940, 0.960  # Standing studio workbench top + padded backpack base (ZERO float)
LAPTOP_HALF_X, LAPTOP_HALF_Z, LAPTOP_THICK = 0.156, 0.1105, 0.018  # 14" CNC aluminum unibody (312x221x18mm)
LAPTOP_PITCH_STACK = 0.022  # Tight zero-gap clamped 3-laptop stack pitch
Z_LINE = Z_LAPTOP_BASE + LAPTOP_HALF_Z + 0.0295  # 1.100m ballistic axis (hits Li-Po pouch center)
Z_LAPTOP_TOP = Z_LAPTOP_BASE + 2.0 * LAPTOP_HALF_Z  # 1.181m (hero eyes Z=1.420m clear by 239mm)

Y_MUZZLE = -1.320
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Muzzle +X rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.503, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: Vec3 = (0.0093, -1.391, Z_LINE - 0.0005)
BRAND_HALF_Y = 0.030

N_LAPTOPS_SHOT1, N_LAPTOPS_STACK = 2, 3
Y_PACK_FRONT, Y_LAP1_SHOT1, Y_LAP2_SHOT1, Y_BATT2_SHOT1, Y_SHOT1_EXIT = 0.700, 0.740, 0.805, 0.812, 0.965
Y_STACK_FRONT = 0.720
Y_LAP3_FRONT = Y_STACK_FRONT + 2.0 * LAPTOP_PITCH_STACK               # 0.764m
Y_STACK_BACK = Y_STACK_FRONT + N_LAPTOPS_STACK * LAPTOP_PITCH_STACK   # 0.786m
Y_BULLET_STOP = Y_STACK_BACK - 0.002                                  # 0.784m (embedded inside Shell #3 dent)
SHELL3_DENT_MAX_M = 0.011                                             # 11mm raised brushed-aluminum crater dome
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.038, 1  # Legacy reference (V6 uses full-shell X-ray, zero circular lens)
PACK_HOIST_FRAME = 1248  # Legacy fallback constant for V1-V5 modules overridden by V6

DESK_LAMP_POS: Vec3 = (-0.82, 0.92, Z_DESK)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.55, 2.40, 0.05, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.30, 2.15, 0.50, 2.45

HERO_CHEST_WORLD: Vec3 = (0.0, 1.180, 1.140)
HERO_EYES_WORLD: Vec3 = (0.0, 1.150, 1.420)
HERO_NOSE_WORLD: Vec3 = (0.0, 1.128, 1.375)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.240, 1.425)
HERO_CROWN_Z = 1.550
HERO_CROWN_WORLD: Vec3 = (0.0, 1.240, HERO_CROWN_Z)

# VO-Manifest-Locked V6 Event Timeline & 11-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "lap1_hit": 156, "lap2_hit": 264, "battery_slice": 372,
    "short_spark": 480, "smoke_vent": 528, "fire_jet": 576,
    "rewind_start": 646, "rewind_end": 704,
    "stack_start": 708, "stack_lock": 768,
    "shot2_fire": 780, "brass_casing_2": 794, "bullet_cam_2": 798,
    "xray_start": 830, "stack_entry": 834, "shell2_hit": 930, "xray_end": 1024,
    "shell3_hit": 1054,
    "bgm_silence_start": 1086, "bullet_stop": 1098, "bgm_resume": 1104,  # exact 18f = 300.0ms silence
    "stare_beat": 1156,
    "headshot_fire": 1238, "headshot_impact": 1242, "headshot_exit": 1246,
    "pack_hoist": PACK_HOIST_FRAME, "back_crick": TOTAL_FRAMES,  # legacy fallback keys for V1-V5 modules
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 72),
    "1B_BACKPACK_TWO_LAPTOPS": (73, 198),
    "1C_LAPTOP2_BATTERY_SLICE": (199, 468),
    "2A_THERMAL_RUNAWAY_FIRE": (469, 642),
    "2B_REWIND_TRACK": (643, 706),
    "3_THREE_LAPTOP_STACK": (707, 774),
    "4A_SHOT2_BULLET_CAM": (775, 828),
    "4B_XRAY_FLATTEN": (829, 1026),
    "5_SHELL3_DENT_TRAP": (1027, 1140),
    "6A_SURVIVE_RELIEF": (1141, 1237),
    "6B_SHOCK_HEADSHOT": (1238, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (72, 198, 468, 642, 706, 774, 828, 1026, 1140, 1237)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573, "max_end_s": 20.65,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 43 frames (every 0.5s across 21.80s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 156, 264, 372, 482, 528, 576, 646, 676, 704,
    736, 768, 782, 804, 834, 926, 1018, 1094, 1098, 1156, 1239, 1244, 1292,
]  # 25 distinct non-30-multiple peaks incl. V6 headshot [1239, 1244, 1292] -> 68 QA frames <= 1308
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 960, 1200)  # Verified active VO in subtitles.ass & QA_HERO_FRAMES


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


def laptop_stack_y(idx: int) -> float:
    """Center Y of stacked 14-inch aluminum laptop `idx` (`0..2`), front-to-back."""
    return Y_STACK_FRONT + (float(max(0, min(N_LAPTOPS_STACK - 1, int(idx)))) + 0.5) * LAPTOP_PITCH_STACK


def stack_laptop_progress(idx: int, f: float) -> float:
    """Laptop #1 settles on centerline (`707..722`), #2 (`722..744`), #3 clamps tight (`742..768`)."""
    i = max(0, min(N_LAPTOPS_STACK - 1, int(idx)))
    t0 = 707.0 + float(i) * 16.0
    return smoothstep(t0, t0 + 24.0, float(f))


def stack_laptop_pos_at(idx: int, f: float) -> Vec3:
    """Grounded 3-laptop center on workbench cradle: collinear glide (`±0.14 -> 0.0`) with ZERO float."""
    i = max(0, min(N_LAPTOPS_STACK - 1, int(idx)))
    pr = stack_laptop_progress(i, f)
    x_start = 0.0 if i == 0 else (-0.14 if i == 1 else 0.14)
    return (x_start * (1.0 - pr), laptop_stack_y(i), Z_LAPTOP_BASE + LAPTOP_HALF_Z)


def stack_visible_at(f: float) -> bool:
    """3-laptop tight stack visible Beats 3..6A; moved into hoisted backpack at `PACK_HOIST_FRAME`."""
    return float(BEATS["3_THREE_LAPTOP_STACK"][0]) <= float(f) < float(PACK_HOIST_FRAME)


def bullet_flatten_scale_at(f: float) -> tuple[float, float, float]:
    """9mm dramatic pancake deformation `(sx, sy_len, sz)` across CNC aluminum Shells #1->#3."""
    ff = float(f)
    if ff < float(EV["stack_entry"]):
        return (1.0, 1.0, 1.0)
    w1 = smoothstep(float(EV["stack_entry"]), float(EV["shell2_hit"]), ff)
    w2 = smoothstep(float(EV["shell2_hit"]), float(EV["shell3_hit"]), ff)
    w3 = smoothstep(float(EV["shell3_hit"]), float(EV["bullet_stop"]), ff)
    rad_scale = 1.0 + 0.55 * w1 + 0.58 * w2 + 0.25 * w3   # 9.0mm -> 21.4mm dramatic pancake mushroom
    len_scale = 1.0 - 0.24 * w1 - 0.24 * w2 - 0.14 * w3   # 15.5mm -> 5.9mm compressed flat slug
    return (rad_scale, len_scale, rad_scale)


def shell3_dent_at(f: float) -> float:
    """Laptop #3 rear brushed-aluminum crater bulge (`0..1`) peaking at `bullet_stop=1098`."""
    ff = float(f)
    if ff <= float(EV["shell3_hit"]):
        return 0.0
    return smoothstep(float(EV["shell3_hit"]), float(EV["bullet_stop"]), ff) if ff <= float(EV["bullet_stop"]) else 1.0


def battery_runaway_at(f: float) -> tuple[float, float, float]:
    """Returns `(spark_w, smoke_w, fire_w)` peaking cleanly AT f482 (sparks), f528 (smoke), f576 (fire)."""
    ff = float(f)
    if ff < float(EV["short_spark"]) - 8.0 or ff > float(EV["rewind_end"]):
        return (0.0, 0.0, 0.0)
    rev_fade = 1.0 - smoothstep(float(EV["rewind_start"]), float(EV["rewind_start"]) + 36.0, ff)
    spark = smoothstep(float(EV["short_spark"]) - 6.0, float(EV["short_spark"]) + 2.0, ff) * (1.0 - 0.35 * smoothstep(float(EV["fire_jet"]), float(EV["rewind_start"]), ff))
    smoke = smoothstep(float(EV["smoke_vent"]) - 18.0, float(EV["smoke_vent"]), ff)
    fire = 0.30 * smoothstep(514.0, float(EV["smoke_vent"]), ff) + 0.70 * smoothstep(540.0, float(EV["fire_jet"]), ff)
    return (clamp01(spark * rev_fade), clamp01(smoke * rev_fade), clamp01(fire * rev_fade))


def xray_weight_at(f: float) -> float:
    """Circular X-ray cutaway visibility weight across `xray_start=830..xray_end=1024`."""
    ff = float(f)
    return clamp01(smoothstep(827.0, 833.0, ff) * (1.0 - smoothstep(1022.0, 1028.0, ff)))


def is_rewind_frame(f: float) -> bool:
    return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])


def pack_hoist_at(f: float) -> float:
    """Hero hoisting heavy 3-laptop backpack onto shoulders (`pack_hoist=1248..back_crick=1326`)."""
    return smoothstep(float(EV["pack_hoist"]), float(EV["back_crick"]), float(f))


def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m) on `shot1_fire=2` and `shot2_fire=780`."""
    ff = float(f)
    for f0 in (2.0, float(EV["shot2_fire"])):
        fp, fe = f0 + 3.0, f0 + 26.0
        if f0 <= ff < fe:
            return -0.036 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180), (8.0, 72.0, Y_MUZZLE + 0.180, -0.720),
    (72.0, 156.0, -0.720, Y_LAP1_SHOT1), (156.0, 264.0, Y_LAP1_SHOT1, Y_LAP2_SHOT1),
    (264.0, 372.0, Y_LAP2_SHOT1, Y_BATT2_SHOT1), (372.0, 420.0, Y_BATT2_SHOT1, 0.925), (420.0, 468.0, 0.925, Y_SHOT1_EXIT),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (646.0, 662.0, Y_SHOT1_EXIT, Y_BATT2_SHOT1), (662.0, 676.0, Y_BATT2_SHOT1, Y_LAP1_SHOT1),
    (676.0, 692.0, Y_LAP1_SHOT1, -0.520), (692.0, 704.0, -0.520, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_STACK_FRONT - Y_MUZZLE) / float(EV["stack_entry"] - EV["shot2_fire"])
_XRAY_DRAG_POW = 1.75


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff < float(EV["rewind_start"]):
        return Y_SHOT1_EXIT
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 706.0:
        return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(704.0, 706.0, ff))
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
    """Deterministic world-space 9mm FMJ bullet nose position `(0.0, y, Z_LINE)`."""
    return (0.0, _bullet_y_at(f), Z_LINE)

def _bullet_ctr_at(f: float) -> Vec3: return (0.0, _bullet_y_at(f) - 0.0085, Z_LINE)

def bullet_hero_scale_at(f: float) -> float:
    """Boost 9mm bullet to 1.38x in open-air Bullet-Cam/Rewind; exact 1.00x in X-ray aluminum & stops."""
    return SBC.v38_bullet_hero_scale(f, [(2, 72), (643, 706), (780, 828)], hero_scale=1.38)

def bullet_visible_at(f: float) -> bool:
    ff = float(f)
    return (2.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= 1237.0)

_IMPACT_SHAKES: tuple[tuple[float, float], ...] = (
    (float(EV["lap1_hit"]), 0.0075), (float(EV["lap2_hit"]), 0.0045), (float(EV["fire_jet"]), 0.0085),
    (float(EV["shell2_hit"]), 0.0040), (float(EV["shell3_hit"]), 0.0050), (float(EV["bullet_stop"]), 0.0085),
    (float(EV["headshot_impact"]), 0.0105),
)

def _orb_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float, fs0: float, fs1: float,
    foc: Vec3 | None = None, roll: float = 0.0, orbit_deg: float = 8.0, dolly_m: float = 0.16, arc_z: float = 0.020,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orbit_deg, dolly_m=dolly_m, arc_z=arc_z)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)

def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """11-beat V6 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff, by = max(1.0, min(float(TOTAL_FRAMES), float(f))), _bullet_y_at(f)
    if ff <= 72.0:  # 1A: Zero-gap Glock fire+recoil k1 (1..12) -> 10f whip -> Rear-3/4 Hero Bullet-Cam Chase (22..72)
        return SBC.v38_shot1_cam_blend(ff, (0.98, -1.73, 1.09), (0.0, -1.40, 1.065), 66.0, 8.0, _bullet_ctr_at, 72, f_fire=2, f_whip0=12, f_whip1=22, fstop_bc=7.1)
    if ff <= 198.0:  # 1B: Sweeping front-3/4 workbench + navy backpack + hero orbital push-in (f/0.95 bokeh)
        p = _orb_cam((ff - 73.0) / 125.0, (1.36, -0.34, 1.36), (1.30, -0.26, 1.35), (0.04, 0.90, 1.16), (0.04, 0.92, 1.17), 30.0, 32.0, 0.95, 0.95, HERO_EYES_WORLD, orbit_deg=9.0, dolly_m=0.18, arc_z=0.022)
    elif ff <= 468.0:  # 1C: Direct rear-3/4 macro orbital push-in facing Laptop #2 +Y CNC Li-Po window
        p = _orb_cam((ff - 199.0) / 269.0, (0.44, 1.28, 1.15), (0.42, 1.26, 1.14), (0.0, Y_BATT2_SHOT1, Z_LINE - 0.006), (0.0, Y_BATT2_SHOT1 + 0.055, Z_LINE - 0.006), 38.0, 42.0, 11.0, 13.0, (0.0, Y_BATT2_SHOT1, Z_LINE), orbit_deg=7.5, dolly_m=0.14, arc_z=0.018)
    elif ff <= 642.0:  # 2A: Sweeping front-3/4 counter-orbit around Li-Po thermal runaway + hero recoil
        p = _orb_cam((ff - 469.0) / 173.0, (1.32, -0.32, 1.34), (1.38, -0.40, 1.36), (0.06, 0.96, 1.20), (0.06, 1.00, 1.21), 29.0, 28.0, 2.0, 2.0, (0.0, Y_BATT2_SHOT1, 1.18), orbit_deg=-9.0, dolly_m=0.20, arc_z=0.024)
    elif ff <= 706.0:  # 2B: Coaxial front-3/4 reverse-track rewind with smooth -4.5 deg Hollywood banked roll
        u, y_tgt = (ff - 643.0) / 63.0, max(-1.41, min(0.86, by))
        loc = (_lerp(1.18, 0.96, u), max(-1.74, min(-0.08, y_tgt - 0.78)), _lerp(1.22, 1.12, u))
        return (loc, (0.0, y_tgt, Z_LINE + 0.01), _lerp(32.0, 46.0, u), 4.0, math.dist(loc, (0.0, by, Z_LINE)), SBC.v38_rewind_bank_deg(ff, 643, 706, peak_deg=-4.5))
    elif ff <= 774.0:  # 3: Elevated sweeping front-3/4 three-laptop tight stack slam on workbench (f/1.8 bokeh)
        p = _orb_cam((ff - 707.0) / 67.0, (1.02, -0.48, 1.56), (0.96, -0.40, 1.52), (0.02, 0.78, 1.13), (0.02, 0.80, 1.14), 31.0, 33.0, 1.8, 1.8, HERO_EYES_WORLD, orbit_deg=8.5, dolly_m=0.18, arc_z=0.022)
    elif ff <= 828.0:  # 4A: Zero-gap Shot-2 fire+recoil k2 -> 10f whip -> Rear-3/4 Hero Bullet-Cam Chase
        u0 = clamp01((ff - 775.0) / 12.0)
        gl, gt = (_lerp(0.66, 0.62, u0), _lerp(-1.80, -1.76, u0), Z_LINE + 0.02), (0.0, _lerp(-1.40, -1.38, u0), Z_LINE - 0.02)
        return SBC.v38_shot2_cam_blend(ff, gl, gt, 42.0, 5.6, _bullet_ctr_at, f_fire=EV["shot2_fire"], f_whip_delay=7, whip_frames=10, fstop_bc=7.1)
    elif ff <= 1026.0:  # 4B: Centered 114..122mm full-shell optical X-ray teardown on +X side + shell2_hit micro-jolt
        u = (ff - 829.0) / 197.0; d_x, lens_mm = _lerp(0.700, 0.650, u), _lerp(114.0, 122.0, u); dz = 0.05 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        p = ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, _lerp(20.0, 24.0, u), d_x, 0.0)
    elif ff <= 1140.0:  # 5: Rear-3/4 macro orbit on Laptop #3 bulge/slug (dock lip lifted cleanly above "so laptop three")
        p = _orb_cam((ff - 1027.0) / 113.0, (0.76, 1.09, 1.24), (0.73, 1.07, 1.23), (0.016, Y_STACK_BACK - 0.018, Z_LINE - 0.058), (0.016, Y_STACK_BACK - 0.018, Z_LINE - 0.058), 37.5, 40.5, 9.0, 11.0, (0.0, Y_BULLET_STOP, Z_LINE), orbit_deg=8.0, dolly_m=0.08, arc_z=0.018)
    elif ff <= 1237.0:  # 6A: Sweeping front-3/4 stunned relief reaction (clear hero eyes + dented Laptop #3)
        p = _orb_cam((ff - 1141.0) / 96.0, (0.99, 0.01, 1.44), (0.95, 0.07, 1.43), (0.0, 1.04, 1.25), (0.0, 1.06, 1.26), 31.0, 34.0, 2.4, 2.4, HERO_EYES_WORLD, orbit_deg=9.0, dolly_m=0.16, arc_z=0.020)
    else:  # 6B: Shocking Zack-D-Films headshot twist medium close-up right after "You'll survive." (1238..1308)
        p = _orb_cam((ff - 1238.0) / 70.0, (0.86, 0.16, 1.44), (0.76, 0.24, 1.43), (0.0, 1.16, 1.32), (0.0, 1.18, 1.33), 36.0, 40.0, 2.4, 2.4, HERO_HEAD_CENTER, orbit_deg=6.0, dolly_m=0.10, arc_z=0.012)
    dl, dt = SBC.v38_damped_shakes(ff, _IMPACT_SHAKES)
    if dl == (0.0, 0.0, 0.0) and dt == (0.0, 0.0, 0.0): return p
    return ((p[0][0] + dl[0], p[0][1] + dl[1], p[0][2] + dl[2]), (p[1][0] + dt[0], p[1][1] + dt[1], p[1][2] + dt[2]), p[2], p[3], p[4], p[5])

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
    if ff <= 72.0:
        if ff <= 12.0: return ((-0.015, Y_GUN_REAR, 0.990), (0.015, Y_MUZZLE + 0.015, 1.125))
        sc = bullet_hero_scale_at(ff); return ((-BULLET_RAD * sc, by - BULLET_LEN * sc, Z_LINE - BULLET_RAD * sc), (BULLET_RAD * sc, by, Z_LINE + BULLET_RAD * sc))
    if ff <= 198.0: return ((-LAPTOP_HALF_X, Y_PACK_FRONT, Z_LAPTOP_BASE), (LAPTOP_HALF_X, 1.260, HERO_CROWN_Z))
    if ff <= 468.0: return ((-0.075, Y_LAP2_SHOT1 - 0.01, Z_LINE - 0.055), (0.075, Y_BATT2_SHOT1 + 0.04, Z_LINE + 0.055))
    if ff <= 642.0: return ((-0.20, Y_PACK_FRONT, Z_LAPTOP_BASE), (0.20, 1.260, HERO_CROWN_Z))
    if ff <= 706.0: return ((-0.040, by - 0.045, Z_LINE - 0.045), (0.040, by + 0.045, Z_LINE + 0.045))
    if ff <= 774.0: return ((-LAPTOP_HALF_X, Y_STACK_FRONT, Z_LAPTOP_BASE), (LAPTOP_HALF_X, 1.260, HERO_CROWN_Z))
    if ff <= 828.0:
        if ff <= 787.0: return ((-0.015, Y_GUN_REAR, 0.990), (0.015, max(Y_MUZZLE, by), 1.125))
        sc = bullet_hero_scale_at(ff); return ((-BULLET_RAD * sc, by - BULLET_LEN * sc, Z_LINE - BULLET_RAD * sc), (BULLET_RAD * sc, by, Z_LINE + BULLET_RAD * sc))
    if ff <= 1026.0: return ((-0.012, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.012, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1140.0: return ((-0.080, Y_STACK_FRONT, Z_LINE - 0.080), (0.080, Y_STACK_BACK + 0.025, Z_LINE + 0.080))
    if ff <= 1237.0: return ((-0.120, Y_STACK_BACK, 1.140), (0.120, 1.280, HERO_CROWN_Z))
    return ((-0.160, 1.060, 1.120), (0.160, 1.340, HERO_CROWN_Z))

if __name__ == "__main__":
    assert SLUG == "how-many-laptops-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1308 and abs(DURATION_S - 21.80) < 1e-6 and AUDIO_VERSION == "v6"
    assert N_LAPTOPS_STACK == 3 and abs(Y_STACK_BACK - (Y_STACK_FRONT + N_LAPTOPS_STACK * LAPTOP_PITCH_STACK)) < 1e-9
    assert EV["headshot_fire"] == 1238 and EV["headshot_impact"] == 1242 and EV["headshot_exit"] == 1246
    assert BEATS["6B_SHOCK_HEADSHOT"] == (1238, 1308) and abs(SUBTITLE_SPEC["max_end_s"] - 20.65) < 1e-6
    assert max(QA_HERO_FRAMES) <= TOTAL_FRAMES and {1239, 1244, 1292}.issubset(set(QA_HERO_FRAMES)) and EV["bgm_resume"] - EV["bgm_silence_start"] == 18
    assert bullet_flatten_scale_at(EV["bullet_stop"])[0] > 1.90 and abs(bullet_hero_scale_at(42) - 1.38) < 1e-6 and abs(bullet_hero_scale_at(930) - 1.0) < 1e-6
    assert abs(bullet_pos_at(4)[1] - (Y_MUZZLE + 0.060)) < 1e-6 and abs(bullet_pos_at(6)[1] - (Y_MUZZLE + 0.120)) < 1e-6
    assert Z_LAPTOP_TOP < HERO_EYES_WORLD[2] - 0.20
    print(f"[p13_contract V6 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | headshot={EV['headshot_fire']}/{EV['headshot_impact']}/{EV['headshot_exit']} | qa={len(QA_HERO_FRAMES)}")
