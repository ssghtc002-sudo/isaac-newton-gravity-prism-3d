"""hero_nuke_stages.py — V5 High-Poly Machined Stage-1 & Stage-2 Internal Mechanisms (<= 345 lines)."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import keyframe_visibility, lerp, smootherstep

CUT_START_DEG, CUT_END_DEG = -156.0, -24.0
_ARC0, _ARC1 = CUT_END_DEG, CUT_START_DEG + 360.0
_VIS_MAIN = [(1, 1970), (2068, C.TOTAL_FRAMES)]
_TRUSS_AZ = (12.0, 64.0, 116.0, 168.0)


def _kf_node(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...], scale: float = 1.0) -> None:
    """Keyframe a named ShaderNodeValue output on `mat`."""
    v = mat.node_tree.nodes.get(node_name) if mat and mat.use_nodes else None
    if v:
        for f, val in keys:
            v.outputs[0].default_value = val * scale
            v.outputs[0].keyframe_insert("default_value", frame=f)


def _finish_bm(
    name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: str = "non_cut",
    vis: list[tuple[int, int]] | None = _VIS_MAIN, shadow: bool = True,
) -> Any:
    """Attach materials BEFORE `bm.to_mesh`, recalc normals, split sharp >41-deg edges, link & keyframe vis."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth in ("non_cut", "cyl"):
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.76]
        if sharp:
            bmesh.ops.split_edges(bm, edges=sharp)
    bm.to_mesh(mesh)
    bm.free()
    if smooth != "flat":
        for p in mesh.polygons:
            p.use_smooth = True if smooth == "all" else (p.material_index != 2 if smooth == "non_cut" else len(p.vertices) == 4 and p.material_index != 2)
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent, obj.visible_shadow = loc, parent, shadow
    col.objects.link(obj)
    if vis is not None:
        keyframe_visibility(obj, vis, total_frames=C.TOTAL_FRAMES)
    return obj


def _add_tube(bm: Any, pts: list[tuple[float, float, float]], r0: float, r1: float | None = None, segs: int = 8, mat_idx: int = 0) -> None:
    """Sweep a solid capped 3D tube/strut along polyline `pts` (tapered rods & curved wires)."""
    rr1, n, rings = (r0 if r1 is None else r1), len(pts), []
    for i, p in enumerate(pts):
        p0, p1 = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        tx, ty, tz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        tl = math.hypot(tx, ty, tz) or 1.0
        tx, ty, tz = tx / tl, ty / tl, tz / tl
        ax, ay, az = (1.0, 0.0, 0.0) if abs(tz) > 0.9 else (0.0, 0.0, 1.0)
        ux, uy, uz = ty * az - tz * ay, tz * ax - tx * az, tx * ay - ty * ax
        ul = math.hypot(ux, uy, uz) or 1.0
        ux, uy, uz = ux / ul, uy / ul, uz / ul
        vx, vy, vz = ty * uz - tz * uy, tz * ux - tx * uz, tx * uy - ty * ux
        rad = lerp(r0, rr1, i / max(1, n - 1))
        rings.append([bm.verts.new((p[0] + rad * (math.cos(a) * ux + math.sin(a) * vx), p[1] + rad * (math.cos(a) * uy + math.sin(a) * vy), p[2] + rad * (math.cos(a) * uz + math.sin(a) * vz))) for a in (math.tau * s / segs for s in range(segs))])
    for i in range(n - 1):
        for s in range(segs):
            bm.faces.new((rings[i][s], rings[i][(s + 1) % segs], rings[i + 1][(s + 1) % segs], rings[i + 1][s])).material_index = mat_idx
    bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(rings[-1]).material_index = mat_idx


def _add_z_tube(bm: Any, x: float, y: float, z0: float, z1: float, r0: float, r1: float, segs: int, mi: int, sgn: float = 1.0) -> None:
    """Vertical capped frustum/cylinder along Z, auto-mirrored cleanly when `sgn < 0`."""
    za, zb, ra, rb = (z0, z1, r0, r1) if sgn > 0 else (-z1, -z0, r1, r0)
    _add_tube(bm, [(x, y, za), (x, y, zb)], ra, rb, segs, mi)


