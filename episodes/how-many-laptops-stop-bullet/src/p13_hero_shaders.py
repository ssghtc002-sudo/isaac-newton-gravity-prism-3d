"""p13_hero_shaders.py — S3-13 V22 Hero Shaders: Jet-Black Pupils, Warm Skin, Olive-Charcoal Henley & Espresso Hair (<= 350L)."""
from __future__ import annotations

from collections import deque
import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
import numpy as np
import studio_rig_ik as rig_ik  # noqa: E402

_SCLERA_IVORY = (0.94, 0.91, 0.87, 1.0)
_HENLEY_OLIVE = (0.056, 0.066, 0.050, 1.0)
_SHIRT_BF_DARK = (
    ("Base Color", (0.012, 0.014, 0.011, 1.0)), ("Roughness", 0.98),
    ("Specular IOR Level", 0.0), ("Sheen Weight", 0.0), ("Coat Weight", 0.0), ("Emission Strength", 0.0),
)
_HAIR_HEAD_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso")
_HAIR_FACE_MATS = ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")
_HAIR_SPECS = {
    "head": ((("IOR", 1.55), ("Coat", 0.60), ("Offset", 0.048), ("Radial Roughness", 0.50), ("Melanin Redness", 0.07), ("Random Roughness", 0.28), ("Random Color", 0.24)), (0.28, 0.38), (0.28, 0.42), (0.96, 0.88, 0.80, 1.0), (0.052, 0.038, 0.028, 1.0), 0.26),
    "baby": ((("IOR", 1.55), ("Coat", 0.60), ("Offset", 0.046), ("Radial Roughness", 0.50), ("Melanin Redness", 0.07), ("Random Roughness", 0.24), ("Random Color", 0.24)), (0.28, 0.38), (0.28, 0.42), (0.96, 0.88, 0.80, 1.0), (0.052, 0.038, 0.028, 1.0), 0.26),
    "brow": ((("IOR", 1.48), ("Coat", 0.08), ("Radial Roughness", 0.42), ("Melanin Redness", 0.12)), (0.32, 0.42), (0.68, 0.80), (0.94, 0.86, 0.78, 1.0), (0.022, 0.014, 0.010, 1.0), 0.30),
    "lash": ((("IOR", 1.48), ("Coat", 0.00), ("Radial Roughness", 0.42), ("Melanin Redness", 0.14)), (0.36, 0.44), (0.92, 0.98), (0.88, 0.82, 0.76, 1.0), (0.005, 0.003, 0.002, 1.0), 0.55),
    "stubble": ((("IOR", 1.48), ("Coat", 0.16), ("Radial Roughness", 0.42), ("Melanin Redness", 0.16)), (0.34, 0.44), (0.66, 0.78), (0.94, 0.86, 0.78, 1.0), (0.028, 0.018, 0.012, 1.0), 0.14),
}


def _ss_f(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _set_in(nd: Any, nm: str, val: Any) -> None:
    if (s := nd.inputs.get(nm) or next((i for i in nd.inputs if i.name == nm), None)) is not None and not s.is_linked:
        s.default_value = val


def _set_many(nd: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for nm, val in pairs: _set_in(nd, nm, val)


def _links(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None:
    for a, b in pairs: nt.links.new(a, b)


def _unlink_set(nt: Any, nd: Any, nm: str, val: Any) -> bool:
    if (s := nd.inputs.get(nm)) is None: return False
    for lk in list(s.links): nt.links.remove(lk)
    s.default_value = val; return True


def _patch_mr(sock: Any, tmin: float, tmax: float, seen: set[int] | None = None) -> int:
    seen = set() if seen is None else seen
    if sock is None or not sock.is_linked or (ptr := int((nd := sock.links[0].from_node).as_pointer())) in seen: return 0
    seen.add(ptr)
    if nd.type == "MAP_RANGE":
        nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(tmin), float(tmax); return 1
    return sum(_patch_mr(i, tmin, tmax, seen) for i in nd.inputs if i.is_linked and i.name != "Factor") if nd.type in ("MIX", "MATH") else 0


def _wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None) -> None:
    for nm in ("P13_ScleraAO", "P13_ScleraAO_MR", "P13_ScleraAO_Mul"):
        if (old := nt.nodes.get(nm)) is not None: nt.nodes.remove(old)
    ao, mr, mul = (nt.nodes.new(k) for k in ("ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix"))
    ao.name, mr.name, mul.name = "P13_ScleraAO", "P13_ScleraAO_MR", "P13_ScleraAO_Mul"
    ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value = 8, False, False, 0.036
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.42, 1.0
    mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = "RGBA", "MULTIPLY", True, True, 1.0
    for lk in list(dst_sock.links): nt.links.remove(lk)
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = _SCLERA_IVORY
    _links(nt, ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)))


