"""tp_contract.py — Pure-Python SSOT for S3-11 `how-many-toilet-paper-rolls-stop-bullet` (ZERO `bpy`, <= 310 lines)."""
from __future__ import annotations
import math
from typing import Any

EPISODE_SLUG = "how-many-toilet-paper-rolls-stop-bullet"
AUDIO_VERSION = "v1_tp_rolls_deagle"
FPS, TOTAL_FRAMES, RES_X, RES_Y = 60, 1440, 1080, 1920
DURATION_S = TOTAL_FRAMES / float(FPS)  # 24.00 s

CYC_TEAL_LINEAR: tuple[float, float, float] = (0.016, 0.210, 0.286)
ASSET_IDS: dict[str, str] = {
    "hdri_studio": "studio_small_09", "pbr_steel": "Metal046B", "pbr_gunmetal": "Metal009",
    "pbr_chrome": "Metal049A", "pbr_copper": "Metal048B", "pbr_paper": "Paper005",
    "pbr_cardboard": "Cardboard004", "pbr_bench": "wood_table_001",
    "deagle_glb": "desert_eagle_50ae.glb", "bullet_glb": "bullet_50ae_jhp.glb",
}

# Parallel Twin-Lane Ballistic Steel Bench Geometry (bullet travels +X, upright axis-vertical Z rolls)
ROLL_OUTER_R, ROLL_CORE_R, ROLL_HEIGHT = 0.0560, 0.0210, 0.1020
ROLL_HALF_H = 0.5 * ROLL_HEIGHT  # 0.0510m -> rolls span Z = -0.0510 .. +0.0510m

# Lane 1 (Front, Dense 1-Ply, 18 rolls, zero gaps, Roll #16 center 1.736m -> dead-stop 1.745m)
Y_LANE1, LANE1_N_ROLLS, LANE1_DIAM, LANE1_OUTER_R = 0.0000, 18, 0.1120, 0.0560
LANE1_X0, LANE1_X1 = 0.0000, LANE1_N_ROLLS * LANE1_DIAM  # 0.000 .. 2.016m
LANE1_ROLL16_CX, LANE1_STOP_X = 15.5 * LANE1_DIAM, 1.7450

# Lane 2 (Parallel Back, Fluffy 2-Ply, 28 rolls, puffier 0.116m diam, Roll #26 center 2.958m -> dead-stop 2.965m)
Y_LANE2, LANE2_N_ROLLS, LANE2_DIAM, LANE2_OUTER_R = 0.2600, 28, 0.1160, 0.0580
LANE2_X0, LANE2_X1 = 0.0000, LANE2_N_ROLLS * LANE2_DIAM  # 0.000 .. 3.248m
LANE2_ROLL26_CX, LANE2_STOP_X = 25.5 * LANE2_DIAM, 2.9650

# Two Chrome .50 AE Desert Eagles on Recoil Sleds & .50 AE Copper-Jacketed Projectile
X_MUZZLE, BULLET_SPAWN_X = -0.1800, -0.1750
BULLET_RADIUS, BULLET_LEN = 0.0085, 0.0320

# Twin-Lane Steel Ballistic Trough, Vernier Caliper Rails & Studio Floor
Z_BENCH_TOP, Z_BENCH_BOT, Z_STUDIO_FLOOR = -ROLL_HALF_H, -0.1800, -1.1000
BENCH_X0, BENCH_X1 = -0.4600, 3.3600
BENCH_Y_FRONT, BENCH_Y_BACK = -0.0950, 0.3650
Y_RAIL1_FRONT, Y_RAIL2_FRONT = -0.0880, Y_LANE2 - 0.0880
Z_RAIL_CTR, Z_RAIL_BOT = -0.0720, -0.0840
GATE_HEADER_Z_MIN, GATE_HEADER_Z_MAX = 0.0820, 0.1680
CALIPER_NUM_Z_TOP, CALIPER_NUM_Z_BOT = -0.0940, -0.1140

# 100% In-World 3D Diegetic Branding (satin-silver embossed plates on front steel bench apron)
BRAND_TEXT = "GOYAL S MO"
BRAND_POS: tuple[float, float, float] = (0.2500, -0.1840, -0.1000)
BRAND_PAYOFF_POS: tuple[float, float, float] = (2.1500, -0.1840, -0.1000)
BRAND_PLATE_HALF_X, BRAND_PLATE_HALF_Z = 0.0980, 0.0145
BRAND_PAYOFF_HALF_X, BRAND_PAYOFF_HALF_Z = 0.1450, 0.0195

