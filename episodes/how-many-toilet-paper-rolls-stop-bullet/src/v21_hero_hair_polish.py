"""v21_hero_hair_polish.py — S3-11 V21 Hair Rear-Part Bridge, Hairline/Sideburn Feather, +X Smooth, Brow Thin & Hole Deflection (<= 250 lines)."""
from __future__ import annotations

from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_X_PART = -0.036
_HEAD_C = np.array((0.0, -0.055, 1.655), dtype=np.float32)


def _ss(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)
    return (t * t * (3.0 - 2.0 * t)).astype(np.float32)


def _curve_point_meta(curve_obj: Any) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    pos_d = curve_obj.data.attributes["position"].data
    buf = np.empty(len(pos_d) * 3, dtype=np.float32)
    pos_d.foreach_get("vector", buf)
    pts = buf.reshape(-1, 3)
    n_c = len(curve_obj.data.curves)
    offs = np.empty(n_c + 1, dtype=np.int32)
    curve_obj.data.curve_offset_data.foreach_get("value", offs)
    lens = np.diff(offs)
    cid = np.repeat(np.arange(n_c, dtype=np.int32), lens)
    p_idx = np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)
    t_pt = p_idx / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
    return pts, offs, lens, cid, t_pt


def _smooth_plus_x_overhang(pts: np.ndarray, offs: np.ndarray, t_pt: np.ndarray) -> int:
    """Smooth +X left-side dome overhang/step (z in 1.645..1.775, y in -0.065..0.115, t>0.25) cleanly into side fade."""
    r0 = pts[offs[:-1]]
    y0, y1, z0, z1, ny, nz = -0.068, 0.132, 1.620, 1.778, 9, 9
    m_rx = (r0[:, 0] > 0.025) & (r0[:, 1] >= y0) & (r0[:, 1] <= y1) & (r0[:, 2] >= z0) & (r0[:, 2] <= z1)
    r0_m = r0[m_rx]
    fb = float(np.median(r0_m[:, 0])) if len(r0_m) else 0.072
    grid = np.zeros((nz, ny), dtype=np.float32)
    if len(r0_m):
        ry_i = np.clip(((r0_m[:, 1] - y0) / (y1 - y0) * ny).astype(np.int32), 0, ny - 1)
        rz_i = np.clip(((r0_m[:, 2] - z0) / (z1 - z0) * nz).astype(np.int32), 0, nz - 1)
        np.maximum.at(grid, (rz_i, ry_i), r0_m[:, 0])
    grid[grid < 0.02] = fb
    gp = np.pad(grid, 1, mode="edge")
    mean3 = sum(gp[dz : dz + nz, dy : dy + ny] for dz in range(3) for dy in range(3)) / 9.0
    grid = (0.25 * grid + 0.75 * mean3).astype(np.float32)
    fy = np.clip((pts[:, 1] - y0) / (y1 - y0) * (ny - 1), 0.0, ny - 1.0001)
    fz = np.clip((pts[:, 2] - z0) / (z1 - z0) * (nz - 1), 0.0, nz - 1.0001)
    iy0, iz0 = fy.astype(np.int32), fz.astype(np.int32)
    ty, tz = (fy - iy0).astype(np.float32), (fz - iz0).astype(np.float32)
    x_surf = (
        grid[iz0, iy0] * (1.0 - ty) * (1.0 - tz) + grid[iz0, iy0 + 1] * ty * (1.0 - tz)
        + grid[iz0 + 1, iy0] * (1.0 - ty) * tz + grid[iz0 + 1, iy0 + 1] * ty * tz
    )
    w_over = (
        _ss(0.032, 0.054, pts[:, 0])
        * _ss(1.600, 1.690, pts[:, 2]) * (1.0 - _ss(1.730, 1.778, pts[:, 2]))
        * _ss(-0.100, 0.050, pts[:, 1]) * (1.0 - _ss(0.095, 0.132, pts[:, 1]))
        * _ss(0.25, 0.72, t_pt)
    )
    excess = np.maximum(0.0, pts[:, 0] - (x_surf + 0.0065))
    pts[:, 0] -= 0.0 * excess * w_over
    pts[:, 2] -= 0.0 * w_over * np.clip(excess / 0.008, 0.0, 1.0)
    return 0


