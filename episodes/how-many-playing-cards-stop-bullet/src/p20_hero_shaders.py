"""p20_hero_shaders.py — S3-20 Day-1 Hero Shaders: Jet-Black Pupils, Warm Skin, 2K Woven Cotton & Ellipsoidal Espresso Hair (<= 280L)."""
from __future__ import annotations
from collections import deque
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets  # noqa: E402
PERM_HIDE_TOKENS, _NO_SHADOW_TOKENS = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt"), ("high-poly", "cornea", "meniscus", "lash", "brow")
_SCLERA_IVORY, _SHIRT_SLATE, _TROUSER_CHARCOAL = (0.94, 0.91, 0.88, 1.0), (0.044, 0.072, 0.126, 1.0), (0.024, 0.028, 0.034, 1.0)
_SHIRT_SHEEN_NAVY = (0.052, 0.105, 0.225, 1.0)
_SHIRT_BF_LIFT = (("Base Color", (0.028, 0.048, 0.086, 1.0)), ("Roughness", 0.86), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.0), ("Sheen Tint", _SHIRT_SHEEN_NAVY), ("Coat Weight", 0.0), ("Emission Strength", 0.0))
_X_PART, _HEAD_C = -0.036, np.array((0.0, -0.055, 1.655), dtype=np.float32)
_HAIR_HEAD_MATS, _HAIR_FACE_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"), ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_HAIR_SPECS: dict[str, tuple[Any, ...]] = {
    "head": ((("IOR", 1.48), ("Coat", 0.04), ("Offset", 0.060), ("Radial Roughness", 0.56), ("Melanin Redness", 0.14), ("Random Roughness", 0.24), ("Random Color", 0.18)), (0.42, 0.58), (0.72, 0.90), (0.44, 0.30, 0.20, 1.0), (0.022, 0.013, 0.008, 1.0), 0.38),
    "baby": ((("IOR", 1.48), ("Coat", 0.03), ("Offset", 0.060), ("Radial Roughness", 0.58), ("Melanin Redness", 0.14), ("Random Roughness", 0.24), ("Random Color", 0.18)), (0.44, 0.60), (0.74, 0.90), (0.42, 0.28, 0.19, 1.0), (0.022, 0.013, 0.008, 1.0), 0.40),
    "brow": ((("IOR", 1.48), ("Coat", 0.0), ("Radial Roughness", 0.48), ("Melanin Redness", 0.10)), (0.38, 0.46), (0.76, 0.86), (0.64, 0.48, 0.36, 1.0), (0.016, 0.009, 0.005, 1.0), 0.45),
    "lash": ((("IOR", 1.48), ("Coat", 0.0), ("Radial Roughness", 0.44), ("Melanin Redness", 0.10)), (0.38, 0.46), (0.94, 0.99), (0.76, 0.68, 0.60, 1.0), (0.004, 0.002, 0.001, 1.0), 0.60),
    "stubble": ((("IOR", 1.48), ("Coat", 0.04), ("Radial Roughness", 0.46), ("Melanin Redness", 0.10)), (0.38, 0.48), (0.72, 0.84), (0.68, 0.54, 0.42, 1.0), (0.018, 0.010, 0.006, 1.0), 0.35),
}
_ss_f = lambda e0, e1, x: (t := max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0)))) * t * (3.0 - 2.0 * t)
_ss_np = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)
def _set_in(nd: Any, nm: str, val: Any) -> None:
    if (s := nd.inputs.get(nm) or next((i for i in nd.inputs if i.name == nm), None)) is not None and not s.is_linked: s.default_value = val
def _set_many(nd: Any, pairs: tuple[tuple[str, Any], ...]) -> None: [_set_in(nd, nm, val) for nm, val in pairs]
def _links(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None: [nt.links.new(a, b) for a, b in pairs]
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
    rig, us, hid = hero.get("rig"), hero.get("undershirt"), 0
    for ob in set(hero.get("objects") or ()) | set(bpy.data.objects) | (set(rig.children_recursive) if rig else set()) | (set(col.objects) if (col and hasattr(col, "objects")) else set()):
        if ob is not None and ob.type != "CURVES" and (ob == us or any(t in ob.name.lower() for t in PERM_HIDE_TOKENS)):
            if ob.animation_data is not None: ob.animation_data_clear()
            ob.hide_render = ob.hide_viewport = True; hid += 1
    return hid
def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None) -> None:
    [nt.nodes.remove(o) for nm in ("P20_ScleraAO", "P20_ScleraAO_MR", "P20_ScleraAO_Mul", "P14_ScleraAO", "P14_ScleraAO_MR", "P14_ScleraAO_Mul") if (o := nt.nodes.get(nm)) is not None]
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
    ao.name, mr.name, mul.name, ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value, mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = "P20_ScleraAO", "P20_ScleraAO_MR", "P20_ScleraAO_Mul", 8, False, False, 0.036, True, 0.42, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    [nt.links.remove(lk) for lk in list(dst_sock.links)]
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = _SCLERA_IVORY
    _links(nt, ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)))
def _splice_bump(nt: Any, norm_s: Any, pref: str, tc_obj: Any, sc: float, dw: float, bs: float, bd: float) -> None:
    cur = norm_s
    while cur is not None and cur.is_linked and cur.links[0].from_node.name.startswith(pref): cur = cur.links[0].from_node.inputs.get("Normal")
    prev_n = cur.links[0].from_socket if (cur is not None and cur.is_linked) else None; [nt.nodes.remove(n) for n in [x for x in nt.nodes if x.name.startswith(pref)]]; [nt.links.remove(lk) for lk in list(norm_s.links)]
    tc, mp, wv, ns, mx, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
    tc.name, mp.name, wv.name, ns.name, mx.name, bmp.name = f"{pref}TC", f"{pref}Map", f"{pref}Wave", f"{pref}Noise", f"{pref}Mix", f"{pref}Bump"
    if tc_obj is not None: tc.object = tc_obj
    mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value, wv.wave_type, wv.bands_direction, mx.data_type, mx.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (1.6, 1.4, 0.9), (0.35, -0.25, 0.55), "BANDS", "DIAGONAL", "FLOAT", 0.45, bs, bd
    _set_many(wv, (("Scale", sc), ("Distortion", dw), ("Detail", 3.0))); _set_many(ns, (("Scale", 12.0), ("Detail", 4.0), ("Roughness", 0.55)))
    _links(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wv.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (wv.outputs["Fac"], mx.inputs[2]), (ns.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"])))
    if prev_n is not None: nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], norm_s)
