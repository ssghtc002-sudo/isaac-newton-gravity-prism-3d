"""railgun_materials.py — Real Smooth 2K PBR Naval Railgun, Deck, Capacitor Bay & Ocean Materials (S2-25, <= 350 lines).

Built via `cc0_assets.build_pbr_material` using verified smooth 2K CC0 PBR maps:
`Metal047A`/`Metal048A` (burnished copper rails & split feed/return busbars), `Metal009`/`Metal049A`
(titanium shroud, matte Navy Battleship-Grey painted steel, smooth dark RHA armor & turret gunmetal),
`Metal032`/`Metal049A` (tungsten dart & sabot), `Metal051A` (aluminum armature sled), `Asphalt033`/
`anti_skid_tiles` (unified non-skid deck & bay floor), `Concrete034`, `aerial_rocks_04`, and `Foam003`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import railgun_mat_vfx as MV

RGBA = MV.RGBA
NAVAL_SPEC: RGBA = (0.18, 0.21, 0.24, 1.0)
COPPER_SPEC: RGBA = (0.96, 0.62, 0.40, 1.0)
CYAN_EDGE_A: RGBA = (0.00, 0.45, 1.00, 1.0)
CYAN_EDGE_B: RGBA = (0.00, 0.56, 1.00, 1.0)


def _fetch_pbr(primary: tuple[str, str], fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Fetch cached 2K AmbientCG or Poly Haven PBR map dictionary."""
    for src, aid in ((primary, fallback) if fallback else (primary,)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _find_bsdf(nt: Any) -> Any:
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _build_pbr_enhanced(
    name: str, primary: tuple[str, str], fallback: tuple[str, str] | None, *,
    scale: float = 1.0, box: bool = True, tint: RGBA, edge: RGBA, rough_mult: float = 1.0,
    rough_fallback: float = 0.36, metallic: float = 0.90, normal_str: float = 0.55,
    aniso: float = 0.42, coat: float = 0.0, wear_max: float = 0.24, spec_tint: RGBA = NAVAL_SPEC,
    coord_obj: Any = None, rough_range: tuple[float, float] | None = None,
) -> bpy.types.Material:
    """Build a 2K PBR material via `cc0_assets.build_pbr_material` + AO cavities, edge wear & brushed anisotropy."""
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(
        name=name, maps=_fetch_pbr(primary, fallback), scale=scale, box_projection=box, box_blend=0.25,
        normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
    )
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    base_inp = bsdf.inputs["Base Color"]
    base_sock = base_inp.links[0].from_socket if base_inp.is_linked else None
    for lk in list(base_inp.links):
        nt.links.remove(lk)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.20
    dark_fb: RGBA = (tint[0] * 0.36, tint[1] * 0.36, tint[2] * 0.36, 1.0)
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), dark_fb, tint, b_sock=base_sock)
    if wear_max > 1e-4:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MV.noise(nt, MV.obj_vec(nt, coord_obj, (scale * 2.0,) * 3), 46.0, detail=6.0, rough=0.60).outputs["Fac"]
        wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.545, 0.625, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.36, 0.82, 0.0, wear_max, "SMOOTHSTEP"), clamp=True)
        nt.links.new(MV.mix_n(nt, "RGBA", wear, tint, edge, a_sock=ao_col), base_inp)
    else:
        nt.links.new(ao_col, base_inp)
    r_inp = bsdf.inputs["Roughness"]
    if rough_range is not None:
        if r_inp.is_linked:
            r_sock = r_inp.links[0].from_socket
            for lk in list(r_inp.links):
                nt.links.remove(lk)
            nt.links.new(MV.map_range(nt, r_sock, 0.0, 1.0, rough_range[0], rough_range[1]), r_inp)
        else:
            r_inp.default_value = 0.5 * (rough_range[0] + rough_range[1])
    elif not r_inp.is_linked:
        r_inp.default_value = rough_fallback
    if metallic <= 0.25 or rough_range is not None:
        for lk in list(bsdf.inputs["Metallic"].links):
            nt.links.remove(lk)
        bsdf.inputs["Metallic"].default_value = metallic
    elif not bsdf.inputs["Metallic"].is_linked:
        bsdf.inputs["Metallic"].default_value = metallic
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.16), (("Specular Tint",), spec_tint)))
    return mat


