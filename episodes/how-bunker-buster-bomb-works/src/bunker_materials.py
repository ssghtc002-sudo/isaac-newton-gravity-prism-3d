"""bunker_materials.py — V2.5 Real 2K PBR Ordnance, Raw Poured Concrete, Fiberglass PCB & Tactical Glass Shaders (<= 345 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import bunker_mat_geo as MG
import bunker_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA
METAL_SPEC: RGBA = (0.64, 0.68, 0.74, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    specs = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in specs:
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _remap_metallic(nt: Any, bsdf: Any, met_val: float) -> None:
    inp = bsdf.inputs["Metallic"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        if met_val > 0.25:
            nt.links.new(MV.map_range(nt, src, 0.0, 1.0, max(0.0, met_val - 0.06), met_val), inp)
        else:
            inp.default_value = float(met_val)
    else:
        inp.default_value = float(met_val)


def _enhance_metal_color(
    nt: Any, bsdf: Any, vec_sock: Any, tint: RGBA, edge_rgba: RGBA, *,
    desat: bool = True, edge_wear: float = 0.24, scorch_streaks: bool = False, coord_obj: Any = None,
) -> Any | None:
    inp = bsdf.inputs["Base Color"]
    col, streak_sock = None, None
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        if desat:
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(src, bw.inputs["Color"])
            src = MV.map_range(nt, bw.outputs["Val"], 0.16, 0.88, 0.78, 1.20)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = tint
        nt.links.new(src, mx.inputs[6])
        col = mx.outputs[2]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.055
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (tint[0] * 0.44, tint[1] * 0.44, tint[2] * 0.44, 1.0)
    col = MV.mix_n(nt, "RGBA", ao_f, dark_c, tint, b_sock=col)
    if scorch_streaks:
        st_vec = MV.obj_vec(nt, coord_obj, (14.0, 14.0, 2.1))
        streak_sock = MV.map_range(nt, MV.noise(nt, st_vec, 5.2, detail=7.0, rough=0.68, dist=0.45).outputs["Fac"], 0.42, 0.80, 0.0, 0.48, "SMOOTHSTEP")
        soot_c = (tint[0] * 0.42, tint[1] * 0.40, tint[2] * 0.38, 1.0)
        col = MV.mix_n(nt, "RGBA", streak_sock, tint, soot_c, a_sock=col)
    if edge_wear > 1e-3:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MV.noise(nt, vec_sock, 165.0, detail=6.5, rough=0.66).outputs["Fac"]
        wear = MV.math_n(
            nt, "MULTIPLY",
            MV.map_range(nt, geom.outputs["Pointiness"], 0.542, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
            MV.map_range(nt, chip, 0.38, 0.84, 0.08, edge_wear), clamp=True,
        )
        col = MV.mix_n(nt, "RGBA", wear, tint, edge_rgba, a_sock=col)
    nt.links.new(col, inp)
    return streak_sock


def _build_metal_pbr(
    name: str, maps: dict[str, Path], tint: RGBA, edge_rgba: RGBA, *,
    scale: float, met: float, rough_rng: tuple[float, float], aniso: float = 0.38,
    norm_str: float = 0.52, edge_wear: float = 0.22, desat: bool = True, coord_obj: Any = None,
    scorch_streaks: bool = False, lathe_grooves: bool = False, rebar_ribs: bool = False, spec_lvl: float = 0.52,
) -> tuple[bpy.types.Material, Any, Any]:
    mat, nt, bsdf, _ = MG._new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    streak = _enhance_metal_color(nt, bsdf, vec, tint, edge_rgba, desat=desat, edge_wear=edge_wear, scorch_streaks=scorch_streaks, coord_obj=coord_obj)
    _remap_metallic(nt, bsdf, met)
    MG._remap_roughness(nt, bsdf, rough_rng, vec)
    if streak is not None and bsdf.inputs["Roughness"].is_linked:
        r_src = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.math_n(nt, "ADD", r_src, MV.math_n(nt, "MULTIPLY", streak, v1=0.16), clamp=True), bsdf.inputs["Roughness"])
    if lathe_grooves or rebar_ribs:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"
        wv.bands_direction = "DIAGONAL" if rebar_ribs else "Z"
        wv.inputs["Scale"].default_value = 62.0 if rebar_ribs else 140.0
        wv.inputs["Distortion"].default_value = 0.38 if rebar_ribs else 0.22
        nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
        n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.72 if rebar_ribs else 0.34, 0.0032 if rebar_ribs else 0.0008, normal_in=n_in)
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_lvl), (("Specular Tint",), METAL_SPEC), (("Coat Weight",), 0.0)))
    return mat, nt, bsdf


def _wire_nose_friction_glow(nt: Any, bsdf: Any, gbu_root: Any, z_min: float, z_max: float) -> None:
    """Dark parkerized 4340 gunmetal steel -> smooth incandescent molten thermal gradient along leading ogive cone."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, gbu_root, (1.0, 1.0, 1.0)), sep.inputs["Vector"])
    tip_lin = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, sep.outputs["Z"], z_min, z_max, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    tip_band = MV.math_n(nt, "POWER", tip_lin, v1=1.85, clamp=True)
    streaks = MV.noise(nt, MV.obj_vec(nt, gbu_root, (18.0, 18.0, 2.4)), 6.2, detail=6.0, rough=0.65).outputs["Fac"]
    heat_mask = MV.math_n(nt, "MULTIPLY", tip_band, MV.map_range(nt, streaks, 0.20, 0.80, 0.56, 1.0, "SMOOTHSTEP"), clamp=True)
    glow_val = MV.val_node(nt, "Nose_Heat_Glow", 0.0)
    bc_inp = bsdf.inputs["Base Color"]
    if bc_inp.is_linked:
        bc_src = bc_inp.links[0].from_socket
        nt.links.remove(bc_inp.links[0])
        char_fac = MV.math_n(nt, "MULTIPLY", tip_lin, MV.map_range(nt, glow_val, 0.0, 1.5, 0.0, 0.72), clamp=True)
        nt.links.new(MV.mix_n(nt, "RGBA", char_fac, (0.048, 0.056, 0.066, 1.0), (0.016, 0.014, 0.012, 1.0), a_sock=bc_src), bc_inp)
    hot_tip = MV.math_n(nt, "POWER", heat_mask, v1=1.45, clamp=True)
    em_col = MV.mix_n(nt, "RGBA", hot_tip, (1.0, 0.28, 0.006, 1.0), (1.0, 0.64, 0.032, 1.0))
    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", heat_mask, glow_val), bsdf.inputs["Emission Strength"])


