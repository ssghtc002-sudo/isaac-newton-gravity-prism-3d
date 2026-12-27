"""p19_v4_upgrade.py — S3-19 Gold Bar V4.3: Ransom Rest, 2K Stamp, Conformed Straps, Leather Boots, Brushed Steel & 6C Settle."""
from __future__ import annotations
from contextlib import contextmanager
import json, math, sys
from pathlib import Path
from typing import Any, Iterator
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT, _REPO_ROOT = _EP_SRC.parent, _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p19_gold_bar as GBAR, p19_hero_acting as ACT  # noqa: E402
import studio_animation as SA, studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402

_MANIFEST_FALLBACK = {"safe": "fc5d4875-521e-4c72-bf0c-e27078862ee5", "gold_bar": "169e7088-6532-493e-9f55-6f283ebb00e8"}
_CHEST_KEYS = ((1135, (0.0, 0.858, 1.245), 0.0), (1188, (0.0, 0.854, 1.240), 1.2), (1224, (0.0, 0.802, 1.174), 7.2), (1266, (0.0, 0.774, 1.124), 9.2), (1283, (0.0, 0.768, 1.106), 10.0))

def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    return col
def _hide_perm(obj: Any) -> None:
    if obj is not None: [o.animation_data_clear() or setattr(o, "hide_render", True) or setattr(o, "hide_viewport", True) for o in [obj, *getattr(obj, "children_recursive", ())]]
def _fcurves(id_block: Any) -> list[Any]:
    ad = getattr(id_block, "animation_data", None)
    return list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))) if (ad and ad.action) else []
def _clear_keys_from(id_block: Any, f_min: int) -> None:
    for fc in _fcurves(id_block):
        if fc.data_path.startswith("hide_"): continue
        [fc.keyframe_points.remove(fc.keyframe_points[i], fast=True) for i in range(len(fc.keyframe_points) - 1, -1, -1) if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1]; fc.update()
def _set_cut_const(id_block: Any, cuts: tuple[int, ...]) -> None:
    [setattr(kp, "interpolation", "CONSTANT") for fc in _fcurves(id_block) for kp in fc.keyframe_points if any(abs(float(kp.co.x) - float(cf)) < 0.25 for cf in cuts)]
def _scale_light(lo: Any, fac: float, f_min: int = 1, col: tuple[float, float, float] | None = None) -> None:
    if lo is None or lo.data is None: return
    if col is not None: lo.data.color = col
    fcs = [fc for fc in _fcurves(lo.data) if fc.data_path == "energy"]
    if fcs:
        for fc in fcs: [setattr(kp.co, "y", kp.co.y * float(fac)) for kp in fc.keyframe_points if float(kp.co.x) >= float(f_min) - 0.1]; fc.update()
    elif f_min <= 1: lo.data.energy = float(lo.data.energy) * float(fac)
