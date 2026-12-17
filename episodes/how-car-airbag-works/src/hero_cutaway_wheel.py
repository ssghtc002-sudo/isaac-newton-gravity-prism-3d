"""hero_cutaway_wheel.py — Intact 360-deg High-Detail 5-Twin-Spoke Alloy Wheel, Treaded Tire, Rotor & Caliper (<= 350 lines)."""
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


def _build_intact_tire(col: Any, mat_tire: Any, root: Any) -> Any:
    """100% intact 360-deg vulcanized rubber tire with contoured sidewall, rim bead & 44 sculpted 3D tread block rows."""
    bm = bmesh.new()
    prof = [
        (0.194, -0.092), (0.212, -0.104), (0.244, -0.110), (0.278, -0.105),
        (0.296, -0.088), (0.300, -0.068), (0.300, 0.068), (0.296, 0.088),
        (0.278, 0.105), (0.244, 0.110), (0.212, 0.104), (0.194, 0.092),
        (0.192, 0.072), (0.258, 0.072), (0.258, -0.072), (0.192, -0.072),
    ]
    n_p, segs = len(prof), 64
    rings = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, y, r * sa)) for r, y in prof])
    for i in range(segs):
        in_ = (i + 1) % segs
        for k in range(n_p):
            kn = (k + 1) % n_p
            bm.faces.new((rings[i][k], rings[i][kn], rings[in_][kn], rings[in_][k]))

    # Sidewall raised rim-protector & shoulder contour rings (-Y camera-facing sidewall)
    for r_sw, y_sw, rad_t in ((0.216, -0.105, 0.0032), (0.268, -0.106, 0.0024)):
        r_ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            r_ring.append([bm.verts.new(((r_sw + rad_t * math.cos(b)) * ca, y_sw + rad_t * math.sin(b) * 0.6, (r_sw + rad_t * math.cos(b)) * sa)) for b in (2.0 * math.pi * j / 8 for j in range(8))])
        for i in range(segs):
            in_ = (i + 1) % segs
            for j in range(8):
                bm.faces.new((r_ring[i][j], r_ring[in_][j], r_ring[in_][(j + 1) % 8], r_ring[i][(j + 1) % 8]))

    # 44 staggered 3D tread blocks + shoulder sipes around full 360 degrees
    for k in range(44):
        ang = 2.0 * math.pi * k / 44.0
        ca, sa = math.cos(ang), math.sin(ang)
        for row_y, w_y, yaw_off, dr in ((-0.064, 0.038, 0.24, 0.2995), (-0.018, 0.030, -0.16, 0.3010), (0.022, 0.030, 0.16, 0.3010), (0.064, 0.038, -0.24, 0.2995)):
            m_lug = (
                Matrix.Translation((dr * ca, row_y, dr * sa))
                @ Matrix.Rotation(-ang, 4, "Y")
                @ Matrix.Rotation(yaw_off, 4, "X")
                @ Matrix.Scale(0.0085, 4, (1, 0, 0))
                @ Matrix.Scale(w_y, 4, (0, 1, 0))
                @ Matrix.Scale(0.024, 4, (0, 0, 1))
            )
            bmesh.ops.create_cube(bm, size=1.0, matrix=m_lug)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish(col, "Hero_FL_Intact_Tire", bm, mat_tire, root, smooth=True)


