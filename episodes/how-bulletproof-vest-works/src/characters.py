"""
characters.py — Clean @zackdfilms-Style MPFB2 Characters for `how-bulletproof-vest-works`

Cast:
  1. `Target_Guy` (Standing character wearing sculpted MakeHuman bulletproof vest):
       - Clean regular guy with short brown hair, warm-graded 4K skin, bright catchlit eyes,
         dark charcoal shirt, dark pants, and sculpted `mindfront_tactical_vest_male` vest.
       - Expressive SCARED / FLINCHING acting in Beat 1 (wide eyes, raised brows, jaw open,
         bracing hands) -> vest blurred backdrop in Beat 2 -> vest punch & RELIEVED ending in Beat 6!
  2. `Shooter_Hand` (Foreground bare right arm & hand gripping the Glock 9mm):
       - Posed in clean pistol-aiming stance, auto-snapped via `hand.R` bone world position
         directly onto the Glock's grip so fingers wrap cleanly around the grip & trigger guard
         (EXACT match to @zackdfilms Screenshots 1 & 2!), recoiling synchronously with the Glock.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR)):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import mpfb_characters as mpfb  # noqa: E402
import vest_contract as C  # noqa: E402


def _collect_descendants(root: bpy.types.Object) -> list[bpy.types.Object]:
    out: list[bpy.types.Object] = []
    stack = [root]
    while stack:
        o = stack.pop()
        out.append(o)
        for ch in list(o.children):
            stack.append(ch)
    return out


def _set_vis_constant(obj: bpy.types.Object, hide: bool, frame: int) -> None:
    obj.hide_viewport = hide
    obj.hide_render = hide
    obj.keyframe_insert("hide_viewport", frame=frame)
    obj.keyframe_insert("hide_render", frame=frame)
    if obj.animation_data and obj.animation_data.action:
        act = obj.animation_data.action
        fcs = []
        if hasattr(act, "layers"):
            for lyr in act.layers:
                for st in getattr(lyr, "strips", []):
                    for bag in getattr(st, "channelbags", []):
                        fcs.extend(list(getattr(bag, "fcurves", [])))
        if not fcs and hasattr(act, "fcurves"):
            fcs = list(act.fcurves)
        for fc in fcs:
            if fc.data_path in ("hide_viewport", "hide_render"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _warm_grade_mpfb_skin(body_obj: bpy.types.Object | None) -> None:
    """Apply clean AgX warm skin grading (`Gamma 1.24 -> HSV(0.496, 1.18, 0.76)`) preserving 4K pores."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    visited: set[int] = set()

    def _walk(nt: Any) -> None:
        if nt is None:
            return
        ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if ptr in visited:
            return
        visited.add(ptr)
        for node in list(nt.nodes):
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if node.node_tree.users > 1:
                    node.node_tree = node.node_tree.copy()
                _walk(node.node_tree)
            elif node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is not None and bc.is_linked:
                    src_link = bc.links[0]
                    src_sock = src_link.from_socket
                    if not getattr(src_sock.node, "name", "").startswith("AgX_SkinWarm_"):
                        nt.links.remove(src_link)
                        gam = nt.nodes.new("ShaderNodeGamma")
                        gam.name = "AgX_SkinWarm_Gamma"
                        gam.inputs["Gamma"].default_value = 1.24
                        hsv = nt.nodes.new("ShaderNodeHueSaturation")
                        hsv.name = "AgX_SkinWarm_HSV"
                        hsv.inputs["Hue"].default_value = 0.496
                        hsv.inputs["Saturation"].default_value = 1.18
                        hsv.inputs["Value"].default_value = 0.76
                        nt.links.new(src_sock, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], bc)
                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.44
                if "Specular IOR Level" in node.inputs and not node.inputs["Specular IOR Level"].is_linked:
                    node.inputs["Specular IOR Level"].default_value = 0.40
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.25
                if "Subsurface Radius" in node.inputs:
                    node.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)

    for slot in body_obj.material_slots:
        if slot.material is None:
            continue
        if slot.material.users > 1:
            slot.material = slot.material.copy()
        if slot.material.node_tree is not None:
            _walk(slot.material.node_tree)


