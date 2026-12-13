"""catapult_contract.py — Episode #16 `how-fighter-jet-launches-ship` Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-fighter-jet-launches-ship"
AUDIO_VERSION = "v1_fighter_jet_catapult_34s"
FPS = 60
TOTAL_FRAMES = 2040
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "kloofendal_48d_partly_cloudy_puresky",
    "hdri_trough": "studio_small_09",
    "pbr_deck_nonskid": "Asphalt033",
    "pbr_catapult_steel": "Metal009",
    "pbr_bore_steel": "Metal049A",
    "pbr_airframe_steel": "Metal049A",
    "pbr_jbd_armor": "blue_metal_plate",
    "pbr_steam_pipe": "Metal009",
}

# Canonical World Coordinates (Nimitz C-13 Mod 1 Catapult along +X; Deck Z=0.0, Track Y=0.0)
DECK_Z = 0.0
TRACK_START_X, TRACK_BOW_X = 0.0, 91.44  # 300 ft exact C-13 catapult stroke
WATER_BRAKE_START_X, WATER_BRAKE_STOP_X = 88.20, 89.72  # 5 ft (1.52m) hydraulic arrest zone
CYL_Z, CYL_Y_OFFSET, CYL_ID_M, CYL_OD_M = -0.820, 0.420, 0.457, 0.560
HOLDBACK_X0, HOLDBACK_X1, HOLDBACK_Z = -0.580, 0.000, 0.340
JET_LEN_M, JET_SPAN_M, JET_NOSE_OFFSET_X, JET_NOZZLE_OFFSET_X = 18.30, 13.60, 4.90, -9.20
JBD_HINGE_X, JBD_WIDTH_M, JBD_CHORD_M, JBD_MAX_DEG = -16.80, 10.80, 4.20, 48.0
BRAND_MARK, BRAND_POS = "CAT-1 // GOYAL S MO", (0.62, -1.18, 0.004)
BRAND_SUB_POS = (-0.62, 0.114, -0.130)

# 4 Cinematic Beats (60 fps, 2040 frames = 34.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_DECK_LOCK_JBD": (1, 585),
    "B2_AFTERBURNER_STEAM": (586, 1177),
    "B3_HOLDBACK_POP_LAUNCH": (1178, 1810),
    "B4_BOW_WATER_BRAKE_LEAP": (1811, 2040),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_deck_lock_holdback", 1, 380),
    ("2_jbd_afterburner_shake", 381, 785),
    ("3_below_deck_steam_pistons", 786, 1390),
    ("4_deck_blast_165mph", 1391, 1810),
    ("5_bow_water_brake_skyward", 1811, 2040),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (380, 1390, 1810)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice & Real CC0/PD Foley)
EV: dict[str, int] = {
    "jet_roll_start": 12, "shuttle_lock": 189,
    "holdback_engage": 246, "holdback_pin": 297,
    "jbd_rise_start": 432, "jbd_locked": 528,
    "throttle_slam": 618, "afterburner_ignite": 656, "deck_shake_peak": 702,
    "cutaway_dive": 786, "steam_valve_open": 870, "steam_flood_peak": 996,
    "pressure_spike": 1074, "bgm_silence_start": 1159, "bgm_resume": 1177,
    "holdback_pop": 1177, "piston_rocket": 1260, "deck_emerge": 1392,
    "catapult_blast": 1536, "peak_165mph": 1662,
    "water_brake_hit": 1852, "shuttle_stop": 1883, "jet_liftoff": 1959,
}

# Exact Director-Approved Verbatim Voiceover (95 words, en-US-BrianNeural @ +4%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_nose_lock", "start_s": 0.08, "max_end_s": 3.70, "rate": "+4%",
     "text": "A fighter jet rolls forward, locking its nose gear onto a deck shuttle."},
    {"id": "s2_holdback_pin", "start_s": 3.75, "max_end_s": 6.32, "rate": "+4%",
     "text": "A steel holdback bar pins the jet dead still."},
    {"id": "s3_blast_shield", "start_s": 6.40, "max_end_s": 9.65, "rate": "+4%",
     "text": "Behind it, a blast shield rises to block scorching exhaust."},
    {"id": "s4_afterburner", "start_s": 9.75, "max_end_s": 13.00, "rate": "+4%",
     "text": "The pilot slams full afterburner, shaking the steel runway."},
    {"id": "s5_steam_flood", "start_s": 13.08, "max_end_s": 17.78, "rate": "+4%",
     "text": "Below deck, nuclear-heated steam floods two 300-foot catapult cylinders."},
    {"id": "s6_holdback_pop", "start_s": 17.85, "max_end_s": 20.92, "rate": "+4%",
     "text": "Pressure spikes until the holdback bar pops free cleanly."},
    {"id": "s7_twin_pistons", "start_s": 21.02, "max_end_s": 25.30, "rate": "+4%",
     "text": "Twin pistons rocket through slotted tubes, flinging the 30-ton jet forward."},
    {"id": "s8_zero_to_165", "start_s": 25.45, "max_end_s": 30.18, "rate": "+4%",
     "text": "It blasts from zero to 165 miles per hour in two seconds."},
    {"id": "s9_water_brakes", "start_s": 30.25, "max_end_s": 33.48, "rate": "+4%",
     "text": "At the bow, water brakes stop the shuttle as the jet leaps skyward."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (120, 297, 520, 680, 960, 1192, 1620, 1868, 1955)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def jbd_angle_deg(f: float) -> float:
    """Hydraulic Jet Blast Deflector pitch angle (0 deg flush -> 48 deg locked @ f=528)."""
    if f <= 432.0: return 0.0
    if f <= 528.0: return JBD_MAX_DEG * smoothstep(432.0, 528.0, f)
    if f <= 544.0:
        u = (f - 528.0) / 16.0
        return JBD_MAX_DEG + 0.55 * math.sin(math.pi * u) * (1.0 - u)
    return JBD_MAX_DEG


def afterburner_intensity(f: float) -> float:
    """Normalized [0..1] F414 twin-afterburner thrust & shock-diamond flare (strictly 0.0 before f=618)."""
    if f < 618.0: return 0.0
    if f < 656.0: return lerp(0.0, 0.45, smoothstep(618.0, 656.0, f))
    if f < 702.0: return lerp(0.45, 1.00, smoothstep(656.0, 702.0, f))
    return 1.00 + 0.04 * math.sin(f * 0.85)


def deck_vibration_z(f: float) -> float:
    """High-frequency runway vibration (meters) during pinned full afterburner (f=656..1177)."""
    if f < 656.0 or f > 1177.0: return 0.0
    env = smoothstep(656.0, 702.0, f) * (1.0 - 0.5 * smoothstep(1159.0, 1177.0, f))
    return 0.0085 * env * (0.6 * math.sin(f * 1.93) + 0.4 * math.sin(f * 3.17))


def steam_pressure_psi(f: float) -> float:
    """Below-deck C-13 cylinder steam pressure (0 -> 1,050 PSI spike @ f=1177 -> expands along 300 ft stroke)."""
    if f <= 870.0: return 0.0
    if f <= 1074.0: return 720.0 * smoothstep(870.0, 1074.0, f)
    if f <= 1177.0: return lerp(720.0, 1050.0, ((f - 1074.0) / 103.0) ** 1.65)
    if f <= 1852.0: return lerp(1050.0, 420.0, smoothstep(1177.0, 1852.0, f))
    return 420.0 * math.exp(-4.5 * clamp((f - 1852.0) / 90.0, 0.0, 1.0))


def holdback_state(f: float) -> dict[str, Any]:
    """Repeatable tension-calibrated steel holdback bar engagement, strain [0..1], and explosive pop @ f=1177."""
    engaged = smoothstep(246.0, 297.0, f)
    popped = f >= 1177.0
    strain = clamp(afterburner_intensity(f) * 0.55 + (steam_pressure_psi(f) / 1050.0) * 0.45, 0.0, 1.0) if (f >= 297.0 and not popped) else 0.0
    sep_m = 0.0 if not popped else 0.48 * smoothstep(1177.0, 1196.0, f)
    drop_deg = 0.0 if not popped else 44.0 * smoothstep(1177.0, 1202.0, f)
    return {"engaged": engaged, "pinned": f >= 297.0 and not popped, "popped": popped,
            "strain": strain, "sep_m": sep_m, "drop_deg": drop_deg}


def shuttle_x(f: float) -> float:
    """C-13 deck shuttle & twin steam piston X (m): pinned at 0.0m -> rockets 0..88.2m -> water-brake stops @ 89.72m."""
    if f <= 1177.0: return 0.0
    if f <= 1392.0:
        # Explosive below-deck piston launch surge (0.0m @1177 -> ~0.73m @1192 with strong motion blur -> 14.5m @1392)
        u = clamp((f - 1177.0) / 215.0, 0.0, 1.0)
        return 14.50 * (0.28 * (u ** 0.72) + 0.72 * (u ** 1.65))
    if f <= 1852.0:
        # High-speed deck track run 14.5m -> 88.20m (water brake entry @ f=1852)
        u = clamp((f - 1392.0) / 460.0, 0.0, 1.0)
        return lerp(14.50, WATER_BRAKE_START_X, 0.28 * u + 0.72 * (u ** 1.48))
    if f <= 1883.0:
        # 5-foot (1.52m) bow water-brake hydraulic arrest (88.20m -> 89.72m dead stop @ f=1883)
        u = clamp((f - 1852.0) / 31.0, 0.0, 1.0)
        return lerp(WATER_BRAKE_START_X, WATER_BRAKE_STOP_X, 1.0 - (1.0 - u) ** 2.8)
    return WATER_BRAKE_STOP_X


def water_brake_intensity(f: float) -> float:
    """Pressurized bow water-brake hydraulic spray & shock intensity [0..1] (f=1852..2005)."""
    if f < 1852.0 or f > 2005.0: return 0.0
    return smoothstep(1852.0, 1862.0, f) * (1.0 - smoothstep(1905.0, 2005.0, f))


def jet_speed_mph(f: float) -> float:
    """Diegetic launch speed curve (0 -> 165 mph at bow release, climbs to 188 mph in skyward climb)."""
    if f <= 1177.0: return 0.0
    if f <= 1852.0: return 165.0 * clamp((f - 1177.0) / 675.0, 0.0, 1.0) ** 0.88
    return lerp(165.0, 188.0, smoothstep(1852.0, 2040.0, f))


def jet_pose(f: float) -> dict[str, Any]:
    """30-ton Fighter Jet world pose `(loc, pitch_deg, airframe_squat_z, airframe_pitch_deg, nose_gear_x, ...)`."""
    if f <= 189.0:
        u = smoothstep(12.0, 189.0, f)
        nx = lerp(-2.60, 0.00, u)
        return {"loc": (nx - JET_NOSE_OFFSET_X, 0.0, DECK_Z), "pitch_deg": 0.0,
                "airframe_squat_z": 0.0, "airframe_pitch_deg": 0.0,
                "nose_gear_x": nx, "launch_bar_locked": f >= 187.0, "airborne": False}
    if f <= 1177.0:
        # Tires stay strictly grounded at Z=0.000m; afterburner squat/vibration compresses airframe onto oleo struts
        ab = afterburner_intensity(f)
        squat_z = deck_vibration_z(f) - 0.055 * ab
        return {"loc": (-JET_NOSE_OFFSET_X, 0.0, DECK_Z), "pitch_deg": 0.0,
                "airframe_squat_z": squat_z, "airframe_pitch_deg": -0.85 * ab,
                "nose_gear_x": 0.0, "launch_bar_locked": True, "airborne": False}
    if f <= 1852.0:
        sx = shuttle_x(f)
        return {"loc": (sx - JET_NOSE_OFFSET_X, 0.0, DECK_Z), "pitch_deg": 0.0,
                "airframe_squat_z": 0.0, "airframe_pitch_deg": 0.0,
                "nose_gear_x": sx, "launch_bar_locked": True, "airborne": False}
    # Decouples cleanly at water-brake entry (X=88.2m), clears bow (X=91.44m), leaps sharply skyward (+18.5 deg pitch)
    dt = (f - 1852.0) / float(FPS)
    v_x = 12.2  # Cinematic climb speed keeping bow + spray & climbing F/A-18E united in 9:16 payoff
    nx = WATER_BRAKE_START_X + v_x * dt
    climb_u = smoothstep(1878.0, 1966.0, f)
    z_alt = 0.0 if f <= 1872.0 else 10.40 * (smoothstep(1872.0, 2040.0, f) ** 1.38)
    pitch = 18.5 * climb_u
    return {"loc": (nx - JET_NOSE_OFFSET_X, 0.0, z_alt), "pitch_deg": pitch,
            "airframe_squat_z": 0.0, "airframe_pitch_deg": 0.0,
            "nose_gear_x": nx, "launch_bar_locked": False, "airborne": f > 1883.0}


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    ( 3.20, -4.40,  1.25), (-1.20, 0.0,  0.55), 42.0, 3.2,  0.8),
    (186.0,  ( 2.10, -3.10,  0.92), ( 0.00, 0.0,  0.32), 50.0, 3.2,  0.4),
    (297.0,  ( 1.25, -2.45,  0.74), (-0.30, 0.0,  0.28), 56.0, 3.2,  0.0),
    (380.0,  ( 1.05, -2.55,  0.78), (-0.25, 0.0,  0.30), 54.0, 3.2,  0.0),
    (381.0,  (-22.20, -13.80, 3.15), (-13.60, 0.0,  1.92), 21.5, 2.9, -0.8),
    (528.0,  (-22.50, -13.60, 3.15), (-13.60, 0.0,  1.92), 21.5, 2.9, -0.6),
    (680.0,  (-22.80, -13.40, 3.15), (-13.60, 0.0,  1.92), 21.5, 2.8, -1.0),
    (785.0,  (-1.80, -4.60,   0.78), (-0.25, 0.0, -0.34), 38.0, 5.4, -0.3),
    (870.0,  ( 1.20, -4.12,   0.04), (-0.35, 0.0, -0.62), 42.0, 5.6,  0.0),
    (1074.0, ( 1.15, -4.12,   0.02), (-0.35, 0.0, -0.62), 42.0, 5.6,  0.4),
    (1192.0, ( 1.35, -4.12,   0.00), (-0.05, 0.0, -0.60), 42.0, 5.6,  0.8),
    (1390.0, (15.85, -4.12,  -0.04), (14.30, 0.0, -0.64), 42.0, 5.6,  1.2),
    (1391.0, (26.67, -9.20,   1.44), ( 9.32, 0.0,  1.28), 19.6, 2.9, -1.8),
    (1620.0, (55.82, -9.20,   1.44), (38.47, 0.0,  1.28), 19.6, 2.9, -2.2),
    (1810.0, (91.62, -9.20,   1.44), (74.27, 0.0,  1.28), 19.6, 2.9, -1.4),
    (1811.0, (87.95, -4.05,   0.05), (89.80, 0.0, -0.60), 21.6, 5.4,  0.6),
    (1895.0, (87.95, -4.05,   0.05), (89.80, 0.0, -0.60), 21.6, 5.4,  0.8),
    (1955.0, (91.50, -27.50,  4.60), (96.00, 0.0,  3.20), 24.5, 3.0,  1.6),
    (2040.0, (98.50, -29.50,  6.20), (110.0, 0.0,  8.60), 24.0, 3.0,  2.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting cuts at 380, 1390 & 1810)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 380.0: knots = tuple(k for k in _CAM_KNOTS if k[0] <= 380.0)
    elif f <= 1390.0: knots = tuple(k for k in _CAM_KNOTS if 381.0 <= k[0] <= 1390.0)
    elif f <= 1810.0: knots = tuple(k for k in _CAM_KNOTS if 1391.0 <= k[0] <= 1810.0)
    else: knots = tuple(k for k in _CAM_KNOTS if k[0] >= 1811.0)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.8, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """SSOT active hero mechanical focus AABB per beat (nose gear/shuttle/holdback, JBD+aft jet, twin C-13, full jet, bow)."""
    if f <= 380.0:
        if f < 189.0:
            cx = 0.5 * (float(jet_pose(f)["nose_gear_x"]) + 0.0)
            return ((cx - 0.65, -0.35, 0.00), (cx + 0.65, 0.35, 0.85))
        return ((-0.70, -0.35, 0.00), (0.84, 0.35, 0.85))
    if f <= 740.0:
        return ((-19.20, -2.00, 0.25), (-11.60, 2.00, 3.55))
    if f <= 785.0:
        tx, ty, tz = camera_pose_at(f)["tgt"]
        return ((tx - 0.80, ty - 0.68, tz - 0.45), (tx + 0.80, ty + 0.68, tz + 0.50))
    if f <= 1390.0:
        cx = shuttle_x(f) - 0.25 if f <= 1215.0 else shuttle_x(f) - 0.10
        return ((cx - 0.72, -0.68, -1.10), (cx + 0.62, 0.68, -0.25))
    if f <= 1810.0:
        jx = float(jet_pose(f)["loc"][0])
        return ((jx - 6.80, -3.00, 0.15), (jx + 7.20, 3.00, 3.40))
    if f <= 1895.0:
        return ((88.25, -0.68, -1.12), (91.15, 0.68, 0.12))
    jp = jet_pose(f)["loc"]
    jx, jz = float(jp[0]), float(jp[2])
    return ((jx - 5.20, -2.80, jz + 0.20), (jx + 5.80, 2.80, jz + 3.60))
