"""iphones_materials.py — Blender 5.3 PBR Metals, Charcoal PCB, Laminated Battery, Matte Lead & Pure Fresnel Pulses (<= 245 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import iphones_contract as C  # noqa: E402
import iphones_mat_vfx as MVFX  # noqa: E402
import studio_animation as SA  # noqa: E402


def _fetch_pbr(kind: str, asset_id: str, res: str) -> dict[str, Path] | None:
    try:
        return cc0.fetch_polyhaven_pbr(asset_id, res=res) if kind == "ph" else cc0.fetch_ambientcg_pbr(asset_id, res=res)
    except Exception:  # noqa: BLE001
        return None


def _keyframe_node_val(mat: bpy.types.Material, node_name: str, keys: list[tuple[int, float]]) -> None:
    nt = mat.node_tree
    nd = nt.nodes.get(node_name)
    if nd is None:
        return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
            if hasattr(fc, "update"):
                fc.update()


def _make_pbr_metal(
    name: str, maps: dict[str, Path] | None, root: Any, scale: float,
    tint: tuple[float, float, float, float], metallic: float, rough_mult: float, aniso: float = 0.45,
) -> bpy.types.Material:
    if maps:
        mat = cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=0.65, roughness_mult=rough_mult, tint_rgba=tint, coord_object=root,
        )
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for lk in list(bsdf.inputs["Metallic"].links):
                mat.node_tree.links.remove(lk)
            bsdf.inputs["Metallic"].default_value = metallic
            if "Anisotropic" in bsdf.inputs:
                bsdf.inputs["Anisotropic"].default_value = aniso
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = min(0.85, 0.24 * rough_mult)
    return mat


def _add_diegetic_fresnel_pulse(
    mat: bpy.types.Material, val_name: str, emit_rgb: tuple[float, float, float], strength_max: float,
    keys: list[tuple[int, float]], fresnel_pow: float = 2.2, blend: float = 0.44, rim_gain: float = 0.85,
) -> None:
    """Wire a full-height Fresnel grazing-rim diegetic highlight (`Fresnel^p` + `cut_rim` edge mask, ZERO flat fill!)."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, float(fresnel_pow)
    nt.links.new(lw.outputs["Fresnel"], pw.inputs[0])

    attr_r, m_r, mx_r = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    attr_r.attribute_name = "cut_rim"
    m_r.operation, m_r.use_clamp, m_r.inputs[1].default_value = "MULTIPLY", True, float(rim_gain)
    mx_r.operation, mx_r.use_clamp = "MAXIMUM", True
    nt.links.new(attr_r.outputs["Fac"], m_r.inputs[0])
    nt.links.new(pw.outputs["Value"], mx_r.inputs[0])
    nt.links.new(m_r.outputs["Value"], mx_r.inputs[1])

    v = nt.nodes.new("ShaderNodeValue")
    v.name = v.label = val_name
    v.outputs[0].default_value = 0.0
    m1, m2 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m1.operation, m1.inputs[1].default_value = "MULTIPLY", float(strength_max)
    m2.operation = "MULTIPLY"
    nt.links.new(v.outputs[0], m1.inputs[0])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(mx_r.outputs["Value"], m2.inputs[1])

    bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
    nt.links.new(m2.outputs["Value"], bsdf.inputs["Emission Strength"])
    _keyframe_node_val(mat, val_name, keys)


