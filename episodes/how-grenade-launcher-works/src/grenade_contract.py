"""grenade_contract.py — Episode #19 `how-grenade-launcher-works` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-grenade-launcher-works"
AUDIO_VERSION = "v1_grenade_launcher_28s"
FPS = 60
TOTAL_FRAMES = 1680
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloofendal_48d_partly_cloudy_puresky",
    "pbr_hillside_ground": "aerial_rocks_04",
    "pbr_range_pad": "concrete_floor_worn_001",
    "pbr_launcher_metal": "Metal009",
    "pbr_anodized_metal": "Metal009",
    "pbr_casing_metal": "Metal038",
    "pbr_sandbag_fabric": "hessian_230",
    "pbr_plywood_target": "plywood",
}

# Canonical World Coordinates (Mode C Sunlit Hillside Firing Range; Ground Z=0, Launcher @ X=0 facing +X)
RANGE_GROUND_Z = 0.0
SHOULDER_POS: tuple[float, float, float] = (-0.34, 0.0, 1.42)
TRIGGER_POS: tuple[float, float, float] = (-0.08, 0.0, 1.33)
BREECH_POS: tuple[float, float, float] = (0.0, 0.0, 1.42)
BARREL_LEN_M = 0.305           # Real M203 12-inch (305 mm) rifled barrel
BORE_RADIUS_M = 0.020          # 40 mm bore diameter
MUZZLE_POS: tuple[float, float, float] = (BARREL_LEN_M, 0.0, 1.42)
HIGH_PRESSURE_PSI = 35000.0    # Inner sealed copper cup peak pressure (241 MPa)
LOW_PRESSURE_PSI = 3000.0      # Outer expansion chamber working pressure (20.7 MPa)
VENT_HOLE_COUNT = 6            # 6 forward-fanning radial bleed ports on copper cup shoulder
VENT_PORT_X = 0.0252           # Axial X of 6 forward-fanning bleed ports on copper cup nose/shoulder
VENT_PORT_ANGLES_DEG: tuple[float, ...] = (-44.0, -26.0, -9.0, 9.0, 26.0, 44.0)
VENT_PORT_Y_TILT_DEG: tuple[float, ...] = (-24.0, 18.0, -28.0, 26.0, -18.0, 24.0)
RIFLING_SPIN_RPM = 3600.0      # 6-groove right-hand rifling (1:48 in) -> ~3,600 RPM
ARMING_DISTANCE_M = 15.0       # Minimum centrifugal spin-arming distance
PLYWOOD_5M_POS: tuple[float, float, float] = (5.0, 0.0, 1.28)
SANDBAG_22M_POS: tuple[float, float, float] = (22.0, 0.0, 0.95)

BRAND_MARK = "GOYAL S MO 40MM"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (0.145, -0.0296, 1.435)

# 3 Cinematic Beats (60 fps, 1680 frames = 28.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_TRIGGER_HIGH_PRESSURE_CUP": (1, 420),
    "B2_HIGH_LOW_VENT_CHAMBER_LAUNCH": (421, 1050),
    "B3_RIFLED_SPIN_ARMING_DUD_PAYOFF": (1051, 1680),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_trigger_stencil_macro", 1, 110),
    ("1b_copper_cup_ignition_cutaway", 111, 240),
    ("1c_35000_psi_spike_macro", 241, 420),
    ("2a_vent_holes_gas_bleed", 421, 650),
    ("2b_3000_psi_low_chamber", 651, 868),
    ("2c_thoomp_gentle_shoulder_push", 869, 1050),
    ("3a_rifled_barrel_3600rpm_spin", 1051, 1260),
    ("3b_15m_safety_weights_arm_click", 1261, 1494),
    ("3c_5m_plywood_bonk_dud_payoff", 1495, 1680),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (868, 1260, 1494)

# Frame-Accurate Event Dictionary (Locked +/- 0..1f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "trigger_pull_click": 73,       # "trigger" (f=73..90)
    "firing_pin_ignite": 91,        # "ignites" (f=91..110)
    "cutaway_open": 111,            # "powder" (f=111..133) — solid breech cutaway opens
    "high_pressure_spike": 286,     # "35,000 pounds" (f=286..365)
    "vent_gas_bleed": 526,          # "bleeds" (f=526..543) through 6 small vent holes
    "low_chamber_fill": 664,        # "fills" (f=664..678) wide low-pressure chamber
    "low_pressure_3000": 776,       # "3,000 PSI" (f=776..854)
    "cutaway_close": 864,           # Seals 100% before Beat 2C exterior THOOMP launch
    "thoomp_launch": 935,           # "recoil" (f=935..961) — iconic hollow M203 THOOMP
    "gentle_shoulder_push": 983,    # "gentle" (f=983..1001) -> "shoulder push"
    "rifled_barrel_spin": 1057,     # "Rifled" (f=1057..1082) grooves spin 40mm grenade
    "bgm_silence_start": 1242,      # 20.700s exact start of 300ms (18f) 0.00000 digital silence
    "bgm_resume": 1260,             # 21.000s exact 300.0ms resume into spin-arming climax
    "spin_flight_start": 1261,      # "Spinning" (f=1261..1284) downrange 3,600 RPM flight
    "safety_weights_fling": 1304,   # "flings" (f=1304..1324) safety weights outward
    "arming_click_15m": 1389,       # "arming" (f=1389..1406) past "15 meters" (1429..1482)
    "distant_sandbag_puff": 1468,   # Armed distant 22m sandbag berm explosion puff ("meters")
    "close_range_dud_cut": 1495,    # Hard cut to 5m close-range plywood range barrier
    "plywood_bonk_dud": 1533,       # "closer" (f=1533..1562) comedic hollow wooden BONK dud
}

# Exact Approved Verbatim Script (80 words, 28.00s, en-US-BrianNeural, uniform rate=+10%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_trigger_cup", "start_s": 0.06, "max_end_s": 3.84, "rate": "+10%",
     "text": "Pulling a grenade launcher's trigger ignites powder inside a sealed high-pressure cup."},
    {"id": "s2_35000_psi", "start_s": 3.92, "max_end_s": 7.02, "rate": "+10%",
     "text": "Pressure spikes to 35,000 pounds per square inch."},
    {"id": "s3_gas_bleed", "start_s": 7.12, "max_end_s": 10.78, "rate": "+10%",
     "text": "Instead of slamming the grenade, gas bleeds slowly through small vent holes."},
    {"id": "s4_3000_psi", "start_s": 10.88, "max_end_s": 14.38, "rate": "+10%",
     "text": "It fills a wide low-pressure chamber at just 3,000 PSI."},
    {"id": "s5_gentle_push", "start_s": 14.48, "max_end_s": 17.50, "rate": "+10%",
     "text": "That drop turns brutal recoil into a gentle shoulder push."},
    {"id": "s6_rifled_spin", "start_s": 17.60, "max_end_s": 20.68, "rate": "+10%",
     "text": "Rifled grooves spin the 40-millimeter grenade down the barrel."},
    {"id": "s7_spin_arm_15m", "start_s": 21.00, "max_end_s": 24.90, "rate": "+10%",
     "text": "Spinning force flings safety weights outward, arming it past 15 meters."},
    {"id": "s8_close_dud", "start_s": 25.05, "max_end_s": 27.30, "rate": "+10%",
     "text": "Hit anything closer, and it will not explode."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 10 QA Hero Frames covering opening sweep + all 3 beats + 22m detonation (1A-open, 1A, 1C, 2A, 2B, 2C, 3A, 3B-arm, 3B-blast, 3C)
QA_HERO_FRAMES: tuple[int, ...] = (15, 54, 324, 540, 792, 954, 1152, 1398, 1482, 1560)
QA_SUB_FRAMES: tuple[int, ...] = (324, 1482)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def trigger_and_firing_pin_state(f: float) -> dict[str, float]:
    """M203 trigger pull angle (deg, starts early f=12..73), striker pin travel (m), primer dent [0..1]."""
    ft, fp = float(EV["trigger_pull_click"]), float(EV["firing_pin_ignite"])
    pull = smoothstep(12.0, ft, f)
    pin = smoothstep(ft, fp, f)
    dent = smoothstep(fp - 4.0, fp + 6.0, f)
    return {"trigger_deg": 24.0 * pull, "pin_travel_m": 0.0085 * pin, "primer_dent": dent}


def high_pressure_cup_state(f: float) -> dict[str, float]:
    """Sealed inner copper cup ignition glow [0..1] with live thermal pulsation up to 35,000 PSI."""
    f_ign, f_pk, f_bld = float(EV["firing_pin_ignite"]), float(EV["high_pressure_spike"]), float(EV["vent_gas_bleed"])
    if f < f_ign:
        return {"pressure_psi": 14.7, "glow": 0.0, "rupture_disk_open": 0.0}
    rise = smoothstep(f_ign, f_pk, f)
    bleed_drop = smoothstep(f_bld, float(EV["thoomp_launch"]), f)
    pulse = 1.0 + 0.075 * math.sin((f - f_ign) * 0.24) * (1.0 - 0.5 * bleed_drop)
    psi = 14.7 + (HIGH_PRESSURE_PSI - 14.7) * rise * (1.0 - 0.72 * bleed_drop)
    glow = rise * (1.0 - 0.62 * bleed_drop) * pulse
    rupture = smoothstep(f_bld - 24.0, f_bld + 10.0, f)
    return {"pressure_psi": psi, "glow": clamp(glow, 0.0, 1.0), "rupture_disk_open": rupture}


def vent_bleed_low_chamber_state(f: float) -> dict[str, float]:
    """6-port gas bleed velocity [0..1], outer chamber 3,000 PSI fill, and breech cutaway factor (0=sealed)."""
    f_bld, f_low = float(EV["vent_gas_bleed"]), float(EV["low_pressure_3000"])
    f_op, f_cl = float(EV["cutaway_open"]), float(EV["cutaway_close"])
    cut_b12 = smoothstep(f_op, f_op + 22.0, f) * (1.0 - smoothstep(f_cl - 26.0, f_cl, f))
    cut_b3a = smoothstep(1051.0, 1076.0, f) * (1.0 - smoothstep(1234.0, 1258.0, f))
    cutaway = max(cut_b12, cut_b3a)
    if f < f_bld - 16.0:
        return {"jet_intensity": 0.0, "chamber_psi": 14.7, "fill_frac": 0.0, "cutaway": cutaway}
    f_lch = float(EV["thoomp_launch"])
    turb = 1.0 + 0.12 * math.sin((f - f_bld) * 0.30)
    jet = clamp(smoothstep(f_bld - 16.0, f_bld + 18.0, f) * (1.0 - smoothstep(f_lch, f_lch + 36.0, f)) * turb, 0.0, 1.0)
    fill = smoothstep(f_bld + 4.0, f_low, f)
    vent_decay = 1.0 - 0.85 * smoothstep(f_lch, f_lch + 55.0, f)
    return {"jet_intensity": jet, "chamber_psi": 14.7 + (LOW_PRESSURE_PSI - 14.7) * fill * vent_decay, "fill_frac": fill, "cutaway": cutaway}


def recoil_and_launch_state(f: float) -> dict[str, float]:
    """Gentle shoulder push recoil (-X m, damped spring <= 32 mm) & iconic low-pressure THOOMP muzzle puff."""
    f0 = float(EV["thoomp_launch"])
    if f < f0 or f > 1050.0:
        return {"recoil_x_m": 0.0, "shoulder_push_deg": 0.0, "muzzle_puff": 0.0}
    dt = (f - f0) / float(FPS)
    env = smoothstep(0.0, 0.08, dt) * math.exp(-dt * 2.4)
    recoil_x = -0.032 * env * (1.0 + 0.14 * math.sin(dt * 14.0))
    puff = smoothstep(0.0, 0.03, dt) * math.exp(-dt * 4.5)
    return {"recoil_x_m": recoil_x, "shoulder_push_deg": 3.8 * env, "muzzle_puff": puff}


def vent_port_poses() -> tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...]:
    """Return 6 forward-fanning `(origin, unit_dir)` pairs on copper cup shoulder (`X=0.025..0.028m`)."""
    out: list[tuple[tuple[float, float, float], tuple[float, float, float]]] = []
    for deg_z, deg_y in zip(VENT_PORT_ANGLES_DEG, VENT_PORT_Y_TILT_DEG):
        az, ay = math.radians(deg_z), math.radians(deg_y)
        dx = math.cos(az) * math.cos(ay)
        dy = math.sin(ay) * 0.72
        dz = math.sin(az)
        inv = 1.0 / max(1e-6, math.sqrt(dx * dx + dy * dy + dz * dz))
        d = (dx * inv, dy * inv, dz * inv)
        ox = VENT_PORT_X + 0.0020 * math.cos(az)
        oy = 0.0022 * math.sin(ay)
        oz = 0.0066 * math.sin(az)
        out.append(((ox, oy, oz), d))
    return tuple(out)


def grenade_flight_spin_state(f: float) -> dict[str, Any]:
    """40mm projectile position (m), pitch (deg), and 3,600 RPM cumulative rifled roll angle (rad)."""
    f_lch, f_rif, f_flt = float(EV["thoomp_launch"]), float(EV["rifled_barrel_spin"]), float(EV["spin_flight_start"])
    if f <= 520.0:
        # Subtle micro-vibration strain as 35,000 PSI builds behind sealed cup (f=280..520)
        vib = 0.0007 * smoothstep(260.0, 520.0, f) * math.sin(f * 0.42)
        return {"pos": (0.068 + max(0.0, vib), 0.0, 1.42), "roll_rad": 0.0, "pitch_deg": 0.0, "dist_m": 0.0, "rpm": 0.0}
    if f <= 650.0:
        # Early pressurization creep as vent gas fills expansion space behind warhead base
        u = clamp((f - 520.0) / 130.0, 0.0, 1.0)
        acc = pow(max(0.0, u), 1.85)
        x = lerp(0.068, 0.088, acc)
        return {"pos": (x, 0.0, 1.42), "roll_rad": acc * 0.75, "pitch_deg": 0.0, "dist_m": x - 0.068, "rpm": RIFLING_SPIN_RPM * 0.08 * acc}
    if f <= 868.0:
        u = clamp((f - 650.0) / (868.0 - 650.0), 0.0, 1.0)
        acc = pow(max(0.0, u), 1.35)
        x = lerp(0.088, 0.184, acc)
        return {"pos": (x, 0.0, 1.42), "roll_rad": 0.75 + acc * 4.8, "pitch_deg": 0.0, "dist_m": x - 0.068, "rpm": RIFLING_SPIN_RPM * (0.08 + 0.34 * acc)}
    if f < f_lch:
        return {"pos": (0.068, 0.0, 1.42), "roll_rad": 0.0, "pitch_deg": 0.0, "dist_m": 0.0, "rpm": 0.0}
    if f <= 1050.0:
        t = clamp((f - f_lch) / max(1.0, 1050.0 - f_lch), 0.0, 1.0)
        u = pow(max(0.0, t), 0.95)
        x = lerp(0.068, 2.25, u)
        return {"pos": (x, 0.0, 1.42 + 0.04 * u), "roll_rad": u * 22.0, "pitch_deg": 2.5, "dist_m": x, "rpm": RIFLING_SPIN_RPM * min(1.0, u * 3.0)}
    if f <= 1260.0:
        u = clamp((f - f_rif) / max(1.0, 1260.0 - f_rif), 0.0, 1.0)
        x = lerp(0.068, BARREL_LEN_M + 0.06, u)
        return {"pos": (x, 0.0, 1.42), "roll_rad": u * 28.0, "pitch_deg": 0.0, "dist_m": x, "rpm": RIFLING_SPIN_RPM * smoothstep(0.0, 0.35, u)}
    if f <= 1494.0:
        u = clamp((f - f_flt) / max(1.0, float(EV["distant_sandbag_puff"]) - f_flt), 0.0, 1.0)
        x = lerp(4.5, SANDBAG_22M_POS[0], u)
        z = 1.48 + 0.92 * math.sin(math.pi * u) - 0.53 * u
        pitch = 10.5 * (1.0 - 2.0 * u)
        roll = 28.0 + (f - f_flt) * (RIFLING_SPIN_RPM / 60.0) * (2.0 * math.pi / float(FPS)) * 0.14
        return {"pos": (x, 0.0, z), "roll_rad": roll, "pitch_deg": pitch, "dist_m": x, "rpm": RIFLING_SPIN_RPM}
    return close_range_dud_and_sandbag_state(f)["dud_grenade"]


def safety_weights_arming_state(f: float) -> dict[str, float]:
    """Centrifugal brass safety weights flinging outward (mm) & detonator rotor alignment [0..90 deg] at 15m."""
    f_fl, f_arm = float(EV["safety_weights_fling"]), float(EV["arming_click_15m"])
    if f < f_fl or f >= float(EV["close_range_dud_cut"]):
        return {"weight_offset_mm": 0.0, "rotor_deg": 0.0, "armed": 0.0}
    fling = smoothstep(f_fl, f_arm, f)
    lock_click = smoothstep(f_arm - 4.0, f_arm + 6.0, f)
    return {"weight_offset_mm": 6.2 * fling, "rotor_deg": 90.0 * lock_click, "armed": 1.0 if f >= f_arm else 0.0}


def close_range_dud_and_sandbag_state(f: float) -> dict[str, Any]:
    """Beat 3B distant 22m armed sandbag puff vs Beat 3C comedic 5m close-range plywood BONK dud bounce."""
    f_puff, f_cut, f_bonk = float(EV["distant_sandbag_puff"]), float(EV["close_range_dud_cut"]), float(EV["plywood_bonk_dud"])
    puff_r, puff_op = 0.0, 0.0
    if f_puff <= f < f_cut:
        up = clamp((f - f_puff) / max(1.0, f_cut - f_puff), 0.0, 1.0)
        puff_r = 0.48 + 3.65 * (1.0 - pow(max(0.0, 1.0 - up), 2.5))
        puff_op = smoothstep(0.0, 0.10, up) * (1.0 - 0.22 * up)
    if f < f_cut:
        dud = {"pos": (0.8, 0.0, 1.40), "roll_rad": 0.0, "pitch_deg": 0.0, "dist_m": 0.8, "rpm": 1400.0}
        board_tilt = 0.0
    elif f <= f_bonk:
        u = clamp((f - f_cut) / max(1.0, f_bonk - f_cut), 0.0, 1.0)
        x = lerp(2.2, PLYWOOD_5M_POS[0] - 0.06, u)
        z = lerp(1.40, 1.32, u)
        dud = {"pos": (x, 0.0, z), "roll_rad": u * 14.0, "pitch_deg": -2.0, "dist_m": x, "rpm": 2100.0}
        board_tilt = 0.0
    else:
        dt = (f - f_bonk) / float(FPS)
        x = PLYWOOD_5M_POS[0] - 0.06 - 0.68 * dt * math.exp(-dt * 0.55)
        z_free = 1.32 + 1.88 * dt - 4.90 * dt * dt
        if z_free >= 0.05:
            z = z_free
        else:
            t_b = max(0.0, dt - 0.76)
            z = max(0.04, 0.04 + 0.52 * abs(math.sin(t_b * 7.2)) * math.exp(-t_b * 2.2))
        dud = {"pos": (x, 0.0, z), "roll_rad": 14.0 + dt * 7.5, "pitch_deg": -4.0 - dt * 290.0, "yaw_deg": -20.0 * smoothstep(0.0, 0.35, dt), "dist_m": x, "rpm": 600.0}
        board_tilt = 11.5 * math.sin(min(math.pi, dt * 11.0)) * math.exp(-dt * 2.8)
    return {"sandbag_puff_r": puff_r, "sandbag_puff_op": puff_op, "dud_grenade": dud, "plywood_tilt_deg": board_tilt}


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg) — continuous 1..868 (ZERO opening cut!)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Continuous Shot 1A–2B (1..868): 3/4 establishing push-in -> seamless in-place X-ray dive -> relentless 3D orbital arc
    (1.0,    ( 0.62, -0.88, 1.54), ( 0.060, 0.0, 1.400), 42.0, 3.2, -2.4),
    (54.0,   ( 0.34, -0.74, 1.44), ( 0.050, 0.0, 1.395), 48.0, 3.6, -1.1),
    (110.0,  ( 0.14, -0.60, 1.46), ( 0.048, 0.0, 1.410), 50.0, 6.3, -0.2),
    (190.0,  (-0.08, -0.54, 1.50), ( 0.048, 0.0, 1.418), 52.0, 7.1,  0.9),
    (324.0,  (-0.12, -0.50, 1.35), ( 0.048, 0.0, 1.420), 52.0, 7.1,  1.2),
    (420.0,  ( 0.02, -0.52, 1.49), ( 0.050, 0.0, 1.418), 52.0, 7.1,  0.3),
    (540.0,  ( 0.18, -0.50, 1.48), ( 0.058, 0.0, 1.418), 51.0, 7.1, -1.2),
    (650.0,  ( 0.22, -0.56, 1.35), ( 0.075, 0.0, 1.418), 49.0, 6.3, -0.8),
    (792.0,  ( 0.28, -0.66, 1.47), ( 0.105, 0.0, 1.418), 46.0, 5.6,  0.8),
    (868.0,  ( 0.36, -0.74, 1.50), ( 0.135, 0.0, 1.416), 44.0, 5.0,  1.0),
    # Continuous Shot 2C–3A (869..1260): Dynamic 3/4 THOOMP hero swoop -> smooth whip-in to 3/4 rifled barrel chase
    (869.0,  ( 1.06, -1.12, 1.48), ( 0.180, 0.0, 1.400), 34.0, 4.0, -1.0),
    (954.0,  ( 0.88, -1.04, 1.30), ( 0.190, 0.0, 1.400), 34.5, 4.0,  0.8),
    (1050.0, ( 0.64, -1.16, 1.48), ( 0.180, 0.0, 1.410), 32.5, 4.5,  0.4),
    (1152.0, ( 0.38, -0.84, 1.36), ( 0.210, 0.0, 1.420), 48.0, 5.6,  1.2),
    (1260.0, ( 0.52, -0.90, 1.48), ( 0.290, 0.0, 1.420), 46.0, 5.6, -0.6),
    # Shot 3B (1261..1494): Orbital chase around spinning 40mm grenade -> dramatic 22m sandbag detonation
    (1261.0, ( 5.20, -0.82, 1.66), ( 5.00, 0.0, 1.62),  76.0, 2.4,  0.6),
    (1398.0, (14.80, -0.58, 1.72), (14.60, 0.0, 1.68),  86.0, 2.2,  0.2),
    (1494.0, (18.10, -6.50, 1.38), (22.00, 0.0, 1.55),  32.0, 4.0,  0.0),
    # Shot 3C (1495..1680): Dynamic 3/4 sweep into 5m close-range plywood BONK dud rebound
    (1495.0, ( 3.40, -2.05, 1.46), ( 4.30, 0.0, 1.25),  48.0, 6.3, -1.2),
    (1560.0, ( 4.42, -1.66, 1.22), ( 4.79, 0.0, 1.18),  52.0, 6.3,  0.6),
    (1680.0, ( 3.65, -1.96, 1.02), ( 4.10, 0.0, 0.65),  50.0, 6.3,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts at 868, 1260, 1494; ZERO opening cut!)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    knots = tuple(k for k in _CAM_KNOTS if (k[0] <= 868.0 if f <= 868.0 else (869.0 <= k[0] <= 1260.0 if f <= 1260.0 else (1261.0 <= k[0] <= 1494.0 if f <= 1494.0 else k[0] >= 1495.0))))
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens, fstop, roll = _catmull(k0[3], k1[3], k2[3], k3[3], t), clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 1.8, 7.1), _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}

def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 110.0: return ((-0.12, -0.05, 1.30), (0.24, 0.05, 1.49))
    if f <= 868.0: return ((-0.02, -0.04, 1.38), (0.12, 0.04, 1.46))
    if f <= 1050.0: return ((-0.38, -0.18, 1.15), (0.58, 0.18, 1.62))
    if f <= 1260.0: return ((0.02, -0.04, 1.38), (0.34, 0.04, 1.46))
    if f <= 1494.0:
        gs = grenade_flight_spin_state(f)["pos"]
        return ((gs[0] - 0.10, -0.06, gs[2] - 0.06), (gs[0] + 0.10, 0.06, gs[2] + 0.06))
    dg = close_range_dud_and_sandbag_state(f)["dud_grenade"]["pos"]
    return ((min(dg[0] - 0.25, 3.6), -0.45, max(0.0, dg[2] - 0.35)), (max(dg[0] + 0.35, 5.25), 0.45, max(1.65, dg[2] + 0.35)))
