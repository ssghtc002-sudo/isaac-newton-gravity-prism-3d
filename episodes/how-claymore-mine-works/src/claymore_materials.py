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
OD_DRAB: RGBA = (0.026, 0.034, 0.018, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Fetch real 2K PBR maps with canonical keys (`albedo`, `normal`, `roughness`, `metallic`, `ao`)."""
    candidates = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in candidates:
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tex.image = img
    if box:
        tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex


def _wire_pbr_core(
    nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *,
    box: bool, tint: RGBA, fallback_rgba: RGBA, rough_range: tuple[float, float],
    metallic_val: float, norm_str: float, ao_mix: float = 0.55, desat_albedo: bool = False,
) -> tuple[Any, Any]:
    """Wire canonical 2K PBR channels (`albedo`, `ao`, `roughness`, `metallic`, `normal`) without OBJECT NormalMap."""
    base_sock = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        alb_out = t_alb.outputs["Color"]
        if desat_albedo:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.08, 1.05
            nt.links.new(alb_out, hsv.inputs["Color"])
            alb_out = hsv.outputs["Color"]
        base_sock = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=alb_out)
        base_sock.node.blend_type = "MULTIPLY"
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba

    if "ao" in maps and base_sock is not None:
        t_ao = _img_tex(nt, maps["ao"], vec_sock, non_color=True, box=box)
        base_sock = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_sock, b_sock=t_ao.outputs["Color"])
        base_sock.node.blend_type = "MULTIPLY"

    if "roughness" in maps:
        t_r = _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box)
        rough_sock = MV.map_range(nt, t_r.outputs["Color"], 0.12, 0.88, rough_range[0], rough_range[1])
    else:
        rough_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 120.0, detail=7.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])

    if "metallic" in maps and metallic_val > 0.05:
        t_m = _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box)
        nt.links.new(MV.map_range(nt, t_m.outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val

    norm_out = None
    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, non_color=True, box=box)
        if not box:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.space, nm.inputs["Strength"].default_value = "TANGENT", norm_str
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
            norm_out = nm.outputs["Normal"]
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
            h_sock = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"])
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = norm_str * 0.42, 0.0009
            nt.links.new(h_sock, bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
            norm_out = bp.outputs["Normal"]
    return base_sock, norm_out


def _add_od_wear(nt: Any, bsdf: Any, base_sock: Any, vec: Any, base_rgba: RGBA, edge_rgba: RGBA, dust_rgba: RGBA) -> None:
    """Layer dusty military crevice wear + subtle muted edge scuffing (zero bright neon saturation)."""
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    crevice_col = MV.mix_n(nt, "RGBA", ao_fac, dust_rgba, base_rgba, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 180.0, detail=6.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.555, 0.620, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.28, 0.82, 0.05, 0.22), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, base_rgba, edge_rgba, a_sock=crevice_col), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.10), (("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.03), (("Sheen Roughness",), 0.80), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0)))


def _build_claymore_olive() -> bpy.types.Material:
    """Dark desaturated OD-drab matte fiberglass-reinforced polymer (`Plastic017A` + micro-fiber weave)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Olive_Fiberglass", principled=True)
    vec = MV.obj_vec(nt, None, (6.5, 6.5, 6.5))
    maps = _fetch_pbr("ambientcg", "Plastic017A", ("ambientcg", "Plastic018B"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.042, 0.052, 0.028, 1.0), fallback_rgba=OD_DRAB, rough_range=(0.56, 0.74), metallic_val=0.02, norm_str=0.38, desat_albedo=True)
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 260.0
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 260.0
    nt.links.new(vec, wx.inputs["Vector"]); nt.links.new(vec, wy.inputs["Vector"])
    weave = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wx.outputs["Fac"], b_sock=wy.outputs["Fac"])
    grain = MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=weave, b_sock=MV.noise(nt, vec, 420.0, detail=6.0, rough=0.66).outputs["Fac"])
    MV.add_bump(nt, grain, bsdf, 0.14, 0.00022, normal_in=norm_s)
    _add_od_wear(nt, bsdf, base_s, vec, OD_DRAB, (0.072, 0.080, 0.056, 1.0), (0.034, 0.030, 0.021, 1.0))
    MV.set_bsdf(bsdf, ((("IOR",), 1.49),))
    return mat


