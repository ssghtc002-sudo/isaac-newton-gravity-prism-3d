"""cannon_contract.py — Episode #14 `how-old-war-cannon-works` Pure-Python SSOT (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-old-war-cannon-works"
AUDIO_VERSION = "v1_old_war_cannon_26s"
FPS = 60
TOTAL_FRAMES = 1560
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "kloppenheim_06_puresky",
    "pbr_bronze": "Metal017",
    "pbr_oak_deck": "weathered_brown_planks",
    "pbr_iron_ball": "rusty_metal_02",
    "pbr_hemp_rope": "rough_linen",
}

# Canonical World Coordinates (1776 24-Pounder Cast-Bronze Naval Cannon along +X; cutaway faces -Y)
DECK_Z = 0.000
BORE_Z = 0.960
BORE_DIAM_M, BORE_R_M = 0.148, 0.074
BALL_R_M = 0.068
BREECH_OUTER_R_M, MUZZLE_OUTER_R_M = 0.145, 0.108
CASCABEL_TIP_X, CASCABEL_NECK_X = -0.220, -0.140
BREECH_X, CHAMBER_END_X, TRUNNION_X, MUZZLE_X = 0.000, 0.460, 1.180, 2.680
TOUCHHOLE_X, TOUCHHOLE_TOP_Z = 0.060, BORE_Z + 0.145
BAG_LEN_M, BAG_R_M, BAG_SEATED_X = 0.340, 0.069, 0.190  # Bag center when seated (0.02..0.36m)
WADDING_LEN_M, WADDING_GAP_BALL_M = 0.036, 0.020  # Wadding 0.3635..0.3995m (+3.5mm bag, +2.0mm ball)
BALL_SEATED_X = 0.472  # Solid iron cannonball center seated 2.0mm clear of hemp wadding (rear 0.4015m)
CARRIAGE_REAR_X, CARRIAGE_FRONT_X, CARRIAGE_HALF_W = -0.280, 1.580, 0.340
WHEEL_R_M, AXLE_REAR_X, AXLE_FRONT_X = 0.210, -0.050, 1.360
BULWARK_X = 2.550
RINGBOLT_PORT = (BULWARK_X, 0.720, 0.880)
RINGBOLT_STBD = (BULWARK_X, -0.980, 0.700)
ROPE_RADIUS_M, RECOIL_STROKE_M = 0.0325, -1.450
BRAND_MARK, BRAND_POS = "GOYAL S MO • 1776", (0.790, -0.109, 1.058)
XRAY_START_F, XRAY_END_F = 995, 1042
TARGET_IMPACT_F = 1226
TARGET_X, TARGET_Y, TARGET_DECK_Z = 9.460, 0.000, -0.660  # Standing 1.76m soldier face/eyes at exact Z=BORE_Z (0.960m)

# 4 Cinematic Beats (60 fps, 1560 frames = 26.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_LOAD_POWDER_BALL": (1, 450),
    "B2_TOUCHHOLE_IGNITION": (451, 1002),
    "B3_SUPERSONIC_BLAST": (1003, 1266),
    "B4_CARRIAGE_RECOIL_ROPE": (1267, 1560),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_ram_powder_and_iron_ball", 1, 450),
    ("2_touchhole_spark_1000x_gas", 451, 1002),
    ("3_muzzle_blast_supersonic_ball", 1003, 1266),
    ("4_carriage_recoil_hemp_rope_yank", 1267, 1560),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (1002, 1266)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice & CC0/PD Foley)
EV: dict[str, int] = {
    "powder_ram_start": 18,
    "powder_ram_thud": 174,
    "ball_ram_start": 240,
    "ball_seat_clank": 396,
    "match_approach": 468,
    "touchhole_spark": 532,
    "flame_jet_inside": 672,
    "powder_flash": 744,
    "pressure_surge": 888,
    "bgm_silence_start": 984,
    "bgm_resume": 1002,
    "cannon_blast": 1002,
    "muzzle_exit": 1046,
    "sonic_crack": 1194,
    "recoil_start": 1288,
    "rope_taut_snap": 1478,
    "carriage_settle": 1512,
}

# Exact Director-Approved Verbatim Voiceover (75 words, en-US-BrianNeural @ +4%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_ram_powder", "start_s": 0.08, "max_end_s": 3.65, "rate": "+4%",
     "text": "Crewmen ram a cloth bag of black powder down a bronze cannon barrel."},
    {"id": "s2_ram_ball", "start_s": 3.70, "max_end_s": 7.45, "rate": "+4%",
     "text": "Next, they shove a solid iron cannonball tightly against the charge."},
    {"id": "s3_touchhole", "start_s": 7.55, "max_end_s": 10.95, "rate": "+4%",
     "text": "A burning match lights loose powder at the tiny rear touchhole."},
    {"id": "s4_gas_expand", "start_s": 11.00, "max_end_s": 16.40, "rate": "+4%",
     "text": "Fire jets inside, flashing solid grains into superheated gas expanding a thousand times."},
    {"id": "s5_supersonic", "start_s": 16.72, "max_end_s": 21.05, "rate": "+4%",
     "text": "Trapped inside the breech, crushing pressure blasts the iron ball faster than sound."},
    {"id": "s6_recoil_rope", "start_s": 21.12, "max_end_s": 25.45, "rate": "+4%",
     "text": "Equal recoil hurls the heavy carriage backward until thick deck ropes yank it still."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (110, 340, 545, 840, 1028, 1054, 1236, 1485)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def powder_bag_x(f: float) -> float:
    """Cloth black-powder bag center X: shoved from muzzle bore (1.95m) -> breech seat (0.19m @ f=174)."""
    if f <= 18.0: return 1.950
    if f <= 174.0:
        u = clamp((f - 18.0) / 156.0, 0.0, 1.0)
        return lerp(1.950, BAG_SEATED_X, 0.30 * (u * u) + 0.70 * smoothstep(0.0, 1.0, u))
    if f <= 190.0:
        u = (f - 174.0) / 16.0
        return BAG_SEATED_X + 0.008 * math.sin(math.pi * u) * (1.0 - u)
    return BAG_SEATED_X


def ramrod_head_x(f: float) -> tuple[bool, float]:
    """Wooden ramrod head `(visible, x_m)`: rams bag (f=18..174), retracts, approaches (f=232..240), rams ball."""
    if f < 10.0 or f > 448.0: return (False, MUZZLE_X + 0.85)
    if f <= 174.0: return (True, powder_bag_x(f) + BAG_LEN_M * 0.5 + 0.002)
    if f <= 232.0: return (True, lerp(BAG_SEATED_X + BAG_LEN_M * 0.5 + 0.002, MUZZLE_X + 0.55, smoothstep(174.0, 232.0, f)))
    if f <= 240.0: return (True, lerp(MUZZLE_X + 0.55, 2.200 + BALL_R_M + 0.002, smoothstep(232.0, 240.0, f)))
    if f <= 396.0: return (True, cannonball_pose(f)[1] + BALL_R_M + 0.002)
    return (True, lerp(BALL_SEATED_X + BALL_R_M + 0.002, MUZZLE_X + 0.85, smoothstep(396.0, 448.0, f)))


def slow_match_tip(f: float) -> tuple[bool, tuple[float, float, float]]:
    """Glowing linstock slow-match tip `(visible, xyz)`: swings down to touchhole (f=468..532), lifts clear."""
    if f < 455.0 or f > 710.0: return (False, (TOUCHHOLE_X - 0.18, -0.26, TOUCHHOLE_TOP_Z + 0.36))
    if f <= 532.0:
        u = smoothstep(468.0, 532.0, f)
        return (True, (lerp(TOUCHHOLE_X - 0.20, TOUCHHOLE_X, u), lerp(-0.26, 0.0, u), lerp(TOUCHHOLE_TOP_Z + 0.34, TOUCHHOLE_TOP_Z + 0.012, u)))
    if f <= 595.0:
        return (True, (TOUCHHOLE_X, 0.0, TOUCHHOLE_TOP_Z + 0.012))
    u = smoothstep(595.0, 710.0, f)
    return (True, (lerp(TOUCHHOLE_X, TOUCHHOLE_X - 0.35, u), lerp(0.0, -0.38, u), lerp(TOUCHHOLE_TOP_Z + 0.012, TOUCHHOLE_TOP_Z + 0.42, u)))


def touchhole_spark_intensity(f: float) -> float:
    """Loose priming powder spark-flare intensity [0..1] at rear touchhole (f=532..690)."""
    if f < 530.0 or f > 695.0: return 0.0
    return smoothstep(530.0, 546.0, f) if f <= 546.0 else max(0.0, 1.0 - smoothstep(575.0, 695.0, f))


def vent_flame_jet_depth(f: float) -> float:
    """Normalized [0..1] fire jet penetration down the 6mm vertical vent into breech (f=672..755)."""
    if f <= 672.0: return 0.0
    if f <= 744.0: return smoothstep(672.0, 744.0, f)
    return max(0.0, 1.0 - smoothstep(820.0, 960.0, f))


def breech_gas_expansion(f: float) -> float:
    """Normalized [0..1] 1,000x superheated black-powder gas pressure inside breech (f=744..1002 peak)."""
    if f <= 744.0: return 0.0
    if f <= 1002.0: return ((f - 744.0) / 258.0) ** 1.85
    if f <= 1140.0: return math.exp(-3.1 * ((f - 1002.0) / 138.0))
    return 0.0


def cannonball_pose(f: float) -> tuple[bool, float]:
    """Solid 24-lb iron ball `(visible, x_m)`: f<=1134 locked; f=1226..1236 blasts straight out of breach at 10.3m/s."""
    if f < 236.0 or f > 1270.0: return (False, BALL_SEATED_X)
    if f <= 396.0:
        u = clamp((f - 240.0) / 156.0, 0.0, 1.0)
        return (True, lerp(2.200, BALL_SEATED_X, 0.28 * (u * u) + 0.72 * smoothstep(0.0, 1.0, u)))
    if f <= 1002.0: return (True, BALL_SEATED_X)
    if f <= 1046.0:
        u = (f - 1002.0) / 44.0
        return (True, lerp(BALL_SEATED_X, MUZZLE_X, 0.25 * u + 0.75 * (u * u)))
    x_imp, span = TARGET_X - 0.160, float(TARGET_IMPACT_F - 1046)
    if f <= 1134.0:
        return (True, MUZZLE_X + (x_imp - MUZZLE_X) * (1.0 - (1.0 - (f - 1046.0) / span) ** 2.35))
    x1134 = MUZZLE_X + (x_imp - MUZZLE_X) * (1.0 - (1.0 - 88.0 / span) ** 2.35)
    if f <= float(TARGET_IMPACT_F): return (True, lerp(x1134, 8.460, smoothstep(1134.0, float(TARGET_IMPACT_F), f)))
    if f <= 1236.0: return (True, 8.460 + 0.880 * (((f - float(TARGET_IMPACT_F)) / 10.0) ** 1.95))
    return (True, 9.340 + 10.296 * ((f - 1236.0) / float(FPS)))


def cannonball_yz(f: float) -> tuple[float, float]:
    """Post-breach `(y_m, z_m)` aligned straight out of hull breach center at f=1236 with active velocity blur."""
    if f <= 1134.0: return (0.0, BORE_Z)
    if f <= float(TARGET_IMPACT_F):
        u = smoothstep(1134.0, float(TARGET_IMPACT_F), f)
        return (0.820 * u, lerp(BORE_Z, 0.720, u))
    if f <= 1236.0:
        w = ((f - float(TARGET_IMPACT_F)) / 10.0) ** 1.95
        return (0.820 - 0.470 * w, 0.720 + 0.040 * w)
    dt = (f - 1236.0) / float(FPS)
    return (0.350 - 5.499 * dt, 0.760 + 0.468 * dt)


def target_ragdoll_state(f: float) -> dict[str, float]:
    """Comedic `@zackdfilms` Redcoat wide-eyed shock recoil -> backward slapstick tumble (head framed cleanly at f=1236)."""
    panic = smoothstep(1155.0, 1222.0, f)
    if f <= float(TARGET_IMPACT_F):
        return {"panic": panic, "impact": 0.0, "dx": 0.0, "dy": 0.0, "dz": 0.0, "pitch_deg": 0.0, "yaw_deg": 0.0}
    dt = (f - float(TARGET_IMPACT_F)) / float(FPS)
    return {
        "panic": 1.0, "impact": smoothstep(float(TARGET_IMPACT_F), float(TARGET_IMPACT_F) + 7.0, f),
        "dx": 1.15 * dt + 1.45 * dt * dt, "dy": 0.14 * dt, "dz": 0.72 * dt - 2.60 * dt * dt,
        "pitch_deg": min(84.0, 52.0 * dt + 90.0 * dt * dt), "yaw_deg": 20.0 * dt,
    }


def carriage_recoil_x(f: float) -> float:
    """Equal-and-opposite carriage recoil X offset (0.0m -> -1.45m @ f=1478 yanked still by hemp ropes)."""
    if f <= 1002.0: return 0.0
    if f <= 1288.0: return -0.055 * smoothstep(1002.0, 1080.0, f)
    if f <= 1478.0:
        u = clamp((f - 1288.0) / 190.0, 0.0, 1.0)
        return lerp(-0.055, RECOIL_STROKE_M, 1.0 - (1.0 - u) ** 2.15)
    t_s = (f - 1478.0) / float(FPS)
    return RECOIL_STROKE_M + 0.082 * math.sin(2.0 * math.pi * 2.4 * t_s) * math.exp(-3.8 * t_s)


def carriage_wheel_rot_y(f: float) -> float:
    """Elm truck wheel rotation angle (radians around Y) rolling strictly without slip on oak deck."""
    return carriage_recoil_x(f) / WHEEL_R_M


def breeching_rope_state(f: float) -> dict[str, float]:
    """Thick 65mm hemp breeching rope tension [0..1], catenary sag (m), and yank vibration amplitude (m)."""
    rx = abs(carriage_recoil_x(f))
    tension = clamp((rx / abs(RECOIL_STROKE_M)) ** 2.4, 0.0, 1.0)
    sag_m = lerp(0.340, 0.008, smoothstep(0.0, 0.96, tension))
    vib_m = 0.0
    if f >= 1478.0:
        dt = (f - 1478.0) / float(FPS)
        vib_m = 0.028 * math.sin(2.0 * math.pi * 16.0 * dt) * math.exp(-5.2 * dt)
    return {"tension": tension, "sag_m": sag_m, "vib_m": vib_m}


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_B12: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    ( 2.38, -2.02, 1.06), ( 1.94, 0.0, 0.95), 34.0, 6.8,  1.4),
    (110.0,  ( 1.58, -1.94, 1.15), ( 0.99, 0.0, 0.94), 37.0, 7.1,  0.6),
    (174.0,  ( 0.76, -1.88, 1.10), ( 0.25, 0.0, 0.94), 40.0, 7.5, -0.4),
    (225.0,  ( 0.64, -2.04, 1.16), ( 0.35, 0.0, 0.94), 36.0, 7.1, -0.2),
    (240.0,  ( 1.56, -2.14, 1.04), ( 2.08, 0.0, 0.95), 34.0, 6.8, -1.0),
    (340.0,  ( 0.44, -1.98, 1.04), ( 1.00, 0.0, 0.96), 38.0, 7.1, -0.8),
    (396.0,  (-0.14, -2.04, 1.12), ( 0.32, 0.0, 0.95), 37.5, 7.5, -0.4),
    (450.0,  (-0.18, -2.00, 1.16), ( 0.26, 0.0, 0.96), 39.0, 8.0, -0.6),
    (465.0,  (-0.24, -1.80, 1.22), ( 0.10, 0.0, 1.03), 49.0, 8.5, -0.8),
    (545.0,  (-0.16, -1.74, 1.18), ( 0.09, 0.0, 1.04), 51.0, 9.0, -1.1),
    (660.0,  ( 0.04, -1.78, 1.08), ( 0.22, 0.0, 0.96), 49.0, 9.0, -1.2),
    (744.0,  ( 0.22, -1.80, 1.04), ( 0.23, 0.0, 0.96), 48.0, 9.0, -1.4),
    (840.0,  ( 0.44, -1.82, 1.00), ( 0.22, 0.0, 0.96), 46.5, 9.0, -1.6),
    (1002.0, ( 0.64, -1.80, 1.06), ( 0.21, 0.0, 0.96), 45.5, 9.5, -2.0),
)
_CAM_B3: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 3A: 3/4 X-Ray bronze bore (1003..1042) -> solid bronze muzzle blast (1054) -> supersonic ride -> Redcoat impact
    (1003.0, ( 1.22, -2.18, 1.12), ( 0.56, 0.0, 0.96), 42.0, 8.0, -1.2),
    (1028.0, ( 1.94, -2.06, 1.16), ( 1.22, 0.0, 0.96), 43.0, 8.0, -1.5),
    (1054.0, ( 3.36, -2.92, 1.08), ( 3.04, 0.0, 0.96), 35.0, 7.5, -1.8),
    (1095.0, ( 5.88, -2.74, 1.04), ( 6.12, 0.0, 0.96), 44.0, 7.8, -1.6),
    (1134.0, ( 7.64, -2.76, 1.02), ( 7.92, 0.0, 0.96), 46.0, 8.0, -1.2),
    (1168.0, ( 8.54, -2.86, 1.04), ( 8.88, 0.0, 0.95), 44.0, 7.8, -0.8),
    (1222.0, ( 9.20, -3.12, 1.04), ( 9.52, 0.0, 0.90), 37.0, 7.1, -0.3),
    (1236.0, ( 9.52, -3.52, 1.04), ( 9.76, 0.0, 0.88), 33.0, 6.3,  0.5),
    (1266.0, (10.15, -4.15, 1.08), (10.55, 0.0, 0.82), 30.0, 5.6,  1.2),
)
_CAM_B4: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 4: Low-angle sweeping dolly-arc tracking carriage recoil -> taut hemp rope snap -> rising hero finish
    (1267.0, ( 2.30, -5.48, 0.98), ( 1.06, 0.0, 0.48), 25.5, 6.3,  1.4),
    (1365.0, ( 1.15, -5.45, 1.14), ( 0.24, 0.0, 0.46), 25.5, 6.3,  0.5),
    (1478.0, (-0.42, -5.56, 0.94), (-0.18, 0.0, 0.46), 26.0, 6.3, -0.9),
    (1560.0, (-0.82, -5.42, 1.32), (-0.18, 0.0, 0.48), 25.5, 6.3, -0.2),
)


def _mono_hermite(ts: list[float], ys: list[float], i: int, x: float) -> float:
    """C^1 monotone cubic Hermite (Fritsch-Carlson) so uneven knot spacing never overshoots."""
    n = len(ts)
    h = max(1e-6, ts[i + 1] - ts[i])
    u = clamp((x - ts[i]) / h, 0.0, 1.0)
    d = [(ys[k + 1] - ys[k]) / max(1e-6, ts[k + 1] - ts[k]) for k in range(n - 1)]
    m = [d[0]] + [0.0 if d[k - 1] * d[k] <= 0.0 else 0.5 * (d[k - 1] + d[k]) for k in range(1, n - 1)] + [d[-1]]
    for k in range(n - 1):
        if abs(d[k]) < 1e-9:
            m[k] = m[k + 1] = 0.0
        else:
            a, b = m[k] / d[k], m[k + 1] / d[k]
            s = a * a + b * b
            if s > 9.0:
                tau = 3.0 / math.sqrt(s)
                m[k], m[k + 1] = tau * a * d[k], tau * b * d[k]
    u2, u3 = u * u, u * u * u
    return (2 * u3 - 3 * u2 + 1) * ys[i] + (u3 - 2 * u2 + u) * h * m[i] + (-2 * u3 + 3 * u2) * ys[i + 1] + (u3 - u2) * h * m[i + 1]


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise monotone Hermite respecting hard cuts at 1002 & 1266)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_B12 if f <= 1002.0 else (_CAM_B3 if f <= 1266.0 else _CAM_B4)
    ts = [k[0] for k in knots]
    seg = next((i for i in range(len(knots) - 1) if f <= ts[i + 1]), len(knots) - 2)
    loc = tuple(_mono_hermite(ts, [k[1][j] for k in knots], seg, f) for j in range(3))
    tgt = tuple(_mono_hermite(ts, [k[2][j] for k in knots], seg, f) for j in range(3))
    lens = _mono_hermite(ts, [k[3] for k in knots], seg, f)
    fstop = clamp(_mono_hermite(ts, [k[4] for k in knots], seg, f), 4.0, 11.0)
    roll = _mono_hermite(ts, [k[5] for k in knots], seg, f)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Actual moving active hero bounds per beat (bag, ball, breech, X-ray bore ball, face impact, full recoiled cannon)."""
    if f <= 232.0:
        bx = powder_bag_x(f)
        x_hi = min(MUZZLE_X, bx + BAG_LEN_M * 0.5 + (0.145 if f <= 174.0 else 0.02))
        return ((bx - BAG_LEN_M * 0.5, -0.15, BORE_Z - 0.15), (x_hi, 0.15, BORE_Z + 0.15))
    if f <= 450.0:
        _, ball_x = cannonball_pose(f)
        x_lo = BAG_SEATED_X - BAG_LEN_M * 0.5 if f >= 390.0 else (ball_x - BALL_R_M - WADDING_GAP_BALL_M - WADDING_LEN_M * 0.5)
        x_hi = ball_x + BALL_R_M + (0.145 if f <= 396.0 else 0.04)
        return ((x_lo, -0.15, BORE_Z - 0.15), (x_hi, 0.15, BORE_Z + 0.15))
    if f <= 660.0:
        return ((-0.08, -0.15, BORE_Z - 0.15), (0.28, 0.15, TOUCHHOLE_TOP_Z + 0.10))
    if f <= 1002.0:
        return ((-0.02, -0.15, BORE_Z - 0.15), (0.48, 0.15, TOUCHHOLE_TOP_Z + 0.06))
    if f <= 1046.0:
        _, bx = cannonball_pose(f)
        return ((bx - 0.20, -0.18, BORE_Z - 0.18), (bx + 0.18, 0.18, BORE_Z + 0.18))
    if f <= 1060.0:
        _, bx = cannonball_pose(f)
        cx = max(MUZZLE_X, bx)
        return ((MUZZLE_X - 0.22, -0.24, BORE_Z - 0.24), (cx + 0.30, 0.24, BORE_Z + 0.24))
    if f <= 1215.0:
        _, bx = cannonball_pose(f)
        return ((bx - 0.42, -0.28, BORE_Z - 0.28), (bx + 0.18, 0.28, BORE_Z + 0.28))
    if f <= 1266.0:
        rd = target_ragdoll_state(f)
        cx = TARGET_X + rd["dx"] * 0.35
        return ((cx - 0.42, -0.34, BORE_Z - 0.52), (cx + 0.46, 0.34, BORE_Z + 0.42))
    rx = carriage_recoil_x(f)
    return ((CASCABEL_TIP_X - 0.06 + rx, -0.49, 0.00), (MUZZLE_X + 0.04 + rx, 0.49, BORE_Z + 0.16))
