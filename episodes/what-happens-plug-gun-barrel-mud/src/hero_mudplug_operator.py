"""hero_mudplug_operator.py — Pre-Baked Photoreal MPFB2 Range Operator Behind Ballistic Shield (S2-30, <= 220 lines).

Loads clean pre-baked native `assets/operator_mpfb.blend` via `bpy.data.libraries.load` (100% SageMaker GPU Docker
compatible — ZERO runtime `mpfb` addon!), applies warm AgX skin grading, fitted 2K PBR range shirt/jeans/boots,
sculpted ballistic safety glasses + over-ear tactical hearing protection, and natural startled recoil acting.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_mudplug_operator_gear as GEAR
import mpfb_characters as mc
import mudplug_contract as C
import studio_animation as SA
import studio_rig_ik as rig_ik

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
OPERATOR_BLEND = ASSETS_DIR / "operator_mpfb.blend"
# MPFB2 spawns facing -Y; +46 deg yaw turns operator into a clean 3/4 view toward rifle (+X) AND open to camera (-Y)!
OPERATOR_YAW_DEG = 46.0
OPERATOR_SCALE = 1.035


def _load_prebaked_mpfb(col: Any) -> tuple[Any, Any, dict[str, Any]]:
    """Append pre-baked MPFB2 operator rig & meshes from `assets/operator_mpfb.blend`."""
    if not OPERATOR_BLEND.is_file():
        raise FileNotFoundError(f"Missing pre-baked MPFB2 operator blend: {OPERATOR_BLEND}")
    with bpy.data.libraries.load(str(OPERATOR_BLEND), link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
    rig, body, equipped = None, None, {}
    for obj in data_to.objects:
        if obj is None:
            continue
        if col not in obj.users_collection:
            col.objects.link(obj)
        role, slot = obj.get("mpfb_role"), obj.get("mpfb_slot")
        if role == "rig" or (rig is None and obj.type == "ARMATURE"):
            rig = obj
            rig.name = "Hero_Operator_MPFB_Rig"
        elif role == "body" or (body is None and "body" in obj.name.lower() and "." not in obj.name):
            body = obj
            body.name = "Hero_Operator_Body"
        elif slot:
            equipped[str(slot)] = obj
            obj.name = f"Hero_Operator_{slot}"
    if rig is None or body is None:
        raise RuntimeError(f"Pre-baked operator blend `{OPERATOR_BLEND}` missing rig/body")
    return rig, body, equipped


def _ground_rig_to_floor(rig: Any, body: Any, shoes: Any) -> float:
    """Measure exact boot sole world Z and shift rig so boots stand 100% flush on `C.GROUND_Z`."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    target = shoes if shoes is not None else body
    ev = target.evaluated_get(deps)
    me = ev.to_mesh()
    try:
        min_z = min((ev.matrix_world @ v.co).z for v in me.vertices)
    finally:
        ev.to_mesh_clear()
    dz = C.GROUND_Z - min_z
    rig.location.z += dz
    return float(rig.location.z)


def _apply_lanyard_grip_fists(rig: Any, frame: int) -> None:
    """Firm anatomical closed-fist grip on both hands holding the taut firing lanyard & T-handle."""
    for side in ("L", "R"):
        has_f5 = f"finger5-1.{side}" in rig.pose.bones
        digits = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)
        for d_idx, curl in zip(digits, (64.0, 68.0, 72.0, 76.0)):
            for seg, mult in ((1, 0.85), (2, 1.05), (3, 0.72)):
                pb = rig.pose.bones.get(f"finger{d_idx}-{seg}.{side}")
                if pb is not None:
                    pb.rotation_mode = "XYZ"
                    pb.rotation_euler = Euler((math.radians(curl * mult), 0.0, 0.0), "XYZ")
                    pb.keyframe_insert("rotation_euler", frame=frame)
        for bname, deg in ((f"finger1-1.{side}", 24.0), (f"finger1-2.{side}", 44.0), (f"finger1-3.{side}", 40.0), (f"thumb02.{side}", 42.0), (f"thumb03.{side}", 44.0)):
            pb = rig.pose.bones.get(bname)
            if pb is not None:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(deg), 0.0, 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=frame)