# 7 Editorial Shots / 9 Subshots (CONSTANT hard cuts on HARD_CUT_PRE_FRAMES, ZERO void teleports)
BEATS: dict[str, tuple[int, int]] = {
    "S1_MACRO_DEAGLE_FIRE": (1, 84), "S2_FRONT34_ROLL_IMPACT": (85, 274),
    "S3_SNOW_EXPLOSION": (275, 398), "S4_XRAY_LAYER_DRAG": (399, 710),
    "S5_LANE1_GOLD16_STOP": (711, 894), "S6_TWIN_LANE_2PLY_BLAST": (895, 1227),
    "S7_GOLD26_CLIMAX_PAYOFF": (1228, 1440),
}
SUBSHOTS: tuple[tuple[str, int, int], ...] = (
    ("1_macro_deagle_fire", 1, 84), ("2_front34_roll_impact", 85, 274),
    ("3_snow_explosion", 275, 398), ("4_xray_layer_drag", 399, 710),
    ("5_lane1_gold16_stop", 711, 894), ("6a_twin_lane_compare", 895, 1137),
    ("6b_gun2_blast_pass16", 1138, 1227), ("7a_gold26_stop", 1228, 1345),
    ("7b_diagonal_payoff", 1346, 1440),
)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (84, 274, 398, 710, 894, 1137, 1227, 1345)

# Event Dictionary (locked +/-1f to real en-US-BrianNeural voice_manifest.json & real Foley)
EV: dict[str, int] = {
    "shot1_hammer": 10,          # 0.167s — chrome .50 AE Desert Eagle hammer drop
    "shot1_fire": 18,            # 0.300s — Word-1 Mute-Test .50 AE muzzle blast
    "shot1_casing": 32,          # 0.533s — brass .50 AE casing eject & ping
    "shot1_impact": 96,          # 1.600s — "fires" (1.588s, f=95.3) -> slams into Roll #1
    "roll_explode_snow": 323,    # 5.383s — "explode" (5.373s, f=322.4) -> snow burst
    "xray_cutaway_open": 399,    # 6.650s — "hundreds" (6.627s, f=397.6) -> X-ray spiral cutaway
    "paper_drag_peak": 496,      # 8.267s — "drag" (8.259s, f=495.5) -> tight layer drag
    "hl_single_ply": 622,        # 10.367s — "zero gaps" (10.367s, f=622.0) -> 1-ply density glow
    "lane1_decel_grip": 745,     # 12.417s — "drain" (12.409s, f=744.6) -> dense brake plug
    "lane1_stop_16": 849,        # 14.150s — "16" (14.155s, f=849.3) -> Gold 16 dead-stop lock!
    "hl_two_ply_air": 1031,      # 17.183s — "trap more air" (17.176s, f=1030.6) -> cyan air pockets
    "shot2_fire": 1138,          # 18.967s — "so the bullet" -> Gun 2 fires on Lane 2
    "shot2_casing": 1150,        # 19.167s — Gun 2 brass casing eject
    "shot2_impact": 1175,        # 19.583s — "punches" (19.578s, f=1174.7) -> slams into 2-ply Roll #1
    "shot2_pass_16": 1214,       # 20.233s — "straight through" -> blasts past Gold 16 line!
    "bgm_silence_start": 1266,   # 21.100s -> 21.400s = EXACT 300ms digital silence (peak=0.00000)
    "lane2_stop_26": 1284,       # 21.400s — "26." (21.412s, f=1284.7) -> Gold 26 dead-stop lock!
    "bgm_resume": 1284,          # 21.400s — crisp Gold 26 climax lock & orchestral resolve
    "payoff_settle": 1392,       # 23.200s — twin-lane 16 vs 26 high-angle payoff hold
}

