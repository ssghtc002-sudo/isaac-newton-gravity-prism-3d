"""hero_warship_snap.py — V2.4 Wide Hero-Scale Buckled Dark-Steel Cutaway (1700), Split-Normal Fracture Bulkheads & Thick Ribbed Steel Debris + Bubble Wakes (<= 335 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_vfx_bubbles as BUB
import studio_animation as SA
import torpedo_contract as C


def add_box(
    bm: Any, loc: tuple[float, float, float], dims: tuple[float, float, float],
    rot_y: float = 0.0, rot_x: float = 0.0, mat_idx: int = 0,
) -> None:
    mat = Matrix.Translation(loc) @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X") @ Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if mat_idx != 0:
        vset = set(ret["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_idx


def _add_segmented_ibeam(
    bm: Any, x0: float, x1: float, yc: float, zc: float, width_y: float, height_z: float,
    n_seg: int = 20, mat_idx: int = 0,
) -> None:
    """Build X-segmented flanged dark-steel I-beam girder so shape keys bend & crimp it smoothly at X=0."""
    fl_t, web_t = height_z * 0.22, width_y * 0.26
    dx = (x1 - x0) / float(n_seg)
    for i in range(n_seg):
        xc = x0 + (i + 0.5) * dx
        seg_l = dx * 1.02
        add_box(bm, (xc, yc, zc + 0.5 * (height_z - fl_t)), (seg_l, width_y, fl_t), mat_idx=mat_idx)
        add_box(bm, (xc, yc, zc - 0.5 * (height_z - fl_t)), (seg_l, width_y, fl_t), mat_idx=mat_idx)
        add_box(bm, (xc, yc, zc), (seg_l, web_t, height_z - 1.6 * fl_t), mat_idx=mat_idx)


def _add_heavy_sheared_plate(
    bm: Any, loc: tuple[float, float, float], length: float, height: float, thick: float,
    rot_y: float, rot_x: float, seed: int, rim_idx: int = 1, add_ribs: bool = True,
) -> None:
    """V2.5 (1740/1840): Thick beveled steel plate (0.16-0.20m): outer=mat 0 (hull_red_antifoul/grey), inner+bevel+rims+ribs=mat 1 (charred_steel)!"""
    xf = Matrix.Translation(loc) @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X")
    nx, nz, bev = 5, 4, min(0.032, thick * 0.22)
    g0, gb, g1 = [], [], []
    for ix in range(nx + 1):
        u = ix / float(nx)
        row0, rowb, row1 = [], [], []
        for iz in range(nz + 1):
            v = iz / float(nz)
            jag_x = 0.12 * length * math.sin(v * 5.8 + seed * 1.7) * (1.0 if ix in (0, nx) else 0.18)
            jag_z = 0.08 * height * math.cos(u * 4.5 + seed * 2.1) * (1.0 if iz in (0, nz) else 0.12)
            bend_y = 0.075 * length * ((u - 0.5) ** 2) * (1.0 if seed % 2 == 0 else -1.0)
            px, pz = (u - 0.5) * length + jag_x, (v - 0.5) * height + jag_z
            bx = px * (0.985 if ix in (0, nx) else 1.0)
            bz = pz * (0.985 if iz in (0, nz) else 1.0)
            row0.append(bm.verts.new(xf @ Vector((bx, bend_y - 0.5 * thick, bz))))
            rowb.append(bm.verts.new(xf @ Vector((px, bend_y - 0.5 * thick + bev, pz))))
            row1.append(bm.verts.new(xf @ Vector((px, bend_y + 0.5 * thick, pz))))
        g0.append(row0); gb.append(rowb); g1.append(row1)
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new((g0[ix][iz], g0[ix + 1][iz], g0[ix + 1][iz + 1], g0[ix][iz + 1])).material_index = 0
            bm.faces.new((g1[ix][iz + 1], g1[ix + 1][iz + 1], g1[ix + 1][iz], g1[ix][iz])).material_index = rim_idx
    for ix in range(nx):
        for iz, flip in ((0, False), (nz, True)):
            for p_a, p_b in ((g0, gb), (gb, g1)):
                vs = (p_a[ix][iz], p_b[ix][iz], p_b[ix + 1][iz], p_a[ix + 1][iz])
                bm.faces.new(tuple(reversed(vs)) if flip else vs).material_index = rim_idx
    for iz in range(nz):
        for ix, flip in ((0, True), (nx, False)):
            for p_a, p_b in ((g0, gb), (gb, g1)):
                vs = (p_a[ix][iz], p_a[ix][iz + 1], p_b[ix][iz + 1], p_b[ix][iz])
                bm.faces.new(tuple(reversed(vs)) if flip else vs).material_index = rim_idx
    if add_ribs:
        for rz in (-0.28 * height, 0.24 * height):
            ret = bmesh.ops.create_cube(bm, size=1.0, matrix=xf @ Matrix.Translation((0.0, 0.5 * thick + 0.12, rz)) @ Matrix.Diagonal((length * 0.84, 0.24, 0.12, 1.0)))
            vset = set(ret["verts"])
            for f in bm.faces:
                if all(v in vset for v in f.verts): f.material_index = rim_idx
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=xf @ Matrix.Translation((0.12 * length * (1 if seed % 2 == 0 else -1), 0.5 * thick + 0.10, 0.0)) @ Matrix.Diagonal((0.14, 0.20, height * 0.82, 1.0)))
        vset = set(ret["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts): f.material_index = rim_idx


def _add_twisted_ibeam(
    bm: Any, loc: tuple[float, float, float], length: float, width: float, height: float,
    rot_y: float, rot_x: float, twist_rad: float = 0.22,
) -> None:
    """Build true flanged steel I-beam girder chunk (top/bottom flanges + web) with torsional twist."""
    xf = Matrix.Translation(loc) @ Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X")
    fl_t, web_t = height * 0.22, width * 0.26
    for part_loc, part_dims in (
        ((0.0, 0.0,  0.5 * (height - fl_t)), (length, width, fl_t)),
        ((0.0, 0.0, -0.5 * (height - fl_t)), (length, width, fl_t)),
        ((0.0, 0.0,  0.0),                   (length, web_t, height - 1.8 * fl_t)),
    ):
        m = xf @ Matrix.Translation(part_loc) @ Matrix.Rotation(twist_rad, 4, "X") @ Matrix.Diagonal((*part_dims, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def create_bmesh_obj(
    name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any,
    edge_split: bool = False, split_sharp_bmesh: bool = False,
) -> Any:
    """Create smooth mesh with sharp edges + WeightedNormal; static bmesh split_edges on fractured rigid hulls prevents salmon normal-bleed!"""
    if len(bm.faces) < 8000:
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if edge_split or split_sharp_bmesh:
        ang_lim = math.radians(24.0 if split_sharp_bmesh else 32.0)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang_lim:
                e.smooth = False
    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh); bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    if split_sharp_bmesh:
        es = obj.modifiers.new("EdgeSplitSharp", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle, es.use_edge_sharp = True, math.radians(24.0), True
    elif edge_split:
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True
    return obj


def _hull_half_beam(z: float) -> float:
    """Exact profiled starboard/port half-beam |Y(Z)| of destroyer_hull_real.glb at X~0 (local Z rel KEEL_PIVOT_Z)."""
    if z <= 0.5: return C.lerp(1.10, 2.55, C.clamp(z / 0.5, 0.0, 1.0))
    if z <= 1.5: return C.lerp(2.55, 4.00, (z - 0.5) / 1.0)
    if z <= 4.0: return C.lerp(4.00, 6.10, (z - 1.5) / 2.5)
    if z <= 6.0: return C.lerp(6.10, 8.05, (z - 4.0) / 2.0)
    return min(8.60, 8.05 + 0.25 * (z - 6.0))


def _add_contoured_rib(bm: Any, xc: float, thick_x: float, z_lo: float, z_hi: float, y_back: float, inset: float = 0.42) -> None:
    """Build hull-contoured transverse steel bulkhead rib strictly INSIDE curved outer red hull."""
    zs = [C.lerp(z_lo, z_hi, i / 7.0) for i in range(8)]
    for i in range(len(zs) - 1):
        za, zb = zs[i], zs[i + 1]
        yf = -max(0.8, _hull_half_beam(min(za, zb)) - inset)
        yb = max(yf + 0.35, y_back)
        add_box(bm, (xc, 0.5 * (yf + yb), 0.5 * (za + zb)), (thick_x, yb - yf, (zb - za) + 0.04))


def _add_segmented_slab(bm: Any, x0: float, x1: float, yc: float, zc: float, sy: float, sz: float, n_seg: int = 24, gap_half: float = 0.0) -> None:
    """X-segmented horizontal slab so SagWhip + YieldCrease V-buckle it smoothly (optional center fracture gap!)."""
    dx = (x1 - x0) / float(n_seg)
    for i in range(n_seg):
        xc = x0 + (i + 0.5) * dx
        if gap_half > 0.0 and abs(xc) < gap_half:
            continue
        add_box(bm, (xc, yc, zc), (dx * 1.02, sy, sz))


def build_internal_cutaway_girders(mats: dict[str, Any], col: Any, parent: Any) -> tuple[Any, Any]:
    """V2.5 (1700): X-segmented cutaway chamber + V-buckled/fractured bottom keel sill bar + buckled 3D dark-steel girders."""
    bm_ch = bmesh.new()
    _add_segmented_slab(bm_ch, -8.30, 8.30, 1.25, 4.42, 0.50, 7.45, n_seg=24)  # Segmented dark back bulkhead
    _add_segmented_slab(bm_ch, -8.30, 8.30, -3.10, 8.06, 8.20, 0.32, n_seg=24)  # Segmented buckled upper ceiling
    _add_segmented_slab(bm_ch, -8.30, 8.30, -1.20, 0.78, 4.40, 0.30, n_seg=24, gap_half=0.58)  # Fractured lower sill bar!
    for sx in (-8.22, 8.22):
        _add_contoured_rib(bm_ch, sx, 0.38, 0.78, 8.08, y_back=1.25, inset=0.45)
    chamber = create_bmesh_obj("Intact_Cutaway_Chamber", bm_ch, [mats["keel_steel"]], col, parent, edge_split=True)

    bm_g = bmesh.new()
    _add_segmented_ibeam(bm_g, -8.15, 8.15, -2.25, 1.52, 1.70, 1.04, n_seg=24, mat_idx=0)
    _add_segmented_ibeam(bm_g, -8.15, 8.15, -0.45, 1.65, 1.20, 0.92, n_seg=24, mat_idx=0)
    _add_segmented_ibeam(bm_g, -8.15, 8.15, -3.75, 2.95, 1.32, 0.84, n_seg=24, mat_idx=0)
    _add_segmented_ibeam(bm_g, -8.15, 8.15, -5.05, 4.45, 1.26, 0.80, n_seg=24, mat_idx=0)
    _add_segmented_ibeam(bm_g, -8.15, 8.15, -6.15, 5.95, 1.22, 0.76, n_seg=24, mat_idx=0)
    _add_segmented_ibeam(bm_g, -8.15, 8.15, -7.05, 7.35, 1.18, 0.72, n_seg=24, mat_idx=0)

    for bx in (-6.60, -4.40, -2.20, 2.20, 4.40, 6.60):
        _add_contoured_rib(bm_g, bx, 0.30, 0.85, 7.95, y_back=0.65, inset=0.58)
        for z_f, h_f in ((1.90, 1.45), (3.85, 1.70), (5.80, 1.70), (7.30, 1.15)):
            yf = -(_hull_half_beam(z_f - 0.5 * h_f) - 0.60)
            add_box(bm_g, (bx, yf, z_f), (0.46, 0.36, h_f), mat_idx=0)

    for b0, b1 in ((-6.60, -4.40), (-4.40, -2.20), (-2.20, 0.0), (0.0, 2.20), (2.20, 4.40), (4.40, 6.60)):
        xm = 0.5 * (b0 + b1)
        add_box(bm_g, (xm, -3.15, 2.35), (2.45, 0.30, 0.28), rot_y=math.radians(32.0 if xm < 0 else -32.0), mat_idx=0)
        add_box(bm_g, (xm, -4.75, 4.35), (2.45, 0.30, 0.28), rot_y=math.radians(-32.0 if xm < 0 else 32.0), mat_idx=0)
        add_box(bm_g, (xm, -6.25, 6.65), (2.45, 0.34, 0.26), rot_y=math.radians(24.0 if xm < 0 else -24.0), mat_idx=0)

    # V2.5 (1700): V-crimped & fractured center bottom keel sill plates + torn midship web plates & thin sheared stress rims
    tear_specs = (
        (-0.88, -1.75, 0.72, -24.0, -10.0, 1.48, 0.34), ( 0.88, -1.75, 0.72,  24.0,  10.0, 1.48, 0.34),
        (-0.34, -2.35, 1.52,  26.0, -14.0, 1.10, 0.85), ( 0.38, -2.25, 1.62, -28.0,  12.0, 1.05, 0.82),
        (-0.42, -3.85, 2.95, -22.0,  16.0, 1.15, 0.90), ( 0.44, -3.70, 3.08,  24.0, -14.0, 1.12, 0.86),
        (-0.30, -5.15, 4.45,  29.0, -11.0, 1.18, 0.92), ( 0.34, -5.00, 4.55, -25.0,  15.0, 1.15, 0.88),
        (-0.38, -6.25, 5.95, -20.0,  14.0, 1.10, 0.85), ( 0.36, -6.10, 6.08,  22.0, -12.0, 1.08, 0.84),
        (-0.26, -7.10, 7.35,  18.0, -10.0, 1.04, 0.78), ( 0.28, -7.00, 7.42, -21.0,  11.0, 1.02, 0.76),
    )
    for tx, ty, tz, ry_d, rx_d, tl, th in tear_specs:
        ry, rx = math.radians(ry_d), math.radians(rx_d)
        add_box(bm_g, (tx, ty, tz), (tl, 0.28, th), rot_y=ry, rot_x=rx, mat_idx=0)
        edge_x = tx + math.copysign(0.5 * tl - 0.03, -tx)
        add_box(bm_g, (edge_x, ty - 0.04, tz), (0.08, 0.30, th * 0.94), rot_y=ry, rot_x=rx, mat_idx=1)

    stress_mat = mats.get("keel_stress_steel", mats["keel_steel"])
    girders = create_bmesh_obj("Intact_Internal_Girders", bm_g, [mats["keel_steel"], stress_mat], col, parent, edge_split=True)
    return chamber, girders


def buckle_fracture_seam(bm: Any, sign_x: float) -> None:
    """V2.5 (1740/1840): Jagged steel hull tear STRICTLY below main weather deck (z<12.2m) — keeps needle mast & superstructure 100% rigid!"""
    ph1, ph2 = (0.35, 1.40) if sign_x > 0.0 else (2.45, -0.85)
    slant = 0.24 if sign_x > 0.0 else -0.20
    for v in bm.verts:
        if v.co.z >= 12.2:
            continue
        ax = abs(v.co.x)
        if ax < 6.0:
            z_mask = C.clamp(1.0 - C.smoothstep(10.4, 12.2, v.co.z), 0.0, 1.0)
            w = ((1.0 - ax / 6.0) ** 1.45) * z_mask
            jag_x = sign_x * w * (
                slant * (v.co.z - 5.2)
                + 1.95 * math.sin(v.co.z * 0.68 + v.co.y * 0.31 + ph1)
                + 0.95 * math.cos(v.co.z * 1.55 - v.co.y * 0.64 + ph2)
                + 0.48 * math.sin(v.co.z * 2.65 + ph1 * 2.0)
            )
            buckle_y = w * (0.64 if sign_x > 0.0 else 0.54) * math.sin(v.co.z * 0.78 + ph2) * (1.0 if v.co.y >= 0.0 else -1.0)
            buckle_z = -w * 0.62 * (0.45 + 0.55 * math.cos(v.co.y * 0.48 + ph1))
            v.co.x += jag_x; v.co.y += buckle_y; v.co.z += buckle_z


def build_fracture_bulkhead_and_girders(prefix: str, sign_x: float, mats: dict[str, Any], col: Any, parent: Any) -> list[Any]:
    """V2.5 (1740/1840): Exact hull_red_antifoul outer + charred_steel inner/bevel torn plates (ZERO salmon-pink flaps!) + twisted girders."""
    bm_blk = bmesh.new()
    _add_contoured_rib(bm_blk, sign_x * (2.20 if sign_x > 0.0 else 1.75), 0.55, 0.7, 11.6, y_back=7.2, inset=0.48)
    _add_contoured_rib(bm_blk, sign_x * 4.2, 0.45, 0.8, 11.4, y_back=7.2, inset=0.52)
    for z_dk, x_ext in ((1.8, 2.6), (4.2, 3.0), (6.6, 3.2), (9.0, 2.8), (11.0, 2.3)):
        add_box(bm_blk, (sign_x * (0.5 * x_ext + 0.4), 0.0, z_dk), (x_ext, (_hull_half_beam(z_dk) - 0.45) * 1.88, 0.30), rot_y=math.radians(8.0 * sign_x))
    for y_w in ((-3.2, -0.6, 2.2) if sign_x > 0.0 else (-2.6, 0.4, 3.0)):
        add_box(bm_blk, (sign_x * 1.8, y_w, 6.0), (2.8, 0.28, 8.6))

    bm_pl_red, bm_pl_grey = bmesh.new(), bmesh.new()
    # V2.6 (1740/1840): Tighter bilge-conforming asymmetric torn keel lip plates hugging hull curvature organically!
    red_specs = (
        ((1.25, 2.4, 1.55, 13.0, 11.0, -0.25), (2.95, 2.8, 1.75, -11.0, 8.0, -0.35), (4.85, 2.5, 1.65, 9.0, 6.0, -0.18), (5.95, 2.1, 1.45, -14.0, 4.0, -0.22), (2.40, 2.2, 1.45, -10.0, 9.0, 0.15))
        if sign_x > 0.0 else
        ((0.90, 2.2, 1.45, -15.0, 12.0, 0.22), (2.25, 2.7, 1.65, 12.0, 9.0, 0.30), (3.90, 2.9, 1.80, -9.0, 7.0, 0.20), (5.40, 2.3, 1.50, 13.0, 5.0, 0.25), (3.60, 2.1, 1.40, 11.0, 10.0, -0.15))
    )
    grey_specs = (
        ((7.4, 3.1, 2.0, -12.0, 8.0, -0.28), (9.6, 2.9, 1.9, 14.0, 5.0, -0.18), (11.4, 2.6, 1.7, -11.0, 6.0, -0.20))
        if sign_x > 0.0 else
        ((7.7, 3.0, 1.9, 13.0, 8.0, 0.26), (9.9, 3.1, 1.9, -13.0, 5.0, 0.20), (11.1, 2.5, 1.7, 12.0, 6.0, 0.18))
    )
    seed_off = 7 if sign_x > 0.0 else 53
    for idx, (fz, fl, fh, ry, rx, x_j) in enumerate(red_specs):
        fy = -(_hull_half_beam(fz) - 0.34) * (1.0 if idx < 4 else -0.78)
        _add_heavy_sheared_plate(bm_pl_red, (sign_x * (0.08 + 0.14 * fl) + x_j, fy, fz), fl, fh, 0.18, math.radians(ry * sign_x), math.radians(rx), idx + seed_off, rim_idx=1, add_ribs=True)
    for idx, (fz, fl, fh, ry, rx, x_j) in enumerate(grey_specs):
        _add_heavy_sheared_plate(bm_pl_grey, (sign_x * (0.12 + 0.14 * fl) + x_j, -(_hull_half_beam(fz) - 0.32), fz), fl, fh, 0.18, math.radians(ry * sign_x), math.radians(rx), idx + seed_off + 19, rim_idx=1, add_ribs=True)

    bm_gird, bm_cold = bmesh.new(), bmesh.new()
    girder_specs = (
        (-2.6, 1.3, 4.2, 34.0, -12.0, 0.58, 0.72), (-0.7, 2.0, 4.8, -26.0, 15.0, 0.64, 0.78), (1.5, 1.9, 3.4, 20.0, -8.0, 0.52, 0.62),
        (-4.4, 3.8, 4.1, -30.0, 14.0, 0.50, 0.62), (-1.2, 5.2, 4.4, 24.0, -16.0, 0.54, 0.66), (2.6, 4.6, 3.5, -21.0, 10.0, 0.48, 0.58),
        (-5.8, 7.2, 4.0, 28.0, -14.0, 0.50, 0.62), (-2.1, 8.6, 3.8, -32.0, 12.0, 0.48, 0.58), (1.4, 9.5, 4.1, 21.0, -9.0, 0.48, 0.58),
        (-4.6, 10.8, 3.2, -24.0, 14.0, 0.46, 0.54), (-3.2, 2.8, 3.9, 16.0, -18.0, 0.54, 0.66), (-5.2, 5.8, 3.6, -22.0, 12.0, 0.48, 0.60),
    )
    for idx, (gy, gz, gl, ry_deg, rx_deg, gw, gh) in enumerate(girder_specs):
        ry = math.radians((ry_deg if sign_x > 0.0 else -ry_deg * 0.92) * (1.0 if sign_x > 0.0 else -1.0))
        rx = math.radians(rx_deg * (1.0 if sign_x > 0.0 else -0.88))
        y_eff = gy * (1.0 if sign_x > 0.0 else 0.92)
        _add_twisted_ibeam(bm_gird, (sign_x * (0.45 - 0.38 * gl), y_eff, gz), gl, gw, gh, ry, rx, twist_rad=0.30 * (1 if idx % 2 == 0 else -1))
        add_box(bm_cold, (sign_x * (0.45 - 0.86 * gl), y_eff, gz), (0.16, gw * 0.94, gh * 0.94), ry, rx)

    charred = mats.get("charred_steel", mats["keel_steel"])
    return [
        create_bmesh_obj(f"{prefix}_Fracture_Bulkhead", bm_blk, [mats["keel_steel"]], col, parent, edge_split=True),
        create_bmesh_obj(f"{prefix}_ShearedPlates_DarkSteel", bm_pl_red, [mats["hull_red_antifoul"], charred], col, parent, edge_split=True, split_sharp_bmesh=True),
        create_bmesh_obj(f"{prefix}_ShearedPlates_UpperGrey", bm_pl_grey, [mats["hull_grey"], charred], col, parent, edge_split=True, split_sharp_bmesh=True),
        create_bmesh_obj(f"{prefix}_Snapped_Girders", bm_gird, [mats["keel_steel"]], col, parent, edge_split=True),
        create_bmesh_obj(f"{prefix}_Snapped_ColdEdges", bm_cold, [charred], col, parent, edge_split=True),
    ]


def build_fracture_debris(col: Any, mats: dict[str, Any]) -> list[Any]:
    """V2.6 (1740/1840): Darker wet subsea-attenuated debris plates + charred steel bevels/I-beams + soft cyan-white feathered wake trails."""
    snap_f = int(C.EV["keel_snap"])
    specs = (
        (-1.6, -1.2, -11.4, -3.2, -0.8, -2.8, (3.4, 0.56, 0.66), ( 1.4, -2.1,  0.9), "keel_steel", "ibeam"),
        ( 2.1, -0.8, -12.6,  3.5, -0.9, -2.4, (2.8, 0.52, 0.62), (-1.7,  1.6, -1.2), "keel_steel", "ibeam"),
        (-0.5, -0.4, -13.2, -1.4, -0.6, -3.4, (3.1, 0.18, 1.85), ( 1.1,  1.8, -1.3), "debris_subsea_red", "plate"),
        ( 1.2, -1.4, -10.8,  2.6, -0.8, -3.2, (2.9, 0.18, 1.75), (-1.5, -1.3,  1.6), "debris_subsea_red", "plate"),
        (-2.4,  0.6, -12.0, -3.8, -0.5, -3.8, (3.3, 0.54, 0.64), ( 1.9, -1.5,  0.8), "keel_steel", "ibeam"),
        ( 0.4, -1.0, -14.0,  1.1, -0.7, -3.6, (2.7, 0.18, 1.65), (-1.2,  2.0, -1.1), "debris_subsea_grey", "plate"),
        ( 2.8,  0.8, -11.2,  4.1, -0.4, -2.7, (2.6, 0.16, 1.55), ( 1.6,  1.2, -1.5), "debris_subsea_red", "plate"),
        (-1.2, -1.4, -13.8, -2.2, -0.8, -4.1, (2.9, 0.50, 0.60), (-1.8,  1.5,  1.0), "keel_steel", "ibeam"),
        ( 1.5, -0.2, -12.4,  2.4, -0.6, -3.9, (2.5, 0.48, 0.58), ( 1.5, -1.9, -0.8), "keel_steel", "ibeam"),
        (-0.2,  1.2, -11.6, -0.8, -0.4, -3.3, (3.0, 0.54, 0.62), ( 2.0,  1.1, -1.6), "keel_steel", "ibeam"),
    )
    debris: list[Any] = []
    charred = mats.get("charred_steel", mats["keel_steel"])
    bub_mat, wake_mat = mats.get("subsea_micro_bubble", mats["cavitation_bubble"]), mats.get("debris_wake", mats["breach_subsea_foam"])
    kfs = sorted(set(range(snap_f, C.TOTAL_FRAMES + 1, 8)) | {snap_f, 1740, 1840, C.TOTAL_FRAMES})
    for idx, (x0, y0, z0, vx, vy, vz, dims, omega, mkey, kind) in enumerate(specs):
        bm, mat_main = bmesh.new(), mats.get(mkey, mats["keel_steel"])
        if kind == "ibeam":
            _add_twisted_ibeam(bm, (0.0, 0.0, 0.0), dims[0], dims[1], dims[2], 0.0, 0.0, twist_rad=0.30)
            mat_list = [mat_main]
        else:
            _add_heavy_sheared_plate(bm, (0.0, 0.0, 0.0), dims[0], dims[2], dims[1], 0.0, 0.0, idx + 21, rim_idx=1, add_ribs=True)
            mat_list = [mat_main, charred]
        obj = create_bmesh_obj(f"Keel_Snap_Debris_{idx}", bm, mat_list, col, None, edge_split=True, split_sharp_bmesh=True)
        # Feathered upward-trailing cyan-white foam trail + smooth O(1) UV micro-bubble stream (visible_shadow=False via make_smooth_vfx_mesh!)
        bm_rib = bmesh.new(); uv_r = bm_rib.loops.layers.uv.new("UVMap")
        BUB.add_debris_wake_ribbon(bm_rib, uv_r, 3.2 + 1.4 * BUB.hash01(idx * 5.3), 0.28 + 0.16 * BUB.hash01(idx * 8.1), idx * 2.7)
        wake_rib = BUB.make_smooth_vfx_mesh(f"Keel_Snap_DebrisRibbon_{idx}", bm_rib, wake_mat, col, None)
        bm_w = bmesh.new()
        for bi in range(18):
            u_b, s = (bi + 0.5) / 18.0, idx * 19.3 + bi * 3.71
            BUB.add_smooth_micro_bubble(bm_w, ((BUB.hash01(s) - 0.5) * (0.55 + 1.15 * u_b), (BUB.hash01(s + 1.2) - 0.5) * (0.45 + 0.85 * u_b), 0.35 + 5.2 * (u_b ** 1.12)), 0.038 + 0.095 * (BUB.hash01(s + 2.5) ** 1.8) * (1.0 - 0.35 * u_b))
        wake = BUB.make_smooth_vfx_mesh(f"Keel_Snap_DebrisWake_{idx}", bm_w, bub_mat, col, None)
        for o_v in (obj, wake_rib, wake):
            SA.keyframe_visibility(o_v, [(snap_f, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for fi in kfs:
            dt = (fi - snap_f) / float(C.FPS); drag = 1.0 - math.exp(-1.15 * dt)
            pos = Vector((x0 + vx * drag * 1.35, y0 + vy * drag * 1.10, z0 + vz * dt - 2.4 * (dt ** 1.40)))
            obj.location, obj.rotation_euler = pos, Euler((omega[0] * dt, omega[1] * dt, omega[2] * dt), "XYZ")
            obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
            wake.location = wake_rib.location = pos
            wake.keyframe_insert("location", frame=fi); wake_rib.keyframe_insert("location", frame=fi)
        debris.append(obj)
    return debris
