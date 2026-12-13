"""revolver_materials.py — V19 AgX Photoreal PBR Metals, Checkered American Walnut, CNC Cutaway Steel & .357 Ammo (<= 335 lines).

Exact Blender 5.3 `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA); 100% local-space `hero` coords.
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

import revolver_mat_vfx as MVFX  # noqa: E402

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _pick_hero_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    if local_roots.get("hero") is not None:
        return local_roots["hero"]
    return next((v for v in local_roots.values() if v is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break


def _unlink_src(nt: Any, sock: Any) -> Any:
    if not sock.is_linked:
        return None
    src = sock.links[0].from_socket
    nt.links.remove(sock.links[0])
    return src


def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None, rot: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None and rot is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    if scale is not None:
        mp.inputs["Scale"].default_value = scale
    if rot is not None:
        mp.inputs["Rotation"].default_value = rot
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
    if (prev := _unlink_src(nt, bsdf.inputs["Normal"])) is not None:
        nt.links.new(prev, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _apply_pointiness_edge(
    nt: Any, bsdf: Any, hero: Any, edge_col: RGBA, edge_rough: float,
    p_lo: float, p_hi: float, w_lo: float, w_hi: float,
) -> None:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = _noise(nt, _obj_vec(nt, hero), 185.0, detail=6.0, rough=0.60).outputs["Fac"]
    edge = _math(
        nt, "MULTIPLY",
        _map_range(nt, geom.outputs["Pointiness"], p_lo, p_hi, 0.0, 1.0, "SMOOTHSTEP"),
        _map_range(nt, chip_n, 0.25, 0.82, w_lo, w_hi), clamp=True,
    )
    for sock, dtype, tgt_v in ((bsdf.inputs["Base Color"], "RGBA", edge_col), (bsdf.inputs["Roughness"], "FLOAT", edge_rough)):
        src = _unlink_src(nt, sock)
        base_v = tuple(sock.default_value) if dtype == "RGBA" else float(sock.default_value)
        nt.links.new(_mix(nt, dtype, edge, base_v, tgt_v, a_sock=src), sock)


def _apply_local_ao(nt: Any, bsdf: Any, dark_rgba: RGBA, dist: float = 0.012, lo: float = 0.16, hi: float = 0.92) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(dist)
    src = _unlink_src(nt, bsdf.inputs["Base Color"])
    base_v = tuple(bsdf.inputs["Base Color"].default_value)
    fac = _map_range(nt, ao.outputs["AO"], lo, hi, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", fac, dark_rgba, base_v, b_sock=src), bsdf.inputs["Base Color"])


def _build_cnc_steel(
    name: str, hero: Any, col_lo: RGBA, col_hi: RGBA, metallic: float,
    r_lo: float, r_hi: float, aniso: float, brush: VEC3, bump_s: float,
    edge_col: RGBA, edge_r: float, coat: float, coat_r: float, ao_dark: RGBA | None = None,
) -> bpy.types.Material:
    """CNC-machined satin brushed gunsmith steel with fine linear grain, local AO & bevel sheen."""
    mat, nt, bsdf, _ = _new_mat(name)
    grain = _noise(nt, _obj_vec(nt, hero, brush), 3.6, detail=8.0, rough=0.56).outputs["Fac"]
    macro = _noise(nt, _obj_vec(nt, hero, (9.0, 9.0, 9.0)), 2.2, detail=5.0, rough=0.52).outputs["Fac"]
    blend = _math(nt, "MULTIPLY", _map_range(nt, grain, 0.20, 0.80, 0.35, 1.0), _map_range(nt, macro, 0.25, 0.78, 0.72, 1.0), clamp=True)
    nt.links.new(_mix(nt, "RGBA", blend, col_lo, col_hi), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, blend, 0.18, 0.88, r_hi, r_lo), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), metallic), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.56), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    _add_bump(nt, grain, bsdf, bump_s, 0.00010)
    if ao_dark is not None:
        _apply_local_ao(nt, bsdf, ao_dark, dist=0.012)
    _apply_pointiness_edge(nt, bsdf, hero, edge_col, edge_r, 0.520, 0.580, 0.14, 0.36)
    return mat


def _build_cutaway_steel(hero: Any) -> bpy.types.Material:
    """Crisp CNC-milled satin gunmetal cross-section wall for cylinder & barrel cutaway faces."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Cutaway_Steel")
    mill = _noise(nt, _obj_vec(nt, hero, (18.0, 380.0, 380.0)), 4.2, detail=6.0, rough=0.52).outputs["Fac"]
    nt.links.new(_mix(nt, "RGBA", mill, (0.31, 0.34, 0.38, 1.0), (0.40, 0.43, 0.48, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, mill, 0.20, 0.80, 0.23, 0.31), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.36), (("Specular IOR Level", "Specular"), 0.58), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, mill, bsdf, 0.055, 0.00012)
    return mat


