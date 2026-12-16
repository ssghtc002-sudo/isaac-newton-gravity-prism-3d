"""sub_mat_details.py — V2.5 Surgical Materials: Metallic Vents, Deck Grates, Air Mist, Water Churn & Breach Droplets (<= 220 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import sub_mat_vfx as MV


def _key_val(nt: Any, name: str, pairs: tuple[tuple[int, float], ...]) -> Any:
    nv = nt.nodes.new("ShaderNodeValue")
    nv.name = name
    sock = nv.outputs[0]
    for f, v in pairs:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))
    return sock


def build_vent_valve_metal(r_sub: Any = None) -> bpy.types.Material:
    """Metallic anodized steel/brass PBR (Metallic 0.85, Roughness 0.24) + warm-gold Fresnel rim accent on active vents."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sub_VentValveMetal", principled=True)
    vec = MV.obj_vec(nt, r_sub, (1.4, 1.4, 1.4))
    grain = MV.domain_warp_noise(nt, vec, 1.8, 0.28, 8.5, detail=8.0, rough=0.62)
    fine = MV.noise(nt, vec, 36.0, detail=6.0, rough=0.58).outputs["Fac"]
    # Anodized dark-bronze/gunmetal steel-brass blend
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, grain, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.28, 0.24, 0.16, 1.0), (0.56, 0.44, 0.22, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, fine, 0.20, 0.82, 0.19, 0.29), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.40, 0.5, 0.5, a_sock=grain, b_sock=fine), bsdf, 0.24, 0.0014)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.85), (("Specular IOR Level",), 0.52), (("Anisotropic",), 0.48), (("Coat Weight",), 0.18), (("Coat Roughness",), 0.14)))
    # Vivid glowing warm-gold Fresnel/rim accent on edges during active vent opening/slam beats
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    rim_pow = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=2.0, clamp=True)
    act = _key_val(nt, "VentMetal_RimGlow", ((1, 0.0), (470, 0.0), (484, 4.4), (780, 4.4), (795, 0.0), (1535, 0.0), (1548, 3.8), (1625, 3.8), (1640, 0.0), (1980, 0.0)))
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.68, 0.10, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", rim_pow, act), bsdf.inputs["Emission Strength"])
    return mat


def build_deck_vent_grate(r_sub: Any = None) -> bpy.types.Material:
    """Dark weathered anodized naval gunmetal steel for recessed slotted dorsal deck vent grates."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sub_DeckVentGrate", principled=True)
    vec = MV.obj_vec(nt, r_sub, (1.2, 1.2, 1.2))
    n_wear = MV.domain_warp_noise(nt, vec, 1.5, 0.25, 7.0, detail=7.0, rough=0.64)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n_wear, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.048, 0.062, 0.082, 1.0), (0.125, 0.150, 0.180, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n_wear, 0.20, 0.82, 0.26, 0.42), bsdf.inputs["Roughness"])
    MV.add_bump(nt, n_wear, bsdf, 0.26, 0.0018)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.84), (("Specular IOR Level",), 0.48), (("Anisotropic",), 0.36), (("Coat Weight",), 0.32), (("Coat Roughness",), 0.10)))
    return mat


def build_deck_vent_cavity() -> bpy.types.Material:
    """Deep light-absorbing dark cavity interior behind dorsal deck vent louvers."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sub_DeckVentCavity", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.003, 0.005, 0.008, 1.0)), (("Roughness",), 0.95), (("Specular IOR Level",), 0.02), (("Metallic",), 0.0)))
    return mat


def build_vent_air_wisp() -> bpy.types.Material:
    """Fine translucent escaping air-mist wisps curling upward out of dorsal deck vent grates on f=0540."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_VentAirWisp", principled=True)
    vec = MV.obj_vec(nt, None, (1.4, 1.4, 0.72))
    wisp = MV.domain_warp_noise(nt, vec, 1.2, 0.52, 4.6, detail=8.5, rough=0.68)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wisp, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.76, 0.92, 1.0, 1.0), (0.98, 0.995, 1.0, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.28), (("Specular IOR Level",), 0.35), (("Coat Weight",), 0.42), (("Emission Color",), (0.86, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.18)))
    env = MV._uv_envelope(nt, wisp, four_side=True)
    alpha = MV.math_n(nt, "MULTIPLY", env, MV.map_range(nt, wisp, 0.40, 0.80, 0.0, 0.30, "SMOOTHSTEP"), clamp=True)
    MV.mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def build_hl_vent_rim() -> bpy.types.Material:
    """Vivid warm amber-gold Fresnel rim accent on vent valve collar edges (Emission 3.0-5.0, unmistakable pop)."""
    mat, nt, out = MV.new_mat("Mat_VFX_HL_VentRim")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.7, clamp=True)
    pulse = MV._pulse_value(nt, "Mat_VFX_HL_VentRim_Pulse", ((475, 785, 1.8), (1540, 1625, 1.8)))
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.68, 0.10, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, rim, 0.06, 0.84, 3.0, 5.0, "SMOOTHSTEP"), pulse), em.inputs["Strength"])
    alpha = MV.map_range(nt, rim, 0.06, 0.80, 0.24, 0.90, "SMOOTHSTEP")
    MV.mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def build_hl_arrow_air_out() -> bpy.types.Material:
    """Sleek 3D translucent golden air-escape arrow with smooth base fade-in out of deck grate & Fresnel rim."""
    mat, nt, out = MV.new_mat("Mat_VFX_HL_ArrowAirOut")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    v_s = sep.outputs["Y"]
    v_fade = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, v_s, 0.02, 0.26, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, v_s, 0.96, 1.0, 1.0, 0.72, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.40
    rim = MV.map_range(nt, lw.outputs["Facing"], 0.10, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, v_s, 0.15, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.50, 0.04, 1.0), (1.0, 0.82, 0.20, 1.0))
    pulse = MV._pulse_value(nt, "Mat_VFX_HL_ArrowAirOut_Pulse", ((490, 788, 1.8),))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", rim, (1.0, 0.62, 0.08, 1.0), (1.0, 0.94, 0.56, 1.0), a_sock=col), em.inputs["Color"])
    em_s = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, v_s, 0.08, 0.92, 2.2, 3.8, "SMOOTHSTEP"), pulse)
    nt.links.new(MV.math_n(nt, "MULTIPLY", em_s, MV.map_range(nt, rim, 0.0, 1.0, 0.90, 1.40)), em.inputs["Strength"])
    alpha = MV.math_n(nt, "MULTIPLY", v_fade, MV.map_range(nt, rim, 0.0, 1.0, 0.62, 0.92, "SMOOTHSTEP"), clamp=True)
    MV.mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def build_hp_air_mist_jet() -> bpy.types.Material:
    """Feathered translucent cyan-white high-pressure air stream jet (alpha <= 0.34, ZERO opaque white columns!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_HPAirBlast", principled=True)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    seed_off = MV.vmath(nt, "SCALE", MV.vmath(nt, "ADD", oi.outputs["Location"], vec1=(13.7, 7.3, 19.1)), scale=0.35)
    vec = MV.vmath(nt, "ADD", MV.obj_vec(nt, None, (1.8, 1.8, 0.36)), seed_off)
    streak = MV.domain_warp_noise(nt, vec, 1.35, 0.60, 4.8, detail=9.5, rough=0.72)
    fine = MV.noise(nt, vec, 22.0, detail=7.5, rough=0.68).outputs["Fac"]
    mist = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=streak, b_sock=fine)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, mist, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.48, 0.92, 1.0, 1.0), (0.98, 1.0, 1.0, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    MV.add_bump(nt, mist, bsdf, 0.55, 0.032)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.16), (("Specular IOR Level",), 0.58), (("Coat Weight",), 0.62), (("Emission Color",), (0.68, 0.96, 1.0, 1.0))))
    nt.links.new(MV.map_range(nt, mist, 0.30, 0.84, 0.85, 2.25, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    core = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.25, clamp=True)
    raw_a = MV.math_n(nt, "MULTIPLY", core, MV.map_range(nt, mist, 0.38, 0.80, 0.0, 0.34, "SMOOTHSTEP"), clamp=True)
    MV.mix_transparent(nt, MV.math_n(nt, "MULTIPLY", raw_a, MV._uv_envelope(nt, streak, four_side=False), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def build_blow_water_churn() -> bpy.types.Material:
    """Translucent aerated cyan-white frothy churn crest riding top of ballast seawater on f=1680."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_BlowWaterChurn", principled=True)
    vec = MV.obj_vec(nt, None, (0.95, 1.45, 1.20))
    billow = MV.domain_warp_noise(nt, vec, 1.4, 0.62, 5.2, detail=10.5, rough=0.76)
    bubbles = MV.noise(nt, vec, 28.0, detail=8.5, rough=0.72).outputs["Fac"]
    froth = MV.mix_n(nt, "FLOAT", 0.40, 0.5, 0.5, a_sock=billow, b_sock=bubbles)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, froth, 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP"), (0.06, 0.44, 0.62, 1.0), (0.94, 0.99, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, froth, 0.24, 0.76, 0.10, 0.32), bsdf.inputs["Roughness"])
    MV.add_bump(nt, froth, bsdf, 0.85, 0.060)
    MV.set_bsdf(bsdf, ((("IOR",), 1.333), (("Specular IOR Level",), 0.58), (("Coat Weight",), 0.65), (("Coat Roughness",), 0.06), (("Emission Color",), (0.58, 0.95, 1.0, 1.0)), (("Emission Strength",), 0.38)))
    alpha = MV.map_range(nt, froth, 0.36, 0.74, 0.06, 0.54, "SMOOTHSTEP")
    MV.mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def build_breach_water_droplet() -> bpy.types.Material:
    """Photoreal refractive/glossy sparkling ocean spray droplets & keel mist streaks (ZERO opaque white snowballs!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_VFX_BreachWaterDroplet", principled=True)
    MV.set_bsdf(
        bsdf,
        (
            (("Base Color",), (0.88, 0.97, 1.0, 1.0)),
            (("Roughness",), 0.03),
            (("IOR",), 1.333),
            (("Transmission Weight", "Transmission"), 0.86),
            (("Specular IOR Level",), 0.88),
            (("Coat Weight",), 0.92),
            (("Coat Roughness",), 0.02),
            (("Subsurface Weight",), 0.0),
            (("Emission Color",), (0.86, 0.97, 1.0, 1.0)),
            (("Emission Strength",), 0.22),
        ),
    )
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    alpha = MV.map_range(nt, lw.outputs["Facing"], 0.06, 0.85, 0.24, 0.82, "SMOOTHSTEP")
    MV.mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def inject_pressure_hull_weathering(mat: bpy.types.Material, r_sub: Any = None) -> None:
    """Break up specular mirror band on inner HY-100 pressure hull with weathered grime & noise-masked weld seams."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    vec = MV.obj_vec(nt, r_sub, (0.35, 0.35, 0.35))
    grime = MV.domain_warp_noise(nt, vec, 0.85, 0.42, 3.2, detail=8.0, rough=0.68)
    wav = nt.nodes.new("ShaderNodeTexWave")
    wav.wave_type, wav.bands_direction, wav.wave_profile = "BANDS", "X", "SAW"
    wav.inputs["Scale"].default_value, wav.inputs["Distortion"].default_value = 0.85, 1.4
    nt.links.new(vec, wav.inputs["Vector"])
    seam_mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, wav.outputs["Fac"], 0.90, 0.985, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, grime, 0.32, 0.78, 0.15, 1.0, "SMOOTHSTEP"), clamp=True)
    r_grime = MV.map_range(nt, grime, 0.18, 0.84, 0.38, 0.48, "SMOOTHSTEP")
    r_final = MV.math_n(nt, "ADD", r_grime, MV.math_n(nt, "MULTIPLY", seam_mask, v1=0.08), clamp=True)
    if bsdf.inputs["Roughness"].is_linked:
        orig_r = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.mix_n(nt, "FLOAT", 0.65, 0.42, 0.44, a_sock=orig_r, b_sock=r_final), bsdf.inputs["Roughness"])
    else:
        nt.links.new(r_final, bsdf.inputs["Roughness"])


def inject_hull_caustics(mat: bpy.types.Material, r_sub: Any) -> None:
    """Dancing sunlit marine-cyan underwater caustics wrapping the submarine hull, sail & dive planes across all subsea frames."""
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    if r_sub is not None: tc.object = r_sub
    mp.inputs["Scale"].default_value = (0.24, 0.24, 0.24)
    for cf, loc in ((1, (0.0, 0.0, 0.0)), (860, (0.0, 0.0, 0.0)), (1420, (3.2, 2.4, 0.6)), (1756, (5.2, 3.8, 1.0)), (1980, (5.8, 4.2, 1.2))):
        mp.inputs["Location"].default_value = loc; mp.inputs["Location"].keyframe_insert("default_value", frame=cf)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    filaments = MV.map_range(nt, MV.domain_warp_noise(nt, mp.outputs["Vector"], 1.15, 0.58, 2.8, detail=5.5, rough=0.58), 0.56, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    geom, sep_n = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    top_mask = MV.map_range(nt, sep_n.outputs["Z"], -0.12, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    n_fac = _key_val(nt, "Subsea_Caustic_Fac", ((1, 0.0), (840, 0.0), (910, 1.0), (1380, 1.0), (1680, 0.82), (1756, 0.72), (1760, 0.0), (1980, 0.0)))
    bsdf.inputs["Emission Color"].default_value = (0.28, 0.88, 1.0, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", filaments, top_mask), MV.math_n(nt, "MULTIPLY", n_fac, v1=0.92)), bsdf.inputs["Emission Strength"])


def inject_flask_rim_glow(mat: bpy.types.Material) -> None:
    """Bright pulsing cyan-white high-pressure energy glow on all 8 compressed-air flasks during emergency blow."""
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.44
    rim_pow = MV.math_n(nt, "ADD", v0=0.22, s1=MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.7, clamp=True), clamp=True)
    n_act = _key_val(nt, "Flask_RimGlow_Active", ((1, 0.0), (1536, 0.0), (1552, 6.2), (1653, 8.8), (1680, 9.6), (1736, 7.2), (1754, 0.0), (1980, 0.0)))
    bsdf.inputs["Emission Color"].default_value = (0.44, 0.94, 1.0, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", rim_pow, n_act), bsdf.inputs["Emission Strength"])


def build_detail_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all V2.5 surgical detail & optical VFX materials."""
    r_sub = MV.pick_root(local_roots, "sub", "submarine", "hero")
    return {
        "vent_valve_metal": build_vent_valve_metal(r_sub),
        "deck_vent_grate": build_deck_vent_grate(r_sub),
        "deck_vent_cavity": build_deck_vent_cavity(),
        "vent_air_wisp": build_vent_air_wisp(),
        "hl_vent_rim": build_hl_vent_rim(),
        "hl_arrow_air_out": build_hl_arrow_air_out(),
        "hp_air_blast": build_hp_air_mist_jet(),
        "blow_water_churn": build_blow_water_churn(),
        "breach_water_droplet": build_breach_water_droplet(),
    }
