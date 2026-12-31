"""p26_contract.py — Pure-Python V7 Overhaul SSOT for S3-26 `can-diamond-stop-bullet` (ZERO bpy, <= 340L)."""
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

EPISODE_ID = "S3-26"
SLUG = EPISODE_SLUG = "can-diamond-stop-bullet"
AUDIO_VERSION = "v7"
FPS, TOTAL_FRAMES, DURATION_S = 60, 1260, 21.00
RES_X, RES_Y = 1080, 1920
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Exact Collinear Act-1 Ray: Z(y) = 1.600 + 0.100 * y (Pitch +5.7106 deg; 0.0000 mm error!)
# Glock Muzzle -> Giant Diamond #1 (38mm) -> Massive 50mm Museum Diamond #2 -> Hero Forehead
Z_BENCH = Z_TABLE = 1.100
Z_VELVET_TOP = 1.525  # Sleek low-profile royal-navy velvet cushion top (zero hero torso block!)
Z_LINE_Y0, RAY_SLOPE = 1.600, 0.100
Y_MUZZLE = -1.250
Y_BULLET_CHAMBER = Y_MUZZLE - 0.025
Y_DIAMOND_1, DIAMOND1_RAD = 0.180, 0.019      # Giant 38mm (~22 ct) round brilliant solitaire
Y_DIAMOND_2, DIAMOND2_RAD = 0.320, 0.025      # Massive 50mm (~450 ct) museum brilliant centerpiece
Y_D1_FRONT, Y_D1_BACK = Y_DIAMOND_1 - DIAMOND1_RAD, Y_DIAMOND_1 + DIAMOND1_RAD
Y_D2_FRONT, Y_D2_BACK = Y_DIAMOND_2 - DIAMOND2_RAD, Y_DIAMOND_2 + DIAMOND2_RAD
Y_FOREHEAD = 0.900


def ray_pt(y: float) -> Vec3:
    return (0.0, float(y), Z_LINE_Y0 + RAY_SLOPE * float(y))


ACT1_MUZZLE_POS: Vec3 = ray_pt(Y_MUZZLE)       # (0.000, -1.250, 1.475)
DIAMOND1_POS: Vec3 = ray_pt(Y_DIAMOND_1)       # (0.000, +0.180, 1.618)
DIAMOND2_POS: Vec3 = ray_pt(Y_DIAMOND_2)       # (0.000, +0.320, 1.632)
HERO_BASE_POS: Vec3 = (0.000, 1.050, 0.000)    # MPFB2 hero facing -Y behind velvet plinth
HERO_EYES_WORLD: Vec3 = (0.000, 0.920, 1.642)
HERO_FOREHEAD_WORLD: Vec3 = ray_pt(Y_FOREHEAD) # (0.000, +0.900, 1.690)
HERO_CROWN_WORLD: Vec3 = (0.000, 1.000, 1.790)
ACT1_TARGET_POS: Vec3 = HERO_FOREHEAD_WORLD
_RAY_LEN = math.hypot(Y_FOREHEAD - Y_MUZZLE, HERO_FOREHEAD_WORLD[2] - ACT1_MUZZLE_POS[2])
ACT1_MUZZLE_DIR: Vec3 = (0.0, (Y_FOREHEAD - Y_MUZZLE) / _RAY_LEN, (HERO_FOREHEAD_WORLD[2] - ACT1_MUZZLE_POS[2]) / _RAY_LEN)
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0158, 0.00902, 0.00451

# Luxury Lit Jewel Museum Gallery Vault Bounds
ROOM_X_MIN, ROOM_X_MAX = -2.40, 2.40
ROOM_Y_MIN, ROOM_Y_MAX = -2.60, 2.40
ROOM_Z_MIN, ROOM_Z_MAX = 0.00, 3.00
ROOM_BOUNDS = (ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX)
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.35, 2.10, 0.45, 2.65
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # Inclusive last-frame safety (> TOTAL_FRAMES!)

