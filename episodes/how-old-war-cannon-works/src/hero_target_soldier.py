"""hero_target_soldier.py — Real MPFB2 Redcoat Soldier, Deck-Grounded Boots & Shock Recoil Rig (<= 160 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import hero_target_gear as TGEAR
import mpfb_characters as mc
import studio_animation as SA
import studio_rig_ik as rig_ik

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None


def _eval_mesh_min_z(obj: Any) -> float | None:
    deps = bpy.context.evaluated_depsgraph_get()
    eo = obj.evaluated_get(deps)
    me = eo.to_mesh()
    if not me.vertices:
        eo.to_mesh_clear()
        return None
    mw = eo.matrix_world
    min_z = min((mw @ v.co).z for v in me.vertices)
    eo.to_mesh_clear()
    return float(min_z)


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


def _pose_redcoat_frame(rig: Any, f: int | None, base_loc: Vector, base_rot_z: float, eval_f: float | None = None) -> None:
    """Guard stance -> grounded wide-eyed shock recoil -> backward tumble (clean sleeves, grounded boots)."""
    ff = float(eval_f if eval_f is not None else (f if f is not None else 1100))
    t = (ff - 1.0) / float(C.FPS)
    rd = C.target_ragdoll_state(ff)
    panic, imp = rd["panic"], rd["impact"]
    breath = math.sin(t * 2.8) * 0.6

    rig.location = base_loc + Vector((rd["dx"], rd["dy"], rd["dz"]))
    rig.rotation_euler = Euler((math.radians(rd["pitch_deg"] * 0.14), math.radians(rd["pitch_deg"]), base_rot_z + math.radians(rd["yaw_deg"])), "XYZ")
    if f is not None:
        rig.keyframe_insert("location", frame=f)
        rig.keyframe_insert("rotation_euler", frame=f)

    for b, w_p, w_i in (("spine05", -2.0, -5.5), ("spine04", -2.5, -6.0), ("spine03", -3.0, -6.5), ("spine02", -2.5, -5.5), ("spine01", -2.0, -4.5)):
        mc.set_bone_char_rot(rig, b, w_p * panic + w_i * imp + breath * 0.3, 0.0, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "neck01", -4.0 * panic - 8.5 * imp, 0.0, 4.0 * imp, frame=f)
    mc.set_bone_char_rot(rig, "head", -3.0 * panic - 10.0 * imp, 0.0, 10.0 * imp + 4.0 * panic * math.sin(t * 12.0), frame=f)

    flail = math.sin(t * 22.0) * 14.0 * imp
    ua_l = (C.lerp(16.0, -34.0, panic) - 10.0 * imp + flail * 0.3, C.lerp(14.0, 46.0, panic) + 14.0 * imp, C.lerp(-4.0, -8.0, panic))
    la_l = (C.lerp(-22.0, -36.0, panic) + 12.0 * imp, 8.0, -6.0)
    ua_r = (C.lerp(16.0, -14.0, panic) + 14.0 * imp - flail * 0.3, -(C.lerp(14.0, 42.0, panic) + 16.0 * imp), C.lerp(4.0, 8.0, panic))
    la_r = (C.lerp(-22.0, -30.0, panic) + 10.0 * imp, -8.0, 6.0)
    mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=f)
    mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=f)
    for su in ("l", "r"):
        mc.apply_hand_gesture(rig, su, "shock" if panic > 0.3 else "relaxed", frame=f)

    # Planted boots through panic (zero knee-drop sinking), dynamic backward kick after impact
    kick = math.sin(t * 22.0) * 18.0 * imp
    for su, sgn in (("L", 1.0), ("R", -1.0)):
        mc.set_bone_char_rot(rig, f"upperleg01.{su}", -1.5 * panic - 38.0 * imp + sgn * kick, sgn * (4.0 + 12.0 * imp), sgn * 5.0, frame=f)
        mc.set_bone_char_rot(rig, f"lowerleg01.{su}", 3.0 * panic + 32.0 * imp - sgn * kick * 0.5, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"foot.{su}", -1.5 * panic - 12.0 * imp, 0.0, 0.0, frame=f)

    jaw = min(9.6, 0.6 + 9.0 * panic)
    mc.apply_facial_acting(
        rig, t, frame=f, jaw_open_deg=jaw, brow_lift=0.10 + 0.85 * panic,
        smile=0.0, blink_period=5.5, blink_phase=0.8, eye_yaw_deg=-10.0 * panic, eye_pitch_deg=2.0 * imp,
    )
    if panic > 0.15:
        for su in ("L", "R"):
            mc.set_bone_char_rot(rig, f"orbicularis03.{su}", -6.8 * panic, 0.0, 0.0, frame=f)
            mc.set_bone_char_rot(rig, f"orbicularis04.{su}", -2.2 * panic, 0.0, 0.0, frame=f)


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
    """Shadow-free photoreal eyes, warm ivory sclera (0.95,0.92,0.89), natural catchlight & impact rim light."""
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
    lo = _area_light("Target_Eye_Catchlight", Vector((C.TARGET_X - 0.55, -0.58, C.BORE_Z + 0.30)), Vector((C.TARGET_X + 0.08, -0.06, C.BORE_Z + 0.06)), 0.42, 56.0, (1.0, 0.96, 0.92), 0.14, 1.75, col, root, (1100, C.TOTAL_FRAMES))
    lbo = _area_light("Light_Impact_BallRim", Vector((C.TARGET_X - 0.35, 0.55, C.BORE_Z + 0.65)), Vector((C.TARGET_X - 0.10, -0.15, C.BORE_Z + 0.16)), 0.55, 65.0, (1.0, 0.92, 0.78), 0.20, 2.10, col, root, (1215, 1270))
    return {"catchlight": lo, "ball_rim": lbo}


def build_target_redcoat_soldier(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Spawn enemy warship gun-deck + 1776 crimson-scarlet Redcoat with grounded boots, flush cross-belts & gaiters."""
    import hero_target_deck as TDECK

    env_root = local_roots.get("env")
    deck_info = TDECK.build_enemy_warship_deck(col, mats, env_root)
    res = _load_packed_redcoat_rig(col)
    rig, body, equipped = res["rig"], res["body"], res["equipped"]
    rig.parent = env_root
    rig.location = Vector((C.TARGET_X, C.TARGET_Y, C.TARGET_DECK_Z))
    rig.rotation_euler = Euler((0.0, 0.0, math.radians(-68.0)), "XYZ")
    rig_ik.force_rigify_fk_arms(rig)
    TGEAR.warm_grade_skin(body, env_root)
    rig_ik.apply_underclothes_shrink(body, strength=-0.011)

    TGEAR.override_garment_mat(equipped.get("Shirt"), (0.24, 0.015, 0.013), 0.84, 0.45, env_root, spec=0.10, sheen_tint=(0.24, 0.025, 0.020))
    TGEAR.override_garment_mat(equipped.get("Pants"), (0.76, 0.72, 0.62), 0.84, 0.30, env_root, spec=0.12)
    TGEAR.override_garment_mat(equipped.get("Shoes"), (0.020, 0.011, 0.007), 0.40, 0.05, env_root, spec=0.34)
    TGEAR.override_garment_mat(equipped.get("Hair"), (0.028, 0.016, 0.009), 0.64, 0.04, env_root, spec=0.10)
    TGEAR.override_garment_mat(equipped.get("Eyebrows"), (0.022, 0.013, 0.008), 0.70, 0.02, env_root, spec=0.06)
    harness, plate = TGEAR.build_fitted_redcoat_harness(col, rig, equipped["Shirt"], mats)
    gaiters = TGEAR.build_rigged_leather_gaiters(col, rig, equipped["Pants"], mats)

    # Calibrate horizontal eye alignment + EXACT standing boot sole contact on TARGET_DECK_Z (ZERO stale keyframe!)
    base_rot_z = float(rig.rotation_euler.z)
    _pose_redcoat_frame(rig, None, rig.location.copy(), base_rot_z, eval_f=1100.0)
    bpy.context.view_layer.update()
    eye_l, eye_r = _bone_world(rig, "eye.L"), _bone_world(rig, "eye.R")
    if eye_l is not None and eye_r is not None:
        eye_mid = 0.5 * (eye_l + eye_r)
        rig.location.x += C.TARGET_X - eye_mid.x
        rig.location.y += C.TARGET_Y - eye_mid.y
    bpy.context.view_layer.update()
    shoes_obj = equipped.get("Shoes") or body
    sole_z = _eval_mesh_min_z(shoes_obj)
    if sole_z is not None:
        rig.location.z += (C.TARGET_DECK_Z + 0.0005) - sole_z
        bpy.context.view_layer.update()
    base_loc = rig.location.copy()
    eye_fx = _enhance_eyes(equipped, col, env_root)

    kfs = sorted(set(range(1100, 1218, 6)) | set(range(1218, 1272, 2)) | {1100, 1120, 1185, 1222, C.TARGET_IMPACT_F, 1236, 1266})
    for fi in kfs:
        _pose_redcoat_frame(rig, fi, base_loc, base_rot_z)
    for obj in (body, *equipped.values()):
        if obj is not None:
            SA.keyframe_visibility(obj, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)

    return {
        "rig": rig, "body": body, "equipped": equipped, "harness": harness,
        "plate": plate, "gaiters": gaiters, "base_loc": base_loc, **deck_info, **eye_fx,
    }
