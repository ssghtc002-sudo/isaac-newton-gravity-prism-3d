"""nuke_materials.py — V4 Hollywood/Animagraffs Blender 5.3 PBR, Volumetric & Plasma Shaders (<= 345 lines)."""
from __future__ import annotations

from typing import Any
import cc0_assets as cc0
import nuke_contract as C


def _wire(links: Any, val: Any, inp: Any) -> None:
    if isinstance(val, (int, float)):
        inp.default_value = float(val)
    elif isinstance(val, tuple):
        inp.default_value = val
    elif val is not None:
        links.new(val, inp)

def _mix(nodes: Any, links: Any, dtype: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    """Blender 5.3 safe ShaderNodeMix (FLOAT [2],[3]->[0]; RGBA [6],[7]->[2])."""
    m = nodes.new("ShaderNodeMix")
    m.data_type = dtype
    if dtype == "RGBA":
        m.blend_type = blend
    i0, i1, out_i = (6, 7, 2) if dtype == "RGBA" else (2, 3, 0)
    _wire(links, fac, m.inputs[0]); _wire(links, a, m.inputs[i0]); _wire(links, b, m.inputs[i1])
    return m.outputs[out_i]

def _math(nodes: Any, links: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    n = nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    _wire(links, a, n.inputs[0]); _wire(links, b, n.inputs[1]); _wire(links, c, n.inputs[2])
    return n.outputs["Value"]

def _map(nodes: Any, links: Any, src: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    links.new(src, mr.inputs["Value"])
    return mr.outputs["Result"]

def _noise(nodes: Any, links: Any, vec: Any, scale: float, detail: float = 8.0, rough: float = 0.5, dist: float = 0.0) -> Any:
    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
    n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = rough, dist
    links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]

def _ramp(nodes: Any, links: Any, fac: Any, stops: list[tuple[float, tuple[float, float, float, float]]]) -> Any:
    r = nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0]
    el[1].position, el[1].color = stops[-1]
    for p, col in stops[1:-1]:
        el.new(p).color = col
    links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]

def _bump(nodes: Any, links: Any, height: Any, strength: float, dist: float = 0.0012, normal: Any = None) -> Any:
    b = nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, dist
    links.new(height, b.inputs["Height"])
    if normal is not None:
        links.new(normal, b.inputs["Normal"])
    return b.outputs["Normal"]

def _val(nodes: Any, name: str, default: float) -> Any:
    v = nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = name, default
    return v.outputs[0]

def _shadow_bypass(nodes: Any, links: Any, sh_sock: Any, trans: Any, lp: Any, out: Any, fac: Any = None) -> None:
    m = nodes.new("ShaderNodeMixShader")
    links.new(lp.outputs["Is Shadow Ray"] if fac is None else fac, m.inputs["Fac"])
    links.new(sh_sock, m.inputs[1]); links.new(trans.outputs["BSDF"], m.inputs[2]); links.new(m.outputs["Shader"], out.inputs["Surface"])

def _new_mat(name: str, surface: bool = True) -> tuple[Any, Any, Any, Any, Any]:
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled") if surface else None
    if bsdf is not None:
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nodes, links, out, bsdf

def _metal_mat(name: str, color: tuple[float, float, float], metallic: float = 0.94, rough: float = 0.22,
               coat: float = 0.12, bump_scale: float = 180.0, bump_str: float = 0.04, aniso: float = 0.0) -> Any:
    mat, nodes, links, _, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if aniso > 0.0 and "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    if bump_str > 0.0:
        tc = nodes.new("ShaderNodeTexCoord")
        links.new(_bump(nodes, links, _noise(nodes, links, tc.outputs["Object"], bump_scale, 7.0), bump_str), bsdf.inputs["Normal"])
    return mat

def _build_simple_glow(name: str, rgb: tuple[float, float, float], strength: float,
                       metallic: float = 0.25, rough: float = 0.24, coat: float = 0.45) -> Any:
    mat = _metal_mat(name, rgb, metallic=metallic, rough=rough, coat=coat, bump_str=0.0)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    links.new(_val(nodes, "GlowStrength", strength), bsdf.inputs["Emission Strength"])
    return mat

