"""parachute_contract.py — Episode S2-26 `how-parachute-opens-works` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-parachute-opens-works"
AUDIO_VERSION = "v2_parachute_20x_bodyweight_29s"
FPS = 60
TOTAL_FRAMES = 1740
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_ripstop_nylon": "fabric_pattern_07",
    "pbr_harness_webbing": "fabric_pattern_05",
    "pbr_grommet_steel": "Metal038",
    "pbr_farmland_ground": "aerial_grass_rock",
    "pbr_asphalt": "asphalt_pit_lane",
    "pbr_corrugated_metal": "metal_plate_02",
}

# Canonical World Coordinates (Mode C High-Altitude Blue Sky Drop Zone; Skydiver-Relative Frame, Camera on -Y looking +Y)
SKYDIVER_POS: tuple[float, float, float] = (0.0, 0.0, 0.0)
PACK_POS: tuple[float, float, float] = (0.0, 0.0, 0.210)
RIPCORD_POS: tuple[float, float, float] = (-0.18, -0.22, 0.05)
CURVED_PIN_POS: tuple[float, float, float] = (0.02, -0.02, 0.268)
RISER_TOP_Z = 0.62
LINE_LENGTH_M = 3.80
CANOPY_BASE_Z = 4.35
CANOPY_SPAN_M = 7.40       # 9-cell rectangular ram-air main canopy wingspan
CANOPY_CHORD_M = 2.65      # Ram-air airfoil chord
CANOPY_CELLS = 9
PILOT_CHUTE_DIAM_M = 0.74  # 29-inch ventilated-mesh spring pilot chute
SLIDER_DIMS_M: tuple[float, float, float] = (0.68, 0.52, 0.012)  # Rectangular ripstop cloth slider w/ 4 stainless grommets
SLIDER_TOP_Z = 3.45
SLIDER_BOTTOM_Z = 0.66
CLOUD_DECK_Z = -155.0
FARMLAND_Z = -340.0

TERMINAL_VEL_MPH = 120.0   # 53.64 m/s belly-to-earth freefall speed
UNREEFED_SHOCK_G = 20.0    # Lethal unreefed opening shock (20x body weight)
REEFED_GLIDE_G = 4.0       # Gentle 3-second slider-reefed deceleration

BRAND_MARK = "GOYAL S MO"
BRAND_PACK_OFFSET: tuple[float, float, float] = (0.0, -0.08, 0.235)
BRAND_SLIDER_OFFSET: tuple[float, float, float] = (0.0, -0.145, SLIDER_TOP_Z + 0.068)
BRAND_CANOPY_RIB_OFFSET: tuple[float, float, float] = (0.0, -0.45, CANOPY_BASE_Z - 0.14)

# 4 Cinematic Beats (60 fps, 1740 frames = 29.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_FREEFALL_PILOT_CHUTE": (1, 564),
    "B2_TWENTY_G_AND_SLIDER_SECRET": (565, 1000),
    "B3_AERODYNAMIC_BRAKE_DESCENT": (1001, 1418),
    "B4_GENTLE_4G_GLIDE_PAYOFF": (1419, 1740),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_freefall_ripcord_pull_macro", 1, 295),
    ("1b_pilot_chute_pin_pop_yank", 296, 564),
    ("2a_twenty_g_snap_warning_cutaway", 565, 798),
    ("2b_cloth_slider_grommets_macro", 799, 1000),
    ("3a_upward_wind_pins_slider_cells", 1001, 1220),
    ("3b_slider_descent_aerodynamic_brake", 1221, 1418),
    ("4a_full_canopy_bloom_wide", 1419, 1560),
    ("4b_gentle_4g_sunlit_glide_payoff", 1561, 1740),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (295, 564, 798, 1000, 1220, 1418, 1560)

# Frame-Accurate Event Dictionary (Locked +/- 0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "ripcord_pull": 150,            # "pull" (f=150..160) -> gloved hand yanks metal ripcord handle
    "curved_pin_pop": 296,          # "pops" (f=296..316) -> spring pilot chute pops & curved pin snaps free
    "pilot_chute_catch": 357,       # "roaring" (f=357..379) -> pilot chute inflates into 120 mph airflow
    "main_bag_yank": 439,           # "yanks" (f=439..457) -> bridle rips folded nylon main bag off pack
    "twenty_g_shock_warn": 632,     # "twenty" (f=632..648) -> 20x body-weight impact shock pulse on chest/shoulder harness
    "fabric_rip_snap": 712,         # "ripping" (f=712..724) -> unreefed snap stress reaction on straps & spine
    "slider_macro_lock": 915,       # "slider" (f=915..938) -> macro locks onto rectangular cloth slider & 4 grommets
    "wind_pins_slider": 1048,       # "pins" (f=1048..1062) -> upward airflow pins slider tight against canopy base
    "cells_fill_slowly": 1121,      # "fill" (f=1121..1138) -> 9 ram-air cells inflate gradually center-outward
    "bgm_silence_start": 1203,      # 20.050s exact start of 300ms (18f) 0.00000 digital BGM silence
    "bgm_resume": 1221,             # 20.350s exact 300.0ms resume right before slider descent
    "slider_descent_start": 1222,   # "As" (f=1222..1235) -> outward canopy pressure begins pushing slider down lines
    "slider_slides_down": 1313,     # "pushes" (f=1313..1332) -> slider zips smoothly down 4 line groups to risers
    "canopy_bloom_wide": 1468,      # "blooms" (f=1468..1486) -> full 9-cell ram-air wing snaps wide open overhead
    "gentle_glide_settle": 1545,    # "safely" (f=1545..1572) -> skydiver pitches upright into calm sunlit glide
}

# Exact Director-Approved Verbatim Script (94 words, 29.00 s, en-US-BrianNeural, natural delivery, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_freefall_ripcord", "start_s": 0.06, "max_end_s": 3.34, "rate": "+4%",
     "text": "Falling at one hundred twenty miles per hour, you pull the ripcord."},
    {"id": "s2_pilot_chute", "start_s": 3.42, "max_end_s": 6.72, "rate": "+4%",
     "text": "A tiny spring pilot chute pops straight into the roaring wind."},
    {"id": "s3_main_bag_yank", "start_s": 6.80, "max_end_s": 9.38, "rate": "+4%",
     "text": "Its drag yanks the folded main canopy off your back."},
    {"id": "s4_twenty_g_snap", "start_s": 9.44, "max_end_s": 13.30, "rate": "+10%",
     "text": "Snapping open hits with twenty times your body weight, ripping straps or your spine."},
    {"id": "s5_cloth_slider", "start_s": 13.38, "max_end_s": 16.68, "rate": "+4%",
     "text": "Instead, a small cloth square called a slider hugs the lines tight."},
    {"id": "s6_wind_pins_high", "start_s": 16.76, "max_end_s": 20.04, "rate": "+4%",
     "text": "Upward wind pins it high, letting air fill each cell slowly."},
    {"id": "s7_slider_descent", "start_s": 20.36, "max_end_s": 23.62, "rate": "+4%",
     "text": "As you slow, outward pressure pushes the slider down the lines."},
    {"id": "s8_gentle_4g_glide", "start_s": 23.70, "max_end_s": 27.84, "rate": "+6%",
     "text": "The full canopy blooms wide, slowing you safely into a smooth, gentle glide."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 8 QA Hero Frames covering all 4 beats (1A, 1B, 2A, 2B, 3A, 3B, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (96, 366, 666, 924, 1134, 1344, 1488, 1656)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def freefall_and_deployment_state(f: float) -> dict[str, float]:
    """Beat 1 ripcord pull, curved pin extraction, pilot chute inflate & main bag extraction."""
    f_rip, f_pin = float(EV["ripcord_pull"]), float(EV["curved_pin_pop"])
    f_pil, f_bag = float(EV["pilot_chute_catch"]), float(EV["main_bag_yank"])
    ripcord_pull = smoothstep(f_rip - 16.0, f_rip + 18.0, f)
    pin_out = smoothstep(f_pin - 6.0, f_pin + 14.0, f)
    pilot_z = lerp(0.22, 5.20, smoothstep(f_pin, f_bag + 45.0, f))
    pilot_inflate = smoothstep(f_pin + 6.0, f_pil + 18.0, f)
    bag_z = lerp(0.18, 3.85, smoothstep(f_bag - 8.0, f_bag + 95.0, f))
    lines_deploy = smoothstep(f_bag, f_bag + 105.0, f)
    return {
        "ripcord_pull": ripcord_pull, "pin_out": pin_out, "pilot_z": pilot_z,
        "pilot_inflate": pilot_inflate, "bag_z": bag_z, "lines_deploy": lines_deploy,
    }


def glide_bank_state(f: float) -> dict[str, float]:
    """Beat 4B sweeping right-hand carving glide turn (`1561..1740`): roll bank + right toggle deflection."""
    bank_u = smoothstep(1558.0, 1635.0, float(f))
    return {
        "bank_u": bank_u,
        "bank_roll_deg": -14.5 * bank_u,     # Graceful carving bank around +Y forward glide axis
        "bank_yaw_deg": -11.0 * bank_u,      # Subtle nose-right carving heading shift
        "right_toggle_pull": 0.85 * bank_u,  # Right steering toggle pulled down ~20cm deflecting trailing edge
    }


def slider_and_canopy_state(f: float) -> dict[str, float]:
    """Beats 2-4: 20x body-weight hazard pulse, slider Z/aft seating behind neck, line spread, 9-cell inflation, and skydiver pitch."""
    f_warn, f_slid = float(EV["twenty_g_shock_warn"]), float(EV["slider_macro_lock"])
    f_fill, f_desc = float(EV["cells_fill_slowly"]), float(EV["slider_descent_start"])
    f_push, f_blm = float(EV["slider_slides_down"]), float(EV["canopy_bloom_wide"])
    f_gld = float(EV["gentle_glide_settle"])

    # Strictly scoped to Beat 2A (565..798) so crimson-amber 20x body-weight impact NEVER bleeds into Beat 2B macro!
    shock_warn = smoothstep(f_warn - 36.0, f_warn + 6.0, f) * (1.0 - smoothstep(776.0, 798.0, f))
    slider_glow = smoothstep(f_slid - 38.0, f_slid + 8.0, f) * (1.0 - smoothstep(f_blm - 16.0, f_blm + 18.0, f))
    slider_desc_glow = smoothstep(f_desc - 16.0, f_desc + 14.0, f) * (1.0 - smoothstep(f_blm - 14.0, f_blm + 14.0, f))
    descent_u = 0.18 * smoothstep(f_desc, f_push, f) + 0.82 * smoothstep(f_push - 10.0, f_blm + 10.0, f)
    descent_c = clamp(descent_u, 0.0, 1.0)
    slider_z = lerp(SLIDER_TOP_Z, SLIDER_BOTTOM_Z, descent_c)
    seat_u = smoothstep(f_push + 45.0, f_blm + 10.0, f)
    slider_y = lerp(0.0, 0.020, seat_u)
    center_fill = 0.42 * smoothstep(f_fill - 24.0, f_desc + 24.0, f)
    full_bloom = 0.58 * smoothstep(f_push - 8.0, f_blm + 32.0, f)
    canopy_inflate = clamp(center_fill + full_bloom, 0.0, 1.0)
    line_spread = lerp(0.24, 1.00, clamp(0.25 * center_fill / 0.42 + 0.75 * descent_c, 0.0, 1.0))
    decel_u = smoothstep(f_push, f_gld + 28.0, f)
    airspeed_mph = lerp(TERMINAL_VEL_MPH, 24.0, decel_u)
    skydiver_pitch_deg = lerp(0.0, 82.0, smoothstep(f_blm - 20.0, f_gld + 20.0, f))
    return {
        "shock_warn": shock_warn, "slider_glow": slider_glow, "slider_desc_glow": slider_desc_glow,
        "slider_z": slider_z, "slider_y": slider_y, "slider_seat_u": seat_u,
        "canopy_inflate": canopy_inflate, "line_spread": line_spread,
        "airspeed_mph": airspeed_mph, "skydiver_pitch_deg": skydiver_pitch_deg,
    }


def env_descent_z_offset(f: float) -> float:
    """Cumulative vertical terrain rush (`+120 m` across 120 mph freefall, decelerating smoothly into 4-G glide)."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    u_fast = clamp((ff - 1.0) / 1320.0, 0.0, 1.0)
    u_slow = smoothstep(1320.0, float(TOTAL_FRAMES), ff)
    return 106.0 * (u_fast - 0.10 * smoothstep(1180.0, 1320.0, ff) * (1.0 - u_fast)) + 14.0 * u_slow


