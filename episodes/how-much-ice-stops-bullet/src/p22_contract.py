"""p22_contract.py — Pure-Python V7 Overhaul SSOT for S3-22 `how-much-ice-stops-bullet` (ZERO bpy, <= 310L)."""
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

SLUG = EPISODE_SLUG = "how-much-ice-stops-bullet"
AUDIO_VERSION = "v7"
FPS, TOTAL_FRAMES, DURATION_S, RES_X, RES_Y = 60, 1284, 21.40, 1080, 1920
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))

# Exact Collinear Ballistic Bore Axis (0.000 mm ray error across Shot 1 & Shot 2!)
Z_BENCH, Z_LINE, Y_MUZZLE = 0.880, 1.125, -1.250
Y_GUN_REAR, Y_BULLET_CHAMBER = -1.433, Y_MUZZLE - 0.025
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0158, 0.00902, 0.00451
ACT1_MUZZLE_POS: Vec3 = (0.0, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS: Vec3 = (0.0, 0.0762, Z_LINE)
ACT1_MUZZLE_DIR: Vec3 = (0.0, 1.0, 0.0)

# Act 1: 6-inch (152.4 mm) Clear Ice Slab | Act 2/3: 24-inch (609.6 mm) Solid Clear Ice Block
SLAB6_W, SLAB6_D, SLAB6_H = 0.260, 0.1524, 0.260
Y_SLAB6_FRONT, Y_SLAB6_CTR, Y_SLAB6_BACK = 0.0000, 0.0762, 0.1524
Z_SLAB6_BASE, Z_SLAB6_TOP = Z_LINE - 0.5 * SLAB6_H, Z_LINE + 0.5 * SLAB6_H
Y_SHOT1_END = 0.440

BLOCK24_W, BLOCK24_D, BLOCK24_H = 0.300, 0.6096, 0.300
Y_BLOCK24_FRONT, Y_BLOCK24_CTR, Y_BLOCK24_BACK = -0.1500, 0.1548, 0.4596
Z_BLOCK24_BASE, Z_BLOCK24_TOP = Z_LINE - 0.5 * BLOCK24_H, Z_LINE + 0.5 * BLOCK24_H
Y_BULLET_STOP = Y_BLOCK24_FRONT + 0.4450  # +0.2950m = 17.52 in depth (6.48 in intact rear ice!)

# Cryo-Lab Room Bounds & Safe Camera Envelope
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -2.40, 2.40, -2.60, 2.35, 0.00, 2.90
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 2.15, -2.35, 2.10, 0.45, 2.55

# Hero Actor pulled +14cm back behind bench (Y=1.02) so hands/wrists NEVER clip rear steel rails (F9)
HERO_ROOT_POS: Vec3 = (-0.22, 1.02, 0.02)
HERO_EYES_WORLD: Vec3 = (-0.22, 0.890, 1.662)
HERO_HEAD_CENTER: Vec3 = (-0.22, 0.974, 1.685)
HERO_CROWN_Z = 1.805
HERO_CROWN_WORLD: Vec3 = (-0.22, 0.974, HERO_CROWN_Z)

# Inclusive Last-Frame Visibility Safety Lock (NEVER hide at == TOTAL_FRAMES!)
STACK_DROP_FRAME = TOTAL_FRAMES + 5

# VO-Locked S3-22 V7 Event Map (synced 1:1 to audio/output/voice_manifest.json & audio/gen_sfx.py)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16, "bullet_cam_1": 22,
    "ice_slab_hit": 136, "act1_hit": 136, "shot1_hit": 136, "ice_slab_exit": 156, "ice_shatter_peak": 276,
    "rewind_start": 364, "rewind_end": 414,
    "block_start": 420, "block_lock": 516,
    "shot2_fire": 530, "fire_2": 530, "brass_casing_2": 544, "bullet_cam_2": 548,
    "teardown_start": 575, "cone_crack_peak": 672, "slush_melt_peak": 816, "teardown_end": 942,
    "bgm_silence_start": 1047, "bullet_stop": 1059, "bgm_resume": 1065,  # exact 300ms BGM silence
    "hero_relief": 1116,
    "headshot_fire": 1209, "headshot_impact": 1213, "headshot_exit": 1217,
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_BULLET_CAM": (1, 74), "1B_ICE6_STAKES": (75, 126), "1C_ICE6_SHATTER": (127, 250),
    "2_SHARD_MACRO": (251, 362), "3A_REWIND_TRACK": (363, 416), "3B_BLOCK24_LOCK": (417, 524),
    "4A_SHOT2_BULLET_CAM": (525, 574), "4B_CUTAWAY_CONE": (575, 764), "4C_CUTAWAY_SLUSH": (765, 944),
    "5_DEAD_STOP_FREEZE": (945, 1114), "6A_HERO_RELIEF": (1115, 1208), "6B_SHOCK_HEADSHOT": (1209, TOTAL_FRAMES),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = tuple((k, v[0], v[1]) for k, v in BEATS.items())
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (74, 126, 250, 362, 416, 524, 574, 764, 944, 1114, 1208)
HERO_WINDOWS: tuple[tuple[int, int], ...] = (
    BEATS["1B_ICE6_STAKES"], BEATS["3B_BLOCK24_LOCK"], BEATS["6A_HERO_RELIEF"], BEATS["6B_SHOCK_HEADSHOT"],
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62, "margin_v": 400,
    "outline_px": 3.5, "shadow_px": 0, "max_words": 4, "max_chars": 26, "ndc_y_center": -0.583, "max_end_s": 20.12,
}
SUBTITLE_QA_FRAMES: tuple[int, int, int] = (90, 840, 1140)
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES, cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))

def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp01((float(x) - float(e0)) / (float(e1) - float(e0)))
    return t * t * (3.0 - 2.0 * t)

def _lerp(a: float, b: float, t: float) -> float: return float(a) + (float(b) - float(a)) * float(t)
def _lv(a: Vec3, b: Vec3, t: float) -> Vec3: return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))
def is_hero_beat(f: float) -> bool: return any(float(a) <= float(f) <= float(b) for a, b in HERO_WINDOWS)


def gun_slide_recoil(f: float) -> float:
    """Locked-breech ZEV/TTI Glock 9mm blowback on Shot 1 (f2) and Shot 2 (f530)."""
    ff = float(f)
    for f0, fp, fe in ((2.0, 6.0, 24.0), (530.0, 534.0, 552.0)):
        if f0 <= ff < fe:
            if ff <= f0 + 2.0: return -0.005 * clamp01((ff - f0) / 2.0)
            return -0.005 - 0.031 * smoothstep(f0 + 2.0, fp, ff) if ff <= fp else -0.036 * (1.0 - smoothstep(fp, fe, ff))
    return 0.0


_SHOT1_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (2.0, 12.0, Y_MUZZLE, -1.060), (12.0, 74.0, -1.060, -0.460), (74.0, 126.0, -0.460, -0.085),
    (126.0, 136.0, -0.085, Y_SLAB6_FRONT), (136.0, 156.0, Y_SLAB6_FRONT, Y_SLAB6_BACK), (156.0, 250.0, Y_SLAB6_BACK, Y_SHOT1_END),
)
_REWIND_SEGS: tuple[tuple[float, float, float, float], ...] = (
    (364.0, 380.0, Y_SHOT1_END, Y_SLAB6_BACK), (380.0, 390.0, Y_SLAB6_BACK, Y_SLAB6_FRONT), (390.0, 414.0, Y_SLAB6_FRONT, Y_MUZZLE),
)
_Y_SHOT2_PRE_IMPACT = Y_BLOCK24_FRONT - 0.115  # -0.265m at f=574: crisp clearance before hard cut to f=575 entry


def bullet_y_at(f: float) -> float:
    """Deterministic 9mm nose Y along collinear +Y bore axis across Shot 1, Rewind & Shot 2."""
    ff = float(f)
    if ff < 2.0: return Y_BULLET_CHAMBER
    for f0, f1, y0, y1 in _SHOT1_SEGS:
        if f0 <= ff <= f1: return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff < 364.0: return Y_SHOT1_END
    for f0, f1, y0, y1 in _REWIND_SEGS:
        if f0 <= ff <= f1: return _lerp(y0, y1, (ff - f0) / (f1 - f0))
    if ff <= 416.0: return _lerp(Y_MUZZLE, Y_BULLET_CHAMBER, smoothstep(414.0, 416.0, ff))
    f_s2, f_ent, f_stp = float(EV["shot2_fire"]), float(EV["teardown_start"]), float(EV["bullet_stop"])
    if ff < f_s2: return Y_BULLET_CHAMBER
    if ff < f_ent:
        u = clamp01((ff - f_s2) / max(1.0, (f_ent - 1.0) - f_s2))
        return Y_MUZZLE + (_Y_SHOT2_PRE_IMPACT - Y_MUZZLE) * (1.0 - (1.0 - u) ** 1.18)
    if ff <= f_stp:
        u = clamp01((ff - f_ent) / (f_stp - f_ent))
        return Y_BLOCK24_FRONT + (Y_BULLET_STOP - Y_BLOCK24_FRONT) * (1.0 - (1.0 - u) ** 1.90)
    return Y_BULLET_STOP


def bullet_pos_at(f: float) -> Vec3: return (0.0, bullet_y_at(f), Z_LINE)
act1_bullet_pos_at = bullet_pos_at
def _bullet_mid_at(f: float) -> Vec3: return (0.0, bullet_y_at(f) - 0.5 * BULLET_LEN, Z_LINE)
def bullet_vis_ranges() -> list[tuple[int, int]]: return [(2, 250), (364, 414), (EV["shot2_fire"], STACK_DROP_FRAME)]

def bullet_hero_scale_at(f: float) -> float:
    """1.38x in open-air Bullet-Cam; 1.52x bold macro scale across cutaway (f575..1114); 1.44x trapped in payoff."""
    ff = float(f)
    if ff >= float(EV["teardown_start"]):
        if ff <= 1114.0:
            return _lerp(1.42, 1.54, smoothstep(575.0, 765.0, ff))
        return 1.44
    return SBC.v38_bullet_hero_scale(ff, [(2, 74), (363, 416), (530, 574)], hero_scale=1.38)

def bullet_mushroom_at(f: float) -> float:
    """Progressive 9mm nose flattening/mushrooming peaking sharply during 'melts the nose into slush' (f735..885)."""
    ff, f0, f1 = float(f), float(EV["teardown_start"]), float(EV["bullet_stop"])
    if ff <= f0: return 0.0
    early = 0.28 * smoothstep(f0, 735.0, ff)
    slush = 0.62 * smoothstep(735.0, 885.0, ff)
    final = 0.10 * smoothstep(885.0, f1, ff)
    return clamp01(early + slush + final)

def block24_drop_z_at(f: float) -> float:
    """Brisk 0.25s gravity drop (f417..432) + crisp damped neoprene bench settle bounce (f432..442) — ZERO levitation!"""
    ff = float(f)
    if ff <= 417.0: return Z_LINE + 0.220
    if ff <= 432.0:
        u = clamp01((ff - 417.0) / 15.0)
        return Z_LINE + 0.220 * (1.0 - u * u)
    if ff <= 442.0:
        dt = ff - 432.0
        return Z_LINE + 0.0075 * math.sin(math.pi * dt / 10.0) * math.exp(-0.18 * dt)
    return Z_LINE

def vise_clamp_progress(f: float) -> float: return smoothstep(446.0, float(EV["block_lock"]), float(f))
def slab6_progress_at(f: float) -> float: return clamp01((bullet_y_at(f) - Y_SLAB6_FRONT) / max(1e-5, SLAB6_D))
def cutaway_progress_at(f: float) -> float: return clamp01((bullet_y_at(f) - Y_BLOCK24_FRONT) / max(1e-5, Y_BULLET_STOP - Y_BLOCK24_FRONT))

def hero_gaze_at(f: float) -> Vec3:
    ff = float(f)
    if ff <= 416.0: return (0.0, Y_SLAB6_CTR, Z_LINE + 0.02)
    if ff <= 442.0: return (0.0, Y_BLOCK24_CTR, block24_drop_z_at(ff) + 0.03)
    if ff <= 488.0: return (0.0, _lerp(0.32, -0.08, smoothstep(442.0, 488.0, ff)), Z_LINE + 0.02)
    if ff <= 524.0: return (0.0, _lerp(-0.08, -0.92, smoothstep(488.0, 524.0, ff)), Z_LINE + 0.03)
    if ff <= 1114.0: return (0.0, Y_BLOCK24_CTR, Z_LINE + 0.02)
    return (0.48, -0.82, 1.56) if ff <= 1208.0 else (0.28, -0.45, 1.62)

def hero_expr_beats() -> list[tuple[int, str] | tuple[int, str, dict[str, Any]]]:
    return [
        (1, "curious"), (90, "tense"), (136, "flinch"), (185, "curious"),
        (417, "curious", {"head": (-2.5, -1.2, 3.8), "spine": (0.6, 0.0, 1.4)}),
        (434, "flinch", {"head": (3.2, 0.6, 1.8), "spine": (2.6, 0.0, 0.8), "jaw": 1.6,
                         "facs": {"FACS_BrowFurrow": 0.34, "FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20}}),
        (472, "curious", {"head": (1.6, 1.9, -2.4), "spine": (1.2, 0.6, -1.0)}),
        (516, "tense", {"head": (1.2, -0.9, 3.4), "spine": (2.5, 0.0, 1.4)}),
        (1059, "relief"),
        (1116, "relief", {"head": (1.8, 0.4, 2.6), "spine": (1.8, -0.6, 0.8)}),
        (1152, "relief_smirk", {"head": (-0.6, 1.8, 4.2), "spine": (0.8, 1.6, 2.0)}),
        (1186, "smirk", {"head": (-1.0, 2.2, 4.8), "spine": (0.4, 2.2, 2.6)}),
        (1206, "smirk"), (1284, "shock"),
    ]


_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (float(EV["ice_slab_hit"]), 0.0048), (432.0, 0.0032), (float(EV["block_lock"]), 0.0026),
    (float(EV["cone_crack_peak"]), 0.0024), (float(EV["bullet_stop"]), 0.0042), (float(EV["headshot_impact"]), 0.0052),
)


def _lin_cam(
    u: float, l0: Vec3, l1: Vec3, t0: Vec3, t1: Vec3, ln0: float, ln1: float,
    fs0: float, fs1: float, foc: Vec3 | None = None, roll: float = 0.0,
    orb: tuple[float, float, float] | None = None,
) -> tuple[Vec3, Vec3, float, float, float, float]:
    loc, tgt = _lv(l0, l1, u), _lv(t0, t1, u)
    if orb is not None: loc = SBC.v38_enhance_orbit_dolly(loc, tgt, u, orbit_deg=orb[0], dolly_m=orb[1], arc_z=orb[2])
    return (loc, tgt, _lerp(ln0, ln1, u), _lerp(fs0, fs1, u), math.dist(loc, tgt if foc is None else foc), roll)


def _with_shakes(ff: float, pose: tuple[Vec3, Vec3, float, float, float, float]) -> tuple[Vec3, Vec3, float, float, float, float]:
    dl, dt = SBC.v38_damped_shakes(ff, _SHAKE_EVENTS)
    if dl == (0.0, 0.0, 0.0) and dt == (0.0, 0.0, 0.0): return pose
    loc, tgt, ln, fs, foc, roll = pose
    return ((loc[0] + dl[0], loc[1] + dl[1], loc[2] + dl[2]), (tgt[0] + dt[0], tgt[1] + dt[1], tgt[2] + dt[2]), ln, fs, foc, roll)


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """12-beat V7 Overhaul 9:16 cinema camera choreography -> `(loc, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    ff, by = max(1.0, min(float(TOTAL_FRAMES), float(f))), bullet_y_at(f)
    if ff <= 74.0:  # 1A: Zero-gap Glock fire (f1..12) -> 10f whip -> Rear-3/4 Hero Bullet-Cam Chase (f22..74)
        return SBC.v38_shot1_cam_blend(ff, (0.94, -1.66, 1.13), (0.0, -1.33, 1.10), 48.0, 11.0, _bullet_mid_at, 74, f_fire=2, f_whip0=12, f_whip1=22, fstop_bc=7.1)
    if ff <= 126.0:  # 1B: Front-3/4 stakes showing 6" clear ice slab + tense hero safely behind bench
        return _lin_cam((ff - 75.0) / 51.0, (0.68, -1.26, 1.37), (0.62, -1.18, 1.38), (-0.09, 0.30, 1.29), (-0.09, 0.30, 1.30), 27.0, 29.0, 6.3, 6.3, (0.0, 0.24, 1.32), orb=(6.5, 0.11, 0.016))
    if ff <= 250.0:  # 1C: Crisp side-3/4 macro on shattering 6" crystal slab (hero > +2.8 NDC X off-frame, ZERO head slice!)
        return _with_shakes(ff, _lin_cam((ff - 127.0) / 123.0, (0.72, -0.06, 1.15), (0.74, 0.05, 1.14), (0.0, Y_SLAB6_CTR + 0.01, Z_LINE - 0.035), (0.0, Y_SLAB6_CTR + 0.01, Z_LINE - 0.035), 35.0, 36.5, 9.0, 9.0, (0.0, Y_SLAB6_CTR, Z_LINE), orb=(5.5, 0.08, 0.012)))
    if ff <= 362.0:  # 2: Rear-3/4 macro orbit inspecting shattered crystal exit crater & flying ice shards
        return _lin_cam((ff - 251.0) / 111.0, (0.76, 0.50, 1.20), (0.74, 0.38, 1.18), (0.0, Y_SLAB6_CTR + 0.01, Z_LINE - 0.015), (0.0, Y_SLAB6_CTR, Z_LINE - 0.015), 36.0, 38.0, 11.0, 11.0, (0.0, Y_SLAB6_BACK, Z_LINE), orb=(6.0, 0.09, 0.014))
    if ff <= 416.0:  # 3A: Wide continuous reverse Bullet-Cam framing lit bench, lab wall, Glock & reversing bullet (-4.5° bank)
        su, su_e = smoothstep(363.0, 416.0, ff), smoothstep(408.5, 416.0, ff)
        yt = max(-1.26, min(0.44, by))
        loc = (_lerp(_lerp(0.88, 1.14, math.sin(math.pi * su)), 0.80, su_e),
               _lerp(yt + _lerp(0.18, 0.06, su), -1.72, su_e), _lerp(1.24, 1.14, su))
        tgt = (0.0, _lerp(max(-1.32, yt - _lerp(0.16, 0.22, su)), -1.32, su_e), _lerp(1.115, 1.095, su_e))
        return (loc, tgt, _lerp(27.0, 36.0, su_e), 14.0, math.dist(loc, tgt), SBC.v38_rewind_bank_deg(ff, 363, 416, peak_deg=-4.5))
    if ff <= 524.0:  # 3B: Front-3/4 sweep as 24" ice block drops briskly (0.25s) & clamps into cryo-vise
        return _with_shakes(ff, _lin_cam((ff - 417.0) / 107.0, (0.88, -1.34, 1.42), (0.80, -1.26, 1.41), (-0.08, 0.30, 1.30), (-0.08, 0.30, 1.31), 25.5, 27.5, 7.1, 7.1, (0.0, Y_BLOCK24_CTR, 1.31), orb=(7.0, 0.13, 0.016)))
    if ff <= 574.0:  # 4A: Shot-2 Glock fire (f530) -> 10f whip -> Rear-3/4 Bullet-Cam with smooth pull-back (ZERO fog-wall crash!)
        wp = smoothstep(552.0, 574.0, ff)
        return SBC.v38_shot2_cam_blend(ff, (0.78, -1.72, Z_LINE + 0.02), (0.0, -1.31, Z_LINE - 0.02), 38.0, 11.0, _bullet_mid_at, EV["shot2_fire"], f_whip_delay=6, whip_frames=10, lens_bc=_lerp(31.0, 24.5, wp), fstop_bc=7.1, side_off=_lerp(0.049, 0.115, wp), back_off=_lerp(0.165, 0.275, wp), up_off=_lerp(0.018, 0.032, wp), target_pos=(0.0, Y_BLOCK24_FRONT, Z_LINE))
    if ff <= 764.0:  # 4B: ~16.8% pulled-back 12deg front-3/4 24" entry (f575..612, bul |NDC X|<=0.70) -> smooth push-in (f612..764)
        u_in, u_push = smoothstep(575.0, 612.0, ff), smoothstep(612.0, 764.0, ff)
        yc = _lerp(0.135, max(-0.04, min(0.18, by + 0.025)), u_push)
        loc = (_lerp(_lerp(1.223, 1.185, u_in), 0.72, u_push), _lerp(_lerp(-0.125, -0.118, u_in), yc - 0.20, u_push), _lerp(Z_LINE + 0.042, Z_LINE + 0.055, u_push))
        tgt = (0.0, yc, Z_LINE - 0.008)
        return _with_shakes(ff, (loc, tgt, _lerp(29.0, 43.0, u_push), 11.0, math.dist(loc, (0.0, by, Z_LINE)), 0.0))
    if ff <= 944.0:  # 4C: Dynamic 3/4 macro orbital push-in onto 1.52x mushrooming copper nose & high-res granular slush cone!
        u = smoothstep(765.0, 944.0, ff)
        yc = max(0.08, min(0.28, by - 0.015))
        loc = (_lerp(0.58, 0.48, u), yc + _lerp(-0.22, 0.15, u), Z_LINE + _lerp(0.068, 0.018, u))
        tgt = (0.0, yc, Z_LINE - 0.005)
        return (loc, tgt, _lerp(46.0, 56.0, u), 14.0, math.dist(loc, (0.0, by, Z_LINE)), 0.0)
    if ff <= 1114.0:  # 5: Continuous rear-3/4 arrest orbit (ZERO frozen frames f990..1114, ZERO hero torso edge slice!)
        u = (ff - 945.0) / 169.0
        su = 0.65 * u + 0.35 * smoothstep(945.0, 1114.0, ff)
        loc = (_lerp(0.78, 0.68, su), _lerp(0.45, 0.66, su), Z_LINE + _lerp(-0.010, 0.145, su))
        tgt = (0.0, _lerp(0.32, 0.35, su), Z_LINE - 0.005)
        return _with_shakes(ff, (loc, tgt, _lerp(37.0, 41.5, su), 14.0, math.dist(loc, (0.0, Y_BULLET_STOP, Z_LINE)), 0.0))
    if ff <= 1208.0:  # 6A: Hero relief grin behind crystal-clear intact 24" ice block (bullet visibly trapped inside!)
        return _lin_cam((ff - 1115.0) / 93.0, (0.78, -1.56, 1.44), (0.70, -1.46, 1.46), (-0.10, 0.34, 1.33), (-0.11, 0.36, 1.34), 26.5, 28.0, 4.5, 4.5, _lv(HERO_EYES_WORLD, (0.0, Y_BLOCK24_CTR, Z_LINE), 0.32), orb=(6.5, 0.13, 0.016))
    # 6B: Direct-cut V7 3D forehead bullet-hole shock close-up (overridden cleanly by apply_closeup_and_shake)
    return _with_shakes(ff, _lin_cam((ff - 1209.0) / 75.0, (0.28, -0.20, 1.62), (0.24, -0.14, 1.64), (-0.21, 0.89, 1.58), (-0.21, 0.89, 1.58), 46.0, 48.0, 4.0, 4.0, HERO_EYES_WORLD, orb=(4.0, 0.06, 0.010)))


camera_pose = camera_pose_tuple

def camera_pose_at(f: float) -> dict[str, Any]:
    loc, tgt, lens_mm, fstop, focus_dist, roll_deg = camera_pose_tuple(f)
    return {"loc": loc, "tgt": tgt, "lens": lens_mm, "lens_mm": lens_mm, "fstop": fstop, "focus": focus_dist, "focus_dist": focus_dist, "roll_deg": roll_deg}


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Primary subject 3D AABB `(min_xyz, max_xyz)` for 8-corner 9:16 framing QA."""
    ff, by = float(f), bullet_y_at(f)
    if ff <= 74.0:
        if ff <= 12.0: return ((-0.02, Y_GUN_REAR, Z_LINE - 0.11), (0.02, Y_MUZZLE + 0.02, Z_LINE + 0.025))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 126.0: return ((-0.13, Y_SLAB6_FRONT, Z_SLAB6_BASE), (0.13, Y_SLAB6_BACK, Z_SLAB6_TOP))
    if ff <= 362.0: return ((-0.14, Y_SLAB6_FRONT, Z_SLAB6_BASE), (0.14, Y_SLAB6_BACK + 0.03, Z_SLAB6_TOP))
    if ff <= 416.0: return ((-0.035, by - 0.035, Z_LINE - 0.035), (0.035, by + 0.035, Z_LINE + 0.035))
    if ff <= 524.0:
        zc = block24_drop_z_at(ff)
        return ((-0.15, Y_BLOCK24_FRONT, zc - 0.15), (0.15, Y_BLOCK24_BACK, zc + 0.15))
    if ff <= 574.0:
        if ff <= 536.0: return ((-0.02, Y_GUN_REAR, Z_LINE - 0.11), (0.02, max(Y_MUZZLE, by), Z_LINE + 0.025))
        return ((-BULLET_RAD, by - BULLET_LEN, Z_LINE - BULLET_RAD), (BULLET_RAD, by, Z_LINE + BULLET_RAD))
    if ff <= 612.0: return ((-0.15, Y_BLOCK24_FRONT, Z_BLOCK24_BASE), (0.02, Y_BLOCK24_BACK, Z_BLOCK24_TOP))
    if ff <= 764.0: return ((-0.06, max(Y_BLOCK24_FRONT, by - 0.08), Z_LINE - 0.08), (0.02, min(Y_BLOCK24_BACK, by + 0.08), Z_LINE + 0.08))
    if ff <= 944.0: return ((-0.04, max(Y_BLOCK24_FRONT, by - 0.055), Z_LINE - 0.06), (0.02, min(Y_BLOCK24_BACK, by + 0.045), Z_LINE + 0.06))
    if ff <= 1114.0: return ((-0.07, Y_BULLET_STOP - 0.08, Z_LINE - 0.10), (0.05, Y_BLOCK24_BACK, Z_LINE + 0.10))
    if ff <= 1208.0: return ((-0.34, Y_BLOCK24_FRONT, Z_BLOCK24_BASE), (0.15, 1.02, HERO_CROWN_Z))
    return ((-0.34, 0.86, 1.48), (-0.08, 1.04, HERO_CROWN_Z))