def _multiply_obj_base_color(
    obj: bpy.types.Object | None,
    mult_rgba: tuple[float, float, float, float],
    fac: float,
    *,
    roughness: float | None = None,
    sheen_weight: float | None = None,
    tag: str = "TargetPolish_Mult",
) -> None:
    """Insert a Blender-5.3-safe ShaderNodeMix(RGBA, MULTIPLY) on every BSDF_PRINCIPLED Base Color."""
    if obj is None or not hasattr(obj, "material_slots"):
        return
    visited: set[int] = set()

    def _walk(nt: Any) -> None:
        if nt is None:
            return
        ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if ptr in visited:
            return
        visited.add(ptr)
        for node in list(nt.nodes):
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if node.node_tree.users > 1:
                    node.node_tree = node.node_tree.copy()
                _walk(node.node_tree)
            elif node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is not None:
                    already_tagged = bc.is_linked and getattr(bc.links[0].from_node, "name", "").startswith(tag)
                    if not already_tagged:
                        mix = nt.nodes.new("ShaderNodeMix")
                        mix.name = f"{tag}_{node.name}"
                        mix.data_type = "RGBA"
                        mix.blend_type = "MULTIPLY"
                        rgba_in = [s for s in mix.inputs if s.type == "RGBA"]
                        rgba_out = [s for s in mix.outputs if s.type == "RGBA"]
                        fac_in = mix.inputs[0]
                        col_a, col_b = rgba_in[0], rgba_in[1]
                        col_out = rgba_out[0]
                        fac_in.default_value = float(fac)
                        col_b.default_value = mult_rgba
                        if bc.is_linked:
                            src_link = bc.links[0]
                            src_sock = src_link.from_socket
                            nt.links.remove(src_link)
                            nt.links.new(src_sock, col_a)
                        else:
                            col_a.default_value = tuple(bc.default_value)
                        nt.links.new(col_out, bc)
                if roughness is not None and "Roughness" in node.inputs:
                    r_in = node.inputs["Roughness"]
                    for lk in list(r_in.links):
                        nt.links.remove(lk)
                    r_in.default_value = float(roughness)
                if sheen_weight is not None and "Sheen Weight" in node.inputs:
                    s_in = node.inputs["Sheen Weight"]
                    for lk in list(s_in.links):
                        nt.links.remove(lk)
                    s_in.default_value = float(sheen_weight)

    for slot in obj.material_slots:
        if slot.material is None:
            continue
        if slot.material.users > 1:
            slot.material = slot.material.copy()
        if slot.material.node_tree is not None:
            _walk(slot.material.node_tree)


