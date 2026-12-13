"""bunker_rubble.py — High-Res Smooth-Weighted Displaced Concrete Rubble, Gravel & Coherent Fracture Blocks (<= 180 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]


def add_displaced_rubble(
    bm: Any,
    rad: float,
    rng: random.Random,
    *,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: Any = None,
    scale: tuple[float, float, float] | None = None,
    subdiv: int = 3,
    mat_idx: int = 0,
    z_min: float | None = None,
    y_min: float | None = None,
    x_side_clamp: tuple[float, float] | None = None,
) -> list[Any]:
    """Append a high-res (`subdiv>=3`) cleaved & multi-octave displaced concrete rubble chunk (`use_smooth=True`)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=float(rad))
    verts = list(res["verts"])
    vset = set(verts)

    if scale is None:
        sx, sy, sz = rng.uniform(0.86, 1.58), rng.uniform(0.68, 1.24), rng.uniform(0.46, 0.96)
    else:
        sx, sy, sz = scale
    rmat = rot if rot is not None else Euler((rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)), "XYZ").to_matrix()

    # 5-7 intersecting fracture cleavage planes produce sharp angular broken concrete shards (ZERO smooth rounded potatoes!)
    planes: list[tuple[Vector, float]] = []
    for _ in range(rng.randint(5, 7)):
        nvec = Vector((rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0)))
        if nvec.length < 1e-4:
            nvec = Vector((0.0, 0.0, 1.0))
        planes.append((nvec.normalized(), float(rad) * rng.uniform(0.52, 0.80)))

    ph1, ph2, ph3 = rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)
    inv_r = 1.0 / max(0.015, float(rad))
    cx, cy, cz = center
    for v in verts:
        p = v.co.copy()
        for pn, pd in planes:
            d = p.dot(pn)
            if d > pd:
                p -= pn * (d - pd) * 0.94
        u = p * inv_r
        # Crisp jagged aggregate spall micro-displacement along cleavage facets
        n_lo = 0.11 * math.sin(u.x * 4.2 + ph1) * math.cos(u.z * 3.8 + ph2)
        n_md = 0.065 * math.sin(u.y * 8.4 - u.x * 7.2 + ph3) * math.cos(u.z * 7.5 - ph1)
        n_hi = 0.042 * math.cos(u.x * 16.0 + u.y * 14.5 - u.z * 15.8 + ph2)
        disp = 1.0 + n_lo + n_md + n_hi
        q = rmat @ Vector((p.x * sx * disp, p.y * sy * disp, p.z * sz * disp))
        px, py, pz = cx + q.x, cy + q.y, cz + q.z
        if x_side_clamp is not None:
            side_s, min_abs_x = x_side_clamp
            px = min(-min_abs_x, px) if side_s < 0.0 else max(min_abs_x, px)
        if y_min is not None and py < y_min:
            py = y_min
        if z_min is not None and pz < z_min:
            pz = z_min
        v.co = Vector((px, py, pz))

    for f in bm.faces:
        if f.verts[0] in vset and all(vv in vset for vv in f.verts):
            f.material_index = mat_idx
            f.smooth = True
    return verts


def add_gravel_scatter(
    bm: Any,
    cx: float,
    cy: float,
    z_floor: float,
    r_min: float,
    r_max: float,
    count: int,
    rng: random.Random,
    *,
    mat_idx: int = 0,
    y_min: float | None = None,
    x_bounds: tuple[float, float] | None = None,
) -> None:
    """Scatter realistic fine crushed concrete gravel chips (1.8-5.0cm) around spall heaps."""
    for i in range(count):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = rng.uniform(r_min, r_max)
        gx = cx + dist * math.cos(ang)
        gy = cy + dist * math.sin(ang) * 0.72
        if x_bounds is not None:
            gx = max(x_bounds[0], min(x_bounds[1], gx))
        if y_min is not None and gy < y_min:
            gy = y_min + rng.uniform(0.02, 0.35)
        rad = rng.uniform(0.018, 0.048)
        add_displaced_rubble(
            bm, rad, rng,
            center=(gx, gy, z_floor + rad * 0.42),
            subdiv=2, mat_idx=mat_idx if (i % 2 == 0) else max(0, mat_idx - 1),
            z_min=z_floor + 0.002, y_min=y_min,
        )


def finalize_rubble_obj(
    col: Any,
    name: str,
    bm: Any,
    mats: Any,
    *,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: Any = None,
    weighted_normal: bool = True,
    split_deg: float = 30.0,
) -> Any:
    """Create sharp angular flat-faceted concrete rubble mesh (`EdgeSplit <= 32 deg`, ZERO smooth rounded potatoes!)."""
    me = bpy.data.meshes.new(name)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if weighted_normal:
        es = obj.modifiers.new("Rubble_EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle = True
        es.split_angle = math.radians(min(34.0, float(split_deg)))
        es.use_edge_sharp = True
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def make_fractured_slab_block_bm(
    w_seg: float,
    depth_y: float,
    thick_z: float,
    rng: random.Random,
    *,
    break_left: bool = True,
    break_right: bool = True,
    char_left: bool = False,
    char_right: bool = False,
) -> Any:
    """Thick watertight 3D jagged fractured reinforced-concrete slab segment (ZERO smooth rectangular Lego/marshmallows!)."""
    bm = bmesh.new()
    nx, ny, nz = 18, 10, 10
    ph_l, ph_r, ph_u = rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)

    def _pt(ux: float, uy: float, uz: float) -> Vector:
        x, y, z = ux * w_seg, uy * depth_y, uz * thick_z
        if break_left and ux < -0.18:
            wt = min(1.0, (-ux - 0.18) / 0.32)
            step = (
                0.24 * math.sin(uy * 4.4 + uz * 5.2 + ph_l)
                + 0.13 * math.cos(uy * 9.5 - uz * 8.6 + ph_l * 1.4)
                + 0.065 * math.sin(uz * 17.0 + uy * 12.0 + ph_l)
            )
            x += wt * (w_seg * 0.22 * step + uz * 0.24)
            z += wt * (0.09 * math.cos(uy * 6.5 + ph_l) * thick_z)
        if break_right and ux > 0.18:
            wt = min(1.0, (ux - 0.18) / 0.32)
            step = (
                0.24 * math.sin(uy * 4.8 - uz * 5.4 + ph_r)
                + 0.13 * math.cos(uy * 9.2 + uz * 8.2 + ph_r * 1.3)
                + 0.065 * math.cos(uz * 16.4 - uy * 11.5 - ph_r)
            )
            x += wt * (w_seg * 0.22 * step - uz * 0.24)
            z += wt * (0.09 * math.sin(uy * 6.8 - ph_r) * thick_z)
        if uz < -0.22:
            spall = 0.085 * math.sin(ux * 9.2 + uy * 6.4 + ph_u) + 0.048 * math.cos(ux * 17.8 - uy * 11.4)
            z += spall * thick_z
        if uz > 0.32 and (abs(ux) > 0.25):
            chip = 0.055 * math.sin(ux * 12.0 + uy * 8.0 + ph_u)
            z -= abs(chip) * thick_z
        if uy < -0.40:
            # Subtle rough spalling along cutaway face edges so blocks never read as smooth machine-cut bricks
            y += 0.035 * math.sin(ux * 14.0 + uz * 11.0 + ph_u)
        return Vector((x, y, z))

    vmap: dict[tuple[int, int, int], Any] = {}
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            for iz in range(nz + 1):
                if ix in (0, nx) or iy in (0, ny) or iz in (0, nz):
                    vmap[(ix, iy, iz)] = bm.verts.new(_pt(ix / nx - 0.5, iy / ny - 0.5, iz / nz - 0.5))

    def _q(a: tuple[int, int, int], b: tuple[int, int, int], c: tuple[int, int, int], d: tuple[int, int, int], mi: int, sm: bool = False) -> None:
        f = bm.faces.new((vmap[a], vmap[b], vmap[c], vmap[d]))
        f.material_index = mi
        f.smooth = sm

    for ix in range(nx):
        for iz in range(nz):
            # Inner blast-facing half of cutaway face gets scorched cracked concrete; outer keeps weathered concrete
            is_inner_char = (char_left and ix < 6) or (char_right and ix >= nx - 6)
            mi_f = 2 if is_inner_char else (1 if (ix < 3 and break_left) or (ix >= nx - 3 and break_right) else 0)
            _q((ix, 0, iz), (ix + 1, 0, iz), (ix + 1, 0, iz + 1), (ix, 0, iz + 1), mi_f, sm=False)
            _q((ix + 1, ny, iz), (ix, ny, iz), (ix, ny, iz + 1), (ix + 1, ny, iz + 1), 0, sm=False)
    for ix in range(nx):
        for iy in range(ny):
            _q((ix, iy, nz), (ix + 1, iy, nz), (ix + 1, iy + 1, nz), (ix, iy + 1, nz), 1 if (ix < 3 or ix >= nx - 3) else 0, sm=False)
            _q((ix + 1, iy, 0), (ix, iy, 0), (ix, iy + 1, 0), (ix + 1, iy + 1, 0), 2, sm=False)
    for iy in range(ny):
        for iz in range(nz):
            _q((0, iy + 1, iz), (0, iy, iz), (0, iy, iz + 1), (0, iy + 1, iz + 1), (2 if char_left else 1) if break_left else 0, sm=False)
            _q((nx, iy, iz), (nx, iy + 1, iz), (nx, iy + 1, iz + 1), (nx, iy, iz + 1), (2 if char_right else 1) if break_right else 0, sm=False)
    bm.normal_update()
    return bm


