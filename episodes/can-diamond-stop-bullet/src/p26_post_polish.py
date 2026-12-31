"""p26_post_polish.py — S3-26 Lighting/Pupil/Brow Calibration, Zero-Smear Hard Cuts & Climax FX Polish (<= 270L)."""
from __future__ import annotations

import math, random
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import p26_climax_align as CA  # type: ignore[import-not-found]
import p26_diamond_optics as OPT  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_v7_headhole as V7HH  # type: ignore[import-not-found]


def _set_light_energy_safe(lo: Any, energy: float) -> None:
    if lo is None or lo.type != "LIGHT" or lo.data is None:
        return
    lo.data.energy = float(energy)
    ad = getattr(lo.data, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in V7HH._iter_fcs(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path == "energy":
                for kp in fc.keyframe_points:
                    kp.co.y = kp.handle_left.y = kp.handle_right.y = float(energy)
                fc.update()


def _link_light_strict(lo: Any, col_name: str, target_obj: Any) -> None:
    if lo is None or target_obj is None or not hasattr(lo, "light_linking"):
        return
    ll = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
    for o in list(ll.objects):
        if o != target_obj:
            ll.objects.unlink(o)
    if target_obj.name not in ll.objects:
        ll.objects.link(target_obj)
    lo.light_linking.receiver_collection = ll


def _smooth_brow_glabella_pinch(body: Any) -> int:
    """Eliminate W-shaped brow mesh pinch between eyebrows on FACS_BrowUp_Inner & cap shock brow peaks."""
    if body is None or not getattr(body, "data", None) or not getattr(body.data, "shape_keys", None):
        return 0
    sk = body.data.shape_keys
    basis = sk.key_blocks.get("Basis")
    fixed = 0
    if basis is not None:
        for kb_name, damp in (("FACS_BrowUp_Inner", 0.30), ("FACS_BrowUp_Outer", 0.55)):
            kb = sk.key_blocks.get(kb_name)
            if kb is None:
                continue
            for i, vb in enumerate(basis.data):
                ax, y, z = abs(float(vb.co.x)), float(vb.co.y), float(vb.co.z)
                if ax < 0.026 and y < -0.065 and 1.648 < z < 1.708:
                    wx = 1.0 - SA.smoothstep(0.004, 0.026, ax)
                    wz = SA.smoothstep(1.648, 1.662, z) * (1.0 - SA.smoothstep(1.690, 1.708, z))
                    w = wx * wz
                    if w > 1e-4:
                        kb.data[i].co = vb.co + (kb.data[i].co - vb.co) * (1.0 - (1.0 - damp) * w)
                        fixed += 1
    caps = {"FACS_BrowUp_Inner": 0.32, "FACS_BrowUp_Outer": 0.40, "FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36}
    ad = getattr(sk, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in V7HH._iter_fcs(ad.action, getattr(ad, "action_slot", None)):
            for nm, mx_v in caps.items():
                if f'key_blocks["{nm}"].value' == fc.data_path:
                    for kp in fc.keyframe_points:
                        if kp.co.y > mx_v:
                            kp.co.y = kp.handle_left.y = kp.handle_right.y = mx_v
                    fc.update()
    return fixed


def calibrate_p26_lighting_and_eyes(scene: Any, hero_res: dict[str, Any], C: Any) -> dict[str, Any]:
    """Warm sculpted Rembrandt face lighting, strict bullet Light Linking (excluding hero), jet-black pupils & smooth brows."""
    del scene
    # Never touch global Glock lights (L_W4_GlockKey/Rim, L_P26_GlockSpecStrip, L_P26_MuzzleFlash)!
    targets = {
        "L_P26_HeroFaceKey": (8.5, (-0.96, 0.16, 2.12), C.HERO_EYES_WORLD, 3300.0, 34.0),
        "L_W4_HeroBaseKey": (4.8, (-0.88, -0.02, 2.22), (0.0, 0.92, 1.56), 3400.0, 38.0),
        "L_W4_WideFill": (3.5, (1.35, -0.95, 2.38), (0.0, 0.55, 1.56), 6200.0, 48.0),
        "L_W4_KeySoftbox": (20.0, (-0.95, -0.55, 2.35), (0.0, 0.25, C.Z_VELVET_TOP), 3000.0, 32.0),
        "L_W4_CoolRim": (14.0, (1.15, 1.35, 2.25), (0.0, 0.35, 1.58), 6800.0, 36.0),
        "L_P26_SecurityRim": (16.0, (1.05, 1.72, 2.18), C.HERO_EYES_WORLD, 6800.0, 34.0),
        "L_W4_HeroHairRim": (16.0, (0.18, 1.63, 2.24), (0.0, 1.02, 1.72), 5600.0, 48.0),
        # Warm 2800K back gallery wash strictly behind hero so lit gallery wall shines cleanly through forehead hole!
        "L_W4_BackWallWash": (48.0, (0.0, 1.82, 2.08), (0.0, 2.40, 1.78), 2800.0, 96.0),
        "L_W4_HeroBackGlow": (34.0, (0.0, 1.86, 1.74), (0.0, 2.40, 1.66), 2800.0, 92.0),
    }
    tuned: dict[str, float] = {}
    for nm, (en, loc, tgt, kelv, spr) in targets.items():
        if (lo := bpy.data.objects.get(nm)) is None or lo.type != "LIGHT":
            continue
        _set_light_energy_safe(lo, en)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        for k, v in (("use_temperature", True), ("temperature", kelv), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(spr))):
            if hasattr(lo.data, k):
                setattr(lo.data, k, v)
        tuned[nm] = en

    # Strictly exclude hero from ALL bullet rim lights via Light Linking (zero rewind/climax face blowout!)
    b_main, b_head = bpy.data.objects.get("Hero_P26_Bullet"), bpy.data.objects.get("V6_Headshot_Bullet")
    for lo in bpy.data.objects:
        if lo.type != "LIGHT":
            continue
        if lo.name.startswith("L_P26_Bullet") or lo.name == "L_P26_MacroBulletRim":
            _link_light_strict(lo, "LL_P26_BulletOnly", b_main)
        elif lo.name == "L_V6_HeadBulletRim":
            _link_light_strict(lo, "LL_P26_HeadBulletOnly", b_head)

    # Jet-black pupils + rich espresso iris + tiny off-axis 10:30 pinpoint catchlight (NEVER bleaches pupils!)
    eyes = hero_res.get("eyes")
    if eyes is not None and eyes.data:
        eyes.visible_shadow = False
        for mat in {m for m in eyes.data.materials if m and m.use_nodes and m.node_tree}:
            for nd in mat.node_tree.nodes:
                if nd.type == "GROUP":
                    if nd.inputs.get("PupilColor") is not None:
                        nd.inputs["PupilColor"].default_value = (0.0, 0.0, 0.0, 1.0)
                    if nd.inputs.get("EyeWhiteColor") is not None:
                        nd.inputs["EyeWhiteColor"].default_value = (0.94, 0.91, 0.88, 1.0)
                    if nd.inputs.get("IrisColor") is not None:
                        c0 = nd.inputs["IrisColor"].default_value
                        nd.inputs["IrisColor"].default_value = (min(c0[0], 0.12), min(c0[1], 0.072), min(c0[2], 0.042), 1.0)
    if (cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None and cl.data:
        cl.data.shape, cl.data.size, cl.data.energy = "DISK", 0.024, 52.0
        cl.location = Vector((-0.22, 0.34, 1.92))
        cl.rotation_euler = (Vector(C.HERO_EYES_WORLD) - cl.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        tuned["V5_EyeCatchlight"] = 52.0
    tuned["brow_verts_smoothed"] = float(_smooth_brow_glabella_pinch(hero_res.get("body")))
    return tuned


def _make_feathered_fresnel_shock_mat(name: str) -> Any:
    """Ultra-thin radially feathered Fresnel refractive shockwave (alpha <= 0.11, ZERO hard-edged grey donut!)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tr, gl, lw, tc, sep, cmb, vlen, lp, mx1, mx2 = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy",
                       "ShaderNodeLayerWeight", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                       "ShaderNodeCombineXYZ", "ShaderNodeVectorMath", "ShaderNodeLightPath",
                       "ShaderNodeMixShader", "ShaderNodeMixShader")
    )
    vlen.operation = "LENGTH"
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.96, 0.98, 1.0, 1.0), 0.04
    lw.inputs["Blend"].default_value = 0.25
    mr_in, mr_out = n("ShaderNodeMapRange"), n("ShaderNodeMapRange")
    for mr, a0, a1, b0, b1 in ((mr_in, 0.0160, 0.0185, 0.0, 1.0), (mr_out, 0.0185, 0.0210, 1.0, 0.0)):
        mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = a0, a1
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = b0, b1
    m_rad, m_fr, m_al = n("ShaderNodeMath"), n("ShaderNodeMath"), n("ShaderNodeMath")
    for m in (m_rad, m_fr, m_al):
        m.operation, m.use_clamp = "MULTIPLY", True
    m_al.inputs[1].default_value = 0.11
    for a, b in (
        (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], cmb.inputs["X"]), (sep.outputs["Y"], cmb.inputs["Y"]),
        (cmb.outputs["Vector"], vlen.inputs[0]), (vlen.outputs["Value"], mr_in.inputs["Value"]), (vlen.outputs["Value"], mr_out.inputs["Value"]),
        (mr_in.outputs["Result"], m_rad.inputs[0]), (mr_out.outputs["Result"], m_rad.inputs[1]),
        (m_rad.outputs["Value"], m_fr.inputs[0]), (lw.outputs["Fresnel"], m_fr.inputs[1]),
        (m_fr.outputs["Value"], m_al.inputs[0]), (m_al.outputs["Value"], mx1.inputs["Fac"]),
        (tr.outputs["BSDF"], mx1.inputs[1]), (gl.outputs["BSDF"], mx1.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]),
        (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def polish_p26_climax_camera_and_fx(
    scene: Any, col_fx: Any, cam: Any, hero_res: dict[str, Any], C: Any, m_dia: Any, ll_diamond: Any,
) -> dict[str, Any]:
    """Lock zero-smear CONSTANT cuts on ALL 12 beats, align climax hole/bullet/whiplash, thin Fresnel shock & fine micro-sparks."""
    f_shot, f_imp, tf = int(C.EV["headshot_fire"]), int(C.EV["headshot_impact"]), int(C.TOTAL_FRAMES)

    # 1. Lock f=1185..1260 Climax Camera + RESTORE CONSTANT ON ALL 12 HARD_CUT_PRE_FRAMES (kills ALL 9 cut smears!)
    if cam is not None and cam.data is not None:
        f_pre = max(1, f_shot - 1)
        scene.frame_set(f_pre); bpy.context.view_layer.update()
        use_q = (cam.rotation_mode == "QUATERNION")
        cam.keyframe_insert("location", frame=f_pre)
        cam.keyframe_insert("rotation_quaternion" if use_q else "rotation_euler", frame=f_pre)
        for dp in ("lens", "dof.focus_distance", "dof.aperture_fstop"):
            cam.data.keyframe_insert(dp, frame=f_pre)
        V7HH.clear_fcurves_from(cam, f_shot, ("location", "rotation_euler", "rotation_quaternion"))
        V7HH.clear_fcurves_from(cam.data, f_shot, ("lens", "dof.focus_distance", "dof.aperture_fstop"))
        prev_q, prev_e = None, None
        kfs = sorted(set(range(f_shot, min(tf, f_imp + 14) + 1)) | set(range(f_imp + 16, tf + 1, 6)) | {tf})
        for fr in kfs:
            loc0, tgt0, lens0, fstop0, foc0, _roll = C.camera_pose_at(float(fr))
            base_loc, base_tgt = Vector(loc0), Vector(tgt0)
            fwd = (base_tgt - base_loc).normalized()
            q = fwd.to_track_quat("-Z", "Y")
            if f_imp <= fr <= f_imp + 12:
                dt = float(fr - f_imp); u = dt / 12.0; env = math.exp(-3.1 * u) * (1.0 - u)
                sx, sy, sz = 0.0085 * env * math.sin(dt * 1.95 + 0.4), 0.0070 * env * math.sin(dt * 2.55 + 1.3), -0.006 * env * math.sin(dt * 1.45)
                sr = 0.009 * env * math.sin(dt * 2.2)
                base_loc = base_loc + (q @ Vector((1, 0, 0))) * sx + (q @ Vector((0, 1, 0))) * sy + fwd * sz
                q = (Matrix.Rotation(sr, 3, fwd).to_quaternion() @ q).normalized()
            if prev_q is not None and q.dot(prev_q) < 0.0:
                q = -q
            prev_q = q.copy(); cam.location = base_loc; cam.keyframe_insert("location", frame=fr)
            if use_q:
                cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
            else:
                eu = q.to_euler(cam.rotation_mode, prev_e) if prev_e is not None else q.to_euler(cam.rotation_mode)
                prev_e = eu.copy(); cam.rotation_euler = eu; cam.keyframe_insert("rotation_euler", frame=fr)
            cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = float(lens0), float(fstop0), float(foc0)
            for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"):
                cam.data.keyframe_insert(dp, frame=fr)
        all_cuts = {int(x) for x in C.HARD_CUT_PRE_FRAMES} | {f_pre}
        SA.set_fcurve_interp(cam, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(cam.data, "BEZIER", handle_type="AUTO_CLAMPED")
        V7HH.set_const_fcurves(cam, ("location", "rotation_euler", "rotation_quaternion"), all_cuts)
        V7HH.set_const_fcurves(cam.data, ("lens", "dof.aperture_fstop", "dof.focus_distance"), all_cuts)

    # 2. Crisp whiplash recoil, aligned see-through forehead hole, 4mm-offset 50% wispy smoke & horizontal climax bullet!
    re_info = CA.realign_climax_whiplash_hole_and_bullet(scene, col_fx, cam, hero_res, C)

    # 3. Replace hard-edged grey donut shock ring with ultra-thin feathered Fresnel shockwave (alpha <= 0.11)!
    m_shock = _make_feathered_fresnel_shock_mat("Mat_P26_ThinFresnelShock")
    shock_fixed = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith("V6_HeadShock_") and ob.type == "MESH":
            if len(ob.data.materials):
                ob.data.materials[0] = m_shock
            else:
                ob.data.materials.append(m_shock)
            ob.visible_shadow = ob.visible_diffuse = False
            V7HH.clear_fcurves_from(ob, 1, ("scale", "hide_render", "hide_viewport"))
            is_ex = "Exit" in ob.name; idx_r = 1 if ob.name.endswith("_1") else 0
            f_on = min(tf, f_imp + (2 if is_ex else 0) + idx_r * 2)
            f_off = min(tf + 1, f_on + 7)
            V7HH.key_vis_const(ob, f_on, f_off)
            for fr_r, sc in ((f_on, 0.45), (min(tf, f_on + 3), 1.45), (min(tf, f_off - 1), 2.15)):
                ob.scale = Vector((sc, sc, 1.0)); ob.keyframe_insert("scale", frame=fr_r)
            shock_fixed += 1

    # 4. Shrink spark needles into fine ballistic micro-sparks & add 14 refractive diamond micro-chips!
    if (m_sp := bpy.data.materials.get("Mat_V7_HeadImpactSpark")) is not None and m_sp.use_nodes:
        for nd in m_sp.node_tree.nodes:
            if nd.type == "EMISSION":
                nd.inputs["Color"].default_value, nd.inputs["Strength"].default_value = (1.0, 0.68, 0.22, 1.0), 9.5
    sparks_fixed = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith("V7_HeadSpark_") and ob.type == "MESH" and ob.data:
            for v in ob.data.vertices:
                v.co.x *= 0.36; v.co.y *= 0.36; v.co.z *= 0.45
            ob.data.update(); sparks_fixed += 1
    p_en = Vector(re_info.get("p_en_shot", C.HERO_FOREHEAD_WORLD))
    t_dir = Vector(C.ACT1_MUZZLE_DIR).normalized()
    rng, chips = random.Random(261189), []
    for i in range(14):
        sz = rng.uniform(0.0012, 0.0032)
        ch = OPT._bm_finish(col_fx, f"VFX_P26_HeadDiamondChip_{i:02d}", OPT._make_octahedral_shard_bm(sz, rng), [m_dia], smooth=False, loc=p_en)
        ch.visible_shadow = False
        if ll_diamond is not None and ch.name not in ll_diamond.objects:
            ll_diamond.objects.link(ch)
        ang = rng.uniform(0.0, math.tau)
        vel = (-t_dir * rng.uniform(0.35, 1.15) + Vector((math.cos(ang), 0.15, math.sin(ang))) * rng.uniform(0.45, 1.45)) * rng.uniform(0.65, 1.65)
        f0, f1 = f_imp, min(tf, f_imp + rng.randint(14, 28))
        for fr in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            dt = (fr - f0) / 60.0
            ch.location = p_en + vel * dt + Vector((0.0, 0.0, -4.9 * dt * dt))
            ch.rotation_euler = Euler((dt * 18.0 + i, dt * 14.0, dt * 20.0), "XYZ")
            ch.keyframe_insert("location", frame=fr); ch.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(ch, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ch, [(f0, f1)], total_frames=C.STACK_DROP_FRAME)
        chips.append(ch)
    return {"shock_fixed": shock_fixed, "sparks_fixed": sparks_fixed, "head_diamond_chips": len(chips), **re_info}
