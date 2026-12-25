"""p12_hero_shaders.py — S3-12 QA7 Hero Shaders: Jet-Black Pupils, Espresso Hair, Tapered Collar & Matte Cotton (<= 350L)."""
from __future__ import annotations
from collections import deque
import math
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
import studio_rig_ik as rig_ik  # noqa: E402

_PAJAMA_NAVY, _INDIGO_STITCH, _SCLERA_IVORY, _SHIRT_BF_SHADOW = (0.056, 0.094, 0.142, 1.0), (0.030, 0.036, 0.048), (0.91, 0.88, 0.84, 1.0), (("Base Color", (0.010, 0.018, 0.030, 1.0)), ("Roughness", 0.98), ("Specular IOR Level", 0.0), ("Sheen Weight", 0.0), ("Coat Weight", 0.0), ("Emission Strength", 0.0))
_HAIR_HEAD_MATS, _HAIR_FACE_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"), ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_X_PART, _HEAD_C = -0.036, np.array((0.0, -0.055, 1.655), dtype=np.float32)
# QA5 Hair (CHIANG Coat=0.62, RadialRough=0.50, RandRough=0.28, Melanin=0.28..0.42): crisp gleaming strand breakup in mid-shots!
_HAIR_SPECS = {
    "head":    ((("IOR", 1.55), ("Coat", 0.62), ("Offset", 0.048), ("Radial Roughness", 0.50), ("Melanin Redness", 0.07), ("Random Roughness", 0.28), ("Random Color", 0.24)), (0.28, 0.38), (0.28, 0.42), (0.96, 0.88, 0.80, 1.0), (0.052, 0.038, 0.028, 1.0), 0.26),
    "baby":    ((("IOR", 1.55), ("Coat", 0.62), ("Offset", 0.046), ("Radial Roughness", 0.50), ("Melanin Redness", 0.07), ("Random Roughness", 0.24), ("Random Color", 0.24)), (0.28, 0.38), (0.28, 0.42), (0.96, 0.88, 0.80, 1.0), (0.052, 0.038, 0.028, 1.0), 0.26),
    "brow":    ((("IOR", 1.48), ("Coat", 0.08), ("Radial Roughness", 0.42), ("Melanin Redness", 0.12)), (0.32, 0.42), (0.68, 0.80), (0.94, 0.86, 0.78, 1.0), (0.022, 0.014, 0.010, 1.0), 0.30),
    "lash":    ((("IOR", 1.48), ("Coat", 0.00), ("Radial Roughness", 0.42), ("Melanin Redness", 0.14)), (0.36, 0.44), (0.92, 0.98), (0.88, 0.82, 0.76, 1.0), (0.005, 0.003, 0.002, 1.0), 0.55),
    "stubble": ((("IOR", 1.48), ("Coat", 0.16), ("Radial Roughness", 0.42), ("Melanin Redness", 0.16)), (0.34, 0.44), (0.66, 0.78), (0.94, 0.86, 0.78, 1.0), (0.028, 0.018, 0.012, 1.0), 0.14),
}
_ss_f = lambda e0, e1, x: (t := max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0)))) * t * (3.0 - 2.0 * t)
_ss_np = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)
def _set_in(nd: Any, nm: str, val: Any) -> None:
    if (s := nd.inputs.get(nm) or next((i for i in nd.inputs if i.name == nm), None)) is not None and not s.is_linked: s.default_value = val
def _unlink_set(nt: Any, nd: Any, nm: str, val: Any) -> bool:
    if (s := nd.inputs.get(nm)) is None: return False
    [nt.links.remove(lk) for lk in list(s.links)]; s.default_value = val; return True
def _patch_mr(sock: Any, tmin: float, tmax: float, seen: set[int] | None = None) -> int:
    seen = set() if seen is None else seen
    if sock is None or not sock.is_linked or (ptr := int((nd := sock.links[0].from_node).as_pointer())) in seen: return 0
    seen.add(ptr)
    if nd.type == "MAP_RANGE": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(tmin), float(tmax); return 1
    return sum(_patch_mr(i, tmin, tmax, seen) for i in nd.inputs if i.is_linked and i.name != "Factor") if nd.type in ("MIX", "MATH") else 0
def _wire_cam_floor(nt: Any, bsdf: Any, prefix: str, rgba: tuple[float, float, float, float], scale: float) -> None:
    [nt.nodes.remove(n) for n in list(nt.nodes) if n.name.startswith(prefix)]; _unlink_set(nt, bsdf, "Emission Color", rgba)
    if (em_s := bsdf.inputs.get("Emission Strength")) is None: return
    [nt.links.remove(lk) for lk in list(em_s.links)]; lp, m_sc = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
    lp.name, m_sc.name, m_sc.operation, m_sc.inputs[1].default_value = f"{prefix}_LP", f"{prefix}_Scale", "MULTIPLY", float(scale)
    nt.links.new(lp.outputs["Is Camera Ray"], m_sc.inputs[0]); nt.links.new(m_sc.outputs["Value"], em_s)
def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None, base_rgba: tuple[float, float, float, float] = _SCLERA_IVORY) -> None:
    [nt.nodes.remove(old) for nm in ("P12_ScleraAO", "P12_ScleraAO_MR", "P12_ScleraAO_Mul") if (old := nt.nodes.get(nm)) is not None]
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
    ao.name, mr.name, mul.name, ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value = "P12_ScleraAO", "P12_ScleraAO_MR", "P12_ScleraAO_Mul", 8, False, False, 0.036
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.38, 1.0
    mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = "RGBA", "MULTIPLY", True, True, 1.0
    [nt.links.remove(lk) for lk in list(dst_sock.links)]; (nt.links.new(src_sock, mul.inputs[6]) if src_sock is not None else setattr(mul.inputs[6], "default_value", base_rgba))
    [nt.links.new(a, b) for a, b in ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock))]

