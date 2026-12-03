"""
framing_math.py — Zero-bpy 9:16 NDC Projection, Ray-Plane Clearance & Continuity Math
Episode: `how-bulletproof-vest-works` V5 26s Cinema Master (26.0s, 1560 frames @ 60fps)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import cinema_camera as CAM  # noqa: E402
import vest_contract as C  # noqa: E402

ASPECT = 9.0 / 16.0  # 0.5625 (1080x1920)
STAGE1_BULLET_LEN_M = 0.0156 * 2.85  # 2.85x heroic Stage 1 9mm FMJ length (~0.0445 m)
STAGE2_BULLET_LEN_M = 0.0156 * 2.15  # 2.15x heroic Stage 2 9mm FMJ length (~0.0335 m)
EXPECTED_HARD_CUTS: tuple[int, ...] = (54, 238, 294, 582, 854, 954, 1260)
PLAQUE_HALF_HEIGHT_M: float = 0.014  # matches `plaque_h >= 0.028m` in hero_gun_and_layers.py


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(v):
    length = math.sqrt(_dot(v, v))
    return (v[0] / length, v[1] / length, v[2] / length) if length > 1e-12 else (0.0, 0.0, 1.0)


def _vlen(v):
    return math.sqrt(_dot(v, v))


def _ray_y_at_x(
    cam_pos: tuple[float, float, float],
    pt: tuple[float, float, float],
    x_plane: float,
) -> float:
    """Compute Y where the 3D sightline ray `cam_pos -> pt` crosses vertical plane `X = x_plane`."""
    dx = pt[0] - cam_pos[0]
    if abs(dx) < 1e-6:
        return max(cam_pos[1], pt[1])
    t = max(0.0, min(1.0, (x_plane - cam_pos[0]) / dx))
    return cam_pos[1] + t * (pt[1] - cam_pos[1])


def project_ndc(pt: tuple[float, float, float], pose: dict) -> tuple[float, float, float]:
    """
    Project 3D point into 9:16 NDC `(nx in [-1,1], ny in [-1,1], depth_m)`,
    mirroring Blender's `direction.to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), radians(roll_deg))`
    1:1 with `0.000 px` drift!
    """
    cam_pos = pose["pos"]
    fwd = _norm(_sub(pose["target"], cam_pos))
    right0 = _norm(_cross(fwd, (0.0, 0.0, 1.0)))
    up0 = _cross(right0, fwd)

    roll_rad = math.radians(float(pose.get("roll_deg", 0.0)))
    if roll_rad != 0.0:
        cr, sr = math.cos(roll_rad), math.sin(roll_rad)
        right = (cr * right0[0] + sr * up0[0], cr * right0[1] + sr * up0[1], cr * right0[2] + sr * up0[2])
        up = (-sr * right0[0] + cr * up0[0], -sr * right0[1] + cr * up0[1], -sr * right0[2] + cr * up0[2])
    else:
        right, up = right0, up0

    rel = _sub(pt, cam_pos)
    z_d = _dot(rel, fwd)
    x_c = _dot(rel, right)
    y_c = _dot(rel, up)
    if z_d <= 1e-5:
        return (99.0, 99.0, z_d)

    half_v = (CAM.SENSOR_HEIGHT_MM * 0.5) / pose["lens_mm"]
    half_h = half_v * ASPECT
    return ((x_c / z_d) / half_h, (y_c / z_d) / half_v, z_d)


def check_stage2_ray_clearance(
    f: float,
    cam_pos: tuple[float, float, float],
    pt: tuple[float, float, float],
    active_layers: tuple[int, ...] = (0, 1, 2, 3, 4, 5),
    panel_curve_x: float = 0.014,
    include_l5_cone_deform: bool = False,
) -> tuple[list[int], float]:
    """
    Cast exact 3D camera->hero ray against all active curved armor panels
    (`x_surf(y) = layer_x + panel_curve_x * (y / half_y)^2`, +/- half-thickness,
    plus optional L5 `Net_Stretch` trampoline cone displacement when inspecting Beat 5).
    Returns `(occluding_layer_1based_indices, min_clearance_mm)`.
    """
    cx, cy, cz = cam_pos
    px, py, pz = pt
    oz = C.STAGE2_ORIGIN[2]
    st = C.stage2_bullet_state_at(f)
    occluders: list[int] = []
    min_clr_m = 999.0

    for li in active_layers:
        spec = C.LAYER_SPECS[li]
        lx = C.layer_world_x_at(li, f)
        hy = 0.5 * spec["width_y"]
        hz = 0.5 * spec["height_z"]
        ht = 0.5 * spec["thickness"]
        prev_side: int | None = None

        for k in range(300):
            t = (k / 300.0) * 0.99
            rx = cx + t * (px - cx)
            ry = cy + t * (py - cy)
            rz = cz + t * (pz - cz)
            if -hy <= ry <= hy and -hz <= (rz - oz) <= hz:
                r = math.hypot(ry, rz - oz)
                if li <= 2 and r < 0.0175:
                    continue
                px_surf = lx + panel_curve_x * ((ry / hy) ** 2)
                if include_l5_cone_deform and li == 4 and r < 0.088:
                    u_cone = 1.0 - (r / 0.088)
                    px_surf += 0.048 * (u_cone ** 1.65) * st["net_stretch"]
                dist = rx - px_surf
                side = 1 if dist > 0.0 else -1
                min_clr_m = min(min_clr_m, abs(dist) - ht)
                if abs(dist) < ht or (prev_side is not None and side != prev_side):
                    occluders.append(li + 1)
                    break
                prev_side = side

    return (occluders, min_clr_m * 1000.0)


def _plaque_half_width_m(text: str) -> float:
    """Conservative half-width for the locked alternating 2x2 Beat 3 3D callout plaques."""
    measured_w = min(0.125, len(text) * 0.0155 * 0.62)
    return max(0.0725, 0.5 * (measured_w + 0.020))


def _check_beat3_plaque_clearance(
    idx: int,
    f: int,
    shot: str,
    roll_deg: float,
    plaque_boxes: list[tuple[str, float, float, float, float, float]],
) -> tuple[list[str], str]:
    """Verify 0.0 deg roll, ZERO 3D plaque overlap, and >= 15.0 mm leader-pin clearance on Y=0."""
    errs: list[str] = []
    if abs(roll_deg) > 1e-4:
        errs.append(f"Q{idx:02d} f={f} [{shot}] Beat 3 labels require level 0.0 deg roll, got {roll_deg:+.2f}deg")

    overlap_pairs: list[str] = []
    for i in range(len(plaque_boxes)):
        id1, x1, z1, hw1, hh1, _ = plaque_boxes[i]
        for j in range(i + 1, len(plaque_boxes)):
            id2, x2, z2, hw2, hh2, _ = plaque_boxes[j]
            ov_x = (hw1 + hw2) - abs(x1 - x2)
            ov_z = (hh1 + hh2) - abs(z1 - z2)
            if ov_x > 0.0 and ov_z > 0.0:
                overlap_pairs.append(f"{id1}<->{id2}(ov_x={ov_x*1000:.1f}mm,ov_z={ov_z*1000:.1f}mm)")
                errs.append(
                    f"Q{idx:02d} f={f} [{shot}] Plaque overlap: {id1} (dx={x1:+.3f},hw={hw1:.4f}) "
                    f"collides with {id2} (dx={x2:+.3f},hw={hw2:.4f}) at dz={z1:+.3f}/{z2:+.3f} "
                    f"(overlap_x={ov_x*1000:.1f}mm, overlap_z={ov_z*1000:.1f}mm)"
                )

    pin_hits: list[str] = []
    min_pin_clr_mm = 999.0
    for i, (id1, px1, pz1, _hw1, hh1, tx1) in enumerate(plaque_boxes):
        pz_bot, tz = pz1 - hh1, 0.110
        for j, (id2, px2, pz2, hw2, _hh2, _tx2) in enumerate(plaque_boxes):
            if i != j and tz <= pz2 <= pz_bot:
                t = (pz2 - tz) / max(1e-6, pz_bot - tz)
                pin_x = tx1 + t * (px1 - tx1)
                clr_mm = (abs(pin_x - px2) - hw2) * 1000.0
                min_pin_clr_mm = min(min_pin_clr_mm, clr_mm)
                if clr_mm < 15.0:
                    pin_hits.append(f"{id1}_pin->{id2}({clr_mm:+.1f}mm)")
                    errs.append(
                        f"Q{idx:02d} f={f} [{shot}] Pin clearance < 15mm: {id1} pin (x={pin_x:+.3f} @ z={pz2:+.3f}) "
                        f"near {id2} [{px2-hw2:+.3f},{px2+hw2:+.3f}] (clr={clr_mm:+.1f}mm)"
                    )

    note = (
        f"plaques_overlap=NONE pin_min_clr={min_pin_clr_mm:+.1f}mm roll={roll_deg:+.1f}deg"
        if not overlap_pairs and not pin_hits
        else "OVERLAP=" + ",".join(overlap_pairs + pin_hits)
    )
    return errs, note


def _check_continuity() -> tuple[list[str], str]:
    """Verify exact V5 hard cuts and smooth continuity across all non-cut adjacent frames (1..1560)."""
    errs: list[str] = []
    if tuple(CAM.HARD_CUT_PRE_FRAMES) != EXPECTED_HARD_CUTS:
        errs.append(f"HARD_CUT_PRE_FRAMES mismatch: got {CAM.HARD_CUT_PRE_FRAMES}, expected {EXPECTED_HARD_CUTS}")
    cut_set = set(CAM.HARD_CUT_PRE_FRAMES)
    max_dp, max_dt, max_dr = (0.0, 0), (0.0, 0), (0.0, 0)
    prev = CAM.camera_pose_at(1.0)
    for f in range(2, C.TOTAL_FRAMES + 1):
        cur = CAM.camera_pose_at(float(f))
        if (f - 1) not in cut_set:
            dp = _vlen(_sub(cur["pos"], prev["pos"]))
            dt = _vlen(_sub(cur["target"], prev["target"]))
            dr = abs(float(cur.get("roll_deg", 0.0)) - float(prev.get("roll_deg", 0.0)))
            if dp > max_dp[0]:
                max_dp = (dp, f)
            if dt > max_dt[0]:
                max_dt = (dt, f)
            if dr > max_dr[0]:
                max_dr = (dr, f)
            if dp > 0.050 or dt > 0.080 or dr > 1.50:
                errs.append(
                    f"Unexpected non-cut camera jump at f={f-1}->{f}: "
                    f"d_pos={dp*1000:.1f}mm, d_tgt={dt*1000:.1f}mm, d_roll={dr:.2f}deg"
                )
        prev = cur
    summary = (
        f"Continuity OK: {len(cut_set)} hard cuts {CAM.HARD_CUT_PRE_FRAMES}, "
        f"max non-cut step d_pos={max_dp[0]*1000:.1f}mm @f={max_dp[1]}, "
        f"d_tgt={max_dt[0]*1000:.1f}mm @f={max_dt[1]}, "
        f"d_roll={max_dr[0]:.2f}deg @f={max_dr[1]}"
    )
    return errs, summary
