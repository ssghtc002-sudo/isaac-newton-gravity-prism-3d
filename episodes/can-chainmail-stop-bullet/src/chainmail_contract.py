"""chainmail_contract.py — S3-08 Pure-Python SSOT for `can-chainmail-stop-bullet` (ZERO `bpy`, <= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "can-chainmail-stop-bullet"
AUDIO_VERSION = "v1_chainmail_bullet_18s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1080, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 18.00 s

ASSET_IDS: dict[str, str] = {
    "hdri_armory": "studio_small_09",
    "pbr_steel": "Metal009",
    "pbr_dark_iron": "Metal009",
    "pbr_oak": "Wood051",
    "pbr_stone": "Rock035",
    "bullet_glb": "bullet_9mm_parabellum.glb",
    "pistol_glb": "pistol_glock_9mm.glb",
}

# Canonical European 4-in-1 Riveted Chainmail Parameters (100% collision-free interlocking math)
RING_MAJ_R = 0.0062      # 12.4 mm centerline dia (14.4 mm OD, 10.4 mm ID)
RING_WIRE_R = 0.0010     # 2.0 mm 14-gauge steel wire
RING_PITCH_Y = 0.0150    # Same-row clear gap = +0.60 mm
RING_PITCH_Z = 0.0058    # Interlocking 4-in-1 vertical pitch
RING_TILT_DEG = 30.0     # Alternating +/-30 deg row tilt around Y-axis
TORSO_CURVE_R = 0.440    # Gentle chest curvature radius centered at (+TORSO_CURVE_R, 0, 0)

# Ballistic Gel Torso Block & Heavy Armory Clamp Stand (hero impact apex at X=0, Y=0, Z=0)
GEL_X0, GEL_X1 = 0.012, 0.212
GEL_HALF_Y = 0.142
GEL_Z0, GEL_Z1 = -0.195, 0.175
GORGET_Z0, GORGET_Z1 = 0.170, 0.242
BRAND_TEXT = "GOYAL S MO"
BRAND_POS = (0.109, -0.133, 0.206)  # Flush curved brushed-silver lettering conformed onto -Y gorget flank
BRAND_HALF_W = 0.050

# 9mm FMJ Bullet & Glock 17 Pistol (coaxial along +X aiming dead-center at Y=0, Z=0)
PISTOL_MUZZLE_X = -0.145
PISTOL_ALIGN_EULER_DEG = (90.0, -90.0, 0.0)
PISTOL_SCALE = 0.72
BULLET_RADIUS = 0.0047
BULLET_LEN = 0.0155

# 3-Shot Hook (0-5s) + Continuous Forge Armory World Choreography
BEATS: dict[str, tuple[int, int]] = {
    "B1_HOOK_BLADE_SPREAD": (1, 534),
    "B2_BULLET_TWO_RINGS": (535, 738),
    "B3_RIVETS_SNAP_GEL": (739, 1080),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1A_macro_mute_hook", 1, 78),
    ("1B_armory_establish", 79, 192),
    ("1C_blade_spread_wave", 193, 534),
    ("2A_bullet_slam_pivot", 535, 606),
    ("2B_xray_two_rings_snap", 607, 852),
    ("3_bullet_gel_penetration", 853, 1080),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 192, 534, 606, 852)

# IMMUTABLE Event Dictionary (synced +/- 1f to Voice Waveform & Real Studio Foley)
EV: dict[str, int] = {
    "hook_whiz": 14,
    "hook_ring_ripple": 52,
    "blade_draw": 140,
    "blade_swing": 212,
    "blade_strike": 228,
    "blade_scrape": 270,
    "cyan_wave_start": 365,
    "cyan_wave_peak": 450,
    "blade_deflect_clear": 498,
    "pistol_cock": 540,
    "pistol_fire": 552,
    "bullet_whiz": 566,
    "bullet_mail_slam": 588,
    "xray_stress_focus": 630,
    "stress_max_glow": 708,
    "bgm_silence_start": 720,   # Exact 300 ms digital silence (12.000s..12.300s)
    "bgm_resume": 738,
    "rivet_snap": 740,
    "rings_pry_open": 790,
    "rings_split_wide": 835,
    "bullet_slip_through": 870,
    "gel_entry": 890,
    "gel_cavitation_peak": 960,
    "payoff_settle": 1020,
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (52 words, natural +0% rate, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1a_hook_slam", "start_s": 0.08, "max_end_s": 3.06, "rate": "+0%",
     "text": "A 9mm bullet slams into steel chainmail."},
    {"id": "b1b_blade_stop", "start_s": 3.18, "max_end_s": 5.64, "rate": "+0%",
     "text": "Thousands of locked rings can stop a sharp blade."},
    {"id": "b1c_blade_spread", "start_s": 5.78, "max_end_s": 8.94, "rate": "+0%",
     "text": "Against a blade, the rings spread the force across the whole shirt."},
    {"id": "b2_bullet_two_rings", "start_s": 9.08, "max_end_s": 12.06, "rate": "+0%",
     "text": "Against a bullet, all the force hits just two tiny rings."},
    {"id": "b3_rivets_snap_through", "start_s": 12.34, "max_end_s": 16.20, "rate": "+0%",
     "text": "The rivets snap, the rings split open, and the bullet slips straight through."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 390, "outline_px": 4, "shadow_px": 2, "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (36, 135, 265, 435, 588, 695, 772, 995)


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


def torso_surface_x(y: float) -> float:
    """Front curved chest surface X(y) with apex at (0.0, 0.0)."""
    dy = clamp(y, -GEL_HALF_Y, GEL_HALF_Y)
    return TORSO_CURVE_R - math.sqrt(max(1e-6, TORSO_CURVE_R * TORSO_CURVE_R - dy * dy))


# ── Deterministic Mechanism Progress Functions (shared across 3D, VFX, Camera & QA) ──

def blade_wave_progress(f: float) -> float:
    """0->1 radial cyan force-distribution wave spreading across the whole shirt (f=360..525)."""
    f = float(f)
    if f < 228.0 or f > 534.0:
        return 0.0
    if f < 360.0:
        return 0.14 * smoothstep(228.0, 360.0, f)
    return clamp(0.14 + 0.86 * smoothstep(360.0, 520.0, f), 0.0, 1.0)


def blade_wave_intensity(f: float) -> float:
    """Luminous cyan ring highlight envelope across Beat 1C."""
    f = float(f)
    if f < 224.0 or f > 534.0:
        return 0.0
    return smoothstep(224.0, 260.0, f) * (1.0 - smoothstep(495.0, 534.0, f))


def mail_blade_dent(f: float) -> float:
    """Gentle elastic inward deflection of mail during broadsword slash (0..1)."""
    f = float(f)
    if f < 224.0 or f > 420.0:
        return 0.0
    return smoothstep(224.0, 258.0, f) * (1.0 - smoothstep(330.0, 410.0, f))


def two_ring_stress(f: float) -> float:
    """Concentrated volcanic-orange stress focused ONLY on Hero Ring A & B (f=610..860, strictly 0 at 0036/0588)."""
    f = float(f)
    if f < 606.0:
        return 0.0
    rise = smoothstep(606.0, 712.0, f)
    cool = 1.0 - 0.72 * smoothstep(790.0, 960.0, f)
    return clamp(rise * cool, 0.0, 1.0)


def bullet_scrape_factor(f: float) -> float:
    """0->1 steel-ring scrape striations on 9mm copper ogive during breach (0 at 0036/0588, 1.0 by 0740+)."""
    return smoothstep(640.0, 742.0, float(f))


def xray_dim_factor(f: float) -> float:
    """Darken surrounding rings slightly during macro X-ray so 2 blazing central rings pop."""
    f = float(f)
    return smoothstep(606.0, 628.0, f) * (1.0 - smoothstep(840.0, 875.0, f))


def bullet_tent_progress(f: float) -> float:
    """0->1 inward bowing/tenting of adjacent rings (0.68 at f=695, 1.0 torn breach crater f>=772)."""
    f = float(f)
    if f < 584.0:
        return 0.0
    return clamp(0.68 * smoothstep(584.0, 695.0, f) + 0.32 * smoothstep(736.0, 772.0, f), 0.0, 1.0)


def rivet_snap_progress(f: float) -> float:
    """0->1 rapid rivet shear ejection starting sharply at EV['rivet_snap'] (f=740)."""
    return smoothstep(738.0, 788.0, float(f))


def rings_pry_open_progress(f: float) -> float:
    """0->1 taut strain (0..0.35 pre-snap) then C-ring snap & radial fling (f=740..815)."""
    f = float(f)
    return clamp(0.35 * smoothstep(630.0, 738.0, f) + 0.65 * smoothstep(740.0, 805.0, f), 0.0, 1.0)


def gel_tunnel_progress(f: float) -> float:
    """0->1 translucent ballistic gel penetration & cavitation channel expansion (f=876..1060)."""
    return smoothstep(876.0, 1028.0, float(f))


def bullet_visible_at(f: float) -> bool:
    """Visible during Shot 1A macro hook (1..78) and Beats 2-3 ballistic impact & gel tunnel (552..1080)."""
    f = float(f)
    return (f <= 78.0) or (f >= 552.0)


def bullet_nose_x(f: float) -> float:
    """Exact 9mm FMJ bullet nose X-coordinate (m) along Y=0, Z=0."""
    f = float(f)
    if f <= 78.0:
        return lerp(-0.044, -0.007, smoothstep(1.0, 78.0, f))
    if f < 552.0:
        return PISTOL_MUZZLE_X
    if f <= 588.0:
        return lerp(PISTOL_MUZZLE_X, -0.002, ((f - 552.0) / 36.0) ** 0.92)
    if f <= 740.0:
        return lerp(-0.002, 0.0040, smoothstep(588.0, 740.0, f))
    if f <= 870.0:
        return lerp(0.0040, 0.0115, clamp((f - 740.0) / 130.0, 0.0, 1.0) ** 0.62)
    return lerp(0.0115, 0.168, smoothstep(870.0, 1038.0, f))


def bullet_spin_rad(f: float) -> float:
    """Right-hand 1:10 rifling spin around +X axis."""
    f = float(f)
    return f * 0.30 if f <= 78.0 else (0.0 if f < 552.0 else (f - 552.0) * 0.36)


_SWORD_CHECK_PTS: tuple[tuple[float, float, float], ...] = (
    (0.0, 0.0, 0.34), (0.015, 0.0, 0.28), (0.019, 0.0, 0.22),
    (0.022, 0.0, 0.14), (0.024, 0.0, 0.05), (0.072, 0.0, -0.005),
)


def _clamp_sword_outside_mail(
    loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Guarantee EVERY sword blade point stays strictly OUTSIDE front chainmail (X <= front_mail_x - 0.0025m)."""
    rx, ry, rz = (math.radians(a) for a in rot_deg)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    excess = 0.0
    for px, py, pz in _SWORD_CHECK_PTS:
        y1, z1 = py * cx - pz * sx, py * sx + pz * cx
        x2, z2 = px * cy + z1 * sy, -px * sy + z1 * cy
        wx, wy = x2 * cz - y1 * sz + loc[0], x2 * sz + y1 * cz + loc[1]
        excess = max(excess, wx - (torso_surface_x(wy) - 0.0067))
    return (loc[0] - excess, loc[1], loc[2]) if excess > 0.0 else loc


