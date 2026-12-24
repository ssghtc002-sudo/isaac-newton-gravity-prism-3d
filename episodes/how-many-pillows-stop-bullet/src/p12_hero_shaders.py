"""p12_hero_shaders.py — S3-12 V21 Hero Shaders: Jet-Black Pupils, Warm AgX Skin, Hybrid Collar, Denim Twill & Hair Polish (<= 350 lines)."""
from __future__ import annotations

from collections import deque
import math
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
import studio_rig_ik as rig_ik  # noqa: E402

_BEDROOM_SHIRT, _INDIGO_STITCH, _SCLERA_IVORY = (0.045, 0.078, 0.115), (0.030, 0.036, 0.048), (0.95, 0.92, 0.89, 1.0)
_HAIR_HEAD_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso")
_HAIR_FACE_MATS = ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_X_PART, _HEAD_C = -0.036, np.array((0.0, -0.055, 1.655), dtype=np.float32)
_HAIR_SPECS = {
    "head": ((("IOR", 1.52), ("Coat", 0.0), ("Reflection", 0.26), ("Secondary Reflection", 0.34), ("Transmission", 0.26), ("Radial Roughness", 0.40), ("Melanin Redness", 0.40)), (0.38, 0.46), (0.62, 0.72), (0.94, 0.84, 0.74, 1.0), (0.036, 0.019, 0.010, 1.0), 0.12),
    "baby": ((("IOR", 1.52), ("Coat", 0.0), ("Reflection", 0.26), ("Secondary Reflection", 0.34), ("Transmission", 0.26), ("Radial Roughness", 0.40), ("Melanin Redness", 0.40)), (0.38, 0.46), (0.42, 0.52), (0.94, 0.84, 0.74, 1.0), (0.036, 0.019, 0.010, 1.0), 0.04),
    "brow": ((("IOR", 1.48), ("Coat", 0.0), ("Reflection", 0.16), ("Secondary Reflection", 0.20), ("Transmission", 0.08), ("Radial Roughness", 0.42), ("Melanin Redness", 0.40)), (0.36, 0.44), (0.58, 0.68), (0.94, 0.82, 0.68, 1.0), (0.024, 0.014, 0.008, 1.0), 0.22),
    "lash": ((("IOR", 1.48), ("Coat", 0.0), ("Reflection", 0.06), ("Secondary Reflection", 0.05), ("Transmission", 0.0), ("Radial Roughness", 0.42), ("Melanin Redness", 0.32)), (0.36, 0.44), (0.95, 0.99), (0.86, 0.74, 0.62, 1.0), (0.004, 0.002, 0.001, 1.0), 0.50),
    "stubble": ((("IOR", 1.48), ("Coat", 0.0), ("Reflection", 0.35), ("Secondary Reflection", 0.72), ("Transmission", 0.35), ("Radial Roughness", 0.42), ("Melanin Redness", 0.32)), (0.36, 0.44), (0.74, 0.82), (0.86, 0.74, 0.62, 1.0), (0.036, 0.019, 0.010, 1.0), 0.10),
}
def _ss_f(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0))); return t * t * (3.0 - 2.0 * t)
def _ss_np(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0); return (t * t * (3.0 - 2.0 * t)).astype(np.float32)
def _set_in(nd: Any, nm: str, val: Any) -> None:
    s = nd.inputs.get(nm) or next((inp for inp in nd.inputs if inp.name == nm), None)
    if s is not None and not s.is_linked: s.default_value = val
def _unlink_set(nt: Any, nd: Any, nm: str, val: Any) -> bool:
    if (s := nd.inputs.get(nm)) is None: return False
    for lk in list(s.links): nt.links.remove(lk)
    s.default_value = val; return True
def _patch_mr(sock: Any, tmin: float, tmax: float, seen: set[int] | None = None) -> int:
    seen = set() if seen is None else seen
    if sock is None or not sock.is_linked or (ptr := int((nd := sock.links[0].from_node).as_pointer())) in seen: return 0
    seen.add(ptr)
    if nd.type == "MAP_RANGE": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(tmin), float(tmax); return 1
    return sum(_patch_mr(i, tmin, tmax, seen) for i in nd.inputs if i.is_linked and i.name != "Factor") if nd.type in ("MIX", "MATH") else 0
