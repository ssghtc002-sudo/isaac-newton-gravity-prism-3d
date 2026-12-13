"""arrestor_contract.py — Episode #17 `how-fighter-jet-lands-ship` Pure-Python SSOT (ZERO `bpy`, <= 315 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-fighter-jet-lands-ship"
AUDIO_VERSION = "v1_fighter_jet_lands_ship_34s"
FPS = 60
TOTAL_FRAMES = 2040
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloppenheim_06_puresky",
    "hdri_machinery": "studio_small_09",
    "pbr_forged_steel": "Metal027",
    "pbr_cast_iron": "Metal048A",
    "pbr_airframe_metal": "Metal049A",
    "pbr_chrome_oleo": "Metal009",
    "pbr_machinery_paint": "metal_plate_02",
    "pbr_cutaway_steel": "metal_plate_02",
    "pbr_deck_nonskid": "asphalt_pit_lane",
    "pbr_hull_paint": "blue_metal_plate",
    "pbr_cable_steel": "Rope001",
}

# Canonical World Coordinates (Carrier flight deck Z=0 along +X; Mk 7 room directly beneath Wire #3 at Z=-4.2m)
DECK_Z, OCEAN_Z, STERN_LIP_X = 0.0, -18.5, -32.0
WIRE_X: tuple[float, float, float, float] = (0.0, 12.2, 24.4, 36.6)  # 40-ft (12.19m) Nimitz spacing
WIRE_Z, WIRE_HALF_SPAN_Y, WIRE3_X = 0.045, 13.2, 24.4
RUNOUT_320FT_M = 97.54  # Exact 320 ft arresting runout
STOP_HOOK_X = WIRE3_X + RUNOUT_320FT_M  # 121.94 m
HOOK_OFFSET_X = -7.65  # Forged alloy-steel tailhook shoe tip behind jet CoM

# Below-Deck Mk 7 Mod 3 Arresting Machinery Room (18:1 sheave reaving directly under Wire #3)
MK7_Z, MK7_FLOOR_Z, MK7_CEIL_Z = -4.20, -6.20, -2.10
MK7_CYL_X0, MK7_CYL_X1, MK7_CYL_OD_M = 17.50, 25.00, 0.88
MK7_ANCHOR_SHEAVE_X = 25.45
MK7_CROSSHEAD_START_X, MK7_STROKE_M = 31.80, 5.49  # 18.0 ft stroke (18:1 ratio for 320 ft runout)
MK7_PISTON_START_X = 24.30
MK7_SHEAVE_RADIUS_M = 0.42
BRAND_MARK, BRAND_LOCAL_OFFSET = "GOYAL S MO HOOK-3", (1.06, -0.062, 0.045)

# 4 Cinematic Beats (60 fps, 2040 frames = 34.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_DECK_SLAM": (1, 480),
    "B2_FULL_THROTTLE_BOLTER": (481, 1188),
    "B3_WIRE3_SNAG_MK7_DIVE": (1189, 1728),
    "B4_320FT_DEAD_STOP": (1729, 2040),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_stern_approach_deck_slam", 1, 480),
    ("2_full_throttle_bolter_aim", 481, 1188),
    ("3_wire3_snag_spark_shower", 1189, 1440),
    ("4_xray_deck_mk7_hydraulic", 1441, 1728),
    ("5_deck_320ft_dead_stop", 1729, 2040),
)

# Crisp cuts at Wire #3 snag (1188->1189) and deck return to port-side payoff (1728->1729); 1189..1728 is ONE continuous dive!
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (1188, 1728)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice & Foley — LOCKED)
EV: dict[str, int] = {
    "jet_approach_start": 1, "tire_touchdown_slam": 196, "strut_compress_peak": 339, "hook_deck_scrape": 432,
    "throttle_slam_fwd": 546, "afterburner_surge": 616, "bolter_tension_surge": 870,
    "wire1_pass": 1053, "wire2_pass": 1122,
    "bgm_silence_start": 1170, "bgm_resume": 1188,
    "wire3_snag": 1188, "spark_shower_burst": 1285, "cable_payout_peak": 1389,
    "below_deck_dive": 1441, "sheave_spin_whir": 1446, "hydraulic_piston_groan": 1567,
    "deck_return_cut": 1729, "jet_dead_stop": 1836, "nose_dip_settle": 1878, "engines_to_idle": 1920,
}

# Exact Director-Approved Verbatim Voiceover (97 words, en-US-BrianNeural @ +4%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_approach_slam", "start_s": 0.08, "max_end_s": 4.50, "rate": "+4%",
     "text": "Screaming down at 150 miles per hour, a fighter slams onto a ship."},
    {"id": "s2_tire_crush", "start_s": 4.60, "max_end_s": 7.95, "rate": "+4%",
     "text": "Heavy landing tires crush straight down onto the steel flight deck."},
    {"id": "s3_full_throttle", "start_s": 8.05, "max_end_s": 11.95, "rate": "+4%",
     "text": "Instantly, the pilot jams both throttles to full power instead of idle."},
    {"id": "s4_bolter_escape", "start_s": 12.06, "max_end_s": 15.92, "rate": "+4%",
     "text": "If the tailhook misses every cable, the jet can rocket right back skyward."},
    {"id": "s5_wire1_risk", "start_s": 16.02, "max_end_s": 19.48, "rate": "+4%",
     "text": "Pilots aim past the risky first wire right at the stern edge."},
    {"id": "s6_wire3_snag", "start_s": 19.84, "max_end_s": 23.85, "rate": "+4%",
     "text": "Instead, the forged steel hook snags Wire Three in a shower of sparks."},
    {"id": "s7_pulley_hydraulic", "start_s": 24.08, "max_end_s": 28.62, "rate": "+4%",
     "text": "Spinning pulleys below deck yank massive pistons inside hydraulic brake cylinders."},
    {"id": "s8_halt_320ft", "start_s": 28.88, "max_end_s": 32.80, "rate": "+4%",
     "text": "In two seconds, they halt the roaring jet in just 320 feet."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (120, 336, 624, 1038, 1212, 1320, 1584, 1872)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def deck_xray_factor(f: float) -> float:
    """Smooth carrier flight-deck cutaway open [0..1] for Mk 7 bay (0=solid deck, 1=open cutaway, sealed at f>=1729)."""
    if f <= 1405.0 or f >= 1729.0:
        return 0.0
    if f < 1448.0:
        return smoothstep(1405.0, 1448.0, f)
    return 1.0


def strut_compression(f: float) -> float:
    """Normalized [0..1] main landing gear oleo strut crush on 150 mph no-flare touchdown (peaks f=339)."""
    if f < 196.0: return 0.0
    if f <= 339.0:
        u = clamp((f - 196.0) / 143.0, 0.0, 1.0)
        return 1.0 - (1.0 - u) ** 2.6
    if f <= 460.0:
        u = clamp((f - 339.0) / 121.0, 0.0, 1.0)
        return lerp(1.0, 0.52, smoothstep(0.0, 1.0, u))
    return 0.52 + 0.14 * smoothstep(1188.0, 1320.0, f) - 0.18 * smoothstep(1878.0, 1980.0, f)


def throttle_level(f: float) -> float:
    """Dual cockpit throttle lever position [0..1]: approach 0.42 -> slammed to 1.00 MIL/AB @ f=546..582 -> idle @ f=1920."""
    if f < 546.0: return 0.42
    if f <= 582.0: return lerp(0.42, 1.00, smoothstep(546.0, 582.0, f))
    if f <= 1920.0: return 1.00
    return lerp(1.00, 0.12, smoothstep(1920.0, 1995.0, f))


def afterburner_intensity(f: float) -> float:
    """Twin F414 afterburner shock-diamond emission intensity [0..1] (erupts f=616, spools down 1729..1890)."""
    if f < 596.0: return 0.08 * smoothstep(1.0, 196.0, f)
    if f <= 638.0: return lerp(0.08, 1.00, smoothstep(596.0, 638.0, f))
    if f <= 1728.0: return 0.94 + 0.06 * math.sin(f * 0.45)
    if f <= 1850.0: return lerp(0.94, 0.05, smoothstep(1729.0, 1850.0, f))
    if f <= 1890.0: return lerp(0.05, 0.0, smoothstep(1850.0, 1890.0, f))
    return 0.0


def nose_dip_deg(f: float) -> float:
    """Jet fuselage pitch (deg): +8.1 deg approach AoA -> levels on deck -> sharp -3.8 deg nose dip on 320-ft halt."""
    if f <= 196.0: return 8.1
    if f <= 360.0: return lerp(8.1, 1.4, smoothstep(196.0, 360.0, f))
    if f <= 1188.0: return lerp(1.4, 0.6, smoothstep(360.0, 1188.0, f))
    if f <= 1836.0: return lerp(0.6, -2.2, smoothstep(1188.0, 1836.0, f))
    if f <= 1878.0: return lerp(-2.2, -3.8, smoothstep(1836.0, 1878.0, f))
    if f <= 1968.0: return lerp(-3.8, 0.0, smoothstep(1878.0, 1968.0, f))
    return 0.0


def wire3_snag_progress(f: float) -> float:
    """Normalized [0..1] Wire #3 runout: sharp >=4.5m V-bow (1320) -> X-ray slow-mo (1410..1705, ~0.22 @ 1584) -> 320-ft halt (1836)."""
    if f <= 1188.0: return 0.0
    if f >= 1836.0: return 1.0
    if f <= 1410.0:
        u = (f - 1188.0) / 222.0
        return 0.115 * (0.36 * u + 0.64 * (u ** 1.65))  # f=1320 -> 0.051 (5.00m V-bow!)
    if f <= 1705.0:
        u = (f - 1410.0) / 295.0
        return lerp(0.115, 0.285, 0.52 * u + 0.48 * smoothstep(0.0, 1.0, u))
    u = (f - 1705.0) / 131.0
    return lerp(0.285, 1.000, smoothstep(0.0, 1.0, u))


def cable_payout_m(f: float) -> float:
    """Total Wire #3 arresting runout along deck in meters (0.0 -> 97.54 m = 320.0 ft)."""
    return RUNOUT_320FT_M * wire3_snag_progress(f)


def jet_pose(f: float) -> dict[str, Any]:
    """Deterministic F/A-18E world pose `(x, y, z, pitch_deg)` across approach, slam, bolter surge, Wire #3 snag & 320-ft halt."""
    if f <= 196.0:
        u = clamp((f - 1.0) / 195.0, 0.0, 1.0)
        x = lerp(-36.0, -4.0, u)
        z = lerp(5.40, 1.72, u)
    elif f <= 480.0:
        u = clamp((f - 196.0) / 284.0, 0.0, 1.0)
        x = lerp(-4.0, 3.80, u)
        z = 1.72 - 0.36 * strut_compression(f)
    elif f <= 1188.0:
        if f <= 1053.0:
            x = lerp(3.80, -HOOK_OFFSET_X + WIRE_X[0], smoothstep(480.0, 1053.0, f))
        elif f <= 1122.0:
            x = lerp(-HOOK_OFFSET_X + WIRE_X[0], -HOOK_OFFSET_X + WIRE_X[1], (f - 1053.0) / 69.0)
        else:
            x = lerp(-HOOK_OFFSET_X + WIRE_X[1], -HOOK_OFFSET_X + WIRE_X[2], (f - 1122.0) / 66.0)
        z = 1.72 - 0.36 * strut_compression(f)
    else:
        p = wire3_snag_progress(f)
        x = (-HOOK_OFFSET_X + WIRE3_X) + RUNOUT_320FT_M * p
        recoil_bounce = -0.09 * math.sin(math.pi * clamp((f - 1836.0) / 72.0, 0.0, 1.0)) if 1836.0 <= f <= 1908.0 else 0.0
        z = 1.72 - 0.36 * strut_compression(f) + recoil_bounce
    return {"x": x, "y": 0.0, "z": z, "pitch_deg": nose_dip_deg(f)}


