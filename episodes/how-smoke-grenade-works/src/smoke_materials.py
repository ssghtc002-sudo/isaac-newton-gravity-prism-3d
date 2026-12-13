"""smoke_materials.py — Real 2K PBR & Cutaway Pyrotechnic Materials for Ep S2-29 (Blender 5.3, <= 350 lines).

Uses `cc0_assets.build_pbr_material` across all warm-cached 2K PBR surfaces:
AmbientCG `PaintedMetal006`, `Metal009`, `Metal038`, `Metal049A`, and Poly Haven
`concrete_floor_worn_001`, `concrete_wall_006`, `aerial_rocks_04`, `hessian_230`.
Exports `build_materials(local_roots=None) -> dict[str, bpy.types.Material]` merging
`smoke_mat_vfx.build_vfx_materials(local_roots)`.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import smoke_contract as C
import smoke_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.045, 0.050, 0.042, 1.0)
DARK_SPEC: RGBA = (0.20, 0.20, 0.18, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Offline-resilient 2K CC0 PBR map fetcher returning canonical channel paths."""
    candidates = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in candidates:
        res = "2k" if src == "polyhaven" else "2K-JPG"
        sub = "textures_ph" if src == "polyhaven" else "textures_acg"
        local_dir = cc0.DEFAULT_CACHE_DIR / sub / f"{aid}_{res}"
        maps: dict[str, Path] = {}
        if local_dir.is_dir():
            for fp in sorted(local_dir.iterdir()):
                low = fp.name.lower()
                if fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"):
                    continue
                if any(k in low for k in ("_diff", "_color", "_albedo", "_col_")):
                    maps["albedo"] = fp
                elif any(k in low for k in ("_nor_gl", "_normalgl")):
                    maps["normal"] = fp
                elif "_normaldx" in low and "normal" not in maps:
                    maps["normal"] = fp
                elif any(k in low for k in ("_disp", "_displacement", "_height")):
                    maps["displacement"] = fp
                elif any(k in low for k in ("_rough", "_roughness")):
                    maps["roughness"] = fp
                elif any(k in low for k in ("_metal", "_metallic", "_metalness")):
                    maps["metallic"] = fp
                elif any(k in low for k in ("_ao_", "_ao.", "_ambientocclusion")):
                    maps["ao"] = fp
                elif "_arm_" in low:
                    maps["arm"] = fp
        if "albedo" in maps and ("roughness" in maps or "arm" in maps or "normal" in maps):
            return maps
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _base_pbr(
    name: str, src: str, aid: str, fb: tuple[str, str] | None, *,
    scale: float, box: bool, tint: RGBA, fallback: RGBA, rough_mult: float = 1.0,
    normal_str: float = 0.72, coord_obj: Any = None,
) -> tuple[bpy.types.Material, Any, Any, Any]:
    """Build real 2K PBR via `cc0.build_pbr_material` and return `(mat, nt, bsdf, base_color_sock)`."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    maps = _fetch_pbr(src, aid, fb)
    if maps:
        mat = cc0.build_pbr_material(
            name=name, maps=maps, scale=scale, box_projection=box, box_blend=0.25,
            normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        bc_in = bsdf.inputs["Base Color"]
        return mat, nt, bsdf, (bc_in.links[0].from_socket if bc_in.is_linked else None)
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    bsdf.inputs["Base Color"].default_value = fallback
    return mat, nt, bsdf, None


def _remap_roughness(nt: Any, bsdf: Any, lo: float, hi: float, vec: Any) -> None:
    """Remap Principled Roughness link into target `[lo, hi]` physical range."""
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        src_sock = r_in.links[0].from_socket
        nt.links.remove(r_in.links[0])
        nt.links.new(MV.map_range(nt, src_sock, 0.12, 0.88, lo, hi), r_in)
    else:
        n_r = MV.noise(nt, vec, 85.0, detail=6.0, rough=0.60).outputs["Fac"]
        nt.links.new(MV.map_range(nt, n_r, 0.20, 0.80, lo, hi), r_in)


def _add_ao_and_edge_wear(
    nt: Any, bsdf: Any, base_sock: Any, vec: Any, fallback: RGBA,
    edge_rgba: RGBA | None = None, ao_dist: float = 0.022,
) -> Any:
    """Multiply local cavity AO and optional `Pointiness` chipped-metal edge wear onto Base Color."""
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (fallback[0] * 0.42, fallback[1] * 0.42, fallback[2] * 0.42, 1.0)
    col_s = MV.mix_n(nt, "RGBA", ao_fac, dark_c, fallback, b_sock=base_sock)
    if edge_rgba is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MV.noise(nt, vec, 165.0, detail=6.0, rough=0.62).outputs["Fac"]
        wear = MV.math_n(
            nt, "MULTIPLY",
            MV.map_range(nt, geom.outputs["Pointiness"], 0.548, 0.612, 0.0, 1.0, "SMOOTHSTEP"),
            MV.map_range(nt, chip, 0.26, 0.84, 0.10, 0.38), clamp=True,
        )
        col_s = MV.mix_n(nt, "RGBA", wear, fallback, edge_rgba, a_sock=col_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    return col_s


def _build_metal_pbr(
    name: str, aid: str, fb_aid: str, scale: float, tint: RGBA, fallback: RGBA,
    edge_rgba: RGBA | None, rough: tuple[float, float], metallic: float,
    aniso: float = 0.48, lathe_grooves: bool = False, coord_obj: Any = None,
) -> bpy.types.Material:
    """Real 2K smooth painted/machined/brushed ordnance metal via `cc0.build_pbr_material`."""
    mat, nt, bsdf, base_s = _base_pbr(
        name, "ambientcg", aid, ("ambientcg", fb_aid), scale=scale, box=True,
        tint=tint, fallback=fallback, normal_str=0.60, coord_obj=coord_obj,
    )
    vec = MV.obj_vec(nt, coord_obj, (scale, scale, scale))
    _remap_roughness(nt, bsdf, rough[0], rough[1], vec)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    _add_ao_and_edge_wear(nt, bsdf, base_s, vec, fallback, edge_rgba=edge_rgba, ao_dist=0.018)
    norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    if lathe_grooves:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction = "BANDS", "Z"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 48.0, 0.55
        nt.links.new(vec, wv.inputs["Vector"])
        MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.08, 0.00012, normal_in=norm_in)
    else:
        MV.add_bump(nt, MV.noise(nt, vec, 210.0, detail=5.5, rough=0.60).outputs["Fac"], bsdf, 0.07, 0.00018, normal_in=norm_in)
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.42), (("Specular Tint",), (0.34, 0.34, 0.32, 1.0)), (("Sheen Weight",), 0.0)))
    return mat


def _build_chem_cake_oxidizer(can_root: Any) -> bpy.types.Material:
    """Pressed granular military smoke-cake: dark-emerald/olive dye matrix + KClO3/lactose crystals + sintered ash + 6.5 ember."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Smoke_Chem_Cake_Oxidizer", principled=True)
    raw_v = MV.obj_vec(nt, can_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_v, sep.inputs["Vector"])
    g_vec = MV.obj_vec(nt, can_root, (96.0, 96.0, 96.0))
    coarse = MV.noise(nt, g_vec, 3.8, detail=8.0, rough=0.74, dist=0.40).outputs["Fac"]
    fine = MV.noise(nt, g_vec, 30.0, detail=8.0, rough=0.80).outputs["Fac"]
    grain = MV.mix_n(nt, "FLOAT", 0.52, 0.5, 0.5, a_sock=coarse, b_sock=fine)
    v_fine, v_med = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexVoronoi")
    v_fine.feature, v_med.feature = "F1", "F1"
    v_fine.inputs["Scale"].default_value, v_med.inputs["Scale"].default_value = 26.0, 11.5
    nt.links.new(g_vec, v_fine.inputs["Vector"]); nt.links.new(g_vec, v_med.inputs["Vector"])
    crys_f = MV.map_range(nt, v_fine.outputs["Distance"], 0.02, 0.34, 1.0, 0.0, "SMOOTHSTEP")
    crys_m = MV.map_range(nt, v_med.outputs["Distance"], 0.02, 0.24, 1.0, 0.0, "SMOOTHSTEP")
    speck_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", crys_f, MV.math_n(nt, "MULTIPLY", crys_m, 0.72), clamp=True), MV.map_range(nt, coarse, 0.26, 0.78, 0.28, 1.0, "SMOOTHSTEP"), clamp=True)

    # Radial + downward smoldering 485C combustion front radiating from central starter flue
    front_z, ember_int = MV.val_node(nt, "Burn_Front_Z", 0.078), MV.val_node(nt, "Burn_Ember_Intensity", 0.0)
    r_xy = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    warp_z = MV.math_n(nt, "ADD", MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], MV.math_n(nt, "MULTIPLY", r_xy, 0.45)), MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SUBTRACT", coarse, 0.5), 0.0055))
    dz = MV.math_n(nt, "SUBTRACT", warp_z, front_z)
    spent_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, dz, 0.001, 0.007, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, ember_int, 0.0, 0.25, 0.0, 1.0), clamp=True)
    ember_band = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", dz), 0.0006, 0.0058, 1.0, 0.0, "SMOOTHSTEP")
    ember_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", ember_band, ember_int, clamp=True), MV.map_range(nt, grain, 0.20, 0.84, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)

    # Dense dark-emerald/olive dye matrix speckled with buff/white KClO3 + lactose crystals vs pitted sintered ash-green/charcoal
    g_map = MV.map_range(nt, grain, 0.18, 0.82, 0.0, 1.0)
    dye_c = MV.mix_n(nt, "RGBA", g_map, (0.010, 0.078, 0.022, 1.0), (0.036, 0.205, 0.064, 1.0))
    crys_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, fine, 0.22, 0.82, 0.0, 1.0), (0.50, 0.46, 0.37, 1.0), (0.78, 0.74, 0.63, 1.0))
    fresh_c = MV.mix_n(nt, "RGBA", speck_m, (0.02, 0.12, 0.04, 1.0), (0.64, 0.59, 0.49, 1.0), a_sock=dye_c, b_sock=crys_c)
    ash_pit = MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=v_med.outputs["Distance"], b_sock=fine)
    spent_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, ash_pit, 0.18, 0.80, 0.0, 1.0), (0.011, 0.015, 0.012, 1.0), (0.034, 0.056, 0.032, 1.0))
    cake_c = MV.mix_n(nt, "RGBA", spent_m, (0.04, 0.14, 0.05, 1.0), (0.020, 0.028, 0.019, 1.0), a_sock=fresh_c, b_sock=spent_c)
    _add_ao_and_edge_wear(nt, bsdf, cake_c, g_vec, (0.03, 0.10, 0.04, 1.0), ao_dist=0.012)
    em_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, grain, 0.25, 0.86, 0.0, 1.0, "SMOOTHSTEP"), MV.EMBER_CHERRY, MV.AMBER_GOLD)
    nt.links.new(em_c, bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", ember_m, 6.5), bsdf.inputs["Emission Strength"])
    nt.links.new(MV.mix_n(nt, "FLOAT", spent_m, 0.86, 0.96, a_sock=MV.map_range(nt, grain, 0.18, 0.84, 0.80, 0.93)), bsdf.inputs["Roughness"])
    bump_h = MV.mix_n(nt, "FLOAT", spent_m, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=grain, b_sock=speck_m), b_sock=ash_pit)
    MV.add_bump(nt, bump_h, bsdf, 0.84, 0.0017)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.015), (("Specular IOR Level", "Specular"), 0.12), (("Sheen Weight",), 0.0)))
    return mat