def _wire_cam_floor(nt: Any, bsdf: Any, prefix: str, rgba: tuple[float, float, float, float], scale: float) -> None:
    for old in [n for n in nt.nodes if n.name.startswith(prefix)]: nt.nodes.remove(old)
    _unlink_set(nt, bsdf, "Emission Color", rgba)
    if (em_s := bsdf.inputs.get("Emission Strength")) is None: return
    for lk in list(em_s.links): nt.links.remove(lk)
    lp, m_sc = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
    lp.name, m_sc.name, m_sc.operation, m_sc.inputs[1].default_value = f"{prefix}_LP", f"{prefix}_Scale", "MULTIPLY", float(scale)
    nt.links.new(lp.outputs["Is Camera Ray"], m_sc.inputs[0]); nt.links.new(m_sc.outputs["Value"], em_s)
def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None, base_rgba: tuple[float, float, float, float] = _SCLERA_IVORY) -> None:
    for nm in ("P12_ScleraAO", "P12_ScleraAO_MR", "P12_ScleraAO_Mul"):
        if (old := nt.nodes.get(nm)) is not None: nt.nodes.remove(old)
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
    ao.name, mr.name, mul.name, ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value = "P12_ScleraAO", "P12_ScleraAO_MR", "P12_ScleraAO_Mul", 8, False, False, 0.036
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.36, 1.0
    mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = "RGBA", "MULTIPLY", True, True, 1.0
    for lk in list(dst_sock.links): nt.links.remove(lk)
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = base_rgba
    for a, b in ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)): nt.links.new(a, b)


def patch_eye_sclera(eyes: Any) -> int:
    """Pure Jet-Black Pupil Law: splice P12_JetBlackPupil_BSDF onto Hero_Cornea_LMix.inputs[2], inner Spec 0.02, cornea 0.06/0.005, warm ivory sclera."""
    if eyes is None or getattr(eyes, "data", None) is None: return 0
    if hasattr(eyes, "visible_shadow"): eyes.visible_shadow = False
    patched = 0
    for mat in {m for m in eyes.data.materials if m and m.use_nodes and m.node_tree}:
        for nd in mat.node_tree.nodes:
            if nd.type != "GROUP": continue
            if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked: ew.default_value = _SCLERA_IVORY; patched += 1
            for nm, val in (("PupilSize", 0.33), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.135, 0.068, 0.016, 1.0)), ("IrisMinorColor", (0.042, 0.019, 0.005, 1.0)), ("IrisSection4Color", (0.004, 0.003, 0.003, 1.0))): _set_in(nd, nm, val)
            ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree
                for old in [n for n in gnt.nodes if n.name.startswith(("P12_JetBlackPupil_", "V21_JetBlackPupil_"))]: gnt.nodes.remove(old)
                for gn in gnt.nodes:
                    if gn.type == "BSDF_PRINCIPLED": _unlink_set(gnt, gn, "Specular IOR Level", 0.02); _set_in(gn, "Coat Weight", 0.0); _unlink_set(gnt, gn, "Emission Strength", 0.002)
                p_mask = gnt.nodes["Math"].outputs["Value"] if "Math" in gnt.nodes else None
                if p_mask is None and (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked: p_mask = fs.links[0].from_socket
                ib, lmix = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_mask is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader")
                    blk.name, pmix.name, blk.inputs["Color"].default_value = "P12_JetBlackPupil_BSDF", "P12_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0)
                    for lk in list(lmix.inputs[2].links): gnt.links.remove(lk)
                    for a, b in ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2])): gnt.links.new(a, b)
                if (lw := gnt.nodes.get("Hero_Cornea_LW")) is not None: _set_in(lw, "Blend", 0.06)
                if (gl := gnt.nodes.get("Hero_Cornea_Gl")) is not None: _set_in(gl, "Color", (1.0, 1.0, 1.0, 1.0)); _set_in(gl, "Roughness", 0.005)
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: _patch_mr(lm.inputs[0], 0.0, 0.78)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _wire_sclera_ao(gnt, c2, sc.outputs[2], _SCLERA_IVORY); ao_wired = True
            if (not ao_wired) and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P12_ScleraAO_Mul"): _wire_sclera_ao(mat.node_tree, ew, None, _SCLERA_IVORY)
    return patched


