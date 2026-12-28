"""p16_hero_shaders.py — S3-16 Hero Shaders: Legacy Hide, CHIANG Hair, Jet-Black Pupils, Warm Skin & 2K Cotton (<= 350L)."""
from __future__ import annotations
from collections import deque
import math, os
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
import cc0_assets, studio_rig_ik as rig_ik  # type: ignore[import-not-found]
PERM_HIDE_TOKS, _X_PART = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt"), -0.036
_SCLERA_IVORY, _SHIRT_NAVY, _TROUSER_GREY = (0.94, 0.91, 0.87, 1.0), (0.030, 0.048, 0.078, 1.0), (0.044, 0.048, 0.058, 1.0)
_SHIRT_BF_DARK = (("Base Color", (0.050, 0.076, 0.114, 1.0)), ("Roughness", 0.90), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.18), ("Coat Weight", 0.0), ("Emission Strength", 0.0))
_HAIR_HEAD_MATS, _HAIR_FACE_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"), ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_HAIR_SPECS: dict[str, tuple[Any, ...]] = {
    "head": ((("IOR", 1.55), ("Coat", 0.72), ("Offset", 0.052), ("Radial Roughness", 0.34), ("Melanin Redness", 0.11), ("Random Roughness", 0.42), ("Random Color", 0.38)), (0.18, 0.42), (0.22, 0.44), (0.95, 0.86, 0.76, 1.0), (0.072, 0.048, 0.032, 1.0), 0.28),
    "baby": ((("IOR", 1.55), ("Coat", 0.68), ("Offset", 0.048), ("Radial Roughness", 0.36), ("Melanin Redness", 0.11), ("Random Roughness", 0.38), ("Random Color", 0.34)), (0.20, 0.44), (0.22, 0.44), (0.95, 0.86, 0.76, 1.0), (0.072, 0.048, 0.032, 1.0), 0.28),
    "brow": ((("IOR", 1.48), ("Coat", 0.06), ("Radial Roughness", 0.44), ("Melanin Redness", 0.12)), (0.34, 0.44), (0.68, 0.80), (0.94, 0.86, 0.78, 1.0), (0.022, 0.014, 0.010, 1.0), 0.30),
    "lash": ((("IOR", 1.48), ("Coat", 0.00), ("Radial Roughness", 0.42), ("Melanin Redness", 0.14)), (0.36, 0.44), (0.92, 0.98), (0.88, 0.82, 0.76, 1.0), (0.005, 0.003, 0.002, 1.0), 0.55),
    "stubble": ((("IOR", 1.48), ("Coat", 0.12), ("Radial Roughness", 0.44), ("Melanin Redness", 0.15)), (0.36, 0.46), (0.66, 0.78), (0.94, 0.86, 0.78, 1.0), (0.028, 0.018, 0.012, 1.0), 0.15),
}
is_perm_hidden = lambda ob: ob is not None and any(t in ob.name.lower() for t in PERM_HIDE_TOKS)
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
def hide_legacy_meshes(hero: dict[str, Any]) -> list[str]:
    """Permanently hide legacy clay hair/brows/lashes/undershirt and strip animation data."""
    hidden, seen = [], set()
    for ob in list(bpy.data.objects) + list(hero.get("objects") or ()) + [hero.get("undershirt")]:
        if ob is None or int(ob.as_pointer()) in seen or not is_perm_hidden(ob): continue
        seen.add(int(ob.as_pointer())); ob.hide_render = ob.hide_viewport = True; hidden.append(ob.name)
        if ob.animation_data is not None: ob.animation_data_clear()
    return hidden
def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None) -> None:
    [nt.nodes.remove(old) for nm in ("P16_ScleraAO", "P16_ScleraAO_MR", "P16_ScleraAO_Mul") if (old := nt.nodes.get(nm)) is not None]
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix")); [nt.links.remove(lk) for lk in list(dst_sock.links)]
    ao.name, mr.name, mul.name, ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value = "P16_ScleraAO", "P16_ScleraAO_MR", "P16_ScleraAO_Mul", 8, False, False, 0.036
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = True, 0.38, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = _SCLERA_IVORY
    _links(nt, ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)))
