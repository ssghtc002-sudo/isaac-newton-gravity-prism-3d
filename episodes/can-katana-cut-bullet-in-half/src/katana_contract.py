"""katana_contract.py — S3-03 V2 Pure-Python SSOT for `can-katana-cut-bullet-in-half` (ZERO `bpy`, <= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "can-katana-cut-bullet-in-half"
AUDIO_VERSION = "v1_katana_split_20s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1236, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 20.60 s (synced verbatim to en-US-BrianNeural)

ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09",
    "pbr_steel": "Metal009",
    "pbr_iron": "Metal046B",
    "pbr_copper": "Metal048B",
    "pbr_brass": "Metal047A",
    "pbr_silk": "Fabric026",
    "pbr_cedar": "wood_planks_grey",
    "pbr_walnut": "Wood051",
    "bullet_glb": "bullet_9mm_parabellum.glb",
    "vise_glb": "machinist_bench_vise.glb",
}

# Mode D Moody Japanese Ballistic Dojo Bay (deep nocturnal shadow camera bg gated via LightPath)
DOJO_BG_LINEAR: tuple[float, float, float] = (0.0050, 0.0068, 0.0112)

# Macro Ballistics Scale (2.4x): razor cutting edge `ha` faces -X at exact (0.0, 0.0, 0.0)
HERO_SCALE = 2.4
BULLET_RADIUS = 0.0108       # 9mm bullet @ 2.4x (diameter 21.6 mm)
BULLET_LEN = 0.0370          # 9mm FMJ projectile length
BULLET_JACKET_T = 0.00090    # Real ~0.9 mm copper jacket cross-section thickness
BULLET_SPAWN_X = -0.2450
BULLET_KISS_X = 0.0000       # Exact razor cutting edge contact X

# Katana Museum-Grade Proportions (upright clamped in sleek CNC vise, curved `sori` toward +X)
BLADE_WIDTH_BASE = 0.0760    # Mihaba: edge (-X=0) to spine (+X=0.076)
BLADE_WIDTH_TIP = 0.0560
BLADE_HALF_THICK = 0.0082    # Shinogi ridge half-thickness (16.4 mm total < 21.6 mm bullet!)
BLADE_SHINOGI_U = 0.68       # Ridge position from ha (0.0) to mune (1.0)
BLADE_Z_HABAKI_TOP = -0.1420
BLADE_Z_TIP = 0.3850
HABAKI_Z0 = -0.1800
TSUBA_Z = -0.1860
TSUKA_EXPOSED_TOP_Z = -0.1930  # Immediately below lower brass seppa
VISE_JAW_TOP_Z = -0.2950       # Exposes 10.2 cm of authentic silk-wrapped tsuka handle!
TSUKA_Z0 = -0.4050             # Handle seats cleanly inside CNC vise jaws
Z_BENCH_TOP = -0.4400
Z_DOJO_FLOOR = -1.4800

KISSAKI_POS: tuple[float, float, float] = (0.046 + BLADE_WIDTH_TIP * 0.98, 0.0, BLADE_Z_TIP)

# 100% In-World 3D Diegetic Channel Branding (laser-etched neutral brushed silver on lowered CNC vise front)
BRAND_TEXT = "GOYAL S MO"
BRAND_POS = (0.0200, -0.1120, -0.3650)

BEATS: dict[str, tuple[int, int]] = {
    "B1A_MACRO_MUTE_TEST": (1, 84),
    "B1B_FRONT34_VISE_KATANA": (85, 246),
    "B1C_TENSION_BLADE_KISS": (247, 536),
    "B2_MACRO_MATERIAL_CONTRAST": (537, 792),
    "B3_CLEAN_SPLIT_PAYOFF": (793, 1236),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1A_macro_mute_test", 1, 84),
    ("1B_front34_vise_katana", 85, 246),
    ("1C_tension_blade_kiss", 247, 536),
    ("2_macro_material_contrast", 537, 792),
    ("3A_clean_split_climax", 793, 984),
    ("3B_halves_fly_past_payoff", 985, 1236),
)

# Crisp hard cuts: 1A->1B (84), 1C->Beat 2 Macro Cutaway (536), Beat 2->Beat 3 Split Climax (792)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (84, 536, 792)

# IMMUTABLE Event Dictionary (synced +/- 1f to Voice Waveform & Real CC0 Foley)
EV: dict[str, int] = {
    "pistol_fire": 6,             # 0.10 s — distant 9mm muzzle crack
    "bullet_whiz": 24,            # 0.40 s — supersonic whizz in Shot 1A macro
    "katana_reveal": 85,          # 1.42 s — Shot 1B full katana + exposed silk tsuka + GOYAL S MO vise
    "tension_push": 247,          # 4.12 s — "It looks like the bullet should snap..."
    "blade_kiss": 472,            # 7.87 s — bullet nose kisses razor ha edge ("Instead, the opposite happens.")
    "cutaway_enter": 537,         # 8.95 s — Beat 2 macro concentric cutaway cut
    "lead_highlight": 562,        # 9.37 s — "The bullet is soft lead" warm amber-gold core glow
    "steel_highlight": 664,       # 11.07 s — "katana's edge is hardened folded steel" icy-blue hamon highlight
    "bgm_silence_start": 780,     # 13.00 s — EXACT 300 ms digital silence begins
    "split_cut": 793,             # 13.22 s — Hard cut to elevated oblique front-edge split angle
    "bgm_resume": 798,            # 13.30 s — EXACT 300 ms digital silence ends
    "split_climax": 800,          # 13.33 s — "The blade slices straight down the center" clean split
    "halves_diverge": 945,        # 15.75 s — "splitting the bullet cleanly into two halves"
    "fly_past_whoosh": 1068,      # 17.80 s — "that fly past on both sides"
    "payoff_hold": 1165,          # 19.42 s — clean 1.18 s silent visual payoff
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (`en-US-BrianNeural`, `rate=+0%`, ZERO additions/fluff)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1a_bullet_approach", "start_s": 0.08, "max_end_s": 3.86, "rate": "+0%", "text": "A 9mm bullet flies straight toward the razor edge of a katana."},
    {"id": "s1b_snap_illusion", "start_s": 3.96, "max_end_s": 7.20, "rate": "+0%", "text": "It looks like the bullet should snap the thin blade clean in two."},
    {"id": "s1c_opposite", "start_s": 7.30, "max_end_s": 9.02, "rate": "+0%", "text": "Instead, the opposite happens."},
    {"id": "s2_soft_vs_steel", "start_s": 9.14, "max_end_s": 13.02, "rate": "+0%", "text": "The bullet is soft lead, while the katana's edge is hardened folded steel."},
    {"id": "s3_clean_split", "start_s": 13.32, "max_end_s": 19.48, "rate": "+0%", "text": "The blade slices straight down the center, splitting the bullet cleanly into two halves that fly past on both sides."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 4, "max_chars": 24, "ndc_y_center": -0.562,
    "band_ndc_y": (-0.63, -0.49),
    "spoken_frames": (5, 1165),
}

QA_HERO_FRAMES: tuple[int, ...] = (42, 165, 360, 488, 605, 725, 835, 975, 1140)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def blade_sori_x(z: float) -> float:
    """Authentic katana `sori` curve (tangent vertical & X=0.0000 at exact impact Z=0.0)."""
    return 0.046 * ((z / BLADE_Z_TIP) ** 2)


def blade_vibration_y(f: float) -> float:
    """Micro-harmonic steel ring displacement (<= 0.45 mm) when 9mm bullet kisses & splits on the blade."""
    ff = float(f)
    amp = 0.0
    if EV["blade_kiss"] <= ff < EV["cutaway_enter"]:
        dt = (ff - EV["blade_kiss"]) / float(FPS)
        amp += 0.00038 * math.exp(-5.5 * dt) * math.sin(2.0 * math.pi * 24.0 * dt)
    if ff >= EV["split_climax"]:
        dt = (ff - EV["split_climax"]) / float(FPS)
        amp += 0.00045 * math.exp(-3.8 * dt) * math.sin(2.0 * math.pi * 28.0 * dt)
    return amp


def lead_rim_intensity(f: float) -> float:
    """Camera-facing warm amber-gold soft-lead core highlight during 'The bullet is soft lead' (peak f=605)."""
    ff = float(f)
    if ff < 550.0 or ff > 668.0:
        return 0.0
    return clamp(smoothstep(550.0, 578.0, ff) * (1.0 - smoothstep(638.0, 668.0, ff)), 0.0, 1.0)


def steel_rim_intensity(f: float) -> float:
    """Crisp electric cobalt-cyan contour ribbons in Beat 2 (strictly f=655..778, peak f=725)."""
    ff = float(f)
    if ff < 655.0 or ff > 778.0:
        return 0.0
    return clamp(smoothstep(655.0, 684.0, ff) * (1.0 - smoothstep(754.0, 778.0, ff)), 0.0, 1.0)


def split_progress(f: float) -> float:
    """Normalized 0..1 clean split & divergence progress across Beat 3 (`f=793..1236`)."""
    ff = float(f)
    if ff <= float(EV["split_cut"]):
        return 0.0
    return clamp((ff - EV["split_cut"]) / float(TOTAL_FRAMES - EV["split_cut"]), 0.0, 1.0)


def bullet_pose(f: float) -> tuple[float, float]:
    """Return `(nose_x, spin_rad)` for intact / Beat-2 cutaway 9mm bullet along `+X`."""
    ff = float(f)
    if ff <= 84.0:
        u = clamp((ff - 1.0) / 83.0, 0.0, 1.0)
        return (lerp(-0.2450, -0.1650, u), u * 20.0)
    if ff <= 246.0:
        u = clamp((ff - 84.0) / 162.0, 0.0, 1.0)
        return (lerp(-0.1650, -0.0880, smoothstep(0.0, 1.0, u)), 20.0 + u * 24.0)
    if ff <= EV["blade_kiss"]:
        u = clamp((ff - 246.0) / float(EV["blade_kiss"] - 246), 0.0, 1.0)
        u_ease = 0.62 * smoothstep(0.0, 0.68, u) + 0.38 * smoothstep(0.68, 1.0, u)
        return (lerp(-0.0880, 0.0005, u_ease), 44.0 + u * 22.0)
    if ff <= EV["cutaway_enter"] - 1:
        u = clamp((ff - EV["blade_kiss"]) / float(EV["cutaway_enter"] - 1 - EV["blade_kiss"]), 0.0, 1.0)
        return (lerp(0.0005, 0.0032, smoothstep(0.0, 1.0, u)), 66.0 + u * 3.0)
    u = clamp((ff - EV["cutaway_enter"]) / float(EV["split_cut"] - EV["cutaway_enter"]), 0.0, 1.0)
    return (lerp(0.0032, 0.0095, smoothstep(0.0, 1.0, u)), 69.0 + u * 2.5)


def split_half_pose(f: float, side: int) -> dict[str, Any]:
    """Return mirrored half-bullet pose (`side=-1` near -Y, `side=+1` far +Y): straddles X=0 at f=835, parts symmetrically."""
    s = -1.0 if side < 0 else 1.0
    ff = float(f)
    if ff < float(EV["split_cut"]):
        bx, _ = bullet_pose(ff)
        return {"loc": (bx, 0.0, 0.0), "rot_deg": (0.0, 0.0, 0.0)}
    u = split_progress(ff)
    # Accelerating shear: at f=835 (u=0.095), nose=+0.0233 & tail=-0.0137 -> visibly straddles razor ha edge mid-slice!
    u_x = 0.28 * u + 0.72 * (u ** 1.32)
    nx = lerp(0.0095, 0.2750, u_x)
    # Symmetric horizontal divergence strictly clear of curved shinogi ridge (half-thick 8.2 mm)
    y_wedge = 0.0020 + 0.0130 * smoothstep(0.0, 0.14, u)
    y_diverge = 0.0680 * (smoothstep(0.06, 1.0, u) ** 1.12)
    ny = s * (y_wedge + y_diverge)
    # Strictly symmetric gravity arc (zero vertical stacking between left/right halves!)
    nz = -0.0140 * (u ** 1.45)
    yaw_deg = s * (3.5 + 22.0 * smoothstep(0.06, 0.88, u))
    pitch_deg = 4.5 * smoothstep(0.18, 0.95, u)
    roll_deg = s * (-11.0 * smoothstep(0.10, 0.92, u))
    return {"loc": (nx, ny, nz), "rot_deg": (roll_deg, pitch_deg, yaw_deg)}


def camera_blade_angle_deg(pose: dict[str, Any]) -> float:
    """Angle (deg) of camera view ray relative to the katana blade plane `Y=0` (`0°=edge-on, 90°=broadside`)."""
    loc, tgt = pose["loc"], pose["tgt"]
    dx = abs(float(loc[0]) - float(tgt[0]))
    dy = abs(float(loc[1]) - float(tgt[1]))
    return math.degrees(math.atan2(dy, max(1e-6, dx)))


def _eval_shot_pose(
    f: float, f0: float, f1: float,
    loc0: tuple[float, float, float], loc1: tuple[float, float, float],
    tgt0: tuple[float, float, float], tgt1: tuple[float, float, float],
    lens0: float, lens1: float, fstop0: float, fstop1: float,
    roll0: float, roll1: float, subshot: str,
) -> dict[str, Any]:
    u = smoothstep(f0, f1, f)
    return {
        "loc": lerp3(loc0, loc1, u), "tgt": lerp3(tgt0, tgt1, u),
        "lens": lerp(lens0, lens1, u), "fstop": lerp(fstop0, fstop1, u),
        "roll_deg": lerp(roll0, roll1, u), "subshot": subshot,
    }


def camera_pose_at(f: float) -> dict[str, Any]:
    """Deterministic 9:16 V2 Camera (3-Plane 1A Macro, Exposed Tsuka 1B/1C, Cutaway 2, Oblique Wedge Split 3A/3B)."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    # 1A (1..84): 3-Plane Macro Mute Test — crisp spinning 9mm bullet left-center + bokeh katana edge right third + Shoji behind
    if ff <= 84.0:
        bx, _ = bullet_pose(ff)
        u = clamp((ff - 1.0) / 83.0, 0.0, 1.0)
        return {
            "loc": (bx - 0.238 + 0.012 * u, -0.084 + 0.005 * u, 0.014 - 0.003 * u),
            "tgt": (bx + 0.036, 0.004, -0.002),
            "focus_pt": (bx - 0.031, -0.003, 0.0),
            "lens": lerp(52.0, 50.0, u), "fstop": 5.6,
            "roll_deg": lerp(0.4, -0.2, u), "subshot": "1A_macro_mute_test",
        }
    # 1B (85..246): Full katana + exposed 10.2cm silk tsuka + sleek CNC vise + GOYAL S MO strictly below subs (NDC Y in [-0.74,-0.70])
    if ff <= 246.0:
        return _eval_shot_pose(
            ff, 85.0, 246.0,
            (-0.660, -1.460, 0.036), (-0.580, -1.390, 0.032),
            (0.012, 0.0, 0.004), (0.010, 0.0, 0.006),
            51.5, 51.0, 4.2, 4.2, -0.3, 0.2, "1B_front34_vise_katana",
        )
    # 1C (247..536): Preserve exact f=247..360 framing (sub_frame_0360 & GOYAL S MO locked), then visceral orbital push-in (51->74mm, ~0.78m at f=488)
    if ff <= 536.0:
        pose_base = _eval_shot_pose(
            min(ff, 360.0), 247.0, 536.0,
            (-0.580, -1.390, 0.032), (-0.420, -1.320, 0.024),
            (0.010, 0.0, 0.006), (0.018, 0.0, 0.000),
            51.0, 49.5, 4.2, 4.5, 0.2, -0.3, "1C_tension_blade_kiss",
        )
        if ff <= 360.0:
            return pose_base
        u_p = smoothstep(360.0, 512.0, ff)
        u_cr = 0.035 * smoothstep(502.0, 536.0, ff)
        u_tot = clamp(u_p + u_cr, 0.0, 1.0)
        return {
            "loc": lerp3(pose_base["loc"], (-0.275, -0.665, 0.017), u_tot),
            "tgt": lerp3(pose_base["tgt"], (0.010, 0.0, 0.0), u_tot),
            "lens": lerp(float(pose_base["lens"]), 74.0, u_tot),
            "fstop": lerp(float(pose_base["fstop"]), 5.6, u_tot),
            "roll_deg": lerp(float(pose_base["roll_deg"]), -0.6, u_tot),
            "subshot": "1C_tension_blade_kiss",
        }
    # Beat 2 (537..792): In-place concentric cutaway macro (amber-gold soft lead core vs icy-blue yakiba/hamon)
    if ff <= 792.0:
        return _eval_shot_pose(
            ff, 537.0, 792.0,
            (-0.160, -0.440, 0.016), (-0.082, -0.398, 0.012),
            (0.000, 0.0, -0.003), (0.006, 0.0, -0.003),
            78.0, 84.0, 6.2, 6.6, -0.4, 0.3, "2_macro_material_contrast",
        )
    # Beat 3A (793..984): Elevated oblique front-edge wedge (35-38 deg at f=835) sweeping across to rear-3/4 exit (48 deg at f=975)
    if ff <= 984.0:
        u = smoothstep(793.0, 984.0, ff)
        u_orb = smoothstep(0.16, 0.88, (ff - 793.0) / 191.0)
        loc = (
            lerp(-0.470, 0.515, u_orb),
            lerp(-0.330, -0.495, u) - 0.140 * math.sin(math.pi * u_orb),
            lerp(0.115, 0.144, u),
        )
        return {
            "loc": loc,
            "tgt": lerp3((0.006, 0.0, -0.004), (0.068, 0.0, -0.008), u),
            "lens": lerp(64.0, 54.0, u), "fstop": lerp(5.4, 5.2, u),
            "roll_deg": lerp(-0.5, 0.2, u), "subshot": "3A_clean_split_climax",
        }
    # Beat 3B (985..1236): Heroic rear-3/4 sweeping pullback (47 deg oblique, kissaki <= +0.75, GOYAL S MO cleanly below subs)
    u = smoothstep(985.0, float(TOTAL_FRAMES), ff)
    u_fast = 1.0 - (1.0 - u) ** 1.35
    return {
        "loc": lerp3((0.515, -0.495, 0.144), (1.140, -1.120, 0.145), u_fast),
        "tgt": lerp3((0.068, 0.0, -0.008), (0.095, 0.0, 0.012), u_fast),
        "lens": lerp(54.0, 44.0, u_fast), "fstop": lerp(5.2, 5.0, u_fast),
        "roll_deg": lerp(0.2, 0.4, u_fast), "subshot": "3B_halves_fly_past_payoff",
    }


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active focal hero AABB `((x0,y0,z0), (x1,y1,z1))` for 9:16 NDC framing QA."""
    ff = float(f)
    if ff <= 84.0:
        bx, _ = bullet_pose(ff)
        return ((bx - BULLET_LEN, -0.014, -0.014), (bx + 0.010, 0.014, 0.014))
    if ff <= 536.0:
        bx, _ = bullet_pose(ff)
        full_0, full_1 = (min(bx - 0.03, -0.05), -0.05, -0.22), (0.095, 0.05, 0.34)
        if ff <= 360.0:
            return (full_0, full_1)
        u_p = smoothstep(360.0, 512.0, ff)
        return (lerp3(full_0, (-0.052, -0.020, -0.072), u_p), lerp3(full_1, (0.078, 0.020, 0.078), u_p))
    if ff <= 792.0:
        return ((-0.034, -0.016, -0.036), (0.040, 0.016, 0.036))
    p_l = split_half_pose(ff, -1)["loc"]
    p_r = split_half_pose(ff, +1)["loc"]
    x0 = -0.014
    x1 = max(0.085, p_l[0] + 0.012, p_r[0] + 0.012)
    y0 = min(-0.020, p_l[1] - 0.015)
    y1 = max(0.020, p_r[1] + 0.015)
    z0 = min(-0.055, p_l[2] - 0.018, p_r[2] - 0.018)
    z1 = max(0.085, p_l[2] + 0.022, p_r[2] + 0.022)
    return ((x0, y0, z0), (x1, y1, z1))
