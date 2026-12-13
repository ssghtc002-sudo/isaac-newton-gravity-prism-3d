"""hero_flame_wand.py — M2A1-7 Wand, VDI-30 Ergonomic Grips, Stamped Trigger Guard, Cutaway Valve, Thick Gel Surge & Brass Flare (<= 340 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent; _EP_ASSETS = _EP_SRC.parent / "assets"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import flamethrower_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0: mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _link(col: Any, obj: Any, parent: Any | None = None) -> Any:
    col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _import_glb_baked(filename: str, name: str, target_pos: tuple[float, float, float], scale_xyz: tuple[float, float, float], rot_deg: tuple[float, float, float], mat: Any, col: Any, parent: Any | None = None) -> Any | None:
    glb = _EP_ASSETS / filename
    if not glb.exists(): return None
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(glb))
    imported = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    meshes = [o for o in imported if o.type == "MESH" and len(o.data.polygons) > 0]
    if not meshes:
        for o in imported: bpy.data.objects.remove(o, do_unlink=True)
        return None
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    bmin = Vector((min(v.x for v in corners), min(v.y for v in corners), min(v.z for v in corners)))
    bmax = Vector((max(v.x for v in corners), max(v.y for v in corners), max(v.z for v in corners)))
    xf = (Matrix.Translation(target_pos) @ Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix().to_4x4()
          @ Matrix.Diagonal((scale_xyz[0], scale_xyz[1], scale_xyz[2], 1.0)) @ Matrix.Translation(-0.5 * (bmin + bmax)))
    bm = bmesh.new()
    for o in meshes:
        tmp = o.data.copy(); tmp.transform(xf @ o.matrix_world); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    for f in bm.faces: f.material_index = 0
    bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    for o in imported: bpy.data.objects.remove(o, do_unlink=True)
    return _link(col, bpy.data.objects.new(name, mesh), parent)


def _add_tube_arc_bm(bm: Any, x0: float, x1: float, r_in: float, r_out: float, a0_deg: float, a1_deg: float, z: float, segs: int, rings: int, m_out: int = 0, m_cut: int = 1) -> None:
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    full = abs((a1_deg - a0_deg) - 360.0) < 0.1; n_pts = segs if full else segs + 1; go, gi = [], []
    for ri in range(rings + 1):
        xv = x0 + (x1 - x0) * (ri / float(rings)); ro, r_i = [], []
        for si in range(n_pts):
            ang = a0 + (a1 - a0) * (si / float(segs)); ca, sa = math.cos(ang), math.sin(ang)
            ro.append(bm.verts.new((xv, r_out * ca, z + r_out * sa))); r_i.append(bm.verts.new((xv, r_in * ca, z + r_in * sa)))
        go.append(ro); gi.append(r_i)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs if full else si + 1
            bm.faces.new((go[ri][si], go[ri + 1][si], go[ri + 1][sn], go[ri][sn])).material_index = m_out
            bm.faces.new((gi[ri][sn], gi[ri + 1][sn], gi[ri + 1][si], gi[ri][si])).material_index = m_out
        if not full:
            bm.faces.new((gi[ri][0], gi[ri + 1][0], go[ri + 1][0], go[ri][0])).material_index = m_cut
            bm.faces.new((go[ri][segs], go[ri + 1][segs], gi[ri + 1][segs], gi[ri][segs])).material_index = m_cut
    rim_idx = m_out if full else m_cut
    for si in range(segs):
        sn = (si + 1) % segs if full else si + 1
        bm.faces.new((go[0][si], go[0][sn], gi[0][sn], gi[0][si])).material_index = rim_idx
        bm.faces.new((gi[rings][si], gi[rings][sn], go[rings][sn], go[rings][si])).material_index = rim_idx


def _make_cutaway_tube_x(name: str, x0: float, x1: float, r_in: float, r_out: float, a0_deg: float, a1_deg: float, mat_out: Any, mat_cut: Any, col: Any, z: float = C.WAND_Z, segs: int = 44, rings: int = 16, parent: Any | None = None) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat_out); mesh.materials.append(mat_cut)
    bm = bmesh.new(); _add_tube_arc_bm(bm, x0, x1, r_in, r_out, a0_deg, a1_deg, z, segs, rings, 0, 1)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    return _link(col, bpy.data.objects.new(name, mesh), parent)


def _add_ergonomic_grip(bm: Any, top_pos: tuple[float, float, float], height: float, tilt_deg: float, rx: float, ry: float, mat_idx: int) -> None:
    rings, segs, tilt, grid = 14, 24, math.radians(tilt_deg), []
    for ri in range(rings + 1):
        u = ri / float(rings); z_loc = -u * height
        palm, grooves = 1.0 + 0.14 * math.sin(math.pi * u) + 0.10 * (u ** 3.0), 0.0022 * math.sin(u * math.tau * 3.0) * math.sin(math.pi * u)
        cx_u, cz_u, row = top_pos[0] + z_loc * math.sin(tilt), top_pos[2] + z_loc * math.cos(tilt), []
        for si in range(segs):
            ang = math.tau * (si / float(segs)); ca, sa = math.cos(ang), math.sin(ang)
            dx, dy = (rx * palm + (grooves if ca > 0.0 else 0.0)) * ca, (ry * (0.94 + 0.10 * math.sin(math.pi * u))) * sa
            row.append(bm.verts.new((cx_u + dx * math.cos(tilt), top_pos[1] + dy, cz_u - dx * math.sin(tilt))))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs; bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si])).material_index = mat_idx
    bm.faces.new(grid[0][::-1]).material_index = mat_idx; bm.faces.new(grid[rings]).material_index = mat_idx


def _add_curved_trigger_guard(bm: Any, mat_idx: int) -> None:
    """Smooth 28-point beveled Catmull-Rom stamped steel trigger guard."""
    ctrl = [(0.086, C.WAND_Z - 0.104), (0.106, C.WAND_Z - 0.118), (0.135, C.WAND_Z - 0.120), (0.161, C.WAND_Z - 0.111), (0.176, C.WAND_Z - 0.090), (0.181, C.WAND_Z - 0.064), (0.182, C.WAND_Z - 0.036)]
    m, n_out, pts = len(ctrl) - 1, 27, []
    for i in range(n_out + 1):
        s = (i / float(n_out)) * m; seg = min(m - 1, int(s)); t = s - seg; t2, t3 = t * t, t * t * t
        p0, p1, p2, p3 = ctrl[max(0, seg - 1)], ctrl[seg], ctrl[seg + 1], ctrl[min(m, seg + 2)]
        pts.append(tuple(0.5 * (2.0 * p1[k] + (-p0[k] + p2[k]) * t + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2 + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3) for k in range(2)))
    w_h, th, ch = 0.0072, 0.0034, 0.72
    prof, rings = ((-1, -ch), (-ch, -1), (ch, -1), (1, -ch), (1, ch), (ch, 1), (-ch, 1), (-1, ch)), []
    for i, (px, pz) in enumerate(pts):
        p0, p1 = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]; tl = max(1e-6, math.hypot(tx, tz)); nx, nz = -tz / tl, tx / tl
        rings.append([bm.verts.new((px + sn * nx * th, 0.002 + wy * w_h, pz + sn * nz * th)) for sn, wy in prof])
    for i in range(len(rings) - 1):
        for k in range(8):
            kn = (k + 1) % 8; bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn])).material_index = mat_idx


def _build_m2_wand_ergonomics(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Zero-gap brass swivel, beveled receiver, VDI-30 grip panels with hex screws, 28-pt guard & collars."""
    xf_x, xf_y, bm_c = Matrix.Rotation(math.pi * 0.5, 4, "Y"), Matrix.Rotation(math.pi * 0.5, 4, "X"), bmesh.new()
    for segs, r1, r2, d, px in ((28, 0.0195, 0.0185, 0.022, 0.014), (6, 0.0265, 0.0265, 0.018, 0.032), (28, 0.0275, 0.0275, 0.012, 0.044)):
        bmesh.ops.create_cone(bm_c, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=d, matrix=Matrix.Translation((px, 0.0, C.WAND_Z)) @ xf_x)
    mc = bpy.data.meshes.new("Wand_RearSwivelCoupling"); mc.materials.append(mats["brass_valve"]); bm_c.to_mesh(mc); bm_c.free(); _smooth(mc)
    swivel = _link(col, bpy.data.objects.new("Wand_RearSwivelCoupling", mc), parent)

    bm, mg = bmesh.new(), bpy.data.meshes.new("Wand_M2Ergonomics")
    mg.materials.append(mats["wand_gunmetal"]); mg.materials.append(mats.get("tactical_grip") or mats["braided_hose"]); mg.materials.append(mats["tank_cut"])
    rec = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.125, 0.004, C.WAND_Z - 0.033)) @ Matrix.Diagonal((0.148, 0.034, 0.022, 1.0)))
    bmesh.ops.bevel(bm, geom=list({e for v in rec["verts"] for e in v.link_edges}), offset=0.0024, segments=2, affect="EDGES", clamp_overlap=True)
    _add_ergonomic_grip(bm, (0.084, 0.002, C.WAND_Z - 0.040), 0.112, 18.0, 0.0195, 0.0155, mat_idx=1)
    _add_curved_trigger_guard(bm, mat_idx=0)
    _add_ergonomic_grip(bm, (0.375, 0.002, C.WAND_Z - 0.024), 0.086, -8.0, 0.0165, 0.0140, mat_idx=1)
    for gx, gz, tilt_d, ph, pw, py_off in ((0.067, C.WAND_Z - 0.094, 18.0, 0.072, 0.023, 0.0158), (0.381, C.WAND_Z - 0.068, -8.0, 0.056, 0.020, 0.0142)):
        for sy in (-1.0, 1.0):
            old_f = set(bm.faces)
            gp = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((gx, 0.002 + sy * py_off, gz)) @ Matrix.Rotation(math.radians(tilt_d), 4, "Y") @ Matrix.Diagonal((pw, 0.0038, ph, 1.0)))
            bmesh.ops.bevel(bm, geom=list({e for v in gp["verts"] for e in v.link_edges}), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
            for f in bm.faces:
                if f not in old_f: f.material_index = 1
    for hx in (0.242, 0.365, 0.565, 0.892):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.0228, radius2=0.0228, depth=0.013, matrix=Matrix.Translation((hx, 0.0, C.WAND_Z)) @ xf_x)
    for bx, by, bz, br in (
        (0.062, -0.018, C.WAND_Z - 0.033, 0.0044), (0.128, -0.018, C.WAND_Z - 0.031, 0.0044), (0.188, -0.018, C.WAND_Z - 0.033, 0.0044),
        (0.242, -0.022, C.WAND_Z + 0.013, 0.0044), (0.365, -0.022, C.WAND_Z + 0.013, 0.0044), (0.565, -0.022, C.WAND_Z + 0.013, 0.0044),
        (0.075, -0.0155, C.WAND_Z - 0.068, 0.0034), (0.060, -0.0155, C.WAND_Z - 0.118, 0.0034),
        (0.378, -0.0140, C.WAND_Z - 0.048, 0.0030), (0.384, -0.0140, C.WAND_Z - 0.088, 0.0030),
    ):
        rb = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=br, radius2=br, depth=0.005, matrix=Matrix.Translation((bx, by, bz)) @ xf_y)
        for v in rb["verts"]:
            for f in v.link_faces: f.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mg); bm.free(); _smooth(mg)
    return [swivel, _link(col, bpy.data.objects.new("Wand_M2Ergonomics", mg), parent)]