def sword_pose_at(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Return `(visible, loc_xyz, euler_deg)` — dynamic slash contacting mail at Z~0.00..+0.06m (f=265), ZERO clip."""
    f = float(f)
    if f < 105.0 or f > 405.0:
        return (False, (-0.58, -0.24, -0.32), (18.0, 18.0, -24.0))
    if f <= 212.0:
        u = smoothstep(105.0, 212.0, f)
        loc = lerp3((-0.312, -0.268, -0.185), (-0.255, -0.205, -0.165), u)
        rot = lerp3((-27.0, 7.0, -35.0), (-22.0, 28.0, -18.0), u)
    elif f <= 265.0:
        u = smoothstep(212.0, 265.0, f)
        loc = lerp3((-0.255, -0.205, -0.165), (-0.175, -0.145, -0.165), u)
        rot = lerp3((-22.0, 28.0, -18.0), (-16.0, 44.0, -6.0), u)
    elif f <= 315.0:
        u = smoothstep(265.0, 315.0, f)
        loc = lerp3((-0.175, -0.145, -0.165), (-0.255, -0.195, -0.175), u)
        rot = lerp3((-16.0, 44.0, -6.0), (-24.0, 30.0, -18.0), u)
    else:
        u = smoothstep(315.0, 405.0, f)
        loc = lerp3((-0.255, -0.195, -0.175), (-0.58, -0.24, -0.32), u)
        rot = lerp3((-24.0, 30.0, -18.0), (14.0, 16.0, -28.0), u)
    return (True, _clamp_sword_outside_mail(loc, rot), rot)


# ── 9:16 Cinema Camera Choreography (100% cam_y < 0.0 for rock-solid 180-deg Axis) ──

def camera_pose_at(f: float) -> dict[str, Any]:
    """Return exact 9:16 camera pose (`loc`, `tgt`, `lens`, `fstop`, `roll_deg`) at frame `f`."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 78.0:
        # Shot 1A (0.0-1.3s): 95mm Macro Mute Test on gleaming riveted chainmail + approaching 9mm
        u = smoothstep(1.0, 78.0, f)
        loc = lerp3((-0.240, -0.490, 0.030), (-0.210, -0.455, 0.022), u)
        tgt = lerp3((-0.018, 0.000, -0.004), (-0.012, 0.000, -0.002), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(90.0, 95.0, u), "fstop": 8.0, "roll_deg": lerp(-1.2, 0.4, u)}
    if f <= 192.0:
        # Shot 1B (1.3-3.2s): Active push-in armory establish showing chainmail, crystal gel & sword wind-up
        u = smoothstep(79.0, 192.0, f)
        loc = lerp3((-0.770, -1.115, 0.116), (-0.630, -0.955, 0.084), u)
        tgt = lerp3((0.068, 0.000, 0.005), (0.064, 0.000, 0.004), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(42.5, 46.5, u), "fstop": 7.1, "roll_deg": lerp(-1.0, 0.2, u)}
    if f <= 534.0:
        # Shot 1C (3.2-8.9s): Dynamic push-in & orbital arc watching broadsword glancing strike & cyan wave
        u = smoothstep(193.0, 534.0, f)
        loc = lerp3((-0.625, -0.935, 0.080), (-0.560, -1.040, 0.068), u)
        tgt = lerp3((0.062, 0.000, 0.004), (0.068, 0.000, 0.002), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(46.5, 43.0, u), "fstop": 7.1, "roll_deg": lerp(0.8, -0.5, u)}
    if f <= 606.0:
        # Shot 2A (8.9-10.1s): Side-3/4 Glock 9mm firing on left -> 9mm FMJ slamming dead-center into mail
        u = smoothstep(535.0, 606.0, f)
        loc = lerp3((-0.095, -1.180, 0.036), (-0.075, -1.120, 0.030), u)
        tgt = lerp3((-0.068, 0.000, -0.006), (-0.048, 0.000, -0.004), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(34.5, 36.5, u), "fstop": 8.0, "roll_deg": lerp(0.0, -0.4, u)}
    if f <= 852.0:
        # Shot 2B (10.1-14.2s): Extreme Macro X-Ray on ONLY 2 central riveted rings -> rivets snap -> pry open
        u = smoothstep(607.0, 852.0, f)
        loc = lerp3((-0.165, -0.355, 0.022), (-0.145, -0.350, 0.016), u)
        tgt = lerp3((0.000, 0.000, -0.002), (0.002, 0.000, -0.002), u)
        return {"loc": loc, "tgt": tgt, "lens": lerp(92.0, 98.0, u), "fstop": 11.0, "roll_deg": lerp(-0.5, 0.8, u)}
    # Shot 3 (14.2-18.0s): Slow-mo 3/4 side tracking 9mm slipping through into amber ballistic gel -> payoff pullback
    u = smoothstep(853.0, 1080.0, f)
    loc = lerp3((0.035, -0.940, 0.030), (-0.340, -1.120, 0.078), u)
    tgt = lerp3((0.088, 0.000, 0.000), (0.078, 0.000, 0.008), u)
    return {"loc": loc, "tgt": tgt, "lens": lerp(50.0, 42.0, u), "fstop": 7.1, "roll_deg": lerp(0.4, 0.0, u)}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active focal hero AABB `(min_xyz, max_xyz)` for 9:16 8-corner framing QA."""
    f = float(f)
    if f <= 78.0:
        # Macro hero patch: approaching bullet + central 4x4 riveted rings
        return ((-0.044, -0.022, -0.022), (0.012, 0.022, 0.022))
    if f <= 534.0:
        # Torso chainmail chest + ballistic gel core + gorget collar
        return ((-0.025, -0.135, -0.165), (0.195, 0.135, 0.215))
    if f <= 606.0:
        # Glock 9mm slide/muzzle + bullet flight corridor + hero mail impact patch
        return ((-0.255, -0.048, -0.085), (0.045, 0.048, 0.068))
    if f <= 852.0:
        # Extreme macro: the 2 central riveted steel rings + bullet nose
        return ((-0.019, -0.019, -0.019), (0.019, 0.019, 0.019))
    # Bullet penetration tunnel inside translucent amber-gold ballistic gel block
    return ((-0.015, -0.095, -0.115), (0.195, 0.095, 0.135))
