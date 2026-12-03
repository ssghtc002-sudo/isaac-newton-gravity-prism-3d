"""
chip_contract.py — Pure-Python Single Source of Truth (SSOT) for
`impossible-ai-chip` (V17 Hybrid Photoreal 4K `@zackdfilms × @shirusekaii` Workbench Diorama):
"Why Is This AI Chip Almost Impossible to Copy?" (60 fps, 1800 frames, 30.0 s, 9:16 Portrait).
STRICT ZERO-`bpy` MODULE (`<= 350` lines).
"""
from __future__ import annotations

import math
from typing import Any

EPISODE_SLUG = "impossible-ai-chip"
SAFE_NAME = "impossible_ai_chip"
EPISODE_TITLE = "Why Is This AI Chip Almost Impossible to Copy?"
AUDIO_VERSION = "v17.2"

FPS = 60
DURATION_S = 30.0
TOTAL_FRAMES = 1800

RES_W, RES_H = 1080, 1920
ASPECT_W_OVER_H = RES_W / float(RES_H)  # 0.5625
SENSOR_FIT = "VERTICAL"
SENSOR_W_MM = 36.0
SENSOR_H_EFF_MM = 36.0
SENSOR_W_EFF_MM = SENSOR_H_EFF_MM * ASPECT_W_OVER_H  # 20.25 mm

ASSET_IDS: dict[str, str] = {
    "gpu_pcb_blendkit": "2cf708e9-5c34-4755-9fac-b8d5f488de5b",        # RTX 3090 Gigabyte GeForce Eagle OC PCB
    "gpu_card_blendkit": "9b2177fd-3d19-476d-8999-62b4af0e3d73",       # Gigabyte GeForce Triple-Fan Shroud
    "screwdriver_blendkit": "52e7da1e-3bbe-4b88-877e-b5975d62faf8",    # Phillips Screwdriver
    "caliper_blendkit": "741c7306-1d5c-408d-859a-99f1fd5e4576",        # Digital Caliper
    "bus_blendkit": "a30c8001-3e0b-4410-8056-245943ac4df6",            # Neoplan Skyliner Double-Decker Bus
    "hdri_workshop": "aircraft_workshop_01",                           # Warm Workshop EXR
    "hdri_studio": "studio_small_09",                                  # Crisp Specular Studio EXR
    "desk_wood_pbr": "wood_table_001",                                 # Verified Poly Haven 2K Oak Table PBR
    "ph_screwdrivers": "screwdrivers_02",
    "ph_ratchet": "ratchet_wrench",
    "ph_wrench": "combination_wrench",
    "ph_pliers": "tongue_groove_pliers",
}

DESK_TOP_Z = 0.850
MAT_TOP_Z = 0.854
PEGBOARD_Y = 0.440
PEGBOARD_Z_CENTER = 1.340

GPU_CENTER_XY = (-0.340, 0.000)
GPU_PCB_Z = MAT_TOP_Z + 0.014
GPU_DIE_WORLD = (-0.340, 0.000, GPU_PCB_Z + 0.0045)
SCREW_BIN_WORLD = (-0.175, 0.095, MAT_TOP_Z)

EUV_MINI_CENTER = (0.000, 0.015, MAT_TOP_Z)
BUS_MINI_CENTER = (-0.115, -0.075, MAT_TOP_Z)
WEIGHT_180T_CENTER = (0.115, -0.080, MAT_TOP_Z)
GERMANY_MIRROR_CENTER = (0.000, -0.105, MAT_TOP_Z + 0.010)

SAND_PILE_CENTER = (0.235, -0.095, MAT_TOP_Z)
CUDA_RAIL_CENTER = (0.345, 0.020, MAT_TOP_Z)

STAGE2_ORIGIN = (40.000, 0.000, 1.200)
DROPLET_IMPACT_WORLD = (40.000, 0.000, 1.200)
ZEISS_MIRROR_STAGE2 = (40.065, 0.055, 1.235)

BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 300),
    "beat2": (301, 630),
    "beat3": (631, 1050),
    "beat4": (1051, 1350),
    "beat5": (1351, 1650),
    "beat6": (1651, 1800),
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A": (1, 80),
    "1B": (81, 192),
    "1C": (193, 300),
    "2A": (301, 465),
    "2B": (466, 630),
    "3A": (631, 840),
    "3B": (841, 1050),
    "4A": (1051, 1350),
    "5A": (1351, 1650),
    "6A": (1651, 1800),
}

HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({80, 192, 300, 465, 630, 840, 1050, 1350, 1650})

HERO_QA_FRAMES: tuple[int, ...] = (1, 55, 140, 250, 380, 560, 760, 900, 1200, 1430, 1580, 1715)

EV: dict[str, int] = {
    "screw_unspin": 8,
    "screw_bin_clink": 48,
    "cooler_lift_done": 72,
    "caliper_snap": 105,
    "nanogrid_pulse": 210,
    "euv_drop_thud": 324,
    "bus_drop_click": 356,
    "euv_door_slide": 485,
    "tin_stream_start": 642,
    "laser_pulse_1": 745,
    "bgm_silence_start": 868,
    "laser_pulse_2_plasma": 876,
    "bgm_resume": 888,
    "germany_mirror_reveal": 1075,
    "bump_caliper_ping": 1210,
    "sand_pour_shimmer": 1368,
    "cuda_rail_lock": 1425,
    "ai_block_1": 1465,
    "ai_block_2": 1505,
    "ai_block_3": 1545,
    "diorama_wide_cut": 1651,
    "loop_whip_start": 1752,
}

VOICE_SEGMENTS: list[dict[str, Any]] = [
    {
        "id": "seg01_hook", "beat": "beat1", "start_s": 0.06, "end_s": 4.85, "rate": "+2%",
        "text": "Unscrew this graphics card, and eighty billion transistors sit inside one fingernail of silicon. Steal the blueprint? You still can't copy it.",
    },
    {
        "id": "seg02_euv", "beat": "beat2", "start_s": 5.10, "end_s": 10.30, "rate": "+2%",
        "text": "Printing it takes a bus-sized machine weighing a hundred and eighty tons, built by just one company on Earth.",
    },
    {
        "id": "seg03_plasma", "beat": "beat3", "start_s": 10.60, "end_s": 17.25, "rate": "+1%",
        "text": "Inside, molten tin drops fire fifty thousand times a second—hit twice by lasers to spark plasma forty times hotter than the sun.",
    },
    {
        "id": "seg04_mirror", "beat": "beat4", "start_s": 17.60, "end_s": 22.30, "rate": "+2%",
        "text": "Its mirrors are so impossibly smooth, if one covered Germany, the tallest bump would be under a tenth of a millimeter.",
    },
    {
        "id": "seg05_cuda", "beat": "beat5", "start_s": 22.60, "end_s": 27.30, "rate": "+2%",
        "text": "Plus, a chip without software is just expensive sand—every AI tool rides Nvidia's 2006 software rails.",
    },
    {
        "id": "seg06_loop", "beat": "beat6", "start_s": 27.55, "end_s": 28.95, "rate": "+0%",
        "text": "Design, machine, and ecosystem—all under one heatsink.",
    },
]

AI_BLOCKS: tuple[dict[str, Any], ...] = (
    {"slug": "chatbots",     "label": "CHATBOTS",     "col_srgb": (0.86, 0.28, 0.56), "slot": (-0.044, 0, 0), "drop_f": 1460},
    {"slug": "image_ai",     "label": "IMAGE AI",     "col_srgb": (0.92, 0.56, 0.14), "slot": ( 0.044, 0, 0), "drop_f": 1478},
    {"slug": "voice_ai",     "label": "VOICE AI",     "col_srgb": (0.34, 0.72, 0.22), "slot": (-0.044, 0, 1), "drop_f": 1498},
    {"slug": "self_driving", "label": "SELF-DRIVING", "col_srgb": (0.18, 0.44, 0.86), "slot": ( 0.044, 0, 1), "drop_f": 1516},
    {"slug": "proteins",     "label": "PROTEINS",     "col_srgb": (0.84, 0.20, 0.20), "slot": (-0.044, 0, 2), "drop_f": 1536},
    {"slug": "robots",       "label": "ROBOTS",       "col_srgb": (0.16, 0.74, 0.64), "slot": ( 0.000, 0, 3), "drop_f": 1556},
)


def _clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = _clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))


def spring_drop_z_offset(frame: float, start_f: float, dur_f: float = 24.0, drop_h: float = 0.22) -> float:
    if frame <= start_f:
        return drop_h
    u = (frame - start_f) / max(1.0, dur_f)
    if u >= 1.0:
        return 0.0
    if u < 0.55:
        t = u / 0.55
        return drop_h * (1.0 - t * t)
    b = (u - 0.55) / 0.45
    return drop_h * 0.11 * math.sin(math.pi * b) * (1.0 - b)


def gpu_cooler_lift_z_at(frame: float) -> float:
    fi = float(frame)
    if fi <= 1.0 or fi >= float(TOTAL_FRAMES):
        return 0.018
    if fi <= 80.0:
        return _lerp(0.018, 0.115, _smoothstep(1.0, 72.0, fi))
    if fi <= 1650.0:
        return 0.450
    if fi <= 1752.0:
        return _lerp(0.135, 0.042, _smoothstep(1651.0, 1752.0, fi))
    return _lerp(0.042, 0.018, _smoothstep(1752.0, float(TOTAL_FRAMES), fi))


def euv_door_slide_x_at(frame: float) -> float:
    fi = float(frame)
    return 0.0 if fi < 475.0 else 0.088 * _smoothstep(475.0, 545.0, fi)


def tin_droplet_pancake_factor_at(frame: float) -> float:
    return _smoothstep(742.0, 762.0, float(frame))


def plasma_explosion_strength_at(frame: float) -> float:
    fi = float(frame)
    if fi < 874.0 or fi > 1050.0:
        return 0.0
    if fi <= 886.0:
        return _smoothstep(874.0, 886.0, fi)
    return _lerp(1.0, 0.78, _smoothstep(886.0, 1045.0, fi))


_FRAME1_CAM = (-0.435, -0.460, 1.075)
_FRAME1_TGT = (-0.335,  0.005, 0.892)
_FRAME1_LENS = 78.0
_FRAME1_FSTOP = 4.0


