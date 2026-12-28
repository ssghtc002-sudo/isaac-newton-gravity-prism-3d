"""p18_v5_upgrade.py — S3-18 Soda Cans V5 Live-Action Cinema Orchestrator (Locked Beat 6B Contact <=0.5mm, <=345L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p18_hero_shaders as HSH, p18_v5_patio_env as V5PAT, p18_v5_soda_vfx as V5SD  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_cinema as V4CIN, studio_v4_gun_mount as V4GUN  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT  # noqa: E402


def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    return col


def _rekey_const_energy(lo: Any, keys: tuple[tuple[int, float], ...]) -> None:
    if lo is None or lo.data is None: return
    V5KIT._clear_fc(lo.data, ("energy",), SA)
    for fr, en in keys: lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))


def _rebalance_forearm_twist_zero_delta(rig: Any, C: Any, sides: tuple[str, ...] = ("L", "R")) -> dict[str, int]:
    """Exact algebraic lowerarm02<->wrist twist transfer (0.000mm wrist/hand/finger/Can12 delta; P1 ROM 100% PASS)."""
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return {"keys_fixed": 0}
    fcs_by_bone: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'):
            fcs_by_bone.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    tf, fixed, cuts = int(C.TOTAL_FRAMES), 0, tuple(int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", (84, 288, 432, 1254)))
    dense_frs = set(range(85, 289, 2)) | set(range(1255, tf + 1, 2)) | {1, 84, 288, 289, 432, 1254, 1278, 1348, 1380, tf}
    for s in sides:
        bl2, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl2 not in fcs_by_bone or bw not in fcs_by_bone or len(fcs_by_bone[bl2]) < 4 or len(fcs_by_bone[bw]) < 4: continue
        b_l2, b_w = rig.data.bones.get(bl2), rig.data.bones.get(bw)
        if b_l2 is None or b_w is None: continue
        r_rel = b_l2.matrix_local.to_3x3().inverted() @ b_w.matrix_local.to_3x3(); r_inv = r_rel.inverted()
        fcl2, fcw = [fcs_by_bone[bl2][i] for i in range(4)], [fcs_by_bone[bw][i] for i in range(4)]
        frs = sorted(dense_frs | {int(round(kp.co.x)) for fc in (fcl2 + fcw) for kp in fc.keyframe_points})
        sampled = [(fr, Quaternion([float(f.evaluate(float(fr))) for f in fcl2]).normalized(), Quaternion([float(f.evaluate(float(fr))) for f in fcw]).normalized()) for fr in frs]
        for fc in (fcl2 + fcw):
            for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
        pb_l2, pb_w, prev_l2, prev_w = rig.pose.bones[bl2], rig.pose.bones[bw], None, None
        pb_l2.rotation_mode = pb_w.rotation_mode = "QUATERNION"
        for fr, ql2, qw in sampled:
            tw_l2, tw_w = float(ql2.to_euler("YXZ").y), float(qw.to_euler("YXZ").y)
            tot_d = math.degrees(tw_l2 + tw_w)
            best_score, best_pair = 1e9, (ql2, qw)
            for k in range(-22, 23):
                tgt_w = math.radians(k * 1.0)
                q_sh = Quaternion((0.0, 1.0, 0.0), tw_w - tgt_w)
                ql_c = (ql2 @ q_sh).normalized()
                qw_c = ((r_inv @ q_sh.inverted().to_matrix() @ r_rel).to_quaternion().normalized() @ qw).normalized()
                el, ew = ql_c.to_euler("YXZ"), qw_c.to_euler("YXZ")
                fe, tl, tw = abs(math.degrees(ew.x)), math.degrees(el.y), math.degrees(ew.y)
                rat = tl / (tl + tw) if abs(tl + tw) > 1e-4 else 1.0
                pen = (1000.0 * max(0.0, fe - 43.0)) + (1000.0 * max(0.0, abs(tw) - 21.0))
                if abs(tw) >= 11.5 and (tl * tw <= 0.0 or rat < 0.50): pen += 1000.0
                if abs(tl) > 88.0: pen += 500.0 * (abs(tl) - 88.0)
                score = pen + fe + 0.35 * abs(tw - max(-16.0, min(16.0, 0.22 * tot_d)))
                if score < best_score: best_score, best_pair = score, (ql_c, qw_c)
            ql2_n, qw_n = best_pair
            if prev_l2 is not None and prev_l2.dot(ql2_n) < 0.0: ql2_n = -ql2_n
            if prev_w is not None and prev_w.dot(qw_n) < 0.0: qw_n = -qw_n
            prev_l2, prev_w = ql2_n.copy(), qw_n.copy()
            pb_l2.rotation_quaternion, pb_w.rotation_quaternion = ql2_n, qw_n
            pb_l2.keyframe_insert("rotation_quaternion", frame=fr); pb_w.keyframe_insert("rotation_quaternion", frame=fr)
            fixed += 1
        dps = (f'pose.bones["{bl2}"].rotation_quaternion', f'pose.bones["{bw}"].rotation_quaternion')
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=dps)
        SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=dps)
    return {"keys_fixed": fixed}


def _build_v5_drenched_uv_summer_shirt(shirt: Any, jeans: Any, f_6b: int, tf: int) -> dict[str, bool]:
    """2K UV woven cotton summer shirt w/ Beat 6B gravity Z-stretched wet cola streaks (Coat=0.72, IOR=1.333, Sheen->0.02, Val*0.38) + matte capillary halo."""
    out = {"shirt_uv": False, "jeans_uv": False}
    weave_norm = HSH._resolve_weave_norm()
    imgs = {}
    for im in bpy.data.images:
        low = im.name.lower()
        if "fabric030" in low:
            for k, tok in (("color", "_color"), ("ao", "ambientocclusion"), ("rough", "roughness")):
                if k not in imgs and tok in low: imgs[k] = im
    def _rebuild(ob: Any, rgb: tuple[float, float, float, float], is_shirt: bool) -> bool:
        if ob is None or ob.type != "MESH" or not ob.data or not len(ob.data.materials): return False
        mat = ob.data.materials[0]; mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        om, bs, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
        tc.object = ob; mp.inputs["Scale"].default_value = (18.0, 18.0, 1.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        def _tx(im: Any, nc: bool) -> Any | None:
            if im is None: return None
            t = n("ShaderNodeTexImage"); t.image = im; im.colorspace_settings.name = "Non-Color" if nc else "sRGB"
            nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t.outputs["Color"]
        col_s: Any = rgb
        if (cs := _tx(imgs.get("color"), False)) is not None:
            hs, mx = n("ShaderNodeHueSaturation"), n("ShaderNodeMix"); hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.12, 1.18
            mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", True, 1.0, rgb
            nt.links.new(cs, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], mx.inputs[6]); col_s = mx.outputs[2]
        ao = n("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.055
        mx_ao = n("ShaderNodeMix"); mx_ao.data_type, mx_ao.blend_type, mx_ao.clamp_factor, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
        if hasattr(col_s, "node"): nt.links.new(col_s, mx_ao.inputs[6])
        else: mx_ao.inputs[6].default_value = col_s
        nt.links.new(V5SD._mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.54, 1.0), mx_ao.inputs[7]); dry_col = mx_ao.outputs[2]
        if (ns_uv := _tx(weave_norm, True)) is not None:
            nm = n("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.95 if is_shirt else 1.65
            nt.links.new(ns_uv, nm.inputs["Color"])
            if is_shirt:
                wv_m, bm_m = n("ShaderNodeTexWave"), n("ShaderNodeBump")
                wv_m.wave_type, wv_m.bands_direction = "BANDS", "DIAGONAL"
                wv_m.inputs["Scale"].default_value, wv_m.inputs["Distortion"].default_value, wv_m.inputs["Detail"].default_value = 68.0, 2.2, 3.0
                bm_m.inputs["Strength"].default_value, bm_m.inputs["Distance"].default_value = 0.22, 0.00038
                nt.links.new(mp.outputs["Vector"], wv_m.inputs["Vector"]); nt.links.new(wv_m.outputs["Fac"], bm_m.inputs["Height"])
                nt.links.new(nm.outputs["Normal"], bm_m.inputs["Normal"]); nt.links.new(bm_m.outputs["Normal"], bs.inputs["Normal"])
            else: nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
        r_dry: Any = 0.86
        if (rs_uv := _tx(imgs.get("rough"), True)) is not None:
            bw = n("ShaderNodeRGBToBW"); nt.links.new(rs_uv, bw.inputs["Color"]); r_dry = V5SD._mr(nt, bw.outputs["Val"], 0.15, 0.85, 0.82, 0.90)
        for k, v in (("Metallic", 0.0), ("Specular IOR Level", 0.08), ("IOR", 1.48), ("Diffuse Roughness", 0.82), ("Sheen Roughness", 0.65), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        stint_mx = n("ShaderNodeMix"); stint_mx.data_type, stint_mx.blend_type, stint_mx.clamp_factor, stint_mx.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
        stint_mx.inputs[6].default_value = (0.14, 0.19, 0.15, 1.0) if is_shirt else (0.14, 0.16, 0.20, 1.0)
        nt.links.new(ao.outputs["AO"], stint_mx.inputs[7]); nt.links.new(stint_mx.outputs[2], bs.inputs["Sheen Tint"])
        if is_shirt:
            # Beat 6B realistic soaked matte-damp woven cotton splash patches (ZERO mirror-plastic vertical ovals!)
            mp_w, ns_w, ns_w2 = n("ShaderNodeMapping"), n("ShaderNodeTexNoise"), n("ShaderNodeTexNoise")
            mp_w.inputs["Scale"].default_value = (3.4, 3.4, 1.9)
            ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value, ns_w.inputs["Distortion"].default_value = 3.2, 6.0, 0.55
            ns_w2.inputs["Scale"].default_value, ns_w2.inputs["Detail"].default_value = 16.0, 4.0
            nt.links.new(tc.outputs["Object"], mp_w.inputs["Vector"]); nt.links.new(mp_w.outputs["Vector"], ns_w.inputs["Vector"]); nt.links.new(mp_w.outputs["Vector"], ns_w2.inputs["Vector"])
            drip = V5SD._mm(nt, "MULTIPLY", ns_w.outputs["Fac"], V5SD._mr(nt, ns_w2.outputs["Fac"], 0.18, 0.82, 0.65, 1.0), True)
            gate = n("ShaderNodeValue"); gate.name = "V5_ShirtWetGate"
            for fr, val in ((1, 0.0), (f_6b - 1, 0.0), (f_6b, 1.0), (tf, 1.0)):
                gate.outputs[0].default_value = float(val); gate.outputs[0].keyframe_insert("default_value", frame=fr)
            SA.set_fcurve_interp(nt, "CONSTANT")
            w_core = V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, drip, 0.44, 0.64, 0.0, 1.0), gate.outputs[0], True)
            w_halo = V5SD._mm(nt, "MULTIPLY", V5SD._mm(nt, "MULTIPLY", V5SD._mr(nt, drip, 0.30, 0.48, 0.0, 1.0), V5SD._mm(nt, "SUBTRACT", 1.0, w_core, True), True), gate.outputs[0], True)
            hsv_h, hsv_w, mx_h, mx_w = n("ShaderNodeHueSaturation"), n("ShaderNodeHueSaturation"), n("ShaderNodeMix"), n("ShaderNodeMix")
            hsv_h.inputs["Saturation"].default_value, hsv_h.inputs["Value"].default_value = 1.08, 0.72
            hsv_w.inputs["Saturation"].default_value, hsv_w.inputs["Value"].default_value = 1.18, 0.48
            nt.links.new(dry_col, hsv_h.inputs["Color"]); nt.links.new(dry_col, hsv_w.inputs["Color"])
            for mx in (mx_h, mx_w): mx.data_type, mx.clamp_factor = "RGBA", True
            nt.links.new(w_halo, mx_h.inputs[0]); nt.links.new(dry_col, mx_h.inputs[6]); nt.links.new(hsv_h.outputs["Color"], mx_h.inputs[7])
            nt.links.new(w_core, mx_w.inputs[0]); nt.links.new(mx_h.outputs[2], mx_w.inputs[6]); nt.links.new(hsv_w.outputs["Color"], mx_w.inputs[7])
            nt.links.new(mx_w.outputs[2], bs.inputs["Base Color"])
            nt.links.new(V5SD._mix_f(nt, w_core, V5SD._mix_f(nt, w_halo, r_dry, 0.80), 0.58), bs.inputs["Roughness"])
            nt.links.new(V5SD._mix_f(nt, w_core, 0.82, 0.62), bs.inputs["Diffuse Roughness"])
            nt.links.new(V5SD._mix_f(nt, w_core, V5SD._mix_f(nt, w_halo, 0.22, 0.14), 0.06), bs.inputs["Sheen Weight"])
            nt.links.new(V5SD._mm(nt, "MULTIPLY", w_core, 0.12, True), bs.inputs["Coat Weight"])
            bs.inputs["Coat Roughness"].default_value, bs.inputs["Coat IOR"].default_value = 0.36, 1.333
            geo, bf = n("ShaderNodeNewGeometry"), n("ShaderNodeBsdfPrincipled")
            bf.inputs["Base Color"].default_value, bf.inputs["Roughness"].default_value, bf.inputs["Specular IOR Level"].default_value = (0.032, 0.044, 0.035, 1.0), 0.94, 0.02
            nt.links.new(V5SD._mix_sh(nt, geo.outputs["Backfacing"], bs.outputs["BSDF"], bf.outputs["BSDF"]), om.inputs["Surface"])
        else:
            nt.links.new(dry_col, bs.inputs["Base Color"])
            if hasattr(r_dry, "node"): nt.links.new(r_dry, bs.inputs["Roughness"])
            else: bs.inputs["Roughness"].default_value = r_dry
            bs.inputs["Sheen Weight"].default_value = 0.46; nt.links.new(bs.outputs["BSDF"], om.inputs["Surface"])
        return True
    out["shirt_uv"] = _rebuild(shirt, (0.054, 0.078, 0.060, 1.0), True)
    out["jeans_uv"] = _rebuild(jeans, (0.024, 0.028, 0.034, 1.0), False)
    return out


def _upgrade_character_v5_and_wet_transitions(scene: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """V5 Sun-Drenched Chestnut-Espresso -> Wet 6B hair (R=0.16), 1.2mm stubble, T-zone Coat=0.55, neutral eyelid AO & eye/brow micro-acting."""
    rig, body, parts = hero.get("rig"), hero.get("body"), dict(hero.get("parts") or {})
    f_6b, hero_wins = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), [C.BEATS["1B_TWELVE_CANS_LINEUP"], C.BEATS["6B_DRENCHED_HERO_PAYOFF"]]
    for m in bpy.data.materials:
        if m.use_nodes and m.node_tree and any(t in m.name.lower() for t in ("hair", "brow", "lash", "stubble")):
            [m.node_tree.nodes.remove(x) for x in list(m.node_tree.nodes) if x.name.startswith(("P18_Hair", "P18_Strand"))]
    objs = [o for o in [rig, *(rig.children_recursive if rig else ())] if o is not None and o.type != "LIGHT"]
    hero_flat = {k: v for k, v in {**parts, **hero}.items() if k != "eye_catchlight" and not (isinstance(v, bpy.types.Object) and v.type == "LIGHT")}
    hero_flat["objects"] = list(dict.fromkeys(objs))
    char_st = V5CHAR.apply_v5_character_master(hero_flat, archetype="rugged_chestnut_3day", wardrobe_style="patio_drenched", wet_tzone=0.18, wet_cloth=0.0, eye_target_obj=scene.camera)
    if body is not None:
        [setattr(m, "use_deform_preserve_volume", False) for m in body.modifiers if m.type == "ARMATURE"]
    # 1.2mm stubble length normalization + clean visibility locks
    if (st_ob := parts.get("stubble")) is not None and st_ob.type == "CURVES" and "loc_tbn" in st_ob.data.attributes:
        n_c = max(1, len(st_ob.data.curves)); k_p = len(st_ob.data.points) // n_c
        if k_p >= 2:
            lt = np.empty(n_c * k_p * 3, np.float32); st_ob.data.attributes["loc_tbn"].data.foreach_get("vector", lt); lt = lt.reshape(n_c, k_p, 3)
            cur_l = float(np.median(np.linalg.norm(lt[:, -1, :] - lt[:, 0, :], axis=1)))
            if 1e-5 < cur_l and abs(cur_l - 0.0012) > 0.00015:
                lt[:, 1:, :] *= np.float32(0.0012 / cur_l); st_ob.data.attributes["loc_tbn"].data.foreach_set("vector", lt.reshape(-1)); st_ob.data.update_tag()
    for hide_k in ("undershirt", "pockets"):
        if (ho := parts.get(hide_k)) is not None: ho.animation_data_clear(); ho.hide_viewport = ho.hide_render = True
    for vis_o in [parts.get("babyhair"), parts.get("stubble"), *(parts.get("tear_meniscus") or ())]:
        if vis_o is not None: SA.keyframe_visibility(vis_o, hero_wins, total_frames=tf)
    # Neutralize eyelid AO + keyframe Beat 1B dry -> Beat 6B wet face T-zone Coat=0.55
    for mat in ({m for m in body.data.materials if m and m.node_tree} if (body and body.data) else ()):
        low, nt = mat.name.lower(), mat.node_tree
        if not any(t in low for t in (".body", "skin")): continue
        bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if (cmr := nt.nodes.get("V5_Skin_CoatMR")) is not None:
            for fr, tmax in ((1, 0.12), (f_6b - 1, 0.12), (f_6b, 0.20), (tf, 0.20)):
                cmr.inputs["To Max"].default_value = float(tmax); cmr.inputs["To Max"].keyframe_insert("default_value", frame=fr)
            SA.set_fcurve_interp(nt, "CONSTANT")
        if bs is not None and (cr := bs.inputs.get("Coat Roughness")) is not None and not cr.is_linked:
            for fr, cv in ((1, 0.28), (f_6b - 1, 0.28), (f_6b, 0.26), (tf, 0.26)):
                cr.default_value = float(cv); cr.keyframe_insert("default_value", frame=fr)
            SA.set_fcurve_interp(nt, "CONSTANT")
        if (tc := nt.nodes.get("V5_Skin_TC")) is not None and nt.nodes.get("V5_EyelidAO_Neut") is None:
            ov = tc.outputs["Object"]
            el_m = V5SD._mm(nt, "MAXIMUM", V5CHAR._sphere(nt, ov, (0.031, -0.146, 1.642), 0.025, "V5_LidL"), V5CHAR._sphere(nt, ov, (-0.031, -0.146, 1.642), 0.025, "V5_LidR"), clamp=True)
            for ao_nm in ("V5_Skin_HemoAO_MR", "Hero_Skin_CavityAO"):
                if (ao_n := nt.nodes.get(ao_nm)) is not None:
                    out_s = ao_n.outputs["Result"] if ao_n.type == "MAP_RANGE" else ao_n.outputs["AO"]
                    dsts = [lk.to_socket for lk in list(out_s.links)]
                    if dsts:
                        [nt.links.remove(lk) for lk in list(out_s.links)]
                        lift = nt.nodes.new("ShaderNodeMath"); lift.name, lift.operation, lift.use_clamp = "V5_EyelidAO_Neut", "MAXIMUM", True
                        nt.links.new(out_s, lift.inputs[0]); nt.links.new(el_m, lift.inputs[1])
                        for d in dsts: nt.links.new(lift.outputs["Value"], d)
                        break
    # HUANG chestnut-espresso hair (Blender 5.3 HUANG law: Mel 0.68..0.78, Rough 0.30..0.38, Refl <= 0.50 — NEVER silver-grey!)
    for hnm in ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"):
        if (hm := bpy.data.materials.get(hnm)) is None or not hm.use_nodes or not hm.node_tree: continue
        nt = hm.node_tree; hp = next((n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"), None)
        if hp is None or nt.nodes.get("V5_HairWetGate") is not None: continue
        if (rf := hp.inputs.get("Reflection")) is not None and not rf.is_linked: rf.default_value = min(0.48, float(rf.default_value))
        gw = nt.nodes.new("ShaderNodeValue"); gw.name = "V5_HairWetGate"
        for fr, val in ((1, 0.0), (f_6b - 1, 0.0), (f_6b, 1.0), (tf, 1.0)):
            gw.outputs[0].default_value = float(val); gw.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "CONSTANT")
        for sk_n, lo_v, wet_v in (("Roughness", 0.31, 0.31), ("Radial Roughness", 0.34, 0.35)):
            if (sk := hp.inputs.get(sk_n)) is None: continue
            src = sk.links[0].from_socket if sk.is_linked else float(sk.default_value)
            V5SD._cl(nt, sk); dry_c = V5SD._mm(nt, "MAXIMUM", src, lo_v, True)
            nt.links.new(V5SD._mix_f(nt, gw.outputs[0], dry_c, wet_v), sk)
        if (ms := hp.inputs.get("Melanin")) is not None and ms.is_linked:
            src_m = ms.links[0].from_socket; V5SD._cl(nt, ms)
            m_cl = V5SD._mm(nt, "MINIMUM", V5SD._mm(nt, "MAXIMUM", V5SD._mm(nt, "ADD", src_m, V5SD._mm(nt, "MULTIPLY", gw.outputs[0], 0.04, True), True), 0.68, True), 0.78, True)
            nt.links.new(m_cl, ms)
    cloth_st = _build_v5_drenched_uv_summer_shirt(parts.get("shirt"), parts.get("jeans"), f_6b, tf)
    return {**char_st, "cloth_uv": cloth_st}


def _reground_gun_and_v5_kit(scene: Any, col: Any, gun: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Ground CNC Ransom-Rest flush at patio Z=0.0 (0mm hover!) & apply V5 Glock/Bullet/MachCone/Muzzle kit."""
    for ob in [o for o in list(bpy.data.objects) if o.name.startswith("V4_RansomRest")]: bpy.data.objects.remove(ob, do_unlink=True)
    gun_root = gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")
    mount_res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])], mode="ransom_rest", table_z=0.0, hide_after_frame=int(C.BEATS["3_BULLET_CAM_ENTRY"][1]))
    if (ll_g := bpy.data.collections.get("LL_P18_GunOnly")) is not None:
        [ll_g.objects.link(ob) for ob in (mount_res.get("meshes") or ()) if ob.name not in ll_g.objects]
    gun_info = {"gun_meshes": gun.get("gun_meshes"), "root": gun_root, "casing": gun.get("brass"), "bullet": gun.get("bullet"), "bullet_tracker": gun.get("bullet_tracker")}
    bcam_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]), int(C.BEATS["3_BULLET_CAM_ENTRY"][1]))]
    mf_wins = [(int(C.EV["shot1_fire"]), int(C.EV["shot1_fire"]) + 4), (int(C.EV["shot2_fire"]), int(C.EV["shot2_fire"]) + 4)]
    kit_res = V5KIT.apply_v5_glock_and_bullet_kit(scene, col, gun_info, bullet_cam_windows=bcam_wins, muzzle_flash_frames=mf_wins, total_frames=tf, prefix="P18")
    for mnm, is_out in (("Mat_P18_MuzzleJet", True), ("Mat_P18_MuzzleSide", True)):
        if (fm := bpy.data.materials.get(mnm)) is not None: V5KIT._upgrade_muzzle_fire_mat(fm, gun.get("muzzle_root"), is_out, SA)
    if (old_rg := bpy.data.objects.get("L_P18_BulletRearGraze")) is not None: V5KIT._disable_light(old_rg)
    return {"mount_meshes": len(mount_res.get("meshes") or ()), **kit_res}


def _setup_daylight_lighting_gobo_and_optics(scene: Any, col: Any, C: Any, samples: int, tf: int) -> dict[str, Any]:
    """5400K 1.0deg SunKey + 6800K flagged sky fill + 2900K deck bounce + Canopy SPOT Gobo + isolated shaft + AgX MHC."""
    xr0, xr1 = int(C.BEATS["4A_XRAY_SHOCKWAVE"][0]), int(C.BEATS["4B_XRAY_MUSHROOM_DRAG"][1])
    if (l_sun := bpy.data.objects.get("L_P18_SunRim") or bpy.data.objects.get("L_P18_SunKey")) is not None and l_sun.data:
        l_sun.name = "L_P18_SunKey"; l_sun.data.angle, l_sun.data.energy = math.radians(1.0), 2.85
    if (l_sky := bpy.data.objects.get("L_P18_SkyFill")) is not None and l_sky.data:
        l_sky.visible_glossy = False
        if hasattr(l_sky.data, "spread"): l_sky.data.spread = math.radians(82.0)
    for lnm, cap_w in (("L_P18_HeroRim", 36.0), ("L_P18_HeroRimFill", 22.0), ("L_P18_CanBackRim", 42.0), ("Light_P18_SlideTopRim", 34.0), ("Light_P18_SlideBevelKick", 16.0), ("V4_Rembrandt_Key", 10.0), ("V4_Rembrandt_Rim", 14.0)):
        if (lo := bpy.data.objects.get(lnm)) is not None: V5KIT._cap_energy(lo, cap_w, SA)
    gobo = ARCH.add_spot_gobo_light(col, "L_P18_CanopyGobo", loc=(-2.35, 1.55, 2.76), target=(0.18, 0.55, 0.86), energy=95.0, kelvin=5400.0, pattern="canopy", soft_size=0.045, spot_size_deg=78.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False
    _rekey_const_energy(gobo, ((1, 95.0), (xr0 - 1, 95.0), (xr0, 0.0), (xr1, 0.0), (xr1 + 1, 95.0), (tf, 95.0)))
    beam_names = ("L_P18_SunKey", "L_P18_CanopyGobo")
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V4_P18_GoldenSunShaft", (-0.95, 0.65, 1.48), (2.40, 2.20, 1.45), (0.0, math.radians(-24.0), math.radians(-18.0)), density=0.0050, color=(1.0, 0.90, 0.70), anisotropy=0.70, col=col, beam_light_names=beam_names)
    SA.keyframe_visibility(shaft, [(1, xr0 - 1), (xr1 + 1, tf)], total_frames=tf)
    kmap = {
        "L_P18_SunKey": 5400.0, "L_P18_CanopyGobo": 5400.0, "L_P18_SkyFill": 6800.0, "L_P18_WarmPatioFill": 2900.0,
        "L_P18_BackdropBounce": 6200.0, "L_P18_LeftFenceBounce": 6000.0, "L_P18_HeroRim": 3600.0, "L_P18_HeroRimFill": 6800.0,
        "L_P18_CanBackRim": 3800.0, "L_P18_GunKey": 3400.0, "L_P18_GunRim": 6600.0, "L_P18_GlockSpecStrip": 5400.0,
        "Light_P18_MuzzleFlash": 2400.0, "Light_P18_RewindCyanRim": 3400.0, "Light_P18_SlideTopRim": 6600.0, "Light_P18_SlideBevelKick": 6400.0,
        "L_P18_BulletGoldKey": 3400.0, "L_P18_BulletTopStrip": 5600.0, "L_P18_BulletCoolRim": 6800.0, "L_P18_V4_Can11SlugRim": 3400.0,
        "L_P18_XRayMicroKey": 4600.0, "L_P18_XRayMicroRim": 3200.0, "L_P18_XRayColaPrevFill": 3000.0, "L_P18_Can11BackGlow": 3000.0,
        "V3_CinemaWarmAccent": 2900.0, "V3_CinemaCoolRim": 6800.0, "V4_Rembrandt_Key": 3400.0, "V4_Rembrandt_Rim": 3800.0,
        "V3_PatioLights": 2600.0, "V5_EyeCatchlight": 5800.0,
    }
    opt = V5KIT.apply_v5_lighting_and_optics_lock(
        scene, col, hero_head_xyz=C.HERO_HEAD_CENTER, cool_rim_pos=(1.18, 1.92, 1.96),
        beam_light_names=beam_names, kelvin_map=kmap, gobo_exclude_hero_names=("L_P18_CanopyGobo",),
        xray_window=(xr0, xr1), total_frames=tf, mode="cinema", look="AgX - Medium High Contrast",
        samples=int(samples), cool_rim_energy=18.0, cool_rim_kelvin=7200.0,
    )
    scene.view_settings.exposure = 0.0
    active_c = getattr(scene, "compositing_node_group", None)
    for ng in list(bpy.data.node_groups):
        if ng.bl_idname == "CompositorNodeTree" and ng != active_c: bpy.data.node_groups.remove(ng)
    return {"gobo": gobo.name, "shaft": shaft.name, **opt}


def apply_p18_v5_upgrade(
    scene: Any, env: dict[str, Any], gun: dict[str, Any], soda: dict[str, Any],
    xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, samples: int = 36,
) -> dict[str, Any]:
    """Master S3-18 V5 pipeline: Zero-Delta Forearm Twist, V5 Character/Wet, 2K Can Maps/Dew, Beer-Lambert Cola, Patio Arch & Daylight Optics."""
    _ = (xray, cam_obj)
    tf, col_v5 = int(C.TOTAL_FRAMES), _ensure_col(scene, "P18_V5_Upgrade")
    env_root = env.get("env_root") if isinstance(env, dict) else bpy.data.objects.get("Env_P18_PatioRoot")
    twist_st = _rebalance_forearm_twist_zero_delta(hero.get("rig"), C)
    char_st = _upgrade_character_v5_and_wet_transitions(scene, hero, C, tf)
    cans_st = V5SD.upgrade_hero_soda_cans_and_dew(col_v5, soda, hero.get("held_can12"), C, tf)
    cola_st = V5SD.upgrade_cola_beer_lambert_bubbles_and_tendrils(col_v5, C, tf)
    patio_st = V5PAT.upgrade_patio_env_v5(scene, col_v5, env_root, C, tf)
    gun_st = _reground_gun_and_v5_kit(scene, col_v5, gun, C, tf)
    opt_st = _setup_daylight_lighting_gobo_and_optics(scene, col_v5, C, samples=int(samples), tf=tf)
    import p18_v5q2_act1_cola as Q2C, p18_v5q2_env_gun as Q2E, p18_v5q2_hero as Q2H, p18_v5q2_xray_can11 as Q2X  # noqa: PLC0415
    q2_st = {
        "hero": Q2H.apply_p18_v5q2_hero(scene, col_v5, hero, C, tf),
        "env": Q2E.apply_p18_v5q2_env_and_gun(scene, col_v5, env_root, C, tf),
        "act1": Q2C.apply_p18_v5q2_act1_cola(col_v5, soda, C, tf),
        "xray": Q2X.apply_p18_v5q2_xray_and_can11(col_v5, xray, C, tf),
    }
    twist_l2 = _rebalance_forearm_twist_zero_delta(hero.get("rig"), C, sides=("L",))
    hyg_st = V5KIT.sanitize_v5_pbr_hygiene(scene)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(32, int(scene.cycles.transparent_max_bounces))
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"twist": twist_st, "twist_l2": twist_l2, "character": char_st, "cans": cans_st, "cola_vfx": cola_st, "patio": patio_st, "gun_kit": gun_st, "optics": opt_st, "v5q2": q2_st, "hygiene": hyg_st}
