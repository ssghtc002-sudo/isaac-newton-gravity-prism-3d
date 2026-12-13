"""molotov_materials.py — Smooth 2K PBR, Glass, Soaked Terry Wick, Gritty Ground & Concrete (Ep #21, <= 350 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import molotov_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.04, 0.04, 0.04, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _bsdf_of(mat: Any) -> tuple[Any, Any, Any]:
    nt = mat.node_tree
    return nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")


def _pbr_mat(
    name: str, source: str, asset_id: str, *, scale: float = 1.0, tint: RGBA | None = None,
    rough_mult: float = 1.0, norm_str: float = 0.55, box: bool = True, coord_obj: Any = None,
    fallback: tuple[str, str] | None = None, fallback_rgba: RGBA = (0.25, 0.25, 0.25, 1.0),
) -> Any:
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0: bpy.data.materials.remove(old)
    maps = _fetch_pbr(source, asset_id, fallback=fallback)
    if maps:
        return cc0.build_pbr_material(name, maps, scale=scale, box_projection=box, box_blend=0.25,
                                      normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj)
    mat, _, bsdf, _ = MV.new_mat(name, principled=True)
    bsdf.inputs["Base Color"].default_value = tint or fallback_rgba
    return mat


def _clamp_rough(nt: Any, bsdf: Any, lo: float, hi: float) -> None:
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket; nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.08, 0.92, lo, hi), inp)
    else:
        inp.default_value = 0.5 * (lo + hi)


def _add_edge_wear(nt: Any, bsdf: Any, edge_rgba: RGBA, ao_rgba: RGBA, wear_max: float = 0.28, ao_dist: float = 0.03) -> None:
    col_inp = bsdf.inputs["Base Color"]
    base_sock = col_inp.links[0].from_socket if col_inp.is_linked else None
    base_val = tuple(col_inp.default_value) if hasattr(col_inp, "default_value") else (0.2, 0.2, 0.2, 1.0)
    if col_inp.is_linked: nt.links.remove(col_inp.links[0])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    crev = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.90, 0.0, 1.0, "SMOOTHSTEP"), ao_rgba, base_val, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, MV.obj_vec(nt, None, (5.5, 5.5, 5.5)), 28.0, detail=6.0, rough=0.60).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.545, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
                     MV.map_range(nt, chip, 0.25, 0.80, 0.05, wear_max), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, base_val, edge_rgba, a_sock=crev), col_inp)


def _add_ground_grit_and_puddles(nt: Any, bsdf: Any, env_root: Any = None, impact_root: Any = None, *, dry_lo: float = 0.58, dry_hi: float = 0.90) -> None:
    """World-anchored grit, damp spots & seamless organic radial noise-masked impact fuel puddle (ZERO box seams)."""
    vec_w = MV.obj_vec(nt, env_root, (1.0, 1.0, 1.0))
    stain = MV.map_range(nt, MV.noise(nt, vec_w, 0.55, detail=7.0, rough=0.68).outputs["Fac"], 0.44, 0.72, 0.0, 0.56, "SMOOTHSTEP")
    cracks = MV.map_range(nt, MV.noise(nt, vec_w, 4.6, detail=8.0, rough=0.72).outputs["Fac"], 0.48, 0.54, 0.0, 0.24, "SMOOTHSTEP")
    # Seamless organic impact fuel puddle centered at (4.95, -0.05, 0) in impact_root local coords (impact_root @ 6.20, 0, 1.48)
    tc_p = nt.nodes.new("ShaderNodeTexCoord"); tc_p.name = "Puddle_Coord"
    if impact_root is not None: tc_p.object = impact_root
    sep_p = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc_p.outputs["Object"], sep_p.inputs["Vector"])
    comb_p = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MV.math_n(nt, "ADD", sep_p.outputs["X"], v1=1.22), comb_p.inputs["X"])
    nt.links.new(MV.math_n(nt, "ADD", sep_p.outputs["Y"], v1=0.04), comb_p.inputs["Y"])
    r_p = MV.vmath(nt, "LENGTH", comb_p.outputs["Vector"])
    pn1 = MV.noise(nt, tc_p.outputs["Object"], 1.55, detail=6.0, rough=0.66).outputs["Fac"]
    pn2 = MV.noise(nt, tc_p.outputs["Object"], 4.40, detail=5.0, rough=0.68).outputs["Fac"]
    r_w = MV.math_n(nt, "ADD", r_p, MV.math_n(nt, "ADD", MV.map_range(nt, pn1, 0.0, 1.0, -0.34, 0.34), MV.map_range(nt, pn2, 0.0, 1.0, -0.14, 0.14)))
    fuel_wet = MV.val_node(nt, "Fuel_Puddle_Wet", 0.0)
    fp_mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, r_w, 0.42, 0.96, 1.0, 0.0, "SMOOTHSTEP"), fuel_wet, clamp=True)
    col_inp = bsdf.inputs["Base Color"]
    src_col = col_inp.links[0].from_socket if col_inp.is_linked else None
    if col_inp.is_linked: nt.links.remove(col_inp.links[0])
    grit_c = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MAXIMUM", stain, cracks, clamp=True), (0.28, 0.29, 0.31, 1.0), (0.045, 0.048, 0.055, 1.0), a_sock=src_col)
    nt.links.new(MV.mix_n(nt, "RGBA", fp_mask, (0.28, 0.29, 0.31, 1.0), (0.38, 0.38, 0.40, 1.0), a_sock=grit_c, blend="MULTIPLY"), col_inp)
    n_p1 = MV.noise(nt, vec_w, 0.36, detail=6.0, rough=0.62).outputs["Fac"]
    n_p2 = MV.noise(nt, vec_w, 1.45, detail=5.0, rough=0.65).outputs["Fac"]
    puddle = MV.map_range(nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", n_p1, v1=0.72), MV.math_n(nt, "MULTIPLY", n_p2, v1=0.28)), 0.56, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    r_inp = bsdf.inputs["Roughness"]
    r_src = r_inp.links[0].from_socket if r_inp.is_linked else None
    if r_inp.is_linked: nt.links.remove(r_inp.links[0])
    base_r = MV.mix_n(nt, "FLOAT", puddle, 0.76, 0.16, a_sock=(MV.map_range(nt, r_src, 0.08, 0.92, dry_lo, dry_hi) if r_src else None), b_sock=MV.map_range(nt, n_p2, 0.25, 0.78, 0.14, 0.20, "SMOOTHSTEP"))
    nt.links.new(MV.mix_n(nt, "FLOAT", fp_mask, 0.76, 0.06, a_sock=base_r), r_inp)
    nt.links.new(MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "MULTIPLY", puddle, v1=0.34), MV.math_n(nt, "MULTIPLY", fp_mask, v1=0.90), clamp=True), bsdf.inputs["Coat Weight"])
    nt.links.new(MV.mix_n(nt, "FLOAT", fp_mask, 0.14, 0.05), bsdf.inputs["Coat Roughness"])
    MV.set_bsdf(bsdf, ((("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))


def bind_material_coord_object(mat: Any, coord_obj: Any, node_name: str = "Scorch_Coord") -> None:
    if mat is None or not mat.use_nodes or mat.node_tree is None or coord_obj is None: return
    node = mat.node_tree.nodes.get(node_name)
    if node is not None and node.type == "TEX_COORD": node.object = coord_obj


def preserve_chainlink_wire_alpha(mat: Any) -> Any:
    if mat is None or not mat.use_nodes or mat.node_tree is None: return mat
    nt = mat.node_tree
    if any(n.type == "LIGHT_PATH" for n in nt.nodes): return mat
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if out is None or bsdf is None or not out.inputs["Surface"].is_linked: return mat
    src_sock = out.inputs["Surface"].links[0].from_socket
    MV.set_bsdf(bsdf, ((("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    nt.links.remove(out.inputs["Surface"].links[0])
    MV.shadow_bypass(nt, src_sock, out)
    return mat


def _build_bottle_glass() -> Any:
    """Deep glossy emerald-green Bordeaux glass (Beer-Lambert absorption + emerald Fresnel rim -> clear X-ray)."""
    mat, nt, bsdf, out = MV.new_mat("Molotov_Green_Glass", principled=True)
    xray = MV.val_node(nt, "XRay_Amount", 0.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.014, 0.00012
    nt.links.new(MV.noise(nt, MV.obj_vec(nt, None, (22.0, 22.0, 22.0)), 9.0, detail=3.0, rough=0.45).outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    lw_g = nt.nodes.new("ShaderNodeLayerWeight"); lw_g.inputs["Blend"].default_value = 0.34
    nt.links.new(MV.mix_n(nt, "RGBA", lw_g.outputs["Facing"], (0.38, 0.82, 0.44, 1.0), (0.04, 0.38, 0.14, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Roughness",), 0.008), (("IOR",), 1.52), (("Transmission Weight", "Transmission"), 1.0),
        (("Specular IOR Level", "Specular"), 0.86), (("Coat Weight",), 0.65), (("Coat Roughness",), 0.006),
    ))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.26
    rim_lin = MV.map_range(nt, lw.outputs["Facing"], 0.18, 0.88, 0.02, 0.94, "SMOOTHSTEP")
    rim_edge = MV.math_n(nt, "MULTIPLY", rim_lin, rim_lin, clamp=True)
    x_rim = nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(x_rim, (
        (("Base Color",), (0.14, 0.72, 0.30, 1.0)), (("Roughness",), 0.010), (("IOR",), 1.52),
        (("Transmission Weight", "Transmission"), 0.94), (("Specular IOR Level", "Specular"), 0.96),
        (("Coat Weight",), 0.94), (("Coat Roughness",), 0.008), (("Emission Color", "Emission"), (0.10, 0.76, 0.32, 1.0)),
    ))
    nt.links.new(MV.math_n(nt, "MULTIPLY", rim_edge, v1=0.22), x_rim.inputs["Emission Strength"])
    tr_clear = nt.nodes.new("ShaderNodeBsdfTransparent"); tr_clear.inputs["Color"].default_value = (0.985, 1.0, 0.985, 1.0)
    mx_xray = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(rim_edge, mx_xray.inputs["Fac"])
    nt.links.new(tr_clear.outputs["BSDF"], mx_xray.inputs[1]); nt.links.new(x_rim.outputs["BSDF"], mx_xray.inputs[2])
    mx_mode = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(xray, mx_mode.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx_mode.inputs[1]); nt.links.new(mx_xray.outputs["Shader"], mx_mode.inputs[2])
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (0.04, 0.38, 0.14, 1.0)
    nt.links.new(MV.mix_n(nt, "FLOAT", xray, 145.0, 6.0), va.inputs["Density"])
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    MV.shadow_bypass(nt, mx_mode.outputs["Shader"], out)
    return mat

def _build_bottle_glass_emboss() -> Any:
    """Crisp frosted specular-bevel emboss ('GOYAL S MO') readable across f=0054, 0300, 0620."""
    mat, nt, bsdf, out = MV.new_mat("Molotov_Glass_Emboss", principled=True)
    xray_fade = MV.val_node(nt, "XRay_Fade", 0.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.42, 0.0005
    nt.links.new(MV.noise(nt, MV.obj_vec(nt, None, (56.0, 56.0, 56.0)), 14.0, detail=4.0, rough=0.48).outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    nt.links.new(MV.mix_n(nt, "RGBA", lw.outputs["Facing"], (0.68, 0.92, 0.66, 1.0), (0.96, 1.0, 0.92, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Roughness",), 0.16), (("IOR",), 1.52), (("Transmission Weight", "Transmission"), 0.52),
        (("Specular IOR Level", "Specular"), 1.0), (("Coat Weight",), 1.0), (("Coat Roughness",), 0.015),
        (("Emission Color", "Emission"), (0.72, 0.96, 0.72, 1.0)),
    ))
    nt.links.new(MV.math_n(nt, "MULTIPLY", lw.outputs["Facing"], v1=0.22), bsdf.inputs["Emission Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", xray_fade, v1=0.35, clamp=True), mx.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat

def _build_gasoline_fuel() -> Any:
    """Clear golden gasoline with VolumeAbsorption amber depth + crisp concave meniscus glint."""
    mat, nt, bsdf, out = MV.new_mat("Molotov_Gasoline_Fuel", principled=True)
    glow = MV.val_node(nt, "Fuel_Glow", 0.04)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.018, 0.00018
    nt.links.new(MV.noise(nt, MV.obj_vec(nt, None, (18.0, 18.0, 12.0)), 7.0, detail=3.0).outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, (
        (("Base Color",), (1.0, 0.86, 0.52, 1.0)), (("Roughness",), 0.008), (("IOR",), 1.48),
        (("Transmission Weight", "Transmission"), 1.0), (("Specular IOR Level", "Specular"), 0.90),
        (("Coat Weight",), 0.86), (("Coat Roughness",), 0.006), (("Emission Color", "Emission"), (1.0, 0.56, 0.06, 1.0)),
    ))
    nt.links.new(glow, bsdf.inputs["Emission Strength"])
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.95, 0.48, 0.04, 1.0), 3.6
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_cotton_wick() -> Any:
    """Woven terry/burlap rag (Roughness 0.85-0.95, norm 2.6, sheen 0.48) with wet lower tail & charred tip."""
    mat = _pbr_mat("Mat_Cotton_Wick", "polyhaven", "terry_cloth", scale=48.0,
                   tint=(0.64, 0.48, 0.28, 1.0), norm_str=2.6, fallback=("ambientcg", "Fabric080"))
    nt, bsdf, _ = _bsdf_of(mat)
    _clamp_rough(nt, bsdf, 0.85, 0.95)
    MV.set_bsdf(bsdf, ((("Sheen Weight",), 0.48), (("Sheen Roughness",), 0.62), (("Sheen Tint",), (0.38, 0.26, 0.14, 1.0))))
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.name = "Wick_Coord"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    n_edge = MV.noise(nt, tc.outputs["Object"], 42.0, detail=6.0, rough=0.70).outputs["Fac"]
    z_jit = MV.math_n(nt, "ADD", sep.outputs["Z"], MV.map_range(nt, n_edge, 0.0, 1.0, -0.008, 0.008))
    damp_fac = MV.map_range(nt, z_jit, -0.22, 0.036, 0.80, 0.14, "SMOOTHSTEP")
    char_fac = MV.map_range(nt, z_jit, 0.044, 0.078, 0.0, 1.0, "SMOOTHSTEP")
    col_inp = bsdf.inputs["Base Color"]
    src_col = col_inp.links[0].from_socket if col_inp.is_linked else None
    if col_inp.is_linked: nt.links.remove(col_inp.links[0])
    amber_cloth = MV.mix_n(nt, "RGBA", damp_fac, (0.60, 0.44, 0.25, 1.0), (0.20, 0.11, 0.03, 1.0), a_sock=src_col)
    nt.links.new(MV.mix_n(nt, "RGBA", char_fac, (0.48, 0.32, 0.16, 1.0), (0.010, 0.009, 0.008, 1.0), a_sock=amber_cloth), col_inp)
    nt.links.new(MV.math_n(nt, "MULTIPLY", damp_fac, v1=0.42), bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.20
    ember_band = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, z_jit, 0.052, 0.074, 0.0, 1.0, "SMOOTHSTEP"),
                           MV.map_range(nt, z_jit, 0.078, 0.096, 1.0, 0.22, "SMOOTHSTEP"), clamp=True)
    cap_rise = MV.val_node(nt, "Capillary_Rise", 0.0)
    cap_top = MV.mix_n(nt, "FLOAT", cap_rise, -0.185, 0.025)
    cap_band = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, z_jit, -0.225, -0.135, 0.0, 1.0, "SMOOTHSTEP"),
                         MV.map_range(nt, MV.math_n(nt, "SUBTRACT", z_jit, cap_top), -0.022, 0.012, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    cap_em = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", cap_band, cap_rise, clamp=True), v1=1.35)
    glow = MV.val_node(nt, "Wick_Glow", 2.1)
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), (1.0, 0.36, 0.016, 1.0)),))
    nt.links.new(MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", ember_band, glow), cap_em), bsdf.inputs["Emission Strength"])
    return mat

def _build_concrete_target_wall(impact_root: Any) -> Any:
    """Cracked concrete test wall with high-contrast glossy Wet_Mask splatter + gravity drip streaks & Scorch_Mask."""
    mat = _pbr_mat("Mat_Concrete_Target_Wall", "polyhaven", "cracked_concrete_wall", scale=0.58,
                   tint=(0.64, 0.63, 0.61, 1.0), norm_str=0.92, fallback=("polyhaven", "concrete_wall_006"))
    nt, bsdf, _ = _bsdf_of(mat); _clamp_rough(nt, bsdf, 0.62, 0.90)
    MV.set_bsdf(bsdf, ((("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.name = "Scorch_Coord"
    if impact_root is not None: tc.object = impact_root
    wet_val, scorch_val = MV.val_node(nt, "Wet_Mask", 0.0), MV.val_node(nt, "Scorch_Mask", 0.0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    dist = MV.vmath(nt, "LENGTH", tc.outputs["Object"])
    w_n1 = MV.noise(nt, tc.outputs["Object"], 2.8, detail=7.0, rough=0.68).outputs["Fac"]
    w_n2 = MV.noise(nt, tc.outputs["Object"], 8.5, detail=6.0, rough=0.72).outputs["Fac"]
    dist_w = MV.math_n(nt, "ADD", dist, MV.math_n(nt, "ADD", MV.map_range(nt, w_n1, 0.0, 1.0, -0.46, 0.46), MV.map_range(nt, w_n2, 0.0, 1.0, -0.18, 0.18)))
    splat = MV.map_range(nt, dist_w, 0.35, 1.32, 1.0, 0.0, "SMOOTHSTEP")
    # Gravity drip streaks running vertically downward from impact (Z < +0.16 down to floor, |Y| < 1.15m)
    mp_d = nt.nodes.new("ShaderNodeMapping"); mp_d.inputs["Scale"].default_value = (1.0, 7.2, 0.42)
    nt.links.new(tc.outputs["Object"], mp_d.inputs["Vector"])
    drip_n = MV.map_range(nt, MV.noise(nt, mp_d.outputs["Vector"], 2.6, detail=6.0, rough=0.66).outputs["Fac"], 0.54, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    drip_env = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], -1.48, 0.16, 0.65, 1.0, "SMOOTHSTEP"),
                         MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.08, 0.24, 1.0, 0.0, "SMOOTHSTEP"),
                                   MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Y"]), 0.25, 1.15, 1.0, 0.0, "SMOOTHSTEP")), clamp=True)
    wet_zone = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", splat, MV.math_n(nt, "MULTIPLY", drip_n, drip_env), clamp=True), wet_val, clamp=True)
    rad_scorch = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, dist_w, 0.22, 2.15, 1.0, 0.0, "SMOOTHSTEP"), scorch_val, clamp=True)
    col_inp = bsdf.inputs["Base Color"]
    src_col = col_inp.links[0].from_socket if col_inp.is_linked else None
    if col_inp.is_linked: nt.links.remove(col_inp.links[0])
    wet_col = MV.mix_n(nt, "RGBA", wet_zone, (0.35, 0.35, 0.35, 1.0), (0.38, 0.38, 0.40, 1.0), a_sock=src_col, blend="MULTIPLY")
    nt.links.new(MV.mix_n(nt, "RGBA", rad_scorch, (0.35, 0.35, 0.35, 1.0), (0.014, 0.013, 0.012, 1.0), a_sock=wet_col), col_inp)
    r_inp = bsdf.inputs["Roughness"]
    r_src = r_inp.links[0].from_socket if r_inp.is_linked else None
    if r_inp.is_linked: nt.links.remove(r_inp.links[0])
    nt.links.new(MV.mix_n(nt, "FLOAT", wet_zone, 0.78, 0.08, a_sock=r_src), r_inp)
    nt.links.new(MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "MULTIPLY", wet_zone, v1=0.90), MV.math_n(nt, "MULTIPLY", rad_scorch, v1=0.45), clamp=True), bsdf.inputs["Coat Weight"])
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    return mat

def _build_asphalt_pad(env_root: Any, impact_root: Any) -> Any:
    mat = _pbr_mat("Mat_ProvingYard_Asphalt", "polyhaven", "asphalt_02", scale=0.65,
                   tint=(0.44, 0.46, 0.50, 1.0), norm_str=0.78, box=True, coord_obj=env_root, fallback=("ambientcg", "Asphalt031"))
    nt, bsdf, _ = _bsdf_of(mat); _add_ground_grit_and_puddles(nt, bsdf, env_root, impact_root, dry_lo=0.58, dry_hi=0.90)
    return mat

def _build_concrete_apron(env_root: Any, impact_root: Any) -> Any:
    mat = _pbr_mat("Mat_Concrete_Apron", "polyhaven", "asphalt_02", scale=0.65,
                   tint=(0.45, 0.47, 0.51, 1.0), norm_str=0.78, box=True, coord_obj=env_root, fallback=("ambientcg", "Asphalt031"))
    nt, bsdf, _ = _bsdf_of(mat); _add_ground_grit_and_puddles(nt, bsdf, env_root, impact_root, dry_lo=0.58, dry_hi=0.90)
    return mat

def _build_launcher_steel(brushed: bool = False) -> Any:
    if brushed:
        mat = _pbr_mat("Mat_Launcher_Brushed_Steel", "ambientcg", "Metal038", scale=5.5,
                       tint=(0.46, 0.50, 0.54, 1.0), norm_str=0.38, fallback=("ambientcg", "Metal049A"))
        nt, bsdf, _ = _bsdf_of(mat); _clamp_rough(nt, bsdf, 0.16, 0.28)
        MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.55)))
        return mat
    mat = _pbr_mat("Mat_Launcher_Parkerized_Steel", "ambientcg", "Metal049A", scale=4.5,
                   tint=(0.12, 0.14, 0.17, 1.0), norm_str=0.52, fallback=("ambientcg", "Metal038"))
    nt, bsdf, _ = _bsdf_of(mat); _clamp_rough(nt, bsdf, 0.28, 0.44)
    _add_edge_wear(nt, bsdf, (0.42, 0.46, 0.50, 1.0), (0.03, 0.035, 0.04, 1.0), wear_max=0.30)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.44), (("Specular IOR Level", "Specular"), 0.58)))
    return mat

def _build_fence_galv_steel() -> Any:
    mat = _pbr_mat("Mat_Fence_Galv_Steel", "ambientcg", "Metal049A", scale=3.2,
                   tint=(0.14, 0.16, 0.19, 1.0), norm_str=0.50, fallback=("ambientcg", "Metal038"))
    nt, bsdf, _ = _bsdf_of(mat); _clamp_rough(nt, bsdf, 0.42, 0.60)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.85), (("Sheen Weight",), 0.0)))
    return mat

def _build_floodlight_glass() -> Any:
    mat, nt, bsdf, out = MV.new_mat("Mat_Floodlight_Glass", principled=True)
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.98, 0.88, 0.72, 1.0)), (("Roughness",), 0.08),
        (("Emission Color", "Emission"), (1.0, 0.68, 0.30, 1.0)), (("Emission Strength",), 7.5),
    ))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def _build_wall_stencil_paint() -> Any:
    """Crisp off-white painted wall stencil (`(0.86, 0.85, 0.81)`, `Emission=0.0`, weathered grain)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Wall_Stencil_Paint", principled=True)
    n_wear = MV.noise(nt, MV.obj_vec(nt, None, (6.0, 6.0, 6.0)), 14.0, detail=5.0, rough=0.65).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n_wear, 0.35, 0.72, 0.0, 1.0), (0.86, 0.85, 0.81, 1.0), (0.64, 0.63, 0.60, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.84), (("Emission Strength",), 0.0), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    return mat

