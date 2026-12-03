"""
ch_mpfb_skin.py — MakeHuman Pack Installer, AgX Warm Skin Grading, UnderClothes Shrink
& MPFB2 Wardrobe Polish for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import os
from typing import Any

import bpy

import cc0_assets as cc0


def _warm_grade_mpfb_skin(
    body_obj: bpy.types.Object | None,
    *,
    gamma: float = 1.24,
    hue: float = 0.496,
    sat: float = 1.18,
    val: float = 0.78,
) -> None:
    """Apply rich natural AgX warm skin grading preserving 4K pores/lips/brows."""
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
                        gam.inputs["Gamma"].default_value = float(gamma)
                        hsv = nt.nodes.new("ShaderNodeHueSaturation")
                        hsv.name = "AgX_SkinWarm_HSV"
                        hsv.inputs["Hue"].default_value = float(hue)
                        hsv.inputs["Saturation"].default_value = float(sat)
                        hsv.inputs["Value"].default_value = float(val)
                        nt.links.new(src_sock, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], bc)
                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.44
                if "Specular IOR Level" in node.inputs and not node.inputs["Specular IOR Level"].is_linked:
                    node.inputs["Specular IOR Level"].default_value = 0.42
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.26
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
    tag: str = "TacticalPolish_Mult",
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
                        # Blender 5.3 safe RGBA socket indexing: inputs[0]=Factor, inputs[6]=A, inputs[7]=B, outputs[2]=Result
                        fac_in = mix.inputs[0]
                        col_a, col_b = mix.inputs[6], mix.inputs[7]
                        col_out = mix.outputs[2]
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


def _apply_underclothes_shrink(
    body_obj: bpy.types.Object | None,
    *,
    include_upper_body: bool = True,
    include_hands: bool = False,
) -> None:
    """
    Add `UnderClothes_Shrink (-0.011)` Displace modifier BEFORE `ARMATURE` on clothed limbs/torso
    so zero skin ever pokes through sleeves, vest, pants, or tactical gloves!
    """
    if body_obj is None or body_obj.type != "MESH":
        return
    if include_upper_body:
        base_tokens: tuple[str, ...] = (
            "spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm",
            "upperleg", "lowerleg", "thigh", "shin", "hip",
        )
    else:
        base_tokens = ("pelvis", "upperleg", "lowerleg", "thigh", "shin", "hip")

    if include_hands:
        shrink_tokens: tuple[str, ...] = base_tokens + (
            "wrist", "hand", "metacarpal", "carpal", "finger", "thumb",
        )
        exclude_tokens: tuple[str, ...] = ("neck", "head", "jaw", "eye", "foot", "toe")
    else:
        shrink_tokens = base_tokens
        exclude_tokens = (
            "wrist", "hand", "finger", "thumb", "metacarpal", "carpal",
            "neck", "head", "jaw", "eye", "foot", "toe",
        )

    vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    selected_idx = {
        g.index
        for g in body_obj.vertex_groups
        if any(t in g.name.lower() for t in shrink_tokens)
        and not any(ex in g.name.lower() for ex in exclude_tokens)
    }
    if not selected_idx:
        return
    for v in body_obj.data.vertices:
        w = max((ge.weight for ge in v.groups if ge.group in selected_idx), default=0.0)
        if w > 0.08:
            vg.add([v.index], min(1.0, w), "REPLACE")

    mod = body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.strength = -0.011
    mod.mid_level = 0.0
    mod.vertex_group = vg.name
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), -1)
    if arm_idx >= 0:
        try:
            body_obj.modifiers.move(len(body_obj.modifiers) - 1, arm_idx)
        except Exception:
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
            pack_names=(
                "equipment03", "shirts02", "pants01", "suits03",
                "gloves01", "shoes03", "bodyparts05", "bodyparts06",
            ),
        )
        os.environ["MPFB_PACKS_DIR"] = str(pack_dir)
        import install_mpfb_packs  # type: ignore[import-not-found]

        install_mpfb_packs.main()
    except Exception as exc:  # noqa: BLE001
        print(f"[Characters Notice] MakeHuman packs check: {exc}")


def _polish_mpfb_officer_look(target_actor: dict[str, Any]) -> None:
    """Polish fallback MPFB2 Officer eyes, hair/beard, matte black bulletproof vest & tactical uniform."""
    equipped: dict[str, Any] = target_actor.get("equipped", {}) or {}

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
                        node.inputs["PupilSize"].default_value = 0.28
                    if "IrisMajorColor" in node.inputs and not node.inputs["IrisMajorColor"].is_linked:
                        node.inputs["IrisMajorColor"].default_value = (0.04, 0.14, 0.24, 1.0)
                    if "IrisMinorColor" in node.inputs and not node.inputs["IrisMinorColor"].is_linked:
                        node.inputs["IrisMinorColor"].default_value = (0.015, 0.05, 0.09, 1.0)
                    for sclera_key in ("ScleraColor", "EyeWhiteColor"):
                        if sclera_key in node.inputs and not node.inputs[sclera_key].is_linked:
                            node.inputs[sclera_key].default_value = (0.86, 0.84, 0.82, 1.0)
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

    for key in ("Hair", "Beard"):
        if equipped.get(key) is not None:
            _multiply_obj_base_color(equipped[key], (0.045, 0.025, 0.014, 1.0), 0.88, tag=f"OfficerPolish_{key}")

    if equipped.get("Vest") is not None:
        _multiply_obj_base_color(
            equipped["Vest"], (0.09, 0.10, 0.12, 1.0), 0.88,
            roughness=0.74, sheen_weight=0.05, tag="OfficerPolish_Vest",
        )
    if equipped.get("Shirt") is not None:
        _multiply_obj_base_color(
            equipped["Shirt"], (0.08, 0.10, 0.14, 1.0), 0.82,
            roughness=0.78, sheen_weight=0.05, tag="OfficerPolish_Shirt",
        )
    if equipped.get("Pants") is not None:
        _multiply_obj_base_color(
            equipped["Pants"], (0.09, 0.10, 0.12, 1.0), 0.82,
            roughness=0.78, sheen_weight=0.04, tag="OfficerPolish_Pants",
        )
