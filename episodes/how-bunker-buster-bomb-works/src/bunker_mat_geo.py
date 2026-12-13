"""bunker_mat_geo.py — Anti-Tile Poured Concrete (Tie-Holes + Aggregate), Bedrock Strata & Sharp Desert PBR (<= 270 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import bunker_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA


def _inject_anti_tile_warp(
    nt: Any, coord_obj: Any, *, warp_scale: float = 0.065, warp_amp: float = 2.4,
    rot_y_deg: float = 0.0, offset: tuple[float, float, float] = (3.7, 1.4, -2.6),
) -> None:
    """Eliminate repeating box-mapped rock/concrete tiling & Rorschach seams via asymmetric offset + 3D domain warp."""
    mapping = next((n for n in nt.nodes if n.type == "MAPPING"), None)
    if mapping is None:
        return
    mapping.inputs["Location"].default_value = offset
    if abs(rot_y_deg) > 1e-4:
        mapping.inputs["Rotation"].default_value = (0.0, math.radians(rot_y_deg), math.radians(rot_y_deg * 0.4))
    vec_in = mapping.inputs["Vector"]
    base_vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    warp_lo = MV.noise(nt, base_vec, warp_scale, detail=3.5, rough=0.58, dist=0.35).outputs["Color"]
    warp_hi = MV.noise(nt, base_vec, warp_scale * 2.7, detail=4.0, rough=0.62, dist=0.25).outputs["Color"]
    d_lo = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", warp_lo, vec1=(0.5, 0.5, 0.5)), scale=warp_amp)
    d_hi = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", warp_hi, vec1=(0.5, 0.5, 0.5)), scale=warp_amp * 0.35)
    warped = MV.vmath(nt, "ADD", MV.vmath(nt, "ADD", base_vec, s1=d_lo), s1=d_hi)
    for lk in list(vec_in.links):
        nt.links.remove(lk)
    nt.links.new(warped, vec_in)


def _new_pbr_base(
    name: str, maps: dict[str, Path], *, scale: float = 1.0, box: bool = True,
    norm_str: float = 0.65, tint: RGBA | None = None, coord_obj: Any = None,
) -> tuple[bpy.types.Material, Any, Any, Any]:
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(
        name, maps, scale=scale, box_projection=box, box_blend=0.35,
        normal_strength=norm_str, roughness_mult=1.0, tint_rgba=tint, coord_object=coord_obj,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    return mat, nt, bsdf, out


def _remap_roughness(nt: Any, bsdf: Any, rng: tuple[float, float], vec_sock: Any, *, macro_breakup: bool = False) -> None:
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        r_sock = MV.map_range(nt, src, 0.14, 0.86, rng[0], rng[1])
    else:
        n_s = MV.noise(nt, vec_sock, 110.0, detail=6.0).outputs["Fac"]
        r_sock = MV.map_range(nt, n_s, 0.20, 0.80, rng[0], rng[1])
    if macro_breakup:
        mac = MV.noise(nt, vec_sock, 0.42, detail=5.0, rough=0.62, dist=0.40).outputs["Fac"]
        delta = MV.map_range(nt, mac, 0.25, 0.78, -0.09, 0.08)
        r_sock = MV.math_n(nt, "ADD", r_sock, delta, clamp=True)
    nt.links.new(r_sock, inp)


def _blend_dual_sample(nt: Any, bsdf: Any, maps: dict[str, Path], coord_obj: Any, tint: RGBA, scale: float, *, rot_deg: float = -28.0) -> None:
    """Blend a second rotated/offset 2K albedo sample via macro noise to kill 100% of repeating square tiling seams."""
    albedo_p = maps.get("albedo")
    bc_inp = bsdf.inputs["Base Color"]
    if not albedo_p or not bc_inp.is_linked:
        return
    src_a = bc_inp.links[0].from_socket
    nt.links.remove(bc_inp.links[0])
    base_v = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Location"].default_value = (-7.3, 4.1, 5.8)
    mp2.inputs["Rotation"].default_value = (math.radians(6.0), math.radians(rot_deg), math.radians(19.0))
    mp2.inputs["Scale"].default_value = (scale * 0.63, scale * 0.63, scale * 0.71)
    nt.links.new(base_v, mp2.inputs["Vector"])
    tex2 = nt.nodes.new("ShaderNodeTexImage")
    tex2.image = bpy.data.images.load(str(albedo_p), check_existing=True)
    tex2.image.colorspace_settings.name = "sRGB"
    tex2.projection, tex2.projection_blend = "BOX", 0.35
    nt.links.new(mp2.outputs["Vector"], tex2.inputs["Vector"])
    mx_t = nt.nodes.new("ShaderNodeMix")
    mx_t.data_type, mx_t.blend_type, mx_t.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
    mx_t.inputs[7].default_value = tint
    nt.links.new(tex2.outputs["Color"], mx_t.inputs[6])
    blend_m = MV.map_range(nt, MV.noise(nt, base_v, 0.11, detail=4.5, rough=0.60, dist=0.55).outputs["Fac"], 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    blended = MV.mix_n(nt, "RGBA", blend_m, tint, tint, a_sock=src_a, b_sock=mx_t.outputs[2])
    nt.links.new(blended, bc_inp)


def _wire_formwork_tie_holes(nt: Any, bsdf: Any, vec: Any) -> None:
    """Subtle authentic recessed circular concrete formwork tie-holes on interior walls (ZERO cutaway cross-section dots!)."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    mx = MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MODULO", MV.math_n(nt, "ADD", sep.outputs["X"], v1=40.45), v1=1.85), v1=0.925)
    mz = MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MODULO", MV.math_n(nt, "ADD", sep.outputs["Z"], v1=50.32), v1=1.35), v1=0.675)
    dist = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", mx, mx), MV.math_n(nt, "MULTIPLY", mz, mz)))
    hole_raw = MV.map_range(nt, dist, 0.018, 0.044, 1.0, 0.0, "SMOOTHSTEP")
    keep = MV.map_range(nt, MV.noise(nt, vec, 0.35, detail=2.0).outputs["Fac"], 0.28, 0.65, 0.0, 1.0, "SMOOTHSTEP")
    hole = MV.math_n(nt, "MULTIPLY", hole_raw, keep, clamp=True)
    if bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", hole, (0.35, 0.35, 0.34, 1.0), (0.045, 0.043, 0.040, 1.0), a_sock=src), bsdf.inputs["Base Color"])
    n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=hole), bsdf, 0.72, 0.022, normal_in=n_in)


