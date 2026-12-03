"""
chip_materials.py — Blender 5.3.0 Cycles PBR & Local-Space Shader Library for
`impossible-ai-chip`: "Why Is This AI Chip Almost Impossible to Copy?"
(V17 Hybrid Photoreal 4K `@zackdfilms × @shirusekaii`).

Implements:
  1. `build_all_materials(local_roots)` — Complete dictionary of 19 photorealistic &
     animated local-space Cycles shaders bound to `TexCoord.Object` on prop local empties.
  2. `make_ai_block_material(slug, srgb, root_empty)` — Anodized/satin AI cargo block
     shader builder (`Metallic=0.35, Roughness=0.28, Coat=0.65`) for the 6 CUDA cargo blocks.

Blender 5.3.0 safety rules enforced throughout:
  - `ShaderNodeMix` strictly indexed by socket position (NEVER filtered by `.type == "VALUE"`):
      * RGBA:  `inputs[0]` (Factor), `inputs[6]` (A), `inputs[7]` (B) -> `outputs[2]` (Result)
      * FLOAT: `inputs[0]` (Factor), `inputs[2]` (A), `inputs[3]` (B) -> `outputs[0]` (Result)
  - 100% of procedural coordinates (`TexCoord.Object`) bound to local root Empties passed in
    `local_roots` (with safe fallback Empty if missing) — NEVER World `Geometry.Position`.
  - All glass/transparent/beam materials (`Transmission > 0.5` or translucent cones) route
    `LightPath.Is Shadow Ray -> MixShader(..., Transparent BSDF)` so interiors stay illuminated.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import chip_contract as C  # noqa: E402

try:
    import cc0_assets  # type: ignore[import-not-found]
except Exception:  # noqa: BLE001
    cc0_assets = None  # type: ignore[assignment]


# ── Internal Color & Blender 5.3.0 Shader Graph Helpers ──


def _srgb_c_to_lin(c: float) -> float:
    """Exact IEC 61966-2-1 sRGB channel to linear conversion."""
    c_clamped = max(0.0, min(1.0, float(c)))
    if c_clamped <= 0.04045:
        return c_clamped / 12.92
    return ((c_clamped + 0.055) / 1.055) ** 2.4


def _srgb_to_lin_rgba(
    r: float,
    g: float,
    b: float,
    a: float = 1.0,
) -> tuple[float, float, float, float]:
    return (_srgb_c_to_lin(r), _srgb_c_to_lin(g), _srgb_c_to_lin(b), float(a))


def _ensure_fallback_root() -> Any:
    """Create or reuse a hidden origin Empty so `TexCoord.Object` always has an explicit local root."""
    name = "Chip_ShaderOrigin_Fallback"
    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_type = "PLAIN_AXES"
        obj.empty_display_size = 0.02
        obj.hide_render = True
        obj.hide_viewport = True
        if bpy.context.scene is not None:
            bpy.context.scene.collection.objects.link(obj)
    return obj


def _pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first non-None local root Empty matching `keys`, or a safe hidden fallback Empty."""
    if local_roots:
        for k in keys:
            obj = local_roots.get(k)
            if obj is not None:
                return obj
        for fallback_key in ("workbench", "stage1", "root"):
            obj = local_roots.get(fallback_key)
            if obj is not None:
                return obj
    return _ensure_fallback_root()


def _new_material(name: str) -> tuple[Any, Any, Any, Any]:
    """Create (or reset) a clean node-based Principled Cycles material."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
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


def _make_texcoord(nt: Any, local_obj: Any = None, loc: tuple[float, float] = (-980, 0)) -> Any:
    """Create a `ShaderNodeTexCoord` bound strictly to `local_obj` (or fallback Empty) for Object space."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = loc
    tc.object = local_obj if local_obj is not None else _ensure_fallback_root()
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


