"""
bpj_materials.py — Blender 5.3.0 Cycles PBR & Local-Space Shader Library for
`bulletproof-jacket-v17`: "How 1 Inch of Armor Stops an AK-47 Bullet".

Implements:
  1. `build_all_materials(local_roots)` — 16 physically-based & animated local-space
     Cycles shaders bound to `TexCoord.Object` on prop local empties.
  2. `apply_peephole_xray_to_object(obj, peephole_empty, radius_value_name)` —
     Non-destructive Beat 1C circular cyan-rimmed X-Ray chest peephole cutout
     (100% solid opaque on all non-Beat-1C frames).
  3. `polish_pko_character_materials(root_obj)` — Non-destructive PKO Studio 4K
     material polish (AgX warm skin grading, subtle Cycles AO, shadow-ray bypass
     on eyes/glasses/visors).

Blender 5.3.0 safety rules enforced throughout:
  - `ShaderNodeMix` NEVER indexed by `.type == "VALUE"`:
      * RGBA:  inputs[0] (Fac), inputs[6] (A), inputs[7] (B) -> outputs[2] (Result)
      * FLOAT: inputs[0] (Fac), inputs[2] (A), inputs[3] (B) -> outputs[0] (Result)
  - All optical/emissive overlays route `LightPath.Is Shadow Ray -> Transparent BSDF`.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

try:
    import bpj_contract as C
except ImportError:
    _SRC_DIR = str(Path(__file__).resolve().parent)
    if _SRC_DIR not in sys.path:
        sys.path.insert(0, _SRC_DIR)
    import bpj_contract as C


# ── Internal Blender 5.3.0 Shader Graph Helpers ──


def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first non-None local root Empty matching any candidate key."""
    if not local_roots:
        return None
    for k in keys:
        obj = local_roots.get(k)
        if obj is not None:
            return obj
    return None


def _new_material(name: str) -> tuple[Any, Any, Any, Any]:
    """Create (or reset) a clean node-based Principled Cycles material."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _set_bsdf(bsdf: Any, names: tuple[str, ...], value: Any) -> None:
    """Safely assign a Principled BSDF input across Blender 4.x/5.3 socket names."""
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def _key_val(sock: Any, frame: int, val: float) -> None:
    """Insert a keyframe on a numeric shader socket."""
    sock.default_value = float(val)
    sock.keyframe_insert("default_value", frame=int(frame))


def _make_texcoord(nt: Any, local_obj: Any = None, loc: tuple[float, float] = (-900, 0)) -> Any:
    """Create a TexCoord node optionally bound to a local Empty for Object space."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = loc
    if local_obj is not None:
        tc.object = local_obj
    return tc


def _mix_rgba(
    nt: Any,
    blend_type: str = "MIX",
    fac: float = 0.5,
    color_a: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 1.0),
    color_b: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    clamp_result: bool = True,
    loc: tuple[float, float] = (0, 0),
) -> tuple[Any, Any, Any, Any, Any]:
    """
    Blender 5.3.0 safe RGBA `ShaderNodeMix`.
    Returns `(node, fac_in, a_in, b_in, out_rgba)` using exact socket indices
    `inputs[0], inputs[6], inputs[7]` and `outputs[2]`.
    """
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.clamp_factor = True
    mix.clamp_result = clamp_result
    mix.location = loc
    mix.inputs[0].default_value = float(fac)
    mix.inputs[6].default_value = color_a
    mix.inputs[7].default_value = color_b
    return mix, mix.inputs[0], mix.inputs[6], mix.inputs[7], mix.outputs[2]


def _mix_float(
    nt: Any,
    fac: float = 0.5,
    val_a: float = 0.0,
    val_b: float = 1.0,
    clamp_result: bool = False,
    loc: tuple[float, float] = (0, 0),
) -> tuple[Any, Any, Any, Any, Any]:
    """
    Blender 5.3.0 safe FLOAT `ShaderNodeMix`.
    Returns `(node, fac_in, a_in, b_in, out_float)` using exact socket indices
    `inputs[0], inputs[2], inputs[3]` and `outputs[0]`.
    """
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.clamp_factor = True
    mix.clamp_result = clamp_result
    mix.location = loc
    mix.inputs[0].default_value = float(fac)
    mix.inputs[2].default_value = float(val_a)
    mix.inputs[3].default_value = float(val_b)
    return mix, mix.inputs[0], mix.inputs[2], mix.inputs[3], mix.outputs[0]


def _math(
    nt: Any,
    op: str,
    v0: float | None = None,
    v1: float | None = None,
    use_clamp: bool = False,
    loc: tuple[float, float] = (0, 0),
) -> Any:
    """Create a `ShaderNodeMath` node with optional defaults."""
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = op
    node.use_clamp = use_clamp
    node.location = loc
    if v0 is not None:
        node.inputs[0].default_value = float(v0)
    if v1 is not None and len(node.inputs) > 1:
        node.inputs[1].default_value = float(v1)
    return node


def _map_range(
    nt: Any,
    from_min: float = 0.0,
    from_max: float = 1.0,
    to_min: float = 0.0,
    to_max: float = 1.0,
    interp: str = "LINEAR",
    clamp: bool = True,
    loc: tuple[float, float] = (0, 0),
) -> Any:
    """Create a `ShaderNodeMapRange` node."""
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = interp
    mr.clamp = clamp
    mr.location = loc
    mr.inputs["From Min"].default_value = float(from_min)
    mr.inputs["From Max"].default_value = float(from_max)
    mr.inputs["To Min"].default_value = float(to_min)
    mr.inputs["To Max"].default_value = float(to_max)
    return mr


def _radial_yz_distance(nt: Any, vec_socket: Any, loc_x: float = -650, loc_y: float = 200) -> Any:
    """
    Compute local radial distance `r = sqrt(y^2 + z^2)` in the Y-Z armor panel plane
    (Stage 2 layers lie in Y-Z planes normal to bullet travel +X).
    """
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (loc_x, loc_y)
    nt.links.new(vec_socket, sep.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.location = (loc_x + 170, loc_y)
    comb.inputs["X"].default_value = 0.0
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Z"])

    vlen = nt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    vlen.location = (loc_x + 340, loc_y)
    nt.links.new(comb.outputs["Vector"], vlen.inputs[0])
    return vlen.outputs["Value"]


def _wrap_shadow_bypass(nt: Any, shader_sock: Any, out_node: Any, loc: tuple[float, float] = (460, 0)) -> Any:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` into `out_node.Surface`."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (loc[0] - 180, loc[1] + 180)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (loc[0] - 180, loc[1] - 120)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = loc
    mix.name = "BPJ_ShadowBypass"
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
    nt.links.new(shader_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return mix


# ── Individual Material Builders (16 Hero & Tactical Shaders) ──


def _build_cordura_1000d(local_root: Any = None) -> Any:
    """1000D ballistic black nylon weave (1.8mm pitch, Rough 0.78, Sheen 0.40, subtle bump)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Cordura_1000D")
    tc = _make_texcoord(nt, local_root, (-980, 0))

    # Blender TexWave period = 2*pi / (20 * Scale) = 0.31416 / Scale => Scale=175 gives ~1.8mm pitch
    wave_y = nt.nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "Y"
    wave_y.wave_profile = "SIN"
    wave_y.location = (-740, 140)
    wave_y.inputs["Scale"].default_value = 175.0
    wave_y.inputs["Distortion"].default_value = 0.25
    wave_y.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave_y.inputs["Vector"])

    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.wave_profile = "SIN"
    wave_z.location = (-740, -100)
    wave_z.inputs["Scale"].default_value = 175.0
    wave_z.inputs["Distortion"].default_value = 0.25
    wave_z.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave_z.inputs["Vector"])

    # Interlocking basketweave height (max of warp & weft)
    weave_max = _math(nt, "MAXIMUM", loc=(-500, 40))
    nt.links.new(wave_y.outputs["Fac"], weave_max.inputs[0])
    nt.links.new(wave_z.outputs["Fac"], weave_max.inputs[1])

    # Fine micro-nylon filament grain
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, -180)
    noise.inputs["Scale"].default_value = 720.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    _, _, fl_a, fl_b, weave_h = _mix_float(nt, fac=0.20, loc=(-280, -40))
    nt.links.new(weave_max.outputs["Value"], fl_a)
    nt.links.new(noise.outputs["Fac"], fl_b)

    # Subtle dark charcoal-black weave contrast so rim light catches threads
    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        blend_type="MIX",
        color_a=(0.014, 0.016, 0.019, 1.0),
        color_b=(0.032, 0.035, 0.041, 1.0),
        loc=(-40, 140),
    )
    nt.links.new(weave_h, c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    # Roughness centered on 0.78 (0.74..0.82)
    mr_r = _map_range(nt, 0.0, 1.0, 0.74, 0.82, loc=(-40, -20))
    nt.links.new(weave_h, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -220)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.00045
    nt.links.new(weave_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.40)
    _set_bsdf(bsdf, ("Sheen Roughness",), 0.55)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.34)
    _wire_beat2_highlight_pulse(nt, bsdf, C.LAYER_CALLOUT_SPECS[0]["window"], color=(0.35, 0.88, 1.0, 1.0), peak_strength=0.45)
    return mat


def _wire_beat2_highlight_pulse(
    nt: Any,
    bsdf: Any,
    window: tuple[int, int],
    color: tuple[float, float, float, float] = (0.28, 0.88, 1.0, 1.0),
    peak_strength: float = 0.55,
) -> None:
    """Subtle Fresnel rim-highlight pulse strictly during Beat 2 layer callout window (`0.0` outside)."""
    f0, f1 = int(window[0]), int(window[1])
    fm0 = min(f1, f0 + 16)
    fm1 = max(f0, f1 - 16)
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "Beat2_LayerPulse"
    val.location = (-360, 420)
    for fr, v in ((1, 0.0), (f0 - 4, 0.0), (fm0, peak_strength), (fm1, peak_strength * 0.85), (f1 + 4, 0.0), (C.TOTAL_FRAMES, 0.0)):
        _key_val(val.outputs[0], max(1, min(C.TOTAL_FRAMES, fr)), v)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, 560)
    lw.inputs["Blend"].default_value = 0.36
    bias = _map_range(nt, 0.0, 1.0, 0.25, 1.0, loc=(-160, 560))
    nt.links.new(lw.outputs["Facing"], bias.inputs["Value"])
    mul = _math(nt, "MULTIPLY", loc=(40, 460))
    nt.links.new(val.outputs[0], mul.inputs[0])
    nt.links.new(bias.outputs["Result"], mul.inputs[1])

    _set_bsdf(bsdf, ("Emission Color", "Emission"), color)
    nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])


def _build_ceramic_outer(local_root: Any = None) -> Any:
    """Matte dark-charcoal Boron-Carbide strike tile (Base (0.045,0.048,0.055), Rough 0.34, Coat 0.18)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Ceramic_Outer")
    tc = _make_texcoord(nt, local_root, (-860, 0))

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, 100)
    noise.inputs["Scale"].default_value = 850.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.location = (-600, -140)
    vor.inputs["Scale"].default_value = 1400.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    _, _, fa, fb, grain = _mix_float(nt, fac=0.35, loc=(-360, -40))
    nt.links.new(noise.outputs["Fac"], fa)
    nt.links.new(vor.outputs["Distance"], fb)

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.038, 0.041, 0.047, 1.0),
        color_b=(0.052, 0.055, 0.063, 1.0),
        loc=(-120, 160),
    )
    nt.links.new(grain, c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.31, 0.37, loc=(-120, -20))
    nt.links.new(grain, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -220)
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(grain, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Metallic",), 0.06)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.18)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.16)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.54)
    _wire_beat2_highlight_pulse(nt, bsdf, C.LAYER_CALLOUT_SPECS[1]["window"], color=(0.55, 0.84, 1.0, 1.0), peak_strength=0.42)
    return mat


def _build_ceramic_fracture_inner(local_root: Any = None) -> Any:
    """Crystalline sparkling grey-silver inner fracture face (Rough 0.24, Voronoi micro-facets)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Ceramic_Fracture_Inner")
    tc = _make_texcoord(nt, local_root, (-920, 0))

    # Conchoidal Voronoi crystal facets
    vor_facet = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_facet.feature = "F1"
    vor_facet.location = (-660, 180)
    vor_facet.inputs["Scale"].default_value = 380.0
    vor_facet.inputs["Randomness"].default_value = 0.88
    nt.links.new(tc.outputs["Object"], vor_facet.inputs["Vector"])

    # Fine fracture ridge seams
    vor_edge = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_edge.feature = "DISTANCE_TO_EDGE"
    vor_edge.location = (-660, -40)
    vor_edge.inputs["Scale"].default_value = 260.0
    nt.links.new(tc.outputs["Object"], vor_edge.inputs["Vector"])

    # High-frequency crystalline sparkle glint
    vor_spark = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_spark.feature = "F1"
    vor_spark.location = (-660, -260)
    vor_spark.inputs["Scale"].default_value = 1850.0
    nt.links.new(tc.outputs["Object"], vor_spark.inputs["Vector"])

    _, _, fa, fb, facet_h = _mix_float(nt, fac=0.40, loc=(-400, 40))
    nt.links.new(vor_facet.outputs["Distance"], fa)
    nt.links.new(vor_edge.outputs["Distance"], fb)

    # Sparkling grey-silver crystalline albedo variation
    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.24, 0.26, 0.29, 1.0),
        color_b=(0.50, 0.54, 0.58, 1.0),
        loc=(-120, 180),
    )
    nt.links.new(vor_facet.outputs["Distance"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    # Roughness centered on 0.24 with micro-crystal specular sparkles
    mr_r = _map_range(nt, 0.0, 1.0, 0.14, 0.30, loc=(-120, -20))
    nt.links.new(vor_spark.outputs["Distance"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -220)
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(facet_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Metallic",), 0.38)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.42)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.65)
    return mat


def _build_kevlar_golden(local_root: Any = None) -> Any:
    """
    High-detail golden aramid fiber ((0.76, 0.56, 0.14), Rough 0.42, Sheen 0.35)
    driven by local `TexCoord.Object` (`local_roots["kevlar"]`) with radial
    `ShaderNodeTexWave(RINGS)` animated emission shockwave (`"WaveRadius"` Value node
    keyframed around `EV["kevlar_impact"]..EV["spin_zero_stop"]`).
    """
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Kevlar_Golden")
    tc = _make_texcoord(nt, local_root, (-1280, 0))

    # ── 1. Aramid micro-weave albedo & bump (Y-Z fiber strands) ──
    wy = nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type = "BANDS"
    wy.bands_direction = "Y"
    wy.wave_profile = "SIN"
    wy.location = (-1000, -180)
    wy.inputs["Scale"].default_value = 125.0
    wy.inputs["Distortion"].default_value = 0.18
    nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])

    wz = nt.nodes.new("ShaderNodeTexWave")
    wz.wave_type = "BANDS"
    wz.bands_direction = "Z"
    wz.wave_profile = "SIN"
    wz.location = (-1000, -400)
    wz.inputs["Scale"].default_value = 125.0
    wz.inputs["Distortion"].default_value = 0.18
    nt.links.new(tc.outputs["Object"], wz.inputs["Vector"])

    w_max = _math(nt, "MAXIMUM", loc=(-760, -280))
    nt.links.new(wy.outputs["Fac"], w_max.inputs[0])
    nt.links.new(wz.outputs["Fac"], w_max.inputs[1])

    fibril = nt.nodes.new("ShaderNodeTexNoise")
    fibril.location = (-760, -480)
    fibril.inputs["Scale"].default_value = 640.0
    fibril.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], fibril.inputs["Vector"])

    _, _, fa, fb, weave_h = _mix_float(nt, fac=0.22, loc=(-540, -340))
    nt.links.new(w_max.outputs["Value"], fa)
    nt.links.new(fibril.outputs["Fac"], fb)

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.58, 0.41, 0.09, 1.0),
        color_b=(0.82, 0.62, 0.17, 1.0),
        loc=(-260, -180),
    )
    nt.links.new(weave_h, c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.38, 0.46, loc=(-260, -360))
    nt.links.new(weave_h, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-60, -420)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.00035
    nt.links.new(weave_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.35)
    _set_bsdf(bsdf, ("Sheen Roughness",), 0.45)
    _set_bsdf(bsdf, ("Metallic",), 0.12)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.12)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.24)

    # ── 2. Radial 8,000 m/s Golden Emission Shockwave (`TexWave(RINGS)` + `WaveRadius`) ──
    val_radius = nt.nodes.new("ShaderNodeValue")
    val_radius.name = "WaveRadius"
    val_radius.label = "WaveRadius"
    val_radius.location = (-1040, 380)

    val_intensity = nt.nodes.new("ShaderNodeValue")
    val_intensity.name = "WaveIntensity"
    val_intensity.label = "WaveIntensity"
    val_intensity.location = (-1040, 220)

    # Keyframe WaveRadius & WaveIntensity cleanly around EV["kevlar_impact"]..EV["spin_zero_stop"]
    f_imp = C.EV["kevlar_impact"]
    f_peak = C.EV["kevlar_wave_peak"]
    f_stop = C.EV["spin_zero_stop"]
    f_b3_end = C.BEATS["beat3"][1]

    # Also include Beat 2 gentle golden glow pulse when Layer 3 (30-Ply Kevlar) is introduced!
    f_hl0, f_hl1 = C.LAYER_CALLOUT_SPECS[2]["window"]
    _key_val(val_radius.outputs[0], 1, 0.0)
    _key_val(val_radius.outputs[0], f_hl0 - 2, 0.0)
    _key_val(val_radius.outputs[0], f_hl0, 0.22)
    _key_val(val_radius.outputs[0], f_hl1, 0.22)
    _key_val(val_radius.outputs[0], f_hl1 + 2, 0.0)
    _key_val(val_radius.outputs[0], f_imp - 3, 0.0)
    _key_val(val_radius.outputs[0], f_imp, 0.008)
    _key_val(val_radius.outputs[0], f_imp + 38, 0.058)
    _key_val(val_radius.outputs[0], f_peak, 0.118)
    _key_val(val_radius.outputs[0], (f_peak + f_stop) // 2, 0.155)
    _key_val(val_radius.outputs[0], f_stop, 0.185)
    _key_val(val_radius.outputs[0], f_b3_end, 0.195)
    _key_val(val_radius.outputs[0], f_b3_end + 1, 0.0)
    _key_val(val_radius.outputs[0], C.TOTAL_FRAMES, 0.0)

    _key_val(val_intensity.outputs[0], 1, 0.0)
    _key_val(val_intensity.outputs[0], f_hl0 - 4, 0.0)
    _key_val(val_intensity.outputs[0], f_hl0 + 16, 0.72)
    _key_val(val_intensity.outputs[0], f_hl1 - 14, 0.65)
    _key_val(val_intensity.outputs[0], f_hl1 + 4, 0.0)
    _key_val(val_intensity.outputs[0], f_imp - 3, 0.0)
    _key_val(val_intensity.outputs[0], f_imp, 0.5)
    _key_val(val_intensity.outputs[0], f_imp + 24, 3.2)
    _key_val(val_intensity.outputs[0], f_peak, 4.8)
    _key_val(val_intensity.outputs[0], (f_peak + f_stop) // 2, 3.2)
    _key_val(val_intensity.outputs[0], f_stop, 0.65)
    _key_val(val_intensity.outputs[0], f_b3_end - 8, 0.0)
    _key_val(val_intensity.outputs[0], C.TOTAL_FRAMES, 0.0)

    # Concentric rings in Y-Z plane (rings_direction='X' radiates outward along Y & Z)
    phase_mul = _math(nt, "MULTIPLY", v1=-420.0, loc=(-820, 380))
    nt.links.new(val_radius.outputs[0], phase_mul.inputs[0])

    ring_wave = nt.nodes.new("ShaderNodeTexWave")
    ring_wave.wave_type = "RINGS"
    ring_wave.rings_direction = "X"
    ring_wave.wave_profile = "SIN"
    ring_wave.location = (-600, 380)
    ring_wave.inputs["Scale"].default_value = 9.5
    ring_wave.inputs["Distortion"].default_value = 0.35
    ring_wave.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], ring_wave.inputs["Vector"])
    nt.links.new(phase_mul.outputs["Value"], ring_wave.inputs["Phase Offset"])

    # Sharpen ring crests (`pow(Fac, 2.2)`)
    ring_sharp = _math(nt, "POWER", v1=2.2, use_clamp=True, loc=(-380, 380))
    nt.links.new(ring_wave.outputs["Fac"], ring_sharp.inputs[0])

    # Traveling wavefront envelope in local Y-Z plane: bright front at r <= WaveRadius
    r_yz = _radial_yz_distance(nt, tc.outputs["Object"], loc_x=-960, loc_y=60)
    r_delta = _math(nt, "SUBTRACT", loc=(-560, 120))
    nt.links.new(val_radius.outputs[0], r_delta.inputs[0])
    nt.links.new(r_yz, r_delta.inputs[1])

    # Leading edge rises sharply over 1.2cm behind wavefront, trails off over 7.5cm
    mr_front = _map_range(nt, -0.008, 0.014, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-380, 180))
    nt.links.new(r_delta.outputs["Value"], mr_front.inputs["Value"])

    mr_tail = _map_range(nt, 0.014, 0.095, 1.0, 0.18, interp="SMOOTHSTEP", clamp=True, loc=(-380, 20))
    nt.links.new(r_delta.outputs["Value"], mr_tail.inputs["Value"])

    env_mul = _math(nt, "MULTIPLY", use_clamp=True, loc=(-180, 120))
    nt.links.new(mr_front.outputs["Result"], env_mul.inputs[0])
    nt.links.new(mr_tail.outputs["Result"], env_mul.inputs[1])

    # Combine rings + bright wavefront core (`0.25 + 0.75 * ring_sharp`)
    ring_bias = _map_range(nt, 0.0, 1.0, 0.25, 1.0, loc=(-180, 340))
    nt.links.new(ring_sharp.outputs["Value"], ring_bias.inputs["Value"])

    wave_mask = _math(nt, "MULTIPLY", loc=(-10, 220))
    nt.links.new(env_mul.outputs["Value"], wave_mask.inputs[0])
    nt.links.new(ring_bias.outputs["Result"], wave_mask.inputs[1])

    em_str = _math(nt, "MULTIPLY", loc=(120, 220))
    nt.links.new(wave_mask.outputs["Value"], em_str.inputs[0])
    nt.links.new(val_intensity.outputs[0], em_str.inputs[1])

    _set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.72, 0.16, 1.0))
    nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def _build_uhmwpe_backer(local_root: Any = None) -> Any:
    """Pearlescent white-cyan cross-plied Dyneema ((0.82, 0.88, 0.92), Rough 0.36, Coat 0.35)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_UHMWPE_Backer")
    tc = _make_texcoord(nt, local_root, (-1040, 0))

    # Cross-plied +/- 45 deg unidirectional Dyneema sheets in Y-Z plane
    map_p45 = nt.nodes.new("ShaderNodeMapping")
    map_p45.location = (-820, 160)
    map_p45.inputs["Rotation"].default_value = (0.785398, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], map_p45.inputs["Vector"])

    map_m45 = nt.nodes.new("ShaderNodeMapping")
    map_m45.location = (-820, -140)
    map_m45.inputs["Rotation"].default_value = (-0.785398, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], map_m45.inputs["Vector"])

    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "Y"
    w1.location = (-580, 160)
    w1.inputs["Scale"].default_value = 95.0
    w1.inputs["Distortion"].default_value = 0.12
    nt.links.new(map_p45.outputs["Vector"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "Y"
    w2.location = (-580, -140)
    w2.inputs["Scale"].default_value = 95.0
    w2.inputs["Distortion"].default_value = 0.12
    nt.links.new(map_m45.outputs["Vector"], w2.inputs["Vector"])

    cross_h = _math(nt, "MAXIMUM", loc=(-360, 0))
    nt.links.new(w1.outputs["Fac"], cross_h.inputs[0])
    nt.links.new(w2.outputs["Fac"], cross_h.inputs[1])

    # Subtle pearlescent white-cyan Fresnel sheen
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, 220)
    lw.inputs["Blend"].default_value = 0.35

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.82, 0.88, 0.92, 1.0),
        color_b=(0.72, 0.91, 0.97, 1.0),
        loc=(-120, 180),
    )
    nt.links.new(lw.outputs["Facing"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.33, 0.39, loc=(-120, -20))
    nt.links.new(cross_h.outputs["Value"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -220)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(cross_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.14)
    _set_bsdf(bsdf, ("Anisotropic",), 0.38)
    _set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.08)
    _set_bsdf(bsdf, ("Subsurface Scale",), 0.004)
    _wire_beat2_highlight_pulse(nt, bsdf, C.LAYER_CALLOUT_SPECS[3]["window"], color=(0.45, 0.92, 1.0, 1.0), peak_strength=0.45)
    return mat


def _build_trauma_foam(local_root: Any = None) -> Any:
    """
    Dark charcoal perforated closed-cell EVA foam ((0.06, 0.065, 0.075), Rough 0.72)
    with animated local radial shock-dispersion glow transitioning from concentrated
    crimson (1.0, 0.08, 0.04) in Beat 4A to wide safe cyan (0.05, 0.82, 1.0) in Beat 4B,
    plus subtle cyan Beat 2 showcase highlight pulse.
    """
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Trauma_Foam")
    tc = _make_texcoord(nt, local_root, (-1240, 0))

    # ── 1. Perforated closed-cell EVA surface micro-texture ──
    vor_perf = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_perf.feature = "F1"
    vor_perf.location = (-960, -200)
    vor_perf.inputs["Scale"].default_value = 230.0
    vor_perf.inputs["Randomness"].default_value = 0.15
    nt.links.new(tc.outputs["Object"], vor_perf.inputs["Vector"])

    mr_perf = _map_range(nt, 0.08, 0.30, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-720, -200))
    nt.links.new(vor_perf.outputs["Distance"], mr_perf.inputs["Value"])

    eva_grain = nt.nodes.new("ShaderNodeTexNoise")
    eva_grain.location = (-960, -420)
    eva_grain.inputs["Scale"].default_value = 920.0
    eva_grain.inputs["Detail"].default_value = 8.0
    eva_grain.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], eva_grain.inputs["Vector"])

    _, _, fa, fb, foam_h = _mix_float(nt, fac=0.28, loc=(-480, -300))
    nt.links.new(mr_perf.outputs["Result"], fa)
    nt.links.new(eva_grain.outputs["Fac"], fb)

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.025, 0.028, 0.032, 1.0),
        color_b=(0.068, 0.074, 0.085, 1.0),
        loc=(-200, -180),
    )
    nt.links.new(mr_perf.outputs["Result"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.68, 0.76, loc=(-200, -360))
    nt.links.new(foam_h, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-20, -380)
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(foam_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.18)

    # ── 2. Animated Radial Shock-Dispersion Glow (Crimson Beat 4A -> Safe Cyan Beat 4B) ──
    val_rad = nt.nodes.new("ShaderNodeValue")
    val_rad.name = "ShockRadius"
    val_rad.label = "ShockRadius"
    val_rad.location = (-1040, 420)

    val_disp = nt.nodes.new("ShaderNodeValue")
    val_disp.name = "ShockDisperse"
    val_disp.label = "ShockDisperse"
    val_disp.location = (-1040, 260)

    val_int = nt.nodes.new("ShaderNodeValue")
    val_int.name = "ShockIntensity"
    val_int.label = "ShockIntensity"
    val_int.location = (-1040, 100)

    b4_0, b4_1 = C.BEATS["beat4"]
    b4_mid = C.EV["trauma_foam_cut"]
    f_hl0, f_hl1 = C.LAYER_CALLOUT_SPECS[4]["window"]

    # ShockRadius: wide gentle Beat 2 highlight -> concentrated 3.2cm crimson hotspot -> wide 14.8cm cyan pad
    _key_val(val_rad.outputs[0], 1, 0.030)
    _key_val(val_rad.outputs[0], f_hl0 - 2, 0.030)
    _key_val(val_rad.outputs[0], f_hl0, 0.180)
    _key_val(val_rad.outputs[0], f_hl1, 0.180)
    _key_val(val_rad.outputs[0], f_hl1 + 2, 0.030)
    _key_val(val_rad.outputs[0], b4_0 - 1, 0.030)
    _key_val(val_rad.outputs[0], C.EV["backface_punch"], 0.034)
    _key_val(val_rad.outputs[0], C.EV["bulge_peak_38mm"], 0.044)
    _key_val(val_rad.outputs[0], b4_mid - 1, 0.048)
    _key_val(val_rad.outputs[0], b4_mid + 10, 0.058)
    _key_val(val_rad.outputs[0], C.EV["foam_disperse_peak"], 0.125)
    _key_val(val_rad.outputs[0], b4_1 - 35, 0.145)
    _key_val(val_rad.outputs[0], b4_1, 0.148)
    _key_val(val_rad.outputs[0], C.TOTAL_FRAMES, 0.148)

    # ShockDisperse: cyan during Beat 2 highlight -> 0.0 crimson (Beat 4A) -> 1.0 safe cyan (Beat 4B)
    _key_val(val_disp.outputs[0], 1, 1.0)
    _key_val(val_disp.outputs[0], f_hl1 + 4, 1.0)
    _key_val(val_disp.outputs[0], b4_0 - 2, 0.0)
    _key_val(val_disp.outputs[0], b4_mid - 1, 0.0)
    for f_step in range(b4_mid + 10, b4_1, 28):
        _key_val(val_disp.outputs[0], f_step, C.shock_dispersion_factor_at(f_step))
    _key_val(val_disp.outputs[0], b4_1, 1.0)
    _key_val(val_disp.outputs[0], C.TOTAL_FRAMES, 1.0)

    # ShockIntensity: subtle Beat 2 cyan pulse + full Beat 4 shock visualization
    _key_val(val_int.outputs[0], 1, 0.0)
    _key_val(val_int.outputs[0], f_hl0 - 4, 0.0)
    _key_val(val_int.outputs[0], f_hl0 + 14, 0.85)
    _key_val(val_int.outputs[0], f_hl1 - 12, 0.78)
    _key_val(val_int.outputs[0], f_hl1 + 4, 0.0)
    _key_val(val_int.outputs[0], b4_0 - 2, 0.0)
    _key_val(val_int.outputs[0], b4_0, 1.8)
    _key_val(val_int.outputs[0], C.EV["backface_punch"], 5.2)
    _key_val(val_int.outputs[0], C.EV["bulge_peak_38mm"], 4.8)
    _key_val(val_int.outputs[0], b4_mid - 1, 4.2)
    _key_val(val_int.outputs[0], b4_mid + 14, 3.8)
    _key_val(val_int.outputs[0], C.EV["foam_disperse_peak"], 3.4)
    _key_val(val_int.outputs[0], b4_1 - 24, 1.6)
    _key_val(val_int.outputs[0], b4_1, 0.3)
    _key_val(val_int.outputs[0], b4_1 + 1, 0.0)
    _key_val(val_int.outputs[0], C.TOTAL_FRAMES, 0.0)

    # Radial distance normalized by ShockRadius
    r_yz = _radial_yz_distance(nt, tc.outputs["Object"], loc_x=-960, loc_y=-10)
    r_norm = _math(nt, "DIVIDE", use_clamp=True, loc=(-540, 380))
    nt.links.new(r_yz, r_norm.inputs[0])
    nt.links.new(val_rad.outputs[0], r_norm.inputs[1])

    # Smooth radial glow falloff: 1.0 at center -> 0.0 at r >= ShockRadius
    mr_falloff = _map_range(nt, 0.0, 1.0, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-360, 380))
    nt.links.new(r_norm.outputs["Value"], mr_falloff.inputs["Value"])
    radial_glow = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-180, 380))
    nt.links.new(mr_falloff.outputs["Result"], radial_glow.inputs[1])

    # Subtle radial wave ripple modulation to make lateral energy spread legible
    ring = nt.nodes.new("ShaderNodeTexWave")
    ring.wave_type = "RINGS"
    ring.rings_direction = "X"
    ring.location = (-560, 140)
    ring.inputs["Scale"].default_value = 7.5
    ring.inputs["Distortion"].default_value = 0.2
    nt.links.new(tc.outputs["Object"], ring.inputs["Vector"])

    phase_shift = _math(nt, "MULTIPLY", v1=-260.0, loc=(-760, 180))
    nt.links.new(val_rad.outputs[0], phase_shift.inputs[0])
    nt.links.new(phase_shift.outputs["Value"], ring.inputs["Phase Offset"])

    mr_rip = _map_range(nt, 0.0, 1.0, 0.62, 1.15, loc=(-360, 140))
    nt.links.new(ring.outputs["Fac"], mr_rip.inputs["Value"])

    glow_mod = _math(nt, "MULTIPLY", loc=(-20, 260))
    nt.links.new(radial_glow.outputs["Value"], glow_mod.inputs[0])
    nt.links.new(mr_rip.outputs["Result"], glow_mod.inputs[1])

    em_str = _math(nt, "MULTIPLY", loc=(100, 180))
    nt.links.new(glow_mod.outputs["Value"], em_str.inputs[0])
    nt.links.new(val_int.outputs[0], em_str.inputs[1])

    # Crimson (1.0, 0.08, 0.04) -> Safe Cyan (0.05, 0.82, 1.0)
    _, d_fac, _, _, em_col = _mix_rgba(
        nt,
        color_a=(1.0, 0.08, 0.04, 1.0),
        color_b=(0.05, 0.82, 1.0, 1.0),
        loc=(-120, 20),
    )
    nt.links.new(val_disp.outputs[0], d_fac)

    nt.links.new(em_col, bsdf.inputs["Emission Color"])
    nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def _build_spacer_mesh_3d(local_root: Any = None) -> Any:
    """Breathable 3D hexagonal honeycomb tactical liner ((0.09, 0.10, 0.12), Rough 0.62, Voronoi hex bump)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Spacer_Mesh_3D")
    tc = _make_texcoord(nt, local_root, (-880, 0))

    # Low-randomness Voronoi DISTANCE_TO_EDGE produces regular honeycomb hexagons
    vor_hex = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_hex.feature = "DISTANCE_TO_EDGE"
    vor_hex.location = (-620, 80)
    vor_hex.inputs["Scale"].default_value = 185.0
    vor_hex.inputs["Randomness"].default_value = 0.06
    nt.links.new(tc.outputs["Object"], vor_hex.inputs["Vector"])

    # Raised struts near edge (0.0..0.16), recessed breathable dark cells inside
    mr_strut = _map_range(nt, 0.0, 0.17, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-380, 80))
    nt.links.new(vor_hex.outputs["Distance"], mr_strut.inputs["Value"])

    strut_h = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-200, 80))
    nt.links.new(mr_strut.outputs["Result"], strut_h.inputs[1])

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.025, 0.028, 0.034, 1.0),
        color_b=(0.095, 0.105, 0.125, 1.0),
        loc=(-20, 180),
    )
    nt.links.new(strut_h.outputs["Value"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.72, 0.56, loc=(-20, -20))
    nt.links.new(strut_h.outputs["Value"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-20, -220)
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(strut_h.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.28)
    _set_bsdf(bsdf, ("Sheen Roughness",), 0.52)
    return mat


def _build_copper_jacket(local_root: Any = None) -> Any:
    """Realistic copper-jacketed rifle/pistol bullet ((0.88, 0.44, 0.20), Metallic 1.0, Rough 0.14, rifling grooves)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Copper_Jacket")
    tc = _make_texcoord(nt, local_root, (-960, 0))

    # Stretched longitudinal rifling striations along bullet travel axis X
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-740, 0)
    mapping.inputs["Scale"].default_value = (0.35, 8.0, 8.0)
    mapping.inputs["Rotation"].default_value = (0.14, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    wave_rifle = nt.nodes.new("ShaderNodeTexWave")
    wave_rifle.wave_type = "BANDS"
    wave_rifle.bands_direction = "Y"
    wave_rifle.location = (-500, 120)
    wave_rifle.inputs["Scale"].default_value = 26.0
    wave_rifle.inputs["Distortion"].default_value = 0.12
    nt.links.new(mapping.outputs["Vector"], wave_rifle.inputs["Vector"])

    micro = nt.nodes.new("ShaderNodeTexNoise")
    micro.location = (-500, -120)
    micro.inputs["Scale"].default_value = 85.0
    micro.inputs["Detail"].default_value = 5.0
    nt.links.new(mapping.outputs["Vector"], micro.inputs["Vector"])

    _, _, fa, fb, groove_h = _mix_float(nt, fac=0.35, loc=(-280, 0))
    nt.links.new(wave_rifle.outputs["Fac"], fa)
    nt.links.new(micro.outputs["Fac"], fb)

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.82, 0.39, 0.17, 1.0),
        color_b=(0.93, 0.49, 0.23, 1.0),
        loc=(-60, 180),
    )
    nt.links.new(groove_h, c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.11, 0.18, loc=(-60, -20))
    nt.links.new(groove_h, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-60, -220)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.00025
    nt.links.new(groove_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Metallic",), 1.0)
    _set_bsdf(bsdf, ("Anisotropic",), 0.35)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.08)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    return mat


def _build_lead_core(local_root: Any = None) -> Any:
    """Exposed dull deformed lead core ((0.28, 0.29, 0.31), Metallic 0.88, Rough 0.45)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Lead_Core")
    tc = _make_texcoord(nt, local_root, (-800, 0))

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-520, 0)
    noise.inputs["Scale"].default_value = 340.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.24, 0.25, 0.27, 1.0),
        color_b=(0.32, 0.33, 0.35, 1.0),
        loc=(-140, 160),
    )
    nt.links.new(noise.outputs["Fac"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.40, 0.51, loc=(-140, -20))
    nt.links.new(noise.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-140, -200)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Metallic",), 0.88)
    return mat


def _build_steel_blade(local_root: Any = None) -> Any:
    """Mirror-honed stainless chef knife steel ((0.84, 0.86, 0.89), Metallic 1.0, Rough 0.09, Anisotropic 0.55)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Steel_Blade")
    tc = _make_texcoord(nt, local_root, (-900, 0))

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-680, 0)
    mapping.inputs["Scale"].default_value = (1.0, 32.0, 32.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    grind = nt.nodes.new("ShaderNodeTexNoise")
    grind.location = (-440, 0)
    grind.inputs["Scale"].default_value = 140.0
    grind.inputs["Detail"].default_value = 5.0
    nt.links.new(mapping.outputs["Vector"], grind.inputs["Vector"])

    _set_bsdf(bsdf, ("Base Color",), (0.84, 0.86, 0.89, 1.0))
    _set_bsdf(bsdf, ("Metallic",), 1.0)
    _set_bsdf(bsdf, ("Anisotropic",), 0.55)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.14)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.04)

    mr_r = _map_range(nt, 0.0, 1.0, 0.07, 0.11, loc=(-140, 0))
    nt.links.new(grind.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-140, -180)
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.00008
    nt.links.new(grind.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_clinical_heart(local_root: Any = None) -> Any:
    """
    Wet anatomical myocardium ((0.46, 0.09, 0.11), SSS 0.48, Radius (1.0, 0.24, 0.14),
    Rough 0.26, Coat 0.80, Coat Rough 0.08, Coat IOR 1.42, subtle vessel bump) — ZERO blood pools.
    """
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Clinical_Heart")
    tc = _make_texcoord(nt, local_root, (-960, 0))

    # Organic myocardium tone & coronary vessel striation
    noise_tissue = nt.nodes.new("ShaderNodeTexNoise")
    noise_tissue.location = (-680, 160)
    noise_tissue.inputs["Scale"].default_value = 26.0
    noise_tissue.inputs["Detail"].default_value = 7.0
    noise_tissue.inputs["Distortion"].default_value = 1.4
    nt.links.new(tc.outputs["Object"], noise_tissue.inputs["Vector"])

    vor_vessel = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_vessel.feature = "DISTANCE_TO_EDGE"
    vor_vessel.location = (-680, -100)
    vor_vessel.inputs["Scale"].default_value = 22.0
    nt.links.new(tc.outputs["Object"], vor_vessel.inputs["Vector"])

    # Narrow dark-crimson coronary capillaries along Voronoi edges
    mr_cap = _map_range(nt, 0.0, 0.09, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-440, -100))
    nt.links.new(vor_vessel.outputs["Distance"], mr_cap.inputs["Value"])

    _, c1_fac, _, _, c_myo = _mix_rgba(
        nt,
        color_a=(0.24, 0.022, 0.028, 1.0),
        color_b=(0.36, 0.045, 0.052, 1.0),
        loc=(-260, 200),
    )
    nt.links.new(noise_tissue.outputs["Fac"], c1_fac)

    _, c2_fac, c2_a, c2_b, c_final = _mix_rgba(
        nt,
        color_a=(0.14, 0.012, 0.020, 1.0),
        loc=(-40, 160),
    )
    nt.links.new(mr_cap.outputs["Result"], c2_fac)
    nt.links.new(c_myo, c2_b)
    nt.links.new(c_final, bsdf.inputs["Base Color"])

    # Subtle vessel + muscle fiber bump
    vessel_ridge = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-240, -120))
    nt.links.new(mr_cap.outputs["Result"], vessel_ridge.inputs[1])

    _, _, fa, fb, bump_h = _mix_float(nt, fac=0.35, loc=(-80, -180))
    nt.links.new(vessel_ridge.outputs["Value"], fa)
    nt.links.new(noise_tissue.outputs["Fac"], fb)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (60, -200)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(bump_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if hasattr(bsdf, "subsurface_method"):
        try:
            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception:
            try:
                bsdf.subsurface_method = "RANDOM_WALK"
            except Exception:
                pass

    _set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.30)
    _set_bsdf(bsdf, ("Subsurface Scale",), 0.010)
    _set_bsdf(bsdf, ("Subsurface Radius",), (1.0, 0.20, 0.12))
    _set_bsdf(bsdf, ("Roughness",), 0.24)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.82)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.07)
    _set_bsdf(bsdf, ("Coat IOR",), 1.42)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.48)
    return mat


def _build_clinical_bone(local_root: Any = None) -> Any:
    """Realistic Z-Anatomy sternum/rib bone (warm ivory (0.44, 0.40, 0.33), SSS 0.12, Rough 0.54)."""
    mat, nt, bsdf, _ = _new_material("Mat_BPJ_Clinical_Bone")
    tc = _make_texcoord(nt, local_root, (-920, 0))

    pores = nt.nodes.new("ShaderNodeTexNoise")
    pores.location = (-660, 120)
    pores.inputs["Scale"].default_value = 280.0
    pores.inputs["Detail"].default_value = 8.0
    pores.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], pores.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (-660, -120)
    ao.inputs["Distance"].default_value = 0.06

    _, c1_fac, _, _, c_bone = _mix_rgba(
        nt,
        color_a=(0.38, 0.34, 0.28, 1.0),
        color_b=(0.50, 0.46, 0.38, 1.0),
        loc=(-340, 160),
    )
    nt.links.new(pores.outputs["Fac"], c1_fac)

    mr_ao = _map_range(nt, 0.0, 1.0, 0.62, 1.0, loc=(-340, -120))
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    _, _, a_in, b_in, c_final = _mix_rgba(nt, blend_type="MULTIPLY", fac=0.72, loc=(-80, 140))
    nt.links.new(c_bone, a_in)
    nt.links.new(mr_ao.outputs["Result"], b_in)
    nt.links.new(c_final, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.50, 0.58, loc=(-80, -40))
    nt.links.new(pores.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -220)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(pores.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.12)
    _set_bsdf(bsdf, ("Subsurface Scale",), 0.006)
    _set_bsdf(bsdf, ("Subsurface Radius",), (1.0, 0.72, 0.45))
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.38)
    return mat


def _build_muzzle_flash(local_root: Any = None) -> Any:
    """
    Volumetric blackbody fiery orange-amber muzzle blast shader:
    `Emission Strength` keyframed `0 -> 11 -> 0` around `EV["ak47_fire"] = 28` (zero highlight clipping!),
    with `LightPath.Is Shadow Ray -> Transparent BSDF`.
    """
    mat = bpy.data.materials.get("Mat_BPJ_Muzzle_Flash")
    if mat is None:
        mat = bpy.data.materials.new(name="Mat_BPJ_Muzzle_Flash")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)

    tc = _make_texcoord(nt, local_root, (-980, 120))
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-740, 160)
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Distortion"].default_value = 1.1
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-740, -60)
    lw.inputs["Blend"].default_value = 0.45

    core_mask = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-520, -60))
    nt.links.new(lw.outputs["Facing"], core_mask.inputs[1])

    core_pow = _math(nt, "POWER", v1=1.45, use_clamp=True, loc=(-340, -60))
    nt.links.new(core_mask.outputs["Value"], core_pow.inputs[0])

    flame_dens = _math(nt, "MULTIPLY", use_clamp=True, loc=(-160, 80))
    nt.links.new(core_pow.outputs["Value"], flame_dens.inputs[0])
    nt.links.new(noise.outputs["Fac"], flame_dens.inputs[1])

    mr_temp = _map_range(nt, 0.0, 0.85, 1850.0, 4200.0, clamp=True, loc=(-160, 260))
    nt.links.new(flame_dens.outputs["Value"], mr_temp.inputs["Value"])

    bb = nt.nodes.new("ShaderNodeBlackbody")
    bb.location = (40, 260)
    nt.links.new(mr_temp.outputs["Result"], bb.inputs["Temperature"])

    val_str = nt.nodes.new("ShaderNodeValue")
    val_str.name = "FlashStrength"
    val_str.label = "FlashStrength"
    val_str.location = (-340, -260)

    f_fire = C.EV["ak47_fire"]  # 28
    _key_val(val_str.outputs[0], 1, 0.0)
    _key_val(val_str.outputs[0], f_fire - 2, 0.0)
    _key_val(val_str.outputs[0], f_fire, 11.0)
    _key_val(val_str.outputs[0], f_fire + 3, 9.0)
    _key_val(val_str.outputs[0], f_fire + 8, 4.2)
    _key_val(val_str.outputs[0], f_fire + 16, 1.2)
    _key_val(val_str.outputs[0], f_fire + 26, 0.0)
    _key_val(val_str.outputs[0], C.TOTAL_FRAMES, 0.0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (240, 140)
    nt.links.new(bb.outputs["Color"], em.inputs["Color"])
    nt.links.new(val_str.outputs[0], em.inputs["Strength"])

    # Alpha gated by active FlashStrength so mesh is 100% invisible when FlashStrength == 0
    is_lit = _map_range(nt, 0.0, 1.0, 0.0, 1.0, clamp=True, loc=(-120, -260))
    nt.links.new(val_str.outputs[0], is_lit.inputs["Value"])

    alpha_fac = _math(nt, "MULTIPLY", use_clamp=True, loc=(60, -80))
    nt.links.new(flame_dens.outputs["Value"], alpha_fac.inputs[0])
    nt.links.new(is_lit.outputs["Result"], alpha_fac.inputs[1])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (240, -60)

    mix_flame = nt.nodes.new("ShaderNodeMixShader")
    mix_flame.location = (420, 40)
    nt.links.new(alpha_fac.outputs["Value"], mix_flame.inputs[0])
    nt.links.new(tr.outputs["BSDF"], mix_flame.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_flame.inputs[2])

    _wrap_shadow_bypass(nt, mix_flame.outputs["Shader"], out, loc=(580, 0))
    return mat


def _build_mach_cone(local_root: Any = None) -> Any:
    """Translucent cyan-white supersonic shock cone (IOR 1.04, Fresnel edge opacity 0.28, Shadow Ray -> Transparent)."""
    mat = bpy.data.materials.get("Mat_BPJ_Mach_Cone")
    if mat is None:
        mat = bpy.data.materials.new(name="Mat_BPJ_Mach_Cone")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)

    tc = _make_texcoord(nt, local_root, (-860, 160))
    vapor = nt.nodes.new("ShaderNodeTexNoise")
    vapor.location = (-600, 160)
    vapor.inputs["Scale"].default_value = 26.0
    vapor.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], vapor.inputs["Vector"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-600, -60)
    lw.inputs["Blend"].default_value = 0.24

    # Fresnel edge opacity peaking at 0.28 on grazing edges, subtle 0.03 center
    mr_op = _map_range(nt, 0.0, 1.0, 0.03, 0.28, interp="SMOOTHSTEP", clamp=True, loc=(-320, -60))
    nt.links.new(lw.outputs["Facing"], mr_op.inputs["Value"])

    mr_vap = _map_range(nt, 0.0, 1.0, 0.72, 1.0, loc=(-320, 140))
    nt.links.new(vapor.outputs["Fac"], mr_vap.inputs["Value"])

    edge_op = _math(nt, "MULTIPLY", use_clamp=True, loc=(-100, 40))
    nt.links.new(mr_op.outputs["Result"], edge_op.inputs[0])
    nt.links.new(mr_vap.outputs["Result"], edge_op.inputs[1])

    # Subtle optical refraction (IOR 1.04) blended with crisp cyan-white condensation glow
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.location = (-100, -180)
    glass.inputs["Color"].default_value = (0.86, 0.96, 1.0, 1.0)
    glass.inputs["Roughness"].default_value = 0.06
    glass.inputs["IOR"].default_value = 1.04

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (-100, -340)
    em.inputs["Color"].default_value = (0.76, 0.94, 1.0, 1.0)
    em.inputs["Strength"].default_value = 1.45

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (140, -220)
    mix_sh.inputs[0].default_value = 0.42
    nt.links.new(glass.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (140, 20)

    mix_cone = nt.nodes.new("ShaderNodeMixShader")
    mix_cone.location = (380, 0)
    nt.links.new(edge_op.outputs["Value"], mix_cone.inputs[0])
    nt.links.new(tr.outputs["BSDF"], mix_cone.inputs[1])
    nt.links.new(mix_sh.outputs["Shader"], mix_cone.inputs[2])

    _wrap_shadow_bypass(nt, mix_cone.outputs["Shader"], out, loc=(560, 0))
    return mat


def _build_laser_caliper(name: str, rgba: tuple[float, float, float, float]) -> Any:
    """Crisp diegetic minimal caliper emission (Strength 2.2, Shadow Ray -> Transparent)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (80, 60)
    em.inputs["Color"].default_value = rgba
    em.inputs["Strength"].default_value = 2.2

    _wrap_shadow_bypass(nt, em.outputs["Emission"], out, loc=(320, 0))
    return mat


def _build_plaque_obsidian() -> Any:
    """Chamfered dark obsidian callout plaque for Beat 2 f/7.1 exploded-layer showcase (`visible_shadow=False`)."""
    mat, nt, bsdf, out = _new_material("Mat_BPJ_Plaque_Obsidian")
    _set_bsdf(bsdf, ("Base Color",), (0.008, 0.012, 0.020, 1.0))
    _set_bsdf(bsdf, ("Roughness",), 0.44)
    _set_bsdf(bsdf, ("Metallic",), 0.12)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.12)
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out, loc=(440, 0))
    return mat


def _build_plaque_text_gold() -> Any:
    """Crisp champagne-gold emissive typography for Beat 2 f/7.1 exploded-layer callouts."""
    mat = bpy.data.materials.get("Mat_BPJ_Plaque_Text_Gold")
    if mat is None:
        mat = bpy.data.materials.new(name="Mat_BPJ_Plaque_Text_Gold")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (80, 60)
    em.inputs["Color"].default_value = (1.0, 0.88, 0.56, 1.0)
    em.inputs["Strength"].default_value = 1.85
    _wrap_shadow_bypass(nt, em.outputs["Emission"], out, loc=(320, 0))
    return mat


def _build_mach_ring_gold(local_root: Any = None) -> Any:
    """Hollywood cyan-gold supersonic Mach shock ring & slipstream trail for Beat 1B 3.3s bullet ride."""
    mat = bpy.data.materials.get("Mat_BPJ_Mach_Ring_Gold")
    if mat is None:
        mat = bpy.data.materials.new(name="Mat_BPJ_Mach_Ring_Gold")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-460, 140)
    lw.inputs["Blend"].default_value = 0.28

    mr_op = _map_range(nt, 0.0, 1.0, 0.05, 0.42, interp="SMOOTHSTEP", clamp=True, loc=(-200, 140))
    nt.links.new(lw.outputs["Facing"], mr_op.inputs["Value"])

    # Warm champagne-gold core blending to electric sky-cyan outer rim
    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(1.0, 0.84, 0.52, 1.0),
        color_b=(0.56, 0.90, 1.0, 1.0),
        loc=(-200, -100),
    )
    nt.links.new(lw.outputs["Facing"], c_fac)

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (100, -100)
    em.inputs["Strength"].default_value = 2.15
    nt.links.new(c_out, em.inputs["Color"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (100, 120)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (340, 20)
    nt.links.new(mr_op.outputs["Result"], mix.inputs[0])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])

    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out, loc=(540, 0))
    return mat


# ── Public API 1: Build All Episode Materials ──


def build_all_materials(local_roots: dict[str, bpy.types.Object] | None = None) -> dict[str, bpy.types.Material]:
    """
    Build and return all Blender 5.3.0 Cycles PBR + Local-Space shaders for
    `bulletproof-jacket-v17` (V17.2 Director's Cut).
    """
    roots = local_roots or {}
    stage2_fallback = _pick_root(roots, "stage2", "armor_root")

    mats: dict[str, Any] = {
        "cordura_1000d": _build_cordura_1000d(_pick_root(roots, "cordura", "cordura_1000d", "cordura_shell") or stage2_fallback),
        "ceramic_outer": _build_ceramic_outer(_pick_root(roots, "ceramic", "ceramic_plate", "ceramic_outer") or stage2_fallback),
        "ceramic_fracture_inner": _build_ceramic_fracture_inner(
            _pick_root(roots, "ceramic", "ceramic_plate", "ceramic_fracture_inner") or stage2_fallback
        ),
        "kevlar_golden": _build_kevlar_golden(_pick_root(roots, "kevlar", "kevlar_weave", "kevlar_golden") or stage2_fallback),
        "uhmwpe_backer": _build_uhmwpe_backer(_pick_root(roots, "uhmwpe", "uhmwpe_backer") or stage2_fallback),
        "trauma_foam": _build_trauma_foam(_pick_root(roots, "trauma_foam", "foam") or stage2_fallback),
        "spacer_mesh_3d": _build_spacer_mesh_3d(_pick_root(roots, "spacer_mesh", "spacer_mesh_3d", "trauma_foam") or stage2_fallback),
        "copper_jacket": _build_copper_jacket(_pick_root(roots, "copper_jacket", "bullet", "rifle_bullet")),
        "lead_core": _build_lead_core(_pick_root(roots, "lead_core", "bullet", "rifle_bullet")),
        "steel_blade": _build_steel_blade(_pick_root(roots, "steel_blade", "chef_knife", "knife")),
        "clinical_heart": _build_clinical_heart(_pick_root(roots, "heart", "clinical_heart")),
        "clinical_bone": _build_clinical_bone(_pick_root(roots, "bone", "clinical_bone", "sternum_ribs")),
        "muzzle_flash": _build_muzzle_flash(_pick_root(roots, "muzzle_flash", "muzzle")),
        "mach_cone": _build_mach_cone(_pick_root(roots, "mach_cone", "bullet", "rifle_bullet")),
        "mach_ring_gold": _build_mach_ring_gold(_pick_root(roots, "mach_cone", "bullet", "rifle_bullet")),
        "laser_caliper_cyan": _build_laser_caliper("Mat_BPJ_Laser_Caliper_Cyan", (0.14, 0.88, 1.0, 1.0)),
        "laser_caliper_red": _build_laser_caliper("Mat_BPJ_Laser_Caliper_Red", (1.0, 0.14, 0.10, 1.0)),
        "plaque_obsidian": _build_plaque_obsidian(),
        "plaque_text_gold": _build_plaque_text_gold(),
    }
    return mats


# ── Public API 2: Non-Destructive Beat 1C Chest X-Ray Peephole ──


def apply_peephole_xray_to_object(
    obj: Any,
    peephole_empty: Any,
    radius_value_name: str = "PeepholeRadius",
) -> list[Any]:
    """
    Non-destructively wrap existing material(s) on the Defender's vest/shirt/torso
    with a local-distance `MapRange(Smoothstep)` `MixShader` driven by `peephole_empty`.

    In Beat 1C (`f=270..330`), a crisp glowing cyan-rimmed circular X-Ray Peephole
    opens right through the Soldier's chest revealing the photoreal beating heart & ribs.
    On ALL other frames, `PeepholeRadius == 0.0` guarantees 100% solid opaque original materials.
    """
    if obj is None or getattr(obj, "type", None) != "MESH":
        return []

    max_radius_m = 0.115
    modified_mats: list[Any] = []

    for slot in obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue

        # Isolate shared materials so we never cut a hole into the Shooter!
        if mat.users > 1:
            mat = mat.copy()
            mat.name = f"{mat.name}_DefenderPeephole"
            slot.material = mat

        nt = mat.node_tree
        if nt.nodes.get("BPJ_Peephole_Mix") is not None:
            modified_mats.append(mat)
            continue

        out_node = next(
            (n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and getattr(n, "is_active_output", True)),
            None,
        ) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out_node is None or not out_node.inputs["Surface"].is_linked:
            continue

        existing_link = out_node.inputs["Surface"].links[0]
        existing_shader_sock = existing_link.from_socket
        nt.links.remove(existing_link)

        ox, oy = out_node.location.x, out_node.location.y

        # Local distance from peephole_empty
        tc = _make_texcoord(nt, peephole_empty, (ox - 1020, oy - 380))
        vlen = nt.nodes.new("ShaderNodeVectorMath")
        vlen.operation = "LENGTH"
        vlen.location = (ox - 820, oy - 380)
        nt.links.new(tc.outputs["Object"], vlen.inputs[0])

        # Keyframed PeepholeRadius Value node (0.0 outside Beat 1C f=270..330)
        val_rad = nt.nodes.new("ShaderNodeValue")
        val_rad.name = radius_value_name
        val_rad.label = radius_value_name
        val_rad.location = (ox - 1020, oy - 600)

        f_touch = C.EV["vest_surface_touch"]  # 270
        f_b1_end = C.BEATS["beat1"][1]        # 330
        f_b5_end = C.BEATS["beat5"][1]        # 2088

        _key_val(val_rad.outputs[0], 1, 0.0)
        _key_val(val_rad.outputs[0], f_touch, 0.0)
        for f_step in range(f_touch + 4, min(f_b1_end, f_touch + 36) + 1, 4):
            _key_val(val_rad.outputs[0], f_step, max_radius_m * C.peephole_open_factor_at(f_step))
        _key_val(val_rad.outputs[0], f_b1_end - 1, max_radius_m)
        _key_val(val_rad.outputs[0], f_b1_end, max_radius_m)
        _key_val(val_rad.outputs[0], f_b1_end + 1, 0.0)
        _key_val(val_rad.outputs[0], f_b5_end, 0.0)
        _key_val(val_rad.outputs[0], C.TOTAL_FRAMES, 0.0)

        # Strict gate: 0.0 when PeepholeRadius == 0.0 => 100% solid opaque on all other frames
        mr_open = _map_range(nt, 0.0005, 0.004, 0.0, 1.0, interp="LINEAR", clamp=True, loc=(ox - 800, oy - 640))
        nt.links.new(val_rad.outputs[0], mr_open.inputs["Value"])

        # Smoothstep hole cutout with guaranteed From Min < From Max
        r_outer = _math(nt, "MAXIMUM", v1=0.0002, loc=(ox - 800, oy - 480))
        nt.links.new(val_rad.outputs[0], r_outer.inputs[0])

        r_sub = _math(nt, "SUBTRACT", v1=0.009, loc=(ox - 640, oy - 480))
        nt.links.new(r_outer.outputs["Value"], r_sub.inputs[0])

        r_inner = _math(nt, "MAXIMUM", v1=0.0, loc=(ox - 480, oy - 480))
        nt.links.new(r_sub.outputs["Value"], r_inner.inputs[0])

        mr_cut = _map_range(nt, 0.0, 0.092, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(ox - 300, oy - 400))
        nt.links.new(vlen.outputs["Value"], mr_cut.inputs["Value"])
        nt.links.new(r_inner.outputs["Value"], mr_cut.inputs["From Min"])
        nt.links.new(r_outer.outputs["Value"], mr_cut.inputs["From Max"])

        # Invert so inside hole = 1.0, outside = 0.0, then multiply by active gate `mr_open`
        hole_raw = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-120 + ox, oy - 400))
        nt.links.new(mr_cut.outputs["Result"], hole_raw.inputs[1])

        hole_fac = _math(nt, "MULTIPLY", use_clamp=True, loc=(40 + ox, oy - 400))
        nt.links.new(hole_raw.outputs["Value"], hole_fac.inputs[0])
        nt.links.new(mr_open.outputs["Result"], hole_fac.inputs[1])

        # Crisp glowing cyan rim ring right around `dist == PeepholeRadius`
        rim_diff = _math(nt, "SUBTRACT", loc=(ox - 620, oy - 720))
        nt.links.new(vlen.outputs["Value"], rim_diff.inputs[0])
        nt.links.new(val_rad.outputs[0], rim_diff.inputs[1])

        rim_abs = _math(nt, "ABSOLUTE", loc=(ox - 460, oy - 720))
        nt.links.new(rim_diff.outputs["Value"], rim_abs.inputs[0])

        mr_rim = _map_range(nt, 0.0, 0.0065, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(ox - 300, oy - 720))
        nt.links.new(rim_abs.outputs["Value"], mr_rim.inputs["Value"])

        rim_band = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(ox - 120, oy - 720))
        nt.links.new(mr_rim.outputs["Result"], rim_band.inputs[1])

        rim_gated = _math(nt, "MULTIPLY", use_clamp=True, loc=(ox + 40, oy - 720))
        nt.links.new(rim_band.outputs["Value"], rim_gated.inputs[0])
        nt.links.new(mr_open.outputs["Result"], rim_gated.inputs[1])

        rim_str = _math(nt, "MULTIPLY", v1=4.2, loc=(ox + 180, oy - 720))
        nt.links.new(rim_gated.outputs["Value"], rim_str.inputs[0])

        em_rim = nt.nodes.new("ShaderNodeEmission")
        em_rim.location = (ox + 340, oy - 620)
        em_rim.inputs["Color"].default_value = (0.12, 0.88, 1.0, 1.0)
        nt.links.new(rim_str.outputs["Value"], em_rim.inputs["Strength"])

        add_rim = nt.nodes.new("ShaderNodeAddShader")
        add_rim.location = (ox + 340, oy - 240)
        nt.links.new(existing_shader_sock, add_rim.inputs[0])
        nt.links.new(em_rim.outputs["Emission"], add_rim.inputs[1])

        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.location = (ox + 340, oy - 420)

        # Fac = 0.0 -> Existing BSDF (+0 rim when closed); Fac = 1.0 -> Transparent BSDF inside hole
        mix_peep = nt.nodes.new("ShaderNodeMixShader")
        mix_peep.name = "BPJ_Peephole_Mix"
        mix_peep.location = (ox + 540, oy - 220)
        nt.links.new(hole_fac.outputs["Value"], mix_peep.inputs[0])
        nt.links.new(add_rim.outputs["Shader"], mix_peep.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix_peep.inputs[2])

        out_node.location = (ox + 740, oy - 220)
        nt.links.new(mix_peep.outputs["Shader"], out_node.inputs["Surface"])
        modified_mats.append(mat)

    return modified_mats


# ── Public API 3: Non-Destructive PKO Studio 4K Character Material Polish ──


_EYE_GLASS_TOKENS = ("eye", "cornea", "sclera", "iris", "lash", "glass", "goggle", "visor", "lens", "ocular")
_EYE_SHADOW_TOKENS = ("eye", "cornea", "lash", "eyelash")
_SKIN_TOKENS = ("skin", "head", "face", "hand", "arm", "body", "neck", "ear", "human")
_NON_SKIN_TOKENS = (
    "eye", "lash", "tooth", "teeth", "mouth", "tongue", "hair", "beard", "brow",
    "vest", "plate", "helmet", "boot", "shoe", "glove", "cloth", "shirt", "pant",
    "uniform", "glass", "goggle", "visor", "pouch", "belt", "strap", "gear", "gun", "rifle",
)


def _collect_mesh_objects(root_obj: Any) -> list[Any]:
    """Collect all MESH objects under an Object, Collection, or iterable."""
    if root_obj is None:
        return []
    meshes: list[Any] = []
    seen: set[int] = set()

    def _visit(o: Any) -> None:
        if o is None or id(o) in seen:
            return
        seen.add(id(o))
        if hasattr(o, "all_objects"):  # bpy.types.Collection
            for child in o.all_objects:
                _visit(child)
            return
        if isinstance(o, (list, tuple, set)):
            for child in o:
                _visit(child)
            return
        if getattr(o, "type", None) == "MESH":
            meshes.append(o)
        for child in getattr(o, "children", ()):
            _visit(child)

    _visit(root_obj)
    return meshes


def _find_principled_nodes(nt: Any, visited: set[int] | None = None) -> list[tuple[Any, Any]]:
    """Recursively locate all Principled BSDF nodes (copying shared ShaderNodeGroups first)."""
    if visited is None:
        visited = set()
    if nt is None or id(nt) in visited:
        return []
    visited.add(id(nt))
    found: list[tuple[Any, Any]] = []
    for node in nt.nodes:
        if node.type == "BSDF_PRINCIPLED":
            found.append((nt, node))
        elif node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
            if node.node_tree.users > 1:
                node.node_tree = node.node_tree.copy()
            found.extend(_find_principled_nodes(node.node_tree, visited))
    return found


def _insert_skin_agx_grade(nt: Any, bsdf: Any) -> None:
    """
    Insert AgX-safe warm skin grading (`Gamma(1.16) -> HSV(0.495, 1.16, 0.84)`)
    into `bsdf.inputs["Base Color"]`, preserving any existing 4K image texture.
    """
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return

    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.name = "BPJ_SkinGamma"
    gamma.location = (bsdf.location.x - 420, bsdf.location.y + 200)
    gamma.inputs["Gamma"].default_value = 1.16

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.name = "BPJ_SkinWarmHSV"
    hsv.location = (bsdf.location.x - 230, bsdf.location.y + 200)
    hsv.inputs["Hue"].default_value = 0.495
    hsv.inputs["Saturation"].default_value = 1.18
    hsv.inputs["Value"].default_value = 0.72

    if bc_in.is_linked:
        src_sock = bc_in.links[0].from_socket
        nt.links.remove(bc_in.links[0])
        nt.links.new(src_sock, gamma.inputs["Color"])
    else:
        gamma.inputs["Color"].default_value = tuple(bc_in.default_value)

    nt.links.new(gamma.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bc_in)


def _insert_subtle_cycles_ao(nt: Any, bsdf: Any, ao_fac: float = 0.40, ao_dist: float = 0.14) -> None:
    """Multiply subtle Cycles Ambient Occlusion into `bsdf.inputs["Base Color"]`."""
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.name = "BPJ_CyclesAO"
    ao.samples = 8
    ao.location = (bsdf.location.x - 520, bsdf.location.y + 420)
    ao.inputs["Distance"].default_value = float(ao_dist)

    mr_ao = _map_range(nt, 0.0, 1.0, 0.62, 1.0, clamp=True, loc=(bsdf.location.x - 340, bsdf.location.y + 420))
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    _, _, a_in, b_in, out_rgba = _mix_rgba(
        nt,
        blend_type="MULTIPLY",
        fac=ao_fac,
        clamp_result=True,
        loc=(bsdf.location.x - 140, bsdf.location.y + 340),
    )

    if bc_in.is_linked:
        src_sock = bc_in.links[0].from_socket
        nt.links.remove(bc_in.links[0])
        nt.links.new(src_sock, a_in)
    else:
        a_in.default_value = tuple(bc_in.default_value)

    nt.links.new(mr_ao.outputs["Result"], b_in)
    nt.links.new(out_rgba, bc_in)


def polish_pko_character_materials(root_obj: Any) -> int:
    """
    Preserve PKO Studio's real 4K textures on skin/vest/helmet/boots while adding:
      - AgX-safe warm skin grading (`Gamma 1.16 -> HSV(0.495, 1.16, 0.84)`) + SSS
        (only when `Base Color` exists on the Principled BSDF),
      - Subtle Cycles Ambient Occlusion crevice shading on opaque character gear & skin,
      - `LightPath.Is Shadow Ray -> Transparent BSDF` bypass on glasses/visors/eyes
        plus `visible_shadow = False` on eyeball/lash meshes.

    Returns the count of unique materials polished.
    """
    meshes = _collect_mesh_objects(root_obj)
    polished_ids: set[int] = set()

    for mesh_obj in meshes:
        obj_tag = mesh_obj.name.lower()
        if any(tok in obj_tag for tok in _EYE_SHADOW_TOKENS):
            try:
                mesh_obj.visible_shadow = False
            except Exception:
                pass

        for slot in mesh_obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if id(mat) in polished_ids or mat.get("bpj_pko_polished", False):
                continue

            polished_ids.add(id(mat))
            mat["bpj_pko_polished"] = True

            nt = mat.node_tree
            tag = f"{obj_tag} {mat.name.lower()}"
            bsdfs = _find_principled_nodes(nt)

            # Detect refractive glass / goggles / visor / eye cornea
            is_eye_or_glass = any(tok in tag for tok in _EYE_GLASS_TOKENS)
            if not is_eye_or_glass:
                for _sub_nt, b in bsdfs:
                    tr_in = b.inputs.get("Transmission Weight") or b.inputs.get("Transmission")
                    if tr_in is not None and not tr_in.is_linked and float(tr_in.default_value) > 0.35:
                        is_eye_or_glass = True
                        break
                if any(n.type in ("BSDF_GLASS", "BSDF_REFRACTION") for n in nt.nodes):
                    is_eye_or_glass = True

            if is_eye_or_glass:
                if nt.nodes.get("BPJ_ShadowBypass") is None:
                    out_node = next(
                        (n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and getattr(n, "is_active_output", True)),
                        None,
                    ) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
                    if out_node is not None and out_node.inputs["Surface"].is_linked:
                        lnk = out_node.inputs["Surface"].links[0]
                        src = lnk.from_socket
                        nt.links.remove(lnk)
                        _wrap_shadow_bypass(nt, src, out_node, loc=(out_node.location.x + 180, out_node.location.y))
                        out_node.location.x += 360
                continue

            # Detect skin vs tactical gear (vest/helmet/boots/uniform)
            is_skin = any(tok in tag for tok in _SKIN_TOKENS) and not any(tok in tag for tok in _NON_SKIN_TOKENS)

            for sub_nt, bsdf in bsdfs:
                has_base_color = bsdf.inputs.get("Base Color") is not None
                if is_skin and has_base_color:
                    _insert_skin_agx_grade(sub_nt, bsdf)
                    _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.28, ao_dist=0.10)
                    if hasattr(bsdf, "subsurface_method"):
                        try:
                            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                        except Exception:
                            try:
                                bsdf.subsurface_method = "RANDOM_WALK"
                            except Exception:
                                pass
                    r_in = bsdf.inputs.get("Roughness")
                    if r_in is not None and not r_in.is_linked:
                        r_in.default_value = 0.44
                    sp_in = bsdf.inputs.get("Specular IOR Level") or bsdf.inputs.get("Specular")
                    if sp_in is not None and not sp_in.is_linked:
                        sp_in.default_value = 0.42
                    sss_in = bsdf.inputs.get("Subsurface Weight") or bsdf.inputs.get("Subsurface")
                    if sss_in is not None and not sss_in.is_linked:
                        sss_in.default_value = 0.28
                    _set_bsdf(bsdf, ("Subsurface Scale",), 0.008)
                    _set_bsdf(bsdf, ("Subsurface Radius",), (1.0, 0.35, 0.20))
                elif has_base_color:
                    # Tactical vest/helmet/boots/uniform: preserve 4K PBR maps + subtle Cycles crevice AO
                    _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.42, ao_dist=0.16)

    return len(polished_ids)


# ── Public API 4: Photoreal Blendkit Anatomical Heart Wet-Pericardium Polish ──


def polish_blendkit_heart_materials(root_obj: Any) -> int:
    """
    Preserve Blendkit anatomical human heart (`652dce3c-92cc-4c9c-acce-81c765d810d3`)'s real 4K
    artist textures (branching blue coronary veins, red arteries, epicardial yellow fat pad,
    striated myocardium) while injecting wet pericardial Clearcoat (`0.88`, Rough `0.055`, IOR `1.42`),
    organic `Random Walk (Skin)` SSS (`0.26`), and subtle Cycles crevice AO (`0.28`).
    """
    meshes = _collect_mesh_objects(root_obj)
    polished_ids: set[int] = set()

    for mesh_obj in meshes:
        for slot in mesh_obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if id(mat) in polished_ids or mat.get("bpj_heart_polished", False):
                continue
            polished_ids.add(id(mat))
            mat["bpj_heart_polished"] = True

            for sub_nt, bsdf in _find_principled_nodes(mat.node_tree):
                if bsdf.inputs.get("Base Color") is not None:
                    _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.28, ao_dist=0.04)
                if hasattr(bsdf, "subsurface_method"):
                    try:
                        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                    except Exception:
                        try:
                            bsdf.subsurface_method = "RANDOM_WALK"
                        except Exception:
                            pass
                _set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.26)
                _set_bsdf(bsdf, ("Subsurface Scale",), 0.008)
                _set_bsdf(bsdf, ("Subsurface Radius",), (1.0, 0.22, 0.14))
                r_in = bsdf.inputs.get("Roughness")
                if r_in is not None and not r_in.is_linked:
                    r_in.default_value = 0.24
                _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.88)
                _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.055)
                _set_bsdf(bsdf, ("Coat IOR",), 1.42)
                _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.52)

    return len(polished_ids)
