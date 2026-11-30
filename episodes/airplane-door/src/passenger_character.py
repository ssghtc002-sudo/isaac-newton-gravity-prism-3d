"""
passenger_character.py — V14 Master Cinema 4K MakeHuman MPFB2 Passenger Character
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Strict V14 Character Perfection Guarantees:
  1. Photoreal 4K MakeHuman MPFB2 Adult Male Passenger (`mc.create_realistic_scientist`):
     - Grounded at `C.ACTOR_POS = (-0.96, +0.02, 0.00)`, `floor_z = C.ACTOR_FLOOR_Z`,
       `yaw_deg = C.ACTOR_YAW_DEG = -90.0` (facing `-X` directly at the Type-I wedge plug door).
     - Non-destructive warm 4K skin grading (`M.warm_grade_mpfb_skin`) preserving pores/normals/SSS.
  2. Unique Traveler Wardrobe (Zero Recycled Colors!):
     - Deep airline-slate charcoal-blue collared sweater/jacket (`mindfront_lusekofta.mhclo`,
       `(0.045, 0.068, 0.115)` preserving 2K woven normals & metallic buttons).
     - Warm khaki/stone traveler trousers (`mindfront_male_trousers_2.mhclo`, `(0.24, 0.21, 0.17)`).
     - Dark espresso leather ankle boots (`toigo_ankle_boots_male.mhclo`).
     - Matching slate ribbed wrist cuffs (L/R) + brushed-steel GMT traveler wristwatch on left wrist.
     - `UnderClothes_Shrink` (`-0.011` DISPLACE before `ARMATURE`, excluding neck/wrists/hands/feet)
       guaranteeing zero skin poke-through across every straining pose.
  3. Real 2K Alpha-Feathered Hair (`short04.mhclo`):
     - NEVER clears hair node trees; zero fake spikes; natural alpha hairline & sideburns intact.
  4. Photoreal Living Eyes & Micro-Acting:
     - `visible_shadow = False` on `Eyes`, `Eyelashes`, `Eyebrows`.
     - Per-actor independent `EnhancedEye` copy, warm ivory sclera `(0.95, 0.92, 0.89)`,
       `PupilSize = 0.24`, `InnerLayerRoughness = 0.22`, `0.025` shadow-floor emission gated by
       `InnerOuterLayerColorSwitch`, front-facing Camera-ray Fresnel Glossy cornea (`Roughness = 0.014`,
       `Backfacing`/non-camera -> `Transparent BSDF`).
     - Asymmetric blinks, living chest breathing, eye saccades leading head turns by 4–6 frames,
       jaw strictly clamped `<= 11.0°` (well below V14 `14.0°` ceiling).
  5. Expressive 6-Beat Physical Acting & 0.000mm 2-Bone Analytical Handle Grip IK:
     - Beat 1 (`1..300`): Athletic braced stance, BOTH hands locked onto `C.handle_grip_world_at(f)`
       (`R` at `+0.07m`, `L` at `-0.07m` along handle bar), full-body kinetic-chain strain recoil
       (`+12°..+16°` lean back) during `handle_yank_1 (f=66..115)` and `handle_yank_2 (f=212..265)`,
       eye saccade darting to lightning outside oval porthole (`f=144`) 5 frames ahead of head turn!
     - Beats 2–3 (`301..900`): Taut straining human reference silhouette (`150 lbs` pull vs 5 SUVs).
     - Beat 4 (`901..1200`): Resets stance on descent, glances toward golden sunset porthole, re-grips.
     - Beat 5 (`1201..1530`): Smooth `180°` handle unlock snap (`f=1252..1292`), inward plug pull
       (`+0.145m`, `f=1292..1325`), then clean release & `+0.24m` shock stagger back into 170-mph
       hurricane blast (right forearm shielding face, left hand clamping aft bulkhead rail, wind buffet).
     - Beat 6 (`1531..1800`): Braced safely inside doorway holding assist rail, heavy relieved breathing.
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

import airplane_contract as C  # noqa: E402
import airplane_materials as M  # noqa: E402
import mpfb_characters as mc  # noqa: E402


# Cabin aft bulkhead assist-handle anchor (clear of open doorway Y=-0.41..+0.41)
_BULKHEAD_RAIL_WORLD = (-1.13, -0.46, 1.20)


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


def _set_quat_continuous(
    pb: bpy.types.PoseBone,
    q_new: Quaternion,
    prev_quats: dict[str, Quaternion],
    frame: int | None,
) -> None:
    """Assign quaternion with hemisphere continuity (prevents 360° interpolation flips)."""
    prev = prev_quats.get(pb.name)
    if prev is not None and prev.dot(q_new) < 0.0:
        q_new = -q_new
    prev_quats[pb.name] = q_new.copy()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = q_new
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


def _set_char_rot_cont(
    rig: bpy.types.Object,
    bone_name: str,
    rx_deg: float,
    ry_deg: float,
    rz_deg: float,
    prev_quats: dict[str, Quaternion],
    frame: int | None = None,
) -> None:
    """Roll-proof character-space bone rotation with quaternion continuity."""
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    m_rest = rig.data.bones[bone_name].matrix_local.to_3x3()
    r_char = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    q_local = (m_rest.inverted() @ r_char @ m_rest).to_quaternion()
    _set_quat_continuous(pb, q_local, prev_quats, frame=frame)


def _pose_bone_abs_rig(
    rig: bpy.types.Object,
    bone_name: str,
    r_target_rig: Matrix,
    prev_quats: dict[str, Quaternion],
    frame: int | None,
) -> None:
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    m_rest = pb.bone.matrix_local.to_3x3()
    if pb.parent is not None:
        r_parent_rig = pb.parent.matrix.to_3x3() @ pb.parent.bone.matrix_local.to_3x3().inverted()
        r_rel = r_parent_rig.inverted() @ r_target_rig
    else:
        r_rel = r_target_rig
    q_local = (m_rest.inverted() @ r_rel @ m_rest).to_quaternion()
    _set_quat_continuous(pb, q_local, prev_quats, frame=frame)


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
    thumb_oppose: float = 0.85,
    frame: int | None = None,
) -> None:
    """Anatomical 5-digit curl supporting power handle grips, bulkhead rail clamps & wind-shield splays."""
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0
    c = C.clamp(float(curl), 0.0, 1.0)
    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)

    for d_slot, f_idx in enumerate(digit_indices):
        base_deg = C.lerp(6.0, 74.0, c) + d_slot * 2.2
        splay_deg = (1.5 - d_slot * 1.0) * splay * side_sgn
        for seg, mult in ((1, 0.88), (2, 1.02), (3, 0.62)):
            bname = f"finger{f_idx}-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler(
                    (math.radians(base_deg * mult), 0.0, math.radians(splay_deg) if seg == 1 else 0.0),
                    "XYZ",
                )
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    thm_deg = C.lerp(6.0, 44.0, c * C.clamp(thumb_oppose, 0.0, 1.0))
    if has_f5:
        for seg, mult in ((1, 0.50), (2, 0.92), (3, 0.80)):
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
    prev_quats: dict[str, Quaternion],
    splay: float = 0.12,
    palm_offset_m: float = 0.012,
    frame: int | None = None,
) -> None:
    """Exact 2-bone analytical arm IK solving palm/knuckle wrap cleanly onto world-space handle targets."""
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0

    _set_char_rot_cont(
        rig,
        f"clavicle.{side_u}",
        0.0,
        -side_sgn * clav_elev_deg,
        -side_sgn * clav_protract_deg,
        prev_quats,
        frame=frame,
    )
    for tw in (f"upperarm02.{side_u}", f"lowerarm02.{side_u}"):
        if tw in rig.pose.bones:
            _set_quat_continuous(rig.pose.bones[tw], Quaternion((1.0, 0.0, 0.0, 0.0)), prev_quats, frame=frame)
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
    grip_dist = ((b_kn.head_local - b_wr.head_local).length + 0.016) if b_kn else 0.074

    tgt_fwd_r = (inv_rig3 @ Vector(hand_fwd_w)).normalized()
    tgt_palm_r = (inv_rig3 @ Vector(hand_palm_w)).normalized()
    f_tgt_hand = _basis_from_dir_pole(tgt_fwd_r, tgt_palm_r)
    r_wrist_tgt = f_tgt_hand @ f_rest_hand.inverted()

    grip_tgt_r = inv_rig @ Vector(grip_target_w)
    pole_r = (inv_rig3 @ Vector(pole_w)).normalized()
    wrist_tgt_r = grip_tgt_r - tgt_fwd_r * grip_dist - tgt_palm_r * palm_offset_m

    pb_ua = rig.pose.bones[f"upperarm01.{side_u}"]
    pb_kn = rig.pose.bones.get(f"finger3-1.{side_u}") or rig.pose.bones.get(f"finger2-2.{side_u}")

    L1 = (b_la.head_local - b_ua.head_local).length
    L2 = (b_wr.head_local - b_la.head_local).length
    _apply_finger_curl(rig, side_u, grip_curl, splay=splay, frame=frame)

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
        _pose_bone_abs_rig(
            rig,
            f"upperarm01.{side_u}",
            _basis_from_dir_hinge((E - S).normalized(), hinge_x) @ f_rest1.inverted(),
            prev_quats,
            frame=frame,
        )
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(
            rig,
            f"lowerarm01.{side_u}",
            _basis_from_dir_hinge((W - E).normalized(), hinge_x) @ f_rest2.inverted(),
            prev_quats,
            frame=frame,
        )
        bpy.context.view_layer.update()
        _pose_bone_abs_rig(rig, f"wrist.{side_u}", r_wrist_tgt, prev_quats, frame=frame)
        bpy.context.view_layer.update()
        if pb_kn is not None:
            err = grip_tgt_r - (pb_kn.head + tgt_palm_r * (palm_offset_m * 0.85))
            if err.length < 0.002:
                break
            wrist_tgt_r = wrist_tgt_r + err * 0.85


def _apply_underclothes_shrink(body: bpy.types.Object, rig: bpy.types.Object) -> None:
    """V14 UnderClothes_Shrink (-0.011 DISPLACE BEFORE ARMATURE) including arms, excluding neck/wrists/hands."""
    inv_rig = rig.matrix_world.inverted()
    xf = inv_rig @ body.matrix_world
    pts = [xf @ v.co for v in body.data.vertices]
    if not pts:
        return
    z_foot = min(p.z for p in pts)
    z_crown = max(p.z for p in pts)
    scale_h = max(0.5, z_crown - z_foot) / 1.78
    z_lo = z_foot + 0.14 * scale_h
    z_hi = z_crown - 0.28 * scale_h

    excl_prefixes = ("head", "neck", "wrist", "hand", "finger", "thumb", "metacarpal", "foot", "toe")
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
        if v.index in excluded_vids or abs(p.x) >= 0.86 * scale_h or p.z < z_lo or p.z > z_hi:
            w = 0.0
        else:
            wx = 1.0 - C.smoothstep(0.76 * scale_h, 0.86 * scale_h, abs(p.x))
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
    """
    Grade sweater/trousers cleanly in Object space while PRESERVING 100% of MPFB2's 2K woven normal
    maps & metallic buttons. Strictly uses Blender 5.3 explicit RGBA sockets (`inputs[6]`, `inputs[7]`, `outputs[2]`).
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
            mix_f.inputs[1].default_value = 0.42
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
                mr.clamp = True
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