# EXACT LOCKED VERBATIM USER-APPROVED VOICEOVER SCRIPT (en-US-BrianNeural, 300ms silence before "26.")
VOICE_SEGMENTS: tuple[dict[str, Any], ...] = (
    {"id": "b1_hook", "start_s": 0.06, "max_end_s": 4.56, "rate": "+3%",
     "text": "A .50-caliber Desert Eagle fires straight into a row of toilet paper rolls.",
     "tts_text": "A fifty-caliber Desert Eagle fires straight into a row of toilet paper rolls."},
    {"id": "b2_explode", "start_s": 4.58, "max_end_s": 9.84, "rate": "+3%",
     "text": "The first rolls explode into snow, while hundreds of tight paper layers drag against the spinning bullet."},
    {"id": "b3_single_ply", "start_s": 9.88, "max_end_s": 14.84, "rate": "+3%",
     "text": "Packed with zero gaps, dense single-ply rolls drain its speed and stop it dead at 16."},
    {"id": "b4_two_ply", "start_s": 14.90, "max_end_s": 18.88, "rate": "+3%",
     "text": "Softer two-ply rolls feel thicker, but trap more air and less paper—"},
    {"id": "b5_punch", "start_s": 18.89, "max_end_s": 21.14, "rate": "+3%",
     "text": "so the bullet punches straight through until roll"},
    {"id": "b6_climax_26", "start_s": 21.40, "max_end_s": 22.30, "rate": "+0%",
     "text": "26."},
)

SUBTITLE_SPEC: dict[str, Any] = {
    "font_name": "DejaVu Sans", "font_file": "DejaVuSans-Bold.ttf", "font_size": 62,
    "margin_v": 390, "outline_px": 4, "shadow_px": 2, "max_words": 4, "max_chars": 24, "ndc_y_center": -0.562,
}

# 12 QA Hero Frames spanning all 7 shots, gun fire, snow burst, X-ray brake plug, Gold 16, 1-vs-2-ply, pass 16, Gold 26 & 16-vs-26 payoff
QA_HERO_FRAMES: tuple[int, ...] = (22, 68, 128, 336, 510, 660, 862, 1050, 1146, 1214, 1296, 1416)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _pow_pos(v: float, exp: float) -> float:
    return math.pow(max(0.0, float(v)), float(exp))


def roll_center_x(lane: int, idx: int) -> float:
    """World X center of 0-indexed roll `idx` on lane 1 (`0..17`) or lane 2 (`0..27`)."""
    return (float(idx) + 0.5) * (LANE1_DIAM if lane == 1 else LANE2_DIAM)


def gun_recoil_x(lane: int, f: float) -> tuple[float, float]:
    """Return `(sled_recoil_x, slide_kick_x)` damped spring recoil for Gun 1 or Gun 2."""
    f_fire = float(EV["shot1_fire"] if lane == 1 else EV["shot2_fire"])
    if f < f_fire:
        return (0.0, 0.0)
    dt = (float(f) - f_fire) / float(FPS)
    return (
        -0.022 * math.exp(-dt * 11.0) * math.sin(min(1.0, dt * 28.0) * math.pi * 0.5),
        -0.048 * math.exp(-dt * 26.0) * math.sin(min(1.0, dt * 65.0) * math.pi * 0.5),
    )


