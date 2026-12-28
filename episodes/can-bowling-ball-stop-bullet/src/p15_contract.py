"""p15_contract.py — Pure-Python V38 SSOT for S3-15 `can-bowling-ball-stop-bullet` (ZERO bpy, <= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_bullet_cinema as SBC  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "can-bowling-ball-stop-bullet"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1440, 24.00, 1080, 1920
AUDIO_VERSION = "v1"
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Bowling Alley Lane, GOYAL S MO Glock 9mm, 5.56mm M4 Rifle & USBC 15-lb Bowling Ball Geometry
Z_FLOOR, Z_LINE = 0.000, 1.240  # Chest-shield firing line height (m)
LANE_HALF_W, GUTTER_OUTER_X = 0.527, 0.762  # Regulation 41.5 in maple lane + gutters
Y_MUZZLE_9MM = -1.350
GLOCK_ROOT_POS: Vec3 = (0.0, Y_MUZZLE_9MM - 0.077, Z_LINE - 0.048)  # Muzzle +X rot +90 deg Z -> +Y
GLOCK_ROOT_ROT_Z_DEG = 90.0
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.533, Y_MUZZLE_9MM - 0.025
BRAND_TEXT, BRAND_HALF_Y = "GOYAL S MO", 0.030
BRAND_POS: Vec3 = (0.0093, -1.421, Z_LINE - 0.0005)
Y_MUZZLE_RIFLE, Y_RIFLE_REAR = -1.350, -2.080
RIFLE_ROOT_POS: Vec3 = (0.0, -1.720, Z_LINE - 0.025)
BULLET_LEN = BULLET9_LEN = 0.0155
BULLET_RAD = BULLET9_RAD = 0.00451   # 9x19mm FMJ
BULLET556_LEN, BULLET556_RAD = 0.0230, 0.00285  # 5.56x45mm M193 spitzer

BALL_RAD = 0.10915  # Regulation USBC 218.3 mm diameter 15-lb bowling ball
BALL_SHELL_THICK = 0.014
BALL_CORE_RAD = BALL_RAD - BALL_SHELL_THICK  # 95.15 mm dense resin core radius
Y_BALL_CENTER = 0.780
Y_BALL_FRONT = Y_BALL_CENTER - BALL_RAD  # 0.67085 m
Y_BALL_BACK = Y_BALL_CENTER + BALL_RAD   # 0.88915 m
Z_BALL_TOP = Z_LINE + BALL_RAD           # 1.34915 m (hero eyes at 1.560m peek 21cm above ball!)
BALL_CENTER_WORLD: Vec3 = (0.0, Y_BALL_CENTER, Z_LINE)
Y_9MM_STOP = Y_BALL_FRONT + 0.064        # 0.73485 m: dead stop inside dense resin core!
XRAY_LENS_RAD, XRAY_CAM_SIDE = 0.088, 1

# Hero Standing Behind Bowling Ball Shield (faces -Y toward shooter/camera)
Y_HERO_PELVIS, Y_HERO_FACE = 1.180, 1.060
HERO_EYES_WORLD: Vec3 = (0.0, Y_HERO_FACE, 1.560)
HERO_NOSE_WORLD: Vec3 = (0.0, Y_HERO_FACE - 0.022, 1.515)
HERO_HEAD_CENTER: Vec3 = (0.0, 1.150, 1.568)
HERO_CROWN_Z = 1.695
HERO_CROWN_WORLD: Vec3 = (0.0, 1.150, HERO_CROWN_Z)

# Pin Deck & 7-10 Split (Regulation 36 in = 0.914 m back-row spread, 381 mm tall maple pins)
Y_PIN_DECK = 8.200
PIN_HEIGHT, PIN_RAD = 0.381, 0.060
PIN7_POS: Vec3 = (-0.457, Y_PIN_DECK, Z_FLOOR)
PIN10_POS: Vec3 = (0.457, Y_PIN_DECK, Z_FLOOR)
ALLEY_X_MIN, ALLEY_X_MAX, ALLEY_Y_MIN, ALLEY_Y_MAX = -2.40, 2.40, -3.50, 9.60

# VO-Locked V1 Event Timeline & 12-Beat 9:16 Structure (SSOT across 3D, Audio & QA)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16,
    "hero_brace": 84, "ball_hit_9mm": 234, "shell_crack": 236,
    "xray1_start": 408, "bullet9_stop": 516, "xray1_end": 552,
    "hero_relief": 536, "swap_rifle": 570, "rifle_rack": 618, "hero_dread": 660,
    "rifle_fire": 714, "brass_casing_2": 726, "rifle_cam": 730,
    "xray2_start": 918, "rifle_impact": 942, "core_fracture": 996, "xray2_end": 1044,
    "bgm_silence_start": 1044, "ball_explode": 1056, "bgm_resume": 1062,  # exact 18f = 300.0ms silence!
    "chunks_blast": 1068, "halves_land": 1170, "pins_hit": 1314, "spare_glow": 1380,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_MACRO": (1, 76),
    "1B_HERO_SHIELD": (77, 174),
    "1C_9MM_CRACK_SHELL": (175, 396),
    "2_XRAY_9MM_STOP": (397, 558),
    "3_SWAP_RIFLE": (559, 702),
    "4A_RIFLE_BLAST": (703, 768),
    "4B_MACH_BULLET_CAM": (769, 912),
    "5A_XRAY_CORE_SNAP": (913, 1044),
    "5B_BALL_CLEAVE_EXPLODE": (1045, 1188),
    "6A_HALVES_ROLL_LANE": (1189, 1284),
    "6B_SEVEN_TEN_STRIKE": (1285, 1368),
    "6C_DEADPAN_PAYOFF": (1369, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (76, 174, 396, 558, 648, 702, 768, 912, 1044, 1188, 1284, 1368)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 410,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.573, "max_end_s": 22.80,
}

_QA_EVERY_HALF_S = [f for f in range(30, TOTAL_FRAMES + 1, 30) if f not in (720, 990)]  # 46 frames
_QA_ACTION_PEAKS = [
    2, 4, 6, 110, 234, 260, 412, 470, 516, 574, 622, 652, 668, 675,
    716, 734, 820, 906, 942, 996, 1042, 1056, 1068, 1220, 1314,
]  # 25 action peaks -> 46 + 25 = 71 QA hero frames (50% slot = f675 active speech!)
QA_HERO_FRAMES: list[int] = sorted(set(_QA_EVERY_HALF_S + _QA_ACTION_PEAKS))
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 600, 1290)  # Verified active VO in subtitles.ass & QA_HERO_FRAMES!


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)

def active_weapon_at(f: float) -> str:
    """Returns `'glock'` during Beats 1A–2 and `'rifle'` from Beat 3 (`swap_rifle`) onward."""
    return "glock" if float(f) < float(BEATS["3_SWAP_RIFLE"][0]) else "rifle"

def gun_slide_recoil(f: float) -> float:
    """Glock 9mm slide blowback travel (m) on `shot1_fire=2`."""
    ff = float(f)
    if 2.0 <= ff < 28.0:
        return -0.036 * (1.0 - (1.0 - clamp01((ff - 2.0) / 3.0)) ** 3.5) if ff <= 5.0 else -0.036 * (1.0 - smoothstep(5.0, 28.0, ff))
    return 0.0

def rifle_recoil_y(f: float) -> float:
    """5.56mm rifle backward kick (m) on `rifle_fire=714`."""
    ff, f0 = float(f), float(EV["rifle_fire"])
    if f0 <= ff < f0 + 26.0:
        return -0.048 * (1.0 - (1.0 - clamp01((ff - f0) / 3.0)) ** 3.0) if ff <= f0 + 3.0 else -0.048 * (1.0 - smoothstep(f0 + 3.0, f0 + 26.0, ff))
    return 0.0

def xray_weight_at(f: float) -> float:
    """Optical X-ray portal visibility for both 9mm stop (`408..552`) and 5.56mm fracture (`918..1044`)."""
    ff = float(f)
    return clamp01(max(smoothstep(402.0, 410.0, ff) * (1.0 - smoothstep(548.0, 556.0, ff)), smoothstep(914.0, 922.0, ff) * (1.0 - smoothstep(1041.0, 1045.0, ff))))

def core_crack_weight_at(f: float) -> float:
    """Brittle radial core fracture progress (`0->1` across `rifle_impact=942 .. ball_explode=1056`)."""
    return smoothstep(float(EV["rifle_impact"]), float(EV["ball_explode"]), float(f))

def shell_crack_weight_at(f: float) -> float:
    """Outer urethane coverstock spiderweb crack progress (`0->1` across `ball_hit_9mm=234 .. 262`)."""
    return smoothstep(float(EV["ball_hit_9mm"]), float(EV["ball_hit_9mm"]) + 28.0, float(f))

def _bullet9_y_at(f: float) -> float:
    ff = float(f)
    if ff < 2.0: return Y_BULLET_CHAMBER
    if ff <= 76.0: return _lerp(Y_MUZZLE_9MM, -0.780, (ff - 2.0) / 74.0)
    if ff <= 174.0: return _lerp(-0.780, 0.240, (ff - 76.0) / 98.0)
    if ff <= float(EV["ball_hit_9mm"]): return _lerp(0.240, Y_BALL_FRONT, (ff - 174.0) / (float(EV["ball_hit_9mm"]) - 174.0))
    if ff <= float(EV["bullet9_stop"]):
        u = clamp01((ff - float(EV["ball_hit_9mm"])) / (float(EV["bullet9_stop"]) - float(EV["ball_hit_9mm"])))
        return Y_BALL_FRONT + (Y_9MM_STOP - Y_BALL_FRONT) * (1.0 - (1.0 - u) ** 2.1)
    return Y_9MM_STOP

def _bullet556_y_at(f: float) -> float:
    ff, f_fire, f_imp, f_exp = float(f), float(EV["rifle_fire"]), float(EV["rifle_impact"]), float(EV["ball_explode"])
    if ff < f_fire: return Y_MUZZLE_RIFLE - 0.04
    if ff <= 768.0: return _lerp(Y_MUZZLE_RIFLE, -0.600, (ff - f_fire) / (768.0 - f_fire))
    if ff <= 912.0: return _lerp(-0.600, 0.340, (ff - 768.0) / 144.0)
    if ff <= f_imp: return _lerp(0.340, Y_BALL_FRONT, (ff - 912.0) / (f_imp - 912.0))
    if ff <= f_exp: return _lerp(Y_BALL_FRONT, Y_BALL_CENTER + 0.055, (ff - f_imp) / (f_exp - f_imp))
    return _lerp(Y_BALL_CENTER + 0.055, 6.80, clamp01((ff - f_exp) / 110.0))

def bullet_pos_at(f: float) -> Vec3:
    """Active projectile world-space nose position `(0.0, y, Z_LINE)`."""
    ff = float(f)
    return (0.0, _bullet9_y_at(ff) if ff < float(EV["rifle_fire"]) else _bullet556_y_at(ff), Z_LINE)

def bullet_hero_scale_at(f: float) -> float:
    """1.38x iconic V38 hero macro scale in Shot-1 open-air flight (`2..76`); exact 1.00x in X-ray/stop."""
    return float(SBC.v38_bullet_hero_scale(float(f), [(2, 76)], hero_scale=1.38))

def bullet556_hero_scale_at(f: float) -> float:
    """1.30x macro hero scale for 5.56mm spitzer in Shot-2 open-air flight (`714..912`); exact 1.00x in X-ray."""
    return float(SBC.v38_bullet_hero_scale(float(f), [(714, 912)], hero_scale=1.30))

def bullet_visible_at(f: float) -> bool:
    ff = float(f)
    return (2.0 <= ff <= 558.0) or (float(EV["rifle_fire"]) <= ff <= 1120.0)

def ball_intact_at(f: float) -> bool:
    """Whole ball visible until `ball_explode=1056`, then replaced seamlessly by Left/Right halves."""
    return float(f) < float(EV["ball_explode"])


def ball_half_pos_at(side: int, f: float) -> Vec3:
    """Deterministic position of cleaved Left (`side=-1`) & Right (`side=+1`) hemispheres hitting 7-10 split!"""
    s = -1.0 if side < 0 else 1.0
    ff, f_exp, f_land, f_pin = float(f), float(EV["ball_explode"]), float(EV["halves_land"]), float(EV["pins_hit"])
    if ff < f_exp:
        return (s * 0.002, Y_BALL_CENTER, Z_LINE)
    if ff <= f_land:  # Instant cleave gap at f1056 -> explosive arc down onto oiled maple lane
        u = clamp01((ff - f_exp) / (f_land - f_exp))
        x = s * _lerp(0.042, 0.255, u ** 0.72)
        y = _lerp(Y_BALL_CENTER + 0.016, 3.05, u)
        z = _lerp(Z_LINE + 0.012, BALL_RAD, u * u) + 0.16 * math.sin(math.pi * u)
        return (x, y, max(BALL_RAD, z))
    if ff <= f_pin:  # Tumbling roll down lane directly into 7-pin (-0.457) & 10-pin (+0.457)!
        u = clamp01((ff - f_land) / (f_pin - f_land))
        return (s * _lerp(0.255, 0.457, smoothstep(0.0, 1.0, u)), _lerp(3.05, Y_PIN_DECK, u), BALL_RAD)
    u2 = clamp01((ff - f_pin) / 54.0)
    return (s * _lerp(0.457, 0.340, u2), _lerp(Y_PIN_DECK, Y_PIN_DECK + 0.72, u2), BALL_RAD)


def pin_knock_progress_at(f: float) -> float:
    """Simultaneous 7-pin & 10-pin knockdown progress (`0->1` across `pins_hit=1314..1362`)."""
    return smoothstep(float(EV["pins_hit"]), float(EV["pins_hit"]) + 48.0, float(f))


_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (float(EV["ball_hit_9mm"]), 0.008), (float(EV["bullet9_stop"]), 0.005),
    (float(EV["rifle_impact"]), 0.005), (float(EV["core_fracture"]), 0.006),
    (float(EV["ball_explode"]), 0.015), (float(EV["pins_hit"]), 0.012),
)


def _add3(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def _orbit_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, odeg: float, dm: float, az: float,
    foc: Vec3 | None = None, roll: float = 0.0, shake_f: float = 0.0,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=odeg, dolly_m=dm, arc_z=az)
    if shake_f > 0.0:
        dl, dt = SBC.v38_damped_shakes(shake_f, _SHAKE_EVENTS)
        loc, tgt = _add3(loc, dl), _add3(tgt, dt)
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """12-beat V38 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff = max(1.0, min(float(TOTAL_FRAMES), float(f)))

    if ff <= 76.0:  # 1A: f1..12 punchy Glock fire + k1 -> f12..20 whip -> f20..76 SBC V2.1 wide 31mm Hero Bullet-Cam
        return SBC.v38_shot1_cam_blend(
            ff, (0.96, -1.82, 1.23), (0.0, -1.43, 1.205), 62.0, 11.0, bullet_pos_at, 76,
            f_fire=2, f_whip0=12, f_whip1=20, lens_bc=31.0, fstop_bc=5.6, side_off=0.049, back_off=0.146, up_off=0.018,
        )
    if ff <= 174.0:  # 1B: Sweeping front-3/4 waist-up orbit-dolly around hero gripping pearl bowling ball shield
        return _orbit_cam((ff - 77.0) / 97.0, (1.12, -0.40, 1.45), (1.06, -0.32, 1.44), (0.0, 0.90, 1.33), (0.0, 0.92, 1.34), 37.5, 39.2, 5.6, 5.6, 8.0, 0.16, 0.020, HERO_EYES_WORLD)
    if ff <= 396.0:  # 1C: Orbiting coverstock macro + impact shake as 9mm cracks outer shell (f234)
        return _orbit_cam((ff - 175.0) / 221.0, (0.78, 0.04, 1.30), (0.70, 0.14, 1.29), (0.0, 0.76, 1.24), (0.0, 0.77, 1.24), 36.0, 39.0, 8.0, 8.0, 10.5, 0.20, 0.024, (0.0, Y_BALL_FRONT, Z_LINE), shake_f=ff)
    if ff <= 558.0:  # 2: Circular X-ray orbit-push + damped stop shake as dense core halts 9mm (f516)
        return _orbit_cam((ff - 397.0) / 161.0, (1.00, Y_BALL_CENTER, Z_LINE), (0.93, Y_BALL_CENTER, Z_LINE), (0.0, Y_BALL_CENTER, Z_LINE), (0.0, Y_BALL_CENTER, Z_LINE), 58.0, 62.0, 16.0, 18.0, 7.5, 0.16, 0.018, (0.0, Y_9MM_STOP, Z_LINE), shake_f=ff)
    if ff <= 702.0:  # 3: Swap Glock for 5.56mm M4 rifle (f559..648) -> hard cut f648 -> hero dread reaction (f649..702)
        if ff <= 648.0:
            return _lin_cam((ff - 559.0) / 89.0, (2.14, -2.06, 1.33), (2.02, -1.94, 1.31), (0.0, -1.71, 1.22), (0.0, -1.70, 1.22), 36.0, 38.5, 2.0, 2.0, RIFLE_ROOT_POS)
        return _lin_cam((ff - 649.0) / 53.0, (0.64, 0.14, 1.60), (0.58, 0.22, 1.59), (0.0, 1.06, 1.50), (0.0, 1.06, 1.51), 46.0, 50.0, 4.0, 4.0, HERO_EYES_WORLD)
    if ff <= 912.0:  # 4A->4B: Full-frame M4 blast (f714/f716, |NDC X|<=0.86) + k2 -> 10f whip -> locked 32mm 5.56mm Bullet-Cam!
        u0 = clamp01((ff - 703.0) / 18.0)
        return SBC.v38_shot2_cam_blend(
            ff, (_lerp(1.88, 1.82, u0), _lerp(-1.98, -1.94, u0), Z_LINE + 0.05),
            (0.0, _lerp(-1.67, -1.65, u0), Z_LINE - 0.015), 32.0, 11.0, bullet_pos_at,
            f_fire=int(EV["rifle_fire"]), f_whip_delay=7, whip_frames=10,
            lens_bc=32.0, fstop_bc=5.6, side_off=0.052, back_off=0.148, up_off=0.018,
        )
    if ff <= 1044.0:  # 5A: Macro in-place X-ray orbit-dolly + fracture impact shakes (f942, f996)
        return _orbit_cam((ff - 913.0) / 131.0, (0.98, Y_BALL_CENTER, Z_LINE), (0.91, Y_BALL_CENTER, Z_LINE), (0.0, Y_BALL_CENTER, Z_LINE), (0.0, Y_BALL_CENTER, Z_LINE), 60.0, 64.0, 16.0, 18.0, 7.5, 0.15, 0.018, BALL_CENTER_WORLD, shake_f=ff)
    if ff <= 1188.0:  # 5B: Money-Shot ball cleaves clean in half (f1056) with sweeping orbit + damped blast shake!
        sh = math.exp(-(ff - 1056.0) * 0.26) * math.sin((ff - 1056.0) * 2.2) if 1056.0 <= ff <= 1086.0 else 0.0
        return _orbit_cam((ff - 1045.0) / 143.0, (1.42, -0.52, 1.45), (1.62, -0.34, 1.48), (0.0, 0.92, 1.32), (0.0, 1.24, 1.22), 30.0, 25.0, 6.3, 6.3, 8.0, 0.16, 0.022, BALL_CENTER_WORLD, roll=1.5 * sh, shake_f=ff)
    if ff <= 1284.0:  # 6A: Low dynamic chase cam tracking both spinning halves diverging down oiled lane
        yh = ball_half_pos_at(1, ff)[1]
        loc, tgt = (0.0, yh - 2.38, 0.62), (0.0, yh + 1.40, 0.32)
        return (loc, tgt, _lerp(26.0, 29.0, (ff - 1189.0) / 95.0), 8.0, math.dist(loc, (0.0, yh, BALL_RAD)), 0.0)
    if ff <= 1368.0:  # 6B: Pin-deck sweeping arc + damped 7-10 split strike shake (f1314)!
        return _orbit_cam((ff - 1285.0) / 83.0, (0.0, 5.10, 0.74), (0.0, 5.35, 0.70), (0.0, Y_PIN_DECK, 0.26), (0.0, Y_PIN_DECK, 0.28), 26.0, 29.0, 8.0, 8.0, 8.5, 0.22, 0.024, (0.0, Y_PIN_DECK, 0.20), shake_f=ff)
    # 6C: Pulled-back (~25%) waist-up victory payoff orbit-push (both raised elbows & fists cleanly inside |NDC X| <= 0.84!)
    return _orbit_cam((ff - 1369.0) / 71.0, (0.24, -0.34, 1.52), (0.20, -0.26, 1.51), (0.006, 1.06, 1.44), (0.010, 1.06, 1.45), 38.0, 40.0, 2.6, 2.4, 4.5, 0.08, 0.010, HERO_EYES_WORLD)