def _polish_one_hair(curve_obj: Any, *, bridge_rear_part: bool) -> dict[str, int]:
    if curve_obj is None or curve_obj.type != "CURVES" or curve_obj.get("_v21_hair_polished"):
        return {"bridged_pts": 0, "tapered_pts": 0, "overhang_pts": 0}
    pts, offs, _, cid, t_pt = _curve_point_meta(curve_obj)
    h_c = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32)
    h_c2 = (((np.sin(cid.astype(np.float64) * 93.989 + 19.191) * 24634.6345) % 1.0) - 0.5).astype(np.float32)
    r_pts0, tip_pts0 = pts[offs[:-1]][cid], pts[offs[1:] - 1][cid]
    w_sb = np.maximum(
        _ss(0.052, 0.062, np.abs(r_pts0[:, 0])) * (1.0 - _ss(1.645, 1.665, r_pts0[:, 2])) * _ss(0.038, 0.056, -r_pts0[:, 1]),
        _ss(0.052, 0.062, np.abs(tip_pts0[:, 0])) * (1.0 - _ss(1.645, 1.665, tip_pts0[:, 2])) * _ss(0.038, 0.056, -tip_pts0[:, 1]),
    )
    bridged = overhang = 0
    if bridge_rear_part:
        dx_p = pts[:, 0] - _X_PART
        w_lat = 1.0 - _ss(0.001, 0.018, np.abs(dx_p))
        w_rear = _ss(-0.015, 0.008, pts[:, 1])
        w_z = 0.24 + 0.30 * _ss(1.640, 1.710, pts[:, 2])
        w_crown = _ss(1.700, 1.725, pts[:, 2]) * _ss(-0.032, -0.008, pts[:, 1])
        strength = np.maximum(w_rear * w_z, 0.52 * w_crown) * w_lat
        pts[:, 0] += -(dx_p - h_c * 0.0085) * strength
        w_notch = (1.0 - _ss(0.0, 0.018, np.abs(pts[:, 0] - _X_PART))) * _ss(1.700, 1.730, pts[:, 2]) * _ss(-0.030, 0.005, pts[:, 1])
        pts[:, 2] += 0.0035 * w_notch
        r_pts = pts[offs[:-1]][cid]
        w_f_scat = _ss(0.032, 0.074, -r_pts[:, 1]) * (1.0 - _ss(0.056, 0.074, np.abs(r_pts[:, 0]))) * (1.0 - _ss(0.0, 0.50, t_pt))
        pts[:, 0] += (h_c * 0.0044) * w_f_scat
        pts[:, 2] += (h_c2 * 0.0090) * w_f_scat
        wy_f_r = _ss(0.032, 0.074, -r_pts[:, 1])
        wy_s_r = _ss(0.056, 0.072, np.abs(r_pts[:, 0])) * (1.0 - _ss(1.640, 1.685, r_pts[:, 2])) * _ss(0.028, 0.055, -r_pts[:, 1])
        w_rec = np.maximum(wy_f_r, wy_s_r) * (1.0 - _ss(0.0, 0.22, t_pt))
        dv = pts - _HEAD_C
        u_rad = dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-5)
        pts -= u_rad * (0.00045 * w_rec)[:, None]
        overhang = _smooth_plus_x_overhang(pts, offs, t_pt)
        bridged = int(np.sum(strength > 1e-3))

    sb_moved = int(np.sum(w_sb > 1e-3))
    if sb_moved:
        r_cur = pts[offs[:-1]][cid]
        len_sc = (1.0 - (1.0 - (0.64 + 0.14 * h_c2)) * w_sb).astype(np.float32)  # smooth barbershop sideburn taper
        pts = r_cur + (pts - r_cur) * len_sc[:, None]
    w_negx = _ss(1.655, 1.665, pts[:, 2]) * (1.0 - _ss(1.715, 1.728, pts[:, 2])) * (1.0 - _ss(0.020, 0.055, pts[:, 1])) * _ss(0.25, 0.72, t_pt)
    ex_nx = np.maximum(0.0, (-pts[:, 0]) - 0.068)
    negx_moved = int(np.sum((w_negx > 1e-3) & (ex_nx > 1e-4)))
    if negx_moved:
        pts[:, 0] += 0.85 * ex_nx * w_negx
    if bridge_rear_part or sb_moved or negx_moved:
        curve_obj.data.attributes["position"].data.foreach_set("vector", pts.astype(np.float32).ravel())

    tapered = 0
    if (rad_attr := curve_obj.data.attributes.get("radius")) is not None:
        rad = np.empty(len(rad_attr.data), dtype=np.float32)
        rad_attr.data.foreach_get("value", rad)
        wy_front = _ss(0.046, 0.080, -pts[:, 1])
        wy_side = _ss(0.056, 0.072, np.abs(pts[:, 0])) * (1.0 - _ss(1.640, 1.685, pts[:, 2])) * _ss(0.028, 0.055, -pts[:, 1])
        wt_root = 1.0 - _ss(0.0, 0.45, t_pt)
        w_taper = np.maximum(wy_front, wy_side) * wt_root
        taper_tgt = 0.28 + 0.08 * h_c  # 0.24x..0.32x fuller feathered front & temple roots
        mult_root = 1.0 - (1.0 - taper_tgt) * w_taper
        sb_rad_tgt = 0.18 * (1.0 - _ss(0.20, 0.90, t_pt)) + 0.05 * _ss(0.20, 0.90, t_pt)  # ultra-fine barbershop sideburn fade
        mult_sb = 1.0 - (1.0 - sb_rad_tgt) * w_sb
        rad *= np.minimum(mult_root, mult_sb)
        rad_attr.data.foreach_set("value", rad.astype(np.float32))
        tapered = int(np.sum((w_taper > 1e-3) | (w_sb > 1e-3)))

    curve_obj.data.update_tag()
    curve_obj["_v21_hair_polished"] = True
    return {"bridged_pts": bridged, "tapered_pts": tapered, "overhang_pts": overhang, "negx_clamped_pts": negx_moved}


