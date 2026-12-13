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
    if old is not None and old.users == 0: bpy.data.materials.remove(old)
    maps = _fetch_pbr(source, asset_id, fallback=fallback)
    if maps:
        return cc0.build_pbr_material(name, maps, scale=scale, box_projection=box, box_blend=0.25, normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj)
    mat, _, bsdf, _ = MV.new_mat(name, principled=True); bsdf.inputs["Base Color"].default_value = tint or fallback_rgba
    return mat


def _clamp_roughness(nt: Any, bsdf: Any, lo: float, hi: float) -> None:
    """Remap linked Roughness texture into physically calibrated [lo..hi] range."""
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket; nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.08, 0.92, lo, hi), inp)
    else: inp.default_value = 0.5 * (lo + hi)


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
    """Insert Hue/Sat/Value between albedo and Principled Base Color."""
    nt, bsdf = _bsdf_of(mat)
    ci = bsdf.inputs["Base Color"]
    if not ci.is_linked: return mat
    src = ci.links[0].from_socket; nt.links.remove(ci.links[0])
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = sat, val
    nt.links.new(src, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], ci)
    return mat


def _wire_pulse_emit(nt: Any, bsdf: Any, val_name: str, emit_rgba: RGBA, default_val: float = 0.0, fresnel: bool = False) -> None:
    """Attach animatable diegetic `ShaderNodeValue` emission pulse (optional Fresnel edge mask for steel bevels)."""
    v = nt.nodes.new("ShaderNodeValue"); v.name, v.outputs[0].default_value = val_name, float(default_val)
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), emit_rgba),))
    if fresnel:
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
        edge = MV.math_n(nt, "ADD", v0=0.06, s1=MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=2.2, clamp=True), v1=0.94), clamp=True)
        nt.links.new(MV.math_n(nt, "MULTIPLY", edge, v.outputs[0]), bsdf.inputs["Emission Strength"])
    else:
        nt.links.new(MV.math_n(nt, "MULTIPLY", v.outputs[0], v1=1.0), bsdf.inputs["Emission Strength"])


