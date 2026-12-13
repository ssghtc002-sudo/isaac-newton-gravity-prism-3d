"""c4_materials.py — Real Smooth 2K PBR & RDX Crystal Lattice Materials for Ep S2-22 (Blender 5.3, <= 350 lines).

Uses `cc0_assets.build_pbr_material` across all 2K PBR surfaces (ZERO diamond-plate or banned metal IDs:
strictly AmbientCG `Metal017`/`Metal038`/`Metal009`/`Metal049A`/`Metal046B`, `Fabric018`, `Plastic012A`/`Plastic013A`,
`Concrete031`/`Concrete036`, Poly Haven `rusty_metal_02`/`rusty_metal_04`, `concrete_floor_worn_001`,
`cracked_concrete_wall`, `hessian_230`, `aerial_rocks_04`, `sandy_gravel_02`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import c4_contract as C
import c4_mat_fireball as FB
import c4_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.045, 0.050, 0.042, 1.0)
DARK_SPEC: RGBA = (0.18, 0.18, 0.17, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _base_pbr(
    name: str, src: str, aid: str, fb: tuple[str, str] | None, *,
    scale: float, box: bool, tint: RGBA, fallback: RGBA, rough_mult: float = 1.0, normal_str: float = 0.80, coord_obj: Any = None,
) -> tuple[bpy.types.Material, Any, Any, Any]:
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    maps = _fetch_pbr(src, aid, fb)
    if maps:
        mat = cc0.build_pbr_material(name=name, maps=maps, scale=scale, box_projection=box, box_blend=0.25, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj)
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bc_in = bsdf.inputs["Base Color"]
        return mat, nt, bsdf, (bc_in.links[0].from_socket if bc_in.is_linked else None)
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    bsdf.inputs["Base Color"].default_value = fallback
    return mat, nt, bsdf, None


def _remap_roughness(nt: Any, bsdf: Any, lo: float, hi: float, vec: Any) -> None:
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        src_sock = r_in.links[0].from_socket
        nt.links.remove(r_in.links[0])
        nt.links.new(MV.map_range(nt, src_sock, 0.10, 0.90, lo, hi), r_in)
    else:
        nt.links.new(MV.map_range(nt, MV.noise(nt, vec, 95.0, detail=6.0, rough=0.60).outputs["Fac"], 0.20, 0.80, lo, hi), r_in)


def _add_cavity_and_edge_wear(nt: Any, bsdf: Any, base_sock: Any, vec: Any, fallback: RGBA, edge_rgba: RGBA | None = None, ao_dist: float = 0.028) -> Any:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (fallback[0] * 0.44, fallback[1] * 0.44, fallback[2] * 0.44, 1.0)
    col_s = MV.mix_n(nt, "RGBA", ao_fac, dark_c, fallback, b_sock=base_sock)
    if edge_rgba is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MV.noise(nt, vec, 155.0, detail=6.0, rough=0.62).outputs["Fac"]
        wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.555, 0.618, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.28, 0.84, 0.08, 0.34), clamp=True)
        col_s = MV.mix_n(nt, "RGBA", wear, fallback, edge_rgba, a_sock=col_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    return col_s


def _build_c4_putty() -> bpy.types.Material:
    """Waxy moldable off-white/beige C-4 putty `(0.75, 0.72, 0.64)`, `Rough 0.38-0.50`, SSS & micro-bump."""
    putty_c: RGBA = (0.75, 0.72, 0.64, 1.0)
    mat, nt, bsdf, base_s = _base_pbr("Mat_C4_Putty_White", "ambientcg", "Plastic013A", ("ambientcg", "Plastic012A"), scale=16.0, box=True, tint=putty_c, fallback=putty_c, normal_str=0.52)
    vec = MV.obj_vec(nt, None, (14.0, 14.0, 14.0))
    _remap_roughness(nt, bsdf, 0.38, 0.50, vec)
    col_s = _add_cavity_and_edge_wear(nt, bsdf, base_s, vec, putty_c, ao_dist=0.016)
    burn_ctr = (C.TORCH_IMPACT_POS[0], -0.008, C.TORCH_IMPACT_POS[2] - 0.004)
    burn_mask = MV.map_range(nt, MV.vmath(nt, "DISTANCE", MV.obj_vec(nt, None), vec1=burn_ctr), 0.018, 0.058, 1.0, 0.0, "SMOOTHSTEP")
    scorch = MV._val_node(nt, "Putty_Scorch", 0.0)
    char_n = MV.map_range(nt, MV.noise(nt, vec, 8.5, detail=6.0, rough=0.66).outputs["Fac"], 0.20, 0.78, 0.35, 1.0, "SMOOTHSTEP")
    char_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", scorch, char_n, clamp=True), burn_mask, clamp=True)
    toast_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, char_m, 0.08, 0.42, 0.0, 1.0, "SMOOTHSTEP"), putty_c, (0.20, 0.13, 0.06, 1.0), a_sock=col_s)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, char_m, 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP"), putty_c, (0.025, 0.021, 0.018, 1.0), a_sock=toast_c), bsdf.inputs["Base Color"])
    h_mix = MV.mix_n(nt, "FLOAT", 0.38, 0.5, 0.5, a_sock=MV.noise(nt, vec, 5.2, detail=6.0, rough=0.60, dist=0.72).outputs["Fac"], b_sock=MV.noise(nt, vec, 48.0, detail=7.0, rough=0.68).outputs["Fac"])
    norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, h_mix, bsdf, 0.40, 0.0014, normal_in=norm_in)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.24), (("Subsurface Scale",), 0.009), (("Subsurface Radius",), (0.95, 0.86, 0.72)), (("Specular IOR Level", "Specular"), 0.36), (("Specular Tint",), (0.30, 0.28, 0.24, 1.0)), (("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.35), (("Sheen Weight",), 0.04), (("Sheen Roughness",), 0.80), (("Sheen Tint",), (0.14, 0.13, 0.11, 1.0))))
    return mat


def _build_wrapper_stencil() -> bpy.types.Material:
    """Physical non-emissive `'M112 // GOYAL S MO'` tactical off-white stencil ink (`Emission = 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_C4_Wrapper_Stencil", principled=True)
    vec = MV.obj_vec(nt, None, (22.0, 22.0, 22.0))
    speck = MV.noise(nt, vec, 46.0, detail=6.0, rough=0.64).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, speck, 0.25, 0.78, 0.0, 1.0), (0.72, 0.71, 0.65, 1.0), (0.84, 0.83, 0.77, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, speck, bsdf, 0.07, 0.00010)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Roughness",), 0.66), (("Emission Strength",), 0.0),
        (("Specular IOR Level", "Specular"), 0.18), (("Specular Tint",), (0.22, 0.22, 0.20, 1.0)),
        (("Sheen Weight",), 0.04), (("Sheen Tint",), DARK_SHEEN),
    ))
    return mat


def _build_metal_pbr(
    name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA, fallback: RGBA,
    edge_rgba: RGBA, rough: tuple[float, float], metallic: float, aniso: float = 0.48,
    lathe_grooves: bool = False,
) -> bpy.types.Material:
    """Smooth 2K metal via `cc0.build_pbr_material` + cavity AO + Pointiness silver edge wear."""
    mat, nt, bsdf, base_s = _base_pbr(name, src, aid, fb, scale=scale, box=True, tint=tint, fallback=fallback, normal_str=0.62)
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    _remap_roughness(nt, bsdf, rough[0], rough[1], vec)
    bsdf.inputs["Metallic"].default_value = metallic
    _add_cavity_and_edge_wear(nt, bsdf, base_s, vec, fallback, edge_rgba=edge_rgba, ao_dist=0.022)
    norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    if lathe_grooves:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction = "BANDS", "Z"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 42.0, 0.6
        nt.links.new(vec, wv.inputs["Vector"])
        MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.08, 0.00012, normal_in=norm_in)
    else:
        MV.add_bump(nt, MV.noise(nt, vec, 220.0, detail=5.5, rough=0.60).outputs["Fac"], bsdf, 0.06, 0.00018, normal_in=norm_in)
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.42), (("Specular Tint",), (0.34, 0.34, 0.32, 1.0)), (("Sheen Weight",), 0.0)))
    return mat


def _build_ibeam_sheared_hot_edge() -> bpy.types.Material:
    """Bright sheared silver-hot cut edge material ONLY for fractured steel I-beam cross-sections."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_C4_IBeam_Sheared_Hot", principled=True)
    vec = MV.obj_vec(nt, None, (16.0, 16.0, 16.0))
    grain = MV.noise(nt, vec, 42.0, detail=6.5, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, grain, 0.25, 0.80, 0.0, 1.0), (0.64, 0.66, 0.70, 1.0), (0.86, 0.88, 0.92, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grain, 0.20, 0.85, 0.14, 0.28), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.22, 0.0006)
    heat = nt.nodes.new("ShaderNodeValue")
    heat.name, heat.outputs[0].default_value = "Shear_Heat", 7.5
    em_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, grain, 0.28, 0.78, 0.0, 1.0, "SMOOTHSTEP"), MV.AMBER_DEEP, MV.AMBER_GOLD)
    nt.links.new(em_c, bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", heat.outputs[0], MV.map_range(nt, grain, 0.22, 0.82, 0.45, 1.0, "SMOOTHSTEP")), bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.95), (("Anisotropic",), 0.55)))
    return mat


def _spatial_shock_masks(nt: Any, shock_root: Any) -> tuple[Any, Any, Any]:
    """Drive `Bond_Stress` & `Detonate_Wave` spatially relative to `shock_root` X-front (`<0` behind, `>0` ahead)."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, shock_root), sep.inputs["Vector"])
    sx = sep.outputs["X"]
    stress = nt.nodes.new("ShaderNodeValue")
    stress.name, stress.outputs[0].default_value = "Bond_Stress", 0.0
    det = nt.nodes.new("ShaderNodeValue")
    det.name, det.outputs[0].default_value = "Detonate_Wave", 0.0
    behind = MV.map_range(nt, sx, -0.006, 0.004, 1.0, 0.0, "SMOOTHSTEP")
    at_front = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sx), 0.0, 0.007, 1.0, 0.0, "SMOOTHSTEP")
    behind_det = MV.math_n(nt, "MULTIPLY", behind, det.outputs[0], clamp=True)
    front_det = MV.math_n(nt, "MULTIPLY", at_front, det.outputs[0], clamp=True)
    stress_eff = MV.math_n(nt, "MULTIPLY", stress.outputs[0], MV.mix_n(nt, "FLOAT", det.outputs[0], 1.0, 0.0, b_sock=behind), clamp=True)
    return stress_eff, behind_det, front_det


def _build_rdx_atom(name: str, base_rgba: RGBA, glow_rgba: RGBA, trans: float = 0.48, shock_root: Any = None) -> bpy.types.Material:
    """Translucent crystalline RDX atom: crisp intact ahead of shockwave, cyan flash at front, AgX amber behind."""
    mat, nt, out = MV.new_mat(name)
    bsdf, lw = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=2.2, clamp=True)
    stress_eff, behind_det, front_det = _spatial_shock_masks(nt, shock_root)
    c_str = MV.mix_n(nt, "RGBA", stress_eff, glow_rgba, MV.AMBER_DEEP)
    c_beh = MV.mix_n(nt, "RGBA", behind_det, MV.AMBER_DEEP, MV.AMBER_GOLD, a_sock=c_str)
    c_fin = MV.mix_n(nt, "RGBA", front_det, MV.AMBER_GOLD, MV.SHOCK_CYAN, a_sock=c_beh)
    em_0 = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", rim, 0.62), MV.math_n(nt, "MULTIPLY", stress_eff, 1.8))
    em_1 = MV.math_n(nt, "ADD", em_0, MV.math_n(nt, "MULTIPLY", behind_det, 6.2))
    nt.links.new(c_fin, bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "ADD", em_1, MV.math_n(nt, "MULTIPLY", front_det, 8.5)), bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, (
        (("Base Color",), base_rgba), (("Metallic",), 0.0), (("Roughness",), 0.14), (("IOR",), 1.54),
        (("Transmission Weight", "Transmission"), trans), (("Coat Weight", "Clearcoat"), 0.85),
        (("Coat Roughness", "Clearcoat Roughness"), 0.06), (("Specular IOR Level", "Specular"), 0.60),
    ))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.94, 0.96, 1.0, 1.0))
    return mat


def _build_rdx_bond(shock_root: Any = None) -> bpy.types.Material:
    """Spatially driven RDX nitramine bond: diegetic cyan/amber lock-pulse (f=618) -> flash -> molten amber."""
    mat, nt, out = MV.new_mat("Mat_C4_RDX_Chemical_Bond")
    bsdf, wv = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 9.0, 1.2
    nt.links.new(MV.obj_vec(nt, None, (24.0, 24.0, 24.0)), wv.inputs["Vector"])
    nt.links.new(MV._val_node(nt, "Bond_Pulse_Phase", 0.0), wv.inputs["Phase Offset"])
    pulse = MV.map_range(nt, wv.outputs["Fac"], 0.14, 0.86, 0.45, 1.0, "SMOOTHSTEP")
    lock_p = MV.math_n(nt, "MULTIPLY", MV._val_node(nt, "Bond_Lock_Pulse", 0.0), pulse, clamp=True)
    stress_eff, behind_det, front_det = _spatial_shock_masks(nt, shock_root)
    c_lck = MV.mix_n(nt, "RGBA", lock_p, (0.14, 0.76, 1.0, 1.0), (1.0, 0.56, 0.08, 1.0))
    c_str = MV.mix_n(nt, "RGBA", stress_eff, (0.18, 0.72, 1.0, 1.0), MV.AMBER_DEEP, a_sock=c_lck)
    c_beh = MV.mix_n(nt, "RGBA", behind_det, MV.AMBER_DEEP, MV.AMBER_GOLD, a_sock=c_str)
    c_det = MV.mix_n(nt, "RGBA", front_det, MV.AMBER_GOLD, MV.SHOCK_WHITE, a_sock=c_beh)
    em_0 = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", 1.15, MV.math_n(nt, "MULTIPLY", lock_p, 1.65)), MV.math_n(nt, "MULTIPLY", stress_eff, 2.4))
    em_1 = MV.math_n(nt, "ADD", em_0, MV.math_n(nt, "MULTIPLY", behind_det, 7.2))
    em_mag = MV.math_n(nt, "ADD", em_1, MV.math_n(nt, "MULTIPLY", front_det, 10.5))
    nt.links.new(c_det, bsdf.inputs["Base Color"]); nt.links.new(c_det, bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", em_mag, pulse), bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.14), (("Transmission Weight", "Transmission"), 0.50), (("IOR",), 1.50)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.95, 0.97, 1.0, 1.0))
    return mat


def _build_rdx_polymer_binder() -> bpy.types.Material:
    """Subtle translucent smoky polymer binder strands weaving through the 3D RDX crystal lattice."""
    mat, nt, out = MV.new_mat("Mat_C4_RDX_Polymer_Binder")
    bsdf, tr, mx = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.36, 0.34, 0.30, 1.0)), (("Roughness",), 0.34), (("Transmission Weight", "Transmission"), 0.65), (("IOR",), 1.48)))
    mx.inputs["Fac"].default_value = 0.32
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_fabric_or_plastic(
    name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA, fallback: RGBA,
    rough: tuple[float, float], sheen_w: float, sheen_tint: RGBA, vdi: bool = False,
) -> bpy.types.Material:
    """Matte OD-drab coated Mylar/vinyl wrapper, polymer lead insulation, or coarse burlap."""
    mat, nt, bsdf, base_s = _base_pbr(name, src, aid, fb, scale=scale, box=True, tint=tint, fallback=fallback, normal_str=0.52 if vdi else 0.72)
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    _remap_roughness(nt, bsdf, rough[0], rough[1], vec)
    _add_cavity_and_edge_wear(nt, bsdf, base_s, vec, fallback, ao_dist=0.024)
    norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    if vdi:
        vn = nt.nodes.new("ShaderNodeTexVoronoi")
        vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 920.0
        nt.links.new(vec, vn.inputs["Vector"])
        h_s = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=MV.noise(nt, vec, 460.0, detail=5.5, rough=0.60).outputs["Fac"], b_sock=vn.outputs["Distance"])
        MV.add_bump(nt, h_s, bsdf, 0.10, 0.00026, normal_in=norm_in)
    else:
        MV.add_bump(nt, MV.noise(nt, vec, 240.0, detail=6.0, rough=0.64).outputs["Fac"], bsdf, 0.14, 0.00036, normal_in=norm_in)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), sheen_w), (("Sheen Roughness",), 0.82), (("Sheen Tint",), sheen_tint)))
    return mat


def _build_ground_or_concrete(
    name: str, src: str, aid: str, fb: tuple[str, str], scale: float, box: bool, tint: RGBA,
    fallback: RGBA, rough: tuple[float, float], norm_str: float, env_root: Any, macro_scale: float = 0.0,
) -> bpy.types.Material:
    """Weathered concrete slabs, test bench, or UV desert proving-ground terrain via `cc0.build_pbr_material`."""
    mat, nt, bsdf, base_s = _base_pbr(name, src, aid, fb, scale=scale, box=box, tint=tint, fallback=fallback, normal_str=norm_str, coord_obj=env_root if box else None)
    vec = MV.obj_vec(nt, env_root)
    _remap_roughness(nt, bsdf, rough[0], rough[1], vec)
    if base_s is not None and macro_scale > 0.0:
        macro = MV.map_range(nt, MV.noise(nt, vec, macro_scale, detail=5.5, rough=0.62).outputs["Fac"], 0.22, 0.80, 0.74, 1.12, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, fallback, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro)
        col_s.node.blend_type = "MULTIPLY"
        nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24), (("Specular Tint",), (0.24, 0.22, 0.19, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), (0.08, 0.07, 0.06, 1.0))))
    return mat


def _build_sign_enamel(name: str, rgba: RGBA, rough: float) -> bpy.types.Material:
    """Matte weathered industrial safety enamel for `explosive_warning_sign.glb`."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (8.0, 8.0, 8.0)), 18.0, detail=5.5, rough=0.60).outputs["Fac"]
    dark = (rgba[0] * 0.78, rgba[1] * 0.78, rgba[2] * 0.78, 1.0)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.25, 0.78, 0.0, 1.0), dark, rgba), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.12), (("Roughness",), rough), (("Specular IOR Level", "Specular"), 0.30)))
    return mat


def _add_fresnel_rim_glow(mat: bpy.types.Material, val_name: str, rgba: RGBA, power: float = 2.4) -> bpy.types.Material:
    """Add subtle diegetic Fresnel rim highlight driven by `val_name` (`0.0` outside cue window)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=power, clamp=True)
    bsdf.inputs["Emission Color"].default_value = rgba
    nt.links.new(MV.math_n(nt, "MULTIPLY", rim, MV._val_node(nt, val_name, 0.0)), bsdf.inputs["Emission Strength"])
    return mat


def _build_blast_crater_scorch() -> bpy.types.Material:
    """Multi-octave (Scale 2.5 + 8.0) warped irregular feathered ash/char crater (ZERO polar rays or circle)."""
    mat, nt, out = MV.new_mat("Mat_C4_Blast_Crater_Scorch")
    o_vec = MV.obj_vec(nt, None)
    n25 = MV.noise(nt, o_vec, 2.5, detail=5.5, rough=0.62, dist=0.45)
    n80 = MV.noise(nt, o_vec, 8.0, detail=6.5, rough=0.68, dist=0.55)
    w1 = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", n25.outputs["Color"], vec1=(0.5, 0.5, 0.5)), scale=1.05)
    w2 = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", n80.outputs["Color"], vec1=(0.5, 0.5, 0.5)), scale=0.38)
    xy_w = MV.vmath(nt, "MULTIPLY", MV.vmath(nt, "ADD", o_vec, s1=MV.vmath(nt, "ADD", w1, s1=w2)), vec1=(0.90, 1.14, 0.0))
    r_w, r_raw = MV.vmath(nt, "LENGTH", xy_w), MV.vmath(nt, "LENGTH", MV.vmath(nt, "MULTIPLY", o_vec, vec1=(1.0, 1.0, 0.0)))
    ash_n = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=n25.outputs["Fac"], b_sock=n80.outputs["Fac"])
    r_eff = MV.math_n(nt, "ADD", r_w, MV.map_range(nt, ash_n, 0.18, 0.82, -0.68, 0.72, "SMOOTHSTEP"))
    r_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, r_eff, 0.85, 3.05, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, r_raw, 3.45, 4.30, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", r_fade, MV.map_range(nt, ash_n, 0.14, 0.84, 0.42, 0.98, "SMOOTHSTEP"), clamp=True)
    bsdf, tr, m1 = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    c_ch = MV.mix_n(nt, "RGBA", MV.map_range(nt, r_eff, 0.55, 2.55, 0.0, 1.0, "SMOOTHSTEP"), (0.005, 0.0045, 0.004, 1.0), (0.042, 0.038, 0.034, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n80.outputs["Fac"], 0.25, 0.82, 0.0, 0.35, "SMOOTHSTEP"), (0.015, 0.014, 0.013, 1.0), (0.095, 0.088, 0.080, 1.0), a_sock=c_ch), bsdf.inputs["Base Color"])
    MV.add_bump(nt, ash_n, bsdf, 0.44, 0.008)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    nt.links.new(alpha, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    MV.shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 27 cinema 2K PBR & spatial RDX crystal materials and merge AgX VFX shaders."""
    roots = local_roots or {}
    env, shk = MV.pick_root(roots, "env", "range", "hero"), roots.get("shockwave")
    putty_rim = _build_fabric_or_plastic("Mat_C4_Putty_Cutaway_Rim", "ambientcg", "Plastic013A", ("ambientcg", "Plastic012A"), 14.0, (0.12, 0.115, 0.108, 1.0), (0.10, 0.095, 0.090, 1.0), (0.78, 0.90), 0.01, DARK_SHEEN, vdi=True)
    brass_cap = _add_fresnel_rim_glow(_build_metal_pbr("Mat_C4_Brass_Cap", "ambientcg", "Metal017", ("ambientcg", "Metal038"), 12.0, (0.96, 0.78, 0.36, 1.0), (0.80, 0.60, 0.22, 1.0), (1.0, 0.88, 0.54, 1.0), (0.13, 0.26), 0.96, 0.52, lathe_grooves=True), "Cap_Highlight_Glow", (1.0, 0.72, 0.18, 1.0), 2.3)
    return {
        "c4_putty": _build_c4_putty(), "c4_putty_cutaway_rim": putty_rim,
        "c4_wrapper_olive": _build_fabric_or_plastic("Mat_C4_Wrapper_Olive", "ambientcg", "Plastic013A", ("ambientcg", "Plastic012A"), 14.0, (0.13, 0.17, 0.085, 1.0), (0.09, 0.12, 0.06, 1.0), (0.54, 0.70), 0.05, (0.04, 0.05, 0.03, 1.0), vdi=True),
        "c4_wrapper_stencil": _build_wrapper_stencil(), "brass_blasting_cap": brass_cap,
        "aluminum_cap_sleeve": _build_metal_pbr("Mat_C4_Aluminum_Cap", "ambientcg", "Metal038", ("ambientcg", "Metal009"), 10.0, (0.84, 0.86, 0.89, 1.0), (0.68, 0.71, 0.75, 1.0), (0.92, 0.94, 0.96, 1.0), (0.16, 0.30), 0.95, 0.50, lathe_grooves=True),
        "copper_cap_leads": _build_metal_pbr("Mat_C4_Copper_Leads", "ambientcg", "Metal017", ("ambientcg", "Metal009"), 14.0, (0.92, 0.44, 0.24, 1.0), (0.78, 0.34, 0.16, 1.0), (0.96, 0.62, 0.40, 1.0), (0.18, 0.32), 0.98, 0.46),
        "wire_insulation_red": _build_fabric_or_plastic("Mat_C4_Wire_Red", "ambientcg", "Plastic012A", ("ambientcg", "Plastic013A"), 12.0, (0.68, 0.13, 0.06, 1.0), (0.52, 0.09, 0.04, 1.0), (0.46, 0.60), 0.04, DARK_SHEEN, vdi=True),
        "wire_insulation_yellow": _build_fabric_or_plastic("Mat_C4_Wire_Yellow", "ambientcg", "Plastic012A", ("ambientcg", "Plastic013A"), 12.0, (0.80, 0.60, 0.08, 1.0), (0.64, 0.46, 0.05, 1.0), (0.46, 0.60), 0.04, DARK_SHEEN, vdi=True),
        "parkerized_steel": _build_metal_pbr("Mat_C4_Parkerized_Steel", "ambientcg", "Metal009", ("ambientcg", "Metal046B"), 7.5, (0.25, 0.27, 0.30, 1.0), (0.16, 0.18, 0.20, 1.0), (0.54, 0.58, 0.62, 1.0), (0.24, 0.40), 0.92, 0.48),
        "brushed_steel_rig": _build_metal_pbr("Mat_C4_Brushed_Steel_Rig", "ambientcg", "Metal049A", ("ambientcg", "Metal009"), 6.5, (0.60, 0.62, 0.65, 1.0), (0.48, 0.50, 0.54, 1.0), (0.82, 0.85, 0.88, 1.0), (0.18, 0.34), 0.94, 0.54),
        "rdx_atom_nitrogen": _build_rdx_atom("Mat_C4_RDX_Atom_N", (0.04, 0.24, 0.96, 1.0), (0.10, 0.56, 1.0, 1.0), 0.40, shk),
        "rdx_atom_carbon": _build_rdx_atom("Mat_C4_RDX_Atom_C", (0.09, 0.11, 0.15, 1.0), (0.26, 0.42, 0.62, 1.0), 0.26, shk),
        "rdx_atom_oxygen": _build_rdx_atom("Mat_C4_RDX_Atom_O", (0.92, 0.05, 0.03, 1.0), (1.0, 0.22, 0.06, 1.0), 0.42, shk),
        "rdx_atom_hydrogen": _build_rdx_atom("Mat_C4_RDX_Atom_H", (0.84, 0.90, 0.98, 1.0), (0.72, 0.86, 1.0, 1.0), 0.48, shk),
        "rdx_chemical_bond": _build_rdx_bond(shk), "rdx_polymer_binder": _build_rdx_polymer_binder(),
        "ibeam_rusted_steel": _build_metal_pbr("Mat_C4_IBeam_Rusted", "polyhaven", "rusty_metal_02", ("polyhaven", "rusty_metal_04"), 2.4, (0.86, 0.78, 0.72, 1.0), (0.34, 0.22, 0.15, 1.0), (0.64, 0.66, 0.68, 1.0), (0.42, 0.72), 0.74, 0.32),
        "ibeam_sheared_hot_edge": _build_ibeam_sheared_hot_edge(),
        "concrete_test_slab": FB.inject_beat4a_pad_scorch(_build_ground_or_concrete("Mat_C4_Concrete_TestSlab", "polyhaven", "concrete_floor_worn_001", ("ambientcg", "Concrete031"), 1.0, False, (0.78, 0.75, 0.70, 1.0), (0.38, 0.36, 0.33, 1.0), (0.68, 0.88), 0.88, env, macro_scale=0.16), env),
        "concrete_table_macro": _build_ground_or_concrete("Mat_C4_Concrete_Table", "ambientcg", "Concrete031", ("polyhaven", "concrete_wall_006"), 2.2, True, (0.76, 0.74, 0.70, 1.0), (0.40, 0.38, 0.35, 1.0), (0.66, 0.84), 0.78, None, macro_scale=0.0),
        "concrete_scorched_crater": FB.inject_beat4a_charred_shard_hook(_build_ground_or_concrete("Mat_C4_Concrete_Scorched", "polyhaven", "cracked_concrete_wall", ("ambientcg", "Concrete036"), 6.8, True, (0.095, 0.090, 0.086, 1.0), (0.040, 0.038, 0.036, 1.0), (0.86, 0.96), 1.00, None, macro_scale=0.0)),
        "concrete_rubble_charred": FB.inject_beat4a_charred_shard_hook(_build_ground_or_concrete("Mat_C4_Concrete_RubbleChar", "polyhaven", "cracked_concrete_wall", ("ambientcg", "Concrete036"), 7.8, True, (0.125, 0.118, 0.112, 1.0), (0.042, 0.040, 0.038, 1.0), (0.86, 0.96), 1.00, None, macro_scale=0.0)),
        "blast_crater_scorch": FB.inject_beat4a_crater_gate(_build_blast_crater_scorch()),
        "concrete_cracked_wall": _build_ground_or_concrete("Mat_C4_Concrete_CrackedWall", "polyhaven", "cracked_concrete_wall", ("ambientcg", "Concrete036"), 0.85, True, (0.74, 0.71, 0.66, 1.0), (0.36, 0.34, 0.31, 1.0), (0.74, 0.90), 0.82, env, macro_scale=0.0),
        "sandbag_burlap": FB.inject_beat4a_sandbag_scorch(_build_fabric_or_plastic("Mat_C4_Sandbag_Burlap", "polyhaven", "hessian_230", ("ambientcg", "Fabric018"), 4.2, (0.68, 0.58, 0.41, 1.0), (0.36, 0.29, 0.19, 1.0), (0.82, 0.94), 0.30, (0.14, 0.11, 0.07, 1.0)), env),
        "desert_gravel_terrain": _build_ground_or_concrete("Mat_C4_Desert_Gravel", "polyhaven", "aerial_rocks_04", ("polyhaven", "sandy_gravel_02"), 1.0, False, (0.82, 0.70, 0.54, 1.0), (0.44, 0.35, 0.24, 1.0), (0.80, 0.95), 0.94, env, macro_scale=0.09),
        "hazard_sign_yellow": _build_sign_enamel("Mat_C4_Hazard_Yellow", (0.88, 0.64, 0.04, 1.0), 0.42),
        "hazard_sign_black": _build_sign_enamel("Mat_C4_Hazard_Black", (0.04, 0.04, 0.045, 1.0), 0.48),
        **MV.build_vfx_materials(roots),
    }
