"""p24_contract.py — Pure-Python V7 SSOT for S3-24 `how-many-coins-stop-bullet` (ZERO bpy; <= 325L)."""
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

SLUG = EPISODE_SLUG = "how-many-coins-stop-bullet"
AUDIO_VERSION = "v7"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1236, 20.60, 1080, 1920
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # 1241 (> TOTAL_FRAMES: zero final-frame pop!)

# Armored US Mint Vault Room, Counting Desk & Exact Collinear Ballistic Axis (<= 0.001 mm ray error)
ROOM_BOUNDS: tuple[float, float, float, float, float, float] = (-2.40, 2.40, -2.50, 2.40, 0.00, 2.90)
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = ROOM_BOUNDS
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.25, 2.15, 0.45, 2.55
Z_TABLE, Z_LINE, Y_MUZZLE = 0.880, 1.150, -0.960
Y_BULLET_CHAMBER = Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0155, 0.00902, 0.00451

# Verified US Quarter Dimensions (24.26 mm x 1.75 mm, 119 edge reeds, 30 coins = 52.5 mm = $7.50)
COIN_DIAM, COIN_RAD, COIN_THICK, COIN_REEDS, N_COINS = 0.02426, 0.01213, 0.00175, 119, 30
STACK_LEN = N_COINS * COIN_THICK
Y_COIN1 = -0.020
Y_SINGLE_FRONT, Y_SINGLE_BACK = Y_COIN1 - 0.5 * COIN_THICK, Y_COIN1 + 0.5 * COIN_THICK
Y_STACK_FRONT = -0.0500
Y_STACK_BACK = Y_STACK_FRONT + STACK_LEN  # +0.00250 m
Y_STACK_MID = 0.5 * (Y_STACK_FRONT + Y_STACK_BACK)  # -0.02375 m
# Bullet center stops 6.8mm inside Coin #30 so flattened nose arrests DEAD INSIDE Coin #29-#30 pocket!
Y_BULLET_STOP = Y_STACK_BACK - 0.0068  # -0.00430 m
Y_SHOT1_END = 0.480  # Zips cleanly off right edge before f=178->179 cut!

ACT1_MUZZLE_POS: Vec3 = (0.0, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS: Vec3 = (0.0, Y_COIN1, Z_LINE)
ACT1_MUZZLE_DIR: Vec3 = (0.0, 1.0, 0.0)
MUZZLE_POS, TARGET_POS = ACT1_MUZZLE_POS, ACT1_TARGET_POS

# Veteran Salt-and-Pepper Hero standing safely on +X behind desk -> ZERO torso crop in f=1..1054!
HERO_ROOT_POS: Vec3 = (0.62, 0.78, 0.015)
HERO_EYES_WORLD: Vec3 = (0.62, 0.650, 1.657)
HERO_HEAD_CENTER: Vec3 = (0.62, 0.734, 1.680)
HERO_CROWN_WORLD: Vec3 = (0.62, 0.734, 1.795)
PAYOFF_CONE_POS: Vec3 = (0.575, 0.490, 1.460)

# VO-Locked V7 Event Timeline (synced 1:1 with audio/output/voice_manifest.json & audio/gen_sfx.py)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "brass_casing_1": 16, "bullet_cam_1": 22,
    "coin1_hit": 116, "coin1_exit": 134, "coin1_spin": 216,
    "rewind_start": 316, "rewind_end": 364,
    "stack_start": 370, "clamp_lock": 468,
    "shot2_fire": 481, "brass_casing_2": 495, "bullet_cam_2": 499,
    "teardown_start": 526, "coin_cup_peak": 702, "slug_flatten_peak": 864, "teardown_end": 960,
    "bgm_silence_start": 989, "bullet_stop": 1001, "bgm_resume": 1007,  # exact 18f = 300ms silence
    "hero_relief": 1056,
    "headshot_fire": 1164, "headshot_impact": 1168, "headshot_exit": 1172,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_BULLET_CAM": (1, 78),
    "1B_SINGLE_COIN_STAKES": (79, 178),
    "1C_FOIL_SPIN_EXIT": (179, 315),
    "2A_REWIND_BANK": (316, 369),
    "2B_CLAMP_30_STACK": (370, 478),
    "3A_SHOT2_BULLET_CAM": (479, 525),
    "3B1_CNC_ENTRY_SIDE": (526, 738),
    "3B2_CNC_CUPPING_3Q": (739, 960),
    "4_COIN30_DEAD_STOP": (961, 1054),
    "5A_HERO_CONE_REVEAL": (1055, 1163),
    "5B_SHOCK_HEADSHOT": (1164, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 178, 315, 369, 478, 525, 738, 960, 1054, 1163)
HERO_WINDOWS: tuple[tuple[int, int], ...] = (BEATS["5A_HERO_CONE_REVEAL"], BEATS["5B_SHOCK_HEADSHOT"])

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 400,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.562, "max_end_s": 19.38,
}
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 750, 1095)
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES, cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)