def _build_intact_alloy_rim(col: Any, mat_alloy: Any, mat_steel: Any, mat_cap: Any, root: Any) -> list[Any]:
    """Full 360-deg machined 5-twin-spoke alloy rim barrel, beveled outer lip, hub boss, center cap & 5 hex lug nuts."""
    objs: list[Any] = []
    # Full 360-deg stepped alloy barrel with machined outer bead flange
    bm = bmesh.new()
    segs = 56
    prof = [
        (0.178, -0.095), (0.198, -0.096), (0.199, -0.086), (0.194, -0.072),
        (0.194, 0.088), (0.178, 0.088), (0.174, -0.065), (0.172, -0.086),
    ]
    n_p = len(prof)
    rings = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, y, r * sa)) for r, y in prof])
    for i in range(segs):
        in_ = (i + 1) % segs
        for k in range(n_p):
            kn = (k + 1) % n_p
            bm.faces.new((rings[i][k], rings[i][kn], rings[in_][kn], rings[in_][k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    objs.append(_finish(col, "Hero_FL_Alloy_Barrel", bm, mat_alloy, root, smooth=True))

    # 5 intact machined twin-spokes (10 sculpted spokes cleanly spanning hub to barrel lip)
    bm_sp = bmesh.new()
    for k in range(5):
        base_a = math.radians(18.0 + k * 72.0)
        for sgn in (-1.0, 1.0):
            a_hub = base_a + math.radians(sgn * 10.5)
            a_rim = base_a + math.radians(sgn * 7.2)
            p0 = Vector((0.052 * math.cos(a_hub), -0.068, 0.052 * math.sin(a_hub)))
            p1 = Vector((0.180 * math.cos(a_rim), -0.084, 0.180 * math.sin(a_rim)))
            dv = p1 - p0
            mid = 0.5 * (p0 + p1)
            rot_m = dv.normalized().to_track_quat("X", "Y").to_matrix().to_4x4()
            m = Matrix.Translation(mid) @ rot_m @ Matrix.Scale(dv.length + 0.012, 4, (1, 0, 0)) @ Matrix.Scale(0.014, 4, (0, 1, 0)) @ Matrix.Scale(0.017, 4, (0, 0, 1))
            bmesh.ops.create_cube(bm_sp, size=1.0, matrix=m)
    bmesh.ops.bevel(bm_sp, geom=list(bm_sp.edges), offset=0.0022, segments=2, affect="EDGES")
    objs.append(_finish(col, "Hero_FL_Alloy_Spokes", bm_sp, mat_alloy, root, smooth=False))

    # Central machined alloy hub boss + recessed gloss center cap + 5 chrome hex lug nuts
    bm_hub = bmesh.new()
    bmesh.ops.create_cone(bm_hub, cap_ends=True, cap_tris=False, segments=32, radius1=0.062, radius2=0.056, depth=0.050, matrix=Matrix.Translation((0.0, -0.056, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Wheel_HubBoss", bm_hub, mat_alloy, root, smooth=True))

    bm_cap = bmesh.new()
    bmesh.ops.create_cone(bm_cap, cap_ends=True, cap_tris=False, segments=28, radius1=0.025, radius2=0.024, depth=0.012, matrix=Matrix.Translation((0.0, -0.080, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_CenterCap", bm_cap, mat_cap, root, smooth=True))

    bm_lugs = bmesh.new()
    for k in range(5):
        a = math.radians(18.0 + k * 72.0)
        bmesh.ops.create_cone(bm_lugs, cap_ends=True, cap_tris=False, segments=6, radius1=0.0088, radius2=0.0085, depth=0.016, matrix=Matrix.Translation((0.040 * math.cos(a), -0.079, 0.040 * math.sin(a))) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Wheel_LugNuts", bm_lugs, mat_steel, root, smooth=False))
    return objs


def _build_brake_and_coilover(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """Cross-drilled metallic brake rotor, bolted 4-piston crimson caliper, helical coilover strut & control arm."""
    steel = mats["cnc_machined_steel"]
    rotor_m = mats.get("brake_rotor_steel", steel)
    alu, red, rail, dark = mats["engine_cast_aluminum"], mats["engine_valve_red"], mats["sled_forged_steel"], mats["obsidian_chamber_liner"]
    objs: list[Any] = []

    bm_r = bmesh.new()
    bmesh.ops.create_cone(bm_r, cap_ends=True, cap_tris=False, segments=48, radius1=0.156, radius2=0.156, depth=0.022, matrix=Matrix.Translation((0.0, -0.014, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Brake_Rotor", bm_r, rotor_m, root))

    bm_h = bmesh.new()
    for k in range(12):
        a0 = 2.0 * math.pi * k / 12.0
        for ri, da in ((0.095, 0.0), (0.118, 0.08), (0.140, 0.16)):
            a = a0 + da
            bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=10, radius1=0.0040, radius2=0.0040, depth=0.025, matrix=Matrix.Translation((ri * math.cos(a), -0.014, ri * math.sin(a))) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Rotor_DrillHoles", bm_h, dark, root))

    bm_c = bmesh.new()
    m_cal = Matrix.Translation((0.128, -0.016, 0.042)) @ Matrix.Rotation(math.radians(-18.0), 4, "Y") @ Matrix.Scale(0.068, 4, (1, 0, 0)) @ Matrix.Scale(0.062, 4, (0, 1, 0)) @ Matrix.Scale(0.122, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm_c, size=1.0, matrix=m_cal)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.009, segments=3, affect="EDGES")
    objs.append(_finish(col, "Hero_FL_Brake_Caliper", bm_c, red, root, smooth=False))

    bm_b = bmesh.new()
    for dz in (-0.036, -0.012, 0.012, 0.036):
        bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.0058, radius2=0.0058, depth=0.010, matrix=Matrix.Translation((0.130 + dz * 0.28, -0.048, 0.042 + dz)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    objs.append(_finish(col, "Hero_FL_Caliper_Bolts", bm_b, alu, root, smooth=False))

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


def _build_front_end_details(col: Any, mats: dict[str, Any], sedan_root: Any) -> tuple[list[Any], list[Any]]:
    """Sealed FL wheel-arch inner liner, flush recessed LED headlight + clear lens & recessed matte-black slatted grille."""
    static_objs: list[Any] = []
    crumple_objs: list[Any] = []
    liner_m = mats["interior_dark_trim"]
    bezel_m = mats["gloss_bezel_black"]
    chrome = mats["cnc_machined_steel"]
    glass = mats.get("headlight_polycarb_glass", mats["sedan_windshield_glass"])
    drl = mats["lab_fluorescent_emit"]

    # Curved matte-black FL wheel-arch inner splash liner (kills hollow gap & stray floor reflections behind tire)
    bm_w = bmesh.new()
    segs = 28
    r_in, r_out, y0, y1 = 0.342, 0.356, -0.78, -0.34
    va, vb, vc, vd = [], [], [], []
    for i in range(segs + 1):
        ang = math.radians(-14.0 + 208.0 * (i / segs))
        cx, cz = math.cos(ang), math.sin(ang)
        va.append(bm_w.verts.new((FL_WHEEL_SEDAN_CTR[0] + r_in * cx, y0, FL_WHEEL_SEDAN_CTR[2] + r_in * cz)))
        vb.append(bm_w.verts.new((FL_WHEEL_SEDAN_CTR[0] + r_out * cx, y0, FL_WHEEL_SEDAN_CTR[2] + r_out * cz)))
        vc.append(bm_w.verts.new((FL_WHEEL_SEDAN_CTR[0] + r_out * cx, y1, FL_WHEEL_SEDAN_CTR[2] + r_out * cz)))
        vd.append(bm_w.verts.new((FL_WHEEL_SEDAN_CTR[0] + r_in * cx, y1, FL_WHEEL_SEDAN_CTR[2] + r_in * cz)))
    for i in range(segs):
        for q in ((va[i], vb[i], vb[i + 1], va[i + 1]), (vb[i], vc[i], vc[i + 1], vb[i + 1]), (vc[i], vd[i], vd[i + 1], vc[i + 1]), (vd[i], va[i], va[i + 1], vd[i + 1])):
            bm_w.faces.new(q)
    bmesh.ops.recalc_face_normals(bm_w, faces=list(bm_w.faces))
    static_objs.append(_finish(col, "Hero_FL_WheelArch_Liner", bm_w, liner_m, sedan_root, smooth=True))

    # Strictly recessed dark smoked headlight bucket swept -38 deg flush inside curved FL fender line (ZERO protruding grey nub or white poly!)
    dchrome = mats.get("column_dark_steel", chrome)
    bm_hl = bmesh.new()
    m_hl = Matrix.Translation((-0.378, -0.562, 0.588)) @ Matrix.Rotation(math.radians(-38.0), 4, "Z") @ Matrix.Scale(0.155, 4, (1, 0, 0)) @ Matrix.Scale(0.072, 4, (0, 1, 0)) @ Matrix.Scale(0.054, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm_hl, size=1.0, matrix=m_hl)
    bmesh.ops.bevel(bm_hl, geom=list(bm_hl.edges), offset=0.006, segments=2, affect="EDGES")
    crumple_objs.append(_finish(col, "Hero_FL_Headlight_Housing", bm_hl, bezel_m, sedan_root, smooth=True))

    bm_pr = bmesh.new()
    for px, py in ((-0.338, -0.560), (-0.404, -0.608)):
        bmesh.ops.create_cone(bm_pr, cap_ends=True, cap_tris=False, segments=24, radius1=0.015, radius2=0.012, depth=0.018, matrix=Matrix.Translation((px, py, 0.590)) @ Matrix.Rotation(math.radians(74.0), 4, "Y"))
    crumple_objs.append(_finish(col, "Hero_FL_Headlight_Projectors", bm_pr, dchrome, sedan_root, smooth=True))

    bm_drl = bmesh.new()
    m_drl = Matrix.Translation((-0.376, -0.594, 0.570)) @ Matrix.Rotation(math.radians(-38.0), 4, "Z") @ Matrix.Scale(0.138, 4, (1, 0, 0)) @ Matrix.Scale(0.005, 4, (0, 1, 0)) @ Matrix.Scale(0.005, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm_drl, size=1.0, matrix=m_drl)
    crumple_objs.append(_finish(col, "Hero_FL_Headlight_DRL", bm_drl, drl, sedan_root, smooth=False))

    bm_ln = bmesh.new()
    m_ln = Matrix.Translation((-0.378, -0.596, 0.588)) @ Matrix.Rotation(math.radians(-38.0), 4, "Z") @ Matrix.Scale(0.152, 4, (1, 0, 0)) @ Matrix.Scale(0.010, 4, (0, 1, 0)) @ Matrix.Scale(0.052, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm_ln, size=1.0, matrix=m_ln)
    bmesh.ops.bevel(bm_ln, geom=list(bm_ln.edges), offset=0.003, segments=2, affect="EDGES")
    crumple_objs.append(_finish(col, "Hero_FL_Headlight_Lens", bm_ln, glass, sedan_root, smooth=True))

    # Recessed matte-black slatted radiator grille strictly inside central bumper opening (Y in [-0.36,+0.36], ZERO overhang!)
    bm_gr = bmesh.new()
    m_gr = Matrix.Translation((-0.215, 0.0, 0.390)) @ Matrix.Scale(0.028, 4, (1, 0, 0)) @ Matrix.Scale(0.72, 4, (0, 1, 0)) @ Matrix.Scale(0.19, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm_gr, size=1.0, matrix=m_gr)
    for k in range(5):
        gz = 0.315 + k * 0.036
        m_sl = Matrix.Translation((-0.196, 0.0, gz)) @ Matrix.Scale(0.016, 4, (1, 0, 0)) @ Matrix.Scale(0.68, 4, (0, 1, 0)) @ Matrix.Scale(0.009, 4, (0, 0, 1))
        bmesh.ops.create_cube(bm_gr, size=1.0, matrix=m_sl)
    crumple_objs.append(_finish(col, "Hero_Front_Grille_Backing", bm_gr, liner_m, sedan_root, smooth=False))
    return static_objs, crumple_objs


def build_cutaway_front_left_wheel(col: Any, mats: dict[str, Any], sedan_root: Any) -> list[Any]:
    """Mount 100% intact 360-deg treaded tire, 5-twin-spoke alloy rim, rotor, caliper & recessed crumple-synced front details."""
    w_root = bpy.data.objects.new("Hero_FL_Cutaway_Wheel_Root", None)
    w_root.location = Vector(FL_WHEEL_SEDAN_CTR)
    col.objects.link(w_root)
    w_root.parent = sedan_root
    mat_alloy = mats.get("alloy_wheel_metal", mats["engine_cast_aluminum"])
    static_fe, crumple_fe = _build_front_end_details(col, mats, sedan_root)
    objs = [
        _build_intact_tire(col, mats["sedan_tire_rubber"], w_root),
        *_build_intact_alloy_rim(col, mat_alloy, mats["cnc_machined_steel"], mats["gloss_bezel_black"], w_root),
        *_build_brake_and_coilover(col, mats, w_root),
        *static_fe,
        *crumple_fe,
    ]
    for ob in objs:
        end_f = 45 if ob.name == "Hero_FL_Headlight_Lens" else 112
        SA.keyframe_visibility(ob, ((1, end_f),), total_frames=C.TOTAL_FRAMES)
    return crumple_fe

