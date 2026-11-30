"""
passenger_character.py — V14 Master Cinema 4K MakeHuman MPFB2 Passengers (Hero + Seated Co-Passenger)
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Strict V14 Character Perfection & Viral Terror-Acting Upgrades:
  1. Photoreal 4K MakeHuman MPFB2 Hero Passenger (`Cabin_Passenger`):
     - Grounded at `C.ACTOR_POS = (-0.96, +0.02, 0.00)`, `floor_z = C.ACTOR_FLOOR_Z`,
       `yaw_deg = C.ACTOR_YAW_DEG = -90.0` (facing `-X` directly at the Type-I wedge plug door).
     - Matte anti-plastic espresso-chestnut 2K alpha-feathered hair (`short04.mhclo`,
       `hair_roughness = 0.62`, `Specular IOR Level = 0.18`, `Coat Weight = 0.0`, zero grey shine,
       100% alpha hairline & sideburns preserved!).
     - Zoned `UnderClothes_Shrink` (`-0.014` on torso/waist/pelvis, `-0.011` on arms/legs,
       excluding head/neck/wrists/hands/feet) guaranteeing ZERO sweater-hem skin poke-through!
     - Dynamic athletic Beat 1 pulling stance: deeply bent knees (`upperleg -22°..-28°`,
       `lowerleg +34°..+44°`), dropped hips, flexed bicep-pulling elbows, `-18°` full-weight lean-back
       on `handle_yank_1` & `handle_yank_2`, head turned `+22°..+32°` toward camera side (`-Y`) with
       furrowed brows (`-0.45`), squinted straining eyes, and gritted jaw!
     - Extreme "Gand Fatt Gyi" Terror Reaction (`f=1296..1800`):
       * Exact `+C.actor_stagger_x_at(f)` (`+0.28m`) backward recoil + `-8cm` buckled-knee crouch +
         violent back/sideways torso whip & 170-mph hurricane wind shudder.
       * Frantic expressive hands: `f=1318..1345` both hands rip off handle & fly up in front of chest
         with wide-splayed terror fingers (`splay = 0.85, grip_curl = 0.12`); `f=1346..1455` (Shot 5C
         Hero Panic Close-Up) right hand clutches/shields far `+Y` side of face & hair (eyes & screaming
         mouth 100% UNOBSTRUCTED!) while left hand white-knuckles cabin bulkhead assist bar
         `(-1.12, -0.42, 1.24)`; `f=1456..1680` BOTH arms brace hard against cabin walls as head whips
         between wide-open doorway (`-X`) and cabin aisle (`+Y/-Y`) in disbelief!
       * Extreme facial terror: wide-open staring eyes (`orbicularis03.L/R = -11.5°`), rocketed brows
         (`brow_lift = +0.92` + inner-brow panic pinch), wide terrified scream (`jaw_open_deg = 12.8°`,
         strictly clamped `<= 13.5°`), rapid panicked eye saccades!
  2. Second Reacting 4K MPFB2 Passenger (`Seated_Passenger_B`) at `C.COPAX_POS = (-1.10, -1.42, 0.0)`:
     - Distinct traveler in warm terracotta-burgundy sweater `(0.26, 0.055, 0.045)` + dark navy trousers
       + matte `short02.mhclo` hair, seated in Row 12 port exit seat (`yaw_deg = 180.0`, facing `+Y`
       toward the exit door), full V14 eyes/hair/`UnderClothes_Shrink` polish.
     - Beats 1–4: Seated leaning forward nervously watching the hero yank the door, gripping armrests!
     - Beats 5–6 (`f >= 1300`): Hurls both hands up over head/face in sheer panic, ducks into terrified
       brace position (`spine +28°`), screaming jaw (`12.0°`), wide eyes (`-11.5°`), shaking in wind!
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


# Cabin bulkhead assist-bar & forward wall-brace anchors (clear of open doorway Y=-0.41..+0.41)
_BULKHEAD_RAIL_WORLD = (-1.12, -0.42, 1.24)
_FWD_BULKHEAD_BRACE_WORLD = (-1.12, +0.44, 1.28)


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
    """
    Anatomical 5-digit curl supporting power handle grips, bulkhead rail clamps & wide-splayed terror hands.
    `splay` is normalized `0.0..1.0` (`0.85` -> dramatic `±8.3°` outer-digit terror splay!).
    """
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0
    c = C.clamp(float(curl), 0.0, 1.0)
    sp = C.clamp(float(splay), 0.0, 1.2)
    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)

    for d_slot, f_idx in enumerate(digit_indices):
        base_deg = C.lerp(4.0, 76.0, c) + d_slot * 2.0
        # Normalized terror splay: sp=0.85 yields ±8.3° index/pinky spread, ±2.8° middle/ring spread!
        splay_deg = (1.5 - d_slot * 1.0) * (sp * 6.5) * side_sgn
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

    thm_deg = C.lerp(5.0, 46.0, c * C.clamp(thumb_oppose, 0.0, 1.0))
    thm_splay = sp * 8.0 * side_sgn
    if has_f5:
        for seg, mult in ((1, 0.50), (2, 0.92), (3, 0.80)):
            bname = f"finger1-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler(
                    (math.radians(thm_deg * mult), 0.0, math.radians(thm_splay) if seg == 1 else 0.0),
                    "XYZ",
                )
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
    """Exact 2-bone analytical arm IK solving palm/knuckle wrap cleanly onto world-space targets."""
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
    """
    V14 Zoned UnderClothes_Shrink (DISPLACE BEFORE ARMATURE):
      - Full `-0.014m` on torso, waist, lower-abdomen & pelvis so ZERO skin crescent ever peeks
        out near the sweater hem even during extreme `-18°` pull-backs or `+28°` seated ducks!
      - Smoothly tapers to `-0.011m` on upper/lower arms and legs.
      - Strictly excludes head, neck, wrists, hands, fingers, feet & toes.
    """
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
    z_pelvis_lo = z_foot + 0.72 * scale_h  # Upper thighs -> pelvis/lower-abdomen/torso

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
    # Base strength = -0.014m on torso/waist/pelvis (`w_zone = 1.0`), `-0.011m` on limbs (`w_zone = 0.7857`)
    limb_ratio = 0.011 / 0.014
    for v, p in zip(body.data.vertices, pts):
        if v.index in excluded_vids or abs(p.x) >= 0.86 * scale_h or p.z < z_lo or p.z > z_hi:
            w = 0.0
        else:
            wx = 1.0 - C.smoothstep(0.76 * scale_h, 0.86 * scale_h, abs(p.x))
            wz_lo = C.smoothstep(z_lo, z_lo + taper, p.z)
            wz_hi = 1.0 - C.smoothstep(z_hi - taper, z_hi, p.z)
            w_excl = 1.0 - C.smoothstep(0.0, 0.05, excl_weights.get(v.index, 0.0))
            # Boost pelvis / lower-abdomen / torso core cleanly to full -0.014m
            is_torso_x = 1.0 - C.smoothstep(0.20 * scale_h, 0.28 * scale_h, abs(p.x))
            is_torso_z = C.smoothstep(z_pelvis_lo - 0.08 * scale_h, z_pelvis_lo + 0.06 * scale_h, p.z)
            w_zone = C.lerp(limb_ratio, 1.0, is_torso_x * is_torso_z)
            w = wx * wz_lo * wz_hi * w_excl * w_zone
        if w > 0.001:
            vg_shrink.add([v.index], w, "REPLACE")

    mod = body.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.direction = "NORMAL"
    mod.mid_level = 0.0
    mod.strength = -0.014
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


def _polish_matte_hair_bsdf(hair_obj: bpy.types.Object | None, roughness: float = 0.62, spec_ior: float = 0.18) -> None:
    """
    Eliminate glossy grey plastic hair highlights while strictly PRESERVING 100% of MPFB2's
    2K alpha-feathered hairline, Base Color textures & Normal maps!
    """
    if hair_obj is None:
        return

    def _walk_tree(nt_tree: bpy.types.NodeTree) -> None:
        for n in nt_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                # Explicitly force matte Roughness = 0.62 & Specular IOR Level = 0.18 (zero clearcoat/sheen glare!)
                r_in = n.inputs.get("Roughness")
                if r_in is not None:
                    for lk in list(r_in.links):
                        nt_tree.links.remove(lk)
                    r_in.default_value = roughness
                if "Specular IOR Level" in n.inputs:
                    sp_in = n.inputs["Specular IOR Level"]
                    for lk in list(sp_in.links):
                        nt_tree.links.remove(lk)
                    sp_in.default_value = spec_ior
                if "Coat Weight" in n.inputs:
                    n.inputs["Coat Weight"].default_value = 0.0
                if "Sheen Weight" in n.inputs:
                    n.inputs["Sheen Weight"].default_value = 0.04
            elif n.type == "GROUP" and n.node_tree is not None:
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                _walk_tree(n.node_tree)

    for slot in hair_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        _walk_tree(mat.node_tree)


def _tune_v14_eyes_hair_and_wardrobe(
    equipped: dict[str, bpy.types.Object],
    iris_major: tuple[float, float, float] = (0.18, 0.27, 0.34),
    iris_minor: tuple[float, float, float] = (0.065, 0.105, 0.145),
    iris_s4: tuple[float, float, float] = (0.024, 0.042, 0.062),
    shirt_rgb_a: tuple[float, float, float] = (0.045, 0.068, 0.115),
    shirt_rgb_b: tuple[float, float, float] = (0.024, 0.038, 0.068),
    pants_rgb_a: tuple[float, float, float] = (0.24, 0.21, 0.17),
    pants_rgb_b: tuple[float, float, float] = (0.16, 0.14, 0.11),
    shoe_rgb_a: tuple[float, float, float] = (0.058, 0.034, 0.020),
    shoe_rgb_b: tuple[float, float, float] = (0.032, 0.018, 0.011),
) -> None:
    """
    V14 Character Perfection Polish (per-actor independent datablocks!):
      1. `visible_shadow = False` on Eyes, Eyelashes, Eyebrows + per-actor independent `EnhancedEye`
         with warm ivory sclera `(0.95, 0.92, 0.89)`, `PupilSize = 0.24`, `InnerLayerRoughness = 0.22`,
         front-facing Fresnel Glossy cornea (`Roughness = 0.014`).
      2. Non-destructive matte hair polish (`Roughness = 0.62`, `Specular IOR Level = 0.18`,
         `Coat Weight = 0.0` — 100% alpha hairline & sideburns preserved!).
      3. Bespoke woven garment shading preserving MPFB2 2K fabric normals & buttons.
    """
    for k in ("Eyes", "Eyelashes", "Eyebrows"):
        obj = equipped.get(k)
        if obj is not None:
            obj.visible_shadow = False

    eye_obj = equipped.get("Eyes")
    if eye_obj is not None and eye_obj.data:
        for slot in eye_obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if mat.users > 1:
                mat = mat.copy()
                slot.material = mat
            for node in mat.node_tree.nodes:
                if node.type == "GROUP" and node.node_tree is not None:
                    node.node_tree = node.node_tree.copy()
                    if "EyeWhiteColor" in node.inputs:
                        node.inputs["EyeWhiteColor"].default_value = (0.95, 0.92, 0.89, 1.0)
                    if "IrisMajorColor" in node.inputs:
                        node.inputs["IrisMajorColor"].default_value = (*iris_major, 1.0)
                    if "IrisMinorColor" in node.inputs:
                        node.inputs["IrisMinorColor"].default_value = (*iris_minor, 1.0)
                    if "IrisSection4Color" in node.inputs:
                        node.inputs["IrisSection4Color"].default_value = (*iris_s4, 1.0)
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
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if mat.users > 1:
                mat = mat.copy()
                slot.material = mat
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

    # Matte anti-plastic 2K alpha-feathered hair (`Roughness = 0.62`, `Specular IOR Level = 0.18`)
    _polish_matte_hair_bsdf(equipped.get("Hair"), roughness=0.62, spec_ior=0.18)

    _replace_garment_base_color_preserve_normals(
        equipped.get("Shirt"),
        rgb_a=shirt_rgb_a,
        rgb_b=shirt_rgb_b,
        rough_lo=0.76,
        rough_hi=0.90,
        sheen=0.34,
        rib_scale=175.0,
    )
    _replace_garment_base_color_preserve_normals(
        equipped.get("Pants"),
        rgb_a=pants_rgb_a,
        rgb_b=pants_rgb_b,
        rough_lo=0.76,
        rough_hi=0.90,
        sheen=0.16,
        rib_scale=112.0,
    )
    _replace_garment_base_color_preserve_normals(
        equipped.get("Shoes"),
        rgb_a=shoe_rgb_a,
        rgb_b=shoe_rgb_b,
        rough_lo=0.40,
        rough_hi=0.58,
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


def _build_wrist_cuffs(
    rig: bpy.types.Object,
    col: bpy.types.Collection,
    prefix: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
) -> list[bpy.types.Object]:
    """Build matching ribbed sweater wrist cuffs (L/R) so sleeves seal cleanly during extreme arm raises."""
    parts: list[bpy.types.Object] = []
    bpy.context.view_layer.update()
    mat_cuff = M.make_3layer_pbr(
        f"Mat_{prefix}_RibbedCuff",
        rgb_a,
        rgb_b,
        rough_lo=0.76,
        rough_hi=0.90,
        noise_scale=28.0,
        bump_scale=220.0,
        bump_strength=0.14,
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
        cuff_obj = _make_mesh_obj(f"{prefix}_Cuff_{side}", bm_c, [mat_cuff], col)
        ms = cuff_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms.thickness = 0.0032
        ms.offset = 1.0
        _parent_to_bone_preserve_world(cuff_obj, rig, f"lowerarm01.{side}")
        parts.append(cuff_obj)
    return parts


def _build_traveler_accessories(rig: bpy.types.Object, col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Matching Slate-Navy Ribbed Wrist Cuffs (L/R) + Brushed-Steel Traveler GMT Wristwatch on Left Wrist."""
    parts = _build_wrist_cuffs(
        rig,
        col,
        prefix="Passenger_Slate",
        rgb_a=(0.042, 0.064, 0.108),
        rgb_b=(0.022, 0.036, 0.064),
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

    pb_la_l = rig.pose.bones.get("lowerarm01.L")
    pb_wr_l = rig.pose.bones.get("wrist.L")
    if pb_la_l is not None and pb_wr_l is not None:
        p0 = rig.matrix_world @ pb_la_l.head
        p1 = rig.matrix_world @ pb_wr_l.head
        ax = p1 - p0
        if ax.length > 1e-4:
            z_dir = ax.normalized()
            dorsal_guess = (rig.matrix_world.to_3x3() @ Vector((0.35, 0.25, 0.90))).normalized()
            y_dir = dorsal_guess - z_dir * dorsal_guess.dot(z_dir)
            if y_dir.length < 1e-5:
                y_dir = Vector((0.0, 0.0, 1.0)) - z_dir * z_dir.z
            y_dir.normalize()
            x_dir = y_dir.cross(z_dir).normalized()
            rot_m = Matrix((x_dir, y_dir, z_dir)).transposed().to_4x4()

            w_ctr = p0 + ax * 0.955
            bm_w = bmesh.new()
            bmesh.ops.create_cone(bm_w, cap_ends=False, segments=28, radius1=0.0332, radius2=0.0332, depth=0.020)
            for f in bm_w.faces:
                f.material_index = 2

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
    """V14 MPFB2 Adult Male Hero Airline Passenger (matte espresso-chestnut 2K alpha hair!)."""
    return {
        "gender": 1.0,
        "age": 0.56,
        "muscle": 0.60,
        "weight": 0.46,
        "height": 0.60,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": C.ACTOR_HEIGHT_M,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow003.mhclo", "eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short04.mhclo", "short02.mhclo", "short01.mhclo"],
        "hair_tint_rgb": (0.055, 0.038, 0.026),
        "hair_tint_fac": 0.82,
        "hair_value_boost": 0.60,
        "hair_roughness": 0.62,
        "brow_tint_fac": 0.72,
        "iris_major_rgb": (0.18, 0.27, 0.34),
        "iris_minor_rgb": (0.065, 0.105, 0.145),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.045, 0.068, 0.115),
        "shirt_tint_fac": 0.80,
        "shirt_sat_override": 0.42,
        "shirt_value_boost": 0.68,
        "shirt_roughness": 0.76,
        "shirt_sheen": 0.34,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.24, 0.21, 0.17),
        "pants_tint_fac": 0.76,
        "pants_sat_override": 0.26,
        "pants_value_boost": 0.78,
        "pants_roughness": 0.76,
        "pants_sheen": 0.16,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.058, 0.034, 0.020),
        "shoe_tint_fac": 0.76,
    }


