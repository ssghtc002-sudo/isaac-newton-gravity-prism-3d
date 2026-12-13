"""hero_hp_actor.py — Blendkit Rigify Male, Tactical Pose/Recoil & Clean X-Ray Cutaway Window (<= 230 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler  # type: ignore[import-not-found]
from mathutils.kdtree import KDTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import hero_hp_anatomy  # noqa: E402
import hero_hp_lookdev as ALOOK  # noqa: E402
import hero_hp_ragdoll as HRAG  # noqa: E402
import hollowpoint_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_rig_ik as RIK  # noqa: E402
import studio_vfx as SVFX  # noqa: E402


def _purge_rigify_widgets() -> int:
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True)
            removed += 1
    return removed


def _strip_tie_and_buttons_from_suit(suit_obj: Any) -> int:
    """Forcibly delete necktie & dress buttons in BMesh so ZERO tie ever survives."""
    bm = bmesh.new()
    bm.from_mesh(suit_obj.data)
    bm.verts.ensure_lookup_table()
    visited: set[int] = set()
    to_delete: list[Any] = []
    for v in bm.verts:
        if v.index in visited:
            continue
        stack, comp = [v], []
        while stack:
            cur = stack.pop()
            if cur.index in visited:
                continue
            visited.add(cur.index)
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    stack.append(ov)
        xs, zs = [c.co.x for c in comp], [c.co.z for c in comp]
        is_tie = (350 <= len(comp) <= 720 and min(xs) >= -0.050 and max(xs) <= 0.050 and min(zs) >= 1.26)
        is_button = (len(comp) <= 75 and min(xs) >= -0.040 and max(xs) <= 0.040)
        if is_tie or is_button:
            to_delete.extend(comp)
    removed = len(to_delete)
    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="VERTS")
        bm.to_mesh(suit_obj.data)
        suit_obj.data.update()
    bm.free()
    return removed


def _repair_zero_weight_verts(obj: Any) -> int:
    """Re-weight any zero/low-weight (<0.5) garment vertex to its nearest weighted neighbor (kills 1m protruding planks!)."""
    if obj is None or obj.type != "MESH" or not obj.vertex_groups:
        return 0
    me = obj.data
    good = [v for v in me.vertices if sum(g.weight for g in v.groups) >= 0.80]
    bad = [v for v in me.vertices if sum(g.weight for g in v.groups) < 0.50]
    if not good or not bad:
        return 0
    kd = KDTree(len(good))
    for i, v in enumerate(good):
        kd.insert(v.co, i)
    kd.balance()
    for v in bad:
        src = good[kd.find(v.co)[1]]
        w_pairs = [(g.group, float(g.weight)) for g in src.groups if g.weight > 1e-4]
        w_tot = sum(w for _, w in w_pairs) or 1.0
        for g in list(v.groups):
            obj.vertex_groups[g.group].remove([v.index])
        for gid, w in w_pairs:
            obj.vertex_groups[gid].add([v.index], w / w_tot, "REPLACE")
    me.update()
    return len(bad)


def _paint_thorax_xray_mask(body_obj: Any) -> None:
    """Paint rest-pose `ThoraxXRayMask` strictly inside thorax (`Z<=1.46m, |X|<=0.25m`): head/face/eyes stay 100% opaque!"""
    if body_obj is None or body_obj.type != "MESH":
        return
    me = body_obj.data
    attr = me.attributes.get("ThoraxXRayMask") or me.attributes.new(name="ThoraxXRayMask", type="FLOAT", domain="POINT")
    attr.data.foreach_set("value", [(1.0 - C.smoothstep(1.425, 1.460, v.co.z)) * C.smoothstep(1.060, 1.140, v.co.z) * (1.0 - C.smoothstep(0.215, 0.255, abs(v.co.x))) for v in me.vertices])
    me.update()


def _slim_athletic_torso(suit_obj: Any, body_obj: Any) -> None:
    """Flatten inflated chest & belly bulge cleanly into a lean athletic tactical torso silhouette."""
    for obj in (suit_obj, body_obj):
        if obj is None or obj.type != "MESH":
            continue
        for v in obj.data.vertices:
            x, y, z = v.co.x, v.co.y, v.co.z
            if 0.88 <= z <= 1.46 and abs(x) <= 0.24:
                w_belly = math.exp(-(((z - 1.16) / 0.145) ** 2))
                w_chest = math.exp(-(((z - 1.35) / 0.095) ** 2))
                wx = max(0.0, 1.0 - (abs(x) / 0.24) ** 2)
                if y < 0.080:
                    wy = C.clamp((0.080 - y) / 0.18, 0.0, 1.0)
                    v.co.y = y + (0.056 * w_belly + 0.032 * w_chest) * wx * wy
                v.co.x = x * (1.0 - 0.080 * w_belly - 0.038 * w_chest)
        obj.data.update()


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


def _pose_tactical_stance_and_recoil(arm: Any, meshes: list[Any]) -> None:
    """Visceral chest jolt at f=260 (f=1..760 locked) + Beat-4 comedic @zackdfilms kinetic collapse (f=768..960)."""
    RIK.force_rigify_fk_arms(arm)
    for side in ("L", "R"):
        for grp in ("f_index", "f_middle", "f_ring", "f_pinky"):
            pb = arm.pose.bones.get(f"{grp}.01_master.{side}")
            if pb is not None:
                pb.rotation_mode, pb.rotation_euler = "XYZ", (math.radians(46.0), 0.0, 0.0)
                pb.keyframe_insert("rotation_euler", frame=1)
        th = arm.pose.bones.get(f"thumb.01_master.{side}")
        if th is not None:
            th.rotation_mode, th.rotation_euler = "XYZ", (math.radians(28.0), math.radians(16.0 if side == "L" else -16.0), 0.0)
            th.keyframe_insert("rotation_euler", frame=1)
    prev_q: dict[str, Any] = {}
    for f in sorted({1, 60, 140, 220, 259, 262, 265, 269, 276, 288, 310, 345, 420, 560, 760}):
        ff = float(f)
        rec = C.actor_recoil_t(ff)
        jolt = C.smoothstep(260.0, 265.0, ff) * (1.0 - 0.55 * C.smoothstep(268.0, 312.0, ff))
        breath = math.sin(2.0 * math.pi * (ff / 185.0)) * (1.0 - 0.70 * rec)
        rec_head = C.actor_recoil_t(max(1.0, ff - 1.5))
        pb_t = arm.pose.bones.get("torso")
        if pb_t is not None:
            pb_t.location = (0.0, 0.020 * rec + 0.008 * jolt, -0.011 * rec + 0.004 * breath)
            pb_t.keyframe_insert("location", frame=f)
        _set_bone_rot(arm, "torso", -2.5 - 3.8 * rec, 0.0, 6.0 + 2.8 * rec, f)
        _set_bone_rot(arm, "chest", 3.0 + 1.2 * breath - 11.5 * rec - 3.5 * jolt, 0.0, -5.0 + 7.0 * rec, f)
        _set_bone_rot(arm, "spine_fk.003", 2.0 - 5.5 * rec - 2.5 * jolt, 0.0, 0.0, f)
        _set_bone_rot(arm, "neck", 2.0 - 9.5 * rec_head, 0.0, -4.0 + 4.5 * rec_head, f)
        _set_bone_rot(arm, "head", 3.0 - 14.5 * rec_head, -3.5 * rec_head, -12.0 + 6.5 * rec_head, f)
        _set_bone_rot(arm, "shoulder.L", -6.0 - 8.0 * rec, 0.0, -18.0 - 12.0 * rec, f)
        _set_bone_rot(arm, "shoulder.R", -3.0 - 7.0 * rec, 0.0, 6.0 + 10.0 * rec, f)
        bpy.context.view_layer.update()
        l_hand, l_pole = (0.375 + 0.045 * rec, -0.005 + 0.035 * rec, 1.015 + 0.035 * rec), (0.520 + 0.040 * rec, -0.025 + 0.040 * rec, 1.195)
        r_hand, r_pole = (0.015 + 0.040 * rec, 0.285 + 0.030 * rec, 1.065 + 0.065 * rec), (0.145, 0.380, 1.155)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", l_hand, l_pole, prev_quats=prev_q, frame=f)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", r_hand, r_pole, prev_quats=prev_q, frame=f)
        wince = C.smoothstep(258.5, 262.2, ff) * (1.0 - 0.42 * C.smoothstep(315.0, 450.0, ff))
        RIK.apply_calibrated_face_preset(arm, "pain_wince", intensity=1.08 * wince, frame=f, rig_type="rigify")
        pb_j = arm.pose.bones.get("jaw_master")
        if pb_j is not None:
            pb_j.rotation_mode, pb_j.rotation_euler = "XYZ", (math.radians(7.6 * wince), 0.0, 0.0)
            pb_j.keyframe_insert("rotation_euler", frame=f)
    HRAG.animate_beat4_ragdoll(arm, meshes, prev_q)
    ad = getattr(arm, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _add_xray_cutout_mask_mod(obj: Any, xray_mask: Any) -> None:
    """Add animated `MASK` modifier physically removing interior chest window verts on f=456..814 (0 raycast hits!)."""
    mw_o, mw_m_inv = obj.matrix_world, xray_mask.matrix_world.inverted()
    vg = obj.vertex_groups.new(name="XRay_Cutout_Window")
    v_ids = [v.index for v in obj.data.vertices if (mw_m_inv @ (mw_o @ v.co)).length <= 0.195]
    if not v_ids:
        return
    vg.add(v_ids, 1.0, "REPLACE")
    mod = obj.modifiers.new("XRay_Window_Mask", "MASK")
    mod.vertex_group, mod.invert_vertex_group = vg.name, True
    for f, on in ((1, False), (455, False), (456, True), (814, True), (815, False), (C.TOTAL_FRAMES, False)):
        mod.show_viewport, mod.show_render = on, on
        mod.keyframe_insert("show_viewport", frame=f)
        mod.keyframe_insert("show_render", frame=f)
    SA.set_fcurve_interp(obj, interp="CONSTANT", data_paths=(f'modifiers["{mod.name}"].show_viewport', f'modifiers["{mod.name}"].show_render'))


def _patch_macro_silhouette_and_backface(mat: Any, gate_thorax_attr: bool = False) -> None:
    """Tune Fresnel^3.4 X-ray shell with subtle thoracic depth + macro fade (gated strictly to thorax on body_obj!)."""
    nt = mat.node_tree
    von = nt.nodes.get("XRayEnable")
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked), None)
    if von is None or out is None:
        return
    # Tune spatial X-ray Fresnel strictly to `pow(1 - |N.V|, 3.4)` + clean transparent transition (ZERO grey neck band!)
    for nd in nt.nodes:
        if nd.type == "LAYER_WEIGHT" and abs(nd.inputs["Blend"].default_value - 0.35) < 0.02:
            nd.inputs["Blend"].default_value = 0.50
        elif nd.type == "MATH" and nd.operation == "POWER" and abs(nd.inputs[1].default_value - 3.6) < 0.05:
            nd.inputs[1].default_value = 3.4
        elif nd.type == "BSDF_TRANSPARENT" and nd.inputs["Color"].default_value[0] < 0.99:
            nd.inputs["Color"].default_value = (0.94, 0.96, 0.98, 1.0)
    orig = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    # Gate XRayEnable strictly to ThoraxXRayMask on Human skin so head/face/eyes/mouth/hands/legs NEVER ghost!
    von_eff = von.outputs[0]
    attr_tx = None
    if gate_thorax_attr:
        attr_tx = nt.nodes.new("ShaderNodeAttribute")
        attr_tx.attribute_name = "ThoraxXRayMask"
        m_tx = nt.nodes.new("ShaderNodeMath")
        m_tx.operation, m_tx.use_clamp = "MULTIPLY", True
        existing_von_dsts = [lk.to_socket for lk in list(von.outputs[0].links)]
        for lk in list(von.outputs[0].links):
            nt.links.remove(lk)
        nt.links.new(von.outputs[0], m_tx.inputs[0])
        nt.links.new(attr_tx.outputs["Fac"], m_tx.inputs[1])
        for dst in existing_von_dsts:
            nt.links.new(m_tx.outputs["Value"], dst)
        von_eff = m_tx.outputs["Value"]

    # 1. Backface cull during any X-ray so ZERO curved interior hoop ever appears
    geom, mult_bf, tr_bf, mx_bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mult_bf.operation, mult_bf.use_clamp = "MULTIPLY", True
    tr_bf.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for a, b in ((geom.outputs["Backfacing"], mult_bf.inputs[0]), (von_eff, mult_bf.inputs[1]), (mult_bf.outputs["Value"], mx_bf.inputs["Fac"]), (orig, mx_bf.inputs[1]), (tr_bf.outputs["BSDF"], mx_bf.inputs[2])):
        nt.links.new(a, b)

    # 2. MacroXRayFade: fades exterior thorax to dark charcoal-blue whisper rim (`Facing^4.5`, alpha <= 0.10)
    v_mac = nt.nodes.new("ShaderNodeValue")
    v_mac.name, v_mac.label, v_mac.outputs[0].default_value = "MacroXRayFade", "MacroXRayFade", 0.0
    vmac_eff = v_mac.outputs[0]
    if attr_tx is not None:
        m_mx = nt.nodes.new("ShaderNodeMath")
        m_mx.operation, m_mx.use_clamp = "MULTIPLY", True
        nt.links.new(v_mac.outputs[0], m_mx.inputs[0])
        nt.links.new(attr_tx.outputs["Fac"], m_mx.inputs[1])
        vmac_eff = m_mx.outputs["Value"]
    lw, lp = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeLightPath")
    lw.inputs["Blend"].default_value = 0.36
    m_pow, m_fr, m_inv, m_cam, m_a = (nt.nodes.new("ShaderNodeMath") for _ in range(5))
    m_pow.operation, m_pow.use_clamp, m_pow.inputs[1].default_value = "POWER", True, 4.5
    m_inv.operation, m_inv.use_clamp, m_inv.inputs[0].default_value = "SUBTRACT", True, 1.0
    m_fr.operation, m_fr.use_clamp = "MULTIPLY", True
    m_cam.operation, m_cam.use_clamp = "MULTIPLY", True
    m_a.operation, m_a.use_clamp, m_a.inputs[1].default_value = "MULTIPLY", True, 0.10
    em_ghost, tr_g, mx_g, mx_mac = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    em_ghost.inputs["Color"].default_value, em_ghost.inputs["Strength"].default_value = (0.012, 0.022, 0.038, 1.0), 0.65
    tr_g.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for a, b in (
        (lw.outputs["Facing"], m_pow.inputs[0]), (geom.outputs["Backfacing"], m_inv.inputs[1]),
        (m_pow.outputs["Value"], m_fr.inputs[0]), (m_inv.outputs["Value"], m_fr.inputs[1]),
        (m_fr.outputs["Value"], m_cam.inputs[0]), (lp.outputs["Is Camera Ray"], m_cam.inputs[1]),
        (m_cam.outputs["Value"], m_a.inputs[0]), (m_a.outputs["Value"], mx_g.inputs["Fac"]),
        (tr_g.outputs["BSDF"], mx_g.inputs[1]), (em_ghost.outputs["Emission"], mx_g.inputs[2]),
        (vmac_eff, mx_mac.inputs["Fac"]), (mx_bf.outputs["Shader"], mx_mac.inputs[1]), (mx_g.outputs["Shader"], mx_mac.inputs[2]),
        (mx_mac.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)


def build_hero_actor(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Load real Rigify male, strip tie, build 2 fitted 3D eyebrows, textured tactical jacket & seam-free X-ray."""
    hero_parent = local_roots.get("hero")
    actor_root = cc0_assets.load_blendkit_model(C.ASSET_IDS["actor_blendkit_id"], root_name="Actor_Target_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    purged = _purge_rigify_widgets()
    actor_root.parent, actor_root.location, actor_root.rotation_euler = hero_parent, C.ACTOR_POS, Euler((0.0, 0.0, math.radians(C.ACTOR_YAW_DEG)), "XYZ")
    bpy.context.view_layer.update()
    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None:
        raise RuntimeError("Blendkit Rigify actor import produced no armature!")
    import hero_hp_garments as HGARM
    body_obj = next((o for o in meshes if o.name.lower().startswith("human") and "." not in o.name), None)
    suit_obj = next((o for o in meshes if "suit" in o.name.lower()), None)
    shoe_obj = next((o for o in meshes if "shoe" in o.name.lower()), None)
    tie_verts = _strip_tie_and_buttons_from_suit(suit_obj) if suit_obj is not None else 0
    repaired_w = sum(_repair_zero_weight_verts(m) for m in meshes if any(md.type == "ARMATURE" for md in m.modifiers))
    _slim_athletic_torso(suit_obj, body_obj)
    HGARM.fix_garment_weights_and_smooth(suit_obj, shoe_obj)
    _paint_thorax_xray_mask(body_obj)
    meshes = ALOOK.purge_banana_hair_and_paint_buzzcut(meshes, body_obj)
    if body_obj is not None:
        RIK.apply_underclothes_shrink(body_obj, strength=-0.010)
        ALOOK.strip_head_from_underclothes_shrink(body_obj)
    ALOOK.grade_character_materials(meshes)
    _pose_tactical_stance_and_recoil(arm, meshes)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    eyebrows_objs = ALOOK.build_sculpted_eyebrows(arm, col, meshes)
    meshes.extend(eyebrows_objs)

    # Bone-lock X-ray cutaway sphere to thoracic bone (DEF-spine.004) at locked Beat-3 f=540 pose!
    xray_mask = bpy.data.objects.new("Actor_XRay_Mask_Empty", None)
    xray_mask.empty_display_type, xray_mask.empty_display_size = "SPHERE", 0.240
    xray_mask.location, xray_mask.scale, xray_mask.parent = (0.145, 0.024, 1.360), (1.38, 1.44, 0.88), hero_parent
    col.objects.link(xray_mask)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    patched_mats: list[Any] = []
    for target_mesh, gate_tx in ((suit_obj, False), (body_obj, True)):
        if target_mesh is not None:
            _add_xray_cutout_mask_mod(target_mesh, xray_mask)
            pm_list = SVFX.inject_spatial_xray(target_mesh, xray_mask, radius_m=0.238, feather_m=0.115, rim_color=(0.04, 0.11, 0.20), rim_strength=0.14)
            for pm in pm_list:
                _patch_macro_silhouette_and_backface(pm, gate_thorax_attr=gate_tx)
            patched_mats.extend(pm_list)
    HRAG.lock_object_to_thorax_bone(xray_mask, arm, ref_frame=540)
    for pm in patched_mats:
        nt = pm.node_tree
        von, vr, vmac = nt.nodes.get("XRayEnable"), nt.nodes.get("XRayRadius"), nt.nodes.get("MacroXRayFade")
        for f in (1, 284, 295, 315, 340, 355, 795, 802, 808, 814, 815, 820, 824, 826, 830, C.TOTAL_FRAMES):
            xt = C.xray_window_t(float(f))
            mt = C.smoothstep(315.0, 342.0, float(f)) * (1.0 - C.smoothstep(802.0, 824.0, float(f)))
            if von is not None:
                von.outputs[0].default_value = xt
                von.outputs[0].keyframe_insert("default_value", frame=f)
            if vr is not None:
                vr.outputs[0].default_value = C.lerp(0.036, 0.238, xt)
                vr.outputs[0].keyframe_insert("default_value", frame=f)
            if vmac is not None:
                vmac.outputs[0].default_value = mt
                vmac.outputs[0].keyframe_insert("default_value", frame=f)
        SA.set_fcurve_interp(nt, interp="LINEAR")
    xray_parts = hero_hp_anatomy.build_xray_internal_anatomy(col, mats, hero_parent, arm=arm)
    print(f"[Actor] Loaded Rigify male ({len(meshes)} meshes, purged {purged} WGTs, deleted {tie_verts} tie/btn verts, repaired {repaired_w} zero-w verts, X-ray {len(patched_mats)} mats).", flush=True)
    return {"actor_root": actor_root, "armature": arm, "meshes": meshes, "eyebrows": eyebrows_objs, "xray_mask": xray_mask, "xray_mats": patched_mats, **xray_parts}
