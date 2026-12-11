"""hero_revolver_parts.py — Crystal X-Ray Fluted Cylinder, 6 Vivid .357 Cartridges & Precision DA Clockwork (<= 245 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import revolver_contract as C
import studio_animation as SA

FIRE_CHAMBER_START_DEG = 150.0  # Camera-facing -Y upper flank -> rotates 60 deg to 90 deg dead top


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
                rr = r + (0.00014 * math.sin(6.0 * th + 160.0 * x) if (rifling and -0.0055 <= x <= 0.0028) else 0.0)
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
                f.material_index = mi
                f.smooth = True


def build_cylinder_and_ammo(col: Any, mats: dict[str, Any], rev_root: Any) -> dict[str, Any]:
    """Crystal X-ray 48-seg fluted sapphire-glass cylinder + stainless end-rings/notches + bronze star gear + 6 .357 rounds."""
    cyl_root = make_empty("Cylinder_Root", (C.CYL_CENTER_X, C.BORE_Y, C.CYL_AXIS_Z), col, parent=rev_root)
    hl, r_out, rp, n_seg = 0.5 * C.CYL_LEN_M, C.CYL_OUTER_R, C.CYL_PITCH_R, 48

    # 1. Crystal-clear optical sapphire-glass fluted cylinder body (cast_shadow=False -> 100% vivid lit cartridges)
    x_glass = (-hl + 0.0020, -0.0205, -0.0155, -0.0032, -0.0024, 0.0024, 0.0032, 0.0155, 0.0205, hl - 0.0020)
    bm_gl, rings = bmesh.new(), []
    for x in x_glass:
        ring = []
        for k in range(n_seg):
            th = 2.0 * math.pi * k / n_seg
            deg = (math.degrees(th) + 360.0) % 360.0
            fd = min(abs(((deg - 60.0 * i + 180.0) % 360.0) - 180.0) for i in range(6))
            nd = min(abs(((deg - (30.0 + 60.0 * i) + 180.0) % 360.0) - 180.0) for i in range(6))
            r = r_out
            if -0.0200 <= x <= 0.0200 and fd < 16.0:
                ax_w = SA.smoothstep(-0.0200, -0.0155, x) * (1.0 - SA.smoothstep(0.0155, 0.0200, x))
                r -= 0.0030 * ax_w * (max(0.0, math.cos(0.5 * math.pi * (fd / 16.0))) ** 1.35)
            if -0.0028 <= x <= 0.0028 and nd < 8.5:
                r -= 0.0024 * (1.0 if abs(x) <= 0.0025 else 0.35)
            ring.append(bm_gl.verts.new((x, r * math.cos(th), r * math.sin(th))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            f = bm_gl.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            f.material_index, f.smooth = 0, True
    cyl_obj = finish_bmesh("Hero_Fluted_Cylinder", bm_gl, mat_lookup(mats, "crystal_cylinder_glass"), col, parent=cyl_root, cast_shadow=False)

    # 2. Brushed-stainless end-rings, narrow front/rear chamber collars, slim locking-notch rims & arbor shaft
    bm_hw = bmesh.new()
    for x0, x1 in ((-hl, -hl + 0.0022), (hl - 0.0022, hl)):
        revolve_x(bm_hw, (
            (x0, r_out - 0.0034, 0), (x0, r_out - 0.0007, 0), (x0 + 0.0005, r_out, 0),
            (x1 - 0.0005, r_out, 0), (x1, r_out - 0.0006, 0), (x1, r_out - 0.0034, 0), (x0, r_out - 0.0034, 0),
        ), segs=n_seg)
    for ci in range(C.CYL_CHAMBERS):
        th = math.radians(90.0 + 60.0 * ci)
        cy, cz = rp * math.cos(th), rp * math.sin(th)
        for rx0, rx1 in ((-hl - 0.0001, -hl + 0.0022), (hl - 0.0022, hl + 0.0001)):
            revolve_x(bm_hw, (
                (rx0, 0.00575, 0), (rx0, 0.00496, 0), (rx1, 0.00496, 0), (rx1, 0.00575, 0), (rx0, 0.00575, 0),
            ), segs=28, xform=Matrix.Translation((0.0, cy, cz)))
        # Slim machined stainless twin notch-edge rails (zero visual obstruction over brass cartridges!)
        nth = math.radians(30.0 + 60.0 * ci)
        for sx in (-0.0029, 0.0029):
            nmat = Matrix.Rotation(nth, 4, "X") @ Matrix.Translation((sx, r_out - 0.0007, 0.0)) @ Matrix.Diagonal((0.0008, 0.0014, 0.0048, 1.0))
            for v in bmesh.ops.create_cube(bm_hw, size=1.0, matrix=nmat)["verts"]:
                for f in v.link_faces:
                    f.material_index = 0
    revolve_x(bm_hw, ((-hl - 0.003, 0.0, 0), (-hl - 0.003, 0.0029, 0), (hl + 0.016, 0.0029, 0), (hl + 0.016, 0.0, 0)), segs=24)
    cyl_hw = finish_bmesh("Hero_Cylinder_Hardware", bm_hw, mat_lookup(mats, "stainless_frame"), col, parent=cyl_root)

    # 3. Machined phosphor-bronze 6-tooth star ratchet gear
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

    # 4. ALL SIX gleaming .357 Magnum cartridges: bright silver primer + polished brass case + copper JHP bullet
    case_p = (
        (-0.0002, 0.0, 2), (-0.0002, 0.00215, 2), (0.0001, 0.00235, 2),
        (0.0001, 0.00235, 0), (0.0, 0.00555, 0), (0.0015, 0.00555, 0),
        (0.0017, 0.00486, 0), (0.0315, 0.00486, 0), (0.0327, 0.00472, 0),
        (0.0327, 0.00438, 0), (0.0290, 0.00438, 0), (0.0290, 0.0, 0),
    )
    bul_p = (
        (-0.0065, 0.0, 1), (-0.0065, 0.00452, 1), (-0.0006, 0.00456, 1),
        (0.0000, 0.00426, 1), (0.0006, 0.00456, 1), (0.0026, 0.00452, 1),
        (0.0056, 0.00408, 1), (0.0080, 0.00295, 1), (0.0096, 0.00168, 1),
        (0.0098, 0.00125, 1), (0.0076, 0.00085, 1), (0.0076, 0.0, 1),
    )
    bm_ammo = bmesh.new()
    for ci in range(C.CYL_CHAMBERS):
        deg = 90.0 + 60.0 * ci
        cy, cz = rp * math.cos(math.radians(deg)), rp * math.sin(math.radians(deg))
        revolve_x(bm_ammo, case_p, segs=32, xform=Matrix.Translation((-hl, cy, cz)))
        if abs(deg - FIRE_CHAMBER_START_DEG) > 1.0:
            revolve_x(bm_ammo, bul_p, segs=32, xform=Matrix.Translation((C.BULLET_SEAT_X - C.CYL_CENTER_X, cy, cz)))
    ammo_obj = finish_bmesh(
        "Hero_Cylinder_Cartridges", bm_ammo,
        (mat_lookup(mats, "brass_casing"), mat_lookup(mats, "copper_bullet"), mat_lookup(mats, "primer_chrome", "stainless_frame")),
        col, parent=cyl_root,
    )
    bm_bul = bmesh.new()
    revolve_x(bm_bul, tuple((x, r, 0) for x, r, _ in bul_p), segs=36, rifling=True)
    active_bul = finish_bmesh("Hero_Active_Bullet_357", bm_bul, mat_lookup(mats, "copper_bullet"), col)
    return {"cyl_root": cyl_root, "cylinder": cyl_obj, "cyl_hardware": cyl_hw, "star_ratchet": star_obj, "cartridges": ammo_obj, "active_bullet": active_bul}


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
    m_tr = mat_lookup(mats, "trigger_steel", "dark_blued_steel")
    m_gd = mat_lookup(mats, "hand_gold_tin", "clockwork_gold")
    m_lk = mat_lookup(mats, "lockup_steel")
    m_hm = mat_lookup(mats, "hammer_tool_steel", "stainless_frame")
    m_ss = mat_lookup(mats, "stainless_frame")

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
