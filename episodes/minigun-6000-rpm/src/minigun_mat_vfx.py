"""minigun_mat_vfx.py — AgX Molten Muzzle Flame, Mach-Diamond Core, Translucent Chamber Flash,
Molten Bullet Scar & Incandescent White-Gold Sparks for `minigun-6000-rpm` (Blender 5.3.0, <= 160 lines).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def new_mat(name: str, principled: bool = True) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, None, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, vals: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in vals:
        for nm in names:
            if nm in bsdf.inputs: bsdf.inputs[nm].default_value = val; break


def tc_node(nt: Any, obj: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj is not None: tc.object = obj
    return tc


def map_vec(nt: Any, vec: Any, scale: VEC3) -> Any:
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"]); return mp.outputs["Vector"]


def noise_node(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"]); return ns


def math_node(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    if s0 is not None: nt.links.new(s0, m.inputs[0])
    elif v0 is not None: m.inputs[0].default_value = float(v0)
    if s1 is not None: nt.links.new(s1, m.inputs[1])
    elif v1 is not None: m.inputs[1].default_value = float(v1)
    return m.outputs["Value"]


def vmath_node(nt: Any, op: str, s0: Any, s1: Any = None, v1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op; nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif v1 is not None: vm.inputs[1].default_value = v1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else "Vector"]


def mr_node(nt: Any, sock: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(sock, mr.inputs["Value"]); return mr.outputs["Result"]


def mix_f(nt: Any, fac_sock: Any, a: float, b: float) -> Any:
    """Blender 5.3 safe FLOAT `ShaderNodeMix` (`inputs[0],[2],[3] -> outputs[0]`)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "FLOAT"
    mx.inputs[2].default_value, mx.inputs[3].default_value = float(a), float(b)
    nt.links.new(fac_sock, mx.inputs[0]); return mx.outputs[0]