def _wire(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None: [nt.links.new(a, b) for a, b in pairs]
def _set_mr(mr: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> None:
    mr.clamp, mr.interpolation_type, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, interp, f0, f1, t0, t1
@contextmanager
def _fast_bake_scope() -> Iterator[None]:
    mods = [m for o in bpy.data.objects if o.rigid_body is None for m in getattr(o, "modifiers", ()) if m.show_viewport]
    vis = [(o, o.hide_viewport) for o in bpy.data.objects if o.rigid_body is None and o.type in ("MESH", "CURVES", "ARMATURE") and not o.hide_viewport]
    acts = [(o.animation_data, o.animation_data.action, getattr(o.animation_data, "action_slot", None)) for o in bpy.data.objects if o.rigid_body is None and o.animation_data and o.animation_data.action]
    try: [setattr(m, "show_viewport", False) for m in mods]; [setattr(o, "hide_viewport", True) for o, _ in vis]; [setattr(ad, "action", None) for ad, _, _ in acts]; yield
    finally:
        for ad, act, sl in acts:
            ad.action = act
            if sl is not None and hasattr(ad, "action_slot"):
                try: ad.action_slot = sl
                except Exception: pass
        [setattr(o, "hide_viewport", hv) for o, hv in vis]; [setattr(m, "show_viewport", True) for m in mods]
def _load_manifest_id(key: str) -> str:
    for mp in (_REPO_ROOT / "assets" / "v4_asset_manifest.json", Path("/opt/newton_repo/assets/v4_asset_manifest.json")):
        if mp.is_file():
            try:
                if (pid := str(json.loads(mp.read_text(encoding="utf-8")).get("props", {}).get(key, {}).get("id", "")).strip()): return pid
            except Exception: pass
    return _MANIFEST_FALLBACK[key]

def _ground_glock_ransom_rest(scene: Any, gun: dict[str, Any], C: Any) -> dict[str, Any]:
    """Replace old block rest with grounded CNC Ransom-Rest on Z_TABLE_TOP & kill cyan rewind point light."""
    tf, b6_0 = int(C.TOTAL_FRAMES), int(C.BEATS["6A_ARMOR_STRAP_HERO"][0])
    _hide_perm(gun.get("ballistic_rest") or bpy.data.objects.get("Prop_P19_BallisticRest"))
    gun_root = gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("GOYAL_ZEV_GLOCK_Root")
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"])], mode="ransom_rest", table_z=float(C.Z_TABLE_TOP), hide_after_frame=b6_0 - 1) if gun_root else {}
    [SA.keyframe_visibility(o, [(1, b6_0 - 1)], total_frames=tf) for o in (gun.get("gun_meshes") or ()) if o is not None and o != gun.get("ballistic_rest")]
    if (ll_g := bpy.data.collections.get("LL_P19_GunOnly")) is not None: [ll_g.objects.link(o) for o in (res.get("meshes") or ()) if o.name not in ll_g.objects]
    _scale_light(gun.get("rewind_light") or bpy.data.objects.get("Light_P19_RewindCyanRim"), 0.22, 1, (1.0, 0.90, 0.72))
    return {"ransom_meshes": len(res.get("meshes") or ())}

def _upgrade_gold_stamp_and_vault_props(col: Any, bar: dict[str, Any], env: dict[str, Any]) -> dict[str, Any]:
    """Wire crisp 2K GOYAL MINT stamp + cast micro-pits (rough 0.14..0.28) onto gold bars & dress deep vault."""
    for k in ("stamps", "chest_stamps"): [_hide_perm(so) for so in (bar.get(k) or ())]
    png = next((p for p in (_EP_ROOT / "assets" / "v4_gold_stamp_2k.png", Path("/opt/newton_repo/episodes/can-gold-bar-stop-bullet/assets/v4_gold_stamp_2k.png")) if p.is_file()), None)
    if png is None: raise FileNotFoundError("Missing v4_gold_stamp_2k.png")
    img = bpy.data.images.load(str(png), check_existing=True); img.name, img.colorspace_settings.name = "V4_P19_GoldStamp_2K", "sRGB"
    try: img.pack()
    except Exception: pass
    patched = 0
    for mat in list(bpy.data.materials):
        if not (mat and mat.name.startswith("P19_Gold_24k_Cast") and mat.use_nodes and mat.node_tree): continue
        nt, bs = mat.node_tree, next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or nt.nodes.get("V4_GoldStamp_Tex") is not None: continue
        for nd in nt.nodes:
            if nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Min"].default_value) - 0.10) < 0.02: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.14, 0.28
        n = nt.nodes.new; tc, sep, m_u, m_v, m_y, m_x0, m_x1, m_z0, m_z1, cmb, tex, bw, m_rec = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", *(["ShaderNodeMapRange"] * 7), "ShaderNodeCombineXYZ", "ShaderNodeTexImage", "ShaderNodeRGBToBW", "ShaderNodeMapRange"))
        [_set_mr(*a) for a in ((m_u, -0.0285, 0.0285, 0.0, 1.0), (m_v, 0.042, 0.105, 0.0, 1.0), (m_y, -0.0215, -0.0245, 0.0, 1.0), (m_x0, -0.0288, -0.0272, 0.0, 1.0), (m_x1, 0.0272, 0.0288, 1.0, 0.0), (m_z0, 0.0415, 0.0432, 0.0, 1.0), (m_z1, 0.1035, 0.1055, 1.0, 0.0), (m_rec, 0.22, 0.56, 1.0, 0.0))]
        tex.name, tex.image, tex.extension, tex.interpolation = "V4_GoldStamp_Tex", img, "CLIP", "Cubic"
        def _mul(a: Any, b: Any) -> Any: md = n("ShaderNodeMath"); md.operation, md.use_clamp = "MULTIPLY", True; _wire(nt, ((a, md.inputs[0]), (b, md.inputs[1]))); return md.outputs["Value"]
        _wire(nt, ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], m_u.inputs["Value"]), (sep.outputs["Z"], m_v.inputs["Value"]), (sep.outputs["Y"], m_y.inputs["Value"]), (sep.outputs["X"], m_x0.inputs["Value"]), (sep.outputs["X"], m_x1.inputs["Value"]), (sep.outputs["Z"], m_z0.inputs["Value"]), (sep.outputs["Z"], m_z1.inputs["Value"]), (m_u.outputs["Result"], cmb.inputs["X"]), (m_v.outputs["Result"], cmb.inputs["Y"]), (cmb.outputs["Vector"], tex.inputs["Vector"]), (tex.outputs["Color"], bw.inputs["Color"]), (bw.outputs["Val"], m_rec.inputs["Value"])))
        rec_m = _mul(_mul(_mul(m_y.outputs["Result"], _mul(m_x0.outputs["Result"], m_x1.outputs["Result"])), _mul(m_z0.outputs["Result"], m_z1.outputs["Result"])), m_rec.outputs["Result"])
        c_in, r_in, n_in = bs.inputs["Base Color"], bs.inputs["Roughness"], bs.inputs["Normal"]
        c_src, r_src, n_src = (s.links[0].from_socket if s.is_linked else None for s in (c_in, r_in, n_in)); [nt.links.remove(s.links[0]) for s in (c_in, r_in, n_in) if s.is_linked]
        mc, mr_s, vor, p_mr, b_pit, b_st = (n(t) for t in ("ShaderNodeMix", "ShaderNodeMix", "ShaderNodeTexVoronoi", "ShaderNodeMapRange", "ShaderNodeBump", "ShaderNodeBump"))
        mc.data_type, mc.blend_type, mc.clamp_factor, mc.inputs[7].default_value, mr_s.data_type, mr_s.clamp_factor, mr_s.inputs[3].default_value = "RGBA", "MULTIPLY", True, (0.44, 0.30, 0.11, 1.0), "FLOAT", True, 0.34
        vor.inputs["Scale"].default_value, b_pit.inputs["Strength"].default_value, b_pit.inputs["Distance"].default_value, b_st.inputs["Strength"].default_value, b_st.inputs["Distance"].default_value, b_st.invert = 195.0, 0.08, 0.00022, 0.56, 0.00048, True; _set_mr(p_mr, 0.0, 0.18, 0.0, 1.0)
        (nt.links.new(c_src, mc.inputs[6]) if c_src else setattr(mc.inputs[6], "default_value", (1.0, 0.78, 0.28, 1.0))); (nt.links.new(r_src, mr_s.inputs[2]) if r_src else setattr(mr_s.inputs[2], "default_value", 0.20))
        if n_src is not None: nt.links.new(n_src, b_pit.inputs["Normal"])
        _wire(nt, ((rec_m, mc.inputs[0]), (mc.outputs[2], c_in), (rec_m, mr_s.inputs[0]), (mr_s.outputs[0], r_in), (tc.outputs["Object"], vor.inputs["Vector"]), (vor.outputs["Distance"], p_mr.inputs["Value"]), (p_mr.outputs["Result"], b_pit.inputs["Height"]), (rec_m, b_st.inputs["Height"]), (b_pit.outputs["Normal"], b_st.inputs["Normal"]), (b_st.outputs["Normal"], n_in)))
        if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = 0.08
        patched += 1
    bk_added, env_root = [], (env.get("env_root") if isinstance(env, dict) else None)
    for key, rnm, dim, loc, yaw in (("safe", "V4_P19_BK_VaultSafe", 0.86, (1.78, 1.28, 0.0), -148.0), ("gold_bar", "V4_P19_BK_GoldIngot", 0.25, (1.72, 1.24, 0.86), 24.0)):
        try:
            ob = cc0_assets.load_blendkit_model(_load_manifest_id(key), root_name=rnm, collection=col, target_max_dim_m=dim, ground_z0=True)
            [c.animation_data_clear() for c in [ob, *ob.children_recursive]]; ob.location, ob.rotation_euler, ob.parent = Vector(loc), Euler((0.0, 0.0, math.radians(yaw)), "XYZ"), env_root; bk_added.append(ob.name)
        except Exception: pass
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    return {"gold_mats_stamped": patched, "bk_props": bk_added}

def _build_gold_curl_meshes(mats: dict[str, Any]) -> list[bpy.types.Mesh]:
    m_au, m_cu, out = mats.get("gold_sheared") or bpy.data.materials.get("P19_Gold_24k_Sheared"), mats.get("copper_slug") or bpy.data.materials.get("P19_Copper_Slug"), []
    for k, (ln, wd, crl, th, mt) in enumerate(((0.019, 0.0052, 2.7, 0.0012, m_au), (0.015, 0.0044, 3.1, 0.0010, m_au), (0.011, 0.0038, 1.9, 0.0011, m_cu))):
        bm, rows = bmesh.new(), []
        for s in range(9):
            u = s / 8.0; th_a, rc = crl * u, ln / max(0.5, crl); px, py, hw, tw = rc * (1.0 - math.cos(th_a)), -rc * math.sin(th_a), 0.5 * wd * (0.40 + 0.60 * math.sin(math.pi * max(0.0, u))), 0.45 * math.sin(3.2 * u + k)
            rows.append((bm.verts.new((px, py - hw * math.sin(tw), -hw * math.cos(tw))), bm.verts.new((px, py + hw * math.sin(tw), hw * math.cos(tw)))))
        [setattr(bm.faces.new((rows[s][0], rows[s + 1][0], rows[s + 1][1], rows[s][1])), "smooth", True) for s in range(8)]
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=th); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new(f"Mesh_V4_P19_GoldCurl_{k}"); me.materials.append(mt); bm.to_mesh(me); bm.free(); out.append(me)
    return out

def _build_merged_dropped_bar(bar: dict[str, Any], col: Any) -> bpy.types.Object:
    bm, mats, m_idx = bmesh.new(), [], {}
    for key, sk_nm in (("chest_bar", "Crater"), ("chest_petals", "Peel"), ("chest_slug", None)):
        if (src := bar.get(key)) is None or src.type != "MESH": continue
        tmp = bmesh.new(); tmp.from_mesh(src.data)
        if sk_nm and src.data.shape_keys and sk_nm in src.data.shape_keys.key_blocks:
            kd = src.data.shape_keys.key_blocks[sk_nm].data; tmp.verts.ensure_lookup_table(); [setattr(v, "co", kd[vi].co.copy()) for vi, v in enumerate(tmp.verts)]
        smap = [m_idx.setdefault(m.name, (mats.append(m) or len(mats) - 1)) for m in list(src.data.materials) if m is not None]
        [setattr(f, "material_index", smap[min(f.material_index, len(smap) - 1)] if smap else 0) for f in tmp.faces]
        me_t = bpy.data.meshes.new("_v4_drop_tmp"); tmp.to_mesh(me_t); tmp.free(); bm.from_mesh(me_t); bpy.data.meshes.remove(me_t)
    me = bpy.data.meshes.new("Mesh_V4_P19_DroppedGoldBar"); [me.materials.append(m) for m in mats]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("V4_P19_DroppedGoldBar", me); col.objects.link(ob); return ob

