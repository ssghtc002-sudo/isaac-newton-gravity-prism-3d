"""cornershot_contract.py — Episode #7 CornerShot Hinge Gun Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "cornershot-hinge-gun"
AUDIO_VERSION = "v3_cornershot_sync"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "pistol_blendkit_id": "57046a86-0d6b-4253-a105-462afcfe3c26",
    "pistol_blendkit_query": "Glock",
    "ammo_blendkit_id": "4f000bdf-e84f-4f94-a880-c105f9ad4560",
    "ammo_blendkit_query": "9mm Parabellum",
    "hdri_sky": "courtyard",
    "hdri_file": "courtyard_4k.exr",
    "pbr_metal": "metal_plate",
    "pbr_concrete": "concrete_floor_worn_001",
    "pbr_asphalt": "asphalt_pit_lane",
}

# Verified right-handed transform (det=+1) for Blendkit Glock `Box.001` (14,835 verts, 22 shells):
# Maps muzzle to X_g=0, bore to (Y_g=0, Z_g=0), right/ejection side to -Y_g, slide rear X_g=-0.268.
GLOCK_CANON_ROWS: tuple[tuple[float, float, float, float], ...] = (
    (0.0, -1.0, 0.0, -0.2160), (0.0, 0.0, -1.0, 0.0175),
    (1.0, 0.0, 0.0, -0.0645), (0.0, 0.0, 0.0, 1.0),
)

# Canonical World Coords: Central vertical 63° steel hinge at (0, 0, 0).
# Rear stock stays shielded behind cover along -X; front carriage + Glock swings 0° -> +60° toward +Y.
HINGE_POS = (0.0, 0.0, 0.0)
HINGE_MAX_MECH_DEG, HINGE_SWING_DEG, HINGE_RADIUS = 63.0, 60.0, 0.032
HINGE_Z_MIN, HINGE_Z_MAX = -0.056, 0.038

STOCK_REAR_X = -0.440
REAR_TRIGGER_POS = (-0.160, 0.0, -0.036)
LCD_SCREEN_POS = (-0.175, -0.068, 0.028)
LCD_SCREEN_SIZE = (0.088, 0.056)
BRAND_MARK = "GOYAL S MO CS-07"
BRAND_POS = (-0.048, -0.029, -0.004)

# Front-Carriage Local Coordinates (hinge pivot at origin; Glock shifted +0.328m along +lx):
CARRIAGE_LEN_M, GLOCK_MOUNT_X, GLOCK_SLIDE_REAR_LX = 0.342, 0.328, 0.060
GLOCK_TRIGGER_LOCAL = (0.173, 0.0, -0.036)
GLOCK_CHAMBER_LX, GLOCK_MUZZLE_LX = 0.210, 0.328
GLOCK_EJECT_LOCAL = (0.206, -0.012, 0.004)
OPTIC_LENS_LOCAL = (0.342, 0.0, -0.044)
LASER_EMITTER_LOCAL = (0.340, 0.0, -0.056)
LINKAGE_STROKE_M, SLIDE_RECOIL_MAX_M = 0.012, -0.026

# Mode C Urban Tactical Concrete Corner Pillar (leading chipped corner edge at X=+0.02, Y=+0.18)
PILLAR_MIN = (-0.480, 0.180, -1.400)
PILLAR_MAX = (0.020, 0.800, 1.800)
PILLAR_CORNER_XY = (0.020, 0.180)

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_HINGE_SWING": (1, 240), "B2_OPTIC_FEED": (241, 480),
    "B3_LINKAGE_CUTAWAY": (481, 740), "B4_BLIND_CORNER_FIRE": (741, 960),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_hinge_swing", 1, 240), ("2_onetake_optic_lcd_feed", 241, 480),
    ("3_onetake_linkage_cutaway", 481, 740), ("4_onetake_blind_corner_fire", 741, 960),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "hinge_unlock": 28, "swing_start": 45, "swing_lock_60": 210, "camera_lock_on": 340,
    "rear_trigger_pull": 505, "linkage_transfer": 565, "front_trigger_break": 685,
    "bgm_silence_start": 735, "bgm_resume": 755, "shot_fire": 756,
    "slide_kick": 760, "casing_eject": 774,
}

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_hinge_swing", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
        "text": "A CornerShot rifle bends sixty degrees around any solid concrete wall.",
    },
    {
        "id": "b2_optic_feed", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
        "text": "Its barrel camera beams a live target view straight to the screen.",
    },
    {
        "id": "b3_linkage_cutaway", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
        "text": "Pull the rear trigger, and a steel linkage fires the front pistol.",
    },
    {
        "id": "b4_blind_corner_fire", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
        "text": "It lands shots around blind corners while keeping the shooter hidden.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (18, 120, 215, 340, 455, 615, 762, 910)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp3(
    a: tuple[float, float, float], b: tuple[float, float, float], t: float,
) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def hinge_angle_deg(f: float) -> float:
    """Central CNC steel hinge angle: 0.0° straight -> smooth S-curve -> 60.0° locked around wall."""
    return HINGE_SWING_DEG * smoothstep(45.0, 210.0, f)


def hinge_latch_retract_m(f: float) -> float:
    """Stainless steel hinge detent pin retraction (0 -> +0.008 m during f=28..210, locks at f=210)."""
    if f <= 26.0 or f >= 216.0:
        return 0.0
    if f <= 42.0:
        return 0.008 * smoothstep(26.0, 42.0, f)
    return 0.008 if f <= 200.0 else 0.008 * (1.0 - smoothstep(200.0, 216.0, f))


def front_local_to_world(lx: float, ly: float, lz: float, f: float) -> tuple[float, float, float]:
    """Rotate a front-carriage local point around the vertical +Z hinge axis at (0, 0, 0)."""
    th = math.radians(hinge_angle_deg(f))
    c, s = math.cos(th), math.sin(th)
    return (lx * c - ly * s, lx * s + ly * c, lz)


def barrel_dir_world(f: float) -> tuple[float, float, float]:
    """Unit world direction vector of the 60°-pivoting Glock bore."""
    th = math.radians(hinge_angle_deg(f))
    return (math.cos(th), math.sin(th), 0.0)


def video_feed_pulse(f: float) -> float:
    """Normalized [0..1] optical video-link acquisition & crosshair lock pulse (peaks f=340..480)."""
    if f <= 220.0:
        return 0.25
    if f <= 340.0:
        return lerp(0.25, 1.0, smoothstep(220.0, 340.0, f))
    return 0.88 + 0.12 * math.sin((f - 340.0) * 0.14)


def rear_trigger_t(f: float) -> float:
    """Normalized [0..1] rear operator trigger squeeze (f=505..675), held through fire, reset f=900."""
    if f <= 505.0 or f >= 900.0:
        return 0.0
    if f <= 675.0:
        return smoothstep(505.0, 675.0, f)
    return 1.0 if f <= 830.0 else (1.0 - smoothstep(830.0, 900.0, f))


def linkage_stroke(f: float) -> float:
    """Normalized [0..1] articulated steel pushrod & hinge bell-crank stroke around the 60° pivot."""
    if f <= 520.0 or f >= 905.0:
        return 0.0
    if f <= 685.0:
        return smoothstep(520.0, 685.0, f)
    return 1.0 if f <= 835.0 else (1.0 - smoothstep(835.0, 905.0, f))


def front_trigger_t(f: float) -> float:
    """Normalized [0..1] front Glock trigger pull driven by linkage (breaks crisply @ f=685)."""
    if f <= 595.0 or f >= 905.0:
        return 0.0
    if f <= 685.0:
        return smoothstep(595.0, 685.0, f)
    return 1.0 if f <= 835.0 else (1.0 - smoothstep(835.0, 905.0, f))


def xray_envelope(f: float) -> float:
    """Normalized [0..1] Beat-3 crystal-clear optical X-ray envelope (f=474..746, sealed before shot)."""
    if f <= 474.0 or f >= 746.0:
        return 0.0
    if f <= 496.0:
        return smoothstep(474.0, 496.0, f)
    return 1.0 if f <= 724.0 else (1.0 - smoothstep(724.0, 746.0, f))


def sear_drop_t(f: float) -> float:
    """Normalized [0..1] internal Glock cruciform sear drop right at EV['front_trigger_break']=685."""
    if f <= 668.0 or f >= 840.0:
        return 0.0
    if f <= 686.0:
        return smoothstep(668.0, 686.0, f)
    return 1.0 if f <= 790.0 else (1.0 - smoothstep(790.0, 840.0, f))


def striker_offset_m(f: float) -> float:
    """Internal chrome striker local +lx travel: cocks back -6.5mm -> snaps forward +7.5mm @ f=685."""
    if f <= 595.0 or f >= 840.0:
        return 0.0
    if f <= 684.0:
        return -0.0065 * smoothstep(595.0, 684.0, f)
    if f <= 694.0:
        return lerp(-0.0065, 0.0075, smoothstep(684.0, 694.0, f))
    return 0.0075 if f <= 758.0 else lerp(0.0075, 0.0, smoothstep(758.0, 840.0, f))


def slide_recoil_m(f: float) -> float:
    """Front Glock steel slide local -lx blowback recoil: 0 -> -0.026 m (f=760..792) -> 0 (f=875)."""
    if f <= 760.0 or f >= 875.0:
        return 0.0
    return SLIDE_RECOIL_MAX_M * (smoothstep(760.0, 792.0, f) if f <= 792.0 else (1.0 - smoothstep(792.0, 875.0, f)))


def chassis_recoil_x(f: float) -> float:
    """Damped rearward recoil ripple (-X) through the locked CNC hinge after shot_fire (f=760..850)."""
    if f <= 760.0 or f >= 850.0:
        return 0.0
    dt = (f - 760.0) / 90.0
    return -0.0065 * math.sin(dt * math.pi) * math.exp(-3.2 * dt)


def muzzle_flash_intensity(f: float) -> float:
    """Normalized [0..1] AgX molten amber-gold muzzle flash envelope peaking at f=756..776."""
    if f < 756.0 or f > 798.0:
        return 0.0
    return smoothstep(756.0, 764.0, f) if f <= 764.0 else (1.0 - smoothstep(764.0, 798.0, f))


def bullet_world_pos(f: float) -> tuple[float, float, float]:
    """9mm copper bullet traveling along exact 60°-rotated barrel vector (chamber -> muzzle -> alley)."""
    if f <= 756.0:
        return front_local_to_world(GLOCK_CHAMBER_LX, 0.0, 0.0, f)
    if f <= 792.0:
        u = (f - 756.0) / 36.0
        return front_local_to_world(lerp(GLOCK_CHAMBER_LX, GLOCK_MUZZLE_LX, 0.25 * u * u + 0.75 * u), 0.0, 0.0, f)
    m_pos = front_local_to_world(GLOCK_MUZZLE_LX, 0.0, 0.0, f)
    dx, dy, dz = barrel_dir_world(f)
    dist = (f - 792.0) * 0.0042
    return (m_pos[0] + dx * dist, m_pos[1] + dy * dist, m_pos[2] + dz * dist)


def casing_eject_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Spent 9mm brass casing spinning out the 60°-rotated Glock port away from concrete wall (f=774..935)."""
    port = front_local_to_world(*GLOCK_EJECT_LOCAL, f)
    if f < 774.0 or f > 935.0:
        return (False, port, (0.0, 0.0, 0.0))
    th = math.radians(hinge_angle_deg(f))
    nx, ny = math.sin(th), -math.cos(th)
    t = clamp((f - 774.0) / 145.0, 0.0, 1.12)
    loc = (
        port[0] + (0.210 * nx - 0.045 * math.cos(th)) * t,
        port[1] + (0.210 * ny - 0.045 * math.sin(th)) * t,
        port[2] + 0.135 * t - 0.210 * t * t,
    )
    return (True, loc, (0.3 + 5.8 * t, -0.4 - 9.6 * t, th + 4.4 * t))


# Unique CornerShot One-Take Camera (Continuous Catmull-Rom, strict cam_y < 0, zero pillar occlusion)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   ( 0.22, -0.82,  0.14), ( 0.11,  0.00, -0.035), 34.0, 8.0,  1.6),
    (75.0,  ( 0.28, -0.80,  0.15), ( 0.10,  0.04, -0.035), 35.0, 8.0,  0.8),
    (165.0, ( 0.36, -0.74,  0.16), ( 0.08,  0.10, -0.035), 35.0, 8.0, -0.8),
    (240.0, ( 0.44, -0.66,  0.12), ( 0.09,  0.14, -0.035), 36.0, 8.0, -1.6),
    (340.0, ( 0.36, -0.26,  0.05), ( 0.14,  0.24, -0.030), 42.0, 8.0, -2.0),
    (415.0, ( 0.06, -0.44,  0.08), (-0.02,  0.06, -0.010), 40.0, 8.0,  0.8),
    (480.0, (-0.18, -0.50,  0.06), (-0.15, -0.04, -0.002), 42.0, 8.0,  1.6),
    (545.0, (-0.12, -0.43,  0.01), (-0.10, -0.01, -0.036), 40.0, 8.0,  1.0),
    (615.0, ( 0.10, -0.40,  0.02), ( 0.00,  0.01, -0.030), 40.0, 8.0,  0.0),
    (660.0, ( 0.32, -0.33,  0.03), ( 0.05,  0.08, -0.032), 39.0, 8.0, -0.9),
    (705.0, ( 0.37, -0.37,  0.05), ( 0.08,  0.13, -0.030), 39.0, 8.0, -1.2),
    (755.0, ( 0.38, -0.76,  0.14), ( 0.08,  0.13, -0.035), 35.0, 8.0, -1.2),
    (855.0, ( 0.24, -0.94,  0.17), ( 0.04,  0.12, -0.035), 34.0, 7.1, -0.4),
    (960.0, ( 0.14, -1.08,  0.19), (-0.01,  0.11, -0.040), 33.0, 7.1,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous CornerShot One-Take Camera (Catmull-Rom, f/7.1..8.0, 9:16 safe NDC)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots, seg = _CAM_KNOTS, len(_CAM_KNOTS) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 5.6, 9.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active mechanical focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 240.0:
        p0, p1 = front_local_to_world(0.0, 0.0, 0.0, f), front_local_to_world(0.24, 0.0, 0.0, f)
        return ((min(p0[0], p1[0]) - 0.030, min(p0[1], p1[1]) - 0.026, -0.125),
                (max(p0[0], p1[0]) + 0.030, max(p0[1], p1[1]) + 0.026, 0.045))
    if f <= 480.0:
        p_h, p_c, p_l = front_local_to_world(0.18, 0.0, -0.025, f), front_local_to_world(0.28, 0.0, -0.030, f), (-0.155, -0.045, 0.005)
        c = lerp3(p_h, p_c, smoothstep(240.0, 340.0, f)) if f <= 340.0 else lerp3(p_c, p_l, smoothstep(340.0, 475.0, f))
        return ((c[0] - 0.058, c[1] - 0.038, c[2] - 0.088), (c[0] + 0.058, c[1] + 0.038, c[2] + 0.084))
    if f <= 740.0:
        p_r, p_h, p_m, p_f = (-0.105, -0.010, -0.036), (0.005, 0.010, -0.030), (0.050, 0.080, -0.032), front_local_to_world(GLOCK_TRIGGER_LOCAL[0], 0.0, -0.032, f)
        if f <= 545.0:
            c = lerp3((-0.150, -0.040, -0.002), p_r, smoothstep(480.0, 545.0, f))
        elif f <= 615.0:
            c = lerp3(p_r, p_h, smoothstep(545.0, 615.0, f))
        elif f <= 660.0:
            c = lerp3(p_h, p_m, smoothstep(615.0, 660.0, f))
        else:
            c = lerp3(p_m, p_f, smoothstep(660.0, 705.0, f))
        return ((c[0] - 0.052, c[1] - 0.035, c[2] - 0.074), (c[0] + 0.052, c[1] + 0.035, c[2] + 0.074))
    u, u0 = smoothstep(741.0, 930.0, f), smoothstep(741.0, 765.0, f)
    return ((lerp(0.015, lerp(-0.025, -0.175, u), u0), lerp(0.050, -0.035, u0), -0.145),
            (lerp(0.155, 0.185, u0), lerp(0.220, 0.285, u0), 0.055))