def mix_rgba(nt: Any, fac_sock: Any, a: Any, b: Any) -> Any:
    """Blender 5.3 safe RGBA `ShaderNodeMix` (`inputs[0],[6],[7] -> outputs[2]`)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type = "RGBA", "MIX"; nt.links.new(fac_sock, mx.inputs[0])
    if isinstance(a, tuple): mx.inputs[6].default_value = a
    else: nt.links.new(a, mx.inputs[6])
    if isinstance(b, tuple): mx.inputs[7].default_value = b
    else: nt.links.new(b, mx.inputs[7])
    return mx.outputs[2]


def ramp_node(nt: Any, sock: Any, stops: tuple[tuple[float, RGBA], ...]) -> Any:
    rmp = nt.nodes.new("ShaderNodeValToRGB"); rmp.color_ramp.interpolation = "EASE"; el = rmp.color_ramp.elements
    el[0].position, el[0].color = stops[0]; el[1].position, el[1].color = stops[-1]
    for pos, col in stops[1:-1]: el.new(pos).color = col
    nt.links.new(sock, rmp.inputs[0]); return rmp.outputs["Color"]


def bump_node(nt: Any, h: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0); nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _build_emissive(name: str, c_core: RGBA, c_edge: RGBA, strength: float) -> bpy.types.Material:
    mat, nt, _, out = new_mat(name, principled=False)
    lw, em = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeEmission")
    lw.inputs["Blend"].default_value, em.inputs["Strength"].default_value = 0.38, float(strength)
    nt.links.new(mix_rgba(nt, lw.outputs["Facing"], c_core, c_edge), em.inputs["Color"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_translucent_flame(name: str, blend: float, pw: float, n_sc: float, a_lo: float, a_hi: float,
                             strength: float, c_lo: RGBA, c_hi: RGBA, vec_scale: VEC3 | None = None) -> bpy.types.Material:
    mat, nt, _, out = new_mat(name, principled=False)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = blend
    core = math_node(nt, "POWER", math_node(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=pw, clamp=True)
    vec = tc_node(nt, None).outputs["Object"]
    if vec_scale is not None: vec = map_vec(nt, vec, vec_scale)
    turb = noise_node(nt, vec, n_sc, detail=8.0, rough=0.66, dist=1.35).outputs["Fac"]
    alpha = math_node(nt, "MULTIPLY", core, mr_node(nt, turb, 0.30, 0.80, a_lo, a_hi, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    nt.links.new(mix_rgba(nt, core, c_lo, c_hi), em.inputs["Color"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_molten_gouge(hero_root: Any) -> bpy.types.Material:
    """Localized molten amber-gold bullet scar on dark charcoal AR500 target (controlled glow, ZERO whiteout)."""
    mat, nt, bsdf, _ = new_mat("Mat_M134_Molten_Gouge")
    hv = nt.nodes.new("ShaderNodeValue"); hv.name, hv.label, hv.outputs[0].default_value = "GougeHeat", "GougeHeat", 0.0
    hc = mr_node(nt, hv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    n = noise_node(nt, tc_node(nt, hero_root).outputs["Object"], 72.0, detail=8.0, rough=0.68).outputs["Fac"]
    set_bsdf(bsdf, ((("Base Color",), (0.018, 0.015, 0.013, 1.0)), (("Metallic",), 0.72), (("Roughness",), 0.54)))
    ecol = ramp_node(nt, math_node(nt, "MULTIPLY", hc, mr_node(nt, n, 0.22, 0.85, 0.45, 1.15), clamp=True), (
        (0.00, (0.0, 0.0, 0.0, 1.0)), (0.30, (0.76, 0.12, 0.004, 1.0)),
        (0.68, (1.00, 0.42, 0.012, 1.0)), (1.00, (1.00, 0.72, 0.040, 1.0)),
    ))
    nt.links.new(ecol, bsdf.inputs["Emission Color"])
    nt.links.new(math_node(nt, "MULTIPLY", math_node(nt, "POWER", hc, v1=1.5, clamp=True), v1=8.5), bsdf.inputs["Emission Strength"])
    bump_node(nt, n, bsdf, 0.24, 0.0012)
    return mat


def _build_muzzle_flame_jet(name: str, x_max: float, strength: float, edge_pw: float) -> bpy.types.Material:
    """Sharp jagged 2-stage domain-warped AgX molten amber-gold flame jet (semi-translucent feathered edges, ZERO cotton!)."""
    mat, nt, _, out = new_mat(name, principled=False)
    obj_v = tc_node(nt, None).outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_v, sep.inputs["Vector"])
    # Axial supersonic falloff: intense near muzzle mouth (x=0), jagged feathered breakup toward tip (x=x_max)
    u_x = mr_node(nt, sep.outputs["X"], 0.0, x_max, 0.0, 1.0)
    ax_fade = math_node(nt, "SUBTRACT", v0=1.0, s1=mr_node(nt, u_x, 0.22, 0.98, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    # 2-stage domain-warped 3D organic Noise stretched along +X jet axis (ZERO Voronoi!)
    bvec = map_vec(nt, obj_v, (0.42, 3.6, 3.6))
    wcol = noise_node(nt, bvec, 12.0, detail=4.0, rough=0.58).outputs["Color"]
    wvec = vmath_node(nt, "ADD", bvec, vmath_node(nt, "SCALE", vmath_node(nt, "SUBTRACT", wcol, v1=(0.5, 0.5, 0.5)), scale=0.28))
    turb = noise_node(nt, wvec, 24.0, detail=8.0, rough=0.68, dist=1.25).outputs["Fac"]
    # Sharp jagged silhouette breakup: higher erosion toward outer flame tips
    erode = math_node(nt, "SUBTRACT", turb, math_node(nt, "MULTIPLY", u_x, v1=0.38), clamp=True)
    t_mask = mr_node(nt, erode, 0.26, 0.66, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    edge_soft = math_node(nt, "POWER", math_node(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=edge_pw, clamp=True)
    alpha = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", edge_soft, ax_fade, clamp=True), t_mask, clamp=True)
    # AgX molten amber-gold fire ramp: (1.0, 0.34, 0.008) -> (1.0, 0.42, 0.012) -> (1.0, 0.72, 0.040)
    heat = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", ax_fade, edge_soft, clamp=True), mr_node(nt, turb, 0.30, 0.80, 0.55, 1.25), clamp=True)
    fcol = ramp_node(nt, heat, (
        (0.00, (1.00, 0.30, 0.006, 1.0)), (0.40, (1.00, 0.42, 0.012, 1.0)),
        (0.76, (1.00, 0.58, 0.024, 1.0)), (1.00, (1.00, 0.72, 0.040, 1.0)),
    ))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(fcol, em.inputs["Color"])
    nt.links.new(math_node(nt, "MULTIPLY", mix_f(nt, heat, 0.45, 1.15), v1=strength), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_vfx_materials(hero_root: Any) -> dict[str, Any]:
    """Build all Cycles + AgX ballistic VFX shaders (sharp amber-gold muzzle flame, golden-orange sparks & molten scar)."""
    flame_jet = _build_muzzle_flame_jet("Mat_M134_Muzzle_FlameJet", x_max=0.33, strength=24.0, edge_pw=1.25)
    return {
        "tracer_glow": _build_emissive("Mat_M134_Tracer_Glow", (1.0, 0.62, 0.05, 1.0), (1.0, 0.32, 0.006, 1.0), 20.0),
        "spark_hot": _build_emissive("Mat_M134_Spark_Hot", (1.0, 0.72, 0.06, 1.0), (1.0, 0.36, 0.008, 1.0), 22.0),
        "chamber_flash": _build_translucent_flame("Mat_M134_Chamber_Flash", 0.48, 2.6, 46.0, 0.0, 0.56, 8.5, (1.0, 0.28, 0.006, 1.0), (1.0, 0.62, 0.025, 1.0)),
        "muzzle_core_hot": _build_muzzle_flame_jet("Mat_M134_Muzzle_CoreHot", x_max=0.16, strength=34.0, edge_pw=1.55),
        "muzzle_flame_jet": flame_jet,
        "muzzle_fire_vol": flame_jet,
        "molten_gouge": _build_molten_gouge(hero_root),
    }
