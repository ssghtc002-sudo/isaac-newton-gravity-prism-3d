"""flashbang_char_hair.py — Dense Skin-Rooted 3D Eyebrows, Soft Sub-Brow Pigment & Curved Clumped 3D Eyelashes (<= 320 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]


def _hash(i: int, salt: float) -> float:
    x = math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
    return x - math.floor(x)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _build_espresso_hair_mat() -> Any:
    """Matte dark-espresso 3D hair (`(0.010,0.007,0.005)`, Rough 0.62, Spec 0.10, zero plastic glint)."""
    mat = bpy.data.materials.get("Mat_FB_3D_Hair_Espresso") or bpy.data.materials.new("Mat_FB_3D_Hair_Espresso")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, ns, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMix"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 340.0, 5.0, 0.68
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.0075, 0.0052, 0.0036, 1.0), (0.0135, 0.0094, 0.0066, 1.0)
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    for k, v in (("Roughness", 0.62), ("Specular IOR Level", 0.10), ("IOR", 1.50), ("Metallic", 0.0), ("Coat Weight", 0.0), ("Sheen Weight", 0.0), ("Emission Strength", 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_tapered_strand(bm: Any, pts: list[Vector], r_root: float, r_tip: float, segs: int = 3, out_v_groups: list[tuple[Any, list[tuple[str, float]]]] | None = None, weights: list[tuple[str, float]] | None = None) -> None:
    """Build a watertight tapered 3D hair strand with pointed tip and per-vertex rig weights."""
    rings, n, u_v = [], len(pts), None
    for i, p in enumerate(pts):
        t = i / max(1, n - 1); rad = r_root * (1.0 - t) + r_tip * t
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if tang.length < 1e-6: tang = Vector((0.0, -1.0, 0.0))
        u_v = tang.cross(Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.85 else Vector((1.0, 0.0, 0.0))).normalized() if u_v is None else (u_v - tang * u_v.dot(tang)).normalized()
        v_v = tang.cross(u_v).normalized()
        rings.append([bm.verts.new(p + (u_v * math.cos(2.0 * math.pi * k / segs) + v_v * math.sin(2.0 * math.pi * k / segs)) * rad) for k in range(segs)])
    for i in range(n - 1):
        for k in range(segs): nk = (k + 1) % segs; bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    v_tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * (r_tip * 1.6))
    for k in range(segs): nk = (k + 1) % segs; bm.faces.new((rings[-1][k], rings[-1][nk], v_tip))
    if out_v_groups is not None and weights:
        for ring in rings:
            for v in ring: out_v_groups.append((v, weights))
        out_v_groups.append((v_tip, weights))


def _body_poly_weights(body_obj: Any, poly_idx: int, vg_map: dict[int, str], cache: dict[int, list[tuple[str, float]]]) -> list[tuple[str, float]]:
    if poly_idx in cache: return cache[poly_idx]
    poly = body_obj.data.polygons[poly_idx]; acc: dict[str, float] = {}; inv_n = 1.0 / max(1, len(poly.vertices))
    for vi in poly.vertices:
        for g in body_obj.data.vertices[vi].groups:
            gn = vg_map.get(g.group)
            if gn and not gn.startswith(("UnderClothes", "Delete", "Mask_")) and g.weight > 0.004:
                acc[gn] = acc.get(gn, 0.0) + g.weight * inv_n
    ws = sorted(((k, v) for k, v in acc.items() if v > 0.004), key=lambda x: x[1], reverse=True)
    cache[poly_idx] = ws
    return ws


def _extract_src_weights(src_obj: Any, xf: Any) -> list[tuple[Vector, list[tuple[str, float]]]]:
    vg_map = {vg.index: vg.name for vg in src_obj.vertex_groups}
    out: list[tuple[Vector, list[tuple[str, float]]]] = []
    for v in src_obj.data.vertices:
        ws = [(vg_map[g.group], g.weight) for g in v.groups if g.group in vg_map and g.weight > 0.005]
        if ws: out.append((xf @ v.co, ws))
    return out


def _finalize_hair_obj(name: str, bm: Any, v_weights: list[tuple[Any, list[tuple[str, float]]]], mat: Any, body_obj: Any, arm: Any, col: Any, shadow: bool = False) -> Any:
    bm.verts.index_update(); idx_weights = [(v.index, ws) for v, ws in v_weights]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update()
    obj = bpy.data.objects.new(name, me); obj.parent = arm
    obj.matrix_parent_inverse, obj.matrix_local, obj.visible_shadow = body_obj.matrix_parent_inverse.copy(), body_obj.matrix_local.copy(), bool(shadow)
    col.objects.link(obj); dst_vgs: dict[str, Any] = {}
    for vi, ws in idx_weights:
        for gn, wt in ws:
            vg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = vg; vg.add([vi], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = arm
    return obj


def _build_3d_eyebrows(brow_src: Any, body_obj: Any, bvh_body: Any, vg_map: dict[int, str], w_cache: dict[int, list[tuple[str, float]]], arm: Any, col: Any, mat: Any) -> Any:
    """Generate ~2,200+ dense fine skin-rooted 3D brow hairs w/ feathered medial roots & natural tapered tail (ZERO pigment streak!)."""
    xf = body_obj.matrix_world.inverted() @ brow_src.matrix_world
    bm = bmesh.new(); v_weights: list[tuple[Any, list[tuple[str, float]]]] = []
    me = brow_src.data; polys = list(me.polygons); seed_i = 0
    for side in (-1.0, 1.0):
        side_polys = [p for p in polys if ((xf @ p.center).x * side) > 0.004]
        if not side_polys: continue
        xs, zs = [(xf @ p.center).x * side for p in side_polys], [(xf @ p.center).z for p in side_polys]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        for p in side_polys:
            vcos = [xf @ me.vertices[vi].co for vi in p.vertices]
            for _ in range(30):
                seed_i += 1; a, b = _hash(seed_i, 1.1), _hash(seed_i, 2.3)
                if len(vcos) >= 4: p_q = vcos[0].lerp(vcos[1], a).lerp(vcos[3].lerp(vcos[2], a), b)
                else:
                    if a + b > 1.0: a, b = 1.0 - a, 1.0 - b
                    p_q = vcos[0] + (vcos[1] - vcos[0]) * a + (vcos[2] - vcos[0]) * b
                u = max(0.0, min(1.0, (p_q.x * side - x0) / max(1e-4, x1 - x0)))
                vz = max(0.0, min(1.0, (p_q.z - z0) / max(1e-4, z1 - z0)))
                # Soft feathered medial root spacing + natural tapered lateral tail (zero needle streak, zero blocky glabella!)
                med_f = _smoothstep(0.0, 0.24, u)
                lat_f = 1.0 - _smoothstep(0.76, 1.0, u)
                vert_f = _smoothstep(0.0, 0.22, vz) * (1.0 - _smoothstep(0.78, 1.0, vz))
                keep_p = (0.14 + 0.86 * (med_f * lat_f)) * (0.28 + 0.72 * vert_f)
                if _hash(seed_i, 3.7) > keep_p: continue
                skin_loc, skin_nrm, fidx, _ = bvh_body.find_nearest(p_q)
                if skin_loc is None: continue
                if skin_nrm.y > 0.0: skin_nrm = -skin_nrm
                out_n = skin_nrm.normalized()
                ang_z = 0.74 * ((1.0 - u) ** 2.0) - 0.34 * max(0.0, u - 0.56) + (0.22 - 0.44 * vz) + (_hash(seed_i, 4.9) - 0.5) * 0.24
                raw_t = Vector((side * math.cos(ang_z), 0.14 * u, math.sin(ang_z)))
                tang = (raw_t - out_n * raw_t.dot(out_n)).normalized()
                taper_len = 0.56 + 0.48 * math.sin(math.pi * max(0.06, min(0.94, u))) * (1.0 - 0.32 * _smoothstep(0.72, 1.0, u))
                length = (0.0056 + 0.0032 * _hash(seed_i, 5.7)) * taper_len
                # Root strictly -1.8mm INSIDE forehead skin, emerging through follicle and hugging softly (+0.18..+0.42mm)!
                prof_n, prof_t = (-0.0018, -0.00005, 0.00040, 0.00036, 0.00016), (0.00, 0.16, 0.48, 0.78, 1.00)
                jit_n = (_hash(seed_i, 6.3) - 0.5) * 0.00018
                pts = [skin_loc + tang * (length * pt) + out_n * (pn + (jit_n if pi >= 2 else 0.0)) for pi, (pt, pn) in enumerate(zip(prof_t, prof_n))]
                ws = _body_poly_weights(body_obj, fidx, vg_map, w_cache)
                r0 = 0.000060 * (0.78 + 0.36 * _hash(seed_i, 7.1)) * (0.82 + 0.18 * med_f * lat_f)
                _add_tapered_strand(bm, pts, r0, 0.000013, segs=3, out_v_groups=v_weights, weights=ws)
    return _finalize_hair_obj("Dummy_3D_Eyebrows", bm, v_weights, mat, body_obj, arm, col, shadow=False)


def _extract_lid_roots(comp_pts: list[Vector], n_bins: int) -> list[Vector]:
    xs = [p.x for p in comp_pts]; x_min, x_max = min(xs), max(xs); bins: list[Vector] = []
    for bi in range(n_bins):
        xa, xb = x_min + (x_max - x_min) * (bi / n_bins), x_min + (x_max - x_min) * ((bi + 1) / n_bins)
        cand = [p for p in comp_pts if xa <= p.x <= xb + 1e-6]
        if not cand: continue
        cand.sort(key=lambda p: p.y, reverse=True)
        top_k = cand[: max(1, min(2, len(cand)))]
        bins.append(sum(top_k, Vector((0.0, 0.0, 0.0))) / float(len(top_k)))
    return bins


def _build_3d_eyelashes(lash_src: Any, body_obj: Any, arm: Any, col: Any, mat: Any) -> Any:
    """Natural curved micro-clumped 3D eyelashes (denser/longer outer upper sweep, delicate lower wisps, ZERO comb pins)."""
    xf = body_obj.matrix_world.inverted() @ lash_src.matrix_world
    src_ws = _extract_src_weights(lash_src, xf)
    bm_in = bmesh.new(); bm_in.from_mesh(lash_src.data); bm_in.verts.ensure_lookup_table()
    visited: set[int] = set(); comps: list[list[Vector]] = []
    for v in bm_in.verts:
        if v.index in visited: continue
        st, comp = [v], []; visited.add(v.index)
        while st:
            cur = st.pop(); comp.append(xf @ cur.co)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in visited: visited.add(nb.index); st.append(nb)
        comps.append(comp)
    bm_in.free()

    bm = bmesh.new(); v_weights: list[tuple[Any, list[tuple[str, float]]]] = []; seed_i = 1000
    for comp in comps:
        if len(comp) < 8: continue
        cx, cz = sum(p.x for p in comp) / len(comp), sum(p.z for p in comp) / len(comp)
        side, is_upper = (1.0 if cx > 0.0 else -1.0), (cz > 1.7000)
        roots = _extract_lid_roots(comp, 20 if is_upper else 14)
        if len(roots) < 2: continue
        n_strands, n_clumps = (96, 24) if is_upper else (44, 15)
        clump_u = [(ci + 0.25 + 0.50 * _hash(ci + (0 if is_upper else 50), 8.1)) / n_clumps for ci in range(n_clumps)]
        clump_len = [0.82 + 0.34 * _hash(ci + (100 if is_upper else 150), 9.3) for ci in range(n_clumps)]
        for si in range(n_strands):
            seed_i += 1; ci = int((si / n_strands) * n_clumps)
            u_raw = (si + 0.2 + 0.6 * _hash(seed_i, 0.7)) / n_strands
            u = max(0.01, min(0.99, u_raw + (clump_u[ci] - u_raw) * 0.28))
            pos_f = u * (len(roots) - 1); i0 = min(len(roots) - 2, int(pos_f))
            root = roots[i0].lerp(roots[i0 + 1], pos_f - i0); lat = u if side > 0.0 else (1.0 - u)
            env = (0.48 + 0.62 * (max(0.0, math.sin(math.pi * (0.08 + 0.80 * lat))) ** 0.85)) * (0.78 + 0.42 * lat) * clump_len[ci]
            fan_x = side * (0.14 + 0.72 * lat) + (clump_u[ci] - u) * (2.6 if is_upper else 1.8) + (_hash(seed_i, 1.7) - 0.5) * 0.14
            jz = (_hash(seed_i, 2.9) - 0.5) * 0.10
            if is_upper:
                length = (0.0052 + 0.0022 * _hash(seed_i, 3.3)) * env
                d0, d1, d2 = Vector((fan_x * 0.65, -0.96, -0.10 + jz)).normalized(), Vector((fan_x * 1.05, -0.82, 0.34 + jz)).normalized(), Vector((fan_x * 1.22, -0.56, 0.62 + jz)).normalized()
                r0, root_off = 0.000058 * (0.82 + 0.32 * _hash(seed_i, 4.1)), Vector((0.0, 0.00045, 0.00010))
            else:
                length = (0.0028 + 0.0012 * _hash(seed_i, 3.3)) * env
                d0, d1, d2 = Vector((fan_x * 0.55, -0.94, -0.22 + jz)).normalized(), Vector((fan_x * 0.85, -0.80, -0.44 + jz)).normalized(), Vector((fan_x * 1.05, -0.62, -0.58 + jz)).normalized()
                r0, root_off = 0.000042 * (0.82 + 0.30 * _hash(seed_i, 4.1)), Vector((0.0, 0.00040, -0.00010))
            cur_p = root + root_off; pts = [cur_p]; steps = 5
            for k in range(1, steps + 1):
                st = k / steps
                d_step = (d0.lerp(d1, st * 2.0) if st <= 0.5 else d1.lerp(d2, (st - 0.5) * 2.0)).normalized()
                cur_p = cur_p + d_step * (length / steps); pts.append(cur_p)
            ws = min(src_ws, key=lambda item: (item[0] - root).length_squared)[1]
            _add_tapered_strand(bm, pts, r0, 0.000011, segs=3, out_v_groups=v_weights, weights=ws)
    return _finalize_hair_obj("Dummy_3D_Eyelashes", bm, v_weights, mat, body_obj, arm, col, shadow=False)


def build_3d_brows_and_lashes(meshes: list[Any], body_obj: Any, arm: Any, col: Any) -> list[Any]:
    """Replace flat brow/lash alpha cards with ~2,200+ skin-rooted 3D brows (ZERO pigment strip!) + curved clumped lashes."""
    mat = _build_espresso_hair_mat(); out: list[Any] = []
    brow_src = next((o for o in meshes if "brow" in o.name.lower()), None)
    lash_src = next((o for o in meshes if "lash" in o.name.lower()), None)
    if brow_src is not None and body_obj is not None:
        bm_b = bmesh.new(); bm_b.from_mesh(body_obj.data); bvh_body = BVHTree.FromBMesh(bm_b); bm_b.free()
        vg_map = {vg.index: vg.name for vg in body_obj.vertex_groups}; w_cache: dict[int, list[tuple[str, float]]] = {}
        out.append(_build_3d_eyebrows(brow_src, body_obj, bvh_body, vg_map, w_cache, arm, col, mat))
        brow_src.hide_render = brow_src.hide_viewport = True
    if lash_src is not None and body_obj is not None:
        out.append(_build_3d_eyelashes(lash_src, body_obj, arm, col, mat))
        lash_src.hide_render = lash_src.hide_viewport = True
    return out
