"""p17_contract.py — Pure-Python V1 SSOT for S3-17 `how-many-sandbags-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-sandbags-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1440, 24.00, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked V1 Outdoor Range, GOYAL S MO ZEV/TTI Glock 9mm, Red Brick Pier & Single Military Sandbag Geometry
Z_GROUND, Z_BENCH, Z_LINE = 0.000, 0.860, 1.150  # Bench top Z=0.860; bore Z=1.150 (ZERO floating props!)
Y_MUZZLE = -1.350
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Muzzle +X rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.533, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT, BRAND_HALF_Y = "GOYAL S MO", 0.030
BRAND_POS: Vec3 = (0.0093, -1.421, Z_LINE - 0.0005)

# Solid Red Clay Brick Pier (-X side so +X sandbag X-ray & Bullet-Cam are 100% unoccluded!)
X_BRICK, BRICK_HALF_X, BRICK_HEIGHT = -0.580, 0.190, 0.440
Y_BRICK_FRONT, Y_BRICK_BACK = 0.420, 0.620
Z_BRICK_BASE, Z_BRICK_TOP = Z_BENCH, Z_BENCH + BRICK_HEIGHT  # [0.860, 1.300]
BRICK_HIT_POS: Vec3 = (X_BRICK, Y_BRICK_FRONT, Z_LINE)

# Single Plump Military Burlap Sandbag (Centerline X=0.0, grounded on bench Z=0.860..1.300)
X_BAG, BAG_HALF_X, BAG_THICK = 0.000, 0.230, 0.260  # 10.2-inch thick filled military burlap bag
BAG_HEIGHT_FULL, BAG_HEIGHT_EMPTY = 0.440, 0.085    # Full plump -> flat limp empty burlap sack
Y_BAG_FRONT, Y_BAG_BACK = 0.420, 0.420 + BAG_THICK  # [0.420, 0.680]
Z_BAG_BASE, Z_BAG_TOP = Z_BENCH, Z_BENCH + BAG_HEIGHT_FULL  # [0.860, 1.300]
Z_BAG_CENTER = Z_BAG_BASE + BAG_HEIGHT_FULL * 0.5  # 1.080m
Y_BULLET_STOP = Y_BAG_FRONT + 0.125  # 0.545m -> 12.5 cm (4.9 inches) verified quartz-sand stop depth!
BAG_HOLE_POS: Vec3 = (X_BAG, Y_BAG_FRONT, Z_LINE)
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.042, 1  # 84mm circular X-ray on +X side (L-to-R matches Bullet-Cam)

# Hero Actor (goyal_hero_master.blend, MPFB2 facing -Y, crouched behind sandbag at Y=1.02m)
Y_FOREHEAD, Y_HERO_PELVIS, HERO_CROWN_Z = 1.020, 1.180, 1.480
HERO_EYES_WORLD: Vec3 = (0.0, 1.030, 1.345)   # Peeks cleanly 45mm above plump sandbag top (Z=1.300)!
HERO_NOSE_WORLD: Vec3 = (0.0, 1.008, 1.300)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.115, 1.355)
HERO_CROWN_WORLD: Vec3 = (0.0, 1.115, HERO_CROWN_Z)

RANGE_X_MIN, RANGE_X_MAX, RANGE_Y_MIN, RANGE_Y_MAX, RANGE_Z_MIN, RANGE_Z_MAX = -4.50, 4.50, -3.50, 5.20, 0.00, 4.00
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 3.20, -2.60, 2.80, 0.55, 2.60

# VO-Locked V1 Event Timeline & 10-Beat 9:16 Structure (1:1 synced to voice_manifest.json)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "brick_hit_1": 96, "sandbag_stop_1": 172,
    "brick_hit_2": 308, "brick_hit_3": 336, "brick_shatter": 356,
    "shot2_fire": 384, "brass_casing_2": 398, "bullet_cam_2": 404,
    "bag_entry": 536, "xray_start": 541, "chains_lock": 632,
    "bullet_stop": 828, "xray_end": 858,
    "bgm_silence_start": 924, "bgm_resume": 942,  # exact 18f = 300.0ms digital BGM silence (15.40..15.70s)
    "burst_shot_1": 948, "burst_shot_2": 976, "burst_shot_3": 1004,
    "sand_pour_start": 1044, "sand_pour_peak": 1104, "sack_collapse_end": 1172,
    "hero_shock": 1200, "hero_glance_brick": 1308,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 72),
    "1B_BRICK_VS_BAG": (73, 216),
    "1C_BRICK_CHIPS": (217, 378),
    "2_BULLET_CAM": (379, 540),
    "3_XRAY_CHAINS": (541, 726),
    "4_XRAY_STOP": (727, 864),
    "5_REPEAT_HOLE": (865, 1038),
    "6_SAND_POUR": (1039, 1176),
    "7A_EMPTY_SACK": (1177, 1296),
    "7B_BRICK_GLANCE": (1297, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (72, 216, 378, 540, 726, 864, 1038, 1176, 1296)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,  # Y = 1510 px!
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573, "max_end_s": 22.72,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 48 frames (every 0.5s across 24.0s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 96, 172, 308, 336, 356, 386, 448, 526, 536,
    632, 776, 828, 928, 950, 978, 1006, 1046, 1106, 1204, 1396,
]  # 23 non-multiple-of-30 action-peak frames -> 48 + 23 = 71 unique QA frames!
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 660, 1140)  # Verified active VO in subtitles.ass & QA_HERO_FRAMES!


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


def brick_damage_at(f: float) -> float:
    """Progressive brittle brick spalling & Voronoi chipping (`0.0 -> 1.0`) across Shots 1..4 on brick."""
    ff = float(f)
    d = 0.28 * smoothstep(float(EV["brick_hit_1"]), float(EV["brick_hit_1"]) + 10.0, ff)
    d += 0.24 * smoothstep(float(EV["brick_hit_2"]), float(EV["brick_hit_2"]) + 10.0, ff)
    d += 0.24 * smoothstep(float(EV["brick_hit_3"]), float(EV["brick_hit_3"]) + 10.0, ff)
    d += 0.24 * smoothstep(float(EV["brick_shatter"]), float(EV["brick_shatter"]) + 14.0, ff)
    return clamp01(d)


def xray_weight_at(f: float) -> float:
    """Circular X-ray cutaway visibility weight across `xray_start..xray_end`."""
    ff, f0, f1 = float(f), float(EV["xray_start"]), float(EV["xray_end"])
    return clamp01(smoothstep(f0 - 4.0, f0 + 4.0, ff) * (1.0 - smoothstep(f1 - 4.0, f1 + 6.0, ff)))


def force_chain_progress_at(f: float) -> float:
    """Branching quartz friction-chain spread factor (`0.0 -> 1.0`) inside sandbag X-ray."""
    ff, f_ent, f_stp = float(f), float(EV["bag_entry"]), float(EV["bullet_stop"])
    return 0.0 if ff <= f_ent else clamp01(smoothstep(f_ent, f_stp, ff))


def hole_diameter_at(f: float) -> float:
    """Torn burlap entry-hole diameter (m): 12mm after single hit, widens to 58mm across 3-round burst."""
    ff = float(f)
    d = 0.012 * smoothstep(float(EV["bag_entry"]), float(EV["bag_entry"]) + 6.0, ff)
    d += 0.014 * smoothstep(float(EV["burst_shot_1"]), float(EV["burst_shot_1"]) + 6.0, ff)
    d += 0.016 * smoothstep(float(EV["burst_shot_2"]), float(EV["burst_shot_2"]) + 6.0, ff)
    d += 0.016 * smoothstep(float(EV["burst_shot_3"]), float(EV["burst_shot_3"]) + 6.0, ff)
    return d


def bag_deflate_at(f: float) -> float:
    """Sandbag drainage & collapse progress (`0.0` plump -> `1.0` flat empty sack)."""
    return smoothstep(float(EV["sand_pour_start"]), float(EV["sack_collapse_end"]), float(f))


def sand_pour_rate_at(f: float) -> float:
    """Normalized sand waterfall flow rate (`0.0..1.0`) pouring out of the widened burlap hole."""
    ff, f0, fp, f1 = float(f), float(EV["sand_pour_start"]), float(EV["sand_pour_peak"]), float(EV["sack_collapse_end"])
    if ff < f0 - 6.0 or ff > f1 + 18.0:
        return 0.0
    return clamp01(smoothstep(f0 - 4.0, f0 + 18.0, ff) * (1.0 - smoothstep(fp + 48.0, f1 + 14.0, ff)))


def bag_top_z_at(f: float) -> float:
    """Current sandbag top Z (m), dropping smoothly from `1.300m` to `0.945m` as quartz sand drains out."""
    return _lerp(Z_BAG_TOP, Z_BAG_BASE + BAG_HEIGHT_EMPTY, bag_deflate_at(f))


def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m) on hook, sandbag test, and 3-round repeat-hole burst."""
    ff = float(f)
    for k in ("shot1_fire", "shot2_fire", "burst_shot_1", "burst_shot_2", "burst_shot_3"):
        f0 = float(EV[k])
        fp, fe = f0 + 3.0, f0 + 20.0
        if f0 <= ff < fe:
            return -0.036 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


