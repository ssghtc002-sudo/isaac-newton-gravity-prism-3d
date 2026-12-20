"""katana_materials.py — V2 Photoreal Folded Hamon Steel, Specular Cards, Habaki, Tsuba, Silk Tsuka & Dojo Wood (<= 330 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import katana_contract as C  # noqa: E402
import katana_mat_vfx as KMV  # noqa: E402
from katana_mat_vfx import (  # noqa: E402
    _add_bump, _fetch_pbr, _keyframe_val, _map_range, _math, _mix, _new_mat, _noise, _obj_vec, _shadow_bypass,
)


def _add_pointiness_wear(nt: Any, bsdf: Any, root: Any, edge_rgba: tuple[float, float, float, float], strength: float = 0.28) -> None:
    """Noise-masked Pointiness bevel specular wear (prevents uniform pale-white rim bands)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    brk = _map_range(nt, _noise(nt, _obj_vec(nt, root), 58.0, detail=5.0, rough=0.68), 0.28, 0.74, 0.14, 1.0)
    edge = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _map_range(nt, geom.outputs["Pointiness"], 0.515, 0.578, 0.0, 1.0), brk, True), strength, True)
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        out_c = _mix(nt, "RGBA", edge, src, edge_rgba)
    else:
        out_c = _mix(nt, "RGBA", edge, tuple(bc.default_value), edge_rgba)
    nt.links.new(out_c, bc)


