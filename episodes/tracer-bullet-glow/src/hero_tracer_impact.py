"""hero_tracer_impact.py — Beat 5 Real Tactical Helmet, Plate Carrier Vest, Combat Shirt, Real Skull Cutaway & Fresnel X-Ray (<= 295 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_tracer_impact_vfx as IVFX
import hero_tracer_skull as SK
import hero_tracer_tactical as TAC
import studio_animation as SA
import studio_rig_ik as RIK
import tracer_contract as C


def _purge_widgets() -> int:
    n = 0
    for o in list(bpy.data.objects):
        up = o.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(o, do_unlink=True); n += 1
    return n


def _inject_fresnel_xray(mat: Any, rim_rgb: tuple[float, float, float] = (0.24, 0.42, 0.68), rim_str: float = 1.25, max_alpha: float = 0.42) -> Any:
    """Wrap material with animated `XRayFade` -> crisp backface-culled cool-slate Fresnel rim (`pow(Facing, 3.5)`)."""
    if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None:
        return None
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked), None)
    if out is None:
        return None
    orig = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    vf = nt.nodes.new("ShaderNodeValue"); vf.name, vf.label, vf.outputs[0].default_value = "XRayFade", "XRayFade", 0.0
    lw, geom, lp = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLightPath")
    lw.inputs["Blend"].default_value = 0.46
    m_pow, m_inv, m_fr, m_cam, m_a = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
    m_pow.operation, m_pow.use_clamp, m_pow.inputs[1].default_value = "POWER", True, 3.5
    m_inv.operation, m_inv.use_clamp, m_inv.inputs[0].default_value = "SUBTRACT", True, 1.0
    for m in (m_fr, m_cam, m_a):
        m.operation, m.use_clamp = "MULTIPLY", True
    m_a.inputs[1].default_value = float(max_alpha)
    em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    mx_g, mx_x, mx_sh = (nt.nodes.new("ShaderNodeMixShader") for _ in range(3))
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rim_rgb, 1.0), float(rim_str)
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for a, b in (
        (lw.outputs["Facing"], m_pow.inputs[0]), (geom.outputs["Backfacing"], m_inv.inputs[1]),
        (m_pow.outputs["Value"], m_fr.inputs[0]), (m_inv.outputs["Value"], m_fr.inputs[1]),
        (m_fr.outputs["Value"], m_cam.inputs[0]), (lp.outputs["Is Camera Ray"], m_cam.inputs[1]),
        (m_cam.outputs["Value"], m_a.inputs[0]), (m_a.outputs["Value"], mx_g.inputs["Fac"]),
        (tr.outputs["BSDF"], mx_g.inputs[1]), (em.outputs["Emission"], mx_g.inputs[2]),
        (vf.outputs[0], mx_x.inputs["Fac"]), (orig, mx_x.inputs[1]), (mx_g.outputs["Shader"], mx_x.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"]), (mx_x.outputs["Shader"], mx_sh.inputs[1]), (tr.outputs["BSDF"], mx_sh.inputs[2]),
        (mx_sh.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return vf


def _prepare_actor_wardrobe(meshes: list[Any], tmats: dict[str, Any], impact_root: Any) -> tuple[list[Any], list[Any], list[Any], Any]:
    """Delete formal suit blazer + afro hair, unmask Human torso, apply matte AgX skin pores (head/neck) + dark combat shirt (torso)."""
    kept, xray_mats, hide_in_xray, body_obj = [], [], [], None
    for o in list(meshes):
        low = o.name.lower()
        if any(k in low for k in ("afro", "hair", "dread", "wig", "suit", "jacket", "tie")):
            md = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if md is not None and md.users == 0:
                bpy.data.meshes.remove(md)
            continue
        kept.append(o)
        if "eyebrow" in low:
            TAC.polish_actor_eyebrows(o)
        if any(k in low for k in ("default simple", "eye", "eyelash", "eyebrow", "tongue", "teeth")):
            o.visible_shadow = False
            hide_in_xray.append(o)
            continue
        if "shoe" in low:
            SK._assign_mats(o, [tmats["combat_shirt"]])
            continue
        if low == "human":
            body_obj = o
            for mod in list(o.modifiers):
                if "suit" in mod.name.lower():
                    o.modifiers.remove(mod)
            skin_mat = None
            if o.material_slots and o.material_slots[0].material:
                skin_mat = o.material_slots[0].material.copy()
                o.material_slots[0].material = skin_mat
                nt = skin_mat.node_tree
                bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf is not None:
                    bc = bsdf.inputs["Base Color"]
                    if bc.is_linked:
                        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                        gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                        gam.inputs["Gamma"].default_value = 1.16
                        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.16, 0.84
                        nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                    bsdf.inputs["Roughness"].default_value = 0.54
                    for k, v in (("Specular IOR Level", 0.24), ("Subsurface Weight", 0.22), ("Subsurface Scale", 0.008)):
                        if k in bsdf.inputs:
                            bsdf.inputs[k].default_value = v
                    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = impact_root
                    npore = nt.nodes.new("ShaderNodeTexNoise")
                    npore.inputs["Scale"].default_value, npore.inputs["Detail"].default_value, npore.inputs["Roughness"].default_value = 480.0, 6.0, 0.65
                    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.14, 0.00035
                    nt.links.new(tc.outputs["Object"], npore.inputs["Vector"])
                    nt.links.new(npore.outputs["Fac"], bp.inputs["Height"])
                    if not bsdf.inputs["Normal"].is_linked:
                        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
                xray_mats.append(skin_mat)
            # Extend dark combat shirt smoothly up to mock-neck height (z < 1.564) so ZERO skin/clay split shows inside vest neckline!
            o.data.materials.append(tmats["combat_shirt"])
            shirt_idx = len(o.data.materials) - 1
            for poly in o.data.polygons:
                if poly.center.z < 1.564:
                    poly.material_index = shirt_idx
    return kept, xray_mats, hide_in_xray, body_obj


def _pose_and_animate_actor(arm: Any, skull_root: Any) -> None:
    """Pose alert combat stance, tense furrowed-brow + clenched-jaw expression on entry (f=825), and slight backward head impulse."""
    RIK.force_rigify_fk_arms(arm)
    for side in ("L", "R"):
        s_sgn = 1.0 if side == "L" else -1.0
        for bn, rot in ((f"shoulder.{side}", (-4.0, 0.0, -10.0 * s_sgn)), (f"upper_arm_fk.{side}", (18.0, 0.0, -48.0 * s_sgn)), (f"forearm_fk.{side}", (-32.0, 0.0, 0.0))):
            pb = arm.pose.bones.get(bn)
            if pb is not None:
                eul = Euler(tuple(math.radians(a) for a in rot), "XYZ")
                if pb.rotation_mode == "QUATERNION":
                    pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=1)
                else:
                    pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=1)
    # Gritty tense watchpost expression: strong furrowed brow, narrowed intense eyes, clenched jaw & taut lips
    for bn, loc_off in (
        ("brow.B.L", (0.0018, -0.0052, 0.0)), ("brow.B.R", (-0.0018, -0.0052, 0.0)),
        ("brow.B.L.001", (0.0012, -0.0044, 0.0)), ("brow.B.R.001", (-0.0012, -0.0044, 0.0)),
        ("brow.B.L.002", (0.0, -0.0032, 0.0)), ("brow.B.R.002", (0.0, -0.0032, 0.0)),
        ("brow.T.L", (0.0015, -0.0036, 0.0)), ("brow.T.R", (-0.0015, -0.0036, 0.0)),
        ("lid.T.L", (0.0, -0.0028, 0.0)), ("lid.T.R", (0.0, -0.0028, 0.0)),
        ("lid.B.L", (0.0, 0.0020, 0.0)), ("lid.B.R", (0.0, 0.0020, 0.0)),
        ("lip.B", (0.0, 0.0020, -0.0012)), ("lip.T", (0.0, -0.0012, -0.0008)),
        ("chin", (0.0, 0.0018, -0.0012)),
    ):
        pb = arm.pose.bones.get(bn)
        if pb is not None:
            pb.location = Vector(loc_off); pb.keyframe_insert("location", frame=760)
    pb_jaw = arm.pose.bones.get("jaw_master")
    if pb_jaw is not None:
        eul_j = Euler((math.radians(-1.8), 0.0, 0.0), "XYZ")
        if pb_jaw.rotation_mode == "QUATERNION":
            pb_jaw.rotation_quaternion = eul_j.to_quaternion(); pb_jaw.keyframe_insert("rotation_quaternion", frame=760)
        else:
            pb_jaw.rotation_euler = eul_j; pb_jaw.keyframe_insert("rotation_euler", frame=760)
    yaw_skull = math.radians(90.0 + C.TARGET_ACTOR_YAW_DEG)
    for f in (1, 760, 825, 828, 842, 860, 875, 895, 920, C.TOTAL_FRAMES):
        rec = C.target_recoil_t(float(f))
        jolt = 0.006 * C.smoothstep(825.5, 836.0, float(f))
        skull_root.location = (C.HEAD_CENTER_X + 0.022 * rec + jolt, C.HEAD_CENTER_Y, C.HEAD_CENTER_Z - 0.005 * rec)
        skull_root.rotation_euler = (0.0, math.radians(7.8 * rec + 1.8 * C.smoothstep(825.5, 836.0, float(f))), yaw_skull)
        skull_root.keyframe_insert("location", frame=f); skull_root.keyframe_insert("rotation_euler", frame=f)
        for bn, deg_x in (("neck", -5.2 * rec - 1.2 * C.smoothstep(825.5, 836.0, float(f))), ("head", -6.8 * rec - 1.5 * C.smoothstep(825.5, 836.0, float(f)))):
            pb = arm.pose.bones.get(bn)
            if pb is not None:
                eul = Euler((math.radians(deg_x), 0.0, 0.0), "XYZ")
                if pb.rotation_mode == "QUATERNION":
                    pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
                else:
                    pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(skull_root, interp="LINEAR", data_paths=("location", "rotation_euler"))
    if arm.animation_data and arm.animation_data.action:
        for fc in SA.iter_action_fcurves(arm.animation_data.action, getattr(arm.animation_data, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _build_climax_rim_lights(col: Any) -> list[Any]:
    """Beat 5 controlled nocturnal moonlight rim & focused skull key (0.0W on f=1..765; tight spread prevents washing dark gear)."""
    out: list[Any] = []
    specs = (
        ("Impact_Skull_Key_Area", (3.24, -0.88, 0.56), (3.74, 0.0, -0.02), 14.0, (0.86, 0.91, 1.0), 0.72, 68.0, 0.28),
        ("Impact_Moon_BackRim", (3.94, 0.90, 0.68), (3.74, 0.0, -0.02), 26.0, (0.48, 0.72, 1.0), 0.92, 76.0, 0.34),
    )
    for nm, loc, tgt, energy, rgb, size, spr_deg, sp_fac in specs:
        ld = bpy.data.lights.new(nm, type="AREA"); ld.color, ld.shape, ld.size = rgb, "DISK", size
        if hasattr(ld, "spread"):
            ld.spread = math.radians(spr_deg)
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = sp_fac
        obj = bpy.data.objects.new(nm, ld); obj.location = Vector(loc)
        obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(obj, "visible_camera"):
            obj.visible_camera = False
        col.objects.link(obj)
        for f, e in ((1, 0.0), (765, 0.0), (795, energy), (C.TOTAL_FRAMES, energy)):
            ld.energy = e; ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        out.append(obj)
    return out


def build_hero_tracer_impact(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Beat 5 Tactical Operator with Dark Tactical PBR Helmet/Vest/Shirt, Fitted Mock-Neck Collar, Real Skull & X-Ray."""
    tf = C.TOTAL_FRAMES
    impact_root = bpy.data.objects.new("Hero_Impact_Root", None)
    impact_root.location = C.HEAD_CENTER; impact_root.rotation_mode = "XYZ"; col.objects.link(impact_root)
    skull_root = bpy.data.objects.new("Hero_Skull_Recoil_Root", None)
    skull_root.location = C.HEAD_CENTER; skull_root.rotation_mode = "XYZ"; col.objects.link(skull_root)
    local_roots["impact"] = impact_root

    imats = SK.build_impact_materials(impact_root)
    tmats = TAC.build_tactical_materials(impact_root)

    actor_root = cc0.load_blendkit_model(C.ASSET_IDS["actor_blendkit_id"], root_name="Target_Actor_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    _purge_widgets()
    actor_root.location, actor_root.rotation_euler = C.TARGET_ACTOR_POS, Euler((0.0, 0.0, math.radians(C.TARGET_ACTOR_YAW_DEG)), "XYZ")
    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    kept, xray_mats, hide_in_xray, body_obj = _prepare_actor_wardrobe(meshes, tmats, impact_root)
    if arm is not None:
        _pose_and_animate_actor(arm, skull_root)

    # Auto-snap actor so evaluated cranium center hits exact C.HEAD_CENTER (0.000mm trajectory alignment!)
    bpy.context.scene.frame_set(820); bpy.context.view_layer.update()
    if body_obj is not None:
        hpts = [body_obj.matrix_world @ v.co for v in body_obj.data.vertices if v.co.z >= 1.66]
        if hpts:
            cx = 0.5 * (min(p.x for p in hpts) + max(p.x for p in hpts))
            cy = 0.5 * (min(p.y for p in hpts) + max(p.y for p in hpts))
            cz = 0.5 * (min(p.z for p in hpts) + max(p.z for p in hpts))
            actor_root.location += Vector((C.HEAD_CENTER_X - cx, C.HEAD_CENTER_Y - cy, C.HEAD_CENTER_Z - cz))
            bpy.context.view_layer.update()

    # Load REAL sculpted/scanned ballistic helmet + NVG/ARC/Comtac hardware & tactical plate carrier
    helm_meshes = SK.load_glb_meshes("helmet_real.glb", skull_root, col, cast_shadow=True)
    helmet_shell = next((o for o in helm_meshes if "shell" in o.name.lower()), max(helm_meshes, key=lambda o: len(o.data.polygons)))
    helmet_hw = next((o for o in helm_meshes if o is not helmet_shell), None)
    SK._assign_mats(helmet_shell, [tmats["helmet_kevlar"]])
    if helmet_hw is not None:
        TAC.clean_and_shade_helmet_hardware(helmet_hw, tmats)

    vest_meshes = SK.load_glb_meshes("vest_real.glb", actor_root, col, cast_shadow=True)
    for vm in vest_meshes:
        SK._assign_mats(vm, [tmats["plate_carrier"]])
        for ms in vm.material_slots:
            ms.material = tmats["plate_carrier"]
    collar_obj = TAC.build_fitted_mockneck_collar(col, actor_root, tmats["combat_shirt"])

    skull_info = SK.build_skull_cutaway(col, imats, skull_root)
    vfx = IVFX.build_impact_vfx(col, imats, impact_root)
    rim_lights = _build_climax_rim_lights(col)

    # Synchronized crisp cool-slate/steel-blue Fresnel rim X-ray across outer head skin, helmet shell AND ALL helmet hardware!
    xray_specs = [(xm, 0.40) for xm in xray_mats] + [(tmats["helmet_kevlar"], 0.44), (tmats["helmet_hw"], 0.34), (tmats["helmet_rubber"], 0.34)]
    for xm, max_a in xray_specs:
        vf = _inject_fresnel_xray(xm, rim_rgb=(0.24, 0.44, 0.72), rim_str=1.28, max_alpha=max_a)
        if vf is not None:
            for f in (1, 825, 831, 844, 855, 882, 905, 925, tf):
                val = C.impact_xray_factor(float(f))
                if f >= 885:
                    val = max(val, C.lerp(0.96, 0.80, C.smoothstep(885.0, 960.0, float(f))))
                vf.outputs[0].default_value = val
                vf.outputs[0].keyframe_insert("default_value", frame=f)
            SA.set_fcurve_interp(xm.node_tree, interp="LINEAR")

    # Visibility hygiene: ALL Beat 5 target objects strictly hidden on f=1..754 (ZERO Beat 1-4 impact!)
    for obj in (*kept, *helm_meshes, *vest_meshes, collar_obj):
        if obj in hide_in_xray:
            SA.keyframe_visibility(obj, [(755, 836)], total_frames=tf)
        else:
            SA.keyframe_visibility(obj, [(755, tf)], total_frames=tf)

    print(f"[Impact] Real-Asset Beat 5: {len(helm_meshes)} Helmet + {len(vest_meshes)} PlateCarrier + Collar + {len(skull_info['all'])} Skull/Brain + {len(vfx['sparks'])} Sparks + {len(vfx['shards'])} Shards", flush=True)
    return {
        "impact_root": impact_root, "skull_root": skull_root, "actor_root": actor_root,
        "helmet": helmet_shell, "helmet_hw": helmet_hw, "vest": vest_meshes, "collar": collar_obj,
        "skull": skull_info["cranium"], "brain": skull_info["brain"], "vfx": vfx, "lights": rim_lights,
    }
