"""silencer_contract.py — V8 Bullet-Time One-Take Pure-Python SSOT (ZERO `bpy`, ZERO cuts, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-silencer-works"
AUDIO_VERSION = "v8_bullet_time_onetake_16s"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "pistol_blendkit_id": "57046a86-0d6b-4253-a105-462afcfe3c26",
    "pistol_blendkit_query": "Glock",
    "ammo_blendkit_id": "4f000bdf-e84f-4f94-a880-c105f9ad4560",
    "ammo_blendkit_query": "9mm Parabellum",
    "hdri_sky": "derelict_airfield_02",
    "pbr_metal": "metal_plate",
}

# Canonical World Coordinates: Bore = +X along (X, 0, 0); Muzzle = X=0.0; Up = +Z; Eject = -Y.
PISTOL_MUZZLE_X = 0.0
CHAMBER_X = -0.118
SLIDE_REAR_X = -0.268
GRIP_BOTTOM_Z = -0.180
SLIDE_TOP_Z = 0.014
EJECT_PORT_POS = (-0.122, -0.012, 0.004)

# Always-Attached 360-deg Smoked-Glass Suppressor (X = 0.000 .. 0.205 m)
SUPP_START_X = 0.000
SUPP_LEN = 0.205
SUPP_END_X = SUPP_START_X + SUPP_LEN
SUPP_OUTER_R = 0.0185
SUPP_WALL_T = 0.0022
SUPP_BORE_R = 0.0058
BAFFLE_COUNT = 7
BAFFLE_XS: tuple[float, ...] = tuple(0.042 + i * 0.022 for i in range(BAFFLE_COUNT))

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_FIRE": (1, 220),
    "B2_BAFFLE_TRAP": (221, 460),
    "B3_SWIRL_COOL": (461, 710),
    "B4_QUIET_EXIT": (711, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_fire_orbit", 1, 220),
    ("2_onetake_baffle_entry", 221, 460),
    ("3_onetake_swirl_cool", 461, 710),
    ("4_onetake_quiet_exit", 711, 960),
)

# ZERO Hard Cuts — 100% Continuous Bullet-Time One-Take Camera!
HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "shot_trigger": 16,
    "shot_fire": 28,
    "shot_slide_rack": 32,
    "shot_casing_eject": 44,
    "bullet_enter_tube": 195,
    "baffle_1_hit": 250,
    "baffle_4_hit": 475,
    "baffle_cool_peak": 640,
    "bullet_exit_tube": 720,
    "wisp_exit": 726,
    "bgm_silence_start": 716,
    "bgm_resume": 734,
    "slide_clack_shut": 870,
}

# Direct Zack D. Films Voice Script (54 words, 16.0s, 100% silencer mechanism)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_fire",
        "start_s": 0.10,
        "max_end_s": 3.92,
        "rate": "+4%",
        "text": "When you fire a gun with a silencer, the bullet shoots straight through the open center.",
    },
    {
        "id": "b2_baffle_trap",
        "start_s": 3.95,
        "max_end_s": 8.20,
        "rate": "+8%",
        "text": "Right behind it, superheated gas rushes into the silencer and hits angled metal baffles.",
    },
    {
        "id": "b3_swirl_cool",
        "start_s": 8.36,
        "max_end_s": 12.46,
        "rate": "+6%",
        "text": "Each chamber traps the gas, forcing it to swirl, expand, and rapidly cool down.",
    },
    {
        "id": "b4_quiet_exit",
        "start_s": 12.54,
        "max_end_s": 15.88,
        "rate": "+2%",
        "text": "By the time it escapes the end, the pressure is gone—leaving just a quiet puff.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 390,
    "outline_px": 4,
    "shadow_px": 2,
    "max_words": 4,
    "max_chars": 24,
    "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (18, 52, 132, 285, 475, 645, 775, 895)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    u = 1.0 - clamp(t, 0.0, 1.0)
    return 1.0 - u * u * u


def lerp3(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def _pulse(f: float, f_on: float, f_peak: float, f_off: float, amp: float) -> float:
    if f <= f_on or f >= f_off:
        return 0.0
    if f <= f_peak:
        return amp * smoothstep(f_on, f_peak, f)
    return amp * (1.0 - smoothstep(f_peak, f_off, f))


def trigger_pull_deg(f: float) -> float:
    return _pulse(f, 8.0, 26.0, 56.0, 19.0)


def slide_offset_x(f: float) -> float:
    """Crisp -4.2cm cobalt slide blowback exposing ejection port, holding slow-mo, clacking shut f=870."""
    if f <= 30.0:
        return 0.0
    if f <= 74.0:
        return -0.042 * smoothstep(30.0, 74.0, f)
    if f <= 810.0:
        return lerp(-0.042, -0.026, smoothstep(74.0, 810.0, f))
    if f <= 870.0:
        return lerp(-0.026, 0.0, smoothstep(810.0, 870.0, f))
    return 0.0


def suppressor_attach_state(f: float) -> tuple[float, float]:
    """Always-attached suppressor from Frame 1 (`dx, spin_rad`)."""
    _ = f
    return (0.0, 0.0)


def active_bullet_pose(f: float) -> tuple[bool, float, bool]:
    """Single continuous bullet trajectory: chamber -> clear barrel -> 7 baffles -> quiet exit."""
    if f < 28.0:
        return (True, CHAMBER_X, False)
    if f <= 195.0:
        u = smoothstep(28.0, 195.0, f)
        return (True, lerp(CHAMBER_X, SUPP_START_X + 0.008, u), False)
    if f <= 720.0:
        u = (f - 195.0) / 525.0
        return (True, lerp(SUPP_START_X + 0.008, SUPP_END_X + 0.006, u), False)
    u = (f - 720.0) / 240.0
    return (True, lerp(SUPP_END_X + 0.006, SUPP_END_X + 0.255, u), False)


def casing_eject_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Chamber-seated brass casing (f=1..38) that extracts & spins cleanly out open slide port (f=38..148)."""
    chamber_pos = (CHAMBER_X - 0.015, 0.0, 0.0)
    if f < 1.0 or f > 148.0:
        return (False, chamber_pos, (0.0, 0.0, 0.0))
    if f <= 38.0:
        # Seated behind copper bullet inside chamber, then slides rearward with extractor!
        sx = slide_offset_x(f)
        return (True, (chamber_pos[0] + 0.85 * sx, 0.0, 0.0), (0.0, 0.0, 0.0))
    if f <= 54.0:
        # Extracting out of chamber toward open ejection port lip
        u = smoothstep(38.0, 54.0, f)
        loc = lerp3((chamber_pos[0] - 0.014, 0.0, 0.0), (EJECT_PORT_POS[0] - 0.016, -0.018, 0.014), u)
        return (True, loc, (0.25 * u, -0.85 * u, 0.40 * u))
    # Crisp tumbling foreground arc out to camera-side (-Y) and slightly upward (+Z), then dropping
    t = (f - 54.0) / 94.0
    p0 = (EJECT_PORT_POS[0] - 0.016, -0.018, 0.014)
    x = p0[0] - 0.055 * t
    y = p0[1] - 0.110 * t
    z = p0[2] + 0.072 * t - 0.118 * (t * t)
    return (True, (x, y, z), (0.25 + 2.2 * t, -0.85 - 7.8 * t, 0.40 + 3.4 * t))