def warm_grade_mpfb_skin(body: Any) -> dict[str, int]:
    """Warm MPFB skin (`Rough 0.44, Spec 0.40, SSS 0.28`, zero waxy clearcoat) & matte lips."""
    st = {"skin": 0, "lips": 0}
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, nt = mat.name.lower(), mat.node_tree
        gam, hsv = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None), nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
        if "lip" in low:
            if gam is not None: _set_in(gam, "Gamma", 1.18)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.08), ("Value", 0.72)))
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED": _unlink_set(nt, nd, "Coat Weight", 0.0); _set_many(nd, (("Specular IOR Level", 0.18), ("Subsurface Weight", 0.26))); _unlink_set(nt, nd, "Subsurface Scale", 0.0045); (_set_in(nd, "Roughness", 0.52) if not _patch_mr(nd.inputs.get("Roughness"), 0.48, 0.58) else None); st["lips"] += 1
                elif nd.name == "Hero_Lip_AO_Mix": _patch_mr(nd.inputs[0], 0.82, 1.0)
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            if gam is not None: _set_in(gam, "Gamma", 1.18)
            if hsv is not None: _set_many(hsv, (("Hue", 0.494), ("Saturation", 1.18), ("Value", 0.77)))
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket; nt.links.remove(nd.inputs["Base Color"].links[0]); g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation"); g2.inputs["Gamma"].default_value = 1.18; _set_many(h2, (("Hue", 0.494), ("Saturation", 1.18), ("Value", 0.77))); _links(nt, ((src_s, g2.inputs["Color"]), (g2.outputs["Color"], h2.inputs["Color"]), (h2.outputs["Color"], nd.inputs["Base Color"])))
                    _unlink_set(nt, nd, "Coat Weight", 0.0); _unlink_set(nt, nd, "Subsurface Scale", 0.0050); _set_many(nd, (("IOR", 1.38), ("Specular IOR Level", 0.38), ("Sheen Weight", 0.04), ("Subsurface Weight", 0.32), ("Subsurface Radius", (1.0, 0.34, 0.19))))
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.42, 0.49): _set_in(nd, "Roughness", 0.45)
                    st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": _set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name in ("Hero_Bump_Pores", "Hero_Bump_Grain"): _set_many(nd, (("Strength", 0.36 if "Pores" in nd.name else 0.16), ("Distance", 0.00048 if "Pores" in nd.name else 0.00036)))
                elif nd.type == "MIX" and nd.name == "Hero_RootShadow_Tint" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.16, 0.12, 0.10, 1.0)
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked: orig = float(mat.get("_p20_rs_orig", nd.inputs[1].default_value)); mat["_p20_rs_orig"] = orig; nd.inputs[1].default_value = orig * 0.03
    return st
def patch_eyes_and_skin(body: Any, eyes: Any, tear_m: list[Any]) -> dict[str, int]:
    """Pure jet-black pupil bypass (`Diffuse(0,0,0)`, inner `Spec=0.02`, cornea `LW<=0.045, R=0.004`) & warm skin."""
    st, eye_mats = {"eyes": 0}, {m for m in bpy.data.materials if m and m.node_tree and ("high-poly" in m.name.lower() or any(n.type == "GROUP" and n.inputs.get("EyeWhiteColor") for n in m.node_tree.nodes))}
    if eyes is not None and getattr(eyes, "data", None) is not None:
        if hasattr(eyes, "visible_shadow"): eyes.visible_shadow = False
        eye_mats.update(m for m in eyes.data.materials if m and m.node_tree)
    for mat in eye_mats:
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
            if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked: ew.default_value = _SCLERA_IVORY; st["eyes"] += 1
            _set_many(nd, (("PupilSize", 0.45), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.032, 0.012, 0.003, 1.0)), ("IrisMinorColor", (0.008, 0.003, 0.001, 1.0)), ("IrisSection4Color", (0.001, 0.0005, 0.0005, 1.0)), ("Clearcoat", 0.0)))
            ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree; [gnt.nodes.remove(x) for x in [n for n in gnt.nodes if n.name.startswith(("P20_JetBlackPupil_", "P18_JetBlackPupil_", "P14_JetBlackPupil_", "V21_JetBlackPupil_"))]]
                for gn in (n for n in gnt.nodes if n.type == "BSDF_PRINCIPLED"): _unlink_set(gnt, gn, "Specular IOR Level", 0.02); _unlink_set(gnt, gn, "Coat Weight", 0.0); _unlink_set(gnt, gn, "Emission Strength", 0.0)
                if (pm_nd := gnt.nodes.get("Math")) is not None and pm_nd.type == "MATH": pm_nd.operation = "LESS_THAN"
                p_mask = pm_nd.outputs["Value"] if pm_nd is not None else (fs.links[0].from_socket if (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked else None)
                ib, lmix = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_mask is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader"); blk.name, pmix.name, blk.inputs["Color"].default_value = "P20_JetBlackPupil_BSDF", "P20_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0)
                    [gnt.links.remove(lk) for lk in list(lmix.inputs[2].links)]; _links(gnt, ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2]))); st["eyes"] += 1
                if (omix := gnt.nodes.get("Hero_Cornea_OMix")) is not None:
                    oc = gnt.nodes.get("P20_CorneaClamp") or gnt.nodes.get("P14_CorneaClamp"); src_s = oc.inputs["Value"].links[0].from_socket if (oc and oc.inputs["Value"].is_linked) else (omix.inputs[0].links[0].from_socket if omix.inputs[0].is_linked else None)
                    oc = oc or gnt.nodes.new("ShaderNodeClamp"); oc.name, oc.inputs["Min"].default_value, oc.inputs["Max"].default_value = "P20_CorneaClamp", 0.0, 0.042
                    if src_s is not None: [gnt.links.remove(lk) for lk in list(oc.inputs["Value"].links) + list(omix.inputs[0].links)]; _links(gnt, ((src_s, oc.inputs["Value"]), (oc.outputs["Result"], omix.inputs[0])))
                for nm, k, v in (("Hero_Cornea_LW", "Blend", 0.032), ("Hero_Cornea_Fr", "IOR", 1.028), ("Hero_Cornea_Gl", "Color", (1.0, 1.0, 1.0, 1.0)), ("Hero_Cornea_Gl", "Roughness", 0.004)):
                    if (gn := gnt.nodes.get(nm)) is not None: _set_in(gn, k, v)
                if (col_m := gnt.nodes.get("Hero_Iris_Collarette_Mix")) is not None and not col_m.inputs[7].is_linked: col_m.inputs[7].default_value = (0.068, 0.026, 0.006, 1.0)
                if (m12 := gnt.nodes.get("Math.012")) is not None and not m12.inputs[1].is_linked: m12.inputs[1].default_value = 0.58
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: _patch_mr(lm.inputs[0], 0.0, 0.88)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _wire_sclera_ao(gnt, c2, sc.outputs[2]); ao_wired = True
            if not ao_wired and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P20_ScleraAO_Mul"): _wire_sclera_ao(mat.node_tree, ew, None)
    for tm in (o for o in tear_m if o is not None and getattr(o, "data", None) is not None):
        if hasattr(tm, "visible_shadow"): tm.visible_shadow = False
        for nd in (n for m in set(tm.data.materials) if m and m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Coat Weight", 0.0), ("Specular IOR Level", 0.12), ("Roughness", 0.008)))
    st.update(warm_grade_mpfb_skin(body)); return st
def _resolve_weave_norm() -> Any | None:
    if (im := next((i for i in bpy.data.images if i.name.lower() == "denim_fabric_nor_gl_2k.jpg"), None)) is not None: return im
    rel = "textures_ph/denim_fabric_2k/denim_fabric_nor_gl_2k.jpg"; p = next((c for c in (Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))) / rel, Path("/tmp/studio_cc0_cache") / rel, Path("/mnt/studio_cache/cc0") / rel) if c.is_file()), Path(""))
    if not p.is_file():
        try: p = Path(cc0_assets.fetch_polyhaven_pbr("denim_fabric", res="2k").get("normal") or "")
        except Exception: pass
    return bpy.data.images.load(str(p), check_existing=True) if p.is_file() else next((i for i in bpy.data.images if any(k in i.name.lower() for k in ("denim_fabric_06_nor_gl", "fabric030_2k-jpg_normalgl"))), None)
