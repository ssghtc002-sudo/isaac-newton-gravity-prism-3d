"""p29_contract.py — S3-29 Pure-Python SSOT Contract (ZERO bpy; <= 310L).

Episode: `how-many-car-tires-stop-bullet` (V7 Overhaul, 1332f = 22.20s @ 60fps, 1080x1920).
Synced 1:1 with `audio/output/voice_manifest.json` & `audio/gen_sfx.py`.
"""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

if str(_REPO_SRC := Path(__file__).resolve().parents[3] / "src") not in sys.path:
    sys.path.insert(0, str(_REPO_SRC))

import studio_bullet_cinema as SBC  # noqa: E402
from studio_wave4_qa import make_wave4_qa_frames  # noqa: E402

Vec3 = tuple[float, float, float]

EPISODE_SLUG = SLUG = "how-many-car-tires-stop-bullet"
EPISODE_ID, AUDIO_VERSION = "S3-29", "v7"
FPS, TOTAL_FRAMES = 60, 1332
DURATION_S = TOTAL_FRAMES / float(FPS)  # 22.2000s exact
RES_X, RES_Y, SENSOR_H_MM, SENSOR_W_MM = 1080, 1920, 36.0, 20.25

# Exact 1:1 VO & Foley Event Lock (matches audio/gen_voice.py & audio/gen_sfx.py)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16,
    "sidewall_hit": 112, "shot1_hit": 112, "act1_hit": 112, "air_blowout": 132, "sidewall_exit": 152,
    "rewind_start": 348, "rewind_end": 392, "tires_stack_start": 400, "tires_stack_lock": 492,
    "shot2_fire": 526, "fire_2": 526, "brass_casing_2": 540, "bullet_cam_2": 544,
    "cutaway_start": 564, "steel_belt_peel": 744, "cutaway_end": 918,
    "bgm_silence_start": 1056, "bullet_stop": 1074, "bgm_resume": 1074,
    "hero_pat_tire": 1140, "headshot_fire": 1260, "headshot_impact": 1264, "headshot_exit": 1268,
}

# 11-Beat Choreography (1..1332, 0 gaps, 1:1 VO synced, 3 genuinely distinct cutaway angles)
BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_BULLETCAM": (1, 106), "1B_SIDEWALL_PUNCH": (107, 184), "1C_BLOWOUT_BLAST": (185, 347),
    "2_REWIND_CHASE": (348, 395), "3_THREE_TIRES_LOCK": (396, 521), "4A_SHOT2_BULLETCAM": (522, 563),
    "4B_CUTAWAY_STEEL_BELTS": (564, 734), "4C_WIRE_SNAG_TUMBLE": (735, 930), "4D_TUMBLE_DEAD_STOP": (931, 1122),
    "5A_HERO_RELIEF": (1123, 1259), "5B_V7_HEADSHOT_CLIMAX": (1260, 1332),
}

# Camera hard-cut pre-frames (184 removed -> smooth continuous 107..347! bullet continuous across 734 & 930 -> zero strobe!)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (106, 347, 395, 521, 563, 734, 930, 1122, 1259)
BULLET_TELEPORT_PRE_FRAMES: tuple[int, ...] = (347, 395, 521)
HERO_WINDOWS: tuple[tuple[int, int], ...] = ((1123, 1259), (1260, 1332))
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # 1337 — inclusive last-frame visibility safety!

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 400, "outline_px": 3.5, "max_end_s": 20.94,
}
SUBTITLE_QA_FRAMES: tuple[int, ...] = (120, 450, 750, 1170)

QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS,
    extra_frames=(12, 22, 60, 107, 184, 185, 345, 368, 435, 446, 480, 533, 554, 650, 734, 735, 750, 820, 917, 918, 919, 930, 931, 960, 1020, 1074, 1100, 1123, 1170, 1200, 1264, 1266, 1275, 1290),
    cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)

# Auto Garage Bay Bounds & Camera Safety Limits
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.80, 2.80, -2.60, 3.20, 0.00, 3.25
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.65, -2.45, 3.05, 0.18, 3.05

# Exact Collinear Ballistics & 225/55R17 Tire Geometry (<= 0.1 mm Ray Lock)
Z_BENCH, Z_CRADLE, Z_LINE, Y_MUZZLE = 0.780, 0.780, 1.120, -1.350
BULLET_LEN, BULLET_RAD = 0.0158, 0.00451
TIRE_OD, TIRE_RAD, TIRE_RIM_RAD, TIRE_WIDTH, TIRE_TREAD_T, TIRE_SIDEWALL_T = 0.680, 0.340, 0.2159, 0.225, 0.018, 0.009

