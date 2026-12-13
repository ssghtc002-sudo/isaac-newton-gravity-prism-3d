"""hero_mg_body.py — Solid CNC M240B Cutaway Receiver, Feed Cover/S-Cam, Gas Port/Regulator, Polymer Grip & Tripod (<= 340 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
if str(_EP_SRC) not in sys.path:
    sys.path.insert(0, str(_EP_SRC))

import mg_contract as C  # noqa: E402

# Tripod legs, pintle & traverse bar ONLY (PURGED Cube.044..049 rusty ammo-box block above rail!)
_TRIPOD_KEEP = {"Cube.005", "Cube.008", "Cube.015", "Cube.016", "Cube.017", "Cube.018", "Cube.019"}


def _set_smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _link_obj(col: Any, obj: Any, parent: Any | None = None, cnc_wn: bool = False) -> Any:
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if cnc_wn and obj.type == "MESH":
        mod = obj.modifiers.new("WN", "WEIGHTED_NORMAL")
        mod.weight, mod.keep_sharp = 100, False
    return obj


def _make_box_obj(
    name: str, b0: tuple[float, float, float], b1: tuple[float, float, float],
    mat_outer: Any, col: Any, parent: Any | None = None, bevel_w: float = 0.0012,
    mat_cut: Any | None = None, cut_pred: Any | None = None,
) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_outer)
    if mat_cut is not None:
        mesh.materials.append(mat_cut)
    bm = bmesh.new()
    cx, cy, cz = 0.5 * (b0[0] + b1[0]), 0.5 * (b0[1] + b1[1]), 0.5 * (b0[2] + b1[2])
    xf = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((b1[0] - b0[0], b1[1] - b0[1], b1[2] - b0[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in bm.faces:
        f.material_index = 1 if (mat_cut is not None and cut_pred is not None and cut_pred(f)) else 0
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    return _link_obj(col, bpy.data.objects.new(name, mesh), parent, cnc_wn=True)


def _make_cyl(
    name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], radius: float,
    mat: Any, col: Any, segs: int = 32, parent: Any | None = None, r2: float | None = None,
) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    xf = Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius,
                          radius2=radius if r2 is None else r2, depth=max(1e-4, dv.length), matrix=xf)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    return _link_obj(col, bpy.data.objects.new(name, mesh), parent, cnc_wn=True)


def _make_cutaway_tube_x(
    name: str, x0: float, x1: float, r_in: float, r_out: float,
    ang_start_deg: float, ang_end_deg: float, mat_outer: Any, mat_cut: Any,
    col: Any, y: float = 0.0, z: float = 0.0, segs: int = 44, rings: int = 10,
    parent: Any | None = None, mat_bore: Any | None = None, bevel_cap: float = 0.0,
) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_outer)
    mesh.materials.append(mat_cut)
    mesh.materials.append(mat_bore if mat_bore is not None else mat_outer)
    bm = bmesh.new()
    a0, a1 = math.radians(ang_start_deg), math.radians(ang_end_deg)
    grid_out, grid_in = [], []
    for ri in range(rings + 1):
        xv = x0 + (x1 - x0) * (ri / float(rings))
        ro_row, ri_row = [], []
        for si in range(segs + 1):
            ang = a0 + (a1 - a0) * (si / float(segs))
            ca, sa = math.cos(ang), math.sin(ang)
            ro_row.append(bm.verts.new((xv, y + r_out * ca, z + r_out * sa)))
            ri_row.append(bm.verts.new((xv, y + r_in * ca, z + r_in * sa)))
        grid_out.append(ro_row)
        grid_in.append(ri_row)
    for ri in range(rings):
        for si in range(segs):
            bm.faces.new((grid_out[ri][si], grid_out[ri + 1][si], grid_out[ri + 1][si + 1], grid_out[ri][si + 1])).material_index = 0
            bm.faces.new((grid_in[ri][si + 1], grid_in[ri + 1][si + 1], grid_in[ri + 1][si], grid_in[ri][si])).material_index = 2
        bm.faces.new((grid_in[ri][0], grid_in[ri + 1][0], grid_out[ri + 1][0], grid_out[ri][0])).material_index = 1
        bm.faces.new((grid_out[ri][segs], grid_out[ri + 1][segs], grid_in[ri + 1][segs], grid_in[ri][segs])).material_index = 1
    for si in range(segs):
        bm.faces.new((grid_out[0][si], grid_out[0][si + 1], grid_in[0][si + 1], grid_in[0][si])).material_index = 1
        bm.faces.new((grid_in[rings][si], grid_in[rings][si + 1], grid_out[rings][si + 1], grid_out[rings][si])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bevel_cap > 0.0:
        sharp_e = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.7]
        if sharp_e:
            bmesh.ops.bevel(bm, geom=sharp_e, offset=bevel_cap, segments=2, affect="EDGES", clamp_overlap=True)
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    return _link_obj(col, bpy.data.objects.new(name, mesh), parent, cnc_wn=True)


def _build_ergonomic_pistol_grip(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Sculpt contoured 18°-raked M240B ergonomic polymer pistol grip (finger swell, beaver-tail, flared butt)."""
    mesh = bpy.data.meshes.new("MG_PistolGrip_Polymer")
    mesh.materials.append(mats["polymer_grip"])
    bm = bmesh.new()
    slices = (
        (-0.150, -0.068, 0.024, 0.0145), (-0.153, -0.078, 0.020, 0.0135), (-0.157, -0.092, 0.022, 0.0150),
        (-0.161, -0.108, 0.023, 0.0160), (-0.165, -0.124, 0.022, 0.0155), (-0.170, -0.140, 0.023, 0.0152),
        (-0.175, -0.156, 0.025, 0.0158), (-0.178, -0.166, 0.027, 0.0165),
    )
    segs, rings = 20, []
    for cx, cz, rx, ry in slices:
        ring = []
        for s in range(segs):
            a = math.tau * (s / float(segs))
            ca, sa = math.cos(a), math.sin(a)
            r_mod = 1.0 + 0.08 * max(0.0, ca) * math.sin(cz * 145.0)
            ring.append(bm.verts.new((cx + rx * ca * r_mod, ry * sa * (0.92 + 0.08 * ca), cz)))
        rings.append(ring)
    for ri in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[ri][s], rings[ri][sn], rings[ri + 1][sn], rings[ri + 1][s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    _set_smooth(mesh)
    return _link_obj(col, bpy.data.objects.new("MG_PistolGrip_Polymer", mesh), parent)


def _import_tripod_subparts(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    glb = _EP_ASSETS / "browning_m2_tripod.glb"
    if not glb.exists():
        return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imported, kept = [o for o in bpy.data.objects if o not in before], []
    xf_w = Matrix.Translation((C.MOUNT_PIVOT_X + 0.055, 0.0, C.DECK_Z)) @ Matrix.Diagonal((0.90, 0.86, 0.99, 1.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z")
    for obj in imported:
        if obj.type == "MESH" and obj.name in _TRIPOD_KEEP:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.transform(bm, matrix=xf_w @ obj.matrix_world, verts=bm.verts)
            nm = bpy.data.meshes.new(f"MG_Tripod_{obj.name}")
            nm.materials.append(mats["gunmetal"])
            for f in bm.faces:
                f.material_index = 0
            bm.to_mesh(nm)
            bm.free()
            _set_smooth(nm)
            kept.append(_link_obj(col, bpy.data.objects.new(f"MG_Tripod_{obj.name}", nm), parent))
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    return kept


def _import_sculpted_buttstock(col: Any, mats: dict[str, Any], parent: Any) -> Any | None:
    glb = _EP_ASSETS / "military_beltfed_mg.glb"
    if not glb.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    imported = [o for o in bpy.data.objects if o not in before]
    stock_obj, src_meshes = None, [o for o in imported if o.type == "MESH"]
    if src_meshes:
        src = src_meshes[0]
        xf = Matrix.Translation((0.025, 0.0, -0.175)) @ Matrix.Diagonal((0.94, 0.88, 0.92, 1.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Z")
        bm = bmesh.new()
        bm.from_mesh(src.data)
        bmesh.ops.transform(bm, matrix=xf @ src.matrix_world, verts=bm.verts)
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                               plane_co=(C.RECEIVER_REAR_X - 0.002, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0), clear_outer=True)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        nm = bpy.data.meshes.new("MG_Buttstock_GLB")
        nm.materials.append(mats["polymer_grip"])
        for f in bm.faces:
            f.material_index = 0
        bm.to_mesh(nm)
        bm.free()
        _set_smooth(nm)
        stock_obj = _link_obj(col, bpy.data.objects.new("MG_Buttstock_GLB", nm), parent)
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    return stock_obj


def _build_feed_tray_and_cover(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """CNC M240B feed tray, dark-gunmetal milled cutaway top-cover shell, recessed dark S-cam slot & Picatinny rail."""
    parts: list[Any] = []
    g, cut, st, dk = mats["gunmetal"], mats["receiver_cut"], mats["steel_machined"], mats["link_dark"]
    parts.append(_make_box_obj("MG_FeedTray_Plate", (0.012, -0.024, 0.019), (0.102, 0.068, 0.024), st, col, parent,
                               bevel_w=0.0008, mat_cut=cut, cut_pred=lambda f: f.normal.y < -0.8))
    parts.append(_make_box_obj("MG_FeedTray_RearGuide", (0.010, -0.022, 0.023), (0.020, 0.064, 0.036), g, col, parent, bevel_w=0.0008))
    parts.append(_make_box_obj("MG_FeedTray_FrontGuide", (0.094, -0.022, 0.023), (0.104, 0.064, 0.036), g, col, parent, bevel_w=0.0008))
    parts.append(_make_box_obj("MG_FeedCover_Rear", (-0.194, -0.026, 0.056), (0.008, 0.044, 0.069), g, col, parent,
                               mat_cut=cut, cut_pred=lambda f: f.normal.x > 0.8 or f.normal.y < -0.8))
    # Milled CNC cutaway window in top-cover shell across X=0.014..0.104 (Y=+0.016..+0.024) so feed lever & S-cam roller are unobstructed!
    parts.append(_make_box_obj("MG_FeedCover_ShellTop_Rear", (0.006, -0.024, 0.061), (0.014, 0.024, 0.069), g, col, parent,
                               mat_cut=cut, cut_pred=lambda f: f.normal.y < -0.8 or f.normal.x > 0.8))
    parts.append(_make_box_obj("MG_FeedCover_ShellTop", (0.014, 0.016, 0.061), (0.104, 0.024, 0.069), g, col, parent,
                               mat_cut=cut, cut_pred=lambda f: f.normal.y < -0.8))
    parts.append(_make_box_obj("MG_FeedCover_ShellTop_Front", (0.104, -0.024, 0.061), (0.124, 0.024, 0.069), g, col, parent,
                               mat_cut=cut, cut_pred=lambda f: f.normal.y < -0.8 or f.normal.x < -0.8))
    parts.append(_make_box_obj("MG_FeedCover_FrontBrow", (0.104, -0.024, 0.050), (0.130, 0.032, 0.069), g, col, parent,
                               mat_cut=cut, cut_pred=lambda f: f.normal.y < -0.8))
    parts.append(_make_cyl("MG_FeedCover_HingePin", (0.126, -0.030, 0.062), (0.126, 0.038, 0.062), 0.0052, g, col, segs=22, parent=parent))
    # Recessed +Y rear S-cam guide rail visible behind cutaway window (milled open on -Y/top so lever & roller are 100% unobstructed!)
    s_pts = ((0.018, 0.018), (0.036, 0.017), (0.056, 0.014), (0.076, 0.012), (0.092, 0.011))
    for i in range(len(s_pts) - 1):
        (x0, y0), (x1, y1) = s_pts[i], s_pts[i + 1]
        parts.append(_make_cyl(f"MG_SCamWall_A_{i}", (x0, y0 + 0.0045, 0.0592), (x1, y1 + 0.0045, 0.0592), 0.0022, dk, col, segs=10, parent=parent))
    parts.append(_make_box_obj("MG_Picatinny_BaseRear", (-0.184, -0.012, 0.068), (0.004, 0.032, 0.073), g, col, parent, bevel_w=0.0005))
    for i in range(9):
        rx = -0.178 + i * 0.020
        parts.append(_make_box_obj(f"MG_Picatinny_{i:02d}", (rx, -0.015, 0.072), (rx + 0.011, 0.035, 0.079), g, col, parent, bevel_w=0.0005))
    return parts


def _build_receiver_cnc(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Solid CNC-machined MG-240 receiver walls, guide rails, ribs, trunnion pocket & dark parkerized hex fasteners."""
    parts: list[Any] = []
    g, cut, st, dk = mats["gunmetal"], mats["receiver_cut"], mats["steel_machined"], mats["link_dark"]
    box_specs = (
        ("MG_Recv_BackWall_Rear", (-0.202, 0.034, -0.058), (0.010, 0.044, 0.056), lambda f: f.normal.x > 0.8 and f.calc_center_median().z > 0.018),
        ("MG_Recv_BackWall_UnderFeed", (0.010, 0.034, -0.058), (0.102, 0.044, 0.019), lambda f: f.normal.z > 0.8),
        ("MG_Recv_BackWall_Front", (0.102, 0.034, -0.058), (0.162, 0.044, 0.056), lambda f: f.normal.x < -0.8 and f.calc_center_median().z > 0.018),
        ("MG_Recv_RearBulkhead", (-0.204, 0.018, -0.058), (-0.168, 0.044, 0.056), lambda f: f.normal.y < -0.8),
        ("MG_Recv_FrontTrunnion", (0.130, 0.018, -0.058), (0.168, 0.044, 0.056), lambda f: f.normal.y < -0.8),
        ("MG_Recv_FloorRearLeft", (-0.202, -0.044, -0.058), (-0.165, 0.044, -0.046), lambda f: f.normal.x > 0.8),
        ("MG_Recv_FloorSearBack", (-0.165, 0.012, -0.058), (-0.095, 0.044, -0.046), lambda f: f.normal.y < -0.8),
        ("MG_Recv_FloorMid", (-0.095, -0.044, -0.058), (0.008, 0.044, -0.046), lambda f: f.normal.x < -0.8),
        ("MG_Recv_FloorFront", (0.062, -0.044, -0.058), (0.164, 0.044, -0.046), None),
        ("MG_Recv_TopRailRear", (-0.172, -0.044, 0.036), (0.008, -0.034, 0.056), lambda f: f.normal.z < -0.8 or f.normal.x > 0.8),
        ("MG_Recv_TopRailFront", (0.104, -0.044, 0.036), (0.144, -0.034, 0.056), lambda f: f.normal.z < -0.8 or f.normal.x < -0.8),
        ("MG_Recv_LowerSkirt", (-0.092, -0.044, -0.058), (0.034, -0.034, -0.036), lambda f: f.normal.z > 0.8 or f.normal.x < -0.8),
        ("MG_Recv_LowerFrontSkirt", (0.060, -0.044, -0.058), (0.134, -0.034, -0.036), lambda f: f.normal.z > 0.8 or f.normal.x < -0.8),
        ("MG_TriggerHousing", (-0.174, -0.020, -0.074), (-0.072, 0.020, -0.061), None),
        ("MG_TripodMountLug", (0.010, -0.032, -0.088), (0.095, 0.032, -0.054), None),
    )
    for nm, b0, b1, pred in box_specs:
        parts.append(_make_box_obj(nm, b0, b1, g, col, parent, mat_cut=(cut if pred else None), cut_pred=pred))
    # 3D machined upper/lower bolt guide rails, structural receiver ribs & recessed barrel-trunnion lug pocket
    parts.append(_make_box_obj("MG_GuideRail_Upper", (-0.168, 0.021, 0.014), (0.062, 0.035, 0.020), st, col, parent, bevel_w=0.0007))
    parts.append(_make_box_obj("MG_GuideRail_Lower", (-0.168, 0.021, -0.026), (0.132, 0.035, -0.020), st, col, parent, bevel_w=0.0007))
    for ri, rx in enumerate((-0.142, -0.078, -0.014, 0.114)):
        parts.append(_make_box_obj(f"MG_Recv_Rib_{ri}", (rx - 0.004, 0.028, -0.046), (rx + 0.004, 0.035, 0.018 if rx < 0.08 else 0.048), g, col, parent, bevel_w=0.0005))
    parts.append(_make_box_obj("MG_Trunnion_Pocket", (0.064, 0.022, -0.028), (0.132, 0.035, 0.024), dk, col, parent, bevel_w=0.0008))
    parts.append(_make_box_obj("MG_Trunnion_LockLug", (0.054, 0.016, 0.006), (0.066, 0.034, 0.016), st, col, parent, bevel_w=0.0006))
    parts.extend(_build_feed_tray_and_cover(col, mats, parent))
    parts.append(_make_cyl("MG_TriggerGuard_Front", (-0.076, 0.0, -0.068), (-0.082, 0.0, -0.104), 0.0045, g, col, segs=16, parent=parent))
    parts.append(_make_cyl("MG_TriggerGuard_Bot", (-0.082, 0.0, -0.104), (-0.142, 0.0, -0.108), 0.0045, g, col, segs=16, parent=parent))
    parts.append(_build_ergonomic_pistol_grip(col, mats, parent))
    # Dark parkerized flush hex fasteners on outer rail & inner backwall (ZERO bright white balls!)
    for i, px in enumerate((-0.160, -0.128, -0.088, -0.048, -0.008, 0.122)):
        parts.append(_make_cyl(f"MG_HexFastener_{i}", (px, -0.0448, 0.046), (px, -0.0422, 0.046), 0.0028, dk, col, segs=6, parent=parent))
    for i, (px, pz) in enumerate(((-0.155, 0.032), (-0.095, 0.032), (-0.035, 0.032), (-0.115, -0.036), (0.028, -0.036), (0.118, -0.036))):
        parts.append(_make_cyl(f"MG_InnerHexBolt_{i}", (px, 0.0315, pz), (px, 0.0345, pz), 0.0030, dk, col, segs=6, parent=parent))
    return parts


def _build_barrel_and_gas_system(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """CNC-sectioned thermal barrel, dark soot-stained gas-port channel, low-profile front sight & 4-prong flash hider."""
    parts: list[Any] = []
    g, cut, st, hot, dk = mats["gunmetal"], mats["receiver_cut"], mats["steel_machined"], mats["barrel_hot"], mats["link_dark"]
    parts.append(_make_cutaway_tube_x("MG_Chamber_Cutaway", C.CHAMBER_REAR_X, C.CHAMBER_FRONT_X, 0.0062, 0.0225, -40.0, 138.0, hot, cut, col, segs=44, rings=10, parent=parent, mat_bore=hot, bevel_cap=0.0006))
    parts.append(_make_cutaway_tube_x("MG_Barrel_Cutaway_Rear", C.BARREL_START_X, 0.320, C.BARREL_BORE_R, C.BARREL_OUTER_R, -40.0, 138.0, hot, cut, col, segs=44, rings=12, parent=parent, mat_bore=hot))
    parts.append(_make_cutaway_tube_x("MG_Barrel_Cutaway_Front", 0.320, 0.560, C.BARREL_BORE_R, C.BARREL_OUTER_R, -40.0, 138.0, g, cut, col, segs=44, rings=12, parent=parent, mat_bore=st))
    parts.append(_make_cutaway_tube_x("MG_Barrel_FrontFull", 0.560, C.BARREL_END_X, C.BARREL_BORE_R, C.BARREL_OUTER_R, 0.0, 360.0, g, cut, col, segs=40, rings=8, parent=parent, mat_bore=st))
    for idx, fx in enumerate((0.175, 0.192, 0.209, 0.226, 0.243)):
        parts.append(_make_cutaway_tube_x(f"MG_BarrelFin_{idx}", fx, fx + 0.008, C.BARREL_OUTER_R - 0.001, 0.021, -40.0, 138.0, hot, cut, col, segs=36, rings=2, parent=parent))
    parts.append(_make_cutaway_tube_x("MG_FlashHider_Collar", C.BARREL_END_X, C.BARREL_END_X + 0.016, 0.0062, 0.0142, 0.0, 360.0, g, cut, col, segs=32, rings=2, parent=parent))
    for pi, deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        parts.append(_make_cutaway_tube_x(f"MG_FlashProng_{pi}", C.BARREL_END_X + 0.015, C.MUZZLE_X, 0.0072, 0.0135, deg - 16.0, deg + 16.0, g, cut, col, segs=8, rings=2, parent=parent))
    # Authentic low-profile M240B front sight (Z=0.012..0.042: slim dark base, open protective ears, thin center post)
    parts.append(_make_box_obj("MG_FrontSightBase", (0.684, -0.0075, 0.012), (0.712, 0.0075, 0.025), g, col, parent, bevel_w=0.0008))
    parts.append(_make_box_obj("MG_FrontSightEar_L", (0.690, -0.0075, 0.024), (0.706, -0.0050, 0.042), g, col, parent, bevel_w=0.0005))
    parts.append(_make_box_obj("MG_FrontSightEar_R", (0.690, 0.0050, 0.024), (0.706, 0.0075, 0.042), g, col, parent, bevel_w=0.0005))
    parts.append(_make_cyl("MG_FrontSightPost", (0.698, 0.0, 0.024), (0.698, 0.0, 0.039), 0.0014, dk, col, segs=12, parent=parent))
    gx, gz = C.GAS_PORT_X, C.GAS_TUBE_Z
    # Dark soot-stained gunmetal/link_dark gas-port backwall & channel interior so fiery jet pops with deep contrast
    parts.append(_make_box_obj("MG_GasBlock_Rear", (gx - 0.024, -0.002, gz - 0.018), (gx - 0.005, 0.020, 0.018), g, col, parent, mat_cut=dk, cut_pred=lambda f: f.normal.x > 0.8 or f.normal.y < -0.8))
    parts.append(_make_box_obj("MG_GasBlock_Front", (gx + 0.005, -0.002, gz - 0.018), (gx + 0.026, 0.020, 0.018), g, col, parent, mat_cut=dk, cut_pred=lambda f: f.normal.x < -0.8 or f.normal.y < -0.8))
    parts.append(_make_box_obj("MG_GasBlock_PortBack", (gx - 0.006, 0.004, gz - 0.018), (gx + 0.006, 0.020, 0.018), dk, col, parent))
    parts.append(_make_cyl("MG_GasBlock_FrontCollar", (gx + 0.016, 0.0, gz), (gx + 0.032, 0.0, gz), 0.0165, g, col, segs=32, parent=parent))
    parts.append(_make_cyl("MG_GasReg_Body", (gx + 0.032, 0.0, gz), (gx + 0.056, 0.0, gz), 0.0118, g, col, segs=28, parent=parent))
    parts.append(_make_cyl("MG_GasReg_HexCap", (gx + 0.055, 0.0, gz), (gx + 0.064, 0.0, gz), 0.0092, st, col, segs=6, parent=parent))
    for ri, rx in enumerate((gx + 0.037, gx + 0.044, gx + 0.051)):
        parts.append(_make_cyl(f"MG_GasReg_Rib_{ri}", (rx - 0.0014, 0.0, gz), (rx + 0.0014, 0.0, gz), 0.0130, g, col, segs=24, parent=parent))
    parts.append(_make_cutaway_tube_x("MG_GasCylinder_Cut", 0.160, gx + 0.016, 0.0108, 0.0155, -40.0, 138.0, g, cut, col, z=gz, segs=36, rings=12, parent=parent, mat_bore=dk))
    parts.append(_make_box_obj("MG_Handguard_Back", (0.164, 0.014, -0.054), (0.440, 0.034, -0.006), g, col, parent))
    return parts


def _build_branding_stencil(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    plate_x, plate_y, plate_z = C.BRANDING_PLATE_POS
    _make_box_obj("MG_BrandPlate_Base", (-0.088, -0.0454, -0.0545), (0.032, -0.0432, -0.0395), mats["gunmetal"], col, parent, bevel_w=0.0007)
    fc = bpy.data.curves.new(name="MG_BrandText_Curve", type="FONT")
    fc.body, fc.size, fc.space_character = C.BRANDING_TEXT, 0.0082, 1.06
    fc.align_x, fc.align_y = "CENTER", "CENTER"
    fc.extrude, fc.bevel_depth, fc.bevel_resolution = 0.0008, 0.00018, 2
    fc.materials.append(mats["stencil_brand"])
    obj = bpy.data.objects.new("MG_BrandText_3D", fc)
    obj.location, obj.rotation_euler = (plate_x, plate_y - 0.0008, plate_z), (math.pi * 0.5, 0.0, 0.0)
    return _link_obj(col, obj, parent)


def build_mg_body(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full MG-240 exterior: steel tripod, polymer stock/grip, CNC receiver, feed cover/S-cam & barrel/gas."""
    root = local_roots.get("hero") or bpy.data.objects.new("MG_Body_Root", None)
    if root.name not in col.objects:
        col.objects.link(root)
    tripod, stock = _import_tripod_subparts(col, mats, root), _import_sculpted_buttstock(col, mats, root)
    receiver, barrel, brand = _build_receiver_cnc(col, mats, root), _build_barrel_and_gas_system(col, mats, root), _build_branding_stencil(col, mats, root)
    print(f"[hero_mg_body] Built tripod({len(tripod)}), stock({'GLB' if stock else 'none'}), receiver({len(receiver)}), barrel({len(barrel)}).", flush=True)
    return {"root": root, "tripod": tripod, "stock": stock, "receiver": receiver, "barrel": barrel, "brand": brand}
