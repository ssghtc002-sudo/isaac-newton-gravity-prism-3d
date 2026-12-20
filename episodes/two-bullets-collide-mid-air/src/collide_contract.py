"""collide_contract.py — Pure-Python SSOT for S3-04 `two-bullets-collide-mid-air` (ZERO `bpy`, <= 325 lines)."""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "two-bullets-collide-mid-air"
AUDIO_VERSION = "v1_collide_19p5s"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1170, 1080, 1920
DURATION_S = TOTAL_FRAMES / FPS  # 19.50 s

ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09",
    "pbr_steel_tray": "Metal009",
    "pbr_anodized_rail": "Metal032",
    "pbr_copper": "Metal048B",
    "pbr_tunnel_wall": "Concrete033",
    "bullet_glb": "bullet_9mm_parabellum.glb",
}

# Canonical World Coordinates (macro-calibrated Phantom Flex4K chronography bay)
Z_FLOOR, Z_BENCH_TOP, Z_TRAY_TOP, COLLISION_AXIS_Z = 0.0, 0.560, 0.680, 0.920
COLLISION_POS = (0.0, 0.0, COLLISION_AXIS_Z)

# Real 9x19mm FMJ proportions scaled 2.60x for crisp Phantom Flex4K macro readability
BULLET_SCALE = 2.60
BULLET_RADIUS = 0.00451 * BULLET_SCALE  # 0.01173 m (~23.5 mm macro dia)
BULLET_LEN = 0.01520 * BULLET_SCALE     # 0.03952 m (~39.5 mm macro len)
PANCAKE_RADIUS = BULLET_RADIUS * 2.38   # ~0.0279 m radial mushroomed collar
PANCAKE_HALF_T = 0.0115                 # ~23 mm total axial thickness when cold-welded
LUMP_BASE_EXTENT = 0.01365              # Exact local +X extent of lower crimped copper base rim
LUMP_REST_Z = Z_TRAY_TOP + LUMP_BASE_EXTENT - 0.0003  # Seated flush on steel tray (-0.3mm micro-seat)

# Twin opposing precision Ransom test-barrel fixtures & dark anodized chronograph rail
BARREL_MUZZLE_X, RAIL_HALF_X, RAIL_FRONT_Y = 0.158, 0.440, -0.086
BRAND_TEXT = "GOYAL S MO"
BRAND_POS = (0.0, -0.088, 0.646)

BEATS: dict[str, tuple[int, int]] = {
    "B1_HOOK_IMPACT_CRUSH": (1, 570),
    "B2_CUTAWAY_COLD_WELD": (571, 836),
    "B3_SEAL_GRAVITY_DROP": (837, 1170),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1A_macro_converge", 1, 78),
    ("1B_pre_contact_impact", 79, 221),
    ("1C_impact_crush_orbit", 222, 570),
    ("2_cutaway_cold_weld", 571, 836),
    ("3_seal_gravity_drop", 837, 1170),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (78, 221)

# Event Dictionary (locked +/- 1f to voiceover & real CC0 Foley)
EV: dict[str, int] = {
    "twin_fire": 4,
    "bullet_whiz": 18,
    "cut_to_tension": 79,
    "pre_contact_hold": 190,
    "impact_slam": 222,          # 3.700 s — dead-center violent head-on slam!
    "crush_peak": 460,           # 7.667 s — symmetrical pancake & copper petal peel peak
    "cutaway_open_start": 564,   # 9.400 s — CNC macro cutaway opens across interface
    "cutaway_open_end": 606,     # 10.100 s
    "pressure_peak": 696,        # 11.600 s — glowing amber pressure contours surge
    "bgm_silence_start": 816,    # 13.600 s — exact 300 ms digital silence (0.00000)
    "bgm_resume": 834,           # 13.900 s — cold-weld lock flash & BGM lock chord!
    "weld_lock": 834,            # 13.900 s — interface seam vanishes into one solid
    "cutaway_close_start": 846,  # 14.100 s — cutaway seals back onto sculpted fused lump
    "cutaway_close_end": 888,    # 14.800 s
    "drop_release": 978,         # 16.300 s — zero horizontal momentum, drops straight down
    "tray_impact": 1058,         # 17.633 s — heavy lead lump hits brushed-steel tray
    "tray_bounce_2": 1084,       # 18.067 s — second damped micro-bounce
    "tray_settle": 1102,         # 18.367 s — settles cleanly above GOYAL S MO
}

# EXACT LOCKED VERBATIM VOICEOVER SCRIPT (60 words, en-US-BrianNeural, rate=+0%, atempo=1.000)
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "s1_dead_center", "start_s": 0.08, "max_end_s": 3.60, "rate": "+0%",
     "text": "If two bullets hit dead-center in mid-air, they don't bounce off each other."},
    {"id": "s2_cores_crush", "start_s": 3.65, "max_end_s": 9.52, "rate": "+0%",
     "text": "Both lead cores slam together at hundreds of miles per hour, crushing flat in a fraction of a millisecond."},
    {"id": "s3_cold_weld", "start_s": 9.60, "max_end_s": 13.60, "rate": "+0%",
     "text": "The extreme pressure forces their metal atoms together so hard they cold-weld—"},
    {"id": "s4_fused_drop", "start_s": 13.92, "max_end_s": 18.30, "rate": "+0%",
     "text": "fusing both bullets into one solid lump of lead that drops straight to the ground."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf",
    "font_size": 62, "margin_v": 390, "outline_px": 4, "shadow_px": 2,
    "max_words": 4, "max_chars": 23, "ndc_y_center": -0.562,
}
QA_HERO_FRAMES: tuple[int, ...] = (32, 165, 224, 385, 645, 790, 834, 935, 1020, 1125)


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


