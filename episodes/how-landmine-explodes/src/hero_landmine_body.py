"""hero_landmine_body.py — Valmara-69/OZM-72 Clean CNC Cutaway, Waffle Frag, Comp-B, Boot & Tether (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import landmine_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _import_glb(col: Any, filename: str) -> dict[str, Any]:
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    out: dict[str, Any] = {}
    for name in sorted(set(bpy.data.objects.keys()) - before):
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        out[obj.name] = obj
    return out


def _mesh_obj(
    name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
    loc: tuple[float, float, float] = (0, 0, 0), flat_mat_idx: int | None = None, edge_split: bool = False,
) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = not (flat_mat_idx is not None and p.material_index == flat_mat_idx)
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    if edge_split:
        obj.modifiers.new("CNC_EdgeSplit", type="EDGE_SPLIT").split_angle = math.radians(32.0)
    col.objects.link(obj)
    return obj


def _make_lathe(
    name: str, profile: list[tuple[float, float]], segs: int, col: Any, mat: Any, parent: Any = None,
    arc_deg: float = 360.0, start_deg: float = 0.0, cut_mat: Any | None = None,
    loc: tuple[float, float, float] = (0, 0, 0), inner_mat: Any | None = None, inner_r_thresh: float = -1.0,
) -> Any:
    """Machined lathe with smooth curved walls and flat-shaded planar CNC cut faces (ZERO diagonal streaks)."""
    bm, full = bmesh.new(), arc_deg >= 359.5
    rings = []
    for i in range(segs if full else segs + 1):
        ang = math.radians(start_deg + arc_deg * (i / float(segs)))
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in profile])
    n_p = len(profile)
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % len(rings)]
        for j in range(n_p):
            jn = (j + 1) % n_p
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                f.material_index = 2 if (inner_mat is not None and inner_r_thresh > 0.0 and 0.5 * (profile[j][0] + profile[jn][0]) <= inner_r_thresh) else 0
            except ValueError:
                pass
    if not full:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            try:
                bm.faces.new(list(reversed(ring)) if rev else list(ring)).material_index = 1 if cut_mat is not None else 0
            except ValueError:
                pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ml = [mat]
    if cut_mat is not None:
        ml.append(cut_mat)
    if inner_mat is not None:
        if cut_mat is None:
            ml.append(mat)
        ml.append(inner_mat)
    return _mesh_obj(name, bm, col, ml, parent=parent, loc=loc, flat_mat_idx=(1 if cut_mat is not None else None), edge_split=(not full))


def _build_waffle_frag_sleeve(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Visibly pre-scored waffle/grid steel fragmentation sleeve (`r=0.044..0.051m`, real 3D axial & hoop grooves)."""
    bm, segs, n_z, z0, z1, r_in, r_out = bmesh.new(), 48, 12, -0.074, 0.070, 0.0442, 0.0508
    rings = []
    for iz in range(n_z + 1):
        z = z0 + (z1 - z0) * (iz / float(n_z))
        gz = (iz % 2 == 1) and (0 < iz < n_z)
        rz_in, rz_out = r_in + (0.0018 if gz else 0.0), r_out - (0.0015 if gz else 0.0)
        row_in, row_out = [], []
        for i in range(segs + 1):
            ang = math.radians(-26.0 + 232.0 * (i / float(segs)))
            ca, sa = math.cos(ang), math.sin(ang)
            vg = 0.0014 if (i % 3 == 1 and 0 < i < segs) else 0.0
            row_in.append(bm.verts.new(((rz_in + vg) * ca, (rz_in + vg) * sa, z)))
            row_out.append(bm.verts.new(((rz_out - vg) * ca, (rz_out - vg) * sa, z)))
        rings.append((row_in, row_out))
    for iz in range(n_z):
        in0, out0 = rings[iz]
        in1, out1 = rings[iz + 1]
        for i in range(segs):
            bm.faces.new((out0[i], out0[i + 1], out1[i + 1], out1[i])).material_index = 0
            bm.faces.new((in0[i + 1], in0[i], in1[i], in1[i + 1])).material_index = 0
        bm.faces.new((in0[0], in1[0], out1[0], out0[0])).material_index = 1
        bm.faces.new((out0[-1], out1[-1], in1[-1], in0[-1])).material_index = 1
    for i in range(segs):
        bm.faces.new((rings[0][0][i], rings[0][1][i], rings[0][1][i + 1], rings[0][0][i + 1])).material_index = 1
        bm.faces.new((rings[-1][1][i], rings[-1][0][i], rings[-1][0][i + 1], rings[-1][1][i + 1])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj("Canister_WaffleFragSleeve", bm, col, [mats["steel_waffle"], mats["mine_cut"]], parent=parent, flat_mat_idx=1, edge_split=True)


def _build_helical_spring(col: Any, mat: Any, parent: Any) -> Any:
    bm, turns, n_ax, n_rad, r_coil, r_wire, h_span = bmesh.new(), 8.5, 132, 10, 0.0110, 0.0017, 0.056
    rings = []
    for i in range(n_ax + 1):
        u = i / float(n_ax)
        ang = 2.0 * math.pi * turns * u
        c = Vector((r_coil * math.cos(ang), r_coil * math.sin(ang), -u * h_span))
        t_v = Vector((-r_coil * math.sin(ang), r_coil * math.cos(ang), -h_span / (2.0 * math.pi * turns))).normalized()
        n_v = Vector((math.cos(ang), math.sin(ang), 0.0))
        b_v = t_v.cross(n_v).normalized()
        rings.append([bm.verts.new(c + r_wire * (math.cos(2 * math.pi * k / n_rad) * n_v + math.sin(2 * math.pi * k / n_rad) * b_v)) for k in range(n_rad)])
    for i in range(n_ax):
        for k in range(n_rad):
            kn = (k + 1) % n_rad
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj("Mine_StrikerSpring", bm, col, [mat], parent=parent, loc=(0.0, 0.0, 0.092))


def _build_curved_stencil(col: Any, mat: Any, parent: Any) -> Any:
    curve = bpy.data.curves.new("BrandStencil_Curve", type="FONT")
    curve.body, curve.align_x, curve.align_y = C.BRAND_MARK, "CENTER", "CENTER"
    curve.size, curve.extrude, curve.bevel_depth, curve.resolution_u = 0.0094, 0.00055, 0.00012, 6
    tmp = bpy.data.objects.new("Mine_BrandStencilTmp", curve)
    tmp.data.materials.append(mat); col.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(curve, do_unlink=True)
    if not me.materials:
        me.materials.append(mat)
    r_cyl = C.CANISTER_OUTER_R_M + 0.0008
    for v in me.vertices:
        ang, rad = v.co.x / r_cyl, r_cyl + v.co.z
        v.co = Vector((rad * math.sin(ang), -rad * math.cos(ang), v.co.y - 0.031))
    me.update()
    st = bpy.data.objects.new("Mine_BrandStencil", me)
    st.parent = parent; col.objects.link(st)
    return st


def _build_tether_wire(col: Any, mat: Any) -> Any:
    bm, n_z, n_r, r0 = bmesh.new(), 72, 12, 0.0024
    rings = [
        [bm.verts.new((r0 * (1.0 + 0.14 * math.sin(6.0 * (2 * math.pi * ir / n_r) + 48.0 * (iz / n_z))) * math.cos(2 * math.pi * ir / n_r),
                       r0 * (1.0 + 0.14 * math.sin(6.0 * (2 * math.pi * ir / n_r) + 48.0 * (iz / n_z))) * math.sin(2 * math.pi * ir / n_r),
                       iz / float(n_z))) for ir in range(n_r)]
        for iz in range(n_z + 1)
    ]
    for iz in range(n_z):
        for ir in range(n_r):
            irn = (ir + 1) % n_r
            bm.faces.new((rings[iz][ir], rings[iz][irn], rings[iz + 1][irn], rings[iz + 1][ir]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    wire = _mesh_obj("Mine_SteelTether", bm, col, [mat], loc=(0.0, 0.0, C.TETHER_ANCHOR_Z))
    wire.shape_key_add(name="Basis", from_mix=False)
    sk = wire.shape_key_add(name="Slack", from_mix=False)
    sk.slider_min = -0.25
    for pt in sk.data:
        u = pt.co.z
        env = math.sin(math.pi * u)
        pt.co.x += 0.022 * env * math.sin(6.0 * math.pi * u)
        pt.co.y += 0.018 * env * math.cos(5.0 * math.pi * u)
    return wire


def _build_combat_boot(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> Any:
    """Combat boot iterating ALL MESH objects in `combat_boot_real.glb` (dark leather, olive-brown laces, charcoal sole)."""
    pivot = local_roots.get("boot") or bpy.data.objects.new("CombatBoot_Pivot", None)
    if pivot.name not in col.objects: col.objects.link(pivot)
    objs, slot_map = _import_glb(col, "combat_boot_real.glb"), (mats["boot_leather"], mats["boot_laces"], mats["boot_sole"])
    for o in objs.values():
        if o.parent is None:
            o.parent, o.location, o.rotation_euler = pivot, Vector((0.0, 0.0, 0.0)), Euler((0.0, 0.0, -1.42), "XYZ")
        if o.type == "MESH" and o.data is not None:
            for idx in range(len(o.data.materials)):
                o.data.materials[idx] = slot_map[idx] if idx < len(slot_map) else mats["boot_leather"]
                if idx < len(o.material_slots): o.material_slots[idx].link = "DATA"
            for p in o.data.polygons: p.use_smooth = True
            o.data.update()
    cuff = _make_lathe("CombatBoot_TrouserCuff", [(0.056, 0.175), (0.068, 0.28), (0.078, 0.54), (0.072, 0.54), (0.050, 0.175)], 32, col, mats["trouser_cuff"], parent=pivot)
    cuff.location = Vector((0.032, 0.005, 0.0))
    for fi in SA.collect_adaptive_keyframes(425, base_step=4, dense_windows=((28, 72), (175, 205))):
        loc, rot = C.boot_pose(float(fi))
        pivot.location, pivot.rotation_euler = Vector(loc), Euler(rot, "XYZ")
        pivot.keyframe_insert("location", frame=fi); pivot.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp(pivot, interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (pivot, *pivot.children_recursive): SA.keyframe_visibility(obj, [(1, 420)], total_frames=C.TOTAL_FRAMES)
    return pivot


def _make_sheared_brass_pin(name: str, col: Any, brass_mat: Any, cut_mat: Any, parent: Any) -> Any:
    """Machined brass shear-pin half with flanged head and angled bright sheared fracture face at z=0."""
    bm, segs, prof = bmesh.new(), 24, [(0.0, 0.0), (0.0044, 0.0), (0.0044, 0.017), (0.0062, 0.0175), (0.0062, 0.022), (0.0, 0.022)]
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), (z + 0.0014 * math.cos(2 * math.pi * i / segs)) if j <= 1 else z)) for j, (r, z) in enumerate(prof)] for i in range(segs)]
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(1, len(prof) - 2): bm.faces.new((r0[j], r1[j], r1[j + 1], r0[j + 1])).material_index = 0
    bm.faces.new([r[1] for r in reversed(rings)]).material_index = 1
    bm.faces.new([r[-2] for r in rings]).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, col, [brass_mat, cut_mat], parent=parent, flat_mat_idx=1, edge_split=True)


