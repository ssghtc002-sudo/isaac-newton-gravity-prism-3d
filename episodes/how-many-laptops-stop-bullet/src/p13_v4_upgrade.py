"""p13_v4_upgrade.py — S3-13 V4.2 Real-Physics, Open Bag, Beat 1C Flare, Fitted Straps & Grounded Beat 6B (<= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent; _EP_ROOT = _EP_SRC.parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import goyal_hero_rig_facs as hero_facs, p13_hero_acting as ACT, p13_v4_fixes as FIX, studio_animation as SA  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402
_PERM_HIDE = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt", "shirtpockets")

def _make_2k_decal_mat(name: str, img_path: Path, emit_str: float, rough: float, coat: float = 0.0, bump_str: float = 0.0) -> Any:
    """Create crisp Cycles 2K image PBR material for backlit laptop OS screen or QWERTY keyboard deck."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tx = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexImage")
    if img_path.is_file():
        tx.image = bpy.data.images.load(str(img_path), check_existing=True); tx.image.colorspace_settings.name = "sRGB"
    nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = float(rough)
    for k, v in (("Coat Weight", coat), ("Coat Roughness", 0.03), ("Specular IOR Level", 0.42)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
    if emit_str > 0.0 and "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = float(emit_str)
    if bump_str > 0.0:
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(bump_str), 0.0005
        nt.links.new(tx.outputs["Color"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _ground_glock_v4(scene: Any, gun_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Ground Glock on CNC Steel Ransom-Rest synced cleanly to exact Glock visibility windows."""
    if (rest := gun_info.get("ballistic_rest") or bpy.data.objects.get("Prop_P13_BallisticRest")) is not None:
        rest.animation_data_clear(); rest.hide_render = rest.hide_viewport = True
    gun_root, tf = gun_info.get("gun_root") or gun_info.get("glock_root"), int(C.TOTAL_FRAMES)
    fire_frames = [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])]
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, fire_frames, mode="ransom_rest", hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2B_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for m in res.get("meshes", ()): SA.keyframe_visibility(m, gun_wins, total_frames=tf)
    return res


def _uv_quad(name: str, pts: tuple[tuple[float, float, float], ...], mat: Any, parent: Any, col: Any) -> bpy.types.Object:
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    f = bm.faces.new([bm.verts.new(p) for p in pts]); f.smooth = False
    for lp, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uv_l].uv = uv
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.parent = parent; col.objects.link(ob)
    return ob


def _wire_2k_decals_and_open_bag(col: Any, lap_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Wire crisp 2K OS screen/QWERTY decals onto hero laptops, remove retro beige laptop & open Shot-1 bag lip."""
    scr_p, kbd_p = _EP_ROOT / "assets" / "v4_laptop_screen.png", _EP_ROOT / "assets" / "v4_laptop_keyboard.png"
    m_scr = _make_2k_decal_mat("Mat_P13_V4_LaptopScreen2K", scr_p, emit_str=0.62, rough=0.07, coat=0.88)
    m_kbd = _make_2k_decal_mat("Mat_P13_V4_LaptopKeyboard2K", kbd_p, emit_str=0.22, rough=0.40, coat=0.10, bump_str=0.18)
    tf, hero_wired = int(C.TOTAL_FRAMES), 0
    f_st0, f_xr0, f_xr1 = int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][1])
    for lap in list(lap_info.get("shot1_laptops") or ()) + list(lap_info.get("stack_laptops") or ()):
        for c in lap.children_recursive:
            if c.type == "MESH" and "screen" in c.name.lower() and len(c.material_slots) >= 2:
                c.material_slots[1].material = m_scr; hero_wired += 1
        ko = _uv_quad(f"{lap.name}_V4_KbdDeck2K", ((-0.132, 0.0020, -0.078), (0.132, 0.0020, -0.078), (0.132, 0.0020, 0.068), (-0.132, 0.0020, 0.068)), m_kbd, lap, col)
        wins = [(1, int(C.BEATS["2B_REWIND_TRACK"][1]))] if lap in (lap_info.get("shot1_laptops") or ()) else [(f_st0, f_xr0 - 1), (f_xr1 + 1, 1236)]
        SA.keyframe_visibility(ko, wins, total_frames=tf)
    bag_st = FIX.expose_shot1_laptops_and_open_bag(lap_info, C)
    return {"screen_mat": m_scr.name, "kbd_mat": m_kbd.name, "hero_wired": hero_wired, "desk_laptop": None, **bag_st}


def _make_keycap_and_chip_meshes(mats: dict[str, Any]) -> tuple[bpy.types.Mesh, bpy.types.Mesh]:
    """Build sculpted beveled QWERTY keycap (charcoal sides + legible light-grey cap top) + dark glass chip."""
    def _mat_k(nm: str, col_rgba: tuple[float, float, float, float], r: float) -> Any:
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = col_rgba, r
        if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.38
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m
    m_key = _mat_k("Mat_P13_V4_KeycapPBT", (0.022, 0.024, 0.028, 1.0), 0.36)
    m_top = _mat_k("Mat_P13_V4_KeycapTop", (0.62, 0.64, 0.68, 1.0), 0.30)
    bm_k = bmesh.new(); bmesh.ops.create_cube(bm_k, size=1.0, matrix=Matrix.Diagonal((0.0295, 0.0295, 0.0096, 1.0)))
    for v in bm_k.verts:
        if v.co.z > 0.0: v.co.x *= 0.84; v.co.y *= 0.84
    bmesh.ops.bevel(bm_k, geom=list(bm_k.edges), offset=0.0015, segments=2, affect="EDGES", clamp_overlap=True)
    bm_k.normal_update()
    for f in bm_k.faces: f.smooth, f.material_index = True, (1 if f.normal.z > 0.65 else 0)
    me_k = bpy.data.meshes.new("Mesh_P13_V4_Keycap"); me_k.materials.append(m_key); me_k.materials.append(m_top); bm_k.to_mesh(me_k); bm_k.free()
    bm_g = bmesh.new(); bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Diagonal((0.014, 0.010, 0.0024, 1.0)))
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.0005, segments=1, affect="EDGES", clamp_overlap=True)
    for f in bm_g.faces: f.smooth = False
    me_g = bpy.data.meshes.new("Mesh_P13_V4_GlassChip"); me_g.materials.append(mats.get("crack_glass") or m_key); bm_g.normal_update(); bm_g.to_mesh(me_g); bm_g.free()
    return me_k, me_g


