"""v21_hero_mat_helpers.py — S3-11 V21 Hero Shader Sub-Patchers (Jeans/Tee/Neck Floors, Hair Root Feather & Sclera AO, <= 350 lines)."""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]


def set_in(nd: Any, nm: str, val: Any) -> None:
    """Set default_value on an unlinked input socket by name (including model-gated sockets)."""
    s = nd.inputs.get(nm) or next((inp for inp in nd.inputs if inp.name == nm), None)
    if s is not None and not s.is_linked:
        s.default_value = val


def unlink_and_set(nt: Any, nd: Any, nm: str, val: Any) -> bool:
    """Unlink any incoming links on socket nm and assign default_value."""
    if (s := nd.inputs.get(nm)) is None:
        return False
    for lk in list(s.links):
        nt.links.remove(lk)
    s.default_value = val
    return True


def patch_upstream_mr(sock: Any, tmin: float, tmax: float, seen: set[int] | None = None) -> int:
    """Patch upstream MAP_RANGE To Min/To Max using stable RNA pointer tracking and skipping Factor sockets."""
    seen = set() if seen is None else seen
    if sock is None or not sock.is_linked:
        return 0
    nd = sock.links[0].from_node
    ptr = int(nd.as_pointer())
    if ptr in seen:
        return 0
    seen.add(ptr)
    if nd.type == "MAP_RANGE":
        nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(tmin), float(tmax)
        return 1
    if nd.type in ("MIX", "MATH"):
        return sum(patch_upstream_mr(inp, tmin, tmax, seen) for inp in nd.inputs if inp.is_linked and inp.name != "Factor")
    return 0


def patch_raw_indigo_jeans(hero: dict[str, Any]) -> int:
    """Fix Mat_Goyal_RawIndigo_Jeans via local AO, lifted denim base, 0.14 cam shadow floor & diagonal twill weave bump."""
    jeans_ob = hero.get("jeans")
    mats = [bpy.data.materials.get("Mat_Goyal_RawIndigo_Jeans")] + (list(jeans_ob.data.materials) if jeans_ob and getattr(jeans_ob, "data", None) else [])
    patched = 0
    for mat in {m for m in mats if m is not None and m.use_nodes and m.node_tree is not None}:
        if "indigo" not in mat.name.lower() and "jeans" not in mat.name.lower():
            continue
        nt, ao_ptrs = mat.node_tree, set()
        for nd in nt.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.inputs[0].is_linked:
                if nd.inputs[0].links[0].from_node.type == "AMBIENT_OCCLUSION" and nd.inputs[6].is_linked:
                    ao_ptrs.add(int(nd.inputs[6].links[0].from_node.as_pointer()))
        for nd in list(nt.nodes):
            if nd.type == "AMBIENT_OCCLUSION":
                nd.only_local, nd.inputs["Distance"].default_value = True, 0.025
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                btype = getattr(nd, "blend_type", "")
                if btype == "MULTIPLY" and (int(nd.as_pointer()) in ao_ptrs or nd.name == "Mix.009") and not nd.inputs[7].is_linked:
                    nd.inputs[7].default_value = (0.68, 0.68, 0.68, 1.0)
                elif btype == "MIX" and (not nd.inputs[6].is_linked) and (not nd.inputs[7].is_linked):
                    nd.inputs[6].default_value = (0.032, 0.044, 0.068, 1.0)
            elif nd.type == "BSDF_PRINCIPLED":
                if not patch_upstream_mr(nd.inputs.get("Roughness"), 0.80, 0.88):
                    set_in(nd, "Roughness", 0.84)
                set_in(nd, "Specular IOR Level", 0.22)
                set_in(nd, "Sheen Weight", 0.35)
                unlink_and_set(nt, nd, "Emission Color", (0.048, 0.066, 0.098, 1.0))
                if (em_s := nd.inputs.get("Emission Strength")) is not None:
                    if (m_sc := nt.nodes.get("V21_JeansShadowFloor_Scale")) is not None:
                        m_sc.inputs[1].default_value = 0.14
                        if not em_s.is_linked:
                            nt.links.new(m_sc.outputs["Value"], em_s)
                    else:
                        for lk in list(em_s.links):
                            nt.links.remove(lk)
                        lp, m_sc = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
                        lp.name, m_sc.name, m_sc.operation, m_sc.inputs[1].default_value = "V21_JeansShadowFloor_LP", "V21_JeansShadowFloor_Scale", "MULTIPLY", 0.14
                        nt.links.new(lp.outputs["Is Camera Ray"], m_sc.inputs[0])
                        nt.links.new(m_sc.outputs["Value"], em_s)
                norm_s = nd.inputs.get("Normal")
                cur_s = norm_s
                while cur_s is not None and cur_s.is_linked and cur_s.links[0].from_node.name.startswith("V21_DenimTwill_"):
                    cur_s = cur_s.links[0].from_node.inputs.get("Normal")
                prev_norm = cur_s.links[0].from_socket if (cur_s is not None and cur_s.is_linked) else None
                for old in [n for n in nt.nodes if n.name.startswith("V21_DenimTwill_")]:
                    nt.nodes.remove(old)
                if norm_s is not None:
                    for lk in list(norm_s.links):
                        nt.links.remove(lk)
                    tc, wv, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeBump")
                    tc.name, wv.name, bmp.name = "V21_DenimTwill_TC", "V21_DenimTwill_Wave", "V21_DenimTwill_Bump"
                    if (tc_obj := jeans_ob or hero.get("rig") or hero.get("body")) is not None:
                        tc.object = tc_obj
                    wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
                    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 110.0, 1.6, 3.0
                    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.20, 0.0008
                    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
                    nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
                    if prev_norm is not None:
                        nt.links.new(prev_norm, bmp.inputs["Normal"])
                    nt.links.new(bmp.outputs["Normal"], norm_s)
                patched += 1
    return patched


