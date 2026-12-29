"""p15_r3_polish.py — S3-15 QA-R4 Hero Polish: Rich Espresso Hair, Subtle Rim Kickers, Tailored Wardrobe & Sole Contrast (<= 240L)."""
from __future__ import annotations

import math
from typing import Any

import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import p15_v5_shaders as V5SH, studio_animation as SA, studio_v5_episode_kit as V5KIT  # noqa: E402

_ss = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)


def _polish_hair_and_kickers(scene: Any, parts: dict[str, Any], v5_col: Any, vis_wins: list[tuple[int, int]], C: Any) -> dict[str, int]:
    """Rich dark espresso HUANG hair (Melanin 0.64..0.74 matching brows), full hairline ScalpCap & subtle back-rim kickers."""
    _ = scene
    mats_up = 0
    for mnm in ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"):
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.use_nodes: continue
        nt = mat.node_tree
        if (hp := next((n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"), None)) is not None:
            hp.model, hp.parametrization = "HUANG", "MELANIN"
            if (mmr := nt.nodes.get("V5_Hair_MelMR")) is not None:
                mmr.inputs["To Min"].default_value, mmr.inputs["To Max"].default_value = (0.62, 0.72) if "Baby" in mnm else (0.64, 0.74)
            if (rmr := nt.nodes.get("V5_Hair_RghMR")) is not None:
                rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.28, 0.36
            for k, v in (("Melanin Redness", 0.22), ("Tint", (1.00, 0.94, 0.88, 1.0)), ("Aspect Ratio", 0.85), ("IOR", 1.55), ("Offset", 0.0436), ("Random Color", 0.28), ("Random Roughness", 0.30), ("Reflection", 0.80), ("Secondary Reflection", 0.90), ("Transmission", 0.38), ("Radial Roughness", 0.36)):
                if (sk := hp.inputs.get(k)) is not None and not sk.is_linked: sk.default_value = v
        if (df := nt.nodes.get("V5_Hair_Diff")) is not None: df.inputs["Color"].default_value = (0.014, 0.008, 0.005, 1.0)
        if (dm := nt.nodes.get("V5_Hair_DiffMix")) is not None: dm.inputs[0].default_value = 0.030
        if (ee := nt.nodes.get("V5_Hair_EEVEE_BSDF")) is not None: ee.inputs["Base Color"].default_value = (0.024, 0.014, 0.009, 1.0)
        mats_up += 1
    if (m_sc := bpy.data.materials.get("Mat_Goyal_ScalpCap")) is not None and m_sc.use_nodes:
        snt = m_sc.node_tree
        if (sb := next((n for n in snt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            V5SH.cl(snt, sb.inputs["Base Color"]); sb.inputs["Base Color"].default_value = (0.025, 0.016, 0.010, 1.0)
            V5SH.set_in(sb, Roughness=0.94, **{"Specular IOR Level": 0.02, "Coat Weight": 0.0})
        if (sp := snt.nodes.get("V5_Scalp_Pow")) is not None and not sp.inputs[1].is_linked: sp.inputs[1].default_value = 0.75

    hair_objs = [o for o in (parts.get("hair"), parts.get("babyhair"), parts.get("scalp_cap")) if o is not None]
    ll_hair = V5KIT._reset_ll_col(bpy, "LL_P15_HeroHairOnly", hair_objs)
    tf, hc, f6c = int(C.TOTAL_FRAMES), Vector(C.HERO_HEAD_CENTER), int(C.BEATS.get("6C_DEADPAN_PAYOFF", C.BEATS["6B_SHOCK_HEADSHOT"])[0])
    # Subtle warm overhead-back rim ribbon (~78-85% reduction vs R3; Beat 6 even gentler so crown stays rich espresso!)
    specs = (
        ("L_P15_HairCrownRim", "SPOT", (hc.x + 0.36, hc.y + 0.56, hc.z + 0.80), (hc.x, hc.y + 0.01, hc.z + 0.09), 36.0, 26.0, 4800.0, 0.16, 48.0, 0.18, 1.05),
        ("L_P15_HairSheenKey", "AREA", (hc.x + 0.84, hc.y - 0.62, hc.z + 0.82), (hc.x, hc.y - 0.02, hc.z + 0.10), 16.0, 8.0, 4600.0, 0.36, 56.0, 0.15, 0.95),
        ("L_P15_HairSideKickL", "SPOT", (hc.x - 0.88, hc.y + 0.42, hc.z + 0.64), (hc.x - 0.04, hc.y, hc.z + 0.08), 24.0, 14.0, 5200.0, 0.18, 46.0, 0.15, 1.00),
    )
    l_cnt = 0
    for nm, lt, loc, tgt, en, en6, kelv, sz, sp_deg, df_f, sp_f in specs:
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(f"{nm}_Data", type=lt)
        V5KIT._set_attrs(ld, energy=en, use_temperature=True, temperature=kelv, color=(1.0, 1.0, 1.0), diffuse_factor=df_f, specular_factor=sp_f)
        if lt == "AREA": V5KIT._set_attrs(ld, shape="DISK", size=sz, spread=math.radians(sp_deg))
        else: V5KIT._set_attrs(ld, shadow_soft_size=sz, spot_size=math.radians(sp_deg), spot_blend=0.68)
        for fr, ev in ((1, en), (f6c - 1, en), (f6c, en6), (tf, en6)):
            ld.energy = ev; ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT")
        lo = bpy.data.objects.new(nm, ld); lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera, lo.visible_glossy, lo.visible_diffuse = False, True, True
        if hasattr(lo, "visible_transmission"): lo.visible_transmission = True
        if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_hair
        v5_col.objects.link(lo); SA.keyframe_visibility(lo, vis_wins, total_frames=tf); l_cnt += 1
    return {"hair_mats": mats_up, "hair_lights": l_cnt}


def _tune_beat6_fill_and_key(C: Any) -> int:
    """Keep Beat 6 key slightly higher/frontal & soften left wrap fill so f1410 fist never shadows hero's left eye."""
    f6c, eye_tgt, cnt = int(C.BEATS.get("6C_DEADPAN_PAYOFF", C.BEATS["6B_SHOCK_HEADSHOT"])[0]), Vector(C.HERO_EYES_WORLD), 0
    if (hk := bpy.data.objects.get("L_P15_HeroKey3800K")) is not None and hk.data is not None:
        loc6 = Vector((1.10, 0.16, 2.26))
        hk.location = loc6; hk.rotation_euler = (eye_tgt - loc6).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        hk.keyframe_insert("location", frame=f6c); hk.keyframe_insert("rotation_euler", frame=f6c)
        hk.data.energy, hk.data.size, hk.data.size_y = 14.5, 0.92, 0.72
        for a in ("energy", "size", "size_y"): hk.data.keyframe_insert(a, frame=f6c)
        SA.set_fcurve_interp([hk, hk.data], "CONSTANT"); cnt += 1
    if (wf := bpy.data.objects.get("L_P15_HeroWrapFill")) is not None and wf.data is not None:
        wf.data.energy = 11.5; wf.location = Vector((-1.10, 0.14, 1.92))
        wf.rotation_euler = (eye_tgt - wf.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); cnt += 1
    return cnt


def _tame_forehead_spec(body: Any) -> int:
    """Gently lift skin/forehead roughness (+0.04..0.08) and soften sebum coat to remove f0110 forehead hotspot."""
    cnt = 0
    for m in (body.data.materials if (body is not None and getattr(body, "data", None)) else ()):
        if m is None or not m.use_nodes or not any(t in m.name.lower() for t in (".body", "skin")): continue
        nt = m.node_tree
        if (rmr := nt.nodes.get("V5_Skin_RghMR")) is not None:
            rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.50, 0.58
        if (tzr := nt.nodes.get("V5_Skin_TZR")) is not None and not tzr.inputs[3].is_linked:
            tzr.inputs[3].default_value = 0.46
        if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            if (cr := bs.inputs.get("Coat Roughness")) is not None and not cr.is_linked: cr.default_value = 0.30
        cnt += 1
    return cnt


def _sculpt_tailored_wardrobe(rig: Any, shirt: Any, jeans: Any) -> dict[str, int]:
    """Keep clean tailored MPFB shirt sleeves (ZERO sausage/bell-cup bloat!) & straighten hip/thigh trouser silhouette."""
    st = {"shirt_verts": 0, "jeans_verts": 0}
    _bpt = lambda bn, fb: np.array(rig.data.bones[bn].head_local[:], np.float32) if (rig and bn in rig.data.bones) else np.array(fb, np.float32)

    if shirt is not None and shirt.type == "MESH" and not shirt.get("_r4_tailored_shirt"):
        me = shirt.data; n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        main_m = np.zeros(n, dtype=bool)
        for poly in me.polygons:
            if poly.material_index == 0: main_m[list(poly.vertices)] = True
        ax, z = np.abs(co[:, 0]), co[:, 2]
        keep = main_m.astype(np.float32) * (1.0 - _ss(1.405, 1.440, z) * (1.0 - _ss(0.115, 0.150, ax))) * _ss(0.955, 0.990, z)
        # Minimal 1.6mm tailored sleeve clearance (tapering to 0mm at cuff — ZERO balloon or hollow bell-cup!) for P3>=0.8mm
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            ua, el, wr = _bpt(f"upperarm01.{s}", (sgn * 0.188, -0.020, 1.404)), _bpt(f"lowerarm01.{s}", (sgn * 0.355, -0.020, 1.213)), _bpt(f"wrist.{s}", (sgn * 0.486, -0.205, 1.088))
            msk = (co[:, 0] * sgn >= 0.165) & (keep > 1e-3)
            if not np.any(msk): continue
            p = co[msk]; ab1, ab2 = el - ua, wr - el
            t1 = np.clip(((p - ua) @ ab1) / max(1e-8, float(ab1 @ ab1)), 0.0, 1.0)
            t2 = np.clip(((p - el) @ ab2) / max(1e-8, float(ab2 @ ab2)), 0.0, 1.0)
            d1, d2 = p - (ua + t1[:, None] * ab1), p - (el + t2[:, None] * ab2)
            r1, r2 = np.linalg.norm(d1, axis=1), np.linalg.norm(d2, axis=1)
            use1 = r1 <= r2; d = np.where(use1[:, None], d1, d2); r = np.maximum(np.where(use1, r1, r2), np.float32(1e-5))
            ta = np.where(use1, t1 * 0.5, 0.5 + t2 * 0.5)
            w_slv = _ss(0.165, 0.215, np.abs(p[:, 0])) * (1.0 - _ss(0.105, 0.130, r)) * (1.0 - _ss(0.78, 0.90, ta)) * keep[msk]
            co[msk] = p + (d / r[:, None]) * (np.float32(0.0018) * w_slv)[:, None]; st["shirt_verts"] += int(np.sum(w_slv > 0.05))
        t_m = (ax < 0.210) & (z > 0.960) & (z < 1.380) & (keep > 1e-3)
        if np.any(t_m):
            pt = co[t_m]; rh = np.maximum(np.hypot(pt[:, 0], pt[:, 1] + 0.015), np.float32(1e-4)); ang = np.arctan2(pt[:, 1] + 0.015, pt[:, 0])
            wt = (1.0 - _ss(0.165, 0.210, np.abs(pt[:, 0]))) * _ss(0.965, 1.020, pt[:, 2]) * (1.0 - _ss(1.310, 1.375, pt[:, 2])) * keep[t_m]
            dr = wt * (np.float32(0.0024) + np.float32(0.0012) * np.sin(ang * 7.0 + pt[:, 2] * 8.0) + np.float32(0.0008) * np.cos(pt[:, 2] * 26.0 + pt[:, 0] * 14.0))
            pt[:, 0] += (pt[:, 0] / rh) * dr; pt[:, 1] += ((pt[:, 1] + 0.015) / rh) * dr; co[t_m] = pt; st["shirt_verts"] += int(np.sum(wt > 0.05))
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); shirt["_r4_tailored_shirt"] = True
        for mod in shirt.modifiers:
            if mod.type == "CORRECTIVE_SMOOTH": mod.factor, mod.iterations = 0.20, 2
            elif mod.type == "SOLIDIFY": mod.offset, mod.thickness = 0.0, 0.0014

    if jeans is not None and jeans.type == "MESH" and not jeans.get("_r4_tailored_jeans"):
        me = jeans.data; n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            ul = _bpt(f"upperleg01.{s}", (sgn * 0.111, 0.0035, 0.934))
            ll = _bpt(f"lowerleg01.{s}", (sgn * 0.153, -0.0304, 0.510))
            ft = _bpt(f"foot.{s}", (sgn * 0.195, -0.0159, 0.072))
            msk = ((co[:, 0] >= 0.0) if sgn > 0 else (co[:, 0] < 0.0)) & (co[:, 2] < 0.900)
            if not np.any(msk): continue
            p = co[msk]; ab1, ab2 = ll - ul, ft - ll
            t1 = np.clip(((p - ul) @ ab1) / max(1e-8, float(ab1 @ ab1)), 0.0, 1.0)
            t2 = np.clip(((p - ll) @ ab2) / max(1e-8, float(ab2 @ ab2)), 0.0, 1.0)
            d1, d2 = p - (ul + t1[:, None] * ab1), p - (ll + t2[:, None] * ab2)
            r1, r2 = np.linalg.norm(d1, axis=1), np.linalg.norm(d2, axis=1)
            use1 = r1 <= r2; d = np.where(use1[:, None], d1, d2); r = np.maximum(np.where(use1, r1, r2), np.float32(1e-5))
            rd = d / r[:, None]; zv = p[:, 2]
            # Straight lower-leg trouser drape fading smoothly to 0 above knee (kills outer-hip saddlebag & waist pinch!)
            w_lo = 1.0 - _ss(0.54, 0.74, zv); r_tgt = np.float32(0.066) + np.float32(0.005) * _ss(0.14, 0.48, zv)
            ease = w_lo * (np.float32(0.0034) + np.minimum(np.float32(0.0105), np.maximum(np.float32(0.0), r_tgt - r) * np.float32(0.60)))
            phi = np.arctan2(rd[:, 1], rd[:, 0])
            w_kn = np.exp(-((zv - 0.47) / 0.095) ** 2).astype(np.float32) * (1.0 - _ss(0.68, 0.80, zv))
            w_st = np.exp(-((zv - 0.16) / 0.065) ** 2).astype(np.float32)
            fld = (np.float32(0.0020) * np.sin(zv * 40.0 + phi * 1.4) + np.float32(0.0010) * np.cos(zv * 68.0 - phi * 2.0)) * (np.float32(0.80) * w_kn + np.float32(0.60) * w_st)
            # Gently straighten outer hip/upper-thigh curve (z=0.58..0.86) without pinching inner thigh
            w_hip = _ss(0.56, 0.68, zv) * (1.0 - _ss(0.81, 0.89, zv)) * np.maximum(np.float32(0.0), rd[:, 0] * np.float32(sgn) - np.float32(0.22))
            hip_trim = -np.float32(0.0075) * w_hip * _ss(0.072, 0.092, r)
            p_new = p + rd * (ease + fld + hip_trim)[:, None]
            co[msk] = p_new; st["jeans_verts"] += int(np.sum((w_lo > 0.05) | (w_hip > 0.05)))
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); jeans["_r4_tailored_jeans"] = True
        for mod in jeans.modifiers:
            if mod.type == "CORRECTIVE_SMOOTH": mod.factor, mod.iterations = 0.28, 3
            elif mod.type == "SOLIDIFY": mod.offset, mod.thickness = 0.55, 0.0018
    return st


def _polish_boots_sole_welt(boots: Any) -> int:
    """Add crisp dark matte rubber outsole (z<0.014m) & recessed stitched welt contrast on espresso leather boots."""
    mats = {m for m in ([bpy.data.materials.get("Mat_Goyal_Espresso_Boots")] + (list(boots.data.materials) if (boots and getattr(boots, "data", None)) else [])) if m and m.use_nodes}
    cnt = 0
    for mat in mats:
        nt = mat.node_tree
        if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None or nt.nodes.get("R4_BootSep") is not None: continue
        tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); sep.name = "R4_BootSep"
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        sole_m = V5SH.mr(nt, sep.outputs["Z"], 0.009, 0.016, 1.0, 0.0)
        welt_m = V5SH.mm(nt, "MULTIPLY", V5SH.mr(nt, sep.outputs["Z"], 0.009, 0.015, 0.0, 1.0), V5SH.mr(nt, sep.outputs["Z"], 0.016, 0.023, 1.0, 0.0), True)
        bc_src = bs.inputs["Base Color"].links[0].from_socket if bs.inputs["Base Color"].is_linked else tuple(bs.inputs["Base Color"].default_value)
        V5SH.cl(nt, bs.inputs["Base Color"])
        col_w = V5SH.mc(nt, V5SH.mm(nt, "MULTIPLY", welt_m, 0.72, True), bc_src, (0.009, 0.006, 0.004, 1.0))
        nt.links.new(V5SH.mc(nt, sole_m, col_w, (0.005, 0.005, 0.007, 1.0)), bs.inputs["Base Color"])
        r_src = bs.inputs["Roughness"].links[0].from_socket if bs.inputs["Roughness"].is_linked else float(bs.inputs["Roughness"].default_value)
        V5SH.cl(nt, bs.inputs["Roughness"])
        r_mx = nt.nodes.new("ShaderNodeMix"); r_mx.data_type, r_mx.clamp_factor = "FLOAT", True
        nt.links.new(sole_m, r_mx.inputs[0])
        (nt.links.new(r_src, r_mx.inputs[2]) if hasattr(r_src, "node") else setattr(r_mx.inputs[2], "default_value", r_src))
        r_mx.inputs[3].default_value = 0.82; nt.links.new(r_mx.outputs[0], bs.inputs["Roughness"])
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.name = "R4_BootWeltBump"
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.55, 0.0024
        nt.links.new(welt_m, bmp.inputs["Height"])
        if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; V5SH.cl(nt, bs.inputs["Normal"]); nt.links.new(prev, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); cnt += 1
    return cnt


def _polish_wardrobe_shaders(shirt: Any, jeans: Any, boots: Any = None) -> dict[str, int]:
    """Deep wine-burgundy woven cotton bowling shirt (0.42 woven micro-bump), charcoal twill trousers & dark-sole shoes."""
    st = {"shirt_mat": 0, "jeans_mat": 0, "boots_mat": _polish_boots_sole_welt(boots)}
    if shirt is not None and getattr(shirt, "data", None) and len(shirt.data.materials):
        nt = shirt.data.materials[0].node_tree
        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if (cm := nt.nodes.get("V5_BowlCollarMix")) is not None and cm.inputs[6].is_linked and nt.nodes.get("R3_WineBW") is None:
            old_b = cm.inputs[6].links[0].from_node
            src = old_b.inputs[6].links[0].from_socket if (old_b.type == "MIX" and old_b.inputs[6].is_linked) else cm.inputs[6].links[0].from_socket
            bw = nt.nodes.new("ShaderNodeRGBToBW"); bw.name = "R3_WineBW"; nt.links.new(src, bw.inputs["Color"])
            fac_l = V5SH.mr(nt, bw.outputs["Val"], 0.004, 0.048, 0.42, 1.18, smooth=False)
            wine_col = V5SH.mc(nt, 1.0, (0.088, 0.0095, 0.0170, 1.0), fac_l, "MULTIPLY")
            V5SH.cl(nt, cm.inputs[0]); cm.inputs[0].default_value = 0.0
            V5SH.cl(nt, cm.inputs[6]); nt.links.new(wine_col, cm.inputs[6])
            V5SH.cl(nt, cm.inputs[7]); nt.links.new(wine_col, cm.inputs[7])
        for nd in nt.nodes:
            if nd.type == "AMBIENT_OCCLUSION" and nd.name != "V5_Cloth_SheenAO":
                nd.only_local, nd.inputs["Distance"].default_value = True, 0.014
                for lk in nd.outputs["AO"].links:
                    if lk.to_node.type == "MAP_RANGE": lk.to_node.inputs["To Min"].default_value = 0.82
            elif nd.type == "BSDF_PRINCIPLED" and nd != bs:
                V5SH.cl(nt, nd.inputs["Base Color"]); nd.inputs["Base Color"].default_value = (0.058, 0.0065, 0.0115, 1.0)
                V5SH.set_in(nd, Roughness=0.94, **{"Specular IOR Level": 0.05, "Emission Strength": 0.0})
        if (out_s := next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)) is not None and out_s.inputs["Surface"].is_linked and (ca := nt.nodes.get("V5_BowlCollarAttr")) is not None and nt.nodes.get("R5_CollarShadMix") is None:
            surf_in = out_s.inputs["Surface"].links[0].from_socket; lp, tr, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
            mx_s.name = "R5_CollarShadMix"; V5SH.cl(nt, out_s.inputs["Surface"])
            nt.links.new(V5SH.mm(nt, "MULTIPLY", lp.outputs["Is Shadow Ray"], V5SH.mm(nt, "MULTIPLY", ca.outputs["Fac"], 0.85, True), True), mx_s.inputs[0])
            nt.links.new(surf_in, mx_s.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out_s.inputs["Surface"])
        if (st_nd := nt.nodes.get("V5_Cloth_SheenTint")) is not None: st_nd.inputs[6].default_value = (0.36, 0.068, 0.098, 1.0)
        if bs is not None:
            for k, v in (("Sheen Weight", 0.30), ("Sheen Roughness", 0.62), ("Diffuse Roughness", 0.80), ("Specular IOR Level", 0.08)):
                if (sk := bs.inputs.get(k)) is not None and not sk.is_linked: sk.default_value = v
            if nt.nodes.get("R4_ShirtWeaveBump") is None:
                tc, wx, wy, ns, wb = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeBump"))
                wb.name, wx.wave_type, wy.wave_type, wx.bands_direction, wy.bands_direction = "R4_ShirtWeaveBump", "BANDS", "BANDS", "X", "Y"
                wx.inputs["Scale"].default_value, wy.inputs["Scale"].default_value = 140.0, 140.0
                ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 220.0, 6.0
                for d in (wx, wy, ns): nt.links.new(tc.outputs["UV"], d.inputs["Vector"])
                h_w = V5SH.mm(nt, "ADD", V5SH.mm(nt, "MULTIPLY", V5SH.mm(nt, "ADD", wx.outputs["Fac"], wy.outputs["Fac"]), 0.34), V5SH.mm(nt, "MULTIPLY", ns.outputs["Fac"], 0.32), True)
                wb.inputs["Strength"].default_value, wb.inputs["Distance"].default_value = 0.42, 0.00045
                nt.links.new(h_w, wb.inputs["Height"])
                if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; V5SH.cl(nt, bs.inputs["Normal"]); nt.links.new(prev, wb.inputs["Normal"])
                nt.links.new(wb.outputs["Normal"], bs.inputs["Normal"])
        if (nm := nt.nodes.get("P15_Shirt_WovenNorm")) is not None: nm.inputs["Strength"].default_value = 1.50
        if (fb := nt.nodes.get("P15_Shirt_Fold_Bump")) is not None:
            fb.inputs["Strength"].default_value, fb.inputs["Distance"].default_value = 0.24, 0.0022
        st["shirt_mat"] = 1
    if (m_cr := bpy.data.materials.get("Mat_P15_CollarRim_Dark")) is not None and m_cr.use_nodes and (cb := next((n for n in m_cr.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)):
        V5SH.cl(m_cr.node_tree, cb.inputs["Base Color"]); cb.inputs["Base Color"].default_value = (0.072, 0.0078, 0.0140, 1.0)
        V5SH.set_in(cb, Roughness=0.90, **{"Specular IOR Level": 0.06, "Sheen Weight": 0.25, "Coat Weight": 0.0, "Emission Strength": 0.0})
    if (m_bt := bpy.data.materials.get("Mat_Goyal_Horn_Button")) is not None and m_bt.use_nodes:
        if (bb := next((n for n in m_bt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            V5SH.cl(m_bt.node_tree, bb.inputs["Base Color"]); bb.inputs["Base Color"].default_value = (0.016, 0.011, 0.013, 1.0)
            V5SH.set_in(bb, Roughness=0.38, **{"Coat Weight": 0.25, "Specular IOR Level": 0.42})
    if jeans is not None and getattr(jeans, "data", None) and len(jeans.data.materials):
        nt = jeans.data.materials[0].node_tree
        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if (st_nd := nt.nodes.get("V5_Cloth_SheenTint")) is not None: st_nd.inputs[6].default_value = (0.14, 0.16, 0.20, 1.0)
        if bs is not None:
            for k, v in (("Sheen Weight", 0.28), ("Sheen Roughness", 0.62), ("Diffuse Roughness", 0.82), ("Specular IOR Level", 0.08)):
                if (sk := bs.inputs.get(k)) is not None and not sk.is_linked: sk.default_value = v
            if bs.inputs["Base Color"].is_linked and nt.nodes.get("R3_TrouserBW") is None:
                src = bs.inputs["Base Color"].links[0].from_socket; bw = nt.nodes.new("ShaderNodeRGBToBW"); bw.name = "R3_TrouserBW"
                V5SH.cl(nt, bs.inputs["Base Color"]); nt.links.new(src, bw.inputs["Color"])
                fac_j = V5SH.mr(nt, bw.outputs["Val"], 0.003, 0.032, 0.45, 1.18, smooth=False)
                nt.links.new(V5SH.mc(nt, 1.0, (0.022, 0.025, 0.031, 1.0), fac_j, "MULTIPLY"), bs.inputs["Base Color"])
        if (nm := nt.nodes.get("P15_Trouser_WovenNorm")) is not None: nm.inputs["Strength"].default_value = 1.40
        if (fb := nt.nodes.get("P15_Trouser_Fold_Bump")) is not None:
            fb.inputs["Strength"].default_value, fb.inputs["Distance"].default_value = 0.34, 0.0032
        st["jeans_mat"] = 1
    return st


def apply_p15_r3_hero_polish(scene: Any, hero: dict[str, Any], v5_col: Any, vis_wins: list[tuple[int, int]], C: Any) -> dict[str, Any]:
    """Master S3-15 QA-R4 Hero Polish: rich espresso hair, subtle kickers, tailored wardrobe, boot sole & Beat 6 fill."""
    rig, body, parts = hero.get("rig"), hero.get("body"), dict(hero.get("parts") or {})
    return {
        **_polish_hair_and_kickers(scene, parts, v5_col, vis_wins, C),
        "beat6_lights": _tune_beat6_fill_and_key(C),
        "forehead_mats": _tame_forehead_spec(body),
        **_sculpt_tailored_wardrobe(rig, parts.get("shirt"), parts.get("jeans")),
        **_polish_wardrobe_shaders(parts.get("shirt"), parts.get("jeans"), parts.get("boots")),
    }

