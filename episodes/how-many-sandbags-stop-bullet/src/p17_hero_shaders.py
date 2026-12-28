"""p17_hero_shaders.py — S3-17 Hero Shaders: Jet-Black Pupils, Warm Skin, 2K Olive Cotton Overshirt & Groomed Hair (<= 350L)."""
from __future__ import annotations
from collections import deque; import math, os, sys; from pathlib import Path; from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Vector; from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, studio_rig_ik as rig_ik  # noqa: E402
PERM_HIDE_TOKENS, _NO_SHADOW_TOKENS = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt"), ("high-poly", "cornea", "meniscus", "lash", "brow")
_SCLERA_IVORY, _HENLEY_OLIVE, _X_PART, _HEAD_C = (0.95, 0.92, 0.89, 1.0), (0.052, 0.060, 0.048, 1.0), -0.036, np.array((0.0, -0.055, 1.655), dtype=np.float32)
_SHIRT_BF_DARK = (("Base Color", (0.038, 0.044, 0.034, 1.0)), ("Roughness", 0.92), ("Specular IOR Level", 0.04), ("Sheen Weight", 0.14), ("Coat Weight", 0.0), ("Emission Strength", 0.0))
_HAIR_HEAD_MATS, _HAIR_FACE_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"), ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_HAIR_SPECS = {
    "head": ((("IOR", 1.28), ("Coat", 0.0), ("Offset", 0.042), ("Radial Roughness", 0.55), ("Reflection", 0.34), ("Transmission", 0.16), ("Secondary Reflection", 0.26), ("Melanin Redness", 0.20), ("Random Roughness", 0.20), ("Random Color", 0.24)), (0.42, 0.50), (0.60, 0.76), (0.74, 0.52, 0.32, 1.0), (0.036, 0.020, 0.011, 1.0), 0.55),
    "baby": ((("IOR", 1.28), ("Coat", 0.0), ("Offset", 0.042), ("Radial Roughness", 0.55), ("Reflection", 0.34), ("Transmission", 0.16), ("Secondary Reflection", 0.26), ("Melanin Redness", 0.20), ("Random Roughness", 0.20), ("Random Color", 0.24)), (0.42, 0.50), (0.60, 0.76), (0.74, 0.52, 0.32, 1.0), (0.036, 0.020, 0.011, 1.0), 0.55),
    "brow": ((("IOR", 1.48), ("Coat", 0.08), ("Radial Roughness", 0.42), ("Melanin Redness", 0.12)), (0.32, 0.42), (0.68, 0.80), (0.94, 0.86, 0.78, 1.0), (0.022, 0.014, 0.010, 1.0), 0.30),
    "lash": ((("IOR", 1.48), ("Coat", 0.00), ("Radial Roughness", 0.42), ("Melanin Redness", 0.14)), (0.36, 0.44), (0.92, 0.98), (0.88, 0.82, 0.76, 1.0), (0.005, 0.003, 0.002, 1.0), 0.55),
    "stubble": ((("IOR", 1.48), ("Coat", 0.16), ("Radial Roughness", 0.42), ("Melanin Redness", 0.16)), (0.34, 0.44), (0.66, 0.78), (0.94, 0.86, 0.78, 1.0), (0.028, 0.018, 0.012, 1.0), 0.14),
}
_ss_f = lambda e0, e1, x: (t := max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0)))) * t * (3.0 - 2.0 * t)
_ss_np = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)
def _set_in(nd: Any, nm: str, val: Any) -> None:
    if (s := nd.inputs.get(nm) or next((i for i in nd.inputs if i.name == nm), None)) is not None and not s.is_linked: s.default_value = val
_set_many = lambda nd, pairs: [_set_in(nd, nm, val) for nm, val in pairs]
_links = lambda nt, pairs: [nt.links.new(a, b) for a, b in pairs]
def _unlink_set(nt: Any, nd: Any, nm: str, val: Any) -> bool:
    if (s := nd.inputs.get(nm)) is None: return False
    [nt.links.remove(lk) for lk in list(s.links)]; s.default_value = val; return True
def _patch_mr(sock: Any, tmin: float, tmax: float, seen: set[int] | None = None) -> int:
    seen = set() if seen is None else seen
    if sock is None or not sock.is_linked or (ptr := int((nd := sock.links[0].from_node).as_pointer())) in seen: return 0
    seen.add(ptr)
    if nd.type == "MAP_RANGE": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(tmin), float(tmax); return 1
    return sum(_patch_mr(i, tmin, tmax, seen) for i in nd.inputs if i.is_linked and i.name != "Factor") if nd.type in ("MIX", "MATH") else 0
def _hide_legacy_clay_assets(hero: dict[str, Any], col: Any = None) -> int:
    """Permanently hide legacy MPFB clay hair/brows/lashes & WhiteUndershirt so 32k groomed curves render cleanly."""
    rig, undershirt, hidden = hero.get("rig"), hero.get("undershirt"), 0
    pool = set(hero.get("objects") or ()) | set(bpy.data.objects) | (set(rig.children_recursive) if rig else set()) | (set(col.objects) if (col and hasattr(col, "objects")) else set())
    for ob in pool:
        if ob is not None and ob.type != "CURVES" and (ob == undershirt or any(t in ob.name.lower() for t in PERM_HIDE_TOKENS)):
            if ob.animation_data is not None: ob.animation_data_clear()
            ob.hide_render = ob.hide_viewport = True; hidden += 1
    return hidden
def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None) -> None:
    [nt.nodes.remove(old) for nm in ("P17_ScleraAO", "P17_ScleraAO_MR", "P17_ScleraAO_Mul", "P15_ScleraAO", "P15_ScleraAO_MR", "P15_ScleraAO_Mul", "P13_ScleraAO", "P13_ScleraAO_MR", "P13_ScleraAO_Mul") if (old := nt.nodes.get(nm)) is not None]
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix")); ao.name, mr.name, mul.name, ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value = "P17_ScleraAO", "P17_ScleraAO_MR", "P17_ScleraAO_Mul", 8, False, False, 0.036
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = True, 0.40, 1.0, "RGBA", "MULTIPLY", True, True, 1.0; [nt.links.remove(lk) for lk in list(dst_sock.links)]
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = _SCLERA_IVORY
    _links(nt, ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)))
def _splice_bump(nt: Any, norm_s: Any, pref: str, tc_obj: Any, sc: float, dist_w: float, b_str: float, b_dist: float, add_noise: bool = False) -> None:
    cur = norm_s
    while cur is not None and cur.is_linked and cur.links[0].from_node.name.startswith(pref): cur = cur.links[0].from_node.inputs.get("Normal")
    prev_n = cur.links[0].from_socket if (cur is not None and cur.is_linked) else None; [nt.nodes.remove(n) for n in [x for x in nt.nodes if x.name.startswith(pref)]]; [nt.links.remove(lk) for lk in list(norm_s.links)]
    tc, wv, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeBump")); tc.name, wv.name, bmp.name = f"{pref}TC", f"{pref}Wave", f"{pref}Bump"
    if tc_obj is not None: tc.object = tc_obj
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "BANDS", "DIAGONAL", sc, dist_w, 3.0, b_str, b_dist
    if add_noise:
        mp, ns, mx = (nt.nodes.new(k) for k in ("ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix")); mp.name, ns.name, mx.name, mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = f"{pref}Map", f"{pref}Noise", f"{pref}Mix", (1.6, 1.4, 0.9), (0.35, -0.25, 0.55)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, mx.data_type, mx.inputs[0].default_value = 12.0, 4.0, 0.55, "FLOAT", 0.45; _links(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wv.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (wv.outputs["Fac"], mx.inputs[2]), (ns.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"])))
    else: _links(nt, ((tc.outputs["Object"], wv.inputs["Vector"]), (wv.outputs["Fac"], bmp.inputs["Height"])))
    if prev_n is not None: nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], norm_s)
def warm_grade_mpfb_skin(body: Any) -> dict[str, int]:
    """V22 Warm Skin Grade (QA2): Gamma 1.22, HSV(0.495, 1.15, 0.72), Spec 0.26, SSS 0.28 (Random Walk Skin)."""
    st = {"skin": 0, "lips": 0}
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, nt = mat.name.lower(), mat.node_tree; gam, hsv = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None), nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
        if "lip" in low:
            if gam is not None: _set_in(gam, "Gamma", 1.22)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.08), ("Value", 0.64)))
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED":
                    _unlink_set(nt, nd, "Coat Weight", 0.0); _set_many(nd, (("Specular IOR Level", 0.20), ("Subsurface Weight", 0.26))); _unlink_set(nt, nd, "Subsurface Scale", 0.0045)
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.50, 0.60): _set_in(nd, "Roughness", 0.54)
                    st["lips"] += 1
                elif nd.name == "Hero_Lip_AO_Mix": _patch_mr(nd.inputs[0], 0.82, 1.0)
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            if gam is not None: _set_in(gam, "Gamma", 1.22)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.15), ("Value", 0.72)))
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket; nt.links.remove(nd.inputs["Base Color"].links[0]); g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation"); g2.inputs["Gamma"].default_value = 1.22; _set_many(h2, (("Hue", 0.495), ("Saturation", 1.15), ("Value", 0.72))); _links(nt, ((src_s, g2.inputs["Color"]), (g2.outputs["Color"], h2.inputs["Color"]), (h2.outputs["Color"], nd.inputs["Base Color"])))
                    _set_many(nd, (("IOR", 1.38), ("Specular IOR Level", 0.26), ("Sheen Weight", 0.05), ("Subsurface Weight", 0.28), ("Subsurface Radius", (1.0, 0.34, 0.19)))); _unlink_set(nt, nd, "Subsurface Scale", 0.0045)
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.42, 0.48): _set_in(nd, "Roughness", 0.44)
                    st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": _set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name in ("Hero_Bump_Pores", "Hero_Bump_Grain"): _set_many(nd, (("Strength", 0.36 if "Pores" in nd.name else 0.16), ("Distance", 0.00048 if "Pores" in nd.name else 0.00036)))
                elif nd.type == "MIX" and nd.name == "Hero_RootShadow_Tint" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.18, 0.14, 0.12, 1.0)
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked: orig = float(mat.get("_p17_rs_orig", nd.inputs[1].default_value)); mat["_p17_rs_orig"] = orig; nd.inputs[1].default_value = orig * 0.03
    return st
def patch_eyes_and_skin(body: Any, eyes: Any, tear_m: list[Any]) -> dict[str, int]:
    """Pure Jet-Black Pupils (Diffuse(0,0,0), Math=LESS_THAN, Spec=0, LW<=0.032, Clamp<=0.024) & warm skin."""
    st, eye_mats = {"eyes": 0}, {m for m in bpy.data.materials if m and m.node_tree and ("high-poly" in m.name.lower() or any(n.type == "GROUP" and n.inputs.get("EyeWhiteColor") for n in m.node_tree.nodes))}
    if eyes is not None and getattr(eyes, "data", None) is not None:
        if hasattr(eyes, "visible_shadow"): eyes.visible_shadow = False
        eye_mats.update(m for m in eyes.data.materials if m and m.node_tree)
    for mat in eye_mats:
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
            if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked: ew.default_value = _SCLERA_IVORY; st["eyes"] += 1
            _set_many(nd, (("PupilSize", 0.38), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.088, 0.038, 0.009, 1.0)), ("IrisMinorColor", (0.024, 0.010, 0.002, 1.0)), ("IrisSection4Color", (0.002, 0.001, 0.001, 1.0)), ("Clearcoat", 0.0))); ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree; [gnt.nodes.remove(n) for n in list(gnt.nodes) if n.name.startswith(("P17_JetBlackPupil_", "P15_JetBlackPupil_", "P14_JetBlackPupil_", "P13_JetBlackPupil_", "P12_JetBlackPupil_", "V21_JetBlackPupil_"))]
                for gn in (n for n in gnt.nodes if n.type == "BSDF_PRINCIPLED"): _unlink_set(gnt, gn, "Specular IOR Level", 0.0); _unlink_set(gnt, gn, "Coat Weight", 0.0); _unlink_set(gnt, gn, "Emission Strength", 0.0)
                if (pm_nd := gnt.nodes.get("Math")) is not None and pm_nd.type == "MATH": pm_nd.operation = "LESS_THAN"
                p_mask, ib, lmix = (pm_nd.outputs["Value"] if pm_nd is not None else (fs.links[0].from_socket if (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked else None)), gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_mask is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader"); blk.name, pmix.name, blk.inputs["Color"].default_value = "P17_JetBlackPupil_BSDF", "P17_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0); [gnt.links.remove(lk) for lk in list(lmix.inputs[2].links)]
                    _links(gnt, ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2]))); st["eyes"] += 1
                if (omix := gnt.nodes.get("Hero_Cornea_OMix")) is not None:
                    oc = gnt.nodes.get("P17_CorneaClamp") or gnt.nodes.get("P15_CorneaClamp") or gnt.nodes.get("P13_CorneaClamp"); src_s = oc.inputs["Value"].links[0].from_socket if (oc and oc.inputs["Value"].is_linked) else (omix.inputs[0].links[0].from_socket if omix.inputs[0].is_linked else None)
                    oc = oc or gnt.nodes.new("ShaderNodeClamp"); oc.name, oc.inputs["Min"].default_value, oc.inputs["Max"].default_value = "P17_CorneaClamp", 0.004, 0.036
                    if src_s is not None: [gnt.links.remove(lk) for lk in list(oc.inputs["Value"].links) + list(omix.inputs[0].links)]; _links(gnt, ((src_s, oc.inputs["Value"]), (oc.outputs["Result"], omix.inputs[0])))
                for nm, k, v in (("Hero_Cornea_LW", "Blend", 0.044), ("Hero_Cornea_Fr", "IOR", 1.040), ("Hero_Cornea_Gl", "Color", (1.0, 1.0, 1.0, 1.0)), ("Hero_Cornea_Gl", "Roughness", 0.003)):
                    if (gn := gnt.nodes.get(nm)) is not None: _set_in(gn, k, v)
                if (col_m := gnt.nodes.get("Hero_Iris_Collarette_Mix")) is not None and not col_m.inputs[7].is_linked: col_m.inputs[7].default_value = (0.22, 0.105, 0.020, 1.0)
                if (m12 := gnt.nodes.get("Math.012")) is not None and not m12.inputs[1].is_linked: m12.inputs[1].default_value = 0.58
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: _patch_mr(lm.inputs[0], 0.0, 0.84)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _wire_sclera_ao(gnt, c2, sc.outputs[2]); ao_wired = True
            if not ao_wired and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P17_ScleraAO_Mul"): _wire_sclera_ao(mat.node_tree, ew, None)
    for tm in (o for o in tear_m if o is not None and getattr(o, "data", None) is not None):
        if hasattr(tm, "visible_shadow"): tm.visible_shadow = False
        for nd in (n for m in set(tm.data.materials) if m and m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Coat Weight", 0.0), ("Specular IOR Level", 0.12), ("Roughness", 0.010)))
    st.update(warm_grade_mpfb_skin(body)); return st
def _resolve_weave_norm() -> Any | None:
    if (im := next((i for i in bpy.data.images if i.name.lower() == "denim_fabric_nor_gl_2k.jpg"), None)) is not None: return im
    p = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))) / "textures_ph/denim_fabric_2k/denim_fabric_nor_gl_2k.jpg"
    if not p.is_file():
        try: p = Path(cc0_assets.fetch_polyhaven_pbr("denim_fabric", res="2k").get("normal") or "")
        except Exception: pass
    return bpy.data.images.load(str(p), check_existing=True) if p.is_file() else next((i for i in bpy.data.images if any(k in i.name.lower() for k in ("denim_fabric_06_nor_gl", "fabric030_2k-jpg_normalgl"))), None)
def _rebuild_henley_mat(mat: Any, shirt: Any) -> None:
    """Matte 2K olive woven cotton overshirt: denim_fabric_nor_gl_2k (Scale=18, NormalMap=2.0), Rough=0.94, Spec=0.06."""
    nt, imgs, weave_norm = mat.node_tree, {}, _resolve_weave_norm()
    for im in [nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image] + [i for i in bpy.data.images if "fabric030" in i.name.lower()]:
        for k, tk in (("color", "_color"), ("ao", "ambientocclusion")):
            if k not in imgs and tk in im.name.lower(): imgs[k] = im
    nt.nodes.clear(); n = nt.nodes.new; out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (18.0, 18.0, 18.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(im: Any | None, nc: bool) -> Any | None:
        if im is None: return None
        tx = n("ShaderNodeTexImage"); tx.image, tx.image.colorspace_settings.name = im, "Non-Color" if nc else "sRGB"; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    col_s: Any = None
    if (c_s := _img(imgs.get("color"), False)) is not None: hsv, mx = n("ShaderNodeHueSaturation"), n("ShaderNodeMix"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value, mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = 0.14, 1.18, "RGBA", "MULTIPLY", True, 1.0, _HENLEY_OLIVE; _links(nt, ((c_s, hsv.inputs["Color"]), (hsv.outputs["Color"], mx.inputs[6]))); col_s = mx.outputs[2]
    if col_s is not None and (ao_s := _img(imgs.get("ao"), True)) is not None: ma = n("ShaderNodeMix"); ma.data_type, ma.blend_type, ma.clamp_factor, ma.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.46; _links(nt, ((col_s, ma.inputs[6]), (ao_s, ma.inputs[7]))); col_s = ma.outputs[2]
    fao, fmr, fmx = n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMapRange"), n("ShaderNodeMix"); fao.samples, fao.inputs["Distance"].default_value, fmr.clamp, fmr.inputs["To Min"].default_value, fmr.inputs["To Max"].default_value, fmx.data_type, fmx.blend_type, fmx.clamp_factor, fmx.clamp_result, fmx.inputs[0].default_value = 8, 0.065, True, 0.56, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    if col_s is not None: nt.links.new(col_s, fmx.inputs[6])
    else: fmx.inputs[6].default_value = _HENLEY_OLIVE
    _links(nt, ((fao.outputs["AO"], fmr.inputs["Value"]), (fmr.outputs["Result"], fmx.inputs[7]), (fmx.outputs[2], bsdf.inputs["Base Color"])))
    if (nm_s := _img(weave_norm, True)) is not None: nmp = n("ShaderNodeNormalMap"); nmp.name, nmp.inputs["Strength"].default_value = "P17_WovenCotton_Norm", 1.25; _links(nt, ((nm_s, nmp.inputs["Color"]), (nmp.outputs["Normal"], bsdf.inputs["Normal"])))
    _splice_bump(nt, bsdf.inputs["Normal"], "P17_HenleyFold_", shirt, 7.6, 4.2, 0.14, 0.0012, True); _set_many(bsdf, (("Roughness", 0.86), ("Specular IOR Level", 0.08), ("Coat Weight", 0.0), ("Sheen Weight", 0.35), ("Sheen Roughness", 0.72), ("Sheen Tint", (0.30, 0.34, 0.28, 1.0))))
    geo, bf, mx_sh = n("ShaderNodeNewGeometry"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeMixShader"); _set_many(bf, _SHIRT_BF_DARK); _links(nt, ((geo.outputs["Backfacing"], mx_sh.inputs[0]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (bf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])))
def _patch_hair_mat(mat: Any, role: str) -> int:
    """S3-01 CHIANG dark-espresso melanin + HairInfo.Random breakup + DiffFloor + HairRootFeather_Mix."""
    nt, cnt = mat.node_tree, 0; params, r_rng, m_rng, tint, diff_rgb, diff_fac = _HAIR_SPECS[role]
    hi = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None) or nt.nodes.new("ShaderNodeHairInfo")
    for nd in nt.nodes:
        if nd.type != "BSDF_HAIR_PRINCIPLED": continue
        nd.model = "CHIANG"; _set_many(nd, params)
        for sock_nm, rng, mr_nm in (("Roughness", r_rng, "P17_HairRandR"), ("Melanin", m_rng, "P17_HairRandM")):
            if not _patch_mr(nd.inputs.get(sock_nm), *rng):
                [nt.links.remove(lk) for lk in list(nd.inputs[sock_nm].links)]
                mr = nt.nodes.get(mr_nm) or nt.nodes.new("ShaderNodeMapRange"); mr.name, mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = mr_nm, True, rng[0], rng[1]
                _links(nt, ((hi.outputs["Random"], mr.inputs["Value"]), (mr.outputs["Result"], nd.inputs[sock_nm])))
        if (s_t := nd.inputs.get("Tint")) is not None:
            if s_t.is_linked and s_t.links[0].from_node.type == "MIX": s_t.links[0].from_node.inputs[6].default_value = s_t.links[0].from_node.inputs[7].default_value = tint
            else: s_t.default_value = tint
        if role in ("head", "baby"):
            if (old_d := nt.nodes.get("P17_HairDiffFloor")) is not None and old_d.type != "BSDF_PRINCIPLED": nt.nodes.remove(old_d)
            diff = nt.nodes.get("P17_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfPrincipled"); diff.name = "P17_HairDiffFloor"
            cm = nt.nodes.get("P17_HairStrandCol") or nt.nodes.new("ShaderNodeMix"); cm.name, cm.data_type, cm.inputs[6].default_value, cm.inputs[7].default_value = "P17_HairStrandCol", "RGBA", (0.028, 0.015, 0.008, 1.0), (0.044, 0.025, 0.014, 1.0); diff.inputs["Base Color"].default_value = diff_rgb; _links(nt, ((hi.outputs["Random"], cm.inputs[0]), (cm.outputs[2], diff.inputs["Base Color"])))
            _set_many(diff, (("Roughness", 0.52), ("Specular IOR Level", 0.14), ("Anisotropic", 0.55), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
            if nt.nodes.get("P17_HairAnisoBump") is None:
                tc, mp, ns, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump")); tc.name, mp.name, ns.name, bmp.name = "P17_HairAnisoTC", "P17_HairAnisoMap", "P17_HairAnisoNoise", "P17_HairAnisoBump"; mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (72.0, 72.0, 10.0), 5.5, 6.0, 0.62, 0.24, 0.0008; _links(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], diff.inputs["Normal"])))
        else: diff = nt.nodes.get("P17_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.name, diff.inputs["Color"].default_value = "P17_HairDiffFloor", diff_rgb
        if (mix_d := nt.nodes.get("P17_HairDiffMix")) is None:
            dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]; [nt.links.remove(lk) for lk in list(nd.outputs["BSDF"].links)]
            mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P17_HairDiffMix"
            _links(nt, ((nd.outputs["BSDF"], mix_d.inputs[1]), (diff.outputs["BSDF"], mix_d.inputs[2])) + tuple((mix_d.outputs["Shader"], ds) for ds in dsts))
        else: _links(nt, ((diff.outputs["BSDF"], mix_d.inputs[2]),))
        mix_d.inputs[0].default_value = diff_fac
        if role == "head" and nt.nodes.get("P17_HairRootFeather_Mix") is None:
            mr, tr, mix_r = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
            mr.name, tr.name, mix_r.name, mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "P17_HairRootFeather_MR", "P17_HairRootFeather_Tr", "P17_HairRootFeather_Mix", "SMOOTHSTEP", True, 0.015, 0.115
            dsts = [lk.to_socket for lk in list(mix_d.outputs["Shader"].links)]; [nt.links.remove(lk) for lk in list(mix_d.outputs["Shader"].links)]
            _links(nt, ((hi.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]), (tr.outputs["BSDF"], mix_r.inputs[1]), (mix_d.outputs["Shader"], mix_r.inputs[2])) + tuple((mix_r.outputs["Shader"], ds) for ds in dsts))
        if role in ("lash", "brow"):
            for mnd in (m for m in nt.nodes if m.type == "OUTPUT_MATERIAL"): [nt.links.remove(lk) for lk in list(mnd.inputs["Surface"].links)]; nt.links.new(mix_d.outputs["Shader"], mnd.inputs["Surface"])
        cnt += 1
    return cnt
def _polish_hair_and_scalp(hair: Any, babyhair: Any, brows: Any, lashes: Any, scalp_cap: Any) -> int:
    """Bridge scalp part, feather hairline, 1.35x strand-breakup curves, taper sideburns & matte dark scalp cap."""
    extra_c = [o for o in bpy.data.objects if o.type == "CURVES" and o not in (hair, babyhair, brows, lashes) and "hair" in o.name.lower() and not any(k in o.name.lower() for k in ("brow", "lash", "stubble"))]
    for ob, bridge in [(hair, True), (babyhair, False)] + [(o, True) for o in extra_c]:
        if ob is None or ob.type != "CURVES" or ob.get("_p17_hair_v1"): continue
        pos_d = ob.data.attributes["position"].data; buf = np.empty(len(pos_d) * 3, dtype=np.float32); pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3)
        n_c = len(ob.data.curves); offs = np.empty(n_c + 1, dtype=np.int32); ob.data.curve_offset_data.foreach_get("value", offs); lens = np.diff(offs); cid = np.repeat(np.arange(n_c, dtype=np.int32), lens)
        t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
        h_c, h_c2 = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32), (((np.sin(cid.astype(np.float64) * 93.989 + 19.191) * 24634.6345) % 1.0) - 0.5).astype(np.float32)
        r0, tip0 = pts[offs[:-1]][cid], pts[offs[1:] - 1][cid]
        w_sb = np.maximum(_ss_np(0.052, 0.064, np.abs(r0[:, 0])) * (1.0 - _ss_np(1.630, 1.658, r0[:, 2])) * _ss_np(0.034, 0.058, -r0[:, 1]), _ss_np(0.052, 0.064, np.abs(tip0[:, 0])) * (1.0 - _ss_np(1.630, 1.658, tip0[:, 2])) * _ss_np(0.034, 0.058, -tip0[:, 1]))
        w_tmp = _ss_np(0.044, 0.062, np.abs(r0[:, 0])) * _ss_np(1.622, 1.650, r0[:, 2]) * (1.0 - _ss_np(1.690, 1.720, r0[:, 2])) * _ss_np(0.008, 0.046, -r0[:, 1])
        if bridge:
            dx_p = pts[:, 0] - _X_PART
            pts[:, 0] += -(dx_p - h_c * 0.0085) * (np.maximum(_ss_np(-0.025, 0.008, pts[:, 1]) * (0.30 + 0.34 * _ss_np(1.640, 1.710, pts[:, 2])), 0.60 * _ss_np(1.695, 1.725, pts[:, 2]) * _ss_np(-0.036, -0.008, pts[:, 1])) * (1.0 - _ss_np(0.001, 0.020, np.abs(dx_p))))
            w_f = _ss_np(0.030, 0.074, -r0[:, 1]) * (1.0 - _ss_np(0.056, 0.074, np.abs(r0[:, 0]))) * (1.0 - _ss_np(0.0, 0.55, t_pt))
            pts[:, 0] += (h_c * 0.0044) * w_f; pts[:, 2] = np.minimum(pts[:, 2] + (h_c2 * 0.0090) * w_f, np.float32(1.7695)); dv = pts - _HEAD_C
            pts -= (dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-5)) * (0.00050 * np.maximum(_ss_np(0.030, 0.074, -r0[:, 1]), w_tmp) * (1.0 - _ss_np(0.0, 0.25, t_pt)))[:, None]
        w_str = _ss_np(0.22, 0.95, t_pt) * (1.0 - w_sb); pts[:, 0] += (h_c * 0.0024) * w_str; pts[:, 2] = np.minimum(pts[:, 2] + (h_c2 * 0.0018) * w_str, np.float32(1.772))
        if np.any(w_sb > 1e-3): r_cur = pts[offs[:-1]][cid]; pts = r_cur + (pts - r_cur) * (1.0 - (1.0 - (0.60 + 0.22 * _ss_np(1.608, 1.652, r_cur[:, 2]) + 0.08 * h_c2)) * w_sb).astype(np.float32)[:, None]
        pos_d.foreach_set("vector", pts.astype(np.float32).ravel())
        if (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad)
            w_tp = np.maximum(_ss_np(0.044, 0.080, -pts[:, 1]), _ss_np(0.054, 0.072, np.abs(pts[:, 0])) * (1.0 - _ss_np(1.640, 1.685, pts[:, 2])) * _ss_np(0.026, 0.055, -pts[:, 1])) * (1.0 - _ss_np(0.0, 0.50, t_pt))
            rad *= (1.35 + 0.32 * h_c).astype(np.float32) * np.minimum(1.0 - (1.0 - (0.22 + 0.06 * h_c)) * w_tp, 1.0 - (1.0 - (0.18 * (1.0 - _ss_np(0.18, 0.88, t_pt)) + 0.05 * _ss_np(0.18, 0.88, t_pt))) * w_sb)
            ra.data.foreach_set("value", rad.astype(np.float32))
        ob.data.update_tag(); ob["_p17_hair_v1"] = True
    for ob, sc_val, tag in ((brows, 1.24, "_p17_brow_sc"), (lashes, 1.75, "_p17_lash_sc")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", (rad * np.float32(sc_val)).astype(np.float32)); ob.data.update_tag(); ob[tag] = True
    if scalp_cap is not None and scalp_cap.type == "MESH" and (sa := scalp_cap.data.attributes.get("scalp_alpha")) is not None:
        n_v = len(scalp_cap.data.vertices); buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf)
        co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3)
        bm = bmesh.new(); bm.from_mesh(scalp_cap.data); fb = np.array([v.co[:] for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.026], dtype=np.float32); bm.free()
        if len(fb): buf = np.minimum(buf, (1.0 - (1.0 - _ss_np(-0.048, -0.026, co[:, 1])) * (1.0 - _ss_np(0.024, 0.042, np.linalg.norm(co[:, None, :] - fb[None, :, :], axis=2).min(axis=1)))).astype(np.float32))
        buf[co[:, 1] > 0.0] = 1.0; sa.data.foreach_set("value", buf); scalp_cap.data.update()
    for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])) if m and m.node_tree}:
        for nd in (n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Base Color", (0.022, 0.012, 0.007, 1.0)), ("Specular IOR Level", 0.06), ("Coat Weight", 0.0), ("Roughness", 0.88)))
    return 1
def _conform_left_collar(bm: Any, body: Any) -> None:
    """Conform lifted viewer-left collar-stand/seam verts (x<0, y~neck, z>1.44) flush (+1.5..+2.5mm) onto body trapezius."""
    if body is None or body.type != "MESH": return
    togs = [(m, m.show_viewport) for m in body.modifiers if m.type == "ARMATURE" or (m.type == "MASK" and "hide helpers" not in m.name.lower())]; [setattr(m, "show_viewport", False) for m, _ in togs]
    bpy.context.view_layer.update(); eb = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); mb = eb.to_mesh()
    bvh = BVHTree.FromPolygons([v.co.copy() for v in mb.vertices], [list(p.vertices) for p in mb.polygons], all_triangles=False); eb.to_mesh_clear(); [setattr(m, "show_viewport", sv) for m, sv in togs]
    bpy.context.view_layer.update(); bm.verts.ensure_lookup_table(); b_dist = {v.index: 0 for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.z > 1.43 and abs(v.co.x) < 0.12}; q = deque(bm.verts[i] for i in b_dist)
    while q:
        cur = q.popleft(); d = b_dist[cur.index]
        for e in (cur.link_edges if d < 18 else ()):
            if (ov := e.other_vert(cur)).index not in b_dist: b_dist[ov.index] = d + 1; q.append(ov)
    for v in bm.verts:
        x0, y0, z0, hop = float(v.co.x), float(v.co.y), float(v.co.z), b_dist.get(v.index, 99)
        if x0 > 0.015 or x0 < -0.145 or y0 < -0.040 or z0 < 1.445 or hop > 16: continue
        wx = (1.0 - _ss_f(-0.022, 0.012, x0)) * _ss_f(-0.142, -0.095, x0)
        if (w := wx * _ss_f(-0.036, -0.008, y0) * _ss_f(1.446, 1.476, z0)) <= 1e-4: continue
        hit, nrm, _, _ = bvh.find_nearest(Vector((x0, y0, z0 - 0.0108 * wx * _ss_f(-0.012, 0.014, y0) * _ss_f(1.480, 1.504, z0) * (1.0 - _ss_f(10.0, 14.0, float(hop))))))
        if hit is None: continue
        base_sd, t_yk = 0.00175 + 0.00065 * (1.0 - _ss_f(-0.018, 0.002, y0)), _ss_f(11.0, 16.0, float(hop))
        tgt_sd, w_eff = (base_sd + 0.0011 * (1.0 - hop / 4.0), w * (0.82 + 0.18 * (hop / 3.0))) if hop <= 3 else ((base_sd, w) if hop <= 11 else (base_sd * (1.0 - t_yk) + 0.0055 * t_yk, w * (1.0 - 0.72 * t_yk)))
        if (sd := float((v.co - hit).dot(nrm))) > tgt_sd: v.co = v.co.lerp(hit + nrm * tgt_sd, w_eff)
        elif sd < base_sd + 0.0003 and hop <= 11: v.co = v.co.lerp(hit + nrm * (base_sd + 0.0004), wx * _ss_f(1.446, 1.476, z0))
    if (sm := [v for v in bm.verts if -0.132 < v.co.x < 0.010 and v.co.y > -0.036 and v.co.z > 1.450 and b_dist.get(v.index, 99) <= 14]):
        for fac, do_max in ((0.35, True), (0.18, False)):
            bmesh.ops.smooth_vert(bm, verts=sm, factor=fac, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            for v in sm:
                x0, y0, z0, hop = float(v.co.x), float(v.co.y), float(v.co.z), b_dist.get(v.index, 99); hit, nrm, _, _ = bvh.find_nearest(v.co)
                if hit is None: continue
                sd, ff = float((v.co - hit).dot(nrm)), 1.0 - _ss_f(-0.018, 0.002, y0)
                min_sd, max_sd = (0.0025 if hop <= 2 else (0.0020 if hop <= 4 else 0.00175)) + 0.00065 * ff, (0.0033 if hop <= 2 else (0.00195 if hop <= 10 else (0.0021 if hop == 11 else 0.0040)))
                if sd < min_sd: v.co = hit + nrm * min_sd
                elif do_max and sd > max_sd and (wc := (1.0 - _ss_f(-0.024, 0.008, x0)) * _ss_f(-0.128, -0.095, x0) * _ss_f(-0.032, -0.008, y0) * _ss_f(1.455, 1.478, z0)) > 1e-4: v.co = v.co.lerp(hit + nrm * max_sd, wc)
def _sculpt_slim_overshirt_and_waist(hero: dict[str, Any], shirt: Any, jeans: Any, jst: Any) -> None:
    """Natural slim sleeves, collar clearance & zero waistband sliver beneath hem."""
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p17_collar_v1"):
        bm, rig = bmesh.new(), hero.get("rig"); bm.from_mesh(shirt.data); _pt = lambda bn, fb: np.array(rig.data.bones[bn].head_local[:], dtype=np.float64) if (rig and bn in rig.data.bones) else np.array(fb, dtype=np.float64)
        segs = [(sgn, _pt(f"upperarm01.{s}", (sgn * 0.1875, -0.0198, 1.4035)), _pt(f"lowerarm01.{s}", (sgn * 0.3547, -0.0198, 1.2130)), _pt(f"wrist.{s}", (sgn * 0.4859, -0.2049, 1.0884))) for sgn, s in ((1.0, "L"), (-1.0, "R"))]
        for v in bm.verts:
            x0, y0, z0, ax0 = float(v.co.x), float(v.co.y), float(v.co.z), abs(float(v.co.x))
            if z0 < 1.430 and ax0 < 0.240 and (rh := math.hypot(x0, y0 + 0.015)) > 0.05:
                ang, w_hm, w_pkt = math.atan2(y0 + 0.015, x0), 1.0 - _ss_f(0.910, 1.100, z0), (_ss_f(0.06, 0.13, ax0) if (y0 < -0.095 and z0 > 1.04) else 1.0)
                w_tor = _ss_f(0.920, 1.040, z0) * (1.0 - _ss_f(1.365, 1.430, z0)) * (1.0 - _ss_f(0.185, 0.235, ax0)); w_rib = w_tor * (0.45 + 0.55 * w_pkt)
                dr = w_hm * (0.0125 + 0.0040 * math.sin(ang * 4.0 + 0.5) + 0.0028 * math.cos(ang * 7.0 - 0.9)) + w_tor * (0.0038 * w_pkt) + w_rib * (0.0040 * math.sin(z0 * 38.0 + ax0 * 16.0 + y0 * 5.0) + 0.0026 * math.cos(z0 * 64.0 - x0 * 20.0 + 1.1))
                v.co.x += (x0 / rh) * dr; v.co.y += ((y0 + 0.015) / rh) * dr; v.co.z -= w_hm * (0.0110 + 0.0038 * math.cos(ang * 4.0 + 0.5))
            if z0 > 1.415 and ax0 < 0.145 and (w_col := _ss_f(1.415, 1.456, z0) * (1.0 - _ss_f(0.105, 0.145, ax0))) > 1e-4:
                w_bk, w_hug = _ss_f(-0.012, 0.014, y0), _ss_f(1.455, 1.488, z0) * _ss_f(-0.050, -0.012, y0) * (1.0 - _ss_f(0.118, 0.142, ax0))
                z_cap = 1.496 * (1.0 - w_bk) + 1.504 * w_bk + (0.003 if x0 < 0.0 else 0.0) - 0.007 * _ss_f(0.068, 0.112, ax0)
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.24 * (1.0 - w_bk) + 0.16 * w_bk)
                if y0 > -0.060 and (dy := y0 + 0.005) > -0.055:
                    t_z = _ss_f(1.460, 1.505, float(v.co.z)); er = math.hypot(x0 / ((0.086 if x0 < 0.0 else 0.084) - 0.008 * t_z), dy / (0.066 - 0.009 * t_z))
                    if er > 1.0 and w_hug > 1e-4: sc = 1.0 - (1.0 - 1.0 / er) * w_hug * (0.22 if x0 < 0.0 else 0.28); v.co.x, v.co.y = x0 * sc, -0.005 + dy * sc
                    elif 1e-5 < er < 1.0: sc = 1.0 + (1.0 / er - 1.0) * w_col * _ss_f(-0.060, -0.020, y0); v.co.x, v.co.y = x0 * sc, -0.005 + dy * sc
            if ax0 >= 0.190:
                sgn = 1.0 if x0 >= 0.0 else -1.0; _, ua, el, wr = segs[0] if sgn > 0.0 else segs[1]; p, ab1, ab2 = np.array((x0, y0, z0)), el - ua, wr - el
                t1, t2 = float(np.clip(np.dot(p - ua, ab1) / max(1e-8, float(np.dot(ab1, ab1))), 0.0, 1.0)), float(np.clip(np.dot(p - el, ab2) / max(1e-8, float(np.dot(ab2, ab2))), 0.0, 1.0))
                d1, d2 = p - (ua + t1 * ab1), p - (el + t2 * ab2); r1, r2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2)); r, d, ta = (r1, d1, t1 * 0.5) if r1 <= r2 else (r2, d2, 0.5 + t2 * 0.5)
                if 1e-4 < r <= 0.125 and (ws := _ss_f(0.190, 0.240, ax0) * (1.0 - _ss_f(0.105, 0.125, r))) > 1e-4:
                    rd, w_cuff = d / r, _ss_f(0.84, 0.99, ta); w_ease = ws * (1.0 - w_cuff); w_fld = w_ease * _ss_f(0.12, 0.22, ta) * (1.0 - _ss_f(0.76, 0.86, ta)); w_elb = math.exp(-((ta - 0.50) / 0.16) ** 2) * (0.55 + 0.45 * max(0.0, -float(rd[1])))
                    ls = 0.0018 * w_ease + w_ease * w_elb * (0.0030 * math.sin(ta * 50.0 + float(rd[1]) * 3.0 + 0.4 * sgn) + 0.0014 * math.cos(ta * 84.0 - float(rd[2]) * 3.2)) + 0.0015 * w_fld * (0.55 * math.sin(ta * 28.0 + float(rd[2]) * 3.4 + 0.6 * sgn) + 0.30 * math.cos(ta * 46.0 - float(rd[1]) * 4.2)) + min(0.0012, 0.031 - r) * ws * w_cuff
                    v.co.x += float(rd[0] * ls); v.co.y += float(rd[1] * ls); v.co.z += float(rd[2] * ls - 0.0016 * w_ease * max(0.0, -float(rd[2])))
        if (sv := [v for v in bm.verts if v.co.z > 1.425 and abs(v.co.x) < 0.105 and math.hypot(v.co.x, v.co.y + 0.008) < 0.115]): bmesh.ops.smooth_vert(bm, verts=sv, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        _conform_left_collar(bm, hero.get("body")); bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p17_collar_v1"] = True
    for ob_w, is_j in ((jeans, True), (jst, False)):
        if ob_w is None or ob_w.type != "MESH" or ob_w.get("_p17_waist_v1"): continue
        bm = bmesh.new(); bm.from_mesh(ob_w.data); bm.verts.ensure_lookup_table()
        if is_j:
            vis, comps = set(), []
            for v in bm.verts:
                if v.index in vis: continue
                q, comp = deque([v]), []; vis.add(v.index)
                while q:
                    cur = q.popleft(); comp.append(cur)
                    for e in cur.link_edges:
                        if (ov := e.other_vert(cur)).index not in vis: vis.add(ov.index); q.append(ov)
                comps.append(comp)
            if (td := [u for c in sorted(comps, key=len, reverse=True)[1:] if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]): bmesh.ops.delete(bm, geom=td, context="VERTS")
        for v in bm.verts:
            if v.co.z > 0.835 and (rj := math.hypot(float(v.co.x), float(v.co.y) + 0.015)) > 0.06: tk = (0.012 + 0.010 * _ss_f(0.875, 0.945, float(v.co.z))) * _ss_f(0.835, 0.905, float(v.co.z)); v.co.x -= (float(v.co.x) / rj) * tk; v.co.y -= ((float(v.co.y) + 0.015) / rj) * tk
        bm.normal_update(); bm.to_mesh(ob_w.data); bm.free(); ob_w.data.update(); ob_w["_p17_waist_v1"] = True
def patch_wardrobe_and_hair(hero: dict[str, Any]) -> dict[str, Any]:
    """Matte 2K olive woven cotton overshirt (slim sleeves, zero waistband sliver) & proven groomed hair."""
    body, shirt, pockets, jeans, jst = (hero.get(k) for k in ("body", "shirt", "pockets", "jeans", "jeans_stitch")); hair, babyhair, brows, lashes, stubble, scalp_cap = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap"))
    if hair is None: hair = bpy.data.objects.get("GoyalHero_HairCurves") or bpy.data.objects.get("Hero_Goyal_Hair_Curves")
    [setattr(ob, "visible_shadow", False) for ob in [hero.get("eyes"), lashes, brows] + list(hero.get("tear_meniscus") or ()) + [o for o in (hero.get("objects") or ()) if o and any(t in o.name.lower() for t in _NO_SHADOW_TOKENS)] if ob is not None and hasattr(ob, "visible_shadow")]
    for sh_m in {m for m in (bpy.data.materials.get("Mat_Goyal_Mahogany_Overshirt"), shirt.data.materials[0] if (shirt and getattr(shirt, "data", None) and len(shirt.data.materials) >= 1) else None) if m and m.node_tree}: _rebuild_henley_mat(sh_m, shirt)
    [setattr(am, "use_deform_preserve_volume", True) for cl_o in (shirt, pockets) if cl_o is not None for am in cl_o.modifiers if am.type == "ARMATURE"]
    if shirt is not None and getattr(shirt, "data", None) is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None:
        sol.use_rim, sol.use_rim_only, sol.use_even_offset, sol.thickness, sol.offset = True, True, False, 0.0024, 0.0; rm = bpy.data.materials.get("Mat_P17_CollarRim_Dark") or bpy.data.materials.new("Mat_P17_CollarRim_Dark"); rm.use_nodes = True; rnt = rm.node_tree; rnt.nodes.clear(); ro, rb = rnt.nodes.new("ShaderNodeOutputMaterial"), rnt.nodes.new("ShaderNodeBsdfPrincipled"); _set_many(rb, _SHIRT_BF_DARK); rnt.links.new(rb.outputs["BSDF"], ro.inputs["Surface"])
        if shirt.data.materials.find(rm.name) < 0: shirt.data.materials.append(rm)
        if hasattr(sol, "material_offset_rim"): sol.material_offset_rim = shirt.data.materials.find(rm.name)
    for nd in (n for m in (pockets.data.materials if pockets and pockets.data else ()) if m and m.node_tree and ("topstitch" in m.name.lower() or "button" in m.name.lower()) for n in m.node_tree.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and not n.inputs[6].is_linked and not n.inputs[7].is_linked): nd.inputs[6].default_value, nd.inputs[7].default_value = (0.045, 0.052, 0.042, 1.0), (0.088, 0.098, 0.080, 1.0)
    for jm in {m for m in ([bpy.data.materials.get("Mat_Goyal_RawIndigo_Jeans")] + (list(jeans.data.materials) if jeans and jeans.data else [])) if m and m.node_tree}:
        if (jb := next((n for n in jm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            jnt = jm.node_tree; _unlink_set(jnt, jb, "Roughness", 0.94); _set_many(jb, (("Specular IOR Level", 0.04), ("Coat Weight", 0.0)))
            if jb.inputs["Base Color"].is_linked and not jnt.nodes.get("P17_JeansMatteHSV"): src = jb.inputs["Base Color"].links[0].from_socket; jnt.links.remove(jb.inputs["Base Color"].links[0]); jh = jnt.nodes.new("ShaderNodeHueSaturation"); jh.name = "P17_JeansMatteHSV"; _set_many(jh, (("Saturation", 0.38), ("Value", 0.34))); _links(jnt, ((src, jh.inputs["Color"]), (jh.outputs["Color"], jb.inputs["Base Color"])))
    if body is not None and body.type == "MESH":
        [mvg.remove(rm) for m_msk in body.modifiers if m_msk.type == "MASK" and "shirt" in (m_msk.name.lower() + " " + m_msk.vertex_group.lower()) and (mvg := body.vertex_groups.get(m_msk.vertex_group)) is not None and (rm := [v.index for v in body.data.vertices if float(v.co.z) > 1.482 and math.hypot(float(v.co.x), float(v.co.y) + 0.010) < 0.088])]
        if (mod := body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.014, mod_name="UnderClothes_Shrink")) is not None:
            mod.strength, mod.show_viewport, mod.show_render = -0.014, True, True; ai, ci = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(body.modifiers) if m == mod), None)
            if ai is not None and ci is not None and ci > ai: body.modifiers.move(ci, ai)
    _sculpt_slim_overshirt_and_waist(hero, shirt, jeans, jst); head_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS] + [m for ob in (hair, babyhair) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}; face_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_FACE_MATS] + [m for ob in (brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    h_cnt = sum(_patch_hair_mat(m, "baby" if "baby" in m.name.lower() else "head") for m in head_mats) + sum(_patch_hair_mat(m, "lash" if "lash" in m.name.lower() else ("brow" if "brow" in m.name.lower() else "stubble")) for m in face_mats); _polish_hair_and_scalp(hair, babyhair, brows, lashes, scalp_cap); return {"hair_mats": h_cnt, "overshirt": bool(shirt), "jeans_clean": bool(jeans or jst)}
def apply_hero_shaders(hero: dict[str, Any], col: Any = None) -> dict[str, Any]: return {"legacy_hidden": _hide_legacy_clay_assets(hero, col), **patch_eyes_and_skin(hero.get("body"), hero.get("eyes"), list(hero.get("tear_meniscus") or ())), **patch_wardrobe_and_hair(hero)}