# Clear lower eyelids (CheekSquint=0, EyeWide>=0.28) across relief/smirk beats!
_SMIRK_LIDS = {"lid": -2.2, "facs": {"FACS_EyeWide_L": 0.28, "FACS_EyeWide_R": 0.28, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}}
HERO_EXPR_BEATS: tuple[tuple[Any, ...], ...] = (
    (1, "curious"), (104, "tense"), (116, "flinch"), (160, "curious"),
    (468, "tense"), (1001, "relief", _SMIRK_LIDS), (1055, "relief", _SMIRK_LIDS),
    (1088, "relief_smirk", _SMIRK_LIDS), (1148, "smirk", _SMIRK_LIDS), (1162, "smirk", _SMIRK_LIDS),
)
_SHAKES: tuple[tuple[float, float], ...] = (
    (float(EV["coin1_hit"]), 0.0050), (float(EV["coin1_exit"]), 0.0030),
    (float(EV["clamp_lock"]), 0.0038), (float(EV["coin_cup_peak"]), 0.0020),
    (float(EV["slug_flatten_peak"]), 0.0024), (float(EV["bullet_stop"]), 0.0036),
)


def clamp01(x: float) -> float: return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
def _dist(a: Vec3, b: Vec3) -> float: return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)
def is_hero_beat(f: int) -> bool: return any(a <= int(f) <= b for a, b in HERO_WINDOWS)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if abs(e1 - e0) < 1e-12: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)


def coin_stack_y(idx: int) -> float:
    return Y_STACK_FRONT + (float(max(0, min(N_COINS - 1, int(idx)))) + 0.5) * COIN_THICK


def bullet_y_at(f: float) -> float:
    """Deterministic monotonic Y trajectory along collinear bore axis `X=0, Z=Z_LINE` (zero f=178->179 pop!)."""
    ff = float(f)
    if ff < float(EV["shot1_fire"]): return Y_BULLET_CHAMBER
    if ff <= float(EV["coin1_hit"]):
        return _lerp(Y_MUZZLE, Y_SINGLE_FRONT, clamp01((ff - EV["shot1_fire"]) / float(EV["coin1_hit"] - EV["shot1_fire"])) ** 0.92)
    if ff <= float(EV["coin1_exit"]):
        return _lerp(Y_SINGLE_FRONT, Y_SINGLE_BACK + 0.018, clamp01((ff - EV["coin1_hit"]) / float(EV["coin1_exit"] - EV["coin1_hit"])))
    if ff <= 172.0:
        # High residual velocity clears right edge cleanly BEFORE f=178->179 cut!
        return _lerp(Y_SINGLE_BACK + 0.018, 0.285, clamp01((ff - EV["coin1_exit"]) / (172.0 - EV["coin1_exit"])) ** 0.90)
    if ff <= 315.0:
        return _lerp(0.285, Y_SHOT1_END, clamp01((ff - 172.0) / (315.0 - 172.0)))
    if ff <= 336.0:
        # Rewind phase 1: zip back from downrange right through Y_COIN1 at f=336 as coin returns to stand!
        return _lerp(Y_SHOT1_END, Y_COIN1, smoothstep(316.0, 336.0, ff))
    if ff <= float(EV["rewind_end"]):
        # Rewind phase 2: zip from Y_COIN1 back into Glock muzzle at f=364!
        return _lerp(Y_COIN1, Y_MUZZLE, smoothstep(336.0, float(EV["rewind_end"]), ff))
    if ff < float(EV["shot2_fire"]): return Y_BULLET_CHAMBER
    if ff < float(EV["teardown_start"]):
        return _lerp(Y_MUZZLE, Y_STACK_FRONT, clamp01((ff - EV["shot2_fire"]) / float(EV["teardown_start"] - EV["shot2_fire"])) ** 0.88)
    if ff <= float(EV["bullet_stop"]):
        u = clamp01((ff - EV["teardown_start"]) / float(EV["bullet_stop"] - EV["teardown_start"]))
        return _lerp(Y_STACK_FRONT, Y_BULLET_STOP, 1.0 - (1.0 - u) ** 1.85)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3: return (0.0, bullet_y_at(f), Z_LINE)