def _pose_operator_frame(rig: Any, f: int, base_z: float) -> None:
    """Crouched/braced 3/4 stance gripping & pulling taut lanyard at waist height (ZERO hand blocking face!)."""
    t = (f - 1) / float(C.FPS)
    f_st = float(C.EV["shooter_jump_startle"])
    s_up = C.smoothstep(f_st - 4.0, f_st + 16.0, float(f))
    s_settle = C.smoothstep(f_st + 44.0, float(C.TOTAL_FRAMES), float(f))
    st = s_up * (1.0 - 0.50 * s_settle)
    jmp = C.ballistic_state(float(f))["shooter_jump"]

    ox, oy, _ = C.OPERATOR_POS
    kb = 0.20 + 0.18 * st
    crouch_dz = -0.86 * (1.0 - math.cos(math.radians(20.0 * kb))) + 0.028 * jmp
    # Keep operator >= 0.45m clear behind polycarbonate blast shield plane & steel post
    rig.location = Vector((ox - 0.06 - 0.08 * s_up, oy + 0.02 * s_up, base_z + crouch_dz))
    rig.keyframe_insert("location", frame=f)

    # Athletic crouched/braced contrapposto stance behind clear blast shield
    mc.apply_natural_stance(rig, frame=f, weight_shift=0.14 - 0.34 * st, breath_phase=t * 2.1, knee_bend=kb)

    # Slight braced torso lean -> startled recoil lean back while face & safety glasses stay open to rifle & camera
    lean = C.lerp(2.5, -6.5, st)
    mc.set_bone_char_rot(rig, "spine02", lean * 0.45, 0.0, 2.0 * st, frame=f)
    mc.set_bone_char_rot(rig, "spine01", lean * 0.55, 0.0, 1.5 * st, frame=f)
    mc.set_bone_char_rot(rig, "neck01", -lean * 0.45, 0.0, 2.5 + 2.0 * st, frame=f)
    mc.set_bone_char_rot(rig, "head", -lean * 0.50 - 1.2, 0.8 * st, 4.5 + 2.5 * st, frame=f)

    # Natural two-handed T-handle pull at lower-chest/stomach height (Z ~ 1.07..1.11m, zero elbow twist/pinching!)
    ua_r = (C.lerp(-8.0, -14.0, st), C.lerp(-32.0, -30.0, st), C.lerp(18.0, 22.0, st))
    la_r = (C.lerp(-28.0, -34.0, st), 0.0, C.lerp(10.0, 14.0, st))
    ua_l = (C.lerp(-14.0, -20.0, st), C.lerp(32.0, 30.0, st), C.lerp(-18.0, -22.0, st))
    la_l = (C.lerp(-26.0, -32.0, st), 0.0, C.lerp(-10.0, -14.0, st))
    mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=f)
    mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=f)
    _apply_lanyard_grip_fists(rig, frame=f)

    # Braced intense squinted brow & determined closed mouth (jaw=0.0, furrow=-0.35..-0.47, subtle squint!)
    mc.apply_facial_acting(
        rig, t, frame=f,
        jaw_open_deg=0.0,
        brow_lift=-0.35 - 0.12 * st,
        smile=0.0,
        blink_period=3.1,
        blink_phase=0.65,
        eye_yaw_deg=7.5 + 2.5 * st,
        eye_pitch_deg=-1.5,
    )
    # Subtle braced squint on eyelids & tense set mouth corners (keeps cornea & catchlights cleanly visible!)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        if f"orbicularis04.{side}" in rig.pose.bones:
            mc.set_bone_char_loc(rig, f"orbicularis04.{side}", 0.0, 0.0, 0.0018 + 0.0005 * st, frame=f)
        if f"orbicularis03.{side}" in rig.pose.bones:
            mc.set_bone_char_rot(rig, f"orbicularis03.{side}", 3.5 + 1.5 * st, 0.0, 0.0, frame=f)
        if f"risorius03.{side}" in rig.pose.bones:
            mc.set_bone_char_loc(rig, f"risorius03.{side}", sgn * 0.0012, 0.0006, -0.0008, frame=f)


def _finish_tactical_garment(
    mat: Any, fold_scale: float, r_lo: float, r_hi: float,
    sat_v: float, val_v: float, sheen_w: float, sheen_tint: tuple[float, float, float, float],
    weave_bump: float = 1.25, denim_wear: bool = False,
) -> None:
    """Real 2K fabric weave micro-contrast + boosted weave bump (1.1-1.4) + deep crevice AO + low dark sheen (<=0.16)."""
    import mudplug_mat_vfx as MV
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vec = MV.obj_vec(nt, None)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, True, 0.18
    fold = MV.domain_warp_noise(nt, vec, fold_scale * 0.45, 0.22, fold_scale, detail=6.0, rough=0.62, dist=0.20)
    micro = MV.noise(nt, vec, 95.0, detail=7.0, rough=0.68).outputs["Fac"]
    # Boost existing box-projected 2K displacement/weave bump from cc0_assets cap (0.45) to crisp 1.1-1.4 textile relief
    prev_n, disp_sock = None, None
    if bsdf.inputs["Normal"].is_linked:
        bnode = bsdf.inputs["Normal"].links[0].from_node
        if bnode.type == "BUMP":
            bnode.inputs["Strength"].default_value, bnode.inputs["Distance"].default_value = float(weave_bump), 0.0045
            if bnode.inputs["Height"].is_linked:
                disp_sock = bnode.inputs["Height"].links[0].from_socket
        prev_n = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0])
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
        if abs(sat_v - 1.0) > 1e-3 or abs(val_v - 1.0) > 1e-3:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = sat_v, val_v
            nt.links.new(src, hsv.inputs["Color"]); src = hsv.outputs["Color"]
        if disp_sock is not None:
            # Darken thread valleys & lift thread crests from real 2K disp map so linen/denim weave pops cleanly at 1080p
            w_mul = nt.nodes.new("ShaderNodeMix"); w_mul.data_type, w_mul.blend_type = "RGBA", "MULTIPLY"
            w_mul.inputs[0].default_value = 1.0
            nt.links.new(src, w_mul.inputs[6])
            w_val = MV.map_range(nt, disp_sock, 0.26, 0.64, 0.0, 1.0, "SMOOTHSTEP")
            nt.links.new(MV.mix_n(nt, "RGBA", w_val, (0.56, 0.56, 0.56, 1.0), (1.32, 1.32, 1.32, 1.0)), w_mul.inputs[7])
            src = w_mul.outputs[2]
        if denim_wear:
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
            z_band = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.34, 0.52, 0.0, 1.0, "SMOOTHSTEP"),
                               MV.map_range(nt, sep.outputs["Z"], 0.68, 0.84, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
            front_m = MV.map_range(nt, sep.outputs["Y"], 0.02, -0.07, 0.0, 1.0, "SMOOTHSTEP")
            wear_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", z_band, front_m, clamp=True),
                               MV.map_range(nt, fold, 0.32, 0.78, 0.0, 0.34, "SMOOTHSTEP"), clamp=True)
            src = MV.mix_n(nt, "RGBA", wear_m, (0.01, 0.01, 0.02, 1.0), (0.032, 0.042, 0.058, 1.0), a_sock=src)
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.16, 1.0, "SMOOTHSTEP"), (0.003, 0.004, 0.004, 1.0), (1.0, 1.0, 1.0, 1.0), b_sock=src), bc)
    for lk in list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
    r_mix = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=fold, b_sock=(disp_sock if disp_sock is not None else micro))
    nt.links.new(MV.map_range(nt, r_mix, 0.22, 0.78, r_hi, r_lo), bsdf.inputs["Roughness"])
    MV.add_bump(nt, fold, bsdf, 0.48, 0.0042, prev_n)
    MV.set_bsdf(bsdf, ((("Sheen Weight", "Sheen"), min(0.16, sheen_w)), (("Sheen Roughness",), 0.64), (("Sheen Tint",), sheen_tint)))