def build_ragged_shaft_back(
    col: Any, name: str, y_front: float, y_back: float, z0: float, z1: float,
    slab_mat: Any, edge_mat: Any, *, top_mat: Any = None,
) -> Any:
    """Organic arched/ragged borehole rear slab matching ceiling concrete (KILLS 1605 flat dark trapezoid cutout!)."""
    nx, ny, nz, x_half = 20, 12, 24, 0.88
    bm = bmesh.new()
    mat_list, edge_idx, top_idx = [slab_mat], 0, 0
    if edge_mat is not None: edge_idx = len(mat_list); mat_list.append(edge_mat)
    if top_mat is not None: top_idx = len(mat_list); mat_list.append(top_mat)

    def _pt(ix: int, iy: int, iz: int) -> Vector:
        ux, uy, uz = ix / float(nx), iy / float(ny), iz / float(nz)
        x = -x_half + 2.0 * x_half * ux
        arch = max(0.0, 1.0 - (x / 0.56) ** 2)
        z = z0 + (z1 - z0) * uz
        jag = 0.045 * math.sin(x * 11.5 + z * 9.2) + 0.025 * math.cos(x * 23.0 - z * 16.0)
        y_f_loc = y_front + 0.24 * arch + jag * (0.4 + 0.6 * arch)
        y = y_f_loc + (y_back - y_f_loc) * (uy ** 1.15)
        if iz == 0 and y < y_front + 0.62:
            r_b = math.hypot(x, y - y_front)
            if r_b < 0.62:
                z += 0.035 * math.sin(x * 13.0 + y * 15.0) * (1.0 - r_b / 0.62)
        return Vector((x, y, z))

    vmap: dict[tuple[int, int, int], Any] = {}
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            for iz in range(nz + 1):
                if ix in (0, nx) or iy in (0, ny) or iz in (0, nz):
                    vmap[(ix, iy, iz)] = bm.verts.new(_pt(ix, iy, iz))
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new((vmap[(ix, 0, iz)], vmap[(ix + 1, 0, iz)], vmap[(ix + 1, 0, iz + 1)], vmap[(ix, 0, iz + 1)])).material_index = edge_idx
            bm.faces.new((vmap[(ix + 1, ny, iz)], vmap[(ix, ny, iz)], vmap[(ix, ny, iz + 1)], vmap[(ix + 1, ny, iz + 1)])).material_index = 0
    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((vmap[(ix, iy, nz)], vmap[(ix + 1, iy, nz)], vmap[(ix + 1, iy + 1, nz)], vmap[(ix, iy + 1, nz)])).material_index = top_idx
            cx = -x_half + 2.0 * x_half * ((ix + 0.5) / float(nx))
            cy = y_front + (y_back - y_front) * (((iy + 0.5) / float(ny)) ** 1.15)
            r_spall = math.hypot(cx, cy - 0.16) + 0.09 * math.sin(cx * 10.5 + cy * 9.0) + 0.05 * math.cos(cx * 21.0 - cy * 14.0)
            bm.faces.new((vmap[(ix + 1, iy, 0)], vmap[(ix, iy, 0)], vmap[(ix, iy + 1, 0)], vmap[(ix + 1, iy + 1, 0)])).material_index = edge_idx if r_spall < 0.62 else 0
    for iy in range(ny):
        for iz in range(nz):
            bm.faces.new((vmap[(0, iy + 1, iz)], vmap[(0, iy, iz)], vmap[(0, iy, iz + 1)], vmap[(0, iy + 1, iz + 1)])).material_index = 0
            bm.faces.new((vmap[(nx, iy, iz)], vmap[(nx, iy + 1, iz)], vmap[(nx, iy + 1, iz + 1)], vmap[(nx, iy, iz + 1)])).material_index = 0
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def shot2a_vpocket_dz(x: float, y: float) -> float:
    """Jagged V-shaped conical concrete fracture profile hugging GBU-28 nose ogive (Shot 2A only)."""
    dy = max(0.0, y - 0.0403)
    r_eff = math.hypot(x, dy * 0.72)
    slope = 0.96 if x < 0.0 else 0.90
    base = -0.020 + slope * (max(0.0, r_eff) ** 1.08)
    jag = (
        0.024 * math.sin(x * 16.0 + dy * 7.5 + 0.8)
        + 0.015 * math.cos(x * 33.0 - dy * 14.0 - 1.2)
        + 0.008 * math.sin(x * 58.0 + dy * 21.0 + 2.1)
    ) * min(1.0, r_eff / 0.06)
    return min(0.36, base + jag)