def patch_eyes_and_skin(body: Any, eyes: Any, tear_m: list[Any]) -> dict[str, int]:
    """Jet-Black Pupil Bypass (Diffuse(0,0,0), Math=LESS_THAN, Spec=0, LW<=0.032, Clamp<=0.024) + warm matte skin."""
    st, eye_mats = {"eyes": 0, "skin": 0, "lips": 0}, set()
    if eyes is not None and getattr(eyes, "data", None) is not None:
        if hasattr(eyes, "visible_shadow"): eyes.visible_shadow = False
        eye_mats.update(m for m in eyes.data.materials if m and m.node_tree)
    for m in bpy.data.materials:
        if m and m.node_tree and ("high-poly" in m.name.lower() or any(n.type == "GROUP" and n.inputs.get("EyeWhiteColor") for n in m.node_tree.nodes)): eye_mats.add(m)
    for mat in eye_mats:
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
            if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked: ew.default_value = _SCLERA_IVORY; st["eyes"] += 1
            _set_many(nd, (("PupilSize", 0.36), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.120, 0.054, 0.013, 1.0)), ("IrisMinorColor", (0.032, 0.013, 0.003, 1.0)), ("IrisSection4Color", (0.003, 0.002, 0.002, 1.0)), ("Clearcoat", 0.0)))
            ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree
                [gnt.nodes.remove(n) for n in list(gnt.nodes) if n.name.startswith(("P16_JetBlackPupil_", "P13_JetBlackPupil_", "P12_JetBlackPupil_", "V21_JetBlackPupil_"))]
                for gn in (n for n in gnt.nodes if n.type == "BSDF_PRINCIPLED"): _unlink_set(gnt, gn, "Specular IOR Level", 0.0); _unlink_set(gnt, gn, "Coat Weight", 0.0); _unlink_set(gnt, gn, "Emission Strength", 0.0)
                if (pm_nd := gnt.nodes.get("Math")) is not None and pm_nd.type == "MATH": pm_nd.operation = "LESS_THAN"
                p_mask = pm_nd.outputs["Value"] if pm_nd is not None else None
                if p_mask is None and (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked: p_mask = fs.links[0].from_socket
                ib, lmix = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_mask is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader"); blk.name, pmix.name, blk.inputs["Color"].default_value = "P16_JetBlackPupil_BSDF", "P16_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0)
                    [gnt.links.remove(lk) for lk in list(lmix.inputs[2].links)]; _links(gnt, ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2]))); st["eyes"] += 1
                if (omix := gnt.nodes.get("Hero_Cornea_OMix")) is not None:
                    oc = gnt.nodes.get("P16_CorneaClamp")
                    src_s = oc.inputs["Value"].links[0].from_socket if (oc and oc.inputs["Value"].is_linked) else (omix.inputs[0].links[0].from_socket if omix.inputs[0].is_linked else None)
                    if oc is None: oc = gnt.nodes.new("ShaderNodeClamp"); oc.name = "P16_CorneaClamp"
                    oc.inputs["Min"].default_value, oc.inputs["Max"].default_value = 0.002, 0.024
                    if src_s is not None: [gnt.links.remove(lk) for lk in list(oc.inputs["Value"].links) + list(omix.inputs[0].links)]; _links(gnt, ((src_s, oc.inputs["Value"]), (oc.outputs["Result"], omix.inputs[0])))
                for nm, k, v in (("Hero_Cornea_LW", "Blend", 0.030), ("Hero_Cornea_Fr", "IOR", 1.032), ("Hero_Cornea_Gl", "Color", (1.0, 1.0, 1.0, 1.0)), ("Hero_Cornea_Gl", "Roughness", 0.0025)):
                    if (gn := gnt.nodes.get(nm)) is not None: _set_in(gn, k, v)
                if (m12 := gnt.nodes.get("Math.012")) is not None and not m12.inputs[1].is_linked: m12.inputs[1].default_value = 0.72
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: _patch_mr(lm.inputs[0], 0.0, 0.80)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _wire_sclera_ao(gnt, c2, sc.outputs[2]); ao_wired = True
            if not ao_wired and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P16_ScleraAO_Mul"): _wire_sclera_ao(mat.node_tree, ew, None)
    for tm in (o for o in tear_m if o is not None and getattr(o, "data", None) is not None):
        if hasattr(tm, "visible_shadow"): tm.visible_shadow = False
        for nd in (n for m in set(tm.data.materials) if m and m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Coat Weight", 0.0), ("Specular IOR Level", 0.14), ("Roughness", 0.012)))
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, nt = mat.name.lower(), mat.node_tree
        gam, hsv = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None), nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
        if "lip" in low:
            if gam is not None: _set_in(gam, "Gamma", 1.16)
            if hsv is not None: _set_many(hsv, (("Hue", 0.494), ("Saturation", 1.06), ("Value", 0.72)))
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED":
                    _unlink_set(nt, nd, "Coat Weight", 0.0); _set_many(nd, (("Specular IOR Level", 0.22), ("Subsurface Weight", 0.25))); _unlink_set(nt, nd, "Subsurface Scale", 0.0050)
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.48, 0.60): _set_in(nd, "Roughness", 0.54)
                    st["lips"] += 1
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            if gam is not None: _set_in(gam, "Gamma", 1.16)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.16), ("Value", 0.84)))
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket; nt.links.remove(nd.inputs["Base Color"].links[0])
                        g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation"); g2.inputs["Gamma"].default_value = 1.16; _set_many(h2, (("Hue", 0.495), ("Saturation", 1.16), ("Value", 0.84)))
                        _links(nt, ((src_s, g2.inputs["Color"]), (g2.outputs["Color"], h2.inputs["Color"]), (h2.outputs["Color"], nd.inputs["Base Color"])))
                    _set_many(nd, (("IOR", 1.38), ("Specular IOR Level", 0.24), ("Coat Weight", 0.0), ("Sheen Weight", 0.08), ("Subsurface Weight", 0.28), ("Subsurface Radius", (1.0, 0.36, 0.20))))
                    _unlink_set(nt, nd, "Subsurface Scale", 0.0046)
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.54, 0.64): _set_in(nd, "Roughness", 0.58)
                    st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": _set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name in ("Hero_Bump_Pores", "Hero_Bump_Grain"): _set_many(nd, (("Strength", 0.38 if "Pores" in nd.name else 0.18), ("Distance", 0.00050 if "Pores" in nd.name else 0.00038)))
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked:
                    orig = float(mat.get("_p16_rs_orig", nd.inputs[1].default_value)); mat["_p16_rs_orig"] = orig; nd.inputs[1].default_value = orig * 0.03
    return st
