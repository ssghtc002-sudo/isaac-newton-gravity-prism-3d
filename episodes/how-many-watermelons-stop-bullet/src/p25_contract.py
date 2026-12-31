"""p25_contract.py — Pure-Python V7 SSOT for S3-25 `how-many-watermelons-stop-bullet` (ZERO bpy; <= 345L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_bullet_cinema as SBC  # noqa: E402
from studio_wave4_qa import make_wave4_qa_frames  # noqa: E402

Vec3 = tuple[float, float, float]

SLUG = EPISODE_SLUG = "how-many-watermelons-stop-bullet"
AUDIO_VERSION = "v7"
FPS, TOTAL_FRAMES, DURATION_S = 60, 1320, 22.00
RES_X, RES_Y = 1080, 1920
SENSOR_H_MM = SENSOR_H_EFF_MM = 36.0
SENSOR_W_MM = SENSOR_W_EFF_MM = 36.0 * (float(RES_X) / float(RES_Y))  # 20.25 mm
STACK_DROP_FRAME = TOTAL_FRAMES + 5  # 1325: strict inclusive last-frame visibility safety

# Sunlit Outdoor Range, Weathered Timber Bench & Exact Collinear Ballistic Axis (X=0.000, Z_LINE=0.970)
Z_TABLE = Z_BENCH = 0.856  # Leaves exact 9.0mm cradle clearance under MELON_RAD=0.105 (Z_LINE - R = 0.865)
Z_LINE = 0.970
Y_MUZZLE = -0.800
BULLET_LEN, BULLET_DIAM, BULLET_RAD = 0.0158, 0.00902, 0.00451
ACT1_MUZZLE_POS = MUZZLE_POS = (0.000, Y_MUZZLE, Z_LINE)
ACT1_TARGET_POS = TARGET_POS = (0.000, 0.000, Z_LINE)
ACT1_MUZZLE_DIR = GLOCK_AIM_DIR = (0.000, 1.000, 0.000)

# 5 Picnic Watermelons (260mm L x 210mm Dia, 4mm pole clearance, 9mm cradle elevation above tabletop)
N_MELONS = 5
MELON_LEN, MELON_DIAM, MELON_RAD = 0.260, 0.210, 0.105
MELON_HALF_Y = 0.5 * MELON_LEN  # 0.130 m
MELON_PITCH = 0.264             # 4 mm pole clearance
MELON_CENTERS_Y: tuple[float, ...] = tuple(round(MELON_HALF_Y + i * MELON_PITCH, 4) for i in range(N_MELONS))
Y_SINGLE_FRONT, Y_SINGLE_BACK = 0.000, MELON_LEN
Y_ROW_FRONT, Y_ROW_BACK = 0.000, MELON_CENTERS_Y[-1] + MELON_HALF_Y  # 1.316 m
Y_BULLET_STOP = 1.240  # Stops dead inside Melon #5 ruby pulp (76mm short of rear rind exit!)
Y_SHOT1_END = 0.720
SHOT1_IMPACT_FRAME = 134  # Exact bullet-nose rind contact + instant explosive burst frame

# Backyard Range Camera Bounds & Grounded Hero Position (+16cm back from bench edge -> zero wrist clipping!)
BENCH_Y0, BENCH_Y1, BENCH_W = -1.140, 1.450, 0.940
ROOM_X_MIN, ROOM_X_MAX, ROOM_Y_MIN, ROOM_Y_MAX, ROOM_Z_MIN, ROOM_Z_MAX = -4.50, 4.50, -3.50, 4.50, 0.00, 3.60
CAM_X_LIMIT, CAM_Y_MIN, CAM_Y_MAX, CAM_Z_MIN, CAM_Z_MAX = 4.20, -3.20, 4.20, 0.45, 3.20

HERO_POS = HERO_ROOT_POS = (0.000, 1.940, 0.000)
HERO_EYES_WORLD: Vec3 = (0.000, 1.810, 1.625)
HERO_HEAD_CENTER: Vec3 = (0.000, 1.880, 1.630)
HERO_CROWN_WORLD: Vec3 = (0.000, 1.885, 1.755)

# Locked VO/SFX Events (100% synced to audio/gen_voice.py, gen_sfx.py & voice_manifest.json!)
EV: dict[str, int] = {
    "trigger_pull": 1, "shot1_fire": 2, "fire_1": 2, "brass_casing_1": 16, "bullet_cam_1": 22,
    "melon1_hit": 132, "shot1_hit": 134, "act1_hit": 134, "melon1_burst": 150, "mist_peak": 264,
    "rewind_start": 380, "rewind_end": 430,
    "row_start": 436, "row_lock": 526,
    "shot2_fire": 539, "fire_2": 539, "brass_casing_2": 553, "bullet_cam_2": 557,
    "teardown_start": 583, "melon_2_burst": 756, "melon_3_burst": 864, "melon_4_burst": 966, "teardown_end": 1050,
    "bgm_silence_start": 1085,  # 18.0833s
    "bullet_stop": 1097,        # 18.2833s (dead-stop inside Melon #5!)
    "bgm_resume": 1103,         # 18.3833s (exact 300ms silence)
    "hero_relief": 1156,
    "headshot_fire": 1244, "headshot_impact": 1248, "headshot_exit": 1252,
}

# 12-Beat 9:16 Cinema Arc (3 genuinely distinct >=48 deg Cutaway angles; ZERO 10% jump-cut!)
BEATS: dict[str, tuple[int, int]] = {
    "1A_GLOCK_BULLET_CAM": (1, 124),
    "1B_MELON1_DETONATION": (125, 192),
    "1B2_HERO_REACT_CU": (193, 240),
    "1C_HYDRO_MIST_BLAST": (241, 376),
    "2A_BANKED_REWIND": (377, 434),
    "2B_FIVE_MELON_ROW": (435, 534),
    "3_SHOT2_BULLET_CAM": (535, 582),
    "4A_CUTAWAY_OBLIQUE_M1_M2": (583, 755),
    "4B_CUTAWAY_LOW_CHAIN_M2_M4": (756, 985),
    "4C_MELON5_MACRO_STOP": (986, 1154),
    "6A_HERO_RELIEF_SMILE": (1155, 1243),
    "6B_V7_SHOCK_HEADSHOT": (1244, 1320),
}
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (124, 192, 240, 434, 534, 582, 755, 985, 1154, 1243)
CUTAWAY_RANGE: tuple[int, int] = (583, 1154)
BULLET_VIS_RANGES: tuple[tuple[int, int], ...] = ((2, 430), (539, 1154))
HERO_WINDOWS: tuple[tuple[int, int], ...] = ((193, 240), (435, 534), (1155, 1320))

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 400, "outline_px": 3.5, "shadow_px": 0,
    "max_words": 4, "max_chars": 26, "max_end_s": 20.68,
}
SUBTITLE_QA_FRAMES: tuple[int, ...] = (90, 660, 1185)
QA_HERO_FRAMES: list[int] = make_wave4_qa_frames(
    TOTAL_FRAMES, EV, fps=FPS, extra_frames=SUBTITLE_QA_FRAMES, cuts=HARD_CUT_PRE_FRAMES, step_s=0.25,
)

# Continuous monotonic Shot-2 trajectory: nose contacts y=0.000 at EXACT f=582, breaches immediately at f=583!
_SHOT2_KNOTS: tuple[tuple[float, float], ...] = (
    (539.0, Y_MUZZLE), (546.0, -0.715), (556.0, -0.560), (582.0, -0.008),
    (583.0, 0.004), (588.0, 0.022), (636.0, 0.148), (682.0, 0.264),
    (730.0, 0.402), (756.0, 0.478), (782.0, 0.528), (826.0, 0.652),
    (864.0, 0.748), (888.0, 0.792), (930.0, 0.905), (966.0, 0.992),
    (1002.0, 1.056), (1038.0, 1.132), (1068.0, 1.196), (1085.0, 1.228), (1097.0, Y_BULLET_STOP),
)

_SHAKES: tuple[tuple[float, float], ...] = (
    (134.0, 0.011), (150.0, 0.006),
    (444.0, 0.003), (464.0, 0.003), (484.0, 0.003), (504.0, 0.003), (524.0, 0.004),
    (584.0, 0.005), (682.0, 0.005), (756.0, 0.006), (864.0, 0.006), (966.0, 0.006),
    (1002.0, 0.005), (1097.0, 0.007), (1248.0, 0.011),
)


def _piecewise_y(f: float, knots: tuple[tuple[float, float], ...]) -> float:
    if f <= knots[0][0]: return knots[0][1]
    if f >= knots[-1][0]: return knots[-1][1]
    for (fa, ya), (fb, yb) in zip(knots, knots[1:]):
        if fa <= f <= fb:
            return SA.lerp(ya, yb, (f - fa) / max(1e-6, fb - fa))
    return knots[-1][1]


def bullet_pos_at(f: float) -> Vec3:
    """Exact collinear 9mm trajectory: nose meets rind strictly at f=134 (Shot 1) and f=582 (Shot 2), stops inside M5."""
    ff = float(f)
    if ff <= 2.0:
        y = Y_MUZZLE
    elif ff <= 12.0:
        y = SA.lerp(Y_MUZZLE, -0.710, (ff - 2.0) / 10.0)
    elif ff <= 22.0:
        y = SA.lerp(-0.710, -0.610, (ff - 12.0) / 10.0)
    elif ff <= 124.0:
        y = SA.lerp(-0.610, -0.068, (ff - 22.0) / 102.0)
    elif ff <= 134.0:
        y = SA.lerp(-0.068, -0.008, (ff - 124.0) / 10.0)
    elif ff <= 240.0:
        y = SA.lerp(-0.008, 0.560, SA.clamp((ff - 134.0) / 106.0, 0.0, 1.0) ** 0.72)
    elif ff <= 376.0:
        y = SA.lerp(0.560, Y_SHOT1_END, SA.smoothstep(240.0, 376.0, ff))
    elif ff <= 430.0:
        y = SA.lerp(Y_SHOT1_END, Y_MUZZLE, SA.smootherstep(380.0, 430.0, ff))
    elif ff < 539.0:
        y = Y_MUZZLE
    elif ff <= 1097.0:
        y = _piecewise_y(ff, _SHOT2_KNOTS)
    elif ff <= 1108.0:
        u = (ff - 1097.0) / 11.0
        y = Y_BULLET_STOP - 0.0024 * math.sin(math.pi * u) * math.exp(-1.6 * u)
    else:
        y = Y_BULLET_STOP
    return (0.000, y, Z_LINE)


def act1_bullet_pos_at(f: float) -> Vec3:
    return bullet_pos_at(f)


def bullet_scale_at(f: float) -> float:
    """1.38x open-air Bullet-Cam scale, settling cleanly to 1.08x macro scale inside Cutaway for bold readability."""
    ff = float(f)
    if 583.0 <= ff <= 1154.0:
        return 1.08
    return SBC.v38_bullet_hero_scale(ff, ((2, 132), (539, 581)), hero_scale=1.38, ramp=6)


def bullet_mushroom_at(f: float) -> float:
    """Progressive copper-jacket mushrooming (0.0 -> 1.0) across Melons #2-#5 drag into dead-stop (holds 1.0 to f1154)."""
    ff = float(f)
    if ff <= 682.0:
        return 0.0
    if ff >= 1097.0:
        return 1.0
    return SA.smoothstep(682.0, 1097.0, ff) ** 0.85


def gun_slide_recoil(f: float) -> float:
    ff = float(f)
    for f0 in (2.0, 539.0):
        if f0 <= ff < f0 + 24.0:
            if ff <= f0 + 3.0:
                return -0.036 * (1.0 - (1.0 - SA.clamp((ff - f0) / 3.0, 0.0, 1.0)) ** 3.5)
            return -0.036 * (1.0 - SA.smoothstep(f0 + 3.0, f0 + 24.0, ff))
    return 0.0


def is_hero_beat(f: float) -> bool:
    fi = int(round(float(f)))
    return any(a <= fi <= b for a, b in HERO_WINDOWS)


def _add3(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _cutaway_1c_end_pose() -> tuple[Vec3, Vec3]:
    tgt_e = (0.00, 0.22, 1.01)
    loc_e = SBC.v38_enhance_orbit_dolly((1.22, -0.26, 1.08), tgt_e, 1.0, orbit_deg=11.0, dolly_m=0.07, arc_z=0.018)
    return loc_e, tgt_e


def camera_pose_at(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    """Return `(loc, tgt, lens_mm, fstop, focus_m, roll_deg)` across all 12 dynamic 9:16 cinema beats."""
    ff = float(f)
    if ff <= 124.0:  # 1A: 0ms Glock fire + recoil -> 10f whip -> locked Hero Bullet-Cam Chase
        return SBC.v38_shot1_cam_blend(
            ff, gun_loc=(0.46, -0.86, 1.00), gun_tgt=(0.00, -0.84, 0.965),
            gun_lens=36.0, gun_fstop=2.8, bullet_pos_fn=bullet_pos_at, beat1a_end=124,
            f_fire=2, f_whip0=12, f_whip1=22, travel_dir=(0.0, 1.0, 0.0),
            side_sign=1.0, lens_bc=31.0, fstop_bc=5.6,
        )
    if 535.0 <= ff <= 582.0:  # 3: Shot 2 Glock fire -> 10f whip -> locked Hero Bullet-Cam Chase
        return SBC.v38_shot2_cam_blend(
            ff, gun_loc=(0.46, -0.86, 1.00), gun_tgt=(0.00, -0.84, 0.965),
            gun_lens=36.0, gun_fstop=2.8, bullet_pos_fn=bullet_pos_at, f_fire=539,
            f_whip_delay=7, whip_frames=10, travel_dir=(0.0, 1.0, 0.0),
            side_sign=1.0, lens_bc=31.0, fstop_bc=5.6,
        )

    roll = 0.0
    if ff <= 192.0:  # 1B: Violent Melon #1 front-3/4 detonation — ENTIRE Hero unclipped inside frame (zero right-edge slice!)
        u = SA.clamp((ff - 125.0) / 67.0, 0.0, 1.0)
        tgt = SA.lerp3((0.00, 0.36, 1.12), (0.00, 0.38, 1.13), u)
        loc = SBC.v38_enhance_orbit_dolly((0.50, -1.26, 1.22), tgt, u, orbit_deg=4.2, dolly_m=0.08, arc_z=0.012)
        lens, fstop, focus = SA.lerp(31.5, 33.5, u), 4.5, math.dist(loc, (0.0, MELON_CENTERS_Y[0], Z_LINE))
    elif ff <= 240.0:  # 1B2: Protected Hero CU reaction (eyes/catchlights crisp; sky behind!)
        u = SA.smootherstep(193.0, 240.0, ff)
        loc = SA.lerp3((0.46, 0.64, 1.44), (0.38, 0.76, 1.46), u)
        tgt = SA.lerp3((0.00, 1.84, 1.54), (0.00, 1.84, 1.56), u)
        lens, fstop, focus = SA.lerp(50.0, 54.0, u), 2.8, math.dist(loc, HERO_EYES_WORLD)
    elif ff <= 376.0:  # 1C: High-speed side-3/4 orbit around Voronoi chunks & fine radial droplets
        u = SA.clamp((ff - 241.0) / 135.0, 0.0, 1.0)
        tgt = SA.lerp3((0.00, 0.16, 1.00), (0.00, 0.22, 1.01), u)
        loc = SBC.v38_enhance_orbit_dolly((1.22, -0.26, 1.08), tgt, u, orbit_deg=11.0, dolly_m=0.07, arc_z=0.018)
        lens, fstop, focus = SA.lerp(35.0, 37.0, u), 4.5, math.dist(loc, tgt)
    elif ff <= 434.0:  # 2A: Damped -4.5 deg banked Rewind landing centered on Glock+Ransom Rest (rear vise <= 0.70 NDC!)
        u = SA.smootherstep(377.0, 434.0, ff)
        loc0, tgt0 = _cutaway_1c_end_pose()
        cy_raw = SA.clamp(bullet_pos_at(ff)[1], -0.80, 0.24)
        cy_land = SA.lerp(cy_raw, -0.90, SA.smoothstep(404.0, 426.0, ff))
        cy = SA.lerp(tgt0[1], cy_land, SA.smoothstep(377.0, 388.0, ff))
        tgt = (0.00, cy, SA.lerp(tgt0[2], 0.96, u))
        loc_x = SA.lerp(loc0[0], 1.18, u) + 0.05 * math.sin(math.pi * u)
        loc_y = SA.lerp(loc0[1], cy - 0.06, SA.smoothstep(377.0, 392.0, ff))
        loc = (loc_x, loc_y, SA.lerp(loc0[2], 1.04, u) + 0.014 * math.sin(math.pi * u))
        lens, fstop, focus = SA.lerp(37.0, 31.0, u), 5.6, math.dist(loc, tgt)
        roll = SBC.v38_rewind_bank_deg(ff, 380, 430, peak_deg=-4.5)
    elif ff <= 534.0:  # 2B: 5 ripe striped watermelons thump down onto persistent pale-pine chock cradles
        u = SA.clamp((ff - 435.0) / 99.0, 0.0, 1.0)
        tgt = SA.lerp3((0.00, 0.72, 1.14), (0.00, 0.78, 1.16), u)
        loc = SBC.v38_enhance_orbit_dolly((1.68, -1.24, 1.42), tgt, u, orbit_deg=-6.5, dolly_m=0.10, arc_z=0.016)
        lens, fstop, focus = SA.lerp(26.0, 28.0, u), 5.6, math.dist(loc, (0.0, MELON_CENTERS_Y[2], Z_LINE))
    elif ff <= 755.0:  # 4A: Front-Oblique Macro (-45 deg az, +15 deg elev, 46mm) — Melons #1-#2 entry & carve
        u = SA.clamp((ff - 583.0) / 172.0, 0.0, 1.0)
        cy = SA.clamp(bullet_pos_at(ff)[1], 0.04, 0.46)
        loc = (SA.lerp(0.48, 0.44, u), cy - SA.lerp(0.46, 0.41, u), SA.lerp(1.14, 1.10, u))
        tgt = (-0.010, cy + 0.012, Z_LINE)
        lens, fstop, focus = SA.lerp(44.0, 48.0, u), 14.0, math.dist(loc, (0.0, cy, Z_LINE))
    elif ff <= 985.0:  # 4B: Low Rear-3/4 Chain Recoil (+39 deg az, -5 deg elev, 32mm -> 84 deg cut!) — Melons #2-#4 shudder
        u = SA.clamp((ff - 756.0) / 229.0, 0.0, 1.0)
        cy = SA.clamp(bullet_pos_at(ff)[1], 0.48, 1.00)
        loc = (SA.lerp(0.64, 0.60, u), cy + SA.lerp(0.52, 0.38, u), SA.lerp(0.905, 0.925, u))
        tgt = (-0.010, cy - 0.018, Z_LINE + 0.008)
        lens, fstop, focus = SA.lerp(31.5, 34.5, u), 14.0, math.dist(loc, (0.0, cy, Z_LINE))
    elif ff <= 1154.0:  # 4C: Tight Eye-Level Macro Push-In & Orbit (-18->+14 deg, 45->52mm -> 50 deg cut!) — M5 Stop!
        u = SA.smootherstep(986.0, 1154.0, ff)
        cy_raw = SA.clamp(bullet_pos_at(ff)[1], 1.02, Y_BULLET_STOP)
        cy_t = SA.lerp(cy_raw, Y_BULLET_STOP - 0.008, SA.smoothstep(1068.0, 1112.0, ff))
        ang = math.radians(SA.lerp(-18.0, 14.0, u))
        rad = SA.lerp(0.52, 0.42, u)
        tgt = (-0.010, cy_t, Z_LINE)
        loc = (tgt[0] + rad * math.cos(ang), tgt[1] + rad * math.sin(ang), SA.lerp(1.015, 0.978, u))
        lens, fstop, focus = SA.lerp(45.0, 52.0, u), 11.0, math.dist(loc, (0.0, cy_raw, Z_LINE))
    elif ff <= 1243.0:  # 6A: Sunlit Hero relief smile with intact Melon #5 + bench wreckage clearly visible in foreground bokeh!
        u = SA.smootherstep(1155.0, 1243.0, ff)
        loc = SA.lerp3((0.26, 0.28, 1.15), (0.24, 0.44, 1.19), u)
        tgt = SA.lerp3((0.00, 1.66, 1.32), (0.00, 1.72, 1.37), u)
        lens, fstop, focus = SA.lerp(35.0, 39.0, u), 2.8, math.dist(loc, HERO_EYES_WORLD)
    else:  # 6B: Direct-cut V7 forehead bullet-hole climax (coaxially refined in p25_acting_polish for bright sky through hole!)
        u = SA.smootherstep(1244.0, 1320.0, ff)
        loc = SA.lerp3((0.26, 0.96, 1.48), (0.28, 0.94, 1.50), u)
        tgt = SA.lerp3((0.00, 1.86, 1.58), (0.00, 1.86, 1.60), u)
        lens, fstop, focus = 46.0, 5.6, math.dist(loc, HERO_EYES_WORLD)

    fi = int(round(ff))
    if fi not in HARD_CUT_PRE_FRAMES and (fi - 1) not in HARD_CUT_PRE_FRAMES:
        dl_s, dt_s = SBC.v38_damped_shakes(ff, _SHAKES)
        dl_h, dr_h = SBC.loop_handheld_offset(ff, TOTAL_FRAMES, lens, amp_m=0.0016, amp_deg=0.12)
        loc = _add3(_add3(loc, dl_s), dl_h)
        tgt = _add3(tgt, dt_s)
        roll += dr_h
    return (loc, tgt, float(lens), float(fstop), max(0.05, float(focus)), float(roll))


def camera_pose_tuple(f: float) -> tuple[Vec3, Vec3, float, float, float, float]:
    return camera_pose_at(f)


def hero_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Return active hero subject 3D AABB for 8-corner NDC framing & subtitle-clearance verification."""
    ff = float(f)
    if ff <= 12.0 or (535.0 <= ff <= 546.0):
        return ((-0.025, -0.92, 0.90), (0.025, -0.78, 1.01))
    if ff <= 124.0 or (546.0 < ff <= 582.0):
        bp = bullet_pos_at(ff)
        return ((bp[0] - 0.0065, bp[1] - 0.0110, bp[2] - 0.0065), (bp[0] + 0.0065, bp[1] + 0.0110, bp[2] + 0.0065))
    if ff <= 192.0:
        return ((-0.105, 0.000, 0.865), (0.105, 0.260, 1.075))
    if ff <= 240.0:
        return ((-0.12, 1.78, 1.44), (0.12, 1.98, 1.755))
    if ff <= 376.0:
        return ((-0.130, 0.040, 0.875), (0.130, 0.340, 1.135))
    if ff <= 434.0:
        cy = SA.clamp(bullet_pos_at(ff)[1], -0.90, 0.24)
        return ((-0.08, cy - 0.08, 0.90), (0.08, cy + 0.08, 1.05))
    if ff <= 534.0:
        return ((-0.105, 0.000, 0.865), (0.105, 1.316, 1.075))
    if ff <= 985.0:
        cy = SA.clamp(bullet_pos_at(ff)[1], 0.08, 1.00)
        return ((-0.08, cy - 0.06, 0.90), (0.008, cy + 0.06, 1.04))
    if ff <= 1154.0:
        cy = SA.clamp(bullet_pos_at(ff)[1], 1.04, 1.24)
        return ((-0.055, cy - 0.055, 0.915), (0.008, cy + 0.045, 1.025))
    return ((-0.11, 1.78, 1.46), (0.11, 1.98, 1.755))


def hero_gaze_target_at(f: float) -> Vec3:
    """Eye-led gaze target: tracks Melon #1 blast -> each falling melon (M2..M5) -> camera lens relief."""
    ff = float(f)
    if ff < 145.0:
        return (0.0, MELON_CENTERS_Y[0], Z_LINE)
    if ff < 245.0:
        u = SA.smoothstep(145.0, 225.0, ff)
        return (0.04 * u, SA.lerp(MELON_CENTERS_Y[0], 0.42, u), SA.lerp(Z_LINE, 1.18, u))
    if ff < 435.0:
        return (0.0, MELON_CENTERS_Y[0], Z_LINE)
    if ff < 535.0:
        u = SA.clamp((ff - 436.0) / 86.0, 0.0, 1.0)
        idx_f = 1.0 + 3.0 * u
        i0 = min(N_MELONS - 1, int(idx_f))
        i1 = min(N_MELONS - 1, i0 + 1)
        cy = SA.lerp(MELON_CENTERS_Y[i0], MELON_CENTERS_Y[i1], idx_f - i0)
        return (0.0, cy, Z_LINE + 0.08 * (1.0 - (idx_f - i0)))
    if ff < 1155.0:
        return (0.0, MELON_CENTERS_Y[4], Z_LINE)
    return camera_pose_at(ff)[0]