def bullet1_state_at(f: float) -> dict[str, Any]:
    """Lane 1 dense 1-ply .50 AE trajectory: fires f=18 -> hits Roll 1 f=96 -> dead-stops Roll 16 (1.745m) f=849."""
    ff = float(f)
    f_fire, f_imp, f_stop = float(EV["shot1_fire"]), float(EV["shot1_impact"]), float(EV["lane1_stop_16"])
    mf = clamp(0.18 * smoothstep(f_imp, 310.0, ff) + 0.52 * smoothstep(320.0, 680.0, ff) + 0.30 * smoothstep(690.0, f_stop, ff), 0.0, 1.0)
    if ff < f_fire:
        x, spin, spd = BULLET_SPAWN_X, 0.0, 0.0
    elif ff <= 84.0:
        u = clamp((ff - f_fire) / max(1.0, 84.0 - f_fire), 0.0, 1.0)
        x, spin, spd = lerp(BULLET_SPAWN_X, -0.0180, _pow_pos(u, 0.96)), u * 26.0, 1.0
    elif ff <= f_imp:
        u = clamp((ff - 84.0) / max(1.0, f_imp - 84.0), 0.0, 1.0)
        x, spin, spd = lerp(-0.0180, 0.0120, u), 26.0 + 4.0 * u, 0.98
    elif ff <= 274.0:
        s = 1.0 - _pow_pos(1.0 - clamp((ff - f_imp) / (274.0 - f_imp), 0.0, 1.0), 1.40)
        x, spin, spd = lerp(0.0120, 0.4480, s), 30.0 + 18.0 * s, lerp(0.95, 0.80, s)
    elif ff <= 398.0:
        s = 1.0 - _pow_pos(1.0 - clamp((ff - 274.0) / (398.0 - 274.0), 0.0, 1.0), 1.18)
        x, spin, spd = lerp(0.4480, 0.8960, s), 48.0 + 14.0 * s, lerp(0.80, 0.64, s)
    elif ff <= 710.0:
        s = 1.0 - _pow_pos(1.0 - clamp((ff - 398.0) / (710.0 - 398.0), 0.0, 1.0), 1.32)
        x, spin, spd = lerp(0.8960, 1.5680, s), 62.0 + 16.0 * s, lerp(0.64, 0.28, s)
    elif ff <= f_stop:
        u = smoothstep(710.0, f_stop, ff)
        x, spin, spd = lerp(1.5680, LANE1_STOP_X + 0.0018, _pow_pos(u, 0.72)), 78.0 + 4.0 * u, lerp(0.28, 0.0, u)
    else:
        dt = (ff - f_stop) / float(FPS)
        env = 1.0 - smoothstep(f_stop + 6.0, f_stop + 12.0, ff)
        x, spin, spd = LANE1_STOP_X + 0.0018 * math.exp(-dt * 18.0) * math.cos(dt * 26.0) * env, 82.0, 0.0
    rolls = 16.0 if ff >= f_stop else clamp((x - LANE1_X0) / LANE1_DIAM, 0.0, 15.98)
    return {
        "lane": 1, "nose_x": x, "y": Y_LANE1, "z": 0.0, "roll_count": rolls, "mushroom": mf,
        "rad_scale": lerp(1.0, 1.62, mf), "len_scale": lerp(1.0, 0.68, mf), "spin_rad": spin,
        "speed_norm": spd, "visible": ff >= f_fire, "stopped": ff >= f_stop,
    }


def bullet2_state_at(f: float) -> dict[str, Any]:
    """Lane 2 fluffy 2-ply .50 AE trajectory: fires f=1138 -> hits f=1175 -> passes Gold 16 f=1214 -> stops Roll 26 f=1284."""
    ff = float(f)
    f_fire, f_imp, f_p16, f_stop = float(EV["shot2_fire"]), float(EV["shot2_impact"]), float(EV["shot2_pass_16"]), float(EV["lane2_stop_26"])
    mf = clamp(0.25 * smoothstep(f_imp, f_p16, ff) + 0.65 * smoothstep(f_p16, f_stop, ff), 0.0, 0.90)
    if ff < f_fire:
        x, spin, spd = BULLET_SPAWN_X, 0.0, 0.0
    elif ff <= f_imp:
        u = clamp((ff - f_fire) / max(1.0, f_imp - f_fire), 0.0, 1.0)
        x, spin, spd = lerp(BULLET_SPAWN_X, 0.0200, u), u * 16.0, 1.0
    elif ff <= f_p16:
        s = 1.0 - _pow_pos(1.0 - clamp((ff - f_imp) / max(1.0, f_p16 - f_imp), 0.0, 1.0), 1.12)
        x, spin, spd = lerp(0.0200, 1.8350, s), 16.0 + 38.0 * s, lerp(1.0, 0.68, s)
    elif ff <= f_stop:
        s = 1.0 - _pow_pos(1.0 - clamp((ff - f_p16) / max(1.0, f_stop - f_p16), 0.0, 1.0), 1.55)
        x, spin, spd = lerp(1.8350, LANE2_STOP_X + 0.0020, s), 54.0 + 20.0 * s, lerp(0.68, 0.0, s)
    else:
        dt = (ff - f_stop) / float(FPS)
        env = 1.0 - smoothstep(f_stop + 6.0, f_stop + 12.0, ff)
        x, spin, spd = LANE2_STOP_X + 0.0020 * math.exp(-dt * 18.0) * math.cos(dt * 26.0) * env, 74.0, 0.0
    rolls = 26.0 if ff >= f_stop else clamp((x - LANE2_X0) / LANE2_DIAM, 0.0, 25.98)
    return {
        "lane": 2, "nose_x": x, "y": Y_LANE2, "z": 0.0, "roll_count": rolls, "mushroom": mf,
        "rad_scale": lerp(1.0, 1.54, mf), "len_scale": lerp(1.0, 0.72, mf), "spin_rad": spin,
        "speed_norm": spd, "visible": ff >= f_fire, "stopped": ff >= f_stop,
    }