def act1_bullet_pos_at(f: float) -> Vec3: return bullet_pos_at(f)


def bullet_scale_at(f: float) -> float:
    """1.38x open-air Hero Bullet, 1.00x single-coin punch, 1.18x CNC cutaway macro."""
    ff = float(f)
    if ff >= float(EV["teardown_start"]): return 1.18
    return SBC.v38_bullet_hero_scale(ff, ((2, 112), (481, 524)), hero_scale=1.38, ramp=6)


def bullet_mushroom_at(f: float) -> float:
    ff = float(f)
    return 0.0 if ff < 560.0 else clamp01(smoothstep(560.0, 992.0, ff) ** 0.88)


def welded_cap_weight_at(f: float) -> float:
    """Progressive smooth 0->1 growth of high-subdiv 64-seg welded cupronickel nose cap (ZERO pop at f=989!)."""
    ff = float(f)
    return 0.0 if ff < 630.0 else clamp01(smoothstep(630.0, 1001.0, ff) ** 0.90)


def single_coin_pose_at(f: float) -> tuple[Vec3, Vec3, float]:
    """Single quarter `(world_pos, rot_euler_rad, foil_rip_sk)` across Shot-1 & synchronized Rewind onto stand."""
    ff = float(f)
    if ff < float(EV["coin1_hit"]): return (0.0, Y_COIN1, Z_LINE), (0.0, 0.0, 0.0), 0.0
    if ff <= float(EV["coin1_exit"]):
        u = smoothstep(float(EV["coin1_hit"]), float(EV["coin1_exit"]), ff)
        return (0.002 * u, Y_COIN1 + 0.004 * u, Z_LINE + 0.002 * u), (0.14 * u, -0.08 * u, 0.12 * u), u
    if ff <= 315.0:
        u = clamp01((ff - float(EV["coin1_exit"])) / (315.0 - float(EV["coin1_exit"])))
        # Realistic gravity parabola landing directly onto lit green baize tabletop (Z=0.900m, Y=+0.068m) at f=315!
        pos = (0.002 + 0.048 * u, Y_COIN1 + 0.004 + 0.084 * u, Z_LINE + 0.002 + 0.095 * u - 0.347 * (u * u))
        return pos, (0.14 + 4.8 * u, -0.08 - 6.6 * u, 0.12 + 3.8 * u), 1.0
    # Rewind: struck quarter lifts seamlessly off tabletop at f=316 back onto stand by f=336!
    p0, r0, _ = single_coin_pose_at(315.0)
    u_pos = smoothstep(316.0, 336.0, ff)
    u_unrip = smoothstep(332.0, 340.0, ff)
    return _lv(p0, (0.0, Y_COIN1, Z_LINE), u_pos), _lv(r0, (0.0, 0.0, 0.0), u_pos), 1.0 - u_unrip


def coin_cup_weight_at(idx: int, f: float) -> float:
    ff = float(f)
    if ff < float(EV["teardown_start"]): return 0.0
    cy = coin_stack_y(idx)
    # Trigger cupping right as the bullet's leading nose (+0.0055m ahead of center) engages each coin!
    y_nose = bullet_y_at(ff) + 0.0055
    return smoothstep(cy - 0.0028, cy + 0.0110, y_nose)


