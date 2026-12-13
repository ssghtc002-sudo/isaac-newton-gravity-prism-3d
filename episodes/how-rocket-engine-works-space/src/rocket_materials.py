"""rocket_materials.py — Real Smooth 2K PBR Aerospace Rocket, Cryo-Tank, Vacuum Bell & Foil Materials (S2-28, <= 350 lines).

Built via `cc0_assets.build_pbr_material` using verified smooth 2K CC0 PBR maps from `ASSET_MANIFEST.json`:
`PaintedMetal004`/`PaintedMetal006`/`MetalPlates013` (white aerospace fairing, stripped of opacity masks and
lifted to crisp NASA orbital white), `Metal046A`/`Metal046B`/`Metal032` (radiatively-cooled dark Inconel/titanium
RS-25 vacuum bell with animatable skirt glow), `Metal057A`/`Metal047A` (smooth copper regenerative cooling channels),
`Metal038`/`Metal051A`/`Metal049A` (brushed stainless turbopumps, spun aluminum cryo tanks & satin CNC cutaway
bevels), `Foil002`/`Metal048A` (crinkled Kapton gold MLI), `Snow010A`/`Ice003`/`snow_02` (`-183C` cryogenic frost),
`Rubber001`, `Fabric018`, plus physical non-emissive `"ORBITAL // GOYAL S MO"` fairing stencil (`Emission = 0.0`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import rocket_mat_vfx as MV

RGBA = MV.RGBA
AERO_SPEC: RGBA = (0.24, 0.27, 0.30, 1.0)
COPPER_SPEC: RGBA = (0.96, 0.62, 0.38, 1.0)
GOLD_SPEC: RGBA = (1.00, 0.82, 0.34, 1.0)


def _fetch_pbr(
    primary: tuple[str, str],
    fallback: tuple[str, str] | None = None,
    *,
    strip_opacity: bool = True,
) -> dict[str, Path]:
    """Fetch cached 2K AmbientCG or Poly Haven PBR map dictionary (stripping opacity on opaque aerospace shells)."""
    for src, aid in ((primary, fallback) if fallback else (primary,)):
        try:
            raw = cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
            maps = dict(raw)
            if strip_opacity:
                maps.pop("opacity", None)
            return maps
        except Exception:  # noqa: BLE001
            continue
    return {}


def _find_bsdf(nt: Any) -> Any:
    return next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _build_pbr_enhanced(
    name: str, primary: tuple[str, str], fallback: tuple[str, str] | None, *, scale: float = 1.0, box: bool = True,
    tint: RGBA, edge: RGBA, rough_mult: float = 1.0, rough_fallback: float = 0.32, metallic: float = 0.90,
    normal_str: float = 0.48, aniso: float = 0.45, coat: float = 0.0, wear_max: float = 0.20,
    spec_tint: RGBA = AERO_SPEC, desat_lift: tuple[float, float] | None = None, coord_obj: Any = None,
) -> bpy.types.Material:
    """Build a 2K PBR material via `cc0_assets.build_pbr_material` + optional luminance white-lift, AO & edge wear."""
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    maps = _fetch_pbr(primary, fallback, strip_opacity=True)
    mat = cc0.build_pbr_material(
        name=name, maps=maps, scale=scale, box_projection=box, box_blend=0.25, normal_strength=normal_str,
        roughness_mult=rough_mult, tint_rgba=None if desat_lift is not None else tint, coord_object=coord_obj,
    )
    nt = mat.node_tree
    bsdf = _find_bsdf(nt)
    if bsdf is None:
        return mat

    base_inp = bsdf.inputs["Base Color"]
    base_sock = base_inp.links[0].from_socket if base_inp.is_linked else None
    for lk in list(base_inp.links):
        nt.links.remove(lk)

    if desat_lift is not None and base_sock is not None:
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(base_sock, bw.inputs["Color"])
        lifted = MV.map_range(nt, bw.outputs["Val"], 0.08, 0.92, desat_lift[0], desat_lift[1], "SMOOTHSTEP")
        base_sock = MV.mix_n(nt, "RGBA", lifted, (tint[0] * 0.72, tint[1] * 0.74, tint[2] * 0.76, 1.0), tint)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.18
    dark_fb: RGBA = (tint[0] * 0.42, tint[1] * 0.42, tint[2] * 0.44, 1.0)
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), dark_fb, tint, b_sock=base_sock)

    if wear_max > 1e-4:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        chip = MV.noise(nt, MV.obj_vec(nt, coord_obj, (scale * 2.0, scale * 2.0, scale * 2.0)), 42.0, detail=6.0, rough=0.58).outputs["Fac"]
        wear = MV.math_n(
            nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.545, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
            MV.map_range(nt, chip, 0.36, 0.82, 0.0, wear_max, "SMOOTHSTEP"), clamp=True,
        )
        nt.links.new(MV.mix_n(nt, "RGBA", wear, tint, edge, a_sock=ao_col), base_inp)
    else:
        nt.links.new(ao_col, base_inp)

    if not bsdf.inputs["Roughness"].is_linked:
        bsdf.inputs["Roughness"].default_value = rough_fallback
    if metallic <= 0.12:
        for lk in list(bsdf.inputs["Metallic"].links):
            nt.links.remove(lk)
        bsdf.inputs["Metallic"].default_value = metallic
    elif not bsdf.inputs["Metallic"].is_linked:
        bsdf.inputs["Metallic"].default_value = metallic

    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.14), (("Specular Tint",), spec_tint)))
    return mat


def _add_earth_fresnel_rim(mat: bpy.types.Material, strength: float = 0.24) -> bpy.types.Material:
    """Add crisp blue Earth-limb Fresnel specular wrap onto orbital metals so curved hulls gleam against #020202."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    rim = MV.facing_rim(nt, 0.30, 3.6)
    MV.set_bsdf(bsdf, ((("Coat Tint",), (0.58, 0.82, 1.00, 1.0)),))
    if not bsdf.inputs["Emission Strength"].is_linked:
        bsdf.inputs["Emission Color"].default_value = (0.24, 0.64, 1.00, 1.0)
        nt.links.new(MV.math_n(nt, "MULTIPLY", rim, v1=strength, clamp=True), bsdf.inputs["Emission Strength"])
    return mat