def _polish_target_look(target_actor: dict[str, Any]) -> None:
    """Polish Target_Guy's eyes (dark blue-grey iris, crisp dark pupil, natural sclera),
    dark brown hair/beard, and crisp matte dark charcoal bulletproof vest & pants."""
    equipped: dict[str, Any] = target_actor.get("equipped", {}) or {}

    # 1. Eyes: lifelike dark blue-grey iris, crisp 0.30 pupil, muted natural sclera, low emission
    eye_obj = equipped.get("Eyes")
    if eye_obj is not None:
        eye_obj.visible_shadow = False
        if hasattr(eye_obj, "material_slots"):
            visited_eye: set[int] = set()

            def _walk_eye(nt: Any) -> None:
                if nt is None:
                    return
                ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
                if ptr in visited_eye:
                    return
                visited_eye.add(ptr)
                for node in list(nt.nodes):
                    if "PupilSize" in node.inputs and not node.inputs["PupilSize"].is_linked:
                        node.inputs["PupilSize"].default_value = 0.30
                    if "IrisMajorColor" in node.inputs and not node.inputs["IrisMajorColor"].is_linked:
                        node.inputs["IrisMajorColor"].default_value = (0.04, 0.14, 0.24, 1.0)
                    if "IrisMinorColor" in node.inputs and not node.inputs["IrisMinorColor"].is_linked:
                        node.inputs["IrisMinorColor"].default_value = (0.015, 0.05, 0.09, 1.0)
                    if "IrisSection4Color" in node.inputs and not node.inputs["IrisSection4Color"].is_linked:
                        node.inputs["IrisSection4Color"].default_value = (0.008, 0.025, 0.045, 1.0)
                    for sclera_key in ("ScleraColor", "EyeWhiteColor"):
                        if sclera_key in node.inputs and not node.inputs[sclera_key].is_linked:
                            node.inputs[sclera_key].default_value = (0.74, 0.72, 0.70, 1.0)
                    if "InnerLayerRoughness" in node.inputs and not node.inputs["InnerLayerRoughness"].is_linked:
                        node.inputs["InnerLayerRoughness"].default_value = 0.20
                    if "Emission Strength" in node.inputs and not node.inputs["Emission Strength"].is_linked:
                        node.inputs["Emission Strength"].default_value = min(
                            float(node.inputs["Emission Strength"].default_value),
                            0.005,
                        )
                    if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                        if node.node_tree.users > 1:
                            node.node_tree = node.node_tree.copy()
                        _walk_eye(node.node_tree)

            for slot in eye_obj.material_slots:
                if slot.material is None:
                    continue
                if slot.material.users > 1:
                    slot.material = slot.material.copy()
                if slot.material.node_tree is not None:
                    _walk_eye(slot.material.node_tree)

    # 2. Hair & Beard: rich dark brown instead of washed-out grey
    for key in ("Hair", "Beard"):
        h_obj = equipped.get(key)
        if h_obj is not None:
            _multiply_obj_base_color(
                h_obj,
                (0.045, 0.025, 0.014, 1.0),
                0.88,
                tag=f"TargetPolish_{key}",
            )

    # 3. Vest: crisp matte dark tactical slate-charcoal
    vest_objs: list[bpy.types.Object] = []
    seen_vest: set[int] = set()

    def _add_vest(o: bpy.types.Object | None) -> None:
        if o is None or o.type != "MESH":
            return
        oid = o.as_pointer() if hasattr(o, "as_pointer") else id(o)
        if oid not in seen_vest:
            seen_vest.add(oid)
            vest_objs.append(o)

    _add_vest(equipped.get("Vest"))
    for root_key in ("rig", "body"):
        root_o = target_actor.get(root_key)
        if root_o is not None:
            for ch in _collect_descendants(root_o):
                if ch.type == "MESH" and "vest" in ch.name.lower():
                    _add_vest(ch)

    for v_obj in vest_objs:
        _multiply_obj_base_color(
            v_obj,
            (0.14, 0.16, 0.19, 1.0),
            0.82,
            roughness=0.70,
            sheen_weight=0.04,
            tag="TargetPolish_Vest",
        )

    # 4. Pants: matching subtle dark slate-charcoal
    pants_obj = equipped.get("Pants")
    if pants_obj is not None:
        _multiply_obj_base_color(
            pants_obj,
            (0.14, 0.15, 0.18, 1.0),
            0.78,
            sheen_weight=0.04,
            tag="TargetPolish_Pants",
        )


def _pose_pistol_grip_hand(rig: bpy.types.Object, frame: int) -> None:
    """Wrap Shooter_Hand's right digits cleanly around the Glock grip & trigger (no sticking-up index finger)."""
    mpfb.apply_hand_gesture(rig, "r", "relaxed", frame=frame)
    finger_rots: dict[str, tuple[float, float, float]] = {
        # Index finger curled cleanly onto the trigger
        "finger2-1.R": (32.0, 0.0, 0.0),
        "finger2-2.R": (40.0, 0.0, 0.0),
        "finger2-3.R": (22.0, 0.0, 0.0),
        # Middle, ring, pinky tightly wrapped around the pistol grip
        "finger3-1.R": (54.0, 0.0, 0.0),
        "finger3-2.R": (62.0, 0.0, 0.0),
        "finger3-3.R": (42.0, 0.0, 0.0),
        "finger4-1.R": (54.0, 0.0, 0.0),
        "finger4-2.R": (62.0, 0.0, 0.0),
        "finger4-3.R": (42.0, 0.0, 0.0),
        "finger5-1.R": (54.0, 0.0, 0.0),
        "finger5-2.R": (62.0, 0.0, 0.0),
        "finger5-3.R": (42.0, 0.0, 0.0),
        # Thumb resting naturally along the grip side
        "finger1-1.R": (18.0, 20.0, -10.0),
        "finger1-2.R": (24.0, 0.0, 0.0),
    }
    for bname, (rx, ry, rz) in finger_rots.items():
        pb = rig.pose.bones.get(bname)
        if pb is not None:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=frame)


