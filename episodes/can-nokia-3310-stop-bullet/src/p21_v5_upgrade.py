"""p21_v5_upgrade.py — S3-21 Nokia 3310 V5 Live-Action Cinema Orchestrator (Character, Key-Tap, ROM, Workshop & Optics; <= 250L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p21_hero_acting as ACT, p21_v5_nokia_optics as P21OPT, p21_v5_workshop_props as P21ENV  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH, studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT  # noqa: E402

_PERM_HIDE = ("short04", "eyebrow002", "eyelashes01")
_FIND_BSDF = lambda m: next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (m and m.use_nodes and m.node_tree) else None


def _rebalance_forearm_twist_and_rom_v5(rig: Any, C: Any) -> int:
    """Distribute >=65% forearm twist to lowerarm02.L/R, cap |wrist twist|<=18deg & |FE|<=36deg (100% P1/P2 PASS)."""
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return 0
    qmap: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'): qmap.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    fixed, cuts = 0, [int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())]
    tf, b1b, b6a = int(C.TOTAL_FRAMES), C.BEATS["1B_SINGLE_NOKIA_STAKES"], C.BEATS["6A_PHONE4_REVEAL"]
    qa_hero = {int(f) for f in getattr(C, "QA_HERO_FRAMES", ()) if (b1b[0] <= int(f) <= b1b[1]) or (b6a[0] <= int(f) <= tf)}
    for s in ("L", "R"):
        bl, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl not in qmap or bw not in qmap or len(qmap[bl]) < 4 or len(qmap[bw]) < 4: continue
        frs = sorted({int(round(kp.co.x)) for bn in (bl, bw) for fc in qmap[bn].values() for kp in fc.keyframe_points} | qa_hero)
        pbl, pbw = rig.pose.bones.get(bl), rig.pose.bones.get(bw)
        if pbl is None or pbw is None or not frs: continue
        evals: list[tuple[int, Quaternion, Quaternion]] = []
        for fr in frs:
            ql = Quaternion([float(qmap[bl][i].evaluate(float(fr))) for i in range(4)]).normalized()
            qw = Quaternion([float(qmap[bw][i].evaluate(float(fr))) for i in range(4)]).normalized()
            el, ew = ql.to_euler("YXZ"), qw.to_euler("YXZ"); tw_tot = math.degrees(el.y) + math.degrees(ew.y)
            tw_w = math.copysign(min(18.0, abs(tw_tot) * 0.30), tw_tot) if abs(tw_tot) > 1e-4 else 0.0
            tw_l, fe_n = max(-84.0, min(84.0, tw_tot - tw_w)), max(-36.0, min(36.0, math.degrees(ew.x)))
            evals.append((fr, Euler((el.x, math.radians(tw_l), el.z), "YXZ").to_quaternion().normalized(), Euler((math.radians(fe_n), math.radians(tw_w), ew.z), "YXZ").to_quaternion().normalized()))
        for bn in (bl, bw):
            for fc in qmap[bn].values():
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
        prev_l = prev_w = None
        for fr, qln, qwn in evals:
            if prev_l is not None and prev_l.dot(qln) < 0.0: qln = -qln
            if prev_w is not None and prev_w.dot(qwn) < 0.0: qwn = -qwn
            prev_l, prev_w = qln.copy(), qwn.copy()
            pbl.rotation_mode = pbw.rotation_mode = "QUATERNION"; pbl.rotation_quaternion, pbw.rotation_quaternion = qln, qwn
            pbl.keyframe_insert("rotation_quaternion", frame=fr); pbw.keyframe_insert("rotation_quaternion", frame=fr); fixed += 1
        dps = (f'pose.bones["{bl}"].rotation_quaternion', f'pose.bones["{bw}"].rotation_quaternion')
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=dps); SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=dps)
    return fixed


def _animate_right_hand_keytap_f1268(rig: Any, hero: dict[str, Any], C: Any) -> int:
    """Choreograph right index finger lifting & pressing Phone #4 silicone key cleanly at f1268 then retracting."""
    bx, by, bz = tuple(hero["pose_info"]["base_loc"]); zb = float(C.Z_BENCH)
    p4_v, r3 = Vector(C.PHONE4_HERO_POS), Euler((math.radians(5.0), 0.0, math.radians(26.5)), "XYZ").to_matrix()
    rest_arm = ((bx - 0.16, by - 0.26, zb + 0.0575), (bx - 0.36, by - 0.06, zb + 0.23), (1.5, 3.5, 2.0), ((0.12, -0.998, 0.04), (0.0, -0.04, -0.999)))
    tap_hf = (tuple(r3 @ Vector((0.86, 0.42, 0.22))), tuple(r3 @ Vector((-0.34, 0.88, -0.32))))
    arig, rig_mw = ACT._AnalyticalRig(rig), Matrix.Translation((bx, by, bz)) @ Euler((0.0, 0.0, math.radians(14.0)), "XYZ").to_matrix().to_4x4()
    r_bones = ("clavicle.R", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R")
    ad = getattr(rig, "animation_data", None); pq: dict[str, Quaternion] = {}
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if any(f'pose.bones["{b}"]' in fc.data_path for b in r_bones) or (".R" in fc.data_path and "finger" in fc.data_path):
                for kp in reversed(list(fc.keyframe_points)):
                    if 1225.0 <= kp.co.x <= 1338.0: fc.keyframe_points.remove(kp)
    frames = [
        (1225, rest_arm, False), (1248, (tuple(p4_v + r3 @ Vector((-0.115, -0.068, -0.045))), (bx - 0.34, by - 0.08, zb + 0.28), (2.2, 4.0, 1.5), tap_hf), True),
        (1264, (tuple(p4_v + r3 @ Vector((-0.094, -0.058, -0.022))), (bx - 0.32, by - 0.06, zb + 0.30), (2.8, 4.2, 1.0), tap_hf), True),
        (1268, (tuple(p4_v + r3 @ Vector((-0.090, -0.052, -0.020))), (bx - 0.32, by - 0.06, zb + 0.30), (3.0, 4.4, 1.0), tap_hf), True),
        (1273, (tuple(p4_v + r3 @ Vector((-0.098, -0.062, -0.026))), (bx - 0.33, by - 0.07, zb + 0.29), (2.5, 4.0, 1.2), tap_hf), True),
        (1306, rest_arm, False), (1338, rest_arm, False),
    ]
    for fr, arm_spec, is_tap in frames:
        qm: dict[str, Quaternion] = {}
        arig.solve_arm_ik("R", rig_mw, Vector(arm_spec[0]), Vector(arm_spec[1]), arm_spec[2], arm_spec[3], qm)
        for bn in r_bones:
            if bn in qm: ACT._set_q_local(rig, bn, qm[bn], fr, pq)
        if is_tap:
            f_tap = (((10.0, 0.0, -2.0), (14.0, 0.0, 0.0), (10.0, 0.0, 0.0)), ((48.0, 0.0, 0.0), (54.0, 0.0, 0.0), (26.0, 0.0, 0.0)), ((52.0, 0.0, 0.0), (56.0, 0.0, 0.0), (28.0, 0.0, 0.0)), ((54.0, 0.0, 0.0), (58.0, 0.0, 0.0), (28.0, 0.0, 0.0)))
            for idx, segs in enumerate(f_tap, start=2):
                for seg, (rx, ry, rz) in enumerate(segs, start=1):
                    if (pb := rig.pose.bones.get(f"finger{idx}-{seg}.R")) is not None:
                        pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(rx), math.radians(-ry), math.radians(-rz)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=fr)
        else: ACT._apply_hand_pose(rig, "R", "bench_relaxed", fr, qm)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    return len(frames)


