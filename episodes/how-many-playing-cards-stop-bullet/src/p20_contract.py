"""p20_contract.py — Pure-Python SSOT for S3-20 `how-many-playing-cards-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-playing-cards-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1440, 24.00, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Locked Poker-Lounge, GOYAL S MO ZEV/TTI Glock 9mm & Grounded 8-Deck Clamped Ballistic Geometry
Z_TABLE = 0.780
Z_LINE = 1.150
Y_MUZZLE = -1.100
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE - 0.077, Z_LINE - 0.048)  # Muzzle +X rotated +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.283, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451  # 9x19mm 115gr FMJ
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: Vec3 = (0.0093, Y_MUZZLE - 0.071, Z_LINE - 0.0005)
BRAND_HALF_Y = 0.030

# Standard Poker Playing Card Dimensions (63.5 x 88.9 mm, 52 cards = 15.5mm loose -> 15.0mm clamped)
CARD_W, CARD_H, CARD_CORNER_R = 0.0635, 0.0889, 0.003175
CARD_HALF_X, CARD_HALF_Z = CARD_W * 0.5, CARD_H * 0.5
DECK_THICK_LOOSE, DECK_THICK_CLAMP = 0.0155, 0.0150
N_FIVE_DECKS, N_CLAMP_DECKS = 5, 8
CLAMP_STACK_LEN = N_CLAMP_DECKS * DECK_THICK_CLAMP  # 0.120m (416 cards clamped tight!)

# Grounded Ballistic Targets Along +Y at Z_LINE = 1.150m
Y_POCKET_DECK = 1.045
FIVE_DECK_YS: tuple[float, ...] = (0.180, 0.310, 0.440, 0.570, 0.700)
Y_STACK_FRONT = 0.540
Y_STACK_BACK = Y_STACK_FRONT + CLAMP_STACK_LEN  # 0.660m
Y_DECK8_FRONT = Y_STACK_FRONT + (N_CLAMP_DECKS - 1) * DECK_THICK_CLAMP  # 0.645m
Y_BULLET_STOP = Y_DECK8_FRONT + 0.011  # 0.656m (dead stop inside Deck #8 crumpled 2-7 offsuit!)
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.036, 1  # Tight 72mm optical portal on +X side (L-to-R matches Beat 4A)

# Hero & Poker Table World Landmarks (Hero seated at +Y facing -Y toward Glock/Table)
Y_HERO_CHEST, Y_HERO_TORSO = 1.075, 1.160
HERO_POCKET_WORLD: Vec3 = (0.0, Y_POCKET_DECK, Z_LINE)
HERO_EYES_WORLD: Vec3 = (0.0, 1.120, 1.375)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.180, 1.385)
HERO_CROWN_Z = 1.505
HERO_CROWN_WORLD: Vec3 = (0.0, 1.180, HERO_CROWN_Z)
CARD_REVEAL_WORLD: Vec3 = (0.0, 0.860, 1.245)
CARD_DROP_WORLD: Vec3 = (0.0, 0.780, Z_TABLE + 0.008)
WHISKEY_POS: Vec3 = (-0.42, 0.58, Z_TABLE)
CHIPS_POS: Vec3 = (0.36, 0.44, Z_TABLE)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.30, 2.30, 0.0, 2.85

# VO-Locked Event Timeline & 11-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "deck1_hit": 132,
    "five_deck_1": 258, "five_deck_2": 286, "five_deck_3": 314, "five_deck_4": 342, "five_deck_5": 370,
    "rewind_start": 396, "rewind_end": 462,
    "stack_start": 476, "stack_lock": 612, "clamp_lock": 684,
    "shot2_fire": 740, "brass_casing_2": 754, "bullet_cam_2": 756,
    "stack_entry": 786, "xray_start": 786, "xray_end": 960,
    "bgm_silence_start": 1086, "bullet_stop": 1098, "bgm_resume": 1104,  # exact 18f = 300.0ms silence
    "stare_beat": 1152, "card_reveal": 1236, "cards_drop": 1356,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 74),
    "1B_POCKET_DECK_SHRED": (75, 166),
    "1C_FIVE_DECKS_SHRED": (167, 392),
    "2_REWIND_TRACK": (393, 468),
    "3_EIGHT_DECK_CLAMP": (469, 734),
    "4A_SHOT2_BULLET_CAM": (735, 784),
    "4B_XRAY_PANCAKE": (785, 966),
    "5_FRICTION_DEAD_STOP": (967, 1146),
    "6A_HERO_RELIEF": (1147, 1222),
    "6B_POCKET_HAND_REVEAL": (1223, 1332),
    "6C_DEADPAN_FOLD": (1333, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (74, 166, 392, 468, 734, 784, 966, 1146, 1222, 1332)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.562, "max_end_s": 22.70,
}

_QA_EVERY_HALF_S = list(range(30, TOTAL_FRAMES + 1, 30))  # 48 frames (every 0.5s across 24.0s)
_QA_ACTION_PEAKS = [
    2, 4, 6, 132, 258, 314, 370, 396, 428, 462, 536, 684,
    742, 756, 782, 790, 860, 956, 1094, 1098, 1104, 1244, 1368,
]  # 23 unique action-peak frames -> 48 + 23 = 71 QA frames total!
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 840, 1260)  # Verified active VO in subtitles.ass & QA_HERO_FRAMES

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


def clamp_deck_y(idx: int) -> float:
    """Center Y of clamped deck `idx` (`0..7`), front-to-back."""
    i = max(0, min(N_CLAMP_DECKS - 1, int(idx)))
    return Y_STACK_FRONT + (float(i) + 0.5) * DECK_THICK_CLAMP


def stack_deck_progress(idx: int, f: float) -> float:
    """Decks #1..#8 glide collinearly into the grounded steel clamp cradle (`f476..600`)."""
    i = max(0, min(N_CLAMP_DECKS - 1, int(idx)))
    t0 = float(EV["stack_start"]) + float(i) * 12.0
    return smoothstep(t0, t0 + 36.0, float(f))