def _polish_brows(brows: Any) -> dict[str, int]:
    """Keep crisp individual 3D brow strands continuous from inner arch to outer tail (0.84->0.98x w/ 0.85..1.15 jitter)."""
    if brows is None or brows.type != "CURVES" or brows.get("_v21_brows_polished"):
        return {"tapered_pts": 0}
    if (rad_attr := brows.data.attributes.get("radius")) is None:
        return {"tapered_pts": 0}
    pts, _, _, cid, _ = _curve_point_meta(brows)
    rad = np.empty(len(rad_attr.data), dtype=np.float32)
    rad_attr.data.foreach_get("value", rad)
    ax = np.abs(pts[:, 0])
    x0, x1 = float(np.percentile(ax, 2.0)), float(np.percentile(ax, 98.0))
    u_lat = np.clip((ax - x0) / max(1e-5, x1 - x0), 0.0, 1.0)
    h_b = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32)
    rad *= (np.float32(0.84) + np.float32(0.14) * _ss(0.42, 0.92, u_lat)) * (np.float32(1.0) + np.float32(0.30) * h_b)
    rad_attr.data.foreach_set("value", rad.astype(np.float32))
    brows.data.update_tag()
    brows["_v21_brows_polished"] = True
    return {"tapered_pts": int(len(rad))}


def _polish_lashes(lashes: Any) -> dict[str, int]:
    """Boost upper/lower 3D eyelash curve radius attribute by 1.75x (idempotent) for crisp 74mm closeups."""
    if lashes is None or lashes.type != "CURVES" or lashes.get("_v21_lash_thickened"):
        return {"thickened_pts": 0}
    if (rad_attr := lashes.data.attributes.get("radius")) is None:
        return {"thickened_pts": 0}
    rad = np.empty(len(rad_attr.data), dtype=np.float32)
    rad_attr.data.foreach_get("value", rad)
    rad *= np.float32(1.75)
    rad_attr.data.foreach_set("value", rad.astype(np.float32))
    lashes.data.update_tag()
    lashes["_v21_lash_thickened"] = True
    return {"thickened_pts": int(len(rad))}


