"""hollowpoint_materials.py — V19 AgX Photoreal JHP Ballistics, Gel & Volumetric Shaders
for Episode #6 `hollow-point-mushroom` (Blender 5.3.0 Cycles, STRICT <= 330 lines).

Blender 5.3 safe: `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), ZERO Voronoi,
100% local-space `TexCoord(object=local_roots["hero"])`, mandatory shadow-ray bypass on glass/FX.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import hollowpoint_contract as C  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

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

def _obj_vec(nt: Any, hero: Any, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if hero is not None:
        tc.object = hero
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

def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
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

def _shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray -> white Transparent BSDF` for zero black shadow occlusion."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (shader_sock, mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)

def _domain_warped_noise(nt: Any, vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.64, dist: float = 1.45) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO cellular/tile artifacts)."""
    n1 = _noise(nt, vec, s1, detail=4.0, rough=0.55, dist=0.70).outputs["Color"]
    warp = _vmath(nt, "ADD", vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warp, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


# ── Bullet, Casing, Lab Steel & Stencil Materials ────────────────────────────

def _build_copper_jacket(hero: Any) -> bpy.types.Material:
    """Burnished JHP copper jacket: micro lathe rings + `Pointiness` bright sheared-petal edges."""
    mat, nt, bsdf, _ = _new_mat("Mat_HP_Copper_Jacket", principled=True)
    vec = _obj_vec(nt, hero)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 145.0, 0.35
    wave.inputs["Detail"].default_value, wave.inputs["Detail Scale"].default_value = 4.0, 2.0
    nt.links.new(vec, wave.inputs["Vector"])
    grain = _noise(nt, _obj_vec(nt, hero, (280.0, 22.0, 22.0)), 1.6, detail=7.0, rough=0.58).outputs["Fac"]
    lathe = _mix(nt, "FLOAT", _noise(nt, vec, 95.0, detail=5.0).outputs["Fac"], 0.0, 1.0, a_sock=wave.outputs["Fac"], b_sock=grain)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_n = _noise(nt, vec, 210.0, detail=6.0, rough=0.60).outputs["Fac"]
    shear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.514, 0.572, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, edge_n, 0.25, 0.85, 0.48, 1.0), clamp=True)
    base_col = _mix(nt, "RGBA", lathe, (0.86, 0.41, 0.16, 1.0), (0.93, 0.47, 0.20, 1.0))
    nt.links.new(_mix(nt, "RGBA", shear, (0.90, 0.44, 0.18, 1.0), (0.99, 0.68, 0.38, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", shear, 0.15, 0.09, a_sock=_map_range(nt, lathe, 0.18, 0.82, 0.12, 0.18)), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.45), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.06)))
    _add_bump(nt, lathe, bsdf, 0.045, 0.00008)
    return mat


def _build_lead_core(hero: Any) -> bpy.types.Material:
    """Soft malleable silver-grey pure lead core with hammered compression micro-bump."""
    mat, nt, bsdf, _ = _new_mat("Mat_HP_Lead_Core", principled=True)
    vec = _obj_vec(nt, hero)
    hammer = _domain_warped_noise(nt, vec, 85.0, 0.004, 160.0, detail=8.0, rough=0.66, dist=0.85)
    fine = _noise(nt, vec, 480.0, detail=7.0, rough=0.62).outputs["Fac"]
    height = _math(nt, "ADD", _math(nt, "MULTIPLY", hammer, v1=0.72), _math(nt, "MULTIPLY", fine, v1=0.28), clamp=True)
    nt.links.new(_mix(nt, "RGBA", hammer, (0.24, 0.26, 0.29, 1.0), (0.33, 0.35, 0.38, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, height, 0.20, 0.80, 0.34, 0.46), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.14), (("Coat Weight", "Clearcoat"), 0.05)))
    _add_bump(nt, height, bsdf, 0.22, 0.00032)
    return mat


def _build_brass_casing(hero: Any) -> bpy.types.Material:
    """Gleaming 9mm Luger brass casing with crisp micro-drawn finish."""
    mat, nt, bsdf, _ = _new_mat("Mat_HP_Brass_Casing", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, (420.0, 18.0, 18.0)), 2.8, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.96, 0.74, 0.24, 1.0)), (("Metallic",), 0.99), (("Anisotropic",), 0.22), (("Coat Weight", "Clearcoat"), 0.50), (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.09, 0.13), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, 0.018, 0.00006)
    return mat


def _build_lab_steel(hero: Any) -> bpy.types.Material:
    """Smooth dark anodized brushed laboratory aluminum (ZERO diamond tread-plate chevrons)."""
    mat, nt, bsdf, _ = _new_mat("Mat_HP_Lab_Steel", principled=True)
    brush = _noise(nt, _obj_vec(nt, hero, (6.0, 260.0, 260.0)), 2.4, detail=8.0, rough=0.62).outputs["Fac"]
    macro = _noise(nt, _obj_vec(nt, hero, (1.0, 1.0, 1.0)), 6.5, detail=4.0, rough=0.50).outputs["Fac"]
    tone = _math(nt, "ADD", _math(nt, "MULTIPLY", brush, v1=0.68), _math(nt, "MULTIPLY", macro, v1=0.32), clamp=True)
    nt.links.new(_mix(nt, "RGBA", tone, (0.048, 0.056, 0.066, 1.0), (0.072, 0.084, 0.096, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, tone, 0.20, 0.80, 0.24, 0.34), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.88), (("Anisotropic",), 0.45), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.20)))
    _add_bump(nt, brush, bsdf, 0.032, 0.00010)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Engraved crisp titanium-white stencil (`Emission 0.45`) for `GOYAL S MO LAB-06`."""
    mat, nt, bsdf, _ = _new_mat("Mat_HP_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 700.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.94, 0.96, 0.99, 1.0)), (("Metallic",), 0.15), (("Roughness",), 0.28), (("Emission Color", "Emission"), (0.95, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.45)))
    _add_bump(nt, n, bsdf, 0.025, 0.00005)
    return mat


# ── Ordnance Ballistic Gel, Stretch Cavity & True Volumetric VFX ─────────────

def _build_ballistic_gel(hero: Any) -> bpy.types.Material:
    """Razor-clear optical honey-amber 10% ballistic gel (surface Fresnel glass + golden-amber Transparent BSDF)."""
    mat, nt, out = _new_mat("Mat_HP_Ballistic_Gel")
    bsdf, tr_gel = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent")
    micro = _noise(nt, _obj_vec(nt, hero), 46.0, detail=3.0, rough=0.40).outputs["Fac"]
    _set_bsdf(bsdf, (
        (("Base Color",), (0.94, 0.64, 0.22, 1.0)), (("IOR",), 1.36),
        (("Transmission Weight", "Transmission"), 0.97), (("Roughness",), 0.008),
        (("Specular IOR Level", "Specular"), 0.22), (("Coat Weight", "Clearcoat"), 0.15),
        (("Coat Roughness", "Clearcoat Roughness"), 0.012), (("Coat IOR",), 1.36),
    ))
    _add_bump(nt, micro, bsdf, 0.005, 0.00005)

    lw, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.28
    fresnel = _math(nt, "POWER", lw.outputs["Facing"], v1=2.1, clamp=True)
    nt.links.new(_mix(nt, "RGBA", fresnel, (0.97, 0.78, 0.44, 1.0), (0.95, 0.60, 0.16, 1.0)), tr_gel.inputs["Color"])
    gel_fac = _math(nt, "MULTIPLY", _map_range(nt, fresnel, 0.0, 1.0, 0.18, 0.56), _map_range(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.25), clamp=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((gel_fac, mx.inputs["Fac"]), (tr_gel.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_cavity_wall_glass(hero: Any) -> bpy.types.Material:
    """Sleek glossy-Fresnel stretch-cavity contour (`Facing^2.8`, 0.06 center -> 0.48 wet rim, ZERO milk)."""
    mat, nt, out = _new_mat("Mat_HP_Cavity_Wall_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero, (0.7, 2.2, 2.2)), 24.0, 0.014, 62.0, detail=6.0, rough=0.58, dist=1.1)
    rim_col = _mix(nt, "RGBA", _map_range(nt, turb, 0.25, 0.75, 0.0, 1.0, "SMOOTHSTEP"), (0.28, 0.90, 1.0, 1.0), (1.0, 0.70, 0.22, 1.0))
    nt.links.new(rim_col, bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (
        (("IOR",), 1.33), (("Transmission Weight", "Transmission"), 0.98), (("Roughness",), 0.012),
        (("Specular IOR Level", "Specular"), 0.52), (("Coat Weight", "Clearcoat"), 0.40), (("Coat Roughness", "Clearcoat Roughness"), 0.016),
    ))
    lw, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.28
    fresnel = _math(nt, "POWER", lw.outputs["Facing"], v1=2.8, clamp=True)
    if "Emission Color" in bsdf.inputs:
        nt.links.new(rim_col, bsdf.inputs["Emission Color"])
        nt.links.new(_math(nt, "MULTIPLY", fresnel, v1=0.45, clamp=True), bsdf.inputs["Emission Strength"])
    _add_bump(nt, turb, bsdf, 0.060, 0.00018)
    edge_fac = _math(nt, "MULTIPLY", _map_range(nt, fresnel, 0.0, 1.0, 0.06, 0.48), _map_range(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.35), clamp=True)
    tr_clear, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_clear.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    for src, dst in ((edge_fac, mx.inputs["Fac"]), (tr_clear.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_hydraulic_jet_vol(hero: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` glowing amber-cyan hydraulic fluid & cavitation mist."""
    mat, nt, out = _new_mat("Mat_HP_Hydraulic_Jet_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 44.0, 0.014, 98.0, detail=8.0, rough=0.65, dist=1.65)
    turb_s = _map_range(nt, turb, 0.28, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    dist = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(0.62, 1.0, 1.0)))
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.16, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.06, 0.34, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.62), clamp=True), 0.0, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_math(nt, "MULTIPLY", billow, _mix(nt, "FLOAT", turb_s, 72.0, 185.0)), vol.inputs["Density"])
    nt.links.new(_mix(nt, "RGBA", core, (0.38, 0.88, 1.0, 1.0), (1.0, 0.72, 0.24, 1.0)), vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = 0.48
    em_mask = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=1.35, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.45, 1.15, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mask, v1=4.8), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=1.5, clamp=True), (0.28, 0.84, 1.0, 1.0), (1.0, 0.62, 0.16, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_cavitation_flash(hero: Any) -> bpy.types.Material:
    """Sonoluminescence cavitation collapse amber-white flash (`FlashStrength` Value node, shadow bypass)."""
    mat, nt, out = _new_mat("Mat_HP_Cavitation_Flash")
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.label, val.outputs[0].default_value = "FlashStrength", "FlashStrength", 0.0
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 52.0, 0.012, 110.0, detail=7.0, rough=0.62, dist=1.45)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.40
    core = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.8, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=2.1, clamp=True), (1.0, 0.62, 0.18, 1.0), (1.0, 0.94, 0.78, 1.0)), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", val.outputs[0], _math(nt, "MULTIPLY", core, _map_range(nt, turb, 0.22, 0.80, 0.65, 1.35, "SMOOTHSTEP"))), em.inputs["Strength"])
    vis = _math(nt, "MULTIPLY", _map_range(nt, val.outputs[0], 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"), _math(nt, "MULTIPLY", core, _map_range(nt, turb, 0.25, 0.78, 0.55, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 9 AgX-calibrated surface, ballistic-gel & true volumetric materials."""
    hero = _pick_hero_root(local_roots)
    return {
        "copper_jacket": _build_copper_jacket(hero),
        "lead_core": _build_lead_core(hero),
        "brass_casing": _build_brass_casing(hero),
        "ballistic_gel": _build_ballistic_gel(hero),
        "cavity_wall_glass": _build_cavity_wall_glass(hero),
        "hydraulic_jet_vol": _build_hydraulic_jet_vol(hero),
        "cavitation_flash": _build_cavitation_flash(hero),
        "lab_steel": _build_lab_steel(hero),
        "brand_white": _build_brand_white(hero),
    }
