"""nuke_mat_vfx.py — V5 Oppenheimer Fireball, Solar Star, Cherenkov X-Ray & Atmospheric Shaders (<= 295 lines)."""
from __future__ import annotations

from typing import Any


def wire(links: Any, v: Any, inp: Any) -> None:
    if isinstance(v, (int, float)):
        inp.default_value = float(v)
    elif isinstance(v, tuple):
        inp.default_value = v
    elif v is not None:
        links.new(v, inp)

def link_all(links: Any, *pairs: tuple[Any, Any]) -> None:
    for src, dst in pairs:
        links.new(src, dst)

def mix(nodes: Any, links: Any, dtype: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    """Blender 5.3 safe ShaderNodeMix (FLOAT [2],[3]->[0]; RGBA [6],[7]->[2])."""
    m = nodes.new("ShaderNodeMix")
    m.data_type = dtype
    if dtype == "RGBA":
        m.blend_type = blend
    i0, i1, out_i = (6, 7, 2) if dtype == "RGBA" else (2, 3, 0)
    wire(links, fac, m.inputs[0]); wire(links, a, m.inputs[i0]); wire(links, b, m.inputs[i1])
    return m.outputs[out_i]

def math_op(nodes: Any, links: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    n = nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    wire(links, a, n.inputs[0]); wire(links, b, n.inputs[1]); wire(links, c, n.inputs[2])
    return n.outputs["Value"]

def map_range(nodes: Any, links: Any, src: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    links.new(src, mr.inputs["Value"])
    return mr.outputs["Result"]

def noise(nodes: Any, links: Any, vec: Any, scale: float, detail: float = 8.0, rough: float = 0.5, dist: float = 0.0, out_name: str = "Fac") -> Any:
    n = nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
    n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = rough, dist
    links.new(vec, n.inputs["Vector"])
    return n.outputs[out_name]

def voronoi(nodes: Any, links: Any, vec: Any, scale: float, feature: str = "F1", out_name: str = "Distance") -> Any:
    v = nodes.new("ShaderNodeTexVoronoi")
    v.feature, v.inputs["Scale"].default_value = feature, scale
    links.new(vec, v.inputs["Vector"])
    return v.outputs[out_name]

def ramp(nodes: Any, links: Any, fac: Any, stops: list[tuple[float, tuple[float, float, float, float]]]) -> Any:
    r = nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0]
    el[1].position, el[1].color = stops[-1]
    for p, col in stops[1:-1]:
        el.new(p).color = col
    links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]

def bump(nodes: Any, links: Any, height: Any, strength: float, dist: float = 0.0012, normal: Any = None) -> Any:
    b = nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, dist
    links.new(height, b.inputs["Height"])
    if normal is not None:
        links.new(normal, b.inputs["Normal"])
    return b.outputs["Normal"]

def val(nodes: Any, name: str, default: float) -> Any:
    v = nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = name, default
    return v.outputs[0]

def shadow_bypass(nodes: Any, links: Any, sh_sock: Any, trans: Any, lp: Any, out: Any, fac: Any = None) -> None:
    m = nodes.new("ShaderNodeMixShader")
    link_all(links, (lp.outputs["Is Shadow Ray"] if fac is None else fac, m.inputs["Fac"]),
             (sh_sock, m.inputs[1]), (trans.outputs["BSDF"], m.inputs[2]), (m.outputs["Shader"], out.inputs["Surface"]))

def new_mat(name: str, surface: bool = True) -> tuple[Any, Any, Any, Any, Any]:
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

def _distort_vec(nodes: Any, links: Any, vec: Any, scale: float, strength: float) -> Any:
    """Zero-centered 3D vector warp so Voronoi fissures curve organically without polygon edges."""
    n_col = noise(nodes, links, vec, scale, detail=6.0, rough=0.58, out_name="Color")
    sub, sc, add = (nodes.new("ShaderNodeVectorMath") for _ in range(3))
    sub.operation, sub.inputs[1].default_value = "SUBTRACT", (0.5, 0.5, 0.5)
    sc.operation, sc.inputs["Scale"].default_value, add.operation = "SCALE", strength, "ADD"
    link_all(links, (n_col, sub.inputs[0]), (sub.outputs["Vector"], sc.inputs[0]), (vec, add.inputs[0]), (sc.outputs["Vector"], add.inputs[1]))
    return add.outputs["Vector"]

def _wire_additive_emissive(nodes: Any, links: Any, col: Any, em_s: Any, trans: Any, lp: Any, out: Any) -> None:
    emis, add_sh = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeAddShader")
    link_all(links, (col, emis.inputs["Color"]), (em_s, emis.inputs["Strength"]),
             (trans.outputs["BSDF"], add_sh.inputs[0]), (emis.outputs["Emission"], add_sh.inputs[1]))
    shadow_bypass(nodes, links, add_sh.outputs["Shader"], trans, lp, out)

def _cam_front(nodes: Any, links: Any, lp: Any, geom: Any) -> Any:
    return math_op(nodes, links, "MULTIPLY", lp.outputs["Is Camera Ray"], math_op(nodes, links, "SUBTRACT", 1.0, geom.outputs["Backfacing"]))

def emissive_shell_mat(
    name: str, core_rgb: tuple[float, float, float], rim_rgb: tuple[float, float, float],
    strength: float = 16.0, fresnel_pow: float = 2.6, noise_scale: float = 0.0,
    rim_floor: float = 0.08, distort: float = 0.6,
) -> Any:
    """Open translucent additive plasma/shockwave/filament shader with Shadow-Ray bypass."""
    mat, nodes, links, out, _ = new_mat(name, surface=False)
    lp, geom = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeNewGeometry")
    lw, trans = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeBsdfTransparent")
    lw.inputs["Blend"].default_value = 0.42
    pw = math_op(nodes, links, "POWER", lw.outputs["Facing"], fresnel_pow, clamp=True)
    col = mix(nodes, links, "RGBA", pw, (*core_rgb, 1.0), (*rim_rgb, 1.0))
    final_s = math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "MULTIPLY_ADD", pw, 1.0 - rim_floor, rim_floor), val(nodes, "GlowStrength", strength))
    if noise_scale > 0.0:
        vec = nodes.new("ShaderNodeTexCoord").outputs["Object"]
        final_s = math_op(nodes, links, "MULTIPLY", final_s, map_range(nodes, links, noise(nodes, links, vec, noise_scale, 9.0, 0.65, distort), 0.28, 0.78, 0.0, 1.0))
    _wire_additive_emissive(nodes, links, col, math_op(nodes, links, "MULTIPLY", final_s, _cam_front(nodes, links, lp, geom)), trans, lp, out)
    return mat

