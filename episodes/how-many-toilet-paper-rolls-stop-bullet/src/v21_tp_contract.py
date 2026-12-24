"""v21_tp_contract.py — Pure-Python SSOT for S3-11 V21 Bathroom Comedy Master (ZERO bpy, <= 350 lines)."""
from __future__ import annotations
import math
from typing import Any
Vec3 = tuple[float, float, float]
EPISODE_SLUG = "how-many-toilet-paper-rolls-stop-bullet"
AUDIO_VERSION = STYLE_MODE = "v21_bathroom_master"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1440, 24.00, 1080, 1920
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

ASSET_IDS: dict[str, str] = {
    "hdri_bath": "hospital_room_2", "hdri_studio": "studio_small_09", "pbr_tile": "Tiles074", "pbr_floor": "Tiles081",
    "pbr_wood": "Wood051", "pbr_porcelain": "Porcelain002", "pbr_chrome": "Metal049A", "pbr_gunmetal": "Metal009",
    "pbr_copper": "Metal048B", "pbr_paper": "Paper005", "pbr_cardboard": "Cardboard004",
    "hero_char_blend": "goyal_hero_master.blend", "deagle_blend": "desert_eagle.blend", "bullet_glb": "bullet_50ae_jhp.glb",
}

# Continuous Modern Bathroom World (bullet travels +X at Y=0.0, Z=0.0)
Y_AXIS, Z_AXIS, BATH_FLOOR_Z, BATH_CEIL_Z = 0.0, 0.0, -1.250, 1.350
BATH_BACK_WALL_X, BATH_DOOR_WALL_X, BATH_SIDE_WALL_Y, BATH_CAM_WALL_Y = 0.920, -1.320, 0.580, -2.600
DOOR_OPEN_Y0, DOOR_OPEN_Y1 = -0.120, 0.250

# Doorway .50 AE Desert Eagle (11cm clean air gap before X=-1.320) + in-world GOYAL S MO stencil
X_MUZZLE = GUN_MUZZLE_X = PISTOL_MUZZLE_X = -1.430
GUN_X0, GUN_X1, BULLET_SPAWN_X = -1.700, -1.430, -1.438
GUN_POS, GUN_PIVOT_WORLD = (-1.565, 0.0, 0.0), (-1.570, 0.0, -0.056)
GUN_VIS_WINDOWS: tuple[tuple[int, int], ...] = ((1, 52), (416, 442), (603, 650))
BRAND_TEXT, BRAND_POS, BRAND_PLATE_HALF_X, BRAND_PLATE_HALF_Z = "GOYAL S MO", (-1.525, -0.018, 0.004), 0.032, 0.005

# Seated MPFB2 hero (`goyal_hero_master.blend`), porcelain toilet, wall holder & BULK 1-PLY box (>=12cm clear of shin)
CHAR_POS, CHAR_YAW_RAD, CHAR_PELVIS_Z, CHAR_FOREHEAD_SKIN_X, CHAR_CROWN_Z = (0.466, 0.0, -1.671), -1.57079632679, -0.780, 0.3106, 0.105
CHAR_FOREHEAD_WORLD, CHAR_SKULL_EXIT_WORLD = (0.3205, 0.0, 0.0), (0.514, 0.0, 0.0)
CHAR_EYES_WORLD, CHAR_NOSE_WORLD, CHAR_HEAD_CENTER = (0.328, 0.0, -0.029), (0.3134, 0.0, -0.087), (0.417, 0.0, -0.021)
TOILET_POS, TOILET_SEAT_Z, TOILET_TANK_X, BULK_BOX_TOP_Z = (0.465, 0.0, -1.250), -0.820, 0.720, -0.770
HOLDER_POS, HOLDER_ROLL_ROT = (0.140, 0.525, -0.420), (0.0, 1.57079632679, 0.0)
BULK_BOX_POS, BULK_BOX_SIZE = (-0.320, 0.415, -1.250), (0.38, 0.24, 0.48)

# Single roll, 16-roll zero-gap fortress stack, X-ray macro & .50 AE JHP bullet
SINGLE_ROLL_X, ROLL_DIAM, ROLL_RAD, ROLL_H, ROLL_HALF_H, CORE_RAD = -0.220, 0.086, 0.043, 0.084, 0.042, 0.018
STACK_N, STACK_X0, STACK_X1, STACK_LEN_X, STACK_CX = 16, -1.076, 0.300, 1.376, -0.388
STACK_STOP_X, STACK_PAYOFF_DROP_Z, DOME_BULGE_MAX_M = 0.289, -0.078, 0.0082
REAR_BULGE_X_MAX, EYE_GAP_MIN_M, NOSE_BELOW_STACK_M = STACK_X1 + DOME_BULGE_MAX_M, CHAR_FOREHEAD_SKIN_X - STACK_X1, -ROLL_HALF_H - CHAR_NOSE_WORLD[2]
XRAY_MACRO_CENTER, XRAY_CIRCLE_RAD = (0.042, 0.0, 0.0), 0.0126
BULLET_LEN, BULLET_DIAM, BULLET_RADIUS, BULLET_SCALE, BULLET_PEAK_X, BULLET_REST_X = 0.0260, 0.0152, 0.0076, 1.20, 0.292, STACK_STOP_X

