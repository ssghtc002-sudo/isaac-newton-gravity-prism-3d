"""p14_hero_shaders.py — S3-14 QA7 Hero Shaders: Jet-Black Pupils, Warm Skin, 2K Woven Cotton Henley & Warm Espresso Hair (<= 350L)."""
from __future__ import annotations
from collections import deque
import math, os
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
import cc0_assets, studio_rig_ik as rig_ik  # noqa: E402
_SCLERA_IVORY, _HENLEY_SLATE = (0.91, 0.88, 0.84, 1.0), (0.024, 0.040, 0.062, 1.0)
_X_PART, _HEAD_C = -0.036, np.array((0.0, -0.055, 1.655), dtype=np.float32)
_SHIRT_BF_DARK = (("Base Color", (0.008, 0.011, 0.015, 1.0)), ("Roughness", 0.98), ("Specular IOR Level", 0.0), ("Sheen Weight", 0.0), ("Coat Weight", 0.0), ("Emission Strength", 0.0))
_HAIR_HEAD_MATS, _HAIR_FACE_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"), ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_HAIR_SPECS = {
    "head": ((("IOR", 1.18), ("Coat", 0.0), ("Aspect Ratio", 0.85), ("Reflection", 0.08), ("Transmission", 0.10), ("Secondary Reflection", 0.24), ("Offset", 0.044), ("Radial Roughness", 0.42), ("Melanin Redness", 0.30), ("Random Roughness", 0.28), ("Random Color", 0.16)), (0.36, 0.44), (0.76, 0.85), (0.62, 0.38, 0.22, 1.0), (0.036, 0.020, 0.011, 1.0), 0.52),
    "baby": ((("IOR", 1.18), ("Coat", 0.0), ("Aspect Ratio", 0.85), ("Reflection", 0.08), ("Transmission", 0.10), ("Secondary Reflection", 0.24), ("Offset", 0.042), ("Radial Roughness", 0.42), ("Melanin Redness", 0.30), ("Random Roughness", 0.26), ("Random Color", 0.16)), (0.36, 0.44), (0.76, 0.85), (0.62, 0.38, 0.22, 1.0), (0.036, 0.020, 0.011, 1.0), 0.52),
    "brow": ((("IOR", 1.48), ("Coat", 0.06), ("Radial Roughness", 0.44), ("Melanin Redness", 0.12)), (0.32, 0.42), (0.68, 0.80), (0.94, 0.86, 0.78, 1.0), (0.022, 0.014, 0.010, 1.0), 0.30),
    "lash": ((("IOR", 1.48), ("Coat", 0.0), ("Radial Roughness", 0.42), ("Melanin Redness", 0.14)), (0.36, 0.44), (0.92, 0.98), (0.88, 0.82, 0.76, 1.0), (0.005, 0.003, 0.002, 1.0), 0.55),
    "stubble": ((("IOR", 1.48), ("Coat", 0.12), ("Radial Roughness", 0.44), ("Melanin Redness", 0.16)), (0.34, 0.44), (0.66, 0.78), (0.94, 0.86, 0.78, 1.0), (0.028, 0.018, 0.012, 1.0), 0.14),
}
_ss_f = lambda e0, e1, x: (t := max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0)))) * t * (3.0 - 2.0 * t)
_ss_np = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)
def _set_in(nd: Any, nm: str, val: Any) -> None:
    if (s := nd.inputs.get(nm) or next((i for i in nd.inputs if i.name == nm), None)) is not None and not s.is_linked: s.default_value = val
def _set_many(nd: Any, pairs: tuple[tuple[str, Any], ...]) -> None: [_set_in(nd, nm, val) for nm, val in pairs]
def _links(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None: [nt.links.new(a, b) for a, b in pairs]
def _unlink_set(nt: Any, nd: Any, nm: str, val: Any) -> bool:
    if (s := nd.inputs.get(nm) or next((i for i in nd.inputs if i.name == nm), None)) is None: return False
    [nt.links.remove(lk) for lk in list(s.links)]; s.default_value = val; return True
def _patch_mr(sock: Any, tmin: float, tmax: float, seen: set[int] | None = None) -> int:
    seen = set() if seen is None else seen
    if sock is None or not sock.is_linked or (ptr := int((nd := sock.links[0].from_node).as_pointer())) in seen: return 0
    seen.add(ptr)
    if nd.type == "MAP_RANGE": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(tmin), float(tmax); return 1
    return sum(_patch_mr(i, tmin, tmax, seen) for i in nd.inputs if i.is_linked and i.name != "Factor") if nd.type in ("MIX", "MATH") else 0
def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None) -> None:
    [nt.nodes.remove(old) for nm in ("P14_ScleraAO", "P14_ScleraAO_MR", "P14_ScleraAO_Mul") if (old := nt.nodes.get(nm)) is not None]
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
    ao.name, mr.name, mul.name, ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value = "P14_ScleraAO", "P14_ScleraAO_MR", "P14_ScleraAO_Mul", 8, False, False, 0.036
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = True, 0.38, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    [nt.links.remove(lk) for lk in list(dst_sock.links)]
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = _SCLERA_IVORY
    _links(nt, ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)))
