"""claymore_materials.py — Real 2K PBR & AgX Ordnance/Woodland Materials for Ep #13 (Blender 5.3, <= 345 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import claymore_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.04, 0.05, 0.04, 1.0)
DARK_SPEC: RGBA = (0.12, 0.13, 0.10, 1.0)
OD_DRAB: RGBA = (0.042, 0.054, 0.028, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"; tex.image = img
    if box: tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"]); return tex


def _wire_pbr_core(
    nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *,
    box: bool, tint: RGBA, fallback_rgba: RGBA, rough_range: tuple[float, float],
    metallic_val: float, norm_str: float, ao_mix: float = 0.55, desat_albedo: bool = False,
) -> tuple[Any, Any]:
    """Wire canonical 2K PBR channels (`albedo`, `ao`, `roughness`, `metallic`, `normal`) without OBJECT NormalMap."""
    base_sock = None
    if "albedo" in maps:
        alb_out = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box).outputs["Color"]
        if desat_albedo:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.08, 1.05
            nt.links.new(alb_out, hsv.inputs["Color"]); alb_out = hsv.outputs["Color"]
        base_sock = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=alb_out)
        base_sock.node.blend_type = "MULTIPLY"
    else: bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_sock is not None:
        t_ao = _img_tex(nt, maps["ao"], vec_sock, non_color=True, box=box)
        base_sock = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_sock, b_sock=t_ao.outputs["Color"])
        base_sock.node.blend_type = "MULTIPLY"
    if "roughness" in maps:
        rough_sock = MV.map_range(nt, _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box).outputs["Color"], 0.12, 0.88, rough_range[0], rough_range[1])
    else: rough_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 120.0, detail=7.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.05:
        nt.links.new(MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else: bsdf.inputs["Metallic"].default_value = metallic_val
    norm_out = None
    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, non_color=True, box=box)
        if not box:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", norm_str
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"]); norm_out = nm.outputs["Normal"]
        else:
            sep, bp = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeBump")
            nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
            h_sock = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"])
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = norm_str * 0.42, 0.0009
            nt.links.new(h_sock, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); norm_out = bp.outputs["Normal"]
    return base_sock, norm_out


def _add_od_wear(nt: Any, bsdf: Any, base_sock: Any, vec: Any, base_rgba: RGBA, edge_rgba: RGBA, dust_rgba: RGBA) -> None:
    """Layer dark military crevice AO + noise-broken matte edge scuffing."""
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.028
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.14, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    crevice_col = MV.mix_n(nt, "RGBA", ao_fac, dust_rgba, base_rgba, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 180.0, detail=6.0, rough=0.66).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.550, 0.615, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.30, 0.84, 0.05, 0.30), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, base_rgba, edge_rgba, a_sock=crevice_col), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.08), (("Specular IOR Level", "Specular"), 0.18), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.82), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0)))


def _build_claymore_olive() -> bpy.types.Material:
    """Strong matte stippled OD fiberglass PBR (`Rough 0.62-0.76`, Voronoi Smooth F1 pebble + fiber mottling + AO)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Olive_Fiberglass", principled=True)
    vec = MV.obj_vec(nt, None, (8.5, 8.5, 8.5))
    maps = _fetch_pbr("ambientcg", "Plastic017A", ("ambientcg", "Plastic018B"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.068, 0.086, 0.044, 1.0), fallback_rgba=OD_DRAB, rough_range=(0.62, 0.76), metallic_val=0.02, norm_str=0.68, desat_albedo=True)
    # Multi-scale fiberglass resin mottling & directional glass-strand variation (kills smooth plastic look!)
    mot = MV.noise(nt, vec, 22.0, detail=7.0, rough=0.70).outputs["Fac"]
    fib = MV.noise(nt, MV.obj_vec(nt, None, (28.0, 220.0, 110.0)), 6.0, detail=7.0, rough=0.72).outputs["Fac"]
    m_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, mot, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.028, 0.038, 0.019, 1.0), (0.056, 0.070, 0.036, 1.0))
    base_m = MV.mix_n(nt, "RGBA", 0.55, OD_DRAB, OD_DRAB, a_sock=base_s, b_sock=m_col) if base_s is not None else m_col
    vn = nt.nodes.new("ShaderNodeTexVoronoi"); vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 1350.0
    nt.links.new(vec, vn.inputs["Vector"])
    grain = MV.mix_n(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=vn.outputs["Distance"], b_sock=MV.mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=MV.noise(nt, vec, 900.0, detail=10.0, rough=0.78).outputs["Fac"], b_sock=fib))
    MV.add_bump(nt, grain, bsdf, 0.78, 0.00085, normal_in=norm_s)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(MV.obj_vec(nt, None), sep.inputs["Vector"])
    dust_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.098, 0.140, 0.66, 0.0, "SMOOTHSTEP"), MV.map_range(nt, MV.noise(nt, vec, 18.0, detail=6.0).outputs["Fac"], 0.24, 0.78, 0.25, 1.0, "SMOOTHSTEP"), clamp=True)
    base_d = MV.mix_n(nt, "RGBA", dust_m, OD_DRAB, (0.062, 0.044, 0.025, 1.0), a_sock=base_m)
    _add_od_wear(nt, bsdf, base_d, vec, OD_DRAB, (0.088, 0.096, 0.064, 1.0), (0.015, 0.016, 0.011, 1.0))
    MV.set_bsdf(bsdf, ((("IOR",), 1.49),))
    return mat


