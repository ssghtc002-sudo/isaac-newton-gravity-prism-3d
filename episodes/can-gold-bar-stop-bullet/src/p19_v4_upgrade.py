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
    tf, b6_0 = int(C.TOTAL_FRAMES), int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0])
    _hide_perm(gun.get("ballistic_rest") or bpy.data.objects.get("Prop_P19_BallisticRest"))
    gun_root = gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("GOYAL_ZEV_GLOCK_Root")
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"])], mode="ransom_rest", table_z=float(C.Z_TABLE_TOP), hide_after_frame=b6_0 - 1) if gun_root else {}
    [SA.keyframe_visibility(o, [(1, b6_0 - 1)], total_frames=tf) for o in (gun.get("gun_meshes") or ()) if o is not None and o != gun.get("ballistic_rest")]
    if (ll_g := bpy.data.collections.get("LL_P19_GunOnly")) is not None: [ll_g.objects.link(o) for o in (res.get("meshes") or ()) if o.name not in ll_g.objects]
    _scale_light(gun.get("rewind_light") or bpy.data.objects.get("Light_P19_RewindCyanRim"), 1.0, 1, (1.0, 0.92, 0.78))
    return {"ransom_meshes": len(res.get("meshes") or ())}

def _build_gold_curl_meshes(mats: dict[str, Any]) -> list[bpy.types.Mesh]:
    """Chunky 3D sculpted metallic 24k gold spall droplets & ductile nuggets (ZERO flat curved paper strips!)."""
    m_au, m_cu, out = mats.get("gold_sheared") or bpy.data.materials.get("P19_Gold_24k_Sheared"), mats.get("copper_slug") or bpy.data.materials.get("P19_Copper_Slug"), []
    for k, (rad, sx, sy, sz, mt) in enumerate(((0.0024, 1.55, 0.95, 0.85, m_au), (0.0020, 1.35, 1.05, 0.80, m_au), (0.0017, 1.45, 0.90, 0.90, m_cu))):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
        for v in bm.verts:
            lb = 1.0 + 0.22 * math.sin(3.2 * v.co.x / rad + k) * math.cos(2.8 * v.co.z / rad - k) + 0.14 * math.sin(4.1 * v.co.y / rad)
            v.co = Vector((v.co.x * sx * lb, v.co.y * sy * lb, v.co.z * sz * lb))
        [setattr(f, "smooth", True) for f in bm.faces]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new(f"Mesh_V4_P19_GoldCurl_{k}"); me.materials.append(mt); bm.to_mesh(me); bm.free(); out.append(me)
    return out

def _center_bm_bbox(bm: Any) -> None:
    if not bm.verts: return
    c = Vector((0.5 * (min(v.co.x for v in bm.verts) + max(v.co.x for v in bm.verts)), 0.5 * (min(v.co.y for v in bm.verts) + max(v.co.y for v in bm.verts)), 0.5 * (min(v.co.z for v in bm.verts) + max(v.co.z for v in bm.verts))))
    for v in bm.verts: v.co -= c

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
    _center_bm_bbox(bm); me = bpy.data.meshes.new("Mesh_V4_P19_DroppedGoldBar"); [me.materials.append(m) for m in mats]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("V4_P19_DroppedGoldBar", me); col.objects.link(ob); return ob

