"""hero_era_teststand.py — Beat-1C Dark RHA Molten Bore Cutaway & Weathered Structural Steel Stand (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import studio_animation as SA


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


def _add_hex_bolt(bm: Any, loc: tuple[float, float, float], radius: float = 0.015, depth: float = 0.014, axis: str = "Z", mat_idx: int = 1) -> None:
    prev_n = len(bm.faces)
    res_w = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=radius * 1.45, radius2=radius * 1.45, depth=depth * 0.28)
    res_h = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=radius, radius2=radius * 0.94, depth=depth)
    rot = Matrix.Rotation(math.pi * 0.5, 4, "Y") if axis == "X" else (Matrix.Rotation(math.pi * 0.5, 4, "X") if axis == "Y" else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ rot, verts=res_w["verts"])
    off = Vector((depth * 0.5, 0.0, 0.0)) if axis == "X" else (Vector((0.0, -depth * 0.5, 0.0)) if axis == "Y" else Vector((0.0, 0.0, depth * 0.5)))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(loc) + off) @ rot, verts=res_h["verts"])
    if mat_idx != 0:
        for f in bm.faces[prev_n:]:
            f.material_index = mat_idx


def _add_gusset(bm: Any, x0: float, x1: float, y_c: float, thick: float, z0: float, z1: float, flip_x: bool = False, mat_idx: int = 0) -> None:
    """Triangular welded structural steel gusset plate in X-Z plane."""
    prev_n = len(bm.faces)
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
        for f in bm.faces[prev_n:]:
            f.material_index = mat_idx


def _build_molten_bore_tunnel(col: Any, root: Any, mats: dict[str, Any]) -> Any:
    """Carved semi-cylindrical glowing molten bore tunnel + dark-rimmed heat-affected halo + incandescent crater lips."""
    bm = bmesh.new()
    segs, rings = 24, 18
    # 1. Inner glowing molten steel bore tunnel wall (r = 0.0145m, x = [-0.071, +0.071], mat_idx=0 `rha_splash`)
    rv_in = []
    for ri in range(rings):
        u = ri / float(rings - 1)
        xx = -0.071 + 0.142 * u
        flare = 1.0 + 0.34 * math.exp(-((u / 0.14) ** 2)) + 0.42 * math.exp(-(((1.0 - u) / 0.16) ** 2))
        ring = []
        for si in range(segs + 1):
            a = -0.5 * math.pi + math.pi * (si / float(segs))
            rip = 1.0 + 0.09 * math.sin(u * 26.0 + a * 3.0) * math.cos(a * 5.0 - u * 18.0)
            rr = 0.0142 * flare * rip
            ring.append(bm.verts.new((xx, 0.0022 + rr * math.cos(a), rr * math.sin(a))))
        rv_in.append(ring)
    for ri in range(rings - 1):
        for si in range(segs):
            f = bm.faces.new((rv_in[ri][si], rv_in[ri + 1][si], rv_in[ri + 1][si + 1], rv_in[ri][si + 1]))
            f.material_index = 0
    # 2. Dark-rimmed heated steel HAZ collar ring framing the bore cutaway face at y = +0.0018 (mat_idx=1 `rha_bore_haz`)
    for sgn in (-1.0, 1.0):
        for ri in range(rings - 1):
            u0, u1 = ri / float(rings - 1), (ri + 1) / float(rings - 1)
            x0, x1 = -0.070 + 0.140 * u0, -0.070 + 0.140 * u1
            z_in, z_out = sgn * 0.0145, sgn * 0.0255
            vs = [bm.verts.new((xx, 0.0016, zz)) for xx, zz in ((x0, z_in), (x1, z_in), (x1, z_out), (x0, z_out))]
            f = bm.faces.new(vs if sgn > 0 else list(reversed(vs)))
            f.material_index = 1
    # 3. Sculpted glowing molten entry crater splash collar on -X face (x=-0.072) & exit blowout rim (+0.072)
    for x_face, sgn_x, r_lip in ((-0.0715, -1.0, 0.024), (0.0715, 1.0, 0.027)):
        for si in range(segs):
            a0, a1 = -0.5 * math.pi + math.pi * (si / float(segs)), -0.5 * math.pi + math.pi * ((si + 1) / float(segs))
            r0 = 0.0145
            r1 = r_lip * (1.0 + 0.16 * math.sin(a0 * 7.0 + sgn_x))
            r2 = r_lip * (1.0 + 0.16 * math.sin(a1 * 7.0 + sgn_x))
            vs = [
                bm.verts.new((x_face, 0.0022 + r0 * math.cos(a0), r0 * math.sin(a0))),
                bm.verts.new((x_face + sgn_x * 0.008, 0.0022 + r1 * math.cos(a0), r1 * math.sin(a0))),
                bm.verts.new((x_face + sgn_x * 0.008, 0.0022 + r2 * math.cos(a1), r2 * math.sin(a1))),
                bm.verts.new((x_face, 0.0022 + r0 * math.cos(a1), r0 * math.sin(a1))),
            ]
            f = bm.faces.new(vs)
            f.material_index = 0
    return _link_mesh("Hero_Ordinary_BreachLiner", bm, [mats["rha_splash"], mats["rha_bore_haz"]], col, parent=root, sharp_cutaway=False)


def build_ordinary_steel_cutaway(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 1C grounded 140mm dark charcoal-gunmetal RHA plate + glowing molten bore tunnel & weathered steel stand."""
    root = bpy.data.objects.new("Hero_Ordinary_Armor_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.05
    root.location = Vector((0.120, 0.0, C.JET_AXIS_Z)); col.objects.link(root)

    # Thick 140mm dark charcoal-gunmetal RHA plate carved cleanly around molten bore cavity (ZERO pale beige!)
    bm = bmesh.new()
    _add_box(bm, -0.070, 0.070, 0.002, 0.380, 0.0260, 0.820, bevel=0.0032)
    _add_box(bm, -0.070, 0.070, 0.002, 0.380, -0.820, -0.0260, bevel=0.0032)
    _add_box(bm, -0.070, 0.070, 0.032, 0.380, -0.0256, 0.0256, bevel=0.0014)
    for f in bm.faces:
        f.material_index = 1 if f.calc_center_median().y <= 0.004 else 0
    plate = _link_mesh("Hero_Ordinary_RHA_Plate", bm, [mats["rha_ordinary_steel"], mats["rha_ordinary_cut"]], col, parent=root)

    # Detailed weathered structural steel test frame w/ baseplate, I-beams, gussets & hex bolts
    bm_f = bmesh.new()
    _add_box(bm_f, -0.220, 0.240, -0.050, 0.480, -1.347, -1.278, bevel=0.005, mat_idx=0)
    _add_box(bm_f, -0.115, 0.115, 0.006, 0.440, -1.276, -0.826, bevel=0.004, mat_idx=0)
    _add_box(bm_f, -0.085, 0.085, 0.386, 0.468, -1.276, 0.820, bevel=0.004, mat_idx=0)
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
    res_p = bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=20, radius1=0.0105, radius2=0.0105, depth=0.132)
    bmesh.ops.transform(bm_p, matrix=Matrix.Translation((0.0, 0.003, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=res_p["verts"])
    for v in bm_p.verts:
        v.co.y = max(v.co.y, 0.0042)
    plug = _link_mesh("Hero_Ordinary_SteelPlug", bm_p, [mats["rha_ordinary_cut"]], col, parent=root)

    for obj in (plate, frame_obj, liner, plug):
        SA.keyframe_visibility(obj, ((269, 478),), total_frames=C.TOTAL_FRAMES)
    for f in (269, 316, 326, 342, 355, 478):
        u = C.smoothstep(316.0, 355.0, float(f))
        plug.scale, plug.location = (max(0.001, 1.0 - u), 1.0, 1.0), Vector((0.068 * u, 0.0, 0.0))
        plug.keyframe_insert("scale", frame=f); plug.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(plug, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"root": root, "plate": plate, "frame": frame_obj, "liner": liner, "plug": plug, "lips": None}


def build_structural_test_stand(col: Any, mats: dict[str, Any]) -> Any:
    """Detailed weathered structural steel armor test stand w/ I-beams, gussets, weld beads, hex bolts & base debris (Beats 2-4)."""
    bm = bmesh.new()
    # 1. Heavy anchored steel baseplate on concrete apron (Z=0.003..0.048, strictly below RHA at Z>=0.72)
    _add_box(bm, -0.34, 0.78, -0.62, 0.84, 0.004, 0.048, bevel=0.005, mat_idx=0)
    # 2. Front & rear heavy I-beam cross-sills + twin vertical H-columns supporting sloped armor cradle (Z=0.048..0.690)
    for cy in (-0.42, 0.08, 0.62):
        _add_box(bm, -0.22, 0.64, cy - 0.065, cy + 0.065, 0.048, 0.145, bevel=0.004, mat_idx=0)
        _add_box(bm, -0.14, 0.06, cy - 0.052, cy + 0.052, 0.145, 0.665, bevel=0.004, mat_idx=0)
        _add_box(bm, 0.34, 0.56, cy - 0.052, cy + 0.052, 0.145, 0.665, bevel=0.004, mat_idx=0)
        # Diagonal structural brace & welded triangular gusset plates
        _add_gusset(bm, -0.29, -0.14, cy, 0.022, 0.048, 0.340, flip_x=True, mat_idx=0)
        _add_gusset(bm, 0.56, 0.72, cy, 0.022, 0.048, 0.340, flip_x=False, mat_idx=0)
        _add_gusset(bm, 0.06, 0.24, cy, 0.018, 0.460, 0.665, flip_x=False, mat_idx=0)
    # 3. Upper armor cradle beam + raised weld beads + armored lower glacis apron skirt (Z<=0.695, strictly clear of RHA!)
    _add_box(bm, -0.24, 0.64, -0.56, 0.78, 0.620, 0.695, bevel=0.006, mat_idx=0)
    _add_box(bm, -0.26, -0.23, -0.54, 0.76, 0.655, 0.680, bevel=0.004, mat_idx=1)  # Raised front weld bead rail
    _add_box(bm, -0.22, 0.62, -0.56, 0.78, 0.280, 0.365, bevel=0.005, mat_idx=0)  # Mid tie-beam
    # Tow/lifting lugs on front face of structural stand
    for ty in (-0.34, 0.36):
        _add_box(bm, -0.29, -0.22, ty - 0.036, ty + 0.036, 0.565, 0.645, bevel=0.005, mat_idx=1)
        _add_box(bm, -0.33, -0.285, ty - 0.022, ty + 0.022, 0.578, 0.632, bevel=0.005, mat_idx=1)
    # 4. 16 Physical Hex Anchor Bolts + Washers clamping baseplate to concrete apron & flanges
    for bx in (-0.285, 0.16, 0.715):
        for by in (-0.54, -0.14, 0.34, 0.76):
            _add_hex_bolt(bm, (bx, by, 0.048), radius=0.017, depth=0.016, axis="Z", mat_idx=1)
    for ty in (-0.42, 0.08, 0.62):
        _add_hex_bolt(bm, (-0.242, ty, 0.658), radius=0.014, depth=0.012, axis="X", mat_idx=1)
        _add_hex_bolt(bm, (-0.222, ty, 0.322), radius=0.014, depth=0.012, axis="X", mat_idx=1)
    # 5. Scorched dust/slag rubble & concrete spall chunks scattered around concrete stand base
    for idx in range(20):
        ang = idx * 2.39996
        rad = 0.72 + 0.62 * ((idx * 7) % 11) / 10.0
        dx = 0.12 + rad * math.cos(ang) * 0.95
        dy = 0.08 + rad * math.sin(ang) * 1.15
        if dy < -0.58 and dx < -0.15:
            dy = -0.56 + 0.14 * (idx % 3)
        sz = 0.014 + 0.018 * (idx % 4) / 3.0
        prev_n = len(bm.faces)
        res_d = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=sz)
        m_d = Matrix.Translation((dx, dy, 0.004 + sz * 0.42)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((1.4, 0.95, 0.52, 1.0))
        bmesh.ops.transform(bm, matrix=m_d, verts=res_d["verts"])
        for f in bm.faces[prev_n:]:
            f.material_index = 2
    return _link_mesh("Hero_Tank_GlacisNose", bm, [mats["structural_steel_stand"], mats["era_brick_bolt"], mats["scorch_blackened"]], col)
