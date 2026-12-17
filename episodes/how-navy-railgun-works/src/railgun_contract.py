"""railgun_contract.py — Episode S2-25 `how-navy-railgun-works` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-navy-railgun-works"
AUDIO_VERSION = "v2_navy_railgun_30_5s"
FPS = 60
TOTAL_FRAMES = 1830
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_deck_steel": "Metal049A",
    "pbr_deck_nonskid": "Asphalt033",
    "pbr_shroud_titanium": "Metal009",
    "pbr_copper_rails": "Metal047A",
    "pbr_copper_polish": "Metal048A",
    "pbr_tungsten_dart": "Metal032",
    "pbr_armature_sled": "Metal051A",
    "pbr_armor_steel": "Metal038",
    "pbr_hull_plates": "MetalPlates013",
    "pbr_cap_floor": "anti_skid_tiles",
    "pbr_coastal_rock": "aerial_rocks_04",
}

# Canonical World Coordinates (Mode C Coastal Navy Proving Ground / Destroyer Deck; Deck Z=0, Camera on -Y looking +Y)
DECK_Z = 0.0
SEA_LEVEL_Z = -3.20
BARREL_Z = 2.10
BARREL_BREECH_X = -3.80
BARREL_MUZZLE_X = 4.80
BARREL_LEN_M = BARREL_MUZZLE_X - BARREL_BREECH_X  # 8.60 m full-scale 32-MJ naval EMRG barrel
RAIL_TOP_Z = 2.210   # Rail 1 (+X feed current -> B points +Y inside bore)
RAIL_BOT_Z = 1.990   # Rail 2 (-X return current -> B reinforces +Y inside bore; F = I*L x B = +X)
RAIL_GAP_M = 0.150
CAP_BANK_POS: tuple[float, float, float] = (-2.95, 0.0, -1.15)
BUSBAR_ENTRY_POS: tuple[float, float, float] = (-3.45, 0.0, 2.10)
ARMATURE_START_X = -3.05
MUZZLE_EXIT_POS: tuple[float, float, float] = (BARREL_MUZZLE_X, 0.0, BARREL_Z)
TARGET_PLATE_XS: tuple[float, float, float] = (33.40, 34.10, 34.80)
TARGET_CENTER_POS: tuple[float, float, float] = (34.10, 0.0, BARREL_Z)

# Verified Naval EMRG Physics (ONR 32-MJ Prototype)
STORED_ENERGY_MJ = 32.0
PEAK_CURRENT_MA = 4.5          # 3–5 million amps closed loop
MUZZLE_VELOCITY_MS = 2500.0    # > Mach 7 (> 2,400 m/s)
PROJECTILE_MASS_KG = 10.4      # Solid tungsten-alloy penetrator + conductive aluminum armature sled

BRAND_MARK = "EMRG // GOYAL S MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (1.85, -0.425, 2.10)

# 4 Cinematic Beats (60 fps, 1830 frames = 30.50 s — crisp supersonic impact finale, ZERO dead tail)
BEATS: dict[str, tuple[int, int]] = {
    "B1_RAILGUN_SHROUD_HOOK": (1, 252),
    "B2_CAPACITOR_CURRENT_LOOP": (253, 914),
    "B3_MAGNETIC_LORENTZ_LAUNCH": (915, 1332),
    "B4_MACH7_PLASMA_ARMOR_PAYOFF": (1333, 1830),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_destroyer_railgun_macro_hook", 1, 126),
    ("1b_titanium_shroud_cnc_cutaway", 127, 252),
    ("2a_below_deck_capacitor_surge", 253, 474),
    ("2b_armature_sled_tungsten_dart", 475, 664),
    ("2c_return_rail_closed_circuit", 665, 914),
    ("3a_cyan_violet_magnetic_rings", 915, 1122),
    ("3b_lorentz_force_2500ms_launch", 1123, 1332),
    ("4a_mach7_plasma_muzzle_exit", 1333, 1746),
    ("4b_triple_steel_armor_punch", 1747, 1830),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (126, 252, 474, 664, 914, 1122, 1332, 1746)

# Frame-Accurate Event Dictionary (Locked +/- 0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "barrel_lock_hum": 31,         # "railgun" (f=31..63) -> destroyer EMRG barrel turret hum & lock
    "cutaway_open": 128,           # "past Mach seven" (f=128..183) -> CNC titanium shroud slices open
    "cap_charge_whine": 259,       # "Giant capacitor" (f=259..315) -> 32-MJ capacitor bank whine climbs
    "contactor_slam": 332,         # "dump" (f=332..346) -> heavy copper busbar contactor slams shut
    "current_rail1_surge": 346,    # "millions of amps" (f=346..396) -> 4.5-MA cyan current surges down Rail 1
    "armature_arc_jump": 506,      # "jumps" (f=506..521) -> plasma bridge arcs across conductive aluminum sled
    "return_rail_complete": 721,   # "races" (f=721..745) -> return current races back along parallel Rail 2
    "magnetic_rings_ignite": 969,  # "crushing" (f=969..993) -> cyan-violet circular B-field rings erupt
    "bgm_silence_start": 1219,     # 20.317s exact start of 300ms (18f) 0.00000 digital silence on "force"
    "bgm_resume": 1237,            # 20.617s exact 300.0ms resume right on "rockets" & Lorentz launch!
    "lorentz_launch_slam": 1237,   # "rockets" (f=1237..1258) -> F = I x B slams dart down barrel at 2,500 m/s
    "cutaway_close": 1326,         # Post-"barrel" (f=1319) -> titanium shroud seals 100% before exterior blast
    "mach7_plasma_crack": 1338,    # "Screaming" (f=1338..1365) -> Mach-7 incandescent railgun muzzle plasma crack
    "plasma_flash_peak": 1541,     # "flash" (f=1541..1562) -> vaporized copper/air plasma plume & shock cone
    "armor_plate1_punch": 1788,    # "away" (29.80s) -> Mach-7 tungsten dart slams through Steel Plate A-1!
    "armor_plate2_punch": 1794,    # +100ms (29.90s) -> blistering supersonic breach through Steel Plate A-2!
    "armor_plate3_punch": 1800,    # 30.00s exact VO finish -> blinding molten shockwave punch out Steel Plate A-3!
}

# Exact Director-Approved Verbatim Script (94 words, 30.50 s, en-US-BrianNeural, uniform rate=+8%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_mach7_hook", "start_s": 0.06, "max_end_s": 4.22, "rate": "+8%",
     "text": "A Navy railgun launches solid metal past Mach seven with zero gunpowder."},
    {"id": "s2_capacitor_dump", "start_s": 4.30, "max_end_s": 7.90, "rate": "+8%",
     "text": "Giant capacitor banks dump millions of amps down one copper rail."},
    {"id": "s3_armature_sled", "start_s": 7.98, "max_end_s": 11.06, "rate": "+8%",
     "text": "That current jumps across a metal sled locked behind a heavy dart."},
    {"id": "s4_return_rail", "start_s": 11.14, "max_end_s": 15.26, "rate": "+8%",
     "text": "Then electricity races back down a second parallel rail, completing the circuit."},
    {"id": "s5_magnetic_field", "start_s": 15.34, "max_end_s": 18.68, "rate": "+8%",
     "text": "That loop traps a crushing magnetic field right between both rails."},
    {"id": "s6_lorentz_launch", "start_s": 18.78, "max_end_s": 22.18, "rate": "+8%",
     "text": "That magnetic push, the Lorentz force, rockets the dart down the barrel."},
    {"id": "s7_mach7_plasma", "start_s": 22.28, "max_end_s": 26.86, "rate": "+8%",
     "text": "Screaming out past Mach seven, vaporized rail metal and crushed air flash into plasma."},
    {"id": "s8_steel_armor", "start_s": 26.96, "max_end_s": 30.24, "rate": "+8%",
     "text": "Pure kinetic speed punches clean through steel armor miles away."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 9 QA Hero Frames covering all 4 beats & every subshot (1A, 1B, 2A, 2B, 2C, 3A, 3B, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (54, 186, 354, 540, 792, 1020, 1266, 1380, 1800)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cutaway_state(f: float) -> float:
    """Smooth CNC titanium shroud cutaway factor [0..1]; 100% sealed before Beat 4 plasma launch."""
    f_op, f_cl = float(EV["cutaway_open"]), float(EV["cutaway_close"])
    return smoothstep(f_op, f_op + 26.0, f) * (1.0 - smoothstep(f_cl - 26.0, f_cl, f))


def electrical_circuit_state(f: float) -> dict[str, float]:
    """Capacitor charge glow, Rail 1 (+X) surge, armature arc bridge, Rail 2 (-X) return, and B-field rings."""
    cap = smoothstep(float(EV["cap_charge_whine"]) - 12.0, float(EV["contactor_slam"]) + 10.0, f)
    r1 = smoothstep(float(EV["contactor_slam"]), float(EV["current_rail1_surge"]) + 36.0, f)
    arm = smoothstep(float(EV["armature_arc_jump"]) - 8.0, float(EV["armature_arc_jump"]) + 28.0, f)
    r2 = smoothstep(float(EV["return_rail_complete"]), float(EV["return_rail_complete"]) + 36.0, f)
    bfield = smoothstep(float(EV["magnetic_rings_ignite"]) - 12.0, float(EV["magnetic_rings_ignite"]) + 42.0, f)
    decay = 1.0 - smoothstep(float(EV["mach7_plasma_crack"]) + 40.0, float(EV["mach7_plasma_crack"]) + 130.0, f)
    return {
        "cap_glow": cap * decay,
        "rail1_current": r1 * decay,
        "armature_arc": arm * decay,
        "rail2_current": r2 * decay,
        "bfield_rings": bfield * decay,
        "lorentz_arrows": smoothstep(float(EV["lorentz_launch_slam"]) - 4.0, float(EV["lorentz_launch_slam"]) + 16.0, f) * decay,
    }


DART_NOSE_OFFSET = 0.67  # Distance from dart_root X to tungsten penetrator nose tip (+X)


def projectile_kinematics(f: float) -> dict[str, float]:
    """Deterministic dart & conductive sled X position (m), Mach speed, sabot split, and plasma plume factor."""
    f_lnc = float(EV["lorentz_launch_slam"])
    f_exit = float(EV["mach7_plasma_crack"])
    f_p1, f_p2, f_p3 = float(EV["armor_plate1_punch"]), float(EV["armor_plate2_punch"]), float(EV["armor_plate3_punch"])
    if f < f_lnc:
        return {"dart_x": ARMATURE_START_X, "sled_x": ARMATURE_START_X - 0.14, "mach": 0.0, "sabot_sep_m": 0.0, "plasma": 0.0}
    if f <= f_exit:
        u = clamp((f - f_lnc) / max(1.0, f_exit - f_lnc), 0.0, 1.0)
        x = lerp(ARMATURE_START_X, BARREL_MUZZLE_X, u ** 1.65)
        return {"dart_x": x, "sled_x": x - 0.14, "mach": 7.3 * (u ** 1.25), "sabot_sep_m": 0.0, "plasma": smoothstep(0.68, 1.0, u)}
    # Blistering supersonic 3-plate punch right at VO end: bursts 0.59m past Plate A-3 plume by f=1800!
    f_tele_end = f_exit + 72.0  # f=1410 -> preserves locked 70mm telephoto framing at f=1380 (dart_x=7.25m)!
    x_tele_end = 9.00
    x_p1 = TARGET_PLATE_XS[0] - 0.050 - DART_NOSE_OFFSET + 0.30  # 32.98m @ f=1788
    x_p2 = TARGET_PLATE_XS[1] - 0.050 - DART_NOSE_OFFSET + 0.65  # 34.03m @ f=1794
    x_p3 = TARGET_PLATE_XS[2] + 0.50                             # 35.30m @ f=1800 (nose=35.97m -> +0.59m past plume3!)
    if f <= f_tele_end:
        x = lerp(BARREL_MUZZLE_X, x_tele_end, clamp((f - f_exit) / max(1.0, f_tele_end - f_exit), 0.0, 1.0))
    elif f <= f_p1:
        u_bay = clamp((f - f_tele_end) / max(1.0, f_p1 - f_tele_end), 0.0, 1.0)
        x = lerp(x_tele_end, x_p1, u_bay ** 1.55)
    elif f <= f_p2:
        x = lerp(x_p1, x_p2, clamp((f - f_p1) / max(1.0, f_p2 - f_p1), 0.0, 1.0))
    elif f <= f_p3:
        x = lerp(x_p2, x_p3, clamp((f - f_p2) / max(1.0, f_p3 - f_p2), 0.0, 1.0))
    else:
        x = lerp(x_p3, 41.20, clamp((f - f_p3) / max(1.0, float(TOTAL_FRAMES) - f_p3), 0.0, 1.0))
    sabot_sep = 0.46 * smoothstep(f_exit + 3.0, f_exit + 50.0, f)
    plume = smoothstep(f_exit - 2.0, f_exit + 10.0, f) * (1.0 - smoothstep(f_exit + 65.0, f_exit + 180.0, f))
    mach = 7.3 - 0.8 * smoothstep(f_p1, f_p3 + 12.0, f)
    return {"dart_x": x, "sled_x": min(BARREL_MUZZLE_X + 1.8, x - 0.14 - 0.8 * sabot_sep), "mach": mach, "sabot_sep_m": sabot_sep, "plasma": plume}


def armor_penetration_state(f: float) -> dict[str, float]:
    """Blistering supersonic hole-punch & white-hot spark burst across all 3 stacked RHA steel armor plates."""
    out: dict[str, float] = {}
    for idx, key in enumerate(("armor_plate1_punch", "armor_plate2_punch", "armor_plate3_punch"), start=1):
        fp = float(EV[key])
        out[f"plate{idx}_breach"] = smoothstep(fp - 2.0, fp + 4.0, f)
        out[f"plate{idx}_sparks"] = smoothstep(fp - 1.0, fp + 2.0, f) * (1.0 - smoothstep(fp + 18.0, fp + 52.0, f))
    return out

# Authoritative 9:16 camera poses & hero focus AABBs live in `cinema_camera.py` (single SSOT).
