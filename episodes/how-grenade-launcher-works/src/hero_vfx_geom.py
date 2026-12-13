"""hero_vfx_geom.py — Pure BMesh Procedural VFX Geometry Builders for Ep #19 (<= 260 lines)."""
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


def cumulus_blob_bm(radius: float, subdiv: int = 4, amp: float = 0.32, seed: int = 41, scale_xyz: tuple[float, float, float] = (1.0, 1.0, 1.0), jagged: bool = False, flame_stretch: float = 0.0) -> Any:
    """Smooth billowing multi-octave cumulus fireball/smoke shell; optional asymmetric upward flame_stretch."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    off = Vector((seed * 1.73, seed * 2.41, seed * 0.89))
    sx, sy, sz = scale_xyz
    for v in bm.verts:
        u = v.co.normalized()
        warp = mnoise.turbulence_vector(u * 1.25 + off, 2, False) * (0.34 if jagged else 0.26)
        p = u * 1.55 + off + warp
        n1 = mnoise.noise(p)
        n2 = mnoise.noise(p * 2.10 + Vector((4.1, -2.7, 3.3)))
        n3 = mnoise.noise(p * 3.80 + Vector((-3.2, 5.4, -1.9)))
        billow = (1.0 - abs(n1)) * 0.55 + (1.0 - abs(n2)) * 0.30 + n3 * 0.15
        d = max(0.62, 0.82 + amp * (0.72 * billow + 0.32 * n2 + 0.14 * n3))
        zx, xy_flare = 1.0, 1.0
        if flame_stretch > 0.0:
            # Break spherical outline: jagged upward flame tongues + flared crater-hugging base
            up = max(0.0, u.z)
            lick = 0.40 + 0.85 * abs(n2) + 0.45 * max(0.0, n1) + 0.35 * max(0.0, n3)
            zx = 1.0 + flame_stretch * pow(up, 1.25) * lick
            xy_flare = 1.0 + 0.22 * flame_stretch * max(0.0, -u.z) * (0.7 + 0.5 * abs(n1))
            d *= 1.0 + 0.24 * flame_stretch * (abs(n2) - 0.35)
        v.co = Vector((v.co.x * d * sx * xy_flare, v.co.y * d * sy * xy_flare, v.co.z * d * sz * zx))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def vent_plume_bm(length: float = 0.0195, seed: int = 31) -> Any:
    """Organic flaring turbulent supersonic propellant gas plume along +Z (ZERO stiff white daisy cone)."""
    bm = bmesh.new()
    n_ring, n_ax = 20, 12
    ph = float(seed) * 1.41
    rings = []
    for iz in range(n_ax + 1):
        u = iz / float(n_ax)
        # Tight supersonic throat -> turbulent flaring expansion billowing into low-pressure chamber
        r_base = C.lerp(0.00052, 0.0034, pow(max(0.0, u), 0.88))
        # Subtle organic drift bend downstream
        drift_x = 0.0012 * u * u * math.sin(ph)
        drift_y = 0.0010 * u * u * math.cos(ph * 1.3)
        ring = []
        for k in range(n_ring):
            a = 2.0 * math.pi * k / n_ring
            turb = 1.0 + 0.26 * u * (math.sin(3.0 * a + u * 7.0 + ph) * 0.6 + math.cos(5.0 * a - u * 10.0 + ph) * 0.4)
            r = r_base * turb
            ring.append(bm.verts.new((drift_x + r * math.cos(a), drift_y + r * math.sin(a), u * length)))
        rings.append(ring)
    for iz in range(n_ax):
        for k in range(n_ring):
            nk = (k + 1) % n_ring
            bm.faces.new((rings[iz][k], rings[iz + 1][k], rings[iz + 1][nk], rings[iz][nk]))
    # Soft rounded downstream cap so normals feather cleanly to 0
    cap = bm.verts.new((0.0012 * math.sin(ph), 0.0010 * math.cos(ph * 1.3), length * 1.06))
    for k in range(n_ring):
        bm.faces.new((rings[-1][k], cap, rings[-1][(k + 1) % n_ring]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def muzzle_crown_flash_bm() -> Any:
    """Organic multi-lobe molten amber-gold propellant muzzle flash bursting along +X from M203 crown."""
    bm = bmesh.new()
    # Central tapered flame tongue + 3 subtle splayed side petals
    lobe_specs = (
        (0.155, 0.022, 0.044, (0.0, 0.0, 0.0)),
        (0.105, 0.016, 0.032, (0.0, 0.24, 0.22)),
        (0.102, 0.016, 0.030, (0.0, -0.26, 0.16)),
        (0.095, 0.015, 0.028, (0.0, 0.05, -0.28)),
    )
    for idx, (ln, r0, r_peak, rot_r) in enumerate(lobe_specs):
        rot_m = Euler(rot_r, "XYZ").to_matrix().to_4x4()
        n_ring, n_ax, rings = 16, 10, []
        for ix in range(n_ax + 1):
            u = ix / float(n_ax)
            env = math.sin(math.pi * pow(max(0.0, u), 0.72))
            rad = C.lerp(r0, r_peak, env) * (1.0 - 0.72 * u * u)
            ring = []
            for k in range(n_ring):
                a = 2.0 * math.pi * k / n_ring
                w = 1.0 + 0.18 * math.sin(4.0 * a + u * 8.0 + idx * 1.9)
                ring.append(bm.verts.new(rot_m @ Vector((u * ln, rad * w * math.cos(a), rad * w * math.sin(a)))))
            rings.append(ring)
        for ix in range(n_ax):
            for k in range(n_ring):
                nk = (k + 1) % n_ring
                bm.faces.new((rings[ix][k], rings[ix + 1][k], rings[ix + 1][nk], rings[ix][nk]))
        tip = bm.verts.new(rot_m @ Vector((ln * 1.05, 0.0, 0.0)))
        for k in range(n_ring):
            bm.faces.new((rings[-1][k], tip, rings[-1][(k + 1) % n_ring]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def dust_skirt_bm(seg_u: int = 56) -> Any:
    """Wide low-slung billowing ground-hugging radial dust skirt (`r=0.42..1.24m, z=0.01..0.34m`)."""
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


def spin_ribbon_arrow_bm() -> Any:
    """2 sleek thin (1.6mm) tapered 3D curved helical ribbon arrows orbiting +11.2mm outside grenade body."""
    bm = bmesh.new()
    rad, n_seg = 0.0305, 32  # +11.2mm radial clearance outside R=19.3mm body (never touches/covers brass band!)
    hx_base, hr = 0.00082, 0.00028  # 1.64mm ribbon width x 0.56mm radial thickness
    for a0_deg, a1_deg, tip_deg in ((38.0, 122.0, 136.0), (218.0, 298.0, 312.0)):
        a0, a1, at = math.radians(a0_deg), math.radians(a1_deg), math.radians(tip_deg)
        x0, x1, xt = -0.0218, -0.0126, -0.0110
        rings = []
        for i in range(n_seg + 1):
            u = i / float(n_seg)
            a, x = C.lerp(a0, a1, u), C.lerp(x0, x1, u)
            ca, sa = math.cos(a), math.sin(a)
            # Smooth whip taper from sharp tail (0.22x) up to crisp 1.64mm ribbon head
            tap = 0.22 + 0.78 * pow(max(0.0, u), 0.65)
            hx, hri = hx_base * tap, hr * (0.45 + 0.55 * tap)
            r0, r1 = rad - hri, rad + hri
            rings.append([bm.verts.new((x + sx * hx, r * ca, r * sa)) for sx, r in ((-1, r0), (1, r0), (1, r1), (-1, r1))])
        for i in range(n_seg):
            for k in range(4):
                nk = (k + 1) % 4
                bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][nk], rings[i][nk]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
        # Crisp sleek 3D triangular chevron arrowhead continuing helical orbit tangent (ZERO clunky T-bar!)
        a_n = a1 - math.radians(2.8)
        ca1, sa1, can, san, cat, sat = math.cos(a1), math.sin(a1), math.cos(a_n), math.sin(a_n), math.cos(at), math.sin(at)
        hw, ht = 0.00215, 0.00034
        r0, r1 = rad - ht, rad + ht
        v_l0, v_l1 = bm.verts.new((x1 - hw, r0 * can, r0 * san)), bm.verts.new((x1 - hw, r1 * can, r1 * san))
        v_r0, v_r1 = bm.verts.new((x1 + hw, r0 * can, r0 * san)), bm.verts.new((x1 + hw, r1 * can, r1 * san))
        v_c0, v_c1 = bm.verts.new((x1, r0 * ca1, r0 * sa1)), bm.verts.new((x1, r1 * ca1, r1 * sa1))
        v_tip = bm.verts.new((xt, rad * cat, rad * sat))
        bm.faces.new((v_l0, v_c0, v_tip)); bm.faces.new((v_c0, v_r0, v_tip))
        bm.faces.new((v_c1, v_l1, v_tip)); bm.faces.new((v_r1, v_c1, v_tip))
        bm.faces.new((v_l1, v_l0, v_tip)); bm.faces.new((v_r0, v_r1, v_tip))
        bm.faces.new((v_l0, v_l1, v_c1, v_c0)); bm.faces.new((v_c0, v_c1, v_r1, v_r0))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def aero_streamlines_bm() -> Any:
    """4 subtle faint aerodynamic grazing airflow ribbons hugging the upper/lower nose ogive profile (ZERO fuze occlusion)."""
    bm = bmesh.new()
    og_prof = ((0.0415, 0.0022), (0.0365, 0.0086), (0.0290, 0.0150), (0.0200, 0.0196), (0.0100, 0.0218), (-0.0020, 0.0226))
    for deg, r_off, hw in ((74.0, 0.0018, 0.00055), (104.0, 0.0028, 0.00048), (-74.0, 0.0018, 0.00055), (-104.0, 0.0028, 0.00048)):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        tx, ty, tz = 0.0, -sa, ca  # Tangent perpendicular to radial direction
        pairs = []
        for idx, (x, r) in enumerate(og_prof):
            u = idx / float(len(og_prof) - 1)
            rr = r + r_off + 0.0014 * u
            w = hw * (0.45 + 0.55 * math.sin(math.pi * u))
            c = Vector((x, rr * ca, rr * sa))
            pairs.append((bm.verts.new(c - Vector((tx, ty, tz)) * w), bm.verts.new(c + Vector((tx, ty, tz)) * w)))
        for idx in range(len(pairs) - 1):
            bm.faces.new((pairs[idx][0], pairs[idx + 1][0], pairs[idx + 1][1], pairs[idx][1]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def molten_sparks_bm(count: int = 84, seed: int = 409) -> Any:
    """Varied ultra-thin curved incandescent steel fragmentation streaks + tiny glowing embers (ZERO flat diamonds)."""
    rng, bm = random.Random(seed), bmesh.new()
    for i in range(count):
        az = rng.uniform(-math.pi, math.pi)
        el = rng.uniform(0.08, 1.34)
        r0 = rng.uniform(0.95, 2.85)
        pos_dir = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el) * 0.72, math.sin(el))).normalized()
        p_start = pos_dir * r0
        if i < int(count * 0.72):
            # Ultra-thin 3-segment parabolic incandescent steel fragmentation streak
            droop = Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), -0.38 * (r0 / 2.2)))
            d1 = (pos_dir + droop * 0.5).normalized()
            d2 = (pos_dir + droop * 1.15).normalized()
            ln = rng.uniform(0.07, 0.30)
            th = rng.uniform(0.0011, 0.0026)  # Ultra-thin incandescent wire streak (NOT fat diamond!)
            pts = (p_start - d1 * (0.55 * ln), p_start, p_start + d2 * (0.45 * ln))
            rads = (th * 0.15, th, th * 0.25)
            rings = []
            for pt, rr, dv in zip(pts, rads, (d1, (d1 + d2).normalized(), d2)):
                qm = dv.to_track_quat("Z", "Y").to_matrix()
                rings.append([bm.verts.new(pt + qm @ Vector((rr * math.cos(k * math.pi * 0.5), rr * math.sin(k * math.pi * 0.5), 0.0))) for k in range(4)])
            for s in range(2):
                for k in range(4):
                    nk = (k + 1) % 4
                    bm.faces.new((rings[s][k], rings[s + 1][k], rings[s + 1][nk], rings[s][nk]))
        else:
            # Tiny hot glowing ember speck
            er = rng.uniform(0.0045, 0.0095)
            bmesh.ops.create_icosphere(bm, subdivisions=1, radius=er, matrix=Matrix.Translation(p_start))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def mud_clod_bm(sx: float, sy: float, sz: float, seed: int = 900) -> Any:
    """Organic irregular soil/rock clod (subdiv=2 displaced icosphere, smooth-shaded)."""
    rng, bm = random.Random(seed), bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    off = Vector((seed * 1.17, seed * 0.73, seed * 1.91))
    for v in bm.verts:
        u = v.co.normalized()
        lump = 0.68 + 0.52 * abs(mnoise.noise(u * 2.2 + off)) + rng.uniform(-0.12, 0.16)
        v.co = Vector((v.co.x * sx * lump, v.co.y * sy * lump, v.co.z * sz * lump))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def wood_splinters_bm(count: int = 42, seed: int = 505) -> Any:
    """Varied 3D fibrous birch splinters & chips bursting in tight cone off crushed plywood impact dent."""
    rng, bm = random.Random(seed), bmesh.new()
    for i in range(count):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.018, 0.16) if i < 22 else rng.uniform(0.025, 0.22)
        p = Vector((-rng.uniform(0.012, 0.24), rad * math.cos(ang), rad * math.sin(ang)))
        rot_m = Euler((rng.uniform(-1.6, 1.6), rng.uniform(-1.3, 1.3), rng.uniform(-1.6, 1.6)), "XYZ").to_matrix().to_4x4()
        m = Matrix.Translation(p) @ rot_m
        if i < 22:
            ln, wd, th = rng.uniform(0.024, 0.068), rng.uniform(0.0036, 0.0095), rng.uniform(0.0022, 0.0046)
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
            dim = (rng.uniform(0.007, 0.018), rng.uniform(0.003, 0.0075), rng.uniform(0.0018, 0.0038))
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((*dim, 1.0)))
            for v in res["verts"]:
                v.co += Vector((rng.uniform(-0.30, 0.30) * dim[0], rng.uniform(-0.34, 0.34) * dim[1], rng.uniform(-0.34, 0.34) * dim[2]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm
