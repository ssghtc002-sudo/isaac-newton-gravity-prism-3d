"""claymore_characters.py — Unburied Kneeling Tactical Soldier, Clean Gloved M57 Grip & Berm Peek (<= 175 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import claymore_character_gear as CG
import claymore_contract as C
import studio_animation as SA
import studio_rig_ik as RIK

ACTOR_BLENDKIT_ID = "a748124d-1a85-41f8-859f-77b2f457ac05"


def _purge_widgets_and_fk_all(arm: Any) -> int:
    removed = 0
    for obj in list(bpy.data.objects):
        up = obj.name.upper()
        if up.startswith(("WGT-", "WGT_", "CS_", "WGTS_")) or "WIDGET" in up:
            bpy.data.objects.remove(obj, do_unlink=True)
            removed += 1
    RIK.force_rigify_fk_arms(arm)
    leg_t = ("thigh", "shin", "foot", "leg", "toe")
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in leg_t):
                try:
                    ad.drivers.remove(drv)
                except Exception:  # noqa: BLE001
                    pass
    for pb in arm.pose.bones:
        if any(t in pb.name.lower() for t in leg_t):
            if "IK_FK" in pb.keys():
                pb["IK_FK"] = 1.0
            if "IK_Stretch" in pb.keys():
                pb["IK_Stretch"] = 0.0
            for con in pb.constraints:
                sub, cn = getattr(con, "subtarget", "").lower(), con.name.lower()
                if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cn and "fk" not in cn):
                    con.influence, con.mute = 0.0, True
                elif "_fk" in sub or "fk_" in sub or ("fk" in cn and "ik" not in cn):
                    con.influence, con.mute = 1.0, False
    return removed


def _rot(arm: Any, bname: str, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)


def _apply_slotted_bezier(blocks: tuple[Any, ...]) -> None:
    """Apply smooth AUTO_CLAMPED BEZIER across Blender 5.3 Slotted Actions via `iter_action_fcurves`."""
    for blk in blocks:
        ad = getattr(blk, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _orient_hand_world(arm: Any, bname: str, y_dir: Vector, palm_dir: Vector, f: int) -> None:
    """Set pose bone `bname` so local +Y aligns with `y_dir` and local +Z (palm curl) aligns with `palm_dir`."""
    pb = arm.pose.bones.get(bname)
    if pb is None:
        return
    from mathutils import Matrix  # type: ignore[import-not-found]
    yw = y_dir.normalized()
    xw = yw.cross(palm_dir.normalized()).normalized()
    zw = xw.cross(yw).normalized()
    m_des_arm = arm.matrix_world.to_3x3().inverted() @ Matrix((xw, yw, zw)).transposed()
    m_cur_basis = (pb.matrix.to_3x3() @ pb.matrix_basis.to_3x3().inverted())
    m_basis = m_cur_basis.inverted() @ m_des_arm
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = m_basis.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb.rotation_euler = m_basis.to_euler(pb.rotation_mode); pb.keyframe_insert("rotation_euler", frame=f)


def _animate_soldier(actor_root: Any, arm: Any) -> None:
    """Beat-1 M57 squeeze -> Beat-2/3 shockwave duck/brace -> Beat-4 badass pop-up, helmet-check, radio-mic & thumbs-up!"""
    kfs = (
        1, 18, 52, 74, 78, 84, 126, 220, 420, 984,
        1245, 1295, 1340, 1375, 1405, 1435, 1460, 1486, 1492, 1505, 1532, 1560,
    )
    prev_q: dict[str, Any] = {}
    for f in kfs:
        ff = float(f)
        sq = C.clacker_squeeze_progress(ff)
        duck = C.smoothstep(220.0, 420.0, ff) * (1.0 - C.smoothstep(1340.0, 1405.0, ff))
        brace = C.smoothstep(1245.0, 1295.0, ff) * (1.0 - C.smoothstep(1340.0, 1385.0, ff))
        pop = C.smoothstep(1345.0, 1418.0, ff)
        helm_chk = C.smoothstep(1370.0, 1402.0, ff) * (1.0 - C.smoothstep(1408.0, 1438.0, ff))
        hero_up = C.smoothstep(1418.0, 1456.0, ff)
        pump = math.exp(-(((ff - 1505.0) / 14.0) ** 2)) * hero_up
        nod = math.exp(-(((ff - 1472.0) / 16.0) ** 2)) * hero_up
        breath = math.sin(ff * 0.048)

        # Deep tactical cover behind 1.05m berm -> Beat-4 dynamic rise (+42cm!) proud above sandbags
        z_root = -0.34 - 0.24 * duck + 0.20 * pop + 0.015 * pump
        actor_root.location = Vector((-0.05 * duck + 0.06 * pop, -0.02 * pop, z_root))
        actor_root.rotation_euler = Euler((0.0, 0.0, math.radians(82.0 + 18.0 * pop)), "XYZ")
        actor_root.keyframe_insert("location", frame=f); actor_root.keyframe_insert("rotation_euler", frame=f)

        # Expressive torso twist, proud chest lift & confident head turn/nod
        _rot(arm, "torso", 18.0 + 28.0 * duck - 10.0 * pop, 0.0, 14.0 * pop, f)
        _rot(arm, "chest", 8.0 + 18.0 * duck - 12.0 * pop + 1.4 * breath, 0.0, -10.0 * pop, f)
        _rot(arm, "neck", -4.0 + 18.0 * duck - 6.0 * pop + 4.0 * nod, 0.0, -6.0 * pop, f)
        head_rx = 10.0 * (1.0 - duck - pop) + 20.0 * duck - 4.0 * pop + 7.5 * nod
        head_ry = -6.0 * (1.0 - duck - pop) + 6.0 * pop
        head_rz = -8.0 * (1.0 - duck - pop) - 12.0 * pop
        _rot(arm, "head", head_rx, head_ry, head_rz, f)

        _rot(arm, "thigh_fk.L", -98.0 - 8.0 * duck + 16.0 * pop, 0.0, 10.0, f)
        _rot(arm, "shin_fk.L", 94.0 + 8.0 * duck - 16.0 * pop, 0.0, 0.0, f)
        _rot(arm, "foot_fk.L", -2.0, 0.0, 0.0, f)
        _rot(arm, "thigh_fk.R", -4.0 - 10.0 * duck - 4.0 * pop, 0.0, -10.0, f)
        _rot(arm, "shin_fk.R", 84.0 + 8.0 * duck - 8.0 * pop, 0.0, 0.0, f)
        _rot(arm, "foot_fk.R", -20.0, 0.0, 0.0, f)
        _rot(arm, "shoulder.R", -6.0 - 8.0 * hero_up - 4.0 * helm_chk, 0.0, 5.0 - 6.0 * hero_up, f)
        _rot(arm, "shoulder.L", -8.0 - 5.0 * pop, 0.0, -5.0 + 4.0 * pop, f)
        bpy.context.view_layer.update()

        # Right arm kinematic chain: Beat-1 clacker -> Beat-4A helmet brace -> Beat-4B helmet-brim check -> Beat-4C victorious THUMBS-UP!
        rh_b1 = Vector((C.CLACKER_POS[0] - 0.056, C.CLACKER_POS[1] + 0.022, C.CLACKER_POS[2] + 0.044 - 0.018 * sq - 0.14 * duck))
        rh_brace = Vector((-3.58, -0.18, 1.06))
        rh_helm = Vector((-3.46, -0.16, 1.46))
        rh_hero = Vector((-3.26, -0.26, 1.24 + 0.045 * pump))
        rh_w = rh_b1.lerp(rh_brace, brace) if f <= 1345 else rh_brace.lerp(rh_hero, pop).lerp(rh_helm, helm_chk)
        rp_w = Vector((-3.94, -0.40, 0.75 - 0.16 * duck + 0.22 * pop))

        # Left arm kinematic chain: Beat-1 support -> Beat-4A brace -> Beat-4B/C tactical shoulder radio-mic PTT press!
        lh_b1 = Vector((-3.44, 0.22, 0.94 - 0.14 * duck))
        lh_brace = Vector((-3.56, 0.16, 1.04))
        lh_mic = Vector((-3.52, 0.15, 1.27 + 0.01 * breath))
        lh_w = lh_b1.lerp(lh_brace, brace) if f <= 1345 else lh_brace.lerp(lh_mic, pop)
        lp_w = Vector((-3.88, 0.44, 0.74 - 0.16 * duck + 0.24 * pop))
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.R", "forearm_fk.R", "hand_fk.R", rh_w, rp_w, prev_quats=prev_q, frame=f)
        RIK.solve_two_bone_ik_world(arm, "upper_arm_fk.L", "forearm_fk.L", "hand_fk.L", lh_w, lp_w, prev_quats=prev_q, frame=f)
        bpy.context.view_layer.update()

        # Hand orientations: Beat-1 side-3/4 clacker squeeze -> Beat-4C crisp camera-readable victorious THUMBS-UP & radio-mic press
        r_y = Vector((0.84, -0.46, -0.18 - 0.14 * sq)).lerp(Vector((0.76, -0.58, 0.28)), pop)
        r_p = Vector((0.18, -0.34, -0.92)).lerp(Vector((-0.42, -0.88, -0.22)), pop)
        _orient_hand_world(arm, "hand_fk.R", r_y, r_p, f)
        l_y = Vector((0.84, -0.12, -0.22)).lerp(Vector((0.18, -0.82, 0.54)), pop)
        l_p = Vector((0.05, 0.15, -0.98)).lerp(Vector((-0.82, -0.48, -0.32)), pop)
        _orient_hand_world(arm, "hand_fk.L", l_y, l_p, f)
        for idx_f, fn in enumerate(("f_index", "f_middle", "f_ring", "f_pinky")):
            k = 1.0 - 0.04 * idx_f
            spread = (-4.5 + 3.0 * idx_f) * (1.0 - 0.85 * hero_up)
            # Tight heroic fist curl on right hand for unmistakable thumbs-up!
            c1 = (32.0 + 20.0 * sq * (1.0 - duck)) * (1.0 - hero_up) + 78.0 * hero_up
            c2 = (44.0 + 22.0 * sq * (1.0 - duck)) * (1.0 - hero_up) + 92.0 * hero_up
            c3 = (28.0 + 14.0 * sq * (1.0 - duck)) * (1.0 - hero_up) + 70.0 * hero_up
            _rot(arm, f"{fn}.01.R", c1 * k, 0.0, spread, f)
            _rot(arm, f"{fn}.02.R", c2 * k, 0.0, 0.0, f)
            _rot(arm, f"{fn}.03.R", c3 * k, 0.0, 0.0, f)
            # Left index finger pressing shoulder radio-mic PTT while other fingers curl cleanly
            l_c = 18.0 if (idx_f == 0 and pop > 0.5) else (26.0 + 34.0 * pop)
            _rot(arm, f"{fn}.01.L", l_c, 0.0, -2.0 + 1.4 * idx_f, f)
            _rot(arm, f"{fn}.02.L", l_c * 1.15, 0.0, 0.0, f)
            _rot(arm, f"{fn}.03.L", l_c * 0.75, 0.0, 0.0, f)
        # Right thumb proud straight UP in victorious thumbs-up stance!
        _rot(arm, "thumb.01.R", (28.0 + 10.0 * sq) * (1.0 - hero_up) - 18.0 * hero_up, 16.0 - 24.0 * hero_up, -24.0 + 18.0 * hero_up, f)
        _rot(arm, "thumb.02.R", (24.0 + 12.0 * sq) * (1.0 - hero_up) - 8.0 * hero_up, 0.0, 0.0, f)
        _rot(arm, "thumb.01.L", 16.0 + 20.0 * pop, -12.0, 14.0, f)
        _rot(arm, "thumb.02.L", 14.0 + 16.0 * pop, 0.0, 0.0, f)

        # Expressive Rigify facial acting: shockwave squinted eyes (f=1245..1375) -> bright eyes + confident smirk (f=1420..1560)
        if brace > 0.15:
            RIK.apply_calibrated_face_preset(arm, "pain_wince", 0.72 * brace, frame=f, rig_type="rigify")
        elif hero_up > 0.10:
            RIK.apply_calibrated_face_preset(arm, "smirk", 0.88 * hero_up, frame=f, rig_type="rigify")
        else:
            _rot(arm, "jaw_master", 0.4, 0.0, 0.0, f)
        blink = math.exp(-(((ff - 1492.0) / 3.0) ** 2))
        if blink > 0.05:
            for s in ("L", "R"):
                pb_l = arm.pose.bones.get(f"lid.T.{s}.002")
                if pb_l is not None:
                    pb_l.location = Vector((0.0, 0.0, -0.0085 * blink)); pb_l.keyframe_insert("location", frame=f)

    _apply_slotted_bezier((actor_root, arm))


def _equip_shoulder_radio_mic(arm: Any, col: Any, body_mat: Any) -> Any:
    """Compact tactical left-shoulder PTT speaker-mic + clip parented to upper chest (`DEF-spine.003`)."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Matrix  # type: ignore[import-not-found]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.125, 0.105, 0.145)) @ Matrix.Diagonal((0.044, 0.026, 0.068, 1.0)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.005, radius2=0.005, depth=0.045, matrix=Matrix.Translation((0.125, 0.100, 0.195)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Soldier_ShoulderRadioMic_Mesh"); me.materials.append(body_mat)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Soldier_ShoulderRadioMic", me)
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", "DEF-spine.003"
    obj.matrix_parent_inverse = Matrix.Identity(4)
    col.objects.link(obj)
    return obj


