"""taser_contract.py — Episode #10 `how-taser-freezes-body` Pure-Python SSOT (ZERO `bpy`, <= 325 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-taser-freezes-body"
AUDIO_VERSION = "v2_taser_freezes_body_30s"
FPS = 60
TOTAL_FRAMES = 1812
DURATION_S = TOTAL_FRAMES / FPS  # 30.20s
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_lab": "hospital_room_2",
    "hdri_macro": "studio_small_09",
    "pbr_taser_yellow": "Plastic013A",
    "pbr_taser_black": "Plastic012A",
    "pbr_machined_steel": "Metal032",
    "pbr_copper_wire": "Metal057A",
    "pbr_copper_gloss": "Metal047A",
    "pbr_denim_jacket": "denim_fabric",
    "pbr_denim_jeans": "denim_fabric_06",
    "pbr_lab_tiles": "Tiles107",
    "pbr_rubber_floor": "rubber_tiles",
    "pbr_mat_vinyl": "Leather034D",
}

# Canonical World Coordinates (+Y firing axis; camera stays strictly on -X side)
TASER_BASE_POS = (0.0, 0.0, 1.280)
MUZZLE_Y, MUZZLE_Z = 0.095, 1.350
DART_SPREAD_DEG = 8.0
DUMMY_STAND_Y, DUMMY_CHEST_Y = 2.400, 2.265
DART_UPPER_HIT = (-0.058, DUMMY_CHEST_Y + 0.004, 1.340)
DART_LOWER_HIT = (0.022, DUMMY_CHEST_Y + 0.010, 1.118)  # 0.222m vertical spread cleanly above waistband
HEART_POS = (0.022, 2.390, 1.305)
MAT_CENTER = (0.0, 3.450, 0.0)
MAT_TOP_Z = 0.215
LAB_FLOOR_Z = 0.0
# Seated 100% on solid upper yellow receiver flank (`Taser_Body_Upper`: Z=1.3587..1.3773, Y=-0.075..+0.005, minX=-0.0200)
BRAND_MARK, BRAND_POS = "GOYAL S MO", (-0.0206, -0.036, 1.3688)

# 4 Cinematic Beats (60 fps, 1812 frames = 30.20s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_TRIGGER_DARTS": (1, 420),
    "B2_50KV_ARC_19HZ": (421, 924),
    "B3_XRAY_NMI_HEART": (925, 1401),
    "B4_STATUE_FALL_UNLOCK": (1402, 1812),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_taser_trigger_nitrogen_darts", 1, 420),
    ("2_denim_50kv_arc_1200v_19hz", 421, 924),
    ("3_xray_nmi_nerve_heart", 925, 1401),
    ("4_statue_plank_fall_unlock", 1402, 1812),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (420,)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice & Foley)
EV: dict[str, int] = {
    "trigger_pull": 46,
    "nitrogen_pop": 138,
    "darts_launch": 144,
    "wire_zip_start": 246,
    "bgm_silence_start": 402,
    "bgm_resume": 420,
    "dart_contact": 420,
    "arc_50kv_strike": 476,
    "voltage_drop_1200v": 716,
    "pulse_19hz_start": 812,
    "xray_dive": 924,
    "nerve_hijack": 996,
    "muscle_lock": 1062,
    "heart_focus": 1180,
    "heartbeat_lub1": 1214,
    "exterior_pullback": 1402,
    "statue_tip_start": 1486,
    "mat_thud": 1566,
    "taser_cutoff": 1608,
    "muscle_unlock": 1710,
}

# Exact Director-Approved Verbatim Voiceover (85 words, en-US-BrianNeural @ +6%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_trigger_nitrogen", "start_s": 0.06, "max_end_s": 4.02, "rate": "+6%",
     "text": "Pull a Taser's trigger, and a nitrogen capsule blasts two barbed darts forward."},
    {"id": "s2_copper_wires", "start_s": 4.08, "max_end_s": 6.70, "rate": "+6%",
     "text": "Both darts fly out trailing hair-thin copper wires."},
    {"id": "s3_50kv_arc", "start_s": 7.00, "max_end_s": 10.62, "rate": "+6%",
     "text": "On contact, a fifty-thousand-volt spike jumps straight through thick clothing."},
    {"id": "s4_1200v_19hz", "start_s": 10.68, "max_end_s": 15.34, "rate": "+6%",
     "text": "Once connected, voltage drops to twelve hundred volts, pulsing nineteen times per second."},
    {"id": "s5_muscle_lock", "start_s": 15.40, "max_end_s": 19.60, "rate": "+6%",
     "text": "Inside, those pulses mimic brain signals, locking every muscle between the darts."},
    {"id": "s6_steady_heart", "start_s": 19.66, "max_end_s": 23.28, "rate": "+6%",
     "text": "Because the current stays ultra-tiny, a healthy heart keeps beating steadily."},
    {"id": "s7_statue_fall", "start_s": 23.36, "max_end_s": 26.68, "rate": "+6%",
     "text": "Frozen solid outside, the body tips straight over like a statue."},
    {"id": "s8_unlock", "start_s": 26.76, "max_end_s": 29.62, "rate": "+6%",
     "text": "Five seconds later, every muscle unlocks completely."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 4, "max_chars": 23, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (45, 165, 315, 495, 836, 1076, 1265, 1595)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def trigger_pull_deg(f: float) -> float:
    """Taser trigger rotation (0 deg rest -> 18 deg pulled @ f=26..66 -> releases at taser_cutoff)."""
    if f <= 26.0: return 0.0
    if f <= 66.0: return 18.0 * smoothstep(26.0, 66.0, f)
    if f <= 1608.0: return 18.0
    return 18.0 * (1.0 - smoothstep(1608.0, 1644.0, f))


def nitrogen_burst_intensity(f: float) -> float:
    """Pressurized N2 cryogenic gas burst from punctured canister & cartridge face (strong @ f=144..174, peak f=165)."""
    if f < 138.0 or f > 214.0: return 0.0
    if f <= 148.0: return smoothstep(138.0, 148.0, f)
    if f <= 172.0: return 1.0 - 0.06 * smoothstep(148.0, 172.0, f)
    return max(0.0, 0.94 * (1.0 - smoothstep(172.0, 214.0, f)))


def dart_poses(f: float) -> dict[str, tuple[float, float, float]]:
    """Twin barbed darts world XYZ: recessed inside closed doors (Y=0.074) -> ballistic flight -> locked to torso."""
    if f <= 144.0:
        return {"upper": (0.0, 0.074, MUZZLE_Z + 0.010),
                "lower": (0.0, 0.074, MUZZLE_Z - 0.010)}
    if f <= 420.0:
        u = clamp((f - 144.0) / 276.0, 0.0, 1.0)
        mid_boost = 0.025 * smoothstep(195.0, 315.0, f) * (1.0 - smoothstep(315.0, 420.0, f))
        s = clamp(0.24 * math.sqrt(u) + 0.76 * u + mid_boost, 0.0, 1.0)
        return {
            "upper": lerp3((0.0, 0.074, MUZZLE_Z + 0.010), DART_UPPER_HIT, s),
            "lower": lerp3((0.0, 0.074, MUZZLE_Z - 0.010), DART_LOWER_HIT, s),
        }
    ox, oy, oz = dummy_pivot_offset(f)
    ang = math.radians(dummy_tip_angle_deg(f))
    ca, sa = math.cos(ang), math.sin(ang)
    out: dict[str, tuple[float, float, float]] = {}
    for k, base in (("upper", DART_UPPER_HIT), ("lower", DART_LOWER_HIT)):
        dy, dz = base[1] - DUMMY_STAND_Y, base[2] - LAB_FLOOR_Z
        ny = DUMMY_STAND_Y + oy + dy * ca + dz * sa
        nz = LAB_FLOOR_Z + oz - dy * sa + dz * ca
        out[k] = (base[0] + ox, ny, nz)
    return out


def wire_sag_m(f: float) -> float:
    """Hair-thin 36-AWG copper wire catenary sag in meters (taut during flight -> slight whip slack after impact)."""
    if f <= 144.0: return 0.0
    if f <= 420.0:
        u = (f - 144.0) / 276.0
        return 0.018 * u + 0.010 * math.sin(u * math.pi * 3.0)
    return 0.036 + 0.010 * math.sin((f - 420.0) * 0.14) * math.exp(-max(0.0, f - 420.0) / 180.0)


def arc_50kv_intensity(f: float) -> float:
    """50,000-volt open-circuit plasma arc bridging thick shirt (f=420..728, peak @ f=476..660)."""
    if f < 420.0 or f > 728.0: return 0.0
    if f <= 476.0: return 0.35 + 0.65 * smoothstep(420.0, 476.0, f)
    if f <= 670.0:
        return 0.84 + 0.16 * abs(math.sin(f * 1.93))
    return max(0.0, 1.0 - smoothstep(670.0, 728.0, f))


def pulse_19hz_wave(f: float) -> float:
    """Normalized [0..1] 1,200V @ 19 Hz electrical pulse train (active f=716..1608; f=836 locked on crest >= 0.94)."""
    if f < 716.0 or f > 1608.0: return 0.0
    t_s = (f - 716.0) / float(FPS)
    env = smoothstep(716.0, 772.0, f) * (1.0 - smoothstep(1596.0, 1608.0, f))
    phase = (t_s * 19.0 + 0.004) % 1.0
    spike = math.exp(-phase * 8.5) if phase < 0.42 else 0.10
    return clamp(env * spike, 0.0, 1.0)


def xray_opacity(f: float) -> float:
    """In-place X-ray cutaway alpha [0..1]: opens f=748..812 for 19Hz neuromuscular beat (0836) -> full thorax (1076/1265) -> seals f=1380..1414."""
    if f < 748.0 or f > 1414.0: return 0.0
    if f <= 812.0: return 0.96 * smoothstep(748.0, 812.0, f)
    if f <= 924.0: return lerp(0.96, 1.0, smoothstep(812.0, 924.0, f))
    if f <= 1380.0: return 1.0
    return 1.0 - smoothstep(1380.0, 1414.0, f)


def nerve_wave_progress(f: float) -> float:
    """Motor-nerve electrical hijack intensity [0..1] between upper & lower probes (f=750..1608)."""
    if f < 750.0 or f > 1608.0: return 0.0
    return smoothstep(750.0, 810.0, f) * (1.0 - smoothstep(1596.0, 1608.0, f))


def muscle_tetany_factor(f: float) -> float:
    """Skeletal muscle rigidity lock [0..1]: ramps on 1,200V/19Hz -> full 1.0 lock @ f=1062 -> unlocks f=1608..1730."""
    if f < 716.0: return 0.0
    if f <= 1062.0: return smoothstep(716.0, 1062.0, f)
    if f <= 1608.0: return 1.0
    return 1.0 - smoothstep(1608.0, 1730.0, f)


def heart_beat_scale(f: float) -> float:
    """Healthy 72 BPM (1.2 Hz) lub-dub ventricular contraction scale [0.99..1.045], synced to heartbeat_lub1=1214."""
    t_s = (f - 1214.0) / float(FPS)
    cycle = (t_s * 1.2) % 1.0
    lub = math.exp(-((cycle - 0.06) / 0.055) ** 2) * 0.048
    dub = math.exp(-((cycle - 0.24) / 0.048) ** 2) * 0.026
    return 0.992 + lub + dub


def dummy_pivot_offset(f: float) -> tuple[float, float, float]:
    """Pure-Python heel-pivot slide & mat lift calibrated so BOTH boots & supine shirt sit flush on MAT_TOP_Z=0.215."""
    u = smoothstep(1510.0, 1566.0, f)
    return (0.0, 0.14 * u, 0.365 * u)


def dummy_tip_angle_deg(f: float) -> float:
    """Comedic stiff-plank statue tip-over backward (+Y) onto blue gym crash mat (0 deg -> 87.0 deg flush + bounce)."""
    if f <= 1486.0: return 0.0
    if f <= 1566.0:
        u = clamp((f - 1486.0) / 80.0, 0.0, 1.0)
        return 87.0 * (0.18 * u + 0.82 * (u ** 2.35))
    t2 = clamp((f - 1566.0) / 54.0, 0.0, 1.0)
    bounce = 3.0 * abs(math.sin(math.pi * 1.8 * t2)) * math.exp(-3.8 * t2)
    return 87.0 - bounce


def dummy_relax_factor(f: float) -> float:
    """Post-cutoff natural limb relaxation [0..1] on the blue gym crash mat (f=1668..1764)."""
    return smoothstep(1668.0, 1764.0, f)


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — strictly -X side (180 deg axis)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Shot 1: Tight ~1.55x macro Taser (f=45) -> unclipped dart launch pursuit (f=165) -> sharp 3/4 actor anticipation (f=315)
    (1.0,    (-0.48,  0.20, 1.366), (-0.004, 0.014, 1.334), 43.0, 4.8, -1.2),
    (114.0,  (-0.47,  0.21, 1.365), (-0.004, 0.018, 1.334), 43.0, 4.8, -1.0),
    (165.0,  (-0.94,  0.39, 1.318), ( 0.000, 0.152, 1.326), 30.0, 4.4, -1.4),
    (215.0,  (-0.84,  0.54, 1.325), ( 0.000, 0.900, 1.315), 32.0, 4.0, -0.8),
    (315.0,  (-0.58,  0.72, 1.345), (-0.015, 2.080, 1.335), 32.0, 4.5, -0.4),
    (420.0,  (-0.62,  1.50, 1.250), ( 0.000, 2.250, 1.210), 44.0, 4.0, -0.3),
    # Shot 2: Exterior 50kV arc (f=495) -> chest X-ray 19Hz neuromuscular firing (f=836) -> deep thorax dissection (f=1076) -> calm SA-node heart (f=1265) -> tighter statue fall (f=1595)
    (421.0,  (-0.64,  1.46, 1.250), ( 0.000, 2.265, 1.185), 44.0, 4.0,  0.5),
    (520.0,  (-0.62,  1.48, 1.245), ( 0.000, 2.265, 1.185), 45.0, 4.0,  0.6),
    (700.0,  (-0.62,  1.56, 1.150), ( 0.005, 2.290, 1.190), 46.0, 4.2, -0.6),
    (836.0,  (-0.68,  1.62, 1.120), ( 0.005, 2.310, 1.205), 42.0, 4.4, -1.5),
    (924.0,  (-0.66,  1.46, 1.225), ( 0.005, 2.335, 1.210), 44.0, 4.4, -0.5),
    (1076.0, (-0.66,  1.46, 1.225), ( 0.005, 2.340, 1.215), 44.0, 4.4, -0.5),
    (1200.0, (-0.11,  1.72, 1.268), ( 0.024, 2.385, 1.266), 62.0, 4.8,  0.0),
    (1355.0, (-0.12,  1.72, 1.268), ( 0.024, 2.385, 1.266), 62.0, 4.8,  0.0),
    (1382.0, (-0.42,  1.86, 1.265), ( 0.015, 2.480, 1.215), 50.0, 4.2,  0.0),
    (1420.0, (-2.38,  2.10, 1.320), ( 0.000, 2.480, 1.160), 36.0, 4.2,  0.2),
    (1500.0, (-1.08,  2.42, 1.660), ( 0.000, 3.080, 0.840), 35.0, 4.2,  0.1),
    (1566.0, (-0.14,  2.76, 1.775), ( 0.005, 3.600, 0.440), 34.4, 4.2, -0.3),
    (1620.0, (-0.13,  2.78, 1.760), ( 0.005, 3.595, 0.440), 34.6, 4.2, -0.4),
    (1710.0, (-0.15,  2.78, 1.780), ( 0.005, 3.590, 0.440), 34.2, 4.4, -0.2),
    (1812.0, (-0.16,  2.76, 1.795), ( 0.005, 3.580, 0.440), 33.8, 4.4,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting clean dart-contact cut at f=420)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = tuple(k for k in _CAM_KNOTS if k[0] <= 420.0) if f <= 420.0 else tuple(k for k in _CAM_KNOTS if k[0] > 420.0)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 5.6)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA (unclipped 0165 taser+darts, dramatic 1595 supine)."""
    if f <= 144.0: return ((-0.035, -0.095, 1.265), (0.035, 0.115, 1.395))
    if f <= 190.0:
        dp = dart_poses(f)
        return ((-0.045, -0.098, dp["lower"][2] - 0.05), (0.045, dp["upper"][1] + 0.03, dp["upper"][2] + 0.05))
    if f <= 420.0:
        dp = dart_poses(f)
        y_mid = dp["upper"][1]
        return ((-0.06, max(0.0, y_mid - 0.18), dp["lower"][2] - 0.04), (0.06, y_mid + 0.08, dp["upper"][2] + 0.04))
    if f <= 924.0: return ((-0.18, 2.22, 1.02), (0.18, 2.46, 1.42))
    if f <= 1179.0: return ((-0.18, 2.24, 1.02), (0.18, 2.48, 1.42))
    if f <= 1379.0: return ((-0.05, 2.31, 1.24), (0.09, 2.44, 1.38))
    _, oy, oz = dummy_pivot_offset(f)
    ang = math.radians(dummy_tip_angle_deg(f))
    ca, sa = math.cos(ang), math.sin(ang)
    # Track torso-to-face + locked arms (z_local = 0.88..1.80) once tipped onto mat
    z0_loc = 0.88 if f >= 1520.0 else 0.05
    y_lo = DUMMY_STAND_Y + oy + z0_loc * sa - 0.08 * ca
    y_hi = DUMMY_STAND_Y + oy + 1.80 * sa + 0.08 * ca
    z_lo = max(MAT_TOP_Z, oz + z0_loc * ca - 0.08 * sa)
    z_hi = max(MAT_TOP_Z + 0.44, oz + 1.80 * ca + 0.16 * sa)
    return ((-0.28, y_lo, z_lo), (0.28, max(y_lo + 0.36, y_hi), z_hi))