# Locked V7 Event Timeline (100% synced to audio/output/voice_manifest.json & audio/gen_sfx.py!)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16, "bullet_cam_1": 22,
    "diamond1_hit": 128, "shot1_hit": 128, "act1_hit": 128, "diamond1_crack": 132,
    "diamond1_shatter": 146, "dust_cloud_peak": 260,
    "rewind_start": 368, "rewind_end": 418,
    "stack_start": 424, "d2_drop_start": 438, "d2_drop_land": 454, "stack_lock": 520,
    "shot2_fire": 533, "fire_2": 533, "brass_casing_2": 547, "bullet_cam_2": 551,
    "teardown_start": 577, "cut_d1_shatter": 606, "cleavage_plane_hit": 768,
    "diamond2_entry": 912, "teardown_end": 972,
    "climax_d1_shatter": 985, "bgm_silence_start": 989, "bullet_stop": 1001,
    "climax_shatter": 1001, "bgm_resume": 1007,
    "shock_realize": 1082,
    "headshot_fire": 1185, "headshot_impact": 1189, "headshot_exit": 1193,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_CHASE": (1, 96),
    "1B_DIAMOND1_IMPACT": (97, 186),
    "1C_HARDNESS_HERO_STAKES": (187, 362),
    "2A_BANKED_REWIND": (363, 422),
    "2B_DIAMOND2_HERO_STACK": (423, 530),
    "3A_SHOT2_BULLET_CAM": (531, 576),
    "3B1_SLICE_OPEN_D1": (577, 675),
    "3B2_CLEAVAGE_SEAMS": (676, 762),
    "3C1_PLANE_SPLIT_IMPACT": (763, 868),
    "3C2_CLEAVAGE_ORBIT_SWEEP": (869, 972),
    "4A_SILENCE_TWIN_SHATTER": (973, 1078),
    "4B_HERO_SHOCK_REALIZE": (1079, 1184),
    "5_V7_HEADSHOT_CLIMAX": (1185, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (96, 186, 362, 422, 530, 576, 675, 762, 868, 972, 1078, 1184)
HERO_WINDOWS: tuple[tuple[int, int], ...] = ((187, 362), (423, 530), (1079, 1184), (1185, TOTAL_FRAMES))

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 400, "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26,
    "ndc_y_center": -0.562, "max_end_s": 19.72,
}
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 450, 720)
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES, cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)