def _add_animatable_current_glow(
    mat: bpy.types.Material, coord_obj: Any, *, val_name: str = "Rail_Current_Glow",
    phase_name: str = "Rail_Surge_Phase", col_a: RGBA = CYAN_EDGE_A, col_b: RGBA = CYAN_EDGE_B,
    wave_scale: float = 3.2, default_glow: float = 0.0,
) -> bpy.types.Material:
    """Electric-cyan & hot-amber travelling Lorentz current pulse + grazing sheen on burnished copper."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    edge_rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=2.6, clamp=True)
    o_vec = MV.obj_vec(nt, coord_obj, (0.55, 2.2, 2.2))
    n_var = MV.noise(nt, o_vec, 10.0, detail=4.5, rough=0.54).outputs["Fac"]
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = float(wave_scale * 0.45), 1.8
    nt.links.new(o_vec, wv.inputs["Vector"])
    nt.links.new(MV.val_node(nt, phase_name, 0.0), wv.inputs["Phase Offset"])
    pulse = MV.map_range(nt, wv.outputs["Fac"], 0.15, 0.92, 0.35, 1.0, "SMOOTHSTEP")
    hi = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", edge_rim, v1=0.72), MV.math_n(nt, "MULTIPLY", pulse, v1=0.38), clamp=True), MV.map_range(nt, n_var, 0.20, 0.86, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    c_mid = MV.mix_n(nt, "RGBA", hi, col_a, col_b)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, pulse, 0.78, 0.98, 0.0, 0.38, "SMOOTHSTEP"), col_b, (1.00, 0.64, 0.14, 1.0), a_sock=c_mid), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", hi, MV.val_node(nt, val_name, default_glow)), bsdf.inputs["Emission Strength"])
    return mat


def _add_armature_brushed_bump(mat: bpy.types.Material) -> bpy.types.Material:
    """Anisotropic brushed-aluminum micro-streaks along X with Emission strictly 0.0 on all body faces."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    br = MV.noise(nt, MV.obj_vec(nt, None, (0.8, 22.0, 22.0)), 14.0, detail=6.0, rough=0.58).outputs["Fac"]
    n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, br, bsdf, strength=0.16, distance=0.0008, normal_in=n_in)
    MV.set_bsdf(bsdf, ((("Emission Strength",), 0.0),))
    return mat


def _build_armature_contact_strip(mat: bpy.types.Material) -> bpy.types.Material:
    """Electrical plasma contact glow restricted strictly to thin 3.5mm top/bottom rail interface strips."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    band = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Z"]), 0.0004, 0.0017, 0.35, 1.0, "SMOOTHSTEP")
    _ = MV.val_node(nt, "Armature_Phase", 0.0)
    nt.links.new(MV.mix_n(nt, "RGBA", band, (0.00, 0.48, 1.00, 1.0), (0.00, 0.80, 1.00, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", band, MV.val_node(nt, "Armature_Glow", 0.0)), bsdf.inputs["Emission Strength"])
    return mat


def _add_crater_scorch_ring(mat: bpy.types.Material) -> bpy.types.Material:
    """Add deep organic dark carbon-soot scorch halo (`r = 0.11..0.44m`) with blast-streak noise onto breached RHA plates."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    o_vec = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    r2 = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"]))
    rad = MV.math_n(nt, "SQRT", r2)
    j = MV.noise(nt, o_vec, 11.5, detail=6.0, rough=0.68).outputs["Fac"]
    r_jit = MV.math_n(nt, "ADD", rad, MV.map_range(nt, j, 0.0, 1.0, -0.075, 0.075))
    scorch = MV.map_range(nt, r_jit, 0.11, 0.44, 0.94, 0.0, "SMOOTHSTEP")
    bc_inp, r_inp = bsdf.inputs["Base Color"], bsdf.inputs["Roughness"]
    bc_s = bc_inp.links[0].from_socket if bc_inp.is_linked else None
    r_s = r_inp.links[0].from_socket if r_inp.is_linked else None
    nt.links.new(MV.mix_n(nt, "RGBA", scorch, (0.16, 0.19, 0.23, 1.0), (0.008, 0.008, 0.009, 1.0), a_sock=bc_s), bc_inp)
    nt.links.new(MV.mix_n(nt, "FLOAT", scorch, 0.38, 0.92, a_sock=r_s), r_inp)
    return mat


