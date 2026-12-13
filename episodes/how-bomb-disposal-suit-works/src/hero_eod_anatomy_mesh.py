"""hero_eod_anatomy_mesh.py — Clean Mach Shock Front, Concrete Dust Scour, Translucent Ribcage, Cranium & Ear Canal (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_blast_vfx as BV


def build_hemispherical_shock_dome_bm(u_segs: int = 96, v_segs: int = 40) -> Any:
    """Single ultra-smooth closed hemispherical supersonic Mach shock front (unit radius=1.0, Z>=0)."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for iv in range(v_segs):
        phi = (0.5 * math.pi) * (iv / float(v_segs))
        r_ring, z_ring = math.cos(phi), math.sin(phi)
        row = [bm.verts.new((r_ring * math.cos(2.0 * math.pi * iu / u_segs), r_ring * math.sin(2.0 * math.pi * iu / u_segs), z_ring)) for iu in range(u_segs)]
        rings.append(row)
    apex = bm.verts.new((0.0, 0.0, 1.0))
    for iv in range(v_segs - 1):
        for iu in range(u_segs):
            niu = (iu + 1) % u_segs
            bm.faces.new((rings[iv][iu], rings[iv][niu], rings[iv + 1][niu], rings[iv + 1][iu]))
    for iu in range(u_segs):
        bm.faces.new((rings[-1][iu], rings[-1][(iu + 1) % u_segs], apex))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_mach_ground_scour_bm(u_segs: int = 72, v_rings: int = 10, r_inner: float = 0.68, z_peak: float = 0.48) -> Any:
    """Aggressive low-altitude ruffled concrete dust-scour collar hugging Z=0 behind supersonic Mach shock foot."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for iv in range(v_rings):
        t = iv / float(v_rings - 1)
        r_b = 1.08 - (1.08 - r_inner) * (t ** 0.85) + 0.09 * math.sin(math.pi * t)
        z_b = 0.008 + z_peak * (t ** 1.15)
        row: list[Any] = []
        for iu in range(u_segs):
            a = 2.0 * math.pi * iu / u_segs
            ruff = 1.0 + 0.09 * math.sin(a * 7.0 + t * 4.6) + 0.055 * math.cos(a * 13.0 - t * 6.4) + 0.03 * math.sin(a * 21.0 + t * 9.0)
            zj = 0.048 * math.sin(a * 9.0 + t * 5.0) * math.sin(math.pi * t)
            row.append(bm.verts.new((r_b * ruff * math.cos(a), r_b * ruff * math.sin(a), max(0.006, z_b + zj))))
        rings.append(row)
    for iv in range(v_rings - 1):
        for iu in range(u_segs):
            niu = (iu + 1) % u_segs
            bm.faces.new((rings[iv][iu], rings[iv][niu], rings[iv + 1][niu], rings[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def build_translucent_ribcage(col: Any, lungs_root: Any, mat: Any) -> Any:
    """Realistic translucent anatomical ribcage: thin flattened costal straps (zero pasta tubes!), clavicles, sternum & spine."""
    bm = bmesh.new()
    st_prof = (
        (-0.072, 0.124, 0.006, 0.0025), (-0.048, 0.130, 0.015, 0.0038), (-0.005, 0.132, 0.017, 0.0042),
        (0.042, 0.129, 0.016, 0.0042), (0.076, 0.125, 0.020, 0.0046), (0.104, 0.118, 0.029, 0.0052), (0.118, 0.112, 0.022, 0.0044),
    )
    st_rings = [[bm.verts.new((sx_c + sx * math.cos(2.0 * math.pi * k / 10.0), sy * math.sin(2.0 * math.pi * k / 10.0), sz)) for k in range(10)] for sz, sx_c, sy, sx in st_prof]
    for rk in range(len(st_rings) - 1):
        for k in range(10):
            nk = (k + 1) % 10
            bm.faces.new((st_rings[rk][k], st_rings[rk][nk], st_rings[rk + 1][nk], st_rings[rk + 1][k]))
    bm.faces.new(list(reversed(st_rings[0])))
    bm.faces.new(st_rings[-1])

    # Paired curved S-shaped clavicles (collarbones) framing the superior thoracic inlet
    for side in (-1.0, 1.0):
        cl_rings: list[list[Any]] = []
        for s in range(13):
            t = s / 12.0
            cx = C.lerp(0.112, 0.018, t) + 0.018 * math.sin(t * math.pi * 1.4)
            cy = side * C.lerp(0.018, 0.168, t)
            cz = 0.126 + 0.018 * (t ** 0.85) + 0.006 * math.sin(t * math.pi)
            r_c = 0.0055 * (1.0 - 0.18 * math.sin(t * math.pi))
            cl_rings.append([bm.verts.new((cx + r_c * math.cos(2.0 * math.pi * k / 8.0), cy, cz + r_c * 0.82 * math.sin(2.0 * math.pi * k / 8.0))) for k in range(8)])
        for s in range(12):
            for k in range(8):
                nk = (k + 1) % 8
                bm.faces.new((cl_rings[s][k], cl_rings[s][nk], cl_rings[s + 1][nk], cl_rings[s + 1][k]))
        bm.faces.new(list(reversed(cl_rings[0])))
        bm.faces.new(cl_rings[-1])

    # Posterior thoracic vertebral column (8 vertebral bodies along X=-0.118)
    for iv in range(8):
        vz = 0.124 - iv * 0.030
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.013, radius2=0.013, depth=0.020, matrix=Matrix.Translation((-0.118, 0.0, vz)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.135, 0.0, vz - 0.007)) @ Matrix.Rotation(math.radians(34.0), 4, "Y") @ Matrix.Diagonal((0.022, 0.007, 0.009, 1.0)))

    # 8 pairs of wide thin flattened anatomical costal straps (r_th=1.4mm, r_h=8.5mm -> crisp translucent bone ribbons!)
    for idx in range(8):
        u_rib = idx / 7.0
        z_back = 0.124 - idx * 0.029
        barrel = 0.74 + 0.28 * math.sin(u_rib * math.pi * 0.88 + 0.24)
        rx, ry = 0.128 * barrel, 0.158 * barrel
        end_deg = 7.0 if idx < 5 else (13.0 + (idx - 5) * 10.0)
        for side in (-1.0, 1.0):
            segs, ring_vs = 24, []
            for s in range(segs + 1):
                t = s / float(segs)
                ang = math.radians(C.lerp(174.0, end_deg, t)) * side
                cx, cy = rx * math.cos(ang), ry * math.sin(ang)
                slope_drop = (0.056 + 0.016 * u_rib) * (t ** 1.12)
                arch_up = (0.030 + 0.014 * (idx - 4)) * (max(0.0, (t - 0.62) / 0.38) ** 2.0) if idx >= 4 else 0.0
                cz = z_back - slope_drop + arch_up
                tx, ty = -rx * math.sin(ang) * side, ry * math.cos(ang) * side
                t_len = max(1e-5, math.hypot(tx, ty))
                nx, ny = ty / t_len, -tx / t_len
                taper = 0.72 + 0.34 * math.sin(t * math.pi)
                r_th, r_h = 0.0014 * taper, (0.0085 - 0.0012 * u_rib) * taper
                ring_vs.append([bm.verts.new((cx + nx * r_th * math.cos(2.0 * math.pi * k / 10.0), cy + ny * r_th * math.cos(2.0 * math.pi * k / 10.0), cz + r_h * math.sin(2.0 * math.pi * k / 10.0))) for k in range(10)])
            for s in range(segs):
                for k in range(10):
                    nk = (k + 1) % 10
                    bm.faces.new((ring_vs[s][k], ring_vs[s][nk], ring_vs[s + 1][nk], ring_vs[s + 1][k]))
            bm.faces.new(list(reversed(ring_vs[0])))
            bm.faces.new(ring_vs[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return BV.mesh_from_bm(col, "EOD_XRay_Ribcage", bm, [mat], lungs_root, shadow=False)


def build_translucent_cranium_outline(col: Any, suit_root: Any, mat: Any) -> Any:
    """Subtle sculpted anatomical cranium outline (vault + brow + jaw contour, `Facing^3.8` rim — ZERO dark head ball!)."""
    bm = bmesh.new()
    # Cranial vault deformed anatomically (elongated front-to-back, tapered lower jaw/mandible, subtle brow & nose bridge)
    ret = bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
    for v in ret["verts"]:
        px, py, pz = v.co.x, v.co.y, v.co.z
        # Sculpt anatomical skull silhouette facing +X
        rx = 0.098 if pz >= -0.15 else C.lerp(0.098, 0.078, C.clamp((-0.15 - pz) / 0.85, 0.0, 1.0))
        ry = 0.078 if pz >= -0.10 else C.lerp(0.078, 0.056, C.clamp((-0.10 - pz) / 0.90, 0.0, 1.0))
        rz = 0.112
        # Subtle brow ridge & chin contour on +X face
        brow = 0.008 * math.exp(-((pz - 0.18) * 5.0) ** 2) * max(0.0, px)
        chin = 0.012 * math.exp(-((pz + 0.72) * 4.5) ** 2) * max(0.0, px)
        occiput = -0.010 * math.exp(-((pz + 0.08) * 3.8) ** 2) * max(0.0, -px)
        v.co = Vector((0.016 + px * rx + brow + chin + occiput, py * ry, 1.635 + pz * rz))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return BV.mesh_from_bm(col, "EOD_XRay_Cranium_Outline", bm, [mat], suit_root, shadow=False)


def build_directional_thorax_waves(col: Any, lungs_root: Any, mat: Any) -> list[Any]:
    """3 curved vertical concave directional pressure wavefront sheets sweeping +X->-X through chest (ZERO cyan hula-hoops!)."""
    waves: list[Any] = []
    for idx in range(3):
        bm, nu, nv = bmesh.new(), 22, 18
        grid: list[list[Any]] = []
        for iv in range(nv + 1):
            uz = -1.0 + 2.0 * (iv / float(nv))
            row = []
            for iu in range(nu + 1):
                uy = -1.0 + 2.0 * (iu / float(nu))
                # Curved wavefront bowing forward into the chest cavity
                x_arc = -0.038 * (uy * uy + 0.72 * uz * uz)
                row.append(bm.verts.new((x_arc, uy * 0.185, uz * 0.165)))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        waves.append(BV.mesh_from_bm(col, f"VFX_Thorax_PressureWave_{idx}", bm, [mat], lungs_root, shadow=False))
    return waves


def build_anatomical_ear_canal_and_waves(col: Any, ear_root: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    """Sculpted translucent external ear canal leading into glistening tympanic membrane + curved acoustic wavefront arcs."""
    # 1. Translucent external auditory meatus (anatomical ear canal leading cleanly onto the tympanic membrane along local +X)
    bm_c, segs, rings = bmesh.new(), 24, 10
    grid: list[list[Any]] = []
    for k in range(rings):
        u = k / float(rings - 1)
        cx = C.lerp(0.011, 0.044, u)
        cy = 0.002 * math.sin(u * math.pi)
        cz = 0.007 + 0.002 * math.sin(u * math.pi * 0.8)
        r_y = C.lerp(0.0068, 0.0092, u ** 1.2)
        r_z = C.lerp(0.0078, 0.0108, u ** 1.2)
        grid.append([bm_c.verts.new((cx, cy + r_y * math.cos(2.0 * math.pi * s / segs), cz + r_z * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)])
    for k in range(rings - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm_c.faces.new((grid[k][s], grid[k][ns], grid[k + 1][ns], grid[k + 1][s]))
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces))
    canal_obj = BV.mesh_from_bm(col, "EOD_XRay_Ear_Canal", bm_c, [mats["cranium_xray"]], ear_root, shadow=False)

    # 2. 3 delicate curved acoustic wavefront crescents traveling inward down the ear canal (ZERO dartboard rings!)
    ear_waves: list[Any] = []
    for idx in range(3):
        bm_w, nu, nv = bmesh.new(), 14, 12
        g_w: list[list[Any]] = []
        for iv in range(nv + 1):
            uz = -1.0 + 2.0 * (iv / float(nv))
            row = []
            for iu in range(nu + 1):
                uy = -1.0 + 2.0 * (iu / float(nu))
                row.append(bm_w.verts.new((-0.0032 * (uy * uy + uz * uz), uy * 0.0072, 0.007 + uz * 0.0082)))
            g_w.append(row)
        for iv in range(nv):
            for iu in range(nu):
                bm_w.faces.new((g_w[iv][iu], g_w[iv][iu + 1], g_w[iv + 1][iu + 1], g_w[iv + 1][iu]))
        bmesh.ops.recalc_face_normals(bm_w, faces=list(bm_w.faces))
        ear_waves.append(BV.mesh_from_bm(col, f"VFX_Ear_AcousticWave_{idx}", bm_w, [mats["ear_stress_glow"]], ear_root, shadow=False))
    return canal_obj, ear_waves