def _conform_chest_harness_to_shirt(scene: Any, bar: dict[str, Any], hero: dict[str, Any], b6_0: int, f_snap: int, tf: int) -> None:
    """Conform P19_ChestArmor_Straps tightly (+4mm) onto deformed shirt at f1135 & f1274; hide entire harness at f1284."""
    c_root, c_straps, shirt = bar.get("chest_root"), bar.get("chest_straps"), (hero.get("parts") or {}).get("shirt")
    if c_root is None or c_straps is None or shirt is None: return
    def _sample(fr: int) -> list[list[tuple[float, float, float]]]:
        scene.frame_set(fr); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        bvh, smw, inv_s, cmw, inv_c = BVHTree.FromObject(shirt, dg), shirt.matrix_world, shirt.matrix_world.inverted(), c_root.matrix_world, c_root.matrix_world.inverted()
        s_ev = shirt.evaluated_get(dg); s_me = s_ev.to_mesh(); s_pts = [smw @ v.co for v in s_me.vertices]; s_ev.to_mesh_clear()
        def _ray_in(ow: Vector, dw: Vector, off: float) -> Vector | None:
            hit = bvh.ray_cast(inv_s @ (ow + dw * 0.42), (inv_s.to_3x3() @ (-dw)).normalized(), 0.55)[0]
            return (smw @ hit) + dw * off if hit is not None else None
        def _ray_out(ow: Vector, dw: Vector, off: float) -> Vector | None:
            ds, o = (inv_s.to_3x3() @ dw).normalized(), ow + dw * 0.03
            for _ in range(3):
                if (hit := bvh.ray_cast(inv_s @ o, ds, 0.24)[0]) is None: return None
                pw = smw @ hit
                if (pw - ow).length >= 0.075: return pw + dw * off
                o = pw + dw * 0.005
            return None
        out_l: list[list[tuple[float, float, float]]] = []
        for sx in (1.0, -1.0):
            cap = [p for p in s_pts if 0.085 <= sx * p.x <= 0.135 and p.z > cmw.translation.z + 0.04]; zt = max((p.z for p in cap), default=cmw.translation.z + 0.24)
            ysh = 0.5 * (min((p.y for p in cap if p.z > zt - 0.04), default=cmw.translation.y + 0.14) + max((p.y for p in cap if p.z > zt - 0.04), default=cmw.translation.y + 0.20)); pts = [(sx * 0.046, 0.020, 0.116)]
            for k in range(1, 13): u = k / 12.0; ang, xw = math.radians(-68.0 + 178.0 * u), sx * (0.048 + 0.058 * min(1.0, u * 2.6)); pw = _ray_in(Vector((xw, ysh, zt - 0.085)), Vector((0.0, math.sin(ang), math.cos(ang))).normalized(), 0.0038); pts.append(tuple(inv_c @ pw) if pw is not None else pts[-1])
            out_l.append(pts)
        for zl in (0.018, -0.088):
            zw = (cmw @ Vector((0.0, 0.022, zl))).z; sl = [p for p in s_pts if abs(p.z - zw) < 0.032 and abs(p.x) < 0.175]
            ytc = 0.5 * (min((p.y for p in sl), default=cmw.translation.y + 0.12) + max((p.y for p in sl), default=cmw.translation.y + 0.24)); bp = [(0.047, 0.018, zl)]
            for k in range(1, 19): phi = math.radians(-64.0 + 308.0 * (k / 18.0)); pw = _ray_out(Vector((0.0, ytc, zw)), Vector((math.cos(phi), math.sin(phi), 0.0)), 0.0040); bp.append(tuple(inv_c @ pw) if pw is not None else bp[-1])
            bp.append((-0.047, 0.018, zl)); out_l.append(bp)
        return out_l
    p0, p1, bm, smap = _sample(b6_0), _sample(1274), bmesh.new(), []
    [GBAR._add_chamfer_box(bm, *a) for a in ((0.0, 0.0285, -0.002, 0.0435, 0.0028, 0.126, 0.0012, 0), (0.0, 0.002, -0.1275, 0.0445, 0.0295, 0.0040, 0.0015, 0), (0.0, -0.0266, -0.1225, 0.034, 0.0016, 0.0030, 0.0008, 0))]
    for sx in (-1.0, 1.0):
        [GBAR._add_chamfer_box(bm, *a) for a in ((sx * 0.0432, 0.004, -0.002, 0.0026, 0.0270, 0.125, 0.0010, 0), (sx * 0.0355, -0.0246, 0.1205, 0.0075, 0.0026, 0.0040, 0.0010, 1), (sx * 0.0365, -0.0248, -0.1215, 0.0075, 0.0026, 0.0042, 0.0010, 1))]
        for bz, bhz, by in ((0.116, 0.0110, 0.020), (0.018, 0.0145, 0.018), (-0.088, 0.0145, 0.018)): GBAR._add_chamfer_box(bm, sx * 0.0470, by, bz, 0.0048, 0.0038, bhz, 0.0010, 1); GBAR._add_cyl(bm, (sx * 0.0496, by, bz - bhz * 0.72), "Z", bhz * 1.44, 0.0014, 8, 2)
    [GBAR._add_strap_ribbon(bm, p0[i], p1[i], hw, th, ua, smap, 0, b_idx=bi) for i, hw, th, ua, bi in ((0, 0.013, 0.0020, Vector((0.95, 0.0, -0.31)).normalized(), 2), (1, 0.013, 0.0020, Vector((0.95, 0.0, 0.31)).normalized(), 2), (2, 0.0125, 0.0018, Vector((0.0, 0.0, 1.0)), -1), (3, 0.0125, 0.0018, Vector((0.0, 0.0, 1.0)), -1))]
    bm.verts.index_update(); sdict = {v.index: co for v, co in smap}; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    if c_straps.data.shape_keys: c_straps.data.shape_keys.animation_data_clear(); [c_straps.shape_key_remove(kb) for kb in list(c_straps.data.shape_keys.key_blocks)[::-1]]
    bm.to_mesh(c_straps.data); bm.free(); c_straps.data.update(); c_straps.shape_key_add(name="Basis", from_mix=False); sk = c_straps.shape_key_add(name="V4_Sag", from_mix=False)
    for vi, co in sdict.items(): sk.data[vi].co = co
    for fr, w in ((b6_0, 0.0), (1188, 0.05), (1224, 0.74), (1266, 0.95), (1274, 1.0), (f_snap - 1, 1.0)): sk.value = w; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(c_straps.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(c_straps, [(b6_0, f_snap - 1)], total_frames=tf)
def _setup_v4_physics_and_vfx(scene: Any, col: Any, bar: dict[str, Any], hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Baked Bullet RigidBody: exact-Z colliders, 24 gold curls, shirt-conformed chest harness, 27-lb floor drop & plumes."""
    col_rb, passives, f_snap, f_hit, b6_0 = _ensure_col(scene, "P19_V4_RigidBodies"), [], int(getattr(C, "STRAP_SNAP_FRAME", 1284)), int(getattr(C, "BAR_FLOOR_HIT_FRAME", 1309)), int(C.BEATS["6A_ARMOR_STRAP_HERO"][0])
    for nm, loc, dim, fric, rest, grps in (("V4_P19_PhysFloor", (0.0, 0.0, -0.05), (5.20, 5.40, 0.10), 0.85, 0.56, (0, 1)), ("V4_P19_PhysBench", (0.0, -0.52, float(C.Z_TABLE_TOP) - 0.025), (0.70, 2.16, 0.05), 0.56, 0.52, (0,))):
        bm_c = bmesh.new(); bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Diagonal((dim[0], dim[1], dim[2], 1.0))); me_c = bpy.data.meshes.new(f"Mesh_{nm}"); bm_c.to_mesh(me_c); bm_c.free()
        co = bpy.data.objects.new(nm, me_c); co.location, co.hide_render, co.display_type = Vector(loc), True, "WIRE"; col_rb.objects.link(co); passives.append(co)
        if (rb_c := V4PHYS.ensure_passive_collider(co, friction=fric, restitution=rest, shape="BOX")) is not None: rb_c.collision_collections = tuple(i in grps for i in range(20))
    if (gbar := bar.get("gold_bar")) is not None: V4PHYS.add_soft_impact_bulge(gbar, (0.0, float(C.Y_BAR_FRONT), float(C.Z_LINE)), (0.0, 1.0, 0.0), radius=0.022, depth=0.0085, start_frame=int(C.EV["slow_impact"]), peak_frame=int(C.EV["clay_peel_peak"]), settle_frame=int(C.EV["bullet_stop"]), residual=0.72)
    curls_m, f_sl, f_stp = _build_gold_curl_meshes(bar.get("materials") or {}), int(C.EV["slow_impact"]), int(C.EV["bullet_stop"]); pick_c = lambda idx, _r: curls_m[idx % len(curls_m)]
    rb_curls = V4PHYS.spawn_rigidbody_burst_items(pick_c, (0.0, float(C.Y_BAR_FRONT) - 0.012, float(C.Z_LINE)), (0.14, -0.84, 0.52), f_sl + 6, count=14, speed=1.15, spread=0.78, mass=0.018, angular_vel=20.0, restitution=0.58, seed=191, col=col_rb, name_prefix="V4_P19_GoldCurlA") + V4PHYS.spawn_rigidbody_burst_items(pick_c, (0.0, float(C.Y_BAR_FRONT) - 0.012, float(C.Z_LINE) - 0.004), (0.28, -0.78, 0.56), f_stp, count=10, speed=1.45, spread=0.84, mass=0.016, angular_vel=24.0, restitution=0.60, seed=192, col=col_rb, name_prefix="V4_P19_GoldCurlB")
    for idx, o in enumerate(rb_curls):
        if (rb := o.rigid_body) is not None: rb.collision_collections, rb.use_deactivation, rb.deactivate_linear_velocity, rb.deactivate_angular_velocity = tuple(i == 0 for i in range(20)), True, 0.08, 0.14
        SA.keyframe_visibility(o, [(f_sl + 6 if idx < 14 else f_stp, b6_0 - 1)], total_frames=tf)
    if (c_root := bar.get("chest_root")) is not None:
        c_root.animation_data_clear(); c_root.rotation_mode = "XYZ"
        for fr, loc, rx in _CHEST_KEYS: c_root.location, c_root.rotation_euler = Vector(loc), Euler((math.radians(rx), 0.0, 0.0), "XYZ"); c_root.keyframe_insert("location", frame=fr); c_root.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(c_root, "BEZIER", handle_type="AUTO_CLAMPED")
    [SA.keyframe_visibility(bar[k], [(b6_0, f_snap - 1)], total_frames=tf) for k in ("chest_bar", "chest_petals", "chest_slug") if bar.get(k) is not None]
    _conform_chest_harness_to_shirt(scene, bar, hero, b6_0, f_snap, tf); drop_bar = _build_merged_dropped_bar(bar, col_rb)
    rb_d = V4PHYS._safe_add_rb(drop_bar, "ACTIVE", mass=12.44, shape="CONVEX_HULL", friction=0.84, restitution=0.58, margin=0.001, kin_until=f_snap, col=col_rb)
    rb_d.linear_damping, rb_d.angular_damping, rb_d.collision_collections, rb_d.use_deactivation, rb_d.deactivate_linear_velocity, rb_d.deactivate_angular_velocity = 0.05, 0.08, tuple(i == 1 for i in range(20)), True, 0.05, 0.09
    V4PHYS._apply_kinematic_launch(drop_bar, Vector(_CHEST_KEYS[-1][1]), Euler((math.radians(_CHEST_KEYS[-1][2]), 0.0, 0.0), "XYZ"), Vector((0.03, 0.42, -0.35)), Vector((-0.85, 0.90, 0.55)), f_snap, float(C.FPS)); SA.keyframe_visibility(drop_bar, [(f_snap, tf)], total_frames=tf)
    plumes = [V4PHYS.spawn_volumetric_smoke_plume(*a, col=col) for a in (("V4_P19_MuzzleHaze", (0.0, float(C.Y_MUZZLE) + 0.04, float(C.Z_LINE)), (0.0, 1.0, 0.25), 3, 14, 46, 0.18, (0.78, 0.76, 0.72), 1.6), ("V4_P19_LiveImpactHaze", (0.0, float(C.Y_BAR_FRONT) - 0.01, float(C.Z_LINE)), (0.0, -1.0, 0.35), int(C.EV["live_impact"]), int(C.EV["live_impact"]) + 16, 356, 0.16, (0.90, 0.80, 0.56), 1.5), ("V4_P19_SlowCraterHaze", (0.0, float(C.Y_BAR_FRONT) - 0.01, float(C.Z_LINE)), (0.0, -1.0, 0.30), f_sl + 2, f_sl + 42, 768, 0.14, (0.94, 0.82, 0.52), 1.2), ("V4_P19_FloorSlamDust", (0.0, 0.88, 0.04), (0.0, -0.20, 1.0), f_hit, f_hit + 16, f_hit + 74, 0.30, (0.74, 0.77, 0.82), 1.8))]
    with _fast_bake_scope(): V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    return {"passives": len(passives), "gold_curls": len(rb_curls), "dropped_bar": drop_bar.name, "plumes": len(plumes)}
def _rechoreograph_beat6_hero_panic(scene: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Beat 6A proud -> 6B 27-lb sag + SNAP panic hop -> 6C grounded exasperated arms-down settle + flush Z=0 boots."""
    rig, body, boots, b6_0 = hero["rig"], hero["body"], (hero.get("parts") or {}).get("boots"), int(C.BEATS["6A_ARMOR_STRAP_HERO"][0])
    bx, by, z_g = float(C.HERO_BASE_POS[0]), float(C.HERO_BASE_POS[1]), float((hero.get("pose_info") or {}).get("z_ground", 0.0156)); _clear_keys_from(rig, b6_0)
    if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, b6_0)
    if (shirt := (hero.get("parts") or {}).get("shirt")) is not None and shirt.data.shape_keys and (sk_h := shirt.data.shape_keys.key_blocks.get("SlumpHemLift")): shirt.data.shape_keys.animation_data_clear(); sk_h.value = 0.0
    f_pr, f_st = {"FACS_Smirk_Cheeky": 0.42, "FACS_BrowUp_Outer": 0.24, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16}, {"FACS_BrowFurrow": 0.84, "FACS_LipPress": 0.58, "FACS_LipCornerDown": 0.48, "FACS_NeckTension": 0.86, "FACS_NostrilFlare": 0.48, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18}
    f_pn, f_sr, f_ex = {"FACS_EyeWide_L": 0.88, "FACS_EyeWide_R": 0.88, "FACS_BrowUp_Inner": 0.84, "FACS_BrowUp_Outer": 0.72, "FACS_JawOpen_Gasp": 0.66, "FACS_NostrilFlare": 0.46, "FACS_NeckTension": 0.65}, {"FACS_EyeWide_L": 0.76, "FACS_EyeWide_R": 0.76, "FACS_BrowUp_Inner": 0.78, "FACS_BrowUp_Outer": 0.48, "FACS_LipCornerDown": 0.58, "FACS_LipPress": 0.22}, {"FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_BrowUp_Inner": 0.62, "FACS_BrowFurrow": 0.24, "FACS_LipCornerDown": 0.72, "FACS_LipPress": 0.36}
    _lg = lambda kx, sp=2.5: ((-kx, 0.0, sp, kx * 1.96, -kx * 0.96), (-kx, 0.0, -sp, kx * 1.96, -kx * 0.96))
    _ca = lambda b_y, b_z, sg: {"arm_l": ((0.098, b_y + 0.025, b_z - 0.145), (0.42, by - 0.20 - 0.05 * sg, b_z - 0.28), (-4.0 - 4.0 * sg, -2.0, -2.0), ((-0.06, -0.96, 0.27), (-0.91, 0.12, 0.39))), "arm_r": ((-0.098, b_y + 0.025, b_z - 0.145), (-0.42, by - 0.20 - 0.05 * sg, b_z - 0.28), (-4.0 - 4.0 * sg, 2.0, 2.0), ((0.06, -0.96, 0.27), (0.91, 0.12, 0.39))), "palm_tgt_l": (0.075, b_y - 0.012, b_z - 0.126), "palm_tgt_r": (-0.075, b_y - 0.012, b_z - 0.126), "hand_l": "bar_cradle", "hand_r": "bar_cradle"}
    _pa = lambda ry, rz, lf: {"arm_l": ((0.33 + 0.06 * lf, ry - 0.20, rz + 1.24 + 0.16 * lf), (0.44, ry + 0.08, rz + 1.04), (6.0 + 6.0 * lf, -10.0, -6.0), ((0.22, -0.82, 0.52), (-0.42, -0.56, -0.71))), "arm_r": ((-0.33 - 0.06 * lf, ry - 0.20, rz + 1.24 + 0.16 * lf), (-0.44, ry + 0.08, rz + 1.04), (6.0 + 6.0 * lf, 10.0, 6.0), ((-0.22, -0.82, 0.52), (0.42, -0.56, -0.71))), "hand_l": "relaxed", "hand_r": "relaxed"}
    _dn = lambda ry, rz, w: {"arm_l": ((0.32 - 0.025 * w, ry - 0.14 + 0.10 * w, rz + 1.12 - 0.285 * w), (0.40 - 0.05 * w, ry + 0.12, rz + 1.12), (-1.5 - 4.5 * w, -4.0 + 1.5 * w, -2.5 + 1.0 * w), ((-0.08, -0.22, -0.97), (-0.96, 0.18, 0.06))), "arm_r": ((-(0.32 - 0.025 * w), ry - 0.14 + 0.10 * w, rz + 1.12 - 0.285 * w), (-(0.40 - 0.05 * w), ry + 0.12, rz + 1.12), (-1.5 - 4.5 * w, 4.0 - 1.5 * w, 2.5 - 1.0 * w), ((0.08, -0.22, -0.97), (0.96, 0.18, 0.06))), "hand_l": "relaxed", "hand_r": "relaxed"}
    beats6 = [
        (1135, f_pr, dict(rig_loc=(bx, by, z_g), leg_l=_lg(8.0)[0], leg_r=_lg(8.0)[1], spine=(-2.0, 0.0, 3.0), neck=(0.0, 0.0, 4.0), head=(-1.5, -0.8, 8.5), eye_p=0.5, eye_yaw=6.0, **_ca(0.858, 1.245, 0.0))),
        (1188, f_pr, dict(rig_loc=(bx, by, z_g), leg_l=_lg(9.0)[0], leg_r=_lg(9.0)[1], spine=(1.0, 0.0, 3.5), neck=(0.5, 0.0, 4.5), head=(0.5, -0.6, 9.0), eye_p=1.2, eye_yaw=6.2, **_ca(0.854, 1.240, 0.1))),
        (1224, f_st, dict(rig_loc=(bx, by - 0.02, z_g - 0.055), leg_l=_lg(20.0)[0], leg_r=_lg(20.0)[1], spine=(10.5, 0.0, 4.0), neck=(2.0, 0.0, 5.0), head=(5.2, -1.2, 10.0), jaw=2.8, eye_p=4.0, eye_yaw=5.0, **_ca(0.802, 1.174, 0.7))),
        (1266, f_st, dict(rig_loc=(bx, by - 0.03, z_g - 0.085), leg_l=_lg(25.0)[0], leg_r=_lg(25.0)[1], spine=(13.5, 0.0, 4.0), neck=(2.5, 0.0, 5.2), head=(6.0, -1.0, 10.5), jaw=3.2, eye_p=4.5, eye_yaw=4.0, **_ca(0.774, 1.124, 0.9))),
        (1283, f_st, dict(rig_loc=(bx, by - 0.035, z_g - 0.095), leg_l=_lg(26.0)[0], leg_r=_lg(26.0)[1], spine=(14.5, 0.0, 4.0), neck=(2.5, 0.0, 5.0), head=(6.5, -0.8, 10.0), jaw=3.8, eye_p=5.5, eye_yaw=3.5, **_ca(0.768, 1.106, 1.0))),
        (1290, f_pn, dict(rig_loc=(bx, by + 0.01, z_g - 0.03), leg_l=_lg(14.0, 3.5)[0], leg_r=_lg(14.0, 3.5)[1], spine=(-4.5, 0.0, 2.0), neck=(4.0, 0.0, 2.0), head=(12.0, -1.5, 5.0), jaw=10.5, eye_p=9.5, eye_yaw=1.0, lid=(-3.2, 0.0), **_pa(by + 0.01, z_g - 0.03, 0.75))),
        (1306, f_pn, dict(rig_loc=(bx, by + 0.10, z_g + 0.055), leg_l=_lg(22.0, 5.0)[0], leg_r=_lg(22.0, 5.0)[1], spine=(-6.5, 0.0, 1.5), neck=(5.5, 0.0, 1.5), head=(17.5, -2.0, 3.5), jaw=11.5, eye_p=11.5, eye_yaw=0.0, lid=(-3.5, 0.0), **_pa(by + 0.10, z_g + 0.055, 1.0))),
        (1316, f_pn, dict(rig_loc=(bx, by + 0.21, z_g + 0.088), leg_l=_lg(28.0, 6.0)[0], leg_r=_lg(28.0, 6.0)[1], spine=(-4.0, 0.0, 1.5), neck=(6.5, 0.0, 1.5), head=(21.0, -1.5, 3.0), jaw=11.0, eye_p=12.5, eye_yaw=-0.5, lid=(-3.5, 0.0), **_pa(by + 0.21, z_g + 0.088, 1.0))),
        (1328, f_pn, dict(rig_loc=(bx, by + 0.25, z_g - 0.055), leg_l=_lg(22.0, 5.0)[0], leg_r=_lg(22.0, 5.0)[1], spine=(6.0, 0.0, 2.0), neck=(5.5, 0.0, 2.0), head=(20.0, -1.0, 4.0), jaw=8.2, eye_p=12.0, eye_yaw=-1.0, lid=(-2.8, 0.0), **_pa(by + 0.25, z_g - 0.055, 0.55))),
        (1350, f_sr, dict(rig_loc=(bx, by + 0.25, z_g - 0.035), leg_l=_lg(16.0, 4.5)[0], leg_r=_lg(16.0, 4.5)[1], spine=(7.5, 0.0, 2.5), neck=(5.0, 0.0, 2.5), head=(18.5, -0.8, 4.5), jaw=3.8, eye_p=11.5, eye_yaw=-1.5, lid=(-2.4, 0.0), **_pa(by + 0.25, z_g - 0.035, 0.35))),
        (1370, f_sr, dict(rig_loc=(bx, by + 0.25, z_g - 0.024), leg_l=_lg(12.5, 4.0)[0], leg_r=_lg(12.5, 4.0)[1], spine=(6.5, -0.5, 2.8), neck=(3.5, 0.0, 3.0), head=(12.0, -1.2, 7.5), jaw=1.8, eye_p=6.5, eye_yaw=-3.0, lid=(-1.6, 0.0), **_dn(by + 0.25, z_g - 0.024, 0.28))),
        (1392, f_ex, dict(rig_loc=(bx, by + 0.25, z_g - 0.014), leg_l=_lg(9.0, 3.5)[0], leg_r=_lg(9.0, 3.5)[1], spine=(5.2, -1.0, 3.0), neck=(1.8, 0.0, 3.6), head=(4.5, -1.8, 10.5), jaw=0.4, eye_p=2.0, eye_yaw=-4.5, lid=(-0.9, 0.0), **_dn(by + 0.25, z_g - 0.014, 0.78))),
        (1410, f_ex, dict(rig_loc=(bx, by + 0.25, z_g - 0.008), leg_l=_lg(6.5, 3.5)[0], leg_r=_lg(6.5, 3.5)[1], spine=(4.2, -1.2, 2.8), neck=(1.0, 0.0, 3.8), head=(1.8, -2.0, 12.0), jaw=0.0, eye_p=0.5, eye_yaw=-5.2, lid=(-0.7, 0.0), **_dn(by + 0.25, z_g - 0.008, 1.0))),
        (tf, f_ex, dict(rig_loc=(bx, by + 0.25, z_g - 0.008), leg_l=_lg(6.5, 3.5)[0], leg_r=_lg(6.5, 3.5)[1], spine=(4.6, -1.0, 2.8), neck=(1.2, 0.0, 3.8), head=(2.2, -1.8, 11.8), jaw=0.0, eye_p=0.8, eye_yaw=-5.0, lid=(-0.6, 0.0), **_dn(by + 0.25, z_g - 0.008, 1.0))),
    ]
    arig, pq = ACT._AnalyticalRig(rig), {}; [ACT._key_beat(arig, body, fr, pq, facs, {**kw, "rig_yaw_deg": 0.0}) for fr, facs, kw in beats6]
    if boots is not None and boots.type == "MESH":
        for fr in (1135, 1188, 1224, 1266, 1283, 1328, 1350, 1370, 1392, 1410, tf):
            scene.frame_set(fr); bpy.context.view_layer.update(); b_ev = boots.evaluated_get(bpy.context.evaluated_depsgraph_get()); bm_w = boots.matrix_world; b_me = b_ev.to_mesh(); dz = min(((bm_w @ v.co).z for v in b_me.vertices), default=0.0); b_ev.to_mesh_clear()
            if abs(dz) > 0.0004: rig.location.z -= dz; rig.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); _set_cut_const(rig, (624,))
    if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    return {"beat6_panic_keys": len(beats6), "beat6_frames": [b[0] for b in beats6]}
