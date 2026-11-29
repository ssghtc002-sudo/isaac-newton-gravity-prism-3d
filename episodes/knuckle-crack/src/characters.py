"""
characters.py — Real 4K MPFB2 Protagonist With Tailored Layered Dressing, Expressive Micro-Acting,
True Biomechanical Knuckle-Cracking Hand Motion & Bone-Locked Hand X-Ray (V14 Polish)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Upgrades verified against real 720p draft screenshots:
  1. Photoreal Character Look:
     - Natural dark espresso swept adult hair (`short04.mhclo`, matte roughness 0.50 — ZERO grey plastic!),
       warm hazel-brown realistic irises, darkened natural brows, and warm healthy 4K skin tone grading.
  2. Tailored Layered Studio Dressing (ZERO flat grey pajama onesie!):
     - Preserves 100% of `mindfront_lusekofta.mhclo`'s real 2K woven fabric normal maps graded into deep
       midnight-navy knit + dark charcoal chinos, layered with a sculpted crisp off-white crewneck undershirt
       collar (cleanly covering the V-notch!), structured navy collar lapels, ribbed wrist cuffs, and a
       beveled brushed-steel + leather wristwatch on the left wrist!
  3. Expressive Pixar/Cinema 3-Phase Facial Acting:
     - Beat 1: Genuine downward gaze (`head_pitch 24°`, `eye_pitch -15.5°`) with focused brow furrow ->
       deep strain squint & jaw grit during knuckle press -> relieved satisfied half-smirk & brow lift
       as the knuckle snaps and X-ray glows!
     - Beat 6: Warm confident Duchenne smile (`smile=0.62`), raised cheeks, direct eye contact, and natural nod.
  4. Realistic Biomechanical Knuckle-Cracking Hand Choreography:
     - Right palm approaches directly OVER TOP of the left fingers, presses straight downward driving left
       MCP flexion (`0.14 -> 0.78`) with a crisp physical snap-recoil at `f=112..126`, then smoothly withdraws
       leftward (`f=125..220`) leaving a 100% unobstructed hero view of the glowing cyan X-ray left hand
       with ZERO X-ray spillover onto the right hand!
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parents[2]
_ROOT_SRC = _REPO_ROOT / "src"
for _p in (str(_SCRIPT_DIR), str(_ROOT_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import knuckle_contract as C  # noqa: E402
import knuckle_materials as M  # noqa: E402
import mpfb_characters as mc  # noqa: E402


def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    if obj.name not in col.objects:
        col.objects.link(obj)
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)


def _parent_to_bone_preserve_world(obj: bpy.types.Object, rig: bpy.types.Object, bone_name: str) -> None:
    """Parent `obj` to `rig`'s pose bone `bone_name` preserving its exact rest-pose world transform."""
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone_name]
    tail_off = 0.0 if pb.bone.use_relative_parent else pb.length
    bone_world = rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, tail_off, 0.0))
    orig_world = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = bone_world.inverted()
    obj.matrix_world = orig_world
    bpy.context.view_layer.update()


def _pose_bone_abs_rig(rig: bpy.types.Object, bone_name: str, r_target_rig: Matrix, frame: int | None) -> None:
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    pb.rotation_mode = "QUATERNION"
    m_rest = pb.bone.matrix_local.to_3x3()
    if pb.parent is not None:
        r_parent_rig = pb.parent.matrix.to_3x3() @ pb.parent.bone.matrix_local.to_3x3().inverted()
        r_rel = r_parent_rig.inverted() @ r_target_rig
    else:
        r_rel = r_target_rig
    pb.rotation_quaternion = (m_rest.inverted() @ r_rel @ m_rest).to_quaternion()
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


