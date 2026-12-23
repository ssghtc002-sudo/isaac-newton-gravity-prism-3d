"""goyal_hero_babyhair.py — V38 Soft Forehead Baby-Hair Feathering & Subtle Root Scalp Shadow (Blender 5.3).

Companion module to `goyal_hero_hair.py` (called from `build_goyal_hero_master.py`).
Builds `Hero_Goyal_BabyHair` (~1,600 ultra-fine 0.36x-radius wispy transition strands, 7-13mm,
tapered to 0.0 at tips, bound to `GN_Goyal_SurfaceTBN_*` for 1:1 head + FACS deformation)
and injects a subtle UV-noise-feathered root scalp shadow into `Hero_Driver_Body`'s skin shader.
"""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
import numpy as np
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import goyal_hero_hair as H

_MAIN_R0, _BABY_R_SCALE = 0.000142, 0.36
_FOREHEAD_HOLE_XZ, _FOREHEAD_HOLE_KEEPOUT = (0.0, 1.6710), 0.0190  # 19mm clearance around 12mm rim


def _edge_curves(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return (
        H._hairline_z_np(x, y),
        -0.100 + 0.016 * (1.0 - H._ss_np(1.655, 1.704, z)),
        -0.084 + 0.008 * (1.0 - H._ss_np(1.605, 1.655, z)) - 0.006 * H._ss_np(1.662, 1.690, z),
    )


def _hole_dist(p: Vector) -> float:
    return math.hypot(p.x - _FOREHEAD_HOLE_XZ[0], p.z - _FOREHEAD_HOLE_XZ[1])


def _sample_babyhair_roots(
    body_me: Any, ear_slots: set[int], n_front: int, n_side: int, rng: np.random.Generator,
) -> tuple[list[tuple[int, Vector, str, float]], list[tuple[int, Vector, str, float]]]:
    """Sample organic ±2.5mm scattered roots along front forehead hairline & temple-sideburn borders."""
    tris, areas = [], []
    for lt_idx, lt in enumerate(body_me.loop_triangles):
        if body_me.polygons[lt.polygon_index].material_index in ear_slots: continue
        v0, v1, v2 = (body_me.vertices[vi].co for vi in lt.vertices)
        cen = (v0 + v1 + v2) / 3.0
        if cen.y >= -0.044 or cen.z < 1.604 or cen.z > 1.735: continue
        if (ar := ((v1 - v0).cross(v2 - v0)).length * 0.5) > 1e-9:
            tris.append((lt_idx, v0, v1, v2)); areas.append(ar)
    cdf = np.cumsum(np.array(areas, np.float64)); cdf /= cdf[-1]

    front_roots, side_roots, tries, max_tries = [], [], 0, (n_front + n_side) * 75
    while (len(front_roots) < n_front or len(side_roots) < n_side) and tries < max_tries:
        tries += 1
        lt_idx, v0, v1, v2 = tris[min(int(np.searchsorted(cdf, float(rng.random()))), len(tris) - 1)]
        a, b = float(rng.random()), float(rng.random())
        if a + b > 1.0: a, b = 1.0 - a, 1.0 - b
        p = v0 + (v1 - v0) * a + (v2 - v0) * b
        P1 = np.array([[p.x, p.y, p.z]], dtype=np.float32)
        if float(H._ear_dist_np(P1, 0.0032)[0]) < 1.0: continue
        if (p.y < -0.050 and _hole_dist(p) < _FOREHEAD_HOLE_KEEPOUT) or (abs(p.x) < 0.024 and p.y < -0.080 and p.z < 1.6905): continue
        ax = abs(p.x)
        z_hl_a, y_tf_a, y_sb_a = _edge_curves(P1[:, 0], P1[:, 1], P1[:, 2])
        z_hl, y_tf, y_sb = float(z_hl_a[0]), float(y_tf_a[0]), float(y_sb_a[0])
        scat = float(np.clip(rng.normal(0.0, 0.00135), -0.0025, 0.0025))

        if len(front_roots) < n_front and ax <= 0.064 and p.y < -0.048 and p.z >= 1.668:
            d_hl = p.z - (z_hl + 0.0012 * math.sin(p.x * 145.0 + 0.45) + 0.0008 * math.cos(p.x * 290.0 - p.y * 85.0))
            d_s = d_hl + scat
            if ((p.z >= 1.696) or (p.y >= y_tf - 0.0030)) and -0.0036 <= d_s <= 0.0052:
                prob = math.exp(-0.5 * ((d_s - 0.0007) / 0.0024) ** 2) * (0.65 if d_s < -0.0010 else 1.0)
                if float(rng.random()) < prob:
                    front_roots.append((lt_idx, p, "front", d_hl)); continue

        if len(side_roots) < n_side and ax > 0.046 and 1.608 <= p.z <= 1.698 and p.y < -0.046:
            is_temple = p.z >= 1.676
            y_edge = y_tf if is_temple else y_sb
            d_y = p.y - (y_edge + 0.0010 * math.sin(p.z * 160.0 + 0.7) + 0.0007 * math.cos(p.z * 310.0 + ax * 90.0))
            d_sy = d_y + scat
            if -0.0030 <= d_sy <= 0.0040 and (is_temple or ax > 0.053):
                if float(rng.random()) < math.exp(-0.5 * ((d_sy - 0.0005) / 0.0020) ** 2):
                    side_roots.append((lt_idx, p, "temple" if is_temple else "sideburn", d_y))
    return front_roots, side_roots


def _trace_babyhair_strand(
    ps: Vector, out_n: Vector, zone: str, d_edge: float, k_pts: int,
    bvh_tris: BVHTree, rng: np.random.Generator,
) -> tuple[list[Vector], np.ndarray]:
    """Trace one soft 7-13mm wispy baby-hair curve hugging skin with zero clip & 0.0 tip taper."""
    side_sign, is_right = (1.0 if ps.x >= 0.0 else -1.0), (ps.x > H._X_PART)
    if zone == "front":
        edge_t = max(0.0, min(1.0, (d_edge + 0.0036) / 0.0088))
        length = float(rng.uniform(0.0072, 0.0112)) * (0.86 + 0.24 * edge_t)
        if is_right and ps.x < 0.045: length = min(0.0130, length * 1.12)
        base_v = Vector(((0.44 if is_right else -0.30) + float(rng.uniform(-0.16, 0.16)), 0.56 + float(rng.uniform(-0.08, 0.10)), 0.72 + float(rng.uniform(-0.08, 0.10))))
        loft = float(rng.uniform(0.00075, 0.00175)) * (0.75 + 0.35 * edge_t)
    elif zone == "temple":
        length = float(rng.uniform(0.0075, 0.0118))
        base_v = Vector((side_sign * 0.16, 0.86 + float(rng.uniform(-0.08, 0.08)), 0.28 + float(rng.uniform(-0.14, 0.18))))
        loft = float(rng.uniform(0.00060, 0.00135))
    else:
        length = float(rng.uniform(0.0070, 0.0102))
        base_v = Vector((side_sign * 0.08, 0.76 + float(rng.uniform(-0.10, 0.10)), -0.58 + float(rng.uniform(-0.14, 0.14))))
        loft = float(rng.uniform(0.00042, 0.00095))

    tang = base_v - out_n * base_v.dot(out_n)
    tang = tang.normalized() if tang.length > 1e-6 else Vector((0.0, 0.6, 0.8)).normalized()
    wisp_ph, wisp_amp, step_len = ps.x * 95.0 + ps.z * 70.0 + float(rng.uniform(-0.55, 0.55)), float(rng.uniform(0.00022, 0.00068)), length / float(k_pts - 1)

    pts, cur, cur_d = [ps - out_n * 0.00016], ps + out_n * 0.00010, tang.copy()
    for k in range(1, k_pts):
        t = k / float(k_pts - 1)
        if zone == "front":
            cur_d = (cur_d + Vector((0.18 if is_right else -0.10, 0.30 * t, 0.36 * (1.0 - 0.35 * t))) * 0.22).normalized()
        q = cur + cur_d * step_len
        hit_loc, hit_nrm, _, _ = bvh_tris.find_nearest(q)
        if hit_loc is not None:
            hn = (hit_nrm if hit_nrm.dot(hit_loc - H._HEAD_C) >= 0.0 else -hit_nrm).normalized()
            h_tgt, h_cur = 0.00028 + loft * math.sin(math.pi * (t ** 0.82)), (q - hit_loc).dot(hn)
            q = q + hn * (max(0.00024, h_cur * 0.35 + h_tgt * 0.65) - h_cur)
            if (lat_ax := cur_d.cross(hn)).length > 1e-5:
                q = q + lat_ax.normalized() * (math.sin(t * 1.45 * math.pi + wisp_ph) * wisp_amp * t)
            hl2, hn2, _, _ = bvh_tris.find_nearest(q)
            if hl2 is not None:
                hn2 = (hn2 if hn2.dot(hl2 - H._HEAD_C) >= 0.0 else -hn2).normalized()
                if (d2 := (q - hl2).dot(hn2)) < 0.00024: q = q + hn2 * (0.00024 - d2)
            cur_d = cur_d - hn * cur_d.dot(hn)
            cur_d = cur_d.normalized() if cur_d.length > 1e-6 else tang.copy()
        if q.y < -0.050 and _hole_dist(q) < _FOREHEAD_HOLE_KEEPOUT:
            q.z = max(q.z, _FOREHEAD_HOLE_XZ[1] + _FOREHEAD_HOLE_KEEPOUT + 0.001)
        pts.append(q.copy()); cur = q

    t_arr = np.linspace(0.0, 1.0, k_pts, dtype=np.float32)
    r0 = _MAIN_R0 * _BABY_R_SCALE * float(rng.uniform(0.90, 1.10))
    radii = (r0 * np.power(np.maximum(0.0, 1.0 - t_arr), 1.25)).astype(np.float32)
    radii[-1] = 0.0
    return pts, radii


def _apply_root_scalp_shadow(body: Any) -> dict[str, Any]:
    """Compute smooth vertex attribute `goyal_root_shadow` & inject UV-noise-broken root shadow into skin shader."""
    me = body.data
    coords = np.array([v.co for v in me.vertices], dtype=np.float32)
    x, y, z, ax = coords[:, 0], coords[:, 1], coords[:, 2], np.abs(coords[:, 0])
    z_hl, y_tf, y_sb = _edge_curves(x, y, z)
    z_np = 1.588 + 0.020 * H._ss_np(0.028, 0.068, ax) + 0.008 * (1.0 - H._ss_np(-0.030, 0.015, y))
    w_hl = H._ss_np(-0.0018, 0.0145, z - z_hl) * H._ss_np(-0.0018, 0.0125, np.where(z < 1.696, y - y_tf, 0.025))
    w_sb = 0.52 * H._ss_np(0.053, 0.059, ax) * H._ss_np(-0.0015, 0.0095, y - y_sb) * H._ss_np(1.606, 1.624, z) * (1.0 - H._ss_np(1.682, 1.698, z))
    w_front, w_rear, r_b = np.maximum(w_hl, w_sb), H._ss_np(-0.0020, 0.0160, z - z_np), H._ss_np(-0.052, -0.040, y)
    w = (w_front * (1.0 - r_b) + w_rear * r_b) * H._ss_np(0.98, 1.22, H._ear_dist_np(coords, 0.0015))
    w = np.clip(w * np.where(y < -0.050, H._ss_np(0.0160, 0.0245, np.hypot(x - _FOREHEAD_HOLE_XZ[0], z - _FOREHEAD_HOLE_XZ[1])), 1.0), 0.0, 1.0).astype(np.float32)
    (me.attributes.get("goyal_root_shadow") or me.attributes.new("goyal_root_shadow", "FLOAT", "POINT")).data.foreach_set("value", w)
    me.update()

    mat = next((sl.material for sl in body.material_slots if sl.material and sl.material.name.lower().endswith(".body")), None)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
    if bsdf is None: return {"root_shadow_verts": int(np.sum(w > 0.02)), "skin_material": mat.name if mat else None}
    nt, col_in, rgh_in = mat.node_tree, bsdf.inputs["Base Color"], bsdf.inputs["Roughness"]
    old_cm, old_rm = nt.nodes.get("Hero_RootShadow_Mix"), nt.nodes.get("Hero_RootShadow_RMix")
    orig_col = old_cm.inputs[6].links[0].from_socket if (old_cm and old_cm.inputs[6].is_linked) else (col_in.links[0].from_socket if col_in.is_linked else None)
    orig_rgh = old_rm.inputs[2].links[0].from_socket if (old_rm and old_rm.inputs[2].is_linked) else (rgh_in.links[0].from_socket if rgh_in.is_linked else None)
    for old in [n for n in nt.nodes if n.name.startswith("Hero_RootShadow_")]: nt.nodes.remove(old)
    if orig_col is None: return {"root_shadow_verts": int(np.sum(w > 0.02)), "skin_material": mat.name}

    tc, at_nd = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeAttribute")
    tc.name, at_nd.name, at_nd.attribute_name = "Hero_RootShadow_TC", "Hero_RootShadow_Attr", "goyal_root_shadow"
    n_med, n_fin = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    n_med.name, n_fin.name = "Hero_RootShadow_NoiseMed", "Hero_RootShadow_NoiseFine"
    for nd, sc, dt, rg in ((n_med, 95.0, 6.0, 0.65), (n_fin, 280.0, 5.0, 0.60)):
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, dt, rg
        nt.links.new(tc.outputs["UV"], nd.inputs["Vector"])

    def _m(op: str, a: Any, b: Any, name: str, clamp: bool = False) -> Any:
        nd = nt.nodes.new("ShaderNodeMath"); nd.name, nd.operation, nd.use_clamp = name, op, clamp
        for i, val in ((0, a), (1, b)):
            nt.links.new(val, nd.inputs[i]) if hasattr(val, "node") else setattr(nd.inputs[i], "default_value", float(val))
        return nd.outputs["Value"]

    edge_z = _m("MULTIPLY", 4.0, _m("MULTIPLY", at_nd.outputs["Fac"], _m("SUBTRACT", 1.0, at_nd.outputs["Fac"], "Hero_RootShadow_Inv"), "Hero_RootShadow_EP"), "Hero_RootShadow_EZ")
    j_med = _m("MULTIPLY", _m("SUBTRACT", n_med.outputs["Fac"], 0.5, "Hero_RootShadow_NM"), _m("MULTIPLY", 0.42, edge_z, "Hero_RootShadow_EW"), "Hero_RootShadow_JM")
    j_fin = _m("MULTIPLY", _m("SUBTRACT", n_fin.outputs["Fac"], 0.5, "Hero_RootShadow_NF"), _m("MULTIPLY", 0.14, at_nd.outputs["Fac"], "Hero_RootShadow_FW"), "Hero_RootShadow_JF")
    broken = _m("ADD", _m("ADD", at_nd.outputs["Fac"], j_med, "Hero_RootShadow_B1"), j_fin, "Hero_RootShadow_B2", clamp=True)
    sh_fac = _m("MULTIPLY", broken, 0.46, "Hero_RootShadow_Fac", clamp=True)

    mul_nd = nt.nodes.new("ShaderNodeMix"); mul_nd.name, mul_nd.data_type, mul_nd.blend_type, mul_nd.clamp_factor = "Hero_RootShadow_Tint", "RGBA", "MULTIPLY", True
    mul_nd.inputs[0].default_value, mul_nd.inputs[7].default_value = 1.0, (0.48, 0.39, 0.34, 1.0); nt.links.new(orig_col, mul_nd.inputs[6])
    mix_nd = nt.nodes.new("ShaderNodeMix"); mix_nd.name, mix_nd.data_type, mix_nd.blend_type, mix_nd.clamp_factor = "Hero_RootShadow_Mix", "RGBA", "MIX", True
    for s, d in ((sh_fac, mix_nd.inputs[0]), (orig_col, mix_nd.inputs[6]), (mul_nd.outputs[2], mix_nd.inputs[7]), (mix_nd.outputs[2], col_in)): nt.links.new(s, d)
    if orig_rgh is not None:
        r_hi = _m("ADD", orig_rgh, 0.08, "Hero_RootShadow_RHi", clamp=True)
        r_mix = nt.nodes.new("ShaderNodeMix"); r_mix.name, r_mix.data_type, r_mix.clamp_factor = "Hero_RootShadow_RMix", "FLOAT", True
        for s, d in ((_m("MULTIPLY", broken, 0.50, "Hero_RootShadow_RFac", clamp=True), r_mix.inputs[0]), (orig_rgh, r_mix.inputs[2]), (r_hi, r_mix.inputs[3]), (r_mix.outputs[0], rgh_in)): nt.links.new(s, d)
    return {"root_shadow_verts": int(np.sum(w > 0.02)), "skin_material": mat.name}


def build_goyal_hero_babyhair(
    body: Any, rig: Any, col: Any, local_root: Any = None, mat_hair: Any = None, n_strands: int = 1600,
) -> dict[str, Any]:
    """Build `Hero_Goyal_BabyHair` (~1,600 SurfaceTBN-bound wispy hairline strands) + subtle root scalp shadow."""
    if (old := bpy.data.objects.get("Hero_Goyal_BabyHair")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    lr = local_root if local_root is not None else rig
    mat = mat_hair or bpy.data.materials.get("Mat_Goyal_Hair_Espresso") or bpy.data.materials.get("Mat_Goyal_Hair") or H._build_espresso_hair_mat(lr, "Mat_Goyal_Hair_Espresso", False)

    orig_pose, saved_mods = rig.data.pose_position, [(m, m.show_viewport) for m in body.modifiers]
    rig.data.pose_position = "REST"
    for m in body.modifiers: m.show_viewport = (m.name == "Hide helpers") and m.show_viewport
    bpy.context.view_layer.update()
    ev_b = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); body_me = ev_b.to_mesh()
    try:
        body_me.calc_loop_triangles(); uv_lay = body_me.uv_layers["UVMap"].data
        ear_slots = {i for i, sl in enumerate(body.material_slots) if sl.material and "ear" in sl.material.name.lower()}
        bvh_tris = BVHTree.FromPolygons([v.co for v in body_me.vertices], [tuple(lt.vertices) for lt in body_me.loop_triangles])
        rng, k_pts, n_front = np.random.default_rng(7788), 7, int(round(n_strands * 0.70))
        front_roots, side_roots = _sample_babyhair_roots(body_me, ear_slots, n_front, n_strands - n_front, rng)
        all_pts, all_rad, all_uv0, all_uvt, all_loc = [], [], [], [], []
        for lt_idx, root_p, zone, d_edge in front_roots + side_roots:
            uv0, uvt, ps, T, B, N = H._tri_uv_tbn(body_me, uv_lay, lt_idx, root_p)
            out_n = (N if N.dot(ps - H._HEAD_C) >= 0.0 else -N).normalized()
            pts_c, rad_c = _trace_babyhair_strand(ps, out_n, zone, d_edge, k_pts, bvh_tris, rng)
            all_pts.append(pts_c); all_rad.append(rad_c); all_uv0.append(uv0); all_uvt.append(uvt)
            all_loc.append([((q - ps).dot(T), (q - ps).dot(B), (q - ps).dot(N)) for q in pts_c])
        pts_arr, rad_arr = np.array(all_pts, dtype=np.float32), np.array(all_rad, dtype=np.float32)
        obj, cd = H._make_curves_obj("Hero_Goyal_BabyHair", pts_arr, rad_arr, mat, rig, col)
        H._attach_surface_tbn(obj, cd, body, np.array(all_uv0, np.float32), np.array(all_uvt, np.float32), np.array(all_loc, np.float32))
        shadow_stats = _apply_root_scalp_shadow(body)
    finally:
        ev_b.to_mesh_clear(); rig.data.pose_position = orig_pose
        for m, sv in saved_mods: m.show_viewport = sv
        bpy.context.view_layer.update()

    fp = pts_arr.reshape(-1, 3); front_pts = fp[fp[:, 1] < -0.050]
    min_hole_mm = float(np.min(np.hypot(front_pts[:, 0] - _FOREHEAD_HOLE_XZ[0], front_pts[:, 2] - _FOREHEAD_HOLE_XZ[1]))) * 1000.0 if len(front_pts) else 999.0
    return {
        "babyhair": obj, "babyhair_count": len(all_pts), "front_count": len(front_roots), "side_count": len(side_roots),
        "root_radius_um": round(float(rad_arr[:, 0].mean()) * 1e6, 2), "tip_radius_um": round(float(rad_arr[:, -1].max()) * 1e6, 3),
        "min_forehead_hole_dist_mm": round(min_hole_mm, 2), "forehead_hole_violations": int(min_hole_mm < 15.0),
        "material": mat.name, **shadow_stats,
    }