def _make_fracture_plate(name: str, center: tuple[float, float, float], size: tuple[float, float, float], mats: list[Any], col: Any) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*size, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0004, segments=1, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.material_index = (1 if (len(mats) > 1 and f.normal.y > 0.2) else 0)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(center); col.objects.link(ob)
    return ob


def _fix_shell3_smooth_bulge(scene: Any, gun_info: dict[str, Any], C: Any) -> int:
    """Replace dark star-flower plug on Laptop #3 with ONE smooth raised brushed-aluminum dome (`depth=0.014, rad=0.055`)."""
    tf = int(C.TOTAL_FRAMES)
    f_st0, f_xr0, f_xr1 = int(C.BEATS["3_THREE_LAPTOP_STACK"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][0]), int(C.BEATS["4B_XRAY_FLATTEN"][1])
    for nm in ("P13_Shell3_StarCrackPlate", "P13_Shell3_TrappedPancakeSlug"):
        if (ob := bpy.data.objects.get(nm)) is not None: ob.animation_data_clear(); ob.hide_render = ob.hide_viewport = True
    if (bul := gun_info.get("bullet")) is not None:
        FIX.set_vis_clean(bul, [(2, int(C.EV["rewind_end"])), (int(C.EV["shot2_fire"]), f_xr1)], tf)
    if (lip := gun_info.get("bullet_mushroom_lip")) is not None:
        FIX.set_vis_clean(lip, [(int(C.EV["stack_entry"]) + 16, f_xr1)], tf)
    bulge_hits = 0
    if (dome := bpy.data.objects.get("P13_Shell3_SolidDomePlate")) is not None:
        FIX.set_vis_clean(dome, [(f_st0, f_xr0 - 1), (f_xr1 + 1, 1236)], tf)
        scene.frame_set(int(C.EV["bullet_stop"])); bpy.context.view_layer.update()
        if dome.data.shape_keys:
            _clear_keys_from(dome.data.shape_keys, 0)
            for kb in list(dome.data.shape_keys.key_blocks):
                if kb.name != "Basis": dome.shape_key_remove(kb)
        for mod in dome.modifiers:
            if mod.type == "SUBSURF": mod.levels, mod.render_levels = 2, 2
        V4PHYS.add_soft_impact_bulge(dome, (0.0, float(C.Y_STACK_BACK), float(C.Z_LINE)), (0.0, 1.0, 0.0), radius=0.055, depth=0.014, start_frame=int(C.EV["shell3_hit"]), peak_frame=int(C.EV["bullet_stop"]), settle_frame=1136, residual=0.94)
        bulge_hits += 1
    return bulge_hits


