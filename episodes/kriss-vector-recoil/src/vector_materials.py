"""vector_materials.py — AAA AgX Two-Tone Polymer, CNC Metal, EOTech Optics, Sapphire, Highlights & Optical Shimmer (<= 335 lines)."""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    return local_roots["hero"] if local_roots.get("hero") is not None else next((v for v in local_roots.values() if v is not None), None)

def _new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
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

def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break

def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    if scale is None:
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]

def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns

def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def _vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"]

def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))

def _bevel_edge_mask(nt: Any, radius: float, lo: float = 0.008, hi: float = 0.085, max_out: float = 1.0) -> Any:
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 2, float(radius)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_n = _vmath(nt, "DOT_PRODUCT", bev.outputs["Normal"], s1=geom.outputs["Normal"])
    return _map_range(nt, _math(nt, "SUBTRACT", v0=1.0, s1=dot_n, clamp=True), lo, hi, 0.0, max_out, "SMOOTHSTEP")

def _ao_fac(nt: Any, dist: float = 0.032) -> Any:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 4, float(dist)
    return _map_range(nt, ao.outputs["AO"], 0.18, 1.0, 0.0, 1.0, "SMOOTHSTEP")

def _build_tactical_polymer(
    name: str, hero: Any, c_lo: RGBA, c_hi: RGBA, c_ao: RGBA, c_edge: RGBA,
    r_lo: float, r_hi: float, pebble_s: float, bump_s: float, bump_d: float, spec: float = 0.42,
) -> bpy.types.Material:
    """Injection-molded VDI-30 tactical polymer with cavity AO, micro-pebble stippling & polished edges."""
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    vec = _obj_vec(nt, hero)
    macro = _noise(nt, vec, 28.0, detail=5.0, rough=0.58).outputs["Fac"]
    pebble = _math(nt, "ADD", _math(nt, "MULTIPLY", _noise(nt, vec, pebble_s, detail=10.0, rough=0.72).outputs["Fac"], v1=0.68),
                   _math(nt, "MULTIPLY", _noise(nt, vec, pebble_s * 2.0, detail=6.0, rough=0.64).outputs["Fac"], v1=0.32), clamp=True)
    tone = _mix(nt, "RGBA", macro, c_lo, c_hi)
    crev = _mix(nt, "RGBA", _ao_fac(nt, 0.032), c_ao, c_hi, b_sock=tone)
    edge = _bevel_edge_mask(nt, 0.0020, 0.010, 0.088, 0.44)
    nt.links.new(_mix(nt, "RGBA", edge, c_hi, c_edge, a_sock=crev), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", edge, r_hi, max(0.24, r_lo - 0.12), a_sock=_map_range(nt, pebble, 0.20, 0.80, r_lo, r_hi)), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), spec), (("Coat Weight", "Clearcoat"), 0.05), (("Coat Roughness", "Clearcoat Roughness"), 0.32)))
    _add_bump(nt, pebble, bsdf, bump_s, bump_d)
    return mat

def _build_black_steel(hero: Any, name: str = "Mat_Vector_Black_Steel", highlight: bool = False) -> bpy.types.Material:
    """Parkerized gunmetal-black CNC steel with anisotropic brushing, cavity AO & worn silver bevel chips."""
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    vec = _obj_vec(nt, hero)
    cnc = _noise(nt, _obj_vec(nt, hero, (22.0, 260.0, 260.0)), 3.6, detail=8.0, rough=0.58).outputs["Fac"]
    park = _noise(nt, vec, 420.0, detail=8.0, rough=0.64).outputs["Fac"]
    grain = _math(nt, "ADD", _math(nt, "MULTIPLY", cnc, v1=0.60), _math(nt, "MULTIPLY", park, v1=0.40), clamp=True)
    steel_tone = _mix(nt, "RGBA", grain, (0.018, 0.022, 0.028, 1.0), (0.036, 0.041, 0.049, 1.0))
    base_col = _mix(nt, "RGBA", _ao_fac(nt, 0.042), (0.006, 0.007, 0.010, 1.0), (0.032, 0.036, 0.044, 1.0), b_sock=steel_tone)
    base_rough = _map_range(nt, grain, 0.20, 0.80, 0.20, 0.30)
    chip_n = _noise(nt, vec, 240.0, detail=7.0, rough=0.60).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _bevel_edge_mask(nt, 0.0018, 0.008, 0.082, 1.0), _map_range(nt, chip_n, 0.22, 0.78, 0.30, 0.82), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.032, 0.036, 0.044, 1.0), (0.56, 0.61, 0.68, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wear, 0.25, 0.13, a_sock=base_rough), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    _add_bump(nt, grain, bsdf, 0.055, 0.00014)
    if highlight:
        _attach_highlight_pulse(nt, bsdf, (0.08, 0.88, 1.0, 1.0), 0.72, 1.95, glow_alt=(1.0, 0.56, 0.05, 1.0))
    return mat

