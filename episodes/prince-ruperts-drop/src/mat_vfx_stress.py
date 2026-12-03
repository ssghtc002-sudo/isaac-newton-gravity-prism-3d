"""
mat_vfx_stress.py — Local-Space Polariscope Stress, Thermal Quench & Additive VFX Shaders
Episode: `prince-ruperts-drop` (100% Blender 5.3 `ShaderNodeMix` + Shadow-Ray Bypass)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import bpy


def _ensure_studio_src() -> None:
    here = Path(__file__).resolve().parent
    cands = [here, *(p / "src" for p in here.parents), Path.cwd() / "src", Path("/opt/newton_repo/src")]
    if env_src := os.environ.get("STUDIO_SRC"):
        cands.insert(1, Path(env_src))
    for p in cands:
        if (p / "studio_vfx.py").is_file() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_studio_src()
import studio_vfx  # noqa: E402


def _root(roots: dict[str, Any] | None, *keys: str) -> Any:
    return next((roots[k] for k in keys if roots and roots.get(k) is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _bind(nt: Any, sock: Any, src: Any) -> None:
    if isinstance(src, (int, float)):
        sock.default_value = float(src)
    elif src is not None:
        nt.links.new(src, sock)


def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, clamp
    _bind(nt, n.inputs[0], a); _bind(nt, n.inputs[1], b)
    return n.outputs["Value"]


def _mix_float(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.clamp_factor = "FLOAT", True
    _bind(nt, m.inputs[0], fac); _bind(nt, m.inputs[2], a); _bind(nt, m.inputs[3], b)
    return m.outputs[0]


def _mix_rgba(nt: Any, fac: Any, c_a: Any, c_b: Any) -> Any:
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.clamp_factor = "RGBA", True
    _bind(nt, m.inputs[0], fac)
    for idx, col in ((6, c_a), (7, c_b)):
        if isinstance(col, tuple):
            m.inputs[idx].default_value = col
        else:
            nt.links.new(col, m.inputs[idx])
    return m.outputs[2]


def _map_range(nt: Any, val: Any, f0: Any, f1: Any, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    _bind(nt, mr.inputs["Value"], val); _bind(nt, mr.inputs["From Min"], f0); _bind(nt, mr.inputs["From Max"], f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    return mr.outputs["Result"]


def _obj_coord(nt: Any, obj_root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_root is not None:
        tc.object = obj_root
    return tc.outputs["Object"]


def _wrap_shadow_bypass(nt: Any, surface_sock: Any, out_node: Any) -> None:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surface_sock, mix.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])


def _cam_front_mask(nt: Any, front_only: bool = True) -> Any:
    lp = nt.nodes.new("ShaderNodeLightPath")
    if not front_only:
        return lp.outputs["Is Camera Ray"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    return _math(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], _math(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True), True)


def _add_cam_emission(nt: Any, color_src: Any, strength_sock: Any, out_node: Any) -> None:
    tr, em, add = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    if isinstance(color_src, tuple):
        em.inputs["Color"].default_value = color_src
    else:
        nt.links.new(color_src, em.inputs["Color"])
    nt.links.new(strength_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    _wrap_shadow_bypass(nt, add.outputs["Shader"], out_node)


def build_molten_glass_mat(molten_root: Any = None) -> Any:
    """1,100 C molten glass (`QuenchCool`: 0=blazing orange 6.5 -> 1=cyan frozen skin + amber core)."""
    mat, nt, out = _new_mat("PRD_MoltenGlass")
    v_cool = nt.nodes.new("ShaderNodeValue"); v_cool.name = v_cool.label = "QuenchCool"; v_cool.outputs[0].default_value = 0.0
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 16.0, 5.0
    nt.links.new(_obj_coord(nt, molten_root), ns.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    shell = _math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 1.65, True), v_cool.outputs[0], True)

    hot_col = _mix_rgba(nt, ns.outputs["Fac"], (1.0, 0.36, 0.03, 1.0), (1.0, 0.84, 0.28, 1.0))
    em_col = _mix_rgba(nt, shell, hot_col, (0.14, 0.74, 1.0, 1.0))
    base_col = _mix_rgba(nt, shell, (1.0, 0.48, 0.06, 1.0), (0.32, 0.86, 1.0, 1.0))
    em_str = _mix_float(nt, shell, _mix_float(nt, v_cool.outputs[0], 6.5, 2.8), 1.35)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = 0.06, 1.52
    for k, v in (("Coat Weight", 0.85), ("Coat Roughness", 0.03)):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    nt.links.new(base_col, bsdf.inputs["Base Color"]); nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(em_str, bsdf.inputs["Emission Strength"])
    if "Transmission Weight" in bsdf.inputs:
        nt.links.new(_mix_float(nt, shell, 0.14, 0.78), bsdf.inputs["Transmission Weight"])
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_armor_cyan_mat() -> Any:
    """Polariscope 10% outer compressive armor shell (`IOR 1.52` + cyan rim `1.8 * Facing^2.4`)."""
    mat, nt, out = _new_mat("PRD_ArmorCyan")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.40
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.28, 0.86, 1.0, 1.0), 0.04, 1.52
    for k, v in (("Transmission Weight", 0.86), ("Coat Weight", 0.45), ("Coat Roughness", 0.03)):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    bsdf.inputs["Emission Color"].default_value = (0.12, 0.88, 1.0, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 2.4, True), 1.8), bsdf.inputs["Emission Strength"])
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_core_crimson_mat(drop_root: Any = None) -> Any:
    """Polariscope inner tensile core (`(1.0, 0.16, 0.06)`, `Emission 2.2`, local `TexWave` bands)."""
    mat, nt, out = _new_mat("PRD_CoreCrimson")
    v_ph = nt.nodes.new("ShaderNodeValue"); v_ph.name = v_ph.label = "TensionPhase"; v_ph.outputs[0].default_value = 0.0
    tw = nt.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction, tw.wave_profile = "BANDS", "X", "SIN"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value, tw.inputs["Detail"].default_value = 11.0, 2.6, 3.0
    nt.links.new(_obj_coord(nt, drop_root), tw.inputs["Vector"]); nt.links.new(v_ph.outputs[0], tw.inputs["Phase Offset"])
    col = _mix_rgba(nt, tw.outputs["Fac"], (0.96, 0.10, 0.03, 1.0), (1.0, 0.36, 0.08, 1.0))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = 0.18, 1.48
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.32
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    nt.links.new(_mix_float(nt, tw.outputs["Fac"], 1.75, 2.65), bsdf.inputs["Emission Strength"])
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_arrow_mat(name: str, rgb: tuple[float, float, float]) -> Any:
    """Pastel-bright diegetic force vector (`Emission 2.1`, zero shadow)."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Emission Strength"].default_value = 0.22, 2.1
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_crack_deflect_mat(drop_root: Any = None) -> Any:
    """Luminous amber-white surface crack deflection streak (`Emission 3.2`)."""
    mat, nt, out = _new_mat("PRD_CrackDeflect")
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 42.0, 5.0
    nt.links.new(_obj_coord(nt, drop_root), ns.inputs["Vector"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], (1.0, 0.72, 0.28, 1.0), (1.0, 0.96, 0.80, 1.0)), em.inputs["Color"])
    nt.links.new(_mix_float(nt, ns.outputs["Fac"], 2.6, 3.8), em.inputs["Strength"])
    _wrap_shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_torch_flame_mat(torch_root: Any = None) -> Any:
    """3-layer blowtorch flame (blue inner cone -> white core -> orange tip via local Z)."""
    mat, nt, out = _new_mat("PRD_TorchFlame")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_obj_coord(nt, torch_root), sep.inputs["Vector"])
    v_len = nt.nodes.new("ShaderNodeValue"); v_len.name = v_len.label = "FlameLen"; v_len.outputs[0].default_value = 0.12
    zn = _map_range(nt, _math(nt, "ABSOLUTE", sep.outputs["Z"]), 0.0, v_len.outputs[0], 0.0, 1.0)
    mid_c = _mix_rgba(nt, _map_range(nt, zn, 0.0, 0.45, 0.0, 1.0), (0.14, 0.56, 1.0, 1.0), (0.86, 0.96, 1.0, 1.0))
    fl_c = _mix_rgba(nt, _map_range(nt, zn, 0.40, 0.92, 0.0, 1.0), mid_c, (1.0, 0.36, 0.05, 1.0))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    edge = _math(nt, "SUBTRACT", 1.0, _math(nt, "POWER", lw.outputs["Facing"], 1.8, True), True)
    str_v = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _mix_float(nt, zn, 5.5, 3.4), edge, True), _cam_front_mask(nt, False))
    _add_cam_emission(nt, fl_c, str_v, out)
    return mat


def build_impact_spark_mat() -> Any:
    """Incandescent golden-white copper impact spark (`Emission 7.5`)."""
    mat, nt, out = _new_mat("PRD_ImpactSpark")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 7.5
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], (1.0, 0.95, 0.78, 1.0), (1.0, 0.54, 0.10, 1.0)), em.inputs["Color"])
    _wrap_shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_shock_ring_mat() -> Any:
    """Additive camera-only cyan-white radial shockwave ring (`(1 - Backfacing)`)."""
    mat, nt, out = _new_mat("PRD_ShockRing")
    v_int = nt.nodes.new("ShaderNodeValue"); v_int.name = v_int.label = "RingIntensity"; v_int.outputs[0].default_value = 1.0
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.38
    rim = _math(nt, "POWER", lw.outputs["Facing"], 1.4, True)
    str_v = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rim, _cam_front_mask(nt, True), True), _math(nt, "MULTIPLY", v_int.outputs[0], 3.2))
    _add_cam_emission(nt, (0.58, 0.94, 1.0, 1.0), str_v, out)
    return mat


def build_water_bubble_mat() -> Any:
    """TIR rising quench steam bubble (`studio_vfx.build_tir_dispersion_glass_mat`)."""
    return studio_vfx.build_tir_dispersion_glass_mat("PRD_WaterBubble", ior=1.333, dispersion=0.04, roughness=0.015, tint_rgb=(0.95, 0.99, 1.0))


def build_mach_streak_mat(bullet_root: Any = None) -> Any:
    """Subtle translucent cyan-white bullet slipstream cone (camera-only, front-facing)."""
    mat, nt, out = _new_mat("PRD_MachStreak")
    v_int = nt.nodes.new("ShaderNodeValue"); v_int.name = v_int.label = "StreakIntensity"; v_int.outputs[0].default_value = 1.0
    tw = nt.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction = "BANDS", "X"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 18.0, 1.4
    nt.links.new(_obj_coord(nt, bullet_root), tw.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    rib = _math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 2.1, True), _mix_float(nt, tw.outputs["Fac"], 0.45, 1.0), True)
    str_v = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rib, _cam_front_mask(nt, True), True), _math(nt, "MULTIPLY", v_int.outputs[0], 1.25))
    _add_cam_emission(nt, (0.62, 0.93, 1.0, 1.0), str_v, out)
    return mat


def build_vfx_stress_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble all 11 thermal, polariscope stress & additive VFX materials."""
    return {
        "molten_glass": build_molten_glass_mat(_root(local_roots, "molten", "molten_root", "molten_drop")),
        "armor_cyan": build_armor_cyan_mat(),
        "core_crimson": build_core_crimson_mat(_root(local_roots, "drop", "drop_root")),
        "arrow_cyan": build_arrow_mat("PRD_ArrowCyan", (0.38, 0.92, 1.0)),
        "arrow_crimson": build_arrow_mat("PRD_ArrowCrimson", (1.0, 0.34, 0.22)),
        "crack_deflect": build_crack_deflect_mat(_root(local_roots, "drop", "drop_root")),
        "torch_flame": build_torch_flame_mat(_root(local_roots, "torch_flame", "torch_root", "torch")),
        "impact_spark": build_impact_spark_mat(),
        "shock_ring": build_shock_ring_mat(),
        "water_bubble": build_water_bubble_mat(),
        "mach_streak": build_mach_streak_mat(_root(local_roots, "bullet", "bullet_root")),
    }
