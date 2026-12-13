"""rocket_contract.py — Episode S2-28 `how-rocket-engine-works-space` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

from typing import Any

EPISODE_SLUG = "how-rocket-engine-works-space"
AUDIO_VERSION = "v1_rocket_space_32p5s"
FPS = 60
TOTAL_FRAMES = 1950
DURATION_S = TOTAL_FRAMES / FPS  # 32.50 s exact (780 exact frames @ 24fps)
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_space_key": "studio_small_09",
    "hdri_macro_spec": "studio_small_08",
    "pbr_fairing_white": "PaintedMetal004",
    "pbr_fairing_coat": "PaintedMetal006",
    "pbr_hull_plates": "MetalPlates013",
    "pbr_intertank_rib": "painted_metal_shutter",
    "pbr_tank_aluminum": "Metal051A",
    "pbr_turbopump_steel": "Metal038",
    "pbr_cnc_bevel": "Metal049A",
    "pbr_bell_inconel": "Metal046A",
    "pbr_bell_weathered": "Metal046B",
    "pbr_titanium_alloy": "Metal032",
    "pbr_chamber_copper": "Metal057A",
    "pbr_manifold_copper": "Metal047A",
    "pbr_mli_gold": "Foil002",
    "pbr_gold_fittings": "Metal048A",
    "pbr_cryo_frost": "Snow010A",
    "pbr_cryo_ice": "Ice003",
    "pbr_cryo_seals": "Rubber001",
    "pbr_flexhose": "Fabric018",
}

# Canonical World Coordinates (Mode D Deep Orbital Space `#020202`; Rocket vertical +Z; Camera on -Y looking +Y)
R_HULL = 1.15
BELL_EXIT_Z = -3.40
BELL_EXIT_R = 0.92
THROAT_Z = -1.65
THROAT_R = 0.21
CHAMBER_CENTER_Z = -1.10
CHAMBER_DOME_Z = -0.65
INJECTOR_Z = -0.72
CHAMBER_R = 0.48
TURBOPUMP_Z = -0.15
FUEL_PUMP_POS: tuple[float, float, float] = (-0.58, 0.0, TURBOPUMP_Z)
LOX_PUMP_POS: tuple[float, float, float] = (0.58, 0.0, TURBOPUMP_Z)
INTERTANK_Z = 0.45
LOX_TANK_Z: tuple[float, float] = (0.75, 2.55)
FUEL_TANK_Z: tuple[float, float] = (2.85, 4.45)
FAIRING_TOP_Z = 5.00
JET_REF_POS: tuple[float, float, float] = (-2.05, 0.90, 0.15)

# Earth Curvature & 1.018x Fresnel Thin Blue Atmospheric Horizon
EARTH_CENTER: tuple[float, float, float] = (0.0, 260.0, -495.0)
EARTH_RADIUS = 520.0
ATMOSPHERE_SCALE = 1.018
ATMOSPHERE_RADIUS = EARTH_RADIUS * ATMOSPHERE_SCALE

# Verified Liquid Cryogenic Rocket Physics (RP-1/CH4 + LOX Vacuum Stage)
LOX_TEMP_C = -183.0             # Cryogenic liquid oxygen boiling point
CHAMBER_TEMP_C = 3300.0         # Pressurized combustion chamber temperature (> 3,000 C)
CHAMBER_PRESSURE_BAR = 100.0    # ~100 bar (1,450 psi) high-pressure chamber
TURBOPUMP_RPM = 36000.0         # High-speed dual propellant turbopumps
EXHAUST_SPEED_MPH = 7400.0      # > 7,000 mph (> 3,100+ m/s) supersonic vacuum plume

# Official Channel Branding (100% physical in-world stencil on white upper-stage tank fairing; ZERO 2D overlay)
BRAND_MARK = "ORBITAL // GOYAL S MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (0.0, -1.16, 3.65)

# 4 Cinematic Beats (60 fps, 1950 frames = 32.50 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_ORBITAL_VACUUM_HOOK": (1, 212),
    "B2_CRYO_TANKS_TURBOPUMPS": (213, 964),
    "B3_CHAMBER_THROAT_NOZZLE": (965, 1450),
    "B4_VACUUM_RECOIL_PAYOFF": (1451, 1950),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_orbital_bell_vacuum_hook", 1, 109),
    ("1b_jet_starve_and_hull_cutaway", 110, 212),
    ("2a_twin_cryo_fuel_lox_tanks", 213, 461),
    ("2b_minus183c_lox_frost_macro", 462, 718),
    ("2c_turbopumps_36000rpm_blast", 719, 964),
    ("3a_3300c_chamber_hourglass_throat", 965, 1223),
    ("3b_newton_push_flared_bell_7000mph", 1224, 1450),
    ("4a_recoil_exhaust_vacuum_stream", 1451, 1674),
    ("4b_earth_horizon_orbital_acceleration", 1675, 1950),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (212, 718, 964, 1450)

# Frame-Accurate Event Dictionary (Locked +/- 0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "orbital_hum_start": 4,        # "Jet" (f=4..23) -> deep orbital hull hum & glowing vacuum bell opening
    "jet_choke_flameout": 110,     # "choke" (f=110..128) -> air-breathing jet turbine starves dark in empty space
    "cutaway_open": 217,           # "Instead" (f=217..246) -> CNC white fairing slices open revealing twin tanks
    "cryo_valve_hiss": 351,        # "freezing" (f=351..376) -> cryogenic manifold valve hiss & twin propellant flow
    "lox_frost_boil": 466,         # "Chilled" (f=466..484) -> -183C icy-blue liquid oxygen frost & boil shimmer
    "turbopump_spool": 722,        # "High-speed" (f=722..755) -> twin 36,000 RPM silver turbopumps spool screaming up
    "injector_mix_rush": 790,      # "blast" (f=790..809) -> LOX + fuel spray blast through injector into chamber
    "chamber_ignite_3300c": 969,   # "Burning" (f=969..987) -> >3,000C AgX molten amber-gold combustion chamber roar
    "throat_choke_squeeze": 1110,  # "squeezes" (f=1110..1139) -> hourglass de Laval choke & unbalanced upward dome push
    "bgm_silence_start": 1224,     # 20.400s exact start of 300ms (18f) 0.00000 digital silence on "Then it"
    "bgm_resume": 1242,            # 20.700s exact 300.0ms resume right on "expands" & supersonic bell thrust kick!
    "bell_supersonic_kick": 1242,  # "expands" (f=1242..1269) -> flared bell nozzle accelerates plume past 7,000 mph
    "cutaway_close": 1446,         # Post-"hour" (f=1445) -> CNC fairing seals 100% cleanly before exterior payoff
    "newton_recoil_surge": 1456,   # "Throwing" (f=1456..1479) -> wide vacuum recoil surge driving spacecraft forward
    "vacuum_peak_thrust": 1678,    # "With" (f=1678..1690) -> zero outside air backpressure across Earth's horizon!
}

# Exact Director-Approved Verbatim Spoken Script (93 words, en-US-BrianNeural, uniform rate=+10%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_jet_choke_hook", "start_s": 0.06, "max_end_s": 3.52, "rate": "+10%",
     "text": "Jet engines breathe sky air, so they choke instantly in empty space."},
    {"id": "s2_fuel_lox_onboard", "start_s": 3.60, "max_end_s": 7.68, "rate": "+10%",
     "text": "Instead, rockets haul both liquid fuel and freezing liquid oxygen onboard."},
    {"id": "s3_cryo_183c_tanks", "start_s": 7.76, "max_end_s": 11.94, "rate": "+10%",
     "text": "Chilled to minus one hundred eighty-three Celsius, that oxygen fills massive tanks."},
    {"id": "s4_turbopumps_chamber", "start_s": 12.02, "max_end_s": 16.05, "rate": "+10%",
     "text": "High-speed turbopumps blast both liquids into a pressurized combustion chamber."},
    {"id": "s5_3000c_hourglass", "start_s": 16.14, "max_end_s": 20.22, "rate": "+10%",
     "text": "Burning past three thousand degrees, blazing gas squeezes through an hourglass throat."},
    {"id": "s6_flared_bell_7000mph", "start_s": 20.38, "max_end_s": 24.16, "rate": "+10%",
     "text": "Then it expands through a flared bell nozzle past seven thousand miles per hour."},
    {"id": "s7_newton_recoil", "start_s": 24.26, "max_end_s": 27.86, "rate": "+10%",
     "text": "Throwing heavy exhaust backward drives the rocket forward by pure recoil."},
    {"id": "s8_better_in_vacuum", "start_s": 27.96, "max_end_s": 31.26, "rate": "+10%",
     "text": "With zero outside air, it actually works even better in vacuum."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 9 QA Hero Frames covering all 4 beats & every subshot (1A, 1B, 2A, 2B, 2C, 3A, 3B, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (48, 156, 360, 560, 816, 1116, 1308, 1560, 1830)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cutaway_state(f: float) -> float:
    """Smooth CNC metallic fairing & chamber cutaway [0..1]; 100% sealed before Beat 4 vacuum recoil payoff."""
    f_op, f_cl = float(EV["cutaway_open"]), float(EV["cutaway_close"])
    return smoothstep(f_op, f_op + 28.0, f) * (1.0 - smoothstep(f_cl - 26.0, f_cl, f))


def propulsion_state(f: float) -> dict[str, float]:
    """Deterministic cryogenic flow, turbopump spin, 3,300C chamber burn, Newton pressure push, and vacuum plume."""
    jet_starve = smoothstep(float(EV["jet_choke_flameout"]) - 6.0, float(EV["jet_choke_flameout"]) + 28.0, f)
    cryo_flow = smoothstep(float(EV["cryo_valve_hiss"]) - 10.0, float(EV["cryo_valve_hiss"]) + 40.0, f)
    pump_rpm_n = smoothstep(float(EV["turbopump_spool"]) - 12.0, float(EV["turbopump_spool"]) + 48.0, f)
    injector = smoothstep(float(EV["injector_mix_rush"]) - 8.0, float(EV["injector_mix_rush"]) + 32.0, f)
    chamber_fire = smoothstep(float(EV["chamber_ignite_3300c"]) - 8.0, float(EV["chamber_ignite_3300c"]) + 26.0, f)
    throat_choke = smoothstep(float(EV["throat_choke_squeeze"]) - 10.0, float(EV["throat_choke_squeeze"]) + 26.0, f)
    bell_expand = smoothstep(float(EV["bell_supersonic_kick"]) - 4.0, float(EV["bell_supersonic_kick"]) + 20.0, f)
    recoil_push = smoothstep(float(EV["newton_recoil_surge"]) - 6.0, float(EV["newton_recoil_surge"]) + 30.0, f)
    hook_plume = 0.72 * (1.0 - smoothstep(float(EV["cutaway_open"]) - 10.0, float(EV["cutaway_open"]) + 32.0, f))
    plume_power = max(hook_plume, 0.35 * chamber_fire + 0.65 * bell_expand + 0.20 * recoil_push)
    return {
        "jet_flameout": jet_starve,
        "cryo_flow": cryo_flow,
        "turbopump_rpm_norm": pump_rpm_n,
        "turbopump_angle_rad": (f / float(FPS)) * 38.0 * (0.20 + 0.80 * pump_rpm_n),
        "injector_spray": injector,
        "chamber_burn": chamber_fire,
        "throat_choke": throat_choke,
        "newton_dome_push": max(throat_choke * 0.75, bell_expand),
        "bell_supersonic": bell_expand,
        "plume_power": clamp(plume_power, 0.0, 1.2),
    }


def rocket_orbital_offset(f: float) -> tuple[float, float, float]:
    """Smooth upward +Z/+X orbital acceleration across Earth's glowing blue horizon during Beat 4 payoff."""
    f0 = float(EV["newton_recoil_surge"])
    if f <= f0:
        return (0.0, 0.0, 0.0)
    u = clamp((f - f0) / max(1.0, float(TOTAL_FRAMES) - f0), 0.0, 1.0)
    return (1.60 * (u * u), 0.0, 6.20 * (u * u))


def rocket_orbital_bank_deg(f: float) -> tuple[float, float, float]:
    """Beat-4B orbital banking attitude `(rx_deg, ry_deg, rz_deg)`: pitches ~22 deg toward +X across sunlit Earth limb."""
    u = smoothstep(1645.0, 1785.0, float(f))
    return (0.0, 22.0 * u, -16.0 * u)