def wire_tee_shadow_floor(nt: Any, bsdf: Any) -> None:
    """Wire camera-ray shadow floor on white undershirt to prevent crushed black collar pocket shadows."""
    for old in [n for n in nt.nodes if n.name.startswith("V21_TeeShadowFloor")]:
        nt.nodes.remove(old)
    unlink_and_set(nt, bsdf, "Emission Color", (0.24, 0.24, 0.22, 1.0))
    if (em_s := bsdf.inputs.get("Emission Strength")) is not None:
        for lk in list(em_s.links):
            nt.links.remove(lk)
        lp, m_sc = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath")
        lp.name, m_sc.name, m_sc.operation, m_sc.inputs[1].default_value = "V21_TeeShadowFloor_LP", "V21_TeeShadowFloor_Scale", "MULTIPLY", 0.08
        nt.links.new(lp.outputs["Is Camera Ray"], m_sc.inputs[0])
        nt.links.new(m_sc.outputs["Value"], em_s)


def wire_neck_shadow_floor(nt: Any, bsdf: Any, body_obj: Any) -> None:
    """Wire local-space camera-ray neck/chest shadow floor strictly below chin (Z smoothstep 1.54 -> 1.46, zero face bleed)."""
    for old in [n for n in nt.nodes if n.name.startswith("V21_NeckFloor")]:
        nt.nodes.remove(old)
    unlink_and_set(nt, bsdf, "Emission Color", (0.26, 0.14, 0.09, 1.0))
    if (em_s := bsdf.inputs.get("Emission Strength")) is None:
        return
    for lk in list(em_s.links):
        nt.links.remove(lk)
    tc, sep, mr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
    inv, lp = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeLightPath")
    m_cam, m_sc = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    for nm, nd in (("V21_NeckFloor_TC", tc), ("V21_NeckFloor_Sep", sep), ("V21_NeckFloor_MR", mr),
                   ("V21_NeckFloor_Inv", inv), ("V21_NeckFloor_LP", lp), ("V21_NeckFloor_Cam", m_cam), ("V21_NeckFloor_Scale", m_sc)):
        nd.name = nm
    tc.object = body_obj
    mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 1.46, 1.54
    inv.operation, inv.use_clamp, inv.inputs[0].default_value = "SUBTRACT", True, 1.0
    m_cam.operation, m_sc.operation, m_sc.inputs[1].default_value = "MULTIPLY", "MULTIPLY", 0.045
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Z"], mr.inputs["Value"]),
                 (mr.outputs["Result"], inv.inputs[1]), (lp.outputs["Is Camera Ray"], m_cam.inputs[0]),
                 (inv.outputs["Value"], m_cam.inputs[1]), (m_cam.outputs["Value"], m_sc.inputs[0]), (m_sc.outputs["Value"], em_s)):
        nt.links.new(a, b)


def wire_hair_root_feather(nt: Any, shader_src: Any) -> None:
    """Splice HairInfo.Intercept SMOOTHSTEP root dissolve (0.01..0.11 -> 0.0..1.0) on Mat_Goyal_Hair_Espresso."""
    mr = nt.nodes.get("V21_HairRootFeather_MR")
    if nt.nodes.get("V21_HairRootFeather_Mix") is not None and mr is not None:
        mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.01, 0.11
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
        return
    hinfo = next((n for n in nt.nodes if n.type == "HAIR_INFO"), None)
    if hinfo is None:
        hinfo = nt.nodes.new("ShaderNodeHairInfo"); hinfo.name = "V21_HairRootFeather_Info"
    mr, tr, mix_r = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mr.name, tr.name, mix_r.name = "V21_HairRootFeather_MR", "V21_HairRootFeather_Tr", "V21_HairRootFeather_Mix"
    mr.interpolation_type, mr.clamp, tr.inputs["Color"].default_value = "SMOOTHSTEP", True, (1.0, 1.0, 1.0, 1.0)
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.01, 0.11
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
    dsts = [lk.to_socket for lk in list(shader_src.links)]
    for lk in list(shader_src.links): nt.links.remove(lk)
    for a, b in ((hinfo.outputs["Intercept"], mr.inputs["Value"]), (mr.outputs["Result"], mix_r.inputs[0]),
                 (tr.outputs["BSDF"], mix_r.inputs[1]), (shader_src, mix_r.inputs[2])):
        nt.links.new(a, b)
    for ds in dsts: nt.links.new(mix_r.outputs["Shader"], ds)