def caliper_state_at(f: float) -> dict[str, Any]:
    """Live Zero-Parallax Twin-Lane Vernier Caliper state: active lane, nose X, roll count 0..16 / 0..26, gold locks."""
    ff = float(f)
    b1, b2 = bullet1_state_at(ff), bullet2_state_at(ff)
    active_lane = 1 if ff < float(EV["shot2_fire"]) else 2
    l1_x = LANE1_STOP_X if ff >= float(EV["lane1_stop_16"]) else clamp(b1["nose_x"], 0.0, LANE1_STOP_X)
    l2_x = LANE2_STOP_X if ff >= float(EV["lane2_stop_26"]) else clamp(b2["nose_x"], 0.0, LANE2_STOP_X)
    g16 = 0.0 if ff < float(EV["lane1_stop_16"]) else smoothstep(float(EV["lane1_stop_16"]), float(EV["lane1_stop_16"]) + 8.0, ff)
    g26 = 0.0 if ff < float(EV["lane2_stop_26"]) else smoothstep(float(EV["lane2_stop_26"]), float(EV["lane2_stop_26"]) + 8.0, ff)
    act_x, act_cnt = (l1_x, b1["roll_count"]) if active_lane == 1 else (l2_x, b2["roll_count"])
    act_int = 16 if (active_lane == 1 and b1["stopped"]) else (26 if (active_lane == 2 and b2["stopped"]) else int(act_cnt + 0.05))
    return {
        "active_lane": active_lane, "nose_x": act_x, "lane1_x": l1_x, "lane2_x": l2_x,
        "roll_count": act_cnt, "roll_int": act_int, "gold_lock": g16 if active_lane == 1 else g26,
        "gold16_lock": g16, "gold26_lock": g26, "passed_16": ff >= float(EV["shot2_pass_16"]),
    }


def highlight_weights_at(f: float) -> dict[str, float]:
    """Diegetic highlight pulses: X-ray cutaway, single-ply density, two-ply air pockets, Gold 16 & Gold 26 beams."""
    ff = float(f)
    pulse = lambda t0, p0, p1, t1: clamp(smoothstep(t0, p0, ff) * (1.0 - smoothstep(p1, t1, ff)), 0.0, 1.0)
    return {
        "xray_cutaway": smoothstep(395.0, 405.0, ff) * (1.0 - smoothstep(890.0, 898.0, ff)),
        "single_ply": pulse(614.0, 632.0, 804.0, 845.0),
        "two_ply_air": pulse(920.0, 955.0, 1122.0, 1146.0),
        "paper_drag": pulse(430.0, 488.0, 735.0, 842.0),
        "gold16_beam": smoothstep(float(EV["lane1_stop_16"]), float(EV["lane1_stop_16"]) + 10.0, ff),
        "gold26_beam": smoothstep(float(EV["lane2_stop_26"]), float(EV["lane2_stop_26"]) + 8.0, ff),
    }