def tailhook_world_tip(f: float) -> tuple[float, float, float]:
    """World (x, y, z) of forged alloy-steel tailhook shoe tip (`GOYAL S MO HOOK-3`): lowered on approach, scraping at f=1038."""
    jp = jet_pose(f)
    aft_ext = -0.38 * (1.0 - smoothstep(155.0, 204.0, f)) if f < 204.0 else 0.0
    x_tip = jp["x"] + HOOK_OFFSET_X + aft_ext
    if f <= 204.0:
        # Full carrier landing config: hook hangs steeply below main wheels on final approach (clearly visible in f=0120!)
        z_tip = max(0.08, jp["z"] - 2.62)
    elif f <= 432.0:
        z_tip = lerp(0.08, 0.032, smoothstep(204.0, 432.0, f))
    elif f < 1188.0:
        # Tight skip right over Wire #1 (f=1044..1064) so hook scrapes deck with crisp sparks at f=1038!
        skip_w1 = 0.20 * smoothstep(1044.0, 1052.0, f) * (1.0 - smoothstep(1056.0, 1066.0, f))
        z_tip = 0.030 + 0.006 * abs(math.sin(f * 0.85)) + skip_w1
    else:
        z_tip = WIRE_Z
    return (x_tip, 0.0, z_tip)