def _emissive_shell_mat(name: str, core_rgb: tuple[float, float, float], rim_rgb: tuple[float, float, float],
                        strength: float = 16.0, fresnel_pow: float = 2.6, noise_scale: float = 0.0, rim_floor: float = 0.12) -> Any:
    """Open translucent additive plasma/X-ray/filament shader with Shadow-Ray bypass."""
    mat, nodes, links, out, _ = _new_mat(name, surface=False)
    lp, geom = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeNewGeometry")
    lw, trans = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeBsdfTransparent")
    lw.inputs["Blend"].default_value = 0.42
    pw = _math(nodes, links, "POWER", lw.outputs["Facing"], fresnel_pow, clamp=True)
    col = _mix(nodes, links, "RGBA", pw, (*core_rgb, 1.0), (*rim_rgb, 1.0))
    cam_front = _math(nodes, links, "MULTIPLY", lp.outputs["Is Camera Ray"], _math(nodes, links, "SUBTRACT", 1.0, geom.outputs["Backfacing"]))
    final_s = _math(nodes, links, "MULTIPLY", _math(nodes, links, "MULTIPLY_ADD", pw, 1.0 - rim_floor, rim_floor), _val(nodes, "GlowStrength", strength))
    if noise_scale > 0.0:
        tc = nodes.new("ShaderNodeTexCoord")
        final_s = _math(nodes, links, "MULTIPLY", final_s, _noise(nodes, links, tc.outputs["Object"], noise_scale, 7.0))
    emis, add_sh = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeAddShader")
    links.new(col, emis.inputs["Color"]); links.new(_math(nodes, links, "MULTIPLY", final_s, cam_front), emis.inputs["Strength"])
    links.new(trans.outputs["BSDF"], add_sh.inputs[0]); links.new(emis.outputs["Emission"], add_sh.inputs[1])
    _shadow_bypass(nodes, links, add_sh.outputs["Shader"], trans, lp, out)
    return mat