# Synced V21 event timeline (1:1 locked with audio voiceover, SFX & BGM)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "bullet_cam1_end": 46, "bath_reveal": 48, "hero_hear_bang": 74,
    "eye_pop_start": 82, "eye_pop_peak": 92, "eye_pop_snap": 102, "roll_grab": 108, "roll_throw_mid": 128,
    "roll_in_line": 156, "single_roll_hit": 168, "single_roll_shred": 172, "head_entry": 220, "head_exit": 252,
    "shock_freeze": 260, "rewind_start": 336, "rewind_hole_seal": 366, "rewind_roll_heal": 394,
    "rewind_barrel_suck": 430, "rewind_end": 435, "box_rip_start": 448, "stack_build_start": 468,
    "stack_build_end": 598, "shot2_fire": 610, "shot2_bullet_cam_end": 644, "xray_start": 646,
    "hl_2ply_air": 696, "hl_1ply_pulp": 812, "xray_end": 876, "cutaway_start": 876, "cutaway_mid": 942,
    "teardown_end": 1005, "bgm_silence_start": 1005, "bgm_resume": 1023, "heartbeat_lub": 1023, "heartbeat_dub": 1031,
    "catch_peak": 1042, "catch_snap": 1062, "relief_start": 1105, "relief_grin": 1155, "reach_start": 1178,
    "empty_tube_whip": 1205, "empty_tube_tap1": 1240, "record_scratch": 1248, "empty_tube_tap2": 1254,
    "deadpan_turn": 1266, "deadpan_zoom_start": 1280, "deadpan_stare": 1360, "video_end": 1440,
}
BEATS: dict[str, tuple[int, int]] = {
    "B0_SHOT1_DOORWAY": (1, 47), "B1_BATH_REVEAL": (48, 77), "B2_EYE_POP": (78, 105), "B3_ROLL_TOSS": (106, 155),
    "B4_SINGLE_SHRED": (156, 198), "B5_HEAD_PIERCE_FREEZE": (199, 335), "B6_REWIND": (336, 437),
    "B7_BOX_AND_STACK": (438, 602), "B8_SHOT2_DOORWAY": (603, 645), "B9_XRAY_MACRO": (646, 875),
    "B10_CUTAWAY_TEARDOWN": (876, 1004), "B11_SILENCE_CATCH": (1005, 1104), "B12_RELIEF_GRIN": (1105, 1204),
    "B13_EMPTY_TUBE": (1205, 1265), "B14_DEADPAN_HOLD": (1266, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("0a_shot1_deagle_fire", 1, 14), ("0b_shot1_bullet_cam", 15, 47), ("1_bath_toilet_chill", 48, 77),
    ("2_cartoon_eye_pop", 78, 105), ("3_roll_grab_toss", 106, 155), ("4_single_roll_shred", 156, 198),
    ("5a_forehead_entry", 199, 240), ("5b_skull_exit_freeze", 241, 335), ("6a_rewind_hole_seal", 336, 381),
    ("6b_rewind_roll_chase", 382, 419), ("6c_rewind_barrel_suck", 420, 437), ("7a_bulk_box_rip", 438, 474),
    ("7b_pack_stack_3q", 475, 575), ("7c_fortress_lock", 576, 602), ("8a_shot2_deagle_fire", 603, 618),
    ("8b_shot2_bullet_cam", 619, 645), ("9a_xray_2ply_air", 646, 745), ("9b_xray_1ply_pulp", 746, 875),
    ("10_cutaway_teardown", 876, 1004), ("11_silence_catch_macro", 1005, 1104), ("12_relief_grin_reach", 1105, 1204),
    ("13_empty_tube_tap", 1205, 1265), ("14_deadpan_push_hold", 1266, TOTAL_FRAMES),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (14, 47, 77, 105, 155, 198, 240, 419, 437, 474, 602, 618, 645, 875, 1004, 1104, 1265)
SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 388,
    "outline_px": 4, "shadow_px": 2, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.566, "max_end_s": 23.05,
}
QA_HERO_FRAMES: list[int] = [
    3, 30, 60, 92, 128, 150, 172, 200, 224, 256, 285, 315, 345, 366, 394, 425,
    455, 485, 515, 530, 570, 600, 611, 633, 666, 696, 730, 765, 812, 855, 885, 915,
    942, 975, 1008, 1042, 1062, 1095, 1120, 1155, 1185, 1216, 1244, 1275, 1305, 1335, 1360, 1415,
]

def clamp(x: float, a: float, b: float) -> float: return a if x < a else (b if x > b else x)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(a: float, b: float, x: float) -> float:
    if b == a: return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)
