"""tracer_materials.py — Episode #9 (`tracer-bullet-glow`) Nocturnal Cinema PBR, Cutaway Glass & Volumetric Fire.

Blender 5.3.0 Cycles safe: exact `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA),
100% local-space `TexCoord.Object` / `Generated`, ZERO `ShaderNodeTexVoronoi`, ZERO tread-plate `metal_plate`,
and 2-stage domain-warped 3D `Noise` volumes. Exposes `build_all_materials(local_roots) -> dict[str, Any]`.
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

import tracer_contract as C  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Blender 5.3 Safe Shader-Node Helpers ─────────────────────────────────────

def _pick_root(local_roots: dict[str, Any] | None, *keys: str, fallback_any: bool = True) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None) if fallback_any else None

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

def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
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

def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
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
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]

def _add_bump(nt: Any, height: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _shadow_bypass(nt: Any, vis_shader: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray` to pure white `Transparent BSDF` on glass & optical FX."""
    lp, tr_s, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_s.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (vis_shader, bypass.inputs[1]), (tr_s.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)

def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.55) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.56, dist=0.70).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


# ── Hard-Surface Metals, Paint & Cutaway Pyrotechnic Charges ─────────────────

def _build_midnight_barrel_steel(hero: Any) -> bpy.types.Material:
    """Dark fluted Parkerized midnight rifle steel: CNC lathe micro-bump + `Pointiness` cool silver wear."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Midnight_Barrel_Steel", principled=True)
    lathe = _noise(nt, _obj_vec(nt, hero, (420.0, 14.0, 14.0)), 2.6, detail=7.0, rough=0.56).outputs["Fac"]
    grain = _noise(nt, _obj_vec(nt, hero), 260.0, detail=8.0, rough=0.64).outputs["Fac"]
    micro = _mix(nt, "FLOAT", 0.45, 0.0, 0.0, a_sock=lathe, b_sock=grain)
    base_col = _mix(nt, "RGBA", grain, (0.036, 0.041, 0.050, 1.0), (0.054, 0.059, 0.070, 1.0))
    base_rough = _map_range(nt, micro, 0.20, 0.80, 0.20, 0.32)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = _noise(nt, _obj_vec(nt, hero), 170.0, detail=7.0, rough=0.60).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.512, 0.568, 0.0, 1.0, "SMOOTHSTEP"),
                 _map_range(nt, chip, 0.28, 0.82, 0.20, 0.60), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.045, 0.050, 0.060, 1.0), (0.54, 0.58, 0.66, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wear, 0.26, 0.16, a_sock=base_rough), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.50), (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    _add_bump(nt, micro, bsdf, 0.075, 0.00018)
    return mat

def _build_machined_metal(
    name: str, root: Any, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float,
    aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float, bump_d: float = 0.00009,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, root, brush), 3.0, detail=7.0, rough=0.54).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso),
                     (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, bump_d)
    return mat

def _build_crimson_tip_paint(root: Any) -> bpy.types.Material:
    """Signature M17 matte-satin military crimson tip paint (`Base (0.68, 0.025, 0.025)`, `Rough 0.28`, `Coat 0.35`)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Crimson_Tip_Paint", principled=True)
    stipple = _noise(nt, _obj_vec(nt, root), 520.0, detail=6.0, rough=0.60).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.68, 0.025, 0.025, 1.0)), (("Metallic",), 0.04),
                     (("Specular IOR Level", "Specular"), 0.52), (("Coat Weight", "Clearcoat"), 0.35), (("Coat Roughness", "Clearcoat Roughness"), 0.15)))
    nt.links.new(_map_range(nt, stipple, 0.20, 0.80, 0.25, 0.31), bsdf.inputs["Roughness"])
    _add_bump(nt, stipple, bsdf, 0.035, 0.00008)
    return mat

