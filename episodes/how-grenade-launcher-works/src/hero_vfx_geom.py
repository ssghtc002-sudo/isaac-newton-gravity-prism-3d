"""hero_vfx_geom.py — Pure BMesh Procedural VFX Geometry Builders for Ep #19 (<= 160 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector, noise as mnoise  # type: ignore[import-not-found]

import grenade_contract as C


def displaced_blob_bm(radius: float, subdiv: int = 4, amp: float = 0.24, seed: int = 7, scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    ph, (sx, sy, sz) = float(seed) * 1.37, scale_xyz
    for v in bm.verts:
        p = v.co
        d = 1.0 + amp * (math.sin(p.x * 16.0 + ph) * math.cos(p.y * 14.0 - ph) * math.sin(p.z * 17.0 + ph * 0.5) + 0.5 * math.cos((p.x + p.y) * 28.0 + ph * 1.4) * math.sin((p.z - p.x) * 24.0))
        v.co = Vector((p.x * d * sx, p.y * d * sy, p.z * d * sz))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def displaced_torus_x_bm(r_maj: float, r_min: float, seg_u: int = 32, seg_v: int = 14, amp: float = 0.20, seed: int = 19, x_stretch: float = 1.0) -> Any:
    bm, ph, rings = bmesh.new(), float(seed) * 1.13, []
    for i in range(seg_u):
        a = 2.0 * math.pi * i / seg_u
        ring = []
        for j in range(seg_v):
            b = 2.0 * math.pi * j / seg_v
            w = 1.0 + amp * (math.sin(3.0 * a + ph) * math.cos(2.0 * b - ph) + 0.5 * math.sin(5.0 * a - 3.0 * b))
            rr = r_maj + r_min * w * math.cos(b)
            ring.append(bm.verts.new((r_min * w * x_stretch * math.sin(b), rr * math.cos(a), rr * math.sin(a))))
        rings.append(ring)
    for i in range(seg_u):
        ni = (i + 1) % seg_u
        for j in range(seg_v):
            nj = (j + 1) % seg_v
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def cumulus_blob_bm(radius: float, subdiv: int = 5, amp: float = 0.54, seed: int = 41, scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0), jagged: bool = True) -> Any:
    """Multi-octave domain-warped turbulent fireball/smoke lobe (`subdiv=5`, violent jagged cauliflower tongues)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    off = Vector((seed * 1.73, seed * 2.41, seed * 0.89))
    sx, sy, sz = scale_xyz
    for v in bm.verts:
        u = v.co.normalized()
        warp = mnoise.turbulence_vector(u * (1.75 if jagged else 1.35) + off, 3, False) * (0.62 if jagged else 0.36)
        p = u * (2.15 if jagged else 1.65) + off + warp
        n1 = mnoise.noise(p)
        n2 = mnoise.noise(p * 2.18 + Vector((4.1, -2.7, 3.3)))
        n3 = mnoise.noise(p * 4.45 + Vector((-3.2, 5.4, -1.9)))
        n4 = mnoise.noise(p * 8.60 + Vector((2.6, 1.8, -6.1))) if jagged else 0.0
        billow = (1.0 - abs(n1)) * 0.50 + (1.0 - abs(n2)) * 0.28 + n3 * 0.14 + n4 * 0.08
        tongue = max(0.0, n1 + 0.35 * n2) ** 1.35 * (0.58 if jagged else 0.22)
        d = max(0.46, 0.78 + amp * (0.72 * billow + 0.55 * n2 + 0.26 * n3 + 0.14 * n4 + tongue))
        v.co = Vector((v.co.x * d * sx, v.co.y * d * sy, v.co.z * d * sz))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def dust_skirt_bm(seg_u: int = 56) -> Any:
    """Wide low-slung billowing ground-hugging radial dust skirt (`r=0.42..1.24m, z=0.01..0.34m`, rolled toroidal lip)."""
    bm, rings = bmesh.new(), []
    prof = ((0.42, 0.02), (0.56, 0.14), (0.72, 0.28), (0.90, 0.34), (1.06, 0.30), (1.18, 0.18), (1.24, 0.04))
    for i in range(seg_u):
        a = 2.0 * math.pi * i / seg_u
        ca, sa = math.cos(a), math.sin(a)
        wav = 1.0 + 0.13 * math.sin(5.0 * a + 0.6) + 0.08 * math.cos(9.0 * a - 1.1) + 0.05 * math.sin(13.0 * a + 2.0)
        z_mod = 0.86 + 0.24 * abs(math.sin(3.5 * a + 0.8)) + 0.12 * math.cos(8.0 * a - 0.5)
        rings.append([bm.verts.new((r * wav * ca, r * wav * sa, z * z_mod * (0.92 + 0.14 * math.sin(6.0 * a + j)))) for j, (r, z) in enumerate(prof)])
    for i in range(seg_u):
        ni = (i + 1) % seg_u
        for j in range(len(prof) - 1):
            bm.faces.new((rings[i][j], rings[ni][j], rings[ni][j + 1], rings[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def vent_arrow_bm() -> Any:
    """Compact 3D gas-bleed flow arrow along +Z (`10.8mm` total length: shaft 7.2mm + cone tip 3.6mm)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.00046, radius2=0.00052, depth=0.0072, matrix=Matrix.Translation((0.0, 0.0, 0.0036)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.00135, radius2=0.00006, depth=0.0036, matrix=Matrix.Translation((0.0, 0.0, 0.0090)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def spin_ribbon_arrow_bm() -> Any:
    """116deg curved rotational ribbon arrow tilted 18deg 3/4 around base ring (`min_y>0, max_x<-0.014`)."""
    bm, xc, rad, hx, hr, rings = bmesh.new(), -0.0305, 0.0245, 0.0018, 0.00062, []
    tilt = Matrix.Translation((xc, 0.0, 0.0)) @ Matrix.Rotation(math.radians(18.0), 4, "Y") @ Matrix.Translation((-xc, 0.0, 0.0))
    for i in range(25):
        u = i / 24.0
        a = math.radians(C.lerp(58.0, -58.0, u))
        ca, sa = math.cos(a), math.sin(a)
        tap = 0.56 + 0.44 * math.sin(math.pi * min(1.0, u * 1.15))
        r0, r1 = rad - hr, rad + hr
        rings.append([bm.verts.new(tilt @ Vector((xc + sx * hx * tap, r * ca, r * sa))) for sx, r in ((-1, r0), (1, r0), (1, r1), (-1, r1))])
    for i in range(len(rings) - 1):
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][nk], rings[i][nk]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    a_b, a_t = math.radians(-57.0), math.radians(-71.5)
    cb, sb, ct, st = math.cos(a_b), math.sin(a_b), math.cos(a_t), math.sin(a_t)
    hw, ht = 0.0036, 0.00082
    base_v = [bm.verts.new(tilt @ Vector((xc + sx * hw, (rad + sr * ht) * cb, (rad + sr * ht) * sb))) for sx, sr in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tip_v = bm.verts.new(tilt @ Vector((xc, rad * ct, rad * st)))
    bm.faces.new(base_v[::-1])
    for k in range(4):
        bm.faces.new((base_v[k], base_v[(k + 1) % 4], tip_v))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def molten_sparks_bm(count: int = 64, seed: int = 409) -> Any:
    """Varied molten spark streaks (`3x` length/thickness variance + gravity arc droop, ZERO porcupine needles)."""
    rng, bm = random.Random(seed), bmesh.new()
    for _ in range(count):
        az = rng.uniform(-math.pi, math.pi)
        el = rng.uniform(0.06, 1.32)
        r0 = rng.uniform(1.02, 2.85)
        pos_dir = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el) * 0.72, math.sin(el))).normalized()
        # Apply natural gravity arc droop & slight angular turbulence so streaks do not radiate as rigid needles
        droop = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.10, 0.10), -0.32 * (r0 / 2.4)))
        streak_dir = (pos_dir + droop).normalized()
        ln = rng.uniform(0.08, 0.34)
        th = rng.uniform(0.0036, 0.0122)
        m = Matrix.Translation(pos_dir * r0) @ streak_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        v_lo, v_hi = bm.verts.new(m @ Vector((0.0, 0.0, -0.62 * ln))), bm.verts.new(m @ Vector((0.0, 0.0, 0.38 * ln)))
        mid = [bm.verts.new(m @ Vector((th * math.cos(k * math.pi * 0.5), th * math.sin(k * math.pi * 0.5), 0.08 * ln))) for k in range(4)]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((v_lo, mid[nk], mid[k])); bm.faces.new((v_hi, mid[k], mid[nk]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def mud_clod_bm(sx: float, sy: float, sz: float, seed: int = 900) -> Any:
    """Irregular faceted muddy soil/rock clod (subdiv=2 displaced icosphere, ZERO rectangular post-it wafers)."""
    rng, bm = random.Random(seed), bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    off = Vector((seed * 1.17, seed * 0.73, seed * 1.91))
    for v in bm.verts:
        u = v.co.normalized()
        lump = 0.68 + 0.54 * abs(mnoise.noise(u * 2.2 + off)) + rng.uniform(-0.14, 0.18)
        v.co = Vector((v.co.x * sx * lump, v.co.y * sy * lump, v.co.z * sz * lump))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def wood_splinters_bm(count: int = 34, seed: int = 505) -> Any:
    """16 sharp irregular jagged triangular plywood splinters + 18 crisp wood chips bursting off 60mm crater."""
    rng, bm = random.Random(seed), bmesh.new()
    for i in range(count):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.025, 0.22) if i < 16 else rng.uniform(0.03, 0.28)
        p = Vector((-rng.uniform(0.02, 0.34), rad * math.cos(ang), rad * math.sin(ang)))
        rot_m = Euler((rng.uniform(-1.6, 1.6), rng.uniform(-1.3, 1.3), rng.uniform(-1.6, 1.6)), "XYZ").to_matrix().to_4x4()
        m = Matrix.Translation(p) @ rot_m
        if i < 16:
            ln, wd, th = rng.uniform(0.030, 0.070), rng.uniform(0.0055, 0.0135), rng.uniform(0.0018, 0.0038)
            # Jagged triangular-wedge wood splinter (snapped base -> razor splinter tip)
            b0 = bm.verts.new(m @ Vector((0.0, -0.5 * wd, -0.5 * th)))
            b1 = bm.verts.new(m @ Vector((0.0,  0.5 * wd, -0.4 * th)))
            b2 = bm.verts.new(m @ Vector((0.0,  0.1 * wd,  0.55 * th)))
            m0 = bm.verts.new(m @ Vector((0.52 * ln, -0.28 * wd, -0.25 * th)))
            m1 = bm.verts.new(m @ Vector((0.48 * ln,  0.26 * wd,  0.30 * th)))
            tip = bm.verts.new(m @ Vector((ln, rng.uniform(-0.18, 0.18) * wd, rng.uniform(-0.15, 0.15) * th)))
            bm.faces.new((b0, b2, b1))
            bm.faces.new((b0, b1, m1, m0)); bm.faces.new((b1, b2, m1)); bm.faces.new((b2, b0, m0))
            bm.faces.new((m0, m1, tip)); bm.faces.new((b2, m0, tip)); bm.faces.new((b2, tip, m1))
        else:
            dim = (rng.uniform(0.008, 0.019), rng.uniform(0.0035, 0.008), rng.uniform(0.0014, 0.0032))
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((*dim, 1.0)))
            for v in res["verts"]:
                v.co += Vector((rng.uniform(-0.32, 0.32) * dim[0], rng.uniform(-0.36, 0.36) * dim[1], rng.uniform(-0.36, 0.36) * dim[2]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm
