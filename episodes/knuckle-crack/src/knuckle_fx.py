"""
knuckle_fx.py — V14 Delicate Optical Ballistic & Clinical FX for Episode #6 (Visual Overhaul)
"What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Strictly obeys AGENTS.md V14 clean visual cues (ZERO bulky opaque tubes or visual clutter!):
  1. Beat 3 Traction & Negative-Pressure Cue: Two crisp minimal glowing cyan directional arrows
     pulling outward along the metacarpal/phalanx axis (`f=635..915`) above the dorsal finger contour.
  2. Beat 4 Climax Acoustic Shockwave (`f=1050`): 5 razor-thin translucent cyan toroidal acoustic
     vortex/shockwave rings radiating radially from the violent partial bubble collapse!
  3. Beat 5 20-Minute Refractory Countdown Ring (`f=1275..1535`): Clean holographic circular cyan
     progress arc smoothly sweeping closed around the dissolving residual bubble!
  4. Beat 6 Zero-Arthritis Health Scan Rings (`f=1550..1800`): Soft emerald-cyan horizontal diagnostic
     scan rings sweeping identically across BOTH raised hands of the real 4K character!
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
            ring.append(bm.verts.new((r * ct, minor_r * sp, r * st)))
        rings.append(ring)
    for i in range(maj_segs):
        i2 = (i + 1) % maj_segs
        for j in range(min_segs):
            j2 = (j + 1) % min_segs
            bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    return bm


def _build_traction_arrows(col: bpy.types.Collection, total_frames: int) -> None:
    """Two ultra-clean minimal glowing cyan arrows showing opposing traction pull above the dorsal finger."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_arr, _ = M.make_additive_glow_mat("Mat_FX_TractionArrow", (0.20, 0.90, 1.00), strength=1.75)

    for sign, tag in ((-1.0, "Left"), (+1.0, "Right")):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=False, segments=12, radius1=0.0042, radius2=0.0042, depth=0.072,
            matrix=Matrix.Translation((0.0, 0.0, 0.036)),
        )
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=14, radius1=0.014, radius2=0.0005, depth=0.030,
            matrix=Matrix.Translation((0.0, 0.0, 0.084)),
        )
        arr = _make_fx_obj(f"FX_TractionArrow_{tag}", bm, mat_arr, col)
        arr.rotation_euler = Euler((0.0, math.radians(90.0 * sign), 0.0), "XYZ")
        _key_vis(arr, 632, 918, total_frames)

        for f in sorted(set(range(632, 920, 4)) | {635, 825, 915}):
            ff = float(f)
            u = C.smootherstep(635.0, 885.0, ff)
            pulse = 0.006 * math.sin((ff - 635.0) * 0.22)
            ax = ox + sign * (0.115 + 0.062 * u + pulse)
            arr.location = Vector((ax, oy - 0.022, oz + 0.152))
            sc = C.smootherstep(632.0, 656.0, ff) * (1.0 - C.smoothstep(895.0, 918.0, ff))
            arr.scale = Vector((sc, sc, sc))
            arr.keyframe_insert("location", frame=f)
            arr.keyframe_insert("scale", frame=f)