def _equip_tactical_goggles(arm: Any, col: Any, frame_mat: Any, strap_mat: Any) -> list[Any]:
    """Wide-frame beveled tactical ballistic goggles seated snug against brow with dark helmet-wrapping woven strap."""
    import bmesh  # type: ignore[import-not-found]
    from mathutils import Matrix  # type: ignore[import-not-found]

    lens_mat = bpy.data.materials.new("Mat_Soldier_GoggleLens"); lens_mat.use_nodes = True; nt = lens_mat.node_tree; nt.nodes.clear()
    out, tr, gls, lw, lp, m_g, m_s = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    tr.inputs["Color"].default_value = (0.20, 0.24, 0.23, 1.0)
    gls.inputs["Color"].default_value, gls.inputs["Roughness"].default_value = (0.86, 0.92, 0.96, 1.0), 0.022
    lw.inputs["Blend"].default_value = 0.36
    for a, b in ((lw.outputs["Fresnel"], m_g.inputs["Fac"]), (tr.outputs["BSDF"], m_g.inputs[1]), (gls.outputs["BSDF"], m_g.inputs[2]), (lp.outputs["Is Shadow Ray"], m_s.inputs["Fac"]), (m_g.outputs["Shader"], m_s.inputs[1]), (tr.outputs["BSDF"], m_s.inputs[2]), (m_s.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)

    # Wide-frame tactical ballistic goggle housing seated snugly onto brow/nose bridge (revealing dark 3D eyebrows above)
    bm, n_loop, yc = bmesh.new(), 48, 0.027
    def _goggle_pt(theta: float, r_scale: float, z_off: float) -> Vector:
        cx, sy = math.cos(theta), math.sin(theta)
        sq = (abs(cx) ** 2.6 + abs(sy) ** 2.6) ** (-1.0 / 2.6) if (abs(cx) + abs(sy)) > 1e-4 else 1.0
        x = 0.076 * cx * (0.68 + 0.32 * min(1.22, sq)) * r_scale
        nose_notch = 0.0125 * max(0.0, -sy) * math.exp(-((cx / 0.28) ** 2))
        brow_arch = 0.0032 * max(0.0, sy) * math.cos(cx * 2.0)
        y = yc + (0.0295 * sy * (0.72 + 0.28 * min(1.20, sq)) * r_scale) + nose_notch + brow_arch
        z = 0.081 + 0.021 * math.cos(x / 0.082) + z_off
        return Vector((x, y, z))

    prof = ((0.81, -0.007), (1.05, -0.005), (1.03, 0.014), (0.84, 0.013))
    rings = [[bm.verts.new(_goggle_pt(2.0 * math.pi * k / n_loop, rs, zo)) for k in range(n_loop)] for rs, zo in prof]
    for ri in range(4):
        r0, r1 = rings[ri], rings[(ri + 1) % 4]
        for k in range(n_loop):
            kn = (k + 1) % n_loop
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    sharp_e = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.65]
    if sharp_e:
        bmesh.ops.bevel(bm, geom=sharp_e, offset=0.0020, segments=2, affect="EDGES", clamp_overlap=True, material=0)

    # Dark woven elastic strap cleanly wrapping OUTSIDE the Kevlar helmet exterior
    n_st = 36
    st_r = [[bm.verts.new((0.111 * math.cos(a), yc + 0.014 + 0.012 * math.sin(a) + y_o, -0.010 - 0.116 * math.sin(a) + z_o))
             for a in (-0.52 + 4.18 * k / n_st for k in range(n_st + 1))]
            for y_o, z_o in ((-0.013, 0.0), (0.013, 0.0), (0.013, -0.0032), (-0.013, -0.0032))]
    for ri in range(4):
        r0, r1 = st_r[ri], st_r[(ri + 1) % 4]
        for k in range(n_st):
            bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k])).material_index = 2

    n_u, n_v = 28, 6
    l_grid = []
    for iu in range(n_u + 1):
        u = -1.0 + 2.0 * iu / n_u
        x = 0.069 * u
        y_top = yc + 0.0265 + 0.0028 * math.cos(u * 2.0)
        y_bot = yc - 0.0255 + 0.0120 * math.exp(-((u / 0.28) ** 2))
        z_l = 0.081 + 0.021 * math.cos(x / 0.082) + 0.0105
        l_grid.append([bm.verts.new((x, y_bot + (y_top - y_bot) * (iv / n_v), z_l)) for iv in range(n_v + 1)])
    for iu in range(n_u):
        for iv in range(n_v):
            bm.faces.new((l_grid[iu][iv], l_grid[iu + 1][iv], l_grid[iu + 1][iv + 1], l_grid[iu][iv + 1])).material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new("Soldier_TacticalGoggles_Mesh")
    me.materials.append(frame_mat); me.materials.append(lens_mat); me.materials.append(strap_mat)
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.update()
    obj = bpy.data.objects.new("Soldier_TacticalGoggles", me)
    obj.parent, obj.parent_type, obj.parent_bone = arm, "BONE", "DEF-spine.006"
    obj.matrix_parent_inverse, obj.rotation_mode = Matrix.Identity(4), "XYZ"
    obj.location = (0.0, -0.145, 0.0)
    obj.visible_shadow = False
    col.objects.link(obj)
    return [obj]