def _bullet_xy_at(f: float) -> tuple[float, float]:
    """Deterministic `(x, y)` of active 9mm FMJ slug across brick hook, Bullet-Cam/X-ray sandbag stop, & burst."""
    ff = float(f)
    if ff < float(EV["shot1_fire"]):
        return (0.0, Y_BULLET_CHAMBER)
    if ff <= float(EV["brick_hit_1"]):
        u = clamp01((ff - float(EV["shot1_fire"])) / float(EV["brick_hit_1"] - EV["shot1_fire"]))
        return (_lerp(0.0, X_BRICK, u), _lerp(Y_MUZZLE, Y_BRICK_FRONT, u))
    if ff < float(EV["shot2_fire"]):
        if float(EV["sandbag_stop_1"]) - 18.0 <= ff <= float(EV["sandbag_stop_1"]) + 12.0:
            u = clamp01((ff - (float(EV["sandbag_stop_1"]) - 18.0)) / 18.0)
            return (X_BAG, _lerp(-0.30, Y_BULLET_STOP, 1.0 - (1.0 - u) ** 1.6))
        return (X_BRICK, Y_BRICK_FRONT)
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["bag_entry"]), float(EV["bullet_stop"])
    if ff <= f_ent:
        return (X_BAG, _lerp(Y_MUZZLE, Y_BAG_FRONT, clamp01((ff - f_s2) / (f_ent - f_s2))))
    if ff <= f_stp:
        u = clamp01((ff - f_ent) / (f_stp - f_ent))
        return (X_BAG, Y_BAG_FRONT + (Y_BULLET_STOP - Y_BAG_FRONT) * (1.0 - (1.0 - u) ** 2.15))
    if ff < float(EV["burst_shot_1"]):
        return (X_BAG, Y_BULLET_STOP)
    for b_key in ("burst_shot_1", "burst_shot_2", "burst_shot_3"):
        fb = float(EV[b_key])
        if fb <= ff <= fb + 14.0:
            return (X_BAG, _lerp(Y_MUZZLE, Y_BAG_FRONT + 0.04, clamp01((ff - fb) / 14.0)))
    return (X_BAG, Y_BULLET_STOP)


