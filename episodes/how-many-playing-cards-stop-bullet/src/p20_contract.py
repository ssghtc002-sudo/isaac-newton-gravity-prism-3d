"""p20_contract.py — Pure-Python SSOT for S3-20 `how-many-playing-cards-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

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
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (74, 166, 285, 345, 392, 468, 734, 784, 966, 1146, 1222, 1332)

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

def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0))); return t * t * (3.0 - 2.0 * t)

def clamp_deck_y(idx: int) -> float:
    """Center Y of clamped deck `idx` (`0..7`), front-to-back."""
    return Y_STACK_FRONT + (float(max(0, min(N_CLAMP_DECKS - 1, int(idx)))) + 0.5) * DECK_THICK_CLAMP

def stack_deck_progress(idx: int, f: float) -> float:
    """Decks #1..#8 glide collinearly into the grounded steel clamp cradle (`f476..600`)."""
    t0 = float(EV["stack_start"]) + float(max(0, min(N_CLAMP_DECKS - 1, int(idx)))) * 12.0
    return smoothstep(t0, t0 + 36.0, float(f))

def stack_deck_pos_at(idx: int, f: float) -> Vec3:
    """All 8 decks slide parallel along open +X feed rail into `X=0.0` (ZERO decks behind upper jaw!)."""
    i = max(0, min(N_CLAMP_DECKS - 1, int(idx)))
    return (0.132 * (1.0 - stack_deck_progress(i, f)), clamp_deck_y(i), Z_LINE)

def clamp_compression_at(f: float) -> float:
    """Twin C-clamp jaw squeeze `0.0 -> 1.0` (`f600..636`), holding rock solid through Beat 6A."""
    return smoothstep(float(EV["stack_lock"]), float(EV["clamp_lock"]), float(f))

def clamp_stack_visible_at(f: float) -> bool:
    """8-deck clamped brick is visible Beat 3..6A and cleared cleanly for Beat 6B/6C pocket-hand reveal."""
    return float(BEATS["3_EIGHT_DECK_CLAMP"][0]) <= float(f) <= float(BEATS["6A_HERO_RELIEF"][1])

def five_decks_visible_at(f: float) -> bool:
    """5-deck Wild West test rack visible Beat 1C & Rewind (`f187..468`)."""
    return float(BEATS["1C_FIVE_DECKS_SHRED"][0]) <= float(f) <= float(BEATS["2_REWIND_TRACK"][1])

def bullet_pancake_at(f: float) -> tuple[float, float]:
    """9mm lead-slug mushrooming `(radial_scale, axial_len_scale)`: `(1.0,1.0) -> (1.85,0.58)` across clamped decks."""
    ff, f0, f1 = float(f), float(EV["stack_entry"]), float(EV["bullet_stop"])
    if ff <= f0: return (1.0, 1.0)
    w = clamp01((ff - f0) / (f1 - f0)) ** 0.78; return (_lerp(1.0, 1.85, w), _lerp(1.0, 0.58, w))

def deck8_bulge_at(f: float) -> float:
    """Deck #8 rear card (`7D`/`2S`) smooth outward bulge `0->1` (`f985..1098`), holding after dead stop."""
    ff = float(f)
    return 0.0 if ff <= 985.0 else (smoothstep(985.0, float(EV["bullet_stop"]), ff) if ff <= float(EV["bullet_stop"]) else 1.0)

def xray_weight_at(f: float) -> float:
    """Circular optical X-ray portal visibility across `xray_start=786..xray_end=960`."""
    ff = float(f); return clamp01(smoothstep(782.0, 788.0, ff) * (1.0 - smoothstep(958.0, 966.0, ff)))

def is_rewind_frame(f: float) -> bool: return float(EV["rewind_start"]) <= float(f) <= float(EV["rewind_end"])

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
    (8.0, 22.0, Y_MUZZLE + 0.180, -0.8352),
    (22.0, 74.0, -0.8352, 0.550),
    (74.0, 132.0, 0.550, Y_POCKET_DECK),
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