def _copax_cfg() -> dict[str, Any]:
    """V14 MPFB2 Second Reacting Passenger (`Seated_Passenger_B`) — warm terracotta-burgundy sweater + navy trousers."""
    return {
        "gender": 1.0,
        "age": 0.44,
        "muscle": 0.48,
        "weight": 0.50,
        "height": 0.54,
        "caucasian": 0.75,
        "african": 0.0,
        "asian": 0.25,
        "target_height_m": 1.74,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow003.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short02.mhclo", "short01.mhclo", "short04.mhclo"],
        "hair_tint_rgb": (0.042, 0.030, 0.022),
        "hair_tint_fac": 0.84,
        "hair_value_boost": 0.56,
        "hair_roughness": 0.62,
        "brow_tint_fac": 0.76,
        "iris_major_rgb": (0.24, 0.15, 0.08),
        "iris_minor_rgb": (0.10, 0.06, 0.03),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.26, 0.055, 0.045),
        "shirt_tint_fac": 0.82,
        "shirt_sat_override": 0.54,
        "shirt_value_boost": 0.74,
        "shirt_roughness": 0.76,
        "shirt_sheen": 0.34,
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "pants_tint_rgb": (0.035, 0.052, 0.095),
        "pants_tint_fac": 0.82,
        "pants_sat_override": 0.40,
        "pants_value_boost": 0.65,
        "pants_roughness": 0.76,
        "pants_sheen": 0.16,
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.045, 0.032, 0.025),
        "shoe_tint_fac": 0.78,
    }