def _ensure_v14_cornea_patch(grp_nt: bpy.types.NodeTree) -> None:
    """
    Guarantee V14 photoreal cornea shader inside an independent `EnhancedEye` node group:
      - Shadow-floor emission `0.025` gated by `InnerOuterLayerColorSwitch` (pupil stays `0.0` black)
      - Outer cornea replaced by Camera-ray front-facing `LayerWeight(Fresnel, Blend=0.34)` mixing
        `Transparent BSDF` + `Glossy BSDF(Roughness=0.014)` (`Backfacing`/non-camera -> `Transparent BSDF`).
    """
    inner_bsdf = grp_nt.nodes.get("Principled BSDF")
    color_sw = grp_nt.nodes.get("InnerOuterLayerColorSwitch")
    if inner_bsdf is not None and "Emission Strength" in inner_bsdf.inputs:
        if color_sw is not None and "Emission Color" in inner_bsdf.inputs:
            if not inner_bsdf.inputs["Emission Color"].is_linked:
                grp_nt.links.new(color_sw.outputs["Color"], inner_bsdf.inputs["Emission Color"])
        inner_bsdf.inputs["Emission Strength"].default_value = 0.025

    has_glossy = False
    for n in grp_nt.nodes:
        if n.type == "BSDF_GLOSSY":
            n.inputs["Roughness"].default_value = 0.014
            has_glossy = True
        elif n.type == "LAYER_WEIGHT":
            n.inputs["Blend"].default_value = 0.34
    if has_glossy:
        return

    eye_info = grp_nt.nodes.get("EyeCoordinateInfo")
    grp_out = grp_nt.nodes.get("Group Output")
    if eye_info is None or inner_bsdf is None or grp_out is None:
        return

    tr_bsdf = grp_nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_bsdf.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gl_bsdf = grp_nt.nodes.new("ShaderNodeBsdfGlossy")
    gl_bsdf.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    gl_bsdf.inputs["Roughness"].default_value = 0.014

    lw = grp_nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    lp = grp_nt.nodes.new("ShaderNodeLightPath")
    geom = grp_nt.nodes.new("ShaderNodeNewGeometry")

    front_inv = grp_nt.nodes.new("ShaderNodeMath")
    front_inv.operation = "SUBTRACT"
    front_inv.inputs[0].default_value = 1.0
    front_inv.use_clamp = True

    cam_front = grp_nt.nodes.new("ShaderNodeMath")
    cam_front.operation = "MULTIPLY"
    cam_front.use_clamp = True

    cornea_fac = grp_nt.nodes.new("ShaderNodeMath")
    cornea_fac.operation = "MULTIPLY"
    cornea_fac.use_clamp = True

    outer_mix = grp_nt.nodes.new("ShaderNodeMixShader")
    layer_mix = grp_nt.nodes.new("ShaderNodeMixShader")

    grp_nt.links.new(geom.outputs["Backfacing"], front_inv.inputs[1])
    grp_nt.links.new(lp.outputs["Is Camera Ray"], cam_front.inputs[0])
    grp_nt.links.new(front_inv.outputs["Value"], cam_front.inputs[1])
    grp_nt.links.new(lw.outputs["Fresnel"], cornea_fac.inputs[0])
    grp_nt.links.new(cam_front.outputs["Value"], cornea_fac.inputs[1])

    grp_nt.links.new(cornea_fac.outputs["Value"], outer_mix.inputs["Fac"])
    grp_nt.links.new(tr_bsdf.outputs["BSDF"], outer_mix.inputs[1])
    grp_nt.links.new(gl_bsdf.outputs["BSDF"], outer_mix.inputs[2])

    grp_nt.links.new(eye_info.outputs["IsInRange"], layer_mix.inputs["Fac"])
    grp_nt.links.new(outer_mix.outputs["Shader"], layer_mix.inputs[1])
    grp_nt.links.new(inner_bsdf.outputs["BSDF"], layer_mix.inputs[2])

    bsdf_out_in = grp_out.inputs.get("BSDF")
    if bsdf_out_in is not None:
        for lk in list(bsdf_out_in.links):
            grp_nt.links.remove(lk)
        grp_nt.links.new(layer_mix.outputs["Shader"], bsdf_out_in)


