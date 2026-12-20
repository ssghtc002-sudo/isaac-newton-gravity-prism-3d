"""smoke_contract.py — Episode S2-29 `how-smoke-grenade-works` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-smoke-grenade-works"
AUDIO_VERSION = "v1_smoke_grenade_25p75s"
FPS = 60
TOTAL_FRAMES = 1545
DURATION_S = TOTAL_FRAMES / FPS  # 25.75 s exact (618 exact frames @ 24fps)
RES_X, RES_Y = 1080, 1920

# Smooth Verified PBR & HDRI Asset IDs (ZERO metal_plate, PaintedMetal012, Metal058C)
ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_canister_olive": "Metal009",
    "pbr_machined_steel": "Metal009",
    "pbr_brushed_metal": "Metal038",
    "pbr_cutaway_steel": "Metal049A",
    "pbr_concrete_yard": "concrete_floor_worn_001",
    "pbr_barrier_concrete": "concrete_wall_006",
    "pbr_proving_ground": "aerial_rocks_04",
    "pbr_sandbag": "hessian_230",
}

# Canonical World Coordinates (Mode C Sunlit Tactical Concrete Proving Yard; Ground Z=0; Camera -Y looking +Y)
GROUND_Z = 0.000
CAN_POS: tuple[float, float, float] = (0.0, 0.0, 0.0)
CAN_R = 0.0320           # 64.0 mm OD sheet-metal M18 canister
CAN_H = 0.1140           # 114.0 mm cylindrical body height
CAN_WALL_T = 0.0018      # 1.8 mm machined CNC cutaway wall thickness
FUZE_BASE_Z = 0.1140
FUZE_TOP_Z = 0.1460      # 146.0 mm total height including M201A1 fuze head
PIN_RING_POS: tuple[float, float, float] = (-0.022, 0.0, 0.134)
PIN_RING_R = 0.0140
SPOON_PIVOT: tuple[float, float, float] = (0.014, 0.0, 0.140)
STRIKER_POS: tuple[float, float, float] = (0.0, 0.0, 0.135)
PRIMER_POS: tuple[float, float, float] = (0.0, 0.0, 0.128)
DELAY_FUSE_Z: tuple[float, float] = (0.098, 0.126)
STARTER_CUP_Z: tuple[float, float] = (0.088, 0.098)
DYE_CAKE_Z: tuple[float, float] = (0.006, 0.088)
DYE_CAKE_R = 0.0294
PLENUM_Z: tuple[float, float] = (0.088, 0.112)
VENT_Z = 0.1140
VENT_RING_R = 0.0185
VENT_HOLE_R = 0.0046
VENT_PORTS: tuple[tuple[float, float, float], ...] = tuple(
    (round(VENT_RING_R * math.cos(math.radians(a)), 5),
     round(VENT_RING_R * math.sin(math.radians(a)), 5), VENT_Z)
    for a in (45.0, 135.0, 225.0, 315.0)
)
BARRIER_Y = 6.200
SMOKE_WALL_MAX_R = 4.600
# 4K perf: Cycles 5.x unbiased volumes IGNORE step rates (~13 min/4K frame on the 7.6 m wall) -> biased ray-march
# from Beat 4; the thin vent stem lives in its own tight domain so it keeps fine (~0.1 m) steps.
VOLUME_BIASED_FROM = 1260
BEAT4_SPLIT = True  # False -> original single unified wall+stem domain
BEAT4_WALL_STEP_RATE = 1.25
BEAT4_STEM_STEP_RATE = 1.0
BEAT4_STEM_BOX: tuple[tuple[float, float], ...] = ((-0.80, 1.20), (-0.11, 1.40), (0.10, 1.00))  # NO face coplanar w/ wall

# Verified M18 Colored Smoke Grenade Science (U.S. AN-M18 / M201A1 Pyrotechnic Fuze)
FILL_MASS_G = 326.0          # 326 g pressed fill (KClO3 + lactose sugar + NaHCO3 + organic dye)
BURN_TEMP_C = 485.0          # Controlled low-temp burn (~450-550 C) below dye charring point
AMBIENT_AIR_C = 20.0         # Cool proving-yard air causing instant supersaturation condensation
DYE_SPECK_UM = 1.5           # 0.5-3.0 um solid condensed colored organic dye dust particles
SMOKE_BURN_REAL_S = 65.0     # Real M18 emits dense colored smoke for 50-90 seconds

# Official Channel Branding (100% physical in-world painted stencil on -Y face; Emission=0.0, ZERO 2D overlay)
BRAND_MARK = "M18 // GOYAL S MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (0.0, -0.0324, 0.058)

# 4 Cinematic Beats (60 fps, 1545 frames = 25.75 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_PIN_SPOON_STRIKER": (1, 395),
    "B2_COOL_CHEM_SUBLIMATION": (396, 855),
    "B3_VENT_JETS_CONDENSATION": (856, 1265),
    "B4_COLORED_DUST_WALL_PAYOFF": (1266, 1545),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_pin_pull_canister_macro", 1, 96),
    ("1b_spoon_ping_zero_blast", 97, 200),
    ("1c_striker_spark_delay_fuse", 201, 395),
    ("2a_cutaway_sugar_oxidizer_cake", 396, 625),
    ("2b_dye_sublimation_no_char", 626, 855),
    ("3a_four_vent_pressurized_jets", 856, 1034),
    ("3b_cool_air_micro_dye_specks", 1035, 1265),
    ("4a_not_fire_smoke_plume_rise", 1266, 1362),
    ("4b_blinding_colored_dust_wall", 1363, 1545),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (200, 395, 855, 1265)

# Frame-Accurate Event Dictionary (Locked +/-0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "pin_pull": 4,             # "Pull" (f=4..19) -> gloved thumb yanks steel cotter pin ring along -X
    "spoon_ping": 58,          # "pin" (f=58..82) -> safety lever ("spoon") springs free & pings on concrete
    "canister_clunk": 108,     # "inside" (f=108..132) -> canister settles on sunlit concrete with ZERO blast
    "striker_snap": 231,       # "striker" (f=231..255) -> M201A1 spring-loaded striker snaps 150 deg onto primer
    "fuse_sizzle": 255,        # "sparks" (f=255..276) -> primer sparks & ignites slow cool pyrotechnic delay fuse
    "cutaway_open": 400,       # "Inside" (f=400..431) -> CNC vertical canister cutaway slices cleanly open
    "chem_burn_start": 479,    # "oxidizer" (f=479..518) -> KClO3 + lactose sugar gentle low-temp ember wave
    "dye_sublimate": 688,      # "vaporizes" (f=688..725) -> controlled 485C heat sublimates solid dye without charring
    "bgm_silence_start": 894,  # 14.900s exact start of 300ms (18f) 0.00000 digital silence across "vapor"
    "bgm_resume": 912,         # 15.200s exact 300.0ms resume right on "shoots" & 4-port pressurized vent eruption!
    "vent_eruption": 912,      # "shoots" (f=912..931) -> pressurized emerald vapor jets whistle out 4 top vents
    "cool_air_condense": 1058, # "cool" (f=1058..1072) -> hot vapor hits 20C cool yard air above top vents
    "dust_condense_burst": 1118,  # "condenses" (f=1118..1150) -> instant condensation into billions of dye dust specks
    "cutaway_close": 1264,     # Post-"specks" (f=1264) -> CNC cutaway seals 100% cleanly before Beat 4 payoff
    "smoke_wall_surge": 1275,  # "It's" (f=1275..1287) -> exterior crane pull-back as thick emerald plumes billow
    "wall_full_billow": 1383,  # "blinding" (f=1383..1404) -> opaque colored dust wall swallows sunlit proving yard
}

# Exact Director-Approved Verbatim Spoken Script (77 words, en-US-BrianNeural, uniform rate=+6%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_pin_no_explode", "start_s": 0.06, "max_end_s": 3.34, "rate": "+6%",
     "text": "Pull a smoke grenade's pin, and nothing inside actually explodes."},
    {"id": "s2_striker_cool_burn", "start_s": 3.40, "max_end_s": 6.60, "rate": "+6%",
     "text": "A spring striker sparks a slow, cool chemical burn instead."},
    {"id": "s3_sugar_oxidizer_dye", "start_s": 6.66, "max_end_s": 10.46, "rate": "+6%",
     "text": "Inside, sugar and an oxidizer burn gently through packed solid dye."},
    {"id": "s4_vaporize_no_char", "start_s": 10.52, "max_end_s": 14.18, "rate": "+6%",
     "text": "That controlled heat vaporizes the dye into hot gas without charring it."},
    {"id": "s5_top_vent_holes", "start_s": 14.30, "max_end_s": 17.28, "rate": "+6%",
     "text": "Pressurized vapor shoots out the canister's top vent holes."},
    {"id": "s6_cool_air_specks", "start_s": 17.34, "max_end_s": 21.18, "rate": "+6%",
     "text": "Hitting cool air, it instantly condenses into billions of colored dye specks."},
    {"id": "s7_not_fire_smoke", "start_s": 21.24, "max_end_s": 22.58, "rate": "+6%",
     "text": "It's not fire smoke at all."},
    {"id": "s8_wall_colored_dust", "start_s": 22.70, "max_end_s": 24.50, "rate": "+6%",
     "text": "Just a blinding wall of colored dust."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 9 QA Hero Frames covering all 4 beats & every subshot (1A, 1B, 1C, 2A, 2B, 3A, 3B, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (42, 138, 270, 510, 738, 948, 1146, 1314, 1476)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def pin_pull_offset(f: float) -> tuple[float, float, float]:
    """Deterministic cotter-pin & pull-ring extraction along -X starting at EV['pin_pull']."""
    u = smoothstep(float(EV["pin_pull"]), float(EV["spoon_ping"]) + 6.0, f)
    return (-0.082 * u, -0.008 * u, 0.012 * u)


def spoon_pose(f: float) -> tuple[tuple[float, float, float], float]:
    """Safety lever ('spoon') world offset & Y-roll deg: flings +X on EV['spoon_ping'] and bounces on concrete."""
    f0 = float(EV["spoon_ping"])
    if f <= f0:
        return ((0.0, 0.0, 0.0), 0.0)
    dt = clamp((f - f0) / float(FPS), 0.0, 0.85)
    t_hit = 0.24
    if dt <= t_hit:
        u = dt / t_hit
        dx = 0.165 * u
        dz = 0.042 * math.sin(math.pi * u) - 0.118 * (u * u)
        rot = 195.0 * u
    else:
        b = clamp((dt - t_hit) / 0.22, 0.0, 1.0)
        dx = 0.165 + 0.055 * smoothstep(0.0, 1.0, b)
        dz = -0.118 + 0.022 * math.sin(math.pi * b) * (1.0 - b)
        rot = 195.0 + 75.0 * smoothstep(0.0, 1.0, b)
    return ((dx, 0.024 * clamp(dt / 0.45, 0.0, 1.0), dz), rot)


def striker_angle_deg(f: float) -> float:
    """Spring-loaded M201A1 striker hammer pivot (0 -> 150 deg crisp snap onto primer at EV['striker_snap'])."""
    return 150.0 * smoothstep(float(EV["striker_snap"]), float(EV["striker_snap"]) + 8.0, f)


def cutaway_state(f: float) -> float:
    """Smooth solid CNC vertical canister cutaway [0..1]; 100% sealed before Beat 4 exterior smoke-wall payoff."""
    f_op, f_cl = float(EV["cutaway_open"]), float(EV["cutaway_close"])
    return smoothstep(f_op, f_op + 24.0, f) * (1.0 - smoothstep(f_cl - 24.0, f_cl, f))


def smoke_mechanism_state(f: float) -> dict[str, float]:
    """Deterministic delay fuse, cool 485C chemical burn, dye sublimation, 4-port vents & billowing dust wall."""
    fuse = smoothstep(float(EV["fuse_sizzle"]), float(EV["cutaway_open"]) + 18.0, f)
    chem = smoothstep(float(EV["chem_burn_start"]) - 8.0, float(EV["chem_burn_start"]) + 42.0, f)
    subl = smoothstep(float(EV["dye_sublimate"]) - 10.0, float(EV["dye_sublimate"]) + 55.0, f)
    pres = smoothstep(float(EV["dye_sublimate"]) + 35.0, float(EV["bgm_silence_start"]) + 14.0, f)
    jets = smoothstep(float(EV["vent_eruption"]) - 3.0, float(EV["vent_eruption"]) + 16.0, f)
    cond = smoothstep(float(EV["cool_air_condense"]) - 6.0, float(EV["dust_condense_burst"]) + 28.0, f)
    wall = smoothstep(float(EV["smoke_wall_surge"]) - 10.0, float(TOTAL_FRAMES) - 18.0, f)
    billow = smoothstep(float(EV["wall_full_billow"]) - 8.0, float(TOTAL_FRAMES) - 12.0, f)
    return {
        "fuse_burn_progress": fuse,
        "chem_ember_glow": chem,
        "dye_sublimation": subl,
        "plenum_pressure": pres,
        "vent_jet_power": clamp(jets * (0.85 + 0.35 * billow), 0.0, 1.2),
        "dust_condense": cond,
        "smoke_wall_growth": clamp(0.28 * jets + 0.42 * wall + 0.30 * billow, 0.0, 1.0),
    }


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — strictly -Y looking +Y
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 1A+1B (1..200): Sunlit concrete macro Mute Test — pin pull on "M18 // GOYAL S MO" -> spoon ping zero blast
    (1.0,    (-0.025, -0.340, 0.095), ( 0.000, 0.0, 0.080), 85.0, 2.0, -0.6),
    (96.0,   ( 0.035, -0.395, 0.088), ( 0.020, 0.0, 0.074), 78.0, 2.2,  0.3),
    (200.0,  ( 0.060, -0.440, 0.092), ( 0.030, 0.0, 0.072), 72.0, 2.4,  0.0),
    # Beat 1C (201..395): M201A1 top fuze macro — spring striker snaps -> primer spark -> slow delay fuse column
    (201.0,  (-0.015, -0.220, 0.145), ( 0.000, 0.0, 0.128), 90.0, 1.8, -0.4),
    (295.0,  ( 0.010, -0.205, 0.122), ( 0.000, 0.0, 0.114), 92.0, 1.8,  0.3),
    (395.0,  ( 0.000, -0.235, 0.098), ( 0.000, 0.0, 0.092), 84.0, 2.0,  0.0),
    # Beat 2 (396..855): Solid CNC canister cutaway — sugar/KClO3 cool burn -> emerald dye sublimation without charring
    (396.0,  ( 0.018, -0.310, 0.072), ( 0.000, 0.0, 0.064), 74.0, 2.2,  0.0),
    (625.0,  (-0.014, -0.265, 0.060), ( 0.000, 0.0, 0.056), 82.0, 2.0, -0.3),
    (855.0,  ( 0.010, -0.245, 0.082), ( 0.000, 0.0, 0.078), 86.0, 2.0,  0.2),
    # Beat 3 (856..1265): 4 top vent pressurized jets (300ms silence -> eruption!) -> macro cool-air dye speck condensation
    (856.0,  ( 0.022, -0.285, 0.132), ( 0.000, 0.0, 0.116), 82.0, 2.0, -0.4),
    (1034.0, (-0.018, -0.310, 0.165), ( 0.000, 0.0, 0.148), 78.0, 2.0,  0.3),
    (1150.0, ( 0.012, -0.260, 0.195), ( 0.000, 0.0, 0.188), 94.0, 1.8, -0.2),
    (1265.0, ( 0.030, -0.410, 0.160), ( 0.000, 0.0, 0.125), 62.0, 2.4,  0.0),
    # Beat 4 (1266..1545): Rising sunlit proving-yard crane — blinding opaque wall of colored emerald dye dust
    (1266.0, ( 0.180, -1.450, 0.420), ( 0.000, 0.0, 0.320), 44.0, 2.8, -0.4),
    (1400.0, ( 0.420, -3.100, 0.980), ( 0.000, 0.2, 0.720), 34.0, 3.2,  0.2),
    (1545.0, ( 0.680, -4.850, 1.650), ( 0.000, 0.5, 1.120), 28.0, 3.6,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    ranges = ((1.0, 200.0), (201.0, 395.0), (396.0, 855.0), (856.0, 1265.0), (1266.0, float(TOTAL_FRAMES)))
    lo, hi = next((r for r in ranges if r[0] <= f <= r[1]), ranges[-1])
    knots = tuple(k for k in _CAM_KNOTS if lo <= k[0] <= hi)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 1.8, 6.4)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 200.0:
        return ((-0.045, -0.038, 0.000), (0.048, 0.038, 0.148))
    if f <= 395.0:
        return ((-0.032, -0.032, 0.088), (0.032, 0.032, 0.148))
    if f <= 855.0:
        return ((-0.036, -0.036, 0.004), (0.036, 0.036, 0.120))
    if f <= 1265.0:
        return ((-0.042, -0.042, 0.088), (0.042, 0.042, 0.220))
    g = smoke_mechanism_state(f)["smoke_wall_growth"]
    r = 0.25 + 1.45 * g
    return ((-r, -0.35, 0.000), (r, 0.65, 0.45 + 1.65 * g))


# Beat 4 32-Lobe Anchored Opaque Rolling Emerald Smoke Bank (4 vent-stem + 18 core wall + 10 wisp lobes)
SMOKE_WALL_SPECS: tuple[tuple[str, str, tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], float, float], ...] = (
    ("Stem_Noz0", "stem", ( 0.00, 0.00, 0.14), ( 0.01, 0.02, 0.16), (0.068, 0.064, 0.095), 0.00, 0.3),
    ("Stem_Noz1", "stem", ( 0.01, 0.02, 0.22), ( 0.04, 0.08, 0.28), (0.145, 0.135, 0.195), 0.00, 0.9),
    ("Stem_Noz2", "stem", ( 0.03, 0.06, 0.34), ( 0.10, 0.16, 0.44), (0.280, 0.240, 0.340), 0.00, 1.5),
    ("Stem_Noz3", "stem", ( 0.06, 0.10, 0.48), ( 0.20, 0.28, 0.66), (0.480, 0.400, 0.520), 0.01, 2.1),
    ("Core_C0",  "core", ( 0.08, 0.18, 0.52), ( 0.32, 0.52, 0.96), (0.98, 0.78, 0.96), 0.00, 2.8),
    ("Core_C1",  "core", ( 0.14, 0.24, 0.68), ( 0.58, 0.92, 1.56), (1.32, 0.96, 1.24), 0.02, 3.4),
    ("Core_C2",  "core", ( 0.18, 0.28, 0.82), ( 0.78, 1.38, 2.28), (1.58, 1.08, 1.38), 0.04, 4.1),
    ("Core_W1",  "core", (-0.12, 0.22, 0.48), (-0.72, 0.78, 0.82), (1.16, 0.86, 0.94), 0.02, 4.7),
    ("Core_E1",  "core", ( 0.22, 0.20, 0.52), ( 1.18, 0.80, 0.92), (1.26, 0.92, 1.04), 0.01, 5.3),
    ("Core_W2",  "core", (-0.22, 0.28, 0.56), (-1.75, 1.28, 1.04), (1.42, 0.98, 1.18), 0.06, 6.0),
    ("Core_E2",  "core", ( 0.30, 0.26, 0.62), ( 2.15, 1.25, 1.18), (1.52, 1.04, 1.26), 0.04, 6.6),
    ("Core_W3",  "core", (-0.30, 0.34, 0.66), (-2.95, 1.92, 1.26), (1.64, 1.10, 1.36), 0.10, 7.2),
    ("Core_E3",  "core", ( 0.36, 0.32, 0.72), ( 3.25, 1.85, 1.42), (1.72, 1.14, 1.42), 0.08, 7.9),
    ("Core_HiW", "core", (-0.14, 0.30, 0.88), (-1.25, 1.62, 2.08), (1.54, 1.06, 1.32), 0.08, 8.5),
    ("Core_HiE", "core", ( 0.24, 0.30, 0.92), ( 1.85, 1.58, 2.22), (1.62, 1.08, 1.38), 0.06, 9.1),
    ("Core_HiW2","core", (-0.26, 0.36, 0.96), (-2.65, 2.25, 2.38), (1.70, 1.14, 1.44), 0.12, 9.7),
    ("Core_HiE2","core", ( 0.32, 0.34, 1.00), ( 3.15, 2.20, 2.52), (1.78, 1.18, 1.48), 0.10, 10.3),
    ("Core_GndC","core", ( 0.06, 0.20, 0.34), ( 0.42, 0.72, 0.42), (1.28, 0.88, 0.64), 0.02, 10.9),
    ("Core_GndW","core", (-0.16, 0.24, 0.34), (-1.45, 1.05, 0.46), (1.42, 0.94, 0.68), 0.05, 11.5),
    ("Core_GndE","core", ( 0.26, 0.24, 0.36), ( 1.95, 1.02, 0.50), (1.50, 0.96, 0.72), 0.04, 12.1),
    ("Core_BkW", "core", (-0.20, 0.40, 0.75), (-1.60, 2.45, 1.62), (1.82, 1.24, 1.54), 0.12, 12.7),
    ("Core_BkE", "core", ( 0.28, 0.40, 0.78), ( 2.20, 2.40, 1.72), (1.88, 1.26, 1.58), 0.10, 13.3),
    ("Wisp_C0",  "wisp", ( 0.10, 0.22, 0.72), ( 0.52, 0.68, 1.38), (1.06, 0.82, 1.02), 0.01, 14.0),
    ("Wisp_TopC","wisp", ( 0.18, 0.30, 0.96), ( 0.75, 1.55, 2.86), (1.76, 1.12, 1.38), 0.06, 14.6),
    ("Wisp_TopW","wisp", (-0.16, 0.32, 0.92), (-1.45, 1.78, 2.68), (1.68, 1.08, 1.32), 0.10, 15.2),
    ("Wisp_TopE","wisp", ( 0.28, 0.32, 0.96), ( 2.35, 1.72, 2.82), (1.78, 1.12, 1.38), 0.08, 15.8),
    ("Wisp_W1",  "wisp", (-0.22, 0.26, 0.58), (-2.35, 1.38, 1.55), (1.58, 1.02, 1.22), 0.08, 16.4),
    ("Wisp_E1",  "wisp", ( 0.32, 0.26, 0.62), ( 2.95, 1.32, 1.72), (1.68, 1.06, 1.28), 0.06, 17.0),
    ("Wisp_W2",  "wisp", (-0.32, 0.36, 0.70), (-3.85, 2.35, 1.85), (1.85, 1.16, 1.42), 0.14, 17.6),
    ("Wisp_E2",  "wisp", ( 0.40, 0.34, 0.76), ( 4.15, 2.25, 2.02), (1.92, 1.18, 1.48), 0.12, 18.2),
    ("Wisp_LowW","wisp", (-0.18, 0.22, 0.32), (-2.45, 1.45, 0.54), (1.52, 0.96, 0.72), 0.09, 18.8),
    ("Wisp_LowE","wisp", ( 0.26, 0.22, 0.34), ( 2.85, 1.40, 0.58), (1.62, 0.98, 0.76), 0.07, 19.4),
)