def mk7_crosshead_x(f: float) -> float:
    """Below-deck Mk 7 moving 9-sheave crosshead X: 31.80 m -> 26.31 m (-5.49 m = 18:1 ratio)."""
    return MK7_CROSSHEAD_START_X - MK7_STROKE_M * wire3_snag_progress(f)


def mk7_piston_x(f: float) -> float:
    """Massive chrome piston head X inside cutaway Mk 7 hydraulic brake cylinder (24.30 m -> 18.81 m)."""
    return MK7_PISTON_START_X - MK7_STROKE_M * wire3_snag_progress(f)


def sheave_rotation_rad(f: float) -> float:
    """Cumulative rotation (rad) of below-deck 18:1 sheave pulleys driven by cable payout."""
    return cable_payout_m(f) / MK7_SHEAVE_RADIUS_M


def hydraulic_pressure_psi(f: float) -> float:
    """Mk 7 hydraulic brake cylinder pressure (0 -> 4,200 PSI peak during mid-runout arrest)."""
    if f <= 1188.0 or f >= 1920.0:
        return 0.0
    if f <= 1836.0:
        u = (f - 1188.0) / 648.0
        return 4200.0 * max(0.0, math.sin(math.pi * clamp(u, 0.0, 1.0))) ** 0.72
    return 650.0 * math.exp(-(f - 1836.0) / 28.0)


