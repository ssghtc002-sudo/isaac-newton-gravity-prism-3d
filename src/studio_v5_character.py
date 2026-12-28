"""studio_v5_character.py — V5 Live-Action Photoreal Human Core: Random-Walk SSS, True Eyes, HUANG Hair & Loose UV Cloth (Blender 5.3)."""
from __future__ import annotations
import math; from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
_EYE_LL_COL, _HEAD_C = "LL_V5_EyesOnly", Vector((0.0, -0.055, 1.655))
_NO_SHADOW_TOK, _LEGACY_PROXY_HIDE = ("high-poly", "cornea", "meniscus", "tear", "lash", "brow"), ("short04", "eyebrow002", "eyelashes01")
_ARCHETYPES: dict[str, dict[str, Any]] = {
    "clean_shaven_espresso": {"mel": (0.78, 0.85), "red": 0.22, "rgh": (0.34, 0.44), "silver": 0.00, "stub_on": False, "stub_len": 1.00, "stub_skin": 0.00, "eevee": (0.040, 0.024, 0.014, 1.0)},
    "rugged_espresso_3day":  {"mel": (0.58, 0.70), "red": 0.28, "rgh": (0.32, 0.44), "silver": 0.00, "stub_on": True,  "stub_len": 1.12, "stub_skin": 0.52, "eevee": (0.058, 0.035, 0.021, 1.0)},
    "rugged_chestnut_3day":  {"mel": (0.50, 0.62), "red": 0.34, "rgh": (0.28, 0.38), "silver": 0.00, "stub_on": True,  "stub_len": 1.08, "stub_skin": 0.28, "eevee": (0.075, 0.040, 0.020, 1.0)},
    "veteran_salt_pepper":   {"mel": (0.68, 0.78), "red": 0.14, "rgh": (0.30, 0.40), "silver": 0.22, "stub_on": True,  "stub_len": 1.50, "stub_skin": 0.38, "eevee": (0.072, 0.068, 0.064, 1.0)},
    "sun_bleached_blonde":   {"mel": (0.26, 0.38), "red": 0.22, "rgh": (0.26, 0.36), "silver": 0.00, "stub_on": True,  "stub_len": 0.65, "stub_skin": 0.10, "eevee": (0.220, 0.165, 0.095, 1.0)},
}
_WARDROBE_STYLES: dict[str, tuple[Any, ...]] = {
    "sleep_henley": ((0.028, 0.044, 0.072), (0.020, 0.025, 0.036), (0.84, 0.92), 0.52, False), "tech_hoodie": ((0.020, 0.022, 0.028), (0.018, 0.020, 0.026), (0.88, 0.95), 0.68, False),
    "loft_denim_duct": ((0.022, 0.042, 0.084), (0.020, 0.025, 0.036), (0.80, 0.88), 0.48, True), "alley_bowling": ((0.018, 0.022, 0.028), (0.016, 0.018, 0.024), (0.76, 0.84), 0.46, False),
    "range_tactical": ((0.030, 0.042, 0.024), (0.058, 0.050, 0.034), (0.82, 0.88), 0.50, True), "patio_drenched": ((0.040, 0.058, 0.046), (0.022, 0.026, 0.032), (0.82, 0.90), 0.50, True),
    "vault_tactical_vest": ((0.016, 0.018, 0.024), (0.016, 0.018, 0.022), (0.80, 0.88), 0.48, False), "casino_vest": ((0.042, 0.016, 0.028), (0.016, 0.018, 0.022), (0.76, 0.84), 0.46, False),
    "workshop_flannel": ((0.125, 0.022, 0.018), (0.022, 0.030, 0.048), (0.88, 0.95), 0.72, True), "workshop_shirt": ((0.024, 0.044, 0.082), (0.020, 0.025, 0.036), (0.82, 0.90), 0.48, True),
}
_ss_np = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)
_set_in = lambda nd, nm, v: (setattr(s, "default_value", v) if nd is not None and (s := nd.inputs.get(nm)) is not None and not s.is_linked else None)
_links = lambda nt, pairs: [nt.links.new(a, b) for a, b in pairs]
_find_bsdf = lambda mat: next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
_clear_links = lambda nt, s: [nt.links.remove(lk) for lk in list(s.links)]
_unlink_set = lambda nt, nd, nm, val: ((_clear_links(nt, s), setattr(s, "default_value", val)) if (nd is not None and (s := nd.inputs.get(nm)) is not None) else None)
def _mr(nt: Any, val_s: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "SMOOTHSTEP", name: str = "") -> Any:
    m = nt.nodes.new("ShaderNodeMapRange"); m.interpolation_type, m.clamp = interp, True; (setattr(m, "name", name) if name else None); [setattr(m.inputs[k], "default_value", float(v)) for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1))]; nt.links.new(val_s, m.inputs["Value"]); return m.outputs["Result"]
def _mm(nt: Any, op: str, a: Any, b: Any = None, *, clamp: bool = False, name: str = "") -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp; (setattr(m, "name", name) if name else None); [(nt.links.new(v, m.inputs[i]) if hasattr(v, "node") else setattr(m.inputs[i], "default_value", float(v))) for i, v in ((0, a), (1, b)) if v is not None]; return m.outputs["Value"]
def _sphere(nt: Any, ov: Any, ctr: tuple[float, float, float], rad: float, name: str = "") -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation, vm.inputs[1].default_value = "DISTANCE", ctr; (setattr(vm, "name", name) if name else None); nt.links.new(ov, vm.inputs[0]); return _mr(nt, vm.outputs["Value"], 0.0, rad, 1.0, 0.0, "SMOOTHSTEP", f"{name}_MR" if name else "")
def _mix_nd(nt: Any, dt: str, fac: Any, a: Any, b: Any, blend: str = "MIX", name: str = "") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dt, True; (setattr(nd, "blend_type", blend) if dt == "RGBA" else None); (setattr(nd, "name", name) if name else None)
    (nt.links.new(fac, nd.inputs[0]) if hasattr(fac, "node") else setattr(nd.inputs[0], "default_value", float(fac))); i0, i1, io = (6, 7, 2) if dt == "RGBA" else (2, 3, 0)
    [(nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", v if dt == "RGBA" else float(v))) for i, v in ((i0, a), (i1, b))]; return nd.outputs[io]
def _resolve_hero(char_objs: Any) -> dict[str, Any]:
    base: dict[str, Any] = {}; objs: list[Any] = []
    if isinstance(char_objs, dict):
        base = {**(char_objs.get("parts") or {}), **char_objs}
        objs += list(base.get("objects") or []) + list(base.get("tear_meniscus") or []) + (list(base["rig"].children_recursive) if base.get("rig") else []) + [v for k, v in base.items() if k not in ("objects", "tear_meniscus", "parts") and isinstance(v, bpy.types.Object)]
    elif char_objs is None: objs = list(bpy.data.objects)
    elif isinstance(char_objs, bpy.types.Object): objs = [char_objs] + list(char_objs.children_recursive)
    else: objs = [o for o in char_objs if isinstance(o, bpy.types.Object)]; objs += [c for o in list(objs) if o.type == "ARMATURE" for c in o.children_recursive]
    uniq = list(dict.fromkeys(o for o in objs if o is not None)); out: dict[str, Any] = {k: base.get(k) for k in ("rig", "body", "eyes", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "pockets", "undershirt", "jeans", "jeans_stitch", "boots", "scalp_cap")}
    out["tear_meniscus"], out["objects"] = list(dict.fromkeys(o for o in (base.get("tear_meniscus") or []) if o is not None)), uniq
    for o in uniq:
        low = o.name.lower()
        if o.type == "ARMATURE" and out["rig"] is None: out["rig"] = o
        elif o.type == "CURVES":
            for k, tok in (("brows", "brow"), ("lashes", "lash"), ("stubble", "stubble"), ("babyhair", "babyhair"), ("hair", "hair")):
                if tok in low and out[k] is None: out[k] = o; break
        elif o.type == "MESH":
            if "driver_body" in low and "." not in o.name and out["body"] is None: out["body"] = o
            elif ("high-poly" in low or ("eye" in low and "brow" not in low and "lash" not in low)) and out["eyes"] is None: out["eyes"] = o
            elif ("tearmeniscus" in low or "tear_meniscus" in low) and o not in out["tear_meniscus"]: out["tear_meniscus"].append(o)
            else:
                for k, toks in (("scalp_cap", ("scalpcap", "scalp_cap")), ("pockets", ("pocket",)), ("undershirt", ("undershirt", "whitetee")), ("jeans_stitch", ("jeansstitch", "jeans_stitch")), ("shirt", ("shirt",)), ("jeans", ("jeans",)), ("boots", ("boots",))):
                    if out[k] is None and any(t in low for t in toks): out[k] = o; break
    if out["body"] is None and (ms := [o for o in uniq if o.type == "MESH"]): out["body"] = max(ms, key=lambda m: len(m.data.vertices))
    return out
def _apply_v5_skin(body: Any, arch: dict[str, Any], wet_tzone: float) -> dict[str, int]:
    """Full Random-Walk Skin SSS preserving Hero_Skin_SSS map, single-stack pores+grain, T-zone Coat & follicle bed."""
    st, wtz = {"skin_mats": 0, "lip_mats": 0, "sss_maps_preserved": 0}, max(0.05, float(wet_tzone))
    for mat in ({m for m in body.data.materials if m and m.node_tree} if (body and getattr(body, "data", None)) else ()):
        low, bsdf, nt = mat.name.lower(), _find_bsdf(mat), mat.node_tree
        if bsdf is None or any(t in low for t in ("nail", "brow", "lash", "eye", "teeth", "tongue", "genital")): continue
        if "lip" in low:
            if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
            [_unlink_set(nt, bsdf, k, v) for k, v in (("Subsurface Weight", 0.80), ("Subsurface Radius", (1.0, 0.20, 0.10)), ("Subsurface Scale", 0.0045), ("Subsurface Anisotropy", 0.80), ("Subsurface IOR", 1.40), ("Diffuse Roughness", 0.24), ("IOR", 1.40), ("Coat Weight", 0.16), ("Coat Roughness", 0.20), ("Coat IOR", 1.42), ("Emission Strength", 0.0))]
            st["lip_mats"] += 1; continue
        if not any(t in low for t in (".body", ".ear", "skin")): continue
        is_body, bc_i = (".body" in low or "skin" in low), bsdf.inputs["Base Color"]
        rm_p = ("P12_NeckFloor", "V21_NeckFloor", "V4_Skin", "V3_Skin", "V3_CreviceAO", "V5_Skin", "V5_Stubble", "Hero_Skin_Pores", "Hero_Pore_Breakup", "Hero_Bump_Pores", "Hero_Grain_Map", "Hero_Skin_Grain", "Hero_Bump_Grain")
        for _ in range(12):
            if not bc_i.is_linked or not (fn := bc_i.links[0].from_node).name.startswith(rm_p): break
            up = fn.inputs[6].links[0].from_socket if (fn.type == "MIX" and len(fn.inputs) > 6 and fn.inputs[6].is_linked) else next((i.links[0].from_socket for i in fn.inputs if i.is_linked and i.type in ("RGBA", "COLOR")), None)
            _clear_links(nt, bc_i); (nt.links.new(up, bc_i) if up is not None else None)
        [nt.nodes.remove(nd) for nd in list(nt.nodes) if nd.name.startswith(rm_p)]
        if not bc_i.is_linked and (rnd := next((nt.nodes.get(k) for k in ("Hero_RootShadow_Mix", "Hero_CavityAO_Mix", "Hero_Spherical_Vascular_Mix", "Hero_AgX_HSV", "Hero_AgX_Gamma", "Hero_Skin_Diffuse") if nt.nodes.get(k) is not None), None)) is not None: nt.links.new(rnd.outputs[2 if rnd.type == "MIX" else 0], bc_i)
        if (gm := nt.nodes.get("Hero_AgX_Gamma")) is not None and not gm.inputs["Gamma"].is_linked: gm.inputs["Gamma"].default_value = 1.22
        if (hs := nt.nodes.get("Hero_AgX_HSV")) is not None: hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 1.15, 0.75
        if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        [_unlink_set(nt, bsdf, k, v) for k, v in (("Emission Strength", 0.0), ("Subsurface Weight", 0.36), ("Subsurface Radius", (0.85, 0.32, 0.18)), ("Subsurface Anisotropy", 0.78), ("Subsurface IOR", 1.40), ("Diffuse Roughness", 0.36), ("IOR", 1.40), ("Coat Roughness", 0.24), ("Coat IOR", 1.47), ("Sheen Weight", 0.06), ("Sheen Roughness", 0.56), ("Sheen Tint", (1.0, 0.90, 0.80, 1.0)))]
        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.name, tc.object = "V5_Skin_TC", body; ov, uv = tc.outputs["Object"], tc.outputs["UV"]; sss_nd = nt.nodes.get("Hero_Skin_SSS")
        if sss_nd is None and (sss_im := next((im for im in bpy.data.images if "sss" in im.name.lower()), None)) is not None: sss_nd = nt.nodes.new("ShaderNodeTexImage"); sss_nd.name, sss_nd.image = "Hero_Skin_SSS", sss_im; nt.links.new(uv, sss_nd.inputs["Vector"])
        if sss_nd is not None and getattr(sss_nd, "image", None) is not None:
            sss_nd.image.colorspace_settings.name = "Non-Color"; bw = nt.nodes.new("ShaderNodeRGBToBW"); bw.name = "V5_Skin_SSS_BW"; _clear_links(nt, bsdf.inputs["Subsurface Scale"])
            _links(nt, ((sss_nd.outputs["Color"], bw.inputs["Color"]), (_mr(nt, bw.outputs["Val"], 0.29, 0.345, 0.0020, 0.0038, "SMOOTHSTEP", "V5_Skin_SSS_MR"), bsdf.inputs["Subsurface Scale"]))); st["sss_maps_preserved"] += 1
        elif not bsdf.inputs["Subsurface Scale"].is_linked: bsdf.inputs["Subsurface Scale"].default_value = 0.0028
        if (ao_old := nt.nodes.get("Hero_Skin_CavityAO")) is not None:
            ao_old.samples, ao_old.only_local, ao_old.inputs["Distance"].default_value = 8, True, 0.045
            if (cm := nt.nodes.get("Hero_CavityAO_Mix")) is not None and cm.inputs[6].is_linked and cm.inputs[6].links[0].from_node.type == "MIX": cm.inputs[6].links[0].from_node.inputs[7].default_value = (0.62, 0.44, 0.36, 1.0)
        else:
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = "V5_Skin_HemoAO", 8, True, 0.045
            bc = bsdf.inputs["Base Color"]; src_c = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _clear_links(nt, bc)
            nt.links.new(_mix_nd(nt, "RGBA", _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.48, 1.0, "SMOOTHSTEP", "V5_Skin_HemoAO_MR"), _mix_nd(nt, "RGBA", 1.0, src_c, (0.62, 0.44, 0.36, 1.0), "MULTIPLY", "V5_Skin_HemoAO_Tint"), src_c, "MIX", "V5_Skin_HemoAO_Mix"), bc)
        if (rsf := nt.nodes.get("Hero_RootShadow_Fac")) is not None and not rsf.inputs[1].is_linked: rsf.inputs[1].default_value = 0.26
        if (rst := nt.nodes.get("Hero_RootShadow_Tint")) is not None and not rst.inputs[7].is_linked: rst.inputs[7].default_value = (0.30, 0.23, 0.18, 1.0)
        vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.name, vor.feature, vor.inputs["Scale"].default_value = "V5_Skin_VorPores", "F1", 720.0; nt.links.new(ov, vor.inputs["Vector"])
        pore_h, stub_mask = _mr(nt, vor.outputs["Distance"], 0.0, 0.52, 0.0, 1.0, "SMOOTHSTEP", "V5_Skin_PoreCav"), None
        if is_body and float(arch.get("stub_skin", 0.0)) > 1e-4:
            jn = _mm(nt, "MAXIMUM", _mm(nt, "MAXIMUM", _sphere(nt, ov, (0.0, -0.140, 1.542), 0.050, "V5_Stubble_Ch"), _mm(nt, "MAXIMUM", _sphere(nt, ov, (0.046, -0.106, 1.566), 0.054, "V5_Stubble_JL"), _sphere(nt, ov, (-0.046, -0.106, 1.566), 0.054, "V5_Stubble_JR"), clamp=True, name="V5_Stubble_JM"), clamp=True, name="V5_Stubble_CJ"), _sphere(nt, ov, (0.0, -0.156, 1.584), 0.026, "V5_Stubble_Lip"), clamp=True, name="V5_Stubble_All")
            mko = _mm(nt, "SUBTRACT", 1.0, _sphere(nt, ov, (0.0, -0.164, 1.570), 0.023, "V5_Stubble_Mouth"), clamp=True, name="V5_Stubble_MKO")
            ns_s, vor_s = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi"); ns_s.name, ns_s.inputs["Scale"].default_value, ns_s.inputs["Detail"].default_value = "V5_Stubble_Break", 28.0, 5.0
            vor_s.name, vor_s.feature, vor_s.inputs["Scale"].default_value, vor_s.inputs["Randomness"].default_value = "V5_Stubble_Vor", "F1", 1450.0, 0.92; _links(nt, ((ov, ns_s.inputs["Vector"]), (ov, vor_s.inputs["Vector"])))
            stub_mask = _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", jn, mko, clamp=True, name="V5_Stubble_Zone"), _mm(nt, "MULTIPLY", _mr(nt, ns_s.outputs["Fac"], 0.25, 0.72, 0.65, 1.0, "SMOOTHSTEP", "V5_Stubble_BM"), _mr(nt, vor_s.outputs["Distance"], 0.0, 0.56, 1.0, 0.26, "SMOOTHSTEP", "V5_Stubble_Dot"), clamp=True, name="V5_Stubble_Pat"), clamp=True, name="V5_Stubble_Mask")
            bc = bsdf.inputs["Base Color"]; src_c = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _clear_links(nt, bc)
            nt.links.new(_mix_nd(nt, "RGBA", _mm(nt, "MULTIPLY", stub_mask, float(arch["stub_skin"]), clamp=True, name="V5_Stubble_Fac"), src_c, (0.20, 0.17, 0.16, 1.0), "MULTIPLY", "V5_Stubble_BaseMix"), bc)
            pore_h = _mm(nt, "SUBTRACT", pore_h, _mm(nt, "MULTIPLY", stub_mask, 0.42, clamp=True, name="V5_Stubble_Dimple"), clamp=True, name="V5_Skin_PoreStub")
        b1, ng, b2 = nt.nodes.new("ShaderNodeBump"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        b1.name, b1.inputs["Strength"].default_value, b1.inputs["Distance"].default_value = "V5_Skin_BumpPores", 0.38, 0.00032
        ng.name, ng.inputs["Scale"].default_value, ng.inputs["Detail"].default_value, ng.inputs["Roughness"].default_value = "V5_Skin_NoiseGrain", 175.0, 8.0, 0.65
        b2.name, b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = "V5_Skin_BumpGrain", 0.18, 0.00036
        [_clear_links(nt, bsdf.inputs[k]) for k in ("Normal", "Coat Normal", "Specular IOR Level", "Coat Weight")]
        _links(nt, ((pore_h, b1.inputs["Height"]), (ov, ng.inputs["Vector"]), (ng.outputs["Fac"], b2.inputs["Height"]), (b1.outputs["Normal"], b2.inputs["Normal"]), (b2.outputs["Normal"], bsdf.inputs["Normal"]), (b2.outputs["Normal"], bsdf.inputs["Coat Normal"]), (_mr(nt, pore_h, 0.0, 1.0, 0.28, 0.34, "LINEAR", "V5_Skin_SpecCav"), bsdf.inputs["Specular IOR Level"])))
        noil = nt.nodes.new("ShaderNodeTexNoise"); noil.name, noil.inputs["Scale"].default_value, noil.inputs["Detail"].default_value = "V5_Skin_OilN", 26.0, 5.0; nt.links.new(ov, noil.inputs["Vector"])
        r_out = _mr(nt, noil.outputs["Fac"], 0.25, 0.75, 0.46, 0.54, "SMOOTHSTEP", "V5_Skin_RghMR")
        if is_body:
            tz = _mm(nt, "MAXIMUM", _sphere(nt, ov, (0.0, -0.175, 1.605), 0.044, "V5_Skin_TZN"), _mm(nt, "MAXIMUM", _sphere(nt, ov, (0.0, -0.157, 1.660), 0.058, "V5_Skin_TZF"), _sphere(nt, ov, (0.0, -0.153, 1.547), 0.032, "V5_Skin_TZC"), clamp=True, name="V5_Skin_TZFC"), clamp=True, name="V5_Skin_TZ")
            nt.links.new(_mr(nt, _mm(nt, "MULTIPLY", tz, _mr(nt, noil.outputs["Fac"], 0.25, 0.80, 0.65, 1.0, "SMOOTHSTEP", "V5_Skin_OilM"), clamp=True, name="V5_Skin_CoatFac"), 0.0, 1.0, 0.04, wtz, "LINEAR", "V5_Skin_CoatMR"), bsdf.inputs["Coat Weight"])
            r_out = _mix_nd(nt, "FLOAT", tz, r_out, 0.38, name="V5_Skin_TZR")
        else: bsdf.inputs["Coat Weight"].default_value = 0.08
        if stub_mask is not None: r_out = _mm(nt, "ADD", r_out, _mm(nt, "MULTIPLY", stub_mask, 0.03, clamp=True, name="V5_Stubble_RAdd"), clamp=True, name="V5_Skin_RStub")
        _clear_links(nt, bsdf.inputs["Roughness"])
        if (rmix := nt.nodes.get("Hero_RootShadow_RMix")) is not None:
            _clear_links(nt, rmix.inputs[2]); nt.links.new(r_out, rmix.inputs[2]); ((_clear_links(nt, rhi.inputs[0]), nt.links.new(r_out, rhi.inputs[0])) if (rhi := nt.nodes.get("Hero_RootShadow_RHi")) is not None else None); nt.links.new(rmix.outputs[0], bsdf.inputs["Roughness"])
        else: nt.links.new(r_out, bsdf.inputs["Roughness"])
        st["skin_mats"] += 1
    return st
def _rebuild_concave_tear_meniscus(tears: list[Any], eyes: Any) -> int:
    """Replace rigid tube tear with concave crescent tear fillet (Glass IOR=1.333, Rough=0.005, Coat=0)."""
    mat = bpy.data.materials.get("Mat_GoyalHero_TearMeniscus") or bpy.data.materials.new("Mat_GoyalHero_TearMeniscus"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, gls, tr, lp, gm, mx = (n(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfGlass", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeMixShader"))
    gls.inputs["Color"].default_value, gls.inputs["Roughness"].default_value, gls.inputs["IOR"].default_value = (1.0, 1.0, 1.0, 1.0), 0.005, 1.333
    _links(nt, ((_mm(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], gm.outputs["Backfacing"], clamp=True), mx.inputs[0]), (gls.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])))
    prof, rebuilt = ((0.0, 0.0), (0.0, 1.0), (-0.28, 0.62), (-0.62, 0.28), (-1.0, 0.0), (-0.50, -0.06)), 0
    for ob in (o for o in tears if o is not None and o.type == "MESH"):
        ob.visible_shadow = False; (setattr(ob.cycles, "use_motion_blur", False) if hasattr(ob, "cycles") else None)
        if not ob.get("_v5_crescent_tear"):
            sgn, n_s, x_in, x_out, y_f, z_l = (-1.0 if ob.name.endswith("_R") else 1.0), 26, 0.0175, 0.0420, -0.1456, 1.6380
            if eyes is not None and eyes.type == "MESH" and (vs := [v.co for v in eyes.data.vertices if v.co.x * sgn > 0.0]): x_in, x_out, y_f, z_l = min(abs(v.x) for v in vs) + 0.0038, max(abs(v.x) for v in vs) - 0.0028, min(v.y for v in vs) + 0.0008, 0.5 * (min(v.z for v in vs) + max(v.z for v in vs)) - 0.0044
            pts = [Vector((sgn * (x_in + (x_out - x_in) * (t := i / n_s)), y_f + 0.0070 * ((2.0 * t - 1.0) ** 2) - 0.0005 * (s := max(0.0, math.sin(math.pi * t))), z_l - 0.0016 * (s ** 0.85))) for i in range(n_s + 1)]
            mid = sum(pts, Vector()) / len(pts); bm = bmesh.new(); rings = [[bm.verts.new((pt - mid) + Vector((0.0, py * (w := 0.00068 * (0.28 + 0.72 * (max(0.0, math.sin(math.pi * i / n_s)) ** 0.6))), pz * w))) for py, pz in prof] for i, pt in enumerate(pts)]
            np_p = len(prof); [setattr(bm.faces.new((rings[i][k], rings[i][(k + 1) % np_p], rings[i + 1][(k + 1) % np_p], rings[i + 1][k])), "smooth", True) for i in range(n_s) for k in range(np_p)]
            bm.faces.new(list(reversed(rings[0]))).smooth = True; bm.faces.new(rings[-1]).smooth = True; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
            while len(ob.data.materials): ob.data.materials.pop()
            ob.data.materials.append(mat); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob["_v5_crescent_tear"] = True
        else: (ob.data.materials.__setitem__(0, mat) if ob.data.materials else ob.data.materials.append(mat))
        rebuilt += 1
    return rebuilt

def _apply_v5_eyes(scene: Any, hero: dict[str, Any], eye_target_obj: Any) -> dict[str, Any]:
    """Optically true outer cornea (Refraction 1.12 + 0.62*Fresnel 1.376 Glossy), jet-black pupil, hazel iris & ONE 10:30 85W DISK catchlight."""
    eyes, rig, tears, eye_cnt = hero.get("eyes"), hero.get("rig"), list(hero.get("tear_meniscus") or ()), 0
    [setattr(ob, "visible_shadow", False) for ob in [eyes, hero.get("lashes"), hero.get("brows")] + tears + [o for o in hero["objects"] if any(t in o.name.lower() for t in _NO_SHADOW_TOK)] if ob is not None and hasattr(ob, "visible_shadow")]
    for mat in ({m for m in eyes.data.materials if m and m.node_tree} if (eyes and getattr(eyes, "data", None)) else ()):
        for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP" and getattr(n, "node_tree", None) is not None):
            if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
            gnt = nd.node_tree; [_set_in(nd, k, v) for k, v in (("EyeWhiteColor", (0.94, 0.91, 0.88, 1.0)), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("PupilSize", 0.42), ("Clearcoat", 0.0), ("IrisMajorColor", (0.058, 0.028, 0.012, 1.0)), ("IrisMinorColor", (0.022, 0.010, 0.005, 1.0)), ("IrisSection4Color", (0.005, 0.003, 0.002, 1.0)))]
            [gnt.nodes.remove(x) for x in list(gnt.nodes) if x.name.startswith(("Hero_Cornea_", "P12_JetBlackPupil_", "V21_JetBlackPupil_", "P12_CorneaClamp", "V5_Eye_"))]
            ib, einfo, gout = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("EyeCoordinateInfo"), gnt.nodes.get("Group Output")
            if ib is not None:
                if hasattr(ib, "subsurface_method"): ib.subsurface_method = "RANDOM_WALK"
                [_unlink_set(gnt, ib, k, v) for k, v in (("Emission Strength", 0.0), ("Specular IOR Level", 0.0), ("Coat Weight", 0.0), ("Transmission Weight", 0.0), ("Diffuse Roughness", 0.18), ("Subsurface Weight", 0.16), ("Subsurface Scale", 0.0022), ("Subsurface Radius", (1.0, 0.45, 0.35)), ("IOR", 1.376))]
            if einfo is not None and ib is not None and gout is not None:
                n = gnt.nodes.new; gls, fr, lp, gm, tr, blk = (n(t) for t in ("ShaderNodeBsdfGlossy", "ShaderNodeFresnel", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfDiffuse"))
                mx_c, mx_p, mx_l, mx_s = (n("ShaderNodeMixShader") for _ in range(4))
                [setattr(xnd, "name", nm) for xnd, nm in ((gls, "V5_Eye_Gl"), (fr, "V5_Eye_Fr"), (lp, "V5_Eye_LP"), (gm, "V5_Eye_Gm"), (tr, "V5_Eye_Tr"), (blk, "V5_Eye_PupilBlk"), (mx_c, "V5_Eye_CorneaMix"), (mx_p, "V5_Eye_PupilMix"), (mx_l, "V5_Eye_LayerMix"), (mx_s, "V5_Eye_ShadowMix"))]
                gls.inputs["Roughness"].default_value, fr.inputs["IOR"].default_value, blk.inputs["Color"].default_value = 0.005, 1.376, (0.0, 0.0, 0.0, 1.0)
                if "Roughness" in blk.inputs: blk.inputs["Roughness"].default_value = 1.0
                c_vis = _mm(gnt, "MULTIPLY", _mm(gnt, "MULTIPLY", fr.outputs["Fac"], 0.65, clamp=True, name="V5_Eye_FrScale"), _mm(gnt, "MULTIPLY", lp.outputs["Is Camera Ray"], _mm(gnt, "SUBTRACT", 1.0, gm.outputs["Backfacing"], clamp=True, name="V5_Eye_Front"), clamp=True, name="V5_Eye_Cam"), clamp=True, name="V5_Eye_CVis")
                p_mask = _mm(gnt, "LESS_THAN", einfo.outputs["PositionWithinIris"], 0.42, clamp=True, name="V5_Eye_PupilLT")
                _links(gnt, ((c_vis, mx_c.inputs[0]), (tr.outputs["BSDF"], mx_c.inputs[1]), (gls.outputs["BSDF"], mx_c.inputs[2]), (p_mask, mx_p.inputs[0]), (ib.outputs["BSDF"], mx_p.inputs[1]), (blk.outputs["BSDF"], mx_p.inputs[2]), (einfo.outputs["IsInRange"], mx_l.inputs[0]), (mx_c.outputs["Shader"], mx_l.inputs[1]), (mx_p.outputs["Shader"], mx_l.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_s.inputs[0]), (mx_l.outputs["Shader"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2])))
                if (out_in := gout.inputs.get("BSDF")) is not None: _clear_links(gnt, out_in); gnt.links.new(mx_s.outputs["Shader"], out_in)
            eye_cnt += 1
    tear_cnt = _rebuild_concave_tear_meniscus(tears, eyes)
    [bpy.data.objects.remove(o, do_unlink=True) for o in list(bpy.data.objects) if o.type == "LIGHT" and any(t in o.name.lower() for t in ("catchlight", "eyecatch", "eye_catch"))]
    col = rig.users_collection[0] if (rig and rig.users_collection) else (scene.collection if scene else bpy.context.scene.collection)
    ll = bpy.data.collections.get(_EYE_LL_COL) or bpy.data.collections.new(_EYE_LL_COL); [ll.objects.link(ob) for ob in [eyes] + tears if ob is not None and ll not in ob.users_collection]
    ld = bpy.data.lights.new("V5_EyeCatchlight", "AREA"); ld.shape, ld.size, ld.energy = "DISK", 0.042, 135.0
    [setattr(ld, k, v) for k, v in (("use_temperature", True), ("temperature", 5800.0), ("spread", math.radians(48.0)), ("diffuse_factor", 0.0), ("specular_factor", 1.0)) if hasattr(ld, k)]
    l_ob = bpy.data.objects.new("V5_EyeCatchlight", ld); col.objects.link(l_ob); l_ob.visible_camera, l_ob.visible_diffuse, l_ob.visible_glossy = False, False, True
    (setattr(l_ob, "visible_transmission", False) if hasattr(l_ob, "visible_transmission") else None); (setattr(l_ob.light_linking, "receiver_collection", ll) if hasattr(l_ob, "light_linking") else None)
    def _aim_cl() -> tuple[Vector, Any]:
        em = (0.5 * ((rig.matrix_world @ rig.pose.bones["eye.L"].head) + (rig.matrix_world @ rig.pose.bones["eye.R"].head))) if (rig and "eye.L" in rig.pose.bones and "eye.R" in rig.pose.bones) else ((rig.matrix_world @ Vector((0.0, -0.142, 1.642))) if rig else Vector((0.0, -0.142, 1.642)))
        ff = (rig.matrix_world.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized() if rig else Vector((0.0, -1.0, 0.0))
        fwd = Vector((eye_target_obj.matrix_world.translation.x - em.x, eye_target_obj.matrix_world.translation.y - em.y, 0.0)) if eye_target_obj is not None else ff.copy()
        fwd = fwd.normalized() if (fwd.length > 1e-4 and fwd.normalized().dot(ff) > 0.08) else ff; lp = em + fwd * 0.54 + fwd.cross(Vector((0.0, 0.0, 1.0))).normalized() * 0.22 + Vector((0.0, 0.0, 0.22)); return lp, (em - lp).to_track_quat("-Z", "Y")
    if scene is not None and eye_target_obj is not None and getattr(eye_target_obj, "animation_data", None) and eye_target_obj.animation_data.action:
        prev_f, f0, f1 = int(scene.frame_current), int(scene.frame_start), int(scene.frame_end); l_ob.rotation_mode, pq_c = "QUATERNION", None
        saved_h = [(o, o.hide_viewport) for o in bpy.data.objects if o.type in ("MESH", "CURVES", "VOLUME") and not o.hide_viewport]; [setattr(o, "hide_viewport", True) for o, _ in saved_h]
        try:
            for fr in sorted(set(range(f0, f1 + 1, 24)) | {f0, f1}):
                scene.frame_set(fr); lp, q = _aim_cl(); q = -q if (pq_c is not None and pq_c.dot(q) < 0.0) else q
                pq_c, l_ob.location, l_ob.rotation_quaternion = q.copy(), lp, q; l_ob.keyframe_insert("location", frame=fr); l_ob.keyframe_insert("rotation_quaternion", frame=fr)
        finally:
            [setattr(o, "hide_viewport", hv) for o, hv in saved_h]; scene.frame_set(prev_f)
    else: lp, q = _aim_cl(); l_ob.location, l_ob.rotation_euler = lp, q.to_euler("XYZ")
    return {"eye_mats": eye_cnt, "tear_fillets": tear_cnt, "catchlight": l_ob.name}
def _patch_hair_mat_inplace(mat: Any, role: str, arch: dict[str, Any]) -> None:
    """Upgrade CURVES mat IN-PLACE to HUANG + <=3% Diffuse + Dual CYCLES/EEVEE outputs + temple/sideburn Intercept feather."""
    mat.use_nodes = True; nt = mat.node_tree; n = nt.nodes.new
    hp = next((x for x in nt.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None) or n("ShaderNodeBsdfHairPrincipled")
    hi = next((x for x in nt.nodes if x.type == "HAIR_INFO"), None) or n("ShaderNodeHairInfo")
    [nt.nodes.remove(x) for x in list(nt.nodes) if x.name.startswith(("P12_HairDiff", "P12_HairMoon", "P12_HairRand", "P12_HairRootFeather", "V5_Hair_"))]
    fade_mix = next((x for x in nt.nodes if x.type == "MIX_SHADER" and any(inp.is_linked and inp.links[0].from_node.type == "BSDF_TRANSPARENT" for inp in x.inputs[1:])), None)
    hp.model, hp.parametrization = "HUANG", "MELANIN"; m0, m1 = arch["mel"]; r0, r1 = arch["rgh"]; red = float(arch["red"])
    if role == "baby": m0, m1 = max(0.18, m0 - 0.04), max(0.24, m1 - 0.04)
    elif role == "brow": m0, m1, r0, r1, red = max(0.74, m0 + 0.06), max(0.84, min(0.88, m1 + 0.06)), 0.36, 0.46, 0.18
    elif role == "lash": m0, m1, r0, r1, red = 0.90, 0.96, 0.30, 0.38, 0.06
    elif role == "stubble": m0, m1, r0, r1, red = max(0.76, m0 + 0.06), max(0.86, min(0.88, m1 + 0.06)), 0.40, 0.50, 0.18
    ar = 0.70 if role == "brow" else (0.62 if role == "stubble" else 0.85); [_clear_links(nt, sk) for k in ("Melanin", "Roughness", "Random") if (sk := hp.inputs.get(k)) is not None]
    mel_s = _mm(nt, "SUBTRACT", _mr(nt, hi.outputs["Random"], 0.0, 1.0, m0, m1, "LINEAR", "V5_Hair_MelMR"), _mm(nt, "MULTIPLY", hi.outputs["Intercept"], 0.05, name="V5_Hair_TipM"), clamp=True, name="V5_Hair_Mel")
    if float(arch.get("silver", 0.0)) > 0.01 and role in ("head", "baby", "stubble"): mel_s = _mix_nd(nt, "FLOAT", _mm(nt, "GREATER_THAN", hi.outputs["Random"], 1.0 - float(arch["silver"]), clamp=True, name="V5_Hair_SilM"), mel_s, 0.04, name="V5_Hair_SilMix")
    rgh_s = _mr(nt, _mm(nt, "FRACT", _mm(nt, "ADD", _mm(nt, "MULTIPLY", hi.outputs["Random"], 3.713, name="V5_Hair_RH1"), 0.37, name="V5_Hair_RH2"), name="V5_Hair_RH3"), 0.0, 1.0, r0, r1, "LINEAR", "V5_Hair_RghMR")
    _links(nt, ((mel_s, hp.inputs["Melanin"]), (rgh_s, hp.inputs["Roughness"]))); (nt.links.new(hi.outputs["Random"], ri) if (ri := hp.inputs.get("Random")) is not None else None)
    r_p, r_s, t_l = (0.72, 0.82, 0.36) if m1 >= 0.65 else (0.78, 0.86, 0.48)
    [_unlink_set(nt, hp, k, v) for k, v in (("Melanin Redness", red), ("Tint", (1.00, 0.94, 0.88, 1.0)), ("Aspect Ratio", ar), ("IOR", 1.55), ("Offset", 0.0436), ("Random Color", 0.34), ("Random Roughness", 0.42), ("Reflection", r_p), ("Secondary Reflection", r_s), ("Transmission", t_l)) if (sk := hp.inputs.get(k)) is not None and sk.enabled]
    if (rr_sk := hp.inputs.get("Radial Roughness")) is not None: rr_sk.default_value = 0.44
    df, dmix = n("ShaderNodeBsdfDiffuse"), n("ShaderNodeMixShader"); df.name, dmix.name, dmix.inputs[0].default_value, df.inputs["Color"].default_value = "V5_Hair_Diff", "V5_Hair_DiffMix", 0.025, ((0.008, 0.005, 0.003, 1.0) if role == "lash" else arch["eevee"])
    _links(nt, ((hp.outputs[0], dmix.inputs[1]), (df.outputs["BSDF"], dmix.inputs[2]))); surf_s = dmix.outputs["Shader"]
    fade_cfg = {"baby": (0.18, 0.05, 0.72, 0.02), "brow": (0.10, 0.45, 0.64, 0.18), "lash": (0.0, 1.0, 0.68, 0.22), "stubble": (0.14, 0.45, 0.72, 0.24)}
    def _fade_op(r_e: float, r_m: float, t_s: float, t_m: float) -> Any:
        op = _mm(nt, "SUBTRACT", 1.0, _mr(nt, hi.outputs["Intercept"], t_s, 1.0, 0.0, 1.0 - t_m, "SMOOTHSTEP", "V5_Hair_TipF"), clamp=True, name="V5_Hair_TipO")
        return _mm(nt, "MULTIPLY", _mr(nt, hi.outputs["Intercept"], 0.0, r_e, r_m, 1.0, "SMOOTHSTEP", "V5_Hair_RootF"), op, clamp=True, name="V5_Hair_Op") if r_e > 0.0 else op
    if fade_mix is not None:
        tr_s = 1 if (fade_mix.inputs[1].is_linked and fade_mix.inputs[1].links[0].from_node.type == "BSDF_TRANSPARENT") else 2; hs = 2 if tr_s == 1 else 1; _clear_links(nt, fade_mix.inputs[hs]); nt.links.new(surf_s, fade_mix.inputs[hs])
        if role == "baby": op = _fade_op(*fade_cfg["baby"]); _clear_links(nt, fade_mix.inputs[0]); nt.links.new(op if tr_s == 1 else _mm(nt, "SUBTRACT", 1.0, op, clamp=True, name="V5_Hair_OpInv"), fade_mix.inputs[0])
        surf_s = fade_mix.outputs["Shader"]
    elif role in fade_cfg or role == "head":
        tr, fm = n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader"); tr.name, fm.name = "V5_Hair_FadeTr", "V5_Hair_FadeMix"
        op_f = _fade_op(*fade_cfg[role]) if role in fade_cfg else ((ae := n("ShaderNodeAttribute")), setattr(ae, "name", "V5_Hair_EdgeAttr"), setattr(ae, "attribute_name", "v5_edge_fade"), _mix_nd(nt, "FLOAT", ae.outputs["Fac"], 1.0, _fade_op(0.18, 0.06, 0.72, 0.04), name="V5_Hair_EdgeOp"))[3]
        _links(nt, ((op_f, fm.inputs[0]), (tr.outputs["BSDF"], fm.inputs[1]), (surf_s, fm.inputs[2]))); surf_s = fm.outputs["Shader"]
    out_cyc = next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and x.target != "EEVEE"), None) or n("ShaderNodeOutputMaterial"); out_cyc.target = "CYCLES"; _clear_links(nt, out_cyc.inputs["Surface"]); nt.links.new(surf_s, out_cyc.inputs["Surface"])
    out_ee, pb_ee = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"); out_ee.name, out_ee.target, pb_ee.name = "V5_Hair_EEVEE_Out", "EEVEE", "V5_Hair_EEVEE_BSDF"; pb_ee.inputs["Base Color"].default_value, pb_ee.inputs["Roughness"].default_value, pb_ee.inputs["Specular IOR Level"].default_value = arch["eevee"], 0.42, 0.25; nt.links.new(pb_ee.outputs["BSDF"], out_ee.inputs["Surface"])
def _apply_v5_hair(scene: Any, hero: dict[str, Any], arch: dict[str, Any]) -> dict[str, int]:
    """HUANG hair upgrade, radius normalization (>=1.2e-5 clamp), temple/ScalpCap feather & 70-95um 3-day stubble."""
    if scene is not None:
        if (cc := getattr(scene, "cycles_curves", None)) is not None: cc.shape, cc.subdivisions = "THICK", 2
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces, scene.cycles.transmission_bounces, scene.cycles.glossy_bounces = max(32, int(scene.cycles.transparent_max_bounces)), max(8, int(scene.cycles.transmission_bounces)), max(5, int(scene.cycles.glossy_bounces))
    st, seen = {"hair_mats": 0, "curves_clamped": 0, "scalp_upgraded": 0}, set()
    for key, role, (r_min, r_max) in (("hair", "head", (1.2e-5, 1.35e-4)), ("babyhair", "baby", (1.2e-5, 7.5e-5)), ("brows", "brow", (1.4e-5, 1.10e-4)), ("lashes", "lash", (1.2e-5, 6.8e-5)), ("stubble", "stubble", (1.8e-5, 9.5e-5))):
        if (ob := hero.get(key)) is None or ob.type != "CURVES": continue
        (setattr(ob.cycles, "use_motion_blur", False) if hasattr(ob, "cycles") else None)
        if key == "babyhair": ob.hide_viewport = ob.hide_render = False
        elif key == "stubble": ob.hide_viewport = ob.hide_render = not bool(arch["stub_on"])
        if (ra := ob.data.attributes.get("radius")) is not None and len(ra.data):
            rad = np.empty(len(ra.data), np.float32); ra.data.foreach_get("value", rad)
            if not ob.get("_v5_rad_norm"):
                if key == "stubble": rad *= np.float32(1.90)
                elif (cur_hi := float(np.percentile(rad, 98))) > r_max * 1.05: rad *= np.float32(r_max / cur_hi)
                if key == "hair" and (pa := ob.data.attributes.get("position")) is not None:
                    pos = np.empty(len(pa.data) * 3, np.float32); pa.data.foreach_get("vector", pos); pos = pos.reshape(-1, 3); n_c = max(1, len(ob.data.curves)); k_p = len(rad) // n_c; w_sb = _ss_np(0.048, 0.066, np.abs(pos[:, 0])) * (1.0 - _ss_np(-0.015, 0.018, pos[:, 1])) * (1.0 - _ss_np(1.640, 1.705, pos[:, 2]))
                    t_tip = np.tile(np.linspace(0.0, 1.0, k_p, dtype=np.float32), n_c) if k_p * n_c == len(rad) else np.zeros_like(rad); rad *= ((1.0 - 0.35 * (1.0 - _ss_np(-0.095, -0.048, pos[:, 1])) * (1.0 - _ss_np(1.702, 1.724, pos[:, 2]))) * (1.0 - w_sb * (0.28 + 0.44 * _ss_np(0.45, 1.0, t_tip)))).astype(np.float32)
                    if k_p * n_c == len(pos): r0 = pos.reshape(n_c, k_p, 3)[:, 0, :]; (ob.data.attributes.get("v5_edge_fade") or ob.data.attributes.new("v5_edge_fade", "FLOAT", "CURVE")).data.foreach_set("value", np.clip(np.maximum(_ss_np(0.048, 0.065, np.abs(r0[:, 0])) * (1.0 - _ss_np(-0.012, 0.018, r0[:, 1])) * (1.0 - _ss_np(1.642, 1.706, r0[:, 2])), (1.0 - _ss_np(-0.095, -0.055, r0[:, 1])) * (1.0 - _ss_np(1.696, 1.724, r0[:, 2]))), 0.0, 1.0).astype(np.float32))
                if key == "stubble" and abs(float(arch["stub_len"]) - 1.0) > 1e-3 and "loc_tbn" in ob.data.attributes:
                    n_c, k = len(ob.data.curves), len(ob.data.points) // max(1, len(ob.data.curves)); lt = np.empty(n_c * k * 3, np.float32); ob.data.attributes["loc_tbn"].data.foreach_get("vector", lt); lt = lt.reshape(n_c, k, 3); lt[:, 1:, :] *= np.float32(arch["stub_len"]); ob.data.attributes["loc_tbn"].data.foreach_set("vector", lt.reshape(-1))
                ob["_v5_rad_norm"] = True
            ra.data.foreach_set("value", np.clip(rad, np.float32(r_min), np.float32(r_max))); ob.data.update_tag(); st["curves_clamped"] += 1
        [(_patch_hair_mat_inplace(m, role, arch), seen.add(m.name), st.__setitem__("hair_mats", st["hair_mats"] + 1)) for m in (ob.data.materials or ()) if m is not None and m.name not in seen]
    for o in (x for x in hero["objects"] if x.type == "CURVES"):
        (setattr(o.cycles, "use_motion_blur", False) if hasattr(o, "cycles") else None)
        if (ra := o.data.attributes.get("radius")) is not None and len(ra.data): rad = np.empty(len(ra.data), np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", np.maximum(rad, np.float32(1.2e-5))); o.data.update_tag()
    if (cap := hero.get("scalp_cap")) is not None and cap.type == "MESH":
        if not cap.data.uv_layers: uvl = cap.data.uv_layers.new(name="UVMap").data; [setattr(uvl[li], "uv", (math.atan2((d := (cap.data.vertices[cap.data.loops[li].vertex_index].co - _HEAD_C).normalized()).y, d.x) / math.tau + 0.5, math.asin(max(-1.0, min(1.0, d.z))) / math.pi + 0.5)) for p in cap.data.polygons for li in p.loop_indices]
        if not cap.get("_v5_cap_feather") and (sa_a := cap.data.attributes.get("scalp_alpha")) is not None and len(sa_a.data) == len(cap.data.vertices):
            bm_c = bmesh.new(); bm_c.from_mesh(cap.data); bco = np.array([v.co for v in bm_c.verts if v.is_boundary], np.float32); bm_c.free()
            if len(bco):
                cco = np.empty(len(cap.data.vertices) * 3, np.float32); cap.data.vertices.foreach_get("co", cco); cco = cco.reshape(-1, 3); sa = np.empty(len(sa_a.data), np.float32); sa_a.data.foreach_get("value", sa); db = np.sqrt(np.min(np.sum((cco[:, None, :] - bco[None, :, :]) ** 2, axis=2), axis=1)).astype(np.float32)
                w_tmp = _ss_np(0.044, 0.062, np.abs(cco[:, 0])) * (1.0 - _ss_np(-0.005, 0.022, cco[:, 1])) * (1.0 - _ss_np(1.650, 1.710, cco[:, 2])); sa_a.data.foreach_set("value", np.clip(sa * _ss_np(0.002, 0.022, db) * (1.0 - w_tmp * (1.0 - _ss_np(0.006, 0.036, db)) * 0.85) * (1.0 - (1.0 - _ss_np(-0.110, -0.070, cco[:, 1])) * (1.0 - _ss_np(0.004, 0.028, db))), 0.0, 1.0).astype(np.float32)); cap.data.update(); cap["_v5_cap_feather"] = True
        for m in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + list(cap.data.materials or ())) if m and m.node_tree}:
            if (sb := _find_bsdf(m)) is None: continue
            nt = m.node_tree; [nt.nodes.remove(x) for x in list(nt.nodes) if x.name.startswith("V5_Scalp_")]; [_unlink_set(nt, sb, k, v) for k, v in (("Base Color", (0.048, 0.030, 0.019, 1.0)), ("Roughness", 0.92), ("Specular IOR Level", 0.04), ("Coat Weight", 0.0))]
            if (attr := next((x for x in nt.nodes if x.type == "ATTRIBUTE"), None)) is not None:
                tc, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"); tc.name, ns.name, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = "V5_Scalp_TC", "V5_Scalp_Noise", 160.0, 5.0; _clear_links(nt, sb.inputs["Alpha"]); _links(nt, ((tc.outputs["UV"], ns.inputs["Vector"]), (_mm(nt, "MULTIPLY", _mm(nt, "POWER", attr.outputs["Fac"], 1.35, clamp=True, name="V5_Scalp_Pow"), _mr(nt, ns.outputs["Fac"], 0.22, 0.78, 0.40, 1.0, "SMOOTHSTEP", "V5_Scalp_MR"), clamp=True, name="V5_Scalp_Alpha"), sb.inputs["Alpha"])))
            st["scalp_upgraded"] += 1
    return st
def _upgrade_uv_cloth_mat(mat: Any, rgb: tuple[float, float, float], rgh_rng: tuple[float, float], sheen_w: float, wet_cloth: float) -> None:
    """In-place V5 UV woven shader upgrade (NEVER nt.nodes.clear()! Preserves 2K Fabric030/denim_fabric UV maps)."""
    if mat is None or not mat.use_nodes or not mat.node_tree or (bsdf := _find_bsdf(mat)) is None: return
    nt = mat.node_tree; [nt.nodes.remove(x) for x in list(nt.nodes) if x.name.startswith(("P12_ShirtShadowFloor", "P12_ShirtFront_Inv", "P12_JeansFloor", "V5_Cloth_"))]; _unlink_set(nt, bsdf, "Emission Strength", 0.0); tc = next((x for x in nt.nodes if x.type == "TEX_COORD"), None)
    for nd in nt.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.inputs[0].is_linked and nd.inputs[0].links[0].from_node.type == "MAP_RANGE" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked: nd.inputs[6].default_value, nd.inputs[7].default_value = (rgb[0] * 0.46, rgb[1] * 0.46, rgb[2] * 0.46, 1.0), (rgb[0] * 1.62, rgb[1] * 1.62, rgb[2] * 1.62, 1.0)
        elif tc is not None and nd.type == "MAPPING" and nd.inputs["Vector"].is_linked and nd.inputs["Vector"].links[0].from_socket.name == "Object" and any(lk.to_node.type == "TEX_IMAGE" for lk in nd.outputs["Vector"].links): _clear_links(nt, nd.inputs["Vector"]); nt.links.new(tc.outputs["UV"], nd.inputs["Vector"]); nd.inputs["Scale"].default_value = (2.5, 2.5, 1.0)
        elif nd.type == "MAP_RANGE" and nd.inputs["Value"].is_linked and nd.inputs["Value"].links[0].from_socket.name == "Pointiness": nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.51, 0.58
        elif nd.type == "HUE_SAT" and nd.inputs["Color"].is_linked: nd.inputs["Saturation"].default_value, nd.inputs["Value"].default_value = 0.86, 1.22
        elif nd.type == "NORMAL_MAP" and not nd.inputs["Strength"].is_linked: nd.inputs["Strength"].default_value = 0.90
        elif nd.type == "BUMP" and not nd.inputs["Strength"].is_linked and float(nd.inputs["Distance"].default_value) < 0.001: nd.inputs["Strength"].default_value, nd.inputs["Distance"].default_value = 0.36, 0.00035
        elif nd.type == "BUMP" and not nd.inputs["Strength"].is_linked and float(nd.inputs["Distance"].default_value) >= 0.0025: nd.inputs["Strength"].default_value, nd.inputs["Distance"].default_value = 0.20, 0.0020
        elif nd.type == "MAP_RANGE" and nd.inputs["Value"].is_linked and nd.inputs["Value"].links[0].from_node.type == "TEX_IMAGE" and (im := nd.inputs["Value"].links[0].from_node.image) is not None and "rough" in im.name.lower(): nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = rgh_rng
    [_unlink_set(nt, bsdf, k, v) for k, v in (("Diffuse Roughness", 0.78), ("Specular IOR Level", 0.10), ("IOR", 1.48), ("Sheen Weight", sheen_w), ("Sheen Roughness", 0.55))]
    mx_c = max(rgb) or 1e-4; lt = tuple((c / mx_c) * 0.45 + 0.85 * 0.55 for c in rgb); luma = max(1e-4, 0.2126 * lt[0] + 0.7152 * lt[1] + 0.0722 * lt[2]); stint = tuple(min(1.0, c * (0.44 / luma)) for c in lt) + (1.0,)
    ao_s = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao_s.name, ao_s.samples, ao_s.only_local, ao_s.inputs["Distance"].default_value = "V5_Cloth_SheenAO", 8, True, 0.05; _clear_links(nt, bsdf.inputs["Sheen Tint"]); nt.links.new(_mix_nd(nt, "RGBA", 1.0, stint, ao_s.outputs["AO"], "MULTIPLY", "V5_Cloth_SheenTint"), bsdf.inputs["Sheen Tint"])
    if float(wet_cloth) > 0.01:
        tc_w = tc or nt.nodes.new("ShaderNodeTexCoord"); mp_w, ns_w = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise"); mp_w.name, ns_w.name, mp_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value = "V5_Cloth_WetMap", "V5_Cloth_WetNoise", (6.0, 6.0, 1.8), 6.0; _links(nt, ((tc_w.outputs["Object"], mp_w.inputs["Vector"]), (mp_w.outputs["Vector"], ns_w.inputs["Vector"])))
        w_m = _mm(nt, "MULTIPLY", _mr(nt, ns_w.outputs["Fac"], 0.42, 0.62, 0.0, 1.0, "SMOOTHSTEP", "V5_Cloth_WetW"), min(1.0, float(wet_cloth)), clamp=True, name="V5_Cloth_WetAmt"); bc, rs = bsdf.inputs["Base Color"], bsdf.inputs["Roughness"]; src_c = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); src_r = rs.links[0].from_socket if rs.is_linked else float(rs.default_value)
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.name, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = "V5_Cloth_WetHSV", 1.22, 0.38; _clear_links(nt, bc); _clear_links(nt, rs); (nt.links.new(src_c, hsv.inputs["Color"]) if hasattr(src_c, "node") else setattr(hsv.inputs["Color"], "default_value", src_c)); _unlink_set(nt, bsdf, "Coat Roughness", 0.11); _unlink_set(nt, bsdf, "Coat IOR", 1.333)
        _links(nt, ((_mix_nd(nt, "RGBA", w_m, src_c, hsv.outputs["Color"], "MIX", "V5_Cloth_WetCol"), bc), (_mix_nd(nt, "FLOAT", w_m, src_r, 0.28, name="V5_Cloth_WetR"), rs), (_mix_nd(nt, "FLOAT", w_m, sheen_w, 0.02, name="V5_Cloth_WetShn"), bsdf.inputs["Sheen Weight"]), (_mix_nd(nt, "FLOAT", w_m, 0.78, 0.35, name="V5_Cloth_WetDR"), bsdf.inputs["Diffuse Roughness"]), (_mm(nt, "MULTIPLY", w_m, 0.65, clamp=True, name="V5_Cloth_WetCoat"), bsdf.inputs["Coat Weight"])))
def _apply_v5_wardrobe(hero: dict[str, Any], style: str, wet_cloth: float) -> dict[str, Any]:
    """Flatten embedded chest pockets (when show_p=False), tailored drape ease + subtle folds, cuff taper & CorrectiveSmooth."""
    s_rgb, t_rgb, s_rgh, s_shn, show_p = _WARDROBE_STYLES.get(style, _WARDROBE_STYLES["sleep_henley"])
    for o in hero["objects"]:
        low = o.name.lower(); [setattr(m, "use_deform_preserve_volume", True) for m in getattr(o, "modifiers", ()) if m.type == "ARMATURE"]
        if o.type == "MESH" and (any(t in low for t in _LEGACY_PROXY_HIDE) or ("pocket" in low and not show_p)): o.hide_viewport = o.hide_render = True
        elif o.type == "MESH" and "pocket" in low: o.hide_viewport = o.hide_render = False
    tee, pkt, shirt, jeans, moved = hero.get("undershirt"), hero.get("pockets"), hero.get("shirt"), hero.get("jeans"), 0
    if tee is not None: tee.hide_viewport = tee.hide_render = False
    if pkt is not None: pkt.hide_viewport = pkt.hide_render = not show_p
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_v5_loose_drape"):
        me, rig = shirt.data, hero.get("rig"); n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3); main_m = np.zeros(n, dtype=bool); [main_m.__setitem__(list(p.vertices), True) for p in me.polygons if p.material_index == 0]
        if not show_p:
            ax0, y0, z0 = np.abs(co[:, 0]), co[:, 1], co[:, 2]; dz0 = z0 - 1.28; ring = main_m & (y0 < -0.095) & (ax0 <= 0.155) & (z0 >= 1.185) & (z0 <= 1.380) & (~((ax0 >= 0.025) & (ax0 <= 0.145) & (z0 >= 1.235) & (z0 <= 1.352)))
            if int(ring.sum()) > 16:
                cf = np.linalg.lstsq(np.column_stack([np.ones(int(ring.sum())), ax0[ring], dz0[ring], ax0[ring] ** 2, ax0[ring] * dz0[ring], dz0[ring] ** 2, ax0[ring] ** 3]), y0[ring], rcond=None)[0]
                y_fit = cf[0] + cf[1] * ax0 + cf[2] * dz0 + cf[3] * (ax0 ** 2) + cf[4] * ax0 * dz0 + cf[5] * (dz0 ** 2) + cf[6] * (ax0 ** 3)
                w_pk = main_m.astype(np.float32) * (1.0 - _ss_np(-0.112, -0.095, y0)) * _ss_np(0.024, 0.044, ax0) * (1.0 - _ss_np(0.124, 0.146, ax0)) * _ss_np(1.232, 1.254, z0) * (1.0 - _ss_np(1.330, 1.352, z0))
                co[:, 1] = y0 * (1.0 - w_pk) + y_fit * w_pk; me.vertices.foreach_set("co", co.reshape(-1)); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); pv = [bm.verts[int(i)] for i in np.flatnonzero(w_pk > 0.02)]
                if pv: [bmesh.ops.smooth_vert(bm, verts=pv, factor=0.38, use_axis_x=True, use_axis_y=True, use_axis_z=True) for _ in range(6)]
                bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); me.vertices.foreach_get("co", co.reshape(-1))
        vn = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", vn); vn = vn.reshape(n, 3); ax, z = np.abs(co[:, 0]), co[:, 2]
        keep = main_m.astype(np.float32) * (1.0 - np.maximum(_ss_np(1.385, 1.425, z) * (1.0 - _ss_np(0.115, 0.155, ax)), _ss_np(1.405, 1.445, z) * _ss_np(0.40, 0.72, vn[:, 2])))
        w_slv, w_chs = _ss_np(0.175, 0.235, ax) * (1.0 - _ss_np(0.425, 0.460, ax)) * keep, (1.0 - _ss_np(0.175, 0.220, ax)) * _ss_np(0.92, 1.00, z) * (1.0 - _ss_np(1.36, 1.41, z)) * keep
        fld = (0.0008 * np.sin(ax * 68.0 + z * 26.0) + 0.0006 * np.cos(ax * 115.0 - co[:, 1] * 38.0)) * w_slv * (1.0 - _ss_np(0.40, 0.435, ax)) + (0.0008 * np.sin(co[:, 0] * 34.0 + z * 14.0) + 0.0005 * np.cos(co[:, 0] * 56.0 - z * 22.0)) * w_chs * (1.0 - _ss_np(1.30, 1.37, z))
        co += vn * ((0.0038 * w_slv + 0.0032 * w_chs + fld)[:, None]); co[:, 2] -= 0.0028 * w_slv * np.maximum(0.0, -vn[:, 2])
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b_lo, b_wr = (rig.data.bones.get(f"lowerarm02.{s}"), rig.data.bones.get(f"wrist.{s}")) if (rig and rig.type == "ARMATURE") else (None, None)
            p0, p1 = np.array(b_lo.head_local if b_lo else (0.4219 * sgn, -0.1143, 1.1536), np.float32), np.array(b_wr.head_local if b_wr else (0.4859 * sgn, -0.2049, 1.0884), np.float32)
            ax_v = (p1 - p0) / max(1e-6, float(np.linalg.norm(p1 - p0))); d_all = co - p0; t_all = d_all @ ax_v; mc_m = ((co[:, 0] * sgn) > 0.415) & (t_all > 0.075)
            if np.any(mc_m):
                prj = t_all[mc_m, None] * ax_v; rv = d_all[mc_m] - prj; rr = np.linalg.norm(rv, axis=1); wc = _ss_np(0.080, 0.136, t_all[mc_m])
                co[mc_m] = p0 + prj + rv * (np.maximum(np.minimum(rr, np.float32(0.0235)), rr * (1.0 - (0.12 * wc + 0.16 * wc * _ss_np(0.026, 0.042, rr)))) / np.maximum(rr, np.float32(1e-6)))[:, None]
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); shirt["_v5_loose_drape"] = True; moved = int(np.sum((w_slv + w_chs) > 0.05))
    for ob, th in ((shirt, 0.0018), (jeans, 0.0024)):
        if ob is None or ob.type != "MESH" or (arm := next((m for m in ob.modifiers if m.type == "ARMATURE"), None)) is None: continue
        arm.use_deform_preserve_volume = True; cs = ob.modifiers.get("V5_CorrectiveSmooth") or ob.modifiers.new("V5_CorrectiveSmooth", "CORRECTIVE_SMOOTH"); cs.smooth_type, cs.rest_source, cs.factor, cs.iterations = "LENGTH_WEIGHTED", "ORCO", 0.38, 4
        sol = next((m for m in ob.modifiers if m.type == "SOLIDIFY"), None) or ob.modifiers.new("V5_ClothSolidify", "SOLIDIFY"); sol.offset, sol.thickness, sol.use_even_offset, sol.thickness_clamp, sol.use_rim, sol.use_rim_only, sol.bevel_convex, sol.vertex_group = 0.85, th, False, 1.0, True, False, 0.45, ""
        [ob.modifiers.move(next(i for i, m in enumerate(ob.modifiers) if m == mod), ti) for ti, mod in enumerate(m for m in (arm, cs, sol, next((m for m in ob.modifiers if m.type == "SUBSURF"), None)) if m is not None)]
    [(_upgrade_uv_cloth_mat(ob.data.materials[0], rgb, rgh, shn, wet_cloth) if (ob is not None and ob.data and len(ob.data.materials)) else None) for ob, rgb, rgh, shn in ((shirt, s_rgb, s_rgh, s_shn), (jeans, t_rgb, (0.80, 0.88), 0.48))]
    return {"style": style, "loose_verts": moved, "undershirt_visible": (tee is not None and not tee.hide_render)}
def apply_v5_character_master(char_objs: Any, archetype: str = "rugged_espresso_3day", wardrobe_style: str = "sleep_henley", wet_tzone: float = 0.22, wet_cloth: float = 0.0, eye_target_obj: Any = None) -> dict[str, Any]:
    """Master V5 Hollywood photoreal character upgrade: Skin SSS, True Eyes, HUANG Hair/Stubble & Loose UV Wardrobe."""
    scene, hero = bpy.context.scene, _resolve_hero(char_objs); arch = _ARCHETYPES.get(archetype, _ARCHETYPES["rugged_espresso_3day"])
    return {"archetype": archetype, "skin": _apply_v5_skin(hero.get("body"), arch, wet_tzone), "eyes": _apply_v5_eyes(scene, hero, eye_target_obj), "hair": _apply_v5_hair(scene, hero, arch), "wardrobe": _apply_v5_wardrobe(hero, wardrobe_style, wet_cloth)}