def bullet_pair_poses(f: float) -> dict[str, Any]:
    """Return symmetric opposing nose X, rifling spin, and visibility for flying 9mm FMJ projectiles."""
    ff = float(f)
    if ff <= 78.0:
        u = clamp((ff - 1.0) / 77.0, 0.0, 1.0)
        nose_dist = lerp(0.056, 0.024, u ** 0.85)
    elif ff < float(EV["impact_slam"]):
        u = clamp((ff - 79.0) / float(EV["impact_slam"] - 79), 0.0, 1.0)
        if u < 0.72:
            nose_dist = lerp(0.024, 0.0045, (u / 0.72) ** 0.75)
        else:
            v = (u - 0.72) / 0.28
            nose_dist = lerp(0.0045, 0.0, v * v)
    else:
        nose_dist = 0.0
    return {
        "left_nose_x": -nose_dist,
        "right_nose_x": nose_dist,
        "spin_l": ff * 0.28,
        "spin_r": -ff * 0.28,
        "visible_flying": ff < float(EV["impact_slam"]),
    }


def pancake_rim_lobe(ang: float) -> float:
    """Shared organic hydrodynamic rim-flange lobe modulation for crush lead, cutaway, and museum lump."""
    return (
        1.0
        + 0.075 * math.sin(3.0 * ang + 0.5)
        + 0.055 * math.cos(5.0 * ang - 1.1)
        + 0.032 * math.sin(8.0 * ang + 0.4)
    )


def pancake_half_x(r_norm: float, half_t: float = PANCAKE_HALF_T) -> float:
    """Thick blunted mushroomed lead pancake axial half-thickness (meaty center + blunt extruded rim, ZERO UFO knife-edge)."""
    r = clamp(r_norm, 0.0, 1.0)
    flange = max(0.0, 1.0 - (r ** 6)) ** 0.34
    core_dome = max(0.0, 1.0 - (r * r)) ** 0.85
    return half_t * (0.48 * flange + 0.52 * core_dome)


def crush_factors(f: float) -> dict[str, float]:
    """Multi-stage symmetric impact crushing with strict convex shape-key weights (sum <= 1.0, gap_half = 0.0 at f>=222)."""
    ff, f_imp = float(f), float(EV["impact_slam"])
    nose = smoothstep(f_imp - 6.0, f_imp + 74.0, ff)
    peel = smoothstep(f_imp + 30.0, f_imp + 195.0, ff)
    mush = smoothstep(f_imp + 58.0, float(EV["crush_peak"]), ff)
    w_mush = mush
    w_peel = peel * (1.0 - w_mush)
    w_nose = nose * (1.0 - peel) * (1.0 - w_mush)
    return {
        "nose_flatten": nose,
        "jacket_peel": peel,
        "lead_mushroom": mush,
        "w_nose": w_nose,
        "w_peel": w_peel,
        "w_mush": w_mush,
        "gap_half": 0.0 if ff >= f_imp else 0.0014,
    }