def _add_radiant_heat_glow(
    mat: bpy.types.Material, coord_obj: Any, *, val_name: str, default_glow: float, z_hot: float, z_cool: float,
    z_peak: float | None = None, z_span: float = 0.72, earth_wrap: float = 0.48, regen_ridges: int = 0,
    col_low: RGBA = (0.38, 0.004, 0.0005, 1.0), col_mid: RGBA = (1.00, 0.14, 0.002, 1.0), col_hi: RGBA = (1.00, 0.36, 0.008, 1.0),
) -> bpy.types.Material:
    """Tight incandescent blackbody ramp (gunmetal->cherry->orange->amber-gold) + cooling-rib AO cavity & Fresnel rim."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    if bsdf is None:
        return mat
    o_vec, sep = MV.obj_vec(nt, coord_obj), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    if z_peak is not None:
        dist = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], v1=z_peak))
        grad = MV.map_range(nt, dist, z_span, 0.0, 0.0, 1.0, "SMOOTHSTEP")
    else:
        skirt_lin = MV.map_range(nt, sep.outputs["Z"], z_cool, z_hot, 0.0, 1.0, "SMOOTHSTEP")
        skirt = MV.math_n(nt, "POWER", skirt_lin, v1=1.78 if regen_ridges > 0 else 1.22, clamp=True)
        throat_d = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], v1=-1.72))
        throat = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, throat_d, 0.11, 0.0, 0.0, 1.0, "SMOOTHSTEP"), v1=0.14)
        grad = MV.math_n(nt, "MAXIMUM", skirt, throat, clamp=True)
    mottle = MV.map_range(nt, MV.noise(nt, o_vec, 3.2, detail=4.0, rough=0.52).outputs["Fac"], 0.18, 0.84, 0.93, 1.07, "SMOOTHSTEP")
    if regen_ridges > 0:
        theta = MV.math_n(nt, "ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
        ridge_s = MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", theta, v1=float(regen_ridges)))
        ao_b = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao_b.samples, ao_b.only_local, ao_b.inputs["Distance"].default_value = 8, True, 0.09
        cav = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, ridge_s, -1.0, 1.0, 0.78, 1.08, "SMOOTHSTEP"), MV.map_range(nt, ao_b.outputs["AO"], 0.28, 0.92, 0.66, 1.04, "SMOOTHSTEP"))
        mottle = MV.math_n(nt, "MULTIPLY", mottle, cav)
        norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, MV.map_range(nt, ridge_s, -1.0, 1.0, 0.0, 1.0), bsdf, strength=0.20, distance=0.0018, normal_in=norm_in)
    heat = MV.math_n(nt, "MULTIPLY", grad, mottle, clamp=True)
    warm = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP"), col_low, col_mid)
    hot_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, heat, 0.52, 1.0, 0.0, 1.0, "SMOOTHSTEP"), col_mid, col_hi, a_sock=warm)
    fres_dark = MV.map_range(nt, MV.abs_dot_ni_pow(nt, 1.0), 0.0, 0.50, 0.56, 1.0, "SMOOTHSTEP") if regen_ridges > 0 else 1.0
    heat_str = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", heat, MV.val_node(nt, val_name, default_glow)), fres_dark)
    heat_w = MV.map_range(nt, heat_str, 0.04, 0.36, 0.0, 1.0, "SMOOTHSTEP")
    rim_raw = MV.math_n(nt, "MULTIPLY", MV.facing_rim(nt, 0.34, 3.0), v1=earth_wrap, clamp=True)
    rim_str = MV.math_n(nt, "MULTIPLY", rim_raw, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=heat_w, clamp=True), clamp=True)
    MV.set_bsdf(bsdf, ((("Coat Tint",), (0.36, 0.72, 1.00, 1.0)),))
    nt.links.new(MV.mix_n(nt, "RGBA", heat_w, (0.18, 0.58, 1.00, 1.0), col_hi, b_sock=hot_c), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "ADD", heat_str, rim_str), bsdf.inputs["Emission Strength"])
    return mat


def _build_cryo_ice_glaze(coord_obj: Any) -> bpy.types.Material:
    """Translucent `-183C` icy-blue cryogenic frost glaze (`Ice003`, shadow-bypassed for LOX sight-cutaway edges)."""
    mat = _build_pbr_enhanced(
        "Mat_Rkt_CryoIceGlaze", ("ambientcg", "Ice003"), ("ambientcg", "Snow010A"), scale=2.4, box=True,
        tint=(0.68, 0.90, 1.00, 1.0), edge=(0.90, 0.97, 1.00, 1.0), rough_mult=0.45, rough_fallback=0.14,
        metallic=0.0, normal_str=0.42, aniso=0.0, coat=0.72, wear_max=0.15, desat_lift=(0.58, 1.00), coord_obj=coord_obj,
    )
    nt, bsdf = mat.node_tree, _find_bsdf(mat.node_tree)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is not None and out is not None:
        MV.set_bsdf(bsdf, ((("IOR",), 1.31), (("Transmission Weight", "Transmission"), 0.42), (("Subsurface Weight",), 0.28)))
        MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_gauge_glass() -> bpy.types.Material:
    """Clear pressurized instrument dial glass (shadow-bypassed so dial needles read crisply)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Rkt_GaugeGlass", principled=True)
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.88, 0.95, 1.00, 1.0)), (("Roughness",), 0.05), (("Metallic",), 0.0), (("IOR",), 1.50),
        (("Transmission Weight", "Transmission"), 0.88), (("Coat Weight", "Clearcoat"), 0.60), (("Coat Roughness", "Clearcoat Roughness"), 0.03),
    ))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_obsidian_liner() -> bpy.types.Material:
    """Ultra-matte dark volute cavity backing (`albedo <= 0.01, Rough 0.96, Spec 0.02`)."""
    mat, _, bsdf, _ = MV.new_mat("Mat_Rkt_ChamberObsidianLiner", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.008, 0.008, 0.010, 1.0)), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    return mat


def _build_chamber_copper_liner() -> bpy.types.Material:
    """Dim warm heat-tinted bronze-copper chamber backing liner behind the 42 curved copper cooling ribs."""
    mat, _, bsdf, _ = MV.new_mat("Mat_Rkt_ChamberCopperLiner", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.28, 0.12, 0.048, 1.0)), (("Roughness",), 0.36), (("Metallic",), 0.90), (("Anisotropic",), 0.55), (("Specular Tint",), COPPER_SPEC)))
    return mat


def _build_stencil_brand(coord_obj: Any) -> bpy.types.Material:
    """Physical non-emissive matte aerospace charcoal-black stencil (`ORBITAL // GOYAL S MO`, Emission = 0.0)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Rkt_StencilBrand", principled=True)
    grit = MV.noise(nt, MV.obj_vec(nt, coord_obj, (9.0, 9.0, 9.0)), 24.0, detail=6.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, grit, 0.20, 0.85, 0.0, 1.0, "SMOOTHSTEP"), (0.012, 0.014, 0.018, 1.0), (0.020, 0.022, 0.027, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grit, 0.0, 1.0, 0.84, 0.92), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Emission Strength",), 0.0)))
    MV.add_bump(nt, grit, bsdf, strength=0.06, distance=0.0005)
    return mat


# Declarative smooth 2K PBR aerospace table:
# (key, mat_name, pri, fbk, sc, tint, edge, rm, rf, met, ns, aniso, coat, wear, spec, desat)
_PBR_SPECS: tuple[tuple[Any, ...], ...] = (
    ("fairing_white", "Mat_Rkt_FairingWhite", ("ambientcg", "PaintedMetal004"), ("ambientcg", "PaintedMetal006"), 0.62, (0.94, 0.96, 0.98, 1.0), (0.78, 0.82, 0.86, 1.0), 0.88, 0.28, 0.08, 0.26, 0.12, 0.28, 0.10, AERO_SPEC, (0.86, 1.00)),
    ("fairing_nose_coat", "Mat_Rkt_FairingNoseCoat", ("ambientcg", "PaintedMetal006"), ("ambientcg", "PaintedMetal004"), 0.72, (0.88, 0.91, 0.94, 1.0), (0.74, 0.78, 0.82, 1.0), 0.92, 0.30, 0.10, 0.28, 0.14, 0.22, 0.12, AERO_SPEC, (0.80, 0.98)),
    ("fairing_roll_stripe", "Mat_Rkt_FairingRollStripe", ("ambientcg", "MetalPlates013"), ("ambientcg", "Metal046B"), 0.85, (0.055, 0.060, 0.070, 1.0), (0.18, 0.20, 0.22, 1.0), 0.96, 0.42, 0.12, 0.30, 0.10, 0.12, 0.12, AERO_SPEC, None),
    ("hull_plates_structural", "Mat_Rkt_HullPlates", ("ambientcg", "MetalPlates013"), ("ambientcg", "Metal038"), 0.68, (0.66, 0.70, 0.74, 1.0), (0.86, 0.89, 0.92, 1.0), 0.86, 0.30, 0.86, 0.44, 0.36, 0.06, 0.22, AERO_SPEC, None),
    ("intertank_rib_corrugated", "Mat_Rkt_IntertankRibs", ("polyhaven", "painted_metal_shutter"), ("ambientcg", "Metal032"), 1.20, (0.50, 0.54, 0.59, 1.0), (0.76, 0.80, 0.84, 1.0), 0.90, 0.34, 0.78, 0.48, 0.30, 0.04, 0.18, AERO_SPEC, None),
    ("bell_inconel_weathered", "Mat_Rkt_BellInconelWeathered", ("ambientcg", "Metal046B"), ("ambientcg", "Metal046A"), 1.15, (0.24, 0.26, 0.30, 1.0), (0.64, 0.68, 0.74, 1.0), 0.72, 0.22, 0.97, 0.40, 0.64, 0.10, 0.26, AERO_SPEC, None),
    ("titanium_alloy", "Mat_Rkt_TitaniumAlloy", ("ambientcg", "Metal032"), ("ambientcg", "Metal046A"), 1.35, (0.44, 0.48, 0.55, 1.0), (0.78, 0.82, 0.88, 1.0), 0.70, 0.21, 0.96, 0.34, 0.62, 0.10, 0.22, AERO_SPEC, None),
    ("copper_manifold", "Mat_Rkt_CopperManifold", ("ambientcg", "Metal047A"), ("ambientcg", "Metal057A"), 1.80, (0.95, 0.52, 0.26, 1.0), (1.00, 0.78, 0.54, 1.0), 0.58, 0.16, 0.99, 0.28, 0.68, 0.08, 0.20, COPPER_SPEC, None),
    ("turbopump_stainless", "Mat_Rkt_TurbopumpStainless", ("ambientcg", "Metal038"), ("ambientcg", "Metal051A"), 1.90, (0.80, 0.84, 0.90, 1.0), (0.96, 0.98, 1.00, 1.0), 0.60, 0.17, 0.98, 0.30, 0.68, 0.10, 0.22, AERO_SPEC, (0.74, 1.00)),
    ("cryo_tank_aluminum", "Mat_Rkt_CryoTankAluminum", ("ambientcg", "Metal051A"), ("ambientcg", "Metal049A"), 1.40, (0.88, 0.91, 0.95, 1.0), (0.98, 0.99, 1.00, 1.0), 0.56, 0.15, 0.98, 0.26, 0.72, 0.08, 0.18, AERO_SPEC, None),
    ("cnc_cutaway_bevel", "Mat_Rkt_CNCCutawayBevel", ("ambientcg", "Metal049A"), ("ambientcg", "Metal051A"), 2.10, (0.92, 0.95, 0.98, 1.0), (0.99, 0.99, 1.00, 1.0), 0.52, 0.13, 0.99, 0.20, 0.66, 0.04, 0.14, AERO_SPEC, None),
    ("mli_gold_foil", "Mat_Rkt_MLIGoldFoil", ("ambientcg", "Foil002"), ("ambientcg", "Metal048A"), 2.20, (1.00, 0.84, 0.24, 1.0), (1.00, 0.94, 0.56, 1.0), 0.46, 0.14, 0.99, 0.68, 0.46, 0.26, 0.10, GOLD_SPEC, (0.78, 1.00)),
    ("gold_anodized_fittings", "Mat_Rkt_GoldAnodized", ("ambientcg", "Metal048A"), ("ambientcg", "Foil002"), 2.40, (0.98, 0.76, 0.28, 1.0), (1.00, 0.88, 0.50, 1.0), 0.56, 0.15, 0.99, 0.26, 0.62, 0.08, 0.16, GOLD_SPEC, None),
    ("cryo_lox_frost", "Mat_Rkt_CryoLOXFrost", ("ambientcg", "Snow010A"), ("polyhaven", "snow_02"), 2.40, (0.96, 0.985, 1.00, 1.0), (1.00, 1.00, 1.00, 1.0), 0.78, 0.36, 0.0, 0.62, 0.0, 0.44, 0.0, AERO_SPEC, (0.82, 1.00)),
    ("tank_ullage_dark", "Mat_Rkt_TankUllageDark", ("ambientcg", "Metal051A"), ("ambientcg", "Metal032"), 1.60, (0.20, 0.23, 0.28, 1.0), (0.48, 0.52, 0.58, 1.0), 0.72, 0.26, 0.94, 0.34, 0.56, 0.06, 0.14, AERO_SPEC, None),
    ("cryo_seals_rubber", "Mat_Rkt_CryoSealsRubber", ("ambientcg", "Rubber001"), None, 3.00, (0.08, 0.085, 0.095, 1.0), (0.18, 0.19, 0.21, 1.0), 0.96, 0.66, 0.02, 0.42, 0.0, 0.04, 0.08, AERO_SPEC, None),
    ("braided_cryo_hose", "Mat_Rkt_BraidedCryoHose", ("ambientcg", "Fabric018"), ("ambientcg", "Metal038"), 4.20, (0.78, 0.82, 0.88, 1.0), (0.94, 0.97, 1.00, 1.0), 0.66, 0.22, 0.94, 0.60, 0.54, 0.06, 0.14, AERO_SPEC, (0.64, 1.00)),
    ("jet_nacelle_dark", "Mat_Rkt_JetNacelleDark", ("ambientcg", "Metal046B"), ("ambientcg", "Metal032"), 1.45, (0.13, 0.145, 0.165, 1.0), (0.34, 0.38, 0.43, 1.0), 1.38, 0.52, 0.86, 0.42, 0.48, 0.0, 0.14, AERO_SPEC, None),
    ("jet_blades_titanium", "Mat_Rkt_JetBladesTitanium", ("ambientcg", "Metal032"), ("ambientcg", "Metal038"), 2.40, (0.64, 0.68, 0.75, 1.0), (0.92, 0.95, 1.00, 1.0), 0.58, 0.18, 0.97, 0.24, 0.72, 0.06, 0.18, AERO_SPEC, None),
    ("solar_panel_blue", "Mat_Rkt_SolarPanelBlue", ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), 3.20, (0.04, 0.13, 0.38, 1.0), (0.16, 0.36, 0.68, 1.0), 0.48, 0.12, 0.42, 0.24, 0.22, 0.85, 0.06, AERO_SPEC, (0.65, 1.00)),
)


def _add_aerospace_panel_seams(mat: bpy.types.Material, coord_obj: Any) -> bpy.types.Material:
    """Add subtle aerospace panel ring seams, fastener bands, and orbital roughness variation to white fuselage."""
    nt = mat.node_tree
    bsdf = _find_bsdf(nt)
    if bsdf is None:
        return mat
    o_vec = MV.obj_vec(nt, coord_obj)
    wz = nt.nodes.new("ShaderNodeTexWave")
    wz.wave_type, wz.bands_direction, wz.wave_profile = "BANDS", "Z", "SAW"
    wz.inputs["Scale"].default_value, wz.inputs["Distortion"].default_value = 0.82, 0.0
    nt.links.new(o_vec, wz.inputs["Vector"])
    seam_z = MV.map_range(nt, wz.outputs["Fac"], 0.945, 0.995, 0.0, 1.0, "SMOOTHSTEP")

    wx = nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.wave_profile = "BANDS", "X", "SAW"
    wx.inputs["Scale"].default_value, wx.inputs["Distortion"].default_value = 1.15, 0.0
    nt.links.new(o_vec, wx.inputs["Vector"])
    seam_x = MV.map_range(nt, wx.outputs["Fac"], 0.955, 0.996, 0.0, 1.0, "SMOOTHSTEP")

    seam = MV.math_n(nt, "MAXIMUM", seam_z, MV.math_n(nt, "MULTIPLY", seam_x, v1=0.65), clamp=True)
    band_var = MV.noise(nt, o_vec, 1.8, detail=5.0, rough=0.58).outputs["Fac"]
    r_var = MV.map_range(nt, band_var, 0.20, 0.82, 0.22, 0.42, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", seam, 0.0, 0.62, a_sock=r_var), bsdf.inputs["Roughness"])

    base_inp = bsdf.inputs["Base Color"]
    if base_inp.is_linked:
        b_sock = base_inp.links[0].from_socket
        for lk in list(base_inp.links):
            nt.links.remove(lk)
        nt.links.new(MV.mix_n(nt, "RGBA", seam, (0.94, 0.96, 0.98, 1.0), (0.64, 0.68, 0.72, 1.0), a_sock=b_sock), base_inp)
    norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=seam, clamp=True), bsdf, strength=0.16, distance=0.0025, normal_in=norm_in)
    return mat


def _build_pump_accent(name: str, base_col: RGBA, em_col: RGBA, em_str: float) -> bpy.types.Material:
    mat, _, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), base_col), (("Metallic",), 0.94), (("Roughness",), 0.16), (("Coat Weight", "Clearcoat"), 0.55), (("Emission Color",), em_col), (("Emission Strength",), em_str)))
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all verified smooth 2K PBR aerospace rocket materials + merged AgX VFX shaders."""
    rkt_r, jet_r = MV.pick_root(local_roots, "rocket", "hero"), MV.pick_root(local_roots, "jet", "rocket")
    mats: dict[str, bpy.types.Material] = {
        k: _build_pbr_enhanced(
            nm, pri, fbk, scale=sc, box=True, tint=ti, edge=ed, rough_mult=rm, rough_fallback=rf,
            metallic=mt, normal_str=ns, aniso=an, coat=ct, wear_max=wr, spec_tint=sp, desat_lift=ds, coord_obj=rkt_r,
        )
        for k, nm, pri, fbk, sc, ti, ed, rm, rf, mt, ns, an, ct, wr, sp, ds in _PBR_SPECS
    }
    _add_aerospace_panel_seams(mats["fairing_white"], rkt_r)
    _add_aerospace_panel_seams(mats["fairing_nose_coat"], rkt_r)
    for k, rim_w in (("turbopump_stainless", 0.24), ("cryo_tank_aluminum", 0.20), ("titanium_alloy", 0.26), ("copper_manifold", 0.16), ("jet_nacelle_dark", 0.16), ("jet_blades_titanium", 0.34)):
        _add_earth_fresnel_rim(mats[k], strength=rim_w)
    # Fine circumferential brushed-metal roughness & micro-bump breakup on Beat-1A jet compressor housing
    j_nt, j_bsdf = mats["jet_nacelle_dark"].node_tree, _find_bsdf(mats["jet_nacelle_dark"].node_tree)
    if j_bsdf is not None:
        MV.add_brushed_metal_breakup(j_nt, j_bsdf, jet_r, r_lo=0.36, r_hi=0.60)
    mli_bsdf = _find_bsdf(mats["mli_gold_foil"].node_tree)
    if mli_bsdf is not None and not mli_bsdf.inputs["Emission Strength"].is_linked:
        mli_nt = mats["mli_gold_foil"].node_tree
        mli_bsdf.inputs["Emission Color"].default_value = (1.00, 0.78, 0.20, 1.0)
        mli_nt.links.new(MV.math_n(mli_nt, "MULTIPLY", MV.facing_rim(mli_nt, 0.34, 2.4), v1=0.26, clamp=True), mli_bsdf.inputs["Emission Strength"])
    frost_nt, frost_bsdf = mats["cryo_lox_frost"].node_tree, _find_bsdf(mats["cryo_lox_frost"].node_tree)
    if frost_bsdf is not None:
        MV.set_bsdf(frost_bsdf, ((("Subsurface Weight",), 0.32), (("Subsurface Scale",), 0.014), (("Coat Roughness", "Clearcoat Roughness"), 0.06), (("Emission Color",), (0.86, 0.96, 1.00, 1.0)), (("Emission Strength",), 0.09)))
        vor = frost_nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "F1", 160.0
        frost_nt.links.new(MV.obj_vec(frost_nt, rkt_r), vor.inputs["Vector"])
        n_in = frost_bsdf.inputs["Normal"].links[0].from_socket if frost_bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(frost_nt, vor.outputs["Distance"], frost_bsdf, strength=0.22, distance=0.0012, normal_in=n_in)
    # Dark Inconel bell + tight blackbody ramp (gunmetal->cherry->orange->amber-gold) + cooling-rib AO cavity
    bell_mat = _build_pbr_enhanced(
        "Mat_Rkt_BellInconelOuter", ("ambientcg", "Metal046A"), ("ambientcg", "Metal046B"), scale=1.05, box=True,
        tint=(0.14, 0.16, 0.20, 1.0), edge=(0.56, 0.62, 0.70, 1.0), rough_mult=0.58, rough_fallback=0.19,
        metallic=0.98, normal_str=0.34, aniso=0.68, coat=0.18, wear_max=0.20, spec_tint=AERO_SPEC, coord_obj=rkt_r,
    )
    b_nt, b_bsdf = bell_mat.node_tree, _find_bsdf(bell_mat.node_tree)
    if b_bsdf is not None and b_bsdf.inputs["Roughness"].is_linked:
        r_src = b_bsdf.inputs["Roughness"].links[0].from_socket
        for lk in list(b_bsdf.inputs["Roughness"].links): b_nt.links.remove(lk)
        b_nt.links.new(MV.map_range(b_nt, r_src, 0.05, 0.75, 0.16, 0.24, "SMOOTHSTEP"), b_bsdf.inputs["Roughness"])
    mats["bell_inconel_outer"] = _add_radiant_heat_glow(
        bell_mat, rkt_r, val_name="Bell_Heat_Glow", default_glow=1.5, z_hot=-3.40, z_cool=-2.30, earth_wrap=0.40, regen_ridges=112,
    )
    cu_mat = _build_pbr_enhanced(
        "Mat_Rkt_CopperCoolingChannels", ("ambientcg", "Metal057A"), ("ambientcg", "Metal047A"), scale=1.85, box=True,
        tint=(0.98, 0.52, 0.24, 1.0), edge=(1.00, 0.78, 0.48, 1.0), rough_mult=0.50, rough_fallback=0.14,
        metallic=0.99, normal_str=0.28, aniso=0.74, coat=0.10, wear_max=0.18, spec_tint=COPPER_SPEC, coord_obj=rkt_r,
    )
    mats["copper_cooling_channels"] = _add_radiant_heat_glow(
        cu_mat, rkt_r, val_name="Copper_Heat_Glow", default_glow=0.0, z_hot=-1.65, z_cool=-0.65,
        z_peak=-1.64, z_span=0.34, earth_wrap=0.08,
        col_low=(0.64, 0.04, 0.001, 1.0), col_mid=(1.00, 0.22, 0.005, 1.0), col_hi=(1.00, 0.48, 0.014, 1.0),
    )
    mats["pump_accent_amber"] = _build_pump_accent("Mat_Rkt_PumpAccentAmber", (0.98, 0.48, 0.04, 1.0), (1.00, 0.44, 0.02, 1.0), 0.45)
    mats["pump_accent_cyan"] = _build_pump_accent("Mat_Rkt_PumpAccentCyan", (0.08, 0.72, 1.00, 1.0), (0.06, 0.66, 1.00, 1.0), 0.50)
    mats["cryo_ice_glaze"], mats["gauge_glass"] = _build_cryo_ice_glaze(rkt_r), _build_gauge_glass()
    mats["chamber_obsidian_liner"], mats["chamber_copper_liner"] = _build_obsidian_liner(), _build_chamber_copper_liner()
    mats["stencil_brand"] = mats["fairing_stencil"] = _build_stencil_brand(rkt_r)
    mats.update(MV.build_vfx_materials(local_roots))
    return mats