def _build_claymore_cut() -> bpy.types.Material:
    """Dark machined OD-drab composite CNC cutaway wall matched 1:1 to intact M18A1 fiberglass (no pale sage jump)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_CNC_Cut", principled=True)
    vec = MV.obj_vec(nt, None, (8.0, 8.0, 8.0))
    maps = _fetch_pbr("ambientcg", "Plastic017A", ("ambientcg", "Plastic018B"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.038, 0.048, 0.026, 1.0), fallback_rgba=(0.030, 0.038, 0.021, 1.0), rough_range=(0.50, 0.66), metallic_val=0.03, norm_str=0.34, desat_albedo=True)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    mill = MV.noise(nt, MV.obj_vec(nt, None, (22.0, 260.0, 260.0)), 3.6, detail=6.0, rough=0.52).outputs["Fac"]
    MV.add_bump(nt, mill, bsdf, 0.12, 0.00018, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.14), (("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), (0.10, 0.12, 0.08, 1.0)), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def _build_c4_putty() -> bpy.types.Material:
    """Dark matte olive-khaki 680 g Composition C-4 putty (`linear (0.13,0.12,0.085)`, kneaded bump + crevice AO)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_C4_Putty", principled=True)
    vec = MV.obj_vec(nt, None, (7.0, 7.0, 7.0))
    maps = _fetch_pbr("ambientcg", "Plastic013A")
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.13, 0.12, 0.085, 1.0), fallback_rgba=(0.13, 0.12, 0.085, 1.0), rough_range=(0.80, 0.94), metallic_val=0.0, norm_str=0.56)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.026
    ao_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.042, 0.038, 0.026, 1.0), (0.13, 0.12, 0.085, 1.0), b_sock=base_s)
    nt.links.new(ao_c, bsdf.inputs["Base Color"])
    k_lo = MV.noise(nt, vec, 16.0, detail=6.0, rough=0.66, dist=0.45).outputs["Fac"]
    k_hi = MV.noise(nt, vec, 145.0, detail=6.0, rough=0.68).outputs["Fac"]
    knead = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=k_lo, b_sock=k_hi)
    MV.add_bump(nt, knead, bsdf, 0.62, 0.0016, normal_in=norm_s)
    glow = nt.nodes.new("ShaderNodeValue")
    glow.name, glow.outputs[0].default_value = "C4_Glow", 0.0
    nt.links.new(glow.outputs[0], bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Subsurface Weight",), 0.03), (("Subsurface Scale",), 0.0020), (("Subsurface Radius",), (0.70, 0.56, 0.36)), (("Specular IOR Level", "Specular"), 0.08), (("Specular Tint",), (0.16, 0.15, 0.12, 1.0)), (("Sheen Weight",), 0.01), (("Sheen Tint",), (0.09, 0.08, 0.06, 1.0)), (("Emission Color", "Emission"), (1.0, 0.52, 0.02, 1.0))))
    return mat


def _build_steel_ball() -> bpy.types.Material:
    """700x dark-chrome 3.2 mm hardened steel ball bearings (`Metal009`/`Metal032`, crisp specular gleam)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Steel_Ball", principled=True)
    maps = _fetch_pbr("ambientcg", "Metal009", ("ambientcg", "Metal032"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (9.0, 9.0, 9.0)), box=True, tint=(0.58, 0.62, 0.68, 1.0), fallback_rgba=(0.54, 0.58, 0.64, 1.0), rough_range=(0.06, 0.13), metallic_val=1.0, norm_str=0.22)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.34), (("Specular IOR Level", "Specular"), 0.78), (("Specular Tint",), (0.86, 0.90, 0.96, 1.0)), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness",), 0.04)))
    return mat


def _build_blasting_cap() -> bpy.types.Material:
    """Canted M4 copper/bronze electric blasting cap & crimp collar (`Metal058A`/`Metal008`, own space)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Blasting_Cap", principled=True)
    maps = _fetch_pbr("ambientcg", "Metal058A", ("ambientcg", "Metal008"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (10.0, 10.0, 10.0)), box=True, tint=(0.90, 0.48, 0.22, 1.0), fallback_rgba=(0.82, 0.42, 0.19, 1.0), rough_range=(0.18, 0.30), metallic_val=0.97, norm_str=0.38)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    heat = nt.nodes.new("ShaderNodeValue")
    heat.name, heat.outputs[0].default_value = "Cap_Heat_Glow", 0.0
    nt.links.new(heat.outputs[0], bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.44), (("Specular IOR Level", "Specular"), 0.54), (("Specular Tint",), (0.88, 0.54, 0.28, 1.0)), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Emission Color", "Emission"), MV.AMBER_GOLD)))
    return mat


def _build_clacker_olive() -> bpy.types.Material:
    """M57 handheld firing clacker dark desaturated OD-drab VDI-30 pebbled polymer (`Plastic017A`, own space)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Clacker_Olive", principled=True)
    vec = MV.obj_vec(nt, None, (7.0, 7.0, 7.0))
    maps = _fetch_pbr("ambientcg", "Plastic017A", ("ambientcg", "Plastic018B"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.068, 0.082, 0.045, 1.0), fallback_rgba=OD_DRAB, rough_range=(0.52, 0.68), metallic_val=0.02, norm_str=0.44, desat_albedo=True)
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 920.0
    nt.links.new(vec, vn.inputs["Vector"])
    peb = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=MV.noise(nt, vec, 480.0, detail=6.0, rough=0.62).outputs["Fac"], b_sock=vn.outputs["Distance"])
    MV.add_bump(nt, peb, bsdf, 0.18, 0.00032, normal_in=norm_s)
    _add_od_wear(nt, bsdf, base_s, vec, OD_DRAB, (0.11, 0.12, 0.09, 1.0), (0.044, 0.040, 0.028, 1.0))
    MV.set_bsdf(bsdf, ((("IOR",), 1.49),))
    return mat


def _build_firing_wire() -> bpy.types.Material:
    """Twin-conductor matte olive-drab rubber-insulated firing wire (`Rubber004`/`Plastic012A`, own space)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Firing_Wire", principled=True)
    maps = _fetch_pbr("ambientcg", "Rubber004", ("ambientcg", "Plastic012A"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (12.0, 12.0, 12.0)), box=True, tint=(0.11, 0.14, 0.08, 1.0), fallback_rgba=(0.052, 0.064, 0.038, 1.0), rough_range=(0.56, 0.74), metallic_val=0.0, norm_str=0.45, desat_albedo=True)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.24), (("Specular Tint",), (0.14, 0.16, 0.12, 1.0)), (("Sheen Weight",), 0.04), (("Sheen Roughness",), 0.80), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_plywood_target() -> bpy.types.Material:
    """Warm sunlit 18 mm birch plywood silhouettes (`plywood`/`Wood089` 2K PBR, own space)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Plywood_Target", principled=True)
    maps = _fetch_pbr("polyhaven", "plywood", ("ambientcg", "Wood089"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (1.8, 1.8, 1.8)), box=True, tint=(0.94, 0.80, 0.58, 1.0), fallback_rgba=(0.66, 0.52, 0.34, 1.0), rough_range=(0.55, 0.74), metallic_val=0.0, norm_str=0.62)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.28), (("Specular Tint",), (0.36, 0.30, 0.22, 1.0)), (("Sheen Weight",), 0.04), (("Sheen Roughness",), 0.80), (("Sheen Tint",), (0.18, 0.15, 0.10, 1.0))))
    return mat


def _build_forest_floor(env_root: Any) -> bpy.types.Material:
    """Sun-dappled pine-needle & soil proving ground (`brown_mud_leaves_01`/`forest_floor` 2K PBR + anti-tile)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Forest_Floor", principled=True)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    maps = _fetch_pbr("polyhaven", "brown_mud_leaves_01", ("polyhaven", "forest_floor"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, mp.outputs["Vector"], box=False, tint=(0.64, 0.52, 0.38, 1.0), fallback_rgba=(0.14, 0.10, 0.062, 1.0), rough_range=(0.76, 0.94), metallic_val=0.0, norm_str=0.92)
    if base_s is not None:
        macro = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root), 0.22, detail=5.0, rough=0.62).outputs["Fac"], 0.24, 0.78, 0.68, 1.18, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, (0.14, 0.10, 0.062, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro)
        col_s.node.blend_type = "MULTIPLY"
        nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), (0.18, 0.15, 0.11, 1.0)), (("Sheen Weight",), 0.04), (("Sheen Roughness",), 0.86), (("Sheen Tint",), (0.08, 0.06, 0.04, 1.0))))
    return mat


