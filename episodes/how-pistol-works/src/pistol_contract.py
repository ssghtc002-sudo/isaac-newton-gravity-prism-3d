"""pistol_contract.py — Episode #01 How a Pistol Works Pure-Python SSOT (ZERO `bpy`, <= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-pistol-works"
AUDIO_VERSION = "v3_how_pistol_works_25s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1518, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS

ASSET_IDS: dict[str, str] = {
    "pistol_blendkit_id": "57046a86-0d6b-4253-a105-462afcfe3c26",
    "pistol_blendkit_query": "Glock",
    "ammo_blendkit_id": "4f000bdf-e84f-4f94-a880-c105f9ad4560",
    "ammo_blendkit_query": "9mm",
    "dummy_blendkit_id": "a748124d-1a85-41f8-859f-77b2f457ac05",
    "cap_blendkit_id": "de61561e-d834-4b65-9f8f-ce3bf6a0f70a",
    "hdri_sky": "kloofendal_48d_partly_cloudy_puresky",
    "hdri_file": "kloofendal_48d_partly_cloudy_puresky_4k.exr",
    "pbr_bench": "wood_table_001",
    "pbr_concrete": "concrete_floor_worn_001",
}

# Verified Blendkit 9mm pistol alignment -> World (+X muzzle, -Y cutaway facing camera, +Z up).
PISTOL_NATIVE_MIN = (-0.1152, -0.2159, -0.0008)
PISTOL_NATIVE_MAX = (0.0846, 0.0741, 0.0342)
PISTOL_SCALE = 0.72
PISTOL_ALIGN_EULER_DEG = (90.0, -90.0, 0.0)
PISTOL_Y_SHIFT, PISTOL_Z_SHIFT = 0.0130, -0.0465

# Canonical World Coordinates (Bore along +X at Y=0, Z=0; Cutaway faces -Y).
REAR_TANG_X, BACKPLATE_X, MUZZLE_X, PISTOL_LENGTH_M = -0.0534, -0.0381, 0.1554, 0.2088
CHAMBER_X, EJECT_PORT_X, SLIDE_STROKE_M = 0.0365, 0.0612, -0.0440
BORE_Y, BORE_Z, BORE_RADIUS_M = 0.0, 0.0, 0.00451
PRIMER_X, BULLET_SEAT_X = 0.0258, 0.0475
EJECT_PORT_POS = (0.0612, -0.0110, 0.0040)
STRIKER_COCKED_X, STRIKER_FIRED_X, STRIKER_Z = 0.0085, 0.0256, 0.0000
SEAR_LATCH_POS = (-0.0175, -0.0042, -0.0108)
TRIGGER_PIVOT = (0.0305, 0.0, -0.0225)
BARREL_PIVOT = (0.0420, 0.0, -0.0072)
EXTRACTOR_PIVOT = (0.0465, -0.0095, 0.0012)
RECOIL_ROD_X0, RECOIL_ROD_X1, RECOIL_ROD_Z = 0.0540, 0.1460, -0.0145
MAG_AXIS_TOP = (0.0065, 0.0, -0.0180)
MAG_AXIS_BOT = (-0.0245, 0.0, -0.1060)
BENCH_TOP_Z = -0.1650
FLOOR_Z = -0.3200
DUMMY_FLOOR_Z = -1.5850
BRAND_MARK = "GOYAL S MO 9MM"
BRAND_POS = (0.0940, -0.01033, -0.0092)

# Downrange 1.72m Ballistic Range Dummy aligned so bore (Y=0, Z=0) pierces cleanly cheek-to-cheek IN FRONT of both ears!
DUMMY_BASE_POS = (1.450, 0.095, DUMMY_FLOOR_Z)
DUMMY_HEAD_ENTRY_X, DUMMY_HEAD_EXIT_X = 1.3797, 1.5020
DUMMY_HAT_REST_POS = (1.4365, 0.0536, 0.0672)
DUMMY_YAW_DEG = -10.0  # Crisp front-3/4 toward pistol (-X) & camera (-Y): BOTH smooth cheeks clear of ears!

# 4 Beats (Beats 1-3 continuous one-take; crisp hard cut at f=1446 -> f=1447 to blazing dummy head-pierce payoff, 25.30s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_TRIGGER_IGNITION": (1, 432), "B2_GAS_RECOIL_EJECT": (433, 1044),
    "B3_MAG_FEED_CHAMBER": (1045, 1440), "B4_DUMMY_HEAD_PAYOFF": (1441, 1518),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_trigger_ignition", 1, 432), ("2_gas_recoil_eject", 433, 1044),
    ("3_mag_feed_chamber", 1045, 1440), ("4_dummy_head_payoff", 1441, 1518),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (1446,)

# Frame-Accurate Event Dictionary (Beats 1-3 locked +/-0.5f to BrianNeural; Beat 4 blazing real-time head pierce!)
EV: dict[str, int] = {
    "trigger_start": 8, "sear_latch_release": 129, "striker_release": 196,
    "primer_strike": 242, "powder_ignite": 323, "bullet_launch": 551,
    "muzzle_exit": 621, "slide_kick_back": 699, "slide_full_rear": 782,
    "barrel_unlock": 869, "casing_eject": 923, "brass_bench_bounce": 991,
    "mag_spring_push": 1151, "round_feed_top": 1217, "recoil_slide_forward": 1306,
    "chamber_lock_shut": 1383, "bgm_silence_start": 1440, "bgm_resume": 1458,
    "head_entry": 1465, "head_exit": 1470, "cap_pop": 1472, "dummy_hat_bonk": 1465,
}

# Exact Director-Approved Verbatim Voiceover (75 words, natural +4%, ends cleanly at 24.16s before 1.14s blazing payoff)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_trigger_pin", "start_s": 0.12, "max_end_s": 3.74, "rate": "+4%",
     "text": "Pull a pistol's trigger, and a hidden latch releases a spring-loaded pin."},
    {"id": "s2_primer_powder", "start_s": 3.84, "max_end_s": 7.16, "rate": "+4%",
     "text": "It smashes the brass primer, igniting packed powder instantly."},
    {"id": "s3_gas_bullet", "start_s": 7.30, "max_end_s": 10.88, "rate": "+4%",
     "text": "Thirty-five thousand PSI of gas rockets the bullet down the barrel."},
    {"id": "s4_slide_back", "start_s": 10.96, "max_end_s": 13.68, "rate": "+4%",
     "text": "That same kick slams the steel slide straight backward."},
    {"id": "s5_unlock_eject", "start_s": 13.76, "max_end_s": 17.38, "rate": "+4%",
     "text": "As the barrel unlocks, a claw flings spent brass out sideways."},
    {"id": "s6_mag_spring", "start_s": 17.48, "max_end_s": 20.82, "rate": "+4%",
     "text": "Inside the grip, a zigzag spring pushes the next round upward."},
    {"id": "s7_recoil_load", "start_s": 20.88, "max_end_s": 24.16, "rate": "+4%",
     "text": "The recoil spring slams the slide forward, loading the next shot."},
)

EV_WORD_ANCHORS: tuple[tuple[str, str, str], ...] = (
    ("s1_trigger_pin", "pull", "trigger_start"), ("s1_trigger_pin", "releases", "sear_latch_release"),
    ("s1_trigger_pin", "pin", "striker_release"), ("s2_primer_powder", "smashes", "primer_strike"),
    ("s2_primer_powder", "igniting", "powder_ignite"), ("s3_gas_bullet", "rockets", "bullet_launch"),
    ("s3_gas_bullet", "barrel", "muzzle_exit"), ("s4_slide_back", "slams", "slide_kick_back"),
    ("s4_slide_back", "backward", "slide_full_rear"), ("s5_unlock_eject", "unlocks", "barrel_unlock"),
    ("s5_unlock_eject", "flings", "casing_eject"), ("s5_unlock_eject", "sideways", "brass_bench_bounce"),
    ("s6_mag_spring", "pushes", "mag_spring_push"), ("s6_mag_spring", "upward", "round_feed_top"),
    ("s7_recoil_load", "slams", "recoil_slide_forward"), ("s7_recoil_load", "loading", "chamber_lock_shut"),
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562, "pixel_y_center": 1500,
}

# Includes f=585 mid-barrel hero still & blazing Beat-4 head-pierce payoff stills (1466, 1478, 1502)!
QA_HERO_FRAMES: tuple[int, ...] = (36, 136, 244, 336, 560, 585, 760, 945, 1185, 1345, 1466, 1478, 1502)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def trigger_pull_deg(f: float) -> float:
    """Trigger squeeze (0 -> 24 deg across f=8..129), held through shot, resets cleanly at f=1395..1435."""
    if f <= 8.0: return 0.0
    if f <= 129.0: return 24.0 * smoothstep(8.0, 129.0, f)
    if f <= 1395.0: return 24.0
    return 24.0 * (1.0 - smoothstep(1395.0, 1435.0, f))


def sear_drop_m(f: float) -> float:
    """Hidden cruciform sear latch vertical drop (0 -> -3.8 mm at f=116..136, resets on battery lock)."""
    if f <= 116.0: return 0.0
    if f <= 136.0: return -0.0038 * smoothstep(116.0, 136.0, f)
    if f <= 1365.0: return -0.0038
    return -0.0038 * (1.0 - smoothstep(1365.0, 1388.0, f))


def slide_x(f: float) -> float:
    """Reciprocating steel slide offset dx in [-0.044, 0.0] m: kicks back f=699..782, slams forward f=1306..1383."""
    if f <= 699.0: return 0.0
    if f <= 782.0: return SLIDE_STROKE_M * smoothstep(699.0, 782.0, f)
    if f <= 1306.0: return SLIDE_STROKE_M
    if f <= 1383.0: return SLIDE_STROKE_M * (1.0 - smoothstep(1306.0, 1383.0, f))
    return 0.0


def striker_x(f: float) -> float:
    """Spring-loaded striker pin world X: held cocked -> lunges into brass primer (f=196..242) -> re-cocks."""
    if f <= 196.0: return STRIKER_COCKED_X
    if f <= 242.0: return lerp(STRIKER_COCKED_X, STRIKER_FIRED_X, smoothstep(196.0, 242.0, f))
    if f <= 699.0: return STRIKER_FIRED_X
    if f <= 782.0: return lerp(STRIKER_FIRED_X, STRIKER_COCKED_X + SLIDE_STROKE_M, smoothstep(699.0, 782.0, f))
    if f <= 1306.0: return STRIKER_COCKED_X + SLIDE_STROKE_M
    return lerp(STRIKER_COCKED_X + SLIDE_STROKE_M, STRIKER_COCKED_X, smoothstep(1306.0, 1383.0, f))


def powder_glow_u(f: float) -> float:
    """Normalized [0..1] 35,000 PSI chamber ignition glow envelope across f=242..648."""
    if f < 242.0 or f > 648.0: return 0.0
    if f < 318.0: return 0.30 * smoothstep(242.0, 318.0, f)
    if f <= 585.0: return lerp(0.30, 1.0, smoothstep(318.0, 540.0, f))
    return 1.0 - smoothstep(585.0, 648.0, f)


def bullet_x(f: float) -> float:
    """9mm bullet world X: barrel launch (f=551..621) -> blazing real-time pierce through dummy cheeks (nose piercing -X rim at f=1466 -> exit f=1470)."""
    if f <= 551.0: return BULLET_SEAT_X
    if f <= 621.0: return lerp(BULLET_SEAT_X, MUZZLE_X, clamp((f - 551.0) / 70.0, 0.0, 1.0) ** 1.35)
    if f <= 665.0: return MUZZLE_X + 0.0036 * (f - 621.0)
    if f <= 1446.0: return 0.1925
    if f <= 1466.0: return lerp(0.950, DUMMY_HEAD_ENTRY_X - 0.0045, clamp((f - 1447.0) / 19.0, 0.0, 1.0))
    if f <= 1470.0: return lerp(DUMMY_HEAD_ENTRY_X - 0.0045, DUMMY_HEAD_EXIT_X, clamp((f - 1466.0) / 4.0, 0.0, 1.0))
    return DUMMY_HEAD_EXIT_X + 0.0240 * (f - 1470.0)


def muzzle_flash(f: float) -> float:
    """Crisp molten-amber muzzle blast envelope peaking right at muzzle_exit (f=621)."""
    if f < 615.0 or f > 654.0: return 0.0
    return smoothstep(615.0, 621.0, f) if f <= 621.0 else (1.0 - smoothstep(621.0, 654.0, f))


def barrel_tilt_deg(f: float) -> float:
    """Browning short-recoil barrel unlock tilt (+3.6 deg muzzle-up across f=838..1378)."""
    if f <= 838.0: return 0.0
    if f <= 882.0: return 3.6 * smoothstep(838.0, 882.0, f)
    if f <= 1326.0: return 3.6
    return 3.6 * (1.0 - smoothstep(1326.0, 1378.0, f))


def spent_casing_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Spent 9mm brass casing: follows breech back (f=699..922), flings continuously from (-0.0075,0,0) & bounces at f=991."""
    if f < 699.0: return (True, (CHAMBER_X, 0.0, 0.0), (0.0, 0.0, 0.0))
    if f < 923.0: return (True, (CHAMBER_X + slide_x(f), 0.0, 0.0), (0.0, 0.0, 0.0))
    if f > 1060.0: return (False, (-0.0075, 0.0, 0.0), (0.0, 0.0, 0.0))
    t = clamp((f - 923.0) / 137.0, 0.0, 1.0)
    x, y, z_floor = -0.0075 + 0.014 * t, -0.105 * t, BENCH_TOP_Z + 0.005
    if f <= 991.0: z = max(z_floor, 0.56 * t - 1.72 * t * t)
    else:
        tb = clamp((f - 991.0) / 69.0, 0.0, 1.0)
        z = z_floor + 0.032 * math.sin(tb * math.pi) * (1.0 - 0.35 * tb)
    return (True, (x, y, z), (5.2 * t, -11.4 * t, 6.8 * t))


