"""hero_cutaway_wheel.py — High-Detail Cutaway Front-Left Wheel, Treaded Tire, Drilled Rotor, Caliper & Coilover (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C
import studio_animation as SA

FL_WHEEL_SEDAN_CTR: tuple[float, float, float] = (-0.904, -0.720, 0.300)


def _finish(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = True, loc: Any = None, rot: Any = None) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if loc is not None:
        ob.location = Vector(loc)
    if rot is not None:
        ob.rotation_euler = rot
    col.objects.link(ob)
    ob.parent = parent
    return ob


def _build_cutaway_tire(col: Any, mat_tire: Any, mat_rim: Any, root: Any) -> Any:
    """Dark matte treaded rubber tire with 36 carved 3D tread blocks, cleanly sectioned on camera-facing sector."""
    bm = bmesh.new()
    # Profile around tire cross-section in (r, y): outer tread, rounded shoulders, sidewalls, inner bead
    prof = [
        (0.192, -0.095), (0.235, -0.105), (0.285, -0.102), (0.300, -0.082),
        (0.300, 0.082), (0.285, 0.102), (0.235, 0.105), (0.192, 0.095),
        (0.192, 0.068), (0.258, 0.070), (0.258, -0.070), (0.192, -0.068),
    ]
    n_p = len(prof)
    # Sweep 225 degrees (leave 135-deg front-upper-right cutaway window revealing drilled rotor, caliper & strut!)
    deg0, deg1, segs = 120.0, 345.0, 42
    rings = []
    for i in range(segs + 1):
        ang = math.radians(deg0 + (deg1 - deg0) * (i / segs))
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, y, r * sa)) for r, y in prof])
    for i in range(segs):
        for k in range(n_p):
            kn = (k + 1) % n_p
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    for end_r, rev in ((rings[0], True), (rings[-1], False)):
        f = bm.faces.new(list(reversed(end_r)) if rev else end_r)
        f.material_index = 1
    # 3D carved rubber shoulder & center tread lugs along intact arc
    for k in range(28):
        ang = math.radians(deg0 + 4.0 + (deg1 - deg0 - 8.0) * (k / 27.0))
        ca, sa = math.cos(ang), math.sin(ang)
        for row_y, w_y, yaw_off in ((-0.058, 0.044, 0.25), (0.0, 0.040, -0.18), (0.058, 0.044, -0.25)):
            m_lug = (
                Matrix.Translation((0.301 * ca, row_y, 0.301 * sa))
                @ Matrix.Rotation(-ang, 4, "Y")
                @ Matrix.Rotation(yaw_off, 4, "X")
                @ Matrix.Scale(0.011, 4, (1, 0, 0))
                @ Matrix.Scale(w_y, 4, (0, 1, 0))
                @ Matrix.Scale(0.022, 4, (0, 0, 1))
            )
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_lug)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Hero_FL_Cutaway_Tire_Mesh")
    me.materials.append(mat_tire)
    me.materials.append(mat_rim)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("Hero_FL_Cutaway_Tire", me)
    col.objects.link(ob); ob.parent = root
    return ob


def _build_cutaway_alloy_rim(col: Any, mat_alu: Any, mat_steel: Any, root: Any) -> list[Any]:
    """Half-cutaway 5-spoke machined alloy rim barrel, hub boss & 5 hex lug nuts."""
    objs: list[Any] = []
    # Sectioned alloy rim barrel (same 225-deg arc as tire)
    bm = bmesh.new()
    deg0, deg1, segs = 120.0, 345.0, 36
    prof = [(0.178, -0.088), (0.194, -0.088), (0.194, 0.088), (0.178, 0.088)]
    rings = []
    for i in range(segs + 1):
        ang = math.radians(deg0 + (deg1 - deg0) * (i / segs))
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, y, r * sa)) for r, y in prof])
    for i in range(segs):
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    for end_r, rev in ((rings[0], True), (rings[-1], False)):
        bm.faces.new(list(reversed(end_r)) if rev else end_r)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    objs.append(_finish(col, "Hero_FL_Alloy_Barrel", bm, mat_alu, root))

    # 3 intact machined twin-spokes on the non-cutaway half + central hub & 5 lug nuts
    bm_sp = bmesh.new()
    for deg in (152.0, 224.0, 296.0):
        ang = math.radians(deg)
        for off_d in (-7.0, 7.0):
            a = ang + math.radians(off_d)
            m = (
                Matrix.Translation((0.118 * math.cos(a), -0.072, 0.118 * math.sin(a)))
                @ Matrix.Rotation(-a, 4, "Y")
                @ Matrix.Scale(0.135, 4, (1, 0, 0))
                @ Matrix.Scale(0.018, 4, (0, 1, 0))
                @ Matrix.Scale(0.020, 4, (0, 0, 1))
            )
            bmesh.ops.create_cube(bm_sp, size=1.0, matrix=m)
    bmesh.ops.bevel(bm_sp, geom=list(bm_sp.edges), offset=0.0025, segments=2, affect="EDGES")
    objs.append(_finish(col, "Hero_FL_Alloy_Spokes", bm_sp, mat_alu, root, smooth=False))

    bm_hub = bmesh.new()
    bmesh.ops.create_cone(bm_hub, cap_ends=True, cap_tris=False, segments=28, radius1=0.058, radius2=0.052, depth=0.048, matrix=Matrix.Translation((0.0, -0.056, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    for k in range(5):
        a = 2.0 * math.pi * k / 5.0
        bmesh.ops.create_cone(bm_hub, cap_ends=True, cap_tris=False, segments=6, radius1=0.0095, radius2=0.0095, depth=0.016, matrix=Matrix.Translation((0.036 * math.cos(a), -0.078, 0.036 * math.sin(a))) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Wheel_HubBoss", bm_hub, mat_steel, root))
    return objs


def _build_brake_and_coilover(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """Cross-drilled metallic brake rotor, bolted 4-piston crimson caliper, helical coilover strut & control arm."""
    steel, alu, red, rail, dark = mats["cnc_machined_steel"], mats["engine_cast_aluminum"], mats["engine_valve_red"], mats["sled_forged_steel"], mats["obsidian_chamber_liner"]
    objs: list[Any] = []

    # Machined cross-drilled stainless brake rotor + rotor hat + 24 visible dark drill holes
    bm_r = bmesh.new()
    bmesh.ops.create_cone(bm_r, cap_ends=True, cap_tris=False, segments=48, radius1=0.156, radius2=0.156, depth=0.022, matrix=Matrix.Translation((0.0, -0.014, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Brake_Rotor", bm_r, steel, root))

    bm_h = bmesh.new()
    for k in range(12):
        a0 = 2.0 * math.pi * k / 12.0
        for ri, da in ((0.095, 0.0), (0.118, 0.08), (0.140, 0.16)):
            a = a0 + da
            bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=10, radius1=0.0042, radius2=0.0042, depth=0.025, matrix=Matrix.Translation((ri * math.cos(a), -0.014, ri * math.sin(a))) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Rotor_DrillHoles", bm_h, dark, root))

    # Bolted 4-piston crimson brake caliper on front-upper rotor edge (+X/+Z, 100% visible through cutaway!)
    bm_c = bmesh.new()
    m_cal = Matrix.Translation((0.128, -0.016, 0.042)) @ Matrix.Rotation(math.radians(-18.0), 4, "Y") @ Matrix.Scale(0.072, 4, (1, 0, 0)) @ Matrix.Scale(0.068, 4, (0, 1, 0)) @ Matrix.Scale(0.128, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm_c, size=1.0, matrix=m_cal)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.009, segments=3, affect="EDGES")
    objs.append(_finish(col, "Hero_FL_Brake_Caliper", bm_c, red, root, smooth=False))

    bm_b = bmesh.new()
    for dz in (-0.038, -0.014, 0.014, 0.038):
        bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.0065, radius2=0.0065, depth=0.012, matrix=Matrix.Translation((0.132 + dz * 0.28, -0.052, 0.042 + dz)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Caliper_Bolts", bm_b, alu, root, smooth=False))

    # Helical red coilover strut + chrome damper piston + lower steel control arm rising inside wheel well
    bm_d = bmesh.new()
    v0, v1 = Vector((-0.01, 0.11, 0.04)), Vector((-0.05, 0.15, 0.43))
    dv = v1 - v0
    bmesh.ops.create_cone(bm_d, cap_ends=True, cap_tris=False, segments=20, radius1=0.022, radius2=0.022, depth=dv.length)
    objs.append(_finish(col, "Hero_FL_Coilover_Damper", bm_d, steel, root, loc=0.5 * (v0 + v1), rot=dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ")))

    pts = [Vector((-0.02 - 0.03 * (i / 52.0) + 0.044 * math.cos(i * 0.72), 0.12 + 0.03 * (i / 52.0) + 0.044 * math.sin(i * 0.72), 0.13 + 0.25 * (i / 52.0))) for i in range(53)]
    bm_s, rings = bmesh.new(), []
    for i, p in enumerate(pts):
        t = (pts[min(52, i + 1)] - pts[max(0, i - 1)]).normalized()
        u = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))).normalized()
        v = t.cross(u).normalized()
        rings.append([bm_s.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * 0.0085) for a in (2.0 * math.pi * k / 10 for k in range(10))])
    for i in range(len(rings) - 1):
        for k in range(10):
            bm_s.faces.new((rings[i][k], rings[i][(k + 1) % 10], rings[i + 1][(k + 1) % 10], rings[i + 1][k]))
    bmesh.ops.recalc_face_normals(bm_s, faces=list(bm_s.faces))
    objs.append(_finish(col, "Hero_FL_Coilover_Spring", bm_s, red, root))

    bm_a = bmesh.new()
    a0, a1 = Vector((0.0, 0.06, -0.05)), Vector((0.0, 0.36, -0.02))
    da = a1 - a0
    bmesh.ops.create_cone(bm_a, cap_ends=True, cap_tris=False, segments=14, radius1=0.016, radius2=0.015, depth=da.length)
    objs.append(_finish(col, "Hero_FL_ControlArm", bm_a, rail, root, loc=0.5 * (a0 + a1), rot=da.normalized().to_track_quat("Z", "Y").to_euler("XYZ")))
    return objs


def build_cutaway_front_left_wheel(col: Any, mats: dict[str, Any], sedan_root: Any) -> list[Any]:
    """Mount cutaway treaded tire, alloy rim, cross-drilled rotor, crimson caliper & coilover at exact FL hub."""
    w_root = bpy.data.objects.new("Hero_FL_Cutaway_Wheel_Root", None)
    w_root.location = Vector(FL_WHEEL_SEDAN_CTR)
    col.objects.link(w_root)
    w_root.parent = sedan_root
    objs = [
        _build_cutaway_tire(col, mats["sedan_tire_rubber"], mats["cutaway_section_rim"], w_root),
        *_build_cutaway_alloy_rim(col, mats["engine_cast_aluminum"], mats["cnc_machined_steel"], w_root),
        *_build_brake_and_coilover(col, mats, w_root),
    ]
    for ob in objs:
        SA.keyframe_visibility(ob, ((1, 86),), total_frames=C.TOTAL_FRAMES)
    return objs