# Act-1 Inflated 32 PSI Wheel (upper sidewall r=+0.270m hits Z_LINE=1.120m exact)
ACT1_TIRE_HUB: Vec3 = (0.000, 0.250, 0.850)
Y_SIDEWALL_FRONT = ACT1_TIRE_HUB[1] - 0.5 * TIRE_WIDTH  # +0.1375 m
Y_SIDEWALL_REAR = ACT1_TIRE_HUB[1] + 0.5 * TIRE_WIDTH   # +0.3625 m
ACT1_MUZZLE_POS: Vec3 = (0.000, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS: Vec3 = (0.000, Y_SIDEWALL_FRONT, Z_LINE)
ACT1_MUZZLE_DIR: Vec3 = (0.000, 1.000, 0.000)

# Act 2-4 Three Inline Steel-Belted Tires (edge-on tread-to-tread on Z_CRADLE=0.780m)
STACK_TIRE_CENTERS: tuple[Vec3, Vec3, Vec3] = (
    (0.000, -0.020, Z_LINE), (0.000, 0.660, Z_LINE), (0.000, 1.340, Z_LINE),
)
Y_T1_FRONT, Y_SEAM_12, Y_SEAM_23, Y_STOP = -0.360, 0.320, 1.000, 1.024
STACK_HIT_FRAMES: tuple[int, int, int] = (400, 446, 492)
STACK_DROP_DUR: tuple[int, int, int] = (4, 15, 15)  # T1 crisp 0.11m rack drop at f396..400; T2/T3 hidden above frustum until drop!

# Hero Actor: shifted +0.46m camera-right of 3-tire rack (yaw -14deg toward tires -> clear in Beat 3, natural pat in Beat 5A)
HERO_POS: Vec3 = (0.460, 1.960, 0.000)
HERO_YAW_DEG: float = -14.0
HERO_EYES_WORLD: Vec3 = (0.432, 1.858, 1.630)
HERO_FOREHEAD_WORLD: Vec3 = (0.428, 1.844, 1.660)
HERO_CROWN_WORLD: Vec3 = (0.455, 1.932, 1.775)
# Exact top tread crown of Tire #3: ctr=(0, 1.340, 1.120), R=0.340 + 0.0045 lug => top crown Z=1.4645m!
HERO_PAT_TARGET: Vec3 = (0.028, 1.362, 1.464)

_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (112.0, 0.0085), (132.0, 0.0110), (152.0, 0.0075),
    (400.0, 0.0080), (446.0, 0.0090), (492.0, 0.0115),
    (744.0, 0.0045), (952.0, 0.0048), (1074.0, 0.0065),
)


def _clamp(x: float, lo: float, hi: float) -> float: return lo if x < lo else (hi if x > hi else x)
def _lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def _ss(e0: float, e1: float, x: float) -> float:
    if e1 <= e0: return 1.0 if x >= e1 else 0.0
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)
def _ease_out(u: float, p: float = 2.0) -> float: return 1.0 - ((1.0 - _clamp(u, 0.0, 1.0)) ** p)
def is_hero_beat(frame: int) -> bool: return any(a <= int(frame) <= b for a, b in HERO_WINDOWS)