def _build_charred_rha_steel() -> bpy.types.Material:
    """Dark charred RHA steel (`albedo ~0.03, Metallic 0.85, Rough 0.48, Emission 0.0`) for spall petals & shrapnel."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Rail_RHACharredSteel", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (8.0, 8.0, 8.0)), 16.0, detail=6.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.2, 0.85, 0.0, 1.0, "SMOOTHSTEP"), (0.022, 0.024, 0.028, 1.0), (0.045, 0.048, 0.054, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n, 0.0, 1.0, 0.42, 0.56), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.85), (("Emission Strength",), 0.0), (("Specular Tint",), NAVAL_SPEC)))
    MV.add_bump(nt, n, bsdf, strength=0.34, distance=0.002)
    return mat


def _add_grazing_heat_glow(mat: bpy.types.Material, val_name: str, col_a: RGBA, col_b: RGBA, *, power: float = 2.2) -> bpy.types.Material:
    """Animatable molten grazing-edge heat glow (`0.0` inside bore; ignites at Mach-7 muzzle exit & armor punch)."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=power, clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", rim, col_a, col_b), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", rim, MV.val_node(nt, val_name, 0.0)), bsdf.inputs["Emission Strength"])
    return mat


def _add_sabot_composite_grit(mat: bpy.types.Material) -> bpy.types.Material:
    """Add gritty machined military olive-titanium composite weave & fine surface grain to sabot petals."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    grit = MV.noise(nt, MV.obj_vec(nt, None, (6.0, 14.0, 14.0)), 24.0, detail=7.0, rough=0.72).outputs["Fac"]
    n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, grit, bsdf, strength=0.28, distance=0.0014, normal_in=n_in)
    return mat


def _build_cap_module_glass() -> bpy.types.Material:
    """Clear armored viewing glass on gauges & switchgear (shadow-bypassed)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Rail_CapModuleGlass", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.82, 0.90, 0.94, 1.0)), (("Roughness",), 0.08), (("Metallic",), 0.02), (("IOR",), 1.50), (("Transmission Weight", "Transmission"), 0.86), (("Coat Weight", "Clearcoat"), 0.50), (("Coat Roughness", "Clearcoat Roughness"), 0.04)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_bridge_glass() -> bpy.types.Material:
    """Dark glossy tinted naval marine bridge glass (`Base (0.012, 0.022, 0.032), Rough 0.04, IOR 1.52, Spec 0.88`)."""
    mat, _, bsdf, _ = MV.new_mat("Mat_Rail_BridgeGlass", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.012, 0.022, 0.032, 1.0)), (("Roughness",), 0.04), (("Metallic",), 0.06), (("IOR",), 1.52), (("Specular IOR Level", "Specular"), 0.88), (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.02)))
    return mat


def _build_ceramic_insulator() -> bpy.types.Material:
    """Glazed off-white HV ceramic porcelain shed insulators for 32-MJ capacitor bank & busbar taps."""
    mat, _, bsdf, _ = MV.new_mat("Mat_Rail_CeramicInsulator", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.78, 0.76, 0.71, 1.0)), (("Roughness",), 0.15), (("Metallic",), 0.0), (("IOR",), 1.54), (("Coat Weight", "Clearcoat"), 0.88), (("Coat Roughness", "Clearcoat Roughness"), 0.05)))
    return mat