def _build_claymore_cut() -> bpy.types.Material:
    """Machined OD-drab composite CNC cutaway wall matched 1:1 to matte stippled M18A1 fiberglass."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_CNC_Cut", principled=True)
    vec = MV.obj_vec(nt, None, (8.5, 8.5, 8.5))
    maps = _fetch_pbr("ambientcg", "Plastic017A", ("ambientcg", "Plastic018B"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.056, 0.070, 0.036, 1.0), fallback_rgba=OD_DRAB, rough_range=(0.60, 0.74), metallic_val=0.02, norm_str=0.50, desat_albedo=True)
    mill = MV.noise(nt, MV.obj_vec(nt, None, (22.0, 280.0, 280.0)), 4.2, detail=6.0, rough=0.58).outputs["Fac"]
    MV.add_bump(nt, mill, bsdf, 0.34, 0.00038, normal_in=norm_s)
    _add_od_wear(nt, bsdf, base_s, vec, OD_DRAB, (0.084, 0.092, 0.062, 1.0), (0.015, 0.016, 0.011, 1.0))
    MV.set_bsdf(bsdf, ((("IOR",), 1.49),))
    return mat


def _build_c4_putty() -> bpy.types.Material:
    """Authentic opaque waxy putty-grey 680g C-4 (`sRGB~(0.38,0.37,0.34)` = linear `0.10-0.155`, `SSS 0.12`, zero blowout)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_C4_Putty", principled=True)
    vec = MV.obj_vec(nt, None, (8.5, 8.5, 8.5))
    maps = _fetch_pbr("ambientcg", "Plastic013A")
    c4_lo: RGBA = (0.095, 0.092, 0.082, 1.0)
    c4_hi: RGBA = (0.155, 0.148, 0.132, 1.0)
    k_lo = MV.noise(nt, vec, 20.0, detail=7.0, rough=0.72, dist=0.58).outputs["Fac"]
    k_hi = MV.noise(nt, vec, 155.0, detail=7.0, rough=0.76).outputs["Fac"]
    c4_m = MV.mix_n(nt, "RGBA", MV.map_range(nt, k_lo, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), c4_lo, c4_hi)
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.86, 0.85, 0.82, 1.0), fallback_rgba=c4_hi, rough_range=(0.70, 0.84), metallic_val=0.0, norm_str=0.55, desat_albedo=True)
    c4_t = MV.mix_n(nt, "RGBA", 1.0, c4_lo, c4_hi, a_sock=c4_m, b_sock=base_s) if base_s is not None else c4_m
    if base_s is not None: c4_t.node.blend_type = "MULTIPLY"
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.028
    ao_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.042, 0.040, 0.036, 1.0), c4_hi, b_sock=c4_t)
    nt.links.new(ao_c, bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=k_lo, b_sock=k_hi), bsdf, 0.68, 0.0014, normal_in=norm_s)
    glow = nt.nodes.new("ShaderNodeValue"); glow.name, glow.outputs[0].default_value = "C4_Glow", 0.0
    nt.links.new(glow.outputs[0], bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Subsurface Weight",), 0.12), (("Subsurface Scale",), 0.0014), (("Subsurface Radius",), (0.72, 0.68, 0.60)), (("Specular IOR Level", "Specular"), 0.18), (("Specular Tint",), (0.20, 0.19, 0.17, 1.0)), (("Sheen Weight",), 0.01), (("Sheen Tint",), (0.05, 0.05, 0.04, 1.0)), (("Emission Color", "Emission"), (1.0, 0.36, 0.008, 1.0))))
    return mat


def _build_steel_ball() -> bpy.types.Material:
    """700x dark-chrome 3.2 mm hardened steel ball bearings (`Metal009`/`Metal032`, crisp specular gleam)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Steel_Ball", principled=True)
    maps = _fetch_pbr("ambientcg", "Metal009", ("ambientcg", "Metal032"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (9.0, 9.0, 9.0)), box=True, tint=(0.64, 0.68, 0.74, 1.0), fallback_rgba=(0.60, 0.64, 0.70, 1.0), rough_range=(0.06, 0.13), metallic_val=1.0, norm_str=0.22)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.34), (("Specular IOR Level", "Specular"), 0.78), (("Specular Tint",), (0.86, 0.90, 0.96, 1.0)), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness",), 0.04)))
    return mat


def _build_blasting_cap() -> bpy.types.Material:
    """Brushed-aluminum metallic M4 electric blasting cap cylinder (`Metal009`, crisp anisotropic sheen, zero wax look)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Blasting_Cap", principled=True)
    maps = _fetch_pbr("ambientcg", "Metal009", ("ambientcg", "Metal032"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (12.0, 12.0, 32.0)), box=True, tint=(0.74, 0.77, 0.81, 1.0), fallback_rgba=(0.72, 0.75, 0.79, 1.0), rough_range=(0.14, 0.24), metallic_val=0.98, norm_str=0.34, desat_albedo=True)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    heat = nt.nodes.new("ShaderNodeValue")
    heat.name, heat.outputs[0].default_value = "Cap_Heat_Glow", 0.0
    nt.links.new(heat.outputs[0], bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.58), (("Specular IOR Level", "Specular"), 0.68), (("Specular Tint",), (0.86, 0.88, 0.92, 1.0)), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Emission Color", "Emission"), MV.AMBER_GOLD)))
    return mat


def _build_clacker_olive() -> bpy.types.Material:
    """M57 handheld firing clacker gritty military OD-drab VDI-30 pebbled polymer + worn grip sheen & scuffs."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Clacker_Olive", principled=True)
    vec = MV.obj_vec(nt, None, (7.0, 7.0, 7.0))
    maps = _fetch_pbr("ambientcg", "Plastic017A", ("ambientcg", "Plastic018B"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.048, 0.060, 0.032, 1.0), fallback_rgba=OD_DRAB, rough_range=(0.46, 0.70), metallic_val=0.02, norm_str=0.52, desat_albedo=True)
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 620.0
    nt.links.new(vec, vn.inputs["Vector"])
    peb = MV.mix_n(nt, "FLOAT", 0.52, 0.5, 0.5, a_sock=MV.noise(nt, vec, 380.0, detail=7.0, rough=0.66).outputs["Fac"], b_sock=vn.outputs["Distance"])
    MV.add_bump(nt, peb, bsdf, 0.46, 0.00058, normal_in=norm_s)
    _add_od_wear(nt, bsdf, base_s, vec, OD_DRAB, (0.098, 0.108, 0.078, 1.0), (0.022, 0.020, 0.014, 1.0))
    MV.set_bsdf(bsdf, ((("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.28)))
    return mat


def _build_firing_wire() -> bpy.types.Material:
    """Twin-conductor charcoal-olive rubber-insulated firing wire with crisp specular sunlight catch (`0155`, `0210`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Firing_Wire", principled=True)
    maps = _fetch_pbr("ambientcg", "Rubber004", ("ambientcg", "Plastic012A"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (12.0, 12.0, 12.0)), box=True, tint=(0.075, 0.088, 0.068, 1.0), fallback_rgba=(0.048, 0.056, 0.042, 1.0), rough_range=(0.28, 0.44), metallic_val=0.0, norm_str=0.45, desat_albedo=True)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.54), (("Specular Tint",), (0.34, 0.38, 0.36, 1.0)), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness",), 0.18), (("Sheen Weight",), 0.04), (("Sheen Roughness",), 0.65), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_plywood_target() -> bpy.types.Material:
    """Warm sunlit 18 mm birch plywood silhouettes with per-object randomized grain offset & value variation."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Plywood_Target", principled=True)
    oi, comb = nt.nodes.new("ShaderNodeObjectInfo"), nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MV.math_n(nt, "MULTIPLY", oi.outputs["Random"], v1=7.3), comb.inputs["X"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", oi.outputs["Random"], v1=11.1), comb.inputs["Y"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", oi.outputs["Random"], v1=5.7), comb.inputs["Z"])
    vec = MV.vmath(nt, "ADD", MV.obj_vec(nt, None, (1.8, 1.8, 1.8)), s1=comb.outputs["Vector"])
    maps = _fetch_pbr("polyhaven", "plywood", ("ambientcg", "Wood089"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.94, 0.80, 0.58, 1.0), fallback_rgba=(0.66, 0.52, 0.34, 1.0), rough_range=(0.55, 0.74), metallic_val=0.0, norm_str=0.62)
    if base_s is not None:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        nt.links.new(MV.map_range(nt, oi.outputs["Random"], 0.0, 1.0, 0.86, 1.08), hsv.inputs["Value"])
        nt.links.new(base_s, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.28), (("Specular Tint",), (0.36, 0.30, 0.22, 1.0)), (("Sheen Weight",), 0.04), (("Sheen Roughness",), 0.80), (("Sheen Tint",), (0.18, 0.15, 0.10, 1.0))))
    return mat


def _build_forest_floor(env_root: Any) -> bpy.types.Material:
    """Sun-dappled pine proving ground + keyframed 1.25m radial 2K charred-earth blast zone killing ALL green clover at f=985+."""
    import claymore_contract as C, studio_animation as SA
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Forest_Floor", principled=True)
    tc, mp, e_vec = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), MV.obj_vec(nt, env_root)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    maps = _fetch_pbr("polyhaven", "brown_mud_leaves_01", ("polyhaven", "forest_floor"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, mp.outputs["Vector"], box=False, tint=(0.64, 0.52, 0.38, 1.0), fallback_rgba=(0.14, 0.10, 0.062, 1.0), rough_range=(0.78, 0.94), metallic_val=0.0, norm_str=0.92)
    # Time-keyframed 1.25m radial charred scorched earth mask around crater center (0.12, 0, 0) killing green clover in 1460!
    sv = nt.nodes.new("ShaderNodeValue"); sv.name, sv.outputs[0].default_value = "Floor_Scorch_On", 0.0
    for f, v in ((1, 0.0), (984, 0.0), (985, 1.0), (C.TOTAL_FRAMES, 1.0)):
        sv.outputs[0].default_value = v; sv.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt, interp="CONSTANT", frames=(984,))
    dr = MV.vmath(nt, "LENGTH", MV.vmath(nt, "SUBTRACT", e_vec, vec1=(0.12, 0.0, 0.0)))
    sn = MV.domain_warped_noise(nt, e_vec, 2.8, 0.16, 7.5, detail=6.0, rough=0.72, dist=0.70)
    rj = MV.math_n(nt, "ADD", dr, MV.map_range(nt, sn, 0.0, 1.0, -0.22, 0.22))
    scorch_m = MV.math_n(nt, "MULTIPLY", sv.outputs[0], MV.map_range(nt, rj, 0.72, 1.38, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    char_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, rj, 0.18, 1.15, 0.0, 1.0, "SMOOTHSTEP"), (0.009, 0.008, 0.007, 1.0), (0.044, 0.029, 0.017, 1.0))
    if base_s is not None:
        macro = MV.map_range(nt, MV.noise(nt, e_vec, 0.22, detail=5.0, rough=0.62).outputs["Fac"], 0.24, 0.78, 0.68, 1.18, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, (0.14, 0.10, 0.062, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro)
        col_s.node.blend_type = "MULTIPLY"
        nt.links.new(MV.mix_n(nt, "RGBA", scorch_m, (0.14, 0.10, 0.062, 1.0), (0.02, 0.015, 0.01, 1.0), a_sock=col_s, b_sock=char_c), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), (0.18, 0.15, 0.11, 1.0)), (("Sheen Weight",), 0.03), (("Sheen Roughness",), 0.86), (("Sheen Tint",), (0.08, 0.06, 0.04, 1.0))))
    return mat


def _build_burlap(env_root: Any) -> bpy.types.Material:
    """Weathered coarse burlap sandbags (`hessian_230`) with darker grime, deep crease AO & blast-soot staining (`1460`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Burlap", principled=True)
    e_vec = MV.obj_vec(nt, env_root)
    maps = _fetch_pbr("polyhaven", "hessian_230", ("polyhaven", "fabric_pattern_07"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, env_root, (4.2, 4.2, 4.2)), box=True, tint=(0.42, 0.34, 0.21, 1.0), fallback_rgba=(0.20, 0.16, 0.10, 1.0), rough_range=(0.84, 0.96), metallic_val=0.0, norm_str=0.96)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.18
    col_ao = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.042, 0.032, 0.019, 1.0), (0.20, 0.16, 0.10, 1.0), b_sock=base_s)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(e_vec, sep.inputs["Vector"])
    dirt_n = MV.noise(nt, e_vec, 2.6, detail=6.0, rough=0.70).outputs["Fac"]
    soot_n = MV.noise(nt, e_vec, 1.8, detail=6.0, rough=0.70).outputs["Fac"]
    mud_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.08, 0.86, 0.88, 0.12, "SMOOTHSTEP"), MV.map_range(nt, dirt_n, 0.16, 0.78, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    x_face = MV.map_range(nt, sep.outputs["X"], -3.32, -3.00, 0.0, 1.0, "SMOOTHSTEP")
    z_low = MV.map_range(nt, sep.outputs["Z"], 0.16, 0.96, 0.94, 0.26, "SMOOTHSTEP")
    soot_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", x_face, z_low, clamp=True), MV.map_range(nt, soot_n, 0.18, 0.78, 0.38, 0.90, "SMOOTHSTEP"), clamp=True)
    col_v = MV.mix_n(nt, "RGBA", MV.map_range(nt, dirt_n, 0.18, 0.80, 0.0, 0.48, "SMOOTHSTEP"), (0.20, 0.16, 0.10, 1.0), (0.085, 0.066, 0.040, 1.0), a_sock=col_ao)
    col_m = MV.mix_n(nt, "RGBA", mud_m, (0.16, 0.12, 0.07, 1.0), (0.036, 0.025, 0.015, 1.0), a_sock=col_v)
    nt.links.new(MV.mix_n(nt, "RGBA", soot_m, (0.12, 0.09, 0.06, 1.0), (0.012, 0.010, 0.008, 1.0), a_sock=col_m), bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, env_root, (18.0, 18.0, 18.0)), 6.5, detail=6.0, rough=0.68).outputs["Fac"], bsdf, 0.36, 0.0032, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.12), (("Specular Tint",), (0.15, 0.12, 0.08, 1.0)), (("Sheen Weight",), 0.32), (("Sheen Roughness",), 0.86), (("Sheen Tint",), (0.16, 0.13, 0.09, 1.0))))
    return mat