def _hermite(p0: float, p1: float, m0: float, m1: float, dt: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return (2.0 * t3 - 3.0 * t2 + 1.0) * p0 + (t3 - 2.0 * t2 + t) * (m0 * dt) + (-2.0 * t3 + 3.0 * t2) * p1 + (t3 - t2) * (m1 * dt)
def _quad3(p0: Vec3, p1: Vec3, p2: Vec3, u1: float, u: float) -> Vec3:
    l0, l1, l2 = ((u - u1) * (u - 1.0)) / u1, (u * (u - 1.0)) / (u1 * (u1 - 1.0)), (u * (u - u1)) / (1.0 - u1)
    return (l0 * p0[0] + l1 * p1[0] + l2 * p2[0], l0 * p0[1] + l1 * p1[1] + l2 * p2[1], l0 * p0[2] + l1 * p1[2] + l2 * p2[2])

def roll_center_x(idx: int) -> float: return STACK_X0 + (float(idx) + 0.5) * ROLL_DIAM
def is_rewind_frame(f: float) -> bool: return 336.0 <= float(f) <= 435.0
def bullet_visible(frame: float) -> bool: return (2.0 <= float(frame) <= 431.0) or (610.0 <= float(frame) <= 1104.0)
def box_lid_open(f: float) -> float: return smoothstep(444.0, 459.0, float(f))
def xray_macro_weight(f: float) -> float: return clamp(smoothstep(646.0, 654.0, float(f)) * (1.0 - smoothstep(868.0, 876.0, float(f))), 0.0, 1.0)
def cutaway_open_weight(f: float) -> float: return clamp(smoothstep(876.0, 884.0, float(f)) * (1.0 - smoothstep(1100.0, 1112.0, float(f))), 0.0, 1.0)
def hl_2ply_strength(f: float) -> float: return clamp(smoothstep(658.0, 678.0, float(f)) * (1.0 - smoothstep(722.0, 744.0, float(f))), 0.0, 1.0)
def hl_1ply_strength(f: float) -> float: return clamp(smoothstep(756.0, 780.0, float(f)) * (1.0 - smoothstep(844.0, 866.0, float(f))), 0.0, 1.0)
def rear_bulge_factor(f: float) -> float: return clamp(dome_bulge_m(f) / DOME_BULGE_MAX_M, 0.0, 1.0)
def single_roll_pose(f: float) -> tuple[Vec3, Vec3]: return (single_roll_pos(f), single_roll_rot(f))
_PACK_T0S, PACK_PLACE_F, PACK_PUSH_F, PACK_DUR_F = (472.0, 510.0, 526.0, 558.0), 14.0, 3.0, 17.0
def pack_t0(idx: int) -> float: return _PACK_T0S[int(clamp(float(idx), 0.0, float(STACK_N - 1))) // 4]
def stack_roll_progress(idx: int, f: float) -> float: t0 = pack_t0(idx); return smoothstep(t0, t0 + PACK_PLACE_F, float(f))
def hole_open_weight(f: float) -> float:
    ff = float(f)
    if ff < 220.0 or ff >= 376.0: return 0.0
    return smoothstep(220.0, 226.0, ff) if ff <= 226.0 else (1.0 if ff <= 356.0 else 1.0 - smoothstep(356.0, 376.0, ff))
def eye_pop_factor(f: float) -> float:
    """Cartoon-realistic eye-pop bell peaking at 1.0 @f=92, fast snap-back + overshoot rebound @f=97..102."""
    ff = float(f)
    if ff <= 82.0 or ff >= 102.0: return 0.0
    if ff <= 92.0: return smoothstep(82.0, 92.0, ff) ** 0.75
    return 1.0 - smoothstep(92.0, 97.5, ff) if ff <= 97.5 else 0.14 * math.sin(math.pi * clamp((ff - 97.5) / 4.5, 0.0, 1.0))
def _arc(p0: Vec3, p1: Vec3, u: float, apex: float) -> Vec3: return (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u), lerp(p0[2], p1[2], u) + 4.0 * apex * u * (1.0 - u))
def single_roll_pos(f: float) -> Vec3:
    ff, p_grab, p_line = float(f), (0.120, 0.240, -0.180), (SINGLE_ROLL_X, 0.0, 0.0)
    if ff <= 108.0 or ff >= 425.0: return HOLDER_POS
    if ff <= 116.0: return _lv(HOLDER_POS, p_grab, smoothstep(108.0, 116.0, ff))
    if ff <= 156.0: return _arc(p_grab, p_line, (ff - 116.0) / 40.0, 0.200)
    if ff <= 394.0: return p_line
    u_rw = smoothstep(394.0, 425.0, ff)
    return _arc(p_grab, p_line, 1.0 - u_rw / 0.78, 0.180) if u_rw <= 0.78 else _lv(p_grab, HOLDER_POS, (u_rw - 0.78) / 0.22)
def single_roll_rot(f: float) -> Vec3:
    ff, r_grab = float(f), (0.24, 0.85, -0.32)
    if ff <= 108.0 or ff >= 425.0: return HOLDER_ROLL_ROT
    if ff <= 116.0: return _lv(HOLDER_ROLL_ROT, r_grab, smoothstep(108.0, 116.0, ff))
    if ff <= 156.0:
        u = (ff - 116.0) / 40.0
        return (lerp(r_grab[0], 0.0, u), lerp(r_grab[1], 0.0, u) + 2.0 * math.pi * u, lerp(r_grab[2], 0.0, u))
    return (0.0, 0.0, 0.0) if ff <= 394.0 else _lv((0.0, 0.0, 0.0), HOLDER_ROLL_ROT, smoothstep(394.0, 425.0, ff))
def stack_roll_pos(idx: int, f: float) -> Vec3:
    """Zero-collision load-at-near-end + vertical drop-in & push-slide 4-roll pack kinematics."""
    ii = int(clamp(float(idx), 0.0, float(STACK_N - 1))); p, j, ff = ii // 4, ii % 4, float(f)
    t0, x_near, p0 = _PACK_T0S[p], roll_center_x(12 + j), (BULK_BOX_POS[0] + (j - 1.5) * 0.078, BULK_BOX_POS[1] + ((p % 2) - 0.5) * 0.068, -0.820)
    if ff <= t0: return p0
    if ff < t0 + PACK_PLACE_F:
        s, (ux_hi, uz_hi) = clamp((ff - t0) / PACK_PLACE_F, 0.0, 1.0), ((0.40, 0.47) if p == 2 else (0.48, 0.56))
        y_cur = lerp(lerp(p0[1], -0.115, smoothstep(0.0, 0.28, s)), 0.0, smoothstep(0.64, 0.86, s))
        return (lerp(p0[0], x_near, smoothstep(0.0, ux_hi, s)), y_cur, lerp(p0[2], 0.105, smoothstep(0.0, uz_hi, s)) - 0.105 * smoothstep(0.75, 1.0, s))
    return (x_near - sum(4.0 * ROLL_DIAM * smoothstep(_PACK_T0S[k] + PACK_PLACE_F, _PACK_T0S[k] + PACK_DUR_F, ff) for k in range(p, 3)), 0.0, 0.0)
def active_pack_hand_targets(f: float) -> tuple[Vec3, Vec3, int]:
    ff = float(f)
    for p in range(4):
        t0, te = _PACK_T0S[p], _PACK_T0S[p] + PACK_PLACE_F + (PACK_PUSH_F if p < 3 else 0.0)
        if t0 <= ff <= te and (p == 3 or ff < _PACK_T0S[p + 1]):
            pf, pl = stack_roll_pos(p * 4, ff), stack_roll_pos(p * 4 + 3, ff)
            if ff <= t0 + PACK_PLACE_F:
                xc, yc, zc = max(-0.14, min(0.08, 0.5 * (pf[0] + pl[0]))), 0.5 * (pf[1] + pl[1]), 0.5 * (pf[2] + pl[2])
                return ((xc - 0.095, yc - 0.068, zc + 0.012), (xc + 0.105, yc + 0.072, zc + 0.014), p)
            xp = min(0.18, pl[0] + ROLL_RAD + 0.012)
            return ((xp, -0.032, 0.0), (xp, 0.032, 0.0), p)
    return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), -1)