def _wrap_shadow_bypass(nt: Any, shader_sock: Any, out_node: Any, loc: tuple[float, float] = (480, 0)) -> Any:
    """Route `LightPath.Is Shadow Ray -> MixShader(shader, Transparent BSDF)` into `out_node.Surface`."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (loc[0] - 200, loc[1] + 180)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (loc[0] - 200, loc[1] - 120)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = loc
    mix.name = "Chip_ShadowBypass"
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
    nt.links.new(shader_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    return mix


def _grid_axis_mask(
    nt: Any,
    coord_sock: Any,
    period_m: float,
    half_width_m: float,
    feather_m: float,
    loc: tuple[float, float] = (-500, 0),
) -> Any:
    """
    Anti-aliased periodic ruler line mask `1.0` inside `[-half_width_m, +half_width_m]`
    every `period_m` meters along `coord_sock` (`0.0` outside).
    Computes `dist = abs(fract(coord / period + 0.5) - 0.5) * period`.
    """
    x0, y0 = loc
    inv_p = 1.0 / max(1e-6, period_m)
    div = _math(nt, "MULTIPLY", v1=inv_p, loc=(x0, y0))
    nt.links.new(coord_sock, div.inputs[0])

    shift = _math(nt, "ADD", v1=0.5, loc=(x0 + 150, y0))
    nt.links.new(div.outputs["Value"], shift.inputs[0])

    frac = _math(nt, "FRACT", loc=(x0 + 300, y0))
    nt.links.new(shift.outputs["Value"], frac.inputs[0])

    centered = _math(nt, "SUBTRACT", v1=0.5, loc=(x0 + 450, y0))
    nt.links.new(frac.outputs["Value"], centered.inputs[0])

    absv = _math(nt, "ABSOLUTE", loc=(x0 + 600, y0))
    nt.links.new(centered.outputs["Value"], absv.inputs[0])

    dist_m = _math(nt, "MULTIPLY", v1=period_m, loc=(x0 + 750, y0))
    nt.links.new(absv.outputs["Value"], dist_m.inputs[0])

    mr = _map_range(
        nt,
        from_min=max(0.0, half_width_m - feather_m),
        from_max=half_width_m + feather_m,
        to_min=1.0,
        to_max=0.0,
        interp="SMOOTHSTEP",
        clamp=True,
        loc=(x0 + 910, y0),
    )
    nt.links.new(dist_m.outputs["Value"], mr.inputs["Value"])
    return mr.outputs["Result"]


# ── Individual Material Builders ──


def _build_desk_wood(local_root: Any) -> Any:
    """
    1. `"desk_wood"`: Warm oak workbench (`wood_table_worn_001` 2K box-projected PBR +
       warm satin coat `Coat=0.25, Roughness=0.38`), with rich procedural oak grain fallback if offline.
    """
    mat_name = "Mat_Chip_Desk_Wood"
    pbr_id = C.ASSET_IDS.get("desk_wood_pbr", "wood_table_worn_001")
    if cc0_assets is not None:
        try:
            existing = bpy.data.materials.get(mat_name)
            if existing is not None:
                bpy.data.materials.remove(existing, do_unlink=True)
            maps = cc0_assets.fetch_polyhaven_pbr(asset_id=pbr_id, res="2k")
            mat = cc0_assets.build_pbr_material(
                name=mat_name,
                maps=maps,
                scale=1.15,
                box_projection=True,
                box_blend=0.25,
                normal_strength=0.75,
                roughness_mult=1.0,
                tint_rgba=(1.04, 0.96, 0.88, 1.0),
                coord_object=local_root,
            )
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                # Blend PBR roughness toward crisp satin 0.38 so highlights roll cleanly
                r_sock = bsdf.inputs.get("Roughness")
                if r_sock is not None and r_sock.is_linked:
                    prev_sock = r_sock.links[0].from_socket
                    nt.links.remove(r_sock.links[0])
                    _, _, r_a, _, r_out = _mix_float(
                        nt, fac=0.55, val_a=0.38, val_b=0.38, clamp_result=True, loc=(120, -140)
                    )
                    nt.links.new(prev_sock, r_a)
                    nt.links.new(r_out, r_sock)
                else:
                    _set_bsdf(bsdf, ("Roughness",), 0.38)
                _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
                _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.16)
                _set_bsdf(bsdf, ("Coat IOR",), 1.50)
            return mat
        except Exception as exc:  # noqa: BLE001
            print(f"[chip_materials] Offline/fallback procedural oak for {pbr_id!r}: {exc}")

    # Graceful Procedural Warm Satin Oak Fallback (100% bound to local_root)
    mat, nt, bsdf, _ = _new_material(mat_name)
    tc = _make_texcoord(nt, local_root, (-1100, 0))

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-900, 0)
    mapping.inputs["Scale"].default_value = (1.6, 9.5, 4.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    wave_grain = nt.nodes.new("ShaderNodeTexWave")
    wave_grain.wave_type = "BANDS"
    wave_grain.bands_direction = "Y"
    wave_grain.wave_profile = "SIN"
    wave_grain.location = (-680, 140)
    wave_grain.inputs["Scale"].default_value = 6.5
    wave_grain.inputs["Distortion"].default_value = 5.2
    wave_grain.inputs["Detail"].default_value = 6.0
    wave_grain.inputs["Detail Roughness"].default_value = 0.62
    nt.links.new(mapping.outputs["Vector"], wave_grain.inputs["Vector"])

    pores = nt.nodes.new("ShaderNodeTexNoise")
    pores.location = (-680, -120)
    pores.inputs["Scale"].default_value = 85.0
    pores.inputs["Detail"].default_value = 8.0
    pores.inputs["Roughness"].default_value = 0.68
    nt.links.new(mapping.outputs["Vector"], pores.inputs["Vector"])

    _, _, fa, fb, grain_h = _mix_float(nt, fac=0.28, loc=(-420, 20))
    nt.links.new(wave_grain.outputs["Fac"], fa)
    nt.links.new(pores.outputs["Fac"], fb)

    _, c_fac, _, _, c_oak = _mix_rgba(
        nt,
        color_a=(0.24, 0.135, 0.068, 1.0),
        color_b=(0.42, 0.255, 0.135, 1.0),
        loc=(-140, 160),
    )
    nt.links.new(grain_h, c_fac)
    nt.links.new(c_oak, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.34, 0.42, loc=(-140, -20))
    nt.links.new(grain_h, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-140, -200)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(grain_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.16)
    _set_bsdf(bsdf, ("Coat IOR",), 1.50)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.46)
    return mat


def _build_cutting_mat(local_root: Any) -> Any:
    """
    2. `"cutting_mat"`: Signature `@shirusekaii` sky-blue self-healing cutting mat
       (`sRGB #5889b0`, `Roughness=0.58, IOR=1.49` VDI-30 micro-pebble bump bound to `local_roots["mat"]`)
       WITH crisp procedural `1.0 cm` (`0.01 m`) and bold `5.0 cm` (`0.05 m`) white/pale-cyan ruler grid lines
       along local X & Y!
    """
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Cutting_Mat")
    tc = _make_texcoord(nt, local_root, (-1750, 0))

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1540, 260)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Minor 1.0 cm (0.01 m) pale-cyan/white sub-grid lines (~0.24 mm wide)
    gx_1cm = _grid_axis_mask(nt, sep.outputs["X"], period_m=0.01, half_width_m=0.00012, feather_m=0.00005, loc=(-1340, 440))
    gy_1cm = _grid_axis_mask(nt, sep.outputs["Y"], period_m=0.01, half_width_m=0.00012, feather_m=0.00005, loc=(-1340, 250))
    grid_1cm = _math(nt, "MAXIMUM", use_clamp=True, loc=(-240, 360))
    nt.links.new(gx_1cm, grid_1cm.inputs[0])
    nt.links.new(gy_1cm, grid_1cm.inputs[1])

    # Major 5.0 cm (0.05 m) bold white ruler grid lines (~0.52 mm wide)
    gx_5cm = _grid_axis_mask(nt, sep.outputs["X"], period_m=0.05, half_width_m=0.00026, feather_m=0.00006, loc=(-1340, 40))
    gy_5cm = _grid_axis_mask(nt, sep.outputs["Y"], period_m=0.05, half_width_m=0.00026, feather_m=0.00006, loc=(-1340, -150))
    grid_5cm = _math(nt, "MAXIMUM", use_clamp=True, loc=(-240, -40))
    nt.links.new(gx_5cm, grid_5cm.inputs[0])
    nt.links.new(gy_5cm, grid_5cm.inputs[1])

    # Gate lines strictly to horizontal top/bottom mat faces (`|Normal.Z| > 0.75`) so side bevels stay clean
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-600, 580)
    nt.links.new(tc.outputs["Normal"], sep_n.inputs["Vector"])
    abs_nz = _math(nt, "ABSOLUTE", loc=(-430, 580))
    nt.links.new(sep_n.outputs["Z"], abs_nz.inputs[0])
    top_gate = _map_range(nt, 0.70, 0.88, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-260, 580))
    nt.links.new(abs_nz.outputs["Value"], top_gate.inputs["Value"])

    # VDI-30 self-healing PVC micro-pebble texture (`Noise 620` + `Voronoi Smooth F1 1100`)
    noise_vdi = nt.nodes.new("ShaderNodeTexNoise")
    noise_vdi.location = (-920, -380)
    noise_vdi.inputs["Scale"].default_value = 620.0
    noise_vdi.inputs["Detail"].default_value = 9.0
    noise_vdi.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise_vdi.inputs["Vector"])

    vor_vdi = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_vdi.feature = "SMOOTH_F1"
    vor_vdi.location = (-920, -600)
    vor_vdi.inputs["Scale"].default_value = 1100.0
    if "Smoothness" in vor_vdi.inputs:
        vor_vdi.inputs["Smoothness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], vor_vdi.inputs["Vector"])

    _, _, p_a, p_b, pebble_h = _mix_float(nt, fac=0.42, loc=(-620, -480))
    nt.links.new(noise_vdi.outputs["Fac"], p_a)
    nt.links.new(vor_vdi.outputs["Distance"], p_b)

    # Base sky-blue `#5889b0` = sRGB (0.3451, 0.5373, 0.6902) with subtle micro-pebble variation
    base_blue_lo = _srgb_to_lin_rgba(0.330, 0.520, 0.672)
    base_blue_hi = _srgb_to_lin_rgba(0.360, 0.554, 0.708)
    minor_line_col = _srgb_to_lin_rgba(0.76, 0.90, 0.96)   # Crisp pale-cyan 1.0 cm sub-grid
    major_line_col = _srgb_to_lin_rgba(0.95, 0.98, 1.00)   # Crisp silk-screened white 5.0 cm grid

    _, f_base, _, _, c_mat_base = _mix_rgba(nt, color_a=base_blue_lo, color_b=base_blue_hi, loc=(-340, -340))
    nt.links.new(pebble_h, f_base)

    minor_masked = _math(nt, "MULTIPLY", v1=0.58, use_clamp=True, loc=(-60, 340))
    nt.links.new(grid_1cm.outputs["Value"], minor_masked.inputs[0])
    minor_top = _math(nt, "MULTIPLY", use_clamp=True, loc=(100, 340))
    nt.links.new(minor_masked.outputs["Value"], minor_top.inputs[0])
    nt.links.new(top_gate.outputs["Result"], minor_top.inputs[1])

    major_masked = _math(nt, "MULTIPLY", v1=0.92, use_clamp=True, loc=(-60, -20))
    nt.links.new(grid_5cm.outputs["Value"], major_masked.inputs[0])
    major_top = _math(nt, "MULTIPLY", use_clamp=True, loc=(100, -20))
    nt.links.new(major_masked.outputs["Value"], major_top.inputs[0])
    nt.links.new(top_gate.outputs["Result"], major_top.inputs[1])

    _, f_min, a_min, _, c_with_1cm = _mix_rgba(nt, color_b=minor_line_col, loc=(-40, 160))
    nt.links.new(minor_top.outputs["Value"], f_min)
    nt.links.new(c_mat_base, a_min)

    _, f_maj, a_maj, _, c_final = _mix_rgba(nt, color_b=major_line_col, loc=(140, 160))
    nt.links.new(major_top.outputs["Value"], f_maj)
    nt.links.new(c_with_1cm, a_maj)
    nt.links.new(c_final, bsdf.inputs["Base Color"])

    # Printed ink is slightly smoother (`Roughness 0.44`) than VDI-30 matte PVC (`Roughness 0.58`)
    mr_r = _map_range(nt, 0.0, 1.0, 0.55, 0.61, loc=(-320, -480))
    nt.links.new(pebble_h, mr_r.inputs["Value"])
    _, f_ink_r, r_mat_in, _, r_final = _mix_float(nt, val_b=0.44, clamp_result=True, loc=(40, -240))
    nt.links.new(major_top.outputs["Value"], f_ink_r)
    nt.links.new(mr_r.outputs["Result"], r_mat_in)
    nt.links.new(r_final, bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -480)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.00045
    nt.links.new(pebble_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("IOR",), 1.49)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.06)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.32)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.42)
    return mat


def _build_pegboard(local_root: Any) -> Any:
    """3a. `"pegboard"`: Warm cream-maple perforated pegboard (`Base (0.76, 0.68, 0.54)`, `Roughness=0.55`)."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Pegboard")
    tc = _make_texcoord(nt, local_root, (-920, 0))

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-720, 0)
    mapping.inputs["Scale"].default_value = (2.5, 2.5, 6.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    fiber = nt.nodes.new("ShaderNodeTexNoise")
    fiber.location = (-480, 100)
    fiber.inputs["Scale"].default_value = 140.0
    fiber.inputs["Detail"].default_value = 7.0
    fiber.inputs["Roughness"].default_value = 0.65
    nt.links.new(mapping.outputs["Vector"], fiber.inputs["Vector"])

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.72, 0.64, 0.50, 1.0),
        color_b=(0.80, 0.72, 0.58, 1.0),
        loc=(-140, 140),
    )
    nt.links.new(fiber.outputs["Fac"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.52, 0.58, loc=(-140, -30))
    nt.links.new(fiber.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-140, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(fiber.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.10)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.28)
    return mat


def _build_mint_wall(local_root: Any) -> Any:
    """3b. `"mint_wall"`: Warm mint-sage plaster workshop wall (`Base (0.58, 0.72, 0.67)`, `Roughness=0.72`)."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Mint_Wall")
    tc = _make_texcoord(nt, local_root, (-860, 0))

    stucco = nt.nodes.new("ShaderNodeTexNoise")
    stucco.location = (-560, 60)
    stucco.inputs["Scale"].default_value = 95.0
    stucco.inputs["Detail"].default_value = 6.0
    stucco.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], stucco.inputs["Vector"])

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.55, 0.69, 0.64, 1.0),
        color_b=(0.61, 0.75, 0.70, 1.0),
        loc=(-160, 120),
    )
    nt.links.new(stucco.outputs["Fac"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.69, 0.75, loc=(-160, -40))
    nt.links.new(stucco.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -200)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(stucco.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_screw_bin_yellow(local_root: Any) -> Any:
    """4. `"screw_bin_yellow"`: Tactile VDI-30 pebbled yellow workshop bin (`Base (0.88, 0.62, 0.08)`, `Roughness=0.36, Coat=0.15`)."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Screw_Bin_Yellow")
    tc = _make_texcoord(nt, local_root, (-920, 0))

    n_peb = nt.nodes.new("ShaderNodeTexNoise")
    n_peb.location = (-640, 120)
    n_peb.inputs["Scale"].default_value = 540.0
    n_peb.inputs["Detail"].default_value = 9.0
    n_peb.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_peb.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.location = (-640, -120)
    vor.inputs["Scale"].default_value = 980.0
    if "Smoothness" in vor.inputs:
        vor.inputs["Smoothness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    _, _, fa, fb, peb_h = _mix_float(nt, fac=0.40, loc=(-380, 0))
    nt.links.new(n_peb.outputs["Fac"], fa)
    nt.links.new(vor.outputs["Distance"], fb)

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.84, 0.58, 0.065, 1.0),
        color_b=(0.92, 0.66, 0.095, 1.0),
        loc=(-120, 150),
    )
    nt.links.new(peb_h, c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.33, 0.39, loc=(-120, -20))
    nt.links.new(peb_h, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -200)
    bump.inputs["Strength"].default_value = 0.15
    bump.inputs["Distance"].default_value = 0.00045
    nt.links.new(peb_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("IOR",), 1.49)
    _set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.05)
    _set_bsdf(bsdf, ("Subsurface Scale",), 0.004)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.15)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.18)
    return mat


def _build_pcb_green(local_root: Any) -> Any:
    """
    5. `"pcb_green"`: Rich emerald-dark solder-mask PCB (`Base (0.018, 0.14, 0.065)`, `Roughness=0.28, Coat=0.45`)
       with subtle gold/copper micro-trace Manhattan bus pattern bound to `local_roots["gpu"]`.
    """
    mat, nt, bsdf, _ = _new_material("Mat_Chip_PCB_Green")
    tc = _make_texcoord(nt, local_root, (-1150, 0))

    # Orthogonal + Manhattan micro-trace buses via high-frequency Wave + Brick/Voronoi gating
    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.wave_profile = "SAW"
    wave_x.location = (-880, 220)
    wave_x.inputs["Scale"].default_value = 185.0
    wave_x.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], wave_x.inputs["Vector"])

    wave_y = nt.nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "Y"
    wave_y.wave_profile = "SAW"
    wave_y.location = (-880, 20)
    wave_y.inputs["Scale"].default_value = 185.0
    wave_y.inputs["Distortion"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], wave_y.inputs["Vector"])

    vor_zone = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_zone.feature = "F1"
    vor_zone.distance = "MANHATTAN"
    vor_zone.location = (-880, -200)
    vor_zone.inputs["Scale"].default_value = 58.0
    vor_zone.inputs["Randomness"].default_value = 0.85
    nt.links.new(tc.outputs["Object"], vor_zone.inputs["Vector"])

    sep_c = nt.nodes.new("ShaderNodeSeparateColor")
    sep_c.location = (-660, -200)
    nt.links.new(vor_zone.outputs["Color"], sep_c.inputs["Color"])

    dir_gate = _map_range(nt, 0.45, 0.55, 0.0, 1.0, interp="STEPPED", loc=(-480, -200))
    nt.links.new(sep_c.outputs["Red"], dir_gate.inputs["Value"])

    _, f_dir, a_wx, b_wy, trace_raw = _mix_float(nt, loc=(-480, 100))
    nt.links.new(dir_gate.outputs["Result"], f_dir)
    nt.links.new(wave_x.outputs["Fac"], a_wx)
    nt.links.new(wave_y.outputs["Fac"], b_wy)

    trace_line = _map_range(nt, 0.76, 0.86, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-280, 100))
    nt.links.new(trace_raw, trace_line.inputs["Value"])

    # Mask some regions as solid ground planes for authentic high-speed GPU routing
    bus_active = _map_range(nt, 0.25, 0.42, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-480, -380))
    nt.links.new(sep_c.outputs["Green"], bus_active.inputs["Value"])

    trace_mask = _math(nt, "MULTIPLY", use_clamp=True, loc=(-100, 100))
    nt.links.new(trace_line.outputs["Result"], trace_mask.inputs[0])
    nt.links.new(bus_active.outputs["Result"], trace_mask.inputs[1])

    # Sub-solder-mask copper/gold trace sheen vs rich emerald solder mask `(0.018, 0.14, 0.065)`
    _, c_fac, _, _, c_pcb = _mix_rgba(
        nt,
        color_a=(0.014, 0.115, 0.052, 1.0),
        color_b=(0.14, 0.28, 0.095, 1.0),
        loc=(40, 200),
    )
    nt.links.new(trace_mask.outputs["Value"], c_fac)
    nt.links.new(c_pcb, bsdf.inputs["Base Color"])

    mr_met = _map_range(nt, 0.0, 1.0, 0.04, 0.52, loc=(40, 20))
    nt.links.new(trace_mask.outputs["Value"], mr_met.inputs["Value"])
    nt.links.new(mr_met.outputs["Result"], bsdf.inputs["Metallic"])

    mr_rough = _map_range(nt, 0.0, 1.0, 0.29, 0.22, loc=(40, -140))
    nt.links.new(trace_mask.outputs["Value"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -320)
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.00018
    nt.links.new(trace_mask.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.45)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.09)
    _set_bsdf(bsdf, ("Coat IOR",), 1.52)
    return mat


def _build_silicon_die(local_root: Any) -> Any:
    """
    6. `"silicon_die"`: **Hero `814 mm²` Iridescent Rainbow Silicon Wafer & 80B Nano-Gate Shader**
       bound to `local_roots["die"]`:
       - Mirror-polished metallic silicon (`Metallic=0.96, Roughness=0.045, Coat=0.85`)
       - Thin-film rainbow iridescence via `LayerWeight.Facing` + diagonal `Wave` interference ColorRamp
         (cyan / violet / gold / emerald)
       - Keyframed golden nano-circuit lattice emission (`Emission Strength` pulses from `0.35` baseline
         up to `3.2` during Beat 1C `f=193..300` so the 80-billion-transistor canyons glow breathtakingly in macro!).
    """
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Silicon_Die")
    tc = _make_texcoord(nt, local_root, (-1320, 0))

    # 1. Diagonal thin-film lithography diffraction grating (`Wave` rotated 38 deg + `LayerWeight.Facing`)
    map_diag = nt.nodes.new("ShaderNodeMapping")
    map_diag.location = (-1100, 280)
    map_diag.inputs["Rotation"].default_value = (0.0, 0.0, 0.663)
    map_diag.inputs["Scale"].default_value = (42.0, 42.0, 42.0)
    nt.links.new(tc.outputs["Object"], map_diag.inputs["Vector"])

    wave_irid = nt.nodes.new("ShaderNodeTexWave")
    wave_irid.wave_type = "BANDS"
    wave_irid.bands_direction = "X"
    wave_irid.wave_profile = "SIN"
    wave_irid.location = (-880, 280)
    wave_irid.inputs["Scale"].default_value = 3.6
    wave_irid.inputs["Distortion"].default_value = 0.65
    nt.links.new(map_diag.outputs["Vector"], wave_irid.inputs["Vector"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-880, 480)
    lw.inputs["Blend"].default_value = 0.42

    _, _, f_lw, f_wv, irid_phase_raw = _mix_float(nt, fac=0.46, loc=(-660, 380))
    nt.links.new(lw.outputs["Facing"], f_lw)
    nt.links.new(wave_irid.outputs["Fac"], f_wv)

    irid_phase = _math(nt, "FRACT", loc=(-480, 380))
    nt.links.new(irid_phase_raw, irid_phase.inputs[0])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, 420)
    elems = ramp.color_ramp.elements
    elems[0].position = 0.00
    elems[0].color = (0.14, 0.78, 0.96, 1.0)  # Electric Cyan
    elems[1].position = 0.30
    elems[1].color = (0.48, 0.22, 0.95, 1.0)  # Deep Lithography Violet
    e_gold = elems.new(0.58)
    e_gold.color = (0.98, 0.76, 0.22, 1.0)    # Warm Wafer Gold
    e_em = elems.new(0.82)
    e_em.color = (0.14, 0.88, 0.52, 1.0)      # Emerald Interference
    e_wrap = elems.new(1.00)
    e_wrap.color = (0.18, 0.80, 0.96, 1.0)    # Seamless Cyan Wrap
    nt.links.new(irid_phase.outputs["Value"], ramp.inputs["Fac"])

    # Blend rainbow thin-film sheen with dark mirror-polished crystalline silicon silver
    _, _, _, b_irid, c_wafer = _mix_rgba(
        nt,
        fac=0.58,
        color_a=(0.56, 0.60, 0.68, 1.0),
        loc=(-20, 340),
    )
    nt.links.new(ramp.outputs["Color"], b_irid)
    nt.links.new(c_wafer, bsdf.inputs["Base Color"])

    # 2. Hierarchical 80-Billion-Transistor Nano-Gate & SM Block Canyon Lattice (Object local X/Y)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1120, -220)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Major SM compute cluster canyons (2.2 mm pitch) + fine nano-gate interconnect lattice (0.35 mm pitch)
    sm_x = _grid_axis_mask(nt, sep.outputs["X"], period_m=0.0022, half_width_m=0.000055, feather_m=0.000025, loc=(-920, -120))
    sm_y = _grid_axis_mask(nt, sep.outputs["Y"], period_m=0.0022, half_width_m=0.000055, feather_m=0.000025, loc=(-920, -300))
    sm_grid = _math(nt, "MAXIMUM", use_clamp=True, loc=(140, -200))
    nt.links.new(sm_x, sm_grid.inputs[0])
    nt.links.new(sm_y, sm_grid.inputs[1])

    nano_x = _grid_axis_mask(nt, sep.outputs["X"], period_m=0.00035, half_width_m=0.000022, feather_m=0.000012, loc=(-920, -480))
    nano_y = _grid_axis_mask(nt, sep.outputs["Y"], period_m=0.00035, half_width_m=0.000022, feather_m=0.000012, loc=(-920, -660))
    nano_grid = _math(nt, "MAXIMUM", use_clamp=True, loc=(140, -560))
    nt.links.new(nano_x, nano_grid.inputs[0])
    nt.links.new(nano_y, nano_grid.inputs[1])

    # Modulate fine nano-gates by wafer subarray blocks so the layout looks like a real H100/AD102 die floorplan!
    vor_block = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_block.feature = "F1"
    vor_block.distance = "CHEBYCHEV"
    vor_block.location = (-560, -820)
    vor_block.inputs["Scale"].default_value = 320.0
    vor_block.inputs["Randomness"].default_value = 0.20
    nt.links.new(tc.outputs["Object"], vor_block.inputs["Vector"])

    sep_vb = nt.nodes.new("ShaderNodeSeparateColor")
    sep_vb.location = (-360, -820)
    nt.links.new(vor_block.outputs["Color"], sep_vb.inputs["Color"])

    sub_mod = _map_range(nt, 0.15, 0.90, 0.35, 1.0, clamp=True, loc=(-160, -820))
    nt.links.new(sep_vb.outputs["Red"], sub_mod.inputs["Value"])

    nano_weighted = _math(nt, "MULTIPLY", use_clamp=True, loc=(300, -580))
    nt.links.new(nano_grid.outputs["Value"], nano_weighted.inputs[0])
    nt.links.new(sub_mod.outputs["Result"], nano_weighted.inputs[1])

    nano_scaled = _math(nt, "MULTIPLY", v1=0.72, use_clamp=True, loc=(440, -580))
    nt.links.new(nano_weighted.outputs["Value"], nano_scaled.inputs[0])

    lattice_mask = _math(nt, "MAXIMUM", use_clamp=True, loc=(580, -360))
    nt.links.new(sm_grid.outputs["Value"], lattice_mask.inputs[0])
    nt.links.new(nano_scaled.outputs["Value"], lattice_mask.inputs[1])

    # Subtle etched micro-canyon relief bump on the silicon die face
    bump = nt.nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.location = (60, -80)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.00008
    nt.links.new(lattice_mask.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Golden nano-circuit Emission Color + Keyframed Emission Strength (`0.35` baseline -> `3.2` in Beat 1C `f=193..300`)
    _, f_em_c, _, _, em_col = _mix_rgba(
        nt,
        color_a=(1.00, 0.58, 0.10, 1.0),  # Rich molten copper-gold canyon walls
        color_b=(1.00, 0.86, 0.38, 1.0),  # Bright incandescent golden core buses
        loc=(40, 120),
    )
    nt.links.new(sm_grid.outputs["Value"], f_em_c)
    _set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.74, 0.22, 1.0))
    if "Emission Color" in bsdf.inputs:
        nt.links.new(em_col, bsdf.inputs["Emission Color"])
    elif "Emission" in bsdf.inputs:
        nt.links.new(em_col, bsdf.inputs["Emission"])

    val_pulse = nt.nodes.new("ShaderNodeValue")
    val_pulse.name = "SiliconDie_NanoGatePulse"
    val_pulse.label = "SiliconDie_NanoGatePulse"
    val_pulse.location = (380, -140)

    f_1c_start, f_1c_end = C.SUBSHOTS["1C"]  # (193, 300)
    f_peak = C.EV.get("nanogrid_pulse", 210)
    pulse_keys = (
        (1, 0.35),
        (f_1c_start - 4, 0.35),
        (f_1c_start + 6, 1.85),
        (f_peak, 3.20),
        (255, 3.20),
        (f_1c_end - 8, 2.65),
        (f_1c_end + 1, 0.35),
        (C.TOTAL_FRAMES, 0.35),
    )
    for fr, strength in pulse_keys:
        _key_val(val_pulse.outputs[0], max(1, min(C.TOTAL_FRAMES, fr)), strength)

    em_strength = _math(nt, "MULTIPLY", loc=(580, -120))
    nt.links.new(lattice_mask.outputs["Value"], em_strength.inputs[0])
    nt.links.new(val_pulse.outputs[0], em_strength.inputs[1])
    nt.links.new(em_strength.outputs["Value"], bsdf.inputs["Emission Strength"])

    _set_bsdf(bsdf, ("Metallic",), 0.96)
    _set_bsdf(bsdf, ("Roughness",), 0.045)
    _set_bsdf(bsdf, ("Anisotropic",), 0.28)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.85)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.025)
    _set_bsdf(bsdf, ("Coat IOR",), 1.60)
    return mat


