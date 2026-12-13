"""hero_crossbow_cnc.py — CNC Machined Compound Riser, Animated Dual Cams, Yoke Cables, Optic & Buttstock (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import crossbow_contract as C

SK_STATES: tuple[tuple[str, float], ...] = (("Draw_033", 1.0 / 3.0), ("Draw_066", 2.0 / 3.0), ("Draw_100", 1.0))


def clear_custom_normals(obj: Any) -> None:
    """Clear broken GLB split normals on a mesh so shading is clean matte CNC/polymer."""
    if obj is None or obj.type != "MESH" or obj.data is None:
        return
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    me.update()


def add_coil_spring(bm: Any, cx: float, cy: float, cz: float, rad: float, wire_r: float, turns: float = 3.0, span_y: float = 0.0024) -> None:
    """Append a smooth 3D helical steel/bronze torsion/return spring coil oriented along the Y axle axis."""
    steps, segs = int(turns * 14), 8
    rings = [
        [bm.verts.new(Vector((cx + rad * math.cos(u * turns * 2 * math.pi), cy + (u - 0.5) * span_y, cz + rad * math.sin(u * turns * 2 * math.pi)))
         + Vector((math.cos(u * turns * 2 * math.pi), 0.0, math.sin(u * turns * 2 * math.pi))) * (wire_r * math.cos(2 * math.pi * k / segs))
         + Vector((0.0, 1.0, 0.0)) * (wire_r * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
        for u in (i / float(steps) for i in range(steps + 1))
    ]
    for i in range(steps):
        for k in range(segs):
            k2 = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))


def _make_mesh(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    """Finalize BMesh with materials appended BEFORE `to_mesh` (Blender 5.3 safe)."""
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None:
            me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _limb_tip(draw: float) -> tuple[float, float]:
    ang = math.radians(C.lerp(C.LIMB_ANGLE_BRACE_DEG, C.LIMB_ANGLE_DRAWN_DEG, draw))
    chord = C.lerp(C.LIMB_CHORD_BRACE_M, C.LIMB_CHORD_DRAWN_M, C.clamp(draw, 0.0, 1.0))
    return C.RISER_X - chord * math.sin(ang), C.LIMB_ROOT_Y + chord * math.cos(ang)


def _add_tube(bm: Any, pts: list[Vector], rad: float, segs: int = 12, mat_idx: int = 0) -> None:
    """Sweep a smooth circular tube along polyline `pts`."""
    rings: list[list[Any]] = []
    ref_up = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        up = ref_up if abs(tang.dot(ref_up)) < 0.94 else Vector((1.0, 0.0, 0.0))
        side = tang.cross(up).normalized()
        binrm = side.cross(tang).normalized()
        rings.append([bm.verts.new(p + side * (rad * math.cos(2 * math.pi * k / segs)) + binrm * (rad * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))
            f.material_index = mat_idx


def _build_cnc_riser_and_stirrup(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Build smooth-beveled CNC machined gunmetal compound riser, limb pockets, hex bolts & compact foot stirrup."""
    bm = bmesh.new()
    # Lower riser bridge cleanly below bolt flight plane (Z <= -0.012, ZERO bolt collision)
    for pos, dim, rot_z, mi in (
        ((0.418, 0.0, -0.032), (0.064, 0.132, 0.036), 0.0, 0),
        ((0.436, 0.0, -0.030), (0.044, 0.158, 0.030), 0.0, 0),
        ((0.422, 0.046, -0.004), (0.052, 0.034, 0.046), 12.0, 0),
        ((0.422, -0.046, -0.004), (0.052, 0.034, 0.046), -12.0, 0),
        # Anodized brushed aluminum limb clamp caps + side cheeks
        ((0.432, 0.056, 0.0), (0.044, 0.018, 0.050), 14.0, 1),
        ((0.432, -0.056, 0.0), (0.044, 0.018, 0.050), -14.0, 1),
        ((0.396, 0.026, -0.022), (0.048, 0.010, 0.032), 0.0, 1),
        ((0.396, -0.026, -0.022), (0.048, 0.010, 0.032), 0.0, 1),
    ):
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Rotation(math.radians(rot_z), 4, "Z") @ Matrix.Diagonal((*dim, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0022, segments=2, affect="EDGES")
    # Precision socket-head limb bolts (2 per pocket)
    for sy in (-1.0, 1.0):
        for dz in (-0.013, 0.013):
            res = bmesh.ops.create_cone(
                bm, cap_ends=True, segments=16, radius1=0.0052, radius2=0.0052, depth=0.012,
                matrix=Matrix.Translation((0.448, sy * 0.058, dz)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"),
            )
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = 2
    # Compact CNC aluminum foot stirrup projecting forward from riser nose (below bolt line)
    stirrup_pts = [
        Vector((0.452, -0.042, -0.028)), Vector((0.506, -0.056, -0.028)),
        Vector((0.544, -0.040, -0.028)), Vector((0.556, 0.0, -0.028)),
        Vector((0.544, 0.040, -0.028)), Vector((0.506, 0.056, -0.028)),
        Vector((0.452, 0.042, -0.028)),
    ]
    _add_tube(bm, stirrup_pts, rad=0.0058, segs=16, mat_idx=1)
    return _make_mesh(col, "Crossbow_CNC_Riser", bm, [mats["anodized_gunmetal"], mats["brushed_aluminum_rail"], mats["spring_steel"]], parent=parent, smooth=True)


def _build_compound_cam(col: Any, name: str, mats: dict[str, Any], parent: Any) -> Any:
    """Build precision eccentric CNC-machined compound cam with grooved rim, 6 brushed spokes, TiN hub & steel axle."""
    bm = bmesh.new()
    ecc = Matrix.Translation((-0.0085, 0.0, 0.0)) @ Matrix.Diagonal((1.22, 0.94, 1.0, 1.0))
    # Dual machined eccentric cam flanges straddling Z=0 string track + inner grooved hub + lower bus-cable track
    for dz, r_out, dep, mi, use_ecc in (
        (0.0052, 0.038, 0.0034, 0, True), (-0.0052, 0.038, 0.0034, 0, True),
        (0.0000, 0.031, 0.0086, 1, True), (-0.0138, 0.027, 0.0052, 0, True),
        (0.0068, 0.039, 0.0014, 1, True), (-0.0068, 0.039, 0.0014, 1, True),
    ):
        mtx = Matrix.Translation((0.0, 0.0, dz)) @ (ecc if use_ecc else Matrix.Identity(4))
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=r_out, radius2=r_out, depth=dep, matrix=mtx)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    # 6 CNC brushed-aluminum radial spokes + outer rim lug bolts on both top & bottom faces
    for k in range(6):
        ang = math.radians(k * 60.0)
        for sz in (0.0076, -0.0076):
            res = bmesh.ops.create_cube(
                bm, size=1.0,
                matrix=Matrix.Translation((-0.004, 0.0, sz)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((0.017, 0.0, 0.0)) @ Matrix.Diagonal((0.028, 0.0056, 0.0020, 1.0)),
            )
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = 1
        res_p = bmesh.ops.create_cone(
            bm, cap_ends=True, segments=12, radius1=0.0024, radius2=0.0024, depth=0.016,
            matrix=Matrix.Translation((-0.0085 + 0.033 * 1.22 * math.cos(ang), 0.033 * 0.94 * math.sin(ang), 0.0)),
        )
        for v in res_p["verts"]:
            for f in v.link_faces:
                f.material_index = 2
    # TiN brass-gold central bearing collar + stainless steel axle pin spanning upper & lower split limbs
    for r_c, dep_c, cz_c, mi in ((0.0115, 0.0175, 0.0, 2), (0.0056, 0.044, 0.0, 1), (0.0088, 0.0045, 0.021, 2), (0.0088, 0.0045, -0.021, 2)):
        res_ax = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r_c, radius2=r_c, depth=dep_c, matrix=Matrix.Translation((0.0, 0.0, cz_c)))
        for v in res_ax["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    # Subtle pulsing amber-gold cam tension collar (invisible at 0096/0780, pulses with limbs at 0312!)
    res_gl = bmesh.ops.create_cone(bm, cap_ends=False, segments=36, radius1=0.0398, radius2=0.0398, depth=0.0052, matrix=ecc)
    for v in res_gl["verts"]:
        for f in v.link_faces:
            f.material_index = 3
    return _make_mesh(col, name, bm, [mats["anodized_gunmetal"], mats["brushed_aluminum_rail"], mats["spring_steel"], mats["limb_flex_stress_glow"]], parent=parent, smooth=True)


def _yoke_verts(draw: float) -> list[Vector]:
    """Evaluate crossed Dyneema bus/yoke cables strictly inside lower cam bus-track & under-rail cable slide (zero vane tangle)."""
    tx, ty = _limb_tip(draw)
    slide_x = C.lerp(0.285, 0.215, C.clamp(draw, 0.0, 1.0))
    paths = (
        (Vector((tx - 0.008, +ty, -0.016)), Vector((slide_x, -0.004, -0.038)), Vector((tx - 0.008, -ty, -0.016))),
        (Vector((tx - 0.006, +ty, -0.021)), Vector((slide_x + 0.018, +0.004, -0.042)), Vector((tx - 0.006, -ty, -0.021))),
    )
    verts: list[Vector] = []
    up = Vector((0.0, 0.0, 1.0))
    for p0, pm, p1 in paths:
        pts = [p0.lerp(pm, i / 6.0) for i in range(6)] + [pm.lerp(p1, i / 6.0) for i in range(7)]
        for i, p in enumerate(pts):
            tang = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            side = tang.cross(up).normalized()
            for k in range(8):
                a = 2.0 * math.pi * k / 8.0
                verts.append(p + side * (0.0013 * math.cos(a)) + up * (0.0013 * math.sin(a)))
    return verts


def _build_yoke_cables(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Create crossed compound yoke/bus cables with 4 shape keys synced to cam motion."""
    bm = bmesh.new()
    bverts = [bm.verts.new(co) for co in _yoke_verts(0.0)]
    for c in range(2):
        base = c * 13 * 8
        for i in range(12):
            r0, r1 = base + i * 8, base + (i + 1) * 8
            for k in range(8):
                k2 = (k + 1) % 8
                bm.faces.new((bverts[r0 + k], bverts[r1 + k], bverts[r1 + k2], bverts[r0 + k2]))
    obj = _make_mesh(col, "Crossbow_YokeCables", bm, [mats["bowstring_serving"]], parent=parent, smooth=True)
    obj.shape_key_add(name="Basis", from_mix=False)
    for sk_name, dv in SK_STATES:
        sk = obj.shape_key_add(name=sk_name, from_mix=False)
        for idx, co in enumerate(_yoke_verts(dv)):
            sk.data[idx].co = co
    return obj


def _build_tactical_optic(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Build dark matte anodized black/charcoal scope, mount rings, turret caps, rail clamp & hex bolts (ZERO white glare!)."""
    bm, rot_y, rot_x = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "Y"), Matrix.Rotation(math.radians(90.0), 4, "X")
    # Main 48-seg scope tube, sunshade objective bell (+X), ocular diopter ring (-X) & recessed dark optic glass
    for cx, r1, r2, dep, mi in (
        (-0.044, 0.0132, 0.0132, 0.144, 0),
        ( 0.048, 0.0136, 0.0205, 0.046, 0),
        (-0.128, 0.0178, 0.0138, 0.034, 0),
        ( 0.070, 0.0182, 0.0182, 0.003, 2),
    ):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=r1, radius2=r2, depth=dep, matrix=Matrix.Translation((cx, 0.0, 0.056)) @ rot_y)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    # Dark-anodized knurled elevation & windage turret drums with stepped cap collar & central dark dial screw
    for mtx_b, mtx_c in (
        (Matrix.Translation((-0.038, 0.0, 0.073)), Matrix.Translation((-0.038, 0.0, 0.079))),
        (Matrix.Translation((-0.038, -0.0165, 0.056)) @ rot_x, Matrix.Translation((-0.038, -0.0218, 0.056)) @ rot_x),
    ):
        for mtx, r_t, d_t, mi in ((mtx_b, 0.0074, 0.010, 0), (mtx_c, 0.0056, 0.0022, 1), (mtx_c, 0.0022, 0.0028, 2)):
            res = bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r_t, radius2=r_t, depth=d_t, matrix=mtx)
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = mi
    # Dual bolted CNC split scope rings + Picatinny clamp feet + dark-anodized hex-socket cross-bolts (6-sided recess!)
    for rx in (-0.090, 0.006):
        res_ring = bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=0.0168, radius2=0.0168, depth=0.018, matrix=Matrix.Translation((rx, 0.0, 0.056)) @ rot_y)
        res_foot = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((rx, 0.0, 0.036)) @ Matrix.Diagonal((0.018, 0.025, 0.016, 1.0)))
        for res in (res_ring, res_foot):
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = 0
        for cz_b, cy_b in ((0.035, -0.0132), (0.056, -0.0176)):
            for r_h, d_h, dy, segs, mi in ((0.0028, 0.0028, 0.0, 16, 0), (0.0014, 0.0010, -0.0012, 6, 2)):
                res_b = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r_h, radius2=r_h, depth=d_h, matrix=Matrix.Translation((rx, cy_b + dy, cz_b)) @ rot_x)
                for v in res_b["verts"]:
                    for f in v.link_faces:
                        f.material_index = mi
    optic = _make_mesh(col, "Crossbow_Tactical_Optic", bm, [mats["dark_anodized_bolt"], mats["anodized_gunmetal"], mats["tactical_polymer"]], parent=parent, smooth=False)
    for p in optic.data.polygons:
        p.use_smooth = abs(p.normal.x) < 0.85 and abs(p.normal.y) < 0.96
    return optic


