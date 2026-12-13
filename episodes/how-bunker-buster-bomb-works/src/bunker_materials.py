"""bunker_materials.py — Real 2K PBR & AgX Ordnance/Geological/Bunker Materials for S2-23 (<= 350 lines).

All hero metals, concrete slabs, granite bedrock & desert plateau built via `cc0_assets.build_pbr_material`
from verified 2K CC0 maps (`Metal009`, `Metal038`, `PaintedMetal006`, `aerial_rocks_04`,
`rock_face_03`, `dark_rock`, `Rock051`, `Rock030`, `concrete_floor_worn_001`, `concrete_layers_02`,
`cracked_concrete_wall`, `concrete_wall_006`, `Concrete031`, `Concrete033`, `Concrete036`, `Concrete044D`).
Uses exclusively verified smooth 2K CC0 PBR packs from `ASSET_MANIFEST.json`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import bunker_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA
DARK_SPEC: RGBA = (0.16, 0.18, 0.20, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Fetch warm-cached 2K CC0 PBR maps (`albedo`, `normal`, `roughness`, `metallic`, `ao`, `displacement`)."""
    specs = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in specs:
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _new_pbr_base(
    name: str, maps: dict[str, Path], *, scale: float = 1.0, box: bool = True,
    norm_str: float = 0.65, tint: RGBA | None = None, coord_obj: Any = None,
) -> tuple[bpy.types.Material, Any, Any, Any]:
    """Build a fresh 2K PBR material via `cc0.build_pbr_material` and return `(mat, nt, bsdf, out)`."""
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(
        name, maps, scale=scale, box_projection=box, box_blend=0.25,
        normal_strength=norm_str, roughness_mult=1.0, tint_rgba=tint, coord_object=coord_obj,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    return mat, nt, bsdf, out


def _remap_roughness(nt: Any, bsdf: Any, rng: tuple[float, float], vec_sock: Any) -> None:
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.14, 0.86, rng[0], rng[1]), inp)
    else:
        n_s = MV.noise(nt, vec_sock, 110.0, detail=6.0).outputs["Fac"]
        nt.links.new(MV.map_range(nt, n_s, 0.20, 0.80, rng[0], rng[1]), inp)