def patch_eye_sclera(eyes: Any, tear_meniscus: list[Any] | None = None) -> int:
    """Pure Jet-Black Pupil Law: Diffuse(0,0,0) bypass, outer cornea clamped <=3.6% at ALL angles & R=0.0025 catchlight."""
    if eyes is None or getattr(eyes, "data", None) is None: return 0
    if hasattr(eyes, "visible_shadow"): eyes.visible_shadow = False
    patched = 0
    for mat in {m for m in eyes.data.materials if m and m.node_tree}:
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
            if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked: ew.default_value = _SCLERA_IVORY; patched += 1
            [_set_in(nd, nm, val) for nm, val in (("PupilSize", 0.34), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.125, 0.058, 0.014, 1.0)), ("IrisMinorColor", (0.036, 0.015, 0.004, 1.0)), ("IrisSection4Color", (0.003, 0.002, 0.002, 1.0)), ("Clearcoat", 0.0))]
            ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree; [gnt.nodes.remove(n) for n in list(gnt.nodes) if n.name.startswith(("P12_JetBlackPupil_", "V21_JetBlackPupil_"))]
                for gn in (n for n in gnt.nodes if n.type == "BSDF_PRINCIPLED"): _unlink_set(gnt, gn, "Specular IOR Level", 0.01); _unlink_set(gnt, gn, "Coat Weight", 0.0); _unlink_set(gnt, gn, "Emission Strength", 0.0)
                if (pm_nd := gnt.nodes.get("Math")) is not None and pm_nd.type == "MATH": pm_nd.operation = "LESS_THAN"
                p_mask = pm_nd.outputs["Value"] if pm_nd is not None else None
                if p_mask is None and (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked: p_mask = fs.links[0].from_socket
                ib, lmix = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_mask is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader"); blk.name, pmix.name, blk.inputs["Color"].default_value = "P12_JetBlackPupil_BSDF", "P12_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0)
                    [gnt.links.remove(lk) for lk in list(lmix.inputs[2].links)]; [gnt.links.new(a, b) for a, b in ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2]))]; patched += 1
                if (omix := gnt.nodes.get("Hero_Cornea_OMix")) is not None:
                    oc = gnt.nodes.get("P12_CorneaClamp"); src_s = oc.inputs["Value"].links[0].from_socket if (oc and oc.inputs["Value"].is_linked) else (omix.inputs[0].links[0].from_socket if omix.inputs[0].is_linked else None)
                    if oc is None: oc = gnt.nodes.new("ShaderNodeClamp"); oc.name = "P12_CorneaClamp"
                    oc.inputs["Min"].default_value, oc.inputs["Max"].default_value = 0.004, 0.036
                    if src_s is not None: [gnt.links.remove(lk) for lk in list(oc.inputs["Value"].links) + list(omix.inputs[0].links)]; gnt.links.new(src_s, oc.inputs["Value"]); gnt.links.new(oc.outputs["Result"], omix.inputs[0])
                for nm, k, v in (("Hero_Cornea_LW", "Blend", 0.042), ("Hero_Cornea_Fr", "IOR", 1.04), ("Hero_Cornea_Gl", "Color", (1.0, 1.0, 1.0, 1.0)), ("Hero_Cornea_Gl", "Roughness", 0.0025)):
                    if (gn := gnt.nodes.get(nm)) is not None: _set_in(gn, k, v)
                if (m12 := gnt.nodes.get("Math.012")) is not None and not m12.inputs[1].is_linked: m12.inputs[1].default_value = 0.72
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: _patch_mr(lm.inputs[0], 0.0, 0.80)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _wire_sclera_ao(gnt, c2, sc.outputs[2], _SCLERA_IVORY); ao_wired = True
            if (not ao_wired) and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P12_ScleraAO_Mul"): _wire_sclera_ao(mat.node_tree, ew, None, _SCLERA_IVORY)
    for tm in (o for o in (tear_meniscus or ()) if o is not None and getattr(o, "data", None) is not None):
        if hasattr(tm, "visible_shadow"): tm.visible_shadow = False
        for nd in (n for m in set(tm.data.materials) if m and m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): [_set_in(nd, k, v) for k, v in (("Coat Weight", 0.0), ("Specular IOR Level", 0.16), ("Roughness", 0.012))]
    return patched

def warm_grade_mpfb_skin(body: Any) -> dict[str, int]:
    """AgX matte natural pore skin (R=0.46..0.54, Spec=0.28, Bump=0.38, zero forehead haze) & soft natural lips."""
    st = {"skin": 0, "lips": 0}
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, nt = mat.name.lower(), mat.node_tree
        gam, hsv = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None), nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
        if "lip" in low:
            if gam is not None: _set_in(gam, "Gamma", 1.16)
            if hsv is not None: [_set_in(hsv, k, v) for k, v in (("Hue", 0.494), ("Saturation", 1.06), ("Value", 0.72))]
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED":
                    _unlink_set(nt, nd, "Coat Weight", 0.0); _set_in(nd, "Specular IOR Level", 0.22); _set_in(nd, "Subsurface Weight", 0.26); _unlink_set(nt, nd, "Subsurface Scale", 0.0050)
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.48, 0.60): _set_in(nd, "Roughness", 0.54)
                    st["lips"] += 1
                elif nd.type == "MIX" and nd.name == "Mix" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.68, 0.48, 0.44, 1.0)
                elif nd.name == "Hero_Lip_AO_Mix": _patch_mr(nd.inputs[0], 0.82, 1.0)
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            if gam is not None: _set_in(gam, "Gamma", 1.16)
            if hsv is not None: [_set_in(hsv, k, v) for k, v in (("Hue", 0.495), ("Saturation", 1.14), ("Value", 0.84))]
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket; nt.links.remove(nd.inputs["Base Color"].links[0])
                        g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation"); g2.inputs["Gamma"].default_value = 1.16
                        h2.inputs["Hue"].default_value, h2.inputs["Saturation"].default_value, h2.inputs["Value"].default_value = 0.495, 1.14, 0.84
                        [nt.links.new(a, b) for a, b in ((src_s, g2.inputs["Color"]), (g2.outputs["Color"], h2.inputs["Color"]), (h2.outputs["Color"], nd.inputs["Base Color"]))]
                    [_set_in(nd, k, v) for k, v in (("IOR", 1.38), ("Specular IOR Level", 0.28), ("Sheen Weight", 0.06), ("Subsurface Weight", 0.26), ("Subsurface Radius", (1.0, 0.35, 0.20)))]
                    _unlink_set(nt, nd, "Subsurface Scale", 0.0050)
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.46, 0.54): _set_in(nd, "Roughness", 0.50)
                    [nt.nodes.remove(n) for n in list(nt.nodes) if n.name.startswith(("P12_NeckFloor", "V21_NeckFloor"))]; _unlink_set(nt, nd, "Emission Color", (0.26, 0.14, 0.09, 1.0))
                    if (em_s := nd.inputs.get("Emission Strength")) is not None:
                        [nt.links.remove(lk) for lk in list(em_s.links)]
                        tc, sep, mr, lp, inv, m_cam, m_sc = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeLightPath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath"))
                        for nm, xnd in zip(("P12_NeckFloor_TC", "P12_NeckFloor_Sep", "P12_NeckFloor_MR", "P12_NeckFloor_LP", "P12_NeckFloor_Inv", "P12_NeckFloor_Cam", "P12_NeckFloor_Scale"), (tc, sep, mr, lp, inv, m_cam, m_sc)): xnd.name = nm
                        tc.object, mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = body, "SMOOTHSTEP", True, 1.46, 1.54
                        inv.operation, inv.use_clamp, inv.inputs[0].default_value, m_cam.operation, m_sc.operation, m_sc.inputs[1].default_value = "SUBTRACT", True, 1.0, "MULTIPLY", "MULTIPLY", 0.042
                        [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Z"], mr.inputs["Value"]), (mr.outputs["Result"], inv.inputs[1]), (lp.outputs["Is Camera Ray"], m_cam.inputs[0]), (inv.outputs["Value"], m_cam.inputs[1]), (m_cam.outputs["Value"], m_sc.inputs[0]), (m_sc.outputs["Value"], em_s))]
                    st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": _set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name in ("Hero_Bump_Pores", "Hero_Bump_Grain"):
                    s_v, d_v = (0.38, 0.00050) if "Pores" in nd.name else (0.18, 0.00038); _set_in(nd, "Strength", s_v); _set_in(nd, "Distance", d_v)
                elif nd.type == "MIX" and nd.name == "Hero_RootShadow_Tint" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.18, 0.14, 0.12, 1.0)
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked:
                    orig = float(mat.get("_p12_rs_orig", nd.inputs[1].default_value)); mat["_p12_rs_orig"] = orig; nd.inputs[1].default_value = orig * 0.03
    return st

def _splice_bump(nt: Any, norm_s: Any, pref: str, tc_obj: Any, sc: float, dist_w: float, b_str: float, b_dist: float, add_noise: bool = False) -> None:
    cur_s = norm_s
    while cur_s is not None and cur_s.is_linked and cur_s.links[0].from_node.name.startswith((pref, "V21_DenimTwill_")): cur_s = cur_s.links[0].from_node.inputs.get("Normal")
    prev_n = cur_s.links[0].from_socket if (cur_s is not None and cur_s.is_linked) else None
    [nt.nodes.remove(n) for n in list(nt.nodes) if n.name.startswith((pref, "V21_DenimTwill_"))]; [nt.links.remove(lk) for lk in list(norm_s.links)]
    tc, wv, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeBump")); tc.name, wv.name, bmp.name = f"{pref}TC", f"{pref}Wave", f"{pref}Bump"
    if tc_obj is not None: tc.object = tc_obj
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = "BANDS", "DIAGONAL", sc, dist_w, 3.0
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
    if add_noise:
        mp, ns, mx = (nt.nodes.new(k) for k in ("ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix"))
        mp.name, ns.name, mx.name, mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = f"{pref}Map", f"{pref}Noise", f"{pref}Mix", (1.6, 1.4, 0.9), (0.35, -0.25, 0.55)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, mx.data_type, mx.inputs[0].default_value = 12.0, 4.0, 0.55, "FLOAT", 0.45
        [nt.links.new(a, b) for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wv.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (wv.outputs["Fac"], mx.inputs[2]), (ns.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"]))]
    else: nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
    if prev_n is not None: nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], norm_s)
def _rebuild_unified_pajama_mat(mat: Any, local_obj: Any) -> None:
    """Replace 48-node camo overshirt with ONE unified 2K woven slate-navy cotton twill PBR (packed Fabric030, UV 7.2x)."""
    nt, imgs, toks = mat.node_tree, {}, (("color", "_color"), ("ao", "ambientocclusion"), ("rough", "_roughness"), ("norm", "_normalgl"))
    for im in [nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image] + [i for i in bpy.data.images if "fabric030" in i.name.lower()]:
        for k, tk in toks:
            if k not in imgs and tk in im.name.lower(): imgs[k] = im
    nt.nodes.clear(); n = nt.nodes.new; out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (7.2, 7.2, 1.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(key: str, nc: bool) -> Any | None:
        if key not in imgs: return None
        tx = n("ShaderNodeTexImage"); tx.image = imgs[key]; tx.image.colorspace_settings.name = "Non-Color" if nc else "sRGB"; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    def _mul(fac: float, a_s: Any, b_v: Any) -> Any:
        m = n("ShaderNodeMix"); m.data_type, m.blend_type, m.clamp_factor, m.inputs[0].default_value = "RGBA", "MULTIPLY", True, fac
        nt.links.new(a_s, m.inputs[6]); (nt.links.new(b_v, m.inputs[7]) if hasattr(b_v, "node") else setattr(m.inputs[7], "default_value", b_v)); return m.outputs[2]
    col_s: Any = None
    if (c_s := _img("color", False)) is not None:
        hsv = n("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.14, 1.05; nt.links.new(c_s, hsv.inputs["Color"]); col_s = _mul(1.0, hsv.outputs["Color"], _PAJAMA_NAVY)
    else: bsdf.inputs["Base Color"].default_value = _PAJAMA_NAVY
    if col_s is not None: nt.links.new(_mul(0.32, col_s, ao_s) if (ao_s := _img("ao", True)) is not None else col_s, bsdf.inputs["Base Color"])
    if (r_s := _img("rough", True)) is not None:
        mr = n("ShaderNodeMapRange"); mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.90, 0.98; nt.links.new(r_s, mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = 0.94
    if (nm_s := _img("norm", True)) is not None: nmp = n("ShaderNodeNormalMap"); nmp.inputs["Strength"].default_value = 1.25; nt.links.new(nm_s, nmp.inputs["Color"]); nt.links.new(nmp.outputs["Normal"], bsdf.inputs["Normal"])
    if (ns := bsdf.inputs.get("Normal")) is not None: _splice_bump(nt, ns, "P12_PajamaFold_", local_obj, 7.2, 4.2, 0.30, 0.0024, True); _splice_bump(nt, ns, "P12_CottonWeave_", local_obj, 140.0, 1.2, 0.24, 0.0006, False)
    [_set_in(bsdf, k, v) for k, v in (("Specular IOR Level", 0.05), ("Sheen Weight", 0.18), ("Sheen Roughness", 0.72), ("Sheen Tint", (0.24, 0.32, 0.42, 1.0)))]
    _unlink_set(nt, bsdf, "Emission Color", _PAJAMA_NAVY); geo, lp, bf, mx_sh = n("ShaderNodeNewGeometry"), n("ShaderNodeLightPath"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeMixShader")
    geo.name, lp.name, bf.name, mx_sh.name = "P12_Backface_Geo", "P12_ShirtShadowFloor_LP", "P12_Backface_BSDF", "P12_Backface_Mix"; [_set_in(bf, k, v) for k, v in _SHIRT_BF_SHADOW]
    if (em_s := bsdf.inputs.get("Emission Strength")) is not None:
        m_inv, m_cam, m_sc = (n("ShaderNodeMath") for _ in range(3)); m_inv.name, m_cam.name, m_sc.name, m_inv.operation, m_inv.use_clamp, m_inv.inputs[0].default_value, m_cam.operation, m_sc.operation, m_sc.inputs[1].default_value = "P12_ShirtFront_Inv", "P12_ShirtShadowFloor_Cam", "P12_ShirtShadowFloor_Scale", "SUBTRACT", True, 1.0, "MULTIPLY", "MULTIPLY", 0.045
        [nt.links.new(a, b) for a, b in ((geo.outputs["Backfacing"], m_inv.inputs[1]), (m_inv.outputs["Value"], m_cam.inputs[0]), (lp.outputs["Is Camera Ray"], m_cam.inputs[1]), (m_cam.outputs["Value"], m_sc.inputs[0]), (m_sc.outputs["Value"], em_s))]
    [nt.links.new(a, b) for a, b in ((geo.outputs["Backfacing"], mx_sh.inputs[0]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (bf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"]))]

def apply_bedroom_wardrobe(hero: dict[str, Any]) -> dict[str, Any]:
    """Kill Solidify Z-fighting (use_rim_only=True, matte navy rim), hide undershirt, unified 2K slate-navy cotton PBR."""
    shirt, pockets, undershirt, jeans_stitch, jeans_ob = (hero.get(k) for k in ("shirt", "pockets", "undershirt", "jeans_stitch", "jeans")); ds, updated, mats = _INDIGO_STITCH, {}, []
    if shirt is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None: sol.use_rim, sol.use_rim_only, sol.thickness, sol.offset = True, True, 0.0026, 0.0
    if undershirt is not None: undershirt.hide_render = undershirt.hide_viewport = True
    for ob in (shirt, pockets, jeans_stitch):
        if ob is not None and getattr(ob, "data", None) is not None: mats.extend(m for m in ob.data.materials if m is not None and m not in mats)
    for mat in mats:
        if not mat.node_tree: continue
        low, nt = mat.name.lower(), mat.node_tree
        if "overshirt" in low or "fabric030" in low or (shirt and shirt.data.materials and mat == shirt.data.materials[0]):
            _rebuild_unified_pajama_mat(mat, shirt or hero.get("rig") or hero.get("body")); updated["overshirt"] = mat.name; continue
        role = "stitch" if ("topstitch" in low or "cognac" in low) else ("button" if "horn_button" in low else ("jeans_stitch" if ("goldstitch" in low or "denim_gold" in low) else ""))
        if (cp := {"stitch": ((0.048, 0.080, 0.124, 1.0), (0.086, 0.132, 0.194, 1.0)), "button": ((0.012, 0.015, 0.020, 1.0), (0.036, 0.042, 0.052, 1.0)), "jeans_stitch": ((ds[0] * 0.75, ds[1] * 0.75, ds[2] * 0.75, 1.0), (ds[0] * 1.25, ds[1] * 1.25, ds[2] * 1.25, 1.0))}.get(role)):
            for nd in nt.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and (not nd.inputs[6].is_linked) and (not nd.inputs[7].is_linked): nd.inputs[6].default_value, nd.inputs[7].default_value = cp
            updated[role] = mat.name
    if shirt is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None and getattr(shirt, "data", None) is not None and len(shirt.data.materials) >= 1:
        rm = bpy.data.materials.get("Mat_Goyal_CollarRim_Shadow") or bpy.data.materials.new("Mat_Goyal_CollarRim_Shadow"); (setattr(rm, "use_nodes", True) if rm.node_tree is None else None); rnt = rm.node_tree; rnt.nodes.clear(); ro, rb = rnt.nodes.new("ShaderNodeOutputMaterial"), rnt.nodes.new("ShaderNodeBsdfPrincipled")
        [_set_in(rb, k, v) for k, v in _SHIRT_BF_SHADOW]; rnt.links.new(rb.outputs["BSDF"], ro.inputs["Surface"]); (shirt.data.materials.append(rm) if shirt.data.materials.find(rm.name) < 0 else None); (setattr(sol, "material_offset_rim", shirt.data.materials.find(rm.name)) if hasattr(sol, "material_offset_rim") else None); updated["collar_rim"] = rm.name
    for mat in {m for m in ([bpy.data.materials.get("Mat_Goyal_RawIndigo_Jeans")] + (list(jeans_ob.data.materials) if jeans_ob and getattr(jeans_ob, "data", None) else [])) if m and m.node_tree and ("indigo" in m.name.lower() or "jeans" in m.name.lower())}:
        nt = mat.node_tree
        for nd in list(nt.nodes):
            if nd.type == "AMBIENT_OCCLUSION": nd.only_local, nd.inputs["Distance"].default_value = True, 0.025
            elif nd.type == "BSDF_PRINCIPLED":
                if not _patch_mr(nd.inputs.get("Roughness"), 0.80, 0.88): _set_in(nd, "Roughness", 0.84)
                _set_in(nd, "Specular IOR Level", 0.22); _set_in(nd, "Sheen Weight", 0.35); _wire_cam_floor(nt, nd, "P12_JeansFloor", (0.048, 0.066, 0.098, 1.0), 0.14)
                if (ns := nd.inputs.get("Normal")) is not None: _splice_bump(nt, ns, "P12_DenimTwill_", jeans_ob or hero.get("rig") or hero.get("body"), 110.0, 1.6, 0.20, 0.0008, False); updated["jeans"] = mat.name
    return updated

def apply_hybrid_collar_and_wardrobe_geo(body: Any, shirt: Any, undershirt: Any, jeans: Any, jeans_stitch: Any, rig: Any = None) -> dict[str, int]:
    """Clear shirt MASK rear-neck zone, tapered 360 collar (z_cap=1.490..1.500m, rx 0.095->0.084, ry 0.068->0.058) & relaxed sleeves/cuffs."""
    st = {"mask_cleared": 0, "collar_verts": 0, "sleeve_verts": 0, "jeans_shrunk": 0}
    if undershirt is not None: undershirt.hide_render = undershirt.hide_viewport = True
    for m_msk in (body.modifiers if body is not None and body.type == "MESH" else ()):
        if m_msk.type == "MASK" and "shirt" in (m_msk.name.lower() + " " + m_msk.vertex_group.lower()) and (mvg := body.vertex_groups.get(m_msk.vertex_group)) is not None:
            if (rm := [v.index for v in body.data.vertices if float(v.co.z) > 1.482 and math.hypot(float(v.co.x), float(v.co.y) + 0.010) < 0.088]): mvg.remove(rm); st["mask_cleared"] += len(rm)
    if body is not None and body.type == "MESH" and (mod := body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.015, mod_name="UnderClothes_Shrink")) is not None:
        mod.strength, mod.show_viewport, mod.show_render = -0.015, True, True
        ai, ci = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(body.modifiers) if m == mod), None)
        if ai is not None and ci is not None and ci > ai: body.modifiers.move(ci, ai)
        if (vg := body.vertex_groups.get(mod.vertex_group)) is not None and not body.get("_p12_shrink_v5"):
            inc, exc = ("spine", "pelvis", "breast", "clavicle", "shoulder", "upperarm", "lowerarm", "upperleg", "lowerleg", "thigh", "shin", "hip"), ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe")
            sel, ex_s = {g.index for g in body.vertex_groups if any(t in g.name.lower() for t in inc) and not any(e in g.name.lower() for e in exc)}, {g.index for g in body.vertex_groups if any(e in g.name.lower() for e in exc)}
            for v in body.data.vertices:
                w_in, w_ex = sum(g.weight for g in v.groups if g.group in sel), sum(g.weight for g in v.groups if g.group in ex_s)
                w_fin = min(1.0, w_in) * (1.0 - _ss_f(0.08, 0.35, w_ex)) if (w_in > 0.15 and w_ex < 0.35) else 0.0
                if w_fin > 0.0 and v.co.z > 1.370 and (r_nk := math.hypot(float(v.co.x), float(v.co.y) + 0.014)) < 0.092:
                    w_fin *= (1.0 - _ss_f(1.370, 1.442, float(v.co.z)) * (1.0 - _ss_f(0.068, 0.092, r_nk)))
                vg.add([v.index], w_fin, "REPLACE")
            body["_p12_shrink_v5"] = True
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p12_collar_v8"):
        bm = bmesh.new(); bm.from_mesh(shirt.data); c_cnt = 0
        _pt = lambda bn, fb: np.array(rig.data.bones[bn].head_local[:], dtype=np.float64) if (rig and bn in rig.data.bones) else np.array(fb, dtype=np.float64)
        segs = [(sgn, _pt(f"upperarm01.{s}", (sgn * 0.1875, -0.0198, 1.4035)), _pt(f"lowerarm01.{s}", (sgn * 0.3547, -0.0198, 1.2130)), _pt(f"wrist.{s}", (sgn * 0.4859, -0.2049, 1.0884))) for sgn, s in ((1.0, "L"), (-1.0, "R"))]
        for v in bm.verts:
            x0, y0, z0, ax0 = float(v.co.x), float(v.co.y), float(v.co.z), abs(float(v.co.x))
            if z0 > 1.415 and ax0 < 0.145 and (w_col := _ss_f(1.415, 1.456, z0) * (1.0 - _ss_f(0.105, 0.145, ax0))) > 1e-4:
                w_bk = _ss_f(-0.012, 0.014, y0); z_cap = 1.490 * (1.0 - w_bk) + 1.500 * w_bk
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.28 * (1.0 - w_bk) + 0.18 * w_bk)
                if y0 > -0.060 and (dy := y0 + 0.005) > -0.055:
                    t_z = _ss_f(1.460, 1.505, float(v.co.z)); er = math.hypot(x0 / (0.095 - 0.011 * t_z), dy / (0.068 - 0.010 * t_z))
                    if 1e-5 < er < 1.0: sc = 1.0 + (1.0 / er - 1.0) * w_col * _ss_f(-0.060, -0.020, y0); v.co.x, v.co.y = x0 * sc, -0.005 + dy * sc
                c_cnt += 1
            if z0 > 1.412 and y0 < -0.082 and ax0 < 0.082:
                w_lap = _ss_f(1.412, 1.438, z0) * (1.0 - _ss_f(0.055, 0.082, ax0)); y_fl = -0.094 + 0.007 * _ss_f(1.425, 1.485, z0)
                if y0 < y_fl and w_lap > 1e-4: v.co.y = y0 * (1.0 - w_lap) + y_fl * w_lap; c_cnt += 1
                if ax0 < 0.036 and v.co.z > 1.462: v.co.z = 1.462 + (v.co.z - 1.462) * (1.0 - 0.78 * (1.0 - _ss_f(0.022, 0.036, ax0)) * _ss_f(1.442, 1.472, z0))
            if ax0 >= 0.215:
                sgn = 1.0 if x0 >= 0.0 else -1.0; _, ua, el, wr = segs[0] if sgn > 0.0 else segs[1]; p = np.array((x0, y0, z0), dtype=np.float64); ab1, ab2 = el - ua, wr - el
                t1, t2 = float(np.clip(np.dot(p - ua, ab1) / max(1e-8, float(np.dot(ab1, ab1))), 0.0, 1.0)), float(np.clip(np.dot(p - el, ab2) / max(1e-8, float(np.dot(ab2, ab2))), 0.0, 1.0))
                d1, d2 = p - (ua + t1 * ab1), p - (el + t2 * ab2); r1, r2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2)); r, d, ta = (r1, d1, t1 * 0.5) if r1 <= r2 else (r2, d2, 0.5 + t2 * 0.5)
                if 1e-4 < r <= 0.125 and (ws := _ss_f(0.215, 0.265, ax0) * (1.0 - _ss_f(0.105, 0.125, r))) > 1e-4:
                    rd, w_cuff = d / r, _ss_f(0.84, 0.99, ta); w_ease = ws * (1.0 - w_cuff); w_fld = w_ease * _ss_f(0.20, 0.28, ta) * (1.0 - _ss_f(0.75, 0.84, ta))
                    ls = 0.0112 * w_ease + 0.0036 * w_fld * (0.55 * math.sin(ta * 24.0 + rd[2] * 3.4 + 0.6 * sgn) + 0.30 * math.cos(ta * 42.0 - rd[1] * 4.2) + 0.15 * math.sin(ta * 68.0 + rd[0] * 5.0 - rd[2] * 3.0)) + 0.0085 * ws * w_cuff
                    v.co.x += float(rd[0] * ls); v.co.y += float(rd[1] * ls); v.co.z += float(rd[2] * ls - 0.0062 * w_ease * max(0.0, -rd[2])); st["sleeve_verts"] += 1
        if (sv := [v for v in bm.verts if v.co.z > 1.425 and abs(v.co.x) < 0.105 and math.hypot(v.co.x, v.co.y + 0.008) < 0.115]):
            [bmesh.ops.smooth_vert(bm, verts=sv, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(2)]
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p12_collar_v8"] = True; st["collar_verts"] = c_cnt
    for ob, keep_main in ((jeans, True), (jeans_stitch, False)):
        if ob is None or ob.type != "MESH" or ob.get("_p12_rad_shrunk"): continue
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); vis, comps = set(), []
        for v in bm.verts:
            if v.index in vis: continue
            q, comp = deque([v]), []; vis.add(v.index)
            while q:
                cur = q.popleft(); comp.append(cur); nbs = [ov for e in cur.link_edges if (ov := e.other_vert(cur)).index not in vis]; vis.update(ov.index for ov in nbs); q.extend(nbs)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        if (to_del := [u for c in (comps[1:] if keep_main else comps) if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]): bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        for v in bm.verts:
            if (z := float(v.co.z)) > 0.925 and (r := math.hypot(dx := float(v.co.x), dy := float(v.co.y) + 0.02)) > 1e-5:
                sc = max(0.02, r - (0.012 * _ss_f(0.925, 0.995, z) + 0.030 * _ss_f(0.995, 1.055, z))) / r; v.co.x, v.co.y = dx * sc, -0.02 + dy * sc; st["jeans_shrunk"] += 1
        bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob["_p12_rad_shrunk"] = True
    return st

def _patch_hair_mat(mat: Any, role: str) -> int:
    nt, cnt = mat.node_tree, 0; params, r_rng, m_rng, tint, diff_rgb, diff_fac = _HAIR_SPECS[role]
    for nd in nt.nodes:
        if nd.type != "BSDF_HAIR_PRINCIPLED": continue
        nd.model = "CHIANG"; [_set_in(nd, k, v) for k, v in params]
        if not _patch_mr(nd.inputs.get("Roughness"), *r_rng): _set_in(nd, "Roughness", 0.5 * (r_rng[0] + r_rng[1]))
        if not _patch_mr(nd.inputs.get("Melanin"), *m_rng): _set_in(nd, "Melanin", m_rng[0])
        if (s_t := nd.inputs.get("Tint")) is not None:
            if s_t.is_linked and s_t.links[0].from_node.type == "MIX": s_t.links[0].from_node.inputs[6].default_value = s_t.links[0].from_node.inputs[7].default_value = tint
            else: s_t.default_value = tint
        diff = nt.nodes.get("P12_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.name, diff.inputs["Color"].default_value = "P12_HairDiffFloor", diff_rgb
        if (mix_d := nt.nodes.get("P12_HairDiffMix")) is None:
            dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]; [nt.links.remove(lk) for lk in list(nd.outputs["BSDF"].links)]
            mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P12_HairDiffMix"
            [nt.links.new(a, b) for a, b in ((nd.outputs["BSDF"], mix_d.inputs[1]), (diff.outputs["BSDF"], mix_d.inputs[2])) + tuple((mix_d.outputs["Shader"], ds) for ds in dsts)]
        mix_d.inputs[0].default_value = diff_fac
        if role == "head" and nt.nodes.get("P12_HairRootFeather_Mix") is None:
            hinfo = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None) or nt.nodes.new("ShaderNodeHairInfo")
            mr, tr, mix_r = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
            mr.name, tr.name, mix_r.name, mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "P12_HairRootFeather_MR", "P12_HairRootFeather_Tr", "P12_HairRootFeather_Mix", "SMOOTHSTEP", True, 0.015, 0.115
            dsts = [lk.to_socket for lk in list(mix_d.outputs["Shader"].links)]; [nt.links.remove(lk) for lk in list(mix_d.outputs["Shader"].links)]
            [nt.links.new(a, b) for a, b in ((hinfo.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]), (tr.outputs["BSDF"], mix_r.inputs[1]), (mix_d.outputs["Shader"], mix_r.inputs[2])) + tuple((mix_r.outputs["Shader"], ds) for ds in dsts)]
        if role in ("lash", "brow"):
            for mnd in (m for m in nt.nodes if m.type == "OUTPUT_MATERIAL"): [nt.links.remove(lk) for lk in list(mnd.inputs["Surface"].links)]; nt.links.new(mix_d.outputs["Shader"], mnd.inputs["Surface"])
        cnt += 1
    return cnt

