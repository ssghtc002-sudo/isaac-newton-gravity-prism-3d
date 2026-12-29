"""p21_contract.py — Pure-Python V6 (Shock-Headshot Cinema) SSOT for S3-21 `can-nokia-3310-stop-bullet` (ZERO bpy, <= 350L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "can-nokia-3310-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1416, 23.60, 1080, 1920
AUDIO_VERSION = "v6"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked V1 Ballistic Workshop, GOYAL S MO ZEV/TTI Glock 9mm & Real-Scale Nokia 3310 Geometry
Z_BENCH, Z_LINE, Y_MUZZLE = 0.880, 1.125, -1.250
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Muzzle +X rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.433, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT, BRAND_HALF_Y = "GOYAL S MO", 0.030
BRAND_POS: Vec3 = (0.0093, Y_MUZZLE - 0.071, Z_LINE - 0.0005)

# Exact Real Nokia 3310 Dimensions: 48mm (W/X) x 22mm (D/Y) x 113mm (H/Z)
NOKIA_W, NOKIA_THICK, NOKIA_H = 0.048, 0.022, 0.113
NOKIA_HALF_X, NOKIA_HALF_Y, NOKIA_HALF_Z = NOKIA_W * 0.5, NOKIA_THICK * 0.5, NOKIA_H * 0.5
Z_NOKIA_CENTER = Z_LINE
Z_NOKIA_BASE, Z_NOKIA_TOP = Z_NOKIA_CENTER - NOKIA_HALF_Z, Z_NOKIA_CENTER + NOKIA_HALF_Z
N_NOKIAS = 4
Y_SINGLE_NOKIA = 0.000
Y_SINGLE_FRONT, Y_SINGLE_BACK = Y_SINGLE_NOKIA - NOKIA_HALF_Y, Y_SINGLE_NOKIA + NOKIA_HALF_Y
Y_STACK_FRONT = -0.044
Y_PHONE3_FRONT = Y_STACK_FRONT + 2.0 * NOKIA_THICK     # 0.000m
Y_PHONE3_BACK = Y_STACK_FRONT + 3.0 * NOKIA_THICK      # +0.022m
Y_PHONE4_FRONT = Y_PHONE3_BACK                         # +0.022m
Y_STACK_BACK = Y_STACK_FRONT + N_NOKIAS * NOKIA_THICK  # +0.044m
Y_BULLET_STOP, Y_SHOT1_END = Y_PHONE3_BACK - 0.0025, 0.340  # +0.0195m stops dead inside Phone #3!

# Internal 22mm layer offsets from phone front face (-Y -> +Y) for X-ray cutaway
NOKIA_LAYERS_MM: tuple[tuple[str, float, float], ...] = (
    ("front_shell_polycarb", 0.0, 3.0),
    ("lcd_steel_midframe", 3.0, 6.5),
    ("pcb_circuit_board", 6.5, 9.5),
    ("nimh_battery_pack", 9.5, 19.0),
    ("rear_shell_polycarb", 19.0, 22.0),
)
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.032, 1  # Tight 64mm optical portal (+X side -> L-to-R matches Beat 4A!)

VICE_POS: Vec3 = (0.0, 0.0, Z_BENCH)
LAMP_POS: Vec3 = (-0.68, -0.18, Z_BENCH)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.60, 2.20, 0.00, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.35, 2.00, 0.45, 2.55

# Hero Actor (assets/goyal_hero_master.blend) standing safely behind/beside bench, facing -Y
HERO_ROOT_POS: Vec3 = (-0.34, 0.56, 0.0)
HERO_EYES_WORLD: Vec3 = (-0.28, 0.48, 1.48)
HERO_HEAD_CENTER: Vec3 = (-0.28, 0.54, 1.49)
HERO_CROWN_Z = 1.62
HERO_CROWN_WORLD: Vec3 = (-0.28, 0.54, HERO_CROWN_Z)
PHONE4_HERO_POS: Vec3 = (-0.10, 0.24, 1.34)  # Hero lifts untouched Phone #4 here during Beat 6A..6C

# VO-Locked V6 Event Timeline & 13-Beat 9:16 Structure (23.60s / 1416f synced to voice_manifest.json!)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "single_nokia_hit": 216, "single_nokia_exit": 240, "pcb_shred_peak": 360,
    "rewind_start": 491, "rewind_end": 540,
    "stack_start": 544, "stack_lock": 616,
    "shot2_fire": 646, "brass_casing_2": 660, "bullet_cam_2": 664,
    "xray_start": 710, "stack_entry": 712, "phone2_entry": 782, "steel_frame_hit": 842, "xray_end": 984,
    "bgm_silence_start": 1098, "bullet_stop": 1110, "bgm_resume": 1116,  # exact 18f = 300.0ms silence
    "phone4_lift": 1168, "boot_screen_on": 1258, "boot_chime": 1268,
    "headshot_fire": 1344, "headshot_impact": 1348, "headshot_exit": 1352,  # 22.40s shock twist!
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 78),
    "1B_SINGLE_NOKIA_STAKES": (79, 192),
    "1C_SINGLE_SHRED": (193, 348),
    "2_PCB_SHRED_MACRO": (349, 488),
    "3A_REWIND_TRACK": (489, 542),
    "3B_FOUR_NOKIA_STACK": (543, 642),
    "4A_SHOT2_BULLET_CAM": (643, 708),
    "4B_XRAY_SHELLS_BATT": (709, 832),
    "4C_XRAY_STEEL_FRAMES": (833, 988),
    "5_PHONE3_DEAD_STOP": (989, 1146),
    "6A_PHONE4_REVEAL": (1147, 1224),
    "6B_PHONE4_BOOT_MACRO": (1225, 1343),
    "6C_SHOCK_HEADSHOT": (1344, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 192, 348, 488, 542, 642, 708, 832, 988, 1146, 1224, 1343)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573, "max_end_s": 22.40,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 47 frames (every 0.5s across 23.60s; includes 1350)
_QA_ACTION_PEAKS = [
    2, 4, 6, 216, 242, 362, 491, 516, 542, 584, 616, 648,
    676, 706, 712, 782, 842, 984, 1098, 1116, 1168, 1268, 1345, 1350, 1400,
]  # 71 unique QA frames (all <= 1416, includes [1345, 1350, 1400])
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 960, 1290)  # Verified active VO in subtitles.ass & QA_HERO_FRAMES!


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

def nokia_stack_y(idx: int) -> float:
    """Center Y of stacked Nokia 3310 `idx` (`0..3`), front-to-back with zero gaps."""
    return Y_STACK_FRONT + (float(max(0, min(N_NOKIAS - 1, int(idx)))) + 0.5) * NOKIA_THICK

def stack_nokia_progress(idx: int, f: float) -> float:
    """Phone #1 stays seated in vice (`543..548`); Phones #2..#4 slide tight onto rail (`548..612`)."""
    i = max(0, min(N_NOKIAS - 1, int(idx)))
    if i == 0:
        return smoothstep(543.0, 548.0, float(f))
    t0 = 548.0 + float(i - 1) * 16.0
    return smoothstep(t0, t0 + 32.0, float(f))

def phone4_lift_factor(f: float) -> float:
    """Untouched Phone #4 lifts smoothly from bench vice into hero hand (`1168..1224`)."""
    return smoothstep(float(EV["phone4_lift"]), float(EV["phone4_lift"]) + 56.0, float(f))

def stack_nokia_pos_at(idx: int, f: float) -> Vec3:
    """Grounded world center of stacked Nokia `idx` (`0..3`); Beat 6 (`f>=1147`) seats stack 38mm deeper inside vise jaws."""
    i, ff = max(0, min(N_NOKIAS - 1, int(idx))), float(f)
    pr, dz_seat = stack_nokia_progress(i, ff), (-0.038 if ff >= float(BEATS["6A_PHONE4_REVEAL"][0]) else 0.0)
    base_pos: Vec3 = (0.0, nokia_stack_y(i), Z_NOKIA_CENTER + dz_seat + (0.075 * (1.0 - pr) if i > 0 else 0.0))
    if i == 3 and ff >= float(EV["phone4_lift"]):
        return _lv(base_pos, PHONE4_HERO_POS, phone4_lift_factor(ff))
    return base_pos

def stack_visible_at(f: float) -> bool:
    return float(f) >= float(BEATS["3B_FOUR_NOKIA_STACK"][0])

def single_nokia_visible_at(f: float) -> bool:
    return float(f) < float(BEATS["3B_FOUR_NOKIA_STACK"][0])

