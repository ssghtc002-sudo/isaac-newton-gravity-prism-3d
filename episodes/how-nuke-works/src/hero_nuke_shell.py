"""hero_nuke_shell.py — V5 B61-12/Mk-6 Supersonic Cutaway Shell, Pressure Seams & Steel Shrapnel (<= 345 lines)."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import keyframe_visibility

CUT_START_DEG, CUT_END_DEG = -156.0, -24.0
VIS_SHELL = [(1, 1969), (2068, C.TOTAL_FRAMES)]
VIS_DOOR = [(1, 236), (1810, 1969), (2068, C.TOTAL_FRAMES)]
VIS_SEAMS, VIS_SHARDS = [(1873, 1969)], [(1970, 2056)]
GROOVE_ZS = (-0.82, -0.32, 0.25, 0.68)
FLANGE_ZS = (-1.58, -1.14, -0.05, 0.25, 1.03)

def _profile_radius(z: float) -> float:
    """Multi-station supersonic B61-12 profile: ogive nose (-1.86..-1.14), waisted body, tapered tail."""
    if z < -1.86:
        return 0.012
    if z < -1.14:
        u = max(0.0, min(1.0, (z + 1.86) / 0.72))
        return 0.014 + (C.BOMB_MAX_R - 0.014) * (max(0.0, math.sin(u * math.pi * 0.5)) ** 0.85)
    if z <= 1.04:
        u = (z + 1.14) / 2.18
        return C.BOMB_MAX_R - 0.028 * (u ** 1.65) + 0.005 * math.sin(u * math.pi * 2.0)
    return 0.452 * (1.0 - 0.525 * (((z - 1.04) / 0.68) ** 1.15)) if z <= 1.72 else 0.215

def _shell_radius(z: float) -> float:
    r = _profile_radius(z)
    return r - 0.0045 if any(abs(z - gz) <= 0.0035 for gz in GROOVE_ZS) else r

def _shell_z_stations(z0: float, z1: float, n: int) -> list[float]:
    zs = [z0 + (z1 - z0) * (i / n) for i in range(n + 1)]
    for gz in GROOVE_ZS:
        if z0 + 0.02 < gz < z1 - 0.02:
            zs.extend((gz - 0.007, gz - 0.003, gz + 0.003, gz + 0.007))
    return sorted({round(v, 5) for v in zs})

def _xform_verts(verts: Any, pos: tuple[float, float, float], mi: int, scale: tuple[float, float, float] = (1.0, 1.0, 1.0), basis: Any = None) -> None:
    sx, sy, sz, (px, py, pz) = *scale, pos
    for v in verts:
        x, y, z = v.co.x * sx, v.co.y * sy, v.co.z * sz
        if basis is None:
            v.co = (px + x, py + y, pz + z)
        else:
            u, w, d = basis
            v.co = (px + x * u[0] + y * w[0] + z * d[0], py + x * u[1] + y * w[1] + z * d[1], pz + x * u[2] + y * w[2] + z * d[2])
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mi

def _add_cone(bm: Any, r1: float, r2: float, dep: float, segs: int, pos: tuple[float, float, float], mi: int, basis: Any = None) -> None:
    import bmesh  # type: ignore[import-not-found]
    _xform_verts(bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=dep)["verts"], pos, mi, basis=basis)

def _add_box(bm: Any, size: tuple[float, float, float], pos: tuple[float, float, float], mi: int, basis: Any = None) -> None:
    import bmesh  # type: ignore[import-not-found]
    _xform_verts(bmesh.ops.create_cube(bm, size=1.0)["verts"], pos, mi, scale=size, basis=basis)

def _loft_rings(bm: Any, rings: list[list[Any]], mi: int, cap_mi: int | None = None) -> None:
    n, cm = len(rings[0]), (mi if cap_mi is None else cap_mi)
    for i in range(len(rings) - 1):
        for k in range(n):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k])).material_index = mi
    bm.faces.new(list(reversed(rings[0]))).material_index = cm
    bm.faces.new(rings[-1]).material_index = cm

def _stitch_shell_grid(bm: Any, og: list[list[Any]], ig: list[list[Any]], full: bool = False) -> None:
    """Stitch solid-walled `(og, ig)` grids (0=outer, 1=inner, 2=cut/fractured edge walls)."""
    nz, n_ang = len(og) - 1, len(og[0])
    segs = n_ang if full else n_ang - 1
    for iz in range(nz):
        for j in range(segs):
            jn = (j + 1) % n_ang if full else j + 1
            bm.faces.new((og[iz][j], og[iz][jn], og[iz + 1][jn], og[iz + 1][j])).material_index = 0
            bm.faces.new((ig[iz][jn], ig[iz][j], ig[iz + 1][j], ig[iz + 1][jn])).material_index = 1
    for j in range(segs):
        jn = (j + 1) % n_ang if full else j + 1
        bm.faces.new((og[0][jn], og[0][j], ig[0][j], ig[0][jn])).material_index = 2
        bm.faces.new((og[-1][j], og[-1][jn], ig[-1][jn], ig[-1][j])).material_index = 2
    if not full:
        for iz in range(nz):
            bm.faces.new((ig[iz][0], og[iz][0], og[iz + 1][0], ig[iz + 1][0])).material_index = 2
            bm.faces.new((og[iz][-1], ig[iz][-1], ig[iz + 1][-1], og[iz + 1][-1])).material_index = 2

def _key_glow(mat: Any, keys: tuple[tuple[int, float], ...]) -> None:
    if v_glow := mat.node_tree.nodes.get("GlowStrength"):
        for f, val in keys:
            v_glow.outputs[0].default_value = val
            v_glow.outputs[0].keyframe_insert("default_value", frame=f)

def _finish_bm(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any, vis: list[tuple[int, int]] | None = VIS_SHELL, smooth_mats: tuple[int, ...] = ()) -> Any:
    """Append materials BEFORE bm.to_mesh(mesh), recalc normals, link, and keyframe visibility."""
    import bmesh, bpy  # type: ignore[import-not-found]
    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = p.material_index in smooth_mats
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent; col.objects.link(obj)
    if vis is not None:
        keyframe_visibility(obj, vis, total_frames=C.TOTAL_FRAMES)
    return obj

def _build_revolved_arc_shell(
    name: str, z_vals: list[float], r_out_fn: Any, wall: float, deg_start: float, deg_end: float, segs: int,
    mat_outer: Any, mat_inner: Any, mat_cut: Any, col: Any, parent: Any, vis: list[tuple[int, int]] | None = VIS_SHELL,
) -> Any:
    import bmesh  # type: ignore[import-not-found]
    bm, a0, a1, full = bmesh.new(), math.radians(deg_start), math.radians(deg_end), abs(deg_end - deg_start) >= 359.5
    ang_cs = [(math.cos(a0 + (a1 - a0) * j / segs), math.sin(a0 + (a1 - a0) * j / segs)) for j in range(segs if full else segs + 1)]
    og = [[bm.verts.new((r_out_fn(z) * ca, r_out_fn(z) * sa, z)) for ca, sa in ang_cs] for z in z_vals]
    ig = [[bm.verts.new((max(0.014, (_profile_radius(z) if r_out_fn is _shell_radius else r_out_fn(z)) - wall) * ca, max(0.014, (_profile_radius(z) if r_out_fn is _shell_radius else r_out_fn(z)) - wall) * sa, z)) for ca, sa in ang_cs] for z in z_vals]
    _stitch_shell_grid(bm, og, ig, full=full)
    return _finish_bm(name, bm, [mat_outer, mat_inner, mat_cut], col, parent, vis, smooth_mats=(0, 1))

def _add_tube(bm: Any, pts: list[tuple[float, float, float]], r: float, segs: int, mat_idx: int) -> None:
    from mathutils import Vector  # type: ignore[import-not-found]
    vp, rings = [Vector(p) for p in pts], []
    for i, p in enumerate(vp):
        t = (vp[min(len(vp) - 1, i + 1)] - vp[max(0, i - 1)]).normalized()
        u = t.cross(Vector((0.0, 1.0, 0.0)) if abs(t.y) < 0.85 else Vector((1.0, 0.0, 0.0))).normalized()
        v = t.cross(u).normalized()
        rings.append([bm.verts.new(tuple(p + (u * math.cos(a) + v * math.sin(a)) * r)) for a in (math.tau * k / segs for k in range(segs))])
    _loft_rings(bm, rings, mat_idx)

def _in_arc(b_deg: float, d0: float, d1: float) -> bool:
    return abs(d1 - d0) >= 359.5 or (d0 + 3.5 <= b_deg <= d1 - 3.5) or (d1 > 180.0 and (b_deg >= d0 + 3.5 or b_deg + 360.0 <= d1 - 3.5))

def _build_flanges_and_rivets(col: Any, body: Any, door_pivot: Any, mats: dict[str, Any]) -> None:
    """Circumferential structural flanges with hex bolts + flush panel-seam rivet bands."""
    import bmesh  # type: ignore[import-not-found]
    m_ti = mats.get("titanium_rib", mats["cutaway_edge"])
    for tag, parent, d0, d1, segs, vis in (("Body", body, CUT_END_DEG, CUT_START_DEG + 360.0, 48, VIS_SHELL), ("Door", door_pivot, CUT_START_DEG, CUT_END_DEG, 28, VIS_DOOR)):
        bm, a0, a1 = bmesh.new(), math.radians(d0), math.radians(d1)
        for zf in FLANGE_ZS:
            rb = _profile_radius(zf)
            r_in, r_out, hz = rb - 0.006, rb + 0.018, 0.020
            prof = ((r_in, zf - hz), (r_out, zf - hz), (r_out, zf + hz), (r_in, zf + hz))
            _loft_rings(bm, [[bm.verts.new((rad * math.cos(a0 + (a1 - a0) * j / segs), rad * math.sin(a0 + (a1 - a0) * j / segs), zz)) for rad, zz in prof] for j in range(segs + 1)], 0, cap_mi=1)
            for bd in (-180.0 + 15.0 * bi for bi in range(24)):
                if _in_arc(bd, d0, d1):
                    ca, sa = math.cos(math.radians(bd)), math.sin(math.radians(bd))
                    _add_cone(bm, 0.0095, 0.0085, 0.012, 6, ((r_out + 0.004) * ca, (r_out + 0.004) * sa, zf), 0, ((-sa, ca, 0.0), (0.0, 0.0, 1.0), (ca, sa, 0.0)))
        for zr in (-1.36, -0.85, -0.79, -0.35, -0.29, 0.22, 0.28, 0.65, 0.71):
            rr = _profile_radius(zr) + 0.001
            for bd in (-180.0 + 11.25 * ri for ri in range(32)):
                if _in_arc(bd, d0, d1):
                    ca, sa = math.cos(math.radians(bd)), math.sin(math.radians(bd))
                    _add_cone(bm, 0.0055, 0.0038, 0.0036, 6, (rr * ca, rr * sa, zr), 2, ((-sa, ca, 0.0), (0.0, 0.0, 1.0), (ca, sa, 0.0)))
        _finish_bm(f"Hero_FlangesRivets_{tag}", bm, [mats["hardware"], mats["cutaway_edge"], m_ti], col, parent, vis)

def _build_exterior_details(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """Dorsal +Y cable raceway spine, 2 forged +X hoist suspension lugs, and 4 angled B61-12 spin-rocket nozzles."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    m_ti = mats.get("titanium_rib", mats["cutaway_edge"])
    bm, rows = bmesh.new(), []
    for z in (-1.28, -1.16, -0.92, -0.58, -0.24, 0.12, 0.48, 0.84, 1.02, 1.12):
        amp = 0.0 if z in (-1.28, 1.12) else (0.55 if z in (-1.16, 1.02) else 1.0)
        ro, wb, wt, h = _profile_radius(z), 0.044 * max(amp, 0.15), 0.026 * max(amp, 0.12), 0.036 * amp
        rows.append([bm.verts.new(p) for p in ((-wb, ro - 0.008, z), (-wt, ro + h, z), (wt, ro + h, z), (wb, ro - 0.008, z))])
    _loft_rings(bm, rows, 0)
    for zc in (-0.92, -0.52, -0.12, 0.28, 0.68, 0.96):
        _add_box(bm, (0.098, 0.044, 0.022), (0.0, _profile_radius(zc) + 0.018, zc), 1)
    _finish_bm("Hero_Dorsal_Raceway", bm, [mats["casing"], mats["hardware"]], col, root, VIS_SHELL)
    bm = bmesh.new()
    for zl in (-0.26, 0.28):
        ro = _profile_radius(zl)
        _add_box(bm, (0.026, 0.072, 0.145), (ro + 0.004, 0.0, zl), 1)
        _loft_rings(bm, [[bm.verts.new((ro + 0.012 + (0.048 + dx) * math.cos(a), dy, zl + (0.048 + dx) * math.sin(a))) for dx, dy in ((-0.010, -0.011), (0.010, -0.011), (0.010, 0.011), (-0.010, 0.011))] for a in (math.radians(-100.0 + 200.0 * s / 14) for s in range(15))], 0)
    _finish_bm("Hero_Hoist_Lugs", bm, [mats["hardware"], m_ti], col, root, VIS_SHELL)
    bm, z_sr, r_sr = bmesh.new(), 1.18, _profile_radius(1.18)
    for deg in (45.0, 135.0, 225.0, 315.0):
        rx, ry = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        d = Vector((0.56 * rx - 0.77 * ry, 0.56 * ry + 0.77 * rx, 0.30)).normalized()
        u = Vector((-d.y, d.x, 0.0)).normalized()
        w, bx, by = d.cross(u), (r_sr - 0.008) * rx, (r_sr - 0.008) * ry
        for r1, r2, dep, off, mi in ((0.036, 0.032, 0.022, 0.004, 0), (0.019, 0.031, 0.056, 0.026, 1), (0.014, 0.024, 0.051, 0.029, 2)):
            _add_cone(bm, r1, r2, dep, 14, (bx + off * d.x, by + off * d.y, z_sr + off * d.z), mi, (tuple(u), tuple(w), tuple(d)))
    _finish_bm("Hero_Spin_Rockets", bm, [mats["hardware"], m_ti, mats["tungsten"]], col, root, VIS_SHELL, smooth_mats=(0, 1, 2))

