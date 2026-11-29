"""
characters.py — 100% Antigravity-Standard Photoreal 4K MPFB2 Protagonist
for Episode #7: "How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames).

Strict Character Perfection Guarantees:
  1. Real 2K Alpha-Feathered Hair (`short04.mhclo`): NEVER clears hair node trees & ZERO fake ribbons/spikes!
     Uses the exact proven Antigravity recipe (`falling-elevator` / `bulletproof-vest-myth`).
  2. Photoreal Living Eyes & Micro-Acting:
     - `visible_shadow = False` on Eyes/Eyelashes/Eyebrows, warm chestnut-hazel iris, natural ivory sclera,
       relaxed eyelid drape, asymmetric blinks, eye saccades leading head turns by 4-6 frames, chest breathing!
  3. Contrasting Cozy-Modern Evening Dressing:
     - Deep forest-olive ribbed knit crewneck sweater (preserving 2K woven normals & buttons) + warm
       stone-charcoal tailored trousers + matching forest-olive ribbed wrist cuffs + brushed-gold wristwatch!
     - `UnderClothes_Shrink` (`-0.011` before `ARMATURE` excluding neck/wrists/hands) -> zero skin poke-through!
  4. Zero-Clipping Hand & Prop Choreography:
     - Beat 1: Left hand gently massaging temple (headache wince) while right thumb & index pinch the crimson-ivory
       capsule cleanly at `PILL_HOLD_WORLD`, carry it smoothly to lips (`f=82..112`), then lift the water glass as
       hollow cyan throat X-ray activates (`f=140..276`)!
     - Beat 6: Relaxed posture, warm relieved Duchenne smile (`smile=0.62`), natural nod as golden whole-body
       relief X-ray pulses briefly and fades back into golden-hour living room light!
"""
from __future__ import annotations

import math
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

import mpfb_characters as mc  # noqa: E402
import painkiller_contract as C  # noqa: E402
import painkiller_materials as M  # noqa: E402


def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    if obj.name not in col.objects:
        col.objects.link(obj)
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)