def _apply_eyelids_and_panic_face(
    rig: bpy.types.Object,
    t_s: float,
    frame: int,
    eye_pitch_deg: float,
    squint_amt: float,
    wide_amt: float,
    brow_lift: float,
    panic_pinch: float,
    blink_period: float,
    blink_phase: float,
) -> None:
    """
    V14 extreme-emotion eyelids & inner-brow panic pinch:
      - `-5.0°` relaxed open baseline (`orbicularis03.L/R`).
      - Extreme terror `wide_amt = 1.0` pulls upper eyelids WIDE OPEN to **`-11.5°`** (wide staring
        terrified whites of eyes!) and suppresses blinks during peak shock so panic close-ups NEVER
        catch closed eyes!
      - Drops lower eyelid (`orbicularis04.L/R`) subtly during wide-eyed shock, and applies Darwinian
        inner-brow panic pinch (AU 1+2+4: inner brows rocketed UP & pinched INWARD) on `oculi01.L/R`!
    """
    blink_suppress = 1.0 - 0.90 * C.clamp((wide_amt - 0.55) / 0.45, 0.0, 1.0)
    blink_l = mc._blink_envelope(t_s, blink_period, blink_phase) * blink_suppress
    blink_r = mc._blink_envelope(t_s - 0.015, blink_period, blink_phase) * blink_suppress

    gaze_lid = C.clamp(eye_pitch_deg * 0.24, -3.2, 4.0)
    open_lid = -5.0 + gaze_lid * (1.0 - 0.65 * wide_amt) + 8.5 * squint_amt - 6.6 * wide_amt
    open_lid = C.clamp(open_lid, -11.8, 9.0)

    lid_l = min(30.0, blink_l * 28.5 + (1.0 - blink_l) * open_lid)
    lid_r = min(30.0, blink_r * 28.5 + (1.0 - blink_r) * open_lid)
    mc.set_bone_char_rot(rig, "orbicularis03.L", lid_l, 0.0, 0.0, frame=frame)
    mc.set_bone_char_rot(rig, "orbicularis03.R", lid_r, 0.0, 0.0, frame=frame)

    # Lower-lid wide terror drop vs straining squint lift
    lower_dz = -0.00085 * wide_amt + 0.00055 * squint_amt
    if "orbicularis04.L" in rig.pose.bones:
        mc.set_bone_char_loc(rig, "orbicularis04.L", 0.0, 0.0, lower_dz, frame=frame)
    if "orbicularis04.R" in rig.pose.bones:
        mc.set_bone_char_loc(rig, "orbicularis04.R", 0.0, 0.0, lower_dz, frame=frame)

    # Inner-brow panic pinch (AU 1+2+4) when terrified, or intense strain furrow when brow_lift < 0
    pp = C.clamp(panic_pinch, 0.0, 1.0)
    if pp > 0.01:
        brow_micro = math.sin(t_s * 2.2 + blink_phase) * 0.0005
        # MPFB2: -X is inward toward glabella for oculi01.L; +X is inward for oculi01.R!
        pinch_dx = -0.0022 * pp
        dz_l = float(brow_lift) * 0.0068 + 0.0018 * pp + brow_micro
        dz_r = float(brow_lift) * 0.0066 + 0.0018 * pp - brow_micro * 0.5
        mc.set_bone_char_loc(rig, "oculi01.L", pinch_dx, 0.0, dz_l, frame=frame)
        mc.set_bone_char_loc(rig, "oculi01.R", -pinch_dx, 0.0, dz_r, frame=frame)
        if "oculi02.L" in rig.pose.bones:
            mc.set_bone_char_loc(rig, "oculi02.L", 0.0, 0.0, 0.0030 * pp, frame=frame)
        if "oculi02.R" in rig.pose.bones:
            mc.set_bone_char_loc(rig, "oculi02.R", 0.0, 0.0, 0.0030 * pp, frame=frame)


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
    """Measure exact scaled thigh and shin lengths for 0.000mm floor grounding during knee bends & seated poses."""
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
    Pose athletic pulling, defensive crouched, or seated legs with exact analytical hip drop `drop_z`
    so BOTH boot soles remain 100% flat & grounded on `C.CABIN_FLOOR_Z = 0.00` (zero floating/sinking!).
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
        abd_ry = -sgn * abduct_deg
        toe_out_rz = sgn * 5.0
        _set_char_rot_cont(rig, f"upperleg01.{side}", t_rx, abd_ry, toe_out_rz, prev_quats, frame=frame)
        _set_char_rot_cont(rig, f"lowerleg01.{side}", s_rx, 0.0, 0.0, prev_quats, frame=frame)
        _set_char_rot_cont(rig, f"foot.{side}", f_rx, -abd_ry, 0.0, prev_quats, frame=frame)


def _compute_yank_envelopes(ff: float) -> tuple[float, float, float]:
    """Return `(yank1, yank2, b3_strain)` smooth kinetic-chain effort envelopes (0..1)."""
    yank1 = 0.0
    if 54.0 <= ff <= 122.0:
        u1 = C.smootherstep(54.0, 74.0, ff) * (1.0 - C.smootherstep(100.0, 122.0, ff))
        yank1 = C.clamp(u1, 0.0, 1.0)

    yank2 = 0.0
    if 200.0 <= ff <= 274.0:
        u2 = C.smootherstep(200.0, 222.0, ff) * (1.0 - C.smootherstep(250.0, 274.0, ff))
        yank2 = C.clamp(u2, 0.0, 1.0)

    b3_strain = 0.0
    if 690.0 <= ff <= 880.0:
        u3 = C.smootherstep(690.0, 735.0, ff) * (1.0 - C.smootherstep(830.0, 880.0, ff))
        b3_strain = C.clamp(u3, 0.0, 1.0)

    return yank1, yank2, b3_strain


def _panic_saccade_target(ff: float, phase_off: float = 0.0) -> tuple[float, float]:
    """
    Rapid stepped terror eye saccades darting wildly between open sky -> floor -> camera -> door!
    Returns `(eye_yaw_deg, eye_pitch_deg)` with crisp 3-frame saccade jumps every ~28 frames (0.47s).
    """
    targets = (
        (-11.0, -9.0),   # Open sky / roaring void outside doorway
        (+15.0, +1.5),   # Aft cabin / camera in sheer terror
        (+4.0, +10.5),   # Cabin floor / rushing debris
        (-6.0, -2.5),    # Wide-open buffeting door
        (+14.0, -4.0),   # Camera / co-passenger panic check
        (-12.5, +5.5),   # Lower sky drop outside threshold
    )
    step = (ff + phase_off) / 28.0
    idx = int(math.floor(step))
    frac = step - idx
    u = C.smootherstep(0.0, 0.14, frac)
    y0, p0 = targets[idx % len(targets)]
    y1, p1 = targets[(idx + 1) % len(targets)]
    return (C.lerp(y0, y1, u), C.lerp(p0, p1, u))


