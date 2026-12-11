"""minigun_materials.py — V19 PBR Metals, Thermal Glow, Crystal Sapphire, AgX Fire & Sparks
for Episode #2 `minigun-6000-rpm` (Blender 5.3.0 Cycles + AgX - Punchy, STRICT <= 340 lines).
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

import minigun_contract as C  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _pick_root(roots: dict[str, Any] | None, *keys: str) -> Any:
    return next((roots[k] for k in keys if roots and roots.get(k) is not None), None)


def _new_mat(name: str, principled: bool = True) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, None, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_bsdf(bsdf: Any, vals: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, val in vals:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = val
                break


def _tc(nt: Any, obj: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj is not None:
        tc.object = obj
    return tc


def _map_vec(nt: Any, vec: Any, scale: VEC3) -> Any:
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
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


def _vmath(nt: Any, op: str, s0: Any, s1: Any = None, v1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif v1 is not None: vm.inputs[1].default_value = v1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]


def _mr(nt: Any, sock: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix_f(nt: Any, fac_sock: Any, a: float, b: float) -> Any:
    """Blender 5.3 safe FLOAT `ShaderNodeMix` (`inputs[0],[2],[3] -> outputs[0]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.inputs[2].default_value, mx.inputs[3].default_value = float(a), float(b)
    nt.links.new(fac_sock, mx.inputs[0])
    return mx.outputs[0]


def _mix_rgba(nt: Any, fac_sock: Any, a: Any, b: Any) -> Any:
    """Blender 5.3 safe RGBA `ShaderNodeMix` (`inputs[0],[6],[7] -> outputs[2]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MIX"
    nt.links.new(fac_sock, mx.inputs[0])
    if isinstance(a, tuple): mx.inputs[6].default_value = a
    else: nt.links.new(a, mx.inputs[6])
    if isinstance(b, tuple): mx.inputs[7].default_value = b
    else: nt.links.new(b, mx.inputs[7])
    return mx.outputs[2]


def _ramp(nt: Any, sock: Any, stops: tuple[tuple[float, RGBA], ...]) -> Any:
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.interpolation = "EASE"
    el = rmp.color_ramp.elements
    el[0].position, el[0].color = stops[0]
    el[1].position, el[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        el.new(pos).color = col
    nt.links.new(sock, rmp.inputs[0])
    return rmp.outputs["Color"]


def _bump(nt: Any, h: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(h, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _pointiness_wear(nt: Any, bsdf: Any, wear: RGBA, p0: float, p1: float, wmax: float) -> None:
    wfac = _mr(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], p0, p1, 0.0, wmax, "SMOOTHSTEP")
    sock = bsdf.inputs["Base Color"]
    src: Any = tuple(sock.default_value)
    if sock.is_linked:
        src = sock.links[0].from_socket
        nt.links.remove(sock.links[0])
    nt.links.new(_mix_rgba(nt, wfac, src, wear), sock)


def _build_gunmetal_steel(hero_root: Any) -> bpy.types.Material:
    """Aerospace CNC-machined dark parkerized gunmetal steel + brushed tool marks + silver chamfer wear."""
    mat, nt, bsdf, _ = _new_mat("Mat_M134_Gunmetal_Steel")
    obj_vec = _tc(nt, hero_root).outputs["Object"]
    brush = _noise(nt, _map_vec(nt, obj_vec, (14.0, 220.0, 220.0)), 4.0, detail=8.0, rough=0.62).outputs["Fac"]
    satin = _noise(nt, obj_vec, 48.0, detail=5.0, rough=0.55).outputs["Fac"]
    blend = _math(nt, "ADD", _math(nt, "MULTIPLY", brush, v1=0.65), _math(nt, "MULTIPLY", satin, v1=0.35), clamp=True)
    nt.links.new(_mix_rgba(nt, blend, (0.055, 0.060, 0.068, 1.0), (0.078, 0.084, 0.094, 1.0)), bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.68, 0.72, 0.78, 1.0), 0.520, 0.575, 0.52)
    nt.links.new(_mr(nt, blend, 0.22, 0.78, 0.19, 0.31), bsdf.inputs["Roughness"])
    _bump(nt, brush, bsdf, 0.045, 0.00014)
    _set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.50), (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.15)))
    return mat


def _build_barrel_thermals(roots: dict[str, Any] | None) -> dict[str, bpy.types.Material]:
    """6 independent per-barrel thermal-glow materials: cool gunmetal blue -> molten cherry-amber firing glow."""
    mat, nt, bsdf, _ = _new_mat("Mat_M134_Barrel_Thermal_0")
    hv = nt.nodes.new("ShaderNodeValue")
    hv.name, hv.label, hv.outputs[0].default_value = "BarrelHeat", "BarrelHeat", 0.0
    hc = _mr(nt, hv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    grain = _noise(nt, _map_vec(nt, _tc(nt, _pick_root(roots, "barrel_0", "rotor")).outputs["Object"], (6.0, 220.0, 220.0)), 4.2, detail=7.0).outputs["Fac"]

    bcol = _ramp(nt, hc, (
        (0.00, (0.044, 0.056, 0.078, 1.0)), (0.28, (0.072, 0.046, 0.042, 1.0)),
        (0.50, (0.480, 0.032, 0.004, 1.0)), (0.82, (1.000, 0.185, 0.004, 1.0)), (1.00, (1.000, 0.280, 0.010, 1.0)),
    ))
    nt.links.new(_mix_rgba(nt, _mr(nt, grain, 0.18, 0.82, 0.0, 0.12), bcol, (0.075, 0.084, 0.100, 1.0)), bsdf.inputs["Base Color"])
    _pointiness_wear(nt, bsdf, (0.52, 0.58, 0.68, 1.0), 0.524, 0.580, 0.26)
    nt.links.new(_mr(nt, grain, 0.2, 0.8, 0.17, 0.27), bsdf.inputs["Roughness"])
    _bump(nt, grain, bsdf, 0.055, 0.00018)
    _set_bsdf(bsdf, ((("Metallic",), 0.88), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))

    ecol = _ramp(nt, hc, (
        (0.00, (0.0, 0.0, 0.0, 1.0)), (0.30, (0.26, 0.010, 0.001, 1.0)),
        (0.55, (0.72, 0.048, 0.004, 1.0)), (0.84, (1.00, 0.235, 0.006, 1.0)), (1.00, (1.00, 0.340, 0.014, 1.0)),
    ))
    nt.links.new(ecol, bsdf.inputs["Emission Color"])
    hpow = _math(nt, "POWER", _mr(nt, hc, 0.26, 1.0, 0.0, 1.0, "SMOOTHSTEP"), v1=2.1, clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", hpow, _mr(nt, grain, 0.15, 0.85, 0.90, 1.10)), v1=7.8), bsdf.inputs["Emission Strength"])

    out: dict[str, bpy.types.Material] = {"barrel_thermal_0": mat}
    for i in range(1, C.BARREL_COUNT):
        mname = f"Mat_M134_Barrel_Thermal_{i}"
        if (old := bpy.data.materials.get(mname)) is not None:
            bpy.data.materials.remove(old, do_unlink=True)
        dup = mat.copy()
        dup.name = mname
        if (c_obj := _pick_root(roots, f"barrel_{i}", "rotor")) is not None:
            for n in dup.node_tree.nodes:
                if n.type == "TEX_COORD":
                    n.object = c_obj
        out[f"barrel_thermal_{i}"] = dup
    return out


def _build_sapphire_housing() -> bpy.types.Material:
    """Crystal-clear optical sapphire cutaway with thin edge Fresnel & shadow bypass (ZERO milky blue veil)."""
    mat, nt, _, out = _new_mat("Mat_M134_Sapphire_Housing", principled=False)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, ((("Base Color",), (0.62, 0.78, 0.96, 1.0)), (("Roughness",), 0.025),
                     (("Specular IOR Level", "Specular"), 0.90), (("Coat Weight", "Clearcoat"), 1.0),
                     (("Coat Roughness", "Clearcoat Roughness"), 0.015)))
    lw, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.22
    rim = _mr(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=2.8, clamp=True), 0.0, 1.0, 0.02, 0.42)
    fac = _math(nt, "MULTIPLY", rim, _mr(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.12), clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (0.94, 0.96, 0.99, 1.0)
    nt.links.new(fac, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_metal(name: str, coord: Any, col: RGBA, met: float, r0: float, r1: float, aniso: float, coat: float,
                 cr: float, brush: VEC3, nsc: float, bstr: float, bdist: float, wear: RGBA | None = None, em: float = 0.0) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    g = _noise(nt, _map_vec(nt, _tc(nt, coord).outputs["Object"], brush), nsc, detail=7.0).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), col), (("Metallic",), met), (("Anisotropic",), aniso),
                     (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), cr)))
    nt.links.new(_mr(nt, g, 0.2, 0.8, r0, r1), bsdf.inputs["Roughness"])
    if wear is not None:
        _pointiness_wear(nt, bsdf, wear, 0.518, 0.570, 0.34)
    if em > 0.0:
        _set_bsdf(bsdf, ((("Emission Color", "Emission"), col), (("Emission Strength",), em)))
    _bump(nt, g, bsdf, bstr, bdist)
    return mat


def _build_emissive(name: str, c_core: RGBA, c_edge: RGBA, strength: float) -> bpy.types.Material:
    mat, nt, _, out = _new_mat(name, principled=False)
    lw, em = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeEmission")
    lw.inputs["Blend"].default_value, em.inputs["Strength"].default_value = 0.38, float(strength)
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], c_core, c_edge), em.inputs["Color"])
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_molten_gouge(hero_root: Any) -> bpy.types.Material:
    """Animated molten steel crater glow on AR500 target plate driven by `Value` node `GougeHeat`."""
    mat, nt, bsdf, _ = _new_mat("Mat_M134_Molten_Gouge")
    hv = nt.nodes.new("ShaderNodeValue")
    hv.name, hv.label, hv.outputs[0].default_value = "GougeHeat", "GougeHeat", 0.0
    hc = _mr(nt, hv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    n = _noise(nt, _tc(nt, hero_root).outputs["Object"], 68.0, detail=8.0, rough=0.68).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), (0.04, 0.03, 0.025, 1.0)), (("Metallic",), 0.70), (("Roughness",), 0.55)))
    ecol = _ramp(nt, _math(nt, "MULTIPLY", hc, _mr(nt, n, 0.20, 0.85, 0.55, 1.15), clamp=True), (
        (0.00, (0.0, 0.0, 0.0, 1.0)), (0.30, (0.85, 0.14, 0.005, 1.0)),
        (0.68, (1.00, 0.44, 0.020, 1.0)), (1.00, (1.00, 0.78, 0.220, 1.0)),
    ))
    nt.links.new(ecol, bsdf.inputs["Emission Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", hc, v1=1.4, clamp=True), v1=24.0), bsdf.inputs["Emission Strength"])
    _bump(nt, n, bsdf, 0.22, 0.0012)
    return mat


def _build_muzzle_fire_vol() -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` 2-stage warped amber-gold muzzle blast (ZERO Voronoi/pink)."""
    mat, nt, _, out = _new_mat("Mat_M134_Muzzle_Fire_Vol", principled=False)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    tc = _tc(nt, None)
    dist = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", _vmath(nt, "SUBTRACT", tc.outputs["Generated"], v1=(0.5, 0.5, 0.5)), v1=(0.76, 1.0, 1.0)))
    bvec = _map_vec(nt, tc.outputs["Object"], (0.65, 1.35, 1.35))
    wcol = _noise(nt, bvec, 14.0, detail=4.0, rough=0.55).outputs["Color"]
    wvec = _vmath(nt, "ADD", bvec, _vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", wcol, v1=(0.5, 0.5, 0.5)), scale=0.18))
    turb = _noise(nt, wvec, 28.0, detail=8.0, rough=0.65, dist=1.35).outputs["Fac"]
    ts = _mr(nt, turb, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    orad = _math(nt, "SUBTRACT", v0=1.0, s1=_mr(nt, dist, 0.16, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    crad = _math(nt, "SUBTRACT", v0=1.0, s1=_mr(nt, dist, 0.06, 0.35, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soot = _mr(nt, _math(nt, "SUBTRACT", orad, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=ts, clamp=True), v1=0.64), clamp=True), 0.0, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", crad, v1=0.86, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", soot, hollow), _mix_f(nt, ts, 52.0, 138.0)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.16, 0.055, 0.008, 1.0), 0.42
    em_f = _math(nt, "MULTIPLY", _math(nt, "POWER", crad, v1=1.45, clamp=True), _mr(nt, turb, 0.25, 0.78, 0.52, 1.38, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_f, v1=42.0), vol.inputs["Emission Strength"])
    nt.links.new(_mix_rgba(nt, _math(nt, "POWER", crad, v1=1.65, clamp=True), (1.0, 0.38, 0.010, 1.0), (1.0, 0.72, 0.055, 1.0)), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all Cycles + AgX hard-surface, per-barrel thermal, crystal sapphire, armor & spark materials."""
    hero = _pick_root(local_roots, "hero", "minigun") or next((v for v in (local_roots or {}).values() if v is not None), None)
    specs: dict[str, tuple[Any, ...]] = {
        "bolt_chrome": ("Mat_M134_Bolt_Chrome", None, (0.86, 0.89, 0.93, 1.0), 0.99, 0.090, 0.140, 0.55, 0.22, 0.06, (18.0, 260.0, 260.0), 3.5, 0.030, 0.00010, None, 0.0),
        "cam_track_gold": ("Mat_M134_Cam_Track_Gold", hero, (0.88, 0.64, 0.22, 1.0), 0.96, 0.180, 0.245, 0.50, 0.25, 0.10, (12.0, 220.0, 220.0), 4.0, 0.045, 0.00012, (0.98, 0.84, 0.44, 1.0), 0.0),
        "brass_casing": ("Mat_M134_Brass_Casing", None, (0.96, 0.74, 0.24, 1.0), 0.99, 0.088, 0.132, 0.22, 0.45, 0.04, (640.0, 14.0, 14.0), 2.8, 0.018, 0.00006, None, 0.0),
        "copper_bullet": ("Mat_M134_Copper_Bullet", None, (0.88, 0.44, 0.20, 1.0), 0.98, 0.125, 0.175, 0.25, 0.35, 0.05, (16.0, 240.0, 240.0), 3.2, 0.015, 0.00005, None, 0.0),
        "copper_coil": ("Mat_M134_Copper_Coil", hero, (0.92, 0.38, 0.12, 1.0), 0.98, 0.140, 0.210, 0.40, 0.20, 0.08, (220.0, 18.0, 18.0), 5.0, 0.080, 0.00018, None, 0.0),
        "gear_steel": ("Mat_M134_Gear_Steel", hero, (0.60, 0.55, 0.46, 1.0), 0.96, 0.150, 0.230, 0.48, 0.18, 0.09, (24.0, 180.0, 180.0), 4.2, 0.040, 0.00012, (0.86, 0.84, 0.80, 1.0), 0.0),
        "motor_black": ("Mat_M134_Motor_Black", hero, (0.018, 0.020, 0.024, 1.0), 0.48, 0.400, 0.520, 0.10, 0.06, 0.30, (1.0, 1.0, 1.0), 360.0, 0.085, 0.00024, (0.12, 0.13, 0.15, 1.0), 0.0),
        "tripod_steel": ("Mat_M134_Tripod_Steel", hero, (0.020, 0.023, 0.027, 1.0), 0.84, 0.350, 0.460, 0.28, 0.06, 0.24, (12.0, 80.0, 80.0), 18.0, 0.065, 0.00022, (0.36, 0.40, 0.44, 1.0), 0.0),
        "ammo_olive": ("Mat_M134_Ammo_Olive", hero, (0.032, 0.048, 0.022, 1.0), 0.28, 0.480, 0.620, 0.08, 0.05, 0.36, (4.0, 4.0, 4.0), 42.0, 0.070, 0.00028, (0.26, 0.28, 0.30, 1.0), 0.0),
        "ar500_steel": ("Mat_M134_AR500_Steel", hero, (0.062, 0.068, 0.078, 1.0), 0.88, 0.340, 0.500, 0.24, 0.06, 0.28, (6.0, 6.0, 6.0), 28.0, 0.095, 0.00035, (0.50, 0.54, 0.60, 1.0), 0.0),
        "anodized_plate": ("Mat_M134_Anodized_Plate", hero, (0.007, 0.008, 0.010, 1.0), 0.78, 0.320, 0.400, 0.42, 0.10, 0.18, (18.0, 240.0, 240.0), 3.6, 0.025, 0.00008, (0.22, 0.24, 0.28, 1.0), 0.0),
        "brand_white": ("Mat_M134_Brand_White", hero, (0.98, 0.99, 1.00, 1.0), 0.18, 0.180, 0.240, 0.05, 0.12, 0.16, (1.0, 1.0, 1.0), 600.0, 0.015, 0.00004, None, 0.75),
    }
    mats: dict[str, Any] = {
        "gunmetal_steel": _build_gunmetal_steel(hero),
        "sapphire_housing": _build_sapphire_housing(),
        "tracer_glow": _build_emissive("Mat_M134_Tracer_Glow", (1.0, 0.66, 0.08, 1.0), (1.0, 0.36, 0.012, 1.0), 24.0),
        "spark_hot": _build_emissive("Mat_M134_Spark_Hot", (1.0, 0.86, 0.42, 1.0), (1.0, 0.42, 0.020, 1.0), 38.0),
        "chamber_flash": _build_emissive("Mat_M134_Chamber_Flash", (1.0, 0.82, 0.34, 1.0), (1.0, 0.46, 0.030, 1.0), 30.0),
        "molten_gouge": _build_molten_gouge(hero),
        "muzzle_fire_vol": _build_muzzle_fire_vol(),
    }
    mats.update({k: _build_metal(*s) for k, s in specs.items()})
    mats.update(_build_barrel_thermals(local_roots))
    return mats
