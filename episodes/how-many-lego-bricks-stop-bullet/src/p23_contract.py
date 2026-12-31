"""p23_contract.py — Pure-Python V7 SSOT for S3-23 `how-many-lego-bricks-stop-bullet` (ZERO bpy; <= 300L)."""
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

SLUG = EPISODE_SLUG = "how-many-lego-bricks-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1296, 21.60, 1080, 1920
AUDIO_VERSION = "v7"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # Strictly > TOTAL_FRAMES (zero inclusive last-frame pop!)

# Exact Collinear Ballistic Axis (<= 0.1 mm ray error) & GOYAL S MO ZEV/TTI Glock 9mm
Z_BENCH, Z_LINE = 0.880, 1.125
Y_MUZZLE, Y_GUN_REAR, Y_BULLET_CHAMBER = -1.250, -1.433, -1.275
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)
GLOCK_ROOT_ROT_Z_DEG = 90.0
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451
BRAND_TEXT, BRAND_HALF_Y = "GOYAL S MO", 0.030
BRAND_POS: Vec3 = (0.0093, Y_MUZZLE - 0.071, Z_LINE - 0.0005)
ACT1_MUZZLE_POS = MUZZLE_POS = (0.0, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS = TARGET_POS = (0.0, -0.008, Z_LINE)
ACT1_MUZZLE_DIR = GLOCK_AIM_DIR = (0.0, 1.0, 0.0)

# Real-Scale 1:1 LEGO Part 3001 (31.8 x 15.8 x 9.6 mm; 8.0 mm stud pitch) & Wall Coordinates
STUD_PITCH, BRICK_L, BRICK_W, BRICK_H = 0.0080, 0.0318, 0.0158, 0.0096
STUD_RAD, STUD_H, WALL_THICK, TOP_THICK = 0.0024, 0.0017, 0.0015, 0.0010
TUBE_ORAD, TUBE_IRAD, TUBE_H = 0.003255, 0.00240, 0.0086
WALL_COLS_STUDS, WALL_ROWS_COURSES = 10, 16  # 80.0 mm wide x 153.6 mm tall
WALL_W, WALL_H = WALL_COLS_STUDS * STUD_PITCH, WALL_ROWS_COURSES * BRICK_H
WALL_HALF_X, WALL_HALF_Z = 0.5 * WALL_W, 0.5 * WALL_H
Z_WALL_CENTER, Z_WALL_BASE, Z_WALL_TOP = Z_LINE, Z_LINE - WALL_HALF_Z, Z_LINE + WALL_HALF_Z

THIN_STUDS, THICK_STUDS, N_TIERS = 2, 14, 7  # 2-stud thin wall vs 14-stud (7 x 2-stud) solid wall
Y_SINGLE_FRONT, Y_SINGLE_BACK, Y_SHOT1_END = -0.008, 0.008, 0.340
Y_WALL_FRONT, Y_WALL_BACK = -0.056, 0.056  # Exact 14 studs x 8.0 mm = 112.0 mm!
Y_STUD14_FRONT = Y_WALL_BACK - STUD_PITCH  # +0.048 m (Stud #14 spans +0.048..+0.056 m)
Y_BULLET_STOP = 0.0445  # Center Y; nose stops at +0.05225 m dead inside Stud #14!

# Deep Glossy Primary LEGO ABS Linear Albedos (zero Easter-pastel wash under AgX!)
LEGO_PALETTE: dict[str, Vec3] = {
    "red": (0.22, 0.004, 0.004), "yellow": (0.40, 0.20, 0.003), "blue": (0.003, 0.022, 0.20),
    "green": (0.004, 0.11, 0.010), "white": (0.36, 0.36, 0.34),
}
LEGO_COLOR_ORDER: tuple[str, ...] = ("red", "yellow", "blue", "green", "white")

# Sunlit Toy/Maker Workshop Bounds & Hero Actor (lamp grounded on bench rear-right corner; hero behind cameras when offstage!)
LAMP_POS: Vec3 = (0.74, 0.20, Z_BENCH)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.60, 2.20, 0.00, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.35, 2.00, 0.45, 2.55
HERO_ROOT_POS: Vec3 = (-0.28, 0.56, 0.022)  # Feet flush Z=0.000 behind oak bench (Y=+0.34)
HERO_OFFSTAGE_POS: Vec3 = (1.85, -2.05, 0.022)  # Strictly behind all Act 1-4 ballistic/blast/cutaway cameras!
HERO_YAW_DEG = 10.0
HERO_EYES_WORLD: Vec3 = (-0.257, 0.432, 1.664)
HERO_HEAD_CENTER: Vec3 = (-0.272, 0.515, 1.680)
HERO_CROWN_Z, HERO_CROWN_WORLD = 1.815, (-0.272, 0.515, 1.815)
HERO_BRICK_POS: Vec3 = (-0.140, 0.117, 1.502)  # Probe-verified thumb+index pinch ABOVE knuckles!

# Exact VO-Locked Event Timeline (matches audio/output/voice_manifest.json & audio/gen_sfx.py)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16, "bullet_cam_1": 22,
    "thin_wall_hit": 124, "shot1_hit": 124, "thin_wall_exit": 144, "shrapnel_peak": 264,
    "rewind_start": 384, "rewind_end": 434, "stack_start": 440, "stack_lock": 540,
    "shot2_fire": 554, "fire_2": 554, "brass_casing_2": 568, "bullet_cam_2": 572,
    "teardown_start": 598, "walls_crush_peak": 690, "melt_grip_peak": 828, "teardown_end": 934,
    "bgm_silence_start": 1064, "bullet_stop": 1076, "bgm_resume": 1082,  # exact 18f = 300ms silence
    "hero_relief": 1136, "headshot_fire": 1223, "headshot_impact": 1227, "headshot_exit": 1231,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_BULLET_CAM": (1, 66), "1B_THIN_WALL_STAKES": (67, 114),
    "1C_THIN_WALL_BLAST": (115, 224), "2_RAINBOW_SHRAPNEL": (225, 382),
    "3A_BANKED_REWIND": (383, 438), "3B_SOLID_WALL_14STUD": (439, 550),
    "4A_SHOT2_BULLET_CAM": (551, 597), "4B_CUTAWAY_CRUSH": (598, 790),
    "4C_CUTAWAY_REAR34": (791, 1044), "5_STUD14_DEAD_STOP": (1045, 1134),
    "6A_HERO_BRICK_REVEAL": (1135, 1222), "6B_SHOCK_HEADSHOT": (1223, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HERO_WINDOWS: tuple[tuple[int, int], ...] = ((67, 114), (439, 550), (1135, 1222), (1223, TOTAL_FRAMES))
HERO_ONSTAGE_WINDOWS: tuple[tuple[int, int], ...] = ((67, 114), (383, 550), (1135, TOTAL_FRAMES))
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (66, 114, 224, 382, 438, 550, 597, 790, 1044, 1134, 1222)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 400,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.583, "max_end_s": 20.36,
}
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (150, 660, 1185)  # Verified active VO lines in subtitles.ass
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES, cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def is_hero_beat(f: int) -> bool: return any(a <= int(f) <= b for a, b in HERO_WINDOWS)
def is_cutaway_frame(f: float) -> bool: return float(BEATS["4B_CUTAWAY_CRUSH"][0]) <= float(f) <= float(BEATS["5_STUD14_DEAD_STOP"][1])


def stack_tier_progress(tier_idx: int, f: float) -> float:
    """7 interlocking 2-stud depth tiers click down front-to-back across stack_start=440..stack_lock=540."""
    t0 = float(EV["stack_start"]) + float(max(0, min(N_TIERS - 1, int(tier_idx)))) * 12.0
    return smoothstep(t0, t0 + 26.0, float(f))


def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm locked-breech blowback: coaxial f_fire..f_fire+2, full slide peak f_fire+5."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 7.0, 26.0), (float(EV["shot2_fire"]), float(EV["shot2_fire"]) + 5.0, float(EV["shot2_fire"]) + 24.0)):
        if f0 <= ff < fe:
            if ff <= f0 + 2.0: return -0.004 * clamp01((ff - f0) / 2.0)
            return -0.004 - 0.032 * smoothstep(f0 + 2.0, fp, ff) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


def thin_wall_sim_time(f: float) -> float:
    """Unified bullet-time clock for thin-wall explosion, live Beat-2 rubble bounce & seamless rewind (f124..406)."""
    ff, f_hit = float(f), float(EV["thin_wall_hit"])
    if ff <= f_hit or ff >= 406.0:
        return 0.0
    def _fwd(x: float) -> float:
        dx = max(0.0, x - f_hit)
        if dx <= 24.0: return dx * 0.0044  # Crisp initial burst (0..0.1056s across f124..148)
        if dx <= 100.0: return 0.1056 + (dx - 24.0) * 0.0020  # Slow-mo shower & collapse (..0.2576s @ f224)
        return 0.2576 + (dx - 100.0) * 0.00145  # Continuous live slow-mo tumble & bench bounce (..0.4882s @ f383)
    if ff <= 383.0:
        return _fwd(ff)
    return _fwd(383.0) * (1.0 - smoothstep(384.0, 406.0, ff))


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, -1.070), (8.0, 66.0, -1.070, -0.580), (66.0, 114.0, -0.580, -0.100),
    (114.0, 124.0, -0.100, Y_SINGLE_FRONT - 0.5 * BULLET_LEN),
    (124.0, 144.0, Y_SINGLE_FRONT - 0.5 * BULLET_LEN, Y_SINGLE_BACK + 0.5 * BULLET_LEN),
    (144.0, 224.0, Y_SINGLE_BACK + 0.5 * BULLET_LEN, Y_SHOT1_END),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (384.0, 396.0, Y_SHOT1_END, Y_SINGLE_BACK), (396.0, 406.0, Y_SINGLE_BACK, Y_SINGLE_FRONT),
    (406.0, 422.0, Y_SINGLE_FRONT, -0.620), (422.0, 434.0, -0.620, Y_MUZZLE),
)
_S2_ENTRY_Y = Y_WALL_FRONT - 0.5 * BULLET_LEN  # -0.06375 m (nose kisses Stud #1 at f=598)
_S2_PRE_CUT_Y = -0.165  # 10.9 cm in front of Stud #1 on f=597 (hero bullet stays large & crisp before f=598 cut!)


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0: return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1: return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff < 384.0: return Y_SHOT1_END
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1: return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 438.0: return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(434.0, 438.0, ff))
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["teardown_start"]), float(EV["bullet_stop"])
    if ff < f_s2: return Y_BULLET_CHAMBER
    if ff < f_ent: return _lerp(Y_MUZZLE, _S2_PRE_CUT_Y, clamp01((ff - f_s2) / max(1.0, (f_ent - 1.0) - f_s2)))
    if ff <= f_stp:
        u = clamp01((ff - f_ent) / (f_stp - f_ent))
        return _S2_ENTRY_Y + (Y_BULLET_STOP - _S2_ENTRY_Y) * (1.0 - (1.0 - u) ** 1.95)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3: return (0.0, _bullet_y_at(f), Z_LINE)
act1_bullet_pos_at = bullet_pos_at


def bullet_hero_scale_at(f: float) -> float:
    """Full 1.38x iconic open-air Hero Bullet-Cam (held cleanly through f66 & f597 cuts) & true 1.00x in CNC cutaway."""
    ff = float(f)
    if 8.0 <= ff <= 66.0: return _lerp(1.0, 1.38, smoothstep(8.0, 15.0, ff))
    if 384.0 <= ff <= 436.0: return SBC.v38_bullet_hero_scale(ff, [(384, 436)], hero_scale=1.38)
    if 554.0 <= ff <= 597.0: return _lerp(1.0, 1.38, smoothstep(556.0, 563.0, ff))
    return 1.0


def bullet_mushroom_at(f: float) -> float:
    """Progressive copper ogive blunting (`0.0 -> 0.58`) through 14 studs of dense ABS plastic."""
    ff, f0, f1 = float(f), float(EV["teardown_start"]), float(EV["bullet_stop"])
    if ff < f0: return 0.0
    u = clamp01((ff - f0) / max(1.0, f1 - f0))
    return 0.58 * clamp01(0.65 * (u ** 0.60) + 0.35 * smoothstep(f0, f1, ff))


def melt_glow_at(f: float) -> float:
    """Subtle hot-ember ABS friction glow inside scorched rim (`0 -> 2.1` at f828, cooling to `0.16` by f1134)."""
    ff = float(f)
    if ff < 650.0 or ff > 1134.0: return 0.0
    if ff <= 828.0: return 2.1 * smoothstep(650.0, 828.0, ff)
    if ff <= 1076.0: return _lerp(2.1, 0.55, smoothstep(828.0, 1076.0, ff))
    return _lerp(0.55, 0.16, smoothstep(1076.0, 1134.0, ff))


_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (float(EV["thin_wall_hit"]), 0.0046), (float(EV["walls_crush_peak"]), 0.0028),
    (float(EV["bullet_stop"]), 0.0042), (float(EV["headshot_impact"]), 0.0055),
)


def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0, orb: tuple[float, float, float] | None = None,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    if orb is not None: loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orb[0], dolly_m=orb[1], arc_z=orb[2])
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def _with_shakes(ff: float, pose: tuple[Vec3, Vec3, float, float, float, float]) -> tuple[Vec3, Vec3, float, float, float, float]:
    dl, dt = SBC.v38_damped_shakes(ff, _SHAKE_EVENTS)
    if dl == (0.0, 0.0, 0.0) and dt == (0.0, 0.0, 0.0): return pose
    loc, tgt, ln, fs, foc, roll = pose
    return ((loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2]), (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2]), ln, fs, foc, roll)


def _glock_and_bc_shot(
    ff: float, b0: float, fs: float, fw0: float, fw1: float, target_pos: Vec3,
    *, side_off: float = 0.041, back_off: float = 0.146, lens_bc: float = 31.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Protected f1..6 / f551..560 Glock+Rest framing -> crisp 7f whip -> 15.5 deg golden-ribbed Rear-3/4 Bullet-Cam."""
    f_on = 1.0 if fs <= 2.0 else fs
    dt_k = max(0.0, ff - f_on)
    k1 = math.exp(-dt_k * 0.48) * math.sin(dt_k * 2.4) if f_on <= ff <= fw0 + 2.0 else 0.0
    ug = clamp01((ff - b0) / max(1.0, fw0 - b0))
    gl: Vec3 = (0.95 - 0.016 * ug, -1.512 + 0.012 * ug, 1.0332 + 0.004 * k1)
    gt: Vec3 = (0.0, -1.342, 1.0172 + 0.0025 * k1)
    gf = math.dist(gl, gt)
    if ff <= fw0:
        return (gl, gt, 40.0, 8.0, max(0.05, gf), -1.6 * k1)
    bp = bullet_pos_at(ff)
    bl, bt = SBC._bullet_cam_frame(bp, (0.0, 1.0, 0.0), 1.0, side_off=side_off, back_off=back_off, up_off=0.016, lead_off=0.140, lens_bc=lens_bc, tgt_z=-0.004, target_pos=target_pos)
    bfoc = math.dist(bl, bp)
    if ff >= fw1:
        return (bl, bt, lens_bc, 6.3, max(0.03, bfoc), 0.0)
    w, wt = smoothstep(fw0, fw1, ff), smoothstep(fw0, fw0 + 0.56 * (fw1 - fw0), ff)
    return (_lv(gl, bl, w), _lv(gt, bt, wt), _lerp(40.0, lens_bc, w), _lerp(8.0, 6.3, w), max(0.03, _lerp(gf, bfoc, wt)), -2.6 * math.sin(math.pi * w) - 0.8 * k1)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """12-beat V7 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff, by = max(1.0, min(float(TOTAL_FRAMES), float(f))), _bullet_y_at(f)
    if ff <= 66.0:  # 1A: Protected f1..8 Glock+fireball -> 7f whip -> 15.5 deg golden-ribbed Hero Bullet-Cam (f15..66)
        return _glock_and_bc_shot(ff, 1.0, 2.0, 8.0, 15.0, (0.0, Y_SINGLE_FRONT, Z_LINE))
    if ff <= 114.0:  # 1B: Front-3/4 stakes: thin 2-stud rainbow LEGO wall + tousled_blonde hero behind bench
        return _lin_cam((ff - 67.0) / 47.0, (0.76, -1.28, 1.44), (0.70, -1.20, 1.43), (-0.11, 0.16, 1.38), (-0.10, 0.16, 1.38), 27.5, 29.5, 6.3, 6.3, (0.0, 0.12, 1.36), orb=(7.0, 0.14, 0.018))
    if ff <= 224.0:  # 1C: Clean side-front macro (ZERO cropped hero!) framing shattering wall, collapse & shards
        return _with_shakes(ff, _lin_cam((ff - 115.0) / 109.0, (0.52, -0.14, 1.225), (0.50, -0.02, 1.190), (0.0, 0.025, 1.115), (0.0, 0.045, 1.095), 37.5, 35.5, 9.0, 9.0, (0.0, 0.02, Z_LINE), orb=(9.5, 0.07, 0.015)))
    if ff <= 382.0:  # 2: Bold >55 deg elevated rear-3/4 angle cut (ZERO teleport!) over live tumbling/bouncing rainbow rubble
        return _lin_cam((ff - 225.0) / 157.0, (0.34, 0.48, 1.380), (0.52, 0.28, 1.245), (0.0, 0.065, 1.055), (0.0, 0.030, 1.045), 30.0, 33.5, 11.0, 11.0, (0.0, 0.05, 1.04), orb=(-10.0, 0.06, 0.016))
    if ff <= 438.0:  # 3A: Clean wide -4.5 deg banked rewind framing LEGO wall + hero upper torso/head -> Glock+Rest
        su_pull = smoothstep(383.0, 436.0, ff)
        t_blend, t_end = smoothstep(392.0, 424.0, ff), smoothstep(418.0, 438.0, ff)
        loc = _lv((0.68, -0.94, 1.38), (0.72, -1.76, 1.142), su_pull)
        tgt = _lv(_lv((-0.07, 0.14, 1.32), (0.0, max(-1.355, by), Z_LINE - 0.008), t_blend), (0.0, -1.355, 1.075), t_end)
        return (loc, tgt, _lerp(30.0, 40.0, su_pull), 11.0, math.dist(loc, tgt), SBC.v38_rewind_bank_deg(ff, 383, 438, peak_deg=-4.5))
    if ff <= 550.0:  # 3B: Front-3/4 sweep as 14-stud solid interlocking LEGO wall clicks together on clamp
        return _lin_cam((ff - 439.0) / 111.0, (0.78, -1.24, 1.46), (0.72, -1.14, 1.45), (-0.10, 0.14, 1.38), (-0.09, 0.14, 1.38), 27.5, 30.0, 7.1, 7.1, (0.0, 0.04, 1.32), orb=(7.5, 0.14, 0.020))
    if ff <= 597.0:  # 4A: Shot-2 lit f551..560 Glock -> 7f whip -> 15.5 deg golden-ribbed Bullet-Cam right into f598 cut!
        return _glock_and_bc_shot(ff, 551.0, float(EV["shot2_fire"]), 560.0, 567.0, (0.0, Y_WALL_FRONT, Z_LINE), side_off=0.041, back_off=0.144)
    if ff <= 790.0:  # 4B: Front-right 3/4 CNC hollow-brick cutaway (crushing coupling tubes, ZERO tan bar!)
        return _with_shakes(ff, _lin_cam((ff - 598.0) / 192.0, (0.58, -0.26, 1.185), (0.50, -0.15, 1.162), (0.0, -0.008, 1.115), (0.0, 0.008, 1.114), 42.0, 46.0, 14.0, 14.0, (0.0, by, Z_LINE), orb=(5.0, 0.05, 0.012)))
    if ff <= 1044.0:  # 4C: Bold >37 deg cut -> smooth forward rear-right 3/4 cutaway glide (ZERO punch-in/out or orbit reverse!)
        return _lin_cam((ff - 791.0) / 253.0, (0.48, 0.16, 1.175), (0.40, 0.22, 1.158), (0.0, 0.008, 1.115), (0.0, 0.028, 1.116), 45.0, 50.0, 14.0, 14.0, (0.0, by, Z_LINE), orb=(6.0, 0.05, 0.012))
    if ff <= 1134.0:  # 5: Bold >48 deg cut -> dedicated tight low-3/4 MACRO PUSH-IN on mushroomed copper bullet stop @ Stud #14!
        return _with_shakes(ff, _lin_cam((ff - 1045.0) / 89.0, (0.255, -0.060, 1.096), (0.215, -0.028, 1.106), (0.0, 0.030, 1.116), (0.0, 0.038, 1.118), 50.0, 55.5, 14.0, 16.0, (0.0, Y_BULLET_STOP, Z_LINE), orb=(4.0, 0.02, 0.005)))
    if ff <= 1222.0:  # 6A: Tighter 85mm hero portrait (crown NDC Y ~ +0.72!) showcasing bigger red 2x4 brick cleanly above subtitles
        return _lin_cam((ff - 1135.0) / 87.0, (-0.02, -1.50, 1.570), (-0.04, -1.46, 1.570), (-0.24, 0.38, 1.525), (-0.24, 0.38, 1.530), 83.5, 85.0, 3.2, 3.2, HERO_EYES_WORLD, orb=(1.6, 0.008, 0.004))
    return _with_shakes(ff, _lin_cam((ff - 1223.0) / 73.0, (0.22, -0.70, 1.57), (0.20, -0.68, 1.57), (-0.21, 0.38, 1.615), (-0.21, 0.38, 1.615), 35.5, 36.0, 4.5, 4.5, HERO_EYES_WORLD, orb=(2.0, 0.012, 0.005)))


camera_pose = camera_pose_tuple


def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff, by = float(f), _bullet_y_at(f)
    if ff <= 66.0:
        if ff <= 8.0: return ((-0.015, Y_GUN_REAR, Z_LINE - 0.120), (0.015, Y_MUZZLE + 0.015, Z_LINE + 0.020))
        return ((-BULLET_RAD, by - 0.5 * BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by + 0.5 * BULLET_LEN, Z_LINE + BULLET_RAD))
    if ff <= 114.0: return ((-WALL_HALF_X, Y_SINGLE_FRONT, Z_WALL_BASE), (WALL_HALF_X, Y_SINGLE_BACK, Z_WALL_TOP))
    if ff <= 382.0: return ((-WALL_HALF_X - 0.01, Y_SINGLE_FRONT - 0.01, Z_WALL_BASE), (WALL_HALF_X + 0.01, Y_SINGLE_BACK + 0.05, Z_WALL_TOP))
    if ff <= 438.0: return ((-0.032, by - 0.032, Z_LINE - 0.032), (0.032, by + 0.032, Z_LINE + 0.032))
    if ff <= 550.0: return ((-WALL_HALF_X - 0.01, Y_WALL_FRONT, Z_WALL_BASE), (WALL_HALF_X + 0.01, Y_WALL_BACK, Z_WALL_TOP))
    if ff <= 597.0:
        if ff <= 560.0: return ((-0.015, Y_GUN_REAR, Z_LINE - 0.120), (0.015, max(Y_MUZZLE, by), Z_LINE + 0.020))
        return ((-BULLET_RAD, by - 0.5 * BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by + 0.5 * BULLET_LEN, Z_LINE + BULLET_RAD))
    if ff <= 1044.0: return ((-WALL_HALF_X, Y_WALL_FRONT, Z_WALL_BASE), (0.004, Y_WALL_BACK, Z_WALL_TOP))
    if ff <= 1134.0: return ((-0.012, Y_STUD14_FRONT - 0.020, Z_LINE - 0.034), (0.006, Y_WALL_BACK + 0.004, Z_LINE + 0.034))
    if ff <= 1222.0: return ((-0.34, 0.11, 1.48), (-0.12, 0.55, HERO_CROWN_Z))
    return ((-0.34, 0.11, 1.48), (-0.12, 0.55, HERO_CROWN_Z))


if __name__ == "__main__":
    assert SLUG == "how-many-lego-bricks-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1296
    assert EV["headshot_fire"] == 1223 and EV["bgm_silence_start"] == 1064 and EV["bgm_resume"] == 1082
    assert STACK_DROP_FRAME == TOTAL_FRAMES + 5 and Y_STUD14_FRONT < Y_BULLET_STOP + 0.5 * BULLET_LEN < Y_WALL_BACK
    print(f"[p23_contract V7 OK] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | qa={len(QA_HERO_FRAMES)} | sub={SUBTITLE_QA_FRAMES}")