def _build_carbon_fiber_limb(hero_root: Any) -> Any:
    """Dark woven carbon-composite split limbs with molten amber-gold stress veins masked to reveal dark carbon weave."""
    mat = _pbr_mat("Mat_Crossbow_Carbon_Limb", "ambientcg", "Fabric004", scale=20.0, tint=(0.045, 0.048, 0.056, 1.0), norm_str=0.58, coord_obj=hero_root)
    nt, bsdf = _bsdf_of(mat); _clamp_roughness(nt, bsdf, 0.22, 0.36)
    _add_edge_wear(nt, bsdf, (0.14, 0.15, 0.18, 1.0), (0.010, 0.012, 0.014, 1.0), wear_max=0.14)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.22), (("Coat Weight",), 0.45), (("Coat Roughness",), 0.14), (("Specular IOR Level", "Specular"), 0.48), (("Anisotropic",), 0.42)))
    o_vec = MV.obj_vec(nt, hero_root); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(o_vec, sep.inputs["Vector"])
    abs_y = MV.math_n(nt, "ABSOLUTE", sep.outputs["Y"])
    grad = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, abs_y, 0.070, 0.165, 0.0, 1.0, "SMOOTHSTEP"),
                     MV.map_range(nt, abs_y, 0.290, 0.400, 1.0, 0.08, "SMOOTHSTEP"), clamp=True)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "Z", 38.0, 1.4
    nt.links.new(o_vec, wv.inputs["Vector"])
    weave = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, hero_root, (42.0, 42.0, 42.0)), 3.2, detail=4.0, rough=0.55).outputs["Fac"], 0.34, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    vein = MV.math_n(nt, "MULTIPLY", grad, MV.math_n(nt, "MULTIPLY", MV.map_range(nt, wv.outputs["Fac"], 0.44, 0.88, 0.0, 1.0, "SMOOTHSTEP"), weave, clamp=True), clamp=True)
    v_str = nt.nodes.new("ShaderNodeValue"); v_str.name, v_str.outputs[0].default_value = "Limb_Stress_Emit", 0.0
    nt.links.new(MV.mix_n(nt, "RGBA", grad, (1.0, 0.26, 0.004, 1.0), (1.0, 0.36, 0.010, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", vein, v_str.outputs[0]), bsdf.inputs["Emission Strength"])
    return mat


def _build_metal_chassis_and_sear() -> dict[str, Any]:
    """Dark parkerized gunmetal receiver/stock, matte anodized black scope/bolts, dark 4140 latch & Fresnel amber pulse."""
    gunmetal = _pbr_mat("Mat_Crossbow_Anodized_Gunmetal", "ambientcg", "Metal038", scale=9.0, tint=(0.042, 0.046, 0.054, 1.0), norm_str=0.36, fallback=("ambientcg", "Metal009"))
    nt_g, bsdf_g = _bsdf_of(gunmetal)
    _clamp_roughness(nt_g, bsdf_g, 0.32, 0.42)
    _add_edge_wear(nt_g, bsdf_g, (0.11, 0.12, 0.14, 1.0), (0.012, 0.014, 0.018, 1.0), wear_max=0.14, noise_scale=11.0)
    prev_g = bsdf_g.inputs["Normal"].links[0].from_socket if bsdf_g.inputs["Normal"].is_linked else None
    MV.add_bump(nt_g, MV.noise(nt_g, MV.obj_vec(nt_g, None, (24.0, 260.0, 260.0)), 3.2, detail=6.0, rough=0.56).outputs["Fac"], bsdf_g, 0.22, 0.00022, normal_in=prev_g)
    MV.set_bsdf(bsdf_g, ((("Metallic",), 0.88), (("Anisotropic",), 0.42), (("Specular IOR Level", "Specular"), 0.46)))

    dark_bolt = _pbr_mat("Mat_Crossbow_Dark_Anodized_Bolt", "ambientcg", "Metal038", scale=12.0, tint=(0.035, 0.038, 0.042, 1.0), norm_str=0.32, fallback=("ambientcg", "Metal009"))
    nt_db, bsdf_db = _bsdf_of(dark_bolt)
    _clamp_roughness(nt_db, bsdf_db, 0.31, 0.37)
    _add_edge_wear(nt_db, bsdf_db, (0.072, 0.076, 0.084, 1.0), (0.010, 0.011, 0.013, 1.0), wear_max=0.10, ao_dist=0.008, noise_scale=14.0)
    prev_db = bsdf_db.inputs["Normal"].links[0].from_socket if bsdf_db.inputs["Normal"].is_linked else None
    MV.add_bump(nt_db, MV.noise(nt_db, MV.obj_vec(nt_db, None, (220.0, 26.0, 220.0)), 3.4, detail=5.0, rough=0.58).outputs["Fac"], bsdf_db, 0.20, 0.00018, normal_in=prev_db)
    MV.set_bsdf(bsdf_db, ((("Metallic",), 0.85), (("Anisotropic",), 0.44), (("Specular IOR Level", "Specular"), 0.44)))

    rail = _pbr_mat("Mat_Crossbow_Brushed_Aluminum", "ambientcg", "Metal038", scale=10.0, tint=(0.30, 0.33, 0.38, 1.0), norm_str=0.26)
    nt_r, bsdf_r = _bsdf_of(rail)
    _clamp_roughness(nt_r, bsdf_r, 0.24, 0.34)
    prev_r = bsdf_r.inputs["Normal"].links[0].from_socket if bsdf_r.inputs["Normal"].is_linked else None
    MV.add_bump(nt_r, MV.noise(nt_r, MV.obj_vec(nt_r, None, (22.0, 240.0, 240.0)), 3.2, detail=5.0, rough=0.52).outputs["Fac"], bsdf_r, 0.14, 0.00016, normal_in=prev_r)
    MV.set_bsdf(bsdf_r, ((("Metallic",), 0.92), (("Anisotropic",), 0.52), (("Specular IOR Level", "Specular"), 0.52)))

    sear = _pbr_mat("Mat_Crossbow_Hardened_Steel_Sear", "ambientcg", "Metal009", scale=12.0, tint=(0.24, 0.27, 0.32, 1.0), norm_str=0.24, fallback=("ambientcg", "Metal038"))
    nt_s, bsdf_s = _bsdf_of(sear)
    _clamp_roughness(nt_s, bsdf_s, 0.24, 0.32)
    _add_edge_wear(nt_s, bsdf_s, (0.50, 0.54, 0.60, 1.0), (0.05, 0.06, 0.08, 1.0), wear_max=0.20, ao_dist=0.010, noise_scale=12.0)
    prev_s = bsdf_s.inputs["Normal"].links[0].from_socket if bsdf_s.inputs["Normal"].is_linked else None
    MV.add_bump(nt_s, MV.noise(nt_s, MV.obj_vec(nt_s, None, (28.0, 280.0, 280.0)), 3.8, detail=5.0, rough=0.48).outputs["Fac"], bsdf_s, 0.14, 0.00014, normal_in=prev_s)
    MV.set_bsdf(bsdf_s, ((("Metallic",), 0.94), (("Anisotropic",), 0.50), (("Specular IOR Level", "Specular"), 0.52)))
    _wire_pulse_emit(nt_s, bsdf_s, "Pulse_Emit", (1.0, 0.36, 0.015, 1.0), 0.0, fresnel=True)

    bevel = _pbr_mat("Mat_Crossbow_CNC_Cutaway_Bevel", "ambientcg", "Metal038", scale=12.0, tint=(0.22, 0.25, 0.30, 1.0), norm_str=0.22)
    nt_b, bsdf_b = _bsdf_of(bevel)
    _clamp_roughness(nt_b, bsdf_b, 0.26, 0.36)
    _add_edge_wear(nt_b, bsdf_b, (0.42, 0.46, 0.52, 1.0), (0.04, 0.05, 0.07, 1.0), wear_max=0.18, ao_dist=0.010, noise_scale=10.0)
    MV.set_bsdf(bsdf_b, ((("Metallic",), 0.90), (("Anisotropic",), 0.48), (("Specular IOR Level", "Specular"), 0.48)))

    spring = _pbr_mat("Mat_Crossbow_Spring_Steel", "ambientcg", "Metal009", scale=12.0, tint=(0.76, 0.52, 0.16, 1.0), norm_str=0.20, fallback=("ambientcg", "Metal038"))
    nt_sp, bsdf_sp = _bsdf_of(spring)
    _clamp_roughness(nt_sp, bsdf_sp, 0.22, 0.32)
    MV.set_bsdf(bsdf_sp, ((("Metallic",), 0.95), (("Anisotropic",), 0.50), (("Specular IOR Level", "Specular"), 0.56)))
    _wire_pulse_emit(nt_sp, bsdf_sp, "Sear_Pulse_Emit", (1.0, 0.38, 0.015, 1.0), 0.0)

    contact, nt_c, bsdf_c, _ = MV.new_mat("Mat_Crossbow_Contact_Highlight", principled=True)
    MV.set_bsdf(bsdf_c, ((("Base Color",), (0.85, 0.48, 0.08, 1.0)), (("Metallic",), 0.88), (("Roughness",), 0.24), (("Specular IOR Level", "Specular"), 0.54)))
    _wire_pulse_emit(nt_c, bsdf_c, "Contact_Pulse_Emit", (1.0, 0.36, 0.012, 1.0), 0.40)
    return {
        "anodized_gunmetal": gunmetal, "dark_anodized_bolt": dark_bolt, "brushed_aluminum_rail": rail,
        "hardened_steel_sear": sear, "cnc_cutaway_bevel": bevel,
        "spring_steel": spring, "contact_amber_highlight": contact,
    }


def _build_tactical_polymer() -> Any:
    """True dark matte VDI-30 pebbled charcoal-black polymer (zero pale-grey washout under Mode C sun)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Crossbow_Tactical_Polymer", principled=True)
    bsdf.inputs["Base Color"].default_value = (0.011, 0.012, 0.014, 1.0)
    _add_edge_wear(nt, bsdf, (0.026, 0.028, 0.032, 1.0), (0.004, 0.004, 0.005, 1.0), wear_max=0.08, noise_scale=8.0)
    vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 1150.0
    nt.links.new(vec, vn.inputs["Vector"])
    peb = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=MV.noise(nt, vec, 580.0, detail=6.0, rough=0.64).outputs["Fac"], b_sock=vn.outputs["Distance"])
    nt.links.new(MV.map_range(nt, peb, 0.15, 0.85, 0.58, 0.74), bsdf.inputs["Roughness"])
    MV.add_bump(nt, peb, bsdf, 0.48, 0.00060)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.14), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.0)))
    return mat


def _build_string_and_bolt() -> dict[str, Any]:
    """Dark braided tactical Dyneema bowstring, tight wrapped serving, woven carbon shaft, CNC broadhead & matte crimson vanes."""
    dyneema = _pbr_mat("Mat_Crossbow_Dyneema_String", "ambientcg", "Rope001", scale=36.0, tint=(0.075, 0.080, 0.085, 1.0), norm_str=0.88)
    nt_d, bsdf_d = _bsdf_of(dyneema)
    _clamp_roughness(nt_d, bsdf_d, 0.56, 0.76)
    MV.set_bsdf(bsdf_d, ((("Metallic",), 0.0), (("Sheen Weight",), 0.16), (("Sheen Roughness",), 0.72), (("Sheen Tint",), DARK_SHEEN), (("Specular IOR Level", "Specular"), 0.24)))

    serving = _pbr_mat("Mat_Crossbow_String_Serving", "ambientcg", "Rope001", scale=54.0, tint=(0.14, 0.032, 0.018, 1.0), norm_str=0.85)
    nt_sv, bsdf_sv = _bsdf_of(serving)
    _clamp_roughness(nt_sv, bsdf_sv, 0.38, 0.54)
    MV.set_bsdf(bsdf_sv, ((("Metallic",), 0.0), (("Coat Weight",), 0.22), (("Specular IOR Level", "Specular"), 0.36)))

    shaft = _pbr_mat("Mat_Bolt_Carbon_Shaft", "ambientcg", "Fabric004", scale=36.0, tint=(0.26, 0.29, 0.34, 1.0), norm_str=0.44)
    nt_c, bsdf_c = _bsdf_of(shaft)
    _clamp_roughness(nt_c, bsdf_c, 0.22, 0.32)
    wv_c = nt_c.nodes.new("ShaderNodeTexWave")
    wv_c.wave_type, wv_c.bands_direction, wv_c.inputs["Scale"].default_value = "BANDS", "DIAGONAL", 62.0
    nt_c.links.new(MV.obj_vec(nt_c, None, (2.0, 2.0, 2.0)), wv_c.inputs["Vector"])
    prev_nc = bsdf_c.inputs["Normal"].links[0].from_socket if bsdf_c.inputs["Normal"].is_linked else None
    MV.add_bump(nt_c, wv_c.outputs["Fac"], bsdf_c, 0.18, 0.00022, normal_in=prev_nc)
    MV.set_bsdf(bsdf_c, ((("Metallic",), 0.56), (("Coat Weight",), 0.55), (("Coat Roughness",), 0.13), (("Specular IOR Level", "Specular"), 0.64), (("Anisotropic",), 0.66)))

    broadhead = _pbr_mat("Mat_Bolt_Stainless_Broadhead", "ambientcg", "Metal009", scale=18.0, tint=(0.88, 0.91, 0.96, 1.0), norm_str=0.18, fallback=("ambientcg", "Metal038"))
    nt_bh, bsdf_bh = _bsdf_of(broadhead)
    _clamp_roughness(nt_bh, bsdf_bh, 0.07, 0.15)
    MV.set_bsdf(bsdf_bh, ((("Metallic",), 0.99), (("Anisotropic",), 0.66), (("Specular IOR Level", "Specular"), 0.72)))

    fletch, nt_f, bsdf_f, _ = MV.new_mat("Mat_Bolt_Fletching_Crimson", principled=True)
    fg = MV.noise(nt_f, MV.obj_vec(nt_f, None, (120.0, 120.0, 120.0)), 6.0, detail=5.0, rough=0.60).outputs["Fac"]
    MV.add_bump(nt_f, fg, bsdf_f, 0.14, 0.00018)
    MV.set_bsdf(bsdf_f, ((("Base Color",), (0.38, 0.014, 0.012, 1.0)), (("Roughness",), 0.56), (("Metallic",), 0.0), (("IOR",), 1.49), (("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.24)))

    nock, _, bsdf_n, _ = MV.new_mat("Mat_Bolt_Nock_HiVis", principled=True)
    MV.set_bsdf(bsdf_n, ((("Base Color",), (0.94, 0.26, 0.014, 1.0)), (("Roughness",), 0.26), (("Metallic",), 0.0), (("IOR",), 1.49), (("Subsurface Weight",), 0.05), (("Specular IOR Level", "Specular"), 0.48), (("Emission Strength",), 0.0)))
    return {
        "dyneema_bowstring": dyneema, "bowstring_serving": serving, "bolt_carbon_shaft": shaft,
        "bolt_stainless_broadhead": broadhead, "bolt_fletching_crimson": fletch, "bolt_nock_hivis": nock,
    }


def _build_diegetic_and_brand() -> dict[str, Any]:
    """Physical non-emissive satin titanium riser stencil & CNC-milled dark anodized cutaway pocket backplate."""
    stencil, nt_st, bsdf_st, _ = MV.new_mat("Mat_Stencil_GoyalSMo_XBow", principled=True)
    grain = MV.noise(nt_st, MV.obj_vec(nt_st, None, (28.0, 28.0, 28.0)), 140.0, detail=5.0, rough=0.56).outputs["Fac"]
    nt_st.links.new(MV.mix_n(nt_st, "RGBA", grain, (0.72, 0.75, 0.78, 1.0), (0.88, 0.90, 0.92, 1.0)), bsdf_st.inputs["Base Color"])
    MV.add_bump(nt_st, grain, bsdf_st, 0.06, 0.00008)
    MV.set_bsdf(bsdf_st, ((("Metallic",), 0.70), (("Roughness",), 0.30), (("Anisotropic",), 0.38), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.52)))

    liner, nt_l, bsdf_l, _ = MV.new_mat("Mat_Chamber_Obsidian_Liner", principled=True)
    lv = MV.obj_vec(nt_l, None, (18.0, 18.0, 18.0))
    mill = nt_l.nodes.new("ShaderNodeTexWave")
    mill.wave_type, mill.rings_direction, mill.inputs["Scale"].default_value = "RINGS", "Y", 14.0
    mill.inputs["Distortion"].default_value = 0.65
    nt_l.links.new(lv, mill.inputs["Vector"])
    gr_l = MV.mix_n(nt_l, "FLOAT", 0.45, 0.5, 0.5, a_sock=mill.outputs["Fac"], b_sock=MV.noise(nt_l, lv, 12.0, detail=5.0, rough=0.60).outputs["Fac"])
    bsdf_l.inputs["Base Color"].default_value = (0.016, 0.018, 0.022, 1.0)
    nt_l.links.new(MV.map_range(nt_l, gr_l, 0.15, 0.85, 0.44, 0.58), bsdf_l.inputs["Roughness"])
    MV.add_bump(nt_l, gr_l, bsdf_l, 0.18, 0.00018)
    MV.set_bsdf(bsdf_l, ((("Metallic",), 0.56), (("Anisotropic",), 0.42), (("Specular IOR Level", "Specular"), 0.24), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.0)))
    return {"stencil_brand": stencil, "obsidian_liner": liner}


def _build_forest_floor_terrain(env_root: Any) -> Any:
    """Sunlit pine forest floor blending 2K `brown_mud_leaves_01` + `forest_floor` needles + anti-tile macro."""
    mat = _pbr_mat("Mat_Range_Forest_Floor", "polyhaven", "brown_mud_leaves_01", scale=1.0, tint=(0.86, 0.80, 0.70, 1.0), norm_str=0.82, box=False, coord_obj=env_root)
    nt, bsdf = _bsdf_of(mat); _clamp_roughness(nt, bsdf, 0.74, 0.94)
    col_inp = bsdf.inputs["Base Color"]
    base_sock, o_vec = (col_inp.links[0].from_socket if col_inp.is_linked else None), MV.obj_vec(nt, env_root)
    mulch_maps = _fetch_pbr("polyhaven", "forest_floor")
    if mulch_maps.get("albedo") and base_sock is not None:
        tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.85, 0.85, 0.85); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        t_m = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(mulch_maps["albedo"]), check_existing=True)
        img.colorspace_settings.name = "sRGB"; t_m.image = img; nt.links.new(mp.outputs["Vector"], t_m.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(o_vec, sep.inputs["Vector"])
        patch = MV.noise(nt, o_vec, 0.22, detail=5.0, rough=0.60).outputs["Fac"]
        m_fac = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.08, 1.65, 0.25, 0.92, "SMOOTHSTEP"),
                          MV.map_range(nt, patch, 0.22, 0.78, 0.30, 1.0), clamp=True)
        blended = MV.mix_n(nt, "RGBA", m_fac, (0.28, 0.22, 0.14, 1.0), (0.22, 0.24, 0.13, 1.0), a_sock=base_sock, b_sock=t_m.outputs["Color"])
        macro = MV.map_range(nt, MV.noise(nt, o_vec, 0.14, detail=4.0, rough=0.58).outputs["Fac"], 0.20, 0.80, 0.78, 1.16, "SMOOTHSTEP")
        final_col = MV.mix_n(nt, "RGBA", 1.0, (0.28, 0.22, 0.14, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=blended, b_sock=macro, blend="MULTIPLY")
        nt.links.remove(col_inp.links[0]); nt.links.new(final_col, col_inp)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.20), (("Sheen Weight",), 0.04)))
    return mat


def _build_target_bullseye_face() -> Any:
    """Crisp 5-color concentric FITA heavy-paper archery bullseye (gold->red->blue->black->white + 10 score lines)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Target_Bullseye_Face", principled=True)
    vec, sep = MV.obj_vec(nt, None), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    dx, dz = sep.outputs["X"], sep.outputs["Z"]
    rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", dx, dx), MV.math_n(nt, "MULTIPLY", dz, dz)))
    u = MV.math_n(nt, "DIVIDE", rad, v1=0.372, clamp=True)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"; elems = ramp.color_ramp.elements
    elems[0].position, elems[0].color = 0.00, (0.88, 0.64, 0.028, 1.0)
    elems[1].position, elems[1].color = 0.20, (0.68, 0.036, 0.024, 1.0)
    for pos, col in ((0.40, (0.028, 0.220, 0.620, 1.0)), (0.60, (0.018, 0.020, 0.024, 1.0)), (0.80, (0.86, 0.83, 0.76, 1.0))):
        ramp.color_ramp.elements.new(pos).color = col
    nt.links.new(u, ramp.inputs["Fac"])
    ring_f = MV.math_n(nt, "MODULO", MV.math_n(nt, "MULTIPLY", u, v1=10.0), v1=1.0)
    line_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "LESS_THAN", ring_f, v1=0.024), v1=0.78)
    in_blk = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "GREATER_THAN", u, v1=0.61), MV.math_n(nt, "LESS_THAN", u, v1=0.79))
    line_c = MV.mix_n(nt, "RGBA", in_blk, (0.014, 0.014, 0.016, 1.0), (0.62, 0.62, 0.60, 1.0))
    ringed = MV.mix_n(nt, "RGBA", line_m, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), a_sock=ramp.outputs["Color"], b_sock=line_c)
    paper_g = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5,
                       a_sock=MV.noise(nt, MV.obj_vec(nt, None, (220.0, 20.0, 220.0)), 1.8, detail=5.0, rough=0.62).outputs["Fac"],
                       b_sock=MV.noise(nt, MV.obj_vec(nt, None, (20.0, 220.0, 220.0)), 1.8, detail=5.0, rough=0.62).outputs["Fac"])
    grain = MV.noise(nt, vec, 55.0, detail=6.0, rough=0.62).outputs["Fac"]
    pap_v, wear = MV.map_range(nt, grain, 0.15, 0.85, 0.92, 1.05), MV.map_range(nt, MV.noise(nt, vec, 12.0, detail=5.0, rough=0.68).outputs["Fac"], 0.68, 0.92, 0.0, 0.09)
    painted = MV.mix_n(nt, "RGBA", 1.0, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=ringed, b_sock=pap_v, blend="MULTIPLY")
    painted_w = MV.mix_n(nt, "RGBA", wear, (0.0, 0.0, 0.0, 1.0), (0.48, 0.38, 0.24, 1.0), a_sock=painted)
    wound = MV.map_range(nt, rad, 0.005, 0.016, 0.62, 0.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", wound, (0.0, 0.0, 0.0, 1.0), (0.06, 0.04, 0.02, 1.0), a_sock=painted_w), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, paper_g, 0.15, 0.85, 0.84, 0.95), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=paper_g, b_sock=grain), bsdf, 0.28, 0.00075)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.08), (("Sheen Weight",), 0.06)))
    return mat


def _build_env_materials(env_root: Any) -> dict[str, Any]:
    """UV-woven coiled straw boss, 5-color bullseye paper, oiled/coated pine bench & tripod, warm bark & forest floor."""
    straw = _pbr_mat("Mat_Target_Coiled_Straw", "ambientcg", "ThatchedRoof001A", scale=1.0, tint=(0.94, 0.78, 0.48, 1.0), norm_str=1.15, box=False, fallback=("polyhaven", "reed_roof_04"))
    nt_st, bsdf_st = _bsdf_of(straw)
    _clamp_roughness(nt_st, bsdf_st, 0.80, 0.94)
    MV.set_bsdf(bsdf_st, ((("Metallic",), 0.0), (("Sheen Weight",), 0.14), (("Sheen Roughness",), 0.84), (("Sheen Tint",), DARK_SHEEN), (("Specular IOR Level", "Specular"), 0.12)))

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
