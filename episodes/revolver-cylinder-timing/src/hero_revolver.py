"""hero_revolver.py — Blendkit .357 Revolver, 48-Seg Fluted Cylinder, Swiss-Watch DA Clockwork & Branding (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import revolver_contract as C
import studio_animation as SA

_RIFLING_TWIST_M = 0.476  # Authentic .357 Magnum 1:18.75" right-hand rifling twist
_FIRE_CHAMBER_START_DEG = 150.0  # Camera-facing -Y upper flank -> rotates 60 deg to 90 deg dead top


def _mat(mats: dict[str, Any], key: str, fallback: str = "stainless_frame") -> Any:
    return mats.get(key) or mats.get(fallback)

def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat

def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.022, loc, parent, "XYZ"
    col.objects.link(emp); return emp

def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None: mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj); return obj

def _revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 40, xform: Matrix | None = None) -> None:
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    step = 2.0 * math.pi / segs
    rings = [[bm.verts.new(pt((x, 0.0, 0.0)))] if r <= 1e-6 else [bm.verts.new(pt((x, r * math.cos(k * step), r * math.sin(k * step)))) for k in range(segs)] for x, r, _ in prof]
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[0], r1[kn], r1[k]) if len(r0) == 1 else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k])))
            f.material_index, f.smooth = mi, sm

def _extrude_xz(bm: Any, pts: tuple[tuple[float, float], ...], y0: float, y1: float, mi: int = 0, bev: float = 0.0003) -> None:
    v0, v1 = [bm.verts.new((x, y0, z)) for x, z in pts], [bm.verts.new((x, y1, z)) for x, z in pts]
    created = set(v0) | set(v1)
    bm.faces.new(list(reversed(v0))).material_index = mi; bm.faces.new(v1).material_index = mi
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((v0[i], v0[j], v1[j], v1[i])).material_index = mi
    if bev > 0.0:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in created and e.verts[1] in created], offset=bev, segments=2, affect="EDGES", clamp_overlap=True)

def _add_blocks(bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...], bev: float) -> None:
    bverts: set[Any] = set()
    for loc, dims, mi in specs:
        for v in bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))["verts"]:
            bverts.add(v)
            for f in v.link_faces: f.material_index = mi
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts], offset=bev, segments=2, affect="EDGES", clamp_overlap=True)

def _world_bbox(objs: list[Any]) -> tuple[float, float, float, float, float, float]:
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" and not o.hide_render for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))

def _carve_gun_cutaway(gun: Any, cav_mat: Any = None) -> None:
    """Excise -Y clockwork sideplate & static hammer spur; darken interior pocket faces with `cavity_obsidian`."""
    mw, bm, cav_mi = gun.matrix_world.copy(), bmesh.new(), -1
    if cav_mat is not None:
        gun.data.materials.append(cav_mat); cav_mi = len(gun.data.materials) - 1
    bm.from_mesh(gun.data); bm.faces.ensure_lookup_table()
    to_del = [f for f in bm.faces if (lambda wc: (-0.084 <= wc.x <= -0.014 and -0.052 <= wc.z <= -0.006 and wc.y < -0.0010) or (-0.095 <= wc.x <= -0.058 and wc.z > -0.012))(mw @ f.calc_center_median())]
    if to_del: bmesh.ops.delete(bm, geom=to_del, context="FACES")
    if cav_mi >= 0:
        for f in bm.faces:
            wc = mw @ f.calc_center_median()
            if -0.088 <= wc.x <= -0.012 and -0.056 <= wc.z <= -0.004 and wc.y <= 0.0040: f.material_index = cav_mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(gun.data); bm.free(); gun.data.update()


def _load_and_align_revolver(col: Any, mats: dict[str, Any], rev_root: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["revolver_blendkit_id"], root_name="Revolver_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = rev_root, "XYZ"
    bk_root.rotation_euler = Euler(tuple(math.radians(a) for a in C.REVOLVER_ALIGN_EULER_DEG), "XYZ")
    bk_root.location = Vector((0.0, 0.0, C.REVOLVER_BORE_Z_SHIFT)); bpy.context.view_layer.update()
    meshes = [o for o in bk_root.children_recursive if o.type == "MESH"]
    parts = {o.name: o for o in meshes}; gun = parts.get("Gun")
    if gun is not None:
        gpts = [gun.matrix_world @ v.co for v in gun.data.vertices]
        bpts = [p for p in gpts if p.x > 0.04 and p.z > -0.025]
        if bpts: bk_root.location.y -= 0.5 * (min(p.y for p in bpts) + max(p.y for p in bpts))
        max_x = max(p.x for p in gpts)
        if abs(max_x - C.MUZZLE_X) > 0.0008: bk_root.location.x += C.MUZZLE_X - max_x
        bpy.context.view_layer.update()
    m_ss, m_dk, m_wd, m_cav = _mat(mats, "stainless_frame"), _mat(mats, "dark_blued_steel"), _mat(mats, "walnut_grip"), _mat(mats, "cavity_obsidian", "dark_blued_steel")
    for o in meshes:
        if o.name in ("Revolver", "Trigger") or any(k in o.name.lower() for k in ("projected", "proje", "example")):
            o.hide_render, o.hide_viewport = True, True
        elif o.name == "Gun":
            for i, sm in enumerate(o.data.materials): o.data.materials[i] = m_dk if (sm and "Aiming" in sm.name) else m_ss
            _carve_gun_cutaway(o, m_cav)
        elif o.name == "Gun Handle":
            metal_mis = {i for i, sm in enumerate(o.data.materials) if sm and "Metal" in sm.name}
            for i in range(len(o.data.materials)): o.data.materials[i] = m_ss if i in metal_mis else m_wd
            wood_mi = next((i for i in range(len(o.data.materials)) if i not in metal_mis), -1)
            if wood_mi < 0: o.data.materials.append(m_wd); wood_mi = len(o.data.materials) - 1
            mw, m3 = o.matrix_world, o.matrix_world.to_3x3()
            for p in o.data.polygons:
                wc, wn = mw @ p.center, (m3 @ p.normal).normalized()
                if p.material_index not in metal_mis or not (abs(wc.y) < 0.006 and abs(wn.y) < 0.35): p.material_index = wood_mi
        else:
            _set_mat(o, m_dk)
    cav_pts = ((-0.086, -0.011), (-0.052, -0.005), (-0.013, -0.032), (-0.014, -0.052), (-0.072, -0.054), (-0.088, -0.035))
    bm_cav = bmesh.new(); _extrude_xz(bm_cav, cav_pts, 0.0028, 0.0056, mi=0, bev=0.00025)
    _revolve_x(bm_cav, (
        (C.FORCING_CONE_X, 0.0046, 1), (C.FORCING_CONE_X + 0.0012, 0.00454, 1), (C.FORCING_CONE_X + 0.012, 0.00454, 1),
        (C.FORCING_CONE_X + 0.012, 0.0094, 1), (C.FORCING_CONE_X + 0.0008, 0.0094, 1), (C.FORCING_CONE_X, 0.0086, 1), (C.FORCING_CONE_X, 0.0046, 1),
    ), segs=44)
    cavity_obj = _finish_bmesh("Revolver_Clockwork_Cavity", bm_cav, (m_cav, m_dk), col, parent=rev_root)
    bm_sp = bmesh.new(); _extrude_xz(bm_sp, cav_pts, -0.0086, -0.0074, mi=0, bev=0.0003)
    sideplate = _finish_bmesh("Revolver_Sapphire_Sideplate", bm_sp, _mat(mats, "sapphire_sideplate"), col, parent=rev_root, cast_shadow=False)
    return {"bk_root": bk_root, "parts": parts, "gun": gun, "cavity": cavity_obj, "sideplate": sideplate, "bbox": _world_bbox(meshes)}


def _build_cylinder_and_ammo(col: Any, mats: dict[str, Any], rev_root: Any) -> dict[str, Any]:
    """High-poly 48-seg fluted 6-chamber cylinder, 6 milled locking notches, gold star ratchet & 6 .357 rounds."""
    cyl_root = _make_empty("Cylinder_Root", (C.CYL_CENTER_X, C.BORE_Y, C.CYL_AXIS_Z), col, parent=rev_root)
    hl, r_out, rp, n_seg = 0.5 * C.CYL_LEN_M, C.CYL_OUTER_R, C.CYL_PITCH_R, 48
    x_rings = (-hl, -hl + 0.0010, -0.0195, -0.0145, -0.0032, -0.0024, 0.0024, 0.0032, 0.0155, 0.0195, hl - 0.0010, hl)
    bm_c, rings = bmesh.new(), []
    for x in x_rings:
        ch, ring = (0.0009 if abs(x) >= hl - 1e-5 else 0.0), []
        for k in range(n_seg):
            th = 2.0 * math.pi * k / n_seg
            deg = (math.degrees(th) + 360.0) % 360.0
            fd = min(abs(((deg - 60.0 * i + 180.0) % 360.0) - 180.0) for i in range(6))
            nd = min(abs(((deg - (30.0 + 60.0 * i) + 180.0) % 360.0) - 180.0) for i in range(6))
            r = r_out - ch
            if -0.0190 <= x <= 0.0190 and fd < 16.0:
                ax_w = SA.smoothstep(-0.0190, -0.0145, x) * (1.0 - SA.smoothstep(0.0155, 0.0190, x))
                r -= 0.0031 * ax_w * (max(0.0, math.cos(0.5 * math.pi * (fd / 16.0))) ** 1.35)
            if -0.0028 <= x <= 0.0028 and nd < 8.5:
                r -= 0.0024 * (1.0 if abs(x) <= 0.0025 else 0.35)
            ring.append(bm_c.verts.new((x, r * math.cos(th), r * math.sin(th))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm_c.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            f.material_index, f.smooth = 0, True
    for x_end, outer_r, flip in ((-hl, rings[0], True), (hl, rings[-1], False)):
        inner_r = [bm_c.verts.new((x_end, 0.0032 * math.cos(2.0 * math.pi * k / n_seg), 0.0032 * math.sin(2.0 * math.pi * k / n_seg))) for k in range(n_seg)]
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_c.faces.new((outer_r[k], inner_r[k], inner_r[kn], outer_r[kn]) if flip else (outer_r[k], outer_r[kn], inner_r[kn], inner_r[k])).material_index = 0
    for ci in range(C.CYL_CHAMBERS):
        th = math.radians(90.0 + 60.0 * ci)
        _revolve_x(bm_c, (
            (-hl - 0.0002, 0.0056, 1), (-hl - 0.0002, 0.00495, 1), (hl + 0.0002, 0.00495, 1),
            (hl + 0.0002, 0.0055, 1), (hl - 0.0006, 0.0055, 1), (-hl + 0.0006, 0.0056, 1), (-hl - 0.0002, 0.0056, 1),
        ), segs=24, xform=Matrix.Translation((0.0, rp * math.cos(th), rp * math.sin(th))))
    _revolve_x(bm_c, ((-hl - 0.003, 0.0, 1), (-hl - 0.003, 0.0030, 1), (hl + 0.016, 0.0030, 1), (hl + 0.016, 0.0, 1)), segs=24)
    cyl_obj = _finish_bmesh("Hero_Fluted_Cylinder", bm_c, (_mat(mats, "dark_blued_steel"), _mat(mats, "stainless_frame")), col, parent=cyl_root)

    bm_st = bmesh.new()
    rx0, rx1 = (C.STAR_RATCHET_X - C.CYL_CENTER_X) - 0.0014, (C.STAR_RATCHET_X - C.CYL_CENTER_X) + 0.0016
    s_pts = [
        (r * math.cos(a), r * math.sin(a)) for k in range(6)
        for r, a in ((0.0034, math.radians(60.0 * k + 12.0)), (C.STAR_RATCHET_R, math.radians(60.0 * k + 30.0)), (0.0034, math.radians(60.0 * k + 50.0)))
    ]
    sv0, sv1 = [bm_st.verts.new((rx0, y, z)) for y, z in s_pts], [bm_st.verts.new((rx1, y, z)) for y, z in s_pts]
    bm_st.faces.new(list(reversed(sv0))); bm_st.faces.new(sv1)
    for i in range(len(s_pts)):
        j = (i + 1) % len(s_pts)
        bm_st.faces.new((sv0[i], sv0[j], sv1[j], sv1[i]))
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.00018, segments=2, affect="EDGES", clamp_overlap=True)
    star_obj = _finish_bmesh("Hero_Star_Ratchet", bm_st, _mat(mats, "clockwork_gold"), col, parent=cyl_root)

    case_p = ((0.0, 0.0, 2), (0.0, 0.0022, 2), (0.0, 0.00545, 0), (0.0015, 0.00545, 0), (0.0016, 0.00482, 0), (0.0327, 0.00482, 0), (0.0327, 0.00435, 0), (0.0290, 0.00435, 0), (0.0290, 0.0, 0))
    bul_p = ((-0.0065, 0.0, 1), (-0.0065, 0.00450, 1), (0.0015, 0.00454, 1), (0.0048, 0.00425, 1), (0.0076, 0.00315, 1), (0.0092, 0.00175, 1), (0.0095, 0.00130, 1), (0.0086, 0.00090, 1), (0.0086, 0.0, 1))
    bm_ammo = bmesh.new()
    for ci in range(C.CYL_CHAMBERS):
        deg = 90.0 + 60.0 * ci
        cy, cz = rp * math.cos(math.radians(deg)), rp * math.sin(math.radians(deg))
        _revolve_x(bm_ammo, case_p, segs=28, xform=Matrix.Translation((-hl, cy, cz)))
        if abs(deg - _FIRE_CHAMBER_START_DEG) > 1.0:
            _revolve_x(bm_ammo, bul_p, segs=28, xform=Matrix.Translation((C.BULLET_SEAT_X - C.CYL_CENTER_X, cy, cz)))
    ammo_obj = _finish_bmesh("Hero_Cylinder_Cartridges", bm_ammo, (_mat(mats, "brass_casing"), _mat(mats, "copper_bullet"), _mat(mats, "stainless_frame")), col, parent=cyl_root)
    bm_bul = bmesh.new(); _revolve_x(bm_bul, tuple((x, r, 0) for x, r, _ in bul_p), segs=36)
    active_bul = _finish_bmesh("Hero_Active_Bullet_357", bm_bul, _mat(mats, "copper_bullet"), col)
    return {"cyl_root": cyl_root, "cylinder": cyl_obj, "star_ratchet": star_obj, "cartridges": ammo_obj, "active_bullet": active_bul}


def _build_helical_spring(name: str, p0: Vector, p1: Vector, mat: Any, col: Any, parent: Any) -> Any:
    vec, coils, pts_per, segs, cr, wr = p1 - p0, 16, 12, 8, 0.0034, 0.00072
    bm, n_steps, rings, ln = bmesh.new(), coils * pts_per, [], vec.length
    for i in range(n_steps + 1):
        u, th = i / float(n_steps), 2.0 * math.pi * coils * (i / float(n_steps))
        rad = Vector((math.cos(th), math.sin(th), 0.0))
        bn = Vector((-2.0 * math.pi * coils * cr * math.sin(th), 2.0 * math.pi * coils * cr * math.cos(th), ln)).normalized().cross(rad).normalized()
        c = Vector((cr * math.cos(th), cr * math.sin(th), ln * u))
        rings.append([bm.verts.new(c + (rad * math.cos(2.0 * math.pi * k / segs) + bn * math.sin(2.0 * math.pi * k / segs)) * wr) for k in range(segs)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k])).smooth = True
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    obj = _finish_bmesh(name, bm, mat, col, parent=parent)
    obj.location, obj.rotation_euler = tuple(p0), Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized()).to_euler("XYZ")
    return obj


def _build_clockwork(col: Any, mats: dict[str, Any], rev_root: Any) -> dict[str, Any]:
    """Swiss-watch DA clockwork: trigger, mainspring & strut, gold ratchet hand, stop bolt, spur hammer & transfer bar."""
    m_dk, m_gd, m_lk, m_ss = _mat(mats, "dark_blued_steel"), _mat(mats, "clockwork_gold"), _mat(mats, "lockup_steel"), _mat(mats, "stainless_frame")
    trig_piv, bm_t = _make_empty("DA_Trigger_Pivot", C.TRIGGER_PIVOT, col, parent=rev_root), bmesh.new()
    _extrude_xz(bm_t, ((-0.0045, 0.0065), (0.0065, 0.0060), (0.0085, -0.0030), (0.0062, -0.0155), (0.0085, -0.0275),
                       (0.0125, -0.0345), (0.0072, -0.0360), (0.0018, -0.0260), (0.0002, -0.0140), (-0.0035, -0.0055), (-0.0125, -0.0020), (-0.0120, 0.0050)), -0.0032, 0.0024, 0, 0.00035)
    _add_blocks(bm_t, (((0.0, -0.0010, 0.0), (0.0052, 0.0080, 0.0052), 1), ((-0.0065, -0.0032, 0.0045), (0.0040, 0.0042, 0.0040), 1)), 0.0003)
    trig_obj = _finish_bmesh("DA_Trigger", bm_t, (m_dk, m_gd), col, parent=trig_piv)

    hand_rig, bm_h = _make_empty("DA_Hand_Rig", C.HAND_PIVOT_BASE, col, parent=rev_root), bmesh.new()
    _extrude_xz(bm_h, ((-0.0026, -0.0020), (0.0024, -0.0020), (0.0032, 0.0180), (0.0052, 0.0245), (0.0016, 0.0275), (-0.0022, 0.0210)), -0.0024, 0.0004, 0, 0.00022)
    hand_obj = _finish_bmesh("DA_Ratchet_Hand", bm_h, m_gd, col, parent=hand_rig)

    bolt_rig, bm_sb = _make_empty("DA_Stop_Bolt_Rig", (C.STOP_BOLT_X, -0.0012, C.STOP_BOLT_LOCKED_Z), col, parent=rev_root), bmesh.new()
    _extrude_xz(bm_sb, ((-0.0026, 0.0), (0.0026, 0.0), (0.0034, -0.0038), (0.0085, -0.0055), (0.0080, -0.0090), (-0.0125, -0.0082), (-0.0125, -0.0046), (-0.0036, -0.0036)), -0.0026, 0.0026, 0, 0.00024)
    bolt_obj = _finish_bmesh("DA_Stop_Bolt", bm_sb, m_lk, col, parent=bolt_rig)

    ham_piv, bm_hm = _make_empty("DA_Hammer_Pivot", C.HAMMER_PIVOT, col, parent=rev_root), bmesh.new()
    _extrude_xz(bm_hm, ((-0.0075, -0.0080), (0.0085, -0.0060), (0.0145, 0.0085), (0.0235, 0.0285), (0.0235, 0.0395),
                        (0.0135, 0.0415), (0.0025, 0.0405), (-0.0110, 0.0475), (-0.0135, 0.0430), (-0.0025, 0.0315), (-0.0070, 0.0140)), -0.0034, 0.0028, 0, 0.00042)
    _add_blocks(bm_hm, (((0.0, -0.0010, 0.0), (0.0062, 0.0084, 0.0062), 1), ((0.0155, -0.0020, 0.0020), (0.0046, 0.0050, 0.0068), 1)), 0.0003)
    ham_obj = _finish_bmesh("DA_Spur_Hammer", bm_hm, (m_ss, m_gd), col, parent=ham_piv)

    tbar_rig, bm_tb = _make_empty("DA_Transfer_Bar_Rig", (C.TRANSFER_BAR_X, -0.0022, -0.0360), col, parent=rev_root), bmesh.new()
    _add_blocks(bm_tb, (((0.0, 0.0, 0.0135), (0.0026, 0.0034, 0.0290), 0), ((0.0038, 0.0015, 0.0360), (0.0078, 0.0022, 0.0022), 1)), 0.00022)
    tbar_obj = _finish_bmesh("DA_Transfer_Bar", bm_tb, (m_gd, m_ss), col, parent=tbar_rig)

    ms_p0, ms_p1 = Vector((-0.098, -0.0010, -0.088)), Vector((-0.081, -0.0010, -0.044))
    mainspring = _build_helical_spring("DA_Mainspring", ms_p0, ms_p1, m_dk, col, rev_root)
    bm_st = bmesh.new()
    _revolve_x(bm_st, ((0.0, 0.0, 0), (0.0, 0.0014, 0), ((ms_p1 - ms_p0).length + 0.008, 0.0014, 0), ((ms_p1 - ms_p0).length + 0.008, 0.0, 0)), segs=16)
    strut = _finish_bmesh("DA_Mainspring_Strut", bm_st, m_ss, col, parent=rev_root)
    strut.location, strut.rotation_euler = tuple(ms_p0), Vector((1.0, 0.0, 0.0)).rotation_difference((ms_p1 - ms_p0).normalized()).to_euler("XYZ")
    return {
        "trigger_pivot": trig_piv, "trigger": trig_obj, "hand_rig": hand_rig, "hand": hand_obj,
        "stop_bolt_rig": bolt_rig, "stop_bolt": bolt_obj, "hammer_pivot": ham_piv, "hammer": ham_obj,
        "transfer_bar_rig": tbar_rig, "transfer_bar": tbar_obj, "mainspring": mainspring, "mainspring_strut": strut,
    }


def _build_brand_engraving(col: Any, mats: dict[str, Any], rev_root: Any, gun: Any) -> Any:
    """Extruded 3D in-world `GOYAL S MO .357` flush on -Y barrel rib (ZERO floating text)."""
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Revolver_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0044, 0.0005, 0.00006, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.05
    if font is not None: curve.font = font
    pos = Vector(C.BRAND_POS)
    if gun is not None:
        mw_inv = gun.matrix_world.inverted()
        for z_try in (C.BRAND_POS[2], 0.0086, 0.0045):
            o_l, d_l = mw_inv @ Vector((C.BRAND_POS[0], -0.05, z_try)), mw_inv @ Vector((C.BRAND_POS[0], 0.05, z_try))
            hit, loc, _, _ = gun.ray_cast(o_l, (d_l - o_l).normalized())
            if hit:
                w = gun.matrix_world @ loc; pos = Vector((w.x, w.y - 0.0003, w.z)); break
    obj = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    obj.location, obj.rotation_euler, obj.parent = tuple(pos), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), rev_root
    _set_mat(obj, _mat(mats, "brand_white")); col.objects.link(obj); return obj


def _animate_revolver(cyl: dict[str, Any], clk: dict[str, Any], mats: dict[str, Any]) -> None:
    tf = C.TOTAL_FRAMES
    kfs = SA.collect_adaptive_keyframes(tf, base_step=6, dense_windows=((225, 315), (465, 580), (675, 795), (835, 870)))
    lock_mat = mats.get("lockup_steel")
    pulse_node = lock_mat.node_tree.nodes.get("LockupPulse") if (lock_mat and lock_mat.use_nodes) else None
    for f in kfs:
        ff = float(f)
        t_deg, h_deg = C.trigger_angle(ff), C.hammer_angle(ff)
        cyl["cyl_root"].rotation_euler = (-math.radians(C.cylinder_angle_deg(ff)), 0.0, 0.0); cyl["cyl_root"].keyframe_insert("rotation_euler", frame=f)
        clk["trigger_pivot"].rotation_euler = (0.0, math.radians(t_deg), 0.0); clk["trigger_pivot"].keyframe_insert("rotation_euler", frame=f)
        kiss_x = 0.0018 * SA.smoothstep(260.0, 310.0, ff) * (1.0 - 0.45 * SA.smoothstep(465.0, 485.0, ff))
        clk["hand_rig"].location = (C.HAND_PIVOT_BASE[0] + kiss_x, C.HAND_PIVOT_BASE[1], C.HAND_PIVOT_BASE[2] + C.hand_lift(ff)); clk["hand_rig"].keyframe_insert("location", frame=f)
        clk["stop_bolt_rig"].location = (C.STOP_BOLT_X, -0.0012, C.stop_bolt_z(ff)); clk["stop_bolt_rig"].keyframe_insert("location", frame=f)
        clk["hammer_pivot"].rotation_euler = (0.0, -math.radians(h_deg), 0.0); clk["hammer_pivot"].keyframe_insert("rotation_euler", frame=f)
        clk["transfer_bar_rig"].location = (C.TRANSFER_BAR_X, -0.0022, -0.0410 + 0.0068 * (t_deg / 30.0)); clk["transfer_bar_rig"].keyframe_insert("location", frame=f)
        clk["mainspring"].scale = (1.0, 1.0, max(0.68, 1.0 - 0.24 * (h_deg / 42.0))); clk["mainspring"].keyframe_insert("scale", frame=f)
        if pulse_node is not None:
            pulse_node.outputs[0].default_value = C.lockup_pulse(ff); pulse_node.outputs[0].keyframe_insert("default_value", frame=f)
    for obj, paths in ((cyl["cyl_root"], ("rotation_euler",)), (clk["trigger_pivot"], ("rotation_euler",)), (clk["hand_rig"], ("location",)),
                       (clk["stop_bolt_rig"], ("location",)), (clk["hammer_pivot"], ("rotation_euler",)), (clk["transfer_bar_rig"], ("location",)), (clk["mainspring"], ("scale",))):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)
    bul = cyl["active_bullet"]
    for f in SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((298, 480), (752, 875))):
        ff = float(f)
        th, bx = math.radians(_FIRE_CHAMBER_START_DEG - C.cylinder_angle_deg(ff)), C.bullet_x(ff)
        by, bz = (C.CYL_PITCH_R * math.cos(th), C.CYL_AXIS_Z + C.CYL_PITCH_R * math.sin(th)) if ff <= 756.0 else (0.0, 0.0)
        bul.location, bul.rotation_euler = (bx, by, bz), (max(0.0, bx - C.FORCING_CONE_X) * (2.0 * math.pi / _RIFLING_TWIST_M), 0.0, 0.0)
        bul.keyframe_insert("location", frame=f); bul.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(bul, [(1, tf)], total_frames=tf)


def build_hero_revolver(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble aligned Blendkit .357 Revolver, 48-seg fluted cylinder, Swiss-watch DA clockwork & branding."""
    rev_root = _make_empty("Hero_Revolver_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bk = _load_and_align_revolver(col, mats, rev_root)
    cyl = _build_cylinder_and_ammo(col, mats, rev_root)
    clk = _build_clockwork(col, mats, rev_root)
    engraving = _build_brand_engraving(col, mats, rev_root, bk.get("gun"))
    _animate_revolver(cyl, clk, mats)
    return {
        "root": rev_root, "bk_root": bk["bk_root"], "parts": bk["parts"], "bbox": bk["bbox"],
        "cavity": bk["cavity"], "sideplate": bk["sideplate"], "engraving": engraving, **cyl, **clk,
    }