def bullet_pos_at(f: float) -> Vec3:
    """Deterministic world-space 9mm FMJ bullet nose position `(x, y, Z_LINE)`."""
    bx, by = _bullet_xy_at(f)
    return (bx, by, Z_LINE)


def bullet_visible_at(f: float) -> bool:
    """Bullet visibility across Shot 1 (`2..112`), Sandbag comparison, Shot 2 + X-Ray, & 3-round burst."""
    ff = float(f)
    if 2.0 <= ff <= float(EV["brick_hit_1"]) + 4.0:
        return True
    if float(EV["sandbag_stop_1"]) - 18.0 <= ff <= float(EV["sandbag_stop_1"]) + 6.0:
        return True
    if float(EV["shot2_fire"]) <= ff <= float(EV["xray_end"]) + 6.0:
        return True
    return any(float(EV[k]) <= ff <= float(EV[k]) + 14.0 for k in ("burst_shot_1", "burst_shot_2", "burst_shot_3"))


def hero_eyes_world_at(f: float) -> Vec3:
    """Live world-space hero eye midpoint `(x, y, z)` for razor-sharp Beat 6B/7A/7B DoF focus lock."""
    ff = float(f)
    if ff < 1120.0:
        return HERO_EYES_WORLD
    if ff < 1177.0:
        return _lv((0.002, 1.020, 1.457), (0.006, 1.000, 1.445), clamp01((ff - 1120.0) / 57.0))
    if ff <= 1296.0:
        return _lv((0.006, 1.000, 1.445), (-0.025, 0.986, 1.439), clamp01((ff - 1177.0) / 119.0))
    return _lv((-0.032, 0.985, 1.438), (-0.060, 0.980, 1.424), clamp01((ff - 1297.0) / 143.0))


