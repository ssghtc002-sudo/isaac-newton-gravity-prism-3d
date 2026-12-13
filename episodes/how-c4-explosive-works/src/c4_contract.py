"""c4_contract.py — Episode S2-22 `how-c4-explosive-works` Pure-Python SSOT (ZERO `bpy`, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-c4-explosive-works"
AUDIO_VERSION = "v1_c4_explosive_28s"
FPS = 60
TOTAL_FRAMES = 1680
DURATION_S = TOTAL_FRAMES / FPS
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_exterior": "kloppenheim_06_puresky",
    "pbr_desert_ground": "aerial_rocks_04",
    "pbr_concrete_pad": "concrete_floor_worn_001",
    "pbr_steel_hardware": "Metal009",
    "pbr_steel_brushed": "Metal049A",
    "pbr_brass_cap": "Metal017",
    "pbr_aluminum_cap": "Metal038",
    "pbr_wrapper_fabric": "Plastic013A",
    "pbr_ibeam_steel": "rusty_metal_02",
}

# Canonical World Coordinates (Mode C Open Concrete Demolition Test Range; Ground Z=0, Camera on -Y looking +Y)
RANGE_GROUND_Z = 0.0
BENCH_TOP_Z = 0.920
C4_POS: tuple[float, float, float] = (0.0, 0.0, 0.945)
C4_DIMS_M: tuple[float, float, float] = (0.280, 0.051, 0.038)  # Real M112 block: 280 x 51 x 38 mm (1.25 lb)
TORCH_NOZZLE_POS: tuple[float, float, float] = (0.148, 0.0, 1.018)
TORCH_IMPACT_POS: tuple[float, float, float] = (0.068, 0.0, 0.964)
HAMMER_PIVOT_POS: tuple[float, float, float] = (1.012, 0.0, 1.0620)
HAMMER_STRIKE_POS: tuple[float, float, float] = (0.052, 0.0, 0.958)
CUTAWAY_CENTER: tuple[float, float, float] = (0.045, 0.0, 0.945)
BLASTING_CAP_POS: tuple[float, float, float] = (0.008, 0.0, 0.964)
IBEAM_POS: tuple[float, float, float] = (0.0, 0.240, 1.180)
BUNKER_WALL_Y = 3.800

DETONATION_VELOCITY_MS = 8092.0  # Verified C-4 (91% RDX) detonation velocity (~18,100 mph)
RDX_PERCENT = 91.0

BRAND_MARK = "M112 // GOYAL S MO"
BRAND_LOCAL_OFFSET: tuple[float, float, float] = (-0.082, -0.0285, 0.946)

# 4 Cinematic Beats (60 fps, 1680 frames = 28.00 s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_TORCH_FLAME_TEST": (1, 222),
    "B2_HAMMER_IMPACT_AND_MOLECULES": (223, 688),
    "B3_BLASTING_CAP_SHOCKWAVE": (689, 1344),
    "B4_STEEL_BEAM_DETONATION_PAYOFF": (1345, 1680),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_blowtorch_c4_stencil_macro", 1, 108),
    ("1b_calm_candle_wax_burn", 109, 222),
    ("2a_sledgehammer_dent_test", 223, 440),
    ("2b_rdx_lattice_slow_vibrate", 441, 688),
    ("3a_blasting_cap_pressed_in", 689, 906),
    ("3b_spark_8092ms_shockwave_snap", 907, 1344),
    ("4a_detonation_condensation_ring", 1345, 1524),
    ("4b_steel_ibeam_shear_payoff", 1525, 1680),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (222, 440, 688, 1344)

# Frame-Accurate Event Dictionary (Locked +/- 0f to verified voice_manifest.json word boundaries)
EV: dict[str, int] = {
    "torch_ignite": 24,            # "blowtorch" (f=24..53) -> blue propane jet kisses C-4 block
    "wax_burn_calm": 137,          # "burns" (f=137..156) -> calm orange candle-wax flame
    "hammer_swing_start": 245,     # "heavy" (f=245..261) -> robotic steel sledgehammer begins swing
    "hammer_impact": 297,          # "blow" (f=297..315) -> heavy dull thud denting putty flat
    "cutaway_open": 445,           # Beat 2B ("Fire" f=446) -> in-place RDX crystal lattice cutaway
    "molecules_vibrate": 603,      # "tightly" (f=603..623) -> locked molecules vibrate safely
    "cap_insert_click": 824,       # "pressed" (f=824..843) -> metallic blasting cap seats in putty
    "blasting_cap_spark": 919,     # "sparked" (f=919..941) -> electric arc bridges cap filament
    "bgm_silence_start": 949,      # 15.817s exact start of 300ms (18f) 0.00000 digital silence
    "bgm_resume": 967,             # 16.117s exact 300.0ms resume right on blasting-cap detonation
    "shockwave_launch": 967,       # "fires" (f=967..987) -> supersonic shockwave blasts from cap
    "shockwave_8092_rip": 1128,    # "Ripping" (f=1128..1147) -> 8,092 m/s wave rips through brick
    "bonds_snap_cascade": 1262,    # "breaks" (f=1262..1277) -> every RDX bond snaps at once
    "cutaway_close": 1339,         # End of "once" (f=1339) -> seals 100% before Beat 4 blast
    "c4_detonation_boom": 1363,    # "microseconds" (f=1363..1406) -> massive exterior detonation
    "steel_beam_shear": 1495,      # "crushing" (f=1495..1520) -> heavy steel I-beam shears cleanly
}

# Exact Director-Approved Verbatim Script (83 words, 28.00 s, en-US-BrianNeural, uniform rate=+8%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_torch_wax", "start_s": 0.06, "max_end_s": 3.68, "rate": "+8%",
     "text": "Hold a blowtorch to C-4, and it calmly burns like candle wax."},
    {"id": "s2_hammer_test", "start_s": 3.74, "max_end_s": 7.36, "rate": "+8%",
     "text": "Even a heavy sledgehammer blow won't make this plastic explosive detonate."},
    {"id": "s3_slow_bonds", "start_s": 7.42, "max_end_s": 11.48, "rate": "+8%",
     "text": "Fire and impact move too slowly to snap its tightly locked molecules."},
    {"id": "s4_blasting_cap", "start_s": 11.56, "max_end_s": 15.02, "rate": "+8%",
     "text": "Instead, a tiny metal blasting cap sits pressed inside the putty."},
    {"id": "s5_spark_shockwave", "start_s": 15.10, "max_end_s": 18.72, "rate": "+8%",
     "text": "When sparked, that cap fires a supersonic shockwave straight through the brick."},
    {"id": "s6_8000_ms_bonds", "start_s": 18.78, "max_end_s": 22.46, "rate": "+8%",
     "text": "Ripping past eight thousand meters per second, it breaks every bond at once."},
    {"id": "s7_wall_of_gas", "start_s": 22.54, "max_end_s": 26.36, "rate": "+8%",
     "text": "In microseconds, the solid brick turns into a crushing wall of gas."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

# 8 QA Hero Frames covering all 4 beats (1A, 1B, 2A, 2B, 3A, 3B, 4A, 4B)
QA_HERO_FRAMES: tuple[int, ...] = (48, 168, 300, 618, 834, 1176, 1398, 1548)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def torch_and_wax_burn_state(f: float) -> dict[str, float]:
    """Beat 1 propane blowtorch cone [0..1] (extinguished by f=148), calm wax flame & visible scorch."""
    f_ign, f_wax = float(EV["torch_ignite"]), float(EV["wax_burn_calm"])
    if f > 222.0:
        return {"torch_cone": 0.0, "wax_flame": 0.0, "wax_flicker": 0.0, "scorch": 0.90}
    torch = smoothstep(f_ign - 12.0, f_ign + 8.0, f) * (1.0 - smoothstep(118.0, 148.0, f))
    wax = smoothstep(f_ign + 18.0, f_wax, f)
    flicker = 0.86 + 0.14 * math.sin(f * 0.42) * math.cos(f * 0.19)
    scorch = 0.90 * smoothstep(f_ign + 12.0, 174.0, f)
    return {"torch_cone": torch, "wax_flame": wax, "wax_flicker": flicker, "scorch": scorch}


def hammer_impact_state(f: float) -> dict[str, float]:
    """Beat 2A sledgehammer swing: strikes flush at f=297, holds dead-flush inside 7mm dent across f=297..301, then rebounds."""
    f_sw, f_imp, f_dw_end = float(EV["hammer_swing_start"]), float(EV["hammer_impact"]), float(EV["hammer_impact"]) + 4.0
    if f < 223.0 or f > 440.0:
        return {"swing_deg": 62.0, "dent_mm": 7.0 if f >= f_imp else 0.0, "rebound_deg": 0.0, "dwell_deg": 0.0}
    if f < f_imp:
        u = clamp((f - f_sw) / max(1.0, f_imp - f_sw), 0.0, 1.0)
        deg = lerp(62.0, 0.0, u * u * u)
        dent = 7.0 * smoothstep(f_imp - 3.0, f_imp, f)
        return {"swing_deg": deg, "dent_mm": dent, "rebound_deg": 0.0, "dwell_deg": 0.0}
    if f <= f_dw_end:
        return {"swing_deg": 0.0, "dent_mm": 7.0, "rebound_deg": 0.0, "dwell_deg": 0.0}
    dt = (f - f_dw_end) / float(FPS)
    rebound = 14.0 * math.sin(min(math.pi, dt * 8.5)) * math.exp(-dt * 3.8)
    return {"swing_deg": rebound, "dent_mm": 7.0, "rebound_deg": rebound, "dwell_deg": 0.0}


def molecular_cutaway_state(f: float) -> dict[str, float]:
    """In-place C-4 cutaway factor [0..1], RDX vibration amplitude, and supersonic shockwave X front."""
    f_op, f_cl = float(EV["cutaway_open"]), float(EV["cutaway_close"])
    f_shk, f_rip = float(EV["shockwave_launch"]), float(EV["shockwave_8092_rip"])
    f_snp = float(EV["bonds_snap_cascade"])
    cutaway = smoothstep(f_op, f_op + 24.0, f) * (1.0 - smoothstep(f_cl - 28.0, f_cl, f))
    vib = 0.0011 * math.sin(f * 0.35) if f_op <= f < f_shk else 0.0
    if f < f_shk:
        front_x, snap_frac = -0.015, 0.0
    else:
        u = clamp((f - f_shk) / max(1.0, float(EV["cutaway_close"]) - 24.0 - f_shk), 0.0, 1.0)
        front_x = lerp(BLASTING_CAP_POS[0], 0.120, u)
        snap_frac = smoothstep(f_shk + 6.0, f_snp + 42.0, f)
    cap_ins = smoothstep(689.0, float(EV["cap_insert_click"]), f)
    spark_glow = smoothstep(float(EV["blasting_cap_spark"]) - 4.0, float(EV["blasting_cap_spark"]) + 4.0, f) * (
        1.0 - smoothstep(f_shk + 18.0, f_shk + 50.0, f)
    )
    return {
        "cutaway": cutaway, "rdx_vib_m": vib, "shock_front_x": front_x,
        "bond_snap_frac": snap_frac, "cap_inserted": cap_ins, "spark_glow": spark_glow,
        "is_rip_phase": 1.0 if f >= f_rip else 0.0,
    }


def detonation_and_ibeam_state(f: float) -> dict[str, float]:
    """Beat 4 rapid 9f fireball expansion (~1.40m at f=1398), supersonic condensation ring (>1.45x fireball_r) & aftermath."""
    f_det, f_shr = float(EV["c4_detonation_boom"]), float(EV["steel_beam_shear"])
    if f < f_det:
        return {
            "fireball_r": 0.0, "fireball_z": 1.16, "condensation_r": 0.0, "condensation_op": 0.0,
            "ibeam_shear_m": 0.0, "ibeam_lift_m": 0.0, "ibeam_tilt_deg": 0.0, "aftermath_t": 0.0,
        }
    df = f - f_det
    dt = df / float(FPS)
    burst = lerp(0.22, 1.00, smoothstep(0.0, 9.0, df))
    fb_r = 1.12 * burst + 0.36 * (1.0 - math.exp(-max(0.0, dt - 0.10) * 2.4))
    fb_z = 1.32 + 0.44 * smoothstep(f_det, 1412.0, f) + 1.05 * smoothstep(1412.0, 1548.0, f) + 0.50 * smoothstep(1548.0, 1680.0, f)
    ring_r = 0.55 + 2.58 * (dt ** 0.62)
    ring_op = smoothstep(0.0, 0.05, dt) * math.exp(-dt * 1.15) * (1.0 - smoothstep(1425.0, 1460.0, f))
    u_sh = 0.34 * smoothstep(f_det + 6.0, f_shr - 10.0, f) + 0.66 * smoothstep(f_shr - 18.0, f_shr + 74.0, f)
    aft_t = smoothstep(f_det + 4.0, 1548.0, f)
    return {
        "fireball_r": fb_r, "fireball_z": fb_z, "condensation_r": ring_r, "condensation_op": clamp(ring_op, 0.0, 1.0),
        "ibeam_shear_m": 1.38 * u_sh, "ibeam_lift_m": 0.80 * u_sh, "ibeam_tilt_deg": 48.0 * u_sh, "aftermath_t": aft_t,
    }


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, base_fstop, roll_deg) — strictly -Y looking +Y
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Beat 1 (1..222): Macro 68-70mm — larger C-4 block, torch touching putty, |NDC X| <= 0.81
    (1.0,    ( 0.005, -1.36, 1.135), ( 0.005, 0.0, 0.968), 68.0, 2.8, -0.6),
    (108.0,  ( 0.006, -1.34, 1.128), ( 0.006, 0.0, 0.966), 70.0, 2.8, -0.2),
    (222.0,  ( 0.008, -1.35, 1.135), ( 0.006, 0.0, 0.968), 68.0, 2.8,  0.3),
    # Beat 2A (223..440): Sledgehammer flush strike into 7mm dent + concrete dust burst, |NDC X| <= 0.81
    (223.0,  ( 0.048, -1.56, 1.160), ( 0.032, 0.0, 1.035), 58.0, 3.2,  0.0),
    (300.0,  ( 0.040, -1.52, 1.135), ( 0.032, 0.0, 1.020), 58.0, 3.0, -0.5),
    (440.0,  ( 0.038, -1.48, 1.115), ( 0.032, 0.0, 1.010), 58.0, 3.0,  0.0),
    # Beat 2B (441..688): Shifted right (tgt X=0.074, 95-96mm) -> olive wrapper & top I-beam cleanly off-screen
    (441.0,  ( 0.074, -0.78, 1.022), ( 0.074, 0.0, 0.946), 95.0, 3.2,  0.2),
    (576.0,  ( 0.074, -0.76, 1.020), ( 0.074, 0.0, 0.946), 96.0, 3.2,  0.3),
    (688.0,  ( 0.074, -0.78, 1.022), ( 0.074, 0.0, 0.946), 95.0, 3.2,  0.1),
    # Beat 3 (689..1344): Shifted right (tgt X=0.074, 95mm, pitched slightly down) -> wrapper & I-beam 100% off-screen
    (689.0,  ( 0.074, -0.840, 1.056), ( 0.074, 0.0, 0.946), 95.0, 3.2, -0.2),
    (834.0,  ( 0.074, -0.835, 1.054), ( 0.074, 0.0, 0.946), 95.0, 3.2,  0.0),
    (967.0,  ( 0.074, -0.832, 1.052), ( 0.074, 0.0, 0.946), 95.0, 3.2,  0.2),
    (1176.0, ( 0.074, -0.832, 1.052), ( 0.074, 0.0, 0.945), 95.0, 3.2, -0.2),
    (1344.0, ( 0.074, -0.840, 1.056), ( 0.074, 0.0, 0.946), 95.0, 3.4,  0.0),
    # Beat 4 (1345..1680): Pulled-back 33mm proving-pad shot -> full cauliflower fireball, Mach halo, sky & I-beam
    (1345.0, ( 0.090, -6.55, 1.560), ( 0.000, 0.16, 1.460), 34.0, 4.4,  0.0),
    (1398.0, ( 0.110, -7.45, 1.720), ( 0.000, 0.20, 1.540), 33.0, 4.8,  0.4),
    (1548.0, ( 0.140, -7.75, 1.780), ( 0.000, 0.24, 1.620), 33.0, 5.0, -0.3),
    (1680.0, ( 0.160, -7.90, 1.820), ( 0.000, 0.26, 1.660), 33.0, 5.0,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting hard cuts at 222, 440, 688, 1344)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 222.0:
        knots = tuple(k for k in _CAM_KNOTS if k[0] <= 222.0)
    elif f <= 440.0:
        knots = tuple(k for k in _CAM_KNOTS if 223.0 <= k[0] <= 440.0)
    elif f <= 688.0:
        knots = tuple(k for k in _CAM_KNOTS if 441.0 <= k[0] <= 688.0)
    elif f <= 1344.0:
        knots = tuple(k for k in _CAM_KNOTS if 689.0 <= k[0] <= 1344.0)
    else:
        knots = tuple(k for k in _CAM_KNOTS if k[0] >= 1345.0)
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 11.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero focus AABB per beat synced 100% with `cinema_camera.hero_focus_aabb_at`."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff <= 222.0:
        return ((-0.145, -0.032, 0.922), (0.155, 0.032, 1.045))
    if ff <= 440.0:
        return ((-0.145, -0.050, 0.922), (0.215, 0.050, 1.235))
    if ff <= 688.0:
        return ((0.008, -0.026, 0.926), (0.128, 0.020, 0.964))
    if ff <= 1344.0:
        return ((0.002, -0.026, 0.926), (0.128, 0.020, 1.012))
    det = detonation_and_ibeam_state(ff)
    hx = 0.80 + det["ibeam_shear_m"] * 0.62
    hz_hi = min(2.90, max(1.55, 1.55 + 0.95 * det["aftermath_t"]))
    hz_lo = 0.65
    return ((-hx, -0.25, hz_lo), (hx, 0.65, hz_hi))