def _wire_breach_scorch_and_cracks(nt: Any, bsdf: Any, vec: Any) -> None:
    """Dark blast scorching & fine hairline stress cracks near vertical breach shaft (|X|<1.75m, organic noise breakup)."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    abs_x = MV.math_n(nt, "ABSOLUTE", sep.outputs["X"])
    n_sc = MV.domain_warped_noise(nt, vec, 0.45, 0.35, 1.65, detail=6.0, rough=0.68, dist=0.85)
    prox = MV.map_range(nt, abs_x, 0.24, 1.85, 1.0, 0.0, "SMOOTHSTEP")
    scorch = MV.math_n(nt, "MULTIPLY", prox, MV.map_range(nt, n_sc, 0.28, 0.78, 0.18, 0.72, "SMOOTHSTEP"), clamp=True)
    crk_n = MV.domain_warped_noise(nt, vec, 1.35, 0.22, 4.4, detail=7.0, rough=0.72, dist=0.90)
    crk = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, abs_x, 0.20, 2.40, 1.0, 0.18, "SMOOTHSTEP"),
        MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", crk_n, v1=0.50)), 0.0, 0.018, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    if bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        c1 = MV.mix_n(nt, "RGBA", scorch, (0.24, 0.23, 0.22, 1.0), (0.055, 0.050, 0.045, 1.0), a_sock=src)
        c2 = MV.mix_n(nt, "RGBA", crk, (0.24, 0.23, 0.22, 1.0), (0.032, 0.030, 0.028, 1.0), a_sock=c1)
        nt.links.new(c2, bsdf.inputs["Base Color"])
    n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=crk), bsdf, 0.68, 0.016, normal_in=n_in)


def build_geology_pbr(
    name: str, maps: dict[str, Path], tint: RGBA, *, scale: float, box: bool = True,
    norm_str: float = 0.85, rough_rng: tuple[float, float] = (0.78, 0.96),
    stratified: bool = False, coord_obj: Any = None, spec_lvl: float = 0.14,
    extra_rock_bump: bool = False, anti_tile: bool = False, tie_holes: bool = False,
    aggregate_bump: bool = False, breach_scorch: bool = False, alt_maps: dict[str, Path] | None = None,
    wave_weight: float = 0.46,
) -> bpy.types.Material:
    """2K PBR weathered concrete/bedrock/desert shader with dual-sample anti-tiling, macro grime, breach scorch & aggregate bump."""
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=box, norm_str=norm_str, tint=tint, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    if anti_tile:
        _inject_anti_tile_warp(
            nt, coord_obj,
            warp_scale=0.058 if stratified else 0.11,
            warp_amp=2.65 if stratified else 0.85,
            rot_y_deg=8.5 if stratified else 11.0,
            offset=(4.3, 1.7, -2.9) if stratified else (2.3, -1.7, 1.1),
        )
        _blend_dual_sample(nt, bsdf, alt_maps or maps, coord_obj, tint, scale, rot_deg=-28.0 if stratified else 37.0)
    _remap_roughness(nt, bsdf, rough_rng, vec, macro_breakup=True)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), spec_lvl), (("Coat Weight",), 0.0)))

    if (stratified or anti_tile) and bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        tilted = nt.nodes.new("ShaderNodeMapping")
        tilted.inputs["Location"].default_value = (5.4, -2.1, 3.3)
        tilted.inputs["Rotation"].default_value = (0.0, math.radians(9.5), math.radians(11.0))
        tilted.inputs["Scale"].default_value = (0.20, 0.22, 0.92 if wave_weight > 0.2 else 0.34)
        nt.links.new(vec, tilted.inputs["Vector"])
        macro = MV.noise(nt, tilted.outputs["Vector"], 0.16, detail=5.5, rough=0.64, dist=0.65).outputs["Fac"]
        med = MV.noise(nt, vec, 0.52, detail=6.5, rough=0.70, dist=0.45).outputs["Fac"]
        patch = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", macro, v1=0.58), MV.math_n(nt, "MULTIPLY", med, v1=0.42))
        if stratified and wave_weight > 1e-3:
            wv = nt.nodes.new("ShaderNodeTexWave")
            wv.wave_type, wv.bands_direction = "BANDS", "Z"
            wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 0.22, 7.8, 7.0
            nt.links.new(tilted.outputs["Vector"], wv.inputs["Vector"])
            fac = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", wv.outputs["Fac"], v1=float(wave_weight)), MV.math_n(nt, "MULTIPLY", patch, v1=1.0 - float(wave_weight)))
        else:
            fac = patch
        var_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, fac, 0.18, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.48, 0.46, 0.44, 1.0), (1.14, 1.11, 1.06, 1.0))
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.76
        nt.links.new(src, mx.inputs[6])
        nt.links.new(var_col, mx.inputs[7])
        col_out = mx.outputs[2]
        if stratified:
            sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(vec, sep_z.inputs["Vector"])
            z_dark = MV.map_range(nt, sep_z.outputs["Z"], -24.0, -2.0, 0.78, 1.06, "SMOOTHSTEP")
            mx_z = nt.nodes.new("ShaderNodeMix")
            mx_z.data_type, mx_z.blend_type, mx_z.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
            nt.links.new(col_out, mx_z.inputs[6])
            nt.links.new(MV.mix_n(nt, "RGBA", z_dark, (0.76, 0.72, 0.68, 1.0), (1.06, 1.04, 1.00, 1.0)), mx_z.inputs[7])
            col_out = mx_z.outputs[2]
        nt.links.new(col_out, bsdf.inputs["Base Color"])

    if breach_scorch:
        _wire_breach_scorch_and_cracks(nt, bsdf, vec)
    if tie_holes:
        _wire_formwork_tie_holes(nt, bsdf, vec)
    if aggregate_bump:
        agg_lo = MV.noise(nt, vec, 11.5, detail=8.0, rough=0.78).outputs["Fac"]
        agg_hi = MV.noise(nt, vec, 42.0, detail=9.0, rough=0.84).outputs["Fac"]
        agg = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", agg_lo, v1=0.55), MV.math_n(nt, "MULTIPLY", agg_hi, v1=0.45))
        n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, agg, bsdf, 0.72, 0.018, normal_in=n_in)
    if extra_rock_bump:
        rk = MV.domain_warped_noise(nt, MV.obj_vec(nt, coord_obj, (0.92, 0.92, 1.15)), 1.6, 0.20, 6.2, detail=8.5, rough=0.78, dist=0.72)
        n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, rk, bsdf, 0.92, 0.032, normal_in=n_in)
    return mat


def build_weathered_roof_apron(maps: dict[str, Path], coord_obj: Any, scorch_root: Any = None) -> bpy.types.Material:
    """Mid-dark weathered poured concrete (`concrete_wall_006` matching 0520..1605) + radial dark charcoal blast-scorch ring (0148!)."""
    tint_c: RGBA = (0.22, 0.215, 0.208, 1.0)
    mat, nt, bsdf, _ = _new_pbr_base(
        "Mat_Bunker_Roof_Apron", maps, scale=0.38, box=True, norm_str=1.12,
        tint=tint_c, coord_obj=coord_obj,
    )
    _inject_anti_tile_warp(nt, coord_obj, warp_scale=0.14, warp_amp=0.85, rot_y_deg=14.0, offset=(2.7, -1.9, 0.4))
    _blend_dual_sample(nt, bsdf, maps, coord_obj, tint_c, 0.38, rot_deg=41.0)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))

    stains = MV.noise(nt, vec, 0.28, detail=6.0, rough=0.66, dist=0.55).outputs["Fac"]
    grit = MV.noise(nt, vec, 24.0, detail=9.0, rough=0.84).outputs["Fac"]
    crack_n = MV.domain_warped_noise(nt, vec, 1.10, 0.22, 3.6, detail=7.0, rough=0.72, dist=0.95)
    crack_line = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", crack_n, v1=0.50)), 0.0, 0.022, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    dust_patch = MV.map_range(nt, MV.noise(nt, vec, 0.48, detail=6.0, rough=0.70, dist=0.45).outputs["Fac"], 0.56, 0.84, 0.0, 0.22, "SMOOTHSTEP")

    bc_inp = bsdf.inputs["Base Color"]
    base_col = bc_inp.links[0].from_socket if bc_inp.is_linked else None
    if bc_inp.is_linked:
        nt.links.remove(bc_inp.links[0])
    stain_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, stains, 0.22, 0.76, 0.0, 1.0, "SMOOTHSTEP"), (0.52, 0.51, 0.49, 1.0), (1.10, 1.08, 1.04, 1.0))
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.85
    if base_col is not None: nt.links.new(base_col, mx.inputs[6])
    else: mx.inputs[6].default_value = tint_c
    nt.links.new(stain_col, mx.inputs[7])
    c1 = MV.mix_n(nt, "RGBA", dust_patch, (0.20, 0.195, 0.188, 1.0), (0.25, 0.21, 0.165, 1.0), a_sock=mx.outputs[2])
    c2 = MV.mix_n(nt, "RGBA", crack_line, (0.20, 0.195, 0.188, 1.0), (0.032, 0.030, 0.028, 1.0), a_sock=c1)
    if scorch_root is not None:
        s_vec = MV.obj_vec(nt, scorch_root, (1.0, 1.0, 1.0))
        s_dist = MV.vmath(nt, "LENGTH", s_vec)
        s_turb = MV.domain_warped_noise(nt, s_vec, 1.6, 0.20, 5.2, detail=6.0, rough=0.68, dist=0.95)
        s_ring = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, s_dist, 0.95, 3.45, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        s_mask = MV.math_n(nt, "MULTIPLY", s_ring, MV.map_range(nt, s_turb, 0.18, 0.78, 0.48, 0.92, "SMOOTHSTEP"), clamp=True)
        c2 = MV.mix_n(nt, "RGBA", s_mask, (0.20, 0.195, 0.188, 1.0), (0.018, 0.016, 0.014, 1.0), a_sock=c2)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, False, 0.38
    c3 = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.20, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.045, 0.042, 0.040, 1.0), (0.22, 0.215, 0.208, 1.0), b_sock=c2)
    nt.links.new(c3, bc_inp)

    _remap_roughness(nt, bsdf, (0.82, 0.97), vec, macro_breakup=True)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Coat Weight",), 0.0)))
    bump_h = MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", grit, v1=0.55), MV.math_n(nt, "MULTIPLY", crack_line, v1=0.88))
    n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, bump_h, bsdf, 0.96, 0.024, normal_in=n_in)
    return mat


def build_caged_bulb_glass() -> bpy.types.Material:
    mat, nt, bsdf, out = MV.new_mat("Mat_Bunker_Tungsten_Bulb", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (1.0, 0.86, 0.60, 1.0)), (("Roughness",), 0.14), (("Emission Color",), (1.0, 0.72, 0.30, 1.0)), (("Emission Strength",), 14.0)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat
