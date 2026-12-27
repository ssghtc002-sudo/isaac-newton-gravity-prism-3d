"""p16_v4_upgrade.py — S3-16 Mattresses V4.2 Clean Step-1 Payoff, Horizontal X-Ray Stop, Zero Stray Debris & Lighting (<= 350L)."""
from __future__ import annotations
from contextlib import contextmanager
import math, os, sys
from pathlib import Path
from typing import Any, Iterator
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p16_bedroom_env as BENV, p16_hero_acting as ACT, p16_v3_lookdev as V3P16  # noqa: E402
import studio_animation as SA, studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN  # noqa: E402
import studio_v4_gun_mount as V4GUN, studio_v4_physics as V4PHYS  # noqa: E402
_BK_STEPLADDER_ID, _PH_NIGHTSTAND_ID = "c7797c94-432e-471e-8f6f-acef80096540", "painted_wooden_nightstand"
_LADDER_POS, _LADDER_ROT_Z_DEG, _LADDER_H = (1.50, 0.76, 0.0), -75.0, 1.26
_STEP1_Z, _ANKLE_H = 0.256, 0.094


def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    return col
def _cache_roots() -> tuple[Path, ...]:
    return (Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))), Path("/tmp/studio_cc0_cache"), Path("/mnt/studio_cache/cc0"))
def _hide_perm(obj: Any) -> None:
    if obj is not None: obj.animation_data_clear(); obj.hide_viewport = obj.hide_render = True
def _clear_keys_from(id_block: Any, f_min: int, paths: set[str] | None = None) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if paths is not None and fc.data_path not in paths: continue
            for i in range(len(fc.keyframe_points) - 1, -1, -1):
                if float(fc.keyframe_points[i].co.x) >= float(f_min) - 0.1: fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
            fc.update()
def _set_cut_const(id_block: Any, cut_frame: int) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                if abs(float(kp.co.x) - float(cut_frame)) < 0.25: kp.interpolation = "CONSTANT"
@contextmanager
def _fast_eval_scope(keep_cols: set[str], rig: Any = None) -> Iterator[None]:
    """Exclude non-essential collections & pause child mesh modifiers during bone-only/Bullet evals."""
    excl = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection.name not in keep_cols]
    mods = [(m, m.show_viewport) for o in (rig.children_recursive if rig else ()) for m in getattr(o, "modifiers", ())]
    vis = [(o, o.hide_viewport) for o in (rig.children_recursive if rig else ()) if o.type in ("MESH", "CURVES")]
    try:
        for lc, _ in excl: lc.exclude = True
        for m, _ in mods: m.show_viewport = False
        for o, _ in vis: o.hide_viewport = True
        yield
    finally:
        for o, hv in vis: o.hide_viewport = hv
        for m, sv in mods: m.show_viewport = sv
        for lc, prev in excl: lc.exclude = prev


def _make_debris_mesh(name: str, is_foam: bool, seed: int, mat: Any) -> bpy.types.Mesh:
    bm, rad, ph1, ph2 = bmesh.new(), (0.011 + 0.006 * ((seed * 7) % 5) / 4.0) if is_foam else (0.013 + 0.008 * ((seed * 11) % 5) / 4.0), seed * 1.73, seed * 2.41
    for v in bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)["verts"]:
        w = 0.58 + 0.42 * abs(math.sin(3.1 * v.co.x + 2.5 * v.co.y + ph1) * math.cos(2.9 * v.co.z - 2.2 * v.co.x + ph2))
        v.co = Vector((v.co.x * rad * w * (1.25 if is_foam else 1.15), v.co.y * rad * w, v.co.z * rad * w * (0.68 if is_foam else 0.85)))
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(name); me.materials.append(mat)  # Blender 5.3: append materials BEFORE bm.to_mesh()
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); return me