def bullet_hero_scale_at(f: float) -> float:
    """S3-01 V38 1.38x macro scale in open-air Bullet-Cam, Beat 1C-b penetration & Rewind; exact 1.00x in X-ray & stop."""
    return SBC.v38_bullet_hero_scale(f, [(2, 74), (286, 345), (393, 468), (740, 784)], hero_scale=1.38)


_IMPACT_SHAKES: tuple[tuple[float, float], ...] = (
    (float(EV["deck1_hit"]), 0.0055),
    (float(EV["five_deck_1"]), 0.0032), (float(EV["five_deck_3"]), 0.0038), (float(EV["five_deck_5"]), 0.0040),
    (float(EV["stack_lock"]), 0.0038), (float(EV["clamp_lock"]), 0.0050),
    (float(EV["bullet_stop"]), 0.0042),
)


def _orb_cam(
    ff: float, u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, orb: tuple[float, float, float], foc: Vec3 | None = None, roll: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orb[0], dolly_m=orb[1], arc_z=orb[2])
    dl, dt = SBC.v38_damped_shakes(ff, _IMPACT_SHAKES)
    loc = (loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2])
    tgt = (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2])
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """11-beat 9:16 V38 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))
    by = _bullet_y_at(ff)

    if ff <= 74.0:  # 1A: Zero-gap V38 Glock fire (f1..12) -> 10f whip (f12..22) -> Rear-3/4 Hero Bullet-Cam Chase (f22..74)
        return SBC.v38_shot1_cam_blend(ff, (1.16, -1.46, 1.14), (0.0, -1.148, 1.115), 58.0, 11.0, bullet_pos_at, 74, f_fire=2, f_whip0=12, f_whip1=22, fstop_bc=6.6)
    if ff <= 166.0:  # 1B: Dynamic orbit-dolly hero pocket deck shred & flinch (full elbow & hand margin |NDC X|<=0.84)
        return _orb_cam(ff, (ff - 75.0) / 91.0, (1.10, -0.11, 1.31), (1.06, -0.06, 1.30), (0.03, 1.04, 1.24), (0.04, 1.06, 1.25), 29.5, 30.5, 5.6, 5.6, (7.5, 0.14, 0.020), HERO_EYES_WORLD)
    if ff <= 285.0:  # 1C-a: Sweeping orbital dolly establishing 5-deck walnut rack & Deck #1 hit (f258)
        return _orb_cam(ff, (ff - 167.0) / 118.0, (1.30, -0.40, 1.26), (1.26, -0.32, 1.25), (0.0, 0.42, 1.14), (0.0, 0.44, 1.15), 31.0, 32.5, 6.3, 6.3, (7.5, 0.14, 0.018), (0.0, 0.44, Z_LINE))
    if ff <= 345.0:  # 1C-b: Dynamic front-3/4 penetration close-up catching 9mm bullet bursting cleanly out of Deck #3 (f314!)
        u = (ff - 286.0) / 59.0
        return _orb_cam(ff, u, (0.64, 0.62, 1.20), (0.60, 0.72, 1.19), (0.0, by + 0.008, Z_LINE - 0.004), (0.0, by + 0.008, Z_LINE - 0.004), 45.0, 47.0, 18.0, 18.0, (5.0, 0.06, 0.010), (0.0, by + 0.008, Z_LINE))
    if ff <= 392.0:  # 1C-c: Hero wide-medium pullout showing all 5 shattered decks & flat settled cards (sub_0360/f370)
        return _orb_cam(ff, (ff - 346.0) / 46.0, (1.28, -0.34, 1.26), (1.25, -0.28, 1.25), (0.0, 0.44, 1.14), (0.0, 0.46, 1.15), 31.5, 32.5, 6.3, 6.3, (5.5, 0.10, 0.015), (0.0, 0.44, Z_LINE))
    if ff <= 468.0:  # 2: Banked -4.5deg coaxial rewind — ALL 5 decks + BOTH rack legs inside |NDC X|<=0.86 at f396!
        u = (ff - 393.0) / 75.0
        w_tr = smoothstep(398.0, 464.0, ff)
        y_tgt = _lerp(0.515, max(-1.140, min(0.680, by + 0.04)), w_tr)
        t_396 = 1.0 - smoothstep(396.0, 415.0, ff)
        loc = (_lerp(1.74, 1.06, u ** 1.25), max(-1.58, min(0.02, y_tgt - 0.56)), _lerp(1.24, 1.16, u) - 0.02 * t_396)
        tgt = (0.0, y_tgt, Z_LINE - 0.015 - 0.008 * t_396)
        return (loc, tgt, _lerp(27.5, 42.5, u ** 1.45) + 1.5 * t_396, 8.0, math.dist(loc, (0.0, by, Z_LINE)), SBC.v38_rewind_bank_deg(ff, 393, 468, -4.5))
    if ff <= 734.0:  # 3: Heroic 4-post clamp dolly — vise base strictly above Y=1470 subtitle & chip tray unchopped!
        return _orb_cam(ff, (ff - 469.0) / 265.0, (1.06, -0.38, 1.40), (1.00, -0.28, 1.32), (0.02, 0.59, 0.99), (0.0, 0.59, 0.96), 31.0, 34.5, 8.0, 8.0, (7.5, 0.16, 0.018), (0.0, 0.60, Z_LINE))
    if ff <= 784.0:  # 4A: Shot 2 f742 Glock fire -> 10f whip -> Rear-3/4 Bullet-Cam (slight nudge clears sconce tangent!)
        u0 = clamp01((ff - 735.0) / 5.0)
        g_loc = (_lerp(0.66, 0.64, u0), _lerp(-1.56, -1.54, u0), Z_LINE + 0.02)
        g_tgt = (0.0, _lerp(-1.18, -1.16, u0), Z_LINE - 0.025)
        return SBC.v38_shot2_cam_blend(ff, g_loc, g_tgt, 42.0, 11.0, bullet_pos_at, EV["shot2_fire"], f_whip_delay=6, whip_frames=10, side_off=0.056, up_off=0.032)
    if ff <= 966.0:  # 4B: Centered 111..124mm macro optical X-ray (early pull-back clears bezel at f790; f835+ locked)
        u, pb = (ff - 785.0) / 181.0, 1.0 - smoothstep(785.0, 835.0, ff)
        d_x, lens_mm = _lerp(0.680, 0.630, u) + 0.220 * pb, _lerp(116.0, 124.0, u) - 5.5 * pb
        dz = 0.06 * d_x * ((SENSOR_H_MM * 0.5) / lens_mm)
        return ((d_x, by, Z_LINE - dz), (0.0, by, Z_LINE - dz), lens_mm, _lerp(22.0, 26.0, u), d_x, 0.0)
    if ff <= 1146.0:  # 5: Tight ~22deg orbital macro on Decks #6..#8 friction drag & Deck #8 dead-stop bulge
        return _orb_cam(ff, (ff - 967.0) / 179.0, (0.54, 0.43, 1.21), (0.50, 0.47, 1.20), (0.0, 0.64, Z_LINE), (0.0, 0.645, Z_LINE), 54.0, 58.0, 12.0, 16.0, (8.0, 0.14, 0.018), (0.0, Y_BULLET_STOP, Z_LINE))
    if ff <= 1222.0:  # 6A: Tight chest-up hero relief over intact 8-deck clamped brick (crown <= +0.72, lush bokeh)
        return _orb_cam(ff, (ff - 1147.0) / 75.0, (0.44, -0.32, 1.38), (0.38, -0.24, 1.37), (0.0, 0.94, 1.21), (0.0, 0.96, 1.22), 54.0, 56.0, 3.6, 3.6, (5.0, 0.12, 0.015), HERO_EYES_WORLD)
    if ff <= 1332.0:  # 6B: Chest-up hero pinching 7S/2D — f/5.6 deep focus racked midway->eyes so pupils+cards BOTH crisp!
        w_e = smoothstep(1248.0, 1278.0, ff)
        foc_6b = _lv(_lv(CARD_REVEAL_WORLD, HERO_EYES_WORLD, 0.58), HERO_EYES_WORLD, w_e)
        return _orb_cam(ff, (ff - 1223.0) / 109.0, (0.44, -0.22, 1.36), (0.38, -0.16, 1.35), (0.0, 0.98, 1.24), (0.0, 0.97, 1.24), 52.0, 54.5, 5.6, 5.8, (5.5, 0.12, 0.015), foc_6b)
    # 6C: Tight waist-up deadpan fold over emerald poker felt — zero exposed pants/shoes, crown <= +0.76
    return _orb_cam(ff, (ff - 1333.0) / 107.0, (0.44, -0.64, 1.41), (0.38, -0.58, 1.40), (0.0, 0.94, 1.03), (0.0, 0.95, 1.04), 39.0, 41.0, 4.0, 4.2, (5.5, 0.12, 0.015), HERO_EYES_WORLD)


camera_pose = camera_pose_tuple

def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}

def dof_dist_at(f: float) -> float: return camera_pose_tuple(f)[4]
def dof_fstop_at(f: float) -> float: return camera_pose_tuple(f)[3]
def focus_distance_at(f: float, cam_loc: Vec3, tgt: Vec3) -> float: return camera_pose_tuple(f)[4]

def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff, by, sc_b = float(f), _bullet_y_at(f), bullet_hero_scale_at(f)
    hr, hl = BULLET_RAD * sc_b, 0.5 * BULLET_LEN * sc_b
    if ff <= 74.0:
        if ff <= 18.0: return ((-0.015, Y_GUN_REAR, 1.030), (0.015, Y_MUZZLE + 0.015, 1.175))
        return ((-hr, by - hl, Z_LINE - hr), (hr, by + hl, Z_LINE + hr))
    if ff <= 166.0: return ((-0.120, Y_POCKET_DECK - 0.04, 1.080), (0.120, Y_HERO_TORSO + 0.08, HERO_CROWN_Z))
    if ff <= 392.0:
        if 286.0 <= ff <= 345.0: return ((-0.040, by - 0.08, Z_LINE - 0.055), (0.040, by + 0.08, Z_LINE + 0.055))
        return ((-0.080, FIVE_DECK_YS[0] - 0.02, Z_LINE - 0.07), (0.080, FIVE_DECK_YS[-1] + 0.04, Z_LINE + 0.08))
    if ff <= 468.0: return ((-0.040, by - 0.045, Z_LINE - 0.045), (0.040, by + 0.045, Z_LINE + 0.045))
    if ff <= 734.0: return ((-0.120, Y_STACK_FRONT - 0.03, Z_LINE - 0.09), (0.120, Y_STACK_BACK + 0.03, Z_LINE + 0.11))
    if ff <= 784.0:
        if ff <= 746.0: return ((-0.015, Y_GUN_REAR, 1.035), (0.015, max(Y_MUZZLE, by), 1.175))
        return ((-hr, by - hl, Z_LINE - hr), (hr, by + hl, Z_LINE + hr))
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
    assert abs(bullet_hero_scale_at(42) - 1.38) < 1e-6 and abs(bullet_hero_scale_at(860) - 1.0) < 1e-6
    print(f"[p20_contract PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | 8 clamped decks [{Y_STACK_FRONT:.3f}..{Y_STACK_BACK:.3f}] | qa={len(QA_HERO_FRAMES)}")
