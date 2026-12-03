"""
hg_vest_collar.py — SAPI perimeter binding collar and curved front strip builder
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Vector

from hg_vest_panels import _sapi_perimeter_points_32


def _build_sapi_binding_collar(
    name: str,
    width_y: float,
    height_z: float,
    thickness: float,
    front_proud: float,
    back_proud: float,
    band_w: float,
    out_ext: float,
    chamfer: float,
    binding_mat: bpy.types.Material,
    stitch_mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Sweep a watertight beveled perimeter binding collar around the exact 32-point curved SAPI
    octagon silhouette (conforming to `x = 0.014 * (y / half_y)^2`) plus crisp 3D dashed
    lock-stitching along the front inner seam.
    """
    half_y = 0.5 * width_y
    outer_pts = _sapi_perimeter_points_32(width_y, height_z)
    n_ring = len(outer_pts)

    # Compute exact CCW mitered inward normals in YZ so all 8 SAPI bevel corners stay razor-uniform!
    miters: list[tuple[float, float]] = []
    for i in range(n_ring):
        p_prev = outer_pts[(i - 1) % n_ring]
        p_cur = outer_pts[i]
        p_next = outer_pts[(i + 1) % n_ring]
        e0y, e0z = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
        e1y, e1z = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l0 = max(1e-8, math.hypot(e0y, e0z))
        l1 = max(1e-8, math.hypot(e1y, e1z))
        n0y, n0z = -e0z / l0, e0y / l0
        n1y, n1z = -e1z / l1, e1y / l1
        by, bz = n0y + n1y, n0z + n1z
        bl = math.hypot(by, bz)
        if bl < 1e-6:
            miters.append((n1y, n1z))
        else:
            by /= bl
            bz /= bl
            cos_h = max(0.60, by * n1y + bz * n1z)
            miters.append((by / cos_h, bz / cos_h))

    xf = -(0.5 * thickness + front_proud)
    xb = +(0.5 * thickness + back_proud)
    s_out = -out_ext
    s_in = +band_w
    ch = min(chamfer, 0.30 * (s_in - s_out), 0.30 * (xb - xf))

    # 8-vertex chamfered closed cross-section profile: (inward_offset_s, rel_x)
    profile: tuple[tuple[float, float], ...] = (
        (s_out + ch, xf),
        (s_in - ch, xf),
        (s_in, xf + ch),
        (s_in, xb - ch),
        (s_in - ch, xb),
        (s_out + ch, xb),
        (s_out, xb - ch),
        (s_out, xf + ch),
    )
    n_prof = len(profile)

    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(n_ring):
        yo, zo = outer_pts[i]
        my, mz = miters[i]
        ring_v = []
        for s_val, dx_rel in profile:
            py = yo + s_val * my
            pz = zo + s_val * mz
            px = 0.014 * ((py / half_y) ** 2) + dx_rel
            ring_v.append(bm.verts.new((px, py, pz)))
        rings.append(ring_v)

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        for k in range(n_prof):
            nk = (k + 1) % n_prof
            face = bm.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
            face.material_index = 0

    # Add crisp 3D dashed perimeter lock-stitches (`material_index = 1`) along the front collar seam!
    s_stitch = max(0.0020, band_w - 0.0030)
    seam_pts = [
        (outer_pts[i][0] + s_stitch * miters[i][0], outer_pts[i][1] + s_stitch * miters[i][1])
        for i in range(n_ring)
    ]
    hl_base = 0.0018
    hw = 0.00045
    st_proud = 0.00045
    st_embed = 0.00025

    for i in range(n_ring):
        p0 = seam_pts[i]
        p1 = seam_pts[(i + 1) % n_ring]
        dy, dz = p1[0] - p0[0], p1[1] - p0[1]
        seg_l = math.hypot(dy, dz)
        if seg_l < 0.004:
            continue
        ty, tz = dy / seg_l, dz / seg_l
        ny, nz = -tz, ty
        n_st = max(1, int(round(seg_l / 0.0072)))
        hl = min(hl_base, 0.28 * (seg_l / n_st))
        for j in range(n_st):
            u_c = (j + 0.5) / float(n_st)
            cy = p0[0] + dy * u_c
            cz = p0[1] + dz * u_c
            x_surf = 0.014 * ((cy / half_y) ** 2) + xf
            x_f = x_surf - st_proud
            x_b = x_surf + st_embed
            corners_yz = (
                (cy - ty * hl - ny * hw, cz - tz * hl - nz * hw),
                (cy + ty * hl - ny * hw, cz + tz * hl - nz * hw),
                (cy + ty * hl + ny * hw, cz + tz * hl + nz * hw),
                (cy - ty * hl + ny * hw, cz - tz * hl + nz * hw),
            )
            vf = [bm.verts.new((x_f, qy, qz)) for qy, qz in corners_yz]
            vb = [bm.verts.new((x_b, qy, qz)) for qy, qz in corners_yz]
            st_faces = [
                bm.faces.new((vf[0], vf[1], vf[2], vf[3])),
                bm.faces.new((vb[3], vb[2], vb[1], vb[0])),
            ]
            for k in range(4):
                nk = (k + 1) % 4
                st_faces.append(bm.faces.new((vf[k], vb[k], vb[nk], vf[nk])))
            for sf in st_faces:
                sf.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(binding_mat)
    mesh.materials.append(stitch_mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _add_curved_front_strip(
    bm: Any,
    width_y: float,
    thickness: float,
    y_lo: float,
    y_hi: float,
    z_lo: float,
    z_hi: float,
    x_embed: float,
    x_proud: float,
    chamfer: float,
    n_seg_y: int = 12,
    mat_idx: int = 0,
) -> None:
    """
    Append a watertight 4-sided chamfered curved tactical webbing strap / Velcro patch / bar-tack
    conforming precisely to the Layer 1 SAPI front `-X` chest curvature (`x_front = 0.014*(y/hy)^2 - t/2`).
    """
    if y_hi <= y_lo + 1e-4 or z_hi <= z_lo + 1e-4:
        return
    half_y = 0.5 * width_y
    ch_y = min(chamfer, 0.25 * (y_hi - y_lo))
    ch_z = min(chamfer, 0.28 * (z_hi - z_lo))
    ch_x = min(chamfer, 0.42 * x_proud)

    y_vals: list[float] = [y_lo, y_lo + ch_y]
    span_in = (y_hi - ch_y) - (y_lo + ch_y)
    steps = max(1, int(n_seg_y))
    for k in range(1, steps):
        y_vals.append((y_lo + ch_y) + span_in * (k / float(steps)))
    y_vals.extend([y_hi - ch_y, y_hi])

    rings: list[list[Any]] = []
    n_rings = len(y_vals)
    for r_idx, vy in enumerate(y_vals):
        is_end = (r_idx == 0) or (r_idx == n_rings - 1)
        x_front_base = 0.014 * ((vy / half_y) ** 2) - 0.5 * thickness
        x_b = x_front_base + x_embed
        x_f = x_front_base - x_proud + (ch_x if is_end else 0.0)
        z0 = z_lo + (ch_z if is_end else 0.0)
        z1 = z_hi - (ch_z if is_end else 0.0)
        x_f_in = min(x_b - 1e-4, x_f + (0.0 if is_end else ch_x))
        z0_in = min(0.5 * (z0 + z1) - 1e-5, z0 + (0.0 if is_end else ch_z))
        z1_in = max(0.5 * (z0 + z1) + 1e-5, z1 - (0.0 if is_end else ch_z))

        prof = (
            (x_b, z0),
            (x_f_in, z0),
            (x_f, z0_in),
            (x_f, z1_in),
            (x_f_in, z1),
            (x_b, z1),
        )
        rings.append([bm.verts.new((px, vy, pz)) for px, pz in prof])

    n_p = 6
    for i in range(n_rings - 1):
        for k in range(n_p):
            nk = (k + 1) % n_p
            f = bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
            f.material_index = mat_idx

    f_start = bm.faces.new(list(reversed(rings[0])))
    f_start.material_index = mat_idx
    f_end = bm.faces.new(rings[-1])
    f_end.material_index = mat_idx


def _build_shoulder_buckle_straps(
    name: str,
    width_y: float,
    height_z: float,
    thickness: float,
    strap_mat: bpy.types.Material,
    buckle_mat: bpy.types.Material,
    stitch_mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build sculpted left & right tactical plate-carrier shoulder straps arching over the upper
    SAPI collar shoulders (`y = ±0.040..±0.064`, leaving center `|y| < 0.036` 100% clear for
    the Beat 3 leader pin) with matte-black polymer side-release buckle clips & bar-tack keepers.
    """
    half_y = 0.5 * width_y
    half_z = 0.5 * height_z
    bm = bmesh.new()

    def _add_box_seg(
        x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat_idx: int
    ) -> None:
        vs = [
            bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
            bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
            bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
            bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
        ]
        for q in (
            (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
            (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7),
        ):
            f = bm.faces.new((vs[q[0]], vs[q[1]], vs[q[2]], vs[q[3]]))
            f.material_index = mat_idx

    # Arch waypoints: (dx_from_front_surf, z_offset_from_top, strap_thick)
    arch_pts = (
        (-0.0012, -0.022, 0.0044),
        (-0.0018, -0.010, 0.0046),
        (-0.0008, +0.003, 0.0048),
        (+0.0045, +0.012, 0.0048),
        (+0.0140, +0.016, 0.0046),
        (+0.0250, +0.014, 0.0044),
        (+0.0335, +0.006, 0.0040),
        (+0.0365, -0.004, 0.0036),
    )

    for side in (-1.0, 1.0):
        yc = side * 0.052
        hw = 0.0120
        x_base = 0.014 * ((yc / half_y) ** 2) - 0.5 * thickness
        rings: list[list[Any]] = []
        n_ap = len(arch_pts)
        for k, (dx, dz, st) in enumerate(arch_pts):
            # Local tangent in XZ for clean strap thickness normal
            dx_p = arch_pts[min(n_ap - 1, k + 1)][0] - arch_pts[max(0, k - 1)][0]
            dz_p = arch_pts[min(n_ap - 1, k + 1)][1] - arch_pts[max(0, k - 1)][1]
            tl = max(1e-6, math.hypot(dx_p, dz_p))
            nx, nz = -dz_p / tl, dx_p / tl
            cx, cz = x_base + dx, half_z + dz
            ht = 0.5 * st
            rings.append([
                bm.verts.new((cx - nx * ht, yc - hw, cz - nz * ht)),
                bm.verts.new((cx + nx * ht, yc - hw, cz + nz * ht)),
                bm.verts.new((cx + nx * ht, yc + hw, cz + nz * ht)),
                bm.verts.new((cx - nx * ht, yc + hw, cz - nz * ht)),
            ])
        for k in range(n_ap - 1):
            for c in range(4):
                nc = (c + 1) % 4
                f = bm.faces.new((rings[k][c], rings[k][nc], rings[k + 1][nc], rings[k + 1][c]))
                f.material_index = 0
        bm.faces.new(list(reversed(rings[0]))).material_index = 0
        bm.faces.new(rings[-1]).material_index = 0

        # Sculpted matte-polymer side-release shoulder buckle seated on front upper strap
        bx_f = x_base - 0.0066
        bx_b = x_base + 0.0008
        bz0, bz1 = half_z - 0.015, half_z + 0.001
        _add_box_seg(bx_f, bx_b, yc - 0.0138, yc + 0.0138, bz0, bz1, mat_idx=1)
        # Side release latch ears + raised center keeper bar
        _add_box_seg(bx_f + 0.0012, bx_b - 0.0006, yc - 0.0160, yc + 0.0160, bz0 + 0.004, bz1 - 0.004, mat_idx=1)
        _add_box_seg(bx_f - 0.0012, bx_f + 0.0010, yc - 0.0115, yc + 0.0115, bz0 + 0.0055, bz1 - 0.0055, mat_idx=1)
        # Stitched Velcro keeper tab directly below buckle
        _add_box_seg(x_base - 0.0042, x_base + 0.0004, yc - 0.0108, yc + 0.0108, bz0 - 0.0055, bz0 - 0.0020, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(strap_mat)
    mesh.materials.append(buckle_mat)
    mesh.materials.append(stitch_mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj



