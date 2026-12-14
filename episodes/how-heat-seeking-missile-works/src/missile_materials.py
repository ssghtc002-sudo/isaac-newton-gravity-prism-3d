"""missile_materials.py — Episode #06 Weathered Aerospace PBR, Wound Copper, Stirling Piston & Matte Stencil (<= 270 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import missile_contract as C  # noqa: E402
import missile_mat_thermal as T  # noqa: E402
import missile_mat_vfx as V  # noqa: E402

RGBA = tuple[float, float, float, float]


def _new_pbr_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat, nt, out = V.new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_bsdf(bsdf: Any, specs: tuple[tuple[str, Any], ...]) -> None:
    for nm, val in specs:
        if nm in bsdf.inputs:
            sock = bsdf.inputs[nm]
            sock.default_value = float(val[0]) if isinstance(val, tuple) and not hasattr(sock.default_value, "__len__") else val


def _set_dark_tints(bsdf: Any, spec_rgba: RGBA = (0.14, 0.16, 0.20, 1.0), sheen_rgba: RGBA = (0.06, 0.07, 0.09, 1.0)) -> None:
    _set_bsdf(bsdf, (("Specular Tint", spec_rgba), ("Sheen Tint", sheen_rgba), ("Sheen Weight", 0.04), ("Sheen Roughness", 0.65)))


def _add_micro_bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float, prev_norm: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height, bp.inputs["Height"])
    if prev_norm is not None:
        nt.links.new(prev_norm, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def _fetch_pbr(candidates: tuple[tuple[str, str], ...]) -> dict[str, Path]:
    for source, aid in candidates:
        try:
            return cc0.fetch_ambientcg_pbr(aid, res="2K-JPG") if source == "acg" else cc0.fetch_polyhaven_pbr(aid, res="2k")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _masked_edge_wear(nt: Any, root: Any, p0: float, p1: float, max_w: float, scale: float = 22.0) -> Any:
    """Noise-broken Pointiness edge chipping (ZERO uniform pale-white weld rings per AGENTS.md!)."""
    pt = V.map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], p0, p1, 0.0, max_w, "SMOOTHSTEP")
    brk = V.map_range(nt, V.noise(nt, V.obj_vec(nt, root, (scale, scale, scale)), 3.2, detail=8.0, rough=0.70).outputs["Fac"],
                      0.38, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    return V.math_n(nt, "MULTIPLY", pt, brk, clamp=True)


def _wire_pbr_box(
    nt: Any, bsdf: Any, vec: Any, maps: dict[str, Path], tint: RGBA, fallback_col: RGBA,
    r_lo: float, r_hi: float, metallic_default: float, norm_str: float, ao_fac: float = 0.55,
) -> tuple[Any, Any]:
    def _tex(key: str, nc: bool) -> Any | None:
        fp = maps.get(key)
        if not fp:
            return None
        tx = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(fp), check_existing=True)
        img.colorspace_settings.name = "Non-Color" if nc else "sRGB"
        tx.image, tx.projection, tx.projection_blend = img, "BOX", 0.25
        nt.links.new(vec, tx.inputs["Vector"])
        return tx.outputs["Color"]

    alb, ao_t = _tex("albedo", False), _tex("ao", True)
    col_s = V.mix_n(nt, "RGBA", 1.0, (1.0, 1.0, 1.0, 1.0), tint, a_sock=alb, blend="MULTIPLY") if alb else None
    if col_s and ao_t:
        col_s = V.mix_n(nt, "RGBA", ao_fac, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=col_s, b_sock=ao_t, blend="MULTIPLY")
    if col_s:
        nt.links.new(col_s, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = fallback_col
    r_tex, m_tex, n_tex = _tex("roughness", True), _tex("metallic", True), _tex("normal", True)
    if r_tex:
        nt.links.new(V.map_range(nt, r_tex, 0.08, 0.92, r_lo, r_hi), bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.5 * (r_lo + r_hi)
    if m_tex and metallic_default > 0.45:
        nt.links.new(V.map_range(nt, m_tex, 0.0, 1.0, max(0.0, metallic_default - 0.10), min(1.0, metallic_default + 0.05)), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = float(metallic_default)
    n_out = None
    if n_tex:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", float(norm_str)
        nt.links.new(n_tex, nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        n_out = nm.outputs["Normal"]
    return col_s, n_out


def _build_missile_white(root: Any) -> Any:
    """Clean AIM-9X aerospace white-grey tactical coating (`0.22` PBR blend, fine bulkhead seams, zero zebra rings)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_White")
    maps = _fetch_pbr((("acg", "PaintedMetal012"), ("acg", "Metal016")))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (11.0, 11.0, 11.0)), maps,
                                 (0.92, 0.94, 0.97, 1.0), (0.78, 0.80, 0.84, 1.0), 0.26, 0.44, 0.14, 0.22, ao_fac=0.32)
    streak = V.noise(nt, V.obj_vec(nt, root, (0.75, 10.0, 10.0)), 2.8, detail=5.0, rough=0.58).outputs["Fac"]
    # Sparse fine aerospace station seams (zero repetitive zebra rings!)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "X", 0.65
    nt.links.new(V.obj_vec(nt, root, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    seam = V.map_range(nt, wv.outputs["Fac"], 0.986, 1.0, 0.0, 0.22, "SMOOTHSTEP")

    clean_c = V.mix_n(nt, "RGBA", 0.22, (0.78, 0.80, 0.84, 1.0), (0.78, 0.80, 0.84, 1.0), b_sock=col_s) if col_s else None
    dirty_c = V.mix_n(nt, "RGBA", V.map_range(nt, streak, 0.34, 0.84, 0.0, 0.11),
                      (0.78, 0.80, 0.84, 1.0), (0.52, 0.55, 0.60, 1.0), a_sock=clean_c)
    seamed = V.mix_n(nt, "RGBA", seam, (0.78, 0.80, 0.84, 1.0), (0.28, 0.30, 0.34, 1.0), a_sock=dirty_c)
    edge = _masked_edge_wear(nt, root, 0.530, 0.585, 0.26, scale=24.0)
    nt.links.new(V.mix_n(nt, "RGBA", edge, (0.78, 0.80, 0.84, 1.0), (0.88, 0.90, 0.94, 1.0), a_sock=seamed), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (("Specular IOR Level", 0.44), ("Coat Weight", 0.08), ("Coat Roughness", 0.26)))
    bump_h = V.math_n(nt, "SUBTRACT", V.noise(nt, V.obj_vec(nt, root, (36.0, 18.0, 18.0)), 4.5).outputs["Fac"], seam)
    _add_micro_bump(nt, bump_h, bsdf, 0.045, 0.00020, n_out)
    return mat


def _build_missile_titanium(root: Any) -> Any:
    """Machined aerospace titanium collar (`Metal051A`, deep AO crevices & noise-broken bare-metal edge wear)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_Titanium")
    maps = _fetch_pbr((("acg", "Metal051A"), ("acg", "Metal009")))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (8.0, 8.0, 8.0)), maps,
                                 (0.22, 0.25, 0.30, 1.0), (0.12, 0.14, 0.18, 1.0), 0.18, 0.38, 0.94, 0.46)
    base_ti = V.mix_n(nt, "RGBA", 0.52, (0.12, 0.14, 0.18, 1.0), (0.12, 0.14, 0.18, 1.0), b_sock=col_s) if col_s else None
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 4, 0.032
    ao_c = V.mix_n(nt, "RGBA", V.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"),
                   (0.045, 0.055, 0.072, 1.0), (0.14, 0.16, 0.20, 1.0), b_sock=base_ti)
    edge = _masked_edge_wear(nt, root, 0.520, 0.574, 0.60, scale=28.0)
    nt.links.new(V.mix_n(nt, "RGBA", edge, (0.12, 0.14, 0.18, 1.0), (0.50, 0.54, 0.60, 1.0), a_sock=ao_c), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (("Anisotropic", 0.60), ("Coat Weight", 0.0), ("Specular IOR Level", 0.54)))
    _set_dark_tints(bsdf, (0.20, 0.23, 0.28, 1.0))
    _add_micro_bump(nt, V.noise(nt, V.obj_vec(nt, root, (260.0, 16.0, 16.0)), 4.0).outputs["Fac"], bsdf, 0.085, 0.00014, n_out)
    return mat


def _build_metal_variant(name: str, root: Any, pbr_id: str, tint: RGBA, fb: RGBA, r_lo: float, r_hi: float, met: float, aniso: float) -> Any:
    mat, nt, bsdf, _ = _new_pbr_mat(name)
    maps = _fetch_pbr((("acg", pbr_id), ("acg", "Metal051A")))
    _, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (8.5, 8.5, 8.5)), maps, tint, fb, r_lo, r_hi, met, 0.42)
    _set_bsdf(bsdf, (("Anisotropic", aniso), ("Coat Weight", 0.0)))
    _add_micro_bump(nt, V.noise(nt, V.obj_vec(nt, root, (180.0, 28.0, 28.0)), 4.0).outputs["Fac"], bsdf, 0.055, 0.00011, n_out)
    return mat


def _build_carbon_fin(root: Any) -> Any:
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_CarbonFin")
    maps = _fetch_pbr((("acg", "Fabric004"), ("acg", "Metal009")))
    _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (14.0, 14.0, 14.0)), maps,
                  (0.050, 0.054, 0.064, 1.0), (0.030, 0.034, 0.042, 1.0), 0.26, 0.42, 0.30, 0.80)
    _set_bsdf(bsdf, (("Specular IOR Level", 0.38), ("Coat Weight", 0.24), ("Coat Roughness", 0.16)))
    _set_dark_tints(bsdf, (0.10, 0.12, 0.15, 1.0), (0.05, 0.06, 0.08, 1.0))
    return mat


def _build_tungsten_vane(root: Any) -> Any:
    """Heat-blued tungsten-copper JVC vanes with radial cherry-amber inner tip glow (r<36mm)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_TungstenVane")
    maps = _fetch_pbr((("ph", "rusty_metal_02"), ("acg", "Metal009")))
    _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (9.0, 9.0, 9.0)), maps,
                  (0.11, 0.10, 0.15, 1.0), (0.08, 0.075, 0.12, 1.0), 0.24, 0.40, 0.94, 0.55)
    _set_bsdf(bsdf, (("Anisotropic", 0.48), ("Coat Weight", 0.0), ("Emission Color", (1.0, 0.30, 0.012, 1.0))))
    _set_dark_tints(bsdf, (0.20, 0.16, 0.24, 1.0), (0.06, 0.05, 0.08, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(V.obj_vec(nt, root), sep.inputs["Vector"])
    r_cyl = V.math_n(nt, "SQRT", V.math_n(nt, "ADD", V.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
                                          V.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    tip_hot = V.map_range(nt, r_cyl, 0.014, 0.036, 1.0, 0.0, "SMOOTHSTEP")
    vh = nt.nodes.new("ShaderNodeValue")
    vh.name, vh.label, vh.outputs[0].default_value = "VaneHeat", "VaneHeat", 0.15
    for f, val in ((1, 0.10), (1482, 0.35), (1536, 0.58), (1560, 1.00), (1592, 0.72), (1698, 1.00), (1860, 0.96), (1940, 0.25), (C.TOTAL_FRAMES, 0.10)):
        vh.outputs[0].default_value = float(val)
        vh.outputs[0].keyframe_insert("default_value", frame=f)
    nt.links.new(V.math_n(nt, "MULTIPLY", tip_hot, V.map_range(nt, vh.outputs[0], 0.0, 1.0, 0.0, 3.2)), bsdf.inputs["Emission Strength"])
    return mat


def _build_jet_airframe(root: Any) -> Any:
    """Authentic USAF FS 36118 / FS 36270 matte gunship-grey QF-16 with airflow weathering & post-blast aft scorch."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Jet_Airframe")
    maps = _fetch_pbr((("acg", "PaintedMetal012"), ("acg", "Metal049A"), ("acg", "Metal009")))
    vec = V.obj_vec(nt, root, (1.0, 1.0, 1.0))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (2.4, 2.4, 2.4)), maps,
                                 (0.18, 0.20, 0.24, 1.0), (0.105, 0.120, 0.140, 1.0), 0.46, 0.64, 0.20, 0.28, ao_fac=0.55)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    # Large-scale airflow-stretched weathering noise (zero crossed TexWave grid lines!)
    pnl = V.noise(nt, V.obj_vec(nt, root, (0.35, 3.5, 3.5)), 2.8, detail=6.0, rough=0.58).outputs["Fac"]
    # Two-tone tactical USAF gunship grey: FS 36118 dark dorsal -> FS 36270 lighter lower belly
    belly_m = V.map_range(nt, sep.outputs["Z"], 0.36, -0.18, 0.0, 1.0, "SMOOTHSTEP")
    tone_m = V.mix_n(nt, "FLOAT", 0.32, 0.0, 0.0, a_sock=belly_m, b_sock=pnl)
    base_c = V.mix_n(nt, "RGBA", tone_m, (0.075, 0.088, 0.105, 1.0), (0.135, 0.152, 0.176, 1.0))
    if col_s is not None:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.0
        nt.links.new(col_s, hsv.inputs["Color"])
        base_c = V.mix_n(nt, "RGBA", 0.22, (0.105, 0.120, 0.140, 1.0), (0.105, 0.120, 0.140, 1.0), a_sock=base_c, b_sock=hsv.outputs["Color"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 4, 0.26
    ao_c = V.mix_n(nt, "RGBA", V.map_range(nt, ao.outputs["AO"], 0.18, 0.94, 0.0, 1.0, "SMOOTHSTEP"),
                   (0.032, 0.038, 0.048, 1.0), (0.105, 0.120, 0.140, 1.0), b_sock=base_c)
    edge = _masked_edge_wear(nt, root, 0.528, 0.585, 0.24, scale=6.5)
    worn = V.mix_n(nt, "RGBA", edge, (0.105, 0.120, 0.140, 1.0), (0.22, 0.245, 0.285, 1.0), a_sock=ao_c)

    # Animated aft tail blast scorch darkening after EV["tail_blast"] (f >= 1922)
    sv = nt.nodes.new("ShaderNodeValue")
    sv.name, sv.label, sv.outputs[0].default_value = "TailBlastScorch", "TailBlastScorch", 0.0
    for f, val in ((1, 0.0), (C.EV["tail_blast"] - 1, 0.0), (C.EV["tail_blast"] + 3, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sv.outputs[0].default_value = float(val)
        sv.outputs[0].keyframe_insert("default_value", frame=f)
    scorch_n = V.noise(nt, V.obj_vec(nt, root, (2.8, 2.8, 2.8)), 3.5, detail=6.0, rough=0.68).outputs["Fac"]
    scorch_m = V.math_n(nt, "MULTIPLY", V.math_n(nt, "MULTIPLY", sv.outputs[0], V.map_range(nt, sep.outputs["X"], -0.50, -1.95, 0.0, 1.0, "SMOOTHSTEP"), clamp=True),
                        V.map_range(nt, scorch_n, 0.18, 0.80, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(V.mix_n(nt, "RGBA", scorch_m, (0.105, 0.120, 0.140, 1.0), (0.012, 0.012, 0.015, 1.0), a_sock=worn), bsdf.inputs["Base Color"])
    nt.links.new(V.map_range(nt, pnl, 0.15, 0.85, 0.16, 0.24, "SMOOTHSTEP"), bsdf.inputs["Metallic"])
    nt.links.new(V.math_n(nt, "ADD", V.map_range(nt, pnl, 0.10, 0.90, 0.46, 0.64, "SMOOTHSTEP"), V.math_n(nt, "MULTIPLY", scorch_m, v1=0.28), clamp=True),
                 bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, (("Anisotropic", 0.12), ("Coat Weight", 0.0), ("Specular IOR Level", 0.36)))
    _set_dark_tints(bsdf, (0.12, 0.14, 0.18, 1.0), (0.05, 0.06, 0.08, 1.0))
    _add_micro_bump(nt, V.math_n(nt, "MULTIPLY", pnl, v1=0.35), bsdf, 0.12, 0.0010, n_out)
    return mat


def _build_jet_exhaust_nozzle(root: Any) -> Any:
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Jet_ExhaustNozzle")
    maps = _fetch_pbr((("ph", "rusty_metal_02"), ("acg", "Metal009")))
    _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (6.0, 6.0, 6.0)), maps,
                  (0.12, 0.11, 0.16, 1.0), (0.08, 0.075, 0.12, 1.0), 0.22, 0.40, 0.95, 0.55)
    _set_bsdf(bsdf, (("Anisotropic", 0.54), ("Coat Weight", 0.0)))
    _set_dark_tints(bsdf, (0.22, 0.17, 0.24, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(V.obj_vec(nt, root), sep.inputs["Vector"])
    r_cyl = V.math_n(nt, "SQRT", V.math_n(nt, "ADD", V.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
                                          V.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    core_m = V.math_n(nt, "MULTIPLY", V.map_range(nt, r_cyl, 0.12, 0.25, 1.0, 0.0, "SMOOTHSTEP"),
                      V.map_range(nt, sep.outputs["X"], -1.80, -2.18, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ab_v = nt.nodes.new("ShaderNodeValue")
    ab_v.name = ab_v.label = "AfterburnerGlow"
    ab_v.outputs[0].default_value = 1.0
    for f, val in ((1, 1.0), (C.EV["tail_blast"] - 1, 1.0), (C.EV["tail_blast"] + 6, 0.24), (C.TOTAL_FRAMES, 0.12)):
        ab_v.outputs[0].default_value = float(val)
        ab_v.outputs[0].keyframe_insert("default_value", frame=f)
    nt.links.new(V.mix_n(nt, "RGBA", core_m, (1.0, 0.38, 0.012, 1.0), (1.0, 0.90, 0.48, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(V.math_n(nt, "MULTIPLY", V.math_n(nt, "MULTIPLY", core_m, ab_v.outputs[0]), v1=14.0), bsdf.inputs["Emission Strength"])
    return mat


def _build_precision_internals(root: Any) -> dict[str, Any]:
    """Gold-anodized gimbal, wound copper micro-coils, honed Stirling stainless piston & matte stencil."""
    # Gold anodized precision gimbal & Cassegrain optics (zero fake glow!)
    mg, ntg, bg, _ = _new_pbr_mat("Mat_Missile_GoldHighlight")
    ng = V.noise(ntg, V.obj_vec(ntg, root, (44.0, 44.0, 44.0)), 4.5, detail=5.0).outputs["Fac"]
    _set_bsdf(bg, (("Base Color", (0.96, 0.70, 0.20, 1.0)), ("Metallic", 0.99), ("Anisotropic", 0.42),
                   ("Coat Weight", 0.22), ("Coat Roughness", 0.08)))
    ntg.links.new(V.map_range(ntg, ng, 0.2, 0.8, 0.08, 0.16), bg.inputs["Roughness"])
    _add_micro_bump(ntg, ng, bg, 0.025, 0.00006)

    # Wound enameled copper micro-coils & Stirling radiator fins
    mc, ntc, bc, _ = _new_pbr_mat("Mat_Missile_CopperCoil")
    w = ntc.nodes.new("ShaderNodeTexWave")
    w.wave_type, w.bands_direction, w.inputs["Scale"].default_value = "BANDS", "X", 280.0
    ntc.links.new(V.obj_vec(ntc, root, (1.0, 1.0, 1.0)), w.inputs["Vector"])
    ntc.links.new(V.mix_n(ntc, "RGBA", w.outputs["Fac"], (0.64, 0.24, 0.09, 1.0), (0.92, 0.46, 0.20, 1.0)), bc.inputs["Base Color"])
    _set_bsdf(bc, (("Metallic", 0.98), ("Roughness", 0.18), ("Anisotropic", 0.62), ("Coat Weight", 0.30), ("Coat Roughness", 0.10)))
    _add_micro_bump(ntc, w.outputs["Fac"], bc, 0.28, 0.00018)

    # Honed stainless-steel Stirling linear cryo-cooler piston
    mp, ntp, bp, _ = _new_pbr_mat("Mat_Missile_StirlingPiston")
    np_t = V.noise(ntp, V.obj_vec(ntp, root, (220.0, 24.0, 24.0)), 4.0, detail=5.0).outputs["Fac"]
    _set_bsdf(bp, (("Base Color", (0.76, 0.80, 0.85, 1.0)), ("Metallic", 0.99), ("Anisotropic", 0.68)))
    ntp.links.new(V.map_range(ntp, np_t, 0.2, 0.8, 0.07, 0.15), bp.inputs["Roughness"])
    _add_micro_bump(ntp, np_t, bp, 0.035, 0.00006)

    # Official channel branding: neutral matte stenciled aerospace paint (Emission = 0.0!)
    ms, nts, bs, _ = _new_pbr_mat("Mat_Missile_StencilBrand")
    ns = V.noise(nts, V.obj_vec(nts, root, (140.0, 140.0, 140.0)), 5.0, detail=5.0).outputs["Fac"]
    _set_bsdf(bs, (("Base Color", (0.90, 0.92, 0.95, 1.0)), ("Metallic", 0.02), ("Roughness", 0.54),
                   ("Specular IOR Level", 0.32), ("Emission Strength", 0.0)))
    _add_micro_bump(nts, ns, bs, 0.03, 0.00005)
    # Bright satin-anodized brushed aluminum cutaway bay interior liner (kills black bay void)
    mb, ntb, bb, _ = _new_pbr_mat("Mat_Seeker_BaySatinAlu")
    nb = V.noise(ntb, V.obj_vec(ntb, root, (240.0, 26.0, 26.0)), 4.2, detail=5.0).outputs["Fac"]
    _set_bsdf(bb, (("Base Color", (0.52, 0.56, 0.62, 1.0)), ("Metallic", 0.52), ("Roughness", 0.40),
                   ("Anisotropic", 0.45), ("Specular IOR Level", 0.52)))
    _add_micro_bump(ntb, nb, bb, 0.045, 0.00010)
    return {"gold_highlight": mg, "copper_coil": mc, "stirling_piston": mp, "stencil_brand": ms, "bay_satin_alu": mb}


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all aerospace PBR, precision optical/thermal & AgX VFX materials."""
    m_root = V.pick_root(local_roots, "missile", "hero")
    d_root = V.pick_root(local_roots, "drone", "target", "missile", "hero")
    mats: dict[str, Any] = {
        "missile_white": _build_missile_white(m_root),
        "missile_titanium": _build_missile_titanium(m_root),
        "missile_chassis": _build_metal_variant("Mat_Missile_Chassis", m_root, "Metal051A", (0.68, 0.72, 0.78, 1.0), (0.58, 0.62, 0.68, 1.0), 0.20, 0.34, 0.90, 0.54),
        "missile_cut": _build_metal_variant("Mat_Missile_Cutaway", m_root, "Metal009", (0.16, 0.18, 0.22, 1.0), (0.11, 0.13, 0.17, 1.0), 0.24, 0.38, 0.92, 0.46),
        "carbon_fin": _build_carbon_fin(m_root),
        "tungsten_vane": _build_tungsten_vane(m_root),
        "jet_airframe": _build_jet_airframe(d_root),
        "jet_exhaust_nozzle": _build_jet_exhaust_nozzle(d_root),
    }
    mats.update(_build_precision_internals(m_root))
    mats.update(T.build_thermal_optical_materials(local_roots))
    mats.update(V.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
