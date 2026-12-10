"""vector_materials.py — V19 AgX Photoreal PBR, Sapphire Side Cover & Volumetric Blast/Smoke
for Episode #8 `kriss-vector-recoil` (Blender 5.3.0 Cycles, STRICT <= 330 lines).

Blender 5.3 safe `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
ZERO `ShaderNodeTexVoronoi`; 100% local-space (`TexCoord.Object` bound to `local_roots["hero"]`
for hero/VFX meshes and per-part local Object space for articulating internal components).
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
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else "Vector"]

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

def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


def _bevel_edge_mask(nt: Any, radius: float, lo: float = 0.008, hi: float = 0.085, max_out: float = 1.0) -> Any:
    """Per-pixel true chamfer/edge mask via `1 - dot(Bevel.Normal, Geometry.Normal)` (ZERO flat-face bleed)."""
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 4, float(radius)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_n = _vmath(nt, "DOT_PRODUCT", bev.outputs["Normal"], s1=geom.outputs["Normal"])
    return _map_range(nt, _math(nt, "SUBTRACT", v0=1.0, s1=dot_n, clamp=True), lo, hi, 0.0, max_out, "SMOOTHSTEP")


# ── Receiver Polymer, Parkerized Steel, Sapphire Glass & Super-V Metals ──────

def _build_fde_polymer(hero: Any) -> bpy.types.Material:
    """KRISS Vector authentic tactical Flat Dark Earth (FDE) coyote-tan VDI-30 pebbled polymer."""
    mat, nt, bsdf, _ = _new_mat("Mat_Vector_FDE_Polymer", principled=True)
    vec = _obj_vec(nt, hero)
    macro_n = _noise(nt, vec, 26.0, detail=5.0, rough=0.58).outputs["Fac"]
    pebble = _math(nt, "ADD", _math(nt, "MULTIPLY", _noise(nt, vec, 640.0, detail=10.0, rough=0.72).outputs["Fac"], v1=0.68), _math(nt, "MULTIPLY", _noise(nt, vec, 1280.0, detail=6.0, rough=0.62).outputs["Fac"], v1=0.32), clamp=True)
    base_col = _mix(nt, "RGBA", macro_n, (0.145, 0.098, 0.052, 1.0), (0.185, 0.128, 0.070, 1.0))
    edge = _bevel_edge_mask(nt, 0.0020, 0.010, 0.090, 0.35)
    nt.links.new(_mix(nt, "RGBA", edge, (0.165, 0.112, 0.060, 1.0), (0.265, 0.195, 0.120, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", edge, 0.50, 0.38, a_sock=_map_range(nt, pebble, 0.20, 0.80, 0.47, 0.54)), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.36), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, pebble, bsdf, 0.30, 0.00050)
    return mat

def _build_black_steel(hero: Any) -> bpy.types.Material:
    """Jet-black parkerized tactical steel with CNC micro-grain, cavity AO & crisp per-pixel worn silver edges."""
    mat, nt, bsdf, _ = _new_mat("Mat_Vector_Black_Steel", principled=True)
    vec = _obj_vec(nt, hero)
    cnc = _noise(nt, _obj_vec(nt, hero, (22.0, 260.0, 260.0)), 3.6, detail=8.0, rough=0.58).outputs["Fac"]
    park = _noise(nt, vec, 420.0, detail=8.0, rough=0.64).outputs["Fac"]
    grain = _math(nt, "ADD", _math(nt, "MULTIPLY", cnc, v1=0.60), _math(nt, "MULTIPLY", park, v1=0.40), clamp=True)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.045
    ao_fac = _map_range(nt, ao.outputs["AO"], 0.20, 1.0, 0.0, 1.0, "SMOOTHSTEP")
    steel_tone = _mix(nt, "RGBA", grain, (0.018, 0.021, 0.026, 1.0), (0.032, 0.035, 0.041, 1.0))
    base_col = _mix(nt, "RGBA", ao_fac, (0.007, 0.008, 0.011, 1.0), (0.028, 0.031, 0.036, 1.0), b_sock=steel_tone)
    base_rough = _map_range(nt, grain, 0.20, 0.80, 0.24, 0.34)
    chip_n = _noise(nt, vec, 240.0, detail=7.0, rough=0.60).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _bevel_edge_mask(nt, 0.0018, 0.008, 0.085, 1.0), _map_range(nt, chip_n, 0.25, 0.80, 0.25, 0.72), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.028, 0.031, 0.036, 1.0), (0.48, 0.52, 0.58, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wear, 0.29, 0.15, a_sock=base_rough), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.45), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, grain, bsdf, 0.055, 0.00014)
    return mat

def _build_sapphire_side_cover() -> bpy.types.Material:
    """Ultra-clear smoked sapphire cutaway side cover (`Facing^1.95` crisp rim + `Is Shadow Ray` bypass)."""
    mat, nt, out = _new_mat("Mat_Vector_Sapphire_Side_Cover")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.03, 0.12, 0.38, 1.0)), (("Roughness",), 0.025), (("Specular IOR Level", "Specular"), 0.90), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.015)))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.24
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=2.15, clamp=True), 0.0, 1.0, 0.012, 0.46)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.12), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.93, 0.96, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat

def _build_superv_cam_gold() -> bpy.types.Material:
    """Precision 24K titanium-nitride machined Super-V V-track guide rails & pivoting slider arm."""
    mat, nt, bsdf, _ = _new_mat("Mat_Vector_SuperV_Cam_Gold", principled=True)
    grain = _noise(nt, _obj_vec(nt, None, (12.0, 260.0, 260.0)), 3.2, detail=7.0, rough=0.52).outputs["Fac"]
    chamfer = _bevel_edge_mask(nt, 0.0014, 0.008, 0.085, 0.45)
    nt.links.new(_mix(nt, "RGBA", chamfer, (0.94, 0.64, 0.13, 1.0), (1.0, 0.84, 0.36, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, 0.12, 0.18), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.99), (("Anisotropic",), 0.50), (("Coat Weight", "Clearcoat"), 0.24), (("Coat Roughness", "Clearcoat Roughness"), 0.06)))
    _add_bump(nt, grain, bsdf, 0.032, 0.00010)
    return mat

def _build_tungsten_counterweight() -> bpy.types.Material:
    """Heavy brushed tungsten-chrome counterweight with micro-milled vertical grooves & cyan-amber chamfers."""
    mat, nt, bsdf, _ = _new_mat("Mat_Vector_Tungsten_Counterweight", principled=True)
    grooves = nt.nodes.new("ShaderNodeTexWave")
    grooves.wave_type, grooves.bands_direction = "BANDS", "X"
    grooves.inputs["Scale"].default_value, grooves.inputs["Distortion"].default_value = 48.0, 0.75
    grooves.inputs["Detail"].default_value, grooves.inputs["Detail Scale"].default_value = 3.0, 2.0
    nt.links.new(_obj_vec(nt, None), grooves.inputs["Vector"])
    brush = _noise(nt, _obj_vec(nt, None, (220.0, 220.0, 14.0)), 3.0, detail=7.0, rough=0.55).outputs["Fac"]
    height = _math(nt, "ADD", _math(nt, "MULTIPLY", grooves.outputs["Fac"], v1=0.55), _math(nt, "MULTIPLY", brush, v1=0.45), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    chamfer = _bevel_edge_mask(nt, 0.0018, 0.008, 0.085, 0.55)
    tint = _mix(nt, "RGBA", lw.outputs["Facing"], (0.62, 0.86, 0.98, 1.0), (0.98, 0.78, 0.42, 1.0))
    nt.links.new(_mix(nt, "RGBA", chamfer, (0.58, 0.62, 0.68, 1.0), (0.80, 0.84, 0.88, 1.0), b_sock=tint), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", chamfer, 0.17, 0.11, a_sock=_map_range(nt, height, 0.18, 0.82, 0.14, 0.20)), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.98), (("Anisotropic",), 0.55), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.07)))
    _add_bump(nt, height, bsdf, 0.055, 0.00014)
    return mat

def _build_machined_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00012)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp engraved titanium-white stencil (`Emission 0.45`) for `GOYAL S MO SUPER-V`."""
    mat, nt, bsdf, _ = _new_mat("Mat_Vector_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 740.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.94, 0.96, 0.99, 1.0)), (("Metallic",), 0.16), (("Roughness",), 0.28), (("Emission Color", "Emission"), (0.95, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.45)))
    _add_bump(nt, n, bsdf, 0.025, 0.00006)
    return mat


# ── True Cycles Volumetric Fire & Wispy Gunsmoke (Surface Unlinked) ──────────

def _build_blast_fire_vol(hero: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` AgX molten amber-gold muzzle flash & chamber ignition."""
    mat, nt, out = _new_mat("Mat_Vector_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 42.0, 0.016, 88.0, detail=8.0, rough=0.65, dist=1.60)
    turb_s = _map_range(nt, turb, 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.68)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.15, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.06, 0.34, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.64), clamp=True), 0.0, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=0.78, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, 95.0, 210.0)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.96, 0.44, 0.018, 1.0), 0.44
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=1.45, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.54, 1.15, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=12.5), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=1.75, clamp=True), (1.0, 0.36, 0.01, 1.0), (1.0, 0.68, 0.04, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_blast_smoke_vol(hero: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` wispy dark-slate translucent gunsmoke wake (2-stage 3D Noise)."""
    mat, nt, out = _new_mat("Mat_Vector_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 28.0, 0.022, 68.0, detail=9.0, rough=0.66, dist=1.75)
    turb_s = _map_range(nt, turb, 0.36, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.58)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.14, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    wisp = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.72), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.08, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.38, 0.33, 0.28, 1.0)
    el[1].position, el[1].color = 1.00, (0.24, 0.25, 0.27, 1.0)
    el.new(0.42).color = (0.32, 0.31, 0.30, 1.0)
    nt.links.new(cool_t, ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, _map_range(nt, turb_s, 0.0, 1.0, 0.28, 0.90)), _mix(nt, "FLOAT", cool_t, 10.0, 3.0)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.48, (1.0, 0.46, 0.025, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True)), v1=0.04), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 11 AgX-calibrated surface, sapphire glass & true volumetric materials for `kriss-vector-recoil`."""
    hero = _pick_hero_root(local_roots)
    return {
        "vector_fde_polymer": _build_fde_polymer(hero),
        "vector_black_steel": _build_black_steel(hero),
        "sapphire_side_cover": _build_sapphire_side_cover(),
        "superv_cam_gold": _build_superv_cam_gold(),
        "tungsten_counterweight": _build_tungsten_counterweight(),
        "spring_steel": _build_machined_metal("Mat_Vector_Spring_Steel", (0.34, 0.40, 0.50, 1.0), 0.96, 0.18, 0.24, 0.40, 0.16, 0.10, (16.0, 210.0, 210.0), 0.032),
        "brass_casing": _build_machined_metal("Mat_Vector_Brass_Casing", (0.96, 0.74, 0.24, 1.0), 0.99, 0.09, 0.11, 0.22, 0.50, 0.03, (440.0, 18.0, 18.0), 0.014),
        "copper_bullet": _build_machined_metal("Mat_Vector_Copper_Bullet", (0.90, 0.44, 0.18, 1.0), 0.99, 0.12, 0.14, 0.28, 0.35, 0.05, (16.0, 240.0, 240.0), 0.018),
        "brand_white": _build_brand_white(hero),
        "blast_fire_vol": _build_blast_fire_vol(hero),
        "blast_smoke_vol": _build_blast_smoke_vol(hero),
    }
