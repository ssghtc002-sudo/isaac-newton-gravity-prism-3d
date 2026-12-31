"""p27_contract.py — Pure-Python V7 SSOT for S3-27 `can-rubber-band-ball-stop-bullet` (ZERO bpy, <= 340L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_bullet_cinema as SBC  # noqa: E402
from studio_wave4_qa import make_wave4_qa_frames  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "can-rubber-band-ball-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1266, 21.10, 1080, 1920
AUDIO_VERSION = "v7"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))  # 20.25 mm (9:16 VERTICAL)

# Locked Studio Dimensions & Exact Horizontal Collinear Bore Axis (X=0.0, Z_LINE=1.120, +Y)
Z_BENCH, Z_TABLE, Z_LINE, Y_MUZZLE = 0.880, 0.880, 1.120, -0.860
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.0817, Z_LINE - 0.048)
GLOCK_ROOT_ROT_Z_DEG = 90.0
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT, BRAND_HALF_Y = "GOYAL S MO", 0.030
BRAND_POS: Vec3 = (0.0093, Y_MUZZLE - 0.071, Z_LINE - 0.0005)

# Rubber Band Balls (Verified Science: 90mm Small Split vs 300mm / 12-inch 18lb Giant Compressed Stop)
R_SMALL, R_GIANT = 0.045, 0.150
P_SMALL: Vec3 = (0.0, 0.000, Z_LINE)
P_GIANT: Vec3 = (0.0, 0.000, Z_LINE)
Y_SMALL_FRONT, Y_SMALL_BACK = -R_SMALL, +R_SMALL
Y_GIANT_FRONT, Y_GIANT_BACK = -R_GIANT, +R_GIANT
Y_BULLET_STOP, Y_SHOT1_END = +0.055, +0.380  # 205mm penetration inside 300mm ball; +0.380 clears right frustum & hero!

ACT1_MUZZLE_POS: Vec3 = (0.0, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS: Vec3 = (0.0, Y_SMALL_FRONT, Z_LINE)
ACT1_MUZZLE_DIR: Vec3 = (0.0, 1.0, 0.0)

# Studio Enclosure, Camera Bounds & Hero Landmarks (Act1-5 at Y=0.80 behind safety line; Act6 at Y=0.54 for palm pat!)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.50, 2.20, 0.00, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.25, 1.95, 0.45, 2.55
HERO_ROOT_POS_ACT1: Vec3 = (0.0, 0.800, 0.000)
HERO_ROOT_POS_1B: Vec3 = (0.100, 0.800, 0.000)
HERO_ROOT_POS: Vec3 = (0.0, 0.540, 0.000)
HERO_EYES_WORLD: Vec3 = (0.0, 0.410, 1.642)
HERO_FOREHEAD_WORLD: Vec3 = (0.0, 0.405, 1.688)
HERO_CROWN_WORLD, HERO_CROWN_ACT1 = (0.0, 0.494, 1.780), (0.0, 0.754, 1.780)

# VO-Locked V7 Event Timeline (Synced 1:1 to audio/output/voice_manifest.json & audio/gen_sfx.py)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16,
    "small_ball_hit": 114, "shot1_hit": 114, "small_ball_exit": 138, "band_shred_peak": 228,
    "rewind_start": 354, "rewind_end": 396, "big_ball_lock": 492,
    "shot2_fire": 524, "fire_2": 524, "brass_casing_2": 538, "bullet_cam_2": 542,
    "cutaway_start": 564, "band_whip_peak": 750, "cutaway_end": 912,
    "bgm_silence_start": 996, "bullet_stop": 1014, "bgm_resume": 1014,
    "hero_hold_ball": 1068, "headshot_fire": 1194, "headshot_impact": 1198, "headshot_exit": 1202,
}
DROP_IMPACT_FRAME = 416  # 0.217s real 9.81 m/s^2 gravity drop from Z_LINE + 0.237m
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # Inclusive last-frame visibility safety (0 f=1266 pops!)

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_WHIP": (1, 84), "1B_SMALL_BALL_SPLIT": (85, 178), "2_SNAP_WHIP_MACRO": (179, 348),
    "3A_REWIND_BANK": (349, 402), "3B_GIANT_BALL_DROP": (403, 516), "4A_SHOT2_BULLET_CAM": (517, 563),
    "4B_SOLID_CUTAWAY_SNAP": (564, 744), "4C_ELASTIC_CHOKE_MACRO": (745, 912),
    "5_CORE_DEAD_STOP": (913, 1056), "6A_SMUG_REVEAL": (1057, 1193), "6B_V7_HEADSHOT_SHOCK": (1194, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (84, 178, 348, 402, 516, 563, 744, 912, 1056, 1193)
HERO_WINDOWS: tuple[tuple[int, int], ...] = (BEATS["6A_SMUG_REVEAL"], BEATS["6B_V7_HEADSHOT_SHOCK"])
BULLET_VIS_RANGES: tuple[tuple[int, int], ...] = ((2, 402), (524, 1056))
CAM_DENSE_WINDOWS: list[tuple[int, int]] = [
    (1, 86), (110, 146), (349, 404), (403, 460), (484, 565), (745, 912), (992, 1028), (1190, TOTAL_FRAMES),
]

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 400,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.583, "max_end_s": 19.86,
}
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (105, 660, 1095)
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES + (DROP_IMPACT_FRAME, 424, 432),
    cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)

HERO_EXPR_BEATS: tuple[tuple[int, str, dict[str, Any]], ...] = (
    (1, "curious", {}), (96, "tense", {}), (114, "flinch", {}), (152, "curious", {}),
    (405, "curious", {"head": (-6.0, 0.0, 1.5)}), (418, "flinch", {"head": (3.5, 0.0, 1.5)}),
    (452, "curious", {"head": (2.0, -0.8, 2.0)}), (492, "tense", {"head": (1.5, 0.0, 1.5)}),
    (524, "flinch", {}), (558, "tense", {}), (1014, "relief", {}), (1062, "relief", {}),
    (1095, "relief_smirk", {"head": (0.2, 0.8, 2.2)}),
    (1188, "smirk", {"head": (-0.4, 0.5, 1.2), "neck": (0.0, 0.0, 0.4)}), (1194, "shock", {}),
)
_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (float(EV["small_ball_hit"]), 0.0042), (float(DROP_IMPACT_FRAME), 0.0062),
    (float(EV["big_ball_lock"]), 0.0034), (float(EV["bullet_stop"]), 0.0042),
)

_clamp01 = lambda x: 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
_lerp = lambda a, b, t: float(a) + (float(b) - float(a)) * float(t)
_lv = lambda a, b, t: (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
_dist3 = lambda a, b: math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _ss(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-12:
        return 1.0 if x >= e1 else 0.0
    t = _clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def is_hero_beat(f: int) -> bool:
    return any(a <= int(f) <= b for a, b in HERO_WINDOWS)


def bullet_pos_at(f: float) -> Vec3:
    """Strictly collinear horizontal 9mm trajectory (X=0.0, Z=Z_LINE, <= 0.000mm ray error) synced to EV."""
    ff = float(f)
    f_s1, f_h1, f_ex1 = float(EV["shot1_fire"]), float(EV["small_ball_hit"]), float(EV["small_ball_exit"])
    f_rw0, f_rw1 = float(EV["rewind_start"]), float(EV["rewind_end"])
    f_s2, f_cut0, f_stop = float(EV["shot2_fire"]), float(EV["cutaway_start"]), float(EV["bullet_stop"])
    if ff <= f_s1:
        y = Y_MUZZLE
    elif ff <= f_h1:
        y = _lerp(Y_MUZZLE, Y_SMALL_FRONT, (u := _clamp01((ff - f_s1) / (f_h1 - f_s1))) + 1.05 * (u ** 2.2) * ((1.0 - u) ** 1.10))
    elif ff <= f_ex1:
        y = _lerp(Y_SMALL_FRONT, Y_SMALL_BACK, _clamp01((ff - f_h1) / (f_ex1 - f_h1)))
    elif ff < f_rw0:
        u = _clamp01((ff - f_ex1) / 88.0)
        y = _lerp(Y_SMALL_BACK, Y_SHOT1_END, 1.0 - (1.0 - u) ** 1.75)
    elif ff <= f_rw1:
        y = _lerp(Y_SHOT1_END, Y_MUZZLE, _ss(f_rw0, f_rw1, ff))
    elif ff <= f_s2:
        y = Y_MUZZLE
    elif ff <= f_cut0:
        y = _lerp(Y_MUZZLE, Y_GIANT_FRONT, _clamp01((ff - f_s2) / (f_cut0 - f_s2)) ** 1.06)
    elif ff <= f_stop:
        u = _clamp01((ff - f_cut0) / (f_stop - f_cut0))
        y = _lerp(Y_GIANT_FRONT, Y_BULLET_STOP, 1.0 - (1.0 - u) ** 2.35)
    else:
        dt = max(0.0, ff - f_stop)
        reb = -0.0028 * math.exp(-dt * 0.28) * math.sin(min(dt, 18.0) * 0.55) if dt < 20.0 else 0.0
        y = Y_BULLET_STOP + reb
    return (0.0, y, Z_LINE)


def bullet_hero_scale_at(f: float) -> float:
    """Iconic 1.38x open-air macro scale in Bullet-Cam flight; exact 1.00x in solid cutaway & stop."""
    return SBC.v38_bullet_hero_scale(float(f), [(12, 108), (534, 560)], hero_scale=1.38, ramp=6)


def small_ball_time_at(f: float) -> float:
    """Monotonic detonation time [0..1.0] after f=114, smoothly reversing back to 0 during rewind f=354..396."""
    ff = float(f)
    f0, f_rw0, f_rw1 = float(EV["small_ball_hit"]), float(EV["rewind_start"]), float(EV["rewind_end"])
    if ff <= f0:
        return 0.0
    if ff <= f_rw0:
        return _clamp01((ff - f0) / max(1.0, f_rw0 - f0))
    return 1.0 - _ss(f_rw0, f_rw1, ff)


def small_ball_split_at(f: float) -> float:
    """Back-compat split progression [0..1] derived from small_ball_time_at."""
    return _ss(0.0, 0.48, small_ball_time_at(f))


def pat_press_at(f: float) -> float:
    """Hand pat contact envelope [0..1]: firmly flush on giant ball dome across f=1080..1193 with two friendly pats."""
    ff = float(f)
    p1 = _ss(1076.0, 1083.0, ff) * (1.0 - _ss(1101.0, 1108.0, ff))
    p2 = _ss(1117.0, 1124.0, ff) * (1.0 - _ss(1134.0, 1142.0, ff))
    rest = 0.88 * _ss(1136.0, 1146.0, ff) * (1.0 - _ss(1197.0, 1208.0, ff))
    return _clamp01(max(p1, p2, rest))


def giant_ball_drop_pos_at(f: float) -> tuple[Vec3, Vec3]:
    """Real 9.81 m/s^2 gravity drop (~0.22s, f=403..416) straight into V-cradle + elastic rubber bounces & Act-6 pat squash."""
    ff, f0, f_imp, f_lk = float(f), float(BEATS["3B_GIANT_BALL_DROP"][0]), float(DROP_IMPACT_FRAME), float(EV["big_ball_lock"])
    h0 = 0.5 * 9.81 * (((f_imp - f0) / float(FPS)) ** 2)  # ~0.230m exact gravity drop
    if ff < f0:
        return (0.0, 0.0, Z_LINE + h0), (1.0, 1.0, 1.0)
    if ff <= f_imp:
        t = (ff - f0) / float(FPS)
        z = max(Z_LINE, Z_LINE + h0 - 4.905 * t * t)
        str_z = 0.022 * _ss(f0 + 4.0, f_imp - 1.0, ff)
        return (0.0, 0.0, z), (1.0 - 0.5 * str_z, 1.0 - 0.5 * str_z, 1.0 + str_z)
    if ff <= 421.0:  # Primary heavy elastic compression squash
        w = math.sin(math.pi * _clamp01((ff - f_imp) / 5.0))
        sq = 0.088 * w
        return (0.0, 0.0, Z_LINE - 0.011 * w), (1.0 + 0.65 * sq, 1.0 + 0.65 * sq, 1.0 - 1.25 * sq)
    if ff <= 433.0:  # 1st elastic bounce arc (52mm rebound under gravity)
        u = _clamp01((ff - 421.0) / 12.0)
        z = Z_LINE + 0.052 * 4.0 * u * (1.0 - u)
        st = 0.032 * math.sin(math.pi * u)
        return (0.0, 0.0, z), (1.0 - 0.5 * st, 1.0 - 0.5 * st, 1.0 + st)
    if ff <= 437.0:  # 2nd squash
        w = math.sin(math.pi * _clamp01((ff - 433.0) / 4.0))
        sq = 0.044 * w
        return (0.0, 0.0, Z_LINE - 0.005 * w), (1.0 + 0.65 * sq, 1.0 + 0.65 * sq, 1.0 - 1.25 * sq)
    if ff <= 445.0:  # 2nd small bounce arc (14mm)
        u = _clamp01((ff - 437.0) / 8.0)
        return (0.0, 0.0, Z_LINE + 0.014 * 4.0 * u * (1.0 - u)), (1.0, 1.0, 1.0)
    if ff <= f_lk + 14.0:  # Damped elastic settle + micro-lock thud at f=492
        dt1 = max(0.0, ff - 445.0)
        w1 = 0.018 * math.exp(-dt1 * 0.14) * math.sin(dt1 * 0.52)
        dt2 = max(0.0, ff - f_lk) if ff >= f_lk else 99.0
        w2 = 0.022 * math.exp(-dt2 * 0.30) * math.sin(dt2 * 0.85) if dt2 < 14.0 else 0.0
        sq = w1 + w2
        return (0.0, 0.0, Z_LINE - max(0.0, 0.004 * sq)), (1.0 + 0.6 * sq, 1.0 + 0.6 * sq, 1.0 - 1.1 * sq)
    # Act-6 friendly palm-pat elastic rubber compression
    pat = pat_press_at(ff)
    if pat > 1e-4:
        sq = 0.024 * pat
        return (0.0, 0.0, Z_LINE - 0.0035 * pat), (1.0 + 0.55 * sq, 1.0 + 0.55 * sq, 1.0 - 1.10 * sq)
    return P_GIANT, (1.0, 1.0, 1.0)


def hero_gaze_target_at(f: float) -> Vec3:
    """Eye-led gaze target: tracks bullet & dropping giant ball live, locks onto lens for smug reveal."""
    ff = float(f)
    if ff < float(BEATS["3B_GIANT_BALL_DROP"][0]):
        return bullet_pos_at(ff)
    if ff <= float(BEATS["3B_GIANT_BALL_DROP"][1]):
        return giant_ball_drop_pos_at(ff)[0]
    if ff < float(BEATS["6A_SMUG_REVEAL"][0]):
        return P_GIANT
    if ff < float(EV["hero_hold_ball"]) + 20.0:
        return _lv(P_GIANT, (0.44, -1.52, 1.46), _ss(float(BEATS["6A_SMUG_REVEAL"][0]), float(EV["hero_hold_ball"]) + 20.0, ff))
    return (0.44, -1.52, 1.46)


def _apply_shakes(f: float, loc: Vec3, tgt: Vec3) -> tuple[Vec3, Vec3]:
    dl, dt = SBC.v38_damped_shakes(f, _SHAKE_EVENTS)
    return (loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2]), (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2])


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Deterministic 9:16 cinema camera `(loc, tgt, lens_mm, fstop, focus_m, roll_deg)` across all 11 beats."""
    ff, b = float(f), BEATS
    if ff <= b["1A_GLOCK_WHIP"][1]:
        return SBC.v38_shot1_cam_blend(
            ff, gun_loc=(0.48, Y_MUZZLE - 0.060, Z_LINE + 0.014), gun_tgt=(0.008, Y_MUZZLE - 0.060, Z_LINE - 0.022),
            gun_lens=42.0, gun_fstop=3.5, bullet_pos_fn=bullet_pos_at, beat1a_end=b["1A_GLOCK_WHIP"][1],
            f_fire=EV["shot1_fire"], f_whip0=12, f_whip1=22, travel_dir=(0.0, 1.0, 0.0), side_sign=1.0,
            lens_bc=23.5, fstop_bc=6.3, side_off=0.049, back_off=0.146, up_off=0.006,
        )
    if ff <= b["1B_SMALL_BALL_SPLIT"][1]:
        u = _clamp01((ff - b["1B_SMALL_BALL_SPLIT"][0]) / float(b["1B_SMALL_BALL_SPLIT"][1] - b["1B_SMALL_BALL_SPLIT"][0]))
        tgt = (0.0, _lerp(-0.020, 0.024, u), Z_LINE - 0.020)
        loc = SBC.v38_enhance_orbit_dolly((0.55, -0.48, Z_LINE + 0.070), tgt, u, orbit_deg=11.0, dolly_m=0.06, arc_z=0.015)
        loc, tgt = _apply_shakes(ff, loc, tgt)
        return (loc, tgt, _lerp(43.0, 44.0, u), 4.0, _dist3(loc, P_SMALL), 0.0)
    if ff <= b["2_SNAP_WHIP_MACRO"][1]:
        u = _clamp01((ff - b["2_SNAP_WHIP_MACRO"][0]) / float(b["2_SNAP_WHIP_MACRO"][1] - b["2_SNAP_WHIP_MACRO"][0]))
        tgt = (0.0, _lerp(0.020, 0.055, u), _lerp(Z_LINE - 0.032, Z_BENCH + 0.145, u))
        loc = SBC.v38_enhance_orbit_dolly((0.72, -0.18, Z_LINE + 0.105), tgt, u, orbit_deg=-14.0, dolly_m=0.07, arc_z=0.016)
        return (loc, tgt, _lerp(44.0, 41.0, u), 4.5, _dist3(loc, tgt), 0.0)
    if ff <= b["3A_REWIND_BANK"][1]:  # Forward-offset camera (>0.80m clear of hero at Y=0.96, ZERO arm slice!)
        bp = bullet_pos_at(ff)
        loc, tgt = (0.50, bp[1] - 0.14, Z_LINE + 0.055), (0.0, bp[1] - 0.01, Z_LINE - 0.005)
        return (loc, tgt, 40.0, 5.6, _dist3(loc, bp), SBC.v38_rewind_bank_deg(ff, EV["rewind_start"], EV["rewind_end"], -4.5))
    if ff <= b["3B_GIANT_BALL_DROP"][1]:
        u = _clamp01((ff - b["3B_GIANT_BALL_DROP"][0]) / float(b["3B_GIANT_BALL_DROP"][1] - b["3B_GIANT_BALL_DROP"][0]))
        gb_p, _ = giant_ball_drop_pos_at(ff)
        tgt = (0.0, 0.08, 1.24 + 0.04 * (gb_p[2] - Z_LINE))
        loc = SBC.v38_enhance_orbit_dolly((0.76, -1.26, 1.35), tgt, u, orbit_deg=8.0, dolly_m=0.08, arc_z=0.014)
        loc, tgt = _apply_shakes(ff, loc, tgt)
        return (loc, tgt, _lerp(35.0, 37.0, u), 4.5, _dist3(loc, gb_p), 0.0)
    if ff <= b["4A_SHOT2_BULLET_CAM"][1]:
        return SBC.v38_shot2_cam_blend(
            ff, gun_loc=(0.48, Y_MUZZLE - 0.060, Z_LINE + 0.014), gun_tgt=(0.008, Y_MUZZLE - 0.060, Z_LINE - 0.022),
            gun_lens=42.0, gun_fstop=3.5, bullet_pos_fn=bullet_pos_at, f_fire=EV["shot2_fire"],
            f_whip_delay=7, whip_frames=10, travel_dir=(0.0, 1.0, 0.0), side_sign=1.0,
            lens_bc=24.2, fstop_bc=6.3, side_off=0.049, back_off=0.146, up_off=0.004, target_pos=P_GIANT,
        )
    if ff <= b["4B_SOLID_CUTAWAY_SNAP"][1]:
        u = _clamp01((ff - b["4B_SOLID_CUTAWAY_SNAP"][0]) / float(b["4B_SOLID_CUTAWAY_SNAP"][1] - b["4B_SOLID_CUTAWAY_SNAP"][0]))
        bp = bullet_pos_at(ff)
        tgt = (0.0, _lerp(-0.018, 0.006, u), Z_LINE - 0.026)
        loc = (_lerp(0.94, 0.84, u), _lerp(-0.045, 0.005, u), Z_LINE + _lerp(0.025, 0.016, u))
        return (loc, tgt, _lerp(42.0, 45.0, u), 8.0, _dist3(loc, bp), 0.0)
    if ff <= b["4C_ELASTIC_CHOKE_MACRO"][1]:  # Smooth continuous macro dolly push-in + 9deg parallax sweep!
        u = _clamp01((ff - b["4C_ELASTIC_CHOKE_MACRO"][0]) / float(b["4C_ELASTIC_CHOKE_MACRO"][1] - b["4C_ELASTIC_CHOKE_MACRO"][0]))
        us = _ss(0.0, 1.0, u)
        bp = bullet_pos_at(ff)
        tgt = (0.0, bp[1] + _lerp(0.010, 0.004, us), Z_LINE - 0.012)
        loc = (_lerp(0.56, 0.36, us), bp[1] + _lerp(-0.055, 0.032, us), Z_LINE + _lerp(0.030, 0.014, us))
        return (loc, tgt, _lerp(50.0, 60.0, us), 11.0, _dist3(loc, bp), 0.0)
    if ff <= b["5_CORE_DEAD_STOP"][1]:
        u = _clamp01((ff - b["5_CORE_DEAD_STOP"][0]) / float(b["5_CORE_DEAD_STOP"][1] - b["5_CORE_DEAD_STOP"][0]))
        bp = bullet_pos_at(ff)
        tgt = (0.0, _lerp(0.002, 0.006, u), Z_LINE - 0.026)
        loc = (_lerp(0.84, 0.90, u), _lerp(0.000, 0.008, u), Z_LINE + _lerp(0.020, 0.014, u))
        loc, tgt = _apply_shakes(ff, loc, tgt)
        return (loc, tgt, _lerp(42.0, 41.0, u), 9.0, _dist3(loc, bp), 0.0)
    if ff <= b["6A_SMUG_REVEAL"][1]:  # Glock completely off-edge across 1057..1193; hero + ball + patting hand above subs!
        u = _clamp01((ff - b["6A_SMUG_REVEAL"][0]) / float(b["6A_SMUG_REVEAL"][1] - b["6A_SMUG_REVEAL"][0]))
        tgt = (0.0, 0.24, _lerp(1.23, 1.24, u))
        loc = SBC.v38_enhance_orbit_dolly((0.64, -1.56, 1.38), tgt, u, orbit_deg=3.5, dolly_m=0.06, arc_z=0.012)
        return (loc, tgt, _lerp(37.5, 39.0, u), 4.0, _dist3(loc, HERO_EYES_WORLD), 0.0)
    # 6B_V7_HEADSHOT_SHOCK: Wide 40.5-41.5mm climax framing keeping 38-50% of giant ball visible & both shoulders <= 0.82!
    u = _clamp01((ff - b["6B_V7_HEADSHOT_SHOCK"][0]) / float(max(1, b["6B_V7_HEADSHOT_SHOCK"][1] - b["6B_V7_HEADSHOT_SHOCK"][0])))
    us = _ss(0.0, 1.0, u)
    tgt = (_lerp(0.02, 0.025, us), _lerp(0.42, 0.43, us), _lerp(1.560, 1.568, us))
    loc = (_lerp(0.38, 0.40, us), _lerp(-0.96, -0.92, us), _lerp(1.585, 1.600, us))
    return (loc, tgt, _lerp(40.5, 41.5, us), 5.6, _dist3(loc, HERO_FOREHEAD_WORLD), 0.0)


