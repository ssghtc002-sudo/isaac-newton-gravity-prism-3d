"""hero_molotov_wick.py — Deep Submerged Crumpled Terry Rag, Cohesive Teardrop Flame, Soot Curl & O=O Mesh (<= 200 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import molotov_contract as C


def finish_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any = None, smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    for f in bm.faces:
        f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_folded_cloth_strip(bm: Any, rings: int, segs: int, z0: float, z1: float, curved_tumble: bool = False) -> None:
    """Tightly-stuffed crumpled rag plug filling 100% of neck bore, knotted collar above lip, frayed submerged tail."""
    grid = []
    for ri in range(rings):
        u = ri / (rings - 1)
        z = z0 + u * (z1 - z0)
        z_b = C.BOTTLE_H_M + z
        submerged = (z < -0.078) and (not curved_tumble)
        in_neck = (-0.078 <= z <= 0.003) and (not curved_tumble)
        if submerged:
            t_sub = C.clamp((z - z0) / max(1e-5, -0.078 - z0), 0.0, 1.0)
            tip_taper = C.smoothstep(0.0, 0.24, t_sub)
            rx = C.lerp(0.0046, 0.0152, tip_taper) * (1.0 - 0.34 * C.smoothstep(0.76, 1.0, t_sub))
            ry = C.lerp(0.0026, 0.0062, tip_taper) * (1.0 - 0.14 * C.smoothstep(0.80, 1.0, t_sub))
            cx = 0.0078 * math.sin(t_sub * math.pi * 1.15) * (1.0 - C.smoothstep(0.74, 1.0, t_sub))
            cy = 0.0048 * math.sin(t_sub * math.pi * 1.6 + 0.5) * (1.0 - C.smoothstep(0.74, 1.0, t_sub))
            tw, pleat = t_sub * 3.0 * math.pi, 0.30
        elif in_neck:
            t_nk = C.clamp((z + 0.078) / 0.081, 0.0, 1.0)
            r_in = C.bottle_inner_radius(z_b)
            # Fill 95% of bottleneck bore snugly (strictly <= r_in - 0.40mm: ZERO empty side gaps, ZERO BVH overlap!)
            r_snug = max(0.0068, r_in - 0.00055)
            rx, ry, cx, cy, tw, pleat = r_snug, r_snug * 0.96, 0.0, 0.0, 3.0 * math.pi + t_nk * 2.2 * math.pi, 0.09
        elif curved_tumble:
            rx = 0.0165 * (1.0 - 0.28 * abs(u - 0.45))
            ry = 0.0056 * (1.0 - 0.20 * u)
            cx = 0.030 * math.sin(u * math.pi * 1.45) - 0.016 * (u ** 1.8)
            cy = 0.012 * math.sin(u * math.pi * 2.1 + 0.4)
            tw, pleat = u * 1.9 * math.pi, 0.32
        else:
            t_out = C.clamp((z - 0.003) / max(1e-5, z1 - 0.003), 0.0, 1.0)
            # Thick bunched cloth plug swelling right above bottle lip, then rising into frayed folded burning tip
            bunch = math.sin(math.pi * C.clamp(t_out * 2.6, 0.0, 1.0)) * 0.0078
            taper_top = 1.0 - 0.46 * C.smoothstep(0.66, 1.0, t_out)
            rx = (C.lerp(0.0086, 0.0175, C.smoothstep(0.0, 0.22, t_out)) + bunch) * taper_top
            ry = (C.lerp(0.0082, 0.0115, C.smoothstep(0.0, 0.24, t_out)) + 0.78 * bunch) * taper_top
            cx = 0.009 * (t_out ** 1.35) + 0.0040 * math.sin(t_out * 6.4)
            cy = -0.0045 * math.sin(t_out * 4.8 + 0.4)
            tw, pleat = 5.2 * math.pi + t_out * 1.85 * math.pi, 0.36
        ring_v = []
        ct, st = math.cos(tw * 0.32), math.sin(tw * 0.32)
        for si in range(segs):
            a = 2.0 * math.pi * si / segs
            fold = (1.0 + pleat * math.sin(2.0 * a + tw) + 0.14 * math.cos(4.0 * a - tw * 0.6)
                    + 0.08 * math.sin(7.0 * a + u * 8.0))
            fray_z = (0.0068 * math.sin(7.0 * a + 1.1) + 0.0038 * math.cos(11.0 * a - 0.5)) if (ri == rings - 1) else 0.0
            if submerged and ri == 0:
                fray_z = -0.0040 * math.sin(5.0 * a + 0.6)
            lx_p, ly_p = rx * fold * math.cos(a), ry * fold * math.sin(a)
            px, py = cx + lx_p * ct - ly_p * st, cy + lx_p * st + ly_p * ct
            if in_neck:
                r_xy, r_lim = math.hypot(px, py), max(0.0065, C.bottle_inner_radius(z_b) - 0.00040)
                if r_xy > r_lim:
                    px, py = px * (r_lim / r_xy), py * (r_lim / r_xy)
            elif submerged:
                r_xy, r_lim = math.hypot(px, py), max(0.0065, C.bottle_inner_radius(z_b) - 0.0032)
                if r_xy > r_lim:
                    px, py = px * (r_lim / r_xy), py * (r_lim / r_xy)
            ring_v.append(bm.verts.new((px, py, z + fray_z)))
        grid.append(ring_v)
    for ri in range(rings - 1):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    bm.faces.new(grid[0][::-1])
    bm.faces.new(grid[-1])


def _add_knotted_plug_collar(bm: Any) -> None:
    """Crumpled knotted cloth wrap cinched tightly right above the bottle mouth (`z = +0.005..+0.028`, zero glass touch)."""
    segs_u, segs_v = 26, 12
    grid = []
    for ui in range(segs_u):
        a = 2.0 * math.pi * ui / segs_u
        r_maj = 0.0112 + 0.0022 * math.sin(2.0 * a + 0.4) + 0.0012 * math.cos(5.0 * a)
        z_maj = 0.0145 + 0.0035 * math.sin(a + 0.7) + 0.0018 * math.cos(3.0 * a)
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for vi in range(segs_v):
            b = 2.0 * math.pi * vi / segs_v
            r_t = (0.0052 + 0.0014 * math.sin(3.0 * a + 2.0 * b)) * (0.88 + 0.22 * math.cos(b))
            rr = r_maj + r_t * math.cos(b)
            zz = max(0.0042, z_maj + r_t * 1.15 * math.sin(b))
            row.append(bm.verts.new((rr * ca, rr * sa, zz)))
        grid.append(row)
    for ui in range(segs_u):
        un = (ui + 1) % segs_u
        for vi in range(segs_v):
            vn = (vi + 1) % segs_v
            bm.faces.new((grid[ui][vi], grid[un][vi], grid[un][vn], grid[ui][vn]))


def build_cotton_wick_mesh(col: Any, name: str, mat: Any, parent: Any = None, curved_tumble: bool = False) -> Any:
    """Tightly-stuffed crumpled & knotted terry-cloth rag plug (deep frayed submerged tail, zero neck side gaps)."""
    bm = bmesh.new()
    if curved_tumble:
        _add_folded_cloth_strip(bm, 34, 24, -0.072, 0.096, curved_tumble=True)
    else:
        _add_folded_cloth_strip(bm, 62, 28, -0.245, 0.096, curved_tumble=False)
        _add_knotted_plug_collar(bm)
    return finish_bm(col, name, bm, mat, parent, smooth=True)


def build_wick_flame_mesh(col: Any, name: str, mat: Any, parent: Any = None) -> Any:
    """3-shell layered noise-displaced volumetric flame sheath (blue base, amber core, wispy curling orange-red tips)."""
    bm, rings, segs = bmesh.new(), 44, 32
    layers = (
        (0.000,  0.000, -0.016, 0.052, 0.0128, 0.0040, 0.14, 0.3),  # Inner blue-cyan laminar base core
        (0.001, -0.001, -0.014, 0.094, 0.0222, 0.0105, 0.24, 1.7),  # Mid incandescent molten-amber turbulent body
        (0.002,  0.001, -0.010, 0.136, 0.0322, 0.0175, 0.34, 3.1),  # Outer wispy curling orange-red volumetric halo
    )
    for ox, oy, z0, h, rmax, sway, rip, seed in layers:
        grid = []
        for ri in range(rings):
            u = ri / (rings - 1)
            r = rmax * max(0.0004, math.sin(math.pi * (u ** 0.64)) * ((1.0 - u) ** 0.50))
            sx = ox + sway * (u ** 1.55) * math.sin(u * 4.8 + seed) + 0.006 * (u ** 2.0) * math.cos(seed)
            sy = oy + 0.55 * sway * (u ** 1.45) * math.cos(u * 4.1 - seed)
            ring_v = []
            for si in range(segs):
                a = 2.0 * math.pi * si / segs
                turb = 1.0 + rip * (
                    0.46 * math.sin(2.0 * a + u * 5.8 + seed)
                    + 0.30 * math.cos(3.0 * a - u * 7.4 + seed * 0.7)
                    + 0.24 * math.sin(5.0 * a + u * 11.2 - seed * 1.1)
                ) * math.sin(math.pi * C.clamp(u, 0.04, 0.96))
                ring_v.append(bm.verts.new((sx + r * turb * math.cos(a), sy + r * turb * 0.92 * math.sin(a), z0 + u * h)))
            grid.append(ring_v)
        for ri in range(rings - 1):
            for si in range(segs):
                sn = (si + 1) % segs
                bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    return finish_bm(col, name, bm, mat, parent, smooth=True)


def build_wick_soot_curl(col: Any, name: str, mat: Any, parent: Any) -> Any:
    """Delicate rising dark soot curl curling upward above the wick flame tip."""
    bm, rings, segs = bmesh.new(), 20, 14
    grid = []
    for ri in range(rings):
        u = ri / (rings - 1)
        r = (0.006 + 0.018 * (u ** 0.8)) * math.sin(math.pi * C.clamp(u * 0.92 + 0.06, 0.04, 0.96))
        sx = 0.018 * (u ** 1.3) * math.sin(u * 5.2 + 0.4) + 0.008 * u
        sy = 0.010 * (u ** 1.2) * math.cos(u * 4.4)
        grid.append([bm.verts.new((sx + r * math.cos(2.0 * math.pi * si / segs),
                                   sy + r * math.sin(2.0 * math.pi * si / segs), 0.105 + u * 0.145)) for si in range(segs)])
    for ri in range(rings - 1):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    return finish_bm(col, name, bm, mat, parent, smooth=True)


def build_o2_diatomic_mesh(mat: Any) -> Any:
    """Shared smooth 3D diatomic O=O dumbbell mesh (two glossy 3D sapphire spheres + parallel double bond)."""
    mesh = bpy.data.meshes.new("Mesh_O2_Diatomic")
    mesh.materials.append(mat)
    bm = bmesh.new()
    for sx in (-0.0026, 0.0026):
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.0030, matrix=Matrix.Translation((sx, 0.0, 0.0)))
    for bz in (-0.00085, 0.00085):
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.00052, radius2=0.00052, depth=0.0046,
            matrix=Matrix.Translation((0.0, 0.0, bz)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"),
        )
    for fc in bm.faces: fc.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    return mesh