def _build_bore_steel(hero: Any) -> bpy.types.Material:
    """Dark carbon-honed rifled bore & recessed chamber cradle interior (high contrast behind brass & copper)."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Bore_Steel")
    hone = _noise(nt, _obj_vec(nt, hero, (14.0, 320.0, 320.0)), 4.0, detail=6.0, rough=0.58).outputs["Fac"]
    soot = _noise(nt, _obj_vec(nt, hero), 140.0, detail=6.0, rough=0.66).outputs["Fac"]
    nt.links.new(_mix(nt, "RGBA", hone, (0.014, 0.016, 0.020, 1.0), (0.032, 0.036, 0.044, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, _mix(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=hone, b_sock=soot), 0.20, 0.80, 0.46, 0.58), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.84), (("Anisotropic",), 0.24), (("Specular IOR Level", "Specular"), 0.38), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, hone, bsdf, 0.075, 0.00015)
    _apply_local_ao(nt, bsdf, (0.005, 0.006, 0.008, 1.0), dist=0.010)
    return mat


def _build_cavity_obsidian(hero: Any) -> bpy.types.Material:
    """Ultra-matte dark recessed clockwork bay liner so precision clockwork finishes pop crisply."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Cavity_Obsidian")
    n = _noise(nt, _obj_vec(nt, hero, (54.0, 54.0, 54.0)), 6.0, detail=6.0, rough=0.64).outputs["Fac"]
    nt.links.new(_mix(nt, "RGBA", n, (0.008, 0.010, 0.013, 1.0), (0.014, 0.016, 0.020, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, n, 0.20, 0.80, 0.76, 0.86), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, ((("Metallic",), 0.18), (("Specular IOR Level", "Specular"), 0.20), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, n, bsdf, 0.035, 0.00010)
    return mat


def _build_walnut_grip(hero: Any) -> bpy.types.Material:
    """Rich hand-oiled dark American walnut heartwood grain + fine 20-LPI gunsmith diamond checkering."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Walnut_Grip")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 52.0, 8.4
    wv.inputs["Detail"].default_value, wv.inputs["Detail Scale"].default_value = 7.0, 2.6
    nt.links.new(_obj_vec(nt, hero, (1.5, 2.4, 0.52), rot=(0.0, 0.42, 0.0)), wv.inputs["Vector"])
    figure = _noise(nt, _obj_vec(nt, hero, (6.5, 9.5, 3.0)), 3.2, detail=6.0, rough=0.60, dist=0.55).outputs["Fac"]
    pores = _noise(nt, _obj_vec(nt, hero, (130.0, 250.0, 48.0)), 6.2, detail=10.0, rough=0.74, dist=0.14).outputs["Fac"]
    grain = _math(nt, "MULTIPLY", _map_range(nt, wv.outputs["Fac"], 0.08, 0.92, 0.14, 1.0), _map_range(nt, figure, 0.22, 0.80, 0.28, 1.0), clamp=True)
    # Fine 20-LPI gunsmith diamond checkering (~2.0x frequency, gentler 0.42 bump) letting oiled walnut grain shine through
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    for wn, rot_y in ((w1, 0.7854), (w2, -0.7854)):
        wn.wave_type, wn.bands_direction, wn.wave_profile = "BANDS", "X", "TRI"
        wn.inputs["Scale"].default_value, wn.inputs["Distortion"].default_value = 172.0, 0.0
        nt.links.new(_obj_vec(nt, hero, rot=(0.0, rot_y, 0.0)), wn.inputs["Vector"])
    diamond = _map_range(nt, _math(nt, "MINIMUM", w1.outputs["Fac"], w2.outputs["Fac"]), 0.06, 0.80, 0.0, 1.0)
    wood_lo = _mix(nt, "RGBA", grain, (0.0045, 0.0014, 0.0004, 1.0), (0.052, 0.0175, 0.0048, 1.0))
    wood_col = _mix(nt, "RGBA", _map_range(nt, pores, 0.25, 0.85, 0.0, 0.48), (0.004, 0.001, 0.0003, 1.0), (0.092, 0.035, 0.0092, 1.0), a_sock=wood_lo)
    nt.links.new(_mix(nt, "RGBA", _map_range(nt, diamond, 0.0, 0.65, 0.52, 1.0), (0.003, 0.0010, 0.0003, 1.0), (0.05, 0.02, 0.006, 1.0), b_sock=wood_col), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, diamond, 0.0, 1.0, 0.68, 0.38), bsdf.inputs["Roughness"])
    _add_bump(nt, pores, bsdf, 0.18, 0.00024)
    _add_bump(nt, diamond, bsdf, 0.42, 0.00042)
    _apply_local_ao(nt, bsdf, (0.0025, 0.0008, 0.0003, 1.0), dist=0.016)
    _set_bsdf(bsdf, ((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.24), (("Coat Roughness", "Clearcoat Roughness"), 0.20), (("Specular IOR Level", "Specular"), 0.44)))
    return mat


def _build_machined_metal(
    name: str, hero: Any, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float,
    aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float,
    edge_col: RGBA | None = None, ao_dark: RGBA | None = None,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name)
    grain = _noise(nt, _obj_vec(nt, hero, brush), 3.4, detail=7.0, rough=0.55).outputs["Fac"]
    _set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.65), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    _add_bump(nt, grain, bsdf, bump_s, 0.00010)
    if ao_dark is not None:
        _apply_local_ao(nt, bsdf, ao_dark, dist=0.009)
    if edge_col is not None:
        _apply_pointiness_edge(nt, bsdf, hero, edge_col, max(0.06, r_lo - 0.03), 0.514, 0.572, 0.20, 0.48)
    return mat


def _build_pulse_clockwork_metal(
    name: str, hero: Any, base_rgba: RGBA, edge_col: RGBA, metallic: float,
    r_lo: float, r_hi: float, aniso: float, coat: float, brush: VEC3,
    pulse_name: str, max_em: float,
) -> bpy.types.Material:
    """Precision clockwork metal with animated warm-gold diegetic highlight pulse (`ShaderNodeValue`)."""
    mat, nt, bsdf, _ = _new_mat(name)
    grain = _noise(nt, _obj_vec(nt, hero, brush), 3.6, detail=7.0, rough=0.54).outputs["Fac"]
    pv = nt.nodes.new("ShaderNodeValue")
    pv.name, pv.label, pv.outputs[0].default_value = pulse_name, pulse_name, 0.0
    pulse = _map_range(nt, pv.outputs[0], 0.0, 1.0, 0.0, 1.0)
    nt.links.new(_mix(nt, "RGBA", _math(nt, "MULTIPLY", pulse, v1=0.38, clamp=True), base_rgba, (1.0, 0.68, 0.14, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    nt.links.new(_math(nt, "MULTIPLY", pulse, v1=max_em), bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, ((("Metallic",), metallic), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.62), (("Emission Color", "Emission"), (1.0, 0.60, 0.06, 1.0)), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    _add_bump(nt, grain, bsdf, 0.022, 0.00009)
    _apply_pointiness_edge(nt, bsdf, hero, edge_col, max(0.06, r_lo - 0.03), 0.514, 0.572, 0.20, 0.45)
    return mat


def _build_brand_engraving_mat(hero: Any) -> bpy.types.Material:
    """High-contrast deep laser-etched matte charcoal-obsidian barrel inscription on satin stainless steel."""
    mat, nt, bsdf, _ = _new_mat("Mat_Revolver_Brand_White")
    n = _noise(nt, _obj_vec(nt, hero), 640.0, detail=6.0, rough=0.58).outputs["Fac"]
    nt.links.new(_mix(nt, "RGBA", n, (0.004, 0.005, 0.007, 1.0), (0.010, 0.012, 0.015, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, ((("Metallic",), 0.08), (("Roughness",), 0.62), (("Specular IOR Level", "Specular"), 0.16), (("Coat Weight", "Clearcoat"), 0.0)))
    _add_bump(nt, n, bsdf, 0.03, 0.00008)
    return mat


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX gunsmith PBR metals, checkered walnut, CNC cutaway steel, 6-round .357 ammo & VFX."""
    hero = _pick_hero_root(local_roots)
    hand_gold = _build_pulse_clockwork_metal(
        "Mat_Revolver_Hand_GoldTiN", hero, (0.96, 0.68, 0.11, 1.0), (1.0, 0.86, 0.42, 1.0),
        0.99, 0.10, 0.16, 0.54, 0.28, (18.0, 260.0, 260.0), "HandPulse", 1.8,
    )
    mats: dict[str, Any] = {
        "stainless_frame": _build_cnc_steel(
            "Mat_Revolver_Stainless_Frame", hero, (0.21, 0.23, 0.26, 1.0), (0.29, 0.31, 0.35, 1.0),
            0.94, 0.22, 0.31, 0.52, (24.0, 260.0, 260.0), 0.024, (0.44, 0.47, 0.52, 1.0), 0.15, 0.06, 0.18,
            ao_dark=(0.065, 0.072, 0.084, 1.0),
        ),
        "dark_blued_steel": _build_cnc_steel(
            "Mat_Revolver_Dark_Blued_Steel", hero, (0.042, 0.048, 0.058, 1.0), (0.070, 0.078, 0.092, 1.0),
            0.92, 0.26, 0.36, 0.46, (28.0, 240.0, 240.0), 0.022, (0.22, 0.26, 0.32, 1.0), 0.14, 0.08, 0.16,
            ao_dark=(0.015, 0.018, 0.022, 1.0),
        ),
        "cutaway_steel": _build_cutaway_steel(hero),
        "bore_steel": _build_bore_steel(hero),
        "cavity_obsidian": _build_cavity_obsidian(hero),
        "walnut_grip": _build_walnut_grip(hero),
        "trigger_steel": _build_pulse_clockwork_metal(
            "Mat_Revolver_Trigger_Steel", hero, (0.038, 0.042, 0.050, 1.0), (0.30, 0.34, 0.40, 1.0),
            0.88, 0.36, 0.46, 0.38, 0.06, (24.0, 220.0, 220.0), "TriggerPulse", 1.4,
        ),
        "hand_gold_tin": hand_gold,
        "clockwork_gold": hand_gold,
        "ratchet_bronze": _build_pulse_clockwork_metal(
            "Mat_Revolver_Ratchet_Bronze", hero, (0.82, 0.40, 0.10, 1.0), (0.98, 0.66, 0.24, 1.0),
            0.98, 0.14, 0.21, 0.46, 0.22, (22.0, 240.0, 240.0), "RatchetPulse", 1.8,
        ),
        "lockup_steel": _build_pulse_clockwork_metal(
            "Mat_Revolver_Lockup_CrimsonTi", hero, (0.74, 0.16, 0.07, 1.0), (0.98, 0.44, 0.18, 1.0),
            0.96, 0.14, 0.21, 0.45, 0.24, (22.0, 240.0, 240.0), "LockupPulse", 3.6,
        ),
        "hammer_tool_steel": _build_pulse_clockwork_metal(
            "Mat_Revolver_Hammer_ToolSteel", hero, (0.68, 0.73, 0.80, 1.0), (0.92, 0.96, 1.0, 1.0),
            0.99, 0.09, 0.14, 0.58, 0.28, (18.0, 280.0, 280.0), "HammerPulse", 1.6,
        ),
        "brass_casing": _build_machined_metal(
            "Mat_Revolver_Brass_Casing", hero, (0.95, 0.69, 0.16, 1.0), 0.99, 0.10, 0.16,
            0.28, 0.34, 0.05, (480.0, 18.0, 18.0), 0.016, (1.0, 0.86, 0.40, 1.0), ao_dark=(0.24, 0.15, 0.03, 1.0),
        ),
        "primer_chrome": _build_machined_metal(
            "Mat_Revolver_Primer_Chrome", hero, (0.86, 0.89, 0.93, 1.0), 0.99, 0.08, 0.13,
            0.30, 0.36, 0.05, (320.0, 24.0, 24.0), 0.012,
        ),
        "copper_bullet": _build_machined_metal(
            "Mat_Revolver_Copper_Bullet", hero, (0.94, 0.37, 0.095, 1.0), 0.99, 0.11, 0.18,
            0.34, 0.32, 0.06, (18.0, 240.0, 240.0), 0.020, (1.0, 0.64, 0.26, 1.0), ao_dark=(0.28, 0.09, 0.02, 1.0),
        ),
        "lead_core": _build_machined_metal(
            "Mat_Revolver_Lead_Core", hero, (0.12, 0.13, 0.145, 1.0), 0.82, 0.40, 0.50,
            0.14, 0.0, 0.25, (180.0, 180.0, 180.0), 0.080,
        ),
        "brand_white": _build_brand_engraving_mat(hero),
    }
    mats.update(MVFX.build_vfx_and_glass_materials(hero))
    return mats
