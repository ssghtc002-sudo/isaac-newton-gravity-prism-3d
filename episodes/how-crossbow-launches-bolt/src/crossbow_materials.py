"""crossbow_materials.py — Smooth 2K PBR & Diegetic Materials for Ep #20 (Blender 5.3, <= 350 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import crossbow_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.04, 0.04, 0.04, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Fetch warm-cached 2K CC0 PBR map dict (`albedo`, `roughness`, `metallic`, `normal`, `ao`)."""
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _bsdf_of(mat: Any) -> tuple[Any, Any]:
    nt = mat.node_tree
    return nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")


def _pbr_mat(
    name: str, source: str, asset_id: str, *,
    scale: float = 4.0, tint: RGBA | None = None, rough_mult: float = 1.0,
    norm_str: float = 0.45, box: bool = True, coord_obj: Any = None,
    fallback: tuple[str, str] | None = None, fallback_rgba: RGBA = (0.24, 0.24, 0.25, 1.0),
) -> Any:
    """Create a real smooth 2K PBR material via `cc0_assets.build_pbr_material`."""
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    maps = _fetch_pbr(source, asset_id, fallback=fallback)
    if maps:
        return cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=box, box_blend=0.25,
            normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
    mat, _, bsdf, _ = MV.new_mat(name, principled=True)
    bsdf.inputs["Base Color"].default_value = tint or fallback_rgba
    return mat


def _clamp_roughness(nt: Any, bsdf: Any, lo: float, hi: float) -> None:
    """Remap linked Roughness texture into physically calibrated [lo..hi] range."""
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.08, 0.92, lo, hi), inp)
    else:
        inp.default_value = 0.5 * (lo + hi)


def _add_edge_wear(nt: Any, bsdf: Any, edge_rgba: RGBA, ao_rgba: RGBA, wear_max: float = 0.26, ao_dist: float = 0.020, noise_scale: float = 8.0) -> None:
    """Layer local-space AO crevices + subtle Pointiness metallic edge scuffing onto Base Color."""
    col_inp = bsdf.inputs["Base Color"]
    base_sock = col_inp.links[0].from_socket if col_inp.is_linked else None
    base_val = tuple(col_inp.default_value) if hasattr(col_inp, "default_value") else (0.2, 0.2, 0.2, 1.0)
    if col_inp.is_linked:
        nt.links.remove(col_inp.links[0])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    crev = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), ao_rgba, base_val, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, MV.obj_vec(nt, None, (3.0, 3.0, 3.0)), noise_scale, detail=4.0, rough=0.55).outputs["Fac"]
    wear = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, geom.outputs["Pointiness"], 0.545, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, chip, 0.25, 0.80, 0.05, wear_max), clamp=True,
    )
    nt.links.new(MV.mix_n(nt, "RGBA", wear, base_val, edge_rgba, a_sock=crev), col_inp)


def _grade_basecolor(mat: Any, sat: float, val: float) -> Any:
    """Insert Hue/Sat/Value between albedo and Principled Base Color (kills over-saturated red PBR woods)."""
    nt, bsdf = _bsdf_of(mat)
    ci = bsdf.inputs["Base Color"]
    if not ci.is_linked:
        return mat
    src = ci.links[0].from_socket
    nt.links.remove(ci.links[0])
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = sat, val
    nt.links.new(src, hs.inputs["Color"])
    nt.links.new(hs.outputs["Color"], ci)
    return mat


def _wire_pulse_emit(nt: Any, bsdf: Any, val_name: str, emit_rgba: RGBA, default_val: float = 0.0) -> None:
    """Attach an animatable diegetic `ShaderNodeValue` emission pulse to Principled BSDF."""
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = val_name, float(default_val)
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), emit_rgba),))
    nt.links.new(MV.math_n(nt, "MULTIPLY", v.outputs[0], v1=1.0), bsdf.inputs["Emission Strength"])