def cutaway_open_factor(f: float) -> float:
    """0.0 = solid closed exterior; 1.0 = clean Beat 2 macro cutaway across crushed lead interface."""
    ff = float(f)
    return clamp(smoothstep(EV["cutaway_open_start"], EV["cutaway_open_end"], ff) * (1.0 - smoothstep(EV["cutaway_close_start"], EV["cutaway_close_end"], ff)), 0.0, 1.0)


def pressure_contour_factor(f: float) -> float:
    """Glowing molten-orange pressure contours escalating sharply f=645->790 and fading strictly to 0.0 by f=830."""
    ff = float(f)
    rise = smoothstep(586.0, 638.0, ff)
    surge = 0.42 + 0.58 * smoothstep(640.0, 796.0, ff)
    pre_fade = 1.0 - smoothstep(float(EV["bgm_silence_start"]), 830.0, ff)
    return clamp(rise * surge * pre_fade, 0.0, 1.0)


def seam_vanish_factor(f: float) -> float:
    """0.0 = distinct boundary line between two lead cores; 1.0 = completely vanished into one solid at f=834."""
    return smoothstep(float(EV["weld_lock"]) - 8.0, float(EV["weld_lock"]) + 1.0, float(f))


def weld_flash_factor(f: float) -> float:
    """Subtle crystalline metallic lattice bonding flash right at cold-weld lock (f=834)."""
    ff, w = float(f), float(EV["weld_lock"])
    return clamp(smoothstep(w - 4.0, w, ff) * (1.0 - smoothstep(w, w + 32.0, ff)), 0.0, 1.0)


def heat_glow_factor(f: float) -> float:
    """Thermal amber rim on deformed copper/lead cooling organically down to dark metal during drop."""
    ff = float(f)
    up = smoothstep(float(EV["impact_slam"]), float(EV["impact_slam"]) + 18.0, ff)
    cool = 1.0 - 0.88 * smoothstep(float(EV["cutaway_close_end"]), float(EV["tray_settle"]), ff)
    return clamp(up * cool, 0.0, 1.0)