def _apply_underclothes_shrink(body_obj: bpy.types.Object) -> None:
    """Prevent skin poking through shirt/vest/pants via Displace before ARMATURE."""
    if body_obj is None or body_obj.type != "MESH":
        return
    shrink_tokens = (
        "spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm",
        "upperleg", "lowerleg", "thigh", "shin", "hip",
    )
    exclude_tokens = ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe")

    vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    selected_idx = {
        g.index for g in body_obj.vertex_groups
        if any(t in g.name.lower() for t in shrink_tokens)
        and not any(ex in g.name.lower() for ex in exclude_tokens)
    }
    for v in body_obj.data.vertices:
        w = max((ge.weight for ge in v.groups if ge.group in selected_idx), default=0.0)
        if w > 0.08:
            vg.add([v.index], min(1.0, w), "REPLACE")

    mod = body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.strength = -0.011
    mod.mid_level = 0.0
    mod.vertex_group = vg.name
    # Move Displace BEFORE Armature modifier so it evaluates in clean rest space
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), -1)
    if arm_idx >= 0:
        cur_idx = len(body_obj.modifiers) - 1
        while cur_idx > arm_idx:
            try:
                bpy.context.view_layer.objects.active = body_obj
                bpy.ops.object.modifier_move_up(modifier=mod.name)
            except Exception:
                break
            cur_idx -= 1


def _ensure_makehuman_packs() -> None:
    """Auto-install MakeHuman official tactical/clothing packs into MPFB2 cache if missing."""
    try:
        pack_dir = cc0.ensure_makehuman_packs(
            pack_names=("equipment03", "shirts02", "pants01", "suits03", "shoes03", "bodyparts05", "bodyparts06"),
        )
        os.environ["MPFB_PACKS_DIR"] = str(pack_dir)
        import install_mpfb_packs  # type: ignore[import-not-found]

        install_mpfb_packs.main()
    except Exception as exc:  # noqa: BLE001
        print(f"[Characters Notice] MakeHuman packs check: {exc}")


def _yaw_deg_from_minus_y(target_fwd_xy: tuple[float, float]) -> float:
    """MPFB2 spawns facing -Y (0, -1). Return Z-rotation degrees to face target_fwd_xy."""
    fx, fy = target_fwd_xy
    ang_target = math.atan2(fy, fx)
    ang_rest = math.atan2(-1.0, 0.0)  # -pi/2
    return math.degrees(ang_target - ang_rest)