def _make_debris_mat(name: str, is_foam: bool) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, ns, bmp, mix = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeMix"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, mix.data_type, mix.clamp_factor = (72.0 if is_foam else 36.0), 7.0, "RGBA", True
    mix.inputs[6].default_value = (0.32, 0.16, 0.030, 1.0) if is_foam else (0.86, 0.82, 0.75, 1.0)
    mix.inputs[7].default_value = (0.58, 0.36, 0.095, 1.0) if is_foam else (0.97, 0.95, 0.91, 1.0)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value, bsdf.inputs["Roughness"].default_value = (0.72 if is_foam else 0.45), 0.0014, (0.88 if is_foam else 0.95)
    for k, v in (("Sheen Weight", 0.14 if is_foam else 0.72), ("Subsurface Weight", 0.20 if is_foam else 0.32)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mix.inputs[0]), (mix.outputs[2], bsdf.inputs["Base Color"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def _build_m3_twang_coil_and_batting(col: Any, xray: dict[str, Any], m_foam: Any, m_cot: Any, C: Any, tf: int) -> tuple[Any, Any]:
    """Twanging steel catch coil + shredded foam/cotton batting inside Mattress #3 X-ray cavity (0 black void)."""
    stack_root, lens_root = xray.get("stack_root"), xray.get("lens_root")
    m_coil = bpy.data.materials.get("Mat_P16_XRay_HeroClipCoilSteel") or bpy.data.materials.get("Mat_P16_XRay_PocketCoilSteel")
    y_c, zl, f_stp, bm, n_st, n_rg = float(C.Y_BULLET_STOP) + 0.015, float(C.Z_LINE), int(C.EV["bullet_stop"]), bmesh.new(), 96, 10
    pts = [Vector((0.0005 + 0.0105 * math.cos(0.4 + 8.0 * math.pi * (i / n_st)), y_c - 0.020 + 0.042 * (i / n_st), zl + 0.001 + 0.0105 * math.sin(0.4 + 8.0 * math.pi * (i / n_st)))) for i in range(n_st + 1)]
    rings = []
    for i, p in enumerate(pts):
        tan = (pts[min(n_st, i + 1)] - pts[max(0, i - 1)]).normalized()
        bn = tan.cross(Vector((0.0, 1.0, 0.0)) if abs(tan.y) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized(); nm = bn.cross(tan).normalized()
        rings.append([bm.verts.new(p + 0.00135 * (math.cos(2.0 * math.pi * k / n_rg) * nm + math.sin(2.0 * math.pi * k / n_rg) * bn)) for k in range(n_rg)])
    for i in range(n_st):
        for k in range(n_rg): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % n_rg], rings[i][(k + 1) % n_rg])).smooth = True
    me = bpy.data.meshes.new("Mesh_V4_P16_M3CatchCoil")
    if m_coil is not None: me.materials.append(m_coil)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    coil = bpy.data.objects.new("V4_P16_M3CatchCoil", me); coil.parent, coil.visible_shadow = stack_root, False; col.objects.link(coil)
    coil.shape_key_add(name="Basis", from_mix=False); sk = coil.shape_key_add(name="CoilTwang", from_mix=False)
    for idx, v in enumerate(coil.data.vertices):
        w = math.exp(-((v.co.y - y_c) / 0.014) ** 2); sk.data[idx].co = Vector((v.co.x - 0.0016 * w, v.co.y + 0.0058 * w, v.co.z + 0.0036 * w))
    for fr in sorted(set([918, f_stp - 2] + list(range(f_stp, 1175, 2)) + [1175])):
        dt = float(fr - f_stp); sk.value = 0.0 if dt < 0.0 else max(-0.45, min(1.0, 0.85 * math.exp(-dt * 0.09) * math.sin(dt * 0.95) + 0.35 * SA.smoothstep(0.0, 3.0, dt))); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(coil.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(coil, [(920, 1174)], total_frames=tf)

    bm_b = bmesh.new()
    for k in range(14):
        ang, rr = (2.0 * math.pi * k / 14.0) + 0.22 * math.sin(k * 2.1), 0.0095 + 0.011 * ((k * 5) % 4) / 3.0
        ctr, sz = Vector((0.0015 + 0.0020 * math.cos(k * 1.9), -0.006 + rr * math.cos(ang), rr * math.sin(ang))), 0.0022 + 0.0014 * ((k * 7) % 3) / 2.0
        res = bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=1.0)
        for v in res["verts"]:
            w = 0.56 + 0.44 * abs(math.sin(3.2 * v.co.x + 2.4 * v.co.y + k) * math.cos(2.8 * v.co.z - 2.1 * v.co.x + k * 0.7))
            v.co = ctr + Vector((v.co.x * sz * 0.65 * w, v.co.y * sz * 1.35 * w, v.co.z * sz * 0.95 * w))
        for f in {fc for v in res["verts"] for fc in v.link_faces}: f.smooth, f.material_index = True, (0 if k % 3 == 0 else 1)
    me_b = bpy.data.meshes.new("Mesh_V4_P16_XRayShredBatting"); me_b.materials.append(m_foam); me_b.materials.append(m_cot)
    bm_b.normal_update(); bm_b.to_mesh(me_b); bm_b.free()
    bat = bpy.data.objects.new("V4_P16_XRayShredBatting", me_b); bat.parent, bat.visible_shadow = lens_root, False; col.objects.link(bat)
    SA.keyframe_visibility(bat, [(885, 1174)], total_frames=tf); return coil, bat