def fused_lump_pose(f: float) -> dict[str, Any]:
    """Single sculpted fused pancake lump: zero horizontal drift, real quadratic gravity drop + 2 bounces."""
    ff = float(f)
    f_rel, f_hit, f_b2, f_set = float(EV["drop_release"]), float(EV["tray_impact"]), float(EV["tray_bounce_2"]), float(EV["tray_settle"])
    z0, z1 = COLLISION_AXIS_Z, LUMP_REST_Z

    if ff <= f_rel:
        u = clamp((ff - float(EV["cutaway_close_start"])) / max(1.0, f_rel - float(EV["cutaway_close_start"])), 0.0, 1.0)
        z, rot = z0 - 0.003 * (u ** 2), (0.04 * u, 0.08 * u, 0.06 * u)
    elif ff <= f_hit:
        u = clamp((ff - f_rel) / max(1.0, f_hit - f_rel), 0.0, 1.0)
        z = z0 - (z0 - z1) * (u * u)
        tumb = u * u * (3.0 - 2.0 * u)
        rot = (0.04 + 0.14 * tumb, 0.08 + (0.5 * math.pi - 0.08) * tumb, 0.06 + 0.34 * tumb)
    elif ff <= f_b2:
        u = clamp((ff - f_hit) / max(1.0, f_b2 - f_hit), 0.0, 1.0)
        z = z1 + 0.015 * 4.0 * u * (1.0 - u)
        rot = (0.18 - 0.14 * u, 0.5 * math.pi + 0.06 * math.sin(math.pi * u), 0.40 + 0.08 * u)
    elif ff <= f_set:
        u = clamp((ff - f_b2) / max(1.0, f_set - f_b2), 0.0, 1.0)
        z = z1 + 0.004 * 4.0 * u * (1.0 - u)
        rot = (0.04 * (1.0 - u), 0.5 * math.pi, 0.48 + 0.02 * u)
    else:
        z, rot = z1, (0.0, 0.5 * math.pi, 0.50)

    return {"pos": (0.0, 0.0, z), "rot": rot, "visible": ff >= float(EV["cutaway_close_end"]) - 4.0}


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Canonical world AABB of the primary hero subject at frame `f` for 9:16 8-corner framing QA."""
    ff = float(f)
    if ff < float(EV["impact_slam"]):
        bp = bullet_pair_poses(ff)
        hx, r = abs(bp["right_nose_x"]) + BULLET_LEN, BULLET_RADIUS * 1.4
        return ((-hx, -r, COLLISION_AXIS_Z - r), (hx, r, COLLISION_AXIS_Z + r))
    if ff < float(EV["cutaway_close_end"]):
        r = PANCAKE_RADIUS * 1.05
        return ((-0.024, -r, COLLISION_AXIS_Z - r), (0.024, r, COLLISION_AXIS_Z + r))
    px, py, pz = fused_lump_pose(ff)["pos"]
    r = PANCAKE_RADIUS * 1.02
    hz = 0.022 if ff < float(EV["tray_impact"]) else 0.014
    return ((px - r, py - r, pz - hz), (px + r, py + r, pz + hz))


def camera_pose_at(f: float) -> dict[str, Any]:
    """Continuous 9:16 Phantom Flex4K camera choreography with crisp 1A->1B & 1B->1C hard cuts."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))

    if ff <= 78.0:
        s = smoothstep(0.0, 1.0, (ff - 1.0) / 77.0)
        loc = lerp3((-0.036, -0.840, 0.946), (0.028, -0.620, 0.934), s)
        tgt = lerp3((0.0, 0.0, 0.916), (0.0, 0.0, 0.919), s)
        return {"loc": loc, "tgt": tgt, "lens": lerp(66.0, 74.0, s), "fstop": 8.0, "roll_deg": lerp(-1.2, 0.8, s)}

    # Beat 1B: Wider 38.5-42.5mm front-3/4 tension framing BOTH Ransom barrel muzzles + chronograph rail below!
    if ff <= 221.0:
        s = smoothstep(0.0, 1.0, (ff - 79.0) / 142.0)
        loc = lerp3((-0.078, -0.840, 0.942), (-0.056, -0.745, 0.936), s)
        tgt = lerp3((0.0, 0.0, 0.850), (0.0, 0.0, 0.870), s)
        return {"loc": loc, "tgt": tgt, "lens": lerp(38.5, 42.5, s), "fstop": 8.0, "roll_deg": lerp(0.7, -0.5, s)}

    # Beat 1C: Strong 3/4 oblique crush orbit (|az| >= 25deg at f=385, flowing seamlessly into +34.5deg Beat 2 cutaway)
    if ff <= 570.0:
        s = smoothstep(0.0, 1.0, (ff - 222.0) / 348.0)
        az = lerp(math.radians(-35.0), math.radians(34.5), s ** 2.55)
        rad = lerp(0.560, 0.435, s)
        z_cam = lerp(0.992, 0.956, s) + 0.052 * math.sin(math.pi * s)
        loc = (rad * math.sin(az), -rad * math.cos(az), z_cam)
        tgt = lerp3((0.0, 0.0, 0.912), (0.0, 0.0, 0.920), s)
        return {"loc": loc, "tgt": tgt, "lens": lerp(58.0, 66.0, s), "fstop": lerp(8.0, 11.0, s), "roll_deg": lerp(-0.6, 0.5, s)}

    # Beat 2: True 3D oblique elevated (+36..+47mm) CNC cutaway (az +34.5->+41.5deg, tight 66->83.5mm push-in!)
    if ff <= 836.0:
        s = smoothstep(0.0, 1.0, (ff - 571.0) / 265.0)
        az, rad = lerp(math.radians(34.5), math.radians(41.5), s), lerp(0.435, 0.388, s)
        loc = (rad * math.sin(az), -rad * math.cos(az), lerp(0.956, 0.967, s))
        return {"loc": loc, "tgt": (0.0, 0.0, 0.920), "lens": lerp(66.0, 83.5, s), "fstop": 11.0, "roll_deg": lerp(0.5, -0.3, s)}

    # Beat 3A: Cutaway closes -> heroic 3/4 close showcase at f=935 -> pre-set wider calm frame for vertical drop
    if ff <= float(EV["drop_release"]):
        if ff <= 905.0:
            s = smoothstep(837.0, 905.0, ff)
            az, rad = lerp(math.radians(41.5), math.radians(26.0), s), lerp(0.388, 0.375, s)
            z_cam, tgt_z, lens, roll = lerp(0.967, 0.958, s), 0.920, lerp(83.5, 68.0, s), lerp(-0.3, 0.5, s)
        elif ff <= 950.0:
            s = smoothstep(905.0, 950.0, ff)
            az, rad = lerp(math.radians(26.0), math.radians(18.0), s), lerp(0.375, 0.455, s)
            z_cam, tgt_z, lens, roll = lerp(0.958, 0.952, s), 0.920, lerp(68.0, 56.0, s), lerp(0.5, 0.4, s)
        else:
            s = smoothstep(950.0, float(EV["drop_release"]), ff)
            az, rad = lerp(math.radians(18.0), math.radians(12.0), s), lerp(0.455, 0.640, s)
            z_cam, tgt_z, lens, roll = lerp(0.952, 0.862, s), lerp(0.920, 0.798, s), lerp(56.0, 45.0, s), lerp(0.4, 0.25, s)
        loc = (rad * math.sin(az), -rad * math.cos(az), z_cam)
        return {"loc": loc, "tgt": (0.0, 0.0, tgt_z), "lens": lens, "fstop": 11.0, "roll_deg": roll}

    # Beat 3B: Calm low-velocity downward glide (f=1005..1045) so lump drops cleanly & GOYAL S MO is tack-sharp at f=1020!
    if ff <= float(EV["tray_impact"]):
        u = clamp((ff - float(EV["drop_release"])) / max(1.0, float(EV["tray_impact"]) - float(EV["drop_release"])), 0.0, 1.0)
        s = smoothstep(0.0, 1.0, u)
        # Front/end-weighted calm glide minimizing pitch speed right through f=1005..1045 (u ~ 0.34..0.84)
        calm_u = 0.65 * u + 0.35 * (0.5 - 0.5 * math.cos(math.pi * u))
        az, rad = lerp(math.radians(12.0), math.radians(8.0), s), lerp(0.640, 0.635, s)
        loc = (rad * math.sin(az), -rad * math.cos(az), lerp(0.862, 0.802, calm_u))
        tgt = (0.0, 0.0, lerp(0.798, 0.692, calm_u))
        return {"loc": loc, "tgt": tgt, "lens": lerp(45.0, 48.0, s), "fstop": 11.0, "roll_deg": lerp(0.25, 0.0, s)}

    # Beat 3C: Locked hero settle orbit on brushed-steel tray framing fused lump cleanly above GOYAL S MO (Z=0.646)
    s = smoothstep(0.0, 1.0, (ff - float(EV["tray_impact"])) / max(1.0, float(TOTAL_FRAMES) - float(EV["tray_impact"])))
    az, rad = lerp(math.radians(8.0), math.radians(-10.0), s), lerp(0.635, 0.560, s)
    loc = (rad * math.sin(az), -rad * math.cos(az), lerp(0.802, 0.772, s))
    tgt = lerp3((0.0, 0.0, 0.692), (0.0, 0.0, 0.690), s)
    return {"loc": loc, "tgt": tgt, "lens": lerp(48.0, 58.0, s), "fstop": lerp(11.0, 8.0, smoothstep(0.0, 0.30, s)), "roll_deg": lerp(0.0, -0.4, s)}


def camera_azimuth_deg_at(f: float) -> float:
    """Return horizontal camera azimuth angle in degrees relative to -Y axis (0 = straight front)."""
    pose = camera_pose_at(f)
    dx = float(pose["loc"][0]) - float(pose["tgt"][0])
    dy = float(pose["tgt"][1]) - float(pose["loc"][1])
    return math.degrees(math.atan2(dx, max(1e-6, dy)))