def _add_revolved_cutaway_bm(
    bm: Any, prof_rz: list[tuple[float, float]], deg_start: float, deg_end: float,
    segs: int = 48, m_side: int | tuple[int, ...] = 0, m_cut: int = 2,
) -> None:
    """Revolve a closed convex `(r, z)` cross-section across `deg_start..deg_end` with flat cutaway caps."""
    full, m = abs(deg_end - deg_start) >= 359.5, len(prof_rz)
    n_ang, a0, a1 = (segs if full else segs + 1), math.radians(deg_start), math.radians(deg_end)
    rings = [[bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in prof_rz] for a in (a0 + (a1 - a0) * (j / segs) for j in range(n_ang))]
    for j in range(segs):
        jn = (j + 1) % n_ang if full else j + 1
        for k in range(m):
            mi = m_side[k] if isinstance(m_side, tuple) else m_side
            bm.faces.new((rings[j][k], rings[jn][k], rings[jn][(k + 1) % m], rings[j][(k + 1) % m])).material_index = mi
    if not full:
        bm.faces.new(list(reversed(rings[0]))).material_index = m_cut
        bm.faces.new(rings[-1]).material_index = m_cut


def _add_cutaway_cyl_bm(
    bm: Any, r_in: float, r_out: float, z0: float, z1: float,
    deg_start: float, deg_end: float, segs: int = 48, m_out: int = 0, m_in: int = 1, m_cut: int = 2,
) -> None:
    """Append a solid hollow cutaway (or full 360-deg) cylinder segment into `bm`."""
    _add_revolved_cutaway_bm(bm, [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1)], deg_start, deg_end, segs, (m_cut, m_out, m_cut, m_in), m_cut)


def _build_cutaway_sphere_shell(
    name: str, r_in: float, r_out: float, deg_start: float, deg_end: float,
    mats_3: list[Any], col: Any, parent: Any, loc: tuple[float, float, float],
    n_lat: int = 28, n_lon: int = 48, lat_span: float = 0.495, faceted: bool = False,
    bevel_w: float = 0.0028, vis: list[tuple[int, int]] | None = _VIS_MAIN, shadow: bool = True,
) -> Any:
    """High-resolution solid hollow cutaway sphere shell with smooth surfaces & crisp cutaway edges."""
    import bmesh  # type: ignore[import-not-found]

    bm, a0, a1 = bmesh.new(), math.radians(deg_start), math.radians(deg_end)
    angs = [a0 + (a1 - a0) * (j / n_lon) for j in range(n_lon + 1)]
    o_grid, i_grid = [], []
    for il in range(n_lat + 1):
        phi = -math.pi * lat_span + (math.pi * 2.0 * lat_span) * (il / n_lat)
        cp, sp = math.cos(phi), math.sin(phi)
        o_grid.append([bm.verts.new((r_out * cp * math.cos(a), r_out * cp * math.sin(a), r_out * sp)) for a in angs])
        i_grid.append([bm.verts.new((r_in * cp * math.cos(a), r_in * cp * math.sin(a), r_in * sp)) for a in angs])
    for il in range(n_lat):
        for j in range(n_lon):
            bm.faces.new((o_grid[il][j], o_grid[il][j + 1], o_grid[il + 1][j + 1], o_grid[il + 1][j])).material_index = 0
            bm.faces.new((i_grid[il][j + 1], i_grid[il][j], i_grid[il + 1][j], i_grid[il + 1][j + 1])).material_index = 1
        bm.faces.new((i_grid[il][0], o_grid[il][0], o_grid[il + 1][0], i_grid[il + 1][0])).material_index = 2
        bm.faces.new((o_grid[il][-1], i_grid[il][-1], i_grid[il + 1][-1], o_grid[il + 1][-1])).material_index = 2
    for j in range(n_lon):
        bm.faces.new((o_grid[0][j + 1], o_grid[0][j], i_grid[0][j], i_grid[0][j + 1])).material_index = 2
        bm.faces.new((o_grid[-1][j], o_grid[-1][j + 1], i_grid[-1][j + 1], i_grid[-1][j])).material_index = 2
    if faceted:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=1, affect="EDGES", clamp_overlap=True)
    return _finish_bm(name, bm, mats_3, col, parent, loc, smooth=("flat" if faceted else "non_cut"), vis=vis, shadow=shadow)


