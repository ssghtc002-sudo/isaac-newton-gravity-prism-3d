"""p19_contract.py — Pure-Python V6 SSOT for S3-19 `can-gold-bar-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "can-gold-bar-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1212, 20.20, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked V1 Gold Vault, GOYAL S MO ZEV/TTI Glock 9mm & Good Delivery 400oz (27.4 lb) 24k Gold Bar Geometry
Z_LINE = 1.180
Y_MUZZLE = -1.250
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Master +X muzzle rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.433, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: Vec3 = (0.0093, -1.321, Z_LINE - 0.0005)
BRAND_HALF_Y = 0.030

# LBMA 400 troy oz (12.44 kg / 27.4 lb) 24k Gold Bar upright on steel ballistic cradle (Mohs 2.5, 19.32 g/cm^3)
Z_TABLE_TOP = 1.000
Z_BAR_BASE = 1.055  # Seated flush inside low-profile machined steel cradle (ZERO float!)
BAR_WIDTH_X, BAR_HALF_X = 0.082, 0.041
BAR_THICK_Y = 0.052  # 52 mm solid 24k gold thickness along +Y
BAR_HEIGHT_Z, BAR_HALF_Z = 0.250, 0.125
Z_BAR_CENTER = Z_BAR_BASE + BAR_HALF_Z  # 1.180m == Z_LINE!
Z_BAR_TOP = Z_BAR_BASE + BAR_HEIGHT_Z   # 1.305m
Y_BAR_FRONT = 0.400
Y_BAR_CENTER = Y_BAR_FRONT + BAR_THICK_Y * 0.5  # 0.426m
Y_BAR_BACK = Y_BAR_FRONT + BAR_THICK_Y          # 0.452m
CRATER_DEPTH = 0.028  # 28 mm hydrodynamic penetration (53.8% of bar thickness, 24 mm untouched gold behind)
Y_BULLET_STOP = Y_BAR_FRONT + CRATER_DEPTH      # 0.428m (dead halfway inside one bar!)
Y_SLOW_START = Y_BAR_FRONT - 0.160              # 0.240m (rewind reset air gap before slow-mo carve)

XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.036, 1  # Tight 72mm optical portal on +X side (L-to-R matches Bullet-Cam!)
STEEL_REF_POS: Vec3 = (-0.145, Y_BAR_CENTER, Z_BAR_CENTER)  # Diegetic 7.85 vs 19.32 g/cm^3 density ref
SCRATCH_CORNER_WORLD: Vec3 = (0.022, Y_BAR_FRONT, 1.202)

# Hero Actor (goyal_hero_master.blend, facing -Y) for Beat 3 hand scratch & Beat 6B shocking headshot twist
HERO_BASE_POS: Vec3 = (0.0, 1.050, 0.0)
HERO_CHEST_ARMOR_Z0 = 1.240
HERO_SLUMP_DZ = 0.0
STRAP_SNAP_FRAME = 1284
BAR_FLOOR_HIT_FRAME = 1309
HERO_EYES_STAND: Vec3 = (0.0, 0.960, 1.580)
HERO_CROWN_STAND: Vec3 = (0.0, 1.040, 1.720)

ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.50, 2.50, 0.0, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.30, 2.20, 0.40, 2.50

# VO-Locked V6 Event Timeline synced to `voice_manifest.json` (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "bullet_cam_1": 80, "live_impact": 276,
    "rewind_start": 372, "rewind_end": 438,
    "nail_touch": 492, "nail_scratch": 528,
    "slow_impact": 636, "clay_peel_peak": 720,
    "xray_start": 798, "density_pulse": 864, "mushroom_peak": 996,
    "bgm_silence_start": 1044, "bullet_stop": 1056, "bgm_resume": 1062,  # exact 18f = 300.0ms silence
    "xray_end": 1122,
    "headshot_fire": 1134, "headshot_impact": 1138, "headshot_exit": 1142,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 78),
    "1B_BULLET_FLIGHT_BAR": (79, 210),
    "1C_LIVE_PUNCH_IN": (211, 366),
    "2_REWIND_TRACK": (367, 450),
    "3_FINGERNAIL_SCRATCH": (451, 624),
    "4A_CLAY_CRATER_PEEL": (625, 792),
    "4B_DENSITY_XRAY": (793, 966),
    "5_DEAD_STOP_XRAY": (967, 1133),
    "6B_SHOCK_HEADSHOT": (1134, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (210, 366, 450, 624, 792, 966, 1133)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.541, "max_end_s": 18.92,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 40 frames (every 0.5s across 20.20s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 80, 145, 276, 304, 372, 405, 438, 528, 560,
    636, 724, 798, 864, 996, 1046, 1056, 1062, 1135, 1138, 1140, 1142, 1196, 1212,
]  # 26 exact action-peak & V6 shock-headshot frames (all <= 1212) -> 66 QA frames total!
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 690, 1110)  # Verified active VO in subtitles.ass & QA_HERO_FRAMES!


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
def is_rewind_frame(f: float) -> bool: return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def xray_weight_at(f: float) -> float:
    """Circular X-ray cutaway visibility weight across Beat 4B + Beat 5 (`xray_start=798..xray_end=1122`)."""
    ff = float(f)
    return clamp01(smoothstep(794.0, 802.0, ff) * (1.0 - smoothstep(1118.0, 1128.0, ff)))


def fingernail_scratch_at(f: float) -> float:
    """Fingernail Mohs-2.5 groove progress `0->1` across `nail_touch=492..588`."""
    ff = float(f)
    return 0.0 if ff < float(EV["nail_touch"]) else smoothstep(float(EV["nail_touch"]), 588.0, ff)


def crater_progress_at(f: float) -> float:
    """Gold bar crater depth/petal flare factor `0..1`: live punch, rewind clear, slow-mo carve -> permanent."""
    ff = float(f)
    if ff < float(EV["live_impact"]): return 0.0
    if ff <= 306.0: return smoothstep(float(EV["live_impact"]), 306.0, ff)
    if ff < float(EV["rewind_start"]): return 1.0
    if ff <= 434.0: return 1.0 - smoothstep(398.0, 434.0, ff)
    if ff < float(EV["slow_impact"]): return 0.0
    if ff <= float(EV["bullet_stop"]):
        u = clamp01((ff - float(EV["slow_impact"])) / float(EV["bullet_stop"] - EV["slow_impact"]))
        return 1.0 - (1.0 - u) ** 1.70
    return 1.0


def bullet_mushroom_at(f: float) -> float:
    """9mm FMJ copper-lead mushrooming/flattening factor `0..1` during penetration into dense 24k gold."""
    ff = float(f)
    if ff < float(EV["live_impact"]): return 0.0
    if ff < float(EV["rewind_start"]): return smoothstep(float(EV["live_impact"]), 306.0, ff)
    if ff <= 434.0: return 1.0 - smoothstep(398.0, 434.0, ff)
    if ff < float(EV["slow_impact"]): return 0.0
    return smoothstep(float(EV["slow_impact"]), float(EV["bullet_stop"]), ff)


def hero_slump_at(f: float) -> float:
    """Legacy compatibility helper (V6 ends on Beat 6B_SHOCK_HEADSHOT at f1212)."""
    return 0.0


def hero_hop_at(f: float) -> float:
    """Legacy compatibility helper (V6 ends on Beat 6B_SHOCK_HEADSHOT at f1212)."""
    return 0.0


def hero_eyes_world_at(f: float) -> Vec3:
    """Hero eye target in Beat 6B: standing vault medium -> crisp head-snap shock recoil at headshot_impact."""
    ff = float(f)
    rec = smoothstep(float(EV["headshot_impact"]), float(EV["headshot_exit"] + 6), ff)
    return (HERO_EYES_STAND[0], HERO_EYES_STAND[1] + 0.030 * rec, HERO_EYES_STAND[2] - 0.015 * rec)


def hero_crown_world_at(f: float) -> Vec3:
    ex, ey, ez = hero_eyes_world_at(f)
    return (ex, ey + 0.080, ez + 0.140)


def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m): ~10.5mm underway at shot1_fire=2, peaking -36mm at f5."""
    ff = float(f)
    if 1.0 < ff <= 2.0:
        return -0.0105 * (ff - 1.0)
    if 2.0 < ff < 28.0:
        return (-0.0105 - 0.0255 * (1.0 - (1.0 - clamp01((ff - 2.0) / 3.0)) ** 2.6)) if ff <= 5.0 else -0.036 * (1.0 - smoothstep(5.0, 28.0, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180),
    (8.0, 78.0, Y_MUZZLE + 0.180, -0.780),
    (78.0, 150.0, -0.780, -0.200),
    (150.0, 210.0, -0.200, 0.140),
    (210.0, 276.0, 0.140, Y_BAR_FRONT),
    (276.0, 306.0, Y_BAR_FRONT, Y_BULLET_STOP),
)


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff < float(EV["rewind_start"]):
        return Y_BULLET_STOP
    if ff <= float(EV["rewind_end"]):
        t = clamp01((ff - float(EV["rewind_start"])) / float(EV["rewind_end"] - EV["rewind_start"]))
        return _lerp(Y_BULLET_STOP, Y_SLOW_START, 0.35 * t + 0.65 * (t * t))
    if ff < float(EV["slow_impact"]):
        if ff <= 448.0:
            return Y_SLOW_START - 0.024 * (1.0 - (1.0 - clamp01((ff - float(EV["rewind_end"])) / 10.0)) ** 2.0)
        if ff <= 624.0:
            return Y_SLOW_START
        u = clamp01((ff - 624.0) / float(EV["slow_impact"] - 624))
        return _lerp(Y_SLOW_START, Y_BAR_FRONT, u)
    if ff <= float(EV["bullet_stop"]):
        u = clamp01((ff - float(EV["slow_impact"])) / float(EV["bullet_stop"] - EV["slow_impact"]))
        return Y_BAR_FRONT + CRATER_DEPTH * (1.0 - (1.0 - u) ** 2.45)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3: return (0.0, _bullet_y_at(f), Z_LINE)