def _splice_bump(nt: Any, norm_s: Any, pref: str, tc_obj: Any, sc: float, dist_w: float, b_str: float, b_dist: float, add_noise: bool = False) -> None:
    cur = norm_s
    while cur is not None and cur.is_linked and cur.links[0].from_node.name.startswith(pref): cur = cur.links[0].from_node.inputs.get("Normal")
    prev_n = cur.links[0].from_socket if (cur is not None and cur.is_linked) else None
    [nt.nodes.remove(n) for n in [x for x in nt.nodes if x.name.startswith(pref)]]; [nt.links.remove(lk) for lk in list(norm_s.links)]
    tc, wv, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeBump")); tc.name, wv.name, bmp.name = f"{pref}TC", f"{pref}Wave", f"{pref}Bump"
    if tc_obj is not None: tc.object = tc_obj
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "BANDS", "DIAGONAL", sc, dist_w, 3.0, b_str, b_dist
    if add_noise:
        mp, ns, mx = (nt.nodes.new(k) for k in ("ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix"))
        mp.name, ns.name, mx.name, mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = f"{pref}Map", f"{pref}Noise", f"{pref}Mix", (1.6, 1.4, 0.9), (0.35, -0.25, 0.55)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, mx.data_type, mx.inputs[0].default_value = 12.0, 4.0, 0.55, "FLOAT", 0.45
        _links(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wv.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (wv.outputs["Fac"], mx.inputs[2]), (ns.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"])))
    else: _links(nt, ((tc.outputs["Object"], wv.inputs["Vector"]), (wv.outputs["Fac"], bmp.inputs["Height"])))
    if prev_n is not None: nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], norm_s)
def patch_eyes_and_skin(body: Any, eyes: Any, tear_m: list[Any]) -> dict[str, int]:
    """V22 QA3 Pure Jet-Black Pupils (Diffuse(0,0,0), LW=0.042, Clamp<=0.045, R=0.005, rich espresso iris) & deep warm skin."""
    st, eye_mats = {"eyes": 0, "skin": 0, "lips": 0}, set()
    if eyes is not None and getattr(eyes, "data", None) is not None:
        if hasattr(eyes, "visible_shadow"): eyes.visible_shadow = False
        eye_mats.update(m for m in eyes.data.materials if m and m.node_tree)
    for m in bpy.data.materials:
        if m and m.node_tree and ("high-poly" in m.name.lower() or any(n.type == "GROUP" and n.inputs.get("EyeWhiteColor") for n in m.node_tree.nodes)): eye_mats.add(m)
    for mat in eye_mats:
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
            if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked: ew.default_value = _SCLERA_IVORY; st["eyes"] += 1
            _set_many(nd, (("PupilSize", 0.38), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.086, 0.036, 0.009, 1.0)), ("IrisMinorColor", (0.022, 0.009, 0.002, 1.0)), ("IrisSection4Color", (0.002, 0.001, 0.001, 1.0)), ("Clearcoat", 0.0)))
            ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree
                for n in list(gnt.nodes):
                    if n.name.startswith(("P14_JetBlackPupil_", "P13_JetBlackPupil_", "P12_JetBlackPupil_", "V21_JetBlackPupil_")): gnt.nodes.remove(n)
                for gn in (n for n in gnt.nodes if n.type == "BSDF_PRINCIPLED"):
                    _unlink_set(gnt, gn, "Specular IOR Level", 0.0); _unlink_set(gnt, gn, "Coat Weight", 0.0); _unlink_set(gnt, gn, "Emission Strength", 0.0)
                if (pm_nd := gnt.nodes.get("Math")) is not None and pm_nd.type == "MATH": pm_nd.operation = "LESS_THAN"
                p_mask = pm_nd.outputs["Value"] if pm_nd is not None else None
                if p_mask is None and (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked: p_mask = fs.links[0].from_socket
                ib, lmix = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_mask is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader")
                    blk.name, pmix.name, blk.inputs["Color"].default_value = "P14_JetBlackPupil_BSDF", "P14_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0)
                    for lk in list(lmix.inputs[2].links): gnt.links.remove(lk)
                    _links(gnt, ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2]))); st["eyes"] += 1
                if (omix := gnt.nodes.get("Hero_Cornea_OMix")) is not None:
                    oc = gnt.nodes.get("P14_CorneaClamp")
                    src_s = oc.inputs["Value"].links[0].from_socket if (oc and oc.inputs["Value"].is_linked) else (omix.inputs[0].links[0].from_socket if omix.inputs[0].is_linked else None)
                    if oc is None: oc = gnt.nodes.new("ShaderNodeClamp"); oc.name = "P14_CorneaClamp"
                    oc.inputs["Min"].default_value, oc.inputs["Max"].default_value = 0.004, 0.045
                    if src_s is not None:
                        for lk in list(oc.inputs["Value"].links) + list(omix.inputs[0].links): gnt.links.remove(lk)
                        _links(gnt, ((src_s, oc.inputs["Value"]), (oc.outputs["Result"], omix.inputs[0])))
                for nm, k, v in (("Hero_Cornea_LW", "Blend", 0.042), ("Hero_Cornea_Fr", "IOR", 1.032), ("Hero_Cornea_Gl", "Color", (1.0, 1.0, 1.0, 1.0)), ("Hero_Cornea_Gl", "Roughness", 0.005)):
                    if (gn := gnt.nodes.get(nm)) is not None: _set_in(gn, k, v)
                if (col_m := gnt.nodes.get("Hero_Iris_Collarette_Mix")) is not None and not col_m.inputs[7].is_linked: col_m.inputs[7].default_value = (0.22, 0.105, 0.020, 1.0)
                if (m12 := gnt.nodes.get("Math.012")) is not None and not m12.inputs[1].is_linked: m12.inputs[1].default_value = 0.58
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: _patch_mr(lm.inputs[0], 0.0, 0.84)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _wire_sclera_ao(gnt, c2, sc.outputs[2]); ao_wired = True
            if not ao_wired and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P14_ScleraAO_Mul"): _wire_sclera_ao(mat.node_tree, ew, None)
    for tm in (o for o in tear_m if o is not None and getattr(o, "data", None) is not None):
        if hasattr(tm, "visible_shadow"): tm.visible_shadow = False
        for nd in (n for m in set(tm.data.materials) if m and m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Coat Weight", 0.0), ("Specular IOR Level", 0.12), ("Roughness", 0.010)))
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, nt = mat.name.lower(), mat.node_tree
        gam = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None)
        hsv = nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
        if "lip" in low:
            if gam is not None: _set_in(gam, "Gamma", 1.20)
            if hsv is not None: _set_many(hsv, (("Hue", 0.494), ("Saturation", 1.06), ("Value", 0.66)))
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED":
                    _unlink_set(nt, nd, "Coat Weight", 0.0); _set_many(nd, (("Specular IOR Level", 0.18), ("Subsurface Weight", 0.24))); _unlink_set(nt, nd, "Subsurface Scale", 0.0038)
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.52, 0.62): _set_in(nd, "Roughness", 0.56)
                    st["lips"] += 1
                elif nd.name == "Hero_Lip_AO_Mix": _patch_mr(nd.inputs[0], 0.82, 1.0)
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            if gam is not None: _set_in(gam, "Gamma", 1.25)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.16), ("Value", 0.67)))
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket; nt.links.remove(nd.inputs["Base Color"].links[0])
                        g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation"); g2.inputs["Gamma"].default_value = 1.25
                        _set_many(h2, (("Hue", 0.495), ("Saturation", 1.16), ("Value", 0.67)))
                        _links(nt, ((src_s, g2.inputs["Color"]), (g2.outputs["Color"], h2.inputs["Color"]), (h2.outputs["Color"], nd.inputs["Base Color"])))
                    _set_many(nd, (("IOR", 1.38), ("Specular IOR Level", 0.24), ("Sheen Weight", 0.04), ("Subsurface Weight", 0.28), ("Subsurface Radius", (0.85, 0.36, 0.23))))
                    _unlink_set(nt, nd, "Subsurface Scale", 0.0038)
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.48, 0.56): _set_in(nd, "Roughness", 0.50)
                    st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": _set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name in ("Hero_Bump_Pores", "Hero_Bump_Grain"): _set_many(nd, (("Strength", 0.38 if "Pores" in nd.name else 0.18), ("Distance", 0.00050 if "Pores" in nd.name else 0.00038)))
                elif nd.type == "MIX" and nd.name == "Hero_RootShadow_Tint" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.14, 0.11, 0.09, 1.0)
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked:
                    orig = float(mat.get("_p14_rs_orig", nd.inputs[1].default_value)); mat["_p14_rs_orig"] = orig; nd.inputs[1].default_value = orig * 0.03
    return st
