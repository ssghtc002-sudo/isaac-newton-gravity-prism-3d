"""hero_sub_hull.py — Real Staged Nuclear Submarine, Solid CNC MBT Cutaway & 4,500 PSI Valves (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import studio_animation as SA
import sub_contract as C

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
ALIGN_SCALE = (1.12, 1.02, 1.04)
CUT_X0, CUT_X1, CUT_Z0, CUT_Z1 = -15.8, 14.5, -3.85, 4.80
VENT_POS_XS: tuple[float, ...] = (-13.5, -9.2, -5.0, -0.8, 3.4, 7.6)
SEALED_WINS = ((1, 148), (1045, 1509), (1753, C.TOTAL_FRAMES))
OPEN_WINS = ((149, 1044), (1510, 1752))
DOOR_WINS = ((149, 187), (1005, 1044), (1510, 1541), (1721, 1752))


def _link_mesh(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj); obj.parent = parent
    return obj


def _set_mats(obj: Any, mat: Any) -> None:
    if obj is None or obj.type != "MESH" or mat is None: return
    if not obj.data.materials: obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)): obj.data.materials[i] = mat


def _hull_hit(hull_bvh: Any, x: float, z: float) -> Any:
    hit, _, _, _ = hull_bvh.ray_cast(Vector((x, -10.0, z)), Vector((0.0, 1.0, 0.0)), 10.0)
    return hit if (hit is not None and hit.y < -1.0) else None


def _hull_y(hull_bvh: Any, x: float, z: float, default: float = -3.6) -> float:
    hit = _hull_hit(hull_bvh, x, z)
    return float(hit.y) if hit is not None else default


def _import_glb(filename: str, col: Any) -> list[Any]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS_DIR / filename))
    kept: list[Any] = []
    for o in [x for x in bpy.data.objects if x not in before]:
        if o.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(o, do_unlink=True); continue
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o); kept.append(o)
    bpy.context.view_layer.update()
    return kept


def _clone_group(objs: list[Any], name: str, parent: Any, loc: tuple[float, float, float], rot: tuple[float, float, float], scale: tuple[float, float, float], col: Any) -> tuple[Any, list[Any]]:
    piv = bpy.data.objects.new(name, None)
    piv.location, piv.rotation_euler, piv.scale, piv.parent = Vector(loc), Euler(rot, "XYZ"), Vector(scale), parent
    col.objects.link(piv)
    clones = []
    for o in objs:
        if o.type == "MESH":
            c = bpy.data.objects.new(f"{name}_{o.name}", o.data)
            c.matrix_local, c.parent = o.matrix_world.copy(), piv
            col.objects.link(c); clones.append(c)
    return piv, clones


def _smooth_y_curve(hull_bvh: Any, x: float, z_vals: list[float], passes: int = 8) -> list[float]:
    """Sample starboard hull Y(z) at X and Laplacian-smooth into a clean cylindrical arc."""
    ys = [(float(h.y) if (h is not None and h.z <= 4.88) else -math.sqrt(max(2.25, 4.82 * 4.82 - (z - 0.08) ** 2))) for z in z_vals for h in (_hull_hit(hull_bvh, x, z),)]
    for _ in range(passes):
        ys = [ys[0]] + [0.25 * ys[i - 1] + 0.50 * ys[i] + 0.25 * ys[i + 1] for i in range(1, len(ys) - 1)] + [ys[-1]]
    return ys


def _add_curved_plate(bm: Any, x_c: float, half_t: float, z_vals: list[float], y_out: list[float], y_in: list[float]) -> None:
    """Extrude a smooth solid analytically curved steel bulkhead/rib plate between y_out(z) and y_in(z)."""
    n = len(z_vals)
    po, pi = [bm.verts.new(Vector((x_c - half_t, y_out[i], z_vals[i]))) for i in range(n)], [bm.verts.new(Vector((x_c - half_t, y_in[i], z_vals[i]))) for i in range(n)]
    qo, qi = [bm.verts.new(Vector((x_c + half_t, y_out[i], z_vals[i]))) for i in range(n)], [bm.verts.new(Vector((x_c + half_t, y_in[i], z_vals[i]))) for i in range(n)]
    for i in range(n - 1):
        for fv in ((po[i], po[i + 1], pi[i + 1], pi[i]), (qi[i], qi[i + 1], qo[i + 1], qo[i]), (po[i], qo[i], qo[i + 1], po[i + 1]), (pi[i + 1], qi[i + 1], qi[i], pi[i])):
            bm.faces.new(fv)
    bm.faces.new((po[0], pi[0], qi[0], qo[0])); bm.faces.new((pi[-1], po[-1], qo[-1], qi[-1]))


def _add_bevel_smooth(obj: Any, width: float, segs: int = 3) -> None:
    bev = obj.modifiers.new("CNC_Bevel", "BEVEL")
    bev.width, bev.segments, bev.limit_method, bev.angle_limit = width, segs, "ANGLE", math.radians(32.0)
    obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = False


def _make_hull_cutaway(main_hull: Any, rel_mat: Matrix, mats: dict[str, Any], col: Any, sub_root: Any) -> tuple[Any, Any, Any, Any]:
    """Build crisp CNC-bisected starboard cutaway hull, continuous smooth beveled CNC collar & telescoping door."""
    bm = bmesh.new()
    bm.from_mesh(main_hull.data); bmesh.ops.transform(bm, matrix=rel_mat, verts=bm.verts)
    hull_bvh = BVHTree.FromBMesh(bm)
    for pco, pno in (((CUT_X0, 0, 0), (1, 0, 0)), ((CUT_X1, 0, 0), (-1, 0, 0)), ((0, 0, CUT_Z0), (0, 0, 1)), ((0, 0, CUT_Z1), (0, 0, -1))):
        bm.faces.ensure_lookup_table()
        sf = []
        for f in bm.faces:
            c0 = f.verts[0].co
            if c0.y < 0.2 and CUT_X0 - 4.0 <= c0.x <= CUT_X1 + 4.0 and CUT_Z0 - 3.0 <= c0.z <= CUT_Z1 + 3.0:
                if any(v.co.y < -0.35 for v in f.verts): sf.append(f)
        if sf:
            bmesh.ops.bisect_plane(bm, geom=list({v for f in sf for v in f.verts}) + list({e for f in sf for e in f.edges}) + sf, plane_co=Vector(pco), plane_no=Vector(pno), dist=1e-4)
    bm.faces.ensure_lookup_table()
    in_faces = [f for f in bm.faces if (CUT_X0 + 0.015 < f.calc_center_median().x < CUT_X1 - 0.015 and f.calc_center_median().y < -1.05 and CUT_Z0 + 0.015 < f.calc_center_median().z < CUT_Z1 - 0.015)]
    bm_door, vmap = bmesh.new(), {}
    for f in in_faces:
        try: bm_door.faces.new([vmap.setdefault(v.index, bm_door.verts.new(Vector((v.co.x - CUT_X0, v.co.y, v.co.z)))) for v in f.verts])
        except ValueError: pass
    bmesh.ops.delete(bm, geom=in_faces, context="FACES")

    hull_cut = _link_mesh("Sub_MainHull_Cutaway", bm, [mats["hull_anechoic"], mats["cutaway_bevel"]], col, sub_root)
    sol = hull_cut.modifiers.new("CNC_Wall", "SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim, sol.material_offset_rim = 0.26, -1.0, True, 1
    hull_cut.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = False
    door_obj = _link_mesh("Sub_Cutaway_Door", bm_door, [mats["hull_anechoic"], mats["cutaway_bevel"]], col, sub_root)
    door_obj.location = Vector((CUT_X0, 0.0, 0.0))
    dsol = door_obj.modifiers.new("Door_Wall", "SOLIDIFY")
    dsol.thickness, dsol.offset, dsol.use_rim, dsol.material_offset_rim = 0.24, -1.0, True, 1

    # Continuous closed-loop rounded-corner CNC-milled steel frame collar conforming smoothly to cylindrical hull radius
    r_c, perim = 0.34, []
    sides = (
        (CUT_X0 + r_c, CUT_Z0, CUT_X1 - r_c, CUT_Z0, 0.0, -1.0, CUT_X1 - r_c, CUT_Z0 + r_c, -math.pi * 0.5),
        (CUT_X1, CUT_Z0 + r_c, CUT_X1, CUT_Z1 - r_c, 1.0, 0.0, CUT_X1 - r_c, CUT_Z1 - r_c, 0.0),
        (CUT_X1 - r_c, CUT_Z1, CUT_X0 + r_c, CUT_Z1, 0.0, 1.0, CUT_X0 + r_c, CUT_Z1 - r_c, math.pi * 0.5),
        (CUT_X0, CUT_Z1 - r_c, CUT_X0, CUT_Z0 + r_c, -1.0, 0.0, CUT_X0 + r_c, CUT_Z0 + r_c, math.pi),
    )
    for x0, z0, x1, z1, nx, nz, cx, cz, a0 in sides:
        perim.extend((C.lerp(x0, x1, k / 36.0), C.lerp(z0, z1, k / 36.0), nx, nz) for k in range(36))
        perim.extend((cx + r_c * math.cos(a), cz + r_c * math.sin(a), math.cos(a), math.sin(a)) for a in (a0 + 0.5 * math.pi * k / 6.0 for k in range(6)))
    n_p = len(perim)
    y_loop = [(_hull_hit(hull_bvh, px, pz).y if (_hull_hit(hull_bvh, px, pz) is not None and pz <= 4.85) else -math.sqrt(max(2.25, 4.82 * 4.82 - pz * pz))) for px, pz, _, _ in perim]
    for _ in range(8):
        y_loop = [0.25 * y_loop[(i - 1) % n_p] + 0.50 * y_loop[i] + 0.25 * y_loop[(i + 1) % n_p] for i in range(n_p)]
    bm_col = bmesh.new()
    rings = [(bm_col.verts.new((px + nx * 0.22, ys - 0.14, min(5.02, pz + nz * 0.22))), bm_col.verts.new((px - nx * 0.08, ys - 0.14, min(4.84, pz - nz * 0.08))), bm_col.verts.new((px - nx * 0.08, ys + 0.34, min(4.84, pz - nz * 0.08))), bm_col.verts.new((px + nx * 0.22, ys + 0.34, min(5.02, pz + nz * 0.22)))) for (px, pz, nx, nz), ys in zip(perim, y_loop)]
    for i in range(n_p):
        r0, r1 = rings[i], rings[(i + 1) % n_p]
        for j in range(4): bm_col.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
    bmesh.ops.recalc_face_normals(bm_col, faces=bm_col.faces)
    collar = _link_mesh("Sub_Cutaway_Collar", bm_col, [mats["cutaway_bevel"]], col, sub_root, smooth=True)
    _add_bevel_smooth(collar, width=0.042, segs=3)
    return hull_cut, door_obj, collar, hull_bvh


def _build_mbt_interior(hull_bvh: Any, mats: dict[str, Any], col: Any, bay_root: Any) -> dict[str, Any]:
    """Build HY-100 pressure hull, analytically smooth curved CNC bulkheads & structural bay ribs, grates & lamps."""
    bm_ph, n_arc = bmesh.new(), 36
    pts = [(0.25 + 2.95 * math.cos(a), 2.95 * math.sin(a)) for a in (math.pi + C.lerp(-1.24, 1.24, k / float(n_arc)) for k in range(n_arc + 1))]
    r0, r1 = [bm_ph.verts.new(Vector((-15.4, yp, zp))) for yp, zp in pts], [bm_ph.verts.new(Vector((14.2, yp, zp))) for yp, zp in pts]
    for k in range(n_arc): bm_ph.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
    for fv in ((r0[-1], r0[0], r1[0], r1[-1]), list(reversed(r0)), r1): bm_ph.faces.new(fv)
    ph_obj = _link_mesh("Sub_PressureHull_HY100", bm_ph, [mats["pressure_hull_hy100"]], col, bay_root)

    bm_bh, bh_zs = bmesh.new(), [C.lerp(-3.40, 4.55, k / 32.0) for k in range(33)]
    for bx in (CUT_X0 + 0.16, CUT_X1 - 0.16):
        y_out = [yh + 0.24 for yh in _smooth_y_curve(hull_bvh, bx, bh_zs)]
        y_in = [max(yo + 0.22, (0.25 - math.sqrt(max(0.0, 3.06 * 3.06 - z * z))) if abs(z) < 2.95 else -1.15) for z, yo in zip(bh_zs, y_out)]
        _add_curved_plate(bm_bh, bx, 0.12, bh_zs, y_out, y_in)
    bmesh.ops.recalc_face_normals(bm_bh, faces=bm_bh.faces)
    bh_obj = _link_mesh("Sub_MBT_Bulkheads", bm_bh, [mats["ballast_tank_steel"]], col, bay_root, smooth=True)
    _add_bevel_smooth(bh_obj, width=0.025, segs=3)

    bm_ribs, rib_zs = bmesh.new(), [C.lerp(-3.30, 4.10, k / 28.0) for k in range(29)]
    for rx in (-11.35, -7.10, -2.90, 1.30, 5.50, 9.70):
        y_out = [yh + 0.22 for yh in _smooth_y_curve(hull_bvh, rx, rib_zs)]
        y_in = [max(yo + 0.18, min(yo + 0.44, -3.34 if (-0.05 <= z <= 0.95) else ((0.25 - math.sqrt(max(0.0, 3.10 * 3.10 - z * z))) if abs(z) < 3.05 else -1.35))) for z, yo in zip(rib_zs, y_out)]
        _add_curved_plate(bm_ribs, rx, 0.11, rib_zs, y_out, y_in)
    bmesh.ops.recalc_face_normals(bm_ribs, faces=bm_ribs.faces)
    ribs_obj = _link_mesh("Sub_MBT_Ribs", bm_ribs, [mats["ballast_ribs_welded"]], col, bay_root, smooth=True)
    _add_bevel_smooth(ribs_obj, width=0.024, segs=3)

    bm_gr = bmesh.new()
    for sx in (-15.0, 14.0): bmesh.ops.create_cube(bm_gr, size=1.0, matrix=Matrix.Translation((sx, -2.62, -3.48)) @ Matrix.Diagonal((0.28, 1.92, 0.22, 1.0)))
    for gy in (-3.52, -2.62, -1.72): bmesh.ops.create_cube(bm_gr, size=1.0, matrix=Matrix.Translation((-0.5, gy, -3.48)) @ Matrix.Diagonal((29.2, 0.14, 0.18, 1.0)))
    for i in range(40): bmesh.ops.create_cube(bm_gr, size=1.0, matrix=Matrix.Translation((C.lerp(-14.6, 13.6, i / 39.0), -2.62, -3.48)) @ Matrix.Diagonal((0.16, 1.78, 0.16, 1.0)))
    for px in VENT_POS_XS:
        for mx in (Matrix.Translation((px, -3.86, -3.96)) @ Matrix.Diagonal((2.15, 0.18, 0.22, 1.0)), Matrix.Translation((px, -2.56, -3.96)) @ Matrix.Diagonal((2.15, 0.18, 0.22, 1.0)), Matrix.Translation((px - 1.02, -3.21, -3.96)) @ Matrix.Diagonal((0.18, 1.46, 0.22, 1.0)), Matrix.Translation((px + 1.02, -3.21, -3.96)) @ Matrix.Diagonal((0.18, 1.46, 0.22, 1.0))):
            bmesh.ops.create_cube(bm_gr, size=1.0, matrix=mx)
        for bx_o in (-0.54, 0.0, 0.54): bmesh.ops.create_cube(bm_gr, size=1.0, matrix=Matrix.Translation((px + bx_o, -3.21, -3.96)) @ Matrix.Diagonal((0.11, 1.32, 0.14, 1.0)))
    grates_obj = _link_mesh("Sub_FloodGrates", bm_gr, [mats["flood_grates"]], col, bay_root, smooth=False)
    bm_wl = bmesh.new()
    for wx in (-13.8, -7.2, -0.6, 6.0, 12.6): bmesh.ops.create_icosphere(bm_wl, subdivisions=2, radius=0.18, matrix=Matrix.Translation((wx, -2.55, 3.20)))
    return {"pressure_hull": ph_obj, "bulkheads": bh_obj, "ribs": ribs_obj, "grates": grates_obj, "worklights": _link_mesh("Sub_Worklights", bm_wl, [mats["worklight_amber"]], col, bay_root)}


def _build_vents_and_flasks(mats: dict[str, Any], col: Any, bay_root: Any) -> dict[str, Any]:
    """Mount 6 aft dorsal hydraulic vents + dark weathered steel valves, gauge & 8 golden 4,500 PSI air flasks."""
    bm_th = bmesh.new()
    for vx in VENT_POS_XS:
        bmesh.ops.create_cone(bm_th, cap_ends=False, segments=28, radius1=0.64, radius2=0.60, depth=0.50, matrix=Matrix.Translation((vx, -2.45, 4.18)))
    throats = _link_mesh("Sub_TopVent_Throats", bm_th, [mats["ballast_tank_steel"]], col, bay_root)
    vent_lids: list[Any] = []
    vent_lid_hls: list[Any] = []
    hl_mat = mats.get("hl_amber", mats["vent_highlight"])
    for i, vx in enumerate(VENT_POS_XS):
        bm_l = bmesh.new()
        for mx in (Matrix.Translation((0.0, -0.08, 0.0)) @ Matrix.Diagonal((1.42, 0.14, 0.14, 1.0)), Matrix.Translation((0.0, -1.24, 0.0)) @ Matrix.Diagonal((1.42, 0.14, 0.14, 1.0)), Matrix.Translation((-0.64, -0.66, 0.0)) @ Matrix.Diagonal((0.14, 1.16, 0.14, 1.0)), Matrix.Translation((0.64, -0.66, 0.0)) @ Matrix.Diagonal((0.14, 1.16, 0.14, 1.0))):
            bmesh.ops.create_cube(bm_l, size=1.0, matrix=mx)
        for ly in (-0.30, -0.54, -0.78, -1.02):
            bmesh.ops.create_cube(bm_l, size=1.0, matrix=Matrix.Translation((0.0, ly, 0.0)) @ Matrix.Rotation(math.radians(24.0), 4, "X") @ Matrix.Diagonal((1.16, 0.18, 0.05, 1.0)))
        for v in bmesh.ops.create_cube(bm_l, size=1.0, matrix=Matrix.Translation((0.0, -0.66, -0.055)) @ Matrix.Diagonal((1.22, 1.12, 0.03, 1.0)))["verts"]:
            for lf in v.link_faces: lf.material_index = 1
        for pm in (Matrix.Translation((0.52, -0.18, -0.22)) @ Matrix.Rotation(math.radians(-26.0), 4, "X"), Matrix.Translation((-0.52, -0.18, -0.22)) @ Matrix.Rotation(math.radians(-26.0), 4, "X")):
            for v in bmesh.ops.create_cone(bm_l, cap_ends=True, segments=12, radius1=0.045, radius2=0.045, depth=0.46, matrix=pm)["verts"]:
                for lf in v.link_faces: lf.material_index = 2
        lid = _link_mesh(f"Sub_TopVent_Lid_{i}", bm_l, [mats["ballast_ribs_welded"], mats["valve_red"], mats["hydraulic_chrome"]], col, bay_root, smooth=False)
        lid.modifiers.new("Lid_Bevel", "BEVEL").width = 0.018
        lid.location = Vector((vx, -1.78, 4.48))
        vent_lids.append(lid)
        # Conformal glowing amber highlight frame riding the moving vent hatch on open & slam-shut
        bm_hl = bmesh.new()
        bmesh.ops.create_cube(bm_hl, size=1.0, matrix=Matrix.Translation((0.0, -0.66, 0.0)) @ Matrix.Diagonal((1.50, 1.36, 0.22, 1.0)))
        lid_hl = _link_mesh(f"VFX_HL_VentLid_{i}", bm_hl, [hl_mat], col, lid, smooth=False)
        lid_hl.visible_shadow = False
        vent_lid_hls.append(lid_hl)

    hyd_src, rel_src = _import_glb("hydraulic_actuated_valve.glb", col), _import_glb("pressure_relief_valve.glb", col)
    gate_src, gauge_src = _import_glb("industrial_gate_valve.glb", col), _import_glb("pressure_gauge_real.glb", col)
    flask_src = _import_glb("air_flask_high_pressure.glb", col)
    for o in [x for x in flask_src if x.type == "MESH"]:
        for si in range(len(o.data.materials)): o.data.materials[si] = mats["air_flask_brass"] if si == 0 else mats["hydraulic_chrome"]
    for o in [x for x in hyd_src if x.type == "MESH"]:
        for si, m in enumerate(o.data.materials): o.data.materials[si] = mats["conning_glass"] if (m is not None and m.name.startswith("LightGlass")) else mats["ballast_tank_steel"]
    for o in [x for x in gauge_src if x.type == "MESH" and x.name == "Fglass"]: _set_mats(o, mats["conning_glass"])

    for i, vx in enumerate(VENT_POS_XS): _clone_group(hyd_src, f"Sub_HydVent_{i}", bay_root, (vx + 1.10, -2.45, 3.68), (0.0, 0.0, 0.0), (3.5, 3.5, 3.5), col)
    for tier, (fz, fy) in enumerate(((2.38, -2.75), (3.24, -2.58))):
        for j, fx in enumerate((-13.0, -5.8, 1.4, 8.6)): _clone_group(flask_src, f"Sub_AirFlask_T{tier}_{j}", bay_root, (fx, fy, fz), (0.0, math.pi * 0.5, 0.0), (2.25, 2.25, 2.45), col)
    for idx, rx in enumerate((-4.0, 6.0)): _clone_group(rel_src, f"Sub_ReliefValve_{idx}", bay_root, (rx, -3.18, 0.72), (0.0, 0.0, 0.0), (3.4, 3.4, 3.4), col)
    gate_wheels: list[Any] = []
    for idx, gx in enumerate((-8.3, 10.6)):
        _, gclones = _clone_group(gate_src, f"Sub_GateValve_{idx}", bay_root, (gx, -2.96, 1.08), (math.pi * 0.5, 0.0, 0.0), (4.0, 4.0, 4.0), col)
        for c in gclones:
            if "Handle.001" in c.name: _set_mats(c, mats["valve_red"]); gate_wheels.append(c)
    _, gauge_clones = _clone_group(gauge_src, "Sub_PressureGauge", bay_root, (2.2, -3.28, 1.05), (0.0, 0.0, 0.0), (6.8, 6.8, 6.8), col)
    gauge_needle = next((c for c in gauge_clones if c.name.endswith("_needle")), None)
    for o in hyd_src + rel_src + gate_src + gauge_src + flask_src: o.hide_render = o.hide_viewport = True
    bm_mp = bmesh.new()
    bmesh.ops.create_cone(bm_mp, cap_ends=True, segments=20, radius1=0.14, radius2=0.14, depth=26.8, matrix=Matrix.Translation((-0.8, -3.05, 0.45)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for px in (-13.8, -7.2, -0.6, 6.0, 12.6): bmesh.ops.create_cone(bm_mp, cap_ends=True, segments=16, radius1=0.10, radius2=0.10, depth=3.50, matrix=Matrix.Translation((px, -3.05, -1.35)))
    return {"throats": throats, "vent_lids": vent_lids, "vent_lid_hls": vent_lid_hls, "gate_wheels": gate_wheels, "gauge_needle": gauge_needle, "manifold": _link_mesh("Sub_HP_Manifold", bm_mp, [mats["hydraulic_chrome"]], col, bay_root)}


def _build_bow_planes_and_brand(hull_bvh: Any, mats: dict[str, Any], col: Any, sub_root: Any) -> tuple[Any, Any]:
    """Build 1.25x sculpted NACA hydrofoil bow diving planes (titanium LE + HY-100 upper sheen) & flush brand stencil."""
    bm_bp = bmesh.new()
    prof = [(t, 0.5 * (0.2969 * math.sqrt(t) - 0.126 * t - 0.3516 * t * t + 0.2843 * t**3 - 0.1015 * t**4) / 0.06) for t in (0.0, 0.04, 0.12, 0.28, 0.50, 0.74, 0.92, 1.0)]
    ring_pts = [(t, z) for t, z in prof] + [(t, -z) for t, z in reversed(prof[1:-1])]
    n_p = len(ring_pts)
    stations = ((2.25, 4.30, 0.66, 2.20), (3.70, 3.75, 0.56, 1.65), (5.55, 3.05, 0.44, 0.98), (7.15, 2.40, 0.30, 0.44), (7.80, 1.95, 0.18, 0.18))
    for sy in (-1.0, 1.0):
        rings = [[bm_bp.verts.new(Vector((lx - t * ch, sy * ya, z * th))) for t, z in ring_pts] for ya, ch, th, lx in stations]
        for ista in range(len(rings) - 1):
            for ip in range(n_p):
                jp = (ip + 1) % n_p
                v0, v1, v2, v3 = rings[ista][ip], rings[ista][jp], rings[ista + 1][jp], rings[ista + 1][ip]
                f = bm_bp.faces.new((v0, v1, v2, v3) if sy > 0.0 else (v0, v3, v2, v1))
                f.material_index = 1 if (ring_pts[ip][0] <= 0.28 and ring_pts[jp][0] <= 0.28) else (2 if (ring_pts[ip][1] >= 0.0 and ring_pts[jp][1] >= 0.0) else 0)
        bm_bp.faces.new(rings[-1] if sy > 0.0 else list(reversed(rings[-1]))).material_index = 1
        bm_bp.faces.new(list(reversed(rings[0])) if sy > 0.0 else rings[0]).material_index = 0
        m_rot = Matrix.Rotation(math.pi * 0.5 * sy, 4, "X")
        bmesh.ops.create_cone(bm_bp, cap_ends=True, segments=24, radius1=0.72, radius2=0.52, depth=0.82, matrix=Matrix.Translation((0.08, sy * 2.34, 0.0)) @ m_rot)
        for v in bmesh.ops.create_cone(bm_bp, cap_ends=False, segments=24, radius1=0.62, radius2=0.58, depth=0.18, matrix=Matrix.Translation((0.08, sy * 2.68, 0.0)) @ m_rot)["verts"]:
            for lf in v.link_faces: lf.material_index = 1
    bow_planes = _link_mesh("Sub_Bow_DivingPlanes", bm_bp, [mats["ballast_ribs_welded"], mats["cutaway_bevel"], mats["pressure_hull_hy100"]], col, sub_root)
    bow_planes.location = Vector((C.DIVING_PLANE_X, 0.0, C.DIVING_PLANE_Z))
    bx, _, bz = C.BRAND_LOCAL_POS
    y_min = min(_hull_y(hull_bvh, x, bz, -1.72) for x in (bx - 2.6, bx - 1.3, bx, bx + 1.3, bx + 2.6))
    fc = bpy.data.curves.new("Sub_Brand_Stencil_Curve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth, fc.bevel_resolution = C.BRAND_MARK, 0.52, 0.008, 0.002, 2
    fc.align_x, fc.align_y, fc.space_character = "CENTER", "CENTER", 1.04
    brand = bpy.data.objects.new("Sub_Brand_Stencil", fc)
    brand.data.materials.append(mats["stencil_brand"])
    brand.location, brand.rotation_euler, brand.parent = Vector((bx, y_min - 0.014, bz)), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), sub_root
    col.objects.link(brand)
    return bow_planes, brand


def _animate_submarine(sub_root: Any, parts: dict[str, Any]) -> None:
    """Bake 6-DOF hull motion, propeller spin, diving planes, cutaway peel, dorsal vents, gate wheels & PSI needle."""
    for o, wins in ((parts["hull_sealed"], SEALED_WINS), (parts["hull_cutaway"], OPEN_WINS), (parts["collar"], OPEN_WINS), (parts["door"], DOOR_WINS)):
        SA.keyframe_visibility(o, wins, C.TOTAL_FRAMES)
    vent_hl_set = set(parts.get("vent_lid_hls", ()))
    for o in [parts["bay_root"]] + list(parts["bay_root"].children_recursive):
        if o not in vent_hl_set: SA.keyframe_visibility(o, OPEN_WINS, C.TOTAL_FRAMES)
    for o in vent_hl_set: SA.keyframe_visibility(o, ((476, 785), (1540, 1620)), C.TOTAL_FRAMES)
    dense = [(146, 192), (485, 535), (1000, 1048), (1318, 1370), (1508, 1570), (1650, 1765), (1855, 1940)]
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=dense)
    prop, fw_planes, bow_planes, door = parts["propeller"], parts["fairwater_planes"], parts["bow_planes"], parts["door"]
    vent_lids, gate_wheels, needle = parts["vent_lids"], parts["gate_wheels"], parts["gauge_needle"]
    for f in kfs:
        ff = float(f); pose = C.sub_pose(ff)
        sub_root.location, sub_root.rotation_euler = Vector(pose["loc"]), Euler((float(pose.get("roll_rad", 0.0)), -pose["pitch_rad"], 0.0), "XYZ")
        sub_root.keyframe_insert("location", frame=f); sub_root.keyframe_insert("rotation_euler", frame=f)
        if prop is not None: prop.rotation_euler.x = pose["prop_rot_rad"]; prop.keyframe_insert("rotation_euler", index=0, frame=f)
        dp_rad = math.radians(C.diving_plane_deg(ff))
        if fw_planes is not None: fw_planes.rotation_euler.y = dp_rad; fw_planes.keyframe_insert("rotation_euler", index=1, frame=f)
        bow_planes.rotation_euler.y = -dp_rad; bow_planes.keyframe_insert("rotation_euler", index=1, frame=f)
        door.scale = Vector((max(0.005, 1.0 - C.cutaway_open(ff)), 1.0, 1.0)); door.keyframe_insert("scale", frame=f)
        v_ang = math.radians(72.0 * C.top_vent_open(ff))
        for lid in vent_lids: lid.rotation_euler.x = -v_ang; lid.keyframe_insert("rotation_euler", index=0, frame=f)
        w_spin = math.radians(360.0 * C.top_vent_open(ff) + 540.0 * C.smoothstep(float(C.EV["air_blow_blast"]), 1760.0, ff))
        for gw in gate_wheels: gw.rotation_euler.z = w_spin; gw.keyframe_insert("rotation_euler", index=2, frame=f)
        if needle is not None:
            needle.rotation_euler.y = math.radians(C.lerp(-125.0, 95.0, C.smoothstep(float(C.EV["air_blow_blast"]), 1765.0, ff)))
            needle.keyframe_insert("rotation_euler", index=1, frame=f)


def build_hero_submarine(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble staged real nuclear submarine, CNC ballast cutaway, 4,500 PSI flasks/valves & 6-DOF animation."""
    sub_root = local_roots["sub"]
    align = bpy.data.objects.new("Sub_GLB_Align", None)
    align.rotation_euler, align.scale, align.parent = Euler((0.0, 0.0, math.pi), "XYZ"), Vector(ALIGN_SCALE), sub_root
    col.objects.link(align)
    glb_objs = _import_glb("submarine_hull_real.glb", col)
    by_name = {o.name: o for o in glb_objs}
    for o in glb_objs:
        if o.parent is None: o.parent = align
    bpy.context.view_layer.update()
    main_hull, prop, fw_planes = by_name["Submarine_MainHull"], by_name.get("Submarine_Screw_Propeller"), by_name.get("Submarine_Fairwater_Planes")
    for o in (main_hull, fw_planes, by_name.get("Submarine_Periscope_Masts")): _set_mats(o, mats["hull_anechoic"])
    _set_mats(prop, mats["propeller_bronze"]); _set_mats(by_name.get("Submarine_Conning_Windows"), mats["conning_glass"])
    hull_cut, door, collar, hull_bvh = _make_hull_cutaway(main_hull, sub_root.matrix_world.inverted() @ main_hull.matrix_world, mats, col, sub_root)
    bay_root = bpy.data.objects.new("Sub_MBT_Bay_Root", None); bay_root.parent = sub_root; col.objects.link(bay_root)
    interior, valves = _build_mbt_interior(hull_bvh, mats, col, bay_root), _build_vents_and_flasks(mats, col, bay_root)
    bow_planes, brand = _build_bow_planes_and_brand(hull_bvh, mats, col, sub_root)
    parts = {"root": sub_root, "align": align, "bay_root": bay_root, "hull_sealed": main_hull, "hull_cutaway": hull_cut, "door": door, "collar": collar, "propeller": prop, "fairwater_planes": fw_planes, "bow_planes": bow_planes, "brand": brand, **interior, **valves}
    _animate_submarine(sub_root, parts)
    return parts