def build_molotov_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    impact_root, env_root = MV.pick_root(local_roots, "impact", "wall"), MV.pick_root(local_roots, "env")
    sandbag = _pbr_mat("Mat_Sandbag_Burlap", "polyhaven", "rough_linen", scale=5.5,
                       tint=(0.56, 0.48, 0.36, 1.0), norm_str=0.80, fallback=("ambientcg", "Fabric080"))
    nt_s, bsdf_s, _ = _bsdf_of(sandbag); _clamp_rough(nt_s, bsdf_s, 0.82, 0.94); MV.set_bsdf(bsdf_s, ((("Sheen Weight",), 0.14), (("Sheen Tint",), DARK_SHEEN)))
    pilaster = _pbr_mat("Mat_Concrete_Pilaster", "polyhaven", "concrete_wall_006", scale=0.62,
                        tint=(0.58, 0.58, 0.56, 1.0), norm_str=0.76, fallback=("ambientcg", "Concrete033"))
    hazard = _pbr_mat("Mat_Range_Hazard_Steel", "ambientcg", "Metal049A", scale=4.2,
                      tint=(0.20, 0.22, 0.25, 1.0), norm_str=0.42, fallback=("ambientcg", "Metal038"))
    nt_h, bsdf_h, _ = _bsdf_of(hazard); _clamp_rough(nt_h, bsdf_h, 0.28, 0.44); MV.set_bsdf(bsdf_h, ((("Metallic",), 0.88),))
    drum = _pbr_mat("Mat_Dark_Steel_Drum", "ambientcg", "PaintedMetal006", scale=3.2,
                    tint=(0.11, 0.14, 0.17, 1.0), norm_str=0.48, fallback=("ambientcg", "Metal049A"))
    nt_d, bsdf_d, _ = _bsdf_of(drum); _clamp_rough(nt_d, bsdf_d, 0.32, 0.54); MV.set_bsdf(bsdf_d, ((("Metallic",), 0.72),))
    mats: dict[str, Any] = {
        "bottle_glass": _build_bottle_glass(), "bottle_glass_emboss": _build_bottle_glass_emboss(),
        "gasoline_fuel": _build_gasoline_fuel(), "cotton_wick": _build_cotton_wick(),
        "concrete_target_wall": _build_concrete_target_wall(impact_root), "concrete_pilaster": pilaster,
        "concrete_apron": _build_concrete_apron(env_root, impact_root), "asphalt_pad": _build_asphalt_pad(env_root, impact_root),
        "sandbag_burlap": sandbag, "launcher_steel": _build_launcher_steel(brushed=False),
        "launcher_machined": _build_launcher_steel(brushed=True), "fence_galv_steel": _build_fence_galv_steel(),
        "hazard_paint": hazard, "dark_steel_drum": drum,
        "floodlight_glass": _build_floodlight_glass(), "wall_stencil_paint": _build_wall_stencil_paint(),
    }
    mats.update(MV.build_vfx_materials(local_roots))
    return mats