def _build_casing_pbr() -> Any:
    """Weathered matte slate-olive military paint with Pointiness silver edge-chipping & anisotropic grime."""
    mat, nodes, links, _, bsdf = _new_mat("Mat_Bomb_Casing")
    geom, tc = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeTexCoord")
    n_grime = _noise(nodes, links, tc.outputs["Object"], 9.0, 8.0)
    n_chip = _noise(nodes, links, tc.outputs["Object"], 24.0, 9.0)
    n_micro = _noise(nodes, links, tc.outputs["Object"], 280.0, 8.0)
    edge_raw = _map(nodes, links, geom.outputs["Pointiness"], 0.505, 0.585, 0.0, 1.0)
    edge_fac = _map(nodes, links, _math(nodes, links, "MULTIPLY", edge_raw, n_chip), 0.14, 0.58, 0.0, 1.0)
    paint = _mix(nodes, links, "RGBA", n_grime, (0.068, 0.086, 0.072, 1.0), (0.125, 0.155, 0.130, 1.0))
    links.new(_mix(nodes, links, "RGBA", edge_fac, paint, (0.68, 0.72, 0.76, 1.0)), bsdf.inputs["Base Color"])
    links.new(_mix(nodes, links, "FLOAT", edge_fac, 0.45, 0.92), bsdf.inputs["Metallic"])
    links.new(_mix(nodes, links, "FLOAT", edge_fac, _mix(nodes, links, "FLOAT", n_grime, 0.34, 0.44), 0.24), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.14, 0.28
    links.new(_bump(nodes, links, n_micro, 0.048, 0.0011), bsdf.inputs["Normal"])
    return mat

def _build_desert_pbr() -> Any:
    """High-contrast multi-scale desert canyon & mesa shader (sandstone_cracks + terracotta strata)."""
    try:
        maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_desert"], res="2k")
        mat = cc0.build_pbr_material("Mat_Desert_Floor", maps, scale=18.0, box_projection=True, roughness_mult=1.15)
    except Exception:  # noqa: BLE001
        mat = _metal_mat("Mat_Desert_Floor", (0.48, 0.32, 0.20), metallic=0.0, rough=0.90, coat=0.0, bump_scale=38.0, bump_str=0.28)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf, tc = next(n for n in nodes if n.type == "BSDF_PRINCIPLED"), nodes.new("ShaderNodeTexCoord")
    n_can = _noise(nodes, links, tc.outputs["Object"], 0.015, 10.0, 0.68, 0.35)
    blend_f = _mix(nodes, links, "FLOAT", 0.35, n_can, _noise(nodes, links, tc.outputs["Object"], 0.065, 8.0, 0.60))
    strata = _ramp(nodes, links, blend_f, [(0.24, (0.11, 0.042, 0.022, 1.0)), (0.46, (0.34, 0.125, 0.046, 1.0)), (0.78, (0.64, 0.46, 0.29, 1.0))])
    if bsdf.inputs["Base Color"].is_linked:
        ov = _mix(nodes, links, "RGBA", 0.70, bsdf.inputs["Base Color"].links[0].from_socket, strata, blend="OVERLAY")
        links.new(_mix(nodes, links, "RGBA", 0.52, ov, strata, blend="MULTIPLY"), bsdf.inputs["Base Color"])
    else:
        links.new(strata, bsdf.inputs["Base Color"])
    links.new(_mix(nodes, links, "FLOAT", blend_f, 0.96, 0.80), bsdf.inputs["Roughness"])
    orig_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    links.new(_bump(nodes, links, blend_f, 0.32, 0.24, normal=orig_n), bsdf.inputs["Normal"])
    return mat

def _build_cloud_vol_mat() -> Any:
    """REAL Cycles Principled Volume 3D scattering cumulus cloud with organic radial edge dissolution."""
    mat, nodes, links, out, _ = _new_mat("Mat_Sky_Cloud", surface=False)
    vol, tc = nodes.new("ShaderNodeVolumePrincipled"), nodes.new("ShaderNodeTexCoord")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.98, 0.96, 0.92, 1.0), 0.55
    sc_v, v_len = nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeVectorMath")
    sc_v.operation, v_len.operation, sc_v.inputs[1].default_value = "MULTIPLY", "LENGTH", (0.48, 0.68, 0.82)
    links.new(tc.outputs["Object"], sc_v.inputs[0]); links.new(sc_v.outputs["Vector"], v_len.inputs[0])
    rad_f = _map(nodes, links, v_len.outputs["Value"], 0.44, 1.24, 1.0, 0.0)
    ns_d = _map(nodes, links, _noise(nodes, links, tc.outputs["Object"], 1.65, 8.0, 0.62), 0.30, 0.72, 0.0, 0.42)
    links.new(_math(nodes, links, "MULTIPLY", ns_d, rad_f), vol.inputs["Density"])
    links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_fireball_vol_mat() -> Any:
    """REAL Trinity/Oppenheimer 3D Principled Volume boiling blackbody plasma/smoke mantle."""
    mat, nodes, links, out, _ = _new_mat("Mat_Fireball_Volume", surface=False)
    vol, tc = nodes.new("ShaderNodeVolumePrincipled"), nodes.new("ShaderNodeTexCoord")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.22, 0.08, 0.04, 1.0), 0.35
    v_len = nodes.new("ShaderNodeVectorMath")
    v_len.operation = "LENGTH"
    links.new(tc.outputs["Object"], v_len.inputs[0])
    rad_f = _map(nodes, links, v_len.outputs["Value"], 0.42, 1.02, 1.0, 0.0)
    n_den = _noise(nodes, links, tc.outputs["Object"], 3.2, 10.0, 0.68, 0.45)
    n_cell = _noise(nodes, links, tc.outputs["Object"], 2.4, 9.0, 0.62, 0.35)
    links.new(_math(nodes, links, "MULTIPLY", _map(nodes, links, n_den, 0.25, 0.78, 0.35, 2.8), rad_f), vol.inputs["Density"])
    em_col = _ramp(nodes, links, n_cell, [(0.26, (0.95, 0.14, 0.01, 1.0)), (0.56, (1.0, 0.48, 0.04, 1.0)), (0.84, (1.0, 0.94, 0.72, 1.0))])
    links.new(em_col, vol.inputs["Emission Color"])
    links.new(_math(nodes, links, "MULTIPLY", _map(nodes, links, n_cell, 0.28, 0.86, 0.6, 20.0), rad_f), vol.inputs["Emission Strength"])
    links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_fireball_core_mat() -> Any:
    """Incandescent glowing white-gold core (Mat_Fireball_Core)."""
    mat, nodes, links, out, _ = _new_mat("Mat_Fireball_Core", surface=False)
    emis, tc, lw = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    heat = _math(nodes, links, "MULTIPLY_ADD", _noise(nodes, links, tc.outputs["Object"], 3.6, 10.0, 0.65), 0.58, _math(nodes, links, "SUBTRACT", 1.0, lw.outputs["Facing"]))
    col = _ramp(nodes, links, heat, [(0.26, (0.95, 0.20, 0.02, 1.0)), (0.56, (1.0, 0.62, 0.10, 1.0)), (0.88, (1.0, 0.96, 0.78, 1.0))])
    links.new(col, emis.inputs["Color"]); emis.inputs["Strength"].default_value = 16.5; links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat

def _build_plutonium_xray_mat(local_root: Any = None) -> Any:
    """Machined champagne-silver plutonium pit with local-space Fresnel X-Ray & HeatGlow."""
    mat, nodes, links, out, bsdf = _new_mat("Mat_Plutonium_Pit")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Emission Color"].default_value = (0.76, 0.79, 0.84, 1.0), (1.0, 0.76, 0.28, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.96, 0.17
    links.new(_val(nodes, "HeatGlow", 0.0), bsdf.inputs["Emission Strength"])
    tc, lw = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeLayerWeight")
    if local_root is not None:
        tc.object = local_root
    lw.inputs["Blend"].default_value = 0.35
    lp, geom = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeNewGeometry")
    pw = _math(nodes, links, "POWER", lw.outputs["Facing"], 3.2, clamp=True)
    m_s = _math(nodes, links, "MULTIPLY", _math(nodes, links, "MULTIPLY", pw, _math(nodes, links, "SUBTRACT", 1.0, geom.outputs["Backfacing"])), 5.5)
    xr_em, trans, xr_add = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeAddShader")
    xr_em.inputs["Color"].default_value = (0.30, 0.86, 1.0, 1.0)
    links.new(m_s, xr_em.inputs["Strength"]); links.new(trans.outputs["BSDF"], xr_add.inputs[0]); links.new(xr_em.outputs["Emission"], xr_add.inputs[1])
    xr_fac, mix_xr = _val(nodes, "XRayFactor", 0.0), nodes.new("ShaderNodeMixShader")
    links.new(xr_fac, mix_xr.inputs["Fac"]); links.new(bsdf.outputs["BSDF"], mix_xr.inputs[1]); links.new(xr_add.outputs["Shader"], mix_xr.inputs[2])
    _shadow_bypass(nodes, links, mix_xr.outputs["Shader"], trans, lp, out, fac=_math(nodes, links, "MULTIPLY", lp.outputs["Is Shadow Ray"], xr_fac))
    return mat

def _build_wilson_mat(tint: tuple[float, float, float], alpha: float = 0.88) -> Any:
    mat, nodes, links, out, bsdf = _new_mat("Mat_Wilson_Cloud")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*tint, 1.0), 0.88
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*tint, 1.0), 0.45
    lw, trans, lp, mix_a = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader")
    lw.inputs["Blend"].default_value = 0.48
    links.new(_math(nodes, links, "MULTIPLY", _math(nodes, links, "SUBTRACT", 1.0, lw.outputs["Facing"]), alpha), mix_a.inputs["Fac"])
    links.new(trans.outputs["BSDF"], mix_a.inputs[1]); links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    _shadow_bypass(nodes, links, mix_a.outputs["Shader"], trans, lp, out)
    return mat

def _build_explosive_mat(name: str, rgb: tuple[float, float, float], em_rgb: tuple[float, float, float], rough: float, b_scale: float) -> Any:
    mat = _metal_mat(name, rgb, metallic=0.04, rough=rough, coat=0.08, bump_scale=b_scale, bump_str=0.14)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*em_rgb, 1.0)
    links.new(_val(nodes, "DetonateGlow", 0.0), bsdf.inputs["Emission Strength"])
    return mat

def _build_pcb_mat() -> Any:
    """Dark emerald avionics PCB with metallic gold trace grid."""
    mat, nodes, links, _, bsdf = _new_mat("Mat_Avionics_PCB")
    tc, br = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value, br.inputs["Mortar Size"].default_value, br.inputs["Mortar Smooth"].default_value = 26.0, 0.065, 0.04
    links.new(tc.outputs["Object"], br.inputs["Vector"])
    links.new(_mix(nodes, links, "RGBA", br.outputs["Fac"], (0.02, 0.18, 0.08, 1.0), (0.92, 0.74, 0.24, 1.0)), bsdf.inputs["Base Color"])
    links.new(_mix(nodes, links, "FLOAT", br.outputs["Fac"], 0.06, 0.96), bsdf.inputs["Metallic"])
    links.new(_mix(nodes, links, "FLOAT", br.outputs["Fac"], 0.36, 0.18), bsdf.inputs["Roughness"])
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
    links.new(_bump(nodes, links, br.outputs["Fac"], 0.06, 0.0008), bsdf.inputs["Normal"])
    return mat

def _build_cable_mat() -> Any:
    """Ribbed matte charcoal rubber cable jacket."""
    mat, nodes, links, _, bsdf = _new_mat("Mat_Cable_Jacket")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = (0.05, 0.055, 0.06, 1.0), 0.0, 0.68
    tc, wv = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "Z", 36.0
    links.new(tc.outputs["Object"], wv.inputs["Vector"]); links.new(_bump(nodes, links, wv.outputs["Fac"], 0.18, 0.0014), bsdf.inputs["Normal"])
    return mat

def _build_radiation_foam_mat() -> Any:
    """Translucent micro-cellular amber-cyan dielectric foam with Shadow-Ray bypass."""
    mat, nodes, links, out, bsdf = _new_mat("Mat_Radiation_Foam")
    tc, vor = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 95.0; links.new(tc.outputs["Object"], vor.inputs["Vector"])
    ns = _noise(nodes, links, tc.outputs["Object"], 14.0, 6.0)
    links.new(_mix(nodes, links, "RGBA", ns, (0.82, 0.56, 0.18, 1.0), (0.16, 0.74, 0.88, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.36, 0.02
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (0.38, 0.72, 0.84, 1.0), 0.35
    links.new(_bump(nodes, links, vor.outputs["Distance"], 0.24, 0.0015), bsdf.inputs["Normal"])
    trans, lp, mix_a = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader")
    mix_a.inputs["Fac"].default_value = 0.52; links.new(trans.outputs["BSDF"], mix_a.inputs[1]); links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    _shadow_bypass(nodes, links, mix_a.outputs["Shader"], trans, lp, out)
    return mat

def build_all_materials(local_root: Any = None) -> dict[str, Any]:
    """Build and return the complete V4 material registry for `how-nuke-works`."""
    return {
        "casing": _build_casing_pbr(),
        "cutaway_edge": _metal_mat("Mat_Cutaway_Edge", (0.78, 0.81, 0.85), metallic=0.96, rough=0.18, coat=0.15),
        "hardware": _metal_mat("Mat_Steel_Hardware", (0.24, 0.26, 0.29), metallic=0.95, rough=0.24),
        "brass": _metal_mat("Mat_Champagne_Brass", (0.95, 0.76, 0.42), metallic=1.0, rough=0.14),
        "copper": _metal_mat("Mat_Copper_Wire", (0.88, 0.42, 0.20), metallic=1.0, rough=0.16),
        "tungsten": _metal_mat("Mat_Tungsten_Tamper", (0.16, 0.18, 0.21), metallic=0.96, rough=0.20),
        "hohlraum": _metal_mat("Mat_Hohlraum_Gold", (0.82, 0.60, 0.22), metallic=1.0, rough=0.09, coat=0.20),
        "stage2_casing": _metal_mat("Mat_Stage2_Pusher", (0.20, 0.24, 0.30), metallic=0.92, rough=0.22, coat=0.18),
        "hazard_yellow": _metal_mat("Mat_Hazard_Yellow", (0.86, 0.62, 0.06), metallic=0.18, rough=0.32, coat=0.28, bump_str=0.02),
        "stencil_white": _metal_mat("Mat_Stencil_White", (0.92, 0.90, 0.84), metallic=0.0, rough=0.52, coat=0.0, bump_str=0.01),
        "explosive": _build_explosive_mat("Mat_Explosive_Lens", (0.46, 0.30, 0.10), (1.0, 0.56, 0.10), 0.56, 420.0),
        "explosive_inner": _build_explosive_mat("Mat_Explosive_Inner", (0.72, 0.54, 0.24), (1.0, 0.66, 0.18), 0.48, 340.0),
        "avionics_pcb": _build_pcb_mat(),
        "cable_jacket": _build_cable_mat(),
        "titanium_rib": _metal_mat("Mat_Titanium_Rib", (0.46, 0.49, 0.54), metallic=0.96, rough=0.22, coat=0.12, aniso=0.38),
        "cobalt_chamber": _metal_mat("Mat_Cobalt_Chamber", (0.015, 0.028, 0.055), metallic=0.65, rough=0.32, coat=0.08, bump_str=0.02),
        "radiation_foam": _build_radiation_foam_mat(),
        "plutonium": _build_plutonium_xray_mat(local_root),
        "initiator": _build_simple_glow("Mat_Initiator", (0.20, 0.90, 1.0), 1.5, metallic=0.6, rough=0.16),
        "altimeter_red": _build_simple_glow("Mat_Altimeter_Red", (1.0, 0.08, 0.04), 1.2, metallic=0.1, rough=0.15),
        "seam_glow": _build_simple_glow("Mat_Seam_Glow", (1.0, 0.84, 0.42), 0.0, metallic=0.2, rough=0.18),
        "fusion_fuel": _build_simple_glow("Mat_Fusion_Fuel", (0.14, 0.84, 0.96), 2.8, metallic=0.10, rough=0.14),
        "spark_plug": _build_simple_glow("Mat_Spark_Plug", (1.0, 0.72, 0.26), 1.6, metallic=0.85, rough=0.15),
        "proton": _build_simple_glow("Mat_Nucleon_Proton", (0.95, 0.08, 0.04), 3.5, metallic=0.62, rough=0.14, coat=0.75),
        "neutron_nuc": _build_simple_glow("Mat_Nucleon_Neutron", (0.24, 0.62, 1.0), 2.5, metallic=0.78, rough=0.14, coat=0.75),
        "neutron_fast": _build_simple_glow("Mat_Neutron_Fast", (0.12, 0.94, 1.0), 34.0, metallic=0.0, rough=0.08),
        "daughter": _build_simple_glow("Mat_Daughter_Frac", (1.0, 0.56, 0.08), 22.0, metallic=0.15, rough=0.14),
        "hydrogen": _build_simple_glow("Mat_Hydrogen_Atom", (0.14, 0.68, 1.0), 18.0, metallic=0.10, rough=0.12),
        "shockwave_cyan": _emissive_shell_mat("Mat_Cyan_Shockwave", (0.0, 0.14, 0.28), (0.02, 0.88, 1.0), 15.0, 3.2, rim_floor=0.02),
        "xray_violet": _emissive_shell_mat("Mat_Violet_XRay", (0.38, 0.04, 1.0), (0.86, 0.42, 1.0), 11.5, 2.2, rim_floor=0.10),
        "orange_debris": _emissive_shell_mat("Mat_Orange_Debris", (1.0, 0.36, 0.03), (0.95, 0.10, 0.01), 13.0, 1.8, noise_scale=8.0, rim_floor=0.22),
        "energy_ring": _emissive_shell_mat("Mat_Energy_Ring", (1.0, 0.78, 0.16), (1.0, 0.36, 0.02), 18.0, 1.6, rim_floor=0.25),
        "fusion_star": _emissive_shell_mat("Mat_Fusion_Star", (0.94, 0.98, 1.0), (0.12, 0.62, 1.0), 28.0, 1.7, rim_floor=0.34),
        "star_filament": _emissive_shell_mat("Mat_Star_Filament", (0.72, 0.94, 1.0), (0.08, 0.72, 1.0), 18.0, 1.5, noise_scale=6.0, rim_floor=0.38),
        "fireball": _build_fireball_core_mat(),
        "fireball_vol": _build_fireball_vol_mat(),
        "wind_streak": _emissive_shell_mat("Mat_Wind_Streak", (0.95, 0.98, 1.0), (0.75, 0.88, 1.0), 2.5, 1.4, rim_floor=0.05),
        "cloud": _build_cloud_vol_mat(),
        "wilson_ring": _build_wilson_mat((0.98, 0.98, 0.96), alpha=0.88),
        "desert": _build_desert_pbr(),
    }