def _build_v4_physics_shatter_and_smoke(scene: Any, col: Any, lap_info: dict[str, Any], gun_info: dict[str, Any], C: Any, zip_world: tuple[float, float, float]) -> dict[str, Any]:
    """Passive colliders, impact-gated (f>=fh+1) Voronoi shatter at Z_LINE, in-frame floor keycap & charcoal vent smoke."""
    tf, mats = int(C.TOTAL_FRAMES), lap_info.get("materials") or {}
    V4PHYS.ensure_passive_collider(bpy.data.objects.get("Env_P13_WorkbenchTop"), friction=0.58, restitution=0.28, shape="CONVEX_HULL")
    V4PHYS.ensure_passive_collider(bpy.data.objects.get("Env_P13_Floor"), friction=0.65, restitution=0.24, shape="CONVEX_HULL")
    bulge_hits = _fix_shell3_smooth_bulge(scene, gun_info, C)

    plate_mats, alu_only, m_tear = [m for m in (mats.get("alu"), mats.get("crack_glass")) if m is not None], [m for m in (mats.get("alu"),) if m is not None], mats.get("alu_tear")
    f_l1, f_l2, f_rw0 = int(C.EV["lap1_hit"]), int(C.EV["lap2_hit"]), int(C.EV["rewind_start"])
    p1 = _make_fracture_plate("V4_P13_Lap1_FracPlate", (0.0, float(C.Y_LAP1_SHOT1) - 0.008, float(C.Z_LINE)), (0.068, 0.0040, 0.054), plate_mats, col)
    p2 = _make_fracture_plate("V4_P13_Lap2_FracPlate", (0.0, float(C.Y_LAP2_SHOT1) + 0.010, float(C.Z_LINE)), (0.032, 0.0024, 0.026), alu_only, col)
    p3 = _make_fracture_plate("V4_P13_Lap3_FracPlate", (0.0, float(C.Y_STACK_BACK) + 0.018, float(C.Z_LINE)), (0.052, 0.0032, 0.044), plate_mats, col)
    bpy.context.view_layer.update()

    sh1 = V4PHYS.spawn_voronoi_impact_burst(p1, (0.0, float(C.Y_LAP1_SHOT1), float(C.Z_LINE)), (0.45, -0.35, 0.58), f_l1 + 1, shard_count=16, speed=1.95, spread=0.92, inner_mat=m_tear, bevel_width=0.0006, mass=0.022, seed=131, col=col, hide_original=False)
    sh2 = V4PHYS.spawn_voronoi_impact_burst(p2, (0.0, float(C.Y_LAP2_SHOT1), float(C.Z_LINE)), (-0.38, 0.72, 0.36), f_l2 + 1, shard_count=8, speed=1.45, spread=0.72, inner_mat=m_tear, bevel_width=0.0005, mass=0.018, seed=132, col=col, hide_original=False)
    sh3 = V4PHYS.spawn_voronoi_impact_burst(p3, (0.0, float(C.Y_STACK_BACK), float(C.Z_LINE)), (-0.30, 0.48, 0.40), 1096, shard_count=12, speed=1.28, spread=0.84, inner_mat=m_tear, bevel_width=0.0005, mass=0.018, seed=133, col=col, hide_original=False)
    for po in (p1, p2, p3): bpy.data.objects.remove(po, do_unlink=True)

    me_key, me_chip = _make_keycap_and_chip_meshes(mats)
    _mix_mesh = lambda idx: me_key if (idx % 2 == 0) else me_chip
    rb1 = V4PHYS.spawn_rigidbody_burst_items(_mix_mesh, (0.0, float(C.Y_LAP1_SHOT1) - 0.006, float(C.Z_LINE)), (0.42, -0.28, 0.62), f_l1 + 1, count=14, speed=1.85, spread=0.92, mass=0.012, restitution=0.42, seed=135, col=col, name_prefix="V4_P13_Lap1KeyChip")
    rb3 = V4PHYS.spawn_rigidbody_burst_items(_mix_mesh, (0.0, float(C.Y_STACK_BACK) + 0.020, float(C.Z_LINE)), (-0.26, 0.46, 0.52), 1096, count=12, speed=1.24, spread=0.90, mass=0.012, restitution=0.44, seed=134, col=col, name_prefix="V4_P13_Lap3KeyChip")
    rb_stray = V4PHYS.spawn_rigidbody_burst_items(me_key, (-0.22, 1.44, 1.24), (-0.42, -0.48, 0.18), 1272, count=1, speed=0.44, spread=0.01, mass=0.014, angular_vel=10.5, restitution=0.40, seed=136, col=col, name_prefix="V4_P13_StrayKeycap")

    b1c_fx = FIX.build_beat1c_lithium_flare_and_smoke(col, lap_info, C)
    sm1 = V4PHYS.spawn_volumetric_smoke_plume("V4_P13_LiPo_VentSmoke", (0.0, float(C.Y_BATT2_SHOT1) + 0.024, float(C.Z_LINE) + 0.165), (0.03, 0.10, 0.99), 472, int(C.EV["smoke_vent"]) + 24, f_rw0 + 8, scale_end=0.30, color=(0.14, 0.15, 0.18), density=1.15, emission_hot=0.0, col=col)

    saved_mods = [(m, m.show_viewport) for ob in bpy.data.objects if ob.rigid_body is None for m in ob.modifiers if m.show_viewport]
    saved_hv = [(ob, ob.hide_viewport) for ob in bpy.data.objects if ob.rigid_body is None and ob.type in ("MESH", "CURVES", "ARMATURE") and not ob.hide_viewport]
    for m, _ in saved_mods: m.show_viewport = False
    for ob, _ in saved_hv: ob.hide_viewport = True
    try:
        V4PHYS.bake_v4_physics(scene, frame_start=150, frame_end=tf)
    finally:
        for ob, hv in saved_hv: ob.hide_viewport = hv
        for m, sv in saved_mods: m.show_viewport = sv
    for grp, win in ((sh1, (f_l1 + 1, 198)), (rb1, (f_l1 + 1, 198)), (sh2, (f_l2 + 1, 320)), (sh3, (1096, 1236)), (rb3, (1096, 1236)), (rb_stray, (1272, tf))):
        for ob in grp: FIX.set_vis_clean(ob, [win], tf)
    desk_hidden = FIX.hide_desk_for_beat6b(C)
    return {"voronoi_shards": len(sh1) + len(sh2) + len(sh3), "rb_items": len(rb1) + len(rb3) + len(rb_stray), "bulge_meshes": bulge_hits, "smoke_plumes": [*b1c_fx["vol_plumes"], sm1.name], "desk_hidden": desk_hidden}