def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """10-beat V1 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    _, by = _bullet_xy_at(ff)

    if ff <= 72.0:  # 1A: ZEV/TTI Glock 9mm macro live-fire + GOYAL S MO embossed slide
        u = (ff - 1.0) / 71.0
        k = math.exp(-(ff - 2.0) * 0.42) * math.sin((ff - 2.0) * 2.5) if 2.0 <= ff <= 16.0 else 0.0
        loc = (_lerp(0.98, 0.92, u), _lerp(-1.76, -1.70, u) - 0.004 * k, _lerp(1.14, 1.15, u) + 0.005 * k)
        tgt = (0.0, _lerp(-1.43, -1.42, u), _lerp(1.115, 1.120, u) + 0.002 * k)
        return (loc, tgt, _lerp(66.0, 70.0, u), 11.0, math.dist(loc, (0.0, -1.425, 1.135)), 0.0)
    if ff <= 216.0:  # 1B: Front-3/4 wide bench framing brick pier (-0.58) & sandbag (0.0) + crouching hero (f/1.10 shallow bokeh)
        return _lin_cam((ff - 73.0) / 143.0, (0.98, -1.52, 1.46), (0.88, -1.38, 1.44), (-0.28, 0.72, 1.04), (-0.26, 0.72, 1.05), 29.5, 31.5, 1.10, 1.10, HERO_EYES_WORLD)
    if ff <= 378.0:  # 1C: Tight front-3/4 macro on rigid red brick pier chipping apart under gunfire
        return _lin_cam((ff - 217.0) / 161.0, (0.48, -0.92, 1.22), (0.42, -0.82, 1.20), (X_BRICK, Y_BRICK_FRONT + 0.08, 1.00), (X_BRICK, Y_BRICK_FRONT + 0.08, 1.01), 48.0, 52.0, 8.0, 9.0, BRICK_HIT_POS)
    if ff <= 540.0:  # 2: Shot 2 -> 40deg 3/4 Bullet-Cam clearing Y_BAG_FRONT cleanly (>=0.22m, cuts at f540)
        y_cb = min(by, Y_BAG_FRONT - 0.02)
        lock_loc: Vec3 = (0.172, y_cb - 0.205, Z_LINE + 0.042)
        lock_tgt: Vec3 = (-0.010, y_cb + 0.028, Z_LINE - 0.006)
        y_foc = Y_MUZZLE if ff < float(EV["shot2_fire"]) else by
        if ff < float(EV["bullet_cam_2"]):
            w = smoothstep(float(EV["shot2_fire"]), float(EV["bullet_cam_2"]), ff)
            u0 = clamp01((ff - 379.0) / 5.0)
            loc = _lv((_lerp(0.70, 0.68, u0), _lerp(-1.82, -1.80, u0), Z_LINE + 0.02), lock_loc, w)
            tgt = _lv((0.0, _lerp(-1.43, -1.41, u0), Z_LINE - 0.02), lock_tgt, w)
            return (loc, tgt, _lerp(42.0, 52.0, w), _lerp(11.0, 14.0, w), math.dist(loc, (0.0, y_foc, Z_LINE)), 0.0)
        return (lock_loc, lock_tgt, 52.0, 14.0, math.dist(lock_loc, (0.0, by, Z_LINE)), 0.0)
    if ff <= 726.0:  # 3: Centered 112..118mm optical X-ray cutaway on +X side showing quartz jamming chains
        u = (ff - 541.0) / 185.0
        d_x, lens_mm = _lerp(0.72, 0.68, u), _lerp(112.0, 118.0, u)
        dz = 0.04 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, 22.0, d_x, 0.0)
    if ff <= 864.0:  # 4: Wider X-ray showing radial sideways force dispersion & 4.9in dead stop
        u = (ff - 727.0) / 137.0
        d_x, lens_mm, y_xr = _lerp(0.70, 0.78, u), _lerp(114.0, 92.0, u), _lerp(by, Y_BULLET_STOP, u)
        return ((d_x, y_xr, Z_LINE - 0.008), (0.0, y_xr, Z_LINE - 0.008), lens_mm, 22.0, d_x, 0.0)
    if ff <= 1038.0:  # 5: Pivot + 300ms silence + 3-round burst (wider 38..41mm, full hero torso/arms inside |NDC X|<=0.84, f/2.2)
        u = (ff - 865.0) / 173.0
        shake = sum(math.exp(-(ff - float(EV[k])) * 0.45) * math.sin((ff - float(EV[k])) * 2.8) * 0.008 for k in ("burst_shot_1", "burst_shot_2", "burst_shot_3") if 0.0 <= ff - float(EV[k]) <= 10.0)
        loc = (_lerp(0.48, 0.40, u), _lerp(-1.68, -1.56, u), _lerp(1.38, 1.36, u) + shake)
        return (loc, (0.02, 0.72, 1.06), _lerp(38.0, 41.0, u), 2.2, math.dist(loc, BAG_HOLE_POS), 0.0)
    if ff <= 1176.0:  # 6: Macro sand pour (f1039..1124 bag focus) -> smooth rack onto hero eyes by f1138 (tack-sharp f1140!)
        u = (ff - 1039.0) / 137.0
        foc_pt = _lv((0.0, Y_BAG_FRONT, _lerp(Z_LINE, 0.96, u)), hero_eyes_world_at(ff), smoothstep(1124.0, 1138.0, ff))
        return _lin_cam(u, (0.30, -1.36, 1.16), (0.26, -1.20, 1.08), (-0.01, 0.40, 1.018), (-0.01, 0.32, 0.944), 54.0, 50.0, 2.2, 2.2, foc_pt)
    if ff <= 1296.0:  # 7A: Front-3/4 reveal of hero behind empty sack (f/0.68->0.65 creamy berm bokeh, live eye focus)
        return _lin_cam((ff - 1177.0) / 119.0, (1.02, -1.16, 1.42), (0.94, -1.04, 1.40), (0.0, 0.76, 1.02), (0.0, 0.78, 1.04), 34.0, 37.0, 0.68, 0.65, hero_eyes_world_at(ff))
    # 7B: Pull wider/higher showing hero deadpan-glancing at chipped brick pier (f/0.65 creamy berm bokeh, live eye focus)
    return _lin_cam((ff - 1297.0) / 143.0, (1.04, -1.46, 1.46), (1.14, -1.60, 1.48), (-0.26, 0.74, 1.04), (-0.28, 0.74, 1.04), 31.0, 29.5, 0.65, 0.65, hero_eyes_world_at(ff))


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
    _, by = _bullet_xy_at(ff)
    if ff <= 72.0:
        return ((-0.015, Y_GUN_REAR, 1.030), (0.015, Y_MUZZLE + 0.015, 1.170))
    if ff <= 216.0:
        return ((X_BRICK - BRICK_HALF_X, Y_BAG_FRONT, Z_BENCH), (BAG_HALF_X, Y_HERO_PELVIS, HERO_CROWN_Z))
    if ff <= 378.0:
        return ((X_BRICK - BRICK_HALF_X, Y_BRICK_FRONT, Z_BRICK_BASE), (X_BRICK + BRICK_HALF_X, Y_BRICK_BACK, Z_BRICK_TOP))
    if ff <= 540.0:
        if ff <= float(EV["shot2_fire"]) + 4.0:
            y_hi = max(Y_MUZZLE, by) if ff >= float(EV["shot2_fire"]) else Y_MUZZLE + 0.015
            return ((-0.015, Y_GUN_REAR, 1.030), (0.015, y_hi, 1.170))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 864.0:
        return ((-0.015, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.015, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1038.0:
        return ((-BAG_HALF_X, Y_BAG_FRONT, Z_BAG_BASE), (BAG_HALF_X, Y_BAG_BACK, Z_BAG_TOP))
    if ff <= 1176.0:
        return ((-BAG_HALF_X, Y_BAG_FRONT - 0.06, Z_BENCH), (BAG_HALF_X, Y_BAG_BACK, bag_top_z_at(ff)))
    if ff <= 1296.0:
        return ((-BAG_HALF_X, Y_BAG_FRONT, Z_BENCH), (BAG_HALF_X, Y_HERO_PELVIS, HERO_CROWN_Z))
    return ((X_BRICK - BRICK_HALF_X, Y_BAG_FRONT, Z_BENCH), (BAG_HALF_X, Y_HERO_PELVIS, HERO_CROWN_Z))


if __name__ == "__main__":
    assert SLUG == "how-many-sandbags-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1440 and AUDIO_VERSION == "v1"
    assert len(QA_HERO_FRAMES) == 71 and EV["bgm_resume"] - EV["bgm_silence_start"] == 18
    assert abs((Y_BULLET_STOP - Y_BAG_FRONT) - 0.125) < 1e-6 and Y_BULLET_STOP < Y_BAG_BACK
    assert SUBTITLE_SPEC["margin_v"] == 410 and (RES_Y - SUBTITLE_SPEC["margin_v"]) == 1510
    assert all(f in QA_HERO_FRAMES for f in SUBTITLE_QA_FRAMES)
    assert HERO_EYES_WORLD[2] > Z_BAG_TOP + 0.035 and bag_top_z_at(1440) < 0.96
    print(f"[p17_contract V1 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | stop={Y_BULLET_STOP-Y_BAG_FRONT:.3f}m | qa={len(QA_HERO_FRAMES)}")