GROMMET_OFFSETS: tuple[tuple[str, float, float], ...] = (
    ("FL", -0.29, -0.21), ("FR", 0.29, -0.21), ("RL", -0.29, 0.21), ("RR", 0.29, 0.21),
)


def riser_top_at(tag: str, line_spread: float, seat_u: float = 0.0) -> tuple[float, float, float]:
    """Return dynamic riser top anchor aligned cleanly below each grommet bore (zero overlap in macro, zero clip)."""
    gx = -0.29 if "L" in tag else 0.29
    gy = -0.21 if "F" in tag else 0.21
    u = clamp((line_spread - 0.24) / 0.76, 0.0, 1.0)
    # Slight front/rear lateral taper (FL/FR outer, RL/RR inner) so all 4 exiting 6-line bundles separate cleanly!
    x_mult = lerp(0.86, 0.90, u) if "F" in tag else lerp(0.64, 0.78, u)
    x_open = gx * x_mult
    y_open = gy * lerp(0.56, 0.74, u)
    x = lerp(x_open, gx * 0.74, seat_u)
    y = lerp(y_open, gy * 0.70 + 0.020, seat_u)
    z = lerp(RISER_TOP_Z - 0.02, SLIDER_BOTTOM_Z - 0.045, seat_u)
    return (x, y, z)