def _make_pcb_charcoal_mat(root: Any) -> bpy.types.Material:
    """Matte charcoal-slate flagship smartphone logic board PCB with gleaming fine gold/copper micro-circuit traces."""
    mat = bpy.data.materials.new("Mat_iPhone_PCB_Charcoal")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = MVFX.obj_vec(nt, root)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "Z"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 95.0, 2.2
    nt.links.new(vec, wave.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.78, 0.92
    nt.links.new(wave.outputs["Fac"], mr.inputs["Value"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type, mix_c.clamp_factor = "RGBA", True
    mix_c.inputs[6].default_value = (0.022, 0.028, 0.032, 1.0)
    mix_c.inputs[7].default_value = (0.86, 0.64, 0.18, 1.0)
    nt.links.new(mr.outputs["Result"], mix_c.inputs[0])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    mix_m = nt.nodes.new("ShaderNodeMapRange")
    mix_m.clamp, mix_m.inputs["To Min"].default_value, mix_m.inputs["To Max"].default_value = True, 0.12, 0.92
    nt.links.new(mr.outputs["Result"], mix_m.inputs["Value"])
    nt.links.new(mix_m.outputs["Result"], bsdf.inputs["Metallic"])
    bsdf.inputs["Roughness"].default_value = 0.34
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_battery_pouch_mat(root: Any) -> bpy.types.Material:
    """Dark laminated Li-ion pouch cell (`Base (0.04,0.045,0.055), Metallic 0.45, Rough 0.32`) with fine foil striations."""
    mat = bpy.data.materials.new("Mat_iPhone_LithiumPouch")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = MVFX.obj_vec(nt, root)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 260.0, 0.9
    nt.links.new(vec, wave.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type, mix_c.clamp_factor = "RGBA", True
    mix_c.inputs[6].default_value = (0.032, 0.036, 0.044, 1.0)  # Deep dark graphite-charcoal cathode laminate
    mix_c.inputs[7].default_value = (0.052, 0.058, 0.070, 1.0)  # Subtle dark metallic foil striation (avg ~0.04,0.045,0.055)
    nt.links.new(wave.outputs["Fac"], mix_c.inputs[0])
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.36, 0.0004
    nt.links.new(wave.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.32
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_matte_lead_mat(root: Any) -> bpy.types.Material:
    """Authentic dull oxidized metallic lead (`Base (0.14,0.15,0.17), Metal 0.88, Rough 0.46`) w/ hammered Voronoi+Noise bump."""
    mat = bpy.data.materials.new("Mat_Bullet_LeadCore")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = MVFX.obj_vec(nt, root)
    ns, vor = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 95.0, 8.0, 0.70
    vor.inputs["Scale"].default_value = 145.0
    nt.links.new(vec, ns.inputs["Vector"])
    nt.links.new(vec, vor.inputs["Vector"])

    # Combine hammered Voronoi pits + fine oxidized Noise into bump & slight color/roughness breakup
    hmix = nt.nodes.new("ShaderNodeMix")
    hmix.data_type, hmix.clamp_factor, hmix.inputs[0].default_value = "FLOAT", True, 0.45
    nt.links.new(ns.outputs["Fac"], hmix.inputs[2])
    nt.links.new(vor.outputs["Distance"], hmix.inputs[3])

    cm = nt.nodes.new("ShaderNodeMix")
    cm.data_type, cm.clamp_factor = "RGBA", True
    cm.inputs[6].default_value = (0.095, 0.102, 0.118, 1.0)
    cm.inputs[7].default_value = (0.168, 0.178, 0.198, 1.0)  # Oxidized gunmetal lead centered around (0.14, 0.15, 0.17)
    nt.links.new(hmix.outputs[0], cm.inputs[0])
    nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])

    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.clamp, rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = True, 0.38, 0.54
    nt.links.new(ns.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])

    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.68, 0.0007
    nt.links.new(hmix.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = 0.88
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_simple_dark_mat(name: str, rgb: tuple[float, float, float], rough: float, coat: float = 0.0, root: Any = None, bump: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, 0.015
    if bump > 0.0 and root is not None:
        ns, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 60.0, 6.0
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.65, bump
        nt.links.new(MVFX.obj_vec(nt, root), ns.inputs["Vector"])
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _pulse_keys(layer_key: str) -> list[tuple[int, float]]:
    frames = sorted(set([1, 240, 370, 385, 390, 418, 430, 434, 464, 474, 489, 532, 556, 580, 1200]))
    return [(f, C.layer_highlight_weights(float(f))[layer_key]) for f in frames]


def build_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all V4 PBR metals, dark laminated battery, oxidized metallic lead, dark soot smoke & turbulent AgX fire."""
    m_ti = _fetch_pbr("acg", C.ASSET_IDS["pbr_titanium"], "2K")
    m_cu = _fetch_pbr("acg", C.ASSET_IDS["pbr_copper"], "2K")
    m_an = _fetch_pbr("acg", C.ASSET_IDS["pbr_anodized"], "2K")
    m_bn = _fetch_pbr("ph", C.ASSET_IDS["pbr_bench"], "2k")

    r_ph, r_rk, r_bn, r_sm, r_bl = local_roots["phones"], local_roots["rack"], local_roots["bench"], local_roots["smoke"], local_roots["bullet"]

    mats: dict[str, bpy.types.Material] = {
        "chassis_titanium": _make_pbr_metal("Mat_iPhone_Titanium", m_ti, r_ph, 6.0, (0.50, 0.52, 0.56, 1.0), 0.94, 0.72, 0.52),
        "alum_midframe": _make_pbr_metal("Mat_iPhone_AlumMidFrame", m_ti, r_ph, 9.0, (0.76, 0.80, 0.86, 1.0), 0.96, 0.46, 0.58),
        "pcb_silver_emi": _make_pbr_metal("Mat_iPhone_SilverEMI", m_ti, r_ph, 14.0, (0.70, 0.73, 0.78, 1.0), 0.94, 0.42, 0.48),
        "pcb_copper": _make_pbr_metal("Mat_iPhone_CopperCoil", m_cu, r_ph, 12.0, (0.88, 0.46, 0.22, 1.0), 0.96, 0.48, 0.55),
        "battery_pouch": _make_battery_pouch_mat(r_ph),
        "rack_anodized": _make_pbr_metal("Mat_CNC_AnodizedRack", m_an, r_rk, 4.0, (0.16, 0.19, 0.23, 1.0), 0.88, 0.80, 0.42),
        "rack_bolts": _make_pbr_metal("Mat_CNC_HexBolts", m_ti, r_rk, 12.0, (0.76, 0.78, 0.80, 1.0), 0.96, 0.48, 0.45),
        "brand_engrave": _make_pbr_metal("Mat_Brand_GOYALSMO", m_ti, r_rk, 10.0, (0.84, 0.87, 0.90, 1.0), 0.84, 0.65, 0.30),
        "bullet_copper": _make_pbr_metal("Mat_Bullet_Copper9mm", m_cu, r_bl, 14.0, (0.92, 0.49, 0.20, 1.0), 0.96, 0.52, 0.55),
        "bullet_lead": _make_matte_lead_mat(r_bl),
        # SEPARATE intact cover glass (NEVER glows on Phone #6!) vs balanced cutaway cross-section glass
        "front_glass_intact": MVFX.make_tir_glass("Mat_iPhone_CoverGlass_Intact", r_ph, [], _keyframe_node_val, glow_max=0.0),
        "front_glass_cut": MVFX.make_tir_glass("Glass_Cut_Mat", r_ph, _pulse_keys("glass"), _keyframe_node_val, glow_max=3.6),
        "shard_glass": MVFX.make_tir_glass("Mat_iPhone_GlassShard", r_ph, [], _keyframe_node_val, tint=(0.88, 0.96, 1.00), glow_max=0.0),
        "back_glass": _make_pbr_metal("Mat_iPhone_FrostedBack", m_ti, r_ph, 9.0, (0.20, 0.24, 0.30, 1.0), 0.24, 0.85, 0.15),
        "oled_lit": MVFX.make_oled_screen("Mat_iPhone_OLED_Lit", r_ph, is_lit=True),
        "oled_dim": MVFX.make_oled_screen("Mat_iPhone_OLED_Dim", r_ph, is_lit=False),
        "screen_bezel": _make_simple_dark_mat("Mat_iPhone_BlackBezel", (0.003, 0.004, 0.006), 0.02, coat=1.0),
        "dynamic_island": _make_simple_dark_mat("Mat_iPhone_DynamicIsland", (0.001, 0.001, 0.002), 0.10, coat=0.6),
        "scorched_vent": _make_simple_dark_mat("Mat_Thermal_Scorch", (0.010, 0.010, 0.011), 0.94, root=r_ph, bump=0.0014),
        "pcb_charcoal": _make_pcb_charcoal_mat(r_ph),
        "camera_lens": _make_pbr_metal("Mat_iPhone_LensBarrel", m_an, r_ph, 16.0, (0.04, 0.05, 0.07, 1.0), 0.90, 0.22, 0.20),
        "smoke_outer": MVFX.make_acrid_smoke_mat("Mat_Thermal_SmokeOuter", r_sm, opacity_scale=0.68),
        "smoke_core": MVFX.make_acrid_smoke_mat("Mat_Thermal_SmokeCore", r_sm, opacity_scale=0.92),
        "vent_flame": MVFX.make_vent_flame_mat("Mat_Thermal_VentFlame", r_sm),
        "thermal_spark": MVFX.make_spark_streak_mat("Mat_Thermal_HissSpark", strength=14.5, rgb=(1.0, 0.36, 0.010)),
        "bullet_spark": MVFX.make_spark_streak_mat("Mat_Ballistic_ExitSpark", strength=16.0, rgb=(1.0, 0.44, 0.014)),
        "crack_hairline": MVFX.make_refractive_crack_mat("Mat_Glass_CrackHairline", r_ph),
        "impact_crater": MVFX.make_voronoi_crater_mat("Mat_Glass_VoronoiCrater", r_ph),
        "shock_rim": MVFX.make_shock_rim_mat("Mat_Impact_ShockRim", r_bl),
    }

    if m_bn:
        mats["bench_mat"] = cc0.build_pbr_material(
            "Mat_Clinical_LabBench", m_bn, scale=1.8, box_projection=True, box_blend=0.25,
            normal_strength=0.45, roughness_mult=0.92, tint_rgba=(0.78, 0.82, 0.86, 1.0), coord_object=r_bn,
        )
    else:
        mats["bench_mat"] = _make_pbr_metal("Mat_Clinical_LabBench", None, r_bn, 1.0, (0.74, 0.78, 0.82, 1.0), 0.05, 2.2, 0.0)

    # Full-height glowing Fresnel + cutaway-edge rim pulses (clear on mobile, zero flat beige wash!)
    _add_diegetic_fresnel_pulse(mats["alum_midframe"], "Glow_Aluminum", (0.38, 0.84, 1.00), 5.2, _pulse_keys("aluminum"), fresnel_pow=2.2, blend=0.42, rim_gain=0.80)
    _add_diegetic_fresnel_pulse(mats["battery_pouch"], "Glow_Battery", (1.00, 0.42, 0.030), 6.5, _pulse_keys("battery"), fresnel_pow=2.2, blend=0.45, rim_gain=0.95)
    return mats
