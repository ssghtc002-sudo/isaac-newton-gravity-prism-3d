"""p28_contract.py — Pure-Python V7 SSOT for S3-28 `can-padlock-stop-bullet` (ZERO bpy, <= 330L)."""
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

EPISODE_SLUG = SLUG = "can-padlock-stop-bullet"
EPISODE_ID, AUDIO_VERSION = "S3-28", "v7"
FPS, TOTAL_FRAMES = 60, 1314
DURATION_S = TOTAL_FRAMES / float(FPS)  # 21.9000s exact (locked to voice_manifest.json)
RES_X, RES_Y = 1080, 1920
SENSOR_H_MM, SENSOR_W_MM = 36.0, 36.0 * (float(RES_X) / float(RES_Y))  # 20.25mm
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # 1319 > TOTAL_FRAMES (inclusive last-frame visibility safety!)

# World Coordinate System & Exact Collinear Act-1 Bore Axis (0.000mm ray error!)
Z_FLOOR, Z_BENCH, Z_LINE = 0.000, 0.880, 1.180
Y_MUZZLE, Y_GATE, Y_STOP = -1.250, 0.060, -0.0162
ACT1_MUZZLE_POS: Vec3 = (0.0, Y_MUZZLE, Z_LINE)
MUZZLE_POS: Vec3 = ACT1_MUZZLE_POS
ACT1_TARGET_POS: Vec3 = (0.0, 0.0, Z_LINE)
TARGET_POS: Vec3 = ACT1_TARGET_POS
ACT1_MUZZLE_DIR: Vec3 = (0.0, 1.0, 0.0)
GLOCK_AIM_DIR: Vec3 = ACT1_MUZZLE_DIR
HASP_PIVOT_WORLD: Vec3 = (0.0, 0.0, Z_LINE + 0.062)

BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451
BRASS_DIMS: Vec3 = (0.045, 0.022, 0.038)
BORON_DIMS: Vec3 = (0.065, 0.032, 0.056)
BRAND_TEXT = "GOYAL S MO"

ROOM_BOUNDS = (-2.60, 2.60, -2.80, 2.40, 0.00, 3.00)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = ROOM_BOUNDS
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.35, -2.55, 2.15, 0.15, 2.80

HERO_ROOT_POS: Vec3 = (-0.28, -0.62, 0.000)
HERO_YAW_RAD: float = math.radians(10.0)
HERO_EYES_WORLD: Vec3 = (-0.256, -0.758, 1.639)
HERO_CROWN_WORLD: Vec3 = (-0.273, -0.675, 1.775)
PADLOCK_HELD_POS: Vec3 = (-0.222, -0.928, 1.476)  # +7.4cm up: padlock & brass key cleanly clear of subtitles (NDC Y >= -0.35)!
PADLOCK_HELD_ROT_DEG: Vec3 = (4.0, -6.0, 12.0)

EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16,
    "shot1_hit": 112, "act1_hit": 112, "brass_lock_hit": 112,
    "brass_lock_split": 136, "latch_snap": 240,
    "rewind_start": 368, "rewind_end": 410, "steel_lock_clamp": 506,
    "shot2_fire": 538, "fire_2": 538, "brass_casing_2": 552, "bullet_cam_2": 556,
    "cutaway_start": 576, "shrapnel_spray": 756, "cutaway_end": 932,
    "bgm_silence_start": 1056, "bullet_stop": 1074, "bgm_resume": 1074,
    "key_unlock": 1146, "shackle_pop": 1172,
    "headshot_fire": 1242, "headshot_impact": 1246, "headshot_exit": 1250,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_WHIP_CHASE": (1, 106),
    "1B_BRASS_SPLIT_IMPACT": (107, 188),
    "2A_DOOR_SWING_OPEN": (189, 274),
    "2B_FLOOR_DEBRIS_LOWANGLE": (275, 367),
    "3A_REWIND_BANK": (368, 410),
    "3B_BORON_SWAP_LOCK": (411, 537),
    "4A_SHOT2_BULLET_CAM": (538, 575),
    "4B_CNC_CUTAWAY_PINS": (576, 744),
    "4C_PANCAKE_SHRAPNEL": (745, 932),
    "5_PANCAKE_DEAD_STOP": (933, 1116),
    "6A_HERO_SMUG_UNLOCK": (1117, 1241),
    "6B_V7_HEADHOLE_CLIMAX": (1242, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (106, 188, 274, 367, 410, 537, 575, 932, 1116, 1241)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 400, "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26,
    "ndc_y_center": -0.563, "max_end_s": 20.64,
}
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 660, 1170)
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES, cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
def _dist3(a: Vec3, b: Vec3) -> float: return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


# ── Ballistic, Gravity-Fall, Door-Swing & Multi-Axis Impact Recoil Kinematics ──

def bullet_pos_at(f: float) -> Vec3:
    ff = float(f)
    if ff <= 2.0: return (0.0, Y_MUZZLE - 0.012, Z_LINE)
    if ff <= 22.0: return (0.0, _lerp(Y_MUZZLE, Y_MUZZLE + 0.095, clamp01((ff - 2.0) / 20.0) ** 1.15), Z_LINE)
    if ff <= 112.0: return (0.0, _lerp(Y_MUZZLE + 0.095, -0.014, 1.0 - (1.0 - clamp01((ff - 22.0) / 90.0)) ** 1.15), Z_LINE)
    if ff <= 188.0:
        u1 = clamp01((ff - 112.0) / 76.0)
        return (0.0, _lerp(-0.014, 0.210, 0.65 * u1 + 0.35 * (u1 ** 0.85)), Z_LINE)
    if ff <= 367.0: return (0.0, 0.210, Z_LINE)
    if ff <= 410.0: return (0.0, _lerp(0.055, Y_MUZZLE, smoothstep(368.0, 410.0, ff)), Z_LINE)
    if ff < 538.0: return (0.0, Y_MUZZLE - 0.018, Z_LINE)
    if ff <= 555.0: return (0.0, _lerp(Y_MUZZLE, Y_MUZZLE + 0.085, clamp01((ff - 538.0) / 17.0) ** 1.10), Z_LINE)
    if ff <= 575.0: return (0.0, _lerp(Y_MUZZLE + 0.085, -0.096, clamp01((ff - 555.0) / 20.0) ** 0.92), Z_LINE)
    if ff <= 748.0:
        u2 = clamp01((ff - 576.0) / 172.0)
        return (0.0, _lerp(-0.048, Y_STOP - 0.5 * BULLET_LEN, 0.25 * u2 + 0.75 * smoothstep(0.0, 1.0, u2)), Z_LINE)
    if ff <= 932.0: return (0.0, Y_STOP - 0.5 * BULLET_LEN, Z_LINE)
    if ff <= 1072.0: return (0.0, _lerp(-0.044, Y_STOP - 0.5 * BULLET_LEN, smoothstep(933.0, 1072.0, ff)), Z_LINE)
    if ff <= 1116.0: return (0.0, Y_STOP - 0.5 * BULLET_LEN, Z_LINE)
    return (0.0, Y_MUZZLE - 0.025, Z_LINE)


def bullet_scale_at(f: float) -> float:
    return SBC.v38_bullet_hero_scale(float(f), ((2, 108), (538, 575)), hero_scale=1.38, ramp=6)


def bullet_vis_ranges() -> tuple[tuple[int, int], ...]:
    return ((2, 185), (368, 410), (538, 747), (933, 1071))


def brass_half_kinematics(side: float, f: float) -> tuple[Vec3, Vec3]:
    """Ballistic split + slow-mo tumble (f112..188) -> concrete floor settle (f189..367) -> reverse snap-back (f368..392)."""
    ff = float(f)
    if ff < 112.0 or ff >= 392.0: return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    dst_p = (side * 0.068, -0.092 if side < 0 else -0.078, -1.162)
    dst_r = (math.radians(82.0 if side < 0 else 86.0), math.radians(-side * 16.0), math.radians(side * 34.0))
    if ff >= 368.0:
        t_rw = clamp01((ff - 368.0) / 24.0)
        uz, uxy = (1.0 - t_rw) ** 4.4, (1.0 - t_rw) ** 1.75
        return ((dst_p[0] * uxy, dst_p[1] * uxy, dst_p[2] * uz), (dst_r[0] * uxy, dst_r[1] * uxy, dst_r[2] * uxy))
    if ff <= 188.0:
        u = clamp01((ff - 112.0) / 76.0)
        dx = side * (0.014 * smoothstep(0.0, 0.16, u) + 0.062 * (u ** 0.82))
        dz = 0.010 * math.sin(math.pi * min(1.0, u * 3.0)) - 0.340 * (u * u)
        return ((dx, -0.036 * (u ** 1.15), dz), (math.radians(52.0 * u), math.radians(-side * 96.0 * u), math.radians(side * 68.0 * u)))
    u_fall = clamp01((ff - 188.0) / 56.0)
    px = _lerp(side * 0.076, dst_p[0], smoothstep(0.0, 1.0, u_fall))
    py = _lerp(-0.036, dst_p[1], smoothstep(0.0, 1.0, u_fall))
    pz = _lerp(-0.340, dst_p[2], u_fall ** 1.35)
    if ff > 244.0:
        tb = (ff - 244.0) / 60.0
        pz = dst_p[2] + abs(math.sin(tb * 9.5 + (0.4 if side > 0 else 0.0))) * 0.028 * math.exp(-3.2 * tb)
        px += side * 0.009 * smoothstep(244.0, 316.0, ff)
    r_u = smoothstep(188.0, 290.0, ff)
    rock = math.radians(6.0 * math.sin((ff - 244.0) * 0.22) * math.exp(-max(0.0, ff - 244.0) * 0.045)) if ff > 244.0 else 0.0
    return ((px, py, pz), (_lerp(math.radians(52.0), dst_r[0], r_u) + rock, _lerp(math.radians(-side * 96.0), dst_r[1], r_u), _lerp(math.radians(side * 68.0), dst_r[2], r_u)))


def brass_shackle_kinematics(f: float) -> tuple[Vec3, Vec3]:
    """Severed U-shackle tips/tumbles out of staple starting f=120 -> clatters on floor -> reverses back f=368..392!"""
    ff = float(f)
    if ff < 112.0 or ff >= 392.0: return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    dst_p, dst_r = (-0.016, -0.142, -1.170), (math.radians(88.0), math.radians(6.0), math.radians(36.0))
    if ff >= 368.0:
        t_rw = clamp01((ff - 368.0) / 24.0)
        uz, uxy = (1.0 - t_rw) ** 4.4, (1.0 - t_rw) ** 1.65
        return ((dst_p[0] * uxy, dst_p[1] * uxy, dst_p[2] * uz), (dst_r[0] * uxy, dst_r[1] * uxy, dst_r[2] * uxy))
    if ff <= 120.0:
        u = smoothstep(112.0, 120.0, ff)
        return ((-0.004 * u, -0.014 * u, 0.015 * u), (math.radians(16.0 * u), math.radians(6.0 * u), math.radians(12.0 * u)))
    if ff <= 188.0:
        u = clamp01((ff - 120.0) / 68.0)
        return ((-0.004 - 0.046 * (u ** 0.90), -0.014 - 0.062 * (u ** 0.95), 0.015 - 0.285 * (u * u)),
                (math.radians(16.0 + 136.0 * u), math.radians(6.0 + 88.0 * u), math.radians(12.0 + 98.0 * u)))
    u_f = clamp01((ff - 188.0) / 60.0)
    px, py, pz = _lerp(-0.050, dst_p[0], smoothstep(0.0, 1.0, u_f)), _lerp(-0.076, dst_p[1], smoothstep(0.0, 1.0, u_f)), _lerp(-0.270, dst_p[2], u_f ** 1.32)
    if ff > 248.0:
        tb = (ff - 248.0) / 60.0
        pz = dst_p[2] + abs(math.sin(tb * 11.2)) * 0.024 * math.exp(-3.5 * tb)
    r_u = smoothstep(188.0, 295.0, ff)
    cl = math.radians(5.0 * math.sin((ff - 248.0) * 0.28) * math.exp(-max(0.0, ff - 248.0) * 0.05)) if ff > 248.0 else 0.0
    return ((px, py, pz), (_lerp(math.radians(152.0), dst_r[0], r_u) + cl, _lerp(math.radians(94.0), dst_r[1], r_u), _lerp(math.radians(110.0), dst_r[2], r_u)))


def door_open_deg_at(f: float) -> float:
    ff = float(f)
    if ff < 188.0 or ff >= 388.0: return 0.0
    if ff <= 274.0: return -17.0 * smoothstep(189.0, 266.0, ff)
    return -17.0 if ff < 368.0 else -17.0 * (1.0 - smoothstep(368.0, 388.0, ff))


def hasp_open_deg_at(f: float) -> float:
    ff = float(f)
    if ff < 188.0 or ff >= 388.0: return 0.0
    if ff <= 274.0: return -54.0 * smoothstep(189.0, 252.0, ff)
    return -54.0 if ff < 368.0 else -54.0 * (1.0 - smoothstep(368.0, 388.0, ff))


def chain_drop_deg_at(f: float, side: float = -1.0) -> float:
    ff = float(f)
    if 188.0 <= ff < 388.0:
        w = smoothstep(189.0, 250.0, ff) if ff <= 274.0 else (1.0 if ff < 368.0 else (1.0 - smoothstep(368.0, 388.0, ff)))
        sw = 7.2 * math.sin((ff - 195.0) * 0.16 + (0.55 if side > 0 else 0.0)) * math.exp(-max(0.0, ff - 216.0) * 0.024) * smoothstep(189.0, 204.0, ff) if ff <= 274.0 else 0.0
        return -side * (66.0 * w + sw)
    rat = 0.0
    for f0, amp in ((750.0, 4.2), (1072.0, 5.4)):
        if f0 <= ff <= f0 + 185.0:
            t = (ff - f0) / float(FPS)
            rat += -side * amp * math.exp(-1.4 * t) * math.sin(14.5 * t + (0.4 if side > 0 else 0.0))
    return rat


def boron_clamp_at(f: float) -> float: return smoothstep(422.0, 506.0, float(f))


def boron_recoil_angles_deg(f: float) -> Vec3:
    """Multi-axis damped heavy boron-steel padlock swing & clang recoil (rx, ry, rz) on BOTH impacts!"""
    ff, rx, ry, rz = float(f), 0.0, 0.0, 0.0
    for f0, amp in ((750.0, 11.2), (1072.0, 12.8)):
        if f0 <= ff <= f0 + 190.0:
            t = (ff - f0) / float(FPS)
            rx += -amp * math.exp(-1.18 * t) * math.sin(10.2 * t) - 1.8 * math.exp(-0.75 * t) * math.sin(16.8 * t)
            ry += 0.22 * amp * math.exp(-1.05 * t) * math.sin(7.6 * t + 0.4)
            rz += 0.34 * amp * math.exp(-1.12 * t) * math.sin(8.4 * t + 0.7)
    return (rx, ry, rz)


def boron_recoil_pitch_deg(f: float) -> float: return boron_recoil_angles_deg(f)[0]


def pancake_progress_at(f: float) -> float:
    ff = float(f)
    if 748.0 <= ff <= 932.0: return smoothstep(748.0, 758.0, ff)
    if 1072.0 <= ff <= 1116.0: return smoothstep(1072.0, 1080.0, ff)
    return 0.0


def is_hero_beat(f: int) -> bool: return int(f) >= 1117


# ── 9:16 Cinema Camera Choreography ───────────────────────────────────────────

_SHAKES: tuple[tuple[float, float], ...] = (
    (112.0, 0.0085), (136.0, 0.0065), (240.0, 0.0045), (506.0, 0.0065),
    (750.0, 0.0055), (1073.0, 0.0082), (1172.0, 0.0028), (1246.0, 0.0090),
)


def _with_shake(f: float, pose: tuple[Vec3, Vec3, float, float, float, float], handheld: bool = True) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt, lens, fstop, foc, roll = pose
    dl, dt = SBC.v38_damped_shakes(f, _SHAKES)
    hh_l, hh_r = SBC.loop_handheld_offset(f, TOTAL_FRAMES, lens, amp_m=0.0018, amp_deg=0.14, active=handheld)
    return ((loc[0] + dl[0] + hh_l[0], loc[1] + dl[1] + hh_l[1], loc[2] + dl[2] + hh_l[2]),
            (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2]), lens, fstop, max(0.05, foc), roll + hh_r)


