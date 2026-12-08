"""hero_nuke_shell.py — Custom Precision-Machined Vertical Cutaway Thermonuclear Shell (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import keyframe_visibility, smootherstep

# Open cutaway arc facing -Y camera: centered at -90 deg (-pi/2), width 132 deg
CUT_START_DEG = -156.0
CUT_END_DEG = -24.0


def _profile_radius(z: float) -> float:
    """Smooth aerodynamic thermonuclear bomb profile (nose at -1.78, tail shroud at +1.72)."""
    if z < -1.78:
        return 0.012
    if z < -1.15:
        u = max(0.0, min(1.0, (z - (-1.78)) / 0.63))
        return 0.022 + (C.BOMB_MAX_R - 0.022) * (max(0.0, math.sin(u * math.pi * 0.5)) ** 0.78)
    if z <= 1.04:
        return C.BOMB_MAX_R
    if z <= 1.56:
        u = (z - 1.04) / 0.52
        return C.BOMB_MAX_R * (1.0 - 0.44 * (u ** 1.25))
    return 0.268


def _build_revolved_arc_shell(
    name: str, z_vals: list[float], r_out_fn: Any, wall: float,
    deg_start: float, deg_end: float, segs: int,
    mat_outer: Any, mat_inner: Any, mat_cut: Any,
) -> Any:
    """Build a solid-walled revolved shell arc with clean material assignment (outer/inner/cut faces)."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_outer)  # 0
    mesh.materials.append(mat_inner)  # 1
    mesh.materials.append(mat_cut)    # 2

    bm = bmesh.new()
    a0, a1 = math.radians(deg_start), math.radians(deg_end)
    full_circle = abs(deg_end - deg_start) >= 359.5
    n_ang = segs if full_circle else segs + 1

    outer_grid: list[list[Any]] = []
    inner_grid: list[list[Any]] = []
    for z in z_vals:
        ro = r_out_fn(z)
        ri = max(0.015, ro - wall)
        o_row, i_row = [], []
        for j in range(n_ang):
            t = j / segs
            ang = a0 + (a1 - a0) * t
            ca, sa = math.cos(ang), math.sin(ang)
            o_row.append(bm.verts.new((ro * ca, ro * sa, z)))
            i_row.append(bm.verts.new((ri * ca, ri * sa, z)))
        outer_grid.append(o_row)
        inner_grid.append(i_row)

    nz = len(z_vals)
    for iz in range(nz - 1):
        for j in range(segs):
            jn = (j + 1) % n_ang if full_circle else j + 1
            f_out = bm.faces.new((outer_grid[iz][j], outer_grid[iz][jn], outer_grid[iz + 1][jn], outer_grid[iz + 1][j]))
            f_out.material_index = 0
            f_in = bm.faces.new((inner_grid[iz][jn], inner_grid[iz][j], inner_grid[iz + 1][j], inner_grid[iz + 1][jn]))
            f_in.material_index = 1

    # End caps (bottom/top rings)
    for j in range(segs):
        jn = (j + 1) % n_ang if full_circle else j + 1
        f_bot = bm.faces.new((outer_grid[0][jn], outer_grid[0][j], inner_grid[0][j], inner_grid[0][jn]))
        f_bot.material_index = 2
        f_top = bm.faces.new((outer_grid[-1][j], outer_grid[-1][jn], inner_grid[-1][jn], inner_grid[-1][j]))
        f_top.material_index = 2

    # Cutaway side cross-section walls (bright machined titanium edge!)
    if not full_circle:
        for iz in range(nz - 1):
            f_s0 = bm.faces.new((inner_grid[iz][0], outer_grid[iz][0], outer_grid[iz + 1][0], inner_grid[iz + 1][0]))
            f_s0.material_index = 2
            f_s1 = bm.faces.new((outer_grid[iz][-1], inner_grid[iz][-1], inner_grid[iz + 1][-1], outer_grid[iz + 1][-1]))
            f_s1.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = p.material_index != 2
    return bpy.data.objects.new(name, mesh)