def bullet_pos_at(frame: float) -> Vec3:
    """Deterministic collinear Act-1 & Shot-2 ballistic path (lingers on steel belts, embeds inside Tire #3 tread!)."""
    f = float(frame)
    if f <= 2.0: return ACT1_MUZZLE_POS
    if f <= 112.0: return (0.0, _lerp(Y_MUZZLE, Y_SIDEWALL_FRONT, _clamp((f - 2.0) / 110.0, 0.0, 1.0) ** 0.96), Z_LINE)
    if f <= 152.0: return (0.0, _lerp(Y_SIDEWALL_FRONT, Y_SIDEWALL_REAR, _clamp((f - 112.0) / 40.0, 0.0, 1.0)), Z_LINE)
    if f <= 347.0: return (0.0, _lerp(Y_SIDEWALL_REAR, 1.85, _ease_out((f - 152.0) / 195.0, 1.35)), Z_LINE)
    if f <= 395.0: return (0.0, _lerp(1.12, Y_MUZZLE, _ss(348.0, 392.0, f)), Z_LINE)
    if f <= 526.0: return ACT1_MUZZLE_POS
    if f <= 564.0: return (0.0, _lerp(Y_MUZZLE, Y_T1_FRONT, _clamp((f - 526.0) / 38.0, 0.0, 1.0) ** 0.95), Z_LINE)
    # Beat 4B (564..734): punch Tire #1 front steel belt -> zip across rim-backed T1 -> engage T1/T2 seam
    if f <= 616.0: return (0.0, _lerp(Y_T1_FRONT, -0.322, _ease_out((f - 564.0) / 52.0, 1.25)), Z_LINE)
    if f <= 682.0: return (0.0, _lerp(-0.322, 0.282, _clamp((f - 616.0) / 66.0, 0.0, 1.0)), Z_LINE)
    if f <= 738.0: return (0.0, _lerp(0.282, 0.324, _ease_out((f - 682.0) / 56.0, 1.40)), Z_LINE)
    # Beat 4C (735..930): tight macro steel-belt peel at T1/T2 seam (738..828) -> smooth eased cross T2 into rear tread (zero f918 velocity cliff!)
    if f <= 828.0:
        u = _clamp((f - 738.0) / 90.0, 0.0, 1.0)
        return (0.0, _lerp(0.324, 0.388, _ease_out(u, 1.45)), Z_LINE - 0.004 * u)
    if f <= 918.0:
        u = _clamp((f - 828.0) / 90.0, 0.0, 1.0)
        return (0.0, _lerp(0.388, 0.974, _ease_out(u, 2.35)), Z_LINE - 0.004 - 0.004 * math.sin(math.pi * u) - 0.002 * u)
    # Beat 4D (931..1122): smash T2 rear -> bury & mushroom deeply inside Tire #3 thick tread & braided steel belt (Y_STOP=1.024)
    if f <= 964.0:
        u = _clamp((f - 918.0) / 46.0, 0.0, 1.0)
        return (0.0, _lerp(0.974, 1.006, u), Z_LINE - 0.006 - 0.002 * u)
    if f <= 1056.0:
        u = _clamp((f - 964.0) / 92.0, 0.0, 1.0)
        return (0.0, _lerp(1.006, 1.021, _ease_out(u, 2.0)), Z_LINE - 0.008 - 0.001 * u)
    if f <= 1074.0:
        return (0.0, _lerp(1.021, Y_STOP, _ease_out((f - 1056.0) / 18.0, 2.4)), Z_LINE - 0.009)
    return (0.0, Y_STOP, Z_LINE - 0.009)


act1_bullet_pos_at = bullet_pos_at


def bullet_scale_at(frame: float) -> float:
    """1.38x open-air Bullet-Cam hero scale, crisp 1.55x macro scale inside CNC tire cutaway."""
    f = float(frame)
    open_sc = SBC.v38_bullet_hero_scale(f, ((2, 108), (526, 563)), hero_scale=1.38, ramp=6)
    cut_w = _ss(560.0, 568.0, f) * (1.0 - _ss(1120.0, 1126.0, f))
    return _lerp(open_sc, 1.55, cut_w)


def bullet_tumble_deg_at(frame: float) -> tuple[float, float]:
    """Physical wire-snag tumble inside Tires #2-#3 (stops at 22/56deg so mushroomed copper nose faces camera!)."""
    f = float(frame)
    if f <= 736.0: return (0.0, 0.0)
    if f <= 918.0:
        u = _ss(736.0, 918.0, f); return (14.0 * u, 32.0 * u)
    u2 = _ss(918.0, 1074.0, f)
    return (_lerp(14.0, 22.0, u2), _lerp(32.0, 56.0, u2))


def tire_stack_vis_start(idx: int) -> int:
    """Frame when tire idx enters (T1 starts 0.11m above rack at f396; T2/T3 hidden above frustum until active drop!)."""
    if idx == 0: return 396
    return STACK_HIT_FRAMES[idx] - STACK_DROP_DUR[idx]


def tire_stack_z_at(idx: int, frame: float) -> float:
    """T1 crisp 0.11m drop onto rack at f396..400 (ZERO ceiling hover!); T2/T3 drop from above frustum (NDC Y > 1.30)."""
    f_hit = float(STACK_HIT_FRAMES[idx])
    dur = float(STACK_DROP_DUR[idx])
    f0, f = f_hit - dur, float(frame)
    h_drop = 0.11 if idx == 0 else 3.60  # T1 <= 0.15m drop right onto cradle; T2/T3 > +1.30 NDC above frustum!
    if f <= f0: return Z_LINE + h_drop
    if f < f_hit:
        u = (f - f0) / dur
        return Z_LINE + h_drop * (1.0 - u * u)
    dt = f - f_hit
    return Z_LINE + (0.022 * math.exp(-0.24 * dt) * abs(math.sin(0.55 * dt)) if dt <= 16.0 else 0.0)


