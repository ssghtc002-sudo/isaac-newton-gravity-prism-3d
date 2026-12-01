"""
explainer_materials.py — Studio PBR Material & Shader Library (V16 Forensic Native-4K Standard)
for `episodes/how-bulletproof-jacket-works-explained/` (Blender 5.3.0 Cycles OPTIX + AgX).

Exports:
  - `build_materials() -> dict[str, bpy.types.Material]` returning all 40 exact material keys
    (14 Glock & Ballistics + 13 All-7-Layers Armor + 13 Clay, Steel, Environment & Rig).
  - `warm_grade_mpfb_skin(body_obj, ...)` — Non-destructive AgX 4K skin grading for MPFB2 actors.
  - `bind_stress_wave_origin(mat, origin_obj)` — Optional Stage 3 root-Empty binding for local-space
    `kevlar_stress_wave` radial propagation if yarns are separate objects.

Features:
  - Real 2K CC0 PBR maps fetched & box-projected via `src/cc0_assets.py`
    (`fabric_pattern_07`, `denim_fabric`, `Concrete034`, `Metal009`) with 3-layer procedural
    fallbacks so builds never fail offline.
  - HERO MONEY-SHOT `kevlar_stress_wave`: golden woven para-aramid Kevlar-29 base + local-space
    `TexCoord.Object` Y-Z planar radial distance compared against a keyframed `ShaderNodeValue`
    (`StressWave_RadiusM`) driven directly by `explainer_contract.stage3_stress_wave_radius_m_at(f)`
    so a blazing golden-cyan `7,500 m/s` supersonic ring + acoustic spiderweb ripples race outward
    across the 240+ 3D yarn weave, with FCurve interpolation configured via `C.iter_action_fcurves`.
  - Authentic NIJ 0101.07 Roma Plastilina #1 ballistic clay (`ballistic_clay`), mill-scale AR500
    armor steel (`ar500_steel`), molten-rim gouged spall crater (`ar500_spall_scar`), semi-matte
    ballistic gel/silicone torso dummy (`witness_mannequin`), calibrated `#1a6d85` cobalt-teal
    cyclorama (`cobalt_teal_cyclorama`), and warm-slate reflective satin macro deck (`satin_macro_stage`).
  - Strictly Blender 5.3.0 safe: explicit `ShaderNodeMix` socket indexing (`inputs[2],[3]` FLOAT;
    `inputs[6],[7]` RGBA), 100% Object-space procedural coordinates, and `LightPath.Is Shadow Ray ->
    Transparent BSDF` bypass on transmissive glass and emissive/aerodynamic FX.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# Ensure repo-root `src/` and episode `src/` are on `sys.path`
_EPISODE_SRC = Path(__file__).resolve().parent
_REPO_SRC = Path(__file__).resolve().parents[3] / "src"
for _p in (str(_REPO_SRC), str(_EPISODE_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy  # type: ignore[import-not-found]
import cc0_assets  # type: ignore[import-not-found]
import explainer_contract as C  # type: ignore[import-not-found]


# ─────────────────────────────────────────────────────────────────────────────
# 1. Blender 5.3.0 Safe Node, Mix & Shadow-Bypass Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _set_bsdf(bsdf: Any, socket_name: str, value: Any) -> None:
    """Safely assign a Principled BSDF input socket across Blender 4.x/5.3 builds."""
    sock = bsdf.inputs.get(socket_name)
    if sock is None or sock.is_linked:
        return
    if sock.type == "RGBA" and isinstance(value, (int, float)):
        sock.default_value = (float(value), float(value), float(value), 1.0)
    elif sock.type == "RGBA" and isinstance(value, (tuple, list)) and len(value) == 3:
        sock.default_value = (float(value[0]), float(value[1]), float(value[2]), 1.0)
    elif isinstance(sock.default_value, (int, float)) and isinstance(value, (tuple, list)):
        sock.default_value = float(value[0])
    else:
        sock.default_value = value


def _mix_float(
    nt: Any,
    fac: Any,
    val_a: Any,
    val_b: Any,
    clamp_result: bool = True,
) -> Any:
    """Blender 5.3 safe FLOAT `ShaderNodeMix` indexing `inputs[0], inputs[2], inputs[3] -> outputs[0]`."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    m.clamp_result = clamp_result
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, m.inputs[0])
    if isinstance(val_a, (int, float)):
        m.inputs[2].default_value = float(val_a)
    else:
        nt.links.new(val_a, m.inputs[2])
    if isinstance(val_b, (int, float)):
        m.inputs[3].default_value = float(val_b)
    else:
        nt.links.new(val_b, m.inputs[3])
    return m.outputs[0]


def _mix_rgba(
    nt: Any,
    fac: Any,
    col_a: Any,
    col_b: Any,
    blend_type: str = "MIX",
    clamp_result: bool = False,
) -> Any:
    """Blender 5.3 safe RGBA `ShaderNodeMix` indexing `inputs[0], inputs[6], inputs[7] -> outputs[2]`."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_result = clamp_result
    if isinstance(fac, (int, float)):
        m.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, m.inputs[0])
    if isinstance(col_a, (tuple, list)):
        m.inputs[6].default_value = tuple(col_a) if len(col_a) == 4 else (*col_a, 1.0)
    else:
        nt.links.new(col_a, m.inputs[6])
    if isinstance(col_b, (tuple, list)):
        m.inputs[7].default_value = tuple(col_b) if len(col_b) == 4 else (*col_b, 1.0)
    else:
        nt.links.new(col_b, m.inputs[7])
    return m.outputs[2]


def _add_shadow_ray_bypass(
    nt: Any,
    surface_sock: Any,
    out_node: Any,
    gate_sock: Any = None,
) -> Any:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so glass & FX never cast black shadows."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    if gate_sock is None:
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    else:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.use_clamp = True
        nt.links.new(lp.outputs["Is Shadow Ray"], mul.inputs[0])
        nt.links.new(gate_sock, mul.inputs[1])
        nt.links.new(mul.outputs["Value"], mix_sh.inputs["Fac"])

    nt.links.new(surface_sock, mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])
    return mix_sh


def _build_camera_front_gate(nt: Any) -> Any:
    """Return float socket `Is Camera Ray * (1.0 - Backfacing)` for clean hollow/optical FX."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    inv_bf = nt.nodes.new("ShaderNodeMath")
    inv_bf.operation = "SUBTRACT"
    inv_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    gate = nt.nodes.new("ShaderNodeMath")
    gate.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Is Camera Ray"], gate.inputs[0])
    nt.links.new(inv_bf.outputs["Value"], gate.inputs[1])
    return gate.outputs["Value"]


def _splice_roughness_range(nt: Any, bsdf: Any, to_min: float, to_max: float) -> None:
    """Remap an existing linked Roughness map into `[to_min, to_max]`, or set midpoint if unlinked."""
    r_sock = bsdf.inputs.get("Roughness")
    if r_sock is None:
        return
    if not r_sock.is_linked:
        r_sock.default_value = 0.5 * (to_min + to_max)
        return
    src = r_sock.links[0].from_socket
    nt.links.remove(r_sock.links[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = to_min
    mr.inputs["To Max"].default_value = to_max
    nt.links.new(src, mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], r_sock)


def _normalize_srgb_albedo_luma(
    nt: Any,
    luma_lo: float = 0.65,
    luma_hi: float = 1.15,
) -> None:
    """
    Neutralize source hue on sRGB image textures via `RGBToBW` and remap weave luminance into
    `[luma_lo, luma_hi]` before `tint_rgba` multiplication so jet-black & dark-indigo fabrics
    stay strictly true-to-albedo without grey washout.
    """
    for node in list(nt.nodes):
        if node.type != "TEX_IMAGE" or node.image is None:
            continue
        if node.image.colorspace_settings.name != "sRGB":
            continue
        out_col = node.outputs.get("Color")
        if out_col is None or not out_col.is_linked:
            continue
        targets = [lk.to_socket for lk in list(out_col.links)]
        for lk in list(out_col.links):
            nt.links.remove(lk)
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(out_col, bw.inputs[0])
        luma_col = _mix_rgba(
            nt,
            bw.outputs[0],
            (luma_lo, luma_lo, luma_lo, 1.0),
            (luma_hi, luma_hi, luma_hi, 1.0),
            blend_type="MIX",
            clamp_result=False,
        )
        for tgt in targets:
            nt.links.new(luma_col, tgt)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Mandatory AgX Non-Destructive MPFB2 4K Skin Grading (V16)
# ─────────────────────────────────────────────────────────────────────────────

def warm_grade_mpfb_skin(
    body_obj: Any,
    gamma: float = 1.16,
    saturation: float = 1.16,
    value: float = 0.84,
) -> None:
    """
    Non-destructively grade MPFB2 4K `ENHANCED_SSS` skin for Blender 5.3 `AgX`:
      - Copies shared materials and `GROUP` node trees per actor so actors never mutate each other.
      - Inserts `ShaderNodeGamma(1.16) -> ShaderNodeHueSaturation(Hue=0.495, Sat=1.16, Val=0.84)`
        directly onto every linked `Principled BSDF.Base Color`, preserving 100% of 4K pores/lips/brows.
      - Configures warm studio skin response (`Roughness = 0.44`, `Specular IOR Level = 0.42`,
        `Subsurface Weight = 0.26`, `Subsurface Radius = (1.0, 0.35, 0.20)`).
    """
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return

    visited: set[int] = set()

    def _walk(nt: Any) -> None:
        if nt is None:
            return
        tree_ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if tree_ptr in visited:
            return
        visited.add(tree_ptr)

        for node in list(nt.nodes):
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if node.node_tree.users > 1:
                    node.node_tree = node.node_tree.copy()
                _walk(node.node_tree)
            elif node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is not None and bc.is_linked:
                    src_link = bc.links[0]
                    src_sock = src_link.from_socket
                    if not getattr(src_sock.node, "name", "").startswith("AgX_SkinWarm_"):
                        nt.links.remove(src_link)
                        gam = nt.nodes.new("ShaderNodeGamma")
                        gam.name = "AgX_SkinWarm_Gamma"
                        gam.inputs["Gamma"].default_value = float(gamma)

                        hsv = nt.nodes.new("ShaderNodeHueSaturation")
                        hsv.name = "AgX_SkinWarm_HSV"
                        hsv.inputs["Hue"].default_value = 0.495
                        hsv.inputs["Saturation"].default_value = float(saturation)
                        hsv.inputs["Value"].default_value = float(value)

                        nt.links.new(src_sock, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], bc)

                _set_bsdf(node, "Roughness", 0.44)
                _set_bsdf(node, "Specular IOR Level", 0.42)
                if "Specular" in node.inputs and "Specular IOR Level" not in node.inputs:
                    _set_bsdf(node, "Specular", 0.42)
                _set_bsdf(node, "Subsurface Weight", 0.26)
                _set_bsdf(node, "Subsurface Radius", (1.0, 0.35, 0.20))
                if hasattr(node, "subsurface_method"):
                    try:
                        node.subsurface_method = "RANDOM_WALK_SKIN"
                    except TypeError:
                        try:
                            node.subsurface_method = "RANDOM_WALK"
                        except TypeError:
                            pass

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        _walk(mat.node_tree)


def bind_stress_wave_origin(mat: Any, origin_obj: Any) -> None:
    """
    Optional helper allowing `hero_armor_asset.py` to bind `kevlar_stress_wave`'s local-space
    `TexCoord.Object` node to a Stage 3 impact-center Empty (e.g. when individual 3D yarn curves
    each have separate object origins instead of sharing `STAGE3_ORIGIN`).
    """
    if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None:
        return
    tc = mat.node_tree.nodes.get("StressWave_TexCoord")
    if tc is not None and origin_obj is not None:
        tc.object = origin_obj


# ─────────────────────────────────────────────────────────────────────────────
# 3. Procedural PBR Shader Factories (100% Local/Object Space, Anti-Toy V16)
# ─────────────────────────────────────────────────────────────────────────────

def _make_3layer_pbr(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    rough_lo: float = 0.35,
    rough_hi: float = 0.58,
    metallic: float = 0.0,
    coat: float = 0.0,
    coat_rough: float = 0.14,
    sheen: float = 0.0,
    sss: float = 0.0,
    sss_radius: tuple[float, float, float] = (1.0, 0.35, 0.20),
    spec_ior: float = 0.45,
    noise_scale: float = 12.0,
    bump_scale: float = 95.0,
    bump_dist: float = 0.0015,
    bump_str: float = 0.08,
) -> Any:
    """3-Layer Anti-Toy Object-Space Procedural PBR (Macro Breakup + Roughness Map + Micro Bump)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", metallic)
    _set_bsdf(bsdf, "Specular IOR Level", spec_ior)
    if coat > 0.0:
        _set_bsdf(bsdf, "Coat Weight", coat)
        _set_bsdf(bsdf, "Coat Roughness", coat_rough)
    if sheen > 0.0:
        _set_bsdf(bsdf, "Sheen Weight", sheen)
        _set_bsdf(bsdf, "Sheen Roughness", 0.58)
    if sss > 0.0:
        _set_bsdf(bsdf, "Subsurface Weight", sss)
        _set_bsdf(bsdf, "Subsurface Scale", 0.014)
        _set_bsdf(bsdf, "Subsurface Radius", sss_radius)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = noise_scale
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    col_out = _mix_rgba(nt, n_macro.outputs["Fac"], rgb_a, rgb_b)
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_str > 0.0:
        n_micro = nt.nodes.new("ShaderNodeTexNoise")
        n_micro.inputs["Scale"].default_value = bump_scale
        n_micro.inputs["Detail"].default_value = 8.0
        n_micro.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_vdi30_polymer(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    rough_lo: float = 0.36,
    rough_hi: float = 0.48,
    ior: float = 1.49,
    coat: float = 0.08,
    coat_rough: float = 0.26,
    spec_ior: float = 0.46,
    noise_scale: float = 550.0,
    voronoi_scale: float = 1100.0,
    bump_dist: float = 0.0005,
    bump_str: float = 0.28,
) -> Any:
    """VDI-30 Pebbled Injection-Molded Polymer (`Noise + Voronoi Smooth F1` micro-stipple in Object space)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "IOR", ior)
    _set_bsdf(bsdf, "Coat Weight", coat)
    _set_bsdf(bsdf, "Coat Roughness", coat_rough)
    _set_bsdf(bsdf, "Specular IOR Level", spec_ior)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_wear = nt.nodes.new("ShaderNodeTexNoise")
    n_wear.inputs["Scale"].default_value = 18.0
    n_wear.inputs["Detail"].default_value = 5.0
    n_wear.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_wear.inputs["Vector"])

    col_out = _mix_rgba(nt, n_wear.outputs["Fac"], rgb_a, rgb_b)
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(n_wear.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    n_peb = nt.nodes.new("ShaderNodeTexNoise")
    n_peb.inputs["Scale"].default_value = noise_scale
    n_peb.inputs["Detail"].default_value = 9.0
    n_peb.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_peb.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value = voronoi_scale
    if "Smoothness" in vor.inputs:
        vor.inputs["Smoothness"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    pebble_h = _mix_float(nt, 0.52, n_peb.outputs["Fac"], vor.outputs["Distance"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = bump_dist
    nt.links.new(pebble_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_anisotropic_metal(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    metallic: float = 0.94,
    rough_lo: float = 0.16,
    rough_hi: float = 0.28,
    anisotropic: float = 0.55,
    coat: float = 0.22,
    coat_rough: float = 0.08,
    stretch: tuple[float, float, float] = (1.5, 22.0, 22.0),
    grain_scale: float = 65.0,
    bump_dist: float = 0.0004,
    bump_str: float = 0.06,
) -> Any:
    """Machined / blued / honed anisotropic steel, brass, copper, or lead PBR shader."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", metallic)
    _set_bsdf(bsdf, "Anisotropic", anisotropic)
    if coat > 0.0:
        _set_bsdf(bsdf, "Coat Weight", coat)
        _set_bsdf(bsdf, "Coat Roughness", coat_rough)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_brush = nt.nodes.new("ShaderNodeTexNoise")
    n_brush.inputs["Scale"].default_value = grain_scale
    n_brush.inputs["Detail"].default_value = 9.0
    n_brush.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], n_brush.inputs["Vector"])

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 14.0
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    fac_mix = _mix_float(nt, 0.45, n_macro.outputs["Fac"], n_brush.outputs["Fac"])
    col_out = _mix_rgba(nt, fac_mix, rgb_a, rgb_b)
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(fac_mix, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_str > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(n_brush.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_flat_stage_mat(
    name: str,
    linear_rgb: tuple[float, float, float],
    roughness: float = 0.92,
    metallic: float = 0.0,
    spec_ior: float = 0.08,
) -> Any:
    """Clean studio cyclorama sweep with calibrated linear albedo."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Base Color", linear_rgb)
    _set_bsdf(bsdf, "Metallic", metallic)
    _set_bsdf(bsdf, "Roughness", roughness)
    _set_bsdf(bsdf, "Specular IOR Level", spec_ior)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_emissive_mat(
    name: str,
    rgb: tuple[float, float, float],
    strength: float,
    unshaded: bool = False,
    shadow_bypass: bool = False,
    base_rgb: tuple[float, float, float] | None = None,
    roughness: float = 0.22,
) -> Any:
    """Calibrated emissive shader for troffers, tritium dots, calipers, and indicators."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if unshaded:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*rgb, 1.0)
        em.inputs["Strength"].default_value = strength
        surf_sock = em.outputs["Emission"]
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf(bsdf, "Base Color", base_rgb or rgb)
        _set_bsdf(bsdf, "Roughness", roughness)
        _set_bsdf(bsdf, "Coat Weight", 0.35)
        _set_bsdf(bsdf, "Emission Color", rgb)
        _set_bsdf(bsdf, "Emission Strength", strength)
        surf_sock = bsdf.outputs["BSDF"]

    if shadow_bypass:
        _add_shadow_ray_bypass(nt, surf_sock, out)
    else:
        nt.links.new(surf_sock, out.inputs["Surface"])
    return mat


# ─────────────────────────────────────────────────────────────────────────────
# 4. Real 2K CC0 PBR Builders via `src/cc0_assets.py` (with Offline Fallbacks)
# ─────────────────────────────────────────────────────────────────────────────

def _build_concrete_lab() -> Any:
    try:
        maps = cc0_assets.fetch_ambientcg_pbr("Concrete034", res="2K-JPG")
        mat = cc0_assets.build_pbr_material(
            "Mat_ConcreteLab",
            maps,
            scale=0.45,
            box_projection=True,
            box_blend=0.25,
            normal_strength=0.90,
            roughness_mult=1.05,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _splice_roughness_range(nt, bsdf, 0.64, 0.88)
        _set_bsdf(bsdf, "Specular IOR Level", 0.32)
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[explainer_materials] CC0 Concrete034 fallback ({exc})")
        return _make_3layer_pbr(
            "Mat_ConcreteLab",
            rgb_a=(0.21, 0.22, 0.23),
            rgb_b=(0.13, 0.14, 0.15),
            rough_lo=0.68,
            rough_hi=0.88,
            spec_ior=0.30,
            noise_scale=2.2,
            bump_scale=48.0,
            bump_dist=0.0025,
            bump_str=0.18,
        )


def _build_brushed_steel() -> Any:
    try:
        maps = cc0_assets.fetch_ambientcg_pbr("Metal009", res="2K-JPG")
        mat = cc0_assets.build_pbr_material(
            "Mat_BrushedSteel",
            maps,
            scale=1.6,
            box_projection=True,
            box_blend=0.25,
            normal_strength=0.75,
            roughness_mult=0.85,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _set_bsdf(bsdf, "Metallic", 0.94)
        _set_bsdf(bsdf, "Anisotropic", 0.48)
        _set_bsdf(bsdf, "Coat Weight", 0.14)
        _set_bsdf(bsdf, "Coat Roughness", 0.10)
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[explainer_materials] CC0 Metal009 fallback ({exc})")
        return _make_anisotropic_metal(
            "Mat_BrushedSteel",
            rgb_a=(0.56, 0.59, 0.63),
            rgb_b=(0.38, 0.41, 0.45),
            metallic=0.94,
            rough_lo=0.18,
            rough_hi=0.34,
            anisotropic=0.50,
            coat=0.14,
            stretch=(1.2, 18.0, 18.0),
            grain_scale=48.0,
            bump_str=0.07,
        )


def _build_cordura_1000d() -> Any:
    """Jet-black 1000D Cordura tactical carrier `(0.012, 0.014, 0.017)` with dark charcoal Sheen Tint."""
    try:
        maps = cc0_assets.fetch_polyhaven_pbr("fabric_pattern_07", res="2k")
        mat = cc0_assets.build_pbr_material(
            "Mat_Cordura1000D",
            maps,
            scale=18.0,
            box_projection=True,
            box_blend=0.25,
            normal_strength=0.92,
            roughness_mult=1.0,
            tint_rgba=(0.012, 0.014, 0.017, 1.0),
        )
        nt = mat.node_tree
        _normalize_srgb_albedo_luma(nt, luma_lo=0.65, luma_hi=1.15)
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _splice_roughness_range(nt, bsdf, 0.80, 0.88)
        _set_bsdf(bsdf, "Sheen Weight", 0.25)
        _set_bsdf(bsdf, "Sheen Roughness", 0.72)
        _set_bsdf(bsdf, "Sheen Tint", (0.12, 0.14, 0.17, 1.0))
        _set_bsdf(bsdf, "Specular IOR Level", 0.18)
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[explainer_materials] CC0 fabric_pattern_07 fallback ({exc})")
        mat = bpy.data.materials.new(name="Mat_Cordura1000D")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf(bsdf, "Roughness", 0.84)
        _set_bsdf(bsdf, "Sheen Weight", 0.25)
        _set_bsdf(bsdf, "Sheen Roughness", 0.72)
        _set_bsdf(bsdf, "Sheen Tint", (0.12, 0.14, 0.17, 1.0))
        _set_bsdf(bsdf, "Specular IOR Level", 0.18)

        tc = nt.nodes.new("ShaderNodeTexCoord")
        wx = nt.nodes.new("ShaderNodeTexWave")
        wx.wave_type = "BANDS"
        wx.bands_direction = "X"
        wx.inputs["Scale"].default_value = 220.0
        wx.inputs["Distortion"].default_value = 0.6
        nt.links.new(tc.outputs["Object"], wx.inputs["Vector"])

        wy = nt.nodes.new("ShaderNodeTexWave")
        wy.wave_type = "BANDS"
        wy.bands_direction = "Y"
        wy.inputs["Scale"].default_value = 220.0
        wy.inputs["Distortion"].default_value = 0.6
        nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])

        weave = _mix_float(nt, 0.5, wx.outputs["Fac"], wy.outputs["Fac"])
        col = _mix_rgba(nt, weave, (0.009, 0.011, 0.013), (0.015, 0.017, 0.021))
        nt.links.new(col, bsdf.inputs["Base Color"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.30
        bump.inputs["Distance"].default_value = 0.0008
        nt.links.new(weave, bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat


def _build_denim_tactical() -> Any:
    try:
        maps = cc0_assets.fetch_polyhaven_pbr("denim_fabric", res="2k")
        mat = cc0_assets.build_pbr_material(
            "Mat_DenimTactical",
            maps,
            scale=6.0,
            box_projection=True,
            box_blend=0.25,
            normal_strength=0.88,
            roughness_mult=1.0,
            tint_rgba=(0.015, 0.024, 0.046, 1.0),
        )
        nt = mat.node_tree
        _normalize_srgb_albedo_luma(nt, luma_lo=0.65, luma_hi=1.20)
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _splice_roughness_range(nt, bsdf, 0.78, 0.92)
        _set_bsdf(bsdf, "Sheen Weight", 0.25)
        _set_bsdf(bsdf, "Sheen Roughness", 0.68)
        _set_bsdf(bsdf, "Sheen Tint", (0.12, 0.18, 0.30, 1.0))
        _set_bsdf(bsdf, "Specular IOR Level", 0.18)
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[explainer_materials] CC0 denim_fabric fallback ({exc})")
        mat = _make_3layer_pbr(
            "Mat_DenimTactical",
            rgb_a=(0.011, 0.018, 0.036),
            rgb_b=(0.019, 0.030, 0.056),
            rough_lo=0.78,
            rough_hi=0.92,
            sheen=0.25,
            spec_ior=0.18,
            noise_scale=18.0,
            bump_scale=520.0,
            bump_dist=0.0007,
            bump_str=0.24,
        )
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _set_bsdf(bsdf, "Sheen Roughness", 0.68)
        _set_bsdf(bsdf, "Sheen Tint", (0.12, 0.18, 0.30, 1.0))
        return mat


# ─────────────────────────────────────────────────────────────────────────────
# 5. Glock 19 Gen 5 & Ballistic Projectile / Volumetric FX Shaders
# ─────────────────────────────────────────────────────────────────────────────

def _build_glock_polymer_stipple() -> Any:
    """Glock 19 Gen 5 RTF4 pyramidal dot-matrix grip stippling (`Voronoi F1 CHEBYCHEV 2200`)."""
    mat = bpy.data.materials.new(name="Mat_GlockPolymerStipple")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "IOR", 1.49)
    _set_bsdf(bsdf, "Specular IOR Level", 0.30)
    _set_bsdf(bsdf, "Coat Weight", 0.02)
    _set_bsdf(bsdf, "Coat Roughness", 0.38)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    if hasattr(vor, "distance"):
        try:
            vor.distance = "CHEBYCHEV"
        except TypeError:
            pass
    vor.inputs["Scale"].default_value = 2200.0
    if "Randomness" in vor.inputs:
        vor.inputs["Randomness"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    mr_stud = nt.nodes.new("ShaderNodeMapRange")
    mr_stud.clamp = True
    mr_stud.interpolation_type = "SMOOTHSTEP"
    mr_stud.inputs["From Min"].default_value = 0.0
    mr_stud.inputs["From Max"].default_value = 0.52
    mr_stud.inputs["To Min"].default_value = 1.0
    mr_stud.inputs["To Max"].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], mr_stud.inputs["Value"])

    n_grit = nt.nodes.new("ShaderNodeTexNoise")
    n_grit.inputs["Scale"].default_value = 1600.0
    n_grit.inputs["Detail"].default_value = 8.0
    n_grit.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_grit.inputs["Vector"])

    stipple_h = _mix_float(nt, 0.14, mr_stud.outputs["Result"], n_grit.outputs["Fac"])
    col_out = _mix_rgba(nt, stipple_h, (0.007, 0.0085, 0.010), (0.013, 0.0155, 0.018))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.66
    mr_r.inputs["To Max"].default_value = 0.56
    nt.links.new(stipple_h, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.0007
    nt.links.new(stipple_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_glock_ndlc_steel() -> Any:
    """Glock Gen 5 nDLC Melonite black-blue steel with Pointiness chamfer holster wear."""
    mat = bpy.data.materials.new(name="Mat_GlockNDLCSteel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.96)
    _set_bsdf(bsdf, "Anisotropic", 0.55)
    _set_bsdf(bsdf, "Coat Weight", 0.24)
    _set_bsdf(bsdf, "Coat Roughness", 0.12)
    _set_bsdf(bsdf, "Coat IOR", 1.52)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 24.0, 24.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_brush = nt.nodes.new("ShaderNodeTexNoise")
    n_brush.inputs["Scale"].default_value = 76.0
    n_brush.inputs["Detail"].default_value = 9.0
    n_brush.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], n_brush.inputs["Vector"])

    n_oil = nt.nodes.new("ShaderNodeTexNoise")
    n_oil.inputs["Scale"].default_value = 14.0
    n_oil.inputs["Detail"].default_value = 6.0
    n_oil.inputs["Roughness"].default_value = 0.58
    n_oil.inputs["Distortion"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], n_oil.inputs["Vector"])

    oil_brush = _mix_float(nt, 0.42, n_oil.outputs["Fac"], n_brush.outputs["Fac"])
    body_col = _mix_rgba(nt, oil_brush, (0.018, 0.021, 0.026), (0.026, 0.029, 0.034))

    mr_edge = nt.nodes.new("ShaderNodeMapRange")
    mr_edge.clamp = True
    mr_edge.interpolation_type = "SMOOTHSTEP"
    mr_edge.inputs["From Min"].default_value = 0.515
    mr_edge.inputs["From Max"].default_value = 0.585
    mr_edge.inputs["To Min"].default_value = 0.0
    mr_edge.inputs["To Max"].default_value = 1.0
    nt.links.new(geom.outputs["Pointiness"], mr_edge.inputs["Value"])

    n_scuff = nt.nodes.new("ShaderNodeTexNoise")
    n_scuff.inputs["Scale"].default_value = 48.0
    n_scuff.inputs["Detail"].default_value = 6.0
    n_scuff.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], n_scuff.inputs["Vector"])

    mr_scuff = nt.nodes.new("ShaderNodeMapRange")
    mr_scuff.clamp = True
    mr_scuff.inputs["From Min"].default_value = 0.25
    mr_scuff.inputs["From Max"].default_value = 0.80
    mr_scuff.inputs["To Min"].default_value = 0.45
    mr_scuff.inputs["To Max"].default_value = 1.0
    nt.links.new(n_scuff.outputs["Fac"], mr_scuff.inputs["Value"])

    edge_wear = nt.nodes.new("ShaderNodeMath")
    edge_wear.operation = "MULTIPLY"
    edge_wear.use_clamp = True
    nt.links.new(mr_edge.outputs["Result"], edge_wear.inputs[0])
    nt.links.new(mr_scuff.outputs["Result"], edge_wear.inputs[1])

    final_col = _mix_rgba(nt, edge_wear.outputs["Value"], body_col, (0.14, 0.15, 0.17))
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["From Min"].default_value = 0.20
    mr_r.inputs["From Max"].default_value = 0.82
    mr_r.inputs["To Min"].default_value = 0.16
    mr_r.inputs["To Max"].default_value = 0.30
    nt.links.new(oil_brush, mr_r.inputs["Value"])

    final_r = _mix_float(nt, edge_wear.outputs["Value"], mr_r.outputs["Result"], 0.14, clamp_result=True)
    nt.links.new(final_r, bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.00035
    nt.links.new(n_brush.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_muzzle_flame() -> Any:
    """3-Zone Blackbody Muzzle Flame with `(1 - Facing)^2.6` smooth falloff & Shadow-Ray Bypass."""
    mat = bpy.data.materials.new(name="Mat_MuzzleFlame")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    v_len = nt.nodes.new("ShaderNodeVectorMath")
    v_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], v_len.inputs[0])

    n_turb = nt.nodes.new("ShaderNodeTexNoise")
    n_turb.inputs["Scale"].default_value = 28.0
    n_turb.inputs["Detail"].default_value = 6.0
    n_turb.inputs["Roughness"].default_value = 0.62
    n_turb.inputs["Distortion"].default_value = 0.85
    nt.links.new(tc.outputs["Object"], n_turb.inputs["Vector"])

    norm_d = nt.nodes.new("ShaderNodeMapRange")
    norm_d.clamp = True
    norm_d.inputs["From Min"].default_value = 0.0
    norm_d.inputs["From Max"].default_value = 0.145
    norm_d.inputs["To Min"].default_value = 0.0
    norm_d.inputs["To Max"].default_value = 1.0
    nt.links.new(v_len.outputs["Value"], norm_d.inputs["Value"])

    zone_t = _mix_float(nt, 0.28, norm_d.outputs["Result"], n_turb.outputs["Fac"], clamp_result=True)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.00, 0.86, 0.30, 1.0)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (0.58, 0.05, 0.004, 1.0)
    e_core = ramp.color_ramp.elements.new(0.30)
    e_core.color = (1.00, 0.52, 0.12, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.66)
    e_mid.color = (0.96, 0.22, 0.018, 1.0)
    nt.links.new(zone_t, ramp.inputs["Fac"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50

    inv_face = nt.nodes.new("ShaderNodeMath")
    inv_face.operation = "SUBTRACT"
    inv_face.use_clamp = True
    inv_face.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_face.inputs[1])

    soft_edge = nt.nodes.new("ShaderNodeMath")
    soft_edge.operation = "POWER"
    soft_edge.use_clamp = True
    soft_edge.inputs[1].default_value = 2.6
    nt.links.new(inv_face.outputs["Value"], soft_edge.inputs[0])

    turb_mod = nt.nodes.new("ShaderNodeMapRange")
    turb_mod.clamp = True
    turb_mod.interpolation_type = "SMOOTHSTEP"
    turb_mod.inputs["From Min"].default_value = 0.26
    turb_mod.inputs["From Max"].default_value = 0.84
    turb_mod.inputs["To Min"].default_value = 0.04
    turb_mod.inputs["To Max"].default_value = 1.0
    nt.links.new(n_turb.outputs["Fac"], turb_mod.inputs["Value"])

    tip_fade = nt.nodes.new("ShaderNodeMapRange")
    tip_fade.clamp = True
    tip_fade.interpolation_type = "SMOOTHSTEP"
    tip_fade.inputs["From Min"].default_value = 0.08
    tip_fade.inputs["From Max"].default_value = 0.95
    tip_fade.inputs["To Min"].default_value = 1.0
    tip_fade.inputs["To Max"].default_value = 0.0
    nt.links.new(norm_d.outputs["Result"], tip_fade.inputs["Value"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(soft_edge.outputs["Value"], m1.inputs[0])
    nt.links.new(turb_mod.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(tip_fade.outputs["Result"], m2.inputs[1])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    inv_bf = nt.nodes.new("ShaderNodeMath")
    inv_bf.operation = "SUBTRACT"
    inv_bf.use_clamp = True
    inv_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    lp = nt.nodes.new("ShaderNodeLightPath")
    cam_or_gloss = nt.nodes.new("ShaderNodeMath")
    cam_or_gloss.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], cam_or_gloss.inputs[0])
    nt.links.new(lp.outputs["Is Glossy Ray"], cam_or_gloss.inputs[1])

    ray_gate = nt.nodes.new("ShaderNodeMath")
    ray_gate.operation = "MULTIPLY"
    nt.links.new(cam_or_gloss.outputs["Value"], ray_gate.inputs[0])
    nt.links.new(inv_bf.outputs["Value"], ray_gate.inputs[1])

    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    nt.links.new(ray_gate.outputs["Value"], m3.inputs[1])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 9.5
    nt.links.new(m3.outputs["Value"], em_str.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em_str.outputs["Value"], em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _add_shadow_ray_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_spark_amber() -> Any:
    """Hot 3400K ballistic spark emissive (`Strength = 22.0`) with blackbody color & shadow bypass."""
    mat = bpy.data.materials.new(name="Mat_SparkAmber")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bb = nt.nodes.new("ShaderNodeBlackbody")
    bb.inputs["Temperature"].default_value = 3400.0

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 22.0
    nt.links.new(bb.outputs["Color"], em.inputs["Color"])

    _add_shadow_ray_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_vortex_cyan() -> Any:
    """Translucent cyan aerodynamic supersonic vortex ring shader with shadow bypass."""
    mat = bpy.data.materials.new(name="Mat_VortexCyan")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_air = nt.nodes.new("ShaderNodeTexNoise")
    n_air.inputs["Scale"].default_value = 22.0
    n_air.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_air.inputs["Vector"])

    mr_air = nt.nodes.new("ShaderNodeMapRange")
    mr_air.clamp = True
    mr_air.inputs["From Min"].default_value = 0.25
    mr_air.inputs["From Max"].default_value = 0.85
    mr_air.inputs["To Min"].default_value = 0.35
    mr_air.inputs["To Max"].default_value = 1.0
    nt.links.new(n_air.outputs["Fac"], mr_air.inputs["Value"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36

    cam_front = _build_camera_front_gate(nt)

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], m1.inputs[0])
    nt.links.new(mr_air.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(cam_front, m2.inputs[1])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 2.6
    nt.links.new(m2.outputs["Value"], em_str.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.24, 0.88, 1.00, 1.0)
    nt.links.new(em_str.outputs["Value"], em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _add_shadow_ray_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_smoke_volume() -> Any:
    """Low-density backlit gunsmoke / SiC dust `Principled Volume` (`Density 0.14`, clean GPU OIDN)."""
    mat = bpy.data.materials.new(name="Mat_SmokeVolume")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    if "Color" in vol.inputs:
        vol.inputs["Color"].default_value = (0.76, 0.78, 0.80, 1.0)
    if "Anisotropy" in vol.inputs:
        vol.inputs["Anisotropy"].default_value = 0.38

    tc = nt.nodes.new("ShaderNodeTexCoord")

    v_sub = nt.nodes.new("ShaderNodeVectorMath")
    v_sub.operation = "SUBTRACT"
    v_sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs["Generated"], v_sub.inputs[0])

    v_len = nt.nodes.new("ShaderNodeVectorMath")
    v_len.operation = "LENGTH"
    nt.links.new(v_sub.outputs["Vector"], v_len.inputs[0])

    falloff = nt.nodes.new("ShaderNodeMapRange")
    falloff.clamp = True
    falloff.interpolation_type = "SMOOTHSTEP"
    falloff.inputs["From Min"].default_value = 0.14
    falloff.inputs["From Max"].default_value = 0.48
    falloff.inputs["To Min"].default_value = 1.0
    falloff.inputs["To Max"].default_value = 0.0
    nt.links.new(v_len.outputs["Value"], falloff.inputs["Value"])

    n_wisp = nt.nodes.new("ShaderNodeTexNoise")
    n_wisp.inputs["Scale"].default_value = 5.5
    n_wisp.inputs["Detail"].default_value = 5.0
    n_wisp.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_wisp.inputs["Vector"])

    wisp_mod = nt.nodes.new("ShaderNodeMapRange")
    wisp_mod.clamp = True
    wisp_mod.inputs["From Min"].default_value = 0.25
    wisp_mod.inputs["From Max"].default_value = 0.82
    wisp_mod.inputs["To Min"].default_value = 0.35
    wisp_mod.inputs["To Max"].default_value = 1.0
    nt.links.new(n_wisp.outputs["Fac"], wisp_mod.inputs["Value"])

    m_shape = nt.nodes.new("ShaderNodeMath")
    m_shape.operation = "MULTIPLY"
    nt.links.new(falloff.outputs["Result"], m_shape.inputs[0])
    nt.links.new(wisp_mod.outputs["Result"], m_shape.inputs[1])

    m_dens = nt.nodes.new("ShaderNodeMath")
    m_dens.operation = "MULTIPLY"
    m_dens.inputs[1].default_value = 0.14
    nt.links.new(m_shape.outputs["Value"], m_dens.inputs[0])

    nt.links.new(m_dens.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


# ─────────────────────────────────────────────────────────────────────────────
# 6. All 7 Bulletproof Jacket Layers + HERO Supersonic Stress-Wave Shader
# ─────────────────────────────────────────────────────────────────────────────

def _build_ripstop_sleeve() -> Any:
    """Waterproof heat-sealed charcoal-slate TPU-coated ripstop nylon sleeve (tri-axial square grid)."""
    mat = bpy.data.materials.new(name="Mat_RipstopSleeve")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.48)
    _set_bsdf(bsdf, "Coat Weight", 0.30)
    _set_bsdf(bsdf, "Coat Roughness", 0.14)
    _set_bsdf(bsdf, "Sheen Weight", 0.10)
    _set_bsdf(bsdf, "Sheen Roughness", 0.55)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Normal"], sep_n.inputs["Vector"])

    axis_ridges: list[Any] = []
    for axis in ("X", "Y", "Z"):
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = axis
        w.wave_profile = "SIN"
        w.inputs["Scale"].default_value = 160.0
        w.inputs["Distortion"].default_value = 0.18
        w.inputs["Detail"].default_value = 1.5
        nt.links.new(tc.outputs["Object"], w.inputs["Vector"])

        mr_ridge = nt.nodes.new("ShaderNodeMapRange")
        mr_ridge.clamp = True
        mr_ridge.interpolation_type = "SMOOTHSTEP"
        mr_ridge.inputs["From Min"].default_value = 0.74
        mr_ridge.inputs["From Max"].default_value = 0.95
        mr_ridge.inputs["To Min"].default_value = 0.0
        mr_ridge.inputs["To Max"].default_value = 1.0
        nt.links.new(w.outputs["Fac"], mr_ridge.inputs["Value"])

        abs_n = nt.nodes.new("ShaderNodeMath")
        abs_n.operation = "ABSOLUTE"
        nt.links.new(sep_n.outputs[axis], abs_n.inputs[0])

        vis = nt.nodes.new("ShaderNodeMapRange")
        vis.clamp = True
        vis.interpolation_type = "SMOOTHSTEP"
        vis.inputs["From Min"].default_value = 0.72
        vis.inputs["From Max"].default_value = 0.92
        vis.inputs["To Min"].default_value = 1.0
        vis.inputs["To Max"].default_value = 0.0
        nt.links.new(abs_n.outputs["Value"], vis.inputs["Value"])

        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.use_clamp = True
        nt.links.new(mr_ridge.outputs["Result"], mul.inputs[0])
        nt.links.new(vis.outputs["Result"], mul.inputs[1])
        axis_ridges.append(mul.outputs["Value"])

    max_xy = nt.nodes.new("ShaderNodeMath")
    max_xy.operation = "MAXIMUM"
    nt.links.new(axis_ridges[0], max_xy.inputs[0])
    nt.links.new(axis_ridges[1], max_xy.inputs[1])

    grid = nt.nodes.new("ShaderNodeMath")
    grid.operation = "MAXIMUM"
    grid.use_clamp = True
    nt.links.new(max_xy.outputs["Value"], grid.inputs[0])
    nt.links.new(axis_ridges[2], grid.inputs[1])

    n_crinkle = nt.nodes.new("ShaderNodeTexNoise")
    n_crinkle.inputs["Scale"].default_value = 18.0
    n_crinkle.inputs["Detail"].default_value = 5.0
    n_crinkle.inputs["Roughness"].default_value = 0.52
    nt.links.new(tc.outputs["Object"], n_crinkle.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 480.0
    n_fine.inputs["Detail"].default_value = 6.0
    n_fine.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    cell_col = _mix_rgba(nt, n_crinkle.outputs["Fac"], (0.028, 0.034, 0.042), (0.035, 0.041, 0.050))
    col_out = _mix_rgba(nt, grid.outputs["Value"], cell_col, (0.044, 0.052, 0.062))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_cell_r = nt.nodes.new("ShaderNodeMapRange")
    mr_cell_r.clamp = True
    mr_cell_r.inputs["To Min"].default_value = 0.32
    mr_cell_r.inputs["To Max"].default_value = 0.38
    nt.links.new(n_crinkle.outputs["Fac"], mr_cell_r.inputs["Value"])

    rough_out = _mix_float(nt, grid.outputs["Value"], mr_cell_r.outputs["Result"], 0.44, clamp_result=True)
    nt.links.new(rough_out, bsdf.inputs["Roughness"])

    bump_h = _mix_float(nt, 0.20, grid.outputs["Value"], n_fine.outputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.00055
    nt.links.new(bump_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_kevlar_weave_base(nt: Any, tc: Any, bsdf: Any) -> Any:
    """Wire rich golden para-aramid Kevlar-29 weave color, roughness, and bump onto `bsdf`."""
    _set_bsdf(bsdf, "Metallic", 0.10)
    _set_bsdf(bsdf, "Anisotropic", 0.55)
    _set_bsdf(bsdf, "Specular IOR Level", 0.48)
    _set_bsdf(bsdf, "Sheen Weight", 0.38)
    _set_bsdf(bsdf, "Sheen Roughness", 0.48)
    _set_bsdf(bsdf, "Sheen Tint", (0.95, 0.62, 0.08, 1.0))
    _set_bsdf(bsdf, "Coat Weight", 0.06)
    _set_bsdf(bsdf, "Coat Roughness", 0.30)

    wave_y = nt.nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "Y"
    wave_y.inputs["Scale"].default_value = 140.0
    wave_y.inputs["Distortion"].default_value = 1.4
    wave_y.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], wave_y.inputs["Vector"])

    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 140.0
    wave_z.inputs["Distortion"].default_value = 1.4
    wave_z.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], wave_z.inputs["Vector"])

    weave_yz = _mix_float(nt, 0.50, wave_y.outputs["Fac"], wave_z.outputs["Fac"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 420.0
    n_micro.inputs["Detail"].default_value = 8.0
    n_micro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    fiber_mix = _mix_float(nt, 0.32, weave_yz, n_micro.outputs["Fac"])
    col_out = _mix_rgba(nt, fiber_mix, (0.62, 0.35, 0.035), (0.86, 0.54, 0.072))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.48
    mr_r.inputs["To Max"].default_value = 0.62
    nt.links.new(fiber_mix, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(fiber_mix, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return fiber_mix


def _build_kevlar_gold() -> Any:
    """Rich saturated golden para-aramid Kevlar-29 amber fibers with crisp cross-ply micro-weave bump."""
    mat = bpy.data.materials.new(name="Mat_KevlarGold")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    _build_kevlar_weave_base(nt, tc, bsdf)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_kevlar_stress_wave() -> Any:
    """
    HERO MONEY-SHOT SHADER (Beat 3, `f=721..1230` at `STAGE3_ORIGIN`):
      - Authentic golden woven para-aramid Kevlar-29 base (`Base Color`, `Roughness`, `Bump`, `Anisotropic`).
      - 100% local-space `TexCoord.Object` Y-Z planar radial distance `r_yz = sqrt(Y^2 + Z^2)`
        so the supersonic wavefront stays dead-centered on the bullet nose even as the transverse
        pyramid cone deflects `+32 mm` along `+X`.
      - Driven by a keyframed `ShaderNodeValue` (`StressWave_RadiusM`) synced frame-accurately to
        `C.stage3_stress_wave_radius_m_at(f)` plus `StressWave_Intensity` (full blaze during Beat 3,
        gentle warm cool-down in Beat 4 cutaway, `0.0` outside Stage 3).
      - Produces a blazing golden-cyan `7,500 m/s` leading shockfront ring (`|r_yz - R| < 11 mm`)
        trailing concentric recruited-yarn acoustic ripples across all 240+ 3D yarns.
    """
    mat = bpy.data.materials.new(name="Mat_KevlarStressWave")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "StressWave_TexCoord"
    tc.label = "StressWave TexCoord (Object)"

    fiber_mix = _build_kevlar_weave_base(nt, tc, bsdf)

    # ── Keyframed Value Nodes (driven directly from `explainer_contract.py`) ──
    val_radius = nt.nodes.new("ShaderNodeValue")
    val_radius.name = "StressWave_RadiusM"
    val_radius.label = "StressWave Radius (m)"
    val_radius.outputs[0].default_value = 0.0

    val_intensity = nt.nodes.new("ShaderNodeValue")
    val_intensity.name = "StressWave_Intensity"
    val_intensity.label = "StressWave Intensity"
    val_intensity.outputs[0].default_value = 0.0

    # ── Local-Space Y-Z Planar Radial Distance `r_yz = length(Object * (0, 1, 1))` ──
    yz_proj = nt.nodes.new("ShaderNodeVectorMath")
    yz_proj.operation = "MULTIPLY"
    yz_proj.inputs[1].default_value = (0.0, 1.0, 1.0)
    nt.links.new(tc.outputs["Object"], yz_proj.inputs[0])

    r_yz = nt.nodes.new("ShaderNodeVectorMath")
    r_yz.operation = "LENGTH"
    nt.links.new(yz_proj.outputs["Vector"], r_yz.inputs[0])

    # Signed & unsigned distance to supersonic wavefront `R`
    delta_r = nt.nodes.new("ShaderNodeMath")
    delta_r.operation = "SUBTRACT"
    nt.links.new(r_yz.outputs["Value"], delta_r.inputs[0])
    nt.links.new(val_radius.outputs[0], delta_r.inputs[1])

    abs_dr = nt.nodes.new("ShaderNodeMath")
    abs_dr.operation = "ABSOLUTE"
    nt.links.new(delta_r.outputs["Value"], abs_dr.inputs[0])

    # Razor-sharp blazing supersonic leading ring core (11 mm half-width) + golden energy aura (28 mm)
    ring_core = nt.nodes.new("ShaderNodeMapRange")
    ring_core.clamp = True
    ring_core.interpolation_type = "SMOOTHSTEP"
    ring_core.inputs["From Min"].default_value = 0.0
    ring_core.inputs["From Max"].default_value = 0.011
    ring_core.inputs["To Min"].default_value = 1.0
    ring_core.inputs["To Max"].default_value = 0.0
    nt.links.new(abs_dr.outputs["Value"], ring_core.inputs["Value"])

    ring_halo = nt.nodes.new("ShaderNodeMapRange")
    ring_halo.clamp = True
    ring_halo.interpolation_type = "SMOOTHSTEP"
    ring_halo.inputs["From Min"].default_value = 0.0
    ring_halo.inputs["From Max"].default_value = 0.028
    ring_halo.inputs["To Min"].default_value = 1.0
    ring_halo.inputs["To Max"].default_value = 0.0
    nt.links.new(abs_dr.outputs["Value"], ring_halo.inputs["Value"])

    # Recruited spiderweb interior mask (`r_yz <= R`) with clean feather right at the wavefront
    inside_mask = nt.nodes.new("ShaderNodeMapRange")
    inside_mask.clamp = True
    inside_mask.interpolation_type = "SMOOTHSTEP"
    inside_mask.inputs["From Min"].default_value = -0.012
    inside_mask.inputs["From Max"].default_value = 0.004
    inside_mask.inputs["To Min"].default_value = 1.0
    inside_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(delta_r.outputs["Value"], inside_mask.inputs["Value"])

    # Animated outward harmonic ripples racing through the recruited yarns behind the front
    phase_shift = nt.nodes.new("ShaderNodeMath")
    phase_shift.operation = "MULTIPLY"
    phase_shift.inputs[1].default_value = -125.0
    nt.links.new(val_radius.outputs[0], phase_shift.inputs[0])

    w_ripple = nt.nodes.new("ShaderNodeTexWave")
    w_ripple.wave_type = "RINGS"
    w_ripple.rings_direction = "SPHERICAL"
    w_ripple.wave_profile = "SIN"
    w_ripple.inputs["Scale"].default_value = 24.0
    w_ripple.inputs["Distortion"].default_value = 1.1
    w_ripple.inputs["Detail"].default_value = 2.5
    nt.links.new(yz_proj.outputs["Vector"], w_ripple.inputs["Vector"])
    nt.links.new(phase_shift.outputs["Value"], w_ripple.inputs["Phase Offset"])

    mr_ripple = nt.nodes.new("ShaderNodeMapRange")
    mr_ripple.clamp = True
    mr_ripple.interpolation_type = "SMOOTHSTEP"
    mr_ripple.inputs["From Min"].default_value = 0.25
    mr_ripple.inputs["From Max"].default_value = 0.90
    mr_ripple.inputs["To Min"].default_value = 0.22
    mr_ripple.inputs["To Max"].default_value = 1.0
    nt.links.new(w_ripple.outputs["Fac"], mr_ripple.inputs["Value"])

    # Fiber-weave micro-modulation so individual 3D aramid threads glitter brightly along the wave
    mr_weave_boost = nt.nodes.new("ShaderNodeMapRange")
    mr_weave_boost.clamp = True
    mr_weave_boost.inputs["From Min"].default_value = 0.0
    mr_weave_boost.inputs["From Max"].default_value = 1.0
    mr_weave_boost.inputs["To Min"].default_value = 0.72
    mr_weave_boost.inputs["To Max"].default_value = 1.22
    nt.links.new(fiber_mix, mr_weave_boost.inputs["Value"])

    # Trailing recruited spiderweb glow = inside_mask * ripple_crests
    trail_glow = nt.nodes.new("ShaderNodeMath")
    trail_glow.operation = "MULTIPLY"
    nt.links.new(inside_mask.outputs["Result"], trail_glow.inputs[0])
    nt.links.new(mr_ripple.outputs["Result"], trail_glow.inputs[1])

    # Smooth on-gate so `R == 0.0` is strictly dark (zero idle dot before `f=786`)
    on_gate = nt.nodes.new("ShaderNodeMapRange")
    on_gate.clamp = True
    on_gate.interpolation_type = "SMOOTHSTEP"
    on_gate.inputs["From Min"].default_value = 0.0
    on_gate.inputs["From Max"].default_value = 0.004
    on_gate.inputs["To Min"].default_value = 0.0
    on_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(val_radius.outputs[0], on_gate.inputs["Value"])

    active_gate = nt.nodes.new("ShaderNodeMath")
    active_gate.operation = "MULTIPLY"
    active_gate.use_clamp = True
    nt.links.new(on_gate.outputs["Result"], active_gate.inputs[0])
    nt.links.new(val_intensity.outputs[0], active_gate.inputs[1])

    # Golden-Cyan Supersonic Emission Palette:
    #   - Recruited trailing weave: rich golden-amber `(1.00, 0.58, 0.06)`
    #   - Ring halo shoulder: incandescent solar gold `(1.00, 0.80, 0.18)`
    #   - Leading 7,500 m/s shockfront apex: blazing electric cyan-white `(0.26, 0.94, 1.00)`
    trail_to_halo = _mix_rgba(
        nt,
        ring_halo.outputs["Result"],
        (1.00, 0.58, 0.06),
        (1.00, 0.80, 0.18),
    )
    wave_color = _mix_rgba(
        nt,
        ring_core.outputs["Result"],
        trail_to_halo,
        (0.26, 0.94, 1.00),
    )
    nt.links.new(wave_color, bsdf.inputs["Emission Color"])

    # Combine emission strength: trailing spiderweb (~2.3) + golden halo (~3.8) + blazing cyan ring (~12.0)
    s_trail = nt.nodes.new("ShaderNodeMath")
    s_trail.operation = "MULTIPLY"
    s_trail.inputs[1].default_value = 2.3
    nt.links.new(trail_glow.outputs["Value"], s_trail.inputs[0])

    s_halo = nt.nodes.new("ShaderNodeMath")
    s_halo.operation = "MULTIPLY"
    s_halo.inputs[1].default_value = 3.8
    nt.links.new(ring_halo.outputs["Result"], s_halo.inputs[0])

    s_core = nt.nodes.new("ShaderNodeMath")
    s_core.operation = "MULTIPLY"
    s_core.inputs[1].default_value = 12.0
    nt.links.new(ring_core.outputs["Result"], s_core.inputs[0])

    sum_1 = nt.nodes.new("ShaderNodeMath")
    sum_1.operation = "ADD"
    nt.links.new(s_trail.outputs["Value"], sum_1.inputs[0])
    nt.links.new(s_halo.outputs["Value"], sum_1.inputs[1])

    sum_all = nt.nodes.new("ShaderNodeMath")
    sum_all.operation = "ADD"
    nt.links.new(sum_1.outputs["Value"], sum_all.inputs[0])
    nt.links.new(s_core.outputs["Value"], sum_all.inputs[1])

    mod_weave = nt.nodes.new("ShaderNodeMath")
    mod_weave.operation = "MULTIPLY"
    nt.links.new(sum_all.outputs["Value"], mod_weave.inputs[0])
    nt.links.new(mr_weave_boost.outputs["Result"], mod_weave.inputs[1])

    final_em = nt.nodes.new("ShaderNodeMath")
    final_em.operation = "MULTIPLY"
    nt.links.new(mod_weave.outputs["Value"], final_em.inputs[0])
    nt.links.new(active_gate.outputs["Value"], final_em.inputs[1])

    nt.links.new(final_em.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # ── Keyframe `StressWave_RadiusM` & `StressWave_Intensity` across the 2700-frame timeline ──
    f_launch = C.EV["stress_wave_launch"]
    radius_frames: set[int] = {1, 720, 721, f_launch - 1, f_launch, 1230, 1231, 1680, C.TOTAL_FRAMES}
    for f in range(f_launch, 1231, 2):
        radius_frames.add(f)
    for f in range(1235, 1681, 10):
        radius_frames.add(f)

    for f in sorted(radius_frames):
        val_radius.outputs[0].default_value = float(C.stage3_stress_wave_radius_m_at(f))
        val_radius.outputs[0].keyframe_insert(data_path="default_value", frame=f)

    intensity_keys: tuple[tuple[int, float], ...] = (
        (1, 0.0),
        (f_launch - 1, 0.0),
        (f_launch, 0.25),
        (f_launch + 6, 1.0),
        (1230, 1.0),
        (1231, 0.28),
        (1320, 0.16),
        (1680, 0.14),
        (1681, 0.0),
        (C.TOTAL_FRAMES, 0.0),
    )
    for f, inten in intensity_keys:
        val_intensity.outputs[0].default_value = float(inten)
        val_intensity.outputs[0].keyframe_insert(data_path="default_value", frame=f)

    # Blender 5.3 Slotted-Action safe FCurve interpolation cleanup via `C.iter_action_fcurves`
    anim_data = getattr(nt, "animation_data", None)
    action = getattr(anim_data, "action", None) if anim_data is not None else None
    if action is not None:
        for fc in C.iter_action_fcurves(action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    return mat


def _build_kevlar_laminate_edge() -> Any:
    """Crisp stacked 30-ply golden aramid Kevlar cutaway cross-section (`TexWave BANDS X Scale 190`)."""
    mat = bpy.data.materials.new(name="Mat_KevlarLaminateEdge")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.08)
    _set_bsdf(bsdf, "Anisotropic", 0.45)
    _set_bsdf(bsdf, "Specular IOR Level", 0.46)
    _set_bsdf(bsdf, "Sheen Weight", 0.38)
    _set_bsdf(bsdf, "Sheen Roughness", 0.46)
    _set_bsdf(bsdf, "Sheen Tint", (0.95, 0.62, 0.08, 1.0))
    _set_bsdf(bsdf, "Coat Weight", 0.05)
    _set_bsdf(bsdf, "Coat Roughness", 0.30)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.wave_profile = "SIN"
    wave_x.inputs["Scale"].default_value = 190.0
    wave_x.inputs["Distortion"].default_value = 0.35
    wave_x.inputs["Detail"].default_value = 3.0
    wave_x.inputs["Detail Scale"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave_x.inputs["Vector"])

    mr_ply = nt.nodes.new("ShaderNodeMapRange")
    mr_ply.clamp = True
    mr_ply.interpolation_type = "SMOOTHSTEP"
    mr_ply.inputs["From Min"].default_value = 0.18
    mr_ply.inputs["From Max"].default_value = 0.82
    mr_ply.inputs["To Min"].default_value = 0.0
    mr_ply.inputs["To Max"].default_value = 1.0
    nt.links.new(wave_x.outputs["Fac"], mr_ply.inputs["Value"])

    col_out = _mix_rgba(nt, mr_ply.outputs["Result"], (0.32, 0.18, 0.02), (0.82, 0.52, 0.06))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.66
    mr_r.inputs["To Max"].default_value = 0.44
    nt.links.new(mr_ply.outputs["Result"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    wave_y = nt.nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "Y"
    wave_y.inputs["Scale"].default_value = 340.0
    wave_y.inputs["Distortion"].default_value = 0.8
    wave_y.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave_y.inputs["Vector"])

    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 340.0
    wave_z.inputs["Distortion"].default_value = 0.8
    wave_z.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave_z.inputs["Vector"])

    cross_yz = _mix_float(nt, 0.50, wave_y.outputs["Fac"], wave_z.outputs["Fac"])

    n_fib = nt.nodes.new("ShaderNodeTexNoise")
    n_fib.inputs["Scale"].default_value = 640.0
    n_fib.inputs["Detail"].default_value = 8.0
    n_fib.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_fib.inputs["Vector"])

    micro_fib = _mix_float(nt, 0.38, cross_yz, n_fib.outputs["Fac"])
    edge_h = _mix_float(nt, 0.36, mr_ply.outputs["Result"], micro_fib)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(edge_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_uhmwpe_backer() -> Any:
    """Pearlescent white-cyan cross-ply laminated Dyneema / UHMWPE fragment catcher backing."""
    mat = bpy.data.materials.new(name="Mat_UHMWPEBacker")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Subsurface Weight", 0.25)
    _set_bsdf(bsdf, "Subsurface Scale", 0.012)
    _set_bsdf(bsdf, "Subsurface Radius", (0.72, 0.90, 1.00))
    _set_bsdf(bsdf, "Coat Weight", 0.25)
    _set_bsdf(bsdf, "Coat Roughness", 0.12)
    _set_bsdf(bsdf, "Sheen Weight", 0.22)
    _set_bsdf(bsdf, "Sheen Roughness", 0.45)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 72.0
    wave.inputs["Distortion"].default_value = 0.8
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    col_out = _mix_rgba(nt, wave.outputs["Fac"], (0.74, 0.85, 0.91), (0.86, 0.93, 0.96))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.30
    mr_r.inputs["To Max"].default_value = 0.38
    nt.links.new(wave.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_uhmwpe_laminate_edge() -> Any:
    """Pearlescent white-cyan stacked Dyneema UHMWPE cross-section (`TexWave BANDS X Scale 160`)."""
    mat = bpy.data.materials.new(name="Mat_UHMWPELaminateEdge")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Subsurface Weight", 0.22)
    _set_bsdf(bsdf, "Subsurface Scale", 0.012)
    _set_bsdf(bsdf, "Subsurface Radius", (0.72, 0.90, 1.00))
    _set_bsdf(bsdf, "Coat Weight", 0.28)
    _set_bsdf(bsdf, "Coat Roughness", 0.11)
    _set_bsdf(bsdf, "Sheen Weight", 0.22)
    _set_bsdf(bsdf, "Sheen Roughness", 0.44)
    _set_bsdf(bsdf, "Specular IOR Level", 0.48)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.wave_profile = "SIN"
    wave_x.inputs["Scale"].default_value = 160.0
    wave_x.inputs["Distortion"].default_value = 0.35
    wave_x.inputs["Detail"].default_value = 3.0
    wave_x.inputs["Detail Scale"].default_value = 1.8
    nt.links.new(tc.outputs["Object"], wave_x.inputs["Vector"])

    mr_ply = nt.nodes.new("ShaderNodeMapRange")
    mr_ply.clamp = True
    mr_ply.interpolation_type = "SMOOTHSTEP"
    mr_ply.inputs["From Min"].default_value = 0.20
    mr_ply.inputs["From Max"].default_value = 0.80
    mr_ply.inputs["To Min"].default_value = 0.0
    mr_ply.inputs["To Max"].default_value = 1.0
    nt.links.new(wave_x.outputs["Fac"], mr_ply.inputs["Value"])

    col_out = _mix_rgba(nt, mr_ply.outputs["Result"], (0.52, 0.68, 0.76), (0.88, 0.94, 0.98))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.38
    mr_r.inputs["To Max"].default_value = 0.26
    nt.links.new(mr_ply.outputs["Result"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    n_fib = nt.nodes.new("ShaderNodeTexNoise")
    n_fib.inputs["Scale"].default_value = 480.0
    n_fib.inputs["Detail"].default_value = 6.0
    n_fib.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_fib.inputs["Vector"])

    edge_h = _mix_float(nt, 0.22, mr_ply.outputs["Result"], n_fib.outputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.00045
    nt.links.new(edge_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_antispall_coat() -> Any:
    """Matte rhino-textured dark charcoal-olive polyurea anti-spall strike coating."""
    mat = bpy.data.materials.new(name="Mat_AntiSpallCoat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "IOR", 1.50)
    _set_bsdf(bsdf, "Specular IOR Level", 0.34)
    _set_bsdf(bsdf, "Coat Weight", 0.03)
    _set_bsdf(bsdf, "Coat Roughness", 0.45)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 24.0
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_hi = nt.nodes.new("ShaderNodeTexNoise")
    n_hi.inputs["Scale"].default_value = 850.0
    n_hi.inputs["Detail"].default_value = 10.0
    n_hi.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_hi.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 1400.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    spall_h = _mix_float(nt, 0.50, n_hi.outputs["Fac"], vor.outputs["Distance"])
    col_out = _mix_rgba(nt, spall_h, (0.019, 0.022, 0.021), (0.029, 0.034, 0.031))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.64
    mr_r.inputs["To Max"].default_value = 0.72
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.0009
    nt.links.new(spall_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_sic_ceramic() -> Any:
    """Matte tactical dark graphite Silicon-Carbide (SiC) sintered ceramic strike plate."""
    mat = bpy.data.materials.new(name="Mat_SiCCeramic")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.18)
    _set_bsdf(bsdf, "Coat Weight", 0.05)
    _set_bsdf(bsdf, "Coat Roughness", 0.28)
    _set_bsdf(bsdf, "Specular IOR Level", 0.38)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 650.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = 180.0
    n_grain.inputs["Detail"].default_value = 8.0
    n_grain.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

    mix_g = _mix_float(nt, 0.55, n_grain.outputs["Fac"], vor.outputs["Distance"])
    col_out = _mix_rgba(nt, mix_g, (0.028, 0.032, 0.039), (0.044, 0.048, 0.057))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.33
    mr_r.inputs["To Max"].default_value = 0.39
    nt.links.new(mix_g, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(mix_g, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_sic_fracture_core() -> Any:
    """Bright crystalline grey-amber fractured SiC interior cleavage with kinetic impact vein glow."""
    mat = bpy.data.materials.new(name="Mat_SiCFractureCore")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.35)
    _set_bsdf(bsdf, "Coat Weight", 0.35)
    _set_bsdf(bsdf, "Coat Roughness", 0.08)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor_edge = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_edge.feature = "DISTANCE_TO_EDGE"
    vor_edge.inputs["Scale"].default_value = 85.0
    nt.links.new(tc.outputs["Object"], vor_edge.inputs["Vector"])

    vor_crys = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_crys.feature = "F1"
    vor_crys.inputs["Scale"].default_value = 160.0
    nt.links.new(tc.outputs["Object"], vor_crys.inputs["Vector"])

    col_out = _mix_rgba(nt, vor_crys.outputs["Distance"], (0.44, 0.40, 0.35), (0.76, 0.68, 0.56))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.16
    mr_r.inputs["To Max"].default_value = 0.32
    nt.links.new(vor_crys.outputs["Distance"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    mr_em = nt.nodes.new("ShaderNodeMapRange")
    mr_em.clamp = True
    mr_em.inputs["From Min"].default_value = 0.0
    mr_em.inputs["From Max"].default_value = 0.12
    mr_em.inputs["To Min"].default_value = 1.45
    mr_em.inputs["To Max"].default_value = 0.18
    nt.links.new(vor_edge.outputs["Distance"], mr_em.inputs["Value"])

    _set_bsdf(bsdf, "Emission Color", (1.00, 0.56, 0.16))
    nt.links.new(mr_em.outputs["Result"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(vor_crys.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_epoxy_bond() -> Any:
    """Amber-translucent structural thermoset adhesive seam bonding SiC ceramic to UHMWPE backer."""
    mat = bpy.data.materials.new(name="Mat_EpoxyBond")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "IOR", 1.54)
    _set_bsdf(bsdf, "Specular IOR Level", 0.55)
    _set_bsdf(bsdf, "Coat Weight", 0.65)
    _set_bsdf(bsdf, "Coat Roughness", 0.07)
    _set_bsdf(bsdf, "Coat IOR", 1.54)
    _set_bsdf(bsdf, "Subsurface Weight", 0.18)
    _set_bsdf(bsdf, "Subsurface Scale", 0.008)
    _set_bsdf(bsdf, "Subsurface Radius", (1.0, 0.55, 0.18))

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_resin = nt.nodes.new("ShaderNodeTexNoise")
    n_resin.inputs["Scale"].default_value = 64.0
    n_resin.inputs["Detail"].default_value = 6.0
    n_resin.inputs["Roughness"].default_value = 0.55
    n_resin.inputs["Distortion"].default_value = 0.50
    nt.links.new(tc.outputs["Object"], n_resin.inputs["Vector"])

    col_out = _mix_rgba(nt, n_resin.outputs["Fac"], (0.40, 0.24, 0.055), (0.56, 0.36, 0.105))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.18
    mr_r.inputs["To Max"].default_value = 0.26
    nt.links.new(n_resin.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.00035
    nt.links.new(n_resin.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_trauma_foam() -> Any:
    """Perforated closed-cell EVA anti-trauma foam pad (cellular micro-pores + shock-relief dimples)."""
    mat = bpy.data.materials.new(name="Mat_TraumaFoam")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.22)
    _set_bsdf(bsdf, "Sheen Weight", 0.14)
    _set_bsdf(bsdf, "Sheen Roughness", 0.75)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor_micro = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_micro.feature = "F1"
    vor_micro.inputs["Scale"].default_value = 420.0
    nt.links.new(tc.outputs["Object"], vor_micro.inputs["Vector"])

    vor_dimple = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_dimple.feature = "F1"
    vor_dimple.inputs["Scale"].default_value = 65.0
    nt.links.new(tc.outputs["Object"], vor_dimple.inputs["Vector"])

    mr_dimple = nt.nodes.new("ShaderNodeMapRange")
    mr_dimple.clamp = True
    mr_dimple.interpolation_type = "SMOOTHSTEP"
    mr_dimple.inputs["From Min"].default_value = 0.14
    mr_dimple.inputs["From Max"].default_value = 0.44
    mr_dimple.inputs["To Min"].default_value = 0.0
    mr_dimple.inputs["To Max"].default_value = 1.0
    nt.links.new(vor_dimple.outputs["Distance"], mr_dimple.inputs["Value"])

    foam_h = _mix_float(nt, 0.62, vor_micro.outputs["Distance"], mr_dimple.outputs["Result"])
    col_out = _mix_rgba(nt, mr_dimple.outputs["Result"], (0.032, 0.036, 0.044), (0.058, 0.063, 0.076))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.83
    mr_r.inputs["To Max"].default_value = 0.89
    nt.links.new(vor_micro.outputs["Distance"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0014
    nt.links.new(foam_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_spacer_mesh_3d() -> Any:
    """Breathable 3D hexagonal honeycomb inner comfort spacer mesh (`Voronoi DISTANCE_TO_EDGE 140`)."""
    mat = bpy.data.materials.new(name="Mat_SpacerMesh3D")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.24)
    _set_bsdf(bsdf, "Sheen Weight", 0.30)
    _set_bsdf(bsdf, "Sheen Roughness", 0.62)
    _set_bsdf(bsdf, "Sheen Tint", (0.16, 0.19, 0.25, 1.0))

    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor_hex = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_hex.feature = "DISTANCE_TO_EDGE"
    vor_hex.inputs["Scale"].default_value = 140.0
    if "Randomness" in vor_hex.inputs:
        vor_hex.inputs["Randomness"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], vor_hex.inputs["Vector"])

    mr_web = nt.nodes.new("ShaderNodeMapRange")
    mr_web.clamp = True
    mr_web.interpolation_type = "SMOOTHSTEP"
    mr_web.inputs["From Min"].default_value = 0.04
    mr_web.inputs["From Max"].default_value = 0.20
    mr_web.inputs["To Min"].default_value = 1.0
    mr_web.inputs["To Max"].default_value = 0.0
    nt.links.new(vor_hex.outputs["Distance"], mr_web.inputs["Value"])

    n_knit = nt.nodes.new("ShaderNodeTexNoise")
    n_knit.inputs["Scale"].default_value = 720.0
    n_knit.inputs["Detail"].default_value = 7.0
    n_knit.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_knit.inputs["Vector"])

    mesh_h = _mix_float(nt, 0.12, mr_web.outputs["Result"], n_knit.outputs["Fac"])
    col_out = _mix_rgba(nt, mr_web.outputs["Result"], (0.004, 0.005, 0.007), (0.024, 0.029, 0.038))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.86
    mr_r.inputs["To Max"].default_value = 0.74
    nt.links.new(mr_web.outputs["Result"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.0018
    nt.links.new(mesh_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ─────────────────────────────────────────────────────────────────────────────
# 7. NIJ Ballistic Clay, AR500 Steel, Spall Scar, Mannequin & Glass Shaders
# ─────────────────────────────────────────────────────────────────────────────

def _build_ballistic_clay() -> Any:
    """
    Authentic NIJ 0101.07 Roma Plastilina #1 oil-based ballistic witness clay (100% Object space):
      - Warm-tan / olive-putty base centered at linear `(0.34, 0.27, 0.19)`.
      - Matte-waxy finish (`Roughness 0.52–0.60`, centered `0.56`, subtle waxy `Coat 0.10`),
        `SSS Weight 0.22`, and layered spatula-scrape + thumbprint `Noise` micro-relief bump.
    """
    mat = bpy.data.materials.new(name="Mat_BallisticClay")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.44)
    _set_bsdf(bsdf, "Coat Weight", 0.10)
    _set_bsdf(bsdf, "Coat Roughness", 0.34)
    _set_bsdf(bsdf, "Subsurface Weight", 0.22)
    _set_bsdf(bsdf, "Subsurface Scale", 0.014)
    _set_bsdf(bsdf, "Subsurface Radius", (1.0, 0.62, 0.36))

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Broad horizontal spatula-leveling streaks from packing the NIJ witness box
    mp_spat = nt.nodes.new("ShaderNodeMapping")
    mp_spat.inputs["Scale"].default_value = (1.2, 6.5, 1.2)
    nt.links.new(tc.outputs["Object"], mp_spat.inputs["Vector"])

    n_spat = nt.nodes.new("ShaderNodeTexNoise")
    n_spat.inputs["Scale"].default_value = 14.0
    n_spat.inputs["Detail"].default_value = 5.0
    n_spat.inputs["Roughness"].default_value = 0.54
    nt.links.new(mp_spat.outputs["Vector"], n_spat.inputs["Vector"])

    # Organic hand-kneaded thumbprint & putty dimple variation
    n_thumb = nt.nodes.new("ShaderNodeTexNoise")
    n_thumb.inputs["Scale"].default_value = 42.0
    n_thumb.inputs["Detail"].default_value = 7.0
    n_thumb.inputs["Roughness"].default_value = 0.58
    n_thumb.inputs["Distortion"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], n_thumb.inputs["Vector"])

    # Fine oil-wax micro-grain
    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 260.0
    n_fine.inputs["Detail"].default_value = 8.0
    n_fine.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    macro_mix = _mix_float(nt, 0.50, n_spat.outputs["Fac"], n_thumb.outputs["Fac"])
    col_out = _mix_rgba(nt, macro_mix, (0.31, 0.245, 0.172), (0.37, 0.295, 0.212))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.52
    mr_r.inputs["To Max"].default_value = 0.60
    nt.links.new(macro_mix, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump_h = _mix_float(nt, 0.28, macro_mix, n_fine.outputs["Fac"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(bump_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_ar500_steel() -> Any:
    """Gunmetal mill-scale AR500 ballistic steel (`Metallic 0.94, Roughness 0.34`) with heat-tinted edges."""
    mat = bpy.data.materials.new(name="Mat_AR500Steel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.94)
    _set_bsdf(bsdf, "Anisotropic", 0.32)
    _set_bsdf(bsdf, "Coat Weight", 0.08)
    _set_bsdf(bsdf, "Coat Roughness", 0.24)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    n_scale = nt.nodes.new("ShaderNodeTexNoise")
    n_scale.inputs["Scale"].default_value = 28.0
    n_scale.inputs["Detail"].default_value = 8.0
    n_scale.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_scale.inputs["Vector"])

    vor_pit = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_pit.feature = "F1"
    vor_pit.inputs["Scale"].default_value = 180.0
    nt.links.new(tc.outputs["Object"], vor_pit.inputs["Vector"])

    mill_mix = _mix_float(nt, 0.35, n_scale.outputs["Fac"], vor_pit.outputs["Distance"])
    body_col = _mix_rgba(nt, mill_mix, (0.085, 0.092, 0.102), (0.145, 0.155, 0.168))

    # Plasma-cut / weld-heat amber-bronze temper strictly along plate chamfers via Pointiness
    mr_edge = nt.nodes.new("ShaderNodeMapRange")
    mr_edge.clamp = True
    mr_edge.interpolation_type = "SMOOTHSTEP"
    mr_edge.inputs["From Min"].default_value = 0.515
    mr_edge.inputs["From Max"].default_value = 0.595
    mr_edge.inputs["To Min"].default_value = 0.0
    mr_edge.inputs["To Max"].default_value = 1.0
    nt.links.new(geom.outputs["Pointiness"], mr_edge.inputs["Value"])

    final_col = _mix_rgba(nt, mr_edge.outputs["Result"], body_col, (0.24, 0.18, 0.13))
    nt.links.new(final_col, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.28
    mr_r.inputs["To Max"].default_value = 0.40
    nt.links.new(mill_mix, mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(mill_mix, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_ar500_spall_scar() -> Any:
    """Bright raw gouged silver steel impact crater + scorching incandescent molten spall rim."""
    mat = bpy.data.materials.new(name="Mat_AR500SpallScar")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 1.0)
    _set_bsdf(bsdf, "Anisotropic", 0.42)
    _set_bsdf(bsdf, "Coat Weight", 0.18)
    _set_bsdf(bsdf, "Coat Roughness", 0.08)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    v_len = nt.nodes.new("ShaderNodeVectorMath")
    v_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], v_len.inputs[0])

    n_gouge = nt.nodes.new("ShaderNodeTexNoise")
    n_gouge.inputs["Scale"].default_value = 140.0
    n_gouge.inputs["Detail"].default_value = 9.0
    n_gouge.inputs["Roughness"].default_value = 0.68
    n_gouge.inputs["Distortion"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_gouge.inputs["Vector"])

    # Raw torn bright silver crater center transitioning toward scorched gunmetal edge
    col_out = _mix_rgba(nt, n_gouge.outputs["Fac"], (0.62, 0.65, 0.70), (0.86, 0.89, 0.93))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.12
    mr_r.inputs["To Max"].default_value = 0.24
    nt.links.new(n_gouge.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Glowing hot sheared crater rim driven by both radial crater edge and sharp Pointiness ridge
    mr_rad_rim = nt.nodes.new("ShaderNodeMapRange")
    mr_rad_rim.clamp = True
    mr_rad_rim.interpolation_type = "SMOOTHSTEP"
    mr_rad_rim.inputs["From Min"].default_value = 0.004
    mr_rad_rim.inputs["From Max"].default_value = 0.022
    mr_rad_rim.inputs["To Min"].default_value = 0.18
    mr_rad_rim.inputs["To Max"].default_value = 1.0
    nt.links.new(v_len.outputs["Value"], mr_rad_rim.inputs["Value"])

    mr_pt = nt.nodes.new("ShaderNodeMapRange")
    mr_pt.clamp = True
    mr_pt.interpolation_type = "SMOOTHSTEP"
    mr_pt.inputs["From Min"].default_value = 0.50
    mr_pt.inputs["From Max"].default_value = 0.58
    mr_pt.inputs["To Min"].default_value = 0.0
    mr_pt.inputs["To Max"].default_value = 1.0
    nt.links.new(geom.outputs["Pointiness"], mr_pt.inputs["Value"])

    rim_heat = nt.nodes.new("ShaderNodeMath")
    rim_heat.operation = "MAXIMUM"
    rim_heat.use_clamp = True
    nt.links.new(mr_rad_rim.outputs["Result"], rim_heat.inputs[0])
    nt.links.new(mr_pt.outputs["Result"], rim_heat.inputs[1])

    heat_breakup = nt.nodes.new("ShaderNodeMath")
    heat_breakup.operation = "MULTIPLY"
    heat_breakup.use_clamp = True
    nt.links.new(rim_heat.outputs["Value"], heat_breakup.inputs[0])
    nt.links.new(n_gouge.outputs["Fac"], heat_breakup.inputs[1])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 5.2
    nt.links.new(heat_breakup.outputs["Value"], em_str.inputs[0])

    _set_bsdf(bsdf, "Emission Color", (1.00, 0.44, 0.08))
    nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.0010
    nt.links.new(n_gouge.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_witness_mannequin() -> Any:
    """
    Semi-matte ballistic gel / silicone torso dummy `(0.58, 0.44, 0.36)`:
      - `SSS Weight 0.35`, `Roughness 0.38–0.46` (centered `0.42`), soft silicone `Coat 0.18`
        so flying 3400K upward AR500 steel spall sparks contrast dramatically against the silhouette.
    """
    mat = bpy.data.materials.new(name="Mat_WitnessMannequin")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Specular IOR Level", 0.44)
    _set_bsdf(bsdf, "Coat Weight", 0.18)
    _set_bsdf(bsdf, "Coat Roughness", 0.22)
    _set_bsdf(bsdf, "Subsurface Weight", 0.35)
    _set_bsdf(bsdf, "Subsurface Scale", 0.022)
    _set_bsdf(bsdf, "Subsurface Radius", (1.0, 0.45, 0.28))

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_gel = nt.nodes.new("ShaderNodeTexNoise")
    n_gel.inputs["Scale"].default_value = 18.0
    n_gel.inputs["Detail"].default_value = 5.0
    n_gel.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_gel.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 240.0
    n_micro.inputs["Detail"].default_value = 7.0
    n_micro.inputs["Roughness"].default_value = 0.60
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    col_out = _mix_rgba(nt, n_gel.outputs["Fac"], (0.54, 0.40, 0.33), (0.62, 0.47, 0.39))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.38
    mr_r.inputs["To Max"].default_value = 0.46
    nt.links.new(n_gel.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_ballistic_glass() -> Any:
    """Transmissive ballistic range glass (`IOR 1.51, Rough 0.04`) with mandatory Shadow-Ray Bypass."""
    mat = bpy.data.materials.new(name="Mat_BallisticGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Base Color", (0.94, 0.98, 1.00))
    _set_bsdf(bsdf, "Roughness", 0.04)
    _set_bsdf(bsdf, "IOR", 1.51)
    _set_bsdf(bsdf, "Transmission Weight", 0.96)
    _set_bsdf(bsdf, "Coat Weight", 0.42)
    _set_bsdf(bsdf, "Coat Roughness", 0.02)

    _add_shadow_ray_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


# ─────────────────────────────────────────────────────────────────────────────
# 8. Master Material Registry Factory (All 40 Exact Keys)
# ─────────────────────────────────────────────────────────────────────────────

def build_materials() -> dict[str, bpy.types.Material]:
    """
    Build and return the complete studio material registry for
    `how-bulletproof-jacket-works-explained` containing all 40 exact keys across:
      - Glock & Ballistics (14)
      - All 7 Bulletproof Jacket Layers (13, including animated `kevlar_stress_wave`)
      - Clay, Steel, Environment & Rig (13)
    """
    mats: dict[str, bpy.types.Material] = {
        # ── Glock & Ballistics (14) ──
        "glock_polymer": _make_vdi30_polymer(
            "Mat_GlockPolymer",
            rgb_a=(0.011, 0.013, 0.015),
            rgb_b=(0.015, 0.017, 0.019),
            rough_lo=0.38,
            rough_hi=0.52,
            ior=1.49,
            coat=0.04,
            coat_rough=0.28,
            spec_ior=0.34,
            noise_scale=650.0,
            voronoi_scale=1250.0,
            bump_dist=0.0004,
            bump_str=0.32,
        ),
        "glock_polymer_stipple": _build_glock_polymer_stipple(),
        "glock_ndlc_steel": _build_glock_ndlc_steel(),
        "glock_stainless": _make_anisotropic_metal(
            "Mat_GlockStainless",
            rgb_a=(0.64, 0.66, 0.69),
            rgb_b=(0.72, 0.74, 0.77),
            metallic=1.0,
            rough_lo=0.16,
            rough_hi=0.24,
            anisotropic=0.50,
            coat=0.12,
            coat_rough=0.06,
            stretch=(1.5, 26.0, 26.0),
            grain_scale=72.0,
            bump_dist=0.0003,
            bump_str=0.045,
        ),
        "tritium_dot": _make_emissive_mat(
            "Mat_TritiumDot",
            rgb=(0.95, 0.96, 0.98),
            strength=0.65,
            unshaded=False,
            shadow_bypass=False,
            base_rgb=(0.95, 0.96, 0.98),
            roughness=0.16,
        ),
        "tritium_green": _make_emissive_mat(
            "Mat_TritiumGreen",
            rgb=(0.12, 0.95, 0.32),
            strength=5.5,
            unshaded=False,
            shadow_bypass=False,
            base_rgb=(0.12, 0.95, 0.32),
            roughness=0.10,
        ),
        "brass_casing": _make_anisotropic_metal(
            "Mat_BrassCasing",
            rgb_a=(0.88, 0.68, 0.30),
            rgb_b=(0.76, 0.56, 0.22),
            metallic=1.0,
            rough_lo=0.13,
            rough_hi=0.20,
            anisotropic=0.40,
            coat=0.12,
            coat_rough=0.08,
            stretch=(16.0, 1.5, 16.0),
            grain_scale=52.0,
            bump_dist=0.0003,
            bump_str=0.04,
        ),
        "copper_jacket": _make_anisotropic_metal(
            "Mat_CopperJacket",
            rgb_a=(0.86, 0.42, 0.20),
            rgb_b=(0.74, 0.33, 0.15),
            metallic=1.0,
            rough_lo=0.14,
            rough_hi=0.23,
            anisotropic=0.45,
            coat=0.10,
            coat_rough=0.08,
            stretch=(1.5, 24.0, 24.0),
            grain_scale=64.0,
            bump_dist=0.0004,
            bump_str=0.07,
        ),
        "lead_core": _make_anisotropic_metal(
            "Mat_LeadCore",
            rgb_a=(0.24, 0.25, 0.27),
            rgb_b=(0.14, 0.15, 0.17),
            metallic=0.85,
            rough_lo=0.40,
            rough_hi=0.52,
            anisotropic=0.15,
            coat=0.0,
            stretch=(4.0, 4.0, 4.0),
            grain_scale=95.0,
            bump_dist=0.0008,
            bump_str=0.18,
        ),
        "rifle_green_tip": _make_3layer_pbr(
            "Mat_RifleGreenTip",
            rgb_a=(0.048, 0.29, 0.088),
            rgb_b=(0.032, 0.21, 0.062),
            rough_lo=0.20,
            rough_hi=0.30,
            metallic=0.12,
            coat=0.55,
            coat_rough=0.08,
            noise_scale=42.0,
            bump_scale=180.0,
            bump_dist=0.0004,
            bump_str=0.05,
        ),
        "muzzle_flame": _build_muzzle_flame(),
        "spark_amber": _build_spark_amber(),
        "vortex_cyan": _build_vortex_cyan(),
        "smoke_volume": _build_smoke_volume(),

        # ── All 7 Bulletproof Jacket Layers (13) ──
        "cordura_1000d": _build_cordura_1000d(),
        "ripstop_sleeve": _build_ripstop_sleeve(),
        "kevlar_gold": _build_kevlar_gold(),
        "kevlar_laminate_edge": _build_kevlar_laminate_edge(),
        "kevlar_stress_wave": _build_kevlar_stress_wave(),
        "uhmwpe_backer": _build_uhmwpe_backer(),
        "uhmwpe_laminate_edge": _build_uhmwpe_laminate_edge(),
        "antispall_coat": _build_antispall_coat(),
        "sic_ceramic": _build_sic_ceramic(),
        "sic_fracture_core": _build_sic_fracture_core(),
        "epoxy_bond": _build_epoxy_bond(),
        "trauma_foam": _build_trauma_foam(),
        "spacer_mesh_3d": _build_spacer_mesh_3d(),

        # ── Clay, Steel, Environment & Rig (13) ──
        "ballistic_clay": _build_ballistic_clay(),
        "ar500_steel": _build_ar500_steel(),
        "ar500_spall_scar": _build_ar500_spall_scar(),
        "witness_mannequin": _build_witness_mannequin(),
        "caliper_white": _make_emissive_mat(
            "Mat_CaliperWhite",
            rgb=(0.96, 0.98, 1.00),
            strength=2.4,
            unshaded=True,
            shadow_bypass=True,
        ),
        "brushed_steel": _build_brushed_steel(),
        "ballistic_glass": _build_ballistic_glass(),
        "denim_tactical": _build_denim_tactical(),
        "concrete_lab": _build_concrete_lab(),
        "charcoal_ceiling": _make_3layer_pbr(
            "Mat_CharcoalCeiling",
            rgb_a=(0.0075, 0.0080, 0.0105),
            rgb_b=(0.014, 0.015, 0.018),
            rough_lo=0.80,
            rough_hi=0.90,
            spec_ior=0.18,
            noise_scale=3.5,
            bump_scale=42.0,
            bump_dist=0.0020,
            bump_str=0.08,
        ),
        "troffer_led": _make_emissive_mat(
            "Mat_TrofferLED",
            rgb=(0.96, 0.98, 1.00),
            strength=12.0,
            unshaded=False,
            shadow_bypass=False,
            base_rgb=(0.96, 0.98, 1.00),
            roughness=0.22,
        ),
        # Rich matte Mode A Cobalt-Teal #1a6d85 -> calibrated linear (0.0103, 0.153, 0.235)
        "cobalt_teal_cyclorama": _make_flat_stage_mat(
            "Mat_CobaltTealCyclorama",
            linear_rgb=(0.0103, 0.153, 0.235),
            roughness=0.92,
            metallic=0.0,
            spec_ior=0.08,
        ),
        # Deep warm-slate reflective satin macro stage (Metallic 0.44, Roughness 0.28)
        "satin_macro_stage": _make_anisotropic_metal(
            "Mat_SatinMacroStage",
            rgb_a=(0.048, 0.050, 0.058),
            rgb_b=(0.062, 0.064, 0.074),
            metallic=0.44,
            rough_lo=0.26,
            rough_hi=0.30,
            anisotropic=0.26,
            coat=0.14,
            coat_rough=0.16,
            stretch=(2.0, 2.0, 2.0),
            grain_scale=680.0,
            bump_dist=0.0003,
            bump_str=0.025,
        ),
    }
    return mats