def _build_structural_frame(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """3 titanium bulkhead rings + 4 axial stringers + Stage-1 & Stage-2 radial shock-mount trusses."""
    import bmesh  # type: ignore[import-not-found]

    bm = bmesh.new()
    for zb, rin in ((-1.08, 0.372), (-0.05, 0.352), (1.02, 0.365)):
        _add_cutaway_cyl_bm(bm, rin, 0.458, zb - 0.020, zb + 0.020, _ARC0, _ARC1, 32, 0, 0, 2)
    for az in _TRUSS_AZ:
        ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
            lx, ly, lz = v.co.x * 0.022, v.co.y * 0.024, v.co.z * 2.13
            v.co = ((0.446 + lx) * ca - ly * sa, (0.446 + lx) * sa + ly * ca, -0.035 + lz)
        for r0, r1, z0, z1, rad0, rad1, mi in (
            (0.405, 0.458, -0.58, -0.58, 0.015, 0.015, 0), (0.425, 0.448, -0.58, -0.58, 0.022, 0.022, 1),
            (0.376, 0.420, -0.76, -1.07, 0.012, 0.014, 0), (0.282, 0.458, 0.62, 0.62, 0.014, 0.014, 0), (0.354, 0.402, 0.62, 0.62, 0.020, 0.020, 1),
        ):
            _add_tube(bm, [(r0 * ca, r0 * sa, z0), (r1 * ca, r1 * sa, z1)], rad0, rad1, 8, mi)
    for az in (64.0, 116.0):
        ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        _add_tube(bm, [(0.262 * ca, 0.262 * sa, 0.96), (0.405 * ca, 0.405 * sa, 1.02)], 0.011, 0.013, 8, 0)
    return _finish_bm("Hero_Bulkhead_Trusses", bm, [mats.get("titanium_rib", mats["hardware"]), mats["hardware"], mats["cutaway_edge"]], col, parent, smooth="flat")


def _build_explosive_lenses_and_wires(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """High-poly smooth dual explosive lenses + separator liner + polar collars + 18 EBW detonators & wires."""
    import bmesh  # type: ignore[import-not-found]

    mat_in, m_ti = mats.get("explosive_inner", mats["explosive"]), mats.get("titanium_rib", mats["hardware"])
    shell_out = _build_cutaway_sphere_shell("Hero_Stage1_ExplosiveShell", 0.3455, 0.415, _ARC0, _ARC1, [mats["explosive"]] * 3, col, parent, C.STAGE1_CENTER, 28, 48, 0.494)
    _build_cutaway_sphere_shell("Hero_Stage1_LensSeparator", 0.3412, 0.3452, _ARC0, _ARC1, [mats["hardware"]] * 3, col, parent, C.STAGE1_CENTER, 26, 44, 0.494)
    _build_cutaway_sphere_shell("Hero_Stage1_ExplosiveInner", 0.278, 0.3408, _ARC0, _ARC1, [mat_in] * 3, col, parent, C.STAGE1_CENTER, 26, 44, 0.494)

    bm_pc = bmesh.new()
    fl_p = [(0.044, 0.396), (0.122, 0.396), (0.122, 0.412), (0.106, 0.422), (0.044, 0.422)]
    cap_p = [(0.012, 0.414), (0.064, 0.414), (0.064, 0.430), (0.052, 0.438), (0.012, 0.438)]
    for sgn in (-1.0, 1.0):
        _add_revolved_cutaway_bm(bm_pc, fl_p if sgn > 0 else [(r, -z) for r, z in reversed(fl_p)], _ARC0, _ARC1, 48, 0, 2)
        _add_cutaway_cyl_bm(bm_pc, 0.012, 0.026, min(sgn * 0.278, sgn * 0.414), max(sgn * 0.278, sgn * 0.414), _ARC0, _ARC1, 32, 1, 1, 2)
        _add_revolved_cutaway_bm(bm_pc, cap_p if sgn > 0 else [(r, -z) for r, z in reversed(cap_p)], _ARC0, _ARC1, 48, 1, 2)
        _add_z_tube(bm_pc, 0.0, 0.0, 0.276, 0.436, 0.0115, 0.0115, 20, 3, sgn)
        _add_z_tube(bm_pc, 0.0, 0.0, 0.436, 0.445, 0.016, 0.016, 24, 3, sgn)
        for bi in range(6):
            ang = math.radians(-8.0 + 196.0 * (bi / 5.0))
            _add_z_tube(bm_pc, 0.088 * math.cos(ang), 0.088 * math.sin(ang), 0.420, 0.431, 0.0085, 0.0085, 6, 3, sgn)
    _finish_bm("Hero_Stage1_PolarCollars", bm_pc, [m_ti, mats["hardware"], mats["cutaway_edge"], mats["brass"]], col, parent, C.STAGE1_CENTER)

    bm_ring = bmesh.new()
    _add_cutaway_cyl_bm(bm_ring, 0.417, 0.433, -0.011, 0.011, _ARC0, _ARC1, 48)
    _finish_bm("Hero_Stage1_FiringRing", bm_ring, [mats["brass"], mats["brass"], mats["cutaway_edge"]], col, parent, C.STAGE1_CENTER)

    bm = bmesh.new()
    for lat_deg, count, az0, az1 in ((-42.0, 5, -8.0, 188.0), (0.0, 8, -14.0, 194.0), (42.0, 5, -8.0, 188.0)):
        phi = math.radians(lat_deg)
        cp, sp = math.cos(phi), math.sin(phi)
        for k in range(count):
            az_deg = az0 + (az1 - az0) * (k / max(1, count - 1))
            ang, sgn = math.radians(az_deg), (-1.0 if az_deg > 180.0 else 1.0)
            nx, ny, nz = cp * math.cos(ang), cp * math.sin(ang), sp
            for d0, d1, r0, r1, sg, mi in ((0.408, 0.423, 0.022, 0.019, 12, 0), (0.421, 0.437, 0.014, 0.011, 12, 0), (0.433, 0.439, 0.008, 0.007, 10, 2)):
                _add_tube(bm, [(d0 * nx, d0 * ny, d0 * nz), (d1 * nx, d1 * ny, d1 * nz)], r0, r1, sg, mi)
            if abs(lat_deg) > 1.0:
                pts = [((lerp(0.434, 0.428, t) + 0.007 * math.sin(math.pi * t)) * math.cos(phi * (1.0 - t)) * math.cos(ang + sgn * 0.048 * t),
                        (lerp(0.434, 0.428, t) + 0.007 * math.sin(math.pi * t)) * math.cos(phi * (1.0 - t)) * math.sin(ang + sgn * 0.048 * t),
                        (lerp(0.434, 0.428, t) + 0.007 * math.sin(math.pi * t)) * math.sin(phi * (1.0 - t))) for t in (s / 8.0 for s in range(9))]
            else:
                pts = [((0.433 + 0.009 * math.sin(math.pi * t)) * math.cos(ang + sgn * 0.072 * t),
                        (0.433 + 0.009 * math.sin(math.pi * t)) * math.sin(ang + sgn * 0.072 * t),
                        0.006 * (1.0 - t) + 0.022 * math.sin(math.pi * t)) for t in (s / 9.0 for s in range(10))]
            _add_tube(bm, pts, 0.0042, 0.0042, 10, 1)
    _finish_bm("Hero_Stage1_DetonatorRig", bm, [mats["hardware"], mats["copper"], mats["brass"]], col, parent, C.STAGE1_CENTER, smooth="cyl")

    det_keys = ((1, 0.0), (246, 0.0), (250, 5.5), (262, 11.5), (350, 7.5), (480, 2.2), (690, 0.0))
    _kf_node(mats["explosive"], "DetonateGlow", det_keys, 1.0)
    if mat_in is not mats["explosive"]:
        _kf_node(mat_in, "DetonateGlow", det_keys, 0.65)
    return shell_out


def _build_interstage_and_stage2(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Gold radiation channel with XRayFlash + stepped tungsten baffle + machined aerospace Stage-2 capsule."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    m_ti = mats.get("titanium_rib", mats["hardware"])
    bm_b = bmesh.new()
    _add_z_tube(bm_b, 0.0, 0.0, -0.078, -0.042, 0.300, 0.286, 48, 0)
    _add_z_tube(bm_b, 0.0, 0.0, -0.044, -0.014, 0.232, 0.200, 48, 0)
    _add_cutaway_cyl_bm(bm_b, 0.292, 0.308, -0.070, -0.054, 0.0, 360.0, 48, 1, 1, 1)
    for az in (25.0, 90.0, 155.0):
        ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        _add_tube(bm_b, [(0.285 * ca, 0.285 * sa, -0.056), (0.445 * ca, 0.445 * sa, -0.050)], 0.014, 0.014, 10, 2)
    _finish_bm("Hero_Interstage_Baffle", bm_b, [mats["tungsten"], mats["brass"], m_ti], col, parent, smooth="cyl")

    bm_l = bmesh.new()
    _add_cutaway_cyl_bm(bm_l, 0.395, 0.435, -0.54, 0.54, _ARC0, _ARC1, 48)
    _finish_bm("Hero_Radiation_Channel", bm_l, [mats["hohlraum"], mats["hohlraum"], mats["cutaway_edge"]], col, parent, (0.0, 0.0, 0.48))
    _kf_node(mats["hohlraum"], "XRayFlash", ((1, 0.0), (1455, 0.0), (1495, 1.0), (1580, 0.85), (1710, 0.25), (1820, 0.0)))

    s2_root = bpy.data.objects.new("Hero_Stage2_Root", None)
    s2_root.location, s2_root.parent = C.STAGE2_CENTER, parent
    col.objects.link(s2_root)

    bm_p = bmesh.new()
    _add_cutaway_cyl_bm(bm_p, 0.232, 0.285, -0.34, 0.34, _ARC0, _ARC1, 48, 0, 0, 2)
    for zr in (-0.27, -0.18, -0.09, 0.0, 0.09, 0.18, 0.27):
        _add_revolved_cutaway_bm(bm_p, [(0.283, zr - 0.013), (0.299, zr - 0.007), (0.299, zr + 0.007), (0.283, zr + 0.013)], _ARC0, _ARC1, 48, 1, 2)
    for zb in (-0.225, -0.135, -0.045, 0.045, 0.135, 0.225):
        _add_cutaway_cyl_bm(bm_p, 0.283, 0.290, zb - 0.020, zb + 0.020, _ARC0, _ARC1, 48, 3, 3, 2)
    for az in (-16.0, 28.0, 90.0, 152.0, 196.0):
        ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        verts = bmesh.ops.create_cube(bm_p, size=1.0)["verts"]
        for v in verts:
            v.co = ((0.291 + v.co.x * 0.020) * ca - v.co.y * 0.022 * sa, (0.291 + v.co.x * 0.020) * sa + v.co.y * 0.022 * ca, v.co.z * 0.668)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = 1
    _finish_bm("Hero_Stage2_Pusher", bm_p, [mats["stage2_casing"], m_ti, mats["cutaway_edge"], mats["hardware"]], col, s2_root)

    bm_c = bmesh.new()
    dome_p = [(0.062, 0.326), (0.303, 0.326), (0.303, 0.352), (0.284, 0.370), (0.215, 0.392), (0.062, 0.392)]
    for sgn in (-1.0, 1.0):
        _add_revolved_cutaway_bm(bm_c, dome_p if sgn > 0 else [(r, -z) for r, z in reversed(dome_p)], _ARC0, _ARC1, 48, 0, 2)
        for bi in range(12):
            ang = math.radians(-16.0 + 212.0 * (bi / 11.0))
            bx, by = 0.256 * math.cos(ang), 0.256 * math.sin(ang)
            _add_z_tube(bm_c, bx, by, 0.366, 0.395, 0.0115, 0.0115, 12, 1, sgn)
            _add_z_tube(bm_c, bx, by, 0.394, 0.397, 0.0062, 0.0062, 6, 0, sgn)
    _finish_bm("Hero_Stage2_EndCaps", bm_c, [mats["hardware"], mats["brass"], mats["cutaway_edge"]], col, s2_root)

    bm_fm = bmesh.new()
    _add_cutaway_cyl_bm(bm_fm, 0.304, 0.356, -0.362, 0.362, _ARC0, _ARC1, 48)
    _finish_bm("Hero_Stage2_RadiationFoam", bm_fm, [mats.get("radiation_foam", mats["stage2_casing"])] * 3, col, s2_root, shadow=False)

    bm_fl = bmesh.new()
    _add_cutaway_cyl_bm(bm_fl, 0.078, 0.228, -0.318, 0.318, _ARC0, _ARC1, 48, 0, 0, 0)
    bmesh.ops.recalc_face_normals(bm_fl, faces=bm_fl.faces)
    bevel_e = [e for e in bm_fl.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 1.0]
    if bevel_e:
        bmesh.ops.bevel(bm_fl, geom=bevel_e, offset=0.0045, segments=2, affect="EDGES", clamp_overlap=True)
    _add_cutaway_cyl_bm(bm_fl, 0.072, 0.0775, -0.325, 0.325, _ARC0, _ARC1, 48, 1, 1, 2)
    for zs in (-0.3255, 0.320):
        _add_cutaway_cyl_bm(bm_fl, 0.0775, 0.229, zs, zs + 0.0055, _ARC0, _ARC1, 48, 1, 1, 2)
    _finish_bm("Hero_Stage2_FusionFuel", bm_fl, [mats["fusion_fuel"], mats["cutaway_edge"], mats["cutaway_edge"]], col, s2_root)

    bm_sp = bmesh.new()
    _add_z_tube(bm_sp, 0.0, 0.0, -0.300, 0.300, 0.036, 0.036, 36, 0)
    for zs in (-0.22, -0.11, 0.0, 0.11, 0.22):
        for za, zb, ra, rb in ((zs - 0.038, zs - 0.030, 0.041, 0.051), (zs - 0.030, zs + 0.030, 0.051, 0.051), (zs + 0.030, zs + 0.038, 0.051, 0.041)):
            _add_z_tube(bm_sp, 0.0, 0.0, za, zb, ra, rb, 36, 0)
    for idx, zr in enumerate((-0.165, -0.055, 0.055, 0.165)):
        m_main, m_band = (1, 2) if idx % 2 == 0 else (2, 1)
        _add_z_tube(bm_sp, 0.0, 0.0, zr - 0.015, zr + 0.015, 0.055, 0.055, 36, m_main)
        _add_z_tube(bm_sp, 0.0, 0.0, zr - 0.005, zr + 0.005, 0.060, 0.060, 36, m_band)
    for sgn in (-1.0, 1.0):
        for za, zb, ra, rb, mi in ((0.258, 0.292, 0.056, 0.056, 1), (0.292, 0.348, 0.062, 0.036, 2), (0.348, 0.364, 0.034, 0.022, 1)):
            _add_z_tube(bm_sp, 0.0, 0.0, za, zb, ra, rb, 36, mi, sgn)
    _finish_bm("Hero_Stage2_SparkPlug", bm_sp, [mats["spark_plug"], mats["tungsten"], mats["brass"]], col, s2_root, smooth="cyl")

    for f in [1, 1570] + list(range(1575, 1860, 6)) + [2100]:
        rs = C.stage2_radial_scale_at(f)
        s2_root.scale = (rs, rs, 1.0)
        s2_root.keyframe_insert("scale", frame=f)
    _kf_node(mats["fusion_fuel"], "GlowStrength", ((1, 2.2), (1560, 3.0), (1715, 22.0), (1850, 34.0), (1970, 0.0)))
    return s2_root


def build_nuke_stages(col: Any, root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build bulkhead trusses, high-poly Stage-1 lenses/tamper/pit/cobalt chamber/initiator & Stage-2 capsule."""
    import bmesh  # type: ignore[import-not-found]

    _build_structural_frame(col, root, mats)
    lenses = _build_explosive_lenses_and_wires(col, root, mats)
    tamper = _build_cutaway_sphere_shell("Hero_Stage1_Tamper", 0.215, 0.268, _ARC0, _ARC1, [mats["tungsten"], mats["tungsten"], mats["cutaway_edge"]], col, root, C.STAGE1_CENTER, 28, 48, 0.495)
    pit = _build_cutaway_sphere_shell("Hero_Stage1_PlutoniumPit", 0.125, C.PIT_BASE_R, _ARC0, _ARC1, [mats["plutonium"]] * 3, col, root, C.STAGE1_CENTER, 28, 48, 0.495)
    _build_cutaway_sphere_shell("Hero_Stage1_CobaltLiner", 0.094, 0.104, -26.0, 206.0, [mats.get("cobalt_chamber", mats["tungsten"])] * 3, col, root, C.STAGE1_CENTER, 24, 44, 0.498, vis=[(695, 1130)], shadow=False)

    bm_i = bmesh.new()
    bmesh.ops.create_icosphere(bm_i, subdivisions=2, radius=0.026)
    _finish_bm("Hero_Stage1_Initiator", bm_i, [mats["initiator"]], col, root, C.STAGE1_CENTER, smooth="all", vis=[(1, 748), (1140, 1970), (2068, C.TOTAL_FRAMES)])

    v_xr = mats["plutonium"].node_tree.nodes.get("XRayFactor")
    for f in list(range(360, 760, 6)) + list(range(1040, 1230, 8)) + [1, 2100]:
        ps = C.pit_scale_at(f)
        pit.scale = (ps, ps, ps)
        pit.keyframe_insert("scale", frame=f)
        ts = lerp(1.0, 0.68, smootherstep(385.0, 675.0, float(f))) if f <= 1060 else 0.85
        tamper.scale = (ts, ts, ts)
        tamper.keyframe_insert("scale", frame=f)
        if v_xr:
            v_xr.outputs[0].default_value = C.pit_xray_at(f)
            v_xr.outputs[0].keyframe_insert("default_value", frame=f)
    _kf_node(mats["plutonium"], "HeatGlow", ((1, 0.0), (685, 0.4), (960, 0.8), (1120, 18.0), (1460, 32.0), (1960, 0.0)))
    _kf_node(mats["initiator"], "GlowStrength", ((1, 1.2), (665, 2.0), (685, 36.0), (740, 16.0), (775, 2.0), (1140, 0.0)))

    bm_sw = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sw, u_segments=36, v_segments=20, radius=1.0)
    sw_obj = _finish_bm("FX_Implosion_Shockwave", bm_sw, [mats["shockwave_cyan"]], col, root, C.STAGE1_CENTER, smooth="all", vis=[(362, 692)], shadow=False)
    for f in range(360, 695, 5):
        r = lerp(0.41, 0.095, smootherstep(365.0, 685.0, float(f)))
        sw_obj.scale = (r, r, r)
        sw_obj.keyframe_insert("scale", frame=f)

    return {"lenses": lenses, "tamper": tamper, "pit": pit, "stage2_root": _build_interstage_and_stage2(col, root, mats)}
