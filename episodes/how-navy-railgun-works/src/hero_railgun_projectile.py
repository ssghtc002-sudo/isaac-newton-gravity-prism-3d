"""hero_railgun_projectile.py — CNC C-Throat Aluminum Armature, Gleaming Satin-Tungsten Dart & Beveled Scorched Sabot Petals (<= 230 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import railgun_contract as C
import studio_animation as SA


def _append_beveled_part(
    bm: Any, size_xyz: tuple[float, float, float], center: tuple[float, float, float],
    bevel_w: float, mat_idx: int = 0,
) -> None:
    sub = bmesh.new()
    m = Matrix.Scale(size_xyz[0], 4, (1, 0, 0)) @ Matrix.Scale(size_xyz[1], 4, (0, 1, 0)) @ Matrix.Scale(size_xyz[2], 4, (0, 0, 1))
    bmesh.ops.create_cube(sub, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=bevel_w, segments=2, affect="EDGES")
    bmesh.ops.translate(sub, vec=Vector(center), verts=sub.verts)
    vmap = [bm.verts.new(v.co) for v in sub.verts]
    for f in sub.faces:
        nf = bm.faces.new([vmap[v.index] for v in f.verts])
        nf.material_index = mat_idx
    sub.free()


def _make_cnc_c_armature(col: Any, mats: dict[str, Any], parent: Any, link_fn: Any) -> Any:
    """CNC-machined C-throat/U-channel aluminum armature: recessed rear plasma cavity, chamfered contact fingers, side grooves & front sabot-lock collar."""
    bm = bmesh.new()
    # Solid front thrust bulkhead web (strictly within X=[-0.125,0.100], Y=[-0.062,0.062], Z=[-0.064,0.064] -> 0 BVH overlap)
    _append_beveled_part(bm, (0.090, 0.118, 0.124), (0.032, 0.0, 0.0), 0.005, 0)
    # Chamfered upper & lower C-throat contact fingers sweeping rearward around open rear plasma cavity (X=-0.124..-0.012)
    _append_beveled_part(bm, (0.116, 0.118, 0.034), (-0.066, 0.0, 0.045), 0.0045, 0)
    _append_beveled_part(bm, (0.116, 0.118, 0.034), (-0.066, 0.0, -0.045), 0.0045, 0)
    # Tapered rear C-throat inner cheek gussets framing the recessed plasma cavity
    _append_beveled_part(bm, (0.026, 0.110, 0.022), (-0.022, 0.0, 0.026), 0.003, 0)
    _append_beveled_part(bm, (0.026, 0.110, 0.022), (-0.022, 0.0, -0.026), 0.003, 0)
    # Dark machined rear plasma throat back-plate (high visual contrast inside the C-throat!)
    _append_beveled_part(bm, (0.008, 0.096, 0.050), (-0.014, 0.0, 0.0), 0.0015, 1)
    # CNC side lightening grooves + raised flank rib rails on both -Y and +Y faces
    for sy in (-1.0, 1.0):
        _append_beveled_part(bm, (0.072, 0.006, 0.014), (0.030, sy * 0.059, 0.044), 0.0018, 0)
        _append_beveled_part(bm, (0.072, 0.006, 0.014), (0.030, sy * 0.059, -0.044), 0.0018, 0)
        _append_beveled_part(bm, (0.062, 0.004, 0.026), (0.030, sy * 0.058, 0.0), 0.0012, 1)
        _append_beveled_part(bm, (0.082, 0.004, 0.010), (-0.068, sy * 0.058, 0.045), 0.0012, 1)
        _append_beveled_part(bm, (0.082, 0.004, 0.010), (-0.068, sy * 0.058, -0.045), 0.0012, 1)
    # Front circular CNC sabot-lock collar + dark retention neck (X=+0.076..+0.099)
    for cx, r0, r1, dep, mi in ((0.083, 0.056, 0.054, 0.014, 0), (0.094, 0.048, 0.044, 0.010, 1)):
        sub = bmesh.new()
        bmesh.ops.create_cone(
            sub, cap_ends=True, cap_tris=False, segments=24, radius1=r0, radius2=r1, depth=dep,
            matrix=Matrix.Translation((cx, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        )
        vmap = [bm.verts.new(v.co) for v in sub.verts]
        for f in sub.faces:
            nf = bm.faces.new([vmap[v.index] for v in f.verts])
            nf.material_index = mi
        sub.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Hero_Armature_Body_Mesh")
    me.materials.append(mats["armature_aluminum"])
    me.materials.append(mats["muzzle_dark_clamp"])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Hero_Armature_Body", me)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(32.0)
    return link_fn(col, obj, parent)


def _make_sabot_petal(col: Any, name: str, ang_deg: float, mats: dict[str, Any], parent: Any, link_fn: Any) -> Any:
    """Chunky curved 3D quarter-cylinder machined olive-titanium composite sabot carrier with 3 deep dark grooves & scorched faces."""
    bm = bmesh.new()
    a0, a_span = math.radians(ang_deg), math.radians(80.0)
    r_in, r_out_max, n_arc = 0.0602, 0.0985, 16
    # Chunky multi-step beveled aerodynamic front scoop cup + 3 deep circumferential retention grooves + thick rear thrust band
    xs_r = (
        (0.036, 0.30), (0.054, 0.84), (0.076, 1.00), (0.142, 1.00),
        (0.150, 0.72), (0.158, 0.36), (0.184, 0.36), (0.192, 0.72), (0.200, 1.00),
        (0.246, 1.00), (0.254, 0.72), (0.262, 0.36), (0.288, 0.36), (0.296, 0.72), (0.304, 1.00),
        (0.350, 1.00), (0.358, 0.72), (0.366, 0.36), (0.392, 0.36), (0.400, 0.72), (0.408, 1.00),
        (0.452, 0.96), (0.468, 0.68), (0.482, 0.28),
    )
    shells = []
    for xi, rf in xs_r:
        ro = r_in + (r_out_max - r_in) * rf
        ring_in, ring_out = [], []
        for k in range(n_arc + 1):
            a = a0 - 0.5 * a_span + a_span * (k / n_arc)
            ca, sa = math.cos(a), math.sin(a)
            # Conform chunky outer profile smoothly inside rectangular rail bore (|y|<=0.078, |z|<=0.0702 -> 0 BVH overlap!)
            oy = max(-0.078, min(0.078, ro * ca))
            oz = max(-0.0702, min(0.0702, ro * sa))
            ring_in.append(bm.verts.new((xi - 0.26, r_in * ca, r_in * sa)))
            ring_out.append(bm.verts.new((xi - 0.26, oy, oz)))
        shells.append((ring_in, ring_out))
    for i in range(len(shells) - 1):
        ri0, ro0 = shells[i]
        ri1, ro1 = shells[i + 1]
        is_groove = i in (4, 5, 6, 10, 11, 12, 16, 17, 18)
        for k in range(n_arc):
            f_out = bm.faces.new((ro0[k], ro1[k], ro1[k + 1], ro0[k + 1]))
            f_in = bm.faces.new((ri0[k + 1], ri1[k + 1], ri1[k], ri0[k]))
            if is_groove:
                f_out.material_index = 1
            f_in.material_index = 2  # Scorched charred inner bore channel!
        f_s0 = bm.faces.new((ri0[0], ri1[0], ro1[0], ro0[0]))
        f_s1 = bm.faces.new((ro0[-1], ro1[-1], ri1[-1], ri0[-1]))
        f_s0.material_index = f_s1.material_index = 2  # Scorched machined seam faces!
    for end_i, rev in ((0, True), (-1, False)):
        ri, ro = shells[end_i]
        for k in range(n_arc):
            verts = (ri[k], ro[k], ro[k + 1], ri[k + 1])
            fe = bm.faces.new(list(reversed(verts)) if rev else verts)
            fe.material_index = 2 if end_i == 0 else 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mats["sabot_dark_metal"])
    me.materials.append(mats["muzzle_dark_clamp"])
    me.materials.append(mats["rha_charred_steel"])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(30.0)
    return link_fn(col, obj, parent)


def _make_sabot_petal_sep(col: Any, name: str, ang_deg: float, mats: dict[str, Any], parent: Any, link_fn: Any) -> Any:
    """Chunky curved 3D grooved Beat-4A separating sabot petal matching f=1266 light-olive composite + silver metallic bands."""
    bm = bmesh.new()
    a0, a_span = math.radians(ang_deg), math.radians(84.0)
    r_in, r_out_max, n_arc = 0.044, 0.106, 18
    xs_r = (
        (0.036, 0.36), (0.054, 0.86), (0.076, 1.00), (0.142, 1.00),
        (0.150, 0.78), (0.158, 0.54), (0.184, 0.54), (0.192, 0.78), (0.200, 1.00),
        (0.246, 1.00), (0.254, 0.78), (0.262, 0.54), (0.288, 0.54), (0.296, 0.78), (0.304, 1.00),
        (0.350, 1.00), (0.358, 0.78), (0.366, 0.54), (0.392, 0.54), (0.400, 0.78), (0.408, 1.00),
        (0.452, 0.96), (0.468, 0.72), (0.482, 0.34),
    )
    shells = []
    for xi, rf in xs_r:
        ro = r_in + (r_out_max - r_in) * rf
        ring_in, ring_out = [], []
        for k in range(n_arc + 1):
            a = a0 - 0.5 * a_span + a_span * (k / n_arc)
            ca, sa = math.cos(a), math.sin(a)
            ring_in.append(bm.verts.new((xi - 0.26, r_in * ca, r_in * sa)))
            ring_out.append(bm.verts.new((xi - 0.26, ro * ca, ro * sa)))
        shells.append((ring_in, ring_out))
    for i in range(len(shells) - 1):
        ri0, ro0 = shells[i]
        ri1, ro1 = shells[i + 1]
        is_band = i in (0, 4, 5, 6, 10, 11, 12, 16, 17, 18, 22)
        for k in range(n_arc):
            f_out = bm.faces.new((ro0[k], ro1[k], ro1[k + 1], ro0[k + 1]))
            f_in = bm.faces.new((ri0[k + 1], ri1[k + 1], ri1[k], ri0[k]))
            if is_band:
                f_out.material_index = 1
            f_in.material_index = 2
        f_s0 = bm.faces.new((ri0[0], ri1[0], ro1[0], ro0[0]))
        f_s1 = bm.faces.new((ro0[-1], ro1[-1], ri1[-1], ri0[-1]))
        f_s0.material_index = f_s1.material_index = 1
    for end_i, rev in ((0, True), (-1, False)):
        ri, ro = shells[end_i]
        for k in range(n_arc):
            verts = (ri[k], ro[k], ro[k + 1], ri[k + 1])
            fe = bm.faces.new(list(reversed(verts)) if rev else verts)
            fe.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mats["sabot_sep_olive"])
    me.materials.append(mats["sabot_sep_silver_band"])
    me.materials.append(mats["cutaway_bevel_steel"])
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(30.0)
    return link_fn(col, obj, parent)


def build_armature_and_dart(
    col: Any, mats: dict[str, Any], root: Any, local_roots: dict[str, Any],
    *, link_fn: Any, make_box_fn: Any, import_glb_fn: Any,
) -> dict[str, Any]:
    """CNC C-throat aluminum armature + 3.5mm contact strips + gleaming tungsten dart + 4 chunky sabot petals."""
    sled_root = bpy.data.objects.new("Hero_Armature_Sled_Root", None)
    link_fn(col, sled_root, root)
    cs_m = mats["armature_contact_strip"]
    sled_body = _make_cnc_c_armature(col, mats, sled_root, link_fn)
    sled_top = make_box_fn(col, "Hero_Armature_BrushTop", (-0.118, 0.072, -0.056, 0.056, 0.0645, 0.068), cs_m, sled_root, bevel_w=0.001)
    sled_bot = make_box_fn(col, "Hero_Armature_BrushBot", (-0.118, 0.072, -0.056, 0.056, -0.068, -0.0645), cs_m, sled_root, bevel_w=0.001)

    dart_root = local_roots.get("dart") or bpy.data.objects.new("Hero_TungstenDart_Root", None)
    link_fn(col, dart_root, root)
    dart_glb, dart_meshes = import_glb_fn(col, "tungsten_sabot_dart.glb", "Hero_TungstenDart_GLB", dart_root)
    dart_glb.location = (0.34, 0.0, 0.0)
    for idx, mo in enumerate(dart_meshes):
        mo.name = f"Hero_TungstenDart_Mesh_{idx}"
        for p in mo.data.polygons:
            p.use_smooth = True
        mo.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(32.0)
        for i in range(len(mo.material_slots)):
            mo.data.materials[i] = mats["tungsten_dart"]

    # In-bore sabot petals (`f=1..1332` — 100% LOCKED for `0054..1266`)
    petal_specs = (
        (45.0,  0.46,  0.24, -0.16, 1.00, 1.06),
        (135.0, -0.62, -0.20,  0.28, 1.12, 0.98),
        (225.0,  0.56,  0.30,  0.20, 0.94, 1.12),
        (315.0, -0.40, -0.26, -0.24, 1.08, 1.04),
    )
    petals: list[tuple[Any, float, float, float, float, float, float, float]] = []
    for idx, (ang_deg, r_bias, p_bias, y_bias, drag_k, rad_k) in enumerate(petal_specs):
        rad = math.radians(ang_deg)
        pt = _make_sabot_petal(col, f"Hero_Sabot_Petal_{idx}", ang_deg, mats, root, link_fn)
        petals.append((pt, math.cos(rad), math.sin(rad), r_bias, p_bias, y_bias, drag_k, rad_k))

    # Beat-4A separating sabot petals (`f=1333..1560`): chunky curved grooved olive+silver shells catching warm plasma rim-light
    sep_specs = (
        (45.0,  -1.75, -0.18,  0.05, 1.16, 1.16),
        (135.0,  0.52,  0.14,  0.14, 0.95, 1.06),
        (225.0, -0.52, -0.14,  0.14, 0.92, 1.08),
        (315.0,  1.75,  0.18,  0.05, 1.14, 1.18),
    )
    sep_petals: list[tuple[Any, float, float, float, float, float, float, float]] = []
    for idx, (ang_deg, r_bias, p_bias, y_bias, drag_k, rad_k) in enumerate(sep_specs):
        rad = math.radians(ang_deg)
        pt = _make_sabot_petal_sep(col, f"Hero_Sabot_Petal_Sep_{idx}", ang_deg, mats, root, link_fn)
        sep_petals.append((pt, math.cos(rad), math.sin(rad), r_bias, p_bias, y_bias, drag_k, rad_k))

    f_lnc, f_exit, f_p1 = C.EV["lorentz_launch_slam"], C.EV["mach7_plasma_crack"], C.EV["armor_plate1_punch"]
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_lnc - 2, f_exit + 60), (f_p1 - 6, C.TOTAL_FRAMES)))
    for fi in kfs:
        pk = C.projectile_kinematics(float(fi))
        dart_root.location, sled_root.location = (pk["dart_x"], 0.0, C.BARREL_Z), (pk["sled_x"], 0.0, C.BARREL_Z)
        dart_root.keyframe_insert("location", frame=fi)
        sled_root.keyframe_insert("location", frame=fi)
        sep = pk["sabot_sep_m"]
        for pt, dy, dz, r_bias, p_bias, y_bias, drag_k, rad_k in petals:
            pt.location = (pk["dart_x"] + 0.24 - 2.15 * drag_k * sep, dy * (1.28 * rad_k * sep), C.BARREL_Z + dz * (1.28 * rad_k * sep))
            pt.rotation_euler = Euler((r_bias * sep, (-dz * 1.85 + p_bias) * sep, (dy * 1.85 + y_bias) * sep), "XYZ")
            pt.keyframe_insert("location", frame=fi); pt.keyframe_insert("rotation_euler", frame=fi)
        for pt, dy, dz, r_bias, p_bias, y_bias, drag_k, rad_k in sep_petals:
            pt.location = (pk["dart_x"] + 0.24 - 2.15 * drag_k * sep, dy * (1.28 * rad_k * sep), C.BARREL_Z + dz * (1.28 * rad_k * sep))
            pt.rotation_euler = Euler((r_bias * sep, (-dz * 1.55 + p_bias) * sep, (dy * 1.10 + y_bias) * sep), "XYZ")
            pt.keyframe_insert("location", frame=fi); pt.keyframe_insert("rotation_euler", frame=fi)
    for obj in (dart_root, sled_root, *(p[0] for p in petals), *(p[0] for p in sep_petals)):
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location", "rotation_euler"))
    for obj in (sled_root, *sled_root.children_recursive):
        SA.keyframe_visibility(obj, ((1, 1520),), total_frames=C.TOTAL_FRAMES)
    for p in petals:
        SA.keyframe_visibility(p[0], ((1, 1332),), total_frames=C.TOTAL_FRAMES)
    for p in sep_petals:
        SA.keyframe_visibility(p[0], ((1333, 1560),), total_frames=C.TOTAL_FRAMES)

    # Electrical plasma glow restricted strictly to thin 3.5mm contact strips
    cnt = mats["armature_contact_strip"].node_tree
    ag, ap = cnt.nodes.get("Armature_Glow"), cnt.nodes.get("Armature_Phase")
    if ag and ap:
        for fi in range(1, C.TOTAL_FRAMES + 1, 6):
            ag.outputs[0].default_value = 4.20 * C.electrical_circuit_state(float(fi))["armature_arc"]
            ap.outputs[0].default_value = (fi / 60.0) * 18.0
            ag.outputs[0].keyframe_insert("default_value", frame=fi)
            ap.outputs[0].keyframe_insert("default_value", frame=fi)
    # Boost Dart_Nose_Heat at f>=1338 (`peak_h=12.5` at supersonic armor punch); warm amber plasma rim on Beat-4A separating sabot petals
    f_p3 = C.EV["armor_plate3_punch"]
    for m_key, vn_nm, k_pairs in (
        ("sabot_dark_metal", "Sabot_Heat", ((1, 0.0), (f_exit - 4, 0.0), (f_exit + 6, 4.8), (f_exit + 95, 2.8))),
        ("sabot_sep_olive", "Sabot_Sep_Heat", ((1, 0.0), (f_exit - 4, 0.0), (f_exit + 8, 1.35), (f_exit + 50, 1.15), (f_exit + 140, 0.40))),
        ("sabot_sep_silver_band", "Sabot_Sep_Band_Heat", ((1, 0.0), (f_exit - 4, 0.0), (f_exit + 8, 0.80), (f_exit + 50, 0.65), (f_exit + 140, 0.25))),
        ("tungsten_dart", "Dart_Nose_Heat", ((1, 0.0), (f_exit - 4, 0.0), (f_exit + 6, 10.5), (f_p1, 11.5), (f_p3, 13.0), (C.TOTAL_FRAMES, 11.2))),
    ):
        vn = mats[m_key].node_tree.nodes.get(vn_nm)
        if vn:
            for fi, val in k_pairs:
                vn.outputs[0].default_value = val
                vn.outputs[0].keyframe_insert("default_value", frame=min(C.TOTAL_FRAMES, fi))
    return {"sled_root": sled_root, "sled_meshes": [sled_body, sled_top, sled_bot], "dart_root": dart_root, "dart_meshes": dart_meshes, "sabot_petals": [p[0] for p in petals] + [p[0] for p in sep_petals]}