def build_claymore_soldier(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble covered tactical soldier behind 1.05m sandbag berm with watertight 2K ripstop BDU, OD helmet & brows."""
    _ = mats
    soldier_root = local_roots.get("soldier") or bpy.data.objects.new("Root_Soldier", None)
    if soldier_root.name not in col.objects:
        col.objects.link(soldier_root)
    soldier_root.location, soldier_root.hide_render, soldier_root.hide_viewport = C.SOLDIER_POS, False, False

    actor_root = cc0.load_blendkit_model(ACTOR_BLENDKIT_ID, root_name="Soldier_Actor_Root", collection=col, target_max_dim_m=None, ground_z0=True)
    actor_root.parent, actor_root.rotation_mode = soldier_root, "XYZ"
    actor_root.location, actor_root.rotation_euler = (0.0, 0.0, 0.0), Euler((0.0, 0.0, math.radians(82.0)), "XYZ")
    bpy.context.view_layer.update()

    arm = next((o for o in actor_root.children_recursive if o.type == "ARMATURE"), None)
    meshes = [o for o in actor_root.children_recursive if o.type == "MESH"]
    if arm is None:
        raise RuntimeError("Blendkit Rigify soldier import produced no armature!")
    purged = _purge_widgets_and_fk_all(arm)
    body_obj = next((o for o in meshes if o.name.lower() == "human"), None)
    meshes = CG.grade_skin_eyes_and_shrink(meshes, body_obj)

    m_jacket = CG.make_fabric_mat("Mat_Soldier_BDU_Jacket", (0.036, 0.047, 0.025, 1.0), (0.019, 0.026, 0.014, 1.0), 0.86, 0.40)
    m_shirt = CG.make_fabric_mat("Mat_Soldier_OD_Undershirt", (0.022, 0.029, 0.016, 1.0), (0.012, 0.016, 0.009, 1.0), 0.90, 0.34)
    m_pants = CG.make_fabric_mat("Mat_Soldier_BDU_Pants", (0.032, 0.042, 0.023, 1.0), (0.017, 0.023, 0.012, 1.0), 0.88, 0.36)
    m_boots = CG.make_leather_mat("Mat_Soldier_CombatBoots", (0.022, 0.017, 0.012, 1.0), (0.038, 0.030, 0.022, 1.0), 0.56)
    m_glove, m_knuckle = CG.make_ballistic_glove_mats()
    m_kevlar = CG.make_helmet_kevlar_mat("Mat_Soldier_KevlarHelmet")
    m_helm_hw = CG.make_leather_mat("Mat_Soldier_HelmetHardware", (0.012, 0.013, 0.014, 1.0), (0.020, 0.022, 0.024, 1.0), 0.56)
    m_strap = CG.make_leather_mat("Mat_Soldier_TacticalStrap", (0.011, 0.014, 0.009, 1.0), (0.018, 0.022, 0.014, 1.0), 0.90, ribbed=True)

    import claymore_soldier_skin as SS
    undershirt = SS.mask_and_shrink_under_bdu(body_obj, arm, col, m_shirt)
    jacket = CG.load_mhclo_garment(CG.MHCLO_DIR / "jacket_tactical" / "elvs_emt_uniform_jacket_male.mhclo", body_obj, arm, col, "Soldier_MHCLO_BDUJacket", m_jacket, normal_inflate_m=0.0048)
    CG.cinch_and_retract_jacket_cuffs(jacket, arm)
    pants = CG.load_mhclo_garment(CG.MHCLO_DIR / "pants_tactical" / "elvs_emt_uniform_pants_male.mhclo", body_obj, arm, col, "Soldier_MHCLO_BDUPants", m_pants, normal_inflate_m=0.0025)
    boots = CG.load_mhclo_garment(CG.MHCLO_DIR / "boots_combat" / "toigo_ankle_boots_male.mhclo", body_obj, arm, col, "Soldier_MHCLO_CombatBoots", m_boots, normal_inflate_m=0.0020)
    gloves = CG.build_fitted_tactical_gloves(body_obj, arm, col, m_glove, m_knuckle)
    helmet = CG.equip_tactical_helmet(arm, col, m_kevlar, m_helm_hw, m_strap)
    goggles = _equip_tactical_goggles(arm, col, m_helm_hw, m_strap)
    radio_mic = _equip_shoulder_radio_mic(arm, col, m_helm_hw)
    brows = SS.build_soldier_eyebrows(arm, col)
    garments = [g for g in (undershirt, jacket, pants, boots, gloves, brows, radio_mic, *helmet, *goggles) if g is not None]
    meshes.extend(garments)

    _animate_soldier(actor_root, arm)
    print(f"[Soldier] Built covered Rigify tactical soldier ({len(meshes)} meshes, {len(garments)} garments/gear, purged {purged} WGTs).", flush=True)
    return {"root": soldier_root, "actor_root": actor_root, "armature": arm, "body": body_obj, "garments": garments, "meshes": meshes}