def camera_pose_at(f: float) -> dict[str, Any]:
    """Deterministic V2 9:16 9-subshot camera (CONSTANT cuts on HARD_CUT_PRE_FRAMES, ZERO parallax on 4, 5 & 7A)."""
    ff = clamp(float(f), 1.0, float(TOTAL_FRAMES))
    if ff <= 84.0:  # Shot 1: Tight heroic 3/4 macro .50 AE fire (69.5->68mm, f/9.0, ejection side + Roll #1)
        u = (ff - 1.0) / 83.0
        tx = lerp(-0.248, -0.252, smoothstep(0.18, 1.0, u))
        return {"loc": (lerp(-1.320, -1.365, u), lerp(-1.140, -1.180, u), lerp(0.062, 0.052, u)),
                "tgt": (tx, Y_LANE1, lerp(-0.020, -0.018, u)), "lens": lerp(69.5, 68.0, u), "fstop": 9.0, "roll_deg": lerp(-0.4, 0.2, u)}
    if ff <= 274.0:  # Shot 2: Tighter 1.4x front-3/4 bench, Roll #1-4 snow burst & GOYAL S MO plate (52-55mm)
        u, bx = (ff - 85.0) / 189.0, bullet1_state_at(ff)["nose_x"]
        tx = lerp(max(0.172, bx + 0.068), bx + 0.006, smoothstep(132.0, 178.0, ff))
        return {"loc": (tx + lerp(0.420, 0.280, u), lerp(-1.180, -1.140, u), lerp(0.155, 0.132, u)),
                "tgt": (tx, 0.010, -0.010), "lens": lerp(52.0, 55.0, u), "fstop": 5.6, "roll_deg": lerp(0.3, -0.2, u)}
    if ff <= 398.0:  # Shot 3: Tight front-3/4 backlit paper snow explosion along Rolls 4..8 (56-58mm, f/8.0)
        u, bx = (ff - 275.0) / 123.0, bullet1_state_at(ff)["nose_x"]
        return {"loc": (bx + lerp(0.300, 0.220, u), lerp(-1.050, -1.030, u), lerp(0.115, 0.095, u)),
                "tgt": (bx, Y_LANE1, -0.005), "lens": lerp(56.0, 58.0, u), "fstop": 8.0, "roll_deg": lerp(-0.3, 0.2, u)}
    if ff <= 710.0:  # Shot 4: Exact orthogonal zero-parallax X-ray cutaway & 1-ply drag (64-65.5mm, f/11)
        u, bx = (ff - 399.0) / 311.0, bullet1_state_at(ff)["nose_x"]
        return {"loc": (bx, lerp(-1.240, -1.230, u), 0.014),
                "tgt": (bx, Y_LANE1, lerp(-0.004, 0.004, u)), "lens": lerp(64.0, 65.5, u), "fstop": 11.0, "roll_deg": 0.0}
    if ff <= 894.0:  # Shot 5: Exact orthogonal zero-parallax Gold 16 Stop Gate + separated 16 caliper (62-63.5mm, f/11)
        u, bx = (ff - 711.0) / 183.0, bullet1_state_at(ff)["nose_x"]
        pull = smoothstep(0.68, 1.0, u)
        return {"loc": (bx, lerp(-1.220, -1.280, u) - 0.030 * pull, 0.015),
                "tgt": (bx, Y_LANE1, lerp(0.008, 0.014, u)), "lens": lerp(63.5, 62.0, u), "fstop": 11.0, "roll_deg": 0.0}
    if ff <= 1137.0:  # Shot 6A: Dramatic tight elevated 3/4 macro 1-Ply vs 2-Ply comparison (~57-58mm, f/14.0)
        u = (ff - 895.0) / 242.0
        tx = lerp(0.950, 1.100, u)
        return {"loc": (tx - lerp(0.150, 0.130, u), lerp(-0.840, -0.790, u), lerp(0.580, 0.530, u)),
                "tgt": (tx, 0.130, -0.022), "lens": lerp(56.0, 58.0, u), "fstop": 14.0, "roll_deg": lerp(-0.2, 0.1, u)}
    if ff <= 1227.0:  # Shot 6B: Gun 2 fire -> settle smoothly onto Gold 16 gate BEFORE f=1214 (near-zero pan blur)
        u0, w = (ff - 1138.0) / 89.0, smoothstep(1152.0, 1196.0, ff)
        drift = 0.020 * ((ff - 1196.0) / 31.0 if ff > 1196.0 else 0.0)
        tx = lerp(lerp(-0.210, -0.185, clamp(u0 * 4.5, 0.0, 1.0)), 1.770 + drift, w)
        return {"loc": (tx - lerp(0.140, 0.340, w), lerp(-1.100, -1.020, w) + 0.020 * u0, lerp(0.610, 0.440, w)),
                "tgt": (tx, lerp(Y_LANE2, 0.190, w), lerp(-0.015, 0.025, w)),
                "lens": lerp(46.0, 60.0, w), "fstop": lerp(11.0, 14.0, w), "roll_deg": lerp(0.2, 0.0, w)}
    if ff <= 1345.0:  # Shot 7A: Exact orthogonal zero-parallax Gold 26 Stop Gate + separated 26 caliper (62mm, f/11)
        u, bx2 = (ff - 1228.0) / 117.0, bullet2_state_at(ff)["nose_x"]
        pull = smoothstep(0.50, 1.0, u)
        return {"loc": (bx2, Y_LANE2 - lerp(1.240, 1.290, u) - 0.020 * pull, 0.015),
                "tgt": (bx2, Y_LANE2, lerp(0.008, 0.014, u)), "lens": lerp(63.0, 62.0, u), "fstop": 11.0, "roll_deg": 0.0}
    # Shot 7B (1346..1440): Iconic Elevated Diagonal 3/4 Crane Payoff sweeping Lane 1 (16) -> Lane 2 (26)
    u = (ff - 1346.0) / 94.0
    return {"loc": (lerp(0.560, 0.440, u), lerp(-1.100, -1.200, u), lerp(1.160, 1.270, u)),
            "tgt": (lerp(2.210, 2.200, u), lerp(0.120, 0.130, u), lerp(-0.030, -0.048, u)),
            "lens": lerp(36.8, 36.2, u), "fstop": 11.0, "roll_deg": 0.0}


