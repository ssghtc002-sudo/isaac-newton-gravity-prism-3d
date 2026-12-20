"""waterjugs_contract.py — Pure-Python SSOT for S3-05 `how-many-water-jugs-stop-bullet` V2 (ZERO `bpy`, <= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "how-many-water-jugs-stop-bullet"
AUDIO_VERSION = "v1_waterjugs_bullet_24p5s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1470, 1080, 1920
DURATION_S = TOTAL_FRAMES / float(FPS)  # 24.50 s

ASSET_IDS: dict[str, str] = {
    "hdri_sky": "kloofendal_48d_partly_cloudy_puresky", "pbr_dirt": "dirt_floor",
    "pbr_berm": "rock_face_03", "pbr_timber": "brown_planks_03",
    "pbr_steel_plate": "metal_plate_02", "pbr_copper": "Metal048B",
    "pbr_dark_steel": "Metal032", "pbr_silver": "Metal009", "pbr_plastic": "Plastic013A",
}

# Dual-Tier Vertical 9:16 Water-Jug Proving Rack (+X = flight, -Y = camera, +Z = up)
N_JUGS = 6
JUG_W, JUG_D, JUG_H, JUG_CAP_H = 0.1460, 0.1460, 0.2460, 0.0220
JUG_PITCH_X = 0.1640  # 18mm sunlit gap between adjacent jugs -> zero overlap
JUG_XS: tuple[float, ...] = tuple(round(i * JUG_PITCH_X, 4) for i in range(N_JUGS))

SHELF_THICK, Z_BOT_SHELF, Z_TOP_SHELF = 0.0360, -0.3550, +0.0600
Z_BOT_LINE, Z_TOP_LINE, Z_GROUND = -0.2350, +0.1800, -0.9600
RACK_X0, RACK_X1 = -0.1150, JUG_XS[-1] + 0.1150
RACK_CENTER_X = 0.5 * (RACK_X0 + RACK_X1)
RAIL_Z, RAIL_FRONT_Y = -0.0220, -0.1160

BRAND_TEXT = "GOYAL S MO"
BRAND_POS: tuple[float, float, float] = (RACK_CENTER_X, RAIL_FRONT_Y - 0.0020, RAIL_Z)

# Hero Projectiles (Fired Projectiles ONLY — ZERO brass casings! Authentic 5.56 spitzer vs 9mm FMJ proportions)
B556_RADIUS, B556_LEN = 0.0108, 0.0640
B9MM_RADIUS, B9MM_LEN = 0.0128, 0.0365
N_FRAGMENTS = 20

BEATS: dict[str, tuple[int, int]] = {
    "B1A_MACRO_RACE": (1, 150), "B1B_DUAL_REVEAL": (151, 384),
    "B1C_SHOCK_BURST": (385, 618), "B2_DRAG_SHATTER": (619, 1158),
    "B3_SIX_JUG_PAYOFF": (1159, 1470),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1a_macro_bullet_race", 1, 150), ("1b_dual_tier_reveal", 151, 384),
    ("1c_cavitation_burst", 385, 618), ("2_drag_rings_shatter", 619, 1158),
    ("3_six_jug_payoff", 1159, 1470),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (150, 384, 618, 1158)

EV: dict[str, int] = {
    "rifle_fire": 4, "pistol_fire": 10, "bullets_overtake": 68,
    "rifle_jug1_hit": 185, "pistol_jug1_hit": 290,
    "rifle_jug2_hit": 355, "pistol_jug2_hit": 490,
    "bgm_silence_start": 564, "bgm_resume": 582, "rifle_jug12_burst": 583,
    "cutaway_open": 619, "rifle_jug3_hit": 680, "pistol_jug3_hit": 720,
    "drag_rings_peak": 780, "pistol_jug4_hit": 940,
    "rifle_shatter": 996, "fragments_stop": 1120,
    "payoff_pullback": 1159, "pistol_jug5_hit": 1205,
    "pistol_jug6_hit": 1320, "pistol_rest": 1395,
}

VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_fire_rows", "start_s": 0.08, "max_end_s": 6.42, "rate": "+0%",
     "text": "A slow 9mm and a rifle bullet almost three times faster fire into two rows of water jugs."},
    {"id": "s2_expect_deeper", "start_s": 6.50, "max_end_s": 9.39, "rate": "+0%",
     "text": "You'd expect the faster rifle bullet to go way deeper."},
    {"id": "s3_it_doesnt", "start_s": 9.72, "max_end_s": 10.28, "rate": "+0%", "text": "It doesn't."},
    {"id": "s4_water_800x", "start_s": 10.42, "max_end_s": 16.48, "rate": "+0%",
     "text": "Water is 800 times denser than air, so the faster a bullet hits it, the harder the water pushes back."},
    {"id": "s5_rifle_shatters", "start_s": 16.56, "max_end_s": 19.38, "rate": "+0%",
     "text": "The rifle round shatters inside the first few jugs—"},
    {"id": "s6_9mm_intact", "start_s": 19.44, "max_end_s": 23.26, "rate": "+0%",
     "text": "while the slower 9mm stays intact and punches straight through more."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 395, "outline_px": 4, "shadow_px": 2,
    "max_words": 4, "max_chars": 26, "ndc_y_center": -0.562,
}

QA_HERO_FRAMES: tuple[int, ...] = (36, 118, 220, 320, 490, 586, 760, 910, 1035, 1245, 1410)

_RIFLE_KNOTS: tuple[tuple[float, float], ...] = (
    (1.0, -0.6800), (118.0, -0.1850), (150.0, -0.1250), (185.0, -0.0730),
    (340.0, +0.0730), (355.0, +0.0910), (583.0, +0.1880), (619.0, +0.2180),
    (680.0, +0.2550), (780.0, +0.2960), (910.0, +0.3240), (996.0, +0.3340), (1470.0, +0.3340),
)

_PISTOL_KNOTS: tuple[tuple[float, float], ...] = (
    (1.0, -0.5100), (118.0, -0.3150), (150.0, -0.2620), (290.0, -0.0730),
    (468.0, +0.0730), (490.0, +0.0910), (696.0, +0.2370), (720.0, +0.2550),
    (916.0, +0.4010), (940.0, +0.4190), (1150.0, +0.5650), (1205.0, +0.5830),
    (1306.0, +0.7290), (1320.0, +0.7470), (1395.0, +0.8320), (1470.0, +0.8360),
)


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


def _pw(f: float, knots: tuple[tuple[float, float], ...]) -> float:
    if f <= knots[0][0]:
        return knots[0][1]
    for i in range(len(knots) - 1):
        f0, v0 = knots[i]
        f1, v1 = knots[i + 1]
        if f <= f1:
            return lerp(v0, v1, (f - f0) / max(1e-6, f1 - f0))
    return knots[-1][1]


def rifle_bullet_pose(f: float) -> dict[str, Any]:
    """Return 5.56mm NATO nose X, yaw/pitch instability (deg), intact visibility & drag stress [0..1]."""
    ff = float(f)
    x = _pw(ff, _RIFLE_KNOTS)
    yaw_deg = 28.0 * smoothstep(660.0, 994.0, ff) * math.sin(0.052 * (ff - 660.0))
    pitch_deg = 22.0 * smoothstep(710.0, 994.0, ff)
    drag_stress = smoothstep(615.0, 720.0, ff) * (1.0 - smoothstep(992.0, 1002.0, ff))
    return {
        "x": x, "y": 0.0, "z": Z_TOP_LINE, "yaw_deg": yaw_deg, "pitch_deg": pitch_deg,
        "stress": drag_stress, "intact": ff < float(EV["rifle_shatter"]),
    }


BOT_JUG_INTERIOR_FLOOR_Z = Z_BOT_SHELF + 0.0020  # Actual Hero_JugShell_Bot_6 interior floor (-0.3530, +2mm above shelf)
TOP_JUG_INTERIOR_FLOOR_Z = Z_TOP_SHELF + 0.0045
B9MM_SETTLED_RADIUS = 0.0434
B9MM_SETTLED_Z = BOT_JUG_INTERIOR_FLOOR_Z + B9MM_SETTLED_RADIUS


def pistol_bullet_pose(f: float) -> dict[str, Any]:
    """Return 9mm FMJ pose; bit-identical f<=1245, then gravity-damped floor settle in Jug #6 at hero 3/4 angle by f=1410."""
    ff = float(f)
    x = _pw(ff, _PISTOL_KNOTS)
    mush = smoothstep(490.0, 1220.0, ff)
    turn = smoothstep(915.0, 1025.0, ff)
    yaw_base = lerp(0.0, -48.0, turn) - 4.0 * smoothstep(1035.0, 1395.0, ff)
    pitch_base = lerp(0.0, -14.0, turn)
    if ff <= 1245.0:
        y, z, yaw_deg, pitch_deg = 0.0, Z_BOT_LINE, yaw_base, pitch_base
    else:
        # Subtle droop through Jug #5->#6 gap, then gravity-damped sink flush onto Jug #6 interior floor by ~f=1380!
        droop = -0.0045 * smoothstep(1245.0, 1320.0, ff)
        drop_u = smoothstep(1320.0, 1382.0, ff)
        z_drop = lerp(Z_BOT_LINE + droop, B9MM_SETTLED_Z, drop_u ** 1.15)
        u_cush = clamp((ff - 1378.0) / 26.0, 0.0, 1.0)
        cushion = 0.0020 * math.sin(math.pi * u_cush) * math.exp(-2.4 * u_cush) if (1378.0 < ff < 1404.0) else 0.0
        z = max(B9MM_SETTLED_Z, z_drop + cushion)
        y = lerp(0.0, -0.020, smoothstep(1315.0, 1392.0, ff))
        s_rot = smoothstep(1245.0, 1392.0, ff)
        # Hero 3/4 oblique angle relative to f=1410 right-side camera (-89deg): -38deg yaw (~51deg oblique) + 21deg nose-up pitch
        yaw_deg = lerp(yaw_base, -38.0, s_rot)
        pitch_deg = lerp(pitch_base, -21.0, s_rot)
    return {
        "x": x, "y": y, "z": z,
        "rad_scale": lerp(1.0, 1.95, mush), "len_scale": lerp(1.0, 0.72, mush),
        "mush": mush, "yaw_deg": yaw_deg, "pitch_deg": pitch_deg,
    }