def baffle_fill_at(f: float, idx: int) -> float:
    _, bx, _ = active_bullet_pose(f)
    lead = bx - BAFFLE_XS[idx]
    if lead < -0.006:
        return 0.0
    rise = smoothstep(-0.006, 0.022, lead)
    decay = 1.0 - 0.35 * smoothstep(725.0, 960.0, f)
    return clamp(rise * decay, 0.0, 1.0)


# Continuous Bullet-Time One-Take Camera Control Waypoints (frame, loc, tgt, lens, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   (-0.375, -0.325,  0.024), (-0.070, 0.0, -0.024), 35.0, 5.6,  2.5),
    (52.0,  (-0.245, -0.295,  0.022), (-0.095, 0.0, -0.014), 43.0, 5.8, -1.5),
    (145.0, (-0.055, -0.315,  0.010), (-0.048, 0.0, -0.006), 49.0, 6.0, -3.5),
    (255.0, ( 0.105, -0.232, -0.005), ( 0.044, 0.0,  0.000), 54.0, 6.6, -9.5),
    (475.0, ( 0.175, -0.242,  0.004), ( 0.118, 0.0,  0.000), 54.0, 6.8, -9.0),
    (680.0, ( 0.242, -0.258,  0.014), ( 0.188, 0.0,  0.000), 52.0, 6.5, -7.2),
    (820.0, ( 0.280, -0.295,  0.022), ( 0.195, 0.0,  0.000), 47.0, 6.0, -3.5),
    (960.0, ( 0.265, -0.355,  0.030), ( 0.135, 0.0, -0.004), 43.0, 5.8, -0.5),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def camera_pose_at(f: float) -> dict[str, Any]:
    """V8 100% Continuous One-Take Bullet-Time Camera (ZERO cuts, smooth Catmull-Rom arc)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS
    seg = 0
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    else:
        seg = len(knots) - 2

    k0 = knots[max(0, seg - 1)]
    k1 = knots[seg]
    k2 = knots[seg + 1]
    k3 = knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)

    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = _catmull(k0[4], k1[4], k2[4], k3[4], t)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)

    # Lock X target smoothly onto active bullet during baffle traverse (f=240..700)
    b_blend = smoothstep(220.0, 275.0, f) * (1.0 - smoothstep(665.0, 720.0, f))
    if b_blend > 0.0:
        _, bx, _ = active_bullet_pose(f)
        tx_lock = clamp(bx + 0.004, 0.044, 0.192)
        tgt = (lerp(tgt[0], tx_lock, b_blend), tgt[1], tgt[2])
        loc = (lerp(loc[0], tx_lock + lerp(0.062, 0.048, (f - 220.0) / 500.0), b_blend), loc[1], loc[2])

    ss = "1_onetake_fire_orbit"
    for name, f0, f1 in SUBSHOTS:
        if f0 <= f <= f1:
            ss = name
            break
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    if f <= 190.0:
        return ((-0.260, -0.026, -0.150), (0.060, 0.026, 0.048))
    if f <= 710.0:
        return ((0.000, -0.024, -0.024), (0.215, 0.024, 0.024))
    return ((0.000, -0.028, -0.030), (0.285, 0.028, 0.030))