def _get_cradle_matte_alum_mat() -> bpy.types.Material:
    if (m := bpy.data.materials.get("Mat_P19_Cradle_MatteAlum")) is not None: return m
    m = bpy.data.materials.new("Mat_P19_Cradle_MatteAlum"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = (0.14, 0.16, 0.20, 1.0), 0.90, 0.34
    if "Anisotropic" in bs.inputs: bs.inputs["Anisotropic"].default_value = 0.42
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m

def _build_dropped_cradle_mesh(bar: dict[str, Any], col: Any) -> bpy.types.Object:
    """Fallen beveled matte-aluminum tactical cradle + torn nylon strap tails & steel buckles resting cleanly on floor."""
    src = bar.get("chest_straps"); s_mats = list(src.data.materials) if (src and src.data and src.data.materials) else []
    m_al, m_ny = _get_cradle_matte_alum_mat(), (s_mats[0] if s_mats else bpy.data.materials.get("P19_Tactical_Nylon"))
    m_st = s_mats[2] if len(s_mats) > 2 else (bpy.data.materials.get("P19_MildSteel_Ref") or m_al)
    bm = bmesh.new()
    for c, sz in (((0.0, 0.028, -0.002), (0.088, 0.007, 0.252)), ((0.0, 0.002, -0.127), (0.090, 0.058, 0.009)), ((-0.044, 0.004, -0.002), (0.007, 0.054, 0.248)), ((0.044, 0.004, -0.002), (0.007, 0.054, 0.248))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*sz, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0016, segments=3, profile=0.5, affect="EDGES", clamp_overlap=True)
    [setattr(f, "material_index", 0) or setattr(f, "smooth", f.calc_area() < 0.00025) for f in bm.faces]
    for sx in (-1.0, 1.0):
        for bz in (0.114, 0.016, -0.086): GBAR._add_chamfer_box(bm, sx * 0.048, 0.018, bz, 0.005, 0.004, 0.013, 0.0012, 2)
        for dy_t, dz_t, ang in ((0.032, 0.114, 0.40), (0.026, -0.068, -0.30)):
            p0 = [(sx * (0.048 + 0.028 * u), dy_t + 0.012 * math.sin(u * 2.2), dz_t + ang * 0.07 * u) for u in (0.0, 0.25, 0.55, 0.85, 1.0)]
            GBAR._add_strap_ribbon(bm, p0, p0, 0.013, 0.0022, Vector((0.0, 0.0, 1.0)), [], 1, b_idx=-1)
    _center_bm_bbox(bm); me = bpy.data.meshes.new("Mesh_V5_P19_DroppedCradle"); [me.materials.append(m) for m in (m_al, m_ny, m_st) if m is not None]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new("V5_P19_DroppedCradle", me); col.objects.link(ob); return ob

def _conform_chest_harness_to_shirt(scene: Any, bar: dict[str, Any], hero: dict[str, Any], b6_0: int, f_snap: int, tf: int) -> None:
    """Conform TORSO-ONLY flush ribcage/shoulder straps (strictly inside inner arm clearance!) + separate static cradle + snap-recoil SK."""
    c_root, c_straps, shirt = bar.get("chest_root"), bar.get("chest_straps"), (hero.get("parts") or {}).get("shirt")
    if c_root is None or c_straps is None or shirt is None: return
    arm_gids = {g.index for g in shirt.vertex_groups if any(t in g.name.lower() for t in ("upperarm", "lowerarm", "wrist", "hand", "finger", "metacarpal"))}
    t_idx = [i for i, v in enumerate(shirt.data.vertices) if abs(v.co.x) < 0.158 and sum(g.weight for g in v.groups if g.group in arm_gids) < 0.12]
    sh_idx = [i for i, v in enumerate(shirt.data.vertices) if 0.060 <= abs(v.co.x) <= 0.142 and sum(g.weight for g in v.groups if g.group in arm_gids) < 0.20]
    def _sample(fr: int) -> list[list[tuple[float, float, float]]]:
        non_arm = [(m, m.show_viewport) for m in shirt.modifiers if m.type != "ARMATURE" and m.show_viewport]
        sv_h = [(o, o.hide_viewport) for o in bpy.data.objects if o not in (shirt, hero.get("rig"), c_root) and o.type in ("MESH", "CURVES", "VOLUME") and not o.hide_viewport]
        try:
            [setattr(m, "show_viewport", False) for m, _ in non_arm]; [setattr(o, "hide_viewport", True) for o, _ in sv_h]
            scene.frame_set(fr); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            smw, cmw, inv_c = shirt.matrix_world, c_root.matrix_world, c_root.matrix_world.inverted()
            s_ev = shirt.evaluated_get(dg); s_me = s_ev.to_mesh()
            t_pts, s_pts = [smw @ s_me.vertices[i].co for i in t_idx if i < len(s_me.vertices)], [smw @ s_me.vertices[i].co for i in sh_idx if i < len(s_me.vertices)]; s_ev.to_mesh_clear()
        finally:
            [setattr(o, "hide_viewport", hv) for o, hv in sv_h]; [setattr(m, "show_viewport", sv) for m, sv in non_arm]
        out_l: list[list[tuple[float, float, float]]] = []
        for sx in (1.0, -1.0):
            cap = [p for p in s_pts if 0.068 <= sx * p.x <= 0.132 and p.z > cmw.translation.z + 0.04]; zt = max((p.z for p in cap), default=cmw.translation.z + 0.23)
            top_p = [p for p in cap if p.z > zt - 0.045]
            yf = min((p.y for p in t_pts if 0.06 <= sx * p.x <= 0.125 and abs(p.z - (cmw.translation.z + 0.14)) < 0.05), default=cmw.translation.y + 0.04)
            yb = max((p.y for p in t_pts if 0.06 <= sx * p.x <= 0.125 and abs(p.z - (cmw.translation.z + 0.02)) < 0.06), default=cmw.translation.y + 0.25)
            yt, pts = 0.5 * (min((p.y for p in top_p), default=0.5 * (yf + yb)) + max((p.y for p in top_p), default=0.5 * (yf + yb))), [(sx * 0.046, 0.020, 0.116)]
            for k in range(1, 13):
                u = k / 12.0; xw = sx * (0.048 + 0.062 * math.sin(math.pi * min(1.0, u * 1.15)) ** 0.7)
                if u <= 0.52:
                    v = u / 0.52; zw = (cmw.translation.z + 0.116) * (1.0 - v) + (zt + 0.007) * v; yw = (cmw.translation.y + 0.020) * (1.0 - v) ** 1.4 + (yt - 0.008) * (1.0 - (1.0 - v) ** 1.4)
                    if (near := [p.y for p in t_pts if abs(p.x - xw) < 0.032 and abs(p.z - zw) < 0.035]): yw = min(yw, min(near) - 0.0065)
                else:
                    v = (u - 0.52) / 0.48; zw = (zt + 0.007) * (1.0 - v) + (cmw.translation.z - 0.088) * v; yw = yt * (1.0 - v) + (yb + 0.007) * v
                    if (near := [p.y for p in t_pts if abs(p.x - xw) < 0.035 and abs(p.z - zw) < 0.040]): yw = max(yw, max(near) + 0.0065)
                pts.append(tuple(inv_c @ Vector((xw, yw, zw))))
            out_l.append(pts)
        for zl in (0.018, -0.088):  # Torso-only tight contour +6.5mm (ZERO arm/sleeve contamination, max|x| <= torso+7mm!)
            zw = (cmw @ Vector((0.0, 0.022, zl))).z; sl = [p for p in t_pts if abs(p.z - zw) < 0.042]
            xc, ytc = 0.5 * (min((p.x for p in sl), default=0.0) + max((p.x for p in sl), default=0.0)), 0.5 * (min((p.y for p in sl), default=cmw.translation.y + 0.11) + max((p.y for p in sl), default=cmw.translation.y + 0.23))
            x_cap, phis = min(0.168, max((abs(p.x - xc) for p in sl), default=0.145) + 0.0065), [math.radians(-70.0 + 320.0 * (k / 27.0)) for k in range(28)]
            rs = [max([0.105] + [math.hypot(p.x - xc, p.y - ytc) for p in sl if abs((math.atan2(p.y - ytc, p.x - xc) - phi + math.pi) % math.tau - math.pi) < 0.26]) + 0.0065 for phi in phis]
            for _ in range(2): rs = [max(rs[i], 0.25 * rs[max(0, i - 1)] + 0.50 * rs[i] + 0.25 * rs[min(27, i + 1)]) for i in range(28)]
            out_l.append([(0.046, 0.020, zl)] + [tuple(inv_c @ Vector((max(-x_cap, min(x_cap, xc + r * math.cos(phi))), ytc + r * math.sin(phi), zw))) for phi, r in zip(phis, rs)] + [(-0.046, 0.020, zl)])
        return out_l
    p0, pm, p1 = _sample(b6_0), _sample(1200), _sample(1274)
    for i in (2, 3):
        for k in range(1, len(p0[i]) - 1):
            a, m, b = Vector(p0[i][k]), Vector(pm[i][k]), Vector(p1[i][k])
            if math.hypot(m.x, m.y - 0.14) > math.hypot(a.x, a.y - 0.14): p0[i][k] = tuple(m)
            if math.hypot(m.x, m.y - 0.14) > math.hypot(b.x, b.y - 0.14): p1[i][k] = tuple(m)
    # Build static chest cradle box separately (visible 1135..f_snap-1) so straps visibly snap & drop across f_snap..f_snap+12!
    bm_cr = bmesh.new()
    [GBAR._add_chamfer_box(bm_cr, *a) for a in ((0.0, 0.0285, -0.002, 0.0435, 0.0028, 0.126, 0.0014, 0), (0.0, 0.002, -0.1275, 0.0445, 0.0295, 0.0040, 0.0016, 0), (0.0, -0.0266, -0.1225, 0.034, 0.0016, 0.0030, 0.0008, 0))]
    for sx in (-1.0, 1.0):
        [GBAR._add_chamfer_box(bm_cr, *a) for a in ((sx * 0.0432, 0.004, -0.002, 0.0026, 0.0270, 0.125, 0.0012, 0), (sx * 0.0355, -0.0246, 0.1205, 0.0075, 0.0026, 0.0040, 0.0010, 1), (sx * 0.0365, -0.0248, -0.1215, 0.0075, 0.0026, 0.0042, 0.0010, 1))]
        for bz, bhz, by in ((0.116, 0.0110, 0.020), (0.018, 0.0145, 0.018), (-0.088, 0.0145, 0.018)): GBAR._add_chamfer_box(bm_cr, sx * 0.0470, by, bz, 0.0048, 0.0038, bhz, 0.0010, 1); GBAR._add_cyl(bm_cr, (sx * 0.0496, by, bz - bhz * 0.72), "Z", bhz * 1.44, 0.0014, 8, 2)
    bmesh.ops.recalc_face_normals(bm_cr, faces=list(bm_cr.faces)); bm_cr.normal_update()
    cr_ob = bpy.data.objects.get("P19_ChestArmor_CradleStatic")
    if cr_ob is None:
        cr_me = bpy.data.meshes.new("Mesh_P19_ChestArmor_CradleStatic"); cr_ob = bpy.data.objects.new("P19_ChestArmor_CradleStatic", cr_me)
        [cr_me.materials.append(m) for m in (_get_cradle_matte_alum_mat(), *list(c_straps.data.materials)[1:])]; cr_ob.parent = c_root
        (c_straps.users_collection[0] if c_straps.users_collection else scene.collection).objects.link(cr_ob)
    bm_cr.to_mesh(cr_ob.data); bm_cr.free(); cr_ob.data.update(); SA.keyframe_visibility(cr_ob, [(b6_0, f_snap - 1)], total_frames=tf)
    bm, smap = bmesh.new(), []
    [GBAR._add_strap_ribbon(bm, p0[i], p1[i], hw, th, ua, smap, 0, b_idx=bi) for i, hw, th, ua, bi in ((0, 0.013, 0.0020, Vector((0.95, 0.0, -0.31)).normalized(), 2), (1, 0.013, 0.0020, Vector((0.95, 0.0, 0.31)).normalized(), 2), (2, 0.0125, 0.0018, Vector((0.0, 0.0, 1.0)), -1), (3, 0.0125, 0.0018, Vector((0.0, 0.0, 1.0)), -1))]
    bm.verts.index_update(); sdict = {v.index: co for v, co in smap}; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    if c_straps.data.shape_keys: c_straps.data.shape_keys.animation_data_clear(); [c_straps.shape_key_remove(kb) for kb in list(c_straps.data.shape_keys.key_blocks)[::-1]]
    bm.to_mesh(c_straps.data); bm.free(); c_straps.data.update(); c_straps.shape_key_add(name="Basis", from_mix=False)
    sk, sk_sn = c_straps.shape_key_add(name="V4_Sag", from_mix=False), c_straps.shape_key_add(name="V5_StrapSnap", from_mix=False)
    for vi, co in sdict.items(): sk.data[vi].co = co
    for vi, kv in enumerate(sk_sn.data):
        base_co = sdict.get(vi, kv.co); fw = max(0.0, min(1.0, (0.14 - base_co.y) / 0.13)); sgn = 1.0 if base_co.x >= 0.0 else -1.0
        kv.co = Vector((base_co.x + sgn * 0.042 * fw, base_co.y + 0.025 * fw, base_co.z - 0.24 * fw))
    for fr, w in ((b6_0, 0.0), (1188, 0.05), (1224, 0.74), (1266, 0.95), (1274, 1.0), (f_snap + 12, 1.0)): sk.value = w; sk.keyframe_insert("value", frame=fr)
    for fr, w in ((b6_0, 0.0), (f_snap - 1, 0.0), (f_snap + 3, 0.48), (f_snap + 8, 0.92), (f_snap + 12, 1.0)): sk_sn.value = w; sk_sn.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(c_straps.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(c_straps, [(b6_0, f_snap + 12)], total_frames=tf)

def _setup_v4_physics_and_vfx(scene: Any, col: Any, bar: dict[str, Any], hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Baked Bullet RigidBody: 24 3D gold droplets, torso-flush harness, forward-clear separated bar & cradle drop (SAME group!)."""
    col_rb, passives, f_snap, f_hit, b6_0 = _ensure_col(scene, "P19_V4_RigidBodies"), [], int(getattr(C, "STRAP_SNAP_FRAME", 1284)), int(getattr(C, "BAR_FLOOR_HIT_FRAME", 1309)), int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0])
    for nm, loc, dim, fric, rest, grps in (("V4_P19_PhysFloor", (0.0, 0.0, -0.05), (5.20, 5.40, 0.10), 0.88, 0.18, (0, 1, 2)), ("V4_P19_PhysBench", (0.0, -0.52, float(C.Z_TABLE_TOP) - 0.025), (0.70, 2.16, 0.05), 0.56, 0.52, (0,))):
        bm_c = bmesh.new(); bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Diagonal((dim[0], dim[1], dim[2], 1.0))); me_c = bpy.data.meshes.new(f"Mesh_{nm}"); bm_c.to_mesh(me_c); bm_c.free()
        co = bpy.data.objects.new(nm, me_c); co.location, co.hide_render, co.display_type = Vector(loc), True, "WIRE"; col_rb.objects.link(co); passives.append(co)
        if (rb_c := V4PHYS.ensure_passive_collider(co, friction=fric, restitution=rest, shape="BOX")) is not None: rb_c.collision_collections = tuple(i in grps for i in range(20))
    curls_m, f_sl, f_stp = _build_gold_curl_meshes(bar.get("materials") or {}), int(C.EV["slow_impact"]), int(C.EV["bullet_stop"]); pick_c = lambda idx, _r: curls_m[idx % len(curls_m)]
    rb_curls = V4PHYS.spawn_rigidbody_burst_items(pick_c, (0.0, float(C.Y_BAR_FRONT) - 0.012, float(C.Z_LINE)), (0.14, -0.84, 0.52), f_sl + 6, count=14, speed=2.15, spread=0.82, mass=0.018, angular_vel=26.0, restitution=0.58, seed=191, col=col_rb, name_prefix="V4_P19_GoldCurlA") + V4PHYS.spawn_rigidbody_burst_items(pick_c, (0.0, float(C.Y_BAR_FRONT) - 0.012, float(C.Z_LINE) - 0.004), (0.28, -0.78, 0.56), f_stp, count=10, speed=1.45, spread=0.84, mass=0.016, angular_vel=24.0, restitution=0.60, seed=192, col=col_rb, name_prefix="V4_P19_GoldCurlB")
    for idx, o in enumerate(rb_curls):
        if (rb := o.rigid_body) is not None: rb.collision_collections, rb.use_deactivation, rb.deactivate_linear_velocity, rb.deactivate_angular_velocity = tuple(i == 0 for i in range(20)), True, 0.08, 0.14
        SA.keyframe_visibility(o, [(f_sl + 6 if idx < 14 else f_stp, b6_0 - 1)], total_frames=tf)
    if (c_root := bar.get("chest_root")) is not None:
        c_root.animation_data_clear(); c_root.rotation_mode = "XYZ"
        for fr, loc, rx in (*_CHEST_KEYS, (f_snap + 12, (0.0, 0.805, 1.145), 4.0)): c_root.location, c_root.rotation_euler = Vector(loc), Euler((math.radians(rx), 0.0, 0.0), "XYZ"); c_root.keyframe_insert("location", frame=fr); c_root.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(c_root, "BEZIER", handle_type="AUTO_CLAMPED")
    [SA.keyframe_visibility(bar[k], [(b6_0, f_snap - 1)], total_frames=tf) for k in ("chest_bar", "chest_petals", "chest_slug") if bar.get(k) is not None]
    _conform_chest_harness_to_shirt(scene, bar, hero, b6_0, f_snap, tf); drop_bar, drop_cr = _build_merged_dropped_bar(bar, col_rb), _build_dropped_cradle_mesh(bar, col_rb)
    # BOTH drop_bar & drop_cr in SAME collision group 1 with non-overlapping spawn (cradle +5.5cm forward clear of shirt hem at f1290!)
    rb_d = V4PHYS._safe_add_rb(drop_bar, "ACTIVE", mass=12.44, shape="BOX", friction=0.92, restitution=0.10, margin=0.002, kin_until=f_snap, col=col_rb)
    rb_d.linear_damping, rb_d.angular_damping, rb_d.collision_collections, rb_d.use_deactivation, rb_d.deactivate_linear_velocity, rb_d.deactivate_angular_velocity = 0.16, 0.45, tuple(i == 1 for i in range(20)), True, 0.05, 0.08
    V4PHYS._apply_kinematic_launch(drop_bar, Vector((-0.036, 0.688, 1.090)), Euler((math.radians(10.0), 0.0, 0.0), "XYZ"), Vector((-0.26, -0.82, -0.38)), Vector((1.95, 0.25, 0.40)), f_snap, float(C.FPS)); SA.keyframe_visibility(drop_bar, [(f_snap, tf)], total_frames=tf)
    rb_cr = V4PHYS._safe_add_rb(drop_cr, "ACTIVE", mass=0.75, shape="BOX", friction=0.92, restitution=0.10, margin=0.002, kin_until=f_snap, col=col_rb)
    rb_cr.linear_damping, rb_cr.angular_damping, rb_cr.collision_collections, rb_cr.use_deactivation, rb_cr.deactivate_linear_velocity, rb_cr.deactivate_angular_velocity = 0.22, 0.55, tuple(i == 1 for i in range(20)), True, 0.05, 0.08
    V4PHYS._apply_kinematic_launch(drop_cr, Vector((0.072, 0.686, 1.106)), Euler((math.radians(10.0), 0.0, 0.0), "XYZ"), Vector((0.36, -0.78, -0.38)), Vector((1.65, -0.40, -1.20)), f_snap, float(C.FPS)); SA.keyframe_visibility(drop_cr, [(f_snap, tf)], total_frames=tf)
    plumes = [V4PHYS.spawn_volumetric_smoke_plume(*a, col=col) for a in (("V4_P19_MuzzleHaze", (0.0, float(C.Y_MUZZLE) + 0.04, float(C.Z_LINE)), (0.0, 1.0, 0.25), 3, 14, 46, 0.18, (0.78, 0.76, 0.72), 1.6), ("V4_P19_LiveImpactHaze", (0.0, float(C.Y_BAR_FRONT) - 0.01, float(C.Z_LINE)), (0.0, -1.0, 0.35), int(C.EV["live_impact"]), int(C.EV["live_impact"]) + 16, 356, 0.16, (0.90, 0.80, 0.56), 1.5), ("V4_P19_SlowCraterHaze", (0.0, float(C.Y_BAR_FRONT) - 0.01, float(C.Z_LINE)), (0.0, -1.0, 0.30), f_sl + 2, f_sl + 42, 768, 0.14, (0.94, 0.82, 0.52), 1.2), ("V4_P19_FloorSlamDust", (-0.18, 0.36, 0.045), (0.0, -0.25, 1.0), f_hit, f_hit + 14, f_hit + 68, 0.32, (0.76, 0.78, 0.84), 1.9))]
    with _fast_bake_scope(): V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    return {"passives": len(passives), "gold_curls": len(rb_curls), "dropped_bar": drop_bar.name, "dropped_cradle": drop_cr.name, "plumes": len(plumes)}

def _rechoreograph_beat6_hero_panic(scene: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Beat 6A alive proud->sag -> 6B grounded knee-flinch (ZERO levitation!) -> 6C open shrug, auto upper-lid follow & Z=0 boots."""
    rig, body, boots, b6_0 = hero["rig"], hero["body"], (hero.get("parts") or {}).get("boots"), int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0])
    bx, by, z_g = float(C.HERO_BASE_POS[0]), float(C.HERO_BASE_POS[1]), float((hero.get("pose_info") or {}).get("z_ground", 0.0156)); _clear_keys_from(rig, b6_0)
    if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, b6_0)
    if (shirt := (hero.get("parts") or {}).get("shirt")) is not None and shirt.data.shape_keys and (sk_h := shirt.data.shape_keys.key_blocks.get("SlumpHemLift")): shirt.data.shape_keys.animation_data_clear(); sk_h.value = 0.0
    f_pr = {"FACS_Smirk_Cheeky": 0.44, "FACS_BrowUp_Outer": 0.24, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14}
    f_nod = {"FACS_Smirk_Cheeky": 0.52, "FACS_BrowUp_Outer": 0.34, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16}
    f_rlz = {"FACS_Smirk_Cheeky": 0.10, "FACS_BrowFurrow": 0.34, "FACS_LipPress": 0.28, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14}
    f_st = {"FACS_BrowFurrow": 0.82, "FACS_LipPress": 0.56, "FACS_LipCornerDown": 0.46, "FACS_NeckTension": 0.80, "FACS_NostrilFlare": 0.42, "FACS_EyeWide_L": 0.08, "FACS_EyeWide_R": 0.08}
    f_pn = {"FACS_EyeWide_L": 0.06, "FACS_EyeWide_R": 0.06, "FACS_BrowUp_Inner": 0.78, "FACS_BrowUp_Outer": 0.62, "FACS_JawOpen_Gasp": 0.58, "FACS_NostrilFlare": 0.42, "FACS_NeckTension": 0.55}
    f_sr = {"FACS_EyeWide_L": 0.05, "FACS_EyeWide_R": 0.05, "FACS_BrowUp_Inner": 0.72, "FACS_BrowUp_Outer": 0.40, "FACS_LipCornerDown": 0.54, "FACS_LipPress": 0.22}
    f_ex = {"FACS_EyeWide_L": 0.12, "FACS_EyeWide_R": 0.12, "FACS_BrowUp_Inner": 0.56, "FACS_BrowFurrow": 0.24, "FACS_LipCornerDown": 0.72, "FACS_LipPress": 0.32}
    _lg = lambda kx, spl=3.5, spr=-4.5: ((-kx, 0.0, spl, kx * 2.0, -kx), (-kx, 0.0, spr, kx * 2.0, -kx))  # Symmetric height & 0-deg flat sole!
    _ca = lambda b_y, b_z, sg: {"arm_l": ((0.072, b_y + 0.022, b_z - 0.118), (0.40, by - 0.18 - 0.04 * sg, b_z - 0.26), (-3.0 - 2.5 * sg, 4.5 + 1.5 * sg, -1.5), ((-0.05, -0.96, 0.28), (-0.94, 0.22, 0.26))), "arm_r": ((-0.072, b_y + 0.022, b_z - 0.118), (-0.40, by - 0.18 - 0.04 * sg, b_z - 0.26), (-3.0 - 2.5 * sg, -4.5 - 1.5 * sg, 1.5), ((0.05, -0.96, 0.28), (0.94, 0.22, 0.26))), "palm_tgt_l": (0.048, b_y - 0.005, b_z - 0.088), "palm_tgt_r": (-0.048, b_y - 0.005, b_z - 0.088), "hand_l": "bar_cradle", "hand_r": "bar_cradle"}
    _pa = lambda ry, rz, lf: {"arm_l": ((0.35 + 0.05 * lf, ry - 0.21, rz + 1.18 + 0.10 * lf), (0.45, ry + 0.06, rz + 1.04), (2.0 + 3.0 * lf, 2.5 - 3.5 * lf, -3.0), ((0.24, -0.82, 0.52), (-0.36, -0.56, -0.74))), "arm_r": ((-0.35 - 0.05 * lf, ry - 0.21, rz + 1.18 + 0.10 * lf), (-0.45, ry + 0.06, rz + 1.04), (2.0 + 3.0 * lf, -2.5 + 3.5 * lf, 3.0), ((-0.24, -0.82, 0.52), (0.36, -0.56, -0.74))), "hand_l": "shrug_open", "hand_r": "shrug_open"}
    def _ct(ry: float, rz: float, w: float, drop: float = 0.0) -> dict[str, Any]:  # Outward asymmetric open shrug (ZERO stomach clip, relaxed downward clavicles!)
        return {"arm_l": ((0.355 + 0.015 * w, ry - 0.175 - 0.015 * w, rz + 1.055 - 0.025 * w - drop * 0.6), (0.44, ry + 0.06, rz + 1.10), (-2.0, 6.2, -1.5), ((0.34, -0.85, 0.40 - drop * 2.5), (-0.18, -0.44, 0.88))), "arm_r": ((-0.345 - 0.015 * w, ry - 0.185 - 0.020 * w, rz + 1.095 - 0.025 * w - drop), (-0.42, ry + 0.06, rz + 1.12), (-2.0, -6.2, 1.5), ((-0.30, -0.87, 0.39 - drop * 3.2), (0.22, -0.40, 0.89))), "hand_l": "shrug_open" if w > 0.4 else "relaxed", "hand_r": "shrug_open" if w > 0.4 else "relaxed"}
    beats6 = [
        (1135, f_pr, dict(rig_loc=(bx, by, z_g), rig_yaw_deg=0.0, leg_l=_lg(8.0)[0], leg_r=_lg(8.0)[1], spine=(-2.0, 0.0, 2.5), neck=(0.0, 0.0, 3.5), head=(-2.2, -1.4, 6.5), eye_p=0.5, eye_yaw=5.0, **_ca(0.858, 1.245, 0.0))),
        (1154, f_nod, dict(rig_loc=(bx, by, z_g), rig_yaw_deg=0.0, leg_l=_lg(8.5)[0], leg_r=_lg(8.5)[1], spine=(-0.5, 0.8, 3.8), neck=(0.4, 0.5, 4.5), head=(-0.4, 1.2, 9.6), eye_p=0.8, eye_yaw=6.6, **_ca(0.856, 1.243, 0.05))),
        (1174, {**f_nod, "FACS_Blink_Both": 0.96}, dict(rig_loc=(bx, by, z_g - 0.004), rig_yaw_deg=0.0, leg_l=_lg(9.5)[0], leg_r=_lg(9.5)[1], spine=(1.2, 0.2, 3.6), neck=(0.6, 0.0, 4.2), head=(1.2, -0.4, 8.8), eye_p=1.4, eye_yaw=6.0, lid=(13.5, 0.0), **_ca(0.855, 1.241, 0.10))),
        (1182, f_rlz, dict(rig_loc=(bx, by - 0.005, z_g - 0.012), rig_yaw_deg=0.0, leg_l=_lg(11.5)[0], leg_r=_lg(11.5)[1], spine=(2.6, -0.4, 3.6), neck=(0.8, 0.0, 4.4), head=(2.4, -1.0, 8.4), eye_p=2.0, eye_yaw=5.6, **_ca(0.852, 1.236, 0.18))),
        (1200, {**f_st, "FACS_BrowFurrow": 0.60}, dict(rig_loc=(bx, by - 0.012, z_g - 0.032), rig_yaw_deg=0.0, leg_l=_lg(16.0)[0], leg_r=_lg(16.0)[1], spine=(6.8, -0.8, 3.8), neck=(1.4, 0.0, 4.8), head=(4.2, -1.6, 9.6), jaw=1.6, eye_p=3.2, eye_yaw=5.2, **_ca(0.832, 1.210, 0.42))),
        (1224, f_st, dict(rig_loc=(bx, by - 0.020, z_g - 0.055), rig_yaw_deg=0.0, leg_l=_lg(20.0)[0], leg_r=_lg(20.0)[1], spine=(10.5, 0.0, 4.0), neck=(2.0, 0.0, 5.0), head=(5.2, -1.2, 10.0), jaw=2.8, eye_p=4.0, eye_yaw=5.0, **_ca(0.802, 1.174, 0.70))),
        (1266, f_st, dict(rig_loc=(bx, by - 0.030, z_g - 0.085), rig_yaw_deg=0.0, leg_l=_lg(25.0)[0], leg_r=_lg(25.0)[1], spine=(13.5, 0.0, 4.0), neck=(2.5, 0.0, 5.2), head=(6.0, -1.0, 10.5), jaw=3.2, eye_p=4.5, eye_yaw=4.0, **_ca(0.774, 1.124, 0.90))),
        (1283, f_st, dict(rig_loc=(bx, by - 0.035, z_g - 0.095), rig_yaw_deg=0.0, leg_l=_lg(26.0)[0], leg_r=_lg(26.0)[1], spine=(14.5, 0.0, 4.0), neck=(2.5, 0.0, 5.0), head=(6.5, -0.8, 10.0), jaw=3.8, eye_p=5.5, eye_yaw=3.5, **_ca(0.768, 1.106, 1.00))),
        (1290, f_pn, dict(rig_loc=(bx, by + 0.04, z_g - 0.045), rig_yaw_deg=0.8, leg_l=_lg(18.0, 4.0, -4.5)[0], leg_r=_lg(18.0, 4.0, -4.5)[1], spine=(-4.0, 0.0, 2.0), neck=(3.5, 0.0, 2.0), head=(11.5, -1.4, 5.0), jaw=8.8, eye_p=8.5, eye_yaw=1.0, **_pa(by + 0.04, z_g - 0.045, 0.70))),
        (1306, f_pn, dict(rig_loc=(bx, by + 0.14, z_g - 0.072), rig_yaw_deg=1.8, leg_l=_lg(23.0, 4.5, -5.5)[0], leg_r=_lg(23.0, 4.5, -5.5)[1], spine=(-5.5, 0.0, 1.5), neck=(5.0, 0.0, 1.5), head=(17.0, -1.8, 3.5), jaw=9.6, eye_p=11.0, eye_yaw=0.0, **_pa(by + 0.14, z_g - 0.072, 0.95))),
        (1320, f_pn, dict(rig_loc=(bx, by + 0.22, z_g - 0.088), rig_yaw_deg=2.8, leg_l=_lg(25.5, 5.0, -6.0)[0], leg_r=_lg(25.5, 5.0, -6.0)[1], spine=(-3.5, 0.0, 1.5), neck=(6.0, 0.0, 1.5), head=(20.0, -1.4, 3.2), jaw=9.0, eye_p=12.0, eye_yaw=-0.5, **_pa(by + 0.22, z_g - 0.088, 0.85))),
        (1334, f_pn, dict(rig_loc=(bx, by + 0.24, z_g - 0.055), rig_yaw_deg=3.8, leg_l=_lg(20.0, 4.5, -6.0)[0], leg_r=_lg(20.0, 4.5, -6.0)[1], spine=(4.5, 0.0, 2.0), neck=(5.0, 0.0, 2.0), head=(19.0, -1.0, 4.0), jaw=6.8, eye_p=11.5, eye_yaw=-1.0, **_pa(by + 0.24, z_g - 0.055, 0.45))),
        (1352, f_sr, dict(rig_loc=(bx, by + 0.24, z_g - 0.032), rig_yaw_deg=5.0, leg_l=_lg(15.0, 4.0, -6.0)[0], leg_r=_lg(15.0, 4.0, -6.0)[1], spine=(6.2, -0.6, 2.8), neck=(4.5, 0.0, 2.5), head=(16.5, -0.8, 4.5), jaw=3.2, eye_p=10.5, eye_yaw=-1.5, **_pa(by + 0.24, z_g - 0.032, 0.25))),
        (1372, f_sr, dict(rig_loc=(bx + 0.014, by + 0.24, z_g - 0.020), rig_yaw_deg=6.2, leg_l=_lg(12.0, 4.0, -6.2)[0], leg_r=_lg(12.0, 4.0, -6.2)[1], spine=(5.4, -1.4, 3.6), neck=(2.8, 0.0, 2.8), head=(9.5, -1.4, 5.5), jaw=1.2, eye_p=5.5, eye_yaw=-2.5, **_ct(by + 0.24, z_g - 0.020, 0.45))),
        (1392, f_ex, dict(rig_loc=(bx + 0.020, by + 0.24, z_g - 0.012), rig_yaw_deg=7.2, leg_l=_lg(10.0, 4.0, -6.5)[0], leg_r=_lg(10.0, 4.0, -6.5)[1], spine=(4.6, -2.0, 4.2), neck=(1.4, 0.0, 3.0), head=(3.4, -2.2, 6.8), jaw=0.4, eye_p=1.4, eye_yaw=-3.5, lid=(-0.6, 0.0), **_ct(by + 0.24, z_g - 0.012, 0.85))),
        (1410, f_ex, dict(rig_loc=(bx + 0.022, by + 0.24, z_g - 0.010), rig_yaw_deg=7.5, leg_l=_lg(9.5, 4.0, -6.5)[0], leg_r=_lg(9.5, 4.0, -6.5)[1], spine=(4.4, -2.2, 4.4), neck=(1.0, 0.0, 3.2), head=(1.6, -2.6, 7.6), jaw=0.0, eye_p=0.4, eye_yaw=-4.2, lid=(-0.5, 0.0), **_ct(by + 0.24, z_g - 0.010, 1.00, 0.0))),
        (tf, {**f_ex, "FACS_LipCornerDown": 0.80}, dict(rig_loc=(bx + 0.022, by + 0.24, z_g - 0.015), rig_yaw_deg=8.0, leg_l=_lg(10.5, 4.0, -6.5)[0], leg_r=_lg(10.5, 4.0, -6.5)[1], spine=(5.8, -2.8, 4.8), neck=(1.6, 0.0, 3.4), head=(2.8, -3.2, 7.2), jaw=0.0, eye_p=0.8, eye_yaw=-4.0, lid=(-0.4, 0.0), **_ct(by + 0.24, z_g - 0.015, 1.00, 0.024))),
    ]
    arig, pq = ACT._AnalyticalRig(rig), {}
    for fr, facs, kw in beats6:  # Auto upper-eyelid follow (lid_down = 0.36..0.44) + EyeWide <= 0.08 on downward gaze!
        fc, kw_u, ep = dict(facs), dict(kw), float(kw.get("eye_p", 0.0))
        if 1280 <= fr <= 1372: fc["FACS_EyeWide_L"], fc["FACS_EyeWide_R"] = min(0.06, float(fc.get("FACS_EyeWide_L", 0.0))), min(0.06, float(fc.get("FACS_EyeWide_R", 0.0)))
        if ep > 5.0:
            fol = min(1.0, (ep - 5.0) / 7.0); fc["FACS_Blink_Both"] = max(float(fc.get("FACS_Blink_Both", 0.0)), 0.36 + 0.08 * fol); kw_u["lid"] = (3.8 + 2.6 * fol, 0.0)
        ACT._key_beat(arig, body, fr, pq, fc, kw_u)
    if boots is not None and boots.type == "MESH":  # Lock BOTH L & R boot soles flat at Z=0.000m (fast isolated scope!)
        sv_b = [(o, o.hide_viewport) for o in bpy.data.objects if o not in (rig, boots) and o.type in ("MESH", "CURVES", "VOLUME") and not o.hide_viewport]
        try:
            [setattr(o, "hide_viewport", True) for o, _ in sv_b]
            for fr in sorted({b[0] for b in beats6} | {1298, 1314, 1326, 1380, 1425}):
                scene.frame_set(fr); bpy.context.view_layer.update(); b_ev = boots.evaluated_get(bpy.context.evaluated_depsgraph_get()); bm_w = boots.matrix_world; b_me = b_ev.to_mesh(); dz = min(((bm_w @ v.co).z for v in b_me.vertices), default=0.0); b_ev.to_mesh_clear()
                if abs(dz) > 0.0003: rig.location.z -= dz; rig.keyframe_insert("location", frame=fr)
        finally:
            [setattr(o, "hide_viewport", hv) for o, hv in sv_b]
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
    for i in range(6):
        if (ro := bpy.data.objects.get(f"VFX_P19_RewindRing_{i:02d}")) is not None and ro.type == "MESH" and not ro.get("_v43_thick"):
            bm = bmesh.new(); bm.from_mesh(ro.data); bm.normal_update(); [setattr(v, "co", v.co + v.normal * 0.0024) for v in bm.verts]; bm.normal_update(); bm.to_mesh(ro.data); bm.free(); ro.data.update(); ro["_v43_thick"] = True

def apply_p19_v4_upgrade(scene: Any, env: dict[str, Any], bar: dict[str, Any], gun: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], camera: Any, C: Any, samples: int = 36) -> dict[str, Any]:
    """Compat wrapper delegating to p19_v5_upgrade.apply_p19_v5_upgrade."""
    import p19_v5_upgrade as V5UP  # noqa: PLC0415
    return V5UP.apply_p19_v5_upgrade(scene, env, bar, gun, xray, hero, camera, C, samples=samples)
