"""crossbow_target.py — Photoreal MPFB2 Volunteer Rig, Crown Alignment & Expressive Facial Emotions (<= 210 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import crossbow_apple
import crossbow_contract as C
import mpfb_characters as mc
import studio_rig_ik as rig_ik

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VOLUNTEER_BLEND = ASSETS_DIR / "target_volunteer_mpfb.blend"


def _warm_grade_volunteer_skin(body_obj: Any) -> None:
    """Rich photoreal AgX warm skin (`Gamma 1.18 -> HSV(0.495, 1.18, 0.72)`, Rough 0.46, Spec 0.36, SSS 0.24)."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    seen: set[int] = set()
    skin_vals = (("Roughness", 0.46), ("Specular IOR Level", 0.36), ("Subsurface Weight", 0.24), ("SSS strength", 0.24), ("Subsurface Scale", 0.007), ("Coat Weight", 0.0))

    def _walk(nt: Any) -> None:
        if nt is None:
            return
        ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if ptr in seen:
            return
        seen.add(ptr)
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None):
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                if not any(s in f"{n.name} {n.label} {n.node_tree.name}".lower() for s in ("lip", "nail", "mouth", "teeth", "tongue", "eye")):
                    for sock, val in skin_vals:
                        if sock in n.inputs and not n.inputs[sock].is_linked:
                            n.inputs[sock].default_value = val
                _walk(n.node_tree)
            elif n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc is not None:
                    if bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Vol_"):
                        src = bc.links[0].from_socket
                        nt.links.remove(bc.links[0])
                        gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                        gam.name, gam.inputs["Gamma"].default_value = "AgX_Vol_Gam", 1.18
                        hsv.name, hsv.inputs["Hue"].default_value = "AgX_Vol_HSV", 0.495
                        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.18, 0.72
                        nt.links.new(src, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], bc)
                    elif not bc.is_linked:
                        bc.default_value = (0.48, 0.27, 0.18, 1.0)
                for sock, val in skin_vals:
                    if sock in n.inputs and not n.inputs[sock].is_linked:
                        n.inputs[sock].default_value = val
                if "Subsurface Radius" in n.inputs:
                    n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)

    for slot in body_obj.material_slots:
        if slot.material and slot.material.use_nodes:
            _walk(slot.material.node_tree)


def _assign_mat(obj: Any, mat: Any) -> None:
    if obj is None or mat is None or obj.type != "MESH":
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        for k in range(len(obj.data.materials)):
            obj.data.materials[k] = mat
    for poly in obj.data.polygons:
        poly.material_index = 0


