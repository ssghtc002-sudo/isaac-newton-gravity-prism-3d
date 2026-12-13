"""hero_dummy_details.py — Feathered Hair Cards, Ribbed Collar/Cuffs, Tear Meniscus, Mouth Interior & Cap Hole Fray (<= 335 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import pistol_contract as C
import studio_animation as SA


def _mesh_obj(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, cast_shadow: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            me.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(me)
    bm.free()
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.parent = parent
    ob.visible_shadow = cast_shadow
    col.objects.link(ob)
    return ob


def build_feathered_hair_cards(hair_obj: Any, body_obj: Any, mat_hair: Any) -> None:
    """Replace smooth clay-blob hair mesh with 3-layer feathered hair-strand cards tucked naturally under cap sweatband."""
    if hair_obj is None or body_obj is None:
        return
    body_bvh = BVHTree.FromPolygons([v.co for v in body_obj.data.vertices], [list(p.vertices) for p in body_obj.data.polygons])
    head_ctr = Vector((0.0, -0.055, 0.665))
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")

    def _proj(pt: Vector, lift: float) -> tuple[Vector, Vector]:
        rad = (pt - head_ctr).normalized() if (pt - head_ctr).length > 1e-4 else Vector((1.0, 0.0, 0.0))
        loc, nrm, _, _ = body_bvh.find_nearest(pt, 0.045)
        if loc is not None:
            out_n = nrm.normalized() if nrm.dot(rad) >= 0.0 else rad
            return loc + out_n * lift, out_n
        return pt + rad * lift, rad

    def _add_card(root_pt: Vector, length: float, width: float, lift: float, sweep_y: float, flare: float, curl: float) -> None:
        nv = 7
        rows: list[tuple[Any, Any, Any]] = []
        for iv in range(nv + 1):
            v = iv / float(nv)
            # Natural tapered hair ribbon: full at root/mid, smoothly pointed at tip
            hw = 0.5 * width * (0.85 + 0.25 * math.sin(math.pi * min(1.0, v * 1.15))) * (1.0 - 0.82 * (v ** 2.1))
            y_off = sweep_y * (v ** 1.25) + curl * math.sin(math.pi * v)
            z_off = -length * v
            pt = Vector((root_pt.x, root_pt.y + y_off, root_pt.z + z_off))
            c_lift = lift + flare * (v ** 1.4) * (1.0 - 0.35 * v)
            cp, out_n = _proj(pt, c_lift)
            tang = Vector((0.0, sweep_y, -length)).normalized()
            side = out_n.cross(tang)
            side = side.normalized() if side.length > 1e-5 else Vector((0.0, 1.0, 0.0))
            v_l = bm.verts.new(cp - side * hw - out_n * (0.00025 * width / 0.008))
            v_c = bm.verts.new(cp + out_n * (0.00035 * (1.0 - 0.6 * v)))
            v_r = bm.verts.new(cp + side * hw - out_n * (0.00025 * width / 0.008))
            rows.append((v_l, v_c, v_r))
        for iv in range(nv):
            v0, v1 = iv / float(nv), (iv + 1) / float(nv)
            a0, b0, c0 = rows[iv]
            a1, b1, c1 = rows[iv + 1]
            for quad, us in (((a0, b0, b1, a1), (0.0, 0.5, 0.5, 0.0)), ((b0, c0, c1, b1), (0.5, 1.0, 1.0, 0.5))):
                f = bm.faces.new(quad)
                f.smooth = True
                for lp, u_val, v_val in zip(f.loops, us, (v0, v0, v1, v1)):
                    lp[uv_lay].uv = (u_val, v_val)

    # 3 staggered depth layers across BOTH temples (front sideburns -> above/behind ears) + back nape under cap
    for side_s in (-1.0, 1.0):
        for layer, (lift, flare, w_mul, n_cards) in enumerate(((0.0007, 0.0004, 1.15, 22), (0.0017, 0.0012, 0.95, 24), (0.0028, 0.0020, 0.72, 18))):
            for k in range(n_cards):
                u = (k + 0.5) / float(n_cards)
                # Sweep from front temple (-0.098) past sideburn & ear (-0.045) toward rear (+0.018)
                y_r = -0.100 + 0.118 * u + 0.003 * math.sin(k * 2.7 + layer)
                z_r = 0.714 - 0.008 * u + 0.003 * math.cos(k * 3.1 + layer)
                x_r = side_s * (0.068 + 0.010 * math.sin(math.pi * u))
                # Shorter tapered sideburn in front of ear; medium tuck above ear; slightly longer behind ear
                if y_r < -0.068:
                    ln = (0.056 + 0.016 * (1.0 - C.smoothstep(-0.100, -0.068, y_r))) * (0.84 + 0.28 * ((k * 7 + layer * 3) % 5) / 4.0)
                    sw = 0.005 + 0.004 * layer
                elif y_r < -0.028:
                    ln = (0.042 + 0.014 * ((k * 5 + layer) % 4) / 3.0)
                    sw = 0.011 + 0.004 * layer
                else:
                    ln = (0.064 + 0.018 * ((k * 3 + layer) % 4) / 3.0)
                    sw = 0.008
                wd = (0.0075 + 0.0032 * ((k * 5 + layer) % 3) / 2.0) * w_mul
                curl = 0.0022 * math.sin(k * 1.9 + layer * 2.3)
                _add_card(Vector((x_r, y_r, z_r)), ln, wd, lift, sw, flare, curl)

    # Rear nape base layer tucked under back of cap (prevents any bald seam at neck/ears)
    for k in range(24):
        ang = math.radians(-58.0 + 116.0 * k / 23.0)
        x_r = 0.072 * math.sin(ang)
        y_r = -0.048 + 0.078 * math.cos(ang)
        _add_card(Vector((x_r, y_r, 0.704)), 0.068 + 0.012 * (k % 3), 0.011, 0.0014, 0.004, 0.0008, 0.0015 * math.sin(k * 2.1))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    old_me = hair_obj.data
    me = bpy.data.meshes.new("Dummy_Hair_StrandCards_Mesh")
    if mat_hair is not None:
        me.materials.append(mat_hair)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(me)
    bm.free()
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    hair_obj.modifiers.clear()
    hair_obj.data = me
    hair_obj.visible_shadow = False  # Feathered cards avoid harsh clay shadow blocks on temple skin
    if old_me and old_me.users == 0:
        bpy.data.meshes.remove(old_me)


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


def build_cap_hole_fray(
    name: str, crown_obj: Any, hloc: Vector, n_loc: Vector, rad: float, is_exit: bool,
    mat_shred: Any, mat_burn: Any, col: Any, cap_rig: Any,
) -> Any:
    """Build tiny curled frayed crimson & charred cotton fabric wisps anchored directly into bullet-hole rims."""
    bm = bmesh.new()
    xf = Matrix.Translation(hloc) @ n_loc.to_track_quat("Z", "Y").to_matrix().to_4x4()
    n_fibers = 20 if is_exit else 16
    for k in range(n_fibers):
        th = 2.0 * math.pi * k / float(n_fibers) + 0.19 * math.sin(2.7 * k)
        ca, sa = math.cos(th), math.sin(th)
        ln = (0.0030 + 0.0032 * ((k * 5 + 1) % 4) / 3.0) if is_exit else (0.0020 + 0.0024 * ((k * 3 + 2) % 4) / 3.0)
        w0 = 0.00055 + 0.00035 * ((k * 7) % 3) / 2.0
        curl_z = (0.0028 if is_exit else 0.0012) * (0.65 + 0.55 * ((k * 3) % 3) / 2.0)
        out_dir = 1.0 if (is_exit or (k % 3 != 0)) else -0.45  # Entry hole has both inward & outward frayed wisps
        rows: list[tuple[Any, Any]] = []
        for iv in range(5):
            u = iv / 4.0
            r_cur = rad * (0.90 if not is_exit else 0.94) + out_dir * ln * (u ** 0.85)
            z_cur = 0.0004 + curl_z * math.sin(0.68 * math.pi * u) + (0.0012 * u if is_exit else -0.0004 * (1.0 - out_dir) * u)
            tang_j = 0.0009 * math.sin(4.5 * u + k * 1.7) * u
            hw = 0.5 * w0 * (1.0 - 0.84 * (u ** 1.3))
            p_c = Vector((r_cur * ca - tang_j * sa, r_cur * sa + tang_j * ca, z_cur))
            p_side = Vector((-sa, ca, 0.0)) * hw
            rows.append((bm.verts.new(p_c - p_side), bm.verts.new(p_c + p_side)))
        mi = 0 if (k % 4 != 3) else 1
        for iv in range(4):
            f = bm.faces.new((rows[iv][0], rows[iv][1], rows[iv + 1][1], rows[iv + 1][0]))
            f.material_index, f.smooth = mi, True
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    ob = _mesh_obj(name, bm, [mat_shred, mat_burn], col, cap_rig, cast_shadow=False)
    SA.keyframe_visibility(ob, [(C.EV["dummy_hat_bonk"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return ob
