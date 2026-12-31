"""p31_contract.py — S3-31 `how-many-bricks-stop-bullet` Pure-Python V7 SSOT Contract (ZERO bpy; <= 330L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import studio_bullet_cinema as SBC  # noqa: E402
from studio_wave4_qa import make_wave4_qa_frames  # noqa: E402

Vec3 = tuple[float, float, float]

EPISODE_SLUG = SLUG = "how-many-bricks-stop-bullet"
AUDIO_VERSION = "v7"
FPS, TOTAL_FRAMES = 60, 1254  # 20.9000s exact (locked to voice_manifest.json & gen_sfx.py)
DURATION_S = TOTAL_FRAMES / float(FPS)
RES_X, RES_Y, SENSOR_H_MM, SENSOR_W_MM = 1080, 1920, 36.0, 20.25
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # 1259 — inclusive last-frame visibility safety!

# Verified physical dimensions (meters) & exact horizontal collinear Act-1 trajectory (<= 0.1 mm error)
BULLET_LEN, BULLET_RAD = 0.0158, 0.00451
Z_GROUND, Z_BENCH, Z_STAND, Z_LINE = 0.000, 0.900, 1.050, 1.145
Y_MUZZLE, Y_TARGET = -0.940, 0.220
ACT1_MUZZLE_POS: Vec3 = (0.0, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS: Vec3 = (0.0, Y_TARGET, Z_LINE)
ACT1_MUZZLE_DIR: Vec3 = (0.0, 1.0, 0.0)
MUZZLE_POS, TARGET_POS = ACT1_MUZZLE_POS, ACT1_TARGET_POS

# Hollow ASTM C90 CMU cinderblock (390x190x190mm, 32mm face shells & webs)
CMU_W, CMU_D, CMU_H, CMU_WEB = 0.390, 0.190, 0.190, 0.032
CMU_Y0, CMU_Y1 = Y_TARGET, Y_TARGET + CMU_D  # 0.220 .. 0.410
CMU_CENTER: Vec3 = (0.0, 0.5 * (CMU_Y0 + CMU_Y1), Z_STAND + 0.5 * CMU_H)

# Solid kiln-fired red clay bricks (215x102x65mm each; 2 deep = 204mm x 3 courses = 195mm; stop at 168mm)
BRICK_W, BRICK_D, BRICK_H, BRICK_COURSES = 0.215, 0.102, 0.065, 3
BRICK1_Y0, BRICK1_Y1 = Y_TARGET, Y_TARGET + BRICK_D            # 0.220 .. 0.322
BRICK2_Y0, BRICK2_Y1 = BRICK1_Y1, BRICK1_Y1 + BRICK_D          # 0.322 .. 0.424
Y_STOP = Y_TARGET + 0.168                                      # 0.388 (168mm total / 66mm into Brick #2)
STOP_POS: Vec3 = (0.0, Y_STOP, Z_LINE)
BRICK_CENTER: Vec3 = (0.0, 0.5 * (BRICK1_Y0 + BRICK2_Y1), Z_STAND + 1.5 * BRICK_H)

# Veteran hero grounded on gravel pad behind range bench (+16cm back from tabletop rear Y=0.950; faces -Y)
HERO_POS: Vec3 = (0.0, 1.120, Z_GROUND)
HERO_YAW_RAD = 0.0
HERO_EYES_WORLD: Vec3 = (0.0, 0.990, 1.642)
HERO_FOREHEAD_WORLD: Vec3 = (0.0, 0.970, 1.690)
HERO_CROWN_WORLD: Vec3 = (0.0, 1.074, 1.785)

# Outdoor sunlit masonry test yard & camera bounds
ROOM_BOUNDS = (-6.0, 6.0, -4.0, 7.2, 0.0, 4.5)
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 4.5, -3.2, 5.5, 0.25, 3.8

# Exact VO- & SFX-locked event frames (100% match with audio/gen_voice.py & audio/gen_sfx.py)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16,
    "cinderblock_hit": 106, "shot1_hit": 106, "act1_hit": 106,
    "spall_explode": 128, "spall_spray": 210,
    "rewind_start": 360, "rewind_end": 402, "brick_stack_1": 426, "brick_stack_2": 474,
    "shot2_fire": 520, "fire_2": 520, "brass_casing_2": 534, "bullet_cam_2": 538,
    "cutaway_start": 560, "brick1_crack": 576, "brick2_crumble": 744, "cutaway_end": 906,
    "bgm_silence_start": 1008,  # 16.8000s (300ms exact digital silence)
    "bullet_stop": 1026,        # 17.1000s ("stops dead.")
    "bgm_resume": 1026, "dust_settle": 1086,
    "headshot_fire": 1182, "headshot_impact": 1186, "headshot_exit": 1190,  # 19.7000s V7 shock climax
}

BEATS: dict[str, tuple[int, int]] = {
    "1A_GUN_BULLET_CAM": (1, 106),
    "1B_CMU_EXPLODE": (107, 209),
    "1C_SPALL_HERO": (210, 359),
    "2A_BANKED_REWIND": (360, 402),
    "2B_STACK_BRICKS": (403, 519),
    "3A_SHOT2_BULLET_CAM": (520, 559),
    "3B_CUTAWAY_BRICK1": (560, 743),
    "3C_CUTAWAY_SHEAR_DOLLY": (744, 905),
    "3D_CUTAWAY_MACRO_STOP": (906, 1065),
    "4A_DUST_HERO_SMILE": (1066, 1181),
    "4B_HEADSHOT_CLIMAX": (1182, TOTAL_FRAMES),
}

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (106, 209, 359, 402, 519, 559, 743, 905, 1065, 1181)
HERO_WINDOWS: tuple[tuple[int, int], ...] = (
    (107, 209), (210, 359), (403, 519), (1066, 1181), (1182, TOTAL_FRAMES),
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 400, "max_end_s": 19.64,
}
SUBTITLE_QA_FRAMES: tuple[int, ...] = (135, 645, 1155)
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES, cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)

# Visibility windows: CMU fractures IMMEDIATELY on impact f=106 (zero intact hold / zero f=128 vanish pop!)
CMU_INTACT_WIN, CMU_SHATTER_WIN, CUTAWAY_WIN = (1, 105), (106, 402), (560, 1065)
BRICK_EXT_WINS = ((403, 559), (1066, STACK_DROP_FRAME))
BULLET_VIS_WINS = ((2, 240), (360, 402), (520, 1065))

_SHAKE_EVENTS: tuple[tuple[float, float], ...] = (
    (106.0, 0.009), (128.0, 0.013), (426.0, 0.005), (474.0, 0.007),
    (560.0, 0.005), (576.0, 0.005), (744.0, 0.004), (906.0, 0.003), (1026.0, 0.006),
)


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _ss(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _add3(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def bullet_pos_at(f: float) -> Vec3:
    """Deterministic collinear 9mm bullet trajectory (0.000mm ray error on Act 1 & Shot 2; recessed in cutaway)."""
    ff = float(f)
    if ff <= 2.0:
        return (0.0, Y_MUZZLE, Z_LINE)
    if ff <= 22.0:
        return (0.0, _lerp(Y_MUZZLE, -0.780, _clamp((ff - 2.0) / 20.0, 0.0, 1.0) ** 1.05), Z_LINE)
    if ff <= 106.0:
        return (0.0, _lerp(-0.780, Y_TARGET, _clamp((ff - 22.0) / 84.0, 0.0, 1.0)), Z_LINE)
    if ff <= 128.0:
        return (0.0, _lerp(Y_TARGET, CMU_Y1, _clamp((ff - 106.0) / 22.0, 0.0, 1.0)), Z_LINE)
    if ff < 360.0:
        return (0.0, CMU_Y1 + 0.015 * (ff - 128.0), Z_LINE)
    if ff <= 402.0:
        return (0.0, _lerp(CMU_Y1, Y_MUZZLE, _ss(360.0, 402.0, ff)), Z_LINE)
    if ff < 520.0:
        return (0.0, Y_MUZZLE, Z_LINE)
    if ff <= 537.0:
        return (0.0, _lerp(Y_MUZZLE, -0.740, _clamp((ff - 520.0) / 17.0, 0.0, 1.0) ** 1.05), Z_LINE)
    if ff <= 559.0:
        return (0.0, _lerp(-0.740, Y_TARGET, _clamp((ff - 537.0) / 22.0, 0.0, 1.0)), Z_LINE)
    # Recessed organically half-inside carved bore channel (-X concave pocket) so mushroomed nose buries into Brick #2!
    x_cut = -0.0012 * _ss(559.0, 563.0, ff) - 0.0020 * _ss(850.0, 1020.0, ff)
    if ff <= 744.0:
        u = _clamp((ff - 560.0) / 184.0, 0.0, 1.0)
        return (x_cut, BRICK1_Y0 + BRICK_D * (1.0 - (1.0 - u) ** 1.45), Z_LINE)
    if ff <= 1026.0:
        u = _clamp((ff - 744.0) / 282.0, 0.0, 1.0)
        return (x_cut, BRICK2_Y0 + (Y_STOP - BRICK2_Y0) * (1.0 - (1.0 - u) ** 1.85), Z_LINE)
    return (x_cut, Y_STOP, Z_LINE)


def bullet_scale_at(f: float) -> float:
    """1.38x open-air Bullet-Cam + Rewind macro scale; bold 1.16x mushroomed macro inside Brick #2."""
    ff = float(f)
    if 560.0 <= ff <= 1065.0:
        return _lerp(1.04, 1.16, _ss(744.0, 1005.0, ff))
    return SBC.v38_bullet_hero_scale(ff, ((2, 106), (360, 402), (520, 559)), hero_scale=1.38, ramp=6)


def bullet_mushroom_at(f: float) -> float:
    """Heavy copper FMJ nose pancaking inside Brick #1 (0->0.72) and Brick #2 dead-stop (0.72->1.00 by f=980)."""
    ff = float(f)
    if ff < 560.0:
        return 0.0
    if ff <= 744.0:
        return 0.72 * _ss(560.0, 744.0, ff)
    return _lerp(0.72, 1.0, _ss(744.0, 980.0, ff)) if ff <= 980.0 else 1.0


def is_hero_beat(f: float) -> bool:
    fi = int(round(float(f)))
    return any(a <= fi <= b for a, b in HERO_WINDOWS)


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Active hero subject AABB for strict 8-corner 9:16 NDC framing verification."""
    ff = float(f)
    if ff <= 12.0 or (520.0 <= ff <= 527.0):
        return ((-0.025, Y_MUZZLE - 0.14, Z_LINE - 0.085), (0.025, Y_MUZZLE + 0.02, Z_LINE + 0.035))
    if ff <= 106.0 or (527.0 < ff <= 559.0):
        bp = bullet_pos_at(ff)
        return ((bp[0] - 0.014, bp[1] - 0.018, bp[2] - 0.014), (bp[0] + 0.014, bp[1] + 0.018, bp[2] + 0.014))
    if ff <= 209.0:
        return ((-0.195, CMU_Y0, Z_STAND), (0.195, 1.06, 1.77))
    if ff <= 359.0:
        return ((-0.16, 0.40, 1.08), (0.16, 1.08, 1.77))
    if ff <= 402.0:
        bp = bullet_pos_at(ff)
        return ((bp[0] - 0.014, bp[1] - 0.016, bp[2] - 0.014), (bp[0] + 0.014, bp[1] + 0.016, bp[2] + 0.014))
    if ff <= 519.0:
        return ((-0.136, BRICK1_Y0, Z_STAND), (0.136, 1.06, 1.77))
    if ff <= 743.0:
        return ((-0.022, 0.222, 1.095), (0.014, 0.324, 1.195))
    if ff <= 905.0:
        return ((-0.022, 0.288, 1.100), (0.014, 0.384, 1.190))
    if ff <= 1065.0:
        return ((-0.014, 0.362, 1.122), (0.014, 0.402, 1.168))
    if ff <= 1181.0:
        return ((-0.14, 0.36, 1.10), (0.14, 1.08, 1.77))
    return ((-0.11, 0.94, 1.44), (0.11, 1.08, 1.77))


def camera_pose_at(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Full 9:16 cinema camera choreography `(loc, tgt, lens_mm, fstop, focus_m, roll_deg)`."""
    ff = float(f)
    if ff <= 106.0:
        return SBC.v38_shot1_cam_blend(
            ff, (0.44, -1.26, 1.22), (0.0, -0.99, 1.125), 40.0, 3.2, bullet_pos_at,
            beat1a_end=106, f_fire=2, f_whip0=12, f_whip1=22, travel_dir=ACT1_MUZZLE_DIR,
            side_sign=1.0, lens_bc=29.0, fstop_bc=5.6, side_off=0.049, back_off=0.146, up_off=0.018,
        )
    if ff <= 209.0:
        u = _clamp((ff - 107.0) / 102.0, 0.0, 1.0)
        tgt = (0.0, 0.54, 1.35)
        loc = SBC.v38_enhance_orbit_dolly((0.58, -1.50, 1.40), tgt, u, orbit_deg=-7.0, dolly_m=0.12, arc_z=0.018)
        lens, fstop, roll = _lerp(32.0, 34.0, _ss(0.0, 1.0, u)), 4.0, 0.0
    elif ff <= 359.0:
        u = _clamp((ff - 210.0) / 149.0, 0.0, 1.0)
        tgt = (0.0, 0.72, 1.38)
        loc = SBC.v38_enhance_orbit_dolly((-0.58, -1.26, 1.46), tgt, u, orbit_deg=8.0, dolly_m=0.14, arc_z=0.016)
        lens, fstop, roll = _lerp(33.5, 37.0, _ss(0.0, 1.0, u)), 3.6, 0.0
    elif ff <= 402.0:
        # Hero Bullet-Cam macro chase in reverse with immediate -2.6..-4.5 deg Hollywood banked roll!
        u, bp = _clamp((ff - 360.0) / 42.0, 0.0, 1.0), bullet_pos_at(ff)
        loc = (0.068, bp[1] + 0.142, Z_LINE + 0.018 + 0.008 * math.sin(math.pi * u))
        tgt = (-0.010, bp[1] - 0.055, Z_LINE - 0.002)
        lens, fstop, roll = 32.0, 5.6, -4.5 * math.sin(math.pi * (0.20 + 0.60 * u))
    elif ff <= 519.0:
        u = _clamp((ff - 403.0) / 116.0, 0.0, 1.0)
        tgt = (0.0, 0.54, 1.34)
        loc = SBC.v38_enhance_orbit_dolly((0.56, -1.36, 1.40), tgt, u, orbit_deg=-6.0, dolly_m=0.12, arc_z=0.016)
        lens, fstop, roll = _lerp(33.0, 36.0, _ss(0.0, 1.0, u)), 4.0, 0.0
    elif ff <= 559.0:
        # Strict 180-deg +X side match with Shot 1 -> left-to-right bullet travel & gold GOYAL S MO visible!
        return SBC.v38_shot2_cam_blend(
            ff, (0.44, -1.26, 1.22), (0.0, -0.99, 1.125), 40.0, 3.2, bullet_pos_at,
            f_fire=520, f_whip_delay=7, whip_frames=10, travel_dir=ACT1_MUZZLE_DIR,
            side_sign=1.0, lens_bc=29.0, fstop_bc=5.6, side_off=0.049, back_off=0.146, up_off=0.018,
            target_pos=ACT1_TARGET_POS,
        )
    elif ff <= 743.0:
        u = _ss(560.0, 743.0, ff)
        tgt = (-0.006, _lerp(0.266, 0.278, u), Z_LINE)
        loc = (_lerp(0.49, 0.44, u), _lerp(0.08, 0.16, u), _lerp(1.195, 1.172, u))
        lens, fstop, roll = _lerp(46.0, 52.0, u), 7.1, 0.0
    elif ff <= 905.0:
        u = _ss(744.0, 905.0, ff)
        tgt = (-0.006, _lerp(0.330, 0.344, u), Z_LINE)
        loc = (_lerp(0.47, 0.43, u), _lerp(0.49, 0.35, u), _lerp(1.095, 1.155, u))
        lens, fstop, roll = _lerp(48.0, 56.0, u), 8.0, 0.0
    elif ff <= 1065.0:
        u, h = _ss(906.0, 1026.0, ff), _ss(1026.0, 1065.0, ff)
        tgt = (-0.002, _lerp(0.378, 0.384, u), Z_LINE)
        loc = (_lerp(0.43, 0.375, u) - 0.010 * h, _lerp(0.350, 0.386, u), _lerp(1.172, 1.158, u))
        lens, fstop, roll = _lerp(86.0, 92.0, u) + 2.0 * h, 9.0, 0.0
    elif ff <= 1181.0:
        u = _clamp((ff - 1066.0) / 115.0, 0.0, 1.0)
        tgt = (0.0, 0.64, 1.38)
        loc = SBC.v38_enhance_orbit_dolly((-0.56, -1.12, 1.42), tgt, u, orbit_deg=7.5, dolly_m=0.14, arc_z=0.014)
        lens, fstop, roll = _lerp(34.5, 38.5, _ss(0.0, 1.0, u)), 3.4, 0.0
    else:
        # Coaxial sky-backed climax (refined in p31_climax_polish directly from evaluated V7_HeadHole_Axis!)
        u = _ss(1187.0, 1218.0, ff)
        loc = (_lerp(0.28, 0.26, u), _lerp(-0.46, -0.37, u), _lerp(1.50, 1.46, u))
        tgt = (0.0, 0.80, _lerp(1.51, 1.525, u))
        lens, fstop, roll = _lerp(39.0, 43.0, u), 5.6, 0.0

    is_cut_adj = int(round(ff)) in HARD_CUT_PRE_FRAMES or (int(round(ff)) - 1) in HARD_CUT_PRE_FRAMES
    if not is_cut_adj:
        dl, dt = SBC.v38_damped_shakes(ff, _SHAKE_EVENTS)
        loc, tgt = _add3(loc, dl), _add3(tgt, dt)
        if ff < 560.0 or ff > 1065.0:
            hl, hr = SBC.loop_handheld_offset(ff, TOTAL_FRAMES, lens, amp_m=0.0018, amp_deg=0.14, active=(ff < 1182.0))
            loc, roll = _add3(loc, hl), roll + hr

    if 1066.0 <= ff <= 1181.0:
        focus = SBC.diopter_focus_lerp(math.dist(loc, BRICK_CENTER), math.dist(loc, HERO_EYES_WORLD), _ss(1066.0, 1112.0, ff))
    elif ff >= 1182.0:
        focus = math.dist(loc, HERO_FOREHEAD_WORLD)
    elif 560.0 <= ff <= 1065.0 or 360.0 <= ff <= 402.0:
        focus = math.dist(loc, bullet_pos_at(ff))
    else:
        focus = math.dist(loc, tgt)
    return (loc, tgt, float(lens), float(fstop), max(0.05, float(focus)), float(roll))


camera_pose_tuple = camera_pose_at


def hero_gaze_world_at(f: float) -> Vec3:
    """Eye-led hero gaze target: watches CMU explode -> squints at spall -> watches bricks stack -> smiles at lens."""
    ff = float(f)
    if ff < 210.0:
        return CMU_CENTER
    if ff < 360.0:
        return (0.04 if ff < 280.0 else -0.04, 0.36, 1.16)
    if ff < 1106.0:
        return BRICK_CENTER
    return camera_pose_at(ff)[0]


# Multi-beat living acting: -10deg CMU shatter flinch (f=112..150), somatic blinks & breathing (f=240..359)!
HERO_EXPR_BEATS: tuple[tuple[int, str, dict[str, Any]], ...] = (
    (1, "curious", {"head": (13.0, -1.0, 2.0), "neck": (5.5, 0.0, 0.8), "spine": (3.5, 0.0, 0.5)}),
    (102, "tense", {"head": (14.5, 0.0, 1.2), "neck": (6.0, 0.0, 0.5), "spine": (4.0, 0.0, 0.5), "lid": 2.6}),
    (112, "flinch", {"head": (-6.5, -3.2, 4.2), "neck": (-5.0, 0.0, 1.4), "spine": (-10.5, 0.0, -1.2), "jaw": 6.4, "lid": 7.8}),
    (142, "flinch", {"head": (-5.0, 2.6, -3.4), "neck": (-4.0, 0.0, -1.0), "spine": (-9.5, 0.0, 0.8), "jaw": 5.2, "lid": 7.0}),
    (176, "flinch", {"head": (5.5, 2.0, -3.0), "neck": (2.0, 0.0, -1.0), "spine": (-2.5, 0.0, -0.6), "jaw": 2.6, "lid": 4.8}),
    (216, "flinch", {"head": (8.0, -3.0, 5.2), "neck": (3.0, 0.0, 1.8), "spine": (-2.0, 0.0, 1.0), "jaw": 3.2, "lid": 5.2}),
    (248, "tense", {"head": (13.0, 1.8, -3.2), "neck": (5.2, 0.0, -1.2), "spine": (1.8, 0.0, -0.8), "jaw": 0.6, "lid": 3.2}),
    (270, "tense", {"head": (12.6, 0.8, -1.2), "neck": (5.0, 0.0, -0.4), "spine": (3.4, 0.0, -0.2), "jaw": 0.0, "lid": 13.8, "facs": {"FACS_Blink_Both": 0.94}}),
    (277, "tense", {"head": (13.5, 0.4, -0.6), "neck": (5.4, 0.0, -0.2), "spine": (2.0, 0.0, 0.2), "jaw": 0.0, "lid": 2.4}),
    (308, "tense", {"head": (11.2, -2.0, 3.6), "neck": (4.4, 0.0, 1.2), "spine": (0.8, 0.0, 0.8), "jaw": 0.4, "lid": 3.8}),
    (330, "tense", {"head": (12.2, -1.2, 2.2), "neck": (4.8, 0.0, 0.8), "spine": (3.0, 0.0, 0.4), "jaw": 0.0, "lid": 13.5, "facs": {"FACS_Blink_Both": 0.92}}),
    (337, "curious", {"head": (13.0, -0.6, 1.4), "neck": (5.2, 0.0, 0.5), "spine": (1.8, 0.0, 0.2), "jaw": 0.0, "lid": 1.6}),
    (405, "curious", {"head": (14.0, -1.2, 2.2), "neck": (5.8, 0.0, 0.8), "spine": (3.8, 0.0, 0.6)}),
    (468, "curious", {"head": (16.2, 1.4, -2.0), "neck": (6.4, 0.0, -0.8), "spine": (4.2, 0.0, -0.4)}),
    (1066, "relief", {"head": (15.0, -0.8, 2.0), "neck": (6.0, 0.0, 0.8), "spine": (3.8, 0.0, 0.5), "lid": -0.8}),
    (1100, "relief", {"head": (8.5, 2.0, -2.5), "neck": (3.2, 0.0, -0.8), "spine": (2.4, 0.0, -0.5), "lid": -1.6}),
    (1134, "smirk", {"head": (1.2, 2.2, 3.8), "neck": (0.4, 0.0, 1.2), "spine": (1.4, 0.0, 1.0), "lid": -1.5}),
    (1168, "relief_smirk", {"head": (0.2, 0.6, 0.6), "neck": (0.0, 0.0, 0.2), "spine": (1.0, 0.0, 0.2), "lid": -1.4}),
    (1181, "relief_smirk", {"head": (0.0, 0.0, 0.0), "neck": (0.0, 0.0, 0.0), "spine": (0.8, 0.0, 0.0), "lid": -1.4}),
    (1254, "relief_smirk", {"head": (0.0, 0.0, 0.0), "neck": (0.0, 0.0, 0.0), "spine": (0.8, 0.0, 0.0), "lid": -1.4}),
)