def stack_deck_pos_at(idx: int, f: float) -> Vec3:
    """Grounded 8-deck position sliding smoothly from tabletop cradle sides into `X=0.0`."""
    i = max(0, min(N_CLAMP_DECKS - 1, int(idx)))
    pr = stack_deck_progress(i, f)
    side = -0.14 if (i % 2 == 0) else 0.14
    return (side * (1.0 - pr), clamp_deck_y(i), Z_LINE)


def clamp_compression_at(f: float) -> float:
    """Twin C-clamp jaw squeeze `0.0 -> 1.0` (`f600..636`), holding rock solid through Beat 6A."""
    return smoothstep(float(EV["stack_lock"]), float(EV["clamp_lock"]), float(f))


def clamp_stack_visible_at(f: float) -> bool:
    """8-deck clamped brick is visible Beat 3..6A and cleared cleanly for Beat 6B/6C pocket-hand reveal."""
    ff = float(f)
    return float(BEATS["3_EIGHT_DECK_CLAMP"][0]) <= ff <= float(BEATS["6A_HERO_RELIEF"][1])


def five_decks_visible_at(f: float) -> bool:
    """5-deck Wild West test rack visible Beat 1C & Rewind (`f187..468`)."""
    ff = float(f)
    return float(BEATS["1C_FIVE_DECKS_SHRED"][0]) <= ff <= float(BEATS["2_REWIND_TRACK"][1])


def bullet_pancake_at(f: float) -> tuple[float, float]:
    """9mm lead-slug mushrooming `(radial_scale, axial_len_scale)`: `(1.0,1.0) -> (1.85,0.58)` across clamped decks."""
    ff = float(f)
    f0, f1 = float(EV["stack_entry"]), float(EV["bullet_stop"])
    if ff <= f0:
        return (1.0, 1.0)
    u = clamp01((ff - f0) / (f1 - f0))
    w = u ** 0.78
    return (_lerp(1.0, 1.85, w), _lerp(1.0, 0.58, w))


def deck8_bulge_at(f: float) -> float:
    """Deck #8 rear card (`7D`/`2S`) smooth outward bulge `0->1` (`f985..1098`), holding after dead stop."""
    ff = float(f)
    if ff <= 985.0:
        return 0.0
    if ff <= float(EV["bullet_stop"]):
        return smoothstep(985.0, float(EV["bullet_stop"]), ff)
    return 1.0


