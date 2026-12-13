"""torpedo_contract.py — Episode #08 `how-torpedo-sinks-ship` Pure-Python SSOT (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-torpedo-sinks-ship"
AUDIO_VERSION = "v1_torpedo_sinks_ship_32s"
FPS = 60
TOTAL_FRAMES = 1920
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "destroyer_glb": "destroyer_hull_real.glb",
    "hdri_surface": "kloppenheim_06_puresky",
    "pbr_torpedo_hull": "PaintedMetal006",
    "pbr_ship_armor": "MetalPlates013",
    "pbr_keel_red": "rusty_painted_metal",
    "pbr_seabed": "aerial_rocks_04",
}

# Canonical World Coordinates (Waterline Z=0.0m, Destroyer X=-77.5..+77.5m, Camera at -Y looking +Y)
WATERLINE_Z, SEABED_Z = 0.0, -165.0
SHIP_LEN_M, SHIP_BEAM_M, SHIP_KEEL_Z, SHIP_DECK_Z = 155.0, 16.6, -7.12, 5.50
SHIP_FRACTURE_X = 0.0
TORPEDO_LEN_M, TORPEDO_DIAM_M, TORPEDO_RADIUS_M = 5.79, 0.533, 0.2665
TORPEDO_START_X, TORPEDO_APPROACH_Z, TORPEDO_DET_Z = -30.0, -8.05, -10.50
DET_POS = (0.0, 0.0, TORPEDO_DET_Z)  # 3.38m open water directly beneath amidships steel keel
BUBBLE_MAX_RADIUS_M = 10.60
BRAND_MARK, BRAND_LOCAL_POS = "GOYAL S MO MK-48", (-0.15, -0.268, 0.02)

# 4 Cinematic Beats (60 fps, 1920 frames = 32.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_DIVE_MAGNETIC_FUSE": (1, 660),
    "B2_BLAST_BUBBLE_HEAVE": (661, 1092),
    "B3_COLLAPSE_WATER_HAMMER": (1093, 1554),
    "B4_SPINE_SNAP_SINK": (1555, 1920),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_torpedo_under_keel_dive", 1, 395),
    ("2_magnetic_fuse_nose_cutaway", 396, 660),
    ("3_under_keel_blast_bubble_heave", 661, 1092),
    ("4_hydrostatic_collapse_water_hammer", 1093, 1554),
    ("5_steel_spine_snap_v_sink", 1555, 1920),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (660, 1554)

# Frame-Accurate Event Dictionary (Synced +/- 1f to Voice & Foley — DO NOT SHIFT)
EV: dict[str, int] = {
    "torpedo_approach": 18,
    "sonar_ping_1": 96,
    "torpedo_dive": 244,
    "nose_cutaway_open": 396,
    "magnetic_flux_lock": 454,
    "sonar_ping_2": 578,
    "nose_cutaway_close": 636,
    "warhead_detonate": 772,
    "bubble_expand": 881,
    "bubble_heave_peak": 976,
    "hydrostatic_crush": 1147,
    "bgm_silence_start": 1334,
    "bgm_resume": 1352,
    "water_hammer_jet": 1352,
    "hull_whip_impact": 1454,
    "keel_yield_groan": 1625,
    "keel_snap": 1704,
    "ocean_plunge": 1810,
}

# Exact Director-Approved Verbatim Voiceover (96 words, en-US-BrianNeural @ +5%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_no_side_hit", "start_s": 0.06, "max_end_s": 3.38, "rate": "+5%",
     "text": "A modern torpedo never even hits a warship's armored side."},
    {"id": "s2_dives_underneath", "start_s": 3.42, "max_end_s": 6.50, "rate": "+5%",
     "text": "Instead, it dives right underneath without ever touching the hull."},
    {"id": "s3_magnetic_fuse", "start_s": 6.58, "max_end_s": 10.90, "rate": "+5%",
     "text": "Inside its nose, a magnetic fuse senses the massive steel keel passing overhead."},
    {"id": "s4_open_water_blast", "start_s": 11.02, "max_end_s": 14.34, "rate": "+5%",
     "text": "Directly beneath the middle, its warhead explodes in open water."},
    {"id": "s5_gas_bubble_heave", "start_s": 14.44, "max_end_s": 18.08, "rate": "+5%",
     "text": "That blast creates a gigantic gas bubble, heaving the ship's center upward."},
    {"id": "s6_hydrostatic_void", "start_s": 18.22, "max_end_s": 22.18, "rate": "+5%",
     "text": "A second later, crushing ocean pressure collapses that bubble into a void."},
    {"id": "s7_water_hammer_whip", "start_s": 22.52, "max_end_s": 25.80, "rate": "+5%",
     "text": "Water blasts upward like a hammer, whipping the heavy hull violently."},
    {"id": "s8_steel_spine_snaps", "start_s": 25.92, "max_end_s": 29.74, "rate": "+5%",
     "text": "Bent past its limit, the giant ship's steel spine snaps clean in half."},
    {"id": "s9_ocean_finishes", "start_s": 29.96, "max_end_s": 31.42, "rate": "+5%",
     "text": "The ocean finishes the rest."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (96, 270, 495, 785, 975, 1290, 1440, 1700, 1740, 1840)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def torpedo_pose(f: float) -> dict[str, Any]:
    """Mk 48 ADCAP trajectory: cruises beneath armored side -> dives cleanly under keel -> amidships blast."""
    det_f = float(EV["warhead_detonate"])
    if f > det_f + 2.0:
        return {"visible": False, "loc": DET_POS, "pitch_rad": 0.0, "prop_rot_rad": f * 0.65}
    u = clamp((f - 1.0) / (det_f - 1.0), 0.0, 1.0)
    x = lerp(TORPEDO_START_X, 0.0, 0.25 * u + 0.75 * smoothstep(0.0, 1.0, u))
    dive_u = smoothstep(170.0, 445.0, f)
    z = lerp(TORPEDO_APPROACH_Z, TORPEDO_DET_Z, dive_u)
    pitch_deg = -14.5 * math.sin(math.pi * dive_u) * (1.0 - 0.12 * dive_u)
    return {
        "visible": True,
        "loc": (x, 0.0, z),
        "pitch_rad": math.radians(pitch_deg),
        "prop_rot_rad": (f / float(FPS)) * 42.0,
    }


def nose_cutaway_open(f: float) -> float:
    """Solid CNC nose cutaway reveal [0..1] for magnetic fuse; 100% sealed before warhead detonation."""
    if f < 388.0 or f > 654.0:
        return 0.0
    if f <= 430.0:
        return smoothstep(388.0, 430.0, f)
    if f <= 622.0:
        return 1.0
    return 1.0 - smoothstep(622.0, 654.0, f)


def magnetic_flux_strength(f: float) -> float:
    """Induced ferromagnetic keel-sensing field pulse [0..1] peaking as Mk-48 passes beneath amidships."""
    if f < 410.0 or f > float(EV["warhead_detonate"]):
        return 0.0
    rise = smoothstep(410.0, 490.0, f)
    lock_boost = 0.72 + 0.28 * smoothstep(490.0, 740.0, f)
    pulse = 0.88 + 0.12 * math.sin((f - 410.0) * 0.24)
    return clamp(rise * lock_boost * pulse, 0.0, 1.0)


def detonation_flash_intensity(f: float) -> float:
    """Incandescent PBXN-103 subsea detonation flash [0..1] centered on EV['warhead_detonate']."""
    det_f = float(EV["warhead_detonate"])
    if f < det_f - 1.0 or f > det_f + 95.0:
        return 0.0
    if f <= det_f + 4.0:
        return smoothstep(det_f - 1.0, det_f + 4.0, f)
    return math.exp(-2.8 * ((f - (det_f + 4.0)) / 91.0))


def keel_stress_glow(f: float) -> float:
    """Diegetic warm amber-gold keel stress pulse [0..1] ONLY during hogging, whipping, and snapping."""
    hog = 0.65 * smoothstep(900.0, 976.0, f) * (1.0 - smoothstep(1010.0, 1110.0, f))
    whip = 0.85 * smoothstep(1380.0, 1460.0, f) * (1.0 - smoothstep(1530.0, 1610.0, f))
    snap = 1.00 * smoothstep(1620.0, 1708.0, f) * (1.0 - 0.55 * smoothstep(1760.0, 1920.0, f))
    return clamp(max(hog, whip, snap), 0.0, 1.0)


def gas_bubble_state(f: float) -> dict[str, Any]:
    """Under-keel superheated gas cavity: rapid expansion pressing keel -> large coupled toroid collapse."""
    det_f = float(EV["warhead_detonate"])
    peak_f = float(EV["bubble_heave_peak"])
    void_f = float(EV["water_hammer_jet"])
    if f < det_f:
        return {"visible": False, "center": DET_POS, "radius_m": 0.2, "oblate_z": 1.0, "collapse_u": 0.0, "glow": 0.0}
    if f <= peak_f:
        u = clamp((f - det_f) / max(1.0, peak_f - det_f), 0.0, 1.0)
        r = lerp(1.2, BUBBLE_MAX_RADIUS_M, 1.0 - (1.0 - u) ** 2.2)
        cz = lerp(TORPEDO_DET_Z, -11.60, smoothstep(0.0, 1.0, u))
        return {"visible": True, "center": (0.0, 0.0, cz), "radius_m": r, "oblate_z": lerp(1.0, 0.84, u),
                "collapse_u": 0.0, "glow": clamp(1.0 - 0.55 * u, 0.35, 1.0)}
    if f <= void_f:
        u = clamp((f - peak_f) / max(1.0, void_f - peak_f), 0.0, 1.0)
        cu = smoothstep(0.10, 1.0, u)
        r = lerp(BUBBLE_MAX_RADIUS_M, 6.40, cu ** 1.25)
        cz = lerp(-11.60, -11.00, cu)
        return {"visible": True, "center": (0.0, 0.0, cz), "radius_m": r, "oblate_z": lerp(0.84, 0.68, cu),
                "collapse_u": cu, "glow": lerp(0.45, 0.18, cu)}
    u2 = clamp((f - void_f) / 180.0, 0.0, 1.0)
    r = lerp(6.40, 7.20, smoothstep(0.0, 0.30, u2)) * (1.0 - 0.92 * smoothstep(0.35, 0.85, u2))
    cz = lerp(-11.00, -8.20, u2)
    return {"visible": f <= 1410.0, "center": (0.0, 0.0, cz), "radius_m": max(0.4, r), "oblate_z": 0.68,
            "collapse_u": 1.0, "glow": 0.10 * (1.0 - u2)}


def water_hammer_jet_state(f: float) -> dict[str, Any]:
    """Supersonic upward hydrostatic water-hammer column blasting straight into amidships keel (f=1348..1640)."""
    j0 = float(EV["water_hammer_jet"])
    if f < j0 - 4.0 or f > 1640.0:
        return {"visible": False, "base_z": -16.8, "tip_z": -16.8, "radius_m": 1.4, "intensity": 0.0}
    u_shoot = smoothstep(j0 - 4.0, j0 + 78.0, f)
    fade = 1.0 - smoothstep(1520.0, 1640.0, f)
    tip_z = lerp(-16.0, -5.8, 1.0 - (1.0 - u_shoot) ** 2.3)
    rad = lerp(2.35, 1.85, u_shoot) * (0.75 + 0.25 * fade)
    return {"visible": True, "base_z": -16.8, "tip_z": tip_z, "radius_m": rad, "intensity": clamp(u_shoot * fade, 0.0, 1.0)}


def ship_hull_state(f: float) -> dict[str, Any]:
    """Elastic hog/sag (f<1704) -> seamless zero-pop amidships keel snap (f=1704) -> dramatic 14..23deg V-jackknife plunge."""
    det_f, peak_f = float(EV["warhead_detonate"]), float(EV["bubble_heave_peak"])
    jet_f, whip_f, snap_f = float(EV["water_hammer_jet"]), float(EV["hull_whip_impact"]), float(EV["keel_snap"])
    if f < det_f:
        bob = 0.08 * math.sin(f * 0.035)
        return {"heave_z": bob, "hog_u": 0.0, "sag_u": 0.0, "hog_sag_deg": 0.0, "fractured": False,
                "bow_loc": (0.0, 0.0, bob), "bow_pitch_rad": 0.0,
                "stern_loc": (0.0, 0.0, bob), "stern_pitch_rad": 0.0}
    if f < snap_f:
        hog_u = smoothstep(det_f + 8.0, peak_f, f) * (1.0 - smoothstep(peak_f + 60.0, jet_f - 40.0, f))
        sag_u = smoothstep(peak_f + 160.0, whip_f + 24.0, f) * (0.76 + 0.24 * smoothstep(whip_f + 24.0, snap_f - 4.0, f))
        whip_osc = 0.20 * math.sin((f - jet_f) * 0.16) * smoothstep(jet_f, jet_f + 22.0, f) * math.exp(-max(0.0, f - whip_f) / 90.0)
        settle = smoothstep(1460.0, snap_f - 2.0, f)
        heave_z = 2.60 * hog_u - 0.90 * sag_u - 1.30 * settle + 0.85 * whip_osc
        sag_eff = clamp(sag_u + whip_osc * 0.30, 0.0, 1.05)
        # Keep snapped roots pre-aligned to intact midships keel hinge (heave_z - 3.80*sag_eff)
        hinge_z = heave_z - 3.80 * sag_eff
        return {"heave_z": heave_z, "hog_u": clamp(hog_u, 0.0, 1.0), "sag_u": sag_eff,
                "hog_sag_deg": 6.5 * hog_u - 9.5 * sag_eff, "fractured": False,
                "bow_loc": (0.0, 0.0, hinge_z), "bow_pitch_rad": math.radians(9.5 * sag_eff),
                "stern_loc": (0.0, 0.0, hinge_z), "stern_pitch_rad": -math.radians(9.5 * sag_eff)}
    # Seamless snap at f=1704: starts at exact f=1703 midships Z (-6.00m) & 9.5deg V-bend, then snaps into 14.3->21.8->23deg V-plunge!
    u = clamp((f - snap_f) / max(1.0, float(TOTAL_FRAMES) - snap_f), 0.0, 1.0)
    u_snap = 1.0 - (1.0 - u) ** 2.4
    sink_z = -6.00 - 7.80 * (u ** 1.05)
    gap_x = 0.22 + 8.80 * (u ** 0.68)
    pitch = math.radians(lerp(9.5, 23.0, u_snap))
    return {
        "heave_z": sink_z, "hog_u": 0.0, "sag_u": 1.0, "hog_sag_deg": -lerp(9.5, 23.0, u_snap), "fractured": True,
        "bow_loc": (gap_x, 0.0, sink_z), "bow_pitch_rad": pitch,
        "stern_loc": (-gap_x, 0.0, sink_z), "stern_pitch_rad": -pitch,
    }