def _splice_bump(nt: Any, norm_s: Any, pref: str, tc_obj: Any, sc: float, dist_w: float, b_str: float, b_dist: float, add_noise: bool = False) -> None:
    cur = norm_s
    while cur is not None and cur.is_linked and cur.links[0].from_node.name.startswith(pref):
        cur = cur.links[0].from_node.inputs.get("Normal")
    prev_n = cur.links[0].from_socket if (cur is not None and cur.is_linked) else None
    for n in list(nt.nodes):
        if n.name.startswith(pref): nt.nodes.remove(n)
    for lk in list(norm_s.links): nt.links.remove(lk)
    tc, wv, bmp = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeBump"))
    tc.name, wv.name, bmp.name = f"{pref}TC", f"{pref}Wave", f"{pref}Bump"
    if tc_obj is not None: tc.object = tc_obj
    wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = sc, dist_w, 3.0
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dist
    if add_noise:
        mp, ns, mx = (nt.nodes.new(k) for k in ("ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMix"))
        mp.name, ns.name, mx.name, mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = f"{pref}Map", f"{pref}Noise", f"{pref}Mix", (1.6, 1.4, 0.9), (0.35, -0.25, 0.55)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, mx.data_type, mx.inputs[0].default_value = 12.0, 4.0, 0.55, "FLOAT", 0.45
        _links(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], wv.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (wv.outputs["Fac"], mx.inputs[2]), (ns.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"])))
    else:
        _links(nt, ((tc.outputs["Object"], wv.inputs["Vector"]), (wv.outputs["Fac"], bmp.inputs["Height"])))
    if prev_n is not None: nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], norm_s)