def rifle_fragment_pose(idx: int, f: float) -> dict[str, Any]:
    """Deterministic ballistic scatter for 20 copper/lead shards in Top Jug #3; bit-identical f<=1245, settles downward by f=1410."""
    ff = float(f)
    f0 = float(EV["rifle_shatter"])
    if ff < f0:
        return {"visible": False, "pos": (0.334, 0.0, Z_TOP_LINE), "rot": (0.0, 0.0, 0.0)}
    dt = clamp((ff - f0) / 124.0, 0.0, 1.0)
    prog = (1.0 - math.exp(-4.0 * dt)) / (1.0 - math.exp(-4.0))
    ang = (idx * 2.3999632) + 0.42
    ring = 0.018 + 0.044 * ((idx % 5) / 4.0)
    dx_max = -0.042 + 0.098 * (((idx * 7) % N_FRAGMENTS) / max(1, N_FRAGMENTS - 1))
    x = clamp(0.330 + dx_max * prog, JUG_XS[2] - 0.058, JUG_XS[2] + 0.060)
    y = clamp(math.cos(ang) * ring * prog * 0.80, -0.056, 0.056)
    z_base = clamp(Z_TOP_LINE + math.sin(ang) * ring * prog - 0.032 * (dt * dt), Z_TOP_SHELF + 0.022, Z_TOP_SHELF + JUG_H - 0.036)
    if ff <= 1245.0:
        z = z_base
        spin = (ff - f0) * (0.14 + 0.03 * (idx % 4))
    else:
        settle = smoothstep(1245.0, 1402.0, ff)
        z_rest = TOP_JUG_INTERIOR_FLOOR_Z + 0.0175 + 0.032 * (((idx * 5 + 2) % 7) / 6.0)
        z = lerp(z_base, min(z_base, z_rest), settle)
        f_eff = 1245.0 + (ff - 1245.0) * (1.0 - 0.86 * settle)
        spin = (f_eff - f0) * (0.14 + 0.03 * (idx % 4))
    return {"visible": True, "pos": (x, y, z), "rot": (spin * 0.7, spin * 1.1, spin * 0.9)}


