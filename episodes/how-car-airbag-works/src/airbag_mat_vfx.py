"""airbag_mat_vfx.py — Blender 5.3 Node Helpers & AgX SRS Airbag VFX Shaders (S2-27, <= 350 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT,
`[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO `Voronoi(DISTANCE_TO_EDGE)`, ZERO
`Principled Volume`), AgX molten amber-gold `(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)` squib/NaN3 decomposition,
20G electric-cyan MEMS telemetry pulse, filtered N2 gas expansion rush, delicate Beat-4 rear vent exhaust puffs,
and 100% `LightPath.Is Shadow Ray -> Transparent BSDF` shadow bypass on every transparent/emissive VFX shader.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

CYAN_DEEP: RGBA = (0.02, 0.56, 1.00, 1.0)
CYAN_ELECTRIC: RGBA = (0.08, 0.86, 1.00, 1.0)
CYAN_CORE: RGBA = (0.72, 0.97, 1.00, 1.0)
AMBER_DEEP: RGBA = (1.00, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.00, 0.68, 0.035, 1.0)
AMBER_WHITE: RGBA = (1.00, 0.94, 0.58, 1.0)
SOOT_VOLCANIC: RGBA = (0.010, 0.009, 0.008, 1.0)
N2_COOL_WHITE: RGBA = (0.86, 0.92, 0.98, 1.0)
N2_EXHAUST_MIST: RGBA = (0.89, 0.91, 0.93, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                bsdf.inputs[nm].default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None, loc: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None and loc is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    if scale is not None:
        mp.inputs["Scale"].default_value = scale
    if loc is not None:
        mp.inputs["Location"].default_value = loc
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if isinstance(s, (int, float)):
            m.inputs[idx].default_value = float(s)
        elif s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


def domain_warp_noise(nt: Any, vec_sock: Any, *, warp_scale: float = 6.0, warp_amp: float = 0.24, main_scale: float = 14.0, detail: float = 7.0, rough: float = 0.62) -> Any:
    """2-stage domain-warped organic 3D Noise returning scalar `Fac` (ZERO Voronoi)."""
    n_warp = noise(nt, vec_sock, warp_scale, detail=4.0, rough=0.55)
    shifted = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n_warp.outputs["Color"], vec1=(0.5, 0.5, 0.5)), scale=warp_amp)
    return noise(nt, vmath(nt, "ADD", vec_sock, shifted), main_scale, detail=detail, rough=rough, dist=0.35).outputs["Fac"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", clamp: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a_val: Any, b_val: Any, a_sock: Any = None, b_sock: Any = None, clamp: bool = True) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor = dtype, clamp
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a_val, b_val
    nt.links.new(fac, mx.inputs[0]) if not isinstance(fac, (int, float)) else setattr(mx.inputs[0], "default_value", float(fac))
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]


def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float = 0.0012, normal_in: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp.outputs["Normal"]


def facing_rim(nt: Any, blend: float = 0.35, power: float = 2.0, invert: bool = False) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    src = math_n(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], clamp=True) if invert else lw.outputs["Facing"]
    return math_n(nt, "POWER", src, float(power), clamp=True)


def shadow_bypass(nt: Any, shader_out: Any, out_node: Any) -> Any:
    """Route `LightPath.Is Shadow Ray` directly to `Transparent BSDF`."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_out, ms.inputs[1])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out_node.inputs["Surface"])
    return ms.outputs["Shader"]


def _mix_transp(nt: Any, fac_sock: Any, shader_out: Any, out_node: Any) -> None:
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1])
    nt.links.new(shader_out, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out_node)