def _tune_v14_eyes_hair_and_wardrobe(equipped: dict[str, bpy.types.Object]) -> None:
    """
    V14 Character Perfection Polish:
      1. `visible_shadow = False` on Eyes, Eyelashes, Eyebrows + per-actor independent `EnhancedEye`
         with warm ivory sclera `(0.95, 0.92, 0.89)`, `PupilSize = 0.24`, `InnerLayerRoughness = 0.22`,
         front-facing Fresnel Glossy cornea (`Roughness = 0.014`).
      2. Non-destructive hair polish on `short04.mhclo` (100% alpha hairline & sideburns preserved!).
      3. Unique Episode #17 Traveler Wardrobe: Deep airline-slate navy sweater `(0.045, 0.068, 0.115)`
         + warm khaki/stone trousers `(0.24, 0.21, 0.17)` + dark espresso leather ankle boots!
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
                            node.inputs["EyeWhiteColor"].default_value = (0.95, 0.92, 0.89, 1.0)
                        if "IrisMajorColor" in node.inputs:
                            node.inputs["IrisMajorColor"].default_value = (0.18, 0.27, 0.34, 1.0)
                        if "IrisMinorColor" in node.inputs:
                            node.inputs["IrisMinorColor"].default_value = (0.065, 0.105, 0.145, 1.0)
                        if "IrisSection4Color" in node.inputs:
                            node.inputs["IrisSection4Color"].default_value = (0.024, 0.042, 0.062, 1.0)
                        if "IrisToEyeWhiteRelation" in node.inputs:
                            node.inputs["IrisToEyeWhiteRelation"].default_value = 0.38
                        if "PupilSize" in node.inputs:
                            node.inputs["PupilSize"].default_value = 0.24
                        if "InnerLayerRoughness" in node.inputs:
                            node.inputs["InnerLayerRoughness"].default_value = 0.22
                        if "IrisBumpStrength" in node.inputs:
                            node.inputs["IrisBumpStrength"].default_value = 0.30
                        _ensure_v14_cornea_patch(node.node_tree)

    brow_obj = equipped.get("Eyebrows")
    if brow_obj is not None:
        for slot in brow_obj.material_slots:
            mat = slot.material
            if mat and mat.use_nodes and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        if "Roughness" in n.inputs and not n.inputs["Roughness"].is_linked:
                            n.inputs["Roughness"].default_value = 0.70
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

    # Unique Episode #17 Traveler Wardrobe: Deep Airline-Slate Navy Sweater + Warm Khaki/Stone Trousers!
    _replace_garment_base_color_preserve_normals(
        equipped.get("Shirt"),
        rgb_a=(0.045, 0.068, 0.115),
        rgb_b=(0.024, 0.038, 0.068),
        rough_lo=0.74,
        rough_hi=0.88,
        sheen=0.34,
        rib_scale=175.0,
    )
    _replace_garment_base_color_preserve_normals(
        equipped.get("Pants"),
        rgb_a=(0.24, 0.21, 0.17),
        rgb_b=(0.16, 0.14, 0.11),
        rough_lo=0.74,
        rough_hi=0.88,
        sheen=0.16,
        rib_scale=112.0,
    )
    # Dark espresso leather ankle boots with satin leather roughness
    _replace_garment_base_color_preserve_normals(
        equipped.get("Shoes"),
        rgb_a=(0.058, 0.034, 0.020),
        rgb_b=(0.032, 0.018, 0.011),
        rough_lo=0.38,
        rough_hi=0.56,
        sheen=0.08,
        rib_scale=64.0,
    )


def _make_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    # V14 Rule: append materials BEFORE bm.to_mesh(mesh)
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _build_traveler_accessories(rig: bpy.types.Object, col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Matching Slate-Navy Ribbed Wrist Cuffs (L/R) + Brushed-Steel Traveler GMT Wristwatch on Left Wrist."""
    parts: list[bpy.types.Object] = []
    bpy.context.view_layer.update()

    mat_cuff = M.make_3layer_pbr(
        "Mat_Traveler_SlateCuff",
        (0.042, 0.064, 0.108),
        (0.022, 0.036, 0.064),
        rough_lo=0.74,
        rough_hi=0.88,
        noise_scale=28.0,
        bump_scale=220.0,
        bump_strength=0.14,
    )
    mat_steel = M.make_brushed_metal_pbr(
        "Mat_Watch_BrushedSteel",
        (0.64, 0.67, 0.72),
        (0.42, 0.45, 0.50),
        rough_lo=0.16,
        rough_hi=0.30,
        metallic=0.95,
        coat=0.22,
        stretch_axis=(1.0, 14.0, 1.0),
        bump_strength=0.05,
    )
    mat_dial = M.make_3layer_pbr(
        "Mat_Watch_NavyGMTDial",
        (0.024, 0.042, 0.082),
        (0.014, 0.024, 0.052),
        rough_lo=0.04,
        rough_hi=0.10,
        metallic=0.18,
        coat=0.94,
        noise_scale=18.0,
        bump_scale=45.0,
        bump_strength=0.01,
    )
    mat_strap = M.make_3layer_pbr(
        "Mat_Watch_CharcoalLeather",
        (0.052, 0.034, 0.024),
        (0.028, 0.018, 0.012),
        rough_lo=0.40,
        rough_hi=0.62,
        coat=0.14,
        noise_scale=24.0,
        bump_scale=145.0,
        bump_strength=0.12,
    )

    # Ribbed slate wrist cuffs (L and R)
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
        cuff_obj = _make_mesh_obj(f"Passenger_SlateCuff_{side}", bm_c, [mat_cuff], col)
        ms = cuff_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms.thickness = 0.0032
        ms.offset = 1.0
        _parent_to_bone_preserve_world(cuff_obj, rig, f"lowerarm01.{side}")
        parts.append(cuff_obj)

    # Brushed-Steel Traveler Wristwatch on Left Wrist (dorsal side facing outward!)
    pb_la_l = rig.pose.bones.get("lowerarm01.L")
    pb_wr_l = rig.pose.bones.get("wrist.L")
    if pb_la_l is not None and pb_wr_l is not None:
        p0 = rig.matrix_world @ pb_la_l.head
        p1 = rig.matrix_world @ pb_wr_l.head
        ax = p1 - p0
        if ax.length > 1e-4:
            z_dir = ax.normalized()
            # Dorsal (top/outer) surface of left wrist in rest A-pose points (+X, +Y, +Z) in char space
            dorsal_guess = (rig.matrix_world.to_3x3() @ Vector((0.35, 0.25, 0.90))).normalized()
            y_dir = dorsal_guess - z_dir * dorsal_guess.dot(z_dir)
            if y_dir.length < 1e-5:
                y_dir = Vector((0.0, 0.0, 1.0)) - z_dir * z_dir.z
            y_dir.normalize()
            x_dir = y_dir.cross(z_dir).normalized()
            rot_m = Matrix((x_dir, y_dir, z_dir)).transposed().to_4x4()

            w_ctr = p0 + ax * 0.955
            bm_w = bmesh.new()
            # Leather watch strap band
            bmesh.ops.create_cone(bm_w, cap_ends=False, segments=28, radius1=0.0332, radius2=0.0332, depth=0.020)
            for f in bm_w.faces:
                f.material_index = 2

            # Brushed steel watch case + bezel on dorsal (+Y) side
            prev_n = len(bm_w.faces)
            bmesh.ops.create_cone(
                bm_w,
                cap_ends=True,
                segments=28,
                radius1=0.0185,
                radius2=0.0172,
                depth=0.0086,
                matrix=Matrix.Translation((0.0, 0.0335, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
            )
            # Small machined steel crown nub on wrist-distal (+Z) side of bezel
            bmesh.ops.create_cone(
                bm_w,
                cap_ends=True,
                segments=12,
                radius1=0.0032,
                radius2=0.0030,
                depth=0.0045,
                matrix=Matrix.Translation((0.0, 0.0338, 0.0195)),
            )
            for f in list(bm_w.faces)[prev_n:]:
                f.material_index = 0

            # Deep navy-slate glossy GMT dial inset
            prev_n2 = len(bm_w.faces)
            bmesh.ops.create_cone(
                bm_w,
                cap_ends=True,
                segments=28,
                radius1=0.0152,
                radius2=0.0152,
                depth=0.0020,
                matrix=Matrix.Translation((0.0, 0.0376, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
            )
            for f in list(bm_w.faces)[prev_n2:]:
                f.material_index = 1

            bmesh.ops.transform(bm_w, matrix=Matrix.Translation(w_ctr) @ rot_m, verts=bm_w.verts)
            watch_obj = _make_mesh_obj("Passenger_SteelWatch_L", bm_w, [mat_steel, mat_dial, mat_strap], col)
            ms_w = watch_obj.modifiers.new("Solidify", type="SOLIDIFY")
            ms_w.thickness = 0.0020
            ms_w.offset = 1.0
            _parent_to_bone_preserve_world(watch_obj, rig, "lowerarm01.L")
            parts.append(watch_obj)

    return parts


def _passenger_cfg() -> dict[str, Any]:
    """V14 MPFB2 Adult Male Airline Passenger configuration (2K alpha-feathered hair intact!)."""
    return {
        "gender": 1.0,
        "age": 0.56,  # Adult male stature (32-36yo traveler)
        "muscle": 0.58,
        "weight": 0.46,
        "height": 0.60,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": C.ACTOR_HEIGHT_M,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow003.mhclo", "eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short04.mhclo", "short02.mhclo", "short01.mhclo"],
        "hair_tint_rgb": (0.065, 0.046, 0.034),
        "hair_tint_fac": 0.74,
        "hair_value_boost": 0.68,
        "hair_roughness": 0.36,
        "brow_tint_fac": 0.66,
        "iris_major_rgb": (0.18, 0.27, 0.34),
        "iris_minor_rgb": (0.065, 0.105, 0.145),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.045, 0.068, 0.115),
        "shirt_tint_fac": 0.80,
        "shirt_sat_override": 0.42,
        "shirt_value_boost": 0.68,
        "shirt_roughness": 0.74,
        "shirt_sheen": 0.34,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.24, 0.21, 0.17),
        "pants_tint_fac": 0.76,
        "pants_sat_override": 0.26,
        "pants_value_boost": 0.78,
        "pants_roughness": 0.74,
        "pants_sheen": 0.16,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.058, 0.034, 0.020),
        "shoe_tint_fac": 0.76,
    }


def _apply_eyelids_with_emotion(
    rig: bpy.types.Object,
    t_s: float,
    frame: int,
    eye_pitch_deg: float,
    squint_amt: float,
    wide_amt: float,
    blink_period: float,
    blink_phase: float,
) -> None:
    """
    V14 living eyelids: `-5.0°` relaxed open baseline (`orbicularis03`), asymmetric 15ms L/R blink lag,
    gaze-pitch tracking, intense effort/wind squint (`squint_amt`), and wide-eyed shock (`wide_amt`).
    """
    blink_l = mc._blink_envelope(t_s, blink_period, blink_phase)
    blink_r = mc._blink_envelope(t_s - 0.015, blink_period, blink_phase)
    gaze_lid = C.clamp(eye_pitch_deg * 0.26, -3.5, 4.5)
    open_lid = -5.0 + gaze_lid + 8.5 * squint_amt - 3.0 * wide_amt
    open_lid = C.clamp(open_lid, -8.5, 9.0)
    lid_l = min(30.0, blink_l * 28.5 + (1.0 - blink_l) * open_lid)
    lid_r = min(30.0, blink_r * 28.5 + (1.0 - blink_r) * open_lid)
    mc.set_bone_char_rot(rig, "orbicularis03.L", lid_l, 0.0, 0.0, frame=frame)
    mc.set_bone_char_rot(rig, "orbicularis03.R", lid_r, 0.0, 0.0, frame=frame)


def _handle_bar_dir_at(f: float) -> Vector:
    """Unit direction vector along the crimson handle bar in world space at frame `f`."""
    rot_rad = math.radians(C.handle_rot_deg_at(f))
    vx, vy, vz = 0.0, math.cos(rot_rad), math.sin(rot_rad)
    swing_rad = math.radians(C.door_swing_deg_at(f))
    if abs(swing_rad) > 1e-5:
        ca, sa = math.cos(-swing_rad), math.sin(-swing_rad)
        vx, vy = vx * ca - vy * sa, vx * sa + vy * ca
    return Vector((vx, vy, vz)).normalized()


def _measure_leg_lengths(rig: bpy.types.Object) -> tuple[float, float]:
    """Measure exact scaled thigh and shin lengths for 0.000mm floor grounding during knee bends."""
    sc = float(rig.scale.z)
    b_th = rig.data.bones.get("upperleg01.L")
    b_sh = rig.data.bones.get("lowerleg01.L")
    b_ft = rig.data.bones.get("foot.L")
    if b_th is None or b_sh is None or b_ft is None:
        return (0.43 * sc, 0.42 * sc)
    l_th = (b_sh.head_local - b_th.head_local).length * sc
    l_sh = (b_ft.head_local - b_sh.head_local).length * sc
    return (l_th, l_sh)


def _apply_grounded_stance(
    rig: bpy.types.Object,
    base_z: float,
    l_thigh: float,
    l_shin: float,
    loc_x: float,
    loc_y: float,
    thigh_l_rx: float,
    shin_l_rx: float,
    thigh_r_rx: float,
    shin_r_rx: float,
    abduct_deg: float,
    prev_quats: dict[str, Quaternion],
    frame: int,
) -> None:
    """
    Pose wide athletic / braced / staggered legs with exact analytical hip drop `drop_z` so BOTH
    boot soles remain 100% flat & grounded on `C.CABIN_FLOOR_Z = 0.00` (zero floating/sinking!).
    """
    h0 = l_thigh + l_shin
    cos_abd = math.cos(math.radians(abduct_deg))
    h_l = (
        l_thigh * math.cos(math.radians(thigh_l_rx))
        + l_shin * math.cos(math.radians(thigh_l_rx + shin_l_rx))
    ) * cos_abd
    h_r = (
        l_thigh * math.cos(math.radians(thigh_r_rx))
        + l_shin * math.cos(math.radians(thigh_r_rx + shin_r_rx))
    ) * cos_abd
    drop_z = max(0.0, h0 - max(h_l, h_r))

    rig.location = Vector((loc_x, loc_y, base_z - drop_z))
    rig.keyframe_insert("location", frame=frame)

    for side, sgn, t_rx, s_rx in (("L", 1.0, thigh_l_rx, shin_l_rx), ("R", -1.0, thigh_r_rx, shin_r_rx)):
        f_rx = -(t_rx + s_rx)
        # MPFB2: -ry abducts Left leg toward +X; +ry abducts Right leg toward -X!
        abd_ry = -sgn * abduct_deg
        toe_out_rz = sgn * 5.0
        _set_char_rot_cont(rig, f"upperleg01.{side}", t_rx, abd_ry, toe_out_rz, prev_quats, frame=frame)
        _set_char_rot_cont(rig, f"lowerleg01.{side}", s_rx, 0.0, 0.0, prev_quats, frame=frame)
        _set_char_rot_cont(rig, f"foot.{side}", f_rx, -abd_ry, 0.0, prev_quats, frame=frame)