# 9:16 Dynamic 3-Speed Aerial Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — strictly -Y axis
CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 1A (1..295, hero 96): Dynamic 3/4 high-speed chase w/ 10 deg Dutch bank, tighter hero diver & Cessna upper-left
    (1.0,    (-2.45, -3.80,  1.42), ( 0.02, 0.00, 0.14), 43.0, 2.8, -11.0),
    (96.0,   (-2.10, -4.00,  1.38), ( 0.00, 0.00, 0.16), 44.0, 2.8, -10.0),
    (150.0,  (-1.55, -4.00,  1.22), (-0.02, -0.04, 0.14), 47.0, 2.6,  -7.5),
    (225.0,  ( 0.45, -4.25,  1.20), ( 0.00, 0.00, 0.16), 45.0, 2.8,   6.0),
    (295.0,  ( 1.45, -4.35,  1.30), ( 0.00, 0.00, 0.18), 44.0, 2.8,   4.5),
    # Beat 1B (296..564, hero 366): ~40% tighter dynamic 3/4 rear-top chase tracking BOC throw & 8-gore pilot chute
    (296.0,  ( 1.90, -3.75,  1.35), ( 0.00, 0.00, 0.42), 40.0, 2.8,  -8.0),
    (366.0,  ( 1.55, -4.45,  2.05), ( 0.00, 0.00, 0.62), 38.0, 3.0,  -7.0),
    (440.0,  (-1.35, -6.45,  2.45), ( 0.00, 0.00, 1.18), 34.0, 3.2,   5.5),
    (564.0,  (-2.05, -7.40,  2.80), ( 0.00, 0.00, 1.58), 32.0, 3.4,   3.0),
    # Beat 2A (565..798, hero 666): 25% tighter full-rig 20-G deceleration shock framing (upright yanked diver + amber risers)
    (565.0,  (-1.75, -8.85,  1.45), ( 0.00, 0.00, 1.38), 26.5, 3.4,  -5.0),
    (666.0,  (-1.10, -8.75,  1.50), ( 0.00, 0.00, 1.42), 27.0, 3.4,   4.5),
    (735.0,  ( 0.85, -8.90,  1.55), ( 0.00, 0.00, 1.44), 27.5, 3.4,   3.8),
    (798.0,  ( 1.55, -9.05,  1.60), ( 0.00, 0.00, 1.46), 28.0, 3.5,   2.0),
    # Beat 2B (799..1000, hero 924): Symmetric 3/4 top-edge pillowed slider macro (all 4 6-line cascades cleanly separated!)
    (799.0,  ( 0.60, -2.74,  4.68), ( 0.00, 0.00, 3.44), 54.0, 4.0,  -2.2),
    (924.0,  (-0.04, -2.66,  4.60), ( 0.00, 0.00, 3.44), 55.0, 4.0,   1.0),
    (1000.0, (-0.58, -2.74,  4.68), ( 0.00, 0.00, 3.44), 54.0, 4.0,   1.8),
    # Beat 3A (1001..1220, hero 1134): Balanced heroic upward 3/4 framing (full skydiver gripping risers + pinned slider + inflating cells, zero mid-thigh crop)
    (1001.0, ( 0.45, -9.05,  1.05), ( 0.00, 0.00, 1.48), 24.5, 4.0,   1.6),
    (1134.0, ( 0.95, -9.20,  1.10), ( 0.00, 0.00, 1.50), 24.5, 4.0,   2.2),
    (1220.0, ( 1.45, -9.45,  1.18), ( 0.00, 0.00, 1.54), 24.2, 4.0,   2.6),
    # Beat 3B (1221..1418, hero 1344): Dynamic 32mm tracking keeping boots cleanly ABOVE NDC Y=-0.48 (zero subtitle overlap on "pushes the slider"!)
    (1221.0, (-3.15, -12.30, 2.20), ( 0.00, 0.00, 1.78), 32.0, 4.0,  -3.4),
    (1344.0, (-2.85, -12.60, 2.05), ( 0.00, 0.00, 1.75), 32.0, 4.0,  -3.0),
    (1418.0, (-2.55, -12.95, 1.92), ( 0.00, 0.00, 1.72), 31.5, 4.2,  -2.2),
    # Beat 4A (1419..1560, hero 1488): CLOSER (+28% tighter camera!) front-3/4 glide bloom showing collapsed slider & yellow toggles
    (1419.0, ( 2.55, -11.80, 1.05), ( 0.00, 0.00, 1.65), 24.0, 4.2,   2.4),
    (1488.0, ( 3.15, -11.55, 1.28), ( 0.00, 0.00, 1.68), 24.5, 4.2,   1.6),
    (1560.0, ( 3.75, -11.45, 1.58), ( 0.00, 0.00, 1.70), 25.0, 4.4,   0.8),
    # Beat 4B (1561..1740, hero 1656): SWEEPING ELEVATED LEFT-3/4 BANKING CARVING GLIDE TURN over sunlit dropzone valley below!
    (1561.0, (-6.20, -11.90, 4.55), (-0.28, 0.00, 1.56), 24.0, 4.4,  -7.5),
    (1656.0, (-7.20, -11.65, 5.20), (-0.34, 0.00, 1.52), 24.5, 4.5,  -8.5),
    (1740.0, (-7.95, -11.40, 5.65), (-0.38, 0.00, 1.50), 25.0, 4.6,  -9.5),
)
_CAM_KNOTS = CAM_KNOTS


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts at 295, 564, 798, 1000, 1220, 1418, 1560)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    spans = ((1.0, 295.0), (296.0, 564.0), (565.0, 798.0), (799.0, 1000.0), (1001.0, 1220.0), (1221.0, 1418.0), (1419.0, 1560.0), (1561.0, 1740.0))
    lo_f, hi_f = next(((a, b) for a, b in spans if a <= f <= b), spans[-1])
    knots = tuple(k for k in CAM_KNOTS if lo_f <= k[0] <= hi_f)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 16.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Authoritative active hero focus AABB `(aabb_min, aabb_max)` synced to true skydiver/canopy bounds for 9:16 QA."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff <= 295.0:
        u_in = smoothstep(100.0, 150.0, ff) * (1.0 - smoothstep(210.0, 290.0, ff))
        hx, hy = lerp(0.72, 0.56, u_in), lerp(0.40, 0.34, u_in)
        return ((-hx, -hy, -0.22), (hx, hy, 0.44))
    if ff <= 564.0:
        dep = freefall_and_deployment_state(ff)
        u_b = smoothstep(296.0, 440.0, ff)
        top_z = max(0.55, min(3.95, 0.55 + 0.65 * (dep["bag_z"] - 0.26) + 0.45 * (dep["pilot_z"] - 0.30)))
        return ((-lerp(0.66, 0.78, u_b), -lerp(0.36, 0.40, u_b), -0.22), (lerp(0.66, 0.78, u_b), lerp(0.36, 0.40, u_b), top_z))
    if ff <= 798.0:
        return ((-0.82, -0.45, -0.95), (0.82, 0.45, 4.45))
    if ff <= 1000.0:
        return ((-0.36, -0.28, 3.28), (0.36, 0.28, 3.64))
    if ff <= 1220.0:
        # Beat 3A balanced upward 3/4: full skydiver gripping risers + pinned slider + inflating cells
        hx = lerp(1.15, 1.85, smoothstep(1001.0, 1220.0, ff))
        hy = lerp(0.58, 0.80, smoothstep(1001.0, 1220.0, ff))
        return ((-hx, -hy, -1.12), (hx, hy, 4.88))
    if ff <= 1418.0:
        # Beat 3B dynamic 32mm tracking: full skydiver cleanly above subtitles + descending slider + opening canopy
        hx = lerp(1.75, 2.55, smoothstep(1221.0, 1418.0, ff))
        hy = lerp(0.76, 1.04, smoothstep(1221.0, 1418.0, ff))
        return ((-hx, -hy, -1.12), (hx, hy, 4.88))
    return ((-3.70, -1.36, -1.15), (3.70, 1.36, 5.05))
