"""p12_contract.py — Pure-Python V6 SSOT for S3-12 `how-many-pillows-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-pillows-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1260, 21.00, 1080, 1920
AUDIO_VERSION = "v6"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked V6 Bedroom, GOYAL S MO ZEV/TTI Glock 9mm & Grounded 7-Pillow Ballistic Geometry
Z_LINE = 1.175
Y_MUZZLE = -1.350
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Muzzle +X rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.533, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm FMJ
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: Vec3 = (0.0093, -1.421, Z_LINE - 0.0005)
BRAND_HALF_Y = 0.030

Z_MATTRESS, Z_STACK_BASE = 0.560, 0.720  # Grounded solidly inside duvet cradle (Z=0.720, ZERO float!)
PILLOW_HALF_X, PILLOW_HALF_Z, PILLOW_THICK = 0.255, 0.250, 0.115  # 50cm tall -> Z_LINE=1.175 sits 45mm below top!
Z_STACK_CENTER = Z_STACK_BASE + PILLOW_HALF_Z  # 0.970m -> spans Z=[0.720, 1.220]
Z_STACK_TOP = Z_STACK_CENTER + PILLOW_HALF_Z   # 1.220m (hero eyes Z=1.250 peek 30mm cleanly over top!)
N_PILLOWS = 7
Y_SINGLE_PILLOW = 0.780
Y_STACK_FRONT = 0.255
Y_PILLOW7_FRONT = Y_STACK_FRONT + (N_PILLOWS - 1) * PILLOW_THICK  # 0.945m
Y_STACK_BACK = Y_STACK_FRONT + N_PILLOWS * PILLOW_THICK           # 1.060m
Y_BULLET_STOP = Y_STACK_BACK + 0.063  # 1.123m (63mm smooth dome -> exact 25.0mm = 1.0in from nose!)
Y_FOREHEAD, Y_HEAD_EXIT, Y_HERO_PELVIS = 1.160, 1.365, 1.340
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.036, 1  # Tight 72mm optical portal (+X side -> L-to-R matches Beat 4A!)
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # Strictly past final frame 1260 so 7-pillow stack stays locked through inclusive end!
STACK_FLOOR_DROP_POS: Vec3 = (0.88, 0.32, 0.14)

CLOCK_POS: Vec3 = (-0.92, 1.40, 0.58)
LAMP_POS: Vec3 = (-1.04, 1.55, 0.58)
CLOCK_FACE_CENTER: Vec3 = (CLOCK_POS[0], CLOCK_POS[1], CLOCK_POS[2] + 0.045)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.35, 2.35, -2.55, 2.35, 0.05, 2.80
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.10, -2.30, 2.15, 0.45, 2.40

HERO_FOREHEAD_WORLD: Vec3 = (0.0, Y_FOREHEAD, 1.280)
HERO_FACE_IMPACT_WORLD: Vec3 = (0.0, Y_FOREHEAD, Z_LINE)
HERO_HEAD_EXIT_WORLD: Vec3 = (0.0, Y_HEAD_EXIT, Z_LINE)
HERO_EYES_WORLD: Vec3 = (0.0, 1.170, 1.250)
HERO_NOSE_WORLD: Vec3 = (0.0, 1.148, 1.205)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.260, 1.258)
HERO_CROWN_Z = 1.385
HERO_CROWN_WORLD: Vec3 = (0.0, 1.260, HERO_CROWN_Z)

# VO-Locked V6 Event Timeline & 10-Beat 9:16 Structure (SSOT across 3D, Audio & QA; all frames <= 1260)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "pillow1_hit": 296, "single_pillow_hit": 296, "head_entry": 342, "head_exit": 358,
    "rewind_start": 382, "rewind_end": 460,
    "stack_start": 474, "stack_lock": 594,
    "shot2_fire": 626, "brass_casing_2": 640, "bullet_cam_2": 644,
    "stack_entry": 704, "xray_start": 702, "xray_end": 928,
    "bgm_silence_start": 1086, "bullet_stop": 1098, "bgm_resume": 1104,  # exact 18f = 300.0ms silence
    "stare_beat": 1150, "stare_bulge": 1150,
    "headshot_fire": 1192, "headshot_impact": 1196, "headshot_exit": 1200,
    "clock_cut": 1192, "stack_drop": STACK_DROP_FRAME, "blanket_pull": TOTAL_FRAMES, "eyes_close": TOTAL_FRAMES,
}


class _BeatsDict(dict[str, tuple[int, int]]):
    """Canonical V6 BEATS mapping with safe backward-compat aliases for legacy post-1190 keys (all <= 1260)."""
    _ALIASES: dict[str, str] = {"6B_CLOCK_555": "6B_SHOCK_HEADSHOT", "6C_DUVET_SLEEP": "6B_SHOCK_HEADSHOT"}
    def __missing__(self, key: str) -> tuple[int, int]:
        if key in self._ALIASES: return self[self._ALIASES[key]]
        raise KeyError(key)
    def get(self, key: str, default: Any = None) -> Any:
        return self[self._ALIASES[key]] if key in self._ALIASES else super().get(key, default)


BEATS: dict[str, tuple[int, int]] = _BeatsDict({
    "1A_GLOCK_MACRO": (1, 78),
    "1B_BED_PANIC_SINGLE": (79, 204),
    "1C_PILLOW_EXIT_HEAD": (205, 378),
    "2_REWIND_TRACK": (379, 468),
    "3_SEVEN_PILLOW_STACK": (469, 618),
    "4A_SHOT2_BULLET_CAM": (619, 696),
    "4B_XRAY_SNOWBALL": (697, 936),
    "5_BULGE_MACRO": (937, 1140),
    "6A_STARE_BULGE": (1141, 1191),
    "6B_SHOCK_HEADSHOT": (1192, TOTAL_FRAMES),
})
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 204, 378, 468, 618, 696, 936, 1140)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 388,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.566, "max_end_s": 19.90,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 42 frames (every 0.5s across 21.0s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 296, 342, 358, 382, 424, 460, 534, 594, 628, 664, 694,
    704, 760, 796, 860, 924, 980, 1094, 1098, 1104, 1150, 1192, 1193, 1196, 1198, 1245,
]  # 29 exact action-peak frames -> 42 + 29 = 71 QA frames total (all <= 1260)!
QA_HERO_FRAMES: list[int] = sorted(f for f in set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS) if f <= TOTAL_FRAMES)
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 1050, 1170)  # Verified active VO in subtitles.ass & QA_HERO_FRAMES!


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0))); return t * t * (3.0 - 2.0 * t)
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))

def pillow_stack_y(idx: int) -> float:
    """Center Y of stacked pillow `idx` (`0..6`), front-to-back."""
    return Y_STACK_FRONT + (float(max(0, min(N_PILLOWS - 1, int(idx)))) + 0.5) * PILLOW_THICK

def stack_pillow_progress(idx: int, f: float) -> float:
    """Pillows #1..#3 settle grounded on centerline (`469..474`, 1.0 by f474/480); #4..#7 slide `476..572`."""
    i = max(0, min(N_PILLOWS - 1, int(idx)))
    return smoothstep(469.0, 474.0, float(f)) if i < 3 else smoothstep(476.0 + float(i - 3) * 18.0, 518.0 + float(i - 3) * 18.0, float(f))