def gun_slide_recoil(f: float) -> float:
    """Accelerated Desert Eagle slide: >= 80% (-38.5mm / -48mm) open by f=3 & f=611 for unobstructed brass ejection."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 5.0, 50.0), (610.0, 613.0, 646.0)):
        if f0 <= ff < fe:
            return -0.0480 * (1.0 - (1.0 - clamp((ff - f0) / 3.0, 0.0, 1.0)) ** 4.0) if ff <= fp else -0.0480 * (1.0 - 0.18 * smoothstep(fp, fe - 1.0, ff))
    return 0.0
def gun_free_recoil_pose(f: float) -> tuple[float, float]:
    ff = float(f)
    for f0, fp, fe in ((4.0, 32.0, 50.0), (612.0, 636.0, 646.0)):
        if f0 <= ff < fe:
            if ff <= fp: s = 1.0 - (1.0 - (ff - f0) / (fp - f0)) ** 2.2; return (-0.0360 * s, 14.0 * s)
            t = clamp((ff - fp) / (fe - fp - 1.0), 0.0, 1.0); return (-0.0360 - 0.0030 * t, 14.0 + 0.6 * t)
    return (0.0, 0.0)
_BULLET_LIN: tuple[tuple[float, float, float, float], ...] = (
    (1.0, 2.0, BULLET_SPAWN_X, X_MUZZLE), (2.0, 15.0, X_MUZZLE, -0.8000), (15.0, 47.0, -0.8000, -0.4000),
    (47.0, 156.0, -0.4000, -0.2780), (156.0, 168.0, -0.2780, SINGLE_ROLL_X), (168.0, 172.0, SINGLE_ROLL_X, -0.1320),
    (172.0, 200.0, -0.1320, 0.1750), (200.0, 220.0, 0.1750, CHAR_FOREHEAD_WORLD[0]), (220.0, 224.0, CHAR_FOREHEAD_WORLD[0], 0.3280),
    (224.0, 252.0, 0.3280, CHAR_SKULL_EXIT_WORLD[0]), (425.0, 430.0, -1.3900, X_MUZZLE), (430.0, 435.0, X_MUZZLE, BULLET_SPAWN_X),
    (609.0, 610.0, BULLET_SPAWN_X, X_MUZZLE), (610.0, 619.0, X_MUZZLE, -1.1400), (619.0, 645.0, -1.1400, -1.0880), (645.0, 876.0, -1.0880, STACK_X0),
)
def bullet_x(frame: float) -> float:
    ff = float(frame)
    if ff <= 1.0 or (435.0 <= ff <= 609.0): return BULLET_SPAWN_X
    for f0, f1, x0, x1 in _BULLET_LIN:
        if f0 <= ff <= f1: return lerp(x0, x1, (ff - f0) / (f1 - f0))
    if ff <= 260.0: return lerp(CHAR_SKULL_EXIT_WORLD[0], 0.5920, 1.0 - (1.0 - (ff - 252.0) / 8.0) ** 1.8)
    if ff <= 336.0: return 0.5920
    if ff <= 345.0: return _hermite(0.5920, 0.5740, 0.0, -0.0032, 9.0, (ff - 336.0) / 9.0)
    if ff <= 366.0: return _hermite(0.5740, 0.2860, -0.0032, -0.0160, 21.0, (ff - 345.0) / 21.0)
    if ff <= 394.0: return _hermite(0.2860, -0.2850, -0.0160, -0.0220, 28.0, (ff - 366.0) / 28.0)
    if ff <= 425.0: return _hermite(-0.2850, -1.3900, -0.0220, -0.0160, 31.0, (ff - 394.0) / 31.0)
    if ff <= 1005.0: return lerp(STACK_X0, 0.2800, 1.0 - (1.0 - (ff - 876.0) / 129.0) ** 1.85)
    if ff <= 1042.0: return lerp(0.2800, BULLET_PEAK_X, 1.0 - (1.0 - (ff - 1005.0) / 37.0) ** 5.74175)
    if ff <= 1062.0: return lerp(BULLET_PEAK_X, STACK_STOP_X, smoothstep(1042.0, 1062.0, ff))
    if ff < 1080.0: u = (ff - 1062.0) / 18.0; return STACK_STOP_X - 0.0005 * math.sin(math.pi * u) * math.exp(-1.8 * u) * (1.0 - smoothstep(1076.0, 1080.0, ff))
    return STACK_STOP_X
def bullet_y(frame: float) -> float:
    ff = float(frame)
    return 0.0 if (ff <= 255.0 or ff >= 344.0) else (0.082 * smoothstep(255.0, 263.0, ff) if ff < 263.0 else (0.082 if ff <= 336.0 else 0.082 * (1.0 - smoothstep(336.0, 344.0, ff))))
bullet_nose_x = bullet_x
def rolls_count_at(f: float) -> float: return 0.0 if float(f) < 876.0 else clamp((bullet_x(f) - STACK_X0) / (BULLET_PEAK_X - STACK_X0) * float(STACK_N), 0.0, float(STACK_N))
def bullet_tilt_rad(frame: float) -> tuple[float, float]:
    ff = float(frame)
    if 253.0 < ff < 345.0: return (0.0, math.radians(48.0) * (smoothstep(253.0, 263.0, ff) if ff < 263.0 else (1.0 if ff <= 336.0 else 1.0 - smoothstep(336.0, 345.0, ff))))
    t = 0.0 if ff <= 1034.0 else smoothstep(1034.0, 1072.0, ff); return (math.radians(8.5) * t, math.radians(4.8) * t)
def _spin_d(x: float, x0: float, x1: float) -> float: return max(0.0, x - X_MUZZLE) if x <= x0 else ((x0 - X_MUZZLE) + 0.35 * (x - x0) if x <= x1 else (x0 - X_MUZZLE) + 0.35 * (x1 - x0) + (x - x1))
def bullet_spin_rad(frame: float) -> float:
    ff = float(frame)
    if ff <= 435.0: return (_spin_d(bullet_x(ff), -0.8000, -0.4000) / 0.16) * 2.0 * math.pi
    if ff < 609.0: return 0.0
    if ff <= 1005.0: return (_spin_d(bullet_x(ff), -1.1400, -1.0880) / 0.16) * 2.0 * math.pi
    s1005 = (_spin_d(0.2800, -1.1400, -1.0880) / 0.16) * 2.0 * math.pi
    return s1005 + 0.42 * 2.0 * math.pi if ff >= 1062.0 else s1005 + (0.42 * 2.0 * math.pi) * (1.0 - (1.0 - (ff - 1005.0) / 57.0) ** 3.2)
def bullet_mushroom_scale(frame: float) -> Vec3:
    ff = float(frame)
    if ff < 876.0: return (1.0, 1.0, 1.0)
    for f0, f1, x0, x1, y0, y1 in ((876.0, 942.0, 0.76, 0.75, 1.44, 1.46), (942.0, 975.0, 0.75, 0.745, 1.46, 1.47), (975.0, 1005.0, 0.745, 0.74, 1.47, 1.48)):
        if ff <= f1: t = smoothstep(f0, f1, ff); sy = lerp(y0, y1, t); return (lerp(x0, x1, t), sy, sy)
    return (0.74, 1.48, 1.48)
def dome_bulge_m(frame: float) -> float:
    ff = float(frame)
    if ff <= 1004.0: return 0.0
    if ff <= 1042.0: return DOME_BULGE_MAX_M * (1.0 - (1.0 - clamp((ff - 1004.0) / 38.0, 0.0, 1.0)) ** 2.22)
    if ff <= 1062.0: return lerp(DOME_BULGE_MAX_M, 0.0048, smoothstep(1042.0, 1062.0, ff))
    if ff < 1080.0: u = (ff - 1062.0) / 18.0; return 0.0048 + 0.0008 * math.sin(2.0 * math.pi * u) * math.exp(-2.0 * u) * (1.0 - smoothstep(1076.0, 1080.0, ff))
    return 0.0048
def stack_kick_x(frame: float) -> float:
    ff = float(frame)
    if 876.0 < ff < 916.0: dt = ff - 876.0; return 0.0075 * (dt / 8.0) * math.exp(1.0 - dt / 8.0) * (1.0 - smoothstep(902.0, 916.0, ff))
    if 1058.0 < ff <= 1066.0: return lerp(0.0, 0.0020, smoothstep(1058.0, 1066.0, ff))
    if 1066.0 < ff <= 1082.0: return lerp(0.0020, -0.0012, smoothstep(1066.0, 1082.0, ff))
    return lerp(-0.0012, 0.0, smoothstep(1082.0, 1098.0, ff)) if 1082.0 < ff < 1098.0 else 0.0
def _lin_cam(u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float, fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    return (loc, tgt, lerp(ln0, ln1, u), lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)
def _gun_cam(ff: float, f0: float, f1: float, f_fire: float | None = None, roll: float = 0.0, lens: float = 34.0, fstop: float = 11.0, l0: Vec3 = (-2.100, -0.220, 0.020), t0: Vec3 = (-1.505, -0.005, -0.034)) -> tuple[Vec3, Vec3, float, float, float, float]:
    u = clamp((ff - f0) / max(1.0, f1 - f0), 0.0, 1.0)
    k = math.exp(-max(0.0, ff - f_fire) * 0.48) * math.sin(max(0.0, ff - f_fire) * 2.4) if (f_fire is not None and ff >= f_fire) else 0.0
    loc, tgt = (l0[0] + 0.014 * u, l0[1] + 0.008 * u, l0[2] + 0.002 * u + 0.002 * k), (t0[0] + 0.006 * u, t0[1], t0[2] + 0.001 * k)
    return (loc, tgt, lens, fstop, math.dist(loc, tgt), roll)
def v21_camera_pose_tuple(frame: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Wall-safe 9:16 cinema choreography across all 15 beats (hallway-into-bathroom gun + modern bathroom interior)."""
    ff = clamp(float(frame), 1.0, float(TOTAL_FRAMES)); bx = bullet_x(ff)
    if ff <= 14.0: return _gun_cam(ff, 1.0, 14.0, 2.0, lens=29.5, l0=(-2.125, -0.220, 0.020), t0=(-1.505, -0.055, -0.034))
    if ff <= 47.0: loc = (bx + 0.018, -0.195, 0.012); return (loc, (bx - 0.010, 0.0, -0.002), 48.0, 14.0, math.dist(loc, (bx - 0.011, -0.002, 0.0)), 0.0)
    if ff <= 77.0: return _lin_cam((ff - 48.0) / 29.0, (-0.340, -2.280, -0.240), (-0.300, -2.200, -0.220), (0.140, 0.120, -0.470), (0.140, 0.100, -0.465), 30.5, 32.5, 8.0, 8.0)
    if ff <= 105.0: u = (ff - 78.0) / 27.0; loc = _lv((-0.180, -0.760, 0.020), (-0.140, -0.710, 0.012), u); return (loc, (0.408, 0.0, -0.038), lerp(42.0, 46.0, u), 9.0, math.dist(loc, CHAR_EYES_WORLD), 0.0)
    if ff <= 155.0: return _lin_cam((ff - 106.0) / 49.0, (-0.400, -2.100, -0.495), (-0.300, -2.140, -0.450), (0.150, 0.140, -0.725), (0.060, 0.040, -0.520), 31.0, 34.5, 9.0, 9.0)
    if ff <= 198.0: u = (ff - 156.0) / 42.0; loc = (0.040 - 0.020 * u, -0.465 - 0.015 * u, 0.012 - 0.004 * u); return (loc, (lerp(-0.215, clamp(bx, -0.220, -0.132), 0.30), 0.0, 0.0), 48.0, 11.0, math.dist(loc, (SINGLE_ROLL_X, 0.0, 0.0)), 0.0)
    if ff <= 240.0: return _lin_cam((ff - 199.0) / 41.0, (-0.030, -0.790, 0.012), (0.010, -0.765, 0.010), (0.335, 0.0, -0.145), (0.362, 0.0, -0.140), 32.0, 36.5, 5.0, 5.0, CHAR_FOREHEAD_WORLD)
    if ff <= 335.0:
        if ff <= 256.0: return _lin_cam((ff - 241.0) / 15.0, (0.805, -0.695, 0.078), (0.815, -0.675, 0.080), (0.452, 0.0, -0.005), (0.455, 0.0, -0.005), 35.0, 35.0, 10.0, 10.0)
        if ff <= 285.0: u = smoothstep(256.0, 285.0, ff); loc, tgt = _lv((0.815, -0.675, 0.080), (0.895, -0.068, 0.004), u), _lv((0.455, 0.0, -0.005), (0.415, 0.004, 0.0), u); return (loc, tgt, lerp(35.0, 28.0, u), lerp(10.0, 22.0, u), lerp(math.dist(loc, tgt), 0.385, u), 0.0)
        loc = _lv((0.895, -0.068, 0.004), (0.895, -0.064, 0.004), (ff - 285.0) / 50.0); return (loc, (0.415, 0.004, 0.0), 28.0, 22.0, 0.385, 0.0)
    if ff <= 419.0:
        roll = -4.0 * math.sin(math.pi * clamp((ff - 336.0) / 99.0, 0.0, 1.0))
        if ff <= 366.0:
            w = 0.45 * smoothstep(336.0, 366.0, ff) + 0.55 * ((ff - 336.0) / 30.0)
            lq, tgt = _quad3((0.895, -0.064, 0.004), (0.685, -0.585, 0.032), (-0.220, -0.460, 0.020), 0.54, w), _quad3((0.415, 0.004, 0.0), (0.440, 0.0, -0.005), (0.325, 0.0, -0.025), 0.54, w)
            loc = (min(0.895, lq[0]), lq[1], lq[2])
            return (loc, tgt, lerp(28.0, 33.0, w), lerp(22.0, 10.0, w), math.dist(loc, CHAR_FOREHEAD_WORLD), roll)
        if ff <= 386.0:
            w = smoothstep(366.0, 386.0, ff); loc, tgt = _lv((-0.220, -0.460, 0.020), (-0.055, -0.655, 0.054), w), _lv((0.325, 0.0, -0.025), (-0.188, 0.0, 0.0), w ** 1.30)
            return (loc, tgt, lerp(33.0, 42.0, w), lerp(10.0, 11.0, w), math.dist(loc, tgt), roll)
        if ff <= 402.0:
            u = (ff - 386.0) / 16.0; loc, tgt = (-0.055 - 0.006 * u, -0.655 + 0.004 * u, 0.054), (-0.188 - 0.004 * u, 0.0, 0.0)
            return (loc, tgt, 42.0, 11.0, math.dist(loc, tgt), roll)
        w = smoothstep(402.0, 419.0, ff); loc, tgt = _lv((-0.061, -0.651, 0.054), (max(-1.240, bx + 0.140), -0.460, 0.042), w), _lv((-0.192, 0.0, 0.0), (bx + 0.015, 0.0, 0.0), w)
        return (loc, tgt, 42.0, 11.0, math.dist(loc, tgt), roll)
    if ff <= 437.0: return _gun_cam(ff, 420.0, 437.0, None, -1.8 * (1.0 - (ff - 420.0) / 17.0), 40.0, 8.0, (-2.125, -0.250, -0.110), (-1.545, -0.004, -0.005))
    if ff <= 474.0: return _lin_cam((ff - 438.0) / 36.0, (-0.860, -1.580, -0.220), (-0.820, -1.540, -0.210), (-0.010, 0.140, -0.465), (-0.010, 0.135, -0.460), 28.0, 28.5, 6.5, 6.5)
    if ff <= 575.0: return _lin_cam((ff - 475.0) / 100.0, (-0.360, -2.475, 0.580), (-0.280, -2.485, 0.620), (-0.325, 0.060, -0.345), (-0.322, 0.060, -0.335), 25.6, 26.0, 8.0, 8.0)
    if ff <= 600.0: return _lin_cam(smoothstep(575.0, 600.0, ff), (-0.280, -2.485, 0.620), (-0.411739, -2.489783, 0.214348), (-0.322, 0.060, -0.335), (-0.322174, 0.060, -0.310435), 26.0, 26.191304, 8.0, 8.0)
    if ff <= 602.0: return _lin_cam((ff - 600.0) / 2.0, (-0.411739, -2.489783, 0.214348), (-0.410, -2.490, 0.215), (-0.322174, 0.060, -0.310435), (-0.322, 0.060, -0.310), 26.191304, 26.2, 8.0, 8.0)
    if ff <= 618.0: return _gun_cam(ff, 603.0, 618.0, 610.0, 0.0, 26.0, 8.0, (-2.140, -0.350, 0.250), (-1.495, -0.092, -0.048))
    if ff <= 645.0: loc = (bx - 0.012, -0.290, 0.014); return (loc, (bx + 0.030, 0.0, -0.008), 34.0, 14.0, math.dist(loc, (bx + 0.016, -0.018, 0.0)), 0.0)
    if ff <= 875.0:
        u, z = (ff - 646.0) / 229.0, 0.72 * smoothstep(646.0, 710.0, ff) + 0.28 * smoothstep(710.0, 825.0, ff)
        loc = (XRAY_MACRO_CENTER[0] - 0.0003 + 0.0006 * u, -lerp(0.162, 0.132, z), 0.0010 - 0.0008 * u)
        return (loc, XRAY_MACRO_CENTER, lerp(70.0, 80.0, z), 32.0, math.dist(loc, XRAY_MACRO_CENTER), 0.0)
    if ff <= 1004.0:
        u = (ff - 876.0) / 128.0; up = smoothstep(0.35, 1.0, u)
        loc, tgt = (bx - lerp(0.092, 0.048, u), -lerp(0.320, 0.382, u), lerp(0.068, 0.048, u)), (bx + lerp(0.010, 0.052, up), 0.0, -0.012)
        return (loc, tgt, lerp(36.5, 33.5, up), 6.0, math.dist(loc, tgt), 0.0)
    if ff <= 1104.0:
        u = (ff - 1005.0) / 99.0; loc, tgt = _lv((0.125, -0.445, 0.015), (0.138, -0.422, 0.016), u), _lv((0.312, 0.0, -0.012), (0.315, 0.0, -0.012), u)
        if 1062.0 <= ff <= 1072.0:
            p = math.exp(-(ff - 1062.0) * 0.38) * math.sin((ff - 1062.0) * 3.1) * (1.0 - smoothstep(1070.0, 1072.0, ff))
            loc, tgt = (loc[0] + 0.0028 * p, loc[1] - 0.0018 * p, loc[2] + 0.0040 * p), (tgt[0] + 0.0014 * p, tgt[1], tgt[2] + 0.0022 * p)
        return (loc, tgt, lerp(46.0, 46.8, u), 5.6, math.dist(loc, tgt), 0.0)
    loc12_end, tgt12_end = (-0.060, -1.215, -0.030), (0.320, 0.060, -0.260)
    if ff <= 1204.0: return _lin_cam((ff - 1105.0) / 99.0, (-0.020, -1.240, -0.020), loc12_end, (0.330, 0.040, -0.250), tgt12_end, 35.0, 36.0, 5.6, 5.6, CHAR_EYES_WORLD)
    if ff <= 1265.0:
        w, u = smoothstep(1205.0, 1216.0, ff), clamp((ff - 1216.0) / 49.0, 0.0, 1.0)
        tj = sum(0.0018 * math.exp(-(ff - t0) * 0.8) * math.sin((ff - t0) * 2.6) for t0 in (1240.0, 1254.0) if t0 <= ff <= t0 + 4.0)
        loc_t = (lerp(-0.155, -0.145, u), lerp(-0.015, -0.010, u), lerp(-0.375, -0.373, u) + tj)
        loc, tgt = _lv(loc12_end, loc_t, w), _lv(tgt12_end, (HOLDER_POS[0], HOLDER_POS[1], -0.4315 + 0.5 * tj), w)
        return (loc, tgt, lerp(36.0, 58.0, w), lerp(5.6, 5.0, w), math.dist(loc, tgt), 0.0)
    e14 = (0.3249, 0.0231, -0.0428) if ff <= 1275.0 else _lv((0.3249, 0.0231, -0.0428), _lv((0.3528, -0.0673, -0.0304), (0.3415, -0.0701, -0.0382), clamp((ff - 1305.0) / 110.0, 0.0, 1.0)), smoothstep(1275.0, 1305.0, ff))
    return _lin_cam(smoothstep(1266.0, 1440.0, ff), (-0.340, -0.880, -0.020), (-0.140, -0.720, -0.010), (0.415, 0.0, -0.176), (0.422, 0.0, -0.078), 52.0, 74.0, 3.4, 2.8, e14)
