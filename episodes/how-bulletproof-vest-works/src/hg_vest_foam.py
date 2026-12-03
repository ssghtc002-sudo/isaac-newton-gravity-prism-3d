"""
hg_vest_foam.py — Sculpted 3D cellular / honeycomb SKYDEX-style ballistic trauma pad
(`L6_TraumaFoam`) with staggered ~7x9 rounded-hexagonal shock-absorber domes, per-vertex
`CellDomeMask` color attribute, and `Foam_Cushion` impact deformation Shape Key.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
from mathutils import Vector

import vest_contract as C
from hg_vest_panels import _sapi_max_y_at_z, _sapi_plate_dims


def _trauma_pad_relief_x(y: float, z: float, width_y: float, height_z: float) -> float:
    """
    Molded SAPI perimeter frame lip (`edge_margin < 9.5mm` stays flush at `0.0`) transitioning
    smoothly into a `+1.8mm` recessed cellular tray bed that houses the sculpted 3D SKYDEX domes.
    """
    max_y = _sapi_max_y_at_z(z, width_y, height_z)
    half_z = 0.5 * height_z
    edge_margin = min((max_y - abs(y)) * 0.85, half_z - abs(z))
    bed_mask = C.smoothstep(0.0080, 0.0135, edge_margin)
    perim_groove = 1.0 - C.smoothstep(0.0018, 0.0046, abs(edge_margin - 0.0115))
    return 0.0018 * bed_mask + 0.0007 * perim_groove


def _append_skydex_cellular_domes(
    bm: bmesh.types.BMesh,
    mask_layer: Any,
    width_y: float,
    height_z: float,
    thickness: float,
) -> int:
    """
    Sculpt a crisp staggered honeycomb grid (~7x9 cells) of raised rounded-hexagonal SKYDEX
    shock-absorber domes with recessed central impact dimple cups directly onto the recessed
    front `-X` tray bed of `L6_TraumaFoam`, setting `mask_layer` (`0.0..1.0`) per vertex so
    the olive-lime cellular accent rims lock 100% to the 3D domes even during impact denting.
    """
    half_y = 0.5 * width_y
    half_z = 0.5 * height_z
    half_t = 0.5 * thickness

    pitch_y = 0.0232
    pitch_z = 0.0202
    n_seg = 12
    # Cross-section rings from tray seat -> raised dome rim -> recessed center shock dimple:
    # (radius_m, dx_from_tray_bed_m, olive_lime_mask)
    ring_profile: tuple[tuple[float, float, float], ...] = (
        (0.0096, +0.0009, 0.00),  # Embedded base foot inside charcoal bed
        (0.0085, -0.0022, 0.40),  # Outer tapered dome sidewall
        (0.0067, -0.0044, 1.00),  # Raised shock-absorber dome crown rim (olive-lime!)
        (0.0045, -0.0042, 0.88),  # Inner dimple lip
        (0.0024, -0.0015, 0.08),  # Dark recessed central dimple throat
    )

    cell_count = 0
    for iz in range(-4, 5):  # 9 honeycomb rows
        cz = iz * pitch_z
        row_shift = 0.5 * pitch_y if (iz % 2 != 0) else 0.0
        for iy in range(-4, 5):  # up to 7 columns per row inside SAPI bevels
            cy = iy * pitch_y + row_shift
            max_y_here = _sapi_max_y_at_z(cz, width_y, height_z)
            # Keep every 3D cellular dome cleanly inside the molded SAPI perimeter lip
            if (max_y_here - abs(cy)) * 0.88 < 0.0155 or (half_z - abs(cz)) < 0.0155:
                continue

            rings: list[list[bmesh.types.BMVert]] = []
            for r_base, dx_loc, m_val in ring_profile:
                ring_v: list[bmesh.types.BMVert] = []
                for s in range(n_seg):
                    th = 2.0 * math.pi * s / n_seg
                    # Subtle 6-lobe rounded-hexagon footprint matching real SKYDEX cells
                    r_hex = r_base * (1.0 + 0.055 * math.cos(6.0 * th))
                    py = cy + r_hex * math.cos(th)
                    pz = cz + r_hex * math.sin(th)
                    vx_bed = 0.014 * ((py / half_y) ** 2) - half_t + 0.0018
                    v = bm.verts.new((vx_bed + dx_loc, py, pz))
                    v[mask_layer] = m_val
                    ring_v.append(v)
                rings.append(ring_v)

            vx_ctr_bed = 0.014 * ((cy / half_y) ** 2) - half_t + 0.0018
            v_ctr = bm.verts.new((vx_ctr_bed - 0.0011, cy, cz))
            v_ctr[mask_layer] = 0.0

            for rk in range(len(rings) - 1):
                r0, r1 = rings[rk], rings[rk + 1]
                for s in range(n_seg):
                    ns = (s + 1) % n_seg
                    bm.faces.new((r0[s], r1[s], r1[ns], r0[ns]))
            r_last = rings[-1]
            for s in range(n_seg):
                ns = (s + 1) % n_seg
                bm.faces.new((r_last[s], v_ctr, r_last[ns]))
            # Cap base foot into recessed bed so each 3D dome is a 100% watertight solid manifold
            bm.faces.new(rings[0])
            cell_count += 1

    return cell_count


def _build_sculpted_trauma_foam_panel(
    name: str,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    thickness: float,
    grid_n: int,
    shape_name: str,
    max_depth_x: float,
    cone_radius: float,
    pull_inward: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build Layer 6 (`L6_TraumaFoam`) as a watertight solid sculpted SAPI 3D cellular SKYDEX
    trauma pad featuring a recessed ~7x9 staggered honeycomb grid of rounded-hexagonal
    shock-absorber domes, a deformation-invariant `CellDomeMask` vertex color attribute,
    and realistic closed-cell `Foam_Cushion` impact compression Shape Key.
    """
    bm = bmesh.new()
    mask_layer = bm.verts.layers.float.new("dome_mask")
    half_y, half_z, _, z_sh, _, z_bot = _sapi_plate_dims(width_y, height_z)
    half_t = 0.5 * thickness

    # Piecewise-linear Z rows landing EXACTLY on `z_bot` and `z_sh` for razor-crisp SAPI bevels
    n_bot = max(6, int(round(grid_n * 0.10)))
    n_top = max(16, int(round(grid_n * 0.38)))
    n_mid = max(12, grid_n - n_bot - n_top)
    z_rows: list[float] = []
    for k in range(n_bot):
        z_rows.append(C.lerp(-half_z, z_bot, k / float(n_bot)))
    for k in range(n_mid):
        z_rows.append(C.lerp(z_bot, z_sh, k / float(n_mid)))
    for k in range(n_top + 1):
        z_rows.append(C.lerp(z_sh, half_z, k / float(n_top)))

    n_z_quads = len(z_rows) - 1
    front_grid: list[list[Any]] = []
    back_grid: list[list[Any]] = []

    for iz, vz in enumerate(z_rows):
        row_f = []
        row_b = []
        row_hy = _sapi_max_y_at_z(vz, width_y, height_z)
        is_z_edge = (iz == 0) or (iz == n_z_quads)
        for iy in range(grid_n + 1):
            vy = -row_hy + 2.0 * row_hy * (iy / float(grid_n))
            vx_mid = 0.014 * ((vy / half_y) ** 2)
            is_edge = is_z_edge or (iy == 0) or (iy == grid_n)
            relief = 0.0 if is_edge else _trauma_pad_relief_x(vy, vz, width_y, height_z)
            vf = bm.verts.new((vx_mid - half_t + relief, vy, vz))
            vb = bm.verts.new((vx_mid + half_t, vy, vz))
            vf[mask_layer] = 0.0
            vb[mask_layer] = 0.0
            row_f.append(vf)
            row_b.append(vb)
        front_grid.append(row_f)
        back_grid.append(row_b)

    # Front `-X` recessed tray surface & smooth ergonomic back `+X` faces
    for iz in range(n_z_quads):
        for iy in range(grid_n):
            bm.faces.new((
                front_grid[iz][iy],
                front_grid[iz][iy + 1],
                front_grid[iz + 1][iy + 1],
                front_grid[iz + 1][iy],
            ))
            bm.faces.new((
                back_grid[iz][iy],
                back_grid[iz + 1][iy],
                back_grid[iz + 1][iy + 1],
                back_grid[iz][iy + 1],
            ))

    # Watertight molded beveled perimeter rim wall stitching front & back SAPI boundaries
    front_rim: list[Any] = []
    back_rim: list[Any] = []
    for iy in range(grid_n):
        front_rim.append(front_grid[0][iy])
        back_rim.append(back_grid[0][iy])
    for iz in range(n_z_quads):
        front_rim.append(front_grid[iz][grid_n])
        back_rim.append(back_grid[iz][grid_n])
    for iy in range(grid_n, 0, -1):
        front_rim.append(front_grid[n_z_quads][iy])
        back_rim.append(back_grid[n_z_quads][iy])
    for iz in range(n_z_quads, 0, -1):
        front_rim.append(front_grid[iz][0])
        back_rim.append(back_grid[iz][0])

    n_rim = len(front_rim)
    rim_f_mid: list[Any] = []
    rim_b_mid: list[Any] = []
    for k in range(n_rim):
        vf_co = front_rim[k].co
        vb_co = back_rim[k].co
        rad_yz = Vector((0.0, vf_co.y, vf_co.z))
        if rad_yz.length > 1e-6:
            rad_yz.normalize()
        vmf = bm.verts.new((vf_co.x + 0.0018, vf_co.y + 0.0010 * rad_yz.y, vf_co.z + 0.0010 * rad_yz.z))
        vmb = bm.verts.new((vb_co.x - 0.0018, vb_co.y + 0.0010 * rad_yz.y, vb_co.z + 0.0010 * rad_yz.z))
        vmf[mask_layer] = 0.0
        vmb[mask_layer] = 0.0
        rim_f_mid.append(vmf)
        rim_b_mid.append(vmb)

    for k in range(n_rim):
        nk = (k + 1) % n_rim
        bm.faces.new((front_rim[k], rim_f_mid[k], rim_f_mid[nk], front_rim[nk]))
        bm.faces.new((rim_f_mid[k], rim_b_mid[k], rim_b_mid[nk], rim_f_mid[nk]))
        bm.faces.new((rim_b_mid[k], back_rim[k], back_rim[nk], rim_b_mid[nk]))

    # Sculpt ~7x9 staggered 3D SKYDEX cellular shock-absorber domes onto recessed front tray!
    _append_skydex_cellular_domes(bm, mask_layer, width_y, height_z, thickness)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    vert_masks = [float(v[mask_layer]) for v in bm.verts]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    # Write deformation-invariant `CellDomeMask` color attribute for two-tone charcoal/olive-lime shader
    attr = (
        mesh.color_attributes["CellDomeMask"]
        if "CellDomeMask" in mesh.color_attributes
        else mesh.color_attributes.new(name="CellDomeMask", type="FLOAT_COLOR", domain="POINT")
    )
    for idx, mv in enumerate(vert_masks):
        attr.data[idx].color = (mv, mv, mv, 1.0)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    # Basis & Foam_Cushion Shape Keys: preserve 3D cellular domes while compressing cleanly on impact!
    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_def = obj.shape_key_add(name=shape_name, from_mix=False)

    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        r = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if r < cone_radius:
            u = 1.0 - (r / cone_radius)
            cone = u ** 1.65
            fold = 1.0 + 0.07 * math.cos(4.0 * ang) * math.sin(u * math.pi)
            dx = max_depth_x * cone * fold
            vx_mid = 0.014 * ((co.y / half_y) ** 2)
            comp_mult = 1.0 if co.x < vx_mid else 0.78
            radial_pull = 1.0 - pull_inward * (u * (1.0 - 0.55 * u))
            sk_def.data[idx].co = Vector((co.x + dx * comp_mult, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_def.data[idx].co = co

    sk_basis.value = 1.0
    sk_def.value = 0.0
    return obj