def _build_chemical_charge(
    name: str, root: Any, val_name: str, base_lo: RGBA, base_hi: RGBA, r_lo: float, r_hi: float,
    bump_s: float, em_lo: RGBA, em_hi: RGBA, peak_strength: float,
) -> bpy.types.Material:
    """Pressed pyrotechnic compound with named `ShaderNodeValue` (`0..1`) driving incandescent glow."""
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    coarse = _noise(nt, _obj_vec(nt, root), 380.0, detail=8.0, rough=0.72).outputs["Fac"]
    fine = _noise(nt, _obj_vec(nt, root), 1050.0, detail=6.0, rough=0.68).outputs["Fac"]
    gran = _mix(nt, "FLOAT", 0.42, 0.0, 0.0, a_sock=coarse, b_sock=fine)
    gv = nt.nodes.new("ShaderNodeValue")
    gv.name, gv.label, gv.outputs[0].default_value = val_name, val_name, 0.0
    glow = _map_range(nt, gv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    nt.links.new(_mix(nt, "RGBA", gran, base_lo, base_hi), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, gran, 0.20, 0.80, r_lo, r_hi), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.06), (("Specular IOR Level", "Specular"), 0.38)))
    hot_t = _math(nt, "MULTIPLY", _math(nt, "POWER", glow, v1=1.35, clamp=True), _map_range(nt, gran, 0.22, 0.82, 0.60, 1.15), clamp=True)
    nt.links.new(_mix(nt, "RGBA", hot_t, em_lo, em_hi), bsdf.inputs["Emission Color"])
    em_mod = _math(nt, "MULTIPLY", glow, _map_range(nt, gran, 0.20, 0.80, 0.82, 1.18))
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=peak_strength), bsdf.inputs["Emission Strength"])
    _add_bump(nt, gran, bsdf, bump_s, 0.00024)
    return mat