def stack_pillow_pos_at(idx: int, f: float) -> Vec3:
    """Grounded 7-pillow center: #1..#3 on centerline X=0.0; #4..#7 collinear on-mattress glide (-0.14 -> 0.0)."""
    i = max(0, min(N_PILLOWS - 1, int(idx))); pr = stack_pillow_progress(i, f)
    return ((0.0 if i < 3 else -0.14) * (1.0 - pr), pillow_stack_y(i), Z_STACK_CENTER)

def stack_visible_at(f: float) -> bool:
    """7-pillow stack stays visible from Beat 3 through the V6 shock headshot finale (`469..1260`)."""
    return float(BEATS["3_SEVEN_PILLOW_STACK"][0]) <= float(f) <= float(TOTAL_FRAMES)

def pillow7_bulge_at(f: float) -> float:
    """Pillow #7 rear-fabric smooth dome bulge: `0->1` (`970..1098`), holds `1.0` through `1260`."""
    ff = float(f)
    if ff <= 970.0: return 0.0
    if ff <= float(EV["bullet_stop"]): return smoothstep(970.0, float(EV["bullet_stop"]), ff)
    return 1.0

pillow8_bulge_at = pillow7_bulge_at  # Backward-compatible alias

def blanket_pull_at(f: float) -> float:
    """Legacy duvet pull helper: stays `0.0` across V6 (`1..1260`)."""
    ff, f0 = float(f), float(EV["blanket_pull"]); return 0.0 if ff <= f0 else smoothstep(f0, f0 + 66.0, ff)

def xray_weight_at(f: float) -> float:
    """Full-shell X-ray cutaway visibility weight across `xray_start=702..xray_end=930`."""
    ff = float(f); return clamp01(smoothstep(698.0, 704.0, ff) * (1.0 - smoothstep(928.0, 935.0, ff)))

def is_rewind_frame(f: float) -> bool: return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])

def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m) on `shot1_fire=2` and `shot2_fire=626`."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 5.0, 28.0), (float(EV["shot2_fire"]), float(EV["shot2_fire"]) + 3.0, float(EV["shot2_fire"]) + 24.0)):
        if f0 <= ff < fe:
            return -0.036 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0

_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180), (8.0, 78.0, Y_MUZZLE + 0.180, -0.780), (78.0, 204.0, -0.780, 0.640),
    (204.0, 296.0, 0.640, Y_SINGLE_PILLOW), (296.0, 342.0, Y_SINGLE_PILLOW, Y_FOREHEAD), (342.0, 358.0, Y_FOREHEAD, Y_HEAD_EXIT),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (382.0, 404.0, 1.520, Y_FOREHEAD), (404.0, 420.0, Y_FOREHEAD, Y_SINGLE_PILLOW),
    (420.0, 444.0, Y_SINGLE_PILLOW, -0.640), (444.0, 460.0, -0.640, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_STACK_FRONT - Y_MUZZLE) / float(EV["stack_entry"] - EV["shot2_fire"])
_XRAY_DRAG_POW = 1.65

def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0: return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1: return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 378.0: return _lerp(Y_HEAD_EXIT, 1.520, 1.0 - (1.0 - (ff - 358.0) / 20.0) ** 1.65)
    if ff <= 382.0: return 1.520
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1: return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 468.0: return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(460.0, 468.0, ff))
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["stack_entry"]), float(EV["bullet_stop"])
    if ff < f_s2: return Y_BULLET_CHAMBER
    if ff <= f_ent: return Y_MUZZLE + _SHOT2_AIR_V * (ff - f_s2)
    if ff <= f_stp: return Y_STACK_FRONT + (Y_BULLET_STOP - Y_STACK_FRONT) * (1.0 - (1.0 - clamp01((ff - f_ent) / (f_stp - f_ent))) ** _XRAY_DRAG_POW)
    return Y_BULLET_STOP

def bullet_pos_at(f: float) -> Vec3:
    """Deterministic world-space 9mm FMJ bullet nose position `(0.0, y, Z_LINE)`."""
    return (0.0, _bullet_y_at(f), Z_LINE)

def bullet_visible_at(f: float) -> bool:
    """Bullet visibility across Shot 1 + Rewind (`2..460`) and Shot 2 + Stop/Finale (`626..1260`)."""
    ff = float(f); return (2.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= float(TOTAL_FRAMES))

_HERO_SCALE_WINS: tuple[tuple[int, int], ...] = (
    (2, BEATS["1A_GLOCK_MACRO"][1]), (EV["rewind_start"], EV["rewind_end"]), (EV["shot2_fire"], BEATS["4A_SHOT2_BULLET_CAM"][1]),
)
_IMPACT_SHAKES: tuple[tuple[float, float], ...] = (
    (float(EV["pillow1_hit"]), 0.008), (float(EV["head_entry"]), 0.010), (float(EV["stack_lock"]), 0.009),
    (float(EV["bullet_stop"]), 0.005), (float(EV["headshot_impact"]), 0.014),
)
_CUT_SET: frozenset[int] = frozenset(HARD_CUT_PRE_FRAMES)
SPENT_BULLET_POS: Vec3 = (-0.172, 1.152, 0.992)

def bullet_hero_scale_at(f: float) -> float:
    """1.38x ribbed hero bullet on Bullet-Cam/Rewind; 1.55x prominent in Beat 4B teardown; 1.00x in Beat 5 stop."""
    ff = float(f)
    if float(BEATS["4B_XRAY_SNOWBALL"][0]) <= ff <= float(BEATS["4B_XRAY_SNOWBALL"][1]):
        return 1.55
    return SBC.v38_bullet_hero_scale(ff, _HERO_SCALE_WINS, hero_scale=1.38)

def _add3(a: Vec3, b: Vec3) -> Vec3: return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

def _smootherstep(e0: float, e1: float, x: float) -> float:
    t = clamp01((float(x) - float(e0)) / max(1e-9, float(e1) - float(e0)))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

def _diopter_lerp(d0: float, d1: float, u: float) -> float:
    return float(SBC.diopter_focus_lerp(max(0.03, float(d0)), max(0.03, float(d1)), clamp01(u)))

