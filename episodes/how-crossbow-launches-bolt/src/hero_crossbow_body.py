"""hero_crossbow_body.py — Hero Tactical Crossbow CAD, Flexing Carbon Limbs, Dyneema String & CNC Cutaway (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import crossbow_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
INTACT_WINDOWS = ((1, 445), (676, 890), (1084, C.TOTAL_FRAMES))
CUTAWAY_WINDOWS = ((446, 675), (891, 1083))
SK_STATES: tuple[tuple[str, float], ...] = (("Draw_033", 1.0 / 3.0), ("Draw_066", 2.0 / 3.0), ("Draw_100", 1.0))


def _strip_cameras_lights(root: Any) -> None:
    stack = list(root.children)
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(cur, do_unlink=True)


def _assign_mat(obj: Any, mat: Any) -> None:
    if obj is not None and obj.type == "MESH" and obj.data is not None and mat is not None:
        if len(obj.data.materials) == 0: obj.data.materials.append(mat)
        else:
            for idx in range(len(obj.data.materials)): obj.data.materials[idx] = mat


def _make_mesh(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    """Finalize BMesh with materials appended BEFORE `to_mesh` (Blender 5.3 safe)."""
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if parent is not None: obj.parent = parent
    col.objects.link(obj)
    return obj


def _shape_weights(draw: float) -> dict[str, float]:
    """Exact piecewise tent weights matching nonlinear cantilever arc (`0.000mm` at brace/full)."""
    d, w = C.clamp(float(draw), 0.0, 1.0), {k: 0.0 for k, _ in SK_STATES}
    if d <= 1.0 / 3.0: w["Draw_033"] = d * 3.0
    elif d <= 2.0 / 3.0: t = (d - 1.0 / 3.0) * 3.0; w["Draw_033"], w["Draw_066"] = 1.0 - t, t
    else: t = (d - 2.0 / 3.0) * 3.0; w["Draw_066"], w["Draw_100"] = 1.0 - t, t
    return w


def _limb_pose_for_draw(draw: float) -> tuple[float, float, float, float]:
    """Return `(tip_x, tip_y, str_x, ang_rad)` local to `Crossbow_Hero_Root` for draw factor `draw`."""
    ang = math.radians(C.lerp(C.LIMB_ANGLE_BRACE_DEG, C.LIMB_ANGLE_DRAWN_DEG, draw))
    chord = C.lerp(C.LIMB_CHORD_BRACE_M, C.LIMB_CHORD_DRAWN_M, C.clamp(draw, 0.0, 1.0))
    tip_x, tip_y = C.RISER_X - chord * math.sin(ang), C.LIMB_ROOT_Y + chord * math.cos(ang)
    dx_sq = max(0.0, C.STRING_HALF_LEN_M * C.STRING_HALF_LEN_M - tip_y * tip_y)
    return tip_x, tip_y, tip_x - math.sqrt(dx_sq), ang


def _limb_verts_for_draw(side: int, draw: float, inflate: float = 0.0, u_lo: float = 0.0, u_hi: float = 1.0) -> list[Vector]:
    """Evaluate 30-station split quad-limb laminated fiberglass vertices (upper + lower straddling CNC cam)."""
    tip_x, tip_y, _, ang = _limb_pose_for_draw(draw)
    p0, p3 = Vector((C.RISER_X, side * C.LIMB_ROOT_Y, 0.0)), Vector((tip_x, side * tip_y, 0.0))
    chord, a_root, a_tip = (p3 - p0).length, math.radians(9.0), ang * 1.32
    p1 = p0 + Vector((-math.sin(a_root), side * math.cos(a_root), 0.0)) * (0.42 * chord)
    p2 = p3 - Vector((-math.sin(a_tip), side * math.cos(a_tip), 0.0)) * (0.40 * chord)
    prof = ((-0.82, -1.0), (0.82, -1.0), (1.0, -0.72), (1.0, 0.72), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.72), (-1.0, -0.72))
    verts: list[Vector] = []
    for z_off in (0.0148, -0.0148):
        for iu in range(31):
            u = C.lerp(u_lo, u_hi, iu / 30.0)
            om = 1.0 - u
            pos = (om ** 3) * p0 + 3.0 * (om ** 2) * u * p1 + 3.0 * om * (u ** 2) * p2 + (u ** 3) * p3
            dpos = 3.0 * (om ** 2) * (p1 - p0) + 6.0 * om * u * (p2 - p1) + 3.0 * (u ** 2) * (p3 - p2)
            tang = dpos.normalized()
            nrm = Vector((side * tang.y, -side * tang.x, 0.0)).normalized()
            ht, hh = C.lerp(0.0088, 0.0046, u) + inflate, C.lerp(0.0074, 0.0046, u) + inflate
            for px, pz in prof:
                verts.append(pos + nrm * (px * ht) + Vector((0.0, 0.0, z_off + pz * hh)))
    return verts


def _build_flexing_limb(col: Any, name: str, side: int, mat: Any, parent: Any, inflate: float = 0.0, u_lo: float = 0.0, u_hi: float = 1.0) -> Any:
    """Create smooth beveled split quad-limb fiberglass prod (or strain glow shell) with 4 shape keys."""
    n_u, n_p = 30, 8
    stride = (n_u + 1) * n_p
    bm = bmesh.new()
    bverts = [bm.verts.new(co) for co in _limb_verts_for_draw(side, 0.0, inflate=inflate, u_lo=u_lo, u_hi=u_hi)]
    for b_idx in (0, 1):
        off = b_idx * stride
        for iu in range(n_u):
            r0, r1 = off + iu * n_p, off + (iu + 1) * n_p
            for ip in range(n_p):
                ip2 = (ip + 1) % n_p
                bm.faces.new((bverts[r0 + ip], bverts[r1 + ip], bverts[r1 + ip2], bverts[r0 + ip2]))
        if inflate == 0.0:
            bm.faces.new(tuple(bverts[off + ip] for ip in range(n_p - 1, -1, -1)))
            bm.faces.new(tuple(bverts[off + n_u * n_p + ip] for ip in range(n_p)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _make_mesh(col, name, bm, [mat], parent=parent, smooth=True)
    obj.shape_key_add(name="Basis", from_mix=False)
    for sk_name, draw_val in SK_STATES:
        sk = obj.shape_key_add(name=sk_name, from_mix=False)
        for idx, co in enumerate(_limb_verts_for_draw(side, draw_val, inflate=inflate, u_lo=u_lo, u_hi=u_hi)):
            sk.data[idx].co = co
    return obj


def _string_verts_for_draw(draw: float, pluck_x: float = 0.0, harm2_x: float = 0.0) -> list[Vector]:
    """Evaluate continuous tubular braided Dyneema bowstring with fundamental & 2nd-harmonic whip modes."""
    tip_x, tip_y, str_x, _ = _limb_pose_for_draw(draw)
    p_l, p_c, p_r = Vector((tip_x, +tip_y, 0.0)), Vector((str_x, 0.0, 0.0)), Vector((tip_x, -tip_y, 0.0))
    n_half, n_seg = 12, 12
    pts = [p_l.lerp(p_c, i / float(n_half)) for i in range(n_half)] + [p_c.lerp(p_r, i / float(n_half)) for i in range(n_half + 1)]
    if pluck_x != 0.0 or harm2_x != 0.0:
        for idx, p in enumerate(pts):
            u = (idx - n_half) / float(n_half)
            env = max(0.0, 1.0 - u * u)
            dx = pluck_x * env + harm2_x * math.sin(math.pi * u) * env
            dz = 0.16 * pluck_x * env + 0.18 * harm2_x * math.sin(2.0 * math.pi * u) * env
            pts[idx] = p + Vector((dx, 0.0, dz))
    verts: list[Vector] = []
    up = Vector((0.0, 0.0, 1.0))
    for idx, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
        side_v = tang.cross(up).normalized()
        rad = 0.0024 if abs(idx - n_half) <= 3 else 0.0019
        for k in range(n_seg):
            a = 2.0 * math.pi * k / float(n_seg)
            verts.append(p + side_v * (rad * math.cos(a)) + up * (rad * math.sin(a)))
    return verts


def _build_bowstring(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Create braided Dyneema bowstring with serving wrap & dual-harmonic whip shape keys."""
    n_pts, n_seg = 25, 12
    bm = bmesh.new()
    bverts = [bm.verts.new(co) for co in _string_verts_for_draw(0.0)]
    for i in range(n_pts - 1):
        mat_i = 1 if abs((i + 0.5) - 12.0) <= 3.0 else 0
        r0, r1 = i * n_seg, (i + 1) * n_seg
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            f = bm.faces.new((bverts[r0 + k], bverts[r1 + k], bverts[r1 + k2], bverts[r0 + k2]))
            f.material_index = mat_i
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _make_mesh(col, "Crossbow_Dyneema_Bowstring", bm, [mats["dyneema_bowstring"], mats["bowstring_serving"]], parent=parent, smooth=True)
    obj.shape_key_add(name="Basis", from_mix=False)
    for sk_name, draw_val in SK_STATES:
        sk = obj.shape_key_add(name=sk_name, from_mix=False)
        for idx, co in enumerate(_string_verts_for_draw(draw_val)):
            sk.data[idx].co = co
    for sk_name, px, hx in (("String_Pluck", 0.036, 0.0), ("String_Harmonic2", 0.0, 0.015)):
        sk_h = obj.shape_key_add(name=sk_name, from_mix=False)
        for idx, co in enumerate(_string_verts_for_draw(0.0, pluck_x=px, harm2_x=hx)):
            sk_h.data[idx].co = co
    return obj