def _make_helical_spring(name: str, x0: float, x1: float, radius: float, wire_r: float, turns: int, mat: Any, col: Any, parent: Any | None = None) -> Any:
    curve = bpy.data.curves.new(name, type="CURVE"); curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", wire_r, 5
    curve.materials.append(mat); sp, steps = curve.splines.new("POLY"), turns * 14; sp.points.add(steps)
    for i in range(steps + 1):
        u = i / float(steps); ang = math.tau * turns * u
        sp.points[i].co = (u * (x1 - x0), radius * math.cos(ang), radius * math.sin(ang), 1.0)
    obj = _link(col, bpy.data.objects.new(name, curve), parent); obj.location = (x0, 0.0, C.WAND_Z); return obj


def _make_barrel_gel_stream(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Cohesive pressurized bulbous viscous gel slug (`rings=72`, wavy helical shear, dome head) + backlit amber glow."""
    mesh = bpy.data.meshes.new("Wand_BarrelGelRope"); mesh.materials.append(mats["gel_fuel"])
    bm = bmesh.new(); rings, segs, r_base, grid = 72, 36, 0.5 * C.BARREL_ID_M - 0.0003, []
    for ri in range(rings + 1):
        u = ri / float(rings); row = []
        for s in range(segs):
            ang = math.tau * s / float(segs)
            if u < 0.92:
                prof = 0.95 + 0.075 * math.sin(u * 28.0 + ang) + 0.045 * math.cos(u * 52.0 - ang * 2.0)
                x_v = u
            else:
                t = (u - 0.92) / 0.08
                dome = math.sqrt(max(0.0, 1.0 - t * t))
                bulb = 1.04 - 0.06 * t + 0.05 * math.sin(ang * 2.0 + 0.6) * (1.0 - t)
                prof, x_v = max(0.02, dome * bulb), 0.92 + 0.08 * t + 0.003 * math.sin(ang * 3.0 - 0.8) * (1.0 - t)
            rip = 1.0 + 0.095 * math.sin(u * 38.0 + ang * 2.0) * math.cos(u * 20.0 - ang * 3.0)
            rr = r_base * prof * rip
            row.append(bm.verts.new((x_v, rr * math.cos(ang), rr * math.sin(ang))))
        grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((grid[ri][si], grid[ri + 1][si], grid[ri + 1][sn], grid[ri][sn]))
    bm.faces.new(grid[0][::-1]); bm.faces.new(grid[rings])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    obj = _link(col, bpy.data.objects.new("Wand_BarrelGelRope", mesh), parent)
    obj.location, obj.visible_shadow = (C.VALVE_X, 0.0, C.WAND_Z), False
    SA.keyframe_visibility(obj, [(C.EV["gel_surge_start"], 1645)], total_frames=C.TOTAL_FRAMES)

    dm = bpy.data.meshes.new("Wand_BarrelGelDrops"); dm.materials.append(mats["gel_fuel"])
    bm_d = bmesh.new()
    for dx, dy, dz, dr in ((0.011, -0.003, 0.002, 0.0024), (0.021, 0.003, -0.003, 0.0020), (0.032, -0.002, -0.001, 0.0018), (0.044, 0.001, 0.003, 0.0015)):
        bmesh.ops.create_icosphere(bm_d, subdivisions=2, radius=dr, matrix=Matrix.Translation((dx, dy, dz)) @ Matrix.Diagonal((1.45, 1.0, 1.0, 1.0)))
    bmesh.ops.recalc_face_normals(bm_d, faces=list(bm_d.faces)); bm_d.to_mesh(dm); bm_d.free(); _smooth(dm)
    drops = _link(col, bpy.data.objects.new("Wand_BarrelGelDrops", dm), parent); drops.visible_shadow = False
    SA.keyframe_visibility(drops, [(C.EV["gel_surge_start"] + 4, 1112)], total_frames=C.TOTAL_FRAMES)

    ld = bpy.data.lights.new("Light_Barrel_GelGlow", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.30, 0.004), 0.048, 0.0
    gl = _link(col, bpy.data.objects.new("Light_Barrel_GelGlow", ld), None)
    for fi in sorted(set(range(972, 1125, 3)) | set(range(1125, 1650, 25)) | {1, 975, 1040, 1110, 1170, 1645, C.TOTAL_FRAMES}):
        gx = C.barrel_gel_front_x(float(fi))
        obj.scale = (max(0.015, gx - C.VALVE_X), 1.0, 1.0); obj.keyframe_insert("scale", frame=fi)
        obj.rotation_euler = (0.06 * max(0.0, fi - 975.0), 0.0, 0.0); obj.keyframe_insert("rotation_euler", frame=fi)
        drops.location = (min(C.MUZZLE_X - 0.048, gx), 0.0, C.WAND_Z); drops.keyframe_insert("location", frame=fi)
        gl.location = (max(C.VALVE_X + 0.02, gx - 0.05), +0.065, C.WAND_Z + 0.012); gl.keyframe_insert("location", frame=fi)
        ld.energy = 4.5 * C.smoothstep(975.0, 995.0, float(fi)) * (1.0 - C.smoothstep(1120.0, 1140.0, float(fi))); ld.keyframe_insert("energy", frame=fi)
    return obj


def _build_m2_barrel_shroud(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Watertight M2A1-7 perforated steel heatshield, 5 bolted clamping collars & lower ignition tube (ZERO clip_pred shards!)."""
    mesh = bpy.data.meshes.new("Wand_M2Heatshield_Assembly")
    mesh.materials.append(mats["wand_gunmetal"]); mesh.materials.append(mats["tank_cut"]); mesh.materials.append(mats["brass_valve"])
    bm, xf_x, xf_y = bmesh.new(), Matrix.Rotation(math.pi * 0.5, 4, "Y"), Matrix.Rotation(math.pi * 0.5, 4, "X")
    for a0, a1 in ((-84.0, -72.0), (-36.0, -26.0), (26.0, 36.0), (72.0, 84.0)):
        _add_tube_arc_bm(bm, 0.275, 0.858, 0.0218, 0.0254, a0, a1, C.WAND_Z, 4, 2, m_out=0, m_cut=0)
    for bi in range(14):
        bx0 = 0.285 + bi * 0.041
        _add_tube_arc_bm(bm, bx0, bx0 + 0.021, 0.0218, 0.0254, -84.0, 84.0, C.WAND_Z, 24, 1, m_out=0, m_cut=0)
    z_ign, y_ign = C.WAND_Z - 0.032, 0.004
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.0068, radius2=0.0068, depth=0.700, matrix=Matrix.Translation((0.545, y_ign, z_ign)) @ xf_x)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.0062, radius2=0.0056, depth=0.030, matrix=Matrix.Translation((0.902, 0.002, C.WAND_Z - 0.023)) @ Matrix.Rotation(math.radians(-42.0), 4, "Y") @ xf_x)
    for cx in (0.258, 0.398, 0.558, 0.718, 0.876):
        _add_tube_arc_bm(bm, cx - 0.008, cx + 0.008, 0.0182, 0.0238, -92.0, 92.0, C.WAND_Z, 24, 1, m_out=0, m_cut=0)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, y_ign, C.WAND_Z - 0.024)) @ Matrix.Diagonal((0.015, 0.016, 0.024, 1.0)))
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.0102, radius2=0.0102, depth=0.016, matrix=Matrix.Translation((cx, y_ign, z_ign)) @ xf_x)
        for bz in (C.WAND_Z - 0.022, C.WAND_Z - 0.038):
            blt = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0034, radius2=0.0034, depth=0.005, matrix=Matrix.Translation((cx, -0.006, bz)) @ xf_y)
            for v in blt["verts"]:
                for f in v.link_faces:
                    f.material_index = 1
    for ux in (0.220, 0.858):
        nut = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0105, radius2=0.0105, depth=0.014, matrix=Matrix.Translation((ux, y_ign, z_ign)) @ xf_x)
        for v in nut["verts"]:
            for f in v.link_faces:
                f.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _smooth(mesh)
    return _link(col, bpy.data.objects.new("Wand_M2Heatshield_Assembly", mesh), parent)