def xray_weight_at(f: float) -> float:
    """Circular optical X-ray portal visibility across `xray_start=786..xray_end=960`."""
    ff = float(f)
    return clamp01(smoothstep(782.0, 788.0, ff) * (1.0 - smoothstep(958.0, 966.0, ff)))


def is_rewind_frame(f: float) -> bool:
    return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])


def gun_slide_recoil(f: float) -> float:
    """ZEV/TTI Glock 9mm slide blowback travel (m) on `shot1_fire=2` and `shot2_fire=740`."""
    ff = float(f)
    for f0 in (2.0, float(EV["shot2_fire"])):
        fp, fe = f0 + 3.0, f0 + 24.0
        if f0 <= ff < fe:
            return -0.036 * (1.0 - (1.0 - clamp01((ff - f0) / (fp - f0))) ** 3.5) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 8.0, Y_MUZZLE, Y_MUZZLE + 0.180),
    (8.0, 74.0, Y_MUZZLE + 0.180, -0.520),
    (74.0, 132.0, -0.520, Y_POCKET_DECK),
    (132.0, 166.0, Y_POCKET_DECK, Y_POCKET_DECK + 0.240),
    (166.0, 258.0, -0.340, FIVE_DECK_YS[0]),
    (258.0, 286.0, FIVE_DECK_YS[0], FIVE_DECK_YS[1]),
    (286.0, 314.0, FIVE_DECK_YS[1], FIVE_DECK_YS[2]),
    (314.0, 342.0, FIVE_DECK_YS[2], FIVE_DECK_YS[3]),
    (342.0, 370.0, FIVE_DECK_YS[3], FIVE_DECK_YS[4]),
    (370.0, 392.0, FIVE_DECK_YS[4], 0.960),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (396.0, 418.0, 0.960, FIVE_DECK_YS[0]),
    (418.0, 444.0, FIVE_DECK_YS[0], -0.450),
    (444.0, 462.0, -0.450, Y_MUZZLE),
)
_SHOT2_AIR_V = (Y_STACK_FRONT - Y_MUZZLE) / float(EV["stack_entry"] - EV["shot2_fire"])
_FRICTION_DRAG_POW = 1.72


def _bullet_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0:
        return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 396.0:
        return 0.960
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1:
            return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 468.0:
        return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(462.0, 468.0, ff))
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["stack_entry"]), float(EV["bullet_stop"])
    if ff < f_s2:
        return Y_BULLET_CHAMBER
    if ff <= f_ent:
        return Y_MUZZLE + _SHOT2_AIR_V * (ff - f_s2)
    if ff <= f_stp:
        u = clamp01((ff - f_ent) / (f_stp - f_ent))
        return Y_STACK_FRONT + (Y_BULLET_STOP - Y_STACK_FRONT) * (1.0 - (1.0 - u) ** _FRICTION_DRAG_POW)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3:
    """Deterministic world-space 9mm FMJ bullet nose position `(0.0, y, Z_LINE)`."""
    return (0.0, _bullet_y_at(f), Z_LINE)


