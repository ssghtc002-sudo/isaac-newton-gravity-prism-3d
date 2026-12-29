"""p20_v4_upgrade.py — S3-20 V4.2: Ransom-Rest, 92 RB Cards, Deck 8 Bulge, Unobstructed 7S/2D, Charred Shoulder Card & Cinema (<= 345L)."""
from __future__ import annotations
import json, math, sys; from contextlib import contextmanager; from pathlib import Path; from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC, _EP_ROOT = Path(__file__).resolve().parent, Path(__file__).resolve().parents[1]; _REPO_ROOT = _EP_SRC.parents[2]
[sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import cc0_assets, p20_hero_acting as HACT, p20_v5_fixes as V5FIX, studio_animation as SA, studio_cinema_lookdev as V3LOOK, studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402
_MANIFEST_IDS = {"poker_chips": "63e6e02f-7ac9-4308-8229-32919c5578d6", "playing_cards": "7c8318b2-4ebd-4b6e-a782-6e394d2fba0e"}
@contextmanager
def _mute_heavy_modifiers(keep_cols: set[str] | None = None) -> Any:
    saved = [(m, m.show_viewport) for o in bpy.data.objects if o.rigid_body is None for m in getattr(o, "modifiers", ()) if m.show_viewport]
    excl = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if keep_cols and lc.collection.name not in keep_cols]
    [setattr(m, "show_viewport", False) for m, _ in saved]; [setattr(lc, "exclude", True) for lc, _ in excl]
    try: yield
    finally: [setattr(lc, "exclude", p) for lc, p in excl]; [setattr(m, "show_viewport", sv) for m, sv in saved]
def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name); (scene.collection.children.link(col) if col.name not in scene.collection.children else None); return col
def _hide_perm(obj: Any) -> None:
    if obj is not None: obj.animation_data_clear(); obj.hide_viewport = obj.hide_render = True
def _prune_fcurves_from(id_obj: Any, min_frame: int) -> None:
    if (ad := getattr(id_obj, "animation_data", None)) is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        [fc.keyframe_points.remove(fc.keyframe_points[i], fast=True) for i in range(len(fc.keyframe_points) - 1, -1, -1) if float(fc.keyframe_points[i].co.x) >= float(min_frame) - 0.1]; fc.update()
def _scale_light(lo: Any, scale: float, min_f: int = 1, col_l: tuple[float, float, float] | None = None) -> None:
    if lo is None or not getattr(lo, "data", None): return
    if col_l is not None: lo.data.color = col_l
    if (ad := getattr(lo.data, "animation_data", None)) is None or ad.action is None:
        if min_f <= 1: lo.data.energy *= float(scale)
        return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if fc.data_path == "energy": [setattr(kp.co, "y", kp.co.y * float(scale)) for kp in fc.keyframe_points if float(kp.co.x) >= float(min_f) - 0.1]; fc.update()
def _load_v4_card_img(fn: str, name: str) -> Any | None:
    for d in (_EP_ROOT / "assets", Path("/opt/newton_repo/episodes/how-many-playing-cards-stop-bullet/assets")):
        if (fp := d / fn).is_file():
            im = bpy.data.images.load(str(fp), check_existing=True); im.name, im.colorspace_settings.name = name, "sRGB"
            try: (im.pack() if im.packed_file is None else None)
            except Exception: pass
            return im
    return None
def _set_mr(nd: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> None:
    nd.clamp, nd.interpolation_type = True, interp; [setattr(nd.inputs[k], "default_value", v) for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1))]
def _make_v4_card_mat(name: str, img: Any, ref_obj: Any, mode: str = "clean") -> Any:
    """2K UV card shader (`clean`|`corner`|`center`|`heavy` radial+edge burnt soot multiply `(0.06,0.04,0.03)`)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, tex, noi, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeTexNoise", "ShaderNodeBump"))
    if ref_obj is not None: tc.object = ref_obj
    tex.image, tex.interpolation, tex.extension = img, "Cubic", "EXTEND"; nt.links.new(tc.outputs["UV"], tex.inputs["Vector"]); col_s: Any = tex.outputs["Color"]
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.28, 0.0
    [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Specular IOR Level", 0.50), ("Coat Weight", 0.52), ("Coat Roughness", 0.14), ("Subsurface Weight", 0.03)) if k in bsdf.inputs]
    if mode != "clean":
        dst, ns_c, sc_n, ad_c, mr_c, mx_c, mr_r = (n(t) for t in ("ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMapRange"))
        ctr, r0, r1, na, mf = ((0.50, 0.50, 0.0), 0.08, 0.36, 0.12, 0.94) if mode == "center" else (((0.84, 0.18, 0.0), 0.14, 0.72, 0.16, 0.95) if mode == "heavy" else ((0.94, 0.94, 0.0), 0.06, 0.28, 0.09, 0.88))
        dst.operation, dst.inputs[1].default_value, sc_n.operation, sc_n.inputs[1].default_value, ad_c.operation = "DISTANCE", ctr, "MULTIPLY", na, "ADD"
        ns_c.inputs["Scale"].default_value, ns_c.inputs["Detail"].default_value = (14.0 if mode == "heavy" else 18.0), 6.0; _set_mr(mr_c, r0, r1, mf, 0.0, "SMOOTHSTEP")
        [nt.links.new(a, b) for a, b in ((tc.outputs["UV"], dst.inputs[0]), (tc.outputs["UV"], ns_c.inputs["Vector"]), (ns_c.outputs["Fac"], sc_n.inputs[0]), (dst.outputs["Value"], ad_c.inputs[0]), (sc_n.outputs["Value"], ad_c.inputs[1]), (ad_c.outputs["Value"], mr_c.inputs["Value"]))]
        mask_s: Any = mr_c.outputs["Result"]
        if mode == "heavy":
            sp, dx, dy, mdx, mdy, emn, ead, emr, cmb = (n(t) for t in ("ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath"))
            dx.operation = dy.operation = "SUBTRACT"; dx.inputs[1].default_value = dy.inputs[1].default_value = 0.5; mdx.operation = mdy.operation = "ABSOLUTE"; emn.operation, ead.operation, cmb.operation = "MAXIMUM", "ADD", "MAXIMUM"; _set_mr(emr, 0.30, 0.50, 0.0, 0.88, "SMOOTHSTEP")
            [nt.links.new(a, b) for a, b in ((tc.outputs["UV"], sp.inputs["Vector"]), (sp.outputs["X"], dx.inputs[0]), (sp.outputs["Y"], dy.inputs[0]), (dx.outputs["Value"], mdx.inputs[0]), (dy.outputs["Value"], mdy.inputs[0]), (mdx.outputs["Value"], emn.inputs[0]), (mdy.outputs["Value"], emn.inputs[1]), (emn.outputs["Value"], ead.inputs[0]), (sc_n.outputs["Value"], ead.inputs[1]), (ead.outputs["Value"], emr.inputs["Value"]), (mask_s, cmb.inputs[0]), (emr.outputs["Result"], cmb.inputs[1]))]
            mask_s = cmb.outputs["Value"]
        mx_c.data_type, mx_c.blend_type, mx_c.clamp_factor = "RGBA", ("MULTIPLY" if mode == "heavy" else "MIX"), True; mx_c.inputs[7].default_value = (0.06, 0.04, 0.03, 1.0) if mode == "heavy" else (0.032, 0.020, 0.012, 1.0); _set_mr(mr_r, 0.0, 1.0, 0.30, 0.90)
        [nt.links.new(a, b) for a, b in ((mask_s, mx_c.inputs[0]), (col_s, mx_c.inputs[6]), (mask_s, mr_r.inputs["Value"]), (mr_r.outputs["Result"], bsdf.inputs["Roughness"]))]
        if mode == "heavy" and "Coat Weight" in bsdf.inputs:
            mr_ct = n("ShaderNodeMapRange"); _set_mr(mr_ct, 0.0, 1.0, 0.42, 0.04); nt.links.new(mask_s, mr_ct.inputs["Value"]); nt.links.new(mr_ct.outputs["Result"], bsdf.inputs["Coat Weight"])
        col_s = mx_c.outputs[2]
    nt.links.new(col_s, bsdf.inputs["Base Color"]); noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 340.0, 5.0, 0.065, 0.00018
    [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]))]; return mat
def _upgrade_clamp_brushed_metal(ref_root: Any) -> None:
    """Upgrade steel clamp bars to brushed metallic PBR (`Metallic=0.88, Roughness~0.28`, anisotropic grain & AO crevices)."""
    for nm, c0, c1 in (("P20_Clamp_Steel", (0.17, 0.19, 0.22, 1.0), (0.45, 0.48, 0.52, 1.0)), ("P20_Clamp_DarkSteel", (0.11, 0.125, 0.145, 1.0), (0.28, 0.30, 0.33, 1.0))):
        if (mat := bpy.data.materials.get(nm)) is None: continue
        mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bs, tc, mp, ns, mx, ao, aomr, m_ao, rmr, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
        if ref_root is not None: tc.object = ref_root
        mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = (38.0, 3.2, 38.0), 24.0, 8.0, 0.62
        mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", "MIX", True, c0, c1
        ao.samples, ao.inputs["Distance"].default_value = 8, 0.032; _set_mr(aomr, 0.0, 1.0, 0.48, 1.0); _set_mr(rmr, 0.22, 0.78, 0.23, 0.33)
        m_ao.data_type, m_ao.blend_type, m_ao.clamp_factor, m_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.85
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = 0.14, 0.00022, 0.88, 0.28
        [setattr(bs.inputs[k], "default_value", v) for k, v in (("Anisotropic", 0.62), ("Specular IOR Level", 0.55), ("Coat Weight", 0.0)) if k in bs.inputs]
        [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mx.inputs[0]), (ao.outputs["AO"], aomr.inputs["Value"]), (mx.outputs[2], m_ao.inputs[6]), (aomr.outputs["Result"], m_ao.inputs[7]), (m_ao.outputs[2], bs.inputs["Base Color"]), (ns.outputs["Fac"], rmr.inputs["Value"]), (rmr.outputs["Result"], bs.inputs["Roughness"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"]))]
def _build_card_mesh(name: str, hw: float, hh: float, thk: float, arch: float, mat_f: Any, mat_b: Any, mat_e: Any, cr: float = 0.0032, nx: int = 6, nz: int = 8, drape: float = 0.0) -> Any:
    """Watertight double-sided UV card (`-Y` front un-mirrored, `+Y` back un-mirrored; optional shoulder drape curve)."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); gf, gb = [], []
    for iz in range(nz + 1):
        vz, rf, rb = -hh + 2.0 * hh * (iz / float(nz)), [], []
        for ix in range(nx + 1):
            vx = -hw + 2.0 * hw * (ix / float(nx)); ax, az = max(0.0, abs(vx) - (hw - cr)), max(0.0, abs(vz) - (hh - cr)); dc = math.hypot(ax, az)
            if dc > cr and dc > 1e-6: vx, vz = math.copysign((hw - cr) + ax * (cr / dc), vx), math.copysign((hh - cr) + az * (cr / dc), vz)
            ux, uz = vx / max(1e-5, hw), vz / max(1e-5, hh); yc = (drape * (ux * ux + 0.55 * uz * uz)) if drape > 0.0 else (arch * (ux * ux - 0.38 * uz * uz))
            rf.append(bm.verts.new((vx, yc - 0.5 * thk, vz))); rb.append(bm.verts.new((vx, yc + 0.5 * thk, vz)))
        gf.append(rf); gb.append(rb)
    for iz in range(nz):
        for ix in range(nx):
            f1 = bm.faces.new((gf[iz][ix], gf[iz + 1][ix], gf[iz + 1][ix + 1], gf[iz][ix + 1])); f1.material_index, f1.smooth = 0, True
            f2 = bm.faces.new((gb[iz][ix], gb[iz][ix + 1], gb[iz + 1][ix + 1], gb[iz + 1][ix])); f2.material_index, f2.smooth = 1, True
            [setattr(lp[uv], "uv", ((lp.vert.co.x + hw) / (2.0 * hw), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f1.loops]
            [setattr(lp[uv], "uv", (1.0 - (lp.vert.co.x + hw) / (2.0 * hw), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f2.loops]
    for q in ([(gf[0][i], gf[0][i + 1], gb[0][i + 1], gb[0][i]) for i in range(nx)] + [(gf[nz][i + 1], gf[nz][i], gb[nz][i], gb[nz][i + 1]) for i in range(nx)] + [(gf[j + 1][0], gf[j][0], gb[j][0], gb[j + 1][0]) for j in range(nz)] + [(gf[j][nx], gf[j + 1][nx], gb[j + 1][nx], gb[j][nx]) for j in range(nz)]):
        fe = bm.faces.new(q); fe.material_index, fe.smooth = 2, False
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(name)
    for m in (mat_f, mat_b, mat_e): me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); return me
def _ground_glock_and_props(scene: Any, col: Any, C: Any, gun_info: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Mount Glock on CNC Ransom-Rest synced to gun beats + load BlendKit poker props on felt midground."""
    tf, zt = int(C.TOTAL_FRAMES), float(C.Z_TABLE); _hide_perm(gun_info.get("ballistic_rest") or bpy.data.objects.get("Prop_P20_BallisticRest"))
    gun_root = gun_info.get("glock_root") or gun_info.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")
    hands = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="hands", glove_style="tactical_black", hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for m in hands["meshes"]:
        for dp in ("hide_render", "hide_viewport"):
            try: m.driver_remove(dp)
            except Exception: pass
        m.animation_data_clear(); SA.keyframe_visibility(m, gun_wins, total_frames=tf)
    _hide_perm(bpy.data.objects.get("Env_P20_PokerChips"))
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True); return hands, {"props": [], "count": 0}
def _relaunch_spaced_cards(items: list[Any], orig: tuple[float, float, float], drc: tuple[float, float, float], f0: int, spd: float, is_s2: bool = False) -> None:
    """0.8mm RB margin & flat-settling fan spawn (0 vertical edge cards at f0360; 0 clamp float at f1094; 0 chest clip at f1200)."""
    o, dh = Vector(orig), Vector(drc).normalized(); u = dh.cross(Vector((0.0, 0.0, 1.0)) if abs(dh.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized(); v = dh.cross(u).normalized()
    f1, dt, n = max(2, int(f0) - 1), 1.0 / 60.0, max(1, len(items)); fp = max(1, f1 - 1)
    for i, it in enumerate(items):
        if it.rigid_body: it.rigid_body.use_margin, it.rigid_body.collision_margin, it.rigid_body.restitution = True, 0.0008, 0.14
        ang = i * 2.39996323
        if is_s2:
            loc0 = Vector((o.x - 0.024 * (i % 4) - 0.020 * (i // 4), o.y - 0.016 * (i % 4), o.z + 0.014 * (i % 4) + 0.012 * (i // 4)))
            vdir = Vector((-0.90 - 0.18 * ((i % 3) / 2.0), -0.18 + 0.12 * math.sin(ang), max(0.32, dh.z + 0.14 * math.cos(ang)))).normalized()
            rot0 = Euler((math.radians(-16.0 + 14.0 * math.sin(ang)), math.radians(14.0 * math.cos(ang)), math.radians(20.0 * math.sin(ang * 1.3))), "XYZ")
            av = Vector((5.5 * math.sin(ang), 6.5 * math.cos(ang), 6.0 * math.sin(ang * 1.7)))
        else:
            rx, rz = math.cos(ang), math.sin(ang); loc0 = o + (u * rx + v * rz) * (0.032 + 0.015 * (i // 3)) + dh * (0.014 + 0.015 * i)
            vdir = (dh * 0.72 + (u * rx + v * rz) * 0.54 + Vector((0.0, 0.0, 0.22))).normalized(); rot0 = Euler((math.radians(82.0 + 10.0 * rz), math.radians(10.0 * rx), math.radians(28.0 * math.sin(ang))), "XYZ")
            av = Vector((3.8 * math.sin(ang), 4.6 * math.cos(ang), 5.2 * math.sin(ang * 1.7)))
        vel = vdir * (spd * (0.76 + 0.42 * ((i * 7) % n) / float(n)))
        it.animation_data_clear(); it.rotation_mode = "XYZ"
        for fr in sorted({1, fp}): it.location, it.rotation_euler = loc0, rot0; it.keyframe_insert("location", frame=fr); it.keyframe_insert("rotation_euler", frame=fr)
        it.location, it.rotation_euler = loc0 + vel * dt, Euler((rot0.x + av.x * dt, rot0.y + av.y * dt, rot0.z + av.z * dt), "XYZ")
        it.keyframe_insert("location", frame=f1); it.keyframe_insert("rotation_euler", frame=f1); SA.set_fcurve_interp(it, "LINEAR", data_paths=("location", "rotation_euler"))
        if it.rigid_body:
            for fr, kv in ((1, True), (max(1, f0 - 1), True), (f0, False)): it.rigid_body.kinematic = kv; it.keyframe_insert("rigid_body.kinematic", frame=fr)
            SA.set_fcurve_interp(it, "CONSTANT", data_paths=("rigid_body.kinematic",))
def _upgrade_card_textures_and_physics(scene: Any, col: Any, C: Any, cards_info: dict[str, Any]) -> dict[str, Any]:
    """2K card decals, clamp colliders, flat-settling RB cards, brushed clamp PBR, smooth Deck 8 bulge & timed smoke."""
    tf, hw, hh, cr, z_l = int(C.TOTAL_FRAMES), float(C.CARD_HALF_X), float(C.CARD_HALF_Z), float(C.CARD_CORNER_R), float(C.Z_LINE)
    ref_root = cards_info.get("root") or bpy.data.objects.get("P20_CardsClamp_Root"); _upgrade_clamp_brushed_metal(ref_root)
    im_7s, im_2d, im_bk = _load_v4_card_img("v4_card_7spades.png", "V4_P20_Card_7S"), _load_v4_card_img("v4_card_2diamonds.png", "V4_P20_Card_2D"), _load_v4_card_img("v4_card_back.png", "V4_P20_Card_Back")
    m_edge = (cards_info.get("materials") or {}).get("edge") or bpy.data.materials.get("P20_Card_DeckEdge")
    m_7s, m_2d, m_bk = _make_v4_card_mat("Mat_P20_V4_Card7S", im_7s, ref_root), _make_v4_card_mat("Mat_P20_V4_Card2D", im_2d, ref_root), _make_v4_card_mat("Mat_P20_V4_CardBack", im_bk, ref_root)
    m_7s_ch, m_2d_ch, m_7s_sh, m_d8_ch = _make_v4_card_mat("Mat_P20_V4_Card7S_Char", im_7s, ref_root, "corner"), _make_v4_card_mat("Mat_P20_V4_Card2D_Char", im_2d, ref_root, "corner"), _make_v4_card_mat("Mat_P20_V4_Card7S_ShoulderChar", im_7s, ref_root, "heavy"), _make_v4_card_mat("Mat_P20_V4_Deck8Char", im_7s, ref_root, "center")
    for m_nm, im_new in (("P20_Card_2S", im_2d), ("P20_Card_7D", im_7s), ("P20_Card_Back", im_bk)):
        if im_new is not None and (om := bpy.data.materials.get(m_nm)) and om.use_nodes: [setattr(nd, "image", im_new) or setattr(nd, "interpolation", "Cubic") for nd in om.node_tree.nodes if nd.type == "TEX_IMAGE"]
    col_rb, passives, ym_c = _ensure_col(scene, "P20_V4_RigidBodies"), [], 0.5 * (float(C.Y_STACK_FRONT) + float(C.Y_STACK_BACK))
    for onm, shp, fric, rst in (("Env_P20_TableBaize", "CONVEX_HULL", 0.72, 0.14), ("Env_P20_Floor", "BOX", 0.68, 0.14)):
        if (po := bpy.data.objects.get(onm)) is not None: V4PHYS.ensure_passive_collider(po, friction=fric, restitution=rst, shape=shp); passives.append(po)
    for cnm, sz, loc_on in (("V4_ClampBar_TopCol", (0.104, 0.236, 0.026), (-0.004, ym_c, z_l + hh + 0.015)), ("V4_ClampBar_BotCol", (0.104, 0.236, 0.026), (-0.004, ym_c, z_l - hh - 0.013)), ("V4_ClampBar_PedCol", (0.198, 0.258, 0.305), (-0.008, ym_c, float(C.Z_TABLE) + 0.152))):
        bm_c = bmesh.new(); bmesh.ops.create_cube(bm_c, size=1.0); bmesh.ops.scale(bm_c, vec=sz, verts=bm_c.verts[:]); me_c = bpy.data.meshes.new(f"Mesh_{cnm}"); bm_c.to_mesh(me_c); bm_c.free()
        co = bpy.data.objects.new(cnm, me_c); col_rb.objects.link(co); co.location, co.hide_render = (loc_on[0], loc_on[1], -5.0), True
        if (rb_c := V4PHYS.ensure_passive_collider(co, friction=0.55, restitution=0.18, shape="BOX")): rb_c.kinematic = True
        for fr, lc in ((1, (loc_on[0], loc_on[1], -5.0)), (734, (loc_on[0], loc_on[1], -5.0)), (735, loc_on), (tf, loc_on)): co.location = lc; co.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(co, "CONSTANT", frames=(734,)); co.hide_viewport = True; passives.append(co)
    passives.extend(V5FIX.add_walnut_rack_colliders(col_rb, C, tf))
    bpy.ops.object.effector_add(type="TURBULENCE", location=(0.0, 0.56, z_l + 0.08)); tb = bpy.context.active_object; tb.name = "V4_P20_CardTurb"; tb.field.strength, tb.field.size, tb.field.noise, tb.field.flow = 0.14, 0.62, 0.72, 0.10
    if tb.name not in col_rb.objects: col_rb.objects.link(tb)
    c_meshes = [_build_card_mesh(f"Mesh_V4_RBCard_{i}", hw, hh, 0.00055, ar, mf, m_bk, m_edge, cr) for i, (ar, mf) in enumerate(((0.0022, m_7s), (-0.0020, m_2d), (0.0028, m_7s_ch), (-0.0026, m_2d_ch)))]
    t_meshes = V5FIX.build_torn_card_half_meshes(hw, hh, cr, {"7s_ch": m_7s_ch, "2d_ch": m_2d_ch, "back": m_bk, "edge": m_edge})
    pick_c, pick_t = (lambda idx, _r: c_meshes[idx % len(c_meshes)]), (lambda idx, _r: t_meshes[idx % len(t_meshes)])
    f_d1, f_s2, f_stp = int(C.EV["deck1_hit"]), int(C.EV["shot2_fire"]), int(C.EV["bullet_stop"])
    f_b1b1, f_b1c1, f_b51, f_b6a1 = int(C.BEATS["1B_POCKET_DECK_SHRED"][1]), int(C.BEATS["1C_FIVE_DECKS_SHRED"][1]), int(C.BEATS["5_FRICTION_DEAD_STOP"][1]), int(C.BEATS["6A_HERO_RELIEF"][1])
    burst_specs = [
        ("V4_RB_PocketCards", (-0.042, float(C.Y_POCKET_DECK) - 0.036, z_l + 0.012), (0.32, -0.78, 0.54), f_d1, 12, 2.25, 0.68, 200, (f_d1, f_b1b1), 0.42, 0.22, False, True),
        *[(f"V4_RB_FiveDeck{i + 1}", (0.0, float(dy) + 0.018, z_l + 0.018), (-0.36 if i % 2 == 0 else -0.18, 0.72, 0.56), int(C.EV[f"five_deck_{i + 1}"]), 8, 2.45 + 0.12 * i, 0.82, 210 + i, (int(C.EV[f"five_deck_{i + 1}"]), f_b1c1), 0.36, 0.24, False, False) for i, dy in enumerate(C.FIVE_DECK_YS)],
    ]
    all_rb: list[Any] = []; [col_rb.objects.link(po) for po in passives if po.name not in col_rb.objects]
    try:
        with _mute_heavy_modifiers({col_rb.name, "RigidBodyWorld"}):
            for pfx, org, drc, f0, cnt, spd, spr, sd, win, ld, ad, is_s2, is_torn in burst_specs:
                its = V4PHYS.spawn_rigidbody_burst_items(pick_t if is_torn else pick_c, org, drc, f0, count=cnt, speed=spd, spread=spr, mass=0.005, angular_vel=12.0, restitution=0.14, hide_before=True, seed=sd, col=col_rb, name_prefix=pfx)
                _relaunch_spaced_cards(its, org, drc, f0, spd, is_s2=is_s2)
                for it in its:
                    if it.rigid_body: it.rigid_body.linear_damping, it.rigid_body.angular_damping = ld, ad
                    SA.keyframe_visibility(it, [win], total_frames=tf)
                all_rb.extend(its)
            if (rbw := scene.rigidbody_world) is not None:
                for fr, ts in ((1, 1.0), (f_stp - 1, 1.0), (f_stp, 0.24), (1176, 0.24), (1177, 0.55), (tf, 0.55)): rbw.time_scale = ts; rbw.keyframe_insert("time_scale", frame=fr)
                SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("rigidbody_world.time_scale",))
            V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    finally: [col_rb.objects.unlink(po) for po in passives if not po.name.startswith(("V4_ClampBar_", "V5_RackCol_")) and po.name in col_rb.objects]
    bulge_ok = False
    if (dks := cards_info.get("stack_decks")) and len(dks) >= 8:
        scene.frame_set(f_stp); bpy.context.view_layer.update()
        bulge_ok = V4PHYS.add_soft_impact_bulge(dks[-1], (0.0, float(C.Y_STACK_BACK), z_l), (0.0, 1.0, 0.0), 0.032, 0.018, 1036, f_stp, 1134, residual=0.92) is not None
    if (sp_d8 := cards_info.get("deck8_splay")) is not None and sp_d8.data and len(sp_d8.data.materials): sp_d8.data.materials[0] = m_d8_ch
    if (m_sc := bpy.data.materials.get("P20_Crater_Scorch")) and m_sc.node_tree and (bs_s := next((n for n in m_sc.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)): bs_s.inputs["Base Color"].default_value = (0.015, 0.010, 0.008, 1.0)
    plumes = [V4PHYS.spawn_volumetric_smoke_plume(*sp, col) for sp in (("V4_P20_Smoke_Shot1Muzzle", (0.0, float(C.Y_MUZZLE) + 0.032, z_l), (0.0, 1.0, 0.16), 2, 6, 22, 0.14, (0.76, 0.74, 0.70), 1.9, 2.4), ("V4_P20_Smoke_FiveDecks", (-0.04, float(C.FIVE_DECK_YS[2]), z_l + 0.02), (-0.18, 0.88, 0.35), 262, 318, 390, 0.34, (0.86, 0.82, 0.74), 1.5, 0.0), ("V4_P20_Smoke_Shot2Muzzle", (0.0, float(C.Y_MUZZLE) + 0.036, z_l), (0.0, 1.0, 0.16), f_s2 + 4, f_s2 + 8, f_s2 + 24, 0.14, (0.68, 0.70, 0.74), 0.65, 1.2), ("V4_P20_Smoke_Deck8Char", (-0.015, float(C.Y_STACK_BACK) + 0.022, z_l + 0.018), (-0.18, 0.28, 0.94), f_stp - 4, f_stp + 28, f_b6a1, 0.15, (0.84, 0.80, 0.74), 1.8, 0.0))]
    return {"rb_cards": len(all_rb), "bulge": bulge_ok, "smoke_plumes": len(plumes), "mats": {"7s_ch": m_7s_ch, "2d_ch": m_2d_ch, "7s_sh": m_7s_sh, "back": m_bk, "edge": m_edge}}
def _choreograph_beat6_and_shoulder_card(scene: Any, col: Any, C: Any, cards_info: dict[str, Any], hero_info: dict[str, Any], card_mats: dict[str, Any]) -> dict[str, Any]:
    """Beat 6B/6C: Thumb-behind/index-front 7S/2D pinch, mushroomed slug, hand-height drop, shoulder card & deadpan stare."""
    return V5FIX.build_beat6_reveal_and_deadpan(scene, col, C, cards_info, hero_info, card_mats, _build_card_mesh, _mute_heavy_modifiers, _prune_fcurves_from, _hide_perm)
def _upgrade_beat2_dof_and_gold_wake(scene: Any, C: Any) -> None:
    """Lock Beat 2 (f393..468) DoF strictly onto 5-deck stand / bullet plane & boost warm-gold refractive slipstream wake."""
    b2_0, b2_1 = int(C.BEATS["2_REWIND_TRACK"][0]), int(C.BEATS["2_REWIND_TRACK"][1])
    if (cam := scene.camera) is not None and cam.data and cam.data.dof:
        for fr in range(b2_0, b2_1 + 1):
            loc, by = C.camera_pose_tuple(float(fr))[0], float(C.bullet_pos_at(float(fr))[1]); y_foc = SA.lerp(0.44, by, 0.35 + 0.65 * SA.smoothstep(436.0, 464.0, float(fr)))
            cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = max(0.20, math.dist(loc, (0.0, y_foc, float(C.Z_LINE)))), SA.lerp(2.0, 4.2, SA.smoothstep(442.0, 468.0, float(fr)))
            cam.data.keyframe_insert("dof.focus_distance", frame=fr); cam.data.keyframe_insert("dof.aperture_fstop", frame=fr)
        SA.set_fcurve_interp(cam.data, "CONSTANT", frames=(b2_0 - 1, b2_1))
    for fr, sh in ((b2_0, 0.06), (b2_1, 0.06)): scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=fr)
    SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("render.motion_blur_shutter",))
    if (wk := bpy.data.objects.get("VFX_P20_RewindWake")) is not None: wk.scale = Vector((1.35, 1.18, 1.35))
    if (mw := bpy.data.materials.get("Mat_P20_RewindCyanWake")) is not None and mw.node_tree:
        for nd in mw.node_tree.nodes:
            if nd.type == "BSDF_GLASS": nd.inputs["Color"].default_value, nd.inputs["IOR"].default_value, nd.inputs["Roughness"].default_value = (1.00, 0.90, 0.62, 1.0), 1.036, 0.03
            elif nd.type == "EMISSION": nd.inputs["Color"].default_value, nd.inputs["Strength"].default_value = (1.00, 0.76, 0.24, 1.0), 2.8
            elif nd.type == "MATH" and nd.operation == "MULTIPLY" and not nd.inputs[1].is_linked and abs(float(nd.inputs[1].default_value) - 0.085) < 0.02: nd.inputs[1].default_value = 0.26
def apply_p20_v4_geometry_and_physics(scene: Any, col: Any, C: Any, ctx: dict[str, Any]) -> dict[str, Any]:
    """Run V4.2 Ransom-Rest mount, BlendKit poker props, 92 RB cards, 22mm Deck 8 bulge & Beat 6 reveal."""
    col_v4 = _ensure_col(scene, "P20_V4_Upgrade"); hands, props = _ground_glock_and_props(scene, col_v4, C, ctx["gun"])
    phys = _upgrade_card_textures_and_physics(scene, col_v4, C, ctx["cards"]); end = _choreograph_beat6_and_shoulder_card(scene, col_v4, C, ctx["cards"], ctx["hero"], phys["mats"])
    return {"hands": len(hands["meshes"]), "props": props, "physics": {k: v for k, v in phys.items() if k != "mats"}, "ending": end}
def apply_p20_v4_character_and_cinema(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Run V4.2 vegas_poker polish, intact burgundy casino_vest, moody 2900K Beat 6 lighting, Beat 2 DoF & micro-life."""
    col_v4, tf, rx0, ry1, f_6a0 = _ensure_col(scene, "P20_V4_Upgrade"), int(C.TOTAL_FRAMES), float(C.ROOM_X_MIN), float(C.ROOM_Y_MAX), int(C.BEATS["6A_HERO_RELIEF"][0])
    v4_pol = V4CIN.apply_v4_cinema_polish(scene, preset="vegas_poker", samples=int(samples), hero_pos=(0.0, 0.85, 1.22), rim_offset=(-1.15, 1.05, 0.92), acc_offset=(1.15, -0.35, 0.72), rim_scale=0.55, acc_scale=0.65, exposure_delta=0.0, bokeh_points=None)
    [setattr(lo, "visible_camera", False) for lo in ((v4_pol.get("v3") or {}).get("rim"), (v4_pol.get("v3") or {}).get("accent")) if lo is not None]
    for nm, p0, p1, rad, rgb, en in (("V3_P20_BackRailBias", (-2.22, ry1 - 0.052, 1.224), (2.10, ry1 - 0.052, 1.224), 0.0075, (1.00, 0.58, 0.18), 11.0), ("V3_P20_BackCoveBias", (-2.22, ry1 - 0.052, 2.244), (2.10, ry1 - 0.052, 2.244), 0.0070, (1.00, 0.64, 0.24), 8.5), ("V3_P20_LeftRailBias", (rx0 + 0.052, -1.55, 1.224), (rx0 + 0.052, 2.18, 1.224), 0.0075, (1.00, 0.58, 0.18), 10.5)): V3LOOK.add_cinema_accent_bar(nm, p0, p1, radius=rad, rgb=rgb, energy=en)
    b2_0, b2_1 = int(C.BEATS["2_REWIND_TRACK"][0]), int(C.BEATS["2_REWIND_TRACK"][1])
    for ob in V3LOOK.add_cinema_string_lights("V3_P20_LoungeStringLights", (-2.05, ry1 - 0.18, 2.56), (1.35, ry1 - 0.18, 2.56), count=9, sag=0.12, rgb=(1.00, 0.64, 0.22), energy=22.0):
        if ob.type == "LIGHT": ob.visible_camera = False
        else: (setattr(ob, "visible_camera", False) if ob.type == "MESH" and ob.location.x < -1.40 else None); SA.keyframe_visibility(ob, [(1, b2_0 - 1), (b2_1 + 1, tf)], total_frames=tf)
    if (rl := bpy.data.objects.get("Light_P20_RewindCyanRim")) is not None and rl.data: _scale_light(rl, 0.45, col_l=(1.00, 0.78, 0.36))
    _upgrade_beat2_dof_and_gold_wake(scene, C); hero_dict = {"rig": ctx["hero"]["rig"], "body": ctx["hero"]["body"], "eyes": ctx["hero"]["eyes"], **(ctx["hero"].get("parts") or {})}
    skin_st, hair_st, ward_st = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_dict, drenched=False), V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_dict, wet=False), V4CHAR.apply_v4_wardrobe_variety(scene, hero_dict, style="casino_vest", drenched=False)
    [SA.keyframe_visibility(ob, [(22, int(C.BEATS["1B_POCKET_DECK_SHRED"][1])), (f_6a0, tf)], total_frames=tf) for ob in [hero_dict.get("babyhair")] + [bpy.data.objects.get(n) for n in ward_st.get("accessories", ())] if ob is not None]
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, tuple(C.HERO_HEAD_CENTER), key_side=-1, warm_temp=(1.0, 0.76, 0.44), rim_rgb=(0.55, 0.78, 1.0), char_objs=hero_dict, frame_start=f_6a0, frame_end=tf)
    for nm, sc, mf, col_l in (("V4_Rembrandt_Key", 0.50, 1, (1.0, 0.76, 0.44)), ("V4_Rembrandt_Fill", 0.0, 1, None), ("V4_Rembrandt_Rim", 0.50, 1, None), ("L_P20_Beat6_RembrandtKey", 0.38, f_6a0, (1.00, 0.72, 0.40)), ("L_P20_Beat6_TorsoKey", 0.22, f_6a0, (1.00, 0.78, 0.46)), ("L_P20_Beat6_LowerTorsoRim", 0.35, f_6a0, None), ("L_P20_Beat6_LeftWaistRim", 0.35, f_6a0, None), ("L_P20_Beat6_BackRimHair", 0.38, f_6a0, (1.00, 0.86, 0.70)), ("L_P20_HeroRim6500K", 0.42, f_6a0, None), ("L_P20_HeroRimWarm3200K", 0.48, f_6a0, None)): _scale_light(bpy.data.objects.get(nm), sc, min_f=mf, col_l=col_l)
    if (bk := bpy.data.objects.get("L_P20_Beat6_RembrandtKey")) is not None and bk.data: bk.data.spot_size = math.radians(32.0)
    if (dup_cl := bpy.data.objects.get("V4_EyeCatchlight")) is not None: (setattr(dup_cl.data, "energy", 0.0) if dup_cl.data else None); _hide_perm(dup_cl)
    rig = hero_dict["rig"]; mm1, mm2 = V4CHAR.add_v4_living_micro_motion(rig, 75, int(C.BEATS["1B_POCKET_DECK_SHRED"][1]), breath_amp=0.65, intensity=0.55, seed=20), V4CHAR.add_v4_living_micro_motion(rig, f_6a0, tf, breath_amp=0.52, intensity=0.42, seed=120)
    SA.set_fcurve_interp(rig, "CONSTANT", frames=tuple(fr for fr in (166, f_6a0 - 1, int(C.BEATS.get("6B_POCKET_HAND_REVEAL", C.BEATS.get("6B_SHOCK_HEADSHOT", (1222, tf)))[0]) - 1, int(C.BEATS.get("6C_DEADPAN_FOLD", (tf + 1, tf + 1))[0]) - 1) if 1 <= fr <= tf))
    motes = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.55, 1.38), bounds=(1.8, 2.0, 1.0), count=95, seed=20, color=(1.0, 0.90, 0.70), emission=0.72, col=col_v4)
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P20_CasinoPendantShaft", location=(0.0, 0.56, 1.66), scale=(1.15, 0.96, 1.18), rotation=(0.0, 0.0, 0.0), density=0.0065, color=(1.0, 0.84, 0.56), anisotropy=0.66, col=col_v4)
    [SA.keyframe_visibility(ob, [(1, int(C.BEATS["4B_XRAY_PANCAKE"][0]) - 1), (int(C.BEATS["5_FRICTION_DEAD_STOP"][0]), tf)], total_frames=tf) for ob in list(motes.get("layers", ())) + [shaft]]
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces, scene.cycles.volume_bounces = max(32, int(scene.cycles.transparent_max_bounces)), max(1, int(scene.cycles.volume_bounces))
    return {"cinema": v4_pol, "skin": skin_st, "hair": hair_st, "wardrobe": ward_st, "rembrandt": remb, "micro": (mm1, mm2), "motes": motes["count"], "shaft": shaft.name}