def _upgrade_boots_steel_xray_and_shimmer(boots: Any, bar: dict[str, Any], xray: dict[str, Any]) -> None:
    """Dark matte leather boots, brushed left steel bar + scuff, dark CNC X-ray clamp & crisp f0405 optical shimmer shells."""
    if boots is not None and getattr(boots, "data", None) and boots.data.materials:
        mat = boots.data.materials[0]; mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bs, tc, sep, s_mr, vor, n1, g_mx, r_mr, c_up, c_mx, ao, ao_mr, c_ao, r_mx, bmp = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
        tc.object, vor.inputs["Scale"].default_value, n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = boots, 260.0, 95.0, 6.0, 0.62
        _set_mr(s_mr, 0.026, 0.036, 0.0, 1.0, "SMOOTHSTEP"); _set_mr(r_mr, 0.22, 0.78, 0.42, 0.50); _set_mr(ao_mr, 0.0, 1.0, 0.34, 1.0)
        g_mx.data_type, g_mx.inputs[0].default_value, c_up.data_type, c_up.inputs[6].default_value, c_up.inputs[7].default_value, c_mx.data_type, c_mx.inputs[6].default_value = "FLOAT", 0.45, "RGBA", (0.012, 0.010, 0.009, 1.0), (0.016, 0.014, 0.013, 1.0), "RGBA", (0.005, 0.005, 0.006, 1.0)
        ao.samples, ao.inputs["Distance"].default_value, c_ao.data_type, c_ao.blend_type, c_ao.clamp_factor, c_ao.inputs[0].default_value, r_mx.data_type, r_mx.inputs[2].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 8, 0.09, "RGBA", "MULTIPLY", True, 1.0, "FLOAT", 0.74, 0.28, 0.00055
        _wire(nt, ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Z"], s_mr.inputs["Value"]), (tc.outputs["Object"], vor.inputs["Vector"]), (tc.outputs["Object"], n1.inputs["Vector"]), (vor.outputs["Distance"], g_mx.inputs[2]), (n1.outputs["Fac"], g_mx.inputs[3]), (g_mx.outputs[0], c_up.inputs[0]), (s_mr.outputs["Result"], c_mx.inputs[0]), (c_up.outputs[2], c_mx.inputs[7]), (ao.outputs["AO"], ao_mr.inputs["Value"]), (c_mx.outputs[2], c_ao.inputs[6]), (ao_mr.outputs["Result"], c_ao.inputs[7]), (c_ao.outputs[2], bs.inputs["Base Color"]), (g_mx.outputs[0], r_mr.inputs["Value"]), (s_mr.outputs["Result"], r_mx.inputs[0]), (r_mr.outputs["Result"], r_mx.inputs[3]), (r_mx.outputs[0], bs.inputs["Roughness"]), (g_mx.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])))
        [setattr(bs.inputs[k], "default_value", v) for k, v in (("Metallic", 0.0), ("Specular IOR Level", 0.34), ("Coat Weight", 0.0), ("Sheen Weight", 0.04)) if k in bs.inputs]
    def _brushed(mat: Any, ref: Any, c0: tuple[float, ...], c1: tuple[float, ...], met: float, r0: float, r1: float, aniso: float, msc: tuple[float, float, float], b_str: float, scuff: bool = False) -> None:
        if mat is None: return
        mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bs, tc, mp, n1, n2, mx_f, mc, ao, aomr, mao, mr_r, bmp = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeBump"))
        if ref is not None: tc.object = ref
        mp.inputs["Scale"].default_value, n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value, n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = msc, 68.0, 8.0, 0.64, 185.0, 5.0
        mx_f.data_type, mx_f.inputs[0].default_value, mc.data_type, mc.inputs[6].default_value, mc.inputs[7].default_value, ao.samples, ao.inputs["Distance"].default_value, mao.data_type, mao.blend_type, mao.clamp_factor, mao.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "FLOAT", 0.32, "RGBA", c0, c1, 8, 0.06, "RGBA", "MULTIPLY", True, 1.0, b_str, 0.00025
        _set_mr(aomr, 0.0, 1.0, 0.42, 1.0); _set_mr(mr_r, 0.22, 0.78, r0, r1)
        _wire(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], n1.inputs["Vector"]), (tc.outputs["Object"], n2.inputs["Vector"]), (n1.outputs["Fac"], mx_f.inputs[2]), (n2.outputs["Fac"], mx_f.inputs[3]), (mx_f.outputs[0], mc.inputs[0]), (ao.outputs["AO"], aomr.inputs["Value"]), (mc.outputs[2], mao.inputs[6]), (aomr.outputs["Result"], mao.inputs[7]), (mx_f.outputs[0], mr_r.inputs["Value"]), (mx_f.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])))
        col_s, rgh_s = mao.outputs[2], mr_r.outputs["Result"]
        if scuff:
            sep, msy, sx, sz, mx, mz, cb, ln, mrs, msc_n, msr_n, msh, bsc = (n(k) for k in ("ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMath", "ShaderNodeBump"))
            sx.operation = sz.operation = "SUBTRACT"; mx.operation = mz.operation = "MULTIPLY"; sx.inputs[1].default_value, sz.inputs[1].default_value, mx.inputs[1].default_value, mz.inputs[1].default_value, ln.operation, msh.operation, msh.use_clamp = 0.004, 0.005, 1.0, 0.42, "LENGTH", "MULTIPLY", True
            _set_mr(msy, -0.022, -0.0255, 0.0, 1.0); _set_mr(mrs, 0.002, 0.011, 1.0, 0.0); msc_n.data_type, msc_n.inputs[7].default_value, msr_n.data_type, msr_n.inputs[3].default_value, bsc.inputs["Strength"].default_value, bsc.inputs["Distance"].default_value, bsc.invert = "RGBA", (0.50, 0.44, 0.36, 1.0), "FLOAT", 0.13, 0.22, 0.00030, True
            _wire(nt, ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Y"], msy.inputs["Value"]), (sep.outputs["X"], sx.inputs[0]), (sep.outputs["Z"], sz.inputs[0]), (sx.outputs["Value"], mx.inputs[0]), (sz.outputs["Value"], mz.inputs[0]), (mx.outputs["Value"], cb.inputs["X"]), (mz.outputs["Value"], cb.inputs["Z"]), (cb.outputs["Vector"], ln.inputs[0]), (ln.outputs["Value"], mrs.inputs["Value"]), (msy.outputs["Result"], msh.inputs[0]), (mrs.outputs["Result"], msh.inputs[1]), (msh.outputs["Value"], msc_n.inputs[0]), (col_s, msc_n.inputs[6]), (msh.outputs["Value"], msr_n.inputs[0]), (rgh_s, msr_n.inputs[2]), (msh.outputs["Value"], bsc.inputs["Height"]), (bmp.outputs["Normal"], bsc.inputs["Normal"]), (bsc.outputs["Normal"], bs.inputs["Normal"])))
            col_s, rgh_s = msc_n.outputs[2], msr_n.outputs[0]
        _wire(nt, ((col_s, bs.inputs["Base Color"]), (rgh_s, bs.inputs["Roughness"]))); [setattr(bs.inputs[k], "default_value", v) for k, v in (("Metallic", met), ("Anisotropic", aniso), ("Anisotropic Rotation", 0.25), ("Specular IOR Level", 0.56)) if k in bs.inputs]
    _brushed(bpy.data.materials.get("P19_MildSteel_Ref"), bar.get("steel_ref"), (0.14, 0.16, 0.19, 1.0), (0.28, 0.31, 0.35, 1.0), 0.92, 0.22, 0.34, 0.55, (42.0, 6.0, 4.0), 0.14, True)
    _brushed(bpy.data.materials.get("Mat_P19_XRay_MountGunmetal"), (xray or {}).get("mount_arm"), (0.018, 0.021, 0.026, 1.0), (0.036, 0.042, 0.050, 1.0), 0.94, 0.22, 0.32, 0.58, (18.0, 5.0, 26.0), 0.10, False)
    if (cm := bpy.data.materials.get("P19_Cradle_Gunmetal")) is not None and cm.use_nodes and (cbs := next((nd for nd in cm.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)):
        [setattr(cbs.inputs["Base Color"], "default_value", (0.022, 0.026, 0.032, 1.0)) or cbs.inputs["Base Color"].keyframe_insert("default_value", frame=fr) for fr in (793, 1134)]; SA.set_fcurve_interp(cm.node_tree, interp="CONSTANT")
    if (lv := bpy.data.objects.get("L_P19_XRayViseRim")) is not None and lv.data:
        lv.data.size, lv.data.color = 0.075, (0.86, 0.91, 1.0); _scale_light(lv, 0.25, 793)
        if hasattr(lv.data, "diffuse_factor"): lv.data.diffuse_factor = 0.25
    if (m_rw := bpy.data.materials.get("Mat_P19_RewindCyanRing")) is not None and m_rw.use_nodes:
        for nd in m_rw.node_tree.nodes:
            if nd.type == "BSDF_GLASS": nd.inputs["IOR"].default_value, nd.inputs["Roughness"].default_value = 1.08, 0.022
            elif nd.type == "EMISSION": nd.inputs["Color"].default_value, nd.inputs["Strength"].default_value = (0.94, 0.98, 1.0, 1.0), 1.95
            elif nd.type == "MATH" and nd.operation == "POWER" and abs(float(nd.inputs[1].default_value) - 2.6) < 0.2: nd.inputs[1].default_value = 1.9
            elif nd.type == "MATH" and nd.operation == "MULTIPLY":
                if abs(float(nd.inputs[1].default_value) - 0.16) < 0.02: nd.inputs[1].default_value = 0.48
                elif abs(float(nd.inputs[1].default_value) - 0.085) < 0.015: nd.inputs[1].default_value = 0.26
    for i in range(5):
        if (ro := bpy.data.objects.get(f"VFX_P19_RewindRing_{i:02d}")) is not None and ro.type == "MESH" and not ro.get("_v43_thick"):
            bm = bmesh.new(); bm.from_mesh(ro.data); bm.normal_update(); [setattr(v, "co", v.co + v.normal * 0.0024) for v in bm.verts]; bm.normal_update(); bm.to_mesh(ro.data); bm.free(); ro.data.update(); ro["_v43_thick"] = True
def _reaim_beat6_catchlight(scene: Any, hero: dict[str, Any], env: dict[str, Any], C: Any, frames: list[int]) -> None:
    """Re-aim L_P19_EyeCatchlight onto evaluated Beat 6 eyes (10:30 iris-quadrant pinpoint, zero eyelid clip)."""
    rig, l_eye = hero["rig"], env.get("eye_catchlight") or bpy.data.objects.get("L_P19_EyeCatchlight")
    if rig is None or l_eye is None or not l_eye.data: return
    ll_col = env.get("eye_ll_col") or bpy.data.collections.get("LL_P19_EyesOnly") or bpy.data.collections.new("LL_P19_EyesOnly")
    [ll_col.objects.link(ob) for ob in [hero.get("eyes")] + list((hero.get("parts") or {}).get("tear_meniscus") or ()) if ob is not None and ll_col not in ob.users_collection]
    ld = l_eye.data; ld.energy, ld.color, ld.shape, ld.size = 115.0, (0.99, 0.99, 1.0), "SQUARE", 0.032; l_eye.visible_camera, l_eye.visible_glossy, l_eye.visible_diffuse = False, True, False
    [setattr(ld, a, v) for a, v in (("spread", math.radians(48.0)), ("diffuse_factor", 0.0), ("specular_factor", 1.0)) if hasattr(ld, a)]
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    l_eye.animation_data_clear(); ld.animation_data_clear(); l_eye.rotation_mode = "XYZ"; up_w = Vector((0.0, 0.0, 1.0))
    for fr in sorted(set(frames + [1150, 1274, 1350, 1410])):
        scene.frame_set(fr); bpy.context.view_layer.update(); el, er = rig.matrix_world @ rig.pose.bones["eye.L"].head, rig.matrix_world @ rig.pose.bones["eye.R"].head; em = 0.5 * (el + er)
        ef = (((rig.matrix_world @ rig.pose.bones["eye.L"].tail) - el).normalized() + ((rig.matrix_world @ rig.pose.bones["eye.R"].tail) - er).normalized()).normalized()
        vc = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized(); cf = -vc; cr = cf.cross(up_w); cr = cr.normalized() if cr.length > 1e-5 else Vector((1.0, 0.0, 0.0)); cu = cr.cross(cf).normalized()
        n10 = (ef + 0.21 * cu - 0.16 * cr).normalized(); ldir = (2.0 * n10.dot(vc) * n10 - vc).normalized()
        if ldir.dot(ef) < 0.25: ldir = (ef + 0.24 * cu - 0.18 * cr).normalized()
        l_eye.location, l_eye.rotation_euler = em + ldir * 0.78, (-ldir).to_track_quat("-Z", "Y").to_euler("XYZ"); l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
    SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED")
def _upgrade_hero_wardrobe_and_cinema(scene: Any, col: Any, hero: dict[str, Any], gun: dict[str, Any], bar: dict[str, Any], xray: dict[str, Any], env: dict[str, Any], C: Any, samples: int, tf: int, b6_frames: list[int]) -> dict[str, Any]:
    """V4 skin/eyes, cinema polish, post-V3 dark charcoal wardrobe+pockets+leather boots, -35% Beat 6 face key & HUANG hair."""
    b6_0, rig = int(C.BEATS["6A_ARMOR_STRAP_HERO"][0]), hero["rig"]; hero_flat = {**hero, **(hero.get("parts") or {}), "objects": list({rig, *(rig.children_recursive if rig else ())})}
    skin_st = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_flat, drenched=False)
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, (0.0, 1.12, 1.54), key_side=1, warm_temp=(1.0, 0.82, 0.62), rim_rgb=(0.42, 0.78, 1.0), char_objs=hero_flat, frame_start=b6_0, frame_end=tf)
    _hide_perm(bpy.data.objects.get(remb.get("catchlight", "V4_EyeCatchlight"))); [_scale_light(bpy.data.objects.get(lnm), 0.65, b6_0) for lnm in ("L_P19_HeroSoftKey", "V4_Rembrandt_Key", "L_P19_VaultSoftFill")]
    micro = V4CHAR.add_v4_living_micro_motion(rig, b6_0, tf, breath_amp=0.58, intensity=0.66, seed=19); _set_cut_const(rig, (624,)); _reaim_beat6_catchlight(scene, hero, env, C, b6_frames)
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="gold_vault", samples=max(1, int(samples)), hero_pos=(0.0, 0.72, 1.18), rim_offset=(0.72, 1.18, 1.18), acc_offset=(-1.32, 0.44, 0.48), rim_scale=0.70, acc_scale=0.65)
    for lk in ("rim", "accent"):
        if (lo := (cin.get("v3") or {}).get(lk)) is not None and lo.data:
            lo.visible_camera = False; e0 = float(lo.data.energy)
            [setattr(lo.data, "energy", e0 * sc) or lo.data.keyframe_insert("energy", frame=fr) for fr, sc in ((1, 1.0), (792, 1.0), (793, 0.35), (1134, 0.35), (1135, 1.0))]; SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))
    ward_st = V4CHAR.apply_v4_wardrobe_variety(scene, hero_flat, style="vault_tactical_vest")
    if (pkts := hero_flat.get("pockets")) is not None: SA.keyframe_visibility(pkts, [(451, 624), (b6_0, tf)], total_frames=tf)
    _upgrade_boots_steel_xray_and_shimmer(hero_flat.get("boots"), bar, xray)
    ll_s = bpy.data.collections.get("LL_P19_V4_ClimaxSlug") or bpy.data.collections.new("LL_P19_V4_ClimaxSlug"); [ll_s.objects.link(ob) for ob in (gun.get("bullet"), bar.get("petals")) if ob is not None and ob.name not in ll_s.objects]
    ld_s = bpy.data.lights.new("L_P19_V4_ClimaxSlugRim", "AREA"); ld_s.shape, ld_s.size, ld_s.energy, ld_s.color = "DISK", 0.045, 2.4, (1.0, 0.80, 0.42)
    lo_s = bpy.data.objects.new("L_P19_V4_ClimaxSlugRim", ld_s); lo_s.location = Vector((0.15, float(C.Y_BULLET_STOP) - 0.04, float(C.Z_LINE) + 0.06))
    lo_s.rotation_euler, lo_s.visible_camera, lo_s.visible_transmission = (Vector((0.0, float(C.Y_BULLET_STOP), float(C.Z_LINE))) - lo_s.location).to_track_quat("-Z", "Y").to_euler("XYZ"), False, False; col.objects.link(lo_s)
    if hasattr(lo_s, "light_linking"): lo_s.light_linking.receiver_collection = ll_s
    SA.keyframe_visibility(lo_s, [(int(C.BEATS["5_DEAD_STOP_XRAY"][0]), int(C.BEATS["5_DEAD_STOP_XRAY"][1]))], total_frames=tf)
    motes, shaft = V4CIN.add_atmospheric_dust_motes(scene, (0.0, 0.25, 1.28), (2.2, 2.8, 1.4), count=90, seed=19, color=(1.0, 0.92, 0.74), emission=0.72, col=col), V4CIN.add_bounded_light_shaft_volume(scene, "V4_P19_VaultSpotShaft", (0.22, 0.30, 1.72), (1.50, 1.85, 1.80), (0.0, math.radians(-14.0), 0.0), density=0.0052, color=(1.0, 0.86, 0.58), anisotropy=0.68, col=col)
    [SA.keyframe_visibility(ob, [(1, 792), (b6_0, tf)], total_frames=tf) for ob in list(motes.get("layers") or ()) + [shaft]]; hair_st = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_flat, wet=False)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces, scene.cycles.volume_bounces = max(28, int(getattr(scene.cycles, "transparent_max_bounces", 28))), 1
    return {"skin": skin_st, "hair": hair_st, "wardrobe": ward_st["style"], "rembrandt": remb["ratio"], "micro": micro, "shimmer": cin["shimmer"]["count"], "dust": motes["count"], "shaft": shaft.name}
def apply_p19_v4_upgrade(scene: Any, env: dict[str, Any], bar: dict[str, Any], gun: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], camera: Any, C: Any, samples: int = 36) -> dict[str, Any]:
    """Master V4.3 upgrade hook for S3-19 Gold Bar (Ransom Rest, 2K stamp, conformed straps, dark leather boots & Beat 6C)."""
    _ = camera; tf, col_v4 = int(C.TOTAL_FRAMES), _ensure_col(scene, "P19_V4_Upgrade")
    g_st, s_st = _ground_glock_ransom_rest(scene, gun, C), _upgrade_gold_stamp_and_vault_props(col_v4, bar, env)
    a_st = _rechoreograph_beat6_hero_panic(scene, hero, C, tf); p_st = _setup_v4_physics_and_vfx(scene, col_v4, bar, hero, C, tf)
    c_st = _upgrade_hero_wardrobe_and_cinema(scene, col_v4, hero, gun, bar, xray, env, C, samples, tf, a_st["beat6_frames"])
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"gun_mount": g_st, "stamp_props": s_st, "physics": p_st, "acting": a_st, "hero_cinema": c_st}
