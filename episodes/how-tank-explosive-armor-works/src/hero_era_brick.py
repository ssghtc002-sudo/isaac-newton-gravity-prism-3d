"""hero_era_brick.py — Bolted 15-Brick ERA Array, C-Channel Rails, Seamless RHA, Stencil & 3D Flyers (V2.3, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import hero_era_teststand as TS
import hero_era_vfx_plumes as VP
import studio_animation as SA

SLOPE_RAD = math.radians(30.0)


def _link_mesh(
    name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    *, sharp_cutaway: bool = True,
) -> Any:
    """Append materials BEFORE `bm.to_mesh` (5.3 rule) + EdgeSplit(35deg) & WeightedNormal."""
    me = bpy.data.meshes.new(name)
    for m in mat_list: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = Vector(loc), Euler(rot, "XYZ")
    if parent is not None: obj.parent = parent
    if sharp_cutaway:
        es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.use_edge_angle, es.split_angle = True, math.radians(35.0)
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL"); wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 100, False
    col.objects.link(obj)
    return obj


def _add_beveled_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, bevel: float = 0.0012, segs: int = 2, mat_idx: int = 0) -> None:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    prev_f = set(bm.faces)
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list({e for v in verts for e in v.link_edges}), offset=min(bevel, 0.25 * min(sx, sy, sz)), segments=segs, affect="EDGES", clamp_overlap=True)
    if mat_idx != 0:
        for f in bm.faces:
            if f not in prev_f: f.material_index = mat_idx


def _add_hex_bolt_x(bm: Any, x: float, y: float, z: float, radius: float = 0.0076, depth: float = 0.0046, mat_idx: int = 1) -> None:
    prev_f = set(bm.faces)
    res_w = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=radius * 1.38, radius2=radius * 1.38, depth=depth * 0.28)
    res_h = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=radius, radius2=radius * 0.94, depth=depth)
    rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, z)) @ rot, verts=res_w["verts"])
    bmesh.ops.transform(bm, matrix=Matrix.Translation((x - depth * 0.45, y, z)) @ rot, verts=res_h["verts"])
    if mat_idx != 0:
        for f in bm.faces:
            if f not in prev_f: f.material_index = mat_idx


def _add_c_channel_rail(bm: Any, x_front: float, x_back: float, y0: float, y1: float, z_c: float, mat_idx: int = 1) -> None:
    """Crisp industrial C-channel bolted standoff rail (upper flange + central web + bolted RHA foot)."""
    _add_beveled_box(bm, x_back - 0.009, x_back, y0, y1, z_c - 0.015, z_c + 0.015, bevel=0.0010, mat_idx=mat_idx)
    _add_beveled_box(bm, x_front, x_back - 0.009, y0 + 0.004, y1 - 0.004, z_c - 0.006, z_c + 0.006, bevel=0.0008, mat_idx=mat_idx)
    _add_beveled_box(bm, x_front, x_front + 0.009, y0, y1, z_c - 0.014, z_c + 0.014, bevel=0.0010, mat_idx=mat_idx)
    if (y1 - y0) >= 0.042:
        for sy in (y0 + 0.014, y1 - 0.014):
            _add_hex_bolt_x(bm, x_back - 0.009, sy, z_c, radius=0.0056, depth=0.0042, mat_idx=mat_idx)


def _assign_cut_face_mat(bm: Any, y_thresh: float, *, less_than: bool = True, cut_idx: int = 1) -> None:
    for f in bm.faces:
        cy = f.calc_center_median().y
        f.material_index = cut_idx if ((cy <= y_thresh) if less_than else (cy >= y_thresh)) else 0


def _build_box_obj(name: str, bounds: tuple[float, float, float, float, float, float], mats: list[Any], col: Any, parent: Any, *, bevel: float = 0.0014, segs: int = 2, cut_y: float | None = None, cut_lt: bool = True) -> Any:
    bm = bmesh.new(); _add_beveled_box(bm, *bounds, bevel=bevel, segs=segs)
    if cut_y is not None and len(mats) > 1: _assign_cut_face_mat(bm, cut_y, less_than=cut_lt, cut_idx=1)
    return _link_mesh(name, bm, mats, col, parent=parent)


def _build_full_3d_flyer(name: str, bounds: tuple[float, float, float, float, float, float], is_outer: bool, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """Thick 12mm chamfered 3D steel flyer plate: CARC olive outer + soot-darkened inner edges; charred dark inner cavity plate."""
    x0, x1, y0, y1, z0, z1 = bounds
    bm = bmesh.new(); _add_beveled_box(bm, x0, x1, y0, y1, z0, z1, bevel=0.0018, segs=2)
    xm = 0.5 * (x0 + x1)
    for f in bm.faces:
        c = f.calc_center_median()
        if (is_outer and c.x >= xm) or ((not is_outer) and c.x <= x0 + 0.0016): f.material_index = 2
        elif c.y <= y0 + 0.0024 or c.y >= y1 - 0.0024 or abs(c.z) >= max(abs(z0), abs(z1)) - 0.0030: f.material_index = 1
        else: f.material_index = 0
    outer_m = mats["flyer_plate_outer"] if is_outer else mats["scorch_blackened"]
    edge_m = mats["flyer_plate_sheared_edge"] if is_outer else mats["scorch_blackened"]
    return _link_mesh(name, bm, [outer_m, edge_m, mats["flyer_plate_scorched_inner"]], col, parent=parent)


def _build_casing_frame(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    bm = bmesh.new()
    _add_beveled_box(bm, -0.0218, 0.0260, 0.0598, 0.0650, -0.1260, 0.1260, bevel=0.0010)
    _add_beveled_box(bm, -0.0218, 0.0260, 0.0016, 0.0595, 0.1188, 0.1260, bevel=0.0010)
    _assign_cut_face_mat(bm, 0.0032, less_than=True, cut_idx=1)
    return _link_mesh("Hero_ERA_CasingBack", bm, [mats["era_brick_outer"], mats["era_brick_cut"]], col, parent=parent)


def _load_stencil_font() -> Any:
    ep_root = Path(__file__).resolve().parent.parent
    cands = (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"), ep_root / "subtitles/fonts/DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
    for cand in cands:
        if cand.is_file():
            try: return bpy.data.fonts.load(str(cand), check_existing=True)
            except Exception: continue  # noqa: BLE001
    return None


def _build_stencil_mesh(name: str, text_str: str, mat: Any, col: Any, parent: Any, local_loc: tuple[float, float, float]) -> Any:
    """Razor-flat NON-EMISSIVE matte stencil (`DejaVuSans`, `bevel=0.0`, `extrude=0.15mm` -> crystal-clear `M` dip!)."""
    cu = bpy.data.curves.new(f"{name}_Curve", type="FONT")
    sf = _load_stencil_font()
    if sf is not None: cu.font = sf
    cu.body, cu.size, cu.space_line, cu.space_character, cu.space_word = text_str, 0.0188, 1.30, 1.14, 1.38
    cu.align_x, cu.align_y, cu.extrude, cu.bevel_depth, cu.resolution_u = "CENTER", "CENTER", 0.00015, 0.0, 12
    tmp = bpy.data.objects.new(f"{name}_Tmp", cu); col.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = name; me.materials.append(mat)
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(cu, do_unlink=True)
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.location = parent, Vector(local_loc)
    obj.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(-90.0)), "XYZ")
    obj.visible_shadow = False; col.objects.link(obj)
    return obj


def _build_mounting_lugs_and_bolts(col: Any, parent: Any, front_parent: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Crisp industrial C-channel bolted standoff rails (`y>=0.006`) + 4 corner hex bolts on hero ERA brick."""
    bm_l = bmesh.new()
    for sz in (-0.114, 0.114):
        _add_c_channel_rail(bm_l, 0.0280, 0.1024, 0.0060, 0.0640, sz, mat_idx=0)
    studs = _link_mesh("Hero_ERA_MountStuds", bm_l, [mats["era_brick_bolt"]], col, parent=parent)
    bm_b = bmesh.new()
    for sz in (-0.108, 0.108):
        for sy in (-0.050, 0.050):
            _add_hex_bolt_x(bm_b, -0.0340, sy, sz, radius=0.0076, depth=0.0046, mat_idx=0)
    return studs, _link_mesh("Hero_ERA_HexBolts", bm_b, [mats["era_brick_bolt"]], col, parent=front_parent)