def _remap_metallic(nt: Any, bsdf: Any, met_val: float) -> None:
    inp = bsdf.inputs["Metallic"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        if met_val > 0.25:
            nt.links.new(MV.map_range(nt, src, 0.0, 1.0, max(0.0, met_val - 0.10), met_val), inp)
        else:
            inp.default_value = float(met_val)
    else:
        inp.default_value = float(met_val)


def _enhance_metal_color(
    nt: Any, bsdf: Any, vec_sock: Any, tint: RGBA, edge_rgba: RGBA, *,
    desat: bool = True, edge_wear: float = 0.32, scorch_streaks: bool = False, coord_obj: Any = None,
) -> Any | None:
    """Desaturate steel PBR -> linear tint -> cavity AO -> optional scorch streaks -> Pointiness edge wear."""
    inp = bsdf.inputs["Base Color"]
    col, streak_sock = None, None
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        if desat:
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(src, bw.inputs["Color"])
            src = MV.map_range(nt, bw.outputs["Val"], 0.16, 0.88, 0.70, 1.28)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = tint
        nt.links.new(src, mx.inputs[6])
        col = mx.outputs[2]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.045
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (tint[0] * 0.38, tint[1] * 0.38, tint[2] * 0.38, 1.0)
    col = MV.mix_n(nt, "RGBA", ao_f, dark_c, tint, b_sock=col)
    if scorch_streaks:
        st_vec = MV.obj_vec(nt, coord_obj, (14.0, 14.0, 1.85))
        streak_sock = MV.map_range(nt, MV.noise(nt, st_vec, 4.8, detail=7.0, rough=0.66, dist=0.45).outputs["Fac"], 0.36, 0.78, 0.0, 0.56, "SMOOTHSTEP")
        soot_c = (tint[0] * 0.24, tint[1] * 0.22, tint[2] * 0.20, 1.0)
        col = MV.mix_n(nt, "RGBA", streak_sock, tint, soot_c, a_sock=col)
    if edge_wear > 1e-3:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MV.noise(nt, vec_sock, 145.0, detail=6.5, rough=0.64).outputs["Fac"]
        wear = MV.math_n(
            nt, "MULTIPLY",
            MV.map_range(nt, geom.outputs["Pointiness"], 0.535, 0.615, 0.0, 1.0, "SMOOTHSTEP"),
            MV.map_range(nt, chip, 0.30, 0.84, 0.16, edge_wear), clamp=True,
        )
        col = MV.mix_n(nt, "RGBA", wear, tint, edge_rgba, a_sock=col)
    nt.links.new(col, inp)
    return streak_sock


def _build_metal_pbr(
    name: str, maps: dict[str, Path], tint: RGBA, edge_rgba: RGBA, *,
    scale: float, met: float, rough_rng: tuple[float, float], aniso: float = 0.35,
    norm_str: float = 0.50, edge_wear: float = 0.30, desat: bool = True, coord_obj: Any = None,
    scorch_streaks: bool = False, lathe_grooves: bool = False, rebar_ribs: bool = False, spec_lvl: float = 0.58,
) -> tuple[bpy.types.Material, Any, Any]:
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    streak = _enhance_metal_color(nt, bsdf, vec, tint, edge_rgba, desat=desat, edge_wear=edge_wear, scorch_streaks=scorch_streaks, coord_obj=coord_obj)
    _remap_metallic(nt, bsdf, met)
    _remap_roughness(nt, bsdf, rough_rng, vec)
    if streak is not None and bsdf.inputs["Roughness"].is_linked:
        r_src = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.math_n(nt, "ADD", r_src, MV.math_n(nt, "MULTIPLY", streak, v1=0.22), clamp=True), bsdf.inputs["Roughness"])
    if lathe_grooves or rebar_ribs:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"
        wv.bands_direction = "DIAGONAL" if rebar_ribs else "Z"
        wv.inputs["Scale"].default_value = 52.0 if rebar_ribs else 95.0
        wv.inputs["Distortion"].default_value = 0.40 if rebar_ribs else 0.35
        nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
        n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.44 if rebar_ribs else 0.16, 0.0024 if rebar_ribs else 0.0005, normal_in=n_in)
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_lvl), (("Specular Tint",), DARK_SPEC), (("Coat Weight",), 0.0)))
    return mat, nt, bsdf


