"""hero_atomic_vfx.py — V5 Hollywood Subatomic, X-Ray, Solar Star & Trinity Cauliflower VFX (<= 348 lines)."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import clamp, keyframe_visibility, lerp, smootherstep, unwrap_euler_xyz

_NEUTRON_PROF = ((0.00015, -0.028), (0.0009, -0.016), (0.0021, -0.006), (0.0033, 0.0), (0.0028, 0.0020), (0.0015, 0.0031), (0.00015, 0.0035))
_BEAM_PROF = ((0.00018, -0.22), (0.0028, -0.14), (0.0048, 0.0), (0.0040, 0.13), (0.00018, 0.22))
_SPARK_PROF = ((0.00015, -0.055), (0.0020, -0.028), (0.0036, 0.0), (0.0026, 0.028), (0.00015, 0.052))

def _finalize_mesh(name: str, mats: tuple[Any, ...], bm: Any) -> Any:
    """Append material slots BEFORE bm.to_mesh(mesh) (Blender 5.3 safe) and smooth-shade."""
    import bpy  # type: ignore[import-not-found]
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh

def _link_obj(col: Any, root: Any, name: str, mesh: Any, loc: Any = None, rot: Any = None, vis: Any = None, shadow: bool = False) -> Any:
    import bpy  # type: ignore[import-not-found]
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.visible_shadow = root, shadow
    if loc is not None:
        obj.location = loc
    if rot is not None:
        obj.rotation_euler = rot
    col.objects.link(obj)
    if vis is not None:
        keyframe_visibility(obj, vis, total_frames=C.TOTAL_FRAMES)
    return obj

def _kf(obj: Any, frame: int, **props: Any) -> None:
    for prop, val in props.items():
        setattr(obj, prop, val); obj.keyframe_insert(prop, frame=frame)

def _align_z_euler(dx: float, dy: float, dz: float, prev: Any = None) -> tuple[float, float, float]:
    from mathutils import Vector  # type: ignore[import-not-found]
    v = Vector((dx, dy, dz))
    if v.length < 1e-8:
        return prev if prev is not None else (0.0, 0.0, 0.0)
    e = v.normalized().to_track_quat("Z", "Y").to_euler()
    cur = (float(e.x), float(e.y), float(e.z))
    return unwrap_euler_xyz(cur, prev) if prev is not None else cur

def _sweep_tube(bm: Any, pts: list[Any], r_fn: Any, n_min: int = 6) -> None:
    """Sweep an outward-wound 3D tube along mathutils.Vector points `pts` with radius callback `r_fn(t)`."""
    from mathutils import Vector  # type: ignore[import-not-found]
    n, rings = len(pts) - 1, []
    for i, p in enumerate(pts):
        tan = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        nrm = tan.cross(Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))).normalized()
        bnrm, rt = tan.cross(nrm).normalized(), r_fn(i / max(1, n))
        rings.append([bm.verts.new(tuple(p + (nrm * math.cos(b) + bnrm * math.sin(b)) * rt)) for b in ((j / n_min) * math.tau for j in range(n_min))])
    for i in range(n):
        for j in range(n_min):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % n_min], rings[i + 1][(j + 1) % n_min], rings[i + 1][j]))

def _create_nucleus_mesh(name: str, mat_p: Any, mat_n: Any, r_nuc: float = 0.0046) -> Any:
    """Clustered 3D atomic nucleus (13 tightly packed smooth ruby protons + cobalt-blue neutrons)."""
    import bmesh  # type: ignore[import-not-found]
    bm, g = bmesh.new(), (1.0 + math.sqrt(5.0)) * 0.5
    dirs = (
        (0, 0, 0), (1, g, 0), (-1, g, 0), (1, -g, 0), (-1, -g, 0), (0, 1, g), (0, -1, g),
        (0, 1, -g), (0, -1, -g), (g, 0, 1), (-g, 0, 1), (g, 0, -1), (-g, 0, -1),
    )
    for idx, (dx, dy, dz) in enumerate(dirs):
        off = 0.0 if idx == 0 else r_nuc * 1.45 / (math.hypot(dx, dy, dz) or 1.0)
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r_nuc)["verts"]:
            v.co = (v.co.x + dx * off, v.co.y + dy * off, v.co.z + dz * off)
            for f in v.link_faces:
                f.material_index = idx % 2
    return _finalize_mesh(name, (mat_p, mat_n), bm)

def _create_sphere_mesh(
    name: str, mat: Any, radius: float, subdiv: int = 3,
    displace: float = 0.0, displace_cauliflower: bool = False, seed: float = 0.0,
) -> Any:
    """Smooth high-subdiv sphere with optional 3-octave domain-warped billowing cauliflower displacement."""
    import bmesh  # type: ignore[import-not-found]
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    if displace > 0.0:
        inv_r = 1.0 / max(radius, 1e-6)
        for v in bm.verts:
            nx, ny, nz = v.co.x * inv_r, v.co.y * inv_r, v.co.z * inv_r
            if displace_cauliflower:
                wx = nx + 0.24 * math.sin(ny * 3.1 + nz * 2.3 + seed)
                wy = ny + 0.24 * math.sin(nz * 3.3 - nx * 2.1 + seed * 1.3)
                wz = nz + 0.24 * math.sin(nx * 2.9 + ny * 2.6 - seed * 0.8)
                v1 = math.sin(wx * 2.6 + wy * 1.2 + seed) * math.cos(wy * 2.4 - wz * 1.4 + seed * 0.7) + 0.52 * math.sin(wz * 2.7 - wx * 1.5 - seed * 0.5)
                v2 = math.sin(wx * 5.6 - wz * 3.0 + seed * 1.7) * math.cos(wy * 5.3 + wx * 2.8 - seed) + 0.46 * math.cos(wz * 5.8 + wy * 3.2 + seed * 0.6)
                v3 = math.sin(nx * 11.4 + ny * 7.1 - seed * 2.1) * math.cos(nz * 10.8 - nx * 6.6 + seed * 1.4)
                disp = 1.05 * (math.sqrt(v1 * v1 + 0.04) - 0.62) + 0.50 * (math.sqrt(v2 * v2 + 0.04) - 0.58) + 0.22 * (math.sqrt(v3 * v3 + 0.05) - 0.48)
                v.co *= 1.0 + displace * disp
            else:
                n1 = math.sin(nx * 7.5 + ny * 3.1 + seed) * math.cos(ny * 8.3 - nz * 2.7) * math.sin(nz * 6.9 + nx * 2.3)
                v.co *= 1.0 + displace * (n1 + 0.45 * math.cos(nx * 16.0 - nz * 11.0 + seed) * math.sin(ny * 14.5 + nx * 9.0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finalize_mesh(name, (mat,), bm)

def _create_lathe_mesh(
    name: str, mat: Any, profile_rz: tuple[tuple[float, float], ...], n_lon: int = 36,
    ripple: float = 0.0, seed: float = 0.0, cap_r: float = 0.0,
) -> Any:
    """Open-ended surface of revolution with optional helical/wispy edge turbulence (zero end-caps)."""
    import bmesh  # type: ignore[import-not-found]
    bm, n_p, grid = bmesh.new(), max(1, len(profile_rz) - 1), []
    for i, (r, z) in enumerate(profile_rz):
        row, zn = [], i / n_p
        for j in range(n_lon):
            a = (j / n_lon) * math.tau
            if ripple > 0.0:
                w = 0.55 * math.sin(a * 5.0 + zn * 7.5 + seed) + 0.30 * math.cos(a * 11.0 - zn * 13.0 - seed * 1.4) + 0.15 * math.sin(a * 19.0 + seed * 2.1)
                rr = r * (1.0 + ripple * w)
                rr = min(cap_r, rr) if cap_r > 0.0 else rr
                zz = z + (ripple * 0.42 * z * math.cos(a * 7.0 + zn * 9.0 + seed) if abs(z) > 0.005 else 0.0)
            else:
                rr, zz = r, z
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), zz)))
        grid.append(row)
    for i in range(len(grid) - 1):
        for j in range(n_lon):
            bm.faces.new((grid[i][j], grid[i][(j + 1) % n_lon], grid[i + 1][(j + 1) % n_lon], grid[i + 1][j]))
    return _finalize_mesh(name, (mat,), bm)

def _create_torus_mesh(
    name: str, mat: Any, major_r: float, minor_r: float, n_maj: int = 44, n_min: int = 10,
    tilts: tuple[tuple[float, float, float], ...] = ((0.0, 0.0, 0.0),),
) -> Any:
    """Smoothly shaded tilted toroidal rings (optical X-ray pulse ribbons, orbital shells, energy rings)."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    bm = bmesh.new()
    for rx, ry, rz in tilts:
        rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix()
        rings = [
            [bm.verts.new(tuple(rot @ Vector(((major_r + minor_r * math.cos(b)) * math.cos(a), (major_r + minor_r * math.cos(b)) * math.sin(a), minor_r * math.sin(b)))))
             for b in ((j / n_min) * math.tau for j in range(n_min))]
            for a in ((i / n_maj) * math.tau for i in range(n_maj))
        ]
        for i in range(n_maj):
            for j in range(n_min):
                bm.faces.new((rings[i][j], rings[(i + 1) % n_maj][j], rings[(i + 1) % n_maj][(j + 1) % n_min], rings[i][(j + 1) % n_min]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finalize_mesh(name, (mat,), bm)

def _create_prominence_arc_mesh(name: str, mat: Any, major_r: float = 1.0, minor_r: float = 0.007, arc_deg: float = 116.0) -> Any:
    """Two intertwined braided solar prominence filaments arching tightly to exact `major_r`."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    bm, n_seg, span = bmesh.new(), 28, math.radians(arc_deg)
    for strand in (-1.0, 1.0):
        pts = []
        for i in range(n_seg + 1):
            t = i / n_seg
            env, a, tw = math.sin(t * math.pi), (t - 0.5) * span, t * math.tau * 2.5 + (0.0 if strand > 0.0 else math.pi)
            rad = major_r * (0.86 + 0.14 * env) + 0.0075 * env * math.cos(tw)
            pts.append(Vector((rad * math.cos(a), rad * math.sin(a), major_r * 0.045 * math.sin(t * math.tau) + 0.0075 * env * math.sin(tw))))
        _sweep_tube(bm, pts, lambda t: minor_r * (0.18 + 0.82 * math.sin(t * math.pi)), n_min=6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finalize_mesh(name, (mat,), bm)

def _create_lightning_arc_mesh(name: str, mat: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], seed: float) -> Any:
    """Jagged 3D branching plasma lightning arc with 2 forked secondary bolts for Beat-3 fission cascade."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    bm, v0, v1, n = bmesh.new(), Vector(p0), Vector(p1), 10
    d = v1 - v0
    u_ax = d.cross(Vector((0.0, 1.0, 0.0)) if abs(d.normalized().y) < 0.85 else Vector((0.0, 0.0, 1.0))).normalized()
    v_ax = d.normalized().cross(u_ax).normalized()
    pts = [
        v0.lerp(v1, i / n) + u_ax * (0.015 * math.sin((i / n) * math.pi) * math.sin(i * 2.9 + seed * 3.7))
        + v_ax * (0.013 * math.sin((i / n) * math.pi) * math.cos(i * 3.4 - seed * 2.3))
        for i in range(n + 1)
    ]
    _sweep_tube(bm, pts, lambda t: lerp(0.0014, 0.00055, t), n_min=5)
    for bi, sgn in ((3, 1.0), (6, -1.0)):
        base, bdir = pts[bi], d * 0.34 + u_ax * (sgn * 0.032) + v_ax * (0.018 * math.cos(seed + bi))
        bpts = [base + bdir * (k / 4.0) + v_ax * (0.006 * math.sin(k * 2.7 + seed + bi) * math.sin((k / 4.0) * math.pi)) for k in range(5)]
        _sweep_tube(bm, bpts, lambda t: lerp(0.00095, 0.00022, t), n_min=5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finalize_mesh(name, (mat,), bm)

def _build_fission_cascade(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-3 4-gen ruby/cobalt atomic cascade, cyan Cherenkov trails, 8 plasma lightning arcs & delayed boiling core."""
    nuc_mesh = _create_nucleus_mesh("FX_PlutoniumNucleus_Mesh", mats["proton"], mats["neutron_nuc"], 0.0046)
    orb_mesh = _create_torus_mesh("FX_OrbitalShell_Mesh", mats["shockwave_cyan"], 0.0145, 0.00042, 32, 6, ((58.0, 12.0, 0.0), (-54.0, 24.0, 66.0)))
    frag_mesh = _create_sphere_mesh("FX_DaughterFrag_Mesh", mats["daughter"], 0.0072, subdiv=3)
    neut_mesh = _create_lathe_mesh("FX_FastNeutron_Mesh", mats["neutron_fast"], _NEUTRON_PROF, n_lon=14)
    ring_mesh = _create_torus_mesh("FX_FissionEnergyRing_Mesh", mats["energy_ring"], 1.0, 0.044, 40, 10)
    cx, cy, cz = C.STAGE1_CENTER
    nodes_spec = (
        ((0.0, 0.0, 0.0), 780, -1),
        ((-0.036, -0.010, 0.022), 845, 0), ((0.038, -0.008, 0.018), 845, 0), ((0.002, -0.012, -0.036), 845, 0),
        ((-0.068, 0.005, 0.045), 920, 1), ((-0.052, -0.018, -0.008), 920, 1), ((-0.014, 0.012, 0.056), 920, 1),
        ((0.066, 0.006, 0.044), 920, 2), ((0.056, -0.016, -0.012), 920, 2), ((0.018, 0.014, 0.058), 920, 2),
        ((-0.032, 0.008, -0.060), 920, 3), ((0.034, 0.006, -0.058), 920, 3), ((0.000, -0.022, -0.068), 920, 3),
        ((-0.088, -0.008, 0.012), 995, 5), ((0.086, -0.010, 0.010), 995, 8), ((-0.044, -0.016, 0.082), 1014, 6), ((0.048, -0.014, 0.080), 1014, 9),
        ((-0.076, -0.015, -0.048), 1034, 10), ((0.078, -0.014, -0.046), 1038, 11), ((-0.018, -0.024, 0.086), 1044, 6), ((0.022, -0.022, -0.084), 1048, 12),
    )
    p_g0 = (cx - 0.072, cy - 0.022, cz - 0.018)
    n0 = _link_obj(col, root, "FX_Neutron_Gen0", neut_mesh, rot=_align_z_euler(cx - p_g0[0], cy - p_g0[1], cz - p_g0[2]), vis=[(742, 780)])
    _kf(n0, 742, location=p_g0); _kf(n0, 780, location=(cx, cy, cz))
    for idx, (rel, f_split, p_idx) in enumerate(nodes_spec):
        pos, a0 = (cx + rel[0], cy + rel[1], cz + rel[2]), idx * 0.75
        nuc = _link_obj(col, root, f"FX_Nucleus_{idx:02d}", nuc_mesh, pos, vis=[(695, f_split - 1)], shadow=True)
        _kf(nuc, f_split - 12, scale=(1.0, 1.0, 1.0)); _kf(nuc, f_split - 2, scale=(1.38, 0.78, 0.85))
        orb = _link_obj(col, root, f"FX_Orbital_{idx:02d}", orb_mesh, pos, vis=[(695, f_split - 1)])
        _kf(orb, 695, rotation_euler=(a0, a0 * 0.6, a0 * 1.1)); _kf(orb, f_split - 1, rotation_euler=(a0 + 1.6, a0 * 0.6 + 2.3, a0 * 1.1 + 1.9))
        if p_idx >= 0:
            p_rel, p_split, _ = nodes_spec[p_idx]
            p_pos = (cx + p_rel[0], cy + p_rel[1], cz + p_rel[2])
            nt = _link_obj(col, root, f"FX_Neutron_{p_idx:02d}_{idx:02d}", neut_mesh, rot=_align_z_euler(pos[0] - p_pos[0], pos[1] - p_pos[1], pos[2] - p_pos[2]), vis=[(p_split, f_split - 1)])
            _kf(nt, p_split, location=p_pos, scale=(0.9, 0.9, 0.35)); _kf(nt, min(p_split + 10, f_split - 1), scale=(1.0, 1.0, 1.0)); _kf(nt, f_split, location=pos)
        for sign in (-1.0, 1.0):
            fg = _link_obj(col, root, f"FX_Frag_{idx:02d}_{'a' if sign < 0 else 'b'}", frag_mesh, vis=[(f_split, 1118)])
            _kf(fg, f_split, location=pos); _kf(fg, f_split + 42, location=(pos[0] + sign * 0.026, pos[1] - 0.008, pos[2] + sign * 0.014))
        if idx in (0, 1, 2, 3, 4, 7, 10, 13, 14, 15, 16):
            rg = _link_obj(col, root, f"FX_SplitRing_{idx:02d}", ring_mesh, pos, rot=(math.radians(90.0), 0.0, 0.0), vis=[(f_split, f_split + 56)])
            for df, sc in ((0, 0.006), (26, 0.044), (56, 0.080)):
                _kf(rg, f_split + df, scale=(sc, sc, sc))
    arc_mat = mats.get("plasma_arc", mats["neutron_fast"])
    arc_pairs = (
        ((-0.078, -0.012, 0.052), (0.068, -0.008, 0.042)), ((-0.084, -0.008, -0.014), (0.082, -0.012, 0.016)),
        ((-0.068, -0.014, -0.056), (0.072, -0.010, -0.046)), ((-0.022, -0.018, 0.082), (0.026, -0.016, -0.080)),
        ((-0.056, -0.006, 0.068), (0.048, -0.018, -0.064)), ((0.060, -0.008, 0.066), (-0.052, -0.016, -0.062)),
        ((-0.086, -0.014, 0.024), (-0.012, -0.020, -0.072)), ((0.084, -0.012, -0.020), (0.014, -0.018, 0.078)),
    )
    for ai, (q0, q1) in enumerate(arc_pairs):
        f_on = 930 + (ai % 4) * 14
        arc = _link_obj(col, root, f"FX_PlasmaArc_{ai:02d}", _create_lightning_arc_mesh(f"FX_PlasmaArc_Mesh_{ai:02d}", arc_mat, q0, q1, 1.7 + ai * 1.3), C.STAGE1_CENTER, vis=[(f_on, 1088)])
        for f in range(f_on, 1090, 10):
            p = 0.84 + 0.24 * math.sin(f * 0.45 + ai * 1.1)
            _kf(arc, f, scale=(p, p, p), rotation_euler=(0.04 * math.sin(f * 0.3 + ai), 0.03 * math.cos(f * 0.27 - ai), 0.05 * math.sin(f * 0.21 + ai)))
    fcore = _link_obj(col, root, "FX_Stage1_FissionBloom", _create_sphere_mesh("FX_S1Bloom_Mesh", mats.get("fireball_billow", mats["fireball"]), 1.0, 5, 0.11, True, 1.3), C.STAGE1_CENTER, vis=[(1035, 1964)])
    for f, r in ((1035, 0.012), (1085, 0.068), (1160, 0.175), (1260, 0.255), (1460, 0.305), (1860, 0.345)):
        u = (f - 1035.0) / 825.0
        _kf(fcore, f, scale=(r, r, r), rotation_euler=(0.8 * u, 0.6 * u, 2.1 * u))

def _xray_beam_pos(ang: float, drift: float, z_b1: float, z_tgt: float, u: float) -> tuple[float, float, float]:
    """Teller-Ulam X-ray caustic: Stage 1 -> gold hohlraum wall (r=0.372m) -> inward onto Stage 2."""
    if u < 0.26:
        t = u / 0.26; r, z, a = lerp(0.18, 0.372, t), lerp(-0.32, z_b1, t), ang
    elif u < 0.70:
        t = (u - 0.26) / 0.44; r, z, a = lerp(0.372, 0.364, t), lerp(z_b1, z_tgt + 0.07, t), ang + drift * t
    else:
        t = (u - 0.70) / 0.30; r, z, a = lerp(0.364, 0.16, t), lerp(z_tgt + 0.07, z_tgt, t), ang + drift
    return (r * math.cos(a), r * math.sin(a), z)

def _build_xray_race_and_fusion(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-5 contained X-ray shock rings, 24 gold-wall caustic lasers, ablation vortex, cauliflower plume & solar star."""
    pulse_mesh = _create_torus_mesh("FX_XRayPulse_Mesh", mats["xray_violet"], 0.352, 0.013, 56, 10)
    for i in range(6):
        f0, rx, ry = 1460 + i * 14, math.radians(6.5 * (1 if i % 2 == 0 else -1)), math.radians(4.5 * math.cos(i * 1.4))
        p_obj = _link_obj(col, root, f"FX_XRayPulse_{i:02d}", pulse_mesh, vis=[(f0, f0 + 96)])
        for f in range(f0, f0 + 97, 6):
            u = clamp((f - f0) / 96.0, 0.0, 1.0); sc = lerp(0.74, 0.99, math.sin(u * math.pi))
            _kf(p_obj, f, location=(0.0, 0.0, lerp(-0.28, 0.96, u ** 0.74)), scale=(sc, sc, 1.0), rotation_euler=(rx, ry, i * 0.6 + 1.1 * u))
    beam_mesh = _create_lathe_mesh("FX_XRayBeam_Mesh", mats.get("xray_beam", mats["xray_violet"]), _BEAM_PROF, n_lon=8)
    for k in range(24):
        ang, drift = math.radians(-14.0 + (k / 23.0) * 208.0), math.radians(14.0 * (1 if k % 2 == 0 else -1) * (0.4 + 0.6 * ((k % 3) / 2.0)))
        z_b1, z_tgt, f0 = -0.02 + (k % 4) * 0.05, 0.32 + (k % 8) * 0.088, 1460 + (k % 6) * 20 + (k // 6) * 3
        bm_obj, prev_e = _link_obj(col, root, f"FX_XRayBeam_{k:02d}", beam_mesh, vis=[(f0, f0 + 108)]), None
        for f in range(f0, f0 + 109, 4):
            u = clamp((f - f0) / 108.0, 0.0, 1.0)
            p_cur, p_a, p_b = _xray_beam_pos(ang, drift, z_b1, z_tgt, u), _xray_beam_pos(ang, drift, z_b1, z_tgt, clamp(u - 0.015, 0.0, 1.0)), _xray_beam_pos(ang, drift, z_b1, z_tgt, clamp(u + 0.015, 0.0, 1.0))
            prev_e = _align_z_euler(p_b[0] - p_a[0], p_b[1] - p_a[1], p_b[2] - p_a[2], prev_e)
            _kf(bm_obj, f, location=p_cur, rotation_euler=prev_e)
    sheath_prof = tuple((0.945 - 0.055 * ((-1.0 + 2.0 * iz / 36.0) ** 2), 0.36 * (-1.0 + 2.0 * iz / 36.0)) for iz in range(37))
    sheath = _link_obj(col, root, "FX_XRay_PlasmaSheath", _create_lathe_mesh("FX_XRaySheath_Mesh", mats["xray_violet"], sheath_prof, 56, 0.052, 2.7, 1.0), C.STAGE2_CENTER, vis=[(1565, 1718)])
    for f in list(range(1565, 1719, 5)) + [1718]:
        u = smootherstep(1565.0, 1718.0, float(f)); r = lerp(0.355, 0.165, u)
        _kf(sheath, f, scale=(r, r, 1.0), rotation_euler=(0.0, 0.0, 4.2 * u))
    deb = _link_obj(col, root, "FX_OrangeBlastDebris", _create_sphere_mesh("FX_OrangeDebris_Mesh", mats["orange_debris"], 1.0, 5, 0.16, True, 7.2), vis=[(1460, 1858)])
    for f in range(1460, 1859, 10):
        z_f, u = C.debris_front_z_at(f), (f - 1460.0) / 398.0
        _kf(deb, f, location=(0.0, 0.0, 0.5 * (-0.38 + z_f)), scale=(0.268, 0.268, max(0.08, 0.44 * (z_f + 0.38))), rotation_euler=(0.4 * u, -0.3 * u, 1.8 * u))
    h_mesh, (sx, sy, sz) = _create_sphere_mesh("FX_HydrogenNucleus_Mesh", mats["hydrogen"], 0.019, subdiv=3), C.STAGE2_CENTER
    for i in range(10):
        ang0, z_off, ho = (i / 10.0) * math.tau, ((i % 5) - 2) * 0.09, _link_obj(col, root, f"FX_Hydrogen_{i:02d}", h_mesh, vis=[(1600, 1717)])
        for f in range(1600, 1722, 6):
            u = smootherstep(1600.0, 1716.0, float(f)); rad, ang = lerp(0.18, 0.008, u), ang0 + 2.4 * u
            _kf(ho, f, location=(sx + rad * math.cos(ang), sy + rad * math.sin(ang), sz + z_off * (1.0 - 0.85 * u)))
    star_mat_cor = mats.get("star_filament", mats["fusion_star"])
    star = _link_obj(col, root, "FX_Stage2_MiniatureStar", _create_sphere_mesh("FX_MinStar_Mesh", mats["fusion_star"], 1.0, 5, 0.015, True, 3.1), C.STAGE2_CENTER, vis=[(1710, 1967)])
    halo = _link_obj(col, root, "FX_Stage2_StarCoronaHalo", _create_sphere_mesh("FX_StarHalo_Mesh", star_mat_cor, 1.0, 5, 0.022, True, 5.4), C.STAGE2_CENTER, vis=[(1710, 1967)])
    arc_mesh = _create_prominence_arc_mesh("FX_StarProminence_Mesh", star_mat_cor, 1.0, 0.007, 116.0)
    tilts = ((18, 12, 8), (-34, 42, 46), (56, -24, 88), (-16, -58, 132), (44, 32, 172), (-52, -16, 214), (28, -48, 252), (-42, 26, 288), (64, 18, 320), (-22, -36, 352))
    arcs = [_link_obj(col, root, f"FX_StarProminence_{ci:02d}", arc_mesh, C.STAGE2_CENTER, tuple(math.radians(a) for a in t), vis=[(1715, 1967)]) for ci, t in enumerate(tilts)]
    for f in list(range(1710, 1968, 6)) + [1967]:
        r = lerp(0.03, 0.315, smootherstep(1710.0, 1765.0, float(f))) if f <= 1765 else (0.315 + 0.0045 * (0.5 + 0.5 * math.sin((f - 1765.0) * 0.15)) if f <= 1868 else lerp(0.3195, 0.42, smootherstep(1868.0, 1967.0, float(f))))
        dt = f - 1710.0
        _kf(star, f, scale=(r, r, r), rotation_euler=(0.003 * dt, 0.005 * dt, 0.007 * dt))
        _kf(halo, f, scale=(r * 1.12, r * 1.12, r * 1.12), rotation_euler=(0.005 * dt, 0.007 * dt, -0.004 * dt))
        for ci, ar in enumerate(arcs):
            ra = r * (1.03 + 0.05 * ((ci % 4) / 3.0)); _kf(ar, f, scale=(ra, ra, ra))
    sp_gold = _create_lathe_mesh("FX_FusionSparkGold_Mesh", mats["energy_ring"], _SPARK_PROF, n_lon=8)
    sp_blue = _create_lathe_mesh("FX_FusionSparkBlue_Mesh", mats.get("star_filament", mats["neutron_fast"]), _SPARK_PROF, n_lon=8)
    for i in range(24):
        phi, theta, f0 = math.acos(1.0 - 2.0 * (i + 0.5) / 24.0), i * 2.3999632, 1714 + (i % 6) * 14
        dx, dy, dz = math.sin(phi) * math.cos(theta), math.sin(phi) * math.sin(theta), math.cos(phi)
        sp = _link_obj(col, root, f"FX_FusionSpark_{i:02d}", sp_gold if i % 2 == 0 else sp_blue, rot=_align_z_euler(dx, dy, dz), vis=[(f0, f0 + 54)])
        for f, dr, sc in ((f0, 0.08, 0.55), (f0 + 22, 0.26, 1.10), (f0 + 54, 0.36, 0.30)):
            _kf(sp, f, location=(sx + dx * dr, sy + dy * dr, sz + dz * dr * 1.15), scale=(sc, sc, sc * 1.35))

def _build_midair_fireball_and_wilson(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-6 Trinity Oppenheimer cauliflower fireball, 12 churning billows, wispy Wilson dome & desert dust ring."""
    c0, m_billow, m_halo = (0.0, 0.0, -0.18), mats.get("fireball_billow", mats["fireball"]), mats.get("fireball_halo", mats["fireball_vol"])
    core = _link_obj(col, root, "FX_Fireball_Core", _create_sphere_mesh("FX_FireballCore_Mesh", m_billow, 1.0, 5, 0.16, True, 2.1), c0, vis=[(1965, 2067)])
    aura = _link_obj(col, root, "FX_Fireball_Aura", _create_sphere_mesh("FX_FireballAura_Mesh", m_halo, 1.0, 4, 0.04, True, 8.2), c0, vis=[(1965, 2067)])
    b_meshes = tuple(_create_sphere_mesh(f"FX_FireballBillow_Mesh_{i}", m_billow, 1.0, 3, 0.18, True, 4.1 + i * 2.6) for i in range(3))
    b_specs = (
        (0, -10, 0.74, 0.50), (52, 8, 0.78, 0.54), (104, -14, 0.72, 0.48), (156, 12, 0.76, 0.52), (208, -8, 0.75, 0.50), (260, 14, 0.78, 0.54),
        (312, -12, 0.74, 0.48), (24, 42, 0.72, 0.48), (96, 48, 0.70, 0.46), (168, 38, 0.74, 0.50), (240, 52, 0.68, 0.46), (310, 68, 0.64, 0.44),
    )
    billows = [(_link_obj(col, root, f"FX_Fireball_Billow_{bi:02d}", b_meshes[bi % 3], c0, vis=[(1966, 2067)]), math.radians(az), math.radians(el), d_m, r_m) for bi, (az, el, d_m, r_m) in enumerate(b_specs)]
    ring_prof = ((0.90, -0.045), (0.98, -0.022), (1.04, 0.0), (1.07, 0.028), (1.02, 0.056), (0.93, 0.075))
    dome_prof = ((1.12, 0.03), (1.06, 0.15), (0.96, 0.29), (0.82, 0.43), (0.65, 0.56), (0.45, 0.68), (0.24, 0.78))
    dust_prof = ((1.10, 0.0), (1.05, 0.022), (0.98, 0.064), (0.89, 0.098), (0.78, 0.072), (0.66, 0.028), (0.56, 0.0))
    wc = _link_obj(col, root, "FX_Wilson_CondensationRing", _create_lathe_mesh("FX_Wilson_Mesh", mats["wilson_ring"], ring_prof, 64, 0.045, 1.9), c0, vis=[(1972, 2067)])
    dome = _link_obj(col, root, "FX_Wilson_UpperHalo", _create_lathe_mesh("FX_WilsonHalo_Mesh", mats["wilson_ring"], dome_prof, 64, 0.050, 4.3), c0, vis=[(1974, 2067)])
    dust = _link_obj(col, root, "FX_Desert_DustRing", _create_lathe_mesh("FX_DesertDust_Mesh", mats.get("dust_ring", mats["wilson_ring"]), dust_prof, 64, 0.055, 6.1), (0.0, 180.0, -215.0), vis=[(1982, 2067)])
    for f in sorted({*range(1965, 2067, 4), 1982, 2067}):
        rf = C.fireball_radius_at(f) * 0.72; rc, dt, ub = 0.84 * rf, f - 1965.0, clamp((f - 1966.0) / 96.0, 0.0, 1.0)
        _kf(core, f, scale=(rc, rc, rc), rotation_euler=(0.004 * dt, 0.003 * dt, 0.008 * dt))
        _kf(aura, f, scale=(1.16 * rc, 1.16 * rc, 1.16 * rc), rotation_euler=(0.0, 0.0, -0.005 * dt))
        for bi, (bo, az, el, d_m, r_m) in enumerate(billows):
            dist, ce, se, rb = rc * d_m * (0.94 + 0.14 * ub), math.cos(el), math.sin(el), rc * r_m * (0.86 + 0.24 * ub)
            _kf(bo, f, location=(c0[0] + dist * ce * math.cos(az), c0[1] + dist * ce * math.sin(az), c0[2] + dist * se + 0.14 * ub * rc), scale=(rb, rb, rb), rotation_euler=(0.008 * dt + bi * 0.5, -0.006 * dt + bi * 0.3, 0.010 * dt))
        uw = clamp((f - 1972.0) / 85.0, 0.0, 1.0); rw = lerp(0.88, 4.80, uw ** 0.74)
        _kf(wc, f, scale=(rw, rw, lerp(0.22, 0.62, uw)), rotation_euler=(0.0, 0.0, 0.45 * uw))
        _kf(dome, f, scale=(rw * 1.02, rw * 1.02, lerp(0.45, 1.48, uw)), rotation_euler=(0.0, 0.0, -0.35 * uw))
        if f >= 1982:
            ud = clamp((f - 1982.0) / 85.0, 0.0, 1.0); rd = lerp(32.0, 285.0, ud ** 0.72)
            _kf(dust, f, location=(0.0, 180.0, lerp(-215.0, -192.0, ud)), scale=(rd, rd, lerp(110.0, 210.0, ud)), rotation_euler=(0.0, 0.0, 0.25 * ud))

def build_atomic_and_vfx(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Assemble all Beat-3 atomic fission, Beat-5 X-ray/fusion star, and Beat-6 Trinity cauliflower blast VFX."""
    _build_fission_cascade(col, root, mats)
    _build_xray_race_and_fusion(col, root, mats)
    _build_midair_fireball_and_wilson(col, root, mats)
