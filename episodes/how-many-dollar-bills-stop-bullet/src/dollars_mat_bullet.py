"""dollars_mat_bullet.py — Locked GLB Bullet PBR (f<=83) + V6 Scuffed Gilding Copper & Compressed Metallic Lead Core (<= 215 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
import dollars_mat_vfx as MVFX


def make_rifled_copper_mat(maps: dict[str, Path] | None, root: Any, make_pbr_metal: Any) -> bpy.types.Material:
    """LOCKED 10/10 2K satin brushed copper jacket for `Hero_9mm_GLB_Projectile` (f<=83, bit-identical!)."""
    mat = make_pbr_metal("Mat_9mm_CopperJacket", maps, root, 8.0, (0.92, 0.52, 0.26, 1.0), 0.96, 1.0, 0.56)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat
    if bsdf.inputs["Roughness"].is_linked:
        prev_r = bsdf.inputs["Roughness"].links[0].from_socket
        rr = nt.nodes.new("ShaderNodeMapRange")
        rr.clamp, rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = True, 0.15, 0.85
        rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.24, 0.32
        nt.links.new(prev_r, rr.inputs["Value"])
        nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.28

    vec = MVFX.obj_vec(nt, root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    at2, twist = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    at2.operation, twist.operation, twist.inputs[1].default_value = "ARCTAN2", "MULTIPLY_ADD", 68.0
    nt.links.new(sep.outputs["Z"], at2.inputs[0])
    nt.links.new(sep.outputs["Y"], at2.inputs[1])
    nt.links.new(sep.outputs["X"], twist.inputs[0])
    nt.links.new(at2.outputs["Value"], twist.inputs[2])
    m6, sn = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m6.operation, m6.inputs[1].default_value, sn.operation = "MULTIPLY", 6.0, "SINE"
    nt.links.new(twist.outputs["Value"], m6.inputs[0])
    nt.links.new(m6.outputs["Value"], sn.inputs[0])
    land = nt.nodes.new("ShaderNodeMapRange")
    land.clamp, land.inputs["From Min"].default_value, land.inputs["From Max"].default_value = True, 0.52, 0.86
    nt.links.new(sn.outputs["Value"], land.inputs["Value"])

    mp_dr = nt.nodes.new("ShaderNodeMapping")
    mp_dr.inputs["Scale"].default_value = (0.4, 14.0, 14.0)
    nt.links.new(vec, mp_dr.inputs["Vector"])
    ns_dr = nt.nodes.new("ShaderNodeTexNoise")
    ns_dr.inputs["Scale"].default_value, ns_dr.inputs["Detail"].default_value = 32.0, 6.0
    nt.links.new(mp_dr.outputs["Vector"], ns_dr.inputs["Vector"])

    m_aft, m_fwd, m_zone = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMath")
    m_aft.clamp, m_aft.inputs["From Min"].default_value, m_aft.inputs["From Max"].default_value = True, -0.0365, -0.0325
    m_fwd.clamp, m_fwd.inputs["From Min"].default_value, m_fwd.inputs["From Max"].default_value = True, -0.0100, -0.0165
    m_zone.operation = "MULTIPLY"
    for s_s, d_s in ((sep.outputs["X"], m_aft.inputs["Value"]), (sep.outputs["X"], m_fwd.inputs["Value"]), (m_aft.outputs["Result"], m_zone.inputs[0]), (m_fwd.outputs["Result"], m_zone.inputs[1])):
        nt.links.new(s_s, d_s)

    rif_h, dr_s = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    rif_h.operation, dr_s.operation, dr_s.inputs[1].default_value = "MULTIPLY_ADD", "MULTIPLY", 0.35
    nt.links.new(land.outputs["Result"], rif_h.inputs[0])
    nt.links.new(m_zone.outputs["Value"], rif_h.inputs[1])
    nt.links.new(ns_dr.outputs["Fac"], dr_s.inputs[0])
    nt.links.new(dr_s.outputs["Value"], rif_h.inputs[2])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.42, 0.00042
    nt.links.new(rif_h.outputs["Value"], bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    soot_mr = nt.nodes.new("ShaderNodeMapRange")
    soot_mr.interpolation_type, soot_mr.clamp = "SMOOTHSTEP", True
    soot_mr.inputs["From Min"].default_value, soot_mr.inputs["From Max"].default_value = -0.0265, -0.0385
    soot_mr.inputs["To Min"].default_value, soot_mr.inputs["To Max"].default_value = 0.0, 0.52
    nt.links.new(sep.outputs["X"], soot_mr.inputs["Value"])
    if bsdf.inputs["Base Color"].is_linked:
        prev_col = bsdf.inputs["Base Color"].links[0].from_socket
        cm = nt.nodes.new("ShaderNodeMix")
        cm.data_type, cm.clamp_factor, cm.inputs[7].default_value = "RGBA", True, (0.14, 0.082, 0.042, 1.0)
        nt.links.new(soot_mr.outputs["Result"], cm.inputs[0])
        nt.links.new(prev_col, cm.inputs[6])
        nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])
    return mat


def make_peeled_copper_mat(maps: dict[str, Path] | None, root: Any, make_pbr_metal: Any) -> bpy.types.Material:
    """V6 scuffed gilding-metal copper petals (Met=0.96, Rough=0.16..0.26, directional score scratches, warm specular copper)."""
    mat = make_pbr_metal("Mat_9mm_CopperJacket_Peel", maps, root, 10.0, (0.86, 0.42, 0.20, 1.0), 0.96, 1.0, 0.62)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat

    vec = MVFX.obj_vec(nt, root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])

    # High-contrast directional axial ballistic score scratches across peeled petals
    mp_sc = nt.nodes.new("ShaderNodeMapping")
    mp_sc.inputs["Scale"].default_value = (0.7, 26.0, 26.0)
    nt.links.new(vec, mp_sc.inputs["Vector"])
    ns_sc = nt.nodes.new("ShaderNodeTexNoise")
    ns_sc.inputs["Scale"].default_value, ns_sc.inputs["Detail"].default_value = 68.0, 10.0
    ns_sc.inputs["Roughness"].default_value, ns_sc.inputs["Distortion"].default_value = 0.72, 0.35
    nt.links.new(mp_sc.outputs["Vector"], ns_sc.inputs["Vector"])
    sc_mask = nt.nodes.new("ShaderNodeMapRange")
    sc_mask.interpolation_type, sc_mask.clamp = "SMOOTHSTEP", True
    sc_mask.inputs["From Min"].default_value, sc_mask.inputs["From Max"].default_value = 0.30, 0.70
    nt.links.new(ns_sc.outputs["Fac"], sc_mask.inputs["Value"])

    # Crisp metallic Roughness 0.16 (burnished score streaks) .. 0.26 (scuffed gilding metal) — ZERO waxy caramel!
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.clamp, rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = True, 0.0, 1.0
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.26, 0.16
    nt.links.new(sc_mask.outputs["Result"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])

    # Warm specular gilding metal copper (0.86, 0.42, 0.20) with burnished bright highlights & dark soot crevices
    cm_sc = nt.nodes.new("ShaderNodeMix")
    cm_sc.data_type, cm_sc.clamp_factor = "RGBA", True
    cm_sc.inputs[6].default_value = (0.58, 0.26, 0.11, 1.0)
    cm_sc.inputs[7].default_value = (0.94, 0.50, 0.26, 1.0)
    nt.links.new(sc_mask.outputs["Result"], cm_sc.inputs[0])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.only_local, ao.inputs["Distance"].default_value = True, 0.008
    nt.links.new(cm_sc.outputs[2], ao.inputs["Color"])
    ao_r = nt.nodes.new("ShaderNodeMapRange")
    ao_r.clamp, ao_r.inputs["To Min"].default_value, ao_r.inputs["To Max"].default_value = True, 0.46, 1.0
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Value"])
    cm_ao = nt.nodes.new("ShaderNodeMix")
    cm_ao.data_type, cm_ao.blend_type, cm_ao.clamp_factor, cm_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
    nt.links.new(ao.outputs["Color"], cm_ao.inputs[6])
    nt.links.new(ao_r.outputs["Result"], cm_ao.inputs[7])
    nt.links.new(cm_ao.outputs[2], bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.50, 0.00032
    nt.links.new(sc_mask.outputs["Result"], bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_oxidized_lead_mat(root: Any) -> bpy.types.Material:
    """LOCKED 10/10 lead base material for `Hero_9mm_GLB_Projectile` (f<=83, bit-identical!)."""
    mat = bpy.data.materials.new("Mat_9mm_OxidizedLead")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = MVFX.obj_vec(nt, root)
    ns_f = nt.nodes.new("ShaderNodeTexNoise")
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value = 240.0, 10.0
    nt.links.new(vec, ns_f.inputs["Vector"])
    bsdf.inputs["Base Color"].default_value = (0.24, 0.25, 0.27, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.88, 0.42
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.55, 0.00035
    nt.links.new(ns_f.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_scuffed_lead_core_mat(root: Any) -> bpy.types.Material:
    """V6 compressed metallic lead core (Met=0.90, dark lead-oxide crevices, X-graze scratches, Rough=0.26..0.42, Bump=0.75)."""
    mat = bpy.data.materials.new("Mat_9mm_LeadCore_Scuffed")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = MVFX.obj_vec(nt, root)

    # Stretched X-axis directional ballistic graze scratches calibrated to 12mm bullet scale
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 22.0, 22.0)
    nt.links.new(vec, mp.inputs["Vector"])
    ns_g = nt.nodes.new("ShaderNodeTexNoise")
    ns_g.inputs["Scale"].default_value, ns_g.inputs["Detail"].default_value = 65.0, 12.0
    ns_g.inputs["Roughness"].default_value, ns_g.inputs["Distortion"].default_value = 0.74, 0.48
    nt.links.new(mp.outputs["Vector"], ns_g.inputs["Vector"])
    graze = nt.nodes.new("ShaderNodeMapRange")
    graze.interpolation_type, graze.clamp = "SMOOTHSTEP", True
    graze.inputs["From Min"].default_value, graze.inputs["From Max"].default_value = 0.30, 0.70
    nt.links.new(ns_g.outputs["Fac"], graze.inputs["Value"])

    # Fine hammered micro-pitting & oxidized crevices
    ns_h = nt.nodes.new("ShaderNodeTexNoise")
    ns_h.inputs["Scale"].default_value, ns_h.inputs["Detail"].default_value, ns_h.inputs["Roughness"].default_value = 260.0, 12.0, 0.80
    nt.links.new(vec, ns_h.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Smoothness"].default_value = "SMOOTH_F1", 190.0, 0.35
    nt.links.new(vec, vor.inputs["Vector"])

    # High-contrast metallic lead: dark lead-oxide crevices -> mid metallic lead (0.30,0.31,0.34) -> burnished silver scrapes
    cr = nt.nodes.new("ShaderNodeValToRGB")
    el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.14, (0.095, 0.100, 0.112, 1.0)
    el[1].position, el[1].color = 0.88, (0.58, 0.60, 0.64, 1.0)
    e_mid = cr.color_ramp.elements.new(0.54)
    e_mid.color = (0.30, 0.31, 0.34, 1.0)
    nt.links.new(graze.outputs["Result"], cr.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.only_local, ao.inputs["Distance"].default_value = True, 0.010
    nt.links.new(cr.outputs["Color"], ao.inputs["Color"])
    ao_r = nt.nodes.new("ShaderNodeMapRange")
    ao_r.clamp, ao_r.inputs["To Min"].default_value, ao_r.inputs["To Max"].default_value = True, 0.42, 1.0
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Value"])
    cm_ao = nt.nodes.new("ShaderNodeMix")
    cm_ao.data_type, cm_ao.blend_type, cm_ao.clamp_factor, cm_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
    nt.links.new(ao.outputs["Color"], cm_ao.inputs[6])
    nt.links.new(ao_r.outputs["Result"], cm_ao.inputs[7])
    nt.links.new(cm_ao.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.90
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.45

    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.clamp, rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = True, 0.0, 1.0
    rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = 0.42, 0.26
    nt.links.new(graze.outputs["Result"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])

    m1, m2 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m1.operation, m1.inputs[1].default_value = "MULTIPLY_ADD", 0.58
    m2.operation, m2.inputs[1].default_value = "MULTIPLY_ADD", 0.42
    nt.links.new(graze.outputs["Result"], m1.inputs[0])
    nt.links.new(vor.outputs["Distance"], m1.inputs[2])
    nt.links.new(ns_h.outputs["Fac"], m2.inputs[0])
    nt.links.new(m1.outputs["Value"], m2.inputs[2])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.75, 0.00045
    nt.links.new(m2.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat
