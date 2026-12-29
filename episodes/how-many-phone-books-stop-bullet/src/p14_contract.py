"""p14_contract.py — Pure-Python V2 (V38 Cinema) SSOT for S3-14 `how-many-phone-books-stop-bullet` (ZERO bpy, <= 350L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-phone-books-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1344, 22.40, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked V1 Garage Workshop, GOYAL S MO ZEV/TTI Glock 9mm & 8-Phone-Book Ballistic Geometry
Z_LINE = 1.240  # Standing hero sternum firing axis (1.78m hero)
Y_MUZZLE = -1.350
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Muzzle +X rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.533, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: Vec3 = (0.0093, -1.421, Z_LINE - 0.0005)
BRAND_HALF_Y = 0.030

# Standard US Metro Yellow Pages Phone Book: 220mm (W) x 44mm (T) x 278mm (H), ~2.15 kg each
BOOK_HALF_X, BOOK_HALF_Z, BOOK_THICK = 0.110, 0.139, 0.044
BOOK_MASS_KG = 2.15
Z_STACK_CENTER = Z_LINE  # 1.240m -> spans Z=[1.101, 1.379], hero chin/eyes sit cleanly above!
Z_STACK_BASE = Z_STACK_CENTER - BOOK_HALF_Z  # 1.101m (rests on bench cradle / chest harness)
Z_STACK_TOP = Z_STACK_CENTER + BOOK_HALF_Z   # 1.379m
Z_BENCH_TOP = 0.900
N_BOOKS_HOOK = 2
N_BOOKS_SIX = 6
N_BOOKS = 8  # Total thickness = 8 * 0.044 = 0.352m (13.85 in), total mass = 17.2 kg (38 lb)

Y_STACK_BACK = 1.140  # Rear cover of final book (40mm clear of standing hero sternum Y=1.180)
Y_TWO_FRONT = Y_STACK_BACK - N_BOOKS_HOOK * BOOK_THICK     # 1.052m (2 chest-taped books)
Y_SIX_FRONT = Y_STACK_BACK - N_BOOKS_SIX * BOOK_THICK      # 0.876m (6 books ripped through)
Y_STACK_FRONT = Y_STACK_BACK - N_BOOKS * BOOK_THICK        # 0.788m (8 clamped books, zero gaps)
Y_BOOK8_FRONT = Y_STACK_FRONT + (N_BOOKS - 1) * BOOK_THICK  # 1.096m
Y_BULLET_STOP = Y_BOOK8_FRONT + 0.030  # 1.126m (stops deep inside Book #8, 14mm unpierced rear cushion!)
Y_HERO_CHEST, Y_HERO_BACK = 1.180, 1.390
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.038, 1  # 76mm circular optical X-ray portal on +X side (L-to-R motion)

ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.60, 2.60, -2.70, 2.60, 0.00, 3.10
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.30, -2.40, 2.30, 0.45, 2.65

HERO_CHEST_WORLD: Vec3 = (0.0, Y_HERO_CHEST, Z_LINE)
HERO_EYES_WORLD: Vec3 = (0.0, 1.245, 1.630)
HERO_NOSE_WORLD: Vec3 = (0.0, 1.215, 1.595)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.295, 1.635)
HERO_CROWN_Z = 1.765
HERO_CROWN_WORLD: Vec3 = (0.0, 1.295, HERO_CROWN_Z)

# VO-Locked V6 Event Timeline & 10-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "two_books_hit": 172, "six_books_entry": 224, "six_books_exit": 316,
    "rewind_start": 348, "rewind_end": 428,
    "stack_start": 444, "stack_lock": 556,
    "shot2_fire": 572, "brass_casing_2": 586, "bullet_cam_2": 590,
    "xray_start": 652, "stack_entry": 654, "plug_form": 840, "xray_end": 972,
    "bgm_silence_start": 1086, "bullet_stop": 1098, "bgm_resume": 1104,  # exact 18f = 300.0ms silence
    "stare_beat": 1204, "headshot_fire": 1268, "headshot_impact": 1272, "headshot_exit": 1276,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 78),
    "1B_CHEST_TWO_BOOKS": (79, 192),
    "1C_SIX_BOOKS_RIP": (193, 342),
    "2_REWIND_TRACK": (343, 438),
    "3_EIGHT_BOOK_STACK": (439, 564),
    "4A_SHOT2_BULLET_CAM": (565, 650),
    "4B_XRAY_PAPER_PLUG": (651, 978),
    "5_BOOK8_DEAD_STOP": (979, 1194),
    "6A_PROUD_REVEAL": (1195, 1267),
    "6B_SHOCK_HEADSHOT": (1268, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 192, 342, 438, 564, 650, 978, 1194, 1267)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573, "max_end_s": 21.15,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 44 frames (every 0.5s across 22.40s -> 30..1320)
_QA_ACTION_PEAKS = [
    2, 4, 6, 172, 224, 276, 316, 348, 388, 428, 556,
    574, 648, 654, 735, 842, 968, 1065, 1094, 1098, 1104, 1204,
    1269, 1274, 1328,
]  # 25 action peaks + 44 half-sec frames = 69 unique QA frames (all <= 1344; sub slots 330, 660, 1140)
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (330, 660, 1140)  # Active VO in subtitles.ass & QA_HERO_FRAMES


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

def book_stack_y(idx: int) -> float:
    """Center Y of stacked phone book `idx` (`0..7`), front-to-back with zero air gaps."""
    return Y_STACK_FRONT + (float(max(0, min(N_BOOKS - 1, int(idx)))) + 0.5) * BOOK_THICK

def stack_book_progress(idx: int, f: float) -> float:
    """Books #1..#8 slam tightly from rear/side into zero-gap compression across `f444..556`."""
    i = max(0, min(N_BOOKS - 1, int(idx)))
    t0 = float(EV["stack_start"]) + float(i) * 11.0
    return smoothstep(t0, t0 + 35.0, float(f))

def stack_book_pos_at(idx: int, f: float) -> Vec3:
    """Deterministic world-space center of Phone Book `idx` (`0..7`) across Beats 3..6B."""
    i, ff = max(0, min(N_BOOKS - 1, int(idx))), float(f)
    if ff < float(BEATS["3_EIGHT_BOOK_STACK"][0]):
        return (0.0, book_stack_y(i), Z_STACK_CENTER)
    pr = stack_book_progress(i, ff)
    x_off = (-0.16 if (i % 2 == 0) else 0.16) * (1.0 - pr)
    y_gap = -0.045 * (N_BOOKS - 1 - i) * (1.0 - pr)
    drop_z, sway_x = hero_heavy_walk_offset(ff)
    return (x_off + sway_x, book_stack_y(i) + y_gap, Z_STACK_CENTER + drop_z)

def hero_heavy_walk_offset(f: float) -> tuple[float, float]:
    """V6 shock headshot ending: zero stagger slump (`f1268..1344`)."""
    return (0.0, 0.0)

def paper_plug_growth_at(f: float) -> float:
    """Shredded paper blunt plug radius/mass growth `0->1` across X-ray (`f654..1098`)."""
    ff = float(f)
    return 0.0 if ff <= float(EV["stack_entry"]) else smoothstep(float(EV["stack_entry"]), float(EV["bullet_stop"]), ff) ** 0.85

def book8_bulge_at(f: float) -> float:
    """Book #8 unpierced rear-cover subtle bulge `0->1` across `f1020..1098`, holding cleanly."""
    ff = float(f)
    return 0.0 if ff <= 1020.0 else smoothstep(1020.0, float(EV["bullet_stop"]), ff)

def xray_weight_at(f: float) -> float:
    """Circular X-ray cutaway visibility weight across `xray_start=652..xray_end=972`."""
    ff = float(f)
    return clamp01(smoothstep(648.0, 654.0, ff) * (1.0 - smoothstep(970.0, 978.0, ff)))

def is_rewind_frame(f: float) -> bool:
    return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])

def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m) on `shot1_fire=2`, `shot2_fire=572`, and `headshot_fire=1268`."""
    ff = float(f)
    for f0, fp, fe in (
        (2.0, 5.0, 28.0),
        (float(EV["shot2_fire"]), float(EV["shot2_fire"]) + 3.0, float(EV["shot2_fire"]) + 24.0),
        (float(EV["headshot_fire"]), float(EV["headshot_fire"]) + 3.0, float(EV["headshot_fire"]) + 24.0),
    ):
        if f0 <= ff < fe:
            return -0.036 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180),
    (8.0, 78.0, Y_MUZZLE + 0.180, -0.520),
    (78.0, 172.0, -0.520, Y_TWO_FRONT),
    (172.0, 192.0, Y_TWO_FRONT, Y_STACK_BACK + 0.080),
    (192.0, 224.0, 0.560, Y_SIX_FRONT),
    (224.0, 316.0, Y_SIX_FRONT, Y_STACK_BACK),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (348.0, 376.0, 1.380, Y_SIX_FRONT),
    (376.0, 408.0, Y_SIX_FRONT, -0.450),
    (408.0, 428.0, -0.450, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_STACK_FRONT - Y_MUZZLE) / float(EV["stack_entry"] - EV["shot2_fire"])
_XRAY_DRAG_POW = 1.78  # Stronger deceleration as shredded paper plug widens


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 342.0:
        return _lerp(Y_STACK_BACK, 1.380, 1.0 - (1.0 - (ff - 316.0) / 26.0) ** 1.55)
    if ff <= 348.0:
        return 1.380
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 438.0:
        return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(428.0, 438.0, ff))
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


def _bullet_ctr_at(f: float) -> Vec3:
    """Geometric center of the 1.38x open-air hero bullet (constant -0.5*L*1.38 Y offset from nose -> d(cam-bullet)/df == 0)."""
    return (0.0, _bullet_y_at(f) - 0.5 * BULLET_LEN * 1.38, Z_LINE)


def bullet_hero_scale_at(f: float) -> float:
    """1.38x iconic V38 hero scale in open-air Bullet-Cam/Rewind, exact 1.00x in X-ray paper plug & Book #8 stop."""
    return SBC.v38_bullet_hero_scale(f, [(2, 78), (343, 438), (572, 650)], hero_scale=1.38)


def bullet_visible_at(f: float) -> bool:
    """Bullet visibility across Shot 1 + Rewind (`2..428`) and Shot 2 + Stop (`572..1194`)."""
    ff = float(f)
    return (2.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= 1194.0)