_ROUGH_CLAMPS: dict[str, tuple[float, float]] = {
    "tungsten_dart": (0.15, 0.23),
    "sabot_dark_metal": (0.44, 0.58),
    "bore_obsidian_liner": (0.68, 0.78),
    "turret_gunmetal": (0.34, 0.44),
    "cutaway_bevel_steel": (0.30, 0.40),
    "piston_chrome": (0.18, 0.28),
    "rha_armor_plate": (0.30, 0.44),
}

# Declarative smooth 2K PBR table:
# (key, mat_name, pri, fbk, scale, box, tint, edge, r_mult, r_fb, met, norm, aniso, coat, wear, spec, use_env)
_PBR_SPECS: tuple[tuple[Any, ...], ...] = (
    ("titanium_shroud", "Mat_Rail_TitaniumShroud", ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), 0.72, True, (0.35, 0.40, 0.47, 1.0), (0.72, 0.77, 0.83, 1.0), 1.00, 0.33, 0.88, 0.36, 0.52, 0.08, 0.30, NAVAL_SPEC, False),
    ("cutaway_bevel_steel", "Mat_Rail_CutawayBevel", ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), 1.65, True, (0.42, 0.46, 0.52, 1.0), (0.72, 0.76, 0.82, 1.0), 1.00, 0.36, 0.72, 0.30, 0.36, 0.04, 0.24, NAVAL_SPEC, False),
    ("tungsten_dart", "Mat_Rail_TungstenDart", ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), 2.40, True, (0.48, 0.52, 0.58, 1.0), (0.88, 0.92, 0.96, 1.0), 0.74, 0.19, 0.94, 0.26, 0.66, 0.10, 0.30, (0.88, 0.92, 0.96, 1.0), False),
    # Gritty dark military olive/titanium machined composite sabot (replaces glossy peach!)
    ("sabot_dark_metal", "Mat_Rail_SabotOliveComposite", ("ambientcg", "Metal046B"), ("ambientcg", "Metal049A"), 2.40, True, (0.16, 0.18, 0.14, 1.0), (0.38, 0.40, 0.35, 1.0), 1.06, 0.48, 0.44, 0.42, 0.24, 0.0, 0.24, NAVAL_SPEC, False),
    ("bore_obsidian_liner", "Mat_Rail_BoreObsidianLiner", ("ambientcg", "Metal009"), ("ambientcg", "Concrete034"), 2.40, True, (0.065, 0.075, 0.090, 1.0), (0.13, 0.15, 0.18, 1.0), 1.04, 0.72, 0.38, 0.22, 0.25, 0.0, 0.08, NAVAL_SPEC, False),
    ("turret_gunmetal", "Mat_Rail_TurretGunmetal", ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), 0.68, True, (0.25, 0.30, 0.36, 1.0), (0.54, 0.58, 0.64, 1.0), 1.08, 0.40, 0.68, 0.38, 0.34, 0.04, 0.26, NAVAL_SPEC, False),
    ("piston_chrome", "Mat_Rail_PistonChrome", ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), 1.20, True, (0.58, 0.62, 0.66, 1.0), (0.84, 0.88, 0.92, 1.0), 0.90, 0.23, 0.92, 0.22, 0.48, 0.06, 0.20, NAVAL_SPEC, False),
    # Crisp weathered rolled homogeneous armor (RHA) gunmetal steel (high contrast for A-1/A-2/A-3 stencils & red-hot petals!)
    ("rha_armor_plate", "Mat_Rail_RHAArmorPlate", ("ambientcg", "Metal038"), ("ambientcg", "Metal009"), 0.90, True, (0.16, 0.19, 0.23, 1.0), (0.44, 0.48, 0.54, 1.0), 1.02, 0.37, 0.90, 0.42, 0.36, 0.02, 0.26, NAVAL_SPEC, False),
    ("busbar_insulator", "Mat_Rail_BusbarInsulator", ("ambientcg", "Concrete034"), ("ambientcg", "Asphalt033"), 2.40, True, (0.036, 0.042, 0.052, 1.0), (0.095, 0.102, 0.115, 1.0), 0.88, 0.70, 0.04, 0.28, 0.0, 0.0, 0.06, NAVAL_SPEC, False),
    ("deck_nonskid", "Mat_Rail_DeckNonSkid", ("ambientcg", "Asphalt033"), ("polyhaven", "asphalt_pit_lane"), 0.26, True, (0.24, 0.27, 0.31, 1.0), (0.40, 0.43, 0.48, 1.0), 1.02, 0.74, 0.10, 0.72, 0.0, 0.14, 0.12, NAVAL_SPEC, True),
    ("deck_nonskid_uv", "Mat_Rail_DeckNonSkidUV", ("ambientcg", "Asphalt033"), ("polyhaven", "asphalt_pit_lane"), 1.00, False, (0.24, 0.27, 0.31, 1.0), (0.40, 0.43, 0.48, 1.0), 1.02, 0.74, 0.10, 0.76, 0.0, 0.14, 0.0, NAVAL_SPEC, True),
    ("deck_stripe_yellow", "Mat_Rail_DeckStripeYellow", ("ambientcg", "Asphalt033"), None, 0.45, True, (0.92, 0.66, 0.06, 1.0), (0.58, 0.44, 0.10, 1.0), 1.02, 0.72, 0.02, 0.45, 0.0, 0.08, 0.14, NAVAL_SPEC, True),
    ("deck_stripe_white", "Mat_Rail_DeckStripeWhite", ("ambientcg", "Asphalt033"), None, 0.45, True, (0.86, 0.88, 0.92, 1.0), (0.56, 0.58, 0.62, 1.0), 1.02, 0.72, 0.02, 0.42, 0.0, 0.08, 0.14, NAVAL_SPEC, True),
    ("destroyer_hull_red", "Mat_Rail_DestroyerHullRed", ("ambientcg", "Metal009"), None, 0.18, True, (0.44, 0.10, 0.08, 1.0), (0.36, 0.15, 0.13, 1.0), 1.14, 0.58, 0.14, 0.26, 0.06, 0.02, 0.14, NAVAL_SPEC, True),
    ("cap_bay_steel", "Mat_Rail_CapBaySteel", ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), 0.52, True, (0.19, 0.23, 0.28, 1.0), (0.42, 0.47, 0.54, 1.0), 1.02, 0.44, 0.78, 0.36, 0.28, 0.04, 0.22, NAVAL_SPEC, True),
    ("cap_module_frame", "Mat_Rail_CapModuleFrame", ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), 1.10, True, (0.15, 0.18, 0.23, 1.0), (0.40, 0.44, 0.50, 1.0), 1.02, 0.36, 0.86, 0.34, 0.34, 0.05, 0.24, NAVAL_SPEC, True),
    ("proving_concrete", "Mat_Rail_ProvingConcrete", ("ambientcg", "Concrete034"), ("polyhaven", "concrete_floor_worn_001"), 0.36, True, (0.31, 0.32, 0.33, 1.0), (0.46, 0.47, 0.47, 1.0), 1.06, 0.82, 0.0, 0.72, 0.0, 0.0, 0.14, NAVAL_SPEC, True),
    ("coastal_rock", "Mat_Rail_CoastalRock", ("polyhaven", "aerial_rocks_04"), ("ambientcg", "Concrete034"), 0.035, True, (0.36, 0.36, 0.35, 1.0), (0.48, 0.47, 0.45, 1.0), 1.06, 0.88, 0.0, 0.85, 0.0, 0.0, 0.0, NAVAL_SPEC, True),
)


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all smooth 2K PBR railgun, copper rail, split feed/return busbar, deck, bay & ocean materials."""
    import railgun_mat_env as MENV

    env_r, rail_r = MV.pick_root(local_roots, "env", "deck"), MV.pick_root(local_roots, "railgun", "hero")
    mats: dict[str, bpy.types.Material] = {
        k: _build_pbr_enhanced(
            nm, pri, fbk, scale=sc, box=bx, tint=ti, edge=ed, rough_mult=rm, rough_fallback=rf,
            metallic=mt, normal_str=ns, aniso=an, coat=ct, wear_max=wr, spec_tint=sp,
            coord_obj=env_r if use_env else rail_r, rough_range=_ROUGH_CLAMPS.get(k),
        )
        for k, nm, pri, fbk, sc, bx, ti, ed, rm, rf, mt, ns, an, ct, wr, sp, use_env in _PBR_SPECS
    }
    if (obs_b := _find_bsdf(mats["bore_obsidian_liner"].node_tree)) is not None:
        MV.set_bsdf(obs_b, ((("Specular IOR Level", "Specular"), 0.24),))
    _add_sabot_composite_grit(mats["sabot_dark_metal"])
    _add_grazing_heat_glow(mats["sabot_dark_metal"], "Sabot_Heat", (1.00, 0.30, 0.006, 1.0), (1.00, 0.62, 0.04, 1.0), power=2.6)
    _add_grazing_heat_glow(mats["tungsten_dart"], "Dart_Nose_Heat", (1.00, 0.44, 0.014, 1.0), (1.00, 0.90, 0.42, 1.0), power=1.55)
    mats["rha_armor_breached"] = _add_crater_scorch_ring(_build_pbr_enhanced(
        "Mat_Rail_RHAArmorBreached", ("ambientcg", "Metal038"), ("ambientcg", "Metal009"), scale=0.90, box=True,
        tint=(0.16, 0.19, 0.23, 1.0), edge=(0.44, 0.48, 0.54, 1.0), rough_mult=1.02, rough_fallback=0.37,
        metallic=0.90, normal_str=0.44, aniso=0.36, coat=0.02, wear_max=0.26, spec_tint=NAVAL_SPEC,
        coord_obj=rail_r, rough_range=(0.30, 0.44),
    ))
    mats["rha_charred_steel"] = _build_charred_rha_steel()
    for key, nm, pri, sc, tint, r_rng, wave_s in (
        ("copper_rail_1", "Mat_Rail_CopperRail1", ("ambientcg", "Metal047A"), 1.65, (1.00, 0.60, 0.33, 1.0), (0.11, 0.20), 3.4),
        ("copper_rail_2", "Mat_Rail_CopperRail2", ("ambientcg", "Metal047A"), 1.65, (0.98, 0.58, 0.31, 1.0), (0.11, 0.20), 3.4),
        ("copper_bore_polish", "Mat_Rail_CopperBorePolish", ("ambientcg", "Metal048A"), 2.10, (1.00, 0.68, 0.40, 1.0), (0.07, 0.14), 4.2),
        ("copper_bore_polish_r2", "Mat_Rail_CopperBorePolishR2", ("ambientcg", "Metal048A"), 2.10, (0.99, 0.66, 0.38, 1.0), (0.07, 0.14), 4.2),
        ("copper_busbar_feed", "Mat_Rail_CopperBusbarFeed", ("ambientcg", "Metal047A"), 1.30, (0.98, 0.56, 0.31, 1.0), (0.14, 0.23), 2.8),
        ("copper_busbar_return", "Mat_Rail_CopperBusbarReturn", ("ambientcg", "Metal047A"), 1.30, (0.96, 0.54, 0.29, 1.0), (0.14, 0.23), 2.8),
    ):
        c_mat = _build_pbr_enhanced(
            nm, pri, ("ambientcg", "Metal048A"), scale=sc, box=True, tint=tint, edge=(1.0, 0.85, 0.66, 1.0),
            rough_mult=0.62, rough_fallback=0.15, metallic=0.99, normal_str=0.30, aniso=0.74, coat=0.12,
            wear_max=0.24, spec_tint=(1.00, 0.66, 0.42, 1.0), coord_obj=rail_r, rough_range=r_rng,
        )
        mats[key] = _add_animatable_current_glow(c_mat, rail_r, wave_scale=wave_s)
    mats["armature_aluminum"] = _add_armature_brushed_bump(_build_pbr_enhanced(
        "Mat_Rail_ArmatureAluminum", ("ambientcg", "Metal051A"), ("ambientcg", "Metal049A"), scale=2.20, box=True,
        tint=(0.30, 0.33, 0.37, 1.0), edge=(0.56, 0.60, 0.65, 1.0), rough_mult=0.76, rough_fallback=0.24,
        metallic=0.94, normal_str=0.24, aniso=0.68, coat=0.02, wear_max=0.20, spec_tint=NAVAL_SPEC,
        coord_obj=rail_r, rough_range=(0.20, 0.26),
    ))
    mats["armature_contact_strip"] = _build_armature_contact_strip(_build_pbr_enhanced(
        "Mat_Rail_ArmatureContactStrip", ("ambientcg", "Metal048A"), ("ambientcg", "Metal047A"), scale=2.10, box=True,
        tint=(0.96, 0.60, 0.34, 1.0), edge=(1.0, 0.82, 0.62, 1.0), rough_mult=0.68, rough_fallback=0.18,
        metallic=0.96, normal_str=0.24, aniso=0.60, coat=0.04, wear_max=0.14, spec_tint=COPPER_SPEC,
        coord_obj=rail_r, rough_range=(0.14, 0.22),
    ))
    mats["sabot_sep_olive"] = _add_grazing_heat_glow(_add_sabot_composite_grit(_build_pbr_enhanced(
        "Mat_Rail_SabotSepOlive", ("ambientcg", "Metal046B"), ("ambientcg", "Metal049A"), scale=2.20, box=True,
        tint=(0.38, 0.41, 0.29, 1.0), edge=(0.62, 0.64, 0.52, 1.0), rough_mult=0.92, rough_fallback=0.40,
        metallic=0.38, normal_str=0.34, aniso=0.26, coat=0.04, wear_max=0.22, spec_tint=NAVAL_SPEC,
        coord_obj=rail_r, rough_range=(0.34, 0.46),
    )), "Sabot_Sep_Heat", (1.00, 0.34, 0.008, 1.0), (1.00, 0.64, 0.045, 1.0), power=3.6)
    mats["sabot_sep_silver_band"] = _add_grazing_heat_glow(_build_pbr_enhanced(
        "Mat_Rail_SabotSepSilverBand", ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), scale=2.40, box=True,
        tint=(0.62, 0.66, 0.70, 1.0), edge=(0.86, 0.89, 0.92, 1.0), rough_mult=0.78, rough_fallback=0.24,
        metallic=0.92, normal_str=0.24, aniso=0.55, coat=0.05, wear_max=0.20, spec_tint=(0.86, 0.89, 0.92, 1.0),
        coord_obj=rail_r, rough_range=(0.20, 0.30),
    ), "Sabot_Sep_Band_Heat", (1.00, 0.36, 0.008, 1.0), (1.00, 0.66, 0.04, 1.0), power=3.8)
    mats["cap_module_glass"], mats["bridge_glass"], mats["ceramic_insulator"] = _build_cap_module_glass(), _build_bridge_glass(), _build_ceramic_insulator()
    mats.update(MENV.build_env_special_materials(env_r, rail_r))
    mats.update(MV.build_vfx_materials(local_roots))
    mats["shroud_stencil"] = mats["stencil_brand"]
    return mats