def _build_vram_package(local_root: Any) -> Any:
    """7. `"vram_package"`: Matte charcoal GDDR6X/HBM chip epoxy (`Base (0.035, 0.038, 0.044)`, `Roughness=0.42`)."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_VRAM_Package")
    tc = _make_texcoord(nt, local_root, (-860, 0))

    epoxy = nt.nodes.new("ShaderNodeTexNoise")
    epoxy.location = (-580, 60)
    epoxy.inputs["Scale"].default_value = 920.0
    epoxy.inputs["Detail"].default_value = 8.0
    epoxy.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], epoxy.inputs["Vector"])

    _, c_fac, _, _, c_out = _mix_rgba(
        nt,
        color_a=(0.030, 0.033, 0.039, 1.0),
        color_b=(0.040, 0.043, 0.050, 1.0),
        loc=(-160, 120),
    )
    nt.links.new(epoxy.outputs["Fac"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.39, 0.45, loc=(-160, -30))
    nt.links.new(epoxy.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0002
    nt.links.new(epoxy.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Metallic",), 0.05)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.12)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.24)
    return mat


def _build_brushed_metal(
    name: str,
    local_root: Any,
    color_lo: tuple[float, float, float, float],
    color_hi: tuple[float, float, float, float],
    metallic: float = 0.98,
    rough_min: float = 0.14,
    rough_max: float = 0.24,
    anisotropic: float = 0.52,
    coat: float = 0.18,
    brush_scale: tuple[float, float, float] = (1.0, 42.0, 42.0),
    bump_strength: float = 0.06,
) -> Any:
    """Shared anisotropic micro-brushed metal builder bound strictly to `local_root`."""
    mat, nt, bsdf, _ = _new_material(name)
    tc = _make_texcoord(nt, local_root, (-960, 0))

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-740, 0)
    mapping.inputs["Scale"].default_value = brush_scale
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    brush = nt.nodes.new("ShaderNodeTexNoise")
    brush.location = (-500, 80)
    brush.inputs["Scale"].default_value = 165.0
    brush.inputs["Detail"].default_value = 6.0
    brush.inputs["Roughness"].default_value = 0.58
    nt.links.new(mapping.outputs["Vector"], brush.inputs["Vector"])

    _, c_fac, _, _, c_out = _mix_rgba(nt, color_a=color_lo, color_b=color_hi, loc=(-160, 150))
    nt.links.new(brush.outputs["Fac"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, rough_min, rough_max, loc=(-160, -20))
    nt.links.new(brush.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -200)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.00012
    nt.links.new(brush.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Metallic",), metallic)
    _set_bsdf(bsdf, ("Anisotropic",), anisotropic)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    return mat


def _build_glass_visor(local_root: Any) -> Any:
    """
    9. `"glass_visor"`: Crystal shadow-bypassed optical glass
       (`IOR=1.50, Roughness=0.03, Transmission=0.92` + `LightPath.Is Shadow Ray -> Transparent BSDF`).
    """
    mat, nt, bsdf, out = _new_material("Mat_Chip_Glass_Visor")
    tc = _make_texcoord(nt, local_root, (-720, -120))

    # Ultra-subtle optical polish variation so specular highlights stay grounded
    polish = nt.nodes.new("ShaderNodeTexNoise")
    polish.location = (-460, -120)
    polish.inputs["Scale"].default_value = 45.0
    polish.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], polish.inputs["Vector"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.022, 0.038, loc=(-180, -120))
    nt.links.new(polish.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    _set_bsdf(bsdf, ("Base Color",), (0.94, 0.98, 1.00, 1.0))
    _set_bsdf(bsdf, ("IOR",), 1.50)
    _set_bsdf(bsdf, ("Transmission Weight", "Transmission"), 0.92)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.015)

    for link in list(out.inputs["Surface"].links):
        nt.links.remove(link)
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out, loc=(480, 0))
    return mat


def _build_molten_tin(local_root: Any) -> Any:
    """10. `"molten_tin"`: Liquid mercury-silver molten tin (`Base (0.93, 0.95, 0.98), Metallic=1.0, Roughness=0.02`)."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Molten_Tin")
    tc = _make_texcoord(nt, local_root, (-760, 0))

    ripple = nt.nodes.new("ShaderNodeTexNoise")
    ripple.location = (-500, -80)
    ripple.inputs["Scale"].default_value = 65.0
    ripple.inputs["Detail"].default_value = 3.0
    ripple.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], ripple.inputs["Vector"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.015, 0.026, loc=(-200, -80))
    nt.links.new(ripple.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-200, -240)
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.00005
    nt.links.new(ripple.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Base Color",), (0.93, 0.95, 0.98, 1.0))
    _set_bsdf(bsdf, ("Metallic",), 1.0)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.01)
    return mat