def patch_eyes_and_skin(body: Any, eyes: Any, tear_m: list[Any]) -> dict[str, int]:
    """V22 Pure Jet-Black Pupil Law (Diffuse(0,0,0) bypass, LW<=0.042, warm sclera+AO) & warm Random-Walk skin."""
    st = {"eyes": 0, "skin": 0, "lips": 0}
    if eyes is not None and getattr(eyes, "data", None) is not None:
        if hasattr(eyes, "visible_shadow"):
            eyes.visible_shadow = False
        for mat in {m for m in eyes.data.materials if m and m.node_tree}:
            for nd in (n for n in mat.node_tree.nodes if n.type == "GROUP"):
                if (ew := nd.inputs.get("EyeWhiteColor")) is not None and not ew.is_linked:
                    ew.default_value = _SCLERA_IVORY
                    st["eyes"] += 1
                _set_many(nd, (("PupilSize", 0.34), ("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("IrisMajorColor", (0.125, 0.058, 0.014, 1.0)), ("IrisMinorColor", (0.036, 0.015, 0.004, 1.0)), ("IrisSection4Color", (0.003, 0.002, 0.002, 1.0)), ("Clearcoat", 0.0)))
                ao_wired = False
                if nd.node_tree is not None:
                    if nd.node_tree.users > 1:
                        nd.node_tree = nd.node_tree.copy()
                    gnt = nd.node_tree
                    for n in list(gnt.nodes):
                        if n.name.startswith(("P13_JetBlackPupil_", "P12_JetBlackPupil_", "V21_JetBlackPupil_")):
                            gnt.nodes.remove(n)
                    for gn in (n for n in gnt.nodes if n.type == "BSDF_PRINCIPLED"):
                        _unlink_set(gnt, gn, "Specular IOR Level", 0.015)
                        _unlink_set(gnt, gn, "Coat Weight", 0.0)
                        _unlink_set(gnt, gn, "Emission Strength", 0.0)
                    if (pm_nd := gnt.nodes.get("Math")) is not None and pm_nd.type == "MATH":
                        pm_nd.operation = "LESS_THAN"
                    p_mask = pm_nd.outputs["Value"] if pm_nd is not None else None
                    if p_mask is None and (mpnr := gnt.nodes.get("MakePupilNonReflective")) is not None and (fs := (mpnr.inputs.get("Factor") or mpnr.inputs[0])).is_linked:
                        p_mask = fs.links[0].from_socket
                    ib, lmix = gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                    if p_mask is not None and ib is not None and lmix is not None:
                        blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader")
                        blk.name, pmix.name, blk.inputs["Color"].default_value = "P13_JetBlackPupil_BSDF", "P13_JetBlackPupil_Mix", (0.0, 0.0, 0.0, 1.0)
                        for lk in list(lmix.inputs[2].links):
                            gnt.links.remove(lk)
                        _links(gnt, ((p_mask, pmix.inputs[0]), (ib.outputs["BSDF"], pmix.inputs[1]), (blk.outputs["BSDF"], pmix.inputs[2]), (pmix.outputs["Shader"], lmix.inputs[2])))
                        st["eyes"] += 1
                    if (omix := gnt.nodes.get("Hero_Cornea_OMix")) is not None:
                        oc = gnt.nodes.get("P13_CorneaClamp")
                        src_s = oc.inputs["Value"].links[0].from_socket if (oc and oc.inputs["Value"].is_linked) else (omix.inputs[0].links[0].from_socket if omix.inputs[0].is_linked else None)
                        if oc is None:
                            oc = gnt.nodes.new("ShaderNodeClamp")
                            oc.name = "P13_CorneaClamp"
                        oc.inputs["Min"].default_value, oc.inputs["Max"].default_value = 0.004, 0.036
                        if src_s is not None:
                            for lk in list(oc.inputs["Value"].links) + list(omix.inputs[0].links):
                                gnt.links.remove(lk)
                            _links(gnt, ((src_s, oc.inputs["Value"]), (oc.outputs["Result"], omix.inputs[0])))
                    for nm, k, v in (("Hero_Cornea_LW", "Blend", 0.042), ("Hero_Cornea_Fr", "IOR", 1.04), ("Hero_Cornea_Gl", "Color", (1.0, 1.0, 1.0, 1.0)), ("Hero_Cornea_Gl", "Roughness", 0.0025)):
                        if (gn := gnt.nodes.get(nm)) is not None:
                            _set_in(gn, k, v)
                    sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                    if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None:
                        _wire_sclera_ao(gnt, c2, sc.outputs[2])
                        ao_wired = True
                if not ao_wired and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "P13_ScleraAO_Mul"):
                    _wire_sclera_ao(mat.node_tree, ew, None)
    for tm in (o for o in tear_m if o is not None and getattr(o, "data", None) is not None):
        if hasattr(tm, "visible_shadow"):
            tm.visible_shadow = False
        for nd in (n for m in set(tm.data.materials) if m and m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"):
            _set_many(nd, (("Coat Weight", 0.0), ("Specular IOR Level", 0.16), ("Roughness", 0.012)))
    for mat in (m for m in (body.data.materials if body and body.data else ()) if m and m.node_tree):
        low, nt = mat.name.lower(), mat.node_tree
        gam = nt.nodes.get("Hero_AgX_Gamma") or next((n for n in nt.nodes if n.type == "GAMMA"), None)
        hsv = nt.nodes.get("Hero_AgX_HSV") or next((n for n in nt.nodes if n.type == "HUE_SAT"), None)
        if "lip" in low:
            if gam is not None: _set_in(gam, "Gamma", 1.16)
            if hsv is not None: _set_many(hsv, (("Hue", 0.494), ("Saturation", 1.06), ("Value", 0.72)))
            for nd in (n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"):
                _unlink_set(nt, nd, "Coat Weight", 0.0)
                _set_many(nd, (("Specular IOR Level", 0.22), ("Subsurface Weight", 0.26)))
                if not _patch_mr(nd.inputs.get("Roughness"), 0.48, 0.60): _set_in(nd, "Roughness", 0.54)
                st["lips"] += 1
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            if gam is not None: _set_in(gam, "Gamma", 1.16)
            if hsv is not None: _set_many(hsv, (("Hue", 0.495), ("Saturation", 1.16), ("Value", 0.84)))
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    if gam is None and hsv is None and nd.inputs["Base Color"].is_linked:
                        src_s = nd.inputs["Base Color"].links[0].from_socket
                        nt.links.remove(nd.inputs["Base Color"].links[0])
                        g2, h2 = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                        g2.inputs["Gamma"].default_value = 1.16
                        _set_many(h2, (("Hue", 0.495), ("Saturation", 1.16), ("Value", 0.84)))
                        _links(nt, ((src_s, g2.inputs["Color"]), (g2.outputs["Color"], h2.inputs["Color"]), (h2.outputs["Color"], nd.inputs["Base Color"])))
                    _set_many(nd, (("IOR", 1.38), ("Specular IOR Level", 0.36), ("Sheen Weight", 0.06), ("Subsurface Weight", 0.28), ("Subsurface Radius", (1.0, 0.35, 0.20))))
                    _unlink_set(nt, nd, "Subsurface Scale", 0.0050)
                    if hasattr(nd, "subsurface_method"): nd.subsurface_method = "RANDOM_WALK_SKIN"
                    if not _patch_mr(nd.inputs.get("Roughness"), 0.44, 0.52): _set_in(nd, "Roughness", 0.46)
                    st["skin"] += 1
                elif nd.type == "BUMP" and nd.name in ("Hero_Bump_Pores", "Hero_Bump_Grain"):
                    _set_in(nd, "Strength", 0.36 if "Pores" in nd.name else 0.16)
    return st


def _rebuild_henley_mat(mat: Any, shirt: Any) -> None:
    nt, imgs = mat.node_tree, {}
    for im in [nd.image for nd in nt.nodes if nd.type == "TEX_IMAGE" and nd.image] + [i for i in bpy.data.images if "fabric030" in i.name.lower()]:
        for k, tk in (("color", "_color"), ("ao", "ambientocclusion"), ("rough", "_roughness"), ("norm", "_normalgl")):
            if k not in imgs and tk in im.name.lower(): imgs[k] = im
    nt.nodes.clear()
    n = nt.nodes.new
    out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (7.2, 7.2, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(key: str, nc: bool) -> Any | None:
        if key not in imgs: return None
        tx = n("ShaderNodeTexImage")
        tx.image, tx.image.colorspace_settings.name = imgs[key], "Non-Color" if nc else "sRGB"
        nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"])
        return tx.outputs["Color"]
    if (c_s := _img("color", False)) is not None:
        hsv, mx = n("ShaderNodeHueSaturation"), n("ShaderNodeMix")
        hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.12, 1.05
        mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", True, 1.0, _HENLEY_OLIVE
        _links(nt, ((c_s, hsv.inputs["Color"]), (hsv.outputs["Color"], mx.inputs[6]), (mx.outputs[2], bsdf.inputs["Base Color"])))
    else:
        bsdf.inputs["Base Color"].default_value = _HENLEY_OLIVE
    if (r_s := _img("rough", True)) is not None:
        mr = n("ShaderNodeMapRange")
        mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, 0.88, 0.96
        _links(nt, ((r_s, mr.inputs["Value"]), (mr.outputs["Result"], bsdf.inputs["Roughness"])))
    else:
        bsdf.inputs["Roughness"].default_value = 0.92
    if (nm_s := _img("norm", True)) is not None:
        nmp = n("ShaderNodeNormalMap")
        nmp.inputs["Strength"].default_value = 1.15
        _links(nt, ((nm_s, nmp.inputs["Color"]), (nmp.outputs["Normal"], bsdf.inputs["Normal"])))
    _splice_bump(nt, bsdf.inputs["Normal"], "P13_HenleyFold_", shirt, 7.0, 4.0, 0.28, 0.0022, True)
    _splice_bump(nt, bsdf.inputs["Normal"], "P13_CottonWeave_", shirt, 145.0, 1.2, 0.22, 0.0005, False)
    _set_many(bsdf, (("Specular IOR Level", 0.05), ("Sheen Weight", 0.22), ("Sheen Roughness", 0.74), ("Sheen Tint", (0.28, 0.30, 0.25, 1.0))))
    geo, bf, mx_sh = n("ShaderNodeNewGeometry"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeMixShader")
    _set_many(bf, _SHIRT_BF_DARK)
    _links(nt, ((geo.outputs["Backfacing"], mx_sh.inputs[0]), (bsdf.outputs["BSDF"], mx_sh.inputs[1]), (bf.outputs["BSDF"], mx_sh.inputs[2]), (mx_sh.outputs["Shader"], out.inputs["Surface"])))


def patch_wardrobe_and_hair(hero: dict[str, Any]) -> dict[str, Any]:
    """Matte olive-charcoal henley (ZERO wetsuit sheen / pale-blue Backfacing glow), tapered collar & espresso hair."""
    body, shirt, pockets, undershirt, jeans, jst = (hero.get(k) for k in ("body", "shirt", "pockets", "undershirt", "jeans", "jeans_stitch"))
    hair, babyhair, brows, lashes, stubble, scalp_cap = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap"))
    if undershirt is not None: undershirt.hide_render = undershirt.hide_viewport = True
    for ob in [hero.get("eyes"), lashes, brows] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "visible_shadow"): ob.visible_shadow = False
    if shirt is not None and getattr(shirt, "data", None) is not None and len(shirt.data.materials) >= 1:
        if shirt.data.materials[0] and shirt.data.materials[0].node_tree: _rebuild_henley_mat(shirt.data.materials[0], shirt)
        if (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None:
            sol.use_rim, sol.use_rim_only, sol.thickness, sol.offset = True, True, 0.0024, 0.0
            rm = bpy.data.materials.get("Mat_P13_CollarRim_Dark") or bpy.data.materials.new("Mat_P13_CollarRim_Dark")
            if rm.node_tree is None: rm.use_nodes = True
            rnt = rm.node_tree; rnt.nodes.clear()
            ro, rb = rnt.nodes.new("ShaderNodeOutputMaterial"), rnt.nodes.new("ShaderNodeBsdfPrincipled")
            _set_many(rb, _SHIRT_BF_DARK); rnt.links.new(rb.outputs["BSDF"], ro.inputs["Surface"])
            if shirt.data.materials.find(rm.name) < 0: shirt.data.materials.append(rm)
            if hasattr(sol, "material_offset_rim"): sol.material_offset_rim = shirt.data.materials.find(rm.name)
    if pockets is not None and pockets.data:
        for m in pockets.data.materials:
            if m and m.node_tree and ("topstitch" in m.name.lower() or "button" in m.name.lower()):
                for nd in m.node_tree.nodes:
                    if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                        nd.inputs[6].default_value, nd.inputs[7].default_value = (0.036, 0.042, 0.032, 1.0), (0.068, 0.078, 0.062, 1.0)
    if body is not None and body.type == "MESH":
        for m_msk in body.modifiers:
            if m_msk.type == "MASK" and "shirt" in (m_msk.name.lower() + " " + m_msk.vertex_group.lower()) and (mvg := body.vertex_groups.get(m_msk.vertex_group)) is not None:
                if (rm := [v.index for v in body.data.vertices if float(v.co.z) > 1.482 and math.hypot(float(v.co.x), float(v.co.y) + 0.010) < 0.088]): mvg.remove(rm)
        if (mod := body.modifiers.get("UnderClothes_Shrink") or rig_ik.apply_underclothes_shrink(body, strength=-0.014, mod_name="UnderClothes_Shrink")) is not None:
            mod.strength, mod.show_viewport, mod.show_render = -0.014, True, True
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_p13_collar_v1"):
        bm, rig = bmesh.new(), hero.get("rig"); bm.from_mesh(shirt.data)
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
            if ax0 >= 0.215:
                _, ua, el, wr = segs[0] if x0 >= 0.0 else segs[1]; p, ab1, ab2 = np.array((x0, y0, z0)), el - ua, wr - el
                t1, t2 = float(np.clip(np.dot(p - ua, ab1) / max(1e-8, float(np.dot(ab1, ab1))), 0.0, 1.0)), float(np.clip(np.dot(p - el, ab2) / max(1e-8, float(np.dot(ab2, ab2))), 0.0, 1.0))
                d1, d2 = p - (ua + t1 * ab1), p - (el + t2 * ab2); r1, r2 = float(np.linalg.norm(d1)), float(np.linalg.norm(d2))
                r, d, ta = (r1, d1, t1 * 0.5) if r1 <= r2 else (r2, d2, 0.5 + t2 * 0.5)
                if 1e-4 < r <= 0.125 and (ws := _ss_f(0.215, 0.265, ax0) * (1.0 - _ss_f(0.105, 0.125, r))) > 1e-4:
                    rd, w_cuff = d / r, _ss_f(0.84, 0.99, ta); ls = 0.0105 * ws * (1.0 - w_cuff) + 0.0075 * ws * w_cuff
                    v.co.x += float(rd[0] * ls); v.co.y += float(rd[1] * ls); v.co.z += float(rd[2] * ls - 0.0055 * ws * (1.0 - w_cuff) * max(0.0, -rd[2]))
        if (sv := [v for v in bm.verts if v.co.z > 1.425 and abs(v.co.x) < 0.105 and math.hypot(v.co.x, v.co.y + 0.008) < 0.115]):
            bmesh.ops.smooth_vert(bm, verts=sv, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_p13_collar_v1"] = True
    if jeans is not None and jeans.type == "MESH" and not jeans.get("_p13_waist_ok"):
        bm = bmesh.new(); bm.from_mesh(jeans.data); bm.verts.ensure_lookup_table(); vis, comps = set(), []
        for v in bm.verts:
            if v.index in vis: continue
            q, comp = deque([v]), []; vis.add(v.index)
            while q:
                cur = q.popleft(); comp.append(cur)
                for e in cur.link_edges:
                    if (ov := e.other_vert(cur)).index not in vis: vis.add(ov.index); q.append(ov)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        if (td := [u for c in comps[1:] if (sum(v.co.z for v in c) / max(1, len(c))) > 0.85 for u in c]): bmesh.ops.delete(bm, geom=td, context="VERTS")
        bm.normal_update(); bm.to_mesh(jeans.data); bm.free(); jeans.data.update(); jeans["_p13_waist_ok"] = True
    h_cnt = 0
    all_h_mats = {m for m in ([bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS + _HAIR_FACE_MATS] + [m for ob in (hair, babyhair, brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]) if m and m.node_tree}
    for m in all_h_mats:
        low = m.name.lower()
        role = "lash" if "lash" in low else ("brow" if "brow" in low else ("stubble" if "stubble" in low else ("baby" if "baby" in low else "head")))
        params, r_rng, m_rng, tint, diff_rgb, diff_fac = _HAIR_SPECS[role]; nt = m.node_tree
        for nd in (n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"):
            nd.model = "CHIANG"; _set_many(nd, params)
            if not _patch_mr(nd.inputs.get("Roughness"), *r_rng): _set_in(nd, "Roughness", 0.5 * (r_rng[0] + r_rng[1]))
            if not _patch_mr(nd.inputs.get("Melanin"), *m_rng): _set_in(nd, "Melanin", m_rng[0])
            if (s_t := nd.inputs.get("Tint")) is not None and not s_t.is_linked: s_t.default_value = tint
            diff = nt.nodes.get("P13_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse"); diff.name, diff.inputs["Color"].default_value = "P13_HairDiffFloor", diff_rgb
            if (mix_d := nt.nodes.get("P13_HairDiffMix")) is None:
                dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]
                for lk in list(nd.outputs["BSDF"].links): nt.links.remove(lk)
                mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "P13_HairDiffMix"
                _links(nt, ((nd.outputs["BSDF"], mix_d.inputs[1]), (diff.outputs["BSDF"], mix_d.inputs[2])) + tuple((mix_d.outputs["Shader"], ds) for ds in dsts))
            mix_d.inputs[0].default_value = diff_fac; h_cnt += 1
    if hair is not None and hair.type == "CURVES" and not hair.get("_p13_crown_cap"):
        pos_d = hair.data.attributes["position"].data; buf = np.empty(len(pos_d) * 3, dtype=np.float32)
        pos_d.foreach_get("vector", buf); pts = buf.reshape(-1, 3); pts[:, 2] = np.minimum(pts[:, 2], np.float32(1.7695))
        pos_d.foreach_set("vector", pts.ravel()); hair.data.update_tag(); hair["_p13_crown_cap"] = True
    for ob, sc_val, tag in ((brows, 1.24, "_p13_brow_sc"), (lashes, 1.75, "_p13_lash_sc")):
        if ob is not None and ob.type == "CURVES" and not ob.get(tag) and (ra := ob.data.attributes.get("radius")) is not None:
            rad = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", rad)
            ra.data.foreach_set("value", (rad * np.float32(sc_val)).astype(np.float32)); ob.data.update_tag(); ob[tag] = True
    if scalp_cap is not None and scalp_cap.data:
        for m in scalp_cap.data.materials:
            if m and m.node_tree:
                for nd in (n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"):
                    _set_many(nd, (("Base Color", (0.044, 0.032, 0.024, 1.0)), ("Specular IOR Level", 0.04), ("Roughness", 0.90)))
    return {"hair_mats": h_cnt, "henley": bool(shirt), "jeans_clean": bool(jeans or jst)}


def apply_all_p13_hero_shaders(hero: dict[str, Any]) -> dict[str, Any]:
    """Apply all V22 Day-1 hero eye, skin, tech-studio henley, collar/sleeve & espresso hair shaders."""
    return {
        **patch_eyes_and_skin(hero.get("body"), hero.get("eyes"), list(hero.get("tear_meniscus") or ())),
        **patch_wardrobe_and_hair(hero),
    }