def _build_squib_spark(local_root: Any) -> bpy.types.Material:
    """Beat 2B squib bridgewire micro-spark in AgX molten amber-gold (ZERO pink)."""
    mat, nt, out = new_mat("Mat_Squib_Bridgewire_Spark")
    vec = obj_vec(nt, local_root, (18.0, 18.0, 18.0))
    turb = domain_warp_noise(nt, vec, warp_scale=4.5, warp_amp=0.28, main_scale=11.0, detail=6.0, rough=0.65)
    heat = math_n(nt, "MULTIPLY", facing_rim(nt, 0.38, 1.35, invert=True), map_range(nt, turb, 0.22, 0.82, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    c1 = mix_n(nt, "RGBA", map_range(nt, heat, 0.15, 0.65, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    c2 = mix_n(nt, "RGBA", map_range(nt, heat, 0.60, 0.96, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_WHITE, a_sock=c1)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c2, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", heat, 28.0), val_node(nt, "Spark_Intensity", 1.0)), em.inputs["Strength"])
    _mix_transp(nt, map_range(nt, heat, 0.08, 0.72, 0.0, 0.96, "SMOOTHSTEP"), em.outputs["Emission"], out)
    return mat


def _build_n2_gas_rush(local_root: Any) -> bpy.types.Material:
    """Beats 2B-3A pressurized nitrogen (N2) gas expansion rush through cooling filter mesh."""
    mat, nt, out = new_mat("Mat_N2_Gas_Rush")
    vec = obj_vec(nt, local_root, (2.2, 5.2, 5.2))
    turb = domain_warp_noise(nt, vec, warp_scale=3.8, warp_amp=0.26, main_scale=8.5, detail=6.5, rough=0.60)
    wisps = map_range(nt, turb, 0.32, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    feather = math_n(nt, "MULTIPLY", facing_rim(nt, 0.46, 1.7, invert=True), wisps, clamp=True)
    heat = val_node(nt, "N2_Core_Heat", 0.28)
    tint = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", heat, wisps, clamp=True), N2_COOL_WHITE, AMBER_GOLD)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(tint, bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.72), (("Specular IOR Level", "Specular"), 0.12), (("Metallic",), 0.0)))
    nt.links.new(tint, bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", feather, math_n(nt, "ADD", 1.4, math_n(nt, "MULTIPLY", heat, 4.5))), bsdf.inputs["Emission Strength"])
    opac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", feather, 0.42), val_node(nt, "N2_Rush_Opacity", 1.0), clamp=True)
    _mix_transp(nt, opac, bsdf.outputs["BSDF"], out)
    return mat


def _build_vent_rim_glow(local_root: Any) -> bpy.types.Material:
    """Diegetic subtle highlight ring around twin 35mm rear airbag vent ports (Beat 4)."""
    mat, nt, out = new_mat("Mat_Vent_Port_Rim_Glow")
    rim = facing_rim(nt, 0.35, 1.5, invert=False)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", rim, CYAN_ELECTRIC, CYAN_CORE), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "ADD", 0.4, rim), math_n(nt, "MULTIPLY", val_node(nt, "Vent_Rim_Glow", 1.2), 3.8)), em.inputs["Strength"])
    _mix_transp(nt, map_range(nt, rim, 0.05, 0.75, 0.35, 0.92, "SMOOTHSTEP"), em.outputs["Emission"], out)
    return mat


def _build_obsidian_chamber_liner() -> bpy.types.Material:
    """Pitch-obsidian ultra-matte inner inflator cavity liner for Beat-2 macro contrast."""
    mat, _, bsdf, _ = new_mat("Mat_Obsidian_Chamber_Liner", principled=True)
    set_bsdf(bsdf, ((("Base Color",), (0.008, 0.008, 0.009, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02), (("Coat Weight",), 0.0)))
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all local-space AgX optical & pyrotechnic VFX materials for `how-car-airbag-works`."""
    mems_root = pick_root(local_roots, "mems", "sedan", "hero")
    infl_root = pick_root(local_roots, "inflator", "steering", "hero")
    bag_root = pick_root(local_roots, "airbag", "vent", "hero")
    import airbag_mat_fx2 as FX2  # Round-2 materials (thin MEMS beam, amber-gold flash, ember, shock ring, talc)
    mats = {
        "squib_bridgewire_spark": _build_squib_spark(infl_root),
        "n2_gas_rush": _build_n2_gas_rush(infl_root),
        "vent_port_rim_glow": _build_vent_rim_glow(bag_root),
        "obsidian_chamber_liner": _build_obsidian_chamber_liner(),
    }
    mats.update(FX2.build_fx2_materials(local_roots))
    return mats