def _build_flange_and_bolts(
    col: Any, parent: Any, name: str, z: float, r_base: float,
    deg_start: float, deg_end: float, mats: dict[str, Any],
) -> Any:
    """Machined circumferential structural flange with real beveled hex bolts."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mats["hardware"])
    mesh.materials.append(mats["cutaway_edge"])
    bm = bmesh.new()

    full = abs(deg_end - deg_start) >= 359.5
    segs = 48 if full else 22
    a0, a1 = math.radians(deg_start), math.radians(deg_end)
    r_in, r_out = r_base - 0.008, r_base + 0.022
    hz = 0.024

    # Raised collar band
    n_ang = segs if full else segs + 1
    rings = []
    for rad, zz in ((r_in, z - hz), (r_out, z - hz), (r_out, z + hz), (r_in, z + hz)):
        row = []
        for j in range(n_ang):
            ang = a0 + (a1 - a0) * (j / segs)
            row.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), zz)))
        rings.append(row)
    for j in range(segs):
        jn = (j + 1) % n_ang if full else j + 1
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((rings[k][j], rings[k][jn], rings[kn][jn], rings[kn][j]))
            f.material_index = 0
    if not full:
        bm.faces.new((rings[0][0], rings[1][0], rings[2][0], rings[3][0])).material_index = 1
        bm.faces.new((rings[3][-1], rings[2][-1], rings[1][-1], rings[0][-1])).material_index = 1

    # Real hex bolts around the flange
    n_bolts = 20
    for bi in range(n_bolts):
        b_deg = -180.0 + (360.0 * bi / n_bolts)
        in_arc = full or (deg_start + 4.0 <= b_deg <= deg_end - 4.0) or (
            deg_end > 180.0 and (b_deg >= deg_start + 4.0 or b_deg + 360.0 <= deg_end - 4.0)
        )
        if not in_arc:
            continue
        ang = math.radians(b_deg)
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.011, radius2=0.010, depth=0.014)
        for v in ret["verts"]:
            # Orient bolt radially outward
            vx, vy, vz = v.co.x, v.co.y, v.co.z
            rad_p = r_out + 0.005 + vz
            ca, sa = math.cos(ang), math.sin(ang)
            v.co = (rad_p * ca - vx * sa, rad_p * sa + vx * ca, z + vy)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_nose_and_altimeter(col: Any, parent: Any, mats: dict[str, Any]) -> None:
    """Aerodynamic nose tip, brass radar probe, and 6 pulsing crimson altimeter windows."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    z_nose = [-1.78 + 0.62 * (i / 14) for i in range(15)]
    nose = _build_revolved_arc_shell(
        "Hero_Bomb_NoseCap", z_nose, _profile_radius, 0.022,
        0.0, 360.0, 48, mats["casing"], mats["hardware"], mats["cutaway_edge"],
    )
    nose.parent = parent
    col.objects.link(nose)
    keyframe_visibility(nose, [(1, 1990), (2068, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    pm = bpy.data.meshes.new("Hero_Nose_Probe")
    pm.materials.append(mats["brass"])
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.008, radius2=0.042, depth=0.14)
    for v in bm.verts:
        v.co.z += -1.83
    bm.to_mesh(pm)
    bm.free()
    p_obj = bpy.data.objects.new("Hero_Nose_Probe", pm)
    p_obj.parent = parent
    col.objects.link(p_obj)
    keyframe_visibility(p_obj, [(1, 1990), (2068, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    am = bpy.data.meshes.new("Hero_Altimeter_Windows")
    am.materials.append(mats["altimeter_red"])
    bm = bmesh.new()
    r_alt = _profile_radius(C.ALTIMETER_Z) + 0.004
    for i in range(6):
        ang = math.radians(-150.0 + i * 60.0)
        ca, sa = math.cos(ang), math.sin(ang)
        for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
            lx, ly, lz = v.co.x * 0.075, v.co.y * 0.012, v.co.z * 0.026
            v.co = (r_alt * ca - lx * sa + ly * ca, r_alt * sa + lx * ca + ly * sa, C.ALTIMETER_Z + lz)
    bm.to_mesh(am)
    bm.free()
    a_obj = bpy.data.objects.new("Hero_Altimeter_Windows", am)
    a_obj.parent = parent
    col.objects.link(a_obj)
    keyframe_visibility(a_obj, [(1, 1990), (2068, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    v_glow = mats["altimeter_red"].node_tree.nodes.get("GlowStrength")
    if v_glow:
        for f, val in ((1, 1.0), (118, 1.2), (128, 48.0), (138, 8.0), (146, 52.0), (170, 2.0), (2100, 1.0)):
            v_glow.outputs[0].default_value = val
            v_glow.outputs[0].keyframe_insert("default_value", frame=f)


def _build_tail_fins_and_branding(col: Any, parent: Any, mats: dict[str, Any]) -> None:
    """Tapering aft tail shroud, 4 swept cruciform fins + stabilizer ring, and 3D 'GOYAL S MO' stencil."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    vis = [(1, 1990), (2068, C.TOTAL_FRAMES)]
    z_tail = [1.04 + 0.56 * (i / 12) for i in range(13)]
    tail = _build_revolved_arc_shell(
        "Hero_Bomb_TailCone", z_tail, _profile_radius, 0.020, 0.0, 360.0, 48,
        mats["casing"], mats["hardware"], mats["cutaway_edge"],
    )
    tail.parent = parent
    col.objects.link(tail)
    keyframe_visibility(tail, vis, total_frames=C.TOTAL_FRAMES)

    fm = bpy.data.meshes.new("Hero_Tail_Fins")
    fm.materials.append(mats["casing"])
    bm = bmesh.new()
    for i in range(4):
        ca, sa = math.cos(math.radians(45.0 + i * 90.0)), math.sin(math.radians(45.0 + i * 90.0))
        t = 0.014
        pts = [(0.25, 1.06), (0.55, 1.38), (0.55, 1.76), (0.25, 1.62)]
        fv = [bm.verts.new((r * ca - t * sa, r * sa + t * ca, zz)) for r, zz in pts]
        bv = [bm.verts.new((r * ca + t * sa, r * sa - t * ca, zz)) for r, zz in pts]
        bm.faces.new(fv)
        bm.faces.new(list(reversed(bv)))
        for k in range(4):
            bm.faces.new((fv[k], fv[(k + 1) % 4], bv[(k + 1) % 4], bv[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(fm)
    bm.free()
    f_obj = bpy.data.objects.new("Hero_Tail_Fins", fm)
    f_obj.parent = parent
    col.objects.link(f_obj)
    keyframe_visibility(f_obj, vis, total_frames=C.TOTAL_FRAMES)

    ring = _build_revolved_arc_shell(
        "Hero_Tail_ShroudRing", [1.44, 1.76], lambda _: 0.565, 0.018, 0.0, 360.0, 48,
        mats["casing"], mats["hardware"], mats["cutaway_edge"],
    )
    ring.parent = parent
    col.objects.link(ring)
    keyframe_visibility(ring, vis, total_frames=C.TOTAL_FRAMES)

    curve = bpy.data.curves.new("Hero_Diegetic_Brand", type="FONT")
    curve.body, curve.align_x, curve.align_y = "GOYAL S MO\nTEST-01", "CENTER", "CENTER"
    curve.size, curve.extrude, curve.bevel_depth = 0.082, 0.004, 0.001
    curve.materials.append(mats["stencil_white"])
    t_obj = bpy.data.objects.new("Hero_Diegetic_Brand", curve)
    t_obj.location, t_obj.rotation_euler, t_obj.parent = (0.0, -0.570, 1.60), (math.radians(90.0), 0.0, 0.0), parent
    col.objects.link(t_obj)
    keyframe_visibility(t_obj, vis, total_frames=C.TOTAL_FRAMES)


def _build_glowing_seams(col: Any, parent: Any, mats: dict[str, Any]) -> None:
    """Internal plasma seam bands that blaze white-gold along the shell joints right before Beat-6 blast."""
    for idx, z in enumerate((-1.15, -0.05, 1.04)):
        seam = _build_revolved_arc_shell(
            f"Hero_PlasmaSeam_{idx}", [z - 0.009, z + 0.009], lambda _: C.BOMB_MAX_R + 0.007, 0.008,
            0.0, 360.0, 48, mats["seam_glow"], mats["seam_glow"], mats["seam_glow"],
        )
        seam.parent = parent
        col.objects.link(seam)
        keyframe_visibility(seam, [(1880, 1990)], total_frames=C.TOTAL_FRAMES)

    # 2 iconic aerospace hazard-yellow painted stripe rings (nose collar & aft shroud)
    for idx, (z0, z1) in enumerate(((-1.25, -1.19), (1.07, 1.13))):
        band = _build_revolved_arc_shell(
            f"Hero_HazardStripe_{idx}", [z0, z1], lambda z: _profile_radius(z) + 0.003, 0.005,
            0.0, 360.0, 48, mats["hazard_yellow"], mats["hazard_yellow"], mats["hazard_yellow"],
        )
        band.parent = parent
        col.objects.link(band)
        keyframe_visibility(band, [(1, 1990), (2068, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    v_glow = mats["seam_glow"].node_tree.nodes.get("GlowStrength")
    if v_glow:
        for f, val in ((1, 0.0), (1880, 0.0), (1915, 22.0), (1968, 95.0), (2005, 0.0)):
            v_glow.outputs[0].default_value = val
            v_glow.outputs[0].keyframe_insert("default_value", frame=f)


def build_nuke_shell(col: Any, root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build complete machined vertical bomb shell + live animated peel-open 132-deg cutaway door."""
    import bpy  # type: ignore[import-not-found]

    z_mid = [-1.16 + 2.20 * (i / 22) for i in range(23)]
    body = _build_revolved_arc_shell(
        "Hero_Bomb_MainBody", z_mid, _profile_radius, 0.022,
        CUT_END_DEG, CUT_START_DEG + 360.0, 36,
        mats["casing"], mats["hohlraum"], mats["cutaway_edge"],
    )
    body.parent = root
    col.objects.link(body)

    door_pivot = bpy.data.objects.new("Hero_CutawayDoor_Pivot", None)
    door_pivot.parent = root
    col.objects.link(door_pivot)

    door = _build_revolved_arc_shell(
        "Hero_Bomb_CutawayDoor", z_mid, _profile_radius, 0.022,
        CUT_START_DEG, CUT_END_DEG, 20,
        mats["casing"], mats["hardware"], mats["cutaway_edge"],
    )
    door.parent = door_pivot
    col.objects.link(door)

    for idx, zf in enumerate((-1.14, -0.05, 0.25, 1.03)):
        fb = _build_flange_and_bolts(col, body, f"Hero_FlangeBody_{idx}", zf, _profile_radius(zf), CUT_END_DEG, CUT_START_DEG + 360.0, mats)
        keyframe_visibility(fb, [(1, 1990), (2068, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        _build_flange_and_bolts(col, door_pivot, f"Hero_FlangeDoor_{idx}", zf, _profile_radius(zf), CUT_START_DEG, CUT_END_DEG, mats)

    for f in list(range(1, 260, 4)) + [1858] + list(range(1860, 1945, 4)) + [2100]:
        u = C.cutaway_open_at(f)
        door_pivot.location = (1.65 * u, -0.45 * u, 0.12 * u)
        door_pivot.rotation_euler = (0.0, math.radians(-18.0 * u), math.radians(38.0 * u))
        door_pivot.keyframe_insert("location", frame=f)
        door_pivot.keyframe_insert("rotation_euler", frame=f)

    door_wins = [(1, 236), (1862, 1990), (2068, C.TOTAL_FRAMES)]
    keyframe_visibility(door, door_wins, total_frames=C.TOTAL_FRAMES)
    for ch in door_pivot.children:
        if ch != door:
            keyframe_visibility(ch, door_wins, total_frames=C.TOTAL_FRAMES)

    _build_nose_and_altimeter(col, root, mats)
    _build_tail_fins_and_branding(col, root, mats)
    _build_glowing_seams(col, root, mats)

    keyframe_visibility(body, [(1, 1990), (2068, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"body": body, "door_pivot": door_pivot}
