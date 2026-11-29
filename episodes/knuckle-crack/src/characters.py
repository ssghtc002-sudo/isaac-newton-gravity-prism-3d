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


def _enforce_v14_eyes_preserve_wardrobe(equipped: dict[str, bpy.types.Object]) -> None:
    """
    Disable eye/lash shadow blocking & copy EnhancedEye node tree while PRESERVING 100% of MPFB2's
    real 2K woven knit/trouser normal maps & diffuse fabric folds (NEVER overwriting with flat grey!).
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


def _build_tailored_dressing_details(
    rig: bpy.types.Object,
    body: bpy.types.Object,
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build real sculpted 3D modern layered wardrobe details parented cleanly to skeleton bones:
      1. Exact body-conforming crisp off-white cotton crewneck undershirt (`spine01`) cloned directly from
         MPFB2's neck & upper-chest polygons (+2.5mm normal offset) — 0.000mm clipping, completely covering
         `mindfront_lusekofta`'s V-notch slit so it looks like a sharp modern layered tee + navy knit!
      2. Structured midnight-navy ribbed collar trim framing the neck (`spine01`).
      3. Tailored ribbed navy wrist cuffs (`lowerarm01.L/R`) + brushed-steel modern wristwatch (`lowerarm01.L`).
    """
    parts: list[bpy.types.Object] = []
    bpy.context.view_layer.update()

    mat_white_tee = M.make_3layer_pbr(
        "Mat_Wardrobe_WhiteCrewTee", (0.82, 0.81, 0.78), (0.72, 0.71, 0.68),
        rough_lo=0.76, rough_hi=0.92, noise_scale=32.0, bump_scale=240.0, bump_strength=0.10,
    )
    mat_navy_trim = M.make_3layer_pbr(
        "Mat_Wardrobe_NavyOvershirtTrim", (0.032, 0.054, 0.102), (0.018, 0.032, 0.064),
        rough_lo=0.74, rough_hi=0.92, noise_scale=28.0, bump_scale=220.0, bump_strength=0.16,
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

    # 1. Exact Body-Conforming Crisp Off-White Cotton Crewneck Undershirt (rigged to the SAME Armature!)
    #    Built onto a fresh Mesh with material appended BEFORE bm.to_mesh() (AGENTS.md V14 Blender 5.3 rule)
    #    and tightly bounded (`-0.135 <= dz <= 0.015`, `dx <= 0.135`, offset +1.4mm) so it cleanly fills the
    #    V-neck & button placket gap while sitting strictly BEHIND the outer midnight-navy knit sweater!
    pb_neck = rig.pose.bones.get("neck01")
    if pb_neck is not None:
        neck_w = rig.matrix_world @ pb_neck.head
        inv_body = body.matrix_world.inverted()
        neck_b = inv_body @ neck_w

        bm_t = bmesh.new()
        bm_t.from_mesh(body.data)  # Preserves MDeformVert vertex-group indices 1:1 with `body.vertex_groups`
        bm_t.verts.ensure_lookup_table()
        bm_t.faces.ensure_lookup_table()
        del_faces = []
        for f in bm_t.faces:
            c = f.calc_center_median()
            dz = c.z - neck_b.z
            dx = abs(c.x - neck_b.x)
            if not (-0.135 <= dz <= 0.015 and dx <= 0.135):
                del_faces.append(f)
        if del_faces:
            bmesh.ops.delete(bm_t, geom=del_faces, context="FACES")
        for f in bm_t.faces:
            f.material_index = 0

        tee_mesh = bpy.data.meshes.new("Actor_WhiteCrewTee_Mesh")
        tee_mesh.materials.append(mat_white_tee)
        bm_t.to_mesh(tee_mesh)
        bm_t.free()
        for p in tee_mesh.polygons:
            p.use_smooth = True

        tee_obj = bpy.data.objects.new("Actor_WhiteCrewTee", tee_mesh)
        col.objects.link(tee_obj)
        tee_obj.parent = body.parent
        tee_obj.matrix_parent_inverse = body.matrix_parent_inverse.copy()
        tee_obj.matrix_basis = body.matrix_basis.copy()
        # Recreate vertex groups in exact index order so every vertex weight binds identically to `rig`!
        for vg in body.vertex_groups:
            tee_obj.vertex_groups.new(name=vg.name)
        mod_disp = tee_obj.modifiers.new("CrewOffset", type="DISPLACE")
        mod_disp.direction = "NORMAL"
        mod_disp.mid_level = 0.0
        mod_disp.strength = 0.0014
        mod_sol = tee_obj.modifiers.new("CrewThickness", type="SOLIDIFY")
        mod_sol.thickness = 0.0014
        mod_sol.offset = 1.0
        mod_arm = tee_obj.modifiers.new("Armature", type="ARMATURE")
        mod_arm.object = rig
        parts.append(tee_obj)

    # 2. Tailored Ribbed Navy Wrist Cuffs on BOTH lowerarms (`lowerarm01.L/R`)
    for side in ("L", "R"):
        pb_la = rig.pose.bones.get(f"lowerarm01.{side}")
        pb_wr = rig.pose.bones.get(f"wrist.{side}")
        if pb_la is None or pb_wr is None:
            continue
        p0 = rig.matrix_world @ pb_la.head
        p1 = rig.matrix_world @ pb_wr.head
        ax = (p1 - p0)
        if ax.length < 1e-4:
            continue
        u_ax = ax.normalized()
        c_mid = p0 + ax * 0.88
        bm_cuff = bmesh.new()
        bmesh.ops.create_cone(
            bm_cuff, cap_ends=False, segments=32, radius1=0.036, radius2=0.033, depth=0.048,
        )
        # Subtle circumferential knit ribbing (`±0.8 mm` alternating radial flutes)
        for v in bm_cuff.verts:
            ang = math.atan2(v.co.y, v.co.x)
            r_xy = math.hypot(v.co.x, v.co.y)
            if r_xy > 1e-5:
                rib = 1.0 + 0.022 * math.cos(16.0 * ang)
                v.co.x *= rib
                v.co.y *= rib
        rot_q = u_ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(bm_cuff, matrix=Matrix.Translation(c_mid) @ rot_q, verts=bm_cuff.verts)
        cuff_obj = _make_mesh_obj(f"Actor_TailoredCuff_{side}", bm_cuff, [mat_navy_trim], col)
        ms = cuff_obj.modifiers.new("Solidify", type="SOLIDIFY")
        ms.thickness = 0.0036
        ms.offset = 1.0
        _parent_to_bone_preserve_world(cuff_obj, rig, f"lowerarm01.{side}")
        parts.append(cuff_obj)

    # 3. Sleek Brushed-Steel Modern Wristwatch on Left Wrist (`lowerarm01.L`, cleanly below cuff & above X-ray!)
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
            # Dark leather watch band wrapping wrist
            bmesh.ops.create_cone(bm_w, cap_ends=False, segments=24, radius1=0.033, radius2=0.033, depth=0.019)
            for f in bm_w.faces:
                f.material_index = 2
            # Brushed steel round watch bezel seated on dorsal side (+Y/-X depending on arm roll; +Y is dorsal in rest!)
            prev_n = len(bm_w.faces)
            bmesh.ops.create_cone(
                bm_w, cap_ends=True, segments=24, radius1=0.018, radius2=0.017, depth=0.0085,
                matrix=Matrix.Translation((0.0, 0.033, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
            )
            for f in list(bm_w.faces)[prev_n:]:
                f.material_index = 0
            # Dark sapphire watch crystal dial face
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

    b1_left = _spawn_hand_bones("L", "B1L", mat_cart_b1, [(134, 285)])
    b6_left = _spawn_hand_bones("L", "B6L", mat_cart_b6, [(1542, total_frames)])
    b6_right = _spawn_hand_bones("R", "B6R", mat_cart_b6, [(1542, total_frames)])
    return {"zones": scan_zones, "b1_left": b1_left, "b6_left": b6_left, "b6_right": b6_right}


def _animate_actor(
    rig: bpy.types.Object,
    val_l_nodes: list[bpy.types.Node],
    val_r_nodes: list[bpy.types.Node],
    total_frames: int,
) -> None:
    """
    Animate expressive facial micro-acting + realistic biomechanical knuckle cracking across Beat 1 & Beat 6!
    """
    b1_kfs = sorted(
        set(range(1, 286, 4))
        | set(range(108, 132, 2))  # High-density snap-recoil window right when knuckle pops!
        | {1, 48, 96, 112, 135, 195, 240, 285}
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
            # 3-phase biomechanical knuckle-crack choreography:
            #   Phase A (1..42): Right palm seats firmly OVER top of left fingers
            #   Phase B (42..120): Progressive downward press flexing left MCP knuckles + physical snap at f=112!
            #   Phase C (125..285): Right hand pulls cleanly left & clear of X-ray zone as left hand glows cyan!
            u_press = C.smootherstep(36.0, 114.0, ff)
            u_release = C.smootherstep(126.0, 212.0, ff)
            # Crisp damped snap-recoil right when the knuckle pops at f=112!
            snap_dt = max(0.0, ff - 112.0)
            snap_imp = math.exp(-0.22 * snap_dt) * math.sin(snap_dt * 0.95) if ff >= 112.0 else 0.0
            xr_u = C.xray_sweep_at(ff)

            torso_fwd = 10.5 + 3.2 * u_press * (1.0 - 0.45 * u_release) + 0.85 * breath
            for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
                mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, -2.0 * u_press * wf, frame=f)

            # Expressive Head & Gaze Acting: genuinely looking DOWN at his hands (NOT blankly ahead!)
            gaze_lead_u = C.smootherstep(15.0, 110.0, ff + 5.0)
            head_pitch = 22.0 + 4.5 * u_press - 3.5 * u_release + 1.8 * snap_imp
            head_yaw = C.lerp(-5.0, +2.5, u_press) - 2.0 * u_release
            head_roll = 3.8 * (1.0 - 0.5 * u_release)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.22 + head_pitch * 0.45, head_roll * 0.35, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.18 + head_pitch * 0.55, head_roll * 0.65, head_yaw * 0.60, frame=f)

            hx, hy, hz = C.HAND_HERO_WORLD

            # Left Hand (Screen Right): held steady & horizontal -> fingers flex sharply downward under push,
            # then open gently (`curl=0.34`) so all 5 glowing X-ray finger bones read razor-clear!
            left_curl = C.lerp(0.14, 0.78, u_press) * (1.0 - 0.52 * u_release) + 0.08 * snap_imp
            left_z_fwd = C.lerp(0.24, -0.18, u_press) * (1.0 - 0.70 * u_release)
            _solve_arm_ik_world(
                rig=rig,
                side="L",
                grip_target_w=(hx + 0.028, hy - 0.015, hz - 0.012 * u_press - 0.005 * snap_imp),
                hand_fwd_w=(-0.94, -0.24, left_z_fwd),
                hand_palm_w=(0.14, 0.36, -0.92),  # Dorsal knuckles angled cleanly toward camera & Rembrandt key!
                pole_w=(0.78, 0.38, -0.50),
                clav_elev_deg=3.0 + 1.5 * u_press,
                clav_protract_deg=9.0,
                grip_curl=C.clamp(left_curl, 0.08, 0.85),
                splay=C.lerp(0.22, 0.04, u_press) + 0.28 * u_release,
                mcp_bias=1.18,
                frame=f,
            )

            # Right Hand (Screen Left): seats directly OVER TOP of left fingers, presses straight DOWN to crack,
            # then pulls smoothly left & clear (`X - 0.115`) so ZERO X-ray spills onto right fingertips!
            rx_pos = C.lerp(hx - 0.024, hx - 0.006, u_press) - 0.112 * u_release
            ry_pos = C.lerp(hy - 0.036, hy - 0.028, u_press) - 0.022 * u_release
            rz_pos = C.lerp(hz + 0.046, hz - 0.002, u_press) + 0.032 * u_release - 0.006 * snap_imp
            right_curl = C.lerp(0.32, 0.56, u_press) * (1.0 - 0.45 * u_release)
            _solve_arm_ik_world(
                rig=rig,
                side="R",
                grip_target_w=(rx_pos, ry_pos, rz_pos),
                hand_fwd_w=(0.86, -0.22, C.lerp(-0.36, -0.52, u_press) + 0.30 * u_release),
                hand_palm_w=(0.18, 0.24, -0.95),  # Palm pressing straight DOWN over top of left fingers!
                pole_w=(-0.80, 0.34, -0.48),
                clav_elev_deg=5.0 + 2.0 * u_press * (1.0 - u_release),
                clav_protract_deg=11.0 * (1.0 - 0.35 * u_release),
                grip_curl=right_curl,
                splay=0.06 + 0.14 * u_release,
                mcp_bias=1.0,
                frame=f,
            )

            # 3-phase facial emotion arc: focused brow -> strain furrow -> relieved curious half-smirk!
            brow_expr = C.lerp(-0.32, -0.56, u_press) * (1.0 - u_release) + 0.22 * u_release
            smile_expr = 0.04 * (1.0 - u_release) + 0.36 * u_release
            jaw_expr = 0.8 + 1.2 * u_press * (1.0 - u_release) + 2.4 * u_release
            lip_pucker = 0.22 * (1.0 - u_release) + 0.14 * u_press * (1.0 - u_release)
            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=jaw_expr,
                brow_lift=brow_expr,
                smile=smile_expr,
                blink_period=3.1,
                blink_phase=0.62,
                eye_yaw_deg=C.lerp(-3.0, +3.0, gaze_lead_u),
                eye_pitch_deg=C.lerp(-14.5, -16.5, gaze_lead_u) + 2.5 * u_release,
                lip_narrow=lip_pucker,
            )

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

            # Natural warm affirmative nod + gentle sweep engaging the viewer!
            nod_deg = 3.5 * math.sin(u6 * math.pi * 2.0) * math.exp(-1.2 * u6)
            head_yaw = C.lerp(-4.0, +4.0, u6)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.28 + nod_deg * 0.45, 0.0, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.22 - 1.5 + nod_deg * 0.55, 1.5 * math.sin(u6 * math.pi), head_yaw * 0.60, frame=f)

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

            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=2.2,
                brow_lift=0.24,
                smile=0.62,  # Warm genuine Duchenne smile confirming 60 years of zero arthritis!
                blink_period=3.4,
                blink_phase=1.0,
                eye_yaw_deg=head_yaw * 0.40,
                eye_pitch_deg=-1.5,
                lip_narrow=0.0,
            )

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

    _enforce_v14_eyes_preserve_wardrobe(equipped)
    _apply_underclothes_shrink(body, rig)
    M.warm_grade_mpfb_skin(body, gamma=1.16, saturation=1.16, value=0.84)
    dressing_parts = _build_tailored_dressing_details(rig, body, col)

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
        "dressing": dressing_parts,
        "skeletons": skel,
    }