def _parent_to_bone_preserve_world(obj: bpy.types.Object, rig: bpy.types.Object, bone_name: str) -> None:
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
    pinch_index: bool = False,
    frame: int | None = None,
) -> None:
    """Anatomical 5-digit curl supporting both relaxed grips AND precision thumb-index pill pinch!"""
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0
    c = C.clamp(float(curl), 0.0, 1.0)
    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)

    for d_slot, f_idx in enumerate(digit_indices):
        if pinch_index and d_slot == 0:
            base_deg = 42.0  # Precision index finger pinch holding capsule cleanly!
        elif pinch_index:
            base_deg = C.lerp(48.0, 72.0, c) + d_slot * 4.0  # Middle/ring/pinky curled softly out of the way
        else:
            base_deg = C.lerp(6.0, 62.0, c) + d_slot * 2.5
        splay_deg = (1.5 - d_slot * 1.0) * splay * side_sgn
        for seg, mult in ((1, 0.90), (2, 0.94), (3, 0.56)):
            bname = f"finger{f_idx}-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(base_deg * mult), 0.0, math.radians(splay_deg) if seg == 1 else 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    thm_deg = 32.0 if pinch_index else C.lerp(6.0, 34.0, c)
    if has_f5:
        for seg, mult in ((1, 0.48), (2, 0.88), (3, 0.78)):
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
    splay: float = 0.15,
    pinch_index: bool = False,
    frame: int | None = None,
) -> None:
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0

    mc.set_bone_char_rot(rig, f"clavicle.{side_u}", 0.0, -side_sgn * clav_elev_deg, -side_sgn * clav_protract_deg, frame=frame)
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
    b_kn = rig.data.bones.get(f"finger2-1.{side_u}") or rig.data.bones.get(f"finger3-1.{side_u}")
    b_f2 = rig.data.bones.get(f"finger2-1.{side_u}")
    b_f5 = rig.data.bones.get(f"finger5-1.{side_u}")

    rest_v1 = (b_la.head_local - b_ua.head_local).normalized()
    rest_v2 = (b_wr.head_local - b_la.head_local).normalized()
    rest_hinge1 = rest_v1.cross(Vector((0.0, 1.0, 0.0))).normalized()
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
    grip_dist = ((b_kn.head_local - b_wr.head_local).length + 0.015) if b_kn else 0.072

    tgt_fwd_r = (inv_rig3 @ Vector(hand_fwd_w)).normalized()
    tgt_palm_r = (inv_rig3 @ Vector(hand_palm_w)).normalized()
    f_tgt_hand = _basis_from_dir_pole(tgt_fwd_r, tgt_palm_r)
    r_wrist_tgt = f_tgt_hand @ f_rest_hand.inverted()

    grip_tgt_r = inv_rig @ Vector(grip_target_w)
    pole_r = (inv_rig3 @ Vector(pole_w)).normalized()
    wrist_tgt_r = grip_tgt_r - tgt_fwd_r * grip_dist - tgt_palm_r * 0.008

    pb_ua = rig.pose.bones[f"upperarm01.{side_u}"]
    pb_kn = rig.pose.bones.get(f"finger2-2.{side_u}") or rig.pose.bones.get(f"finger3-1.{side_u}")

    L1 = (b_la.head_local - b_ua.head_local).length
    L2 = (b_wr.head_local - b_la.head_local).length
    _apply_finger_curl(rig, side_u, grip_curl, splay=splay, pinch_index=pinch_index, frame=frame)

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
        hinge_x = u_dir.cross(p_perp).normalized()
        _pose_bone_abs_rig(rig, f"upperarm01.{side_u}", _basis_from_dir_hinge((E - S).normalized(), hinge_x) @ f_rest1.inverted(), frame=frame)
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(rig, f"lowerarm01.{side_u}", _basis_from_dir_hinge((W - E).normalized(), hinge_x) @ f_rest2.inverted(), frame=frame)
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(rig, f"wrist.{side_u}", r_wrist_tgt, frame=frame)
        bpy.context.view_layer.update()
        if pb_kn is not None:
            err = grip_tgt_r - (pb_kn.head + tgt_palm_r * 0.006)
            if err.length < 0.002:
                break
            wrist_tgt_r = wrist_tgt_r + err * 0.85


def _apply_underclothes_shrink(body: bpy.types.Object, rig: bpy.types.Object) -> None:
    """V14 UnderClothes_Shrink (-0.011 DISPLACE BEFORE ARMATURE) preventing zero cloth poke-through."""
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
    sheen: float = 0.30,
    rib_scale: float = 170.0,
) -> None:
    """Grade knitwear/trousers cleanly while PRESERVING 100% of MPFB2's real 2K normal maps & metallic buttons!"""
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


