"""sniper_contract.py — Episode #3 Bullet-Time One-Take Pure-Python SSOT (ZERO `bpy`, <= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "sniper-rifling-spin"
AUDIO_VERSION = "v1_sniper_rifling_16s"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = 16.0
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "sniper_blendkit_id": "f74a2209-1c8a-477f-9db8-67e1258f993d",
    "sniper_blendkit_query": "M40 Sniper Rifle",
    "cart50_blendkit_id": "833be23b-62ea-4ebb-8659-e3a642166907",
    "cart50_blendkit_query": ".50 BMG Cartridge",
    "hdri_sky": "alps_field",
    "pbr_metal": "metal_plate",
    "pbr_rock": "aerial_rocks_04",
}

# Verified Blendkit Native Mesh Bounds (/tmp/batch1_mesh_report.json)
# M40 native axis=Y (1.1474m), width X=0.0586m, height Z=0.2340m.
SNIPER_RAW_SIZE = (0.0586, 1.1474, 0.2340)
# .50 BMG native axis=Z (0.1378m): Bullet r=0.0065m (0.0404m), Casing r=0.0107m (0.1005m).
CART50_RAW_SIZE = (0.0214, 0.0214, 0.1378)
CART50_BULLET_R = 0.0065
CART50_CASING_R = 0.0107
CART50_BULLET_LEN = 0.0404
CART50_CASING_LEN = 0.1005

# Canonical World Coordinates: Rifle aligned along +X (bore axis Y=0, Z=0), overall length 1.15m.
RIFLE_LENGTH = 1.150
RIFLE_REAR_X = -0.530
BREECH_START_X = -0.260
BREECH_END_X = -0.140
PRIMER_X = -0.248
CHAMBER_X = -0.180

# Precision Crystal-Sapphire Rifled Barrel (X = -0.14 .. +0.56, 0.70m, 6 lands, 2.5 turns)
BARREL_START_X = -0.140
BARREL_END_X = 0.560
BARREL_LEN = 0.700
BORE_RADIUS = 0.0065
BARREL_OUTER_R = 0.0175
RIFLING_LANDS = 6
RIFLING_TURNS = 2.5

# Machined Dual-Port Muzzle Brake & Alpine Free-Flight Zone
MUZZLE_BRAKE_START_X = 0.560
MUZZLE_BRAKE_END_X = 0.620
FLIGHT_START_X = 0.620
FLIGHT_END_X = 1.350

# In-World 3D Diegetic Branding on Receiver / Barrel Collar (ZERO 2D overlay)
ENGRAVING_TEXT = "GOYAL S MO • .50"
ENGRAVING_POS = (-0.155, -0.021, -0.006)
PEAK_SPIN_RPM = 150000.0

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_IGNITE": (1, 220),
    "B2_RIFLING_BITE": (221, 480),
    "B3_SPIN_EXIT": (481, 730),
    "B4_ALPINE_FLIGHT": (731, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_ridge_ignition", 1, 220),
    ("2_sapphire_rifling", 221, 480),
    ("3_spin_muzzle_exit", 481, 730),
    ("4_alpine_gyro_flight", 731, 960),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "pin_strike": 32,
    "shot_fire": 38,
    "rifling_bite": 235,
    "spin_peak": 520,
    "bgm_silence_start": 664,
    "muzzle_exit": 680,
    "bgm_resume": 684,
    "flight_cruise": 780,
}

# Direct Word-1 Hook Voice Script (~54 words, 16.0s)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_ignite",
        "start_s": 0.10,
        "max_end_s": 3.85,
        "rate": "+2%",
        "text": "Without spin, a sniper bullet would tumble end-over-end and miss completely.",
    },
    {
        "id": "b2_rifling_bite",
        "start_s": 3.95,
        "max_end_s": 7.95,
        "rate": "+8%",
        "text": "Inside the barrel, razor-sharp spiral grooves called rifling bite straight into the soft copper jacket.",
    },
    {
        "id": "b3_spin_exit",
        "start_s": 8.10,
        "max_end_s": 12.10,
        "rate": "+10%",
        "text": "As superheated gas blasts it forward, those grooves twist the bullet to one hundred fifty thousand RPM.",
    },
    {
        "id": "b4_alpine_flight",
        "start_s": 12.45,
        "max_end_s": 15.85,
        "rate": "+4%",
        "text": "That gyroscopic spin locks the tip dead-straight—cutting cleanly through wind for miles.",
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

QA_HERO_FRAMES: tuple[int, ...] = (18, 52, 245, 380, 525, 685, 795, 910)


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
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def pin_offset_x(f: float) -> float:
    """Firing pin snaps +8mm forward into `.50` primer at f=32 (`pin_strike`)."""
    return 0.0 if f <= 20.0 else 0.008 * smoothstep(20.0, 32.0, f)


def propellant_glow(f: float) -> float:
    """Deep-amber chamber combustion pulse peaking right after `shot_fire=38`."""
    if f < 36.0:
        return 0.0
    return clamp(smoothstep(36.0, 48.0, f) * (1.0 - 0.88 * smoothstep(140.0, 725.0, f)), 0.0, 1.0)


def bullet_pose(f: float) -> tuple[float, float]:
    """Return `(x, spin_rad)` with exact zero-slip helical rifling lock (2.5 turns / 0.70m)."""
    f = float(f)
    rad_per_m = (2.0 * math.pi * RIFLING_TURNS) / BARREL_LEN

    if f <= 38.0:
        x = CHAMBER_X
    elif f <= 235.0:
        u = clamp((f - 38.0) / (235.0 - 38.0), 0.0, 1.0)
        x = lerp(CHAMBER_X, BARREL_START_X, 0.25 * u + 0.75 * (u * u))
    elif f <= 680.0:
        u = clamp((f - 235.0) / (680.0 - 235.0), 0.0, 1.0)
        x = lerp(BARREL_START_X, MUZZLE_BRAKE_END_X, 0.20 * u + 0.80 * (u ** 1.65))
    else:
        u = clamp((f - 680.0) / (float(TOTAL_FRAMES) - 680.0), 0.0, 1.0)
        x = lerp(FLIGHT_START_X, FLIGHT_END_X, u)

    return (x, rad_per_m * max(0.0, x - BARREL_START_X))


def spin_rpm_at(f: float) -> float:
    """Physical bullet spin rate: 0 -> 150,000 RPM across rifled barrel, constant in free flight."""
    x, _ = bullet_pose(f)
    if x <= BARREL_START_X:
        return 0.0
    return PEAK_SPIN_RPM * (clamp((x - BARREL_START_X) / BARREL_LEN, 0.0, 1.0) ** 0.72)


def muzzle_jet_scale(f: float) -> float:
    """Twin side-port machined muzzle brake gas jet intensity `[0.0, 1.0]`."""
    f = float(f)
    if f < 658.0 or f > 850.0:
        return 0.0
    if f <= 686.0:
        return smoothstep(658.0, 686.0, f)
    return max(0.0, 1.0 - smoothstep(686.0, 850.0, f)) ** 1.35


def slipstream_alpha(f: float) -> float:
    """Helical gyroscopic slipstream ribbon intensity in alpine free flight."""
    return 0.0 if f < 680.0 else smoothstep(680.0, 748.0, float(f))


# Unique Alpine One-Take Camera Knots: (frame, loc, tgt, lens_mm, fstop, roll_deg)
# Sweeping ridge crane -> breech dive -> low sapphire rifling track -> muzzle pullback -> alpine flight chase
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   (-0.820, -0.860,  0.148), (-0.045, 0.0, -0.018), 36.5, 3.0,  4.2),
    (24.0,  (-0.740, -0.780,  0.125), (-0.075, 0.0, -0.016), 38.0, 3.2,  3.4),
    (52.0,  (-0.440, -0.460,  0.070), (-0.175, 0.0, -0.006), 42.0, 4.0,  2.2),
    (165.0, (-0.285, -0.495,  0.028), (-0.165, 0.0,  0.000), 42.0, 5.6, -3.0),
    (245.0, (-0.040, -0.405, -0.026), (-0.135, 0.0,  0.000), 44.0, 6.4, -9.0),
    (380.0, ( 0.115, -0.405, -0.020), ( 0.005, 0.0,  0.000), 44.0, 6.6, -9.5),
    (525.0, ( 0.385, -0.410, -0.006), ( 0.259, 0.0,  0.000), 45.0, 6.4, -8.0),
    (685.0, ( 0.855, -0.610,  0.088), ( 0.630, 0.0,  0.000), 41.5, 3.6, -5.0),
    (795.0, ( 1.095, -0.415,  0.065), ( 0.910, 0.0,  0.000), 45.0, 3.4, -3.5),
    (910.0, ( 1.390, -0.400,  0.078), ( 1.210, 0.0,  0.000), 45.0, 3.2,  2.5),
    (960.0, ( 1.525, -0.415,  0.092), ( 1.340, 0.0,  0.000), 44.0, 3.2,  4.0),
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
    """Continuous alpine bullet-time one-take camera (exterior f/2.8..4.0 bokeh, macro f/5.6..6.6)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS
    seg = len(knots) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break

    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)

    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = clamp(_catmull(k0[3], k1[3], k2[3], k3[3], t), 30.0, 58.0)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.8, 6.8)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)

    # Smooth bullet X-tracking from sapphire rifling bite (f=220) straight through alpine flight (f=960)
    bx, _ = bullet_pose(f)
    track = smoothstep(215.0, 255.0, f)
    if track > 0.0:
        lead = lerp(0.095, 0.220, smoothstep(525.0, 685.0, f))
        lead = lerp(lead, 0.175, smoothstep(695.0, 775.0, f))
        tx_off = lerp(0.0, -0.010, smoothstep(715.0, 775.0, f))
        tgt = (lerp(tgt[0], bx + tx_off, track), tgt[1], tgt[2])
        loc = (lerp(loc[0], bx + lead, track), loc[1], loc[2])

    ss = SUBSHOTS[0][0]
    for name, f0, f1 in SUBSHOTS:
        if f0 <= f <= f1:
            ss = name
            break
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def _lerp_aabb(
    a: tuple[tuple[float, float, float], tuple[float, float, float]],
    b: tuple[tuple[float, float, float], tuple[float, float, float]],
    t: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    return (lerp3(a[0], b[0], t), lerp3(a[1], b[1], t))


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Smoothly blended active focal hero AABB for 9:16 8-corner framing & subtitle QA."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    bx, _ = bullet_pose(f)
    b_ridge = ((-0.420, -0.045, -0.155), (0.300, 0.045, 0.140))
    b_breech = ((-0.250, -0.032, -0.072), (-0.098, 0.032, 0.072))
    b_barrel = ((bx - 0.056, -0.024, -0.056), (bx + 0.056, 0.024, 0.056))
    b_muzzle = ((bx - 0.088, -0.075, -0.082), (bx + 0.072, 0.075, 0.082))
    b_flight = ((bx - 0.074, -0.036, -0.058), (bx + 0.048, 0.036, 0.058))

    if f <= 52.0:
        return _lerp_aabb(b_ridge, b_breech, smoothstep(18.0, 50.0, f))
    if f <= 240.0:
        return _lerp_aabb(b_breech, b_barrel, smoothstep(180.0, 235.0, f))
    if f <= 685.0:
        return _lerp_aabb(b_barrel, b_muzzle, smoothstep(615.0, 675.0, f))
    if f <= 775.0:
        return _lerp_aabb(b_muzzle, b_flight, smoothstep(705.0, 765.0, f))
    return b_flight
