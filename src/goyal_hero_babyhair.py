"""goyal_hero_babyhair.py — V39 Photoreal Hair Principled BSDF, 300 Silhouette Flyaways, Baby-Hair & Facial Grooming (Blender 5.3)."""
from __future__ import annotations
import math; from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Vector; from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
import goyal_hero_hair as H
_MAIN_R0, _BABY_R_SCALE, _FLYAWAY_COUNT, _MAX_TOTAL_BABY_CURVES = 0.000142, 0.36, 300, 2200
_FOREHEAD_HOLE_XZ, _FOREHEAD_HOLE_KEEPOUT = (0.0, 1.6710), 0.0190  # 19mm clearance around 12mm rim
def _edge_curves(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return (H._hairline_z_np(x, y), -0.100 + 0.016 * (1.0 - H._ss_np(1.655, 1.704, z)), -0.084 + 0.008 * (1.0 - H._ss_np(1.605, 1.655, z)) - 0.006 * H._ss_np(1.662, 1.690, z))
def _hole_dist(p: Vector) -> float: return math.hypot(p.x - _FOREHEAD_HOLE_XZ[0], p.z - _FOREHEAD_HOLE_XZ[1])
def _tri_cdf(body_me: Any, ear_slots: set[int], z_min: float, z_max: float = 9.0, y_max: float = 9.0) -> tuple[list[Any], np.ndarray]:
    tris, areas = [], []
    for lt_idx, lt in enumerate(body_me.loop_triangles):
        if body_me.polygons[lt.polygon_index].material_index in ear_slots: continue
        v0, v1, v2 = (body_me.vertices[vi].co for vi in lt.vertices); cen = (v0 + v1 + v2) / 3.0
        if cen.y < y_max and z_min <= cen.z <= z_max and (ar := ((v1 - v0).cross(v2 - v0)).length * 0.5) > 1e-9: tris.append((lt_idx, v0, v1, v2)); areas.append(ar)
    cdf = np.cumsum(np.array(areas, np.float64)) if areas else np.zeros(0, np.float64)
    if len(cdf): cdf /= cdf[-1]
    return tris, cdf
def _sample_babyhair_roots(body_me: Any, ear_slots: set[int], n_front: int, n_side: int, rng: np.random.Generator) -> tuple[list[tuple[int, Vector, str, float]], list[tuple[int, Vector, str, float]]]:
    """Sample organic ±2.5mm scattered roots along front forehead hairline & temple-sideburn borders."""
    tris, cdf = _tri_cdf(body_me, ear_slots, 1.604, 1.735, -0.044)
    front_roots, side_roots, tries, max_tries = [], [], 0, (n_front + n_side) * 75
    while (len(front_roots) < n_front or len(side_roots) < n_side) and tries < max_tries and tris:
        tries += 1; lt_idx, v0, v1, v2 = tris[min(int(np.searchsorted(cdf, float(rng.random()))), len(tris) - 1)]
        a, b = float(rng.random()), float(rng.random())
        if a + b > 1.0: a, b = 1.0 - a, 1.0 - b
        p = v0 + (v1 - v0) * a + (v2 - v0) * b; P1 = np.array([[p.x, p.y, p.z]], dtype=np.float32)
        if float(H._ear_dist_np(P1, 0.0032)[0]) < 1.0: continue
        if (p.y < -0.050 and _hole_dist(p) < _FOREHEAD_HOLE_KEEPOUT) or (abs(p.x) < 0.024 and p.y < -0.080 and p.z < 1.6905): continue
        ax = abs(p.x); z_hl_a, y_tf_a, y_sb_a = _edge_curves(P1[:, 0], P1[:, 1], P1[:, 2])
        z_hl, y_tf, y_sb, scat = float(z_hl_a[0]), float(y_tf_a[0]), float(y_sb_a[0]), float(np.clip(rng.normal(0.0, 0.00135), -0.0025, 0.0025))
        if len(front_roots) < n_front and ax <= 0.064 and p.y < -0.048 and p.z >= 1.668:
            d_hl = p.z - (z_hl + 0.0012 * math.sin(p.x * 145.0 + 0.45) + 0.0008 * math.cos(p.x * 290.0 - p.y * 85.0)); d_s = d_hl + scat
            if ((p.z >= 1.696) or (p.y >= y_tf - 0.0030)) and -0.0036 <= d_s <= 0.0052:
                if float(rng.random()) < math.exp(-0.5 * ((d_s - 0.0007) / 0.0024) ** 2) * (0.65 if d_s < -0.0010 else 1.0):
                    front_roots.append((lt_idx, p, "front", d_hl)); continue
        if len(side_roots) < n_side and ax > 0.046 and 1.608 <= p.z <= 1.698 and p.y < -0.046:
            is_temple = p.z >= 1.676; y_edge = y_tf if is_temple else y_sb
            d_y = p.y - (y_edge + 0.0010 * math.sin(p.z * 160.0 + 0.7) + 0.0007 * math.cos(p.z * 310.0 + ax * 90.0)); d_sy = d_y + scat
            if -0.0030 <= d_sy <= 0.0040 and (is_temple or ax > 0.053) and float(rng.random()) < math.exp(-0.5 * ((d_sy - 0.0005) / 0.0020) ** 2):
                side_roots.append((lt_idx, p, "temple" if is_temple else "sideburn", d_y))
    return front_roots, side_roots

def _trace_babyhair_strand(ps: Vector, out_n: Vector, zone: str, d_edge: float, k_pts: int, bvh_tris: BVHTree, rng: np.random.Generator) -> tuple[list[Vector], np.ndarray]:
    """Trace one soft 7-13mm wispy baby-hair curve hugging skin with zero clip & 0.0 tip taper."""
    side_sign, is_right = (1.0 if ps.x >= 0.0 else -1.0), (ps.x > H._X_PART)
    if zone == "front":
        edge_t = max(0.0, min(1.0, (d_edge + 0.0036) / 0.0088)); length = float(rng.uniform(0.0072, 0.0112)) * (0.86 + 0.24 * edge_t)
        if is_right and ps.x < 0.045: length = min(0.0130, length * 1.12)
        base_v = Vector(((0.44 if is_right else -0.30) + float(rng.uniform(-0.16, 0.16)), 0.56 + float(rng.uniform(-0.08, 0.10)), 0.72 + float(rng.uniform(-0.08, 0.10))))
        loft = float(rng.uniform(0.00075, 0.00175)) * (0.75 + 0.35 * edge_t)
    elif zone == "temple":
        length, loft = float(rng.uniform(0.0075, 0.0118)), float(rng.uniform(0.00060, 0.00135))
        base_v = Vector((side_sign * 0.16, 0.86 + float(rng.uniform(-0.08, 0.08)), 0.28 + float(rng.uniform(-0.14, 0.18))))
    else:
        length, loft = float(rng.uniform(0.0070, 0.0102)), float(rng.uniform(0.00042, 0.00095))
        base_v = Vector((side_sign * 0.08, 0.76 + float(rng.uniform(-0.10, 0.10)), -0.58 + float(rng.uniform(-0.14, 0.14))))
    tang = base_v - out_n * base_v.dot(out_n); tang = tang.normalized() if tang.length > 1e-6 else Vector((0.0, 0.6, 0.8)).normalized()
    wisp_ph, wisp_amp, step_len = ps.x * 95.0 + ps.z * 70.0 + float(rng.uniform(-0.55, 0.55)), float(rng.uniform(0.00022, 0.00068)), length / float(k_pts - 1)
    pts, cur, cur_d = [ps - out_n * 0.00016], ps + out_n * 0.00010, tang.copy()
    for k in range(1, k_pts):
        t = k / float(k_pts - 1)
        if zone == "front": cur_d = (cur_d + Vector((0.18 if is_right else -0.10, 0.30 * t, 0.36 * (1.0 - 0.35 * t))) * 0.22).normalized()
        q = cur + cur_d * step_len; hit_loc, hit_nrm, _, _ = bvh_tris.find_nearest(q)
        if hit_loc is not None:
            hn = (hit_nrm if hit_nrm.dot(hit_loc - H._HEAD_C) >= 0.0 else -hit_nrm).normalized()
            h_tgt, h_cur = 0.00028 + loft * math.sin(math.pi * (t ** 0.82)), (q - hit_loc).dot(hn)
            q = q + hn * (max(0.00024, h_cur * 0.35 + h_tgt * 0.65) - h_cur)
            if (lat_ax := cur_d.cross(hn)).length > 1e-5: q = q + lat_ax.normalized() * (math.sin(t * 1.45 * math.pi + wisp_ph) * wisp_amp * t)
            hl2, hn2, _, _ = bvh_tris.find_nearest(q)
            if hl2 is not None:
                hn2 = (hn2 if hn2.dot(hl2 - H._HEAD_C) >= 0.0 else -hn2).normalized()
                if (d2 := (q - hl2).dot(hn2)) < 0.00024: q = q + hn2 * (0.00024 - d2)
            cur_d = cur_d - hn * cur_d.dot(hn); cur_d = cur_d.normalized() if cur_d.length > 1e-6 else tang.copy()
        if q.y < -0.050 and _hole_dist(q) < _FOREHEAD_HOLE_KEEPOUT: q.z = max(q.z, _FOREHEAD_HOLE_XZ[1] + _FOREHEAD_HOLE_KEEPOUT + 0.001)
        pts.append(q.copy()); cur = q
    t_arr, r0 = np.linspace(0.0, 1.0, k_pts, dtype=np.float32), _MAIN_R0 * _BABY_R_SCALE * float(rng.uniform(0.90, 1.10))
    radii = (r0 * np.power(np.maximum(0.0, 1.0 - t_arr), 1.25)).astype(np.float32); radii[-1] = 0.0
    return pts, radii

def _build_hair_outer_envelope() -> np.ndarray | None:
    """Compute 36x72 spherical outer-radius heightfield of `Hero_Goyal_Hair_Curves` so flyaways lift 4-12mm off the actual hair mass."""
    hair_ob = bpy.data.objects.get("Hero_Goyal_Hair_Curves")
    if hair_ob is None or hair_ob.type != "CURVES" or len(hair_ob.data.points) == 0: return None
    cd, ne, na = hair_ob.data, 36, 72
    pos = np.empty(len(cd.points) * 3, np.float32); cd.position_data.foreach_get("vector", pos); pos = pos.reshape(-1, 3)
    dv = pos - np.array(H._HEAD_C, np.float32); r = np.linalg.norm(dv, axis=1); u = dv / np.maximum(r, 1e-6)[:, None]
    ia = np.floor(((np.arctan2(u[:, 1], u[:, 0]) + np.pi) / (2.0 * np.pi)) * na).astype(np.int32) % na
    ie = np.clip(np.floor(((np.arcsin(np.clip(u[:, 2], -1.0, 1.0)) + 0.45 * np.pi) / (0.95 * np.pi)) * (ne - 1)).astype(np.int32), 0, ne - 1)
    grid = np.zeros((ne, na), np.float32); np.maximum.at(grid, (ie, ia), r)
    for _ in range(8):
        if np.all(occ := grid > 0.0): break
        nb = np.maximum.reduce((np.roll(grid, 1, 1), np.roll(grid, -1, 1), np.pad(grid[:-1], ((1, 0), (0, 0))), np.pad(grid[1:], ((0, 1), (0, 0)))))
        grid = np.where(occ, grid, nb)
    sm = 0.50 * grid + 0.125 * (np.roll(grid, 1, 1) + np.roll(grid, -1, 1) + np.pad(grid[:-1], ((1, 0), (0, 0)), mode="edge") + np.pad(grid[1:], ((0, 1), (0, 0)), mode="edge"))
    return np.maximum(grid, sm)

def _sample_envelope_r(grid: np.ndarray | None, u: Vector, fallback_r: float) -> float:
    if grid is None: return fallback_r
    ne, na = grid.shape
    fa, fe = ((math.atan2(u.y, u.x) + math.pi) / math.tau) * na, ((math.asin(max(-1.0, min(1.0, u.z))) + 0.45 * math.pi) / (0.95 * math.pi)) * (ne - 1)
    ia0, ie0 = int(math.floor(fa)) % na, max(0, min(ne - 2, int(math.floor(fe))))
    ta, te, ia1, ie1 = fa - math.floor(fa), max(0.0, min(1.0, fe - ie0)), (ia0 + 1) % na, ie0 + 1
    rv = (grid[ie0, ia0] * (1.0 - ta) + grid[ie0, ia1] * ta) * (1.0 - te) + (grid[ie1, ia0] * (1.0 - ta) + grid[ie1, ia1] * ta) * te
    return float(rv) if rv > 0.05 else fallback_r

def _sample_and_trace_flyaways(body_me: Any, ear_slots: set[int], uv_lay: Any, bvh_tris: BVHTree, n_fly: int, k_pts: int, rng: np.random.Generator) -> tuple[list[list[Vector]], list[np.ndarray], list[Any], list[Any], list[list[tuple[float, float, float]]]]:
    """Build 300 sleek crown/temple silhouette flyaways (r=0.14-0.22mm->0, 3-6mm max organic lift, zero porcupine spikes)."""
    if n_fly <= 0: return [], [], [], [], []
    env_grid, (tris, cdf) = _build_hair_outer_envelope(), _tri_cdf(body_me, ear_slots, 1.648)
    if not tris: return [], [], [], [], []
    t_arr, f_pts, f_rad, f_uv0, f_uvt, f_loc, tries = np.linspace(0.0, 1.0, k_pts, dtype=np.float32), [], [], [], [], [], 0
    while len(f_pts) < n_fly and tries < n_fly * 95:
        tries += 1; lt_idx, v0, v1, v2 = tris[min(int(np.searchsorted(cdf, float(rng.random()))), len(tris) - 1)]
        a, b = float(rng.random()), float(rng.random())
        if a + b > 1.0: a, b = 1.0 - a, 1.0 - b
        p = v0 + (v1 - v0) * a + (v2 - v0) * b; P1 = np.array([[p.x, p.y, p.z]], dtype=np.float32)
        if not bool(H._scalp_mask_np(P1, None)[0][0]) or float(H._ear_dist_np(P1, 0.0070)[0]) < 1.0: continue
        z_hl = float(H._hairline_z_np(P1[:, 0], P1[:, 1])[0])
        if p.y < -0.050 and (_hole_dist(p) < 0.022 or (abs(p.x) < 0.062 and p.z < z_hl + 0.004)): continue
        ax = abs(p.x)
        if p.z >= 1.702 and p.y <= 0.022: zone, prob = "crown", 1.0
        elif ax >= 0.044 and 1.652 <= p.z < 1.706 and p.y <= 0.020: zone, prob = "temple", 0.90
        elif p.y > -0.015 and p.z >= 1.688: zone, prob = "rear", 0.35
        else: continue
        if float(rng.random()) > prob: continue
        uv0, uvt, ps, T, B, N = H._tri_uv_tbn(body_me, uv_lay, lt_idx, p)
        out_n, is_right, sgn = (N if N.dot(ps - H._HEAD_C) >= 0.0 else -N).normalized(), (ps.x > H._X_PART), (1.0 if ps.x >= 0.0 else -1.0)
        if zone == "crown": bv, length = Vector(((0.56 if is_right else -0.34) + float(rng.uniform(-0.18, 0.18)), 0.62 + float(rng.uniform(-0.14, 0.14)), 0.42 + float(rng.uniform(-0.16, 0.18)))), float(rng.uniform(0.042, 0.066))
        elif zone == "temple": bv, length = Vector((sgn * 0.20 + float(rng.uniform(-0.12, 0.12)), 0.86 + float(rng.uniform(-0.12, 0.10)), 0.14 + float(rng.uniform(-0.20, 0.22)))), float(rng.uniform(0.026, 0.044))
        else: bv, length = Vector((sgn * 0.16 + float(rng.uniform(-0.14, 0.14)), 0.64 + float(rng.uniform(-0.12, 0.12)), -0.58 + float(rng.uniform(-0.16, 0.16)))), float(rng.uniform(0.032, 0.052))
        tang = bv - out_n * bv.dot(out_n); cur_d = tang.normalized() if tang.length > 1e-6 else Vector((0.0, 0.7, 0.7)).normalized()
        lift_m = float(rng.uniform(0.0030, 0.0058)) * (0.65 if zone == "rear" else 1.0)
        c_ph, c_freq, c_amp = float(rng.uniform(0.0, math.tau)), float(rng.uniform(1.05, 1.55)) * math.pi, float(rng.uniform(0.0007, 0.0018))
        r_start, step_len, pts_c, cur = (ps - H._HEAD_C).length, length / float(k_pts - 1), [ps - out_n * 0.00020], ps.copy()
        for k in range(1, k_pts):
            t = k / float(k_pts - 1); q = cur + cur_d * step_len; u_dir = (q - H._HEAD_C).normalized()
            r_outer, (hit_loc, _, _, _) = _sample_envelope_r(env_grid, u_dir, r_start + 0.014), bvh_tris.find_nearest(q)
            r_base = max(r_outer, ((hit_loc - H._HEAD_C).length + 0.002) if hit_loc is not None else r_start + 0.004)
            env_b, h_arc = min(1.0, (t / 0.40) ** 0.75), min(1.0, math.sin(math.pi * (max(0.0, t - 0.08) / 0.92) ** 0.85) * 0.94 + 0.04 * (t ** 1.2))
            q = H._HEAD_C + u_dir * (r_start * (1.0 - env_b) + (r_base + lift_m * h_arc) * env_b)
            if (lat_ax := cur_d.cross(u_dir)).length > 1e-5: q = q + lat_ax.normalized() * (math.sin(t * c_freq + c_ph) * c_amp * (t ** 1.05))
            u2 = (q - H._HEAD_C).normalized(); r_cap = _sample_envelope_r(env_grid, u2, r_base) + lift_m
            if (q - H._HEAD_C).length > r_cap: q = H._HEAD_C + u2 * r_cap
            if q.y < -0.088 and abs(q.x) < 0.062: q.z = max(q.z, float(H._hairline_z_np(np.array([q.x], np.float32), np.array([q.y], np.float32))[0]) + 0.004)
            if q.y < -0.050 and _hole_dist(q) < 0.022: q.z = max(q.z, _FOREHEAD_HOLE_XZ[1] + 0.023)
            cur_d = (q - cur).normalized() if (q - cur).length > 1e-6 else cur_d; pts_c.append(q.copy()); cur = q
        if float(np.min(H._ear_dist_np(np.array(pts_c, dtype=np.float32), 0.0010))) < 1.0: continue
        rad_c = (float(rng.uniform(0.00014, 0.00022)) * np.power(np.maximum(0.0, 1.0 - t_arr), 1.35)).astype(np.float32); rad_c[-1] = 0.0
        f_pts.append(pts_c); f_rad.append(rad_c); f_uv0.append(uv0); f_uvt.append(uvt)
        f_loc.append([((q - ps).dot(T), (q - ps).dot(B), (q - ps).dot(N)) for q in pts_c])
    return f_pts, f_rad, f_uv0, f_uvt, f_loc

def _build_principled_hair_mat(
    name: str, *, mel_min: float = 0.85, mel_max: float = 0.95, redness: float = 0.05, rgh_min: float = 0.40, rgh_max: float = 0.50,
    rad_rgh: float = 0.46, coat: float = 0.04, tip_fade_start: float = 1.0, tip_fade_min: float = 1.0, root_fade_end: float = 0.0, root_fade_min: float = 1.0,
) -> Any:
    """Build matte-satin Chiang Melanin `Principled Hair BSDF` (100% opaque when tip_fade_min>=1 & root_fade_end<=0)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, hb, info = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfHairPrincipled", "ShaderNodeHairInfo"))
    hb.model, hb.parametrization = "CHIANG", "MELANIN"
    def _mr(vo: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
        nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = interp, True
        for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = v
        nt.links.new(vo, nd.inputs["Value"]); return nd.outputs["Result"]
    def _op(op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
        nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
        nt.links.new(a, nd.inputs[0]) if hasattr(a, "node") else setattr(nd.inputs[0], "default_value", float(a))
        if b is not None: nt.links.new(b, nd.inputs[1]) if hasattr(b, "node") else setattr(nd.inputs[1], "default_value", float(b))
        return nd.outputs["Value"]
    nt.links.new(_op("SUBTRACT", _mr(info.outputs["Random"], 0.0, 1.0, mel_min, mel_max), _op("MULTIPLY", info.outputs["Intercept"], 0.012), clamp=True), hb.inputs["Melanin"])
    nt.links.new(_mr(_op("FRACT", _op("ADD", _op("MULTIPLY", info.outputs["Random"], 3.713), 0.37)), 0.0, 1.0, rgh_min, rgh_max), hb.inputs["Roughness"])
    tm = nt.nodes.new("ShaderNodeMix"); tm.data_type, tm.blend_type, tm.clamp_factor = "RGBA", "MIX", True
    tm.inputs[6].default_value, tm.inputs[7].default_value = (0.96, 0.96, 0.96, 1.0), (0.94, 0.93, 0.92, 1.0)
    nt.links.new(info.outputs["Intercept"], tm.inputs[0]); nt.links.new(tm.outputs[2], hb.inputs["Tint"])
    for key, val in (("Melanin Redness", redness), ("Radial Roughness", rad_rgh), ("Coat", coat), ("IOR", 1.55), ("Offset", 0.0436), ("Random Color", 0.03), ("Random Roughness", 0.04)):
        if key in hb.inputs: hb.inputs[key].default_value = val
    if "Random" in hb.inputs: nt.links.new(info.outputs["Random"], hb.inputs["Random"])
    if tip_fade_min >= 0.999 and root_fade_end <= 0.0:
        nt.links.new(hb.outputs[0], out.inputs["Surface"])
    else:
        tr, mxs = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        tip_op = _op("SUBTRACT", 1.0, _mr(info.outputs["Intercept"], tip_fade_start, 1.0, 0.0, 1.0 - tip_fade_min, "SMOOTHSTEP"), clamp=True)
        op_out = _op("MULTIPLY", _mr(info.outputs["Intercept"], 0.0, root_fade_end, root_fade_min, 1.0, "SMOOTHSTEP"), tip_op, clamp=True) if root_fade_end > 0.0 else tip_op
        for s, d in ((op_out, mxs.inputs[0]), (tr.outputs["BSDF"], mxs.inputs[1]), (hb.outputs[0], mxs.inputs[2]), (mxs.outputs[0], out.inputs["Surface"])): nt.links.new(s, d)
    return mat

def _polish_all_hero_hair_materials(baby_obj: Any, main_mat_name: str = "Mat_Goyal_Hair_Espresso") -> list[str]:
    """Upgrade all 5 hero CURVES objects to matte-satin deep espresso `Principled Hair BSDF` (opaque main hair)."""
    if getattr(bpy.context.scene, "cycles", None) is not None and bpy.context.scene.cycles.transparent_max_bounces < 24:
        bpy.context.scene.cycles.transparent_max_bounces = 24
    specs = (
        ("Hero_Goyal_Hair_Curves", main_mat_name, dict(mel_min=0.85, mel_max=0.95, redness=0.05, rgh_min=0.40, rgh_max=0.50, rad_rgh=0.46, coat=0.04, tip_fade_start=1.0, tip_fade_min=1.0)),
        ("Hero_Goyal_BabyHair", "Mat_Goyal_BabyHair_Espresso", dict(mel_min=0.84, mel_max=0.94, redness=0.05, rgh_min=0.42, rgh_max=0.50, rad_rgh=0.46, coat=0.04, tip_fade_start=0.58, tip_fade_min=0.22, root_fade_end=0.12, root_fade_min=0.40)),
        ("Hero_Goyal_Brows_Curves", "Mat_Goyal_Brows_Espresso", dict(mel_min=0.85, mel_max=0.95, redness=0.05, rgh_min=0.42, rgh_max=0.50, rad_rgh=0.46, coat=0.04, tip_fade_start=0.64, tip_fade_min=0.32, root_fade_end=0.10, root_fade_min=0.55)),
        ("Hero_Goyal_Lashes_Curves", "Mat_Goyal_Lashes_Espresso", dict(mel_min=0.88, mel_max=0.95, redness=0.04, rgh_min=0.40, rgh_max=0.48, rad_rgh=0.46, coat=0.04, tip_fade_start=0.68, tip_fade_min=0.35)),
        ("Hero_Goyal_Stubble_Curves", "Mat_Goyal_Stubble_Espresso", dict(mel_min=0.84, mel_max=0.95, redness=0.05, rgh_min=0.42, rgh_max=0.50, rad_rgh=0.46, coat=0.04, tip_fade_start=0.70, tip_fade_min=0.42, root_fade_end=0.14, root_fade_min=0.55)),
    )
    upgraded: list[str] = []
    for obj_name, mat_name, kw in specs:
        mat = _build_principled_hair_mat(mat_name, **kw)
        ob = baby_obj if obj_name == "Hero_Goyal_BabyHair" else bpy.data.objects.get(obj_name)
        if ob is not None and ob.type == "CURVES":
            if ob.data.materials: ob.data.materials[0] = mat
            else: ob.data.materials.append(mat)
            upgraded.append(f"{obj_name}:{mat.name}")
    if bpy.data.materials.get("Mat_Goyal_FacialHair_Espresso") is not None:
        _build_principled_hair_mat("Mat_Goyal_FacialHair_Espresso", mel_min=0.84, mel_max=0.95, redness=0.05, rgh_min=0.42, rgh_max=0.50, rad_rgh=0.46, coat=0.04, tip_fade_start=0.68, tip_fade_min=0.38, root_fade_end=0.12, root_fade_min=0.55)
    return upgraded

def _refine_brows_lashes_stubble(rng: np.random.Generator) -> dict[str, int]:
    """Refine eyebrow inner/outer fade + soft tapered tips, lash shadow bypass, jawline/upper-lip stubble & main hair tips."""
    stats: dict[str, int] = {}
    if (brow_ob := bpy.data.objects.get("Hero_Goyal_Brows_Curves")) is not None and brow_ob.type == "CURVES" and len(brow_ob.data.curves) > 0 and not brow_ob.data.get("v39_groom_refined"):
        cd = brow_ob.data; n_c, k = len(cd.curves), len(cd.points) // len(cd.curves)
        pos, rad = np.empty(n_c * k * 3, np.float32), np.empty(n_c * k, np.float32)
        cd.position_data.foreach_get("vector", pos); cd.attributes["radius"].data.foreach_get("value", rad)
        pos, rad = pos.reshape(n_c, k, 3), rad.reshape(n_c, k); has_lt = "loc_tbn" in cd.attributes
        lt = np.empty(n_c * k * 3, np.float32)
        if has_lt: cd.attributes["loc_tbn"].data.foreach_get("vector", lt); lt = lt.reshape(n_c, k, 3)
        roots, t_arr, r_sc, l_sc = pos[:, 0, :], np.linspace(0.0, 1.0, k, dtype=np.float32), np.ones(n_c, np.float32), np.ones(n_c, np.float32)
        for sgn in (-1.0, 1.0):
            idx = np.flatnonzero(roots[:, 0] * sgn > 0.0)
            if len(idx) < 4: continue
            ax, z = np.abs(roots[idx, 0]), roots[idx, 2]; u = np.clip((ax - float(ax.min())) / max(1e-5, float(ax.max() - ax.min())), 0.0, 1.0)
            b_u = np.linspace(0.0, 1.0, 8); b_z = np.array([float(np.median(z[np.abs(u - bu) <= 0.14])) if np.any(np.abs(u - bu) <= 0.14) else float(np.median(z)) for bu in b_u], np.float32)
            v_ed = np.clip(np.abs(z - np.interp(u, b_u, b_z)) / (0.0052 * (1.0 - 0.50 * u)), 0.0, 1.0)
            w_in, w_out, w_per = 0.46 + 0.54 * H._ss_np(0.0, 0.24, u), 1.0 - 0.48 * H._ss_np(0.68, 1.0, u), 1.0 - 0.36 * H._ss_np(0.50, 1.0, v_ed)
            fringe = ((u < 0.15) & (rng.random(len(idx)) < 0.24)) | ((u > 0.84) & (rng.random(len(idx)) < 0.22))
            r_sc[idx] = np.where(fringe, 0.20, w_in * w_out * w_per) * rng.uniform(0.84, 1.14, len(idx)).astype(np.float32)
            l_sc[idx] = np.where(fringe, 0.64, 0.82 + 0.18 * (w_in * w_out)) * rng.uniform(0.90, 1.10, len(idx)).astype(np.float32)
        new_rad = ((rad[:, 0] * r_sc)[:, None] * np.power(np.maximum(0.0, 1.0 - t_arr), 1.38)[None, :]).astype(np.float32)
        new_rad[:, -1] = np.minimum(new_rad[:, -2] * 0.35, 0.000009); cd.attributes["radius"].data.foreach_set("value", new_rad.reshape(-1))
        if has_lt:
            lt[:, 1:, :] *= l_sc[:, None, None]; cd.attributes["loc_tbn"].data.foreach_set("vector", lt.reshape(-1))
            pos[:, 1:, :] = pos[:, 0:1, :] + (pos[:, 1:, :] - pos[:, 0:1, :]) * l_sc[:, None, None]; cd.position_data.foreach_set("vector", pos.reshape(-1))
        cd["v39_groom_refined"] = True; stats["refined_brows"] = n_c
    if (lash_ob := bpy.data.objects.get("Hero_Goyal_Lashes_Curves")) is not None and lash_ob.type == "CURVES" and len(lash_ob.data.curves) > 0:
        lash_ob.visible_shadow = False  # Prevent dark lash shadow stripes across sclera/catchlights
        if not lash_ob.data.get("v39_groom_refined"):
            cd = lash_ob.data; n_c, k = len(cd.curves), len(cd.points) // len(cd.curves)
            rad = np.empty(n_c * k, np.float32); cd.attributes["radius"].data.foreach_get("value", rad); rad = rad.reshape(n_c, k)
            new_r = ((rad[:, 0] * rng.uniform(0.88, 1.12, n_c).astype(np.float32))[:, None] * np.power(np.maximum(0.0, 1.0 - np.linspace(0.0, 1.0, k, dtype=np.float32)), 1.35)[None, :]).astype(np.float32)
            new_r[:, -1] = 0.000005; cd.attributes["radius"].data.foreach_set("value", new_r.reshape(-1)); cd["v39_groom_refined"] = True; stats["refined_lashes"] = n_c
    if (stub_ob := bpy.data.objects.get("Hero_Goyal_Stubble_Curves")) is not None and stub_ob.type == "CURVES" and len(stub_ob.data.curves) > 0 and not stub_ob.data.get("v39_groom_refined"):
        cd = stub_ob.data; n_c, k = len(cd.curves), len(cd.points) // len(cd.curves)
        pos = np.empty(n_c * k * 3, np.float32); cd.position_data.foreach_get("vector", pos); pos = pos.reshape(n_c, k, 3)
        roots = pos[:, 0, :]; ax, y, z = np.abs(roots[:, 0]), roots[:, 1], roots[:, 2]
        is_lip, is_chin = (ax < 0.031) & (z >= 1.578) & (y < -0.122), (ax < 0.036) & (z <= 1.558) & (y < -0.102)
        t_ch = np.clip((ax - 0.026) / 0.036, 0.0, 1.0); z_top = 1.572 + 0.026 * (t_ch * t_ch * (3.0 - 2.0 * t_ch))
        w_lip = (0.72 + 0.28 * H._ss_np(0.004, 0.011, ax)) * (1.0 - 0.34 * H._ss_np(0.021, 0.030, ax)) * (1.0 - 0.30 * H._ss_np(1.585, 1.590, z))
        w_jw = (0.38 + 0.62 * H._ss_np(0.0, 0.015, z_top - z)) * (0.44 + 0.56 * H._ss_np(1.520, 1.536, z)) * (0.48 + 0.52 * H._ss_np(-0.074, -0.098, y))
        zone_w = np.where(is_lip, 0.88 * w_lip, np.where(is_chin, 0.96, 0.84 * w_jw)).astype(np.float32)
        r0 = (0.000090 * zone_w * rng.uniform(0.74, 1.16, n_c)).astype(np.float32)
        taper = np.array((1.0, 0.56, 0.16), np.float32) if k == 3 else np.power(np.maximum(0.0, 1.0 - np.linspace(0.0, 1.0, k, dtype=np.float32)), 1.35)
        cd.attributes["radius"].data.foreach_set("value", (r0[:, None] * taper[None, :]).astype(np.float32).reshape(-1))
        if "loc_tbn" in cd.attributes:
            lt = np.empty(n_c * k * 3, np.float32); cd.attributes["loc_tbn"].data.foreach_get("vector", lt); lt = lt.reshape(n_c, k, 3)
            l_sc = (0.70 + 0.30 * np.clip(zone_w, 0.0, 1.0)) * rng.uniform(0.80, 1.14, n_c).astype(np.float32)
            lt[:, 1:, :] *= l_sc[:, None, None]; cd.attributes["loc_tbn"].data.foreach_set("vector", lt.reshape(-1))
            pos[:, 1:, :] = pos[:, 0:1, :] + (pos[:, 1:, :] - pos[:, 0:1, :]) * l_sc[:, None, None]; cd.position_data.foreach_set("vector", pos.reshape(-1))
        cd["v39_groom_refined"] = True; stats["refined_stubble"] = n_c
    if (hair_ob := bpy.data.objects.get("Hero_Goyal_Hair_Curves")) is not None and hair_ob.type == "CURVES" and len(hair_ob.data.curves) > 0 and not hair_ob.data.get("v39_groom_refined"):
        cd = hair_ob.data; n_c, k = len(cd.curves), len(cd.points) // len(cd.curves)
        if k >= 3 and "radius" in cd.attributes:
            rad = np.empty(n_c * k, np.float32); cd.attributes["radius"].data.foreach_get("value", rad); rad = rad.reshape(n_c, k)
            rad[:, -2] *= 0.80; rad[:, -1] *= 0.45; cd.attributes["radius"].data.foreach_set("value", rad.reshape(-1))
            cd["v39_groom_refined"] = True; stats["refined_hair_tips"] = n_c
    return stats

def _apply_root_scalp_shadow(body: Any) -> dict[str, Any]:
    """Compute smooth vertex attribute `goyal_root_shadow` & inject UV-noise-broken root shadow into skin shader."""
    me = body.data; coords = np.array([v.co for v in me.vertices], dtype=np.float32)
    x, y, z, ax = coords[:, 0], coords[:, 1], coords[:, 2], np.abs(coords[:, 0]); z_hl, y_tf, y_sb = _edge_curves(x, y, z)
    z_np = 1.588 + 0.020 * H._ss_np(0.028, 0.068, ax) + 0.008 * (1.0 - H._ss_np(-0.030, 0.015, y))
    w_hl = H._ss_np(-0.0018, 0.0145, z - z_hl) * H._ss_np(-0.0018, 0.0125, np.where(z < 1.696, y - y_tf, 0.025))
    w_sb = 0.52 * H._ss_np(0.053, 0.059, ax) * H._ss_np(-0.0015, 0.0095, y - y_sb) * H._ss_np(1.606, 1.624, z) * (1.0 - H._ss_np(1.682, 1.698, z))
    w_f, w_r, rb = np.maximum(w_hl, w_sb), H._ss_np(-0.0020, 0.0160, z - z_np), H._ss_np(-0.052, -0.040, y)
    w = (w_f * (1.0 - rb) + w_r * rb) * H._ss_np(0.98, 1.22, H._ear_dist_np(coords, 0.0015))
    w = np.clip(w * np.where(y < -0.050, H._ss_np(0.0160, 0.0245, np.hypot(x - _FOREHEAD_HOLE_XZ[0], z - _FOREHEAD_HOLE_XZ[1])), 1.0), 0.0, 1.0).astype(np.float32)
    (me.attributes.get("goyal_root_shadow") or me.attributes.new("goyal_root_shadow", "FLOAT", "POINT")).data.foreach_set("value", w); me.update()
    mat = next((sl.material for sl in body.material_slots if sl.material and sl.material.name.lower().endswith(".body")), None)
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
    if bsdf is None: return {"root_shadow_verts": int(np.sum(w > 0.02)), "skin_material": mat.name if mat else None}
    nt, col_in, rgh_in = mat.node_tree, bsdf.inputs["Base Color"], bsdf.inputs["Roughness"]
    old_cm, old_rm = nt.nodes.get("Hero_RootShadow_Mix"), nt.nodes.get("Hero_RootShadow_RMix")
    orig_col = old_cm.inputs[6].links[0].from_socket if (old_cm and old_cm.inputs[6].is_linked) else (col_in.links[0].from_socket if col_in.is_linked else None)
    orig_rgh = old_rm.inputs[2].links[0].from_socket if (old_rm and old_rm.inputs[2].is_linked) else (rgh_in.links[0].from_socket if rgh_in.is_linked else None)
    for old in [n for n in nt.nodes if n.name.startswith("Hero_RootShadow_")]: nt.nodes.remove(old)
    if orig_col is None: return {"root_shadow_verts": int(np.sum(w > 0.02)), "skin_material": mat.name}
    tc, at_nd, n_med, n_fin = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeAttribute", "ShaderNodeTexNoise", "ShaderNodeTexNoise"))
    tc.name, at_nd.name, at_nd.attribute_name, n_med.name, n_fin.name = "Hero_RootShadow_TC", "Hero_RootShadow_Attr", "goyal_root_shadow", "Hero_RootShadow_NoiseMed", "Hero_RootShadow_NoiseFine"
    for nd, sc, dt, rg in ((n_med, 95.0, 6.0, 0.65), (n_fin, 280.0, 5.0, 0.60)):
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, dt, rg; nt.links.new(tc.outputs["UV"], nd.inputs["Vector"])
    def _m(op: str, a: Any, b: Any, name: str, clamp: bool = False) -> Any:
        nd = nt.nodes.new("ShaderNodeMath"); nd.name, nd.operation, nd.use_clamp = name, op, clamp
        for i, val in ((0, a), (1, b)): nt.links.new(val, nd.inputs[i]) if hasattr(val, "node") else setattr(nd.inputs[i], "default_value", float(val))
        return nd.outputs["Value"]
    ez = _m("MULTIPLY", 4.0, _m("MULTIPLY", at_nd.outputs["Fac"], _m("SUBTRACT", 1.0, at_nd.outputs["Fac"], "Hero_RootShadow_Inv"), "Hero_RootShadow_EP"), "Hero_RootShadow_EZ")
    jm = _m("MULTIPLY", _m("SUBTRACT", n_med.outputs["Fac"], 0.5, "Hero_RootShadow_NM"), _m("MULTIPLY", 0.42, ez, "Hero_RootShadow_EW"), "Hero_RootShadow_JM")
    jf = _m("MULTIPLY", _m("SUBTRACT", n_fin.outputs["Fac"], 0.5, "Hero_RootShadow_NF"), _m("MULTIPLY", 0.14, at_nd.outputs["Fac"], "Hero_RootShadow_FW"), "Hero_RootShadow_JF")
    broken = _m("ADD", _m("ADD", at_nd.outputs["Fac"], jm, "Hero_RootShadow_B1"), jf, "Hero_RootShadow_B2", clamp=True)
    mul_nd, mix_nd = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMix")
    mul_nd.name, mul_nd.data_type, mul_nd.blend_type, mul_nd.clamp_factor, mul_nd.inputs[0].default_value, mul_nd.inputs[7].default_value = "Hero_RootShadow_Tint", "RGBA", "MULTIPLY", True, 1.0, (0.30, 0.24, 0.20, 1.0)
    mix_nd.name, mix_nd.data_type, mix_nd.blend_type, mix_nd.clamp_factor = "Hero_RootShadow_Mix", "RGBA", "MIX", True; nt.links.new(orig_col, mul_nd.inputs[6])
    for s, d in ((_m("MULTIPLY", broken, 0.58, "Hero_RootShadow_Fac", clamp=True), mix_nd.inputs[0]), (orig_col, mix_nd.inputs[6]), (mul_nd.outputs[2], mix_nd.inputs[7]), (mix_nd.outputs[2], col_in)): nt.links.new(s, d)
    if orig_rgh is not None:
        r_mix = nt.nodes.new("ShaderNodeMix"); r_mix.name, r_mix.data_type, r_mix.clamp_factor = "Hero_RootShadow_RMix", "FLOAT", True
        for s, d in ((_m("MULTIPLY", broken, 0.50, "Hero_RootShadow_RFac", clamp=True), r_mix.inputs[0]), (orig_rgh, r_mix.inputs[2]), (_m("ADD", orig_rgh, 0.08, "Hero_RootShadow_RHi", clamp=True), r_mix.inputs[3]), (r_mix.outputs[0], rgh_in)): nt.links.new(s, d)
    return {"root_shadow_verts": int(np.sum(w > 0.02)), "skin_material": mat.name}

def build_goyal_hero_babyhair(body: Any, rig: Any, col: Any, local_root: Any = None, mat_hair: Any = None, n_strands: int = 1600) -> dict[str, Any]:
    """Build `Hero_Goyal_BabyHair` (1,600 baby-hair + 300 silhouette flyaways), polish all 5 hair Principled BSDFs & facial grooming."""
    if (old := bpy.data.objects.get("Hero_Goyal_BabyHair")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    main_mat_name = mat_hair.name if mat_hair is not None else "Mat_Goyal_Hair_Espresso"
    mat = mat_hair or bpy.data.materials.get(main_mat_name) or _build_principled_hair_mat(main_mat_name)
    orig_pose, saved_mods = rig.data.pose_position, [(m, m.show_viewport) for m in body.modifiers]; rig.data.pose_position = "REST"
    for m in body.modifiers: m.show_viewport = (m.name == "Hide helpers") and m.show_viewport
    bpy.context.view_layer.update(); ev_b = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); body_me = ev_b.to_mesh()
    try:
        body_me.calc_loop_triangles(); uv_lay = body_me.uv_layers["UVMap"].data
        ear_slots = {i for i, sl in enumerate(body.material_slots) if sl.material and "ear" in sl.material.name.lower()}
        bvh_tris = BVHTree.FromPolygons([v.co for v in body_me.vertices], [tuple(lt.vertices) for lt in body_me.loop_triangles])
        rng, k_pts, n_baby = np.random.default_rng(7788), 7, min(int(n_strands), _MAX_TOTAL_BABY_CURVES)
        n_fly = min(_FLYAWAY_COUNT, max(0, _MAX_TOTAL_BABY_CURVES - n_baby))
        front_roots, side_roots = _sample_babyhair_roots(body_me, ear_slots, int(round(n_baby * 0.70)), n_baby - int(round(n_baby * 0.70)), rng)
        all_pts, all_rad, all_uv0, all_uvt, all_loc = [], [], [], [], []
        for lt_idx, root_p, zone, d_edge in front_roots + side_roots:
            uv0, uvt, ps, T, B, N = H._tri_uv_tbn(body_me, uv_lay, lt_idx, root_p)
            pts_c, rad_c = _trace_babyhair_strand(ps, (N if N.dot(ps - H._HEAD_C) >= 0.0 else -N).normalized(), zone, d_edge, k_pts, bvh_tris, rng)
            all_pts.append(pts_c); all_rad.append(rad_c); all_uv0.append(uv0); all_uvt.append(uvt); all_loc.append([((q - ps).dot(T), (q - ps).dot(B), (q - ps).dot(N)) for q in pts_c])
        f_pts, f_rad, f_uv0, f_uvt, f_loc = _sample_and_trace_flyaways(body_me, ear_slots, uv_lay, bvh_tris, n_fly, k_pts, rng)
        all_pts.extend(f_pts); all_rad.extend(f_rad); all_uv0.extend(f_uv0); all_uvt.extend(f_uvt); all_loc.extend(f_loc)
        pts_arr, rad_arr = np.array(all_pts, dtype=np.float32), np.array(all_rad, dtype=np.float32)
        obj, cd = H._make_curves_obj("Hero_Goyal_BabyHair", pts_arr, rad_arr, mat, rig, col)
        H._attach_surface_tbn(obj, cd, body, np.array(all_uv0, np.float32), np.array(all_uvt, np.float32), np.array(all_loc, np.float32))
        polished_mats, groom_stats, shadow_stats = _polish_all_hero_hair_materials(obj, main_mat_name), _refine_brows_lashes_stubble(rng), _apply_root_scalp_shadow(body)
    finally:
        ev_b.to_mesh_clear(); rig.data.pose_position = orig_pose
        for m, sv in saved_mods: m.show_viewport = sv
        bpy.context.view_layer.update()
    fp = pts_arr.reshape(-1, 3); front_pts = fp[fp[:, 1] < -0.050]
    min_hole_mm = float(np.min(np.hypot(front_pts[:, 0] - _FOREHEAD_HOLE_XZ[0], front_pts[:, 2] - _FOREHEAD_HOLE_XZ[1]))) * 1000.0 if len(front_pts) else 999.0
    return {"babyhair": obj, "babyhair_count": len(all_pts), "front_count": len(front_roots), "side_count": len(side_roots), "flyaway_count": len(f_pts),
            "root_radius_um": round(float(rad_arr[:, 0].mean()) * 1e6, 2), "tip_radius_um": round(float(rad_arr[:, -1].max()) * 1e6, 3),
            "min_forehead_hole_dist_mm": round(min_hole_mm, 2), "forehead_hole_violations": int(min_hole_mm < 15.0),
            "material": obj.data.materials[0].name if obj.data.materials else mat.name, "polished_materials": polished_mats, **groom_stats, **shadow_stats}
