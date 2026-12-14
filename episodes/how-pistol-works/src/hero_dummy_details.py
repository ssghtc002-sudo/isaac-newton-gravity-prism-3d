"""hero_dummy_details.py — Full Scalp Hair, Ribbed Collar/Cuffs, Tear Meniscus, Mouth & Lined Cap Crown (<= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import pistol_contract as C


def _mesh_obj(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, cast_shadow: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None: me.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.parent, ob.visible_shadow = parent, cast_shadow
    col.objects.link(ob)
    return ob


def build_feathered_hair_cards(hair_obj: Any, body_obj: Any, mat_hair: Any) -> None:
    """Build full short-cropped dark-brown hair: form-fitting scalp cap + layered crown, hairline, temple & nape cards."""
    if hair_obj is None or body_obj is None: return
    body_bvh = BVHTree.FromPolygons([v.co for v in body_obj.data.vertices], [list(p.vertices) for p in body_obj.data.polygons])
    head_ctr, bm = Vector((0.0, -0.055, 0.665)), bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")

    def _proj(pt: Vector, lift: float) -> tuple[Vector, Vector]:
        rad = (pt - head_ctr).normalized() if (pt - head_ctr).length > 1e-4 else Vector((1.0, 0.0, 0.0))
        loc, nrm, _, _ = body_bvh.find_nearest(pt, 0.045)
        if loc is not None:
            out_n = nrm.normalized() if nrm.dot(rad) >= 0.0 else rad
            return loc + out_n * lift, out_n
        return pt + rad * lift, rad

    def _hairline_z(x: float, y: float) -> float:
        fw = C.smoothstep(-0.082, -0.118, y)
        return 0.642 + 0.068 * fw + 0.005 * math.exp(-(((abs(x) - 0.044) / 0.018) ** 2)) * fw

    # 1. Form-fitting solid dark-brown base scalp cap covering ENTIRE upper scalp, crown & back (UV.x > 2 -> opaque)
    nu_s, nv_s, s_grid = 36, 14, []
    for iv in range(nv_s + 1):
        v, row_s = iv / float(nv_s), []
        elev = (1.0 - v) * 0.5 * math.pi
        rx, ry, lift_s = 0.075 * math.cos(elev), 0.098 * math.cos(elev), 0.00035 + 0.00125 * C.smoothstep(0.98, 0.76, v)
        for iu in range(nu_s):
            th = 2.0 * math.pi * iu / float(nu_s)
            sx, sy = math.sin(th), -math.cos(th)
            yb = -0.045 - 0.095 * sy
            z_bot = _hairline_z(0.068 * sx, yb)
            if abs(sx) > 0.75 and -0.072 < yb < -0.015: z_bot = max(z_bot, 0.688)  # Keep cleanly above ears
            cp, _ = _proj(Vector((rx * sx, -0.045 - ry * sy, z_bot + (0.768 - z_bot) * math.sin(elev))), lift_s)
            row_s.append(bm.verts.new(cp))
        s_grid.append(row_s)
    for iv in range(nv_s):
        for iu in range(nu_s):
            f = bm.faces.new((s_grid[iv][iu], s_grid[iv][(iu + 1) % nu_s], s_grid[iv + 1][(iu + 1) % nu_s], s_grid[iv + 1][iu]))
            f.smooth = True
            for lp in f.loops: lp[uv_lay].uv = (2.5 + lp.vert.co.x * 10.0, (lp.vert.co.y + 0.14) * 10.0)

    def _add_card(root_pt: Vector, dir_v: Vector, length: float, width: float, lift: float, flare: float, curl: float) -> None:
        nv, rows = 6, []
        d_u = dir_v.normalized() if dir_v.length > 1e-5 else Vector((0.0, 0.0, -1.0))
        for iv in range(nv + 1):
            v = iv / float(nv)
            hw = 0.5 * width * (0.86 + 0.24 * math.sin(math.pi * min(1.0, v * 1.15))) * (1.0 - 0.80 * (v ** 2.0))
            cp, out_n = _proj(root_pt + d_u * (length * v) + Vector((0.0, curl * math.sin(math.pi * v), 0.0)), lift + flare * (v ** 1.4) * (1.0 - 0.35 * v))
            side = out_n.cross(d_u); side = side.normalized() if side.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            rows.append((bm.verts.new(cp - side * hw - out_n * 0.00020), bm.verts.new(cp + out_n * (0.00032 * (1.0 - 0.55 * v))), bm.verts.new(cp + side * hw - out_n * 0.00020)))
        for iv in range(nv):
            v0, v1, (a0, b0, c0), (a1, b1, c1) = iv / float(nv), (iv + 1) / float(nv), rows[iv], rows[iv + 1]
            for quad, us in (((a0, b0, b1, a1), (0.0, 0.5, 0.5, 0.0)), ((b0, c0, c1, b1), (0.5, 1.0, 1.0, 0.5))):
                f = bm.faces.new(quad); f.smooth = True
                for lp, u_val, v_val in zip(f.loops, us, (v0, v0, v1, v1)): lp[uv_lay].uv = (u_val, v_val)

    # 2. Layered short-cropped crown & upper-scalp cards (sweeping naturally forward/outward, ZERO bald dome!)
    for ring_i, (z_ring, n_c, ln_b, w_b, lf_b) in enumerate((
        (0.758, 16, 0.026, 0.011, 0.0017), (0.746, 24, 0.028, 0.011, 0.0019),
        (0.733, 30, 0.030, 0.010, 0.0020), (0.720, 32, 0.024, 0.009, 0.0018),
    )):
        for k in range(n_c):
            th = 2.0 * math.pi * (k + 0.5 * (ring_i % 2)) / float(n_c)
            sx, sy = math.sin(th), -math.cos(th)
            rad_z = max(0.014, math.sqrt(max(0.0, 1.0 - ((z_ring - 0.665) / 0.103) ** 2)))
            rp = Vector((0.072 * rad_z * sx, -0.045 - 0.094 * rad_z * sy, z_ring))
            dv = Vector((0.35 * sx + 0.18, -0.78 * max(0.15, sy) - 0.25, -0.58))
            _add_card(rp, dv, ln_b * (0.86 + 0.24 * ((k * 5 + ring_i) % 4) / 3.0), w_b, lf_b, 0.0009, 0.0014 * math.sin(k * 1.9))

    # 3. Natural feathered tapered front-hairline fringe above forehead (soft organic edge, ZERO bald seam!)
    for k in range(28):
        u = (k + 0.5) / 28.0
        px = -0.064 + 0.128 * u
        py = -0.140 + 0.042 * ((2.0 * u - 1.0) ** 2)
        pz = 0.718 + 0.006 * math.cos(math.pi * (2.0 * u - 1.0)) + 0.002 * math.sin(k * 2.9)
        ln = (0.016 + 0.007 * ((k * 7) % 4) / 3.0) * (1.0 - 0.18 * abs(2.0 * u - 1.0))
        dv = Vector((0.28 * (2.0 * u - 1.0) + 0.15, -0.45, -0.88))
        _add_card(Vector((px, py, pz)), dv, ln, 0.0078, 0.0014 + 0.0006 * (k % 2), 0.0008, 0.0012 * math.sin(k * 2.3))

    # 4. Blended temple/sideburn & rear nape cards starting high (z=0.730) so ZERO chopped horizontal temple wall!
    for side_s in (-1.0, 1.0):
        for layer, (lift, flare, w_mul, n_cards) in enumerate(((0.0010, 0.0005, 1.10, 20), (0.0020, 0.0012, 0.90, 20))):
            for k in range(n_cards):
                u = (k + 0.5) / float(n_cards)
                y_r = -0.104 + 0.122 * u + 0.003 * math.sin(k * 2.7 + layer)
                z_r = 0.728 - 0.014 * u + 0.004 * math.cos(k * 3.1 + layer)
                x_r = side_s * (0.067 + 0.010 * math.sin(math.pi * u))
                ln = (0.058 if y_r < -0.068 else (0.048 if y_r < -0.028 else 0.068)) * (0.86 + 0.24 * ((k * 5 + layer) % 4) / 3.0)
                sw = 0.008 + 0.004 * layer
                _add_card(Vector((x_r, y_r, z_r)), Vector((0.0, sw, -ln)), ln, 0.0085 * w_mul, lift, flare, 0.0018 * math.sin(k * 1.9))
    for k in range(22):
        ang = math.radians(-58.0 + 116.0 * k / 21.0)
        _add_card(Vector((0.072 * math.sin(ang), -0.048 + 0.078 * math.cos(ang), 0.716)), Vector((0.0, 0.004, -0.070)), 0.070 + 0.010 * (k % 3), 0.011, 0.0015, 0.0008, 0.0014 * math.sin(k * 2.1))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    old_me = hair_obj.data
    me = bpy.data.meshes.new("Dummy_Hair_StrandCards_Mesh")
    if mat_hair is not None: me.materials.append(mat_hair)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    hair_obj.modifiers.clear(); hair_obj.data = me; hair_obj.visible_shadow = False
    if old_me and old_me.users == 0: bpy.data.meshes.remove(old_me)


def build_ribbed_collar_and_cuffs(
    col: Any, bust_rig: Any, body_obj: Any, shirt_obj: Any, mat_rib: Any, mat_seam: Any,
) -> list[Any]:
    """Build smooth thickened 18mm ribbed crew-neck collar, two distinct 45mm ribbed wrist cuffs & stitched shoulder seams."""
    body_bvh = BVHTree.FromPolygons([v.co for v in body_obj.data.vertices], [list(p.vertices) for p in body_obj.data.polygons])
    deps = bpy.context.evaluated_depsgraph_get()
    ev_s = shirt_obj.evaluated_get(deps)
    me_se = ev_s.to_mesh()
    shirt_bvh = BVHTree.FromPolygons([v.co for v in me_se.vertices], [list(p.vertices) for p in me_se.polygons])

    # 1. Separate clean 18mm tall snug ribbed crew-neck collar band (64 radial segs x 8 rings, 2.2mm Solidify + Bevel)
    bm_c = bmesh.new(); uv_c = bm_c.loops.layers.uv.new("UVMap")
    nu, nv, cx_n, cy_n, grid_c = 64, 8, -0.0060, -0.0410, []
    for iv in range(nv + 1):
        v = iv / float(nv)
        row: list[Any] = []
        for iu in range(nu):
            th = 2.0 * math.pi * iu / float(nu); ca, sa = math.cos(th), math.sin(th)
            pz = 0.4915 + 0.0095 * sa + 0.0020 * math.cos(2.0 * th) + 0.0175 * v
            r_nom = 0.0648 - 0.0070 * (v ** 0.85) + 0.0024 * math.cos(2.0 * th) + 0.0010 * math.sin(math.pi * v)
            cand, rad = Vector((cx_n + r_nom * ca, cy_n + r_nom * sa, pz)), Vector((ca, sa, 0.0))
            nloc, _, _, _ = body_bvh.find_nearest(cand, 0.035)
            if nloc is not None:
                gap, min_gap = (cand - nloc).dot(rad), 0.0020 - 0.0008 * v
                if gap < min_gap: cand += rad * (min_gap - gap)
                elif gap > min_gap + 0.0022: cand -= rad * (gap - (min_gap + 0.0022)) * 0.72
            row.append(bm_c.verts.new(cand))
        grid_c.append(row)
    for iv in range(nv):
        v0, v1 = iv / float(nv), (iv + 1) / float(nv)
        for iu in range(nu):
            iun, u0, u1 = (iu + 1) % nu, iu / float(nu), (iu + 1) / float(nu)
            f = bm_c.faces.new((grid_c[iv][iu], grid_c[iv][iun], grid_c[iv + 1][iun], grid_c[iv + 1][iu]))
            f.smooth = True
            for lp, uv_val in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_c].uv = uv_val
    collar = _mesh_obj("Dummy_Shirt_Collar", bm_c, [mat_rib], col, bust_rig, cast_shadow=True)
    c_sol = collar.modifiers.new("CollarSolid", "SOLIDIFY")
    c_sol.thickness, c_sol.offset, c_sol.use_even_offset = 0.0022, 1.0, True
    c_bev = collar.modifiers.new("CollarBevel", "BEVEL")
    c_bev.width, c_bev.segments, c_bev.limit_method = 0.0006, 2, "ANGLE"
    c_sub = collar.modifiers.new("CollarSub", "SUBSURF"); c_sub.levels, c_sub.render_levels = 1, 1

    # 2. Two fitted 44mm ribbed sage-green wrist cuffs ray-conformed to exact OVAL wrist/sleeve cross-sections (ZERO air gap!)
    cuffs: list[Any] = []
    cuff_specs = (
        ("Dummy_Shirt_Cuff_L", Vector((0.275, -0.184, 0.111)), Vector((0.285, -0.228, 0.095)), 0.0275, 0.0255),
        ("Dummy_Shirt_Cuff_R", Vector((-0.282, -0.240, 0.170)), Vector((-0.292, -0.284, 0.155)), 0.0268, 0.0248),
    )
    for cname, p_top, p_bot, r_top, r_bot in cuff_specs:
        bm_k = bmesh.new(); uv_k = bm_k.loops.layers.uv.new("UVMap")
        axis = (p_bot - p_top).normalized()
        u_ax = axis.cross(Vector((0.0, 0.0, 1.0))).normalized()
        v_ax = u_ax.cross(axis).normalized()
        n_rad, n_len, g_k = 48, 10, []
        for il in range(n_len + 1):
            t = il / float(n_len); ctr = p_top.lerp(p_bot, t)
            r_fb = C.lerp(r_top, r_bot, t ** 0.9)
            sw_w = 1.0 - C.smoothstep(0.10, 0.60, t)  # Blend onto shirt sleeve at top, hug oval skin at wrist edge
            row_k: list[Any] = []
            for ir in range(n_rad):
                th = 2.0 * math.pi * ir / float(n_rad)
                rad = u_ax * math.cos(th) + v_ax * math.sin(th)
                ro = ctr + rad * 0.068
                hb, _, _, _ = body_bvh.ray_cast(ro, -rad, 0.072)
                hs, _, _, _ = shirt_bvh.ray_cast(ro, -rad, 0.072)
                rb = (hb - ctr).dot(rad) if hb is not None else r_fb
                rs = (hs - ctr).dot(rad) if hs is not None else rb
                r_tgt = max(rb + 0.0007, C.lerp(rb + 0.0007, max(rb + 0.0009, rs + 0.0004), sw_w))
                r_tgt = C.clamp(r_tgt, 0.0175, 0.0335) + 0.0003 * math.sin(math.pi * t)
                row_k.append(bm_k.verts.new(ctr + rad * r_tgt))
            g_k.append(row_k)
        for il in range(n_len):
            v0, v1 = il / float(n_len), (il + 1) / float(n_len)
            for ir in range(n_rad):
                irn, u0, u1 = (ir + 1) % n_rad, ir / float(n_rad), (ir + 1) / float(n_rad)
                f = bm_k.faces.new((g_k[il][ir], g_k[il][irn], g_k[il + 1][irn], g_k[il + 1][ir]))
                f.smooth = True
                for lp, uv_val in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_k].uv = uv_val
        bmesh.ops.smooth_vert(bm_k, verts=bm_k.verts, factor=0.35, use_axis_x=True, use_axis_y=False, use_axis_z=True)
        cuff = _mesh_obj(cname, bm_k, [mat_rib], col, bust_rig, cast_shadow=True)
        k_sol = cuff.modifiers.new("CuffSolid", "SOLIDIFY")
        k_sol.thickness, k_sol.offset, k_sol.use_even_offset = 0.0022, 1.0, True
        k_bev = cuff.modifiers.new("CuffBevel", "BEVEL")
        k_bev.width, k_bev.segments, k_bev.limit_method = 0.0006, 2, "ANGLE"
        k_sub = cuff.modifiers.new("CuffSub", "SUBSURF"); k_sub.levels, k_sub.render_levels = 1, 1
        cuffs.append(cuff)

    # 3. Subtle stitched shoulder-ridge & collar-join seam cords conformed to shirt surface
    bm_sm = bmesh.new()

    def _add_seam_cord(pts_raw: list[Vector], rad: float, lift: float) -> None:
        samps: list[tuple[Vector, Vector]] = []
        for p in pts_raw:
            loc, nrm, _, _ = shirt_bvh.find_nearest(p, 0.045)
            if loc is not None:
                n = nrm.normalized() if nrm.length > 1e-5 else Vector((0.0, -1.0, 0.0))
                samps.append((loc + n * lift, n))
        if len(samps) < 3: return
        rings: list[list[Any]] = []
        for idx, (c, n) in enumerate(samps):
            t_v = (samps[min(idx + 1, len(samps) - 1)][0] - samps[max(idx - 1, 0)][0]).normalized()
            b = n.cross(t_v); b = b.normalized() if b.length > 1e-5 else Vector((0.0, 1.0, 0.0))
            rings.append([bm_sm.verts.new(c + b * (rad * math.cos(a)) + n * (rad * 0.55 * math.sin(a))) for a in (0.0, 1.047, 2.094, 3.1416, 4.189, 5.236)])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(6): bm_sm.faces.new((r0[k], r0[(k + 1) % 6], r1[(k + 1) % 6], r1[k])).smooth = True

    for sgn in (-1.0, 1.0):
        _add_seam_cord([Vector((sgn * (0.070 + 0.118 * (k / 16.0)), -0.045 - 0.008 * (k / 16.0), 0.490 - 0.042 * ((k / 16.0) ** 1.3))) for k in range(17)], 0.0009, 0.0004)
        _add_seam_cord([Vector((sgn * (0.172 + 0.014 * math.sin(math.pi * k / 14.0)), -0.118 + 0.052 * (k / 14.0), 0.345 + 0.108 * (k / 14.0))) for k in range(15)], 0.0008, 0.0004)
    seams = _mesh_obj("Dummy_Shirt_Seams", bm_sm, [mat_seam], col, bust_rig, cast_shadow=False)
    ev_s.to_mesh_clear()
    return [collar, *cuffs, seams]


def build_tear_meniscus_and_mouth(
    col: Any, bust_rig: Any, mat_tear: Any, mat_mouth: Any,
) -> tuple[Any, Any]:
    """Build 0.9mm wet lower-eyelid tear meniscus on visible rim + continuous lit crimson oral cavity & matte-wet tongue."""
    bm_t = bmesh.new()
    for cx, cy, cz in ((0.0350, -0.1197, 0.6634), (-0.0212, -0.1236, 0.6669)):
        r_eye, rings = 0.01242, []
        for k in range(17):
            u = k / 16.0; th = math.radians(-42.0 + 84.0 * u); el = math.radians(-6.5 - 5.5 * math.sin(math.pi * u))
            c_pt = Vector((cx + r_eye * math.cos(el) * math.sin(th), cy - r_eye * math.cos(el) * math.cos(th), cz + r_eye * math.sin(el)))
            n_out = (c_pt - Vector((cx, cy, cz))).normalized()
            rad_m = 0.00048 * (0.40 + 0.60 * math.sin(math.pi * u))
            rings.append([bm_t.verts.new(c_pt + n_out * (0.00025 + rad_m * math.cos(a)) + Vector((0.0, 0.0, rad_m * math.sin(a)))) for a in (0.0, 1.047, 2.094, 3.1416, 4.189, 5.236)])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for j in range(6): bm_t.faces.new((r0[j], r0[(j + 1) % 6], r1[(j + 1) % 6], r1[j])).smooth = True
    tear_obj = _mesh_obj("Dummy_TearMeniscus", bm_t, [mat_tear], col, bust_rig, cast_shadow=False)

    # Matte-wet sculpted dark-pink tongue (clearly visible behind lower teeth) + continuous curved crimson oral cavity back/side wall!
    bm_m = bmesh.new()
    res_tg = bmesh.ops.create_uvsphere(bm_m, u_segments=24, v_segments=14, radius=1.0)
    for v in res_tg["verts"]:
        px, py, pz = v.co.x * 0.0155, v.co.y * 0.0165, v.co.z * 0.0076
        groove = -0.0014 * math.exp(-((px / 0.0038) ** 2)) if pz > 0.0 else 0.0
        v.co = Vector((0.002 + px, -0.1155 + py, 0.5915 + pz + groove - 0.0016 * max(0.0, -py / 0.0165)))
    # Continuous curved crimson oral-cavity backing wall behind teeth & tongue (y in [-0.110..-0.096], z in [0.581..0.617])
    res_cav = bmesh.ops.create_uvsphere(bm_m, u_segments=24, v_segments=16, radius=1.0)
    for v in res_cav["verts"]:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        bowl = 0.0035 * (vx * vx + vz * vz)
        cy_v = (-0.110 + bowl) if vy < 0.0 else (-0.104 + 0.008 * vy)
        v.co = Vector((0.002 + vx * 0.022, cy_v, 0.5990 + vz * 0.0180))
    mouth_obj = _mesh_obj("Dummy_MouthInterior", bm_m, [mat_mouth], col, bust_rig, cast_shadow=False)
    return tear_obj, mouth_obj


def clean_cap_crown_and_liner(crown_o: Any, m_red: Any, m_liner: Any) -> None:
    """Strip stray interior diagonal tapes & original visor stitches, darken sweatband & add solid dark inner dome liner."""
    for md in [m for m in crown_o.modifiers if m.type == "EDGE_SPLIT"]: crown_o.modifiers.remove(md)
    for anm in ("custom_normal", "sharp_edge", "sharp_face"):
        if anm in crown_o.data.attributes: crown_o.data.attributes.remove(crown_o.data.attributes[anm])
    bm_c = bmesh.new(); bm_c.from_mesh(crown_o.data)
    bmesh.ops.remove_doubles(bm_c, verts=bm_c.verts, dist=1e-4); bm_c.faces.ensure_lookup_table()
    vis, del_f = set(), []
    for f0 in bm_c.faces:
        if f0.index in vis: continue
        st, isl = [f0], []; vis.add(f0.index)
        while st:
            cf = st.pop(); isl.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in vis: vis.add(nf.index); st.append(nf)
        pts = [v.co for f in isl for v in f.verts]
        min_y, max_z = min(p.y for p in pts), max(p.z for p in pts)
        if (460 <= len(isl) <= 600 and max_z > 0.100) or (len(isl) <= 12 and min_y < -0.092):
            del_f.extend(isl)  # Remove stray diagonal interior seam strips & tiny GLB visor stitches!
        elif 2500 <= len(isl) <= 4000 and max_z < 0.055:
            for f in isl: f.material_index = 1  # Dark charcoal cotton sweatband
        else:
            for f in isl: f.material_index = 0
    if del_f: bmesh.ops.delete(bm_c, geom=del_f, context="FACES")
    for v in bm_c.verts:
        if v.co.z > 0.022 and v.co.y < -0.025 and abs(v.co.x) < 0.050:
            ax, wz = abs(v.co.x), C.smoothstep(0.022, 0.040, v.co.z) * C.smoothstep(0.124, 0.108, v.co.z)
            v.co.y += 0.36 * (math.sqrt(ax * ax + 0.016 ** 2) - ax - 0.0095) * math.exp(-((ax / 0.028) ** 2)) * wz
        if v.co.z > 0.040 and v.co.y > -0.095:
            tp = C.smoothstep(0.040, 0.125, v.co.z)
            v.co.x *= (1.0 - 0.075 * tp)
            v.co.y, v.co.z = 0.014 + (v.co.y - 0.014) * (1.0 - 0.050 * tp), 0.040 + (v.co.z - 0.040) * (1.0 - 0.045 * tp)
            if (r_ap := math.hypot(v.co.x, v.co.y - 0.017)) < 0.015 and v.co.z > 0.118:
                v.co.z -= 0.0028 * (1.0 - C.smoothstep(0.002, 0.015, r_ap))
    nu, nv, l_grid = 32, 9, []
    for iv in range(nv + 1):
        el = 0.5 * math.pi * (iv / float(nv))
        rx, ry, cz = 0.076 * math.cos(el), 0.088 * math.cos(el), 0.012 + 0.098 * math.sin(el)
        l_grid.append([bm_c.verts.new((rx * math.sin(2.0 * math.pi * iu / nu), 0.004 - ry * math.cos(2.0 * math.pi * iu / nu), cz)) for iu in range(nu)])
    for iv in range(nv):
        for iu in range(nu):
            iun = (iu + 1) % nu
            fl = bm_c.faces.new((l_grid[iv][iun], l_grid[iv][iu], l_grid[iv + 1][iu], l_grid[iv + 1][iun]))
            fl.material_index, fl.smooth = 1, True
    for e in bm_c.edges: e.smooth = True
    for f in bm_c.faces: f.smooth = True
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    old_me, me_new = crown_o.data, bpy.data.meshes.new("Cap_Crown_Lined_Mesh")
    for m in (m_red, m_liner or m_red):
        if m is not None: me_new.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm_c.to_mesh(me_new); bm_c.free(); me_new.update()
    me_new.polygons.foreach_set("use_smooth", [True] * len(me_new.polygons))
    crown_o.data = me_new
    if old_me and old_me.users == 0: bpy.data.meshes.remove(old_me)
