"""p18_hero_shaders.py — S3-18 QA3 Hero Shaders + Beat 6B Wet Soda Gloss, Droplets, Foam & Nose Drip (<= 350L)."""
from __future__ import annotations
from collections import deque
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p18_contract as C, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402
PERM_HIDE_TOKENS, BEAT6B_FX_TOKENS, _NO_SHADOW_TOKENS = ("short04", "eyebrow002", "eyelashes01", "whiteundershirt"), ("p18_hero_sodadrops", "p18_hero_sodafoam", "p18_hero_nosedrip"), ("high-poly", "cornea", "meniscus", "lash", "brow")
_SCLERA_IVORY, _OVERSHIRT_OLIVE, _TROUSER_CHARCOAL, _X_PART, _HEAD_C = (0.95, 0.92, 0.89, 1.0), (0.148, 0.188, 0.158, 1.0), (0.036, 0.042, 0.048, 1.0), -0.036, np.array((0.0, -0.055, 1.655), dtype=np.float32)
_SHIRT_BF_LIFT = (("Base Color", (0.056, 0.072, 0.060, 1.0)), ("Roughness", 0.96), ("Specular IOR Level", 0.02), ("Sheen Weight", 0.0), ("Coat Weight", 0.0), ("Emission Strength", 0.0))
_HAIR_HEAD_MATS, _HAIR_FACE_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"), ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_HAIR_SPECS = {
    "head": ((("IOR", 1.26), ("Coat", 0.0), ("Reflection", 0.30), ("Offset", 0.058), ("Radial Roughness", 0.56), ("Melanin Redness", 0.10), ("Random Roughness", 0.22), ("Random Color", 0.24)), (0.44, 0.48), (0.76, 0.90), (0.14, 0.085, 0.048, 1.0), (0.032, 0.018, 0.010, 1.0), 0.50),
    "baby": ((("IOR", 1.26), ("Coat", 0.0), ("Reflection", 0.30), ("Offset", 0.058), ("Radial Roughness", 0.56), ("Melanin Redness", 0.10), ("Random Roughness", 0.22), ("Random Color", 0.24)), (0.44, 0.48), (0.76, 0.90), (0.14, 0.085, 0.048, 1.0), (0.032, 0.018, 0.010, 1.0), 0.50),
    "brow": ((("IOR", 1.48), ("Coat", 0.06), ("Radial Roughness", 0.44), ("Melanin Redness", 0.14)), (0.34, 0.44), (0.70, 0.82), (0.86, 0.74, 0.62, 1.0), (0.022, 0.013, 0.007, 1.0), 0.32),
    "lash": ((("IOR", 1.42), ("Coat", 0.00), ("Radial Roughness", 0.48), ("Melanin Redness", 0.08)), (0.42, 0.52), (0.96, 1.00), (0.88, 0.82, 0.76, 1.0), (0.002, 0.001, 0.001, 1.0), 0.72),
    "stubble": ((("IOR", 1.46), ("Coat", 0.08), ("Radial Roughness", 0.44), ("Melanin Redness", 0.14)), (0.36, 0.46), (0.68, 0.80), (0.86, 0.74, 0.62, 1.0), (0.028, 0.016, 0.010, 1.0), 0.20),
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
def _key_wet_coat(nt: Any, bsdf: Any, coat_on: float, rough_on: float, f_on: int, tf: int) -> None:
    if (cw := bsdf.inputs.get("Coat Weight")) is None or cw.is_linked: return
    _set_in(bsdf, "Coat Roughness", float(rough_on)); [(setattr(cw, "default_value", float(v)), cw.keyframe_insert("default_value", frame=int(fr))) for fr, v in ((1, 0.0), (f_on - 1, 0.0), (f_on, coat_on), (tf, coat_on))]; SA.set_fcurve_interp(nt, "CONSTANT")
def _hide_legacy_clay_assets(hero: dict[str, Any], col: Any = None) -> int:
    rig, us, objs = hero.get("rig"), hero.get("undershirt"), set(hero.get("objects") or ()) | set(bpy.data.objects) | (set(hero["rig"].children_recursive) if hero.get("rig") else set()) | (set(col.objects) if (col and hasattr(col, "objects")) else set())
    return sum(1 for ob in objs if ob is not None and ob.type != "CURVES" and (ob == us or any(t in ob.name.lower() for t in PERM_HIDE_TOKENS)) and (ob.animation_data_clear() if ob.animation_data else None) is None and not (setattr(ob, "hide_render", True) or setattr(ob, "hide_viewport", True)))
def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None) -> None:
    [nt.nodes.remove(o) for nm in ("P18_ScleraAO", "P18_ScleraAO_MR", "P18_ScleraAO_Mul", "P15_ScleraAO", "P15_ScleraAO_MR", "P15_ScleraAO_Mul") if (o := nt.nodes.get(nm)) is not None]
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
    ao.name, mr.name, mul.name, ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value, mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = "P18_ScleraAO", "P18_ScleraAO_MR", "P18_ScleraAO_Mul", 8, False, False, 0.036, True, 0.42, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    [nt.links.remove(lk) for lk in list(dst_sock.links)]
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = _SCLERA_IVORY
    _links(nt, ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)))
def _splice_bump(nt: Any, norm_s: Any, pref: str, tc_obj: Any, sc: float, dw: float, bs: float, bd: float, add_noise: bool = False) -> None:
    cur = norm_s
    while cur is not None and cur.is_linked and cur.links[0].from_node.name.startswith(pref): cur = cur.links[0].from_node.inputs.get("Normal")
    prev_n = cur.links[0].from_socket if (cur is not None and cur.is_linked) else None; [nt.nodes.remove(n) for n in [x for x in nt.nodes if x.name.startswith(pref)]]; [nt.links.remove(lk) for lk in list(norm_s.links)]
    tc, wv, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeBump")); tc.name, wv.name, bmp.name = f"{pref}TC", f"{pref}Wave", f"{pref}Bump"
    if tc_obj is not None: tc.object = tc_obj
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "BANDS", "DIAGONAL", sc, dw, 3.0, bs, bd
    if add_noise:
        mp, ns, mx = (nt.nodes.new(k) for k in ("ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix"))
        mp.name, ns.name, mx.name, mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, mx.data_type, mx.inputs[0].default_value = f"{pref}Map", f"{pref}Noise", f"{pref}Mix", (1.6, 1.4, 0.9), (0.35, -0.25, 0.55), 12.0, 4.0, 0.55, "FLOAT", 0.45
        _links(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wv.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (wv.outputs["Fac"], mx.inputs[2]), (ns.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"])))
    else: _links(nt, ((tc.outputs["Object"], wv.inputs["Vector"]), (wv.outputs["Fac"], bmp.inputs["Height"])))
    if prev_n is not None: nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], norm_s)