def polish_goyal_hair_curves(hair: Any, babyhair: Any = None, brows: Any = None, lashes: Any = None) -> dict[str, int]:
    """Smooth tapered sideburns (rad 0.18->0.05), soft feathered hairline, full 3D brows (1.24x) & 1.75x lashes."""
    st = {"hair_tapered": 0, "baby_tapered": 0, "brows": 0, "lashes": 0}
    for key, ob, bridge in (("hair_tapered", hair, True), ("baby_tapered", babyhair, False)):
        if ob is None or ob.type != "CURVES" or ob.get("_p12_hair_polished"): continue
        pos_d = ob.data.attributes["position"].data; buf = np.empty(len(pos_d) * 3, dtype=np.float32); pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3)
        n_c = len(ob.data.curves); offs = np.empty(n_c + 1, dtype=np.int32); ob.data.curve_offset_data.foreach_get("value", offs); lens = np.diff(offs); cid = np.repeat(np.arange(n_c, dtype=np.int32), lens)
        t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
        h_c, h_c2 = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32), (((np.sin(cid.astype(np.float64) * 93.989 + 19.191) * 24634.6345) % 1.0) - 0.5).astype(np.float32)
        r0, tip0 = pts[offs[:-1]][cid], pts[offs[1:] - 1][cid]
        w_sb = np.maximum(_ss_np(0.050, 0.062, np.abs(r0[:, 0])) * (1.0 - _ss_np(1.645, 1.670, r0[:, 2])) * _ss_np(0.032, 0.056, -r0[:, 1]), _ss_np(0.050, 0.062, np.abs(tip0[:, 0])) * (1.0 - _ss_np(1.645, 1.670, tip0[:, 2])) * _ss_np(0.032, 0.056, -tip0[:, 1]))
        if bridge:
            dx_p, r_pts = pts[:, 0] - _X_PART, pts[offs[:-1]][cid]
            pts[:, 0] += -(dx_p - h_c * 0.0085) * (np.maximum(_ss_np(-0.015, 0.008, pts[:, 1]) * (0.24 + 0.30 * _ss_np(1.640, 1.710, pts[:, 2])), 0.52 * _ss_np(1.700, 1.725, pts[:, 2]) * _ss_np(-0.032, -0.008, pts[:, 1])) * (1.0 - _ss_np(0.001, 0.018, np.abs(dx_p))))
            w_f = _ss_np(0.030, 0.074, -r_pts[:, 1]) * (1.0 - _ss_np(0.056, 0.074, np.abs(r_pts[:, 0]))) * (1.0 - _ss_np(0.0, 0.55, t_pt)); pts[:, 0] += (h_c * 0.0044) * w_f; pts[:, 2] += (h_c2 * 0.0090) * w_f; dv = pts - _HEAD_C
            pts -= (dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-5)) * (0.00050 * np.maximum(_ss_np(0.030, 0.074, -r_pts[:, 1]), _ss_np(0.054, 0.072, np.abs(r_pts[:, 0])) * (1.0 - _ss_np(1.640, 1.685, r_pts[:, 2])) * _ss_np(0.026, 0.055, -r_pts[:, 1])) * (1.0 - _ss_np(0.0, 0.25, t_pt)))[:, None]
        if np.any(w_sb > 1e-3): r_cur = pts[offs[:-1]][cid]; pts = r_cur + (pts - r_cur) * (1.0 - (1.0 - (0.50 + 0.24 * _ss_np(1.608, 1.658, r_cur[:, 2]) + 0.10 * h_c2)) * w_sb).astype(np.float32)[:, None]
        pts[:, 0] += 0.85 * np.maximum(0.0, (-pts[:, 0]) - 0.068) * (_ss_np(1.655, 1.665, pts[:, 2]) * (1.0 - _ss_np(1.715, 1.728, pts[:, 2])) * (1.0 - _ss_np(0.020, 0.055, pts[:, 1])) * _ss_np(0.25, 0.72, t_pt)); pos_d.foreach_set("vector", pts.astype(np.float32).ravel())
        if (rad_attr := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(rad_attr.data), dtype=np.float32); rad_attr.data.foreach_get("value", rad)
            w_tp = np.maximum(_ss_np(0.044, 0.080, -pts[:, 1]), _ss_np(0.054, 0.072, np.abs(pts[:, 0])) * (1.0 - _ss_np(1.640, 1.685, pts[:, 2])) * _ss_np(0.026, 0.055, -pts[:, 1])) * (1.0 - _ss_np(0.0, 0.50, t_pt))
            rad *= np.minimum(1.0 - (1.0 - (0.22 + 0.06 * h_c)) * w_tp, 1.0 - (1.0 - (0.18 * (1.0 - _ss_np(0.18, 0.88, t_pt)) + 0.05 * _ss_np(0.18, 0.88, t_pt))) * w_sb) * (0.94 if bridge else 1.0)
            rad_attr.data.foreach_set("value", rad.astype(np.float32)); st[key] = int(np.sum((w_tp > 1e-3) | (w_sb > 1e-3)))
        ob.data.update_tag(); ob["_p12_hair_polished"] = True
    for k, ob, sc_val, tag in (("brows", brows, 1.24, "_p12_brows_polished"), ("lashes", lashes, 1.75, "_p12_lash_thickened")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", (rad * np.float32(sc_val)).astype(np.float32)); ob.data.update_tag(); ob[tag] = True; st[k] = int(len(rad))
    return st

def apply_all_p12_hero_shaders(hero: dict[str, Any]) -> dict[str, Any]:
    """Apply all S3-12 QA4 hero shader, scalp cap, eye, skin, lip, espresso hair, 1.24x brow, collar & pajama fixes."""
    body, eyes, scalp_cap, tear_m = hero.get("body"), hero.get("eyes"), hero.get("scalp_cap"), list(hero.get("tear_meniscus") or ())
    hair, babyhair, brows, lashes, stubble = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "stubble"))
    for ob in [eyes, lashes, brows] + tear_m + [o for o in (hero.get("objects") or ()) if o and ("lash" in o.name.lower() or "brow" in o.name.lower())]:
        if ob is not None and hasattr(ob, "visible_shadow"): ob.visible_shadow = False
    head_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS] + [m for ob in (hair, babyhair) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    face_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_FACE_MATS] + [m for ob in (brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    h_cnt, f_cnt = sum(_patch_hair_mat(m, "baby" if "baby" in m.name.lower() else "head") for m in head_mats), sum(_patch_hair_mat(m, "lash" if "lash" in m.name.lower() else ("brow" if "brow" in m.name.lower() else "stubble")) for m in face_mats)
    if scalp_cap is not None and scalp_cap.type == "MESH" and (sa := scalp_cap.data.attributes.get("scalp_alpha")) is not None:
        n_v = len(scalp_cap.data.vertices); buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf); co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3)
        bm = bmesh.new(); bm.from_mesh(scalp_cap.data); fb = np.array([v.co[:] for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.026], dtype=np.float32); bm.free()
        if len(fb): buf = np.minimum(buf, (1.0 - (1.0 - _ss_np(-0.048, -0.026, co[:, 1])) * (1.0 - _ss_np(0.024, 0.042, np.linalg.norm(co[:, None, :] - fb[None, :, :], axis=2).min(axis=1)))).astype(np.float32))
        buf[co[:, 1] > 0.0] = 1.0; sa.data.foreach_set("value", buf); scalp_cap.data.update()
    sc_cnt = sum(1 for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])) if m and m.node_tree} for nd in m.node_tree.nodes if nd.type == "BSDF_PRINCIPLED" and ([_set_in(nd, k, v) for k, v in (("Base Color", (0.044, 0.032, 0.024, 1.0)), ("Specular IOR Level", 0.04), ("Coat Weight", 0.0), ("Roughness", 0.90))] or True))
    return {"eyes": patch_eye_sclera(eyes, tear_m), "skin": warm_grade_mpfb_skin(body), "wardrobe": apply_bedroom_wardrobe(hero), "wardrobe_geo": apply_hybrid_collar_and_wardrobe_geo(body, hero.get("shirt"), hero.get("undershirt"), hero.get("jeans"), hero.get("jeans_stitch"), rig=hero.get("rig")), "hair_mats": h_cnt, "facial_hair_mats": f_cnt, "scalp_mats": sc_cnt, "hair_curves": polish_goyal_hair_curves(hair, babyhair, brows, lashes)}