def camera_pose_at(frame: float) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    fi = max(1.0, min(float(TOTAL_FRAMES), float(frame)))
    if fi <= 80.0:
        t = _smoothstep(1.0, 80.0, fi)
        cam, tgt = _lerp3(_FRAME1_CAM, (-0.405, -0.435, 1.095), t), _lerp3(_FRAME1_TGT, (-0.320, 0.015, 0.902), t)
        lens, fstop = _lerp(_FRAME1_LENS, 80.0, t), _lerp(_FRAME1_FSTOP, 4.0, t)
    elif fi <= 192.0:
        t = _smoothstep(81.0, 192.0, fi)
        cam, tgt = _lerp3((-0.385, -0.310, 1.045), (-0.365, -0.275, 1.020), t), _lerp3((-0.340, 0.0, 0.876), (-0.340, 0.0, 0.874), t)
        lens, fstop = _lerp(85.0, 92.0, t), 4.5
    elif fi <= 300.0:
        t = _smoothstep(193.0, 300.0, fi)
        cam, tgt = _lerp3((-0.352, -0.235, 1.035), (-0.345, -0.220, 0.985), t), _lerp3((-0.340, 0.0, 0.872), (-0.340, 0.0, 0.871), t)
        lens, fstop = _lerp(98.0, 112.0, t), 5.6
    elif fi <= 465.0:
        t = _smoothstep(301.0, 465.0, fi)
        cam, tgt = _lerp3((-0.095, -0.560, 1.135), (-0.055, -0.520, 1.115), t), _lerp3((-0.010, 0.0, 0.920), (0.0, 0.005, 0.915), t)
        lens, fstop = _lerp(62.0, 68.0, t), 5.0
    elif fi <= 630.0:
        t = _smoothstep(466.0, 630.0, fi)
        cam, tgt = _lerp3((-0.045, -0.395, 1.045), (-0.020, -0.340, 1.015), t), _lerp3((0.005, 0.015, 0.922), (0.010, 0.015, 0.920), t)
        lens, fstop = _lerp(74.0, 84.0, t), 4.5
    elif fi <= 840.0:
        t = _smoothstep(631.0, 840.0, fi)
        cam, tgt = _lerp3((39.935, -0.340, 1.245), (39.955, -0.300, 1.228), t), _lerp3((40.0, 0.0, 1.204), (40.0, 0.0, 1.200), t)
        lens, fstop = _lerp(88.0, 96.0, t), 2.8
    elif fi <= 1050.0:
        t = _smoothstep(841.0, 1050.0, fi)
        cam, tgt = _lerp3((39.940, -0.360, 1.235), (39.895, -0.440, 1.265), t), _lerp3((40.005, 0.005, 1.202), (40.025, 0.020, 1.215), t)
        lens, fstop = _lerp(86.0, 76.0, t), 3.2
    elif fi <= 1350.0:
        t = _smoothstep(1051.0, 1350.0, fi)
        cam, tgt = _lerp3((-0.055, -0.415, 1.075), (0.025, -0.365, 1.040), t), _lerp3((0.0, -0.090, 0.878), (0.005, -0.095, 0.874), t)
        lens, fstop = _lerp(74.0, 84.0, t), 4.5
    elif fi <= 1650.0:
        t = _smoothstep(1351.0, 1650.0, fi)
        cam, tgt = _lerp3((0.235, -0.585, 1.135), (0.315, -0.545, 1.120), t), _lerp3((0.315, -0.010, 0.905), (0.345, 0.015, 0.925), t)
        lens, fstop = _lerp(58.0, 62.0, t), 5.0
    elif fi <= 1752.0:
        t = _smoothstep(1651.0, 1752.0, fi)
        cam, tgt = _lerp3((0.000, -0.980, 1.310), (-0.060, -0.920, 1.280), t), _lerp3((0.0, 0.010, 0.925), (-0.040, 0.010, 0.920), t)
        lens, fstop = _lerp(46.0, 50.0, t), 5.6
    else:
        t = _smoothstep(1752.0, float(TOTAL_FRAMES), fi)
        cam, tgt = _lerp3((-0.060, -0.920, 1.280), _FRAME1_CAM, t), _lerp3((-0.040, 0.010, 0.920), _FRAME1_TGT, t)
        lens, fstop = _lerp(50.0, _FRAME1_LENS, t), _lerp(5.6, _FRAME1_FSTOP, t)

    dx, dy, dz = tgt[0] - cam[0], tgt[1] - cam[1], tgt[2] - cam[2]
    return cam, tgt, lens, fstop, math.sqrt(dx * dx + dy * dy + dz * dz)


def project_world_to_ndc(
    pt: tuple[float, float, float],
    cam_pos: tuple[float, float, float],
    look_target: tuple[float, float, float],
    lens_mm: float,
) -> tuple[float, float, float]:
    fx, fy, fz = look_target[0] - cam_pos[0], look_target[1] - cam_pos[1], look_target[2] - cam_pos[2]
    fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1e-9
    fwd = (fx / fl, fy / fl, fz / fl)
    rx, ry = fwd[1], -fwd[0]
    rl = math.sqrt(rx * rx + ry * ry) or 1e-9
    right = (rx / rl, ry / rl, 0.0)
    up = (right[1] * fwd[2], -right[0] * fwd[2], right[0] * fwd[1] - right[1] * fwd[0])

    vx, vy, vz = pt[0] - cam_pos[0], pt[1] - cam_pos[1], pt[2] - cam_pos[2]
    depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if depth <= 1e-6:
        return (999.0, 999.0, depth)
    cx = vx * right[0] + vy * right[1]
    cy = vx * up[0] + vy * up[1] + vz * up[2]
    half_h = (SENSOR_H_EFF_MM * 0.5) / lens_mm
    half_w = (SENSOR_W_EFF_MM * 0.5) / lens_mm
    return ((cx / depth) / half_w, (cy / depth) / half_h, depth)


if __name__ == "__main__":
    c1, ce = camera_pose_at(1), camera_pose_at(TOTAL_FRAMES)
    err = max(max(abs(a - b) for a, b in zip(c1[0], ce[0])), abs(c1[2] - ce[2]))
    assert err < 1e-9 and max(camera_pose_at(f)[0][1] for f in range(1, TOTAL_FRAMES + 1)) <= -0.20
    print(f"chip_contract.py PASSED ({TOTAL_FRAMES}f, loop_err={err:.1e})")