def _build_laser_beam_red(local_root: Any) -> Any:
    """
    11. `"laser_beam_red"`: Pulsing crimson-orange `CO₂` laser beam
        (`Additive / Transparent + Emission` fresnel core, bright `Emission=14.0` warm ruby-orange `(1.0, 0.18, 0.05)`
        with pulsed surges at `EV["laser_pulse_1"]` and `EV["laser_pulse_2_plasma"]`, shadow-ray bypassed).
    """
    mat = bpy.data.materials.get("Mat_Chip_Laser_Beam_Red")
    if mat is None:
        mat = bpy.data.materials.new(name="Mat_Chip_Laser_Beam_Red")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    tc = _make_texcoord(nt, local_root, (-980, 140))
    streak = nt.nodes.new("ShaderNodeTexNoise")
    streak.location = (-740, 140)
    streak.inputs["Scale"].default_value = 42.0
    streak.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], streak.inputs["Vector"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-740, -80)
    lw.inputs["Blend"].default_value = 0.38

    inv_f = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-520, -80))
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])

    core = _math(nt, "POWER", v1=1.65, use_clamp=True, loc=(-340, -80))
    nt.links.new(inv_f.outputs["Value"], core.inputs[0])

    # Hot white-amber center core grading to ruby-orange `(1.0, 0.18, 0.05)` outer beam sheath
    _, c_fac, _, _, beam_col = _mix_rgba(
        nt,
        color_a=(1.00, 0.18, 0.05, 1.0),
        color_b=(1.00, 0.62, 0.24, 1.0),
        loc=(-120, 140),
    )
    nt.links.new(core.outputs["Value"], c_fac)

    val_str = nt.nodes.new("ShaderNodeValue")
    val_str.name = "CO2Laser_Strength"
    val_str.location = (-340, -280)
    f_p1 = C.EV.get("laser_pulse_1", 745)
    f_p2 = C.EV.get("laser_pulse_2_plasma", 876)
    for fr, st in (
        (1, 14.0),
        (f_p1 - 4, 14.0),
        (f_p1, 22.0),
        (f_p1 + 14, 14.0),
        (f_p2 - 4, 14.0),
        (f_p2, 26.0),
        (f_p2 + 18, 14.0),
        (C.TOTAL_FRAMES, 14.0),
    ):
        _key_val(val_str.outputs[0], max(1, min(C.TOTAL_FRAMES, fr)), st)

    mr_shimmer = _map_range(nt, 0.0, 1.0, 0.85, 1.15, loc=(-520, 140))
    nt.links.new(streak.outputs["Fac"], mr_shimmer.inputs["Value"])

    falloff_mul = _math(nt, "MULTIPLY", loc=(-120, -80))
    nt.links.new(core.outputs["Value"], falloff_mul.inputs[0])
    nt.links.new(mr_shimmer.outputs["Result"], falloff_mul.inputs[1])

    final_str = _math(nt, "MULTIPLY", loc=(80, -140))
    nt.links.new(falloff_mul.outputs["Value"], final_str.inputs[0])
    nt.links.new(val_str.outputs[0], final_str.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (260, 100)
    nt.links.new(beam_col, em.inputs["Color"])
    nt.links.new(final_str.outputs["Value"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (260, -80)

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    add_sh.location = (440, 20)
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _wrap_shadow_bypass(nt, add_sh.outputs["Shader"], out, loc=(600, 0))
    return mat


def _build_euv_plasma(local_root: Any) -> Any:
    """
    12. `"euv_plasma"`: **Hero `220,000°C` `13.5 nm` EUV Plasma Fireball Shader** bound to `local_roots["plasma"]`:
        fiery white-violet core (`(0.85, 0.75, 1.0)` at `Emission=26.0`) grading to electric ultraviolet-cyan
        (`(0.18, 0.55, 1.0)`) via `LayerWeight` + animated 4D/3D `Noise` turbulence!
    """
    mat = bpy.data.materials.get("Mat_Chip_EUV_Plasma")
    if mat is None:
        mat = bpy.data.materials.new(name="Mat_Chip_EUV_Plasma")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)

    tc = _make_texcoord(nt, local_root, (-1100, 160))

    # Animated 4D Noise turbulence driven across Beat 3 (`f=631..1050`) so plasma boils organically
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.location = (-840, 180)
    noise.inputs["Scale"].default_value = 14.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 1.35
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    _key_val(noise.inputs["W"], 1, 0.0)
    _key_val(noise.inputs["W"], 630, 0.5)
    _key_val(noise.inputs["W"], 1050, 9.5)
    _key_val(noise.inputs["W"], C.TOTAL_FRAMES, 12.0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-840, -80)
    lw.inputs["Blend"].default_value = 0.44

    # Core factor = 1.0 at center (`Facing == 0`), 0.0 at grazing edge (`Facing == 1`)
    core_f = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-620, -80))
    nt.links.new(lw.outputs["Facing"], core_f.inputs[1])

    _, _, f_core, f_turb, plasma_grad = _mix_float(nt, fac=0.32, clamp_result=True, loc=(-400, 60))
    nt.links.new(core_f.outputs["Value"], f_core)
    nt.links.new(noise.outputs["Fac"], f_turb)

    # ColorRamp: grazing electric UV-cyan `(0.18, 0.55, 1.0)` -> deep 13.5nm violet -> blinding white-violet core `(0.85, 0.75, 1.0)`
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-160, 200)
    elems = ramp.color_ramp.elements
    elems[0].position = 0.00
    elems[0].color = (0.18, 0.55, 1.00, 1.0)  # Electric Ultraviolet-Cyan Corona
    e_mid = elems.new(0.42)
    e_mid.color = (0.48, 0.24, 1.00, 1.0)     # Intense 13.5 nm Extreme-UV Violet
    elems[1].position = 0.82
    elems[1].color = (0.85, 0.75, 1.00, 1.0)  # 220,000°C White-Violet Core
    nt.links.new(plasma_grad, ramp.inputs["Fac"])

    # Peak emission 26.0 in core with corona turbulence shimmer (keyframed spike at Laser Pulse 2 `f=876..920`)
    val_base = nt.nodes.new("ShaderNodeValue")
    val_base.name = "EUV_Plasma_Emission"
    val_base.location = (-400, -240)
    _key_val(val_base.outputs[0], 1, 22.0)
    _key_val(val_base.outputs[0], 874, 22.0)
    _key_val(val_base.outputs[0], 886, 30.0)
    _key_val(val_base.outputs[0], 940, 26.0)
    _key_val(val_base.outputs[0], 1050, 24.0)
    _key_val(val_base.outputs[0], C.TOTAL_FRAMES, 22.0)

    mr_gain = _map_range(nt, 0.0, 1.0, 0.52, 1.12, clamp=True, loc=(-160, -80))
    nt.links.new(plasma_grad, mr_gain.inputs["Value"])

    em_str = _math(nt, "MULTIPLY", loc=(100, -120))
    nt.links.new(val_base.outputs[0], em_str.inputs[0])
    nt.links.new(mr_gain.outputs["Result"], em_str.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (300, 80)
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em_str.outputs["Value"], em.inputs["Strength"])

    _wrap_shadow_bypass(nt, em.outputs["Emission"], out, loc=(600, 0))
    return mat


