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
    return _make_mesh(col, name, bm, [mats["anodized_gunmetal"], mats["brushed_aluminum_rail"], mats["spring_steel"]], parent=parent, smooth=True)


def _yoke_verts(draw: float) -> list[Vector]:
    """Evaluate crossed Dyneema bus/yoke cables running from lower cam grooves to under-rail cable slide."""
    tx, ty = _limb_tip(draw)
    slide_x = C.lerp(0.245, 0.165, C.clamp(draw, 0.0, 1.0))
    paths = (
        (Vector((tx, +ty, -0.014)), Vector((slide_x, 0.0, -0.034)), Vector((tx, -ty, -0.014))),
        (Vector((tx, +ty, -0.018)), Vector((0.405, -0.032, -0.028)), Vector((tx, -ty, -0.018))),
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
                verts.append(p + side * (0.0014 * math.cos(a)) + up * (0.0014 * math.sin(a)))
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
    """Build sleek CNC rail-mounted tactical red-dot/scope optic with Picatinny rings & turrets."""
    bm, rot_y = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "Y")
    # Main 32-seg optic body, objective bell (+X), ocular bell (-X), and recessed emerald lens
    for cx, r1, r2, dep, mi in (
        (-0.042, 0.0135, 0.0135, 0.140, 0),
        (0.046, 0.0140, 0.0205, 0.042, 0),
        (-0.125, 0.0175, 0.0140, 0.032, 0),
        (0.065, 0.0180, 0.0180, 0.003, 2),
    ):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=r1, radius2=r2, depth=dep, matrix=Matrix.Translation((cx, 0.0, 0.056)) @ rot_y)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    # Elevation & windage adjustment turrets
    res_el = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.0075, radius2=0.0075, depth=0.012, matrix=Matrix.Translation((-0.036, 0.0, 0.072)))
    res_wd = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.0075, radius2=0.0075, depth=0.012, matrix=Matrix.Translation((-0.036, -0.016, 0.056)) @ Matrix.Rotation(math.radians(90.0), 4, "X"))
    for res in (res_el, res_wd):
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1
    # Dual Picatinny mount rings (cleanly above Z=+0.026 so zero trigger cutaway overlap)
    for rx in (-0.088, 0.008):
        res_m = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((rx, 0.0, 0.038)) @ Matrix.Diagonal((0.016, 0.022, 0.022, 1.0)))
        for v in res_m["verts"]:
            for f in v.link_faces:
                f.material_index = 0
    return _make_mesh(col, "Crossbow_Tactical_Optic", bm, [mats["anodized_gunmetal"], mats["brushed_aluminum_rail"], mats["bolt_carbon_shaft"]], parent=parent, smooth=True)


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
