"""hero_hp_actor.py — Real Blendkit Rigify MPFB2 Male Character, AgX Skin, Action Stance, Recoil & X-Ray Torso (<= 335 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import hollowpoint_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_rig_ik as RIK  # noqa: E402
import studio_vfx as SVFX  # noqa: E402


def _purge_rigify_widgets() -> int:
    """Remove all Rigify `WGT-*` / `CS_*` widget meshes so ZERO control widgets ever render."""
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True)
            removed += 1
    return removed


def _grade_agx_warm_skin_and_wardrobe(meshes: list[Any]) -> None:
    """Apply mandatory AgX warm skin grading (`Gamma 1.16 -> HSV(0.495,1.16,0.84)` + SSS 0.26) & matte wool suit."""
    for obj in meshes:
        low = obj.name.lower()
        if any(k in low for k in ("default simple", "eye", "eyelash")):
            obj.visible_shadow = False
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes or not mat.node_tree:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            mlow = mat.name.lower()
            if "body" in mlow or low == "human":
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    src_sock = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    gam = nt.nodes.new("ShaderNodeGamma")
                    gam.inputs["Gamma"].default_value = 1.22
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Hue"].default_value = 0.495
                    hsv.inputs["Saturation"].default_value = 1.18
                    hsv.inputs["Value"].default_value = 0.68
                    nt.links.new(src_sock, gam.inputs["Color"])
                    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], bc)
                bsdf.inputs["Roughness"].default_value = 0.46
                for k, v in (
                    ("Specular IOR Level", 0.36), ("Subsurface Weight", 0.26),
                    ("Subsurface Scale", 0.012), ("Subsurface Radius", (1.0, 0.35, 0.20)),
                ):
                    if k in bsdf.inputs:
                        bsdf.inputs[k].default_value = v
                if hasattr(bsdf, "subsurface_method"):
                    try:
                        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                    except Exception:
                        pass
            elif "suit" in mlow:
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    src_sock = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    mx = nt.nodes.new("ShaderNodeMix")
                    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
                    mx.inputs[0].default_value = 1.0
                    mx.inputs[7].default_value = (0.024, 0.030, 0.044, 1.0)
                    nt.links.new(src_sock, mx.inputs[6])
                    nt.links.new(mx.outputs[2], bc)
                r_in = bsdf.inputs["Roughness"]
                for lk in list(r_in.links):
                    nt.links.remove(lk)
                r_in.default_value = 0.84
                for k, v in (("Sheen Weight", 0.32), ("Sheen Roughness", 0.62), ("Specular IOR Level", 0.18)):
                    if k in bsdf.inputs:
                        bsdf.inputs[k].default_value = v
            elif "afro" in mlow or "hair" in mlow:
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    src_sock = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    mx = nt.nodes.new("ShaderNodeMix")
                    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
                    mx.inputs[0].default_value = 1.0
                    mx.inputs[7].default_value = (0.014, 0.011, 0.009, 1.0)
                    nt.links.new(src_sock, mx.inputs[6])
                    nt.links.new(mx.outputs[2], bc)
                bsdf.inputs["Roughness"].default_value = 0.72
                for k, v in (("Specular IOR Level", 0.15), ("Sheen Weight", 0.14)):
                    if k in bsdf.inputs:
                        bsdf.inputs[k].default_value = v


def _set_bone_rot(arm: Any, bname: str, rx_deg: float, ry_deg: float, rz_deg: float, frame: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    eul = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=frame)
    else:
        pb.rotation_euler = eul
        pb.keyframe_insert("rotation_euler", frame=frame)


def _pose_tactical_stance_and_recoil(arm: Any) -> None:
    """Kill A-pose via `force_rigify_fk_arms`, pose tactical action stance + somatic chest recoil @ f=260."""
    RIK.force_rigify_fk_arms(arm)
    for side in ("L", "R"):
        for grp in ("f_index", "f_middle", "f_ring", "f_pinky"):
            pb = arm.pose.bones.get(f"{grp}.01_master.{side}")
            if pb is not None:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = (math.radians(42.0), 0.0, 0.0)
                pb.keyframe_insert("rotation_euler", frame=1)
        th = arm.pose.bones.get(f"thumb.01_master.{side}")
        if th is not None:
            th.rotation_mode = "XYZ"
            th.rotation_euler = (math.radians(26.0), math.radians(16.0 if side == "L" else -16.0), 0.0)
            th.keyframe_insert("rotation_euler", frame=1)

    prev_q: dict[str, Any] = {}
    kfs = sorted({1, 60, 140, 220, 258, 260, 263, 268, 274, 286, 305, 340, 420, 560, 760, 860, C.TOTAL_FRAMES})
    for f in kfs:
        ff = float(f)
        rec = C.actor_recoil_t(ff)
        breath = math.sin(2.0 * math.pi * (ff / 195.0)) * (1.0 - 0.65 * rec)
        pb_t = arm.pose.bones.get("torso")
        if pb_t is not None:
            pb_t.location = (0.0, 0.042 * rec, -0.012 * rec + 0.004 * breath)
            pb_t.keyframe_insert("location", frame=f)
        _set_bone_rot(arm, "torso", -3.0 - 4.5 * rec, 0.0, 8.0 + 4.0 * rec, f)
        _set_bone_rot(arm, "chest", 2.0 + 1.2 * breath - 14.5 * rec, 0.0, -5.0 + 8.0 * rec, f)
        _set_bone_rot(arm, "spine_fk.003", 1.5 - 5.0 * rec, 0.0, 0.0, f)
        rec_head = C.actor_recoil_t(max(1.0, ff - 3.0))
        _set_bone_rot(arm, "neck", 2.0 - 6.0 * rec_head, 0.0, -4.0 + 3.0 * rec_head, f)
        _set_bone_rot(arm, "head", 3.0 - 9.0 * rec_head, -2.0 * rec_head, -8.0 + 5.0 * rec_head, f)
        _set_bone_rot(arm, "shoulder.L", 0.0, 0.0, -5.0 - 7.0 * rec, f)
        _set_bone_rot(arm, "shoulder.R", 0.0, 0.0,  6.0 + 9.0 * rec, f)
        bpy.context.view_layer.update()

        # Analytical 2-bone IK on Rigify FK arms:
        # Left arm (camera side -Y): relaxed bent near left hip so chest X-ray is 100% open!
        # Right arm (far +Y side): crisp defensive guard positioned clear of X-ray chamber!
        l_hand = (0.220 + 0.060 * rec, -0.265 - 0.040 * rec, 0.995 + 0.030 * rec)
        l_pole = (0.400, -0.350, 1.060)
        r_hand = (-0.195 + 0.040 * rec, 0.285 + 0.045 * rec, 1.245 + 0.055 * rec)
        r_pole = (0.020, 0.480, 1.050)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", l_hand, l_pole, prev_quats=prev_q, frame=f)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", r_hand, r_pole, prev_quats=prev_q, frame=f)

        wince = C.smoothstep(259.0, 266.0, ff) * (1.0 - 0.55 * C.smoothstep(320.0, 440.0, ff))
        RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=0.95 * wince, frame=f, rig_type="rigify")

    ad = getattr(arm, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _finish_xray_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _build_xray_internal_anatomy(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """100% YouTube-safe translucent sapphire-amber torso chamber + stylized ivory-blue X-ray ribs & spine."""
    xray_root = bpy.data.objects.new("Actor_XRay_Anatomy_Root", None)
    xray_root.empty_display_type, xray_root.empty_display_size = "PLAIN_AXES", 0.03
    xray_root.location = C.XRAY_CENTER
    xray_root.rotation_euler = Euler((0.0, 0.0, math.radians(C.ACTOR_YAW_DEG)), "XYZ")
    xray_root.parent = parent
    col.objects.link(xray_root)

    # 1. Translucent sapphire-amber ballistic/anatomical torso core (nestled 100% flush inside chest!)
    bm_t = bmesh.new()
    bmesh.ops.create_icosphere(bm_t, subdivisions=4, radius=1.0)
    for v in bm_t.verts:
        v.co = Vector((v.co.x * 0.118, v.co.y * 0.094, v.co.z * 0.145))
    tissue = _finish_xray_mesh("Actor_XRay_Tissue_Core", bm_t, mats.get("xray_tissue_core"), col, xray_root)

    # 2. Stylized luminous white-ivory X-ray ribcage & thoracic spine (clean arched tubes, clear center view!)
    bm_b = bmesh.new()
    for iv in range(7):
        zv = -0.105 + iv * 0.035
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=1.0, matrix=Matrix.Translation((0.0, 0.074, zv)) @ Matrix.Diagonal((0.019, 0.016, 0.013, 1.0)))
    for ir, (rz, rx_w, ry_d, r_tube) in enumerate((
        ( 0.095, 0.104, 0.078, 0.0048),
        ( 0.060, 0.114, 0.086, 0.0050),
        (-0.044, 0.116, 0.086, 0.0050),
        (-0.078, 0.110, 0.082, 0.0048),
        (-0.110, 0.100, 0.074, 0.0044),
    )):
        for side in (-1.0, 1.0):
            n_u, n_c = 20, 10
            rings = []
            for iu in range(n_u + 1):
                u = iu / float(n_u)
                ang = C.lerp(0.14 * math.pi, 0.88 * math.pi, u)
                px = side * rx_w * math.sin(ang)
                py = -ry_d * math.cos(ang)
                pz = rz - 0.016 * math.sin(math.pi * u)
                tx = side * rx_w * math.cos(ang)
                ty = ry_d * math.sin(ang)
                t_vec = Vector((tx, ty, 0.0)).normalized()
                n_vec = Vector((t_vec.y, -t_vec.x, 0.0)).normalized()
                b_vec = Vector((0.0, 0.0, 1.0))
                ring = [
                    bm_b.verts.new(Vector((px, py, pz)) + (n_vec * math.cos(2.0 * math.pi * ic / n_c) + b_vec * math.sin(2.0 * math.pi * ic / n_c)) * r_tube)
                    for ic in range(n_c)
                ]
                rings.append(ring)
            for iu in range(n_u):
                r0, r1 = rings[iu], rings[iu + 1]
                for ic in range(n_c):
                    icn = (ic + 1) % n_c
                    bm_b.faces.new((r0[ic], r0[icn], r1[icn], r1[ic])).smooth = True
    bones = _finish_xray_mesh("Actor_XRay_Ribcage", bm_b, mats.get("xray_bone"), col, xray_root)

    # Reveal smoothly as spatial X-ray window opens (f=286..960)
    for obj in (tissue, bones):
        for f in (285, 295, 325, 355, C.TOTAL_FRAMES):
            s = max(0.05, C.xray_window_t(float(f)))
            obj.scale = (s, s, s)
            obj.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("scale",))
        SA.keyframe_visibility(obj, [(286, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"xray_root": xray_root, "tissue_core": tissue, "ribcage": bones}


def build_hero_actor(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Load real Rigify MPFB2 Male Character, kill A-pose, grade AgX skin, animate recoil & chest X-ray."""
    hero_parent = local_roots.get("hero")
    actor_root = cc0_assets.load_blendkit_model(
        C.ASSET_IDS["actor_blendkit_id"], root_name="Actor_Target_Root",
        collection=col, target_max_dim_m=None, ground_z0=True,
    )
    purged = _purge_rigify_widgets()
    actor_root.parent = hero_parent
    actor_root.location = C.ACTOR_POS
    actor_root.rotation_euler = Euler((0.0, 0.0, math.radians(C.ACTOR_YAW_DEG)), "XYZ")
    bpy.context.view_layer.update()

    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None:
        raise RuntimeError("Blendkit Rigify actor import produced no armature!")

    body_obj = next((o for o in meshes if o.name.lower().startswith("human") and "." not in o.name), None)
    suit_obj = next((o for o in meshes if "suit" in o.name.lower()), None)
    if body_obj is not None:
        RIK.apply_underclothes_shrink(body_obj, strength=-0.010)
    _grade_agx_warm_skin_and_wardrobe(meshes)
    _pose_tactical_stance_and_recoil(arm)

    # Inject spatial Fresnel X-ray chest window into suit & body meshes (100% solid during impact f=260!)
    xray_mask = bpy.data.objects.new("Actor_XRay_Mask_Empty", None)
    xray_mask.empty_display_type, xray_mask.empty_display_size = "SPHERE", C.XRAY_RADIUS_M
    xray_mask.location = C.XRAY_CENTER
    xray_mask.parent = hero_parent
    col.objects.link(xray_mask)

    patched_mats: list[Any] = []
    for target_mesh in (suit_obj, body_obj):
        if target_mesh is not None:
            patched_mats.extend(
                SVFX.inject_spatial_xray(
                    target_mesh, xray_mask, radius_m=C.XRAY_RADIUS_M, feather_m=0.048,
                    rim_color=(0.18, 0.80, 1.0), rim_strength=1.9,
                )
            )
    for pm in patched_mats:
        nt = pm.node_tree
        von = nt.nodes.get("XRayEnable")
        vr = nt.nodes.get("XRayRadius")
        for f in (1, 284, 295, 315, 335, 355, C.TOTAL_FRAMES):
            xt = C.xray_window_t(float(f))
            if von is not None:
                von.outputs[0].default_value = xt
                von.outputs[0].keyframe_insert("default_value", frame=f)
            if vr is not None:
                vr.outputs[0].default_value = C.lerp(0.035, C.XRAY_RADIUS_M, xt)
                vr.outputs[0].keyframe_insert("default_value", frame=f)
        SA.set_fcurve_interp(nt, interp="LINEAR")

    xray_parts = _build_xray_internal_anatomy(col, mats, hero_parent)
    print(f"[Actor] Loaded Rigify male ({len(meshes)} meshes, purged {purged} WGT widgets, X-ray patched {len(patched_mats)} mats).", flush=True)
    return {"actor_root": actor_root, "armature": arm, "meshes": meshes, "xray_mask": xray_mask, **xray_parts}