def _build_euv_beam_violet(local_root: Any) -> Any:
    """
    13. `"euv_beam_violet"`: Translucent `13.5 nm` EUV light cone
        (`Transparent + Emission` soft fresnel beam `(0.42, 0.22, 1.0)`, `Emission=5.5`, shadow-ray bypassed).
    """
    mat = bpy.data.materials.get("Mat_Chip_EUV_Beam_Violet")
    if mat is None:
        mat = bpy.data.materials.new(name="Mat_Chip_EUV_Beam_Violet")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)

    tc = _make_texcoord(nt, local_root, (-960, 140))
    caustic = nt.nodes.new("ShaderNodeTexNoise")
    caustic.location = (-720, 140)
    caustic.inputs["Scale"].default_value = 24.0
    caustic.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], caustic.inputs["Vector"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-720, -80)
    lw.inputs["Blend"].default_value = 0.45

    inv_f = _math(nt, "SUBTRACT", v0=1.0, use_clamp=True, loc=(-500, -80))
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])

    soft_cone = _math(nt, "POWER", v1=1.85, use_clamp=True, loc=(-320, -80))
    nt.links.new(inv_f.outputs["Value"], soft_cone.inputs[0])

    mr_n = _map_range(nt, 0.0, 1.0, 0.82, 1.15, loc=(-320, 140))
    nt.links.new(caustic.outputs["Fac"], mr_n.inputs["Value"])

    cone_gain = _math(nt, "MULTIPLY", loc=(-120, 20))
    nt.links.new(soft_cone.outputs["Value"], cone_gain.inputs[0])
    nt.links.new(mr_n.outputs["Result"], cone_gain.inputs[1])

    str_mul = _math(nt, "MULTIPLY", v1=5.5, loc=(60, 20))
    nt.links.new(cone_gain.outputs["Value"], str_mul.inputs[0])

    _, c_fac, _, _, c_beam = _mix_rgba(
        nt,
        color_a=(0.42, 0.22, 1.00, 1.0),
        color_b=(0.56, 0.48, 1.00, 1.0),
        loc=(60, 200),
    )
    nt.links.new(soft_cone.outputs["Value"], c_fac)

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (260, 100)
    nt.links.new(c_beam, em.inputs["Color"])
    nt.links.new(str_mul.outputs["Value"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (260, -80)

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    add_sh.location = (440, 20)
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _wrap_shadow_bypass(nt, add_sh.outputs["Shader"], out, loc=(600, 0))
    return mat


def _build_zeiss_mirror(local_root: Any) -> Any:
    """
    14. `"zeiss_mirror"`: Ultra-flat `Mo/Si` multilayer mirror
        (`Metallic=1.0, Roughness=0.008`, subtle cyan-violet thin-film edge tint `(0.86, 0.93, 1.0)`).
    """
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Zeiss_Mirror")
    _make_texcoord(nt, local_root, (-780, 0))

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-520, 120)
    lw.inputs["Blend"].default_value = 0.36

    # Center reflects crisp cool silver-cyan `(0.86, 0.93, 1.0)`, grazing edge shifts subtly into Mo/Si Bragg violet-cyan
    _, f_edge, _, _, c_mirror = _mix_rgba(
        nt,
        color_a=(0.86, 0.93, 1.00, 1.0),
        color_b=(0.68, 0.76, 1.00, 1.0),
        loc=(-180, 120),
    )
    nt.links.new(lw.outputs["Facing"], f_edge)
    nt.links.new(c_mirror, bsdf.inputs["Base Color"])

    _set_bsdf(bsdf, ("Metallic",), 1.0)
    _set_bsdf(bsdf, ("Roughness",), 0.008)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.65)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.005)
    _set_bsdf(bsdf, ("Coat IOR",), 1.58)
    return mat


def _build_quartz_sand(local_root: Any) -> Any:
    """
    15. `"quartz_sand"`: Sparkling raw silica sand grains
        (`Base (0.82, 0.74, 0.58), Roughness=0.62`, high-frequency `Voronoi` micro-sparkle bump bound to `local_roots["sand"]`).
    """
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Quartz_Sand")
    tc = _make_texcoord(nt, local_root, (-1040, 0))

    vor_grain = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_grain.feature = "F1"
    vor_grain.location = (-780, 180)
    vor_grain.inputs["Scale"].default_value = 680.0
    vor_grain.inputs["Randomness"].default_value = 0.95
    nt.links.new(tc.outputs["Object"], vor_grain.inputs["Vector"])

    vor_glint = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_glint.feature = "F1"
    vor_glint.location = (-780, -80)
    vor_glint.inputs["Scale"].default_value = 1650.0
    vor_glint.inputs["Randomness"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], vor_glint.inputs["Vector"])

    sep_glint = nt.nodes.new("ShaderNodeSeparateColor")
    sep_glint.location = (-560, -80)
    nt.links.new(vor_glint.outputs["Color"], sep_glint.inputs["Color"])

    # ~12% of micro-quartz facets catch crisp crystalline specular glints (`Roughness 0.12` vs `0.64` matte grains)
    sparkle = _map_range(nt, 0.86, 0.96, 0.0, 1.0, interp="SMOOTHSTEP", clamp=True, loc=(-360, -80))
    nt.links.new(sep_glint.outputs["Red"], sparkle.inputs["Value"])

    _, c_fac, _, _, c_sand = _mix_rgba(
        nt,
        color_a=(0.76, 0.67, 0.50, 1.0),
        color_b=(0.88, 0.81, 0.66, 1.0),
        loc=(-200, 180),
    )
    nt.links.new(vor_grain.outputs["Distance"], c_fac)
    nt.links.new(c_sand, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.64, 0.14, loc=(-140, -60))
    nt.links.new(sparkle.outputs["Result"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.invert = True
    bump.location = (-140, -240)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.00065
    nt.links.new(vor_grain.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("IOR",), 1.544)  # Crystalline alpha-quartz IOR
    _set_bsdf(bsdf, ("Subsurface Weight", "Subsurface"), 0.08)
    _set_bsdf(bsdf, ("Subsurface Scale",), 0.003)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.22)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.12)
    return mat


def _build_cuda_green(local_root: Any) -> Any:
    """
    16. `"cuda_green"`: Signature anodized emerald-lime CUDA foundation sled
        (`Base (0.22, 0.62, 0.08), Metallic=0.72, Roughness=0.26, Coat=0.60`).
    """
    return _build_brushed_metal(
        name="Mat_Chip_CUDA_Green",
        local_root=local_root,
        color_lo=(0.19, 0.56, 0.065, 1.0),
        color_hi=(0.25, 0.68, 0.095, 1.0),
        metallic=0.72,
        rough_min=0.23,
        rough_max=0.29,
        anisotropic=0.38,
        coat=0.60,
        brush_scale=(28.0, 1.0, 28.0),
        bump_strength=0.05,
    )


def _build_label_ink_dark(local_root: Any) -> Any:
    """17a. `"label_ink_dark"`: High-contrast crisp satin-obsidian engraved lettering shader."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Label_Ink_Dark")
    tc = _make_texcoord(nt, local_root, (-720, 0))

    micro = nt.nodes.new("ShaderNodeTexNoise")
    micro.location = (-460, 0)
    micro.inputs["Scale"].default_value = 420.0
    micro.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], micro.inputs["Vector"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.28, 0.34, loc=(-180, 0))
    nt.links.new(micro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    _set_bsdf(bsdf, ("Base Color",), (0.014, 0.016, 0.020, 1.0))
    _set_bsdf(bsdf, ("Metallic",), 0.12)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.16)
    return mat


def _build_label_metal_bright(local_root: Any) -> Any:
    """17b. `"label_metal_bright"`: High-contrast bright diamond-milled silver/white embossed lettering shader."""
    mat, nt, bsdf, _ = _new_material("Mat_Chip_Label_Metal_Bright")
    _make_texcoord(nt, local_root, (-680, 0))

    _set_bsdf(bsdf, ("Base Color",), (0.95, 0.96, 0.98, 1.0))
    _set_bsdf(bsdf, ("Metallic",), 0.65)
    _set_bsdf(bsdf, ("Roughness",), 0.18)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.45)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    # Tiny shadow-floor self-illumination so raised micro-type stays razor-legible under any angle
    _set_bsdf(bsdf, ("Emission Color", "Emission"), (0.96, 0.97, 1.00, 1.0))
    _set_bsdf(bsdf, ("Emission Strength",), 0.18)
    return mat


# ── Public API 1: AI Cargo Block Material Helper ──


def make_ai_block_material(
    slug: str,
    srgb: tuple[float, float, float],
    root_empty: Any = None,
) -> Any:
    """
    18. Build a color-coded bead-blasted anodized/satin aluminum AI cargo block shader
        (`Metallic=0.35, Roughness=0.28, Coat=0.65`) bound strictly to `root_empty`.
    """
    safe_slug = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in str(slug))
    mat, nt, bsdf, _ = _new_material(f"Mat_Chip_AI_Block_{safe_slug}")
    tc = _make_texcoord(nt, root_empty, (-900, 0))

    bead = nt.nodes.new("ShaderNodeTexNoise")
    bead.location = (-620, 60)
    bead.inputs["Scale"].default_value = 680.0
    bead.inputs["Detail"].default_value = 7.0
    bead.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], bead.inputs["Vector"])

    lin = _srgb_to_lin_rgba(srgb[0], srgb[1], srgb[2], 1.0)
    col_lo = (lin[0] * 0.90, lin[1] * 0.90, lin[2] * 0.90, 1.0)
    col_hi = (min(1.0, lin[0] * 1.10), min(1.0, lin[1] * 1.10), min(1.0, lin[2] * 1.10), 1.0)

    _, c_fac, _, _, c_out = _mix_rgba(nt, color_a=col_lo, color_b=col_hi, loc=(-180, 140))
    nt.links.new(bead.outputs["Fac"], c_fac)
    nt.links.new(c_out, bsdf.inputs["Base Color"])

    mr_r = _map_range(nt, 0.0, 1.0, 0.25, 0.31, loc=(-180, -20))
    nt.links.new(bead.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-180, -200)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.00018
    nt.links.new(bead.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, ("Metallic",), 0.35)
    _set_bsdf(bsdf, ("Anisotropic",), 0.20)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.65)
    _set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.08)
    _set_bsdf(bsdf, ("Coat IOR",), 1.52)
    return mat


# ── Public API 2: Master Material Library Builder ──


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """
    Create and return all photorealistic Cycles shaders required across Stage 1 (Maker Workbench)
    and Stage 2 (Vacuum LPP Chamber) for `impossible-ai-chip`.
    """
    roots = local_roots or {}

    r_desk = _pick_root(roots, "desk", "desk_wood", "workbench")
    r_mat = _pick_root(roots, "mat", "cutting_mat", "workbench")
    r_peg = _pick_root(roots, "pegboard", "wall", "workbench")
    r_bin = _pick_root(roots, "screw_bin", "bin", "mat")
    r_gpu = _pick_root(roots, "gpu", "gpu_pcb", "cooler")
    r_die = _pick_root(roots, "die", "silicon_die", "gpu")
    r_euv = _pick_root(roots, "euv", "euv_mini", "mat")
    r_weight = _pick_root(roots, "weight", "brass_weight", "euv", "mat")
    r_tin = _pick_root(roots, "tin", "droplet", "plasma", "stage2")
    r_plasma = _pick_root(roots, "plasma", "euv_plasma", "stage2")
    r_mirror = _pick_root(roots, "mirror", "zeiss_mirror", "germany_mirror", "stage2")
    r_sand = _pick_root(roots, "sand", "quartz_sand", "mat")
    r_cuda = _pick_root(roots, "cuda", "cuda_rail", "rails", "mat")

    mats: dict[str, Any] = {
        "desk_wood": _build_desk_wood(r_desk),
        "cutting_mat": _build_cutting_mat(r_mat),
        "pegboard": _build_pegboard(r_peg),
        "mint_wall": _build_mint_wall(r_peg),
        "screw_bin_yellow": _build_screw_bin_yellow(r_bin),
        "pcb_green": _build_pcb_green(r_gpu),
        "silicon_die": _build_silicon_die(r_die),
        "vram_package": _build_vram_package(r_gpu),
        "anodized_silver": _build_brushed_metal(
            name="Mat_Chip_Anodized_Silver",
            local_root=r_gpu,
            color_lo=(0.76, 0.79, 0.83, 1.0),
            color_hi=(0.88, 0.90, 0.94, 1.0),
            metallic=0.98,
            rough_min=0.14,
            rough_max=0.22,
            anisotropic=0.55,
            coat=0.20,
        ),
        "anodized_gunmetal": _build_brushed_metal(
            name="Mat_Chip_Anodized_Gunmetal",
            local_root=r_euv,
            color_lo=(0.13, 0.145, 0.17, 1.0),
            color_hi=(0.20, 0.22, 0.255, 1.0),
            metallic=0.96,
            rough_min=0.19,
            rough_max=0.27,
            anisotropic=0.48,
            coat=0.22,
        ),
        "copper_heatpipe": _build_brushed_metal(
            name="Mat_Chip_Copper_Heatpipe",
            local_root=r_gpu,
            color_lo=(0.84, 0.41, 0.20, 1.0),
            color_hi=(0.95, 0.52, 0.28, 1.0),
            metallic=1.0,
            rough_min=0.10,
            rough_max=0.17,
            anisotropic=0.45,
            coat=0.16,
        ),
        "gold_contacts": _build_brushed_metal(
            name="Mat_Chip_Gold_Contacts",
            local_root=r_gpu,
            color_lo=(0.90, 0.70, 0.32, 1.0),
            color_hi=(0.98, 0.80, 0.44, 1.0),
            metallic=1.0,
            rough_min=0.09,
            rough_max=0.16,
            anisotropic=0.35,
            coat=0.15,
        ),
        "brass_weight": _build_brushed_metal(
            name="Mat_Chip_Brass_Weight",
            local_root=r_weight,
            color_lo=(0.78, 0.60, 0.26, 1.0),
            color_hi=(0.90, 0.72, 0.36, 1.0),
            metallic=0.98,
            rough_min=0.16,
            rough_max=0.25,
            anisotropic=0.50,
            coat=0.20,
            brush_scale=(24.0, 24.0, 1.5),
        ),
        "glass_visor": _build_glass_visor(r_euv),
        "molten_tin": _build_molten_tin(r_tin),
        "laser_beam_red": _build_laser_beam_red(r_plasma),
        "euv_plasma": _build_euv_plasma(r_plasma),
        "euv_beam_violet": _build_euv_beam_violet(r_plasma),
        "zeiss_mirror": _build_zeiss_mirror(r_mirror),
        "quartz_sand": _build_quartz_sand(r_sand),
        "cuda_green": _build_cuda_green(r_cuda),
        "label_ink_dark": _build_label_ink_dark(r_mat),
        "label_metal_bright": _build_label_metal_bright(r_mat),
    }

    # Pre-populate the 6 AI block materials (`ai_block_<slug>`) for convenience as well
    for blk in C.AI_BLOCKS:
        b_slug = str(blk["slug"])
        b_root = _pick_root(roots, f"ai_block_{b_slug}", b_slug, "ai_blocks", "cuda")
        mats[f"ai_block_{b_slug}"] = make_ai_block_material(b_slug, tuple(blk["col_srgb"]), b_root)

    return mats
