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
        rad = 0.0019 if abs(idx - n_half) <= 3 else 0.00145
        for k in range(n_seg):
            a = 2.0 * math.pi * k / float(n_seg)
            verts.append(p + side_v * (rad * math.cos(a)) + up * (rad * math.sin(a)))
    return verts


def _build_bowstring(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Create sleek braided Dyneema bowstring with tight serving wrap & dual-harmonic whip shape keys."""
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


def _build_brand_stencil(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """Mount matte engraved `"GOYAL S MO X-BOW"` plate cleanly OUTSIDE forestock flank (`Y=-0.0315`, ZERO occlusion!)."""
    bx, by, bz = C.BRAND_LOCAL_OFFSET[0], C.BRAND_LOCAL_OFFSET[1], C.BRAND_LOCAL_OFFSET[2] - C.RAIL_Z
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((bx, -0.0272, bz)) @ Matrix.Diagonal((0.194, 0.0072, 0.023, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0010, segments=2, affect="EDGES", clamp_overlap=True)
    rot_x = Matrix.Rotation(math.radians(90.0), 4, "X")
    for sx in (bx - 0.090, bx + 0.090):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.0018, radius2=0.0018, depth=0.002, matrix=Matrix.Translation((sx, -0.0310, bz)) @ rot_x)
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1
    plate = _make_mesh(col, "Crossbow_Brand_RiserPlate", bm, [mats["anodized_gunmetal"], mats["cnc_cutaway_bevel"]], parent=parent, smooth=False)
    fc = bpy.data.curves.new(name="Crossbow_Brand_TextCurve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_MARK, 0.0112, 0.00070, 0.00014
    fc.align_x, fc.align_y, fc.space_character = "CENTER", "CENTER", 1.05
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
    """Import forestock rail CAD, replace boxy receiver/white grip/cookie nut with precision CNC receiver & interlocking trigger."""
    import hero_crossbow_cnc as CNC
    import hero_crossbow_trigger as TRG

    cad_root = _import_cad(col, "crossbow_tactical_body_cad.glb", "Crossbow_CAD_Chassis", hero_root)
    cad_map = _place_cad_dict(cad_root, {
        "cb_forestock_rail": ((0.205, 0.0, -0.050), (0, 0, 0), (1.84, 1.04, 0.96), "anodized_gunmetal"),
        "cb_retention_spring": ((0.025, 0.0, 0.025), (0, 0, 0), (1.05, 0.92, 1.00), "anodized_gunmetal"),
    }, mats)
    for hid in ("cb_limb_profile", "cb_riser_nose", "cb_limb_cap", "cb_stock_tube",
                "cb_receiver_housing", "cb_pistol_grip", "cb_trigger_guard", "cb_top_picatinny_cover"):
        if hid in cad_map:
            cad_map[hid].hide_render = cad_map[hid].hide_viewport = True
    CNC.clear_custom_normals(cad_map.get("cb_forestock_rail"))

    cnc = CNC.build_cnc_compound_kit(col, mats, hero_root)
    trg = TRG.build_trigger_assembly(col, mats, hero_root)
    cad_map["cb_riser_nose"] = cnc["cnc_riser"]
    cad_map["cb_stock_tube"] = cnc["buttstock"]
    cad_map["cb_receiver_housing"] = trg["receiver"]
    cad_map["cb_pistol_grip"] = trg["pistol_grip"]
    cad_map["cb_trigger_guard"] = trg["guard"]
    return {"cad_root": cad_root, "cad_map": cad_map, "trg_map": trg["trg_map"], "cnc": cnc, "trg": trg}


def _animate_mechanics(limbs: list[Any], bowstring: Any, cnc: dict[str, Any], trg: dict[str, Any], mats: dict[str, Any]) -> None:
    """Bake flexing limb, cam, yoke & string whip keys, interlocking trigger kinematics, anchored springs & amber limb glow."""
    import hero_crossbow_cnc as CNC

    frames = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=5, dense_windows=((1, 20), (470, 505), (891, 975), (1130, 1285)))
    CNC.animate_compound_cams(cnc["cams"], frames)
    trg_map = trg["trg_map"]
    nut, sear, blade = (trg_map.get(k) for k in ("trigger_rolling_nut", "trigger_sear_lever", "trigger_blade_tactical"))
    sear_sp, trig_sp = trg.get("sear_spring"), trg.get("trig_spring")
    v_mat = mats["carbon_fiber_limb"].node_tree.nodes.get("Limb_Stress_Emit")
    v_vfx = mats["limb_flex_stress_glow"].node_tree.nodes.get("Limb_Stress_Strength")
    v_str = mats["dyneema_bowstring"].node_tree.nodes.get("String_Tension_Emit")
    v_srv = mats["bowstring_serving"].node_tree.nodes.get("String_Tension_Emit")
    f_brace = float(C.EV["limb_snap_start"]) + 28.0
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
        for obj, rot_y in ((nut, st["latch_deg"]), (sear, 18.0 * st["sear_drop"]), (blade, 24.0 * st["trigger_pull"])):
            if obj is not None:
                obj.rotation_euler = Euler((0.0, math.radians(rot_y), 0.0), "XYZ")
                obj.keyframe_insert("rotation_euler", frame=f)
        if sear_sp is not None:
            sear_sp.scale = (1.0, 1.0, C.lerp(1.0, 0.77, st["sear_drop"]))
            sear_sp.keyframe_insert("scale", frame=f)
        if trig_sp is not None:
            trig_sp.scale = (C.lerp(1.0, 0.85, st["trigger_pull"]), 1.0, 1.0)
            trig_sp.keyframe_insert("scale", frame=f)
        g, sg = C.limb_elastic_glow(ff), C.string_tension_glow(ff)
        for node, val in ((v_mat, 9.5 * g), (v_vfx, 5.2 * g), (v_str, 6.2 * sg), (v_srv, 7.5 * sg)):
            if node is not None:
                node.outputs[0].default_value = val; node.outputs[0].keyframe_insert("default_value", frame=f)


def build_hero_crossbow(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble full Hero Compound Crossbow (`+X` firing axis), CNC receiver/cams, flexing limbs, Dyneema string, trigger cutaway & brand."""
    stand_root, hero_root = bpy.data.objects.new("Hero_Crossbow_StandRoot", None), bpy.data.objects.new("Crossbow_Hero_Root", None)
    stand_root.empty_display_type, stand_root.empty_display_size = "PLAIN_AXES", 0.14
    hero_root.empty_display_type, hero_root.empty_display_size = "PLAIN_AXES", 0.12
    hero_root.location, hero_root.parent = Vector(C.CROSSBOW_POS), stand_root
    col.objects.link(stand_root); col.objects.link(hero_root)
    if local_roots is not None:
        local_roots["crossbow"] = hero_root; local_roots.setdefault("hero", hero_root)
    cad = _assemble_cad_parts(col, mats, hero_root)
    limbs = [_build_flexing_limb(col, f"Crossbow_CarbonLimb_{s}", d, mats["carbon_fiber_limb"], hero_root) for s, d in (("L", +1), ("R", -1))]
    glows = [_build_flexing_limb(col, f"VFX_LimbStressGlow_{s}", d, mats["limb_flex_stress_glow"], hero_root, inflate=0.0016, u_lo=0.14, u_hi=0.80) for s, d in (("L", +1), ("R", -1))]
    for g in glows:
        if hasattr(g, "visible_glossy"):
            g.visible_glossy = False
    bowstring = _build_bowstring(col, mats, hero_root)
    brand_plate, brand_stencil = _build_brand_stencil(col, mats, hero_root)
    _animate_mechanics([*limbs, *glows], bowstring, cad["cnc"], cad["trg"], mats)
    trg = cad["trg"]
    print(f"[Hero Crossbow] Assembled CNC receiver/grip + interlocking latch/sear/trigger + anchored springs + `{C.BRAND_MARK}`", flush=True)
    return {
        "stand_root": stand_root, "hero_root": hero_root, "cad": cad, "limbs": limbs, "limb_glows": glows,
        "bowstring": bowstring, "cut_box": trg["cut_box"], "obs_liner": trg["obs_liner"],
        "axles": trg["axles"], "springs": trg["springs"], "brand_plate": brand_plate, "brand_stencil": brand_stencil,
    }