def _build_gbu_nose_steel(maps: dict[str, Path], gbu_root: Any) -> bpy.types.Material:
    mat, nt, bsdf = _build_metal_pbr(
        "Mat_GBU28_Nose_Steel", maps, (0.040, 0.048, 0.058, 1.0), (0.28, 0.32, 0.37, 1.0),
        scale=1.35, met=0.92, rough_rng=(0.25, 0.36), aniso=0.46, norm_str=0.20, edge_wear=0.16,
        coord_obj=gbu_root, scorch_streaks=False,
    )
    _wire_nose_friction_glow(nt, bsdf, gbu_root, 0.00, 0.44)
    return mat


def _build_gbu_cnc_nose_cut(maps: dict[str, Path], gbu_root: Any) -> bpy.types.Material:
    mat, nt, bsdf = _build_metal_pbr(
        "Mat_GBU28_CNC_Nose_Cut", maps, (0.060, 0.070, 0.084, 1.0), (0.24, 0.28, 0.33, 1.0),
        scale=4.2, met=0.92, rough_rng=(0.26, 0.34), aniso=0.18, norm_str=0.12, edge_wear=0.08,
        coord_obj=gbu_root, lathe_grooves=False, scorch_streaks=False, spec_lvl=0.40,
    )
    _wire_nose_friction_glow(nt, bsdf, gbu_root, 0.00, 0.40)
    return mat


