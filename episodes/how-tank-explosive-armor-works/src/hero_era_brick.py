"""hero_era_brick.py — Sloped Kontakt-5 ERA Bricks, Bolt-Free Stencil & 3D Twin Steel Flyers (V2.2, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import hero_era_teststand as TS
import studio_animation as SA

SLOPE_RAD = math.radians(30.0)  # Local -X normal = (-0.866, 0, +0.500), 60 deg obliquity to +X jet


def _link_mesh(
    name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    *, sharp_cutaway: bool = True,
) -> Any:
    """Append materials BEFORE `bm.to_mesh` (5.3 rule) + EdgeSplit(35deg) & WeightedNormal."""
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = Vector(loc), Euler(rot, "XYZ")
    if parent is not None:
        obj.parent = parent
    if sharp_cutaway:
        es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle = True, math.radians(35.0)
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 100, False
    col.objects.link(obj)
    return obj


def _add_beveled_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, bevel: float = 0.0012, segs: int = 2, mat_idx: int = 0) -> None:
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    prev_n = len(bm.faces)
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list({e for v in verts for e in v.link_edges}), offset=min(bevel, 0.25 * min(sx, sy, sz)), segments=segs, affect="EDGES", clamp_overlap=True)
    if mat_idx != 0:
        for f in bm.faces[prev_n:]:
            f.material_index = mat_idx


def _assign_cut_face_mat(bm: Any, y_thresh: float, *, less_than: bool = True, cut_idx: int = 1) -> None:
    for f in bm.faces:
        cy = f.calc_center_median().y
        f.material_index = cut_idx if ((cy <= y_thresh) if less_than else (cy >= y_thresh)) else 0


def _build_box_obj(name: str, bounds: tuple[float, float, float, float, float, float], mats: list[Any], col: Any, parent: Any, *, bevel: float = 0.0014, cut_y: float | None = None, cut_lt: bool = True) -> Any:
    bm = bmesh.new()
    _add_beveled_box(bm, *bounds, bevel=bevel, segs=2)
    if cut_y is not None and len(mats) > 1:
        _assign_cut_face_mat(bm, cut_y, less_than=cut_lt, cut_idx=1)
    return _link_mesh(name, bm, mats, col, parent=parent)


def _build_full_3d_flyer(name: str, bounds: tuple[float, float, float, float, float, float], is_outer: bool, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """Thick 12mm chamfered full-width 3D steel flyer plate: dark NATO olive outer + glowing scorched inner + sheared rim."""
    x0, x1, y0, y1, z0, z1 = bounds
    bm = bmesh.new()
    _add_beveled_box(bm, x0, x1, y0, y1, z0, z1, bevel=0.0018, segs=2)
    for f in bm.faces:
        c = f.calc_center_median()
        if (is_outer and c.x >= x1 - 0.0016) or ((not is_outer) and c.x <= x0 + 0.0016):
            f.material_index = 2  # Glowing scorched inner blast face!
        elif c.y <= y0 + 0.0024 or c.y >= y1 - 0.0024 or abs(c.z) >= max(abs(z0), abs(z1)) - 0.0030:
            f.material_index = 1  # Bright sheared CNC bevel rim!
        else:
            f.material_index = 0  # Broad deep military NATO olive-steel plate face!
    return _link_mesh(name, bm, [mats["flyer_plate_outer"], mats["flyer_plate_sheared_edge"], mats["flyer_plate_scorched_inner"]], col, parent=parent)


def _build_casing_frame(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Back CNC steel wall of intact center ERA brick (hidden immediately upon detonation f >= 1004!)."""
    bm = bmesh.new()
    _add_beveled_box(bm, -0.0218, 0.0260, 0.0598, 0.0650, -0.1260, 0.1260, bevel=0.0010)
    _add_beveled_box(bm, -0.0218, 0.0260, 0.0016, 0.0595, 0.1188, 0.1260, bevel=0.0010)
    _assign_cut_face_mat(bm, 0.0032, less_than=True, cut_idx=1)
    return _link_mesh("Hero_ERA_CasingBack", bm, [mats["era_brick_outer"], mats["era_brick_cut"]], col, parent=parent)


def _load_bold_font() -> Any:
    ep_root = Path(__file__).resolve().parent.parent
    for cand in (
        ep_root / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ):
        if cand.is_file():
            try:
                return bpy.data.fonts.load(str(cand), check_existing=True)
            except Exception:  # noqa: BLE001
                continue
    return None


def _build_stencil_mesh(name: str, text_str: str, mat: Any, col: Any, parent: Any, local_loc: tuple[float, float, float]) -> Any:
    """Create ONE bold, crisp, bolt-free NON-EMISSIVE stencil (`DejaVuSans-Bold`, ~2.2x size) on dark olive front panel."""
    cu = bpy.data.curves.new(f"{name}_Curve", type="FONT")
    bf = _load_bold_font()
    if bf is not None:
        cu.font = bf
    cu.body, cu.size, cu.space_line, cu.space_character = text_str, 0.0215, 1.10, 1.03
    cu.align_x, cu.align_y, cu.extrude, cu.bevel_depth, cu.resolution_u = "CENTER", "CENTER", 0.00075, 0.00014, 6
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
    """Chunky welded Kontakt-5 mounting lugs (`y>=+0.060`) & corner-only hex bolts (100% clear of central stencil!)."""
    bm_l = bmesh.new()
    for sz in (-0.118, 0.118):
        _add_beveled_box(bm_l, 0.0272, 0.1032, 0.0600, 0.0725, sz - 0.0140, sz + 0.0140, bevel=0.0014)
        _add_beveled_box(bm_l, 0.0938, 0.1032, 0.0050, 0.0725, sz - 0.0165, sz + 0.0165, bevel=0.0012)
        _add_beveled_box(bm_l, 0.0620, 0.0938, 0.0605, 0.0705, sz - 0.0220, sz + 0.0220, bevel=0.0010)
        for sy in (0.018, 0.048):
            res = bmesh.ops.create_cone(bm_l, cap_ends=True, cap_tris=False, segments=6, radius1=0.0082, radius2=0.0076, depth=0.0068)
            bmesh.ops.transform(bm_l, matrix=Matrix.Translation((0.0928, sy, sz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=res["verts"])
    studs = _link_mesh("Hero_ERA_MountStuds", bm_l, [mats["era_brick_bolt"]], col, parent=parent)
    # Place 4 corner hex bolts strictly at extreme corners (sz=+/-0.112, sy=+/-0.052) -> ZERO overlap w/ central stencil!
    bm_b = bmesh.new()
    for sz in (-0.112, 0.112):
        for sy in (-0.052, 0.052):
            res = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.0086, radius2=0.0080, depth=0.0052)
            bmesh.ops.transform(bm_b, matrix=Matrix.Translation((-0.0362, sy, sz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=res["verts"])
    return studs, _link_mesh("Hero_ERA_HexBolts", bm_b, [mats["era_brick_bolt"]], col, parent=front_parent)


def _build_torn_frame_rails(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Bent/torn outer frame rails & scorched mounting lugs remaining when center ERA brick is blown away (f >= 1004)."""
    bm = bmesh.new()
    for sgn in (-1.0, 1.0):
        # Bent top/bottom mounting rail lips curled outward from blast
        res = bmesh.ops.create_cube(bm, size=1.0)
        m_rail = Matrix.Translation((0.046, 0.008, sgn * 0.128)) @ Matrix.Rotation(math.radians(sgn * 42.0), 4, "Y") @ Matrix.Diagonal((0.058, 0.116, 0.008, 1.0))
        bmesh.ops.transform(bm, matrix=m_rail, verts=res["verts"])
        for v in res["verts"]:
            v.co.x -= 0.006 * math.sin(v.co.y * 46.0 + sgn)
        # Torn curled side-flange tabs welded to RHA mount studs
        res_t = bmesh.ops.create_cube(bm, size=1.0)
        m_tab = Matrix.Translation((0.072, sgn * 0.068, 0.006)) @ Matrix.Rotation(math.radians(sgn * 38.0), 4, "Z") @ Matrix.Diagonal((0.046, 0.007, 0.155, 1.0))
        bmesh.ops.transform(bm, matrix=m_tab, verts=res_t["verts"])
        for v in res_t["verts"]:
            v.co.x -= 0.005 * math.cos(v.co.z * 34.0)
    for f in bm.faces:
        f.material_index = 1 if abs(f.calc_center_median().x - 0.046) < 0.010 else 0
    obj = _link_mesh("Hero_ERA_TornFrameRails", bm, [mats["scorch_blackened"], mats["era_brick_cut"]], col, parent=parent, sharp_cutaway=False)
    SA.keyframe_visibility(obj, ((1004, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return obj


def _build_array_bricks(col: Any, parent: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Surrounding 60-deg deep NATO olive Kontakt-5 bricks w/ welded lugs (center slot (0,0) strictly empty on blast!)."""
    bm_back = bmesh.new()
    back_coords = (
        (0.0, 0.268), (0.144, 0.0), (0.144, 0.268), (0.144, -0.268),
        (0.288, 0.0), (0.288, 0.268), (0.288, -0.268), (0.432, 0.0), (0.432, 0.268),
        (0.432, -0.268), (0.576, 0.0), (0.576, 0.268), (0.576, -0.268),
    )
    for cy, cz in back_coords:
        y0, y1 = (0.003, 0.065) if abs(cy) < 1e-3 else (cy - 0.064, cy + 0.064)
        ym = 0.5 * (y0 + y1)
        _add_beveled_box(bm_back, -0.0285, 0.0265, y0, y1, cz - 0.124, cz + 0.124, bevel=0.0024)
        _add_beveled_box(bm_back, 0.0285, 0.1032, ym - 0.026, ym + 0.026, cz - 0.110, cz - 0.082, bevel=0.0014, mat_idx=1)
        _add_beveled_box(bm_back, 0.0285, 0.1032, ym - 0.026, ym + 0.026, cz + 0.082, cz + 0.110, bevel=0.0014, mat_idx=1)
    arr_back = _link_mesh("Hero_ERA_ArrayBack", bm_back, [mats["era_brick_outer"], mats["era_brick_bolt"]], col, parent=parent)
    bm_front = bmesh.new()
    for y0, y1, cz in ((-0.065, -0.003, 0.268), (-0.065, -0.003, -0.268), (0.003, 0.065, -0.268)):
        ym = 0.5 * (y0 + y1)
        _add_beveled_box(bm_front, -0.0285, 0.0265, y0, y1, cz - 0.124, cz + 0.124, bevel=0.0024)
        _add_beveled_box(bm_front, 0.0285, 0.1032, ym - 0.024, ym + 0.024, cz - 0.110, cz - 0.082, bevel=0.0014, mat_idx=1)
        _add_beveled_box(bm_front, 0.0285, 0.1032, ym - 0.024, ym + 0.024, cz + 0.082, cz + 0.110, bevel=0.0014, mat_idx=1)
    return arr_back, _link_mesh("Hero_ERA_ArrayFront", bm_front, [mats["era_brick_outer"], mats["era_brick_bolt"]], col, parent=parent)


def _add_bend_shape_key(obj: Any, sign: float, bow_m: float = 0.018) -> Any:
    """Add `Basis` + `BlastBend` shape key bowing & warping the 12mm flyer plate under explosive shear."""
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="BlastBend", from_mix=False)
    for v in sk.data:
        zn = v.co.z / 0.115
        v.co.x += sign * (bow_m * (zn * zn) + 0.0025 * math.sin(v.co.z * 55.0 + v.co.y * 40.0))
    sk.value = 0.0
    return sk


def _build_blown_tile_payoff(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Beat 4 (f=1525..1800): curled dark-olive shrapnel tabs at edges + 22 metallic copper flecks on intact dark RHA."""
    bm = bmesh.new()
    for sgn in (-1.0, 1.0):
        res = bmesh.ops.create_cube(bm, size=1.0)
        m_flap = Matrix.Translation((0.028, 0.0, sgn * 0.118)) @ Matrix.Rotation(math.radians(sgn * 58.0), 4, "Y") @ Matrix.Diagonal((0.008, 0.122, 0.058, 1.0))
        bmesh.ops.transform(bm, matrix=m_flap, verts=res["verts"])
        for v in res["verts"]:
            v.co.x -= 0.007 * math.sin(v.co.y * 42.0 + sgn)
        res_s = bmesh.ops.create_cube(bm, size=1.0)
        m_side = Matrix.Translation((0.042, sgn * 0.064, 0.008)) @ Matrix.Rotation(math.radians(sgn * 40.0), 4, "Z") @ Matrix.Diagonal((0.007, 0.038, 0.140, 1.0))
        bmesh.ops.transform(bm, matrix=m_side, verts=res_s["verts"])
        for v in res_s["verts"]:
            v.co.x -= 0.005 * math.cos(v.co.z * 38.0)
    for f in bm.faces:
        f.material_index = 1 if abs(f.calc_center_median().x - 0.028) < 0.006 else 0
    for idx in range(22):
        ang = idx * 2.39996
        rad = 0.016 + 0.138 * ((idx * 7) % 13) / 12.0
        fy, fz = rad * math.cos(ang), 0.022 + rad * 1.15 * math.sin(ang)
        rf = 0.0036 + 0.0044 * (idx % 4) / 3.0
        prev_n = len(bm.faces)
        res_c = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        m_fl = Matrix.Translation((0.1022, fy, fz)) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Diagonal((0.0013, rf * 1.50, rf * 0.78, 1.0))
        bmesh.ops.transform(bm, matrix=m_fl, verts=res_c["verts"])
        for f in bm.faces[prev_n:]:
            f.material_index = 2
    obj = _link_mesh("Hero_ERA_BlownTile_Payoff", bm, [mats["era_brick_outer"], mats["era_brick_cut"], mats["copper_droplet"]], col, parent=parent, sharp_cutaway=False)
    SA.keyframe_visibility(obj, ((1525, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    return obj


def _animate_sandwich_and_materials(objs: dict[str, Any], mats: dict[str, Any]) -> None:
    """Animate Beat 2A bolt-free stencil -> Beat 2B sandwich -> f>=1004 intact-brick HIDE & 3D twin-flyer shear!"""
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

    # Beat 2A (479..688): seamless bolt-free front plate + bold stencil visible; opens cleanly on f=689..712!
    SA.keyframe_visibility(front_plate, ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["stencil_hero"], ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["hex_bolts"], ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cover, ((479, f_op + 22),), total_frames=C.TOTAL_FRAMES)
    # Beat 2B cutaway casing (689..1003): HIDDEN immediately upon detonation (f >= 1004, ZERO intact center brick in 1008/1188/1410/1710!)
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
        inner_fp.rotation_euler = Euler((0.0, math.radians(-6.0 * u_b), math.radians(4.0 * u_b)), "XYZ")
        sk_out.value, sk_in.value = u_b, u_b * 0.65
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

    for ob in (objs["mount_studs"], objs["rha_back"], objs["glacis_nose"], objs["array_back"]):
        SA.keyframe_visibility(ob, ((479, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["rha_interior"], ((479, 688), (1525, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["rha_front"], ((479, 688), (f_cl, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(objs["array_front"], ((479, 688), (1525, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)

    def _key_val(mat_key: str, node_name: str, pts: tuple[tuple[int, float], ...]) -> None:
        m = mats.get(mat_key)
        nd = m.node_tree.nodes.get(node_name) if (m and m.use_nodes) else None
        if nd is not None:
            for fr, val in pts:
                nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))

    _key_val("rpg_olive_steel", "Warhead_Pulse", ((1, 0.0), (20, 0.15), (54, 0.30), (96, 0.0)))
    _key_val("era_brick_outer", "Tile_Pulse", ((1, 0.0), (688, 0.0), (694, 0.20), (740, 0.0)))  # Strictly 0.0 at f=560!
    _key_val("era_explosive_filler", "Explosive_Glow", (
        (1, 0.0), (690, 0.0), (742, 1.55), (780, 2.25), (C.EV["sandwich_layers_pulse"], 2.55),
        (855, 0.95), (C.EV["outer_plate_pierce"], 2.10), (C.EV["bgm_silence_start"], 3.10), (f_det, 4.80), (f_det + 24, 0.0),
    ))
    _key_val("flyer_plate_outer", "Flyer_Pulse", ((1, 0.0), (795, 0.0), (838, 1.05), (892, 0.20), (950, 0.0), (1080, 0.0), (1188, 0.85), (1410, 0.75), (1524, 0.15)))
    _key_val("flyer_plate_sheared_edge", "Shear_Heat_Glow", (
        (1, 0.0), (805, 0.0), (842, 1.35), (895, 0.0), (C.EV["outer_plate_pierce"] - 6, 0.0),
        (C.EV["outer_plate_pierce"] + 6, 2.2), (f_det, 4.2), (C.EV["flyer_plates_launch"], 3.0), (1188, 2.8), (1410, 2.4), (1524, 0.0),
    ))
    _key_val("flyer_plate_scorched_inner", "Shear_Heat_Glow", ((990, 0.0), (f_det, 5.2), (1188, 2.8), (1410, 2.2), (1524, 0.0)))
    _key_val("rha_splash", "Splash_Rim_Heat", ((269, 0.0), (318, 1.2), (C.EV["ordinary_armor_pierce"] + 8, 7.2), (360, 6.4), (420, 3.6), (478, 1.4)))
    _key_val("rha_bore_haz", "Splash_Rim_Heat", ((269, 0.0), (322, 0.5), (360, 1.6), (440, 0.6)))


def build_hero_era_brick(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build V2.2 Kontakt-5 ERA bricks, bolt-free stencil, 3D 12mm twin flyers, torn rails, Beat-1C bore & steel stand."""
    rig_root = bpy.data.objects.new("Hero_ERA_Rig_Root", None)
    rig_root.empty_display_type, rig_root.empty_display_size = "PLAIN_AXES", 0.08
    rig_root.location, rig_root.rotation_euler = Vector(C.ERA_BRICK_CENTER), Euler((0.0, SLOPE_RAD, 0.0), "XYZ")
    col.objects.link(rig_root)

    casing_back = _build_casing_frame(col, rig_root, mats)
    # Seamless bolt-free full-width front armor plate for Beat 2A stencil (`y=[-0.0648, +0.0648]`)
    front_plate = _build_box_obj("Hero_ERA_FrontPlateFull", (-0.0332, -0.0268, -0.0648, 0.0648, -0.1258, 0.1258), [mats["era_brick_outer"]], col, rig_root, bevel=0.0014)
    outer_cap = _build_box_obj("Hero_ERA_OuterCasingCap", (-0.0320, -0.0268, 0.0016, 0.0650, -0.1260, 0.1260), [mats["era_brick_outer"], mats["era_brick_cut"]], col, rig_root, bevel=0.0012, cut_y=0.0032)
    rear_wall = _build_box_obj("Hero_ERA_RearCasingWall", (0.0155, 0.0215, 0.0016, 0.0580, -0.1090, 0.1090), [mats["era_brick_outer"], mats["era_brick_cut"]], col, rig_root, bevel=0.0010, cut_y=0.0030)
    cutaway_cover = _build_box_obj("Hero_ERA_CutawayCover", (-0.0264, 0.0260, -0.0650, -0.0016, -0.1260, 0.1260), [mats["era_brick_outer"], mats["era_brick_cut"]], col, rig_root, bevel=0.0014, cut_y=-0.0032, cut_lt=False)

    # Half-width cutaway flyers (Beat 2B) + Full-width 12mm chamfered 3D flyers w/ scorched inner faces (Beat 3 blast!)
    outer_flyer_cut = _build_box_obj("Hero_ERA_OuterFlyerCut", (-0.0255, -0.0135, 0.0016, 0.0580, -0.1140, 0.1140), [mats["flyer_plate_outer"], mats["flyer_plate_sheared_edge"]], col, rig_root, bevel=0.0014, cut_y=0.0032)
    inner_flyer_cut = _build_box_obj("Hero_ERA_InnerFlyerCut", (-0.0016, 0.0104, 0.0016, 0.0580, -0.1100, 0.1100), [mats["flyer_plate_outer"], mats["flyer_plate_sheared_edge"]], col, rig_root, bevel=0.0014, cut_y=0.0032)
    outer_flyer = _build_full_3d_flyer("Hero_ERA_OuterFlyerPlate", (-0.0255, -0.0135, -0.0520, 0.0580, -0.1140, 0.1140), True, mats, col, rig_root)
    inner_flyer = _build_full_3d_flyer("Hero_ERA_InnerFlyerPlate", (-0.0016, 0.0104, -0.0520, 0.0580, -0.1100, 0.1100), False, mats, col, rig_root)
    sk_outer, sk_inner = _add_bend_shape_key(outer_flyer, -1.0, 0.016), _add_bend_shape_key(inner_flyer, 1.0, 0.008)
    explosive_sheet = _build_box_obj("Hero_ERA_ExplosiveSheet", (-0.0122, -0.0030, 0.0018, 0.0575, -0.1125, 0.1125), [mats["era_explosive_filler"]], col, rig_root, bevel=0.0005)

    stencil_hero = _build_stencil_mesh("Hero_ERA_BrandStencil", "ERA //\nGOYAL S MO", mats["stencil_brand"], col, front_plate, C.BRAND_LOCAL_OFFSET)
    mount_studs, hex_bolts = _build_mounting_lugs_and_bolts(col, rig_root, front_plate, mats)
    torn_rails = _build_torn_frame_rails(col, rig_root, mats)
    blown_payoff = _build_blown_tile_payoff(col, rig_root, mats)

    rha_back = _build_box_obj("Hero_RHA_MainHull_Back", (0.105, 0.185, 0.002, 0.760, -0.560, 0.560), [mats["rha_main_hull"], mats["rha_cut"]], col, rig_root, bevel=0.0030, cut_y=0.0040)
    rha_front = _build_box_obj("Hero_RHA_MainHull_FrontHalf", (0.105, 0.185, -0.540, -0.002, -0.560, 0.560), [mats["rha_main_hull"], mats["rha_cut"]], col, rig_root, bevel=0.0030, cut_y=-0.0040, cut_lt=False)
    rha_interior = _build_box_obj("Hero_RHA_InteriorBack", (0.189, 0.360, 0.004, 0.740, -0.520, 0.520), [mats["tank_interior_dark"]], col, rig_root, bevel=0.0040)
    glacis_nose = TS.build_structural_test_stand(col, mats)
    array_back, array_front = _build_array_bricks(col, rig_root, mats)
    ordinary = TS.build_ordinary_steel_cutaway(col, mats)

    objs = {
        "rig_root": rig_root, "casing_back": casing_back, "front_plate": front_plate, "outer_cap": outer_cap,
        "rear_wall": rear_wall, "cutaway_cover": cutaway_cover, "outer_flyer": outer_flyer, "inner_flyer": inner_flyer,
        "outer_flyer_cut": outer_flyer_cut, "inner_flyer_cut": inner_flyer_cut, "explosive_sheet": explosive_sheet,
        "sk_outer": sk_outer, "sk_inner": sk_inner, "stencil_hero": stencil_hero, "mount_studs": mount_studs,
        "hex_bolts": hex_bolts, "torn_rails": torn_rails, "blown_payoff": blown_payoff, "rha_back": rha_back,
        "rha_front": rha_front, "rha_interior": rha_interior, "glacis_nose": glacis_nose,
        "array_back": array_back, "array_front": array_front, "ordinary": ordinary,
    }
    _animate_sandwich_and_materials(objs, mats)
    return objs
