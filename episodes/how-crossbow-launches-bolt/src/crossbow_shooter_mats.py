"""crossbow_shooter_mats.py — Photoreal AgX Skin, Eyes, Brows & 2K Tactical Wardrobe PBR (<= 220 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import crossbow_mat_vfx as MV
from crossbow_shooter_tailor import (
    enforce_jacket_over_jeans_clearance, mask_and_shrink_covered_body, tailor_jacket_and_cutaway_mask, tailor_jeans_under_jacket,
)

_MHCLO_DIR = Path(__file__).resolve().parents[1] / "assets" / "mhclo"


def _set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v


def _fetch_first_pbr(candidates: tuple[tuple[str, str], ...]) -> dict[str, Path]:
    for src, aid in candidates:
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception: continue  # noqa: BLE001
    return {}


def _build_real_fabric_pbr(
    name: str, candidates: tuple[tuple[str, str], ...], scale: float,
    tint: tuple[float, float, float, float], r_lo: float, r_hi: float,
    sheen: float = 0.40, norm_s: float = 1.15, spec: float = 0.22, ao_dark: float = 0.35,
    desat: float = 1.0, box_proj: bool = False,
) -> Any:
    """Build real 2K UV/box-mapped tactical textile/leather PBR with tangent NormalMap & crevice AO."""
    maps = _fetch_first_pbr(candidates)
    if maps:
        mat = cc0.build_pbr_material(name, maps, scale=scale, box_projection=box_proj, box_blend=0.25, normal_strength=norm_s, tint_rgba=tint)
    else:
        mat, _, bsdf, _ = MV.new_mat(name, principled=True); bsdf.inputs["Base Color"].default_value = tint
    nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if bsdf.inputs["Roughness"].is_linked:
        s = bsdf.inputs["Roughness"].links[0].from_socket; nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.map_range(nt, s, 0.10, 0.90, r_lo, r_hi), bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = 0.5 * (r_lo + r_hi)
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
        if desat < 0.99:
            hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = float(desat)
            nt.links.new(src, hsv.inputs["Color"]); src = hsv.outputs["Color"]
        if ao_dark > 0.0:
            ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.065
            ao_f = MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, ao_dark, 1.0, "SMOOTHSTEP")
            src = MV.mix_n(nt, "RGBA", 1.0, tint, (1.0, 1.0, 1.0, 1.0), a_sock=src, b_sock=ao_f, blend="MULTIPLY")
        nt.links.new(src, bc)
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", spec), ("Coat Weight", 0.0),
                     ("Sheen Weight", sheen), ("Sheen Roughness", 0.68), ("Sheen Tint", (0.14, 0.14, 0.14, 1.0))))
    return mat


def build_garment_mats() -> dict[str, Any]:
    """Build matte hair (LOCKED), olive-khaki canvas jacket (0780 albedo LOCKED), matte gloves & woven indigo denim."""
    # 1. Hair: LOCKED ultra-matte espresso (IOR 1.15, Rough 0.96-0.99, Spec 0.035, directional strand bump)
    hair, nt, out = MV.new_mat("Mat_Shooter_ShortHair")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_p = _MHCLO_DIR / "hair_short04" / "short04_diffuse.png"
    n_str = MV.noise(nt, MV.obj_vec(nt, None, (180.0, 180.0, 28.0)), 1.0, detail=7.0, rough=0.68).outputs["Fac"]
    n_hi = MV.noise(nt, MV.obj_vec(nt, None), 450.0, detail=6.0, rough=0.65).outputs["Fac"]
    n_brk = MV.noise(nt, MV.obj_vec(nt, None), 26.0, detail=5.0, rough=0.62).outputs["Fac"]
    hair_h = MV.mix_n(nt, "FLOAT", 0.38, 0.5, 0.5, a_sock=n_str, b_sock=n_hi)
    val_f = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=hair_h, b_sock=n_brk)
    if tex_p.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(str(tex_p), check_existing=True)
        sep_c = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tex.outputs["Color"], sep_c.inputs["Color"])
        val_f = MV.mix_n(nt, "FLOAT", 0.65, 0.5, 0.5, a_sock=sep_c.outputs["Red"], b_sock=val_f)
        nt.links.new(MV.map_range(nt, tex.outputs["Alpha"], 0.08, 0.45, 0.0, 1.0, "SMOOTHSTEP"), bsdf.inputs["Alpha"])
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, val_f, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.009, 0.005, 0.003, 1.0), (0.018, 0.011, 0.007, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, hair_h, 0.15, 0.85, 0.96, 0.99), bsdf.inputs["Roughness"])
    MV.add_bump(nt, hair_h, bsdf, 0.35, 0.0020)
    _set_bsdf(bsdf, (("Metallic", 0.0), ("Anisotropic", 0.0), ("IOR", 1.15), ("Specular IOR Level", 0.035),
                     ("Specular Tint", (0.02, 0.012, 0.008, 1.0)), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)

    # 2. Tactical Olive-Khaki Twill Field Jacket (0780 albedo 100% LOCKED + crisp medium-scale cotton canvas bump for 0096!)
    jacket = _build_real_fabric_pbr(
        "Mat_Shooter_TacticalJacket",
        (("ambientcg", "Fabric031"), ("polyhaven", "hessian_230"), ("polyhaven", "rough_linen")),
        scale=6.4, tint=(0.30, 0.32, 0.155, 1.0), r_lo=0.86, r_hi=0.94, sheen=0.06, norm_s=1.40, spec=0.12, ao_dark=0.46, box_proj=True,
    )
    nt_j, bsdf_j = jacket.node_tree, next(n for n in jacket.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf(bsdf_j, (("IOR", 1.32), ("Sheen Tint", (0.042, 0.044, 0.024, 1.0)), ("Sheen Roughness", 0.82)))
    jv = MV.obj_vec(nt_j, None)
    sep_j = nt_j.nodes.new("ShaderNodeSeparateXYZ"); nt_j.links.new(jv, sep_j.inputs["Vector"])
    col_eq = MV.map_range(nt_j, sep_j.outputs["Z"], 1.42, 1.50, 1.0, 0.78, "SMOOTHSTEP")
    cuff_eq = MV.map_range(nt_j, sep_j.outputs["X"], 0.34, 0.56, 1.0, 0.70, "SMOOTHSTEP")
    slub = MV.math_n(nt_j, "MULTIPLY", MV.math_n(nt_j, "MULTIPLY", MV.map_range(nt_j, MV.noise(nt_j, jv, 18.0, detail=6.0, rough=0.66).outputs["Fac"], 0.2, 0.8, 0.88, 1.14), col_eq), cuff_eq)
    if bsdf_j.inputs["Base Color"].is_linked:
        jc_src = bsdf_j.inputs["Base Color"].links[0].from_socket; nt_j.links.remove(bsdf_j.inputs["Base Color"].links[0])
        nt_j.links.new(MV.mix_n(nt_j, "RGBA", 1.0, (1, 1, 1, 1), (1, 1, 1, 1), a_sock=jc_src, b_sock=slub, blend="MULTIPLY"), bsdf_j.inputs["Base Color"])
    # Crisp medium-scale cotton canvas cross-weave bump (reads at 0096 distance without touching 0780 albedo!)
    cw_x = nt_j.nodes.new("ShaderNodeTexWave"); cw_x.wave_type, cw_x.bands_direction, cw_x.inputs["Scale"].default_value, cw_x.inputs["Distortion"].default_value = "BANDS", "X", 42.0, 0.65
    cw_z = nt_j.nodes.new("ShaderNodeTexWave"); cw_z.wave_type, cw_z.bands_direction, cw_z.inputs["Scale"].default_value, cw_z.inputs["Distortion"].default_value = "BANDS", "Z", 42.0, 0.65
    nt_j.links.new(jv, cw_x.inputs["Vector"]); nt_j.links.new(jv, cw_z.inputs["Vector"])
    canvas_med = MV.mix_n(nt_j, "FLOAT", 0.50, 0.5, 0.5, a_sock=cw_x.outputs["Fac"], b_sock=cw_z.outputs["Fac"])
    weave_hi = MV.mix_n(nt_j, "FLOAT", 0.45, 0.5, 0.5, a_sock=MV.noise(nt_j, jv, 220.0, detail=6.0, rough=0.66).outputs["Fac"], b_sock=MV.noise(nt_j, jv, 68.0, detail=5.0, rough=0.64).outputs["Fac"])
    weave = MV.mix_n(nt_j, "FLOAT", 0.48, 0.5, 0.5, a_sock=weave_hi, b_sock=canvas_med)
    prev_nj = bsdf_j.inputs["Normal"].links[0].from_socket if bsdf_j.inputs["Normal"].is_linked else None
    MV.add_bump(nt_j, weave, bsdf_j, 0.56, 0.00135, normal_in=prev_nj)

    # 3. Matte Charcoal 2K Tactical Gloves (LOCKED: linear 0.026..0.030, Rough 0.86-0.92, Spec 0.14, IOR 1.20)
    gloves = _build_real_fabric_pbr(
        "Mat_Shooter_TacticalGloves",
        (("ambientcg", "Leather027"), ("ambientcg", "Leather034D"), ("ambientcg", "Fabric031")),
        scale=10.0, tint=(1.0, 1.0, 1.0, 1.0), r_lo=0.86, r_hi=0.92, sheen=0.04, norm_s=1.55, spec=0.14, ao_dark=0.42, desat=0.12,
    )
    nt_g, bsdf_g = gloves.node_tree, next(n for n in gloves.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf(bsdf_g, (("IOR", 1.20), ("Specular IOR Level", 0.14), ("Specular Tint", (0.18, 0.19, 0.21, 1.0)),
                       ("Coat Weight", 0.0), ("Sheen Weight", 0.04), ("Sheen Tint", (0.02, 0.02, 0.025, 1.0)), ("Sheen Roughness", 0.84)))
    if bsdf_g.inputs["Base Color"].is_linked:
        g_src = bsdf_g.inputs["Base Color"].links[0].from_socket; nt_g.links.remove(bsdf_g.inputs["Base Color"].links[0])
        g_bw = nt_g.nodes.new("ShaderNodeRGBToBW"); nt_g.links.new(g_src, g_bw.inputs["Color"])
        g_mod = MV.map_range(nt_g, g_bw.outputs["Val"], 0.008, 0.095, 0.78, 1.20, "SMOOTHSTEP")
        nt_g.links.new(MV.mix_n(nt_g, "RGBA", 1.0, (0.026, 0.027, 0.030, 1.0), (1, 1, 1, 1), b_sock=g_mod, blend="MULTIPLY"), bsdf_g.inputs["Base Color"])
    prev_ng = bsdf_g.inputs["Normal"].links[0].from_socket if bsdf_g.inputs["Normal"].is_linked else None
    gv = MV.obj_vec(nt_g, None)
    vn_g = nt_g.nodes.new("ShaderNodeTexVoronoi"); vn_g.feature, vn_g.inputs["Scale"].default_value = "SMOOTH_F1", 520.0
    nt_g.links.new(gv, vn_g.inputs["Vector"])
    gr_g = MV.noise(nt_g, gv, 280.0, detail=6.0, rough=0.64).outputs["Fac"]
    knuck = nt_g.nodes.new("ShaderNodeTexWave"); knuck.wave_type, knuck.bands_direction, knuck.inputs["Scale"].default_value = "BANDS", "X", 34.0
    knuck.inputs["Distortion"].default_value = 1.2; nt_g.links.new(gv, knuck.inputs["Vector"])
    g_h = MV.mix_n(nt_g, "FLOAT", 0.30, 0.5, 0.5, a_sock=MV.mix_n(nt_g, "FLOAT", 0.55, 0.5, 0.5, a_sock=vn_g.outputs["Distance"], b_sock=gr_g), b_sock=knuck.outputs["Fac"])
    MV.add_bump(nt_g, g_h, bsdf_g, 0.80, 0.00125, normal_in=prev_ng)

    # 4. Raw Dark Charcoal-Indigo 14oz Denim (ZERO outseam stripe, scale=6.5, Norm=2.4, warp-slub, trail-dust fade, <=1.2mm hem hairline)
    jeans = _build_real_fabric_pbr(
        "Mat_Shooter_TacticalJeans",
        (("polyhaven", "denim_fabric_06"), ("ambientcg", "Fabric030"), ("ambientcg", "Fabric031")),
        scale=6.5, tint=(1.0, 1.0, 1.0, 1.0), r_lo=0.80, r_hi=0.92, sheen=0.09, norm_s=2.4, spec=0.24, ao_dark=0.0, box_proj=False,
    )
    nt_jn, bsdf_jn = jeans.node_tree, next(n for n in jeans.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    _set_bsdf(bsdf_jn, (("IOR", 1.34), ("Specular IOR Level", 0.24), ("Sheen Weight", 0.09),
                        ("Sheen Tint", (0.06, 0.09, 0.16, 1.0)), ("Sheen Roughness", 0.78)))
    jnv = MV.obj_vec(nt_jn, None)
    sep_jn = nt_jn.nodes.new("ShaderNodeSeparateXYZ"); nt_jn.links.new(jnv, sep_jn.inputs["Vector"])
    ax_jn = MV.math_n(nt_jn, "ABSOLUTE", sep_jn.outputs["X"])
    # Raw dark charcoal-indigo: AO crevice (0.004,0.006,0.013), midtone (0.0075,0.013,0.025), worn thigh/knee (0.016,0.026,0.048)
    wash_n = MV.map_range(nt_jn, MV.noise(nt_jn, jnv, 4.6, detail=5.0, rough=0.62).outputs["Fac"], 0.22, 0.78, 0.15, 0.85, "SMOOTHSTEP")
    z_fade = MV.math_n(nt_jn, "MULTIPLY", MV.map_range(nt_jn, sep_jn.outputs["Z"], 0.43, 0.50, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt_jn, sep_jn.outputs["Z"], 0.66, 0.74, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    y_front = MV.map_range(nt_jn, sep_jn.outputs["Y"], -0.09, 0.01, 1.0, 0.0, "SMOOTHSTEP")
    x_leg = MV.math_n(nt_jn, "MULTIPLY", MV.map_range(nt_jn, ax_jn, 0.07, 0.12, 0.0, 1.0, "SMOOTHSTEP"),
                      MV.map_range(nt_jn, ax_jn, 0.20, 0.26, 1.0, 0.15, "SMOOTHSTEP"), clamp=True)
    wear_f = MV.math_n(nt_jn, "MULTIPLY", MV.math_n(nt_jn, "MULTIPLY", MV.math_n(nt_jn, "MULTIPLY", z_fade, y_front, clamp=True), x_leg, clamp=True),
                       MV.map_range(nt_jn, MV.noise(nt_jn, jnv, 5.4, detail=4.5, rough=0.60).outputs["Fac"], 0.30, 0.82, 0.08, 0.46, "SMOOTHSTEP"), clamp=True)
    indigo_m = MV.mix_n(nt_jn, "RGBA", wash_n, (0.0055, 0.0095, 0.019, 1.0), (0.0075, 0.013, 0.025, 1.0))
    indigo_w = MV.mix_n(nt_jn, "RGBA", wear_f, (0.0075, 0.013, 0.025, 1.0), (0.016, 0.026, 0.048, 1.0), a_sock=indigo_m)
    # Crisp vertical warp-slub grain (Scale=(140,140,22), ZERO horizontal stripes) in albedo & roughness (0.80-0.92)
    slub_raw = MV.noise(nt_jn, MV.obj_vec(nt_jn, None, (140.0, 140.0, 22.0)), 1.0, detail=6.5, rough=0.72).outputs["Fac"]
    slub_mul = MV.map_range(nt_jn, slub_raw, 0.24, 0.78, 0.80, 1.24, "SMOOTHSTEP")
    slub_hi = MV.map_range(nt_jn, slub_raw, 0.64, 0.84, 0.0, 0.18, "SMOOTHSTEP")
    indigo_sm = MV.mix_n(nt_jn, "RGBA", 1.0, (0.0075, 0.013, 0.025, 1.0), (1, 1, 1, 1), a_sock=indigo_w, b_sock=slub_mul, blend="MULTIPLY")
    indigo_sl = MV.mix_n(nt_jn, "RGBA", slub_hi, (0.0075, 0.013, 0.025, 1.0), (0.022, 0.034, 0.058, 1.0), a_sock=indigo_sm)
    # 12% earthy forest trail-dust grime fade across bottom 8cm (Z=0.136..0.216m) above combat boots
    dust_z = MV.map_range(nt_jn, sep_jn.outputs["Z"], 0.136, 0.216, 1.0, 0.0, "SMOOTHSTEP")
    dust_n = MV.map_range(nt_jn, MV.noise(nt_jn, jnv, 18.0, detail=5.0, rough=0.68).outputs["Fac"], 0.26, 0.78, 0.35, 1.0, "SMOOTHSTEP")
    dust_f = MV.math_n(nt_jn, "MULTIPLY", MV.math_n(nt_jn, "MULTIPLY", dust_z, dust_n, clamp=True), v1=0.12, clamp=True)
    if bsdf_jn.inputs["Roughness"].is_linked:
        rn_node = bsdf_jn.inputs["Roughness"].links[0].from_node
        if rn_node.type == "MAP_RANGE":
            rn_node.inputs["From Min"].default_value, rn_node.inputs["From Max"].default_value = 0.71, 0.88
            rn_node.inputs["To Min"].default_value, rn_node.inputs["To Max"].default_value = 0.80, 0.90
        r_src = bsdf_jn.inputs["Roughness"].links[0].from_socket; nt_jn.links.remove(bsdf_jn.inputs["Roughness"].links[0])
        r_slub = MV.mix_n(nt_jn, "FLOAT", slub_hi, 0.84, 0.92, a_sock=r_src)
        nt_jn.links.new(MV.mix_n(nt_jn, "FLOAT", dust_f, 0.86, 0.95, a_sock=r_slub), bsdf_jn.inputs["Roughness"])
    # Real 2K twill luminance detail + tight crevice AO to (0.004,0.006,0.013) + 1.8cm hem trough shadow
    hem_sh = MV.mix_n(nt_jn, "FLOAT", MV.map_range(nt_jn, MV.math_n(nt_jn, "ABSOLUTE", MV.math_n(nt_jn, "SUBTRACT", sep_jn.outputs["Z"], v1=0.1540)), 0.0008, 0.0042, 1.0, 0.0, "SMOOTHSTEP"),
                      1.0, 0.58)
    ao_jn = nt_jn.nodes.new("ShaderNodeAmbientOcclusion")
    ao_jn.samples, ao_jn.only_local, ao_jn.inputs["Distance"].default_value = 16, False, 0.048
    ao_fac = MV.map_range(nt_jn, ao_jn.outputs["AO"], 0.20, 0.94, 0.0, 1.0, "SMOOTHSTEP")
    if bsdf_jn.inputs["Base Color"].is_linked:
        jn_src = bsdf_jn.inputs["Base Color"].links[0].from_socket; nt_jn.links.remove(bsdf_jn.inputs["Base Color"].links[0])
        jn_bw = nt_jn.nodes.new("ShaderNodeRGBToBW"); nt_jn.links.new(jn_src, jn_bw.inputs["Color"])
        twill_v = MV.map_range(nt_jn, jn_bw.outputs["Val"], 0.007, 0.028, 0.68, 1.32)
        col_tw = MV.mix_n(nt_jn, "RGBA", 1.0, (0.0075, 0.013, 0.025, 1.0), (1, 1, 1, 1), a_sock=indigo_sl, b_sock=twill_v, blend="MULTIPLY")
    else:
        col_tw = indigo_sl
    col_ao = MV.mix_n(nt_jn, "RGBA", ao_fac, (0.004, 0.006, 0.013, 1.0), (0.0075, 0.013, 0.025, 1.0), b_sock=col_tw)
    col_dn = MV.mix_n(nt_jn, "RGBA", 1.0, (0.004, 0.006, 0.013, 1.0), (1, 1, 1, 1), a_sock=col_ao, b_sock=hem_sh, blend="MULTIPLY")
    col_du = MV.mix_n(nt_jn, "RGBA", dust_f, (0.0075, 0.013, 0.025, 1.0), (0.055, 0.044, 0.032, 1.0), a_sock=col_dn)
    # ONLY a subtle muted bronze hairline #6E532B (0.156,0.087,0.024) <=1.2mm thin at 1.8cm hem trough (ZERO outseam stripe!)
    h1 = MV.map_range(nt_jn, MV.math_n(nt_jn, "ABSOLUTE", MV.math_n(nt_jn, "SUBTRACT", sep_jn.outputs["Z"], v1=0.1540)), 0.00025, 0.00060, 1.0, 0.0, "SMOOTHSTEP")
    hdash = MV.map_range(nt_jn, MV.noise(nt_jn, MV.obj_vec(nt_jn, None, (220.0, 220.0, 30.0)), 1.0, detail=3.0, rough=0.55).outputs["Fac"], 0.40, 0.62, 0.0, 0.68, "SMOOTHSTEP")
    hem_st = MV.math_n(nt_jn, "MULTIPLY", h1, hdash, clamp=True)
    st_col = MV.mix_n(nt_jn, "RGBA", 1.0, (0.156, 0.087, 0.024, 1.0), (1, 1, 1, 1), b_sock=MV.map_range(nt_jn, ao_jn.outputs["AO"], 0.18, 0.92, 0.55, 1.0, "SMOOTHSTEP"), blend="MULTIPLY")
    nt_jn.links.new(MV.mix_n(nt_jn, "RGBA", hem_st, (0.0075, 0.013, 0.025, 1.0), (0.156, 0.087, 0.024, 1.0), a_sock=col_du, b_sock=st_col), bsdf_jn.inputs["Base Color"])
    # Crisp 45deg twill + vertical warp-slub + hem stitch bump chained after 2K NormalMap (Strength=2.4, ZERO TEX_WAVE!)
    prev_njn = bsdf_jn.inputs["Normal"].links[0].from_socket if bsdf_jn.inputs["Normal"].is_linked else None
    mp_tw = nt_jn.nodes.new("ShaderNodeMapping")
    mp_tw.inputs["Rotation"].default_value, mp_tw.inputs["Scale"].default_value = (0.7854, 0.7854, 0.7854), (220.0, 220.0, 48.0)
    nt_jn.links.new(jnv, mp_tw.inputs["Vector"])
    tw_45 = MV.noise(nt_jn, mp_tw.outputs["Vector"], 1.0, detail=6.0, rough=0.68).outputs["Fac"]
    jn_bmp = MV.math_n(nt_jn, "ADD", MV.mix_n(nt_jn, "FLOAT", 0.45, 0.5, 0.5, a_sock=tw_45, b_sock=slub_raw), MV.math_n(nt_jn, "MULTIPLY", hem_st, v1=0.45))
    MV.add_bump(nt_jn, jn_bmp, bsdf_jn, 0.55, 0.0012, normal_in=prev_njn)
    return {"jacket": jacket, "jeans": jeans, "gloves": gloves, "hair": hair}


def _eye_radial_dn(nt: Any, cx: float, cz: float, r_ir: float, dual: bool) -> tuple[Any, Any, Any]:
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    xs = MV.math_n(nt, "ABSOLUTE", sep.outputs["X"]) if dual else sep.outputs["X"]
    dx, dz = MV.math_n(nt, "SUBTRACT", xs, v1=abs(cx) if dual else cx), MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], v1=cz)
    rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", dx, dx), MV.math_n(nt, "MULTIPLY", dz, dz)))
    return tc, sep, MV.math_n(nt, "DIVIDE", rad, v1=max(1e-4, r_ir))


def polish_eye_materials(eye_obj: Any) -> None:
    """Photoreal outdoor eyes: ZERO emission, pitch-black pupil, dark brown/hazel iris + limbal ring, muted sclera (0.52,0.48,0.44)."""
    eye_obj.visible_shadow = False
    for m in eye_obj.modifiers:
        if m.type == "MASK": m.show_render = m.show_viewport = False
    me = eye_obj.data if eye_obj.type == "MESH" else None
    s0 = [me.vertices[vi].co for p in me.polygons if p.material_index == 0 for vi in p.vertices] if (me and len(me.materials) >= 2) else []
    if me is not None and s0:
        dual = (min(p.x for p in s0) < -0.005 and max(p.x for p in s0) > 0.005)
        cl = [p for p in s0 if p.x > 0.0] if dual else s0
        cx, cz = 0.5 * (min(p.x for p in cl) + max(p.x for p in cl)), 0.5 * (min(p.z for p in cl) + max(p.z for p in cl))
        r_ir, cy_mid = max(0.006, 0.5 * (max(p.x for p in cl) - min(p.x for p in cl))), 0.5 * (min(v.co.y for v in me.vertices) + max(v.co.y for v in me.vertices))
        m_ir, nt, out = MV.new_mat(f"Mat_Shooter_EyeIris_{eye_obj.name}"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc, _, dn = _eye_radial_dn(nt, cx, cz, r_ir, dual)
        fib = MV.map_range(nt, MV.noise(nt, tc.outputs["Object"], 340.0, detail=6.0, rough=0.62).outputs["Fac"], 0.0, 1.0, -0.04, 0.04)
        d_mod = MV.math_n(nt, "ADD", dn, MV.math_n(nt, "MULTIPLY", fib, MV.map_range(nt, dn, 0.25, 0.30, 0.0, 1.0)), clamp=True)
        ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.24, (0.0, 0.0, 0.0, 1.0)
        cr.elements[1].position, cr.elements[1].color = 0.29, (0.058, 0.032, 0.014, 1.0)
        cr.elements.new(0.56).color, cr.elements.new(0.84).color = (0.040, 0.022, 0.010, 1.0), (0.005, 0.003, 0.002, 1.0)
        nt.links.new(d_mod, ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        _set_bsdf(bsdf, (("Roughness", 0.24), ("Specular IOR Level", 0.08), ("Coat Weight", 0.0), ("Emission Strength", 0.0)))
        MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
        m_sc, nt2, out2 = MV.new_mat(f"Mat_Shooter_EyeSclera_{eye_obj.name}")
        bsdf2, tr2, gl2, lp2 = (nt2.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLightPath"))
        _, sep2, dn2 = _eye_radial_dn(nt2, cx, cz, r_ir, dual)
        c_mask = MV.math_n(nt2, "MULTIPLY", MV.map_range(nt2, dn2, 0.86, 1.02, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt2, sep2.outputs["Y"], cy_mid - 0.001, cy_mid - 0.004, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        fr = nt2.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.376
        fr_c = MV.math_n(nt2, "MULTIPLY", MV.math_n(nt2, "MULTIPLY", fr.outputs["Fac"], v1=0.26, clamp=True), lp2.outputs["Is Camera Ray"], clamp=True)
        gl2.inputs["Color"].default_value, gl2.inputs["Roughness"].default_value = (1.0, 1.0, 1.0, 1.0), 0.012
        mx_cor, mx_sc = nt2.nodes.new("ShaderNodeMixShader"), nt2.nodes.new("ShaderNodeMixShader")
        nt2.links.new(fr_c, mx_cor.inputs["Fac"]); nt2.links.new(tr2.outputs["BSDF"], mx_cor.inputs[1]); nt2.links.new(gl2.outputs["BSDF"], mx_cor.inputs[2])
        _set_bsdf(bsdf2, (("Base Color", (0.52, 0.48, 0.44, 1.0)), ("Roughness", 0.22), ("Specular IOR Level", 0.24), ("Coat Weight", 0.35), ("Coat Roughness", 0.025), ("Emission Strength", 0.0)))
        nt2.links.new(c_mask, mx_sc.inputs["Fac"]); nt2.links.new(bsdf2.outputs["BSDF"], mx_sc.inputs[1]); nt2.links.new(mx_cor.outputs["Shader"], mx_sc.inputs[2])
        MV.shadow_bypass(nt2, mx_sc.outputs["Shader"], out2); me.materials[0], me.materials[1] = m_ir, m_sc; return
    for slot in eye_obj.material_slots:
        if slot.material is None or not slot.material.use_nodes: continue
        slot.material = slot.material.copy(); nt = slot.material.node_tree
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                for sk in ("Emission Strength", "Emission Color"):
                    for lk in (list(n.inputs[sk].links) if sk in n.inputs else ()): nt.links.remove(lk)
                _set_bsdf(n, (("Emission Strength", 0.0), ("Roughness", 0.16), ("Specular IOR Level", 0.28)))


def polish_brow_lash_materials(obj: Any) -> None:
    """Crisp dark-espresso 3D eyebrows & eyelashes: zero gloss/coat/emission, readable alpha."""
    obj.visible_shadow = False
    for slot in obj.material_slots:
        if slot.material is None or not slot.material.use_nodes: continue
        mat = slot.material = slot.material.copy(); nt = mat.node_tree
        bsdf, out = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None), next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if bsdf is None: continue
        bc = bsdf.inputs["Base Color"]
        if bc.is_linked: nt.links.remove(bc.links[0])
        bc.default_value = (0.008, 0.005, 0.0038, 1.0)
        if "Alpha" in bsdf.inputs and bsdf.inputs["Alpha"].is_linked:
            a_src = bsdf.inputs["Alpha"].links[0].from_socket; nt.links.remove(bsdf.inputs["Alpha"].links[0])
            nt.links.new(MV.map_range(nt, a_src, 0.08, 0.42, 0.0, 1.0, "SMOOTHSTEP"), bsdf.inputs["Alpha"])
        _set_bsdf(bsdf, (("Roughness", 0.92), ("IOR", 1.15), ("Specular IOR Level", 0.02), ("Coat Weight", 0.0), ("Sheen Weight", 0.0), ("Emission Strength", 0.0), ("Metallic", 0.0)))
        if out is not None: MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)


def grade_photoreal_skin(body_obj: Any, *, is_male: bool = False) -> None:
    """Warm lifelike AgX outdoor skin (Rough 0.42-0.54, Spec 0.34, SSS 0.28, pore bump, natural mottling & optional male stubble)."""
    if body_obj is None or not body_obj.material_slots: return
    visited: set[int] = set()
    unlink_keys = ("Roughness", "Specular IOR Level", "Specular", "Coat Weight", "Clearcoat", "Sheen Weight",
                   "Metallic", "Subsurface Weight", "Subsurface Scale", "Subsurface Radius", "Emission Strength", "Normal")

    def _walk(nt: Any) -> None:
        if nt is None or id(nt) in visited: return
        visited.add(id(nt))
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None) is not None:
                if n.node_tree.users > 1: n.node_tree = n.node_tree.copy()
                _walk(n.node_tree)
            elif n.type == "BSDF_GLOSSY" and "Roughness" in n.inputs:
                for lk in list(n.inputs["Roughness"].links): nt.links.remove(lk)
                n.inputs["Roughness"].default_value = 0.54
            elif n.type == "BSDF_PRINCIPLED":
                v_obj, bc = MV.obj_vec(nt, None), n.inputs["Base Color"]
                mot = MV.map_range(nt, MV.noise(nt, v_obj, 36.0, detail=5.0, rough=0.60).outputs["Fac"], 0.16, 0.84, 0.935, 1.055)
                ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
                ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 10, True, 0.024
                ao_m = MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.36, 1.0, "SMOOTHSTEP")
                if bc.is_linked:
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.inputs["Gamma"].default_value = 1.28  # V41: warm sunlit skin (kills pale chalky blowout)
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.18, 0.49 if is_male else 0.54
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                    base_c = hsv.outputs["Color"]
                else:
                    base_c = MV.mix_n(nt, "RGBA", 0.0, (0.28, 0.16, 0.11, 1.0), (0.28, 0.16, 0.11, 1.0))
                mottled = MV.mix_n(nt, "RGBA", 1.0, (1, 1, 1, 1), (1, 1, 1, 1), a_sock=base_c, b_sock=mot, blend="MULTIPLY")
                col_ao = MV.mix_n(nt, "RGBA", 1.0, (1, 1, 1, 1), (1, 1, 1, 1), a_sock=mottled, b_sock=ao_m, blend="MULTIPLY")
                if is_male:
                    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(v_obj, sep.inputs["Vector"])
                    mz = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 1.44, 1.48, 0.0, 1.0, "SMOOTHSTEP"),
                                   MV.map_range(nt, sep.outputs["Z"], 1.535, 1.565, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
                    my = MV.map_range(nt, sep.outputs["Y"], -0.025, -0.065, 0.0, 1.0, "SMOOTHSTEP")
                    mx = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["X"]), 0.055, 0.088, 1.0, 0.0, "SMOOTHSTEP")
                    st_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", mz, my, clamp=True), mx, clamp=True)
                    st_n = MV.map_range(nt, MV.noise(nt, v_obj, 780.0, detail=6.0, rough=0.72).outputs["Fac"], 0.35, 0.78, 0.80, 1.0, "SMOOTHSTEP")
                    col_ao = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", st_m, v1=0.58, clamp=True), (1, 1, 1, 1), (1, 1, 1, 1), a_sock=col_ao, b_sock=MV.mix_n(nt, "RGBA", 1.0, (1, 1, 1, 1), (1, 1, 1, 1), a_sock=col_ao, b_sock=st_n, blend="MULTIPLY"))
                nt.links.new(col_ao, bc)
                for sk in unlink_keys:
                    if sk in n.inputs and n.inputs[sk].is_linked:
                        for lk in list(n.inputs[sk].links): nt.links.remove(lk)
                if hasattr(n, "subsurface_method"):
                    try: n.subsurface_method = "RANDOM_WALK_SKIN"
                    except Exception: pass
                p_hi = MV.noise(nt, v_obj, 340.0, detail=7.0, rough=0.66).outputs["Fac"]
                p_lo = MV.noise(nt, v_obj, 90.0, detail=5.0, rough=0.60).outputs["Fac"]
                p_mix = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=p_hi, b_sock=p_lo)
                MV.add_bump(nt, p_mix, n, 0.22, 0.00072)
                nt.links.new(MV.map_range(nt, p_mix, 0.18, 0.82, 0.42, 0.54), n.inputs["Roughness"])
                _set_bsdf(n, (("Specular IOR Level", 0.34), ("IOR", 1.39), ("Anisotropic", 0.0), ("Coat Weight", 0.0), ("Metallic", 0.0), ("Sheen Weight", 0.0),
                              ("Emission Strength", 0.0), ("Subsurface Weight", 0.32), ("Subsurface Scale", 0.011), ("Subsurface Radius", (1.0, 0.35, 0.20))))

    for slot in body_obj.material_slots:
        if slot.material is not None and slot.material.use_nodes:
            slot.material = slot.material.copy(); _walk(slot.material.node_tree)

__all__ = (
    "build_garment_mats", "polish_eye_materials", "polish_brow_lash_materials", "grade_photoreal_skin",
    "mask_and_shrink_covered_body", "tailor_jacket_and_cutaway_mask", "tailor_jeans_under_jacket",
)