def _load_volunteer_mpfb(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, dict[str, Any]]:
    """Append pre-baked MPFB2 volunteer & apply rich AgX warm skin, dark espresso hair & 2K PBR woven wardrobe."""
    import crossbow_shooter_mats as SM
    if not VOLUNTEER_BLEND.is_file():
        raise FileNotFoundError(f"Missing pre-baked MPFB2 volunteer blend: {VOLUNTEER_BLEND}")
    with bpy.data.libraries.load(str(VOLUNTEER_BLEND), link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
    rig, body, equipped, all_meshes = None, None, {}, []
    for obj in data_to.objects:
        if obj is None:
            continue
        if col not in obj.users_collection:
            col.objects.link(obj)
        role, slot, low = obj.get("mpfb_role"), obj.get("mpfb_slot"), obj.name.lower()
        if role == "rig" or (rig is None and obj.type == "ARMATURE"):
            rig = obj; rig.name = "Hero_Volunteer_MPFB_Rig"
        elif role == "body" or (body is None and "body" in low and "." not in obj.name):
            body = obj; body.name = "Hero_Volunteer_Body"
        elif obj.type == "MESH":
            equipped[str(slot).lower() if slot else low] = obj
            all_meshes.append(obj)
    if rig is None or body is None:
        raise RuntimeError(f"Pre-baked volunteer blend `{VOLUNTEER_BLEND}` missing rig/body")

    # Guaranteed 2K woven PBR fabrics (same verified assets as shooter!) — preserve native alpha-feathered hair!
    shirt_mat = SM._build_real_fabric_pbr(
        "Mat_Vol_Flannel_Navy", (("ambientcg", "Fabric031"), ("polyhaven", "hessian_230"), ("polyhaven", "rough_linen")),
        scale=8.5, tint=(0.045, 0.085, 0.165, 1.0), r_lo=0.84, r_hi=0.94, sheen=0.14, norm_s=1.35, spec=0.12, ao_dark=0.45, box_proj=True,
    )
    pants_mat = SM._build_real_fabric_pbr(
        "Mat_Vol_Denim_Charcoal", (("ambientcg", "Fabric031"), ("polyhaven", "rough_linen")),
        scale=7.5, tint=(0.032, 0.038, 0.048, 1.0), r_lo=0.85, r_hi=0.95, sheen=0.10, norm_s=1.30, spec=0.10, ao_dark=0.45, box_proj=True,
    )

    mc._optimize_enhanced_skin_for_t4(body)
    _warm_grade_volunteer_skin(body)
    for obj in all_meshes:
        nm = f"{obj.name} {obj.get('mpfb_slot', '')}".lower()
        if any(k in nm for k in ("eye", "lash", "brow")):
            obj.visible_shadow = False
            if "eye" in nm and "lash" not in nm and "brow" not in nm:
                mc._tune_procedural_eyes(obj)
        elif "hair" in nm:
            continue
        elif any(k in nm for k in ("shirt", "tshirt", "jacket", "sweater", "work")):
            _assign_mat(obj, shirt_mat)
        elif any(k in nm for k in ("pant", "jean", "trouser", "short")):
            _assign_mat(obj, pants_mat)
        elif any(k in nm for k in ("shoe", "boot", "sneaker")):
            _assign_mat(obj, mats.get("vol_boots_leather"))
    rig_ik.force_rigify_fk_arms(rig); rig_ik.apply_underclothes_shrink(body, strength=-0.011)
    return rig, body, equipped


def _align_and_animate_volunteer(rig: Any, body: Any, equipped: dict[str, Any]) -> None:
    """Pose expressive emotions AND lock head crown directly under the glossy red apple at exact `C.TARGET_POS`!"""
    rig.location, rig.rotation_mode = Vector(C.VOLUNTEER_POS), "XYZ"
    rig.rotation_euler = Euler((0.0, 0.0, math.radians(C.VOLUNTEER_YAW_DEG)), "XYZ")
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    head_ref = next((o for k, o in equipped.items() if "hair" in k), body)
    ev_h = head_ref.evaluated_get(deps)
    ev_b = next((o for k, o in equipped.items() if "shoe" in k or "boot" in k), body).evaluated_get(deps)
    mh, mb = ev_h.to_mesh(), ev_b.to_mesh()
    try:
        max_z = max((ev_h.matrix_world @ v.co).z for v in mh.vertices)
        min_z = min((ev_b.matrix_world @ v.co).z for v in mb.vertices)
    finally:
        ev_h.to_mesh_clear(); ev_b.to_mesh_clear()
    sc = (C.TARGET_POS[2] - 0.058) / max(0.5, max_z - min_z)
    rig.scale = Vector((sc, sc, sc))
    bpy.context.view_layer.update()

    # Pre-pose stance once so actual posed head crown sits dead-center beneath apple at exact C.TARGET_POS!
    mc.apply_natural_stance(rig, frame=None, weight_shift=-0.06, breath_phase=0.0, knee_bend=0.06)
    bpy.context.view_layer.update()
    ev_h2 = head_ref.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mh2 = ev_h2.to_mesh()
    try:
        top_vs = sorted((ev_h2.matrix_world @ v.co for v in mh2.vertices), key=lambda p: p.z, reverse=True)[:18]
        hx, hy, hz = sum(p.x for p in top_vs) / len(top_vs), sum(p.y for p in top_vs) / len(top_vs), top_vs[0].z
    finally:
        ev_h2.to_mesh_clear()
    base_x = rig.location.x + (C.TARGET_POS[0] - hx)
    base_y = rig.location.y + (C.TARGET_POS[1] - hy)
    base_z = rig.location.z + ((C.TARGET_POS[2] - 0.056) - hz)

    f_hit, f_peak, f_rel = float(C.EV["target_bullseye_hit"]), float(C.EV["apple_aarpaar_peak"]), float(C.EV["volunteer_relief_gasp"])
    key_frames = sorted(set([1, 780, 796, 820, 845, 872, 890, 1303, 1360, 1405, 1412, 1426, 1442, 1460, 1474, 1485, 1502, 1520, 1542, C.TOTAL_FRAMES]))
    for f in key_frames:
        t = (f - 1) / float(C.FPS)
        flinch = C.smoothstep(f_hit - 4.0, f_hit + 14.0, float(f)) * (1.0 - C.smoothstep(f_peak + 14.0, f_rel + 10.0, float(f)))
        relief = C.smoothstep(f_rel - 8.0, f_rel + 28.0, float(f))
        nervous = C.smoothstep(790.0, 835.0, float(f)) * (1.0 - 0.85 * relief)
        rig.location = Vector((base_x + 0.020 * flinch, base_y + 0.0025 * math.sin(t * 22.0) * nervous, base_z - 0.068 * flinch - 0.012 * relief))
        rig.keyframe_insert("location", frame=f)

        mc.apply_natural_stance(rig, frame=f, weight_shift=-0.06 + 0.14 * flinch, breath_phase=t * (3.6 if nervous > 0.3 else 1.8), knee_bend=0.06 + 0.28 * flinch)
        mc.set_bone_char_rot(rig, "spine02", 8.5 * flinch - 2.0 * relief, 0.0, -4.0 * flinch, frame=f)
        mc.set_bone_char_rot(rig, "neck01", 9.0 * flinch - 3.0 * relief, 0.0, -8.0 + 4.0 * relief, frame=f)
        mc.set_bone_char_rot(rig, "head", 6.5 * flinch - 5.5 * relief, 2.0 * math.sin(t * 9.0) * nervous, -12.0 + 6.0 * relief, frame=f)

        ua_l = (C.lerp(4.0, -28.0, flinch) + 6.0 * relief, C.lerp(18.0, 34.0, flinch), C.lerp(-8.0, -24.0, flinch))
        la_l = (C.lerp(-36.0, -78.0, flinch) + 22.0 * relief, 0.0, C.lerp(-8.0, -16.0, flinch))
        ua_r = (C.lerp(4.0, -28.0, flinch) + 6.0 * relief, C.lerp(-18.0, -34.0, flinch), C.lerp(8.0, 24.0, flinch))
        la_r = (C.lerp(-36.0, -78.0, flinch) + 22.0 * relief, 0.0, C.lerp(8.0, 16.0, flinch))
        mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=f); mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=f)

        jaw_deg = 2.5 * nervous + 9.5 * flinch + 6.8 * relief * (1.0 - 0.55 * C.smoothstep(1515.0, 1560.0, float(f)))
        brow = 0.78 * nervous - 0.70 * flinch + 0.80 * relief
        smile = -0.28 * nervous - 0.35 * flinch + 0.45 * C.smoothstep(1505.0, 1555.0, float(f))
        mc.apply_facial_acting(
            rig, t, frame=f, jaw_open_deg=min(12.5, max(0.0, jaw_deg)), brow_lift=brow, smile=smile,
            blink_period=1.8 if flinch > 0.3 else 3.4, blink_phase=0.2,
            eye_yaw_deg=-16.0 * nervous + 4.0 * relief, eye_pitch_deg=12.0 * nervous + 14.0 * relief,
        )
        for side in ("L", "R"):
            if f"orbicularis03.{side}" in rig.pose.bones:
                mc.set_bone_char_rot(rig, f"orbicularis03.{side}", 24.0 * flinch - 7.5 * nervous - 8.0 * relief, 0.0, 0.0, frame=f)


def build_volunteer_and_apple(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble photoreal MPFB2 target volunteer with expressive emotions + splitting crimson apple at `C.TARGET_POS`."""
    rig, body, equipped = _load_volunteer_mpfb(col, mats)
    _align_and_animate_volunteer(rig, body, equipped)
    apple_info = crossbow_apple.build_apple_and_splash(col, mats)
    print(f"[Volunteer+Apple] Pre-baked MPFB2 volunteer aligned under plump crimson two-half apple at {C.TARGET_POS}", flush=True)
    return {"rig": rig, "body": body, "equipped": equipped, "apple": apple_info}