def _build_gbu_stencil_mark(gbu_root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_GBU28_Stencil_Mark", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, gbu_root, (18.0, 18.0, 18.0)), 32.0, detail=6.0, rough=0.65).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.25, 0.80, 0.0, 1.0), (0.80, 0.78, 0.72, 1.0), (0.92, 0.90, 0.84, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.88), (("Specular IOR Level", "Specular"), 0.12), (("Emission Strength",), 0.0)))
    MV.add_bump(nt, n, bsdf, 0.05, 0.0004)
    return mat


def _build_seeker_optics() -> bpy.types.Material:
    mat, nt, bsdf, out = MV.new_mat("Mat_GBU28_Seeker_Optics", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.025, 0.036, 0.048, 1.0)), (("Metallic",), 0.12), (("Roughness",), 0.12), (("IOR",), 1.52), (("Transmission Weight", "Transmission"), 0.42), (("Coat Weight",), 0.45), (("Coat Roughness",), 0.08)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_htvsf_pcb(fuze_root: Any) -> bpy.types.Material:
    """Deep military forest-green FR-4 fiberglass solder mask with fine woven glass-cloth micro-texture (ZERO mint washout!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_HTVSF_Emerald_PCB", principled=True)
    o_vec = MV.obj_vec(nt, fuze_root, (1.0, 1.0, 1.0))
    wx = nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction = "BANDS", "X"
    wx.inputs["Scale"].default_value, wx.inputs["Distortion"].default_value = 95.0, 0.12
    nt.links.new(o_vec, wx.inputs["Vector"])
    wz = nt.nodes.new("ShaderNodeTexWave")
    wz.wave_type, wz.bands_direction = "BANDS", "Z"
    wz.inputs["Scale"].default_value, wz.inputs["Distortion"].default_value = 95.0, 0.12
    nt.links.new(o_vec, wz.inputs["Vector"])
    weave = MV.math_n(nt, "MULTIPLY", wx.outputs["Fac"], wz.outputs["Fac"], clamp=True)
    tr = MV.map_range(nt, weave, 0.20, 0.85, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", tr, (0.004, 0.030, 0.011, 1.0), (0.010, 0.056, 0.020, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.04), (("Roughness",), 0.24), (("Coat Weight",), 0.55), (("Coat Roughness",), 0.10), (("Emission Color",), MV.TELEMETRY_GREEN)))
    nt.links.new(MV.math_n(nt, "MULTIPLY", tr, MV.val_node(nt, "PCB_Trace_Glow", 0.0)), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, weave, bsdf, 0.14, 0.00035)
    return mat


def _build_htvsf_ic_chip(fuze_root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_HTVSF_IC_Chip", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, fuze_root, (160.0, 160.0, 160.0)), 6.0, detail=7.0, rough=0.68).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.014, 0.015, 0.018, 1.0)), (("Metallic",), 0.02), (("Roughness",), 0.40), (("Specular IOR Level", "Specular"), 0.42)))
    MV.add_bump(nt, n, bsdf, 0.12, 0.00035)
    return mat


def _build_htvsf_led(name: str, off_rgba: RGBA, on_rgba: RGBA, default_strength: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), off_rgba), (("Metallic",), 0.0), (("Roughness",), 0.12), (("Coat Weight",), 0.90), (("Coat Roughness",), 0.05), (("Emission Color",), on_rgba)))
    nt.links.new(MV.val_node(nt, "LED_Strength", default_strength), bsdf.inputs["Emission Strength"])
    return mat


def _build_pbxn109_explosive(gbu_root: Any) -> bpy.types.Material:
    """Granular ochre-tan cast Tritonal / PBXN-109 military explosive with flaked aluminum speckles (ZERO wood-plank look!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_GBU28_PBXN109_Fill", principled=True)
    o_vec = MV.obj_vec(nt, gbu_root, (1.0, 1.0, 1.0))
    grain_lo = MV.noise(nt, o_vec, 42.0, detail=7.5, rough=0.76, dist=0.22).outputs["Fac"]
    grain_md = MV.noise(nt, o_vec, 128.0, detail=8.5, rough=0.82, dist=0.14).outputs["Fac"]
    grain_hi = MV.noise(nt, o_vec, 290.0, detail=9.5, rough=0.88).outputs["Fac"]
    al_fleck = MV.map_range(nt, MV.noise(nt, o_vec, 195.0, detail=7.5, rough=0.84).outputs["Fac"], 0.68, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    pits = MV.map_range(nt, grain_md, 0.22, 0.40, 0.82, 0.0, "SMOOTHSTEP")
    base = MV.mix_n(nt, "RGBA", MV.map_range(nt, grain_lo, 0.20, 0.80, 0.0, 1.0), (0.24, 0.175, 0.072, 1.0), (0.43, 0.315, 0.138, 1.0))
    pitted = MV.mix_n(nt, "RGBA", pits, (0.24, 0.175, 0.072, 1.0), (0.11, 0.082, 0.036, 1.0), a_sock=base)
    speckled = MV.mix_n(nt, "RGBA", al_fleck, (0.28, 0.21, 0.09, 1.0), (0.64, 0.60, 0.52, 1.0), a_sock=pitted)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.06
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.06, 0.045, 0.022, 1.0), (0.32, 0.24, 0.11, 1.0), b_sock=speckled), bsdf.inputs["Base Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", al_fleck, v1=0.62, clamp=True), bsdf.inputs["Metallic"])
    nt.links.new(MV.map_range(nt, grain_hi, 0.20, 0.85, 0.64, 0.88), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.24),))
    bump_h = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", grain_md, v1=0.52), MV.math_n(nt, "MULTIPLY", grain_hi, v1=0.48))
    MV.add_bump(nt, bump_h, bsdf, 0.88, 0.0085)
    return mat


def _build_tactical_screen_mat(name: str, line_rgba: RGBA, strength: float = 1.05) -> bpy.types.Material:
    """Crisp dark-glass military tactical radar/grid display (ZERO raw Perlin-noise static rectangles!)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u, v = sep.outputs["X"], sep.outputs["Y"]
    gx = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MODULO", MV.math_n(nt, "MULTIPLY", u, v1=10.0), v1=1.0), v1=0.5)), 0.455, 0.488, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    gy = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MODULO", MV.math_n(nt, "MULTIPLY", v, v1=6.0), v1=1.0), v1=0.5)), 0.455, 0.488, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    grid = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=gx), MV.math_n(nt, "SUBTRACT", v0=1.0, s1=gy), clamp=True), v1=0.35, clamp=True)
    du, dv = MV.math_n(nt, "SUBTRACT", u, v1=0.34), MV.math_n(nt, "SUBTRACT", v, v1=0.50)
    rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", du, du), MV.math_n(nt, "MULTIPLY", dv, dv)))
    ring_m = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MODULO", MV.math_n(nt, "MULTIPLY", rad, v1=9.0), v1=1.0), v1=0.5))
    rings = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, ring_m, 0.42, 0.48, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, rad, 0.04, 0.34, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    bar_region = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u, 0.62, 0.66, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, u, 0.90, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    bars = MV.math_n(nt, "MULTIPLY", bar_region, MV.map_range(nt, MV.math_n(nt, "MODULO", MV.math_n(nt, "MULTIPLY", v, v1=11.0), v1=1.0), 0.72, 0.84, 0.0, 0.68, "SMOOTHSTEP"), clamp=True)
    frame_m = MV.math_n(nt, "MULTIPLY",
        MV.math_n(nt, "MULTIPLY", MV.map_range(nt, u, 0.02, 0.06, 0.0, 1.0), MV.map_range(nt, u, 0.94, 0.98, 1.0, 0.0), clamp=True),
        MV.math_n(nt, "MULTIPLY", MV.map_range(nt, v, 0.03, 0.08, 0.0, 1.0), MV.map_range(nt, v, 0.92, 0.97, 1.0, 0.0), clamp=True), clamp=True)
    sig = MV.math_n(nt, "MULTIPLY", frame_m, MV.math_n(nt, "MAXIMUM", grid, MV.math_n(nt, "MAXIMUM", rings, bars, clamp=True), clamp=True), clamp=True)
    bg_navy: RGBA = (0.004, 0.010, 0.018, 1.0)
    em_c = MV.mix_n(nt, "RGBA", sig, bg_navy, line_rgba)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.005, 0.008, 0.012, 1.0)), (("Metallic",), 0.04), (("Roughness",), 0.08), (("Coat Weight",), 0.88), (("Coat Roughness",), 0.04)))
    nt.links.new(em_c, bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "ADD", v0=0.06, s1=MV.math_n(nt, "MULTIPLY", sig, v1=float(strength))), bsdf.inputs["Emission Strength"])
    return mat


def _build_simple_pbr(name: str, maps: dict[str, Path], tint: RGBA, *, scale: float, rough_rng: tuple[float, float], norm_str: float = 0.65, sheen: float = 0.0, spec_lvl: float = 0.25, coord_obj: Any = None) -> bpy.types.Material:
    mat, nt, bsdf, _ = MG._new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, tint=tint, coord_obj=coord_obj)
    MG._remap_roughness(nt, bsdf, rough_rng, MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)))
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), spec_lvl), (("Sheen Weight",), sheen)))
    return mat


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """V2.7 2K PBR forged gunmetal, brushed collar, weathered concrete roof+cutaway rim & anti-band deep earth."""
    gbu_root = MV.pick_root(local_roots, "gbu28", "hero")
    fuze_root = MV.pick_root(local_roots, "fuze", "gbu28", "hero")
    env_root = MV.pick_root(local_roots, "env", "bunker", "hero")
    scorch_root = MV.pick_root(local_roots, "roof", "env")
    m_steel = _fetch_pbr("ambientcg", "Metal009")
    m_cnc = m_dark = _fetch_pbr("ambientcg", "Metal038", fallback=("ambientcg", "Metal009"))
    m_paint = _fetch_pbr("ambientcg", "PaintedMetal006", fallback=("ambientcg", "Metal009"))
    m_desert = _fetch_pbr("polyhaven", "aerial_rocks_04")
    m_rock_s = _fetch_pbr("polyhaven", "rock_face_03", fallback=("ambientcg", "Rock051"))
    m_apron = _fetch_pbr("polyhaven", "concrete_floor_02", fallback=("polyhaven", "concrete_floor_worn_001"))
    m_wall = _fetch_pbr("polyhaven", "concrete_wall_006", fallback=("polyhaven", "concrete_floor_02"))
    m_slab = m_wall
    m_floor = _fetch_pbr("polyhaven", "concrete_floor_worn_001", fallback=("polyhaven", "concrete_floor_02"))
    m_fabric = _fetch_pbr("ambientcg", "Fabric031", fallback=("polyhaven", "rough_linen"))
    m_rubber = _fetch_pbr("ambientcg", "Rubber001", fallback=("ambientcg", "Rubber004"))

    gold_mat, _, gold_bsdf, _ = MV.new_mat("Mat_HTVSF_Gold_Leads", principled=True)
    MV.set_bsdf(gold_bsdf, ((("Base Color",), (0.94, 0.72, 0.22, 1.0)), (("Metallic",), 0.98), (("Roughness",), 0.16)))
    solder_mat, _, solder_bsdf, _ = MV.new_mat("Mat_HTVSF_Solder_Silver", principled=True)
    MV.set_bsdf(solder_bsdf, ((("Base Color",), (0.72, 0.74, 0.78, 1.0)), (("Metallic",), 0.96), (("Roughness",), 0.22)))
    smd_mat, _, smd_bsdf, _ = MV.new_mat("Mat_HTVSF_SMD_Ceramic", principled=True)
    MV.set_bsdf(smd_bsdf, ((("Base Color",), (0.42, 0.28, 0.14, 1.0)), (("Metallic",), 0.05), (("Roughness",), 0.34)))
    silk_mat, _, silk_bsdf, _ = MV.new_mat("Mat_HTVSF_Silkscreen", principled=True)
    MV.set_bsdf(silk_bsdf, ((("Base Color",), (0.76, 0.78, 0.76, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.72)))
    joint_mat, _, joint_bsdf, _ = MV.new_mat("Mat_Apron_Expansion_Joint", principled=True)
    MV.set_bsdf(joint_bsdf, ((("Base Color",), (0.045, 0.042, 0.039, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.95)))
    etch_mat, _, etch_bsdf, _ = MV.new_mat("Mat_HTVSF_IC_Etch", principled=True)
    MV.set_bsdf(etch_bsdf, ((("Base Color",), (0.46, 0.48, 0.50, 1.0)), (("Metallic",), 0.25), (("Roughness",), 0.44)))

    mats: dict[str, Any] = {
        "gbu_forged_steel": _build_metal_pbr("Mat_GBU28_Forged_Steel", m_steel, (0.036, 0.043, 0.052, 1.0), (0.26, 0.30, 0.35, 1.0), scale=1.5, met=0.92, rough_rng=(0.26, 0.38), aniso=0.52, edge_wear=0.22, coord_obj=gbu_root, scorch_streaks=True)[0],
        "gbu_stencil_band": _build_metal_pbr("Mat_GBU28_Stencil_Band", m_paint, (0.048, 0.058, 0.052, 1.0), (0.22, 0.25, 0.26, 1.0), scale=1.8, met=0.22, rough_rng=(0.56, 0.70), aniso=0.05, norm_str=0.28, edge_wear=0.12, coord_obj=gbu_root, scorch_streaks=False, spec_lvl=0.16)[0],
        "gbu_nose_steel": _build_gbu_nose_steel(m_steel, gbu_root),
        "gbu_tail_steel": _build_metal_pbr("Mat_GBU28_Tail_Steel", m_dark, (0.034, 0.040, 0.049, 1.0), (0.26, 0.30, 0.34, 1.0), scale=2.0, met=0.92, rough_rng=(0.22, 0.33), aniso=0.55, edge_wear=0.24, coord_obj=gbu_root, scorch_streaks=True)[0],
        "gbu_bulkhead_collar": _build_metal_pbr("Mat_GBU28_Bulkhead_Collar", m_dark, (0.042, 0.048, 0.056, 1.0), (0.14, 0.16, 0.19, 1.0), scale=3.2, met=0.86, rough_rng=(0.34, 0.42), aniso=0.34, norm_str=0.62, edge_wear=0.04, coord_obj=gbu_root, lathe_grooves=True, spec_lvl=0.34)[0],
        "gbu_cnc_cutaway": _build_metal_pbr("Mat_GBU28_CNC_Cutaway", m_cnc, (0.105, 0.118, 0.135, 1.0), (0.38, 0.42, 0.48, 1.0), scale=2.8, met=0.95, rough_rng=(0.18, 0.30), aniso=0.58, norm_str=0.46, edge_wear=0.22, coord_obj=gbu_root, lathe_grooves=True, scorch_streaks=True)[0],
        "gbu_cnc_nose_cut": _build_gbu_cnc_nose_cut(m_cnc, gbu_root),
        "gbu_bolt_steel": _build_metal_pbr("Mat_GBU28_Bolt_Steel", m_cnc, (0.14, 0.16, 0.18, 1.0), (0.48, 0.52, 0.56, 1.0), scale=3.6, met=0.95, rough_rng=(0.20, 0.32), aniso=0.48, edge_wear=0.28, coord_obj=gbu_root)[0],
        "gbu_brass_ring": _build_metal_pbr("Mat_GBU28_Brass_Ring", m_cnc, (0.54, 0.39, 0.15, 1.0), (0.76, 0.62, 0.32, 1.0), scale=3.2, met=0.94, rough_rng=(0.20, 0.34), aniso=0.44, edge_wear=0.24, coord_obj=gbu_root)[0],
        "gbu_seeker_optics": _build_seeker_optics(), "gbu_stencil_mark": _build_gbu_stencil_mark(gbu_root),
        "mk82_olive_paint": _build_metal_pbr("Mat_MK82_Olive_Paint", m_paint, (0.20, 0.25, 0.13, 1.0), (0.44, 0.46, 0.42, 1.0), scale=1.5, met=0.18, rough_rng=(0.46, 0.68), aniso=0.0, norm_str=0.42, edge_wear=0.30, coord_obj=gbu_root)[0],
        "mk82_tail_steel": _build_metal_pbr("Mat_MK82_Tail_Steel", m_steel, (0.10, 0.12, 0.11, 1.0), (0.36, 0.38, 0.40, 1.0), scale=1.8, met=0.88, rough_rng=(0.28, 0.46), coord_obj=gbu_root)[0],
        "b2_ram_composite": _build_metal_pbr("Mat_B2_RAM_Composite", m_dark, (0.045, 0.050, 0.058, 1.0), (0.18, 0.20, 0.22, 1.0), scale=0.45, met=0.22, rough_rng=(0.56, 0.76), aniso=0.0, edge_wear=0.08, coord_obj=env_root)[0],
        "htvsf_pcb": _build_htvsf_pcb(fuze_root), "htvsf_ic_chip": _build_htvsf_ic_chip(fuze_root), "htvsf_ic_etch": etch_mat,
        "htvsf_gold_leads": gold_mat, "htvsf_solder_silver": solder_mat, "htvsf_smd_ceramic": smd_mat, "htvsf_silkscreen": silk_mat,
        "htvsf_cradle_alloy": _build_metal_pbr("Mat_HTVSF_Cradle_Alloy", m_cnc, (0.14, 0.16, 0.19, 1.0), (0.46, 0.50, 0.54, 1.0), scale=3.2, met=0.92, rough_rng=(0.20, 0.34), aniso=0.52, edge_wear=0.28, coord_obj=fuze_root)[0],
        "htvsf_wire_braid": _build_metal_pbr("Mat_HTVSF_Wire_Braid", m_cnc, (0.36, 0.20, 0.08, 1.0), (0.64, 0.40, 0.18, 1.0), scale=9.0, met=0.88, rough_rng=(0.28, 0.42), aniso=0.45, edge_wear=0.12, coord_obj=fuze_root, rebar_ribs=True)[0],
        "htvsf_led_floor_1": _build_htvsf_led("Mat_HTVSF_Floor_LED_1", (0.02, 0.14, 0.05, 1.0), MV.TELEMETRY_GREEN, 0.15),
        "htvsf_led_floor_2": _build_htvsf_led("Mat_HTVSF_Floor_LED_2", (0.02, 0.14, 0.05, 1.0), MV.TELEMETRY_GREEN, 0.15),
        "htvsf_led_floor_3": _build_htvsf_led("Mat_HTVSF_Floor_LED_3", (0.02, 0.14, 0.05, 1.0), MV.TELEMETRY_GREEN, 0.15),
        "htvsf_led_arm": _build_htvsf_led("Mat_HTVSF_Arm_LED", (0.20, 0.10, 0.02, 1.0), MV.TELEMETRY_AMBER, 0.10),
        "pbxn109_explosive": _build_pbxn109_explosive(gbu_root),
        "roof_concrete_apron": MG.build_weathered_roof_apron(m_wall, env_root, scorch_root=scorch_root),
        "apron_expansion_joint": joint_mat,
        "concrete_slab_cutaway": MG.build_geology_pbr("Mat_Bunker_Concrete_Slab", m_slab, (0.27, 0.265, 0.255, 1.0), scale=0.42, norm_str=1.18, rough_rng=(0.84, 0.97), coord_obj=env_root, spec_lvl=0.12, anti_tile=True, tie_holes=False, aggregate_bump=True, breach_scorch=True, alt_maps=m_apron),
        "bunker_cutaway_rim": MG.build_geology_pbr("Mat_Bunker_Cutaway_Rim", m_wall, (0.175, 0.170, 0.162, 1.0), scale=0.44, norm_str=1.24, rough_rng=(0.86, 0.98), coord_obj=env_root, spec_lvl=0.11, anti_tile=True, extra_rock_bump=True, aggregate_bump=True, alt_maps=m_apron),
        "cracked_concrete": MG.build_geology_pbr("Mat_Bunker_Cracked_Concrete", m_apron, (0.22, 0.215, 0.205, 1.0), scale=0.65, norm_str=1.22, rough_rng=(0.86, 0.97), coord_obj=env_root, spec_lvl=0.12, extra_rock_bump=True, aggregate_bump=True),
        "crushed_bore_rubble": MG.build_geology_pbr("Mat_Bunker_Crushed_Bore", m_apron, (0.18, 0.175, 0.168, 1.0), scale=0.80, norm_str=1.24, rough_rng=(0.88, 0.98), coord_obj=env_root, spec_lvl=0.11, extra_rock_bump=True, aggregate_bump=True),
        "charred_rubble": MG.build_geology_pbr("Mat_Bunker_Charred_Rubble", m_apron, (0.075, 0.070, 0.066, 1.0), scale=0.72, norm_str=1.22, rough_rng=(0.90, 0.99), coord_obj=env_root, spec_lvl=0.09, extra_rock_bump=True, aggregate_bump=True),
        "rebar_steel": _build_metal_pbr("Mat_Bunker_Rebar_Steel", m_dark, (0.042, 0.028, 0.020, 1.0), (0.12, 0.078, 0.055, 1.0), scale=3.4, met=0.72, rough_rng=(0.54, 0.68), aniso=0.14, norm_str=0.85, edge_wear=0.14, desat=False, coord_obj=env_root, rebar_ribs=True, spec_lvl=0.30)[0],
        "bedrock_strata": MG.build_geology_pbr("Mat_Bunker_Bedrock_Strata", m_rock_s, (0.32, 0.26, 0.20, 1.0), scale=0.20, norm_str=1.24, rough_rng=(0.86, 0.98), stratified=True, coord_obj=env_root, spec_lvl=0.12, extra_rock_bump=True, anti_tile=True),
        "bedrock_deep": MG.build_geology_pbr("Mat_Bunker_Bedrock_Deep", m_rock_s, (0.30, 0.245, 0.19, 1.0), scale=0.20, norm_str=1.24, rough_rng=(0.86, 0.98), stratified=True, coord_obj=env_root, spec_lvl=0.12, extra_rock_bump=True, anti_tile=True, wave_weight=0.06),
        "desert_terrain": MG.build_geology_pbr("Mat_Desert_Plateau", m_desert, (0.72, 0.58, 0.43, 1.0), scale=1.0, box=False, norm_str=1.18, rough_rng=(0.84, 0.98), coord_obj=env_root, extra_rock_bump=True, aggregate_bump=True),
        "bunker_interior_wall": MG.build_geology_pbr("Mat_Bunker_Interior_Wall", m_wall, (0.34, 0.35, 0.34, 1.0), scale=0.38, norm_str=0.88, rough_rng=(0.80, 0.96), coord_obj=env_root, spec_lvl=0.16, anti_tile=True, aggregate_bump=True),
        "vault_formwork_wall": MG.build_geology_pbr("Mat_Bunker_Vault_Wall", m_wall, (0.30, 0.32, 0.33, 1.0), scale=0.36, norm_str=0.88, rough_rng=(0.80, 0.96), coord_obj=env_root, spec_lvl=0.16, anti_tile=True, tie_holes=True),
        "bunker_column_concrete": MG.build_geology_pbr("Mat_Bunker_Column", m_slab, (0.24, 0.24, 0.23, 1.0), scale=0.45, norm_str=1.10, rough_rng=(0.84, 0.96), coord_obj=env_root, spec_lvl=0.13, anti_tile=True, aggregate_bump=True, alt_maps=m_apron),
        "bunker_floor_soot": MG.build_geology_pbr("Mat_Bunker_Floor_Soot", m_floor, (0.16, 0.16, 0.155, 1.0), scale=0.42, norm_str=0.95, rough_rng=(0.84, 0.97), coord_obj=env_root, spec_lvl=0.14, anti_tile=True),
        "caged_bulb_glass": MG.build_caged_bulb_glass(),
        "vault_monitor_cyan": _build_tactical_screen_mat("Mat_Vault_Monitor_Cyan", (0.08, 0.62, 0.78, 1.0), 1.05),
        "vault_monitor_amber": _build_tactical_screen_mat("Mat_Vault_Monitor_Amber", (0.95, 0.44, 0.06, 1.0), 1.10),
        "vault_chair_steel": _build_metal_pbr("Mat_Vault_Chair_Steel", m_dark, (0.042, 0.046, 0.052, 1.0), (0.18, 0.20, 0.22, 1.0), scale=2.6, met=0.78, rough_rng=(0.36, 0.50), aniso=0.22, edge_wear=0.18, coord_obj=env_root)[0],
        "vault_console_steel": _build_metal_pbr("Mat_Vault_Console_Steel", m_paint, (0.054, 0.062, 0.068, 1.0), (0.20, 0.22, 0.24, 1.0), scale=1.8, met=0.42, rough_rng=(0.44, 0.60), aniso=0.0, edge_wear=0.16, coord_obj=env_root)[0],
        "vault_chair_fabric": _build_simple_pbr("Mat_Vault_Chair_Fabric", m_fabric, (0.065, 0.070, 0.078, 1.0), scale=6.5, rough_rng=(0.82, 0.95), norm_str=0.72, sheen=0.10, spec_lvl=0.14, coord_obj=env_root),
        "vault_chair_rubber": _build_simple_pbr("Mat_Vault_Chair_Rubber", m_rubber, (0.025, 0.027, 0.030, 1.0), scale=5.0, rough_rng=(0.68, 0.84), norm_str=0.48, spec_lvl=0.22, coord_obj=env_root),
    }
    mats.update(MV.build_vfx_materials(local_roots))
    return mats
