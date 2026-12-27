"""p21_v4_upgrade.py — S3-21 Nokia 3310 V4.3: Tight Grip, 1.45 LCD, IOR=1.0 X-Ray, Breach Core, Shards & Cast-Iron Vise (<=350L)."""
from __future__ import annotations
from contextlib import contextmanager
import math, sys
from pathlib import Path
from typing import Any, Iterator
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ROOT, _REPO_ROOT = _EP_SRC.parent, _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import cc0_assets, p21_hero_acting as ACT, p21_v3_lookdev as V3P21  # noqa: E402
import studio_animation as SA, studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402

_V43_GRIP_F = (((42.0, 0.0, -2.0), (52.0, 0.0, 0.0), (24.0, 0.0, 0.0)), ((46.0, 0.0, -1.0), (56.0, 0.0, 0.0), (26.0, 0.0, 0.0)),
               ((44.0, 0.0, 0.0), (54.0, 0.0, 0.0), (25.0, 0.0, 0.0)), ((40.0, 0.0, 2.0), (50.0, 0.0, 0.0), (24.0, 0.0, 0.0)))
_V43_GRIP_T = ((-18.0, -5.0, 35.0), (20.0, 0.0, -6.0), (16.0, 0.0, -4.0))

def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    return col

def _hide_perm(obj: Any) -> None:
    if obj is None: return
    for o in [obj, *getattr(obj, "children_recursive", ())]: o.animation_data_clear(); o.hide_render = o.hide_viewport = True

def _clear_keys_from(id_block: Any, f_min: int, skip_prefix: str = "hide_") -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if skip_prefix and fc.data_path.startswith(skip_prefix): continue
            for i in range(len(fc.keyframe_points) - 1, -1, -1):
                if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
            fc.update()

def _load_packed_srgb(filename: str, img_name: str) -> Any:
    for base in (_EP_ROOT / "assets", Path("/opt/newton_repo/episodes/can-nokia-3310-stop-bullet/assets")):
        if (fp := base / filename).is_file():
            img = bpy.data.images.load(str(fp), check_existing=True); img.name, img.colorspace_settings.name = img_name, "sRGB"
            try: img.pack()
            except Exception: pass
            return img
    raise FileNotFoundError(f"Missing S3-21 V4 decal texture: {filename}")

@contextmanager
def _fast_eval_scope(keep_cols: set[str]) -> Iterator[None]:
    mods = [(m, True) for o in bpy.data.objects if o.rigid_body is None for m in getattr(o, "modifiers", ()) if m.show_viewport]
    excl = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection.name not in keep_cols]
    try:
        for m, _ in mods: m.show_viewport = False
        for lc, _ in excl: lc.exclude = True
        yield
    finally:
        for lc, ex in excl: lc.exclude = ex
        for m, sv in mods: m.show_viewport = sv

def _ground_glock_hands_v4(scene: Any, gun: dict[str, Any], C: Any) -> dict[str, Any]:
    _hide_perm(gun.get("ballistic_rest") or bpy.data.objects.get("Prop_P21_BallisticRest"))
    gun_root, tf = gun.get("gun_root") or gun.get("glock_root"), int(C.TOTAL_FRAMES)
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="hands", glove_style="tactical_black", hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["3A_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for m in res.get("meshes", ()): SA.keyframe_visibility(m, gun_wins, total_frames=tf)
    if (rl := gun.get("rewind_light") or bpy.data.objects.get("Light_P21_RewindCyanRim")) is not None and rl.data:
        rl.data.color = (1.0, 0.86, 0.64)
        if rl.data.animation_data and rl.data.animation_data.action:
            for fc in SA.iter_action_fcurves(rl.data.animation_data.action, getattr(rl.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy":
                    for kp in fc.keyframe_points: kp.co.y *= 0.35
    return {"hand_meshes": len(res.get("meshes", ())), "gun_wins": gun_wins}

def _make_keypad_decal_mat(img_kp: Any) -> Any:
    mat = bpy.data.materials.get("Mat_P21_V4_NokiaKeypad2K") or bpy.data.materials.new("Mat_P21_V4_NokiaKeypad2K")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, tx, bw, mr_r, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexImage", "ShaderNodeRGBToBW", "ShaderNodeMapRange", "ShaderNodeBump"))
    tx.image, tx.extension, tx.interpolation, mr_r.clamp = img_kp, "CLIP", "Linear", True
    for k, v in (("From Min", 0.12), ("From Max", 0.85), ("To Min", 0.46), ("To Max", 0.34)): mr_r.inputs[k].default_value = v
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.24, 0.00045
    for k, v in (("Metallic", 0.04), ("IOR", 1.49), ("Specular IOR Level", 0.48), ("Coat Weight", 0.16), ("Coat Roughness", 0.08)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    for a, b in ((tc.outputs["UV"], tx.inputs["Vector"]), (tx.outputs["Color"], bsdf.inputs["Base Color"]), (tx.outputs["Color"], bw.inputs["Color"]), (bw.outputs["Val"], mr_r.inputs["Value"]), (mr_r.outputs["Result"], bsdf.inputs["Roughness"]), (bw.outputs["Val"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat

def _build_conformed_keypad_and_bezel_meshes(shell_tpl: Any, m_kp: Any, m_bez: Any, m_ear: Any) -> tuple[bpy.types.Mesh, bpy.types.Mesh, bpy.types.Mesh]:
    bm_ref = bmesh.new(); bm_ref.from_mesh(shell_tpl.data); bvh = BVHTree.FromBMesh(bm_ref); bm_ref.free()
    def _hit_y(x: float, z: float, off: float = 0.00022) -> float:
        loc, _, _, _ = bvh.ray_cast(Vector((x, -0.05, z)), Vector((0.0, 1.0, 0.0)))
        return (float(loc.y) - off) if loc is not None else (-0.0098 - off)
    def _mk_grid(name: str, punch_hole: bool) -> bpy.types.Mesh:
        bm, nx, nz = bmesh.new(), 16, 22; uv_l = bm.loops.layers.uv.new("UVMap"); x0, x1, z0, z1 = -0.0178, 0.0178, -0.0486, 0.0030
        grid = [[bm.verts.new((x0 + (x1 - x0) * ix / nx, _hit_y(x0 + (x1 - x0) * ix / nx, z0 + (z1 - z0) * iz / nz), z0 + (z1 - z0) * iz / nz)) for ix in range(nx + 1)] for iz in range(nz + 1)]
        for iz in range(nz):
            for ix in range(nx):
                if punch_hole and math.hypot(x0 + (x1 - x0) * (ix + 0.5) / nx, z0 + (z1 - z0) * (iz + 0.5) / nz) < 0.0058: continue
                f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix])); f.smooth = True
                for lp, uv in zip(f.loops, ((ix / nx, iz / nz), ((ix + 1) / nx, iz / nz), ((ix + 1) / nx, (iz + 1) / nz), (ix / nx, (iz + 1) / nz))): lp[uv_l].uv = uv
        me = bpy.data.meshes.new(name); me.materials.append(m_kp); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); return me
    bm_t = bmesh.new()
    def _strip(xa: float, xb: float, za: float, zb: float, mi: int, off: float = 0.00028) -> None:
        f = bm_t.faces.new([bm_t.verts.new((x, _hit_y(x, z, off), z)) for x, z in ((xa, za), (xb, za), (xb, zb), (xa, zb))]); f.material_index, f.smooth = mi, False
    for xa, xb, za, zb in ((-0.0166, 0.0166, 0.0033, 0.0049), (-0.0166, 0.0166, 0.0257, 0.0273), (-0.0166, -0.0147, 0.0049, 0.0257), (0.0147, 0.0166, 0.0049, 0.0257)): _strip(xa, xb, za, zb, 0, off=0.00030)
    _strip(-0.0076, 0.0076, 0.0376, 0.0446, 0, off=0.00022)
    for zs in (0.0387, 0.0402, 0.0417, 0.0432): _strip(-0.0058, 0.0058, zs - 0.00038, zs + 0.00038, 1, off=0.00032)
    me_t = bpy.data.meshes.new("Mesh_P21_V4_BezelEarpiece"); me_t.materials.append(m_bez); me_t.materials.append(m_ear)
    bm_t.normal_update(); bm_t.to_mesh(me_t); bm_t.free(); me_t.update()
    return _mk_grid("Mesh_P21_V4_Keypad2K", False), _mk_grid("Mesh_P21_V4_Keypad2K_Blown", True), me_t

def _upgrade_nokia_decals_lcd_and_crates(col: Any, nokia: dict[str, Any], xray: dict[str, Any], env: dict[str, Any], C: Any) -> dict[str, Any]:
    """2K keypad (M5 YES) + razor-sharp green-yellow 1.45-emission boot LCD (L4 fix) + subtle green spill + crates."""
    tf, f_st0 = int(C.TOTAL_FRAMES), int(C.BEATS["3B_FOUR_NOKIA_STACK"][0])
    img_boot, img_kp = _load_packed_srgb("v4_nokia_lcd_boot.png", "V4_P21_NokiaLCDBoot_2K"), _load_packed_srgb("v4_nokia_keypad.png", "V4_P21_NokiaKeypad_2K")
    lcd_em = [(1, 0.0), (1170, 0.0), (1175, 0.0), (1179, 0.90), (1184, 0.20), (1191, 1.15), (1197, 0.25), (1208, 1.45), (1224, 1.40), (1258, 1.45), (1268, 1.45), (1284, 1.45), (tf, 1.45)]
    lcd_mx = [(1, 0.0), (1175, 0.0), (1179, 0.80), (1184, 0.22), (1191, 0.92), (1197, 0.34), (1208, 1.0), (tf, 1.0)]
    lcd_patched = 0
    for mat in list(bpy.data.materials):
        if not (mat and "nokia_lcd_heroboot" in mat.name.lower() and mat.use_nodes and mat.node_tree): continue
        nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        mx = next((n for n in nt.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA"), None); texs = [n for n in nt.nodes if n.type == "TEX_IMAGE"]
        if bsdf is None or mx is None or not texs: continue
        tb = next((t for t in texs if mx.inputs[7].is_linked and mx.inputs[7].links[0].from_node == t), texs[-1]); tb.image, tb.interpolation = img_boot, "Linear"
        for lk in list(mx.inputs[6].links) + list(bsdf.inputs["Base Color"].links) + list(bsdf.inputs["Emission Color"].links): nt.links.remove(lk)
        mx.inputs[6].default_value = (0.026, 0.034, 0.022, 1.0)
        gam = nt.nodes.get("V4_LCD_InkGamma") or nt.nodes.new("ShaderNodeGamma"); gam.name, gam.inputs["Gamma"].default_value = "V4_LCD_InkGamma", 1.24
        nt.links.new(mx.outputs[2], gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], bsdf.inputs["Base Color"]); nt.links.new(gam.outputs["Color"], bsdf.inputs["Emission Color"])
        for k, v in (("Roughness", 0.18), ("Coat Weight", 0.65), ("Coat Roughness", 0.035), ("Specular IOR Level", 0.32)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        if (ad := getattr(nt, "animation_data", None)) and ad.action:
            for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
                if f'nodes["{mx.name}"]' in fc.data_path or f'nodes["{bsdf.name}"]' in fc.data_path:
                    for i in range(len(fc.keyframe_points) - 1, -1, -1): fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
                    fc.update()
        for fr, v in lcd_mx: mx.inputs[0].default_value = float(v); mx.inputs[0].keyframe_insert("default_value", frame=int(fr))
        for fr, v in lcd_em: bsdf.inputs["Emission Strength"].default_value = float(v); bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=int(fr))
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED"); lcd_patched += 1
    p4_root, spill_lights = nokia["phone4"]["root"], []
    for lnm, lt, loc, rot, emax, sz in (("L_P21_V4_NokiaGreenHandGlow", "AREA", (0.0, -0.018, 0.015), (math.radians(90.0), 0.0, 0.0), 0.42, 0.032), ("L_P21_V4_NokiaGreenChinSpill", "POINT", (-0.018, -0.055, 0.036), (0.0, 0.0, 0.0), 0.68, 0.065)):
        if (old := bpy.data.objects.get(lnm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(lnm, type=lt); ld.color, ld.energy = (0.46, 1.00, 0.16), 0.0
        if lt == "AREA": ld.shape, ld.size, ld.size_y = "RECTANGLE", sz, sz * 0.72; (setattr(ld, "spread", math.radians(105.0)) if hasattr(ld, "spread") else None)
        else: ld.shadow_soft_size = sz
        if hasattr(ld, "specular_factor"): ld.specular_factor = 0.0
        lo = bpy.data.objects.new(lnm, ld); lo.parent, lo.location, lo.rotation_euler = p4_root, Vector(loc), Euler(rot, "XYZ"); lo.visible_camera = lo.visible_glossy = False
        if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
        col.objects.link(lo)
        for fr, ev in lcd_em: ld.energy = emax * (ev / 1.45); ld.keyframe_insert("energy", frame=int(fr))
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [(1175, tf)], total_frames=tf); spill_lights.append(lo)
    mats = nokia.get("materials") or {}
    me_kp, me_kp_bl, me_trim = _build_conformed_keypad_and_bezel_meshes(nokia["phone4"]["shell"], _make_keypad_decal_mat(img_kp), mats.get("bezel") or bpy.data.materials.get("Mat_P21_Nokia_SilverBezel"), mats.get("char") or bpy.data.materials.get("Mat_P21_Nokia_CharredEdge"))
    for ob_nm, me_d, par, wins in (("P21_Single_Nokia_V4_Keypad2K", me_kp, nokia["single_nokia"]["root"], [(1, 227), (511, 542)]), ("P21_Single_Nokia_V4_Keypad2K_Blown", me_kp_bl, nokia["single_nokia"]["root"], [(228, 510)]), ("P21_Single_Nokia_V4_BezelEarpiece", me_trim, nokia["single_nokia"]["root"], [(1, 542)])):
        ob = bpy.data.objects.new(ob_nm, me_d); ob.parent, ob.visible_shadow = par, False; col.objects.link(ob); SA.keyframe_visibility(ob, wins, total_frames=tf)
    decals_stack = []
    for i, ph in enumerate(nokia["stack_nokias"], start=1):
        for suf, me_d in (("Keypad2K", me_kp), ("BezelEarpiece", me_trim)):
            ob = bpy.data.objects.new(f"P21_Stack_Nokia_{i}_V4_{suf}", me_d); ob.parent, ob.visible_shadow = ph["root"], False
            col.objects.link(ob); SA.keyframe_visibility(ob, [(f_st0, tf)], total_frames=tf); decals_stack.append(ob)
    if callable(xray.get("apply_nokia_cutout")): xray["apply_nokia_cutout"](decals_stack)
    crates, env_root = [], (env.get("env_root") if isinstance(env, dict) else None)
    for nm, loc, yaw, dim in (("Env_P21_V4_CrateFarL", (-1.56, 1.18, 0.0), 18.0, 0.62), ("Env_P21_V4_CrateMidL", (-1.62, 0.44, 0.0), -14.0, 0.54)):
        try:
            cr = cc0_assets.load_polyhaven_model("wooden_crate_01", res="1k", root_name=nm, collection=col, target_max_dim_m=dim, ground_z0=True)
            cr.parent, cr.location, cr.rotation_euler = env_root, Vector(loc), Euler((0.0, 0.0, math.radians(yaw)), "XYZ"); crates.append(cr.name)
        except Exception: pass
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    return {"lcd_patched": lcd_patched, "spill_lights": len(spill_lights), "stack_decals": len(decals_stack), "crates": crates}

from p21_v4_polish import (  # noqa: E402
    _upgrade_xray_and_phone3_breach_v43,
    _make_keypad_btn_and_glass_meshes,
    _protect_v3r4_vise_split,
    _polish_rewind_f491_v43,
)

def _build_v4_physics_and_smoke(scene: Any, col: Any, nokia: dict[str, Any], C: Any) -> dict[str, Any]:
    """Baked Bullet physics: f1102 Phone3 breach burst (>=12 airborne shards at f1116) + 0-tolerance vise-jaw clip guard."""
    tf, mats, col_rb, passives = int(C.TOTAL_FRAMES), (nokia.get("materials") or {}), _ensure_col(scene, "P21_V4_RigidBodies"), []
    for nm, fric, rest, kin in (*[(f"Env_P21_OakPlank{i}", 0.78, 0.22, False) for i in range(1, 6)], ("Env_P21_Floor", 0.72, 0.20, False), ("Env_P21_ViceParallels", 0.64, 0.24, False), ("bench_vice_frame", 0.60, 0.26, False), ("bench_vice_frame_steel", 0.56, 0.28, False), ("bench_vice_clamp", 0.60, 0.26, True), ("bench_vice_clamp_steel", 0.56, 0.28, True)):
        if (ob := bpy.data.objects.get(nm)) is not None:
            rb = V4PHYS.ensure_passive_collider(ob, friction=fric, restitution=rest, shape="CONVEX_HULL")
            if rb is not None and kin: rb.kinematic = True
            passives.append(ob)
    m_poly, m_pcb = mats.get("polycarb"), mats.get("pcb")
    def _plate(nm: str, ctr: tuple[float, float, float]) -> bpy.types.Object:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.036, 0.0044, 0.040, 1.0)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0004, segments=1, affect="EDGES", clamp_overlap=True)
        me = bpy.data.meshes.new(f"Mesh_{nm}"); me.materials.append(m_poly); bm.normal_update(); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); ob.location = Vector(ctr); col_rb.objects.link(ob); return ob
    p1, p2 = _plate("V4_P21_Shot1_FracPlate", (0.0, float(C.Y_SINGLE_BACK) + 0.004, float(C.Z_LINE))), _plate("V4_P21_Shot2_FracPlate", (0.0, float(C.Y_PHONE3_BACK) + 0.005, float(C.Z_LINE) + 0.004))
    bpy.context.view_layer.update()
    f_sh1, f_sh2, f_rw0 = int(C.EV["single_nokia_hit"]) + 6, 1102, int(C.EV["rewind_start"])
    sh1 = V4PHYS.spawn_voronoi_impact_burst(p1, (0.0, float(C.Y_SINGLE_BACK), float(C.Z_LINE)), (-0.18, 0.44, 0.58), f_sh1, shard_count=26, speed=0.74, spread=0.92, inner_mat=m_pcb, bevel_width=0.0005, mass=0.018, seed=211, col=col_rb, hide_original=False)
    sh2 = V4PHYS.spawn_voronoi_impact_burst(p2, (0.0, float(C.Y_PHONE3_BACK), float(C.Z_LINE)), (0.24, 0.16, 0.94), f_sh2, shard_count=26, speed=1.18, spread=0.92, inner_mat=m_pcb, bevel_width=0.0005, mass=0.018, seed=215, col=col_rb, hide_original=False)
    for po in (p1, p2): po.hide_render = po.hide_viewport = True
    me_btn, me_gls = _make_keypad_btn_and_glass_meshes(); _pick = lambda idx: me_btn if (idx % 2 == 0) else me_gls
    rb1 = V4PHYS.spawn_rigidbody_burst_items(_pick, (0.0, float(C.Y_SINGLE_BACK) + 0.008, float(C.Z_LINE)), (-0.16, 0.42, 0.60), f_sh1, count=15, speed=0.72, spread=0.96, mass=0.009, restitution=0.28, seed=213, col=col_rb, name_prefix="V4_P21_Shot1KeyChip")
    rb2 = V4PHYS.spawn_rigidbody_burst_items(_pick, (0.0, float(C.Y_PHONE3_BACK) + 0.008, float(C.Z_LINE) + 0.006), (0.28, 0.18, 0.92), f_sh2 + 2, count=15, speed=1.24, spread=0.94, mass=0.009, restitution=0.28, seed=216, col=col_rb, name_prefix="V4_P21_Shot2KeyChip")
    for o in sh1 + sh2 + rb1 + rb2:
        if o.rigid_body is not None: o.rigid_body.linear_damping, o.rigid_body.angular_damping, o.rigid_body.friction = 0.14, 0.18, 0.78
    _hide_perm(nokia.get("bench_debris") or bpy.data.objects.get("P21_Stack_BenchDebris"))
    plumes = [
        V4PHYS.spawn_volumetric_smoke_plume("V4_P21_MuzzleSmoke1", (0.0, float(C.Y_MUZZLE) + 0.03, float(C.Z_LINE)), (0.0, 1.0, 0.24), 4, 14, 38, scale_end=0.14, color=(0.80, 0.80, 0.78), density=1.7, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P21_MuzzleSmoke2", (0.0, float(C.Y_MUZZLE) + 0.03, float(C.Z_LINE)), (0.0, 1.0, 0.24), int(C.EV["shot2_fire"]) + 2, int(C.EV["shot2_fire"]) + 12, int(C.EV["shot2_fire"]) + 34, scale_end=0.14, color=(0.80, 0.80, 0.78), density=1.7, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P21_CharSmoke1", (0.0, float(C.Y_SINGLE_BACK) + 0.006, float(C.Z_LINE) + 0.020), (0.02, 0.22, 0.96), f_sh1 + 4, 290, f_rw0 - 4, scale_end=0.16, color=(0.50, 0.52, 0.56), density=2.1, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P21_CharSmoke3", (0.0, float(C.Y_BULLET_STOP) + 0.006, float(C.Z_LINE) + 0.030), (-0.04, 0.14, 0.98), 1032, 1118, 1265, scale_end=0.18, color=(0.48, 0.50, 0.54), density=2.2, emission_hot=1.2, col=col),
    ]
    for po in passives:
        if po.name not in col_rb.objects: col_rb.objects.link(po)
    try:
        with _fast_eval_scope({col_rb.name, "RigidBodyWorld"}): V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    finally:
        for po in passives:
            if po.name in col_rb.objects: col_rb.objects.unlink(po)
    for o in sh1 + rb1: SA.keyframe_visibility(o, [(f_sh1, f_rw0 - 1)], total_frames=tf)
    jaw_culled: set[Any] = set()
    for fr_chk in (1110, 1116, 1140, 1268, 1380):
        scene.frame_set(fr_chk); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        for o in sh2 + rb2:
            if o not in jaw_culled and any(-0.056 <= p.x <= 0.054 and -0.076 <= p.y <= 0.078 and 1.040 <= p.z <= 1.094 for c in o.evaluated_get(deps).bound_box for p in (o.evaluated_get(deps).matrix_world @ Vector(c),)): jaw_culled.add(o)
    for o in sh2 + rb2: (_hide_perm(o) if o in jaw_culled else SA.keyframe_visibility(o, [(f_sh2, tf)], total_frames=tf))
    return {"passives": len(passives), "voronoi_shards": len(sh1) + len(sh2) - len(jaw_culled), "rb_items": len(rb1) + len(rb2), "jaw_culled": len(jaw_culled), "plumes": len(plumes)}

def _v43_left_arm(p4: tuple[float, float, float], lf: float = 1.0) -> tuple[Any, ...]:
    p4_v, r3 = Vector(p4), Euler((math.radians(5.0 * lf), 0.0, math.radians(26.5 * lf)), "XYZ").to_matrix()
    return (tuple(p4_v + (r3 @ Vector((-0.040, 0.076, -0.032)))), (p4_v.x + 0.14, p4_v.y + 0.22, p4_v.z - 0.34), (1.8, -0.8, -0.8), (tuple(r3 @ Vector((0.90, -0.22, 0.34))), tuple(r3 @ Vector((-0.12, -0.99, -0.06)))))

def _upgrade_climax_buzz_and_hero_acting(col: Any, nokia: dict[str, Any], hero: dict[str, Any], env: dict[str, Any], C: Any) -> dict[str, Any]:
    """Phone 4 buzz + BVH-tight wraparound grip (<2mm all 5 fingers) + symmetrical collar + re-aimed 10:30 catchlight."""
    tf, p4_root = int(C.TOTAL_FRAMES), nokia["phone4"]["root"]; _clear_keys_from(p4_root, 1212)
    for fr in list(range(1212, 1264, 2)) + [1268, 1338, 1440]:
        lf = float(C.phone4_lift_factor(float(fr))); px, py, pz = C.stack_nokia_pos_at(3, float(fr)); py += 0.0232 * (1.0 - lf)
        buzz, sgn = (1.0 if (1212 <= fr <= 1234 or 1241 <= fr <= 1260) else 0.0), (1.0 if ((fr // 2) % 2 == 0) else -1.0)
        p4_root.location, p4_root.rotation_euler = Vector((px + 0.0015 * buzz * sgn, py, pz + 0.0009 * buzz * (-sgn))), Euler((math.radians(5.0 * lf), math.radians(1.1 * buzz * sgn), math.radians(26.5 * lf)), "XYZ")
        p4_root.keyframe_insert("location", frame=fr); p4_root.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(p4_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(p4_root, "CONSTANT", frames=(988, int(C.BEATS["6A_PHONE4_REVEAL"][0]) - 1))
    shirt, col_sym = (hero.get("parts") or {}).get("shirt"), 0
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_v43_collar_sym") and (vg_sp := shirt.vertex_groups.get("spine02")) is not None:
        c_gids = [g.index for g in shirt.vertex_groups if g.name in ("clavicle.L", "clavicle.R")]
        for v in shirt.data.vertices:
            if 1.370 < v.co.z < 1.505 and abs(v.co.x) < 0.095 and v.co.y < -0.030 and (cw := sum(gr.weight for gr in v.groups if gr.group in c_gids)) > 0.02:
                vg_sp.add([v.index], min(1.0, next((gr.weight for gr in v.groups if gr.group == vg_sp.index), 0.0) + cw), "REPLACE")
                for gid in c_gids: shirt.vertex_groups[gid].remove([v.index])
                col_sym += 1
        shirt["_v43_collar_sym"] = True
    rig, body = hero["rig"], hero["body"]; bx, by, bz = tuple(hero["pose_info"]["base_loc"]); _clear_keys_from(rig, 1225)
    if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, 1225)
    a_l_hold, a_r_rest = _v43_left_arm(C.PHONE4_HERO_POS, 1.0), ((bx - 0.16, by - 0.26, float(C.Z_BENCH) + 0.0575), (bx - 0.36, by - 0.06, float(C.Z_BENCH) + 0.23), (1.5, 3.5, 2.0), ((0.12, -0.998, 0.04), (0.0, -0.04, -0.999)))
    f_awe = {"FACS_BrowUp_Outer": 0.62, "FACS_BrowUp_Inner": 0.56, "FACS_EyeWide_L": 0.42, "FACS_EyeWide_R": 0.42, "FACS_LipPart_Teeth": 0.14}
    f_shk1 = {"FACS_BrowUp_Outer": 0.48, "FACS_BrowUp_Inner": 0.36, "FACS_EyeWide_L": 0.32, "FACS_EyeWide_R": 0.32, "FACS_Smirk_Cheeky": 0.46, "FACS_Smile_Big": 0.14}
    f_shk2 = {"FACS_BrowUp_Outer": 0.44, "FACS_BrowUp_Inner": 0.28, "FACS_EyeWide_L": 0.28, "FACS_EyeWide_R": 0.28, "FACS_Smirk_Cheeky": 0.72, "FACS_Smile_Big": 0.22}
    f_hold = {"FACS_BrowUp_Outer": 0.40, "FACS_BrowUp_Inner": 0.22, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_Smirk_Cheeky": 0.84, "FACS_Smile_Big": 0.24, "FACS_LipPart_Teeth": 0.06}
    b6 = dict(rig_loc=(bx, by, bz), rig_yaw_deg=14.0, leg_dz=float(bz) - 0.0156, arm_l=a_l_hold, arm_r=a_r_rest, hand_l="nokia_grip", hand_r="bench_relaxed")
    beats_v4 = [
        (1225, f_awe, {**b6, "spine": (2.6, 0.0, 5.8), "neck": (1.4, 0.0, 4.2), "head": (5.0, -1.4, 8.0), "jaw": 1.6, "eye_p": 11.2, "eye_yaw": 3.8, "lid": (-2.4, 0.0), "breath": 0.25}),
        (1268, f_awe, {**b6, "spine": (2.8, 0.0, 5.8), "neck": (1.6, 0.0, 4.2), "head": (5.4, -2.0, 8.2), "jaw": 2.0, "eye_p": 11.8, "eye_yaw": 4.0, "lid": (-2.8, 0.0), "breath": 0.55}),
        (1312, f_awe, {**b6, "spine": (2.4, 0.0, 5.8), "neck": (1.0, 0.0, 4.4), "head": (3.8, -1.6, 8.2), "jaw": 1.0, "eye_p": 9.8, "eye_yaw": 3.4, "lid": (-2.2, 0.0), "breath": -0.20}),
        *ACT._blink(1330, 1333, 1338, f_shk1, {**b6, "spine": (2.0, 0.0, 5.8), "neck": (0.0, 0.0, 4.8), "head": (-0.6, -1.0, 8.4), "jaw": 0.0, "eye_p": -3.8, "eye_yaw": 2.2, "lid": (-1.8, 0.0), "breath": -0.10}),
        (1346, f_shk1, {**b6, "spine": (1.8, 0.0, 6.0), "neck": (0.0, 0.0, 4.8), "head": (0.8, -0.8, 8.5), "jaw": 0.0, "eye_p": -4.0, "eye_yaw": 2.0, "lid": (-2.0, 0.0), "breath": 0.20}),
        (1364, f_shk1, {**b6, "spine": (1.6, -0.4, 6.2), "neck": (0.4, -0.8, 6.8), "head": (1.2, -2.4, 14.8), "jaw": 0.0, "eye_p": -4.2, "eye_yaw": -2.8, "lid": (-2.0, 0.0), "breath": 0.35}),
        (1384, f_shk2, {**b6, "spine": (1.6, 0.4, 5.6), "neck": (0.0, 0.8, 2.4), "head": (0.4, 2.2, 1.8), "jaw": 0.0, "eye_p": -3.8, "eye_yaw": 5.8, "lid": (-1.8, 0.0), "breath": -0.20}),
        (1404, f_shk2, {**b6, "spine": (1.6, -0.3, 6.0), "neck": (0.2, -0.5, 5.8), "head": (1.0, -1.8, 12.2), "jaw": 0.0, "eye_p": -4.4, "eye_yaw": -1.2, "lid": (-1.8, 0.0), "breath": 0.15}),
        (1424, f_hold, {**b6, "spine": (1.6, 0.1, 6.0), "neck": (-0.4, 0.0, 4.8), "head": (-1.4, -2.6, 8.2), "jaw": 0.0, "eye_p": -4.6, "eye_yaw": 2.2, "lid": (-1.6, 0.0), "breath": -0.10}),
        (tf, f_hold, {**b6, "spine": (1.6, 0.0, 6.0), "neck": (-0.4, 0.0, 4.8), "head": (-1.2, -2.4, 8.0), "jaw": 0.0, "eye_p": -4.6, "eye_yaw": 2.2, "lid": (-1.6, 0.0), "breath": 0.20}),
    ]
    arig, pq, eye_tr, orig_p = ACT._AnalyticalRig(rig), {}, [(fr, Vector(C.HERO_EYES_WORLD), Vector((0.0, -1.0, 0.0))) for fr in (1, 120, 192, 1168)], ACT._PINCH_SEGS["nokia_grip"]
    try:
        ACT._PINCH_SEGS["nokia_grip"] = (_V43_GRIP_F, _V43_GRIP_T)
        for fr, facs, kw in beats_v4: em, ef = ACT._key_beat(arig, body, fr, pq, facs, kw); eye_tr.append((fr, em, ef))
    finally: ACT._PINCH_SEGS["nokia_grip"] = orig_p
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(192, 1146))
    if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    _, _, l_eye = ACT._configure_eye_catchlight(col, C, hero.get("eyes"), list((hero.get("parts") or {}).get("tear_meniscus") or ()), eye_tr, env.get("eye_catchlight"), env.get("eye_ll_col"))
    if l_eye is not None and l_eye.data:
        up_w = Vector((0.0, 0.0, 1.0))
        for fr, em, ef in eye_tr:
            if fr < 1225: continue
            v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized(); cam_r = (-v_cam).cross(up_w).normalized(); cam_u = cam_r.cross(-v_cam).normalized()
            n_1030 = ((v_cam * 0.72 + ef * 0.28).normalized() + 0.22 * cam_u - 0.18 * cam_r).normalized(); l_dir = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
            l_eye.location, l_eye.rotation_euler = em + l_dir * 0.56, (-l_dir).to_track_quat("-Z", "Y").to_euler("XYZ"); l_eye.keyframe_insert("location", frame=int(fr)); l_eye.keyframe_insert("rotation_euler", frame=int(fr))
        for fr, en, sz in ((1147, 150.0, 0.032), (tf, 150.0, 0.032)): l_eye.data.energy, l_eye.data.size = en, sz; l_eye.data.keyframe_insert("energy", frame=fr); l_eye.data.keyframe_insert("size", frame=fr)
        SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye.data, "CONSTANT", data_paths=("energy", "size"))
    for m in (hero.get("eyes").data.materials if (hero.get("eyes") and hero["eyes"].data) else ()):
        for n in (m.node_tree.nodes if (m and m.node_tree) else ()):
            if n.type == "GROUP" and n.node_tree and (cc := n.node_tree.nodes.get("P21_CorneaClamp")) is not None: cc.inputs["Max"].default_value = 0.038
    return {"buzz_window": (1212, 1260), "hero_beat6_keys": len(beats_v4), "collar_sym_verts": col_sym}

def _upgrade_hero_wardrobe_and_cinema(scene: Any, col: Any, hero: dict[str, Any], env: dict[str, Any], gun: dict[str, Any], C: Any, samples: int) -> dict[str, Any]:
    """V4.3 cinema polish, rich crimson-charcoal flannel, tamed Beat 6 frontal lights, vise cast-iron & f491 rewind."""
    tf, rig, env_root = int(C.TOTAL_FRAMES), hero["rig"], (env.get("env_root") if isinstance(env, dict) else None)
    hero_wins = [(int(C.BEATS["1B_SINGLE_NOKIA_STAKES"][0]), int(C.BEATS["1B_SINGLE_NOKIA_STAKES"][1])), (int(C.BEATS["6A_PHONE4_REVEAL"][0]), tf)]
    hero_flat = {**hero, **(hero.get("parts") or {}), "objects": list({rig, *(rig.children_recursive if rig else ())})}
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="industrial_workshop", samples=max(1, int(samples)), hero_pos=V3P21.V3_HERO_POS, rim_scale=0.65, acc_scale=0.65, bokeh_points=[])
    V3P21.finalize_v3_cinema_lights(cin.get("v3") or {}, scene); vise_lock = _protect_v3r4_vise_split(env_root)
    ward = V4CHAR.apply_v4_wardrobe_variety(scene, hero_flat, style="workshop_flannel", drenched=False)
    for acc_nm in ward.get("accessories", ()):
        if (ao := bpy.data.objects.get(acc_nm)) is not None: SA.keyframe_visibility(ao, hero_wins, total_frames=tf)
    for m_nm, kvs in (("Mat_P21_CollarRim_Dark", (("Base Color", (0.11, 0.022, 0.020, 1.0)), ("Sheen Weight", 0.04), ("Sheen Tint", (0.14, 0.030, 0.025, 1.0)))),
                      ("Mat_Goyal_Cognac_TopStitch", (("Sheen Weight", 0.05), ("Sheen Tint", (0.14, 0.035, 0.028, 1.0)))),
                      ("Mat_Goyal_Horn_Button", (("Sheen Weight", 0.05), ("Sheen Tint", (0.18, 0.14, 0.12, 1.0))))):
        if (m := bpy.data.materials.get(m_nm)) is not None and m.node_tree and (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            for k, v in kvs:
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
    skin_st = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_flat, drenched=False)
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, C.HERO_HEAD_CENTER, key_side=1, warm_temp=(1.0, 0.86, 0.70), rim_rgb=(0.45, 0.72, 1.0), char_objs=hero_flat, frame_start=int(C.BEATS["6A_PHONE4_REVEAL"][0]), frame_end=tf)
    for nm, sc_e in (("V4_Rembrandt_Key", 0.35), ("V4_Rembrandt_Fill", 0.35), ("V4_Rembrandt_Rim", 0.65)):
        if (lo := bpy.data.objects.get(nm)) is not None and lo.data and lo.data.animation_data and lo.data.animation_data.action:
            for fc in SA.iter_action_fcurves(lo.data.animation_data.action, getattr(lo.data.animation_data, "action_slot", None)):
                for kp in fc.keyframe_points: kp.co.y *= sc_e
    for nm, f_cut, sc_b6 in (("L_P21_HeroSoftKey", 1147, 0.70), ("L_P21_BenchOverhead6000K", 1225, 0.62), ("L_P21_ViceSteelFill6200K", 1225, 0.65), ("L_P21_WorkshopSoftFill", 1225, 0.65)):
        if (lo := bpy.data.objects.get(nm)) is not None and lo.data and lo.data.animation_data and lo.data.animation_data.action:
            for fc in SA.iter_action_fcurves(lo.data.animation_data.action, getattr(lo.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy":
                    for kp in fc.keyframe_points:
                        if float(kp.co.x) >= float(f_cut) - 0.1: kp.co.y *= sc_b6
    _hide_perm(bpy.data.objects.get(remb.get("catchlight", "V4_EyeCatchlight")))
    m1 = V4CHAR.add_v4_living_micro_motion(rig, 79, 192, breath_amp=0.65, intensity=0.65, seed=21)
    m2 = V4CHAR.add_v4_living_micro_motion(rig, int(C.BEATS["6A_PHONE4_REVEAL"][0]), tf, breath_amp=0.70, intensity=0.70, seed=22)
    SA.set_fcurve_interp(rig, "CONSTANT", frames=(192, 1146))
    hair_st = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_flat, wet=False)
    if (bh := hero_flat.get("babyhair")) is not None: SA.keyframe_visibility(bh, hero_wins, total_frames=tf)
    motes = V4CIN.add_atmospheric_dust_motes(scene, center=(-0.15, 0.05, 1.24), bounds=(1.8, 2.0, 1.1), count=92, seed=21, color=(1.0, 0.93, 0.80), emission=0.72, col=col)
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P21_WorkshopLampShaft", location=(-0.52, -0.45, 1.48), scale=(1.15, 1.25, 1.10), rotation=(0.0, math.radians(-26.0), math.radians(-18.0)), density=0.0055, color=(1.0, 0.84, 0.56), anisotropy=0.66, col=col)
    non_xr = [(1, int(C.BEATS["4B_XRAY_SHELLS_BATT"][0]) - 1), (int(C.BEATS["4C_XRAY_STEEL_FRAMES"][1]) + 1, tf)]
    for ob in list(motes.get("layers") or ()) + [shaft]: SA.keyframe_visibility(ob, non_xr, total_frames=tf)
    rw_st = _polish_rewind_f491_v43(scene, col, gun, C)
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces, scene.cycles.volume_bounces = max(28, int(getattr(scene.cycles, "transparent_max_bounces", 28))), 1
    return {"wardrobe": ward["style"], "skin": skin_st, "hair": hair_st, "vise_lock": vise_lock, "rewind": rw_st, "shimmer": cin["shimmer"]["count"], "micro_blinks": m1["blinks"] + m2["blinks"], "dust": motes["count"]}

def apply_p21_v4_upgrade(scene: Any, col: Any, C: Any, env: dict[str, Any], nokia: dict[str, Any], gun: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master V4.3 upgrade hook for S3-21 Nokia 3310 (tight grip, 1.45 LCD, IOR=1.0 X-ray, breach core, shards, cast-iron vise)."""
    col_v4 = _ensure_col(scene, "P21_V4_Upgrade")
    g_st, d_st = _ground_glock_hands_v4(scene, gun, C), _upgrade_nokia_decals_lcd_and_crates(col_v4, nokia, xray, env, C)
    x_st, p_st = _upgrade_xray_and_phone3_breach_v43(col_v4, nokia, C), _build_v4_physics_and_smoke(scene, col_v4, nokia, C)
    a_st, c_st = _upgrade_climax_buzz_and_hero_acting(col_v4, nokia, hero, env, C), _upgrade_hero_wardrobe_and_cinema(scene, col_v4, hero, env, gun, C, samples=samples)
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V4.3 S3-21 PASS] hands={g_st['hand_meshes']} | voronoi={p_st['voronoi_shards']} jaw_culled={p_st['jaw_culled']} | xray_masks={x_st['xray_masks_clamped']} breach={x_st['breach_core']} | lcd={d_st['lcd_patched']} | ward={c_st['wardrobe']} | hair={c_st['hair']} | vise={c_st['vise_lock']}", flush=True)
    return {"gun": g_st, "decals": d_st, "xray_breach": x_st, "physics": p_st, "climax": a_st, "hero_cinema": c_st}