def _build_pine_bark() -> bpy.types.Material:
    """Warm furrowed Scots pine trunk bark (`bark_brown_02` 2K PBR + cinnamon-brown furrow relief)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Pine_Bark", principled=True)
    vec = MV.obj_vec(nt, None, (2.2, 2.2, 0.75))
    maps = _fetch_pbr("polyhaven", "bark_brown_02", ("ambientcg", "Bark012"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.78, 0.54, 0.36, 1.0), fallback_rgba=(0.20, 0.12, 0.072, 1.0), rough_range=(0.82, 0.96), metallic_val=0.0, norm_str=1.10)
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, None, (9.0, 9.0, 1.8)), 4.5, detail=8.0, rough=0.72).outputs["Fac"], bsdf, 0.55, 0.011, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), (0.16, 0.12, 0.08, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN))); return mat

def _build_pine_needles() -> bpy.types.Material:
    """Deep woodland conifer needle fallback material."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Pine_Needles", principled=True)
    vec = MV.obj_vec(nt, None, (4.5, 4.5, 4.5))
    n1, n2 = MV.noise(nt, vec, 4.8, detail=7.0, rough=0.68).outputs["Fac"], MV.noise(nt, vec, 36.0, detail=8.0, rough=0.72).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n1, (0.016, 0.038, 0.014, 1.0), (0.048, 0.082, 0.024, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n2, 0.2, 0.8, 0.62, 0.84), bsdf.inputs["Roughness"]); MV.add_bump(nt, n2, bsdf, 0.62, 0.010)
    MV.set_bsdf(bsdf, ((("Subsurface Weight",), 0.10), (("Subsurface Scale",), 0.012), (("Subsurface Radius",), (0.30, 0.68, 0.16)), (("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), (0.12, 0.16, 0.08, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN))); return mat

def _build_stencil_brand() -> bpy.types.Material:
    """Crisp neutral matte-stenciled military paint (ZERO bloom/glow)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Stencil_Brand", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None), 480.0, detail=6.0, rough=0.64).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n, (0.48, 0.46, 0.40, 1.0), (0.60, 0.58, 0.51, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.78), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Specular Tint",), (0.20, 0.18, 0.15, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    MV.add_bump(nt, n, bsdf, 0.12, 0.00014); return mat

def _build_charred_wood() -> bpy.types.Material:
    """Procedural object-space charred & torn plywood perforation rim."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Charred_Wood", principled=True)
    vec = MV.obj_vec(nt, None, (6.0, 22.0, 6.0))
    n1, n2 = MV.noise(nt, vec, 18.0, detail=7.0, rough=0.68).outputs["Fac"], MV.noise(nt, vec, 95.0, detail=5.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n1, (0.012, 0.009, 0.006, 1.0), (0.058, 0.038, 0.022, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n2, 0.2, 0.8, 0.80, 0.96), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n1, b_sock=n2), bsdf, 0.46, 0.0016)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Specular Tint",), (0.10, 0.08, 0.06, 1.0)), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN))); return mat

def _build_target_ink() -> bpy.types.Material:
    """Matte dark charcoal-ink tactical scoring rings printed onto birch plywood silhouettes."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Target_Ink", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (4.0, 18.0, 4.0)), 32.0, detail=5.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n, (0.016, 0.015, 0.014, 1.0), (0.044, 0.040, 0.034, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, n, bsdf, 0.16, 0.0004)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.84), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Sheen Weight",), 0.0))); return mat


def _build_scorch_crater() -> bpy.types.Material:
    """Opaque 2K charred black-brown blast crater (`brown_mud_03`, solid `r<0.94m`, feathered dirt rim `0.94..1.30m`)."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Scorch_Crater")
    o_vec, p_vec = MV.obj_vec(nt, None), MV.obj_vec(nt, None, (1.8, 1.8, 1.8))
    r = MV.vmath(nt, "LENGTH", o_vec)
    n1 = MV.domain_warped_noise(nt, o_vec, 3.8, 0.14, 9.5, detail=7.0, rough=0.76, dist=0.75)
    rj = MV.math_n(nt, "ADD", r, MV.map_range(nt, n1, 0.0, 1.0, -0.18, 0.18))
    alpha = MV.map_range(nt, rj, 0.92, 1.28, 1.0, 0.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    maps = _fetch_pbr("polyhaven", "brown_mud_03", ("polyhaven", "brown_mud_leaves_01"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, p_vec, box=True, tint=(0.38, 0.26, 0.16, 1.0), fallback_rgba=(0.058, 0.036, 0.020, 1.0), rough_range=(0.86, 0.98), metallic_val=0.0, norm_str=1.15)
    char_fac = MV.map_range(nt, rj, 0.24, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    col_c = MV.mix_n(nt, "RGBA", char_fac, (0.008, 0.007, 0.006, 1.0), (0.068, 0.042, 0.024, 1.0), b_sock=base_s)
    nt.links.new(col_c, bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.noise(nt, o_vec, 32.0, detail=9.0, rough=0.82).outputs["Fac"], bsdf, 0.92, 0.022, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.08), (("Sheen Weight",), 0.0)))
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out); return mat

def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 16 core 2K PBR & woodland materials and merge AgX shadow-bypassed VFX & cutaway shaders."""
    roots = local_roots or {}; env = MV.pick_root(roots, "env", "stage1", "hero")
    return {
        "claymore_olive": _build_claymore_olive(), "claymore_cut": _build_claymore_cut(), "c4_putty": _build_c4_putty(),
        "steel_ball": _build_steel_ball(), "blasting_cap": _build_blasting_cap(), "clacker_olive": _build_clacker_olive(),
        "firing_wire": _build_firing_wire(), "plywood_target": _build_plywood_target(), "charred_wood": _build_charred_wood(),
        "target_ink": _build_target_ink(), "forest_floor": _build_forest_floor(env), "burlap": _build_burlap(env),
        "pine_bark": _build_pine_bark(), "pine_needles": _build_pine_needles(), "stencil_brand": _build_stencil_brand(),
        "scorch_crater": _build_scorch_crater(), **MV.build_vfx_materials(roots),
    }
