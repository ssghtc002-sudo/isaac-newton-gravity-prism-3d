"""hero_driver_mpfb.py — Real Photoreal MPFB2 Human Driver, Mounted `car_driver_seat.glb` & Hand Choreography (<= 350 lines)."""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C
import cc0_assets as cc0
import hero_driver_wardrobe as W
import mpfb_characters as mc
import studio_animation as SA
import studio_rig_ik as rig_ik

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj is not None and col not in obj.users_collection:
        col.objects.link(obj)
    if obj is not None and parent is not None:
        obj.parent = parent
    return obj


def _bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None


def _parent_to_bone(obj: Any, rig: Any, bone_name: str) -> None:
    if bone_name not in rig.pose.bones:
        obj.parent = rig
        return
    mw, pb = obj.matrix_world.copy(), rig.pose.bones[bone_name]
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone_name
    obj.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.length, 0.0))).inverted()
    obj.matrix_world = mw


def _ensure_mpfb_packs() -> None:
    """Ensure MPFB2 extension & cached MakeHuman packs are installed (local + SageMaker/Colab/Modal)."""
    _hs, _ts, AssetService, _hop = mc.enable_mpfb2()
    if AssetService.list_mhmat_assets("skins") and len(AssetService.list_mhclo_assets("clothes")) >= 8:
        return
    pack_dir = cc0.DEFAULT_CACHE_DIR / "mpfb_packs"
    if pack_dir.is_dir() and list(pack_dir.glob("*.zip")):
        os.environ["MPFB_PACKS_DIR"] = str(pack_dir)
        import install_mpfb_packs  # type: ignore[import-not-found]
        install_mpfb_packs.main()


def _enhance_driver_eyes(equipped: dict[str, Any], rig: Any, col: Any, root: Any) -> dict[str, Any]:
    """Shadow-free photoreal eyes, warm ivory sclera, lower-lid tear meniscus & subtle specular catchlight."""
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
                for k, v in (("OuterLayerRoughness", 0.012), ("PupilSize", 0.24), ("InnerLayerRoughness", 0.22)):
                    if k in n.inputs:
                        n.inputs[k].default_value = v

    tmat = bpy.data.materials.new("Mat_Driver_TearMeniscus"); tmat.use_nodes = True
    nt = tmat.node_tree; nt.nodes.clear()
    out, mix, tr, lp, bsdf = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeBsdfPrincipled"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.98, 0.99, 1.0, 1.0), 0.02, 1.333
    for k, v in (("Transmission Weight", 0.92), ("Specular IOR Level", 0.78)):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"]); nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2]); nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    meniscus: list[Any] = []
    for side in ("R", "L"):
        ec = _bone_world(rig, f"eye.{side}") or Vector((C.DRIVER_EYE_REST[0], -0.030 if side == "R" else 0.030, C.DRIVER_EYE_REST[2]))
        cd = bpy.data.curves.new(f"Hero_Driver_TearMeniscus_{side}", type="CURVE")
        cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", 0.0004, 2
        sp = cd.splines.new("POLY"); sp.points.add(8)
        for i in range(9):
            u = (i / 8.0) * 2.0 - 1.0
            sp.points[i].co = (ec.x + 0.0115 - 0.0022 * u * u, ec.y + u * 0.0115, ec.z - 0.0046 + 0.0018 * u * u, 1.0)
        m_obj = bpy.data.objects.new(f"Hero_Driver_TearMeniscus_{side}", cd)
        m_obj.data.materials.append(tmat); m_obj.visible_shadow = False
        _link(col, m_obj); _parent_to_bone(m_obj, rig, "head"); meniscus.append(m_obj)

    ld = bpy.data.lights.new("Driver_Eye_Catchlight", type="AREA")
    ld.shape, ld.size, ld.energy, ld.color, ld.diffuse_factor, ld.specular_factor = "DISK", 0.42, 48.0, (0.98, 0.96, 0.94), 0.0, 2.0
    lo = bpy.data.objects.new("Driver_Eye_Catchlight", ld)
    loc = Vector((C.DRIVER_EYE_REST[0] + 0.42, -0.54, C.DRIVER_EYE_REST[2] + 0.14))
    lo.location, lo.rotation_euler, lo.visible_camera = loc, (Vector(C.DRIVER_EYE_REST) - loc).to_track_quat("-Z", "Y").to_euler(), False
    _link(col, lo, root)
    return {"meniscus": meniscus, "catchlight": lo}