def _build_muzzle_flare_collar(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Visible machined brass pyrotechnic flare igniter nozzle & incandescent magnesium amber-gold pilot flare."""
    fx, fy, fz, xf_x = C.FLARE_IGNITER_POS[0], C.FLARE_IGNITER_POS[1], C.FLARE_IGNITER_POS[2], Matrix.Rotation(math.pi * 0.5, 4, "Y")
    shroud = _make_cutaway_tube_x("Wand_FlareShroud", C.MUZZLE_X - 0.034, C.MUZZLE_X + 0.012, 0.019, 0.026, 0.0, 360.0, mats["wand_gunmetal"], mats["tank_cut"], col, segs=36, rings=4, parent=parent)
    bm_i = bmesh.new()
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=24, radius1=0.011, radius2=0.0085, depth=0.064,
                          matrix=Matrix.Translation((C.MUZZLE_X - 0.006, -0.006, C.WAND_Z + 0.032)) @ Matrix.Rotation(math.radians(14.0), 4, "Y") @ xf_x)
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=6, radius1=0.013, radius2=0.013, depth=0.014, matrix=Matrix.Translation((C.MUZZLE_X - 0.030, -0.006, C.WAND_Z + 0.036)) @ xf_x)
    bmesh.ops.create_cone(bm_i, cap_ends=True, segments=24, radius1=0.014, radius2=0.010, depth=0.022, matrix=Matrix.Translation((C.MUZZLE_X + 0.014, 0.0, C.WAND_Z)) @ xf_x)
    mi = bpy.data.meshes.new("Wand_BrassIgniterTip"); mi.materials.append(mats["brass_valve"]); bm_i.to_mesh(mi); bm_i.free(); _smooth(mi)
    _link(col, bpy.data.objects.new("Wand_BrassIgniterTip", mi), parent)

    fm = bpy.data.meshes.new("Wand_MuzzleFlareCore"); fm.materials.append(mats["flare_ring"])
    bm = bmesh.new(); rings, segs, grid = 16, 22, []
    for ri in range(rings + 1):
        u = ri / float(rings); r_base = max(0.0028, 0.025 * max(0.0, math.sin(math.pi * (u ** 0.58))) * (1.0 - 0.18 * u))
        grid.append([bm.verts.new((u * 0.092, r_base * (1.0 + 0.22 * math.sin(u * 20.0 + math.tau * s / segs * 3.0)) * math.cos(math.tau * s / segs),
                                   -0.024 * u + r_base * (1.0 + 0.22 * math.sin(u * 20.0 + math.tau * s / segs * 3.0)) * math.sin(math.tau * s / segs))) for s in range(segs)])
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs; bm.faces.new((grid[ri][si], grid[ri + 1][si], grid[ri + 1][sn], grid[ri][sn]))
    bm.faces.new(grid[0][::-1]); bm.faces.new(grid[rings]); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(fm); bm.free(); _smooth(fm)
    flare_obj = _link(col, bpy.data.objects.new("Wand_MuzzleFlareCore", fm), parent)
    flare_obj.location, flare_obj.visible_shadow = (C.MUZZLE_X + 0.008, -0.006, C.WAND_Z + 0.026), False
    SA.keyframe_visibility(flare_obj, [(1106, 1655)], total_frames=C.TOTAL_FRAMES)

    ld = bpy.data.lights.new("Wand_FlareLight", type="POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.42, 0.025), 0.05
    flare_light = _link(col, bpy.data.objects.new("Wand_FlareLight", ld), None); flare_light.location = (fx + 0.06, fy - 0.09, fz + 0.01)
    for fi in sorted(set(range(1104, 1280, 2)) | set(range(1280, 1660, 12)) | {1, 1110, 1127, 1170, 1655, C.TOTAL_FRAMES}):
        inten = C.flare_ignition_intensity(float(fi)); s = max(0.05, 0.55 + 0.50 * inten)
        flare_obj.scale = (s * 1.05, s, s); flare_obj.keyframe_insert("scale", frame=fi)
        ld.energy = 82.0 * inten; ld.keyframe_insert("energy", frame=fi)
    return {"shroud": shroud, "flare_core": flare_obj, "flare_light": flare_light}


def build_flame_wand(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    root = local_roots.get("wand") or local_roots.get("hero"); ergo_parts = _build_m2_wand_ergonomics(col, mats, root)
    shroud_asm = _build_m2_barrel_shroud(col, mats, root)
    brass_noz = _import_glb_baked("brass_torch_nozzle_real.glb", "Wand_BrassNozzle_GLB", (C.MUZZLE_X - 0.045, 0.015, C.WAND_Z + 0.015), (0.52, 0.52, 0.52), (0.0, 90.0, 0.0), mats["brass_valve"], col, root)
    pilot_ign = _import_glb_baked("propane_torch_nozzle_real.glb", "Wand_IgniterTube_GLB", (C.FLARE_IGNITER_POS[0] - 0.04, 0.012, C.FLARE_IGNITER_POS[2] + 0.015), (0.45, 0.45, 0.45), (0.0, 90.0, 0.0), mats["brass_valve"], col, root)
    valve_body = _make_cutaway_tube_x("Wand_ValveBody_Cutaway", 0.045, C.BARREL_X0, 0.0155, 0.0270, -115.0, 115.0, mats["brass_valve"], mats["tank_cut"], col, segs=44, rings=8, parent=root)
    barrel_cut = _make_cutaway_tube_x("Wand_Barrel_Cutaway", C.BARREL_X0, C.MUZZLE_X - 0.025, 0.5 * C.BARREL_ID_M, 0.5 * C.BARREL_OD_M, -115.0, 115.0, mats["wand_gunmetal"], mats["tank_cut"], col, segs=44, rings=20, parent=root)

    tm = bpy.data.meshes.new("Wand_TriggerLever"); tm.materials.append(mats["brass_valve"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.018)) @ Matrix.Diagonal((0.012, 0.011, 0.042, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.008, 0.0, -0.028)) @ Matrix.Rotation(math.radians(-16.0), 4, "Y") @ Matrix.Diagonal((0.013, 0.011, 0.062, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True); bm.to_mesh(tm); bm.free(); _smooth(tm)
    trigger = _link(col, bpy.data.objects.new("Wand_TriggerLever", tm), root); trigger.location = (0.128, -0.002, C.WAND_Z - 0.032)

    lm = bpy.data.meshes.new("Wand_TriggerLinkage"); lm.materials.append(mats["brass_valve"]); lm.materials.append(mats["tank_cut"])
    bm_l = bmesh.new(); xf_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for sy in (-0.0072, 0.0072):
        bmesh.ops.create_cube(bm_l, size=1.0, matrix=Matrix.Translation((0.0, sy, 0.0)) @ Matrix.Diagonal((0.026, 0.0032, 0.0095, 1.0)))
    for px in (-0.009, 0.009):
        pin = bmesh.ops.create_cone(bm_l, cap_ends=True, segments=16, radius1=0.0030, radius2=0.0030, depth=0.021, matrix=Matrix.Translation((px, 0.0, 0.0)) @ xf_y)
        for v in pin["verts"]:
            for f in v.link_faces: f.material_index = 1
    bmesh.ops.recalc_face_normals(bm_l, faces=list(bm_l.faces)); bm_l.to_mesh(lm); bm_l.free(); _smooth(lm)
    linkage = _link(col, bpy.data.objects.new("Wand_TriggerLinkage", lm), root); linkage.location = (0.126, -0.002, C.WAND_Z - 0.015)

    pm = bpy.data.meshes.new("Wand_PoppetValveRod"); pm.materials.append(mats["gold_highlight"]); bm = bmesh.new(); xf_x = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.0055, radius2=0.0055, depth=0.105, matrix=Matrix.Translation((0.010, 0.0, 0.0)) @ xf_x)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=0.0145, radius2=0.010, depth=0.016, matrix=Matrix.Translation((0.056, 0.0, 0.0)) @ xf_x)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.014, 0.0, -0.014)) @ Matrix.Diagonal((0.018, 0.014, 0.024, 1.0)))
    bm.to_mesh(pm); bm.free(); _smooth(pm)
    valve_rod = _link(col, bpy.data.objects.new("Wand_PoppetValveRod", pm), root); valve_rod.location = (0.115, 0.0, C.WAND_Z)
    spring = _make_helical_spring("Wand_ValveSpring", 0.060, 0.130, 0.0105, 0.0019, 8, mats["tank_cut"], col, root)

    for fi in sorted(set(range(1, C.TOTAL_FRAMES + 1, 8)) | set(range(20, 180, 3)) | set(range(955, 990, 2)) | {72, 210, 960, 975, 1040, 1600, 1640, C.TOTAL_FRAMES}):
        tp, vo = C.trigger_pull_ratio(float(fi)), C.valve_open_ratio(float(fi))
        trigger.rotation_euler = (0.0, math.radians(+26.0 * tp), 0.0); trigger.keyframe_insert("rotation_euler", frame=fi)
        valve_rod.location = (0.115 - 0.036 * vo, 0.0, C.WAND_Z); valve_rod.keyframe_insert("location", frame=fi)
        linkage.location = (0.126 - 0.018 * max(vo, 0.35 * tp), -0.002, C.WAND_Z - 0.015); linkage.keyframe_insert("location", frame=fi)
        linkage.rotation_euler = (0.0, math.radians(-8.0 * tp + 6.0 * vo), 0.0); linkage.keyframe_insert("rotation_euler", frame=fi)
        spring.scale = (max(0.45, 1.0 - 0.42 * vo), 1.0, 1.0); spring.keyframe_insert("scale", frame=fi)

    gel_rope, flare = _make_barrel_gel_stream(col, mats, root), _build_muzzle_flare_collar(col, mats, root)
    print("[hero_flame_wand] Built watertight M2A1-7 perforated heatshield, bolted collars, lower ignition tube & backlit honey-amber gel.", flush=True)
    return {
        "root": root, "tripod_clamp": ergo_parts[1], "swivel": ergo_parts[0], "wand_glb": shroud_asm,
        "brass_nozzle": brass_noz, "pilot_igniter": pilot_ign, "valve_body": valve_body, "barrel_cut": barrel_cut,
        "trigger": trigger, "linkage": linkage, "valve_rod": valve_rod, "spring": spring, "barrel_gel": gel_rope, **flare,
    }