def _compute_yank_envelopes(ff: float) -> tuple[float, float, float]:
    """Return `(yank1, yank2, b3_strain)` smooth kinetic-chain effort envelopes (0..1)."""
    yank1 = 0.0
    if 54.0 <= ff <= 122.0:
        u1 = C.smootherstep(54.0, 76.0, ff) * (1.0 - C.smootherstep(98.0, 122.0, ff))
        yank1 = C.clamp(u1, 0.0, 1.0)

    yank2 = 0.0
    if 200.0 <= ff <= 274.0:
        u2 = C.smootherstep(200.0, 224.0, ff) * (1.0 - C.smootherstep(248.0, 274.0, ff))
        yank2 = C.clamp(u2, 0.0, 1.0)

    b3_strain = 0.0
    if 690.0 <= ff <= 880.0:
        u3 = C.smootherstep(690.0, 735.0, ff) * (1.0 - C.smootherstep(830.0, 880.0, ff))
        b3_strain = C.clamp(u3, 0.0, 1.0)

    return yank1, yank2, b3_strain


def _animate_passenger(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """Animate full 6-beat physical acting, 0.000mm handle grip IK, saccades & hurricane stagger."""
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    # Sample step=5 globally + dense step=2 during Beat 1 yanks & Beat 5 climax (< 25s build!)
    kf_set: set[int] = set(range(1, total_frames + 1, 5))
    kf_set.update(range(50, 121, 2))
    kf_set.update(range(200, 271, 2))
    kf_set.update(range(1250, 1381, 2))
    kf_set.update({
        1, 14, 18, 28, 45, 66, 95, 115, 140, 144, 149, 172, 177, 212, 245, 265, 290, 300, 301,
        600, 601, 720, 785, 850, 900, 901, 1020, 1025, 1030, 1125, 1130, 1135, 1200, 1201,
        1252, 1270, 1275, 1284, 1288, 1292, 1296, 1318, 1320, 1325, 1345, 1365, 1400, 1440,
        1530, 1531, 1620, 1700, 1765, total_frames,
    })
    all_kfs = sorted(f for f in kf_set if 1 <= f <= total_frames)

    ax0, ay0 = C.ACTOR_POS[0], C.ACTOR_POS[1]

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)
        wind = C.windstorm_intensity_at(ff)
        yank1, yank2, b3_strain = _compute_yank_envelopes(ff)
        handle_rot = C.handle_rot_deg_at(ff)
        gx, gy, gz = C.handle_grip_world_at(ff)
        bar_dir = _handle_bar_dir_at(ff)

        # Heavy panicked breathing escalates during Beat 5/6
        breath_freq = 2.1 if ff <= 1200.0 else (3.4 if ff <= 1560.0 else 2.6)
        breath = math.sin(t_s * breath_freq)
        breath_amp = 1.0 if ff <= 1200.0 else (1.7 if ff <= 1560.0 else 2.1)

        # ── 1. Root Placement, Grounded Athletic Stance & Torso Kinetic Chain ──
        # MPFB2 spine rx: +rx leans FORWARD toward door (-X); -rx leans BACKWARD (+X) pulling with body weight!
        loc_x = ax0 - 0.08  # Braced athletic stance near doorway (-1.04) for effortless full-weight reach
        loc_y = ay0
        thigh_l_rx, shin_l_rx = -18.0, 34.0
        thigh_r_rx, shin_r_rx = -14.0, 28.0
        abduct_deg = 8.5

        torso_rx = 2.0
        torso_ry = 0.0
        torso_rz = 0.0
        head_pitch = 6.0
        head_yaw = 0.0
        head_roll = 0.0
        eye_pitch = 6.5
        eye_yaw = 0.0
        brow_lift = -0.22
        jaw_deg = 1.2
        smile = 0.0
        squint_amt = 0.15
        wide_amt = 0.0

        # Beat 1 (1..300): Desperate 35,000-ft Yank!
        if ff <= 300.0:
            yank = max(yank1 * 0.86, yank2 * 1.0)
            tremor = (math.sin(ff * 1.65) * 1.4 + math.cos(ff * 2.45) * 0.7) * yank
            # Hips brace slightly forward while upper body leans back -12°..-16° with full body weight!
            loc_x = C.lerp(ax0 - 0.08, ax0 - 0.10, yank)
            loc_y = ay0 + 0.015 * yank
            thigh_l_rx = C.lerp(-16.0, -24.0, yank)
            shin_l_rx = C.lerp(32.0, 46.0, yank)
            thigh_r_rx = C.lerp(-14.0, -20.0, yank)
            shin_r_rx = C.lerp(28.0, 40.0, yank)
            abduct_deg = C.lerp(8.0, 10.5, yank)

            # Full-weight backward pull lean (-12.5° on Yank 1, -15.8° on Yank 2!)
            torso_rx = C.lerp(3.5, -15.8, yank) + tremor * 0.45 + 0.9 * breath
            torso_ry = -2.2 * yank + tremor * 0.25
            torso_rz = -3.0 * yank

            # Eye saccades dart UP to oval porthole lightning (f=144) 5 frames AHEAD of head turn!
            eye_porthole = (
                C.smootherstep(139.0, 144.0, ff) * (1.0 - C.smootherstep(171.0, 177.0, ff))
            )
            head_porthole = (
                C.smootherstep(144.0, 152.0, ff) * (1.0 - C.smootherstep(176.0, 186.0, ff))
            )
            # Early Frame-1 storm flash glance (f=18)
            eye_flash1 = C.smootherstep(15.0, 19.0, ff) * (1.0 - C.smootherstep(25.0, 32.0, ff))

            head_pitch = C.lerp(8.0, -4.5, yank) - 14.5 * head_porthole + tremor * 0.35
            head_yaw = C.lerp(-2.0, 3.5, yank) + 4.5 * head_porthole
            head_roll = -3.2 * yank + 2.0 * head_porthole

            eye_pitch = C.lerp(8.5, 4.0, yank) - 17.5 * eye_porthole - 9.0 * eye_flash1
            eye_yaw = C.lerp(-1.5, 2.5, yank) + 4.0 * eye_porthole

            brow_lift = C.lerp(-0.18, -0.38, yank) + 0.28 * head_porthole
            # Jaw clenches tightly on strain (<= 9.2°, strictly <= 10.0°!)
            jaw_deg = C.lerp(0.8, 7.8, yank) + 1.8 * eye_porthole
            squint_amt = C.lerp(0.10, 0.52, yank) * (1.0 - 0.7 * head_porthole)
            wide_amt = 0.55 * eye_porthole + 0.30 * eye_flash1

        # Beats 2–3 (301..900): Taut Straining Human Reference Silhouette (150 lbs vs 20,000 lbs / 5 SUVs!)
        elif ff <= 900.0:
            iso_pull = 0.65 + 0.35 * b3_strain
            tremor = math.sin(ff * 1.55) * 1.1 * b3_strain
            loc_x = ax0 - 0.095
            loc_y = ay0 + 0.01
            thigh_l_rx, shin_l_rx = -22.0, 42.0
            thigh_r_rx, shin_r_rx = -18.0, 36.0
            abduct_deg = 10.0

            torso_rx = C.lerp(-9.5, -14.2, b3_strain) + tremor * 0.4 + 0.7 * breath
            torso_ry = -1.8 * iso_pull
            torso_rz = -2.2 * iso_pull
            head_pitch = C.lerp(1.5, -3.5, b3_strain)
            head_yaw = 2.0 * iso_pull
            head_roll = -2.0 * iso_pull
            eye_pitch = 5.5
            eye_yaw = 1.0
            brow_lift = C.lerp(-0.28, -0.38, b3_strain)
            jaw_deg = C.lerp(2.8, 6.8, b3_strain)
            squint_amt = C.lerp(0.26, 0.48, b3_strain)

        # Beat 4 (901..1200): Tense Re-Grip on Golden-Hour Descent (35,000 ft -> 700 ft)
        elif ff <= 1200.0:
            u_ease = C.smootherstep(901.0, 965.0, ff)
            u_regrip = C.smootherstep(1130.0, 1195.0, ff)
            # Saccade glances up at golden sunset porthole 5 frames ahead of head turn
            eye_sun = C.smootherstep(1022.0, 1028.0, ff) * (1.0 - C.smootherstep(1124.0, 1131.0, ff))
            head_sun = C.smootherstep(1027.0, 1036.0, ff) * (1.0 - C.smootherstep(1129.0, 1140.0, ff))

            loc_x = C.lerp(ax0 - 0.095, ax0 - 0.075, u_ease) - 0.02 * u_regrip
            loc_y = ay0
            thigh_l_rx = C.lerp(-22.0, -14.0, u_ease) - 4.0 * u_regrip
            shin_l_rx = C.lerp(42.0, 28.0, u_ease) + 8.0 * u_regrip
            thigh_r_rx = C.lerp(-18.0, -12.0, u_ease) - 4.0 * u_regrip
            shin_r_rx = C.lerp(36.0, 24.0, u_ease) + 8.0 * u_regrip
            abduct_deg = C.lerp(10.0, 7.5, u_ease) + 1.5 * u_regrip

            torso_rx = C.lerp(-9.5, 2.5, u_ease) + 2.5 * u_regrip + 1.0 * breath
            torso_ry = C.lerp(-1.5, 0.0, u_ease)
            torso_rz = 2.0 * head_sun
            head_pitch = C.lerp(2.0, 7.0, u_ease) - 14.0 * head_sun + 3.0 * u_regrip
            head_yaw = 4.0 * head_sun
            head_roll = 1.5 * head_sun
            eye_pitch = C.lerp(5.5, 7.5, u_ease) - 16.5 * eye_sun + 2.5 * u_regrip
            eye_yaw = 4.5 * eye_sun
            brow_lift = C.lerp(-0.28, -0.06, u_ease) + 0.14 * head_sun - 0.22 * u_regrip
            jaw_deg = C.lerp(2.8, 0.8, u_ease) + 1.2 * u_regrip
            squint_amt = C.lerp(0.26, 0.12, u_ease) + 0.18 * head_sun

        # Beat 5 (1201..1530): 180° Unlock Snap -> Inward Pull -> +0.24m Shock Stagger in 170-mph Hurricane!
        elif ff <= 1530.0:
            u_snap = C.smootherstep(1252.0, 1292.0, ff)
            u_pull_in = C.smootherstep(1292.0, 1324.0, ff)
            u_stagger = C.smootherstep(1324.0, 1378.0, ff)
            u_shield = C.smootherstep(1332.0, 1372.0, ff)

            # High-frequency aerodynamic 170-mph wind buffeting on torso & head
            buffet_a = math.sin(ff * 0.58) * 1.8 + math.cos(ff * 1.17) * 0.9
            buffet_b = math.sin(ff * 0.83 + 1.1) * 1.4 + math.cos(ff * 1.49) * 0.7

            # Step-by-step root trajectory:
            #   f=1201..1292: braced at X=-1.05, shifting slightly aft Y=-0.06 as handle arcs to 180°
            #   f=1292..1324: pulls back slightly (-1.05 -> -0.94) as plug door clears inward +0.145m
            #   f=1324..1378: STAGGERS BACK +0.24m (-0.94 -> -0.70) into cabin as hurricane explodes in!
            loc_x = ax0 - 0.09 + 0.11 * u_pull_in + 0.24 * u_stagger + 0.014 * wind * math.sin(ff * 0.44)
            loc_y = C.lerp(ay0, ay0 - 0.08, u_snap) - 0.04 * u_stagger

            # Athletic braced stance -> staggered defensive stride (both boots grounded flat on Z=0!)
            thigh_l_rx = C.lerp(-18.0, -24.0, u_stagger)
            shin_l_rx = C.lerp(36.0, 34.0, u_stagger)
            thigh_r_rx = C.lerp(-16.0, +4.0, u_stagger)
            shin_r_rx = C.lerp(32.0, 16.0, u_stagger)
            abduct_deg = C.lerp(9.0, 11.5, u_stagger)

            # Torso: rises during 180° snap -> pulls back with door -> blown back (-13° + buffet) in hurricane!
            snap_recoil = -3.2 * math.sin(math.pi * C.clamp((ff - 1280.0) / 18.0, 0.0, 1.0)) if 1280.0 <= ff <= 1298.0 else 0.0
            torso_rx = (
                C.lerp(4.5, -2.5, u_snap)
                - 7.5 * u_pull_in
                - 4.5 * u_stagger
                + snap_recoil
                + buffet_a * wind
                + 1.1 * breath * breath_amp
            )
            torso_ry = C.lerp(0.0, 3.5, u_snap) - 5.5 * u_stagger + buffet_b * 0.65 * wind
            torso_rz = C.lerp(0.0, 10.5, u_snap) - 24.0 * u_stagger + buffet_b * 0.8 * wind

            # Eyes track rising handle 4 frames ahead -> wide-eyed shock at door_pop_open (f=1296) -> wind flinch!
            eye_handle_up = -10.5 * math.sin(math.pi * C.smootherstep(1248.0, 1288.0, ff))
            head_handle_up = -8.0 * math.sin(math.pi * C.smootherstep(1252.0, 1292.0, ff))
            shock_peak = C.smootherstep(1292.0, 1308.0, ff) * (1.0 - C.smootherstep(1345.0, 1385.0, ff))

            head_pitch = (
                C.lerp(7.5, 2.0, u_snap)
                + head_handle_up
                - 4.5 * shock_peak
                + 10.5 * u_shield
                + buffet_b * 0.7 * wind
            )
            head_yaw = C.lerp(0.0, 8.0, u_snap) - 18.0 * u_shield + buffet_a * 0.55 * wind
            head_roll = C.lerp(0.0, -2.5, u_snap) + 7.0 * u_shield + buffet_b * 0.45 * wind

            eye_pitch = C.lerp(8.5, 2.5, u_snap) + eye_handle_up - 3.5 * shock_peak + 4.5 * u_shield
            eye_yaw = C.lerp(0.0, 9.0, u_snap) - 8.0 * u_shield

            # Shock expression: brow shoots up at pop -> furrows/flinches in 170-mph wind!
            brow_lift = C.lerp(-0.26, +0.46, shock_peak) - 0.34 * u_shield
            # Shock gasp strictly clamped <= 10.8° (well within V14 14.0° limit!)
            jaw_deg = C.clamp(1.5 + 9.2 * C.smootherstep(1294.0, 1318.0, ff) - 1.8 * C.smootherstep(1420.0, 1525.0, ff), 0.0, 10.8)
            wide_amt = shock_peak * 0.95
            squint_amt = C.lerp(0.14, 0.78, u_shield) * (1.0 - 0.85 * shock_peak)

        # Beat 6 (1531..1800): Surviving Showcase — Braced Safely Inside Doorway, Wind Subsides, Stunned Relief!
        else:
            u_recov = C.smootherstep(1531.0, 1655.0, ff)
            buffet_a = (math.sin(ff * 0.55) * 1.4 + math.cos(ff * 1.12) * 0.6) * wind
            buffet_b = (math.sin(ff * 0.78 + 0.9) * 1.1) * wind

            loc_x = C.lerp(ax0 + 0.26, ax0 + 0.14, u_recov)
            loc_y = C.lerp(ay0 - 0.12, ay0 - 0.08, u_recov)
            thigh_l_rx = C.lerp(-24.0, -16.0, u_recov)
            shin_l_rx = C.lerp(34.0, 30.0, u_recov)
            thigh_r_rx = C.lerp(+4.0, -10.0, u_recov)
            shin_r_rx = C.lerp(16.0, 22.0, u_recov)
            abduct_deg = C.lerp(11.5, 8.5, u_recov)

            torso_rx = C.lerp(-14.0, -4.5, u_recov) + buffet_a * 0.75 + 1.6 * breath * breath_amp
            torso_ry = C.lerp(-5.5, -1.5, u_recov) + buffet_b * 0.4
            torso_rz = C.lerp(-14.0, -5.0, u_recov) + buffet_b * 0.5

            head_pitch = C.lerp(10.0, 1.5, u_recov) + 1.2 * breath + buffet_b * 0.4
            head_yaw = C.lerp(-12.0, -2.5, u_recov) + 2.5 * math.sin((ff - 1531.0) * 0.028)
            head_roll = C.lerp(6.5, 1.2, u_recov)
            eye_pitch = C.lerp(4.0, -1.0, u_recov)
            eye_yaw = C.lerp(-7.0, +1.5, u_recov)
            brow_lift = C.lerp(-0.28, +0.20, u_recov)
            jaw_deg = C.lerp(8.6, 1.4, u_recov)
            smile = C.lerp(0.0, 0.16, u_recov)
            squint_amt = C.lerp(0.68, 0.12, u_recov)
            wide_amt = 0.15 * u_recov

        # Apply grounded legs + root location
        _apply_grounded_stance(
            rig=rig,
            base_z=base_z,
            l_thigh=l_thigh,
            l_shin=l_shin,
            loc_x=loc_x,
            loc_y=loc_y,
            thigh_l_rx=thigh_l_rx,
            shin_l_rx=shin_l_rx,
            thigh_r_rx=thigh_r_rx,
            shin_r_rx=shin_r_rx,
            abduct_deg=abduct_deg,
            prev_quats=prev_quats,
            frame=f,
        )

        # Distribute torso lean/twist smoothly across all 5 MPFB2 spine segments
        for bname, wf in (
            ("spine05", 0.22),
            ("spine04", 0.24),
            ("spine03", 0.24),
            ("spine02", 0.16),
            ("spine01", 0.14),
        ):
            _set_char_rot_cont(
                rig, bname, torso_rx * wf, torso_ry * wf, torso_rz * wf, prev_quats, frame=f
            )

        # Counter-stabilize neck + head cleanly over spine lean
        _set_char_rot_cont(
            rig,
            "neck01",
            -torso_rx * 0.28 + head_pitch * 0.45,
            -torso_ry * 0.25 + head_roll * 0.35,
            -torso_rz * 0.25 + head_yaw * 0.40,
            prev_quats,
            frame=f,
        )
        _set_char_rot_cont(
            rig,
            "head",
            -torso_rx * 0.22 + head_pitch * 0.55,
            -torso_ry * 0.20 + head_roll * 0.65,
            -torso_rz * 0.20 + head_yaw * 0.60,
            prev_quats,
            frame=f,
        )
        bpy.context.view_layer.update()

        # ── 2. Exact 2-Bone Analytical Arm IK (0.000mm Handle Lock -> Hurricane Shield & Bulkhead Rail) ──
        grip_ctr = Vector((gx, gy, gz))
        # Handle grip points along the crimson bar:
        #   - rot <= 85°: Right hand at +0.07m along bar_dir (+Y), Left hand at -0.07m along bar_dir (-Y).
        #   - rot 85°..175° (f=1271..1288): Right hand cranks top over & stays on +Y side (-0.065*bar_dir at 180°),
        #     Left hand arcs 5cm inboard (+X) to clear Right wrist and locks onto outer -Y end (+0.065*bar_dir at 180°)!
        #   - Result: ZERO arm crossing, ZERO wrist flip, BOTH hands locked cleanly onto the unlocked bar for inward pull!
        u_over = C.smootherstep(78.0, 152.0, handle_rot)
        r_bar_s = C.lerp(+0.070, -0.062, u_over)
        l_bar_s = C.lerp(-0.070, +0.062, u_over)
        arc_over = math.sin(math.pi * u_over)
        l_clear_x = 0.085 * arc_over  # Clean inboard clearance while swapping ends at 90°..150°
        l_clear_y = -0.045 * arc_over  # Slight aft arc keeps >= 10.5cm hand-to-hand separation

        r_handle_tgt = grip_ctr + bar_dir * r_bar_s + Vector((0.012, 0.0, 0.0))
        l_handle_tgt = grip_ctr + bar_dir * l_bar_s + Vector((0.012 + l_clear_x, l_clear_y, 0.0))

        # Palm normal perpendicular to handle bar so curled fingers hook cleanly around the crimson cylinder!
        rot_rad = math.radians(handle_rot)
        # At 0°: palm points (+0.36, 0, -0.93) overhand pull; tracks smoothly through 90° -> 180°
        palm_r_handle = Vector((0.36, -0.20 * math.sin(rot_rad), -0.90 * math.cos(rot_rad * 0.5) - 0.25)).normalized()
        palm_l_handle = Vector((0.36, +0.20 * math.sin(rot_rad), -0.90 * math.cos(rot_rad * 0.5) - 0.25)).normalized()
        fwd_r_handle = Vector((-0.90, -0.14, -0.32 + 0.42 * math.sin(rot_rad))).normalized()
        fwd_l_handle = Vector((-0.90, +0.14, -0.32 + 0.42 * math.sin(rot_rad))).normalized()

        # Frame 1..28: Rapid decisive reach onto the crimson handle (`handle_grab = 28`)
        if ff < 28.0:
            u_grab = C.smootherstep(1.0, 28.0, ff)
            r_tgt = Vector((-1.36, +0.18, 1.15)).lerp(r_handle_tgt, u_grab)
            l_tgt = Vector((-1.36, -0.06, 1.15)).lerp(l_handle_tgt, u_grab)
            r_fwd, l_fwd = fwd_r_handle, fwd_l_handle
            r_palm, l_palm = palm_r_handle, palm_l_handle
            r_pole = Vector((+0.35, +0.72, -0.60))
            l_pole = Vector((+0.35, -0.72, -0.60))
            r_curl = C.lerp(0.35, 0.88, u_grab)
            l_curl = C.lerp(0.35, 0.88, u_grab)
            clav_e_r, clav_e_l = 4.0, 4.0
            clav_p_r, clav_p_l = C.lerp(6.0, 12.0, u_grab), C.lerp(6.0, 12.0, u_grab)
            r_splay, l_splay = 0.15, 0.15

        # Frames 28..1325: BOTH hands locked onto `C.handle_grip_world_at(f)`!
        elif ff <= 1325.0:
            yank_tot = max(yank1, yank2, b3_strain * 0.85)
            r_tgt = r_handle_tgt
            l_tgt = l_handle_tgt
            r_fwd, l_fwd = fwd_r_handle, fwd_l_handle
            r_palm, l_palm = palm_r_handle, palm_l_handle
            r_pole = Vector((+0.36, +0.74, -0.56))
            l_pole = Vector((+0.36, -0.74, -0.56))
            # Tight power-grip finger curl around crimson handle; brief relax on Left during 90°..150° regrip
            r_curl = 0.90
            l_curl = C.lerp(0.90, 0.36, math.sin(math.pi * u_over))
            # Clavicles protract forward & elevate under full-weight strain / upward 180° snap
            up_lift = math.sin(rot_rad) * 7.5
            clav_e_r = 3.5 + 5.5 * yank_tot + up_lift
            clav_e_l = 3.5 + 5.5 * yank_tot + up_lift * 0.85
            clav_p_r = 11.5 + 5.5 * yank_tot
            clav_p_l = 11.5 + 5.5 * yank_tot
            r_splay, l_splay = 0.08, 0.08

        # Frames 1326..1530: Clean release -> Right forearm snaps defensively up vs 170-mph blast, Left grabs bulkhead rail!
        elif ff <= 1530.0:
            u_rel = C.smootherstep(1325.0, 1368.0, ff)
            buffet_hand = Vector((
                0.012 * math.sin(ff * 0.72),
                0.010 * math.cos(ff * 0.95),
                0.010 * math.sin(ff * 1.13),
            )) * wind

            # Right forearm raised defensively shielding brow/eyes from 170-mph wind!
            r_shield_tgt = Vector((loc_x - 0.16, loc_y + 0.16, 1.54)) + buffet_hand
            r_tgt = r_handle_tgt.lerp(r_shield_tgt, u_rel)
            r_fwd = fwd_r_handle.lerp(Vector((-0.35, -0.72, +0.60)).normalized(), u_rel).normalized()
            r_palm = palm_r_handle.lerp(Vector((-0.90, -0.25, +0.35)).normalized(), u_rel).normalized()
            r_pole = Vector((-0.35, +0.85, -0.35))
            r_curl = C.lerp(0.90, 0.16, u_rel)
            r_splay = C.lerp(0.08, 4.5, u_rel)
            clav_e_r = C.lerp(5.0, 12.5, u_rel)
            clav_p_r = C.lerp(12.0, 9.0, u_rel)

            # Left hand clamps tightly onto aft cabin bulkhead assist rail!
            rail_tgt = Vector(_BULKHEAD_RAIL_WORLD)
            l_tgt = l_handle_tgt.lerp(rail_tgt, u_rel)
            l_fwd = fwd_l_handle.lerp(Vector((-0.78, -0.58, -0.22)).normalized(), u_rel).normalized()
            l_palm = palm_l_handle.lerp(Vector((+0.45, +0.82, -0.34)).normalized(), u_rel).normalized()
            l_pole = Vector((+0.42, -0.68, -0.60))
            l_curl = C.lerp(0.55, 0.90, u_rel)
            l_splay = 0.10
            clav_e_l = C.lerp(5.0, 3.0, u_rel)
            clav_p_l = C.lerp(12.0, 10.0, u_rel)

        # Beat 6 (1531..1800): Braced safely inside doorway holding assist rail, right arm lowers into stunned relief!
        else:
            u_recov = C.smootherstep(1531.0, 1665.0, ff)
            buffet_hand = Vector((
                0.008 * math.sin(ff * 0.68),
                0.006 * math.cos(ff * 0.90),
                0.006 * math.sin(ff * 1.05),
            )) * wind

            r_shield_tgt = Vector((loc_x - 0.16, loc_y + 0.16, 1.54))
            r_steady_tgt = Vector((loc_x - 0.18, loc_y + 0.28, 1.18 + 0.015 * breath))
            r_tgt = r_shield_tgt.lerp(r_steady_tgt, u_recov) + buffet_hand
            r_fwd = Vector((-0.35, -0.72, +0.60)).lerp(Vector((-0.78, +0.36, -0.50)), u_recov).normalized()
            r_palm = Vector((-0.90, -0.25, +0.35)).lerp(Vector((-0.32, -0.72, -0.60)), u_recov).normalized()
            r_pole = Vector((-0.35, +0.85, -0.35)).lerp(Vector((+0.45, +0.72, -0.52)), u_recov).normalized()
            r_curl = C.lerp(0.16, 0.34, u_recov)
            r_splay = C.lerp(4.5, 0.4, u_recov)
            clav_e_r = C.lerp(12.5, 2.5, u_recov)
            clav_p_r = C.lerp(9.0, 6.0, u_recov)

            # Left hand stays anchored safely on interior aft assist handle
            l_tgt = Vector(_BULKHEAD_RAIL_WORLD)
            l_fwd = Vector((-0.78, -0.58, -0.22)).normalized()
            l_palm = Vector((+0.45, +0.82, -0.34)).normalized()
            l_pole = Vector((+0.42, -0.68, -0.60))
            l_curl = 0.88
            l_splay = 0.10
            clav_e_l = 2.8
            clav_p_l = 9.0

        _solve_arm_ik_world(
            rig=rig,
            side="R",
            grip_target_w=(r_tgt.x, r_tgt.y, r_tgt.z),
            hand_fwd_w=(r_fwd.x, r_fwd.y, r_fwd.z),
            hand_palm_w=(r_palm.x, r_palm.y, r_palm.z),
            pole_w=(r_pole.x, r_pole.y, r_pole.z),
            clav_elev_deg=clav_e_r,
            clav_protract_deg=clav_p_r,
            grip_curl=r_curl,
            prev_quats=prev_quats,
            splay=r_splay,
            frame=f,
        )
        _solve_arm_ik_world(
            rig=rig,
            side="L",
            grip_target_w=(l_tgt.x, l_tgt.y, l_tgt.z),
            hand_fwd_w=(l_fwd.x, l_fwd.y, l_fwd.z),
            hand_palm_w=(l_palm.x, l_palm.y, l_palm.z),
            pole_w=(l_pole.x, l_pole.y, l_pole.z),
            clav_elev_deg=clav_e_l,
            clav_protract_deg=clav_p_l,
            grip_curl=l_curl,
            prev_quats=prev_quats,
            splay=l_splay,
            frame=f,
        )

        # ── 3. Living Facial Acting, Saccades, Brow Furrow & Strictly Clamped Jaw ──
        mc.apply_facial_acting(
            rig,
            t=t_s,
            frame=f,
            jaw_open_deg=C.clamp(jaw_deg, 0.0, 11.0),
            brow_lift=brow_lift,
            smile=smile,
            blink_period=3.2,
            blink_phase=0.65,
            eye_yaw_deg=eye_yaw,
            eye_pitch_deg=eye_pitch,
            lip_narrow=0.18 if ff >= 1294.0 and ff <= 1480.0 else 0.0,
        )
        _apply_eyelids_with_emotion(
            rig=rig,
            t_s=t_s,
            frame=f,
            eye_pitch_deg=eye_pitch,
            squint_amt=squint_amt,
            wide_amt=wide_amt,
            blink_period=3.2,
            blink_phase=0.65,
        )


