"""tank_contract.py — Episode #05 `how-tank-fires-shell` Pure-Python SSOT (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-tank-fires-shell"
AUDIO_VERSION = "v1_tank_fires_shell_34s"
FPS = 60
TOTAL_FRAMES = 2040
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "hdri_turret": "studio_small_09",
    "pbr_gun_steel": "Metal009",
    "pbr_turret_armor": "Metal032",
    "pbr_desert": "aerial_rocks_04",
    "pbr_stub_metal": "rusty_metal_02",
}

# Canonical World Coordinates (M256 120mm L/44 Smoothbore along +X; bore at Y=0, Z=0; cutaway faces -Y)
BORE_DIAM_M, BARREL_OUTER_R_M = 0.120, 0.102
BREECH_REAR_X, BREECH_FRONT_X, BREECH_WEDGE_X = -0.340, 0.080, -0.005
BREECH_WEDGE_OPEN_Z, BREECH_WEDGE_LOCKED_Z = -0.178, 0.000
CHAMBER_START_X, CHAMBER_END_X = 0.080, 0.660
RECOIL_CYL_X0, RECOIL_CYL_X1, RECOIL_CYL_Z, RECOIL_STROKE_M = 0.140, 1.360, 0.165, -0.305
BORE_EVACUATOR_X, MUZZLE_X = 2.450, 5.280
TURRET_REAR_X, TURRET_FLOOR_Z = -1.350, -0.720
SHELL_LEN_M, STUB_LEN_M, DART_LEN_M = 0.984, 0.145, 0.685
BRAND_MARK, BRAND_POS = "GOYAL S MO 120MM", (-0.155, -0.183, 0.148)

# 4 Cinematic Beats (60 fps, 2040 frames = 34.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_LOAD_BREECH_LOCK": (1, 450),
    "B2_ELECTRIC_BURN": (451, 918),
    "B3_MACH5_SABOT_RECOIL": (919, 1410),
    "B4_NITROGEN_STUB_RELOAD": (1411, 2040),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_turret_load_breech_lock", 1, 450),
    ("2_cutaway_primer_combustible_burn", 451, 918),
    ("3_desert_mach5_sabot_peel", 919, 1175),
    ("4_turret_50ton_hydraulic_recoil", 1176, 1410),
    ("5_nitrogen_return_stub_reload", 1411, 2040),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (918, 1175)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice & Foley)
EV: dict[str, int] = {
    "shell_ram_start": 18, "shell_ram_thud": 186, "breech_wedge_start": 264, "breech_clank": 312,
    "gunner_fire": 498, "electric_snap": 558, "propellant_ignite": 684,
    "bgm_silence_start": 900, "bgm_resume": 918,
    "cannon_fire": 918, "muzzle_exit": 996, "sabot_shed": 1074,
    "recoil_kick": 1188, "hydraulic_groan": 1206, "recoil_peak": 1332,
    "nitrogen_glide": 1428, "battery_return": 1566, "breech_drop": 1614,
    "stub_eject": 1662, "stub_clang": 1758, "next_shell_ready": 1860,
}

# Exact Director-Approved Verbatim Voiceover (96 words, en-US-BrianNeural @ +4%, atempo <= 1.02)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_load_ram", "start_s": 0.08, "max_end_s": 3.92, "rate": "+4%",
     "text": "Inside a tank, a loader rams a forty-five-pound shell into the cannon."},
    {"id": "s2_breech_lock", "start_s": 4.05, "max_end_s": 7.45, "rate": "+4%",
     "text": "Instantly, a heavy steel wedge snaps upward, locking the breech shut."},
    {"id": "s3_electric_primer", "start_s": 7.65, "max_end_s": 11.08, "rate": "+4%",
     "text": "The gunner fires, sending an electric jolt straight into the primer."},
    {"id": "s4_combustible_burn", "start_s": 11.20, "max_end_s": 14.99, "rate": "+4%",
     "text": "Propellant and the entire combustible casing burn away in milliseconds."},
    {"id": "s5_mach5_sabot", "start_s": 15.32, "max_end_s": 19.30, "rate": "+4%",
     "text": "Eighty thousand PSI blasts a Mach-five dart out, shedding its outer sleeve."},
    {"id": "s6_hydraulic_recoil", "start_s": 19.50, "max_end_s": 23.35, "rate": "+4%",
     "text": "Massive hydraulic cylinders soak up that violent fifty-ton kick."},
    {"id": "s7_nitrogen_return", "start_s": 23.55, "max_end_s": 26.55, "rate": "+4%",
     "text": "Compressed nitrogen then glides the heavy barrel forward again."},
    {"id": "s8_breech_stub_eject", "start_s": 26.70, "max_end_s": 30.22, "rate": "+4%",
     "text": "The breech drops open, spitting out only the smoking metal base stub."},
    {"id": "s9_next_shell_ready", "start_s": 30.38, "max_end_s": 33.55, "rate": "+4%",
     "text": "Seconds later, the loader already has the next shell ready."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (90, 320, 565, 810, 1020, 1110, 1265, 1740)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def shell_load_x(f: float) -> float:
    """45-lb 120mm shell base X: loader staging (-0.86m) -> seated in chamber (+0.08m @ f=186)."""
    if f <= 18.0: return -0.860
    if f <= 186.0:
        u = clamp((f - 18.0) / 168.0, 0.0, 1.0)
        return lerp(-0.860, CHAMBER_START_X, 0.35 * (u * u) + 0.65 * smoothstep(0.0, 1.0, u))
    if f <= 202.0:
        u = (f - 186.0) / 16.0
        return CHAMBER_START_X - 0.004 * math.sin(math.pi * u) * (1.0 - u)
    return CHAMBER_START_X


def breech_wedge_z(f: float) -> float:
    """Vertical forged-steel breechblock Z: open (-0.178m) -> snaps shut (0.0m @ f=312) -> drops open (f=1614..1656)."""
    if f <= 264.0: return BREECH_WEDGE_OPEN_Z
    if f <= 312.0:
        u = clamp((f - 264.0) / 48.0, 0.0, 1.0)
        return lerp(BREECH_WEDGE_OPEN_Z, BREECH_WEDGE_LOCKED_Z, u * u * (2.4 - 1.4 * u))
    if f <= 326.0:
        u = (f - 312.0) / 14.0
        return -0.003 * math.sin(math.pi * u) * (1.0 - u)
    if f <= 1614.0: return BREECH_WEDGE_LOCKED_Z
    if f <= 1656.0:
        u = clamp((f - 1614.0) / 42.0, 0.0, 1.0)
        return lerp(BREECH_WEDGE_LOCKED_Z, BREECH_WEDGE_OPEN_Z, u * u * (2.2 - 1.2 * u))
    return BREECH_WEDGE_OPEN_Z


def primer_arc_intensity(f: float) -> float:
    """28V electric jolt pulse into base primer (f=556..642)."""
    if f < 556.0 or f > 642.0: return 0.0
    return smoothstep(556.0, 568.0, f) if f <= 568.0 else max(0.0, 1.0 - smoothstep(568.0, 642.0, f))


def casing_burn_progress(f: float) -> float:
    """Normalized [0..1] combustible cellulose-nitrocellulose casing burn-away (f=684..912)."""
    if f <= 684.0: return 0.0
    if f >= 912.0: return 1.0
    u = (f - 684.0) / 228.0
    return clamp(0.20 * u + 0.80 * smoothstep(0.0, 1.0, u), 0.0, 1.0)


def chamber_pressure_psi(f: float) -> float:
    """Chamber pressure curve (0 -> 80,000 PSI peak @ f=918 -> vents after muzzle exit f=996)."""
    if f <= 684.0: return 0.0
    if f <= 918.0: return 80000.0 * (((f - 684.0) / 234.0) ** 2.3)
    if f <= 1040.0: return 80000.0 * math.exp(-3.2 * ((f - 918.0) / 122.0))
    return 0.0


def breech_recoil_x(f: float) -> float:
    """50-ton hydraulic recoil (-0.305m stroke, f=1188..1332) & nitrogen glide forward (f=1428..1566)."""
    if f <= 918.0: return 0.0
    if f <= 1188.0:
        return -0.012 * smoothstep(918.0, 960.0, f) * (1.0 - 0.5 * smoothstep(1060.0, 1188.0, f))
    if f <= 1332.0:
        u = clamp((f - 1188.0) / 144.0, 0.0, 1.0)
        return lerp(-0.006, RECOIL_STROKE_M, 1.0 - (1.0 - u) ** 2.6)
    if f <= 1428.0:
        return RECOIL_STROKE_M + 0.008 * smoothstep(1332.0, 1428.0, f)
    if f <= 1566.0:
        return lerp(RECOIL_STROKE_M + 0.008, 0.0, smoothstep(1428.0, 1566.0, f))
    if f <= 1582.0:
        u = (f - 1566.0) / 16.0
        return -0.0025 * math.sin(math.pi * u) * (1.0 - u)
    return 0.0


def hydraulic_compression(f: float) -> float:
    """Normalized [0..1] recoil cylinder compression ratio."""
    return clamp(abs(breech_recoil_x(f)) / abs(RECOIL_STROKE_M), 0.0, 1.0)


def dart_pose(f: float) -> tuple[bool, float]:
    """Mach-5 APFSDS tungsten dart `(visible, x_m)`: chamber -> muzzle @ f=996 -> bullet-time blast -> desert flight."""
    if f < 18.0 or f > 1185.0: return (False, CHAMBER_START_X + 0.14)
    if f <= 918.0: return (True, shell_load_x(f) + 0.16)
    if f <= 996.0:
        u = (f - 918.0) / 78.0
        return (True, lerp(CHAMBER_START_X + 0.16, MUZZLE_X, 0.30 * u + 0.70 * (u * u)))
    if f <= 1044.0:
        u = (f - 996.0) / 48.0
        return (True, MUZZLE_X + 1.10 * (0.65 * u + 0.35 * (u * u)))
    u = (f - 1044.0) / 131.0
    return (True, MUZZLE_X + 1.10 + 5.60 * u)


def sabot_petal_poses(f: float) -> list[dict[str, Any]]:
    """3 symmetrical CNC aluminum sabot petals (92, 212, 332 deg) peeling cleanly with ZERO 2D stacking or dart-fin overlap."""
    vis, dx = dart_pose(f)
    u = clamp((f - 1074.0) / 106.0, 0.0, 1.0) if f > 1074.0 else 0.0
    rad_sep = 1.18 * (u ** 0.90) if u > 0.0 else 0.0
    lag_x = -0.68 * (u ** 1.18) if u > 0.0 else 0.0
    pitch_rad = math.radians(32.0 * smoothstep(0.0, 0.62, u))
    return [
        {"id": k, "visible": vis and f <= 1180.0,
         "loc": (dx + lag_x, rad_sep * math.cos(math.radians(k * 120.0 + 92.0)), rad_sep * math.sin(math.radians(k * 120.0 + 92.0))),
         "angle_rad": math.radians(k * 120.0 + 92.0), "peel_pitch_rad": pitch_rad}
        for k in range(3)
    ]


def stub_eject_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Smoking 145mm metal base stub (CoM-centered): seated -> extract (1662..1692) -> slow-mo drop -> bounce (1758)."""
    seat_x = CHAMBER_START_X + 0.5 * STUB_LEN_M
    seat = (seat_x + breech_recoil_x(f), 0.0, 0.0)
    if f < 186.0: return (False, seat, (0.0, 0.0, 0.0))
    if f <= 1662.0: return (True, seat, (0.0, 0.0, 0.0))
    if f <= 1692.0:
        u = (f - 1662.0) / 30.0
        return (True, (lerp(seat_x, -0.440, u), 0.0, 0.0), (0.0, 0.0, 0.0))
    if f <= 1758.0:
        # C1 monotonic mid-air slow-mo easing around f=1725..1755 (exact t_s=0 @ 1692, t_s=1 @ 1758)
        t_raw = (f - 1692.0) / 66.0
        t0, t1, alpha = 0.48, 0.96, 0.68
        dt, i_tot = t1 - t0, 1.0 - 0.5 * 0.68 * (0.96 - 0.48)
        if t_raw <= t0:
            i_val = t_raw
        elif t_raw < t1:
            u = (t_raw - t0) / dt
            i_val = t0 + dt * ((1.0 - 0.5 * alpha) * u + (0.5 * alpha / (2.0 * math.pi)) * math.sin(2.0 * math.pi * u))
        else:
            i_val = t_raw - 0.5 * alpha * dt
        t = clamp(i_val / i_tot, 0.0, 1.0)
        return (True, (lerp(-0.440, -0.780, t), -0.02 * t, max(TURRET_FLOOR_Z + 0.115, 0.03 * t - 0.645 * t * t)),
                (0.22 * t, 1.35 * t, 0.45 * t))
    t2 = clamp((f - 1758.0) / 90.0, 0.0, 1.0)
    bounce = 0.068 * abs(math.sin(math.pi * 2.2 * t2)) * math.exp(-3.6 * t2)
    return (True, (lerp(-0.780, -0.900, 1.0 - math.exp(-3.2 * t2)), -0.02 - 0.03 * t2, TURRET_FLOOR_Z + 0.115 + bounce),
            (0.22 + 0.20 * t2, 1.35 + 0.60 * t2, 0.45))