def _pose_scared_or_relieved_target(rig: bpy.types.Object) -> None:
    """
    Keyframe expressive @zackdfilms acting on Target_Guy:
      - Beat 1 (f=1..270): Tense alert -> SCARED FLINCH (wide eyes, high raised brows,
        mouth open in shock, shoulders hunched slightly, hands tensing defensively!)
      - Beat 2 (f=271..510): Frozen braced stance behind spinning bullet
      - Beat 6 (f=1561..2100): Blunt vest punch recoil -> huge RELIEVED exhale & smile looking at vest!
    """
    keyframes = [
        # (frame, jaw, brow, smile, eye_yaw, eye_pitch, head_pitch, head_yaw, r_ua, r_la, l_ua, l_la, hand_pose)
        (1,    2.0,  0.55, -0.10, -16.0,  0.0,   0.0,  -8.0, ( -8, -14,   8), (-16, 0, -10), ( -8,  14,  -8), (-16, 0,  10), "relaxed"),
        (42,   3.5,  0.70, -0.15, -18.0,  0.0,   0.0,  -8.0, (-12, -16,  10), (-24, 0, -12), (-12,  16, -10), (-24, 0,  12), "relaxed"),
        (75,   9.5,  1.00, -0.35, -14.0, -2.0,  -6.0,  -6.0, (-22, -20,  14), (-44, 0, -18), (-22,  20, -14), (-44, 0,  18), "shock"),
        (120, 10.5,  1.00, -0.35, -12.0, -4.0,  -8.0,  -5.0, (-24, -22,  16), (-50, 0, -20), (-24,  22, -16), (-50, 0,  20), "shock"),
        (195, 11.0,  1.00, -0.38,  -8.0, -6.0,  -9.0,  -3.0, (-30, -24,  18), (-60, 0, -22), (-30,  24, -18), (-60, 0,  22), "shock"),
        (230, 11.5,  1.00, -0.40,  -6.0, -7.0, -10.0,  -2.0, (-34, -24,  20), (-64, 0, -24), (-34,  24, -20), (-64, 0,  24), "shock"),
        (270, 11.0,  1.00, -0.38,  -6.0, -7.0, -10.0,  -2.0, (-34, -24,  20), (-64, 0, -24), (-34,  24, -20), (-64, 0,  24), "shock"),
        (510, 10.0,  0.95, -0.35,  -6.0, -7.0,  -9.0,  -2.0, (-32, -22,  18), (-60, 0, -22), (-32,  22, -18), (-60, 0,  22), "shock"),
        # Beat 6: Vest takes blunt punch -> sharp wince -> huge relief looking down at vest!
        (1561, 8.5,  0.80, -0.30,  -4.0, -6.0,  -6.0,  -2.0, (-24, -18,  14), (-48, 0, -18), (-24,  18, -14), (-48, 0,  18), "shock"),
        (1585, 9.5, -0.25, -0.35,   0.0, -4.0, -12.0,   0.0, (-18, -24,  12), (-38, 0, -14), (-18,  24, -12), (-38, 0,  14), "shock"),
        (1660, 5.0,  0.25, -0.05,   0.0, -14.0, 10.0,   2.0, (-12, -14,   8), (-26, 0,  -8), (-12,  14,  -8), (-26, 0,   8), "relaxed"),
        (1755, 2.5,  0.30,  0.25,   0.0, -18.0, 14.0,   3.0, ( -8, -12,   6), (-18, 0,  -6), ( -8,  12,  -6), (-18, 0,   6), "relaxed"),
        (1920, 1.5,  0.20,  0.48,  -3.0, -12.0,  9.0,  -2.0, ( -6, -10,   6), (-14, 0,  -6), ( -6,  10,  -6), (-14, 0,   6), "relaxed"),
        (2100, 1.0,  0.15,  0.50,  -2.0,  -6.0,  4.0,  -2.0, ( -6, -10,   6), (-14, 0,  -6), ( -6,  10,  -6), (-14, 0,   6), "relaxed"),
    ]

    for row in keyframes:
        f, jaw, brow, smile, ey, ep, hp, hy, rua, rla, lua, lla, hpose = row
        t_s = f / C.FPS
        mpfb.apply_natural_stance(rig, frame=f, weight_shift=0.04, breath_phase=t_s * 1.4, knee_bend=2.5)
        mpfb.apply_facial_acting(
            rig,
            t=t_s,
            frame=f,
            jaw_open_deg=jaw,
            brow_lift=brow,
            smile=smile,
            blink_period=3.4,
            blink_phase=0.8,
            eye_yaw_deg=ey,
            eye_pitch_deg=ep,
            lip_narrow=0.25 if f < 600 else 0.0,
        )
        # Head & neck posture (tilt back when scared/punched, tilt down in relief!)
        mpfb.set_bone_char_rot(rig, "neck01", hp * 0.45, hy * 0.45, 0.0, frame=f)
        mpfb.set_bone_char_rot(rig, "head", hp * 0.55, hy * 0.55, 0.0, frame=f)
        # Arms & hands (zero A-pose!)
        mpfb.apply_arm_with_clavicle(rig, "r", rua, rla, frame=f)
        mpfb.apply_arm_with_clavicle(rig, "l", lua, lla, frame=f)
        mpfb.apply_hand_gesture(rig, "r", hpose, frame=f)
        mpfb.apply_hand_gesture(rig, "l", hpose, frame=f)


def _find_hand_bone_world(rig: bpy.types.Object) -> Vector | None:
    """Measure the exact posed world coordinate of the right palm/grip center."""
    bpy.context.view_layer.update()
    for bname in ("metacarpal2.R", "hand.R", "wrist.R", "metacarpal2.r", "hand.r"):
        pb = rig.pose.bones.get(bname)
        if pb is not None:
            return rig.matrix_world @ pb.head
    return None