def _handheld_at(f: float, lens_mm: float, active: bool) -> tuple[Vec3, float]:
    fi = int(round(f))
    if not active or fi <= 1 or fi >= TOTAL_FRAMES or fi in _CUT_SET: return (0.0, 0.0, 0.0), 0.0
    return SBC.loop_handheld_offset(float(f), TOTAL_FRAMES, float(lens_mm), amp_m=0.0022, amp_deg=0.18, active=True)

def _orbit_cam(
    ff: float, u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, orbit_deg: float = 0.0, dolly_m: float = 0.0, arc_z: float = 0.0,
    dl: Vec3 = (0.0, 0.0, 0.0), dt: Vec3 = (0.0, 0.0, 0.0), roll: float = 0.0,
    foc_rack: tuple[Vec3, Vec3, float] | None = None, handheld: bool = True,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt, lens_mm = _lv(l0, l1, u), _lv(t0, t1, u), _lerp(ln0, ln1, u)
    if abs(orbit_deg) > 1e-4 or abs(dolly_m) > 1e-4 or abs(arc_z) > 1e-4:
        loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orbit_deg, dolly_m=dolly_m, arc_z=arc_z)
    h_loc, h_roll = _handheld_at(ff, lens_mm, handheld)
    loc, tgt = _add3(_add3(loc, dl), h_loc), _add3(tgt, dt)
    fd = _diopter_lerp(math.dist(loc, foc_rack[0]), math.dist(loc, foc_rack[1]), foc_rack[2]) if foc_rack else math.dist(loc, tgt if foc is None else foc)
    return (loc, tgt, lens_mm, _lerp(fs0, fs1, u), max(0.03, fd), roll + h_roll)

