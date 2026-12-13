"""hero_jet_vfx_meshes.py — Sculpted Afterburner Plume, Mach-Diamond Pods, JBD Fire Wash & Jagged Shear Cap Meshes (Ep #16, <= 125 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

import catapult_contract as C


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_open_plume(col: Any, name: str, length: float, r_base: float, r_tip: float, pwr: float, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """Smooth high-res tapered open-ended supersonic flame lathe along `-X` (feathered via `abs(dot(N,I))^2.1`)."""
    bm, n_ax, n_rad, rings = bmesh.new(), 24, 36, []
    for i in range(n_ax + 1):
        u = i / float(n_ax)
        rad = C.lerp(r_base, r_tip, u ** pwr)
        rings.append([bm.verts.new((-u * length, rad * math.cos(2.0 * math.pi * j / n_rad), rad * math.sin(2.0 * math.pi * j / n_rad))) for j in range(n_rad)])
    for i in range(n_ax):
        for j in range(n_rad):
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % n_rad], rings[i][(j + 1) % n_rad]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def make_mach_diamond_pods(col: Any, name: str, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """5 soft overlapping biconic 3D Mach shock-diamond focal pods aligned along `-X` (crisp full-length roar at 0680, 1620 & 1955)."""
    bm, n_rad, n_ax = bmesh.new(), 28, 14
    for cx, length, rad in ((-0.44, 0.66, 0.182), (-1.08, 0.62, 0.158), (-1.74, 0.56, 0.132), (-2.38, 0.48, 0.104), (-3.00, 0.40, 0.076)):
        rings = []
        for k in range(n_ax + 1):
            u = k / float(n_ax)
            x = cx + (0.5 - u) * length
            rr = max(0.005, rad * (max(0.0, math.sin(math.pi * u)) ** 0.72))
            rings.append([bm.verts.new((x, rr * math.cos(2.0 * math.pi * j / n_rad), rr * math.sin(2.0 * math.pi * j / n_rad))) for j in range(n_rad)])
        for k in range(n_ax):
            for j in range(n_rad):
                jn = (j + 1) % n_rad
                bm.faces.new((rings[k][j], rings[k + 1][j], rings[k + 1][jn], rings[k][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def make_jbd_wash_layer(col: Any, name: str, mat: Any, parent: Any, *, z_off: float, y_scale: float, curl: float, x_end: float = -4.55, seed: float = 1.0) -> Any:
    """Organically billowing 3D curved flame-to-heat-wash shell hugging the JBD crease and dispersing softly above the lip."""
    bm, nu, nv = bmesh.new(), 24, 24
    uv_l = bm.loops.layers.uv.new("UVMap")
    grid: list[list[Any]] = []
    for i in range(nu + 1):
        u = i / float(nu)
        x = C.lerp(-0.28, x_end, u)
        half_y = C.lerp(1.20, 3.15, u ** 0.72) * y_scale
        z_base = z_off + curl * (u ** 1.48)
        row = []
        for j in range(nv + 1):
            v = j / float(nv)
            y = C.lerp(-half_y, half_y, v)
            arch = 0.28 * math.sin(math.pi * v) * (0.35 + 0.65 * u)
            billow = (0.14 * math.sin(u * 7.5 + v * 5.2 + seed) + 0.08 * math.cos(u * 13.0 - v * 8.0 + seed * 1.7)) * (0.25 + 0.75 * u)
            row.append(bm.verts.new((x, y, z_base + arch + billow)))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            for lp, (uu, vv) in zip(f.loops, ((i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv))):
                lp[uv_l].uv = (uu, vv)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    return _link(col, obj, parent)


def make_curling_bow_steam(
    col: Any, name: str, length: float, r_mid: float, lift_z: float, drift_y: float,
    mat: Any, parent: Any, loc: tuple[float, float, float], *, seed: float = 1.0,
) -> Any:
    """Soft undulating curling carrier deck steam billow drifting gently over the bow lip (ZERO triangular wedge or flat plane!)."""
    bm, nu, nr = bmesh.new(), 22, 24
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings: list[list[Any]] = []
    for i in range(nu + 1):
        u = i / float(nu)
        # Smooth organic S-curl drifting gently along +X, rising smoothly in +Z & fanning in Y
        cx = u * length
        cy = drift_y * (u ** 1.15) + 0.24 * math.sin(u * 5.4 + seed)
        cz = lift_z * (max(0.0, math.sin(0.65 * math.pi * u)) ** 0.90) + 0.14 * math.cos(u * 6.8 + seed * 1.3)
        env_r = max(0.06, r_mid * (max(0.02, math.sin(math.pi * (0.08 + 0.84 * u))) ** 0.65))
        ring = []
        for j in range(nr):
            th = 2.0 * math.pi * j / nr
            rip = 1.0 + 0.18 * math.sin(u * 8.0 + th * 2.0 + seed) + 0.10 * math.cos(u * 13.0 - th * 3.0 + seed * 1.6)
            ring.append(bm.verts.new((cx + 0.10 * env_r * math.cos(th), cy + env_r * 1.18 * rip * math.cos(th), cz + env_r * 0.82 * rip * math.sin(th))))
        rings.append(ring)
    for i in range(nu):
        u0, u1 = i / float(nu), (i + 1) / float(nu)
        for j in range(nr):
            jn, v0, v1 = (j + 1) % nr, j / float(nr), (j + 1) / float(nr)
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv_pt in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv_pt
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def make_cavitation_collar(
    col: Any, name: str, r_major: float, r_minor: float, mat: Any, parent: Any,
    loc: tuple[float, float, float], *, seed: float = 1.0,
) -> Any:
    """Turbulent annular white-cyan cavitation foam ring hugging the water-brake spear cone (never blocks piston barrel!)."""
    bm, n_maj, n_min = bmesh.new(), 28, 16
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings: list[list[Any]] = []
    for i in range(n_maj):
        th = 2.0 * math.pi * i / n_maj
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            rip = 1.0 + 0.24 * math.sin(th * 5.0 + ph * 2.0 + seed) + 0.14 * math.cos(th * 9.0 - ph * 3.0 + seed * 1.5)
            rm = r_minor * rip
            rr = r_major + rm * math.cos(ph)
            ring.append(bm.verts.new((rm * 1.45 * math.sin(ph), rr * ct, rr * st)))
        rings.append(ring)
    for i in range(n_maj):
        inext = (i + 1) % n_maj
        u0, u1 = 0.18 + 0.64 * (i / float(n_maj)), 0.18 + 0.64 * ((i + 1) / float(n_maj))
        for j in range(n_min):
            jn, v0, v1 = (j + 1) % n_min, j / float(n_min), (j + 1) / float(n_min)
            f = bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jn], rings[i][jn]))
            for lp, uv_pt in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv_pt
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, False
    return _link(col, obj, parent)


def make_jagged_shear_cap(col: Any, name: str, x_pos: float, direction: float, rad: float, mat_outer: Any, mat_rim: Any, parent: Any) -> Any:
    """Crisp jagged metallic fracture face (dark steel casing + molten amber-gold fracture rim ONLY)."""
    bm, segs = bmesh.new(), 18
    r_base, r_jag = [], []
    for j in range(segs):
        th = 2.0 * math.pi * j / segs
        jag = 0.018 + 0.022 * abs(math.sin(th * 3.0 + direction * 1.1)) + 0.012 * math.cos(th * 5.0 - 0.7)
        rj = rad * (0.86 + 0.14 * math.sin(th * 4.0))
        r_base.append(bm.verts.new((x_pos, rad * math.cos(th), rad * math.sin(th))))
        r_jag.append(bm.verts.new((x_pos + direction * jag, rj * math.cos(th), rj * math.sin(th))))
    ctr = bm.verts.new((x_pos + direction * 0.012, 0.0, 0.0))
    for j in range(segs):
        jn = (j + 1) % segs
        q = (r_base[j], r_jag[j], r_jag[jn], r_base[jn]) if direction > 0 else (r_base[jn], r_jag[jn], r_jag[j], r_base[j])
        bm.faces.new(q).material_index = 0
        tri = (r_jag[j], r_jag[jn], ctr) if direction > 0 else (r_jag[jn], r_jag[j], ctr)
        bm.faces.new(tri).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat_outer)
    me.materials.append(mat_rim)
    bm.to_mesh(me); bm.free()
    return _link(col, bpy.data.objects.new(name, me), parent)