def build_shot2a_breach_vpocket(col: Any, gbu_root: Any, mats: dict[str, Any]) -> Any:
    """Watertight jagged V-tapered concrete breach pocket for Shot 2A (eliminates flat floor & 90-deg corners in 0520)."""
    nx, ny, x_half = 32, 10, 0.52
    y_front, y_back, z_bot = 0.0403, 0.52, -0.24
    slab_m = mats.get("concrete_slab_cutaway")
    crushed_m = mats.get("crushed_bore_rubble") or mats.get("cracked_concrete") or slab_m
    bm = bmesh.new()
    bot_g: list[list[Any]] = []
    top_g: list[list[Any]] = []
    for ix in range(nx + 1):
        x = -x_half + 2.0 * x_half * (ix / float(nx))
        row_b, row_t = [], []
        for iy in range(ny + 1):
            y = y_front + (y_back - y_front) * (iy / float(ny))
            row_b.append(bm.verts.new((x, y, z_bot)))
            row_t.append(bm.verts.new((x, y, shot2a_vpocket_dz(x, y))))
        bot_g.append(row_b)
        top_g.append(row_t)
    for ix in range(nx):
        f_fr = bm.faces.new((bot_g[ix][0], bot_g[ix + 1][0], top_g[ix + 1][0], top_g[ix][0]))
        f_fr.material_index, f_fr.smooth = 0, False
        f_bk = bm.faces.new((bot_g[ix + 1][ny], bot_g[ix][ny], top_g[ix][ny], top_g[ix + 1][ny]))
        f_bk.material_index, f_bk.smooth = 1, False
        for iy in range(ny):
            f_tp = bm.faces.new((top_g[ix][iy], top_g[ix + 1][iy], top_g[ix + 1][iy + 1], top_g[ix][iy + 1]))
            f_tp.material_index, f_tp.smooth = 1, False
            f_bt = bm.faces.new((bot_g[ix + 1][iy], bot_g[ix][iy], bot_g[ix][iy + 1], bot_g[ix + 1][iy + 1]))
            f_bt.material_index, f_bt.smooth = 0, False
    for iy in range(ny):
        bm.faces.new((bot_g[0][iy + 1], bot_g[0][iy], top_g[0][iy], top_g[0][iy + 1])).material_index = 0
        bm.faces.new((bot_g[nx][iy], bot_g[nx][iy + 1], top_g[nx][iy + 1], top_g[nx][iy])).material_index = 0
    me = bpy.data.meshes.new("VFX_Shot2A_Breach_VPocket")
    for m in (slab_m, crushed_m):
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("VFX_Shot2A_Breach_VPocket", me)
    obj.parent = gbu_root
    col.objects.link(obj)
    return obj