def _set_finger_curls(rig: Any, side: str, curls: tuple[float, float, float, float, float], wrist_deg: tuple[float, float, float], frame: int) -> None:
    """Pose thumb + 4 fingers with distinct natural MCP/PIP/DIP bend angles + wrist tilt (ZERO splayed mannequin!)."""
    su = side.upper()[0]
    has5 = f"finger5-1.{su}" in rig.pose.bones
    if pb_w := rig.pose.bones.get(f"wrist.{su}"):
        pb_w.rotation_mode = "XYZ"
        pb_w.rotation_euler = Euler(tuple(math.radians(a) for a in wrist_deg), "XYZ")
        pb_w.keyframe_insert("rotation_euler", frame=frame)
    f_map = ((1, curls[0], ((1, 0.45), (2, 0.85), (3, 0.72))), (2, curls[1], ((1, 0.75), (2, 1.15), (3, 0.80))), (3, curls[2], ((1, 0.80), (2, 1.18), (3, 0.82))), (4, curls[3], ((1, 0.85), (2, 1.20), (3, 0.85))), (5, curls[4], ((1, 0.88), (2, 1.22), (3, 0.88)))) if has5 else ((1, curls[1], ((1, 0.75), (2, 1.15), (3, 0.80))), (2, curls[2], ((1, 0.80), (2, 1.18), (3, 0.82))), (3, curls[3], ((1, 0.85), (2, 1.20), (3, 0.85))), (4, curls[4], ((1, 0.88), (2, 1.22), (3, 0.88))))
    for fi, base_deg, segs in f_map:
        for seg, mult in segs:
            if pb := rig.pose.bones.get(f"finger{fi}-{seg}.{su}"):
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(base_deg * mult), 0.0, 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=frame)


