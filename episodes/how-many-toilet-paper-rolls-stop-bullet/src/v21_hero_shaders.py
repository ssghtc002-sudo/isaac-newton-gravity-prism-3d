"""v21_hero_shaders.py — S3-11 V21 Photoreal Hero Wardrobe, Espresso Hair/Brows/Lashes, Skin, Lips, Sclera & VFX Shaders (<= 350 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
if str(_EP_SRC) not in sys.path:
    sys.path.insert(0, str(_EP_SRC))

from v21_hero_mat_helpers import (  # noqa: E402
    patch_eye_sclera as _patch_eye_sclera,
    patch_raw_indigo_jeans,
    patch_upstream_mr,
    set_in,
    unlink_and_set,
    wire_hair_root_feather,
    wire_neck_shadow_floor,
    wire_sclera_ao as _wire_sclera_ao,
    wire_tee_shadow_floor,
)

_OLIVE_KHAKI = (0.068, 0.088, 0.048)
_INDIGO_STITCH = (0.030, 0.036, 0.048)
_HAIR_HEAD_MATS = ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso")
_HAIR_FACE_MATS = ("Mat_Goyal_Brows_Espresso", "Mat_Goyal_Lashes_Espresso", "Mat_Goyal_Stubble_Espresso")


def apply_olive_khaki_wardrobe(shirt: Any, pockets: Any, undershirt: Any = None, jeans_stitch: Any = None) -> dict[str, str]:
    """Enforce CollarSolidify use_rim_only=True, lift collar AO (0.52), Backfacing (0.95x), CollarFill (0.58/0.07 @ 2x), shirt/tee cam floors."""
    t, ds, updated, mats = _OLIVE_KHAKI, _INDIGO_STITCH, {}, []
    if shirt is not None and (sol := shirt.modifiers.get("Goyal_CollarSolidify")) is not None:
        sol.use_rim_only = True
    for ob in (shirt, pockets, undershirt, jeans_stitch):
        if ob is not None and getattr(ob, "data", None) is not None:
            mats.extend(m for m in ob.data.materials if m is not None and m not in mats)
    for mat in mats:
        if not mat.use_nodes or mat.node_tree is None:
            continue
        low, nt = mat.name.lower(), mat.node_tree
        is_sh = "overshirt" in low or "fabric030" in low or (shirt and shirt.data.materials and mat == shirt.data.materials[0])
        is_st, is_bt = ("topstitch" in low or "cognac" in low), ("horn_button" in low)
        is_tee, is_js = ("whitecotton" in low or "whitetee" in low), ("goldstitch" in low or "denim_gold" in low)
        ao_ptrs: set[int] = set()
        if is_sh:
            for old in [n for n in nt.nodes if n.name.startswith(("V21_CollarFill", "V21_ShirtShadowFloor"))]:
                nt.nodes.remove(old)
            for nd in nt.nodes:
                if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.inputs[0].is_linked:
                    if nd.inputs[0].links[0].from_node.type == "AMBIENT_OCCLUSION" and nd.inputs[6].is_linked:
                        ao_ptrs.add(int(nd.inputs[6].links[0].from_node.as_pointer()))
        for nd in list(nt.nodes):
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                lk = nd.inputs[0].links[0].from_node.type if nd.inputs[0].is_linked else ""
                if is_sh and lk == "NEW_GEOMETRY" and not nd.inputs[7].is_linked:
                    nd.inputs[7].default_value = (t[0] * 0.95, t[1] * 0.95, t[2] * 0.95, 1.0)
                elif is_sh and getattr(nd, "blend_type", "") == "MULTIPLY" and (int(nd.as_pointer()) in ao_ptrs or nd.name == "Mix.009") and not nd.inputs[7].is_linked:
                    nd.inputs[7].default_value = (0.52, 0.52, 0.52, 1.0)
                elif (not nd.inputs[6].is_linked) and (not nd.inputs[7].is_linked):
                    if is_sh and getattr(nd, "blend_type", "") == "MIX":
                        nd.inputs[6].default_value, nd.inputs[7].default_value = (t[0] * 0.46, t[1] * 0.46, t[2] * 0.46, 1.0), (t[0] * 1.62, t[1] * 1.62, t[2] * 1.62, 1.0)
                    elif is_st: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.105, 0.125, 0.078, 1.0), (0.185, 0.215, 0.140, 1.0)
                    elif is_bt: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.012, 0.015, 0.020, 1.0), (0.036, 0.042, 0.052, 1.0)
                    elif is_tee: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.44, 0.44, 0.43, 1.0), (0.82, 0.82, 0.80, 1.0)
                    elif is_js: nd.inputs[6].default_value, nd.inputs[7].default_value = (ds[0] * 0.75, ds[1] * 0.75, ds[2] * 0.75, 1.0), (ds[0] * 1.25, ds[1] * 1.25, ds[2] * 1.25, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                if is_sh:
                    set_in(nd, "Base Color", (*t, 1.0)); set_in(nd, "Sheen Tint", (0.38, 0.44, 0.28, 1.0))
                    unlink_and_set(nt, nd, "Emission Color", (t[0] * 2.0, t[1] * 2.0, t[2] * 2.0, 1.0))
                    if (em_s := nd.inputs.get("Emission Strength")) is not None:
                        for lk in list(em_s.links): nt.links.remove(lk)
                        geo, lp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLightPath")
                        m_sc, m_add, m_cam = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
                        geo.name, lp.name = "V21_CollarFill_Geo", "V21_CollarFill_LP"
                        m_sc.name, m_add.name, m_cam.name = "V21_CollarFill_Scale", "V21_ShirtShadowFloor_Add", "V21_ShirtShadowFloor_Scale"
                        m_sc.operation, m_add.operation, m_cam.operation = "MULTIPLY", "ADD", "MULTIPLY"
                        m_sc.inputs[1].default_value, m_add.inputs[1].default_value = 0.58, 0.07
                        for a, b in ((geo.outputs["Backfacing"], m_sc.inputs[0]), (m_sc.outputs["Value"], m_add.inputs[0]),
                                     (m_add.outputs["Value"], m_cam.inputs[0]), (lp.outputs["Is Camera Ray"], m_cam.inputs[1]),
                                     (m_cam.outputs["Value"], em_s)):
                            nt.links.new(a, b)
                elif is_st: set_in(nd, "Roughness", 0.80); set_in(nd, "Sheen Tint", (0.42, 0.48, 0.34, 1.0))
                elif is_tee: set_in(nd, "Sheen Tint", (0.96, 0.96, 0.95, 1.0)); wire_tee_shadow_floor(nt, nd)
                elif is_js: set_in(nd, "Roughness", 0.82); set_in(nd, "Sheen Tint", (0.14, 0.17, 0.22, 1.0))
        for flag, key in ((is_sh, "overshirt"), (is_st, "stitch"), (is_bt, "button"), (is_tee, "undershirt"), (is_js, "jeans_stitch")):
            if flag: updated[key] = mat.name
    return updated


def _set_hair_tint(nd: Any, rgba: tuple[float, float, float, float]) -> None:
    if (s_t := nd.inputs.get("Tint")) is None:
        return
    if s_t.is_linked and s_t.links[0].from_node.type == "MIX":
        s_t.links[0].from_node.inputs[6].default_value = s_t.links[0].from_node.inputs[7].default_value = rgba
    else:
        s_t.default_value = rgba


def _bypass_tip_fade(nt: Any, shader_out: Any) -> None:
    """Bypass MixShader(Transparent) tip fade on lashes so lash tips stay crisp."""
    for nd in nt.nodes:
        if nd.type == "MIX_SHADER":
            s1 = nd.inputs[1].links[0].from_node if nd.inputs[1].is_linked else None
            s2 = nd.inputs[2].links[0].from_node if nd.inputs[2].is_linked else None
            if (s1 and s1.type == "BSDF_TRANSPARENT") or (s2 and s2.type == "BSDF_TRANSPARENT"):
                for lk in list(nd.inputs[0].links):
                    nt.links.remove(lk)
                nd.inputs[0].default_value = 1.0 if (s1 and s1.type == "BSDF_TRANSPARENT") else 0.0
        elif nd.type == "OUTPUT_MATERIAL":
            for lk in list(nd.inputs["Surface"].links):
                nt.links.remove(lk)
            nt.links.new(shader_out, nd.inputs["Surface"])


def _patch_hair_mat(mat: Any, *, is_facial: bool, bypass_fade: bool, is_babyhair: bool = False, is_brow: bool = False, is_lash: bool = False) -> int:
    nt, count = mat.node_tree, 0
    for nd in nt.nodes:
        if nd.type != "BSDF_HAIR_PRINCIPLED":
            continue
        nd.model = "HUANG"
        if not is_facial:
            params = (("IOR", 1.52), ("Coat", 0.0), ("Reflection", 0.26), ("Secondary Reflection", 0.34), ("Transmission", 0.26),
                      ("Radial Roughness", 0.40), ("Melanin Redness", 0.40), ("Random Color", 0.16), ("Random Roughness", 0.22))
            r_rng, tint, diff_rgb = (0.38, 0.46), (0.94, 0.84, 0.74, 1.0), (0.036, 0.019, 0.010, 1.0)
            m_rng, diff_fac = ((0.42, 0.52), 0.04) if is_babyhair else ((0.62, 0.72), 0.12)
        elif is_brow:
            params = (("IOR", 1.48), ("Coat", 0.0), ("Reflection", 0.16), ("Secondary Reflection", 0.20), ("Transmission", 0.08),
                      ("Radial Roughness", 0.42), ("Melanin Redness", 0.40), ("Random Color", 0.20))
            r_rng, m_rng, tint = (0.36, 0.44), (0.58, 0.68), (0.94, 0.82, 0.68, 1.0)
            diff_rgb, diff_fac = (0.024, 0.014, 0.008, 1.0), 0.22
        elif is_lash:
            params = (("IOR", 1.48), ("Coat", 0.0), ("Reflection", 0.06), ("Secondary Reflection", 0.05), ("Transmission", 0.0),
                      ("Radial Roughness", 0.42), ("Melanin Redness", 0.32))
            r_rng, m_rng, tint = (0.36, 0.44), (0.95, 0.99), (0.86, 0.74, 0.62, 1.0)
            diff_rgb, diff_fac = (0.004, 0.002, 0.001, 1.0), 0.50
        else:
            params = (("IOR", 1.48), ("Coat", 0.0), ("Reflection", 0.35), ("Secondary Reflection", 0.72), ("Transmission", 0.35),
                      ("Radial Roughness", 0.42), ("Melanin Redness", 0.32))
            r_rng, m_rng, tint = (0.36, 0.44), (0.74, 0.82), (0.86, 0.74, 0.62, 1.0)
            diff_rgb, diff_fac = (0.036, 0.019, 0.010, 1.0), 0.10
        for k, v in params:
            set_in(nd, k, v)
        if not patch_upstream_mr(nd.inputs.get("Roughness"), *r_rng): set_in(nd, "Roughness", 0.5 * (r_rng[0] + r_rng[1]))
        if not patch_upstream_mr(nd.inputs.get("Melanin"), *m_rng): set_in(nd, "Melanin", m_rng[0])
        _set_hair_tint(nd, tint)
        diff = nt.nodes.get("V21_HairDiffFloor") or nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.name, diff.inputs["Color"].default_value = "V21_HairDiffFloor", diff_rgb
        mix_d = nt.nodes.get("V21_HairDiffMix")
        if mix_d is None:
            dsts = [lk.to_socket for lk in list(nd.outputs["BSDF"].links)]
            for lk in list(nd.outputs["BSDF"].links): nt.links.remove(lk)
            mix_d = nt.nodes.new("ShaderNodeMixShader"); mix_d.name = "V21_HairDiffMix"
            nt.links.new(nd.outputs["BSDF"], mix_d.inputs[1]); nt.links.new(diff.outputs["BSDF"], mix_d.inputs[2])
            for ds in dsts: nt.links.new(mix_d.outputs["Shader"], ds)
        mix_d.inputs[0].default_value = diff_fac
        if (not is_facial) and (not is_babyhair):
            wire_hair_root_feather(nt, mix_d.outputs["Shader"])
        if bypass_fade: _bypass_tip_fade(nt, mix_d.outputs["Shader"])
        count += 1
    return count


def _refine_hair_radius(hair: Any, scale: float = 0.94) -> bool:
    if hair is None or hair.type != "CURVES" or hair.get("_v21_rad_refined") or (attr := hair.data.attributes.get("radius")) is None:
        return False
    buf = np.empty(len(attr.data), dtype=np.float32); attr.data.foreach_get("value", buf)
    attr.data.foreach_set("value", (buf * float(scale)).astype(np.float32)); hair["_v21_rad_refined"] = True
    return True


def _feather_scalp_cap_front(scalp_cap: Any) -> None:
    """Feather front ScalpCap scalp_alpha smoothly back 14..28 mm behind hairline (y < -0.040) while keeping rear y>0 opaque."""
    if scalp_cap is None or scalp_cap.type != "MESH" or (sa := scalp_cap.data.attributes.get("scalp_alpha")) is None:
        return
    n_v = len(scalp_cap.data.vertices)
    buf = np.empty(n_v, dtype=np.float32); sa.data.foreach_get("value", buf)
    co = np.empty(n_v * 3, dtype=np.float32); scalp_cap.data.vertices.foreach_get("co", co); co = co.reshape(n_v, 3)
    bm = bmesh.new(); bm.from_mesh(scalp_cap.data)
    fb_co = np.array([v.co[:] for v in bm.verts if any(e.is_boundary for e in v.link_edges) and v.co.y < -0.040], dtype=np.float32)
    bm.free()
    if len(fb_co):
        d_front = np.linalg.norm(co[:, None, :] - fb_co[None, :, :], axis=2).min(axis=1)
        tf = np.clip((d_front - 0.014) / 0.014, 0.0, 1.0); s_f = tf * tf * (3.0 - 2.0 * tf)
        ty = np.clip((co[:, 1] - (-0.040)) / 0.016, 0.0, 1.0); w_y = 1.0 - ty * ty * (3.0 - 2.0 * ty)
        buf = np.minimum(buf, (1.0 - w_y * (1.0 - s_f)).astype(np.float32))
    buf[co[:, 1] > 0.0] = 1.0
    sa.data.foreach_set("value", buf); scalp_cap.data.update()


def patch_hair_and_skin_materials(hero: dict[str, Any]) -> dict[str, int]:
    """Patch 5 HUANG curve mats, jeans crotch floor, feathered scalp cap, pore skin, matte lips, eye cornea/AO & hair radius."""
    st = {"hair": 0, "facial_hair": 0, "scalp": 0, "skin": 0, "lips": 0, "eyes": 0, "jeans": 0, "hair_rad_scaled": 0}
    body, eyes, scalp_cap = hero.get("body"), hero.get("eyes"), hero.get("scalp_cap")
    hair, babyhair, brows, lashes, stubble = (hero.get(k) for k in ("hair", "babyhair", "brows", "lashes", "stubble"))
    baby_mats = {m for m in ([bpy.data.materials.get("Mat_Goyal_BabyHair_Espresso")] + (list(babyhair.data.materials) if babyhair and getattr(babyhair, "data", None) else [])) if m}
    head_mats = [bpy.data.materials.get(n) for n in _HAIR_HEAD_MATS] + [m for ob in (hair, babyhair) if ob and getattr(ob, "data", None) for m in ob.data.materials]
    for mat in {m for m in head_mats if m and m.use_nodes and m.node_tree}:
        is_bh = ("baby" in mat.name.lower()) or (mat in baby_mats)
        st["hair"] += _patch_hair_mat(mat, is_facial=False, bypass_fade=False, is_babyhair=is_bh)
    face_mats = [bpy.data.materials.get(n) for n in _HAIR_FACE_MATS] + [m for ob in (brows, lashes, stubble) if ob and getattr(ob, "data", None) for m in ob.data.materials]
    for mat in {m for m in face_mats if m and m.use_nodes and m.node_tree}:
        low = mat.name.lower()
        st["facial_hair"] += _patch_hair_mat(mat, is_facial=True, bypass_fade=("lash" in low or "brow" in low), is_brow=("brow" in low), is_lash=("lash" in low))
    if _refine_hair_radius(hair, 0.94): st["hair_rad_scaled"] = 1
    _feather_scalp_cap_front(scalp_cap)
    scalp_mats = [bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])
    for mat in {m for m in scalp_mats if m and m.use_nodes and m.node_tree}:
        for nd in mat.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED":
                for k, v in (("Base Color", (0.013, 0.008, 0.005, 1.0)), ("Specular IOR Level", 0.02), ("Coat Weight", 0.0), ("Roughness", 0.98)): set_in(nd, k, v)
                st["scalp"] += 1
    for mat in (body.data.materials if body and body.data else ()):
        if not (mat and mat.use_nodes and mat.node_tree): continue
        low, nt = mat.name.lower(), mat.node_tree
        if "lip" in low:
            for nd in nt.nodes:
                if nd.type == "BSDF_PRINCIPLED":
                    unlink_and_set(nt, nd, "Coat Weight", 0.0); set_in(nd, "Specular IOR Level", 0.18)
                    if not patch_upstream_mr(nd.inputs.get("Roughness"), 0.50, 0.62): set_in(nd, "Roughness", 0.56)
                    st["lips"] += 1
        elif not any(t in low for t in ("nail", "brow", "lash", "eye")) and (".body" in low or ".ear" in low or "skin" in low):
            for nd in list(nt.nodes):
                if nd.type == "BSDF_PRINCIPLED":
                    for k, v in (("IOR", 1.38), ("Specular IOR Level", 0.21), ("Sheen Weight", 0.04), ("Subsurface Weight", 0.18)): set_in(nd, k, v)
                    unlink_and_set(nt, nd, "Subsurface Scale", 0.0040)
                    if not patch_upstream_mr(nd.inputs.get("Roughness"), 0.50, 0.60): set_in(nd, "Roughness", 0.55)
                    wire_neck_shadow_floor(nt, nd, body)
                    st["skin"] += 1
                elif nd.name == "Hero_Skin_Pores": set_in(nd, "Scale", 420.0)
                elif nd.type == "BUMP" and nd.name == "Hero_Bump_Pores": set_in(nd, "Strength", 0.28); set_in(nd, "Distance", 0.00042)
                elif nd.type == "BUMP" and nd.name == "Hero_Bump_Grain": set_in(nd, "Strength", 0.16); set_in(nd, "Distance", 0.00035)
                elif nd.type == "MIX" and nd.name == "Hero_Dermal_Pigment_Mix":
                    if nd.inputs[0].is_linked and (fn := nd.inputs[0].links[0].from_node).type == "MATH":
                        for inp in fn.inputs[:2]:
                            if not inp.is_linked: inp.default_value = 0.22; break
                    elif not nd.inputs[0].is_linked: nd.inputs[0].default_value = 0.22
                elif nd.type == "MATH" and nd.name == "Hero_RootShadow_Fac" and not nd.inputs[1].is_linked:
                    orig = float(mat.get("_v21_rs_orig", nd.inputs[1].default_value))
                    mat["_v21_rs_orig"] = orig
                    nd.inputs[1].default_value = orig * 0.38
                    mat["_v21_rs_soft"] = True
    st["eyes"] = _patch_eye_sclera(eyes)
    st["jeans"] = patch_raw_indigo_jeans(hero)
    return st


def wire_scalp_hole_cutout(scalp_cap: Any, hole_cutter: Any) -> Any:
    """Wire pixel-smooth local-space cylindrical radius alpha cutout (X-Z radial in cutter space) on Mat_Goyal_ScalpCap."""
    mats = [bpy.data.materials.get("Mat_Goyal_ScalpCap")] + (list(scalp_cap.data.materials) if scalp_cap and scalp_cap.data else [])
    mat = next((m for m in mats if m is not None and m.use_nodes and m.node_tree is not None), None)
    if mat is None or hole_cutter is None:
        return None
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None:
        return None
    trans = next((n for n in nt.nodes if n.type == "BSDF_TRANSPARENT"), None) or nt.nodes.new("ShaderNodeBsdfTransparent")
    lp = next((n for n in nt.nodes if n.type == "LIGHT_PATH"), None) or nt.nodes.new("ShaderNodeLightPath")
    for n in [n for n in nt.nodes if n.name.startswith("V21_ScalpCut")]:
        nt.nodes.remove(n)
    tc, sep, comb = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    vlen, mr, gate, gt = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMath")
    mix_g, mix_cut, mix_sh = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    for nm, nd in (("V21_ScalpCutTC", tc), ("V21_ScalpCutSep", sep), ("V21_ScalpCutComb", comb), ("V21_ScalpCutLen", vlen),
                   ("V21_ScalpCutMR", mr), ("V21_ScalpCutGate", gate), ("V21_ScalpCutGT", gt), ("V21_ScalpCutBlend", mix_g),
                   ("V21_ScalpCutMix", mix_cut), ("V21_ScalpCutShadow", mix_sh)):
        nd.name = nm
    tc.object, comb.inputs["Y"].default_value, vlen.operation = hole_cutter, 0.0, "LENGTH"
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.0188, 0.0196
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
    gate.outputs[0].default_value = 0.0
    gt.operation, gt.inputs[1].default_value = "GREATER_THAN", 0.001
    mix_g.data_type, mix_g.clamp_factor, mix_g.clamp_result, mix_g.inputs[2].default_value = "FLOAT", True, True, 1.0
    for lk in list(out.inputs["Surface"].links): nt.links.remove(lk)
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], comb.inputs["X"]), (sep.outputs["Z"], comb.inputs["Z"]),
                 (comb.outputs["Vector"], vlen.inputs[0]), (vlen.outputs["Value"], mr.inputs["Value"]),
                 (gate.outputs[0], gt.inputs[0]), (gt.outputs["Value"], mix_g.inputs[0]), (mr.outputs["Result"], mix_g.inputs[3]),
                 (mix_g.outputs[0], mix_cut.inputs[0]), (trans.outputs["BSDF"], mix_cut.inputs[1]), (bsdf.outputs["BSDF"], mix_cut.inputs[2]),
                 (lp.outputs["Is Shadow Ray"], mix_sh.inputs[0]), (mix_cut.outputs["Shader"], mix_sh.inputs[1]),
                 (trans.outputs["BSDF"], mix_sh.inputs[2]), (mix_sh.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return gate


def build_hole_mats(local_root: Any) -> tuple[Any, Any]:
    """Build local-space bore & skin-rim shaders for the coaxial forehead tunnel."""
    def _mk(name: str, rgba: tuple[float, float, float, float], rgh: float, spec: float, sss: float) -> Any:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bsdf, tc, ns, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = local_root, 340.0, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.06, 0.0003
        for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
            nt.links.new(a, b)
        bsdf.inputs["Base Color"].default_value = rgba
        for k, v in (("Roughness", rgh), ("Specular IOR Level", spec), ("Subsurface Weight", sss), ("Subsurface Scale", 0.008), ("Subsurface Radius", (1.0, 0.36, 0.20))):
            set_in(bsdf, k, v)
        if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        return m
    return (_mk("Mat_V21_HoleBore", (0.008, 0.006, 0.006, 1.0), 0.95, 0.02, 0.0), _mk("Mat_V21_HoleSkinRim", (0.005, 0.004, 0.004, 1.0), 0.96, 0.01, 0.0))


def build_sweat_mat() -> Any:
    """Build crystal-clear sparkling sweat shader (Refr 1.333/0.008 + Gloss 0.018, Fresnel 1.38, grazing-rim shadow caustic)."""
    mat = bpy.data.materials.new("Mat_V21_SweatBead"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, refr, gloss = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfRefraction", "ShaderNodeBsdfGlossy"))
    tr_bf, tr_sh = (nt.nodes.new("ShaderNodeBsdfTransparent") for _ in range(2))
    fres, mr, lw = nt.nodes.new("ShaderNodeFresnel"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeLayerWeight")
    sh_mix, geo, lp = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLightPath")
    mix_f, mix_bf, mix_sh = (nt.nodes.new("ShaderNodeMixShader") for _ in range(3))
    refr.inputs["Color"].default_value, refr.inputs["Roughness"].default_value, refr.inputs["IOR"].default_value = (1.0, 1.0, 1.0, 1.0), 0.008, 1.333
    gloss.inputs["Color"].default_value, gloss.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1.0), 0.018
    fres.inputs["IOR"].default_value = 1.38
    mr.name, mr.clamp = "V21_SweatSpecBoost", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.08, 1.0
    lw.name, lw.inputs["Blend"].default_value = "V21_SweatRimLW", 0.38
    sh_mix.name, sh_mix.data_type, sh_mix.blend_type, sh_mix.clamp_factor, sh_mix.clamp_result = "V21_SweatShadowRimMix", "RGBA", "MIX", True, True
    sh_mix.inputs[6].default_value, sh_mix.inputs[7].default_value = (0.95, 0.94, 0.92, 1.0), (0.55, 0.48, 0.44, 1.0)
    tr_bf.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for a, b in ((fres.outputs[0], mr.inputs["Value"]), (mr.outputs["Result"], mix_f.inputs[0]),
                 (refr.outputs["BSDF"], mix_f.inputs[1]), (gloss.outputs["BSDF"], mix_f.inputs[2]),
                 (geo.outputs["Backfacing"], mix_bf.inputs[0]), (mix_f.outputs["Shader"], mix_bf.inputs[1]), (tr_bf.outputs["BSDF"], mix_bf.inputs[2]),
                 (lw.outputs["Facing"], sh_mix.inputs[0]), (sh_mix.outputs[2], tr_sh.inputs["Color"]),
                 (lp.outputs["Is Shadow Ray"], mix_sh.inputs[0]), (mix_bf.outputs["Shader"], mix_sh.inputs[1]), (tr_sh.outputs["BSDF"], mix_sh.inputs[2]),
                 (mix_sh.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