def _resolve_weave_norm() -> Any | None:
    if (im := next((i for i in bpy.data.images if i.name.lower() == "denim_fabric_nor_gl_2k.jpg"), None)) is not None: return im
    rel = "textures_ph/denim_fabric_2k/denim_fabric_nor_gl_2k.jpg"
    p = next((c for c in (Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))) / rel, Path("/tmp/studio_cc0_cache") / rel, Path("/mnt/studio_cache/cc0") / rel) if c.is_file()), Path(""))
    if not p.is_file():
        try: p = Path(cc0_assets.fetch_polyhaven_pbr("denim_fabric", res="2k").get("normal") or "")
        except Exception: pass
    return bpy.data.images.load(str(p), check_existing=True) if p.is_file() else next((i for i in bpy.data.images if any(k in i.name.lower() for k in ("denim_fabric_06_nor_gl", "fabric030_2k-jpg_normalgl"))), None)
def _rebuild_henley_mat(mat: Any, shirt: Any) -> None:
    """Matte 2K woven cotton overshirt: denim_fabric_nor_gl_2k (Scale=18, Str=2.0) + cloth fold bump (Str=0.85), Rough=0.94, Spec=0.06."""
    nt, imgs, weave_norm = mat.node_tree, {}, _resolve_weave_norm()
    for im in [nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image] + [i for i in bpy.data.images if "fabric030" in i.name.lower()]:
        for k, tk in (("color", "_color"), ("ao", "ambientocclusion")):
            if k not in imgs and tk in im.name.lower(): imgs[k] = im
    nt.nodes.clear(); n = nt.nodes.new; out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 18.0, 18.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(im: Any | None, nc: bool) -> Any | None:
        if im is None: return None
        tx = n("ShaderNodeTexImage"); tx.image, tx.image.colorspace_settings.name = im, "Non-Color" if nc else "sRGB"; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    col_s: Any = None
    if (c_s := _img(imgs.get("color"), False)) is not None:
        hsv, mx = n("ShaderNodeHueSaturation"), n("ShaderNodeMix"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value, mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = 0.12, 1.04, "RGBA", "MULTIPLY", True, 1.0, _HENLEY_SLATE
        _links(nt, ((c_s, hsv.inputs["Color"]), (hsv.outputs["Color"], mx.inputs[6]))); col_s = mx.outputs[2]
    if col_s is not None and (ao_s := _img(imgs.get("ao"), True)) is not None:
        ma = n("ShaderNodeMix"); ma.data_type, ma.blend_type, ma.clamp_factor, ma.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.58; _links(nt, ((col_s, ma.inputs[6]), (ao_s, ma.inputs[7]))); col_s = ma.outputs[2]
    fao, fmr, fmx = n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMapRange"), n("ShaderNodeMix")
    fao.samples, fao.inputs["Distance"].default_value, fmr.clamp, fmr.inputs["To Min"].default_value, fmr.inputs["To Max"].default_value, fmx.data_type, fmx.blend_type, fmx.clamp_factor, fmx.clamp_result, fmx.inputs[0].default_value = 8, 0.065, True, 0.44, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    if col_s is not None: nt.links.new(col_s, fmx.inputs[6])
    else: fmx.inputs[6].default_value = _HENLEY_SLATE
    _links(nt, ((fao.outputs["AO"], fmr.inputs["Value"]), (fmr.outputs["Result"], fmx.inputs[7]), (fmx.outputs[2], bsdf.inputs["Base Color"])))
    if (nm_s := _img(weave_norm, True)) is not None:
        nmp = n("ShaderNodeNormalMap"); nmp.name, nmp.inputs["Strength"].default_value = "P14_WovenCotton_Norm", 2.0; _links(nt, ((nm_s, nmp.inputs["Color"]), (nmp.outputs["Normal"], bsdf.inputs["Normal"])))
    _splice_bump(nt, bsdf.inputs["Normal"], "P14_HenleyFold_", shirt, 7.6, 5.4, 0.85, 0.0055, True)
    _set_many(bsdf, (("Roughness", 0.94), ("Specular IOR Level", 0.06), ("Coat Weight", 0.0), ("Sheen Weight", 0.34), ("Sheen Roughness", 0.78), ("Sheen Tint", (0.20, 0.26, 0.34, 1.0))))
    geo, bf, mx_sh = n("ShaderNodeNewGeometry"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeMixShader"); _set_many(bf, _SHIRT_BF_DARK)
    _links(nt, ((geo.outputs["Backfacing"], mx_sh.inputs[0]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (bf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])))
def _wire_hair_strand_chain(nt: Any, bsdf: Any, tc_obj: Any, base_rgb: tuple[float, ...], hi: Any = None, is_scalp: bool = False) -> tuple[Any, Any]:
    """Warm dark-espresso strand breakup (AnisoFloor Spec=0.14, warm brown tint, Rough 0.42..0.52; matte 0.88..0.95 scalp)."""
    for nd in [x for x in nt.nodes if x.name.startswith("P14_Strand_")]: nt.nodes.remove(nd)
    tc, mp, ns, mr_r, mr_v, hs = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeHueSaturation"))
    tc.name, mp.name, ns.name, mr_r.name, mr_v.name, hs.name = ("P14_Strand_TC", "P14_Strand_Map", "P14_Strand_Noise", "P14_Strand_MRR", "P14_Strand_MRV", "P14_Strand_HSV")
    if tc_obj is not None: tc.object = tc_obj
    mp.inputs["Scale"].default_value, mr_r.clamp, mr_v.clamp, hs.inputs["Color"].default_value = (24.0, 24.0, 2.0), True, True, base_rgb
    r_lo, r_hi = (0.88, 0.95) if is_scalp else (0.42, 0.52)
    _set_many(ns, (("Scale", 42.0), ("Detail", 12.0), ("Roughness", 0.68))); _set_many(mr_r, (("From Min", 0.24), ("From Max", 0.76), ("To Min", r_lo), ("To Max", r_hi)))
    _set_many(mr_v, (("From Min", 0.0 if hi is not None else 0.24), ("From Max", 1.0 if hi is not None else 0.76), ("To Min", 0.78 if is_scalp else 0.68), ("To Max", 1.24 if is_scalp else 1.38)))
    _links(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr_r.inputs["Value"]), ((hi.outputs["Random"] if hi is not None else ns.outputs["Fac"]), mr_v.inputs["Value"]), (mr_v.outputs["Result"], hs.inputs["Value"])))
    if bsdf is not None:
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.name = "P14_Strand_Bump"; _set_many(bmp, (("Strength", 0.30 if is_scalp else 0.42), ("Distance", 0.0020)))
        [nt.links.remove(lk) for nm in ("Base Color", "Roughness", "Normal") for lk in list(bsdf.inputs[nm].links)]
        _set_many(bsdf, (("Base Color", base_rgb), ("Anisotropic", 0.0 if is_scalp else 0.34), ("Coat Weight", 0.0), ("Coat Roughness", 0.32), ("Specular IOR Level", 0.02 if is_scalp else 0.14), ("Specular Tint", (0.65, 0.40, 0.22, 1.0)), ("Sheen Weight", 0.0)))
        _links(nt, ((hs.outputs["Color"], bsdf.inputs["Base Color"]), (mr_r.outputs["Result"], bsdf.inputs["Roughness"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"])))
    return mr_r, mr_v
def _polish_hair_and_scalp(hair: Any, babyhair: Any, brows: Any, lashes: Any, scalp_cap: Any) -> int:
    """Bridge scalp part, separated strand-breakup curves, tapered sideburns & matte warm espresso scalp cap."""
    extra_c = [o for o in bpy.data.objects if o.type == "CURVES" and o not in (hair, babyhair, brows, lashes) and "hair" in o.name.lower() and not any(k in o.name.lower() for k in ("brow", "lash", "stubble"))]
    for ob, bridge in [(hair, True), (babyhair, False)] + [(o, True) for o in extra_c]:
        if ob is None or ob.type != "CURVES" or ob.get("_p14_hair_v7"): continue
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
        w_str = _ss_np(0.18, 0.95, t_pt) * (1.0 - w_sb); pts[:, 0] += (h_c * 0.0038) * w_str; pts[:, 2] = np.minimum(pts[:, 2] + (h_c2 * 0.0028) * w_str, np.float32(1.773))
        if np.any(w_sb > 1e-3): r_cur = pts[offs[:-1]][cid]; pts = r_cur + (pts - r_cur) * (1.0 - (1.0 - (0.60 + 0.22 * _ss_np(1.608, 1.652, r_cur[:, 2]) + 0.08 * h_c2)) * w_sb).astype(np.float32)[:, None]
        pos_d.foreach_set("vector", pts.astype(np.float32).ravel())
        if (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad)
            w_tp = np.maximum(_ss_np(0.044, 0.080, -pts[:, 1]), _ss_np(0.054, 0.072, np.abs(pts[:, 0])) * (1.0 - _ss_np(1.640, 1.685, pts[:, 2])) * _ss_np(0.026, 0.055, -pts[:, 1])) * (1.0 - _ss_np(0.0, 0.50, t_pt))
            rad *= (0.88 + 0.28 * h_c).astype(np.float32) * np.minimum(1.0 - (1.0 - (0.22 + 0.06 * h_c)) * w_tp, 1.0 - (1.0 - (0.18 * (1.0 - _ss_np(0.18, 0.88, t_pt)) + 0.05 * _ss_np(0.18, 0.88, t_pt))) * w_sb); ra.data.foreach_set("value", rad.astype(np.float32))
        ob.data.update_tag(); ob["_p14_hair_v7"] = True
    for ob, sc_val, tag in ((brows, 1.24, "_p14_brow_sc"), (lashes, 1.75, "_p14_lash_sc")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", (rad * np.float32(sc_val)).astype(np.float32)); ob.data.update_tag(); ob[tag] = True
    mesh_hairs = [o for o in ([scalp_cap] + [x for x in bpy.data.objects if x.type == "MESH" and x != scalp_cap and any(k in x.name.lower() for k in ("scalp", "hair")) and not any(k in x.name.lower() for k in ("brow", "lash", "stubble"))]) if o is not None and o.type == "MESH"]
    if scalp_cap is not None and scalp_cap.type == "MESH" and (sa := scalp_cap.data.attributes.get("scalp_alpha")) is not None:
        n_v = len(scalp_cap.data.vertices); buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf)
        co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3)
        bm = bmesh.new(); bm.from_mesh(scalp_cap.data); fb = np.array([v.co[:] for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.026], dtype=np.float32); bm.free()
        if len(fb): buf = np.minimum(buf, (1.0 - (1.0 - _ss_np(-0.048, -0.026, co[:, 1])) * (1.0 - _ss_np(0.024, 0.042, np.linalg.norm(co[:, None, :] - fb[None, :, :], axis=2).min(axis=1)))).astype(np.float32))
        buf[(co[:, 1] > -0.015) | ((co[:, 0] < -0.012) & (co[:, 2] > 1.655))] = 1.0
        buf = np.maximum(buf, (0.94 * _ss_np(0.044, 0.058, np.abs(co[:, 0])) * _ss_np(-0.062, -0.036, co[:, 1]) * _ss_np(1.615, 1.642, co[:, 2])).astype(np.float32)); sa.data.foreach_set("value", buf); scalp_cap.data.update()
    for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + [mt for ob in mesh_hairs for mt in ob.data.materials]) if m and m.node_tree}:
        for nd in (n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _wire_hair_strand_chain(m.node_tree, nd, scalp_cap or hair, (0.026, 0.015, 0.008, 1.0), None, is_scalp=True)
    return 1
def patch_wardrobe_and_hair(hero: dict[str, Any]) -> dict[str, Any]:
    """Matte 2K woven cotton slate-blue overshirt (draped folds & loose sleeves) & rich dark-brown groomed hair."""
    body, shirt, pockets, undershirt, jeans, jst = (hero.get(k) for k in ("body", "shirt", "pockets", "undershirt", "jeans", "jeans_stitch"))
    hair, babyhair, brows, lashes, stubble, scalp_cap = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap"))
    if hair is None: hair = bpy.data.objects.get("GoyalHero_HairCurves") or bpy.data.objects.get("Hero_Goyal_Hair_Curves")
    if undershirt is not None: undershirt.hide_render = undershirt.hide_viewport = True
    for ob in [hero.get("eyes"), lashes, brows] + list(hero.get("tear_meniscus") or ()) + [o for o in (hero.get("objects") or ()) if o and ("lash" in o.name.lower() or "brow" in o.name.lower())]:
        if ob is not None and hasattr(ob, "visible_shadow"): ob.visible_shadow = False
    for sh_m in {m for m in (bpy.data.materials.get("Mat_Goyal_Mahogany_Overshirt"), shirt.data.materials[0] if (shirt and getattr(shirt, "data", None) and len(shirt.data.materials) >= 1) else None) if m and m.node_tree}: _rebuild_henley_mat(sh_m, shirt)
    for cl_o in (shirt, pockets):
        for am in (cl_o.modifiers if cl_o is not None else ()):
            if am.type == "ARMATURE": am.use_deform_preserve_volume = True
    if shirt is not None and getattr(shirt, "data", None) is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None:
        sol.use_rim, sol.use_rim_only, sol.thickness, sol.offset = True, True, 0.0024, 0.0
        rm = bpy.data.materials.get("Mat_P14_CollarRim_Dark") or bpy.data.materials.new("Mat_P14_CollarRim_Dark")
        if rm.node_tree is None: rm.use_nodes = True
        rnt = rm.node_tree; rnt.nodes.clear(); ro, rb = rnt.nodes.new("ShaderNodeOutputMaterial"), rnt.nodes.new("ShaderNodeBsdfPrincipled"); _set_many(rb, _SHIRT_BF_DARK); rnt.links.new(rb.outputs["BSDF"], ro.inputs["Surface"])
        if shirt.data.materials.find(rm.name) < 0: shirt.data.materials.append(rm)
        if hasattr(sol, "material_offset_rim"): sol.material_offset_rim = shirt.data.materials.find(rm.name)
    if pockets is not None and pockets.data:
        for m in (mt for mt in pockets.data.materials if mt and mt.node_tree and ("topstitch" in mt.name.lower() or "button" in mt.name.lower())):
            for nd in m.node_tree.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.018, 0.030, 0.046, 1.0), (0.036, 0.056, 0.084, 1.0)
    if body is not None and body.type == "MESH":
        for m_msk in body.modifiers:
            if m_msk.type == "MASK" and "shirt" in (m_msk.name.lower() + " " + m_msk.vertex_group.lower()) and (mvg := body.vertex_groups.get(m_msk.vertex_group)) is not None:
                if (rm := [v.index for v in body.data.vertices if float(v.co.z) > 1.482 and math.hypot(float(v.co.x), float(v.co.y) + 0.010) < 0.088]): mvg.remove(rm)
        if (mod := body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.014, mod_name="UnderClothes_Shrink")) is not None:
            mod.strength, mod.show_viewport, mod.show_render = -0.014, True, True
            ai, ci = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(body.modifiers) if m == mod), None)
            if ai is not None and ci is not None and ci > ai: body.modifiers.move(ci, ai)
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p14_collar_v6"):
        bm, rig, cuff_sv = bmesh.new(), hero.get("rig"), []; bm.from_mesh(shirt.data)
        _pt = lambda bn, fb: np.array(rig.data.bones[bn].head_local[:], dtype=np.float64) if (rig and bn in rig.data.bones) else np.array(fb, dtype=np.float64)
        segs = [(sgn, _pt(f"upperarm01.{s}", (sgn * 0.1875, -0.0198, 1.4035)), _pt(f"lowerarm01.{s}", (sgn * 0.3547, -0.0198, 1.2130)), _pt(f"wrist.{s}", (sgn * 0.4859, -0.2049, 1.0884))) for sgn, s in ((1.0, "L"), (-1.0, "R"))]
        for v in bm.verts:
            x0, y0, z0, ax0 = float(v.co.x), float(v.co.y), float(v.co.z), abs(float(v.co.x))
            if z0 < 1.430 and ax0 < 0.240 and (rh := math.hypot(x0, y0 + 0.015)) > 0.05:
                ang, w_hm, w_pkt = math.atan2(y0 + 0.015, x0), 1.0 - _ss_f(0.910, 1.100, z0), (_ss_f(0.06, 0.13, ax0) if (y0 < -0.095 and z0 > 1.04) else 1.0)
                w_tor = _ss_f(0.920, 1.040, z0) * (1.0 - _ss_f(1.375, 1.430, z0)) * (1.0 - _ss_f(0.185, 0.235, ax0)); w_rib = w_tor * (0.58 + 0.42 * w_pkt)
                dr = w_hm * (0.0135 + 0.0046 * math.sin(ang * 4.0 + 0.5) + 0.0032 * math.cos(ang * 7.0 - 0.9) + 0.0018 * math.sin(ang * 11.0 + z0 * 10.0)) + w_tor * (0.0045 * w_pkt) + w_rib * (0.0076 * math.sin(z0 * 36.0 + ax0 * 18.0 + y0 * 6.0) + 0.0036 * math.cos(z0 * 62.0 - x0 * 22.0 + 1.1) + 0.0018 * math.sin(z0 * 92.0 + ang * 5.0))
                v.co.x += (x0 / rh) * dr; v.co.y += ((y0 + 0.015) / rh) * dr; v.co.z -= w_hm * (0.0120 + 0.0042 * math.cos(ang * 4.0 + 0.5))
            if z0 > 1.415 and ax0 < 0.145 and (w_col := _ss_f(1.415, 1.456, z0) * (1.0 - _ss_f(0.105, 0.145, ax0))) > 1e-4:
                w_bk = _ss_f(-0.012, 0.014, y0); z_cap = 1.490 * (1.0 - w_bk) + 1.500 * w_bk
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.28 * (1.0 - w_bk) + 0.18 * w_bk)
                if y0 > -0.060 and (dy := y0 + 0.005) > -0.055:
                    t_z = _ss_f(1.460, 1.505, float(v.co.z)); er = math.hypot(x0 / (0.095 - 0.011 * t_z), dy / (0.068 - 0.010 * t_z))
                    if 1e-5 < er < 1.0: sc = 1.0 + (1.0 / er - 1.0) * w_col * _ss_f(-0.060, -0.020, y0); v.co.x, v.co.y = x0 * sc, -0.005 + dy * sc
            if ax0 >= 0.190:
                sgn = 1.0 if x0 >= 0.0 else -1.0; _, ua, el, wr = segs[0] if sgn > 0.0 else segs[1]; p, ab1, ab2 = np.array((x0, y0, z0)), el - ua, wr - el
                t1, t2 = float(np.clip(np.dot(p - ua, ab1) / max(1e-8, float(np.dot(ab1, ab1))), 0.0, 1.0)), float(np.clip(np.dot(p - el, ab2) / max(1e-8, float(np.dot(ab2, ab2))), 0.0, 1.0))
                d1, d2 = p - (ua + t1 * ab1), p - (el + t2 * ab2); r1, r2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2)); r, d, ta = (r1, d1, t1 * 0.5) if r1 <= r2 else (r2, d2, 0.5 + t2 * 0.5)
                if 1e-4 < r <= 0.125 and (ws := _ss_f(0.190, 0.240, ax0) * (1.0 - _ss_f(0.105, 0.125, r))) > 1e-4:
                    rd, w_cuff = d / r, _ss_f(0.74, 0.96, ta); w_ease = ws * (1.0 - w_cuff); w_fld = w_ease * _ss_f(0.10, 0.22, ta) * (1.0 - _ss_f(0.74, 0.86, ta))
                    w_elb = math.exp(-((ta - 0.50) / 0.18) ** 2) * (0.60 + 0.40 * max(0.0, -float(rd[1])))
                    elb_f = w_ease * w_elb * (0.0078 * math.sin(ta * 46.0 + float(rd[1]) * 2.8 + 0.4 * sgn) + 0.0034 * math.cos(ta * 80.0 - float(rd[2]) * 3.2))
                    ls = 0.0140 * w_ease + elb_f + 0.0058 * w_fld * (0.55 * math.sin(ta * 28.0 + float(rd[2]) * 3.4 + 0.6 * sgn) + 0.30 * math.cos(ta * 46.0 - float(rd[1]) * 4.2) + 0.15 * math.sin(ta * 70.0 + float(rd[0]) * 5.0 - float(rd[2]) * 3.0)) + (0.0046 + max(0.0, 0.038 - r) * 0.55) * ws * w_cuff
                    v.co.x += float(rd[0] * ls); v.co.y += float(rd[1] * ls); v.co.z += float(rd[2] * ls - 0.0068 * w_ease * max(0.0, -float(rd[2])))
                    if ta > 0.70: cuff_sv.append(v)
        if (sv := [v for v in bm.verts if v.co.z > 1.425 and abs(v.co.x) < 0.105 and math.hypot(v.co.x, v.co.y + 0.008) < 0.115]): bmesh.ops.smooth_vert(bm, verts=sv, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        for _ in range(2):
            if cuff_sv: bmesh.ops.smooth_vert(bm, verts=cuff_sv, factor=0.50, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p14_collar_v6"] = True
    for ob_w, is_j in ((jeans, True), (jst, False)):
        if ob_w is None or ob_w.type != "MESH" or ob_w.get("_p14_waist_v3"): continue
        bm = bmesh.new(); bm.from_mesh(ob_w.data); bm.verts.ensure_lookup_table()
        if is_j:
            vis, comps = set(), []
            for v in bm.verts:
                if v.index in vis: continue
                q, comp = deque([v]), []; vis.add(v.index)
                while q:
                    cur = q.popleft(); comp.append(cur); [vis.add(ov.index) or q.append(ov) for e in cur.link_edges if (ov := e.other_vert(cur)).index not in vis]
                comps.append(comp)
            if (td := [u for c in sorted(comps, key=len, reverse=True)[1:] if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]): bmesh.ops.delete(bm, geom=td, context="VERTS")
        for v in bm.verts:
            if v.co.z > 0.720 and (rj := math.hypot(float(v.co.x), float(v.co.y) + 0.015)) > 0.06: tk = (0.014 + 0.011 * _ss_f(0.840, 0.945, float(v.co.z))) * _ss_f(0.720, 0.820, float(v.co.z)) * (1.0 + 0.45 * _ss_f(-0.01, -0.09, float(v.co.y))); v.co.x -= (float(v.co.x) / rj) * tk; v.co.y -= ((float(v.co.y) + 0.015) / rj) * tk
        bm.normal_update(); bm.to_mesh(ob_w.data); bm.free(); ob_w.data.update(); ob_w["_p14_waist_v3"] = True
    h_objs = [o for o in (hair, babyhair, brows, lashes, stubble, bpy.data.objects.get("GoyalHero_HairCurves")) if o and getattr(o, "data", None)]
    h_cnt, all_h_mats = 0, {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS + _HAIR_FACE_MATS] + [m for ob in h_objs for m in ob.data.materials]) if m and m.node_tree}
    for m in all_h_mats:
        low, nt = m.name.lower(), m.node_tree; role = "lash" if "lash" in low else ("brow" if "brow" in low else ("stubble" if "stubble" in low else ("baby" if "baby" in low else "head")))
        params, r_rng, m_rng, tint, diff_rgb, diff_fac = _HAIR_SPECS[role]; hi = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None) or nt.nodes.new("ShaderNodeHairInfo")
        hbs = [n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"]
        if not hbs and role in ("head", "baby"):
            for nd in (n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"): _wire_hair_strand_chain(nt, nd, hair, diff_rgb, hi); h_cnt += 1
        for nd in hbs:
            nd.model = "HUANG" if role in ("head", "baby") else "CHIANG"; nd.parametrization = "MELANIN"
            _unlink_set(nt, nd, "Coat", 0.0); ([_unlink_set(nt, nd, k, v) for k, v in params] if role in ("head", "baby") else _set_many(nd, params))
            if role in ("head", "baby"):
                for o_nd in [nt.nodes.get(k) for k in ("P14_HairDiffFloor", "P14_HairAnisoFloor", "P14_Strand_TintHSV", "P14_HairRandM", "P14_HairRandR") if nt.nodes.get(k)]: nt.nodes.remove(o_nd)
                for sk_n, nm, rng in (("Melanin", "P14_HairRandM", m_rng), ("Roughness", "P14_HairRandR", r_rng)):
                    [nt.links.remove(lk) for lk in list(nd.inputs[sk_n].links)]; nd.inputs[sk_n].default_value = 0.5 * (rng[0] + rng[1]); mr = nt.nodes.new("ShaderNodeMapRange"); mr.name, mr.clamp = nm, True; mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rng; _links(nt, ((hi.outputs["Random"], mr.inputs["Value"]), (mr.outputs["Result"], nd.inputs[sk_n])))
                if (s_t := nd.inputs.get("Tint")) is not None: _unlink_set(nt, nd, "Tint", tint)
                fl = nt.nodes.new("ShaderNodeBsdfPrincipled"); fl.name = "P14_HairAnisoFloor"; _wire_hair_strand_chain(nt, fl, hair, diff_rgb, hi)
            else:
                if not _patch_mr(nd.inputs.get("Melanin"), *m_rng): _set_in(nd, "Melanin", m_rng[0])
                if not _patch_mr(nd.inputs.get("Roughness"), *r_rng): _unlink_set(nt, nd, "Roughness", 0.40)
                if (s_t := nd.inputs.get("Tint")) is not None: _unlink_set(nt, nd, "Tint", tint)
                fl = nt.nodes.get("P14_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); fl.name, fl.inputs["Color"].default_value = "P14_HairDiffFloor", diff_rgb
            if (mix_d := nt.nodes.get("P14_HairDiffMix")) is None:
                dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]; [nt.links.remove(lk) for lk in list(nd.outputs["BSDF"].links)]
                mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P14_HairDiffMix"; _links(nt, ((nd.outputs["BSDF"], mix_d.inputs[1]), (fl.outputs["BSDF"], mix_d.inputs[2])) + tuple((mix_d.outputs["Shader"], ds) for ds in dsts))
            else: [nt.links.remove(lk) for lk in list(mix_d.inputs[2].links)]; nt.links.new(fl.outputs["BSDF"], mix_d.inputs[2])
            mix_d.inputs[0].default_value = diff_fac
            if role == "head" and nt.nodes.get("P14_HairRootFeather_Mix") is None:
                mr, tr, mix_r = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
                mr.name, tr.name, mix_r.name, mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "P14_HairRootFeather_MR", "P14_HairRootFeather_Tr", "P14_HairRootFeather_Mix", "SMOOTHSTEP", True, 0.015, 0.115
                dsts = [lk.to_socket for lk in list(mix_d.outputs["Shader"].links)]; [nt.links.remove(lk) for lk in list(mix_d.outputs["Shader"].links)]
                _links(nt, ((hi.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]), (tr.outputs["BSDF"], mix_r.inputs[1]), (mix_d.outputs["Shader"], mix_r.inputs[2])) + tuple((mix_r.outputs["Shader"], ds) for ds in dsts))
            h_cnt += 1
    _polish_hair_and_scalp(hair, babyhair, brows, lashes, scalp_cap); return {"hair_mats": h_cnt, "henley": bool(shirt), "jeans_clean": bool(jeans or jst)}
def apply_all_p14_hero_shaders(hero: dict[str, Any]) -> dict[str, Any]:
    """Apply all QA7 hero eye, warm SSS skin, 2K woven cotton overshirt & warm espresso groomed hair shaders."""
    return {**patch_eyes_and_skin(hero.get("body"), hero.get("eyes"), list(hero.get("tear_meniscus") or ())), **patch_wardrobe_and_hair(hero)}
