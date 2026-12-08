"""hero_atomic_vfx.py — IMAX Beat-3 Fission, Beat-5 Light-Speed X-Rays & Fusion Star, Beat-6 Volumetric Fireball."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import clamp, keyframe_visibility, lerp, smootherstep, unwrap_euler_xyz

_NEUTRON_PROF = (
    (0.00015, -0.024), (0.0009, -0.014), (0.0021, -0.005),
    (0.0033, 0.0), (0.0028, 0.0020), (0.0015, 0.0031), (0.00015, 0.0035),
)
_STREAK_PROF = ((0.00015, -0.14), (0.0028, -0.09), (0.0050, 0.0), (0.0046, 0.08), (0.00015, 0.14))
_SPARK_PROF = ((0.0002, -0.085), (0.0032, -0.045), (0.0058, 0.0), (0.0045, 0.045), (0.0002, 0.080))


def _finalize_mesh(name: str, mats: tuple[Any, ...], bm: Any) -> Any:
    """Append material slots BEFORE bm.to_mesh(mesh) (Blender 5.3 safe) and smooth-shade."""
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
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
        setattr(obj, prop, val)
        obj.keyframe_insert(prop, frame=frame)


def _align_z_euler(dx: float, dy: float, dz: float, prev: Any = None) -> tuple[float, float, float]:
    from mathutils import Vector  # type: ignore[import-not-found]

    v = Vector((dx, dy, dz))
    if v.length < 1e-8:
        return prev if prev is not None else (0.0, 0.0, 0.0)
    e = v.normalized().to_track_quat("Z", "Y").to_euler()
    cur = (float(e.x), float(e.y), float(e.z))
    return unwrap_euler_xyz(cur, prev) if prev is not None else cur


def _create_nucleus_mesh(name: str, mat_p: Any, mat_n: Any, r_nuc: float = 0.0046) -> Any:
    """Clustered 3D atomic nucleus (13 tightly packed ruby-red protons + chrome-blue neutrons)."""
    import bmesh  # type: ignore[import-not-found]

    bm, g = bmesh.new(), (1.0 + math.sqrt(5.0)) * 0.5
    dirs = (
        (0, 0, 0), (1, g, 0), (-1, g, 0), (1, -g, 0), (-1, -g, 0), (0, 1, g), (0, -1, g),
        (0, 1, -g), (0, -1, -g), (g, 0, 1), (-g, 0, 1), (g, 0, -1), (-g, 0, -1),
    )
    for idx, (dx, dy, dz) in enumerate(dirs):
        off = 0.0 if idx == 0 else r_nuc * 1.45 / (math.hypot(dx, dy, dz) or 1.0)
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r_nuc)
        for v in ret["verts"]:
            v.co = (v.co.x + dx * off, v.co.y + dy * off, v.co.z + dz * off)
            for f in v.link_faces:
                f.material_index = idx % 2
    return _finalize_mesh(name, (mat_p, mat_n), bm)


def _create_sphere_mesh(name: str, mat: Any, radius: float, subdiv: int = 2, displace: float = 0.0) -> Any:
    import bmesh  # type: ignore[import-not-found]

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    if displace > 0.0:
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            n1 = math.sin(x * 7.5 + y * 3.1) * math.cos(y * 8.3 - z * 2.7) * math.sin(z * 6.9 + x * 2.3)
            n2 = 0.45 * math.cos(x * 16.0 - z * 11.0) * math.sin(y * 14.5 + x * 9.0)
            v.co *= 1.0 + displace * (n1 + n2)
    return _finalize_mesh(name, (mat,), bm)


def _create_lathe_mesh(name: str, mat: Any, profile_rz: tuple[tuple[float, float], ...], n_lon: int = 36) -> Any:
    """Open-ended surface of revolution (bottom-to-top profile guarantees outward normals, zero end-caps)."""
    import bmesh  # type: ignore[import-not-found]

    bm = bmesh.new()
    grid = [
        [bm.verts.new((r * math.cos((j / n_lon) * math.tau), r * math.sin((j / n_lon) * math.tau), z)) for j in range(n_lon)]
        for r, z in profile_rz
    ]
    for i in range(len(grid) - 1):
        for j in range(n_lon):
            bm.faces.new((grid[i][j], grid[i][(j + 1) % n_lon], grid[i + 1][(j + 1) % n_lon], grid[i + 1][j]))
    return _finalize_mesh(name, (mat,), bm)


def _create_torus_mesh(
    name: str, mat: Any, major_r: float, minor_r: float, n_maj: int = 36, n_min: int = 12,
    tilts: tuple[tuple[float, float, float], ...] = ((0.0, 0.0, 0.0),),
) -> Any:
    """Build one or more smoothly shaded tilted toroidal rings (energy rings, orbital shells, Wilson ring)."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]

    bm = bmesh.new()
    for rx, ry, rz in tilts:
        rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix()
        rings = []
        for i in range(n_maj):
            ca, sa = math.cos((i / n_maj) * math.tau), math.sin((i / n_maj) * math.tau)
            rings.append([
                bm.verts.new(tuple(rot @ Vector(((major_r + minor_r * math.cos(b)) * ca, (major_r + minor_r * math.cos(b)) * sa, minor_r * math.sin(b)))))
                for b in ((j / n_min) * math.tau for j in range(n_min))
            ])
        for i in range(n_maj):
            for j in range(n_min):
                bm.faces.new((rings[i][j], rings[(i + 1) % n_maj][j], rings[(i + 1) % n_maj][(j + 1) % n_min], rings[i][(j + 1) % n_min]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finalize_mesh(name, (mat,), bm)


def _create_prominence_arc_mesh(name: str, mat: Any, major_r: float = 1.0, minor_r: float = 0.012, arc_deg: float = 215.0) -> Any:
    """Delicate tapered magnetic solar prominence arch (open curved filament loop, zero atom-logo rings)."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    bm, n_maj, n_min, span = bmesh.new(), 30, 8, math.radians(arc_deg)
    pts = [
        Vector((major_r * (0.34 + 0.94 * math.cos(a)), major_r * 0.78 * math.sin(a), major_r * 0.14 * math.sin(2.0 * a)))
        for a in (-0.5 * span + (i / n_maj) * span for i in range(n_maj + 1))
    ]
    rings = []
    for i, p in enumerate(pts):
        tan = (pts[min(i + 1, n_maj)] - pts[max(i - 1, 0)]).normalized()
        nrm = tan.cross(Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))).normalized()
        bnrm, rt = tan.cross(nrm).normalized(), minor_r * (0.14 + 0.86 * math.sin((i / n_maj) * math.pi))
        rings.append([bm.verts.new(tuple(p + (nrm * math.cos(b) + bnrm * math.sin(b)) * rt)) for b in ((j / n_min) * math.tau for j in range(n_min))])
    for i in range(n_maj):
        for j in range(n_min):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % n_min], rings[i + 1][(j + 1) % n_min], rings[i + 1][j]))
    return _finalize_mesh(name, (mat,), bm)


def _build_fission_cascade(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-3 3D plutonium atomic lattice, orbital shells & trajectory-aligned tapered-tail neutron cascade."""
    nuc_mesh = _create_nucleus_mesh("FX_PlutoniumNucleus_Mesh", mats["proton"], mats["neutron_nuc"], 0.0046)
    orb_mesh = _create_torus_mesh("FX_OrbitalShell_Mesh", mats["shockwave_cyan"], 0.0145, 0.00042, 32, 6, ((58.0, 12.0, 0.0), (-54.0, 24.0, 66.0)))
    frag_mesh = _create_sphere_mesh("FX_DaughterFrag_Mesh", mats["daughter"], 0.0072, subdiv=2)
    neut_mesh = _create_lathe_mesh("FX_FastNeutron_Mesh", mats["neutron_fast"], _NEUTRON_PROF, n_lon=14)
    ring_mesh = _create_torus_mesh("FX_FissionEnergyRing_Mesh", mats["energy_ring"], 1.0, 0.048, 32, 8)
    cx, cy, cz = C.STAGE1_CENTER
    nodes_spec = (
        ((0.0, 0.0, 0.0), 780, -1),
        ((-0.036, -0.010, 0.022), 845, 0), ((0.038, -0.008, 0.018), 845, 0), ((0.002, -0.012, -0.036), 845, 0),
        ((-0.068, 0.005, 0.045), 920, 1), ((-0.052, -0.018, -0.008), 920, 1), ((-0.014, 0.012, 0.056), 920, 1),
        ((0.066, 0.006, 0.044), 920, 2), ((0.056, -0.016, -0.012), 920, 2), ((0.018, 0.014, 0.058), 920, 2),
        ((-0.032, 0.008, -0.060), 920, 3), ((0.034, 0.006, -0.058), 920, 3), ((0.000, -0.022, -0.068), 920, 3),
    )

    p_g0 = (cx - 0.072, cy - 0.022, cz - 0.018)
    n0 = _link_obj(col, root, "FX_Neutron_Gen0", neut_mesh, rot=_align_z_euler(cx - p_g0[0], cy - p_g0[1], cz - p_g0[2]), vis=[(742, 780)])
    _kf(n0, 742, location=p_g0)
    _kf(n0, 780, location=(cx, cy, cz))

    for idx, (rel, f_split, p_idx) in enumerate(nodes_spec):
        pos, a0 = (cx + rel[0], cy + rel[1], cz + rel[2]), idx * 0.75
        nuc = _link_obj(col, root, f"FX_Nucleus_{idx:02d}", nuc_mesh, pos, vis=[(695, f_split - 1)], shadow=True)
        _kf(nuc, f_split - 12, scale=(1.0, 1.0, 1.0))
        _kf(nuc, f_split - 2, scale=(1.38, 0.78, 0.85))
        orb = _link_obj(col, root, f"FX_Orbital_{idx:02d}", orb_mesh, pos, vis=[(695, f_split - 1)])
        _kf(orb, 695, rotation_euler=(a0, a0 * 0.6, a0 * 1.1))
        _kf(orb, f_split - 1, rotation_euler=(a0 + 1.4, a0 * 0.6 + 2.1, a0 * 1.1 + 1.8))

        if p_idx >= 0:
            p_rel, p_split, _ = nodes_spec[p_idx]
            p_pos = (cx + p_rel[0], cy + p_rel[1], cz + p_rel[2])
            nt = _link_obj(col, root, f"FX_Neutron_{p_idx:02d}_{idx:02d}", neut_mesh, rot=_align_z_euler(pos[0] - p_pos[0], pos[1] - p_pos[1], pos[2] - p_pos[2]), vis=[(p_split, f_split - 1)])
            _kf(nt, p_split, location=p_pos, scale=(0.9, 0.9, 0.35))
            _kf(nt, min(p_split + 8, f_split - 1), scale=(1.0, 1.0, 1.0))
            _kf(nt, f_split, location=pos)

        for sign in (-1.0, 1.0):
            fg = _link_obj(col, root, f"FX_Frag_{idx:02d}_{'a' if sign < 0 else 'b'}", frag_mesh, vis=[(f_split, 1118)])
            _kf(fg, f_split, location=pos)
            _kf(fg, f_split + 42, location=(pos[0] + sign * 0.026, pos[1] - 0.008, pos[2] + sign * 0.014))

        if idx < 4:
            rg = _link_obj(col, root, f"FX_SplitRing_{idx:02d}", ring_mesh, pos, rot=(math.radians(90.0), 0.0, 0.0), vis=[(f_split, f_split + 52)])
            for df, sc in ((0, 0.006), (26, 0.045), (52, 0.082)):
                _kf(rg, f_split + df, scale=(sc, sc, sc))

    fcore = _link_obj(col, root, "FX_Stage1_FissionBloom", _create_sphere_mesh("FX_S1Bloom_Mesh", mats["fireball"], 1.0, 3, 0.06), C.STAGE1_CENTER, vis=[(975, 1964)])
    for f, r in ((975, 0.015), (1080, 0.135), (1240, 0.245), (1460, 0.310), (1860, 0.360)):
        _kf(fcore, f, scale=(r, r, r))


def _xray_beam_pos(ang: float, z_tgt: float, u: float) -> tuple[float, float, float]:
    """Teller-Ulam X-ray bounce: Stage 1 -> around tungsten baffle -> gold wall -> inward onto Stage 2."""
    if u < 0.28:
        t = u / 0.28
        r, z = lerp(0.19, 0.376, t), lerp(-0.34, -0.02, t)
    elif u < 0.72:
        r, z = 0.376, lerp(-0.02, z_tgt + 0.08, (u - 0.28) / 0.44)
    else:
        t = (u - 0.72) / 0.28
        r, z = lerp(0.376, 0.16, t), lerp(z_tgt + 0.08, z_tgt, t)
    return (r * math.cos(ang), r * math.sin(ang), z)


def _build_xray_race_and_fusion(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-5 domed X-ray wavefronts, 12 gold-wall beams, plasma sheath & 3-layer 100M-deg fusion star."""
    dome_prof = tuple((0.36 * (1.0 - i / 11.0) + 0.004, 0.20 * (1.0 - (1.0 - i / 11.0) ** 2)) for i in range(12))
    dome_mesh = _create_lathe_mesh("FX_XRayDome_Mesh", mats["xray_violet"], dome_prof, n_lon=44)
    for i in range(4):
        f0 = 1460 + i * 18
        w = _link_obj(col, root, f"FX_XRayDome_{i:02d}", dome_mesh, vis=[(f0, f0 + 114)])
        for f in range(f0, f0 + 115, 6):
            u = clamp((f - f0) / 108.0, 0.0, 1.0)
            sc = lerp(0.76, 1.04, math.sin(u * math.pi))
            _kf(w, f, location=(0.0, 0.0, lerp(-0.34, 1.06, u ** 0.72)), scale=(sc, sc, lerp(0.78, 1.24, u)))

    beam_mesh = _create_lathe_mesh("FX_XRayBeam_Mesh", mats["xray_violet"], _STREAK_PROF, n_lon=10)
    for k in range(12):
        ang, z_tgt, f0 = math.radians(-18.0 + k * (216.0 / 11.0)), 0.36 + (k % 6) * 0.105, 1460 + k * 14
        bm_obj, prev_e = _link_obj(col, root, f"FX_XRayBeam_{k:02d}", beam_mesh, vis=[(f0, f0 + 108)]), None
        for f in range(f0, f0 + 109, 4):
            u = clamp((f - f0) / 108.0, 0.0, 1.0)
            p_cur = _xray_beam_pos(ang, z_tgt, u)
            p_a, p_b = _xray_beam_pos(ang, z_tgt, clamp(u - 0.015, 0.0, 1.0)), _xray_beam_pos(ang, z_tgt, clamp(u + 0.015, 0.0, 1.0))
            prev_e = _align_z_euler(p_b[0] - p_a[0], p_b[1] - p_a[1], p_b[2] - p_a[2], prev_e)
            _kf(bm_obj, f, location=p_cur, rotation_euler=prev_e)

    sheath_prof = tuple(
        (1.0 - 0.06 * ((2.0 * i / 11.0 - 1.0) ** 2) + 0.015 * math.sin(i * 1.4), lerp(-0.38, 0.38, i / 11.0))
        for i in range(12)
    )
    sheath = _link_obj(
        col, root, "FX_XRay_PlasmaSheath", _create_lathe_mesh("FX_XRaySheath_Mesh", mats["xray_violet"], sheath_prof, 48),
        C.STAGE2_CENTER, vis=[(1565, 1724)],
    )
    for f in range(1565, 1720, 5):
        u = smootherstep(1565.0, 1715.0, float(f))
        r = lerp(0.38, 0.16, u)
        _kf(sheath, f, scale=(r, r, 1.0), rotation_euler=(0.0, 0.0, 1.6 * u))

    deb = _link_obj(col, root, "FX_OrangeBlastDebris", _create_sphere_mesh("FX_OrangeDebris_Mesh", mats["orange_debris"], 1.0, 4, 0.045), vis=[(1460, 1858)])
    for f in range(1460, 1850, 10):
        z_f = C.debris_front_z_at(f)
        _kf(deb, f, location=(0.0, 0.0, 0.5 * (-0.38 + z_f)), scale=(0.32, 0.32, max(0.08, 0.5 * (z_f + 0.38))))

    h_mesh = _create_sphere_mesh("FX_HydrogenNucleus_Mesh", mats["hydrogen"], 0.019, subdiv=2)
    sx, sy, sz = C.STAGE2_CENTER
    for i in range(10):
        ang0, z_off = (i / 10.0) * math.tau, ((i % 5) - 2) * 0.09
        ho = _link_obj(col, root, f"FX_Hydrogen_{i:02d}", h_mesh, vis=[(1600, 1717)])
        for f in range(1600, 1722, 6):
            u = smootherstep(1600.0, 1716.0, float(f))
            rad, ang = lerp(0.18, 0.008, u), ang0 + 2.4 * u
            _kf(ho, f, location=(sx + rad * math.cos(ang), sy + rad * math.sin(ang), sz + z_off * (1.0 - 0.85 * u)))

    star_mat_cor = mats.get("star_filament", mats["fusion_star"])
    star = _link_obj(col, root, "FX_Stage2_MiniatureStar", _create_sphere_mesh("FX_MinStar_Mesh", mats["fusion_star"], 1.0, 4, 0.015), C.STAGE2_CENTER, vis=[(1710, 1967)])
    halo = _link_obj(col, root, "FX_Stage2_StarCoronaHalo", _create_sphere_mesh("FX_StarHalo_Mesh", star_mat_cor, 1.0, 4, 0.07), C.STAGE2_CENTER, vis=[(1710, 1967)])
    arc_mesh = _create_prominence_arc_mesh("FX_StarProminence_Mesh", star_mat_cor, 1.0, 0.012, 215.0)
    tilts = ((24, 14, 10), (-38, 46, 72), (62, -28, 135), (-18, -64, 205), (48, 35, 268), (-55, -18, 322))
    arcs = [
        _link_obj(col, root, f"FX_StarProminence_{ci:02d}", arc_mesh, C.STAGE2_CENTER, tuple(math.radians(a) for a in tilt), vis=[(1715, 1967)])
        for ci, tilt in enumerate(tilts)
    ]
    for f in range(1710, 1968, 6):
        r = lerp(0.04, 0.34, smootherstep(1710.0, 1765.0, float(f))) + 0.14 * smootherstep(1765.0, 1950.0, float(f))
        _kf(star, f, scale=(r, r, r))
        _kf(halo, f, scale=(r * 1.22, r * 1.22, r * 1.22), rotation_euler=(0.006 * (f - 1710), 0.009 * (f - 1710), 0.004 * (f - 1710)))
        for ci, ar in enumerate(arcs):
            ra = r * (1.06 + 0.05 * (ci % 3))
            _kf(ar, f, scale=(ra, ra, ra))

    spark_mesh = _create_lathe_mesh("FX_FusionSpark_Mesh", mats["energy_ring"], _SPARK_PROF, n_lon=8)
    for i in range(12):
        phi, theta, f0 = math.acos(1.0 - 2.0 * (i + 0.5) / 12.0), i * 2.3999632, 1716 + (i % 4) * 14
        dx, dy, dz = math.sin(phi) * math.cos(theta), math.sin(phi) * math.sin(theta), math.cos(phi)
        sp = _link_obj(col, root, f"FX_FusionSpark_{i:02d}", spark_mesh, rot=_align_z_euler(dx, dy, dz), vis=[(f0, f0 + 58)])
        for f, dist, sc in ((f0, 0.08, 0.5), (f0 + 24, 0.42, 1.15), (f0 + 58, 0.76, 0.35)):
            _kf(sp, f, location=(sx + dx * dist, sy + dy * dist, sz + dz * dist), scale=(sc, sc, sc * 1.35))


def _build_midair_fireball_and_wilson(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Beat-6 Trinity 3-layer volumetric fireball + double-layered Wilson condensation ring & vapor skirt."""
    c0, vol_mat = (0.0, 0.0, -0.18), mats.get("fireball_vol", mats["fireball"])
    core = _link_obj(col, root, "FX_Fireball_Core", _create_sphere_mesh("FX_FireballCore_Mesh", mats["fireball"], 1.0, 4, 0.025), c0, vis=[(1965, 2067)])
    vol = _link_obj(col, root, "FX_Fireball_Volume", _create_sphere_mesh("FX_FireballVol_Mesh", vol_mat, 1.0, 5, 0.065), c0, vis=[(1965, 2067)])
    wc = _link_obj(col, root, "FX_Wilson_CondensationRing", _create_torus_mesh("FX_Wilson_Mesh", mats["wilson_ring"], 1.0, 0.11, 56, 18), c0, vis=[(1972, 2067)])
    skirt_prof = ((1.14, 0.02), (1.02, 0.11), (0.86, 0.23), (0.70, 0.34), (0.56, 0.44))
    halo = _link_obj(col, root, "FX_Wilson_UpperHalo", _create_lathe_mesh("FX_WilsonHalo_Mesh", mats["wilson_ring"], skirt_prof, 48), c0, vis=[(1975, 2067)])

    for f in list(range(1965, 2067, 4)) + [2067]:
        rf = C.fireball_radius_at(f) * 0.72
        rc, rv = 0.62 * rf, 1.05 * rf
        _kf(core, f, scale=(rc, rc, rc))
        _kf(vol, f, scale=(rv, rv, rv), rotation_euler=(0.0, 0.0, 0.008 * (f - 1965)))
        u = clamp((f - 1972.0) / 82.0, 0.0, 1.0)
        rw = lerp(0.75, 5.80, u ** 0.75)
        _kf(wc, f, scale=(rw, rw, lerp(0.28, 1.05, u)))
        _kf(halo, f, scale=(rw * 0.90, rw * 0.90, lerp(0.32, 1.40, u)))


def build_atomic_and_vfx(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Assemble all Beat-3 atomic fission, Beat-5 X-ray/fusion star, and Beat-6 volumetric blast VFX."""
    _build_fission_cascade(col, root, mats)
    _build_xray_race_and_fusion(col, root, mats)
    _build_midair_fireball_and_wilson(col, root, mats)
