"""flashbang_contract.py — Episode #12 `how-flashbang-works` Pure-Python SSOT (ZERO `bpy`, <= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-flashbang-works"
AUDIO_VERSION = "v1_flashbang_works_30s"
FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / FPS  # 30.00s
RES_X, RES_Y = 1080, 1920

ASSET_IDS: dict[str, str] = {
    "hdri_breach": "studio_small_09",
    "hdri_fill": "kloppenheim_06_puresky",
    "pbr_gun_steel": "Metal009",
    "pbr_gun_cut": "Metal046B",
    "pbr_fuze_metal": "Metal032",
    "pbr_concrete_wall": "cracked_concrete_wall",
    "pbr_concrete_floor": "concrete_floor_worn_001",
    "pbr_mat_vinyl": "Leather034D",
    "pbr_tactical_cloth": "denim_fabric",
}

# Canonical World Coordinates (Mode D Dark Concrete Tactical Breach Room; camera on -Y/-X looking +Y)
GRENADE_POS = (0.0, 0.0, 1.050)
GRENADE_HEIGHT_M, GRENADE_HEX_R_M, GRENADE_WALL_M = 0.133, 0.022, 0.0042
VENT_HOLE_R_M = 0.0045
VENT_ROW_Z: tuple[float, ...] = (-0.0205, 0.0010, 0.0215)
FUZE_BASE_Z, FUZE_TOP_Z = 1.092, 1.135
FUSE_COL_TOP_Z, FUSE_COL_BOT_Z = 1.102, 1.052
PIN_REST_POS = (-0.028, 0.000, 1.112)
LEVER_HINGE_POS = (0.024, 0.000, 1.108)
BRAND_MARK, BRAND_POS = "M84 // GOYAL S MO", (0.000, -0.0199, 1.0946)
M84_BEAT4_POS = (-0.340, 1.850, 0.032)

# Tactical Test Dummy & Anatomical Macro Chambers (+Y inside same continuous breach room)
DUMMY_STAND_POS = (0.0, 1.850, 0.0)
DUMMY_HEAD_POS = (0.0, 1.840, 1.620)
CHAR_FACE_POS = (0.0, 1.832, 1.698)
CHAR_EYE_R_POS = (-0.030, 1.836, 1.706)
CHAR_EAR_R_POS = (-0.078, 1.908, 1.677)
EYE_POS = (-0.032, 1.778, 1.635)
RETINA_POS = (-0.020, 1.782, 1.635)
EARDRUM_POS = (-0.088, 1.840, 1.622)
INNER_EAR_POS = (-0.068, 1.840, 1.622)
MAT_CENTER = (0.0, 2.860, 0.0)
MAT_TOP_Z, FLOOR_Z = 0.085, 0.0

# 4 Cinematic Beats (60 fps, 1800 frames = 30.00s)
BEATS: dict[str, tuple[int, int]] = {
    "B1_PIN_LEVER_FUSE": (1, 380),
    "B2_MAGNESIUM_INTACT_BODY": (381, 801),
    "B3_VENT_BLAST_RETINA_BLEACH": (802, 1314),
    "B4_175DB_EAR_SLOSH_DROP": (1315, 1800),
}

SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_pin_spoon_macro", 1, 185),
    ("1b_fuse_delay_angled_cutaway", 186, 410),
    ("2_magnesium_low_angle_seal", 411, 801),
    ("3a_vent_blast_char_recoil", 802, 1033),
    ("3b_char_eye_ecu_flash", 1034, 1110),
    ("3c_retina_7m_candela_bleach", 1111, 1314),
    ("4a_char_ear_175db_agony", 1315, 1430),
    ("4b_inner_ear_fluid_slosh", 1431, 1650),
    ("4c_grounded_crouch_cover_ears", 1651, 1800),
)

HARD_CUT_PRE_FRAMES: tuple[int, ...] = (185, 410, 1033, 1110, 1314, 1430, 1650)

# Frame-Accurate Event Dictionary (Synced +/- 0.5f to Voice & Foley)
EV: dict[str, int] = {
    "pin_pull": 57,
    "pin_clear": 114,
    "lever_snap": 141,
    "striker_click": 198,
    "fuse_spark": 220,
    "fuse_burn_end": 376,
    "magnesium_ignite": 472,
    "steel_ring_stress": 601,
    "cutaway_close_start": 720,
    "cutaway_sealed": 774,
    "bgm_silence_start": 784,
    "bgm_resume": 802,
    "flashbang_detonate": 802,
    "vent_jets_peak": 925,
    "retina_dive": 1034,
    "retina_overload": 1139,
    "retina_whiteout": 1288,
    "ear_shockwave_hit": 1528,
    "tinnitus_shimmer": 1560,
    "canal_fluid_slosh": 1641,
    "dummy_stumble": 1672,
    "dummy_mat_thud": 1741,
}

# Exact Director-Approved Verbatim Voiceover (87 words, en-US-BrianNeural @ +6%, atempo = 1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_pin_lever", "start_s": 0.06, "max_end_s": 3.04, "rate": "+6%",
     "text": "Pull a flashbang's pin, and the spring-loaded lever snaps away."},
    {"id": "s2_striker_fuse", "start_s": 3.12, "max_end_s": 6.24, "rate": "+6%",
     "text": "A striker sparks a fuse burning for one and a half seconds."},
    {"id": "s3_magnesium_intact", "start_s": 6.32, "max_end_s": 10.62, "rate": "+6%",
     "text": "Inside, magnesium powder flashes violently, yet the steel body stays intact."},
    {"id": "s4_no_shrapnel", "start_s": 10.70, "max_end_s": 13.02, "rate": "+6%",
     "text": "Not a single piece of deadly shrapnel flies out."},
    {"id": "s5_vent_blast", "start_s": 13.38, "max_end_s": 17.16, "rate": "+6%",
     "text": "Instead, blinding light and hot gas blast through circular side holes."},
    {"id": "s6_retina_bleach", "start_s": 17.24, "max_end_s": 21.88, "rate": "+6%",
     "text": "Seven million candela instantly overloads and bleaches your retina, turning everything pure white."},
    {"id": "s7_175db_ear", "start_s": 21.96, "max_end_s": 26.62, "rate": "+6%",
     "text": "At the same instant, a 175-decibel sound blast slams your inner ear."},
    {"id": "s8_fluid_drop", "start_s": 26.70, "max_end_s": 29.40, "rate": "+6%",
     "text": "It violently sloshes your balance fluid until you drop."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 3, "max_chars": 22, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (75, 290, 560, 845, 1072, 1185, 1378, 1635, 1755)


def clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def lerp(a: float, b: float, t: float) -> float: return a + (b - a) * t
def lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))
def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0: return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def pin_pull_offset_x(f: float) -> float:
    """Cotter pull-pin extraction along -X (0.0m seated -> -0.145m free @ f=57..114)."""
    if f <= 57.0: return 0.0
    u = clamp((f - 57.0) / 57.0, 0.0, 1.0)
    return -0.145 * (0.25 * u + 0.75 * smoothstep(0.0, 1.0, u))


def lever_spoon_pose(f: float) -> tuple[bool, tuple[float, float, float], tuple[float, float, float]]:
    """Spring-loaded M201A1 safety lever `(visible, loc, rot_rad)`: seated -> snaps & tumbles off +X/+Z (f=141..228)."""
    if f <= 141.0:
        return (True, LEVER_HINGE_POS, (0.0, 0.0, 0.0))
    if f > 235.0:
        return (False, (0.48, 0.08, 0.85), (0.6, 5.4, 1.8))
    t = (f - 141.0) / 87.0
    x = LEVER_HINGE_POS[0] + 0.34 * t
    y = LEVER_HINGE_POS[1] + 0.06 * t
    z = LEVER_HINGE_POS[2] + 0.14 * t - 0.36 * (t * t)
    return (True, (x, y, z), (0.4 * t, 4.9 * t, 1.4 * t))


def striker_angle_deg(f: float) -> float:
    """Spring-driven striker hammer rotation (0 deg cocked -> 108 deg primer impact @ f=190..198)."""
    if f <= 190.0: return 0.0
    if f <= 198.0:
        u = clamp((f - 190.0) / 8.0, 0.0, 1.0)
        return 108.0 * (u * u)
    if f <= 210.0:
        u = (f - 198.0) / 12.0
        return 108.0 - 4.5 * math.sin(math.pi * u) * (1.0 - u)
    return 108.0


def fuse_burn_progress(f: float) -> float:
    """Normalized [0..1] 1.5s pyrotechnic delay fuse burn down internal column (f=220..376)."""
    if f <= 220.0: return 0.0
    if f >= 376.0: return 1.0
    u = (f - 220.0) / 156.0
    return clamp(0.15 * u + 0.85 * smoothstep(0.0, 1.0, u), 0.0, 1.0)


def fuse_ember_z(f: float) -> float:
    """Active burning fuse spark Z coordinate inside the M201A1 delay column."""
    return lerp(FUSE_COL_TOP_Z, FUSE_COL_BOT_Z, fuse_burn_progress(f))


def cutaway_open_ratio(f: float) -> float:
    """Machined `-Y` cutaway door open state: 1.0 open (B1-B2) -> smoothly closes & locks 0.0 (f=720..774) before blast."""
    if f <= 720.0: return 1.0
    if f >= 774.0: return 0.0
    return 1.0 - smoothstep(720.0, 774.0, f)


def magnesium_flash_intensity(f: float) -> float:
    """Internal magnesium powder core glow (f=472..780) + 7M candela vent blast flash (f=802..1033)."""
    if f < 468.0: return 0.0
    if f <= 715.0:
        u = smoothstep(472.0, 560.0, f)
        flicker = 0.88 + 0.12 * math.sin(f * 0.65)
        return clamp(0.95 * u * flicker, 0.0, 1.0)
    if f < 802.0:
        return clamp(0.42 * (1.0 - smoothstep(720.0, 784.0, f)), 0.0, 1.0)
    if f <= 1033.0:
        dt = (f - 802.0) / float(FPS)
        atk = smoothstep(802.0, 808.0, f)
        decay = 0.72 * math.exp(-dt * 1.15) + 0.28 * math.exp(-dt * 0.28)
        return clamp(atk * decay, 0.0, 1.0)
    return 0.0


def vent_jet_scale(f: float) -> float:
    """Normalized [0..1] radial length of superheated gas & light jets blasting from circular side holes (f=802..1033)."""
    if f < 802.0 or f > 1033.0: return 0.0
    if f <= 925.0: return smoothstep(802.0, 836.0, f) * (0.85 + 0.15 * smoothstep(836.0, 925.0, f))
    return max(0.0, 1.0 - smoothstep(935.0, 1033.0, f))


def retina_bleach_progress(f: float) -> float:
    """Normalized [0..1] 7M candela retinal photoreceptor overload -> pure-white bleaching (f=1034..1314)."""
    if f < 1034.0 or f > 1314.0: return 0.0
    if f <= 1139.0: return 0.24 * smoothstep(1034.0, 1139.0, f)
    if f <= 1288.0: return lerp(0.24, 1.0, smoothstep(1139.0, 1288.0, f))
    return 1.0 - 0.10 * smoothstep(1288.0, 1314.0, f)


def ear_pressure_wave(f: float) -> float:
    """175-dB acoustic overpressure wave amplitude hitting eardrum & ossicles (f=1490..1640)."""
    if f < 1490.0 or f > 1640.0: return 0.0
    dt = (f - 1528.0) / float(FPS)
    if dt < 0.0:
        return smoothstep(1490.0, 1528.0, f) * 0.35
    return clamp(math.exp(-dt * 2.1) * (0.68 + 0.32 * math.cos(dt * 42.0)), 0.0, 1.0)


def canal_slosh_angle_rad(f: float) -> float:
    """Violent endolymph balance fluid slosh angle inside the 3 semicircular canals (f=1605..1760)."""
    if f < 1605.0 or f > 1765.0: return 0.0
    env = smoothstep(1605.0, 1641.0, f) * (1.0 - smoothstep(1715.0, 1765.0, f))
    return 0.62 * env * math.sin((f - 1641.0) * 0.24)


def dummy_drop_pose(f: float) -> dict[str, Any]:
    """Comedic `@zackdfilms` off-balance stagger (f=1672..1708) -> drop onto tactical mat (f=1708..1741) -> bounce."""
    if f <= 1672.0:
        flinch = 4.5 * smoothstep(802.0, 818.0, f) * (1.0 - smoothstep(840.0, 920.0, f))
        return {"sway_roll_deg": 0.0, "tip_pitch_deg": flinch, "arm_flail_deg": flinch * 2.5, "com_offset": (0.0, 0.0, 0.0)}
    if f <= 1708.0:
        u = (f - 1672.0) / 36.0
        sway = 18.0 * math.sin(u * math.pi * 2.1) * (0.4 + 0.6 * u)
        pitch = 16.0 * (u ** 1.5)
        flail = 55.0 * math.sin(u * math.pi * 3.2)
        return {"sway_roll_deg": sway, "tip_pitch_deg": pitch, "arm_flail_deg": flail, "com_offset": (0.06 * math.sin(u * 6.0), 0.12 * u, -0.04 * u)}
    if f <= 1741.0:
        u = clamp((f - 1708.0) / 33.0, 0.0, 1.0)
        e = u * u
        return {
            "sway_roll_deg": lerp(14.0, 5.0, e),
            "tip_pitch_deg": lerp(16.0, 89.5, e),
            "arm_flail_deg": lerp(48.0, 72.0, u),
            "com_offset": (lerp(0.03, 0.04, u), lerp(0.12, 0.56, e), lerp(-0.04, -0.78, e)),
        }
    t2 = clamp((f - 1741.0) / 59.0, 0.0, 1.0)
    bounce_z = 0.045 * abs(math.sin(math.pi * 2.0 * t2)) * math.exp(-4.6 * t2)
    return {
        "sway_roll_deg": 5.0 + 2.0 * math.exp(-5.0 * t2) * math.sin(t2 * 14.0),
        "tip_pitch_deg": 89.5 - 2.5 * bounce_z * 16.0,
        "arm_flail_deg": 72.0 - 18.0 * smoothstep(0.0, 0.6, t2),
        "com_offset": (0.04, 0.58 + 0.04 * smoothstep(0.0, 0.5, t2), -0.78 + bounce_z),
    }


# 9:16 Cinema Camera Knots (frame, cam_loc, target_loc, lens_mm, fstop, roll_deg)
_CAM_KNOTS: tuple[tuple[float, tuple[float, float, float], tuple[float, float, float], float, float, float], ...] = (
    # Seg 0A (f=1..185): 1A Macro Pin/Spoon Release (56mm front-left 3/4 macro clearing pull ring & bottom base cap!)
    (1.0,    (-0.160, -0.448, 1.074), (-0.014, 0.000, 1.046), 55.5, 2.8,  1.0),
    (75.0,   (-0.156, -0.440, 1.072), (-0.014, 0.000, 1.046), 56.0, 2.8,  0.8),
    (185.0,  (-0.150, -0.432, 1.070), (-0.010, 0.000, 1.046), 56.5, 2.8,  0.5),
    # Seg 0B (f=186..410): 1B Tight Angled Right-3/4 Cutaway diving into striker, delay fuse & Mg-AN mix
    (186.0,  ( 0.150, -0.376, 1.076), ( 0.000, 0.000, 1.042), 54.0, 3.0, -2.2),
    (290.0,  ( 0.144, -0.370, 1.070), ( 0.000, 0.000, 1.040), 55.0, 3.0, -1.8),
    (410.0,  ( 0.136, -0.364, 1.062), ( 0.000, 0.000, 1.038), 56.0, 3.2, -1.2),
    # Seg 0C (f=411..1033): 1C Low-Angle Heroic Mg Ignition -> Pull-Back framing Blast, Soldier & Wall Branding
    (411.0,  (-0.140, -0.372, 0.996), ( 0.000, 0.000, 1.038), 52.0, 3.2,  1.0),
    (560.0,  (-0.136, -0.368, 0.994), ( 0.000, 0.000, 1.038), 52.5, 3.2,  0.8),
    (774.0,  (-0.112, -0.408, 1.032), ( 0.000, 0.000, 1.034), 50.0, 3.4, -0.2),
    (845.0,  (-0.092, -0.585, 1.072), ( 0.000, 0.080, 1.132), 36.0, 4.4, -0.6),
    (1033.0, (-0.078, -0.605, 1.068), ( 0.000, 0.090, 1.138), 35.5, 4.6, -0.4),
    # Seg 1 (f=1034..1110): Tight Macro ECU directly onto wide-open right eye (radial iris + cornea flash glint)
    (1034.0, (-0.040,  1.540, 1.705), (-0.026, 1.832, 1.705), 76.0, 4.0,  0.4),
    (1072.0, (-0.036,  1.608, 1.706), (-0.030, 1.832, 1.706), 84.0, 4.4,  0.0),
    (1110.0, (-0.032,  1.662, 1.706), (-0.030, 1.832, 1.706), 92.0, 4.8,  0.0),
    # Seg 2 (f=1111..1314): Smooth Anatomical Orbital/Retina Macro Cutaway (f/5.0 crisp bone cavity + 7M-cd bleaching fovea)
    (1111.0, (-0.042,  1.622, 1.635), (-0.032, 1.778, 1.6335), 64.0, 4.8,  0.4),
    (1210.0, (-0.038,  1.628, 1.634), (-0.032, 1.778, 1.6335), 66.0, 5.0,  0.0),
    (1314.0, (-0.035,  1.632, 1.634), (-0.032, 1.778, 1.6335), 68.0, 5.0, -0.3),
    # Seg 3 (f=1315..1430): Smooth Head Side Profile & Hand Clutching Ear in Agony (f/6.0-6.2 crisp sleeve weave + face)
    (1315.0, (-0.580,  1.430, 1.688), (-0.030, 1.858, 1.675), 42.0, 6.0, -1.2),
    (1375.0, (-0.500,  1.495, 1.684), (-0.042, 1.872, 1.676), 46.0, 6.2, -1.5),
    (1430.0, (-0.415,  1.565, 1.680), (-0.056, 1.886, 1.677), 52.0, 6.2, -1.0),
    # Seg 4 (f=1431..1650): ~16% Tighter Hero Inner Ear Macro (~48-50% vertical height, clear above y=1470 subtitle zone!)
    (1431.0, (-0.193,  1.732, 1.624), (-0.0736, 1.8374, 1.6216), 85.0, 5.2, -0.3),
    (1528.0, (-0.189,  1.735, 1.623), (-0.0736, 1.8374, 1.6216), 86.5, 5.2, -0.1),
    (1615.0, (-0.185,  1.739, 1.623), (-0.0736, 1.8374, 1.6216), 88.0, 5.4,  0.3),
    (1650.0, (-0.184,  1.740, 1.623), (-0.0736, 1.8374, 1.6216), 88.5, 5.4,  0.2),
    # Seg 5 (f=1651..1800): Dramatic Low 3/4 Kneeling Angle showing Combat Boots on Z=0 Floor + Smoking M84 + Wall Branding
    (1651.0, (-0.980,  0.340, 0.920), ( 0.120, 2.240, 0.740), 22.6, 4.2,  0.3),
    (1741.0, (-0.960,  0.380, 0.840), ( 0.120, 2.300, 0.660), 22.8, 4.4, -0.1),
    (1800.0, (-0.950,  0.390, 0.830), ( 0.120, 2.310, 0.655), 23.0, 4.4,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 Cinema Camera Pose (piecewise Catmull-Rom respecting clean cuts at 185, 410, 1033, 1110, 1314, 1430, 1650)."""
    f = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if f <= 185.0: knots = _CAM_KNOTS[0:3]
    elif f <= 410.0: knots = _CAM_KNOTS[3:6]
    elif f <= 1033.0: knots = _CAM_KNOTS[6:11]
    elif f <= 1110.0: knots = _CAM_KNOTS[11:14]
    elif f <= 1314.0: knots = _CAM_KNOTS[14:17]
    elif f <= 1430.0: knots = _CAM_KNOTS[17:20]
    elif f <= 1650.0: knots = _CAM_KNOTS[20:24]
    else: knots = _CAM_KNOTS[24:]
    seg = next((i for i in range(len(knots) - 1) if f <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = clamp((f - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens, fstop, roll = _catmull(k0[3], k1[3], k2[3], k3[3], t), clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.2, 6.4), _catmull(k0[5], k1[5], k2[5], k3[5], t)
    ss = next((name for name, f0, f1 in SUBSHOTS if f0 <= f <= f1), SUBSHOTS[0][0])
    return {"subshot": ss, "loc": loc, "tgt": tgt, "lens": lens, "fstop": fstop, "roll_deg": roll}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active hero mechanical/character/anatomical focus AABB per beat for 8-corner 9:16 framing QA."""
    if f <= 185.0: return ((-0.032, -0.020, 1.058), (0.024, 0.020, 1.132))
    if f <= 801.0: return ((-0.024, -0.021, 0.996), (0.024, 0.021, 1.132))
    if f <= 1033.0:
        r = lerp(0.026, 0.068, vent_jet_scale(f))
        return ((-r, -r, 0.985), (r, r, 1.138))
    if f <= 1110.0:
        u = smoothstep(1034.0, 1110.0, f)
        return ((lerp(-0.048, -0.044, u), 1.820, lerp(1.682, 1.688, u)), (lerp(-0.008, -0.016, u), 1.852, lerp(1.722, 1.716, u)))
    if f <= 1314.0: return ((-0.046, 1.764, 1.621), (-0.018, 1.792, 1.649))
    if f <= 1430.0:
        u = smoothstep(1315.0, 1430.0, f)
        return ((lerp(-0.102, -0.094, u), lerp(1.838, 1.878, u), lerp(1.622, 1.644, u)), (lerp(-0.008, -0.052, u), 1.934, lerp(1.732, 1.712, u)))
    if f <= 1650.0: return ((-0.083, 1.829, 1.610), (-0.064, 1.846, 1.634))
    u = smoothstep(1708.0, 1741.0, f)
    return ((lerp(-0.28, -0.20, u), lerp(1.72, 2.02, u), 0.00), (lerp(0.32, 0.44, u), lerp(2.12, 2.66, u), lerp(1.72, 1.18, u)))
