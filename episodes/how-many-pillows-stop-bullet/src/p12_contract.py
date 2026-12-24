"""p12_contract.py — Pure-Python SSOT for S3-12 `how-many-pillows-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-pillows-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1350, 22.50, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked Bedroom & Ballistic World Geometry (bullet travels +Y at X=0.0, Z=Z_LINE)
Z_LINE = 1.28
Y_MUZZLE = -1.35
Y_SINGLE_PILLOW = 0.78
Y_STACK_FRONT = 0.22
PILLOW_THICK = 0.105
N_PILLOWS = 8
Y_STACK_BACK = 1.060  # 0.22 + 8 * 0.105
Y_FOREHEAD = 1.160
Y_HERO_PELVIS = 1.34
Z_MATTRESS = 0.56
CLOCK_POS: Vec3 = (-0.92, 1.40, 0.58)
LAMP_POS: Vec3 = (-1.04, 1.55, 0.58)

# Room Interior Bounds, Safe Camera Limits, Hero & Prop Anchors
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.35, 2.35, -2.55, 2.35, 0.05, 2.80
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.10, -2.30, 2.15, 0.45, 2.40
Y_GUN_REAR, Y_BULLET_CHAMBER, Y_HEAD_EXIT = -1.570, Y_MUZZLE - 0.025, 1.365
Y_BULLET_STOP = Y_STACK_BACK + 0.032  # 1.092m (32mm rear bulge stop)
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0175, 0.01148, 0.00574
PILLOW_HALF_X, PILLOW_HALF_Z, XRAY_LENS_RAD = 0.240, 0.160, 0.048
BRAND_TEXT, BRAND_POS, BRAND_HALF_Y = "GOYAL S MO", (0.014, -1.445, 1.278), 0.032

HERO_FOREHEAD_WORLD: Vec3 = (0.0, Y_FOREHEAD, Z_LINE)
HERO_HEAD_EXIT_WORLD: Vec3 = (0.0, Y_HEAD_EXIT, Z_LINE)
HERO_EYES_WORLD: Vec3 = (0.0, 1.170, 1.250)
HERO_NOSE_WORLD: Vec3 = (0.0, 1.148, 1.205)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.260, 1.258)
HERO_CROWN_Z = 1.385
HERO_CROWN_WORLD: Vec3 = (0.0, 1.260, HERO_CROWN_Z)
CLOCK_FACE_CENTER: Vec3 = (CLOCK_POS[0], CLOCK_POS[1], CLOCK_POS[2] + 0.045)

# Synced Event Timeline & 11-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "shot1_fire": 2, "single_pillow_hit": 148, "head_entry": 200, "head_exit": 228,
    "rewind_start": 258, "rewind_end": 340, "stack_start": 350, "stack_lock": 480,
    "shot2_fire": 502, "stack_entry": 562, "xray_start": 576, "xray_end": 856,
    "bgm_silence_start": 864, "bullet_stop": 876, "bgm_resume": 882,
    "stare_bulge": 1005, "clock_cut": 1142, "blanket_pull": 1230, "eyes_close": 1280,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_M1911_MACRO": (1, 72), "1B_BED_PANIC_SINGLE": (73, 165), "1C_PILLOW_EXIT_HEAD": (166, 255),
    "2_REWIND_TRACK": (256, 345), "3_EIGHT_PILLOW_STACK": (346, 495), "4A_SHOT2_BULLET_CAM": (496, 570),
    "4B_XRAY_SNOWBALL": (571, 860), "5_BULGE_MACRO": (861, 990), "6A_STARE_BULGE": (991, 1141),
    "6B_CLOCK_555": (1142, 1225), "6C_DUVET_SLEEP": (1226, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (72, 165, 255, 345, 495, 570, 860, 990, 1141, 1225)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 388,
    "outline_px": 4, "shadow_px": 2, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.566, "max_end_s": 21.50,
}

QA_HERO_FRAMES: list[int] = [
    3, 30, 60, 90, 120, 150, 175, 204, 232, 265, 295, 325, 355, 385, 415,
    445, 475, 504, 535, 564, 595, 625, 655, 685, 715, 745, 775, 805, 835, 868,
    882, 915, 945, 975, 1008, 1045, 1080, 1115, 1152, 1185, 1215, 1245, 1275, 1305, 1335,
]


def clamp01(x: float) -> float:
    """Clamp scalar `x` to `[0.0, 1.0]`."""
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))


def smoothstep(e0: float, e1: float, x: float) -> float:
    """Cubic Hermite smoothstep from `e0` to `e1`."""
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return float(a) + (float(b) - float(a)) * float(t)


def _lv(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))


def _hermite(p0: float, p1: float, m0: float, m1: float, dt: float, u: float) -> float:
    u2, u3 = u * u, u * u * u
    return (2.0 * u3 - 3.0 * u2 + 1.0) * p0 + (u3 - 2.0 * u2 + u) * (m0 * dt) + (-2.0 * u3 + 3.0 * u2) * p1 + (u3 - u2) * (m1 * dt)


def pillow_stack_y(idx: int) -> float:
    """Center Y of stacked pillow `idx` (`0..7`), front-to-back."""
    return Y_STACK_FRONT + (float(max(0, min(N_PILLOWS - 1, int(idx)))) + 0.5) * PILLOW_THICK


def stack_pillow_progress(idx: int, f: float) -> float:
    """Staggered 8-pillow slam progress `0->1` across `f350..480`."""
    t0 = 350.0 + float(max(0, min(N_PILLOWS - 1, int(idx)))) * 14.5
    return smoothstep(t0, t0 + 28.5, float(f))


def pillow8_bulge_at(f: float) -> float:
    """Pillow #8 rear-fabric dome bulge: `0->1` (`862..878`), holds `1.0` (`878..1141`), relaxes to `0.75`."""
    ff = float(f)
    if ff <= 862.0:
        return 0.0
    if ff <= 878.0:
        return smoothstep(862.0, 878.0, ff)
    return 1.0 if ff <= 1141.0 else 1.0 - 0.25 * smoothstep(1141.0, 1185.0, ff)


def blanket_pull_at(f: float) -> float:
    """Duvet pull-up factor: `0.0` until `f1230`, smoothstep `1230..1285` to `1.0`."""
    ff = float(f)
    return 0.0 if ff <= 1230.0 else smoothstep(1230.0, 1285.0, ff)


def xray_weight_at(f: float) -> float:
    """Circular X-ray cutaway visibility weight across `xray_start=576..xray_end=856`."""
    ff = float(f)
    return clamp01(smoothstep(572.0, 578.0, ff) * (1.0 - smoothstep(852.0, 858.0, ff)))


def is_rewind_frame(f: float) -> bool:
    """True during the reverse-time rewind window (`258..340`)."""
    return 258.0 <= float(f) <= 340.0


def gun_slide_recoil(f: float) -> float:
    """M1911 slide blowback travel along `-Y` (m) on `shot1_fire=2` and `shot2_fire=502`."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 5.0, 32.0), (502.0, 505.0, 524.0)):
        if f0 <= ff < fe:
            return -0.044 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.044 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 72.0, Y_MUZZLE, -0.820), (72.0, 148.0, -0.820, Y_SINGLE_PILLOW),
    (148.0, 165.0, Y_SINGLE_PILLOW, 0.905), (165.0, 200.0, 0.905, Y_FOREHEAD), (200.0, 228.0, Y_FOREHEAD, Y_HEAD_EXIT),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (258.0, 280.0, 1.520, Y_FOREHEAD), (280.0, 295.0, Y_FOREHEAD, Y_SINGLE_PILLOW),
    (295.0, 325.0, Y_SINGLE_PILLOW, -0.680), (325.0, 340.0, -0.680, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_STACK_FRONT - Y_MUZZLE) / (562.0 - 502.0)
_XRAY_START_Y, _XRAY_POW = 0.375, 1.35
_XRAY_V0 = _XRAY_POW * (Y_BULLET_STOP - _XRAY_START_Y) / (876.0 - 576.0)


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 255.0:
        return _lerp(Y_HEAD_EXIT, 1.520, 1.0 - (1.0 - (ff - 228.0) / 27.0) ** 1.65)
    if ff <= 258.0:
        return 1.520
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 345.0:
        return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(340.0, 345.0, ff))
    if ff < 502.0:
        return Y_BULLET_CHAMBER
    if ff <= 562.0:
        return Y_MUZZLE + _SHOT2_AIR_V * (ff - 502.0)
    if ff <= 576.0:
        return _hermite(Y_STACK_FRONT, _XRAY_START_Y, _SHOT2_AIR_V, _XRAY_V0, 14.0, (ff - 562.0) / 14.0)
    if ff <= 876.0:
        return _XRAY_START_Y + (Y_BULLET_STOP - _XRAY_START_Y) * (1.0 - (1.0 - (ff - 576.0) / 300.0) ** _XRAY_POW)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3:
    """Deterministic world-space `.45 ACP` bullet nose position `(0.0, y, Z_LINE)`."""
    return (0.0, _bullet_y_at(f), Z_LINE)


def bullet_visible_at(f: float) -> bool:
    """Bullet visibility across Shot 1 + Rewind (`2..340`) and Shot 2 + Stop/Stare (`502..1141`)."""
    ff = float(f)
    return (2.0 <= ff <= 340.0) or (502.0 <= ff <= 1141.0)


def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """11-beat 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    by = _bullet_y_at(ff)

    if ff <= 72.0:  # 1A: M1911 .45 ACP macro live-fire + GOYAL S MO stencil
        u = (ff - 1.0) / 71.0
        k = math.exp(-(ff - 2.0) * 0.42) * math.sin((ff - 2.0) * 2.5) if 2.0 <= ff <= 16.0 else 0.0
        loc = (_lerp(1.16, 1.10, u), _lerp(-1.88, -1.82, u) - 0.004 * k, _lerp(1.26, 1.27, u) + 0.005 * k)
        tgt = (0.0, _lerp(-1.45, -1.44, u), _lerp(1.22, 1.225, u) + 0.002 * k)
        return (loc, tgt, _lerp(65.0, 68.0, u), 11.0, math.dist(loc, (0.0, -1.45, 1.25)), 0.0)
    if ff <= 165.0:  # 1B: Front-3/4 bed panic & single-pillow hit (f=148)
        return _lin_cam((ff - 73.0) / 92.0, (1.42, -0.32, 1.28), (1.36, -0.20, 1.27), (0.0, 1.02, 1.14), (0.0, 1.04, 1.15), 32.0, 34.5, 5.6, 5.6, HERO_EYES_WORLD)
    if ff <= 255.0:  # 1C: Tight side-3/4 pillow exit & forehead pass (f=200..228)
        return _lin_cam((ff - 166.0) / 89.0, (1.48, 1.06, 1.28), (1.52, 1.22, 1.28), (0.0, 1.12, 1.22), (0.0, 1.20, 1.22), 35.0, 34.0, 6.3, 6.3, HERO_FOREHEAD_WORLD)
    if ff <= 345.0:  # 2: Reverse-time rewind tracking bullet back into M1911 muzzle
        u = (ff - 256.0) / 89.0
        loc = (_lerp(1.18, 0.92, u), max(-1.72, min(1.42, by - 0.14)), _lerp(1.27, 1.26, u))
        tgt = (0.0, max(-1.46, min(1.52, by)), 1.23)
        return (loc, tgt, _lerp(46.0, 58.0, u), 8.0, math.dist(loc, (0.0, by, Z_LINE)), -3.5 * math.sin(math.pi * u))
    if ff <= 495.0:  # 3: Dynamic low-3/4 8-pillow stack slam (ray-clear to eyes)
        return _lin_cam((ff - 346.0) / 149.0, (1.96, 0.56, 1.04), (1.90, 0.62, 1.10), (0.0, 0.79, 1.16), (0.0, 0.79, 1.18), 21.5, 22.8, 8.0, 8.0, HERO_EYES_WORLD)
    if ff <= 570.0:  # 4A: Shot 2 launch -> exact d(cam-bullet)/df==0 Bullet-Cam chase (520..565)
        lock_loc: Vec3 = (0.145, by - 0.165, Z_LINE + 0.022)
        lock_tgt: Vec3 = (0.0, by + 0.045, Z_LINE - 0.006)
        if ff < 520.0:
            w, u0 = smoothstep(502.0, 520.0, ff), clamp01((ff - 496.0) / 6.0)
            loc = _lv((_lerp(0.68, 0.66, u0), _lerp(-1.88, -1.86, u0), 1.29), lock_loc, w)
            tgt = _lv((0.0, _lerp(-1.45, -1.43, u0), 1.23), lock_tgt, w)
            return (loc, tgt, 36.0, _lerp(11.0, 14.0, w), math.dist(loc, (0.0, by, Z_LINE)), 0.0)
        if ff <= 565.0:
            return (lock_loc, lock_tgt, 36.0, 14.0, math.dist(lock_loc, (0.0, by, Z_LINE)), 0.0)
        w2 = smoothstep(565.0, 570.0, ff)
        loc = (_lerp(0.145, 0.165, w2), _lerp(_bullet_y_at(565.0) - 0.165, 0.140, w2), Z_LINE + 0.022)
        return (loc, lock_tgt, 36.0, 14.0, math.dist(loc, (0.0, by, Z_LINE)), 0.0)
    if ff <= 860.0:  # 4B: Macro circular X-ray snowball cutaway — locked at NDC (0.0, +0.06), f/18..f/22
        u = (ff - 571.0) / 289.0
        d_x, lens_mm = _lerp(0.620, 0.540, u), _lerp(82.0, 86.0, u)
        dz = 0.06 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, _lerp(18.0, 22.0, u), d_x, 0.0)
    if ff <= 990.0:  # 5: Extreme macro Pillow #8 back-face bulge + hero nose/eyes
        return _lin_cam((ff - 861.0) / 129.0, (0.82, 1.125, 1.242), (0.74, 1.132, 1.245), (0.0, 1.125, 1.240), (0.0, 1.132, 1.242), 62.0, 66.0, 11.0, 13.0, (0.0, 1.128, 1.250))
    if ff <= 1141.0:  # 6A: Front-3/4 stunned stare at smoking bulge (ray-clear to eyes)
        return _lin_cam((ff - 991.0) / 150.0, (1.18, 0.94, 1.25), (1.12, 0.96, 1.26), (0.0, 1.21, 1.23), (0.0, 1.21, 1.24), 38.0, 40.0, 6.3, 6.3, HERO_EYES_WORLD)
    if ff <= 1225.0:  # 6B: Crisp bedside 5:55 digital clock & warm table lamp close-up
        return _lin_cam((ff - 1142.0) / 83.0, (-0.76, 0.36, 0.77), (-0.80, 0.46, 0.76), (-0.98, 1.46, 0.74), (-0.98, 1.46, 0.73), 38.0, 41.0, 8.0, 8.0, CLOCK_FACE_CENTER)
    # 6C: Front close-up deadpan -> duvet pull-up (1230..1285) & eyes close (1280)
    return _lin_cam((ff - 1226.0) / 124.0, (0.14, 0.24, 1.26), (0.08, 0.34, 1.255), (0.0, 1.20, 1.18), (0.0, 1.20, 1.21), 48.0, 56.0, 4.0, 3.5, HERO_EYES_WORLD)


camera_pose = camera_pose_tuple


def camera_pose_at(f: float) -> dict[str, Any]:
    """Full camera pose dict supporting both `lens`/`lens_mm` and `focus`/`focus_dist` keys."""
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}


def dof_dist_at(f: float) -> float:
    """Camera focus distance (m) at frame `f`."""
    return camera_pose_tuple(f)[4]


def dof_fstop_at(f: float) -> float:
    """Camera aperture f-stop at frame `f`."""
    return camera_pose_tuple(f)[3]


def focus_distance_at(f: float, cam_loc: Vec3, tgt: Vec3) -> float:
    """Legacy focus-distance helper delegating to `dof_dist_at`."""
    return camera_pose_tuple(f)[4]


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff, by = float(f), _bullet_y_at(f)
    if ff <= 72.0:
        return ((-0.020, Y_GUN_REAR, 1.140), (0.020, Y_MUZZLE + 0.025, 1.305))
    if ff <= 165.0:
        return ((-0.240, Y_SINGLE_PILLOW - 0.055, 0.960), (0.240, Y_HEAD_EXIT, HERO_CROWN_Z))
    if ff <= 255.0:
        return ((-0.110, min(0.900, max(0.830, by - BULLET_LEN)), 1.120), (0.110, max(Y_HEAD_EXIT, by), HERO_CROWN_Z))
    if ff <= 345.0:
        return ((-0.040, by - 0.045, Z_LINE - 0.045), (0.040, by + 0.045, Z_LINE + 0.045))
    if ff <= 495.0:
        return ((-PILLOW_HALF_X, Y_STACK_FRONT, 1.040), (PILLOW_HALF_X, Y_HEAD_EXIT, HERO_CROWN_Z))
    if ff <= 570.0:
        if ff <= 505.0:
            return ((-0.020, Y_GUN_REAR, 1.150), (0.020, max(Y_MUZZLE, by), 1.305))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 860.0:
        return ((-0.011, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.011, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 990.0:
        return ((-0.040, Y_STACK_BACK - 0.015, 1.185), (0.040, HERO_EYES_WORLD[1] + 0.020, 1.320))
    if ff <= 1141.0:
        return ((-0.105, Y_STACK_BACK, 1.125), (0.105, Y_HEAD_EXIT, HERO_CROWN_Z))
    if ff <= 1225.0:
        return ((-1.140, 1.360, 0.580), (-0.840, 1.620, 0.920))
    return ((-0.105, 1.140, 1.110), (0.105, Y_HEAD_EXIT, HERO_CROWN_Z))


if __name__ == "__main__":
    assert SLUG == "how-many-pillows-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1350 and AUDIO_VERSION == "v1"
    assert abs(Y_STACK_BACK - (Y_STACK_FRONT + N_PILLOWS * PILLOW_THICK)) < 1e-9
    assert len(QA_HERO_FRAMES) == 45 and EV["bgm_resume"] - EV["bgm_silence_start"] == 18
    for fr, ey in ((2, Y_MUZZLE), (148, Y_SINGLE_PILLOW), (200, Y_FOREHEAD), (228, Y_HEAD_EXIT), (340, Y_MUZZLE), (502, Y_MUZZLE), (562, Y_STACK_FRONT), (876, Y_BULLET_STOP)):
        assert abs(bullet_pos_at(fr)[1] - ey) < 1e-9
    assert abs(Y_BULLET_STOP - 1.092) < 1e-9 and pillow8_bulge_at(862) == 0.0 and pillow8_bulge_at(878) == 1.0
    assert pillow8_bulge_at(1141) == 1.0 and abs(pillow8_bulge_at(1250) - 0.75) < 1e-9
    assert blanket_pull_at(1230) == 0.0 and blanket_pull_at(1285) == 1.0
    assert stack_pillow_progress(0, 350) == 0.0 and stack_pillow_progress(7, 480) == 1.0
    print(f"[p12_contract PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | stop_y={Y_BULLET_STOP:.3f}m | qa={len(QA_HERO_FRAMES)}")