def _resolve_weave_norm() -> Any | None:
    if (im := next((i for i in bpy.data.images if i.name.lower() == "denim_fabric_nor_gl_2k.jpg"), None)) is not None: return im
    p = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))) / "textures_ph/denim_fabric_2k/denim_fabric_nor_gl_2k.jpg"
    if not p.is_file():
        try: p = Path(cc0_assets.fetch_polyhaven_pbr("denim_fabric", res="2k").get("normal") or "")
        except Exception: pass
    return bpy.data.images.load(str(p), check_existing=True) if p.is_file() else next((i for i in bpy.data.images if any(k in i.name.lower() for k in ("denim_fabric_06_nor_gl", "fabric030_2k-jpg_normalgl"))), None)
def _rebuild_woven_garment_mat(mat: Any, obj: Any, tint: tuple[float, float, float, float], uv_sc: float = 18.0, nm_str: float = 2.0, spec: float = 0.05, bmp_str: float = 0.62, bmp_d: float = 0.0042, ao_min: float = 0.48, is_shirt: bool = True) -> None:
    """Matte 2K woven cotton/denim shader: denim_fabric_nor_gl_2k + local-space fold bump + waist AO (Rough=0.94)."""
    nt, imgs, weave_norm = mat.node_tree, {}, _resolve_weave_norm()
    for im in [nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image] + [i for i in bpy.data.images if ("fabric030" if is_shirt else "denim_fabric") in i.name.lower()]:
        for k, tks in (("color", ("_color", "_diff")), ("ao", ("ambientocclusion", "_ao"))):
            if k not in imgs and any(t in im.name.lower() for t in tks): imgs[k] = im
    nt.nodes.clear(); n = nt.nodes.new; out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_sc, uv_sc, uv_sc); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(im: Any | None, nc: bool) -> Any | None:
        if im is None: return None
        tx = n("ShaderNodeTexImage"); tx.image, tx.image.colorspace_settings.name = im, "Non-Color" if nc else "sRGB"; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    col_s: Any = None
    if (c_s := _img(imgs.get("color"), False)) is not None:
        mx = n("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", True, 1.0, tint
        if is_shirt: hsv = n("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.14, 1.05; _links(nt, ((c_s, hsv.inputs["Color"]), (hsv.outputs["Color"], mx.inputs[6])))
        else: bw, cmr = n("ShaderNodeRGBToBW"), n("ShaderNodeMapRange"); cmr.clamp, cmr.inputs["From Min"].default_value, cmr.inputs["From Max"].default_value, cmr.inputs["To Min"].default_value, cmr.inputs["To Max"].default_value = True, 0.08, 0.68, 0.72, 1.08; _links(nt, ((c_s, bw.inputs["Color"]), (bw.outputs["Val"], cmr.inputs["Value"]), (cmr.outputs["Result"], mx.inputs[6])))
        col_s = mx.outputs[2]
    if col_s is not None and (ao_s := _img(imgs.get("ao"), True)) is not None:
        ma = n("ShaderNodeMix"); ma.data_type, ma.blend_type, ma.clamp_factor, ma.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.50; _links(nt, ((col_s, ma.inputs[6]), (ao_s, ma.inputs[7]))); col_s = ma.outputs[2]
    fao, fmr, fmx = n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMapRange"), n("ShaderNodeMix")
    fao.samples, fao.inputs["Distance"].default_value, fmr.clamp, fmr.inputs["To Min"].default_value, fmr.inputs["To Max"].default_value, fmx.data_type, fmx.blend_type, fmx.clamp_factor, fmx.clamp_result, fmx.inputs[0].default_value = 8, (0.060 if is_shirt else 0.072), True, ao_min, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    if col_s is not None: nt.links.new(col_s, fmx.inputs[6])
    else: fmx.inputs[6].default_value = tint
    _links(nt, ((fao.outputs["AO"], fmr.inputs["Value"]), (fmr.outputs["Result"], fmx.inputs[7]), (fmx.outputs[2], bsdf.inputs["Base Color"]))); norm_prev: Any = None
    if (nm_s := _img(weave_norm, True)) is not None:
        nmp = n("ShaderNodeNormalMap"); nmp.name, nmp.inputs["Strength"].default_value = ("P16_WovenCotton_Norm" if is_shirt else "P16_TrouserWeave_Norm"), nm_str; _links(nt, ((nm_s, nmp.inputs["Color"]),)); norm_prev = nmp.outputs["Normal"]
    tc_l, wv, ns_f, mx_f, bmp = n("ShaderNodeTexCoord"), n("ShaderNodeTexWave"), n("ShaderNodeTexNoise"), n("ShaderNodeMix"), n("ShaderNodeBump")
    if obj is not None: tc_l.object = obj
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = "BANDS", ("DIAGONAL" if is_shirt else "Z"), (6.8 if is_shirt else 8.4), (5.2 if is_shirt else 6.4), 3.5
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value, mx_f.data_type, mx_f.blend_type, mx_f.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (14.0 if is_shirt else 16.0), 5.0, 0.62, "FLOAT", "MIX", (0.38 if is_shirt else 0.34), bmp_str, bmp_d
    _links(nt, ((tc_l.outputs["Object"], wv.inputs["Vector"]), (tc_l.outputs["Object"], ns_f.inputs["Vector"]), (wv.outputs["Fac"], mx_f.inputs[2]), (ns_f.outputs["Fac"], mx_f.inputs[3]), (mx_f.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"])))
    if norm_prev is not None: nt.links.new(norm_prev, bmp.inputs["Normal"])
    _set_many(bsdf, (("Roughness", 0.94), ("Specular IOR Level", spec), ("Coat Weight", 0.0), ("Sheen Weight", 0.22 if is_shirt else 0.24), ("Sheen Roughness", 0.84), ("Sheen Tint", (0.18, 0.24, 0.34, 1.0) if is_shirt else (0.36, 0.38, 0.42, 1.0))))
    if is_shirt:
        geo, bf, mx_sh, sz_c, mr_c, mx_bf, m_sh = (n(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMath"))
        mr_c.clamp, mr_c.inputs["From Min"].default_value, mr_c.inputs["From Max"].default_value, mx_bf.data_type, mx_bf.clamp_factor, m_sh.operation, m_sh.inputs[1].default_value, mx_bf.inputs[6].default_value, mx_bf.inputs[7].default_value = True, 1.34, 1.42, "RGBA", True, "MULTIPLY", 0.18, (0.011, 0.017, 0.028, 1.0), (0.050, 0.076, 0.114, 1.0)
        _set_many(bf, (("Roughness", 0.94), ("Specular IOR Level", 0.03), ("Coat Weight", 0.0), ("Emission Strength", 0.0))); _links(nt, ((tc_l.outputs["Object"], sz_c.inputs["Vector"]), (sz_c.outputs["Z"], mr_c.inputs["Value"]), (mr_c.outputs["Result"], mx_bf.inputs[0]), (mx_bf.outputs[2], bf.inputs["Base Color"]), (mr_c.outputs["Result"], m_sh.inputs[0]), (m_sh.outputs["Value"], bf.inputs["Sheen Weight"]), (geo.outputs["Backfacing"], mx_sh.inputs[0]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (bf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])))
    else: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
def _patch_hair_mat(mat: Any, role: str) -> int:
    """CHIANG dark-brown melanin + DiffFloor + HairRootFeather_Mix + HairInfo.Random roughness/melanin variation."""
    nt, cnt, (params, r_rng, m_rng, tint, diff_rgb, diff_fac) = mat.node_tree, 0, _HAIR_SPECS[role]
    hi = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None) or nt.nodes.new("ShaderNodeHairInfo")
    for nd in list(nt.nodes):
        if nd.type != "BSDF_HAIR_PRINCIPLED": continue
        nd.model = "CHIANG"; _set_many(nd, params)
        if role in ("head", "baby"):
            [nt.nodes.remove(old) for old_nm in ("P16_HairRandRough", "P16_HairRandMel") if (old := nt.nodes.get(old_nm)) is not None]
            mr_r, mr_m = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange"); mr_r.name, mr_m.name, mr_r.clamp, mr_m.clamp = "P16_HairRandRough", "P16_HairRandMel", True, True
            mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value, mr_m.inputs["To Min"].default_value, mr_m.inputs["To Max"].default_value = float(r_rng[0]), float(r_rng[1]), float(m_rng[0]), float(m_rng[1])
            [nt.links.remove(lk) for sk in (nd.inputs.get("Roughness"), nd.inputs.get("Melanin")) if sk is not None for lk in list(sk.links)]
            _links(nt, ((hi.outputs["Random"], mr_r.inputs["Value"]), (mr_r.outputs["Result"], nd.inputs["Roughness"]), (hi.outputs["Random"], mr_m.inputs["Value"]), (mr_m.outputs["Result"], nd.inputs["Melanin"])))
        else:
            if not _patch_mr(nd.inputs.get("Roughness"), *r_rng): _set_in(nd, "Roughness", 0.5 * (r_rng[0] + r_rng[1]))
            if not _patch_mr(nd.inputs.get("Melanin"), *m_rng): _set_in(nd, "Melanin", m_rng[0])
        if (s_t := nd.inputs.get("Tint")) is not None:
            if s_t.is_linked and s_t.links[0].from_node.type == "MIX": s_t.links[0].from_node.inputs[6].default_value = s_t.links[0].from_node.inputs[7].default_value = tint
            else: s_t.default_value = tint
        diff = nt.nodes.get("P16_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.name, diff.inputs["Color"].default_value = "P16_HairDiffFloor", diff_rgb
        if (mix_d := nt.nodes.get("P16_HairDiffMix")) is None:
            dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]; [nt.links.remove(lk) for lk in list(nd.outputs["BSDF"].links)]
            mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P16_HairDiffMix"; _links(nt, ((nd.outputs["BSDF"], mix_d.inputs[1]), (diff.outputs["BSDF"], mix_d.inputs[2])) + tuple((mix_d.outputs["Shader"], ds) for ds in dsts))
        mix_d.inputs[0].default_value = diff_fac
        if role == "head" and nt.nodes.get("P16_HairRootFeather_Mix") is None:
            mr, tr, mix_r = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader")); mr.name, tr.name, mix_r.name = "P16_HairRootFeather_MR", "P16_HairRootFeather_Tr", "P16_HairRootFeather_Mix"
            mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "SMOOTHSTEP", True, 0.015, 0.115
            dsts = [lk.to_socket for lk in list(mix_d.outputs["Shader"].links)]; [nt.links.remove(lk) for lk in list(mix_d.outputs["Shader"].links)]
            _links(nt, ((hi.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]), (tr.outputs["BSDF"], mix_r.inputs[1]), (mix_d.outputs["Shader"], mix_r.inputs[2])) + tuple((mix_r.outputs["Shader"], ds) for ds in dsts))
        if role in ("lash", "brow"):
            for mnd in (m for m in nt.nodes if m.type == "OUTPUT_MATERIAL"): [nt.links.remove(lk) for lk in list(mnd.inputs["Surface"].links)]; nt.links.new(mix_d.outputs["Shader"], mnd.inputs["Surface"])
        cnt += 1
    return cnt
def _polish_wardrobe_geo_and_hair(hero: dict[str, Any]) -> dict[str, int]:
    """Natural slim sleeves, zero waistband sliver, true 1.0x hair radius + tapered sideburns & brows/lashes."""
    body, shirt, pockets, jeans, jst, rig = (hero.get(k) for k in ("body", "shirt", "pockets", "jeans", "jeans_stitch", "rig"))
    hair, babyhair, brows, lashes, scalp_cap = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "scalp_cap"))
    if body is not None and body.type == "MESH":
        for m_msk in (m for m in body.modifiers if m.type == "MASK" and (mvg := body.vertex_groups.get(m.vertex_group)) is not None):
            if "shirt" in (m_msk.name.lower() + " " + m_msk.vertex_group.lower()) and (rm := [v.index for v in body.data.vertices if float(v.co.z) > 1.482 and math.hypot(float(v.co.x), float(v.co.y) + 0.010) < 0.088]): body.vertex_groups[m_msk.vertex_group].remove(rm)
        if (mod := body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.015, mod_name="UnderClothes_Shrink")) is not None:
            if (uvg := body.vertex_groups.get(mod.vertex_group)) is not None and (lg_s := [v.index for v in body.data.vertices if 0.065 < float(v.co.z) < 1.115 and abs(float(v.co.x)) < 0.255]): uvg.add(lg_s, 1.0, "REPLACE")
            mod.strength, mod.show_viewport, mod.show_render = -0.015, True, True
            if (ai := next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None)) is not None and (ci := next((i for i, m in enumerate(body.modifiers) if m == mod), None)) is not None and ci > ai: body.modifiers.move(ci, ai)
    for am in (m for o in (shirt, pockets, jeans) if o is not None for m in o.modifiers if m.type == "ARMATURE"): am.use_deform_preserve_volume = True
    if shirt is not None and getattr(shirt, "data", None) is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None:
        sol.use_rim, sol.use_rim_only, sol.thickness, sol.offset = True, True, 0.0024, 0.0
        rm = bpy.data.materials.get("Mat_P16_CollarRim_Dark") or bpy.data.materials.new("Mat_P16_CollarRim_Dark"); rm.use_nodes = True; rnt = rm.node_tree; rnt.nodes.clear()
        ro, rb = rnt.nodes.new("ShaderNodeOutputMaterial"), rnt.nodes.new("ShaderNodeBsdfPrincipled"); _set_many(rb, _SHIRT_BF_DARK); rnt.links.new(rb.outputs["BSDF"], ro.inputs["Surface"])
        if shirt.data.materials.find(rm.name) < 0: shirt.data.materials.append(rm)
        if hasattr(sol, "material_offset_rim"): sol.material_offset_rim = shirt.data.materials.find(rm.name)
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p16_slim_v2"):
        bm, cuff_sv = bmesh.new(), []; bm.from_mesh(shirt.data)
        _pt = lambda bn, fb: np.array(rig.data.bones[bn].head_local[:], dtype=np.float64) if (rig and bn in rig.data.bones) else np.array(fb, dtype=np.float64)
        segs = [(sgn, _pt(f"upperarm01.{s}", (sgn * 0.1875, -0.0198, 1.4035)), _pt(f"lowerarm01.{s}", (sgn * 0.3547, -0.0198, 1.2130)), _pt(f"wrist.{s}", (sgn * 0.4859, -0.2049, 1.0884))) for sgn, s in ((1.0, "L"), (-1.0, "R"))]
        for v in bm.verts:
            x0, y0, z0, ax0 = float(v.co.x), float(v.co.y), float(v.co.z), abs(float(v.co.x))
            if z0 > 1.415 and ax0 < 0.145 and (w_col := _ss_f(1.415, 1.458, z0) * (1.0 - _ss_f(0.105, 0.145, ax0))) > 1e-4:
                w_bk = _ss_f(0.008, 0.042, y0); z_cap = 1.495 * (1.0 - w_bk) + 1.502 * w_bk
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.28 * (1.0 - w_bk) + 0.16 * w_bk)
                dy = y0 + 0.014; r_xy = math.hypot(x0, dy); r_tgt = 0.072 * (1.0 - w_bk) + 0.058 * w_bk
                if 1e-5 < r_xy < r_tgt and y0 > -0.068: sc = 1.0 + (r_tgt / r_xy - 1.0) * w_col * _ss_f(-0.068, -0.024, y0); v.co.x, v.co.y = x0 * sc, -0.014 + dy * sc
                elif r_xy > r_tgt + 0.005 and y0 > -0.048 and z0 > 1.452: sc = 1.0 - (1.0 - (r_tgt + 0.004) / r_xy) * w_col * _ss_f(-0.048, -0.012, y0) * _ss_f(1.452, 1.490, z0) * 0.58; v.co.x, v.co.y = x0 * sc, -0.014 + dy * sc
            elif 0.96 < z0 < 1.425 and ax0 < 0.215 and (wt := _ss_f(0.96, 1.03, z0) * (1.0 - _ss_f(1.36, 1.425, z0)) * (1.0 - _ss_f(0.165, 0.215, ax0))) > 1e-4 and (rt := math.hypot(x0, dy := y0 + 0.025)) > 1e-4:
                fld = wt * (0.0052 + 0.0028 * (0.60 * math.sin(z0 * 24.0 + x0 * 18.0) + 0.40 * math.cos(z0 * 38.0 - x0 * 22.0)))
                v.co.x += (x0 / rt) * fld * 0.65; v.co.y += (dy / rt) * fld
            if ax0 >= 0.210:
                sgn = 1.0 if x0 >= 0.0 else -1.0; _, ua, el, wr = segs[0] if sgn > 0.0 else segs[1]; p, ab1, ab2 = np.array((x0, y0, z0)), el - ua, wr - el
                t1, t2 = float(np.clip(np.dot(p - ua, ab1) / max(1e-8, float(np.dot(ab1, ab1))), 0.0, 1.0)), float(np.clip(np.dot(p - el, ab2) / max(1e-8, float(np.dot(ab2, ab2))), 0.0, 1.0))
                d1, d2 = p - (ua + t1 * ab1), p - (el + t2 * ab2); r1, r2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2)); r, d, ta = (r1, d1, t1 * 0.5) if r1 <= r2 else (r2, d2, 0.5 + t2 * 0.5)
                if 1e-4 < r <= 0.125 and (ws := _ss_f(0.210, 0.255, ax0) * (1.0 - _ss_f(0.105, 0.125, r))) > 1e-4:
                    rd, w_cuff = d / r, _ss_f(0.74, 0.96, ta); w_ease = ws * (1.0 - w_cuff); w_fld = w_ease * _ss_f(0.16, 0.26, ta) * (1.0 - _ss_f(0.72, 0.84, ta))
                    ls = 0.0098 * w_ease + 0.0074 * ws * w_cuff + 0.0012 * w_fld * math.sin(ta * 8.0 + 0.6 * sgn)
                    v.co.x += float(rd[0] * ls); v.co.y += float(rd[1] * ls); v.co.z += float(rd[2] * ls - 0.0042 * w_ease * max(0.0, -float(rd[2])))
                    if ta > 0.72: cuff_sv.append(v)
            elif z0 < 1.015 and ax0 < 0.220:
                w_hm = (1.0 - _ss_f(0.945, 1.015, z0)) * (1.0 - _ss_f(0.185, 0.220, ax0))
                z_flat = 0.934 + 0.004 * (1.0 - _ss_f(-0.02, 0.05, y0))
                if z0 < z_flat:
                    v.co.z = z0 + (z_flat - z0) * (0.94 * (1.0 - _ss_f(0.16, 0.215, ax0)))
                elif z0 < 0.985:
                    v.co.z += max(0.0, (0.934 - 0.869) * 0.24 * w_hm * (1.0 - _ss_f(0.04, 0.14, ax0)))
                if (rh := math.hypot(x0, dy := y0 + 0.020)) > 1e-4:
                    v.co.x += (x0 / rh) * (0.0055 * w_hm); v.co.y += (dy / rh) * (0.0065 * w_hm)
        if (sv := [v for v in bm.verts if v.co.z > 1.420 and abs(v.co.x) < 0.115 and math.hypot(v.co.x, v.co.y + 0.014) < 0.115]): bmesh.ops.smooth_vert(bm, verts=sv, factor=0.42, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        if cuff_sv: bmesh.ops.smooth_vert(bm, verts=cuff_sv, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p16_slim_v2"] = True
        sp5 = shirt.vertex_groups.get("spine05")
        leg_vgs = [(vg, shirt.vertex_groups.get(f"pelvis.{s}") or sp5) for s in ("L", "R") for nm in (f"upperleg01.{s}", f"upperleg02.{s}") if (vg := shirt.vertex_groups.get(nm)) is not None]
        for v in (u for u in shirt.data.vertices if float(u.co.z) < 1.045):
            for lvg, pvg in leg_vgs:
                try: w0 = lvg.weight(v.index)
                except RuntimeError: w0 = 0.0
                if w0 > 1e-4:
                    lvg.add([v.index], w0 * 0.10, "REPLACE")
                    if pvg is not None: pvg.add([v.index], w0 * 0.90, "ADD")
    for ob in (shirt, pockets):
        if ob is None or ob.type != "MESH" or (ob.data.shape_keys and "SeatedHemLift" in ob.data.shape_keys.key_blocks): continue
        if not ob.data.shape_keys: ob.shape_key_add(name="Basis", from_mix=False)
        sk = ob.shape_key_add(name="SeatedHemLift", from_mix=False); sk.value = 0.0; n_v = len(ob.data.vertices); co = np.empty(n_v * 3, dtype=np.float32); ob.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3); x0, y0, z0 = co[:, 0], co[:, 1], co[:, 2]
        w_t, w_fr = 1.0 - _ss_np(0.195, 0.240, np.abs(x0)), 1.0 - _ss_np(-0.015, 0.085, y0); z_top, z_fl = 1.180, 0.942 + 0.010 * w_fr; u = np.clip((z0 - 0.875) / (z_top - 0.875), 0.0, 1.0); dst = co.copy()
        w_hem = (1.0 - _ss_np(0.955, 1.065, z0)) * w_t; r_w = np.hypot(x0, y0 + 0.020); hug = np.where(r_w > 1e-4, np.maximum(0.84, 1.0 - 0.012 * w_hem / np.maximum(1e-4, r_w)), 1.0)
        dst[:, 0] = x0 * hug; dst[:, 1] = -0.020 + (y0 + 0.020) * hug; dst[:, 2] = z0 + (np.where(z0 < z_top, np.maximum(z0, z_fl + (z_top - z_fl) * (u ** 0.92)), z0) - z0) * w_t
        if ob is shirt:
            bm_h = bmesh.new(); bm_h.from_mesh(ob.data); bm_h.verts.ensure_lookup_table(); [setattr(v, "co", dst[v.index]) for v in bm_h.verts]
            if (hv := [v for v in bm_h.verts if float(z0[v.index]) < 1.06 and float(w_t[v.index]) > 0.5]): [bmesh.ops.smooth_vert(bm_h, verts=hv, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(3)]
            dst = np.array([v.co[:] for v in bm_h.verts], dtype=np.float32); bm_h.free()
        sk.data.foreach_set("co", dst.ravel())
    for ob, keep_main in ((jeans, True), (jst, False)):
        if ob is None or ob.type != "MESH" or ob.get("_p16_waist_ok"): continue
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); vis, comps = set(), []
        for v in bm.verts:
            if v.index in vis: continue
            q, comp = deque([v]), []; vis.add(v.index)
            while q:
                cur = q.popleft(); comp.append(cur)
                for e in cur.link_edges:
                    if (ov := e.other_vert(cur)).index not in vis: vis.add(ov.index); q.append(ov)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        if (td := [u for c in (comps[1:] if keep_main else comps) if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]): bmesh.ops.delete(bm, geom=td, context="VERTS")
        for v in bm.verts:
            x0, y0, z = float(v.co.x), float(v.co.y), float(v.co.z)
            if z > 0.945 and (r := math.hypot(x0, dy := y0 + 0.02)) > 1e-5:
                sc = max(0.02, r - (0.008 * _ss_f(0.945, 0.995, z) + 0.014 * _ss_f(0.995, 1.055, z))) / r; v.co.x, v.co.y = x0 * sc, -0.02 + dy * sc
            elif keep_main and 0.09 < z < 0.94:
                cx = math.copysign(0.102, x0) * (1.0 - _ss_f(0.72, 0.86, z)); dx, dy = x0 - cx, y0 + 0.02; rl = math.hypot(dx, dy)
                if rl > 1e-4:
                    w_hip, w_kn, w_cf = _ss_f(0.70, 0.84, z) * (1.0 - _ss_f(0.90, 0.94, z)), _ss_f(0.38, 0.48, z) * (1.0 - _ss_f(0.55, 0.65, z)), _ss_f(0.11, 0.20, z) * (1.0 - _ss_f(0.38, 0.46, z))
                    f_hip = w_hip * 0.0042 * (0.55 * math.sin(z * 42.0 - abs(x0) * 34.0 + y0 * 14.0) + 0.45 * math.cos(z * 62.0 + x0 * 24.0))
                    f_kn = w_kn * 0.0044 * (0.60 * math.sin((z - 0.51) * 78.0 + y0 * 18.0) + 0.40 * math.cos((z - 0.51) * 118.0 - dx * 26.0))
                    f_cf = w_cf * (0.0036 + 0.0030 * math.sin(z * 28.0 + math.atan2(dy, dx) * 3.0))
                    d_out = max(0.0042, 0.0068 + 0.0020 * math.sin(z * 26.0 + x0 * 20.0) + f_hip + f_kn + f_cf)
                    v.co.x += (dx / rl) * d_out; v.co.y += (dy / rl) * d_out
        bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob["_p16_waist_ok"] = True
        if keep_main and ob.modifiers.get("Goyal_JeansSolidify") is None:
            js = ob.modifiers.new("Goyal_JeansSolidify", "SOLIDIFY"); js.thickness, js.offset, js.use_rim = 0.0035, 1.0, True
            if (ai := next((i for i, m in enumerate(ob.modifiers) if m.type == "ARMATURE"), None)) is not None: ob.modifiers.move(len(ob.modifiers) - 1, ai)
    st = {"hair_curves": 0, "brows": 0, "lashes": 0}
    for ob, bridge in ((hair, True), (babyhair, False)):
        if ob is None or ob.type != "CURVES" or ob.get("_p16_hair_v1"): continue
        pos_d = ob.data.attributes["position"].data; buf = np.empty(len(pos_d) * 3, dtype=np.float32); pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3)
        n_c = len(ob.data.curves); offs = np.empty(n_c + 1, dtype=np.int32); ob.data.curve_offset_data.foreach_get("value", offs); lens = np.diff(offs); cid = np.repeat(np.arange(n_c, dtype=np.int32), lens)
        t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
        h_c = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32)
        r0, tip0 = pts[offs[:-1]][cid], pts[offs[1:] - 1][cid]
        w_sb = np.maximum(_ss_np(0.050, 0.062, np.abs(r0[:, 0])) * (1.0 - _ss_np(1.645, 1.670, r0[:, 2])) * _ss_np(0.032, 0.056, -r0[:, 1]), _ss_np(0.050, 0.062, np.abs(tip0[:, 0])) * (1.0 - _ss_np(1.645, 1.670, tip0[:, 2])) * _ss_np(0.032, 0.056, -tip0[:, 1]))
        if bridge:
            dx_p = pts[:, 0] - _X_PART
            pts[:, 0] += -(dx_p - h_c * 0.0085) * (np.maximum(_ss_np(-0.015, 0.008, pts[:, 1]) * (0.24 + 0.30 * _ss_np(1.640, 1.710, pts[:, 2])), 0.52 * _ss_np(1.700, 1.725, pts[:, 2]) * _ss_np(-0.032, -0.008, pts[:, 1])) * (1.0 - _ss_np(0.001, 0.018, np.abs(dx_p))))
            pos_d.foreach_set("vector", pts.astype(np.float32).ravel())
        if (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad)
            w_tp = np.maximum(_ss_np(0.044, 0.080, -pts[:, 1]), _ss_np(0.054, 0.072, np.abs(pts[:, 0])) * (1.0 - _ss_np(1.640, 1.685, pts[:, 2])) * _ss_np(0.026, 0.055, -pts[:, 1])) * (1.0 - _ss_np(0.0, 0.50, t_pt))
            rad = np.maximum(np.float32(1.2e-5), rad * np.minimum(1.0 - (1.0 - (0.22 + 0.06 * h_c)) * w_tp, 1.0 - (1.0 - (0.18 * (1.0 - _ss_np(0.18, 0.88, t_pt)) + 0.05 * _ss_np(0.18, 0.88, t_pt))) * w_sb))
            ra.data.foreach_set("value", rad.astype(np.float32)); st["hair_curves"] += int(len(rad))
        ob.data.update_tag(); ob["_p16_hair_v1"] = True
    for k, ob, sc_val, tag in (("brows", brows, 1.24, "_p16_brow_sc"), ("lashes", lashes, 1.75, "_p16_lash_sc")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", np.maximum(np.float32(1.2e-5), rad * np.float32(sc_val)).astype(np.float32)); ob.data.update_tag(); ob[tag] = True; st[k] = int(len(rad))
    if scalp_cap is not None and scalp_cap.type == "MESH" and (sa := scalp_cap.data.attributes.get("scalp_alpha")) is not None:
        n_v = len(scalp_cap.data.vertices); buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf); co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); buf[co.reshape(n_v, 3)[:, 1] > 0.0] = 1.0; sa.data.foreach_set("value", buf); scalp_cap.data.update()
    return st
