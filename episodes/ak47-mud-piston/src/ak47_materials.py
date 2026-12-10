"""ak47_materials.py — V19 AgX Photoreal PBR, Sapphire X-Ray Glass & True Volumetric Gas/Plasma
for Episode #1 `ak47-mud-piston` (Blender 5.3.0 Cycles, STRICT <= 330 lines).

Exact Blender 5.3 `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
All volumetric shaders use 2-stage domain-warped 3D `Noise` (ZERO Voronoi) bound to `local_roots["hero"]`.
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

import ak47_contract as C  # noqa: E402
import cc0_assets as cc0  # noqa: E402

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
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]

def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    return mx.outputs[io]

def _add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _calibrate_socket(nt: Any, sock: Any, lo: float, hi: float, default: float) -> None:
    if sock.is_linked:
        src = sock.links[0].from_socket
        nt.links.remove(sock.links[0])
        nt.links.new(_map_range(nt, src, 0.0, 1.0, lo, hi), sock)
    else:
        sock.default_value = default

def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi giraffe/tile webs)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))

def _try_polyhaven_pbr(name: str, pbr_id: str, scale: float, normal_str: float, tint_rgba: RGBA, coord_obj: Any) -> tuple[Any, Any, Any] | None:
    try:
        maps = cc0.fetch_polyhaven_pbr(pbr_id, res="2k")
        if maps:
            old = bpy.data.materials.get(name)
            if old is not None and old.users == 0:
                bpy.data.materials.remove(old)
            mat = cc0.build_pbr_material(name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=normal_str, roughness_mult=1.0, tint_rgba=tint_rgba, coord_object=coord_obj)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                return mat, mat.node_tree, bsdf
    except Exception as exc:  # noqa: BLE001
        print(f"[ak47_materials] Poly Haven '{pbr_id}' offline fallback: {exc}", flush=True)
    return None


# ── Hard-Surface, Wood, Mud & Stencil PBR Materials ──────────────────────────

def _build_receiver_steel(hero: Any) -> bpy.types.Material:
    """Authentic stamped parkerized Russian gunmetal steel (ZERO diamond tread-plate, ZERO Voronoi)."""
    mat, nt, bsdf, _ = _new_mat("Mat_AK47_Receiver_Steel", principled=True)
    grain = _noise(nt, _obj_vec(nt, hero), 180.0, detail=9.0, rough=0.65).outputs["Fac"]
    brush = _noise(nt, _obj_vec(nt, hero, (2.2, 48.0, 48.0)), 4.5, detail=6.0, rough=0.55).outputs["Fac"]
    oil = _noise(nt, _obj_vec(nt, hero, (6.0, 2.0, 14.0)), 3.2, detail=5.0, rough=0.60, dist=0.5).outputs["Fac"]
    surf = _mix(nt, "FLOAT", oil, 0.0, 1.0, a_sock=grain)
    base_col = _mix(nt, "RGBA", surf, (0.040, 0.043, 0.049, 1.0), (0.070, 0.073, 0.080, 1.0))
    base_r = _map_range(nt, _mix(nt, "FLOAT", brush, 0.0, 1.0, a_sock=oil), 0.18, 0.82, 0.28, 0.40)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, hero), 165.0, detail=7.0, rough=0.62).outputs["Fac"]
    wear = _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.510, 0.565, 0.0, 1.0, "SMOOTHSTEP"), _map_range(nt, chip_n, 0.28, 0.82, 0.20, 0.58), clamp=True)
    nt.links.new(_mix(nt, "RGBA", wear, (0.055, 0.058, 0.064, 1.0), (0.56, 0.59, 0.64, 1.0), a_sock=base_col), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", wear, 0.34, 0.18, a_sock=base_r), bsdf.inputs["Roughness"])
    _add_bump(nt, _mix(nt, "FLOAT", _map_range(nt, brush, 0.0, 1.0, 0.0, 0.28), 0.0, 1.0, a_sock=grain), bsdf, 0.14, 0.00022)
    _set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.34), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    return mat


def _build_walnut_wood(hero: Any) -> bpy.types.Material:
    """Rich lacquered Russian reddish-brown laminated birch/walnut stock & grip via Poly Haven 2K `wood_plank_wall`."""
    res = _try_polyhaven_pbr("Mat_AK47_Walnut_Wood", C.ASSET_IDS.get("pbr_wood", "wood_plank_wall"), 4.5, 0.38, (0.72, 0.25, 0.09, 1.0), hero)
    if res is not None:
        mat, nt, bsdf = res
        _calibrate_socket(nt, bsdf.inputs["Roughness"], 0.28, 0.40, 0.34)
        _set_bsdf(bsdf, ((("Metallic",), 0.0),))
    else:
        mat, nt, bsdf, _ = _new_mat("Mat_AK47_Walnut_Wood", principled=True)
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type, w.bands_direction, w.inputs["Scale"].default_value = "BANDS", "Z", 18.0
        w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = 5.5, 6.0
        nt.links.new(_obj_vec(nt, hero, (1.2, 5.0, 5.0)), w.inputs["Vector"])
        nt.links.new(_mix(nt, "RGBA", w.outputs["Fac"], (0.16, 0.048, 0.016, 1.0), (0.34, 0.115, 0.038, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_map_range(nt, w.outputs["Fac"], 0.15, 0.85, 0.28, 0.40), bsdf.inputs["Roughness"])
        _add_bump(nt, w.outputs["Fac"], bsdf, 0.10, 0.00035)
    _set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), 0.25), (("Coat Roughness", "Clearcoat Roughness"), 0.14), (("Specular IOR Level", "Specular"), 0.52)))
    return mat


def _build_wet_mud() -> bpy.types.Material:
    """Rich dark wet chocolate-earth trench mud (3.5x finer `brown_mud_leaves_01` soil grit + glossy wet film)."""
    res = _try_polyhaven_pbr("Mat_AK47_Wet_Mud", C.ASSET_IDS.get("pbr_mud", "brown_mud_leaves_01"), 42.0, 1.15, (0.52, 0.40, 0.44, 1.0), None)
    if res is not None:
        mat, nt, bsdf = res
        _calibrate_socket(nt, bsdf.inputs["Roughness"], 0.24, 0.44, 0.34)
        _set_bsdf(bsdf, ((("Metallic",), 0.0),))
        grit = _noise(nt, _obj_vec(nt, None), 260.0, detail=10.0, rough=0.72, dist=0.35).outputs["Fac"]
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.32, 0.0012
        nt.links.new(grit, bp.inputs["Height"])
        if bsdf.inputs["Normal"].is_linked:
            prev_n = bsdf.inputs["Normal"].links[0].from_socket
            nt.links.remove(bsdf.inputs["Normal"].links[0])
            nt.links.new(prev_n, bp.inputs["Normal"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        mat, nt, bsdf, _ = _new_mat("Mat_AK47_Wet_Mud", principled=True)
        n = _noise(nt, _obj_vec(nt, None), 220.0, detail=10.0, rough=0.72, dist=0.5).outputs["Fac"]
        nt.links.new(_mix(nt, "RGBA", n, (0.032, 0.018, 0.008, 1.0), (0.065, 0.038, 0.018, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_map_range(nt, n, 0.2, 0.8, 0.24, 0.44), bsdf.inputs["Roughness"])
        _add_bump(nt, n, bsdf, 0.65, 0.0018)
    _set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), 0.90), (("Coat Roughness", "Clearcoat Roughness"), 0.07), (("Coat IOR",), 1.333), (("Specular IOR Level", "Specular"), 0.50)))
    return mat


def _build_machined_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, principled=True)
    grain = _noise(nt, _obj_vec(nt, None, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00012)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat("Mat_AK47_Brand_White", principled=True)
    n = _noise(nt, _obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.93, 0.95, 0.98, 1.0)), (("Metallic",), 0.14), (("Roughness",), 0.30), (("Emission Color", "Emission"), (0.94, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.45)))
    _add_bump(nt, n, bsdf, 0.025, 0.00006)
    return mat


# ── Sapphire Cutaway Glass & True Cycles Volumetric Gas/Plasma/Flash ─────────

def _build_sapphire_glass() -> bpy.types.Material:
    """Crystal-clear smoked sapphire-cobalt cutaway glass (`Is Shadow Ray` bypass, crisp Fresnel rim)."""
    mat, nt, out = _new_mat("Mat_AK47_Sapphire_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.14, 0.34, 0.92, 1.0)), (("Roughness",), 0.035), (("Specular IOR Level", "Specular"), 0.88), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.02)))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=1.9, clamp=True), 0.0, 1.0, 0.04, 0.50)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.16), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.74, 0.84, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_ignition_vol(
    name: str, hero: Any, s1: float, amp: float, s2: float, x_w: float, core_hi: float, hollow_w: float,
    dens_lo: float, dens_hi: float, scatter_col: RGBA, aniso: float, em_pow: float, em_str: float, col_a: RGBA, col_b: RGBA, col_pow: float,
) -> bpy.types.Material:
    """True `ShaderNodeVolumePrincipled` fiery AgX amber-gold plasma / focused ignition core."""
    mat, nt, out = _new_mat(name)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), s1, amp, s2, detail=8.0, rough=0.65, dist=1.55)
    turb_s = _map_range(nt, turb, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, x_w)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.16, 0.47, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.07, core_hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.66), clamp=True), 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=hollow_w, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, dens_lo, dens_hi)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = scatter_col, aniso
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=em_pow, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.52, 1.14, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=em_str), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=col_pow, clamp=True), col_a, col_b), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_gas_smoke_vol(hero: Any) -> bpy.types.Material:
    """True `ShaderNodeVolumePrincipled` billowing warm-gold-to-cool-grey propellant smoke."""
    mat, nt, out = _new_mat("Mat_AK47_Gas_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 26.0, 0.024, 64.0, detail=9.0, rough=0.66, dist=1.8)
    turb_s = _map_range(nt, turb, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.56)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.18, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.66), clamp=True), 0.0, 0.58, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.08, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.96, 0.54, 0.06, 1.0)
    el[1].position, el[1].color = 1.00, (0.38, 0.42, 0.48, 1.0)
    el.new(0.48).color = (0.62, 0.56, 0.46, 1.0)
    nt.links.new(cool_t, ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.45, 1.10)), _mix(nt, "FLOAT", cool_t, 280.0, 145.0)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.38, (1.0, 0.48, 0.025, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True)), v1=0.85), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 12 AgX-calibrated surface, sapphire glass & true volumetric materials for `ak47-mud-piston`."""
    hero = _pick_hero_root(local_roots)
    return {
        "receiver_steel": _build_receiver_steel(hero),
        "walnut_wood": _build_walnut_wood(hero),
        "sapphire_glass": _build_sapphire_glass(),
        "piston_chrome": _build_machined_metal("Mat_AK47_Piston_Chrome", (0.80, 0.83, 0.87, 1.0), 0.98, 0.11, 0.17, 0.55, 0.18, 0.08, (10.0, 260.0, 260.0), 0.04),
        "brass_casing": _build_machined_metal("Mat_AK47_Brass_Casing", (0.96, 0.74, 0.24, 1.0), 0.99, 0.09, 0.13, 0.18, 0.55, 0.03, (480.0, 16.0, 16.0), 0.015),
        "copper_bullet": _build_machined_metal("Mat_AK47_Copper_Bullet", (0.86, 0.42, 0.20, 1.0), 0.98, 0.13, 0.19, 0.25, 0.35, 0.05, (14.0, 220.0, 220.0), 0.018),
        "wet_mud": _build_wet_mud(),
        "spring_steel": _build_machined_metal("Mat_AK47_Spring_Steel", (0.26, 0.30, 0.37, 1.0), 0.95, 0.20, 0.28, 0.35, 0.12, 0.14, (16.0, 200.0, 200.0), 0.035),
        "brand_white": _build_brand_white(hero),
        "gas_plasma_vol": _build_ignition_vol(
            "Mat_AK47_Gas_Plasma_Vol", hero, 38.0, 0.018, 78.0, 0.58, 0.44, 0.62,
            120.0, 270.0, (1.0, 0.44, 0.015, 1.0), 0.42, 1.05, 29.0, (1.0, 0.34, 0.006, 1.0), (1.0, 0.66, 0.028, 1.0), 1.45,
        ),
        "gas_smoke_vol": _build_gas_smoke_vol(hero),
        "muzzle_flash_vol": _build_ignition_vol(
            "Mat_AK47_Muzzle_Flash_Vol", hero, 48.0, 0.015, 96.0, 0.72, 0.36, 0.88,
            115.0, 210.0, (0.94, 0.38, 0.012, 1.0), 0.44, 1.45, 22.0, (1.0, 0.28, 0.006, 1.0), (1.0, 0.62, 0.028, 1.0), 1.8,
        ),
    }