def build_characters() -> dict[str, Any]:
    """Build Standing Target Guy (with bulletproof vest) + Foreground Bare Hand gripping the Glock 9mm."""
    col = bpy.data.collections.get("Characters") or bpy.data.collections.new("Characters")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    _ensure_makehuman_packs()

    # ── 1. Standing Target Guy (wearing sculpted MakeHuman bulletproof vest!) ──
    target_cfg: dict[str, Any] = {
        "gender": 1.0,
        "age": 0.55,
        "muscle": 0.56,
        "weight": 0.48,
        "height": 0.58,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo", "short02.mhclo", "culturalibre_hair_01.mhclo"],
        "hair_tint_rgb": (0.05, 0.03, 0.018),
        "hair_tint_fac": 0.82,
        "beard_assets": ["goatee01.mhclo", "beard01.mhclo", "mustache01.mhclo"],
        "beard_tint_fac": 0.72,
        "iris_major_rgb": (0.28, 0.52, 0.62),
        "iris_minor_rgb": (0.12, 0.24, 0.32),
        "vest_assets": ["mindfront_tactical_vest_male.mhclo", "mindfront_tactical_vest.mhclo"],
        "vest_tint_rgb": (0.14, 0.16, 0.19),
        "vest_tint_fac": 0.60,
        "vest_roughness": 0.72,
        "vest_sheen_weight": 0.06,
        "shirt_assets": ["elvs_male_shirt_untucked_bd1.mhclo", "mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.09, 0.10, 0.12),
        "shirt_tint_fac": 0.70,
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.09, 0.10, 0.12),
        "pants_tint_fac": 0.65,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
    }

    target_actor = mpfb.create_realistic_scientist(
        name="Target_Guy",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=target_cfg,
    )
    t_rig = target_actor["rig"]
    t_body = target_actor["body"]
    _warm_grade_mpfb_skin(t_body)
    _apply_underclothes_shrink(t_body)
    _polish_target_look(target_actor)

    t_root = bpy.data.objects.new("Target_Guy_Root", None)
    t_root.empty_display_type = "PLAIN_AXES"
    t_root.empty_display_size = 0.15
    col.objects.link(t_root)
    t_rig.parent = t_root
    for obj in _collect_descendants(t_root):
        if col not in obj.users_collection:
            col.objects.link(obj)

    t_yaw = _yaw_deg_from_minus_y(C.TARGET_FWD_XY)
    t_root.rotation_mode = "XYZ"
    t_root.rotation_euler = Euler((0.0, 0.0, math.radians(t_yaw)), "XYZ")

    # Animate Target_Guy root flinch/recoil
    for f in sorted({1, 42, 75, 115, 195, 270, 510, 1561, 1572, 1588, 1620, 1755, 1920, 2100}):
        off = C.target_body_recoil_at(float(f))
        t_root.location = Vector((C.TARGET_POS[0] + off[0], C.TARGET_POS[1] + off[1], C.TARGET_POS[2] + off[2]))
        t_root.keyframe_insert("location", frame=f)

    _pose_scared_or_relieved_target(t_rig)

    # Hide Target_Guy during Stage 2 macro cutaway (f=511..1560) for crisp fast renders
    for obj in _collect_descendants(t_root):
        _set_vis_constant(obj, False, 1)
        _set_vis_constant(obj, True, 511)
        _set_vis_constant(obj, False, 1561)

    # ── 2. Foreground Bare Right Hand & Forearm Gripping the Glock 9mm (Screenshots 1 & 2!) ──
    shooter_cfg: dict[str, Any] = {
        "gender": 1.0,
        "age": 0.55,
        "muscle": 0.54,
        "weight": 0.48,
        "height": 0.58,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo"],
        "hair_tint_rgb": (0.05, 0.03, 0.018),
        "hair_tint_fac": 0.82,
        # Bare arm/hand just like Screenshots 1 & 2 (no shirt sleeves covering the forearm!),
        # dressed in dark pants + dark boots so Shooter_Hand is never bare below the waist.
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.08, 0.09, 0.11),
        "pants_tint_fac": 0.70,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.07, 0.07, 0.08),
        "shoe_tint_fac": 0.65,
    }
    shooter_actor = mpfb.create_realistic_scientist(
        name="Shooter_Hand",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=shooter_cfg,
    )
    s_rig = shooter_actor["rig"]
    s_body = shooter_actor["body"]
    _warm_grade_mpfb_skin(s_body)

    s_root = bpy.data.objects.new("Shooter_Hand_Root", None)
    s_root.empty_display_type = "PLAIN_AXES"
    s_root.empty_display_size = 0.15
    col.objects.link(s_root)
    s_rig.parent = s_root
    for obj in _collect_descendants(s_root):
        if col not in obj.users_collection:
            col.objects.link(obj)

    # Face +X cleanly toward Target_Guy
    s_yaw = _yaw_deg_from_minus_y(C.SHOOTER_FWD_XY)
    s_root.rotation_mode = "XYZ"
    s_root.rotation_euler = Euler((0.0, 0.0, math.radians(s_yaw)), "XYZ")
    s_root.location = Vector(C.SHOOTER_POS)

    # Pose Shooter's right arm reaching FORWARD (NEGATIVE X raises the arm forward in MPFB2!)
    # so forearm enters cleanly from the bottom-left and hand wraps around the upright Glock grip.
    recoil_frames = sorted({1, 40, 42, 44, 46, 50, 54, 65, 120, 195})
    for f in recoil_frames:
        mpfb.apply_natural_stance(s_rig, frame=f, weight_shift=0.0, breath_phase=0.0, knee_bend=0.05)
        rec = C.glock_recoil_at(float(f))
        pitch_kick = rec["pitch_deg"] * 0.7
        ua_deg = (-78.0 - pitch_kick, -6.0, 0.0)
        la_deg = (-10.0, 0.0, 0.0)
        mpfb.apply_arm_with_clavicle(s_rig, "r", ua_deg, la_deg, frame=f)
        mpfb.apply_arm_with_clavicle(s_rig, "l", (42.0, 22.0, -18.0), (20.0, 0.0, 0.0), frame=f)
        _pose_pistol_grip_hand(s_rig, frame=f)
        mpfb.set_bone_char_rot(s_rig, "wrist.R", -4.0, 0.0, 0.0, frame=f)

    # Auto-snap Shooter_Root so `hand.R` palm sits DEAD-CENTER on the upright Glock grip
    # while keeping Shooter's body cleanly to the LEFT (X < -0.95), off-frame in 1A and 1B!
    bpy.context.scene.frame_set(1)
    palm_world = _find_hand_bone_world(s_rig)
    desired_grip = Vector((C.GUN_REST_POS[0] - 0.052, C.GUN_REST_POS[1] + 0.008, C.GUN_REST_POS[2] - 0.048))
    if palm_world is not None:
        delta = desired_grip - palm_world
        base_shooter_pos = s_root.location + delta
        if base_shooter_pos.x > -0.95:
            print(f"[Characters Warning] Shooter X={base_shooter_pos.x:.3f} > -0.95; clamping to -0.98")
            base_shooter_pos.x = -0.98
        print(
            f"[Characters] Auto-snapped Shooter hand.R to Glock grip "
            f"(base_pos={tuple(round(v, 3) for v in base_shooter_pos)}, delta={tuple(round(v, 3) for v in delta)})"
        )
    else:
        base_shooter_pos = Vector(C.SHOOTER_POS)

    # Keyframe Shooter_Root recoiling synchronously with the Glock!
    for f in recoil_frames:
        rec = C.glock_recoil_at(float(f))
        s_root.location = Vector((
            base_shooter_pos.x + rec["kick_dx"],
            base_shooter_pos.y,
            base_shooter_pos.z + 0.004 * (rec["pitch_deg"] / 9.5),
        ))
        s_root.keyframe_insert("location", frame=f)

    # Show Shooter_Hand ONLY during Beat 1A & 1B (f=1..195)
    for obj in _collect_descendants(s_root):
        _set_vis_constant(obj, False, 1)
        _set_vis_constant(obj, True, 196)

    return {
        "target_root": t_root,
        "target_rig": t_rig,
        "shooter_root": s_root,
        "shooter_rig": s_rig,
    }
