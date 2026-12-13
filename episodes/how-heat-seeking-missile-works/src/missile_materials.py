"""missile_materials.py — Episode #06 Satin Titanium, Weathered Aerospace Paint, Glowing Nozzle & FLIR (<= 350 lines)."""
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
import missile_mat_vfx as V  # noqa: E402

RGBA = tuple[float, float, float, float]

def _new_pbr_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat, nt, out = V.new_mat(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat, nt, bsdf, out

def _set_bsdf(bsdf: Any, specs: tuple[tuple[str, Any], ...]) -> None:
    for nm, val in specs:
        if nm in bsdf.inputs:
            sock = bsdf.inputs[nm]
            sock.default_value = float(val[0]) if isinstance(val, tuple) and not hasattr(sock.default_value, "__len__") else val

def _set_dark_tints(bsdf: Any, spec_rgba: RGBA = (0.14, 0.16, 0.20, 1.0), sheen_rgba: RGBA = (0.06, 0.07, 0.09, 1.0)) -> None:
    _set_bsdf(bsdf, (("Specular Tint", spec_rgba), ("Sheen Tint", sheen_rgba), ("Sheen Weight", 0.04), ("Sheen Roughness", 0.65)))

def _add_micro_bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float, prev_norm: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height, bp.inputs["Height"])
    if prev_norm is not None: nt.links.new(prev_norm, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def _fetch_pbr(candidates: tuple[tuple[str, str], ...]) -> dict[str, Path]:
    for source, aid in candidates:
        try: return cc0.fetch_ambientcg_pbr(aid, res="2K-JPG") if source == "acg" else cc0.fetch_polyhaven_pbr(aid, res="2k")
        except Exception: continue  # noqa: BLE001
    return {}

def _wire_pbr_box(
    nt: Any, bsdf: Any, vec: Any, maps: dict[str, Path], tint: RGBA, fallback_col: RGBA,
    r_lo: float, r_hi: float, metallic_default: float, norm_str: float, ao_fac: float = 0.55,
) -> tuple[Any, Any]:
    """Wire canonical 2K PBR keys (`albedo`,`ao`,`roughness`,`metallic`,`normal`) via BOX projection."""
    def _tex(key: str, nc: bool) -> Any | None:
        fp = maps.get(key)
        if not fp: return None
        tx = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(fp), check_existing=True)
        img.colorspace_settings.name = "Non-Color" if nc else "sRGB"
        tx.image, tx.projection, tx.projection_blend = img, "BOX", 0.25
        nt.links.new(vec, tx.inputs["Vector"]); return tx.outputs["Color"]

    alb, ao_t = _tex("albedo", False), _tex("ao", True)
    col_s = V.mix_n(nt, "RGBA", 1.0, (1.0, 1.0, 1.0, 1.0), tint, a_sock=alb, blend="MULTIPLY") if alb else None
    if col_s and ao_t:
        col_s = V.mix_n(nt, "RGBA", ao_fac, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=col_s, b_sock=ao_t, blend="MULTIPLY")
    if col_s: nt.links.new(col_s, bsdf.inputs["Base Color"])
    else: bsdf.inputs["Base Color"].default_value = fallback_col
    r_tex, m_tex, n_tex = _tex("roughness", True), _tex("metallic", True), _tex("normal", True)
    if r_tex: nt.links.new(V.map_range(nt, r_tex, 0.08, 0.92, r_lo, r_hi), bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = 0.5 * (r_lo + r_hi)
    if m_tex and metallic_default > 0.45:
        nt.links.new(V.map_range(nt, m_tex, 0.0, 1.0, max(0.0, metallic_default - 0.10), min(1.0, metallic_default + 0.05)), bsdf.inputs["Metallic"])
    else: bsdf.inputs["Metallic"].default_value = float(metallic_default)
    n_out = None
    if n_tex:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", float(norm_str)
        nt.links.new(n_tex, nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"]); n_out = nm.outputs["Normal"]
    return col_s, n_out


def _build_missile_white(root: Any) -> bpy.types.Material:
    """Weathered satin aerospace AIM-9X tactical paint (`PaintedMetal012` PBR + airflow streaks + edge wear)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_White")
    maps = _fetch_pbr((("acg", "PaintedMetal012"), ("acg", "Metal016")))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (10.5, 10.5, 10.5)), maps,
                                 (0.90, 0.92, 0.95, 1.0), (0.76, 0.78, 0.82, 1.0), 0.26, 0.52, 0.16, 0.34, ao_fac=0.45)
    streak = V.noise(nt, V.obj_vec(nt, root, (0.9, 10.5, 10.5)), 2.8, detail=6.0, rough=0.62).outputs["Fac"]
    clean_c = V.mix_n(nt, "RGBA", 0.40, (0.77, 0.79, 0.83, 1.0), (0.77, 0.79, 0.83, 1.0), b_sock=col_s) if col_s else None
    dirty_c = V.mix_n(nt, "RGBA", V.map_range(nt, streak, 0.28, 0.82, 0.0, 0.24),
                      (0.77, 0.79, 0.83, 1.0), (0.44, 0.47, 0.52, 1.0), a_sock=clean_c)
    edge = V.map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], 0.525, 0.585, 0.0, 0.38, "SMOOTHSTEP")
    nt.links.new(V.mix_n(nt, "RGBA", edge, (0.77, 0.79, 0.83, 1.0), (0.88, 0.90, 0.94, 1.0), a_sock=dirty_c), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (("Specular IOR Level", 0.46), ("Coat Weight", 0.10), ("Coat Roughness", 0.26)))
    _add_micro_bump(nt, V.noise(nt, V.obj_vec(nt, root, (32.0, 16.0, 16.0)), 4.5).outputs["Fac"], bsdf, 0.062, 0.00022, n_out)
    return mat


def _build_missile_titanium(root: Any) -> bpy.types.Material:
    """Machined aerospace titanium collar: deep AO crevices, directional grain & crisp silver edge chipping."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_Titanium")
    maps = _fetch_pbr((("acg", "Metal051A"), ("acg", "Metal009")))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (8.0, 8.0, 8.0)), maps,
                                 (0.24, 0.27, 0.32, 1.0), (0.14, 0.16, 0.20, 1.0), 0.20, 0.42, 0.92, 0.44)
    base_ti = V.mix_n(nt, "RGBA", 0.52, (0.14, 0.16, 0.20, 1.0), (0.14, 0.16, 0.20, 1.0), b_sock=col_s) if col_s else None
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value = 4, 0.032
    ao_c = V.mix_n(nt, "RGBA", V.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"),
                   (0.055, 0.065, 0.082, 1.0), (0.16, 0.18, 0.22, 1.0), b_sock=base_ti)
    edge = V.map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], 0.518, 0.572, 0.0, 0.62, "SMOOTHSTEP")
    nt.links.new(V.mix_n(nt, "RGBA", edge, (0.14, 0.16, 0.20, 1.0), (0.48, 0.52, 0.58, 1.0), a_sock=ao_c), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (("Anisotropic", 0.58), ("Coat Weight", 0.0), ("Specular IOR Level", 0.52)))
    _set_dark_tints(bsdf, (0.20, 0.23, 0.28, 1.0), (0.06, 0.07, 0.09, 1.0))
    _add_micro_bump(nt, V.noise(nt, V.obj_vec(nt, root, (260.0, 16.0, 16.0)), 4.0).outputs["Fac"], bsdf, 0.082, 0.00014, n_out)
    return mat


def _build_missile_chassis(root: Any) -> bpy.types.Material:
    """Machined brushed aluminum/titanium cutaway interior chassis bulkhead (catches light cleanly inside f=340!)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_Chassis")
    maps = _fetch_pbr((("acg", "Metal051A"), ("acg", "Metal009")))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (9.0, 9.0, 9.0)), maps,
                                 (0.46, 0.50, 0.56, 1.0), (0.36, 0.39, 0.44, 1.0), 0.28, 0.40, 0.86, 0.38)
    if col_s is None:
        bsdf.inputs["Base Color"].default_value = (0.36, 0.39, 0.44, 1.0)
    _set_bsdf(bsdf, (("Anisotropic", 0.50), ("Coat Weight", 0.0)))
    _add_micro_bump(nt, V.noise(nt, V.obj_vec(nt, root, (180.0, 24.0, 24.0)), 4.0).outputs["Fac"], bsdf, 0.05, 0.00010, n_out)
    return mat


def _build_missile_cut(root: Any) -> bpy.types.Material:
    """Dark CNC solid wall-thickness cutaway edge & tungsten continuous-rod shrapnel (`Metal009` 2K)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_Cutaway")
    maps = _fetch_pbr((("acg", "Metal009"), ("acg", "Metal051A")))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (7.0, 7.0, 7.0)), maps,
                                 (0.18, 0.20, 0.24, 1.0), (0.12, 0.14, 0.18, 1.0), 0.26, 0.40, 0.90, 0.45)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value = 4, 0.025
    ao_f = V.map_range(nt, ao.outputs["AO"], 0.20, 0.95, 0.45, 1.0, "SMOOTHSTEP")
    nt.links.new(V.mix_n(nt, "RGBA", ao_f, (0.04, 0.045, 0.055, 1.0), (0.15, 0.17, 0.21, 1.0), b_sock=col_s), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (("Anisotropic", 0.45), ("Coat Weight", 0.0)))
    _set_dark_tints(bsdf, (0.16, 0.18, 0.22, 1.0), (0.06, 0.07, 0.09, 1.0))
    _add_micro_bump(nt, V.noise(nt, V.obj_vec(nt, root, (160.0, 420.0, 420.0)), 3.5).outputs["Fac"], bsdf, 0.07, 0.00012, n_out)
    return mat


def _build_carbon_fin(root: Any) -> bpy.types.Material:
    """Dark anodized carbon-fiber composite fins (`Fabric004` 2K twill + dark Specular/Sheen Tint)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_CarbonFin")
    maps = _fetch_pbr((("acg", "Fabric004"), ("acg", "Metal009")))
    _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (14.0, 14.0, 14.0)), maps,
                  (0.052, 0.056, 0.065, 1.0), (0.032, 0.036, 0.044, 1.0), 0.28, 0.44, 0.30, 0.80)
    _set_bsdf(bsdf, (("Specular IOR Level", 0.38), ("Coat Weight", 0.22), ("Coat Roughness", 0.18)))
    _set_dark_tints(bsdf, (0.10, 0.12, 0.15, 1.0), (0.05, 0.06, 0.08, 1.0))
    return mat


def _build_sapphire_dome() -> bpy.types.Material:
    """Thin-walled optical sapphire IR dome (`IOR 1.45`, crystal-clear zero-facet refraction, shadow bypass)."""
    mat, nt, bsdf, out = _new_pbr_mat("Mat_Missile_SapphireDome")
    _set_bsdf(bsdf, (("Base Color", (0.96, 0.98, 1.0, 1.0)), ("Roughness", 0.010), ("IOR", 1.45),
                     ("Transmission Weight", 0.97), ("Transmission", 0.97), ("Coat Weight", 0.65), ("Coat Roughness", 0.012),
                     ("Emission Color", (0.38, 0.72, 1.0, 1.0))))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.14
    nt.links.new(V.map_range(nt, lw.outputs["Fresnel"], 0.55, 1.0, 0.0, 0.10, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    V.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_cryo_frost(root: Any) -> bpy.types.Material:
    """77K Stirling cryo-cooler crunchy rime-ice crust (`scale=(14,14,14)`, Coat=0, frosty white + cyan edge glow)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_CryoFrost")
    chill = nt.nodes.new("ShaderNodeValue")
    chill.name, chill.label, chill.outputs[0].default_value = "CryoChill", "CryoChill", 0.12
    for f in (1, 290, 315, 332, 348, 376, 410, 510, C.TOTAL_FRAMES):
        chill.outputs[0].default_value = C.cryo_chill_factor(float(f))
        chill.outputs[0].keyframe_insert("default_value", frame=f)

    cryst = V.noise(nt, V.obj_vec(nt, root, (14.0, 14.0, 14.0)), 5.0, detail=10.0, rough=0.78).outputs["Fac"]
    fine = V.noise(nt, V.obj_vec(nt, root, (36.0, 36.0, 36.0)), 4.5, detail=8.0, rough=0.74).outputs["Fac"]
    ice_col = V.mix_n(nt, "RGBA", cryst, (0.82, 0.93, 1.0, 1.0), (0.98, 0.99, 1.0, 1.0))
    nt.links.new(V.mix_n(nt, "RGBA", chill.outputs[0], (0.34, 0.40, 0.46, 1.0), (0.96, 0.99, 1.0, 1.0), b_sock=ice_col), bsdf.inputs["Base Color"])
    nt.links.new(V.mix_n(nt, "FLOAT", chill.outputs[0], 0.85, 0.0), bsdf.inputs["Metallic"])
    r_frost = V.map_range(nt, cryst, 0.15, 0.85, 0.68, 0.88)
    nt.links.new(V.mix_n(nt, "FLOAT", chill.outputs[0], 0.24, 0.78, b_sock=r_frost), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, (("Subsurface Weight", 0.14), ("Specular IOR Level", 0.22), ("Coat Weight", 0.0),
                     ("Emission Color", (0.22, 0.86, 1.0, 1.0))))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    nt.links.new(V.math_n(nt, "MULTIPLY", chill.outputs[0], V.map_range(nt, lw.outputs["Facing"], 0.25, 0.95, 0.10, 1.05, "SMOOTHSTEP")),
                 bsdf.inputs["Emission Strength"])
    _add_micro_bump(nt, V.mix_n(nt, "FLOAT", 0.42, 0.0, 0.0, a_sock=cryst, b_sock=fine), bsdf, 0.75, 0.0014)
    return mat


def _build_ir_sensor_chip(root: Any) -> bpy.types.Material:
    """128x128 InSb focal-plane IR silicon wafer: obsidian mirror + crossed pixel grid + cyan-violet AR sheen."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_IRSensorChip")
    vec = V.obj_vec(nt, root, (1.0, 1.0, 1.0))
    wy, wz = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 150.0
    wz.wave_type, wz.bands_direction, wz.inputs["Scale"].default_value = "BANDS", "Z", 150.0
    nt.links.new(vec, wy.inputs["Vector"]); nt.links.new(vec, wz.inputs["Vector"])
    grid = V.mix_n(nt, "FLOAT", 0.5, 0.0, 0.0, a_sock=wy.outputs["Fac"], b_sock=wz.outputs["Fac"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.24
    nt.links.new(V.mix_n(nt, "RGBA", lw.outputs["Facing"], (0.012, 0.020, 0.042, 1.0), (0.06, 0.14, 0.28, 1.0)), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (("Metallic", 0.88), ("Roughness", 0.06), ("Coat Weight", 0.95), ("Coat Roughness", 0.025),
                     ("Emission Color", (0.18, 0.68, 1.0, 1.0))))
    nt.links.new(V.map_range(nt, grid, 0.68, 0.98, 0.08, 0.55, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    _add_micro_bump(nt, grid, bsdf, 0.14, 0.00008)
    return mat


def _build_tungsten_vane(root: Any) -> bpy.types.Material:
    """Heat-blued tungsten-copper JVC vanes with radial-distance cherry-amber inner tip glow (r<36mm; hinges dark)."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_TungstenVane")
    maps = _fetch_pbr((("ph", "rusty_metal_02"), ("acg", "Metal009")))
    _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (9.0, 9.0, 9.0)), maps,
                  (0.11, 0.10, 0.13, 1.0), (0.08, 0.075, 0.10, 1.0), 0.28, 0.44, 0.92, 0.55)
    _set_bsdf(bsdf, (("Anisotropic", 0.44), ("Coat Weight", 0.0), ("Emission Color", (1.0, 0.28, 0.01, 1.0))))
    _set_dark_tints(bsdf, (0.18, 0.14, 0.16, 1.0), (0.06, 0.05, 0.07, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(V.obj_vec(nt, root), sep.inputs["Vector"])
    r_cyl = V.math_n(nt, "SQRT", V.math_n(nt, "ADD", V.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
                                          V.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    tip_hot = V.map_range(nt, r_cyl, 0.014, 0.036, 1.0, 0.0, "SMOOTHSTEP")
    vh = nt.nodes.new("ShaderNodeValue")
    vh.name, vh.label, vh.outputs[0].default_value = "VaneHeat", "VaneHeat", 0.15
    for f, val in ((1, 0.10), (1482, 0.35), (1536, 0.55), (1560, 1.00), (1592, 0.68), (1698, 1.00), (1860, 0.95), (1940, 0.25), (C.TOTAL_FRAMES, 0.10)):
        vh.outputs[0].default_value = float(val); vh.outputs[0].keyframe_insert("default_value", frame=f)
    nt.links.new(V.math_n(nt, "MULTIPLY", tip_hot, V.map_range(nt, vh.outputs[0], 0.0, 1.0, 0.0, 2.4)), bsdf.inputs["Emission Strength"])
    return mat


def _build_jet_airframe(root: Any) -> bpy.types.Material:
    """QF-16 USAF weathered aerospace aluminum/titanium panels: high-contrast AO crevices + bare-metal edge wear."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Jet_Airframe")
    maps = _fetch_pbr((("acg", "Metal049A"), ("acg", "Metal032"), ("acg", "Metal009")))
    col_s, n_out = _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (2.6, 2.6, 2.6)), maps,
                                 (0.66, 0.70, 0.76, 1.0), (0.34, 0.37, 0.42, 1.0), 0.24, 0.50, 0.56, 0.42, ao_fac=0.52)
    pnl = V.noise(nt, V.obj_vec(nt, root, (1.1, 2.2, 2.2)), 3.2, detail=4.0, rough=0.45).outputs["Fac"]
    base_c = V.mix_n(nt, "RGBA", V.map_range(nt, pnl, 0.32, 0.68, 0.0, 1.0, "SMOOTHSTEP"),
                     (0.21, 0.24, 0.29, 1.0), (0.43, 0.47, 0.53, 1.0))
    if col_s is not None:
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 0.0
        nt.links.new(col_s, hsv.inputs["Color"])
        base_c = V.mix_n(nt, "RGBA", 0.48, (0.34, 0.37, 0.42, 1.0), (0.34, 0.37, 0.42, 1.0), a_sock=base_c, b_sock=hsv.outputs["Color"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value = 4, 0.22
    ao_c = V.mix_n(nt, "RGBA", V.map_range(nt, ao.outputs["AO"], 0.20, 0.94, 0.0, 1.0, "SMOOTHSTEP"),
                   (0.08, 0.095, 0.115, 1.0), (0.34, 0.37, 0.42, 1.0), b_sock=base_c)
    edge = V.map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Pointiness"], 0.522, 0.578, 0.0, 0.55, "SMOOTHSTEP")
    nt.links.new(V.mix_n(nt, "RGBA", edge, (0.34, 0.37, 0.42, 1.0), (0.64, 0.68, 0.74, 1.0), a_sock=ao_c), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, (("Anisotropic", 0.42), ("Coat Weight", 0.12), ("Coat Roughness", 0.24), ("Specular IOR Level", 0.50)))
    _set_dark_tints(bsdf, (0.26, 0.30, 0.36, 1.0), (0.10, 0.11, 0.14, 1.0))
    _add_micro_bump(nt, pnl, bsdf, 0.06, 0.0005, n_out); return mat


def _build_jet_exhaust_nozzle(root: Any) -> bpy.types.Material:
    """F-16 heat-blued turkey-feather titanium nozzle with searing incandescent molten orange-white inner core."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Jet_ExhaustNozzle")
    maps = _fetch_pbr((("ph", "rusty_metal_02"), ("acg", "Metal009")))
    _wire_pbr_box(nt, bsdf, V.obj_vec(nt, root, (6.0, 6.0, 6.0)), maps,
                  (0.12, 0.11, 0.15, 1.0), (0.08, 0.075, 0.11, 1.0), 0.24, 0.42, 0.94, 0.55)
    _set_bsdf(bsdf, (("Anisotropic", 0.52), ("Coat Weight", 0.0))); _set_dark_tints(bsdf, (0.20, 0.16, 0.22, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(V.obj_vec(nt, root), sep.inputs["Vector"])
    r_cyl = V.math_n(nt, "SQRT", V.math_n(nt, "ADD", V.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]),
                                          V.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    core_m = V.math_n(nt, "MULTIPLY", V.map_range(nt, r_cyl, 0.12, 0.25, 1.0, 0.0, "SMOOTHSTEP"),
                      V.map_range(nt, sep.outputs["X"], -1.80, -2.18, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ab_v = nt.nodes.new("ShaderNodeValue"); ab_v.name = ab_v.label = "AfterburnerGlow"; ab_v.outputs[0].default_value = 1.0
    for f, val in ((1, 1.0), (C.EV["tail_blast"] - 1, 1.0), (C.EV["tail_blast"] + 6, 0.28), (C.TOTAL_FRAMES, 0.15)):
        ab_v.outputs[0].default_value = float(val); ab_v.outputs[0].keyframe_insert("default_value", frame=f)
    nt.links.new(V.mix_n(nt, "RGBA", core_m, (1.0, 0.42, 0.015, 1.0), (1.0, 0.94, 0.62, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(V.math_n(nt, "MULTIPLY", V.math_n(nt, "MULTIPLY", core_m, ab_v.outputs[0]), v1=22.0), bsdf.inputs["Emission Strength"])
    return mat


def _build_jet_thermal_ir(root: Any) -> bpy.types.Material:
    """Authentic FLIR Ironbow thermal camera shader: tight 0.62m tailpipe core + warm amber swept wings & rim."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Jet_ThermalIR")
    vec = V.obj_vec(nt, root, (1.0, 1.0, 1.0)); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    d_tail = V.vmath(nt, "LENGTH", V.vmath(nt, "SUBTRACT", vec, vec1=(-2.38, 0.0, 0.0)))
    tail_hot = V.map_range(nt, d_tail, 0.18, 0.62, 1.0, 0.0, "SMOOTHSTEP")
    wing_z = V.map_range(nt, sep.outputs["Z"], 0.35, 0.65, 1.0, 0.0, "SMOOTHSTEP")
    wing_span = V.math_n(nt, "MULTIPLY", V.map_range(nt, V.math_n(nt, "ABSOLUTE", sep.outputs["Y"]), 0.26, 1.38, 0.0, 0.78, "SMOOTHSTEP"), wing_z, clamp=True)
    aft_grad = V.math_n(nt, "MULTIPLY", V.map_range(nt, sep.outputs["X"], -2.40, 1.60, 0.44, 0.06, "SMOOTHSTEP"), wing_z, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    edge_f = V.map_range(nt, lw.outputs["Facing"], 0.28, 0.94, 0.0, 0.45, "SMOOTHSTEP")
    n_th = V.noise(nt, vec, 2.4, detail=5.0, rough=0.55).outputs["Fac"]
    body_h = V.math_n(nt, "MULTIPLY", aft_grad, V.map_range(nt, n_th, 0.0, 1.0, 0.75, 1.15), clamp=True)
    wing_h = V.math_n(nt, "ADD", wing_span, V.math_n(nt, "MULTIPLY", wing_span, edge_f), clamp=True)
    heat = V.math_n(nt, "MAXIMUM", V.math_n(nt, "MAXIMUM", body_h, wing_h, clamp=True), tail_hot, clamp=True)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.06, (0.02, 0.06, 0.24, 1.0)
    cr.elements.new(0.32).color = (0.04, 0.12, 0.38, 1.0); cr.elements.new(0.50).color = (1.0, 0.34, 0.006, 1.0)
    cr.elements.new(0.74).color = (1.0, 0.60, 0.024, 1.0); cr.elements[-1].position, cr.elements[-1].color = 0.92, (1.0, 0.88, 0.42, 1.0)
    nt.links.new(heat, ramp.inputs["Fac"])
    wing_rim = V.math_n(nt, "MULTIPLY", V.map_range(nt, wing_span, 0.18, 0.68, 0.0, 1.0, "SMOOTHSTEP"),
                        V.map_range(nt, lw.outputs["Facing"], 0.45, 0.94, 0.0, 0.55, "SMOOTHSTEP"), clamp=True)
    em_col = V.mix_n(nt, "RGBA", wing_rim, (1.0, 0.60, 0.02, 1.0), (0.14, 0.95, 0.82, 1.0), a_sock=ramp.outputs["Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = 0.58
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(V.math_n(nt, "MAXIMUM", V.map_range(nt, heat, 0.05, 0.62, 0.45, 2.45, "SMOOTHSTEP"),
                          V.map_range(nt, heat, 0.62, 0.95, 2.45, 6.50, "SMOOTHSTEP")), bsdf.inputs["Emission Strength"])
    return mat

def _build_jet_thermal_nozzle() -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Jet_ThermalNozzle")
    _set_bsdf(bsdf, (("Base Color", (1.0, 0.88, 0.42, 1.0)), ("Roughness", 0.35), ("Emission Color", (1.0, 0.88, 0.42, 1.0)), ("Emission Strength", 8.5)))
    return mat

def _build_tail_debris() -> bpy.types.Material:
    """Weathered gunship-grey severed F-16 tailfin/panels with volcanic scorch & molten sheared-root heat glow."""
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Jet_TailDebris")
    n = V.noise(nt, V.obj_vec(nt, None, (4.5, 4.5, 4.5)), 3.2, detail=6.0, rough=0.64).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(V.obj_vec(nt, None), sep.inputs["Vector"])
    char = V.math_n(nt, "MULTIPLY", V.map_range(nt, sep.outputs["Y"], -0.02, -0.22, 0.0, 1.0, "SMOOTHSTEP"),
                    V.map_range(nt, n, 0.20, 0.78, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    hot_rim = V.math_n(nt, "MULTIPLY", V.map_range(nt, sep.outputs["Y"], -0.13, -0.22, 0.0, 1.0, "SMOOTHSTEP"),
                       V.map_range(nt, n, 0.35, 0.80, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    panel = V.mix_n(nt, "RGBA", n, (0.14, 0.16, 0.195, 1.0), (0.28, 0.31, 0.36, 1.0))
    nt.links.new(V.mix_n(nt, "RGBA", char, (0.18, 0.20, 0.24, 1.0), (0.015, 0.014, 0.017, 1.0), a_sock=panel), bsdf.inputs["Base Color"])
    nt.links.new(V.map_range(nt, n, 0.18, 0.82, 0.36, 0.54, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    _set_bsdf(bsdf, (("Metallic", 0.54), ("Coat Weight", 0.0), ("Specular IOR Level", 0.42), ("Emission Color", (1.0, 0.38, 0.010, 1.0))))
    nt.links.new(V.math_n(nt, "MULTIPLY", hot_rim, v1=7.5), bsdf.inputs["Emission Strength"])
    _set_dark_tints(bsdf, (0.18, 0.20, 0.24, 1.0), (0.06, 0.07, 0.09, 1.0)); _add_micro_bump(nt, n, bsdf, 0.12, 0.00045)
    return mat

def _build_gold_highlight(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_GoldHighlight")
    n = V.noise(nt, V.obj_vec(nt, root, (40.0, 40.0, 40.0)), 4.5, detail=5.0).outputs["Fac"]
    _set_bsdf(bsdf, (("Base Color", (0.96, 0.68, 0.16, 1.0)), ("Metallic", 0.98), ("Anisotropic", 0.35),
                     ("Coat Weight", 0.25), ("Coat Roughness", 0.08), ("Emission Color", (1.0, 0.68, 0.14, 1.0)), ("Emission Strength", 0.14)))
    nt.links.new(V.map_range(nt, n, 0.2, 0.8, 0.09, 0.18), bsdf.inputs["Roughness"]); _add_micro_bump(nt, n, bsdf, 0.025, 0.00006); return mat

def _build_stencil_brand(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_pbr_mat("Mat_Missile_StencilBrand")
    n = V.noise(nt, V.obj_vec(nt, root, (120.0, 120.0, 120.0)), 5.0, detail=5.0).outputs["Fac"]
    _set_bsdf(bsdf, (("Base Color", (0.95, 0.97, 1.0, 1.0)), ("Metallic", 0.05), ("Roughness", 0.32),
                     ("Emission Color", (0.95, 0.97, 1.0, 1.0)), ("Emission Strength", 0.42)))
    _add_micro_bump(nt, n, bsdf, 0.02, 0.00005); return mat

def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 16 hard-surface/optical/thermal aerospace materials + merge 13 VFX shaders (29 total)."""
    m_root, d_root = V.pick_root(local_roots, "missile", "hero"), V.pick_root(local_roots, "drone", "target", "missile", "hero")
    mats: dict[str, Any] = {
        "missile_white": _build_missile_white(m_root), "missile_titanium": _build_missile_titanium(m_root),
        "missile_chassis": _build_missile_chassis(m_root), "missile_cut": _build_missile_cut(m_root),
        "carbon_fin": _build_carbon_fin(m_root), "sapphire_dome": _build_sapphire_dome(),
        "cryo_frost": _build_cryo_frost(m_root), "ir_sensor_chip": _build_ir_sensor_chip(m_root),
        "tungsten_vane": _build_tungsten_vane(m_root), "jet_airframe": _build_jet_airframe(d_root),
        "jet_exhaust_nozzle": _build_jet_exhaust_nozzle(d_root), "jet_thermal_ir": _build_jet_thermal_ir(d_root),
        "jet_thermal_nozzle": _build_jet_thermal_nozzle(), "tail_debris": _build_tail_debris(),
        "gold_highlight": _build_gold_highlight(m_root), "stencil_brand": _build_stencil_brand(m_root),
    }
    mats.update(V.build_vfx_materials(local_roots)); return mats

build_all_materials = build_materials
