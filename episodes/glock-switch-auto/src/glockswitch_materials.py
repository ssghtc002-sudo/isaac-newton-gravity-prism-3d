"""glockswitch_materials.py — V19 AgX Photoreal PBR, Sapphire Cutaway Glass & Volumetric Muzzle VFX
for Episode #10 `glock-switch-auto` (Blender 5.3.0 Cycles, STRICT <= 330 lines).

Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA); 100% local-space;
ZERO Voronoi; ZERO diamond tread-plate `metal_plate`.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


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
    ns.inputs["Scale"].default_value = float(scale)
    ns.inputs["Detail"].default_value = float(detail)
    ns.inputs["Roughness"].default_value = float(rough)
    ns.inputs["Distortion"].default_value = float(dist)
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


def _add_pointiness_wear(nt: Any, bsdf: Any, lo: float, hi: float, n_scale: float, n_lo: float, n_hi: float, col: RGBA, rough: float) -> None:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, None), n_scale, detail=7.0, rough=0.62).outputs["Fac"]
    wear = _math(
        nt, "MULTIPLY",
        _map_range(nt, geom.outputs["Pointiness"], lo, hi, 0.0, 1.0, "SMOOTHSTEP"),
        _map_range(nt, chip_n, 0.24, 0.80, n_lo, n_hi),
        clamp=True,
    )
    for sock, dtype, worn_val in ((bsdf.inputs["Base Color"], "RGBA", col), (bsdf.inputs["Roughness"], "FLOAT", rough)):
        src = sock.links[0].from_socket if sock.is_linked else None
        if src is not None:
            nt.links.remove(sock.links[0])
        base_v = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, wear, base_v, worn_val, a_sock=src), sock)


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence in local space."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


# ── Glock Slide, Polymer Frame, Switch Block & Swiss-Watch Internals ─────────

def _build_glock_slide_steel() -> bpy.types.Material:
    """Dark satin Tenifer-nitride Glock slide steel with CNC micro-grain & crisp silver `Pointiness` edges."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Slide_Steel", principled=True)
    n_bead = _noise(nt, _obj_vec(nt, None), 420.0, detail=7.0, rough=0.60).outputs["Fac"]
    n_cnc = _noise(nt, _obj_vec(nt, None, (10.0, 260.0, 260.0)), 3.2, detail=6.0, rough=0.56).outputs["Fac"]
    grain = _mix(nt, "FLOAT", 0.38, 0.0, 0.0, a_sock=n_bead, b_sock=n_cnc)
    nt.links.new(_mix(nt, "RGBA", grain, (0.020, 0.023, 0.027, 1.0), (0.028, 0.031, 0.037, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.24, 0.34), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.45), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    _add_bump(nt, grain, bsdf, 0.055, 0.00016)
    _add_pointiness_wear(nt, bsdf, 0.534, 0.598, 210.0, 0.14, 0.48, (0.44, 0.47, 0.52, 1.0), 0.16)
    return mat


def _build_glock_polymer_frame() -> bpy.types.Material:
    """Matte jet-black tactical VDI-30 pebbled Glock polymer frame (`Rough 0.56`, `Specular 0.36`)."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Polymer_Frame", principled=True)
    vec = _obj_vec(nt, None)
    n_peb = _noise(nt, vec, 640.0, detail=7.0, rough=0.68).outputs["Fac"]
    n_fine = _noise(nt, vec, 1320.0, detail=5.0, rough=0.72).outputs["Fac"]
    pebble = _mix(nt, "FLOAT", 0.36, 0.0, 0.0, a_sock=n_peb, b_sock=n_fine)
    nt.links.new(_mix(nt, "RGBA", n_peb, (0.010, 0.011, 0.013, 1.0), (0.014, 0.015, 0.017, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, pebble, 0.20, 0.80, 0.53, 0.59), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.36), (("Coat Weight", "Clearcoat"), 0.01), (("Coat Roughness", "Clearcoat Roughness"), 0.48)))
    _add_bump(nt, pebble, bsdf, 0.15, 0.00045)
    return mat


def _build_switch_crimson_anodized() -> bpy.types.Material:
    """CNC-machined deep Ferrari-crimson anodized aluminum selector switch with sharp bevel-only silver edges."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Crimson_Anodized", principled=True)
    grain = _noise(nt, _obj_vec(nt, None, (14.0, 300.0, 300.0)), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    nt.links.new(_mix(nt, "RGBA", lw.outputs["Facing"], (0.42, 0.006, 0.006, 1.0), (0.28, 0.004, 0.004, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.24, 0.32), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.85), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    _add_bump(nt, grain, bsdf, 0.032, 0.00010)
    _add_pointiness_wear(nt, bsdf, 0.540, 0.590, 240.0, 0.14, 0.42, (0.78, 0.80, 0.84, 1.0), 0.14)
    return mat


def _build_machined_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00011)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Engraved titanium-white stencil (`Emission 0.45`) for `GOYAL S MO 9MM`."""
    mat, nt, bsdf, _ = _new_mat("Mat_GlockSwitch_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.94, 0.96, 0.98, 1.0)), (("Metallic",), 0.16), (("Roughness",), 0.28), (("Emission Color", "Emission"), (0.95, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.45)))
    _add_bump(nt, n, bsdf, 0.025, 0.00006)
    return mat


# ── Sapphire Cutaway Glass & True Cycles Volumetric Muzzle Flash / Smoke ─────

def _build_sapphire_cutaway_slide() -> bpy.types.Material:
    """Ultra-clear smoked sapphire cutaway rear slide & frame glass (`Facing^1.95` + shadow bypass)."""
    mat, nt, out = _new_mat("Mat_GlockSwitch_Sapphire_Cutaway")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.11, 0.30, 0.86, 1.0)), (("Roughness",), 0.028), (("IOR",), 1.77), (("Specular IOR Level", "Specular"), 0.90), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.018)))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=1.95, clamp=True), 0.0, 1.0, 0.032, 0.46)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.14), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.84, 0.90, 0.99, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_blast_fire_vol(vol_root: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` (`Surface` unlinked) AgX molten amber-gold muzzle flash."""
    mat, nt, out = _new_mat("Mat_GlockSwitch_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, vol_root), 46.0, 0.016, 92.0, detail=8.0, rough=0.65, dist=1.6)
    turb_s = _map_range(nt, turb, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.68)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.15, 0.47, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.06, 0.35, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.64), clamp=True), 0.0, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=0.88, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, 68.0, 140.0)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.88, 0.38, 0.015, 1.0), 0.44
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=1.45, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.58, 1.18, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=18.5), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=1.7, clamp=True), (1.0, 0.36, 0.01, 1.0), (1.0, 0.68, 0.04, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_blast_smoke_vol(vol_root: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` (`Surface` unlinked) wispy translucent 9mm gunsmoke wake."""
    mat, nt, out = _new_mat("Mat_GlockSwitch_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, vol_root), 28.0, 0.022, 68.0, detail=8.5, rough=0.66, dist=1.75)
    turb_s = _map_range(nt, turb, 0.32, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.58)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.16, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.68), clamp=True), 0.0, 0.58, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.08, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.92, 0.56, 0.14, 1.0)
    el[1].position, el[1].color = 1.00, (0.38, 0.42, 0.48, 1.0)
    el.new(0.45).color = (0.58, 0.56, 0.52, 1.0)
    nt.links.new(cool_t, ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.42, 1.08)), _mix(nt, "FLOAT", cool_t, 52.0, 18.0)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.42, (1.0, 0.48, 0.03, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True)), v1=0.35), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 11 AgX-calibrated PBR, sapphire cutaway glass & volumetric materials for `glock-switch-auto`."""
    hero = _pick_root(local_roots, "hero", "pistol", "slide")
    vol_root = _pick_root(local_roots, "muzzle", "vfx", "hero", "pistol")
    return {
        "glock_slide_steel": _build_glock_slide_steel(),
        "glock_polymer_frame": _build_glock_polymer_frame(),
        "sapphire_cutaway_slide": _build_sapphire_cutaway_slide(),
        "switch_crimson_anodized": _build_switch_crimson_anodized(),
        "internal_sear_gold": _build_machined_metal("Mat_GlockSwitch_Internal_Sear_Gold", (0.92, 0.64, 0.14, 1.0), 0.99, 0.12, 0.18, 0.50, 0.24, 0.06, (14.0, 280.0, 280.0), 0.025),
        "connector_chrome": _build_machined_metal("Mat_GlockSwitch_Connector_Chrome", (0.78, 0.80, 0.84, 1.0), 0.98, 0.14, 0.20, 0.52, 0.18, 0.08, (12.0, 280.0, 280.0), 0.028),
        "brass_casing": _build_machined_metal("Mat_GlockSwitch_Brass_Casing", (0.96, 0.74, 0.24, 1.0), 0.99, 0.09, 0.13, 0.22, 0.55, 0.03, (440.0, 18.0, 18.0), 0.014),
        "copper_bullet": _build_machined_metal("Mat_GlockSwitch_Copper_Bullet", (0.90, 0.44, 0.18, 1.0), 0.99, 0.12, 0.17, 0.28, 0.32, 0.05, (16.0, 240.0, 240.0), 0.016),
        "brand_white": _build_brand_white(hero),
        "blast_fire_vol": _build_blast_fire_vol(vol_root),
        "blast_smoke_vol": _build_blast_smoke_vol(vol_root),
    }