def _build_sapphire_side_cover() -> bpy.types.Material:
    """Animated ultra-clear optical sapphire cutaway window (`CutawayOpen`: 0.0 crisp bezel -> 1.0 fully open)."""
    mat, nt, out = _new_mat("Mat_Vector_Sapphire_Side_Cover")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.02, 0.14, 0.42, 1.0)), (("Roughness",), 0.015), (("Specular IOR Level", "Specular"), 0.92), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.010)))
    open_val = nt.nodes.new("ShaderNodeValue")
    open_val.name, open_val.label = "CutawayOpen", "CutawayOpen"
    open_val.outputs[0].default_value = 0.0
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.18
    fres = _math(nt, "POWER", lw.outputs["Facing"], v1=2.6, clamp=True)
    fac_smoked = _map_range(nt, fres, 0.0, 1.0, 0.010, 0.28)
    fac_clear = _map_range(nt, fres, 0.0, 1.0, 0.002, 0.16)
    fac_mix = _mix(nt, "FLOAT", open_val.outputs[0], 0.010, 0.002, a_sock=fac_smoked, b_sock=fac_clear)
    fac = _math(nt, "MULTIPLY", fac_mix, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.08), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix(nt, "RGBA", open_val.outputs[0], (0.94, 0.97, 1.0, 1.0), (0.99, 0.995, 1.0, 1.0)), tr_tint.inputs["Color"])
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat

def _build_eotech_optic_glass() -> bpy.types.Material:
    """Multi-coated emerald-ruby anti-reflective EOTech EXPS3 optical glass (`Is Shadow Ray` bypass)."""
    mat, nt, out = _new_mat("Mat_Vector_EOTech_Optic_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    nt.links.new(_mix(nt, "RGBA", lw.outputs["Facing"], (0.04, 0.56, 0.42, 1.0), (0.58, 0.08, 0.24, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, ((("Metallic",), 0.25), (("Roughness",), 0.018), (("Specular IOR Level", "Specular"), 0.95), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.01)))
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.76, 0.94, 0.88, 1.0)
    nt.links.new(_map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.16, 0.62), mix_sh.inputs["Fac"])
    nt.links.new(tr_tint.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat

def _build_emissive_bypass(name: str, rgba: RGBA, strength: float) -> bpy.types.Material:
    mat, nt, out = _new_mat(name)
    em, lp, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, float(strength)
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (em.outputs["Emission"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat

def _attach_highlight_pulse(
    nt: Any, bsdf: Any, glow_rgba: RGBA, rim_lo: float = 0.65, rim_hi: float = 1.60, glow_alt: RGBA | None = None,
) -> Any:
    """Attach Fresnel-boosted Zack D. Films diegetic `HighlightPulse` (+ optional dual-color `HighlightColorMix`)."""
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.label, val.outputs[0].default_value = "HighlightPulse", "HighlightPulse", 0.0
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    rim = _map_range(nt, lw.outputs["Facing"], 0.0, 1.0, rim_lo, rim_hi)
    if glow_alt is not None:
        cm = nt.nodes.new("ShaderNodeValue")
        cm.name, cm.label, cm.outputs[0].default_value = "HighlightColorMix", "HighlightColorMix", 0.0
        nt.links.new(_mix(nt, "RGBA", cm.outputs[0], glow_rgba, glow_alt), bsdf.inputs["Emission Color"])
    else:
        _set_bsdf(bsdf, ((("Emission Color", "Emission"), glow_rgba),))
    nt.links.new(_math(nt, "MULTIPLY", val.outputs[0], rim), bsdf.inputs["Emission Strength"])
    return val

def _build_superv_cam_gold(name: str = "Mat_Vector_SuperV_Cam_Gold", glow_rgba: RGBA = (1.0, 0.52, 0.04, 1.0), glow_alt: RGBA | None = None) -> bpy.types.Material:
    """Precision 24K titanium-nitride machined Super-V cam linkage / V-track rails with diegetic highlight pulse."""
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, (12.0, 260.0, 260.0)), 3.2, detail=7.0, rough=0.52).outputs["Fac"]
    chamfer = _bevel_edge_mask(nt, 0.0014, 0.008, 0.085, 0.50)
    nt.links.new(_mix(nt, "RGBA", chamfer, (0.96, 0.64, 0.10, 1.0), (1.0, 0.86, 0.36, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.11, 0.17), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.52), (("Coat Weight", "Clearcoat"), 0.28), (("Coat Roughness", "Clearcoat Roughness"), 0.05)))
    _add_bump(nt, grain, bsdf, 0.030, 0.00010)
    _attach_highlight_pulse(nt, bsdf, glow_rgba, 0.70, 1.80, glow_alt=glow_alt)
    return mat