def hero_aabb_at(frame: float) -> tuple[Vec3, Vec3]:
    """Active focal subject 3D AABB per beat for 8-corner NDC framing & subtitle safety gate."""
    f = float(frame)
    if f <= 12.0 or 522.0 <= f <= 533.0: return ((-0.04, -1.46, 1.04), (0.04, -1.32, 1.15))
    if f <= 106.0 or 534.0 <= f <= 563.0:
        bx, by, bz = bullet_pos_at(f); return ((bx - 0.015, by - 0.02, bz - 0.015), (bx + 0.015, by + 0.02, bz + 0.015))
    if f <= 347.0: return ((-0.34, 0.1375, 0.51), (0.34, 0.3625, 1.19))  # FULL Act-1 tire above subtitle!
    if f <= 395.0:
        bx, by, bz = bullet_pos_at(f); return ((bx - 0.04, by - 0.04, bz - 0.04), (bx + 0.04, by + 0.04, bz + 0.04))
    if f <= 521.0: return ((-0.12, -0.36, 0.78), (0.62, 2.08, 1.77))  # Both 3-tire stack AND hero camera-right!
    if f <= 930.0:
        bx, by, bz = bullet_pos_at(f); return ((-0.035, by - 0.042, bz - 0.038), (0.02, by + 0.042, bz + 0.038))
    if f <= 1122.0: return ((-0.035, 0.985, 1.078), (0.02, 1.050, 1.142))
    if f <= 1259.0: return ((0.28, 1.80, 1.38), (0.60, 2.02, 1.77))
    return ((0.30, 1.80, 1.46), (0.58, 2.00, 1.77))