def _finish_leather_boots(mat: Any) -> None:
    """Matte worn dark-brown scuffed leather PBR (Rough 0.52..0.70) + distinct matte charcoal treaded rubber sole."""
    import mudplug_mat_vfx as MV
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vec = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    upper_m = MV.map_range(nt, sep.outputs["Z"], 0.024, 0.032, 0.0, 1.0, "SMOOTHSTEP")
    scuff = MV.noise(nt, vec, 68.0, detail=8.0, rough=0.72).outputs["Fac"]
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.18, 1.65
        nt.links.new(src, hsv.inputs["Color"])
        nt.links.new(MV.mix_n(nt, "RGBA", upper_m, (0.010, 0.011, 0.012, 1.0), (0.04, 0.024, 0.014, 1.0), b_sock=hsv.outputs["Color"]), bc)
    r_in = bsdf.inputs["Roughness"]
    r_src = r_in.links[0].from_socket if r_in.is_linked else scuff
    if r_in.is_linked: nt.links.remove(r_in.links[0])
    r_upper = MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=r_src, b_sock=scuff), 0.18, 0.84, 0.52, 0.70, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", upper_m, 0.88, 0.60, b_sock=r_upper), r_in)
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    if prev_n: nt.links.remove(bsdf.inputs["Normal"].links[0])
    MV.add_bump(nt, scuff, bsdf, 0.52, 0.0018, prev_n)


def build_remote_operator(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lanyard_obj: Any = None) -> dict[str, Any]:
    """Load pre-baked MPFB2 operator, assign real 2K PBR wardrobe, fit PPE at rest, pose crouched lanyard pull & snap cord."""
    env_root = local_roots.get("env")
    rig, body, equipped = _load_prebaked_mpfb(col)
    rig.parent = env_root
    rig.rotation_mode = "XYZ"
    rig.location = Vector((C.OPERATOR_POS[0], C.OPERATOR_POS[1], C.GROUND_Z))
    rig.rotation_euler = Euler((0.0, 0.0, math.radians(OPERATOR_YAW_DEG)), "XYZ")
    rig.scale = Vector((OPERATOR_SCALE, OPERATOR_SCALE, OPERATOR_SCALE))

    _finish_tactical_garment(mats["op_shirt_cloth"], 9.5, 0.82, 0.92, 1.08, 1.00, 0.12, (0.05, 0.07, 0.03, 1.0), weave_bump=1.25, denim_wear=False)
    _finish_tactical_garment(mats["op_pants_denim"], 9.0, 0.84, 0.94, 0.82, 1.28, 0.12, (0.04, 0.06, 0.11, 1.0), weave_bump=1.35, denim_wear=True)
    _finish_leather_boots(mats["op_boots_leather"])

    rig_ik.force_rigify_fk_arms(rig)
    gear_fx = GEAR.apply_range_wardrobe_and_eyes(col, rig, body, equipped, env_root, mats)
    base_z = _ground_rig_to_floor(rig, body, equipped.get("Shoes"))

    # Fit ballistic glasses & over-ear shooting earmuffs in REST pose so head-bone alignment is 100% exact!
    ppe_objs = GEAR.equip_ballistic_glasses_and_earpro(col, rig, mats)

    f_st = C.EV["shooter_jump_startle"]
    kf_list = sorted(set(
        [1, 112, 1327, 1434, f_st - 12, f_st - 4, f_st, f_st + 8, f_st + 16, 1500, f_st + 44, f_st + 72, C.TOTAL_FRAMES]
        + list(range(f_st - 4, min(C.TOTAL_FRAMES, f_st + 64), 6))
    ))
    for fi in kf_list:
        _pose_operator_frame(rig, fi, base_z)
    SA.set_fcurve_interp(rig, interp="BEZIER")

    t_handle = GEAR.attach_lanyard_handle_and_snap(col, rig, lanyard_obj, mats, [112, 1327, 1434, f_st - 4, f_st + 16, 1500, f_st + 44, C.TOTAL_FRAMES])
    ppe_objs.append(t_handle)

    parts = [body] + list(equipped.values()) + ppe_objs
    print(f"[Hero_MudPlug_Operator] Photoreal 2K-PBR MPFB2 operator ({len(parts)} meshes, yaw={OPERATOR_YAW_DEG}deg + PPE + taut lanyard) ready", flush=True)
    return {"root": rig, "armature": rig, "body": body, "equipped": equipped, "ppe": ppe_objs, "gear_fx": gear_fx, "parts": parts}