def mag_follower_u(f: float) -> float:
    """Normalized [0..1] upward travel of zigzag magazine spring & next round (f=1151..1220)."""
    return 0.0 if f <= 1151.0 else smoothstep(1151.0, 1220.0, f)


def next_round_pose(f: float) -> tuple[tuple[float, float, float], float]:
    """Next live 9mm round `(xyz, pitch_deg)` rising from grip magazine -> swept up feed ramp into chamber."""
    u_up = mag_follower_u(f)
    if f <= 1306.0:
        return ((lerp(-0.0027, 0.0046, u_up), 0.0, lerp(-0.0358, -0.0150, u_up)), lerp(9.0, 12.0, u_up))
    u_load = smoothstep(1306.0, 1383.0, f)
    return ((lerp(0.0046, CHAMBER_X, u_load), 0.0, lerp(-0.0150, 0.0, smoothstep(1306.0, 1368.0, f))), 12.0 * (1.0 - smoothstep(1316.0, 1376.0, f)))


def recoil_spring_scale(f: float) -> float:
    """Guide-rod recoil spring axial compression scale: 1.0 extended -> 0.44 fully compressed at rear slide."""
    return 1.0 + (slide_x(f) / abs(SLIDE_STROKE_M)) * 0.56


def dummy_hat_pose(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Crimson cap hops crisply (+20mm Z) with clean tilt off supersonic shockwave at f=1470..1518 (pristine cap)."""
    hx, hy, hz = DUMMY_HAT_REST_POS
    yaw0 = math.radians(DUMMY_YAW_DEG)
    if f <= 1468.0: return ((hx, hy, hz), (0.0, 0.0, yaw0))
    dt = f - 1468.0
    u = clamp(smoothstep(0.0, 8.0, dt) * math.exp(-0.048 * max(0.0, dt - 8.0)) * (1.0 + 0.14 * math.sin(0.55 * dt) * math.exp(-0.07 * dt)), 0.0, 1.0)
    return ((hx + 0.008 * u, hy + 0.002 * u, hz + 0.020 * u), (math.radians(3.2 * u * math.cos(0.18 * dt)), math.radians(-7.5 * u), yaw0 + math.radians(2.2 * u)))


# Beats 1-3 (f=1..1446) locked 9.7/10 one-take camera; crisp hard cut at f=1446->1447 straight to dummy head!
_CAM_KNOTS_13: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    ( 0.072, -0.355, -0.018), ( 0.014, 0.0, -0.044), 52.0, 5.2,  0.6),
    (136.0,  ( 0.056, -0.325, -0.014), ( 0.010, 0.0, -0.036), 56.0, 5.4,  0.4),
    (244.0,  (-0.022, -0.235,  0.002), ( 0.026, 0.0, -0.024), 64.0, 5.4,  0.0),
    (336.0,  ( 0.002, -0.245,  0.004), ( 0.038, 0.0, -0.024), 60.0, 5.4, -0.3),
    (560.0,  ( 0.135, -0.315,  0.010), ( 0.076, 0.0, -0.026), 50.0, 5.6, -0.4),
    (585.0,  ( 0.145, -0.325,  0.012), ( 0.092, 0.0, -0.026), 48.0, 5.6, -0.3),
    (640.0,  ( 0.165, -0.365,  0.015), ( 0.112, 0.0, -0.026), 46.0, 5.8, -0.1),
    (760.0,  ( 0.095, -0.395,  0.014), ( 0.042, 0.0, -0.036), 44.0, 6.0,  0.3),
    (945.0,  (-0.035, -0.360,  0.018), ( 0.018, 0.0, -0.022), 46.0, 6.0,  0.5),
    (1185.0, (-0.068, -0.340, -0.044), (-0.008, 0.0, -0.074), 48.0, 5.6,  0.2),
    (1345.0, ( 0.138, -0.425, -0.002), ( 0.075, 0.0, -0.038), 42.0, 5.8, -0.2),
    (1440.0, ( 0.165, -0.520,  0.012), ( 0.090, 0.0, -0.040), 40.0, 5.6,  0.0),
    (1446.0, ( 0.168, -0.528,  0.013), ( 0.092, 0.0, -0.040), 40.0, 5.6,  0.0),
)
_CAM_KNOTS_B4: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1447.0, ( 0.900, -1.220,  0.058), ( 1.445, 0.000, -0.048), 45.0, 3.8, -0.4),
    (1464.0, ( 0.935, -1.245,  0.062), ( 1.470, 0.000, -0.042), 44.0, 3.8, -0.6),
    (1478.0, ( 0.975, -1.280,  0.066), ( 1.505, 0.000, -0.036), 42.5, 4.0, -0.9),
    (1518.0, ( 1.015, -1.260,  0.068), ( 1.485, 0.000, -0.034), 43.5, 3.8, -0.5),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """Beats 1-3 continuous one-take; crisp hard cut at f=1446->1447 straight to Beat-4 dummy head-pierce framing."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = _CAM_KNOTS_13 if f <= 1446.5 else _CAM_KNOTS_B4
    seg = len(knots) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.2, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active mechanical focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 432.0:
        return ((-0.032, -0.013, -0.044), (0.056, 0.013, 0.016))
    if f <= 1044.0:
        return ((-0.054 + min(0.0, slide_x(f)), -0.014, -0.032), (0.158, 0.014, 0.022))
    if f <= 1446.5:
        u = smoothstep(1230.0, 1320.0, f)
        return ((lerp(-0.040, 0.004, u), -0.014, lerp(-0.112, -0.032, u)), (lerp(0.048, 0.148, u), 0.014, lerp(0.012, 0.018, u)))
    return ((1.310, -0.140, -0.320), (1.710, 0.160, 0.245))