def _rebuild_woven_garment_mat(mat: Any, obj: Any, tint_rgba: tuple[float, ...], sheen_rgba: tuple[float, ...], pref: str, is_shirt: bool) -> None:
    nt, imgs, weave_norm = mat.node_tree, {}, _resolve_weave_norm()
    for im in [nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image] + [i for i in bpy.data.images if "fabric030" in i.name.lower()]:
        for k, tk in (("color", "_color"), ("ao", "ambientocclusion")):
            if k not in imgs and tk in im.name.lower(): imgs[k] = im
    nt.nodes.clear(); n = nt.nodes.new; out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (24.0, 24.0, 24.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(im: Any | None, nc: bool) -> Any | None:
        if im is None: return None
        tx = n("ShaderNodeTexImage"); tx.image, tx.image.colorspace_settings.name = im, "Non-Color" if nc else "sRGB"; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    col_s, ao_s = None, None
    if (c_s := _img(imgs.get("color"), False)) is not None: hsv, mx = n("ShaderNodeHueSaturation"), n("ShaderNodeMix"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value, mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = 0.08, (1.24 if is_shirt else 1.12), "RGBA", "MULTIPLY", True, 1.0, tint_rgba; _links(nt, ((c_s, hsv.inputs["Color"]), (hsv.outputs["Color"], mx.inputs[6]))); col_s = mx.outputs[2]
    if col_s is not None and (ao_s := _img(imgs.get("ao"), True)) is not None: ma = n("ShaderNodeMix"); ma.data_type, ma.blend_type, ma.clamp_factor, ma.inputs[0].default_value = "RGBA", "MULTIPLY", True, (0.42 if is_shirt else 0.52); _links(nt, ((col_s, ma.inputs[6]), (ao_s, ma.inputs[7]))); col_s = ma.outputs[2]
    fao, fmr, fmx = n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMapRange"), n("ShaderNodeMix"); fao.samples, fao.inputs["Distance"].default_value, fmr.clamp, fmr.inputs["To Min"].default_value, fmr.inputs["To Max"].default_value, fmx.data_type, fmx.blend_type, fmx.clamp_factor, fmx.clamp_result, fmx.inputs[0].default_value = 8, 0.062, True, (0.56 if is_shirt else 0.46), 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    if col_s is not None: nt.links.new(col_s, fmx.inputs[6])
    else: fmx.inputs[6].default_value = tint_rgba
    _links(nt, ((fao.outputs["AO"], fmr.inputs["Value"]), (fmr.outputs["Result"], fmx.inputs[7]), (fmx.outputs[2], bsdf.inputs["Base Color"])))
    if (nm_s := _img(weave_norm, True)) is not None: nmp = n("ShaderNodeNormalMap"); nmp.name, nmp.inputs["Strength"].default_value = f"{pref}WovenNorm", (1.85 if is_shirt else 2.2); _links(nt, ((nm_s, nmp.inputs["Color"]), (nmp.outputs["Normal"], bsdf.inputs["Normal"])))
    _splice_bump(nt, bsdf.inputs["Normal"], f"{pref}Fold_", obj, 6.0 if is_shirt else 5.5, 2.8 if is_shirt else 2.4, 0.30 if is_shirt else 0.22, 0.0024 if is_shirt else 0.0018); _set_many(bsdf, (("Roughness", 0.72 if is_shirt else 0.92), ("Specular IOR Level", 0.14 if is_shirt else 0.05), ("Coat Weight", 0.0), ("Sheen Weight", 0.45 if is_shirt else 0.20), ("Sheen Roughness", 0.48 if is_shirt else 0.80), ("Sheen Tint", sheen_rgba)))
    if is_shirt and ao_s is not None: rmr = n("ShaderNodeMapRange"); rmr.name, rmr.clamp, rmr.inputs["From Min"].default_value, rmr.inputs["From Max"].default_value, rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = f"{pref}RoughMR", True, 0.35, 0.95, 0.82, 0.62; _links(nt, ((ao_s, rmr.inputs["Value"]), (rmr.outputs["Result"], bsdf.inputs["Roughness"])))
    if is_shirt: geo, bf, mx_sh = n("ShaderNodeNewGeometry"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeMixShader"); _set_many(bf, _SHIRT_BF_LIFT); _links(nt, ((geo.outputs["Backfacing"], mx_sh.inputs[0]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (bf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])))
    else: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
def _patch_hair_mat(mat: Any, role: str) -> int:
    nt, cnt = mat.node_tree, 0; params, r_rng, m_rng, tint, diff_rgb, diff_fac = _HAIR_SPECS[role]; hi = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None) or nt.nodes.new("ShaderNodeHairInfo")
    for nd in (n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"):
        nd.model = "CHIANG"; _unlink_set(nt, nd, "Coat", 0.04 if role == "head" else (0.03 if role == "baby" else (0.04 if role == "stubble" else 0.0))); _set_many(nd, params)
        for sock_n, rng, nm_r in (("Roughness", r_rng, "P20_HairRandR"), ("Melanin", m_rng, "P20_HairRandM")): [nt.links.remove(lk) for lk in list(nd.inputs[sock_n].links)]; mr = nt.nodes.get(nm_r) or nt.nodes.new("ShaderNodeMapRange"); mr.name, mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = nm_r, True, rng[0], rng[1]; _links(nt, ((hi.outputs["Random"], mr.inputs["Value"]), (mr.outputs["Result"], nd.inputs[sock_n])))
        if (s_t := nd.inputs.get("Tint")) is not None: _unlink_set(nt, nd, "Tint", tint)
        if role in ("head", "baby"):
            if (old_d := nt.nodes.get("P20_HairDiffFloor")) is not None: nt.nodes.remove(old_d)
            [nt.nodes.remove(o) for o in [n for n in nt.nodes if n.name.startswith("P20_HairStrand_")]]
            matte = nt.nodes.get("P20_HairMatteEspresso") or nt.nodes.new("ShaderNodeBsdfPrincipled"); matte.name = "P20_HairMatteEspresso"
            _set_many(matte, (("Base Color", diff_rgb), ("Specular IOR Level", 0.08), ("Coat Weight", 0.04), ("Coat Roughness", 0.48), ("Anisotropic", 0.65), ("Sheen Weight", 0.10)))
            mr_m = nt.nodes.new("ShaderNodeMapRange"); mr_m.name, mr_m.clamp, mr_m.inputs["To Min"].default_value, mr_m.inputs["To Max"].default_value = "P20_HairStrand_MR", True, r_rng[0] + 0.04, r_rng[1] + 0.04
            tc_s, mp_s, ns_s, mx_s, bm_s = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump"))
            tc_s.name, mp_s.name, ns_s.name, mx_s.name, bm_s.name = "P20_HairStrand_TC", "P20_HairStrand_Map", "P20_HairStrand_Noise", "P20_HairStrand_Mix", "P20_HairStrand_Bump"
            mp_s.inputs["Scale"].default_value, mx_s.data_type, mx_s.inputs[0].default_value = (6.0, 6.0, 52.0), "FLOAT", 0.45
            _set_many(ns_s, (("Scale", 68.0), ("Detail", 8.0), ("Roughness", 0.68))); _set_many(bm_s, (("Strength", 0.42), ("Distance", 0.0008)))
            _links(nt, ((hi.outputs["Random"], mr_m.inputs["Value"]), (mr_m.outputs["Result"], matte.inputs["Roughness"]), (tc_s.outputs["Object"], mp_s.inputs["Vector"]), (mp_s.outputs["Vector"], ns_s.inputs["Vector"]), (ns_s.outputs["Fac"], mx_s.inputs[2]), (hi.outputs["Random"], mx_s.inputs[3]), (mx_s.outputs[0], bm_s.inputs["Height"]), (bm_s.outputs["Normal"], matte.inputs["Normal"])))
            fl_out = matte.outputs["BSDF"]
        else:
            diff = nt.nodes.get("P20_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.name, diff.inputs["Color"].default_value = "P20_HairDiffFloor", diff_rgb; fl_out = diff.outputs["BSDF"]
        if (mix_d := nt.nodes.get("P20_HairDiffMix")) is None: dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]; [nt.links.remove(lk) for lk in list(nd.outputs["BSDF"].links)]; mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P20_HairDiffMix"; _links(nt, ((nd.outputs["BSDF"], mix_d.inputs[1]), (fl_out, mix_d.inputs[2])) + tuple((mix_d.outputs["Shader"], ds) for ds in dsts))
        else: [nt.links.remove(lk) for lk in list(mix_d.inputs[2].links)]; nt.links.new(fl_out, mix_d.inputs[2])
        mix_d.inputs[0].default_value = diff_fac
        if role in ("head", "baby") and nt.nodes.get("P20_HairRootFeather_Mix") is None: mr, tr, mix_r = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader")); mr.name, tr.name, mix_r.name, mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "P20_HairRootFeather_MR", "P20_HairRootFeather_Tr", "P20_HairRootFeather_Mix", "SMOOTHSTEP", True, 0.015, 0.115; dsts = [lk.to_socket for lk in list(mix_d.outputs["Shader"].links)]; [nt.links.remove(lk) for lk in list(mix_d.outputs["Shader"].links)]; _links(nt, ((hi.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]), (tr.outputs["BSDF"], mix_r.inputs[1]), (mix_d.outputs["Shader"], mix_r.inputs[2])) + tuple((mix_r.outputs["Shader"], ds) for ds in dsts))
        cnt += 1
    return cnt
def _polish_hair_and_scalp(hair: Any, babyhair: Any, brows: Any, lashes: Any, scalp_cap: Any) -> int:
    # Keep FULL combed lush crown hair from goyal_hero_master.blend above scalp (ZERO crown shrinking!)
    for ob, bridge in [(hair, True), (babyhair, False)] + [(o, True) for o in bpy.data.objects if o.type == "CURVES" and o not in (hair, babyhair, brows, lashes) and "hair" in o.name.lower() and not any(k in o.name.lower() for k in ("brow", "lash", "stubble"))]:
        if ob is None or ob.type != "CURVES" or ob.get("_p20_hair_v3"): continue
        pos_d = ob.data.attributes["position"].data; buf = np.empty(len(pos_d) * 3, dtype=np.float32); pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3); n_c = len(ob.data.curves); offs = np.empty(n_c + 1, dtype=np.int32); ob.data.curve_offset_data.foreach_get("value", offs); lens = np.diff(offs); cid = np.repeat(np.arange(n_c, dtype=np.int32), lens)
        t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32)); h_c, h_c2 = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32), (((np.sin(cid.astype(np.float64) * 93.989 + 19.191) * 24634.6345) % 1.0) - 0.5).astype(np.float32); r0, tip0 = pts[offs[:-1]][cid], pts[offs[1:] - 1][cid]
        w_sb = np.maximum(_ss_np(0.052, 0.064, np.abs(r0[:, 0])) * (1.0 - _ss_np(1.610, 1.668, r0[:, 2])) * _ss_np(0.026, 0.056, -r0[:, 1]), _ss_np(0.052, 0.064, np.abs(tip0[:, 0])) * (1.0 - _ss_np(1.610, 1.668, tip0[:, 2])) * _ss_np(0.026, 0.056, -tip0[:, 1]))
        w_tmp = _ss_np(0.044, 0.062, np.abs(r0[:, 0])) * _ss_np(1.622, 1.655, r0[:, 2]) * (1.0 - _ss_np(1.690, 1.720, r0[:, 2])) * _ss_np(0.008, 0.046, -r0[:, 1])
        if bridge:
            dx_p = pts[:, 0] - _X_PART; pts[:, 0] += -(dx_p - h_c * 0.0085) * (np.maximum(_ss_np(-0.025, 0.008, pts[:, 1]) * (0.30 + 0.34 * _ss_np(1.640, 1.710, pts[:, 2])), 0.60 * _ss_np(1.695, 1.725, pts[:, 2]) * _ss_np(-0.036, -0.008, pts[:, 1])) * (1.0 - _ss_np(0.001, 0.020, np.abs(dx_p))))
            w_f = _ss_np(0.045, 0.095, -r0[:, 1]) * (1.0 - _ss_np(0.056, 0.074, np.abs(r0[:, 0]))) * (1.0 - _ss_np(0.0, 0.52, t_pt)); pts[:, 0] += (h_c * 0.0032) * w_f; pts[:, 2] += (h_c2 * 0.0035) * w_f; dv = pts - _HEAD_C; pts -= (dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-5)) * (0.00045 * np.maximum(_ss_np(0.035, 0.080, -r0[:, 1]), w_tmp) * (1.0 - _ss_np(0.0, 0.25, t_pt)))[:, None]
            w_str = _ss_np(0.22, 0.95, t_pt) * (1.0 - w_sb); pts[:, 0] += (h_c * 0.0014) * w_str; pts[:, 2] += (h_c2 * 0.0006) * w_str
            if np.any(w_sb > 1e-3): r_cur = pts[offs[:-1]][cid]; pts = r_cur + (pts - r_cur) * (1.0 - (1.0 - (0.70 + 0.24 * _ss_np(1.608, 1.665, r_cur[:, 2]) + 0.05 * h_c2)) * w_sb).astype(np.float32)[:, None]
            pos_d.foreach_set("vector", pts.astype(np.float32).ravel())
        if (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad)
            w_tp = np.maximum(_ss_np(0.062, 0.112, -pts[:, 1]), _ss_np(0.052, 0.070, np.abs(pts[:, 0])) * (1.0 - _ss_np(1.645, 1.685, pts[:, 2])) * _ss_np(0.024, 0.055, -pts[:, 1])) * (1.0 - _ss_np(0.0, 0.48, t_pt))
            sb_r = 0.18 * (1.0 - _ss_np(0.14, 0.85, t_pt)) + 0.05 * _ss_np(0.14, 0.85, t_pt)
            ra.data.foreach_set("value", (rad * (1.38 + 0.22 * h_c).astype(np.float32) * np.minimum(1.0 - (1.0 - (0.18 + 0.05 * h_c)) * w_tp, 1.0 - (1.0 - sb_r) * w_sb)).astype(np.float32))
        # Clamp ONLY Hero_Goyal_BabyHair loc_tbn (loc_tbn.z <= 0.0008m, zero floating crown spikes!)
        if ob == babyhair and (ta := ob.data.attributes.get("loc_tbn")) is not None:
            tbuf = np.empty(len(ta.data) * 3, dtype=np.float32); ta.data.foreach_get("vector", tbuf); tbn = tbuf.reshape(-1, 3)
            w_up = _ss_np(1.650, 1.682, r0[:, 2]); xyl = np.hypot(tbn[:, 0], tbn[:, 1]); xyc = (0.008 + 0.006 * (1.0 - w_up)) * (0.35 + 0.65 * t_pt)
            tbn[:, :2] *= np.minimum(1.0, xyc / np.maximum(xyl, 1e-5))[:, None]
            tbn[:, 2] = np.minimum(tbn[:, 2], np.minimum(0.00078, (0.00078 - 0.00040 * w_up) * t_pt - (tbn[:, 0] ** 2 + tbn[:, 1] ** 2) / 0.165)).astype(np.float32)
            ta.data.foreach_set("vector", tbn.astype(np.float32).ravel())
        ob.data.update_tag(); ob["_p20_hair_v3"] = True
    for ob, sc_val, tag in ((brows, 1.24, "_p20_brow_sc"), (lashes, 1.75, "_p20_lash_sc")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None: rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", (rad * np.float32(sc_val)).astype(np.float32)); ob.data.update_tag(); ob[tag] = True
    if scalp_cap is not None and scalp_cap.type == "MESH" and (sa := scalp_cap.data.attributes.get("scalp_alpha")) is not None:
        n_v = len(scalp_cap.data.vertices); buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf); co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3); bm = bmesh.new(); bm.from_mesh(scalp_cap.data); fb = np.array([v.co[:] for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.026], dtype=np.float32); bm.free()
        if len(fb): buf = np.minimum(buf, (1.0 - (1.0 - _ss_np(-0.056, -0.028, co[:, 1])) * (1.0 - _ss_np(0.020, 0.042, np.linalg.norm(co[:, None, :] - fb[None, :, :], axis=2).min(axis=1)))).astype(np.float32))
        buf[co[:, 1] > 0.0] = 1.0; sa.data.foreach_set("value", buf); scalp_cap.data.update()
    for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])) if m and m.node_tree}:
        for nd in (n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _unlink_set(m.node_tree, nd, "Base Color", (0.013, 0.007, 0.003, 1.0)); _unlink_set(m.node_tree, nd, "Roughness", 0.95); _set_many(nd, (("Specular IOR Level", 0.01), ("Coat Weight", 0.0), ("Anisotropic", 0.0)))
    return 1
def _apply_body_underclothes_shrink(body: Any) -> None:
    if body is None or body.type != "MESH": return
    for m_msk in (m for m in body.modifiers if m.type == "MASK"):
        nm_l = m_msk.name.lower() + " " + m_msk.vertex_group.lower()
        if "shirt" in nm_l and (mvg := body.vertex_groups.get(m_msk.vertex_group)) is not None and (rm := [v.index for v in body.data.vertices if (float(v.co.z) > 1.436 and math.hypot(float(v.co.x), float(v.co.y) + 0.010) < 0.135) or (float(v.co.z) > 1.456 and abs(float(v.co.x)) < 0.165)]): mvg.remove(rm)
        elif "jeans" in nm_l and (jvg := body.vertex_groups.get(m_msk.vertex_group)) is not None:
            if (rm_h := [v.index for v in body.data.vertices if abs(float(v.co.x)) >= 0.31]): jvg.remove(rm_h)
            if (add_v := [v.index for v in body.data.vertices if 0.10 < float(v.co.z) < 1.045 and abs(float(v.co.x)) < 0.30]): jvg.add(add_v, 1.0, "REPLACE")
    exc = ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe"); sel_m = {g.index for g in body.vertex_groups if any(t in g.name.lower() for t in ("spine", "pelvis", "breast", "upperarm", "lowerarm", "upperleg", "lowerleg", "thigh", "shin", "hip")) and not any(e in g.name.lower() for e in exc)}; sel_t = {g.index for g in body.vertex_groups if any(t in g.name.lower() for t in ("clavicle", "shoulder")) and not any(e in g.name.lower() for e in exc)}
    vg_m, vg_t = body.vertex_groups.get("UnderClothes_Shrink") or body.vertex_groups.new(name="UnderClothes_Shrink"), body.vertex_groups.get("P20_Trap_Shrink") or body.vertex_groups.new(name="P20_Trap_Shrink")
    if not body.get("_p20_shrink_v1"):
        for v in body.data.vertices: x, y, z = float(v.co.x), float(v.co.y), float(v.co.z); w_nk = 1.0 - _ss_f(1.405, 1.468, z) * (1.0 - _ss_f(0.066, 0.112, math.hypot(x, y + 0.012))); wm, wt = min(1.0, sum(g.weight for g in v.groups if g.group in sel_m)) * w_nk, min(1.0, sum(g.weight for g in v.groups if g.group in sel_t)) * w_nk; vg_m.add([v.index], wm, "REPLACE") if wm > 0.05 else vg_m.remove([v.index]); vg_t.add([v.index], wt * (1.0 - wm * 0.5), "REPLACE") if wt > 0.05 else vg_t.remove([v.index])
        body["_p20_shrink_v1"] = True
    for m_name, vg_name, strength in (("UnderClothes_Shrink", vg_m.name, -0.015), ("P20_Trap_Shrink", vg_t.name, -0.009)):
        mod = body.modifiers.get(m_name) or body.modifiers.new(name=m_name, type="DISPLACE"); mod.vertex_group, mod.strength, mod.mid_level, mod.show_viewport, mod.show_render = vg_name, strength, 0.0, True, True; ai, ci = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(body.modifiers) if m == mod), None)
        if ai is not None and ci is not None and ci > ai: body.modifiers.move(ci, ai)