def top_jug_burst_frame(idx: int) -> int:
    """Jug #1 bursts at f=576 (peak mid-eruption at f=586!); Jug #2 swells violently at f=586 & bursts at f=592."""
    return 576 if idx == 0 else (592 if idx == 1 else 9999)


def top_jug_damage(idx: int, f: float) -> float:
    """Return blowout/bulge progress [0..1] for Top Row jug index 0..5 (Jugs #4-#6 remain 0.0 untouched!)."""
    ff = float(f)
    if idx == 0:
        return clamp(0.45 * smoothstep(185.0, 340.0, ff) + 0.55 * smoothstep(490.0, 576.0, ff), 0.0, 1.0)
    if idx == 1:
        return clamp(0.38 * smoothstep(355.0, 500.0, ff) + 0.62 * smoothstep(535.0, 586.0, ff), 0.0, 1.0)
    if idx == 2:
        return clamp(0.30 * smoothstep(680.0, 740.0, ff) + 0.34 * smoothstep(996.0, 1080.0, ff), 0.0, 0.64)
    return 0.0


def bottom_jug_pierced_frame(idx: int) -> int:
    return (290, 490, 720, 940, 1205, 1320)[idx]


def bottom_jug_exit_frame(idx: int) -> int:
    """Exact frame when 9mm exits Bottom Jug `idx` right wall (+JUG_W/2). Jug #6 never exits (9999)."""
    return (468, 696, 916, 1150, 1306, 9999)[idx]


def cap_ballistic_pose(idx: int, f: float) -> dict[str, Any]:
    """Centered-pivot gravity parabola: clean sky launch at f=586 & BOTH blue caps visibly landed on top timber shelf!"""
    z0 = JUG_H - 0.002
    f_burst = float(top_jug_burst_frame(idx))
    if f < f_burst:
        return {"loc": (0.0, 0.0, z0), "rot": (0.0, 0.0, 0.0), "launched": False}
    t = (float(f) - f_burst) / float(FPS)
    vz0, g = (1.68 if idx == 0 else 1.54), 3.40
    z_land = 0.013  # Rest height on top weathered timber shelf (local to j_root at Z_TOP_SHELF)
    dz_drop = z_land - z0
    t_hit = (vz0 + math.sqrt(vz0 * vz0 - 2.0 * g * dz_drop)) / g
    t_settle = t_hit + 0.24
    # Land cleanly in open timber shelf pockets between torn Jug #1/#2 (world x=0.082) & Jug #2/#3 (world x=0.246)!
    dx_end = +0.082 if idx == 0 else +0.082
    dy_end = -0.082 if idx == 0 else -0.082
    vx, vy = dx_end / t_settle, dy_end / t_settle
    z = z0 + vz0 * t - 0.5 * g * t * t
    if z <= z_land:
        dt_b = max(0.0, t - t_hit)
        hop = max(0.0, 0.28 * dt_b - 0.5 * g * dt_b * dt_b)
        t_eff = min(t, t_settle)
        # Rest upside-down / naturally tilted on weathered timber so crisp blue HDPE silhouette pops at f=1035..1410!
        rest_rot = (2.82, 0.18, 0.65) if idx == 0 else (0.36, -0.22, -0.55)
        blend_r = smoothstep(t_hit, t_settle, t)
        rx = lerp(t_eff * 7.8, rest_rot[0], blend_r)
        ry = lerp(t_eff * 5.4, rest_rot[1], blend_r)
        rz = lerp(t_eff * 4.2, rest_rot[2], blend_r)
        return {"loc": (vx * t_eff, vy * t_eff, z_land + hop), "rot": (rx, ry, rz), "launched": True}
    return {"loc": (vx * t, vy * t, z), "rot": (t * 7.8, t * 5.4, t * 4.2), "launched": True}


def cutaway_alpha_at(f: float) -> float:
    """Smooth front-belly cutaway window transparency for Beat 2 hydrodynamic drag comparison (f=619..1158)."""
    ff = float(f)
    if ff < 619.0 or ff > 1158.0:
        return 0.0
    return smoothstep(619.0, 634.0, ff) * (1.0 - smoothstep(1140.0, 1158.0, ff))