def _build_cutaway_housing_and_springs(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Build CNC cutaway trigger pocket with full recessed pitch-obsidian cavity liner (0 overlap), axles & TiN coil springs."""
    import hero_crossbow_cnc as CNC

    bm = bmesh.new()
    for pos, dim in (
        ((-0.0725, 0.0220, -0.0410), (0.195, 0.007, 0.0560)), ((-0.0725, 0.0220, 0.0135), (0.195, 0.007, 0.0065)),
        ((-0.1285, 0.0220, 0.0005), (0.083, 0.007, 0.0240)), ((-0.0725, -0.01875, 0.01665), (0.195, 0.0065, 0.0043)),
        ((-0.0725, 0.02050, 0.01665), (0.195, 0.0100, 0.0043)), ((-0.1545, -0.00175, -0.0660), (0.011, 0.0405, 0.0080)),
        ((-0.0430, -0.00175, -0.0660), (0.116, 0.0405, 0.0080)), ((-0.1650, -0.00175, -0.02725), (0.010, 0.0405, 0.0855)),
        ((0.0200, -0.00175, -0.04275), (0.010, 0.0405, 0.0545)),
    ):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*dim, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0012, segments=2, affect="EDGES")
    for f in bm.faces:
        f.material_index = 1 if (f.normal.y < -0.75 and f.calc_center_median().y < -0.015) else 0
    cut_box = _make_mesh(col, "Crossbow_Trigger_CutawayHousing", bm, [mats["anodized_gunmetal"], mats["cnc_cutaway_bevel"]], parent=hero_root, smooth=False)

    # Full 5-wall recessed pitch-obsidian cavity liner strictly inside cut_box (>=0.9mm air gap, ZERO BVH overlap!)
    bm_o = bmesh.new()
    for pos, dim in (
        ((-0.0725, 0.0168, -0.0365), (0.1720, 0.0014, 0.0475)), ((-0.0725, 0.0168, 0.0121), (0.1720, 0.0014, 0.0028)),
        ((-0.1245, 0.0168, -0.0010), (0.0680, 0.0014, 0.0240)), ((-0.1578, 0.0002, -0.0235), (0.0014, 0.0308, 0.0730)),
        ((0.0128, 0.0002, -0.0385), (0.0014, 0.0308, 0.0435)), ((-0.0435, 0.0002, -0.0600), (0.1110, 0.0308, 0.0014)),
        ((-0.1538, 0.0002, -0.0600), (0.0065, 0.0308, 0.0014)),
    ):
        bmesh.ops.create_cube(bm_o, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*dim, 1.0)))
    obs_liner = _make_mesh(col, "Crossbow_Trigger_ObsidianLiner", bm_o, [mats["obsidian_liner"]], parent=hero_root, smooth=False)

    bm_a, rot_x = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "X")
    for px, pz, r in ((-0.0785, -0.0120, 0.0032), (-0.1020, -0.0360, 0.0029), (-0.1280, -0.0675, 0.0027)):
        for cy, dep in ((-0.0094, 0.0032), (0.0114, 0.0056)):
            bmesh.ops.create_cone(bm_a, cap_ends=True, segments=24, radius1=r, radius2=r, depth=dep, matrix=Matrix.Translation((px, cy, pz)) @ rot_x)
    axles = _make_mesh(col, "Crossbow_Trigger_AxlePins", bm_a, [mats["cnc_cutaway_bevel"]], parent=hero_root, smooth=True)

    bm_sp = bmesh.new()
    CNC.add_coil_spring(bm_sp, -0.0785, -0.0082, -0.0120, rad=0.0058, wire_r=0.00075, turns=3.0, span_y=0.0022)
    CNC.add_coil_spring(bm_sp, -0.1020, -0.0084, -0.0360, rad=0.0054, wire_r=0.00075, turns=3.0, span_y=0.0022)
    CNC.add_coil_spring(bm_sp, -0.1280, -0.0082, -0.0675, rad=0.0046, wire_r=0.00070, turns=2.5, span_y=0.0020)
    bmesh.ops.recalc_face_normals(bm_sp, faces=list(bm_sp.faces))
    springs = _make_mesh(col, "Crossbow_Trigger_Springs", bm_sp, [mats["spring_steel"]], parent=hero_root, smooth=True)
    for obj in (cut_box, obs_liner, axles, springs):
        SA.keyframe_visibility(obj, CUTAWAY_WINDOWS, total_frames=C.TOTAL_FRAMES)
    return {"cut_box": cut_box, "obs_liner": obs_liner, "axles": axles, "springs": springs}


def _build_brand_stencil(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Mount physical non-emissive `"GOYAL S MO X-BOW"` stencil cleanly on lower forestock flank below string."""
    bx, by, bz = C.BRAND_LOCAL_OFFSET[0], C.BRAND_LOCAL_OFFSET[1], C.BRAND_LOCAL_OFFSET[2] - C.RAIL_Z
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((bx, -0.0205, bz)) @ Matrix.Diagonal((0.186, 0.008, 0.022, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0012, segments=2, affect="EDGES")
    plate = _make_mesh(col, "Crossbow_Brand_RiserPlate", bm, [mats["anodized_gunmetal"]], parent=parent, smooth=False)
    fc = bpy.data.curves.new(name="Crossbow_Brand_TextCurve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_MARK, 0.0114, 0.00065, 0.00014
    fc.align_x, fc.align_y, fc.space_character = "CENTER", "CENTER", 1.04
    txt = bpy.data.objects.new("Crossbow_Brand_Stencil", fc)
    txt.location, txt.parent, txt.rotation_euler = Vector((bx, by, bz)), parent, Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    col.objects.link(txt); txt.data.materials.append(mats["stencil_brand"])
    return plate, txt


def _place_cad_dict(root: Any, layout: dict[str, Any], mats: dict[str, Any]) -> dict[str, Any]:
    cmap = {o.name: o for o in root.children_recursive if o.type == "MESH"}
    for nm, (loc, rot, sc, mkey) in layout.items():
        obj = cmap.get(nm)
        if obj is not None:
            obj.rotation_mode, obj.location, obj.scale = "XYZ", Vector(loc), Vector(sc)
            obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ")
            _assign_mat(obj, mats[mkey])
    return cmap


def _import_cad(col: Any, fn: str, name: str, parent: Any) -> Any:
    root = cc0.import_3d_asset(ASSETS_DIR / fn, root_name=name, collection=col, ground_z0=False)
    _strip_cameras_lights(root); root.parent = parent
    return root


def _assemble_cad_parts(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Import tactical CAD chassis, hide faceted riser/stock parts (replaced by CNC kit), & seat rotary trigger nut."""
    import hero_crossbow_cnc as CNC

    cad_root = _import_cad(col, "crossbow_tactical_body_cad.glb", "Crossbow_CAD_Chassis", hero_root)
    cad_map = _place_cad_dict(cad_root, {
        "cb_forestock_rail": ((0.205, 0.0, -0.043), (0, 0, 0), (1.84, 1.04, 0.96), "anodized_gunmetal"),
        "cb_receiver_housing": ((-0.072, 0.0, -0.025), (90, 0, 0), (1.04, 0.88, 1.18), "anodized_gunmetal"),
        "cb_pistol_grip": ((-0.184, 0.0, -0.122), (0, 0, 90), (1.02, 1.02, 1.02), "tactical_polymer"),
        "cb_trigger_guard": ((-0.125, 0.0, -0.078), (0, 0, 90), (1.12, 1.25, 1.12), "tactical_polymer"),
        "cb_retention_spring": ((0.025, 0.0, 0.025), (0, 0, 0), (1.05, 0.92, 1.00), "anodized_gunmetal"),
        "cb_top_picatinny_cover": ((-0.068, 0.0, 0.022), (0, 0, 0), (1.65, 0.65, 1.10), "anodized_gunmetal"),
    }, mats)
    for hid in ("cb_limb_profile", "cb_riser_nose", "cb_limb_cap", "cb_stock_tube"):
        if hid in cad_map:
            cad_map[hid].hide_render = cad_map[hid].hide_viewport = True
    for clr in ("cb_pistol_grip", "cb_trigger_guard", "cb_forestock_rail", "cb_receiver_housing"):
        CNC.clear_custom_normals(cad_map.get(clr))
    if "cb_receiver_housing" in cad_map:
        SA.keyframe_visibility(cad_map["cb_receiver_housing"], INTACT_WINDOWS, total_frames=C.TOTAL_FRAMES)

    cnc = CNC.build_cnc_compound_kit(col, mats, hero_root)
    cad_map["cb_riser_nose"] = cnc["cnc_riser"]
    cad_map["cb_stock_tube"] = cnc["buttstock"]

    trg_root = _import_cad(col, "crossbow_trigger_nut_sear.glb", "Crossbow_Trigger_Internals", hero_root)
    trg_map = _place_cad_dict(trg_root, {
        "trigger_rolling_nut": ((-0.0785, 0.0, -0.0120), (90, 0, 0), (0.58, 0.58, 0.78), "hardened_steel_sear"),
        "trigger_sear_lever": ((-0.1020, 0.0, -0.0360), (90, 0, 0), (0.42, 0.42, 0.62), "spring_steel"),
        "trigger_blade_tactical": ((-0.1280, 0.0, -0.0675), (0, 0, 0), (0.54, 0.44, 0.64), "brushed_aluminum_rail"),
        "trigger_cutaway_cap": ((-0.0720, -0.022, -0.0240), (0, 0, 0), (1.30, 0.75, 1.95), "anodized_gunmetal"),
    }, mats)
    for k in ("trigger_rolling_nut", "trigger_sear_lever", "trigger_blade_tactical"):
        tobj = trg_map.get(k)
        if tobj is not None and tobj.type == "MESH":
            bv = tobj.modifiers.new("CNC_Chamfer", "BEVEL")
            bv.width, bv.segments, bv.limit_method, bv.angle_limit = 0.00055, 2, "ANGLE", math.radians(32.0)
    for rem_k in ("trigger_claw_latch", "trigger_safety_bar"):
        rem = trg_map.pop(rem_k, None)
        if rem is not None:
            bpy.data.objects.remove(rem, do_unlink=True)
    if "trigger_cutaway_cap" in trg_map:
        SA.keyframe_visibility(trg_map["trigger_cutaway_cap"], INTACT_WINDOWS, total_frames=C.TOTAL_FRAMES)
    return {"cad_root": cad_root, "cad_map": cad_map, "trg_root": trg_root, "trg_map": trg_map, "cnc": cnc}


def _animate_mechanics(limbs: list[Any], bowstring: Any, cnc: dict[str, Any], trg_map: dict[str, Any], mats: dict[str, Any]) -> None:
    """Bake flexing limb, cam, yoke & dual-harmonic string whip keys, trigger/sear kinematics & vivid amber limb glow."""
    import hero_crossbow_cnc as CNC

    frames = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=5, dense_windows=((1, 20), (470, 505), (891, 975), (1130, 1285)))
    CNC.animate_compound_cams(cnc["cams"], frames)
    nut, sear, blade = (trg_map.get(k) for k in ("trigger_rolling_nut", "trigger_sear_lever", "trigger_blade_tactical"))
    v_mat, v_vfx = mats["carbon_fiber_limb"].node_tree.nodes.get("Limb_Stress_Emit"), mats["limb_flex_stress_glow"].node_tree.nodes.get("Limb_Stress_Strength")
    f_brace = float(C.EV["limb_snap_start"]) + 44.0
    sk_objs = (*limbs, bowstring, cnc["yokes"])
    for f in frames:
        ff = float(f)
        weights = _shape_weights(C.draw_progress(ff))
        for obj in sk_objs:
            for sk_name, wv in weights.items():
                sk = obj.data.shape_keys.key_blocks[sk_name]; sk.value = wv; sk.keyframe_insert("value", frame=f)
        dt_w = (ff - f_brace) / float(C.FPS)
        in_w = f_brace < ff < f_brace + 105.0
        sk_p, sk_h2 = bowstring.data.shape_keys.key_blocks["String_Pluck"], bowstring.data.shape_keys.key_blocks["String_Harmonic2"]
        sk_p.value = math.exp(-dt_w * 5.6) * math.sin(dt_w * 128.0) if in_w else 0.0
        sk_h2.value = math.exp(-dt_w * 7.8) * math.sin(dt_w * 262.0) if in_w else 0.0
        sk_p.keyframe_insert("value", frame=f); sk_h2.keyframe_insert("value", frame=f)
        st = C.trigger_and_latch_state(ff)
        for obj, rot in ((nut, (90.0, st["latch_deg"], 0.0)), (sear, (90.0, 18.0 * st["sear_drop"], 0.0)), (blade, (0.0, 22.0 * st["trigger_pull"], 0.0))):
            if obj is not None:
                obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), "XYZ"); obj.keyframe_insert("rotation_euler", frame=f)
        g = C.limb_elastic_glow(ff)
        for node, mult in ((v_mat, 6.0), (v_vfx, 6.4)):
            if node is not None:
                node.outputs[0].default_value = mult * g; node.outputs[0].keyframe_insert("default_value", frame=f)


def build_hero_crossbow(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble full Hero Compound Crossbow (`+X` firing axis), CNC cams, flexing limbs, Dyneema string, trigger cutaway & brand."""
    stand_root, hero_root = bpy.data.objects.new("Hero_Crossbow_StandRoot", None), bpy.data.objects.new("Crossbow_Hero_Root", None)
    stand_root.empty_display_type, stand_root.empty_display_size = "PLAIN_AXES", 0.14
    hero_root.empty_display_type, hero_root.empty_display_size = "PLAIN_AXES", 0.12
    hero_root.location, hero_root.parent = Vector(C.CROSSBOW_POS), stand_root
    col.objects.link(stand_root); col.objects.link(hero_root)
    if local_roots is not None:
        local_roots["crossbow"] = hero_root; local_roots.setdefault("hero", hero_root)
    cad = _assemble_cad_parts(col, mats, hero_root)
    limbs = [_build_flexing_limb(col, f"Crossbow_CarbonLimb_{s}", d, mats["carbon_fiber_limb"], hero_root) for s, d in (("L", +1), ("R", -1))]
    glows = [_build_flexing_limb(col, f"VFX_LimbStressGlow_{s}", d, mats["limb_flex_stress_glow"], hero_root, inflate=0.0020, u_lo=0.08, u_hi=0.90) for s, d in (("L", +1), ("R", -1))]
    bowstring, cut_parts = _build_bowstring(col, mats, hero_root), _build_cutaway_housing_and_springs(col, mats, hero_root)
    brand_plate, brand_stencil = _build_brand_stencil(col, mats, hero_root)
    _animate_mechanics([*limbs, *glows], bowstring, cad["cnc"], cad["trg_map"], mats)
    print(f"[Hero Crossbow] Assembled CNC compound cams/riser + flexing limbs + Dyneema string + engaged trigger + `{C.BRAND_MARK}`", flush=True)
    return {
        "stand_root": stand_root, "hero_root": hero_root, "cad": cad, "limbs": limbs, "limb_glows": glows,
        "bowstring": bowstring, **cut_parts, "brand_plate": brand_plate, "brand_stencil": brand_stencil,
    }