def _wire_nose_friction_glow(nt: Any, bsdf: Any, gbu_root: Any, z_min: float, z_max: float) -> None:
    """Wire animatable molten red-amber slab-penetration glow (`Nose_Heat_Glow`) over `Z_local = z_min..z_max`."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, gbu_root, (1.0, 1.0, 1.0)), sep.inputs["Vector"])
    tip_band = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, sep.outputs["Z"], z_min, z_max, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    streaks = MV.noise(nt, MV.obj_vec(nt, gbu_root, (14.0, 14.0, 2.2)), 5.5, detail=6.0, rough=0.65).outputs["Fac"]
    heat_mask = MV.math_n(nt, "MULTIPLY", tip_band, MV.map_range(nt, streaks, 0.24, 0.82, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.22, 0.006, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", heat_mask, MV.val_node(nt, "Nose_Heat_Glow", 0.0)), bsdf.inputs["Emission Strength"])


def _build_gbu_nose_steel(maps: dict[str, Path], gbu_root: Any) -> bpy.types.Material:
    """Hardened solid forged steel alloy nose cone with scorch ablation & animatable friction glow (`Nose_Heat_Glow`)."""
    mat, nt, bsdf = _build_metal_pbr(
        "Mat_GBU28_Nose_Steel", maps, (0.140, 0.155, 0.138, 1.0), (0.64, 0.66, 0.70, 1.0),
        scale=1.6, met=0.95, rough_rng=(0.18, 0.38), aniso=0.50, norm_str=0.54, edge_wear=0.46,
        coord_obj=gbu_root, scorch_streaks=True,
    )
    _wire_nose_friction_glow(nt, bsdf, gbu_root, 0.02, 0.64)
    return mat


def _build_gbu_cnc_nose_cut(maps: dict[str, Path], gbu_root: Any) -> bpy.types.Material:
    """Dark machined gunmetal nose cutaway face wired to `Nose_Heat_Glow` over `Z_local=0.04..0.58m`."""
    mat, nt, bsdf = _build_metal_pbr(
        "Mat_GBU28_CNC_Nose_Cut", maps, (0.34, 0.37, 0.41, 1.0), (0.62, 0.65, 0.70, 1.0),
        scale=2.4, met=0.96, rough_rng=(0.18, 0.34), aniso=0.55, norm_str=0.34, edge_wear=0.22,
        coord_obj=gbu_root, lathe_grooves=True,
    )
    _wire_nose_friction_glow(nt, bsdf, gbu_root, 0.04, 0.58)
    return mat


def _build_gbu_stencil_mark(gbu_root: Any) -> bpy.types.Material:
    """Physical non-emissive matte tactical off-white stencil `'GBU-28 // GOYAL S MO'` (`Emission Strength = 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_GBU28_Stencil_Mark", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, gbu_root, (18.0, 18.0, 18.0)), 32.0, detail=6.0, rough=0.65).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.25, 0.80, 0.0, 1.0), (0.72, 0.70, 0.64, 1.0), (0.85, 0.83, 0.77, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.82), (("Specular IOR Level", "Specular"), 0.20), (("Emission Strength",), 0.0)))
    MV.add_bump(nt, n, bsdf, 0.06, 0.0005)
    return mat


def _build_seeker_optics() -> bpy.types.Material:
    """Muted dark tactical coated seeker optical lens with LightPath shadow bypass."""
    mat, nt, bsdf, out = MV.new_mat("Mat_GBU28_Seeker_Optics", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.025, 0.036, 0.048, 1.0)), (("Metallic",), 0.10), (("Roughness",), 0.14), (("IOR",), 1.52), (("Transmission Weight", "Transmission"), 0.42), (("Coat Weight",), 0.45), (("Coat Roughness",), 0.08)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_htvsf_pcb(fuze_root: Any) -> bpy.types.Material:
    """Smart HTVSF tail accelerometer emerald PCB with etched micro-trace bump & animatable `PCB_Trace_Glow`."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HTVSF_Emerald_PCB", principled=True)
    o_vec = MV.obj_vec(nt, fuze_root, (32.0, 32.0, 32.0))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 6.0, 0.6
    nt.links.new(o_vec, wv.inputs["Vector"])
    tr = MV.map_range(nt, wv.outputs["Fac"], 0.70, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", tr, (0.014, 0.145, 0.048, 1.0), (0.042, 0.280, 0.095, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.08), (("Roughness",), 0.34), (("Coat Weight",), 0.58), (("Coat Roughness",), 0.14), (("Emission Color",), MV.TELEMETRY_GREEN)))
    nt.links.new(MV.math_n(nt, "MULTIPLY", tr, MV.val_node(nt, "PCB_Trace_Glow", 0.0)), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, tr, bsdf, 0.14, 0.0006)
    return mat


def _build_htvsf_ic_chip(fuze_root: Any) -> bpy.types.Material:
    """Dark matte epoxy HTVSF accelerometer microchip package (VDI-30 micro-pebble texture)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HTVSF_IC_Chip", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, fuze_root, (140.0, 140.0, 140.0)), 6.0, detail=7.0, rough=0.68).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.022, 0.024, 0.028, 1.0)), (("Metallic",), 0.02), (("Roughness",), 0.44), (("Specular IOR Level", "Specular"), 0.40)))
    MV.add_bump(nt, n, bsdf, 0.10, 0.0004)
    return mat


def _build_htvsf_led(name: str, off_rgba: RGBA, on_rgba: RGBA, default_strength: float) -> bpy.types.Material:
    """Animatable HTVSF tail fuze LED indicator (`LED_Strength` ShaderNodeValue for Stage-2B keyframing)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), off_rgba), (("Metallic",), 0.0), (("Roughness",), 0.12), (("Coat Weight",), 0.90), (("Coat Roughness",), 0.05), (("Emission Color",), on_rgba)))
    nt.links.new(MV.val_node(nt, "LED_Strength", default_strength), bsdf.inputs["Emission Strength"])
    return mat


def _build_pbxn109_explosive(gbu_root: Any) -> bpy.types.Material:
    """Camera-readable granular cast PBXN-109 military explosive (ochre-olive, dark binder pits, Al flecks, Bump 0.78)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_GBU28_PBXN109_Fill", principled=True)
    o_vec = MV.obj_vec(nt, gbu_root, (1.0, 1.0, 1.0))
    coarse = MV.noise(nt, o_vec, 8.0, detail=6.0, rough=0.68, dist=0.35).outputs["Fac"]
    clumps = MV.noise(nt, o_vec, 32.0, detail=7.5, rough=0.74, dist=0.25).outputs["Fac"]
    grit = MV.noise(nt, o_vec, 85.0, detail=8.0, rough=0.80).outputs["Fac"]
    al_fleck = MV.map_range(nt, MV.noise(nt, o_vec, 48.0, detail=6.5, rough=0.76).outputs["Fac"], 0.68, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    pits = MV.map_range(nt, clumps, 0.18, 0.38, 1.0, 0.0, "SMOOTHSTEP")
    base = MV.mix_n(nt, "RGBA", MV.map_range(nt, coarse, 0.24, 0.78, 0.0, 1.0), (0.042, 0.036, 0.022, 1.0), (0.145, 0.118, 0.064, 1.0))
    pitted = MV.mix_n(nt, "RGBA", pits, (0.042, 0.036, 0.022, 1.0), (0.016, 0.014, 0.010, 1.0), a_sock=base)
    speckled = MV.mix_n(nt, "RGBA", al_fleck, (0.08, 0.07, 0.05, 1.0), (0.36, 0.34, 0.28, 1.0), a_sock=pitted)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.055
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.014, 0.012, 0.008, 1.0), (0.10, 0.08, 0.05, 1.0), b_sock=speckled), bsdf.inputs["Base Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", al_fleck, v1=0.38, clamp=True), bsdf.inputs["Metallic"])
    nt.links.new(MV.map_range(nt, grit, 0.20, 0.85, 0.68, 0.94), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.24),))
    bump_h = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", clumps, v1=0.60), MV.math_n(nt, "MULTIPLY", grit, v1=0.40))
    MV.add_bump(nt, bump_h, bsdf, 0.78, 0.008)
    return mat


def _build_geology_pbr(
    name: str, maps: dict[str, Path], tint: RGBA, *, scale: float, box: bool = True,
    norm_str: float = 0.80, rough_rng: tuple[float, float] = (0.72, 0.96),
    stratified: bool = False, coord_obj: Any = None, spec_lvl: float = 0.22, extra_rock_bump: bool = False,
) -> bpy.types.Material:
    """Build 2K concrete/bedrock/desert PBR shader with optional horizontal strata bands & rough granite fissure bump."""
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=box, norm_str=norm_str, tint=tint, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    _remap_roughness(nt, bsdf, rough_rng, vec)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), spec_lvl), (("Coat Weight",), 0.0)))
    if stratified and bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction = "BANDS", "Z"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 0.34, 3.8, 6.5
        nt.links.new(MV.obj_vec(nt, coord_obj, (0.30, 0.30, 1.0)), wv.inputs["Vector"])
        strata = MV.map_range(nt, wv.outputs["Fac"], 0.12, 0.88, 0.50, 1.22, "SMOOTHSTEP")
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.72
        nt.links.new(src, mx.inputs[6])
        nt.links.new(MV.mix_n(nt, "RGBA", strata, (0.42, 0.36, 0.30, 1.0), (0.96, 0.90, 0.82, 1.0)), mx.inputs[7])
        nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    if extra_rock_bump:
        rk = MV.domain_warped_noise(nt, MV.obj_vec(nt, coord_obj, (0.85, 0.85, 1.15)), 1.4, 0.16, 4.8, detail=8.0, rough=0.76, dist=0.65)
        n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, rk, bsdf, 0.72, 0.025, normal_in=n_in)
    return mat


def _build_caged_bulb_glass() -> bpy.types.Material:
    """Warm tungsten glowing glass bulb for bunker fixtures (shadow-bypassed, dark metal cage stays unlit)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Bunker_Tungsten_Bulb", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (1.0, 0.86, 0.60, 1.0)), (("Roughness",), 0.14), (("Emission Color",), (1.0, 0.72, 0.30, 1.0)), (("Emission Strength",), 14.0)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 2K PBR ordnance, HTVSF electronics, concrete/bedrock geology & AgX VFX materials for S2-23."""
    gbu_root, fuze_root, env_root = MV.pick_root(local_roots, "gbu28", "hero"), MV.pick_root(local_roots, "fuze", "gbu28", "hero"), MV.pick_root(local_roots, "env", "bunker", "hero")
    m_steel = _fetch_pbr("ambientcg", "Metal009")
    m_cnc = m_dark = _fetch_pbr("ambientcg", "Metal038", fallback=("ambientcg", "Metal009"))
    m_paint = _fetch_pbr("ambientcg", "PaintedMetal006", fallback=("ambientcg", "Metal009"))
    m_desert, m_apron = _fetch_pbr("polyhaven", "aerial_rocks_04"), _fetch_pbr("polyhaven", "concrete_floor_worn_001")
    m_rock_s = _fetch_pbr("polyhaven", "rock_face_03", fallback=("ambientcg", "Rock051"))
    m_rock_d = _fetch_pbr("polyhaven", "dark_rock", fallback=("ambientcg", "Rock030"))
    m_layers = _fetch_pbr("polyhaven", "concrete_layers_02", fallback=("polyhaven", "concrete_floor_worn_001"))
    m_crack = _fetch_pbr("polyhaven", "cracked_concrete_wall", fallback=("ambientcg", "Concrete044D"))
    m_wall = _fetch_pbr("polyhaven", "concrete_wall_006", fallback=("ambientcg", "Concrete031"))
    m_vault = _fetch_pbr("ambientcg", "Concrete031", fallback=("polyhaven", "concrete_wall_006"))
    m_col = _fetch_pbr("ambientcg", "Concrete033", fallback=("polyhaven", "concrete_wall_006"))

    gold_mat, _, gold_bsdf, _ = MV.new_mat("Mat_HTVSF_Gold_Leads", principled=True)
    MV.set_bsdf(gold_bsdf, ((("Base Color",), (0.94, 0.72, 0.24, 1.0)), (("Metallic",), 0.98), (("Roughness",), 0.18)))
    smd_mat, _, smd_bsdf, _ = MV.new_mat("Mat_HTVSF_SMD_Ceramic", principled=True)
    MV.set_bsdf(smd_bsdf, ((("Base Color",), (0.48, 0.34, 0.20, 1.0)), (("Metallic",), 0.05), (("Roughness",), 0.36)))
    joint_mat, _, joint_bsdf, _ = MV.new_mat("Mat_Apron_Expansion_Joint", principled=True)
    MV.set_bsdf(joint_bsdf, ((("Base Color",), (0.042, 0.040, 0.038, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.92)))

    mats: dict[str, Any] = {
        "gbu_forged_steel": _build_metal_pbr("Mat_GBU28_Forged_Steel", m_steel, (0.140, 0.158, 0.138, 1.0), (0.66, 0.68, 0.72, 1.0), scale=1.4, met=0.94, rough_rng=(0.18, 0.38), aniso=0.44, edge_wear=0.44, coord_obj=gbu_root, scorch_streaks=True)[0],
        "gbu_stencil_band": _build_metal_pbr("Mat_GBU28_Stencil_Band", m_steel, (0.085, 0.098, 0.086, 1.0), (0.42, 0.44, 0.46, 1.0), scale=1.5, met=0.86, rough_rng=(0.38, 0.56), aniso=0.18, edge_wear=0.22, coord_obj=gbu_root, scorch_streaks=True, spec_lvl=0.34)[0],
        "gbu_nose_steel": _build_gbu_nose_steel(m_steel, gbu_root),
        "gbu_tail_steel": _build_metal_pbr("Mat_GBU28_Tail_Steel", m_dark, (0.115, 0.128, 0.135, 1.0), (0.58, 0.60, 0.64, 1.0), scale=1.8, met=0.92, rough_rng=(0.20, 0.40), aniso=0.38, edge_wear=0.40, coord_obj=gbu_root, scorch_streaks=True)[0],
        "gbu_cnc_cutaway": _build_metal_pbr("Mat_GBU28_CNC_Cutaway", m_cnc, (0.34, 0.37, 0.41, 1.0), (0.62, 0.65, 0.70, 1.0), scale=2.4, met=0.96, rough_rng=(0.18, 0.34), aniso=0.55, norm_str=0.34, edge_wear=0.22, coord_obj=gbu_root, lathe_grooves=True)[0],
        "gbu_cnc_nose_cut": _build_gbu_cnc_nose_cut(m_cnc, gbu_root),
        "gbu_bolt_steel": _build_metal_pbr("Mat_GBU28_Bolt_Steel", m_cnc, (0.28, 0.30, 0.33, 1.0), (0.82, 0.84, 0.88, 1.0), scale=3.6, met=0.96, rough_rng=(0.15, 0.28), aniso=0.48, edge_wear=0.45, coord_obj=gbu_root)[0],
        "gbu_brass_ring": _build_metal_pbr("Mat_GBU28_Brass_Ring", m_cnc, (0.48, 0.36, 0.16, 1.0), (0.72, 0.60, 0.32, 1.0), scale=3.2, met=0.92, rough_rng=(0.24, 0.40), aniso=0.38, edge_wear=0.28, coord_obj=gbu_root)[0],
        "gbu_seeker_optics": _build_seeker_optics(), "gbu_stencil_mark": _build_gbu_stencil_mark(gbu_root),
        "mk82_olive_paint": _build_metal_pbr("Mat_MK82_Olive_Paint", m_paint, (0.24, 0.29, 0.15, 1.0), (0.52, 0.54, 0.50, 1.0), scale=1.5, met=0.18, rough_rng=(0.46, 0.68), aniso=0.0, norm_str=0.42, edge_wear=0.36, coord_obj=gbu_root)[0],
        "mk82_tail_steel": _build_metal_pbr("Mat_MK82_Tail_Steel", m_steel, (0.18, 0.20, 0.17, 1.0), (0.54, 0.56, 0.58, 1.0), scale=1.8, met=0.86, rough_rng=(0.30, 0.50), coord_obj=gbu_root)[0],
        "b2_ram_composite": _build_metal_pbr("Mat_B2_RAM_Composite", m_dark, (0.065, 0.072, 0.082, 1.0), (0.22, 0.24, 0.26, 1.0), scale=0.45, met=0.22, rough_rng=(0.56, 0.76), aniso=0.0, edge_wear=0.08, coord_obj=env_root)[0],
        "htvsf_pcb": _build_htvsf_pcb(fuze_root), "htvsf_ic_chip": _build_htvsf_ic_chip(fuze_root),
        "htvsf_gold_leads": gold_mat, "htvsf_smd_ceramic": smd_mat,
        "htvsf_cradle_alloy": _build_metal_pbr("Mat_HTVSF_Cradle_Alloy", m_cnc, (0.30, 0.33, 0.37, 1.0), (0.76, 0.80, 0.84, 1.0), scale=3.2, met=0.92, rough_rng=(0.18, 0.32), aniso=0.52, edge_wear=0.36, coord_obj=fuze_root)[0],
        "htvsf_led_floor_1": _build_htvsf_led("Mat_HTVSF_Floor_LED_1", (0.04, 0.20, 0.08, 1.0), MV.TELEMETRY_GREEN, 0.15),
        "htvsf_led_floor_2": _build_htvsf_led("Mat_HTVSF_Floor_LED_2", (0.04, 0.20, 0.08, 1.0), MV.TELEMETRY_GREEN, 0.15),
        "htvsf_led_floor_3": _build_htvsf_led("Mat_HTVSF_Floor_LED_3", (0.04, 0.20, 0.08, 1.0), MV.TELEMETRY_GREEN, 0.15),
        "htvsf_led_arm": _build_htvsf_led("Mat_HTVSF_Arm_LED", (0.24, 0.12, 0.02, 1.0), MV.TELEMETRY_AMBER, 0.10),
        "pbxn109_explosive": _build_pbxn109_explosive(gbu_root),
        "roof_concrete_apron": _build_geology_pbr("Mat_Bunker_Roof_Apron", m_apron, (0.58, 0.55, 0.49, 1.0), scale=0.35, norm_str=0.84, rough_rng=(0.76, 0.95), coord_obj=env_root),
        "apron_expansion_joint": joint_mat,
        "concrete_slab_cutaway": _build_geology_pbr("Mat_Bunker_Concrete_Slab", m_layers, (0.48, 0.47, 0.45, 1.0), scale=0.45, norm_str=0.88, rough_rng=(0.78, 0.96), coord_obj=env_root),
        "cracked_concrete": _build_geology_pbr("Mat_Bunker_Cracked_Concrete", m_crack, (0.38, 0.37, 0.35, 1.0), scale=0.55, norm_str=0.94, rough_rng=(0.82, 0.97), coord_obj=env_root, spec_lvl=0.16),
        "charred_rubble": _build_geology_pbr("Mat_Bunker_Charred_Rubble", m_crack, (0.085, 0.080, 0.075, 1.0), scale=0.65, norm_str=1.05, rough_rng=(0.88, 0.99), coord_obj=env_root, spec_lvl=0.12),
        "rebar_steel": _build_metal_pbr("Mat_Bunker_Rebar_Steel", m_dark, (0.130, 0.125, 0.120, 1.0), (0.56, 0.58, 0.62, 1.0), scale=3.2, met=0.88, rough_rng=(0.36, 0.56), aniso=0.28, norm_str=0.68, edge_wear=0.32, coord_obj=env_root, rebar_ribs=True)[0],
        "bedrock_strata": _build_geology_pbr("Mat_Bunker_Bedrock_Strata", m_rock_s, (0.28, 0.24, 0.20, 1.0), scale=0.26, norm_str=1.18, rough_rng=(0.88, 0.99), stratified=True, coord_obj=env_root, spec_lvl=0.14, extra_rock_bump=True),
        "bedrock_deep": _build_geology_pbr("Mat_Bunker_Bedrock_Deep", m_rock_d, (0.22, 0.19, 0.16, 1.0), scale=0.24, norm_str=1.18, rough_rng=(0.88, 0.99), stratified=True, coord_obj=env_root, spec_lvl=0.14, extra_rock_bump=True),
        "desert_terrain": _build_geology_pbr("Mat_Desert_Plateau", m_desert, (0.76, 0.62, 0.46, 1.0), scale=1.0, box=False, norm_str=0.88, rough_rng=(0.82, 0.97), coord_obj=env_root),
        "bunker_interior_wall": _build_geology_pbr("Mat_Bunker_Interior_Wall", m_wall, (0.42, 0.43, 0.42, 1.0), scale=0.40, norm_str=0.76, rough_rng=(0.78, 0.95), coord_obj=env_root, spec_lvl=0.18),
        "vault_formwork_wall": _build_geology_pbr("Mat_Bunker_Vault_Wall", m_vault, (0.38, 0.40, 0.41, 1.0), scale=0.38, norm_str=0.78, rough_rng=(0.78, 0.95), coord_obj=env_root, spec_lvl=0.18),
        "bunker_column_concrete": _build_geology_pbr("Mat_Bunker_Column", m_col, (0.44, 0.44, 0.43, 1.0), scale=0.45, norm_str=0.80, rough_rng=(0.78, 0.95), coord_obj=env_root, spec_lvl=0.18),
        "bunker_floor_soot": _build_geology_pbr("Mat_Bunker_Floor_Soot", m_apron, (0.14, 0.14, 0.14, 1.0), scale=0.42, norm_str=0.86, rough_rng=(0.86, 0.98), coord_obj=env_root, spec_lvl=0.14),
        "caged_bulb_glass": _build_caged_bulb_glass(),
    }
    mats.update(MV.build_vfx_materials(local_roots))
    return mats