def _clear_keys_from(id_block: Any, f_min: int) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in reversed(list(fc.keyframe_points)):
            if kp.co.x >= float(f_min) - 0.1: fc.keyframe_points.remove(kp)


def _eval_strap_grip(side: str, ring_idx: int = 16) -> Vector | None:
    st = bpy.data.objects.get(f"V4_P13_CanvasStrap_{side}")
    if st is None or st.type != "MESH" or len(st.data.vertices) < 32: return None
    ev = st.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    mw, vs, n_r = ev.matrix_world, me.vertices, len(me.vertices) // 16
    ri = min(max(0, ring_idx), n_r - 1)
    ctr = sum((mw @ vs[ri * 16 + k].co for k in range(16)), Vector((0.0, 0.0, 0.0))) / 16.0
    ev.to_mesh_clear(); return ctr


def _ik_to_grip(rig: Any, side: str, g_tgt: Vector, pole_w: tuple[float, float, float], fr: int, pq: dict[str, Quaternion], clav: tuple[float, float, float], hframe: tuple[tuple[float, float, float], tuple[float, float, float]]) -> None:
    """Closed-loop 6-iteration arm IK locking `_fist_grip_center(side)` directly onto `g_tgt` (<5mm error)."""
    sgn = 1.0 if side == "L" else -1.0
    wr = g_tgt + Vector((sgn * 0.068, -0.012, -0.018))
    for _ in range(6):
        ACT._solve_arm_ik_world(rig, side, tuple(wr), pole_w, fr, pq, clav, hframe)
        err = g_tgt - ACT._fist_grip_center(rig, side)
        if err.length < 0.002: break
        wr = wr + err


