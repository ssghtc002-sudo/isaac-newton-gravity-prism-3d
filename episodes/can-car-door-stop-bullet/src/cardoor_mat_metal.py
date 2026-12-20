"""cardoor_mat_metal.py — Specialized Automotive Metals, Embossed Butyl, EPDM Seals & Hammered Lead (<= 240 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
if str(_EP_SRC) not in sys.path:
    sys.path.insert(0, str(_EP_SRC))

import cardoor_mat_vfx as MV  # noqa: E402


def build_oily_cast_iron(name: str, coord_obj: Any) -> Any:
    """Dark oily sand-cast V8 iron (`Base ~0.025`, strong AO crevice oil-grime, micro-pitted cast bump)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Metallic"].default_value = 0.78
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.52
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = coord_obj
    grain, oil, vor = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value, grain.inputs["Roughness"].default_value = 380.0, 12.0, 0.80
    oil.inputs["Scale"].default_value, oil.inputs["Detail"].default_value, oil.inputs["Roughness"].default_value = 18.0, 6.0, 0.65
    vor.feature, vor.inputs["Scale"].default_value = "F1", 480.0
    for nd in (grain, oil, vor):
        nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    pit_h = MV.s_math(nt, "ADD", MV.s_math(nt, "MULTIPLY", grain.outputs["Fac"], 0.60), MV.s_math(nt, "MULTIPLY", vor.outputs["Distance"], 0.40))
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (0.018, 0.020, 0.024, 1.0)
    c_mix.inputs[7].default_value = (0.033, 0.036, 0.042, 1.0)
    nt.links.new(oil.outputs["Fac"], c_mix.inputs[0])
    MV.wire_ao_darken(nt, c_mix.outputs[2], (0.005, 0.005, 0.007, 1.0), 0.14, 1.85, bsdf.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value, r_map.inputs["From Max"].default_value = 0.28, 0.74
    r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = 0.34, 0.58
    nt.links.new(oil.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.62, 0.0022
    nt.links.new(pit_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_heat_cycled_exhaust(name: str, coord_obj: Any) -> Any:
    """Metallic oxidized heat-cycled tubular exhaust steel (`Metallic 0.82, Rough 0.42..0.58`, port heat-tint gradient)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Metallic"].default_value = 0.82
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.32
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = coord_obj
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    scale_n, grain = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    scale_n.inputs["Scale"].default_value, scale_n.inputs["Detail"].default_value, scale_n.inputs["Roughness"].default_value = 210.0, 10.0, 0.78
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value, grain.inputs["Roughness"].default_value = 24.0, 5.0, 0.60
    nt.links.new(tc.outputs["Object"], scale_n.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], grain.inputs["Vector"])
    # Vertical heat-tint gradient: straw/bronze near hot upper cylinder ports (z ~ 1.05) -> charcoal steel at collector (z ~ 0.94)
    z_grad = nt.nodes.new("ShaderNodeMapRange")
    z_grad.clamp = True
    z_grad.inputs["From Min"].default_value, z_grad.inputs["From Max"].default_value = 0.935, 1.065
    nt.links.new(sep.outputs["Z"], z_grad.inputs["Value"])
    h_fac = MV.s_math(nt, "MULTIPLY", z_grad.outputs["Result"], MV.s_math(nt, "ADD", 0.68, MV.s_math(nt, "MULTIPLY", grain.outputs["Fac"], 0.32)))
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (0.072, 0.068, 0.074, 1.0)
    c_mix.inputs[7].default_value = (0.245, 0.155, 0.088, 1.0)
    nt.links.new(h_fac, c_mix.inputs[0])
    MV.wire_ao_darken(nt, c_mix.outputs[2], (0.018, 0.016, 0.016, 1.0), 0.08, 1.8, bsdf.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value, r_map.inputs["From Max"].default_value = 0.25, 0.78
    r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = 0.42, 0.58
    nt.links.new(scale_n.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.32, 0.0010
    nt.links.new(scale_n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_cast_valve_aluminum(
    name: str, coord_obj: Any, base_rgba: tuple[float, float, float, float],
    metallic: float = 0.85, rough_range: tuple[float, float] = (0.29, 0.39),
) -> Any:
    """Die-cast aluminum valve cover / pulley steel (`Metallic 0.85, Rough 0.34`, AO grime in fin valleys)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.38
    tc, nz, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object = coord_obj
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 260.0, 9.0, 0.70
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    val_col = nt.nodes.new("ShaderNodeRGB")
    val_col.outputs[0].default_value = base_rgba
    MV.wire_ao_darken(nt, val_col.outputs[0], (0.018, 0.020, 0.024, 1.0), 0.065, 2.1, bsdf.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp, r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = True, rough_range[0], rough_range[1]
    nt.links.new(nz.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.16, 0.0005
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_bare_steel_gouge(name: str, coord_obj: Any) -> Any:
    """Realistic smeared bare-iron & copper-streak V8 impact crater (`Metallic 0.92, Rough 0.26`, ZERO mirror foil!)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Metallic"].default_value = 0.92
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = coord_obj
    nz, cu_n = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 340.0, 10.0, 0.74
    cu_n.inputs["Scale"].default_value, cu_n.inputs["Detail"].default_value, cu_n.inputs["Roughness"].default_value = 85.0, 6.0, 0.65
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], cu_n.inputs["Vector"])
    mr_cu = nt.nodes.new("ShaderNodeMapRange")
    mr_cu.clamp, mr_cu.inputs["From Min"].default_value, mr_cu.inputs["From Max"].default_value = True, 0.48, 0.76
    mr_cu.inputs["To Min"].default_value, mr_cu.inputs["To Max"].default_value = 0.0, 0.45
    nt.links.new(cu_n.outputs["Fac"], mr_cu.inputs["Value"])
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (0.24, 0.25, 0.28, 1.0)
    c_mix.inputs[7].default_value = (0.46, 0.21, 0.08, 1.0)
    nt.links.new(mr_cu.outputs["Result"], c_mix.inputs[0])
    MV.wire_ao_darken(nt, c_mix.outputs[2], (0.04, 0.04, 0.045, 1.0), 0.015, 1.6, bsdf.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp, r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = True, 0.22, 0.34
    nt.links.new(nz.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.34, 0.0008
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_sheared_bare_steel(name: str, coord_obj: Any) -> Any:
    """Raw bare sheared metallic steel (`BaseColor (0.28,0.29,0.31), Metallic 0.92, Rough 0.28`, ZERO emission)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.28, 0.29, 0.31, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.92, 0.28
    tc, nz, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object = coord_obj
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 320.0, 9.0, 0.72
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.24, 0.0005
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_embossed_butyl_mat(name: str, coord_obj: Any) -> Any:
    """Embossed matte-black automotive tar/butyl acoustic pad (`Base (0.022,0.022,0.025), Rough 0.62`, crosshatch bump)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.022, 0.022, 0.025, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.0, 0.62
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = coord_obj
    w1, w2, nz = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexNoise")
    w1.wave_type, w1.bands_direction, w1.inputs["Scale"].default_value = "BANDS", "Y", 42.0
    w2.wave_type, w2.bands_direction, w2.inputs["Scale"].default_value = "BANDS", "Z", 42.0
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 180.0, 6.0
    for nd in (w1, w2, nz):
        nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    grid = MV.s_math(nt, "MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"])
    h = MV.s_math(nt, "ADD", MV.s_math(nt, "MULTIPLY", grid, 0.65), MV.s_math(nt, "MULTIPLY", nz.outputs["Fac"], 0.35))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.32, 0.0009
    nt.links.new(h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_vdi30_polymer(name: str, coord_obj: Any, base_rgba: tuple[float, float, float, float], rough: float) -> Any:
    """Matte-black VDI-30 polymer bezel / EPDM rubber seal (`IOR 1.49`, fine grain, ZERO gloss glare)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = 0.0, rough, 1.49
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.18
    tc, vor, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeBump")
    tc.object, vor.feature, vor.inputs["Scale"].default_value = coord_obj, "SMOOTH_F1", 320.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.16, 0.0004
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_hammered_coin_lead(name: str, coord_obj: Any) -> Any:
    """Dark hammered metallic lead-gunmetal (`Base (0.12,0.12,0.14), Metallic 0.90, Rough 0.38`, radial hammered bump)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Metallic"].default_value = 0.90
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.35
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = coord_obj
    dent, smear, vor = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
    dent.inputs["Scale"].default_value, dent.inputs["Detail"].default_value, dent.inputs["Roughness"].default_value = 260.0, 12.0, 0.82
    smear.inputs["Scale"].default_value, smear.inputs["Detail"].default_value, smear.inputs["Roughness"].default_value = 65.0, 7.0, 0.68
    vor.feature, vor.inputs["Scale"].default_value = "F1", 340.0
    for nd in (dent, smear, vor):
        nt.links.new(tc.outputs["Object"], nd.inputs["Vector"])
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (0.068, 0.070, 0.080, 1.0)
    c_mix.inputs[7].default_value = (0.132, 0.134, 0.152, 1.0)
    nt.links.new(smear.outputs["Fac"], c_mix.inputs[0])
    MV.wire_ao_darken(nt, c_mix.outputs[2], (0.022, 0.024, 0.028, 1.0), 0.012, 1.7, bsdf.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp, r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = True, 0.32, 0.44
    nt.links.new(dent.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    h = MV.s_math(nt, "ADD", MV.s_math(nt, "MULTIPLY", dent.outputs["Fac"], 0.58), MV.s_math(nt, "MULTIPLY", vor.outputs["Distance"], 0.42))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.72, 0.0012
    nt.links.new(h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
