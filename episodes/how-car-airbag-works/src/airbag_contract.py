"""airbag_contract.py — Episode S2-27 `how-car-airbag-works` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-car-airbag-works"
AUDIO_VERSION = "v1_car_airbag_28s"
FPS = 60
TOTAL_FRAMES = 1680
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_lab_primary": "studio_small_09",
    "hdri_lab_studio": "hospital_room_2",
    "pbr_lab_floor": "concrete_floor_worn_001",
    "pbr_barrier_concrete": "concrete_wall_006",
    "pbr_lab_walls": "Concrete034",
    "pbr_steel_inflator": "Metal038",
    "pbr_cnc_steel": "Metal049A",
    "pbr_sled_steel": "Metal038",
    "pbr_nylon_airbag": "Fabric004",
    "pbr_nylon_detail": "Fabric004",
    "pbr_nylon_tether": "Fabric004",
    "pbr_car_chassis": "PaintedMetal004",
    "pbr_hub_polymer": "Plastic012A",
    "pbr_matte_polymer": "Plastic012A",
    "pbr_gloss_bezel": "Plastic006",
    "pbr_clinical_polymer": "Plastic013A",
    "pbr_rubber_grip": "Rubber001",
    "pbr_seat_leather": "Leather034D",
}

# Canonical World Coordinates (Bright Studio Crash-Test Barrier Lab; Ground Z=0, Camera on -Y looking +Y)
# Sedan travels +X into striped concrete barrier at X=+1.65m; real MPFB2 driver sits at -X facing +X.
LAB_FLOOR_Z = 0.0
CABIN_FLOOR_Z = 0.288
BARRIER_FACE_X = 1.650
BARRIER_POS: tuple[float, float, float] = (2.150, 0.0, 1.000)
BUMPER_IMPACT_POS: tuple[float, float, float] = (1.650, 0.0, 0.560)
MEMS_SENSOR_POS: tuple[float, float, float] = (1.380, 0.0, 0.580)
ECU_BOX_POS: tuple[float, float, float] = (0.715, 0.040, 0.600)
FIREWALL_POS: tuple[float, float, float] = (0.760, 0.0, 0.720)
STEERING_HUB_POS: tuple[float, float, float] = (0.140, 0.0, 0.980)
INFLATOR_POS: tuple[float, float, float] = (0.175, 0.0, 0.968)
BAG_CENTER_POS: tuple[float, float, float] = (-0.040, 0.0, 0.962)
VENT_PORT_UPPER: tuple[float, float, float] = (-0.080, -0.285, 1.010)
VENT_PORT_LOWER: tuple[float, float, float] = (-0.080, -0.285, 0.922)
WINDSHIELD_CEIL_CLEARANCE_M = 0.045

# Real MPFB2 Human Driver + Mounted `car_driver_seat.glb` Anchors (facing +X)
DRIVER_SEAT_POS: tuple[float, float, float] = (-0.500, 0.0, 0.282)
DUMMY_HIP_POS: tuple[float, float, float] = (-0.480, 0.0, 0.555)
DRIVER_EYE_REST: tuple[float, float, float] = (-0.435, 0.0, 1.155)
DUMMY_HEAD_START: tuple[float, float, float] = (-0.495, 0.0, 1.125)
DUMMY_HEAD_CUSHION: tuple[float, float, float] = (-0.305, 0.0, 1.075)
WRIST_GRIP_L: tuple[float, float, float] = (0.125, 0.165, 1.045)
WRIST_GRIP_R: tuple[float, float, float] = (0.125, -0.165, 1.045)

# Yellow SRS Wiring Harness 3D Waypoints (MEMS -> Rail -> Firewall -> ECU -> Column -> Hub Clockspring)
SRS_HARNESS_WAYPOINTS: tuple[tuple[float, float, float], ...] = (
    (1.380, -0.016, 0.580),
    (1.160, -0.022, 0.585),
    (0.940, -0.022, 0.592),
    (0.765, -0.018, 0.605),
    (0.715, -0.018, 0.602),
    (0.640, -0.024, 0.720),
    (0.460, -0.026, 0.835),
    (0.285, -0.026, 0.922),
    (0.196, -0.026, 0.958),
)

# Verified Automotive Crash & SRS Airbag Physics
IMPACT_SPEED_MPH = 35.0
MEMS_DETECT_MS = 3.0
BAG_DEPLOY_MPH = 200.0
FULL_INFLATE_MS = 30.0
BAG_DIAMETER_M = 0.650

# Physical In-World Channel Branding (ZERO 2D overlay)
BRAND_MARK = "SRS // GOYAL S MO"
BRAND_HUB_OFFSET: tuple[float, float, float] = (0.177, -0.0565, 1.024)
BRAND_SLED_OFFSET: tuple[float, float, float] = (-0.100, -0.815, 0.305)

# 4 Cinematic Beats (60 fps, 1680 frames = 28.00 s) — LOCKED TO AUDIO
BEATS: dict[str, tuple[int, int]] = {
    "B1_CRASH_BARRIER_MEMS_SENSOR": (1, 396),
    "B2_PYROTECHNIC_INFLATOR_CUTAWAY": (397, 816),
    "B3_200MPH_BAG_EXPLOSION_30MS": (817, 1230),
    "B4_REAR_VENT_SOFT_CUSHION_PAYOFF": (1231, 1680),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_bumper_barrier_35mph_macro", 1, 180),
    ("1b_mems_sensor_electric_pulse", 181, 396),
    ("2a_steering_hub_canister_cutaway", 397, 600),
    ("2b_squib_pellets_nitrogen_surge", 601, 816),
    ("3a_seam_pop_200mph_bag_burst", 817, 1030),
    ("3b_30ms_full_before_head_moves", 1031, 1230),
    ("4a_dummy_face_lands_vent_jets", 1231, 1440),
    ("4b_soft_sink_zero_bounce_payoff", 1441, 1680),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (396, 816, 1230)

# Frame-Accurate Event Dictionary (Locked +/- 0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "sled_rail_approach": 1,
    "bumper_barrier_impact": 51,
    "mems_sensor_trigger": 101,
    "electric_pulse_fire": 258,
    "hub_cutaway_open": 404,
    "pellet_chamber_reveal": 521,
    "squib_igniter_spark": 636,
    "nitrogen_surge_flash": 700,
    "bgm_silence_start": 820,
    "bgm_resume": 838,
    "cover_seam_pop": 838,
    "bag_200mph_blast": 856,
    "bag_full_30ms": 1201,
    "cutaway_close": 1224,
    "rear_vents_bleed": 1304,
    "dummy_face_cushion": 1365,
    "soft_sink_stop": 1539,
}

# Exact Director-Approved Verbatim Script (88 words, 28.00 s, en-US-BrianNeural, rate=+8%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_crash_sensor", "start_s": 0.06, "max_end_s": 3.26, "rate": "+8%",
     "text": "The instant your car crashes, a front sensor detects the sudden stop."},
    {"id": "s2_electric_pulse", "start_s": 3.34, "max_end_s": 6.62, "rate": "+8%",
     "text": "In milliseconds, it fires an electric pulse into your steering wheel."},
    {"id": "s3_metal_canister", "start_s": 6.72, "max_end_s": 10.00, "rate": "+8%",
     "text": "Inside sits a metal canister packed with solid chemical pellets."},
    {"id": "s4_igniter_nitrogen", "start_s": 10.10, "max_end_s": 13.52, "rate": "+8%",
     "text": "An igniter sparks them, unleashing a surge of harmless nitrogen gas."},
    {"id": "s5_200mph_blast", "start_s": 13.74, "max_end_s": 17.20, "rate": "+8%",
     "text": "That blast rockets the folded bag out at two hundred miles per hour."},
    {"id": "s6_30ms_full", "start_s": 17.28, "max_end_s": 20.52, "rate": "+8%",
     "text": "In thirty milliseconds, faster than a blink, it's completely full."},
    {"id": "s7_rear_vents", "start_s": 20.62, "max_end_s": 23.16, "rate": "+8%",
     "text": "Immediately, rear vents bleed gas out under your weight."},
    {"id": "s8_soft_sink", "start_s": 23.26, "max_end_s": 26.50, "rate": "+8%",
     "text": "Instead of bouncing off a hard balloon, your head sinks softly in."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 8 QA Hero Frames covering all 4 beats (1A, 1B, 2A, 2B, 3A, 3B, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (54, 276, 504, 714, 912, 1188, 1344, 1548)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def windshield_roof_z_at(x_world: float) -> float:
    """Exact inner windshield / roof-header Z ceiling (m) over bag X range (measured from sedan mesh)."""
    pts = ((-0.40, 1.295), (-0.25, 1.274), (-0.15, 1.247), (-0.05, 1.224), (0.05, 1.182), (0.15, 1.115), (0.25, 1.047))
    if x_world <= pts[0][0]:
        return pts[0][1]
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        if x_world <= x1:
            return lerp(z0, z1, (x_world - x0) / max(1e-6, x1 - x0))
    return pts[-1][1]


def teardown_state(f: float) -> dict[str, float]:
    """Beat 1 exploded hood lift & front-left fender peel-away AFTER full slow-mo barrier crush showcase."""
    hood_lift = smoothstep(94.0, 162.0, f) * (1.0 - smoothstep(800.0, 816.0, f))
    fender_peel = smoothstep(88.0, 148.0, f)
    return {"hood_lift": hood_lift, "fender_peel": fender_peel}


def harness_point_at(u: float) -> tuple[float, float, float]:
    """Interpolate a point along `SRS_HARNESS_WAYPOINTS` for `u in [0..1]`."""
    pts = SRS_HARNESS_WAYPOINTS
    uu = clamp(u, 0.0, 1.0)
    seg_f = uu * (len(pts) - 1)
    idx = min(len(pts) - 2, int(seg_f))
    return lerp3(pts[idx], pts[idx + 1], seg_f - idx)


def crash_and_mems_state(f: float) -> dict[str, float]:
    """Beat 1 progressive slow-mo front-end crush (0.32m), MEMS 20G deflection [0..1], and SRS electric pulse [0..1]."""
    f_contact = 38.0
    f_mems = float(EV["mems_sensor_trigger"])
    f_pls = float(EV["electric_pulse_fire"])
    sled_x = lerp(-0.38, 0.0, smoothstep(1.0, f_contact, f))
    # Fast initial slam followed by visceral slow-motion progressive accordion crush (f=38..90)
    u_cr = clamp((f - f_contact) / 52.0, 0.0, 1.0)
    crumple = 0.32 * (1.0 - (1.0 - u_cr) ** 2.15)
    mems_deflect = smoothstep(f_contact + 6.0, f_mems + 8.0, f)
    pulse_u = clamp((f - f_pls) / max(1.0, float(EV["hub_cutaway_open"]) - f_pls), 0.0, 1.0)
    return {"sled_x_m": sled_x, "crumple_m": crumple, "mems_deflect": mems_deflect, "pulse_u": pulse_u}


def inflator_cutaway_state(f: float) -> dict[str, float]:
    """Beat 2 CNC hub cutaway [0..1] (closed cleanly at f=816 for Beat 3-4 wheel continuity), squib, burn & N2."""
    f_op, f_cl = float(EV["hub_cutaway_open"]), float(HARD_CUT_PRE_FRAMES[1])
    f_spk, f_n2 = float(EV["squib_igniter_spark"]), float(EV["nitrogen_surge_flash"])
    cutaway = smoothstep(f_op, f_op + 24.0, f) * (1.0 - smoothstep(f_cl - 6.0, f_cl, f))
    spark = smoothstep(f_spk - 4.0, f_spk + 4.0, f) * (1.0 - smoothstep(f_spk + 30.0, f_spk + 60.0, f))
    pellet_burn = smoothstep(f_spk + 6.0, f_n2 + 48.0, f)
    n2_surge = smoothstep(f_n2 - 8.0, f_n2 + 24.0, f) * (1.0 - smoothstep(float(EV["bag_full_30ms"]), float(EV["cutaway_close"]), f))
    return {"cutaway": cutaway, "spark": spark, "pellet_burn": pellet_burn, "n2_surge": n2_surge}


# Driver hip-pivoted forward torso + head flexion (pure SSOT shared by MPFB2 rig, bag dimple & QA)
DUMMY_PIVOT: tuple[float, float, float] = (-0.020, 0.0, 0.020)
DUMMY_NECK: tuple[float, float, float] = (-0.035, 0.0, 0.455)
HEAD_C_REL: tuple[float, float, float] = (0.020, 0.0, 0.115)
HEAD_R = 0.095
LEAN_REF_DEG = 24.0
BAG_REAR_X_WORLD = -0.340


def rot_y_pt(p: tuple[float, float, float], pivot: tuple[float, float, float], ang: float) -> tuple[float, float, float]:
    """Rotate `p` about the +Y axis through `pivot` (`ang > 0` pitches +Z toward +X, i.e. leans forward)."""
    dx, dz = p[0] - pivot[0], p[2] - pivot[2]
    c, s = math.cos(ang), math.sin(ang)
    return (pivot[0] + dx * c + dz * s, p[1], pivot[2] - dx * s + dz * c)


def dummy_pose_state(f: float) -> dict[str, Any]:
    """Driver inertial forward whip & deep cushion sink: impact jolt -> 30ms still -> 1344-1396 deep cradle -> 1548 rebound."""
    f_full, f_stop = float(EV["bag_full_30ms"]), float(EV["soft_sink_stop"])
    jolt = smoothstep(40.0, 56.0, f) * (1.0 - smoothstep(96.0, 145.0, f))  # Beat-1 crash shock brace
    ph1 = smoothstep(1040.0, f_full, f)           # Beat 3: <6 cm head shift by f1201 (30ms invariant)
    ph2 = smoothstep(f_full, 1342.0, f)           # f1201-f1342: visceral forward inertial lunge into airbag
    ph3 = smoothstep(1342.0, 1396.0, f)           # f1342-f1396: deep soft sink-in & neck flexion in nylon pocket
    reb = smoothstep(1402.0, f_stop + 18.0, f)    # f1402-f1557: controlled rebound back toward bucket headrest
    lean_deg = 2.4 * jolt + 3.8 * ph1 + 21.2 * ph2 + 2.2 * ph3 - 19.6 * reb
    pitch_deg = 1.8 * jolt + 2.8 * ph1 + 11.4 * ph2 + 1.6 * ph3 - 11.6 * reb
    neck = rot_y_pt(DUMMY_NECK, DUMMY_PIVOT, math.radians(lean_deg))
    hc = rot_y_pt(HEAD_C_REL, (0.0, 0.0, 0.0), math.radians(lean_deg + pitch_deg))
    head_c = tuple(neck[i] + hc[i] + DUMMY_HIP_POS[i] for i in range(3))
    return {"lean_deg": lean_deg, "head_pitch_deg": pitch_deg, "neck_local": neck, "head_c": head_c, "head_front_x": head_c[0] + HEAD_R}


def airbag_and_dummy_state(f: float) -> dict[str, Any]:
    """Beats 3-4 cover tear [0..1], gas-driven bag inflation [0..1], early vent wisps, cradle & 45-55% deflation."""
    f_pop, f_blst = float(EV["cover_seam_pop"]), float(EV["bag_200mph_blast"])
    f_full, f_vent = float(EV["bag_full_30ms"]), float(EV["rear_vents_bleed"])
    f_stop = float(EV["soft_sink_stop"])
    cover_open = smoothstep(f_pop, f_pop + 22.0, f)
    t_inf = clamp((f - (f_blst - 10.0)) / ((f_full - 45.0) - (f_blst - 10.0)), 0.0, 1.0)
    inflate = 1.0 - (1.0 - t_inf) ** 2.2
    # Subtle nitrogen vent wisps begin as bag hits peak pressure (~f1155), surging under head weight (f1304..1560)
    early_wisp = 0.24 * smoothstep(1150.0, 1192.0, f)
    full_bleed = smoothstep(f_vent - 18.0, f_vent + 20.0, f) * (1.0 - 0.14 * smoothstep(f_stop + 20.0, float(TOTAL_FRAMES), f))
    vent_flow = max(early_wisp, full_bleed)
    # Minimal deflation at f=1344 (~10% while cradling face), strong 48-52% deflation by f=1548!
    deflate = 0.10 * smoothstep(f_vent, 1365.0, f) + 0.90 * smoothstep(1385.0, f_stop + 12.0, f)
    pose, pose_pk = dummy_pose_state(f), dummy_pose_state(1375.0)
    dimple = clamp((pose["head_front_x"] - BAG_REAR_X_WORLD) / max(1e-6, pose_pk["head_front_x"] - BAG_REAR_X_WORLD), 0.0, 1.0)
    return {
        "cover_open": cover_open, "inflate": inflate, "bag_scale": clamp(inflate * (1.0 - 0.48 * deflate), 0.0, 1.0),
        "deflate": deflate, "dimple": dimple, "vent_flow": vent_flow, "head_pos": pose["head_c"],
        "head_pitch_deg": pose["lean_deg"] + pose["head_pitch_deg"], "lean_deg": pose["lean_deg"], "head_front_x": pose["head_front_x"],
    }