def _build_dye_pellet_matrix(can_root: Any) -> bpy.types.Material:
    """Compressed dark-emerald/charcoal starter core sleeve with molten amber-orange ignition glow."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Smoke_Dye_Pellet_Matrix", principled=True)
    raw_v = MV.obj_vec(nt, can_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_v, sep.inputs["Vector"])
    p_vec = MV.obj_vec(nt, can_root, (95.0, 95.0, 95.0))
    grain = MV.noise(nt, p_vec, 18.0, detail=7.5, rough=0.76).outputs["Fac"]

    subl_z = MV.val_node(nt, "Subl_Front_Z", 0.076)
    subl_int = MV.val_node(nt, "Subl_Glow_Intensity", 0.0)
    dz = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], subl_z))
    subl_band = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, dz, 0.001, 0.010, 1.0, 0.0, "SMOOTHSTEP"), subl_int, clamp=True)

    col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, grain, 0.20, 0.82, 0.0, 1.0), (0.014, 0.032, 0.018, 1.0), (0.042, 0.115, 0.048, 1.0))
    _add_ao_and_edge_wear(nt, bsdf, col_s, p_vec, (0.025, 0.07, 0.03, 1.0), ao_dist=0.010)
    nt.links.new(MV.mix_n(nt, "RGBA", grain, MV.AMBER_DEEP, MV.AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", subl_band, 6.5), bsdf.inputs["Emission Strength"])
    nt.links.new(MV.map_range(nt, grain, 0.20, 0.85, 0.82, 0.95), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.62, 0.0010)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.02), (("Specular IOR Level", "Specular"), 0.10), (("Sheen Weight",), 0.0)))
    return mat


def _build_canister_stencil() -> bpy.types.Material:
    """Physical non-emissive `'M18 // GOYAL S MO'` military ordnance stencil paint (`Emission = 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Smoke_Canister_Stencil", principled=True)
    vec = MV.obj_vec(nt, None, (26.0, 26.0, 26.0))
    speck = MV.noise(nt, vec, 48.0, detail=6.0, rough=0.64).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, speck, 0.24, 0.78, 0.0, 1.0), (0.72, 0.71, 0.64, 1.0), (0.85, 0.84, 0.77, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, speck, bsdf, 0.08, 0.00009)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Roughness",), 0.64), (("Emission Strength",), 0.0),
        (("Specular IOR Level", "Specular"), 0.18), (("Specular Tint",), DARK_SPEC),
        (("Sheen Weight",), 0.03), (("Sheen Tint",), DARK_SHEEN),
    ))
    return mat


def _build_sandbag_burlap() -> bpy.types.Material:
    """Crosshatch coarse military burlap (`hessian_230` 2K + crossed-weave bump + dark `Sheen Tint`)."""
    mat, nt, bsdf, base_s = _base_pbr(
        "Mat_Smoke_Sandbag_Burlap", "polyhaven", C.ASSET_IDS["pbr_sandbag"], None,
        scale=4.5, box=True, tint=(0.68, 0.58, 0.40, 1.0), fallback=(0.38, 0.31, 0.20, 1.0), normal_str=0.80,
    )
    vec = MV.obj_vec(nt, None, (4.5, 4.5, 4.5))
    _remap_roughness(nt, bsdf, 0.82, 0.94, vec)
    _add_ao_and_edge_wear(nt, bsdf, base_s, vec, (0.38, 0.31, 0.20, 1.0), ao_dist=0.026)
    wx = nt.nodes.new("ShaderNodeTexWave")
    wy = nt.nodes.new("ShaderNodeTexWave")
    for wv, d in ((wx, "X"), (wy, "Y")):
        wv.wave_type, wv.bands_direction = "BANDS", d
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 18.0, 0.8
        nt.links.new(vec, wv.inputs["Vector"])
    weave = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wx.outputs["Fac"], b_sock=wy.outputs["Fac"])
    norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, weave, bsdf, 0.22, 0.0016, normal_in=norm_in)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.26), (("Sheen Roughness",), 0.84), (("Sheen Tint",), (0.14, 0.11, 0.07, 1.0))))
    return mat


def _build_ground_or_concrete(
    name: str, aid: str, scale: float, box: bool, tint: RGBA, fallback: RGBA,
    rough: tuple[float, float], norm_str: float, env_root: Any, macro_scale: float = 0.0,
) -> bpy.types.Material:
    """Weathered concrete proving yard, Jersey barriers, or arid perimeter berm via `cc0.build_pbr_material`."""
    mat, nt, bsdf, base_s = _base_pbr(
        name, "polyhaven", aid, None, scale=scale, box=box, tint=tint,
        fallback=fallback, normal_str=norm_str, coord_obj=env_root if box else None,
    )
    vec = MV.obj_vec(nt, env_root)
    _remap_roughness(nt, bsdf, rough[0], rough[1], vec)
    if base_s is not None and macro_scale > 0.0:
        macro = MV.map_range(nt, MV.noise(nt, vec, macro_scale, detail=5.5, rough=0.62).outputs["Fac"], 0.22, 0.80, 0.74, 1.12, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, fallback, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro)
        col_s.node.blend_type = "MULTIPLY"
        nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24), (("Specular Tint",), (0.24, 0.22, 0.19, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), (0.08, 0.07, 0.06, 1.0))))
    return mat


def apply_chainlink_wire_shader(mat: bpy.types.Material) -> bpy.types.Material:
    """Wire guaranteed procedural +/-45 deg diamond chainlink alpha mask (~14% wire / ~86% Alpha=0) + shadow bypass."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.48, 0.50, 0.53, 1.0)), (("Metallic",), 0.84), (("Roughness",), 0.34), (("Specular IOR Level", "Specular"), 0.48), (("Sheen Weight",), 0.0)))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    bands = []
    for deg in (45.0, -45.0):
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, math.radians(deg), 0.0)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "TRI"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 5.2, 0.0
        nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        bands.append(MV.map_range(nt, wv.outputs["Fac"], 0.918, 0.938, 0.0, 1.0))
    wire_mask = MV.math_n(nt, "MAXIMUM", bands[0], bands[1], clamp=True)
    nt.links.new(wire_mask, bsdf.inputs["Alpha"])
    MV.add_bump(nt, wire_mask, bsdf, 0.28, 0.002)
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_matte_util(name: str, rgba: RGBA, rough: float, bump_s: float = 0.14, sheen: float = 0.06) -> bpy.types.Material:
    """Compact matte procedural shader for pyrotechnic starter compound & Beat 1A tactical glove fabric."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, None, (28.0, 28.0, 28.0))
    n = MV.noise(nt, vec, 16.0, detail=6.0, rough=0.66).outputs["Fac"]
    dark = (rgba[0] * 0.72, rgba[1] * 0.72, rgba[2] * 0.72, 1.0)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.24, 0.80, 0.0, 1.0), dark, rgba), bsdf.inputs["Base Color"])
    MV.add_bump(nt, n, bsdf, bump_s, 0.00032)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), rough), (("Specular IOR Level", "Specular"), 0.18), (("Sheen Weight",), sheen), (("Sheen Roughness",), 0.80), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 20 real 2K PBR & cutaway pyrotechnic materials and merge 10 AgX VFX shaders."""
    roots = local_roots or {}
    can_root = MV.pick_root(roots, "canister", "hero")
    env_root = MV.pick_root(roots, "env", "yard", "range")
    chain_mat = apply_chainlink_wire_shader(bpy.data.materials.get("Mat_Smoke_Chainlink_Wire") or bpy.data.materials.new("Mat_Smoke_Chainlink_Wire"))
    return {
        # Hero AN-M18 Canister, Tactical Green ID Band, CNC Cutaway & M201A1 Fuze Hardware
        "canister_olive": _build_metal_pbr("Mat_Smoke_Canister_Olive", C.ASSET_IDS["pbr_canister_olive"], "Metal038", 11.0, (0.135, 0.165, 0.105, 1.0), (0.095, 0.120, 0.078, 1.0), (0.50, 0.52, 0.54, 1.0), (0.48, 0.64), 0.20, 0.18, coord_obj=can_root),
        "canister_green_band": _build_metal_pbr("Mat_Smoke_Canister_GreenBand", C.ASSET_IDS["pbr_canister_olive"], "Metal038", 11.0, (0.015, 0.44, 0.10, 1.0), (0.010, 0.30, 0.068, 1.0), (0.48, 0.56, 0.50, 1.0), (0.34, 0.48), 0.18, 0.18, coord_obj=can_root),
        "inner_steel_liner": _build_metal_pbr("Mat_Smoke_Inner_Steel_Liner", C.ASSET_IDS["pbr_brushed_metal"], "Metal049A", 11.0, (0.62, 0.65, 0.68, 1.0), (0.48, 0.50, 0.54, 1.0), (0.82, 0.85, 0.88, 1.0), (0.20, 0.36), 0.94, 0.52, lathe_grooves=True, coord_obj=can_root),
        "cutaway_steel_bevel": _build_metal_pbr("Mat_Smoke_Cutaway_Steel_Bevel", C.ASSET_IDS["pbr_cutaway_steel"], "Metal038", 12.0, (0.80, 0.83, 0.86, 1.0), (0.68, 0.71, 0.74, 1.0), (0.94, 0.96, 0.98, 1.0), (0.12, 0.24), 0.97, 0.58, lathe_grooves=True, coord_obj=can_root),
        "fuze_gunmetal": _build_metal_pbr("Mat_Smoke_Fuze_Gunmetal", C.ASSET_IDS["pbr_machined_steel"], "Metal038", 10.0, (0.22, 0.24, 0.27, 1.0), (0.15, 0.16, 0.18, 1.0), (0.56, 0.59, 0.62, 1.0), (0.24, 0.40), 0.92, 0.46),
        "striker_steel": _build_metal_pbr("Mat_Smoke_Striker_Steel", C.ASSET_IDS["pbr_machined_steel"], "Metal049A", 12.0, (0.34, 0.37, 0.41, 1.0), (0.24, 0.26, 0.29, 1.0), (0.72, 0.75, 0.78, 1.0), (0.18, 0.32), 0.95, 0.50),
        "pull_pin_steel": _build_metal_pbr("Mat_Smoke_Pull_Pin_Steel", C.ASSET_IDS["pbr_brushed_metal"], "Metal049A", 14.0, (0.74, 0.76, 0.79, 1.0), (0.62, 0.64, 0.68, 1.0), (0.90, 0.92, 0.95, 1.0), (0.16, 0.28), 0.96, 0.52),
        "safety_spoon_olive": _build_metal_pbr("Mat_Smoke_Safety_Spoon_Olive", C.ASSET_IDS["pbr_canister_olive"], "Metal038", 11.0, (0.150, 0.185, 0.118, 1.0), (0.105, 0.132, 0.084, 1.0), (0.52, 0.54, 0.56, 1.0), (0.44, 0.60), 0.26, 0.22),
        "brass_primer": _build_metal_pbr("Mat_Smoke_Brass_Primer", C.ASSET_IDS["pbr_cutaway_steel"], "Metal038", 14.0, (0.92, 0.72, 0.30, 1.0), (0.78, 0.58, 0.22, 1.0), (0.98, 0.88, 0.52, 1.0), (0.14, 0.26), 0.97, 0.52, lathe_grooves=True),
        "vent_foil_tape": _build_metal_pbr("Mat_Smoke_Vent_Foil_Tape", C.ASSET_IDS["pbr_cutaway_steel"], "Metal049A", 22.0, (0.86, 0.88, 0.90, 1.0), (0.76, 0.78, 0.80, 1.0), (0.98, 0.99, 1.00, 1.0), (0.12, 0.24), 0.98, 0.42, coord_obj=can_root),
        # Internal Cutaway Pyrotechnic Fill, Organic Green Dye Matrix & Physical Non-Emissive Stencil
        "chem_cake_oxidizer": _build_chem_cake_oxidizer(can_root),
        "dye_pellet_matrix": _build_dye_pellet_matrix(can_root),
        "starter_mix_cup": _build_matte_util("Mat_Smoke_Starter_Mix", (0.14, 0.13, 0.12, 1.0), 0.88, bump_s=0.28, sheen=0.0),
        "canister_stencil": _build_canister_stencil(),
        "tactical_glove_fabric": _build_matte_util("Mat_Smoke_Tactical_Glove", (0.095, 0.105, 0.088, 1.0), 0.78, bump_s=0.18, sheen=0.14),
        # Mode C Sunlit Tactical Proving Yard Surfaces
        "concrete_yard_pad": _build_ground_or_concrete("Mat_Smoke_Concrete_Yard", C.ASSET_IDS["pbr_concrete_yard"], 1.0, False, (0.80, 0.78, 0.73, 1.0), (0.40, 0.38, 0.35, 1.0), (0.68, 0.88), 0.86, env_root, macro_scale=0.15),
        "concrete_barrier": _build_ground_or_concrete("Mat_Smoke_Concrete_Barrier", C.ASSET_IDS["pbr_barrier_concrete"], 0.90, True, (0.76, 0.74, 0.69, 1.0), (0.38, 0.36, 0.33, 1.0), (0.72, 0.90), 0.82, env_root),
        "proving_ground_berm": _build_ground_or_concrete("Mat_Smoke_Proving_Berm", C.ASSET_IDS["pbr_proving_ground"], 1.0, False, (0.82, 0.72, 0.56, 1.0), (0.44, 0.36, 0.25, 1.0), (0.80, 0.95), 0.94, env_root, macro_scale=0.08),
        "sandbag_burlap": _build_sandbag_burlap(),
        "target_ar500_steel": _build_metal_pbr("Mat_Smoke_Target_AR500", C.ASSET_IDS["pbr_brushed_metal"], "Metal009", 4.5, (0.52, 0.54, 0.56, 1.0), (0.38, 0.40, 0.42, 1.0), (0.78, 0.80, 0.82, 1.0), (0.30, 0.52), 0.86, 0.40),
        "chainlink_wire": chain_mat,
        **MV.build_vfx_materials(roots),
    }
