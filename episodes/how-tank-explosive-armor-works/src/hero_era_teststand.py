"""hero_era_teststand.py — Carved Beat-1C Molten Bore Cutaway & Flush Welded A-Frame I-Beam Stand (V2.4, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import studio_animation as SA

SLOPE_RAD = math.radians(30.0)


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


def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, bevel: float = 0.002, segs: int = 2, mat_idx: int = 0) -> None:
    """BMesh-safe beveled axis-aligned box (tracks exact new faces via set diff, ZERO post-bevel index shift!)."""
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    sx, sy, sz = max(1e-4, x1 - x0), max(1e-4, y1 - y0), max(1e-4, z1 - z0)
    prev_f = set(bm.faces)
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list({e for v in verts for e in v.link_edges}), offset=min(bevel, 0.24 * min(sx, sy, sz)), segments=segs, affect="EDGES", clamp_overlap=True)
    if mat_idx != 0:
        for f in bm.faces:
            if f not in prev_f:
                f.material_index = mat_idx


def _add_xform_box(bm: Any, mat4: Matrix, dims: tuple[float, float, float], bevel: float = 0.003, segs: int = 2, mat_idx: int = 0) -> None:
    """BMesh-safe transformed beveled box (tracks exact new verts/faces via set diff — ZERO stray transformed blades!)."""
    prev_v, prev_f = set(bm.verts), set(bm.faces)
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0)), verts=verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list({e for v in verts for e in v.link_edges}), offset=min(bevel, 0.22 * min(dims)), segments=segs, affect="EDGES", clamp_overlap=True)
    new_v = [v for v in bm.verts if v not in prev_v]
    bmesh.ops.transform(bm, matrix=mat4, verts=new_v)
    if mat_idx != 0:
        for f in bm.faces:
            if f not in prev_f:
                f.material_index = mat_idx


def _add_ibeam_segment(bm: Any, p0: Vector, p1: Vector, depth_x: float = 0.064, width_y: float = 0.056, flg: float = 0.011, web: float = 0.012, mat_idx: int = 0) -> None:
    """Solid welded dark-steel I-beam strut between world points `p0` and `p1` (2 flanges + central web)."""
    dv = p1 - p0
    length = max(1e-3, dv.length)
    rot_m = dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
    mid = 0.5 * (p0 + p1)
    half_d = 0.5 * (depth_x - flg)
    _add_xform_box(bm, Matrix.Translation(mid) @ rot_m @ Matrix.Translation((-half_d, 0.0, 0.0)), (flg, width_y, length), bevel=0.002, mat_idx=mat_idx)
    _add_xform_box(bm, Matrix.Translation(mid) @ rot_m @ Matrix.Translation((+half_d, 0.0, 0.0)), (flg, width_y, length), bevel=0.002, mat_idx=mat_idx)
    _add_xform_box(bm, Matrix.Translation(mid) @ rot_m, (max(0.006, depth_x - 2.0 * flg + 0.002), web, length), bevel=0.0015, mat_idx=mat_idx)


def _add_hex_bolt(bm: Any, loc: tuple[float, float, float], radius: float = 0.015, depth: float = 0.014, axis: str = "Z", mat_idx: int = 1) -> None:
    prev_f = set(bm.faces)
    res_w = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=radius * 1.45, radius2=radius * 1.45, depth=depth * 0.28)
    res_h = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=radius, radius2=radius * 0.94, depth=depth)
    rot = Matrix.Rotation(math.pi * 0.5, 4, "Y") if axis == "X" else (Matrix.Rotation(math.pi * 0.5, 4, "X") if axis == "Y" else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ rot, verts=res_w["verts"])
    off = Vector((depth * 0.5, 0.0, 0.0)) if axis == "X" else (Vector((0.0, -depth * 0.5, 0.0)) if axis == "Y" else Vector((0.0, 0.0, depth * 0.5)))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(loc) + off) @ rot, verts=res_h["verts"])
    if mat_idx != 0:
        for f in bm.faces:
            if f not in prev_f:
                f.material_index = mat_idx


def _add_gusset(bm: Any, x0: float, x1: float, y_c: float, thick: float, z0: float, z1: float, flip_x: bool = False, mat_idx: int = 0) -> None:
    """Triangular welded structural steel gusset plate in X-Z plane."""
    prev_f = set(bm.faces)
    hy = 0.5 * thick
    pts = ((x0, z0), (x1, z0), (x0 if not flip_x else x1, z1))
    v_f = [bm.verts.new((px, y_c - hy, pz)) for px, pz in pts]
    v_b = [bm.verts.new((px, y_c + hy, pz)) for px, pz in pts]
    bm.faces.new(v_f if not flip_x else list(reversed(v_f)))
    bm.faces.new(list(reversed(v_b)) if not flip_x else v_b)
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((v_f[i], v_f[j], v_b[j], v_b[i]))
    if mat_idx != 0:
        for f in bm.faces:
            if f not in prev_f:
                f.material_index = mat_idx


def _build_seamless_notched_plate(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """ONE seamless solid 140mm RHA plate with deep 36mm semicircular penetration U-channel carved straight through."""
    bm = bmesh.new()
    r_cut, n_arc = 0.0365, 24
    yz_pts: list[tuple[float, float]] = [(0.002, -0.820)]
    for i in range(n_arc + 1):
        a = -0.5 * math.pi + math.pi * (i / float(n_arc))
        yz_pts.append((0.002 + r_cut * math.cos(a), r_cut * math.sin(a)))
    yz_pts.extend([(0.002, 0.820), (0.380, 0.820), (0.380, -0.820)])
    v_l = [bm.verts.new((-0.070, py, pz)) for py, pz in yz_pts]
    v_r = [bm.verts.new((+0.070, py, pz)) for py, pz in yz_pts]
    bm.faces.new(list(reversed(v_l)))
    bm.faces.new(v_r)
    n = len(yz_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_l[i], v_l[j], v_r[j], v_r[i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    outer_edges = [e for e in bm.edges if all(abs(v.co.z) > 0.06 or v.co.y > 0.35 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=outer_edges, offset=0.0032, segments=3, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y <= 0.0035 and f.normal.y < -0.5:
            f.material_index = 1
        elif abs(c.z) <= r_cut + 0.002 and c.y <= 0.002 + r_cut + 0.003:
            f.material_index = 2  # Dark charred recessed channel interior wall
        else:
            f.material_index = 0
    return _link_mesh("Hero_Ordinary_RHA_Plate", bm, [mats["rha_ordinary_steel"], mats["rha_ordinary_cut"], mats["rha_bore_haz"]], col, parent=root)


def _build_molten_bore_tunnel(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """Deep recessed concave molten bore lining INSIDE the carved 36mm channel + solid petaled crater crowns (ZERO pasted hourglass!)."""
    bm = bmesh.new()
    segs, rings = 24, 22
    # 1. Recessed concave molten bore wall strictly INSIDE the 36.5mm carved trough (r <= 0.0320, >= 3.3mm BVH clear!)
    rv_in = []
    for ri in range(rings):
        u = ri / float(rings - 1)
        xx = -0.0695 + 0.139 * u
        base_r = 0.0235 + 0.0056 * math.exp(-((u / 0.22) ** 2)) + 0.0052 * math.exp(-(((1.0 - u) / 0.20) ** 2))
        ring = []
        for si in range(segs + 1):
            a = -0.48 * math.pi + 0.96 * math.pi * (si / float(segs))
            rip = 1.0 + 0.08 * math.sin(u * 26.0 + a * 5.0) * math.cos(a * 3.0 - u * 18.0)
            rr = min(0.0320, base_r * rip)
            ring.append(bm.verts.new((xx, 0.0032 + rr * math.cos(a), rr * math.sin(a))))
        rv_in.append(ring)
    for ri in range(rings - 1):
        for si in range(segs):
            f = bm.faces.new((rv_in[ri][si], rv_in[ri + 1][si], rv_in[ri + 1][si + 1], rv_in[ri][si + 1]))
            # Deep charred walls near top/bottom rim, incandescent molten slag deep in the trough center
            f.material_index = 0 if (3 <= si <= segs - 4) else 1
    # 2. Sculpted solid petaled entry & exit crater crowns curling outward at -X and +X faces
    for x_face, sgn_x, r_in, r_out, curl_x in ((-0.0714, -1.0, 0.031, 0.048, 0.017), (0.0714, 1.0, 0.030, 0.050, 0.020)):
        n_pet = 24
        r_ring = []
        for frac_r, frac_x in ((0.0, 0.0), (0.42, 0.65), (0.84, 1.00), (1.0, 0.70)):
            ring = []
            for si in range(n_pet + 1):
                a = -0.5 * math.pi + math.pi * (si / float(n_pet))
                petal = 1.0 + 0.24 * math.sin(a * 9.0 + sgn_x * 1.4) + 0.12 * math.cos(a * 15.0)
                rr = r_in + (r_out - r_in) * frac_r * (0.78 + 0.22 * petal)
                xx = x_face + sgn_x * curl_x * frac_x * (0.75 + 0.25 * petal)
                ring.append(bm.verts.new((xx, 0.0038 + rr * math.cos(a), rr * math.sin(a))))
            r_ring.append(ring)
        for ki in range(len(r_ring) - 1):
            for si in range(n_pet):
                f = bm.faces.new((r_ring[ki][si], r_ring[ki + 1][si], r_ring[ki + 1][si + 1], r_ring[ki][si + 1]))
                f.material_index = 0 if ki < 1 else 1
    return _link_mesh("Hero_Ordinary_BreachLiner", bm, [mats["rha_splash"], mats["rha_bore_haz"]], col, parent=root, sharp_cutaway=False)


def build_ordinary_steel_cutaway(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 1C seamless 140mm dark RHA plate w/ genuine deep 36mm carved penetration channel & steel stand."""
    root = bpy.data.objects.new("Hero_Ordinary_Armor_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.05
    root.location = Vector((0.120, 0.0, C.JET_AXIS_Z)); col.objects.link(root)

    plate = _build_seamless_notched_plate(col, root, mats)

    bm_f = bmesh.new()
    _add_box(bm_f, -0.220, 0.240, -0.050, 0.480, -1.347, -1.278, bevel=0.005, mat_idx=0)
    _add_box(bm_f, -0.115, 0.115, 0.006, 0.440, -1.276, -0.824, bevel=0.004, mat_idx=0)
    _add_box(bm_f, -0.085, 0.085, 0.384, 0.468, -1.276, 0.820, bevel=0.004, mat_idx=0)
    for gy in (0.045, 0.355):
        _add_gusset(bm_f, -0.210, -0.116, gy, 0.016, -1.276, -1.040, flip_x=True, mat_idx=0)
        _add_gusset(bm_f, 0.116, 0.230, gy, 0.016, -1.276, -1.040, flip_x=False, mat_idx=0)
    for bx in (-0.175, 0.190):
        for by in (-0.010, 0.180, 0.430):
            _add_hex_bolt(bm_f, (bx, by, -1.278), radius=0.014, depth=0.014, axis="Z", mat_idx=1)
    for bz in (-0.880, -1.050, -1.210):
        _add_box(bm_f, -0.132, -0.116, 0.045, 0.360, bz - 0.020, bz + 0.020, bevel=0.003, mat_idx=2)
        _add_hex_bolt(bm_f, (-0.133, 0.110, bz), radius=0.012, depth=0.010, axis="X", mat_idx=1)
        _add_hex_bolt(bm_f, (-0.133, 0.295, bz), radius=0.012, depth=0.010, axis="X", mat_idx=1)
    frame_obj = _link_mesh("Hero_Ordinary_TestFrame", bm_f, [mats["structural_steel_stand"], mats["era_brick_bolt"], mats["rha_ordinary_cut"]], col, parent=root)

    liner = _build_molten_bore_tunnel(col, root, mats)

    bm_p = bmesh.new()
    res_p = bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=20, radius1=0.014, radius2=0.014, depth=0.128)
    bmesh.ops.transform(bm_p, matrix=Matrix.Translation((0.0, 0.012, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=res_p["verts"])
    for v in bm_p.verts:
        v.co.y = max(v.co.y, 0.012)
    plug = _link_mesh("Hero_Ordinary_SteelPlug", bm_p, [mats["rha_ordinary_cut"]], col, parent=root)

    for obj in (plate, frame_obj, liner):
        SA.keyframe_visibility(obj, ((269, 478),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(plug, ((269, 354),), total_frames=C.TOTAL_FRAMES)
    for f in (269, 316, 326, 342, 354):
        u = C.smoothstep(316.0, 354.0, float(f))
        plug.scale, plug.location = (max(0.01, 1.0 - u), 1.0, 1.0), Vector((0.068 * u, 0.0, 0.0))
        plug.keyframe_insert("scale", frame=f); plug.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(plug, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"root": root, "plate": plate, "frame": frame_obj, "liner": liner, "plug": plug, "lips": None}


def _rha_to_world_mat() -> Matrix:
    return Matrix.Translation(C.ERA_BRICK_CENTER) @ Matrix.Rotation(SLOPE_RAD, 4, "Y")


def _add_lower_clevis(bm: Any, m_rha: Matrix, cy: float) -> None:
    """Welded lower clevis hinge cradling the bottom edge of the sloped RHA slab (ZERO floating gap)."""
    _add_box(bm, -0.210, -0.075, cy - 0.044, cy + 0.044, 0.692, 0.764, bevel=0.004, mat_idx=0)
    _add_gusset(bm, -0.075, 0.060, cy, 0.018, 0.695, 0.764, flip_x=False, mat_idx=0)
    _add_xform_box(bm, m_rha @ Matrix.Translation((0.145, cy, -0.580)), (0.124, 0.088, 0.034), bevel=0.003, mat_idx=0)
    _add_xform_box(bm, m_rha @ Matrix.Translation((0.091, cy, -0.515)), (0.020, 0.080, 0.116), bevel=0.003, mat_idx=1)
    _add_xform_box(bm, m_rha @ Matrix.Translation((0.199, cy, -0.515)), (0.022, 0.080, 0.116), bevel=0.003, mat_idx=1)
    res_p = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.018, radius2=0.018, depth=0.116)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((-0.142, cy, 0.732)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"), verts=res_p["verts"])
    _add_hex_bolt(bm, (-0.214, cy, 0.732), radius=0.013, depth=0.012, axis="X", mat_idx=1)


def _add_welded_aframe_ibeam(bm: Any, m_rha: Matrix, cy: float) -> None:
    """Solid welded dark-steel A-frame I-beam assembly seated 100% flush behind backing RHA plate (`x_loc=0.187`)."""
    # 1. Continuous sloped backing I-beam seated flush against rear RHA face (`x_loc = 0.187..0.241`, 2mm BVH clearance)
    _add_xform_box(bm, m_rha @ Matrix.Translation((0.194, cy, -0.05)), (0.013, 0.064, 0.94), bevel=0.002, mat_idx=0)
    _add_xform_box(bm, m_rha @ Matrix.Translation((0.236, cy, -0.05)), (0.013, 0.064, 0.94), bevel=0.002, mat_idx=0)
    _add_xform_box(bm, m_rha @ Matrix.Translation((0.215, cy, -0.05)), (0.032, 0.014, 0.94), bevel=0.0015, mat_idx=0)
    # 2. Stand deck anchor pedestal + hex bolts
    _add_box(bm, 0.455, 0.635, cy - 0.044, cy + 0.044, 0.692, 0.768, bevel=0.004, mat_idx=0)
    _add_hex_bolt(bm, (0.595, cy, 0.768), radius=0.015, depth=0.014, axis="Z", mat_idx=1)
    # 3. Primary heavy diagonal I-beam strut welding stand deck straight into upper backing I-beam
    p_top = m_rha @ Vector((0.222, cy, 0.30))
    p_bot = Vector((0.555, cy, 0.730))
    _add_ibeam_segment(bm, p_bot, p_top, depth_x=0.062, width_y=0.054, flg=0.011, web=0.012, mat_idx=0)
    # 4. Secondary lower A-frame cross-brace I-beam welding mid-strut into lower backing I-beam
    p_mid_s = p_bot.lerp(p_top, 0.42)
    p_low_b = m_rha @ Vector((0.222, cy, -0.24))
    _add_ibeam_segment(bm, p_mid_s, p_low_b, depth_x=0.048, width_y=0.044, flg=0.009, web=0.010, mat_idx=0)
    # 5. Vertical inner stiffener strut from stand deck to lower backing I-beam + welded gusset plate
    _add_ibeam_segment(bm, Vector((0.265, cy, 0.720)), p_low_b, depth_x=0.044, width_y=0.042, flg=0.008, web=0.010, mat_idx=0)
    _add_gusset(bm, 0.350, 0.515, cy, 0.018, 0.694, 0.860, flip_x=True, mat_idx=0)


def build_structural_test_stand(col: Any, mats: dict[str, Any]) -> Any:
    """Welded dark-steel test stand w/ flush rear A-frame I-beams (front-half clamps auto-hide during Beat 2B/3 cutaway!)."""
    bm = bmesh.new()
    m_rha = _rha_to_world_mat()
    # 1. Heavy anchored steel baseplate + twin I-beam columns + cross-beams (`Z = 0.004..0.695`)
    _add_box(bm, -0.34, 0.80, -0.62, 0.84, 0.004, 0.048, bevel=0.005, mat_idx=0)
    for cy in (-0.42, 0.12, 0.62):
        _add_box(bm, -0.22, 0.66, cy - 0.062, cy + 0.062, 0.048, 0.145, bevel=0.004, mat_idx=0)
        _add_box(bm, -0.14, 0.06, cy - 0.050, cy + 0.050, 0.145, 0.665, bevel=0.004, mat_idx=0)
        _add_box(bm, 0.36, 0.58, cy - 0.050, cy + 0.050, 0.145, 0.665, bevel=0.004, mat_idx=0)
        _add_gusset(bm, -0.29, -0.14, cy, 0.022, 0.048, 0.340, flip_x=True, mat_idx=0)
        _add_gusset(bm, 0.58, 0.74, cy, 0.022, 0.048, 0.340, flip_x=False, mat_idx=0)
        _add_gusset(bm, 0.06, 0.24, cy, 0.018, 0.460, 0.665, flip_x=False, mat_idx=0)
    _add_box(bm, -0.24, 0.66, -0.56, 0.78, 0.620, 0.695, bevel=0.006, mat_idx=0)
    _add_box(bm, -0.26, -0.23, -0.54, 0.76, 0.655, 0.680, bevel=0.004, mat_idx=1)
    _add_box(bm, -0.22, 0.64, -0.56, 0.78, 0.280, 0.365, bevel=0.005, mat_idx=0)

    # 2. Permanent rear-side (`y >= 0.08`, strictly behind `rha_back`!) lower clevises & flush welded A-frame I-beams
    for cy in (0.12, 0.58):
        _add_lower_clevis(bm, m_rha, cy)
        _add_welded_aframe_ibeam(bm, m_rha, cy)
    # Rear horizontal steel tie-beam connecting the two permanent rear A-frame I-beams (`y = 0.12..0.58`)
    _add_box(bm, 0.415, 0.475, 0.10, 0.60, 0.965, 1.030, bevel=0.004, mat_idx=1)

    # 3. Tow lugs, hex anchor bolts & small dark scorched ground rubble chips
    for ty in (-0.34, 0.36):
        _add_box(bm, -0.29, -0.22, ty - 0.036, ty + 0.036, 0.565, 0.645, bevel=0.005, mat_idx=1)
        _add_box(bm, -0.33, -0.285, ty - 0.022, ty + 0.022, 0.578, 0.632, bevel=0.005, mat_idx=1)
    for bx in (-0.285, 0.16, 0.735):
        for by in (-0.54, -0.14, 0.34, 0.76):
            _add_hex_bolt(bm, (bx, by, 0.048), radius=0.017, depth=0.016, axis="Z", mat_idx=1)
    for ty in (-0.42, 0.12, 0.62):
        _add_hex_bolt(bm, (-0.242, ty, 0.658), radius=0.014, depth=0.012, axis="X", mat_idx=1)
        _add_hex_bolt(bm, (-0.222, ty, 0.322), radius=0.014, depth=0.012, axis="X", mat_idx=1)

    stand_mats = [mats["structural_steel_stand"], mats["era_brick_bolt"], mats["scorch_blackened"]]
    stand_obj = _link_mesh("Hero_Tank_GlacisNose", bm, stand_mats, col)

    # 4. Front-side (`y < 0`) welded A-frame I-beam & lower clevises — visible ONLY when full `rha_front` is sealed!
    bm_fr = bmesh.new()
    for cy in (-0.42, -0.14):
        _add_lower_clevis(bm_fr, m_rha, cy)
    _add_welded_aframe_ibeam(bm_fr, m_rha, -0.42)
    _add_box(bm_fr, 0.415, 0.475, -0.44, 0.10, 0.965, 1.030, bevel=0.004, mat_idx=1)
    front_clamps = _link_mesh("Hero_Tank_StandFrontClamps", bm_fr, stand_mats, col)
    SA.keyframe_visibility(front_clamps, ((479, 688), (C.EV["cutaway_close"], C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    return stand_obj
