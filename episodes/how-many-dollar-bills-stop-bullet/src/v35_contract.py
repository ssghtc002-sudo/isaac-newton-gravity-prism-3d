"""v35_contract.py — Pure-Python SSOT for S3-01 V37 'Bullet-Cam Chase + Electric Rewind + Tight Catch-Cold + 0.30s Loop' (ZERO bpy, <= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-many-dollar-bills-stop-bullet"
AUDIO_VERSION = STYLE_MODE = "v35_master"
FPS, TOTAL_FRAMES, DURATION_S = 60, 1188, 19.80
RES_X, RES_Y = 1080, 1920
CYC_TEAL_LINEAR: tuple[float, float, float] = (0.016, 0.210, 0.286)

ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09", "pbr_steel": "Metal046B", "pbr_copper": "Metal048B", "pbr_linen": "rough_linen",
    "bullet_glb": "bullet_9mm_parabellum.glb", "pistol_glb": "pistol_glock_9mm.glb",
    "bill_front_png": "dollar_bill_front.png", "bill_edge_png": "dollar_bill_edge.png", "bill_strap_png": "dollar_strap_100.png",
}

# Continuous world axis: shooting along +X toward photoreal character facing -X
Y_AXIS, Z_AXIS, CYC_FLOOR_Z = 0.0, 0.0, -1.685

# Free-floating Glock 17 Gen 5 (Shot 1, rewind return, Shot 2, and exact loop tail)
GUN_MUZZLE_X, GUN_X0, GUN_X1 = -0.5200, -0.7060, -0.5200
GUN_POS: tuple[float, float, float] = (-0.6130, 0.0000, 0.0000)
GUN_PIVOT_WORLD: tuple[float, float, float] = (-0.6000, 0.0000, -0.0480)
GUN_VIS_WINDOWS: tuple[tuple[int, int], ...] = ((1, 52), (295, 345), (464, 514), (1178, TOTAL_FRAMES))
PISTOL_MUZZLE_X, BULLET_SPAWN_X = GUN_MUZZLE_X, -0.5260

# Single bill, 105mm macro fiber jungle, 600-bill 132mm cash stack, and hero 1.38x ribbed 9mm bullet
X_SINGLE_BILL = SINGLE_BILL_X = 0.0200
MACRO_CENTER: tuple[float, float, float] = (0.0200, 0.0000, 0.0000)
FIBER_MACRO_CENTER: tuple[float, float, float] = (0.2260, 0.0000, 0.0000)
FIBER_PATCH_W_X, FIBER_PATCH_H_Z = 0.0360, 0.0480
N_BILLS, N_STRAPS, BILL_THICK = 600, 6, 0.00022
BILL_W_Y, BILL_H_Z, BILL_HALF_W, BILL_HALF_H = 0.1560, 0.0663, 0.0780, 0.03315
STACK_X0, STACK_X1, STACK_LEN_X, STACK_CX = 0.1600, 0.2920, 0.1320, 0.2260
STACK_PAYOFF_DROP_Z = -0.0680
BULLET_LEN, BULLET_DIAM, BULLET_RADIUS, BULLET_SCALE = 0.0220, 0.0124, 0.0062, 1.38
BULLET_PEAK_X, BULLET_REST_X, REAR_BULGE_X_MAX = 0.2845, 0.2793, 0.3115

# V35 Photoreal character: dead-center FOREHEAD (above brows) right on bullet centerline Z = 0.0 (MPFB2 -Y rotated -90 deg Z -> -X)
CHAR_POS: tuple[float, float, float] = (0.4600, 0.0000, -1.6710)
CHAR_YAW_RAD = -1.57079632679
CHAR_FOREHEAD_WORLD: tuple[float, float, float] = (0.3145, 0.0000, 0.0000)
CHAR_SKULL_EXIT_WORLD: tuple[float, float, float] = (0.5080, 0.0000, 0.0000)
CHAR_EYES_WORLD: tuple[float, float, float] = (0.3220, 0.0000, -0.0290)
CHAR_NOSE_WORLD: tuple[float, float, float] = (0.3074, 0.0000, -0.0870)
CHAR_HEAD_CENTER: tuple[float, float, float] = (0.41125, 0.0000, -0.0210)
CHAR_CROWN_Z = 0.1050
EYE_GAP_MIN_M = NOSE_GAP_MIN_M = CHAR_EYES_WORLD[0] - REAR_BULGE_X_MAX  # 0.0105 m (10.5 mm clear of rear dome)
NOSE_BELOW_STACK_M = -BILL_HALF_H - CHAR_NOSE_WORLD[2]  # 0.05385 m (~54 mm below stack bottom)

# In-world laser-engraved branding on Glock 17 slide flat (ZERO 2D overlay)
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: tuple[float, float, float] = (-0.5880, -0.0135, 0.0020)
BRAND_PLATE_HALF_X, BRAND_PLATE_HALF_Z = 0.0200, 0.0040

BEATS: dict[str, tuple[int, int]] = {
    "B0_SHOT1_FIRE": (1, 52), "B1_BILL_RIP_1": (52, 118), "B2A_FOREHEAD_ENTRY": (118, 158),
    "B2B_SKULL_HOLE_REVEAL": (158, 198), "B3_FREEZE": (198, 212), "B4_CHASE_REWIND": (212, 342),
    "B5_STACK_BUILD": (342, 464), "B6_SHOT2_FIRE": (464, 518), "B7_MACRO_FIBER_JUNGLE": (518, 636),
    "B8_STACK_TEARDOWN": (636, 804), "B9_SILENCE_HEARTBEAT": (804, 834),
    "B10_CATCH_COLD": (834, 965), "B11_PAYOFF_REACTION": (965, 1170), "B12_LOOP_WHIP": (1170, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("0a_shot1_glock_fire", 1, 14), ("0b_shot1_bullet_chase", 24, 52), ("1_single_bill_rip", 52, 118),
    ("2a_forehead_entry", 118, 158), ("2b_skull_hole_reveal", 158, 198), ("3_tension_freeze", 198, 212),
    ("4a_rewind_hole_seal", 212, 252), ("4b_rewind_bill_chase", 252, 298), ("4c_rewind_gun_return", 298, 342),
    ("5_auto_stack_build", 342, 464), ("6a_shot2_glock_fire", 464, 482), ("6b_shot2_bullet_chase", 491, 518),
    ("7a_macro_cotton", 518, 582), ("7b_macro_linen", 582, 636),
    ("8_low34_teardown", 636, 804), ("9_silence_heartbeat", 804, 834), ("10_catch_cold_macro", 834, 974),
    ("11a_one_eye_peek", 974, 1055), ("11b_crossed_eyes_smirk", 1055, 1170), ("12_seamless_loop_whip", 1170, TOTAL_FRAMES),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

EV: dict[str, int] = {
    "trigger_1": 1, "fire_1": 2, "slide_back_1": 9, "gun_hide_1": 52, "bill_rip_1": 78, "bill_petals_1": 86,
    "head_entry": 148, "head_pass": 158, "head_exit": 168, "freeze_start": 198, "freeze_end": 212,
    "rewind_start": 212, "rewind_hole_seal": 244, "rewind_bill_restore": 268, "rewind_end": 342,
    "auto_stack_start": 346, "auto_stack_end": 454, "stack_settled": 464,
    "fire_2": 472, "slide_back_2": 479, "gun_hide_2": 514, "fiber_dive_start": 518, "hl_cotton": 556, "hl_linen": 604,
    "cutaway_open": 622, "front_impact": 636, "stack_recoil_peak": 644, "confetti_burst": 696, "stack_grip": 760,
    "bgm_silence_start": 804, "bgm_resume": 822, "heartbeat": 822,
    "catch_stretch_peak": 912, "catch_cold_snap": 924, "bullet_dead_stop": 924, "elastic_snap_end": 948, "gasp": 946,
    "cutaway_close_start": 960, "cutaway_sealed": 975,
    "eye_peek_l": 1005, "eyes_open": 1048, "crossed_eyes": 1075, "relief_smirk": 1095, "coffin_wink": 1145,
    "loop_whip_start": 1170, "loop_gun_return": 1178, "gun_loop_show": 1178,
}

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 410, "outline_px": 4, "shadow_px": 2, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573,
}
QA_HERO_FRAMES: list[int] = [3, 30, 82, 152, 204, 244, 272, 405, 473, 556, 604, 700, 912, 926, 1020, 1095, 1145]


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def _lv(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)
def _hermite(p0: float, p1: float, m0: float, m1: float, dt: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return (2.0 * t3 - 3.0 * t2 + 1.0) * p0 + (t3 - 2.0 * t2 + t) * (m0 * dt) + (-2.0 * t3 + 3.0 * t2) * p1 + (t3 - t2) * (m1 * dt)
def _quad3(p0: tuple[float, float, float], p1: tuple[float, float, float], p2: tuple[float, float, float], u1: float, u: float) -> tuple[float, float, float]:
    l0, l1, l2 = ((u - u1) * (u - 1.0)) / u1, (u * (u - 1.0)) / (u1 * (u1 - 1.0)), (u * (u - u1)) / (1.0 - u1)
    return (l0 * p0[0] + l1 * p1[0] + l2 * p2[0], l0 * p0[1] + l1 * p1[1] + l2 * p2[1], l0 * p0[2] + l1 * p1[2] + l2 * p2[2])


def is_rewind_frame(f: float) -> bool: return 212.0 <= float(f) <= 342.0


def hole_open_weight(f: float) -> float:
    """Through-hole weight: 0 (f<148) -> ramps 0..1 (148..154) -> holds 1.0 (154..240) -> snaps 1..0 (240..248) -> 0."""
    ff = float(f)
    if ff < 148.0 or ff >= 248.0: return 0.0
    if ff <= 154.0: return smoothstep(148.0, 154.0, ff)
    if ff <= 240.0: return 1.0
    return 1.0 - smoothstep(240.0, 248.0, ff)


def gun_slide_recoil(f: float) -> float:
    ff = float(f)
    if 2.0 <= ff < 53.0:
        return -0.0285 * (1.0 - (1.0 - clamp((ff - 2.0) / 7.0, 0.0, 1.0)) ** 2.0) if ff <= 9.0 else -0.0285 * (1.0 - 0.18 * smoothstep(9.0, 52.0, ff))
    if 472.0 <= ff < 515.0:
        return -0.0285 * (1.0 - (1.0 - clamp((ff - 472.0) / 7.0, 0.0, 1.0)) ** 2.0) if ff <= 479.0 else -0.0285 * (1.0 - 0.18 * smoothstep(479.0, 514.0, ff))
    return 0.0


def gun_free_recoil_pose(f: float) -> tuple[float, float]:
    ff = float(f)
    for f0, fp, fe in ((5.0, 38.0, 53.0), (475.0, 502.0, 515.0)):
        if f0 <= ff < fe:
            if ff <= fp:
                s = 1.0 - (1.0 - (ff - f0) / (fp - f0)) ** 2.2
                return (-0.0320 * s, 12.0 * s)
            t = clamp((ff - fp) / (fe - fp - 1.0), 0.0, 1.0)
            return (-0.0320 - 0.0030 * t, 12.0 + 0.6 * t)
    return (0.0, 0.0)


def bullet_x(frame: float) -> float:
    """Shot 1 (-0.526->0.020@78->0.3145@148->0.508@168->0.585@198..212), C1 Rewind (0.585->0.3145@244->0.020@268->-0.526@342), Shot 2."""
    ff = float(frame)
    if ff <= 1.0: return BULLET_SPAWN_X
    if ff <= 2.0: return lerp(BULLET_SPAWN_X, GUN_MUZZLE_X, ff - 1.0)
    if ff <= 78.0:
        u = (ff - 2.0) / 76.0
        return lerp(GUN_MUZZLE_X, X_SINGLE_BILL, 0.85 * u + 0.15 * (1.0 - (1.0 - u) ** 2.0))
    if ff <= 148.0: return lerp(X_SINGLE_BILL, CHAR_FOREHEAD_WORLD[0], (ff - 78.0) / 70.0)
    if ff <= 168.0: return lerp(CHAR_FOREHEAD_WORLD[0], CHAR_SKULL_EXIT_WORLD[0], (ff - 148.0) / 20.0)
    if ff <= 198.0:
        u = (ff - 168.0) / 30.0
        return lerp(CHAR_SKULL_EXIT_WORLD[0], 0.5850, 1.0 - (1.0 - u) ** 1.8)
    if ff <= 212.0: return 0.5850
    if ff <= 244.0: return _hermite(0.5850, CHAR_FOREHEAD_WORLD[0], 0.0, -0.0110, 32.0, (ff - 212.0) / 32.0)
    if ff <= 268.0: return _hermite(CHAR_FOREHEAD_WORLD[0], X_SINGLE_BILL, -0.0110, -0.0115, 24.0, (ff - 244.0) / 24.0)
    if ff <= 342.0: return _hermite(X_SINGLE_BILL, BULLET_SPAWN_X, -0.0115, 0.0, 74.0, (ff - 268.0) / 74.0)
    if ff <= 471.0: return BULLET_SPAWN_X
    if ff <= 472.0: return lerp(BULLET_SPAWN_X, GUN_MUZZLE_X, ff - 471.0)
    if ff <= 636.0: return lerp(GUN_MUZZLE_X, STACK_X0, (ff - 472.0) / 164.0)
    if ff <= 804.0: return lerp(STACK_X0, 0.2680, 1.0 - (1.0 - (ff - 636.0) / 168.0) ** 2.15)
    if ff <= 912.0: return lerp(0.2680, BULLET_PEAK_X, 1.0 - (1.0 - (ff - 804.0) / 108.0) ** 2.4)
    if ff <= 934.0: return lerp(BULLET_PEAK_X, BULLET_REST_X, smoothstep(912.0, 934.0, ff))
    if ff < 948.0:
        u = (ff - 934.0) / 14.0
        return BULLET_REST_X + 0.00045 * math.sin(math.pi * u) * math.exp(-1.8 * u) * (1.0 - smoothstep(944.0, 948.0, ff))
    return BULLET_REST_X if ff < 1170.0 else BULLET_SPAWN_X

bullet_nose_x = bullet_x

def bills_count_at(f: float) -> float:
    ff = float(f)
    return 0.0 if (ff < 636.0 or ff >= 1170.0) else clamp((bullet_x(ff) - STACK_X0) / (BULLET_PEAK_X - STACK_X0) * float(N_BILLS), 0.0, float(N_BILLS))


def bullet_spin_rad(frame: float) -> float:
    ff = float(frame)
    if ff <= 342.0 or (471.0 <= ff <= 804.0): return (max(0.0, bullet_x(ff) - GUN_MUZZLE_X) / 0.14) * 2.0 * math.pi
    if ff < 471.0 or ff >= 1170.0: return 0.0
    s804 = ((0.2680 - GUN_MUZZLE_X) / 0.14) * 2.0 * math.pi
    return s804 + 0.42 * 2.0 * math.pi if ff >= 924.0 else s804 + (0.42 * 2.0 * math.pi) * (1.0 - (1.0 - (ff - 804.0) / 120.0) ** 3.2)


def bullet_mushroom_scale(frame: float) -> tuple[float, float, float]:
    ff = float(frame)
    if ff <= 636.0 or ff >= 1170.0: return (1.0, 1.0, 1.0)
    if ff <= 822.0:
        t = smoothstep(636.0, 822.0, ff)
        return (lerp(1.0, 0.88, t), lerp(1.0, 1.24, t), lerp(1.0, 1.24, t))
    if ff <= 924.0:
        t = smoothstep(822.0, 924.0, ff)
        return (lerp(0.88, 0.76, t), lerp(1.24, 1.46, t), lerp(1.24, 1.46, t))
    return (0.76, 1.46, 1.46)


def bullet_tilt_rad(frame: float) -> tuple[float, float]:
    ff = float(frame)
    if ff <= 902.0 or ff >= 1170.0: return (0.0, 0.0)
    t = smoothstep(902.0, 938.0, ff)
    return (math.radians(9.5) * t, math.radians(5.4) * t)


def dome_bulge_m(frame: float) -> float:
    ff = float(frame)
    if ff <= 795.0 or ff >= 1170.0: return 0.0
    if ff <= 912.0: return 0.0195 * smoothstep(795.0, 912.0, ff)
    if ff <= 934.0: return lerp(0.0195, 0.0108, smoothstep(912.0, 934.0, ff))
    if ff < 948.0:
        u = (ff - 934.0) / 14.0
        return 0.0108 + 0.0014 * math.sin(2.0 * math.pi * u) * math.exp(-2.0 * u) * (1.0 - smoothstep(944.0, 948.0, ff))
    return 0.0108


def stack_kick_x(frame: float) -> float:
    ff = float(frame)
    if 636.0 < ff < 676.0:
        dt = ff - 636.0
        return 0.0160 * (dt / 8.0) * math.exp(1.0 - dt / 8.0) * (1.0 - smoothstep(662.0, 676.0, ff))
    if 920.0 < ff <= 928.0: return lerp(0.0, 0.0055, smoothstep(920.0, 928.0, ff))
    if 928.0 < ff <= 944.0: return lerp(0.0055, -0.0022, smoothstep(928.0, 944.0, ff))
    return lerp(-0.0022, 0.0, smoothstep(944.0, 964.0, ff)) if 944.0 < ff < 964.0 else 0.0


def fiber_macro_weight(f: float) -> float: return clamp(smoothstep(518.0, 526.0, float(f)) * (1.0 - smoothstep(622.0, 636.0, float(f))), 0.0, 1.0)
def cutaway_open_weight(f: float) -> float: return clamp(smoothstep(622.0, 634.0, float(f)) * (1.0 - smoothstep(960.0, 975.0, float(f))), 0.0, 1.0)
def cotton_highlight_strength(f: float) -> float:
    ff = float(f)
    return 0.0 if (ff <= 532.0 or ff >= 580.0) else clamp(smoothstep(532.0, 548.0, ff) * (1.0 - smoothstep(566.0, 580.0, ff)), 0.0, 1.0)
def linen_highlight_strength(f: float) -> float:
    ff = float(f)
    return 0.0 if (ff <= 580.0 or ff >= 628.0) else clamp(smoothstep(580.0, 594.0, ff) * (1.0 - smoothstep(614.0, 628.0, ff)), 0.0, 1.0)
def rear_bulge_factor(f: float) -> float: return clamp(dome_bulge_m(f) / 0.0195, 0.0, 1.0)


def v35_camera_pose_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float, float]:
    """V37 14-stage cinema camera: Shot1+BulletCam, Bill, Entry, Hole, Banked Rewind, Build, Shot2+BulletCam, Macro, Teardown, Tight Catch, Payoff, 0.30s Whip."""
    ff, bx = clamp(float(f), 1.0, float(TOTAL_FRAMES)), bullet_x(clamp(float(f), 1.0, float(TOTAL_FRAMES)))
    loc_0, tgt_0 = (-0.500, -0.490, 0.045), (-0.610, 0.000, -0.035)
    d0, u6 = clamp((ff - 1.0) / 13.0, 0.0, 1.0), clamp((ff - 464.0) / 18.0, 0.0, 1.0)
    k1 = math.exp(-max(0.0, ff - 2.0) * 0.48) * math.sin(max(0.0, ff - 2.0) * 2.4) if 2.0 <= ff <= 14.0 else 0.0
    k2 = math.exp(-max(0.0, ff - 472.0) * 0.48) * math.sin(max(0.0, ff - 472.0) * 2.4) if 472.0 <= ff <= 482.0 else 0.0
    u1, u2a, u2b = clamp((ff - 52.0) / 66.0, 0.0, 1.0), clamp((ff - 118.0) / 40.0, 0.0, 1.0), clamp((ff - 158.0) / 54.0, 0.0, 1.0)
    u4b, u4c = clamp((ff - 252.0) / 46.0, 0.0, 1.0), clamp((ff - 298.0) / 44.0, 0.0, 1.0)
    u5, u7, u8 = clamp((ff - 342.0) / 122.0, 0.0, 1.0), clamp((ff - 518.0) / 118.0, 0.0, 1.0), clamp((ff - 636.0) / 168.0, 0.0, 1.0)
    u9, u10 = clamp((ff - 804.0) / 170.0, 0.0, 1.0), clamp((ff - 974.0) / 196.0, 0.0, 1.0)
    z7 = 0.94 * smoothstep(528.0, 558.0, ff) + 0.06 * smoothstep(548.0, 608.0, ff)
    d7, lens7 = lerp(0.180, 0.122, z7), lerp(64.5, 84.0, z7)
    w_orb, w_rw1 = smoothstep(156.0, 170.0, ff), smoothstep(212.0, 242.0, ff)
    rw_skull_loc = _quad3((0.872, -0.710, 0.109), (0.500, -0.625, 0.088), (0.125, -0.495, 0.068), 0.45, w_rw1)
    rw_skull_tgt = (lerp(0.463, 0.352, w_rw1), 0.0, -0.005)
    roll = -4.5 * math.sin(math.pi * clamp((ff - 212.0) / 130.0, 0.0, 1.0)) if 212.0 <= ff <= 342.0 else 0.0

    stages: list[tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]] = [
        ((loc_0[0] + 0.008 * d0, loc_0[1] - 0.008 * d0, loc_0[2] + 0.002 * d0 + 0.002 * k1), (tgt_0[0] + 0.004 * d0, 0.0, tgt_0[2] + 0.001 * k1), 36.0, 4.5, smoothstep(14.0, 24.0, ff)),
        ((bx - 0.145, -0.058, 0.028), (bx + 0.048, 0.0, -0.004), 42.0, 5.6, smoothstep(52.0, 64.0, ff)),
        ((0.248 - 0.018 * u1, -0.334 - 0.014 * u1, 0.048 - 0.006 * u1), (lerp(0.027, clamp(bx, 0.020, 0.068), 0.35), 0.0, 0.0), 58.0, 8.0, smoothstep(118.0, 130.0, ff)),
        ((-0.060 + 0.018 * u2a, -0.745 + 0.022 * u2a, 0.118 - 0.008 * u2a), (0.378 + 0.008 * u2a, 0.0, -0.014), 38.0, 7.1, w_orb),
        ((0.860 + 0.012 * u2b, -0.720 - 0.065 * math.sin(math.pi * w_orb) + 0.010 * u2b, 0.105 + 0.004 * u2b), (0.455 + 0.008 * u2b, 0.0, -0.005), 36.0, 6.3, smoothstep(212.0, 218.0, ff)),
        (rw_skull_loc, rw_skull_tgt, lerp(36.0, 44.0, w_rw1), 8.0, smoothstep(246.0, 256.0, ff)),
        ((bx + 0.125, -0.320 - 0.016 * math.sin(math.pi * u4b), 0.048), (bx - 0.006, 0.0, 0.0), 48.0, 7.1, smoothstep(298.0, 314.0, ff)),
        ((lerp(bx + 0.125, -0.495, u4c), lerp(-0.320, -0.492, u4c), lerp(0.048, 0.045, u4c)), (lerp(bx - 0.006, -0.608, smoothstep(310.0, 342.0, ff)), 0.0, lerp(0.0, -0.034, u4c)), lerp(48.0, 38.0, u4c), lerp(7.1, 5.0, u4c), smoothstep(342.0, 358.0, ff)),
        ((0.105 + 0.045 * u5, -0.880 + 0.025 * u5, 0.145 - 0.025 * u5), (0.340, 0.0, -0.032), 40.0, 6.3, smoothstep(464.0, 471.0, ff)),
        ((loc_0[0] + 0.008 * u6, loc_0[1] - 0.008 * u6, loc_0[2] + 0.002 * u6 + 0.002 * k2), (tgt_0[0] + 0.004 * u6, 0.0, tgt_0[2] + 0.001 * k2), 36.0, 4.5, smoothstep(482.0, 491.0, ff)),
        ((bx - 0.148, -0.058, 0.028), (bx + 0.052, 0.0, -0.004), 42.0, 5.6, smoothstep(518.0, 528.0, ff)),
        ((FIBER_MACRO_CENTER[0] - 0.0025 + 0.0050 * u7, -d7, 0.0040 - 0.0025 * u7), (FIBER_MACRO_CENTER[0] - 0.0015 + 0.0030 * u7, 0.0, 0.0010 - 0.0015 * u7), lens7, 11.0, smoothstep(622.0, 636.0, ff)),
        ((lerp(0.105, 0.145, u8), -0.385 + 0.012 * u8, -0.036 + 0.008 * u8), (clamp(bx, STACK_X0, 0.270), 0.0, 0.0), 46.0, 6.3, smoothstep(800.0, 814.0, ff)),
        ((lerp(0.395, 0.415, u9), lerp(-0.335, -0.305, u9), lerp(0.036, 0.040, u9)), (lerp(0.295, 0.302, u9), 0.0, -0.012), 52.0, 7.1, smoothstep(954.0, 974.0, ff)),
        ((-0.085 - 0.030 * u10, -0.920 - 0.025 * u10, 0.145 - 0.012 * u10), (0.295, 0.0, -0.075), 38.0, 6.3, 0.0),
    ]
    loc, tgt, lens, fstop, _ = stages[0]
    for i in range(1, len(stages)):
        w = stages[i - 1][4]
        loc, tgt = _lv(loc, stages[i][0], w), _lv(tgt, stages[i][1], w)
        lens, fstop = lerp(lens, stages[i][2], w), lerp(fstop, stages[i][3], w)
    for f0 in (151.0, 203.0):
        if f0 <= ff <= f0 + 4.0:
            j = math.exp(-(ff - f0) * 0.90) * math.cos((ff - f0) * math.pi) * (1.0 - smoothstep(f0 + 3.0, f0 + 4.0, ff))
            loc, tgt = (loc[0], loc[1] - 0.0016 * j, loc[2] + 0.0022 * j), (tgt[0], tgt[1] - 0.0008 * j, tgt[2] + 0.0011 * j)
    if 924.0 <= ff <= 934.0:
        punch = math.exp(-(ff - 924.0) * 0.38) * math.sin((ff - 924.0) * 3.1) * (1.0 - smoothstep(932.0, 934.0, ff))
        loc = (loc[0] + 0.0028 * punch, loc[1] - 0.0018 * punch, loc[2] + 0.0042 * punch)
        tgt = (tgt[0] + 0.0014 * punch, tgt[1], tgt[2] + 0.0024 * punch)
    w_fh = smoothstep(126.0, 136.0, ff) * (1.0 - smoothstep(156.0, 166.0, ff)) + 0.80 * smoothstep(236.0, 242.0, ff) * (1.0 - smoothstep(246.0, 254.0, ff))
    w_bc = smoothstep(18.0, 24.0, ff) * (1.0 - smoothstep(52.0, 60.0, ff)) + smoothstep(486.0, 491.0, ff) * (1.0 - smoothstep(518.0, 524.0, ff))
    focus_0, w_loop = math.dist(loc_0, tgt_0), smoothstep(1170.0, float(TOTAL_FRAMES), ff)
    focus = lerp(lerp(math.dist(loc, tgt), math.dist(loc, CHAR_FOREHEAD_WORLD), w_fh), math.dist(loc, (bx - 0.009, 0.0, 0.0)), w_bc)
    if w_loop >= 1.0: return (loc_0, tgt_0, 36.0, 4.5, max(0.03, focus_0), 0.0)
    if w_loop > 0.0:
        return (_lv(loc, loc_0, w_loop), _lv(tgt, tgt_0, w_loop), lerp(lens, 36.0, w_loop), lerp(fstop, 4.5, w_loop), max(0.03, lerp(focus, focus_0, w_loop)), 0.0)
    return (loc, tgt, lens, fstop, max(0.03, focus), roll)


camera_pose = v35_camera_pose_at
def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens, fstop, foc, roll = v35_camera_pose_at(f)
    return {"loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "focus": foc, "roll_deg": roll}
def focus_distance_at(f: float, cam_loc: tuple[float, float, float], tgt: tuple[float, float, float]) -> float: return v35_camera_pose_at(f)[4]


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    ff, bx = float(f), bullet_x(float(f))
    if ff <= 18.0 or (470.0 <= ff <= 486.0) or ff >= 1178.0:
        return ((GUN_X0, -0.018, -0.108), (GUN_X1 + 0.020, 0.018, 0.024))
    if ff < 62.0 or (486.0 < ff <= 518.0):
        return ((bx - BULLET_LEN, -BULLET_RADIUS, -BULLET_RADIUS), (bx, BULLET_RADIUS, BULLET_RADIUS))
    if ff <= 118.0:
        return ((X_SINGLE_BILL - 0.016, -0.030, -BILL_HALF_H), (max(X_SINGLE_BILL + 0.024, min(bx, 0.085)), 0.030, BILL_HALF_H))
    if ff <= 158.0: return ((0.307, -0.095, -0.095), (0.510, 0.095, CHAR_CROWN_Z))
    if ff <= 212.0: return ((0.322, -0.095, -0.095), (0.590, 0.095, CHAR_CROWN_Z))
    if ff <= 342.0: return ((bx - BULLET_LEN, -BULLET_RADIUS, -BULLET_RADIUS), (bx, BULLET_RADIUS, BULLET_RADIUS))
    if ff < 470.0: return ((STACK_X0, -BILL_HALF_W, -0.100), (0.500, BILL_HALF_W, CHAR_CROWN_Z))
    if ff <= 622.0: return ((FIBER_MACRO_CENTER[0] - 0.0045, -0.0025, -0.0055), (FIBER_MACRO_CENTER[0] + 0.0045, 0.0025, 0.0065))
    if ff < 636.0: return ((STACK_X0, -0.030, -BILL_HALF_H), (STACK_X1, 0.030, BILL_HALF_H))
    if ff <= 804.0: return ((max(STACK_X0, bx - 0.034), -0.028, -BILL_HALF_H), (min(STACK_X1, bx + 0.028), 0.028, BILL_HALF_H))
    if ff < 974.0: return ((BULLET_REST_X - 0.022, -0.028, -BILL_HALF_H), (CHAR_EYES_WORLD[0] + 0.016, 0.028, BILL_HALF_H))
    return ((STACK_X0, -BILL_HALF_W, -0.100), (0.500, BILL_HALF_W, CHAR_CROWN_Z))


if __name__ == "__main__":
    xs1, rw = [bullet_x(fr) for fr in range(1, 199)], [bullet_x(fr) for fr in range(212, 343)]
    assert TOTAL_FRAMES == 1188 and DURATION_S == 19.80
    assert all(xs1[i + 1] >= xs1[i] - 1e-9 for i in range(len(xs1) - 1)), "Shot 1 not monotonic"
    assert all(rw[i + 1] <= rw[i] + 1e-9 for i in range(len(rw) - 1)), "Rewind not decreasing"
    assert abs(bullet_x(78.0) - X_SINGLE_BILL) < 1e-9 and abs(bullet_x(148.0) - CHAR_FOREHEAD_WORLD[0]) < 1e-9
    assert abs(bullet_x(158.0) - CHAR_HEAD_CENTER[0]) < 1e-9 and abs(bullet_x(168.0) - CHAR_SKULL_EXIT_WORLD[0]) < 1e-9
    assert abs(bullet_x(198.0) - 0.5850) < 1e-9 and abs(bullet_x(212.0) - 0.5850) < 1e-9
    assert abs(bullet_x(244.0) - CHAR_FOREHEAD_WORLD[0]) < 1e-9 and abs(bullet_x(268.0) - X_SINGLE_BILL) < 1e-9
    assert abs(bullet_x(342.0) - BULLET_SPAWN_X) < 1e-9 and abs(bullet_x(636.0) - STACK_X0) < 1e-9
    assert abs(bullet_x(912.0) - BULLET_PEAK_X) < 1e-9 and abs(bullet_x(934.0) - BULLET_REST_X) < 1e-9
    assert hole_open_weight(147.0) == 0.0 and hole_open_weight(154.0) == 1.0 and hole_open_weight(240.0) == 1.0 and hole_open_weight(248.0) == 0.0
    assert abs(hole_open_weight(244.0) - 0.5) < 1e-9
    assert abs(EYE_GAP_MIN_M - 0.0105) < 1e-9 and NOSE_BELOW_STACK_M >= 0.037
    assert bullet_mushroom_scale(822.0) == (0.88, 1.24, 1.24) and bullet_mushroom_scale(924.0) == (0.76, 1.46, 1.46)
    assert abs(dome_bulge_m(912.0) - 0.0195) < 1e-9 and abs(dome_bulge_m(934.0) - 0.0108) < 1e-9 and dome_bulge_m(1170.0) == 0.0
    assert abs(bullet_tilt_rad(938.0)[0] - math.radians(9.5)) < 1e-9 and bullet_tilt_rad(1170.0) == (0.0, 0.0)
    max_rear_x = max(STACK_X1 + dome_bulge_m(fr) + stack_kick_x(fr) for fr in range(1, TOTAL_FRAMES + 1))
    assert CHAR_EYES_WORLD[0] - max_rear_x >= 0.010, f"eye gap {CHAR_EYES_WORLD[0] - max_rear_x:.4f}"
    assert cutaway_open_weight(622.0) == 0.0 and cutaway_open_weight(700.0) == 1.0 and cutaway_open_weight(975.0) == 0.0
    p1, pe = camera_pose(1.0), camera_pose(float(TOTAL_FRAMES))
    loop_err = max(math.dist(p1[0], pe[0]), math.dist(p1[1], pe[1]), abs(p1[2] - pe[2]), abs(p1[3] - pe[3]), abs(p1[4] - pe[4]), abs(p1[5] - pe[5]))
    assert loop_err == 0.0, f"loop_err={loop_err}"
    for fr in range(1, TOTAL_FRAMES + 1):
        loc, tgt, lens, fs, foc, roll = camera_pose(float(fr))
        assert all(math.isfinite(v) for v in (*loc, *tgt, lens, fs, foc, roll, bullet_x(fr), hole_open_weight(fr), dome_bulge_m(fr), stack_kick_x(fr)))
    print(f"[v35_contract PASS] TOTAL_FRAMES={TOTAL_FRAMES} ({DURATION_S:.2f}s), eye_gap_static={EYE_GAP_MIN_M*1000:.1f}mm, eye_gap_dyn={(CHAR_EYES_WORLD[0]-max_rear_x)*1000:.1f}mm, rw244={bullet_x(244.0):.4f}m, loop_err={loop_err:.1f}")