def apply_hero_shaders(hero: dict[str, Any], col: Any = None) -> dict[str, Any]:
    """Apply all S3-16 hero shaders: hide legacy meshes, jet-black pupils, warm skin, 2K shirt/trousers & hair."""
    hidden, tear_m = hide_legacy_meshes(hero), list(hero.get("tear_meniscus") or ())
    body, eyes, shirt, jeans, scalp_cap = (hero.get(k) for k in ("body", "eyes", "shirt", "jeans", "scalp_cap"))
    hair, babyhair, brows, lashes, stubble = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "stubble"))
    for ob in [eyes, lashes, brows] + tear_m + [o for o in (hero.get("objects") or ()) if o and any(t in o.name.lower() for t in ("lash", "brow", "tear", "eye"))]:
        if ob is not None and hasattr(ob, "visible_shadow"): ob.visible_shadow = False
    eye_skin = patch_eyes_and_skin(body, eyes, tear_m)
    for sh_m in {m for m in (bpy.data.materials.get("Mat_Goyal_Mahogany_Overshirt"), shirt.data.materials[0] if (shirt and getattr(shirt, "data", None) and len(shirt.data.materials) >= 1) else None) if m and m.node_tree}: _rebuild_woven_garment_mat(sh_m, shirt, _SHIRT_NAVY, 18.0, 2.0, 0.05, 0.62, 0.0042, 0.48, True)
    for jn_m in {m for m in (bpy.data.materials.get("Mat_Goyal_RawIndigo_Jeans"), jeans.data.materials[0] if (jeans and getattr(jeans, "data", None) and len(jeans.data.materials) >= 1) else None) if m and m.node_tree}: _rebuild_woven_garment_mat(jn_m, jeans, _TROUSER_GREY, 24.0, 2.8, 0.04, 0.72, 0.0055, 0.40, False)
    if (pockets := hero.get("pockets")) is not None and pockets.data:
        for nd in (n for m in pockets.data.materials if m and m.node_tree and ("topstitch" in m.name.lower() or "button" in m.name.lower()) for n in m.node_tree.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and not n.inputs[6].is_linked and not n.inputs[7].is_linked): nd.inputs[6].default_value, nd.inputs[7].default_value = (0.032, 0.052, 0.084, 1.0), (0.064, 0.098, 0.148, 1.0)
    head_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS] + [m for ob in (hair, babyhair) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    face_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_FACE_MATS] + [m for ob in (brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    h_cnt, f_cnt = sum(_patch_hair_mat(m, "baby" if "baby" in m.name.lower() else "head") for m in head_mats), sum(_patch_hair_mat(m, "lash" if "lash" in m.name.lower() else ("brow" if "brow" in m.name.lower() else "stubble")) for m in face_mats)
    for nd in (n for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])) if m and m.node_tree} for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Base Color", (0.058, 0.040, 0.028, 1.0)), ("Specular IOR Level", 0.06), ("Coat Weight", 0.0), ("Roughness", 0.86)))
    return {"hidden_legacy": hidden, "eye_skin": eye_skin, "hair_mats": h_cnt, "face_hair_mats": f_cnt, "geo": _polish_wardrobe_geo_and_hair(hero), "col": getattr(col, "name", None)}
