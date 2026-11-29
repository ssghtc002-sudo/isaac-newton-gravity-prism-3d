"""
knuckle_fx.py — V14 Delicate Optical Ballistic & Clinical FX for Episode #6
"What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Strictly obeys AGENTS.md V14 clean visual cues (ZERO bulky opaque tubes or visual clutter!):
  1. Beat 3 Traction & Negative-Pressure Cue: Two crisp minimal glowing cyan directional arrows
     pulling outward along the metacarpal/phalanx axis (`f=635..915`).
  2. Beat 4 Climax Acoustic Shockwave (`f=1050`): 5 delicate translucent cyan toroidal acoustic
     vortex/shockwave rings radiating radially from the violent partial bubble collapse!
  3. Beat 5 20-Minute Refractory Countdown Ring (`f=1265..1535`): Clean holographic circular cyan
     progress arc smoothly sweeping closed as the residual gas bubble redissolves!
  4. Beat 6 Zero-Arthritis Health Halo Rings (`f=1560..1795`): Soft emerald-cyan scanning rings
     sweeping cleanly across both Left (60-yr) and Right (control) X-ray hands.
"""
from __future__ import annotations

import math
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import knuckle_contract as C
import knuckle_materials as M


def _make_fx_obj(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    col.objects.link(obj)
    return obj


def _key_vis(obj: bpy.types.Object, w0: int, w1: int, total_frames: int) -> None:
    frames = sorted({f for f in (1, w0 - 1, w0, w1, w1 + 1, total_frames) if 1 <= f <= total_frames})
    for f in frames:
        hide = not (w0 <= f <= w1)
        obj.hide_render = hide
        obj.hide_viewport = hide
        obj.keyframe_insert("hide_render", frame=f)
        obj.keyframe_insert("hide_viewport", frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in C.iter_action_fcurves(ad.action):
            if fc.data_path.startswith("hide_"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _create_torus_bmesh(major_r: float, minor_r: float, maj_segs: int = 44, min_segs: int = 12) -> bmesh.types.BMesh:
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(maj_segs):
        theta = (2.0 * math.pi * i) / maj_segs
        ct, st = math.cos(theta), math.sin(theta)
        ring: list[bmesh.types.BMVert] = []
        for j in range(min_segs):
            phi = (2.0 * math.pi * j) / min_segs
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            # Torus lying in X-Z plane facing camera (-Y) so acoustic shockwaves expand visibly across screen!
            ring.append(bm.verts.new((r * ct, minor_r * sp, r * st)))
        rings.append(ring)
    for i in range(maj_segs):
        i2 = (i + 1) % maj_segs
        for j in range(min_segs):
            j2 = (j + 1) % min_segs
            bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    return bm


def _build_traction_arrows(col: bpy.types.Collection, total_frames: int) -> None:
    """Two ultra-clean minimal glowing cyan arrows showing opposing traction pull in Beat 3."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_arr, val_s = M.make_additive_glow_mat("Mat_FX_TractionArrow", (0.20, 0.90, 1.00), strength=1.80)

    for sign, tag in ((-1.0, "Left"), (+1.0, "Right")):
        bm = bmesh.new()
        # Open-ended sleek shaft + crisp tapered arrowhead cone pointing along sign * +X
        bmesh.ops.create_cone(
            bm, cap_ends=False, segments=12, radius1=0.0045, radius2=0.0045, depth=0.075,
            matrix=Matrix.Translation((0.0, 0.0, 0.0375)),
        )
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=14, radius1=0.015, radius2=0.0005, depth=0.032,
            matrix=Matrix.Translation((0.0, 0.0, 0.088)),
        )
        arr = _make_fx_obj(f"FX_TractionArrow_{tag}", bm, mat_arr, col)
        arr.rotation_euler = Euler((0.0, math.radians(90.0 * sign), 0.0), "XYZ")
        _key_vis(arr, 632, 918, total_frames)

        for f in sorted(set(range(632, 920, 4)) | {635, 825, 915}):
            ff = float(f)
            u = C.smootherstep(635.0, 885.0, ff)
            pulse = 0.006 * math.sin((ff - 635.0) * 0.22)
            ax = ox + sign * (0.145 + 0.065 * u + pulse)
            arr.location = Vector((ax, oy - 0.015, oz + 0.135))
            sc = C.smootherstep(632.0, 656.0, ff) * (1.0 - C.smoothstep(895.0, 918.0, ff))
            arr.scale = Vector((sc, sc, sc))
            arr.keyframe_insert("location", frame=f)
            arr.keyframe_insert("scale", frame=f)
    _ = val_s


def _build_acoustic_shockwave_rings(col: bpy.types.Collection, total_frames: int) -> None:
    """5 delicate translucent cyan toroidal acoustic shockwave rings bursting from partial bubble collapse (f=1050)."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    for idx in range(5):
        mat_r, val_s = M.make_additive_glow_mat(f"Mat_FX_ShockRing_{idx}", (0.24, 0.94, 1.00), strength=1.85)
        # Ultra-delicate thin torus ratio (minor/major = 0.038) — crisp optical wave, NEVER a fat donut!
        bm = _create_torus_bmesh(major_r=1.0, minor_r=0.038, maj_segs=48, min_segs=10)
        ring = _make_fx_obj(f"FX_AcousticShockRing_{idx}", bm, mat_r, col)
        ring.location = Vector((ox, oy - 0.008 * idx, oz))
        # Subtle perspective tilt so the 3D concentric shockwave rings read dynamically
        ring.rotation_euler = Euler((math.radians(8.0 * (idx - 2)), math.radians(12.0 * (idx - 2)), 0.0), "XYZ")

        w0 = int(1050 + idx * 4)
        w1 = int(w0 + 62)
        _key_vis(ring, w0, w1, total_frames)

        for f in range(w0, w1 + 1, 2):
            st = C.shockwave_ring_state(float(f), idx)
            sc = max(0.001, st["scale"])
            ring.scale = Vector((sc, sc, sc))
            ring.keyframe_insert("scale", frame=f)
            val_s.outputs[0].default_value = 1.90 * st["alpha"]
            val_s.outputs[0].keyframe_insert("default_value", frame=f)


def _build_recharge_arc(col: bpy.types.Collection, total_frames: int) -> None:
    """Beat 5 delicate holographic 20:00 circular countdown progress segments framing the dissolving gas bubble."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    n_segs = 24
    r_arc = 0.145
    mat_arc, _ = M.make_additive_glow_mat("Mat_FX_RechargeArc", (0.20, 0.88, 1.00), strength=1.55)

    for k in range(n_segs):
        ang0 = math.pi * 0.5 - (2.0 * math.pi * k) / n_segs
        ang1 = math.pi * 0.5 - (2.0 * math.pi * (k + 0.72)) / n_segs
        p0 = Vector((ox + r_arc * math.cos(ang0), oy - 0.020, oz + r_arc * math.sin(ang0)))
        p1 = Vector((ox + r_arc * math.cos(ang1), oy - 0.020, oz + r_arc * math.sin(ang1)))
        seg = p1 - p0
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=8, radius1=0.0032, radius2=0.0032, depth=seg.length,
            matrix=Matrix.Translation((0.0, 0.0, 0.5 * seg.length)),
        )
        sobj = _make_fx_obj(f"FX_RechargeSeg_{k:02d}", bm, mat_arc, col)
        sobj.location = p0
        sobj.rotation_mode = "QUATERNION"
        sobj.rotation_quaternion = seg.normalized().to_track_quat("Z", "Y")
        # Progressive sweep around the 20:00 circle from f=1275..1520!
        f_on = int(C.lerp(1275.0, 1505.0, k / float(n_segs)))
        _key_vis(sobj, f_on, 1538, total_frames)


def _build_beat6_health_scan_rings(col: bpy.types.Collection, total_frames: int) -> None:
    """Soft emerald-cyan diagnostic scan rings sweeping identically over Beat 6 Left & Right X-Ray hands."""
    mat_ok, val_ok = M.make_additive_glow_mat("Mat_FX_HealthyScan", (0.14, 0.98, 0.68), strength=1.45)
    for tag, pos in (("Left60Yr", C.DUAL_LEFT_HAND_POS), ("RightCtrl", C.DUAL_RIGHT_HAND_POS)):
        bm = _create_torus_bmesh(major_r=0.088, minor_r=0.0026, maj_segs=36, min_segs=8)
        ring = _make_fx_obj(f"FX_HealthScan_{tag}", bm, mat_ok, col)
        ring.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        _key_vis(ring, 1550, total_frames, total_frames)

        for f in range(1550, total_frames + 1, 6):
            u = ((f - 1550) % 90) / 90.0
            z_scan = pos[2] - 0.04 + 0.19 * math.sin(math.pi * u)
            ring.location = Vector((pos[0], pos[1], z_scan))
            ring.keyframe_insert("location", frame=f)
    _ = val_ok


def build_fx(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    _build_traction_arrows(col, total_frames)
    _build_acoustic_shockwave_rings(col, total_frames)
    _build_recharge_arc(col, total_frames)
    _build_beat6_health_scan_rings(col, total_frames)