def _animate_passenger(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """Animate Hero Passenger (~480 keyframes): dynamic Beat 1 athletic pull + extreme Beat 5/6 terror!"""
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    # ~470 clean keyframes: step=5 globally + dense Beat 1 yanks & Beat 5 climax/panic close-up
    kf_set: set[int] = set(range(1, total_frames + 1, 5))
    kf_set.update(range(60, 118, 3))
    kf_set.update(range(208, 268, 3))
    kf_set.update(range(1284, 1460, 3))
    kf_set.update({
        1, 14, 18, 28, 45, 66, 95, 96, 115, 139, 144, 149, 172, 177, 198, 199,
        212, 245, 265, 290, 300, 301, 600, 601, 720, 785, 850, 900, 901,
        1022, 1027, 1125, 1130, 1200, 1201, 1252, 1275, 1284, 1292, 1296,
        1316, 1318, 1325, 1335, 1345, 1346, 1368, 1376, 1420, 1455, 1456,
        1485, 1530, 1531, 1600, 1680, 1745, 1765, total_frames,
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

        breath_freq = 2.2 if ff <= 1200.0 else (4.2 if ff <= 1620.0 else 3.0)
        breath = math.sin(t_s * breath_freq)
        breath_amp = 1.0 if ff <= 1200.0 else (2.0 if ff <= 1620.0 else 2.2)

        # Defaults
        loc_x = ax0 - 0.18
        loc_y = ay0
        thigh_l_rx, shin_l_rx = -22.0, 34.0
        thigh_r_rx, shin_r_rx = -20.0, 32.0
        abduct_deg = 10.0

        torso_rx = -4.0
        torso_ry = 0.0
        torso_rz = +5.0
        head_pitch = 4.0
        head_yaw = 14.0
        head_roll = 0.0
        eye_pitch = 5.0
        eye_yaw = 4.0
        brow_lift = -0.30
        panic_pinch = 0.0
        jaw_deg = 1.5
        smile = 0.0
        squint_amt = 0.18
        wide_amt = 0.0

        # ── BEAT 1 (1..300): Dynamic Athletic Pulling Stance & Alarmed 3/4 Face! ──
        if ff <= 300.0:
            yank = max(yank1 * 0.92, yank2 * 1.00)
            tremor = (math.sin(ff * 1.75) * 1.6 + math.cos(ff * 2.55) * 0.8) * yank

            # Closer stance (-1.14..-1.17) ensures flexed athletic biceps even at -18° pull-back!
            loc_x = C.lerp(ax0 - 0.18, ax0 - 0.21, yank)
            loc_y = ay0 + 0.015 * yank

            # Deeply bent knees & dropped hips (`upperleg -22°..-28°`, `lowerleg +34°..+44°`)
            thigh_l_rx = C.lerp(-22.0, -27.5, yank)
            shin_l_rx = C.lerp(34.0, 44.0, yank)
            thigh_r_rx = C.lerp(-20.0, -24.5, yank)
            shin_r_rx = C.lerp(32.0, 40.0, yank)
            abduct_deg = C.lerp(10.0, 12.2, yank)

            # Full-weight `-18°` backward pull + open 3/4 chest toward `-Y` camera side!
            torso_rx = C.lerp(-4.5, -18.2, yank) + tremor * 0.55 + 0.9 * breath
            torso_ry = -3.0 * yank + tremor * 0.30
            torso_rz = C.lerp(+4.5, +9.5, yank)

            # Eye saccades dart UP to lightning porthole (f=144) 5 frames AHEAD of head turn!
            eye_porthole = C.smootherstep(139.0, 144.0, ff) * (1.0 - C.smootherstep(171.0, 177.0, ff))
            head_porthole = C.smootherstep(144.0, 152.0, ff) * (1.0 - C.smootherstep(176.0, 186.0, ff))
            eye_flash1 = C.smootherstep(15.0, 19.0, ff) * (1.0 - C.smootherstep(25.0, 32.0, ff))

            # Turn head +22°..+32° toward camera side (`-Y` left turn = +rz!) in Beat 1B/1C!
            u_cam_face = C.smootherstep(36.0, 102.0, ff)
            head_yaw = C.lerp(14.0, 26.5, u_cam_face) + 5.5 * yank - 4.5 * head_porthole
            head_pitch = C.lerp(6.5, -3.5, yank) - 13.5 * head_porthole + tremor * 0.40
            head_roll = -4.2 * yank + 3.0 * head_porthole

            eye_yaw = C.lerp(3.0, 9.0, u_cam_face) + 4.5 * yank - 8.0 * eye_porthole
            eye_pitch = C.lerp(7.5, 2.5, yank) - 16.0 * eye_porthole - 8.5 * eye_flash1

            # Intense furrowed brows (`-0.45`), squinted straining eyes, gritted teeth/tense jaw!
            brow_lift = C.lerp(-0.26, -0.45, yank) + 0.32 * head_porthole
            jaw_deg = C.lerp(1.4, 8.8, yank) + 2.0 * eye_porthole
            smile = -0.24 * yank
            squint_amt = C.lerp(0.18, 0.58, yank) * (1.0 - 0.78 * head_porthole)
            wide_amt = 0.62 * eye_porthole + 0.32 * eye_flash1

        # ── BEATS 2–3 (301..900): Taut Straining Silhouette (150 lbs vs 3 Cybertrucks / 20,000 lbs) ──
        elif ff <= 900.0:
            u_b2_in = C.smootherstep(301.0, 330.0, ff)
            iso_pull = 0.70 + 0.30 * b3_strain
            tremor = math.sin(ff * 1.60) * 1.2 * b3_strain
            loc_x = C.lerp(ax0 - 0.18, ax0 - 0.19, u_b2_in)
            loc_y = C.lerp(ay0, ay0 + 0.012, u_b2_in)
            thigh_l_rx = C.lerp(-22.0, -24.0, u_b2_in)
            shin_l_rx = C.lerp(34.0, 38.0, u_b2_in)
            thigh_r_rx = C.lerp(-20.0, -21.0, u_b2_in)
            shin_r_rx = C.lerp(32.0, 34.0, u_b2_in)
            abduct_deg = C.lerp(10.0, 11.0, u_b2_in)

            torso_rx = C.lerp(-4.5, C.lerp(-12.0, -17.0, b3_strain), u_b2_in) + tremor * 0.45 + 0.8 * breath
            torso_ry = C.lerp(0.0, -2.2 * iso_pull, u_b2_in)
            torso_rz = C.lerp(+4.5, +6.5 * iso_pull, u_b2_in)
            head_pitch = C.lerp(6.5, C.lerp(1.0, -3.5, b3_strain), u_b2_in)
            head_yaw = C.lerp(26.5, C.lerp(20.0, 26.0, b3_strain), u_b2_in)
            head_roll = C.lerp(0.0, -3.0 * iso_pull, u_b2_in)
            eye_pitch = C.lerp(7.5, 4.5, u_b2_in)
            eye_yaw = C.lerp(9.0, 5.5, u_b2_in)
            brow_lift = C.lerp(-0.26, C.lerp(-0.34, -0.45, b3_strain), u_b2_in)
            jaw_deg = C.lerp(1.4, C.lerp(3.5, 7.8, b3_strain), u_b2_in)
            smile = C.lerp(0.0, -0.18 * iso_pull, u_b2_in)
            squint_amt = C.lerp(0.18, C.lerp(0.32, 0.54, b3_strain), u_b2_in)

        # ── BEAT 4 (901..1200): Golden-Hour Descent Re-Grip (35,000 ft -> 700 ft) ──
        elif ff <= 1200.0:
            u_ease = C.smootherstep(901.0, 965.0, ff)
            u_regrip = C.smootherstep(1130.0, 1195.0, ff)
            eye_sun = C.smootherstep(1022.0, 1028.0, ff) * (1.0 - C.smootherstep(1124.0, 1131.0, ff))
            head_sun = C.smootherstep(1027.0, 1036.0, ff) * (1.0 - C.smootherstep(1129.0, 1140.0, ff))

            loc_x = C.lerp(ax0 - 0.19, ax0 - 0.12, u_ease) - 0.03 * u_regrip
            loc_y = C.lerp(ay0 + 0.012, ay0, u_ease)
            thigh_l_rx = C.lerp(-24.0, -18.0, u_ease) - 4.0 * u_regrip
            shin_l_rx = C.lerp(38.0, 30.0, u_ease) + 6.0 * u_regrip
            thigh_r_rx = C.lerp(-21.0, -16.0, u_ease) - 4.0 * u_regrip
            shin_r_rx = C.lerp(34.0, 28.0, u_ease) + 6.0 * u_regrip
            abduct_deg = C.lerp(11.0, 9.0, u_ease) + 1.5 * u_regrip

            torso_rx = C.lerp(-12.0, -1.5, u_ease) + 2.5 * u_regrip + 1.0 * breath
            torso_ry = C.lerp(-1.54, 0.0, u_ease)
            torso_rz = C.lerp(+4.55, +4.0, u_ease) + 3.5 * head_sun
            head_pitch = C.lerp(1.0, 6.0, u_ease) - 13.5 * head_sun + 2.5 * u_regrip
            head_yaw = C.lerp(20.0, 14.0, u_ease) + 8.0 * head_sun
            head_roll = C.lerp(-2.1, 0.0, u_ease) + 2.0 * head_sun
            eye_pitch = C.lerp(4.5, 7.0, u_ease) - 16.0 * eye_sun + 2.0 * u_regrip
            eye_yaw = C.lerp(5.5, 4.0, u_ease) + 6.5 * head_sun
            brow_lift = C.lerp(-0.34, -0.08, u_ease) + 0.18 * head_sun - 0.24 * u_regrip
            jaw_deg = C.lerp(3.5, 1.0, u_ease) + 1.6 * u_regrip
            squint_amt = C.lerp(0.32, 0.14, u_ease) + 0.18 * head_sun

        # ── BEAT 5 (1201..1530): 180° Snap -> Door Blasts Open -> EXTREME "GAND FATT GYI" TERROR! ──
        elif ff <= 1530.0:
            u_snap = C.smootherstep(1252.0, 1292.0, ff)
            u_pull_in = C.smootherstep(1292.0, 1318.0, ff)
            u_blast = C.smootherstep(1316.0, 1358.0, ff)
            u_panic_cu = C.smootherstep(1338.0, 1368.0, ff) * (1.0 - C.smootherstep(1452.0, 1480.0, ff))
            u_wall_brace = C.smootherstep(1455.0, 1488.0, ff)

            # High-frequency 170-mph hurricane wind shudder (multi-harmonic violent buffeting!)
            shudder_a = math.sin(ff * 0.92) * 2.4 + math.cos(ff * 1.78) * 1.3
            shudder_b = math.sin(ff * 1.24 + 0.8) * 2.1 + math.cos(ff * 2.15) * 1.0

            # Exact +C.actor_stagger_x_at(ff) (+0.28m) backward recoil away from blasting doorway!
            pre_blast_x = C.lerp(ax0 - 0.15, ax0, u_pull_in)
            stagger_x = C.actor_stagger_x_at(ff)
            loc_x = pre_blast_x + stagger_x + 0.016 * wind * math.sin(ff * 0.72)
            loc_y = C.lerp(ay0, ay0 - 0.04, u_blast) + 0.010 * wind * math.cos(ff * 0.94)

            # Knees buckle into defensive crouch (`-8cm` drop matching C.actor_eyes_world_at!)
            thigh_l_rx = C.lerp(-22.0, -30.5, u_blast)
            shin_l_rx = C.lerp(36.0, 52.0, u_blast)
            thigh_r_rx = C.lerp(-20.0, -25.5, u_blast)
            shin_r_rx = C.lerp(34.0, 45.5, u_blast)
            abduct_deg = C.lerp(10.5, 13.0, u_blast)

            # Torso whips violently back & sideways in 170-mph blast, then holds braced lean (-14.5°)!
            blast_whip = math.sin(math.pi * C.clamp((ff - 1316.0) / 52.0, 0.0, 1.0)) if 1316.0 <= ff <= 1368.0 else 0.0
            snap_recoil = -3.5 * math.sin(math.pi * C.clamp((ff - 1280.0) / 18.0, 0.0, 1.0)) if 1280.0 <= ff <= 1298.0 else 0.0
            torso_rx = (
                C.lerp(1.0, -5.0, u_snap)
                - 6.5 * u_pull_in
                - 8.5 * u_blast
                - 6.5 * blast_whip
                + 5.5 * u_wall_brace
                + snap_recoil
                + shudder_a * wind
                + 1.3 * breath * breath_amp
            )
            torso_ry = C.lerp(0.0, 3.0, u_snap) - 8.0 * u_blast - 4.0 * blast_whip + shudder_b * 0.85 * wind
            # Open torso toward `-Y` camera during Shot 5C so panicked chest & arms read clearly!
            torso_rz = C.lerp(+4.0, +10.0, u_snap) + 12.0 * u_panic_cu - 8.0 * u_wall_brace + shudder_b * 1.0 * wind

            # Eyes track rising handle 4 frames ahead -> EXTREME WIDE-EYED TERROR + WILD SACCADES!
            eye_handle_up = -10.0 * math.sin(math.pi * C.smootherstep(1248.0, 1288.0, ff))
            head_handle_up = -8.0 * math.sin(math.pi * C.smootherstep(1252.0, 1292.0, ff))
            terror_env = C.smootherstep(1294.0, 1318.0, ff)

            # Head whips wildly between wide-open doorway (`-X`) and cabin aisle (`+Y/-Y`) in disbelief!
            # During Shot 5C (`1346..1455`), keep face dramatically angled `+20°..+28°` toward camera side!
            disbelief_whip_head = 26.0 * math.sin((ff - 1455.0) * 0.095) * u_wall_brace
            disbelief_whip_eye = 14.0 * math.sin((ff - 1450.0) * 0.095) * u_wall_brace  # 5 frames ahead!

            head_pitch = (
                C.lerp(8.5, 1.5, u_snap)
                + head_handle_up
                - 6.5 * blast_whip
                + 2.0 * u_blast
                + shudder_b * 0.9 * wind
            )
            head_yaw = (
                C.lerp(14.0, 18.0, u_snap)
                + 9.5 * u_panic_cu
                + 6.0 * math.sin((ff - 1345.0) * 0.14) * u_panic_cu
                + disbelief_whip_head
                + shudder_a * 0.65 * wind
            )
            head_roll = C.lerp(0.0, -2.5, u_snap) + 8.5 * blast_whip + 7.5 * u_blast + shudder_b * 0.7 * wind

            sac_y, sac_p = _panic_saccade_target(ff, phase_off=0.0)
            eye_pitch = C.lerp(9.0, 2.0, u_snap) + eye_handle_up + sac_p * terror_env
            eye_yaw = C.lerp(4.0, 6.0, u_snap) + sac_y * terror_env + disbelief_whip_eye * 0.45

            # EXTREME FACIAL TERROR:
            #   - Eyebrows rocketed HIGH UP (`brow_lift = +0.92` + inner-brow panic pinch!)
            #   - Upper eyelids WIDE OPEN (`orbicularis03 = -11.5°` via `wide_amt = 1.0`!)
            #   - Mouth wide open in raw terrified scream (`jaw_deg = 12.8°` peak, strictly <= 13.5°!)
            brow_lift = C.lerp(-0.32, +0.92, terror_env)
            panic_pinch = terror_env
            scream_shudder = 0.45 * math.sin(ff * 0.85) * wind
            jaw_peak = C.smootherstep(1295.0, 1335.0, ff)
            jaw_deg = C.clamp(2.6 + 10.2 * jaw_peak - 1.0 * u_wall_brace + scream_shudder, 0.0, 13.5)
            smile = -0.36 * terror_env
            wide_amt = terror_env
            squint_amt = C.lerp(0.14, 0.0, terror_env)

        # ── BEAT 6 (1531..1800): Braced Hard in Gale -> Head-Whipping Disbelief -> Shell-Shocked Survivor! ──
        else:
            u_gale_hold = 1.0 - C.smootherstep(1665.0, 1735.0, ff)
            u_recov = C.smootherstep(1665.0, 1790.0, ff)
            shudder_a = (math.sin(ff * 0.92) * 2.4 + math.cos(ff * 1.78) * 1.3) * wind
            shudder_b = (math.sin(ff * 1.24 + 0.8) * 2.1 + math.cos(ff * 2.15) * 1.0) * wind

            loc_x = ax0 + C.actor_stagger_x_at(ff) + 0.016 * wind * math.sin(ff * 0.72)
            loc_y = C.lerp(ay0 - 0.04, ay0 - 0.02, u_recov) + 0.010 * wind * math.cos(ff * 0.94)

            thigh_l_rx = C.lerp(-30.5, -20.0, u_recov)
            shin_l_rx = C.lerp(52.0, 34.0, u_recov)
            thigh_r_rx = C.lerp(-25.5, -18.0, u_recov)
            shin_r_rx = C.lerp(45.5, 30.0, u_recov)
            abduct_deg = C.lerp(13.0, 9.5, u_recov)

            torso_rx = C.lerp(-14.5, -5.5, u_recov) + shudder_a + 1.3 * breath * breath_amp
            torso_ry = C.lerp(-5.0, -1.5, u_recov) + shudder_b * 0.85
            torso_rz = C.lerp(+2.0, +4.0, u_recov) + shudder_b * 0.85

            # Head keeps whipping between wide-open doorway (-X) & cabin aisle (+Y/-Y) through f=1680!
            disbelief_whip_head = 26.0 * math.sin((ff - 1455.0) * 0.095) * u_gale_hold
            disbelief_whip_eye = 14.0 * math.sin((ff - 1450.0) * 0.095) * u_gale_hold
            sac_y, sac_p = _panic_saccade_target(ff, phase_off=0.0)

            head_pitch = C.lerp(3.5, 1.5, u_recov) + shudder_b * 0.85
            head_yaw = C.lerp(18.0, 14.0, u_recov) + disbelief_whip_head + shudder_a * 0.65
            head_roll = C.lerp(5.0, 1.5, u_recov) + shudder_b * 0.65

            eye_pitch = C.lerp(2.0 + sac_p, 0.5, u_recov)
            eye_yaw = C.lerp(6.0 + sac_y + disbelief_whip_eye * 0.45, 4.0, u_recov)

            brow_lift = C.lerp(+0.92, +0.34, u_recov)
            panic_pinch = C.lerp(1.0, 0.25, u_recov)
            jaw_deg = C.clamp(C.lerp(11.8, 2.2, u_recov) + 0.45 * math.sin(ff * 0.85) * wind, 0.0, 13.5)
            smile = C.lerp(-0.36, 0.0, u_recov)
            wide_amt = C.lerp(1.0, 0.35, u_recov)
            squint_amt = C.lerp(0.0, 0.10, u_recov)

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

        # ── 2. Exact 2-Bone Analytical Arm IK (Handle Lock -> Shock Splay -> Face Clutch -> Wall Brace!) ──
        grip_ctr = Vector((gx, gy, gz))
        u_over = C.smootherstep(78.0, 152.0, handle_rot)
        r_bar_s = C.lerp(+0.070, -0.062, u_over)
        l_bar_s = C.lerp(-0.070, +0.062, u_over)
        arc_over = math.sin(math.pi * u_over)
        l_clear_x = 0.085 * arc_over
        l_clear_y = -0.045 * arc_over

        r_handle_tgt = grip_ctr + bar_dir * r_bar_s + Vector((0.012, 0.0, 0.0))
        l_handle_tgt = grip_ctr + bar_dir * l_bar_s + Vector((0.012 + l_clear_x, l_clear_y, 0.0))

        rot_rad = math.radians(handle_rot)
        palm_r_handle = Vector((0.36, -0.20 * math.sin(rot_rad), -0.90 * math.cos(rot_rad * 0.5) - 0.25)).normalized()
        palm_l_handle = Vector((0.36, +0.20 * math.sin(rot_rad), -0.90 * math.cos(rot_rad * 0.5) - 0.25)).normalized()
        fwd_r_handle = Vector((-0.90, -0.14, -0.32 + 0.42 * math.sin(rot_rad))).normalized()
        fwd_l_handle = Vector((-0.90, +0.14, -0.32 + 0.42 * math.sin(rot_rad))).normalized()

        # Shared Beat 5/6 expressive hand poses
        # (A) Shock-splay chest burst (`f=1318..1345`)
        r_shock_pos = Vector((loc_x - 0.24, loc_y + 0.23, 1.38))
        l_shock_pos = Vector((loc_x - 0.24, loc_y - 0.23, 1.36))
        r_shock_fwd = Vector((-0.25, +0.12, +0.96)).normalized()
        l_shock_fwd = Vector((-0.25, -0.12, +0.96)).normalized()
        r_shock_palm = Vector((-0.94, -0.24, +0.24)).normalized()
        l_shock_palm = Vector((-0.94, +0.24, +0.24)).normalized()

        # (B) Shot 5C Hero Panic Close-Up (`f=1346..1455`):
        #     Right hand frantically clutches far `+Y` temple/hair (eyes & screaming mouth 100% UNOBSTRUCTED!),
        #     Left hand desperately white-knuckles cabin bulkhead assist bar `(-1.12, -0.42, 1.24)`!
        r_clutch_pos = Vector((loc_x - 0.04, loc_y + 0.155, 1.56))
        r_clutch_fwd = Vector((-0.18, -0.45, +0.87)).normalized()
        r_clutch_palm = Vector((-0.25, -0.94, -0.22)).normalized()
        r_clutch_pole = Vector((-0.22, +0.92, -0.30))

        l_rail_pos = Vector(_BULKHEAD_RAIL_WORLD)
        l_rail_fwd = Vector((-0.80, -0.56, -0.20)).normalized()
        l_rail_palm = Vector((+0.42, +0.84, -0.34)).normalized()
        l_rail_pole = Vector((+0.42, -0.68, -0.60))

        # (C) Dual-arm cabin wall/bulkhead gale brace (`f=1456..1680`)
        r_brace_pos = Vector(_FWD_BULKHEAD_BRACE_WORLD)
        r_brace_fwd = Vector((-0.76, +0.60, +0.24)).normalized()
        r_brace_palm = Vector((-0.90, +0.36, -0.24)).normalized()
        r_brace_pole = Vector((+0.40, +0.72, -0.58))

        # Frame 1..28: Rapid decisive grab onto crimson handle
        if ff < 28.0:
            u_grab = C.smootherstep(1.0, 28.0, ff)
            r_tgt = Vector((-1.36, +0.18, 1.15)).lerp(r_handle_tgt, u_grab)
            l_tgt = Vector((-1.36, -0.06, 1.15)).lerp(l_handle_tgt, u_grab)
            r_fwd, l_fwd = fwd_r_handle, fwd_l_handle
            r_palm, l_palm = palm_r_handle, palm_l_handle
            r_pole = Vector((+0.44, +0.78, -0.68))
            l_pole = Vector((+0.44, -0.78, -0.68))
            r_curl = C.lerp(0.35, 0.90, u_grab)
            l_curl = C.lerp(0.35, 0.90, u_grab)
            clav_e_r, clav_e_l = 4.0, 4.0
            clav_p_r, clav_p_l = C.lerp(6.0, 12.0, u_grab), C.lerp(6.0, 12.0, u_grab)
            r_splay, l_splay = 0.15, 0.15

        # Frames 28..1318: BOTH hands locked onto crimson handle with flexed athletic pulling elbows!
        elif ff <= 1318.0:
            yank_tot = max(yank1, yank2, b3_strain * 0.85)
            r_tgt = r_handle_tgt
            l_tgt = l_handle_tgt
            r_fwd, l_fwd = fwd_r_handle, fwd_l_handle
            r_palm, l_palm = palm_r_handle, palm_l_handle
            # Low & wide elbow poles accentuate flexed biceps pulling hard!
            r_pole = Vector((+0.44, +0.78, -0.68))
            l_pole = Vector((+0.44, -0.78, -0.68))
            r_curl = 0.92
            l_curl = C.lerp(0.92, 0.36, math.sin(math.pi * u_over))
            up_lift = math.sin(rot_rad) * 7.5
            clav_e_r = 3.5 + 6.5 * yank_tot + up_lift
            clav_e_l = 3.5 + 6.5 * yank_tot + up_lift * 0.85
            clav_p_r = 11.5 + 6.0 * yank_tot
            clav_p_l = 11.5 + 6.0 * yank_tot
            r_splay, l_splay = 0.06, 0.06

        # Frames 1319..1345: Hands rip off swinging handle -> BOTH fly up in front of chest with SPLAYED TERROR FINGERS!
        elif ff <= 1345.0:
            u_rip = C.smootherstep(1318.0, 1340.0, ff)
            trem = Vector((
                0.015 * math.sin(ff * 1.15),
                0.012 * math.cos(ff * 1.45),
                0.014 * math.sin(ff * 1.65),
            )) * max(0.35, wind)

            r_tgt = r_handle_tgt.lerp(r_shock_pos, u_rip) + trem
            l_tgt = l_handle_tgt.lerp(l_shock_pos, u_rip) - trem * 0.85
            r_fwd = fwd_r_handle.lerp(r_shock_fwd, u_rip).normalized()
            l_fwd = fwd_l_handle.lerp(l_shock_fwd, u_rip).normalized()
            r_palm = palm_r_handle.lerp(r_shock_palm, u_rip).normalized()
            l_palm = palm_l_handle.lerp(l_shock_palm, u_rip).normalized()
            r_pole = Vector((+0.30, +0.84, -0.50))
            l_pole = Vector((+0.30, -0.84, -0.50))
            r_curl = C.lerp(0.88, 0.12, u_rip)
            l_curl = C.lerp(0.88, 0.12, u_rip)
            r_splay = C.lerp(0.08, 0.85, u_rip)
            l_splay = C.lerp(0.08, 0.85, u_rip)
            clav_e_r = C.lerp(5.0, 13.5, u_rip)
            clav_e_l = C.lerp(5.0, 13.5, u_rip)
            clav_p_r = C.lerp(11.0, 7.0, u_rip)
            clav_p_l = C.lerp(11.0, 7.0, u_rip)

        # Frames 1346..1455 (Shot 5C Hero Panic Close-Up!):
        # Right hand frantically clutches side of face & hair (eyes/mouth 100% clear!),
        # Left hand desperately white-knuckles cabin bulkhead assist bar `(-1.12, -0.42, 1.24)`!
        elif ff <= 1455.0:
            u_cu = C.smootherstep(1345.0, 1364.0, ff)
            trem_r = Vector((
                0.012 * math.sin(ff * 1.25),
                0.008 * math.cos(ff * 1.62),
                0.014 * math.sin(ff * 1.48),
            )) * wind

            r_tgt = r_shock_pos.lerp(r_clutch_pos, u_cu) + trem_r
            r_fwd = r_shock_fwd.lerp(r_clutch_fwd, u_cu).normalized()
            r_palm = r_shock_palm.lerp(r_clutch_palm, u_cu).normalized()
            r_pole = Vector((+0.30, +0.84, -0.50)).lerp(r_clutch_pole, u_cu).normalized()
            r_curl = C.lerp(0.12, 0.42, u_cu)
            r_splay = C.lerp(0.85, 0.38, u_cu)
            clav_e_r = C.lerp(13.5, 14.5, u_cu)
            clav_p_r = C.lerp(7.0, 6.0, u_cu)

            l_tgt = l_shock_pos.lerp(l_rail_pos, u_cu)
            l_fwd = l_shock_fwd.lerp(l_rail_fwd, u_cu).normalized()
            l_palm = l_shock_palm.lerp(l_rail_palm, u_cu).normalized()
            l_pole = Vector((+0.30, -0.84, -0.50)).lerp(l_rail_pole, u_cu).normalized()
            l_curl = C.lerp(0.12, 0.95, u_cu)
            l_splay = C.lerp(0.85, 0.05, u_cu)
            clav_e_l = C.lerp(13.5, 4.0, u_cu)
            clav_p_l = C.lerp(7.0, 12.0, u_cu)

        # Frames 1456..1680: BOTH arms brace hard against cabin wall/bulkhead into the 170-mph gale!
        elif ff <= 1680.0:
            u_br = C.smootherstep(1455.0, 1484.0, ff)
            trem_w = Vector((
                0.006 * math.sin(ff * 1.05),
                0.006 * math.cos(ff * 1.32),
                0.007 * math.sin(ff * 1.48),
            )) * wind

            r_tgt = r_clutch_pos.lerp(r_brace_pos, u_br) + trem_w
            r_fwd = r_clutch_fwd.lerp(r_brace_fwd, u_br).normalized()
            r_palm = r_clutch_palm.lerp(r_brace_palm, u_br).normalized()
            r_pole = r_clutch_pole.lerp(r_brace_pole, u_br).normalized()
            r_curl = C.lerp(0.42, 0.14, u_br)
            r_splay = C.lerp(0.38, 0.45, u_br)
            clav_e_r = C.lerp(14.5, 4.5, u_br)
            clav_p_r = C.lerp(6.0, 12.5, u_br)

            l_tgt = l_rail_pos
            l_fwd = l_rail_fwd
            l_palm = l_rail_palm
            l_pole = l_rail_pole
            l_curl = 0.94
            l_splay = 0.05
            clav_e_l = 4.0
            clav_p_l = 12.0

        # Frames 1681..1800: Wind eases slightly -> still anchored to bulkhead in stunned survivor recovery
        else:
            u_end = C.smootherstep(1680.0, 1785.0, ff)
            r_steady_pos = Vector((loc_x - 0.24, loc_y + 0.28, 1.22 + 0.015 * breath))
            r_tgt = r_brace_pos.lerp(r_steady_pos, u_end)
            r_fwd = r_brace_fwd.lerp(Vector((-0.80, +0.34, -0.48)).normalized(), u_end).normalized()
            r_palm = r_brace_palm.lerp(Vector((-0.34, -0.72, -0.60)).normalized(), u_end).normalized()
            r_pole = r_brace_pole.lerp(Vector((+0.44, +0.72, -0.54)).normalized(), u_end).normalized()
            r_curl = C.lerp(0.14, 0.34, u_end)
            r_splay = C.lerp(0.45, 0.16, u_end)
            clav_e_r = C.lerp(4.5, 2.5, u_end)
            clav_p_r = C.lerp(12.5, 7.0, u_end)

            l_tgt = l_rail_pos
            l_fwd = l_rail_fwd
            l_palm = l_rail_palm
            l_pole = l_rail_pole
            l_curl = 0.88
            l_splay = 0.06
            clav_e_l = 3.2
            clav_p_l = 10.0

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

        # ── 3. Extreme Living Facial Acting, Wide Terror Eyes, Panic Brow Pinch & Strictly Clamped Jaw ──
        mc.apply_facial_acting(
            rig,
            t=t_s,
            frame=f,
            jaw_open_deg=C.clamp(jaw_deg, 0.0, 13.5),
            brow_lift=brow_lift,
            smile=smile,
            blink_period=3.2,
            blink_phase=0.65,
            eye_yaw_deg=eye_yaw,
            eye_pitch_deg=eye_pitch,
            lip_narrow=0.28 if 1296.0 <= ff <= 1560.0 else 0.0,
        )
        _apply_eyelids_and_panic_face(
            rig=rig,
            t_s=t_s,
            frame=f,
            eye_pitch_deg=eye_pitch,
            squint_amt=squint_amt,
            wide_amt=wide_amt,
            brow_lift=brow_lift,
            panic_pinch=panic_pinch,
            blink_period=3.2,
            blink_phase=0.65,
        )


def _animate_co_passenger(
    rig: bpy.types.Object,
    base_z: float,
    total_frames: int,
) -> None:
    """
    Animate `Seated_Passenger_B` (~220 keyframes) seated in Row 12 port exit seat (`C.COPAX_POS`, facing `+Y`):
      - Beats 1–4: Leaning forward nervously watching hero passenger yank the door, gripping armrests!
      - Beats 5–6 (`f >= 1300`): Hurls BOTH hands up over head/face in sheer panic, ducks forward into
        terrified brace position (`spine +28°`), jaw wide in a scream (`12.0°`), wide staring eyes
        (`-11.5°`), shaking violently in the 170-mph cabin wind!
    """
    l_thigh, l_shin = _measure_leg_lengths(rig)
    prev_quats: dict[str, Quaternion] = {}

    # ~215 clean keyframes: step=14 globally + dense Beat 5 panic explosion & wind-shake
    kf_set: set[int] = set(range(1, total_frames + 1, 14))
    kf_set.update(range(1296, 1480, 4))
    kf_set.update(range(1480, 1680, 10))
    kf_set.update({
        1, 28, 66, 95, 144, 212, 245, 300, 600, 900, 1200,
        1284, 1296, 1300, 1318, 1332, 1345, 1376, 1420, 1455, 1530, 1680, total_frames,
    })
    all_kfs = sorted(f for f in kf_set if 1 <= f <= total_frames)

    cx0, cy0 = C.COPAX_POS[0], C.COPAX_POS[1]
    # Seat armrest world anchors for Row 12 port seat centered at (-1.10, -1.42) facing +Y:
    # Left (-X window side), Right (+X aisle side)
    l_armrest_pos = Vector((cx0 - 0.21, cy0 + 0.16, 0.635))
    r_armrest_pos = Vector((cx0 + 0.21, cy0 + 0.16, 0.635))

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)
        wind = C.windstorm_intensity_at(ff)
        yank1, yank2, _b3 = _compute_yank_envelopes(ff)

        breath_freq = 2.4 if ff < 1300.0 else 4.6
        breath = math.sin(t_s * breath_freq + 0.9)

        # Seated grounded legs: thighs forward (-84°), shins vertical (+82°), boots flat on Z=0.00!
        # Analytical drop_z ≈ 0.38m places hips cleanly on seat cushion & eyes at Z ≈ 1.24m!
        thigh_rx = -84.0
        shin_rx = +82.0
        abduct_deg = 7.0

        # Beats 1–4 (`f < 1300`): Seated upright leaning forward nervously watching the hero yank the door!
        if ff < 1300.0:
            alarm = max(yank1 * 0.85, yank2 * 1.0, C.smootherstep(1252.0, 1298.0, ff))
            jolt = math.sin(ff * 1.35) * 0.9 * alarm

            # Forward nervous lean (`+10°..+14°`), angled slightly left (`+rz`) toward port door!
            torso_rx = C.lerp(9.5, 14.5, alarm) + 0.8 * breath + jolt * 0.4
            torso_ry = -1.5 * alarm
            torso_rz = C.lerp(+4.0, +7.5, alarm)

            head_pitch = C.lerp(-5.0, -9.0, alarm) + jolt * 0.3
            head_yaw = C.lerp(+5.0, +10.0, alarm)
            head_roll = -2.0 * alarm

            eye_pitch = C.lerp(-4.0, -7.5, alarm)
            eye_yaw = C.lerp(+4.0, +9.0, alarm)

            brow_lift = C.lerp(+0.30, +0.62, alarm)
            panic_pinch = 0.25 + 0.45 * alarm
            jaw_deg = C.clamp(C.lerp(1.8, 6.2, alarm), 0.0, 12.8)
            smile = -0.15 * alarm
            wide_amt = C.lerp(0.35, 0.72, alarm)
            squint_amt = 0.0

            l_tgt = l_armrest_pos + Vector((0.0, 0.010 * alarm, 0.005 * alarm))
            r_tgt = r_armrest_pos + Vector((0.0, 0.010 * alarm, 0.005 * alarm))
            # Forward is +Y! Hands point +Y gripping armrests, palms down (-Z)
            l_fwd = Vector((0.05, +0.96, -0.26)).normalized()
            r_fwd = Vector((-0.05, +0.96, -0.26)).normalized()
            l_palm = Vector((+0.20, -0.24, -0.95)).normalized()
            r_palm = Vector((-0.20, -0.24, -0.95)).normalized()
            l_pole = Vector((-0.68, -0.45, -0.58))
            r_pole = Vector((+0.68, -0.45, -0.58))
            l_curl = C.lerp(0.76, 0.92, alarm)
            r_curl = C.lerp(0.76, 0.92, alarm)
            l_splay, r_splay = 0.08, 0.08
            clav_e_l, clav_e_r = 2.0 + 3.5 * alarm, 2.0 + 3.5 * alarm
            clav_p_l, clav_p_r = 6.0 + 4.0 * alarm, 6.0 + 4.0 * alarm

        # Beats 5–6 (`f >= 1300`): DOOR EXPLODES OPEN -> HURLS HANDS OVER HEAD/FACE, DUCKS +28° & SCREAMS!
        else:
            u_throw = C.smootherstep(1300.0, 1330.0, ff)
            u_duck = C.smootherstep(1318.0, 1368.0, ff)
            u_ease_end = C.smootherstep(1680.0, 1790.0, ff)

            shudder_a = (math.sin(ff * 1.08) * 2.5 + math.cos(ff * 1.92) * 1.2) * max(0.35, wind)
            shudder_b = (math.sin(ff * 1.42 + 0.5) * 2.2 + math.cos(ff * 2.30) * 1.0) * max(0.35, wind)

            # Ducks forward into terrified brace position (`spine +28°`!), shaking violently in 170-mph wind!
            torso_rx = C.lerp(14.5, 28.0, u_duck) - 9.0 * u_ease_end + shudder_a * 0.9 + 1.4 * breath
            torso_ry = C.lerp(-1.5, +4.5, u_duck) + shudder_b * 0.75
            torso_rz = C.lerp(+7.5, +12.0, u_duck) - 4.0 * u_ease_end + shudder_b * 0.85

            # Head ducks slightly yet peeks toward open doorway/aisle in raw terror
            head_pitch = C.lerp(-9.0, +4.0, u_duck) + shudder_b * 0.75
            head_yaw = C.lerp(+10.0, +14.0, u_duck) + 7.0 * math.sin((ff - 1330.0) * 0.11) * (1.0 - u_ease_end)
            head_roll = -5.5 * u_duck + shudder_a * 0.65

            sac_y, sac_p = _panic_saccade_target(ff, phase_off=15.0)
            eye_pitch = C.lerp(-7.0, sac_p * 0.75, u_throw)
            eye_yaw = C.lerp(+8.0, sac_y * 0.85, u_throw)

            # Wide screaming terror (`jaw = 12.0°`, `wide_amt = 1.0`, `brow_lift = +0.90`!)
            brow_lift = C.lerp(+0.62, +0.90, u_throw) - 0.25 * u_ease_end
            panic_pinch = C.lerp(0.70, 1.0, u_throw) - 0.35 * u_ease_end
            jaw_deg = C.clamp(
                C.lerp(6.2, 12.0, u_throw) - 4.5 * u_ease_end + 0.45 * math.sin(ff * 0.95) * wind,
                0.0,
                12.8,
            )
            smile = -0.34 * (1.0 - 0.5 * u_ease_end)
            wide_amt = C.lerp(0.72, 1.0, u_throw) - 0.30 * u_ease_end
            squint_amt = 0.0

            # Hurls BOTH hands up over head/face in sheer panic!
            # Stage 1 (`1300..1330`): Splayed-finger shock throw straight up!
            # Stage 2 (`1330..1800`): Hands clutch/shield sides of head & brow in terrified brace!
            trem_l = Vector((0.012 * math.sin(ff * 1.3), 0.010 * math.cos(ff * 1.6), 0.012 * math.sin(ff * 1.8))) * wind
            trem_r = Vector((-0.012 * math.cos(ff * 1.2), 0.010 * math.sin(ff * 1.5), 0.012 * math.cos(ff * 1.7))) * wind

            l_burst_pos = Vector((cx0 - 0.24, cy0 + 0.36, 1.18))
            r_burst_pos = Vector((cx0 + 0.24, cy0 + 0.36, 1.18))
            l_head_pos = Vector((cx0 - 0.16, cy0 + 0.34, 1.15 - 0.03 * u_ease_end))
            r_head_pos = Vector((cx0 + 0.16, cy0 + 0.34, 1.15 - 0.03 * u_ease_end))

            u_clutch = C.smootherstep(1328.0, 1365.0, ff)
            l_tgt = l_armrest_pos.lerp(l_burst_pos.lerp(l_head_pos, u_clutch), u_throw) + trem_l
            r_tgt = r_armrest_pos.lerp(r_burst_pos.lerp(r_head_pos, u_clutch), u_throw) + trem_r

            l_fwd = Vector((0.05, +0.96, -0.26)).lerp(Vector((+0.42, -0.25, +0.87)), u_throw).normalized()
            r_fwd = Vector((-0.05, +0.96, -0.26)).lerp(Vector((-0.42, -0.25, +0.87)), u_throw).normalized()
            l_palm = Vector((+0.20, -0.24, -0.95)).lerp(Vector((+0.88, -0.35, -0.32)), u_throw).normalized()
            r_palm = Vector((-0.20, -0.24, -0.95)).lerp(Vector((-0.88, -0.35, -0.32)), u_throw).normalized()
            l_pole = Vector((-0.78, +0.42, -0.45))
            r_pole = Vector((+0.78, +0.42, -0.45))

            l_curl = C.lerp(0.90, C.lerp(0.10, 0.38, u_clutch), u_throw)
            r_curl = C.lerp(0.90, C.lerp(0.10, 0.38, u_clutch), u_throw)
            l_splay = C.lerp(0.08, C.lerp(0.88, 0.42, u_clutch), u_throw)
            r_splay = C.lerp(0.08, C.lerp(0.88, 0.42, u_clutch), u_throw)
            clav_e_l = C.lerp(4.0, 14.0, u_throw)
            clav_e_r = C.lerp(4.0, 14.0, u_throw)
            clav_p_l = C.lerp(8.0, 10.0, u_throw)
            clav_p_r = C.lerp(8.0, 10.0, u_throw)

        _apply_grounded_stance(
            rig=rig,
            base_z=base_z,
            l_thigh=l_thigh,
            l_shin=l_shin,
            loc_x=cx0,
            loc_y=cy0,
            thigh_l_rx=thigh_rx,
            shin_l_rx=shin_rx,
            thigh_r_rx=thigh_rx,
            shin_r_rx=shin_rx,
            abduct_deg=abduct_deg,
            prev_quats=prev_quats,
            frame=f,
        )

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

        mc.apply_facial_acting(
            rig,
            t=t_s,
            frame=f,
            jaw_open_deg=C.clamp(jaw_deg, 0.0, 12.8),
            brow_lift=brow_lift,
            smile=smile,
            blink_period=3.5,
            blink_phase=1.85,
            eye_yaw_deg=eye_yaw,
            eye_pitch_deg=eye_pitch,
            lip_narrow=0.25 if ff >= 1300.0 else 0.0,
        )
        _apply_eyelids_and_panic_face(
            rig=rig,
            t_s=t_s,
            frame=f,
            eye_pitch_deg=eye_pitch,
            squint_amt=squint_amt,
            wide_amt=wide_amt,
            brow_lift=brow_lift,
            panic_pinch=panic_pinch,
            blink_period=3.5,
            blink_phase=1.85,
        )


def build_passenger(
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build, dress, shade, and animate BOTH V14 4K MakeHuman MPFB2 Airplane Passengers:
      1. `Cabin_Passenger` (Hero Passenger standing at `C.ACTOR_POS`, pulling door & extreme Beat 5/6 panic)
      2. `Seated_Passenger_B` (Reacting Co-Passenger seated in Row 12 port exit seat at `C.COPAX_POS`)
    Returns `{"rig", "body", "equipped", "accessories", "height", "base_z", "co_passenger"}`.
    """
    # ── 1. Hero Passenger (`Cabin_Passenger`) ──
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

    _tune_v14_eyes_hair_and_wardrobe(
        equipped,
        iris_major=(0.18, 0.27, 0.34),
        iris_minor=(0.065, 0.105, 0.145),
        iris_s4=(0.024, 0.042, 0.062),
        shirt_rgb_a=(0.045, 0.068, 0.115),
        shirt_rgb_b=(0.024, 0.038, 0.068),
        pants_rgb_a=(0.24, 0.21, 0.17),
        pants_rgb_b=(0.16, 0.14, 0.11),
        shoe_rgb_a=(0.058, 0.034, 0.020),
        shoe_rgb_b=(0.032, 0.018, 0.011),
    )
    _apply_underclothes_shrink(body, rig)
    M.warm_grade_mpfb_skin(body, gamma=1.08, saturation=1.06, value=0.92)
    accessories = _build_traveler_accessories(rig, col)
    _animate_passenger(rig, base_z=base_z, total_frames=total_frames)

    # ── 2. Second Reacting 4K MPFB2 Passenger (`Seated_Passenger_B`) at `C.COPAX_POS` ──
    co_res = mc.create_realistic_scientist(
        name="Seated_Passenger_B",
        floor_z=C.ACTOR_FLOOR_Z,
        start_xy=(C.COPAX_POS[0], C.COPAX_POS[1]),
        yaw_deg=C.COPAX_YAW_DEG,
        cfg=_copax_cfg(),
    )
    co_rig: bpy.types.Object = co_res["rig"]
    co_body: bpy.types.Object = co_res["body"]
    co_equipped: dict[str, bpy.types.Object] = co_res["equipped"]
    co_base_z: float = float(co_res.get("base_z", co_rig.location.z))

    _link_obj(co_rig, col)
    _link_obj(co_body, col)
    for obj in co_equipped.values():
        if obj is not None:
            _link_obj(obj, col)
    bpy.context.view_layer.update()

    _tune_v14_eyes_hair_and_wardrobe(
        co_equipped,
        iris_major=(0.24, 0.15, 0.08),
        iris_minor=(0.10, 0.06, 0.03),
        iris_s4=(0.042, 0.024, 0.012),
        shirt_rgb_a=(0.26, 0.055, 0.045),
        shirt_rgb_b=(0.17, 0.032, 0.026),
        pants_rgb_a=(0.035, 0.052, 0.095),
        pants_rgb_b=(0.020, 0.030, 0.058),
        shoe_rgb_a=(0.045, 0.032, 0.025),
        shoe_rgb_b=(0.025, 0.017, 0.012),
    )
    _apply_underclothes_shrink(co_body, co_rig)
    M.warm_grade_mpfb_skin(co_body, gamma=1.06, saturation=1.05, value=0.90)
    co_accessories = _build_wrist_cuffs(
        co_rig,
        col,
        prefix="CoPax_Burgundy",
        rgb_a=(0.24, 0.050, 0.042),
        rgb_b=(0.15, 0.028, 0.024),
    )
    _animate_co_passenger(co_rig, base_z=co_base_z, total_frames=total_frames)

    return {
        "rig": rig,
        "body": body,
        "equipped": equipped,
        "accessories": accessories,
        "height": float(res.get("height", C.ACTOR_HEIGHT_M)),
        "base_z": base_z,
        "co_passenger": {
            "rig": co_rig,
            "body": co_body,
            "equipped": co_equipped,
            "accessories": co_accessories,
            "height": float(co_res.get("height", 1.74)),
            "base_z": co_base_z,
        },
    }
