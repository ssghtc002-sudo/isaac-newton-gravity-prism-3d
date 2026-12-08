"""hero_nuke_stages.py — Grounded Animagraffs Cutaway: Bulkheads, Dual Faceted Lenses, Cobalt Core & Stage 2 (<= 345 lines)."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import keyframe_visibility, lerp, smootherstep

CUT_START_DEG = -156.0
CUT_END_DEG = -24.0
_VIS_MAIN = [(1, 1982), (2068, C.TOTAL_FRAMES)]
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
    """Attach materials BEFORE `bm.to_mesh`, recalc normals, link to `col`, and keyframe visibility."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if smooth == "all":
        for p in mesh.polygons:
            p.use_smooth = True
    elif smooth == "non_cut":
        for p in mesh.polygons:
            p.use_smooth = p.material_index != 2
    elif smooth == "cyl":
        for p in mesh.polygons:
            p.use_smooth = len(p.vertices) == 4 and p.material_index != 2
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
        rings.append([
            bm.verts.new((p[0] + rad * (math.cos(a) * ux + math.sin(a) * vx),
                          p[1] + rad * (math.cos(a) * uy + math.sin(a) * vy),
                          p[2] + rad * (math.cos(a) * uz + math.sin(a) * vz)))
            for a in (math.tau * s / segs for s in range(segs))
        ])
    for i in range(n - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s])).material_index = mat_idx
    bm.faces.new(list(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(rings[-1]).material_index = mat_idx


def _add_cutaway_cyl_bm(
    bm: Any, r_in: float, r_out: float, z0: float, z1: float,
    deg_start: float, deg_end: float, segs: int = 32, m_out: int = 0, m_in: int = 1, m_cut: int = 2,
) -> None:
    """Append a solid hollow cutaway (or full 360-deg) cylinder segment into `bm`."""
    full = abs(deg_end - deg_start) >= 359.5
    n_ang = segs if full else segs + 1
    a0, a1 = math.radians(deg_start), math.radians(deg_end)
    o_rows, i_rows = [], []
    for z in (z0, z1):
        angs = [a0 + (a1 - a0) * (j / segs) for j in range(n_ang)]
        o_rows.append([bm.verts.new((r_out * math.cos(a), r_out * math.sin(a), z)) for a in angs])
        i_rows.append([bm.verts.new((r_in * math.cos(a), r_in * math.sin(a), z)) for a in angs])
    for j in range(segs):
        jn = (j + 1) % n_ang if full else j + 1
        bm.faces.new((o_rows[0][j], o_rows[0][jn], o_rows[1][jn], o_rows[1][j])).material_index = m_out
        bm.faces.new((i_rows[0][jn], i_rows[0][j], i_rows[1][j], i_rows[1][jn])).material_index = m_in
        bm.faces.new((o_rows[0][jn], o_rows[0][j], i_rows[0][j], i_rows[0][jn])).material_index = m_cut
        bm.faces.new((o_rows[1][j], o_rows[1][jn], i_rows[1][jn], i_rows[1][j])).material_index = m_cut
    if not full:
        bm.faces.new((i_rows[0][0], o_rows[0][0], o_rows[1][0], i_rows[1][0])).material_index = m_cut
        bm.faces.new((o_rows[0][-1], i_rows[0][-1], i_rows[1][-1], o_rows[1][-1])).material_index = m_cut


def _build_cutaway_sphere_shell(
    name: str, r_in: float, r_out: float, deg_start: float, deg_end: float,
    mats_3: list[Any], col: Any, parent: Any, loc: tuple[float, float, float],
    n_lat: int = 18, n_lon: int = 28, faceted: bool = False, bevel_w: float = 0.0028,
    vis: list[tuple[int, int]] | None = _VIS_MAIN, shadow: bool = True,
) -> Any:
    """Solid hollow cutaway sphere shell; `faceted=True` builds crisp flat-shaded beveled lens facets."""
    import bmesh  # type: ignore[import-not-found]

    bm = bmesh.new()
    a0, a1, lat_span = math.radians(deg_start), math.radians(deg_end), (0.44 if faceted else 0.48)
    o_grid, i_grid = [], []
    for il in range(n_lat + 1):
        phi = -math.pi * lat_span + (math.pi * 2.0 * lat_span) * (il / n_lat)
        cp, sp = math.cos(phi), math.sin(phi)
        angs = [a0 + (a1 - a0) * (j / n_lon) for j in range(n_lon + 1)]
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
        _add_cutaway_cyl_bm(bm, rin, 0.458, zb - 0.020, zb + 0.020, CUT_END_DEG, CUT_START_DEG + 360.0, 32, 0, 0, 2)
    for az in _TRUSS_AZ:
        ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
            lx, ly, lz = v.co.x * 0.022, v.co.y * 0.024, v.co.z * 2.13
            v.co = ((0.446 + lx) * ca - ly * sa, (0.446 + lx) * sa + ly * ca, -0.035 + lz)
        _add_tube(bm, [(0.405 * ca, 0.405 * sa, -0.58), (0.458 * ca, 0.458 * sa, -0.58)], 0.015, 0.015, 8, 0)
        _add_tube(bm, [(0.425 * ca, 0.425 * sa, -0.58), (0.448 * ca, 0.448 * sa, -0.58)], 0.022, 0.022, 8, 1)
        _add_tube(bm, [(0.376 * ca, 0.376 * sa, -0.76), (0.420 * ca, 0.420 * sa, -1.07)], 0.012, 0.014, 8, 0)
        _add_tube(bm, [(0.282 * ca, 0.282 * sa, 0.62), (0.458 * ca, 0.458 * sa, 0.62)], 0.014, 0.014, 8, 0)
        _add_tube(bm, [(0.354 * ca, 0.354 * sa, 0.62), (0.402 * ca, 0.402 * sa, 0.62)], 0.020, 0.020, 8, 1)
    for az in (64.0, 116.0):
        ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        _add_tube(bm, [(0.262 * ca, 0.262 * sa, 0.96), (0.405 * ca, 0.405 * sa, 1.02)], 0.011, 0.013, 8, 0)
    return _finish_bm(
        "Hero_Bulkhead_Trusses", bm, [mats.get("titanium_rib", mats["hardware"]), mats["hardware"], mats["cutaway_edge"]],
        col, parent, smooth="flat",
    )


def _build_explosive_lenses_and_wires(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Dual-layer faceted geodesic explosive lenses + 18 EBW detonators + 18 copper wires + brass firing ring."""
    import bmesh  # type: ignore[import-not-found]

    mat_in = mats.get("explosive_inner", mats["explosive"])
    shell_out = _build_cutaway_sphere_shell(
        "Hero_Stage1_ExplosiveShell", 0.345, 0.415, CUT_END_DEG, CUT_START_DEG + 360.0,
        [mats["explosive"]] * 3, col, parent, C.STAGE1_CENTER, n_lat=8, n_lon=14, faceted=True, bevel_w=0.0032,
    )
    _build_cutaway_sphere_shell(
        "Hero_Stage1_ExplosiveInner", 0.278, 0.342, CUT_END_DEG, CUT_START_DEG + 360.0,
        [mat_in] * 3, col, parent, C.STAGE1_CENTER, n_lat=8, n_lon=14, faceted=True, bevel_w=0.0026,
    )
    bm_ring = bmesh.new()
    _add_cutaway_cyl_bm(bm_ring, 0.417, 0.433, -0.011, 0.011, CUT_END_DEG, CUT_START_DEG + 360.0, 36)
    _finish_bm("Hero_Stage1_FiringRing", bm_ring, [mats["brass"], mats["brass"], mats["cutaway_edge"]], col, parent, C.STAGE1_CENTER)

    bm = bmesh.new()
    for lat_deg, count, az0, az1 in ((-42.0, 5, -8.0, 188.0), (0.0, 8, -14.0, 194.0), (42.0, 5, -8.0, 188.0)):
        phi = math.radians(lat_deg)
        cp, sp = math.cos(phi), math.sin(phi)
        for k in range(count):
            az_deg = az0 + (az1 - az0) * (k / max(1, count - 1))
            ang = math.radians(az_deg)
            nx, ny, nz = cp * math.cos(ang), cp * math.sin(ang), sp
            _add_tube(bm, [(0.408 * nx, 0.408 * ny, 0.408 * nz), (0.423 * nx, 0.423 * ny, 0.423 * nz)], 0.022, 0.019, 8, 0)
            _add_tube(bm, [(0.421 * nx, 0.421 * ny, 0.421 * nz), (0.437 * nx, 0.437 * ny, 0.437 * nz)], 0.014, 0.011, 8, 0)
            _add_tube(bm, [(0.433 * nx, 0.433 * ny, 0.433 * nz), (0.439 * nx, 0.439 * ny, 0.439 * nz)], 0.008, 0.007, 6, 2)
            sgn = -1.0 if az_deg > 180.0 else 1.0
            if abs(lat_deg) > 1.0:
                pts = [
                    (
                        (lerp(0.434, 0.428, t) + 0.007 * math.sin(math.pi * t)) * math.cos(phi * (1.0 - t)) * math.cos(ang + sgn * 0.048 * t),
                        (lerp(0.434, 0.428, t) + 0.007 * math.sin(math.pi * t)) * math.cos(phi * (1.0 - t)) * math.sin(ang + sgn * 0.048 * t),
                        (lerp(0.434, 0.428, t) + 0.007 * math.sin(math.pi * t)) * math.sin(phi * (1.0 - t)),
                    )
                    for t in (s / 6.0 for s in range(7))
                ]
            else:
                pts = [
                    (
                        (0.433 + 0.009 * math.sin(math.pi * t)) * math.cos(ang + sgn * 0.072 * t),
                        (0.433 + 0.009 * math.sin(math.pi * t)) * math.sin(ang + sgn * 0.072 * t),
                        0.006 * (1.0 - t) + 0.022 * math.sin(math.pi * t),
                    )
                    for t in (s / 5.0 for s in range(6))
                ]
            _add_tube(bm, pts, 0.0042, 0.0042, 6, 1)
    _finish_bm("Hero_Stage1_DetonatorRig", bm, [mats["hardware"], mats["copper"], mats["brass"]], col, parent, C.STAGE1_CENTER, smooth="cyl")

    det_keys = ((1, 0.0), (246, 0.0), (250, 14.0), (262, 34.0), (350, 20.0), (480, 5.0), (720, 0.0))
    _kf_node(mats["explosive"], "DetonateGlow", det_keys, 1.0)
    if mat_in is not mats["explosive"]:
        _kf_node(mat_in, "DetonateGlow", det_keys, 0.78)
    return shell_out


def _build_interstage_and_stage2(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Gold radiation channel + stepped tungsten baffle on 3 struts + ribbed Stage-2 fusion capsule."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    bm_b = bmesh.new()
    _add_tube(bm_b, [(0.0, 0.0, -0.078), (0.0, 0.0, -0.042)], 0.300, 0.286, 36, 0)
    _add_tube(bm_b, [(0.0, 0.0, -0.044), (0.0, 0.0, -0.014)], 0.232, 0.200, 36, 0)
    _add_cutaway_cyl_bm(bm_b, 0.292, 0.308, -0.070, -0.054, 0.0, 360.0, 36, 1, 1, 1)
    for az in (25.0, 90.0, 155.0):
        ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
        _add_tube(bm_b, [(0.285 * ca, 0.285 * sa, -0.056), (0.445 * ca, 0.445 * sa, -0.050)], 0.014, 0.014, 8, 2)
    _finish_bm("Hero_Interstage_Baffle", bm_b, [mats["tungsten"], mats["brass"], mats.get("titanium_rib", mats["hardware"])], col, parent, smooth="cyl")

    bm_l = bmesh.new()
    _add_cutaway_cyl_bm(bm_l, 0.395, 0.435, -0.54, 0.54, CUT_END_DEG, CUT_START_DEG + 360.0, 32)
    _finish_bm("Hero_Radiation_Channel", bm_l, [mats["hohlraum"], mats["hohlraum"], mats["cutaway_edge"]], col, parent, (0.0, 0.0, 0.48))

    s2_root = bpy.data.objects.new("Hero_Stage2_Root", None)
    s2_root.location, s2_root.parent = C.STAGE2_CENTER, parent
    col.objects.link(s2_root)

    bm_p = bmesh.new()
    _add_cutaway_cyl_bm(bm_p, 0.232, 0.282, -0.34, 0.34, CUT_END_DEG, CUT_START_DEG + 360.0, 32)
    for zr in (-0.24, -0.12, 0.0, 0.12, 0.24):
        _add_cutaway_cyl_bm(bm_p, 0.278, 0.294, zr - 0.010, zr + 0.010, CUT_END_DEG, CUT_START_DEG + 360.0, 32)
    _finish_bm("Hero_Stage2_Pusher", bm_p, [mats["stage2_casing"], mats["stage2_casing"], mats["cutaway_edge"]], col, s2_root)

    bm_c = bmesh.new()
    for zc in (-0.348, 0.348):
        _add_cutaway_cyl_bm(bm_c, 0.056, 0.302, zc - 0.020, zc + 0.020, CUT_END_DEG, CUT_START_DEG + 360.0, 32, 0, 0, 2)
        for bi in range(8):
            ang = math.radians(-12.0 + 204.0 * (bi / 7.0))
            ca, sa, zs = math.cos(ang), math.sin(ang), zc + (0.020 if zc > 0 else -0.020)
            _add_tube(bm_c, [(0.268 * ca, 0.268 * sa, zs), (0.268 * ca, 0.268 * sa, zs + (0.014 if zc > 0 else -0.014))], 0.011, 0.010, 6, 1)
    _finish_bm("Hero_Stage2_EndCaps", bm_c, [mats["hardware"], mats["brass"], mats["cutaway_edge"]], col, s2_root, smooth="flat")

    mat_foam = mats.get("radiation_foam", mats["stage2_casing"])
    bm_fm = bmesh.new()
    _add_cutaway_cyl_bm(bm_fm, 0.296, 0.354, -0.362, 0.362, CUT_END_DEG, CUT_START_DEG + 360.0, 32)
    _finish_bm("Hero_Stage2_RadiationFoam", bm_fm, [mat_foam] * 3, col, s2_root, shadow=False)

    bm_fl = bmesh.new()
    _add_cutaway_cyl_bm(bm_fl, 0.088, 0.226, -0.315, 0.315, CUT_END_DEG, CUT_START_DEG + 360.0, 32)
    _finish_bm("Hero_Stage2_FusionFuel", bm_fl, [mats["fusion_fuel"]] * 3, col, s2_root)

    bm_sp = bmesh.new()
    _add_tube(bm_sp, [(0.0, 0.0, -0.30), (0.0, 0.0, 0.30)], 0.044, 0.044, 24, 0)
    for zs in (-0.15, 0.0, 0.15):
        _add_tube(bm_sp, [(0.0, 0.0, zs - 0.018), (0.0, 0.0, zs + 0.018)], 0.058, 0.058, 24, 0)
    _add_tube(bm_sp, [(0.0, 0.0, -0.345), (0.0, 0.0, -0.290)], 0.036, 0.062, 24, 1)
    _add_tube(bm_sp, [(0.0, 0.0, 0.290), (0.0, 0.0, 0.345)], 0.062, 0.036, 24, 1)
    _finish_bm("Hero_Stage2_SparkPlug", bm_sp, [mats["spark_plug"], mats["brass"]], col, s2_root, smooth="cyl")

    for f in [1, 1570] + list(range(1575, 1860, 6)) + [2100]:
        rs = C.stage2_radial_scale_at(f)
        s2_root.scale = (rs, rs, 1.0)
        s2_root.keyframe_insert("scale", frame=f)
    _kf_node(mats["fusion_fuel"], "GlowStrength", ((1, 2.2), (1560, 3.0), (1715, 22.0), (1850, 34.0), (1970, 0.0)))
    return s2_root


def build_nuke_stages(col: Any, root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build bulkhead trusses, Stage-1 dual lenses/tamper/pit/cobalt liner/initiator & Stage-2 fusion capsule."""
    import bmesh  # type: ignore[import-not-found]

    _build_structural_frame(col, root, mats)
    lenses = _build_explosive_lenses_and_wires(col, root, mats)
    tamper = _build_cutaway_sphere_shell(
        "Hero_Stage1_Tamper", 0.215, 0.268, CUT_END_DEG, CUT_START_DEG + 360.0,
        [mats["tungsten"], mats["tungsten"], mats["cutaway_edge"]], col, root, C.STAGE1_CENTER,
    )
    pit = _build_cutaway_sphere_shell(
        "Hero_Stage1_PlutoniumPit", 0.125, C.PIT_BASE_R, CUT_END_DEG, CUT_START_DEG + 360.0,
        [mats["plutonium"], mats["plutonium"], mats["cutaway_edge"]], col, root, C.STAGE1_CENTER,
    )
    mat_cob = mats.get("cobalt_chamber", mats["tungsten"])
    _build_cutaway_sphere_shell(
        "Hero_Stage1_CobaltLiner", 0.118, 0.122, -16.0, 196.0, [mat_cob] * 3,
        col, root, C.STAGE1_CENTER, n_lat=14, n_lon=22, vis=[(695, 1135)], shadow=False,
    )
    bm_i = bmesh.new()
    bmesh.ops.create_icosphere(bm_i, subdivisions=2, radius=0.026)
    _finish_bm("Hero_Stage1_Initiator", bm_i, [mats["initiator"]], col, root, C.STAGE1_CENTER, smooth="all")

    v_xr = mats["plutonium"].node_tree.nodes.get("XRayFactor")
    for f in list(range(360, 760, 6)) + list(range(1040, 1230, 8)) + [1, 2100]:
        ps = C.pit_scale_at(f)
        pit.scale = (ps, ps, ps)
        pit.keyframe_insert("scale", frame=f)
        ts = lerp(1.0, 0.68, smootherstep(385.0, 675.0, float(f))) if f <= 1060 else 0.85
        tamper.scale = (ts, ts, ts)
        tamper.keyframe_insert("scale", frame=f)
        if v_xr:
            v_xr.outputs[0].default_value = C.pit_xray_at(f) * 0.92
            v_xr.outputs[0].keyframe_insert("default_value", frame=f)
    _kf_node(mats["plutonium"], "HeatGlow", ((1, 0.0), (685, 0.4), (960, 0.8), (1120, 18.0), (1460, 32.0), (1960, 0.0)))
    _kf_node(mats["initiator"], "GlowStrength", ((1, 1.2), (665, 2.0), (685, 36.0), (740, 16.0), (775, 2.0), (1140, 0.0)))

    bm_sw = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sw, u_segments=36, v_segments=20, radius=1.0)
    sw_obj = _finish_bm(
        "FX_Implosion_Shockwave", bm_sw, [mats["shockwave_cyan"]], col, root, C.STAGE1_CENTER,
        smooth="all", vis=[(362, 692)], shadow=False,
    )
    for f in range(360, 695, 5):
        r = lerp(0.41, 0.095, smootherstep(365.0, 685.0, float(f)))
        sw_obj.scale = (r, r, r)
        sw_obj.keyframe_insert("scale", frame=f)

    s2_root = _build_interstage_and_stage2(col, root, mats)
    return {"lenses": lenses, "tamper": tamper, "pit": pit, "stage2_root": s2_root}