def _build_nose_and_avionics_bay(col: Any, root: Any, door_pivot: Any, mats: dict[str, Any]) -> None:
    """Ogive nose tip, radar probe, split altimeter windows, and open Nose Avionics & Krytron Firing-Set Bay."""
    import bmesh  # type: ignore[import-not-found]
    m_ti, m_pcb, m_cab = mats.get("titanium_rib", mats["cutaway_edge"]), mats.get("avionics_pcb", mats["hardware"]), mats.get("cable_jacket", mats["copper"])
    _build_revolved_arc_shell("Hero_Bomb_NoseCap", [-1.86 + 0.26 * (i / 10) for i in range(11)], _profile_radius, 0.018, 0.0, 360.0, 48, mats["casing"], mats["hardware"], mats["cutaway_edge"], col, root, VIS_SHELL)
    bm = bmesh.new()
    _add_cone(bm, 0.006, 0.024, 0.11, 24, (0.0, 0.0, -1.91), 0)
    _add_cone(bm, 0.036, 0.044, 0.035, 24, (0.0, 0.0, -1.85), 1)
    _finish_bm("Hero_Nose_Probe", bm, [mats["brass"], mats["hardware"]], col, root, VIS_SHELL, smooth_mats=(0, 1))
    r_alt = _profile_radius(C.ALTIMETER_Z) + 0.004
    for tag, parent, vis, on_door in (("Body", root, VIS_SHELL, False), ("Door", door_pivot, VIS_DOOR, True)):
        bm = bmesh.new()
        for deg in (-150.0 + i * 60.0 for i in range(6)):
            if (CUT_START_DEG <= deg <= CUT_END_DEG) == on_door:
                ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
                basis = ((-sa, ca, 0.0), (ca, sa, 0.0), (0.0, 0.0, 1.0))
                _add_box(bm, (0.088, 0.010, 0.036), (r_alt * ca, r_alt * sa, C.ALTIMETER_Z), 1, basis)
                _add_box(bm, (0.072, 0.014, 0.024), (r_alt * ca, r_alt * sa, C.ALTIMETER_Z), 0, basis)
        _finish_bm(f"Hero_Altimeter_{tag}", bm, [mats["altimeter_red"], mats["hardware"]], col, parent, vis) if len(bm.verts) else bm.free()
    _key_glow(mats["altimeter_red"], ((1, 1.0), (118, 1.2), (128, 48.0), (138, 8.0), (146, 52.0), (170, 2.0), (2100, 1.0)))
    bm = bmesh.new()
    for rad, zc in ((0.448, -1.16), (0.295, -1.55)):
        _add_cone(bm, rad, rad, 0.018, 32, (0.0, 0.0, zc), 0)
    for sx in (-0.21, 0.21):
        _add_box(bm, (0.022, 0.14, 0.37), (sx, 0.05, -1.355), 0)
    for cx, cy in ((-0.135, 0.055), (0.0, 0.085), (0.135, 0.055)):
        for r1, r2, dep, zc, mi in ((0.042, 0.042, 0.255, -1.39, 0), (0.046, 0.046, 0.018, -1.46, 2), (0.046, 0.046, 0.018, -1.32, 2), (0.038, 0.036, 0.024, -1.255, 1), (0.012, 0.010, 0.026, -1.232, 1)):
            _add_cone(bm, r1, r2, dep, 18, (cx, cy, zc), mi)
    ct, st = math.cos(math.radians(15.0)), math.sin(math.radians(15.0))
    pcb_b = ((1.0, 0.0, 0.0), (0.0, ct, st), (0.0, -st, ct))
    for px, py, pz, sx, sy, sz, mi in ((0.0, 0.0, 0.0, 0.285, 0.009, 0.165, 3), (-0.075, -0.008, 0.025, 0.055, 0.010, 0.045, 4), (0.015, -0.008, -0.020, 0.068, 0.010, 0.052, 4), (0.095, -0.008, 0.018, 0.042, 0.010, 0.038, 4), (0.0, -0.007, -0.068, 0.220, 0.008, 0.014, 1)):
        _add_box(bm, (sx, sy, sz), (px, -0.105 + py * ct - pz * st, -1.395 + py * st + pz * ct), mi, pcb_b)
    for i, lx in enumerate((-0.11, -0.085, 0.085, 0.11)):
        _xform_verts(bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0085)["verts"], (lx, -0.105 - 0.011 * ct - 0.062 * st, -1.395 - 0.011 * st + 0.062 * ct), 5 if i < 2 else 6)
    _finish_bm("Hero_Nose_AvionicsBay", bm, [m_ti, mats["brass"], mats["hardware"], m_pcb, mats["tungsten"], mats["initiator"], mats["spark_plug"]], col, root, VIS_SHELL, smooth_mats=(0, 1, 5, 6))
    bm_c = bmesh.new()
    for sgn in (-1.0, 1.0):
        for cp_raw in (((0.145, 0.045, -1.23), (0.23, 0.02, -1.16), (0.31, 0.04, -1.05), (0.36, 0.06, -0.92)), ((0.125, 0.065, -1.23), (0.26, 0.13, -1.16), (0.34, 0.16, -1.04), (0.36, 0.18, -0.90)), ((0.018, 0.085, -1.23), (0.16, 0.24, -1.16), (0.24, 0.29, -1.04), (0.26, 0.30, -0.90))):
            cp = [(sgn * p[0], p[1], p[2]) for p in cp_raw]
            pts = [tuple(((1 - t) ** 3) * cp[0][k] + 3 * ((1 - t) ** 2) * t * cp[1][k] + 3 * (1 - t) * (t ** 2) * cp[2][k] + (t ** 3) * cp[3][k] for k in range(3)) for t in (i / 10 for i in range(11))]
            _add_tube(bm_c, pts, 0.0085, 8, 0)
            _add_cone(bm_c, 0.017, 0.015, 0.024, 10, (pts[3][0], pts[3][1], -1.16), 1)
    _finish_bm("Hero_Avionics_Cables", bm_c, [m_cab, mats["brass"]], col, root, VIS_SHELL, smooth_mats=(0, 1))

