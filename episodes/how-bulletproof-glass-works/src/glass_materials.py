"""glass_materials.py — Blender 5.3 Optical Crack Fresnel, Smooth Lathe Copper/Lead, Dark Glock & Frame Shaders (<= 340 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets  # noqa: E402
import glass_mat_vfx as MV  # noqa: E402
from glass_mat_polymers import build_layer_materials, keyframe_val as _keyframe_val  # noqa: E402


def _fetch_pbr_maps(sources: tuple[tuple[str, str, str], ...]) -> dict[str, Path] | None:
    for kind, asset_id, res in sources:
        try:
            maps = (
                cc0_assets.fetch_polyhaven_pbr(asset_id, res=res)
                if kind == "ph"
                else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
            )
            if maps:
                return maps
        except Exception:  # noqa: BLE001
            continue
    return None


def _remap_bsdf_scalar(nt: Any, bsdf: Any, sock_name: str, lo: float, hi: float) -> None:
    inp = bsdf.inputs[sock_name]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.0, 1.0, lo, hi, "LINEAR"), inp)
    else:
        inp.default_value = 0.5 * (lo + hi)


def _add_pointiness_wear(
    nt: Any, bsdf: Any, edge_rgba: tuple[float, float, float, float],
    lo: float = 0.515, hi: float = 0.575, strength: float = 0.65,
) -> None:
    bc = bsdf.inputs["Base Color"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], lo, hi, 0.0, 1.0), strength, True)
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        out_c = MV.mix_n(nt, "RGBA", edge, src, edge_rgba)
    else:
        out_c = MV.mix_n(nt, "RGBA", edge, tuple(bc.default_value), edge_rgba)
    nt.links.new(out_c, bc)


def _set_bsdf_const(nt: Any, bsdf: Any, sock_name: str, val: float) -> None:
    inp = bsdf.inputs[sock_name]
    for lk in list(inp.links):
        nt.links.remove(lk)
    inp.default_value = float(val)


def _build_glass_cracked_layer(
    name: str, glow_node: str, glass_root: Any, keys: tuple[tuple[int, float], ...],
) -> bpy.types.Material:
    """Diamond-sparkling grazing-Fresnel 3D crystalline fracture planes (IOR=1.52 air-in-glass glint, ZERO dark seaweed)."""
    mat, nt, out = MV.new_mat(name, principled=False)
    v_fl = nt.nodes.new("ShaderNodeValue")
    v_fl.name = v_fl.label = glow_node
    v_fl.outputs[0].default_value = 0.55

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    w_noise = MV.domain_warped_noise(nt, MV.obj_vec(nt, glass_root), 34.0, 0.012, 185.0, detail=6.0, rough=0.62, dist=0.75)
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.52
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    ridge = MV.map_range(nt, geom.outputs["Pointiness"], 0.504, 0.558, 0.0, 1.0, "SMOOTHSTEP")
    fres_edge = MV.math_n(nt, "MAXIMUM", fr.outputs["Fac"], MV.math_n(nt, "POWER", lw.outputs["Facing"], 1.75, True), True)
    glint = MV.math_n(
        nt, "MULTIPLY",
        MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "POWER", lw.outputs["Facing"], 1.9, True), MV.math_n(nt, "MULTIPLY", ridge, 0.85, True), True),
        MV.map_range(nt, w_noise, 0.30, 0.86, 0.35, 1.0), True,
    )

    tr, gs = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy")
    tr.inputs["Color"].default_value = (0.94, 0.995, 1.00, 1.0)
    gs.inputs["Color"].default_value, gs.inputs["Roughness"].default_value = (0.96, 1.00, 1.00, 1.0), 0.012
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(MV.mix_n(nt, "RGBA", ridge, (0.78, 0.98, 1.00, 1.0), (0.98, 1.00, 1.00, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", glint, v_fl.outputs[0]), em.inputs["Strength"])
    nt.links.new(gs.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fres_edge, 0.0, 1.0, 0.28, 0.94, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    _keyframe_val(mat, glow_node, keys)
    return mat


def _build_steel_frame(frame_root: Any) -> bpy.types.Material:
    """Machined parkerized gunmetal test frame (`0.068..0.098`, `Metallic 0.84`, `Rough 0.28..0.38` + silver chamfer)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Steel_Frame", principled=True)
    n_brush = MV.noise_n(nt, MV.obj_vec(nt, frame_root, (14.0, 85.0, 85.0)), 3.2, detail=7.0, rough=0.60).outputs["Fac"]
    n_micro = MV.noise_n(nt, MV.obj_vec(nt, frame_root), 180.0, detail=6.0, rough=0.65).outputs["Fac"]
    g = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", n_brush, 0.65), MV.math_n(nt, "MULTIPLY", n_micro, 0.35), True)
    nt.links.new(MV.mix_n(nt, "RGBA", g, (0.068, 0.074, 0.084, 1.0), (0.098, 0.106, 0.120, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, g, 0.2, 0.8, 0.28, 0.38), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.84), (("Specular IOR Level",), 0.42), (("Anisotropic",), 0.40), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.24, 0.26, 0.30, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    _add_pointiness_wear(nt, bsdf, (0.36, 0.40, 0.44, 1.0), 0.515, 0.572, 0.42)
    MV.add_bump(nt, g, bsdf, 0.10, 0.00022)
    return mat


def _build_rubber_clamp(frame_root: Any) -> bpy.types.Material:
    """Matte black neoprene/EPDM rubber clamping gaskets (`Rubber004` 2K PBR)."""
    maps = _fetch_pbr_maps((("acg", "Rubber004", "2K-JPG"), ("ph", "rubber_tiles", "2k")))
    if maps:
        mat = cc0_assets.build_pbr_material(
            "Mat_BG_Rubber_Clamp", maps, scale=4.5, box_projection=True, box_blend=0.25,
            normal_strength=0.65, roughness_mult=1.15, tint_rgba=(0.055, 0.060, 0.068, 1.0), coord_object=frame_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _remap_bsdf_scalar(nt, bsdf, "Roughness", 0.62, 0.78)
    else:
        mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Rubber_Clamp", principled=True)
        peb = MV.noise_n(nt, MV.obj_vec(nt, frame_root), 560.0, detail=8.0, rough=0.68).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", peb, (0.018, 0.020, 0.024, 1.0), (0.032, 0.035, 0.040, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(MV.map_range(nt, peb, 0.2, 0.8, 0.60, 0.74), bsdf.inputs["Roughness"])
        MV.add_bump(nt, peb, bsdf, 0.35, 0.0005)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level",), 0.24), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.14, 0.15, 0.18, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    return mat


def _populate_lead_bsdf(nt: Any, bsdf: Any) -> None:
    """Dark bruised gunmetal-graphite lead core (`(0.14,0.15,0.18)`, `Metallic 0.90`, `Rough 0.38..0.50`, pitted)."""
    vec = MV.obj_vec(nt, None)
    shear = MV.noise_n(nt, MV.obj_vec(nt, None, (16.0, 175.0, 175.0)), 4.8, detail=7.0, rough=0.62).outputs["Fac"]
    pit = nt.nodes.new("ShaderNodeTexVoronoi")
    pit.feature, pit.inputs["Scale"].default_value = "F1", 260.0
    nt.links.new(vec, pit.inputs["Vector"])
    h = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", shear, 0.58), MV.math_n(nt, "MULTIPLY", pit.outputs["Distance"], 0.42), True)
    nt.links.new(MV.mix_n(nt, "RGBA", h, (0.105, 0.114, 0.138, 1.0), (0.175, 0.186, 0.222, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, h, 0.18, 0.84, 0.38, 0.50), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.26), (("Specular IOR Level",), 0.38), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.18, 0.19, 0.22, 1.0), sheen_tint=(0.02, 0.02, 0.025, 1.0))
    MV.add_bump(nt, h, bsdf, 0.44, 0.00035)


def _build_copper_jacket() -> bpy.types.Material:
    """Rich burnished metallic copper FMJ (`(0.76,0.34,0.14)`, `Metallic 1.0`, `Rough 0.16..0.26`, `Aniso 0.55`)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_BG_Copper_Jacket", principled=True)
    vec = MV.obj_vec(nt, None)
    lathe = MV.noise_n(nt, MV.obj_vec(nt, None, (220.0, 14.0, 14.0)), 3.4, detail=4.0, rough=0.45).outputs["Fac"]
    base_c = MV.mix_n(nt, "RGBA", lathe, (0.68, 0.28, 0.11, 1.0), (0.82, 0.38, 0.16, 1.0))
    base_r = MV.map_range(nt, lathe, 0.2, 0.8, 0.16, 0.24)

    attr_u, sep = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeSeparateXYZ")
    attr_u.attribute_name = "bullet_u"
    u_fac = attr_u.outputs["Fac"]
    nt.links.new(vec, sep.inputs["Vector"])
    theta = MV.math_n(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"])
    helix = MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", theta, 6.0), MV.math_n(nt, "MULTIPLY", sep.outputs["X"], 540.0))), 0.26, 0.82, 0.0, 1.0)
    shank = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u_fac, 0.09, 0.15, 0.0, 1.0), MV.math_n(nt, "SUBTRACT", 1.0, MV.map_range(nt, u_fac, 0.50, 0.58, 0.0, 1.0), True), True)
    groove = MV.math_n(nt, "MULTIPLY", helix, shank, True)

    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", groove, 0.36, True), base_c, (0.30, 0.12, 0.04, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", MV.math_n(nt, "MULTIPLY", groove, 0.40, True), base_r, 0.26), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 1.0), (("Anisotropic",), 0.55), (("Anisotropic Rotation",), 0.25), (("Specular IOR Level",), 0.58), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", lathe, 0.16, True), MV.math_n(nt, "MULTIPLY", groove, 0.82, True), True), bsdf, 0.28, 0.00014)
    _add_pointiness_wear(nt, bsdf, (0.90, 0.46, 0.19, 1.0), 0.525, 0.585, 0.24)

    v_exp = nt.nodes.new("ShaderNodeValue")
    v_exp.name, v_exp.label, v_exp.outputs[0].default_value = "MushroomLeadExposure", "MushroomLeadExposure", 0.0
    tear_n = MV.noise_n(nt, vec, 210.0, detail=6.0, rough=0.64).outputs["Fac"]
    u_jit = MV.math_n(nt, "ADD", u_fac, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", tear_n, 0.5), 0.11))
    lead_mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u_jit, 0.55, 0.60, 0.0, 1.0), v_exp.outputs[0], True)
    lead_bsdf, mx_sh = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMixShader")
    _populate_lead_bsdf(nt, lead_bsdf)
    nt.links.new(lead_mask, mx_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx_sh.inputs[1])
    nt.links.new(lead_bsdf.outputs["BSDF"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])
    _keyframe_val(mat, "MushroomLeadExposure", ((1, 0.0), (220, 0.0), (300, 0.15), (350, 0.68), (410, 0.98), (440, 1.0), (1560, 1.0)))
    return mat


def _build_stencil_brand(frame_root: Any) -> bpy.types.Material:
    """Brushed satin silver/machined aluminum CNC branding (`Metallic 0.85`, `Rough 0.28`, `Emission 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Stencil_Brand", principled=True)
    n = MV.noise_n(nt, MV.obj_vec(nt, frame_root, (18.0, 180.0, 180.0)), 6.0, detail=5.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.76, 0.78, 0.80, 1.0)), (("Metallic",), 0.85), (("Roughness",), 0.28),
        (("Anisotropic",), 0.45), (("Emission Strength",), 0.0),
    ))
    MV.add_bump(nt, n, bsdf, 0.025, 0.00004)
    return mat


def _build_bench_mat(bench_root: Any) -> bpy.types.Material:
    """Dark machined gunsmith optical bench (`concrete_floor_02` / `Metal009` 2K PBR)."""
    maps = _fetch_pbr_maps((("ph", "concrete_floor_02", "2k"), ("acg", "Metal009", "2K-JPG"), ("acg", "Metal048B", "2K-JPG")))
    if maps:
        mat = cc0_assets.build_pbr_material(
            "Mat_BG_Optical_Bench", maps, scale=1.6, box_projection=True, box_blend=0.25,
            normal_strength=0.45, roughness_mult=1.25, tint_rgba=(0.13, 0.16, 0.19, 1.0), coord_object=bench_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _remap_bsdf_scalar(nt, bsdf, "Roughness", 0.46, 0.62)
        _set_bsdf_const(nt, bsdf, "Metallic", 0.30)
    else:
        mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Optical_Bench", principled=True)
        n = MV.noise_n(nt, MV.obj_vec(nt, bench_root), 14.0, detail=7.0, rough=0.62).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", n, (0.028, 0.036, 0.044, 1.0), (0.048, 0.058, 0.070, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(MV.map_range(nt, n, 0.2, 0.8, 0.46, 0.60), bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value = 0.30
        MV.add_bump(nt, n, bsdf, 0.12, 0.001)
    _add_pointiness_wear(nt, bsdf, (0.12, 0.14, 0.18, 1.0), 0.518, 0.578, 0.38)
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.30), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.16, 0.19, 0.24, 1.0), sheen_tint=(0.03, 0.035, 0.045, 1.0))
    return mat


def _build_pistol_and_clamp_mats(pistol_root: Any) -> dict[str, bpy.types.Material]:
    """Sculpted lit gunmetal Glock slide, readable VDI-30 polymer, chamfered Ransom aluminum & gleaming 9mm brass."""
    mats: dict[str, bpy.types.Material] = {}
    # 1. Readable nitrided gunmetal Glock slide ((0.09, 0.095, 0.105), Metallic=0.88, Roughness=0.24..0.32)
    m_sl, nt, bsdf, _ = MV.new_mat("Mat_BG_Pistol_Slide", principled=True)
    n_s = MV.noise_n(nt, MV.obj_vec(nt, pistol_root, (12.0, 80.0, 80.0)), 4.5, detail=7.0, rough=0.58).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n_s, (0.082, 0.087, 0.096, 1.0), (0.102, 0.108, 0.120, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n_s, 0.2, 0.8, 0.24, 0.32), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.88), (("Anisotropic",), 0.38), (("Specular IOR Level",), 0.48), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.24, 0.26, 0.30, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    _add_pointiness_wear(nt, bsdf, (0.32, 0.35, 0.40, 1.0), 0.514, 0.572, 0.44)
    MV.add_bump(nt, n_s, bsdf, 0.06, 0.00012)
    mats["pistol_slide"] = m_sl

    # 2. Readable charcoal VDI-30 pebbled polymer Glock frame (zero crushed pitch-black silhouette)
    m_pl, nt, bsdf, _ = MV.new_mat("Mat_BG_Pistol_Polymer", principled=True)
    pvec = MV.obj_vec(nt, pistol_root)
    peb_n = MV.noise_n(nt, pvec, 550.0, detail=7.0, rough=0.68).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1100.0
    nt.links.new(pvec, vor.inputs["Vector"])
    peb = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", peb_n, 0.55), MV.math_n(nt, "MULTIPLY", vor.outputs["Distance"], 0.45), True)
    nt.links.new(MV.mix_n(nt, "RGBA", peb, (0.044, 0.048, 0.054, 1.0), (0.062, 0.066, 0.075, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, peb, 0.2, 0.8, 0.44, 0.52), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level",), 0.36), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.18, 0.20, 0.24, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    MV.add_bump(nt, peb, bsdf, 0.34, 0.00050)
    mats["pistol_polymer"] = m_pl

    # 3. Machined gunmetal steel barrel & knurled Ransom hardware
    m_br, nt, bsdf, _ = MV.new_mat("Mat_BG_Pistol_Barrel", principled=True)
    nb = MV.noise_n(nt, MV.obj_vec(nt, pistol_root, (10.0, 95.0, 95.0)), 4.5, detail=6.0, rough=0.55).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", nb, (0.110, 0.120, 0.135, 1.0), (0.160, 0.175, 0.195, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, nb, 0.2, 0.8, 0.22, 0.29), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.48), (("Specular IOR Level",), 0.48)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.24, 0.26, 0.30, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    MV.add_bump(nt, nb, bsdf, 0.06, 0.00012)
    mats["pistol_barrel"] = m_br

    # 4. Machined gunmetal Ransom ballistic rest ((0.12, 0.13, 0.15), Metallic=0.85 + silver chamfer edge wear)
    m_ra, nt, bsdf, _ = MV.new_mat("Mat_BG_Ransom_Anodized", principled=True)
    na = MV.noise_n(nt, MV.obj_vec(nt, pistol_root, (18.0, 65.0, 65.0)), 5.5, detail=6.0, rough=0.58).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", na, (0.105, 0.115, 0.132, 1.0), (0.138, 0.150, 0.172, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, na, 0.2, 0.8, 0.28, 0.36), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.85), (("Anisotropic",), 0.44), (("Specular IOR Level",), 0.46), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.26, 0.28, 0.32, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    _add_pointiness_wear(nt, bsdf, (0.52, 0.56, 0.62, 1.0), 0.512, 0.568, 0.56)
    MV.add_bump(nt, na, bsdf, 0.08, 0.00016)
    mats["ransom_anodized"] = m_ra

    # 5. Gleaming pure metallic 9mm brass casing (zero green tint)
    m_cs, nt, bsdf, _ = MV.new_mat("Mat_BG_Brass_Casing", principled=True)
    nc = MV.noise_n(nt, MV.obj_vec(nt, None, (160.0, 12.0, 12.0)), 4.0, detail=4.0, rough=0.45).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", nc, (0.88, 0.66, 0.20, 1.0), (0.98, 0.80, 0.28, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, nc, 0.2, 0.8, 0.14, 0.19), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.98), (("Anisotropic",), 0.52), (("Specular IOR Level",), 0.62)))
    mats["brass_casing"] = m_cs
    return mats


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all surface, 7-ply TIR-proof optical cutaway, diamond crack, pistol & VFX shaders."""
    glass_root = MV.pick_root(local_roots, "glass", "hero", "stage1")
    poly_root = MV.pick_root(local_roots, "polycarb", "glass", "hero")
    frame_root = MV.pick_root(local_roots, "frame", "hero", "stage1")
    bench_root = MV.pick_root(local_roots, "bench", "env", "stage1", "hero")
    pistol_root = MV.pick_root(local_roots, "pistol", "hero", "stage1")

    mats: dict[str, Any] = build_layer_materials(glass_root, poly_root)
    mats.update({
        "glass_cracked_l1": _build_glass_cracked_layer(
            "Mat_BG_Crack_L1", "CrackL1Glow", glass_root,
            ((1, 0.0), (65, 0.0), (72, 0.72), (218, 0.68), (360, 0.56), (520, 0.48), (1560, 0.44)),
        ),
        "glass_cracked_l3": _build_glass_cracked_layer(
            "Mat_BG_Crack_L3", "CrackL3Glow", glass_root,
            ((1, 0.0), (440, 0.0), (521, 0.68), (620, 0.75), (725, 0.58), (840, 0.48), (1560, 0.44)),
        ),
        "glass_cracked_l5": _build_glass_cracked_layer(
            "Mat_BG_Crack_L5", "CrackL5Glow", glass_root,
            ((1, 0.0), (530, 0.0), (585, 0.64), (685, 0.72), (765, 0.56), (900, 0.48), (1560, 0.44)),
        ),
        "steel_frame": _build_steel_frame(frame_root),
        "rubber_clamp": _build_rubber_clamp(frame_root),
        "copper_jacket": _build_copper_jacket(),
        "lead_core": _build_lead_core(),
        "stencil_brand": _build_stencil_brand(frame_root),
        "bench_mat": _build_bench_mat(bench_root),
    })
    mats["glass_cracked"] = mats["glass_cracked_l3"]
    mats.update(_build_pistol_and_clamp_mats(pistol_root))
    mats.update(MV.build_vfx_materials(local_roots))
    return mats


def _build_lead_core() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Lead_Core", principled=True)
    _populate_lead_bsdf(nt, bsdf)
    return mat


build_all_materials = build_materials