def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """10-beat V6 9:16 cinema camera: f/7.1 Bullet-Cam, full-frame pillow teardown & tight MCU shock headshot finale."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f))); by = _bullet_y_at(ff); dl, dt = SBC.v38_damped_shakes(ff, _IMPACT_SHAKES)

    if ff <= 78.0:  # 1A: Glock + uncropped Ransom-Rest (f1..12) -> 10f diopter whip -> f/7.1 Bullet-Cam (sharp target!)
        l1, t1, ln1, fs1, fc1, r1 = SBC.v38_shot1_cam_blend(ff, (0.77, -1.71, 1.155), (0.0, -1.458, 1.132), 43.5, 8.0, bullet_pos_at, 78, f_fire=2, f_whip0=12, f_whip1=22, lens_bc=29.5, fstop_bc=7.1, up_off=0.024)
        w1 = smoothstep(12.0, 22.0, ff)
        if 12.0 < ff <= 22.0: fc1 = _diopter_lerp(math.dist(l1, (0.0, -1.458, 1.132)), math.dist(l1, (0.0, by, Z_LINE)), _smootherstep(12.0, 22.0, ff))
        return (l1, (t1[0] + 0.009 * w1, t1[1], t1[2]), ln1, fs1, max(0.03, fc1), r1)
    if ff <= 204.0:  # 1B: Bed panic + diopter 1/d rack pillow -> eyes (f112..148)
        return _orbit_cam(ff, (ff - 79.0) / 125.0, (1.48, -0.22, 1.30), (1.38, -0.14, 1.29), (0.0, 1.02, 1.13), (0.0, 1.04, 1.14), 32.0, 34.5, 3.2, 2.8, None, 8.0, 0.18, 0.022, foc_rack=((0.0, Y_SINGLE_PILLOW, Z_LINE), HERO_EYES_WORLD, _smootherstep(112.0, 148.0, ff)))
    if ff <= 378.0:  # 1C: Front-3/4 single-pillow pierce (f296) & head pass (f342) + damped shakes
        return _orbit_cam(ff, (ff - 205.0) / 173.0, (1.36, 0.14, 1.28), (1.32, 0.24, 1.28), (0.0, 0.96, 1.18), (0.0, 1.12, 1.19), 28.5, 30.5, 3.5, 3.2, HERO_FACE_IMPACT_WORLD, -8.0, 0.18, 0.022, dl, dt)
    if ff <= 468.0:  # 2: Uncropped front-3/4 rewind at -4.5deg bank + subtle handheld breathing
        u = (ff - 379.0) / 89.0; u_gl = smoothstep(0.48, 1.0, u); s_arc = math.sin(math.pi * u); s_mid = math.sin(math.pi * smoothstep(0.14, 0.88, u))
        y_tgt = max(-1.445, min(1.180, by + (0.24 * math.sin(math.pi * clamp01(u / 0.84)) if u < 0.84 else 0.0) - 0.055 * (u_gl ** 1.4)))
        lens_rw = _lerp(24.5 - 1.5 * s_arc, 44.0, u_gl); h_loc, h_roll = _handheld_at(ff, lens_rw, True)
        loc = _add3((_lerp(1.78 + 0.24 * s_arc, 1.16, u_gl) - 1.15 * s_mid, max(-1.72, min(0.16, y_tgt - _lerp(0.96 + 0.10 * s_arc, 0.88, u_gl) - 0.34 * s_mid)), _lerp(1.30 - 0.07 * s_arc, 1.17, u_gl) + 0.40 * s_mid), h_loc)
        tgt = (-0.15 * s_mid, y_tgt, Z_LINE - _lerp(0.040, 0.025, u_gl) - 0.06 * s_mid)
        return (loc, tgt, lens_rw, 4.0, math.dist(loc, (0.0, by, Z_LINE)), SBC.v38_rewind_bank_deg(ff, EV["rewind_start"], EV["rewind_end"], -4.5) + 0.35 * h_roll)
    if ff <= 618.0:  # 3: Elevated front-3/4 sweeping dolly over grounded 7-pillow stack + stack-lock shake
        return _orbit_cam(ff, (ff - 469.0) / 149.0, (1.14, -0.82, 1.84), (1.08, -0.74, 1.82), (0.0, 0.74, 1.02), (0.0, 0.78, 1.03), 24.8, 25.4, 4.0, 3.8, HERO_EYES_WORLD, 7.5, 0.14, 0.020, dl, dt)
    if ff <= 696.0:  # 4A: Shot-2 -> 10f whip -> Elevated Rear-3/4 f/7.1 Bullet-Cam (sharp 7-pillow stack & hero ahead!)
        u0, wb = clamp01((ff - 619.0) / 14.0), smoothstep(633.0, 643.0, ff)
        gl2, gt2 = (_lerp(0.73, 0.70, u0), _lerp(-1.89, -1.85, u0), Z_LINE + 0.018), (0.0, _lerp(-1.454, -1.438, u0), Z_LINE - 0.028)
        l4, t4, ln4, fs4, fc4, r4 = SBC.v38_shot2_cam_blend(ff, gl2, gt2, 38.0, 8.0, bullet_pos_at, EV["shot2_fire"], 7, 10, lens_bc=22.0, fstop_bc=7.1, side_off=0.081, back_off=0.225, up_off=0.226)
        if 633.0 < ff <= 643.0: fc4 = _diopter_lerp(math.dist(l4, gt2), math.dist(l4, (0.0, by, Z_LINE)), _smootherstep(633.0, 643.0, ff))
        return (l4, (t4[0] + 0.036 * wb, t4[1], t4[2] - 0.036 * wb), ln4, fs4, max(0.03, fc4), r4)
    if ff <= 936.0:  # 4B: Full-frame slow-mo translucent pillow teardown on +X side of Pillows #1..#6 (74..82mm, f/14)
        u = (ff - 697.0) / 239.0; d_x, lens_mm = _lerp(0.82, 0.75, u), _lerp(74.0, 82.0, u)
        loc, tgt = (d_x, by - 0.08, Z_LINE + 0.018), (0.0, by + 0.02, Z_LINE - 0.020)
        return (loc, tgt, lens_mm, _lerp(14.0, 14.5, u), math.dist(loc, (0.0, by, Z_LINE)), 0.0)
    if ff <= 1140.0:  # 5: Macro orbit on Pillow #7 bulge + diopter 1/d rack bulge -> nose (25mm gap, f/5.6->6.3)
        y_bg = _lerp(Y_STACK_BACK, Y_BULLET_STOP, pillow7_bulge_at(ff))
        return _orbit_cam(ff, (ff - 937.0) / 203.0, (0.99, 0.81, 1.285), (0.95, 0.84, 1.280), (0.0, 1.192, 1.184), (0.0, 1.200, 1.186), 39.0, 41.0, 5.6, 6.3, None, -7.0, 0.14, 0.018, dl, dt, foc_rack=((0.0, y_bg, Z_LINE), HERO_NOSE_WORLD, _smootherstep(1088.0, 1120.0, ff)))
    # 6A/6B: Tight right front-3/4 MCU ("Still alive." eyes NDC Y +0.18..+0.26) -> sudden f1192 shock headshot + f1196 jolt!
    return _orbit_cam(ff, (ff - 1141.0) / 119.0, (0.58, 0.34, 1.58), (0.53, 0.41, 1.54), (0.02, 1.19, 1.135), (0.01, 1.20, 1.140), 36.5, 39.5, 3.0, 2.6, HERO_EYES_WORLD, -4.0, 0.06, 0.012, dl, dt)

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
        if ff <= 12.0: return ((-0.015, Y_GUN_REAR, 1.055), (0.015, Y_MUZZLE + 0.015, 1.195))
        return ((-BULLET_RAD * sc, by - BULLET_LEN * sc, Z_LINE - BULLET_RAD * sc), (BULLET_RAD * sc, by, Z_LINE + BULLET_RAD * sc))
    if ff <= 204.0: return ((-PILLOW_HALF_X, Y_SINGLE_PILLOW - 0.06, 0.920), (PILLOW_HALF_X, Y_HEAD_EXIT, HERO_CROWN_Z))
    if ff <= 378.0: return ((-0.120, min(Y_SINGLE_PILLOW, max(0.740, by - BULLET_LEN)), 1.060), (0.120, max(Y_HEAD_EXIT, by), HERO_CROWN_Z))
    if ff <= 468.0: return ((-0.040, by - 0.045, Z_LINE - 0.045), (0.040, by + 0.045, Z_LINE + 0.045))
    if ff <= 618.0: return ((-PILLOW_HALF_X, Y_STACK_FRONT, Z_STACK_BASE), (PILLOW_HALF_X, Y_HEAD_EXIT, HERO_CROWN_Z))
    if ff <= 696.0:
        if ff <= 633.0: return ((-0.015, Y_GUN_REAR, 1.060), (0.015, max(Y_MUZZLE, by), 1.195))
        return ((-BULLET_RAD * sc, by - BULLET_LEN * sc, Z_LINE - BULLET_RAD * sc), (BULLET_RAD * sc, by, Z_LINE + BULLET_RAD * sc))
    if ff <= 936.0: return ((-0.032, by - 0.055, Z_LINE - 0.055), (0.032, by + 0.055, Z_LINE + 0.055))
    if ff <= 1140.0: return ((-0.085, Y_STACK_BACK - 0.010, 1.135), (0.085, Y_HEAD_EXIT, HERO_CROWN_Z))
    return ((-0.105, Y_STACK_BACK, 1.100), (0.105, Y_HEAD_EXIT, HERO_CROWN_Z))

if __name__ == "__main__":
    assert SLUG == "how-many-pillows-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1260 and abs(DURATION_S - 21.00) < 1e-9
    assert EV["headshot_fire"] == 1192 and EV["headshot_impact"] == 1196 and EV["headshot_exit"] == 1200
    assert abs(SUBTITLE_SPEC["max_end_s"] - 19.90) < 1e-9 and max(QA_HERO_FRAMES) <= 1260
    assert all(f in QA_HERO_FRAMES for f in (4, 30, 90, 296, 342, 424, 534, 628, 664, 760, 860, 980, 1098, 1150, 1193, 1198, 1245))
    assert all(b1 <= TOTAL_FRAMES for _, b1 in BEATS.values()) and BEATS["6B_SHOCK_HEADSHOT"] == (1192, 1260)
    assert N_PILLOWS == 7 and abs(Y_STACK_BACK - (Y_STACK_FRONT + N_PILLOWS * PILLOW_THICK)) < 1e-9
    assert EV["bgm_resume"] - EV["bgm_silence_start"] == 18 and abs((HERO_NOSE_WORLD[1] - Y_BULLET_STOP) * 1000.0 - 25.0) < 0.5
    assert abs(bullet_pos_at(4)[1] - (Y_MUZZLE + 0.060)) < 1e-6 and abs(bullet_hero_scale_at(42) - 1.38) < 1e-6 and abs(bullet_hero_scale_at(796) - 1.55) < 1e-6
    assert abs(dof_fstop_at(42) - 7.1) < 1e-6 and abs(dof_fstop_at(664) - 7.1) < 1e-6
    assert bullet_pos_at(936)[1] < Y_PILLOW7_FRONT and stack_visible_at(1260) and Z_STACK_BASE == 0.720
    print(f"[p12_contract V6 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | headshot={EV['headshot_fire']}..{EV['headshot_exit']} | qa={len(QA_HERO_FRAMES)}")