def _upgrade_xray_bullet_and_cavity_light(col: Any, gun: dict[str, Any], xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Re-orient tumbled/caught bullet along horizontal shot axis (NOT vertical +Z!) & add coaxial X-ray cavity fill."""
    if (bul := gun.get("bullet") or bpy.data.objects.get("Hero_P16_Bullet")) is not None:
        bul.rotation_mode = "QUATERNION"; f_cc, f_stp = int(C.EV["coil_clip"]), int(C.EV["bullet_stop"]); prev_q, spin, py0 = None, 0.0, float(C.bullet_pos_at(float(f_cc))[1])
        for fr in range(f_cc, 1177, 2):
            py = float(C.bullet_pos_at(float(fr))[1]); spin += (py - py0) * (2.0 * math.pi / 0.14) * (1.0 - 0.85 * SA.smoothstep(924.0, float(f_stp), float(fr))); py0 = py
            ut, us = SA.smoothstep(float(f_cc), 864.0, float(fr)), SA.smoothstep(924.0, float(f_stp), float(fr))
            yaw_z, pitch_x = math.radians(-34.0 * ut - 5.5 * math.sin((fr - 864.0) * 0.045) * (1.0 - us)), math.radians(-16.0 * ut + 3.5 * math.cos((fr - 864.0) * 0.038) * (1.0 - us))
            q = (Matrix.Rotation(yaw_z, 3, "Z") @ Matrix.Rotation(pitch_x, 3, "X") @ Matrix.Rotation(spin, 3, "Y")).to_quaternion()
            if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
            prev_q, bul.rotation_quaternion = q.copy(), q; bul.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(bul, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("rotation_quaternion",))
    lens_root, f0, f1 = xray.get("lens_root"), int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1])
    ld = bpy.data.lights.new("L_V4_P16_XRayCavityFill", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.14, (1.0, 0.92, 0.78), 0.0
    for attr, val in (("spread", math.radians(72.0)), ("diffuse_factor", 1.0), ("specular_factor", 0.10)):
        if hasattr(ld, attr): setattr(ld, attr, val)
    lo = bpy.data.objects.new("L_V4_P16_XRayCavityFill", ld); lo.parent, lo.location = lens_root, Vector((0.18, -0.008, 0.018))
    lo.rotation_euler = (-lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); lo.visible_camera = lo.visible_glossy = False
    if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
    col.objects.link(lo)
    for fr in sorted({1, f0 - 1, f0, f0 + 6, 864, 924, 1152, 1166, 1170, 1174, f1, min(tf, f1 + 1), tf}):
        ld.energy = 1.75 * float(C.xray_weight_at(float(fr))); ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [(f0, f1)], total_frames=tf)
    return {"bullet_reoriented": bul is not None, "cavity_fill": lo.name}


def _upgrade_gun_hands(scene: Any, gun: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Ground GOYAL S MO Glock in CNC Ransom-Rest synced to fire frames & visibility windows (0 floating gun)."""
    _hide_perm(gun.get("ballistic_rest") or bpy.data.objects.get("Prop_P16_BallisticRest"))
    gun_root = gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")
    res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="hands", glove_style="bare_casual", hide_after_frame=int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    vis_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
    for ob in res.get("meshes") or (): SA.keyframe_visibility(ob, vis_wins, total_frames=tf)
    if (rl := gun.get("rewind_light") or bpy.data.objects.get("Light_P16_RewindCyanRim")) is not None and rl.data:
        rl.data.color = (0.96, 0.90, 0.82)
        if rl.data.animation_data and rl.data.animation_data.action:
            for fc in SA.iter_action_fcurves(rl.data.animation_data.action, getattr(rl.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy":
                    for kp in fc.keyframe_points: kp.co.y *= 0.35
    return res


def _upgrade_physics_and_fx(scene: Any, col: Any, env: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Attach colliders, M3 quilted bulge, RigidBody debris (strictly hidden during X-ray f743..1176!), smoke & twang coil."""
    col_rb, passives = _ensure_col(scene, "P16_V4_RigidBodies"), []
    for nm, fric, rest in (("Env_P16_Floor", 0.68, 0.22), ("Env_P16_BedsideRug", 0.85, 0.10), ("Env_P16_WallBack_PosY", 0.70, 0.15)):
        if (ob := bpy.data.objects.get(nm)) is not None: V4PHYS.ensure_passive_collider(ob, friction=fric, restitution=rest, shape="BOX"); passives.append(ob)
    bed_cols = [False, True] + [False] * 18
    for ob in (env.get("bed_frame_objs") or ()):
        if ob.type == "MESH" and any(k in ob.name for k in ("BedDeck", "BedRail", "BedFootboard")):
            if (rb := V4PHYS.ensure_passive_collider(ob, friction=0.65, restitution=0.18, shape="BOX")) is not None: rb.collision_collections = bed_cols; passives.append(ob)
    scene.frame_set(1177); bpy.context.view_layer.update()
    stack_m1, stack_m3 = props.get("stack_m1") or bpy.data.objects.get("P16_Stack_M1"), props.get("stack_m3") or bpy.data.objects.get("P16_Stack_M3")
    if stack_m1 is not None: V4PHYS.add_soft_impact_bulge(stack_m1, (0.0, float(C.Y_STACK_FRONT), float(C.Z_LINE)), (0.0, 1.0, 0.0), 0.14, 0.032, 740, 748, 780, residual=0.55)
    sk_m3 = V4PHYS.add_soft_impact_bulge(stack_m3, (0.0, float(C.Y_STACK_BACK), float(C.Z_LINE)), (0.0, 1.0, 0.0), 0.20, 0.052, 1144, 1162, 1218, residual=0.74) if stack_m3 else None
    if sk_m3 is not None and stack_m3 is not None:
        for fr, val in ((1177, 0.96), (1183, 0.72), (1190, 0.86), (1198, 0.74)): sk_m3.value = val; sk_m3.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(stack_m3.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    m_foam, m_cot = _make_debris_mat("Mat_V4_P16_TornFoam", True), _make_debris_mat("Mat_V4_P16_CottonTuft", False)
    f_meshes, c_meshes = [_make_debris_mesh(f"Mesh_V4_P16_FoamChunk_{i}", True, 11 + i, m_foam) for i in range(4)], [_make_debris_mesh(f"Mesh_V4_P16_CottonChunk_{i}", False, 31 + i, m_cot) for i in range(4)]
    pick = lambda idx, _r: (f_meshes[idx % 4] if (idx % 2 == 0) else c_meshes[idx % 4])
    f_ex, f_stp, f_6a = int(C.EV["mattress1_exit"]), int(C.EV["bullet_stop"]), int(C.BEATS["6A_SURVIVE_RELIEF"][0])
    b1 = V4PHYS.spawn_rigidbody_burst_items(pick, (0.0, float(C.Y_SINGLE_BACK) + 0.028, float(C.Z_LINE)), (0.0, 1.0, 0.10), f_ex, count=22, speed=1.25, spread=0.68, mass=0.014, angular_vel=12.0, restitution=0.20, seed=161, col=col_rb, name_prefix="V4_P16_ExitDebris")
    b3 = V4PHYS.spawn_rigidbody_burst_items(pick, (0.0, float(C.Y_STACK_BACK) - 0.015, float(C.Z_MATTRESS_TOP) - 0.02), (0.0, 0.65, 0.76), f_stp, count=16, speed=1.15, spread=0.65, mass=0.012, angular_vel=11.0, restitution=0.18, seed=163, col=col_rb, name_prefix="V4_P16_CatchDebris")
    vis_paths = {"hide_render", "hide_viewport"}
    for ob, win, ld in [(o, (f_ex, int(C.BEATS["1D_CLEAN_EXIT"][1])), 0.48) for o in b1] + [(o, (f_6a, int(C.BEATS["6A_SURVIVE_RELIEF"][1])), 0.45) for o in b3]:
        _clear_keys_from(ob, 1, paths=vis_paths); SA.keyframe_visibility(ob, [win], total_frames=tf)
        if ob.rigid_body: ob.rigid_body.linear_damping, ob.rigid_body.angular_damping = ld, 0.34
    plumes = [
        V4PHYS.spawn_volumetric_smoke_plume("V4_P16_MuzzleSmoke1", (0.0, float(C.Y_MUZZLE) + 0.025, float(C.Z_LINE)), (0.0, 1.0, 0.16), int(C.EV["shot1_fire"]), 10, 24, scale_end=0.14, color=(0.82, 0.80, 0.76), density=2.2, emission_hot=2.2, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P16_MuzzleSmoke2", (0.0, float(C.Y_MUZZLE) + 0.025, float(C.Z_LINE)), (0.0, 1.0, 0.16), int(C.EV["shot2_fire"]), int(C.EV["shot2_fire"]) + 7, int(C.EV["shot2_fire"]) + 20, scale_end=0.15, color=(0.82, 0.80, 0.76), density=2.0, emission_hot=2.0, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P16_ExitCottonDust", (0.0, float(C.Y_SINGLE_BACK) + 0.03, float(C.Z_LINE)), (0.0, 1.0, 0.12), f_ex, f_ex + 26, int(C.BEATS["1D_CLEAN_EXIT"][1]) - 8, scale_end=0.30, color=(0.95, 0.92, 0.86), density=1.35, emission_hot=0.0, col=col),
        V4PHYS.spawn_volumetric_smoke_plume("V4_P16_CatchFoamDust", (0.0, float(C.Y_STACK_BACK) + 0.02, float(C.Z_LINE) + 0.08), (0.0, 0.85, 0.52), f_stp, 1186, 1242, scale_end=0.28, color=(0.94, 0.88, 0.76), density=1.20, emission_hot=0.0, col=col),
    ]
    _clear_keys_from(plumes[-1], 1, paths=vis_paths); SA.keyframe_visibility(plumes[-1], [(f_6a, 1242)], total_frames=tf)
    twang, shred = _build_m3_twang_coil_and_batting(col, xray, m_foam, m_cot, C, tf)
    for po in passives:
        if po.name not in col_rb.objects: col_rb.objects.link(po)
    try:
        with _fast_eval_scope({col_rb.name, "RigidBodyWorld"}): V4PHYS.bake_v4_physics(scene, frame_start=1, frame_end=tf)
    finally:
        for po in passives:
            if po.name in col_rb.objects: col_rb.objects.unlink(po)
    return {"bulge_m3": bool(sk_m3), "debris_count": len(b1) + len(b3), "plumes": len(plumes), "twang_coil": twang.name, "shred_batting": shred.name}


def _upgrade_stepladder_and_bedroom(col: Any, env: dict[str, Any], props: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Place real BlendKit Stepladder cleanly beside 3-mattress tower (0 bedpost clip), move nightstand & lift plaster walls."""
    swap_f, env_root = int(C.TOWER_SWAP_FRAME), env.get("env_root")
    bk_path = next((r / "blendkit" / f"{_BK_STEPLADDER_ID}.blend" for r in _cache_roots() if (r / "blendkit" / f"{_BK_STEPLADDER_ID}.blend").is_file()), None)
    ladder = cc0_assets.import_3d_asset(bk_path, root_name="V4_P16_BK_Stepladder", collection=col, target_max_dim_m=_LADDER_H, ground_z0=True) if bk_path else cc0_assets.load_blendkit_model(_BK_STEPLADDER_ID, root_name="V4_P16_BK_Stepladder", collection=col, target_max_dim_m=_LADDER_H, ground_z0=True)
    ladder.location, ladder.rotation_mode = Vector(_LADDER_POS), "XYZ"
    for ob in [props.get("ladder"), *(props.get("ladder_parts") or ())]: _hide_perm(ob)
    for fr, rx, ry in ((swap_f, 0.0, 0.0), (1356, 0.0, 0.0), (1364, 0.45, -0.35), (1372, -0.45, 0.35), (1380, 0.35, -0.25), (1390, 0.0, 0.0), (tf, 0.0, 0.0)):
        ladder.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(_LADDER_ROT_Z_DEG)), "XYZ"); ladder.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(ladder, "BEZIER", handle_type="AUTO_CLAMPED")
    for ob in [ladder, *ladder.children_recursive]: SA.keyframe_visibility(ob, [(swap_f, tf)], total_frames=tf)
    ns_gltf = next((fp for r in _cache_roots() if (d := r / "models_ph" / f"{_PH_NIGHTSTAND_ID}_1k").is_dir() for fp in sorted(d.glob("*.gltf")) + sorted(d.glob("*.glb")) if fp.is_file()), None)
    ns = cc0_assets.import_3d_asset(ns_gltf, root_name="V4_P16_PH_NightstandR", collection=col, target_max_dim_m=0.62, ground_z0=True) if ns_gltf else cc0_assets.load_polyhaven_model(_PH_NIGHTSTAND_ID, res="1k", root_name="V4_P16_PH_NightstandR", collection=col, target_max_dim_m=0.62, ground_z0=True)
    if ns is not None: ns.parent, ns.location, ns.rotation_euler = env_root, Vector((1.84, 2.02, 0.0)), Euler((0.0, 0.0, math.radians(-14.0)), "XYZ")
    for m_nm, lo_c, hi_c, ao_lo in (("Mat_P16_WarmPlasterWall", (0.24, 0.20, 0.165, 1.0), (0.33, 0.275, 0.228, 1.0), 0.42), ("Mat_P16_NightCeiling", (0.18, 0.155, 0.135, 1.0), (0.24, 0.205, 0.180, 1.0), 0.42)):
        if (m := bpy.data.materials.get(m_nm)) and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MIX" and not nd.inputs[6].is_linked: nd.inputs[6].default_value, nd.inputs[7].default_value = lo_c, hi_c
                elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Min"].default_value) - 0.26) < 0.05: nd.inputs["To Min"].default_value = ao_lo
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    return {"stepladder": ladder.name, "nightstand": getattr(ns, "name", None)}


def _upgrade_climax_ladder_acting(scene: Any, col: Any, hero: dict[str, Any], env: dict[str, Any], C: Any) -> dict[str, Any]:
    """Replace broken high-climb with clean 30-deg 3/4 Step-1 rise (+0.18m, 0 blur), vertigo downward glance & deadpan look-up."""
    rig, body, swap_f, tf = hero["rig"], hero["body"], int(C.TOWER_SWAP_FRAME), int(C.TOTAL_FRAMES)
    _clear_keys_from(rig, swap_f)
    if body.data.shape_keys: _clear_keys_from(body.data.shape_keys, swap_f)
    for ob_h in (hero.get("parts", {}).get("shirt"), hero.get("parts", {}).get("pockets")):
        if ob_h and ob_h.data.shape_keys and (kb := ob_h.data.shape_keys.key_blocks.get("SeatedHemLift")): ob_h.data.shape_keys.animation_data_clear(); kb.value = 0.0
    rt_b = rig.data.bones.get("root"); root_local = Vector(rt_b.head_local[:]) if rt_b is not None else Vector((0.0, 0.0607, 0.9304))
    crouch_pos = Vector(hero.get("pose_info", {}).get("crouch_pos", (0.0, 0.0, 0.0)))

    a_r_fl = ((0.91, 0.585, 1.374), (1.02, 0.72, 1.28), (2.5, 2.0, 2.0), ((-0.94, 0.34, -0.02), (0.0, 0.0, -1.0)))
    a_l_fl = ((1.41, 0.59, 1.284), (1.38, 0.78, 1.24), (2.5, -2.0, -2.0), ((0.84, 0.54, 0.02), (0.0, 0.0, -1.0)))
    a_r_st = ((0.91, 0.585, 1.374), (1.02, 0.76, 1.36), (2.0, 2.0, 2.0), ((-0.94, 0.34, -0.02), (0.0, 0.0, -1.0)))
    a_l_st = ((1.41, 0.59, 1.284), (1.40, 0.80, 1.34), (2.0, -2.0, -2.0), ((0.84, 0.54, 0.02), (0.0, 0.0, -1.0)))
    leg_r_fl, leg_l_fl = ((1.05, 0.55, _ANKLE_H), (0.92, 0.15, 0.50), 0.0, -20.0), ((1.10, 0.43, _ANKLE_H), (0.97, 0.03, 0.50), 0.0, -20.0)
    leg_l_s1, leg_r_s1 = ((1.21, 0.62, _STEP1_Z + _ANKLE_H), (1.03, 0.22, 0.72), 0.0, -20.0), ((1.18, 0.73, _STEP1_Z + _ANKLE_H), (1.00, 0.33, 0.72), 0.0, -20.0)
    f_idle = {"FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_BrowUp_Inner": 0.22, "FACS_LipPress": 0.20, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_vert = {"FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.80, "FACS_BrowUp_Outer": 0.48, "FACS_LipPress": 0.28, "FACS_NeckTension": 0.42, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_deadp = {"FACS_Smirk_Cheeky": 0.30, "FACS_Smile_Big": 0.14, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.38, "FACS_BrowUp_Outer": 0.30, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    p_fl = dict(pelvis_w=(1.13, 0.66, 0.945), yaw=-20.0, leg_mode="ik", leg_l=leg_l_fl, leg_r=leg_r_fl, spine=(2.0, 0.0, 0.0), neck=(-1.5, 0.0, -3.0), head=(-4.0, 0.5, -6.0), eye_p=-3.0, eye_yaw=-4.0, jaw=0.5, lid=(-1.8, 0.0), arm_l=a_l_fl, arm_r=a_r_fl, hand_l="mattress_flat", hand_r="mattress_flat")
    p_s1 = dict(pelvis_w=(1.16, 0.69, 1.125), yaw=-20.0, leg_mode="ik", leg_l=leg_l_s1, leg_r=leg_r_s1, spine=(2.5, 0.0, 0.0), neck=(-1.0, 0.0, -2.0), head=(-2.0, 0.5, -4.0), eye_p=-1.5, eye_yaw=-2.0, jaw=0.6, lid=(-1.8, 0.0), arm_l=a_l_st, arm_r=a_r_st, hand_l="mattress_flat", hand_r="mattress_flat")
    p_up = {**p_s1, "pelvis_w": (1.16, 0.69, 1.132), "spine": (1.5, -1.0, -2.0), "neck": (-3.0, 0.5, -4.0), "head": (-11.0, 2.5, -8.0), "eye_p": -9.0, "eye_yaw": -6.0, "jaw": 1.2, "lid": (-2.2, 0.0)}
    beats = [
        (1249, f_idle, {**p_fl, "breath": -0.35}), (1264, f_idle, {**p_fl, "head": (-5.0, 0.5, -7.0), "breath": 0.40}),
        (1292, f_idle, {**p_fl, "pelvis_w": (1.145, 0.675, 1.035), "leg_l": leg_l_s1, "spine": (3.5, 0.5, 0.0), "arm_l": a_l_st, "arm_r": a_r_st, "breath": -0.45}),
        (1320, f_idle, {**p_s1, "breath": 0.45}), *ACT._blink(1342, f_idle, {**p_s1, "breath": -0.30}),
        (1355, f_vert, {**p_s1, "spine": (4.5, 0.0, 0.0), "neck": (4.5, 0.5, 2.0), "head": (12.0, 1.5, 5.0), "eye_p": 9.5, "eye_yaw": 3.5, "jaw": 1.6, "lid": (-3.8, 0.0), "breath": -0.55}),
        (1374, f_vert, {**p_s1, "spine": (5.2, 0.5, 0.0), "neck": (5.5, 0.5, 3.0), "head": (15.0, 2.0, 6.0), "eye_p": 11.0, "eye_yaw": 4.0, "jaw": 2.0, "lid": (-4.2, 0.0), "breath": 0.65}),
        (1385, f_vert, {**p_s1, "spine": (5.0, -0.4, 0.0), "neck": (5.0, 0.5, 2.5), "head": (14.0, 1.8, 5.0), "eye_p": 10.5, "eye_yaw": 3.5, "jaw": 1.8, "lid": (-4.0, 0.0), "breath": -0.50}),
        (1404, f_deadp, {**p_up, "breath": 0.45}), (1422, f_deadp, {**p_up, "head": (-10.0, 2.2, -7.0), "breath": -0.40}), (tf, f_deadp, {**p_up, "head": (-11.0, 2.5, -8.0), "breath": 0.35}),
    ]
    # Detach existing action during IK solve so view_layer.update() NEVER snaps rig back to f1248 crouch!
    ad = rig.animation_data; saved_act, saved_slot = (ad.action, getattr(ad, "action_slot", None)) if ad else (None, None)
    solved, tmp_acts = [], []
    with _fast_eval_scope({"P16_Hero_Acting", "P16_Bedroom_Env"}, rig=rig):
        if ad: ad.action = None
        try:
            for pb in rig.pose.bones: pb.rotation_mode, pb.rotation_quaternion, pb.rotation_euler, pb.location = "QUATERNION", Quaternion((1.0, 0.0, 0.0, 0.0)), Euler((0.0, 0.0, 0.0), "XYZ"), Vector()
            bpy.context.view_layer.update(); pq: dict[str, Quaternion] = {}
            for fr, facs, kw in beats:
                ACT._key_beat(rig, body, fr, pq, crouch_pos, root_local, facs, kw)
                solved.append((fr, rig.location.copy(), rig.rotation_euler.copy(), {pb.name: (pb.rotation_mode, pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.copy()) for pb in rig.pose.bones}))
                if rig.animation_data and rig.animation_data.action not in (None, saved_act): tmp_acts.append(rig.animation_data.action); rig.animation_data.action = None
        finally:
            if ad:
                ad.action = saved_act
                if saved_slot is not None and hasattr(ad, "action_slot"): ad.action_slot = saved_slot
            for ta in set(tmp_acts): bpy.data.actions.remove(ta, do_unlink=True)
        for fr, loc, rot, bpose in solved:
            rig.location, rig.rotation_mode, rig.rotation_euler = loc, "XYZ", rot; rig.keyframe_insert("location", frame=fr); rig.keyframe_insert("rotation_euler", frame=fr)
            for bn, (rm, val) in bpose.items():
                pb = rig.pose.bones[bn]; pb.rotation_mode = rm
                if rm == "QUATERNION": pb.rotation_quaternion = val; pb.keyframe_insert("rotation_quaternion", frame=fr)
                else: pb.rotation_euler = val; pb.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); _set_cut_const(rig, swap_f - 1)
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); _set_cut_const(body.data.shape_keys, swap_f - 1)
        ACT._setup_and_track_catchlight(scene, col, rig, hero.get("eyes"), list((hero.get("parts") or {}).get("tear_meniscus") or ()), env.get("eye_catchlight"), env.get("eye_ll_col"))
    for fr in (swap_f, 1308, 1309, tf): scene.render.motion_blur_shutter = 0.16; scene.render.keyframe_insert("motion_blur_shutter", frame=fr)
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))
    return {"climb_keyframes": len(beats), "step1_rise_m": 0.18, "vertigo_window": (1355, 1385)}