def spark_intensity(f: float) -> float:
    """Incandescent forged-steel spark intensity [0..1]: deck scrape (432..1187) -> massive Wire #3 burst (1188..1440)."""
    if f < 432.0 or f > 1836.0: return 0.0
    if f < 1188.0: return 0.42 * smoothstep(432.0, 480.0, f)
    if f <= 1440.0: return lerp(1.00, 0.58, smoothstep(1188.0, 1440.0, f))
    return 0.45 * (1.0 - smoothstep(1440.0, 1836.0, f))


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Shot 1: Grounded Front-3/4 Stern Approach (37mm) & Elevated Inboard Tire/Hook Slam (1..480)
    (1.0,    ( -8.5, -10.4,  4.25), (-34.5, 0.0,  4.65), 37.0, 4.8, -1.2),
    (120.0,  ( 11.2, -10.4,  4.25), (-14.8, 0.0,  2.45), 37.5, 4.8, -1.0),
    (204.0,  (  4.2, -10.4,  1.62), ( -4.2, 0.0,  0.90), 27.0, 4.4, -0.5),
    (336.0,  ( -1.0,  -9.9,  1.52), ( -4.2, 0.0,  0.78), 27.5, 4.4,  0.4),
    (480.0,  (  0.6, -10.4,  1.45), ( -3.0, 0.0,  0.82), 27.5, 4.3,  0.5),
    # Shot 2: Full Throttle Bolter Surge & Deck-Scrape Past Wire #1 (481..1188)
    (612.0,  (  1.8, -15.0,  1.20), ( -1.8, 0.0,  1.15), 27.5, 4.2,  1.4),
    (870.0,  (  4.5, -14.0,  1.10), (  2.2, 0.0,  1.05), 28.5, 4.1,  1.0),
    (1038.0, (  3.6, -11.2,  0.96), (  0.4, 0.0,  0.85), 30.0, 4.0, -0.8),
    (1188.0, ( 22.8, -11.2,  0.96), ( 24.4, 0.0,  0.85), 30.0, 4.0, -1.4),
    # Shot 3->4 CONTINUOUS TAKE (1189..1728): Wire #3 Macro -> 35deg High Rear-3/4 V-Bow -> Open X-Ray Mk 7 Bay
    (1189.0, ( 27.8,  -4.85, 1.06), ( 24.9, 0.0,  0.34), 34.5, 4.2, -0.8),
    (1218.0, ( 28.4,  -4.85, 1.08), ( 25.4, 0.0,  0.34), 34.5, 4.2, -0.8),
    (1320.0, ( -1.5,  -6.60, 20.4), ( 28.5, 0.0,  0.45), 19.6, 5.6, -0.3),
    (1410.0, ( -1.0,  -6.40, 20.6), ( 30.8, 0.0,  0.45), 19.2, 5.6, -0.2),
    (1465.0, ( 10.2,  -4.90, 8.55), ( 26.2, 0.0, -3.85), 24.8, 5.8,  0.4),
    (1584.0, (  9.5,  -4.60, 8.60), ( 26.0, 0.0, -3.90), 24.5, 5.8,  0.2),
    (1728.0, (  8.6,  -4.45, 8.68), ( 26.4, 0.0, -3.80), 24.2, 5.8,  0.0),
    # Shot 5 PORT-SIDE PAYOFF (1729..2040): Deck-edge view looking STARBOARD (-Y) across stopped jet & full CVN-68 mast!
    (1729.0, (107.8,  14.3,  2.68), (129.1, -0.6, 3.30), 26.0, 3.6, -0.4),
    (1872.0, (108.0,  14.2,  2.64), (129.2, -0.6, 3.26), 26.2, 3.6, -0.2),
    (2040.0, (108.3,  14.1,  2.60), (129.4, -0.6, 3.22), 26.5, 3.5,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom; crisp cuts at 1188 & 1728, continuous 1189..1728)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 1188.0:
        knots = tuple(k for k in _CAM_KNOTS if k[0] <= 1188.0)
    elif f <= 1728.0:
        knots = tuple(k for k in _CAM_KNOTS if 1189.0 <= k[0] <= 1728.0)
    else:
        knots = tuple(k for k in _CAM_KNOTS if k[0] >= 1729.0)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.6, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero mechanical focus AABB per beat for hard 8-corner 9:16 framing QA."""
    if f <= 1188.0:
        jp = jet_pose(f)
        hx = tailhook_world_tip(f)[0]
        u12, u23, u34 = smoothstep(196.0, 275.0, f), smoothstep(465.0, 560.0, f), smoothstep(820.0, 960.0, f)
        b1 = ((jp["x"] - 6.8, -2.40, max(0.0, jp["z"] - 1.55)), (jp["x"] + 8.6, 2.40, jp["z"] + 1.35))
        b2 = ((jp["x"] - 7.4, -1.65, 0.0), (jp["x"] - 0.85, 1.65, jp["z"] + 0.30))
        b3 = ((jp["x"] - 9.8, -1.35, 0.0), (jp["x"] - 3.6, 1.35, jp["z"] + 0.95))
        b4 = ((hx - 1.1, -1.05, 0.0), (hx + 3.1, 1.05, 1.75))
        p0 = lerp3(lerp3(lerp3(b1[0], b2[0], u12), b3[0], u23), b4[0], u34)
        p1 = lerp3(lerp3(lerp3(b1[1], b2[1], u12), b3[1], u23), b4[1], u34)
        return (p0, p1)
    hx = tailhook_world_tip(f)[0]
    jp = jet_pose(f)
    b_snag = ((hx - 0.55, -0.45, 0.0), (hx + 1.55, 0.45, 0.85))
    b_vbow = ((WIRE3_X - 0.2, -13.2, 0.0), (max(WIRE3_X + 4.5, hx + 1.2), 13.2, 1.60))
    b_xray = ((19.2, -1.35, MK7_Z - 0.50), (31.2, 1.35, -1.60))
    b_stop = ((jp["x"] - 8.6, -2.10, 0.0), (jp["x"] + 8.8, 2.10, jp["z"] + 2.00))
    if f <= 1228.0:
        return b_snag
    if f <= 1410.0:
        u = smoothstep(1228.0, 1300.0, f)
        return (lerp3(b_snag[0], b_vbow[0], u), lerp3(b_snag[1], b_vbow[1], u))
    if f < 1465.0:
        u = smoothstep(1410.0, 1465.0, f)
        return (lerp3(b_vbow[0], b_xray[0], u), lerp3(b_vbow[1], b_xray[1], u))
    if f <= 1728.0:
        return b_xray
    return b_stop