def focus_distance_at(f: float, cam_loc: tuple[float, float, float], tgt: tuple[float, float, float]) -> float:
    """Optical focus: harmonic midpoint on ortho calipers & locked sharp on X=1.75..1.88, Y=+0.26 at pass-16."""
    ff, d_tgt = float(f), max(0.05, math.dist(cam_loc, tgt))
    if 399.0 <= ff <= 894.0:
        d_b, d_r = max(0.05, math.dist(cam_loc, (tgt[0], Y_LANE1, 0.0))), max(0.05, math.dist(cam_loc, (tgt[0], Y_RAIL1_FRONT, Z_RAIL_CTR)))
        return (2.0 * d_b * d_r) / (d_b + d_r)
    if 1195.0 <= ff <= 1227.0:
        return max(0.05, math.dist(cam_loc, (clamp(tgt[0], 1.75, 1.88), Y_LANE2, 0.0)))
    if 1228.0 <= ff <= 1345.0:
        d_b, d_r = max(0.05, math.dist(cam_loc, (tgt[0], Y_LANE2, 0.0))), max(0.05, math.dist(cam_loc, (tgt[0], Y_RAIL2_FRONT, Z_RAIL_CTR)))
        return (2.0 * d_b * d_r) / (d_b + d_r)
    return d_tgt


def hero_aabb_at(f: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Active focal hero AABB `(min_xyz, max_xyz)` for 9:16 NDC 8-corner framing QA."""
    ff = float(f)
    if ff <= 84.0:
        bx = bullet1_state_at(ff)["nose_x"]
        return ((-0.455, -0.04, -0.135), (max(bx + 0.02, -0.02), 0.04, 0.05))
    if ff <= 398.0:
        bx = bullet1_state_at(ff)["nose_x"]
        return ((max(0.0, bx - 0.14), -0.06, -0.08), (min(LANE1_X1, bx + 0.14), 0.06, 0.06))
    if ff <= 894.0:
        bx = bullet1_state_at(ff)["nose_x"]
        z_hi = GATE_HEADER_Z_MAX if ff >= 711.0 else 0.056
        return ((max(0.0, bx - 0.075), -0.056, CALIPER_NUM_Z_BOT), (min(LANE1_X1, bx + 0.075), 0.056, z_hi))
    if ff <= 1137.0:
        cx = lerp(0.950, 1.100, (ff - 895.0) / 242.0)
        return ((cx - 0.105, -0.056, -0.052), (cx + 0.105, Y_LANE2 + 0.058, 0.052))
    if ff <= 1227.0:
        if ff < 1165.0:
            return ((-0.453, Y_LANE2 - 0.05, -0.135), (0.06, Y_LANE2 + 0.06, 0.055))
        cx = clamp(camera_pose_at(ff)["tgt"][0] - 0.025, 0.0, LANE2_X1)
        return ((max(0.0, cx - 0.11), -0.04, -0.06), (min(LANE2_X1, cx + 0.11), Y_LANE2 + 0.06, GATE_HEADER_Z_MAX))
    if ff <= 1345.0:
        bx = bullet2_state_at(ff)["nose_x"]
        return ((max(1.80, bx - 0.075), Y_LANE2 - 0.058, CALIPER_NUM_Z_BOT), (min(LANE2_X1, bx + 0.075), Y_LANE2 + 0.058, GATE_HEADER_Z_MAX))
    return ((LANE1_STOP_X - 0.05, -0.06, -0.084), (LANE2_STOP_X + 0.06, Y_LANE2 + 0.06, GATE_HEADER_Z_MAX))