def warm_grade_mpfb_skin(body: Any) -> dict[str, int]:
    """V22 Warm SSS Skin (SSS 0.28, Rough 0.40..0.48, Spec 0.22) + subtle non-glazed Beat 6B damp sheen (Coat <= 0.08)."""
    st, f_on, tf = {"skin": 0, "lips": 0}, int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), int(C.TOTAL_FRAMES)
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, nt = mat.name.lower(), mat.node_tree; gam, hsv = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None), nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
        if "lip" in low:
            if gam is not None: _set_in(gam, "Gamma", 1.18)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.08), ("Value", 0.68)))
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED":
                    _unlink_set(nt, nd, "Coat Weight", 0.0); _set_many(nd, (("Specular IOR Level", 0.16), ("Subsurface Weight", 0.26))); _unlink_set(nt, nd, "Subsurface Scale", 0.0045); (_set_in(nd, "Roughness", 0.52) if not _patch_mr(nd.inputs.get("Roughness"), 0.48, 0.58) else None); _key_wet_coat(nt, nd, 0.08, 0.24, f_on, tf); st["lips"] += 1
                elif nd.name == "Hero_Lip_AO_Mix": _patch_mr(nd.inputs[0], 0.82, 1.0)
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            if gam is not None: _set_in(gam, "Gamma", 1.18)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.15), ("Value", 0.72)))
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket; nt.links.remove(nd.inputs["Base Color"].links[0]); g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation"); g2.inputs["Gamma"].default_value = 1.18; _set_many(h2, (("Hue", 0.495), ("Saturation", 1.15), ("Value", 0.72))); _links(nt, ((src_s, g2.inputs["Color"]), (g2.outputs["Color"], h2.inputs["Color"]), (h2.outputs["Color"], nd.inputs["Base Color"])))
                    _set_many(nd, (("IOR", 1.38), ("Specular IOR Level", 0.22), ("Sheen Weight", 0.04), ("Subsurface Weight", 0.28), ("Subsurface Radius", (1.0, 0.34, 0.19)))); _unlink_set(nt, nd, "Subsurface Scale", 0.0045); (_set_in(nd, "Roughness", 0.48) if not _patch_mr(nd.inputs.get("Roughness"), 0.44, 0.52) else None)
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    _key_wet_coat(nt, nd, 0.04, 0.30, f_on, tf); st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": _set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name in ("Hero_Bump_Pores", "Hero_Bump_Grain"): _set_many(nd, (("Strength", 0.36 if "Pores" in nd.name else 0.16), ("Distance", 0.00048 if "Pores" in nd.name else 0.00036)))
                elif nd.type == "MIX" and nd.name == "Hero_RootShadow_Tint" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.16, 0.12, 0.10, 1.0)
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked: orig = float(mat.get("_p18_rs_orig", nd.inputs[1].default_value)); mat["_p18_rs_orig"] = orig; nd.inputs[1].default_value = orig * 0.03
    return st
def patch_eyes_and_skin(body: Any, eyes: Any, tear_m: list[Any]) -> dict[str, int]:
    """V22 Pure Jet-Black Pupils (Diffuse(0,0,0), Math=LESS_THAN, Spec=0, LW<=0.036, R=0.0025 catchlight) & warm SSS skin."""
    st, eye_mats = {"eyes": 0}, {m for m in bpy.data.materials if m and m.node_tree and ("high-poly" in m.name.lower() or any(n.type == "GROUP" and n.inputs.get("EyeWhiteColor") for n in m.node_tree.nodes))}
    if eyes is not None and getattr(eyes, "data", None) is not None:
        if hasattr(eyes, "visible_shadow"): eyes.visible_shadow = False
        eye_mats.update(m for m in eyes.data.materials if m and m.node_tree)
    for mat in eye_mats:
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
            if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked: ew.default_value = _SCLERA_IVORY; st["eyes"] += 1
            _set_many(nd, (("PupilSize", 0.38), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.095, 0.042, 0.010, 1.0)), ("IrisMinorColor", (0.025, 0.010, 0.002, 1.0)), ("IrisSection4Color", (0.002, 0.001, 0.001, 1.0)), ("Clearcoat", 0.0)))
            ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree; [gnt.nodes.remove(n) for n in list(gnt.nodes) if n.name.startswith(("P18_JetBlackPupil_", "P15_JetBlackPupil_", "P14_JetBlackPupil_", "V21_JetBlackPupil_"))]
                for gn in (n for n in gnt.nodes if n.type == "BSDF_PRINCIPLED"): _unlink_set(gnt, gn, "Specular IOR Level", 0.0); _unlink_set(gnt, gn, "Coat Weight", 0.0); _unlink_set(gnt, gn, "Emission Strength", 0.0)
                if (pm_nd := gnt.nodes.get("Math")) is not None and pm_nd.type == "MATH": pm_nd.operation = "LESS_THAN"
                p_mask = pm_nd.outputs["Value"] if pm_nd is not None else (fs.links[0].from_socket if (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked else None)
                ib, lmix = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_mask is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader"); blk.name, pmix.name, blk.inputs["Color"].default_value = "P18_JetBlackPupil_BSDF", "P18_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0)
                    [gnt.links.remove(lk) for lk in list(lmix.inputs[2].links)]; _links(gnt, ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2]))); st["eyes"] += 1
                if (omix := gnt.nodes.get("Hero_Cornea_OMix")) is not None:
                    oc = gnt.nodes.get("P18_CorneaClamp") or gnt.nodes.get("P15_CorneaClamp")
                    src_s = oc.inputs["Value"].links[0].from_socket if (oc and oc.inputs["Value"].is_linked) else (omix.inputs[0].links[0].from_socket if omix.inputs[0].is_linked else None)
                    oc = oc or gnt.nodes.new("ShaderNodeClamp"); oc.name, oc.inputs["Min"].default_value, oc.inputs["Max"].default_value = "P18_CorneaClamp", 0.004, 0.052
                    if src_s is not None: [gnt.links.remove(lk) for lk in list(oc.inputs["Value"].links) + list(omix.inputs[0].links)]; _links(gnt, ((src_s, oc.inputs["Value"]), (oc.outputs["Result"], omix.inputs[0])))
                for nm, k, v in (("Hero_Cornea_LW", "Blend", 0.052), ("Hero_Cornea_Fr", "IOR", 1.036), ("Hero_Cornea_Gl", "Color", (1.0, 1.0, 1.0, 1.0)), ("Hero_Cornea_Gl", "Roughness", 0.005)):
                    if (gn := gnt.nodes.get(nm)) is not None: _set_in(gn, k, v)
                if (col_m := gnt.nodes.get("Hero_Iris_Collarette_Mix")) is not None and not col_m.inputs[7].is_linked: col_m.inputs[7].default_value = (0.22, 0.105, 0.020, 1.0)
                if (m12 := gnt.nodes.get("Math.012")) is not None and not m12.inputs[1].is_linked: m12.inputs[1].default_value = 0.64
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: _patch_mr(lm.inputs[0], 0.0, 0.84)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _wire_sclera_ao(gnt, c2, sc.outputs[2]); ao_wired = True
            if not ao_wired and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P18_ScleraAO_Mul"): _wire_sclera_ao(mat.node_tree, ew, None)
    for tm in (o for o in tear_m if o is not None and getattr(o, "data", None) is not None):
        if hasattr(tm, "visible_shadow"): tm.visible_shadow = False
        for nd in (n for m in set(tm.data.materials) if m and m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Coat Weight", 0.0), ("Specular IOR Level", 0.14), ("Roughness", 0.010)))
    st.update(warm_grade_mpfb_skin(body)); return st
def _resolve_weave_norm() -> Any | None:
    if (im := next((i for i in bpy.data.images if i.name.lower() == "denim_fabric_nor_gl_2k.jpg"), None)) is not None: return im
    p = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR))) / "textures_ph/denim_fabric_2k/denim_fabric_nor_gl_2k.jpg"
    if not p.is_file():
        try: p = Path(cc0_assets.fetch_polyhaven_pbr("denim_fabric", res="2k").get("normal") or "")
        except Exception: pass
    return bpy.data.images.load(str(p), check_existing=True) if p.is_file() else next((i for i in bpy.data.images if any(k in i.name.lower() for k in ("denim_fabric_06_nor_gl", "fabric030_2k-jpg_normalgl"))), None)
def _rebuild_woven_garment_mat(mat: Any, obj: Any, tint_rgba: tuple[float, ...], sheen_rgba: tuple[float, ...], pref: str, is_shirt: bool) -> None:
    nt, imgs, weave_norm = mat.node_tree, {}, _resolve_weave_norm()
    for im in [nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image] + [i for i in bpy.data.images if "fabric030" in i.name.lower()]:
        for k, tk in (("color", "_color"), ("ao", "ambientocclusion")):
            if k not in imgs and tk in im.name.lower(): imgs[k] = im
    nt.nodes.clear(); n = nt.nodes.new; out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (22.0, 22.0, 22.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(im: Any | None, nc: bool) -> Any | None:
        if im is None: return None
        tx = n("ShaderNodeTexImage"); tx.image, tx.image.colorspace_settings.name = im, "Non-Color" if nc else "sRGB"; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    col_s: Any = None
    if (c_s := _img(imgs.get("color"), False)) is not None:
        hsv, mx = n("ShaderNodeHueSaturation"), n("ShaderNodeMix"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value, mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = 0.08, 1.15, "RGBA", "MULTIPLY", True, 1.0, tint_rgba; _links(nt, ((c_s, hsv.inputs["Color"]), (hsv.outputs["Color"], mx.inputs[6]))); col_s = mx.outputs[2]
    if col_s is not None and (ao_s := _img(imgs.get("ao"), True)) is not None:
        ma = n("ShaderNodeMix"); ma.data_type, ma.blend_type, ma.clamp_factor, ma.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.50; _links(nt, ((col_s, ma.inputs[6]), (ao_s, ma.inputs[7]))); col_s = ma.outputs[2]
    fao, fmr, fmx = n("ShaderNodeAmbientOcclusion"), n("ShaderNodeMapRange"), n("ShaderNodeMix"); fao.samples, fao.inputs["Distance"].default_value, fmr.clamp, fmr.inputs["To Min"].default_value, fmr.inputs["To Max"].default_value, fmx.data_type, fmx.blend_type, fmx.clamp_factor, fmx.clamp_result, fmx.inputs[0].default_value = 8, 0.062, True, 0.46, 1.0, "RGBA", "MULTIPLY", True, True, 1.0
    if col_s is not None: nt.links.new(col_s, fmx.inputs[6])
    else: fmx.inputs[6].default_value = tint_rgba
    _links(nt, ((fao.outputs["AO"], fmr.inputs["Value"]), (fmr.outputs["Result"], fmx.inputs[7])))
    if (nm_s := _img(weave_norm, True)) is not None: nmp = n("ShaderNodeNormalMap"); nmp.name, nmp.inputs["Strength"].default_value = f"{pref}WovenNorm", 2.5; _links(nt, ((nm_s, nmp.inputs["Color"]), (nmp.outputs["Normal"], bsdf.inputs["Normal"])))
    _splice_bump(nt, bsdf.inputs["Normal"], f"{pref}Fold_", obj, 7.2, 5.0, 0.42 if is_shirt else 0.58, 0.0028 if is_shirt else 0.0040, True)
    _set_many(bsdf, (("Roughness", 0.88), ("Specular IOR Level", 0.09 if is_shirt else 0.06), ("Coat Weight", 0.0), ("Coat Roughness", 0.48), ("Sheen Weight", 0.34 if is_shirt else 0.12), ("Sheen Roughness", 0.72), ("Sheen Tint", sheen_rgba)))
    if is_shirt:
        f_on, tf = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), int(C.TOTAL_FRAMES)
        wtc, wns, wmr, wval, wmul, wcol, wrgh, wct = (n(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeValue", "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMath"))
        if obj is not None: wtc.object = obj
        wns.inputs["Scale"].default_value, wns.inputs["Detail"].default_value, wns.inputs["Roughness"].default_value, wmr.clamp, wmr.interpolation_type, wmr.inputs["From Min"].default_value, wmr.inputs["From Max"].default_value = 5.8, 5.0, 0.62, True, "SMOOTHSTEP", 0.45, 0.63
        wmul.operation, wcol.data_type, wcol.blend_type, wcol.clamp_factor, wcol.inputs[7].default_value = "MULTIPLY", "RGBA", "MULTIPLY", True, (0.68, 0.66, 0.62, 1.0)
        wrgh.data_type, wrgh.clamp_factor, wrgh.inputs[2].default_value, wrgh.inputs[3].default_value, wct.operation, wct.inputs[1].default_value = "FLOAT", True, 0.90, 0.62, "MULTIPLY", 0.04
        [(setattr(wval.outputs[0], "default_value", float(v)), wval.outputs[0].keyframe_insert("default_value", frame=int(fr))) for fr, v in ((1, 0.0), (f_on - 1, 0.0), (f_on, 1.0), (tf, 1.0))]; SA.set_fcurve_interp(nt, "CONSTANT")
        _links(nt, ((wtc.outputs["Object"], wns.inputs["Vector"]), (wns.outputs["Fac"], wmr.inputs["Value"]), (wmr.outputs["Result"], wmul.inputs[0]), (wval.outputs[0], wmul.inputs[1]), (wmul.outputs["Value"], wcol.inputs[0]), (fmx.outputs[2], wcol.inputs[6]), (wcol.outputs[2], bsdf.inputs["Base Color"]), (wmul.outputs["Value"], wrgh.inputs[0]), (wrgh.outputs[0], bsdf.inputs["Roughness"]), (wmul.outputs["Value"], wct.inputs[0]), (wct.outputs["Value"], bsdf.inputs["Coat Weight"])))
        geo, bf, mx_sh = n("ShaderNodeNewGeometry"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeMixShader"); _set_many(bf, _SHIRT_BF_LIFT); _links(nt, ((geo.outputs["Backfacing"], mx_sh.inputs[0]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (bf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])))
    else: nt.links.new(fmx.outputs[2], bsdf.inputs["Base Color"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
def _patch_hair_mat(mat: Any, role: str) -> int:
    nt, cnt = mat.node_tree, 0; params, r_rng, m_rng, tint, diff_rgb, diff_fac = _HAIR_SPECS[role]
    hi = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None) or nt.nodes.new("ShaderNodeHairInfo")
    [nt.nodes.remove(o) for o in [n for n in nt.nodes if n.name.startswith(("P18_Strand_", "P15_Strand_", "P15_HairAnisoFloor"))]]
    for nd in (n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"):
        nd.model = "CHIANG"; _set_many(nd, params)
        for sock_n, rng, nm_r in (("Roughness", r_rng, "P18_HairRandR"), ("Melanin", m_rng, "P18_HairRandM")):
            if not _patch_mr(nd.inputs.get(sock_n), *rng):
                mr = nt.nodes.get(nm_r) or nt.nodes.new("ShaderNodeMapRange"); mr.name, mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = nm_r, True, rng[0], rng[1]; _links(nt, ((hi.outputs["Random"], mr.inputs["Value"]), (mr.outputs["Result"], nd.inputs[sock_n])))
        if (s_t := nd.inputs.get("Tint")) is not None:
            if s_t.is_linked and s_t.links[0].from_node.type == "MIX": s_t.links[0].from_node.inputs[6].default_value = s_t.links[0].from_node.inputs[7].default_value = tint
            else: [nt.links.remove(lk) for lk in list(s_t.links)]; s_t.default_value = tint
        if role in ("head", "baby"):
            if (old_f := nt.nodes.get("P18_HairDiffFloor")) is not None and old_f.type != "BSDF_PRINCIPLED": nt.nodes.remove(old_f)
            diff = nt.nodes.get("P18_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfPrincipled"); diff.name = "P18_HairDiffFloor"; _set_many(diff, (("Specular IOR Level", 0.06), ("Coat Weight", 0.0), ("Anisotropic", 0.72), ("Anisotropic Rotation", 0.25), ("Sheen Weight", 0.04), ("Sheen Roughness", 0.72)))
            smx, rmr = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMapRange"); smx.name, rmr.name, smx.data_type, smx.clamp_factor, smx.inputs[6].default_value, smx.inputs[7].default_value, rmr.clamp, rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = "P18_Strand_ColMix", "P18_Strand_RoughMR", "RGBA", True, diff_rgb, (0.044, 0.026, 0.014, 1.0), True, 0.43, 0.49; [nt.links.remove(lk) for lk in list(diff.inputs["Base Color"].links) + list(diff.inputs["Roughness"].links)]; _links(nt, ((hi.outputs["Random"], smx.inputs[0]), (smx.outputs[2], diff.inputs["Base Color"]), (hi.outputs["Random"], rmr.inputs["Value"]), (rmr.outputs["Result"], diff.inputs["Roughness"])))
        else: diff = nt.nodes.get("P18_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.name, diff.inputs["Color"].default_value = "P18_HairDiffFloor", diff_rgb
        if (mix_d := nt.nodes.get("P18_HairDiffMix")) is None:
            dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]; [nt.links.remove(lk) for lk in list(nd.outputs["BSDF"].links)]; mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P18_HairDiffMix"; _links(nt, ((nd.outputs["BSDF"], mix_d.inputs[1]), (diff.outputs["BSDF"], mix_d.inputs[2])) + tuple((mix_d.outputs["Shader"], ds) for ds in dsts))
        else: [nt.links.remove(lk) for lk in list(mix_d.inputs[2].links)]; nt.links.new(diff.outputs["BSDF"], mix_d.inputs[2])
        mix_d.inputs[0].default_value = diff_fac
        if role in ("head", "baby"):
            if (mr := nt.nodes.get("P18_HairRootFeather_MR")) is None:
                mr, tr, mix_r = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader")); mr.name, tr.name, mix_r.name, mr.interpolation_type, mr.clamp = "P18_HairRootFeather_MR", "P18_HairRootFeather_Tr", "P18_HairRootFeather_Mix", "SMOOTHSTEP", True; dsts = [lk.to_socket for lk in list(mix_d.outputs["Shader"].links)]; [nt.links.remove(lk) for lk in list(mix_d.outputs["Shader"].links)]; _links(nt, ((hi.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]), (tr.outputs["BSDF"], mix_r.inputs[1]), (mix_d.outputs["Shader"], mix_r.inputs[2])) + tuple((mix_r.outputs["Shader"], ds) for ds in dsts))
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.008, 0.095
        if role in ("lash", "brow"): [([nt.links.remove(lk) for lk in list(mnd.inputs["Surface"].links)], nt.links.new(mix_d.outputs["Shader"], mnd.inputs["Surface"])) for mnd in nt.nodes if mnd.type == "OUTPUT_MATERIAL"]
        cnt += 1
    return cnt
def _polish_hair_and_scalp(hair: Any, babyhair: Any, brows: Any, lashes: Any, scalp_cap: Any) -> int:
    extra_c = [o for o in bpy.data.objects if o.type == "CURVES" and o not in (hair, babyhair, brows, lashes) and "hair" in o.name.lower() and not any(k in o.name.lower() for k in ("brow", "lash", "stubble"))]
    hc_d, er_d = np.array((0.0, -0.052, 1.662), dtype=np.float32), np.array((0.088, 0.106, 0.082), dtype=np.float32)
    for ob, bridge in [(hair, True), (babyhair, False)] + [(o, True) for o in extra_c]:
        if ob is None or ob.type != "CURVES" or ob.get("_p18_hair_v5"): continue
        pos_d = ob.data.attributes["position"].data; buf = np.empty(len(pos_d) * 3, dtype=np.float32); pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3)
        n_c = len(ob.data.curves); offs = np.empty(n_c + 1, dtype=np.int32); ob.data.curve_offset_data.foreach_get("value", offs); lens = np.diff(offs); cid = np.repeat(np.arange(n_c, dtype=np.int32), lens)
        t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
        h_c, h_c2 = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32), (((np.sin(cid.astype(np.float64) * 93.989 + 19.191) * 24634.6345) % 1.0) - 0.5).astype(np.float32)
        r0, tip0 = pts[offs[:-1]][cid], pts[offs[1:] - 1][cid]
        w_sb = np.maximum(_ss_np(0.050, 0.062, np.abs(r0[:, 0])) * (1.0 - _ss_np(1.620, 1.674, r0[:, 2])) * _ss_np(-0.008, 0.024, -r0[:, 1]), _ss_np(0.050, 0.062, np.abs(tip0[:, 0])) * (1.0 - _ss_np(1.620, 1.674, tip0[:, 2])) * _ss_np(-0.008, 0.024, -tip0[:, 1]))
        w_tmp = _ss_np(0.044, 0.062, np.abs(r0[:, 0])) * _ss_np(1.622, 1.655, r0[:, 2]) * (1.0 - _ss_np(1.690, 1.720, r0[:, 2])) * _ss_np(0.008, 0.046, -r0[:, 1])
        if bridge:
            dx_p = pts[:, 0] - _X_PART; pts[:, 0] += -(dx_p - h_c * 0.0085) * (np.maximum(_ss_np(-0.025, 0.008, pts[:, 1]) * (0.30 + 0.34 * _ss_np(1.640, 1.710, pts[:, 2])), 0.60 * _ss_np(1.695, 1.725, pts[:, 2]) * _ss_np(-0.036, -0.008, pts[:, 1])) * (1.0 - _ss_np(0.001, 0.020, np.abs(dx_p))))
            w_f = _ss_np(0.052, 0.102, -r0[:, 1]) * (1.0 - _ss_np(0.056, 0.074, np.abs(r0[:, 0]))) * (1.0 - _ss_np(0.0, 0.55, t_pt)); pts[:, 0] += (h_c * 0.0036) * w_f; pts[:, 2] += (h_c2 * 0.0038) * w_f; dv = pts - _HEAD_C; pts -= (dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-5)) * (0.00045 * np.maximum(_ss_np(0.035, 0.080, -r0[:, 1]), w_tmp) * (1.0 - _ss_np(0.0, 0.25, t_pt)))[:, None]
        w_str = _ss_np(0.18, 0.95, t_pt) * (1.0 - w_sb); pts[:, 0] += (h_c * 0.0022) * w_str; pts[:, 2] += (h_c2 * 0.0014) * w_str
        # Preserve layered anisotropic hair strand volume (zero ironed helmet!) while trimming wild upright spikes
        r_now = pts[offs[:-1]][cid]; u_r, u_p = np.linalg.norm((r_now - hc_d) / er_d, axis=1), np.linalg.norm((pts - hc_d) / er_d, axis=1)
        w_dm = np.maximum(_ss_np(1.682, 1.708, pts[:, 2]), _ss_np(0.058, 0.092, -pts[:, 1]) * _ss_np(1.674, 1.698, pts[:, 2])) * _ss_np(0.08, 0.38, t_pt)
        u_cap = np.minimum(u_r + (0.085 if bridge else 0.040), (1.165 if bridge else 1.085) + h_c2 * 0.028).astype(np.float32)
        u_tgt = u_p - np.maximum(0.0, u_p - u_cap) * (0.58 * w_dm); pts = hc_d + (pts - hc_d) * (u_tgt / np.maximum(u_p, 1e-5))[:, None]
        pts[:, 2] -= np.maximum(0.0, (pts[:, 2] - r_now[:, 2]) - (0.012 if bridge else 0.006)) * (0.72 * _ss_np(1.702, 1.726, pts[:, 2]) * _ss_np(0.12, 0.45, t_pt))
        if np.any(w_sb > 1e-3): r_cur = pts[offs[:-1]][cid]; sb_l = 0.26 + 0.46 * _ss_np(1.606, 1.670, r_cur[:, 2]) + 0.06 * h_c2; pts = r_cur + (pts - r_cur) * (1.0 - (1.0 - sb_l) * w_sb).astype(np.float32)[:, None]; pts[:, 0] -= np.sign(pts[:, 0]) * (0.0018 * w_sb * _ss_np(0.08, 0.75, t_pt))
        pos_d.foreach_set("vector", pts.astype(np.float32).ravel())
        if (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); w_hl = _ss_np(0.072, 0.118, -pts[:, 1]) * (1.0 - _ss_np(0.0, 0.42, t_pt))
            sb_rad = (0.00005 + 0.00013 * _ss_np(1.606, 1.670, pts[:, 2])) * (1.0 - 0.35 * t_pt); base_r = rad * (0.96 + 0.22 * h_c).astype(np.float32) * (1.0 - 0.34 * t_pt) * (1.0 - 0.42 * w_hl); ra.data.foreach_set("value", (base_r * (1.0 - w_sb) + np.minimum(base_r, sb_rad) * w_sb).astype(np.float32))
        if (ta := ob.data.attributes.get("loc_tbn")) is not None:
            tbuf = np.empty(len(ta.data) * 3, dtype=np.float32); ta.data.foreach_get("vector", tbuf); tbn = tbuf.reshape(-1, 3); w_up = _ss_np(1.650, 1.682, r0[:, 2]); xyl = np.hypot(tbn[:, 0], tbn[:, 1]); xyc = (0.008 + 0.007 * (1.0 - w_up)) * (0.35 + 0.65 * t_pt); tbn[:, :2] *= np.minimum(1.0, xyc / np.maximum(xyl, 1e-5))[:, None]; tbn[:, 2] = np.minimum(tbn[:, 2], (0.0012 - 0.0008 * w_up) * t_pt - (tbn[:, 0] ** 2 + tbn[:, 1] ** 2) / 0.165); ta.data.foreach_set("vector", tbn.astype(np.float32).ravel())
        ob.data.update_tag(); ob["_p18_hair_v5"] = True
    for ob, sc_val, tag in ((brows, 1.24, "_p18_brow_sc"), (lashes, 2.65, "_p18_lash_sc")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None: rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", (rad * np.float32(sc_val)).astype(np.float32)); ob.data.update_tag(); ob[tag] = True
    if scalp_cap is not None and scalp_cap.type == "MESH" and (sa := scalp_cap.data.attributes.get("scalp_alpha")) is not None:
        n_v = len(scalp_cap.data.vertices); buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf); co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3); bm = bmesh.new(); bm.from_mesh(scalp_cap.data); fb = np.array([v.co[:] for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.020], dtype=np.float32); bm.free()
        if len(fb): buf = np.minimum(buf, (1.0 - (1.0 - _ss_np(-0.074, -0.032, co[:, 1])) * (1.0 - _ss_np(0.018, 0.038, np.linalg.norm(co[:, None, :] - fb[None, :, :], axis=2).min(axis=1)))).astype(np.float32))
        buf *= (1.0 - _ss_np(0.048, 0.062, np.abs(co[:, 0])) * (1.0 - _ss_np(1.625, 1.674, co[:, 2])) * _ss_np(-0.008, 0.024, -co[:, 1])) * (1.0 - _ss_np(0.072, 0.112, -co[:, 1])); buf[co[:, 1] > 0.015] = 1.0; sa.data.foreach_set("value", buf.astype(np.float32)); scalp_cap.data.update()
    for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])) if m and m.node_tree}:
        for nd in (n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _unlink_set(m.node_tree, nd, "Base Color", (0.012, 0.006, 0.003, 1.0)); _unlink_set(m.node_tree, nd, "Roughness", 0.94); _set_many(nd, (("Specular IOR Level", 0.01), ("Coat Weight", 0.0), ("Anisotropic", 0.0)))
    return 1
def _sculpt_overshirt_and_waist(hero: dict[str, Any], shirt: Any, jeans: Any, jst: Any) -> None:
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p18_collar_v5"):
        bm, rig, sleeve_sv = bmesh.new(), hero.get("rig"), []; bm.from_mesh(shirt.data)
        _pt = lambda bn, fb: np.array(rig.data.bones[bn].head_local[:], dtype=np.float64) if (rig and bn in rig.data.bones) else np.array(fb, dtype=np.float64)
        segs = [(sgn, _pt(f"upperarm01.{s}", (sgn * 0.1875, -0.0198, 1.4035)), _pt(f"lowerarm01.{s}", (sgn * 0.3547, -0.0198, 1.2130)), _pt(f"wrist.{s}", (sgn * 0.4859, -0.2049, 1.0884))) for sgn, s in ((1.0, "L"), (-1.0, "R"))]
        for v in bm.verts:
            x0, y0, z0, ax0 = float(v.co.x), float(v.co.y), float(v.co.z), abs(float(v.co.x))
            if z0 < 1.430 and ax0 < 0.240 and (rh := math.hypot(x0, y0 + 0.015)) > 0.05:
                ang, w_hm, w_pkt = math.atan2(y0 + 0.015, x0), 1.0 - _ss_f(0.890, 1.045, z0), (_ss_f(0.06, 0.13, ax0) if (y0 < -0.095 and z0 > 1.04) else 1.0)
                w_tor, w_wst = _ss_f(0.920, 1.040, z0) * (1.0 - _ss_f(1.370, 1.430, z0)) * (1.0 - _ss_f(0.185, 0.235, ax0)), _ss_f(0.905, 1.015, z0) * (1.0 - _ss_f(1.280, 1.385, z0)) * (1.0 - _ss_f(0.185, 0.235, ax0))
                dr = w_hm * (-0.0025 * _ss_f(0.155, 0.192, rh) + 0.0024 * math.sin(ang * 4.0 + 0.5) + 0.0016 * math.cos(ang * 7.0 - 0.9)) + 0.0130 * w_wst + w_tor * (0.0052 * w_pkt + (0.55 + 0.45 * w_pkt) * (0.0054 * math.sin(z0 * 36.0 + ax0 * 18.0 + y0 * 6.0) + 0.0024 * math.cos(z0 * 62.0 - x0 * 22.0 + 1.1)))
                v.co.x += (x0 / rh) * dr; v.co.y += ((y0 + 0.015) / rh) * dr; v.co.z -= w_hm * (0.0038 + 0.0018 * math.cos(ang * 4.0 + 0.5))
            if z0 > 1.415 and ax0 < 0.155 and (w_col := _ss_f(1.415, 1.454, z0) * (1.0 - _ss_f(0.112, 0.155, ax0))) > 1e-4:
                w_bk = _ss_f(-0.008, 0.032, y0); z_cap = 1.496 * (1.0 - w_bk) + 1.500 * w_bk
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.32 * (1.0 - w_bk) + 0.18 * w_bk)
                v.co.z += 0.0055 * _ss_f(1.422, 1.456, z0) * _ss_f(0.044, 0.074, ax0) * (1.0 - _ss_f(0.098, 0.138, ax0))
                if (r_nk := math.hypot(x0, dy := y0 + 0.005)) > 1e-5:
                    r_tgt = 0.076 * (1.0 - w_bk) + 0.058 * w_bk; w_pull, w_push = w_col * _ss_f(0.006, 0.036, y0), w_col * (1.0 - w_bk) * _ss_f(-0.068, -0.022, y0)
                    sc = 1.0 + (r_tgt / r_nk - 1.0) * (w_pull * 0.80 if r_nk > r_tgt else w_push * 0.90); v.co.x, v.co.y = x0 * sc, -0.005 + dy * sc
            if ax0 >= 0.165:
                sgn = 1.0 if x0 >= 0.0 else -1.0; _, ua, el, wr = segs[0] if sgn > 0.0 else segs[1]; p, ab1, ab2 = np.array((x0, y0, z0)), el - ua, wr - el
                t1, t2 = float(np.clip(np.dot(p - ua, ab1) / max(1e-8, float(np.dot(ab1, ab1))), 0.0, 1.0)), float(np.clip(np.dot(p - el, ab2) / max(1e-8, float(np.dot(ab2, ab2))), 0.0, 1.0))
                d1, d2 = p - (ua + t1 * ab1), p - (el + t2 * ab2); r1, r2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2)); r, d, ta = (r1, d1, t1 * 0.5) if r1 <= r2 else (r2, d2, 0.5 + t2 * 0.5)
                if 1e-4 < r <= 0.130 and (ws := _ss_f(0.165, 0.218, ax0) * (1.0 - _ss_f(0.108, 0.130, r))) > 1e-4:
                    rd, w_cuff = d / r, _ss_f(0.76, 0.96, ta); w_ease = ws * (1.0 - w_cuff); w_fld = w_ease * _ss_f(0.06, 0.18, ta) * (1.0 - _ss_f(0.72, 0.86, ta))
                    elb_f = w_ease * math.exp(-((ta - 0.48) / 0.22) ** 2) * (0.60 + 0.40 * max(0.0, -float(rd[1]))) * (0.0030 * math.sin(ta * 34.0 + float(rd[1]) * 2.4 + 0.4 * sgn) + 0.0014 * math.cos(ta * 58.0 - float(rd[2]) * 2.8))
                    ls = (0.0095 + 0.0028 * (1.0 - _ss_f(0.32, 0.56, ta))) * w_ease + elb_f + 0.0028 * w_fld * (0.55 * math.sin(ta * 22.0 + float(rd[2]) * 2.8 + 0.6 * sgn) + 0.30 * math.cos(ta * 36.0 - float(rd[1]) * 3.2)) + max(-0.004, min(0.004, (0.0420 - r) * 0.34)) * ws * w_cuff
                    v.co.x += float(rd[0] * ls); v.co.y += float(rd[1] * ls); v.co.z += float(rd[2] * ls - 0.0055 * w_ease * max(0.0, -float(rd[2])))
                    sleeve_sv.append(v)
        bm.normal_update(); sh_sv = []
        for v in bm.verts:
            ax, z = abs(float(v.co.x)), float(v.co.z)
            if 0.052 <= ax <= 0.245 and 1.360 <= z <= 1.530 and (w_sh := _ss_f(0.052, 0.078, ax) * (1.0 - _ss_f(0.215, 0.245, ax)) * _ss_f(1.360, 1.402, z) * (1.0 - _ss_f(1.505, 1.530, z))) > 1e-4: v.co += v.normal * (0.0050 * w_sh); sh_sv.append(v)
        if sh_sv: [bmesh.ops.smooth_vert(bm, verts=sh_sv, factor=0.38, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(2)]
        if (sv := [v for v in bm.verts if v.co.z > 1.418 and abs(v.co.x) < 0.135 and math.hypot(v.co.x, v.co.y + 0.008) < 0.135]): [bmesh.ops.smooth_vert(bm, verts=sv, factor=0.42, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(3)]
        if sleeve_sv: [bmesh.ops.smooth_vert(bm, verts=sleeve_sv, factor=0.40, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(2)]
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p18_collar_v5"] = True
    for ob_w, is_j in ((jeans, True), (jst, False)):
        if ob_w is None or ob_w.type != "MESH" or ob_w.get("_p18_waist_v1"): continue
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
            if v.co.z > 0.835 and (rj := math.hypot(float(v.co.x), float(v.co.y) + 0.015)) > 0.06: tk = (0.012 + 0.010 * _ss_f(0.875, 0.945, float(v.co.z))) * _ss_f(0.835, 0.905, float(v.co.z)); v.co.x -= (float(v.co.x) / rj) * tk; v.co.y -= ((float(v.co.y) + 0.015) / rj) * tk
        bm.normal_update(); bm.to_mesh(ob_w.data); bm.free(); ob_w.data.update(); ob_w["_p18_waist_v1"] = True
def _build_beat6b_soda_fx(hero: dict[str, Any], col: Any) -> list[Any]:
    rig, body, shirt = hero.get("rig"), hero.get("body"), hero.get("shirt")
    if rig is None or body is None or col is None: return []
    m_drop = bpy.data.materials.get("Mat_P18_HeroSodaDrop") or bpy.data.materials.new("Mat_P18_HeroSodaDrop"); m_drop.use_nodes = True; nt = m_drop.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, lp, tr, mx = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    _set_many(bsdf, (("Base Color", (0.88, 0.68, 0.42, 1.0)), ("Roughness", 0.03), ("IOR", 1.338), ("Transmission Weight", 0.96), ("Specular IOR Level", 0.55), ("Coat Weight", 0.45), ("Coat Roughness", 0.03))); _links(nt, ((lp.outputs["Is Shadow Ray"], mx.inputs[0]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])))
    created, f_on, f_drip, tf, up_w = [], int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0]), int(C.EV["drip_nose"]), int(C.TOTAL_FRAMES), Vector((0.0, 0.0, 1.0))
    def _sample(src: Any, tgts: list[tuple[float, float, float, float, float]]) -> list[tuple[Vector, Vector, float, float, int]]:
        co = np.empty(len(src.data.vertices) * 3, dtype=np.float32); src.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        return [(Vector((v := src.data.vertices[idx]).co), Vector(v.normal).normalized() if v.normal.length > 1e-5 else Vector((0.0, -1.0, 0.0)), rad, sz, idx) for tx, ty, tz, rad, sz in tgts for idx in (int(np.argmin(np.sum((co - np.array((tx, ty, tz), dtype=np.float32)) ** 2, axis=1))),)]
    def _clings(name: str, src: Any, pts: list[tuple[Vector, Vector, float, float, int]], vg_head: bool) -> Any:
        mesh = bpy.data.meshes.new(name); mesh.materials.append(m_drop); bm = bmesh.new(); lay = bm.verts.layers.int.new("src_idx")
        for p0, nrm, r, sz, s_idx in pts:
            ret, dn = bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0), up_w - nrm * up_w.dot(nrm); dn = dn.normalized() if dn.length > 1e-4 else Vector((0.0, 1.0, 0.0)); side = dn.cross(nrm).normalized()
            for bv in ret["verts"]: lz, ly = float(bv.co.z), float(bv.co.y); bv.co = p0 + nrm * (r * (0.04 + (0.28 * lz if lz > 0.0 else 0.10 * lz))) + side * (bv.co.x * r * (0.42 + 0.58 * _ss_f(1.0, -0.45, ly))) + dn * (ly * r * sz); bv[lay] = s_idx
        bm.verts.ensure_lookup_table(); v_src = [v[lay] for v in bm.verts]; [setattr(f, "smooth", True) for f in bm.faces]; bm.normal_update(); bm.to_mesh(mesh); bm.free(); ob = bpy.data.objects.new(name, mesh); col.objects.link(ob); ob.parent, ob.visible_shadow = rig, False; arm = ob.modifiers.new("Armature", "ARMATURE"); arm.object, arm.use_deform_preserve_volume = rig, True
        if vg_head: ob.vertex_groups.new(name="head").add(list(range(len(mesh.vertices))), 1.0, "REPLACE")
        else: vgs = {g.index: ob.vertex_groups.new(name=g.name) for g in src.vertex_groups}; [vgs[g.group].add([vi], g.weight, "REPLACE") for vi, si in enumerate(v_src) for g in src.data.vertices[si].groups if g.group in vgs and g.weight > 1e-4]
        SA.keyframe_visibility(ob, [], total_frames=tf); return ob
    created.append(_clings("P18_Hero_SodaDrops_Head", body, _sample(body, [(-0.036, -0.152, 1.678, 0.0014, 2.8), (-0.039, -0.151, 1.664, 0.0011, 2.2), (-0.015, -0.158, 1.682, 0.0012, 2.5), (-0.046, -0.149, 1.616, 0.0016, 3.1), (-0.042, -0.152, 1.592, 0.0013, 2.6), (-0.035, -0.150, 1.568, 0.0012, 2.1), (0.032, -0.154, 1.608, 0.0013, 2.4), (0.045, -0.138, 1.576, 0.0015, 2.7), (0.011, -0.166, 1.618, 0.0010, 2.2)]), True))
    if shirt is not None and shirt.type == "MESH": created.append(_clings("P18_Hero_SodaDrops_Shirt", shirt, _sample(shirt, [(-0.105, -0.082, 1.422, 0.0018, 2.0), (-0.095, -0.095, 1.402, 0.0018, 2.1), (-0.062, -0.132, 1.372, 0.0019, 2.3), (0.092, -0.102, 1.402, 0.0017, 2.0), (0.042, -0.134, 1.388, 0.0018, 2.1)]), False))
    nose_pt = _sample(body, [(0.0, -0.176, 1.602, 0.0022, 1.0)])[0][0]; dm = bpy.data.meshes.new("P18_Hero_NoseDrip"); dm.materials.append(m_drop); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=1.0)
    for v in bm.verts: z = float(v.co.z); tap = 0.36 + 0.64 * _ss_f(1.0, -0.35, z); v.co = Vector((v.co.x * 0.0022 * tap, v.co.y * 0.0022 * tap, (z - 1.0) * 0.0032))
    [setattr(f, "smooth", True) for f in bm.faces]; bm.normal_update(); bm.to_mesh(dm); bm.free(); drip = bpy.data.objects.new("P18_Hero_NoseDrip", dm); col.objects.link(drip); drip.visible_shadow, drip.parent, drip.parent_type, drip.parent_bone = False, rig, "BONE", "head"
    if (hb := rig.data.bones.get("head")) is not None: drip.matrix_parent_inverse = (hb.matrix_local @ Matrix.Translation((0.0, hb.length, 0.0))).inverted()
    p_base = nose_pt + Vector((0.0, -0.0012, -0.0015))
    for fr, dz, sc_xy, sc_z in ((f_on, 0.0, 0.72, 0.72), (f_drip - 30, -0.0008, 0.96, 1.05), (f_drip - 10, -0.0022, 1.06, 1.38), (f_drip, -0.0042, 1.00, 1.62), (f_drip + 6, -0.014, 0.92, 1.35), (f_drip + 14, -0.048, 0.90, 1.25), (f_drip + 26, -0.148, 0.88, 1.18), (f_drip + 32, -0.220, 0.85, 1.12)): drip.location, drip.scale = p_base + Vector((0.0, 0.0, dz)), Vector((sc_xy, sc_xy, sc_z)); drip.keyframe_insert("location", frame=int(fr)); drip.keyframe_insert("scale", frame=int(fr))
    SA.set_fcurve_interp(drip, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(drip, [], total_frames=tf); created.append(drip); return created
def patch_wardrobe_and_hair(hero: dict[str, Any]) -> dict[str, Any]:
    body, shirt, pockets, jeans, jst, boots, hair, babyhair, brows, lashes, stubble, scalp_cap = (hero.get(k) for k in ("body", "shirt", "pockets", "jeans", "jeans_stitch", "boots", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap"))
    if hair is None: hair = bpy.data.objects.get("Hero_Goyal_Hair_Curves") or bpy.data.objects.get("GoyalHero_HairCurves")
    [setattr(ob, "visible_shadow", False) for ob in [hero.get("eyes"), lashes, brows] + list(hero.get("tear_meniscus") or ()) + [o for o in (hero.get("objects") or ()) if o and any(t in o.name.lower() for t in _NO_SHADOW_TOKENS)] if ob is not None and hasattr(ob, "visible_shadow")]
    [setattr(am, "use_deform_preserve_volume", True) for cl_o in (shirt, pockets, jeans, boots) if cl_o is not None for am in cl_o.modifiers if am.type == "ARMATURE"]
    [_rebuild_woven_garment_mat(m, shirt, _OVERSHIRT_OLIVE, (0.24, 0.28, 0.25, 1.0), "P18_Shirt_", True) for m in {m for m in (bpy.data.materials.get("Mat_Goyal_Mahogany_Overshirt"), shirt.data.materials[0] if (shirt and getattr(shirt, "data", None) and len(shirt.data.materials) >= 1) else None) if m and m.node_tree}]
    [_rebuild_woven_garment_mat(m, jeans, _TROUSER_CHARCOAL, (0.06, 0.07, 0.08, 1.0), "P18_Trouser_", False) for m in {m for m in (bpy.data.materials.get("Mat_Goyal_RawIndigo_Jeans"), jeans.data.materials[0] if (jeans and getattr(jeans, "data", None) and len(jeans.data.materials) >= 1) else None) if m and m.node_tree}]
    for nd in (n for m in {m for m in (bpy.data.materials.get("Mat_Goyal_Espresso_Boots"), *(list(boots.data.materials) if (boots and getattr(boots, "data", None)) else [])) if m and m.node_tree} for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"): _set_many(nd, (("Specular IOR Level", 0.28), ("Coat Weight", 0.06))); (_set_in(nd, "Roughness", 0.56) if not _patch_mr(nd.inputs.get("Roughness"), 0.50, 0.64) else None)
    if shirt is not None and getattr(shirt, "data", None) is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None:
        sol.use_rim, sol.use_rim_only, sol.use_even_offset, sol.thickness_clamp, sol.thickness, sol.offset = True, True, False, 1.0, 0.0022, 0.0; rm = bpy.data.materials.get("Mat_P18_CollarRim_Dark") or bpy.data.materials.new("Mat_P18_CollarRim_Dark"); rm.use_nodes = True; rnt = rm.node_tree; rnt.nodes.clear(); ro, rb = rnt.nodes.new("ShaderNodeOutputMaterial"), rnt.nodes.new("ShaderNodeBsdfPrincipled"); _set_many(rb, _SHIRT_BF_LIFT); rnt.links.new(rb.outputs["BSDF"], ro.inputs["Surface"])
        (shirt.data.materials.append(rm) if shirt.data.materials.find(rm.name) < 0 else None); (setattr(sol, "material_offset_rim", shirt.data.materials.find(rm.name)) if hasattr(sol, "material_offset_rim") else None)
    for ob_s, toks, cols in ((pockets, ("topstitch", "button"), ((0.085, 0.108, 0.092, 1.0), (0.140, 0.172, 0.148, 1.0))), (jst, ("goldstitch", "denim_gold"), ((0.026, 0.030, 0.034, 1.0), (0.044, 0.048, 0.052, 1.0)))):
        for nd in (n for m in (ob_s.data.materials if ob_s and ob_s.data else ()) if m and m.node_tree and any(t in m.name.lower() for t in toks) for n in m.node_tree.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and not n.inputs[6].is_linked and not n.inputs[7].is_linked): nd.inputs[6].default_value, nd.inputs[7].default_value = cols
    if body is not None and body.type == "MESH":
        for m_msk in (m for m in body.modifiers if m.type == "MASK" and "shirt" in (m.name.lower() + " " + m.vertex_group.lower())):
            if (mvg := body.vertex_groups.get(m_msk.vertex_group)) is not None and (rm := [v.index for v in body.data.vertices if (float(v.co.z) > 1.452 and math.hypot(float(v.co.x), float(v.co.y) + 0.008) < 0.072) or (float(v.co.z) > 1.504 and math.hypot(float(v.co.x), float(v.co.y) + 0.008) < 0.082)]): mvg.remove(rm)
        if (mod := body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.014, mod_name="UnderClothes_Shrink")) is not None:
            mod.strength, mod.show_viewport, mod.show_render = -0.014, True, True; ai, ci = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(body.modifiers) if m == mod), None)
            if ai is not None and ci is not None and ci > ai: body.modifiers.move(ci, ai)
            if (vg := body.vertex_groups.get(mod.vertex_group)) is not None and not body.get("_p18_shrink_v4"):
                for v in body.data.vertices:
                    ax, z, r_nk = abs(float(v.co.x)), float(v.co.z), math.hypot(float(v.co.x), float(v.co.y) + 0.010); w0 = next((g.weight for g in v.groups if g.group == vg.index), 0.0)
                    if z > 1.415 and w0 > 0.0: w0 *= (1.0 - _ss_f(1.415, 1.468, z) * (1.0 - _ss_f(0.072, 0.095, r_nk))) * (1.0 - _ss_f(1.468, 1.494, z))
                    w_sh = 1.00 * _ss_f(0.074, 0.098, ax) * (1.0 - _ss_f(0.220, 0.245, ax)) * _ss_f(1.360, 1.385, z) * (1.0 - _ss_f(1.455, 1.488, z)) * _ss_f(0.078, 0.100, r_nk) if (0.074 <= ax <= 0.245 and 1.360 <= z <= 1.488) else 0.0
                    if (wn := max(w0, w_sh)) > 1e-4 or w0 > 0.0: vg.add([v.index], wn, "REPLACE")
                body["_p18_shrink_v4"] = True
    _sculpt_overshirt_and_waist(hero, shirt, jeans, jst)
    head_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS] + [m for ob in (hair, babyhair) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}; face_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_FACE_MATS] + [m for ob in (brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    h_cnt = sum(_patch_hair_mat(m, "baby" if "baby" in m.name.lower() else "head") for m in head_mats) + sum(_patch_hair_mat(m, "lash" if "lash" in m.name.lower() else ("brow" if "brow" in m.name.lower() else "stubble")) for m in face_mats)
    _polish_hair_and_scalp(hair, babyhair, brows, lashes, scalp_cap); return {"hair_mats": h_cnt, "overshirt": bool(shirt), "jeans_clean": bool(jeans or jst)}
def apply_hero_shaders(hero: dict[str, Any], col: Any = None) -> dict[str, Any]:
    """Apply S3-18 QA3 hero eye, warm SSS skin, 2K matte cotton + damp wet patches, deep espresso hair & translucent drips."""
    st = {"legacy_hidden": _hide_legacy_clay_assets(hero, col), **patch_eyes_and_skin(hero.get("body"), hero.get("eyes"), list(hero.get("tear_meniscus") or ())), **patch_wardrobe_and_hair(hero)}; hero["beat6b_soda_fx"] = _build_beat6b_soda_fx(hero, col or (hero["rig"].users_collection[0] if hero.get("rig") and hero["rig"].users_collection else bpy.context.scene.collection)); st["beat6b_soda_fx"] = [o.name for o in hero["beat6b_soda_fx"]]; return st