def _upgrade_beat6b_comedy_ending(scene: Any, col: Any, hero_info: dict[str, Any], lap_info: dict[str, Any], C: Any) -> dict[str, Any]:
    """Beat 6B (`f1237..1440`): boots Z=0, -22 deg 3/4 backpack silhouette, f1350 pain-blink+spasm -> f1380 sag -> f1440 eye-roll."""
    rig, body, tf = hero_info["rig"], hero_info["body"], int(C.TOTAL_FRAMES)
    parts = hero_info.get("parts") or {}
    shirt = parts.get("shirt") or next((o for o in rig.children_recursive if o.type == "MESH" and "shirt" in o.name.lower() and "pocket" not in o.name.lower()), body)
    boots = parts.get("boots") or next((o for o in rig.children_recursive if o.type == "MESH" and "boot" in o.name.lower()), None)
    base_pos, dy_step = tuple(hero_info["pose_info"]["base_pos"]), 0.390
    _clear_keys_from(rig, 1237)
    if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, 1237)
    scene.frame_set(1234); bpy.context.view_layer.update()
    rig.keyframe_insert("location", frame=1236)
    rig.rotation_mode, rig.rotation_euler = "XYZ", Euler((0.0, 0.0, 0.0), "XYZ")
    rig.keyframe_insert("rotation_euler", frame=1); rig.keyframe_insert("rotation_euler", frame=1236)
    pq: dict[str, Quaternion] = {}
    def _boot_min_z() -> float:
        if boots is None or boots.type != "MESH": return float(rig.location.z)
        ev = boots.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
        mz = min((ev.matrix_world @ v.co).z for v in me.vertices) if len(me.vertices) else float(rig.location.z)
        ev.to_mesh_clear(); return float(mz)

    f_smrk = {"FACS_Smile_Big": 0.44, "FACS_Smirk_Cheeky": 0.50, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowUp_Inner": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_load = {"FACS_BrowFurrow": 0.54, "FACS_LipPress": 0.52, "FACS_NeckTension": 0.66, "FACS_NostrilFlare": 0.40, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_CheekSquint_L": 0.08, "FACS_CheekSquint_R": 0.08}
    f_crk = {"FACS_BrowFurrow": 0.84, "FACS_BrowUp_Inner": 0.76, "FACS_NoseScrunch": 0.58, "FACS_LipCornerDown": 0.78, "FACS_JawOpen_Gasp": 0.40, "FACS_NeckTension": 0.88, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_CheekSquint_L": 0.20, "FACS_CheekSquint_R": 0.22}
    f_blnk = {**f_crk, "FACS_Blink_Both": 0.95, "FACS_NoseScrunch": 0.82, "FACS_LipCornerDown": 0.90}
    f_wnc2 = {"FACS_BrowFurrow": 0.94, "FACS_BrowUp_Inner": 0.62, "FACS_NoseScrunch": 0.74, "FACS_LipCornerDown": 0.94, "FACS_JawOpen_Gasp": 0.24, "FACS_NeckTension": 0.92, "FACS_NostrilFlare": 0.54, "FACS_EyeWide_L": 0.0, "FACS_EyeWide_R": 0.0, "FACS_CheekSquint_L": 0.34, "FACS_CheekSquint_R": 0.38}
    f_roll = {"FACS_BrowFurrow": 0.48, "FACS_BrowUp_Inner": 0.52, "FACS_BrowUp_Outer": 0.28, "FACS_LipCornerDown": 0.78, "FACS_LipPress": 0.42, "FACS_NeckTension": 0.58, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    # (fr, (dx, dy), lb, spine, neck, head, jaw, (ep, ey), lid, facs, r_back, (cl_l, cl_r))
    b6_seq = (
        (1237, (0.000, dy_step), 0.06, (3.5, 0.0, 1.5), (1.0, 0.0, 2.0), (2.2, -0.6, 12.0), 0.6, (2.2, 4.0), (2.2, 0.0), f_smrk, False, (1.2, 1.2)),
        (1260, (0.000, dy_step), 0.08, (4.2, -0.2, 1.8), (0.8, 0.1, 2.2), (1.8, -0.8, 13.0), 0.8, (2.0, 4.5), (2.2, 0.0), f_smrk, False, (1.4, 1.4)),
        (1266, (0.000, dy_step), 0.10, (5.0, -0.4, 2.0), (0.4, 0.2, 2.2), (1.2, -1.0, 12.8), 1.0, (2.0, 4.5), (2.2, 0.0), f_smrk, False, (1.6, 1.6)),
        (1288, (0.002, dy_step + 0.008), 0.22, (10.5, -1.2, 2.4), (-1.8, 0.6, 2.0), (-1.8, -1.4, 11.5), 2.2, (2.2, 4.0), (2.6, 0.4), f_load, False, (2.0, 2.0)),
        (1312, (0.004, dy_step + 0.012), 0.32, (14.5, -2.8, 3.6), (-3.8, 1.0, 2.4), (-4.0, -2.2, 12.5), 4.0, (2.0, 3.8), (2.8, 1.2), f_crk, True, (2.0, 2.4)),
        (1326, (0.005, dy_step + 0.015), 0.36, (16.0, -3.5, 4.2), (-4.4, 1.2, 2.6), (-4.8, -2.8, 13.2), 4.8, (2.0, 3.5), (3.0, 1.5), f_crk, True, (1.8, 2.6)),
        (1344, (0.006, dy_step + 0.016), 0.40, (17.5, -6.2, 5.4), (-5.0, 2.0, 2.0), (-7.6, +3.0, 9.5), 4.2, (1.8, 2.5), (4.2, 1.8), f_crk, True, (0.5, 6.2)),
        (1350, (0.006, dy_step + 0.016), 0.44, (19.0, -9.2, 7.0), (-5.8, 3.0, 1.4), (-10.8, +7.6, 6.2), 3.4, (1.8, 2.0), (13.6, 2.2), f_blnk, True, (-1.2, 9.6)),
        (1360, (0.007, dy_step + 0.018), 0.50, (22.5, -6.8, 5.2), (-6.2, 2.2, 1.6), (-11.2, -1.8, 10.5), 3.6, (2.2, 3.2), (3.8, 2.2), f_wnc2, True, (1.0, 5.2)),
        (1380, (0.008, dy_step + 0.022), 0.60, (26.8, -4.5, 3.2), (-6.4, 1.4, 1.8), (-11.6, -5.2, 14.8), 3.8, (2.6, 4.2), (4.0, 2.2), f_wnc2, True, (1.8, 2.8)),
        (1410, (0.009, dy_step + 0.024), 0.65, (29.4, -3.8, 2.6), (-3.4, 1.0, 2.4), (1.8, -2.4, 20.2), 2.2, (-9.8, 9.8), (2.2, 0.8), f_roll, True, (1.6, 2.2)),
        (tf, (0.010, dy_step + 0.026), 0.68, (31.0, -3.5, 2.4), (-2.2, 0.8, 2.6), (4.2, -2.0, 22.8), 1.4, (-11.0, 12.2), (2.0, 0.6), f_roll, True, (1.5, 2.0)),
    )
    yaw_6b = math.radians(-22.0)
    for fr, (dx, dy), lb, sp, nk, hd, jaw, (ep, ey), lid, facs, r_back, _cl in b6_seq:
        rig.location = Vector((base_pos[0] + dx, base_pos[1] + dy, 0.0))
        rig.rotation_euler = Euler((0.0, 0.0, yaw_6b), "XYZ")
        for side, sgn in (("L", 1.0), ("R", -1.0)):
            ACT._set_q(rig, f"upperleg01.{side}", -4.0 - 16.0 * lb, 0.0, sgn * (3.0 + 1.8 * lb), fr, pq)
            ACT._set_q(rig, f"lowerleg01.{side}", 7.5 + 32.0 * lb, 0.0, 0.0, fr, pq)
            ACT._set_q(rig, f"foot.{side}", -3.5 - 16.0 * lb, 0.0, 0.0, fr, pq)
        sx, sy, sz = sp
        for bn, rx, ry, rz in (
            ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28, sy * 0.25, sz * 0.25),
            ("spine03", sx * 0.25, sy * 0.30, sz * 0.30), ("spine02", sx * 0.19, sy * 0.20, sz * 0.20),
            ("neck01", *nk), ("head", *hd), ("jaw", max(0.0, min(14.0, jaw)), 0.0, 0.0),
            ("eye.L", ep, 0.0, ey - 0.8), ("eye.R", ep, 0.0, ey + 0.8),
            ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0),
            ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
        ):
            ACT._set_q(rig, bn, rx, ry, rz, fr, pq)
        bpy.context.view_layer.update()
        rig.location.z -= _boot_min_z()
        rig.keyframe_insert("location", frame=fr); rig.keyframe_insert("rotation_euler", frame=fr)
        ACT._apply_hand(rig, "l", "grip", fr); ACT._apply_hand(rig, "r", "grip" if not r_back else "clamp", fr)
        hero_facs.keyframe_facs_values(body, {k: (min(0.10, float(facs.get(k, 0.0))) if "EyeWide" in k else float(facs.get(k, 0.0))) for k in hero_facs.FACS_KEY_NAMES}, fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774, 1236))
    if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    hoist_root = lap_info.get("hoist_pack_root") or bpy.data.objects.get("P13_HoistPack_Root")
    pose_frames = tuple((fr, float(sp[0])) for fr, _, _, sp, *_ in b6_seq)
    pack_fx = FIX.build_fitted_straps_zipper_and_smoke(scene, col, rig, shirt, hoist_root, lap_info, C, pose_frames)
    pack_fx["b6_seq"] = [(fr, r_back, cl) for fr, *_, r_back, cl in b6_seq]

    keep_ik = {rig, hoist_root, bpy.data.objects.get("V4_P13_CanvasStrap_L"), bpy.data.objects.get("V4_P13_CanvasStrap_R")}
    sv_ik = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep_ik and o.type in ("MESH", "CURVES") and not o.hide_viewport]
    for o, _ in sv_ik: o.hide_viewport = True
    try:
        for fr, _dxy, _lb, _sp, _nk, _hd, _j, _e, _ld, _fc, r_back, (cl_l, cl_r) in b6_seq:
            scene.frame_set(fr); bpy.context.view_layer.update()
            rig_mw, r3 = rig.matrix_world.copy(), rig.matrix_world.to_3x3()
            s_l, s_r = _eval_strap_grip("L", 16), _eval_strap_grip("R", 16)
            gl = (s_l + r3 @ Vector((-0.008, -0.010, 0.0))) if s_l is not None else (rig_mw @ Vector((0.130, -0.14, 1.24)))
            pole_l = tuple(gl + r3 @ Vector((0.24, 0.22, -0.14)))
            hf_l = (tuple(r3 @ Vector((-0.92, -0.10, 0.32))), tuple(r3 @ Vector((-0.22, 0.96, 0.14))))
            _ik_to_grip(rig, "L", gl, pole_l, fr, pq, (cl_l, -1.6, -1.6), hf_l)
            if r_back:
                sp4_l = rig.pose.bones["spine04"].head
                gr = rig_mw @ Vector((-0.194, sp4_l.y - 0.125, sp4_l.z - 0.015))
                pole_r = tuple(rig_mw @ Vector((-0.46, sp4_l.y - 0.12, sp4_l.z + 0.04)))
                hf_r = (tuple(r3 @ Vector((0.36, 0.90, -0.22))), tuple(r3 @ Vector((0.92, -0.34, 0.12))))
                _ik_to_grip(rig, "R", gr, pole_r, fr, pq, (cl_r, 2.2 + 0.25 * cl_r, 2.0 + 0.20 * cl_r), hf_r)
            else:
                gr = (s_r + r3 @ Vector((0.008, -0.010, 0.0))) if s_r is not None else (rig_mw @ Vector((-0.130, -0.14, 1.24)))
                pole_r = tuple(gr + r3 @ Vector((-0.24, 0.22, -0.14)))
                hf_r = (tuple(r3 @ Vector((0.92, -0.10, 0.32))), tuple(r3 @ Vector((0.22, 0.96, 0.14))))
                _ik_to_grip(rig, "R", gr, pole_r, fr, pq, (cl_r, 1.6, 1.6), hf_r)
    finally:
        for o, hv in sv_ik: o.hide_viewport = hv
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774, 1236))
    return pack_fx

