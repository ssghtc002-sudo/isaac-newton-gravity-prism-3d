"""
characters.py — Real 4K MPFB2 Protagonist With Analytical 2-Bone Arm IK & Bone-Locked Hand X-Ray (V14)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Delivers BOTH confirmed character showcase beats using the same real 4K photo-scanned human actor:
  1. Beat 1 (f=1..285): Properly seated at the dark walnut desk (`upperleg01/lowerleg01/foot` canonical bones!),
     cracking their own left-hand knuckles with their right hand right in hero foreground (`HAND_HERO_WORLD`),
     gazing down with natural brow focus, breathing, eye catchlights & asymmetric blink. At `f=132..245`, a
     spatial local-space X-ray mask fades ONLY the left hand into hollow ice-cyan Fresnel X-ray while revealing
     millimeter-accurate bone-parented (`parent_type='BONE'`) metacarpal & phalanx bones!
  2. Beat 6 (f=1541..1800): The same real 4K character smiles warmly while holding BOTH real hands up
     palms-forward side-by-side (`DUAL_RIGHT_HAND_POS` Control & `DUAL_LEFT_HAND_POS` 60-Year Cracked).
     Spatial X-ray masks activate cleanly over BOTH raised hands (keeping face, sparkling eyes & dark sweater
     100% photoreal!) revealing bone-parented internal hand skeletons with identical glowing emerald-green
     healthy articular cartilage on every knuckle!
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
    frame: int | None = None,
) -> None:
    """Continuous anatomical 5-digit finger curl `0.0` (open) .. `1.0` (flexed press)."""
    side_u = "L" if side.upper().startswith("L") else "R"
    side_sgn = 1.0 if side_u == "L" else -1.0
    c = C.clamp(float(curl), 0.0, 1.0)
    sp = float(splay)

    has_f5 = f"finger5-1.{side_u}" in rig.pose.bones
    digit_indices = (2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)
    for d_slot, f_idx in enumerate(digit_indices):
        base_deg = C.lerp(4.0, 66.0, c) + d_slot * 3.5
        splay_deg = (1.5 - d_slot * 1.0) * sp * side_sgn
        for seg, mult in ((1, 0.82), (2, 1.05), (3, 0.68)):
            bname = f"finger{f_idx}-{seg}.{side_u}"
            if bname in rig.pose.bones:
                pb = rig.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                rz_rad = math.radians(splay_deg) if seg == 1 else 0.0
                pb.rotation_euler = Euler((math.radians(base_deg * mult), 0.0, rz_rad), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    tc = c if thumb_curl is None else C.clamp(float(thumb_curl), 0.0, 1.0)
    thm_deg = C.lerp(5.0, 38.0, tc)
    if has_f5:
        for seg, mult in ((1, 0.45), (2, 0.90), (3, 0.85)):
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
    frame: int | None,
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


def _enforce_v14_eyes_and_wardrobe(equipped: dict[str, bpy.types.Object]) -> None:
    """Disable eye/lash shadow blocking, copy EnhancedEye node tree, and style matte dark charcoal knit."""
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

    # High-contrast dark slate-charcoal knit sweater so warm 4K hands & cyan X-ray pop dramatically!
    mat_top = M.make_3layer_pbr(
        "Mat_Actor_SlateClinicalKnit", (0.048, 0.058, 0.072), (0.026, 0.032, 0.042),
        rough_lo=0.80, rough_hi=0.95, noise_scale=38.0, bump_scale=220.0, bump_strength=0.15,
    )
    mat_pants = M.make_3layer_pbr(
        "Mat_Actor_DarkTrousers", (0.028, 0.032, 0.038), (0.016, 0.018, 0.024),
        rough_lo=0.74, rough_hi=0.92, noise_scale=28.0, bump_scale=160.0, bump_strength=0.10,
    )
    for key, mat in (("Shirt", mat_top), ("Pants", mat_pants)):
        obj = equipped.get(key)
        if obj is not None and obj.data and hasattr(obj.data, "materials"):
            if len(obj.data.materials) == 0:
                obj.data.materials.append(mat)
            else:
                for i in range(len(obj.data.materials)):
                    obj.data.materials[i] = mat


def _actor_cfg() -> dict[str, Any]:
    return {
        "gender": 1.0,
        "age": 0.42,
        "muscle": 0.56,
        "weight": 0.48,
        "height": 0.56,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": 1.77,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short02.mhclo", "short04.mhclo", "short01.mhclo"],
        "hair_tint_rgb": (0.12, 0.09, 0.07),
        "hair_tint_fac": 0.72,
        "hair_value_boost": 0.74,
        "hair_roughness": 0.34,
        "brow_tint_fac": 0.62,
        "iris_major_rgb": (0.20, 0.42, 0.58),
        "iris_minor_rgb": (0.10, 0.20, 0.28),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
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
    Build an hourglass anatomical bone segment in Blender's `PARBONE` local space (`Y = -blen` head -> `Y = 0` tail)
    so parenting with `parent_type='BONE'` & identity inverse locks it to the exact MPFB2 hand bone with 0.000mm drift!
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
        # Glistening hyaline articular cartilage cap seated directly on the MCP/PIP knuckle head (`Y = -blen`)!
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
    via `parent_type='BONE'` (`0.000mm` drift in Beat 1 left-hand X-ray AND Beat 6 dual-hand X-ray!).
    """
    mat_bone = M.make_cortical_bone_mat("Mat_XRay_HandBone")
    mat_cart_b1 = M.make_hyaline_cartilage_mat("Mat_XRay_CartilageCyan", healthy_glow_rgb=(0.18, 0.90, 1.00), glow_strength=1.10)
    mat_cart_b6 = M.make_hyaline_cartilage_mat("Mat_XRay_CartilageEmerald", healthy_glow_rgb=(0.12, 0.98, 0.64), glow_strength=1.45)

    # Create spatial X-ray zone empties parented directly to middle-finger MCP bones (`finger3-1.L/R`)!
    scan_zones: dict[str, bpy.types.Object] = {}
    for side_u in ("L", "R"):
        anchor_bone = f"finger3-1.{side_u}" if f"finger3-1.{side_u}" in rig.data.bones else f"wrist.{side_u}"
        zone = bpy.data.objects.new(f"XRay_ScanZone_{side_u}", None)
        col.objects.link(zone)
        zone.parent = rig
        zone.parent_type = "BONE"
        zone.parent_bone = anchor_bone
        zone.matrix_parent_inverse = Matrix.Identity(4)
        # Centered around MCP knuckle, scaled into a clean hand-sized ellipsoid ending strictly before wrist cuff!
        zone.location = Vector((0.0, -0.012, 0.0))
        zone.scale = Vector((0.112, 0.132, 0.092))
        scan_zones[side_u] = zone

    # Build bone-parented internal skeleton meshes for Beat 1 (Left Hand, cyan cartilage) & Beat 6 (Both Hands, emerald!)
    def _spawn_hand_bones(side_u: str, tag: str, mat_cart: bpy.types.Material, vis_windows: list[tuple[int, int]]) -> list[bpy.types.Object]:
        objs: list[bpy.types.Object] = []
        bone_specs: list[tuple[str, float, bool]] = []
        # Metacarpals (palm)
        for m_idx in (1, 2, 3, 4):
            bname = f"metacarpal{m_idx}.{side_u}"
            if bname in rig.data.bones:
                bone_specs.append((bname, 0.0052, False))
        # All 5 digits (thumb=finger1 .. pinky=finger5)
        for f_idx, r_base in ((1, 0.0052), (2, 0.0046), (3, 0.0048), (4, 0.0045), (5, 0.0038)):
            for seg, r_mul in ((1, 1.0), (2, 0.84), (3, 0.68)):
                bname = f"finger{f_idx}-{seg}.{side_u}"
                if bname in rig.data.bones:
                    # Highlight MCP (`seg == 1`) & PIP (`seg == 2`) knuckle cartilage caps!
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
    Animate the real 4K MPFB2 protagonist across BOTH Beat 1 (knuckle crack) & Beat 6 (dual hands raised):
      - Beat 1 (`f=1..285`): Seated cleanly using canonical `upperleg01/lowerleg01/foot` bones; left hand held
        prominently in foreground at `HAND_HERO_WORLD` while right hand cups & presses left fingers downward;
        left-hand spatial X-ray mask sweeps `0 -> 0.94` at `f=132..240`!
      - Beat 6 (`f=1541..1800`): Warm confident smile facing camera while raising BOTH hands symmetrically
        palms-forward (`DUAL_RIGHT_HAND_POS` & `DUAL_LEFT_HAND_POS`); spatial X-ray masks activate cleanly
        on BOTH hands (`0.94`) while face, eyes & dark sweater remain 100% photoreal!
    """
    b1_kfs = sorted(set(range(1, 286, 5)) | {1, 48, 96, 135, 195, 240, 285})
    b6_kfs = sorted(set(range(1541, total_frames + 1, 6)) | {1541, 1560, 1660, 1740, total_frames})
    all_kfs = sorted(set(b1_kfs) | set(b6_kfs))

    for f in all_kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)
        breath = math.sin(t_s * 1.65)
        is_b1 = f <= C.BEATS["beat1"][1]

        # Canonical MakeHuman 163-bone seated leg articulation (`upperleg01/lowerleg01/foot`, NOT thigh01!)
        for side in ("L", "R"):
            sgn = 1.0 if side == "L" else -1.0
            mc.set_bone_char_rot(rig, f"upperleg01.{side}", -84.0, 0.0, sgn * 8.0, frame=f)
            mc.set_bone_char_rot(rig, f"lowerleg01.{side}", 82.0, 0.0, 0.0, frame=f)
            mc.set_bone_char_rot(rig, f"foot.{side}", 4.0, 0.0, 0.0, frame=f)

        if is_b1:
            b_u = C.hand_bend_at(ff)
            xr_u = C.xray_sweep_at(ff)

            torso_fwd = 9.0 + 2.2 * b_u + 0.75 * breath
            for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
                mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, 0.0, frame=f)

            # Eye saccade leads downward gaze shift toward the cracking knuckles by 5 frames!
            gaze_lead_u = C.smootherstep(20.0, 130.0, ff + 5.0)
            head_u = C.smootherstep(25.0, 135.0, ff)
            head_pitch = C.lerp(13.0, 18.5, head_u)
            head_yaw = C.lerp(-3.0, +2.0, head_u)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.25 + head_pitch * 0.45, 0.0, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.20 + head_pitch * 0.55, 0.0, head_yaw * 0.60, frame=f)

            # Analytical 2-bone IK: Left hand held in center foreground (dorsal knuckles visible!),
            # Right hand reaching across to press down & flex the left fingers cleanly!
            hx, hy, hz = C.HAND_HERO_WORLD
            _solve_arm_ik_world(
                rig=rig,
                side="L",
                grip_target_w=(hx + 0.018, hy, hz - 0.008 * b_u),
                hand_fwd_w=(-0.86, -0.36, 0.34 - 0.16 * b_u),
                hand_palm_w=(0.20, 0.46, -0.86),  # Dorsal knuckles angled cleanly toward camera & warm key!
                pole_w=(0.75, 0.40, -0.52),
                clav_elev_deg=3.0,
                clav_protract_deg=9.0,
                grip_curl=C.lerp(0.16, 0.68, b_u),
                splay=C.lerp(0.18, 0.04, b_u),
                frame=f,
            )
            _solve_arm_ik_world(
                rig=rig,
                side="R",
                grip_target_w=(hx - 0.036 + 0.010 * b_u, hy - 0.022, hz + 0.030 - 0.024 * b_u),
                hand_fwd_w=(0.74, -0.22, -0.62),
                hand_palm_w=(0.24, 0.52, -0.82),
                pole_w=(-0.78, 0.36, -0.50),
                clav_elev_deg=4.5,
                clav_protract_deg=10.5,
                grip_curl=C.lerp(0.28, 0.58, b_u),
                splay=0.05,
                frame=f,
            )

            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=1.0 + 0.6 * b_u,
                brow_lift=C.lerp(0.06, -0.32, b_u),
                smile=0.05,
                blink_period=3.4,
                blink_phase=0.45,
                eye_yaw_deg=C.lerp(-2.5, +2.5, gaze_lead_u),
                eye_pitch_deg=C.lerp(-11.0, -14.0, gaze_lead_u),
                lip_narrow=0.0,
            )

            for vn in val_l_nodes:
                vn.outputs[0].default_value = xr_u * 0.94
                vn.outputs[0].keyframe_insert("default_value", frame=f)
            for vn in val_r_nodes:
                vn.outputs[0].default_value = 0.0
                vn.outputs[0].keyframe_insert("default_value", frame=f)
        else:
            # Beat 6 (`f=1541..1800`): Upright warm portrait holding BOTH real hands up palms-forward under X-Ray!
            u6 = C.smootherstep(1541.0, 1800.0, ff)
            xr6 = C.xray_sweep_at(ff)
            sway = 0.006 * math.sin((ff - 1541.0) * 0.045)
            loop_curl = 0.06 + 0.14 * C.smootherstep(1720.0, 1800.0, ff)

            torso_fwd = 2.5 + 0.65 * breath
            for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
                mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, 0.0, frame=f)

            head_yaw = C.lerp(-3.5, +3.5, u6)
            mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.30, 0.0, head_yaw * 0.40, frame=f)
            mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.25 - 1.5, 0.0, head_yaw * 0.60, frame=f)

            # Both hands raised symmetrically in front of shoulders, fingers pointing straight UP, palms facing camera!
            rx, ry, rz = C.DUAL_RIGHT_HAND_POS
            lx, ly, lz = C.DUAL_LEFT_HAND_POS
            _solve_arm_ik_world(
                rig=rig,
                side="R",
                grip_target_w=(rx, ry, rz + sway),
                hand_fwd_w=(-0.06, -0.10, 0.99),
                hand_palm_w=(0.06, -0.99, -0.10),  # Open palm facing camera -> all 5 fingers & knuckles 100% readable!
                pole_w=(-0.72, 0.35, -0.60),
                clav_elev_deg=5.5,
                clav_protract_deg=6.0,
                grip_curl=loop_curl,
                splay=0.45,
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
                splay=0.45,
                frame=f,
            )

            mc.apply_facial_acting(
                rig,
                t=t_s,
                frame=f,
                jaw_open_deg=1.4,
                brow_lift=0.14,
                smile=0.42,  # Warm confident Duchenne smile confirming 60 years of zero arthritis!
                blink_period=3.6,
                blink_phase=1.1,
                eye_yaw_deg=head_yaw * 0.45,
                eye_pitch_deg=-2.0,
                lip_narrow=0.0,
            )

            for vn in val_l_nodes:
                vn.outputs[0].default_value = xr6
                vn.outputs[0].keyframe_insert("default_value", frame=f)
            for vn in val_r_nodes:
                vn.outputs[0].default_value = xr6
                vn.outputs[0].keyframe_insert("default_value", frame=f)

    # Set CONSTANT interpolation on frame 285 so the character snaps cleanly from Beat 1 pose -> Beat 6 pose across Stage B!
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

    _enforce_v14_eyes_and_wardrobe(equipped)
    _apply_underclothes_shrink(body, rig)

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
    return {"rig": rig, "body": body, "equipped": equipped, "skeletons": skel}