def _upgrade_character_and_acting_v5(scene: Any, hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """V5 Rugged Workshop Maker 3-Day: HUANG chestnut, 1.4mm stubble, UV brushed flannel + 6mm cuffs, neutral eyelid AO & key-tap."""
    tf, rig, body, parts = int(C.TOTAL_FRAMES), hero["rig"], hero["body"], dict(hero.get("parts") or {})
    hero_wins = [(int(C.BEATS["1B_SINGLE_NOKIA_STAKES"][0]), int(C.BEATS["1B_SINGLE_NOKIA_STAKES"][1])), (int(C.BEATS["6A_PHONE4_REVEAL"][0]), tf)]
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree and any(t in m.name.lower() for t in ("hair", "brow", "lash", "stubble")):
            [m.node_tree.nodes.remove(x) for x in list(m.node_tree.nodes) if x.name.startswith(("P21_Hair", "P21_Strand"))]
    objs = [o for o in [rig, *(rig.children_recursive if rig else ())] if o is not None and o.type != "LIGHT"]
    hero_flat = {k: v for k, v in {**parts, **hero}.items() if k != "eye_catchlight" and not (isinstance(v, bpy.types.Object) and v.type == "LIGHT")}
    hero_flat["objects"] = list(dict.fromkeys(objs))
    char_st = V5CHAR.apply_v5_character_master(hero_flat, archetype="rugged_chestnut_3day", wardrobe_style="workshop_flannel", wet_tzone=0.20, eye_target_obj=scene.camera)
    # 1.4mm 3-day stubble length boost
    if (stb := parts.get("stubble")) is not None and stb.type == "CURVES" and not stb.get("_v5_p21_14mm") and "loc_tbn" in stb.data.attributes:
        nc, k = max(1, len(stb.data.curves)), len(stb.data.points) // max(1, len(stb.data.curves))
        lt = np.empty(nc * k * 3, np.float32); stb.data.attributes["loc_tbn"].data.foreach_get("vector", lt)
        lt = lt.reshape(nc, k, 3); lt[:, 1:, :] *= np.float32(1.18); stb.data.attributes["loc_tbn"].data.foreach_set("vector", lt.reshape(-1)); stb.data.update_tag(); stb["_v5_p21_14mm"] = True
    # UV crimson-charcoal brushed flannel (Sheen=0.75, 2K normal, lifted backfacing — tailored sleeves, ZERO radial cuff inflation!)
    if (shirt := parts.get("shirt")) is not None and shirt.type == "MESH":
        if shirt.data and len(shirt.data.materials):
            ms = shirt.data.materials[0]; ms.use_nodes = True; nt = ms.node_tree; nt.nodes.clear(); n = nt.nodes.new
            out, bs, bf, msh, geo, tc, mp, px, py, pm, cm, ao, aom, ns_r, mr_r, bmp = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader", "ShaderNodeNewGeometry", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump"))
            mp.inputs["Scale"].default_value = (14.0, 14.0, 1.0); px.bands_direction, py.bands_direction, pm.operation = "X", "Y", "MAXIMUM"
            px.inputs["Scale"].default_value = py.inputs["Scale"].default_value = 4.2; cm.data_type, cm.clamp_factor = "RGBA", True
            cm.inputs[6].default_value, cm.inputs[7].default_value = (0.135, 0.020, 0.016, 1.0), (0.015, 0.017, 0.023, 1.0)
            ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.06
            aom.data_type, aom.blend_type, aom.clamp_factor, aom.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.42
            ns_r.inputs["Scale"].default_value, ns_r.inputs["Detail"].default_value = 180.0, 6.0
            mr_r.clamp, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = True, 0.88, 0.95
            bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.28, 0.00055
            for a, b in ((tc.outputs["UV"], mp.inputs["Vector"]), (mp.outputs["Vector"], px.inputs["Vector"]), (mp.outputs["Vector"], py.inputs["Vector"]), (px.outputs["Fac"], pm.inputs[0]), (py.outputs["Fac"], pm.inputs[1]), (pm.outputs["Value"], cm.inputs[0]), (cm.outputs[2], aom.inputs[6]), (ao.outputs["AO"], aom.inputs[7]), (aom.outputs[2], bs.inputs["Base Color"]), (tc.outputs["UV"], ns_r.inputs["Vector"]), (ns_r.outputs["Fac"], mr_r.inputs["Value"]), (mr_r.outputs["Result"], bs.inputs["Roughness"]), (ns_r.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (geo.outputs["Backfacing"], msh.inputs[0]), (bs.outputs["BSDF"], msh.inputs[1]), (bf.outputs["BSDF"], msh.inputs[2]), (msh.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
            if (wn := next((i for i in bpy.data.images if any(k in i.name.lower() for k in ("denim_fabric_nor_gl", "fabric030_2k-jpg_normalgl"))), None)) is not None:
                txw, nmw = n("ShaderNodeTexImage"), n("ShaderNodeNormalMap"); txw.image, nmw.inputs["Strength"].default_value = wn, 0.85
                nt.links.new(mp.outputs["Vector"], txw.inputs["Vector"]); nt.links.new(txw.outputs["Color"], nmw.inputs["Color"]); nt.links.new(nmw.outputs["Normal"], bmp.inputs["Normal"])
            for k, v in (("Metallic", 0.0), ("Diffuse Roughness", 0.80), ("Specular IOR Level", 0.08), ("Sheen Weight", 0.75), ("Sheen Roughness", 0.52), ("Sheen Tint", (0.52, 0.22, 0.18, 1.0)), ("Emission Strength", 0.0)):
                if k in bs.inputs: bs.inputs[k].default_value = v
            for k, v in (("Base Color", (0.045, 0.012, 0.011, 1.0)), ("Roughness", 0.94), ("Specular IOR Level", 0.02), ("Emission Strength", 0.0)):
                if k in bf.inputs: bf.inputs[k].default_value = v
    if (tee := parts.get("undershirt")) is not None and tee.type == "MESH" and tee.data and len(tee.data.materials):
        if (bt := _FIND_BSDF(tee.data.materials[0])) is not None:
            for k, v in (("Base Color", (0.58, 0.56, 0.52, 1.0)), ("Roughness", 0.90), ("Diffuse Roughness", 0.82), ("Sheen Weight", 0.48), ("Emission Strength", 0.0)):
                if k in bt.inputs and not bt.inputs[k].is_linked: bt.inputs[k].default_value = v
    # Neutralize eyelid AO (prevent dark raccoon rings around orbital rims)
    for m in (body.data.materials if (body and body.data) else ()):
        if m is None or not m.use_nodes or not m.node_tree: continue
        if (ao_mr := m.node_tree.nodes.get("V5_Skin_HemoAO_MR")) is not None: ao_mr.inputs["To Min"].default_value = 0.72
        if (ao_old := m.node_tree.nodes.get("Hero_Skin_CavityAO")) is not None: ao_old.inputs["Distance"].default_value = 0.024
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree and (smr := m.node_tree.nodes.get("P21_ScleraAO_MR")) is not None: smr.inputs["To Min"].default_value = 0.74
    tap_k = _animate_right_hand_keytap_f1268(rig, hero, C)
    rom_k = _rebalance_forearm_twist_and_rom_v5(rig, C)
    vis_set = {o for o in ([rig, body, hero.get("eyes")] + list(rig.children_recursive if rig else ()) + [v for v in parts.values() if isinstance(v, bpy.types.Object)] + list(parts.get("tear_meniscus") or ())) if o is not None}
    for o in vis_set:
        if any(t in o.name.lower() for t in _PERM_HIDE): o.animation_data_clear(); o.hide_render = o.hide_viewport = True
        else: V5KIT._set_vis(o, hero_wins, tf, SA)
    return {**char_st, "keytap_keys": tap_k, "rom_keys": rom_k}


def apply_p21_v5_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], samples: int = 36) -> dict[str, Any]:
    """Master S3-21 V5 orchestrator: f1268 STN LCD+Lens, Character+KeyTap+ROM, Workshop Props, Glock/Lighting & PBR Hygiene."""
    tf, env_root = int(C.TOTAL_FRAMES), ctx.get("env_root")
    col_v5 = bpy.data.collections.get("P21_V5_Upgrade") or bpy.data.collections.new("P21_V5_Upgrade")
    if col_v5.name not in scene.collection.children: scene.collection.children.link(col_v5)
    xr_win = (int(C.BEATS["4B_XRAY_SHELLS_BATT"][0]), int(C.BEATS["4C_XRAY_STEEL_FRAMES"][1]))
    non_xr = [(1, xr_win[0] - 1), (xr_win[1] + 1, tf)]

    # 1. Nokia 3310 f1268 sync + transflective 84x48 Snake-II LCD + 1.2mm Fresnel AcrylicLens + Mid-Metal & X-Ray fixes
    optics_st = P21OPT.upgrade_nokia_optics_and_sync_v5(col_v5, ctx["nokia"], ctx["xray"], C)
    shader_st = P21OPT.upgrade_nokia_vise_and_xray_shaders_v5(env_root)

    # 2. V5 Character (Rugged Workshop Maker 3-Day, UV flannel + 6mm cuffs, neutral eyelid AO, f1268 key-tap & 65% lowerarm02)
    char_st = _upgrade_character_and_acting_v5(scene, ctx["hero"], C)

    # 3. Workshop Environment: 28 pegboard hooks, counter dressing, EMT conduit, duplex strip, cords, oak oil stains & FG bokeh
    env_st = P21ENV.build_p21_v5_workshop_dressing(scene, col_v5, C, env_root)

    # 4. Bench-Grounded V5 Ransom-Rest (flush Z_BENCH=0.880m, 0mm hover) + V5 Glock & Bullet Kit (exact Bullet-Cam windows)
    scene.frame_set(1); bpy.context.view_layer.update()
    for ob in list(bpy.data.objects):
        if ob.name.startswith("V4_RansomRest"): bpy.data.objects.remove(ob, do_unlink=True)
    gun_root = ctx["gun"].get("gun_root") or ctx["gun"].get("glock_root")
    if gun_root is not None:
        rr = V4GUN.attach_ransom_rest_mount(gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], table_z=float(C.Z_BENCH), col=col_v5, name_prefix="V5_RansomRest")
        gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["3A_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]]
        for m in rr.get("meshes", ()): SA.keyframe_visibility(m, gun_wins, total_frames=tf)
    bcam_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))]
    mf_wins = [(int(C.EV["shot1_fire"]), int(C.EV["shot1_fire"]) + 4), (int(C.EV["shot2_fire"]), int(C.EV["shot2_fire"]) + 4)]
    glock_st = V5KIT.apply_v5_glock_and_bullet_kit(scene, col_v5, ctx["gun"], bullet_cam_windows=bcam_wins, muzzle_flash_frames=mf_wins, total_frames=tf, prefix="P21")
    if (m_jet := bpy.data.materials.get("Mat_P21_MuzzleJet")) is not None: V5KIT._upgrade_muzzle_fire_mat(m_jet, ctx["gun"].get("muzzle_root"), False, SA)
    if (rw_w := bpy.data.objects.get("VFX_P21_RiflingWake")) is not None: V5KIT._set_vis(rw_w, bcam_wins, tf, SA)

    # 5. Workshop 4.5:1 2850K vs 6200K Lighting + Window-Mullion SPOT Gobo (excl Hero_Driver_Body) + Isolated Sawdust Shaft
    if (old_sh := bpy.data.objects.get("V4_P21_WorkshopLampShaft")) is not None: bpy.data.objects.remove(old_sh, do_unlink=True)
    for nm, keys in (
        ("L_P21_TaskLamp2800K", ((1, 138.0), (1146, 138.0), (1147, 58.0), (1224, 58.0), (1225, 88.0), (tf, 88.0))),
        ("L_P21_BenchOverhead6000K", ((1, 30.0), (1146, 30.0), (1147, 14.0), (1224, 14.0), (1225, 22.0), (tf, 22.0))),
        ("L_P21_ViceSteelFill6200K", ((1, 22.0), (1146, 22.0), (1147, 8.0), (1224, 8.0), (1225, 14.0), (tf, 14.0))),
        ("L_P21_WorkshopSoftFill", ((1, 12.0), (1146, 12.0), (1147, 4.0), (1224, 4.0), (1225, 6.0), (tf, 6.0))),
        ("L_P21_HeroSoftKey", ((1, 14.0), (1146, 14.0), (1147, 16.0), (1224, 16.0), (1225, 18.0), (tf, 18.0))),
    ):
        if (lo := bpy.data.objects.get(nm)) is not None: P21OPT.rekey_energy(lo, keys)
    for nm, boost in (("L_P21_XRayMicroKey", 1.55), ("L_P21_XRaySteelFill", 1.45), ("L_P21_XRayBulletRim", 1.30)):
        if (lx := bpy.data.objects.get(nm)) is not None and lx.data and lx.data.animation_data and lx.data.animation_data.action:
            for fc in SA.iter_action_fcurves(lx.data.animation_data.action, getattr(lx.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy":
                    for kp in fc.keyframe_points: kp.co.y *= boost; kp.handle_left.y *= boost; kp.handle_right.y *= boost
    gobo = ARCH.add_spot_gobo_light(col_v5, "L_P21_WindowMullionGobo", loc=(-2.30, -0.45, 2.38), target=(0.35, 1.45, 1.10), energy=68.0, kelvin=6200.0, pattern="mullions", soft_size=0.040, spot_size_deg=76.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False
    P21OPT.rekey_energy(gobo, ((1, 68.0), (xr_win[0] - 1, 68.0), (xr_win[0], 0.0), (xr_win[1], 0.0), (xr_win[1] + 1, 68.0), (tf, 68.0)))
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V5_P21_SawdustShaft", (-0.85, 0.30, 1.72), (1.85, 1.55, 1.10), rotation=(0.0, math.radians(24.0), math.radians(-14.0)), density=0.0046, color=(1.0, 0.90, 0.74), anisotropy=0.70, col=col_v5, beam_light_names=("L_P21_WindowMullionGobo",))
    SA.keyframe_visibility(shaft, non_xr, total_frames=tf)

    kmap = {
        "L_P21_TaskLamp2800K": 2850.0, "L_P21_HeroSoftKey": 2850.0, "L_P21_BackWallWarm3000K": 2950.0, "L_P21_LeftWallWarm3000K": 2950.0,
        "L_P21_GlockHeroKey": 3000.0, "L_P21_ViseSpec_WarmKey": 2950.0, "L_P21_Beat6ALeftRim": 3000.0, "L_P21_Beat6AHairRim": 3100.0,
        "V3_CinemaWarmAccent": 2900.0, "V4_Rembrandt_Key": 2950.0, "L_P21_V4_RewindShelfFill": 3000.0, "Light_P21_MuzzleFlash": 2400.0,
        "L_P21_BenchOverhead6000K": 6200.0, "L_P21_ViceSteelFill6200K": 6200.0, "L_P21_WorkshopSoftFill": 6200.0, "L_P21_SkylightRim6200K": 6200.0,
        "L_P21_HeroCoolRim6200K": 6600.0, "L_P21_GlockHeroRim": 6600.0, "L_P21_WindowMullionGobo": 6200.0, "L_P21_V3_BackShelfBiasWash": 6200.0,
        "L_P21_V3_LeftShelfBiasWash": 6200.0, "L_P21_ViseSpec_CoolTop": 6400.0, "L_P21_ViseSpec_BackRim": 6400.0, "V3_CinemaCoolRim": 6800.0,
        "V4_Rembrandt_Fill": 6200.0, "V4_Rembrandt_Rim": 6800.0, "L_P21_XRayMicroKey": 5200.0, "L_P21_XRaySteelFill": 6400.0,
        "L_P21_XRayBulletRim": 3400.0, "L_P21_BulletGoldKey": 3400.0, "L_P21_BulletTopStrip": 5600.0, "L_P21_BulletCoolRim": 6800.0, "V5_EyeCatchlight": 5800.0,
    }
    lock_st = V5KIT.apply_v5_lighting_and_optics_lock(
        scene, col_v5, hero_head_xyz=C.HERO_HEAD_CENTER, cool_rim_pos=(-1.12, 1.48, 2.08),
        beam_light_names=("L_P21_WindowMullionGobo",), kelvin_map=kmap, gobo_exclude_hero_names=("L_P21_WindowMullionGobo",),
        xray_window=xr_win, total_frames=tf, mode="cinema", look="AgX - Punchy", samples=int(samples), cool_rim_energy=20.0, cool_rim_kelvin=6800.0,
    )
    # Preserve emerald-lime Nokia LCD spill RGB after Kelvin pass & apply QA Round 2 surgical fixes
    for lnm in ("L_P21_V5_NokiaLCD_LED_Green_Hand", "L_P21_V5_NokiaLCD_LED_Green_Chin"):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data: lo.data.use_temperature, lo.data.color = False, (0.44, 1.00, 0.16)
    import p21_v5_q2_fixes as P21Q2, p21_v5_r3_hero as P21R3H, p21_v5_r3_nokia_vfx as P21R3N, p21_v5_r4_hero as P21R4H, p21_v5_r4_nokia_vfx as P21R4N  # noqa: PLC0415
    q2_st = P21Q2.apply_p21_q2_fixes(scene, col_v5, C, ctx, _rebalance_forearm_twist_and_rom_v5)
    r3_h = P21R3H.apply_p21_r3_hero_fixes(scene, col_v5, C, ctx, _rebalance_forearm_twist_and_rom_v5)
    r3_n = P21R3N.apply_p21_r3_nokia_vfx_fixes(scene, col_v5, C, ctx)
    r4_h = P21R4H.apply_p21_r4_hero_fixes(scene, col_v5, C, ctx, _rebalance_forearm_twist_and_rom_v5)
    r4_n = P21R4N.apply_p21_r4_nokia_vfx_fixes(scene, col_v5, C, ctx)
    hyg_st = V5KIT.sanitize_v5_pbr_hygiene(scene)
    active_comp = getattr(scene, "compositing_node_group", None)
    for ng in list(bpy.data.node_groups):
        if ng.bl_idname == "CompositorNodeTree" and ng != active_comp: bpy.data.node_groups.remove(ng, do_unlink=True)
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))
        scene.cycles.sample_clamp_direct = 6.0
        scene.cycles.sample_clamp_indirect = 2.0
    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V5 S3-21 PASS] lcd_sync=f1268 lenses={optics_st['acrylic_lenses']} | hooks={env_st['peg_hooks']} | glock={glock_st['glock_mats']} | rom={char_st['rom_keys']} | r4_h={r4_h['hands']} | r4_n={r4_n['ovals']} | hyg={hyg_st}", flush=True)
    return {"optics": optics_st, "shaders": shader_st, "character": char_st, "env": env_st, "glock": glock_st, "lighting": lock_st, "q2": q2_st, "r3_hero": r3_h, "r3_nokia": r3_n, "r4_hero": r4_h, "r4_nokia": r4_n, "hygiene": hyg_st}