def _build_tail_kit_and_seams(col: Any, root: Any, door_pivot: Any, mats: dict[str, Any]) -> None:
    """Guided Tail Kit, curved 3D brand stencil, stripes, and Beat-6 circumferential + 4 longitudinal seams."""
    import bmesh, bpy  # type: ignore[import-not-found]
    m_ti = mats.get("titanium_rib", mats["cutaway_edge"])
    _build_revolved_arc_shell("Hero_Bomb_TailCone", [1.04 + 0.68 * (i / 14) for i in range(15)], _profile_radius, 0.018, 0.0, 360.0, 48, mats["casing"], mats["hardware"], mats["cutaway_edge"], col, root, VIS_SHELL)
    bm = bmesh.new()
    for i in range(4):
        ca, sa = math.cos(math.radians(45.0 + i * 90.0)), math.sin(math.radians(45.0 + i * 90.0))
        rp, tp = ((0.422, 1.18, 0.003), (0.336, 1.44, 0.016), (0.248, 1.67, 0.003)), ((0.535, 1.46, 0.002), (0.535, 1.59, 0.011), (0.535, 1.70, 0.002))
        rr = [bm.verts.new((r * ca - t * sa, r * sa + t * ca, z)) for r, z, t in rp] + [bm.verts.new((r * ca + t * sa, r * sa - t * ca, z)) for r, z, t in reversed(rp)]
        tr = [bm.verts.new((r * ca - t * sa, r * sa + t * ca, z)) for r, z, t in tp] + [bm.verts.new((r * ca + t * sa, r * sa - t * ca, z)) for r, z, t in reversed(tp)]
        _loft_rings(bm, [rr, tr], 0)
        basis = ((-sa, ca, 0.0), (0.0, 0.0, 1.0), (ca, sa, 0.0))
        _add_cone(bm, 0.034, 0.030, 0.045, 14, (0.315 * ca, 0.315 * sa, 1.45), 1, basis)
        _add_cone(bm, 0.020, 0.019, 0.145, 14, (0.320 * ca, 0.320 * sa, 1.45), 2, basis)
        gc, gs, r_g0 = math.cos(math.radians(i * 90.0)), math.sin(math.radians(i * 90.0)), _profile_radius(1.28) - 0.010
        _add_tube(bm, [(r_g0 * gc, r_g0 * gs, 1.28), (0.538 * gc, 0.538 * gs, 1.50)], 0.012, 6, 1)
    _finish_bm("Hero_Tail_Fins", bm, [mats["casing"], mats["hardware"], m_ti], col, root, VIS_SHELL, smooth_mats=(2,))
    r_map = {1.48: 0.536, 1.50: 0.550, 1.54: 0.556, 1.68: 0.556, 1.72: 0.550, 1.74: 0.538}
    ring = _build_revolved_arc_shell("Hero_Tail_ShroudRing", list(r_map), lambda z: r_map[z], 0.016, 0.0, 360.0, 48, mats["casing"], mats["hardware"], mats["cutaway_edge"], col, root, VIS_SHELL)
    curve = bpy.data.curves.new("Hero_Diegetic_Brand", type="FONT")
    curve.body, curve.align_x, curve.align_y, curve.size, curve.extrude, curve.resolution_u = "GOYAL S MO\nTEST-01", "CENTER", "CENTER", 0.068, 0.0, 8
    curve.materials.append(mats["stencil_white"])
    t_obj = bpy.data.objects.new("Hero_Diegetic_Brand", curve)
    t_obj.location, t_obj.rotation_euler, t_obj.parent = (0.0, -0.60, 1.61), (math.radians(90.0), 0.0, 0.0), root
    sw, sol = t_obj.modifiers.new("CurveWrap", "SHRINKWRAP"), t_obj.modifiers.new("StencilDepth", "SOLIDIFY")
    sw.target, sw.wrap_method, sw.use_project_z, sw.use_negative_direction, sw.use_positive_direction, sw.offset = ring, "PROJECT", True, True, False, 0.003
    sol.thickness, sol.offset = 0.004, 0.0
    col.objects.link(t_obj); keyframe_visibility(t_obj, VIS_SHELL, total_frames=C.TOTAL_FRAMES)
    bm_p = bmesh.new()
    for r1, r2, dep, zc, mi in ((0.218, 0.196, 0.085, 1.745, 0), (0.165, 0.158, 0.025, 1.788, 1), (0.045, 0.032, 0.036, 1.805, 2)):
        _add_cone(bm_p, r1, r2, dep, 32, (0.0, 0.0, zc), mi)
    _finish_bm("Hero_Parachute_Cap", bm_p, [mats["hardware"], mats["tungsten"], m_ti], col, root, VIS_SHELL, smooth_mats=(0, 1, 2))
    for tag, par, d0, d1, segs, vis in (("0B", root, CUT_END_DEG, CUT_START_DEG + 360.0, 48, VIS_SHELL), ("0D", door_pivot, CUT_START_DEG, CUT_END_DEG, 28, VIS_DOOR)):
        _build_revolved_arc_shell(f"Hero_HazardStripe_{tag}", [-1.25, -1.19], lambda z: _profile_radius(z) + 0.003, 0.005, d0, d1, segs, mats["hazard_yellow"], mats["hazard_yellow"], mats["hazard_yellow"], col, par, vis)
    _build_revolved_arc_shell("Hero_HazardStripe_1", [1.07, 1.13], lambda z: _profile_radius(z) + 0.003, 0.005, 0.0, 360.0, 48, mats["hazard_yellow"], mats["hazard_yellow"], mats["hazard_yellow"], col, root, VIS_SHELL)
    # Pressurized Beat-6 fusion seams (3 flange-clearing circumferential rings + 4 longitudinal fracture strips)
    for idx, z in enumerate((-1.14, -0.05, 1.04)):
        _build_revolved_arc_shell(f"Hero_PlasmaSeam_{idx}", [z - 0.0085, z + 0.0085], lambda zz: _profile_radius(zz) + 0.0215, 0.016, 0.0, 360.0, 48, mats["seam_glow"], mats["seam_glow"], mats["seam_glow"], col, root, VIS_SEAMS)
    zs_s = sorted({round(v, 5) for v in ([-1.54 + 2.58 * (i / 42) for i in range(43)] + [max(-1.54, min(1.04, zf + d)) for zf in FLANGE_ZS[1:] for d in (-0.028, -0.022, 0.022, 0.028)])})
    bm_s = bmesh.new()
    for idx, deg in enumerate((-156.0, -90.0, -24.0, 90.0)):
        rings = []
        for z in zs_s:
            jag = 0.55 * math.sin(z * 11.7 + idx * 1.9) + 0.28 * math.cos(z * 23.3 - idx * 1.3)
            hw = (1.15 + 0.30 * math.sin(z * 8.1 + idx)) * (0.42 + 0.58 * math.sin(max(0.0, min(1.0, (z + 1.54) / 2.58)) * math.pi))
            al, ar, rb = math.radians(deg + jag - hw), math.radians(deg + jag + hw), _profile_radius(z)
            ro, ri = rb + (0.042 if (deg == 90.0 and -1.24 <= z <= 1.08) else (0.0215 if any(abs(z - zf) <= 0.024 for zf in FLANGE_ZS[1:]) else 0.0085)), rb - 0.004
            rings.append([bm_s.verts.new(p) for p in ((ri * math.cos(al), ri * math.sin(al), z), (ro * math.cos(al), ro * math.sin(al), z), (ro * math.cos(ar), ro * math.sin(ar), z), (ri * math.cos(ar), ri * math.sin(ar), z))])
        _loft_rings(bm_s, rings, 0)
    _finish_bm("Hero_PlasmaSeam_Long", bm_s, [mats["seam_glow"]], col, root, VIS_SEAMS)
    _key_glow(mats["seam_glow"], ((1, 0.0), (1872, 0.0), (1906, 18.0), (1940, 58.0), (1969, 120.0), (1972, 0.0)))