def phone3_dent_at(f: float) -> float:
    """Phone #3 rear shell bulge/dent (`0->1` across `1020..1110`, holds `1.0` after dead-stop)."""
    ff = float(f)
    return 0.0 if ff <= 1020.0 else smoothstep(1020.0, float(EV["bullet_stop"]), ff)

def phone4_boot_at(f: float) -> float:
    """Phone #4 backlit green LCD boot-up progress (`0->1` across `1258..1300`)."""
    ff = float(f)
    return 0.0 if ff < float(EV["boot_screen_on"]) else smoothstep(float(EV["boot_screen_on"]), 1300.0, ff)

def bullet_mushroom_at(f: float) -> float:
    """9mm copper-lead flattening factor (`0.0` sharp ogive -> `1.0` wide pancake inside Phone #3)."""
    ff, f0, f1 = float(f), float(EV["stack_entry"]), float(EV["bullet_stop"])
    if ff < f0: return 0.0
    u = clamp01((ff - f0) / max(1.0, f1 - f0))
    return clamp01(0.68 * (u ** 0.55) + 0.32 * smoothstep(f0, f1, ff))

def xray_weight_at(f: float) -> float:
    """Circular X-ray cutaway visibility weight across `xray_start=710..xray_end=984`."""
    ff = float(f)
    return clamp01(smoothstep(708.0, 714.0, ff) * (1.0 - smoothstep(982.0, 988.0, ff)))

def is_rewind_frame(f: float) -> bool:
    return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])

def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm locked-breech blowback: coaxial barrel at f_fire..f_fire+2, full slide recoil peak at f_fire+5."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 7.0, 28.0), (float(EV["shot2_fire"]), float(EV["shot2_fire"]) + 5.0, float(EV["shot2_fire"]) + 24.0)):
        if f0 <= ff < fe:
            if ff <= f0 + 2.0: return -0.004 * clamp01((ff - f0) / 2.0)
            return -0.004 - 0.032 * smoothstep(f0 + 2.0, fp, ff) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180),
    (8.0, 78.0, Y_MUZZLE + 0.180, -0.680),
    (78.0, 192.0, -0.680, -0.140),
    (192.0, 216.0, -0.140, Y_SINGLE_FRONT),
    (216.0, 240.0, Y_SINGLE_FRONT, Y_SINGLE_BACK),
    (240.0, 348.0, Y_SINGLE_BACK, Y_SHOT1_END),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (491.0, 505.0, Y_SHOT1_END, Y_SINGLE_BACK),
    (505.0, 515.0, Y_SINGLE_BACK, Y_SINGLE_FRONT),
    (515.0, 530.0, Y_SINGLE_FRONT, -0.620),
    (530.0, 540.0, -0.620, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_STACK_FRONT - Y_MUZZLE) / float(EV["stack_entry"] - EV["shot2_fire"])
_XRAY_DRAG_POW = 1.85


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 491.0:
        return Y_SHOT1_END
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 542.0:
        return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(540.0, 542.0, ff))
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["stack_entry"]), float(EV["bullet_stop"])
    if ff < f_s2:
        return Y_BULLET_CHAMBER
    if ff <= f_ent:
        return Y_MUZZLE + _SHOT2_AIR_V * (ff - f_s2)
    if ff <= f_stp:
        u = clamp01((ff - f_ent) / (f_stp - f_ent))
        return Y_STACK_FRONT + (Y_BULLET_STOP - Y_STACK_FRONT) * (1.0 - (1.0 - u) ** _XRAY_DRAG_POW)
    return Y_BULLET_STOP

def bullet_pos_at(f: float) -> Vec3: return (0.0, _bullet_y_at(f), Z_LINE)
def _bullet_mid_at(f: float) -> Vec3: return (0.0, _bullet_y_at(f) - 0.5 * BULLET_LEN, Z_LINE)
def bullet_visible_at(f: float) -> bool:
    ff = float(f)
    return (2.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= 1224.0)
def bullet_hero_scale_at(f: float) -> float:
    """Boost 9mm bullet to S3-01 V38 1.38x macro scale in open-air Bullet-Cam/Rewind; exact 1.00x in X-ray/stops."""
    return SBC.v38_bullet_hero_scale(f, [(2, 78), (489, 542), (646, 708)], hero_scale=1.38)

_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (float(EV["single_nokia_hit"]), 0.0045),
    (float(EV["steel_frame_hit"]), 0.0030),
    (float(EV["bullet_stop"]), 0.0040),
    (float(EV["headshot_impact"]), 0.0055),
)

def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0,
    orb: tuple[float, float, float] | None = None,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    if orb is not None: loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orb[0], dolly_m=orb[1], arc_z=orb[2])
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)

def _with_shakes(ff: float, pose: tuple[Vec3, Vec3, float, float, float, float]) -> tuple[Vec3, Vec3, float, float, float, float]:
    dl, dt = SBC.v38_damped_shakes(ff, _SHAKE_EVENTS)
    if dl == (0.0, 0.0, 0.0) and dt == (0.0, 0.0, 0.0): return pose
    loc, tgt, ln, fs, foc, roll = pose
    return ((loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2]), (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2]), ln, fs, foc, roll)

def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """13-beat V6 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    by = _bullet_y_at(ff)
    if ff <= 78.0:  # 1A: Zero-gap V38 Glock live-fire (f1..12) -> 10f whip -> Rear-3/4 Hero Bullet-Cam Chase (f22..78, f/7.1)
        return SBC.v38_shot1_cam_blend(ff, (0.96, -1.66, 1.11), (0.0, -1.33, 1.09), 66.0, 11.0, _bullet_mid_at, 78, f_fire=2, f_whip0=12, f_whip1=22, fstop_bc=7.1)
    if ff <= 192.0:  # 1B: Sweeping front-3/4 single Nokia 3310 clamped directly in front of hero head (both sharp @ f/6.3)
        return _lin_cam((ff - 79.0) / 113.0, (0.76, -0.88, 1.24), (0.70, -0.82, 1.23), (-0.07, 0.08, 1.075), (-0.06, 0.07, 1.075), 35.0, 37.0, 6.3, 6.3, (0.0, 0.12, 1.14), orb=(8.0, 0.16, 0.020))
    if ff <= 348.0:  # 1C: Front-3/4 ballistic pierce of single Nokia 3310 + damped hit shake (f216)
        return _with_shakes(ff, _lin_cam((ff - 193.0) / 155.0, (0.54, -0.30, 1.18), (0.56, -0.22, 1.17), (0.0, 0.01, 1.120), (0.0, 0.02, 1.120), 48.0, 46.0, 8.0, 8.0, (0.0, 0.0, Z_LINE), orb=(9.0, 0.14, 0.020)))
    if ff <= 488.0:  # 2: Rear-3/4 macro orbit (~22..31 deg off profile) showing blown exit cavity, PCB & debris depth
        return _lin_cam((ff - 349.0) / 139.0, (0.44, 0.28, 1.175), (0.46, 0.20, 1.155), (0.0, 0.014, 1.112), (0.0, 0.012, 1.110), 54.0, 56.0, 16.0, 16.0, (0.0, 0.010, Z_LINE))
    if ff <= 542.0:  # 3A: Coaxial time-rewind pulling cleanly wide at f524..542 so ENTIRE Glock+Rest stay inside |NDC X|<=0.84
        su, su_e = smoothstep(489.0, 542.0, ff), smoothstep(524.0, 542.0, ff); yt = max(-1.30, min(0.34, by))
        y_tgt, z_tgt = _lerp(yt + 0.024 * (1.0 - su), -1.355, su_e), _lerp(Z_LINE - 0.008, 1.075, su_e)
        loc = (_lerp(0.44, 0.72, su_e), _lerp(yt - _lerp(0.24, 0.34, su), -1.76, su_e), _lerp(1.160, 1.142, su_e))
        foc_pt = (0.0, _lerp(0.5 * (yt + y_tgt), -1.345, su_e), _lerp(Z_LINE, 1.090, su_e))
        return (loc, (0.0, y_tgt, z_tgt), _lerp(52.0, 40.0, su_e), 14.0, math.dist(loc, foc_pt), SBC.v38_rewind_bank_deg(ff, 489, 542, peak_deg=-4.5))
    if ff <= 642.0:  # 3B: Front-3/4 sweep showing 4-Nokia stack clamped directly in front of hero head (both sharp @ f/7.1)
        return _lin_cam((ff - 543.0) / 99.0, (0.76, -0.84, 1.34), (0.70, -0.78, 1.32), (-0.01, 0.13, 1.135), (-0.01, 0.12, 1.135), 35.0, 37.0, 7.1, 7.1, (0.0, 0.12, 1.14), orb=(8.0, 0.14, 0.020))
    if ff <= 708.0:  # 4A: Shot-2 crisp f646/648 Glock fire -> 10f whip -> 31mm Bullet-Cam @ f/7.1 (stack+head sharp!)
        return SBC.v38_shot2_cam_blend(ff, (0.66, -1.74, Z_LINE + 0.020), (0.0, -1.355, Z_LINE - 0.020), 42.0, 11.0, _bullet_mid_at, EV["shot2_fire"], f_whip_delay=6, whip_frames=10, lens_bc=31.0, fstop_bc=7.1, side_off=0.049, back_off=0.172, up_off=0.018)
    if ff <= 832.0:  # 4B: Centered +X X-ray keeping ALL 4 Nokias unclipped inside |NDC X|<=0.85 outside bezel
        u = (ff - 709.0) / 123.0; d_x, lens_mm = _lerp(1.12, 0.92, u), _lerp(108.5, 109.5, u)
        return ((d_x, by, Z_LINE - 0.006), (0.0, by, Z_LINE - 0.006), lens_mm, _lerp(22.0, 23.0, u), d_x, 0.0)
    if ff <= 988.0:  # 4C: Centered +X X-ray on steel mid-frames + damped steel_frame_hit shake (f842)
        u = (ff - 833.0) / 155.0; d_x, lens_mm = _lerp(0.92, 0.86, u), _lerp(109.5, 110.5, u)
        return _with_shakes(ff, ((d_x, by, Z_LINE - 0.005), (0.0, by, Z_LINE - 0.005), lens_mm, _lerp(23.0, 24.0, u), d_x, 0.0))
    if ff <= 1146.0:  # 5: Side-3/4 orbital macro across Phone #3-#4 gap + damped bullet_stop shake (f1110)
        return _with_shakes(ff, _lin_cam((ff - 989.0) / 157.0, (0.42, 0.140, 1.164), (0.38, 0.120, 1.158), (0.0, 0.024, 1.112), (0.0, 0.026, 1.112), 50.0, 54.0, 16.0, 20.0, (0.0, Y_BULLET_STOP, Z_LINE), orb=(8.0, 0.14, 0.018)))
    if ff <= 1224.0:  # 6A: Sweeping front-3/4 reveal as hero opens vice & lifts untouched Phone #4 clear
        return _lin_cam((ff - 1147.0) / 77.0, (0.86, -1.24, 1.42), (0.81, -1.16, 1.44), (-0.16, 0.28, 1.32), (-0.18, 0.32, 1.34), 32.0, 34.0, 3.2, 3.2, PHONE4_HERO_POS, orb=(7.5, 0.14, 0.020))
    if ff <= 1343.0:  # 6B: Crisp hero close-up of Phone #4 f1268 boot racking cleanly to hero eyes by f1320
        rf = smoothstep(1294.0, 1320.0, ff)
        foc_6b = _lv(PHONE4_HERO_POS, _lv(PHONE4_HERO_POS, HERO_EYES_WORLD, 0.78), rf)
        return _lin_cam((ff - 1225.0) / 118.0, (0.35, -0.58, 1.40), (0.32, -0.55, 1.40), (-0.12, 0.25, 1.362), (-0.12, 0.25, 1.368), 54.0, 56.0, 2.8 + 1.8 * rf, 2.8 + 1.8 * rf, foc_6b, orb=(7.0, 0.10, 0.018))
    # 6C_SHOCK_HEADSHOT (1344..1416): Front-3/4 hero holding glowing Phone #4 + shock-impact shake @ f1348!
    return _with_shakes(ff, _lin_cam((ff - 1344.0) / 72.0, (0.56, -0.96, 1.48), (0.50, -0.86, 1.48), (-0.21, 0.42, 1.39), (-0.21, 0.42, 1.39), 34.0, 36.0, 5.2, 5.2, _lv(HERO_EYES_WORLD, PHONE4_HERO_POS, 0.42), orb=(8.0, 0.18, 0.022)))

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
        if ff <= 12.0: return ((-0.015, Y_GUN_REAR, Z_LINE - 0.120), (0.015, Y_MUZZLE + 0.015, Z_LINE + 0.020))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 348.0: return ((-NOKIA_HALF_X - 0.01, Y_SINGLE_FRONT - 0.01, Z_NOKIA_BASE), (NOKIA_HALF_X + 0.01, Y_SINGLE_BACK + 0.04, Z_NOKIA_TOP))
    if ff <= 488.0: return ((-NOKIA_HALF_X, Y_SINGLE_FRONT, Z_NOKIA_BASE), (NOKIA_HALF_X, Y_SINGLE_BACK + 0.02, Z_NOKIA_TOP))
    if ff <= 542.0: return ((-0.035, by - 0.035, Z_LINE - 0.035), (0.035, by + 0.035, Z_LINE + 0.035))
    if ff <= 642.0: return ((-NOKIA_HALF_X - 0.02, Y_STACK_FRONT - 0.01, Z_NOKIA_BASE), (NOKIA_HALF_X + 0.02, Y_STACK_BACK + 0.01, Z_NOKIA_TOP))
    if ff <= 708.0:
        if ff <= 652.0: return ((-0.015, Y_GUN_REAR, Z_LINE - 0.120), (0.015, max(Y_MUZZLE, by), Z_LINE + 0.020))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 988.0: return ((-0.012, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.012, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1146.0: return ((-NOKIA_HALF_X, Y_PHONE3_FRONT, Z_NOKIA_BASE), (NOKIA_HALF_X, Y_STACK_BACK, Z_NOKIA_TOP))
    if ff <= 1224.0:
        p4 = stack_nokia_pos_at(3, ff)
        return ((min(-0.38, p4[0] - NOKIA_HALF_X), min(Y_STACK_FRONT, p4[1] - 0.02), Z_NOKIA_BASE), (max(0.06, p4[0] + NOKIA_HALF_X), 0.62, HERO_CROWN_Z))
    if ff <= 1343.0:
        px, py, pz = PHONE4_HERO_POS
        return ((px - NOKIA_HALF_X, py - NOKIA_HALF_Y, pz - NOKIA_HALF_Z), (px + NOKIA_HALF_X, py + NOKIA_HALF_Y, pz + NOKIA_HALF_Z))
    return ((-0.42, PHONE4_HERO_POS[1] - 0.02, 1.24), (0.00, 0.62, HERO_CROWN_Z))

if __name__ == "__main__":
    assert SLUG == "can-nokia-3310-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1416 and abs(DURATION_S - 23.60) < 1e-9
    assert EV["headshot_fire"] == 1344 and EV["headshot_impact"] == 1348 and EV["headshot_exit"] == 1352
    assert BEATS["6C_SHOCK_HEADSHOT"] == (1344, 1416) and SUBTITLE_SPEC["max_end_s"] == 22.40
    assert N_NOKIAS == 4 and abs(Y_STACK_BACK - (Y_STACK_FRONT + N_NOKIAS * NOKIA_THICK)) < 1e-9
    assert len(QA_HERO_FRAMES) == 71 and max(QA_HERO_FRAMES) <= TOTAL_FRAMES and {1345, 1350, 1400}.issubset(QA_HERO_FRAMES)
    assert EV["bgm_resume"] - EV["bgm_silence_start"] == 18 and Y_PHONE3_FRONT < Y_BULLET_STOP < Y_PHONE3_BACK < Y_STACK_BACK
    assert camera_pose_tuple(708)[0][1] < Y_STACK_FRONT - 0.25 and abs(bullet_hero_scale_at(42) - 1.38) < 1e-6 and abs((RES_Y - SUBTITLE_SPEC["margin_v"]) - 1510) == 0
    print(f"[p21_contract V6 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | 6C={BEATS['6C_SHOCK_HEADSHOT']} | qa={len(QA_HERO_FRAMES)} (max={max(QA_HERO_FRAMES)})")
