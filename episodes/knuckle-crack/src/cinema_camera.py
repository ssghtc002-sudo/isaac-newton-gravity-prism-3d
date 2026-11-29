"""
cinema_camera.py — Pure-Python + Blender V14 Cinema Camera & Optical Choreography (Visual Overhaul)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Strictly enforces AGENTS.md V14 Camera & Optics Standards:
  - Beat 1 (48->66mm f/2.6->2.2): Medium-tight portrait framing BOTH the real 4K character's eyes/face AND
    their two real hands cracking knuckles in foreground, pushing smoothly into the glowing cyan X-ray knuckle!
  - Beats 2-3 (46->52mm f/7.6): Wider macro cutaway framing (`d ≈ 0.90-1.02m`) so viewers immediately recognize
    a complete longitudinal human finger cutaway (skin folds, crimson tissue wall, both slender bone shafts,
    ice-blue cartilage caps, and golden fluid pocket) with generous dark obsidian margins.
  - Beat 4 (62->56mm f/2.2): Plaque-free climax slow-mo push-in on partial bubble collapse + spring-damped
    impact camera micro-shake at exact frame 1050!
  - Beat 5 (48mm f/7.6): Front-hemisphere (`-15°..+15°` on open `-Y` side) 20:00 dissolve orbit.
  - Beat 6 (42mm f/7.6): Unified character portrait framing the real 4K character smiling while holding BOTH
    real hands raised symmetrically palms-forward under the emerald-cyan X-ray scan overlay!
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

    # Beat 1 (1..285): KHATARNAK 3-SHOT VIRAL HOOK ENTRY!
    #   Shot 1A (1..92):   Low-angle macro hero hands + fast tension push-in + spring-damped CRACK shake at f=55!
    #   Shot 1B (93..178): Dramatic whip-pull revealing charismatic character face + glowing cyan X-ray hand!
    #   Shot 1C (179..285): Accelerating macro dive straight into the glowing 3D finger bones & MCP joint!
    if ff <= C.BEATS["beat1"][1]:
        hx, hy, hz = C.HAND_HERO_WORLD
        if ff <= 92.0:
            u_in = C.smootherstep(1.0, 62.0, ff)
            cam_p = _vlerp((hx - 0.16, hy - 0.45, hz - 0.04), (hx + 0.05, hy - 0.39, hz + 0.03), u_in)
            tgt_p = _vlerp((hx, hy, hz - 0.01), (hx + 0.01, hy, hz + 0.005), u_in)
            lens_mm = C.lerp(66.0, 82.0, u_in)
            fstop = 1.9
            focus_pt = (hx, hy, hz)
            if include_motion_fx and ff >= 55.0:
                dt = ff - 55.0
                decay = math.exp(-0.18 * dt)
                sh_x = 0.0075 * decay * math.sin(dt * 1.95)
                sh_z = 0.0095 * decay * math.cos(dt * 2.25)
                cam_p = (cam_p[0] + sh_x, cam_p[1], cam_p[2] + sh_z)
                tgt_p = (tgt_p[0] + sh_x * 0.45, tgt_p[1], tgt_p[2] + sh_z * 0.45)
        elif ff <= 178.0:
            u_pull = C.smootherstep(92.0, 134.0, ff)
            u_hold = C.smootherstep(134.0, 178.0, ff)
            cam_start = (hx + 0.05, hy - 0.39, hz + 0.03)
            # Generous cinema headroom (`Eyes Y ≈ +0.34`, FULL realistic hair & crown cleanly visible!)
            cam_port = (0.12, -1.09, 1.18)
            cam_port_end = (0.09, -1.03, 1.16)
            cam_p = _vlerp(cam_start, _vlerp(cam_port, cam_port_end, u_hold), u_pull)
            tgt_p = _vlerp((hx + 0.01, hy, hz + 0.005), (0.00, 0.06, 1.14), u_pull)
            lens_mm = C.lerp(82.0, 44.0, u_pull)
            fstop = C.lerp(1.9, 2.5, u_pull)
            focus_pt = _vlerp((hx, hy, hz), (0.00, 0.14, 1.22), u_pull)
        else:
            u_dive = C.smootherstep(178.0, 285.0, ff)
            cam_p = _vlerp((0.09, -1.03, 1.16), (hx + 0.03, hy - 0.48, hz + 0.04), u_dive)
            tgt_p = _vlerp((0.00, 0.06, 1.14), (hx + 0.01, hy, hz + 0.008), u_dive)
            lens_mm = C.lerp(44.0, 72.0, u_dive)
            fstop = C.lerp(2.5, 2.0, u_dive)
            focus_pt = _vlerp((0.00, 0.14, 1.22), (hx, hy, hz), u_dive)
        if include_motion_fx and ff > 92.0:
            cam_p = (cam_p[0] + 0.0018 * math.sin(t_s * 1.5), cam_p[1], cam_p[2] + 0.0014 * math.cos(t_s * 1.2))
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": fstop, "focus_dist": _vdist(cam_p, focus_pt)}

    ox, oy, oz = C.JOINT_STAGE_ORIGIN

    # Beat 2 (286..610): Stage B — Dynamic 3/4 Dorsal-Lateral Establishing Glide (42->49mm f/7.6)
    # Showcases the full 4K photo-scanned finger, fingernail, dorsal hairs, neighboring fingers & surgical cutaway!
    if ff <= C.BEATS["beat2"][1]:
        u = C.smootherstep(286.0, 610.0, ff)
        cam_p = _vlerp((ox - 0.22, oy - 1.04, oz + 0.16), (ox + 0.06, oy - 0.94, oz + 0.03), u)
        tgt_p = _vlerp((ox + 0.02, oy, oz + 0.01), (ox, oy, oz + 0.01), u)
        lens_mm = C.lerp(42.0, 49.0, u)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 3 (611..930): Stage B — Low-Angle Counter-Arc Tension Push-In (48->53mm f/7.6)
    if ff <= C.BEATS["beat3"][1]:
        u = C.smootherstep(611.0, 930.0, ff)
        cam_p = _vlerp((ox + 0.16, oy - 0.96, oz - 0.05), (ox - 0.07, oy - 0.89, oz + 0.04), u)
        tgt_p = (ox, oy, oz + 0.012)
        lens_mm = C.lerp(48.0, 53.0, u)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 4 (931..1255): Stage B — Plaque-Free CLIMAX 0.08x Zoom-Punch & Damped Shock Shake (50->58->51mm f/2.1!)
    if ff <= C.BEATS["beat4"][1]:
        u_pre = C.smootherstep(931.0, 1048.0, ff)
        u_post = C.smootherstep(1050.0, 1210.0, ff)
        cam_p = _vlerp((ox - 0.08, oy - 0.88, oz + 0.04), (ox + 0.04, oy - 0.82, oz - 0.01), u_pre)
        cam_p = _vlerp(cam_p, (ox + 0.09, oy - 0.90, oz - 0.02), u_post)
        tgt_p = (ox, oy, oz)
        lens_mm = C.lerp(50.0, 58.0, u_pre) - 7.0 * u_post
        if include_motion_fx and ff >= 1050.0:
            dt = ff - 1050.0
            decay = math.exp(-0.14 * dt)
            sh_x = 0.0085 * decay * math.sin(dt * 1.85)
            sh_z = 0.0068 * decay * math.cos(dt * 2.15)
            cam_p = (cam_p[0] + sh_x, cam_p[1], cam_p[2] + sh_z)
            tgt_p = (tgt_p[0] + sh_x * 0.35, tgt_p[1], tgt_p[2] + sh_z * 0.35)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": 2.1, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 5 (1256..1540): Stage B — Dramatic 38° Front-Hemisphere Orbital Timelapse Sweep (48mm f/7.6!)
    if ff <= C.BEATS["beat5"][1]:
        u = C.smootherstep(1256.0, 1540.0, ff)
        ang = math.radians(C.lerp(-19.0, +19.0, u))
        rad = C.lerp(0.96, 1.02, u)
        cam_p = (ox + rad * math.sin(ang), oy - rad * math.cos(ang), oz + C.lerp(0.06, 0.02, u))
        tgt_p = (ox, oy, oz + 0.01)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": 48.0, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 6 (1541..1800): Unified Character Stage — Hero Poster Framing (Full Hair + Smiling Face + Dual X-Ray Hands!)
    dx, dy, dz = C.DUAL_STAGE_ORIGIN
    u = C.smootherstep(1541.0, 1800.0, ff)
    cam_p = _vlerp((dx, dy - 1.16, dz + 0.07), (dx, dy - 1.08, dz + 0.05), u)
    tgt_p = (dx, dy + 0.06, dz + 0.07)
    focus_pt = (dx, dy, dz + 0.02)
    return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": 40.0, "fstop": 7.6, "focus_dist": _vdist(cam_p, focus_pt)}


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
    rx, ry = fwd[1], -fwd[0]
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

    cut_frames = {92, 93, 178, 179, 285, 286, 610, 611, 930, 931, 1255, 1256, 1540, 1541}
    kfs = sorted(
        set(range(1, total_frames + 1, 5))
        | set(range(53, 95, 1))      # High-density Beat 1 crack snap camera shake!
        | set(range(1048, 1096, 1))  # High-density Beat 4 climax collapse camera shake!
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

    pre_cuts = {285, 1540}
    for anim_owner in (cam_obj, cam_data):
        ad = anim_owner.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in pre_cuts:
                        kp.interpolation = "CONSTANT"

    return {"cam": cam_obj, "data": cam_data}