def _arc_cam(u: float, loc0: Vec3, loc1: Vec3, tgt0: Vec3, tgt1: Vec3, lens0: float, lens1: float, fs0: float, fs1: float, orb: Vec3 = (0.0, 0.0, 0.0), roll: float = 0.0, foc_pt: Vec3 | None = None) -> tuple[Vec3, Vec3, float, float, float, float]:
    uu, s = clamp01(u), smoothstep(0.0, 1.0, clamp01(u))
    loc, tgt = _lv(loc0, loc1, s), _lv(tgt0, tgt1, s)
    if any(abs(v) > 1e-6 for v in orb):
        loc = SBC.v38_enhance_orbit_dolly(loc, tgt, uu, orbit_deg=orb[0], dolly_m=orb[1], arc_z=orb[2])
    return (loc, tgt, _lerp(lens0, lens1, s), _lerp(fs0, fs1, s), max(0.05, _dist3(loc, foc_pt or tgt)), roll)


def camera_pose_at(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    ff = float(f)
    if ff <= 106.0:
        return SBC.v38_shot1_cam_blend(ff, (0.74, -1.64, 1.20), (0.0, -1.32, 1.16), 56.0, 4.5, bullet_pos_at, 106, f_fire=2, f_whip0=12, f_whip1=22, travel_dir=(0.0, 1.0, 0.0), side_sign=1.0, lens_bc=31.0, fstop_bc=5.6)
    if ff <= 188.0:
        return _with_shake(ff, _arc_cam((ff - 107.0) / 81.0, (0.24, -0.34, 1.21), (0.20, -0.40, 1.16), (0.0, 0.0, 1.192), (-0.01, -0.02, 1.14), 38.0, 35.0, 4.2, 4.5, orb=(10.0, 0.025, 0.008)))
    if ff <= 274.0:
        return _with_shake(ff, _arc_cam((ff - 189.0) / 85.0, (0.46, -0.84, 1.24), (0.30, -0.92, 1.20), (0.04, 0.04, 1.18), (0.05, 0.06, 1.16), 30.0, 32.0, 4.5, 4.2, orb=(10.0, 0.035, 0.010)))
    if ff <= 367.0:
        u2b = clamp01((ff - 275.0) / 92.0)
        s2b = 0.45 * u2b + 0.55 * smoothstep(0.0, 1.0, u2b)
        loc_b, tgt_b = _lv((0.34, -0.62, 0.240), (0.10, -0.50, 0.178), s2b), _lv((0.00, -0.095, 0.018), (-0.004, -0.104, 0.014), s2b)
        return _with_shake(ff, (loc_b, tgt_b, _lerp(30.0, 33.2, s2b), 4.2, max(0.08, _dist3(loc_b, tgt_b)), 0.0))
    if ff <= 410.0:
        u, bp = (ff - 368.0) / 42.0, bullet_pos_at(ff)
        loc = (bp[0] + 0.16 - 0.24 * (u * u), bp[1] - 0.28, Z_LINE + 0.065)
        return (loc, (bp[0], bp[1] + 0.01, Z_LINE), _lerp(44.0, 40.0, u), 4.8, max(0.16, _dist3(loc, bp)), SBC.v38_rewind_bank_deg(ff, 368, 410, peak_deg=-4.5))
    if ff <= 537.0:
        return _with_shake(ff, _arc_cam((ff - 411.0) / 126.0, (0.26, -0.32, 1.23), (0.19, -0.25, 1.21), (0.0, 0.0, 1.198), (0.0, 0.0, 1.196), 41.0, 45.0, 4.2, 4.0, orb=(-10.0, 0.045, 0.010)))
    if ff <= 575.0:
        return SBC.v38_shot2_cam_blend(ff, (0.74, -1.64, 1.20), (0.0, -1.32, 1.16), 56.0, 4.5, bullet_pos_at, f_fire=538, f_whip_delay=7, whip_frames=10, travel_dir=(0.0, 1.0, 0.0), side_sign=1.0, lens_bc=31.0, fstop_bc=5.6, target_pos=ACT1_TARGET_POS)
    if ff <= 932.0:
        loc_c, tgt_c, ln_c, fs_c, foc_c, rl_c = _arc_cam((ff - 576.0) / 356.0, (0.285, -0.098, 1.214), (0.238, -0.106, 1.198), (0.0, -0.008, 1.196), (0.0, -0.012, 1.196), 38.0, 42.0, 14.0, 14.0, orb=(-18.0, 0.024, 0.010))
        if ff > 780.0:
            up = clamp01((ff - 780.0) / 152.0); wp = 0.38 * up + 0.62 * smoothstep(0.0, 1.0, up)
            d_c = max(1e-5, _dist3(loc_c, tgt_c))
            loc_c = tuple(loc_c[i] + ((tgt_c[i] - loc_c[i]) / d_c) * (0.017 * wp) for i in range(3))
            tgt_c = (tgt_c[0] - 0.003 * wp, tgt_c[1] - 0.004 * wp, tgt_c[2] - 0.0055 * wp)
            ln_c += 2.6 * wp; foc_c = max(0.05, _dist3(loc_c, tgt_c))
        return _with_shake(ff, (loc_c, tgt_c, ln_c, fs_c, foc_c, rl_c), handheld=False)
    if ff <= 1116.0:
        return _with_shake(ff, _arc_cam((ff - 933.0) / 183.0, (0.26, -0.33, 1.230), (0.185, -0.265, 1.208), (0.0, -0.008, 1.198), (0.0, -0.012, 1.196), 39.0, 43.0, 4.8, 5.2, orb=(-16.0, 0.032, 0.012)))
    if ff <= 1241.0:
        # Tight MCU with f/4.5 & closer lock-to-eyes rack focus so turning brass key, padlock & eyes stay crisp simultaneously!
        foc_w = _lv(PADLOCK_HELD_POS, HERO_EYES_WORLD, _lerp(0.50, 0.68, smoothstep(1152.0, 1180.0, ff)))
        return _with_shake(ff, _arc_cam((ff - 1117.0) / 124.0, (-0.12, -1.78, 1.53), (-0.13, -1.72, 1.54), (-0.25, -0.78, 1.485), (-0.25, -0.78, 1.490), 49.0, 51.0, 4.5, 4.5, orb=(3.0, 0.014, 0.005), foc_pt=foc_w))
    return _with_shake(ff, _arc_cam((ff - 1242.0) / float(max(1, TOTAL_FRAMES - 1242)), (-0.09, -1.94, 1.58), (-0.10, -1.88, 1.58), (-0.25, -0.76, 1.54), (-0.25, -0.76, 1.54), 36.0, 38.0, 4.2, 4.2, foc_pt=HERO_EYES_WORLD))


camera_pose_tuple = camera_pose_at


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    ff = float(f)
    if ff <= 12.0 or (538.0 <= ff <= 545.0): return ((-0.024, -1.41, 1.115), (0.024, -1.245, 1.205))
    if ff <= 106.0 or (368.0 <= ff <= 410.0) or (545.0 < ff <= 575.0):
        bx, by, bz = bullet_pos_at(ff)
        return ((bx - 0.010, by - 0.014, bz - 0.010), (bx + 0.010, by + 0.014, bz + 0.010))
    if ff <= 188.0:
        u = smoothstep(125.0, 188.0, ff)
        return ((-0.036, -0.024 - 0.020 * u, 1.158 - 0.085 * u), (0.036, 0.018, 1.246))
    if ff <= 274.0: return ((-0.100, -0.035, 1.070), (0.180, 0.120, 1.300))
    if ff <= 367.0: return ((-0.080, -0.155, 0.002), (0.080, -0.055, 0.044))
    if ff <= 537.0 or (933.0 <= ff <= 1116.0): return ((-0.034, -0.022, 1.152), (0.034, 0.018, 1.254))
    if ff <= 932.0: return ((-0.032, -0.030, 1.152), (0.008, 0.018, 1.248))
    if ff <= 1241.0: return ((-0.34, -0.84, 1.37), (-0.16, -0.66, 1.74))
    return ((-0.39, -0.97, 1.35), (-0.12, -0.64, 1.77))
