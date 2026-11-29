"""
cinema_camera.py — Pure-Python + Blender V14 Multi-Angle Cinema Camera Choreography
for Episode #7: "How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames).

Dynamic 9-Shot Pattern-Interrupt Structure (1.8–3.0s rhythm, strict 180° left-to-right flow):
  - Beat 1A (`1..95`):     78mm f/1.9 Frame-1 Macro Hook (glossy crimson-ivory pill pinched in foreground + aching brow behind!)
  - Beat 1B (`96..185`):   46mm f/2.4 Warm 3/4 Swallow Reveal (full feathered hair headroom + glass sip + throat X-ray!)
  - Beat 1C (`186..276`):  46->74mm f/2.0 Accelerating X-Ray Throat Dive tracking descending glowing capsule!
  - Beat 2A (`277..410`):  38->46mm f/7.6 Sweeping Gut Dissolve Burst!
  - Beat 2B (`411..588`):  30mm f/7.6 Wide Arterial Highway Ride with RBCs whipping past foreground parallax!
  - Beat 3 (`589..900`):   44->56mm f/7.6 Dynamic Low-Angle Counter-Arc into roaring ruby COX-2 & crackling pain nerve!
  - Beat 4 (`901..1248`):  52->84->58mm f/1.9 PLAQUE-FREE 0.08x Climax Lock-Snap + spring-damped shockwave shake at f=1068!
  - Beat 5 (`1249..1536`): 48mm f/7.6 Sweeping 36° Orbital Crane up the calming sapphire nerve highway!
  - Beat 6 (`1537..1800`): 42mm f/7.6 Warm Golden-Hour Relieved Hero Portrait with full hair headroom!
"""
from __future__ import annotations

import math
from typing import Any