def camera_pose_at(f: float) -> dict[str, Any]:
    """True 3D front-3/4 parallax, strong push-in sweep & low heroic payoff framing (all 6 bottom red caps visible!)."""
    ff = float(f)
    if ff <= 150.0:
        u = smoothstep(1.0, 150.0, ff)
        x5, x9 = rifle_bullet_pose(ff)["x"], pistol_bullet_pose(ff)["x"]
        mid_x = lerp(0.5 * (x5 + x9), 0.5 * (x5 + x9) + 0.028, smoothstep(55.0, 135.0, ff))
        loc = (mid_x + lerp(0.58, 0.50, u), lerp(-2.14, -2.06, u), lerp(-0.095, -0.072, u))
        tgt = (mid_x, 0.0, lerp(-0.082, -0.074, u))
        return {"loc": loc, "tgt": tgt, "lens": lerp(86.0, 89.5, u), "fstop": lerp(4.0, 4.5, u), "roll_deg": lerp(-1.1, 0.6, u)}
    if ff <= 384.0:
        u = smoothstep(151.0, 384.0, ff)
        return {
            "loc": lerp3((-0.96, -3.28, +0.30), (-0.18, -2.72, +0.12), u),
            "tgt": lerp3((0.37, 0.0, -0.055), (0.40, 0.0, -0.055), u),
            "lens": lerp(43.0, 46.5, u), "fstop": 4.2, "roll_deg": lerp(0.8, -0.5, u),
        }
    if ff <= 618.0:
        u = smoothstep(385.0, 618.0, ff)
        return {
            "loc": lerp3((-0.74, -2.44, +0.20), (-0.42, -2.28, +0.18), u),
            "tgt": lerp3((0.14, 0.0, -0.045), (0.17, 0.0, +0.020), u),
            "lens": lerp(54.0, 52.0, u), "fstop": 4.0, "roll_deg": lerp(-0.8, 0.7, u),
        }
    if ff <= 1158.0:
        u = smoothstep(619.0, 1158.0, ff)
        return {
            "loc": lerp3((-0.70, -2.24, +0.16), (-0.30, -2.10, +0.14), u),
            "tgt": lerp3((0.16, 0.0, -0.055), (0.43, 0.0, -0.070), u),
            "lens": lerp(55.0, 57.0, u), "fstop": 4.5, "roll_deg": lerp(-0.6, 0.6, u),
        }
    u = smoothstep(1159.0, 1470.0, ff)
    return {
        "loc": lerp3((-0.54, -2.56, +0.16), (+1.02, -2.50, +0.28), u),
        "tgt": lerp3((0.40, 0.0, -0.065), (0.41, 0.0, -0.075), u),
        "lens": lerp(41.5, 40.5, u), "fstop": 4.8, "roll_deg": lerp(0.5, -0.5, u),
    }


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return active hero world AABB for 9:16 8-corner framing QA."""
    ff = float(f)
    if ff <= 150.0:
        x5, x9 = rifle_bullet_pose(ff)["x"], pistol_bullet_pose(ff)["x"]
        return ((min(x5, x9) - 0.055, -0.035, Z_BOT_LINE - 0.035), (max(x5, x9) + 0.025, +0.035, Z_TOP_LINE + 0.035))
    if ff <= 384.0 or ff >= 1159.0:
        return ((JUG_XS[0] - 0.075, -0.085, Z_BOT_SHELF), (JUG_XS[-1] + 0.075, +0.085, Z_TOP_SHELF + JUG_H + JUG_CAP_H))
    if ff <= 618.0:
        return ((JUG_XS[0] - 0.075, -0.085, Z_BOT_SHELF), (JUG_XS[2] + 0.075, +0.085, Z_TOP_SHELF + JUG_H + JUG_CAP_H))
    x_ctr = lerp(0.16, 0.43, smoothstep(619.0, 1158.0, ff))
    return ((x_ctr - 0.24, -0.085, Z_BOT_SHELF), (x_ctr + 0.24, +0.085, Z_TOP_SHELF + JUG_H + JUG_CAP_H))
