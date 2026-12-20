"""chainmail_materials.py — Forged Steel Chainmail, Matte Charcoal Glock, Rifled Copper 9mm & Armory PBR (<= 295 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import chainmail_contract as C  # noqa: E402
import chainmail_mat_vfx as MV  # noqa: E402
import studio_animation as SA  # noqa: E402


def _try_pbr_mat(
    name: str, asset_id: str, scale: float, tint: tuple[float, float, float, float] | None,
    rough_mul: float, root: Any, bump_strength: float = 0.06, bump_dist: float = 0.00015,
) -> Any | None:
    try:
        maps = cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG")
        if maps:
            mat = cc0.build_pbr_material(
                name, maps, scale=scale, box_projection=True, box_blend=0.25,
                normal_strength=0.45, roughness_mult=rough_mul, tint_rgba=tint, coord_object=root,
            )
            # Clamp box-projection bump distance to sub-mm scale (eliminates diagonal twisted-rope artifacts on 2mm wire!)
            for n in mat.node_tree.nodes:
                if n.type == "BUMP":
                    n.inputs["Strength"].default_value = bump_strength
                    n.inputs["Distance"].default_value = bump_dist
            return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[materials] PBR fallback for {name} ({asset_id}): {exc}", flush=True)
    return None


def _build_chainmail_steel_mat(name: str, mail_root: Any, is_hero_two: bool) -> tuple[Any, dict[str, Any]]:
    """Clean smooth forged 14-gauge steel links + crisp Fresnel cyan wave + deep molten amber 2-ring pinch stress."""
    mat = _try_pbr_mat(
        name, C.ASSET_IDS["pbr_steel"], 5.5, (0.62, 0.66, 0.72, 1.0), 0.68, mail_root,
        bump_strength=0.045, bump_dist=0.00010,
    )
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    vec = MV.obj_vec(nt, mail_root)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 75.0, 5.0
    nt.links.new(vec, noise.inputs["Vector"])

    if not bsdf.inputs["Base Color"].is_linked:
        nt.links.new(MV.mix_node(nt, "RGBA", noise.outputs["Fac"], (0.30, 0.33, 0.38, 1.0), (0.56, 0.60, 0.66, 1.0)), bsdf.inputs["Base Color"])
    if not bsdf.inputs["Roughness"].is_linked:
        nt.links.new(MV.map_range(nt, noise.outputs["Fac"], 0.2, 0.8, 0.16, 0.30), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (("Metallic", 0.96), ("Anisotropic", 0.42), ("Coat Weight", 0.08), ("Coat Roughness", 0.16)))

    # Crisp per-ring metallic Fresnel rim propagation for Beat 1C cyan wave (ZERO milky fog washout!)
    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    nt.links.new(vec, vlen.inputs[0])

    v_wave_p = nt.nodes.new("ShaderNodeValue")
    v_wave_p.name, v_wave_p.outputs[0].default_value = "CyanWaveProgress", 0.0
    v_wave_i = nt.nodes.new("ShaderNodeValue")
    v_wave_i.name, v_wave_i.outputs[0].default_value = "CyanWaveIntensity", 0.0

    rad_front = MV.math_node(nt, "MULTIPLY", v_wave_p.outputs[0], 0.225)
    behind = MV.math_node(nt, "SUBTRACT", rad_front, vlen.outputs["Value"])
    diff_r = MV.math_node(nt, "ABSOLUTE", behind)
    band = MV.map_range(nt, diff_r, 0.000, 0.022, 1.0, 0.0)
    trail = MV.math_node(
        nt, "MULTIPLY",
        MV.map_range(nt, behind, -0.004, 0.014, 0.0, 0.22),
        MV.map_range(nt, behind, 0.016, 0.135, 1.0, 0.06),
    )
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    fres_rim = MV.math_node(nt, "POWER", MV.map_range(nt, lw.outputs["Facing"], 0.16, 0.84, 0.08, 1.0), 1.65, True)
    wave_env = MV.math_node(nt, "MAXIMUM", band, trail, True)
    cyan_mask = MV.math_node(nt, "MULTIPLY", MV.math_node(nt, "MULTIPLY", wave_env, fres_rim, True), v_wave_i.outputs[0], True)
    val_nodes: dict[str, Any] = {"cyan_prog": v_wave_p, "cyan_int": v_wave_i}

    if is_hero_two:
        # Full-body volcanic thermal glow across BOTH Hero_Ring_A & Hero_Ring_B at f=610..740 (ZERO glow at 0036/0588!)
        for inp_n in ("Base Color", "Roughness"):
            if bsdf.inputs[inp_n].is_linked:
                nt.links.remove(bsdf.inputs[inp_n].links[0])
        MV.set_bsdf(bsdf, (
            ("Base Color", (0.055, 0.060, 0.068, 1.0)), ("Metallic", 0.94), ("Roughness", 0.24),
            ("Anisotropic", 0.38), ("Coat Weight", 0.05),
        ))
        v_stress = nt.nodes.new("ShaderNodeValue")
        v_stress.name, v_stress.outputs[0].default_value = "TwoRingStress", 0.0
        val_nodes["stress"] = v_stress

        d_pinch = nt.nodes.new("ShaderNodeVectorMath")
        d_pinch.operation, d_pinch.inputs[1].default_value = "DISTANCE", (0.001, 0.0025, 0.0025)
        nt.links.new(vec, d_pinch.inputs[0])
        d_riv = nt.nodes.new("ShaderNodeVectorMath")
        d_riv.operation, d_riv.inputs[1].default_value = "DISTANCE", (0.0, C.RING_MAJ_R, 0.0)
        nt.links.new(MV.obj_vec(nt, None), d_riv.inputs[0])

        h_pinch = MV.map_range(nt, d_pinch.outputs["Value"], 0.0010, 0.0068, 1.0, 0.0)
        h_riv = MV.map_range(nt, d_riv.outputs["Value"], 0.0006, 0.0042, 0.92, 0.0)
        hotspot = MV.math_node(nt, "MAXIMUM", h_pinch, h_riv, True)
        hot_var = MV.math_node(nt, "MULTIPLY", hotspot, MV.map_range(nt, noise.outputs["Fac"], 0.20, 0.85, 0.82, 1.0), True)

        # AgX volcanic forge: deep cherry-ember limbs -> molten amber-orange -> gold-amber core + cylindrical edge falloff
        mid_col = MV.mix_node(nt, "RGBA", MV.map_range(nt, hot_var, 0.00, 0.58, 0.0, 1.0), (0.75, 0.025, 0.0002, 1.0), (1.0, 0.32, 0.002, 1.0))
        hot_col = MV.mix_node(nt, "RGBA", MV.map_range(nt, hot_var, 0.58, 1.00, 0.0, 1.0), mid_col, (1.0, 0.48, 0.006, 1.0))
        em_col = MV.mix_node(nt, "RGBA", MV.map_range(nt, v_stress.outputs[0], 0.02, 0.16, 0.0, 1.0), (0.004, 0.58, 1.0, 1.0), hot_col)
        raw_str = MV.math_node(nt, "MULTIPLY", v_stress.outputs[0], MV.map_range(nt, hot_var, 0.0, 1.0, 0.42, 5.25))
        stress_str = MV.math_node(nt, "MULTIPLY", raw_str, MV._abs_dot_ni_pow(nt, 1.35))
        em_str = MV.math_node(nt, "MAXIMUM", MV.math_node(nt, "MULTIPLY", cyan_mask, 3.8), stress_str)
        nt.links.new(em_col, bsdf.inputs["Emission Color"])
        nt.links.new(em_str, bsdf.inputs["Emission Strength"])
    else:
        v_dim = nt.nodes.new("ShaderNodeValue")
        v_dim.name, v_dim.outputs[0].default_value = "XRayDimFactor", 0.0
        val_nodes["xray_dim"] = v_dim
        bc_sock = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        dimmed_c = MV.mix_node(nt, "RGBA", MV.math_node(nt, "MULTIPLY", v_dim.outputs[0], 0.58, True), bc_sock, (0.12, 0.135, 0.155, 1.0))
        nt.links.new(dimmed_c, bsdf.inputs["Base Color"])
        bsdf.inputs["Emission Color"].default_value = (0.004, 0.58, 1.0, 1.0)
        nt.links.new(MV.math_node(nt, "MULTIPLY", cyan_mask, 3.8), bsdf.inputs["Emission Strength"])

    return mat, val_nodes


def _build_ballistic_gel_mat(gel_root: Any) -> Any:
    """Crystal-clear optical golden honey-amber 10% ordnance gel (`Trans=1.00, Rough=0.018, IOR=1.385, VolumeAbsorption ONLY`)."""
    mat = bpy.data.materials.new("Mat_CM_Ballistic_Gel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    sh_tr, lp = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeLightPath")
    n_micro, bump = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    n_micro.inputs["Scale"].default_value, n_micro.inputs["Detail"].default_value = 24.0, 3.0
    nt.links.new(MV.obj_vec(nt, gel_root), n_micro.inputs["Vector"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.006, 0.00012
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    MV.set_bsdf(bsdf, (
        ("Base Color", (0.99, 0.92, 0.68, 1.0)), ("Metallic", 0.0), ("Roughness", 0.018),
        ("IOR", 1.385), ("Transmission Weight", 1.00), ("Specular IOR Level", 0.50), ("Coat Weight", 0.0),
    ))
    sh_tr.inputs["Color"].default_value = (0.95, 0.78, 0.36, 1.0)
    mx_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx_sh.inputs[1])
    nt.links.new(sh_tr.outputs["BSDF"], mx_sh.inputs[2])
    nt.links.new(mx_sh.outputs["Shader"], out.inputs["Surface"])

    # Pure golden-honey VolumeAbsorption ONLY (Density=3.6, ZERO VolumeScatter milky fog!)
    vol_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol_abs.inputs["Color"].default_value, vol_abs.inputs["Density"].default_value = (0.92, 0.64, 0.12, 1.0), 3.6
    nt.links.new(vol_abs.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_simple_metal(
    name: str, rgba: tuple[float, float, float, float], rough: float, met: float,
    aniso: float = 0.4, root: Any = None, bump_s: float = 0.06, bump_scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt, bsdf = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
    ns, bump = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 90.0, 5.0
    nt.links.new(MV.obj_vec(nt, root, bump_scale), ns.inputs["Vector"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = bump_s, 0.00022
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, (("Base Color", rgba), ("Metallic", met), ("Roughness", rough), ("Anisotropic", aniso), ("Emission Strength", 0.0)))
    return mat


def _build_sword_blade_mat(_sword_root: Any = None) -> Any:
    """Dark forged brushed carbon steel in object-local coords (`(0.055..0.115), Metallic 0.94, Rough 0.28..0.35`)."""
    mat = bpy.data.materials.new("Mat_CM_Sword_Blade")
    mat.use_nodes = True
    nt, bsdf = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 10.0, 7.0, 0.65
    nt.links.new(MV.obj_vec(nt, None, (44.0, 44.0, 4.0)), ns.inputs["Vector"])
    nt.links.new(MV.mix_node(nt, "RGBA", ns.outputs["Fac"], (0.055, 0.060, 0.068, 1.0), (0.095, 0.102, 0.115, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, ns.outputs["Fac"], 0.18, 0.82, 0.28, 0.35), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.07, 0.00018
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, (("Metallic", 0.94), ("Anisotropic", 0.65), ("Coat Weight", 0.0)))
    return mat


def _build_copper_rifled_mat() -> tuple[Any, Any]:
    """Gleaming 9mm FMJ copper jacket with 6-land rifling + high-contrast axial steel-wire scrape streaks at f>=740."""
    mat = bpy.data.materials.new("Mat_CM_Copper_FMJ")
    mat.use_nodes = True
    nt, bsdf = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    ang = MV.math_node(nt, "ARCTAN2", sep.outputs["Y"], sep.outputs["Z"])
    twist = MV.math_node(nt, "ADD", ang, MV.math_node(nt, "MULTIPLY", sep.outputs["X"], 22.0))
    grooves = MV.map_range(nt, MV.math_node(nt, "SINE", MV.math_node(nt, "MULTIPLY", twist, 6.0)), -0.15, 0.75, 0.0, 1.0)
    rifling = MV.math_node(nt, "MULTIPLY", grooves, MV.map_range(nt, sep.outputs["X"], -0.0055, -0.0036, 1.0, 0.0), True)

    v_scrape = nt.nodes.new("ShaderNodeValue")
    v_scrape.name, v_scrape.outputs[0].default_value = "BulletScrape", 0.0
    ns_sc = nt.nodes.new("ShaderNodeTexNoise")
    ns_sc.inputs["Scale"].default_value, ns_sc.inputs["Detail"].default_value = 38.0, 7.0
    nt.links.new(MV.obj_vec(nt, None, (0.22, 34.0, 34.0)), ns_sc.inputs["Vector"])
    nose_m = MV.map_range(nt, sep.outputs["X"], -0.0108, -0.0008, 0.0, 1.0)
    sc_mask = MV.math_node(nt, "MULTIPLY", MV.math_node(nt, "MULTIPLY", MV.map_range(nt, ns_sc.outputs["Fac"], 0.44, 0.70, 0.0, 1.0), nose_m, True), v_scrape.outputs[0], True)

    cu_col = MV.mix_node(nt, "RGBA", rifling, (0.76, 0.31, 0.10, 1.0), (0.94, 0.46, 0.16, 1.0))
    sc_col = MV.mix_node(nt, "RGBA", MV.map_range(nt, ns_sc.outputs["Fac"], 0.56, 0.76, 0.0, 1.0), (0.26, 0.10, 0.04, 1.0), (0.82, 0.80, 0.76, 1.0))
    nt.links.new(MV.mix_node(nt, "RGBA", sc_mask, cu_col, sc_col), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, MV.math_node(nt, "MAXIMUM", rifling, sc_mask, True), 0.0, 1.0, 0.15, 0.40), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.55, 0.00042
    nt.links.new(MV.math_node(nt, "MAXIMUM", MV.math_node(nt, "MULTIPLY", rifling, 0.55), sc_mask, True), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, (("Metallic", 0.98), ("Anisotropic", 0.52)))
    return mat, v_scrape


def _build_glock_mats(root: Any) -> tuple[Any, Any]:
    """Machined gunmetal steel slide (0.14..0.17, Met 0.92) > dark tactical charcoal VDI-30 polymer (0.014..0.018)."""
    m_sl, m_pl = bpy.data.materials.new("Mat_CM_Pistol_Slide"), bpy.data.materials.new("Mat_CM_Pistol_Poly")
    m_sl.use_nodes = m_pl.use_nodes = True

    nt, bsdf = m_sl.node_tree, m_sl.node_tree.nodes["Principled BSDF"]
    n_s, b_sl = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    n_s.inputs["Scale"].default_value, n_s.inputs["Detail"].default_value = 8.0, 6.0
    b_sl.inputs["Strength"].default_value, b_sl.inputs["Distance"].default_value = 0.05, 0.00010
    nt.links.new(MV.obj_vec(nt, root, (16.0, 150.0, 150.0)), n_s.inputs["Vector"])
    sl_col = MV.mix_node(nt, "RGBA", n_s.outputs["Fac"], (0.140, 0.148, 0.165, 1.0), (0.148, 0.156, 0.170, 1.0))
    sl_col.node.name = "SlideBaseColorMix"
    for src, dst in ((sl_col, bsdf.inputs["Base Color"]), (MV.map_range(nt, n_s.outputs["Fac"], 0.2, 0.8, 0.24, 0.28), bsdf.inputs["Roughness"]), (n_s.outputs["Fac"], b_sl.inputs["Height"]), (b_sl.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(src, dst)
    MV.set_bsdf(bsdf, (("Metallic", 0.92), ("Anisotropic", 0.55), ("Specular IOR Level", 0.50), ("Coat Weight", 0.0), ("Emission Strength", 0.0)))

    nt, bsdf = m_pl.node_tree, m_pl.node_tree.nodes["Principled BSDF"]
    pvec = MV.obj_vec(nt, root)
    n_p, vor, b_pl = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeBump")
    ao, cr, mul_ao = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeMix")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.025
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.0, (0.55, 0.55, 0.55, 1.0)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 1.0, (1.0, 1.0, 1.0, 1.0)
    mul_ao.data_type, mul_ao.blend_type, mul_ao.clamp_factor, mul_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0
    mul_ao.name, mul_ao.inputs[6].default_value = "PolyBaseColorAO", (0.014, 0.015, 0.018, 1.0)
    vor.feature, vor.inputs["Scale"].default_value, n_p.inputs["Scale"].default_value, n_p.inputs["Detail"].default_value = "SMOOTH_F1", 420.0, 420.0, 6.0
    b_pl.inputs["Strength"].default_value, b_pl.inputs["Distance"].default_value = 0.38, 0.00060
    for src, dst in ((pvec, n_p.inputs["Vector"]), (pvec, vor.inputs["Vector"]), (ao.outputs["AO"], cr.inputs["Fac"]), (cr.outputs["Color"], mul_ao.inputs[7])):
        nt.links.new(src, dst)
    peb = MV.math_node(nt, "ADD", MV.math_node(nt, "MULTIPLY", n_p.outputs["Fac"], 0.5), MV.math_node(nt, "MULTIPLY", vor.outputs["Distance"], 0.5), True)
    for src, dst in ((mul_ao.outputs[2], bsdf.inputs["Base Color"]), (MV.map_range(nt, peb, 0.18, 0.84, 0.38, 0.52), bsdf.inputs["Roughness"]), (peb, b_pl.inputs["Height"]), (b_pl.outputs["Normal"], bsdf.inputs["Normal"])):
        nt.links.new(src, dst)
    MV.set_bsdf(bsdf, (("Metallic", 0.0), ("IOR", 1.49), ("Specular IOR Level", 0.58), ("Coat Weight", 0.06), ("Coat Roughness", 0.35), ("Emission Strength", 0.0)))
    return m_sl, m_pl


def _build_gel_bubble_mat() -> Any:
    """Hollow ~90% clear micro-bubble with subtle grazing Glossy + upper-left directional crescent & pinpoint (ZERO 360 ring)."""
    mat = bpy.data.materials.new("Mat_CM_Gel_Bubble")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, tr, gl, em, mx, add_e = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeAddShader"))
    lw, geom, lp, dot_k = (nt.nodes.new(t) for t in ("ShaderNodeLayerWeight", "ShaderNodeNewGeometry", "ShaderNodeLightPath", "ShaderNodeVectorMath"))
    tr.inputs["Color"].default_value, lw.inputs["Blend"].default_value, em.inputs["Color"].default_value, mx.name = (0.96, 0.94, 0.90, 1.0), 0.22, (1.0, 0.95, 0.84, 1.0), "BubbleCoreRimMix"
    gl.distribution, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = "MULTI_GGX", (1.0, 0.97, 0.92, 1.0), 0.035
    dot_k.operation, dot_k.name, dot_k.inputs[1].default_value = "DOT_PRODUCT", "BubbleKeyDot", (-0.5496, -0.4997, 0.6695)
    bf_gl, front_m = MV.mix_node(nt, "FLOAT", geom.outputs["Backfacing"], 1.0, 0.30), MV.math_node(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    fres_gl, fres_cr = MV.math_node(nt, "POWER", lw.outputs["Fresnel"], 3.2, True), MV.math_node(nt, "POWER", lw.outputs["Fresnel"], 3.0, True)
    key_arc = MV.math_node(nt, "POWER", MV.map_range(nt, dot_k.outputs["Value"], 0.25, 0.88, 0.0, 1.0), 1.8, True)
    em_str = MV.math_node(nt, "MULTIPLY", MV.math_node(nt, "ADD", MV.math_node(nt, "MULTIPLY", MV.math_node(nt, "MULTIPLY", key_arc, fres_cr, False), 2.4, False), MV.math_node(nt, "MULTIPLY", MV.map_range(nt, dot_k.outputs["Value"], 0.86, 0.98, 0.0, 1.0), 1.8, False), False), front_m, False)
    for src, dst in ((geom.outputs["Normal"], dot_k.inputs[0]), (em_str, em.inputs["Strength"]), (MV.math_node(nt, "MULTIPLY", MV.map_range(nt, fres_gl, 0.0, 1.0, 0.10, 0.72), bf_gl, True), mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (gl.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], add_e.inputs[0]), (em.outputs["Emission"], add_e.inputs[1]), (MV.build_gel_interior_bypass(nt, lp, add_e.outputs["Shader"]), out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _animate_shader_values(shirt_vals: dict[str, Any], hero_vals: dict[str, Any], scrape_v: Any) -> None:
    frames = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 4)) + [
        1, 224, 228, 260, 360, 435, 495, 534, 584, 588, 606, 628, 640, 660, 695, 712, 738, 740, 742, 772, 790, 840, 875, 960, C.TOTAL_FRAMES,
    ]))
    for f in frames:
        wp, wi, xd, st, sc = C.blade_wave_progress(f), C.blade_wave_intensity(f), C.xray_dim_factor(f), C.two_ring_stress(f), C.bullet_scrape_factor(f)
        for vn, val in (
            (shirt_vals["cyan_prog"], wp), (shirt_vals["cyan_int"], wi), (shirt_vals["xray_dim"], xd),
            (hero_vals["cyan_prog"], wp), (hero_vals["cyan_int"], wi), (hero_vals["stress"], st), (scrape_v, sc),
        ):
            vn.outputs[0].default_value = float(val)
            vn.outputs[0].keyframe_insert("default_value", frame=f)
    for mat_name in ("Mat_CM_Steel_Shirt", "Mat_CM_Hero_TwoRings", "Mat_CM_Copper_FMJ"):
        mat = bpy.data.materials.get(mat_name)
        if mat and mat.node_tree:
            SA.set_fcurve_interp(mat.node_tree, interp="BEZIER", handle_type="AUTO_CLAMPED")


def build_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all Mode D Forge Armory PBR, chainmail Fresnel/stress, tactical Glock, golden honey gel & VFX materials."""
    mail_root, gel_root, stand_root, env_root = local_roots["mail"], local_roots["gel"], local_roots["stand"], local_roots["env"]
    m_shirt, shirt_vals = _build_chainmail_steel_mat("Mat_CM_Steel_Shirt", mail_root, is_hero_two=False)
    m_hero2, hero_vals = _build_chainmail_steel_mat("Mat_CM_Hero_TwoRings", mail_root, is_hero_two=True)
    m_copper, v_scrape = _build_copper_rifled_mat()
    _animate_shader_values(shirt_vals, hero_vals, v_scrape)
    m_gorget = _build_simple_metal("Mat_CM_Gorget_Steel", (0.095, 0.108, 0.125, 1.0), 0.33, 0.94, 0.45, stand_root, 0.06, (28.0, 28.0, 4.0))
    m_stand_steel = _try_pbr_mat("Mat_CM_Stand_Steel", C.ASSET_IDS["pbr_steel"], 2.8, (0.09, 0.10, 0.12, 1.0), 0.96, stand_root, 0.12, 0.00025) or _build_simple_metal("Mat_CM_Stand_Steel", (0.08, 0.09, 0.11, 1.0), 0.38, 0.92, 0.30, stand_root)
    m_oak = _try_pbr_mat("Mat_CM_Oak_Stand", C.ASSET_IDS["pbr_oak"], 2.6, (0.16, 0.095, 0.052, 1.0), 0.94, stand_root, 0.18, 0.0006) or _build_simple_metal("Mat_CM_Oak_Stand", (0.10, 0.06, 0.03, 1.0), 0.72, 0.0, 0.0, stand_root)
    m_stone = _try_pbr_mat("Mat_CM_Armory_Stone", C.ASSET_IDS["pbr_stone"], 1.8, (0.24, 0.26, 0.30, 1.0), 0.96, env_root, 0.25, 0.0012) or _build_simple_metal("Mat_CM_Armory_Stone", (0.08, 0.09, 0.11, 1.0), 0.85, 0.0, 0.0, env_root)
    m_pistol_slide, m_pistol_poly = _build_glock_mats(local_roots["pistol"])
    m_sheared, m_rivet, m_snap_body = MV.build_sheared_and_rivet_mats(mail_root)
    return {
        "mail_shirt": m_shirt, "mail_hero_two": m_hero2, "gorget_steel": m_gorget, "stand_steel": m_stand_steel, "oak_stand": m_oak, "armory_stone": m_stone,
        "ballistic_gel": _build_ballistic_gel_mat(gel_root), "gel_cavity": MV.build_gel_cavity_mat(gel_root), "gel_bubble": _build_gel_bubble_mat(),
        "brand_engrave": _build_simple_metal("Mat_CM_Brand_Engrave", (0.58, 0.60, 0.64, 1.0), 0.38, 0.84, 0.35, stand_root, 0.03),
        "sword_blade": _build_sword_blade_mat(local_roots["sword"]), "leather_grip": MV.build_leather_grip_mat(local_roots["sword"]), "copper_fmj": m_copper,
        "sword_fuller": _build_simple_metal("Mat_CM_Sword_Fuller", (0.060, 0.065, 0.075, 1.0), 0.30, 0.94, 0.50, local_roots["sword"], 0.06),
        "sword_guard": _build_simple_metal("Mat_CM_Sword_Guard", (0.065, 0.072, 0.084, 1.0), 0.32, 0.94, 0.32, local_roots["sword"], 0.10),
        "lead_core": _build_simple_metal("Mat_CM_Lead_Core", (0.10, 0.105, 0.115, 1.0), 0.52, 0.85, 0.16, local_roots["bullet"], 0.15),
        "lead_mushroom": _build_simple_metal("Mat_CM_Lead_Mushroom", (0.13, 0.135, 0.145, 1.0), 0.36, 0.85, 0.22, local_roots["bullet"], 0.16),
        "pistol_slide": m_pistol_slide, "pistol_poly": m_pistol_poly, "sheared_steel_hot": m_sheared, "rivet_steel": m_rivet, "hero_snap_body": m_snap_body,
        "spark_amber": MV.build_spark_streak_mat(),
        "shock_wake": MV.build_shock_wake_mat("Mat_CM_Shock_Wake", local_roots["bullet"], max_alpha=0.11),
        "muzzle_wake": MV.build_shock_wake_mat("Mat_CM_Muzzle_Wake", local_roots["pistol"], max_alpha=0.075),
        **MV.build_muzzle_plume_mats(local_roots["pistol"]),
    }