# Dynamic multi-beat FACS acting (rich 1C/4B micro-acting, level pre-climax head, zero W-pinch or zombie eye roll!)
_SHK_FACS = {"FACS_BrowUp_Inner": 0.28, "FACS_BrowUp_Outer": 0.36, "FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34}
HERO_EXPR_BEATS: tuple[tuple[int, str, dict[str, Any]], ...] = (
    (1, "curious", {"head": (1.5, -1.0, 2.0)}),
    (115, "tense", {"head": (1.0, 0.0, 1.5)}),
    (128, "flinch", {"head": (-4.5, -2.0, -3.5)}),
    (188, "flinch", {"head": (-6.5, -3.0, -6.0), "spine": (-4.0, -1.5, -2.0)}),
    (220, "shock", {"head": (4.5, 2.0, -5.0), "neck": (1.5, 0.5, -2.0), "jaw": 6.5, "facs": _SHK_FACS}),
    (248, "tense", {"head": (2.2, -3.2, 6.2), "neck": (0.8, -1.2, 2.2), "jaw": 0.0}),
    (282, "deadpan", {"head": (-1.2, 3.6, -6.5), "neck": (0.0, 1.4, -2.4), "spine": (0.5, 0.6, -1.0)}),
    (318, "curious", {"head": (1.8, -2.8, 5.8), "neck": (0.6, -1.0, 2.0), "spine": (1.0, -0.5, 1.0)}),
    (352, "deadpan", {"head": (-0.6, 2.2, -3.8), "neck": (0.0, 0.8, -1.4)}),
    (425, "curious", {"head": (-5.5, -1.8, 3.5), "neck": (-2.0, 0.0, 1.2)}),
    (464, "relief", {"head": (6.0, 1.2, -3.5), "neck": (2.2, 0.4, -1.0)}),
    (496, "smirk", {"head": (-1.8, 2.6, 5.8), "neck": (0.0, 0.8, 2.0)}),
    (528, "smirk", {"head": (-1.0, 1.8, 4.2), "neck": (0.2, 0.5, 1.2)}),
    (555, "tense", {"head": (1.0, 0.0, 1.5)}),
    (1001, "flinch", {"head": (-4.0, -1.5, -2.5)}),
    (1080, "tense", {"head": (3.2, -2.2, -4.5), "neck": (1.2, -0.6, -1.5), "spine": (1.2, 0.0, -0.5), "jaw": 0.0}),
    (1110, "flinch", {"head": (1.6, 2.6, 5.2), "neck": (0.5, 0.8, 1.8), "spine": (0.6, 0.4, 0.8), "jaw": 3.2, "lid": 1.2}),
    (1142, "shock", {"head": (0.4, -2.2, -4.2), "neck": (0.2, -0.6, -1.4), "spine": (0.4, -0.3, -0.5), "jaw": 6.0, "lid": -1.4, "facs": _SHK_FACS}),
    (1170, "shock", {"head": (-0.4, 0.8, 1.2), "neck": (0.0, 0.2, 0.4), "spine": (0.0, 0.0, 0.0), "jaw": 8.0, "lid": -1.8, "facs": _SHK_FACS}),
    (1184, "shock", {"head": (-0.5, 0.2, 0.2), "neck": (0.0, 0.0, 0.0), "spine": (0.0, 0.0, 0.0), "jaw": 8.4, "lid": -1.8, "facs": _SHK_FACS}),
)

_IMPACT_SHAKES: tuple[tuple[float, float], ...] = (
    (128.0, 0.0085), (146.0, 0.0110), (454.0, 0.0048), (606.0, 0.0065),
    (768.0, 0.0085), (885.0, 0.0060), (985.0, 0.0080), (1001.0, 0.0150),
)


def _clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
def _add3(a: Vec3, b: Vec3) -> Vec3: return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def is_hero_beat(fr: int) -> bool: return any(a <= int(fr) <= b for a, b in HERO_WINDOWS)


def _ss(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = _clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def gun_slide_recoil(f: float) -> float:
    ff = float(f)
    for f0 in (EV["shot1_fire"], EV["shot2_fire"]):
        if f0 <= ff < f0 + 24.0:
            return -0.036 * (1.0 - (1.0 - _clamp01((ff - f0) / 3.0)) ** 3.5) if ff <= f0 + 3.0 else -0.036 * (1.0 - _ss(f0 + 3.0, f0 + 24.0, ff))
    return 0.0


def bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0: return Y_BULLET_CHAMBER
    if ff <= 128.0: return _lerp(Y_MUZZLE, Y_D1_FRONT, (ff - 2.0) / 126.0)
    if ff <= 146.0: return _lerp(Y_D1_FRONT, Y_D1_BACK + 0.014, (ff - 128.0) / 18.0)
    if ff <= 212.0: return _lerp(Y_D1_BACK + 0.014, 1.480, ((ff - 146.0) / 66.0) ** 0.92)
    if ff < 363.0: return 1.550
    # Rewind 363..422: starts cleanly IN FRONT of pedestal/hero (y=0.285 -> cam y=0.127, 0.77m clear of hero head!)
    if ff <= 368.0: return _lerp(0.285, 0.265, _ss(363.0, 368.0, ff))
    if ff <= 418.0: return _lerp(0.265, Y_MUZZLE, _ss(368.0, 418.0, ff))
    if ff <= 422.0: return Y_MUZZLE
    if ff < 533.0: return Y_BULLET_CHAMBER
    if ff <= 576.0: return _lerp(Y_MUZZLE, Y_D1_FRONT - 0.045, (ff - 533.0) / 43.0)
    # Cutaway 577..972: continuous penetration D1 (606) -> D2 entry (768) -> core split (768..885) -> rear exit (885..972)
    if ff <= 635.0: return _lerp(Y_D1_FRONT - 0.045, Y_D1_BACK + 0.032, (ff - 576.0) / 59.0)
    if ff <= 768.0: return _lerp(Y_D1_BACK + 0.032, Y_D2_FRONT, (ff - 635.0) / 133.0)
    if ff <= 885.0: return _lerp(Y_D2_FRONT, Y_DIAMOND_2 + 0.012, _ss(768.0, 885.0, ff) ** 0.88)
    if ff <= 972.0: return _lerp(Y_DIAMOND_2 + 0.012, Y_D2_BACK + 0.022, (ff - 885.0) / 87.0)
    # 4A Twin-Shatter (973..1078): bullet clearly visible between D1 & D2 at f=989..1001, detonates D2 at f=1001!
    if ff <= 985.0: return _lerp(0.085, Y_D1_FRONT, (ff - 973.0) / 12.0)
    if ff <= 989.0: return _lerp(Y_D1_FRONT, 0.228, (ff - 985.0) / 4.0)
    if ff <= 1001.0: return _lerp(0.228, Y_D2_FRONT - 0.004, (ff - 989.0) / 12.0)
    if ff <= 1078.0: return _lerp(Y_D2_FRONT - 0.004, 0.620, ((ff - 1001.0) / 77.0) ** 0.85)
    return 0.620


def bullet_pos_at(f: float) -> Vec3: return ray_pt(bullet_y_at(f))
act1_bullet_pos_at = bullet_pos_at


def bullet_scale_at(f: float) -> float:
    if 973.0 <= float(f) <= 1078.0:
        return 1.55
    return SBC.v38_bullet_hero_scale(f, ((2, 118), (363, 418), (533, 574)), hero_scale=1.38, ramp=5)


def diamond2_pos_at(f: float) -> Vec3:
    """Snappy 0.267s (16f) accelerating gravity drop f=438..454 + 10f velvet cushion settle f=454..464."""
    ff = float(f)
    if ff <= 438.0: return (DIAMOND2_POS[0], DIAMOND2_POS[1], DIAMOND2_POS[2] + 0.230)
    if ff <= 454.0:
        u = (ff - 438.0) / 16.0
        return (DIAMOND2_POS[0], DIAMOND2_POS[1], DIAMOND2_POS[2] + 0.230 * (1.0 - u * u))
    if ff <= 464.0:
        v = (ff - 454.0) / 10.0
        return (DIAMOND2_POS[0], DIAMOND2_POS[1], DIAMOND2_POS[2] + 0.0065 * math.sin(math.pi * v) * math.exp(-1.8 * v))
    return DIAMOND2_POS


def hero_gaze_target_at(f: float) -> Vec3:
    ff = float(f)
    if ff <= 186.0: return DIAMOND1_POS
    if ff <= 215.0: return bullet_pos_at(ff)
    if ff <= 268.0: return (0.0, Y_DIAMOND_1, Z_VELVET_TOP + 0.03)
    if ff <= 318.0: return (0.22, -0.35, 1.62)
    if ff <= 362.0: return (-0.06, Y_DIAMOND_1, Z_VELVET_TOP + 0.05)
    if ff <= 464.0: return diamond2_pos_at(ff)
    if ff <= 492.0: return DIAMOND2_POS
    if ff <= 530.0: return (0.18, -0.42, 1.63)
    if ff <= 1078.0: return DIAMOND2_POS
    if ff <= 1108.0: return (0.0, Y_DIAMOND_2, Z_VELVET_TOP + 0.03)
    if ff <= 1138.0: return (0.02, 0.05, 1.595)
    return (0.0, -0.35, 1.618)  # Level/slightly below eye Z=1.642 -> ZERO zombie up-rolled white sclera!


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    ff = float(f)
    if ff <= 12.0 or (531.0 <= ff <= 540.0):
        return ((-0.022, Y_MUZZLE - 0.165, ACT1_MUZZLE_POS[2] - 0.068), (0.022, Y_MUZZLE + 0.018, ACT1_MUZZLE_POS[2] + 0.036))
    if ff <= 96.0 or (363.0 <= ff <= 422.0) or (541.0 <= ff <= 576.0):
        bp = bullet_pos_at(ff)
        return ((bp[0] - 0.014, bp[1] - 0.016, bp[2] - 0.014), (bp[0] + 0.014, bp[1] + 0.016, bp[2] + 0.014))
    if ff <= 186.0:
        return ((-0.024, Y_D1_FRONT - 0.005, DIAMOND1_POS[2] - 0.020), (0.024, Y_D1_BACK + 0.005, DIAMOND1_POS[2] + 0.012))
    if ff <= 362.0 or (423.0 <= ff <= 530.0) or ff >= 1079.0:
        return ((-0.12, 0.86, 1.48), (0.12, 1.06, 1.79))
    if ff <= 972.0:
        return ((-0.028, Y_D2_FRONT - 0.005, DIAMOND2_POS[2] - 0.024), (0.028, Y_D2_BACK + 0.005, DIAMOND2_POS[2] + 0.014))
    return ((-0.032, Y_D1_FRONT - 0.005, DIAMOND1_POS[2] - 0.022), (0.032, Y_D2_BACK + 0.006, DIAMOND2_POS[2] + 0.016))


def camera_pose_at(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Return `(loc, tgt, lens_mm, fstop, focus_m, roll_deg)` for every frame 1..1260."""
    ff = float(f)
    sh_loc, sh_tgt = SBC.v38_damped_shakes(ff, _IMPACT_SHAKES)
    if ff <= 96.0:
        loc, tgt, lens, fs, foc, roll = SBC.v38_shot1_cam_blend(
            ff, gun_loc=(0.480, Y_MUZZLE - 0.020, ACT1_MUZZLE_POS[2] + 0.018),
            gun_tgt=(0.0, Y_MUZZLE - 0.042, ACT1_MUZZLE_POS[2] - 0.012),
            gun_lens=28.0, gun_fstop=3.2, bullet_pos_fn=bullet_pos_at, beat1a_end=96,
            f_fire=EV["shot1_fire"], f_whip0=12, f_whip1=22, travel_dir=ACT1_MUZZLE_DIR,
            side_sign=1.0, lens_bc=31.0, fstop_bc=5.6,
        )
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), lens, fs, foc, roll

    if ff <= 186.0:
        u = _clamp01((ff - 97.0) / 89.0)
        tgt = _lv((0.0, Y_DIAMOND_1 - 0.006, 1.584), (0.0, Y_DIAMOND_1 + 0.014, 1.588), u)
        loc = SBC.v38_enhance_orbit_dolly((0.255, -0.055, 1.632), tgt, u, orbit_deg=14.0, dolly_m=0.040, arc_z=0.010)
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), _lerp(46.0, 42.0, u), 2.8, math.dist(loc, DIAMOND1_POS), 0.0

    if ff <= 362.0:
        u = _clamp01((ff - 187.0) / 175.0)
        tgt = (-0.01, 0.72, 1.55)
        loc = SBC.v38_enhance_orbit_dolly((0.21, -0.44, 1.725), tgt, u, orbit_deg=-7.0, dolly_m=0.14, arc_z=0.012)
        hh_l, hh_r = SBC.loop_handheld_offset(ff, TOTAL_FRAMES, 38.0, amp_m=0.0020, amp_deg=0.16)
        foc = SBC.diopter_focus_lerp(math.dist(loc, DIAMOND1_POS), math.dist(loc, HERO_EYES_WORLD), _ss(0.08, 0.36, u))
        return _add3(_add3(loc, sh_loc), hh_l), _add3(tgt, sh_tgt), _lerp(36.0, 40.0, u), 2.4, foc, hh_r

    if ff <= 422.0:
        bp = bullet_pos_at(ff)
        loc, tgt = SBC._bullet_cam_frame(bp, ACT1_MUZZLE_DIR, side_sign=1.0, side_off=0.062, back_off=0.158, up_off=0.022, lens_bc=31.0)
        roll = SBC.v38_rewind_bank_deg(ff, 363, EV["rewind_end"], peak_deg=-4.5)
        return loc, tgt, 31.0, 5.6, math.dist(loc, bp), roll

    if ff <= 530.0:
        u = _clamp01((ff - 423.0) / 107.0)
        tgt = (-0.01, 0.68, 1.555)
        loc = SBC.v38_enhance_orbit_dolly((0.21, -0.48, 1.735), tgt, u, orbit_deg=6.5, dolly_m=0.12, arc_z=0.012)
        hh_l, hh_r = SBC.loop_handheld_offset(ff, TOTAL_FRAMES, 36.0, amp_m=0.0020, amp_deg=0.15)
        foc = SBC.diopter_focus_lerp(math.dist(loc, DIAMOND2_POS), math.dist(loc, HERO_EYES_WORLD), _ss(0.45, 0.80, u))
        return _add3(_add3(loc, sh_loc), hh_l), _add3(tgt, sh_tgt), _lerp(35.0, 38.0, u), 2.4, foc, hh_r

    if ff <= 576.0:
        loc, tgt, lens, fs, foc, roll = SBC.v38_shot2_cam_blend(
            ff, gun_loc=(0.480, Y_MUZZLE - 0.020, ACT1_MUZZLE_POS[2] + 0.018),
            gun_tgt=(0.0, Y_MUZZLE - 0.042, ACT1_MUZZLE_POS[2] - 0.012),
            gun_lens=28.0, gun_fstop=3.2, bullet_pos_fn=bullet_pos_at, f_fire=EV["shot2_fire"],
            f_whip_delay=7, whip_frames=10, travel_dir=ACT1_MUZZLE_DIR, side_sign=1.0,
            lens_bc=31.0, fstop_bc=5.6, target_pos=DIAMOND2_POS,
        )
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), lens, fs, foc, roll

    # 3B1 (577..675): Wide Slice-Open Reveal (ZERO f=600 left-pedestal clip; level pitch reveals lit 2800K gallery!)
    if ff <= 675.0:
        u = _clamp01((ff - 577.0) / 98.0)
        tgt = _lv((0.0, 0.246, 1.592), (0.0, 0.260, 1.594), u)
        loc = SBC.v38_enhance_orbit_dolly((0.445, 0.140, 1.616), tgt, u, orbit_deg=-6.0, dolly_m=0.024, arc_z=0.006)
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), _lerp(28.0, 30.0, u), 5.6, math.dist(loc, tgt), 0.0

    # 3B2 (676..762, sub_frame_0720): Angle 1 — Front-3/4 Macro Hero Push-In (lit 2800K columns/sconces behind gem!)
    if ff <= 762.0:
        u = _clamp01((ff - 676.0) / 86.0)
        tgt = _lv((0.0, 0.305, 1.594), (0.0, Y_DIAMOND_2, 1.598), u)
        loc = SBC.v38_enhance_orbit_dolly((0.275, 0.135, 1.614), tgt, u, orbit_deg=-10.0, dolly_m=0.032, arc_z=0.006)
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), _lerp(33.0, 36.5, u), 5.6, math.dist(loc, DIAMOND2_POS), 0.0

    # 3C1 (763..868): Angle 2 — Tight Side-Orthogonal Cleavage Impact Macro (mushrooming copper nose splitting {111}!)
    if ff <= 868.0:
        u = _clamp01((ff - 763.0) / 105.0)
        tgt = (0.0, Y_DIAMOND_2, 1.578)
        loc = SBC.v38_enhance_orbit_dolly((0.285, Y_DIAMOND_2 - 0.015, 1.602), tgt, u, orbit_deg=15.0, dolly_m=0.022, arc_z=0.006)
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), _lerp(34.5, 37.5, u), 5.6, math.dist(loc, DIAMOND2_POS), 0.0

    # 3C2 (869..972): Angle 3 — Dramatic Rear-3/4 Orbital Sweep Watching Sheared Crystal & Exiting Bullet!
    if ff <= 972.0:
        u = _clamp01((ff - 869.0) / 103.0)
        tgt = (0.0, Y_DIAMOND_2 + 0.006, 1.580)
        loc = SBC.v38_enhance_orbit_dolly((0.248, Y_DIAMOND_2 + 0.160, 1.608), tgt, u, orbit_deg=20.0, dolly_m=-0.015, arc_z=0.008)
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), _lerp(34.0, 31.5, u), 5.6, math.dist(loc, DIAMOND2_POS), 0.0

    # 4A (973..1078): Full-Speed Twin Diamond Shatter Pullback (D1 f=985, D2 f=1001!)
    if ff <= 1078.0:
        u = _clamp01((ff - 973.0) / 105.0)
        tgt = (0.0, 0.262, 1.582)
        loc = SBC.v38_enhance_orbit_dolly((0.355, -0.075, 1.668), tgt, u, orbit_deg=-13.0, dolly_m=0.055, arc_z=0.014)
        return _add3(loc, sh_loc), _add3(tgt, sh_tgt), _lerp(35.0, 33.0, u), 3.2, math.dist(loc, DIAMOND2_POS), 0.0

    # 4B (1079..1184): Hero Realization & Dread (Unobstructed Torso + Shattered Brass Claws FG!)
    if ff <= 1184.0:
        u = _clamp01((ff - 1079.0) / 105.0)
        tgt = (0.0, 0.78, 1.575)
        loc = SBC.v38_enhance_orbit_dolly((0.22, -0.32, 1.725), tgt, u, orbit_deg=6.0, dolly_m=0.14, arc_z=0.010)
        hh_l, hh_r = SBC.loop_handheld_offset(ff, TOTAL_FRAMES, 44.0, amp_m=0.0018, amp_deg=0.15)
        return _add3(_add3(loc, sh_loc), hh_l), _add3(tgt, sh_tgt), _lerp(42.0, 47.0, u), 2.8, math.dist(loc, HERO_EYES_WORLD), hh_r

    # 5 (1185..1260): V7 Headshot Climax — Forehead Hole Upper-Center + Shattered Diamond Pedestal Lower 25-30% FG!
    u = _clamp01((ff - 1185.0) / float(max(1, TOTAL_FRAMES - 1185)))
    tgt = (-0.01, 0.80, 1.580)
    loc = _lv((0.19, -0.26, 1.715), (0.21, -0.20, 1.730), u)
    return loc, tgt, 46.0, 5.6, math.dist(loc, HERO_FOREHEAD_WORLD), 0.0


camera_pose_tuple = camera_pose_at