def _build_tungsten_counterweight() -> bpy.types.Material:
    """Heavy CNC-fluted tungsten-chrome counterweight with micro-milled grooves & diegetic cyan/amber highlight."""
    mat, nt, bsdf, _ = _new_mat("Mat_Vector_Tungsten_Counterweight", principled=True)
    grooves = nt.nodes.new("ShaderNodeTexWave")
    grooves.wave_type, grooves.bands_direction = "BANDS", "X"
    grooves.inputs["Scale"].default_value, grooves.inputs["Distortion"].default_value = 52.0, 0.65
    grooves.inputs["Detail"].default_value, grooves.inputs["Detail Scale"].default_value = 3.0, 2.0
    nt.links.new(_obj_vec(nt, None), grooves.inputs["Vector"])
    brush = _noise(nt, _obj_vec(nt, None, (220.0, 220.0, 14.0)), 3.0, detail=7.0, rough=0.55).outputs["Fac"]
    height = _math(nt, "ADD", _math(nt, "MULTIPLY", grooves.outputs["Fac"], v1=0.55), _math(nt, "MULTIPLY", brush, v1=0.45), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    chamfer = _bevel_edge_mask(nt, 0.0018, 0.008, 0.085, 0.60)
    tint = _mix(nt, "RGBA", lw.outputs["Facing"], (0.64, 0.84, 0.98, 1.0), (0.98, 0.78, 0.42, 1.0))
    nt.links.new(_mix(nt, "RGBA", chamfer, (0.44, 0.48, 0.54, 1.0), (0.78, 0.84, 0.90, 1.0), b_sock=tint), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", chamfer, 0.18, 0.11, a_sock=_map_range(nt, height, 0.18, 0.82, 0.15, 0.22)), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.56), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.07)))
    _add_bump(nt, height, bsdf, 0.055, 0.00014)
    _attach_highlight_pulse(nt, bsdf, (0.08, 0.88, 1.0, 1.0), 0.72, 1.85, glow_alt=(1.0, 0.56, 0.06, 1.0))
    return mat

def _build_machined_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float, glow_rgba: RGBA | None = None) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00012)
    if glow_rgba is not None:
        _attach_highlight_pulse(nt, bsdf, glow_rgba, 0.75, 1.85)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Razor-sharp laser-etched titanium-white receiver stencil (`Emission 0.95`) for `GOYAL S MO SUPER-V`."""
    mat, nt, bsdf, _ = _new_mat("Mat_Vector_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 740.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.97, 0.98, 1.0, 1.0)), (("Metallic",), 0.12), (("Roughness",), 0.20), (("Emission Color", "Emission"), (0.98, 0.99, 1.0, 1.0)), (("Emission Strength",), 0.95)))
    _add_bump(nt, n, bsdf, 0.020, 0.00005)
    return mat

def _build_blast_fire_vol(hero: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` wispy sculpted AgX molten amber-gold muzzle fire tongues."""
    mat, nt, out = _new_mat("Mat_Vector_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 48.0, 0.022, 96.0, detail=8.0, rough=0.68, dist=1.85)
    turb_s = _map_range(nt, turb, 0.34, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.62)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.12, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.04, 0.30, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.76), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_math(nt, "MULTIPLY", shape, _mix(nt, "FLOAT", turb_s, 28.0, 88.0)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.96, 0.42, 0.012, 1.0), 0.52
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=2.1, clamp=True), _map_range(nt, turb, 0.28, 0.78, 0.35, 1.30, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=22.0), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=2.2, clamp=True), (1.0, 0.34, 0.006, 1.0), (1.0, 0.78, 0.09, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_blast_smoke_vol(hero: Any) -> bpy.types.Material:
    """Ultra-thin turbulent optical heat shimmer + micro-mirage glint (ZERO puffy grey volume clouds!)."""
    mat, nt, out = _new_mat("Mat_Vector_Heat_Shimmer")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (2.2, 6.0, 6.0)), 38.0, 0.018, 92.0, detail=7.0, rough=0.62, dist=1.9)
    wisp = _map_range(nt, turb, 0.54, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    rim = _math(nt, "POWER", lw.outputs["Facing"], v1=2.4, clamp=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, rim, clamp=True), v1=0.085, clamp=True)
    refr, em = nt.nodes.new("ShaderNodeBsdfRefraction"), nt.nodes.new("ShaderNodeEmission")
    refr.inputs["IOR"].default_value, refr.inputs["Roughness"].default_value = 1.018, 0.08
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.66, 0.22, 1.0), 0.35
    add_s, tr = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(refr.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    mix_v, lp, bypass = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((alpha, mix_v.inputs["Fac"]), (tr.outputs["BSDF"], mix_v.inputs[1]), (add_s.outputs["Shader"], mix_v.inputs[2]),
                     (lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_v.outputs["Shader"], bypass.inputs[1]), (tr.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat

def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 19 AgX-calibrated AAA surface, optic, sapphire, Zack-D highlight, heat-shimmer & spark materials."""
    hero = _pick_hero_root(local_roots)
    return {
        "vector_fde_polymer": _build_tactical_polymer("Mat_Vector_FDE_Polymer", hero, (0.064, 0.039, 0.019, 1.0), (0.098, 0.062, 0.031, 1.0), (0.024, 0.014, 0.007, 1.0), (0.175, 0.118, 0.066, 1.0), 0.42, 0.52, 680.0, 0.36, 0.00052, 0.42),
        "vector_polymer_black": _build_tactical_polymer("Mat_Vector_Polymer_Black", hero, (0.009, 0.010, 0.013, 1.0), (0.016, 0.018, 0.022, 1.0), (0.003, 0.004, 0.005, 1.0), (0.068, 0.075, 0.088, 1.0), 0.44, 0.54, 720.0, 0.38, 0.00052, 0.44),
        "vector_rubber_grip": _build_tactical_polymer("Mat_Vector_Rubber_Grip", hero, (0.008, 0.009, 0.011, 1.0), (0.014, 0.016, 0.019, 1.0), (0.003, 0.003, 0.004, 1.0), (0.042, 0.046, 0.054, 1.0), 0.68, 0.78, 920.0, 0.54, 0.00078, 0.24),
        "vector_black_steel": _build_black_steel(hero),
        "superv_bolt_steel": _build_black_steel(hero, "Mat_Vector_SuperV_Bolt_Steel", highlight=True),
        "vector_titanium": _build_machined_metal("Mat_Vector_Titanium", (0.26, 0.29, 0.34, 1.0), 0.95, 0.20, 0.28, 0.42, 0.14, 0.12, (20.0, 220.0, 220.0), 0.035),
        "sapphire_side_cover": _build_sapphire_side_cover(),
        "eotech_optic_glass": _build_eotech_optic_glass(),
        "eotech_reticle_red": _build_emissive_bypass("Mat_Vector_EOTech_Reticle", (1.0, 0.03, 0.015, 1.0), 22.0),
        "selector_red": _build_emissive_bypass("Mat_Vector_Selector_Red", (0.95, 0.06, 0.03, 1.0), 1.4),
        "superv_track_rail": _build_superv_cam_gold("Mat_Vector_SuperV_Track_Rail", (0.06, 0.88, 1.0, 1.0)),
        "superv_cam_gold": _build_superv_cam_gold("Mat_Vector_SuperV_Cam_Gold", (0.08, 0.88, 1.0, 1.0), (1.0, 0.52, 0.04, 1.0)),
        "tungsten_counterweight": _build_tungsten_counterweight(),
        "spring_steel": _build_machined_metal("Mat_Vector_Spring_Steel", (0.36, 0.43, 0.54, 1.0), 0.97, 0.16, 0.22, 0.42, 0.18, 0.09, (16.0, 210.0, 210.0), 0.030, (1.0, 0.72, 0.08, 1.0)),
        "brass_casing": _build_machined_metal("Mat_Vector_Brass_Casing", (0.98, 0.76, 0.24, 1.0), 0.99, 0.08, 0.11, 0.22, 0.52, 0.03, (440.0, 18.0, 18.0), 0.014),
        "copper_bullet": _build_machined_metal("Mat_Vector_Copper_Bullet", (0.94, 0.46, 0.18, 1.0), 0.99, 0.10, 0.14, 0.28, 0.38, 0.04, (16.0, 240.0, 240.0), 0.018),
        "brand_white": _build_brand_white(hero),
        "blast_fire_vol": _build_blast_fire_vol(hero),
        "blast_smoke_vol": _build_blast_smoke_vol(hero),
        "muzzle_spark_molten": _build_emissive_bypass("Mat_Vector_Muzzle_Spark", (1.0, 0.58, 0.05, 1.0), 34.0),
    }