def _build_boiling_fire_mat(
    name: str, n_scale: float, v_scale: float, peak_em: float, bump_str: float, bump_dist: float, soot_cut: float = 0.42,
) -> Any:
    """Oppenheimer/Trinity boiling nuclear fireball shader — deep volcanic smoke billows + AgX molten amber-gold fire."""
    mat, nodes, links, _, bsdf = new_mat(name)
    vec, lw = nodes.new("ShaderNodeTexCoord").outputs["Object"], nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    w_vec = _distort_vec(nodes, links, vec, n_scale * 0.52, 0.42)
    n_mac = noise(nodes, links, w_vec, n_scale * 0.56, detail=12.0, rough=0.72, dist=1.7)
    n_mid = noise(nodes, links, w_vec, n_scale * 1.45, detail=14.0, rough=0.74, dist=2.0)
    n_fine = noise(nodes, links, vec, v_scale * 1.35, detail=10.0, rough=0.68, dist=0.9)
    billow = mix(nodes, links, "FLOAT", 0.40, map_range(nodes, links, n_mac, 0.24, 0.78, 0.0, 1.0), map_range(nodes, links, n_mid, 0.26, 0.76, 0.0, 1.0))
    billow = mix(nodes, links, "FLOAT", 0.22, billow, map_range(nodes, links, n_fine, 0.25, 0.75, 0.0, 1.0))
    limb = math_op(nodes, links, "MULTIPLY_ADD", lw.outputs["Facing"], -0.38, 1.08, clamp=True)
    heat = math_op(nodes, links, "MULTIPLY", billow, limb, clamp=True)
    col = ramp(nodes, links, heat, [
        (0.00, (0.008, 0.005, 0.004, 1.0)), (soot_cut, (0.032, 0.012, 0.005, 1.0)), (0.54, (0.55, 0.065, 0.004, 1.0)),
        (0.68, (1.0, 0.36, 0.008, 1.0)), (0.82, (1.0, 0.68, 0.035, 1.0)), (0.95, (1.0, 0.94, 0.58, 1.0)),
    ])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.97, 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.03
    em_s = math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "POWER", map_range(nodes, links, heat, soot_cut, 0.96, 0.0, 1.0), 2.15, clamp=True), peak_em)
    h_b = mix(nodes, links, "FLOAT", 0.45, n_mac, n_mid)
    link_all(links, (col, bsdf.inputs["Base Color"]), (col, bsdf.inputs["Emission Color"]),
             (em_s, bsdf.inputs["Emission Strength"]), (bump(nodes, links, h_b, bump_str, bump_dist), bsdf.inputs["Normal"]))
    return mat