def _orbit_cam(
    ff: float, u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float, fs0: float, fs1: float,
    foc: Vec3 | None, orb: float, dol: float, az: float, shakes: tuple[tuple[float, float], ...] = (),
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orb, dolly_m=dol, arc_z=az)
    if shakes:
        dl, dt = SBC.v38_damped_shakes(ff, shakes)
        loc = (loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2])
        tgt = (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2])
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), 0.0)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """10-beat V6 (V38 Cinema) 9:16 choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    by = _bullet_y_at(ff)

    if ff <= 78.0:  # 1A: Zero-gap V38 Shot-1 Glock fire+k1 (1..12) -> 10f whip (12..22) -> Rear-3/4 Hero Bullet-Cam (22..78)
        return SBC.v38_shot1_cam_blend(
            ff, (1.00, -1.76, Z_LINE - 0.015), (0.0, -1.43, Z_LINE - 0.040),
            66.0, 11.0, _bullet_ctr_at, 78, f_fire=2, f_whip0=12, f_whip1=22, fstop_bc=7.1,
        )
    if ff <= 192.0:  # 1B: Front-3/4 standing hero + 2 chest-taped books (orbit-dolly + damped impact shake @ f172)
        return _orbit_cam(ff, (ff - 79.0) / 113.0, (1.30, -0.30, 1.48), (1.24, -0.18, 1.46), (0.0, 1.12, 1.38), (0.0, 1.12, 1.36), 34.0, 36.0, 2.4, 2.4, HERO_EYES_WORLD, 8.5, 0.18, 0.022, ((float(EV["two_books_hit"]), 0.009),))
    if ff <= 342.0:  # 1C: Front-3/4 hero framing around Goyal wearing 6 chest-mounted books (matches f0172/f0510!)
        return _orbit_cam(ff, (ff - 193.0) / 149.0, (1.42, -0.34, 1.50), (1.30, -0.06, 1.46), (0.0, 1.07, 1.36), (0.0, 1.12, 1.36), 31.0, 33.0, 3.2, 3.2, HERO_EYES_WORLD, 7.0, 0.14, 0.018, ((float(EV["six_books_entry"]), 0.007), (float(EV["six_books_exit"]), 0.008)))
    if ff <= 438.0:  # 2: Coaxial rewind keeping Goyal + chest 6-book stack centered (f343..392) then whipping back to Glock
        u, w_s, w_e = (ff - 343.0) / 95.0, smoothstep(343.0, 388.0, ff), smoothstep(388.0, 434.0, ff)
        y_tgt = max(-1.38, min(1.10, by + 0.48 * (1.0 - smoothstep(384.0, 424.0, ff))))
        z_tgt = _lerp(1.36, Z_LINE, smoothstep(388.0, 428.0, ff))
        loc = (_lerp(_lerp(1.62, 1.94, w_s), 1.08, w_e), max(-1.76, min(-0.22, y_tgt - _lerp(1.42, 0.42, w_e))), _lerp(_lerp(1.48, 1.44, w_s), 1.24, w_e))
        return (loc, (0.0, y_tgt, z_tgt), _lerp(_lerp(28.0, 23.5, w_s), 44.0, w_e), _lerp(3.2, 2.8, u), math.dist(loc, (0.0, _lerp(1.06, by, w_e), z_tgt)), SBC.v38_rewind_bank_deg(ff, 343, 438, -4.5))
    if ff <= 564.0:  # 3: Sweeping elevated orbit-dolly around 8-book stack slam + damped slam shake @ stack_lock=556
        return _orbit_cam(ff, (ff - 439.0) / 125.0, (1.22, -0.64, 1.74), (1.14, -0.54, 1.70), (0.0, 0.96, 1.34), (0.0, 0.98, 1.35), 29.0, 31.0, 3.4, 3.4, (0.0, 0.90, 1.42), 9.0, 0.22, 0.022, ((float(EV["stack_lock"]), 0.009),))
    if ff <= 650.0:  # 4A: Zero-gap V38 Shot-2 fire+k2 -> 10f whip -> Rear-3/4 Hero Bullet-Cam Chase (>=0.26m clear of Book #1)
        u0 = clamp01((ff - 565.0) / 14.0)
        return SBC.v38_shot2_cam_blend(
            ff, (_lerp(0.68, 0.65, u0), _lerp(-1.84, -1.80, u0), Z_LINE + 0.02),
            (0.0, _lerp(-1.43, -1.41, u0), Z_LINE - 0.03), _lerp(40.0, 41.2, u0), 5.6, _bullet_ctr_at, f_fire=int(EV["shot2_fire"]), fstop_bc=7.1,
        )
    if ff <= 978.0:  # 4B: Centered 114..122mm macro circular X-ray portal L-to-R through Books #1..#7
        u = (ff - 651.0) / 327.0
        d_x, lens_mm = _lerp(0.710, 0.660, u), _lerp(114.0, 122.0, u)
        dz = 0.05 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, _lerp(22.0, 26.0, u), d_x, 0.0)
    if ff <= 1194.0:  # 5: Pulled-back (~14%) macro cutaway on Book #8 dead stop (bezel |NDC X|<=0.78, bot Y<=68% clear of subs)
        return _orbit_cam(ff, (ff - 979.0) / 215.0, (0.395, 1.116, Z_LINE + 0.002), (0.378, 1.124, Z_LINE - 0.002), (0.0, 1.123, Z_LINE - 0.015), (0.0, 1.126, Z_LINE - 0.016), 56.0, 58.0, 32.0, 44.0, (0.0, Y_BULLET_STOP, Z_LINE), 6.0, 0.05, 0.012, ((float(EV["bullet_stop"]), 0.0030),))
    if ff <= 1267.0:  # 6A: Side-3/4 proud reveal ("You're finally bulletproof.") showing smoking entry crater & Book #8 rear bulge clearance
        return _orbit_cam(ff, (ff - 1195.0) / 72.0, (1.46, -0.28, 1.50), (1.40, -0.18, 1.49), (0.0, 1.10, 1.38), (0.0, 1.10, 1.39), 28.5, 30.0, 2.0, 2.0, HERO_EYES_WORLD, 7.0, 0.14, 0.018)
    # 6B: Shock headshot climax (`1268..1344`) — tight side-3/4 on hero head + 8-book chest armor with damped recoil/impact shakes!
    return _orbit_cam(ff, (ff - 1268.0) / 76.0, (1.36, -0.16, 1.52), (1.28, -0.06, 1.50), (0.0, 1.12, 1.41), (0.0, 1.14, 1.39), 30.5, 33.0, 2.2, 2.2, HERO_EYES_WORLD, 5.5, 0.10, 0.014, ((float(EV["headshot_fire"]), 0.008), (float(EV["headshot_impact"]), 0.014)))


camera_pose = camera_pose_tuple


def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}


def dof_dist_at(f: float) -> float: return camera_pose_tuple(f)[4]
def dof_fstop_at(f: float) -> float: return camera_pose_tuple(f)[3]
def focus_distance_at(f: float, cam_loc: Vec3, tgt: Vec3) -> float: return camera_pose_tuple(f)[4]


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff, by, sc = float(f), _bullet_y_at(f), bullet_hero_scale_at(f)
    if ff <= 78.0:
        if ff <= 16.0: return ((-0.015, Y_GUN_REAR, Z_LINE - 0.120), (0.015, Y_MUZZLE + 0.015, Z_LINE + 0.020))
        return ((-BULLET_RAD * sc, by - BULLET_LEN * sc, Z_LINE - BULLET_RAD * sc), (BULLET_RAD * sc, by, Z_LINE + BULLET_RAD * sc))
    if ff <= 192.0: return ((-0.200, Y_TWO_FRONT, 1.050), (0.200, Y_HERO_BACK, HERO_CROWN_Z))
    if ff <= 342.0: return ((-BOOK_HALF_X, Y_SIX_FRONT, Z_STACK_BASE), (BOOK_HALF_X, max(Y_STACK_BACK + 0.12, by), Z_STACK_TOP))
    if ff <= 438.0: return ((-0.045, by - 0.045, Z_LINE - 0.045), (0.045, by + 0.045, Z_LINE + 0.045))
    if ff <= 564.0: return ((-0.220, Y_STACK_FRONT, Z_STACK_BASE), (0.220, Y_HERO_BACK, HERO_CROWN_Z))
    if ff <= 650.0:
        if ff <= 582.0: return ((-0.015, Y_GUN_REAR, Z_LINE - 0.115), (0.015, max(Y_MUZZLE, by), Z_LINE + 0.020))
        return ((-BULLET_RAD * sc, by - BULLET_LEN * sc, Z_LINE - BULLET_RAD * sc), (BULLET_RAD * sc, by, Z_LINE + BULLET_RAD * sc))
    if ff <= 978.0: return ((-0.012, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.012, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1194.0: return ((-0.012, Y_BOOK8_FRONT - 0.010, Z_LINE - 0.036), (0.012, Y_STACK_BACK + 0.008, Z_LINE + 0.036))
    if ff <= 1267.0: return ((-0.200, Y_STACK_FRONT, 1.080), (0.200, Y_HERO_BACK, HERO_CROWN_Z))
    return ((-0.200, Y_STACK_FRONT, 1.080), (0.200, Y_HERO_BACK, HERO_CROWN_Z))


if __name__ == "__main__":
    assert SLUG == "how-many-phone-books-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1344 and abs(DURATION_S - 22.40) < 1e-9
    assert N_BOOKS == 8 and abs(Y_STACK_BACK - (Y_STACK_FRONT + N_BOOKS * BOOK_THICK)) < 1e-9
    assert EV["headshot_fire"] == 1268 and EV["headshot_impact"] == 1272 and EV["headshot_exit"] == 1276
    assert BEATS["6B_SHOCK_HEADSHOT"] == (1268, 1344) and SUBTITLE_SPEC["max_end_s"] == 21.15
    assert all(1 <= q <= TOTAL_FRAMES for q in QA_HERO_FRAMES) and {1269, 1274, 1328}.issubset(QA_HERO_FRAMES)
    assert EV["bgm_resume"] - EV["bgm_silence_start"] == 18
    assert Y_BOOK8_FRONT < Y_BULLET_STOP < Y_STACK_BACK and abs((Y_STACK_BACK - Y_BULLET_STOP) * 1000.0 - 14.0) < 0.5
    assert abs(bullet_pos_at(4)[1] - (Y_MUZZLE + 0.060)) < 1e-6 and abs(bullet_pos_at(6)[1] - (Y_MUZZLE + 0.120)) < 1e-6
    assert abs(bullet_hero_scale_at(42) - 1.38) < 1e-6 and abs(bullet_hero_scale_at(840) - 1.0) < 1e-6 and abs(bullet_hero_scale_at(1098) - 1.0) < 1e-6
    assert bullet_pos_at(650)[1] < Y_STACK_FRONT - 0.05 and (Y_STACK_FRONT - camera_pose_tuple(650)[0][1]) >= 0.25
    assert bullet_pos_at(978)[1] < Y_BOOK8_FRONT + 0.02 and HERO_EYES_WORLD[2] > Z_STACK_TOP + 0.20
    print(f"[p14_contract V6 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | 8 books Y=[{Y_STACK_FRONT:.3f},{Y_STACK_BACK:.3f}] | qa={len(QA_HERO_FRAMES)}")
