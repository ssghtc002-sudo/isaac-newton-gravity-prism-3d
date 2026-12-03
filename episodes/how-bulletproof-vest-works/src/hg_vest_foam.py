"""
hg_vest_foam.py — Sculpted ballistic trauma foam pad geometry and relief channels
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

import vest_contract as C
from hg_vest_panels import _sapi_max_y_at_z, _sapi_plate_dims, _sapi_z_bounds_at_y


def _trauma_pad_relief_x(y: float, z: float, width_y: float, height_z: float) -> float:
    """
    Sculpted 3x4 vertical/horizontal ribbed shock-absorption channel relief for the front `-X` face
    of Layer 6 (`L6_TraumaFoam`). Positive X carves smooth recessed flex channels (+2.8mm inward),
    while negative X subtly pillows the 12 (3x4) cushion islands (-0.75mm proud) inside a clean
    molded SAPI perimeter frame.
    """
    max_y = _sapi_max_y_at_z(z, width_y, height_z)
    half_z = 0.5 * height_z
    edge_margin = min((max_y - abs(y)) * 0.85, half_z - abs(z))
    # Outer 8.5mm molded lip stays flush (0.0); perimeter relief groove frames the 3x4 shock cells
    lip_mask = C.smoothstep(0.0085, 0.0135, edge_margin)
    perim_groove = 1.0 - C.smoothstep(0.0022, 0.0062, abs(edge_margin - 0.0135))

    # 3 columns (vertical grooves at y = -0.033, +0.033) x 4 rows (horizontal grooves at z = -0.050, 0.000, +0.050)
    dv = min(abs(y + 0.033), abs(y - 0.033))
    dh = min(abs(z + 0.050), abs(z), abs(z - 0.050))
    g_v = 1.0 - C.smoothstep(0.0024, 0.0068, dv)
    g_h = 1.0 - C.smoothstep(0.0024, 0.0068, dh)

    groove = max(perim_groove * 0.82, max(g_v, g_h) * lip_mask)
    island_mask = lip_mask * (1.0 - groove)
    pillow = -0.00075 * island_mask * C.smoothstep(0.005, 0.016, min(dv, dh))
    return 0.0028 * groove + pillow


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
    Build Layer 6 (`L6_TraumaFoam`) as a watertight solid sculpted SAPI trauma-pad slab with
    a crisp 3x4 vertical/horizontal ribbed shock-absorption channel relief carved directly into
    the front `-X` vertices in BOTH `Basis` and `Foam_Cushion` Shape Keys (plus molded chamfered
    rim walls & realistic closed-cell thickness compression on impact with zero Solidify foldover!).
    """
    bm = bmesh.new()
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
            row_f.append(bm.verts.new((vx_mid - half_t + relief, vy, vz)))
            row_b.append(bm.verts.new((vx_mid + half_t, vy, vz)))
        front_grid.append(row_f)
        back_grid.append(row_b)

    # Front `-X` sculpted 3x4 ribbed surface faces & smooth ergonomic back `+X` faces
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
        rim_f_mid.append(bm.verts.new((vf_co.x + 0.0018, vf_co.y + 0.0010 * rad_yz.y, vf_co.z + 0.0010 * rad_yz.z)))
        rim_b_mid.append(bm.verts.new((vb_co.x - 0.0018, vb_co.y + 0.0010 * rad_yz.y, vb_co.z + 0.0010 * rad_yz.z)))

    for k in range(n_rim):
        nk = (k + 1) % n_rim
        bm.faces.new((front_rim[k], rim_f_mid[k], rim_f_mid[nk], front_rim[nk]))
        bm.faces.new((rim_f_mid[k], rim_b_mid[k], rim_b_mid[nk], rim_f_mid[nk]))
        bm.faces.new((rim_b_mid[k], back_rim[k], back_rim[nk], rim_b_mid[nk]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    # Basis & Foam_Cushion Shape Keys: preserve the 3x4 front relief while compressing foam on impact!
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
            # Front `-X` sculpted vertices indent full 22mm while back `+X` bulges 78% (real foam compression!)
            comp_mult = 1.0 if co.x < vx_mid else 0.78
            radial_pull = 1.0 - pull_inward * (u * (1.0 - 0.55 * u))
            sk_def.data[idx].co = Vector((co.x + dx * comp_mult, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_def.data[idx].co = co

    sk_basis.value = 1.0
    sk_def.value = 0.0
    return obj