def _build_fireball_core_mat() -> Any:
    """Incandescent turbulent white-gold-orange inner plasma core with organic convection billows."""
    mat, nodes, links, _, bsdf = new_mat("Mat_Fireball_Core")
    vec, lw = nodes.new("ShaderNodeTexCoord").outputs["Object"], nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    w_vec = _distort_vec(nodes, links, vec, 2.2, 0.34)
    n_c = noise(nodes, links, w_vec, 3.6, detail=12.0, rough=0.70, dist=1.8)
    n_f = noise(nodes, links, vec, 7.5, detail=10.0, rough=0.65, dist=1.2)
    cell = mix(nodes, links, "FLOAT", 0.32, map_range(nodes, links, n_c, 0.24, 0.78, 0.0, 1.0), map_range(nodes, links, n_f, 0.25, 0.75, 0.0, 1.0))
    heat = math_op(nodes, links, "MULTIPLY", cell, math_op(nodes, links, "MULTIPLY_ADD", lw.outputs["Facing"], -0.28, 1.08, clamp=True), clamp=True)
    col = ramp(nodes, links, heat, [(0.14, (0.78, 0.07, 0.005, 1.0)), (0.42, (1.0, 0.32, 0.012, 1.0)), (0.70, (1.0, 0.74, 0.10, 1.0)), (0.90, (1.0, 0.98, 0.84, 1.0))])
    bsdf.inputs["Roughness"].default_value = 0.88
    em_s = map_range(nodes, links, math_op(nodes, links, "POWER", heat, 1.45, clamp=True), 0.0, 1.0, 3.2, 24.0)
    link_all(links, (col, bsdf.inputs["Base Color"]), (col, bsdf.inputs["Emission Color"]),
             (em_s, bsdf.inputs["Emission Strength"]), (bump(nodes, links, n_c, 0.38, 0.025), bsdf.inputs["Normal"]))
    return mat

def _build_fireball_halo_mat(name: str, strength: float, n_scale: float) -> Any:
    """Feathered transparent orange-gold additive Fresnel heat-haze halo (NEVER an opaque peach fuzzball)."""
    mat, nodes, links, out, _ = new_mat(name, surface=False)
    lp, geom = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeNewGeometry")
    lw, vec, trans = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeTexCoord").outputs["Object"], nodes.new("ShaderNodeBsdfTransparent")
    lw.inputs["Blend"].default_value = 0.40
    edge = math_op(nodes, links, "POWER", math_op(nodes, links, "SUBTRACT", 1.0, lw.outputs["Facing"]), 2.6, clamp=True)
    wisp = map_range(nodes, links, noise(nodes, links, vec, n_scale, 9.0, 0.65, 1.2), 0.28, 0.82, 0.06, 1.0)
    col = mix(nodes, links, "RGBA", wisp, (0.95, 0.24, 0.015, 1.0), (1.0, 0.68, 0.14, 1.0))
    em_s = math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "MULTIPLY", edge, wisp), math_op(nodes, links, "MULTIPLY", val(nodes, "GlowStrength", strength), _cam_front(nodes, links, lp, geom)))
    _wire_additive_emissive(nodes, links, col, em_s, trans, lp, out)
    return mat

def _build_fusion_star_mat() -> Any:
    """Boiling 100M-deg organic solar plasma star: deep cobalt turbulence -> electric cyan flares -> white-hot core."""
    mat, nodes, links, _, bsdf = new_mat("Mat_Fusion_Star")
    vec, lw = nodes.new("ShaderNodeTexCoord").outputs["Object"], nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    w_vec = _distort_vec(nodes, links, vec, 2.8, 0.36)
    n_mac = noise(nodes, links, w_vec, 3.6, detail=14.0, rough=0.68, dist=2.2)
    n_fin = noise(nodes, links, w_vec, 10.5, detail=12.0, rough=0.64, dist=1.3)
    limb = math_op(nodes, links, "MULTIPLY_ADD", lw.outputs["Facing"], -0.42, 1.12, clamp=True)
    gran = math_op(nodes, links, "MULTIPLY", mix(nodes, links, "FLOAT", 0.35, map_range(nodes, links, n_mac, 0.24, 0.78, 0.0, 1.0), map_range(nodes, links, n_fin, 0.26, 0.76, 0.0, 1.0)), limb, clamp=True)
    col = ramp(nodes, links, gran, [(0.00, (0.015, 0.12, 0.78, 1.0)), (0.34, (0.04, 0.36, 0.98, 1.0)), (0.64, (0.36, 0.86, 1.0, 1.0)), (0.86, (1.0, 0.98, 0.94, 1.0))])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.55, 0.0
    em_s = map_range(nodes, links, math_op(nodes, links, "POWER", gran, 1.55, clamp=True), 0.0, 1.0, 4.5, 26.0)
    link_all(links, (col, bsdf.inputs["Base Color"]), (col, bsdf.inputs["Emission Color"]),
             (em_s, bsdf.inputs["Emission Strength"]), (bump(nodes, links, mix(nodes, links, "FLOAT", 0.4, n_mac, n_fin), 0.35, 0.016), bsdf.inputs["Normal"]))
    return mat

def _build_xray_mat(name: str, strength: float, fres_pow: float, n_scale: float, rim_floor: float) -> Any:
    """High-energy electric-violet/cyan-white Cherenkov optical plasma streaks & shock rings."""
    mat, nodes, links, out, _ = new_mat(name, surface=False)
    lp, geom = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeNewGeometry")
    lw, vec, trans = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeTexCoord").outputs["Object"], nodes.new("ShaderNodeBsdfTransparent")
    lw.inputs["Blend"].default_value = 0.42
    pw = math_op(nodes, links, "POWER", lw.outputs["Facing"], fres_pow, clamp=True)
    n_br = map_range(nodes, links, noise(nodes, links, vec, n_scale, 10.0, 0.62, 1.2), 0.26, 0.76, 0.25, 1.0)
    col = ramp(nodes, links, math_op(nodes, links, "MULTIPLY_ADD", pw, 0.75, 0.25, clamp=True),
               [(0.10, (0.36, 0.06, 1.0, 1.0)), (0.55, (0.62, 0.36, 1.0, 1.0)), (0.90, (0.82, 0.96, 1.0, 1.0))])
    em_s = math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "MULTIPLY_ADD", pw, 1.0 - rim_floor, rim_floor), n_br),
                   math_op(nodes, links, "MULTIPLY", val(nodes, "GlowStrength", strength), _cam_front(nodes, links, lp, geom)))
    _wire_additive_emissive(nodes, links, col, em_s, trans, lp, out)
    return mat

def _build_wispy_vapor_mat(
    name: str, col_a: tuple[float, float, float], col_b: tuple[float, float, float],
    n_scale: float, edge_pow: float, max_alpha: float, em_str: float,
) -> Any:
    """Delicate wispy feathered vapor/dust ring (`Noise * (1 - Facing)^p * Transparent` + Shadow-Ray bypass)."""
    mat, nodes, links, out, bsdf = new_mat(name)
    vec, lw = nodes.new("ShaderNodeTexCoord").outputs["Object"], nodes.new("ShaderNodeLayerWeight")
    lp, trans, mix_a = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeMixShader")
    lw.inputs["Blend"].default_value = 0.45
    wisp = map_range(nodes, links, noise(nodes, links, vec, n_scale, detail=10.0, rough=0.68, dist=0.8), 0.32, 0.76, 0.0, 1.0)
    col = mix(nodes, links, "RGBA", wisp, (*col_a, 1.0), (*col_b, 1.0))
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Emission Strength"].default_value = 0.90, em_str
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.25
    alpha = math_op(nodes, links, "MULTIPLY", math_op(nodes, links, "MULTIPLY", wisp, math_op(nodes, links, "POWER", math_op(nodes, links, "SUBTRACT", 1.0, lw.outputs["Facing"]), edge_pow, clamp=True)), max_alpha, clamp=True)
    link_all(links, (col, bsdf.inputs["Base Color"]), (col, bsdf.inputs["Emission Color"]),
             (alpha, mix_a.inputs["Fac"]), (trans.outputs["BSDF"], mix_a.inputs[1]), (bsdf.outputs["BSDF"], mix_a.inputs[2]))
    shadow_bypass(nodes, links, mix_a.outputs["Shader"], trans, lp, out)
    return mat

def _build_cloud_vol_mat() -> Any:
    """Bright sunlit crisp white high-altitude cirrus/stratus volume (density <= 0.08, zero grey mud)."""
    mat, nodes, links, out, _ = new_mat("Mat_Sky_Cloud", surface=False)
    vol, vec = nodes.new("ShaderNodeVolumePrincipled"), nodes.new("ShaderNodeTexCoord").outputs["Object"]
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (1.0, 0.99, 0.96, 1.0), 0.65
    vol.inputs["Emission Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    sc_v, v_len = nodes.new("ShaderNodeVectorMath"), nodes.new("ShaderNodeVectorMath")
    sc_v.operation, v_len.operation, sc_v.inputs[1].default_value = "MULTIPLY", "LENGTH", (0.50, 0.68, 0.84)
    link_all(links, (vec, sc_v.inputs[0]), (sc_v.outputs["Vector"], v_len.inputs[0]))
    rad_f = map_range(nodes, links, v_len.outputs["Value"], 0.38, 1.18, 1.0, 0.0)
    dens = math_op(nodes, links, "MULTIPLY", map_range(nodes, links, noise(nodes, links, vec, 2.1, 10.0, 0.62, 0.45), 0.42, 0.80, 0.0, 0.08), rad_f)
    link_all(links, (dens, vol.inputs["Density"]), (math_op(nodes, links, "MULTIPLY", dens, 0.40), vol.inputs["Emission Strength"]), (vol.outputs["Volume"], out.inputs["Volume"]))
    return mat

def _build_shrapnel_hot_mat() -> Any:
    """Incandescent molten amber-white sheared steel rim shader (assigned strictly to beveled shard fracture rims)."""
    mat, nodes, links, _, bsdf = new_mat("Mat_Shrapnel_Hot")
    vec = nodes.new("ShaderNodeTexCoord").outputs["Object"]
    n_p = map_range(nodes, links, noise(nodes, links, vec, 28.0, 8.0, 0.65), 0.25, 0.78, 0.35, 1.0)
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = (0.12, 0.05, 0.02, 1.0), 0.75, 0.35
    col = ramp(nodes, links, n_p, [(0.15, (0.75, 0.08, 0.004, 1.0)), (0.55, (1.0, 0.42, 0.015, 1.0)), (0.88, (1.0, 0.90, 0.46, 1.0))])
    link_all(links, (col, bsdf.inputs["Emission Color"]), (math_op(nodes, links, "MULTIPLY", n_p, 16.0), bsdf.inputs["Emission Strength"]), (bump(nodes, links, n_p, 0.14, 0.0018), bsdf.inputs["Normal"]))
    return mat

def build_vfx_materials() -> dict[str, Any]:
    """Return all V5.2 Oppenheimer fireball, fusion star, Cherenkov X-ray, vapor & blast VFX shaders."""
    return {
        "shockwave_cyan": emissive_shell_mat("Mat_Cyan_Shockwave", (0.0, 0.16, 0.34), (0.04, 0.90, 1.0), 16.0, 3.4, noise_scale=10.0, rim_floor=0.02),
        "xray_violet": _build_xray_mat("Mat_Violet_XRay", strength=28.0, fres_pow=2.4, n_scale=12.0, rim_floor=0.18),
        "xray_beam": _build_xray_mat("Mat_XRay_Beam", strength=44.0, fres_pow=1.8, n_scale=16.0, rim_floor=0.45),
        "orange_debris": _build_boiling_fire_mat("Mat_Orange_Debris", 3.2, 5.4, peak_em=24.0, bump_str=0.62, bump_dist=0.032, soot_cut=0.40),
        "energy_ring": emissive_shell_mat("Mat_Energy_Ring", (1.0, 0.80, 0.18), (1.0, 0.36, 0.02), 18.0, 1.8, noise_scale=8.0, rim_floor=0.18),
        "fusion_star": _build_fusion_star_mat(),
        "star_filament": emissive_shell_mat("Mat_Star_Filament", (0.14, 0.80, 1.0), (1.0, 0.92, 0.70), 20.0, 2.0, noise_scale=9.0, rim_floor=0.18, distort=1.2),
        "fireball": _build_fireball_core_mat(),
        "fireball_billow": _build_boiling_fire_mat("Mat_Fireball_Billow", 2.4, 4.4, peak_em=32.0, bump_str=0.72, bump_dist=0.048, soot_cut=0.42),
        "fireball_halo": _build_fireball_halo_mat("Mat_Fireball_Halo", strength=2.6, n_scale=3.0),
        "fireball_vol": _build_fireball_halo_mat("Mat_Fireball_Volume", strength=3.4, n_scale=4.2),
        "plasma_arc": emissive_shell_mat("Mat_Plasma_Arc", (0.94, 0.99, 1.0), (0.28, 0.76, 1.0), 30.0, 1.6, noise_scale=14.0, rim_floor=0.34, distort=1.5),
        "shrapnel_hot": _build_shrapnel_hot_mat(),
        "wind_streak": emissive_shell_mat("Mat_Wind_Streak", (0.95, 0.98, 1.0), (0.75, 0.88, 1.0), 2.5, 1.5, rim_floor=0.04),
        "cloud": _build_cloud_vol_mat(),
        "wilson_ring": _build_wispy_vapor_mat("Mat_Wilson_Cloud", (0.96, 0.97, 0.98), (1.0, 0.99, 0.97), 5.5, 1.6, 0.72, 0.28),
        "dust_ring": _build_wispy_vapor_mat("Mat_Dust_Ring", (0.58, 0.39, 0.24), (0.84, 0.71, 0.54), 4.8, 1.7, 0.68, 0.14),
    }
