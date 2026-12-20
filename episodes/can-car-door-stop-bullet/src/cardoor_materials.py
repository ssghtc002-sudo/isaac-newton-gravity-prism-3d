"""cardoor_materials.py — Crimson Metallic Paint, V7 Automotive Metals, Motor Diegetic Highlight & Ballistic Shaders (<= 225 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cardoor_contract as C  # noqa: E402
import cardoor_mat_metal as MM  # noqa: E402
import cardoor_mat_vfx as MV  # noqa: E402
import cc0_assets as A  # noqa: E402


def _pbr_safe(
    name: str, source: str, asset_id: str, scale: float, coord_obj: Any,
    normal_strength: float = 0.75, roughness_mult: float = 1.0,
    tint_rgba: tuple[float, float, float, float] | None = None,
    metallic: float | None = None, coat: float = 0.0, coat_rough: float = 0.08,
) -> Any:
    """Build box-projected local-space 2K PBR shader with guaranteed cached PolyHaven/AmbientCG maps."""
    maps = A.fetch_polyhaven_pbr(asset_id, res="2k") if source == "ph" else A.fetch_ambientcg_pbr(asset_id, res="2K-JPG")
    mat = A.build_pbr_material(
        name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25,
        normal_strength=normal_strength, roughness_mult=roughness_mult, tint_rgba=tint_rgba, coord_object=coord_obj,
    )
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if metallic is not None:
            bsdf.inputs["Metallic"].default_value = float(metallic)
        if coat > 0.0 and "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = float(coat)
            bsdf.inputs["Coat Roughness"].default_value = float(coat_rough)
    return mat


def _attach_rim_highlight(
    mat: Any, color_rgb: tuple[float, float, float], keys: tuple[str, ...],
    max_strength: float = 0.42, fresnel_exp: float = 7.4, core_lift: float = 0.0,
) -> None:
    """Diegetic grazing rim highlight pulse keyed strictly to `C.highlight_weights(f)` (0.0 outside window)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    bsdf.inputs["Emission Color"].default_value = (*color_rgb, 1.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    val = nt.nodes.new("ShaderNodeValue")
    val.name = f"HighlightWeight_{'_'.join(keys)}"
    val.outputs[0].default_value = 0.0
    rim = MV.s_math(nt, "POWER", lw.outputs["Facing"], max(1.8, fresnel_exp))
    if core_lift > 0.0:
        rim = MV.s_math(nt, "ADD", MV.s_math(nt, "MULTIPLY", rim, 1.0 - core_lift), core_lift)
    nt.links.new(MV.s_math(nt, "MULTIPLY", rim, val.outputs[0]), bsdf.inputs["Emission Strength"])
    v_out = val.outputs[0]
    for fi in range(1, C.TOTAL_FRAMES + 1, 3):
        hw = C.highlight_weights(float(fi))
        w = max(float(hw.get(k, 0.0)) for k in keys)
        v_out.default_value = min(1.0, w) * float(max_strength)
        v_out.keyframe_insert("default_value", frame=fi)
    v_out.default_value = 0.0
    v_out.keyframe_insert("default_value", frame=C.TOTAL_FRAMES)


def _build_crimson_metallic_paint(name: str, coord_obj: Any) -> Any:
    """Rich weathered metallic crimson paint (`Base (0.28,0.014,0.018), Metallic 0.28, Rough 0.24, Coat 0.45`, ZERO emission!)."""
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Metallic"].default_value = 0.28
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.45, 0.08
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = coord_obj
    flake, dust = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    flake.inputs["Scale"].default_value, flake.inputs["Detail"].default_value = 420.0, 5.0
    dust.inputs["Scale"].default_value, dust.inputs["Detail"].default_value, dust.inputs["Roughness"].default_value = 9.0, 5.0, 0.58
    nt.links.new(tc.outputs["Object"], flake.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], dust.inputs["Vector"])
    c_mix = nt.nodes.new("ShaderNodeMix")
    c_mix.data_type = "RGBA"
    c_mix.inputs[6].default_value = (0.240, 0.011, 0.015, 1.0)
    c_mix.inputs[7].default_value = (0.315, 0.017, 0.022, 1.0)
    nt.links.new(flake.outputs["Fac"], c_mix.inputs[0])
    nt.links.new(c_mix.outputs[2], bsdf.inputs["Base Color"])
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.clamp = True
    r_map.inputs["From Min"].default_value, r_map.inputs["From Max"].default_value = 0.25, 0.78
    r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = 0.21, 0.27
    nt.links.new(dust.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.016, 0.0003
    nt.links.new(flake.outputs["Fac"], bump.inputs["Height"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Coat Normal"])
    return mat


def _build_scuffed_bullet_copper(name: str, coord_obj: Any, scorched: bool = False) -> Any:
    """FMJ copper jacket (`scorched=False` 100% locked for frame_0024; `scorched=True` dark scorched V8 coin petals)."""
    tint = (0.54, 0.20, 0.065, 1.0) if scorched else (0.98, 0.50, 0.18, 1.0)
    mat = _pbr_safe(name, "acg", C.ASSET_IDS["pbr_copper"], 5.5, coord_obj, 0.42 if scorched else 0.32, 0.38 if scorched else 0.30, tint, 0.92 if scorched else 0.98)
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        tc, mp, nz = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
        tc.object = coord_obj
        mp.inputs["Scale"].default_value = (6.0, 95.0, 95.0)
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 1.6, 8.0, 0.70
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        r_map = nt.nodes.new("ShaderNodeMapRange")
        r_map.clamp = True
        r_map.inputs["From Min"].default_value, r_map.inputs["From Max"].default_value = 0.30, 0.78
        r_map.inputs["To Min"].default_value, r_map.inputs["To Max"].default_value = (0.30, 0.48) if scorched else (0.18, 0.36)
        nt.links.new(nz.outputs["Fac"], r_map.inputs["Value"])
        nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def _build_hood_liner(name: str, coord_obj: Any) -> Any:
    mat, nt, bsdf, _out = MV.new_mat(name)
    bsdf.inputs["Base Color"].default_value = (0.024, 0.026, 0.030, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.0, 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.10
    tc, nz, bump = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object = coord_obj
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 150.0, 8.0, 0.78
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.26, 0.0014
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_door_upholstery(name: str, coord_obj: Any) -> Any:
    """VDI-30 grained charcoal automotive vinyl/fiberboard door trim (`IOR 1.49, Rough 0.76`, ZERO neon emission!)."""
    return MM.build_vdi30_polymer(name, coord_obj, (0.044, 0.046, 0.052, 1.0), 0.76)


def build_all_materials(roots: dict[str, Any]) -> dict[str, Any]:
    """Build complete V7 photoreal local-space 2K PBR & AgX VFX material suite (100% locked frame_0024!)."""
    r_env, r_door, r_eng, r_bul = roots["env"], roots["door"], roots["engine"], roots["bullet_door"]
    mats = MV.build_vfx_and_glass_materials(roots)

    mats["desert_ground"] = _pbr_safe("Mat_Desert_Ground", "ph", C.ASSET_IDS["pbr_dirt"], 0.28, r_env, 0.95, 1.08, (0.96, 0.86, 0.72, 1.0), 0.0)
    mats["desert_rock"] = _pbr_safe("Mat_Desert_Rock", "ph", C.ASSET_IDS["pbr_rocks"], 0.65, r_env, 0.90, 1.05, (0.88, 0.76, 0.62, 1.0), 0.0)
    mats["scrap_rust"] = _pbr_safe("Mat_Scrap_Rust", "ph", C.ASSET_IDS["pbr_rust"], 1.35, r_env, 0.85, 1.05, (0.82, 0.68, 0.58, 1.0), 0.55)
    mats["test_rig_steel"] = _pbr_safe("Mat_Test_Rig_Steel", "acg", C.ASSET_IDS["pbr_steel"], 1.8, r_door, 0.65, 1.15, (0.18, 0.20, 0.23, 1.0), 0.88)

    mats["door_paint_outer"] = _build_crimson_metallic_paint("Mat_Door_Paint_Outer", r_door)
    mats["door_paint_hood"] = _build_crimson_metallic_paint("Mat_Door_Paint_Hood", r_eng)
    mats["paint_flake_dark"] = MV.build_matte_brand("Mat_Paint_Flake_Dark", (0.085, 0.008, 0.010, 1.0), 0.36, 0.24)
    mats["door_primer_dark"] = MV.build_matte_brand("Mat_Door_Primer_Dark", (0.058, 0.062, 0.070, 1.0), 0.48, 0.72)
    mats["sheared_steel"] = MM.build_sheared_bare_steel("Mat_Sheared_Steel", r_door)
    mats["hood_liner"] = _build_hood_liner("Mat_Hood_Liner", r_eng)
    mats["hood_clip"] = MV.build_matte_brand("Mat_Hood_Clip", (0.028, 0.030, 0.034, 1.0), 0.84, 0.0)
    mats["door_upholstery"] = _build_door_upholstery("Mat_Door_Upholstery", r_door)
    mats["door_vinyl_shred"] = MV.build_matte_brand("Mat_Door_Vinyl_Shred", (0.018, 0.019, 0.022, 1.0), 0.86, 0.0)
    mats["door_steel_inner"] = _pbr_safe("Mat_Door_Steel_Inner", "acg", C.ASSET_IDS["pbr_aluminum"], 2.8, r_door, 0.52, 0.84, (0.52, 0.56, 0.60, 1.0), 0.90)
    mats["door_galv"] = _pbr_safe("Mat_Door_Galvanized", "acg", C.ASSET_IDS["pbr_steel"], 4.2, r_door, 0.45, 0.68, (0.50, 0.53, 0.58, 1.0), 0.94)
    mats["door_acoustic"] = MM.build_embossed_butyl_mat("Mat_Door_Acoustic_Mat", r_door)
    mats["door_scorch"] = MV.build_matte_brand("Mat_Door_Scorch", (0.016, 0.015, 0.017, 1.0), 0.88, 0.12)
    mats["cnc_cut_edge"] = _pbr_safe("Mat_CNC_Cut_Edge", "acg", C.ASSET_IDS["pbr_aluminum"], 7.5, r_door, 0.22, 0.26, (0.86, 0.89, 0.92, 1.0), 0.96)
    _attach_rim_highlight(mats["cnc_cut_edge"], (0.20, 0.85, 1.0), ("outer_skin", "inner_skin"), max_strength=0.40, fresnel_exp=7.5)
    mats["door_rubber"] = _pbr_safe("Mat_Door_Rubber", "acg", C.ASSET_IDS["pbr_rubber"], 3.8, r_door, 0.65, 1.12, (0.024, 0.026, 0.030, 1.0), 0.0)
    mats["door_epdm_seal"] = MM.build_vdi30_polymer("Mat_Door_EPDM_Seal", r_door, (0.018, 0.018, 0.020, 1.0), 0.82)
    mats["mirror_bezel"] = MM.build_vdi30_polymer("Mat_Mirror_Bezel_VDI30", r_door, (0.018, 0.018, 0.020, 1.0), 0.65)
    mats["mirror_glass"] = MV.build_matte_brand("Mat_Side_Mirror_Glass", (0.86, 0.90, 0.94, 1.0), 0.02, 0.98)
    mats["motor_housing"] = _pbr_safe("Mat_Motor_Housing", "acg", C.ASSET_IDS["pbr_steel"], 4.8, r_door, 0.52, 0.72, (0.18, 0.21, 0.25, 1.0), 0.88)
    _attach_rim_highlight(mats["motor_housing"], (1.0, 0.56, 0.08), ("window_motor",), max_strength=2.35, fresnel_exp=2.5, core_lift=0.16)
    mats["motor_copper"] = _pbr_safe("Mat_Motor_Copper", "acg", C.ASSET_IDS["pbr_copper"], 6.0, r_door, 0.38, 0.44, (0.95, 0.48, 0.20, 1.0), 0.96)
    _attach_rim_highlight(mats["motor_copper"], (1.0, 0.62, 0.12), ("window_motor",), max_strength=1.45, fresnel_exp=2.8, core_lift=0.10)
    mats["wire_loom"] = MV.build_corrugated_loom("Mat_Wire_Loom_Dark", r_door)

    mats["v8_cast_iron"] = MM.build_oily_cast_iron("Mat_V8_Cast_Iron", r_eng)
    mats["v8_pulley_steel"] = MM.build_cast_valve_aluminum("Mat_V8_Pulley_Steel", r_eng, (0.125, 0.135, 0.150, 1.0), 0.90, (0.28, 0.42))
    mats["v8_valve_cover"] = MM.build_cast_valve_aluminum("Mat_V8_Valve_Cover", r_eng, (0.34, 0.36, 0.40, 1.0), 0.85, (0.29, 0.39))
    mats["v8_aluminum"] = _pbr_safe("Mat_V8_Aluminum", "acg", C.ASSET_IDS["pbr_aluminum"], 3.8, r_eng, 0.48, 0.56, (0.64, 0.67, 0.71, 1.0), 0.94)
    mats["v8_exhaust"] = MM.build_heat_cycled_exhaust("Mat_V8_Exhaust", r_eng)
    mats["v8_gouge"] = MM.build_bare_steel_gouge("Mat_V8_Gouge", r_eng)
    mats["v8_belt"] = _pbr_safe("Mat_V8_Belt", "acg", C.ASSET_IDS["pbr_rubber"], 5.0, r_eng, 0.75, 1.15, (0.025, 0.027, 0.030, 1.0), 0.0)
    mats["v8_brass"] = _pbr_safe("Mat_V8_Brass_Plug", "acg", C.ASSET_IDS["pbr_copper"], 6.0, r_eng, 0.32, 0.42, (0.78, 0.58, 0.20, 1.0), 0.94)
    mats["v8_spark_ceramic"] = MV.build_matte_brand("Mat_V8_Spark_Ceramic", (0.82, 0.80, 0.76, 1.0), 0.26, 0.0)
    mats["v8_wire_braided"] = MV.build_corrugated_loom("Mat_V8_Wire_Braided", r_eng)

    mats["pistol_slide"] = _pbr_safe("Mat_Pistol_Slide", "acg", C.ASSET_IDS["pbr_steel"], 5.0, r_bul, 0.35, 0.68, (0.10, 0.11, 0.125, 1.0), 0.92)
    mats["pistol_polymer"] = _pbr_safe("Mat_Pistol_Polymer", "acg", C.ASSET_IDS["pbr_rubber"], 6.0, r_bul, 0.48, 0.92, (0.055, 0.060, 0.066, 1.0), 0.0)
    mats["bullet_copper"] = _build_scuffed_bullet_copper("Mat_Bullet_Copper", r_bul, scorched=False)
    mats["bullet_copper_scorched"] = _build_scuffed_bullet_copper("Mat_Bullet_Copper_Scorched", roots["bullet_engine"], scorched=True)
    mats["bullet_lead"] = MV.build_matte_brand("Mat_Bullet_Lead_Base", (0.09, 0.095, 0.105, 1.0), 0.58, 0.72)
    mats["bullet_lead_coin"] = MM.build_hammered_coin_lead("Mat_Bullet_Lead_Coin", roots["bullet_engine"])
    mats["brass_casing"] = _pbr_safe("Mat_Brass_Casing", "acg", C.ASSET_IDS["pbr_copper"], 5.0, r_bul, 0.30, 0.36, (0.92, 0.72, 0.28, 1.0), 0.96)

    mats["brand_plate"] = MV.build_matte_brand("Mat_Brand_Plate", (0.058, 0.064, 0.072, 1.0), 0.84, 0.22)
    mats["brand_text"] = MV.build_matte_brand("Mat_Brand_Text", (0.90, 0.88, 0.82, 1.0), 0.76, 0.0)
    return mats