def _anim_mat_value(mat: Any, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = mat.node_tree.nodes.get(node_name) if (mat and mat.use_nodes and mat.node_tree) else None
    if nd is None: return
    for fi, val in keys:
        nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=fi)
    SA.set_fcurve_interp(mat.node_tree, interp="BEZIER", handle_type="AUTO_CLAMPED")


def build_hero_landmine(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble scorched launch cup, sealed gunmetal-lined cutaway canister, crisp sheared brass pin & tether."""
    boot_pivot = _build_combat_boot(col, mats, local_roots)

    cup = _make_lathe("OZM72_LaunchCup", [(0.008, -0.190), (0.065, -0.190), (0.065, -0.002), (0.0595, -0.002), (0.0595, -0.178), (0.008, -0.178)],
                      48, col, mats["mine_olive"], arc_deg=240.0, start_deg=-30.0, cut_mat=mats["mine_cut"], inner_mat=mats["launch_cup_interior"], inner_r_thresh=0.060)
    cup_s = _make_lathe("OZM72_LaunchCup_Sealed", [(0.008, -0.190), (0.065, -0.190), (0.065, -0.025), (0.0595, -0.025), (0.0595, -0.178), (0.008, -0.178)],
                        40, col, mats["launch_cup_interior"])
    SA.keyframe_visibility(cup, [(1, 1187)], total_frames=C.TOTAL_FRAMES); SA.keyframe_visibility(cup_s, [(1188, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    _make_lathe("Pot_AnchorPlate", [(0.005, -0.186), (0.058, -0.186), (0.058, -0.175), (0.052, -0.175), (0.050, -0.178), (0.044, -0.178), (0.042, -0.175), (0.016, -0.175), (0.014, -0.179), (0.005, -0.179)], 40, col, mats["launch_cup_interior"])
    lift_cup = _make_lathe("Pot_LiftChargeCup", [(0.005, -0.175), (0.039, -0.175), (0.039, -0.150), (0.0365, -0.150), (0.0365, -0.172), (0.005, -0.172)],
                           32, col, mats["brass_pin"], arc_deg=230.0, start_deg=-25.0, cut_mat=mats["brass_pin"])
    lift_pwd = _make_lathe("Pot_LiftCharge", [(0.005, -0.172), (0.0362, -0.172), (0.0362, -0.151), (0.005, -0.151)],
                           32, col, mats["black_powder"], arc_deg=230.0, start_deg=-25.0, cut_mat=mats["black_powder"])
    _anim_mat_value(mats["launch_cup_interior"], "Cup_Char_Factor", [(1, 0.0), (594, 0.0), (605, 1.0), (C.TOTAL_FRAMES, 1.0)])
    for lc_obj in (lift_cup, lift_pwd): SA.keyframe_visibility(lc_obj, [(1, 604)], total_frames=C.TOTAL_FRAMES)

    can_root = local_roots.get("canister") or bpy.data.objects.new("Canister_Root", None)
    if can_root.name not in col.objects:
        col.objects.link(can_root)
    can_root.location = Vector((0.0, 0.0, C.CANISTER_BURIED_Z))

    _make_lathe("Canister_OuterUpper", [(0.0512, -0.018), (0.0570, -0.018), (0.0570, 0.078), (0.0440, 0.078), (0.0440, 0.072), (0.0512, 0.072)],
                48, col, mats["mine_olive"], parent=can_root, arc_deg=240.0, start_deg=-30.0, cut_mat=mats["mine_cut"])
    _make_lathe("Canister_LowerBand", [(0.0512, -0.044), (0.0572, -0.044), (0.0572, -0.018), (0.0512, -0.018)], 48, col, mats["mine_olive"], parent=can_root)
    _make_lathe("Canister_OuterLower", [(0.0512, -0.082), (0.0570, -0.082), (0.0570, -0.044), (0.0512, -0.044), (0.0512, -0.076), (0.0170, -0.076), (0.0170, -0.082)],
                48, col, mats["mine_olive"], parent=can_root, arc_deg=240.0, start_deg=-30.0, cut_mat=mats["mine_cut"])
    # Continuous dark gunmetal outer + bore back-liners (kills ALL sky slits behind striker bore @ f=192, 363, 1115!)
    _make_lathe("Canister_InnerBackLiner", [(0.0052, -0.081), (0.0514, -0.081), (0.0514, 0.077), (0.0126, 0.077), (0.0126, 0.068), (0.0496, 0.068), (0.0496, -0.073), (0.0052, -0.073)],
                48, col, mats["gunmetal_liner"], parent=can_root, arc_deg=236.0, start_deg=-28.0, cut_mat=mats["gunmetal_liner"])
    _make_lathe("Canister_BoreBackLiner", [(0.0126, -0.075), (0.0136, -0.075), (0.0136, 0.086), (0.0126, 0.086)],
                36, col, mats["gunmetal_liner"], parent=can_root, arc_deg=210.0, start_deg=-15.0, cut_mat=mats["gunmetal_liner"])
    _build_waffle_frag_sleeve(col, mats, can_root)
    _make_lathe("Canister_CompB_Explosive", [(0.0168, -0.073), (0.0445, -0.073), (0.0445, 0.068), (0.0168, 0.068)],
                40, col, mats["comp_b_tnt"], parent=can_root, arc_deg=228.0, start_deg=-24.0, cut_mat=mats["comp_b_tnt"])
    _make_lathe("Canister_GuideTube", [(0.0137, -0.022), (0.0170, -0.022), (0.0170, 0.088), (0.0137, 0.088), (0.0137, -0.018), (0.0046, -0.018), (0.0046, -0.022)],
                36, col, mats["steel_internal"], parent=can_root, arc_deg=206.0, start_deg=-13.0, cut_mat=mats["mine_cut"])
    _make_lathe("Canister_FlashHousing", [(0.0095, -0.076), (0.0170, -0.076), (0.0170, -0.022), (0.0095, -0.022)],
                32, col, mats["steel_internal"], parent=can_root, arc_deg=206.0, start_deg=-13.0, cut_mat=mats["mine_cut"])
    _make_lathe("Canister_FlashChannel", [(0.0032, -0.044), (0.0056, -0.044), (0.0056, -0.018), (0.0032, -0.018)],
                24, col, mats["brass_pin"], parent=can_root, arc_deg=210.0, start_deg=-15.0, cut_mat=mats["mine_cut"])

    shutter = _make_lathe("Canister_CloseShutter", [(0.0512, -0.018), (0.0573, -0.018), (0.0573, 0.078), (0.0512, 0.078)], 24, col, mats["mine_olive"], parent=can_root, arc_deg=122.0, start_deg=209.0, cut_mat=mats["mine_cut"])
    shutter_low = _make_lathe("Canister_CloseShutter_Low", [(0.0512, -0.082), (0.0573, -0.082), (0.0573, -0.044), (0.0512, -0.044)], 24, col, mats["mine_olive"], parent=can_root, arc_deg=122.0, start_deg=209.0, cut_mat=mats["mine_cut"])
    stencil = _build_curved_stencil(col, mats["stencil_brand"], can_root)

    prom = _import_glb(col, "bounding_mine_prom1.glb")
    if "PROM1_Canister" in prom:
        bpy.data.objects.remove(prom["PROM1_Canister"], do_unlink=True)
    fuze = prom.get("PROM1_ProngFuze")
    if fuze is not None:
        fuze.parent, fuze.location, fuze.scale = can_root, Vector((0.0, 0.0, -0.022)), Vector((1.25, 1.25, 0.62))
        for idx in range(len(fuze.data.materials)):
            fuze.data.materials[idx] = mats["steel_internal"]
    hero_piv = bpy.data.objects.new("Mine_HeroProngPivot", None)
    hero_piv.parent, hero_piv.location = can_root, Vector((-0.010, -0.008, 0.092)); col.objects.link(hero_piv)
    for idx in range(5):
        ang, bm = math.radians(idx * 72.0 - 115.0), bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.0038, radius2=0.0022, depth=0.044)
        if idx == 0:
            _mesh_obj("Mine_Prong_Hero", bm, col, [mats["prong_pulse"]], parent=hero_piv, loc=(0.0, 0.0, 0.020)).rotation_euler = Euler((0.18, -0.18, 0.0), "XYZ")
        else:
            _mesh_obj(f"Mine_Prong_{idx}", bm, col, [mats["mine_olive"]], parent=can_root, loc=(0.013 * math.cos(ang), 0.013 * math.sin(ang), 0.112)).rotation_euler = Euler((-0.24 * math.sin(ang), 0.24 * math.cos(ang), 0.0), "XYZ")

    pin_l = _make_sheared_brass_pin("Mine_BrassPin_L", col, mats["pin_pulse"], mats["brass_pin"], can_root)
    pin_r = _make_sheared_brass_pin("Mine_BrassPin_R", col, mats["pin_pulse"], mats["brass_pin"], can_root)
    spring = _build_helical_spring(col, mats["striker_pulse"], can_root)
    striker = _make_lathe("Mine_StrikerPin", [(0.0008, -0.020), (0.0042, -0.012), (0.0042, 0.006), (0.0095, 0.006), (0.0095, 0.008), (0.0008, 0.008)], 24, col, mats["striker_pulse"], parent=can_root)
    _make_lathe("Mine_BrassPrimer", [(0.001, -0.019), (0.0108, -0.019), (0.0108, -0.010), (0.001, -0.010)], 24, col, mats["brass_pin"], parent=can_root)
    det_pin = _make_lathe("Mine_DetonatorPullPin", [(0.001, -0.020), (0.0045, -0.020), (0.0068, -0.014), (0.0052, -0.010), (0.0052, 0.009), (0.0090, 0.009), (0.0090, 0.015), (0.001, 0.015)], 24, col, mats["detpin_pulse"], parent=can_root, loc=(0.0, 0.0, -0.056))
    tether = _build_tether_wire(col, mats["steel_wire"])

    _anim_mat_value(mats["prong_pulse"], "Pulse_Prong", [(1, 0.0), (45, 0.0), (62, 1.35), (138, 1.35), (160, 0.0)])
    _anim_mat_value(mats["pin_pulse"], "Pulse_Pin", [(1, 0.0), (175, 0.0), (186, 0.72), (202, 0.68), (220, 0.0)])
    _anim_mat_value(mats["striker_pulse"], "Pulse_Striker", [(1, 0.0), (250, 0.0), (275, 1.35), (365, 1.35), (378, 0.0)])
    _anim_mat_value(mats["detpin_pulse"], "Pulse_DetPin", [(1, 0.0), (960, 0.0), (1080, 1.45), (1120, 1.50), (1142, 0.0)])

    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=5,
                                        dense_windows=((34, 70), (176, 242), (250, 382), (592, 782), (845, 1005), (1105, 1188)))
    slack_sk = tether.data.shape_keys.key_blocks["Slack"]
    for fi in kfs:
        ff = float(fi)
        cz, sh = C.canister_z(ff), C.brass_pin_shear(ff)
        can_root.location = Vector((0.0, 0.0, cz)); can_root.keyframe_insert("location", frame=fi)
        hero_piv.rotation_euler = Euler((0.0, -math.radians(C.prong_bend_deg(ff)), 0.0), "XYZ"); hero_piv.keyframe_insert("rotation_euler", frame=fi)
        dt_p = max(0.0, (ff - 185.0) / float(C.FPS))
        drop_z, out_x, out_y = 2.6 * dt_p * dt_p, 0.085 * dt_p, 0.055 * dt_p
        pin_l.location = Vector((-0.0005 - 0.0085 * sh - out_x, -0.015 - 0.006 * sh - out_y, 0.068 - 0.004 * sh - drop_z))
        pin_r.location = Vector(( 0.0005 + 0.0085 * sh + out_x, -0.015 - 0.006 * sh - out_y, 0.068 - 0.003 * sh - drop_z))
        pin_l.rotation_euler = Euler(( 2.2 * dt_p, -math.pi * 0.5 - 0.32 * sh - 6.5 * dt_p, 0.0), "XYZ")
        pin_r.rotation_euler = Euler((-2.0 * dt_p,  math.pi * 0.5 + 0.32 * sh + 6.5 * dt_p, 0.0), "XYZ")
        for p_obj in (pin_l, pin_r):
            p_obj.keyframe_insert("location", frame=fi); p_obj.keyframe_insert("rotation_euler", frame=fi)
        sz_loc = C.striker_z(ff) - C.CANISTER_BURIED_Z
        striker.location = Vector((0.0, 0.0, sz_loc)); striker.keyframe_insert("location", frame=fi)
        spring.scale = Vector((1.0, 1.0, max(0.28, (0.092 - (sz_loc + 0.008)) / 0.056))); spring.keyframe_insert("scale", frame=fi)
        dp_m = C.detonator_pull_mm(ff) * 0.001
        det_pin.location = Vector((0.0, 0.0, -0.056 - dp_m)); det_pin.keyframe_insert("location", frame=fi)
        shut_loc = Vector((0.0, -0.06 * (1.0 - C.smoothstep(1148.0, 1178.0, ff)), 0.0))
        for sh_obj in (shutter, shutter_low):
            sh_obj.location = shut_loc; sh_obj.keyframe_insert("location", frame=fi)
        tether.location, tether.scale = Vector((0.0, 0.0, C.TETHER_ANCHOR_Z)), Vector((1.0, 1.0, max(0.02, (cz - 0.068 - dp_m) - C.TETHER_ANCHOR_Z)))
        tether.keyframe_insert("location", frame=fi); tether.keyframe_insert("scale", frame=fi)
        twang = 0.08 * math.sin(2.0 * math.pi * 0.35 * (ff - 964.0)) * math.exp(-0.18 * max(0.0, ff - 964.0)) if 964.0 <= ff <= 990.0 else 0.0
        slack_sk.value = max(0.0, 1.0 - C.tether_tension(ff)) + twang; slack_sk.keyframe_insert("value", frame=fi)

    SA.set_fcurve_interp((can_root, hero_piv, pin_l, pin_r, striker, spring, det_pin, shutter, shutter_low, tether), interp="BEZIER", handle_type="AUTO_CLAMPED")
    for sh_obj in (shutter, shutter_low):
        SA.keyframe_visibility(sh_obj, [(1148, 1187)], total_frames=C.TOTAL_FRAMES)
    for p_obj in (pin_l, pin_r):
        SA.keyframe_visibility(p_obj, [(1, 240)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(tether, [(595, 1187)], total_frames=C.TOTAL_FRAMES)
    for o in [o for o in bpy.data.objects if o.parent in (can_root, hero_piv) and o not in (shutter, shutter_low, pin_l, pin_r)]:
        SA.keyframe_visibility(o, [(1, 1187)], total_frames=C.TOTAL_FRAMES)
    return {"boot_pivot": boot_pivot, "launch_cup": cup, "canister_root": can_root, "stencil": stencil, "tether": tether, "striker": striker, "det_pin": det_pin}