import painkiller_contract as C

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
    ff = float(C.clamp(f, 1.0, float(C.TOTAL_FRAMES)))
    t_s = (ff - 1.0) / float(C.FPS)

    # ── Beat 1 (1..276): Stage A — 3-Shot Viral Hook Entry ──
    if ff <= C.BEATS["beat1"][1]:
        px, py, pz = C.PILL_HOLD_WORLD
        if ff <= 95.0:
            # Shot 1A: Creamy 78mm f/1.9 macro framing crimson-ivory pill pinched in fingers + wincing brow softly behind!
            u = C.smootherstep(1.0, 95.0, ff)
            cam_p = _vlerp((px - 0.10, py - 0.52, pz + 0.04), (px - 0.04, py - 0.46, pz + 0.06), u)
            tgt_p = _vlerp((px + 0.035, py + 0.04, pz + 0.03), (px + 0.045, py + 0.06, pz + 0.05), u)
            lens_mm = C.lerp(74.0, 80.0, u)
            fstop = 1.9
            focus_pt = C.pill_world_pos_at(ff)
        elif ff <= 185.0:
            # Shot 1B: Smooth pull-back into warm golden-hour 3/4 portrait showing full hair headroom + water sip!
            u_pull = C.smootherstep(95.0, 132.0, ff)
            u_hold = C.smootherstep(132.0, 185.0, ff)
            c0 = (px - 0.04, py - 0.46, pz + 0.06)
            c_port = _vlerp((0.12, -1.04, 1.24), (0.08, -0.98, 1.22), u_hold)
            cam_p = _vlerp(c0, c_port, u_pull)
            tgt_p = _vlerp((px + 0.045, py + 0.06, pz + 0.05), (0.00, 0.16, 1.18), u_pull)
            lens_mm = C.lerp(80.0, 46.0, u_pull)
            fstop = C.lerp(1.9, 2.4, u_pull)
            focus_pt = _vlerp(C.pill_world_pos_at(95.0), C.ACTOR_EYES_WORLD, u_pull)
        else:
            # Shot 1C: Accelerating kinetic dive straight into the hollow cyan X-ray throat!
            u_dive = C.smootherstep(185.0, 276.0, ff)
            cam_p = _vlerp((0.08, -0.98, 1.22), (0.02, -0.34, 1.11), u_dive)
            tgt_p = _vlerp((0.00, 0.16, 1.18), C.pill_world_pos_at(ff), u_dive)
            lens_mm = C.lerp(46.0, 74.0, u_dive)
            fstop = C.lerp(2.4, 2.0, u_dive)
            focus_pt = C.pill_world_pos_at(ff)
        if include_motion_fx:
            cam_p = (cam_p[0] + 0.0016 * math.sin(t_s * 1.4), cam_p[1], cam_p[2] + 0.0012 * math.cos(t_s * 1.2))
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": fstop, "focus_dist": _vdist(cam_p, focus_pt)}

    # ── Beat 2 (277..588): Stage B — Gut Dissolve Burst -> Arterial Highway Ride ──
    if ff <= C.BEATS["beat2"][1]:
        ox, oy, oz = C.ARTERY_STAGE_ORIGIN
        if ff <= 410.0:
            # Shot 2A: Sweeping lateral reveal of capsule splitting open into sparkling golden clouds (`38->46mm f/7.6`)
            u = C.smootherstep(277.0, 410.0, ff)
            cam_p = _vlerp((ox - 0.96, oy - 0.20, oz + 0.08), (ox - 0.72, oy - 0.12, oz + 0.04), u)
            tgt_p = _vlerp((ox - 0.42, oy + 0.02, oz + 0.02), (ox - 0.10, oy + 0.04, oz + 0.02), u)
            lens_mm = C.lerp(38.0, 46.0, u)
        else:
            # Shot 2B: High-energy forward arterial tunnel ride (`30mm` wide, `f/7.6`, RBCs whipping past foreground!)
            u = C.smootherstep(410.0, 588.0, ff)
            x_c = C.lerp(ox - 1.18, ox + 0.18, u)
            u_ar = C.clamp((x_c - (ox - 0.5 * C.ARTERY_LENGTH)) / C.ARTERY_LENGTH, 0.0, 1.0)
            cy = oy + 0.14 * math.sin(u_ar * math.pi * 1.65)
            cz = oz + 0.08 * math.cos(u_ar * math.pi * 1.45)
            cam_p = (x_c, cy - 0.04 * math.sin(u * math.pi), cz + 0.02)
            x_t = x_c + 0.65
            u_t = C.clamp((x_t - (ox - 0.5 * C.ARTERY_LENGTH)) / C.ARTERY_LENGTH, 0.0, 1.0)
            tgt_p = (x_t, oy + 0.14 * math.sin(u_t * math.pi * 1.65), oz + 0.08 * math.cos(u_t * math.pi * 1.45))
            lens_mm = 30.0
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}

    # ── Stage C (Beats 3, 4, 5): Molecular COX-2 & Nociceptor Nerve Arena ──
    mx, my, mz = C.MOLECULAR_STAGE_ORIGIN
    cx, cy, cz = C.COX2_HERO_POS

    # Beat 3 (589..900): Dynamic Low-Angle Counter-Arc into roaring ruby COX-2 & crackling pain nerve (`44->54mm f/7.6`)
    if ff <= C.BEATS["beat3"][1]:
        u = C.smootherstep(589.0, 900.0, ff)
        cam_p = _vlerp((mx + 0.24, my - 1.06, mz - 0.06), (mx - 0.12, my - 0.94, mz + 0.06), u)
        tgt_p = _vlerp((cx, cy, cz + 0.07), (cx, cy, cz + 0.06), u)
        lens_mm = C.lerp(44.0, 54.0, u)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 4 (901..1248): PLAQUE-FREE CLIMAX 0.08x Zoom-Punch & Damped Lock-Slam Shake (`52->82->58mm f/1.9`)!
    if ff <= C.BEATS["beat4"][1]:
        u_pre = C.smootherstep(901.0, 1066.0, ff)
        u_post = C.smootherstep(1068.0, 1215.0, ff)
        cam_p = _vlerp((mx - 0.16, my - 0.92, mz + 0.05), (mx - 0.02, my - 0.78, mz + 0.01), u_pre)
        cam_p = _vlerp(cam_p, (mx + 0.10, my - 0.90, mz + 0.03), u_post)
        tgt_p = (cx - 0.02, cy, cz + 0.01)
        lens_mm = C.lerp(52.0, 82.0, u_pre) - 24.0 * u_post
        if include_motion_fx and ff >= 1068.0:
            dt = ff - 1068.0
            decay = math.exp(-0.15 * dt)
            sh_x = 0.0095 * decay * math.sin(dt * 1.90)
            sh_z = 0.0075 * decay * math.cos(dt * 2.20)
            cam_p = (cam_p[0] + sh_x, cam_p[1], cam_p[2] + sh_z)
            tgt_p = (tgt_p[0] + sh_x * 0.35, tgt_p[1], tgt_p[2] + sh_z * 0.35)
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": lens_mm, "fstop": 1.9, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 5 (1249..1536): Dramatic 36° Orbital Crane up calming sapphire nerve highway (`48mm f/7.6`)!
    if ff <= C.BEATS["beat5"][1]:
        u = C.smootherstep(1249.0, 1536.0, ff)
        ang = math.radians(C.lerp(-18.0, +18.0, u))
        rad = C.lerp(0.96, 1.04, u)
        cam_p = (mx + rad * math.sin(ang), my - rad * math.cos(ang), mz + C.lerp(0.05, 0.16, u))
        tgt_p = (cx, cy, C.lerp(cz + 0.06, C.NERVE_AXON_Z - 0.04, u))
        return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": 48.0, "fstop": 7.6, "focus_dist": _vdist(cam_p, tgt_p)}

    # Beat 6 (1537..1800): Stage A — Warm Golden-Hour Relieved Hero Portrait (`42mm f/7.6`, full hair headroom!)
    u6 = C.smootherstep(1537.0, 1800.0, ff)
    cam_p = _vlerp((0.04, -1.14, 1.24), (-0.02, -1.06, 1.22), u6)
    tgt_p = (0.00, 0.18, 1.18)
    focus_pt = C.ACTOR_EYES_WORLD
    return {"cam_pos": cam_p, "tgt_pos": tgt_p, "lens_mm": 42.0, "fstop": 7.6, "focus_dist": _vdist(cam_p, focus_pt)}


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

    cut_frames = {95, 96, 185, 186, 276, 277, 410, 411, 588, 589, 900, 901, 1248, 1249, 1536, 1537}
    kfs = sorted(
        set(range(1, total_frames + 1, 5))
        | set(range(1065, 1112, 1))  # Dense climax lock-slam spring-damped shake window!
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

    pre_cuts = {276, 410, 588, 1536}
    for anim_owner in (cam_obj, cam_data):
        ad = anim_owner.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in pre_cuts:
                        kp.interpolation = "CONSTANT"

    return {"cam": cam_obj, "data": cam_data}