def camera_pose_at(frame: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Return `(loc, tgt, lens_mm, fstop, focus_m, roll_deg)` for every frame 1..1332."""
    f = float(frame)
    gun_loc: Vec3 = (0.36, -1.72, 1.22)
    gun_tgt: Vec3 = (0.00, -1.39, 1.09)
    in_cut = (int(round(f)) in HARD_CUT_PRE_FRAMES) or (f <= 1.0) or (f >= float(TOTAL_FRAMES))

    if f <= 106.0:
        return SBC.v38_shot1_cam_blend(
            f, gun_loc, gun_tgt, 38.0, 2.8, bullet_pos_at, 106,
            f_fire=2, f_whip0=12, f_whip1=22, side_sign=1.0, lens_bc=31.0, fstop_bc=5.6,
        )
    if f <= 347.0:
        # ONE buttery-continuous sweeping orbital dolly across f107..347 (ZERO f184 jump glitch; full wheel above subtitles!)
        u = (f - 107.0) / 240.0
        tgt = (0.0, 0.25, _lerp(0.68, 0.74, _ss(107.0, 347.0, f)))
        loc = SBC.v38_enhance_orbit_dolly((1.18, -1.12, 1.08), tgt, u, orbit_deg=22.0, dolly_m=0.14, arc_z=0.022)
        lens, fstop, roll = _lerp(36.0, 34.0, u), 4.0, 0.0
    elif f <= 395.0:
        # Elevated laterally-clear (>=0.60m outside tire; >=0.75m at f368!) forward-leading rewind arc -> ZERO giant tire crashing f368!
        u, bp = _ss(348.0, 392.0, f), bullet_pos_at(f)
        loc = (_lerp(1.24, 0.94, u), bp[1] - _lerp(0.08, 0.16, u), _lerp(1.76, 1.32, u) + 0.04 * math.sin(math.pi * u))
        tgt = (0.0, max(-1.42, bp[1] - _lerp(0.26, 0.04, u)), _lerp(Z_LINE + 0.02, Z_LINE - 0.04, u))
        lens, fstop, roll = 34.0, 4.8, SBC.v38_rewind_bank_deg(f, 348, 392, -4.5)
    elif f <= 521.0:
        # Active sweeping front-3/4 dolly on 3-tire rack + living mechanic camera-right (breaks statue freeze!)
        u = (f - 396.0) / 125.0
        tgt = (_lerp(0.06, 0.14, u), _lerp(0.72, 0.80, u), _lerp(1.00, 1.04, u))
        loc = SBC.v38_enhance_orbit_dolly((1.84, -1.96, 1.46), tgt, u, orbit_deg=-13.0, dolly_m=0.28, arc_z=0.028)
        lens, fstop, roll = _lerp(21.8, 23.6, u), 4.0, 0.0
    elif f <= 563.0:
        return SBC.v38_shot2_cam_blend(
            f, gun_loc, gun_tgt, 38.0, 2.8, bullet_pos_at, f_fire=526, f_whip_delay=7, whip_frames=10,
            side_sign=1.0, lens_bc=31.0, fstop_bc=5.6, target_pos=(0.0, Y_T1_FRONT, Z_LINE),
        )
    elif f <= 734.0:
        # Angle 1 (f564..734): High-to-mid rear-3/4 hub chase across Tire #1 CNC cutaway & machined 5-spoke hub
        bp, u = bullet_pos_at(f), (f - 564.0) / 170.0
        loc = (_lerp(0.58, 0.46, u), bp[1] - _lerp(0.24, 0.10, u), _lerp(1.24, 1.10, u))
        tgt = (-0.010, bp[1] + 0.010, bp[2] - 0.008)
        lens, fstop, roll = _lerp(40.0, 46.0, u), 11.0, 0.0
    elif f <= 930.0:
        # Angle 2 (f735..930): Opposite front-3/4 tight belt-snap macro (+Y downstream looking INTO exploding silver wires!)
        bp = bullet_pos_at(f)
        u_p, u_s = _ss(735.0, 828.0, f), _ss(828.0, 930.0, f)
        loc = (
            _lerp(0.35, 0.40, u_s) - 0.018 * math.sin(math.pi * u_p),
            bp[1] + _lerp(0.175, 0.135, u_s) - 0.025 * u_p,
            _lerp(1.21, 1.14, u_s) - 0.015 * u_p,
        )
        tgt = (-0.008, bp[1] + 0.004, bp[2] - 0.004)
        lens, fstop, roll = _lerp(56.0, 48.0, u_s), 11.0, 0.0
    elif f <= 1122.0:
        # Angle 3 (f931..1122): Dramatic LOW 3/4 Tire #3 stop (931..1074) -> BOLD 40deg orbital reveal (1074..1122!)
        bp = bullet_pos_at(f)
        u_in, u_orb = _ss(931.0, 1074.0, f), _ss(1074.0, 1122.0, f)
        tgt = (-0.006, _lerp(bp[1] + 0.004, Y_STOP - 0.003, u_in), _lerp(bp[2] - 0.004, Z_LINE - 0.009, u_in))
        base_loc = (_lerp(0.45, 0.37, u_in), _lerp(0.82, 0.87, u_in), _lerp(0.95, 0.99, u_in) + 0.11 * u_orb)
        loc = SBC.v38_enhance_orbit_dolly(base_loc, tgt, u_orb, orbit_deg=40.0, dolly_m=0.055, arc_z=0.04)
        lens, fstop, roll = _lerp(48.0, 56.0, u_in) - 4.0 * u_orb, 11.0, 0.0
    elif f <= 1259.0:
        # Beat 5A: Shifted slightly right & wider across f1123..1215 (left forearm/hand unclipped |NDC X|<=0.84 + Tire #3 crown pat!) -> push-in on smirk
        u_p = _ss(1214.0, 1259.0, f)
        u_d = (f - 1123.0) / 136.0
        tgt = (_lerp(0.36, 0.43, u_p), 1.86, _lerp(1.44, 1.50, u_p))
        loc = (_lerp(0.42, 0.48, u_p), _lerp(0.02, 0.54, u_p) + 0.03 * u_d, _lerp(1.58, 1.60, u_p))
        lens, fstop, roll = _lerp(29.5, 44.0, u_p), 2.8, 0.0
    else:
        u, tgt = _ss(1260.0, 1300.0, f), (0.43, 1.86, 1.52)
        loc = (_lerp(0.56, 0.62, u), _lerp(0.58, 0.64, u), _lerp(1.64, 1.70, u))
        lens, fstop, roll = 56.0, 2.4, 0.0

    if not in_cut:
        dl, dt = SBC.v38_damped_shakes(f, _SHAKE_EVENTS)
        loc = (loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2])
        tgt = (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2])
        hh_on = not (348.0 <= f <= 395.0 or 564.0 <= f <= 1122.0 or f >= 1260.0)
        hl, hr = SBC.loop_handheld_offset(f, TOTAL_FRAMES, lens, amp_m=0.0020, amp_deg=0.14, active=hh_on)
        loc, roll = (loc[0] + hl[0], loc[1] + hl[1], loc[2] + hl[2]), roll + hr

    foc_tgt = HERO_EYES_WORLD if f >= 1123.0 else (bullet_pos_at(f) if (564.0 <= f <= 1122.0) else tgt)
    return (loc, tgt, float(lens), float(fstop), max(0.08, math.dist(loc, foc_tgt)), float(roll))


camera_pose_tuple = camera_pose_at
