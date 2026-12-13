"""hero_target_soldier.py — Real MPFB2 Redcoat Soldier, Closed-Loop Dual-Boot Deck Grounding & Shock Recoil Rig (<= 275 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_target_gear as TGEAR
import hero_target_lookdev as TLOOK
import mpfb_characters as mc
import studio_animation as SA
import studio_rig_ik as rig_ik

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None


def _eval_boot_side_min_z(boot_meshes: list[tuple[Any, list[int]]]) -> float | None:
    """Exact evaluated world minimum Z across specified side vertices of shoes + stacked boot soles."""
    deps = bpy.context.evaluated_depsgraph_get()
    best: float | None = None
    for obj, v_idxs in boot_meshes:
        if obj is None or not v_idxs:
            continue
        eo = obj.evaluated_get(deps)
        me = eo.to_mesh()
        if me.vertices:
            mw = eo.matrix_world
            n_v = len(me.vertices)
            zs = [(mw @ me.vertices[i].co).z for i in v_idxs if i < n_v]
            if zs:
                mz = min(zs)
                best = mz if best is None else min(best, mz)
        eo.to_mesh_clear()
    return best


def _load_packed_redcoat_rig(col: Any) -> dict[str, Any]:
    """Append pre-baked MPFB2 Redcoat rig + packed textures from `assets/redcoat_soldier_rig.blend`."""
    blend_path = _ASSETS_DIR / "redcoat_soldier_rig.blend"
    if not blend_path.is_file():
        raise FileNotFoundError(f"Missing baked Redcoat rig: {blend_path}")
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n.startswith("Hero_Target_Redcoat")]
    loaded = [o for o in data_to.objects if o is not None]
    for obj in loaded:
        TGEAR.link_obj(col, obj)
    rig = next((o for o in loaded if o.type == "ARMATURE"), None)
    body = next((o for o in loaded if o.name.startswith("Hero_Target_Redcoat_Body")), None)
    if rig is None or body is None:
        raise RuntimeError(f"Loaded {len(loaded)} objects from {blend_path.name} but missing rig/body")
    equipped = {
        k: h
        for k in ("Eyes", "Eyelashes", "Eyebrows", "Teeth", "Tongue", "Hair", "Pants", "Shirt", "Shoes", "Beard")
        if (h := next((o for o in loaded if o.name.startswith(f"Hero_Target_Redcoat_{k}")), None)) is not None
    }
    return {"rig": rig, "body": body, "equipped": equipped}


def _apply_leg_pose(
    rig: Any, panic: float, imp: float, late_fall: float, pitch_eff: float, f: int | None,
    adj_r: float = 0.0, adj_l: float = 0.0,
) -> None:
    """Apply grounded stagger leg angles with closed-loop grounding offset & flat world-horizontal sole leveling."""
    # Left trailing leg (viewer-right): planted flat on oak deck planks
    ul_l = -4.0 * panic + 10.0 * imp - 22.0 * late_fall - 0.30 * adj_l
    ll_l = max(2.0, 8.0 * panic + 24.0 * imp - 0.85 * adj_l)
    ft_l = -(ul_l + ll_l) + 0.90 * pitch_eff
    mc.set_bone_char_rot(rig, "upperleg01.L", ul_l, 5.0 + 7.0 * imp, 4.0 + 4.0 * imp, frame=f)
    mc.set_bone_char_rot(rig, "lowerleg01.L", ll_l, 0.0, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "foot.L", ft_l, 0.0, 0.0, frame=f)

    # Right leading leg (viewer-left): athletic bend with sole leveled flat onto Z = TARGET_DECK_Z!
    ul_r = -6.0 * panic - 18.0 * imp + 0.85 * adj_r
    ll_r = max(2.0, 12.0 * panic + 28.0 * imp - 0.80 * adj_r)
    ft_r = -(ul_r + ll_r) + 0.90 * pitch_eff
    mc.set_bone_char_rot(rig, "upperleg01.R", ul_r, -(4.0 + 8.0 * imp), -(4.0 + 5.0 * imp), frame=f)
    mc.set_bone_char_rot(rig, "lowerleg01.R", ll_r, 0.0, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "foot.R", ft_r, 0.0, 0.0, frame=f)


def _pose_redcoat_frame(rig: Any, f: int | None, base_loc: Vector, base_rot_z: float, eval_f: float | None = None) -> tuple[float, float, float, float]:
    """Grounded dynamic asymmetric impact recoil: BOTH boots locked to deck planks, twisted C-arch torso, shield/fling arms."""
    ff = float(eval_f if eval_f is not None else (f if f is not None else 1100))
    t = (ff - 1.0) / float(C.FPS)
    rd = C.target_ragdoll_state(ff)
    panic, imp = rd["panic"], rd["impact"]
    breath = math.sin(t * 2.8) * 0.6
    late_fall = C.smoothstep(1244.0, 1266.0, ff)
    pitch_eff = rd["pitch_deg"] * (0.42 + 0.58 * late_fall)
    dz_eff = rd["dz"] * late_fall

    rig.location = base_loc + Vector((rd["dx"] * 0.88, rd["dy"] * 0.6, dz_eff))
    rig.rotation_euler = Euler((math.radians(pitch_eff * 0.12), math.radians(pitch_eff), base_rot_z + math.radians(rd["yaw_deg"] * 0.85)), "XYZ")
    if f is not None:
        rig.keyframe_insert("location", frame=f)
        rig.keyframe_insert("rotation_euler", frame=f)

    # Dynamic twisted C-curve spine recoiling away from the incoming cannonball blast
    for b, w_p, w_i, tw_i in (
        ("spine05", -2.0, -5.0, 4.0), ("spine04", -2.5, -6.5, 5.5), ("spine03", -3.0, -7.5, 6.5),
        ("spine02", -2.5, -6.0, 5.0), ("spine01", -2.0, -4.5, 3.5),
    ):
        mc.set_bone_char_rot(rig, b, w_p * panic + w_i * imp + breath * 0.3, 2.2 * imp, tw_i * imp, frame=f)
    mc.set_bone_char_rot(rig, "neck01", -3.5 * panic - 7.5 * imp, 3.0 * imp, 8.0 * imp, frame=f)
    mc.set_bone_char_rot(rig, "head", -2.5 * panic - 9.0 * imp, 4.0 * imp, 12.0 * imp + 3.0 * panic * math.sin(t * 10.0), frame=f)

    # Clean athletic defensive arms (ZERO torso/waist clipping!)
    ua_r = (C.lerp(8.0, -48.0, panic) - 24.0 * imp, C.lerp(-14.0, 4.0, panic) + 6.0 * imp, C.lerp(4.0, 14.0, panic) + 12.0 * imp)
    la_r = (C.lerp(-14.0, -34.0, panic) - 24.0 * imp, -16.0 * imp, 22.0 * imp)
    ua_l = (C.lerp(8.0, 10.0, panic) + 14.0 * imp, C.lerp(18.0, -20.0, panic) - 18.0 * imp, C.lerp(-4.0, 8.0, panic) + 10.0 * imp)
    la_l = (C.lerp(-14.0, -20.0, panic) - 16.0 * imp, -8.0 * imp, 14.0 * imp)
    mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=f)
    mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=f)
    for su in ("l", "r"):
        mc.apply_hand_gesture(rig, su, "shock" if panic > 0.3 else "relaxed", frame=f)

    _apply_leg_pose(rig, panic, imp, late_fall, pitch_eff, f)

    # Wincing/flinching impact expression
    jaw = min(7.2, 0.6 + 6.8 * panic - 1.2 * imp)
    brow_l = 0.55 * panic * (1.0 - imp) - 0.92 * imp
    mc.apply_facial_acting(
        rig, t, frame=f, jaw_open_deg=jaw, brow_lift=brow_l,
        smile=0.0, blink_period=5.5, blink_phase=0.8, eye_yaw_deg=-10.0 * panic, eye_pitch_deg=3.0 * imp,
    )
    if imp > 0.05:
        mc.set_bone_char_rot(rig, "orbicularis03.L", 14.5 * imp, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, "orbicularis03.R", 18.5 * imp, 0.0, 0.0, frame=f)
        for su, sgn in (("L", 1.0), ("R", -1.0)):
            mc.set_bone_char_loc(rig, f"orbicularis04.{su}", 0.0, 0.0, 0.0022 * imp, frame=f)
            mc.set_bone_char_loc(rig, f"levator05.{su}", sgn * 0.0012 * imp, -0.0010 * imp, 0.0028 * imp, frame=f)
            mc.set_bone_char_loc(rig, f"risorius03.{su}", sgn * 0.0038 * imp, 0.0018 * imp, -0.0014 * imp, frame=f)
    return panic, imp, late_fall, pitch_eff


def _ground_both_boots(
    rig: Any, fi: int, panic: float, imp: float, late_fall: float, pitch_eff: float,
    left_boots: list[tuple[Any, list[int]]], right_boots: list[tuple[Any, list[int]]],
) -> None:
    """Closed-loop dual-boot deck solver: locks BOTH viewer-left (R) and viewer-right (L) boots onto Z = TARGET_DECK_Z."""
    adj_r, adj_l = 0.0, 0.0
    for _ in range(8):
        bpy.context.view_layer.update()
        zl = _eval_boot_side_min_z(left_boots)
        zr = _eval_boot_side_min_z(right_boots)
        if zl is None or zr is None:
            break
        rig.location.z += C.TARGET_DECK_Z - min(zl, zr)
        diff = zr - zl  # Positive -> viewer-left (R) boot is floating higher than L!
        if abs(diff) <= 0.0012:
            break
        if diff > 0.0:
            adj_r = max(-18.0, min(34.0, adj_r + diff * 155.0))
        else:
            adj_l = max(-18.0, min(34.0, adj_l + (-diff) * 155.0))
        _apply_leg_pose(rig, panic, imp, late_fall, pitch_eff, None, adj_r=adj_r, adj_l=adj_l)
    bpy.context.view_layer.update()
    zl = _eval_boot_side_min_z(left_boots)
    zr = _eval_boot_side_min_z(right_boots)
    if zl is not None and zr is not None:
        rig.location.z += C.TARGET_DECK_Z - min(zl, zr)
    _apply_leg_pose(rig, panic, imp, late_fall, pitch_eff, fi, adj_r=adj_r, adj_l=adj_l)
    rig.keyframe_insert("location", frame=fi)


def _area_light(
    name: str, loc: Vector, tgt: Vector, size: float, energy: float,
    col_rgb: tuple[float, float, float], diff: float, spec: float, col: Any, root: Any, vis: tuple[int, int],
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.energy, ld.color = "DISK", size, energy, col_rgb
    if hasattr(ld, "diffuse_factor"):
        ld.diffuse_factor = diff
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = spec
    lo = bpy.data.objects.new(name, ld)
    lo.location, lo.visible_camera = loc, False
    lo.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    TGEAR.link_obj(col, lo, root)
    SA.keyframe_visibility(lo, [vis], total_frames=C.TOTAL_FRAMES)
    return lo


def _enhance_eyes(equipped: dict[str, Any], col: Any, root: Any) -> dict[str, Any]:
    """Shadow-free photoreal eyes, warm ivory sclera (0.95,0.92,0.89), natural catchlight & subtle dark-iron rim."""
    for key in ("Eyes", "Eyelashes", "Eyebrows", "Beard"):
        if equipped.get(key) is not None:
            equipped[key].visible_shadow = False
    for slot in (equipped["Eyes"].material_slots if equipped.get("Eyes") else ()):
        if not slot.material or not slot.material.use_nodes:
            continue
        for n in slot.material.node_tree.nodes:
            if n.type == "GROUP" and "EnhancedEye" in (n.name + n.label) and n.node_tree:
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                for k, v in (
                    ("EyeWhiteColor", (0.95, 0.92, 0.89, 1.0)), ("OuterLayerRoughness", 0.014),
                    ("PupilSize", 0.24), ("InnerLayerRoughness", 0.22), ("Clearcoat", 0.18), ("Clearcoat Roughness", 0.05),
                ):
                    if k in n.inputs:
                        n.inputs[k].default_value = v
                inner_bsdf = n.node_tree.nodes.get("Principled BSDF")
                if inner_bsdf and "Emission Strength" in inner_bsdf.inputs:
                    inner_bsdf.inputs["Emission Strength"].default_value = 0.025
    lo = _area_light("Target_Eye_Catchlight", Vector((C.TARGET_X - 0.55, -0.58, C.BORE_Z + 0.30)), Vector((C.TARGET_X + 0.08, -0.06, C.BORE_Z + 0.06)), 0.42, 54.0, (1.0, 0.96, 0.92), 0.14, 1.65, col, root, (1100, C.TOTAL_FRAMES))
    # Dedicated tight upper-right sky-lit SPOT rim light aimed exclusively at cannonball inside breach (f=1222..1260)
    sd = bpy.data.lights.new("Light_Impact_BallRim", type="SPOT")
    sd.energy, sd.color, sd.shadow_soft_size = 165.0, (0.86, 0.94, 1.0), 0.10
    sd.spot_size, sd.spot_blend = math.radians(26.0), 0.42
    if hasattr(sd, "diffuse_factor"):
        sd.diffuse_factor = 0.30
    if hasattr(sd, "specular_factor"):
        sd.specular_factor = 3.20
    lbo = bpy.data.objects.new("Light_Impact_BallRim", sd)
    s_loc, s_tgt = Vector((C.TARGET_X + 0.36, -0.12, 1.34)), Vector((C.TARGET_X - 0.12, 0.35, 0.76))
    lbo.location, lbo.visible_camera = s_loc, False
    lbo.rotation_euler = (s_tgt - s_loc).to_track_quat("-Z", "Y").to_euler()
    TGEAR.link_obj(col, lbo, root)
    SA.keyframe_visibility(lbo, [(1222, 1260)], total_frames=C.TOTAL_FRAMES)
    return {"catchlight": lo, "ball_rim": lbo}


def build_target_redcoat_soldier(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Spawn enemy warship gun-deck + 2K PBR 1776 crimson wool Redcoat with BOTH boots deck-grounded & 3D hair."""
    import hero_target_deck as TDECK

    env_root = local_roots.get("env")
    deck_info = TDECK.build_enemy_warship_deck(col, mats, env_root)
    res = _load_packed_redcoat_rig(col)
    rig, body, equipped = res["rig"], res["body"], res["equipped"]
    rig.parent = env_root
    rig.location = Vector((C.TARGET_X, C.TARGET_Y, C.TARGET_DECK_Z))
    rig.rotation_euler = Euler((0.0, 0.0, math.radians(-68.0)), "XYZ")
    rig_ik.force_rigify_fk_arms(rig)
    TLOOK.warm_grade_skin(body, env_root, rig=rig)
    rig_ik.apply_underclothes_shrink(body, strength=-0.011)

    # Real 2K woven crimson wool (+ SUBSURF lvl 1 + CoatSoot upper chest/shoulders), oatmeal breeches, boots & 3D hair
    shirt_obj = equipped.get("Shirt")
    TLOOK.assign_pbr_mat(shirt_obj, mats["redcoat_wool"])
    TLOOK.paint_coat_battle_soot(shirt_obj)
    if shirt_obj is not None and hasattr(shirt_obj, "modifiers"):
        sub_c = shirt_obj.modifiers.new("Coat_SmoothSubsurf", type="SUBSURF")
        sub_c.levels, sub_c.render_levels = 1, 1
        if shirt_obj.data.polygons:
            shirt_obj.data.polygons.foreach_set("use_smooth", [True] * len(shirt_obj.data.polygons))
            shirt_obj.data.update()
    TLOOK.assign_pbr_mat(equipped.get("Pants"), mats["redcoat_breeches"])
    TLOOK.assign_pbr_mat(equipped.get("Shoes"), mats["leather_gear"])
    hair3d = TLOOK.upgrade_hair_and_tufts(
        equipped.get("Hair"), equipped.get("Eyebrows"), rig, col, env_root,
        body_obj=body, hair_mat=mats.get("sailor_hair"),
    )

    gaiters, soles = TGEAR.build_rigged_leather_gaiters(col, rig, equipped["Pants"], mats)
    TGEAR.mask_and_shrink_trousers_for_boots(equipped.get("Pants"), body)
    harness, plate = TGEAR.build_fitted_redcoat_harness(col, rig, equipped["Shirt"], mats)

    # Precompute left (x>=0) & right (x<0) boot vertex index lists across Shoes + stacked BootSoles
    shoes_obj = equipped.get("Shoes")
    boot_objs = [o for o in (shoes_obj, soles) if o is not None and hasattr(o, "data")]
    left_boots = [(o, [v.index for v in o.data.vertices if v.co.x >= 0.0]) for o in boot_objs]
    right_boots = [(o, [v.index for v in o.data.vertices if v.co.x < 0.0]) for o in boot_objs]

    # Calibrate horizontal eye alignment + EXACT standing boot sole contact on TARGET_DECK_Z
    base_rot_z = float(rig.rotation_euler.z)
    _pose_redcoat_frame(rig, None, rig.location.copy(), base_rot_z, eval_f=1100.0)
    bpy.context.view_layer.update()
    eye_l, eye_r = _bone_world(rig, "eye.L"), _bone_world(rig, "eye.R")
    if eye_l is not None and eye_r is not None:
        eye_mid = 0.5 * (eye_l + eye_r)
        rig.location.x += C.TARGET_X - eye_mid.x
        rig.location.y += C.TARGET_Y - eye_mid.y
    bpy.context.view_layer.update()
    zl0, zr0 = _eval_boot_side_min_z(left_boots), _eval_boot_side_min_z(right_boots)
    min_z0 = min(z for z in (zl0, zr0) if z is not None) if (zl0 is not None or zr0 is not None) else None
    if min_z0 is not None:
        rig.location.z += C.TARGET_DECK_Z - min_z0
        bpy.context.view_layer.update()
    base_loc = rig.location.copy()
    eye_fx = _enhance_eyes(equipped, col, env_root)

    kfs = sorted(set(range(1100, 1218, 6)) | set(range(1218, 1272, 2)) | {1100, 1120, 1185, 1222, C.TARGET_IMPACT_F, 1236, 1266})
    for fi in kfs:
        panic, imp, late_fall, pitch_eff = _pose_redcoat_frame(rig, fi, base_loc, base_rot_z)
        if fi <= 1246:
            _ground_both_boots(rig, fi, panic, imp, late_fall, pitch_eff, left_boots, right_boots)

    SA.keyframe_visibility(body, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)
    for k, obj in equipped.items():
        if obj is not None and k != "Hair":
            SA.keyframe_visibility(obj, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)

    return {
        "rig": rig, "body": body, "equipped": equipped, "harness": harness, "plate": plate,
        "gaiters": gaiters, "soles": soles, "hair_tufts": hair3d, "base_loc": base_loc, **deck_info, **eye_fx,
    }
