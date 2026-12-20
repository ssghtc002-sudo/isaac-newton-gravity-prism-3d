"""iphones_contract.py — Pure-Python SSOT for S3-09 `how-many-iphones-stop-bullet` (ZERO `bpy`, <= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-many-iphones-stop-bullet"
AUDIO_VERSION = "v1_iphones_bullet_20s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1200, 1080, 1920
DURATION_S = TOTAL_FRAMES / float(FPS)  # 20.00 s

# Mode B Bright Clinical Ballistic Tech Lab palette & real CC0 assets
ASSET_IDS: dict[str, str] = {
    "hdri_lab": "hospital_room_2",
    "pbr_titanium": "Metal009",
    "pbr_copper": "Metal048B",
    "pbr_anodized": "Metal032",
    "pbr_bench": "concrete_floor_02",
    "bullet_glb": "bullet_9mm_parabellum.glb",
    "pistol_glb": "pistol_glock_9mm.glb",
    "camera_glb": "high_speed_camera.glb",
}
CLINICAL_BG_LINEAR: tuple[float, float, float] = (0.58, 0.65, 0.72)

# 7 Sleek Upright Smartphones in CNC Anodized Rack (2.5x hero macro scale, bullet travels +X along Y=0, Z=0)
N_PHONES = 7
PHONE_H, PHONE_W, PHONE_THICK = 0.3600, 0.1760, 0.0300
PHONE_HALF_H, PHONE_HALF_W, PHONE_HALF_T = 0.5 * PHONE_H, 0.5 * PHONE_W, 0.5 * PHONE_THICK
PHONE_PITCH_X = 0.0820
PHONE_XS: tuple[float, ...] = tuple(round(i * PHONE_PITCH_X, 4) for i in range(N_PHONES))
RACK_X0, RACK_X1 = -0.0620, PHONE_XS[-1] + 0.0620
RACK_CENTER_X = 0.5 * (RACK_X0 + RACK_X1)
RACK_Z_BOT, RACK_Z_TOP = -0.2280, -0.1780
Z_BENCH_TOP = RACK_Z_BOT

# Internal sandwich layer local X bounds inside each phone ([-0.0150 .. +0.0150])
LAYER_BOUNDS: dict[str, tuple[float, float]] = {
    "front_glass": (-0.0150, -0.0116),
    "oled_screen": (-0.0116, -0.0094),
    "pcb_board":   (-0.0094, -0.0054),
    "lithium_bat": (-0.0054,  0.0066),
    "alum_frame":  ( 0.0066,  0.0114),
    "back_glass":  ( 0.0114,  0.0150),
}
CUTAWAY_END_FRAME = 864

# 9mm Parabellum Bullet & Coaxial Pistol Rig
PISTOL_MUZZLE_X = -0.4600
BULLET_SPAWN_X = PISTOL_MUZZLE_X
BULLET_RADIUS, BULLET_LEN = 0.0145, 0.0440
BULLET_STOP_X = PHONE_XS[4] + 0.0040  # Stops embedded inside Phone #5 (idx=4), Phones #6-#7 untouched
BULLET_MUSHROOM_RAD_MAX, BULLET_MUSHROOM_LEN_MIN = 1.82, 0.54

# 100% In-World 3D Diegetic Branding (flush laser-etched directly on continuous anodized rack front, |NDC X| <= 0.80)
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: tuple[float, float, float] = (RACK_CENTER_X, -0.1354, -0.2030)

# Beats, Subshots & Editorial Hard Cuts (CONSTANT interpolation on pre-cut frames)
BEATS: dict[str, tuple[int, int]] = {
    "B1A_MACRO_IMPACT": (1, 78),
    "B1B_ROW_SHATTER": (79, 246),
    "B2_CUTAWAY_LAYERS": (247, 564),
    "B3_DECEL_STOP_FIVE": (565, 864),
    "B4_THERMAL_RUNAWAY": (865, 1200),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_macro_oled_impact", 1, 78),
    ("1b_seven_phone_reveal", 79, 246),
    ("2_cutaway_sandwich", 247, 564),
    ("3_decel_stop_phone5", 565, 864),
    ("4_battery_swell_smoke", 865, 1200),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 246, 864)

# Event Dictionary (locked +/-1f to voice_manifest.json & real Foley)
EV: dict[str, int] = {
    "pistol_fire": 4,
    "bullet_whiz": 12,
    "phone1_impact": 24,
    "phone1_shatter": 178,
    "phone2_impact": 216,
    "cutaway_open": 247,
    "phone3_impact": 390,
    "highlight_glass": 390,
    "phone3_alum_tear": 432,
    "highlight_aluminum": 430,
    "phone3_batt_punch": 489,
    "highlight_battery": 486,
    "phone4_impact": 605,
    "phone4_exit": 680,
    "phone5_impact": 747,
    "bgm_silence_start": 810,  # 13.50s -> 13.85s = exact 350ms digital BGM silence (peak=0.00000)
    "bullet_dead_stop": 815,
    "bgm_resume": 831,
    "battery_hiss": 976,
    "battery_swell": 1004,
    "smoke_burst": 1042,
    "smoke_peak": 1135,
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (53 words, natural BrianNeural delivery, zero fluff)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1a_hook_slams", "start_s": 0.08, "max_end_s": 2.40, "rate": "+2%",
     "text": "A bullet slams into a row of iPhones."},
    {"id": "b1b_phone_one", "start_s": 2.48, "max_end_s": 4.10, "rate": "+2%",
     "text": "Phone one shatters instantly."},
    {"id": "b2_layers", "start_s": 4.25, "max_end_s": 9.35, "rate": "+2%",
     "text": "Inside each phone, the bullet has to tear through glass, aluminum, and a dense lithium battery."},
    {"id": "b3_stops_five", "start_s": 9.55, "max_end_s": 14.30, "rate": "+2%",
     "text": "Every phone steals more speed until the bullet finally stops inside phone five."},
    {"id": "b4_thermal_smoke", "start_s": 14.60, "max_end_s": 18.60, "rate": "+2%",
     "text": "Then the punctured batteries begin to hiss, swell, and burst into smoke."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans",
    "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62,
    "margin_v": 395,  # 1920 - 395 = 1525 px (locked inside Y=1470..1540)
    "outline_px": 4,
    "shadow_px": 2,
    "max_words": 3,
    "max_chars": 22,
    "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (24, 56, 152, 310, 404, 444, 496, 630, 818, 1020, 1130)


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


def phone_impact_frame(idx: int) -> int:
    """Return impact frame for phone index 0..6 (Phones #6 and #7 are never hit -> 9999)."""
    table = (EV["phone1_impact"], EV["phone2_impact"], EV["phone3_impact"], EV["phone4_impact"], EV["phone5_impact"], 9999, 9999)
    return table[idx]


def phone_exit_frame(idx: int) -> int:
    """Return exact backplane breach frame for pierced Phones #1-#4 (Phones #5-#7 never exit -> 9999)."""
    return (123, 277, 465, 650, 9999, 9999, 9999)[idx]


def phone_shatter_progress(idx: int, f: float) -> float:
    """Return [0..1] fracture & shatter progress for phone `idx` (0 for pristine Phones #6-#7)."""
    f0 = phone_impact_frame(idx)
    if f0 >= 9000 or f < f0:
        return 0.0
    if idx == 0:
        return clamp(0.45 * smoothstep(24.0, 62.0, f) + 0.55 * smoothstep(138.0, 178.0, f), 0.0, 1.0)
    return smoothstep(float(f0), float(f0) + 34.0, f)


def mushroom_factor(f: float) -> float:
    """Progressive copper-lead mushrooming across Phones #1 -> #5."""
    ff = float(f)
    return clamp(
        0.16 * smoothstep(24.0, 140.0, ff)
        + 0.24 * smoothstep(200.0, 350.0, ff)
        + 0.28 * smoothstep(398.0, 520.0, ff)
        + 0.22 * smoothstep(605.0, 710.0, ff)
        + 0.10 * smoothstep(735.0, 816.0, ff),
        0.0,
        1.0,
    )


def bullet_pose(f: float) -> tuple[float, float, float, float]:
    """Return `(nose_x, rad_scale, len_scale, spin_rad)` from muzzle to dead stop in Phone #5."""
    ff = float(f)
    mf = mushroom_factor(ff)
    rad_s = lerp(1.0, BULLET_MUSHROOM_RAD_MAX, mf)
    len_s = lerp(1.0, BULLET_MUSHROOM_LEN_MIN, mf)
    p1_front = PHONE_XS[0] - PHONE_HALF_T
    p2_front = PHONE_XS[1] - PHONE_HALF_T
    p3_front = PHONE_XS[2] - PHONE_HALF_T
    p4_front = PHONE_XS[3] - PHONE_HALF_T
    p5_front = PHONE_XS[4] - PHONE_HALF_T

    if ff <= 4.0:
        return (PISTOL_MUZZLE_X, 1.0, 1.0, 0.0)
    if ff <= 24.0:
        u = (ff - 4.0) / 20.0
        return (lerp(PISTOL_MUZZLE_X, p1_front + 0.004, u ** 0.94), rad_s, len_s, u * 12.0)
    if ff <= 178.0:
        u = smoothstep(24.0, 178.0, ff)
        return (lerp(p1_front + 0.004, PHONE_XS[0] + PHONE_HALF_T + 0.008, u), rad_s, len_s, 12.0 + 4.0 * u)
    if ff <= 216.0:
        u = (ff - 178.0) / 38.0
        return (lerp(PHONE_XS[0] + PHONE_HALF_T + 0.008, p2_front + 0.004, u), rad_s, len_s, 16.0 + 3.0 * u)
    if ff <= 390.0:
        u = smoothstep(216.0, 390.0, ff)
        return (lerp(p2_front + 0.004, p3_front + 0.004, u), rad_s, len_s, 19.0 + 3.2 * u)
    if ff <= 605.0:
        u = smoothstep(390.0, 605.0, ff)
        return (lerp(p3_front + 0.004, p4_front + 0.004, u), rad_s, len_s, 22.2 + 2.4 * u)
    if ff <= 747.0:
        u = smoothstep(605.0, 747.0, ff)
        return (lerp(p4_front + 0.004, p5_front + 0.002, u ** 0.88), rad_s, len_s, 24.6 + 1.1 * u)
    if ff <= 815.0:
        u = smoothstep(747.0, 815.0, ff)
        return (lerp(p5_front + 0.002, BULLET_STOP_X + 0.005, u ** 0.72), rad_s, len_s, 25.7 + 0.35 * u)
    dt = (ff - 815.0) / float(FPS)
    recoil = 0.005 * math.exp(-dt * 7.5) * math.cos(dt * 18.0)
    return (BULLET_STOP_X + recoil, rad_s, len_s, 26.05)


def battery_swell_factor(idx: int, f: float) -> float:
    """Return [0..1] pouch battery thermal-runaway swelling for punctured Phones #1-#4 (staggered)."""
    if idx > 3:
        return 0.0
    stagger = float(idx) * 8.0
    return smoothstep(float(EV["battery_swell"]) - 12.0 + stagger, float(EV["smoke_burst"]) + 38.0 + stagger, float(f))


def thermal_hiss_factor(idx: int, f: float) -> float:
    """Return [0..1] glowing orange-amber thermal edge spark / vent intensity for Phones #1-#4."""
    if idx > 3:
        return 0.0
    stagger = float(idx) * 6.0
    ff = float(f)
    rise = smoothstep(float(EV["battery_hiss"]) - 8.0 + stagger, float(EV["battery_hiss"]) + 28.0 + stagger, ff)
    pulse = 0.82 + 0.18 * math.sin(ff * 0.45 + idx * 1.7)
    return clamp(rise * pulse, 0.0, 1.0)


def smoke_plume_progress(idx: int, f: float) -> float:
    """Return [0..1] thermal-runaway organic smoke plume rise progress for Phones #1-#4."""
    if idx > 3:
        return 0.0
    stagger = float(idx) * 7.0
    return smoothstep(float(EV["smoke_burst"]) - 10.0 + stagger, float(EV["smoke_peak"]) + 45.0 + stagger, float(f))


def layer_highlight_weights(f: float) -> dict[str, float]:
    """Sequential diegetic glow pulses during Beat 2 ('glass, aluminum, and a dense lithium battery')."""
    ff = float(f)
    def _pulse(t0: float, pk0: float, pk1: float, t1: float) -> float:
        return clamp(smoothstep(t0, pk0, ff) * (1.0 - smoothstep(pk1, t1, ff)), 0.0, 1.0)
    return {
        "glass": _pulse(378.0, 390.0, 418.0, 434.0),
        "aluminum": _pulse(420.0, 432.0, 464.0, 480.0),
        "battery": _pulse(474.0, 489.0, 532.0, 556.0),
    }


# Segmented 9:16 Cinema Camera Knots per editorial shot: (frame, loc, tgt, lens_mm, fstop, roll_deg)
_SHOT_KNOTS: tuple[tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...], ...] = (
    # Shot 1A (f=1..78): 85mm Macro of 9mm slamming into Phone #1's optically flat OLED screen
    (
        (1.0,  (-0.740, -1.260, 0.055), (-0.018, 0.000, -0.025), 85.0, 2.8, -0.4),
        (24.0, (-0.700, -1.220, 0.048), (-0.012, 0.000, -0.025), 86.0, 2.8, -0.6),
        (56.0, (-0.660, -1.240, 0.052), (-0.005, 0.000, -0.022), 84.0, 2.8, -0.2),
        (78.0, (-0.640, -1.250, 0.055), ( 0.000, 0.000, -0.020), 82.0, 2.8,  0.0),
    ),
    # Shot 1B (f=79..246): Dynamic front-3/4 medium-close (62-64mm) matching "Phone one shatters" + GOYAL S MO!
    (
        (79.0,  (-0.840, -1.620, 0.145), (0.148, 0.000, -0.068), 63.0, 3.6,  0.4),
        (152.0, (-0.700, -1.580, 0.125), (0.164, 0.000, -0.070), 63.5, 3.6,  0.2),
        (195.0, (-0.540, -1.600, 0.115), (0.168, 0.000, -0.068), 63.5, 3.6, -0.1),
        (246.0, (-0.380, -1.660, 0.110), (0.168, 0.000, -0.065), 62.0, 3.6, -0.3),
    ),
    # Beats 2 & 3 Continuous (f=247..864): Dynamic 3/4 macro push-in -> parallax arc -> full 5-phone reveal at f=818!
    (
        (247.0, (-0.120, -1.540, 0.105), (0.185, 0.000, -0.060), 55.0, 4.2, -0.4),
        (310.0, (-0.060, -1.480, 0.095), (0.195, 0.000, -0.062), 57.0, 4.2, -0.3),
        (404.0, ( 0.020, -1.360, 0.072), (0.215, 0.000, -0.066), 60.5, 4.5,  0.2),
        (444.0, ( 0.140, -1.340, 0.065), (0.222, 0.000, -0.068), 61.5, 4.5,  0.3),
        (496.0, ( 0.280, -1.360, 0.072), (0.228, 0.000, -0.066), 60.5, 4.5,  0.2),
        (565.0, ( 0.440, -1.440, 0.088), (0.242, 0.000, -0.062), 57.5, 4.2, -0.2),
        (630.0, ( 0.540, -1.500, 0.100), (0.258, 0.000, -0.058), 55.5, 4.0, -0.4),
        (747.0, ( 0.360, -1.920, 0.120), (0.248, 0.000, -0.048), 47.5, 3.8, -0.2),
        (818.0, ( 0.215, -2.060, 0.130), (0.246, 0.000, -0.046), 46.5, 3.8,  0.0),
        (864.0, ( 0.190, -2.100, 0.135), (0.246, 0.000, -0.046), 46.0, 3.8,  0.0),
    ),
    # Beat 4 (f=865..1200): ~20% tighter oblique front-3/4 (~18 deg off profile) — swelling, craters, flames, soot & sparks!
    (
        (865.0,  (-0.360, -1.840, 0.120), (0.244, 0.000,  0.022), 46.5, 4.0, -0.2),
        (976.0,  (-0.345, -1.855, 0.138), (0.245, 0.000,  0.036), 46.5, 4.0,  0.0),
        (1020.0, (-0.335, -1.865, 0.152), (0.245, 0.000,  0.048), 46.5, 4.0,  0.2),
        (1130.0, (-0.305, -1.945, 0.210), (0.246, 0.000,  0.086), 45.5, 4.2,  0.3),
        (1200.0, (-0.285, -1.995, 0.240), (0.246, 0.000,  0.102), 45.0, 4.2,  0.2),
    ),
)


def _eval_shot_knots(knots: tuple[Any, ...], f: float) -> dict[str, Any]:
    seg = len(knots) - 2
    for i in range(len(knots) - 1):
        if f <= knots[i + 1][0]:
            seg = i
            break
    f0, l0, t0, le0, fs0, r0 = knots[seg]
    f1, l1, t1, le1, fs1, r1 = knots[seg + 1]
    u = smoothstep(f0, f1, f)
    return {
        "loc": lerp3(l0, l1, u),
        "tgt": lerp3(t0, t1, u),
        "lens": lerp(le0, le1, u),
        "fstop": lerp(fs0, fs1, u),
        "roll_deg": lerp(r0, r1, u),
    }


def camera_pose_at(f: float) -> dict[str, Any]:
    """Deterministic 9:16 camera pose across all 4 editorial shots (hard cuts at f=78, 246, 864)."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff <= 78.0:
        return _eval_shot_knots(_SHOT_KNOTS[0], ff)
    if ff <= 246.0:
        return _eval_shot_knots(_SHOT_KNOTS[1], ff)
    if ff <= 864.0:
        return _eval_shot_knots(_SHOT_KNOTS[2], ff)
    return _eval_shot_knots(_SHOT_KNOTS[3], ff)


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active focal hero AABB `(min_xyz, max_xyz)` for 9:16 NDC 8-corner framing QA."""
    ff = float(f)
    if ff <= 78.0:
        return ((-0.055, -PHONE_HALF_W, -0.155), (0.045, PHONE_HALF_W, 0.155))
    if ff <= 246.0:
        # Shot 1B medium-close hero: Phone #1 shattering + Phones #2-#4 & GOYAL S MO rack
        return ((-0.025, -0.135, RACK_Z_BOT), (PHONE_XS[3] + 0.025, 0.125, PHONE_HALF_H))
    if ff <= 750.0:
        pose = camera_pose_at(ff)
        tx = float(pose["tgt"][0])
        return ((tx - 0.090, -PHONE_HALF_W, -0.165), (tx + 0.095, PHONE_HALF_W, 0.165))
    if ff <= 864.0:
        # Full 5-pierced-phone + intact #6/#7 reveal at frame_0818 ("five"): ALL 7 phones strictly inside |NDC X| <= 0.85!
        return ((RACK_X0, -0.135, RACK_Z_BOT), (RACK_X1, 0.125, PHONE_HALF_H))
    return ((RACK_X0, -0.135, RACK_Z_BOT), (RACK_X1, 0.125, 0.440))
