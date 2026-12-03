"""
hg_vest_mats.py — Tactical vest carrier detail materials (MOLLE, stitch, ripstop, Velcro, foam)
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import bpy


def _vest_mix_rgba(
    nt: Any,
    fac_sock: Any,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    blend_type: str = "MIX",
    fac_val: float = 0.5,
) -> Any:
    """Blender 5.3 safe RGBA ShaderNodeMix (`inputs[0]=Fac`, `[6]=A`, `[7]=B`, `outputs[2]=Result`)."""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.clamp_factor = True
    mix.clamp_result = True
    mix.inputs[0].default_value = float(fac_val)
    mix.inputs[6].default_value = col_a
    mix.inputs[7].default_value = col_b
    if fac_sock is not None:
        nt.links.new(fac_sock, mix.inputs[0])
    return mix


def _get_vest_detail_materials(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """
    Build or retrieve local-space PBR tactical detail materials for the Stage 2 vest carrier,
    MOLLE webbing, Velcro chest patch, lock-stitching, and Kevlar sheet perimeter binding frames.
    """
    out_mats: dict[str, bpy.types.Material] = {}

    # 1. Heavy Matte-Black Ribbed Cordura Binding Collar (Layer 1 rim)
    m_bind = mats.get("vest_binding_black") or bpy.data.materials.get("Mat_Vest_Cordura_Binding")
    if m_bind is None:
        m_bind = bpy.data.materials.new("Mat_Vest_Cordura_Binding")
        m_bind.use_nodes = True
        nt = m_bind.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Z"
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = 140.0
        w.inputs["Distortion"].default_value = 0.15
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])

        mix_c = _vest_mix_rgba(nt, w.outputs["Fac"], (0.011, 0.013, 0.017, 1.0), (0.028, 0.032, 0.040, 1.0))
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.05
        mr_ao = nt.nodes.new("ShaderNodeMapRange")
        mr_ao.clamp = True
        mr_ao.inputs["To Min"].default_value = 0.65
        mr_ao.inputs["To Max"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])
        mix_ao = _vest_mix_rgba(nt, None, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), blend_type="MULTIPLY", fac_val=0.35)
        nt.links.new(mix_c.outputs[2], mix_ao.inputs[6])
        nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.34
        bump.inputs["Distance"].default_value = 0.0005
        nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.70
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.26
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.08
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["binding_black"] = m_bind

    # 2. Raised Matte-Black Mil-Spec MOLLE Webbing Straps (slight tonal separation over Cordura shell)
    m_molle = mats.get("vest_molle_black") or bpy.data.materials.get("Mat_Vest_MOLLE_Webbing")
    if m_molle is None:
        m_molle = bpy.data.materials.new("Mat_Vest_MOLLE_Webbing")
        m_molle.use_nodes = True
        nt = m_molle.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Y"
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = 165.0
        w.inputs["Distortion"].default_value = 0.18
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])

        mix_c = _vest_mix_rgba(nt, w.outputs["Fac"], (0.020, 0.023, 0.030, 1.0), (0.046, 0.050, 0.060, 1.0))
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.035
        mr_ao = nt.nodes.new("ShaderNodeMapRange")
        mr_ao.clamp = True
        mr_ao.inputs["To Min"].default_value = 0.58
        mr_ao.inputs["To Max"].default_value = 1.0
        nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])
        mix_ao = _vest_mix_rgba(nt, None, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), blend_type="MULTIPLY", fac_val=0.40)
        nt.links.new(mix_c.outputs[2], mix_ao.inputs[6])
        nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.42
        bump.inputs["Distance"].default_value = 0.0005
        nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.65
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.30
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.10
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["molle_black"] = m_molle

    # 3. Dark Velvety Fuzzy Velcro Loop Chest Patch Panel
    m_vel = mats.get("vest_velcro_loop") or bpy.data.materials.get("Mat_Vest_Velcro_Loop")
    if m_vel is None:
        m_vel = bpy.data.materials.new("Mat_Vest_Velcro_Loop")
        m_vel.use_nodes = True
        nt = m_vel.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")

        n_fuzz = nt.nodes.new("ShaderNodeTexNoise")
        n_fuzz.inputs["Scale"].default_value = 640.0
        n_fuzz.inputs["Detail"].default_value = 9.0
        n_fuzz.inputs["Roughness"].default_value = 0.72
        nt.links.new(tc.outputs["Object"], n_fuzz.inputs["Vector"])

        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 880.0
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

        m_h = nt.nodes.new("ShaderNodeMath")
        m_h.operation = "MULTIPLY_ADD"
        m_h.use_clamp = True
        m_h.inputs[1].default_value = 0.55
        nt.links.new(n_fuzz.outputs["Fac"], m_h.inputs[0])
        nt.links.new(vor.outputs["Distance"], m_h.inputs[2])

        mix_c = _vest_mix_rgba(nt, m_h.outputs["Value"], (0.008, 0.010, 0.014, 1.0), (0.020, 0.023, 0.030, 1.0))
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.54
        bump.inputs["Distance"].default_value = 0.0006
        nt.links.new(m_h.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.92
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.14
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.26
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["velcro_loop"] = m_vel

    # 4. Crisp Gunmetal-Charcoal Tactical Lock-Stitch Thread
    m_st = mats.get("vest_stitch_dark") or bpy.data.materials.get("Mat_Vest_Stitch_Thread")
    if m_st is None:
        m_st = bpy.data.materials.new("Mat_Vest_Stitch_Thread")
        m_st.use_nodes = True
        nt = m_st.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.078, 0.085, 0.098, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.34
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["stitch_dark"] = m_st

    # 5. Burnished Dark Bronze-Charcoal Aramid Edge-Sealing Tape (Layers 2-4 Kevlar frames)
    m_kb = mats.get("kevlar_edge_binding") or bpy.data.materials.get("Mat_Kevlar_EdgeBinding")
    if m_kb is None:
        m_kb = bpy.data.materials.new("Mat_Kevlar_EdgeBinding")
        m_kb.use_nodes = True
        nt = m_kb.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Z"
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = 110.0
        w.inputs["Distortion"].default_value = 0.16
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])

        mix_c = _vest_mix_rgba(nt, w.outputs["Fac"], (0.030, 0.022, 0.010, 1.0), (0.072, 0.050, 0.018, 1.0))
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.36
        bump.inputs["Distance"].default_value = 0.0005
        nt.links.new(w.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        bsdf.inputs["Metallic"].default_value = 0.03
        bsdf.inputs["Roughness"].default_value = 0.62
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.28
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.12
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["kevlar_binding"] = m_kb

    # 6. Golden Aramid Perimeter Lock-Stitch Thread (Layers 2-4)
    m_ks = mats.get("kevlar_gold_stitch") or bpy.data.materials.get("Mat_Kevlar_GoldStitch")
    if m_ks is None:
        m_ks = bpy.data.materials.new("Mat_Kevlar_GoldStitch")
        m_ks.use_nodes = True
        nt = m_ks.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.76, 0.49, 0.055, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.05
        bsdf.inputs["Roughness"].default_value = 0.46
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.38
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    out_mats["kevlar_stitch"] = m_ks

    return out_mats