def _build_torn_frame_rails(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Violently blown-out dark scorched ERA cavity backplate + razor-thin peeled charred steel lips (f >= 1002)."""
    bm = bmesh.new()
    # Deep carbon-black scorched cavity backplate seated flush on RHA backing (`x = 0.097..0.102`, ZERO pillow blocks!)
    _add_beveled_box(bm, 0.097, 0.1025, 0.003, 0.066, -0.124, 0.124, bevel=0.0008, segs=1, mat_idx=0)
    # Thin 3.5mm jagged peeled-back dark scorched steel casing flanges framing the blown bay perimeter
    for sgn in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.072, 0.034, sgn * 0.122)) @ Matrix.Rotation(math.radians(sgn * 58.0), 4, "Y") @ Matrix.Diagonal((0.052, 0.064, 0.0038, 1.0)), verts=res["verts"])
        for v in res["verts"]: v.co.x = min(0.102, v.co.x - 0.006 * math.sin(v.co.y * 55.0 + sgn))
    res_s = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0.076, 0.066, 0.0)) @ Matrix.Rotation(math.radians(38.0), 4, "Z") @ Matrix.Diagonal((0.048, 0.0036, 0.210, 1.0)), verts=res_s["verts"])
    for v in res_s["verts"]: v.co.x = min(0.102, v.co.x - 0.006 * math.cos(v.co.z * 38.0))
    for f in bm.faces:
        f.material_index = 1 if f.calc_center_median().x < 0.054 else 0
    obj = _link_mesh("Hero_ERA_TornFrameRails", bm, [mats["scorch_blackened"], mats["flyer_plate_sheared_edge"]], col, parent=parent, sharp_cutaway=False)
    SA.keyframe_visibility(obj, ((1002, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return obj


def _build_array_bricks(col: Any, parent: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """ALL 14 surrounding ERA bricks hardware-detailed: beveled casings, welded end-caps, 4 hex bolts & C-channel rails!"""
    def _add_brick(bm: Any, y0: float, y1: float, cz: float) -> None:
        _add_beveled_box(bm, -0.0315, 0.0265, y0, y1, cz - 0.124, cz + 0.124, bevel=0.0024, segs=2, mat_idx=0)
        # Welded steel end-cap collar lips on top & bottom edges of every ERA casing
        for ez in (cz - 0.122, cz + 0.122):
            _add_beveled_box(bm, -0.0332, -0.0295, y0 + 0.002, y1 - 0.002, ez - 0.005, ez + 0.005, bevel=0.0008, mat_idx=0)
        # Physical corner hex mounting bolts with washers on every brick face!
        w_y = y1 - y0
        bolt_ys = (y0 + 0.015, y1 - 0.015) if w_y > 0.085 else (0.5 * (y0 + y1),)
        for sz in (cz - 0.106, cz + 0.106):
            for sy in bolt_ys:
                _add_hex_bolt_x(bm, -0.0320, sy, sz, radius=0.0072, depth=0.0044, mat_idx=1)
        # Crisp industrial C-channel bolted standoff rails clamping every brick onto RHA backing plate
        for sz in (cz - 0.102, cz + 0.102):
            _add_c_channel_rail(bm, 0.0282, 0.1024, y0 + 0.006, y1 - 0.006, sz, mat_idx=1)

    bm_back, bm_front = bmesh.new(), bmesh.new()
    for cy, cz in ((0.0, 0.268), (0.144, 0.0), (0.144, 0.268), (0.144, -0.268), (0.288, 0.0), (0.288, 0.268), (0.288, -0.268), (0.432, 0.0), (0.432, 0.268), (0.432, -0.268), (0.576, 0.0), (0.576, 0.268), (0.576, -0.268)):
        y0, y1 = (0.003, 0.065) if abs(cy) < 1e-3 else (cy - 0.064, cy + 0.064)
        _add_brick(bm_back, y0, y1, cz)
    for y0, y1, cz in ((-0.065, -0.003, 0.268), (-0.065, -0.003, -0.268), (0.003, 0.065, -0.268)):
        _add_brick(bm_front, y0, y1, cz)
    arr_mats = [mats["era_brick_outer"], mats["era_brick_bolt"]]
    return _link_mesh("Hero_ERA_ArrayBack", bm_back, arr_mats, col, parent=parent), _link_mesh("Hero_ERA_ArrayFront", bm_front, arr_mats, col, parent=parent)


def _add_bend_shape_key(obj: Any, sign: float, bow_m: float = 0.018) -> Any:
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="BlastBend", from_mix=False)
    for v in sk.data:
        zn = v.co.z / 0.115
        v.co.x += sign * (bow_m * (zn * zn) + 0.0025 * math.sin(v.co.z * 55.0 + v.co.y * 40.0))
    sk.value = 0.0
    return sk


def _build_flyer_shear_scar(col: Any, outer_flyer: Any, mats: dict[str, Any]) -> Any:
    """Crisp white-hot glowing jet-gouge scar strip embedded flush along moving outer flyer face (`1188/1410`)."""
    bm = bmesh.new()
    _add_beveled_box(bm, -0.0268, -0.0252, -0.0085, 0.0115, -0.056, 0.056, bevel=0.0005, segs=1)
    obj = _link_mesh("VFX_Flyer_ShearScar", bm, [mats["flyer_shear_scar"]], col, parent=outer_flyer, sharp_cutaway=False)
    obj.visible_shadow = False
    for fr, sz, lz in ((1010, 0.18, 0.00), (1108, 0.55, 0.014), (1188, 0.85, 0.024), (1410, 1.12, 0.036), (1524, 1.15, 0.038)):
        obj.location, obj.scale = Vector((0.0, 0.0, lz)), (1.0, 1.0, sz)
        obj.keyframe_insert("location", frame=fr); obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, ((1012, 1524),), total_frames=C.TOTAL_FRAMES)
    return obj


def _animate_sandwich_and_materials(objs: dict[str, Any], mats: dict[str, Any]) -> None:
    """Animate Beat 2A stencil -> Beat 2B glowing amber core -> Beat 3 twin flyers -> Beat 4 scorched seamless RHA!"""
    cover, front_plate, outer_cap, exp_sh, rear_wall = (
        objs["cutaway_cover"], objs["front_plate"], objs["outer_cap"], objs["explosive_sheet"], objs["rear_wall"],
    )
    outer_fp, inner_fp = objs["outer_flyer"], objs["inner_flyer"]
    outer_cut, inner_cut = objs["outer_flyer_cut"], objs["inner_flyer_cut"]
    f_op, f_cl, f_det = C.EV["cutaway_open"], C.EV["cutaway_close"], C.EV["era_detonate"]

    for f in (479, f_op - 1, f_op + 6, f_op + 15, f_op + 23, f_cl, 1524):
        u_open = C.smoothstep(float(f_op), float(f_op + 23), float(f))
        loc_v = Vector((-0.08 * u_open, 0.0, 0.42 * u_open))
        cover.location = loc_v; front_plate.location = loc_v
        cover.keyframe_insert("location", frame=f); front_plate.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp((cover, front_plate), interp="BEZIER", handle_type="AUTO_CLAMPED")

    SA.keyframe_visibility(front_plate, ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["stencil_hero"], ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["hex_bolts"], ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cover, ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(outer_cap, ((689, 1003),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(rear_wall, ((479, 1003),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["casing_back"], ((479, 1003),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(outer_cut, ((479, f_det - 1),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(inner_cut, ((479, f_det - 1),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(outer_fp, ((f_det, 1524),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(inner_fp, ((f_det, 1524),), total_frames=C.TOTAL_FRAMES)

    sk_out, sk_in = objs["sk_outer"], objs["sk_inner"]
    blast_frames = sorted({f_det - 1, f_det, f_det + 10, f_det + 30, C.EV["flyer_plates_launch"], 1188, 1290, C.EV["copper_jet_chop"], 1410, 1480, f_cl, 1524})
    for f in blast_frames:
        st = C.era_sandwich_and_flyer_state(float(f))
        od, olat, idisp, ilat, u_b = st["outer_disp_m"], st["outer_lat_m"], st["inner_disp_m"], st["inner_lat_m"], st["u_fly"]
        outer_fp.location = Vector((-od, 0.0, olat))
        outer_fp.rotation_euler = Euler((0.0, math.radians(8.5 * u_b), math.radians(-4.5 * u_b)), "XYZ")
        inner_fp.location = Vector((idisp, 0.0, ilat))
        inner_fp.rotation_euler = Euler((0.0, math.radians(-3.5 * u_b), math.radians(2.2 * u_b)), "XYZ")
        sk_out.value, sk_in.value = u_b, u_b * 0.45
        sk_out.keyframe_insert("value", frame=f); sk_in.keyframe_insert("value", frame=f)
        for ob in (outer_fp, inner_fp):
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp((outer_fp, inner_fp), interp="BEZIER", handle_type="AUTO_CLAMPED")

    for f in (479, f_det, f_det + 10, f_det + 24):
        u_c = C.smoothstep(float(f_det + 2), float(f_det + 24), float(f))
        exp_sh.scale = (max(0.05, 1.0 - 0.92 * u_c), 1.0, max(0.05, 1.0 - 0.72 * u_c))
        exp_sh.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(exp_sh, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(exp_sh, ((479, f_det + 22),), total_frames=C.TOTAL_FRAMES)

    # Seamless full-width `rha_front` visible in Beat 2A & Beat 4 (ZERO vertical split crack!), cutaway `rha_back` in Beat 2B/3!
    for ob in (objs["mount_studs"], objs["glacis_nose"], objs["array_back"]):
        SA.keyframe_visibility(ob, ((479, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["rha_back"], ((689, f_cl - 1),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["rha_front"], ((479, 688), (f_cl, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["rha_interior"], ((479, 688), (1525, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["array_front"], ((479, 688), (1525, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)

    def _key_val(mat_key: str, node_name: str, pts: tuple[tuple[int, float], ...]) -> None:
        m = mats.get(mat_key)
        nd = m.node_tree.nodes.get(node_name) if (m and m.use_nodes) else None
        if nd is not None:
            for fr, val in pts:
                nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))

    _key_val("rpg_olive_steel", "Warhead_Pulse", ((1, 0.0), (54, 0.0), (96, 0.0)))
    _key_val("era_brick_outer", "Tile_Pulse", ((1, 0.0), (688, 0.0), (740, 0.0)))
    _key_val("era_brick_outer", "Aftermath_Scorch", ((1, 0.0), (998, 0.0), (1022, 0.85), (1188, 0.95), (1710, 1.00)))
    _key_val("rha_main_hull", "Aftermath_Scorch", ((1, 0.0), (998, 0.0), (1025, 0.70), (1188, 0.96), (1410, 0.98), (1525, 1.00), (1710, 1.00)))
    _key_val("era_explosive_filler", "Explosive_Glow", (
        (1, 0.0), (688, 0.0), (725, 1.40), (780, 1.75), (825, 1.90), (890, 1.25), (950, 0.85), (f_det, 5.40), (f_det + 18, 0.0),
    ))
    _key_val("flyer_plate_outer", "Flyer_Pulse", ((1, 0.0), (1080, 0.0), (1188, 0.0), (1410, 0.0), (1524, 0.0)))
    _key_val("flyer_plate_sheared_edge", "Shear_Heat_Glow", (
        (1, 0.0), (945, 0.0), (C.EV["outer_plate_pierce"] + 6, 1.4), (f_det, 3.6),
        (C.EV["flyer_plates_launch"], 0.85), (1188, 0.55), (1410, 0.30), (1524, 0.0),
    ))
    _key_val("rha_splash", "Splash_Rim_Heat", ((269, 0.0), (318, 1.0), (C.EV["ordinary_armor_pierce"] + 8, 4.2), (360, 3.6), (420, 2.2), (478, 1.0)))
    _key_val("rha_bore_haz", "Splash_Rim_Heat", ((269, 0.0), (322, 0.4), (360, 0.9), (440, 0.3)))


def build_hero_era_brick(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build V2.5 bolted 15-brick CARC olive ERA array, C-channel rails, seamless RHA, crisp stencil & 3D flyers."""
    rig_root = bpy.data.objects.new("Hero_ERA_Rig_Root", None)
    rig_root.empty_display_type, rig_root.empty_display_size = "PLAIN_AXES", 0.08
    rig_root.location, rig_root.rotation_euler = Vector(C.ERA_BRICK_CENTER), Euler((0.0, SLOPE_RAD, 0.0), "XYZ")
    col.objects.link(rig_root)

    casing_back = _build_casing_frame(col, rig_root, mats)
    front_plate = _build_box_obj("Hero_ERA_FrontPlateFull", (-0.0332, -0.0268, -0.0648, 0.0648, -0.1258, 0.1258), [mats["era_brick_outer"]], col, rig_root, bevel=0.0018, segs=3)
    outer_cap = _build_box_obj("Hero_ERA_OuterCasingCap", (-0.0320, -0.0268, 0.0016, 0.0650, -0.1260, 0.1260), [mats["era_brick_outer"], mats["era_brick_cut"]], col, rig_root, bevel=0.0012, cut_y=0.0032)
    rear_wall = _build_box_obj("Hero_ERA_RearCasingWall", (0.0155, 0.0215, 0.0016, 0.0580, -0.1090, 0.1090), [mats["era_brick_outer"], mats["era_brick_cut"]], col, rig_root, bevel=0.0010, cut_y=0.0030)
    cutaway_cover = _build_box_obj("Hero_ERA_CutawayCover", (-0.0264, 0.0260, -0.0650, -0.0016, -0.1260, 0.1260), [mats["era_brick_outer"], mats["era_brick_cut"]], col, rig_root, bevel=0.0014, cut_y=-0.0032, cut_lt=False)

    outer_flyer_cut = _build_box_obj("Hero_ERA_OuterFlyerCut", (-0.0255, -0.0135, 0.0016, 0.0580, -0.1140, 0.1140), [mats["flyer_plate_outer"], mats["flyer_plate_sheared_edge"]], col, rig_root, bevel=0.0014, cut_y=0.0032)
    inner_flyer_cut = _build_box_obj("Hero_ERA_InnerFlyerCut", (-0.0016, 0.0104, 0.0016, 0.0580, -0.1100, 0.1100), [mats["flyer_plate_outer"], mats["flyer_plate_sheared_edge"]], col, rig_root, bevel=0.0014, cut_y=0.0032)
    outer_flyer = _build_full_3d_flyer("Hero_ERA_OuterFlyerPlate", (-0.0255, -0.0135, -0.0520, 0.0580, -0.1140, 0.1140), True, mats, col, rig_root)
    inner_flyer = _build_full_3d_flyer("Hero_ERA_InnerFlyerPlate", (-0.0016, 0.0104, -0.0010, 0.0580, -0.1060, 0.1060), False, mats, col, rig_root)
    sk_outer, sk_inner = _add_bend_shape_key(outer_flyer, -1.0, 0.018), _add_bend_shape_key(inner_flyer, 1.0, 0.005)
    shear_scar = _build_flyer_shear_scar(col, outer_flyer, mats)
    explosive_sheet = _build_box_obj("Hero_ERA_ExplosiveSheet", (-0.0122, -0.0030, 0.0018, 0.0575, -0.1125, 0.1125), [mats["era_explosive_filler"]], col, rig_root, bevel=0.0006)

    stencil_hero = _build_stencil_mesh("Hero_ERA_BrandStencil", "ERA //\nGOYAL S MO", mats["stencil_brand"], col, front_plate, C.BRAND_LOCAL_OFFSET)
    mount_studs, hex_bolts = _build_mounting_lugs_and_bolts(col, rig_root, front_plate, mats)
    torn_rails = _build_torn_frame_rails(col, rig_root, mats)
    blown_payoff = VP.build_blown_tile_payoff(col, rig_root, mats)

    rha_back = _build_box_obj("Hero_RHA_MainHull_Back", (0.105, 0.185, 0.002, 0.760, -0.560, 0.560), [mats["rha_main_hull"], mats["rha_cut"]], col, rig_root, bevel=0.0035, segs=3, cut_y=0.0040)
    rha_front = _build_box_obj("Hero_RHA_MainHull_FrontHalf", (0.105, 0.185, -0.540, 0.760, -0.560, 0.560), [mats["rha_main_hull"], mats["rha_cut"]], col, rig_root, bevel=0.0035, segs=3)
    # Tucked strictly between the welded rear A-frame I-beams (`y=0.12` and `y=0.58`) -> 0 BVH overlap!
    rha_interior = _build_box_obj("Hero_RHA_InteriorBack", (0.190, 0.340, 0.190, 0.510, -0.500, 0.500), [mats["tank_interior_dark"]], col, rig_root, bevel=0.0040)
    glacis_nose = TS.build_structural_test_stand(col, mats)
    array_back, array_front = _build_array_bricks(col, rig_root, mats)
    ordinary = TS.build_ordinary_steel_cutaway(col, mats)

    objs = {
        "rig_root": rig_root, "casing_back": casing_back, "front_plate": front_plate, "outer_cap": outer_cap,
        "rear_wall": rear_wall, "cutaway_cover": cutaway_cover, "outer_flyer": outer_flyer, "inner_flyer": inner_flyer,
        "outer_flyer_cut": outer_flyer_cut, "inner_flyer_cut": inner_flyer_cut, "explosive_sheet": explosive_sheet,
        "sk_outer": sk_outer, "sk_inner": sk_inner, "shear_scar": shear_scar, "stencil_hero": stencil_hero,
        "mount_studs": mount_studs, "hex_bolts": hex_bolts, "torn_rails": torn_rails, "blown_payoff": blown_payoff,
        "rha_back": rha_back, "rha_front": rha_front, "rha_interior": rha_interior, "glacis_nose": glacis_nose,
        "array_back": array_back, "array_front": array_front, "ordinary": ordinary,
    }
    _animate_sandwich_and_materials(objs, mats)
    return objs