def _sculpt_overshirt_and_trousers(hero: dict[str, Any], shirt: Any, jeans: Any, jst: Any) -> None:
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p20_collar_v2"):
        bm, rig, cuff_sv = bmesh.new(), hero.get("rig"), []; bm.from_mesh(shirt.data); _pt = lambda bn, fb: np.array(rig.data.bones[bn].head_local[:], dtype=np.float64) if (rig and bn in rig.data.bones) else np.array(fb, dtype=np.float64)
        segs = [(sgn, _pt(f"upperarm01.{s}", (sgn * 0.1875, -0.0198, 1.4035)), _pt(f"lowerarm01.{s}", (sgn * 0.3547, -0.0198, 1.2130)), _pt(f"wrist.{s}", (sgn * 0.4859, -0.2049, 1.0884))) for sgn, s in ((1.0, "L"), (-1.0, "R"))]
        for v in bm.verts:
            x0, y0, z0, ax0 = float(v.co.x), float(v.co.y), float(v.co.z), abs(float(v.co.x))
            if z0 < 1.430 and ax0 < 0.240 and (rh := math.hypot(x0, y0 + 0.015)) > 0.05:
                ang, w_hm, w_pkt = math.atan2(y0 + 0.015, x0), 1.0 - _ss_f(0.890, 1.045, z0), (_ss_f(0.06, 0.13, ax0) if (y0 < -0.095 and z0 > 1.20) else 1.0)
                w_tor = _ss_f(0.920, 1.040, z0) * (1.0 - _ss_f(1.370, 1.430, z0)) * (1.0 - _ss_f(0.185, 0.235, ax0))
                w_wst = _ss_f(0.925, 1.045, z0) * (1.0 - _ss_f(1.265, 1.380, z0)) * (1.0 - _ss_f(0.185, 0.235, ax0))
                dr = w_hm * (0.0055 + 0.0032 * math.sin(ang * 4.0 + 0.5) + 0.0020 * math.cos(ang * 7.0 - 0.9)) + 0.0215 * w_wst * (0.55 + 0.45 * w_pkt) + w_tor * (0.0062 * w_pkt + (0.55 + 0.45 * w_pkt) * (0.0068 * math.sin(z0 * 36.0 + ax0 * 18.0 + y0 * 6.0) + 0.0032 * math.cos(z0 * 62.0 - x0 * 22.0 + 1.1)))
                v.co.x += (x0 / rh) * dr; v.co.y += ((y0 + 0.015) / rh) * dr; v.co.z -= w_hm * (0.0045 + 0.0018 * math.cos(ang * 4.0 + 0.5))
            if z0 > 1.415 and ax0 < 0.155 and (w_col := _ss_f(1.415, 1.454, z0) * (1.0 - _ss_f(0.112, 0.155, ax0))) > 1e-4:
                w_bk = _ss_f(-0.008, 0.032, y0); z_cap = 1.494 * (1.0 - w_bk) + 1.500 * w_bk
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.30 * (1.0 - w_bk) + 0.18 * w_bk)
                if (r_nk := math.hypot(x0, dy := y0 + 0.005)) > 1e-5: r_tgt = 0.074 * (1.0 - w_bk) + 0.058 * w_bk; sc = 1.0 + (r_tgt / r_nk - 1.0) * (w_col * _ss_f(0.006, 0.036, y0) * 0.80 if r_nk > r_tgt else w_col * (1.0 - w_bk) * _ss_f(-0.068, -0.022, y0) * 0.90); v.co.x, v.co.y = x0 * sc, -0.005 + dy * sc
            if ax0 >= 0.140:
                sgn = 1.0 if x0 >= 0.0 else -1.0; _, ua, el, wr = segs[0] if sgn > 0.0 else segs[1]; p, ab1, ab2 = np.array((x0, y0, z0)), el - ua, wr - el; t1, t2 = float(np.clip(np.dot(p - ua, ab1) / max(1e-8, float(np.dot(ab1, ab1))), 0.0, 1.0)), float(np.clip(np.dot(p - el, ab2) / max(1e-8, float(np.dot(ab2, ab2))), 0.0, 1.0)); d1, d2 = p - (ua + t1 * ab1), p - (el + t2 * ab2); r1, r2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2)); r, d, ta = (r1, d1, t1 * 0.5) if r1 <= r2 else (r2, d2, 0.5 + t2 * 0.5)
                if 1e-4 < r <= 0.130 and (ws := _ss_f(0.140, 0.195, ax0) * (1.0 - _ss_f(0.108, 0.130, r))) > 1e-4:
                    rd, w_cuff = d / r, _ss_f(0.74, 0.96, ta); w_ease = ws * (1.0 - w_cuff); w_fld = w_ease * _ss_f(0.06, 0.18, ta) * (1.0 - _ss_f(0.72, 0.84, ta))
                    elb_f = w_ease * math.exp(-((ta - 0.50) / 0.18) ** 2) * (0.60 + 0.40 * max(0.0, -float(rd[1]))) * (0.0062 * math.sin(ta * 42.0 + float(rd[1]) * 2.4 + 0.4 * sgn) + 0.0028 * math.cos(ta * 74.0 - float(rd[2]) * 2.8))
                    ls = (0.0095 + 0.0075 * _ss_f(0.10, 0.42, ta)) * w_ease + elb_f + 0.0052 * w_fld * (0.55 * math.sin(ta * 26.0 + float(rd[2]) * 3.0 + 0.6 * sgn) + 0.30 * math.cos(ta * 42.0 - float(rd[1]) * 3.6)) + max(-0.008, min(0.005, (0.0430 - r) * 0.55)) * ws * w_cuff
                    v.co.x += float(rd[0] * ls); v.co.y += float(rd[1] * ls); v.co.z += float(rd[2] * ls - 0.0085 * w_ease * max(0.0, -float(rd[2])))
                    if ta > 0.70: cuff_sv.append(v)
        if (sv := [v for v in bm.verts if v.co.z > 1.418 and abs(v.co.x) < 0.135 and math.hypot(v.co.x, v.co.y + 0.008) < 0.135]): [bmesh.ops.smooth_vert(bm, verts=sv, factor=0.42, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(3)]
        if cuff_sv: [bmesh.ops.smooth_vert(bm, verts=cuff_sv, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(2)]
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p20_collar_v2"] = True
    for ob_w, is_j in ((jeans, True), (jst, False)):
        if ob_w is None or ob_w.type != "MESH" or ob_w.get("_p20_waist_v1"): continue
        bm = bmesh.new(); bm.from_mesh(ob_w.data); bm.verts.ensure_lookup_table()
        if is_j:
            vis, comps = set(), []
            for v in bm.verts:
                if v.index in vis: continue
                q, comp = deque([v]), []; vis.add(v.index)
                while q: cur = q.popleft(); comp.append(cur); [vis.add(ov.index) or q.append(ov) for e in cur.link_edges if (ov := e.other_vert(cur)).index not in vis]
                comps.append(comp)
            if (td := [u for c in sorted(comps, key=len, reverse=True)[1:] if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]): bmesh.ops.delete(bm, geom=td, context="VERTS")
        for v in bm.verts:
            if v.co.z > 0.845 and (rj := math.hypot(float(v.co.x), float(v.co.y) + 0.015)) > 0.06: tk = (0.006 + 0.005 * _ss_f(0.880, 0.945, float(v.co.z))) * _ss_f(0.845, 0.910, float(v.co.z)); v.co.x -= (float(v.co.x) / rj) * tk; v.co.y -= ((float(v.co.y) + 0.015) / rj) * tk
        bm.normal_update(); bm.to_mesh(ob_w.data); bm.free(); ob_w.data.update(); ob_w["_p20_waist_v1"] = True
    if jeans is not None and jeans.type == "MESH": sol_j = jeans.modifiers.get("P20_TrouserSolidify") or jeans.modifiers.new(name="P20_TrouserSolidify", type="SOLIDIFY"); sol_j.thickness, sol_j.offset, sol_j.use_rim, sol_j.show_viewport, sol_j.show_render = 0.0035, 1.0, True, True, True
def _sculpt_beat6_rembrandt_lighting(col: Any = None, hero: dict[str, Any] | None = None) -> dict[str, Any]:
    """Sculpted Beat 6 (f1147..1440) Rembrandt key, torso/collar/waist separation rims & warm mahogany lower-wall graze."""
    import studio_animation as SA
    from mathutils import Vector
    def _key_en(ob: Any, e_pre: float, e_b6: float) -> None:
        if ob is None or ob.type != "LIGHT" or ob.data is None: return
        ld = ob.data; ld.animation_data_clear()
        for fr, val in ((1, e_pre), (1146, e_pre), (1147, e_b6), (1440, e_b6)): ld.energy = float(val); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT", frames=(1146,))
    for nm, ep, eb in (("L_P20_HeroSoftKey", 16.0, 3.8), ("L_P20_LoungeSoftFill", 9.5, 3.2), ("L_P20_HeroRimWarm3200K", 110.0, 115.0), ("L_P20_HeroRim6500K", 155.0, 185.0)): _key_en(bpy.data.objects.get(nm), ep, eb)
    dst_col = col if (col is not None and hasattr(col, "objects")) else bpy.context.scene.collection
    ll_t = bpy.data.collections.get("LL_P20_HeroTorsoOnly") or bpy.data.collections.new("LL_P20_HeroTorsoOnly")
    [ll_t.objects.link(ob) for ob in ((hero.get("shirt"), hero.get("pockets")) if hero else ()) if ob is not None and ob.name not in ll_t.objects]
    ll_c = bpy.data.collections.get("LL_P20_CredenzaOnly") or bpy.data.collections.new("LL_P20_CredenzaOnly")
    [ll_c.objects.link(co) for cnm in ("Env_P20_BackCredenza", "Env_P20_BackCredenzaTop", "Env_P20_WainscotBack", "Env_P20_Floor") if (co := bpy.data.objects.get(cnm)) is not None and co.name not in ll_c.objects]
    def _mk_spot(nm: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], rgb: tuple[float, float, float], deg: float, bl: float, rad: float, df: float, sf: float, en_b6: float, ll: Any = None) -> Any:
        ob = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, bpy.data.lights.new(nm, type="SPOT"))
        if dst_col not in ob.users_collection: dst_col.objects.link(ob)
        ld = ob.data; ld.type, ld.color, ld.spot_size, ld.spot_blend, ld.shadow_soft_size = "SPOT", rgb, math.radians(deg), bl, rad
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor, ld.specular_factor = df, sf
        ob.visible_camera, ob.visible_diffuse, ob.visible_glossy = False, True, True; (setattr(ob, "visible_transmission", False) if hasattr(ob, "visible_transmission") else None)
        if ll is not None and hasattr(ob, "light_linking"): ob.light_linking.receiver_collection = ll
        ob.location, ob.rotation_mode, ob.rotation_euler = Vector(loc), "XYZ", (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); _key_en(ob, 0.0, en_b6); return ob
    _mk_spot("L_P20_Beat6_RembrandtKey", (-0.92, 0.34, 1.94), (0.0, 1.12, 1.37), (1.00, 0.74, 0.44), 38.0, 0.58, 0.16, 1.0, 0.65, 96.0)
    _mk_spot("L_P20_Beat6_BackRimHair", (0.10, 1.72, 2.18), (0.0, 1.15, 1.38), (0.90, 0.94, 1.00), 36.0, 0.55, 0.18, 0.45, 0.85, 75.0)
    _mk_spot("L_P20_Beat6_TorsoKey", (-0.84, 0.26, 1.06), (0.02, 1.08, 1.04), (0.94, 0.95, 1.00), 42.0, 0.62, 0.16, 1.0, 0.85, 82.0, ll_t)
    _mk_spot("L_P20_Beat6_LowerTorsoRim", (0.98, 1.46, 1.14), (0.10, 1.10, 1.04), (0.72, 0.86, 1.00), 46.0, 0.58, 0.14, 0.85, 1.60, 115.0, ll_t)
    _mk_spot("L_P20_Beat6_LeftWaistRim", (-0.98, 1.48, 1.14), (-0.10, 1.10, 1.04), (1.00, 0.82, 0.56), 46.0, 0.58, 0.14, 0.85, 1.50, 85.0, ll_t)
    lcg = bpy.data.objects.get("L_P20_Beat6_CredenzaWarmGraze") or bpy.data.objects.new("L_P20_Beat6_CredenzaWarmGraze", bpy.data.lights.new("L_P20_Beat6_CredenzaWarmGraze", type="AREA"))
    if dst_col not in lcg.users_collection: dst_col.objects.link(lcg)
    ld_c = lcg.data; ld_c.type, ld_c.shape, ld_c.size, ld_c.size_y, ld_c.color = "AREA", "RECTANGLE", 1.55, 0.34, (1.00, 0.54, 0.18)
    if hasattr(ld_c, "spread"): ld_c.spread = math.radians(92.0)
    if hasattr(ld_c, "diffuse_factor"): ld_c.diffuse_factor, ld_c.specular_factor = 1.0, 0.25
    lcg.visible_camera, lcg.visible_diffuse, lcg.visible_glossy = False, True, False; (setattr(lcg.light_linking, "receiver_collection", ll_c) if hasattr(lcg, "light_linking") else None)
    lcg.location, lcg.rotation_mode, lcg.rotation_euler = Vector((0.0, 1.48, 0.66)), "XYZ", (Vector((0.0, 2.00, 0.68)) - Vector((0.0, 1.48, 0.66))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); _key_en(lcg, 0.0, 9.5)
    return {"beat6_rembrandt": True, "beat6_torso_sculpt": True, "beat6_credenza_graze": True}