camera_pose = camera_pose_tuple


def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}


def dof_dist_at(f: float) -> float: return camera_pose_tuple(f)[4]
def dof_fstop_at(f: float) -> float: return camera_pose_tuple(f)[3]


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff, by = float(f), bullet_pos_at(f)[1]
    if ff <= 12.0:
        return ((-0.015, Y_GUN_REAR, 1.120), (0.015, Y_MUZZLE_9MM + 0.015, 1.265))
    if ff <= 76.0:
        sc = bullet_hero_scale_at(ff)
        r9, l9 = BULLET9_RAD * sc, BULLET9_LEN * sc
        return ((-r9, by - l9, Z_LINE - r9), (r9, by, Z_LINE + r9))
    if ff <= 174.0:
        return ((-0.160, Y_BALL_FRONT, 1.100), (0.160, 1.220, HERO_CROWN_Z))
    if ff <= 396.0:
        return ((-BALL_RAD, Y_BALL_FRONT, Z_LINE - BALL_RAD), (BALL_RAD, Y_BALL_BACK, Z_LINE + BALL_RAD))
    if ff <= 558.0:
        return ((-0.025, Y_BALL_CENTER - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.025, Y_BALL_CENTER + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 648.0:
        return ((-0.045, Y_RIFLE_REAR, 1.100), (0.045, Y_MUZZLE_RIFLE + 0.02, 1.320))
    if ff <= 702.0:
        return ((-0.105, 1.020, 1.400), (0.105, 1.240, HERO_CROWN_Z))
    if ff <= 720.0:
        return ((-0.045, Y_RIFLE_REAR, 1.100), (0.045, Y_MUZZLE_RIFLE + 0.02, 1.320))
    if ff <= 912.0:
        sc5 = bullet556_hero_scale_at(ff)
        r5, l5 = BULLET556_RAD * sc5, BULLET556_LEN * sc5
        return ((-r5, by - l5, Z_LINE - r5), (r5, by, Z_LINE + r5))
    if ff <= 1044.0:
        return ((-0.025, Y_BALL_CENTER - XRAY_LENS_RAD, Z_LINE - XRAY_LENS_RAD), (0.025, Y_BALL_CENTER + XRAY_LENS_RAD, Z_LINE + XRAY_LENS_RAD))
    if ff <= 1188.0:
        lh, rh = ball_half_pos_at(-1, ff), ball_half_pos_at(1, ff)
        return ((min(lh[0], -0.18), Y_BALL_FRONT, max(min(lh[2], 1.05), 0.82)), (max(rh[0], 0.18), min(max(rh[1], 1.22), 1.95), HERO_CROWN_Z))
    if ff <= 1284.0:
        lh, rh = ball_half_pos_at(-1, ff), ball_half_pos_at(1, ff)
        return ((lh[0] - BALL_RAD, lh[1] - BALL_RAD, 0.0), (rh[0] + BALL_RAD, rh[1] + BALL_RAD, BALL_RAD * 2.0))
    if ff <= 1368.0:
        return ((PIN7_POS[0] - PIN_RAD, Y_PIN_DECK - 0.15, 0.0), (PIN10_POS[0] + PIN_RAD, Y_PIN_DECK + 0.15, PIN_HEIGHT))
    return ((-0.105, 1.020, 1.400), (0.105, 1.240, HERO_CROWN_Z))


if __name__ == "__main__":
    assert SLUG == "can-bowling-ball-stop-bullet" and FPS == 60 and TOTAL_FRAMES == 1440 and AUDIO_VERSION == "v1"
    assert len(QA_HERO_FRAMES) == 71 and EV["bgm_resume"] - EV["bgm_silence_start"] == 18  # exact 300.0ms silence
    assert abs(bullet_hero_scale_at(42) - 1.38) < 1e-4 and abs(bullet_hero_scale_at(516) - 1.00) < 1e-4
    assert HERO_EYES_WORLD[2] > Z_BALL_TOP + 0.18 and abs(Y_9MM_STOP - (Y_BALL_FRONT + 0.064)) < 1e-6
    assert bullet_pos_at(912)[1] < Y_BALL_FRONT - 0.30 and abs(ball_half_pos_at(-1, EV["pins_hit"])[0] - PIN7_POS[0]) < 1e-6
    assert abs(ball_half_pos_at(1, EV["pins_hit"])[0] - PIN10_POS[0]) < 1e-6
    print(f"[p15_contract V38 PASS] {SLUG} | {TOTAL_FRAMES}f ({DURATION_S:.2f}s) | qa={len(QA_HERO_FRAMES)} | sil=300ms")
