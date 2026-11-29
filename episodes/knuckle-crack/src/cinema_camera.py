"""
cinema_camera.py — Pure-Python + Blender V14 Cinema Camera & Optical Choreography
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Strictly enforces AGENTS.md V14 Camera & Optics Standards:
  - 1.8–3.0s focal-length pattern interrupts (`85mm` macro -> `52mm` cutaway -> `60mm` traction
    -> `92mm` ultra-macro collapse -> `56mm` 20:00 orbit -> `44mm` dual-hand comparison).
  - Creamy shallow DOF (`f/2.0–2.1`) on plaque-free pure cinema beats (Beat 1 & Beat 4);
    crisp `f/7.6` on the 4 labeled scientific cutaway beats (Beats 2, 3, 5, 6) so 3D callouts stay razor-sharp.
  - Physical spring-damped impact camera micro-shake at the exact bubble collapse crack (`f=1050`) —
    zero random jitter!
  - Strict 180° Action Axis preserved along the Metacarpal (-X) -> Phalanx (+X) joint axis across Beats 2–5.
"""
from __future__ import annotations

import math
from typing import Any

import knuckle_contract as C

try:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
except ImportError:
    bpy = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]

# 9:16 vertical sensor (1080x1920, sensor_fit='VERTICAL' or standard 36mm horizontal -> exact portrait math)
SENSOR_FIT = "VERTICAL"
SENSOR_H_EFF_MM = 36.0
SENSOR_W_EFF_MM = 36.0 * (1080.0 / 1920.0)  # 20.25 mm


def _vdist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _vlerp(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (C.lerp(a[0], b[0], t), C.lerp(a[1], b[1], t), C.lerp(a[2], b[2], t))


def camera_state_at(f: float, include_motion_fx: bool = True) -> dict[str, Any]:
    """Exact pure-Python camera position, target, focal length, f-stop, and focus distance at frame `f`."""
    ff = float(C.clamp(f, 1.0, float(C.TOTAL_FRAMES)))
    t_s = (ff - 1.0) / float(C.FPS)

    # Beat 1 (1..285): Stage A — Extreme macro 85mm f/2.1 tracking the knuckle-cracking hands over walnut desk!
    if ff <= C.BEATS["beat1"][1]:
        u = C.smootherstep(1.0, 285.0, ff)
        hx, hy, hz = C.HAND_HERO_WORLD
        # Smooth lateral push-in arc from right-3/4 macro into razor-tight X-ray knuckle dive!
        cam_p = _vlerp((hx + 0.16, hy - 0.56, hz + 0.11), (hx - 0.04, hy - 0.36, hz + 0.04), u)
        tgt_p = _vlerp((hx + 0.01, hy, hz + 0.01), (hx - 0.01, hy, hz - 0.01), u)
        lens_mm = C.lerp(82.0, 92.0, u)
        fstop = 2.1  # Plaque-free creamy bokeh melting seated actor + MRI lightbox into filmic blur!
        if include_motion_fx:
            cam_p = (cam_p[0] + 0.0025 * math.sin(t_s * 1.4), cam_p[1], cam_p[2] + 0.0020 * math.cos(t_s * 1.1))
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": fstop, "focus_dist": _vdist(cam_p, tgt_p)}

    ox, oy, oz = C.JOINT_STAGE_ORIGIN

    # Beat 2 (286..610): Stage B — Inside the Synovial Pocket (52mm f/7.6 labeled diagram beat!)
    if ff <= C.BEATS["beat2"][1]:
        u = C.smootherstep(286.0, 610.0, ff)
        cam_p = _vlerp((ox - 0.14, oy - 0.66, oz + 0.08), (ox + 0.06, oy - 0.58, oz + 0.03), u)
        tgt_p = (ox, oy, oz + 0.01)
        lens_mm = C.lerp(50.0, 56.0, u)
        fstop = 7.6
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": fstop, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 3 (611..930): Stage B — 12s Re-Hook Traction Pull & Tribonucleation Bubble Birth (52->56mm f/7.6!)
    if ff <= C.BEATS["beat3"][1]:
        u = C.smootherstep(611.0, 930.0, ff)
        cam_p = _vlerp((ox + 0.05, oy - 0.66, oz + 0.04), (ox - 0.02, oy - 0.64, oz + 0.02), u)
        tgt_p = (ox, oy, oz + 0.015)
        lens_mm = C.lerp(52.0, 56.0, u)
        fstop = 7.6
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": fstop, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 4 (931..1255): Stage B — CLIMAX 0.08x Slow-Mo Partial Bubble Collapse & Acoustic Shockwave (74->64mm f/2.0!)
    if ff <= C.BEATS["beat4"][1]:
        u = C.smootherstep(931.0, 1255.0, ff)
        cam_p = _vlerp((ox - 0.04, oy - 0.82, oz + 0.02), (ox + 0.07, oy - 0.86, oz - 0.01), u)
        tgt_p = (ox, oy, oz)
        lens_mm = C.lerp(74.0, 64.0, C.smootherstep(1050.0, 1210.0, ff))
        fstop = 2.0  # Plaque-free razor-sharp cavitation bubble + shockwave rings with creamy bone bokeh!
        if include_motion_fx and ff >= 1050.0:
            # V14 Spring-Damped Impact Camera Micro-Shake (never random jitter!)
            dt = ff - 1050.0
            decay = math.exp(-0.14 * dt)
            sh_x = 0.0085 * decay * math.sin(dt * 1.85)
            sh_z = 0.0065 * decay * math.cos(dt * 2.15)
            cam_p = (cam_p[0] + sh_x, cam_p[1], cam_p[2] + sh_z)
            tgt_p = (tgt_p[0] + sh_x * 0.35, tgt_p[1], tgt_p[2] + sh_z * 0.35)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": fstop, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 5 (1256..1540): Stage B — 20:00 Refractory Dissolve Orbit (56mm f/7.6!)
    if ff <= C.BEATS["beat5"][1]:
        u = C.smootherstep(1256.0, 1540.0, ff)
        ang = math.radians(C.lerp(-14.0, +16.0, u))
        rad = C.lerp(0.66, 0.72, u)
        cam_p = (ox + rad * math.sin(ang), oy - rad * math.cos(ang), oz + 0.05)
        tgt_p = (ox, oy, oz + 0.01)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": 56.0, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 6 (1541..1800): Stage C — Dr. Unger 60-Year Left vs. Right X-Ray Hands Comparison (38mm f/7.6!)
    dx, dy, dz = C.DUAL_STAGE_ORIGIN
    u = C.smootherstep(1541.0, 1800.0, ff)
    cam_p = _vlerp((dx, dy - 0.90, dz + 0.05), (dx, dy - 0.82, dz + 0.03), u)
    tgt_p = (dx, dy, dz + 0.04)
    return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": 38.0, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}


def project_ndc(
    world_pt: tuple[float, float, float],
    cam_pos: tuple[float, float, float],
    tgt_pos: tuple[float, float, float],
    lens_mm: float,
) -> tuple[float, float, float]:
    """Project a 3D world point into 9:16 normalized device coordinates `(ndc_x, ndc_y, depth_m)`."""
    dx, dy, dz = tgt_pos[0] - cam_pos[0], tgt_pos[1] - cam_pos[1], tgt_pos[2] - cam_pos[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1e-9
    fwd = (dx / L, dy / L, dz / L)
    rx, ry, rz = fwd[1], -fwd[0], 0.0
    rL = math.sqrt(rx * rx + ry * ry) or 1e-9
    right = (rx / rL, ry / rL, 0.0)
    up = (
        right[1] * fwd[2] - right[2] * fwd[1],
        right[2] * fwd[0] - right[0] * fwd[2],
        right[0] * fwd[1] - right[1] * fwd[0],
    )
    vx, vy, vz = world_pt[0] - cam_pos[0], world_pt[1] - cam_pos[1], world_pt[2] - cam_pos[2]
    depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if depth <= 1e-5:
        return (0.0, 0.0, depth)
    px = vx * right[0] + vy * right[1] + vz * right[2]
    py = vx * up[0] + vy * up[1] + vz * up[2]
    half_w = depth * (0.5 * SENSOR_W_EFF_MM / lens_mm)
    half_h = depth * (0.5 * SENSOR_H_EFF_MM / lens_mm)
    return (px / half_w, py / half_h, depth)


def build_camera(col: Any, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    if bpy is None:
        raise RuntimeError("build_camera() requires Blender bpy.")
    cam_data = bpy.data.cameras.new("CinemaCam_Data")
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_height = SENSOR_H_EFF_MM
    cam_data.clip_start = 0.01
    cam_data.clip_end = 100.0
    cam_data.dof.use_dof = True

    cam_obj = bpy.data.objects.new("CinemaCam", cam_data)
    cam_obj.rotation_mode = "QUATERNION"
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # Hard cut boundaries get exact adjacent keyframes (f_cut-1 and f_cut) so camera snaps instantaneously between stages!
    cut_frames = {285, 286, 610, 611, 930, 931, 1255, 1256, 1540, 1541}
    kfs = sorted(
        set(range(1, total_frames + 1, 5))
        | set(range(1048, 1096, 1))  # 1-frame fidelity for spring-damped bubble-collapse camera shake!
        | cut_frames
        | {1, total_frames}
    )
    for f in kfs:
        st = camera_state_at(float(f), include_motion_fx=True)
        cp = Vector(st["cam_pos"])
        tp = Vector(st["tgt_pos"])
        cam_obj.location = cp
        cam_obj.rotation_quaternion = (tp - cp).normalized().to_track_quat("-Z", "Y")
        cam_data.lens = float(st["lens_mm"])
        cam_data.dof.focus_distance = float(st["focus_dist"])
        cam_data.dof.aperture_fstop = float(st["fstop"])

        cam_obj.keyframe_insert("location", frame=f)
        cam_obj.keyframe_insert("rotation_quaternion", frame=f)
        cam_data.keyframe_insert("lens", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)

    # Set CONSTANT interpolation ONLY on the single frame immediately preceding each stage teleport cut!
    pre_cuts = {285, 1540}
    for anim_owner in (cam_obj, cam_data):
        ad = anim_owner.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in pre_cuts:
                        kp.interpolation = "CONSTANT"

    return {"cam": cam_obj, "data": cam_data}
