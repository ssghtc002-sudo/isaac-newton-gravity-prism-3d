"""
hg_vest_panels.py — SAPI plate geometry math, tearable Cordura panel,
and deformable Kevlar weave grid panel for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

import vest_contract as C


def _sapi_plate_dims(width_y: float, height_z: float) -> tuple[float, float, float, float, float, float]:
    """
    Canonical ergonomic SAPI / Bulletproof Vest Chest-Plate Octagon parameters:
      - Upper left & right tactical shoulder bevels: `z > 0.12 * height_z` tapers inward cleanly
        from full chest width (`0.50 * width_y`) to collar width (`0.24 * width_y`) at ~34-42° vest cut!
      - Subtle ergonomic lower waist bevels (`z < -0.40 * height_z` to `0.40 * width_y`) complete
        the iconic 8-sided ballistic chest-plate silhouette.
    Returns `(hy, hz, y_top, z_sh, y_bot, z_bot)`.
    """
    hy = 0.5 * width_y
    hz = 0.5 * height_z
    y_top = 0.24 * width_y
    z_sh = 0.12 * height_z
    y_bot = 0.40 * width_y
    z_bot = -0.40 * height_z
    return (hy, hz, y_top, z_sh, y_bot, z_bot)


def _sapi_max_y_at_z(z: float, width_y: float, height_z: float) -> float:
    """Exact half-width `|y|` of the SAPI bulletproof vest chest-plate octagon at height `z`."""
    hy, hz, y_top, z_sh, y_bot, z_bot = _sapi_plate_dims(width_y, height_z)
    if z > z_sh:
        u = C.clamp((z - z_sh) / max(1e-6, hz - z_sh), 0.0, 1.0)
        return C.lerp(hy, y_top, u)
    if z < z_bot:
        u = C.clamp((z_bot - z) / max(1e-6, z_bot + hz), 0.0, 1.0)
        return C.lerp(hy, y_bot, u)
    return hy


def _sapi_z_bounds_at_y(y: float, width_y: float, height_z: float) -> tuple[float, float]:
    """Exact `(z_min, z_max)` vertical span inside the SAPI vest chest-plate octagon at horizontal `y`."""
    hy, hz, y_top, z_sh, y_bot, z_bot = _sapi_plate_dims(width_y, height_z)
    ay = abs(y)
    if ay <= y_top:
        z_max = hz
    else:
        u_top = C.clamp((ay - y_top) / max(1e-6, hy - y_top), 0.0, 1.0)
        z_max = C.lerp(hz, z_sh, u_top)
    if ay <= y_bot:
        z_min = -hz
    else:
        u_bot = C.clamp((ay - y_bot) / max(1e-6, hy - y_bot), 0.0, 1.0)
        z_min = C.lerp(-hz, z_bot, u_bot)
    return (z_min, z_max)


def _sapi_perimeter_points_32(width_y: float, height_z: float) -> list[tuple[float, float]]:
    """
    Generate 32 strictly CCW perimeter `(y, z)` vertices along the exact 8-sided SAPI
    bulletproof vest chest-plate octagon, hitting ALL 8 sharp tactical bevel corners cleanly
    with zero rounding (`32 = 8 tear petals * 4 sub-arcs`).
    """
    hy, hz, y_top, z_sh, y_bot, z_bot = _sapi_plate_dims(width_y, height_z)
    corners: list[tuple[float, float]] = [
        (hy, z_bot),     # 0: Right waist knee
        (hy, z_sh),      # 1: Right shoulder bevel start
        (y_top, hz),     # 2: Top-right collar corner
        (-y_top, hz),    # 3: Top-left collar corner
        (-hy, z_sh),     # 4: Left shoulder bevel start
        (-hy, z_bot),    # 5: Left waist knee
        (-y_bot, -hz),   # 6: Bottom-left hem corner
        (y_bot, -hz),    # 7: Bottom-right hem corner
    ]
    # Segment counts summing to 32 (left-right symmetric, uniform angular density!)
    seg_counts = (4, 4, 4, 4, 4, 2, 8, 2)
    pts: list[tuple[float, float]] = []
    n_c = len(corners)
    for idx, n_seg in enumerate(seg_counts):
        p0 = corners[idx]
        p1 = corners[(idx + 1) % n_c]
        for s in range(n_seg):
            t = s / float(n_seg)
            pts.append((C.lerp(p0[0], p1[0], t), C.lerp(p0[1], p1[1], t)))
    return pts


def _build_tearable_panel(
    name: str,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    thickness: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Build a curved ergonomic SAPI Bulletproof Vest Chest-Plate layer (8-sided tactical vest
    octagon silhouette with 42° shoulder bevels) featuring a high-detail 8-petal polar tear zone
    at the impact center (Y=0, Z=0). At `Tear = 0.0` it is 100% seamless; at `Tear = 1.0` the 8
    jagged Cordura/Kevlar petals violently peel forward (+X) and outward around the punched hole!
    """
    n_petals = 8
    sub_per_petal = 4
    r_hole = 0.0195   # Wide enough for 2.15x bullet (R=9.7mm) with zero clipping!
    r_outer = 0.036

    bm = bmesh.new()
    half_y = 0.5 * width_y

    def _curve_x(y: float) -> float:
        return 0.014 * ((y / half_y) ** 2)

    # Exact 32 CCW SAPI vest chest-plate octagon outer perimeter vertices
    outer_pts = _sapi_perimeter_points_32(width_y, height_z)
    n_ring = len(outer_pts)  # 32 = n_petals * sub_per_petal
    ring_angles = [math.atan2(zo, yo) for yo, zo in outer_pts]

    ring_inner = []
    ring_outer = []
    for i in range(n_ring):
        yo, zo = outer_pts[i]
        ang = ring_angles[i]
        ca, sa = math.cos(ang), math.sin(ang)
        yi, zi = r_outer * ca, r_outer * sa
        ring_inner.append(bm.verts.new((_curve_x(yi), yi, zi)))
        ring_outer.append(bm.verts.new((_curve_x(yo), yo, zo)))

    ring_mid = []
    for i in range(n_ring):
        yi = 0.5 * (ring_inner[i].co.y + ring_outer[i].co.y)
        zi = 0.5 * (ring_inner[i].co.z + ring_outer[i].co.z)
        ring_mid.append(bm.verts.new((_curve_x(yi), yi, zi)))

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm.faces.new((ring_inner[i], ring_mid[i], ring_mid[ni], ring_inner[ni]))
        bm.faces.new((ring_mid[i], ring_outer[i], ring_outer[ni], ring_mid[ni]))

    ring_hole = []
    for i in range(n_ring):
        ang = ring_angles[i]
        yh, zh = r_hole * math.cos(ang), r_hole * math.sin(ang)
        ring_hole.append(bm.verts.new((_curve_x(yh), yh, zh)))

    for i in range(n_ring):
        ni = (i + 1) % n_ring
        bm.faces.new((ring_hole[i], ring_inner[i], ring_inner[ni], ring_hole[ni]))

    # 8 separate triangular tear petals attached ONLY at r_hole (4 smooth sub-arcs per petal!)
    bm.verts.ensure_lookup_table()
    r_m = r_hole * 0.52
    for p_idx in range(n_petals):
        base_i = p_idx * sub_per_petal
        idx_seq = [(base_i + k) % n_ring for k in range(sub_per_petal + 1)]
        v_h = [ring_hole[idx] for idx in idx_seq]
        a_seq = [ring_angles[idx] for idx in idx_seq]
        v_m = [
            bm.verts.new((_curve_x(r_m * math.cos(ak)), r_m * math.cos(ak), r_m * math.sin(ak)))
            for ak in a_seq
        ]
        a_mid = a_seq[sub_per_petal // 2]
        v_tip = bm.verts.new((0.0, 0.0005 * math.cos(a_mid), 0.0005 * math.sin(a_mid)))

        for k in range(sub_per_petal):
            bm.faces.new((v_h[k], v_m[k], v_m[k + 1], v_h[k + 1]))
            bm.faces.new((v_m[k], v_tip, v_m[k + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

    sk_basis = obj.shape_key_add(name="Basis", from_mix=False)
    sk_tear = obj.shape_key_add(name="Tear", from_mix=False)
    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        rad = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if rad < r_hole - 1e-4:
            frac = 1.0 - (rad / r_hole)
            jagged = 1.0 + 0.25 * math.sin(ang * 5.0 + 0.7)
            push_x = (0.020 * frac + 0.005 * frac * frac) * jagged
            new_r = r_hole + 0.0072 * frac * jagged
            sk_tear.data[idx].co = Vector((co.x + push_x, new_r * math.cos(ang), new_r * math.sin(ang)))
        elif rad < r_outer + 0.005:
            u = 1.0 - C.clamp((rad - r_hole) / (r_outer - r_hole), 0.0, 1.0)
            sk_tear.data[idx].co = Vector((co.x + 0.010 * u * u, co.y * (1.0 + 0.08 * u), co.z * (1.0 + 0.08 * u)))
        else:
            sk_tear.data[idx].co = co
    sk_basis.value = 1.0
    sk_tear.value = 0.0

    sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0.0
    sol.use_even_offset = True
    return obj




def _build_deformable_grid_panel(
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
    Build a high-resolution curved ergonomic SAPI Bulletproof Vest Chest-Plate panel (100% pure-quad
    exact SAPI octagon with razor-sharp shoulder bevels matching Layers 1-3 to 0.000mm!) with smooth
    impact deformation Shape Key:
      - Layer 4 (Kevlar 3): deep impact crater pocket cradling the 2.15x mushroomed copper flower!
      - Layer 5 (Catch Mesh): deep 4.6cm soccer-net trampoline cone + radial pull wrinkles!
      - Layer 6 (Trauma Foam): soft broad cushion depression absorbing the net bulge!
    """
    bm = bmesh.new()
    verts_grid = []
    half_y, half_z, _, z_sh, _, z_bot = _sapi_plate_dims(width_y, height_z)

    # Piecewise-linear Z rows landing EXACTLY on `z_bot` and `z_sh` so all 8 SAPI corners stay razor-crisp!
    n_bot = max(4, int(round(grid_n * 0.10)))
    n_top = max(12, int(round(grid_n * 0.38)))
    n_mid = max(8, grid_n - n_bot - n_top)
    z_rows: list[float] = []
    for k in range(n_bot):
        z_rows.append(C.lerp(-half_z, z_bot, k / float(n_bot)))
    for k in range(n_mid):
        z_rows.append(C.lerp(z_bot, z_sh, k / float(n_mid)))
    for k in range(n_top + 1):
        z_rows.append(C.lerp(z_sh, half_z, k / float(n_top)))

    n_z_quads = len(z_rows) - 1
    for vz in z_rows:
        row = []
        row_hy = _sapi_max_y_at_z(vz, width_y, height_z)
        for iy in range(grid_n + 1):
            vy = -row_hy + 2.0 * row_hy * (iy / float(grid_n))
            vx = 0.014 * ((vy / half_y) ** 2)
            row.append(bm.verts.new((vx, vy, vz)))
        verts_grid.append(row)

    for iz in range(n_z_quads):
        for iy in range(grid_n):
            bm.faces.new((
                verts_grid[iz][iy],
                verts_grid[iz][iy + 1],
                verts_grid[iz + 1][iy + 1],
                verts_grid[iz + 1][iy],
            ))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)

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
            radial_pull = 1.0 - pull_inward * (u * (1.0 - 0.55 * u))
            sk_def.data[idx].co = Vector((co.x + dx, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_def.data[idx].co = co

    sk_basis.value = 1.0
    sk_def.value = 0.0

    sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    sol.thickness = thickness
    sol.offset = 0.0
    sol.use_even_offset = True
    return obj