def _build_burlap(env_root: Any) -> bpy.types.Material:
    """Coarse woven burlap sandbags (`hessian_230`) with per-bag dirt mottling & damp lower-course mud stains."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Burlap", principled=True)
    e_vec = MV.obj_vec(nt, env_root)
    maps = _fetch_pbr("polyhaven", "hessian_230", ("polyhaven", "fabric_pattern_07"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, env_root, (3.8, 3.8, 3.8)), box=True, tint=(0.62, 0.51, 0.34, 1.0), fallback_rgba=(0.28, 0.22, 0.14, 1.0), rough_range=(0.82, 0.95), metallic_val=0.0, norm_str=0.88)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.10
    col_ao = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.095, 0.074, 0.046, 1.0), (0.28, 0.22, 0.14, 1.0), b_sock=base_s)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(e_vec, sep.inputs["Vector"])
    dirt_n = MV.noise(nt, e_vec, 2.2, detail=5.0, rough=0.66).outputs["Fac"]
    mud_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.05, 0.52, 0.65, 0.0, "SMOOTHSTEP"), MV.map_range(nt, dirt_n, 0.25, 0.78, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    col_v = MV.mix_n(nt, "RGBA", MV.map_range(nt, dirt_n, 0.22, 0.80, 0.0, 0.36, "SMOOTHSTEP"), (0.28, 0.22, 0.14, 1.0), (0.14, 0.11, 0.068, 1.0), a_sock=col_ao)
    nt.links.new(MV.mix_n(nt, "RGBA", mud_m, (0.22, 0.17, 0.10, 1.0), (0.075, 0.056, 0.034, 1.0), a_sock=col_v), bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, env_root, (18.0, 18.0, 18.0)), 6.0, detail=6.0, rough=0.64).outputs["Fac"], bsdf, 0.22, 0.0024, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.14), (("Specular Tint",), (0.18, 0.15, 0.10, 1.0)), (("Sheen Weight",), 0.36), (("Sheen Roughness",), 0.84), (("Sheen Tint",), (0.22, 0.18, 0.12, 1.0))))
    return mat


def _build_pine_bark() -> bpy.types.Material:
    """Warm furrowed Scots pine trunk bark (`bark_brown_02` 2K PBR + cinnamon-brown furrow relief)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Pine_Bark", principled=True)
    vec = MV.obj_vec(nt, None, (2.2, 2.2, 0.75))
    maps = _fetch_pbr("polyhaven", "bark_brown_02", ("ambientcg", "Bark012"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.78, 0.54, 0.36, 1.0), fallback_rgba=(0.20, 0.12, 0.072, 1.0), rough_range=(0.82, 0.96), metallic_val=0.0, norm_str=1.10)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    furrow = MV.noise(nt, MV.obj_vec(nt, None, (9.0, 9.0, 1.8)), 4.5, detail=8.0, rough=0.72).outputs["Fac"]
    MV.add_bump(nt, furrow, bsdf, 0.55, 0.011, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), (0.16, 0.12, 0.08, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_pine_needles() -> bpy.types.Material:
    """Deep woodland conifer needle fallback material (primary pines use staged `pine_tree_range.glb` alpha maps)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Pine_Needles", principled=True)
    vec = MV.obj_vec(nt, None, (4.5, 4.5, 4.5))
    n1, n2 = MV.noise(nt, vec, 4.8, detail=7.0, rough=0.68).outputs["Fac"], MV.noise(nt, vec, 36.0, detail=8.0, rough=0.72).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n1, (0.016, 0.038, 0.014, 1.0), (0.048, 0.082, 0.024, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n2, 0.2, 0.8, 0.62, 0.84), bsdf.inputs["Roughness"])
    MV.add_bump(nt, n2, bsdf, 0.62, 0.010)
    MV.set_bsdf(bsdf, ((("Subsurface Weight",), 0.10), (("Subsurface Scale",), 0.012), (("Subsurface Radius",), (0.30, 0.68, 0.16)), (("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), (0.12, 0.16, 0.08, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    """Weathered matte military stencil khaki (`(0.24,0.22,0.16)->(0.34,0.31,0.22)`, `Rough=0.68`, zero glow)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Stencil_Brand", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None), 420.0, detail=5.0, rough=0.60).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n, (0.24, 0.22, 0.16, 1.0), (0.34, 0.31, 0.22, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.68), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), (0.20, 0.18, 0.14, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    MV.add_bump(nt, n, bsdf, 0.08, 0.00012)
    return mat


def _build_charred_wood() -> bpy.types.Material:
    """Procedural object-space charred & torn plywood perforation rim (ZERO UV dependency)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Charred_Wood", principled=True)
    vec = MV.obj_vec(nt, None, (6.0, 22.0, 6.0))
    n1, n2 = MV.noise(nt, vec, 18.0, detail=7.0, rough=0.68).outputs["Fac"], MV.noise(nt, vec, 95.0, detail=5.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n1, (0.012, 0.009, 0.006, 1.0), (0.058, 0.038, 0.022, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n2, 0.2, 0.8, 0.80, 0.96), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n1, b_sock=n2), bsdf, 0.46, 0.0016)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Specular Tint",), (0.10, 0.08, 0.06, 1.0)), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_target_ink() -> bpy.types.Material:
    """Matte dark charcoal-ink tactical scoring rings printed onto birch plywood silhouettes."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Claymore_Target_Ink", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (4.0, 18.0, 4.0)), 32.0, detail=5.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n, (0.016, 0.015, 0.014, 1.0), (0.044, 0.040, 0.034, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, n, bsdf, 0.16, 0.0004)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.84), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Sheen Weight",), 0.0)))
    return mat