def bullet_visible_at(f: float) -> bool: return (2.0 <= float(f) <= 450.0) or (625.0 <= float(f) <= 1133.0)
def bullet_hero_scale_at(f: float) -> float: return SBC.v38_bullet_hero_scale(float(f), [(2, 204), (367, 450)], hero_scale=1.38)
def _add3(a: Vec3, b: Vec3) -> Vec3: return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _orb_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float, fs0: float, fs1: float,
    foc: Vec3, od: float, dm: float, az: float, ff: float = 0.0, shakes: tuple[tuple[float, float], ...] = (), roll: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    tgt = _lv(t0, t1, u)
    loc = SBC.v38_enhance_orbit_dolly(_lv(l0, l1, u), tgt, u, orbit_deg=od, dolly_m=dm, arc_z=az)
    if shakes:
        dl, dt = SBC.v38_damped_shakes(ff, shakes)
        loc, tgt = _add3(loc, dl), _add3(tgt, dt)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, foc), roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """9-beat V6 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    by = _bullet_y_at(ff)

    if ff <= 210.0:  # 1A->1B: Zero-gap Glock fire (f2) -> 10f whip -> dynamic Bullet-Cam zoom/roll to gold bar!
        u_bc = clamp01((ff - 22.0) / 188.0)
        lens_bc = _lerp(36.0, 46.0, u_bc)
        loc, tgt, ln, fs, foc, rl = SBC.v38_shot1_cam_blend(
            ff, (0.98, -1.66, 1.17), (0.0, -1.33, 1.140), 66.0, 11.0, bullet_pos_at, 78,
            f_fire=2, f_whip0=12, f_whip1=22, lens_bc=lens_bc, fstop_bc=7.1, side_off=0.042, back_off=0.146, up_off=0.022,
        )
        if ff >= 22.0:
            foc = math.dist(loc, (0.0, by - 0.5 * BULLET_LEN * bullet_hero_scale_at(ff), Z_LINE))
            rl = rl + 2.4 * math.sin(math.pi * u_bc)
        return (loc, tgt, ln, fs, foc, rl)
    if ff <= 366.0:  # 1C: f240 clear off steel left-edge tangent -> ~2.0x macro crater (~13% H) + 400 OZ stamp punch-in (`f304`)
        u, up = (ff - 211.0) / 155.0, smoothstep(256.0, 306.0, ff)
        return _orb_cam(up, (0.98, -0.18, 1.21), (0.39, 0.01, 1.213), (0.0, 0.34, 1.168), (0.0, Y_BAR_CENTER, 1.216), 44.0, 70.0, 10.0, 27.0, (0.0, Y_BAR_FRONT, Z_LINE), 6.0 * (1.0 - up), 0.015 * u, 0.010, ff, ((float(EV["live_impact"]), 0.0050),))
    if ff <= 450.0:  # 2: Full-plateau -4.5 deg banked rewind clearing steel bar edge cleanly (`f405/f438`)
        rw_roll = -4.5 * smoothstep(367.0, 380.0, ff) * (1.0 - smoothstep(443.0, 450.0, ff))
        return _orb_cam((ff - 367.0) / 83.0, (0.62, -0.38, 1.22), (0.56, -0.44, 1.21), (0.0, 0.40, 1.172), (0.0, 0.32, 1.172), 43.0, 46.0, 11.0, 11.0, (0.0, by, Z_LINE), -4.5, 0.12, 0.018, roll=rw_roll)
    if ff <= 624.0:  # 3: Clean pulled-back macro of index fingernail scratching 24k front face (`f528/560`)
        return _orb_cam((ff - 451.0) / 173.0, (0.56, -0.24, 1.24), (0.50, -0.18, 1.23), (0.010, Y_BAR_FRONT + 0.010, 1.215), (0.010, Y_BAR_FRONT + 0.010, 1.212), 48.0, 52.0, 14.0, 16.0, SCRATCH_CORNER_WORLD, -6.0, 0.12, 0.014)
    if ff <= 792.0:  # 4A: Ultra-slow-mo 3/4 orbital macro (`f636`) carving deep crater, peeling bright 24k clay petals
        return _orb_cam((ff - 625.0) / 167.0, (0.52, -0.06, 1.21), (0.46, 0.01, 1.20), (0.0, Y_BAR_FRONT + 0.012, Z_LINE - 0.008), (0.0, Y_BAR_FRONT + 0.016, Z_LINE - 0.006), 66.0, 72.0, 18.0, 22.0, (0.0, Y_BAR_FRONT + 0.006, Z_LINE), 8.0, 0.14, 0.018, ff, ((float(EV["slow_impact"]), 0.0022),))
    if ff <= 966.0:  # 4B: Centered +X optical X-ray lens with subtle 3D parallax dolly showing 2.5x dense gold vs steel (`f864`)
        u = (ff - 793.0) / 173.0
        d_x, lens_mm, tgt0 = _lerp(0.68, 0.65, u), _lerp(106.0, 108.0, u), (0.0, Y_BAR_CENTER, Z_LINE)
        loc = SBC.v38_enhance_orbit_dolly((d_x, Y_BAR_CENTER, Z_LINE), tgt0, u, orbit_deg=7.0, dolly_m=0.14, arc_z=0.016)
        dz = 0.05 * math.dist(loc, tgt0) * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((loc[0], loc[1], loc[2] - dz), (0.0, Y_BAR_CENTER, Z_LINE - dz), lens_mm, 22.0, math.dist(loc, tgt0), 0.0)
    if ff <= 1133.0:  # 5: Tightest +X X-ray macro climax + crisp damped shake at dead stop (`f1056`, 300ms silence)
        u = (ff - 967.0) / 166.0
        d_x, lens_mm, tgt0 = _lerp(0.66, 0.64, u), _lerp(106.0, 108.0, u), (0.0, Y_BULLET_STOP, Z_LINE)
        loc = SBC.v38_enhance_orbit_dolly((d_x, Y_BULLET_STOP, Z_LINE), tgt0, u, orbit_deg=-7.0, dolly_m=0.14, arc_z=0.014)
        dz = 0.05 * math.dist(loc, tgt0) * ((SENSOR_H_MM * 0.5) / lens_mm)
        dl, dt = SBC.v38_damped_shakes(ff, ((float(EV["bullet_stop"]), 0.0032),))
        return (_add3((loc[0], loc[1], loc[2] - dz), dl), _add3((0.0, Y_BULLET_STOP, Z_LINE - dz), dt), lens_mm, 24.0, math.dist(loc, tgt0), 0.0)
    # 6B_SHOCK_HEADSHOT (1134..1212): Tight front-3/4 vault MCU + shock recoil shake at headshot_impact (f1138)!
    u = (ff - 1134.0) / max(1.0, float(TOTAL_FRAMES - 1134))
    return _orb_cam(
        u, (0.86, -0.54, 1.44), (0.80, -0.46, 1.42), (0.0, 1.00, 1.33), (0.0, 1.00, 1.32),
        36.0, 39.0, 5.6, 5.6, hero_eyes_world_at(ff), 6.0, 0.12, 0.014, ff,
        ((float(EV["headshot_impact"]), 0.014), (float(EV["headshot_exit"]), 0.006)),
    )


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
    if ff <= 16.0:
        return ((-0.015, Y_GUN_REAR, 1.060), (0.015, Y_MUZZLE + 0.015, 1.200))
    if ff <= 210.0:
        sc = bullet_hero_scale_at(ff)
        r, ln = BULLET_RAD * sc, BULLET_LEN * sc
        return ((-r, by - ln, Z_LINE - r), (r, by, Z_LINE + r))
    if ff <= 450.0:
        z0 = (Z_LINE - 0.032) if (285.0 <= ff <= 366.0) else Z_BAR_BASE
        return ((-BAR_HALF_X, min(Y_BAR_FRONT, by - BULLET_LEN), z0), (BAR_HALF_X, Y_BAR_BACK, Z_BAR_TOP))
    if ff <= 624.0:
        return ((-BAR_HALF_X, Y_BAR_FRONT - 0.02, Z_BAR_CENTER - 0.02), (BAR_HALF_X + 0.04, Y_BAR_BACK, Z_BAR_TOP + 0.03))
    if ff <= 792.0:
        return ((-BAR_HALF_X, Y_BAR_FRONT - 0.02, Z_LINE - 0.05), (BAR_HALF_X, Y_BAR_BACK, Z_LINE + 0.05))
    if ff <= 1133.0:
        return ((-0.012, Y_BAR_FRONT - 0.008, Z_LINE - XRAY_LENS_RAD), (0.012, Y_BAR_BACK + 0.008, Z_LINE + XRAY_LENS_RAD))
    ey, cr = hero_eyes_world_at(ff), hero_crown_world_at(ff)
    return ((-0.22, ey[1] - 0.10, 1.02), (0.22, ey[1] + 0.20, cr[2]))


if __name__ == "__main__":
    assert SLUG == "can-gold-bar-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1212 and abs(DURATION_S - 20.20) < 1e-9
    assert EV["headshot_fire"] == 1134 and EV["headshot_impact"] == 1138 and EV["headshot_exit"] == 1142
    assert BEATS["6B_SHOCK_HEADSHOT"] == (1134, 1212) and SUBTITLE_SPEC["max_end_s"] == 18.92
    assert max(QA_HERO_FRAMES) <= 1212 and all(fr in QA_HERO_FRAMES for fr in (1135, 1140, 1196))
    assert EV["bgm_resume"] - EV["bgm_silence_start"] == 18 and 78 not in HARD_CUT_PRE_FRAMES
    assert abs((Y_BULLET_STOP - Y_BAR_FRONT) - CRATER_DEPTH) < 1e-9 and Y_BULLET_STOP < Y_BAR_BACK - 0.020
    assert abs(bullet_pos_at(4)[1] - (Y_MUZZLE + 0.060)) < 1e-6 and abs(bullet_pos_at(6)[1] - (Y_MUZZLE + 0.120)) < 1e-6
    assert abs(bullet_hero_scale_at(48) - 1.38) < 1e-6 and abs(bullet_hero_scale_at(1056) - 1.0) < 1e-6
    assert Z_BAR_CENTER == Z_LINE and SUBTITLE_SPEC["margin_v"] == 410 and (RES_Y - SUBTITLE_SPEC["margin_v"]) == 1510
    assert not is_rewind_frame(276) and is_rewind_frame(405) and xray_weight_at(864) > 0.99
    print(f"[p19_contract V6 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | headshot={EV['headshot_fire']}/{EV['headshot_impact']}/{EV['headshot_exit']} | qa={len(QA_HERO_FRAMES)}")