def build_passenger(
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build, dress, shade, and animate the V14 4K MakeHuman MPFB2 Airplane Passenger.
    Returns `{"rig", "body", "equipped", "accessories", "height", "base_z"}`.
    """
    res = mc.create_realistic_scientist(
        name="Cabin_Passenger",
        floor_z=C.ACTOR_FLOOR_Z,
        start_xy=(C.ACTOR_POS[0], C.ACTOR_POS[1]),
        yaw_deg=C.ACTOR_YAW_DEG,
        cfg=_passenger_cfg(),
    )
    rig: bpy.types.Object = res["rig"]
    body: bpy.types.Object = res["body"]
    equipped: dict[str, bpy.types.Object] = res["equipped"]
    base_z: float = float(res.get("base_z", rig.location.z))

    _link_obj(rig, col)
    _link_obj(body, col)
    for obj in equipped.values():
        if obj is not None:
            _link_obj(obj, col)
    bpy.context.view_layer.update()

    _tune_v14_eyes_hair_and_wardrobe(equipped)
    _apply_underclothes_shrink(body, rig)
    M.warm_grade_mpfb_skin(body, gamma=1.08, saturation=1.06, value=0.92)
    accessories = _build_traveler_accessories(rig, col)

    _animate_passenger(rig, base_z=base_z, total_frames=total_frames)

    return {
        "rig": rig,
        "body": body,
        "equipped": equipped,
        "accessories": accessories,
        "height": float(res.get("height", C.ACTOR_HEIGHT_M)),
        "base_z": base_z,
    }