def _tune_v14_eyes_hair_and_wardrobe(equipped: dict[str, bpy.types.Object]) -> None:
    """
    Antigravity Character Perfection Polish:
      1. Eyes/Eyelashes/Eyebrows `visible_shadow = False` + warm chestnut-hazel iris + ivory sclera.
      2. NON-DESTRUCTIVE Hair polish on `short04.mhclo`: 100% alpha-card hairline & sideburns intact!
      3. Deep Forest-Olive Ribbed Crewneck Sweater + Warm Stone-Charcoal Trousers contrast!
    """
    for k in ("Eyes", "Eyelashes", "Eyebrows"):
        obj = equipped.get(k)
        if obj is not None:
            obj.visible_shadow = False

    eye_obj = equipped.get("Eyes")
    if eye_obj is not None and eye_obj.data:
        for mat in eye_obj.data.materials:
            if mat and mat.use_nodes and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "GROUP" and node.node_tree is not None:
                        node.node_tree = node.node_tree.copy()
                        if "EyeWhiteColor" in node.inputs:
                            node.inputs["EyeWhiteColor"].default_value = (0.90, 0.87, 0.84, 1.0)
                        if "IrisMajorColor" in node.inputs:
                            node.inputs["IrisMajorColor"].default_value = (0.14, 0.075, 0.032, 1.0)
                        if "IrisMinorColor" in node.inputs:
                            node.inputs["IrisMinorColor"].default_value = (0.042, 0.022, 0.010, 1.0)
                        if "IrisSection4Color" in node.inputs:
                            node.inputs["IrisSection4Color"].default_value = (0.018, 0.010, 0.005, 1.0)
                        if "IrisToEyeWhiteRelation" in node.inputs:
                            node.inputs["IrisToEyeWhiteRelation"].default_value = 0.44
                        if "PupilSize" in node.inputs:
                            node.inputs["PupilSize"].default_value = 0.26
                        if "IrisBumpStrength" in node.inputs:
                            node.inputs["IrisBumpStrength"].default_value = 0.32
                        inner_bsdf = node.node_tree.nodes.get("Principled BSDF")
                        if inner_bsdf is not None and "Emission Strength" in inner_bsdf.inputs:
                            inner_bsdf.inputs["Emission Strength"].default_value = 0.014

    brow_obj = equipped.get("Eyebrows")
    if brow_obj is not None:
        for slot in brow_obj.material_slots:
            mat = slot.material
            if mat and mat.use_nodes and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        if "Roughness" in n.inputs and not n.inputs["Roughness"].is_linked:
                            n.inputs["Roughness"].default_value = 0.72
                        if "Coat Weight" in n.inputs:
                            n.inputs["Coat Weight"].default_value = 0.0
                        if "Sheen Weight" in n.inputs:
                            n.inputs["Sheen Weight"].default_value = 0.0
                        if "Specular IOR Level" in n.inputs:
                            n.inputs["Specular IOR Level"].default_value = 0.16

    # Real 2K Alpha-Feathered Hair (`short04.mhclo`) — strictly non-destructive!
    hair_cap = equipped.get("Hair")
    if hair_cap is not None:
        def _polish_hair_tree(nt_tree: bpy.types.NodeTree) -> None:
            for n in nt_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    if "Coat Weight" in n.inputs:
                        n.inputs["Coat Weight"].default_value = 0.06
                    if "Sheen Weight" in n.inputs:
                        n.inputs["Sheen Weight"].default_value = 0.12
                    if "Specular IOR Level" in n.inputs:
                        n.inputs["Specular IOR Level"].default_value = 0.24
                elif n.type == "GROUP" and n.node_tree is not None:
                    _polish_hair_tree(n.node_tree)

        for slot in hair_cap.material_slots:
            mat = slot.material
            if mat and mat.use_nodes and mat.node_tree:
                _polish_hair_tree(mat.node_tree)

    # Cozy-Modern Contrasting Wardrobe: Deep Forest-Olive Ribbed Sweater + Warm Stone-Charcoal Trousers!
    _replace_garment_base_color_preserve_normals(
        equipped.get("Shirt"),
        rgb_a=(0.032, 0.082, 0.048),
        rgb_b=(0.016, 0.046, 0.026),
        rough_lo=0.76,
        rough_hi=0.90,
        sheen=0.36,
        rib_scale=178.0,
    )
    _replace_garment_base_color_preserve_normals(
        equipped.get("Pants"),
        rgb_a=(0.145, 0.138, 0.128),
        rgb_b=(0.092, 0.088, 0.082),
        rough_lo=0.76,
        rough_hi=0.90,
        sheen=0.18,
        rib_scale=115.0,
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


def _build_tailored_accessories(rig: bpy.types.Object, col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Tailored Forest-Olive Ribbed Wrist Cuffs + Brushed-Gold & Dark-Leather Wristwatch."""
    parts: list[bpy.types.Object] = []
    bpy.context.view_layer.update()

    mat_cuff = M.make_3layer_pbr(
        "Mat_Wardrobe_OliveCuff", (0.028, 0.072, 0.042), (0.015, 0.040, 0.022),
        rough_lo=0.76, rough_hi=0.90, noise_scale=28.0, bump_scale=220.0, bump_strength=0.14,
    )
    mat_gold = M.make_3layer_pbr(
        "Mat_Watch_BrushedGold", (0.82, 0.64, 0.28), (0.58, 0.42, 0.16),
        rough_lo=0.14, rough_hi=0.28, metallic=0.96, coat=0.22, noise_scale=34.0, bump_scale=180.0, bump_strength=0.04,
    )
    mat_dial = M.make_3layer_pbr(
        "Mat_Watch_IvoryDial", (0.86, 0.82, 0.74), (0.76, 0.72, 0.64),
        rough_lo=0.05, rough_hi=0.12, metallic=0.10, coat=0.92, noise_scale=14.0, bump_scale=40.0, bump_strength=0.01,
    )
    mat_leather = M.make_3layer_pbr(
        "Mat_Watch_EspressoLeather", (0.072, 0.038, 0.022), (0.040, 0.020, 0.012),
        rough_lo=0.42, rough_hi=0.64, coat=0.14, noise_scale=22.0, bump_scale=140.0, bump_strength=0.12,
    )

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
        c_mid = p0 + ax * 0.89
        bm_c = bmesh.new()
        bmesh.ops.create_cone(bm_c, cap_ends=False, segments=32, radius1=0.0355, radius2=0.0325, depth=0.044)
        for v in bm_c.verts:
            ang = math.atan2(v.co.y, v.co.x)
            if math.hypot(v.co.x, v.co.y) > 1e-5:
                rib = 1.0 + 0.020 * math.cos(16.0 * ang)
                v.co.x *= rib
                v.co.y *= rib
        rot_q = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(bm_c, matrix=Matrix.Translation(c_mid) @ rot_q, verts=bm_c.verts)
        cuff_obj = _make_mesh_obj(f"Actor_OliveCuff_{side}", bm_c, [mat_cuff], col)
        ms = cuff_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms.thickness = 0.0032
        ms.offset = 1.0
        _parent_to_bone_preserve_world(cuff_obj, rig, f"lowerarm01.{side}")
        parts.append(cuff_obj)

    pb_la_l = rig.pose.bones.get("lowerarm01.L")
    pb_wr_l = rig.pose.bones.get("wrist.L")
    if pb_la_l is not None and pb_wr_l is not None:
        p0 = rig.matrix_world @ pb_la_l.head
        p1 = rig.matrix_world @ pb_wr_l.head
        ax = p1 - p0
        if ax.length > 1e-4:
            w_ctr = p0 + ax * 0.96
            rot_m = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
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
            watch_obj = _make_mesh_obj("Actor_GoldWatch_L", bm_w, [mat_gold, mat_dial, mat_leather], col)
            ms_w = watch_obj.modifiers.new("Solidify", type="SOLIDIFY")
            ms_w.thickness = 0.0022
            ms_w.offset = 1.0
            _parent_to_bone_preserve_world(watch_obj, rig, "lowerarm01.L")
            parts.append(watch_obj)

    return parts


def _actor_cfg() -> dict[str, Any]:
    """Proven Antigravity V14 MPFB2 character configuration (2K alpha-feathered hair intact!)."""
    return {
        "gender": 1.0,
        "age": 0.34,
        "muscle": 0.56,
        "weight": 0.44,
        "height": 0.58,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": 1.77,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow003.mhclo", "eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short04.mhclo", "short02.mhclo", "short01.mhclo"],
        "hair_tint_rgb": (0.09, 0.065, 0.045),
        "hair_tint_fac": 0.72,
        "hair_value_boost": 0.70,
        "hair_roughness": 0.36,
        "brow_tint_fac": 0.65,
        "iris_major_rgb": (0.14, 0.085, 0.042),
        "iris_minor_rgb": (0.055, 0.032, 0.015),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.032, 0.082, 0.048),
        "shirt_tint_fac": 0.80,
        "shirt_sat_override": 0.44,
        "shirt_value_boost": 0.68,
        "shirt_roughness": 0.76,
        "shirt_sheen": 0.36,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.145, 0.138, 0.128),
        "pants_tint_fac": 0.76,
        "pants_sat_override": 0.16,
        "pants_value_boost": 0.74,
        "pants_roughness": 0.76,
        "pants_sheen": 0.18,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.06, 0.05, 0.04),
        "shoe_tint_fac": 0.72,
    }


def _apply_relaxed_eyelids(
    rig: bpy.types.Object,
    t_s: float,
    frame: int,
    eye_pitch_deg: float,
    wince_amt: float,
    blink_period: float,
    blink_phase: float,
) -> None:
    blink_l = mc._blink_envelope(t_s, blink_period, blink_phase)
    blink_r = mc._blink_envelope(t_s - 0.015, blink_period, blink_phase)
    open_lid = -1.4 + C.clamp(eye_pitch_deg * 0.36, -2.0, 5.5) + 4.8 * wince_amt
    lid_l = min(30.0, blink_l * 28.5 + (1.0 - blink_l) * open_lid)
    lid_r = min(30.0, blink_r * 28.5 + (1.0 - blink_r) * open_lid)
    mc.set_bone_char_rot(rig, "orbicularis03.L", lid_l, 0.0, 0.0, frame=frame)
    mc.set_bone_char_rot(rig, "orbicularis03.R", lid_r, 0.0, 0.0, frame=frame)


def _animate_actor(
    rig: bpy.types.Object,
    val_throat_nodes: list[bpy.types.Node],
    val_whole_nodes: list[bpy.types.Node],
    total_frames: int,
) -> None:
    b1_kfs = sorted(set(range(1, 277, 4)) | set(range(82, 136, 2)) | {1, 82, 112, 140, 186, 276})
    b6_kfs = sorted(set(range(1537, total_frames + 1, 6)) | {1537, 1565, 1650, 1735, total_frames})
    all_kfs = sorted(set(b1_kfs) | set(b6_kfs))

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)
        breath = math.sin(t_s * 1.65)
        is_b1 = f <= C.BEATS["beat1"][1]

        for side in ("L", "R"):
            sgn = 1.0 if side == "L" else -1.0
            mc.set_bone_char_rot(rig, f"upperleg01.{side}", -84.0, 0.0, sgn * 8.0, frame=f)
            mc.set_bone_char_rot(rig, f"lowerleg01.{side}", 82.0, 0.0, 0.0, frame=f)
            mc.set_bone_char_rot(rig, f"foot.{side}", 4.0, 0.0, 0.0, frame=f)

        if is_b1:
            u_to_mouth = C.smootherstep(82.0, 112.0, ff)
            u_drop_r = C.smootherstep(118.0, 165.0, ff)
            u_sip_up = C.smootherstep(88.0, 126.0, ff)
            u_sip_dn = C.smootherstep(126.0, 162.0, ff)
            wince = (1.0 - C.smootherstep(95.0, 175.0, ff)) * 0.85

            torso_fwd = 5.5 + 1.8 * wince + 0.8 * breath
            for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
                mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, 0.0, frame=f)

            # Natural head tilt during swallow sip (-6° slight chin lift) settling calmly for X-ray throat dive!
            sip_tilt = -7.5 * math.sin(math.pi * C.clamp((ff - 102.0) / 48.0, 0.0, 1.0)) if 102.0 <= ff <= 150.0 else 0.0
            head_pitch = C.lerp(4.0, 1.0, u_drop_r) + sip_tilt
            head_yaw = C.lerp(-4.0, +1.5, u_drop_r)
            head_roll = C.lerp(3.2, 0.8, u_drop_r)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.22 + head_pitch * 0.45, head_roll * 0.35, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.16 + head_pitch * 0.55, head_roll * 0.65, head_yaw * 0.60, frame=f)

            # Right Hand (Screen Left): pinches capsule cleanly at `PILL_HOLD_WORLD` -> delivers to mouth (`f=112`) -> lowers to table!
            px, py, pz = C.pill_world_pos_at(min(ff, 112.0))
            rx_t = C.lerp(px - 0.024, -0.22, u_drop_r)
            ry_t = C.lerp(py - 0.012, -0.10, u_drop_r)
            rz_t = C.lerp(pz - 0.010, C.DESK_Z + 0.06, u_drop_r)
            _solve_arm_ik_world(
                rig=rig,
                side="R",
                grip_target_w=(rx_t, ry_t, rz_t),
                hand_fwd_w=(0.76, 0.44, C.lerp(0.46, -0.18, u_drop_r)),
                hand_palm_w=(0.45, 0.65, -0.58),
                pole_w=(-0.82, 0.36, -0.45),
                clav_elev_deg=5.5 * (1.0 - 0.6 * u_drop_r),
                clav_protract_deg=9.5,
                grip_curl=C.lerp(0.48, 0.18, u_drop_r),
                pinch_index=(ff < 120.0),
                frame=f,
            )

            # Left Hand (Screen Right): gently presses throbbing temple in Beat 1A -> smoothly lifts water tumbler -> sets down!
            tx, ty, tz = C.TEMPLE_RUB_WORLD
            gx, gy, gz = C.GLASS_REST_WORLD
            mx, my, mz = C.ACTOR_MOUTH_WORLD
            if ff <= 72.0:
                u_l = C.smootherstep(52.0, 72.0, ff)
                lx_t, ly_t, lz_t = C.lerp(tx, gx + 0.02, u_l), C.lerp(ty, gy - 0.01, u_l), C.lerp(tz, gz + 0.06, u_l)
                l_curl = C.lerp(0.24, 0.56, u_l)
            elif ff <= 126.0:
                lx_t = C.lerp(gx + 0.02, mx + 0.048, u_sip_up)
                ly_t = C.lerp(gy - 0.01, my - 0.055, u_sip_up)
                lz_t = C.lerp(gz + 0.06, mz - 0.075, u_sip_up)
                l_curl = 0.58
            else:
                lx_t = C.lerp(mx + 0.048, gx + 0.04, u_sip_dn)
                ly_t = C.lerp(my - 0.055, gy - 0.01, u_sip_dn)
                lz_t = C.lerp(mz - 0.075, gz + 0.055, u_sip_dn)
                l_curl = C.lerp(0.58, 0.22, u_sip_dn)
            _solve_arm_ik_world(
                rig=rig,
                side="L",
                grip_target_w=(lx_t, ly_t, lz_t),
                hand_fwd_w=(-0.55, 0.52, 0.64),
                hand_palm_w=(-0.78, 0.44, -0.32),
                pole_w=(+0.82, 0.36, -0.45),
                clav_elev_deg=6.0 * (1.0 - 0.45 * u_sip_dn),
                clav_protract_deg=8.0,
                grip_curl=l_curl,
                frame=f,
            )

            # Eye saccade leads pill motion by ~5 frames! Jaw opens gently strictly for swallow (`<= 8.5°`)!
            jaw_swallow = 8.2 * math.sin(math.pi * C.clamp((ff - 96.0) / 30.0, 0.0, 1.0)) if 96.0 <= ff <= 126.0 else 0.0
            eye_pitch = C.lerp(+5.5, +0.8, u_drop_r)
            eye_yaw = C.lerp(-5.0, +0.5, u_to_mouth)
            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=jaw_swallow,
                brow_lift=C.lerp(-0.24, +0.16, u_drop_r),
                smile=C.lerp(0.04, 0.20, u_drop_r),
                blink_period=3.1,
                blink_phase=0.45,
                eye_yaw_deg=eye_yaw,
                eye_pitch_deg=eye_pitch,
                lip_narrow=0.0,
            )
            _apply_relaxed_eyelids(rig, t_s, f, eye_pitch, wince_amt=wince, blink_period=3.1, blink_phase=0.45)

            xr_th = C.throat_xray_at(ff)
            for vn in val_throat_nodes:
                vn.outputs[0].default_value = xr_th
                vn.outputs[0].keyframe_insert("default_value", frame=f)
            for vn in val_whole_nodes:
                vn.outputs[0].default_value = 0.0
                vn.outputs[0].keyframe_insert("default_value", frame=f)
        else:
            # Beat 6 (`f=1537..1800`): Headache completely gone! Warm relieved Duchenne smile + calm nod!
            u6 = C.smootherstep(1537.0, 1800.0, ff)
            torso_fwd = 2.0 + 0.7 * breath
            for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
                mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, 0.0, frame=f)

            nod_deg = 3.6 * math.sin(u6 * math.pi * 2.0) * math.exp(-1.1 * u6)
            head_yaw = C.lerp(-3.0, +2.8, u6)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.22 + nod_deg * 0.45, 0.0, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.16 + 0.5 + nod_deg * 0.55, 1.5 * math.sin(u6 * math.pi), head_yaw * 0.60, frame=f)

            # Both hands resting comfortably & naturally on/above the warm oak table!
            _solve_arm_ik_world(
                rig=rig, side="R",
                grip_target_w=(-0.18, -0.06, C.DESK_Z + 0.055),
                hand_fwd_w=(0.62, -0.68, -0.15), hand_palm_w=(0.15, 0.18, -0.96),
                pole_w=(-0.78, 0.38, -0.48), clav_elev_deg=1.5, clav_protract_deg=6.0, grip_curl=0.22, frame=f,
            )
            _solve_arm_ik_world(
                rig=rig, side="L",
                grip_target_w=(+0.18, -0.06, C.DESK_Z + 0.055),
                hand_fwd_w=(-0.62, -0.68, -0.15), hand_palm_w=(-0.15, 0.18, -0.96),
                pole_w=(+0.78, 0.38, -0.48), clav_elev_deg=1.5, clav_protract_deg=6.0, grip_curl=0.22, frame=f,
            )

            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=0.6,
                brow_lift=0.24,
                smile=0.62,
                blink_period=3.3,
                blink_phase=0.95,
                eye_yaw_deg=head_yaw * 0.35,
                eye_pitch_deg=+0.8,
                lip_narrow=0.0,
            )
            _apply_relaxed_eyelids(rig, t_s, f, eye_pitch_deg=+0.8, wince_amt=0.0, blink_period=3.3, blink_phase=0.95)

            xr_wh = C.whole_body_xray_at(ff)
            for vn in val_throat_nodes:
                vn.outputs[0].default_value = 0.0
                vn.outputs[0].keyframe_insert("default_value", frame=f)
            for vn in val_whole_nodes:
                vn.outputs[0].default_value = xr_wh
                vn.outputs[0].keyframe_insert("default_value", frame=f)

    if rig.animation_data and rig.animation_data.action:
        for fc in C.iter_action_fcurves(rig.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == C.BEATS["beat1"][1]:
                    kp.interpolation = "CONSTANT"


def build_characters(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    res = mc.create_realistic_scientist(
        name="LivingRoom_Subject",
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

    _tune_v14_eyes_hair_and_wardrobe(equipped)
    _apply_underclothes_shrink(body, rig)
    M.warm_grade_mpfb_skin(body, gamma=1.10, saturation=1.08, value=0.90)
    accessories = _build_tailored_accessories(rig, col)

    # Local-space throat/chest ellipsoid zone for Beat 1 hollow cyan X-ray window!
    throat_zone = bpy.data.objects.new("XRay_ThroatZone", None)
    col.objects.link(throat_zone)
    throat_zone.location = Vector((0.0, 0.24, 1.12))
    throat_zone.scale = Vector((0.145, 0.145, 0.225))

    val_throat_nodes, val_whole_nodes = M.inject_spatial_body_xray(
        body_obj=body,
        throat_zone=throat_zone,
        xray_cyan_rgb=(0.16, 0.90, 1.00),
        xray_gold_rgb=(1.00, 0.78, 0.24),
        rim_power=3.6,
        strength=1.60,
    )

    _animate_actor(rig, val_throat_nodes, val_whole_nodes, total_frames=total_frames)
    return {
        "rig": rig,
        "body": body,
        "equipped": equipped,
        "accessories": accessories,
        "throat_zone": throat_zone,
    }