def next_shell_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Loader's fresh 45-lb 120mm shell swung up to open breech ready position (f=1810..2040)."""
    if f < 1805.0: return (False, (-1.42, 0.24, -0.26), (0.0, 0.22, -0.18))
    u = smoothstep(1810.0, 1920.0, f)
    return (True, lerp3((-1.42, 0.24, -0.26), (-1.12, 0.0, -0.01), u), lerp3((0.0, 0.22, -0.18), (0.0, 0.0, 0.0), u))


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    (-1.06, -1.78,  0.26), (-0.28, 0.0,  0.02), 44.0, 2.8,  1.4),
    (100.0,  (-0.98, -1.72,  0.22), (-0.24, 0.0,  0.01), 44.0, 2.8,  1.0),
    (186.0,  (-0.82, -1.54,  0.18), (-0.18, 0.0,  0.01), 46.0, 3.0,  0.6),
    (320.0,  (-0.66, -1.38,  0.15), (-0.15, 0.0,  0.01), 48.0, 3.2,  0.4),
    (451.0,  ( 0.04, -1.10,  0.08), ( 0.18, 0.0,  0.01), 54.0, 3.2, -0.5),
    (565.0,  ( 0.16, -1.04,  0.06), ( 0.21, 0.0,  0.00), 56.0, 3.4, -0.4),
    (684.0,  ( 0.36, -1.32,  0.11), ( 0.40, 0.0,  0.05), 46.0, 3.8, -0.8),
    (918.0,  ( 0.38, -1.32,  0.11), ( 0.42, 0.0,  0.05), 46.0, 4.0, -1.0),
    (919.0,  ( 3.75, -3.95,  0.26), ( 4.85, 0.0,  0.04), 32.0, 4.2, -1.6),
    (1020.0, ( 4.30, -4.72,  0.22), ( 5.35, 0.0,  0.06), 32.5, 4.3, -1.8),
    (1074.0, ( 8.20, -2.85,  0.26), ( 8.05, 0.0,  0.02), 44.0, 4.2, -1.4),
    (1110.0, ( 9.68, -2.90,  0.28), ( 9.52, 0.0,  0.02), 44.0, 4.0, -1.2),
    (1175.0, (12.65, -2.85,  0.26), (12.35, 0.0,  0.02), 44.0, 4.2, -0.8),
    (1176.0, ( 0.62, -1.52,  0.10), ( 0.56, 0.0,  0.02), 46.0, 4.0,  1.4),
    (1265.0, ( 0.56, -1.50,  0.09), ( 0.54, 0.0,  0.02), 46.0, 4.0,  1.6),
    (1332.0, ( 0.48, -1.52,  0.08), ( 0.46, 0.0,  0.02), 46.0, 4.0,  1.8),
    (1428.0, ( 0.54, -1.50,  0.08), ( 0.52, 0.0,  0.02), 46.0, 4.0,  0.8),
    (1580.0, (-0.24, -1.48,  0.08), (-0.18, 0.0, -0.04), 46.0, 3.8,  0.4),
    (1740.0, (-0.78, -1.52, -0.04), (-0.70, -0.015, -0.355), 45.0, 4.8, -0.6),
    (1900.0, (-0.64, -1.60,  0.10), (-0.36, 0.0, -0.02), 44.0, 3.6,  0.0),
    (2040.0, (-0.58, -1.66,  0.12), (-0.28, 0.0,  0.00), 42.0, 3.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting interior/exterior cuts at 918 & 1175)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = (
        tuple(k for k in _CAM_KNOTS if k[0] <= 918.0) if f <= 918.0
        else (tuple(k for k in _CAM_KNOTS if 919.0 <= k[0] <= 1175.0) if f <= 1175.0
              else tuple(k for k in _CAM_KNOTS if k[0] >= 1176.0))
    )
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero mechanical focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 450.0: return ((-0.52, -0.18, -0.22), (0.12, 0.18, 0.22))
    if f <= 918.0: return ((0.02, -0.16, -0.18), (0.64, 0.16, 0.24))
    if f <= 1044.0:
        return ((MUZZLE_X - 0.80, -0.35, -0.35), (MUZZLE_X + 1.10, 0.35, 0.35))
    if f <= 1175.0:
        _, dx = dart_pose(f)
        return ((dx - 0.35, -0.35, -0.35), (dx + DART_LEN_M, 0.35, 0.35))
    if f <= 1580.0:
        rx = breech_recoil_x(f)
        return ((0.05 + rx, -0.20, -0.24), (1.15 + rx, 0.20, 0.26))
    return ((-0.95, -0.24, -0.62), (0.05, 0.24, 0.20))