def relock_shirt_after_v3() -> int:
    """Re-lock indigo-navy twill sheen (0.45), specular & moderate V3 AO after V3LOOK.upgrade_hero_materials()."""
    cnt = 0
    for nm, sh_w, sh_r, sp_v in (("Mat_Goyal_Mahogany_Overshirt", 0.45, 0.48, 0.14), ("Mat_P20_CollarRim_Lift", 0.18, 0.48, 0.10), ("Mat_Goyal_Horn_Button", 0.0, 0.50, 0.28)):
        if (m := bpy.data.materials.get(nm)) is None or not m.node_tree: continue
        if (ao_m := m.node_tree.nodes.get("V3_CreviceAOMix")) is not None: ao_m.inputs[0].default_value = 0.16
        for nd in (n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"):
            is_bf = (nm == "Mat_Goyal_Mahogany_Overshirt" and not nd.inputs["Base Color"].is_linked)
            _set_many(nd, (("Sheen Weight", 0.0 if is_bf else sh_w), ("Sheen Roughness", sh_r), ("Sheen Tint", _SHIRT_SHEEN_NAVY), ("Specular IOR Level", 0.02 if is_bf else sp_v)))
            if nm == "Mat_Goyal_Mahogany_Overshirt" and not is_bf: _set_in(nd, "Roughness", 0.72)
            cnt += 1
    return cnt
def patch_wardrobe_and_hair(hero: dict[str, Any]) -> dict[str, Any]:
    body, shirt, pockets, jeans, jst, boots, hair, babyhair, brows, lashes, stubble, scalp_cap = (hero.get(k) for k in ("body", "shirt", "pockets", "jeans", "jeans_stitch", "boots", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap"))
    if hair is None: hair = bpy.data.objects.get("Hero_Goyal_Hair_Curves") or bpy.data.objects.get("GoyalHero_HairCurves")
    [setattr(ob, "visible_shadow", False) for ob in [hero.get("eyes"), lashes, brows] + list(hero.get("tear_meniscus") or ()) + [o for o in (hero.get("objects") or ()) if o and any(t in o.name.lower() for t in _NO_SHADOW_TOKENS)] if ob is not None and hasattr(ob, "visible_shadow")]
    [setattr(am, "use_deform_preserve_volume", True) for cl_o in (shirt, pockets, jeans, boots) if cl_o is not None for am in cl_o.modifiers if am.type == "ARMATURE"]
    [_rebuild_woven_garment_mat(m, shirt, _SHIRT_SLATE, _SHIRT_SHEEN_NAVY, "P20_Shirt_", True) for m in {m for m in (bpy.data.materials.get("Mat_Goyal_Mahogany_Overshirt"), shirt.data.materials[0] if (shirt and getattr(shirt, "data", None) and len(shirt.data.materials) >= 1) else None) if m and m.node_tree}]
    [_rebuild_woven_garment_mat(m, jeans, _TROUSER_CHARCOAL, (0.08, 0.09, 0.10, 1.0), "P20_Trouser_", False) for m in {m for m in (bpy.data.materials.get("Mat_Goyal_RawIndigo_Jeans"), jeans.data.materials[0] if (jeans and getattr(jeans, "data", None) and len(jeans.data.materials) >= 1) else None) if m and m.node_tree}]
    if shirt is not None and getattr(shirt, "data", None) is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None:
        sol.use_rim, sol.use_rim_only, sol.thickness, sol.offset = True, True, 0.0014, -0.25; rm = bpy.data.materials.get("Mat_P20_CollarRim_Lift") or bpy.data.materials.new("Mat_P20_CollarRim_Lift"); rm.use_nodes = True; rnt = rm.node_tree; rnt.nodes.clear(); ro, rb = rnt.nodes.new("ShaderNodeOutputMaterial"), rnt.nodes.new("ShaderNodeBsdfPrincipled"); _set_many(rb, _SHIRT_BF_LIFT); rnt.links.new(rb.outputs["BSDF"], ro.inputs["Surface"])
        if shirt.data.materials.find(rm.name) < 0: shirt.data.materials.append(rm)
        if hasattr(sol, "material_offset_rim"): sol.material_offset_rim = shirt.data.materials.find(rm.name)
    if pockets is not None and pockets.data:
        for nd in (n for m in pockets.data.materials if m and m.node_tree and any(t in m.name.lower() for t in ("topstitch", "button")) for n in m.node_tree.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and not n.inputs[6].is_linked and not n.inputs[7].is_linked): nd.inputs[6].default_value, nd.inputs[7].default_value = (0.024, 0.040, 0.072, 1.0), (0.048, 0.078, 0.132, 1.0)
    _apply_body_underclothes_shrink(body); _sculpt_overshirt_and_trousers(hero, shirt, jeans, jst)
    head_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS] + [m for ob in (hair, babyhair) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    face_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_FACE_MATS] + [m for ob in (brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    h_cnt = sum(_patch_hair_mat(m, "baby" if "baby" in m.name.lower() else "head") for m in head_mats) + sum(_patch_hair_mat(m, "lash" if "lash" in m.name.lower() else ("brow" if "brow" in m.name.lower() else "stubble")) for m in face_mats)
    _polish_hair_and_scalp(hair, babyhair, brows, lashes, scalp_cap); return {"hair_mats": h_cnt, "overshirt": bool(shirt), "jeans_solidify": bool(jeans)}
def apply_all_p20_hero_shaders(hero: dict[str, Any], col: Any = None) -> dict[str, Any]:
    """Apply all S3-20 Day-1 hero locks: legacy hide, jet-black pupils, warm skin, 2K woven cotton & espresso hair."""
    return {"legacy_hidden": _hide_legacy_clay_assets(hero, col), **patch_eyes_and_skin(hero.get("body"), hero.get("eyes"), list(hero.get("tear_meniscus") or ())), **patch_wardrobe_and_hair(hero), **_sculpt_beat6_rembrandt_lighting(col, hero)}
apply_hero_shaders = apply_all_p20_hero_shaders
