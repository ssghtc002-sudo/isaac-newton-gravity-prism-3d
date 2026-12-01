"""
jacket_materials.py — Studio PBR Material & Shader Library (V16 Forensic Native-4K Standard)
for `episodes/bulletproof-jacket-truth/` (Blender 5.3.0 Cycles OPTIX + AgX).

Features:
  - Real 2K CC0 PBR texture sets fetched & box-projected via `src/cc0_assets.py`
    (`Concrete034`, `Metal009`, `fabric_pattern_07`, `denim_fabric`) with try/except
    3-layer procedural fallbacks so scene builds never fail offline.
  - Non-destructive `warm_grade_mpfb_skin(body_obj, ...)` walking copied MPFB2 Principled BSDF
    groups to grade 4K skin cleanly under AgX without losing pores, lips, or brow maps.
  - Hard-surface VDI-30 pebbled nylon-6 & Gen-5 RTF4 stippled polymers, Pointiness-worn nDLC
    blued steel, machined stainless steel, white/emerald tritium night sights, champagne brass,
    FMJ copper/lead, waterproof TPU ripstop sleeve, polyurea anti-spall coat, luminous golden 3D
    Kevlar aramid & 30-ply laminate cross-section, mirror-honed stainless blade, SiC ceramic +
    glowing fracture core, amber structural epoxy bond, pearlescent UHMWPE Dyneema backer &
    laminate cross-section, perforated EVA anti-trauma foam, 3D honeycomb spacer mesh, clinical
    bone/heart/hollow-Fresnel X-ray, local-space animated `TexWave(RINGS)` 44 mm BFD shockwave,
    3-zone blackbody muzzle flame, cyan supersonic vortex rings, 3400K sparks, and OIDN-safe smoke.
  - Strictly Blender 5.3.0 safe: explicit `ShaderNodeMix` socket indexing (`inputs[2], inputs[3]`
    for FLOAT; `inputs[6], inputs[7]` for RGBA) and mandatory `LightPath.Is Shadow Ray ->
    Transparent BSDF` bypass on all glass, X-ray, flame, vortex, shockwave, and emissive FX.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

# Ensure repo-root `src/` is on `sys.path` so `import cc0_assets` resolves cleanly
_EPISODE_SRC = Path(__file__).resolve().parent
_REPO_SRC = Path(__file__).resolve().parents[3] / "src"
for _p in (str(_REPO_SRC), str(_EPISODE_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import bpy  # type: ignore[import-not-found]
import cc0_assets  # type: ignore[import-not-found]


# ─────────────────────────────────────────────────────────────────────────────
# 1. Blender 5.3 Safe Node & Shadow-Bypass Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _set_bsdf(bsdf: Any, socket_name: str, value: Any) -> None:
    """Safely assign a Principled BSDF input socket value across Blender 4.x/5.3 builds."""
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
    """Blender 5.3 safe FLOAT `ShaderNodeMix` strictly indexing `inputs[0], inputs[2], inputs[3] -> outputs[0]`."""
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
    """Blender 5.3 safe RGBA `ShaderNodeMix` strictly indexing `inputs[0], inputs[6], inputs[7] -> outputs[2]`."""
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
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so transmissive/FX meshes never cast black shadows."""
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
    """Return float socket `Is Camera Ray * (1.0 - Backfacing)` for hollow shells & clean optical FX."""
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
    Neutralize source hue on sRGB image textures via `RGBToBW` and remap weave
    luminance into `[luma_lo, luma_hi]` before `tint_rgba` multiplication so
    dark tactical tints stay strictly true-to-albedo without grey washout.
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
    gamma: float = 1.24,
    saturation: float = 1.22,
    value: float = 0.76,
) -> None:
    """
    Non-destructively grade MPFB2 4K `ENHANCED_SSS` skin for Blender 5.3 `AgX`:
      - Copies shared materials and `GROUP` node trees per actor so actors never mutate each other.
      - Inserts `ShaderNodeGamma(1.24) -> ShaderNodeHueSaturation(Hue=0.495, Sat=1.22, Val=0.76)`
        directly onto every linked `Principled BSDF.Base Color`, preserving 100% of 4K pores/lips/brows.
      - Sets realistic studio skin response (`Roughness = 0.44`, `Specular IOR Level = 0.42`,
        warm skin SSS radius `(1.0, 0.35, 0.20)`).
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
                    # Guard against double-grading if called more than once on the same mesh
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

    # Macro hand-wear sheen variation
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

    # VDI-30 Mold Stipple: high-frequency Noise + Smooth F1 Voronoi pebbles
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
    """Clean studio cyclorama / clinical OR sweep with calibrated linear albedo."""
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
    """Calibrated emissive shader for troffers, tritium dots, calipers, and sparks."""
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
# 4. Real 2K CC0 PBR Builders (with Offline Procedural Fallbacks)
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
        print(f"[jacket_materials] CC0 Concrete034 fallback ({exc})")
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
        print(f"[jacket_materials] CC0 Metal009 fallback ({exc})")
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
        # Strip source plaid hue and normalize weave luminance before jet-black tactical tint
        _normalize_srgb_albedo_luma(nt, luma_lo=0.65, luma_hi=1.15)
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _splice_roughness_range(nt, bsdf, 0.80, 0.88)
        _set_bsdf(bsdf, "Sheen Weight", 0.25)
        _set_bsdf(bsdf, "Sheen Roughness", 0.72)
        _set_bsdf(bsdf, "Sheen Tint", (0.12, 0.14, 0.17, 1.0))
        _set_bsdf(bsdf, "Specular IOR Level", 0.18)
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[jacket_materials] CC0 fabric_pattern_07 fallback ({exc})")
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
        col = _mix_rgba(nt, weave, (0.0085, 0.010, 0.0125), (0.0145, 0.017, 0.021))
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
        # Strip light baby-blue source albedo hue while preserving 2K diagonal twill contrast
        _normalize_srgb_albedo_luma(nt, luma_lo=0.65, luma_hi=1.20)
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _splice_roughness_range(nt, bsdf, 0.78, 0.92)
        _set_bsdf(bsdf, "Sheen Weight", 0.25)
        _set_bsdf(bsdf, "Sheen Roughness", 0.68)
        _set_bsdf(bsdf, "Sheen Tint", (0.12, 0.18, 0.30, 1.0))
        _set_bsdf(bsdf, "Specular IOR Level", 0.18)
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[jacket_materials] CC0 denim_fabric fallback ({exc})")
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
# 5. Specialized Hero Weapons, Armor Layers, Clinical & Ballistic FX Shaders
# ─────────────────────────────────────────────────────────────────────────────

def _build_glock_polymer_stipple() -> Any:
    """
    Dense Glock 19 Gen 5 RTF4 pyramidal dot-matrix grip stippling (`Voronoi F1 Scale 2200,
    Randomness 0.08` + polymer micro-grit on deep matte black `(0.010, 0.012, 0.014)`).
    100% Object-space shader with crisp high-relief bump (`Dist 0.0007, Str 0.65`).
    """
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

    # Invert F1 distance so each cell center rises into a crisp Gen-5 RTF4 pyramidal stud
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
    mr_r.inputs["From Min"].default_value = 0.0
    mr_r.inputs["From Max"].default_value = 1.0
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
    """
    Authentic Glock Gen 5 nDLC Melonite black-blue steel:
      - Deep matte-satin black-blue base `(0.022, 0.025, 0.030)` transitioning via
        `ShaderNodeNewGeometry.Pointiness` to subtle gunmetal wear `(0.14, 0.15, 0.17)` along
        slide chamfers and serration ridges.
      - `Metallic 0.96, Anisotropic 0.55, Roughness 0.14–0.30` with directional brushed CNC
        grain and organic gun-oil smudge variation, `Coat 0.24, Coat Rough 0.12`.
    """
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

    # Longitudinal brushed machining grain along local X slide axis
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 24.0, 24.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_brush = nt.nodes.new("ShaderNodeTexNoise")
    n_brush.inputs["Scale"].default_value = 76.0
    n_brush.inputs["Detail"].default_value = 9.0
    n_brush.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], n_brush.inputs["Vector"])

    # Organic gun-oil handling smudge variation across slide flats
    n_oil = nt.nodes.new("ShaderNodeTexNoise")
    n_oil.inputs["Scale"].default_value = 14.0
    n_oil.inputs["Detail"].default_value = 6.0
    n_oil.inputs["Roughness"].default_value = 0.58
    n_oil.inputs["Distortion"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], n_oil.inputs["Vector"])

    oil_brush = _mix_float(nt, 0.42, n_oil.outputs["Fac"], n_brush.outputs["Fac"])
    body_col = _mix_rgba(nt, oil_brush, (0.018, 0.021, 0.026), (0.026, 0.029, 0.034))

    # Subtle gunmetal holster/handling wear strictly on convex chamfers & serration ridges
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


def _build_kevlar_gold() -> Any:
    """Rich saturated golden para-aramid Kevlar-29 amber fibers with crisp cross-ply micro-weave bump."""
    mat = bpy.data.materials.new(name="Mat_KevlarGold")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Metallic", 0.10)
    _set_bsdf(bsdf, "Anisotropic", 0.55)
    _set_bsdf(bsdf, "Specular IOR Level", 0.48)
    _set_bsdf(bsdf, "Sheen Weight", 0.38)
    _set_bsdf(bsdf, "Sheen Roughness", 0.48)
    _set_bsdf(bsdf, "Sheen Tint", (0.95, 0.62, 0.08, 1.0))
    _set_bsdf(bsdf, "Coat Weight", 0.06)
    _set_bsdf(bsdf, "Coat Roughness", 0.30)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Crisp orthogonal warp/weft para-aramid micro-weave + fine longitudinal filament strands
    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.inputs["Scale"].default_value = 140.0
    wave_x.inputs["Distortion"].default_value = 1.4
    wave_x.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], wave_x.inputs["Vector"])

    wave_y = nt.nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "Y"
    wave_y.inputs["Scale"].default_value = 140.0
    wave_y.inputs["Distortion"].default_value = 1.4
    wave_y.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], wave_y.inputs["Vector"])

    weave_xy = _mix_float(nt, 0.50, wave_x.outputs["Fac"], wave_y.outputs["Fac"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 420.0
    n_micro.inputs["Detail"].default_value = 8.0
    n_micro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    fiber_mix = _mix_float(nt, 0.32, weave_xy, n_micro.outputs["Fac"])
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
    """Bright crystalline grey-amber fractured SiC interior cleavage with subtle impact stress glow."""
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

    # Glowing amber kinetic impact stress strictly along sharp fracture vein edges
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


def _build_ripstop_sleeve() -> Any:
    """
    Waterproof heat-sealed charcoal-slate TPU-coated ripstop nylon ballistic insert pouch:
      - Base `(0.032, 0.038, 0.046)` with orientation-aware crossed `TexWave` (`Scale 160`)
        square ripstop micro-grid in Object space so front Y-Z and side X-Y/X-Z faces all show
        razor-crisp square reinforcing threads with zero constant-plane washout.
      - Semi-gloss TPU sheen (`Roughness 0.32–0.44, Coat 0.30`) — distinctly sleeker than matte Cordura.
    """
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

    # Tri-axial crossed ripstop threads weighted by (1 - |N_axis|) so every plane shows a square grid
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


def _build_antispall_coat() -> Any:
    """
    Matte rhino-textured dark charcoal-olive polyurea anti-spall strike coating:
      - Base `(0.024, 0.028, 0.026)`, high-frequency `Noise 850 + Voronoi 1400` stippled bump
        (`Strength 0.48`), matte elastomeric `Roughness 0.68` in 100% Object space.
    """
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


def _build_kevlar_laminate_edge() -> Any:
    """
    Crisp stacked 30-ply golden aramid Kevlar cutaway cross-section shader:
      - `TexCoord.Object` `TexWave(BANDS, X)` at ultra-fine ply frequency `Scale 190` alternating
        rich golden `(0.82, 0.52, 0.06)` and warm shadow-amber `(0.32, 0.18, 0.02)`.
      - Orthogonal Y/Z micro-fiber cross-bump reveals individual cut woven aramid threads on every edge.
    """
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

    # Orthogonal micro-fiber cross-weave texture along cut side edges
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


def _build_uhmwpe_laminate_edge() -> Any:
    """
    Pearlescent white-cyan stacked Dyneema UHMWPE cross-section shader:
      - `TexCoord.Object` `TexWave(BANDS, X)` at `Scale 160` alternating crisp `(0.88, 0.94, 0.98)`
        and subtle translucent cyan-grey `(0.52, 0.68, 0.76)`, `SSS 0.22, Coat 0.28`.
    """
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


def _build_trauma_foam() -> Any:
    """
    Perforated closed-cell EVA anti-trauma foam pad (100% Object space):
      - Base `(0.055, 0.060, 0.072)`, cellular micro-pore `Voronoi F1 Scale 420` + larger
        shock-relief dimple `Voronoi F1 Scale 65` bump (`Strength 0.55`), dead-matte `Roughness 0.86`.
    """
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

    # Shape cell centers into smooth recessed EVA shock-relief dimples surrounded by flat foam plateaus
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
    """
    Breathable 3D hexagonal honeycomb inner comfort spacer mesh (100% Object space):
      - Base `(0.020, 0.024, 0.032)`, crisp hexagonal/diamond `Voronoi DISTANCE_TO_EDGE Scale 140`
        deep relief bump (`Strength 0.72`) + deep pore cavity darkening, `Roughness 0.78, Sheen 0.30`.
    """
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

    # Raised hexagonal webbing along Voronoi cell edges (Distance ~ 0 -> 1.0), recessed holes at cell centers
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

    # Strong cavity darkening inside breathable honeycomb cells vs raised charcoal-navy comfort weave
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


def _build_epoxy_bond() -> Any:
    """
    Amber-translucent structural adhesive seam layer bonding SiC ceramic to UHMWPE backer:
      - Base `(0.48, 0.30, 0.08)`, glossy thermoset `Roughness 0.22, Coat 0.65` with subtle amber
        subsurface depth and fine cured-resin flow streaks in Object space.
    """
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


def _build_clinical_bone() -> Any:
    """Warm sculptural ivory anatomical ribcage & sternum shader (Mode B Clinical OR, crisp shadow definition)."""
    mat = bpy.data.materials.new(name="Mat_ClinicalBone")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Subsurface Weight", 0.10)
    _set_bsdf(bsdf, "Subsurface Scale", 0.010)
    _set_bsdf(bsdf, "Subsurface Radius", (1.0, 0.68, 0.42))
    _set_bsdf(bsdf, "Specular IOR Level", 0.34)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 26.0
    n_macro.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    vor_p = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_p.feature = "F1"
    vor_p.inputs["Scale"].default_value = 420.0
    nt.links.new(tc.outputs["Object"], vor_p.inputs["Vector"])

    col_out = _mix_rgba(nt, n_macro.outputs["Fac"], (0.54, 0.46, 0.36), (0.65, 0.57, 0.47))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.52
    mr_r.inputs["To Max"].default_value = 0.60
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    pore_h = _mix_float(nt, 0.45, n_macro.outputs["Fac"], vor_p.outputs["Distance"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(pore_h, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_clinical_heart() -> Any:
    """Rich glossy anatomical crimson myocardium shader (clean medical viz, ZERO gore)."""
    mat = bpy.data.materials.new(name="Mat_ClinicalHeart")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, "Subsurface Weight", 0.45)
    _set_bsdf(bsdf, "Subsurface Scale", 0.014)
    _set_bsdf(bsdf, "Subsurface Radius", (1.0, 0.20, 0.12))
    _set_bsdf(bsdf, "Coat Weight", 0.85)
    _set_bsdf(bsdf, "Coat Roughness", 0.07)
    _set_bsdf(bsdf, "Coat IOR", 1.44)
    _set_bsdf(bsdf, "Emission Color", (0.36, 0.026, 0.034))
    _set_bsdf(bsdf, "Emission Strength", 0.06)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_org = nt.nodes.new("ShaderNodeTexNoise")
    n_org.inputs["Scale"].default_value = 28.0
    n_org.inputs["Detail"].default_value = 7.0
    n_org.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_org.inputs["Vector"])

    col_out = _mix_rgba(nt, n_org.outputs["Fac"], (0.28, 0.024, 0.032), (0.42, 0.040, 0.052))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = 0.24
    mr_r.inputs["To Max"].default_value = 0.32
    nt.links.new(n_org.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(n_org.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_clinical_skin_xray() -> Any:
    """
    Clean hollow translucent anatomical torso contour shell for Mode B Clinical OR:
      - Strictly `CameraRay * (1 - Backfacing) * pow(LayerWeight.Facing, 3.2)` hollow edge rim.
      - Routes `LightPath.Is Shadow Ray -> Transparent BSDF` so ribs & heart stay crisp & bright.
    """
    mat = bpy.data.materials.new(name="Mat_ClinicalSkinXRay")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    cam_front = _build_camera_front_gate(nt)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34

    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    pow_f.inputs[1].default_value = 3.2
    nt.links.new(lw.outputs["Facing"], pow_f.inputs[0])

    rim_gate = nt.nodes.new("ShaderNodeMath")
    rim_gate.operation = "MULTIPLY"
    nt.links.new(pow_f.outputs["Value"], rim_gate.inputs[0])
    nt.links.new(cam_front, rim_gate.inputs[1])

    # Crisp glass-like translucent rim + clean luminous white-cyan silhouette against powder-blue OR backdrop
    gloss_fac = nt.nodes.new("ShaderNodeMath")
    gloss_fac.operation = "MULTIPLY"
    gloss_fac.use_clamp = True
    gloss_fac.inputs[1].default_value = 0.32
    nt.links.new(rim_gate.outputs["Value"], gloss_fac.inputs[0])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 1.45
    nt.links.new(rim_gate.outputs["Value"], em_str.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.76, 0.92, 1.00, 1.0)
    gloss.inputs["Roughness"].default_value = 0.14

    mix_shell = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gloss_fac.outputs["Value"], mix_shell.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_shell.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_shell.inputs[2])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.82, 0.96, 1.00, 1.0)
    nt.links.new(em_str.outputs["Value"], em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mix_shell.outputs["Shader"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _add_shadow_ray_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_bfd_shockwave_ring() -> tuple[Any, Any]:
    """
    Local-space `TexCoord.Object` `TexWave(RINGS)` animated 44mm Backface Deformation shockwave glow.
    Returns `(material, phase_value_node)` where `phase_value_node.outputs[0]` is keyframed `0.0 -> 1.0`
    matching `jacket_contract.beat3_shockwave_phase_at(frame)`.
    """
    mat = bpy.data.materials.new(name="Mat_BFDShockwaveRing")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Keyframable shockwave phase (0.0 = dormant before bfd_slam_start -> 1.0 = full expansion)
    phase_val = nt.nodes.new("ShaderNodeValue")
    phase_val.name = "BFD_WavePhase"
    phase_val.label = "BFD Wave Phase"
    phase_val.outputs[0].default_value = 0.0

    # Local-space spherical radial distance from impact origin (0, 0, 0)
    v_len = nt.nodes.new("ShaderNodeVectorMath")
    v_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], v_len.inputs[0])

    # Outward-traveling concentric shockwave phase offset (-18.0 * phase)
    phase_off = nt.nodes.new("ShaderNodeMath")
    phase_off.operation = "MULTIPLY"
    phase_off.inputs[1].default_value = -18.0
    nt.links.new(phase_val.outputs[0], phase_off.inputs[0])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.rings_direction = "SPHERICAL"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 7.5
    wave.inputs["Distortion"].default_value = 1.2
    wave.inputs["Detail"].default_value = 3.0
    wave.inputs["Detail Scale"].default_value = 1.5
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(phase_off.outputs["Value"], wave.inputs["Phase Offset"])

    # Sharpen concentric crests so glowing amber-crimson rings read crisply across ribs
    crest = nt.nodes.new("ShaderNodeMapRange")
    crest.clamp = True
    crest.interpolation_type = "SMOOTHSTEP"
    crest.inputs["From Min"].default_value = 0.34
    crest.inputs["From Max"].default_value = 0.88
    crest.inputs["To Min"].default_value = 0.0
    crest.inputs["To Max"].default_value = 1.0
    nt.links.new(wave.outputs["Fac"], crest.inputs["Value"])

    # Expanding outer shockwave front radius: 0.035m -> 0.28m with full brightness up to 55% front
    r_front = nt.nodes.new("ShaderNodeMapRange")
    r_front.clamp = True
    r_front.inputs["From Min"].default_value = 0.0
    r_front.inputs["From Max"].default_value = 1.0
    r_front.inputs["To Min"].default_value = 0.035
    r_front.inputs["To Max"].default_value = 0.28
    nt.links.new(phase_val.outputs[0], r_front.inputs["Value"])

    r_norm = nt.nodes.new("ShaderNodeMath")
    r_norm.operation = "DIVIDE"
    r_norm.use_clamp = True
    nt.links.new(v_len.outputs["Value"], r_norm.inputs[0])
    nt.links.new(r_front.outputs["Result"], r_norm.inputs[1])

    r_env = nt.nodes.new("ShaderNodeMapRange")
    r_env.clamp = True
    r_env.interpolation_type = "SMOOTHSTEP"
    r_env.inputs["From Min"].default_value = 0.55
    r_env.inputs["From Max"].default_value = 1.0
    r_env.inputs["To Min"].default_value = 1.0
    r_env.inputs["To Max"].default_value = 0.0
    nt.links.new(r_norm.outputs["Value"], r_env.inputs["Value"])

    # Smooth on-gate so phase=0.0 is 100% invisible
    on_gate = nt.nodes.new("ShaderNodeMapRange")
    on_gate.clamp = True
    on_gate.interpolation_type = "SMOOTHSTEP"
    on_gate.inputs["From Min"].default_value = 0.0
    on_gate.inputs["From Max"].default_value = 0.05
    on_gate.inputs["To Min"].default_value = 0.0
    on_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(phase_val.outputs[0], on_gate.inputs["Value"])

    # High-chroma glowing amber-crimson trauma ramp across ring crests (ultra-low blue avoids AgX pastel wash)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.76, 0.02, 0.015, 1.0)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = (1.00, 0.62, 0.08, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.50)
    e_mid.color = (1.00, 0.16, 0.02, 1.0)
    nt.links.new(crest.outputs["Result"], ramp.inputs["Fac"])

    # Combine crest * radial envelope * on_gate * camera-front into crisp MixShader band alpha
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(crest.outputs["Result"], m1.inputs[0])
    nt.links.new(r_env.outputs["Result"], m1.inputs[1])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(on_gate.outputs["Result"], m2.inputs[1])

    cam_front = _build_camera_front_gate(nt)
    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    nt.links.new(cam_front, m3.inputs[1])

    alpha_fac = nt.nodes.new("ShaderNodeMath")
    alpha_fac.operation = "MULTIPLY"
    alpha_fac.use_clamp = True
    alpha_fac.inputs[1].default_value = 0.90
    nt.links.new(m3.outputs["Value"], alpha_fac.inputs[0])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 6.5
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])

    # MixShader suppresses powder-blue backdrop strictly on glowing crests so amber-crimson rings punch cleanly
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_fac.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])

    _add_shadow_ray_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat, phase_val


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


def _build_muzzle_flame() -> Any:
    """
    3-Zone Blackbody Muzzle Flame Emission:
      - Bright incandescent yellow inner center -> fiery orange-gold core `(1.0, 0.52, 0.12)`
        -> deep fiery red-orange wispy tips (`Emission 9.5`).
      - Gated by front-facing `(1 - Facing)^2.6` smooth radial transparency falloff + 3D Noise
        turbulence + smooth tip fade to `0.0` + Shadow-Ray Bypass so `f=59` never renders as a
        blocky clipped-white polygon.
    """
    mat = bpy.data.materials.new(name="Mat_MuzzleFlame")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Local radial/axial distance from muzzle base (0,0,0) works for any cone/plume orientation
    v_len = nt.nodes.new("ShaderNodeVectorMath")
    v_len.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], v_len.inputs[0])

    n_turb = nt.nodes.new("ShaderNodeTexNoise")
    n_turb.inputs["Scale"].default_value = 28.0
    n_turb.inputs["Detail"].default_value = 6.0
    n_turb.inputs["Roughness"].default_value = 0.62
    n_turb.inputs["Distortion"].default_value = 0.85
    nt.links.new(tc.outputs["Object"], n_turb.inputs["Vector"])

    # Normalize local plume length (0.0 base -> 0.145m tip) with organic turbulent breakup
    norm_d = nt.nodes.new("ShaderNodeMapRange")
    norm_d.clamp = True
    norm_d.inputs["From Min"].default_value = 0.0
    norm_d.inputs["From Max"].default_value = 0.145
    norm_d.inputs["To Min"].default_value = 0.0
    norm_d.inputs["To Max"].default_value = 1.0
    nt.links.new(v_len.outputs["Value"], norm_d.inputs["Value"])

    zone_t = _mix_float(nt, 0.28, norm_d.outputs["Result"], n_turb.outputs["Fac"], clamp_result=True)

    # Deepened fiery blackbody gradient: bright yellow inner center -> fiery orange-gold core -> ember tips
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

    # Smooth core-weighted radial transparency falloff: (1.0 - Facing)^2.6 eliminates hard polygon rims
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

    # Turbulent wispy filament modulation + smooth axial tip fade all the way to 0.0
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

    # Keep flame visible to front-facing Camera + Glossy rays (prevents back-wall double-stack clipping)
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


def _build_smoke_volume() -> Any:
    """Low-density backlit gunsmoke / ceramic dust `Principled Volume` (`Density 0.14`, clean GPU OIDN)."""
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

    # Soft spherical boundary falloff in Generated (0..1) space so plumes never show hard mesh edges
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
# 6. Master Material Registry Factory
# ─────────────────────────────────────────────────────────────────────────────

def build_materials() -> dict[str, Any]:
    """
    Build and return the complete material dictionary for `bulletproof-jacket-truth`.
    Includes real 2K CC0 PBR materials (with safe procedural fallbacks) and the keyable
    `ShaderNodeValue` under `"bfd_wave_phase_node"` for Beat 3's 44mm BFD shockwave.
    """
    bfd_ring_mat, bfd_phase_node = _build_bfd_shockwave_ring()

    mats: dict[str, Any] = {
        # ── Real 2K CC0 PBR Architectural & Textile Surfaces ──
        "concrete_lab": _build_concrete_lab(),
        "brushed_steel": _build_brushed_steel(),
        "cordura_1000d": _build_cordura_1000d(),
        "denim_tactical": _build_denim_tactical(),

        # ── Mode C Forensic Lab Ceiling & Recessed 5600K Troffers ──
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

        # ── Glock 19 Gen 5, 9mm FMJ & 5.56mm NATO Ballistics ──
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

        # ── Beat 2 & 4 Kevlar Weave & Utility/Kitchen Knife ──
        "kevlar_gold": _build_kevlar_gold(),
        "knife_steel": _make_anisotropic_metal(
            "Mat_KnifeSteel",
            rgb_a=(0.84, 0.86, 0.89),
            rgb_b=(0.74, 0.77, 0.81),
            metallic=1.0,
            rough_lo=0.08,
            rough_hi=0.16,
            anisotropic=0.55,
            coat=0.15,
            coat_rough=0.04,
            stretch=(28.0, 2.0, 2.0),
            grain_scale=46.0,
            bump_dist=0.00025,
            bump_str=0.045,
        ),
        "knife_handle": _make_vdi30_polymer(
            "Mat_KnifeHandle",
            rgb_a=(0.030, 0.032, 0.036),
            rgb_b=(0.046, 0.050, 0.055),
            rough_lo=0.52,
            rough_hi=0.68,
            ior=1.48,
            coat=0.04,
            noise_scale=520.0,
            voronoi_scale=980.0,
            bump_dist=0.0006,
            bump_str=0.32,
        ),

        # ── Real Bulletproof Jacket Multi-Layer Cutaway & Ballistic Plate Materials ──
        "ripstop_sleeve": _build_ripstop_sleeve(),
        "antispall_coat": _build_antispall_coat(),
        "kevlar_laminate_edge": _build_kevlar_laminate_edge(),
        "uhmwpe_laminate_edge": _build_uhmwpe_laminate_edge(),
        "trauma_foam": _build_trauma_foam(),
        "spacer_mesh_3d": _build_spacer_mesh_3d(),
        "epoxy_bond": _build_epoxy_bond(),

        # ── Beat 5 & 6 SiC Ceramic Plate & UHMWPE Backer ──
        "sic_ceramic": _build_sic_ceramic(),
        "sic_fracture_core": _build_sic_fracture_core(),
        "uhmwpe_backer": _build_uhmwpe_backer(),

        # ── Beat 3 Mode B Clinical OR Anatomy, BFD Shockwave & Bare Caliper ──
        "clinical_bone": _build_clinical_bone(),
        "clinical_heart": _build_clinical_heart(),
        "clinical_skin_xray": _build_clinical_skin_xray(),
        "bfd_shockwave_ring": bfd_ring_mat,
        "bfd_wave_phase_node": bfd_phase_node,
        "caliper_white": _make_emissive_mat(
            "Mat_CaliperWhite",
            rgb=(0.85, 0.07, 0.08),
            strength=2.4,
            unshaded=True,
            shadow_bypass=True,
        ),

        # ── Multi-Mode Stage Sweeps & Satin Deck ──
        "teal_cyclorama": _make_flat_stage_mat(
            "Mat_TealCyclorama",
            linear_rgb=(0.016, 0.210, 0.286),
            roughness=0.92,
            metallic=0.0,
            spec_ior=0.08,
        ),
        "clinical_or_backdrop": _make_flat_stage_mat(
            "Mat_ClinicalORBackdrop",
            linear_rgb=(0.14, 0.34, 0.58),
            roughness=0.95,
            metallic=0.0,
            spec_ior=0.05,
        ),
        "satin_mauve_stage": _make_anisotropic_metal(
            "Mat_SatinMauveStage",
            rgb_a=(0.075, 0.055, 0.072),
            rgb_b=(0.062, 0.045, 0.060),
            metallic=0.46,
            rough_lo=0.26,
            rough_hi=0.31,
            anisotropic=0.25,
            coat=0.14,
            coat_rough=0.18,
            stretch=(2.0, 2.0, 2.0),
            grain_scale=680.0,
            bump_dist=0.0003,
            bump_str=0.03,
        ),

        # ── Transmissive Glass & Ballistic Volumetric / Emissive FX ──
        "ballistic_glass": _build_ballistic_glass(),
        "muzzle_flame": _build_muzzle_flame(),
        "vortex_cyan": _build_vortex_cyan(),
        "spark_amber": _build_spark_amber(),
        "smoke_volume": _build_smoke_volume(),
    }
    return mats
