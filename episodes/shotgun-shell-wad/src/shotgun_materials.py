"""shotgun_materials.py — V19 AgX Photoreal PBR, Sapphire Cutaway Barrel, Translucent Ruby Hull
& True Volumetric Propellant Fire/Smoke for Episode #4 `shotgun-shell-wad` (Blender 5.3.0, <= 330 lines).

Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
100% local-space (`TexCoord.Object` bound to `local_roots["hero"]`) and ZERO `ShaderNodeTexVoronoi`.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_root(local_roots: dict[str, Any] | None, key: str = "hero") -> Any:
    if not local_roots:
        return None
    return local_roots.get(key) or local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)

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
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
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
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]

def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    for src, dst in ((lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"]), (shader_sock, mix_sh.inputs[1]), (tr_sh.outputs["BSDF"], mix_sh.inputs[2]), (mix_sh.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)

def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


# ── SPAS-12 Receiver, Polymer, Barrel, Shell, Wad, Pellets & Stencil PBR ─────

def _build_receiver_steel(hero: Any) -> bpy.types.Material:
    """Matte dark parkerized SPAS-12 gunmetal steel + `Pointiness` worn silver chamfer edges (ZERO diamond tread)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Shotgun_Receiver_Steel", principled=True)
    vec = _obj_vec(nt, hero)
    grain = _noise(nt, vec, 720.0, detail=9.0, rough=0.68).outputs["Fac"]
    oil = _noise(nt, vec, 46.0, detail=5.0, rough=0.55).outputs["Fac"]
    brush = _noise(nt, _obj_vec(nt, hero, (22.0, 290.0, 290.0)), 2.4, detail=6.0, rough=0.56).outputs["Fac"]
    micro = _mix(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=grain, b_sock=brush)
    base_col = _mix(nt, "RGBA", oil, (0.020, 0.023, 0.028, 1.0), (0.044, 0.048, 0.056, 1.0))
    base_r = _map_range(nt, oil, 0.20, 0.80, 0.34, 0.46)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, vec, 180.0, detail=7.0, rough=0.62).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.514, 0.570, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.28, 0.82, 0.16, 0.54), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.03, 0.03, 0.035, 1.0), (0.46, 0.49, 0.55, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wear, 0.38, 0.20, a_sock=base_r), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.85), (("Anisotropic",), 0.32), (("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.26)))
    _add_bump(nt, micro, bsdf, 0.065, 0.00018)
    return mat

def _build_polymer_forend(hero: Any) -> bpy.types.Material:
    """Dark matte tactical VDI-30 pebbled polymer (`Noise` micro-pebble bump, ZERO Voronoi)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Shotgun_Polymer_Forend", principled=True)
    vec = _obj_vec(nt, hero)
    pebble = _mix(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=_noise(nt, vec, 620.0, detail=7.0, rough=0.66).outputs["Fac"], b_sock=_noise(nt, vec, 1380.0, detail=4.0, rough=0.58).outputs["Fac"])
    macro = _noise(nt, vec, 48.0, detail=4.0, rough=0.52).outputs["Fac"]
    nt.links.new(_mix(nt, "RGBA", macro, (0.026, 0.028, 0.031, 1.0), (0.036, 0.038, 0.042, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, macro, 0.2, 0.8, 0.50, 0.58), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.45), (("Coat Weight", "Clearcoat"), 0.04), (("Coat Roughness", "Clearcoat Roughness"), 0.42)))
    _add_bump(nt, pebble, bsdf, 0.18, 0.00045)
    return mat

def _build_sapphire_barrel() -> bpy.types.Material:
    """Ultra-clear smoked sapphire-cobalt cutaway smoothbore barrel glass (`Facing^1.95` + shadow bypass)."""
    mat, nt, out = _new_mat("Mat_Shotgun_Sapphire_Barrel")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.12, 0.32, 0.94, 1.0)), (("Roughness",), 0.03), (("IOR",), 1.77), (("Specular IOR Level", "Specular"), 0.90), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.018)))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=1.95, clamp=True), 0.0, 1.0, 0.035, 0.48)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.14), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.80, 0.89, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat

def _build_shell_ruby_hull(hero: Any) -> bpy.types.Material:
    """Rich deep ribbed semi-translucent crimson polyethylene 12-gauge hull (AgX-deep, shadow bypass)."""
    mat, nt, out = _new_mat("Mat_Shotgun_Shell_Ruby_Hull")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    extrude = _noise(nt, _obj_vec(nt, hero, (2.2, 180.0, 180.0)), 3.2, detail=6.0, rough=0.54).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.26, 0.003, 0.004, 1.0)), (("Metallic",), 0.0), (("IOR",), 1.50), (("Transmission Weight", "Transmission"), 0.20), (("Subsurface Weight",), 0.07), (("Subsurface Radius",), (0.85, 0.02, 0.015)), (("Subsurface Scale",), 0.0020), (("Specular IOR Level", "Specular"), 0.50), (("Coat Weight", "Clearcoat"), 0.44), (("Coat Roughness", "Clearcoat Roughness"), 0.06)))
    nt.links.new(_map_range(nt, extrude, 0.2, 0.8, 0.26, 0.34), bsdf.inputs["Roughness"])
    _add_bump(nt, extrude, bsdf, 0.09, 0.00018)
    _shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_machined_metal(name: str, hero: Any, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, brush), 3.4, detail=7.0, rough=0.56).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.64), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00010)
    return mat

def _build_wad_polymer(hero: Any, rear_soot: bool = False) -> bpy.types.Material:
    """Translucent pearl-white molded HDPE shot-cup wad (`SSS 0.34`), optional rear powder-soot darkening."""
    name = "Mat_Shotgun_Wad_Gas_Seal" if rear_soot else "Mat_Shotgun_Wad_Polymer"
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    vec = _obj_vec(nt, hero)
    grain = _noise(nt, vec, 480.0, detail=6.0, rough=0.56).outputs["Fac"]
    if rear_soot:
        tc_g = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc_g.outputs["Generated"], sep.inputs["Vector"])
        soot_n = _noise(nt, tc_g.outputs["Generated"], 14.0, detail=6.0, rough=0.62).outputs["Fac"]
        soot_grad = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        soot_m = _math(nt, "MULTIPLY", soot_grad, _map_range(nt, soot_n, 0.22, 0.82, 0.42, 0.92), clamp=True)
        nt.links.new(_mix(nt, "RGBA", soot_m, (0.92, 0.91, 0.87, 1.0), (0.16, 0.14, 0.12, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_mix(nt, "FLOAT", soot_m, 0.31, 0.68), bsdf.inputs["Roughness"])
    else:
        _set_bsdf(bsdf, ((("Base Color",), (0.92, 0.91, 0.87, 1.0)),))
        nt.links.new(_map_range(nt, grain, 0.2, 0.8, 0.28, 0.36), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.52), (("Subsurface Weight",), 0.34), (("Subsurface Radius",), (0.96, 0.92, 0.84)), (("Subsurface Scale",), 0.0042), (("Specular IOR Level", "Specular"), 0.50), (("Coat Weight", "Clearcoat"), 0.26), (("Coat Roughness", "Clearcoat Roughness"), 0.11)))
    _add_bump(nt, grain, bsdf, 0.032, 0.00009)
    return mat

def _build_powder_bed(hero: Any) -> bpy.types.Material:
    """Dark charcoal-graphite smokeless double-base powder flakes (`Metallic 0.45`, `Rough 0.38`)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Shotgun_Powder_Bed", principled=True)
    vec = _obj_vec(nt, hero)
    flakes = _mix(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=_noise(nt, vec, 940.0, detail=10.0, rough=0.72, dist=0.35).outputs["Fac"], b_sock=_noise(nt, vec, 2150.0, detail=5.0, rough=0.60).outputs["Fac"])
    nt.links.new(_mix(nt, "RGBA", flakes, (0.026, 0.026, 0.030, 1.0), (0.056, 0.056, 0.062, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, flakes, 0.2, 0.8, 0.31, 0.45), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.45), (("Specular IOR Level", "Specular"), 0.52), (("Coat Weight", "Clearcoat"), 0.14), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    _add_bump(nt, flakes, bsdf, 0.65, 0.00055)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp engraved titanium-white stencil (`Emission 0.26`) for `GOYAL S MO 12GA`."""
    mat, nt, bsdf, _ = _new_mat("Mat_Shotgun_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.94, 0.96, 0.98, 1.0)), (("Metallic",), 0.18), (("Roughness",), 0.26), (("Emission Color", "Emission"), (0.95, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.26)))
    _add_bump(nt, n, bsdf, 0.025, 0.00006)
    return mat

# ── AgX Propellant Fire, Crisp Muzzle Starburst, Embers & Wispy Smoke ───────

def _build_blast_fire_vol(vfx_root: Any) -> bpy.types.Material:
    """True `ShaderNodeVolumePrincipled` AgX molten amber-gold bore propellant fire (2-stage 3D `Noise`)."""
    mat, nt, out = _new_mat("Mat_Shotgun_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, vfx_root), 42.0, 0.018, 90.0, detail=8.0, rough=0.65, dist=1.60)
    turb_s = _map_range(nt, turb, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.64)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.16, 0.47, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.07, 0.35, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.66), clamp=True), 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=0.76, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, 85.0, 210.0)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.96, 0.44, 0.02, 1.0), 0.42
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=1.35, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.54, 1.15, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=14.0), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=1.65, clamp=True), (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_muzzle_starburst(vfx_root: Any) -> bpy.types.Material:
    """Pure additive luminous AgX molten amber-gold muzzle starburst (2-stage 3D `Noise`, ZERO dark rim)."""
    mat, nt, out = _new_mat("Mat_Shotgun_Muzzle_Starburst")
    turb = _domain_warped_noise(nt, _obj_vec(nt, vfx_root), 34.0, 0.020, 78.0, detail=7.0, rough=0.62, dist=1.45)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    tip_fade = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.32, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    core_w = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.7, clamp=True), tip_fade, clamp=True)
    glow = _math(nt, "MULTIPLY", core_w, _map_range(nt, turb, 0.26, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core_w, v1=1.2, clamp=True), (1.0, 0.34, 0.006, 1.0), (1.0, 0.68, 0.036, 1.0)), em.inputs["Color"])
    nt.links.new(_map_range(nt, glow, 0.0, 1.0, 0.0, 15.0), em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    _shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat

def _build_ember_spark() -> bpy.types.Material:
    """Incandescent AgX molten amber-gold micro ember sparks (shadow-bypassed)."""
    mat, nt, out = _new_mat("Mat_Shotgun_Ember_Spark")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.58, 0.028, 1.0), 28.0
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_blast_smoke_vol(vfx_root: Any) -> bpy.types.Material:
    """Ultra-wispy cool charcoal gunsmoke (`max Density <= 0.15`, ZERO peach haze obscuring wad)."""
    mat, nt, out = _new_mat("Mat_Shotgun_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, vfx_root), 28.0, 0.022, 72.0, detail=8.0, rough=0.66, dist=1.80)
    turb_s = _map_range(nt, turb, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.58)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.12, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.74), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.28, 0.27, 0.26, 1.0), 0.58
    nt.links.new(_math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.04, 0.15)), vol.inputs["Density"])
    vol.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 14 AgX-calibrated PBR, sapphire barrel, crimson hull, soot wad & VFX materials."""
    hero, vfx_root = _pick_root(local_roots, "hero"), _pick_root(local_roots, "vfx")
    return {
        "receiver_steel": _build_receiver_steel(hero),
        "polymer_forend": _build_polymer_forend(hero),
        "sapphire_barrel": _build_sapphire_barrel(),
        "shell_ruby_hull": _build_shell_ruby_hull(hero),
        "brass_head": _build_machined_metal("Mat_Shotgun_Brass_Head", hero, (0.92, 0.68, 0.20, 1.0), 0.99, 0.08, 0.15, 0.22, 0.52, 0.035, (520.0, 14.0, 14.0), 0.016),
        "wad_polymer": _build_wad_polymer(hero, rear_soot=False),
        "wad_gas_seal": _build_wad_polymer(hero, rear_soot=True),
        "buckshot_pellet": _build_machined_metal("Mat_Shotgun_Buckshot_Pellet", hero, (0.84, 0.86, 0.90, 1.0), 0.99, 0.06, 0.11, 0.14, 0.45, 0.025, (280.0, 280.0, 280.0), 0.012),
        "powder_bed": _build_powder_bed(hero),
        "brand_white": _build_brand_white(hero),
        "blast_fire_vol": _build_blast_fire_vol(vfx_root),
        "muzzle_starburst": _build_muzzle_starburst(vfx_root),
        "ember_spark": _build_ember_spark(),
        "blast_smoke_vol": _build_blast_smoke_vol(vfx_root),
    }