def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Engraved titanium-white stencil (`Emission 0.45`) for `GOYAL S MO .50 TRACER`."""
    mat, nt, bsdf, _ = _new_mat("Mat_Tracer_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 760.0, detail=5.0, rough=0.54).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.93, 0.95, 0.98, 1.0)), (("Metallic",), 0.20), (("Roughness",), 0.28),
                     (("Emission Color", "Emission"), (0.94, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.45)))
    _add_bump(nt, n, bsdf, 0.024, 0.00006)
    return mat


# ── Sapphire Cutaway Glass, Aerial Laser Streak & True Cycles Volumes ────────

def _build_sapphire_barrel_cutaway() -> bpy.types.Material:
    """Crystal-clear smoked midnight-sapphire cutaway glass (`Facing^2.0` moonlight rim + shadow bypass)."""
    mat, nt, out = _new_mat("Mat_Tracer_Sapphire_Cutaway")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    rim_pow = _math(nt, "POWER", lw.outputs["Facing"], v1=2.0, clamp=True)
    _set_bsdf(bsdf, ((("Base Color",), (0.10, 0.28, 0.88, 1.0)), (("Roughness",), 0.032), (("Specular IOR Level", "Specular"), 0.90),
                     (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.018), (("Emission Color", "Emission"), (0.36, 0.64, 1.0, 1.0))))
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], v1=3.0, clamp=True), v1=0.14), bsdf.inputs["Emission Strength"])
    rim = _map_range(nt, rim_pow, 0.0, 1.0, 0.035, 0.52)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.15), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.78, 0.86, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat

def _build_laser_streak_mat(root: Any) -> bpy.types.Material:
    """Blazing incandescent crimson-red aerial tracer streak + spark trail (`Strength 24.0`, axial edge fade)."""
    mat, nt, out = _new_mat("Mat_Tracer_Laser_Streak")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    axial = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.30, 0.0, 1.0, "SMOOTHSTEP"),
                  _map_range(nt, sep.outputs["X"], 0.94, 1.0, 1.0, 0.55, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    radial = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.35, clamp=True)
    turb = _noise(nt, _obj_vec(nt, root, (4.0, 34.0, 34.0)), 3.8, detail=5.0, rough=0.55, dist=0.8).outputs["Fac"]
    opac = _math(nt, "MULTIPLY", axial, _math(nt, "MULTIPLY", radial, _map_range(nt, turb, 0.18, 0.85, 0.72, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    core_hot = _math(nt, "POWER", _math(nt, "MULTIPLY", axial, radial, clamp=True), v1=2.4, clamp=True)
    nt.links.new(_mix(nt, "RGBA", core_hot, (1.0, 0.07, 0.03, 1.0), (1.0, 0.55, 0.42, 1.0)), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _map_range(nt, turb, 0.20, 0.80, 0.88, 1.12), v1=24.0), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((opac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat

def _build_fire_vol(
    name: str, root: Any, stretch: VEC3, s1: float, amp: float, s2: float, x_w: float, core_hi: float,
    hollow_w: float, dens_lo: float, dens_hi: float, scat_lo: RGBA, scat_hi: RGBA, aniso: float,
    em_pow: float, em_str: float, col_outer: RGBA, col_core: RGBA, col_pow: float,
) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` (`Surface` unlinked) with 2-stage domain-warped 3D `Noise`."""
    mat, nt, out = _new_mat(name)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, stretch), s1, amp, s2, detail=8.0, rough=0.65, dist=1.55)
    turb_s = _map_range(nt, turb, 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    sub_g = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    dist = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub_g, vec1=(float(x_w), 1.0, 1.0)))
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.16, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.06, core_hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.64)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, erode, clamp=True), 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=hollow_w, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, dens_lo, dens_hi)), vol.inputs["Density"])
    nt.links.new(_mix(nt, "RGBA", core, scat_lo, scat_hi), vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = float(aniso)
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=em_pow, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.56, 1.18, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=em_str), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=col_pow, clamp=True), col_outer, col_core), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 12 AgX-calibrated nocturnal PBR, cutaway glass, streak & volumetric materials for `tracer-bullet-glow`."""
    hero = _pick_root(local_roots, "hero", "rifle", "barrel")
    bullet_root = _pick_root(local_roots, "bullet", fallback_any=False)
    flare_root = _pick_root(local_roots, "flare", "bullet", fallback_any=False)
    core_white: RGBA = (*C.STRONTIUM_CORE_RGB, 1.0)
    return {
        "midnight_barrel_steel": _build_midnight_barrel_steel(hero),
        "sapphire_barrel_cutaway": _build_sapphire_barrel_cutaway(),
        "copper_jacket": _build_machined_metal("Mat_Tracer_Copper_Jacket", bullet_root, (0.90, 0.44, 0.18, 1.0), 0.99, 0.12, 0.17, 0.40, 0.35, 0.04, (14.0, 260.0, 260.0), 0.025),
        "crimson_tip_paint": _build_crimson_tip_paint(bullet_root),
        "lead_steel_core": _build_machined_metal("Mat_Tracer_Lead_Steel_Core", bullet_root, (0.24, 0.26, 0.30, 1.0), 0.90, 0.29, 0.35, 0.28, 0.06, 0.24, (180.0, 45.0, 45.0), 0.060, 0.00012),
        "sub_igniter_pellet": _build_chemical_charge(
            "Mat_Tracer_Sub_Igniter_Pellet", bullet_root, "IgniterGlow", (0.50, 0.41, 0.25, 1.0), (0.66, 0.55, 0.35, 1.0),
            0.67, 0.77, 0.28, (1.0, 0.46, 0.06, 1.0), (1.0, 0.92, 0.76, 1.0), 14.0,
        ),
        "strontium_charge": _build_chemical_charge(
            "Mat_Tracer_Strontium_Charge", bullet_root, "StrontiumGlow", (0.30, 0.11, 0.11, 1.0), (0.46, 0.17, 0.17, 1.0),
            0.73, 0.83, 0.40, (1.0, 0.08, 0.03, 1.0), (1.0, 0.92, 0.85, 1.0), 28.0,
        ),
        "brass_casing": _build_machined_metal("Mat_Tracer_Brass_Casing", None, (0.96, 0.74, 0.24, 1.0), 0.99, 0.085, 0.115, 0.22, 0.50, 0.03, (600.0, 14.0, 14.0), 0.016, 0.00005),
        "brand_white": _build_brand_white(hero),
        "strontium_flare_vol": _build_fire_vol(
            "Mat_Tracer_Strontium_Flare_Vol", flare_root, (0.55, 1.35, 1.35), 24.0, 0.022, 62.0, 0.56, 0.34, 0.80,
            70.0, 195.0, (0.36, 0.035, 0.028, 1.0), (1.0, 0.08, 0.04, 1.0), 0.52, 1.25, 24.0, (1.0, 0.06, 0.025, 1.0), core_white, 1.80,
        ),
        "laser_streak_mat": _build_laser_streak_mat(flare_root),
        "powder_fire_vol": _build_fire_vol(
            "Mat_Tracer_Powder_Fire_Vol", hero, (1.0, 1.0, 1.0), 38.0, 0.020, 82.0, 0.62, 0.36, 0.78,
            100.0, 235.0, (0.10, 0.06, 0.03, 1.0), (0.96, 0.46, 0.02, 1.0), 0.44, 1.30, 14.5, (1.0, 0.36, 0.01, 1.0), (1.0, 0.68, 0.04, 1.0), 1.65,
        ),
    }