def wire_sclera_ao(nt: Any, dst_sock: Any, src_sock: Any = None, base_rgba: tuple[float, float, float, float] = (0.66, 0.62, 0.58, 1.0)) -> None:
    """Multiply orbital Ambient Occlusion (distance=0.036, mapped 0.32..1.0) onto sclera base color."""
    for nm in ("V21_ScleraAO", "V21_ScleraAO_MR", "V21_ScleraAO_Mul"):
        if (old := nt.nodes.get(nm)) is not None: nt.nodes.remove(old)
    ao, mr, mul = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMix")
    ao.name, mr.name, mul.name = "V21_ScleraAO", "V21_ScleraAO_MR", "V21_ScleraAO_Mul"
    ao.samples, ao.only_local, ao.inside, ao.inputs["Distance"].default_value = 8, False, False, 0.036
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.0, 1.0
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.32, 1.0
    mul.data_type, mul.blend_type, mul.clamp_factor, mul.clamp_result, mul.inputs[0].default_value = "RGBA", "MULTIPLY", True, True, 1.0
    for lk in list(dst_sock.links): nt.links.remove(lk)
    if src_sock is not None: nt.links.new(src_sock, mul.inputs[6])
    else: mul.inputs[6].default_value = base_rgba
    for a, b in ((ao.outputs["AO"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[7]), (mul.outputs[2], dst_sock)):
        nt.links.new(a, b)


def patch_eye_sclera(eyes: Any) -> int:
    """Patch sclera (0.66,0.62,0.58), orbital AO (0.32), 0.33 jet-black abyss pupil bypass, warm hazel-amber irises, cornea (0.06/0.005) & 0.78 limbal ring."""
    patched, sclera_rgba = 0, (0.66, 0.62, 0.58, 1.0)
    mats = list(eyes.data.materials) if (eyes and getattr(eyes, "data", None)) else []
    for mat in {m for m in mats if m and m.use_nodes and m.node_tree}:
        for nd in mat.node_tree.nodes:
            if nd.type != "GROUP": continue
            ew = nd.inputs.get("EyeWhiteColor")
            if ew is not None and not ew.is_linked: ew.default_value = sclera_rgba; patched += 1
            for nm, val in (
                ("PupilSize", 0.33),
                ("PupilColor", (0.0, 0.0, 0.0, 1.0)),
                ("IrisMajorColor", (0.135, 0.068, 0.016, 1.0)),
                ("IrisMinorColor", (0.042, 0.019, 0.005, 1.0)),
                ("IrisSection4Color", (0.004, 0.003, 0.003, 1.0)),
            ):
                set_in(nd, nm, val)
            ao_wired = False
            if nd.node_tree is not None:
                if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
                gnt = nd.node_tree
                for old in [n for n in gnt.nodes if n.name.startswith("V21_JetBlackPupil_")]:
                    gnt.nodes.remove(old)
                for gn in gnt.nodes:
                    if gn.type == "BSDF_PRINCIPLED":
                        unlink_and_set(gnt, gn, "Specular IOR Level", 0.02)
                        set_in(gn, "Coat Weight", 0.0)
                        set_in(gn, "Emission Strength", 0.002)
                p_math, ib, lmix = gnt.nodes.get("Math"), gnt.nodes.get("Principled BSDF"), gnt.nodes.get("Hero_Cornea_LMix")
                if p_math is not None and ib is not None and lmix is not None:
                    blk, pmix = gnt.nodes.new("ShaderNodeBsdfDiffuse"), gnt.nodes.new("ShaderNodeMixShader")
                    blk.name, pmix.name = "V21_JetBlackPupil_BSDF", "V21_JetBlackPupil_Mix"
                    blk.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
                    for lk in list(lmix.inputs[2].links):
                        gnt.links.remove(lk)
                    for a, b in (
                        (p_math.outputs["Value"], pmix.inputs[0]),
                        (ib.outputs["BSDF"], pmix.inputs[1]),
                        (blk.outputs["BSDF"], pmix.inputs[2]),
                        (pmix.outputs["Shader"], lmix.inputs[2]),
                    ):
                        gnt.links.new(a, b)
                if (lw := gnt.nodes.get("Hero_Cornea_LW")) is not None:
                    set_in(lw, "Blend", 0.06)
                if (gl := gnt.nodes.get("Hero_Cornea_Gl")) is not None:
                    set_in(gl, "Color", (1.0, 1.0, 1.0, 1.0))
                    set_in(gl, "Roughness", 0.005)
                if (lm := gnt.nodes.get("Hero_Iris_Limbal_Mix")) is not None: patch_upstream_mr(lm.inputs[0], 0.0, 0.78)
                sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
                if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None:
                    wire_sclera_ao(gnt, c2, sc.outputs[2], sclera_rgba); ao_wired = True
            if (not ao_wired) and ew is not None and (not ew.is_linked or ew.links[0].from_node.name == "V21_ScleraAO_Mul"):
                wire_sclera_ao(mat.node_tree, ew, None, sclera_rgba)
    return patched
