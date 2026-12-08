"""hero_nuke_stages.py — Stage-1 Implosion Core, Interstage Radiation Channel & Stage-2 Fusion Capsule (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any
import nuke_contract as C
from studio_animation import keyframe_visibility, lerp, smootherstep

CUT_START_DEG = -156.0
CUT_END_DEG = -24.0


def _build_cutaway_sphere_shell(
    name: str, r_in: float, r_out: float,
    deg_start: float, deg_end: float,
    mat_outer: Any, mat_inner: Any, mat_cut: Any,
    n_lat: int = 18, n_lon: int = 28,
) -> Any:
    """Solid hollow sphere with clean open front viewing wedge and machined cross-section cut faces."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_outer)  # 0
    mesh.materials.append(mat_inner)  # 1
    mesh.materials.append(mat_cut)    # 2

    bm = bmesh.new()
    a0, a1 = math.radians(deg_start), math.radians(deg_end)
    o_grid: list[list[Any]] = []
    i_grid: list[list[Any]] = []
    for il in range(n_lat + 1):
        phi = -math.pi * 0.48 + (math.pi * 0.96) * (il / n_lat)
        cp, sp = math.cos(phi), math.sin(phi)
        o_row, i_row = [], []
        for j in range(n_lon + 1):
            ang = a0 + (a1 - a0) * (j / n_lon)
            ca, sa = math.cos(ang), math.sin(ang)
            o_row.append(bm.verts.new((r_out * cp * ca, r_out * cp * sa, r_out * sp)))
            i_row.append(bm.verts.new((r_in * cp * ca, r_in * cp * sa, r_in * sp)))
        o_grid.append(o_row)
        i_grid.append(i_row)

    for il in range(n_lat):
        for j in range(n_lon):
            fo = bm.faces.new((o_grid[il][j], o_grid[il][j + 1], o_grid[il + 1][j + 1], o_grid[il + 1][j]))
            fo.material_index = 0
            fi = bm.faces.new((i_grid[il][j + 1], i_grid[il][j], i_grid[il + 1][j], i_grid[il + 1][j + 1]))
            fi.material_index = 1

    # Cutaway side cross-section walls
    for il in range(n_lat):
        f0 = bm.faces.new((i_grid[il][0], o_grid[il][0], o_grid[il + 1][0], i_grid[il + 1][0]))
        f0.material_index = 2
        f1 = bm.faces.new((o_grid[il][-1], i_grid[il][-1], i_grid[il + 1][-1], o_grid[il + 1][-1]))
        f1.material_index = 2

    # Polar thickness caps
    for j in range(n_lon):
        bm.faces.new((o_grid[0][j + 1], o_grid[0][j], i_grid[0][j], i_grid[0][j + 1])).material_index = 2
        bm.faces.new((o_grid[-1][j], o_grid[-1][j + 1], i_grid[-1][j + 1], i_grid[-1][j])).material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = p.material_index != 2
    return bpy.data.objects.new(name, mesh)


