"""missile_mat_thermal.py — Episode #06 TIR-Proof Sapphire Dome, Germanium Optics, 77K Frost & FLIR Ironbow (<= 240 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import missile_contract as C  # noqa: E402
import missile_mat_vfx as V  # noqa: E402

RGBA = tuple[float, float, float, float]


def _pbr(name: str) -> tuple[Any, Any, Any, Any]:
    mat, nt, out = V.new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set(bsdf: Any, specs: tuple[tuple[str, Any], ...]) -> None:
    for nm, val in specs:
        if nm in bsdf.inputs:
            sock = bsdf.inputs[nm]
            sock.default_value = float(val[0]) if isinstance(val, tuple) and not hasattr(sock.default_value, "__len__") else val


def _bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _build_sapphire_dome() -> Any:
    """Crystal-clear TIR-proof sapphire dome (`Transparent + Fresnel Glossy` + AR rim + shadow bypass)."""
    mat, nt, out = V.new_mat("Mat_Missile_SapphireDome")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.96, 0.99, 1.0, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.92, 0.97, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.012

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.11
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    # Attenuate back-wall reflection so Solidify inner surface never causes dark TIR bands!
    front = V.map_range(nt, geo.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.18)
    fres = V.math_n(nt, "MULTIPLY", V.map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.04, 0.68, "SMOOTHSTEP"), front, clamp=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fres, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx.inputs[2])

    # Crisp subtle optical sapphire AR grazing rim
    ar_em = nt.nodes.new("ShaderNodeEmission")
    ar_em.inputs["Color"].default_value = (0.42, 0.78, 1.0, 1.0)
    ar_fac = V.math_n(nt, "MULTIPLY", V.map_range(nt, lw.outputs["Fresnel"], 0.62, 1.0, 0.0, 0.14, "SMOOTHSTEP"), front, clamp=True)
    nt.links.new(ar_fac, ar_em.inputs["Strength"])
    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mx.outputs["Shader"], add_s.inputs[0])
    nt.links.new(ar_em.outputs["Emission"], add_s.inputs[1])
    V.shadow_bypass(nt, add_s.outputs["Shader"], out)
    return mat


def _build_germanium_lens(root: Any) -> Any:
    """Multi-coated IR germanium meniscus lens: iridescent ruby-violet to sapphire-cyan AR reflection."""
    mat, nt, bsdf, _ = _pbr("Mat_Missile_GermaniumLens")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    col_ar = V.mix_n(nt, "RGBA", V.map_range(nt, lw.outputs["Facing"], 0.12, 0.88, 0.0, 1.0, "SMOOTHSTEP"),
                     (0.06, 0.025, 0.12, 1.0), (0.08, 0.34, 0.56, 1.0))
    nt.links.new(col_ar, bsdf.inputs["Base Color"])
    _set(bsdf, (("Metallic", 0.94), ("Roughness", 0.032), ("Coat Weight", 1.0), ("Coat Roughness", 0.015),
                ("Specular IOR Level", 0.72)))
    n = V.noise(nt, V.obj_vec(nt, root, (80.0, 80.0, 80.0)), 3.0, detail=3.0).outputs["Fac"]
    _bump(nt, n, bsdf, 0.008, 0.00004)
    return mat


def _build_ir_sensor_chip(root: Any) -> Any:
    """128x128 InSb focal-plane silicon wafer: obsidian mirror + crossed pixel grid + subtle blue-violet sheen."""
    mat, nt, bsdf, _ = _pbr("Mat_Missile_IRSensorChip")
    vec = V.obj_vec(nt, root, (1.0, 1.0, 1.0))
    wy, wz = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 170.0
    wz.wave_type, wz.bands_direction, wz.inputs["Scale"].default_value = "BANDS", "Z", 170.0
    nt.links.new(vec, wy.inputs["Vector"])
    nt.links.new(vec, wz.inputs["Vector"])
    grid = V.mix_n(nt, "FLOAT", 0.5, 0.0, 0.0, a_sock=wy.outputs["Fac"], b_sock=wz.outputs["Fac"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    nt.links.new(V.mix_n(nt, "RGBA", lw.outputs["Facing"], (0.015, 0.024, 0.055, 1.0), (0.08, 0.20, 0.42, 1.0)), bsdf.inputs["Base Color"])
    _set(bsdf, (("Metallic", 0.90), ("Roughness", 0.055), ("Coat Weight", 0.95), ("Coat Roughness", 0.02),
                ("Emission Color", (0.20, 0.72, 1.0, 1.0))))
    nt.links.new(V.map_range(nt, grid, 0.70, 0.98, 0.06, 0.42, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    _bump(nt, grid, bsdf, 0.16, 0.00008)
    return mat


def _build_cryo_frost(root: Any) -> Any:
    """77K Stirling cryo-cooler sparkling Voronoi frost crystals: icy-white, grazing sheen & full frost by f=336."""
    mat, nt, bsdf, _ = _pbr("Mat_Missile_CryoFrost")
    chill = nt.nodes.new("ShaderNodeValue")
    chill.name, chill.label, chill.outputs[0].default_value = "CryoChill", "CryoChill", 0.12
    for f in (1, 290, 308, 324, 336, 340, 510, C.TOTAL_FRAMES):
        chill.outputs[0].default_value = C.cryo_chill_factor(float(f))
        chill.outputs[0].keyframe_insert("default_value", frame=f)

    vec = V.obj_vec(nt, root, (1.0, 1.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 115.0
    nt.links.new(vec, vor.inputs["Vector"])
    glint = V.noise(nt, V.obj_vec(nt, root, (58.0, 58.0, 58.0)), 6.5, detail=8.0, rough=0.78).outputs["Fac"]
    ice_col = V.mix_n(nt, "RGBA", vor.outputs["Distance"], (0.86, 0.95, 1.0, 1.0), (0.97, 0.99, 1.0, 1.0))
    nt.links.new(V.mix_n(nt, "RGBA", chill.outputs[0], (0.58, 0.64, 0.70, 1.0), (0.92, 0.97, 1.0, 1.0), b_sock=ice_col), bsdf.inputs["Base Color"])
    nt.links.new(V.mix_n(nt, "FLOAT", chill.outputs[0], 0.85, 0.0), bsdf.inputs["Metallic"])
    r_frost = V.map_range(nt, glint, 0.18, 0.84, 0.18, 0.50)
    nt.links.new(V.mix_n(nt, "FLOAT", chill.outputs[0], 0.16, 0.34, b_sock=r_frost), bsdf.inputs["Roughness"])
    _set(bsdf, (("Subsurface Weight", 0.30), ("Specular IOR Level", 0.56), ("Coat Weight", 0.52),
                ("Coat Roughness", 0.07), ("Emission Color", (0.56, 0.90, 1.0, 1.0))))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    nt.links.new(V.math_n(nt, "MULTIPLY", chill.outputs[0], V.map_range(nt, lw.outputs["Facing"], 0.22, 0.95, 0.08, 0.52, "SMOOTHSTEP")),
                 bsdf.inputs["Emission Strength"])
    _bump(nt, V.mix_n(nt, "FLOAT", 0.42, 0.0, 0.0, a_sock=vor.outputs["Distance"], b_sock=glint), bsdf, 0.92, 0.0018)
    return mat


def _build_jet_thermal_ir(root: Any) -> Any:
    """Authentic Military FLIR Ironbow 7-stop thermal gradient across QF-16 wings, engine nacelles & exhaust."""
    mat, nt, bsdf, _ = _pbr("Mat_Jet_ThermalIR")
    vec = V.obj_vec(nt, root, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])

    # 1. Blazing aft exhaust & engine bay conduction
    d_tail = V.vmath(nt, "LENGTH", V.vmath(nt, "SUBTRACT", vec, vec1=(-2.26, 0.0, 0.0)))
    tail_hot = V.map_range(nt, d_tail, 0.16, 0.82, 1.0, 0.0, "SMOOTHSTEP")
    nacelle = V.math_n(nt, "MULTIPLY", V.map_range(nt, sep.outputs["X"], -2.35, 0.25, 0.68, 0.10, "SMOOTHSTEP"),
                       V.map_range(nt, V.math_n(nt, "ABSOLUTE", sep.outputs["Y"]), 0.0, 0.48, 1.0, 0.35, "SMOOTHSTEP"), clamp=True)

    # 2. Friction-heated swept wing leading edges + warm main delta wings (cool vertical tail tip!)
    wing_z = V.map_range(nt, sep.outputs["Z"], 0.32, 0.66, 1.0, 0.0, "SMOOTHSTEP")
    abs_y = V.math_n(nt, "ABSOLUTE", sep.outputs["Y"])
    wing_body = V.math_n(nt, "MULTIPLY", V.map_range(nt, abs_y, 0.24, 1.48, 0.18, 0.72, "SMOOTHSTEP"), wing_z, clamp=True)
    # Leading-edge aerodynamic stagnation heating along swept wing line (x ~ 0.65 - 0.75*|y|)
    le_x = V.math_n(nt, "SUBTRACT", v0=0.58, s1=V.math_n(nt, "MULTIPLY", abs_y, v1=0.72))
    le_dist = V.math_n(nt, "ABSOLUTE", V.math_n(nt, "SUBTRACT", sep.outputs["X"], le_x))
    le_heat = V.math_n(nt, "MULTIPLY", V.map_range(nt, le_dist, 0.0, 0.28, 0.84, 0.0, "SMOOTHSTEP"),
                       V.math_n(nt, "MULTIPLY", V.map_range(nt, abs_y, 0.28, 1.55, 0.0, 1.0, "SMOOTHSTEP"), wing_z, clamp=True), clamp=True)

    # 3. Panel-seam thermal conductivity & subtle LWIR sensor micro-grain (ZERO flat plastic neon!)
    n_th = V.noise(nt, vec, 2.8, detail=6.0, rough=0.58).outputs["Fac"]
    scan = nt.nodes.new("ShaderNodeTexWave")
    scan.wave_type, scan.bands_direction, scan.inputs["Scale"].default_value = "BANDS", "Z", 42.0
    nt.links.new(vec, scan.inputs["Vector"])
    tex_mod = V.math_n(nt, "MULTIPLY", V.map_range(nt, n_th, 0.0, 1.0, 0.84, 1.14),
                       V.map_range(nt, scan.outputs["Fac"], 0.0, 1.0, 0.96, 1.04))

    w_heat = V.math_n(nt, "MAXIMUM", wing_body, le_heat, clamp=True)
    base_h = V.math_n(nt, "MAXIMUM", nacelle, w_heat, clamp=True)
    heat = V.math_n(nt, "MAXIMUM", V.math_n(nt, "MULTIPLY", base_h, tex_mod, clamp=True), tail_hot, clamp=True)

    # 7-Stop Military FLIR Ironbow Palette: Deep Indigo -> Violet -> Magenta -> Crimson -> Orange -> Amber -> White-Hot
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.05, (0.014, 0.018, 0.085, 1.0)
    cr.elements.new(0.20).color = (0.09, 0.022, 0.24, 1.0)
    cr.elements.new(0.36).color = (0.38, 0.032, 0.34, 1.0)
    cr.elements.new(0.52).color = (0.78, 0.095, 0.045, 1.0)
    cr.elements.new(0.68).color = (1.0, 0.36, 0.010, 1.0)
    cr.elements.new(0.84).color = (1.0, 0.72, 0.065, 1.0)
    cr.elements[-1].position, cr.elements[-1].color = 0.96, (1.0, 0.95, 0.72, 1.0)
    nt.links.new(heat, ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.62
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    em_s = V.math_n(nt, "MAXIMUM", V.map_range(nt, heat, 0.05, 0.66, 0.35, 2.60, "SMOOTHSTEP"),
                    V.map_range(nt, heat, 0.66, 0.96, 2.60, 7.20, "SMOOTHSTEP"))
    nt.links.new(em_s, bsdf.inputs["Emission Strength"])
    return mat


def _build_jet_thermal_nozzle(root: Any) -> Any:
    """Turbulent white-hot/molten-amber FLIR exhaust nozzle core (zero flat solid yellow blob)."""
    mat, nt, bsdf, _ = _pbr("Mat_Jet_ThermalNozzle")
    vec = V.obj_vec(nt, root, (2.2, 2.2, 2.2))
    n = V.domain_warped_noise(nt, vec, 2.5, 0.30, 6.5, detail=6.0, rough=0.60)
    col = V.mix_n(nt, "RGBA", V.map_range(nt, n, 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP"),
                  (1.0, 0.44, 0.02, 1.0), (1.0, 0.96, 0.72, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(col, bsdf.inputs["Emission Color"])
    bsdf.inputs["Roughness"].default_value = 0.40
    nt.links.new(V.map_range(nt, n, 0.15, 0.85, 5.8, 12.5, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    return mat


def _build_tail_debris_pair() -> tuple[Any, Any]:
    """Torn matte gunship-grey QF-16 skin shreds + dark noise-broken molten orange-red thin sheared rims."""
    mat, nt, bsdf, _ = _pbr("Mat_Jet_TailDebris")
    n = V.noise(nt, V.obj_vec(nt, None, (5.2, 5.2, 5.2)), 3.6, detail=6.0, rough=0.66).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(V.obj_vec(nt, None), sep.inputs["Vector"])
    char = V.math_n(nt, "MULTIPLY", V.map_range(nt, sep.outputs["Y"], 0.04, -0.18, 0.0, 1.0, "SMOOTHSTEP"),
                    V.map_range(nt, n, 0.18, 0.78, 0.50, 1.0, "SMOOTHSTEP"), clamp=True)
    panel = V.mix_n(nt, "RGBA", n, (0.12, 0.14, 0.17, 1.0), (0.23, 0.26, 0.30, 1.0))
    nt.links.new(V.mix_n(nt, "RGBA", char, (0.16, 0.18, 0.21, 1.0), (0.014, 0.013, 0.016, 1.0), a_sock=panel), bsdf.inputs["Base Color"])
    nt.links.new(V.map_range(nt, n, 0.18, 0.82, 0.44, 0.64, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    _set(bsdf, (("Metallic", 0.24), ("Coat Weight", 0.0), ("Specular IOR Level", 0.36)))
    _bump(nt, n, bsdf, 0.14, 0.0005)

    # Dark molten orange-red sheared edge with strong noise breakup (ZERO thick cream frames!)
    mr, ntr, bsr, _ = _pbr("Mat_Jet_TailDebrisRim")
    nr = V.noise(ntr, V.obj_vec(ntr, None, (16.0, 16.0, 16.0)), 5.0, detail=7.0, rough=0.72).outputs["Fac"]
    _set(bsr, (("Base Color", (0.032, 0.026, 0.025, 1.0)), ("Metallic", 0.62), ("Roughness", 0.48)))
    ntr.links.new(V.mix_n(ntr, "RGBA", nr, (1.0, 0.24, 0.004, 1.0), (1.0, 0.44, 0.012, 1.0)), bsr.inputs["Emission Color"])
    ntr.links.new(V.map_range(ntr, nr, 0.42, 0.82, 0.0, 6.8, "SMOOTHSTEP"), bsr.inputs["Emission Strength"])
    return mat, mr


def build_thermal_optical_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build TIR-proof sapphire, germanium lens, InSb wafer, 77K frost, Ironbow FLIR & multi-mat debris."""
    m_root = V.pick_root(local_roots, "missile", "hero")
    d_root = V.pick_root(local_roots, "drone", "target", "missile", "hero")
    debris, debris_rim = _build_tail_debris_pair()
    return {
        "sapphire_dome": _build_sapphire_dome(),
        "germanium_lens": _build_germanium_lens(m_root),
        "ir_sensor_chip": _build_ir_sensor_chip(m_root),
        "cryo_frost": _build_cryo_frost(m_root),
        "jet_thermal_ir": _build_jet_thermal_ir(d_root),
        "jet_thermal_nozzle": _build_jet_thermal_nozzle(d_root),
        "tail_debris": debris,
        "tail_debris_rim": debris_rim,
    }