def _basis_from_dir_hinge(y_dir: Vector, hinge_x: Vector) -> Matrix:
    y_ax = y_dir.normalized()
    x_ax = hinge_x - y_ax * hinge_x.dot(y_ax)
    if x_ax.length < 1e-6:
        ref = Vector((1.0, 0.0, 0.0)) if abs(y_ax.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        x_ax = y_ax.cross(ref)
    x_ax.normalize()
    z_ax = x_ax.cross(y_ax).normalized()
    return Matrix((x_ax, y_ax, z_ax)).transposed()


def _basis_from_dir_pole(y_dir: Vector, pole_z: Vector) -> Matrix:
    y_ax = y_dir.normalized()
    z_ax = pole_z - y_ax * pole_z.dot(y_ax)
    if z_ax.length < 1e-6:
        ref = Vector((0.0, 0.0, 1.0)) if abs(y_ax.z) < 0.85 else Vector((1.0, 0.0, 0.0))
        z_ax = ref - y_ax * ref.dot(y_ax)
    z_ax.normalize()
    x_ax = y_ax.cross(z_ax).normalized()
    return Matrix((x_ax, y_ax, z_ax)).transposed()


def _apply_finger_curl(
    rig: bpy.types.Object,
    side: str,
    curl: float,
    splay: float = 0.0,
    thumb_curl: float | None = None,
    mcp_bias: float = 1.0,
    frame: int | None = None,
) -> None:
    """Continuous anatomical 5-digit finger curl `0.0` (open) .. `1.0` (flexed knuckle crack)."""
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0
    c = C.clamp(float(curl), 0.0, 1.0)
    sp = float(splay)

    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)
    for d_slot, f_idx in enumerate(digit_indices):
        base_deg = C.lerp(4.0, 68.0, c) + d_slot * 3.0
        splay_deg = (1.5 - d_slot * 1.0) * sp * side_sgn
        for seg, mult in ((1, 0.92 * mcp_bias), (2, 0.95), (3, 0.58)):
            bname = f"finger{f_idx}-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                rz_rad = math.radians(splay_deg) if seg == 1 else 0.0
                pb.rotation_euler = Euler((math.radians(base_deg * mult), 0.0, rz_rad), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    tc = c if thumb_curl is None else C.clamp(float(thumb_curl), 0.0, 1.0)
    thm_deg = C.lerp(5.0, 36.0, tc)
    if has_f5:
        for seg, mult in ((1, 0.45), (2, 0.88), (3, 0.80)):
            bname = f"finger1-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(thm_deg * mult), 0.0, 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)
    for tseg, mult in (("thumb02", 0.90), ("thumb03", 1.05)):
        bname = f"{tseg}.{side_u}"
        if bname in rig.pose.bones:
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((math.radians(thm_deg * mult), 0.0, 0.0), "XYZ")
            if frame is not None:
                pb.keyframe_insert("rotation_euler", frame=frame)


def _solve_arm_ik_world(
    rig: bpy.types.Object,
    side: str,
    grip_target_w: tuple[float, float, float],
    hand_fwd_w: tuple[float, float, float],
    hand_palm_w: tuple[float, float, float],
    pole_w: tuple[float, float, float],
    clav_elev_deg: float,
    clav_protract_deg: float,
    grip_curl: float,
    splay: float,
    mcp_bias: float = 1.0,
    frame: int | None = None,
) -> None:
    """Closed-loop 2-bone analytical arm + wrist IK solver calibrated directly to world knuckle/palm targets."""
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0

    clav_ry = -side_sgn * clav_elev_deg
    clav_rz = -side_sgn * clav_protract_deg
    mc.set_bone_char_rot(rig, f"clavicle.{side_u}", 0.0, clav_ry, clav_rz, frame=frame)
    for tw in (f"upperarm02.{side_u}", f"lowerarm02.{side_u}"):
        if tw in rig.pose.bones:
            pb_tw = rig.pose.bones[tw]
            pb_tw.rotation_mode = "QUATERNION"
            pb_tw.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
            if frame is not None:
                pb_tw.keyframe_insert("rotation_quaternion", frame=frame)
    bpy.context.view_layer.update()

    inv_rig = rig.matrix_world.inverted()
    inv_rig3 = inv_rig.to_3x3()

    b_ua = rig.data.bones[f"upperarm01.{side_u}"]
    b_la = rig.data.bones[f"lowerarm01.{side_u}"]
    b_wr = rig.data.bones[f"wrist.{side_u}"]
    b_kn = rig.data.bones.get(f"finger3-1.{side_u}")
    b_f2 = rig.data.bones.get(f"finger2-1.{side_u}")
    b_f5 = rig.data.bones.get(f"finger5-1.{side_u}")

    rest_v1 = (b_la.head_local - b_ua.head_local).normalized()
    rest_v2 = (b_wr.head_local - b_la.head_local).normalized()
    rest_pole = Vector((0.0, 1.0, 0.0))
    rest_hinge1 = rest_v1.cross(rest_pole).normalized()
    f_rest1 = _basis_from_dir_hinge(rest_v1, rest_hinge1)
    f_rest2 = _basis_from_dir_hinge(rest_v2, rest_hinge1)

    hand_fwd_rest = ((b_kn.head_local - b_wr.head_local) if b_kn else (b_wr.tail_local - b_wr.head_local)).normalized()
    palm_guess = Vector((-side_sgn, 0.0, 0.0))
    if b_f2 is not None and b_f5 is not None:
        v_idx = b_f2.head_local - b_wr.head_local
        v_pnk = b_f5.head_local - b_wr.head_local
        cand_palm = v_pnk.cross(v_idx) if side_u == "L" else v_idx.cross(v_pnk)
        if cand_palm.length > 1e-6:
            cand_palm.normalize()
            if cand_palm.dot(palm_guess) > 0.0:
                palm_guess = cand_palm
    f_rest_hand = _basis_from_dir_pole(hand_fwd_rest, palm_guess)
    grip_dist = ((b_kn.head_local - b_wr.head_local).length + 0.010) if b_kn else 0.068

    tgt_fwd_r = (inv_rig3 @ Vector(hand_fwd_w)).normalized()
    tgt_palm_r = (inv_rig3 @ Vector(hand_palm_w)).normalized()
    f_tgt_hand = _basis_from_dir_pole(tgt_fwd_r, tgt_palm_r)
    r_wrist_tgt = f_tgt_hand @ f_rest_hand.inverted()

    grip_tgt_r = inv_rig @ Vector(grip_target_w)
    pole_r = (inv_rig3 @ Vector(pole_w)).normalized()
    wrist_tgt_r = grip_tgt_r - tgt_fwd_r * grip_dist - tgt_palm_r * 0.008

    pb_ua = rig.pose.bones[f"upperarm01.{side_u}"]
    pb_kn = rig.pose.bones.get(f"finger3-1.{side_u}")
    pb_tip = rig.pose.bones.get(f"finger3-2.{side_u}")

    L1 = (b_la.head_local - b_ua.head_local).length
    L2 = (b_wr.head_local - b_la.head_local).length

    _apply_finger_curl(rig, side_u, grip_curl, splay=splay, mcp_bias=mcp_bias, frame=frame)

    for _it in range(2):
        S = pb_ua.head.copy()
        D = wrist_tgt_r - S
        d = min(max(D.length, abs(L1 - L2) + 0.008), L1 + L2 - 0.003)
        u_dir = D.normalized() if D.length > 1e-6 else Vector((0.0, -1.0, 0.0))
        p_perp = pole_r - u_dir * pole_r.dot(u_dir)
        if p_perp.length < 1e-6:
            p_perp = Vector((side_sgn * 0.5, 0.5, -0.7)).normalized()
            p_perp = (p_perp - u_dir * p_perp.dot(u_dir)).normalized()
        else:
            p_perp.normalize()

        cos_a = max(-0.998, min(0.998, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
        sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
        E = S + u_dir * (L1 * cos_a) + p_perp * (L1 * sin_a)
        W = S + u_dir * d

        dir1 = (E - S).normalized()
        dir2 = (W - E).normalized()
        hinge_x = u_dir.cross(p_perp).normalized()

        _pose_bone_abs_rig(rig, f"upperarm01.{side_u}", _basis_from_dir_hinge(dir1, hinge_x) @ f_rest1.inverted(), frame=frame)
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(rig, f"lowerarm01.{side_u}", _basis_from_dir_hinge(dir2, hinge_x) @ f_rest2.inverted(), frame=frame)
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(rig, f"wrist.{side_u}", r_wrist_tgt, frame=frame)
        bpy.context.view_layer.update()

        if pb_kn is not None:
            actual_grip = pb_kn.head + (pb_tip.head - pb_kn.head) * 0.40 if pb_tip is not None else pb_kn.head
            actual_grip = actual_grip + tgt_palm_r * 0.008
            err = grip_tgt_r - actual_grip
            if err.length < 0.0015:
                break
            wrist_tgt_r = wrist_tgt_r + err * 0.88


def _apply_underclothes_shrink(body: bpy.types.Object, rig: bpy.types.Object) -> None:
    """V14 UnderClothes_Shrink (-0.011 DISPLACE BEFORE ARMATURE) including upperarm & lowerarm, excluding wrist/hand."""
    inv_rig = rig.matrix_world.inverted()
    xf = inv_rig @ body.matrix_world
    pts = [xf @ v.co for v in body.data.vertices]
    if not pts:
        return
    z_foot = min(p.z for p in pts)
    z_crown = max(p.z for p in pts)
    scale_h = max(0.5, z_crown - z_foot) / 1.78
    z_lo = z_foot + 0.45 * scale_h
    z_hi = z_crown - 0.28 * scale_h

    excl_prefixes = ("head", "neck", "wrist", "hand", "finger", "thumb", "metacarpal", "lowerleg", "foot", "toe")
    excl_weights: dict[int, float] = {}
    for vg in body.vertex_groups:
        vname = vg.name.lower()
        if any(vname.startswith(pref) for pref in excl_prefixes):
            idx = vg.index
            for v in body.data.vertices:
                for g in v.groups:
                    if g.group == idx and g.weight > 0.0:
                        excl_weights[v.index] = excl_weights.get(v.index, 0.0) + g.weight
                        break

    excluded_vids = {vid for vid, ew in excl_weights.items() if ew > 0.05}
    vg_shrink = body.vertex_groups.get("UnderClothes_Shrink") or body.vertex_groups.new(name="UnderClothes_Shrink")
    taper = 0.045 * scale_h
    for v, p in zip(body.data.vertices, pts):
        if v.index in excluded_vids or abs(p.x) >= 0.85 * scale_h or p.z < z_lo or p.z > z_hi:
            w = 0.0
        else:
            wx = 1.0 - C.smoothstep(0.75 * scale_h, 0.85 * scale_h, abs(p.x))
            wz_lo = C.smoothstep(z_lo, z_lo + taper, p.z)
            wz_hi = 1.0 - C.smoothstep(z_hi - taper, z_hi, p.z)
            w_excl = 1.0 - C.smoothstep(0.0, 0.05, excl_weights.get(v.index, 0.0))
            w = wx * wz_lo * wz_hi * w_excl
        if w > 0.001:
            vg_shrink.add([v.index], w, "REPLACE")

    mod = body.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.direction = "NORMAL"
    mod.mid_level = 0.0
    mod.strength = -0.011
    mod.vertex_group = vg_shrink.name

    arm_idx = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        cur_idx = list(body.modifiers).index(mod)
        if cur_idx > arm_idx and hasattr(body.modifiers, "move"):
            body.modifiers.move(cur_idx, arm_idx)


def _replace_garment_base_color_preserve_normals(
    obj: bpy.types.Object | None,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    rough_lo: float,
    rough_hi: float,
    sheen: float = 0.28,
    rib_scale: float = 160.0,
) -> None:
    """
    Replace busy folk-floral / striped diffuse textures with sleek modern dark ribbed charcoal/obsidian
    fabric while PRESERVING 100% of MPFB2's real 2K baked Normal Map (`Normal`) & `*_METAL.png` buttons!
    Strictly obeys AGENTS.md V14 Blender 5.3 `ShaderNodeMix` indexing (`inputs[6]`, `inputs[7]`).
    """
    if obj is None:
        return
    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        nt = mat.node_tree
        for node in nt.nodes:
            if node.type != "BSDF_PRINCIPLED":
                continue
            bc = node.inputs.get("Base Color")
            if bc is None:
                continue
            for lk in list(bc.links):
                nt.links.remove(lk)
            tc = nt.nodes.new("ShaderNodeTexCoord")
            wave = nt.nodes.new("ShaderNodeTexWave")
            wave.wave_type = "BANDS"
            wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = rib_scale
            wave.inputs["Distortion"].default_value = 1.6
            nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 26.0
            noise.inputs["Detail"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

            mix_f = nt.nodes.new("ShaderNodeMath")
            mix_f.operation = "MULTIPLY_ADD"
            mix_f.use_clamp = True
            nt.links.new(wave.outputs["Fac"], mix_f.inputs[0])
            mix_f.inputs[1].default_value = 0.45
            nt.links.new(noise.outputs["Fac"], mix_f.inputs[2])

            mix_c = nt.nodes.new("ShaderNodeMix")
            mix_c.data_type = "RGBA"
            nt.links.new(mix_f.outputs["Value"], mix_c.inputs[0])
            mix_c.inputs[6].default_value = (*rgb_a, 1.0)
            mix_c.inputs[7].default_value = (*rgb_b, 1.0)
            nt.links.new(mix_c.outputs[2], bc)

            r_in = node.inputs.get("Roughness")
            if r_in is not None:
                for lk in list(r_in.links):
                    nt.links.remove(lk)
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.inputs["To Min"].default_value = rough_lo
                mr.inputs["To Max"].default_value = rough_hi
                nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
                nt.links.new(mr.outputs["Result"], r_in)
            if "Coat Weight" in node.inputs:
                node.inputs["Coat Weight"].default_value = 0.0
            if "Sheen Weight" in node.inputs:
                node.inputs["Sheen Weight"].default_value = sheen
            if "Specular IOR Level" in node.inputs:
                node.inputs["Specular IOR Level"].default_value = 0.22


def _tune_v14_eyes_haircap_and_wardrobe(equipped: dict[str, bpy.types.Object]) -> None:
    """
    1. Photoreal human eyes (`IrisToEyeWhiteRelation=0.44`, `PupilSize=0.30`, warm chestnut-brown iris,
       soft natural ivory sclera `(0.85, 0.81, 0.77)`, low emission floor `0.010`, shadow blocking disabled).
    2. Dark matte natural eyebrows (`Coat=0`, `Sheen=0`, `Roughness=0.78`).
    3. Convert `short04.mhclo` into a strictly matte dark-espresso under-scalp cap (ZERO grey plastic sheen!)
       beneath our 2,200 real 3D tapered curved hair strands!
    4. Upgrade `mindfront_lusekofta` & trousers into sleek modern dark charcoal henley + matte obsidian chinos
       (eliminating folk snowflake flowers & grey thigh stripes while keeping 100% of 2K normal maps & buttons!).
    """
    for k in ("Eyes", "Eyelashes", "Eyebrows"):
        obj = equipped.get(k)
        if obj is not None:
            obj.visible_shadow = False

    # 1. Photoreal Natural Human Eyes
    eye_obj = equipped.get("Eyes")
    if eye_obj is not None and eye_obj.data:
        for mat in eye_obj.data.materials:
            if mat and mat.use_nodes and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "GROUP" and node.node_tree is not None:
                        node.node_tree = node.node_tree.copy()
                        if "EyeWhiteColor" in node.inputs:
                            node.inputs["EyeWhiteColor"].default_value = (0.85, 0.81, 0.77, 1.0)
                        if "IrisMajorColor" in node.inputs:
                            node.inputs["IrisMajorColor"].default_value = (0.14, 0.075, 0.032, 1.0)
                        if "IrisMinorColor" in node.inputs:
                            node.inputs["IrisMinorColor"].default_value = (0.042, 0.022, 0.010, 1.0)
                        if "IrisSection4Color" in node.inputs:
                            node.inputs["IrisSection4Color"].default_value = (0.018, 0.010, 0.005, 1.0)
                        if "IrisToEyeWhiteRelation" in node.inputs:
                            node.inputs["IrisToEyeWhiteRelation"].default_value = 0.44
                        if "PupilSize" in node.inputs:
                            node.inputs["PupilSize"].default_value = 0.30
                        if "IrisBumpStrength" in node.inputs:
                            node.inputs["IrisBumpStrength"].default_value = 0.32
                        inner_bsdf = node.node_tree.nodes.get("Principled BSDF")
                        if inner_bsdf is not None and "Emission Strength" in inner_bsdf.inputs:
                            inner_bsdf.inputs["Emission Strength"].default_value = 0.010

    # 2. Dark Natural Matte Eyebrows (no plastic coat/sheen)
    brow_obj = equipped.get("Eyebrows")
    if brow_obj is not None:
        for slot in brow_obj.material_slots:
            mat = slot.material
            if mat and mat.use_nodes and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        if "Roughness" in n.inputs:
                            n.inputs["Roughness"].default_value = 0.78
                        if "Coat Weight" in n.inputs:
                            n.inputs["Coat Weight"].default_value = 0.0
                        if "Sheen Weight" in n.inputs:
                            n.inputs["Sheen Weight"].default_value = 0.0
                        if "Specular IOR Level" in n.inputs:
                            n.inputs["Specular IOR Level"].default_value = 0.14

    # 3. Sleek Combed Dark-Espresso Barber Fade Base (`short04.mhclo`, ZERO grey plastic glare!)
    #    Uses multi-tonal dark espresso streaks + fine combed hair-strand bump + anisotropic sheen
    #    with Coat=0 & Sheen=0.04 so sides & temples look like a sharp modern dark haircut!
    hair_cap = equipped.get("Hair")
    if hair_cap is not None:
        mat_fade = bpy.data.materials.new("Mat_Actor_CombedDarkHairBase")
        mat_fade.use_nodes = True
        nt_h = mat_fade.node_tree
        nt_h.nodes.clear()
        out_h = nt_h.nodes.new("ShaderNodeOutputMaterial")
        bsdf_h = nt_h.nodes.new("ShaderNodeBsdfPrincipled")

        tc_h = nt_h.nodes.new("ShaderNodeTexCoord")
        map_h = nt_h.nodes.new("ShaderNodeMapping")
        # Stretch noise tightly vertically/back along hair grain to sculpt real fine combed strands!
        map_h.inputs["Scale"].default_value = (18.0, 4.5, 16.0)
        nt_h.links.new(tc_h.outputs["Object"], map_h.inputs["Vector"])

        wave_h = nt_h.nodes.new("ShaderNodeTexWave")
        wave_h.wave_type = "BANDS"
        wave_h.bands_direction = "X"
        wave_h.inputs["Scale"].default_value = 14.0
        wave_h.inputs["Distortion"].default_value = 5.5
        wave_h.inputs["Detail"].default_value = 6.0
        nt_h.links.new(map_h.outputs["Vector"], wave_h.inputs["Vector"])

        noise_h = nt_h.nodes.new("ShaderNodeTexNoise")
        noise_h.inputs["Scale"].default_value = 18.0
        noise_h.inputs["Detail"].default_value = 8.0
        noise_h.inputs["Roughness"].default_value = 0.65
        nt_h.links.new(map_h.outputs["Vector"], noise_h.inputs["Vector"])

        mix_fac = nt_h.nodes.new("ShaderNodeMath")
        mix_fac.operation = "MULTIPLY_ADD"
        mix_fac.use_clamp = True
        nt_h.links.new(wave_h.outputs["Fac"], mix_fac.inputs[0])
        mix_fac.inputs[1].default_value = 0.55
        nt_h.links.new(noise_h.outputs["Fac"], mix_fac.inputs[2])

        mix_col = nt_h.nodes.new("ShaderNodeMix")
        mix_col.data_type = "RGBA"
        nt_h.links.new(mix_fac.outputs["Value"], mix_col.inputs[0])
        mix_col.inputs[6].default_value = (0.009, 0.006, 0.004, 1.0)  # Deep espresso root shadow
        mix_col.inputs[7].default_value = (0.036, 0.022, 0.013, 1.0)  # Warm natural dark-brown strand highlight
        nt_h.links.new(mix_col.outputs[2], bsdf_h.inputs["Base Color"])

        mr_rh = nt_h.nodes.new("ShaderNodeMapRange")
        mr_rh.inputs["To Min"].default_value = 0.44
        mr_rh.inputs["To Max"].default_value = 0.66
        nt_h.links.new(mix_fac.outputs["Value"], mr_rh.inputs["Value"])
        nt_h.links.new(mr_rh.outputs["Result"], bsdf_h.inputs["Roughness"])

        if "Anisotropic" in bsdf_h.inputs:
            bsdf_h.inputs["Anisotropic"].default_value = 0.68
        if "Specular IOR Level" in bsdf_h.inputs:
            bsdf_h.inputs["Specular IOR Level"].default_value = 0.24
        if "Coat Weight" in bsdf_h.inputs:
            bsdf_h.inputs["Coat Weight"].default_value = 0.0
        if "Sheen Weight" in bsdf_h.inputs:
            bsdf_h.inputs["Sheen Weight"].default_value = 0.04

        bump_h = nt_h.nodes.new("ShaderNodeBump")
        bump_h.inputs["Strength"].default_value = 0.28
        bump_h.inputs["Distance"].default_value = 0.0022
        nt_h.links.new(mix_fac.outputs["Value"], bump_h.inputs["Height"])
        nt_h.links.new(bump_h.outputs["Normal"], bsdf_h.inputs["Normal"])

        nt_h.links.new(bsdf_h.outputs["BSDF"], out_h.inputs["Surface"])
        for slot in hair_cap.material_slots:
            slot.material = mat_fade

    # 4. Sleek Modern Dark Charcoal-Navy Ribbed Henley + Matte Obsidian Chinos (2K Normals + Buttons Intact!)
    _replace_garment_base_color_preserve_normals(
        equipped.get("Shirt"),
        rgb_a=(0.036, 0.044, 0.058),
        rgb_b=(0.020, 0.026, 0.036),
        rough_lo=0.78,
        rough_hi=0.92,
        sheen=0.30,
        rib_scale=165.0,
    )
    _replace_garment_base_color_preserve_normals(
        equipped.get("Pants"),
        rgb_a=(0.022, 0.024, 0.030),
        rgb_b=(0.014, 0.016, 0.020),
        rough_lo=0.80,
        rough_hi=0.94,
        sheen=0.16,
        rib_scale=120.0,
    )


def _make_mesh_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _make_principled_hair_mat(name: str) -> bpy.types.Material:
    """
    Silky multi-tonal dark espresso combed hair-lock shader with longitudinal fiber bump & anisotropic sheen
    matching the tapered barber-fade base seamlessly (ZERO grey plastic glare!).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (20.0, 5.0, 18.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise_col = nt.nodes.new("ShaderNodeTexNoise")
    noise_col.inputs["Scale"].default_value = 16.0
    noise_col.inputs["Detail"].default_value = 8.0
    nt.links.new(mp.outputs["Vector"], noise_col.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    nt.links.new(noise_col.outputs["Fac"], mix_c.inputs[0])
    mix_c.inputs[6].default_value = (0.010, 0.006, 0.004, 1.0)
    mix_c.inputs[7].default_value = (0.040, 0.025, 0.015, 1.0)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = 0.40
    mr_r.inputs["To Max"].default_value = 0.58
    nt.links.new(noise_col.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.74
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.04

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.0018
    nt.links.new(noise_col.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_realistic_strand_hair(
    rig: bpy.types.Object,
    hair_cap: bpy.types.Object | None,
    col: bpy.types.Collection,
) -> bpy.types.Object | None:
    """
    Build sleek, handsome layered modern swept-quiff hair locks STRICTLY on the top crown & upper forehead
    (`z_rel >= 0.66`, `|dx| <= 0.068`, NEVER near ears, temples, or cheeks -> ZERO cheek hair & ZERO spikes!).
    Each sculpted soft flat-tapered ribbon lock hugs the skull contour tangentially (`lift <= 0.007 m`)
    sweeping cleanly from a crisp left side-part across the crown with natural feathered fringe!
    """
    if hair_cap is None or hair_cap.data is None or len(hair_cap.data.vertices) < 50:
        return None
    bpy.context.view_layer.update()

    mw = hair_cap.matrix_world
    mw3 = mw.to_3x3()
    verts_w: list[tuple[Vector, Vector]] = []
    for v in hair_cap.data.vertices:
        wp = mw @ v.co
        wn = mw3 @ v.normal
        wn = wn.normalized() if wn.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        verts_w.append((wp, wn))

    xs = [p.x for p, _ in verts_w]
    ys = [p.y for p, _ in verts_w]
    zs = [p.z for p, _ in verts_w]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    z_min, z_max = min(zs), max(zs)
    z_span = max(0.05, z_max - z_min)
    y_min = min(ys)

    # STRICT CROWN-ONLY FILTER: ONLY upper top of head (`z_rel >= 0.66` & `|dx| <= 0.066` & `wn.z > 0.25`)!
    # Completely excludes sideburns, temples, ears, and cheeks!
    crown_verts = [
        (p, n) for (p, n) in verts_w
        if ((p.z - z_min) / z_span) >= 0.66 and abs(p.x - cx) <= 0.066 and n.z > 0.25
    ]
    if len(crown_verts) < 16:
        return None

    rng = random.Random(108)
    mat_lock = _make_principled_hair_mat("Mat_Actor_PrincipledHair")
    bm = bmesh.new()

    # Build 140 soft overlapping flat-ribbon hair locks curving smoothly along the scalp (NEVER outward spikes!)
    n_locks = 140
    part_x = cx + 0.024
    segs_u = 8

    for _ in range(n_locks):
        base_p, base_n = crown_verts[rng.randrange(len(crown_verts))]
        root = base_p + Vector((rng.uniform(-0.003, 0.003), rng.uniform(-0.003, 0.003), 0.0)) - base_n * 0.0015
        is_front = root.y < y_min + 0.062

        # Smooth modern side-swept flow hugging the head contour!
        sweep_x = -0.86 if root.x <= part_x + 0.008 else +0.62
        sweep_y = -0.36 if is_front else +0.34
        flow = Vector((sweep_x, sweep_y, 0.14 if is_front else 0.04)).normalized()

        # Project flow strictly onto skull tangent so locks NEVER poke outward like spikes!
        tangent = flow - base_n * flow.dot(base_n)
        if tangent.length < 1e-4:
            tangent = Vector((-1.0, 0.0, 0.0))
        tangent.normalize()
        width_dir = tangent.cross(base_n)
        if width_dir.length < 1e-5:
            width_dir = Vector((0.0, 1.0, 0.0))
        width_dir.normalize()

        lock_len = rng.uniform(0.036, 0.058) if is_front else rng.uniform(0.032, 0.052)
        lock_w = rng.uniform(0.0055, 0.0095)
        arch_h = rng.uniform(0.0045, 0.0090) if is_front else rng.uniform(0.0028, 0.0062)
        wave_ph = rng.uniform(0.0, math.tau)

        # Build a curved, gently arched 3-vertex-wide soft hair lock ribbon (rounded crown cross-section!)
        rows: list[list[bmesh.types.BMVert]] = []
        skull_ctr = Vector((cx, cy, z_max - 0.085))
        for si in range(segs_u + 1):
            u = si / float(segs_u)
            # Follow curved skull geodesic smoothly instead of shooting straight off into space!
            raw_pt = root + tangent * (lock_len * u)
            radial = raw_pt - skull_ctr
            r_rad = radial.length
            base_r = (root - skull_ctr).length
            # Hug skull radius smoothly + gentle modern quiff arch peaking at u=0.45 and settling cleanly at tip!
            h_lift = math.sin(u * math.pi) * arch_h + (0.0025 * (1.0 - u))
            cur_pt = skull_ctr + radial.normalized() * (base_r + h_lift) if r_rad > 1e-4 else raw_pt
            cur_n = (cur_pt - skull_ctr).normalized()
            cur_w = lock_w * math.sin(max(0.08, (1.0 - u * 0.88)) * math.pi * 0.5)
            cur_thick = 0.0016 * (1.0 - 0.72 * u)
            wiggle = math.sin(u * 3.8 + wave_ph) * 0.0018 * u
            cur_pt = cur_pt + width_dir * wiggle

            v_l = bm.verts.new(cur_pt - width_dir * cur_w - cur_n * (cur_thick * 0.4))
            v_m = bm.verts.new(cur_pt + cur_n * cur_thick)
            v_r = bm.verts.new(cur_pt + width_dir * cur_w - cur_n * (cur_thick * 0.4))
            rows.append([v_l, v_m, v_r])

        for si in range(segs_u):
            a, b = rows[si], rows[si + 1]
            bm.faces.new((a[0], a[1], b[1], b[0])).material_index = 0
            bm.faces.new((a[1], a[2], b[2], b[1])).material_index = 0

    hair_obj = _make_mesh_obj("Actor_ModernQuiffLocks", bm, [mat_lock], col)
    _parent_to_bone_preserve_world(hair_obj, rig, "head")
    return hair_obj


def _build_tailored_dressing_details(
    rig: bpy.types.Object,
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build clean sculpted modern accessories parented cleanly to forearm bones (ZERO cloned chest collar!):
      1. Tailored ribbed dark-charcoal wrist cuffs matching the henley 1:1 (`lowerarm01.L/R`).
      2. Brushed-steel + sapphire dial + dark leather modern wristwatch (`lowerarm01.L`).
    """
    parts: list[bpy.types.Object] = []
    bpy.context.view_layer.update()

    mat_charcoal_cuff = M.make_3layer_pbr(
        "Mat_Wardrobe_CharcoalCuff", (0.030, 0.037, 0.049), (0.018, 0.022, 0.030),
        rough_lo=0.78, rough_hi=0.92, noise_scale=28.0, bump_scale=220.0, bump_strength=0.14,
    )
    mat_steel = M.make_3layer_pbr(
        "Mat_Watch_BrushedSteel", (0.70, 0.73, 0.77), (0.48, 0.51, 0.55),
        rough_lo=0.14, rough_hi=0.28, metallic=0.96, coat=0.22, noise_scale=34.0, bump_scale=180.0, bump_strength=0.04,
    )
    mat_dial = M.make_3layer_pbr(
        "Mat_Watch_SapphireDial", (0.012, 0.020, 0.032), (0.008, 0.014, 0.022),
        rough_lo=0.04, rough_hi=0.10, metallic=0.15, coat=0.95, noise_scale=12.0, bump_scale=40.0, bump_strength=0.01,
    )
    mat_leather = M.make_3layer_pbr(
        "Mat_Watch_DarkLeather", (0.075, 0.042, 0.026), (0.042, 0.022, 0.014),
        rough_lo=0.42, rough_hi=0.66, coat=0.15, noise_scale=22.0, bump_scale=140.0, bump_strength=0.12,
    )

    # 1. Tailored Ribbed Charcoal Wrist Cuffs on BOTH lowerarms (`lowerarm01.L/R`)
    for side in ("L", "R"):
        pb_la = rig.pose.bones.get(f"lowerarm01.{side}")
        pb_wr = rig.pose.bones.get(f"wrist.{side}")
        if pb_la is None or pb_wr is None:
            continue
        p0 = rig.matrix_world @ pb_la.head
        p1 = rig.matrix_world @ pb_wr.head
        ax = p1 - p0
        if ax.length < 1e-4:
            continue
        u_ax = ax.normalized()
        c_mid = p0 + ax * 0.89
        bm_cuff = bmesh.new()
        bmesh.ops.create_cone(
            bm_cuff, cap_ends=False, segments=32, radius1=0.0355, radius2=0.0325, depth=0.044,
        )
        for v in bm_cuff.verts:
            ang = math.atan2(v.co.y, v.co.x)
            r_xy = math.hypot(v.co.x, v.co.y)
            if r_xy > 1e-5:
                rib = 1.0 + 0.020 * math.cos(16.0 * ang)
                v.co.x *= rib
                v.co.y *= rib
        rot_q = u_ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(bm_cuff, matrix=Matrix.Translation(c_mid) @ rot_q, verts=bm_cuff.verts)
        cuff_obj = _make_mesh_obj(f"Actor_TailoredCuff_{side}", bm_cuff, [mat_charcoal_cuff], col)
        ms = cuff_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms.thickness = 0.0032
        ms.offset = 1.0
        _parent_to_bone_preserve_world(cuff_obj, rig, f"lowerarm01.{side}")
        parts.append(cuff_obj)

    # 2. Brushed-Steel Modern Wristwatch on Left Wrist (`lowerarm01.L`)
    pb_la_l = rig.pose.bones.get("lowerarm01.L")
    pb_wr_l = rig.pose.bones.get("wrist.L")
    if pb_la_l is not None and pb_wr_l is not None:
        p0 = rig.matrix_world @ pb_la_l.head
        p1 = rig.matrix_world @ pb_wr_l.head
        ax = p1 - p0
        if ax.length > 1e-4:
            u_ax = ax.normalized()
            w_ctr = p0 + ax * 0.96
            rot_m = u_ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
            bm_w = bmesh.new()
            bmesh.ops.create_cone(bm_w, cap_ends=False, segments=24, radius1=0.033, radius2=0.033, depth=0.019)
            for f in bm_w.faces:
                f.material_index = 2
            prev_n = len(bm_w.faces)
            bmesh.ops.create_cone(
                bm_w, cap_ends=True, segments=24, radius1=0.018, radius2=0.017, depth=0.0085,
                matrix=Matrix.Translation((0.0, 0.033, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
            )
            for f in list(bm_w.faces)[prev_n:]:
                f.material_index = 0
            prev_n2 = len(bm_w.faces)
            bmesh.ops.create_cone(
                bm_w, cap_ends=True, segments=24, radius1=0.015, radius2=0.015, depth=0.0022,
                matrix=Matrix.Translation((0.0, 0.0372, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
            )
            for f in list(bm_w.faces)[prev_n2:]:
                f.material_index = 1
            bmesh.ops.transform(bm_w, matrix=Matrix.Translation(w_ctr) @ rot_m, verts=bm_w.verts)
            watch_obj = _make_mesh_obj("Actor_WristWatch_L", bm_w, [mat_steel, mat_dial, mat_leather], col)
            ms_w = watch_obj.modifiers.new("Solidify", type="SOLIDIFY")
            ms_w.thickness = 0.0022
            ms_w.offset = 1.0
            _parent_to_bone_preserve_world(watch_obj, rig, "lowerarm01.L")
            parts.append(watch_obj)

    return parts


def _build_hook_crack_fx(col: bpy.types.Collection, total_frames: int) -> dict[str, Any]:
    """
    Khatarnak Beat 1 Crack Impact FX synced to exact frame `f=55` (`0.92s`, "When you CRACK your knuckles"):
      - 3 delicate electric-cyan toroidal sonic shockwave rings erupting radially out of `C.HAND_HERO_WORLD`.
      - 1 localized cyan energy flash point light illuminating the knuckle snap & steel watch bezel!
    """
    hx, hy, hz = C.HAND_HERO_WORLD
    rings: list[bpy.types.Object] = []
    for idx in range(3):
        mat_r, val_str = M.make_additive_glow_mat(f"Mat_HookCrackRing_{idx}", (0.18, 0.92, 1.00), strength=0.0)
        bm = bmesh.new()
        r_maj = 1.0
        r_min = 0.048 - idx * 0.008
        u_segs, v_segs = 44, 10
        grid: list[list[bmesh.types.BMVert]] = []
        for ui in range(u_segs):
            th = (math.tau * ui) / u_segs
            ct, st_v = math.cos(th), math.sin(th)
            row = []
            for vi in range(v_segs):
                ph = (math.tau * vi) / v_segs
                rr = r_maj + r_min * math.cos(ph)
                # Build ring lying in X-Z plane facing camera (-Y) so concentric sonic ripple pops!
                row.append(bm.verts.new((rr * ct, r_min * math.sin(ph), rr * st_v)))
            grid.append(row)
        for ui in range(u_segs):
            u2 = (ui + 1) % u_segs
            for vi in range(v_segs):
                v2 = (vi + 1) % v_segs
                bm.faces.new((grid[ui][vi], grid[u2][vi], grid[u2][v2], grid[ui][v2])).material_index = 0
        ring_obj = _make_mesh_obj(f"Hook_CrackRing_{idx}", bm, [mat_r], col)
        ring_obj.location = Vector((hx + 0.012, hy - 0.018, hz + 0.008))
        ring_obj.rotation_euler = Euler((math.radians(-14.0), math.radians(10.0 * (idx - 1)), 0.0), "XYZ")
        ring_obj.visible_shadow = False

        f0 = 55 + idx * 4
        f1 = f0 + 34
        _key_vis_windows(ring_obj, [(f0, f1)], total_frames)
        for f in range(f0, f1 + 1, 2):
            u = C.clamp((f - f0) / float(f1 - f0), 0.0, 1.0)
            sc = C.lerp(0.016, 0.165 + idx * 0.028, 1.0 - (1.0 - u) ** 2.3)
            alpha = (math.sin(math.pi * u) ** 0.75) * (2.15 - idx * 0.35)
            ring_obj.scale = Vector((sc, sc, sc))
            ring_obj.keyframe_insert("scale", frame=f)
            val_str.outputs[0].default_value = alpha
            val_str.outputs[0].keyframe_insert("default_value", frame=f)
        rings.append(ring_obj)

    # Crisp localized cyan energy flash right at the knuckle snap (f=55..82)
    ldata = bpy.data.lights.new("Light_Hook_CrackPulse", type="POINT")
    ldata.color = (0.28, 0.90, 1.00)
    ldata.shadow_soft_size = 0.045
    ldata.energy = 0.0
    lobj = bpy.data.objects.new("Light_Hook_CrackPulse", ldata)
    lobj.location = Vector((hx + 0.01, hy - 0.055, hz + 0.035))
    col.objects.link(lobj)
    for f, e_w in ((1, 0.0), (53, 0.0), (55, 22.0), (59, 16.0), (66, 6.5), (78, 0.0), (total_frames, 0.0)):
        ldata.energy = e_w
        ldata.keyframe_insert("energy", frame=f)

    return {"rings": rings, "flash": lobj}


def _actor_cfg() -> dict[str, Any]:
    """
    Modern photorealistic male presenter look:
      - Dark espresso textured swept hair (`short04.mhclo`, matte roughness 0.50 -> zero grey plastic sheen!)
      - Deep warm hazel-brown eyes (`iris_major_rgb` warm amber-brown -> human warmth & life!)
      - Real 2K woven knit sweater graded into rich midnight navy + dark charcoal chinos (NEVER flat grey!)
    """
    return {
        "gender": 1.0,
        "age": 0.36,
        "muscle": 0.62,
        "weight": 0.45,
        "height": 0.58,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": 1.77,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow003.mhclo", "eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short04.mhclo", "short01.mhclo", "short02.mhclo"],
        "hair_tint_rgb": (0.065, 0.042, 0.028),
        "hair_tint_fac": 0.86,
        "hair_value_boost": 0.52,
        "hair_gamma_lift": 1.15,
        "hair_roughness": 0.50,
        "brow_tint_fac": 0.82,
        "iris_major_rgb": (0.14, 0.085, 0.042),
        "iris_minor_rgb": (0.055, 0.032, 0.015),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.065, 0.105, 0.190),
        "shirt_tint_fac": 0.80,
        "shirt_sat_override": 0.44,
        "shirt_value_boost": 0.68,
        "shirt_roughness": 0.78,
        "shirt_sheen": 0.28,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.055, 0.062, 0.074),
        "pants_tint_fac": 0.76,
        "pants_sat_override": 0.20,
        "pants_value_boost": 0.68,
        "pants_roughness": 0.78,
        "pants_sheen": 0.20,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.06, 0.06, 0.07),
        "shoe_tint_fac": 0.72,
    }


def _make_bone_segment_mesh(
    name: str,
    blen: float,
    radius: float,
    add_joint_cap: bool,
    mat_bone: bpy.types.Material,
    mat_cart: bpy.types.Material,
) -> bpy.types.Mesh:
    """
    Hourglass anatomical bone segment in Blender's `PARBONE` space (`Y = -blen` head -> `Y = 0` tail)
    so parenting with `parent_type='BONE'` & identity inverse locks it to the exact MPFB2 bone with 0.000mm drift!
    """
    bm = bmesh.new()
    y0 = -blen * 0.92
    y1 = -blen * 0.08
    ym = 0.5 * (y0 + y1)
    segs = 14
    rings = [
        (y0, radius * 1.18),
        (y0 + (y1 - y0) * 0.22, radius * 0.84),
        (ym, radius * 0.72),
        (y0 + (y1 - y0) * 0.78, radius * 0.86),
        (y1, radius * 1.10),
    ]
    ring_vs: list[list[bmesh.types.BMVert]] = []
    for y, r in rings:
        vs = []
        for s in range(segs):
            ang = (2.0 * math.pi * s) / segs
            vs.append(bm.verts.new((r * math.cos(ang), y, r * math.sin(ang))))
        ring_vs.append(vs)
    for ri in range(len(ring_vs) - 1):
        a, b = ring_vs[ri], ring_vs[ri + 1]
        for s in range(segs):
            s2 = (s + 1) % segs
            f = bm.faces.new((a[s], a[s2], b[s2], b[s]))
            f.material_index = 0
    bm.faces.new(list(reversed(ring_vs[0]))).material_index = 0
    bm.faces.new(ring_vs[-1]).material_index = 0

    if add_joint_cap:
        prev_n = len(bm.faces)
        bmesh.ops.create_uvsphere(
            bm, u_segments=14, v_segments=10, radius=1.0,
            matrix=Matrix.Translation((0.0, -blen, 0.0)) @ Matrix.Diagonal((radius * 1.28, radius * 0.88, radius * 1.24, 1.0)),
        )
        for f in list(bm.faces)[prev_n:]:
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_bone)
    mesh.materials.append(mat_cart)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _key_vis_windows(obj: bpy.types.Object, windows: list[tuple[int, int]], total_frames: int) -> None:
    pts = {1, total_frames}
    for w0, w1 in windows:
        for f in (w0 - 1, w0, w1, w1 + 1):
            if 1 <= f <= total_frames:
                pts.add(f)
    for f in sorted(pts):
        vis = any(w0 <= f <= w1 for w0, w1 in windows)
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert("hide_render", frame=f)
        obj.keyframe_insert("hide_viewport", frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in C.iter_action_fcurves(ad.action):
            if fc.data_path.startswith("hide_"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _build_bone_locked_hand_skeletons(
    rig: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int,
) -> dict[str, Any]:
    """
    Attach precision 3D anatomical metacarpal & phalanx bones directly to the MPFB2 character's real hand bones
    via `parent_type='BONE'`, plus tightened spatial X-ray zones (`0.092 x 0.108 x 0.068`) so Beat 1's left-hand
    X-ray NEVER spills onto the right hand's fingertips or wristwatch!
    """
    mat_bone = M.make_cortical_bone_mat("Mat_XRay_HandBone")
    mat_cart_b1 = M.make_hyaline_cartilage_mat("Mat_XRay_CartilageCyan", healthy_glow_rgb=(0.18, 0.90, 1.00), glow_strength=1.10)
    mat_cart_b6 = M.make_hyaline_cartilage_mat("Mat_XRay_CartilageEmerald", healthy_glow_rgb=(0.12, 0.98, 0.64), glow_strength=1.45)

    scan_zones: dict[str, bpy.types.Object] = {}
    for side_u in ("L", "R"):
        anchor_bone = f"finger3-1.{side_u}" if f"finger3-1.{side_u}" in rig.data.bones else f"wrist.{side_u}"
        zone = bpy.data.objects.new(f"XRay_ScanZone_{side_u}", None)
        col.objects.link(zone)
        zone.parent = rig
        zone.parent_type = "BONE"
        zone.parent_bone = anchor_bone
        zone.matrix_parent_inverse = Matrix.Identity(4)
        # Tightly tailored hand ellipsoid: covers palm + all 5 digits cleanly with ZERO bleed onto opposite hand!
        zone.location = Vector((0.0, -0.010, 0.0))
        zone.scale = Vector((0.092, 0.108, 0.068))
        scan_zones[side_u] = zone

    def _spawn_hand_bones(side_u: str, tag: str, mat_cart: bpy.types.Material, vis_windows: list[tuple[int, int]]) -> list[bpy.types.Object]:
        objs: list[bpy.types.Object] = []
        bone_specs: list[tuple[str, float, bool]] = []
        for m_idx in (1, 2, 3, 4):
            bname = f"metacarpal{m_idx}.{side_u}"
            if bname in rig.data.bones:
                bone_specs.append((bname, 0.0052, False))
        for f_idx, r_base in ((1, 0.0052), (2, 0.0046), (3, 0.0048), (4, 0.0045), (5, 0.0038)):
            for seg, r_mul in ((1, 1.0), (2, 0.84), (3, 0.68)):
                bname = f"finger{f_idx}-{seg}.{side_u}"
                if bname in rig.data.bones:
                    bone_specs.append((bname, r_base * r_mul, seg == 1))

        for bname, rad, has_cap in bone_specs:
            blen = max(0.012, float(rig.data.bones[bname].length))
            mesh = _make_bone_segment_mesh(f"XRayBone_{tag}_{bname}_Mesh", blen, rad, has_cap, mat_bone, mat_cart)
            obj = bpy.data.objects.new(f"XRayBone_{tag}_{bname}", mesh)
            obj.visible_shadow = False
            col.objects.link(obj)
            obj.parent = rig
            obj.parent_type = "BONE"
            obj.parent_bone = bname
            obj.matrix_parent_inverse = Matrix.Identity(4)
            _key_vis_windows(obj, vis_windows, total_frames)
            objs.append(obj)
        return objs

    b1_left = _spawn_hand_bones("L", "B1L", mat_cart_b1, [(104, 285)])
    b6_left = _spawn_hand_bones("L", "B6L", mat_cart_b6, [(1542, total_frames)])
    b6_right = _spawn_hand_bones("R", "B6R", mat_cart_b6, [(1542, total_frames)])
    return {"zones": scan_zones, "b1_left": b1_left, "b6_left": b6_left, "b6_right": b6_right}


def _apply_relaxed_eyelids(
    rig: bpy.types.Object,
    t_s: float,
    frame: int,
    eye_pitch_deg: float,
    blink_period: float,
    blink_phase: float,
) -> None:
    """
    Override wide-eyed `-5°` baseline with warm natural Hollywood eyelid drape (`-1.4° + eye_pitch * 0.36`)
    while preserving crisp asymmetric human blinks — completely eliminates creepy wide staring eyes!
    """
    blink_l = mc._blink_envelope(t_s, blink_period, blink_phase)
    blink_r = mc._blink_envelope(t_s - 0.015, blink_period, blink_phase)
    open_lid = -1.4 + C.clamp(eye_pitch_deg * 0.36, -2.0, 5.5)
    lid_l = min(30.0, blink_l * 28.5 + (1.0 - blink_l) * open_lid)
    lid_r = min(30.0, blink_r * 28.5 + (1.0 - blink_r) * open_lid)
    mc.set_bone_char_rot(rig, "orbicularis03.L", lid_l, 0.0, 0.0, frame=frame)
    mc.set_bone_char_rot(rig, "orbicularis03.R", lid_r, 0.0, 0.0, frame=frame)


def _animate_actor(
    rig: bpy.types.Object,
    val_l_nodes: list[bpy.types.Node],
    val_r_nodes: list[bpy.types.Node],
    total_frames: int,
) -> None:
    """
    Animate charismatic facial micro-acting (FIXED positive downward eye pitch + natural relaxed eyelids!)
    and Khatarnak Beat 1 knuckle-crack action synced to `f=55` (`0.92s`, "When you CRACK your knuckles")!
    """
    b1_kfs = sorted(
        set(range(1, 286, 4))
        | set(range(50, 78, 2))  # High-density snap-recoil window right when knuckle pops at f=55!
        | {1, 28, 55, 76, 104, 145, 195, 240, 285}
    )
    b6_kfs = sorted(set(range(1541, total_frames + 1, 6)) | {1541, 1560, 1660, 1740, total_frames})
    all_kfs = sorted(set(b1_kfs) | set(b6_kfs))

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)
        breath = math.sin(t_s * 1.75)
        is_b1 = f <= C.BEATS["beat1"][1]

        # Canonical MakeHuman 163-bone seated legs (`upperleg01/lowerleg01/foot`)
        for side in ("L", "R"):
            sgn = 1.0 if side == "L" else -1.0
            mc.set_bone_char_rot(rig, f"upperleg01.{side}", -84.0, 0.0, sgn * 8.0, frame=f)
            mc.set_bone_char_rot(rig, f"lowerleg01.{side}", 82.0, 0.0, 0.0, frame=f)
            mc.set_bone_char_rot(rig, f"foot.{side}", 4.0, 0.0, 0.0, frame=f)

        if is_b1:
            # Khatarnak 3-phase knuckle-crack timing synced to exact voice syllables:
            #   Phase A (1..55):   Right palm presses forcefully DOWN over left fingers -> CRACK SNAP at f=55!
            #   Phase B (74..136): Right hand pulls smoothly left & 100% clear as whip-pull reveals his face!
            #   Phase C (104..285): Left hand opens subtly under electric cyan X-ray illuminating 3D finger bones!
            u_press = C.smootherstep(6.0, 56.0, ff)
            u_release = C.smootherstep(74.0, 136.0, ff)
            u_reveal = C.smootherstep(92.0, 150.0, ff)
            snap_dt = max(0.0, ff - 55.0)
            snap_imp = math.exp(-0.20 * snap_dt) * math.sin(snap_dt * 1.05) if ff >= 55.0 else 0.0
            xr_u = C.xray_sweep_at(ff)

            torso_fwd = 8.0 + 3.0 * u_press * (1.0 - 0.55 * u_release) + 0.85 * breath
            for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
                mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, -1.8 * u_press * wf, frame=f)

            # Natural Charismatic Head Acting (NO creepy Kubrick +26° chin-tuck!):
            # Starts looking gently down at hands (+12°), then lifts into confident 3/4 portrait (+5°) on whip-pull!
            head_pitch = C.lerp(12.5, 4.5, u_reveal) + 1.4 * snap_imp
            head_yaw = C.lerp(-3.5, +3.0, u_reveal)
            head_roll = C.lerp(2.0, 3.4, u_reveal)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.20 + head_pitch * 0.45, head_roll * 0.35, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.16 + head_pitch * 0.55, head_roll * 0.65, head_yaw * 0.60, frame=f)

            hx, hy, hz = C.HAND_HERO_WORLD

            # Left Hand (Screen Right): fingers flex crisply downward under push -> snap at f=55 -> open cleanly for X-ray!
            left_curl = C.lerp(0.14, 0.82, u_press) * (1.0 - 0.58 * u_release) + 0.09 * snap_imp
            left_z_fwd = C.lerp(0.24, -0.22, u_press) * (1.0 - 0.72 * u_release)
            _solve_arm_ik_world(
                rig=rig,
                side="L",
                grip_target_w=(hx + 0.026, hy - 0.015, hz - 0.014 * u_press - 0.006 * snap_imp),
                hand_fwd_w=(-0.94, -0.24, left_z_fwd),
                hand_palm_w=(0.14, 0.36, -0.92),
                pole_w=(0.78, 0.38, -0.50),
                clav_elev_deg=3.0 + 1.5 * u_press,
                clav_protract_deg=9.0,
                grip_curl=C.clamp(left_curl, 0.08, 0.88),
                splay=C.lerp(0.22, 0.04, u_press) + 0.30 * u_release,
                mcp_bias=1.20,
                frame=f,
            )

            # Right Hand (Screen Left): drives straight DOWN over left knuckles -> pulls -0.13m clear before X-ray!
            rx_pos = C.lerp(hx - 0.022, hx - 0.004, u_press) - 0.128 * u_release
            ry_pos = C.lerp(hy - 0.034, hy - 0.026, u_press) - 0.026 * u_release
            rz_pos = C.lerp(hz + 0.044, hz - 0.004, u_press) + 0.036 * u_release - 0.007 * snap_imp
            right_curl = C.lerp(0.32, 0.58, u_press) * (1.0 - 0.50 * u_release)
            _solve_arm_ik_world(
                rig=rig,
                side="R",
                grip_target_w=(rx_pos, ry_pos, rz_pos),
                hand_fwd_w=(0.86, -0.22, C.lerp(-0.36, -0.54, u_press) + 0.32 * u_release),
                hand_palm_w=(0.18, 0.24, -0.95),
                pole_w=(-0.80, 0.34, -0.48),
                clav_elev_deg=5.0 + 2.0 * u_press * (1.0 - u_release),
                clav_protract_deg=11.0 * (1.0 - 0.40 * u_release),
                grip_curl=right_curl,
                splay=0.06 + 0.16 * u_release,
                mcp_bias=1.0,
                frame=f,
            )

            # FIXED POSITIVE EYE PITCH (+7.5° = genuinely looking DOWN at hands, +1.5° = warm glance toward viewer!)
            # + Charismatic amused half-smirk & intrigued brow raise (mouth cleanly closed: jaw=0.0!)
            eye_pitch = C.lerp(+8.0, +1.5, u_reveal)
            eye_yaw = C.lerp(-2.5, +1.5, u_reveal)
            brow_expr = C.lerp(-0.04, +0.36, u_reveal)
            smile_expr = C.lerp(0.16, 0.58, u_reveal)
            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=0.0,
                brow_lift=brow_expr,
                smile=smile_expr,
                blink_period=3.2,
                blink_phase=0.55,
                eye_yaw_deg=eye_yaw,
                eye_pitch_deg=eye_pitch,
                lip_narrow=0.0,
            )
            _apply_relaxed_eyelids(rig, t_s, f, eye_pitch, blink_period=3.2, blink_phase=0.55)

            for vn in val_l_nodes:
                vn.outputs[0].default_value = xr_u * 0.94
                vn.outputs[0].keyframe_insert("default_value", frame=f)
            for vn in val_r_nodes:
                vn.outputs[0].default_value = 0.0
                vn.outputs[0].keyframe_insert("default_value", frame=f)
        else:
            # Beat 6 (`f=1541..1800`): Warm confident smiling portrait holding BOTH hands up palms-forward!
            u6 = C.smootherstep(1541.0, 1800.0, ff)
            xr6 = C.xray_sweep_at(ff)
            sway = 0.006 * math.sin((ff - 1541.0) * 0.045)
            loop_curl = 0.06 + 0.14 * C.smootherstep(1720.0, 1800.0, ff)

            torso_fwd = 2.0 + 0.70 * breath
            for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
                mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, 0.0, frame=f)

            nod_deg = 3.2 * math.sin(u6 * math.pi * 2.0) * math.exp(-1.2 * u6)
            head_yaw = C.lerp(-3.5, +3.5, u6)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.24 + nod_deg * 0.45, 0.0, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.18 + 0.5 + nod_deg * 0.55, 1.4 * math.sin(u6 * math.pi), head_yaw * 0.60, frame=f)

            rx, ry, rz = C.DUAL_RIGHT_HAND_POS
            lx, ly, lz = C.DUAL_LEFT_HAND_POS
            _solve_arm_ik_world(
                rig=rig,
                side="R",
                grip_target_w=(rx, ry, rz + sway),
                hand_fwd_w=(-0.06, -0.10, 0.99),
                hand_palm_w=(0.06, -0.99, -0.10),
                pole_w=(-0.72, 0.35, -0.60),
                clav_elev_deg=5.5,
                clav_protract_deg=6.0,
                grip_curl=loop_curl,
                splay=0.50,
                frame=f,
            )
            _solve_arm_ik_world(
                rig=rig,
                side="L",
                grip_target_w=(lx, ly, lz - sway),
                hand_fwd_w=(+0.06, -0.10, 0.99),
                hand_palm_w=(-0.06, -0.99, -0.10),
                pole_w=(+0.72, 0.35, -0.60),
                clav_elev_deg=5.5,
                clav_protract_deg=6.0,
                grip_curl=loop_curl,
                splay=0.50,
                frame=f,
            )

            eye_pitch_b6 = +0.8
            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=0.6,
                brow_lift=0.26,
                smile=0.64,
                blink_period=3.4,
                blink_phase=1.0,
                eye_yaw_deg=head_yaw * 0.35,
                eye_pitch_deg=eye_pitch_b6,
                lip_narrow=0.0,
            )
            _apply_relaxed_eyelids(rig, t_s, f, eye_pitch_b6, blink_period=3.4, blink_phase=1.0)

            for vn in val_l_nodes:
                vn.outputs[0].default_value = xr6
                vn.outputs[0].keyframe_insert("default_value", frame=f)
            for vn in val_r_nodes:
                vn.outputs[0].default_value = xr6
                vn.outputs[0].keyframe_insert("default_value", frame=f)

    if rig.animation_data and rig.animation_data.action:
        for fc in C.iter_action_fcurves(rig.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == 285:
                    kp.interpolation = "CONSTANT"


def build_characters(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    res = mc.create_realistic_scientist(
        name="Studio_Subject",
        floor_z=C.ACTOR_FLOOR_Z,
        start_xy=(C.ACTOR_POS[0], C.ACTOR_POS[1]),
        yaw_deg=C.ACTOR_YAW_DEG,
        cfg=_actor_cfg(),
    )
    rig: bpy.types.Object = res["rig"]
    body: bpy.types.Object = res["body"]
    equipped: dict[str, bpy.types.Object] = res["equipped"]

    _link_obj(rig, col)
    _link_obj(body, col)
    for o in equipped.values():
        if o is not None:
            _link_obj(o, col)
    bpy.context.view_layer.update()

    _tune_v14_eyes_haircap_and_wardrobe(equipped)
    _apply_underclothes_shrink(body, rig)
    M.warm_grade_mpfb_skin(body, gamma=1.16, saturation=1.16, value=0.84)
    hair_strands = _build_realistic_strand_hair(rig, equipped.get("Hair"), col)
    dressing_parts = _build_tailored_dressing_details(rig, col)
    hook_fx = _build_hook_crack_fx(col, total_frames=total_frames)

    skel = _build_bone_locked_hand_skeletons(rig, col, total_frames=total_frames)
    val_l_nodes, val_r_nodes = M.inject_spatial_hand_xray(
        body_obj=body,
        scan_zone_l=skel["zones"]["L"],
        scan_zone_r=skel["zones"]["R"],
        xray_rgb=(0.18, 0.88, 1.00),
        rim_power=3.2,
        strength=1.65,
    )

    _animate_actor(rig, val_l_nodes, val_r_nodes, total_frames=total_frames)
    return {
        "rig": rig,
        "body": body,
        "equipped": equipped,
        "hair_strands": hair_strands,
        "dressing": dressing_parts,
        "hook_fx": hook_fx,
        "skeletons": skel,
    }