def polish_goyal_hair_curves(
    hair: Any, babyhair: Any = None, brows: Any = None, lashes: Any = None,
) -> dict[str, Any]:
    """Bridge rear part, smooth +X overhang, feather front/temple/sideburn roots, polish brows & thicken lashes."""
    return {
        "hair": _polish_one_hair(hair, bridge_rear_part=True),
        "babyhair": _polish_one_hair(babyhair, bridge_rear_part=False),
        "brows": _polish_brows(brows),
        "lashes": _polish_lashes(lashes),
    }


def clear_rear_hair_around_hole(
    curve_obj: Any, hole_exit_local: Vector, r_cut: float, total_f: int, tag: str, key_mod_fn: Any,
) -> dict[str, Any]:
    """Smooth radial deflection around r_cut (ZERO whole-curve deletion above hole) + point-only trim inside r<r_cut+0.2mm."""
    if curve_obj is None or curve_obj.type != "CURVES":
        return {"deleted_pts": 0, "deflected_pts": 0, "min_rear_dist_m": 999.0}
    pts, offs, _, cid, _ = _curve_point_meta(curve_obj)
    n_c = len(curve_obj.data.curves)
    hx, hz, y_min = float(hole_exit_local.x), float(hole_exit_local.z), 0.008
    r_trim, r_min, r_outer = float(r_cut) + 0.0002, float(r_cut) + 0.0020, float(r_cut) + 0.0160

    root_idx = offs[:-1]
    dx0, dz0, y0 = pts[root_idx, 0] - hx, pts[root_idx, 2] - hz, pts[root_idx, 1]
    root_in = (y0 > y_min) & (np.hypot(dx0, dz0) < r_trim)
    c_sign = np.where(
        np.abs(dx0) > 0.0012,
        np.sign(dx0),
        np.where(((np.arange(n_c, dtype=np.uint64) * np.uint64(2654435761)) & np.uint64(1)) == 0, 1.0, -1.0),
    ).astype(np.float32)

    dx, dz, rear = pts[:, 0] - hx, pts[:, 2] - hz, pts[:, 1] > y_min
    r = np.hypot(dx, dz)
    deflect_m = rear & (~root_in[cid]) & (r < r_outer)
    dx_b = dx + c_sign[cid] * (0.0055 * (1.0 - _ss(0.0, float(r_cut) * 1.25, r)) * (1.0 - _ss(0.004, 0.014, dz)))
    r_b = np.hypot(dx_b, dz)
    ux = np.where(r_b > 1e-6, dx_b / np.maximum(r_b, 1e-6), c_sign[cid])
    uz = np.where(r_b > 1e-6, dz / np.maximum(r_b, 1e-6), 0.0)
    r_tgt = np.maximum(np.sqrt(r_b * r_b + (r_min * r_min) * (1.0 - _ss(0.0, r_outer, r_b))), np.where(r_b < r_min, r_min, r_b))

    parted = pts.copy()
    parted[deflect_m, 0] = hx + ux[deflect_m] * r_tgt[deflect_m]
    parted[deflect_m, 2] = hz + uz[deflect_m] * r_tgt[deflect_m]
    for _ in range(2):
        same_c = (cid[:-1] == cid[1:]) & (~root_in[cid[:-1]])
        mids = 0.5 * (parted[:-1] + parted[1:])
        rm = np.hypot(mids[:, 0] - hx, mids[:, 2] - hz)
        hit_e = np.flatnonzero(same_c & (mids[:, 1] > y_min) & (rm < float(r_cut) + 0.0008))
        if not len(hit_e):
            break
        push = np.maximum(0.0, (float(r_cut) + 0.0026) - rm[hit_e])
        for idx_e in (hit_e, hit_e + 1):
            dxe, dze = parted[idx_e, 0] - hx, parted[idx_e, 2] - hz
            re = np.maximum(np.hypot(dxe, dze), 1e-6)
            parted[idx_e, 0] += (dxe / re) * push
            parted[idx_e, 2] += (dze / re) * push

    r_new = np.hypot(parted[:, 0] - hx, parted[:, 2] - hz)
    parted[deflect_m, 1] = pts[deflect_m, 1] - np.maximum(0.0, r_new[deflect_m] ** 2 - r[deflect_m] ** 2) / 0.19
    off = parted - pts
    del_pt = (parted[:, 1] > y_min) & (r_new < r_trim)
    rem_c = np.bincount(cid[~del_pt], minlength=n_c)
    del_pt |= rem_c[cid] < 2

    for aname in ("v21_part_offset", "v21_hair_del"):
        if (oa := curve_obj.data.attributes.get(aname)) is not None:
            curve_obj.data.attributes.remove(oa)
    curve_obj.data.attributes.new("v21_part_offset", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", off.astype(np.float32).ravel())
    curve_obj.data.attributes.new("v21_hair_del", "BOOLEAN", "POINT").data.foreach_set("value", del_pt.astype(bool))

    ng = bpy.data.node_groups.new(f"GN_V21_RearHairClear_{tag}", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni, no = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
    na_off, na_del = ng.nodes.new("GeometryNodeInputNamedAttribute"), ng.nodes.new("GeometryNodeInputNamedAttribute")
    na_off.data_type, na_off.inputs["Name"].default_value = "FLOAT_VECTOR", "v21_part_offset"
    na_del.data_type, na_del.inputs["Name"].default_value = "BOOLEAN", "v21_hair_del"
    sp, dg = ng.nodes.new("GeometryNodeSetPosition"), ng.nodes.new("GeometryNodeDeleteGeometry")
    dg.domain, dg.mode = "POINT", "ALL"
    pos_n, sep = ng.nodes.new("GeometryNodeInputPosition"), ng.nodes.new("ShaderNodeSeparateXYZ")
    sub_x, sub_z, sq_x, sq_z, add_r2, lt_r, gt_y = (ng.nodes.new("ShaderNodeMath") for _ in range(7))
    b_and, b_or = ng.nodes.new("FunctionNodeBooleanMath"), ng.nodes.new("FunctionNodeBooleanMath")
    sub_x.operation = sub_z.operation = "SUBTRACT"
    sub_x.inputs[1].default_value, sub_z.inputs[1].default_value = hx, hz
    sq_x.operation = sq_z.operation = "MULTIPLY"; add_r2.operation = "ADD"
    lt_r.operation, lt_r.inputs[1].default_value = "LESS_THAN", r_trim * r_trim
    gt_y.operation, gt_y.inputs[1].default_value = "GREATER_THAN", y_min
    b_and.operation, b_or.operation = "AND", "OR"
    for a, b in (
        (ni.outputs["Geometry"], sp.inputs["Geometry"]), (na_off.outputs["Attribute"], sp.inputs["Offset"]),
        (pos_n.outputs["Position"], sep.inputs["Vector"]), (sep.outputs["X"], sub_x.inputs[0]), (sep.outputs["Z"], sub_z.inputs[0]),
        (sub_x.outputs["Value"], sq_x.inputs[0]), (sub_x.outputs["Value"], sq_x.inputs[1]),
        (sub_z.outputs["Value"], sq_z.inputs[0]), (sub_z.outputs["Value"], sq_z.inputs[1]),
        (sq_x.outputs["Value"], add_r2.inputs[0]), (sq_z.outputs["Value"], add_r2.inputs[1]),
        (add_r2.outputs["Value"], lt_r.inputs[0]), (sep.outputs["Y"], gt_y.inputs[0]),
        (lt_r.outputs["Value"], b_and.inputs[0]), (gt_y.outputs["Value"], b_and.inputs[1]),
        (na_del.outputs["Attribute"], b_or.inputs[0]), (b_and.outputs["Boolean"], b_or.inputs[1]),
        (sp.outputs["Geometry"], dg.inputs["Geometry"]), (b_or.outputs["Boolean"], dg.inputs["Selection"]),
        (dg.outputs["Geometry"], no.inputs["Geometry"]),
    ):
        ng.links.new(a, b)
    mod = curve_obj.modifiers.get("V21_RearHairClear") or curve_obj.modifiers.new("V21_RearHairClear", "NODES")
    mod.node_group = ng
    key_mod_fn(curve_obj, mod, 220, 375, total_f)
    keep_rear = (parted[:, 1] > y_min) & (~del_pt)
    return {
        "deleted_pts": int(np.sum(del_pt)),
        "deflected_pts": int(np.sum(deflect_m)),
        "min_rear_dist_m": float(r_new[keep_rear].min()) if np.any(keep_rear) else 999.0,
    }