def _pose_driver_frame(rig: Any, f: int, prev_quats: dict[str, Any]) -> None:
    """Seated driver: crash jolt, 200mph blast arm blow-back, seatbelt-caught torso lunge into airbag & 4-beat face acting."""
    t, pose = (f - 1) / float(C.FPS), C.dummy_pose_state(float(f))
    lean, hpitch = float(pose["lean_deg"]), float(pose["head_pitch_deg"])
    f_imp, f_stop = C.EV["bumper_barrier_impact"], C.EV["soft_sink_stop"]
    brace = C.smoothstep(f_imp - 12, f_imp + 12, f) * (1.0 - C.smoothstep(f_stop + 20, C.TOTAL_FRAMES, f))
    breath = math.sin(t * 2.2) * 0.45
    # Realistic 3-point seatbelt biomechanics: diagonal belt restrains left shoulder while right shoulder pitches forward (+yaw twist)
    belt_catch = C.smoothstep(1210.0, 1365.0, f) * (1.0 - C.smoothstep(1405.0, f_stop + 14.0, f))

    # Natural parallel legs clear of center console -> both dark boots planted cleanly above cabin floor (Z >= 0.295m) on pedals!
    mc.set_bone_char_rot(rig, "upperleg01.L", -101.0 + 1.8 * brace, -1.2, -2.0, frame=f)
    mc.set_bone_char_rot(rig, "lowerleg01.L", 31.0 - 1.8 * brace, 0.0, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "foot.L", 42.0, 0.0, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "upperleg01.R", -101.5 + 1.8 * brace, 1.0, 1.8, frame=f)
    mc.set_bone_char_rot(rig, "lowerleg01.R", 29.0 - 1.8 * brace, 0.0, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "foot.R", 40.0, 0.0, 0.0, frame=f)

    for b, base_rx, w_lean, w_tw in (
        ("spine05", -7.0, 0.22, 0.0), ("spine04", -4.0, 0.24, 0.18), ("spine03", -2.0, 0.22, 0.34),
        ("spine02", 0.0, 0.17, 0.30), ("spine01", 2.0, 0.15, 0.18),
    ):
        mc.set_bone_char_rot(rig, b, base_rx + lean * w_lean + breath * 0.3, 6.2 * belt_catch * w_tw, -1.8 * belt_catch * w_tw, frame=f)
    mc.set_bone_char_rot(rig, "neck01", 5.0 + hpitch * 0.50, -2.0 * belt_catch, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "head", 3.0 + hpitch * 0.52, -2.2 * belt_catch, math.sin(t * 0.9) * 0.9, frame=f)

    b2_0, b2_1 = C.BEATS["B2_PYROTECHNIC_INFLATOR_CUTAWAY"]
    if b2_0 <= f <= b2_1:
        for su, sgn in (("L", 1.0), ("R", -1.0)):
            mc.set_bone_char_rot(rig, f"clavicle.{su}", -3.0, -sgn * 2.0, -sgn * 5.0, frame=f)
            rig_ik.solve_two_bone_ik_world(rig, f"upperarm01.{su}", f"lowerarm01.{su}", f"wrist.{su}", (-0.32, sgn * 0.26, 0.68), (-0.48, sgn * 0.34, 0.64), (f"upperarm02.{su}", f"lowerarm02.{su}"), prev_quats=prev_quats, frame=f)
            _set_finger_curls(rig, su, (35.0, 60.0, 68.0, 72.0, 76.0), (14.0, 0.0, 0.0), frame=f)
    elif f <= 918:
        # Crisp ~24-28 deg athletic brace gripping steering wheel rim outside bursting bag (knuckles taut at impact!)
        for su, sgn in (("L", 1.0), ("R", -1.0)):
            tgt_w = (-0.004, sgn * 0.194, 0.904)
            pole_w = (-0.25, sgn * 0.30, 0.61)
            mc.set_bone_char_rot(rig, f"clavicle.{su}", -3.5 - 2.0 * brace, sgn * 9.0, -sgn * 19.0, frame=f)
            rig_ik.solve_two_bone_ik_world(rig, f"upperarm01.{su}", f"lowerarm01.{su}", f"wrist.{su}", tgt_w, pole_w, (f"upperarm02.{su}", f"lowerarm02.{su}"), prev_quats=prev_quats, frame=f)
            g = 72.0 + 10.0 * brace
            _set_finger_curls(rig, su, (g * 0.52, g * 0.94, g, g * 1.04, g * 1.06), (0.0, -sgn * 10.0, 0.0), frame=f)
    else:
        # Dynamic 200mph airbag blast blows hands cleanly outward/back -> inertial catch -> relaxed lap rest at 1548!
        p_out = C.smoothstep(918.0, 1110.0, f)
        p_brace = C.smoothstep(1188.0, 1344.0, f)
        p_relax = C.smoothstep(1400.0, f_stop + 10.0, f)
        for su, sgn in (("L", 1.0), ("R", -1.0)):
            asym = 1.0 if su == "R" else -1.0
            mc.set_bone_char_rot(rig, f"clavicle.{su}", -4.0 - 3.5 * p_out + 3.0 * p_relax, -sgn * (4.0 + 4.0 * p_out - 4.0 * p_relax), -sgn * (8.0 + 5.5 * p_out - 6.0 * p_relax), frame=f)
            wx = C.lerp(C.lerp(C.lerp(-0.004, -0.072, p_out), -0.105 + 0.014 * asym, p_brace), -0.255, p_relax)
            wy = sgn * C.lerp(C.lerp(C.lerp(0.194, 0.392, p_out), 0.388, p_brace), 0.215, p_relax)
            wz = C.lerp(C.lerp(C.lerp(0.904, 0.795 - 0.012 * asym, p_out), 0.746, p_brace), 0.625, p_relax)
            pole = (wx - 0.16, sgn * C.lerp(0.46, 0.32, p_relax), wz - 0.14)
            rig_ik.solve_two_bone_ik_world(rig, f"upperarm01.{su}", f"lowerarm01.{su}", f"wrist.{su}", (wx, wy, wz), pole, (f"upperarm02.{su}", f"lowerarm02.{su}"), prev_quats=prev_quats, frame=f)
            c0 = C.lerp(C.lerp(C.lerp(66.0, 26.0, p_out), 44.0, p_brace), 28.0, p_relax) + 2.5 * asym
            w_rot = (C.lerp(C.lerp(-6.0, -14.0, p_out), 6.0, p_brace) + 12.0 * p_relax, sgn * (10.0 * p_out - 6.0 * p_relax), sgn * 8.0 * p_brace)
            _set_finger_curls(rig, su, (c0 * 0.55, c0 * 0.80, c0 * 0.96, c0 * 1.06, c0 * 1.14), w_rot, frame=f)

    # Distinct 4-beat facial acting: 0912 shock-gasp -> 1188 impact wince -> 1344 deep cushioned squeeze -> 1548 relief exhale
    u_br = C.smoothstep(f_imp - 10, f_imp + 14, f)
    u_shock = C.smoothstep(845.0, 912.0, f) * (1.0 - C.smoothstep(1060.0, 1170.0, f))
    u_wince = C.smoothstep(980.0, 1175.0, f) * (1.0 - C.smoothstep(1388.0, 1510.0, f))
    u_shut = C.smoothstep(1230.0, 1332.0, f) * (1.0 - C.smoothstep(1398.0, 1515.0, f))
    u_rel = C.smoothstep(1412.0, 1545.0, f)
    jaw = C.lerp(C.lerp(C.lerp(0.4, 1.8 + 3.4 * u_shock, u_br), 6.0, u_wince), 2.2, u_shut) * (1.0 - u_rel) + 2.6 * u_rel
    brow = C.lerp(C.lerp(C.lerp(0.05, -0.95 + 0.65 * u_shock, u_br), -1.45, u_wince), -1.55, u_shut) * (1.0 - u_rel) + 0.40 * u_rel
    smile = 0.30 * u_rel - 0.24 * u_wince
    mc.apply_facial_acting(rig, t, frame=f, jaw_open_deg=min(6.2, jaw), brow_lift=brow, smile=smile, blink_period=3.6, blink_phase=0.5, eye_yaw_deg=0.0, eye_pitch_deg=-2.0)
    upper_lid = C.lerp(C.lerp(C.lerp(0.0, 8.5 - 5.5 * u_shock, u_br), 16.5, u_wince), 28.0, u_shut) * (1.0 - 0.96 * u_rel)
    lower_lid = C.lerp(C.lerp(C.lerp(0.0, -4.0 + 2.5 * u_shock, u_br), -8.8, u_wince), -13.5, u_shut) * (1.0 - 0.96 * u_rel)
    cheek_up = (5.0 * u_wince + 10.5 * u_shut) * (1.0 - u_rel)
    brow_fur = (-7.5 * u_br - 6.8 * u_wince - 4.5 * u_shut) * (1.0 - u_rel) + 3.5 * u_rel
    for su, sgn in (("L", 1.0), ("R", -1.0)):
        mc.set_bone_char_rot(rig, f"orbicularis03.{su}", upper_lid, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"orbicularis04.{su}", lower_lid, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"oculi01.{su}", brow_fur, 0.0, sgn * 5.0 * u_wince, frame=f)
        mc.set_bone_char_rot(rig, f"levator04.{su}", -cheek_up, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"risorius03.{su}", -4.0 * u_wince + 4.0 * u_rel, sgn * (-7.2 * u_wince + 3.0 * u_rel), 0.0, frame=f)