def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens, fstop, focus, roll = camera_pose_tuple(float(f))
    return {"loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "focus": focus, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Beat-aware active hero AABB for 9:16 8-corner framing & subtitle-clearance QA."""
    ff, b = float(f), BEATS
    if ff <= b["1A_GLOCK_WHIP"][1]:
        if ff <= 12.0:
            return ((-0.025, Y_MUZZLE - 0.135, Z_LINE - 0.055), (0.025, Y_MUZZLE + 0.015, Z_LINE + 0.025))
        bp = bullet_pos_at(ff)
        return ((-0.010, bp[1] - 0.018, Z_LINE - 0.010), (0.010, bp[1] + 0.010, Z_LINE + 0.010))
    if ff <= b["2_SNAP_WHIP_MACRO"][1]:
        return ((-0.070, -0.050, Z_LINE - 0.055), (0.070, 0.085, Z_LINE + 0.050))
    if ff <= b["3A_REWIND_BANK"][1]:
        bp = bullet_pos_at(ff)
        return ((-0.022, bp[1] - 0.025, Z_LINE - 0.022), (0.022, bp[1] + 0.025, Z_LINE + 0.022))
    if ff <= b["3B_GIANT_BALL_DROP"][1]:
        gp, _ = giant_ball_drop_pos_at(ff)
        return ((-0.152, gp[1] - 0.152, gp[2] - 0.152), (0.152, gp[1] + 0.152, gp[2] + 0.152))
    if ff <= b["4A_SHOT2_BULLET_CAM"][1]:
        if ff <= float(EV["shot2_fire"]) + 7.0:
            return ((-0.025, Y_MUZZLE - 0.135, Z_LINE - 0.055), (0.025, Y_MUZZLE + 0.015, Z_LINE + 0.025))
        bp = bullet_pos_at(ff)
        return ((-0.010, bp[1] - 0.018, Z_LINE - 0.010), (0.010, bp[1] + 0.010, Z_LINE + 0.010))
    if ff <= b["4B_SOLID_CUTAWAY_SNAP"][1]:
        return ((-0.04, -0.150, Z_LINE - 0.150), (0.01, +0.150, Z_LINE + 0.150))
    if ff <= b["4C_ELASTIC_CHOKE_MACRO"][1]:
        bp = bullet_pos_at(ff)
        return ((-0.020, bp[1] - 0.032, Z_LINE - 0.038), (0.015, bp[1] + 0.042, Z_LINE + 0.038))
    if ff <= b["5_CORE_DEAD_STOP"][1]:
        return ((-0.04, -0.154, Z_LINE - 0.154), (0.01, +0.154, Z_LINE + 0.154))
    if ff <= b["6A_SMUG_REVEAL"][1]:
        return ((-0.18, -0.150, 0.970), (0.18, 0.500, 1.760))
    return ((-0.24, 0.360, 1.320), (0.24, 0.540, 1.780))