def _build_cutaway_cylinder(
    name: str, r_in: float, r_out: float, half_h: float,
    deg_start: float, deg_end: float,
    mat_outer: Any, mat_inner: Any, mat_cut: Any, segs: int = 32,
) -> Any:
    """Solid hollow vertical cylinder with open cutaway wedge & machined cross-section faces."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_outer)  # 0
    mesh.materials.append(mat_inner)  # 1
    mesh.materials.append(mat_cut)    # 2

    bm = bmesh.new()
    a0, a1 = math.radians(deg_start), math.radians(deg_end)
    z_vals = (-half_h, half_h)
    o_rows, i_rows = [], []
    for z in z_vals:
        orow, irow = [], []
        for j in range(segs + 1):
            ang = a0 + (a1 - a0) * (j / segs)
            ca, sa = math.cos(ang), math.sin(ang)
            orow.append(bm.verts.new((r_out * ca, r_out * sa, z)))
            irow.append(bm.verts.new((r_in * ca, r_in * sa, z)))
        o_rows.append(orow)
        i_rows.append(irow)

    for j in range(segs):
        bm.faces.new((o_rows[0][j], o_rows[0][j + 1], o_rows[1][j + 1], o_rows[1][j])).material_index = 0
        bm.faces.new((i_rows[0][j + 1], i_rows[0][j], i_rows[1][j], i_rows[1][j + 1])).material_index = 1
        bm.faces.new((o_rows[0][j + 1], o_rows[0][j], i_rows[0][j], i_rows[0][j + 1])).material_index = 2
        bm.faces.new((o_rows[1][j], o_rows[1][j + 1], i_rows[1][j + 1], i_rows[1][j])).material_index = 2

    bm.faces.new((i_rows[0][0], o_rows[0][0], o_rows[1][0], i_rows[1][0])).material_index = 2
    bm.faces.new((o_rows[0][-1], i_rows[0][-1], i_rows[1][-1], o_rows[1][-1])).material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = p.material_index != 2
    return bpy.data.objects.new(name, mesh)


def _build_explosive_lenses_and_wires(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Faceted spherical array of high-explosive implosion lenses + braided copper detonator leads."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    lens_mesh = bpy.data.meshes.new("Hero_Stage1_ExplosiveLenses")
    lens_mesh.materials.append(mats["explosive"])
    lens_mesh.materials.append(mats["copper"])
    bm = bmesh.new()

    # 3 latitude rings of beveled pyramidal lens blocks (skipping front viewing cone toward -Y)
    lat_rings = [(-44.0, 7), (0.0, 10), (44.0, 7)]
    r_in, r_out = 0.285, 0.415
    for lat_deg, count in lat_rings:
        phi = math.radians(lat_deg)
        cp, sp = math.cos(phi), math.sin(phi)
        for k in range(count):
            az_deg = -180.0 + (360.0 * (k + 0.5) / count)
            if -146.0 < az_deg < -34.0:
                continue  # Keep cutaway viewing channel wide open
            ang = math.radians(az_deg)
            ca, sa = math.cos(ang), math.sin(ang)
            nx, ny, nz = cp * ca, cp * sa, sp
            # Build tapered frustum block pointing radially inward
            ret = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=6,
                radius1=0.068, radius2=0.098, depth=(r_out - r_in),
            )
            # Basis vectors for radial orientation
            ux, uy, uz = -sa, ca, 0.0
            vx = ny * uz - nz * uy
            vy = nz * ux - nx * uz
            vz = nx * uy - ny * ux
            r_mid = 0.5 * (r_in + r_out)
            for v in ret["verts"]:
                lx, ly, lz = v.co.x, v.co.y, v.co.z
                rad = r_mid + lz
                v.co = (
                    rad * nx + lx * ux + ly * vx,
                    rad * ny + lx * uy + ly * vy,
                    rad * nz + lx * uz + ly * vz,
                )
            # Copper detonator cap + lead stud on outer face of each lens
            cap = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.016, radius2=0.012, depth=0.022)
            for v in cap["verts"]:
                lx, ly, lz = v.co.x, v.co.y, v.co.z
                rad = r_out + 0.011 + lz
                v.co = (
                    rad * nx + lx * ux + ly * vx,
                    rad * ny + lx * uy + ly * vy,
                    rad * nz + lx * uz + ly * vz,
                )
                for f in v.link_faces:
                    f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(lens_mesh)
    bm.free()
    obj = bpy.data.objects.new("Hero_Stage1_ExplosiveLenses", lens_mesh)
    obj.location = C.STAGE1_CENTER
    obj.parent = parent
    col.objects.link(obj)

    # Animate simultaneous detonation flash on all explosive lenses at EV["explosives_fire"]=250
    v_det = mats["explosive"].node_tree.nodes.get("DetonateGlow")
    if v_det:
        for f, val in ((1, 0.0), (246, 0.0), (262, 36.0), (350, 22.0), (480, 6.0), (720, 0.0)):
            v_det.outputs[0].default_value = val
            v_det.outputs[0].keyframe_insert("default_value", frame=f)
    return obj


def _build_interstage_channel(col: Any, parent: Any, mats: dict[str, Any]) -> None:
    """Mirror-polished gold radiation channel + chamfered tungsten interstage radiation baffle."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    # Chamfered tungsten baffle plate between Stage 1 and Stage 2 (Z = -0.05)
    bm = bmesh.new()
    m = bpy.data.meshes.new("Hero_Interstage_Baffle")
    m.materials.append(mats["tungsten"])
    m.materials.append(mats["brass"])
    bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=0.28, radius2=0.26, depth=0.045)
    for v in bm.verts:
        v.co.z += -0.05
    bm.to_mesh(m)
    bm.free()
    baffle = bpy.data.objects.new("Hero_Interstage_Baffle", m)
    baffle.parent = parent
    col.objects.link(baffle)

    # Gold reflective liner sleeve connecting Stage 1 -> Stage 2
    liner = _build_cutaway_cylinder(
        "Hero_Radiation_Channel", 0.395, 0.435, 0.56,
        CUT_END_DEG, CUT_START_DEG + 360.0,
        mats["hohlraum"], mats["hohlraum"], mats["cutaway_edge"], segs=32,
    )
    liner.location = (0.0, 0.0, 0.46)
    liner.parent = parent
    col.objects.link(liner)


def build_nuke_stages(col: Any, root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build Stage-1 implosion sphere (lenses, tamper, shrinking plutonium pit, initiator) & Stage-2 fusion capsule."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    lenses = _build_explosive_lenses_and_wires(col, root, mats)

    # Stage-1 Tungsten Tamper/Reflector cutaway shell
    tamper = _build_cutaway_sphere_shell(
        "Hero_Stage1_Tamper", 0.215, 0.268,
        CUT_END_DEG, CUT_START_DEG + 360.0,
        mats["tungsten"], mats["tungsten"], mats["cutaway_edge"],
    )
    tamper.location = C.STAGE1_CENTER
    tamper.parent = root
    col.objects.link(tamper)

    # Stage-1 Hollow Plutonium Pit (champagne-silver, crushes 1.0 -> 0.56, fades to X-ray in Beat 3)
    pit = _build_cutaway_sphere_shell(
        "Hero_Stage1_PlutoniumPit", 0.125, C.PIT_BASE_R,
        CUT_END_DEG, CUT_START_DEG + 360.0,
        mats["plutonium"], mats["plutonium"], mats["cutaway_edge"],
    )
    pit.location = C.STAGE1_CENTER
    pit.parent = root
    col.objects.link(pit)

    # Central Neutron Initiator ("Urchin")
    im = bpy.data.meshes.new("Hero_Stage1_Initiator")
    im.materials.append(mats["initiator"])
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.026)
    bm.to_mesh(im)
    bm.free()
    init_obj = bpy.data.objects.new("Hero_Stage1_Initiator", im)
    init_obj.location = C.STAGE1_CENTER
    init_obj.parent = root
    col.objects.link(init_obj)

    # Animate Stage-1 implosion compression & local-space X-ray fade
    v_xr = mats["plutonium"].node_tree.nodes.get("XRayFactor")
    v_ht = mats["plutonium"].node_tree.nodes.get("HeatGlow")
    v_in = mats["initiator"].node_tree.nodes.get("GlowStrength")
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
    if v_ht:
        for f, val in ((1, 0.0), (520, 0.5), (685, 6.5), (960, 14.0), (1160, 28.0), (1460, 42.0), (1960, 0.0)):
            v_ht.outputs[0].default_value = val
            v_ht.outputs[0].keyframe_insert("default_value", frame=f)
    if v_in:
        for f, val in ((1, 1.5), (665, 2.5), (685, 58.0), (750, 45.0), (820, 8.0), (1140, 0.0)):
            v_in.outputs[0].default_value = val
            v_in.outputs[0].keyframe_insert("default_value", frame=f)

    # Cyan spherical implosion shockwave rushing inward onto plutonium core (Beat 2)
    sw_mesh = bpy.data.meshes.new("FX_Implosion_Shockwave")
    sw_mesh.materials.append(mats["shockwave_cyan"])
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, segments=36, ring_count=20, radius=1.0)
    bm.to_mesh(sw_mesh)
    bm.free()
    for p in sw_mesh.polygons:
        p.use_smooth = True
    sw_obj = bpy.data.objects.new("FX_Implosion_Shockwave", sw_mesh)
    sw_obj.location = C.STAGE1_CENTER
    sw_obj.parent = root
    sw_obj.visible_shadow = False
    col.objects.link(sw_obj)
    for f in range(360, 695, 5):
        u = smootherstep(365.0, 685.0, float(f))
        r = lerp(0.41, 0.095, u)
        sw_obj.scale = (r, r, r)
        sw_obj.keyframe_insert("scale", frame=f)
    keyframe_visibility(sw_obj, [(1, False), (362, True), (692, False)])

    _build_interstage_channel(col, root, mats)

    # Stage-2 Secondary Fusion Capsule (nested cutaway cylinder at STAGE2_CENTER)
    s2_root = bpy.data.objects.new("Hero_Stage2_Root", None)
    s2_root.location = C.STAGE2_CENTER
    s2_root.parent = root
    col.objects.link(s2_root)

    s2_pusher = _build_cutaway_cylinder(
        "Hero_Stage2_Pusher", 0.235, 0.285, 0.35,
        CUT_END_DEG, CUT_START_DEG + 360.0,
        mats["stage2_casing"], mats["stage2_casing"], mats["cutaway_edge"],
    )
    s2_fuel = _build_cutaway_cylinder(
        "Hero_Stage2_FusionFuel", 0.088, 0.228, 0.32,
        CUT_END_DEG, CUT_START_DEG + 360.0,
        mats["fusion_fuel"], mats["fusion_fuel"], mats["fusion_fuel"],
    )
    s2_spark = _build_cutaway_cylinder(
        "Hero_Stage2_SparkPlug", 0.022, 0.056, 0.30,
        0.0, 360.0, mats["spark_plug"], mats["spark_plug"], mats["spark_plug"], segs=24,
    )
    for part in (s2_pusher, s2_fuel, s2_spark):
        part.parent = s2_root
        col.objects.link(part)

    # Animate radial compression of Stage-2 fusion capsule under Beat-5 X-ray waves
    for f in [1, 1570] + list(range(1575, 1860, 6)) + [2100]:
        rs = C.stage2_radial_scale_at(f)
        s2_root.scale = (rs, rs, 1.0)
        s2_root.keyframe_insert("scale", frame=f)

    v_ff = mats["fusion_fuel"].node_tree.nodes.get("GlowStrength")
    if v_ff:
        for f, val in ((1, 2.5), (1560, 3.2), (1715, 28.0), (1850, 42.0), (1970, 0.0)):
            v_ff.outputs[0].default_value = val
            v_ff.outputs[0].keyframe_insert("default_value", frame=f)

    return {"lenses": lenses, "tamper": tamper, "pit": pit, "stage2_root": s2_root}