def warm_grade_mpfb_skin(body: Any) -> dict[str, int]:
    """AgX warm skin (Gamma 1.16 -> HueSat 0.495/1.16/0.84, Rough 0.44, SSS 0.28, Random Walk Skin), neck floor & matte lips."""
    st = {"skin": 0, "lips": 0}
    for mat in (body.data.materials if body and body.data else ()):
        if not (mat and mat.use_nodes and mat.node_tree): continue
        low, nt = mat.name.lower(), mat.node_tree
        if "lip" in low:
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED":
                    _unlink_set(nt, nd, "Coat Weight", 0.0); _set_in(nd, "Specular IOR Level", 0.18)
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.50, 0.62): _set_in(nd, "Roughness", 0.56)
                    st["lips"] += 1
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            gam, hsv = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None), nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
            if gam is not None: _set_in(gam, "Gamma", 1.16)
            if hsv is not None: _set_in(hsv, "Hue", 0.495); _set_in(hsv, "Saturation", 1.16); _set_in(hsv, "Value", 0.84)
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket; nt.links.remove(nd.inputs["Base Color"].links[0])
                        g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation"); g2.inputs["Gamma"].default_value = 1.16
                        h2.inputs["Hue"].default_value, h2.inputs["Saturation"].default_value, h2.inputs["Value"].default_value = 0.495, 1.16, 0.84
                        nt.links.new(src_s, g2.inputs["Color"]); nt.links.new(g2.outputs["Color"], h2.inputs["Color"]); nt.links.new(h2.outputs["Color"], nd.inputs["Base Color"])
                    for k, v in (("IOR", 1.38), ("Specular IOR Level", 0.30), ("Sheen Weight", 0.06), ("Subsurface Weight", 0.28), ("Subsurface Radius", (1.0, 0.35, 0.20))): _set_in(nd, k, v)
                    _unlink_set(nt, nd, "Subsurface Scale", 0.0050)
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.40, 0.48): _set_in(nd, "Roughness", 0.44)
                    for old in [n for n in nt.nodes if n.name.startswith(("P12_NeckFloor", "V21_NeckFloor"))]: nt.nodes.remove(old)
                    _unlink_set(nt, nd, "Emission Color", (0.26, 0.14, 0.09, 1.0))
                    if (em_s := nd.inputs.get("Emission Strength")) is not None:
                        for lk in list(em_s.links): nt.links.remove(lk)
                        tc, sep, mr, lp, inv, m_cam, m_sc = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeLightPath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath"))
                        for nm, xnd in zip(("P12_NeckFloor_TC", "P12_NeckFloor_Sep", "P12_NeckFloor_MR", "P12_NeckFloor_LP", "P12_NeckFloor_Inv", "P12_NeckFloor_Cam", "P12_NeckFloor_Scale"), (tc, sep, mr, lp, inv, m_cam, m_sc)): xnd.name = nm
                        tc.object, mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = body, "SMOOTHSTEP", True, 1.46, 1.54
                        inv.operation, inv.use_clamp, inv.inputs[0].default_value, m_cam.operation, m_sc.operation, m_sc.inputs[1].default_value = "SUBTRACT", True, 1.0, "MULTIPLY", "MULTIPLY", 0.045
                        for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Z"], mr.inputs["Value"]), (mr.outputs["Result"], inv.inputs[1]), (lp.outputs["Is Camera Ray"], m_cam.inputs[0]), (inv.outputs["Value"], m_cam.inputs[1]), (m_cam.outputs["Value"], m_sc.inputs[0]), (m_sc.outputs["Value"], em_s)): nt.links.new(a, b)
                    st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": _set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name == "Hero_Bump_Pores": _set_in(nd, "Strength", 0.26); _set_in(nd, "Distance", 0.00040)
                elif nd.type == "BUMP" and nd.name == "Hero_Bump_Grain": _set_in(nd, "Strength", 0.15); _set_in(nd, "Distance", 0.00035)
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked:
                    orig = float(mat.get("_p12_rs_orig", nd.inputs[1].default_value)); mat["_p12_rs_orig"] = orig; nd.inputs[1].default_value = orig * 0.38
    return st


