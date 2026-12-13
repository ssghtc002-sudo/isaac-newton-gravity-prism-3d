"""rpg_contract.py — Episode #04 How an RPG Destroys a Tank Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-rpg-destroys-tank"
AUDIO_VERSION = "v1_rpg_tank_32s"
FPS = 60
TOTAL_FRAMES = 1920
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "kloppenheim_06_puresky",
    "hdri_res": "4k",
    "pbr_metal": "Metal032",
    "pbr_rha": "metal_plate_02",
    "pbr_paint": "Metal049A",
    "pbr_wood": "wood_table_worn",
    "pbr_ground": "sandy_gravel_02",
}

# Canonical World Coordinates: Flight axis along +X (Y=0, Z=0); Camera on -Y looking +Y at CNC cutaway.
LAUNCHER_REAR_X, LAUNCHER_MUZZLE_X, LAUNCHER_LEN_M = -0.950, 0.000, 0.950
LAUNCHER_BORE_R_M, TRIGGER_POS = 0.020, (-0.380, 0.0, -0.088)
BRAND_MARK = "GOYAL S MO RPG-7"
BRAND_POS = (-0.188, -0.0268, 0.000)

# PG-7V 85mm Warhead Internal Offsets relative to Nose Tip (local +X = forward)
WARHEAD_LEN_M, WARHEAD_RADIUS_M = 0.925, 0.0425
PIEZO_LOCAL_X = -0.022
CONE_BASE_LOCAL_X, CONE_APEX_LOCAL_X, CONE_RADIUS_M = -0.180, -0.285, 0.0375
TAIL_DETONATOR_LOCAL_X = -0.355
SUSTAINER_NOZZLE_LOCAL_X = -0.470
TAIL_FIN_HINGE_LOCAL_X = -0.870

# Proving Ground Flight & Heavy RHA Tank Armor Plate Landmarks
SUSTAINER_IGNITE_X = 10.000
ARMOR_FRONT_X, ARMOR_THICKNESS_M = 16.000, 0.260
ARMOR_REAR_X = ARMOR_FRONT_X + ARMOR_THICKNESS_M

# 4 Seamless One-Take Beats (ZERO hard cuts — 60 fps, 1920 frames = 32.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_BOOSTER_LAUNCH": (1, 432),
    "B2_SUSTAINER_IGNITE": (433, 696),
    "B3_PIEZO_MUNROE": (697, 1410),
    "B4_HYDRODYNAMIC_SPLASH": (1411, 1920),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_onetake_booster_fins", 1, 432),
    ("2_onetake_sustainer_10m", 433, 696),
    ("3_onetake_piezo_munroe", 697, 1410),
    ("4_onetake_hydro_splash", 1411, 1920),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = ()

# Frame-Accurate Event Dictionary (Locked +/- 1f to Verified Voiceover Waveform & Foley)
EV: dict[str, int] = {
    "trigger_pull": 42,
    "booster_fire": 61,
    "tube_exit": 216,
    "fin_snap": 282,
    "fin_lock": 308,
    "ten_meter_mark": 456,
    "sustainer_ignite": 569,
    "sustainer_boost_peak": 603,
    "nose_impact": 752,
    "piezo_crush": 866,
    "electric_jolt": 984,
    "tail_detonator": 1082,
    "he_detonation": 1138,
    "copper_cone_collapse": 1236,
    "spear_formation": 1326,
    "bgm_silence_start": 1392,
    "bgm_resume": 1410,
    "spear_strike_armor": 1460,
    "hydro_splash_peak": 1794,
    "armor_breach_exit": 1850,
}

# Exact Director-Approved Verbatim 92-Word Voiceover (rate=+4%, atempo=1.000, natural + 0.61s outro)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_booster", "start_s": 0.08, "max_end_s": 4.00, "rate": "+4%",
     "text": "When an RPG fires, a small booster kicks the rocket out safely."},
    {"id": "s2_fins", "start_s": 4.10, "max_end_s": 7.10, "rate": "+4%",
     "text": "Tail fins snap open immediately as it clears the tube."},
    {"id": "s3_motor", "start_s": 7.20, "max_end_s": 11.45, "rate": "+4%",
     "text": "Ten meters out, the main rocket motor finally ignites—saving the shooter's face."},
    {"id": "s4_piezo", "start_s": 11.60, "max_end_s": 15.60, "rate": "+4%",
     "text": "The instant its nose hits steel, a tiny pressure crystal crushes inside."},
    {"id": "s5_jolt", "start_s": 15.65, "max_end_s": 18.75, "rate": "+4%",
     "text": "It shoots an electric jolt straight back to the tail detonator."},
    {"id": "s6_munroe", "start_s": 18.80, "max_end_s": 23.18, "rate": "+4%",
     "text": "The blast turns a hollow copper cone inside-out into a Mach twenty-five spear."},
    {"id": "s7_solid", "start_s": 23.50, "max_end_s": 26.82, "rate": "+4%",
     "text": "Shockingly, this solid copper spear never even melts the tank."},
    {"id": "s8_splash", "start_s": 26.88, "max_end_s": 31.50, "rate": "+4%",
     "text": "Under crushing kinetic pressure, solid steel armor simply splashes apart like liquid."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (64, 290, 576, 756, 872, 1018, 1148, 1296, 1510, 1810)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def launcher_recoil_offset(f: float) -> tuple[float, float]:
    """Minimal recoilless RPG-7 tube kick `(dx_m, pitch_deg)` on booster ignition."""
    dt = f - float(EV["booster_fire"])
    if dt <= 0.0 or dt >= 65.0:
        return (0.0, 0.0)
    if dt <= 6.0:
        k = math.sin(0.5 * math.pi * (dt / 6.0))
    else:
        u = (dt - 6.0) / 59.0
        k = math.exp(-3.6 * u) * math.cos(math.pi * 1.2 * u) * (1.0 - smoothstep(0.75, 1.0, u))
    return (-0.008 * k, 0.75 * k)


def rocket_nose_x(f: float) -> float:
    """PG-7V warhead nose X: seated (+0.34m) -> tube exit (+0.94m) -> fin snap (+1.24m) -> 10m -> 16.0m impact."""
    f_fire = float(EV["booster_fire"])
    f_exit = float(EV["tube_exit"])
    f_10m = float(EV["ten_meter_mark"])
    f_ign = float(EV["sustainer_ignite"])
    f_hit = float(EV["nose_impact"])
    x_seat, x_exit = 0.340, 0.940
    if f <= f_fire:
        return x_seat
    if f <= f_exit:
        u = (f - f_fire) / max(1.0, f_exit - f_fire)
        return lerp(x_seat, x_exit, 0.35 * u * u + 0.65 * u)
    if f <= f_10m:
        u = clamp((f - f_exit) / max(1.0, f_10m - f_exit), 0.0, 1.0)
        return lerp(x_exit, SUSTAINER_IGNITE_X, u ** 2.90)
    if f <= f_ign:
        u = (f - f_10m) / max(1.0, f_ign - f_10m)
        return lerp(SUSTAINER_IGNITE_X, 11.150, u)
    if f <= f_hit:
        u = (f - f_ign) / max(1.0, f_hit - f_ign)
        return lerp(11.150, ARMOR_FRONT_X, 0.52 * u * u + 0.48 * u)
    return ARMOR_FRONT_X


def tail_fin_deploy_deg(f: float) -> float:
    """4 spring-loaded flat swept blades snap open cleanly (0 -> 90 deg) with spring bounce."""
    f0, f1 = float(EV["fin_snap"]), float(EV["fin_lock"])
    if f <= f0:
        return 0.0
    if f <= f1:
        u = clamp((f - f0) / max(1.0, f1 - f0), 0.0, 1.0)
        return 90.0 * (1.0 - (1.0 - u) ** 2.2)
    dt = f - f1
    if dt < 18.0:
        return 90.0 + 4.8 * math.sin(math.pi * dt / 9.0) * math.exp(-dt / 6.0)
    return 90.0


def rocket_spin_deg(f: float) -> float:
    """Canted fin & nozzle slow spin stabilization (~12 rps slowed for bullet-time clarity)."""
    f0, f_hit = float(EV["fin_snap"]), float(EV["nose_impact"])
    if f <= f0:
        return 0.0
    t_eff = min(f, f_hit) - f0
    return 2.4 * t_eff


def booster_plume_intensity(f: float) -> float:
    """Fierce booster ignition flash peaking right at f=63..68 + sustained tube kick (Beat 1)."""
    f0, f_exit = float(EV["booster_fire"]), float(EV["tube_exit"])
    if f < f0 or f > f_exit + 36.0:
        return 0.0
    if f <= f0 + 3.0:
        return smoothstep(f0, f0 + 3.0, f)
    if f <= f0 + 18.0:
        return lerp(1.0, 0.72, (f - f0 - 3.0) / 15.0)
    if f <= f_exit:
        return lerp(0.72, 0.42, (f - f0 - 18.0) / max(1.0, f_exit - f0 - 18.0))
    return 0.42 * (1.0 - smoothstep(f_exit, f_exit + 36.0, f))


def sustainer_plume_intensity(f: float) -> float:
    """6-nozzle main sustainer rocket flame igniting sharply at 10m safe standoff (Beat 2 -> impact)."""
    f0, f_hit = float(EV["sustainer_ignite"]), float(EV["nose_impact"])
    if f < f0 or f > f_hit + 12.0:
        return 0.0
    if f <= f0 + 7.0:
        return smoothstep(f0, f0 + 7.0, f)
    if f <= f_hit:
        return 0.92 + 0.08 * math.sin((f - f0) * 0.55)
    return 1.0 - smoothstep(f_hit, f_hit + 12.0, f)


def warhead_cutaway_alpha(f: float) -> float:
    """Solid CNC warhead cutaway opens strictly at nose impact (100% sealed in flight f<=747)."""
    return smoothstep(float(EV["nose_impact"]) - 4.0, float(EV["nose_impact"]) + 4.0, f)


def piezo_crush_progress(f: float) -> float:
    """Piezoelectric crystal axial compression immediately upon nose impact (active crush at f=756 -> 1.0 by 872)."""
    f_hit, f_end = float(EV["nose_impact"]), float(EV["piezo_crush"]) + 16.0
    if f <= f_hit:
        return 0.0
    if f <= f_hit + 8.0:
        return 0.42 * smoothstep(f_hit, f_hit + 8.0, f)
    return lerp(0.42, 1.0, smoothstep(f_hit + 8.0, f_end, f))


def electric_jolt_x(f: float) -> float | None:
    """World X of high-voltage electric cyan arc racing from nose crystal to tail detonator."""
    f0, f1 = float(EV["electric_jolt"]), float(EV["tail_detonator"])
    if f < f0 or f > f1 + 18.0:
        return None
    u = clamp((f - f0) / max(1.0, f1 - f0), 0.0, 1.0)
    return ARMOR_FRONT_X + lerp(PIEZO_LOCAL_X, TAIL_DETONATOR_LOCAL_X, u)


def detonation_wave_progress(f: float) -> float:
    """Comp-B detonation wave sweeping forward BEHIND hollow copper cone from tail detonator."""
    return smoothstep(float(EV["he_detonation"]), float(EV["spear_formation"]), f)


def copper_cone_inversion(f: float) -> float:
    """Hollow copper cone collapsing radially apex-to-base and extruding forward into Mach-25 spear."""
    return smoothstep(float(EV["copper_cone_collapse"]), float(EV["spear_formation"]) + 24.0, f)


def copper_spear_tip_x(f: float) -> float:
    """Mach-25 solid copper spear tip world X from cone apex cleanly through 260mm solid RHA steel."""
    f_form = float(EV["copper_cone_collapse"])
    f_hit = float(EV["spear_strike_armor"])
    f_breach = 1756.0
    x0 = ARMOR_FRONT_X + CONE_APEX_LOCAL_X
    if f <= f_form:
        return x0
    if f <= f_hit:
        u = smoothstep(f_form, f_hit, f)
        return lerp(x0, ARMOR_FRONT_X, u)
    if f <= f_breach:
        u = (f - f_hit) / max(1.0, f_breach - f_hit)
        return lerp(ARMOR_FRONT_X, ARMOR_REAR_X, 0.22 * u * u + 0.78 * u)
    return ARMOR_REAR_X + (f - f_breach) * 0.0032


def hydrodynamic_splash_state(f: float) -> dict[str, float]:
    """Solid RHA steel behaving hydrodynamically under >100 GPa kinetic pressure."""
    f_hit = float(EV["spear_strike_armor"])
    tip_x = copper_spear_tip_x(f)
    pen = clamp(tip_x - ARMOR_FRONT_X, 0.0, ARMOR_THICKNESS_M)
    p_frac = pen / ARMOR_THICKNESS_M
    splash = smoothstep(f_hit, f_hit + 165.0, f)
    spall = smoothstep(1752.0, 1824.0, f)
    return {
        "penetration_m": round(pen, 5),
        "penetration_frac": round(p_frac, 4),
        "crater_radius_m": round(0.008 + 0.020 * splash, 5),
        "petal_curl_deg": round(38.0 + 14.0 * splash, 2),
        "splash_lip_height_m": round(0.044 * splash, 5),
        "interior_spall_intensity": round(spall, 4),
    }


# Continuous One-Take 9:16 Camera Knots: (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    (1.0,    (-0.07, -1.58,  0.09), (-0.06, 0.0,  0.00), 32.5, 4.5,  0.8),
    (64.0,   (-0.06, -1.58,  0.09), (-0.05, 0.0,  0.00), 32.5, 4.5,  0.4),
    (216.0,  ( 0.56, -1.88,  0.12), ( 0.52, 0.0,  0.00), 32.0, 4.8, -0.8),
    (290.0,  ( 0.78, -2.18,  0.14), ( 0.74, 0.0,  0.00), 30.0, 4.8, -1.4),
    (456.0,  ( 9.52, -2.02,  0.15), ( 9.55, 0.0,  0.00), 33.0, 5.2, -2.0),
    (576.0,  (10.74, -2.06,  0.14), (10.74, 0.0,  0.00), 32.0, 5.4, -2.2),
    (696.0,  (14.96, -1.10,  0.08), (15.32, 0.0,  0.00), 40.0, 5.6, -1.0),
    (756.0,  (15.88, -0.54,  0.04), (15.91, 0.0,  0.00), 48.0, 5.8,  0.0),
    (872.0,  (15.92, -0.46,  0.04), (15.94, 0.0,  0.00), 54.0, 6.0,  0.6),
    (1018.0, (15.81, -0.88,  0.05), (15.81, 0.0,  0.00), 38.0, 6.0,  0.8),
    (1148.0, (15.77, -0.84,  0.05), (15.77, 0.0,  0.00), 40.0, 6.0,  0.4),
    (1296.0, (15.80, -0.82,  0.05), (15.80, 0.0,  0.00), 40.0, 5.8, -0.6),
    (1510.0, (16.05, -0.70,  0.05), (16.06, 0.0,  0.00), 46.0, 5.6, -1.0),
    (1810.0, (16.20, -1.06,  0.06), (16.20, 0.0,  0.00), 39.0, 5.4, -0.5),
    (1920.0, (16.24, -1.10,  0.07), (16.22, 0.0,  0.00), 38.0, 5.2,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """100% Continuous One-Take 9:16 Camera (Catmull-Rom, fstop 4.5..6.0)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots, seg = _CAM_KNOTS, len(_CAM_KNOTS) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    k0, k1 = knots[max(0, seg - 1)], knots[seg]
    k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 4.5, 6.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active mechanical focus AABB per beat for 8-corner 9:16 framing QA."""
    nx = rocket_nose_x(f)
    if f <= 432.0:
        if f <= float(EV["tube_exit"]):
            return ((-0.32, -0.06, -0.10), (nx + 0.02, 0.06, 0.10))
        return ((nx - WARHEAD_LEN_M, -0.08, -0.11), (nx, 0.08, 0.11))
    if f <= 696.0:
        return ((nx - WARHEAD_LEN_M, -0.08, -0.12), (nx, 0.08, 0.12))
    if f <= 1410.0:
        return ((15.63, -0.06, -0.08), (16.01, 0.06, 0.08))
    return ((15.96, -0.08, -0.12), (16.32, 0.08, 0.12))
