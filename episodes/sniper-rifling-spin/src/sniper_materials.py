"""sniper_materials.py — Episode #3 (`sniper-rifling-spin`) Cinema PBR, Optical Glass & Volumetric Shaders.

Blender 5.3.0 Cycles safe: exact `ShaderNodeMix` indices (`[2]/[3]` FLOAT, `[6]/[7]` RGBA -> `[2]`),
local-space `TexCoord.Object`, tactical VDI-30 composite fiberglass, and 2-stage domain-warped 3D `Noise` volumes.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import sniper_contract as C  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    return None if not local_roots else (local_roots["hero"] if local_roots.get("hero") is not None else next((v for v in local_roots.values() if v is not None), None))

def _new_mat(name: str, principled: bool = False) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled") if principled else None
    if bsdf is not None: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def _set_bsdf(bsdf: Any, props: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in props:
        for nm in names:
            if nm in bsdf.inputs: bsdf.inputs[nm].default_value = val; break

def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    if scale is None: return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]

def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
    return ns

def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    if s0 is not None: nt.links.new(s0, m.inputs[0])
    elif v0 is not None: m.inputs[0].default_value = float(v0)
    if s1 is not None: nt.links.new(s1, m.inputs[1])
    elif v1 is not None: m.inputs[1].default_value = float(v1)
    return m.outputs["Value"]

def _vmath(nt: Any, op: str, s0: Any = None, s1: Any = None, v1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    if s0 is not None: nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif v1 is not None: vm.inputs[1].default_value = v1
    if scale is not None and "Scale" in vm.inputs: vm.inputs["Scale"].default_value = float(scale)
    return vm

def _map(nt: Any, sock: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix_f(nt: Any, fac: float = 0.5, a: float = 0.0, b: float = 1.0) -> tuple[Any, Any, Any, Any]:
    """Blender 5.3 safe FLOAT `ShaderNodeMix` (`inputs[0], [2], [3] -> outputs[0]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs[0].default_value, mx.inputs[2].default_value, mx.inputs[3].default_value = float(fac), float(a), float(b)
    return mx.inputs[0], mx.inputs[2], mx.inputs[3], mx.outputs[0]

def _mix_c(nt: Any, fac: float = 0.5, a: RGBA = (0.0, 0.0, 0.0, 1.0), b: RGBA = (1.0, 1.0, 1.0, 1.0), blend: str = "MIX") -> tuple[Any, Any, Any, Any]:
    """Blender 5.3 safe RGBA `ShaderNodeMix` (`inputs[0], [6], [7] -> outputs[2]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", blend
    mx.inputs[0].default_value, mx.inputs[6].default_value, mx.inputs[7].default_value = float(fac), a, b
    return mx.inputs[0], mx.inputs[6], mx.inputs[7], mx.outputs[2]

def _bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _transparent_shadow_bypass(nt: Any, out: Any, fac: Any, shader: Any, tr_rgba: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Mix `Transparent BSDF` with shader and bypass `LightPath.Is Shadow Ray` to pure white Transparent."""
    tr_v, m_v = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_v.inputs["Color"].default_value = tr_rgba
    nt.links.new(fac, m_v.inputs["Fac"]); nt.links.new(tr_v.outputs["BSDF"], m_v.inputs[1]); nt.links.new(shader, m_v.inputs[2])
    lp, tr_s, m_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_s.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], m_s.inputs["Fac"])
    nt.links.new(m_v.outputs["Shader"], m_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], m_s.inputs[2])
    nt.links.new(m_s.outputs["Shader"], out.inputs["Surface"])

# ── Hard-Surface, Rifling, Ballistic & Stencil Materials ─────────────────────

def _build_rifle_chassis(hero: Any) -> bpy.types.Material:
    """Tactical matte olive-drab VDI-30 pebbled composite fiberglass sniper stock (ZERO diamond plate / Voronoi)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Sniper_Rifle_Chassis", principled=True)
    vec = _obj_vec(nt, hero)
    pebble_coarse = _noise(nt, vec, 520.0, detail=8.0, rough=0.64).outputs["Fac"]
    pebble_fine = _noise(nt, vec, 1650.0, detail=6.0, rough=0.68).outputs["Fac"]
    macro = _noise(nt, vec, 36.0, detail=4.0, rough=0.55).outputs["Fac"]

    # Deep olive-charcoal (0.055, 0.068, 0.052) composite fiberglass with subtle resin mottling + local AO
    f_var, _, _, olive_var = _mix_c(nt, a=(0.045, 0.056, 0.043, 1.0), b=(0.065, 0.080, 0.061, 1.0))
    nt.links.new(_map(nt, macro, 0.25, 0.75, 0.0, 1.0, "SMOOTHSTEP"), f_var)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, True, 0.025
    f_ao, _, ao_b, col = _mix_c(nt, a=(0.024, 0.030, 0.023, 1.0))
    nt.links.new(_map(nt, ao.outputs["AO"], 0.22, 0.92, 0.0, 1.0, "SMOOTHSTEP"), f_ao)
    nt.links.new(olive_var, ao_b); nt.links.new(col, bsdf.inputs["Base Color"])

    # Matte VDI-30 composite roughness (0.56..0.68) + dual-scale micro-pebble Noise relief
    _, r_a, r_b, r_mix = _mix_f(nt, fac=0.45)
    nt.links.new(pebble_coarse, r_a); nt.links.new(macro, r_b)
    nt.links.new(_map(nt, r_mix, 0.22, 0.78, 0.56, 0.68), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, (
        (("Metallic",), 0.08),
        (("Specular IOR Level", "Specular"), 0.38),
        (("IOR",), 1.49),
    ))
    _, p_a, p_b, pebble_h = _mix_f(nt, fac=0.35)
    nt.links.new(pebble_coarse, p_a); nt.links.new(pebble_fine, p_b)
    _bump(nt, pebble_h, bsdf, 0.26, 0.00045)
    return mat

def _build_steel_machined(hero: Any) -> bpy.types.Material:
    """Fluted dark nitride sniper bolt, scope rings & machined muzzle brake."""
    mat, nt, bsdf, _ = _new_mat("Mat_Sniper_Steel_Machined", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, (12.0, 260.0, 260.0)), 3.6, detail=7.0).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 12, True, 0.012
    f_c, _, _, col = _mix_c(nt, a=(0.032, 0.036, 0.044, 1.0), b=(0.095, 0.104, 0.120, 1.0))
    nt.links.new(_map(nt, ao.outputs["AO"], 0.25, 0.95, 0.0, 1.0, "SMOOTHSTEP"), f_c)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(_map(nt, grain, 0.2, 0.8, 0.16, 0.22), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.50), (("Coat Weight", "Clearcoat"), 0.14), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    _bump(nt, grain, bsdf, 0.05, 0.00015)
    return mat

def _build_rifling_land_glow(hero: Any) -> bpy.types.Material:
    """Precision brushed steel-cyan spiral rifling lands with luminous cyan-blue edge highlight."""
    mat, nt, bsdf, _ = _new_mat("Mat_Sniper_Rifling_Land_Glow", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero, (14.0, 280.0, 280.0)), 3.8, detail=7.0, rough=0.54).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    _set_bsdf(bsdf, (
        (("Base Color",), (0.30, 0.44, 0.58, 1.0)), (("Metallic",), 0.95), (("Anisotropic",), 0.45),
        (("Coat Weight", "Clearcoat"), 0.20), (("Coat Roughness", "Clearcoat Roughness"), 0.08),
        (("Emission Color", "Emission"), (0.18, 0.58, 1.0, 1.0)),
    ))
    nt.links.new(_map(nt, grain, 0.2, 0.8, 0.12, 0.18), bsdf.inputs["Roughness"])
    nt.links.new(_map(nt, lw.outputs["Facing"], 0.0, 1.0, 0.42, 0.88, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    _bump(nt, grain, bsdf, 0.04, 0.00012)
    return mat

def _build_copper_bullet() -> bpy.types.Material:
    """Mirror-burnished `.50 BMG` copper FMJ jacket with 6 subtle rifling-engraving grooves (bullet-local)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Sniper_Copper_Bullet", principled=True)
    vec = _obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    theta = _math(nt, "ARCTAN2", s0=sep.outputs["Z"], s1=sep.outputs["Y"])
    pitch = (2.0 * math.pi * C.RIFLING_TURNS) / C.BARREL_LEN
    phase = _math(nt, "SUBTRACT", s0=_math(nt, "MULTIPLY", s0=theta, v1=float(C.RIFLING_LANDS)),
                  s1=_math(nt, "MULTIPLY", s0=sep.outputs["X"], v1=float(C.RIFLING_LANDS) * pitch))
    groove = _map(nt, _math(nt, "COSINE", s0=phase), 0.55, 0.98, 0.0, 1.0, "SMOOTHSTEP")

    grain = _noise(nt, _obj_vec(nt, None, (12.0, 260.0, 260.0)), 3.2, detail=6.0, rough=0.52).outputs["Fac"]
    f_c, _, _, col = _mix_c(nt, a=(0.90, 0.44, 0.18, 1.0), b=(0.64, 0.27, 0.10, 1.0))
    nt.links.new(groove, f_c); nt.links.new(col, bsdf.inputs["Base Color"])
    f_r, r_a, _, rough = _mix_f(nt, b=0.21)
    nt.links.new(groove, f_r); nt.links.new(_map(nt, grain, 0.2, 0.8, 0.11, 0.15), r_a); nt.links.new(rough, bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.18), (("Coat Weight", "Clearcoat"), 0.45), (("Coat Roughness", "Clearcoat Roughness"), 0.04)))
    _, h_a, h_b, h_mix = _mix_f(nt, fac=0.78)
    nt.links.new(grain, h_a); nt.links.new(_math(nt, "SUBTRACT", v0=1.0, s1=groove, clamp=True), h_b)
    _bump(nt, h_mix, bsdf, 0.14, 0.00012)
    return mat

def _build_brass_casing() -> bpy.types.Material:
    """Gleaming polished `.50 BMG` brass casing (object-local space)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Sniper_Brass_Casing", principled=True)
    grain = _noise(nt, _obj_vec(nt, None, (800.0, 14.0, 14.0)), 2.8, detail=6.0, rough=0.50).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.96, 0.74, 0.24, 1.0)), (("Metallic",), 0.99), (("Anisotropic",), 0.14),
                     (("Coat Weight", "Clearcoat"), 0.75), (("Coat Roughness", "Clearcoat Roughness"), 0.025)))
    nt.links.new(_map(nt, grain, 0.2, 0.8, 0.095, 0.125), bsdf.inputs["Roughness"])
    _bump(nt, grain, bsdf, 0.018, 0.00005)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp engraved titanium-white stencil (`Emission 0.45`) for `GOYAL S MO • .50`."""
    mat, nt, bsdf, _ = _new_mat("Mat_Sniper_Brand_White", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero), 850.0, detail=5.0).outputs["Fac"]
    _set_bsdf(bsdf, (
        (("Base Color",), (0.92, 0.95, 0.98, 1.0)), (("Metallic",), 0.30),
        (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.18),
        (("Emission Color", "Emission"), (0.92, 0.95, 1.0, 1.0)), (("Emission Strength",), 0.45),
    ))
    nt.links.new(_map(nt, grain, 0.2, 0.8, 0.26, 0.34), bsdf.inputs["Roughness"])
    _bump(nt, grain, bsdf, 0.04, 0.00008)
    return mat


# ── Optical Glass, Volumetric Propellant & Aerodynamic Slipstream ────────────

def _build_crystal_rifled_barrel() -> bpy.types.Material:
    """Ultra-clear smoked sapphire-cobalt glass (`Is Shadow Ray` bypass, crisp Fresnel rim)."""
    mat, nt, _, out = _new_mat("Mat_Sniper_Crystal_Rifled_Barrel")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, (
        (("Base Color",), (0.12, 0.30, 0.88, 1.0)), (("Roughness",), 0.035),
        (("Specular IOR Level", "Specular"), 0.88), (("Coat Weight", "Clearcoat"), 1.0),
        (("Coat Roughness", "Clearcoat Roughness"), 0.020),
    ))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    edge = _map(nt, _math(nt, "POWER", s0=lw.outputs["Facing"], v1=2.05, clamp=True), 0.0, 1.0, 0.035, 0.50)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fac = _math(nt, "MULTIPLY", s0=edge, s1=_map(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.16), clamp=True)
    _transparent_shadow_bypass(nt, out, fac, bsdf.outputs["BSDF"], tr_rgba=(0.82, 0.90, 1.0, 1.0))
    return mat

def _build_propellant_vol(hero: Any) -> bpy.types.Material:
    """TRUE Cycles `ShaderNodeVolumePrincipled` fiery deep amber-gold (2-stage domain-warped 3D `Noise`)."""
    mat, nt, _, out = _new_mat("Mat_Sniper_Propellant_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    obj_vec = _obj_vec(nt, hero)
    sub_g = _vmath(nt, "SUBTRACT", s0=nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], v1=(0.5, 0.5, 0.5)).outputs["Vector"]
    dist = _vmath(nt, "LENGTH", s0=_vmath(nt, "MULTIPLY", s0=sub_g, v1=(0.75, 1.0, 1.0)).outputs["Vector"]).outputs["Value"]

    # 2-stage organic 3D domain-warped Noise turbulence (ZERO Voronoi!)
    warp_c = _vmath(nt, "SUBTRACT", s0=_noise(nt, obj_vec, 28.0, detail=4.0, rough=0.58).outputs["Color"], v1=(0.5, 0.5, 0.5)).outputs["Vector"]
    warped = _vmath(nt, "ADD", s0=obj_vec, s1=_vmath(nt, "SCALE", s0=warp_c, scale=0.045).outputs["Vector"]).outputs["Vector"]
    turb = _noise(nt, warped, 78.0, detail=8.0, rough=0.64, dist=1.45).outputs["Fac"]
    turb_s = _map(nt, turb, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")

    outer_r = _math(nt, "SUBTRACT", v0=1.0, s1=_map(nt, dist, 0.18, 0.47, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core_r = _math(nt, "SUBTRACT", v0=1.0, s1=_map(nt, dist, 0.08, 0.35, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    erode = _math(nt, "MULTIPLY", s0=_math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.66)
    mask = _map(nt, _math(nt, "SUBTRACT", s0=outer_r, s1=erode, clamp=True), 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", s0=core_r, v1=0.86, clamp=True), clamp=True)

    f_d, _, _, d_pk = _mix_f(nt, a=120.0, b=255.0)
    nt.links.new(turb_s, f_d)
    nt.links.new(_math(nt, "MULTIPLY", s0=_math(nt, "MULTIPLY", s0=mask, s1=hollow), s1=d_pk), vol.inputs["Density"])
    f_sc, _, _, scat = _mix_c(nt, a=(0.08, 0.05, 0.03, 1.0), b=(0.98, 0.44, 0.015, 1.0))
    nt.links.new(core_r, f_sc); nt.links.new(scat, vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = 0.42
    c_turb = _math(nt, "MULTIPLY", s0=_math(nt, "POWER", s0=core_r, v1=1.30, clamp=True),
                   s1=_map(nt, turb, 0.24, 0.78, 0.58, 1.18, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", s0=c_turb, v1=16.0), vol.inputs["Emission Strength"])
    f_em, _, _, em_c = _mix_c(nt, a=(1.0, 0.36, 0.01, 1.0), b=(1.0, 0.68, 0.04, 1.0))
    nt.links.new(_math(nt, "POWER", s0=core_r, v1=1.70, clamp=True), f_em)
    nt.links.new(em_c, vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_slipstream_ribbon(hero: Any) -> bpy.types.Material:
    """Translucent luminous icy-cyan aerodynamic vortex ribbon (`Is Shadow Ray` bypass, `Facing` edge fade)."""
    mat, nt, _, out = _new_mat("Mat_Sniper_Slipstream_Ribbon")
    wisps = _noise(nt, _obj_vec(nt, hero, (8.0, 42.0, 42.0)), 4.5, detail=5.0, rough=0.52, dist=1.10).outputs["Fac"]
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    soft = _math(nt, "POWER", s0=_math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.25, clamp=True)
    opac = _math(nt, "MULTIPLY", s0=_map(nt, soft, 0.06, 0.94, 0.03, 0.74, "SMOOTHSTEP"),
                 s1=_map(nt, wisps, 0.22, 0.80, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    f_c, _, _, em_c = _mix_c(nt, a=(0.35, 0.78, 1.0, 1.0), b=(0.74, 0.94, 1.0, 1.0))
    nt.links.new(_map(nt, wisps, 0.35, 0.85, 0.0, 0.45, "SMOOTHSTEP"), f_c)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em_c, em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.8
    _transparent_shadow_bypass(nt, out, opac, em.outputs["Emission"])
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 9 Cycles + AgX materials for Episode #3 (`sniper-rifling-spin`)."""
    hero = _pick_hero_root(local_roots)
    return {
        "rifle_chassis": _build_rifle_chassis(hero),
        "steel_machined": _build_steel_machined(hero),
        "crystal_rifled_barrel": _build_crystal_rifled_barrel(),
        "rifling_land_glow": _build_rifling_land_glow(hero),
        "copper_bullet": _build_copper_bullet(),
        "brass_casing": _build_brass_casing(),
        "brand_white": _build_brand_white(hero),
        "propellant_vol": _build_propellant_vol(hero),
        "slipstream_ribbon": _build_slipstream_ribbon(hero),
    }
