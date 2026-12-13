"""cornershot_materials.py — V19 AgX Photoreal PBR, Live Packed LCD, CNC Anodized Metals & AgX Muzzle Starburst
for Episode #7 `cornershot-hinge-gun` (Blender 5.3.0 Cycles, STRICT <= 345 lines).

Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA); 100% local-space; ZERO Voronoi.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import cornershot_lcd_tex as LCDTEX
import cornershot_mat_xray as XRAYMAT

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    return next((local_roots[k] for k in keys if local_roots.get(k) is not None), next((v for v in local_roots.values() if v is not None), None))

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
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]

def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac_sock, (int, float)):
        mx.inputs[0].default_value = float(fac_sock)
    else:
        nt.links.new(fac_sock, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (shader_sock, bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)

def _add_pointiness_wear(nt: Any, bsdf: Any, lo: float, hi: float, n_scale: float, n_lo: float, n_hi: float, col: RGBA, rough: float) -> None:
    geom, chip_n = nt.nodes.new("ShaderNodeNewGeometry"), _noise(nt, _obj_vec(nt, None), n_scale, detail=7.0, rough=0.62).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], lo, hi, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.25, 0.80, n_lo, n_hi), clamp=True)
    for sock, dtype, worn_val in ((bsdf.inputs["Base Color"], "RGBA", col), (bsdf.inputs["Roughness"], "FLOAT", rough)):
        src = sock.links[0].from_socket if sock.is_linked else None
        if src is not None:
            nt.links.remove(sock.links[0])
        nt.links.new(_mix(nt, dtype, wear, tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value), worn_val, a_sock=src), sock)

# ── Tactical Dark Polymer, CNC Dark Anodized Aluminum, Satin Hinge & Glock Nitride ─

def _build_chassis_polymer() -> bpy.types.Material:
    """Deep tactical dark-charcoal VDI-30 pebbled fiberglass-nylon polymer (ZERO washed-out clay grey)."""
    mat, nt, bsdf, _ = _new_mat("Mat_CornerShot_Chassis_Polymer", principled=True)
    vec = _obj_vec(nt, None)
    n_peb = _noise(nt, vec, 680.0, detail=7.0, rough=0.70).outputs["Fac"]
    n_fine = _noise(nt, vec, 1380.0, detail=5.0, rough=0.72).outputs["Fac"]
    pebble = _mix(nt, "FLOAT", 0.35, 0.0, 0.0, a_sock=n_peb, b_sock=n_fine)
    nt.links.new(_mix(nt, "RGBA", n_peb, (0.014, 0.015, 0.016, 1.0), (0.023, 0.025, 0.027, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, pebble, 0.18, 0.82, 0.48, 0.58), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.34), (("Coat Weight", "Clearcoat"), 0.03), (("Coat Roughness", "Clearcoat Roughness"), 0.44)))
    _add_bump(nt, pebble, bsdf, 0.16, 0.00048)
    _add_pointiness_wear(nt, bsdf, 0.545, 0.630, 260.0, 0.15, 0.45, (0.045, 0.048, 0.052, 1.0), 0.36)
    return mat

def _build_cnc_anodized() -> bpy.types.Material:
    """Dark matte Type-III CNC hard-anodized aluminum for receiver, rails & recessed LCD bezel."""
    mat, nt, bsdf, _ = _new_mat("Mat_CornerShot_CNC_Anodized", principled=True)
    n_brush = _noise(nt, _obj_vec(nt, None, (14.0, 320.0, 320.0)), 3.2, detail=7.0, rough=0.58).outputs["Fac"]
    n_bead = _noise(nt, _obj_vec(nt, None), 480.0, detail=6.0, rough=0.60).outputs["Fac"]
    grain = _mix(nt, "FLOAT", 0.40, 0.0, 0.0, a_sock=n_brush, b_sock=n_bead)
    nt.links.new(_mix(nt, "RGBA", grain, (0.024, 0.027, 0.031, 1.0), (0.036, 0.040, 0.046, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.24, 0.33), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.88), (("Anisotropic",), 0.42), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    _add_bump(nt, grain, bsdf, 0.042, 0.00014)
    _add_pointiness_wear(nt, bsdf, 0.530, 0.610, 210.0, 0.20, 0.62, (0.34, 0.37, 0.42, 1.0), 0.16)
    return mat

def _build_hinge_cnc_steel() -> bpy.types.Material:
    """Aerospace CNC satin titanium-steel `(0.32, 0.34, 0.37)` with brushed grain & bright chamfer wear."""
    mat, nt, bsdf, _ = _new_mat("Mat_CornerShot_Hinge_CNC_Steel", principled=True)
    n_brush = _noise(nt, _obj_vec(nt, None, (18.0, 420.0, 420.0)), 3.4, detail=8.0, rough=0.58).outputs["Fac"]
    n_mill = _noise(nt, _obj_vec(nt, None), 520.0, detail=6.0, rough=0.55).outputs["Fac"]
    grain = _mix(nt, "FLOAT", 0.25, 0.0, 0.0, a_sock=n_brush, b_sock=n_mill)
    nt.links.new(_mix(nt, "RGBA", grain, (0.29, 0.31, 0.34, 1.0), (0.36, 0.38, 0.42, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.18, 0.82, 0.19, 0.29), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.52), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.16)))
    _add_bump(nt, grain, bsdf, 0.032, 0.00010)
    _add_pointiness_wear(nt, bsdf, 0.525, 0.590, 220.0, 0.32, 0.85, (0.78, 0.82, 0.88, 1.0), 0.10)
    return mat

def _build_glock_slide_steel() -> bpy.types.Material:
    """Dark matte Tenifer-nitride Glock slide steel with subtle `Pointiness` edge wear."""
    mat, nt, bsdf, _ = _new_mat("Mat_CornerShot_Glock_Slide_Steel", principled=True)
    n_bead = _noise(nt, _obj_vec(nt, None), 360.0, detail=7.0, rough=0.60).outputs["Fac"]
    n_brush = _noise(nt, _obj_vec(nt, None, (10.0, 220.0, 220.0)), 3.0, detail=6.0, rough=0.55).outputs["Fac"]
    grain = _mix(nt, "FLOAT", 0.35, 0.0, 0.0, a_sock=n_bead, b_sock=n_brush)
    nt.links.new(_mix(nt, "RGBA", grain, (0.044, 0.049, 0.056, 1.0), (0.058, 0.064, 0.072, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.24, 0.34), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.28), (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    _add_bump(nt, grain, bsdf, 0.055, 0.00018)
    _add_pointiness_wear(nt, bsdf, 0.538, 0.625, 190.0, 0.08, 0.28, (0.24, 0.27, 0.31, 1.0), 0.18)
    return mat

def _build_machined_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00011)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat("Mat_CornerShot_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.98, 0.99, 1.0, 1.0)), (("Metallic",), 0.14), (("Roughness",), 0.24), (("Emission Color", "Emission"), (0.96, 0.98, 1.0, 1.0)), (("Emission Strength",), 0.72)))
    _add_bump(nt, n, bsdf, 0.020, 0.00005)
    return mat

# ── Sapphire Hinge Glass, Coated Optic, Live Packed LCD & AgX Muzzle Starburst ─

def _build_sapphire_hinge_cover() -> bpy.types.Material:
    """Crystal-clear smoked sapphire cutaway hinge housing (`Facing^1.95` Fresnel rim + shadow bypass)."""
    mat, nt, out = _new_mat("Mat_CornerShot_Sapphire_Hinge_Cover")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.12, 0.32, 0.88, 1.0)), (("Roughness",), 0.03), (("IOR",), 1.77), (("Specular IOR Level", "Specular"), 0.90), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.02)))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=1.95, clamp=True), 0.0, 1.0, 0.035, 0.48)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.15), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.78, 0.86, 0.98, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat

def _build_optic_lens() -> bpy.types.Material:
    """Deep coated emerald-cyan camera optic (`IOR 1.52`, `Transmission 0.85`, cyan reticle glow, shadow bypass)."""
    mat, nt, out = _new_mat("Mat_CornerShot_Optic_Lens")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.04, 0.28, 0.26, 1.0)), (("Roughness",), 0.02), (("IOR",), 1.52), (("Transmission Weight", "Transmission"), 0.85), (("Specular IOR Level", "Specular"), 0.92), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.015), (("Emission Color", "Emission"), (0.08, 0.92, 0.72, 1.0))))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    f = lw.outputs["Facing"]
    core_glow = _map_range(nt, f, 0.0, 0.34, 1.0, 0.28, "SMOOTHSTEP")
    ring_glow = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", f, v1=0.64)), 0.0, 0.08, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MAXIMUM", core_glow, _math(nt, "MULTIPLY", ring_glow, v1=0.85), clamp=True), v1=1.6), bsdf.inputs["Emission Strength"])
    _shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_lcd_screen() -> bpy.types.Material:
    """UV-mapped 1024x640 packed live corridor + human-silhouette target LCD feed with animated lock-on pulse."""
    mat, nt, bsdf, _ = _new_mat("Mat_CornerShot_LCD_Screen", principled=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = LCDTEX.build_live_lcd_image()
    tex.extension = "CLIP"
    tex.interpolation = "Cubic"
    nt.links.new(tc.outputs["UV"], tex.inputs["Vector"])

    gain = nt.nodes.new("ShaderNodeValue")
    gain.name = "LCD_Emission_Gain"
    gain.outputs[0].default_value = 2.15

    nt.links.new(_mix(nt, "RGBA", 0.14, (0.004, 0.010, 0.008, 1.0), (0.0, 0.0, 0.0, 1.0), b_sock=tex.outputs["Color"]), bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(gain.outputs[0], bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, ((("Roughness",), 0.065), (("Specular IOR Level", "Specular"), 0.34), (("Coat Weight", "Clearcoat"), 0.42), (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    LCDTEX.animate_lcd_emission_pulse(mat)
    return mat

def _build_muzzle_core_mat() -> bpy.types.Material:
    """Explosive organic AgX molten amber-gold radial muzzle starburst core (2-stage Noise, ZERO Voronoi, shadow bypass)."""
    mat, nt, out = _new_mat("Mat_CornerShot_Muzzle_Core")
    vec = _obj_vec(nt, None, (1.2, 2.6, 2.6))
    n1 = _noise(nt, vec, 28.0, detail=5.0, rough=0.58, dist=1.2).outputs["Color"]
    warped = _vmath(nt, "ADD", vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=0.045))
    turb = _noise(nt, warped, 78.0, detail=8.0, rough=0.70, dist=1.9).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    edge_soft = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.65, clamp=True)
    alpha = _math(nt, "MULTIPLY", edge_soft, _map_range(nt, turb, 0.28, 0.72, 0.04, 1.0, "SMOOTHSTEP"), clamp=True)

    hot_t = _map_range(nt, _math(nt, "MULTIPLY", edge_soft, turb, clamp=True), 0.16, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    col_mid = _mix(nt, "RGBA", hot_t, (1.0, 0.22, 0.002, 1.0), (1.0, 0.56, 0.014, 1.0))
    col_hot = _mix(nt, "RGBA", _map_range(nt, hot_t, 0.68, 1.0, 0.0, 1.0, "SMOOTHSTEP"), (0.0, 0.0, 0.0, 1.0), (1.0, 0.84, 0.16, 1.0), a_sock=col_mid)
    em, tr, mix_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(col_hot, em.inputs["Color"])
    nt.links.new(_mix(nt, "FLOAT", hot_t, 5.5, 34.0), em.inputs["Strength"])
    for src, dst in ((alpha, mix_sh.inputs["Fac"]), (tr.outputs["BSDF"], mix_sh.inputs[1]), (em.outputs["Emission"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat

def _build_spark_mat() -> bpy.types.Material:
    """Incandescent molten amber-gold gunpowder & concrete sparks (AgX calibrated, shadow bypass)."""
    mat, nt, out = _new_mat("Mat_CornerShot_Muzzle_Spark")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.64, 0.038, 1.0), 62.0
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_blast_fire_vol(vol_root: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` fiery AgX molten amber-gold `(1.0,0.34,0.007)->(1.0,0.68,0.032)` muzzle plume."""
    _ = vol_root
    mat, nt, out = _new_mat("Mat_CornerShot_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vec = _obj_vec(nt, None, (0.65, 1.45, 1.45))
    n1 = _noise(nt, vec, 48.0, detail=5.0, rough=0.60, dist=1.1).outputs["Color"]
    warped = _vmath(nt, "ADD", vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=0.034))
    turb = _noise(nt, warped, 135.0, detail=9.0, rough=0.70, dist=2.0).outputs["Fac"]
    turb_hi = _map_range(nt, turb, 0.34, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    soot_mask = _map_range(nt, turb, 0.26, 0.54, 1.0, 0.0, "SMOOTHSTEP")
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.24, 0.5, 0.5))
    dist = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(0.68, 1.05, 1.05)))
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.14, 0.49, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.05, 0.40, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    breech = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_hi, clamp=True), v1=0.82), clamp=True), 0.0, 0.50, 0.0, 1.0, "SMOOTHSTEP")
    rim_soot = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=0.88, clamp=True), clamp=True), soot_mask, clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", shape, _mix(nt, "FLOAT", rim_soot, 14.0, 130.0)), vol.inputs["Density"])
    nt.links.new(_mix(nt, "RGBA", turb_hi, (0.022, 0.010, 0.006, 1.0), (0.20, 0.062, 0.010, 1.0)), vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = 0.55
    em_fil = _math(nt, "POWER", _map_range(nt, turb, 0.32, 0.72, 0.02, 1.0, "SMOOTHSTEP"), v1=1.30, clamp=True)
    em_mod = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=1.22, clamp=True), em_fil), _math(nt, "MULTIPLY", breech, v1=0.72))
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", em_mod, shape), v1=54.0), vol.inputs["Emission Strength"])
    fire_hot = _math(nt, "MAXIMUM", _math(nt, "MULTIPLY", core, turb_hi, clamp=True), breech, clamp=True)
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", fire_hot, v1=1.25, clamp=True), (1.0, 0.34, 0.007, 1.0), (1.0, 0.68, 0.032, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_laser_beam() -> bpy.types.Material:
    """Crisp glowing emerald tactical laser beam (`Emission (0.06, 1.0, 0.40)`, `Strength 18.0`, shadow bypass)."""
    mat, nt, out = _new_mat("Mat_CornerShot_Laser_Beam")
    em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.06, 1.0, 0.40, 1.0), 18.0
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((_map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 1.0, 0.28, "SMOOTHSTEP"), mix_sh.inputs["Fac"]), (tr.outputs["BSDF"], mix_sh.inputs[1]), (em.outputs["Emission"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat

def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated PBR, CNC anodized, packed live LCD, Beat-3 X-ray & highlight materials."""
    hero = _pick_root(local_roots, "hero", "cornershot", "rear")
    vol_root = _pick_root(local_roots, "front", "carriage", "hero", "cornershot")
    base = {
        "chassis_polymer": _build_chassis_polymer(), "chassis_anodized": _build_cnc_anodized(),
        "hinge_cnc_steel": _build_hinge_cnc_steel(), "glock_slide_steel": _build_glock_slide_steel(),
        "sapphire_hinge_cover": _build_sapphire_hinge_cover(),
        "linkage_chrome": _build_machined_metal("Mat_CornerShot_Linkage_Chrome", (0.94, 0.74, 0.26, 1.0), 0.99, 0.11, 0.17, 0.50, 0.30, 0.05, (14.0, 280.0, 280.0), 0.026),
        "optic_lens": _build_optic_lens(), "lcd_screen": _build_lcd_screen(),
        "brass_casing": _build_machined_metal("Mat_CornerShot_Brass_Casing", (0.98, 0.76, 0.24, 1.0), 0.99, 0.075, 0.105, 0.24, 0.55, 0.03, (420.0, 18.0, 18.0), 0.012),
        "copper_bullet": _build_machined_metal("Mat_CornerShot_Copper_Bullet", (0.92, 0.45, 0.18, 1.0), 0.99, 0.10, 0.14, 0.28, 0.34, 0.05, (16.0, 240.0, 240.0), 0.015),
        "brand_white": _build_brand_white(hero), "muzzle_core": _build_muzzle_core_mat(),
        "muzzle_spark": _build_spark_mat(), "blast_fire_vol": _build_blast_fire_vol(vol_root), "laser_beam": _build_laser_beam(),
    }
    base.update(XRAYMAT.build_xray_and_highlight_materials(base, local_roots))
    return base