def _mount_driver_seat(col: Any, mats: dict[str, Any], sled_root: Any) -> Any:
    """Import real `car_driver_seat.glb`, re-shade with dark charcoal bolstered leather & mount in `sled_root`."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / "car_driver_seat.glb"))
    imported = [o for o in bpy.data.objects if o not in before]
    seat_root = _link(col, bpy.data.objects.new("Hero_Driver_Seat_Root", None), sled_root)
    seat_root.location, seat_root.scale = Vector(C.DRIVER_SEAT_POS), (0.88, 0.86, 0.88)
    seat_mesh = None
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True); continue
        _link(col, obj, seat_root)
        if obj.type == "MESH":
            obj.name = "Hero_Car_Driver_Seat"
            for i, slot in enumerate(obj.material_slots):
                slot.material = mats["gloss_bezel_black"] if i == 1 else mats["bucket_seat_leather"]
            seat_mesh = obj
    return seat_mesh


def _load_baked_mpfb_driver(col: Any, blend_path: Path) -> tuple[Any, Any, dict[str, Any]]:
    """Append pre-baked MPFB2 driver rig & meshes (packed textures + AgX shaders) with zero MPFB2 addon."""
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
    rig, body, equipped = None, None, {}
    for obj in data_to.objects:
        if obj is None:
            continue
        _link(col, obj)
        role, slot = obj.get("mpfb_role"), obj.get("mpfb_slot")
        if role == "rig" or (rig is None and obj.type == "ARMATURE"):
            rig = obj
        elif role == "body" or (body is None and obj.name == "Hero_Driver_Body"):
            body = obj
        elif slot:
            equipped[str(slot)] = obj
    if rig is None or body is None:
        raise RuntimeError(f"Baked driver blend `{blend_path}` missing rig/body datablocks")
    print(f"[MPFB2 Baked] Loaded `{blend_path.name}` ({len(equipped)} meshes, rig={rig.name})", flush=True)
    return rig, body, equipped


def build_mpfb_driver_and_seat(col: Any, mats: dict[str, Any], sled_root: Any, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Mount `car_driver_seat.glb` & load pre-baked (or live MPFB2) human driver with load-time AgX wardrobe & seatbelt."""
    seat_mesh = _mount_driver_seat(col, mats, sled_root)
    baked_blend = _ASSETS_DIR / "driver_mpfb.blend"
    if baked_blend.is_file():
        rig, body, equipped = _load_baked_mpfb_driver(col, baked_blend)
        rig.parent = sled_root
    else:
        _ensure_mpfb_packs()
        cfg = {
            "age": 0.42, "gender": 1.0, "muscle": 0.66, "weight": 0.48, "height": 0.52, "target_height_m": 1.68,
            "skin_assets": ["middleage_caucasian_male.mhmat", "middleage_mediterranean_male.mhmat"],
            "hair_assets": ["short04.mhclo", "short01.mhclo"], "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow003.mhclo"],
            "hair_tint_rgb": (0.045, 0.025, 0.015), "hair_tint_fac": 0.85, "hair_roughness": 0.38,
            "iris_major_rgb": (0.12, 0.075, 0.038), "iris_minor_rgb": (0.05, 0.028, 0.014),
            "shirt_assets": ["elvs_male_shirt_untucked_bd1.mhclo", "mindfront_lusekofta.mhclo"],
            "pants_assets": ["punkduck_male_classic_jeans.mhclo", "elvs_jeans_straight_leg.mhclo"],
            "shoe_assets": ["toigo_ankle_boots_male.mhclo", "mindfront_shoes_biker_boots_male.mhclo"],
        }
        res = mc.create_realistic_scientist(name="Hero_MPFB_Driver", floor_z=0.0, start_xy=(-0.44, 0.0), yaw_deg=90.0, cfg=cfg)
        rig, body, equipped = res["rig"], res["body"], res["equipped"]
        body.name = "Hero_Driver_Body"
        for obj in (rig, body, *equipped.values()):
            _link(col, obj)
        rig.parent = sled_root
        rig_ik.force_rigify_fk_arms(rig)

    # ALWAYS enforce AgX warm skin, dark rich brown hair, distinct olive jacket + indigo jeans + dark boots & zero hip/thigh clipping at load time!
    W.apply_driver_wardrobe_and_clipping_fix(body, equipped, sled_root)

    prev_quats: dict[str, Any] = {}
    bpy.context.scene.frame_set(54)
    _pose_driver_frame(rig, 54, prev_quats); bpy.context.view_layer.update()
    eye_l, eye_r = _bone_world(rig, "eye.L"), _bone_world(rig, "eye.R")
    if eye_l is not None and eye_r is not None:
        eye_local = sled_root.matrix_world.inverted() @ (0.5 * (eye_l + eye_r))
        rig.location += Vector(C.DRIVER_EYE_REST) - eye_local; bpy.context.view_layer.update()
    eye_fx = _enhance_driver_eyes(equipped, rig, col, sled_root)
    belt = W.build_locked_seatbelt(col, mats, rig, sled_root, _pose_driver_frame, shirt_obj=equipped.get("Shirt"), pants_obj=equipped.get("Pants"))

    frames = sorted({
        1, 42, 54, 76, 120, 240, 396, 397, 504, 636, 714, 816, 817,
        838, 844, 856, 890, 912, 922, 955, 1020, 1080, 1140, 1188, 1201,
        1230, 1231, 1265, 1300, 1328, 1344, 1360, 1396, 1435, 1490, 1548, 1610, total_frames,
    })
    prev_quats.clear()
    for fi in frames:
        _pose_driver_frame(rig, fi, prev_quats)
    if rig.animation_data and rig.animation_data.action:
        for fc in SA.iter_action_fcurves(rig.animation_data.action, rig.animation_data.action_slot):
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) in C.HARD_CUT_PRE_FRAMES:
                    kp.interpolation = "CONSTANT"
    return {"rig": rig, "dummy_body": body, "dummy_head": equipped.get("Eyes") or body, "equipped": equipped, "seat": seat_mesh, "seatbelt": belt, **eye_fx}