def _upgrade_hero_and_wall_lights(col: Any, env: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Add Beat 1B/1D/3 moonlight+warm body fill (fixes f0356 silhouette), warm twilight wall bounce & re-aim Beat-6 ladder fills."""
    swap_f = int(C.TOWER_SWAP_FRAME)
    moon_f = BENV._add_light("L_V4_P16_HeroMoonFill", col, "AREA", (1.55, 1.48, 1.05), (0.0, 1.34, 0.62), 0.0, (0.62, 0.78, 1.00), 1.35, 1.10, 88.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.22)
    warm_b = BENV._add_light("L_V4_P16_HeroWarmBounce", col, "AREA", (1.05, 1.06, 0.88), (0.0, 1.32, 0.72), 0.0, (1.00, 0.76, 0.48), 1.10, 0.90, 92.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.14)
    wall_b = BENV._add_light("L_V4_P16_TwilightWallBounce", col, "AREA", (0.40, -0.40, 1.55), (-0.20, 2.38, 1.55), 0.0, (1.00, 0.80, 0.58), 2.60, 1.80, 110.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.05)
    for lo, e_hero in ((moon_f, 44.0), (warm_b, 28.0)):
        BENV._kf_energy(lo, ((1, 0.0), (78, 0.0), (79, e_hero), (162, e_hero), (163, 0.0), (336, 0.0), (337, e_hero), (504, e_hero), (505, 0.0), (560, 0.0), (561, e_hero), (672, e_hero), (673, 0.0), (tf, 0.0)))
    BENV._kf_energy(wall_b, ((1, 0.0), (78, 0.0), (79, 36.0), (672, 36.0), (673, 0.0), (1176, 0.0), (1177, 42.0), (tf, 42.0)))
    lmap = env.get("light_map") or {}
    for lk, tgt in (("ladder_fill", (1.18, 0.68, 0.92)), ("floor_bounce", (1.18, 0.66, 0.24)), ("tower_back_rim", (1.12, 0.67, 1.48)), ("tower_crown_rim", (1.12, 0.67, 1.76))):
        if (lo := lmap.get(lk)) is not None: lo.rotation_euler = (Vector(tgt) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if (hr := lmap.get("hair_rim")) is not None:
        hr_rot = (Vector((1.12, 0.67, 1.76)) - Vector((-0.34, 1.78, 2.72))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        for fr in (swap_f, tf): hr.rotation_euler = hr_rot; hr.keyframe_insert("rotation_euler", frame=fr)
    return {"hero_moon_fill": moon_f.name, "hero_warm_bounce": warm_b.name, "wall_bounce": wall_b.name}
def _track_rembrandt_beat6(remb: dict[str, Any], rig: Any, swap_f: int, tf: int) -> None:
    """Track Beat-6 Rembrandt key/fill/rim to live hero head across 6A -> CONSTANT cut -> 6B/6C Step-1 payoff."""
    specs = (("key", Vector((0.92, -0.92, 0.68))), ("fill", Vector((-1.18, -0.82, 0.14))), ("rim", Vector((-0.82, 0.96, 0.56))))
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    with _fast_eval_scope({"P16_Hero_Acting"}, rig=rig):
        for fr in (1177, 1212, swap_f - 1, swap_f, 1264, 1292, 1320, 1355, 1380, 1408, tf):
            bpy.context.scene.frame_set(fr); bpy.context.view_layer.update()
            hp = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((1.12, 0.67, 1.82))
            for k, off in specs:
                if (lo := bpy.data.objects.get(remb[k])) is not None:
                    lo.location, lo.rotation_euler = hp + off, (hp - (hp + off)).to_track_quat("-Z", "Y").to_euler("XYZ")
                    lo.keyframe_insert("location", frame=fr); lo.keyframe_insert("rotation_euler", frame=fr)
    for k, _ in specs:
        if (lo := bpy.data.objects.get(remb[k])) is not None: SA.set_fcurve_interp(lo, "BEZIER", handle_type="AUTO_CLAMPED"); _set_cut_const(lo, swap_f - 1)
    if (dup_cl := bpy.data.objects.get("V4_EyeCatchlight")) is not None and dup_cl.data: dup_cl.data.energy = 0.0; dup_cl.hide_render = dup_cl.hide_viewport = True
def apply_p16_v4_upgrade(scene: Any, env: dict[str, Any], gun: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, v3_prep: dict[str, Any] | None = None, samples: int = 36) -> dict[str, Any]:
    """Master V4.2 upgrade hook for S3-16 Mattresses (Ransom-Rest, X-ray fixes, clean Step-1 payoff, hero fill & cinema)."""
    _ = cam_obj; tf, swap_f, col_v4 = int(C.TOTAL_FRAMES), int(C.TOWER_SWAP_FRAME), _ensure_col(scene, "P16_V4_Upgrade")
    hands_res, phys_res = _upgrade_gun_hands(scene, gun, C, tf), _upgrade_physics_and_fx(scene, col_v4, env, props, xray, C, tf)
    xray_res, room_res = _upgrade_xray_bullet_and_cavity_light(col_v4, gun, xray, C, tf), _upgrade_stepladder_and_bedroom(col_v4, env, props, C, tf)
    climb_res, light_res = _upgrade_climax_ladder_acting(scene, col_v4, hero, env, C), _upgrade_hero_and_wall_lights(col_v4, env, C, tf)
    hero_flat = {**hero, **(hero.get("parts") or {})}
    skin_res, hair_res = V4CHAR.upgrade_v4_photoreal_skin_and_eyes(scene, hero_flat, drenched=False), V4CHAR.lock_v4_cuda_safe_espresso_hair(scene, hero_flat, wet=False)
    ward_res = V4CHAR.apply_v4_wardrobe_variety(scene, hero_flat, style="sleep_henley")
    if not ward_res.get("pockets_visible", True): _hide_perm(hero_flat.get("pockets"))
    remb = V4CHAR.apply_v4_rembrandt_face_lighting(scene, (1.12, 0.67, 1.82), key_side=1, warm_temp=(1.0, 0.86, 0.70), rim_rgb=(0.45, 0.72, 1.0), char_objs=hero_flat, frame_start=1177, frame_end=tf)
    _track_rembrandt_beat6(remb, hero["rig"], swap_f, tf)
    mm1, mm2 = V4CHAR.add_v4_living_micro_motion(hero["rig"], 79, swap_f - 1, breath_amp=0.85, intensity=0.72, seed=16), V4CHAR.add_v4_living_micro_motion(hero["rig"], swap_f, tf, breath_amp=0.80, intensity=0.65, seed=116)
    _set_cut_const(hero["rig"], swap_f - 1)
    if hero["body"].data.shape_keys: _set_cut_const(hero["body"].data.shape_keys, swap_f - 1)
    cin = V4CIN.apply_v4_cinema_polish(scene, preset="twilight_bedroom", samples=int(samples), hero_pos=(0.15, 1.02, 1.48), rim_offset=(-2.25, 0.36, 0.72), acc_offset=(-1.25, -0.46, 0.30), rim_scale=0.85, acc_scale=0.90, bokeh_points=(v3_prep or {}).get("bokeh_points"))
    V3P16.gate_v3_lights(cin["v3"], C)
    dust = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.65, 1.35), bounds=(2.4, 2.2, 1.5), count=96, seed=16, color=(0.96, 0.90, 0.80), emission=0.65, col=col_v4)
    for lay in dust["layers"]: SA.keyframe_visibility(lay, [(1, 742), (1177, tf)], total_frames=tf)
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P16_MoonlightShaftVol", location=(-1.25, 0.82, 1.35), scale=(2.10, 1.35, 1.55), rotation=(0.0, math.radians(-26.0), 0.0), density=0.0075, color=(0.56, 0.74, 1.00), anisotropy=0.66, col=col_v4)
    SA.keyframe_visibility(shaft, [(1, 672), (693, 742), (1177, tf)], total_frames=tf); scene.frame_set(1); bpy.context.view_layer.update()
    return {"hands": len(hands_res.get("meshes") or ()), "physics": phys_res, "xray": xray_res, "room": room_res, "climb": climb_res, "lights": light_res, "skin": skin_res, "hair": hair_res, "wardrobe": ward_res, "rembrandt": remb, "micro_motion": (mm1, mm2), "cinema": cin, "dust": dust["count"], "shaft": shaft.name}