def _build_cnc_buttstock(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Build clean matte-anodized CNC buttstock + polymer cheek comb + rubberized recoil buttpad."""
    bm = bmesh.new()
    for pos, dim, rot_y, mi in (
        ((-0.318, 0.0, -0.024), (0.300, 0.028, 0.034), 0.0, 0),
        ((-0.320, 0.0, -0.004), (0.175, 0.034, 0.016), 0.0, 1),
        ((-0.395, 0.0, -0.068), (0.145, 0.024, 0.068), 0.0, 0),
        ((-0.315, 0.0, -0.088), (0.195, 0.018, 0.020), -14.0, 0),
        ((-0.470, 0.0, -0.056), (0.020, 0.036, 0.118), 0.0, 1),
    ):
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Rotation(math.radians(rot_y), 4, "Y") @ Matrix.Diagonal((*dim, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0024, segments=2, affect="EDGES")
    return _make_mesh(col, "Crossbow_CNC_Buttstock", bm, [mats["anodized_gunmetal"], mats["tactical_polymer"]], parent=parent, smooth=False)


def build_cnc_compound_kit(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Build CNC riser + stirrup, animated dual compound cams, yoke cables, tactical optic & clean buttstock."""
    riser = _build_cnc_riser_and_stirrup(col, mats, hero_root)
    cam_l = _build_compound_cam(col, "Crossbow_Cam_L", mats, hero_root)
    cam_r = _build_compound_cam(col, "Crossbow_Cam_R", mats, hero_root)
    yokes = _build_yoke_cables(col, mats, hero_root)
    optic = _build_tactical_optic(col, mats, hero_root)
    buttstock = _build_cnc_buttstock(col, mats, hero_root)
    return {"cnc_riser": riser, "cams": [cam_l, cam_r], "yokes": yokes, "optic": optic, "buttstock": buttstock}


def animate_compound_cams(cams: list[Any], frames: list[int]) -> None:
    """Keyframe dual compound cams cleanly synced to limb tips and draw rotation."""
    for f in frames:
        d = C.draw_progress(float(f))
        tx, ty = _limb_tip(d)
        rot_deg = 132.0 * C.clamp(d, 0.0, 1.0)
        for cam, side in zip(cams, (+1.0, -1.0)):
            cam.location = Vector((tx, side * ty, 0.0))
            cam.rotation_euler = Euler((0.0, 0.0, math.radians(-side * rot_deg)), "XYZ")
            cam.keyframe_insert("location", frame=f)
            cam.keyframe_insert("rotation_euler", frame=f)