def _build_katana_hamon_steel(katana_root: Any) -> Any:
    """V2 Folded Tamahagane Blade: deep Damascus `ji`, frosted crystalline `yakiba`/`nioiguchi`, razor `ha` gleam & camera-facing Beat 2 cyan highlight."""
    mat, nt, bsdf, _ = _new_mat("Mat_Katana_HamonSteel")
    vec = _obj_vec(nt, katana_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])

    # Exact distance from curved cutting edge `ha`: x_sori(z) = 0.046 * (z / 0.385)^2 = 0.31033 * z^2
    z_sq = _math(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])
    x_ha = _math(nt, "MULTIPLY", z_sq, 0.31033)
    d_ha = _math(nt, "SUBTRACT", sep.outputs["X"], x_ha)

    # Organic wavy `gunome-midare` hamon boundary with smoky micro-feathered `nioiguchi` mist
    n_wave1 = _noise(nt, _obj_vec(nt, katana_root, (2.0, 2.0, 18.0)), 1.0, detail=4.0, rough=0.52)
    n_wave2 = _noise(nt, _obj_vec(nt, katana_root, (6.0, 6.0, 52.0)), 1.2, detail=6.0, rough=0.62)
    n_mist = _noise(nt, vec, 280.0, detail=7.0, rough=0.72)
    z_phase = _math(nt, "ADD", _math(nt, "MULTIPLY", sep.outputs["Z"], 86.0), _math(nt, "MULTIPLY", n_wave1, 4.2))
    sine_w = _math(nt, "SINE", z_phase)
    wave_off = _math(nt, "ADD", _math(nt, "MULTIPLY", sine_w, 0.0044), _map_range(nt, n_wave2, 0.0, 1.0, -0.0024, 0.0024))
    hamon_x = _math(nt, "ADD", 0.0178, wave_off)

    # delta = d_ha - hamon_x + micro mist scatter for feathered crystalline nioiguchi transition
    delta_raw = _math(nt, "SUBTRACT", d_ha, hamon_x)
    delta = _math(nt, "ADD", delta_raw, _map_range(nt, n_mist, 0.0, 1.0, -0.0014, 0.0014))
    hamon_mask = _map_range(nt, delta, -0.0030, 0.0024, 1.0, 0.0, "SMOOTHSTEP")
    nioi_band = _map_range(nt, _math(nt, "ABSOLUTE", delta), 0.0000, 0.0036, 1.0, 0.0, "SMOOTHSTEP")
    ha_gleam = _map_range(nt, d_ha, 0.0000, 0.0012, 1.0, 0.0, "SMOOTHSTEP")

    # Directional flowing Damascus fold wave bands (TexWave BANDS, dist=6.5) + anisotropic jihada + sparkling nie glints
    w_dm = nt.nodes.new("ShaderNodeTexWave")
    w_dm.wave_type, w_dm.bands_direction, w_dm.wave_profile = "BANDS", "X", "SIN"
    w_dm.inputs["Scale"].default_value, w_dm.inputs["Distortion"].default_value = 18.0, 6.5
    w_dm.inputs["Detail"].default_value, w_dm.inputs["Detail Scale"].default_value = 6.0, 2.2
    nt.links.new(_obj_vec(nt, katana_root, (14.0, 14.0, 1.8)), w_dm.inputs["Vector"])
    jihada = _noise(nt, _obj_vec(nt, katana_root, (56.0, 56.0, 5.5)), 2.4, detail=11.0, rough=0.74, dist=1.35)
    damascus = _math(nt, "ADD", _math(nt, "MULTIPLY", w_dm.outputs["Fac"], 0.62), _math(nt, "MULTIPLY", jihada, 0.38), True)
    nie_spark = _noise(nt, vec, 1150.0, detail=9.0, rough=0.78)
    nie_glint = _map_range(nt, nie_spark, 0.56, 0.86, 0.0, 1.0, "SMOOTHSTEP")

    v_st = nt.nodes.new("ShaderNodeValue")
    v_st.name = v_st.label = "SteelRimStrength"
    v_st.outputs[0].default_value = 0.0

    # Deep folded Damascus `ji` (0.08..0.34) vs crystalline `yakiba` + razor `ha`
    # V7 f=725: non-emissive dark-contrasted metallic steel yakiba (Met 0.95, Rough 0.22..0.28) + twin razor-crisp cobalt-cyan contour ribbons ONLY!
    delta_crisp = _math(nt, "ADD", delta_raw, _map_range(nt, n_mist, 0.0, 1.0, -0.00028, 0.00028))
    nioi_thin = _map_range(nt, _math(nt, "ABSOLUTE", delta_crisp), 0.00022, 0.00096, 1.0, 0.0, "SMOOTHSTEP")
    ha_thin = _map_range(nt, d_ha, 0.00045, 0.00148, 1.0, 0.0, "SMOOTHSTEP")
    contour_mask = _math(nt, "MAXIMUM", nioi_thin, ha_thin, True)

    v_st_hamon = _math(nt, "MULTIPLY", hamon_mask, v_st.outputs[0], True)
    v_st_contour = _math(nt, "MULTIPLY", contour_mask, v_st.outputs[0], True)
    ji_col = _mix(nt, "RGBA", damascus, (0.08, 0.095, 0.12, 1.0), (0.34, 0.37, 0.42, 1.0))
    ha_col = _mix(nt, "RGBA", nie_spark, (0.64, 0.68, 0.74, 1.0), (0.90, 0.93, 0.98, 1.0))
    base_mix = _mix(nt, "RGBA", hamon_mask, ji_col, ha_col)
    nioi_mix = _mix(nt, "RGBA", _math(nt, "MULTIPLY", nioi_band, 0.72, True), base_mix, (0.94, 0.96, 1.00, 1.0))
    steel_col = _mix(nt, "RGBA", ha_gleam, nioi_mix, (0.97, 0.98, 1.00, 1.0))
    yakiba_b2 = _mix(nt, "RGBA", nie_spark, (0.16, 0.19, 0.24, 1.0), (0.28, 0.31, 0.37, 1.0))
    col_b2 = _mix(nt, "RGBA", v_st_hamon, steel_col, yakiba_b2)
    nt.links.new(_mix(nt, "RGBA", v_st_contour, col_b2, (0.008, 0.025, 0.085, 1.0)), bsdf.inputs["Base Color"])

    nt.links.new(_mix(nt, "FLOAT", v_st_hamon, 0.99, 0.95), bsdf.inputs["Metallic"])
    ji_r = _map_range(nt, damascus, 0.15, 0.85, 0.045, 0.150)
    ha_r_base = _map_range(nt, nie_spark, 0.15, 0.85, 0.120, 0.200)
    ha_r = _mix(nt, "FLOAT", nie_glint, ha_r_base, 0.048)
    ha_r_hi = _mix(nt, "FLOAT", nie_glint, _map_range(nt, nie_spark, 0.15, 0.85, 0.22, 0.28), 0.11)
    r_mix = _mix(nt, "FLOAT", hamon_mask, ji_r, ha_r)
    r_nioi = _mix(nt, "FLOAT", _math(nt, "MULTIPLY", nioi_band, 0.55, True), r_mix, 0.22)
    r_steel = _mix(nt, "FLOAT", ha_gleam, r_nioi, 0.025)
    nt.links.new(_mix(nt, "FLOAT", v_st_hamon, r_steel, ha_r_hi), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.68

    bump_h = _mix(nt, "FLOAT", hamon_mask, _math(nt, "MULTIPLY", damascus, 0.46), _math(nt, "ADD", _math(nt, "MULTIPLY", nie_spark, 0.70), _math(nt, "MULTIPLY", nie_glint, 0.30), True))
    _add_bump(nt, bump_h, bsdf, 0.20, 0.00012)

    v_zp = nt.nodes.new("ShaderNodeValue")
    v_zp.name = v_zp.label = "ZPulsePhase"
    v_zp.outputs[0].default_value = 0.0
    z_wave = _math(nt, "SINE", _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", sep.outputs["Z"], 42.0), v_zp.outputs[0]))
    z_pulse = _math(nt, "ADD", 0.95, _math(nt, "MULTIPLY", z_wave, 0.05))

    contour_val = _map_range(nt, nie_spark, 0.15, 0.85, 0.92, 1.00)
    em_gain = nt.nodes.new("ShaderNodeMath")
    em_gain.name = em_gain.label = "HamonPeakEmissionGain"
    em_gain.operation = "MULTIPLY"
    nt.links.new(contour_val, em_gain.inputs[0])
    em_gain.inputs[1].default_value = 3.50
    zone_all = _math(nt, "MULTIPLY", contour_mask, em_gain.outputs["Value"])
    em_str = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", zone_all, z_pulse), v_st.outputs[0])
    bsdf.inputs["Emission Color"].default_value = (0.000, 0.26, 1.00, 1.0)
    nt.links.new(em_str, bsdf.inputs["Emission Strength"])

    st_kf = tuple((fr, C.steel_rim_intensity(fr)) for fr in (1, 655, 672, 696, 725, 756, 778, C.TOTAL_FRAMES))
    _keyframe_val(mat, "SteelRimStrength", st_kf)
    _keyframe_val(mat, "ZPulsePhase", ((655, 0.0), (725, 6.28), (778, 12.56)))
    return mat


def _build_katana_fittings(katana_root: Any) -> dict[str, Any]:
    """Mirror shinogi-ji spine, brushed brass habaki, blackened forged iron tsuba, charcoal-indigo silk tsuka-ito & ivory rayskin."""
    out: dict[str, Any] = {}
    # 1. Liquid mirror-polished shinogi-ji & mune spine (sweeps Beat 3 studio specular cards cleanly!)
    m_sp, nt, bsdf, _ = _new_mat("Mat_Katana_SpineMirror")
    grain = _noise(nt, _obj_vec(nt, katana_root, (85.0, 85.0, 4.5)), 2.5, detail=6.0)
    nt.links.new(_mix(nt, "RGBA", grain, (0.18, 0.21, 0.26, 1.0), (0.48, 0.52, 0.58, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.995
    nt.links.new(_map_range(nt, grain, 0.2, 0.8, 0.032, 0.062), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.70
    out["katana_spine_mirror"] = m_sp

    # 2. Brushed warm Japanese brass habaki collar & low-profile menuki
    maps_b = _fetch_pbr((("acg", "Metal047A", "2K-JPG"), ("acg", "Metal032", "2K-JPG")))
    if maps_b:
        m_br = cc0_assets.build_pbr_material(
            "Mat_Brass_Habaki", maps_b, scale=12.0, box_projection=True, box_blend=0.25,
            normal_strength=0.35, roughness_mult=0.70, tint_rgba=(0.82, 0.60, 0.20, 1.0), coord_object=katana_root,
        )
        nt, bsdf = m_br.node_tree, next(n for n in m_br.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        m_br, nt, bsdf, _ = _new_mat("Mat_Brass_Habaki")
        bsdf.inputs["Base Color"].default_value = (0.80, 0.58, 0.20, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    yasu = _noise(nt, _obj_vec(nt, katana_root, (180.0, 180.0, 12.0)), 1.6, detail=5.0)
    _add_bump(nt, yasu, bsdf, 0.22, 0.00014)
    out["brass_habaki"] = m_br

    # 3. Blackened forged iron tsuba guard & fuchi/kashira (P2-1: tint 0.055/0.052/0.058, Metallic=0.92, low speckle contrast)
    maps_i = _fetch_pbr((("acg", "Metal046B", "2K-JPG"), ("acg", "Metal009", "2K-JPG")))
    if maps_i:
        m_ir = cc0_assets.build_pbr_material(
            "Mat_Iron_Tsuba", maps_i, scale=9.0, box_projection=True, box_blend=0.25,
            normal_strength=0.38, roughness_mult=0.82, tint_rgba=(0.055, 0.052, 0.058, 1.0), coord_object=katana_root,
        )
        nt, bsdf = m_ir.node_tree, next(n for n in m_ir.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if bsdf.inputs["Base Color"].is_linked:
            src_ir = bsdf.inputs["Base Color"].links[0].from_socket
            nt.links.remove(bsdf.inputs["Base Color"].links[0])
            nt.links.new(_mix(nt, "RGBA", 0.35, src_ir, (0.055, 0.052, 0.058, 1.0)), bsdf.inputs["Base Color"])
    else:
        m_ir, nt, bsdf, _ = _new_mat("Mat_Iron_Tsuba")
        bsdf.inputs["Base Color"].default_value = (0.055, 0.052, 0.058, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.92
    _add_pointiness_wear(nt, bsdf, katana_root, (0.14, 0.12, 0.10, 1.0), strength=0.16)
    out["iron_tsuba"] = m_ir

    # 4. Deep charcoal-indigo woven silk tsuka-ito cord wrap (P0-4: explicit Mix RGBA MULTIPLY fac=1.0 by 0.022/0.028/0.048 + Sheen 0.15 navy!)
    maps_s = _fetch_pbr((("acg", "Fabric026", "2K-JPG"), ("acg", "Fabric031", "2K-JPG"), ("ph", "rough_linen", "2k")))
    if maps_s:
        m_sk = cc0_assets.build_pbr_material(
            "Mat_Silk_TsukaIto", maps_s, scale=26.0, box_projection=True, box_blend=0.25,
            normal_strength=0.85, roughness_mult=1.15, tint_rgba=None, coord_object=katana_root,
        )
        nt_s = m_sk.node_tree
        bsdf = next(n for n in nt_s.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        m_sk, nt_s, bsdf, _ = _new_mat("Mat_Silk_TsukaIto")
        bsdf.inputs["Base Color"].default_value = (0.78, 0.80, 0.84, 1.0)
    mul_sk = nt_s.nodes.new("ShaderNodeMix")
    mul_sk.name = mul_sk.label = "Silk_CharcoalIndigo_Multiply"
    mul_sk.data_type, mul_sk.blend_type, mul_sk.clamp_factor = "RGBA", "MULTIPLY", True
    mul_sk.inputs[0].default_value = 1.0
    mul_sk.inputs[7].default_value = (0.022, 0.028, 0.048, 1.0)
    if bsdf.inputs["Base Color"].is_linked:
        src_sk = bsdf.inputs["Base Color"].links[0].from_socket
        nt_s.links.remove(bsdf.inputs["Base Color"].links[0])
        nt_s.links.new(src_sk, mul_sk.inputs[6])
    else:
        mul_sk.inputs[6].default_value = tuple(bsdf.inputs["Base Color"].default_value)
    nt_s.links.new(mul_sk.outputs[2], bsdf.inputs["Base Color"])
    if bsdf.inputs["Roughness"].is_linked:
        nt_s.links.remove(bsdf.inputs["Roughness"].links[0])
    bsdf.inputs["Roughness"].default_value = 0.84
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.20
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.15
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (0.06, 0.08, 0.14, 1.0)
    out["silk_tsuka_ito"] = m_sk

    # 5. Pebbled warm ivory `samegawa` rayskin diamonds peeking cleanly beneath charcoal-indigo silk braids
    m_rg, nt, bsdf, _ = _new_mat("Mat_Samegawa_Rayskin")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 560.0
    nt.links.new(_obj_vec(nt, katana_root), vor.inputs["Vector"])
    nt.links.new(_mix(nt, "RGBA", vor.outputs["Distance"], (0.62, 0.57, 0.48, 1.0), (0.20, 0.18, 0.15, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.46
    _add_bump(nt, vor.outputs["Distance"], bsdf, 0.68, 0.00048)
    out["samegawa_rayskin"] = m_rg
    return out


def _build_vise_and_dojo_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Lifted CNC dark-steel vise, neutral silver GOYAL S MO, visible Shou-Sugi-Ban cedar, walnut bench, 2700K Shoji & Specular Cards."""
    out: dict[str, Any] = {}
    # 1. Sleek CNC dark-steel precision vise (lifted albedo 0.11..0.14 + crisp chamfer highlights)
    maps_v = _fetch_pbr((("acg", "Metal009", "2K-JPG"), ("acg", "Metal046B", "2K-JPG")))
    if maps_v:
        m_v = cc0_assets.build_pbr_material(
            "Mat_Vise_DarkSteel", maps_v, scale=5.5, box_projection=True, box_blend=0.25,
            normal_strength=0.45, roughness_mult=0.86, tint_rgba=(0.125, 0.135, 0.155, 1.0), coord_object=local_roots["vise"],
        )
        nt, bsdf = m_v.node_tree, next(n for n in m_v.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        m_v, nt, bsdf, _ = _new_mat("Mat_Vise_DarkSteel")
        bsdf.inputs["Base Color"].default_value = (0.11, 0.12, 0.14, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.88
    _add_pointiness_wear(nt, bsdf, local_roots["vise"], (0.30, 0.33, 0.38, 1.0), strength=0.34)
    out["vise_steel"] = m_v

    # 2. Laser-etched neutral brushed silver GOYAL S MO (EXACTLY Emission=0!)
    m_br, nt, bsdf, _ = _new_mat("Mat_Brand_LaserSilver")
    n_ls = _noise(nt, _obj_vec(nt, local_roots["vise"], (140.0, 22.0, 22.0)), 2.0, detail=5.0)
    nt.links.new(_mix(nt, "RGBA", n_ls, (0.50, 0.52, 0.56, 1.0), (0.64, 0.66, 0.70, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.90
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Emission Strength"].default_value = 0.0
    out["brand_laser_silver"] = m_br

    # 3. Shou-Sugi-Ban charred cedar slats (P1-1: lifted warm grain 0.092/0.072/0.056 so left margin > sRGB 12!)
    maps_c = _fetch_pbr((("ph", "wood_planks_grey", "2k"), ("acg", "Wood051", "2K-JPG")))
    if maps_c:
        m_cd = cc0_assets.build_pbr_material(
            "Mat_Dojo_ShouSugiBan", maps_c, scale=2.2, box_projection=True, box_blend=0.25,
            normal_strength=0.85, roughness_mult=0.92, tint_rgba=(0.092, 0.072, 0.056, 1.0), coord_object=local_roots["bench"],
        )
        bsdf = next(n for n in m_cd.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        m_cd, _, bsdf, _ = _new_mat("Mat_Dojo_ShouSugiBan")
        bsdf.inputs["Base Color"].default_value = (0.090, 0.070, 0.054, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.54
    out["dojo_charred_cedar"] = m_cd

    # 4. Rich oiled dark walnut/cedar ballistic workbench
    maps_w = _fetch_pbr((("acg", "Wood051", "2K-JPG"), ("ph", "wood_table_001", "2k")))
    if maps_w:
        m_wb = cc0_assets.build_pbr_material(
            "Mat_Dojo_WalnutBench", maps_w, scale=1.8, box_projection=True, box_blend=0.25,
            normal_strength=0.55, roughness_mult=0.85, tint_rgba=(0.095, 0.056, 0.032, 1.0), coord_object=local_roots["bench"],
        )
        bsdf = next(n for n in m_wb.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    else:
        m_wb, _, bsdf, _ = _new_mat("Mat_Dojo_WalnutBench")
        bsdf.inputs["Base Color"].default_value = (0.068, 0.042, 0.024, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.16
        bsdf.inputs["Coat Roughness"].default_value = 0.32
    out["walnut_bench"] = m_wb

    # 5. Balanced 2700K Shoji lantern paper screen (emission 1.28 with warm lantern vignette falloff!)
    m_sh, nt, bsdf, _ = _new_mat("Mat_Shoji_LanternPaper")
    vec_sh = _obj_vec(nt, local_roots["bench"])
    sep_sh = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec_sh, sep_sh.inputs["Vector"])
    n_fib = _noise(nt, vec_sh, 28.0, detail=7.0, rough=0.72)
    z_dist = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep_sh.outputs["Z"], 0.72))
    vig = _map_range(nt, z_dist, 0.08, 0.86, 1.0, 0.42, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", n_fib, (0.92, 0.62, 0.28, 1.0), (1.00, 0.74, 0.40, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.84
    em_col = _mix(nt, "RGBA", vig, (0.68, 0.30, 0.08, 1.0), (1.00, 0.56, 0.20, 1.0))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(_math(nt, "MULTIPLY", vig, 1.28), bsdf.inputs["Emission Strength"])
    out["shoji_paper_glow"] = m_sh

    # 6. Feathered radial-gradient studio specular softbox cards (general + high-contrast Beat 3 steel sweep card)
    for key, mname, col_rgba, peak_s in (
        ("studio_spec_card", "Mat_Studio_SpecCard", (0.94, 0.97, 1.00, 1.0), 5.4),
        ("studio_spec_card_b3", "Mat_Studio_SpecCard_Beat3", (0.96, 0.98, 1.00, 1.0), 8.2),
    ):
        m_sc, nt, _, o_sc = _new_mat(mname, principled=False)
        uv = nt.nodes.new("ShaderNodeUVMap")
        vm_sub = nt.nodes.new("ShaderNodeVectorMath")
        vm_sub.operation = "SUBTRACT"
        vm_sub.inputs[1].default_value = (0.5, 0.5, 0.0)
        nt.links.new(uv.outputs["UV"], vm_sub.inputs[0])
        vm_len = nt.nodes.new("ShaderNodeVectorMath")
        vm_len.operation = "LENGTH"
        nt.links.new(vm_sub.outputs["Vector"], vm_len.inputs[0])
        rad_soft = _math(nt, "POWER", _map_range(nt, vm_len.outputs["Value"], 0.04, 0.49, 1.0, 0.0, "SMOOTHSTEP"), 2.0, True)
        em_sc = nt.nodes.new("ShaderNodeEmission")
        em_sc.inputs["Color"].default_value = col_rgba
        nt.links.new(_math(nt, "MULTIPLY", rad_soft, peak_s), em_sc.inputs["Strength"])
        tr_sc, mx_sc = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(rad_soft, mx_sc.inputs["Fac"])
        nt.links.new(tr_sc.outputs["BSDF"], mx_sc.inputs[1])
        nt.links.new(em_sc.outputs["Emission"], mx_sc.inputs[2])
        _shadow_bypass(nt, mx_sc.outputs["Shader"], o_sc)
        out[key] = m_sc

    # 7. Matte dark dojo slate floor
    m_fl, _, bsdf, _ = _new_mat("Mat_Dojo_SlateFloor")
    bsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.026, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.68
    out["dojo_floor"] = m_fl
    return out


def build_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full S3-03 V2 katana metallurgy, specular cards, fittings, vise, dojo wood & bullet/VFX materials."""
    mats: dict[str, Any] = {"katana_steel_hamon": _build_katana_hamon_steel(local_roots["katana"])}
    mats.update(_build_katana_fittings(local_roots["katana"]))
    mats.update(_build_vise_and_dojo_materials(local_roots))
    mats.update(KMV.build_vfx_and_bullet_materials(local_roots))
    return mats