def bullet_visible_at(f: float) -> bool:
    """Bullet visible across Shot 1 + Rewind (`f2..462`) and Shot 2 + Stop/Relief (`f740..1222`)."""
    ff = float(f)
    return (2.0 <= ff <= float(EV["rewind_end"])) or (float(EV["shot2_fire"]) <= ff <= float(BEATS["6A_HERO_RELIEF"][1]))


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

    if ff <= 74.0:  # 1A: ZEV/TTI Glock 9mm macro live-fire + GOYAL S MO embossed slide (unclipped muzzle plume)
        u = (ff - 1.0) / 73.0
        k = math.exp(-(ff - 2.0) * 0.42) * math.sin((ff - 2.0) * 2.5) if 2.0 <= ff <= 16.0 else 0.0
        loc = (_lerp(1.16, 1.12, u), _lerp(-1.46, -1.42, u) - 0.004 * k, _lerp(1.14, 1.15, u) + 0.005 * k)
        tgt = (0.0, _lerp(-1.148, -1.148, u), _lerp(1.115, 1.120, u) + 0.002 * k)
        return (loc, tgt, _lerp(58.0, 61.0, u), 11.0, math.dist(loc, (0.0, -1.175, 1.135)), 0.0)
    if ff <= 166.0:  # 1B: Front-3/4 hero chest pocket deck shred & flinch (full elbow & hand margin |NDC X|<=0.84)
        return _lin_cam((ff - 75.0) / 91.0, (1.10, -0.11, 1.31), (1.06, -0.06, 1.30), (0.03, 1.04, 1.24), (0.04, 1.06, 1.25), 29.5, 30.5, 5.6, 5.6, HERO_EYES_WORLD)
    if ff <= 392.0:  # 1C: Front-3/4 walnut ballistic rack (5 poker decks shredded in sequence)
        return _lin_cam((ff - 167.0) / 225.0, (1.30, -0.40, 1.26), (1.24, -0.28, 1.25), (0.0, 0.42, 1.14), (0.0, 0.46, 1.15), 31.0, 33.0, 6.3, 6.3, (0.0, 0.44, Z_LINE))
    if ff <= 468.0:  # 2: Coaxial front-3/4 rewind keeping 5-deck rack & rightmost deck inside |NDC X|<=0.84
        u = (ff - 393.0) / 75.0
        bias = 0.34 * math.sin(math.pi * clamp01((ff - 393.0) / 56.0))
        y_tgt = max(-1.140, min(0.760, by + bias - 0.060 * (u ** 1.6)))
        loc = (_lerp(1.96, 1.18, u ** 1.35), max(-1.58, min(0.10, y_tgt - 0.72)), _lerp(1.28, 1.16, u))
        tgt = (0.0, y_tgt, Z_LINE - 0.015)
        return (loc, tgt, _lerp(24.5, 42.0, u ** 1.6), 8.0, math.dist(loc, (0.0, by, Z_LINE)), -2.4 * math.sin(math.pi * u))
    if ff <= 734.0:  # 3: Elevated front-3/4 grounded 8-deck brick slamming & C-clamp tightening
        return _lin_cam((ff - 469.0) / 265.0, (0.94, -0.44, 1.62), (0.86, -0.32, 1.56), (0.0, 0.62, 1.16), (0.0, 0.64, 1.18), 32.0, 35.0, 8.0, 8.0, (0.0, 0.60, Z_LINE))
    if ff <= 784.0:  # 4A: Shot 2 -> 3/4 side-profile Bullet-Cam clearing Deck #1 cleanly
        lock_loc: Vec3 = (0.158, by - 0.184, Z_LINE + 0.042)
        lock_tgt: Vec3 = (-0.010, by + 0.018, Z_LINE - 0.008)
        if ff < 756.0:
            w, wt, u0 = smoothstep(740.0, 756.0, ff), smoothstep(742.0, 750.0, ff), clamp01((ff - 735.0) / 5.0)
            loc = _lv((_lerp(0.66, 0.64, u0), _lerp(-1.56, -1.54, u0), Z_LINE + 0.02), lock_loc, w)
            tgt = _lv((0.0, _lerp(-1.18, -1.16, u0), Z_LINE - 0.025), lock_tgt, wt)
            return (loc, tgt, _lerp(42.0, 50.0, w), _lerp(11.0, 14.0, w), math.dist(loc, (0.0, by, Z_LINE)), 0.0)
        return (lock_loc, lock_tgt, 50.0, 14.0, math.dist(lock_loc, (0.0, by, Z_LINE)), 0.0)
    if ff <= 966.0:  # 4B: Centered 111..124mm macro optical X-ray (early pull-back clears bezel at f790; f835+ locked)
        u, pb = (ff - 785.0) / 181.0, 1.0 - smoothstep(785.0, 835.0, ff)
        d_x, lens_mm = _lerp(0.680, 0.630, u) + 0.220 * pb, _lerp(116.0, 124.0, u) - 5.5 * pb
        dz = 0.06 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, _lerp(22.0, 26.0, u), d_x, 0.0)
    if ff <= 1146.0:  # 5: Tight ~22deg 3/4 macro on Decks #6..#8 friction drag & Deck #8 dead-stop bulge
        return _lin_cam((ff - 967.0) / 179.0, (0.54, 0.43, 1.21), (0.50, 0.47, 1.20), (0.0, 0.64, Z_LINE), (0.0, 0.645, Z_LINE), 54.0, 58.0, 12.0, 16.0, (0.0, Y_BULLET_STOP, Z_LINE))
    if ff <= 1222.0:  # 6A: Front-3/4 stunned relief stare behind intact clamped brick
        return _lin_cam((ff - 1147.0) / 75.0, (0.76, -0.02, 1.42), (0.70, 0.06, 1.40), (0.0, 0.96, 1.26), (0.0, 0.98, 1.27), 32.0, 34.0, 5.6, 5.6, HERO_EYES_WORLD)
    if ff <= 1332.0:  # 6B: Hero holds up crumpled 2S / 7D offsuit with embedded flattened 9mm slug
        return _lin_cam((ff - 1223.0) / 109.0, (0.68, 0.02, 1.34), (0.62, 0.08, 1.33), (0.0, 1.02, 1.32), (0.0, 1.00, 1.31), 36.0, 38.0, 6.3, 7.1, CARD_REVEAL_WORLD)
    # 6C: Deadpan fold — hero drops 2-7 offsuit face-up onto emerald poker felt & pushes away
    return _lin_cam((ff - 1333.0) / 107.0, (0.94, -0.42, 1.42), (0.88, -0.34, 1.40), (0.0, 0.96, 1.04), (0.0, 0.95, 1.03), 28.0, 30.0, 5.6, 5.6, HERO_EYES_WORLD)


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
    if ff <= 74.0: return ((-0.015, Y_GUN_REAR, 1.030), (0.015, Y_MUZZLE + 0.015, 1.175))
    if ff <= 166.0: return ((-0.120, Y_POCKET_DECK - 0.04, 1.080), (0.120, Y_HERO_TORSO + 0.08, HERO_CROWN_Z))
    if ff <= 392.0: return ((-0.080, FIVE_DECK_YS[0] - 0.02, Z_LINE - 0.07), (0.080, FIVE_DECK_YS[-1] + 0.04, Z_LINE + 0.08))
    if ff <= 468.0: return ((-0.040, by - 0.045, Z_LINE - 0.045), (0.040, by + 0.045, Z_LINE + 0.045))
    if ff <= 734.0: return ((-0.120, Y_STACK_FRONT - 0.03, Z_LINE - 0.09), (0.120, Y_STACK_BACK + 0.03, Z_LINE + 0.11))
    if ff <= 784.0:
        if ff <= 744.0: return ((-0.015, Y_GUN_REAR, 1.035), (0.015, max(Y_MUZZLE, by), 1.175))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 966.0: return ((-0.012, by - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.012, by + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1146.0: return ((-0.045, Y_STACK_FRONT + 0.06, Z_LINE - 0.055), (0.045, Y_STACK_BACK + 0.025, Z_LINE + 0.055))
    if ff <= 1222.0: return ((-0.110, Y_HERO_CHEST, 1.200), (0.110, Y_HERO_TORSO + 0.09, HERO_CROWN_Z))
    if ff <= 1332.0: return ((-0.090, 0.820, 1.160), (0.090, Y_HERO_TORSO + 0.08, HERO_CROWN_Z))
    return ((-0.120, 0.740, Z_TABLE), (0.120, Y_HERO_TORSO + 0.08, HERO_CROWN_Z))

if __name__ == "__main__":
    assert SLUG == "how-many-playing-cards-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1440
    assert N_CLAMP_DECKS == 8 and abs(Y_STACK_BACK - (Y_STACK_FRONT + CLAMP_STACK_LEN)) < 1e-9
    assert len(QA_HERO_FRAMES) == 71 and EV["bgm_resume"] - EV["bgm_silence_start"] == 18
    assert bullet_pos_at(784)[1] < Y_STACK_FRONT and abs(bullet_pos_at(1098)[1] - Y_BULLET_STOP) < 1e-6
    assert bullet_pancake_at(1098)[0] > 1.84 and bullet_pancake_at(1098)[1] < 0.59
    print(f"[p20_contract PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | 8 clamped decks [{Y_STACK_FRONT:.3f}..{Y_STACK_BACK:.3f}] | qa={len(QA_HERO_FRAMES)}")