def _build_carbon_fiber_limb(hero_root: Any) -> Any:
    """Laminated carbon-fiberglass limbs (`Fabric004` + glowing amber-gold flexural strain veins along bend)."""
    mat = _pbr_mat("Mat_Crossbow_Carbon_Limb", "ambientcg", "Fabric004", scale=14.0, tint=(0.055, 0.058, 0.064, 1.0), norm_str=0.42, coord_obj=hero_root)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.24, 0.38)
    _add_edge_wear(nt, bsdf, (0.18, 0.19, 0.21, 1.0), (0.018, 0.020, 0.022, 1.0), wear_max=0.14)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.14), (("Coat Weight",), 0.44), (("Coat Roughness",), 0.15), (("Specular IOR Level", "Specular"), 0.48), (("Anisotropic",), 0.34)))
    o_vec = MV.obj_vec(nt, hero_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    abs_y = MV.math_n(nt, "ABSOLUTE", sep.outputs["Y"])
    grad = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, abs_y, 0.045, 0.125, 0.22, 1.0, "SMOOTHSTEP"),
                     MV.map_range(nt, abs_y, 0.25, 0.42, 1.0, 0.28, "SMOOTHSTEP"), clamp=True)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "Z", 34.0
    wv.inputs["Distortion"].default_value = 1.6
    nt.links.new(o_vec, wv.inputs["Vector"])
    vein = MV.math_n(nt, "MULTIPLY", grad, MV.map_range(nt, wv.outputs["Fac"], 0.15, 0.85, 0.52, 1.15, "SMOOTHSTEP"))
    v_str = nt.nodes.new("ShaderNodeValue")
    v_str.name, v_str.outputs[0].default_value = "Limb_Stress_Emit", 0.0
    nt.links.new(MV.mix_n(nt, "RGBA", grad, MV.AMBER_DEEP, MV.WHITE_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", vein, v_str.outputs[0]), bsdf.inputs["Emission Strength"])
    return mat


def _build_metal_chassis_and_sear() -> dict[str, Any]:
    """Dark CNC anodized gunmetal, brushed aluminum, bright steel nut, TiN brass-gold sear & crisp cutaway bevel."""
    gunmetal = _pbr_mat("Mat_Crossbow_Anodized_Gunmetal", "ambientcg", "Metal038", scale=6.5, tint=(0.036, 0.040, 0.046, 1.0), norm_str=0.14, fallback=("ambientcg", "Metal009"))
    nt_g, bsdf_g = _bsdf_of(gunmetal)
    _clamp_roughness(nt_g, bsdf_g, 0.30, 0.42)
    _add_edge_wear(nt_g, bsdf_g, (0.14, 0.16, 0.19, 1.0), (0.012, 0.014, 0.016, 1.0), wear_max=0.10, noise_scale=7.0)
    MV.set_bsdf(bsdf_g, ((("Metallic",), 0.82), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.44)))

    rail = _pbr_mat("Mat_Crossbow_Brushed_Aluminum", "ambientcg", "Metal038", scale=8.5, tint=(0.56, 0.60, 0.65, 1.0), norm_str=0.22)
    nt_r, bsdf_r = _bsdf_of(rail)
    _clamp_roughness(nt_r, bsdf_r, 0.18, 0.30)
    prev_r = bsdf_r.inputs["Normal"].links[0].from_socket if bsdf_r.inputs["Normal"].is_linked else None
    MV.add_bump(nt_r, MV.noise(nt_r, MV.obj_vec(nt_r, None, (20.0, 240.0, 240.0)), 3.0, detail=5.0, rough=0.52).outputs["Fac"], bsdf_r, 0.08, 0.00012, normal_in=prev_r)
    MV.set_bsdf(bsdf_r, ((("Metallic",), 0.94), (("Anisotropic",), 0.56), (("Specular IOR Level", "Specular"), 0.56)))

    sear = _pbr_mat("Mat_Crossbow_Hardened_Steel_Sear", "ambientcg", "Metal009", scale=10.5, tint=(0.64, 0.68, 0.74, 1.0), norm_str=0.20, fallback=("ambientcg", "Metal038"))
    nt_s, bsdf_s = _bsdf_of(sear)
    _clamp_roughness(nt_s, bsdf_s, 0.16, 0.26)
    _add_edge_wear(nt_s, bsdf_s, (0.84, 0.88, 0.94, 1.0), (0.14, 0.16, 0.18, 1.0), wear_max=0.24, ao_dist=0.010, noise_scale=12.0)
    prev_s = bsdf_s.inputs["Normal"].links[0].from_socket if bsdf_s.inputs["Normal"].is_linked else None
    MV.add_bump(nt_s, MV.noise(nt_s, MV.obj_vec(nt_s, None, (24.0, 260.0, 260.0)), 3.6, detail=5.0, rough=0.48).outputs["Fac"], bsdf_s, 0.09, 0.00010, normal_in=prev_s)
    MV.set_bsdf(bsdf_s, ((("Metallic",), 0.95), (("Anisotropic",), 0.54), (("Specular IOR Level", "Specular"), 0.58), (("Coat Weight",), 0.12), (("Coat Roughness",), 0.10)))
    _wire_pulse_emit(nt_s, bsdf_s, "Pulse_Emit", (1.0, 0.56, 0.04, 1.0), 0.0)

    bevel = _pbr_mat("Mat_Crossbow_CNC_Cutaway_Bevel", "ambientcg", "Metal038", scale=12.0, tint=(0.42, 0.46, 0.52, 1.0), norm_str=0.16)
    nt_b, bsdf_b = _bsdf_of(bevel)
    _clamp_roughness(nt_b, bsdf_b, 0.22, 0.32)
    _add_edge_wear(nt_b, bsdf_b, (0.68, 0.72, 0.78, 1.0), (0.08, 0.09, 0.11, 1.0), wear_max=0.22, ao_dist=0.010, noise_scale=10.0)
    prev_b = bsdf_b.inputs["Normal"].links[0].from_socket if bsdf_b.inputs["Normal"].is_linked else None
    MV.add_bump(nt_b, MV.noise(nt_b, MV.obj_vec(nt_b, None, (28.0, 300.0, 300.0)), 3.6, detail=5.0, rough=0.48).outputs["Fac"], bsdf_b, 0.08, 0.00011, normal_in=prev_b)
    MV.set_bsdf(bsdf_b, ((("Metallic",), 0.92), (("Anisotropic",), 0.52), (("Specular IOR Level", "Specular"), 0.54)))

    spring = _pbr_mat("Mat_Crossbow_Spring_Steel", "ambientcg", "Metal009", scale=12.0, tint=(0.86, 0.58, 0.16, 1.0), norm_str=0.18, fallback=("ambientcg", "Metal038"))
    nt_sp, bsdf_sp = _bsdf_of(spring)
    _clamp_roughness(nt_sp, bsdf_sp, 0.16, 0.26)
    MV.set_bsdf(bsdf_sp, ((("Metallic",), 0.95), (("Anisotropic",), 0.50), (("Specular IOR Level", "Specular"), 0.60)))
    _wire_pulse_emit(nt_sp, bsdf_sp, "Sear_Pulse_Emit", (1.0, 0.54, 0.03, 1.0), 0.0)
    return {
        "anodized_gunmetal": gunmetal, "brushed_aluminum_rail": rail,
        "hardened_steel_sear": sear, "cnc_cutaway_bevel": bevel, "spring_steel": spring,
    }


def _build_tactical_polymer() -> Any:
    """True matte dark VDI-30 pebbled polymer (Base Color=(0.03,0.032,0.036), Metallic=0.0, Roughness 0.64-0.78)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Crossbow_Tactical_Polymer", principled=True)
    bsdf.inputs["Base Color"].default_value = (0.030, 0.032, 0.036, 1.0)
    _add_edge_wear(nt, bsdf, (0.045, 0.048, 0.052, 1.0), (0.014, 0.015, 0.018, 1.0), wear_max=0.06, noise_scale=6.0)
    vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 1100.0
    nt.links.new(vec, vn.inputs["Vector"])
    peb = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=MV.noise(nt, vec, 560.0, detail=6.0, rough=0.62).outputs["Fac"], b_sock=vn.outputs["Distance"])
    nt.links.new(MV.map_range(nt, peb, 0.15, 0.85, 0.64, 0.78), bsdf.inputs["Roughness"])
    MV.add_bump(nt, peb, bsdf, 0.18, 0.00035)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.16), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_string_and_bolt() -> dict[str, Any]:
    """Braided Dyneema bowstring, serving wrap, carbon bolt shaft, stainless broadhead & hi-vis vanes/nock."""
    dyneema = _pbr_mat("Mat_Crossbow_Dyneema_String", "ambientcg", "Rope001", scale=26.0, tint=(0.34, 0.35, 0.31, 1.0), norm_str=0.82)
    nt_d, bsdf_d = _bsdf_of(dyneema)
    _clamp_roughness(nt_d, bsdf_d, 0.60, 0.80)
    MV.set_bsdf(bsdf_d, ((("Metallic",), 0.0), (("Sheen Weight",), 0.24), (("Sheen Roughness",), 0.72), (("Sheen Tint",), DARK_SHEEN), (("Specular IOR Level", "Specular"), 0.22)))

    serving = _pbr_mat("Mat_Crossbow_String_Serving", "ambientcg", "Rope001", scale=42.0, tint=(0.24, 0.16, 0.06, 1.0), norm_str=0.70)
    nt_sv, bsdf_sv = _bsdf_of(serving)
    _clamp_roughness(nt_sv, bsdf_sv, 0.42, 0.58)
    MV.set_bsdf(bsdf_sv, ((("Metallic",), 0.0), (("Coat Weight",), 0.18), (("Specular IOR Level", "Specular"), 0.32)))

    shaft = _pbr_mat("Mat_Bolt_Carbon_Shaft", "ambientcg", "Fabric004", scale=22.0, tint=(0.065, 0.068, 0.074, 1.0), norm_str=0.35)
    nt_c, bsdf_c = _bsdf_of(shaft)
    _clamp_roughness(nt_c, bsdf_c, 0.20, 0.34)
    MV.set_bsdf(bsdf_c, ((("Metallic",), 0.12), (("Coat Weight",), 0.38), (("Coat Roughness",), 0.14), (("Specular IOR Level", "Specular"), 0.54)))

    broadhead = _pbr_mat("Mat_Bolt_Stainless_Broadhead", "ambientcg", "Metal009", scale=14.0, tint=(0.82, 0.85, 0.89, 1.0), norm_str=0.24, fallback=("ambientcg", "Metal038"))
    nt_bh, bsdf_bh = _bsdf_of(broadhead)
    _clamp_roughness(nt_bh, bsdf_bh, 0.12, 0.22)
    MV.set_bsdf(bsdf_bh, ((("Metallic",), 0.98), (("Anisotropic",), 0.58), (("Specular IOR Level", "Specular"), 0.62)))

    fletch, _, bsdf_f, _ = MV.new_mat("Mat_Bolt_Fletching_Crimson", principled=True)
    MV.set_bsdf(bsdf_f, ((("Base Color",), (0.58, 0.060, 0.030, 1.0)), (("Roughness",), 0.44), (("Metallic",), 0.0), (("IOR",), 1.49), (("Subsurface Weight",), 0.18), (("Subsurface Scale",), 0.004), (("Specular IOR Level", "Specular"), 0.46)))

    nock, _, bsdf_n, _ = MV.new_mat("Mat_Bolt_Nock_HiVis", principled=True)
    MV.set_bsdf(bsdf_n, ((("Base Color",), (0.96, 0.24, 0.015, 1.0)), (("Roughness",), 0.28), (("Metallic",), 0.0), (("IOR",), 1.49), (("Subsurface Weight",), 0.14), (("Subsurface Scale",), 0.003), (("Specular IOR Level", "Specular"), 0.48), (("Emission Strength",), 0.0)))
    return {
        "dyneema_bowstring": dyneema, "bowstring_serving": serving, "bolt_carbon_shaft": shaft,
        "bolt_stainless_broadhead": broadhead, "bolt_fletching_crimson": fletch, "bolt_nock_hivis": nock,
    }


def _build_diegetic_and_brand() -> dict[str, Any]:
    """Physical non-emissive satin titanium riser stencil & TRUE ultra-matte pitch-obsidian chamber liner (albedo<=0.01, Rough 0.965)."""
    stencil, nt_st, bsdf_st, _ = MV.new_mat("Mat_Stencil_GoyalSMo_XBow", principled=True)
    grain = MV.noise(nt_st, MV.obj_vec(nt_st, None, (28.0, 28.0, 28.0)), 140.0, detail=5.0, rough=0.56).outputs["Fac"]
    nt_st.links.new(MV.mix_n(nt_st, "RGBA", grain, (0.72, 0.75, 0.78, 1.0), (0.88, 0.90, 0.92, 1.0)), bsdf_st.inputs["Base Color"])
    MV.add_bump(nt_st, grain, bsdf_st, 0.06, 0.00008)
    MV.set_bsdf(bsdf_st, ((("Metallic",), 0.70), (("Roughness",), 0.30), (("Anisotropic",), 0.38), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.52)))

    liner, nt_l, bsdf_l, _ = MV.new_mat("Mat_Chamber_Obsidian_Liner", principled=True)
    gr_l = MV.noise(nt_l, MV.obj_vec(nt_l, None, (12.0, 12.0, 12.0)), 42.0, detail=5.0, rough=0.62).outputs["Fac"]
    bsdf_l.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1.0)
    nt_l.links.new(MV.map_range(nt_l, gr_l, 0.15, 0.85, 0.955, 0.985), bsdf_l.inputs["Roughness"])
    MV.add_bump(nt_l, gr_l, bsdf_l, 0.04, 0.00010)
    MV.set_bsdf(bsdf_l, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.0)))
    return {"stencil_brand": stencil, "obsidian_liner": liner}


def _build_forest_floor_terrain(env_root: Any) -> Any:
    """Sunlit pine forest floor blending 2K `brown_mud_leaves_01` + `forest_floor` needles + anti-tile macro."""
    mat = _pbr_mat("Mat_Range_Forest_Floor", "polyhaven", "brown_mud_leaves_01", scale=1.0, tint=(0.86, 0.80, 0.70, 1.0), norm_str=0.82, box=False, coord_obj=env_root)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.74, 0.94)
    col_inp = bsdf.inputs["Base Color"]
    base_sock = col_inp.links[0].from_socket if col_inp.is_linked else None
    o_vec = MV.obj_vec(nt, env_root)
    mulch_maps = _fetch_pbr("polyhaven", "forest_floor")
    if mulch_maps.get("albedo") and base_sock is not None:
        tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.85, 0.85, 0.85)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        t_m = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(str(mulch_maps["albedo"]), check_existing=True)
        img.colorspace_settings.name = "sRGB"
        t_m.image = img
        nt.links.new(mp.outputs["Vector"], t_m.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(o_vec, sep.inputs["Vector"])
        patch = MV.noise(nt, o_vec, 0.22, detail=5.0, rough=0.60).outputs["Fac"]
        m_fac = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.08, 1.65, 0.25, 0.92, "SMOOTHSTEP"),
                          MV.map_range(nt, patch, 0.22, 0.78, 0.30, 1.0), clamp=True)
        blended = MV.mix_n(nt, "RGBA", m_fac, (0.28, 0.22, 0.14, 1.0), (0.22, 0.24, 0.13, 1.0), a_sock=base_sock, b_sock=t_m.outputs["Color"])
        macro = MV.map_range(nt, MV.noise(nt, o_vec, 0.14, detail=4.0, rough=0.58).outputs["Fac"], 0.20, 0.80, 0.78, 1.16, "SMOOTHSTEP")
        final_col = MV.mix_n(nt, "RGBA", 1.0, (0.28, 0.22, 0.14, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=blended, b_sock=macro, blend="MULTIPLY")
        nt.links.remove(col_inp.links[0])
        nt.links.new(final_col, col_inp)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.20), (("Sheen Weight",), 0.04)))
    return mat


def _build_target_bullseye_face() -> Any:
    """Razor-crisp concentric FITA bullseye smoothly blended to coiled straw (rad<=0.368, ZERO muddy wash)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Target_Bullseye_Face", principled=True)
    vec, sep = MV.obj_vec(nt, None), None
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    dx, dz = MV.math_n(nt, "SUBTRACT", sep.outputs["X"], v1=0.0048), MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], v1=0.0046)
    rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", dx, dx), MV.math_n(nt, "MULTIPLY", dz, dz)))
    u = MV.math_n(nt, "DIVIDE", rad, v1=0.368, clamp=True)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    elems = ramp.color_ramp.elements
    elems[0].position, elems[0].color = 0.00, (0.86, 0.62, 0.036, 1.0)    # vibrant gold bullseye
    elems[1].position, elems[1].color = 0.20, (0.62, 0.042, 0.028, 1.0)   # crisp crimson red
    for pos, col in ((0.40, (0.036, 0.220, 0.560, 1.0)), (0.60, (0.024, 0.026, 0.030, 1.0)), (0.80, (0.82, 0.79, 0.72, 1.0))):
        ramp.color_ramp.elements.new(pos).color = col
    nt.links.new(u, ramp.inputs["Fac"])
    ring_f = MV.math_n(nt, "MODULO", MV.math_n(nt, "MULTIPLY", u, v1=10.0), v1=1.0)
    ringed = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "LESS_THAN", ring_f, v1=0.020), v1=0.68), (0.0, 0.0, 0.0, 1.0), (0.02, 0.02, 0.02, 1.0), a_sock=ramp.outputs["Color"])
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(sep.outputs["X"], comb.inputs["X"]); nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (4.8, 4.8, 4.8); nt.links.new(comb.outputs["Vector"], mp.inputs["Vector"])
    grain = MV.noise(nt, vec, 42.0, detail=6.0, rough=0.60).outputs["Fac"]
    straw_v, straw_col = MV.map_range(nt, grain, 0.20, 0.80, 0.88, 1.08), None
    maps = _fetch_pbr("ambientcg", "ThatchedRoof001A")
    if maps.get("albedo"):
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = bpy.data.images.load(str(maps["albedo"]), check_existing=True); ti.image.colorspace_settings.name = "sRGB"
        nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(ti.outputs["Color"], bw.inputs["Color"])
        straw_v = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, bw.outputs["Val"], 0.10, 0.60, 0.86, 1.12), straw_v)
        straw_col = MV.mix_n(nt, "RGBA", 1.0, (1.0, 0.86, 0.56, 1.0), (1.0, 0.86, 0.56, 1.0), a_sock=ti.outputs["Color"], blend="MULTIPLY")
    wear = MV.map_range(nt, MV.noise(nt, vec, 9.0, detail=5.0, rough=0.7).outputs["Fac"], 0.68, 0.92, 0.0, 0.08)
    painted = MV.mix_n(nt, "RGBA", 1.0, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=ringed, b_sock=straw_v, blend="MULTIPLY")
    painted_w = MV.mix_n(nt, "RGBA", wear, (0.0, 0.0, 0.0, 1.0), (0.48, 0.38, 0.24, 1.0), a_sock=painted)
    paint_mask = MV.map_range(nt, rad, 0.358, 0.368, 1.0, 0.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", paint_mask, (0.50, 0.40, 0.24, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=straw_col, b_sock=painted_w), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grain, 0.15, 0.85, 0.82, 0.94), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.32, 0.0011)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.10), (("Sheen Weight",), 0.0)))
    return mat


def _build_env_materials(env_root: Any) -> dict[str, Any]:
    """Coiled straw target, concentric bullseye paper, oiled/coated pine bench & tripod, warm bark & forest floor."""
    straw = _pbr_mat("Mat_Target_Coiled_Straw", "ambientcg", "ThatchedRoof001A", scale=2.8, tint=(1.0, 0.86, 0.56, 1.0), norm_str=0.80, fallback=("polyhaven", "reed_roof_04"))
    nt_st, bsdf_st = _bsdf_of(straw)
    _clamp_roughness(nt_st, bsdf_st, 0.76, 0.92)
    MV.set_bsdf(bsdf_st, ((("Metallic",), 0.0), (("Sheen Weight",), 0.18), (("Sheen Roughness",), 0.82), (("Sheen Tint",), DARK_SHEEN), (("Specular IOR Level", "Specular"), 0.16)))

    backstop = _pbr_mat("Mat_Target_Straw_Backstop", "polyhaven", "reed_roof_04", scale=2.2, tint=(0.86, 0.74, 0.50, 1.0), norm_str=0.82)
    _clamp_roughness(*_bsdf_of(backstop), 0.80, 0.95)
    oiled_pine = _grade_basecolor(_pbr_mat("Mat_Range_Oiled_Pine", "polyhaven", "weathered_planks", scale=1.6, tint=(0.96, 0.88, 0.78, 1.0), norm_str=0.60, fallback=("polyhaven", "stained_pine")), 0.68, 0.92)
    _clamp_roughness(*_bsdf_of(oiled_pine), 0.46, 0.66)
    coated_pine = _grade_basecolor(_pbr_mat("Mat_Range_Coated_Pine", "polyhaven", "coated_pine", scale=2.0, tint=(0.94, 0.84, 0.68, 1.0), norm_str=0.52, fallback=("ambientcg", "Wood096")), 0.70, 0.95)
    _clamp_roughness(*_bsdf_of(coated_pine), 0.34, 0.52)
    pine_bark = _pbr_mat("Mat_Range_Pine_Bark", "polyhaven", "pine_bark", scale=1.6, tint=(0.98, 0.64, 0.44, 1.0), norm_str=0.85, coord_obj=env_root)
    _clamp_roughness(*_bsdf_of(pine_bark), 0.78, 0.94)
    return {
        "straw_target_coiled": straw, "target_bullseye_face": _build_target_bullseye_face(),
        "straw_target_backstop": backstop, "oiled_pine_bench": oiled_pine,
        "coated_pine_rail": coated_pine, "pine_bark_timber": pine_bark,
        "forest_floor_terrain": _build_forest_floor_terrain(env_root),
    }


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 23 smooth 2K PBR crossbow/range materials and merge 8 AgX VFX shaders."""
    roots = local_roots or {}
    env_root, hero_root = MV.pick_root(roots, "env", "range", "hero"), MV.pick_root(roots, "crossbow", "hero")
    return {
        "carbon_fiber_limb": _build_carbon_fiber_limb(hero_root), **_build_metal_chassis_and_sear(),
        "tactical_polymer": _build_tactical_polymer(), **_build_string_and_bolt(),
        **_build_diegetic_and_brand(), **_build_env_materials(env_root), **MV.build_vfx_materials(roots),
    }


build_materials = build_all_materials