def _build_shrapnel_shards(col: Any, root: Any, mats: dict[str, Any]) -> None:
    """24 curved, beveled, solid-walled incandescent fractured steel shrapnel plates blasting at f=1970..2056."""
    import bmesh  # type: ignore[import-not-found]
    m_hot, nz, na = mats.get("shrapnel_hot"), 3, 4
    mat_list = [mats["casing"], mats["hardware"], m_hot if m_hot is not None else mats["fireball"]]
    for bi, (zb0, zb1) in enumerate(((-1.54, -0.88), (-0.88, -0.22), (-0.22, 0.42), (0.42, 1.12))):
        for si in range(6):
            idx = bi * 6 + si
            d0 = -180.0 + si * 60.0 + (30.0 if bi % 2 else 0.0) + 1.8
            a0, a1, z0, z1 = math.radians(d0), math.radians(d0 + 56.4), zb0 + 0.012, zb1 - 0.012
            ac, zc = 0.5 * (a0 + a1), 0.5 * (z0 + z1)
            rc = _profile_radius(zc)
            p0, bm, og, ig = (rc * math.cos(ac), rc * math.sin(ac), zc), bmesh.new(), [], []
            for iz in range(nz + 1):
                uz, dal, dar = iz / nz, math.radians(3.4 * math.sin(idx * 2.3 + iz * 1.7)), math.radians(3.4 * math.cos(idx * 1.9 + iz * 2.1))
                row_o, row_i = [], []
                for ia in range(na + 1):
                    ua = ia / na
                    zz = (z0 + 0.032 * math.sin(idx * 3.1 + ia * 1.6)) * (1.0 - uz) + (z1 + 0.032 * math.cos(idx * 2.7 + ia * 1.8)) * uz
                    aa = (a0 + dal) * (1.0 - ua) + (a1 + dar) * ua
                    ro, ri, ca, sa = _profile_radius(zz), max(0.020, _profile_radius(zz) - 0.020), math.cos(aa), math.sin(aa)
                    row_o.append(bm.verts.new((ro * ca - p0[0], ro * sa - p0[1], zz - p0[2])))
                    row_i.append(bm.verts.new((ri * ca - p0[0], ri * sa - p0[1], zz - p0[2])))
                og.append(row_o); ig.append(row_i)
            _stitch_shell_grid(bm, og, ig, full=False)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            rim = [e for e in bm.edges if len(e.link_faces) == 2 and (e.link_faces[0].material_index != e.link_faces[1].material_index or (e.link_faces[0].material_index == 2 and e.calc_face_angle(0.0) > 0.7))]
            if rim:
                for bf in bmesh.ops.bevel(bm, geom=rim, offset=0.004, segments=2, affect="EDGES", clamp_overlap=True).get("faces", ()):
                    bf.material_index = 2
            obj = _finish_bm(f"Hero_Shell_Shard_{idx:02d}", bm, mat_list, col, root, VIS_SHARDS, smooth_mats=(0, 1))
            a_dir, dz_r = ac + math.radians(7.0 * math.sin(idx * 2.9)), (zc + 0.18) * 0.72 + 0.18 * math.sin(idx * 3.7)
            dx, dy = math.cos(a_dir), math.sin(a_dir)
            dl, dist = math.hypot(dx, dy, dz_r) or 1.0, 3.55 + 0.85 * (0.5 + 0.5 * math.sin(idx * 1.73 + 0.4))
            ux, uy, uz_v = dx / dl, dy / dl, dz_r / dl
            wx, wy, wz = (10.5 + 7.5 * math.sin(idx * 2.1)) * (1.0 if idx % 2 else -1.0), (9.0 + 6.5 * math.cos(idx * 1.7)) * (-1.0 if (idx // 2) % 2 else 1.0), 7.5 + 5.5 * math.sin(idx * 3.3)
            for f in (1970, 1972, 1975, 1980, 1988, 1998, 2012, 2028, 2042, 2056):
                s = ((f - 1970.0) / 86.0) ** 0.68
                obj.location, obj.rotation_euler = (p0[0] + ux * dist * s, p0[1] + uy * dist * s, p0[2] + uz_v * dist * s), (wx * s, wy * s, wz * s)
                obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)

def build_nuke_shell(col: Any, root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build complete sculpted B61-12/Mk-6 vertical bomb shell, nose avionics bay, cutaway door & shrapnel."""
    import bpy  # type: ignore[import-not-found]
    z_mid = _shell_z_stations(-1.60, 1.04, 28)
    body = _build_revolved_arc_shell("Hero_Bomb_MainBody", z_mid, _shell_radius, 0.016, CUT_END_DEG, CUT_START_DEG + 360.0, 48, mats["casing"], mats["hohlraum"], mats["cutaway_edge"], col, root, VIS_SHELL)
    door_pivot = bpy.data.objects.new("Hero_CutawayDoor_Pivot", None)
    door_pivot.parent = root; col.objects.link(door_pivot)
    _build_revolved_arc_shell("Hero_Bomb_CutawayDoor", z_mid, _shell_radius, 0.016, CUT_START_DEG, CUT_END_DEG, 28, mats["casing"], mats["hardware"], mats["cutaway_edge"], col, door_pivot, VIS_DOOR)
    door_frames = sorted({1, 144, 146, 238, 240, 242, 1808, 1810, 1812, 1865, 1866, 1868, 2068, C.TOTAL_FRAMES} | set(range(148, 242, 3)) | set(range(1814, 1866, 2)))
    for f in door_frames:
        u = C.cutaway_open_at(f)
        door_pivot.location = (1.65 * u, -0.45 * u, 0.12 * u)
        door_pivot.rotation_euler = (0.0, math.radians(-18.0 * u), math.radians(38.0 * u))
        door_pivot.keyframe_insert("location", frame=f); door_pivot.keyframe_insert("rotation_euler", frame=f)
    _build_flanges_and_rivets(col, body, door_pivot, mats)
    _build_exterior_details(col, root, mats)
    _build_nose_and_avionics_bay(col, root, door_pivot, mats)
    _build_tail_kit_and_seams(col, root, door_pivot, mats)
    _build_shrapnel_shards(col, root, mats)
    return {"body": body, "door_pivot": door_pivot}
