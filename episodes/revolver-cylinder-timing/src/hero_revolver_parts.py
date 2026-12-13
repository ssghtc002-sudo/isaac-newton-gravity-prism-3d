"""hero_revolver_parts.py — Solid CNC Cutaway 6-Chamber Cylinder, 6 .357 Rounds, Rifled Barrel & DA Clockwork (<= 340 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import revolver_contract as C

FIRE_CHAMBER_START_DEG = 150.0  # Camera-facing -Y upper flank -> rotates 60 deg to 90 deg dead top
_RIFLING_K = 2.0 * math.pi / 0.476  # Authentic .357 Magnum 1:18.75" right-hand rifling twist


def mat_lookup(mats: dict[str, Any], key: str, fallback: str = "stainless_frame") -> Any:
    return mats.get(key) or mats.get(fallback)


def make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.022, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 40, xform: Matrix | None = None, rifling: bool = False) -> None:
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    step = 2.0 * math.pi / segs
    rings: list[list[Any]] = []
    for x, r, _ in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new(pt((x, 0.0, 0.0)))])
        else:
            ring = []
            for k in range(segs):
                th = k * step
                rr = r + (0.00020 * math.tanh(3.5 * math.sin(6.0 * th + 170.0 * x)) if (rifling and -0.0058 <= x <= 0.0030) else 0.0)
                ring.append(bm.verts.new(pt((x, rr * math.cos(th), rr * math.sin(th)))))
            rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[0], r1[kn], r1[k]) if len(r0) == 1 else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k])))
            f.material_index, f.smooth = mi, sm


def extrude_xz(bm: Any, pts: tuple[tuple[float, float], ...], y0: float, y1: float, mi: int = 0, bev: float = 0.0003) -> None:
    v0, v1 = [bm.verts.new((x, y0, z)) for x, z in pts], [bm.verts.new((x, y1, z)) for x, z in pts]
    created = set(v0) | set(v1)
    bm.faces.new(list(reversed(v0))).material_index = mi
    bm.faces.new(v1).material_index = mi
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((v0[i], v0[j], v1[j], v1[i])).material_index = mi
    if bev > 0.0:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in created and e.verts[1] in created], offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def add_blocks(bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...], bev: float) -> None:
    bverts: set[Any] = set()
    for loc, dims, mi in specs:
        for v in bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))["verts"]:
            bverts.add(v)
            for f in v.link_faces:
                f.material_index = mi
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts], offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def add_pins(bm: Any, specs: tuple[tuple[tuple[float, float, float], float, float, int], ...]) -> None:
    """Create precision round cylindrical pivot pins oriented along Y axis."""
    rot_y = Matrix.Rotation(math.pi * 0.5, 4, "X")
    for loc, rad, depth, mi in specs:
        res = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=20, radius1=rad, radius2=rad, depth=depth,
            matrix=Matrix.Translation(loc) @ rot_y,
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = mi, True


def _build_solid_fluted_cylinder(col: Any, mats: dict[str, Any], cyl_root: Any, rev_root: Any) -> tuple[Any, Any]:
    """Heavy monolithic solid 6-fluted S&W/Python stainless cylinder drum with 6 bored chambers + live -Y CNC cutaway."""
    hl, r_out, rp, n_seg = 0.5 * C.CYL_LEN_M, C.CYL_OUTER_R, C.CYL_PITCH_R, 96
    m_ss, m_cut, m_bore = mat_lookup(mats, "stainless_frame"), mat_lookup(mats, "cutaway_steel", "stainless_frame"), mat_lookup(mats, "bore_steel", "dark_blued_steel")
    xs = (
        -hl, -hl + 0.0009, -hl + 0.0038, -hl + 0.0062, -hl + 0.0095, -hl + 0.0155,
        -0.0055, -0.0032, -0.0025, 0.0, 0.0025, 0.0032, 0.0055,
        hl - 0.0160, hl - 0.0115, hl - 0.0085, hl - 0.0052, hl - 0.0014, hl,
    )
    bm_d, rings = bmesh.new(), []
    for x in xs:
        ch_end = 0.00085 if x <= -hl + 1e-4 else (0.00125 if x >= hl - 1e-4 else 0.0)
        fx = min(1.0, max(0.0, (x - (-hl + 0.0046)) / 0.0042)) * min(1.0, max(0.0, ((hl - 0.0082) - x) / 0.0048))
        fx = fx * fx * (3.0 - 2.0 * fx)
        in_nx, ring = abs(x) <= 0.00265, []
        for k in range(n_seg):
            th = 2.0 * math.pi * k / float(n_seg)
            deg, ro = (math.degrees(th) + 360.0) % 360.0, r_out - ch_end
            fd = min(abs(((deg - 60.0 * i + 180.0) % 360.0) - 180.0) for i in range(6))
            if fx > 0.0 and fd < 15.5:
                ro -= 0.00265 * fx * (max(0.0, math.cos(0.5 * math.pi * (fd / 15.5))) ** 1.35)
            if in_nx:
                nds = min((((deg - (30.0 + 60.0 * i) + 180.0) % 360.0) - 180.0 for i in range(6)), key=abs)
                if abs(nds) < 5.2:
                    ro -= 0.00235
                elif 5.2 <= nds < 14.5:
                    ro -= 0.00135 * max(0.0, 1.0 - (nds - 5.2) / 9.3)
            ring.append(bm_d.verts.new((x, ro * math.cos(th), ro * math.sin(th))))
        rings.append(ring)
    for ix in range(len(rings) - 1):
        r0, r1, sm = rings[ix], rings[ix + 1], not (abs(xs[ix]) <= 0.0033 and abs(xs[ix + 1]) <= 0.0033)
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm_d.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index, f.smooth = 0, sm
    p0, p1 = bm_d.verts.new((-hl, 0.0, 0.0)), bm_d.verts.new((hl, 0.0, 0.0))
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm_d.faces.new((p0, rings[0][kn], rings[0][k])).material_index = 0
        bm_d.faces.new((rings[-1][k], rings[-1][kn], p1)).material_index = 0
    cyl_obj = finish_bmesh("Hero_Fluted_Cylinder", bm_d, (m_ss, m_cut, m_bore), col, parent=cyl_root, cast_shadow=True)

    # 2. Pre-bake all 6 precision bored cylindrical chambers (r=0.00512m) + central arbor bore ONCE via Exact Boolean
    bm_b, rot_x = bmesh.new(), Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bore_specs = [((0.0, rp * math.cos(math.radians(90.0 + 60.0 * ci)), rp * math.sin(math.radians(90.0 + 60.0 * ci))), 0.00512, 32) for ci in range(C.CYL_CHAMBERS)] + [((0.0, 0.0, 0.0), 0.0032, 24)]
    for loc_b, rad_b, seg_b in bore_specs:
        res = bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=seg_b, radius1=rad_b, radius2=rad_b, depth=C.CYL_LEN_M + 0.012, matrix=Matrix.Translation(loc_b) @ rot_x)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = 0, True
    bore_cut = finish_bmesh("_Tmp_Cyl_Bores", bm_b, m_bore, col, parent=cyl_root, cast_shadow=False)
    mod_b = cyl_obj.modifiers.new("Bake_Chambers", "BOOLEAN")
    mod_b.operation, mod_b.solver, mod_b.object = "DIFFERENCE", "EXACT", bore_cut
    bpy.context.view_layer.update()
    baked_me = bpy.data.meshes.new_from_object(cyl_obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old_me, bc_me = cyl_obj.data, bore_cut.data
    cyl_obj.modifiers.remove(mod_b)
    cyl_obj.data = baked_me
    bpy.data.objects.remove(bore_cut, do_unlink=True)
    for m_tmp in (old_me, bc_me):
        if m_tmp.users == 0:
            bpy.data.meshes.remove(m_tmp)

    # 3. Solid central stainless arbor & front ejector rod running cleanly through center bore
    bm_ar = bmesh.new()
    revolve_x(bm_ar, ((-hl - 0.003, 0.0, 0), (-hl - 0.003, 0.0030, 0), (hl, 0.0030, 0), (hl, 0.0027, 0), (hl + 0.016, 0.0027, 0), (hl + 0.016, 0.0, 0)), segs=28)
    arbor_obj = finish_bmesh("Hero_Cylinder_Arbor", bm_ar, m_ss, col, parent=cyl_root, cast_shadow=True)

    # 4. Fixed camera-facing -Y concentric radial-sector CNC cutaway (r in [0.0126, 0.0280], th in [88, 244] deg)
    bm_cw = bmesh.new()
    x0_c, x1_c, r_in_c, r_out_c, n_arc = C.CYL_CENTER_X - hl + 0.0044, C.CYL_CENTER_X + hl - 0.0044, 0.0126, 0.0280, 28
    in0, in1, ou0, ou1 = [], [], [], []
    for k in range(n_arc + 1):
        a = math.radians(88.0 + 156.0 * (k / float(n_arc)))
        ca, sa = math.cos(a), math.sin(a)
        in0.append(bm_cw.verts.new((x0_c, r_in_c * ca, C.CYL_AXIS_Z + r_in_c * sa)))
        in1.append(bm_cw.verts.new((x1_c, r_in_c * ca, C.CYL_AXIS_Z + r_in_c * sa)))
        ou0.append(bm_cw.verts.new((x0_c, r_out_c * ca, C.CYL_AXIS_Z + r_out_c * sa)))
        ou1.append(bm_cw.verts.new((x1_c, r_out_c * ca, C.CYL_AXIS_Z + r_out_c * sa)))
    for k in range(n_arc):
        for quad in ((ou0[k], ou0[k + 1], ou1[k + 1], ou1[k]), (in0[k + 1], in0[k], in1[k], in1[k + 1]), (in0[k], in0[k + 1], ou0[k + 1], ou0[k]), (ou1[k], ou1[k + 1], in1[k + 1], in1[k])):
            bm_cw.faces.new(quad)
    bm_cw.faces.new((in0[0], ou0[0], ou1[0], in1[0]))
    bm_cw.faces.new((ou0[-1], in0[-1], in1[-1], ou1[-1]))
    cut_box = finish_bmesh("Hero_Cyl_CNC_Cutter", bm_cw, m_cut, col, parent=rev_root, cast_shadow=False)
    cut_box.hide_render = cut_box.hide_viewport = True
    mod_cw = cyl_obj.modifiers.new("CNC_Cutaway_Window", "BOOLEAN")
    mod_cw.operation, mod_cw.solver, mod_cw.object = "DIFFERENCE", "EXACT", cut_box
    return cyl_obj, arbor_obj


def build_cylinder_and_ammo(col: Any, mats: dict[str, Any], rev_root: Any) -> dict[str, Any]:
    """Heavy solid 6-fluted CNC cutaway stainless cylinder + star gear + 6 sleek .357 Magnum JHP cartridges."""
    cyl_root = make_empty("Cylinder_Root", (C.CYL_CENTER_X, C.BORE_Y, C.CYL_AXIS_Z), col, parent=rev_root)
    hl, rp = 0.5 * C.CYL_LEN_M, C.CYL_PITCH_R
    cyl_obj, arbor_obj = _build_solid_fluted_cylinder(col, mats, cyl_root, rev_root)

    # 2. Machined phosphor-bronze 6-tooth star ratchet gear
    bm_st = bmesh.new()
    rx0, rx1 = (C.STAR_RATCHET_X - C.CYL_CENTER_X) - 0.0018, (C.STAR_RATCHET_X - C.CYL_CENTER_X) + 0.0018
    s_pts = [
        (r * math.cos(a), r * math.sin(a)) for k in range(6)
        for r, a in ((0.0040, math.radians(60.0 * k + 10.0)), (0.0094, math.radians(60.0 * k + 28.0)), (0.0040, math.radians(60.0 * k + 48.0)))
    ]
    sv0, sv1 = [bm_st.verts.new((rx0, y, z)) for y, z in s_pts], [bm_st.verts.new((rx1, y, z)) for y, z in s_pts]
    bm_st.faces.new(list(reversed(sv0)))
    bm_st.faces.new(sv1)
    for i in range(len(s_pts)):
        j = (i + 1) % len(s_pts)
        bm_st.faces.new((sv0[i], sv0[j], sv1[j], sv1[i]))
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.00020, segments=2, affect="EDGES", clamp_overlap=True)
    star_obj = finish_bmesh("Hero_Star_Ratchet", bm_st, mat_lookup(mats, "ratchet_bronze", "clockwork_gold"), col, parent=cyl_root)

    # 3. ALL SIX sleek dimensionally authentic .357 Magnum cartridges (~71% slender straight brass case + ~29% tapered JHP ogive)
    # Material slots: 0=brass_casing, 1=copper_bullet, 2=primer_chrome, 3=lead_core, 4=dark_blued_steel
    case_p = (
        (-0.0002, 0.0, 2), (-0.0002, 0.00205, 2), (0.00005, 0.00215, 4), (0.00005, 0.00242, 4),
        (0.0, 0.00525, 0), (0.0003, 0.00542, 0), (0.00125, 0.00542, 0), (0.00148, 0.00442, 0),
        (0.00215, 0.00442, 0), (0.00245, 0.00468, 0), (0.0342, 0.00460, 0), (0.0351, 0.00438, 0),
        (0.0352, 0.00412, 4), (0.0290, 0.00412, 4), (0.0290, 0.0, 4),
    )
    # Sleek 12-station tangent-ogive .357 copper-jacketed JHP bullet (base tucked in case, crisp cannelure, graceful tapered nose)
    bul_p = (
        (-0.0076, 0.0, 1), (-0.0076, 0.00426, 1), (-0.0040, 0.00432, 1), (-0.0038, 0.00398, 4),
        (-0.0029, 0.00398, 4), (-0.0027, 0.00432, 1), (-0.0004, 0.00432, 1), (0.0015, 0.00414, 1),
        (0.0033, 0.00378, 1), (0.0051, 0.00328, 1), (0.0068, 0.00270, 1), (0.0082, 0.00214, 1),
        (0.0084, 0.00204, 3), (0.0094, 0.00160, 3), (0.0102, 0.00122, 3), (0.0101, 0.00086, 3),
        (0.0076, 0.00062, 3), (0.0076, 0.0, 3),
    )
    bm_ammo = bmesh.new()
    for ci in range(C.CYL_CHAMBERS):
        deg = 90.0 + 60.0 * ci
        cy, cz = rp * math.cos(math.radians(deg)), rp * math.sin(math.radians(deg))
        revolve_x(bm_ammo, case_p, segs=36, xform=Matrix.Translation((-hl, cy, cz)))
        if abs(deg - FIRE_CHAMBER_START_DEG) > 1.0:
            revolve_x(bm_ammo, bul_p, segs=36, xform=Matrix.Translation((C.BULLET_SEAT_X - C.CYL_CENTER_X, cy, cz)))
    ammo_obj = finish_bmesh(
        "Hero_Cylinder_Cartridges", bm_ammo,
        (mat_lookup(mats, "brass_casing"), mat_lookup(mats, "copper_bullet"), mat_lookup(mats, "primer_chrome"),
         mat_lookup(mats, "lead_core", "dark_blued_steel"), mat_lookup(mats, "dark_blued_steel")),
        col, parent=cyl_root,
    )
    # Active firing .357 JHP projectile (slots: 0=copper_bullet, 1=lead_core, 2=dark_blued_steel) + helical rifling grooves
    act_map = {1: 0, 3: 1, 4: 2}
    bm_bul = bmesh.new()
    revolve_x(bm_bul, tuple((x, r, act_map[m]) for x, r, m in bul_p), segs=40, rifling=True)
    active_bul = finish_bmesh(
        "Hero_Active_Bullet_357", bm_bul,
        (mat_lookup(mats, "copper_bullet"), mat_lookup(mats, "lead_core", "dark_blued_steel"), mat_lookup(mats, "dark_blued_steel")),
        col,
    )
    return {
        "cyl_root": cyl_root, "cylinder": cyl_obj, "cyl_hardware": arbor_obj,
        "star_ratchet": star_obj, "cartridges": ammo_obj, "active_bullet": active_bul,
    }


def _build_helical_spring(name: str, p0: Vector, p1: Vector, mat: Any, col: Any, parent: Any) -> Any:
    vec, coils, pts_per, segs, cr, wr = p1 - p0, 16, 12, 8, 0.0026, 0.00064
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
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    obj = finish_bmesh(name, bm, mat, col, parent=parent)
    obj.location, obj.rotation_euler = tuple(p0), Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized()).to_euler("XYZ")
    return obj


def build_clockwork(col: Any, mats: dict[str, Any], rev_root: Any) -> dict[str, Any]:
    """High-contrast precision DA clockwork with round machined pivot pins & distinct metallic finishes."""
    m_tr, m_gd = mat_lookup(mats, "trigger_steel", "dark_blued_steel"), mat_lookup(mats, "hand_gold_tin", "clockwork_gold")
    m_lk, m_hm, m_ss = mat_lookup(mats, "lockup_steel"), mat_lookup(mats, "hammer_tool_steel", "stainless_frame"), mat_lookup(mats, "stainless_frame")

    trig_piv, bm_t = make_empty("DA_Trigger_Pivot", C.TRIGGER_PIVOT, col, parent=rev_root), bmesh.new()
    extrude_xz(bm_t, (
        (-0.0045, 0.0065), (0.0065, 0.0060), (0.0085, -0.0030), (0.0062, -0.0155), (0.0085, -0.0275),
        (0.0125, -0.0345), (0.0072, -0.0360), (0.0018, -0.0260), (0.0002, -0.0140), (-0.0035, -0.0055), (-0.0125, -0.0020), (-0.0120, 0.0050),
    ), -0.0032, 0.0024, 0, 0.00038)
    add_pins(bm_t, (((0.0, -0.0012, 0.0), 0.0028, 0.0086, 1), ((-0.0065, -0.0028, 0.0042), 0.0020, 0.0052, 1)))
    trig_obj = finish_bmesh("DA_Trigger", bm_t, (m_tr, m_gd), col, parent=trig_piv)

    hand_rig, bm_h = make_empty("DA_Hand_Rig", C.HAND_PIVOT_BASE, col, parent=rev_root), bmesh.new()
    extrude_xz(bm_h, ((-0.0028, -0.0022), (0.0026, -0.0022), (0.0035, 0.0180), (0.0058, 0.0250), (0.0018, 0.0282), (-0.0024, 0.0215)), -0.0028, 0.0006, 0, 0.00024)
    add_pins(bm_h, (((0.0, -0.0018, 0.0005), 0.0016, 0.0042, 1),))
    hand_obj = finish_bmesh("DA_Ratchet_Hand", bm_h, (m_gd, m_ss), col, parent=hand_rig)

    bolt_rig, bm_sb = make_empty("DA_Stop_Bolt_Rig", (C.STOP_BOLT_X, -0.0014, C.STOP_BOLT_LOCKED_Z), col, parent=rev_root), bmesh.new()
    extrude_xz(bm_sb, ((-0.0028, 0.0005), (0.0028, 0.0005), (0.0036, -0.0038), (0.0092, -0.0055), (0.0086, -0.0092), (-0.0128, -0.0084), (-0.0128, -0.0046), (-0.0038, -0.0036)), -0.0028, 0.0028, 0, 0.00028)
    add_pins(bm_sb, (((-0.0088, -0.0014, -0.0066), 0.0018, 0.0068, 1),))
    bolt_obj = finish_bmesh("DA_Stop_Bolt", bm_sb, (m_lk, m_ss), col, parent=bolt_rig)

    ham_piv, bm_hm = make_empty("DA_Hammer_Pivot", C.HAMMER_PIVOT, col, parent=rev_root), bmesh.new()
    extrude_xz(bm_hm, (
        (-0.0075, -0.0080), (0.0085, -0.0060), (0.0145, 0.0085), (0.0238, 0.0285), (0.0242, 0.0398),
        (0.0135, 0.0418), (0.0025, 0.0405), (-0.0115, 0.0480), (-0.0142, 0.0432), (-0.0025, 0.0315), (-0.0070, 0.0140),
    ), -0.0034, 0.0028, 0, 0.00045)
    add_pins(bm_hm, (((0.0, -0.0012, 0.0), 0.0034, 0.0088, 1), ((0.0148, -0.0018, 0.0022), 0.0022, 0.0060, 1)))
    add_blocks(bm_hm, (((-0.0068, -0.0004, 0.0446), (0.0090, 0.0066, 0.0022), 0),), 0.0003)
    ham_obj = finish_bmesh("DA_Spur_Hammer", bm_hm, (m_hm, m_gd), col, parent=ham_piv)

    tbar_rig, bm_tb = make_empty("DA_Transfer_Bar_Rig", (C.TRANSFER_BAR_X, -0.0024, -0.0360), col, parent=rev_root), bmesh.new()
    add_blocks(bm_tb, (((0.0, 0.0, 0.0135), (0.0028, 0.0036, 0.0295), 0), ((0.0038, 0.0014, 0.0362), (0.0080, 0.0024, 0.0024), 1)), 0.00024)
    tbar_obj = finish_bmesh("DA_Transfer_Bar", bm_tb, (m_hm, m_gd), col, parent=tbar_rig)

    ms_p0, ms_p1 = Vector((-0.107, -0.0010, -0.086)), Vector((-0.084, -0.0010, -0.044))
    mainspring = _build_helical_spring("DA_Mainspring", ms_p0, ms_p1, m_tr, col, rev_root)
    bm_st = bmesh.new()
    revolve_x(bm_st, ((0.0, 0.0, 0), (0.0, 0.0013, 0), ((ms_p1 - ms_p0).length + 0.007, 0.0013, 0), ((ms_p1 - ms_p0).length + 0.007, 0.0, 0)), segs=16)
    strut = finish_bmesh("DA_Mainspring_Strut", bm_st, m_ss, col, parent=rev_root)
    strut.location, strut.rotation_euler = tuple(ms_p0), Vector((1.0, 0.0, 0.0)).rotation_difference((ms_p1 - ms_p0).normalized()).to_euler("XYZ")
    return {
        "trigger_pivot": trig_piv, "trigger": trig_obj, "hand_rig": hand_rig, "hand": hand_obj,
        "stop_bolt_rig": bolt_rig, "stop_bolt": bolt_obj, "hammer_pivot": ham_piv, "hammer": ham_obj,
        "transfer_bar_rig": tbar_rig, "transfer_bar": tbar_obj, "mainspring": mainspring, "mainspring_strut": strut,
    }