def _build_scorch_crater() -> bpy.types.Material:
    """Matte charred-black blast pit `(0.004, 0.003, 0.003)` blending seamlessly into pine forest floor."""
    mat, nt, out = MV.new_mat("Mat_Claymore_Scorch_Crater")
    o_vec = MV.obj_vec(nt, None)
    r, n1 = MV.vmath(nt, "LENGTH", o_vec), MV.noise(nt, o_vec, 7.5, detail=7.0, rough=0.74).outputs["Fac"]
    rj = MV.math_n(nt, "ADD", r, MV.map_range(nt, n1, 0.0, 1.0, -0.24, 0.24))
    alpha = MV.map_range(nt, rj, 0.18, 0.86, 0.98, 0.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, rj, 0.08, 0.58, 0.0, 1.0, "SMOOTHSTEP"), (0.004, 0.003, 0.003, 1.0), (0.048, 0.032, 0.019, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04), (("Sheen Weight",), 0.0)))
    MV.add_bump(nt, MV.noise(nt, o_vec, 26.0, detail=8.0, rough=0.78).outputs["Fac"], bsdf, 0.85, 0.016)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 16 core 2K PBR & woodland materials and merge 11 AgX shadow-bypassed VFX shaders."""
    roots = local_roots or {}
    env = MV.pick_root(roots, "env", "stage1", "hero")
    return {
        "claymore_olive": _build_claymore_olive(), "claymore_cut": _build_claymore_cut(), "c4_putty": _build_c4_putty(),
        "steel_ball": _build_steel_ball(), "blasting_cap": _build_blasting_cap(), "clacker_olive": _build_clacker_olive(),
        "firing_wire": _build_firing_wire(), "plywood_target": _build_plywood_target(), "charred_wood": _build_charred_wood(),
        "target_ink": _build_target_ink(), "forest_floor": _build_forest_floor(env), "burlap": _build_burlap(env),
        "pine_bark": _build_pine_bark(), "pine_needles": _build_pine_needles(), "stencil_brand": _build_stencil_brand(),
        "scorch_crater": _build_scorch_crater(), **MV.build_vfx_materials(roots),
    }