def apply_bedroom_wardrobe(hero: dict[str, Any]) -> dict[str, Any]:
    """Slate-navy bedroom overshirt w/ inner Backfacing floor (t*2.0)*0.65, white tee floor & diagonal denim twill bump."""
    shirt, pockets, undershirt, jeans_stitch, jeans_ob = (hero.get(k) for k in ("shirt", "pockets", "undershirt", "jeans_stitch", "jeans"))
    t, ds, updated, mats = _BEDROOM_SHIRT, _INDIGO_STITCH, {}, []
    if shirt is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None: sol.use_rim_only = True
    for ob in (shirt, pockets, undershirt, jeans_stitch):
        if ob is not None and getattr(ob, "data", None) is not None: mats.extend(m for m in ob.data.materials if m is not None and m not in mats)
    for mat in mats:
        if not (mat.use_nodes and mat.node_tree): continue
        low, nt = mat.name.lower(), mat.node_tree
        is_sh = "overshirt" in low or "fabric030" in low or (shirt and shirt.data.materials and mat == shirt.data.materials[0])
        is_st, is_bt, is_tee, is_js = ("topstitch" in low or "cognac" in low), ("horn_button" in low), ("whitecotton" in low or "whitetee" in low), ("goldstitch" in low or "denim_gold" in low)
        ao_ptrs = {int(nd.inputs[6].links[0].from_node.as_pointer()) for nd in nt.nodes if is_sh and nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.inputs[0].is_linked and nd.inputs[0].links[0].from_node.type == "AMBIENT_OCCLUSION" and nd.inputs[6].is_linked}
        if is_sh:
            for old in [n for n in nt.nodes if n.name.startswith(("P12_CollarFill", "P12_ShirtShadowFloor", "V21_CollarFill", "V21_ShirtShadowFloor"))]: nt.nodes.remove(old)
        for nd in list(nt.nodes):
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                lk = nd.inputs[0].links[0].from_node.type if nd.inputs[0].is_linked else ""
                if is_sh and lk == "NEW_GEOMETRY" and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (t[0] * 0.95, t[1] * 0.95, t[2] * 0.95, 1.0)
                elif is_sh and getattr(nd, "blend_type", "") == "MULTIPLY" and (int(nd.as_pointer()) in ao_ptrs or nd.name == "Mix.009") and not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.52, 0.52, 0.52, 1.0)
                elif (not nd.inputs[6].is_linked) and (not nd.inputs[7].is_linked):
                    if is_sh and getattr(nd, "blend_type", "") == "MIX": nd.inputs[6].default_value, nd.inputs[7].default_value = (t[0] * 0.48, t[1] * 0.48, t[2] * 0.48, 1.0), (t[0] * 1.62, t[1] * 1.62, t[2] * 1.62, 1.0)
                    elif is_st: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.075, 0.110, 0.165, 1.0), (0.140, 0.195, 0.270, 1.0)
                    elif is_bt: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.012, 0.015, 0.020, 1.0), (0.036, 0.042, 0.052, 1.0)
                    elif is_tee: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.44, 0.44, 0.43, 1.0), (0.82, 0.82, 0.80, 1.0)
                    elif is_js: nd.inputs[6].default_value, nd.inputs[7].default_value = (ds[0] * 0.75, ds[1] * 0.75, ds[2] * 0.75, 1.0), (ds[0] * 1.25, ds[1] * 1.25, ds[2] * 1.25, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                if is_sh:
                    _set_in(nd, "Base Color", (*t, 1.0)); _set_in(nd, "Sheen Tint", (0.28, 0.36, 0.48, 1.0)); _unlink_set(nt, nd, "Emission Color", (t[0] * 2.0, t[1] * 2.0, t[2] * 2.0, 1.0))
                    if (em_s := nd.inputs.get("Emission Strength")) is not None:
                        for lk in list(em_s.links): nt.links.remove(lk)
                        geo, lp, m_sc, m_add, m_cam = (nt.nodes.new(k) for k in ("ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath"))
                        geo.name, lp.name, m_sc.name, m_add.name, m_cam.name = "P12_CollarFill_Geo", "P12_CollarFill_LP", "P12_CollarFill_Scale", "P12_ShirtShadowFloor_Add", "P12_ShirtShadowFloor_Scale"
                        m_sc.operation, m_add.operation, m_cam.operation, m_sc.inputs[1].default_value, m_add.inputs[1].default_value = "MULTIPLY", "ADD", "MULTIPLY", 0.65, 0.07
                        for a, b in ((geo.outputs["Backfacing"], m_sc.inputs[0]), (m_sc.outputs["Value"], m_add.inputs[0]), (m_add.outputs["Value"], m_cam.inputs[0]), (lp.outputs["Is Camera Ray"], m_cam.inputs[1]), (m_cam.outputs["Value"], em_s)): nt.links.new(a, b)
                elif is_tee: _set_in(nd, "Sheen Tint", (0.96, 0.96, 0.95, 1.0)); _wire_cam_floor(nt, nd, "P12_TeeShadowFloor", (0.24, 0.24, 0.22, 1.0), 0.08)
        for flag, key in ((is_sh, "overshirt"), (is_st, "stitch"), (is_bt, "button"), (is_tee, "undershirt"), (is_js, "jeans_stitch")):
            if flag: updated[key] = mat.name
    for mat in {m for m in ([bpy.data.materials.get("Mat_Goyal_RawIndigo_Jeans")] + (list(jeans_ob.data.materials) if jeans_ob and getattr(jeans_ob, "data", None) else [])) if m and m.use_nodes and m.node_tree and ("indigo" in m.name.lower() or "jeans" in m.name.lower())}:
        nt = mat.node_tree
        for nd in list(nt.nodes):
            if nd.type == "AMBIENT_OCCLUSION": nd.only_local, nd.inputs["Distance"].default_value = True, 0.025
            elif nd.type == "BSDF_PRINCIPLED":
                if not _patch_mr(nd.inputs.get("Roughness"), 0.80, 0.88): _set_in(nd, "Roughness", 0.84)
                _set_in(nd, "Specular IOR Level", 0.22); _set_in(nd, "Sheen Weight", 0.35); _wire_cam_floor(nt, nd, "P12_JeansFloor", (0.048, 0.066, 0.098, 1.0), 0.14)
                if (norm_s := nd.inputs.get("Normal")) is not None:
                    cur_s = norm_s
                    while cur_s is not None and cur_s.is_linked and cur_s.links[0].from_node.name.startswith(("P12_DenimTwill_", "V21_DenimTwill_")): cur_s = cur_s.links[0].from_node.inputs.get("Normal")
                    prev_norm = cur_s.links[0].from_socket if (cur_s is not None and cur_s.is_linked) else None
                    for old in [n for n in nt.nodes if n.name.startswith(("P12_DenimTwill_", "V21_DenimTwill_"))]: nt.nodes.remove(old)
                    for lk in list(norm_s.links): nt.links.remove(lk)
                    tc, wv, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeBump"))
                    tc.name, wv.name, bmp.name = "P12_DenimTwill_TC", "P12_DenimTwill_Wave", "P12_DenimTwill_Bump"
                    if (tc_obj := jeans_ob or hero.get("rig") or hero.get("body")) is not None: tc.object = tc_obj
                    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = "BANDS", "DIAGONAL", 110.0, 1.6, 3.0
                    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.20, 0.0008
                    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
                    if prev_norm is not None: nt.links.new(prev_norm, bmp.inputs["Normal"])
                    nt.links.new(bmp.outputs["Normal"], norm_s); updated["jeans"] = mat.name
    return updated


def apply_hybrid_collar_and_wardrobe_geo(body: Any, shirt: Any, undershirt: Any, jeans: Any, jeans_stitch: Any) -> dict[str, int]:
    """UnderClothes_Shrink (-0.011 w/ V-neck fade), hybrid side/rear collar clearance (72mm/1.512 -> 58mm/1.498) & waist tuck."""
    st = {"collar_verts": 0, "us_dropped": 0, "jeans_shrunk": 0}
    if body is not None and body.type == "MESH" and (mod := body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.011, mod_name="UnderClothes_Shrink")) is not None:
        mod.strength, mod.show_viewport, mod.show_render = -0.011, True, True
        ai, ci = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(body.modifiers) if m == mod), None)
        if ai is not None and ci is not None and ci > ai: body.modifiers.move(ci, ai)
        if (vg := body.vertex_groups.get(mod.vertex_group)) is not None and not body.get("_p12_vneck_unshrunk"):
            for v in body.data.vertices:
                if v.co.z > 1.390 and abs(v.co.x) < 0.072 and v.co.y < -0.012 and (w0 := next((g.weight for g in v.groups if g.group == vg.index), 0.0)) > 1e-4:
                    vg.add([v.index], w0 * (1.0 - _ss_f(1.390, 1.435, float(v.co.z)) * (1.0 - _ss_f(0.042, 0.072, abs(float(v.co.x)))) * _ss_f(-0.012, -0.045, float(v.co.y))), "REPLACE")
            body["_p12_vneck_unshrunk"] = True
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p12_collar_hybrid"):
        bm = bmesh.new(); bm.from_mesh(shirt.data); c_cnt = 0
        for v in bm.verts:
            if v.co.z > 1.445 and abs(v.co.x) < 0.145 and (w_col := _ss_f(1.445, 1.500, float(v.co.z)) * (1.0 - _ss_f(0.095, 0.145, abs(float(v.co.x))))) > 1e-4:
                z0, y0 = float(v.co.z), float(v.co.y); w_bk = _ss_f(0.008, 0.032, y0); z_cap = 1.512 * (1.0 - w_bk) + 1.498 * w_bk
                if z0 > z_cap: v.co.z = z_cap + (z0 - z_cap) * (0.38 * (1.0 - w_bk) + 0.18 * w_bk)
                if y0 > -0.065 and (r := math.hypot(dx := float(v.co.x), dy := y0 + 0.026)) > 1e-5:
                    w_r = w_col * _ss_f(-0.065, -0.020, y0); r_floor = 0.072 * (1.0 - w_bk) + 0.058 * w_bk
                    sc = max(r + 0.004 * w_r * (1.0 - w_bk), r_floor * w_r + r * (1.0 - w_r)) / r; v.co.x, v.co.y = dx * sc, -0.026 + dy * sc
                c_cnt += 1
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p12_collar_hybrid"] = True; st["collar_verts"] = c_cnt
    if undershirt is not None and undershirt.type == "MESH" and not undershirt.get("_p12_us_dropped"):
        bm = bmesh.new(); bm.from_mesh(undershirt.data); u_cnt = 0
        for v in bm.verts:
            if (wu := _ss_f(1.360, 1.430, float(v.co.z))) > 1e-4:
                v.co.z -= 0.032 * wu; v.co.y += 0.006 * wu * _ss_f(0.0, 0.02, -float(v.co.y))
                if (wr := _ss_f(1.380, 1.435, float(v.co.z))) > 1e-4 and (r := math.hypot(dx := float(v.co.x), dy := float(v.co.y) + 0.02)) > 1e-5:
                    sc = max(0.02, r - 0.012 * wr) / r; v.co.x, v.co.y = dx * sc, -0.02 + dy * sc
                u_cnt += 1
        bm.normal_update(); bm.to_mesh(undershirt.data); bm.free(); undershirt.data.update(); undershirt["_p12_us_dropped"] = True; st["us_dropped"] = u_cnt
    for ob, keep_main in ((jeans, True), (jeans_stitch, False)):
        if ob is None or ob.type != "MESH" or ob.get("_p12_rad_shrunk"): continue
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); vis: set[int] = set(); comps: list[list[Any]] = []
        for v in bm.verts:
            if v.index in vis: continue
            q, comp = deque([v]), []; vis.add(v.index)
            while q:
                cur = q.popleft(); comp.append(cur)
                for e in cur.link_edges:
                    if (ov := e.other_vert(cur)).index not in vis: vis.add(ov.index); q.append(ov)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        if (to_del := [u for c in (comps[1:] if keep_main else comps) if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]): bmesh.ops.delete(bm, geom=to_del, context="VERTS")
        for v in bm.verts:
            if (z := float(v.co.z)) > 0.925 and (r := math.hypot(dx := float(v.co.x), dy := float(v.co.y) + 0.02)) > 1e-5:
                sh = 0.012 * _ss_f(0.925, 0.995, z) + 0.030 * _ss_f(0.995, 1.055, z); sc = max(0.02, r - sh) / r; v.co.x, v.co.y = dx * sc, -0.02 + dy * sc; st["jeans_shrunk"] += 1
        bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob["_p12_rad_shrunk"] = True
    return st


def _patch_hair_mat(mat: Any, role: str) -> int:
    nt, cnt = mat.node_tree, 0; params, r_rng, m_rng, tint, diff_rgb, diff_fac = _HAIR_SPECS[role]
    for nd in nt.nodes:
        if nd.type != "BSDF_HAIR_PRINCIPLED": continue
        nd.model = "HUANG"
        for k, v in params: _set_in(nd, k, v)
        if not _patch_mr(nd.inputs.get("Roughness"), *r_rng): _set_in(nd, "Roughness", 0.5 * (r_rng[0] + r_rng[1]))
        if not _patch_mr(nd.inputs.get("Melanin"), *m_rng): _set_in(nd, "Melanin", m_rng[0])
        if (s_t := nd.inputs.get("Tint")) is not None:
            if s_t.is_linked and s_t.links[0].from_node.type == "MIX": s_t.links[0].from_node.inputs[6].default_value = s_t.links[0].from_node.inputs[7].default_value = tint
            else: s_t.default_value = tint
        diff = nt.nodes.get("P12_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.name, diff.inputs["Color"].default_value = "P12_HairDiffFloor", diff_rgb
        if (mix_d := nt.nodes.get("P12_HairDiffMix")) is None:
            dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]
            for lk in list(nd.outputs["BSDF"].links): nt.links.remove(lk)
            mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P12_HairDiffMix"
            nt.links.new(nd.outputs["BSDF"], mix_d.inputs[1]); nt.links.new(diff.outputs["BSDF"], mix_d.inputs[2])
            for ds in dsts: nt.links.new(mix_d.outputs["Shader"], ds)
        mix_d.inputs[0].default_value = diff_fac
        if role == "head" and nt.nodes.get("P12_HairRootFeather_Mix") is None:
            hinfo = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None) or nt.nodes.new("ShaderNodeHairInfo")
            mr, tr, mix_r = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
            mr.name, tr.name, mix_r.name, mr.interpolation_type, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = "P12_HairRootFeather_MR", "P12_HairRootFeather_Tr", "P12_HairRootFeather_Mix", "SMOOTHSTEP", True, 0.01, 0.11
            dsts = [lk.to_socket for lk in list(mix_d.outputs["Shader"].links)]
            for lk in list(mix_d.outputs["Shader"].links): nt.links.remove(lk)
            for a, b in ((hinfo.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]), (tr.outputs["BSDF"], mix_r.inputs[1]), (mix_d.outputs["Shader"], mix_r.inputs[2])): nt.links.new(a, b)
            for ds in dsts: nt.links.new(mix_r.outputs["Shader"], ds)
        if role in ("lash", "brow"):
            for mnd in nt.nodes:
                if mnd.type == "OUTPUT_MATERIAL":
                    for lk in list(mnd.inputs["Surface"].links): nt.links.remove(lk)
                    nt.links.new(mix_d.outputs["Shader"], mnd.inputs["Surface"])
        cnt += 1
    return cnt


def polish_goyal_hair_curves(hair: Any, babyhair: Any = None, brows: Any = None, lashes: Any = None) -> dict[str, int]:
    """V21 smooth barbershop sideburn fade (len_sc=0.64+0.14*h_c2, rad 0.18->0.05), hairline feather, brow polish & 1.75x lashes."""
    st = {"hair_tapered": 0, "baby_tapered": 0, "brows": 0, "lashes": 0}
    for key, ob, bridge in (("hair_tapered", hair, True), ("baby_tapered", babyhair, False)):
        if ob is None or ob.type != "CURVES" or ob.get("_p12_hair_polished"): continue
        pos_d = ob.data.attributes["position"].data; buf = np.empty(len(pos_d) * 3, dtype=np.float32); pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3)
        n_c = len(ob.data.curves); offs = np.empty(n_c + 1, dtype=np.int32); ob.data.curve_offset_data.foreach_get("value", offs)
        lens = np.diff(offs); cid = np.repeat(np.arange(n_c, dtype=np.int32), lens)
        t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
        h_c = (((np.sin(cid.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0) - 0.5).astype(np.float32)
        h_c2 = (((np.sin(cid.astype(np.float64) * 93.989 + 19.191) * 24634.6345) % 1.0) - 0.5).astype(np.float32)
        r0, tip0 = pts[offs[:-1]][cid], pts[offs[1:] - 1][cid]
        w_sb = np.maximum(_ss_np(0.052, 0.062, np.abs(r0[:, 0])) * (1.0 - _ss_np(1.645, 1.665, r0[:, 2])) * _ss_np(0.038, 0.056, -r0[:, 1]), _ss_np(0.052, 0.062, np.abs(tip0[:, 0])) * (1.0 - _ss_np(1.645, 1.665, tip0[:, 2])) * _ss_np(0.038, 0.056, -tip0[:, 1]))
        if bridge:
            dx_p = pts[:, 0] - _X_PART
            pts[:, 0] += -(dx_p - h_c * 0.0085) * (np.maximum(_ss_np(-0.015, 0.008, pts[:, 1]) * (0.24 + 0.30 * _ss_np(1.640, 1.710, pts[:, 2])), 0.52 * _ss_np(1.700, 1.725, pts[:, 2]) * _ss_np(-0.032, -0.008, pts[:, 1])) * (1.0 - _ss_np(0.001, 0.018, np.abs(dx_p))))
            r_pts = pts[offs[:-1]][cid]; w_f = _ss_np(0.032, 0.074, -r_pts[:, 1]) * (1.0 - _ss_np(0.056, 0.074, np.abs(r_pts[:, 0]))) * (1.0 - _ss_np(0.0, 0.50, t_pt))
            pts[:, 0] += (h_c * 0.0044) * w_f; pts[:, 2] += (h_c2 * 0.0090) * w_f; dv = pts - _HEAD_C
            pts -= (dv / np.maximum(np.linalg.norm(dv, axis=1, keepdims=True), 1e-5)) * (0.00045 * np.maximum(_ss_np(0.032, 0.074, -r_pts[:, 1]), _ss_np(0.056, 0.072, np.abs(r_pts[:, 0])) * (1.0 - _ss_np(1.640, 1.685, r_pts[:, 2])) * _ss_np(0.028, 0.055, -r_pts[:, 1])) * (1.0 - _ss_np(0.0, 0.22, t_pt)))[:, None]
        if np.any(w_sb > 1e-3): r_cur = pts[offs[:-1]][cid]; len_sc = (1.0 - (1.0 - (0.64 + 0.14 * h_c2)) * w_sb).astype(np.float32); pts = r_cur + (pts - r_cur) * len_sc[:, None]
        pts[:, 0] += 0.85 * np.maximum(0.0, (-pts[:, 0]) - 0.068) * (_ss_np(1.655, 1.665, pts[:, 2]) * (1.0 - _ss_np(1.715, 1.728, pts[:, 2])) * (1.0 - _ss_np(0.020, 0.055, pts[:, 1])) * _ss_np(0.25, 0.72, t_pt))
        pos_d.foreach_set("vector", pts.astype(np.float32).ravel())
        if (rad_attr := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(rad_attr.data), dtype=np.float32); rad_attr.data.foreach_get("value", rad)
            w_tp = np.maximum(_ss_np(0.046, 0.080, -pts[:, 1]), _ss_np(0.056, 0.072, np.abs(pts[:, 0])) * (1.0 - _ss_np(1.640, 1.685, pts[:, 2])) * _ss_np(0.028, 0.055, -pts[:, 1])) * (1.0 - _ss_np(0.0, 0.45, t_pt))
            sb_rad_tgt = 0.18 * (1.0 - _ss_np(0.20, 0.90, t_pt)) + 0.05 * _ss_np(0.20, 0.90, t_pt)
            rad *= np.minimum(1.0 - (1.0 - (0.28 + 0.08 * h_c)) * w_tp, 1.0 - (1.0 - sb_rad_tgt) * w_sb) * (0.94 if bridge else 1.0)
            rad_attr.data.foreach_set("value", rad.astype(np.float32)); st[key] = int(np.sum((w_tp > 1e-3) | (w_sb > 1e-3)))
        ob.data.update_tag(); ob["_p12_hair_polished"] = True
    for k, ob, sc_val, tag in (("brows", brows, 0.92, "_p12_brows_polished"), ("lashes", lashes, 1.75, "_p12_lash_thickened")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad); ra.data.foreach_set("value", (rad * np.float32(sc_val)).astype(np.float32))
            ob.data.update_tag(); ob[tag] = True; st[k] = int(len(rad))
    return st


def apply_all_p12_hero_shaders(hero: dict[str, Any]) -> dict[str, Any]:
    """Apply all S3-12 V21 Anti-P0 hero shader, scalp cap, eye, skin, hair, lash & hybrid collar fixes."""
    body, eyes, scalp_cap = hero.get("body"), hero.get("eyes"), hero.get("scalp_cap")
    hair, babyhair, brows, lashes, stubble = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "stubble"))
    for ob in [eyes, lashes, brows] + list(hero.get("tear_meniscus") or ()) + [o for o in (hero.get("objects") or ()) if o and ("lash" in o.name.lower() or "brow" in o.name.lower())]:
        if ob is not None and hasattr(ob, "visible_shadow"): ob.visible_shadow = False
    head_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS] + [m for ob in (hair, babyhair) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.use_nodes and m.node_tree}
    face_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_FACE_MATS] + [m for ob in (brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.use_nodes and m.node_tree}
    h_cnt = sum(_patch_hair_mat(m, "baby" if "baby" in m.name.lower() else "head") for m in head_mats)
    f_cnt = sum(_patch_hair_mat(m, "lash" if "lash" in m.name.lower() else ("brow" if "brow" in m.name.lower() else "stubble")) for m in face_mats)
    if scalp_cap is not None and scalp_cap.type == "MESH" and (sa := scalp_cap.data.attributes.get("scalp_alpha")) is not None:
        n_v = len(scalp_cap.data.vertices); buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf); co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3)
        bm = bmesh.new(); bm.from_mesh(scalp_cap.data); fb = np.array([v.co[:] for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.040], dtype=np.float32); bm.free()
        if len(fb): buf = np.minimum(buf, (1.0 - (1.0 - _ss_np(-0.040, -0.024, co[:, 1])) * (1.0 - _ss_np(0.014, 0.028, np.linalg.norm(co[:, None, :] - fb[None, :, :], axis=2).min(axis=1)))).astype(np.float32))
        buf[co[:, 1] > 0.0] = 1.0; sa.data.foreach_set("value", buf); scalp_cap.data.update()
    sc_cnt = 0
    for mat in {m for m in ([bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])) if m and m.use_nodes and m.node_tree}:
        for nd in mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                for k, v in (("Base Color", (0.013, 0.008, 0.005, 1.0)), ("Specular IOR Level", 0.02), ("Coat Weight", 0.0), ("Roughness", 0.98)): _set_in(nd, k, v)
                sc_cnt += 1
    return {"eyes": patch_eye_sclera(eyes), "skin": warm_grade_mpfb_skin(body), "wardrobe": apply_bedroom_wardrobe(hero), "wardrobe_geo": apply_hybrid_collar_and_wardrobe_geo(body, hero.get("shirt"), hero.get("undershirt"), hero.get("jeans"), hero.get("jeans_stitch")), "hair_mats": h_cnt, "facial_hair_mats": f_cnt, "scalp_mats": sc_cnt, "hair_curves": polish_goyal_hair_curves(hair, babyhair, brows, lashes)}
