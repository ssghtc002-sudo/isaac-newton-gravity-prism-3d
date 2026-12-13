"""glass_mat_metals.py — Scraped Ballistic Copper FMJ, Gunmetal-Silver Metallic Lead & Dark Charcoal VDI-30 Glock Polymer (<= 235 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import glass_mat_vfx as MV  # noqa: E402
from glass_mat_polymers import keyframe_val as _keyframe_val  # noqa: E402


def add_pointiness_wear(
    nt: Any, bsdf: Any, edge_rgba: tuple[float, float, float, float],
    lo: float = 0.515, hi: float = 0.575, strength: float = 0.35,
) -> None:
    bc = bsdf.inputs["Base Color"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    brk = MV.map_range(nt, MV.noise_n(nt, MV.obj_vec(nt, None), 48.0, detail=5.0, rough=0.65).outputs["Fac"], 0.32, 0.72, 0.15, 1.0)
    edge = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], lo, hi, 0.0, 1.0), brk, True), strength, True)
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        out_c = MV.mix_n(nt, "RGBA", edge, src, edge_rgba)
    else:
        out_c = MV.mix_n(nt, "RGBA", edge, tuple(bc.default_value), edge_rgba)
    nt.links.new(out_c, bc)


def populate_lead_bsdf(nt: Any, bsdf: Any, with_grit: bool = False) -> None:
    """Hammered dark metallic lead core (`(0.06..0.15)` linear, `Metallic 0.94`, `Rough 0.28..0.42`, radial smeared/hammered bump — ZERO white plaster!)."""
    _ = with_grit
    vec = MV.obj_vec(nt, None)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    theta = MV.math_n(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"])
    r_rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    rad_c = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MV.math_n(nt, "MULTIPLY", theta, 9.0), rad_c.inputs["X"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", r_rad, 32.0), rad_c.inputs["Y"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", sep.outputs["X"], 40.0), rad_c.inputs["Z"])

    smear = MV.noise_n(nt, rad_c.outputs["Vector"], 3.6, detail=8.0, rough=0.70, dist=0.55).outputs["Fac"]
    hamm = MV.noise_n(nt, vec, 240.0, detail=8.0, rough=0.74, dist=0.35).outputs["Fac"]
    pit = nt.nodes.new("ShaderNodeTexVoronoi")
    pit.feature, pit.inputs["Scale"].default_value = "F1", 340.0
    nt.links.new(vec, pit.inputs["Vector"])
    h = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", smear, 0.42), MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", hamm, 0.34), MV.math_n(nt, "MULTIPLY", pit.outputs["Distance"], 0.24), True), True)

    cav = MV.map_range(nt, geom.outputs["Pointiness"], 0.455, 0.504, 1.0, 0.0, "SMOOTHSTEP")
    lead_base = MV.mix_n(nt, "RGBA", h, (0.085, 0.092, 0.106, 1.0), (0.145, 0.156, 0.178, 1.0))
    lead_c = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", cav, 0.72, True), lead_base, (0.058, 0.068, 0.080, 1.0))
    lead_r = MV.map_range(nt, h, 0.16, 0.84, 0.28, 0.42)

    nt.links.new(lead_c, bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", MV.math_n(nt, "MULTIPLY", cav, 0.45, True), lead_r, 0.42), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.94), (("Anisotropic",), 0.24), (("Specular IOR Level",), 0.50), (("Coat Weight", "Clearcoat"), 0.0), (("Emission Strength",), 0.0)))
    MV.add_bump(nt, h, bsdf, 0.72, 0.00055)


def build_copper_jacket() -> bpy.types.Material:
    """Scratched metallic copper FMJ (`~(0.68,0.34,0.16)`, `Metallic 0.96`, `Rough 0.18..0.32`), radial impact smears & torn-edge glint."""
    mat, nt, bsdf, out = MV.new_mat("Mat_BG_Copper_Jacket", principled=True)
    vec = MV.obj_vec(nt, None)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lathe = MV.noise_n(nt, MV.obj_vec(nt, None, (380.0, 10.0, 10.0)), 2.4, detail=4.0, rough=0.45).outputs["Fac"]
    smear = MV.noise_n(nt, MV.obj_vec(nt, None, (16.0, 160.0, 160.0)), 3.2, detail=7.0, rough=0.62, dist=0.35).outputs["Fac"]
    grain = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", lathe, 0.38), MV.math_n(nt, "MULTIPLY", smear, 0.62), True)
    base_c = MV.mix_n(nt, "RGBA", grain, (0.58, 0.28, 0.13, 1.0), (0.76, 0.39, 0.19, 1.0))
    base_r = MV.map_range(nt, grain, 0.18, 0.84, 0.18, 0.32)

    attr_u, attr_le, attr_sc = (nt.nodes.new("ShaderNodeAttribute") for _ in range(3))
    attr_u.attribute_name, attr_le.attribute_name, attr_sc.attribute_name = "bullet_u", "lead_expose", "scorch_edge"
    u_fac, sep = attr_u.outputs["Fac"], nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    theta = MV.math_n(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"])

    helix = MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", theta, 6.0), MV.math_n(nt, "MULTIPLY", sep.outputs["X"], 240.0))), 0.36, 0.84, 0.0, 1.0)
    shank = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u_fac, 0.16, 0.21, 0.0, 1.0), MV.math_n(nt, "SUBTRACT", 1.0, MV.map_range(nt, u_fac, 0.49, 0.56, 0.0, 1.0), True), True)
    groove = MV.math_n(nt, "MULTIPLY", helix, shank, True)
    can_d = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", u_fac, 0.145))
    cannelure = MV.map_range(nt, can_d, 0.004, 0.018, 1.0, 0.0, "SMOOTHSTEP")

    v_exp = nt.nodes.new("ShaderNodeValue")
    v_exp.name, v_exp.label, v_exp.outputs[0].default_value = "MushroomLeadExposure", "MushroomLeadExposure", 0.0
    v_scuff = nt.nodes.new("ShaderNodeValue")
    v_scuff.name, v_scuff.label, v_scuff.outputs[0].default_value = "NoseScuff", "NoseScuff", 0.0

    nose_scuff = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u_fac, 0.72, 0.92, 0.0, 1.0), v_scuff.outputs[0], True), MV.map_range(nt, smear, 0.25, 0.80, 0.30, 1.0), True)
    tear_n = MV.noise_n(nt, vec, 180.0, detail=6.0, rough=0.68).outputs["Fac"]
    scorch = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", attr_sc.outputs["Fac"], v_exp.outputs[0], True), MV.map_range(nt, tear_n, 0.22, 0.80, 0.30, 0.85), True)
    torn_edge = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.515, 0.568, 0.0, 1.0), MV.map_range(nt, tear_n, 0.20, 0.78, 0.35, 1.0), True)

    c_rif = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", groove, 0.32, True), base_c, (0.34, 0.14, 0.05, 1.0))
    c_can = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", cannelure, 0.72, True), c_rif, (0.14, 0.055, 0.022, 1.0))
    c_scu = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", nose_scuff, 0.55, True), c_can, (0.56, 0.34, 0.20, 1.0))
    c_dark = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", scorch, 0.48, True), c_scu, (0.28, 0.12, 0.05, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", torn_edge, 0.52, True), c_dark, (0.86, 0.52, 0.26, 1.0)), bsdf.inputs["Base Color"])

    r_rif = MV.mix_n(nt, "FLOAT", MV.math_n(nt, "MULTIPLY", groove, 0.35, True), base_r, 0.30)
    r_can = MV.mix_n(nt, "FLOAT", cannelure, r_rif, 0.36)
    r_scu = MV.mix_n(nt, "FLOAT", nose_scuff, r_can, 0.32)
    nt.links.new(MV.mix_n(nt, "FLOAT", MV.math_n(nt, "MULTIPLY", torn_edge, 0.55, True), r_scu, 0.16), bsdf.inputs["Roughness"])

    tan = nt.nodes.new("ShaderNodeTangent")
    tan.direction_type, tan.axis = "RADIAL", "X"
    if "Tangent" in bsdf.inputs:
        nt.links.new(tan.outputs["Tangent"], bsdf.inputs["Tangent"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.34), (("Specular IOR Level",), 0.58), (("Coat Weight", "Clearcoat"), 0.0)))
    bump_h = MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", grain, 0.22, True), MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", groove, 0.56, True), MV.math_n(nt, "MULTIPLY", cannelure, 0.90, True), True))
    MV.add_bump(nt, bump_h, bsdf, 0.34, 0.00022)

    le_jit = MV.math_n(nt, "ADD", attr_le.outputs["Fac"], MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", tear_n, 0.5), 0.18))
    lead_mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, le_jit, 0.38, 0.56, 0.0, 1.0), v_exp.outputs[0], True)
    lead_bsdf, mx_sh = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMixShader")
    populate_lead_bsdf(nt, lead_bsdf, with_grit=False)
    nt.links.new(lead_mask, mx_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx_sh.inputs[1])
    nt.links.new(lead_bsdf.outputs["BSDF"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    _keyframe_val(mat, "MushroomLeadExposure", ((1, 0.0), (225, 0.0), (275, 0.38), (345, 0.85), (410, 1.0), (1560, 1.0)))
    _keyframe_val(mat, "NoseScuff", ((1, 0.0), (68, 0.0), (130, 0.45), (218, 0.85), (320, 0.40), (1560, 0.40)))
    return mat


def build_pistol_and_clamp_mats(pistol_root: Any) -> dict[str, bpy.types.Material]:
    """Dark parkerized brushed Glock slide, true dark charcoal VDI-30 pebbled polymer frame, Ransom anodized rest & 9mm brass."""
    mats: dict[str, bpy.types.Material] = {}
    # 1. Clean dark parkerized brushed steel Glock slide
    m_sl, nt, bsdf, _ = MV.new_mat("Mat_BG_Pistol_Slide", principled=True)
    svec = MV.obj_vec(nt, pistol_root)
    n_brush = MV.noise_n(nt, MV.obj_vec(nt, pistol_root, (38.0, 130.0, 130.0)), 4.2, detail=6.0, rough=0.58).outputs["Fac"]
    n_bead = MV.noise_n(nt, svec, 220.0, detail=7.0, rough=0.68).outputs["Fac"]
    n_s = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", n_brush, 0.40), MV.math_n(nt, "MULTIPLY", n_bead, 0.60), True)
    nt.links.new(MV.mix_n(nt, "RGBA", n_s, (0.032, 0.036, 0.044, 1.0), (0.052, 0.056, 0.066, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n_s, 0.2, 0.8, 0.26, 0.36), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.24), (("Specular IOR Level",), 0.44), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.20, 0.22, 0.26, 1.0), sheen_tint=(0.02, 0.025, 0.03, 1.0))
    add_pointiness_wear(nt, bsdf, (0.14, 0.16, 0.20, 1.0), 0.520, 0.578, 0.24)
    MV.add_bump(nt, n_s, bsdf, 0.05, 0.00009)
    mats["pistol_slide"] = m_sl

    # 2. True dark tactical charcoal VDI-30 pebbled polymer Glock frame (linear ~(0.008, 0.009, 0.011), ZERO pale-taupe washout!)
    m_pl, nt, bsdf, _ = MV.new_mat("Mat_BG_Pistol_Polymer", principled=True)
    pvec = MV.obj_vec(nt, pistol_root)
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pvec, sep_p.inputs["Vector"])
    grip_zone = MV.map_range(nt, sep_p.outputs["Z"], -0.105, -0.155, 0.0, 1.0, "SMOOTHSTEP")

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value = 980.0
    if "Smoothness" in vor.inputs:
        vor.inputs["Smoothness"].default_value = 0.14
    nt.links.new(pvec, vor.inputs["Vector"])
    peb_n = MV.noise_n(nt, pvec, 450.0, detail=8.0, rough=0.72).outputs["Fac"]
    mold_n = MV.noise_n(nt, pvec, 135.0, detail=7.0, rough=0.68).outputs["Fac"]
    stip = nt.nodes.new("ShaderNodeTexVoronoi")
    stip.feature, stip.inputs["Scale"].default_value = "F1", 780.0
    nt.links.new(pvec, stip.inputs["Vector"])
    peb_hi = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", vor.outputs["Distance"], 0.52), MV.math_n(nt, "MULTIPLY", peb_n, 0.48), True)
    peb_base = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", peb_hi, 0.74), MV.math_n(nt, "MULTIPLY", mold_n, 0.26), True)
    peb = MV.mix_n(nt, "FLOAT", grip_zone, peb_base, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", peb_base, 0.42), MV.math_n(nt, "MULTIPLY", stip.outputs["Distance"], 0.58), True))

    # Deep dark charcoal tactical polymer linear (0.008, 0.009, 0.011) w/ dark matte specular tint (eliminates light-grey/taupe Fresnel glare!)
    c_poly = MV.mix_n(nt, "RGBA", peb, (0.0062, 0.0070, 0.0086, 1.0), (0.0102, 0.0112, 0.0136, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", grip_zone, 0.35, True), c_poly, (0.0055, 0.0062, 0.0076, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, peb, 0.18, 0.84, 0.52, 0.58), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level",), 0.30), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.18, 0.20, 0.24, 1.0), sheen_tint=(0.008, 0.009, 0.012, 1.0))
    MV.add_bump(nt, peb, bsdf, 0.42, 0.00060)
    mats["pistol_polymer"] = m_pl

    # 3. Machined gunmetal steel barrel & knurled Ransom hardware
    m_br, nt, bsdf, _ = MV.new_mat("Mat_BG_Pistol_Barrel", principled=True)
    nb = MV.noise_n(nt, MV.obj_vec(nt, pistol_root, (32.0, 120.0, 120.0)), 4.5, detail=6.0, rough=0.55).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", nb, (0.070, 0.076, 0.088, 1.0), (0.112, 0.122, 0.138, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, nb, 0.2, 0.8, 0.22, 0.30), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.36), (("Specular IOR Level",), 0.48)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.24, 0.26, 0.30, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    MV.add_bump(nt, nb, bsdf, 0.06, 0.00012)
    mats["pistol_barrel"] = m_br

    # 4. Machined dark-anodized Ransom ballistic rest
    m_ra, nt, bsdf, _ = MV.new_mat("Mat_BG_Ransom_Anodized", principled=True)
    na = MV.noise_n(nt, MV.obj_vec(nt, pistol_root, (24.0, 68.0, 68.0)), 5.5, detail=6.0, rough=0.58).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", na, (0.075, 0.084, 0.098, 1.0), (0.108, 0.118, 0.136, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, na, 0.2, 0.8, 0.28, 0.38), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.85), (("Anisotropic",), 0.40), (("Specular IOR Level",), 0.46), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.24, 0.26, 0.30, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    add_pointiness_wear(nt, bsdf, (0.34, 0.38, 0.44, 1.0), 0.518, 0.574, 0.34)
    MV.add_bump(nt, na, bsdf, 0.08, 0.00016)
    mats["ransom_anodized"] = m_ra

    # 5. Gleaming pure metallic 9mm brass casing
    m_cs, nt, bsdf, _ = MV.new_mat("Mat_BG_Brass_Casing", principled=True)
    nc = MV.noise_n(nt, MV.obj_vec(nt, None, (240.0, 10.0, 10.0)), 3.2, detail=4.0, rough=0.45).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", nc, (0.86, 0.64, 0.18, 1.0), (0.96, 0.78, 0.26, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, nc, 0.2, 0.8, 0.14, 0.20), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.98), (("Anisotropic",), 0.36), (("Specular IOR Level",), 0.62)))
    mats["brass_casing"] = m_cs
    return mats
