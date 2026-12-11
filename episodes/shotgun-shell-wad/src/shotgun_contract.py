"""shotgun_contract.py — Episode #4 Pure-Python SSOT for `shotgun-shell-wad` (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "shotgun-shell-wad"
AUDIO_VERSION = "v3_shotgun_sync"
FPS = 60
TOTAL_FRAMES = 960
DURATION_S = TOTAL_FRAMES / FPS
RES_X = 1080
RES_Y = 1920

ASSET_IDS: dict[str, str] = {
    "spas12_blendkit_id": "5b52071b-f6c1-40da-a316-99ec940176b5",
    "spas12_blendkit_query": "SPAS-12 Tactical Shotgun",
    "hdri_sky": "autumn_field",
    "pbr_metal": "metal_plate",
    "pbr_wood": "wood_plank_wall",
    "pbr_ground": "brown_mud_leaves_01",
}

# Verified Blendkit SPAS-12 native bounds (/tmp/batch2_mesh_report.json: 18 parts, 155,272 verts).
# Native -Y=muzzle, +Y=rear grip, -X=right/charging-handle side, +Z=up.
# World map: +90 deg Z rotation -> (+X muzzle, -Y camera-facing right side, +Z up) + offset.
SPAS12_NATIVE_MIN = (-0.0373, -0.4239, -0.1080)
SPAS12_NATIVE_MAX = (0.0373, 0.4239, 0.1080)
SPAS12_NATIVE_SIZE = (0.0746, 0.8478, 0.2160)
SPAS12_ALIGN_EULER_DEG = (0.0, 0.0, 90.0)
SPAS12_WORLD_OFFSET = (0.0261, 0.0, -0.0580)

# Canonical World Coordinates: SPAS-12 along +X; Bore axis at (Y=0, Z=0); Right/Eject side faces -Y.
GUN_REAR_X, BREECH_X, MUZZLE_X = -0.398, -0.080, 0.450
CHAMBER_START_X, CHAMBER_END_X = -0.080, -0.010
BARREL_START_X, CHOKE_START_X = -0.010, 0.415
BORE_Y, BORE_Z = 0.0, 0.0
BORE_RADIUS, CHOKE_RADIUS, BARREL_OUTER_R = 0.009265, 0.008815, 0.0128

# 12-Gauge 70mm 00-Buckshot Shell, Articulated Wad & 9 Pellets (exact real dimensions)
SHELL_LEN, SHELL_RADIUS, BRASS_HEAD_LEN = 0.070, 0.01025, 0.016
PRIMER_X, PRIMER_RADIUS = -0.080, 0.0031
PIN_COCKED_X, PIN_STRIKE_X, PIN_REST_X = -0.102, -0.0795, -0.0835
WAD_START_X, WAD_SEAL_LEN, WAD_CUSHION_LEN = -0.052, 0.005, 0.011
WAD_CUP_LEN, WAD_RADIUS = 0.025, 0.00910
PETAL_ANGLES_DEG: tuple[float, float, float, float] = (45.0, 135.0, 225.0, 315.0)
PELLET_COUNT, PELLET_DIAMETER, PELLET_RADIUS = 9, 0.00838, 0.00419
PELLET_RING_R = 0.00485

# In-World 3D Branding Only (ZERO floating plaques, ZERO 2D watermark)
BRAND_MARK = "GOYAL S MO 12GA"
BRAND_RECEIVER_POS = (-0.070, -0.0256, -0.0168)
BRAND_HEADSTAMP_POS = (-0.080, 0.0, 0.0)

# 4 Seamless Continuous One-Take Beats (ZERO hard cuts — 60 fps, 960 frames = 16.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_PIN_IGNITE": (1, 240),
    "B2_WAD_BARREL": (241, 480),
    "B3_PARACHUTE_EXIT": (481, 740),
    "B4_SWARM_FINALE": (741, 960),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_pin_ignite", 1, 240),
    ("2_onetake_wad_barrel", 241, 480),
    ("3_onetake_parachute_exit", 481, 740),
    ("4_onetake_swarm_finale", 741, 960),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Synced +/- 1f to Audio & Foley)
EV: dict[str, int] = {
    "pin_strike": 148,
    "primer_flash": 156,
    "powder_ignite": 195,
    "wad_compress": 255,
    "barrel_mid": 385,
    "muzzle_exit": 515,
    "petals_peel": 565,
    "bgm_silence_start": 735,
    "bgm_resume": 755,
    "pellet_spread": 760,
    "wad_tumble": 790,
}

# Direct Word-1 Hook Voiceover Script (4 beats, 47 words = 2.94 wps, natural zero-drift sync)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "b1_pin_ignite", "start_s": 0.08, "max_end_s": 3.85, "rate": "+4%",
        "text": "Pull a shotgun trigger, and one red shell packs nine steel pellets.",
    },
    {
        "id": "b2_wad_barrel", "start_s": 4.00, "max_end_s": 7.95, "rate": "+4%",
        "text": "Blazing powder slams a plastic wad, launching every pellet down the barrel.",
    },
    {
        "id": "b3_parachute_exit", "start_s": 8.10, "max_end_s": 12.15, "rate": "+4%",
        "text": "Past the muzzle, air rips four plastic petals open like a parachute.",
    },
    {
        "id": "b4_swarm_finale", "start_s": 12.55, "max_end_s": 15.65, "rate": "+4%",
        "text": "The empty cup drops away while nine pellets spread into impact.",
    },
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 390,
    "outline_px": 4,
    "shadow_px": 2,
    "max_words": 3,
    "max_chars": 22,
    "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (24, 160, 258, 390, 522, 635, 795, 925)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def shot_pin_x(f: float) -> float:
    """Steel firing pin X: cocked (-0.102) -> primer strike (-0.0795 @ f=148) -> slight rebound."""
    if f <= 122.0:
        return PIN_COCKED_X
    if f <= 148.0:
        u = smoothstep(122.0, 148.0, f)
        return lerp(PIN_COCKED_X, PIN_STRIKE_X, u * u)
    if f <= 190.0:
        return lerp(PIN_STRIKE_X, PIN_REST_X, smoothstep(148.0, 190.0, f))
    return PIN_REST_X


def wad_cushion_scale(f: float) -> float:
    """Accordion cushion axial scale [0.42..1.0]: crushes at ignition (f=255), rebounds at muzzle."""
    if f <= 198.0:
        return 1.0
    if f <= 255.0:
        return lerp(1.0, 0.42, smoothstep(198.0, 255.0, f))
    if f <= 430.0:
        return lerp(0.42, 0.56, smoothstep(255.0, 430.0, f))
    if f <= 555.0:
        return lerp(0.56, 0.94, smoothstep(430.0, 555.0, f))
    return 0.94


def wad_x(f: float) -> float:
    """Wad rear gas-seal X: seated (-0.052) -> bore acceleration -> muzzle (0.432 @ f=515) -> drag stall."""
    if f <= 205.0:
        return WAD_START_X
    if f <= 515.0:
        u = (f - 205.0) / 310.0
        # Physically accelerating profile passing barrel_mid (~0.20m) at f=385, muzzle at f=515
        s = 0.52 * (u * u) + 0.48 * u
        return lerp(WAD_START_X, 0.432, s)
    if f <= 735.0:
        # Smooth entry speed matched, braking exponentially as 4-petal parachute inflates
        u = (f - 515.0) / 220.0
        return 0.432 + 0.193 * (1.0 - (1.0 - u) * (1.0 - u))
    u = clamp((f - 735.0) / 225.0, 0.0, 1.0)
    return 0.625 + 0.085 * (1.0 - (1.0 - u) * (1.0 - u))


def wad_tumble_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Full 3D world (loc, rot_rad) of the plastic wad including post-muzzle drag tumble (f>700)."""
    wx = wad_x(f)
    if f <= 700.0:
        return ((wx, BORE_Y, BORE_Z), (0.0, 0.0, 0.0))
    t = clamp((f - 700.0) / 260.0, 0.0, 1.0)
    u = t * t
    loc = (wx, BORE_Y + 0.018 * u, BORE_Z - 0.042 * u)
    rot = (1.65 * u, -2.85 * (t * (0.4 + 0.6 * t)), 1.95 * u)
    return (loc, rot)


def petal_open_angle(f: float) -> float:
    """4-petal shot cup peel angle in degrees: 0 deg inside barrel -> 115 deg parachute after muzzle."""
    if f <= 515.0:
        return 0.0
    if f <= 565.0:
        return 22.0 * smoothstep(515.0, 565.0, f)
    if f <= 720.0:
        return lerp(22.0, 115.0, smoothstep(565.0, 720.0, f))
    flutter = 2.4 * math.sin((f - 720.0) * 0.14) * smoothstep(720.0, 760.0, f)
    return 115.0 + flutter


# 9 non-overlapping 00-buckshot pellets packed in 3x3 staggered tiers inside the 12ga cup:
# (dx_in_cup, theta_deg, spread_vx_bonus, spread_vy, spread_vz)
_PELLET_SPECS: tuple[tuple[float, float, float, float, float], ...] = (
    (0.0042,   0.0, -0.018,  0.054,  0.008),
    (0.0046, 120.0, -0.014, -0.034,  0.072),
    (0.0050, 240.0, -0.015, -0.036, -0.068),
    (0.0132,  60.0,  0.003,  0.032,  0.068),
    (0.0136, 180.0,  0.000, -0.054,  0.004),
    (0.0140, 300.0,  0.005,  0.034, -0.066),
    (0.0222,  30.0,  0.020,  0.046,  0.048),
    (0.0226, 150.0,  0.015, -0.044,  0.052),
    (0.0230, 270.0,  0.018,  0.004, -0.078),
)


def pellet_pos(f: float, idx: int) -> tuple[float, float, float]:
    """World XYZ of 00-buckshot pellet `idx` (0..8): tightly packed in cup -> dramatic bounded 3D swarm."""
    dx_cup, theta_deg, dvx, dvy, dvz = _PELLET_SPECS[int(idx) % PELLET_COUNT]
    th = math.radians(theta_deg)
    cup_floor = wad_x(f) + WAD_SEAL_LEN + WAD_CUSHION_LEN * wad_cushion_scale(f)
    choke_pinch = 1.0 - 0.012 * smoothstep(CHOKE_START_X, MUZZLE_X, cup_floor + dx_cup) * (1.0 - smoothstep(515.0, 526.0, f))
    r0 = (PELLET_RING_R + 0.00010) * choke_pinch
    y0, z0 = r0 * math.cos(th), r0 * math.sin(th)
    if f <= 515.0:
        return (cup_floor + dx_cup, y0, z0)
    # C1-matched supersonic exit: dense 00 pellets outrun braking parachute wad & fan toward camera in 3D cone
    exit_floor = 0.432 + WAD_SEAL_LEN + WAD_CUSHION_LEN * wad_cushion_scale(515.0)
    u = clamp((f - 515.0) / 445.0, 0.0, 1.0)
    glide = 0.65 * u + 0.35 * (1.0 - (1.0 - u) * (1.0 - u))
    flight_x = exit_floor + dx_cup + (0.440 + dvx) * glide
    spread = smoothstep(525.0, 960.0, f) * (0.35 + 0.65 * u)
    return (flight_x, y0 + dvy * spread, z0 + dvz * spread)


def gas_cloud_state(f: float) -> dict[str, Any]:
    """Deterministic primer flash, propellant plasma, bore pressure & compact muzzle starburst state."""
    primer = smoothstep(152.0, 160.0, f) * (1.0 - smoothstep(172.0, 218.0, f))
    powder = smoothstep(190.0, 224.0, f) * (1.0 - smoothstep(380.0, 545.0, f))
    muzzle = smoothstep(512.0, 524.0, f) * (1.0 - smoothstep(540.0, 572.0, f))
    muzzle_r = lerp(0.012, 0.068, smoothstep(514.0, 572.0, f))
    trails = smoothstep(535.0, 620.0, f) * (1.0 - 0.22 * smoothstep(880.0, 960.0, f))
    return {
        "primer_flash": primer,
        "powder_burn": powder,
        "bore_fill_x0": CHAMBER_START_X + 0.012,
        "bore_fill_x1": clamp(wad_x(f), CHAMBER_START_X + 0.014, MUZZLE_X),
        "muzzle_blast": muzzle,
        "muzzle_radius_m": muzzle_r,
        "pellet_trails": trails,
    }


# Continuous One-Take 9:16 Camera: Breech/Brand Safe Macro -> Smoothbore Wad Dolly ->
# Dynamic 3/4 Front-Quarter Tracking Sweep framing BOTH peeling 4-petal wad & ALL 9 spreading pellets.
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,   (-0.112, -0.490,  0.032), (-0.056, 0.0, -0.006), 44.0, 5.8,  1.6),
    (85.0,  (-0.095, -0.385,  0.022), (-0.054, 0.0, -0.004), 47.0, 6.0,  0.8),
    (160.0, (-0.080, -0.345,  0.016), (-0.052, 0.0, -0.002), 48.0, 6.4, -0.4),
    (255.0, ( 0.018, -0.305,  0.012), ( 0.012, 0.0,  0.000), 52.0, 6.6, -1.8),
    (385.0, ( 0.205, -0.305,  0.010), ( 0.186, 0.0,  0.000), 54.0, 6.8, -2.4),
    (515.0, ( 0.560, -0.295,  0.016), ( 0.452, 0.0,  0.000), 52.0, 6.6,  0.6),
    (635.0, ( 0.855, -0.295,  0.024), ( 0.618, 0.0,  0.000), 50.0, 6.4,  2.0),
    (745.0, ( 1.075, -0.365,  0.030), ( 0.708, 0.0, -0.005), 48.0, 6.2,  1.2),
    (855.0, ( 1.245, -0.435,  0.034), ( 0.778, 0.0, -0.010), 47.0, 6.0,  0.4),
    (960.0, ( 1.385, -0.485,  0.038), ( 0.822, 0.0, -0.015), 46.0, 5.8,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def _swarm_wad_centroid(f: float) -> tuple[float, float, float]:
    """Dynamic weighted aim point (45% peeling wad + 55% 9-pellet cloud) for Beats 3-4 tracking."""
    wloc, _ = wad_tumble_pose(f)
    pts = [pellet_pos(f, i) for i in range(PELLET_COUNT)]
    pc = tuple(sum(p[j] for p in pts) / float(PELLET_COUNT) for j in range(3))
    cy = clamp(0.45 * wloc[1] + 0.55 * pc[1], -0.005, 0.002)
    return (0.45 * (wloc[0] + 0.014) + 0.55 * pc[0], cy, 0.45 * wloc[2] + 0.55 * pc[2])


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous SPAS-12 One-Take Camera (Catmull-Rom + Beat 3-4 dynamic 3/4 centroid lock)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots, seg = _CAM_KNOTS, len(_CAM_KNOTS) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt_k = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    w_dyn = smoothstep(500.0, 560.0, f)
    tgt = tuple(lerp(tgt_k[j], _swarm_wad_centroid(f)[j], w_dyn) for j in range(3)) if w_dyn > 0.0 else tgt_k
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 5.6, 7.1)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active mechanical focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 240.0:
        u, v = smoothstep(1.0, 160.0, f), smoothstep(195.0, 240.0, f)
        wx = wad_x(f)
        return ((lerp(lerp(-0.110, -0.095, u), wx - 0.045, v), -0.028, lerp(-0.048, -0.028, u)),
                (lerp(lerp(0.015, -0.008, u), wx + 0.075, v), 0.028, lerp(0.042, 0.028, u)))
    if f <= 480.0:
        wx = wad_x(f)
        return ((wx - 0.045, -0.022, -0.032), (wx + 0.075, 0.022, 0.032))
    wloc, _ = wad_tumble_pose(f)
    pts = [pellet_pos(f, i) for i in range(PELLET_COUNT)]
    xs = [p[0] for p in pts] + [wloc[0] - 0.012, wloc[0] + 0.032]
    ys = [p[1] for p in pts] + [wloc[1] - 0.024, wloc[1] + 0.024]
    zs = [p[2] for p in pts] + [wloc[2] - 0.026, wloc[2] + 0.026]
    return ((min(xs) - 0.008, min(ys) - 0.008, min(zs) - 0.008),
            (max(xs) + 0.008, max(ys) + 0.008, max(zs) + 0.008))