camera_pose = v21_camera_pose_tuple
def dof_fstop_at(f: float) -> float: return v21_camera_pose_tuple(f)[3]
def dof_dist_at(f: float) -> float: return v21_camera_pose_tuple(f)[4]
def focus_distance_at(f: float, cam_loc: Vec3, tgt: Vec3) -> float: return v21_camera_pose_tuple(f)[4]
def camera_pose_at(frame: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = v21_camera_pose_tuple(frame)
    return {"loc": loc, "tgt": tgt, "lens_mm": lens_mm, "fstop": fstop, "focus_dist": focus_dist, "roll_deg": roll_deg}
_STATIC_AABBS: tuple[tuple[float, float, Vec3, Vec3], ...] = (
    (48.0, 77.0, (-0.340, -0.160, -0.960), (0.620, 0.525, CHAR_CROWN_Z)),
    (78.0, 105.0, (0.310, -0.095, -0.105), (0.514, 0.095, CHAR_CROWN_Z)),
    (241.0, 335.0, (0.320, -0.095, -0.095), (0.514, 0.095, CHAR_CROWN_Z)),
    (438.0, 474.0, (-0.460, -0.060, -0.900), (0.460, 0.420, CHAR_CROWN_Z)),
    (475.0, 602.0, (STACK_X0, -0.095, -0.840), (0.450, 0.510, CHAR_CROWN_Z)),
    (646.0, 875.0, (XRAY_MACRO_CENTER[0] - XRAY_CIRCLE_RAD, -0.001, -XRAY_CIRCLE_RAD), (XRAY_MACRO_CENTER[0] + XRAY_CIRCLE_RAD, 0.001, XRAY_CIRCLE_RAD)),
    (1005.0, 1104.0, (STACK_STOP_X - 0.036, -ROLL_RAD, -ROLL_HALF_H), (CHAR_EYES_WORLD[0] + 0.016, ROLL_RAD, ROLL_HALF_H)),
    (1105.0, 1204.0, (0.220, -0.140, -0.340), (0.514, 0.140, CHAR_CROWN_Z)),
    (1205.0, 1265.0, (HOLDER_POS[0] - 0.075, HOLDER_POS[1] - 0.045, HOLDER_POS[2] - 0.055), (HOLDER_POS[0] + 0.075, HOLDER_POS[1] + 0.045, HOLDER_POS[2] + 0.055)),
)
def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    ff, bx = float(f), bullet_x(float(f))
    if ff <= 14.0 or (603.0 <= ff <= 618.0): return ((GUN_X0, -0.018, -0.132), (GUN_X1 + 0.040, 0.018, 0.026))
    if 420.0 <= ff <= 437.0: return ((GUN_X0, -0.018, -0.132), (max(GUN_X1 + 0.040, bx), 0.018, 0.026))
    if ff <= 47.0 or (403.0 <= ff <= 419.0) or (619.0 <= ff <= 645.0): return ((bx - BULLET_LEN, -BULLET_RADIUS, -BULLET_RADIUS), (bx, BULLET_RADIUS, BULLET_RADIUS))
    if 106.0 <= ff <= 155.0:
        rx, ry, rz = single_roll_pos(ff)
        return ((min(rx - ROLL_RAD, 0.05), -0.100, min(rz - ROLL_HALF_H, -0.500)), (max(rx + ROLL_RAD, 0.490), max(ry + ROLL_RAD, 0.450), max(rz + ROLL_HALF_H, CHAR_CROWN_Z)))
    if 156.0 <= ff <= 198.0: return ((SINGLE_ROLL_X - ROLL_RAD, -ROLL_RAD, -ROLL_HALF_H), (max(SINGLE_ROLL_X + ROLL_RAD, min(bx, -0.132)), ROLL_RAD, ROLL_HALF_H))
    if 199.0 <= ff <= 240.0: return ((min(0.310, bx - BULLET_LEN), -0.095, -0.095), (0.516, 0.095, CHAR_CROWN_Z))
    if 336.0 <= ff <= 372.0: return ((min(0.310, bx - BULLET_LEN), -0.095, -0.095), (0.514, 0.095, CHAR_CROWN_Z))
    if 373.0 <= ff <= 385.0: return ((bx - BULLET_LEN, -BULLET_RADIUS, -BULLET_RADIUS), (bx, BULLET_RADIUS, BULLET_RADIUS))
    if 386.0 <= ff <= 402.0: return ((-0.311, -ROLL_RAD, -ROLL_HALF_H), (-0.095, ROLL_RAD, ROLL_HALF_H))
    if 876.0 <= ff <= 1004.0: return ((max(STACK_X0, bx - ROLL_RAD), -ROLL_RAD, -ROLL_HALF_H), (min(STACK_X1, bx + ROLL_RAD), ROLL_RAD, ROLL_HALF_H))
    for f0, f1, b0, b1 in _STATIC_AABBS:
        if f0 <= ff <= f1: return (b0, b1)
    return ((0.310, -0.095, -0.135), (0.514, 0.095, CHAR_CROWN_Z))
if __name__ == "__main__":
    assert TOTAL_FRAMES == 1440 and DURATION_S == 24.00 and AUDIO_VERSION == "v21_bathroom_master" and len(QA_HERO_FRAMES) == 48
    assert EV["bgm_resume"] - EV["bgm_silence_start"] == 18 and abs((STACK_X1 - STACK_X0) - STACK_N * ROLL_DIAM) < 1e-9
    for rng, dec in ((range(1, 261), False), (range(336, 436), True), (range(610, 1043), False)):
        xs = [bullet_x(fr) for fr in rng]
        assert all((xs[i + 1] <= xs[i] + 1e-9) if dec else (xs[i + 1] >= xs[i] - 1e-9) for i in range(len(xs) - 1))
    max_rx = max(STACK_X1 + dome_bulge_m(fr) + stack_kick_x(fr) for fr in range(1, TOTAL_FRAMES + 1))
    assert CHAR_FOREHEAD_SKIN_X - max_rx >= 0.0020 and not bullet_visible(1105)
    print(f"[v21_tp_contract PASS] {TOTAL_FRAMES}f ({DURATION_S:.2f}s), dyn_fh_gap={(CHAR_FOREHEAD_SKIN_X-max_rx)*1000:.2f}mm, qa={len(QA_HERO_FRAMES)}")