def hero_gaze_at(f: float) -> tuple[float, float] | Vec3:
    """Calibrated gaze angles `(yaw_deg, pitch_deg)` keeping both irises centered & clear of lower lids!"""
    ff = float(f)
    if ff < float(BEATS["5A_HERO_CONE_REVEAL"][0]):
        return (0.0, Y_STACK_MID, Z_LINE)
    # f=1055..1084: subtle glance down toward held 30-quarter cone (+3.5 deg pitch); f=1085+: confident eye contact with lens!
    u_cam = smoothstep(1078.0, 1092.0, ff)
    yaw_deg = _lerp(-4.5, 11.5, u_cam)
    pitch_deg = _lerp(3.5, -1.2, u_cam)
    return (yaw_deg, pitch_deg)


def camera_pose_at(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """9:16 VERTICAL-gate cinema camera `(loc, tgt, lens_mm, fstop, focus_m, roll_deg)`."""
    ff, roll = float(f), 0.0
    gun_loc: Vec3 = (0.50, Y_MUZZLE - 0.22, Z_LINE + 0.075)
    gun_tgt: Vec3 = (0.0, Y_MUZZLE - 0.048, Z_LINE - 0.008)

    if ff <= 78.0:
        loc, tgt, lens, fstop, focus, roll = SBC.v38_shot1_cam_blend(
            ff, gun_loc, gun_tgt, 44.0, 2.4, bullet_pos_at, 78, f_fire=2, f_whip0=12, f_whip1=22,
            travel_dir=ACT1_MUZZLE_DIR, side_sign=1.0, lens_bc=31.0, fstop_bc=5.6,
        )
    elif ff <= 178.0:
        # Unblocked front-3/4 coin face angle (~26 deg off bore axis); lit Mint Vault behind, ZERO belly crop!
        u = clamp01((ff - 79.0) / 99.0)
        tgt = (0.0, Y_COIN1 + 0.002 * u, Z_LINE - 0.001)
        loc = SBC.v38_enhance_orbit_dolly((0.122, Y_COIN1 - 0.236, Z_LINE + 0.015), tgt, u, orbit_deg=10.0, dolly_m=0.036, arc_z=0.007)
        lens, fstop, focus = _lerp(56.0, 64.0, u), 5.6, _dist(loc, tgt)
    elif ff <= 315.0:
        # Tumbling perforated quarter arcing onto visibly grounded baize tabletop against lit armored Mint Vault wall!
        u = clamp01((ff - 179.0) / 136.0)
        cp, _, _ = single_coin_pose_at(ff)
        tgt = (cp[0], cp[1], cp[2] - 0.008)
        loc = SBC.v38_enhance_orbit_dolly((cp[0] + 0.195, cp[1] - 0.220, cp[2] + _lerp(0.054, 0.098, u)), tgt, u, orbit_deg=-8.0, dolly_m=0.024, arc_z=0.006)
        lens, fstop, focus = _lerp(48.0, 52.0, u), 5.6, _dist(loc, tgt)
    elif ff <= 369.0:
        # Banked -4.5 deg rewind lifting coin off tabletop (f=316..336) then pulling back so Glock + Rest stay inside |NDC X|<=0.84!
        bp = bullet_pos_at(ff)
        cp, _, _ = single_coin_pose_at(ff)
        u_rw = smoothstep(316.0, 364.0, ff)
        u_tr = smoothstep(324.0, 336.0, ff)
        u_end = smoothstep(347.0, 360.0, ff)
        ty_tr = _lerp(cp[1], bp[1] - _lerp(0.02, 0.112, u_end), u_tr)
        tgt = (_lerp(cp[0], 0.0, u_tr), ty_tr, _lerp(_lerp(cp[2], Z_LINE - 0.003, u_tr), Z_LINE - 0.095, u_end))
        loc = (_lerp(_lerp(0.32, 0.44, u_rw), 0.94, u_end), _lerp(_lerp(cp[1], bp[1], u_tr) + _lerp(0.16, 0.20, u_rw), Y_MUZZLE - 0.08, u_end), _lerp(_lerp(cp[2] + 0.155, Z_LINE + 0.056, u_rw), Z_LINE - 0.035, u_end))
        lens, fstop, focus = _lerp(40.0, 34.0, u_end), 5.6, _dist(loc, tgt)
        roll = SBC.v38_rewind_bank_deg(ff, EV["rewind_start"], EV["rewind_end"], peak_deg=-4.5)
    elif ff <= 478.0:
        # Elevated 3/4 view into OPEN top-loading vise jaws & matte kraft $10 rolls with right brass knob unclipped (|NDC X|<=0.86)!
        u = clamp01((ff - 370.0) / 108.0)
        tgt = (0.020, Y_STACK_MID, Z_LINE + 0.004)
        loc = SBC.v38_enhance_orbit_dolly((0.345, Y_STACK_MID - 0.365, Z_LINE + 0.125), tgt, u, orbit_deg=11.0, dolly_m=0.024, arc_z=0.008)
        lens, fstop, focus = _lerp(40.0, 44.0, u), 5.0, _dist(loc, tgt)
    elif ff <= 525.0:
        loc, tgt, lens, fstop, focus, roll = SBC.v38_shot2_cam_blend(
            ff, gun_loc, gun_tgt, 44.0, 2.4, bullet_pos_at, f_fire=EV["shot2_fire"], f_whip_delay=7, whip_frames=10,
            travel_dir=ACT1_MUZZLE_DIR, side_sign=1.0, lens_bc=31.0, fstop_bc=5.6, target_pos=(0.0, Y_STACK_FRONT, Z_LINE),
        )
    elif ff <= 738.0:
        # 3B1: Crisp profile macro watching bullet bore cleanly into silvery cupronickel stack & torn kraft wrapper
        u = clamp01((ff - 526.0) / 212.0)
        y_tr = _lerp(Y_STACK_FRONT + 0.010, Y_STACK_MID + 0.004, smoothstep(526.0, 738.0, ff))
        ang = math.radians(_lerp(-10.0, 3.0, smoothstep(526.0, 738.0, ff)))
        d = _lerp(0.258, 0.224, u)
        tgt = (0.0, y_tr, Z_LINE - 0.001)
        loc = (d * math.cos(ang), y_tr - d * math.sin(ang), Z_LINE + _lerp(0.012, 0.008, u))
        lens, fstop, focus = _lerp(62.0, 70.0, u), 14.0, d
    elif ff <= 960.0:
        # 3B2: Mid-penetration dramatic front-3/4 macro angle cut into punched cylindrical tunnel & progressive dome!
        u = clamp01((ff - 739.0) / 221.0)
        y_tr = _lerp(Y_STACK_MID + 0.003, Y_BULLET_STOP - 0.002, smoothstep(739.0, 960.0, ff))
        ang = math.radians(_lerp(29.0, 17.0, smoothstep(739.0, 960.0, ff)))
        d = _lerp(0.228, 0.206, u)
        tgt = (-0.002, y_tr, Z_LINE - 0.001)
        loc = (d * math.cos(ang), y_tr - d * math.sin(ang), Z_LINE + _lerp(0.028, 0.014, u))
        lens, fstop, focus = _lerp(66.0, 76.0, u), 16.0, d
    elif ff <= 1054.0:
        # 4: Rear-3/4 tight macro revealing mushroomed bullet stopped DEAD INSIDE Coin #30 welded cupronickel dome!
        u = clamp01((ff - 961.0) / 93.0)
        tgt = (-0.001, Y_BULLET_STOP + 0.002, Z_LINE - 0.001)
        loc = SBC.v38_enhance_orbit_dolly((0.188, Y_BULLET_STOP + 0.056, Z_LINE + 0.014), tgt, u, orbit_deg=-9.0, dolly_m=0.018, arc_z=0.004)
        lens, fstop, focus = _lerp(74.0, 82.0, u), 16.0, _dist(loc, tgt)
    elif ff <= 1163.0:
        # 5A: Hero holding 60-deg broadside 1.25x 30-quarter welded cone close to chest @ f/4.2 razor-sharp co-focus!
        u = clamp01((ff - 1055.0) / 108.0)
        tgt = (0.605, 0.650, 1.555)
        loc = SBC.v38_enhance_orbit_dolly((0.800, -0.500, 1.565), tgt, u, orbit_deg=3.5, dolly_m=0.045, arc_z=0.005)
        lens, fstop = _lerp(40.0, 42.5, u), 4.2
        d_cone, d_eye = _dist(loc, PAYOFF_CONE_POS), _dist(loc, HERO_EYES_WORLD)
        focus = SBC.diopter_focus_lerp(d_cone, 0.35 * d_cone + 0.65 * d_eye, smoothstep(1070.0, 1102.0, ff))
    else:
        u = clamp01((ff - 1164.0) / float(max(1, TOTAL_FRAMES - 1164)))
        tgt = (0.610, 0.650, 1.565)
        loc = SBC.v38_enhance_orbit_dolly((0.775, -0.440, 1.575), tgt, u, orbit_deg=2.2, dolly_m=0.020, arc_z=0.004)
        lens, fstop, focus = _lerp(42.0, 44.0, u), 4.2, _dist(loc, HERO_EYES_WORLD)

    fi = int(round(ff))
    if fi not in HARD_CUT_PRE_FRAMES and 1.0 < ff < float(TOTAL_FRAMES):
        dl, dt = SBC.v38_damped_shakes(ff, _SHAKES)
        loc = (loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2])
        tgt = (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2])
        if ff >= 1055.0 or (79.0 <= ff <= 315.0) or (370.0 <= ff <= 478.0):
            hl, hr = SBC.loop_handheld_offset(ff, TOTAL_FRAMES, lens, amp_m=0.0016, amp_deg=0.12, active=True)
            loc = (loc[0] + hl[0], loc[1] + hl[1], loc[2] + hl[2]); roll += hr
    return loc, tgt, float(lens), float(fstop), max(0.05, float(focus)), float(roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    return camera_pose_at(f)


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB at frame `f` for strict 8-corner 9:16 framing & subtitle clearance QA."""
    ff = float(f)
    if ff <= 12.0 or (479.0 <= ff <= 488.0):
        return (-0.022, Y_MUZZLE - 0.125, Z_LINE - 0.055), (0.022, Y_MUZZLE + 0.015, Z_LINE + 0.025)
    if ff <= 78.0 or (489.0 <= ff <= 525.0):
        bp = bullet_pos_at(ff)
        return (bp[0] - 0.012, bp[1] - 0.014, bp[2] - 0.012), (bp[0] + 0.012, bp[1] + 0.014, bp[2] + 0.012)
    if ff <= 178.0: return (-0.016, Y_COIN1 - 0.012, Z_LINE - 0.016), (0.016, Y_COIN1 + 0.012, Z_LINE + 0.016)
    if ff <= 315.0:
        cp, _, _ = single_coin_pose_at(ff)
        return (cp[0] - 0.015, cp[1] - 0.015, cp[2] - 0.015), (cp[0] + 0.015, cp[1] + 0.015, cp[2] + 0.015)
    if ff <= 369.0:
        cp, _, _ = single_coin_pose_at(ff)
        bp = bullet_pos_at(ff)
        pt = cp if ff <= 336.0 else bp
        return (pt[0] - 0.015, pt[1] - 0.015, pt[2] - 0.015), (pt[0] + 0.015, pt[1] + 0.015, pt[2] + 0.015)
    if ff <= 478.0: return (-0.032, Y_STACK_FRONT - 0.012, Z_LINE - 0.024), (0.032, Y_STACK_BACK + 0.012, Z_LINE + 0.024)
    if ff <= 738.0:
        y_tr = _lerp(Y_STACK_FRONT + 0.010, Y_STACK_MID + 0.004, smoothstep(526.0, 738.0, ff))
        return (-0.014, y_tr - 0.018, Z_LINE - 0.014), (0.002, y_tr + 0.018, Z_LINE + 0.014)
    if ff <= 960.0:
        y_tr = _lerp(Y_STACK_MID + 0.003, Y_BULLET_STOP - 0.002, smoothstep(739.0, 960.0, ff))
        return (-0.014, y_tr - 0.016, Z_LINE - 0.014), (0.002, y_tr + 0.016, Z_LINE + 0.014)
    if ff <= 1054.0: return (-0.014, Y_BULLET_STOP - 0.014, Z_LINE - 0.014), (0.002, Y_BULLET_STOP + 0.012, Z_LINE + 0.014)
    return (0.50, 0.42, 1.44), (0.72, 0.78, 1.79)