def _upgrade_hero_and_cinema(scene: Any, col: Any, hero_info: dict[str, Any], C: Any, zip_world: tuple[float, float, float], samples: int = 36) -> dict[str, Any]:
    """Hide hero in Beats 1C/2B/4B/5, apply V4 wardrobe/skin/eyes, Beat 6B Rembrandt & CUDA-safe espresso hair."""
    tf = int(C.TOTAL_FRAMES)
    b1c, b2b, b4b, b5 = (C.BEATS[k] for k in ("1C_LAPTOP2_BATTERY_SLICE", "2B_REWIND_TRACK", "4B_XRAY_FLATTEN", "5_SHELL3_DENT_TRAP"))
    hero_wins = [(1, int(b1c[0]) - 1), (int(b1c[1]) + 1, int(b2b[0]) - 1), (int(b2b[1]) + 1, int(b4b[0]) - 1), (int(b5[1]) + 1, tf)]
    hero_dict = {**dict(hero_info.get("parts") or {}), **hero_info}; rig = hero_dict["rig"]
    ward = V4CHAR.apply_v4_wardrobe_variety(scene, hero_dict, style="tech_hoodie", drenched=False)
    if (rm := bpy.data.materials.get("Mat_P13_CollarRim_Dark")) is not None and rm.node_tree:
        if (rb := next((n for n in rm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None: rb.inputs["Base Color"].default_value = (0.018, 0.020, 0.026, 1.0)
    skin_st = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_dict, drenched=False)
    scene.frame_set(1350); bpy.context.view_layer.update()
    hd_pos = (rig.matrix_world @ rig.pose.bones["head"].head) if "head" in rig.pose.bones else Vector((0.0, 1.52, 1.48))
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, (float(hd_pos.x), float(hd_pos.y), float(hd_pos.z)), key_side=1, char_objs=hero_dict, frame_start=int(C.BEATS["6A_SURVIVE_RELIEF"][0]), frame_end=tf)
    if (v4_cl := bpy.data.objects.get("V4_EyeCatchlight")) is not None: v4_cl.hide_render = v4_cl.hide_viewport = True
    FIX.reaim_beat6b_lights_and_catchlight(scene, rig, C, zip_world)
    micro = V4CHAR.add_v4_living_micro_motion(rig, start_frame=1, end_frame=tf, breath_amp=0.82, intensity=0.82, seed=13)
    SA.set_fcurve_interp(rig, "CONSTANT", frames=(774, 1236))
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="study_noir", samples=int(samples), hero_pos=(0.0, 1.20, 1.32), rim_offset=(1.15, 0.92, 0.88), acc_offset=(-1.35, -0.45, 0.55), rim_scale=1.00, acc_scale=0.75, bokeh_points=None)
    if (v3r := cin.get("v3")) is not None:
        for k, sc_6b in (("rim", 0.34), ("accent", 0.70)):
            if (ob := v3r.get(k)) is not None:
                ob.visible_camera = False; e0 = float(ob.data.energy)
                for fr, en in ((1, e0), (1236, e0), (1237, e0 * sc_6b), (tf, e0 * sc_6b)): ob.data.energy = en; ob.data.keyframe_insert("energy", frame=fr)
                SA.set_fcurve_interp(ob.data, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(ob.data, "CONSTANT", frames=(1236,))
    hair_st = V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_dict, wet=False)
    vis_set = {o for o in ([rig, hero_info.get("body"), hero_info.get("eyes")] + list(rig.children_recursive) + [v for v in (hero_info.get("parts") or {}).values() if isinstance(v, bpy.types.Object)] + list((hero_info.get("parts") or {}).get("tear_meniscus") or ())) if o is not None}
    for o in vis_set:
        if any(t in o.name.lower() for t in _PERM_HIDE): o.animation_data_clear(); o.hide_render = o.hide_viewport = True
        else: FIX.set_vis_clean(o, hero_wins, tf)
    dust = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.65, 1.28), bounds=(1.8, 2.4, 1.1), count=96, seed=13, color=(1.0, 0.94, 0.84), emission=0.75, col=col)
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P13_StudioLightShaft", location=(-1.05, 0.62, 1.62), scale=(2.10, 1.35, 1.15), rotation=(0.0, math.radians(32.0), math.radians(12.0)), density=0.0065, color=(1.0, 0.92, 0.80), anisotropy=0.66, col=col)
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    if hasattr(scene, "cycles"): scene.cycles.volume_bounces = max(1, int(scene.cycles.volume_bounces))
    return {"wardrobe": ward, "skin": skin_st, "rembrandt": remb, "micro": micro, "cinema": cin, "hair": hair_st, "dust_count": dust["count"], "light_shaft": shaft.name}

def apply_p13_v4_upgrade(scene: Any, col: Any, C: Any, env_info: dict[str, Any], lap_info: dict[str, Any], gun_info: dict[str, Any], hero_info: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master V4.2 upgrade hook for S3-13 Laptops."""
    _ = env_info
    gun_res, decals_res = _ground_glock_v4(scene, gun_info, C), _wire_2k_decals_and_open_bag(col, lap_info, C)
    pack_fx = _upgrade_beat6b_comedy_ending(scene, col, hero_info, lap_info, C)
    phys_res = _build_v4_physics_shatter_and_smoke(scene, col, lap_info, gun_info, C, pack_fx["zip_world"])
    hero_cin_res = _upgrade_hero_and_cinema(scene, col, hero_info, C, pack_fx["zip_world"], samples=samples)
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V4.2 S3-13 PASS] mount={len(gun_res.get('meshes', ()))} | voronoi={phys_res['voronoi_shards']} | rb={phys_res['rb_items']} | bulge={phys_res['bulge_meshes']} | plumes={len(phys_res['smoke_plumes']) + len(pack_fx['plumes'])} | desk_hid={phys_res['desk_hidden']} | straps={len(pack_fx['straps'])} | decals={decals_res['hero_wired']} | hair_cuda={hero_cin_res['hair']}", flush=True)
    return {"gun": gun_res, "decals": decals_res, "pack_fx": pack_fx, "physics": phys_res, "hero_cinema": hero_cin_res}