def _build_acoustic_shockwave_rings(col: bpy.types.Collection, total_frames: int) -> None:
    """5 delicate translucent cyan toroidal acoustic shockwave rings bursting from partial bubble collapse (f=1050)."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    for idx in range(5):
        mat_r, val_s = M.make_additive_glow_mat(f"Mat_FX_ShockRing_{idx}", (0.24, 0.94, 1.00), strength=1.80)
        bm = _create_torus_bmesh(major_r=1.0, minor_r=0.036, maj_segs=48, min_segs=10)
        ring = _make_fx_obj(f"FX_AcousticShockRing_{idx}", bm, mat_r, col)
        ring.location = Vector((ox, oy - 0.018 - 0.006 * idx, oz))
        ring.rotation_euler = Euler((math.radians(7.0 * (idx - 2)), math.radians(10.0 * (idx - 2)), 0.0), "XYZ")

        w0 = int(1050 + idx * 4)
        w1 = int(w0 + 62)
        _key_vis(ring, w0, w1, total_frames)

        for f in range(w0, w1 + 1, 2):
            st = C.shockwave_ring_state(float(f), idx)
            sc = max(0.001, st["scale"])
            ring.scale = Vector((sc, sc, sc))
            ring.keyframe_insert("scale", frame=f)
            val_s.outputs[0].default_value = 1.85 * st["alpha"]
            val_s.outputs[0].keyframe_insert("default_value", frame=f)


def _build_recharge_arc(col: bpy.types.Collection, total_frames: int) -> None:
    """Beat 5 delicate holographic 20:00 circular countdown progress segments framing the dissolving residual bubble."""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    n_segs = 24
    r_arc = 0.140
    mat_arc, _ = M.make_additive_glow_mat("Mat_FX_RechargeArc", (0.20, 0.88, 1.00), strength=1.55)

    for k in range(n_segs):
        ang0 = math.pi * 0.5 - (2.0 * math.pi * k) / n_segs
        ang1 = math.pi * 0.5 - (2.0 * math.pi * (k + 0.72)) / n_segs
        p0 = Vector((ox + r_arc * math.cos(ang0), oy - 0.026, oz + r_arc * math.sin(ang0)))
        p1 = Vector((ox + r_arc * math.cos(ang1), oy - 0.026, oz + r_arc * math.sin(ang1)))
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
        f_on = int(C.lerp(1275.0, 1505.0, k / float(n_segs)))
        _key_vis(sobj, f_on, 1538, total_frames)


def _build_tribo_gas_rip_fx(col: bpy.types.Collection, total_frames: int) -> None:
    """Beat 3 Tribonucleation (`f=812..892`): 12 cyan nucleation filaments spiraling inward + sapphire vacuum pulse!"""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_wisp, _ = M.make_additive_glow_mat("Mat_FX_TriboWisp", (0.24, 0.92, 1.00), strength=1.65)
    for k in range(12):
        ang0 = (math.tau * k) / 12.0
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=False, segments=8, radius1=0.0022, radius2=0.0004, depth=0.036,
            matrix=Matrix.Translation((0.0, 0.0, 0.018)),
        )
        wisp = _make_fx_obj(f"FX_TriboWisp_{k:02d}", bm, mat_wisp, col)
        _key_vis(wisp, 812, 892, total_frames)
        for f in range(812, 893, 4):
            u = C.smootherstep(812.0, 888.0, float(f))
            ang = ang0 + u * 1.45
            rad = C.lerp(0.068, 0.008, u)
            wx = ox + rad * 0.72 * math.cos(ang)
            wy = oy - 0.008 + rad * 0.25 * math.sin(ang * 2.0)
            wz = oz + rad * 0.85 * math.sin(ang)
            wisp.location = Vector((wx, wy, wz))
            inward = Vector((ox - wx, oy - wy, oz - wz))
            wisp.rotation_mode = "QUATERNION"
            if inward.length > 1e-5:
                wisp.rotation_quaternion = inward.normalized().to_track_quat("Z", "Y")
            sc = math.sin(math.pi * u) ** 0.6
            wisp.scale = Vector((sc, sc, sc))
            wisp.keyframe_insert("location", frame=f)
            wisp.keyframe_insert("rotation_quaternion", frame=f)
            wisp.keyframe_insert("scale", frame=f)

    # Brief sapphire internal vacuum flash right at bubble birth (`f=825`)
    ldata = bpy.data.lights.new("Light_Macro_TriboPulse", type="POINT")
    ldata.color = (0.24, 0.86, 1.00)
    ldata.shadow_soft_size = 0.035
    ldata.energy = 0.0
    lobj = bpy.data.objects.new("Light_Macro_TriboPulse", ldata)
    lobj.location = Vector((ox, oy - 0.025, oz))
    col.objects.link(lobj)
    for f, ew in ((1, 0.0), (818, 0.0), (828, 10.5), (855, 4.0), (890, 0.0), (total_frames, 0.0)):
        ldata.energy = ew
        ldata.keyframe_insert("energy", frame=f)


def _build_climax_collapse_sparks_and_flash(col: bpy.types.Collection, total_frames: int) -> None:
    """Beat 4 Climax (`f=1050`): 18 tapered cyan acoustic micro-sparks + dramatic internal cavitation flash!"""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_sp, _ = M.make_additive_glow_mat("Mat_FX_CollapseSpark", (0.48, 0.96, 1.00), strength=2.20)
    for k in range(18):
        ang = (math.tau * k) / 18.0 + (k % 3) * 0.11
        tilt = ((k % 5) - 2.0) * 0.18
        d_vec = Vector((math.cos(ang), -0.22 + 0.12 * math.sin(ang * 2.0), math.sin(ang) + tilt)).normalized()
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=False, segments=6, radius1=0.0018, radius2=0.0003, depth=0.024,
            matrix=Matrix.Translation((0.0, 0.0, 0.012)),
        )
        sp = _make_fx_obj(f"FX_CollapseSpark_{k:02d}", bm, mat_sp, col)
        sp.rotation_mode = "QUATERNION"
        sp.rotation_quaternion = d_vec.to_track_quat("Z", "Y")
        f0 = 1050 + (k % 3)
        f1 = f0 + 42
        _key_vis(sp, f0, f1, total_frames)
        r_max = 0.135 + 0.045 * ((k * 7) % 5) / 4.0
        for f in range(f0, f1 + 1, 3):
            u = C.clamp((f - f0) / float(f1 - f0), 0.0, 1.0)
            dist = C.lerp(0.015, r_max, 1.0 - (1.0 - u) ** 2.6)
            sp.location = Vector((ox, oy - 0.012, oz)) + d_vec * dist
            sc = (1.0 - u) ** 0.7
            sp.scale = Vector((sc, sc, sc * (1.25 - 0.5 * u)))
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("scale", frame=f)

    # Dramatic internal electric-cyan cavitation flash peaking on exact crack frame f=1050!
    ldata = bpy.data.lights.new("Light_Macro_CollapseFlash", type="POINT")
    ldata.color = (0.34, 0.94, 1.00)
    ldata.shadow_soft_size = 0.032
    ldata.energy = 0.0
    lobj = bpy.data.objects.new("Light_Macro_CollapseFlash", ldata)
    lobj.location = Vector((ox, oy - 0.028, oz))
    col.objects.link(lobj)
    for f, ew in ((1, 0.0), (1047, 0.0), (1050, 28.0), (1054, 22.0), (1062, 9.0), (1076, 0.0), (total_frames, 0.0)):
        ldata.energy = ew
        ldata.keyframe_insert("energy", frame=f)


def _build_dissolve_dispersion_motes(col: bpy.types.Collection, total_frames: int) -> None:
    """Beat 5 (`f=1280..1535`): 20 fine cyan CO2 micro-bubbles detaching & redissolving into golden fluid!"""
    ox, oy, oz = C.JOINT_STAGE_ORIGIN
    mat_m, _ = M.make_additive_glow_mat("Mat_FX_DissolveMote", (0.32, 0.90, 1.00), strength=1.55)
    bm_proto = bmesh.new()
    bmesh.ops.create_icosphere(bm_proto, subdivisions=1, radius=0.0022)
    mesh_m = bpy.data.meshes.new("FX_DissolveMote_Mesh")
    mesh_m.materials.append(mat_m)
    bm_proto.to_mesh(mesh_m)
    bm_proto.free()
    for p in mesh_m.polygons:
        p.use_smooth = True

    for k in range(20):
        ang = (math.tau * k) / 20.0 + 0.25
        mote = bpy.data.objects.new(f"FX_DissolveMote_{k:02d}", mesh_m)
        mote.visible_shadow = False
        mote.visible_diffuse = False
        mote.visible_glossy = False
        col.objects.link(mote)
        f0 = 1280 + (k % 5) * 14
        f1 = min(1536, f0 + 170)
        _key_vis(mote, f0, f1, total_frames)
        for f in range(f0, f1 + 1, 10):
            u = C.clamp((f - f0) / float(max(1, f1 - f0)), 0.0, 1.0)
            rad = C.lerp(0.016, 0.062, u)
            mx = ox + rad * 0.75 * math.cos(ang + u * 1.1)
            my = oy - 0.008 + 0.014 * math.sin(ang * 2.0 + u)
            mz = oz + rad * 0.85 * math.sin(ang + u * 1.1)
            sc = math.sin(math.pi * u) ** 0.55
            mote.location = Vector((mx, my, mz))
            mote.scale = Vector((sc, sc, sc))
            mote.keyframe_insert("location", frame=f)
            mote.keyframe_insert("scale", frame=f)


def _build_beat6_health_scan_rings(col: bpy.types.Collection, total_frames: int) -> None:
    """Soft emerald-cyan diagnostic scan rings sweeping identically over BOTH raised X-ray hands of the real 4K actor."""
    mat_ok, _ = M.make_additive_glow_mat("Mat_FX_HealthyScan", (0.14, 0.98, 0.68), strength=1.50)
    for tag, pos in (("RightCtrl", C.DUAL_RIGHT_HAND_POS), ("Left60Yr", C.DUAL_LEFT_HAND_POS)):
        bm = _create_torus_bmesh(major_r=0.088, minor_r=0.0024, maj_segs=36, min_segs=8)
        ring = _make_fx_obj(f"FX_HealthScan_{tag}", bm, mat_ok, col)
        ring.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
        _key_vis(ring, 1550, total_frames, total_frames)

        for f in range(1550, total_frames + 1, 6):
            u = ((f - 1550) % 90) / 90.0
            z_scan = pos[2] - 0.055 + 0.165 * math.sin(math.pi * u)
            ring.location = Vector((pos[0], pos[1], z_scan))
            ring.keyframe_insert("location", frame=f)


def build_fx(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> None:
    _build_traction_arrows(col, total_frames)
    _build_tribo_gas_rip_fx(col, total_frames)
    _build_acoustic_shockwave_rings(col, total_frames)
    _build_climax_collapse_sparks_and_flash(col, total_frames)
    _build_recharge_arc(col, total_frames)
    _build_dissolve_dispersion_motes(col, total_frames)
    _build_beat6_health_scan_rings(col, total_frames)
