"""tp_materials.py — Day-1 Cinema PBR Gunmetal Bench, Caliper Rails, Range Surfaces & Paper/VFX Facade (<= 260 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import tp_mat_paper_vfx as MPV  # noqa: E402


def _tune_pbr_roughness(nt: Any, bsdf: Any, r_min: float, r_max: float) -> None:
    """Remap linked PBR roughness cleanly into a calibrated AgX range."""
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        prev = r_in.links[0].from_socket
        nt.links.remove(r_in.links[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.12, 0.88
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(r_min), float(r_max)
        nt.links.new(prev, mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], r_in)
    else:
        r_in.default_value = 0.5 * (r_min + r_max)


def _make_pbr_metal(
    name: str, maps: dict[str, Path] | None, root: Any, scale: float,
    tint: tuple[float, float, float, float], metallic: float,
    r_min: float, r_max: float, aniso: float = 0.52,
    normal_strength: float = 0.55, gamma: float = 1.0,
) -> bpy.types.Material:
    """Build local-space box-projected brushed metal from 2K AmbientCG PBR with graceful fallback."""
    if maps:
        mat = cc0.build_pbr_material(
            name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=normal_strength, roughness_mult=1.0, tint_rgba=tint, coord_object=root,
        )
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if abs(gamma - 1.0) > 1e-3 and bsdf.inputs["Base Color"].is_linked:
                prev_c = bsdf.inputs["Base Color"].links[0].from_socket
                nt.links.remove(bsdf.inputs["Base Color"].links[0])
                gam = nt.nodes.new("ShaderNodeGamma")
                gam.inputs["Gamma"].default_value = float(gamma)
                nt.links.new(prev_c, gam.inputs["Color"])
                nt.links.new(gam.outputs["Color"], bsdf.inputs["Base Color"])
            for lk in list(bsdf.inputs["Metallic"].links):
                nt.links.remove(lk)
            bsdf.inputs["Metallic"].default_value = float(metallic)
            _tune_pbr_roughness(nt, bsdf, r_min, r_max)
            if "Anisotropic" in bsdf.inputs:
                bsdf.inputs["Anisotropic"].default_value = float(aniso)
        return mat

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 32.0 * scale, 6.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Metallic"].default_value = float(metallic)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, r_min, r_max
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = float(aniso)
    return mat


def _make_brushed_satin_metal(
    name: str, maps: dict[str, Path] | None, root: Any,
    base_rgba: tuple[float, float, float, float], metallic: float,
    r_min: float, r_max: float, aniso: float = 0.55,
    grain_stretch: tuple[float, float, float] = (1.6, 20.0, 20.0),
    albedo_var: float = 0.14, bump_strength: float = 0.16,
) -> bpy.types.Material:
    """AgX-calibrated brushed linear-grain satin metal (never crushed by dark PBR albedo multiplication)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    if root is not None:
        tc.object = root
    mp.inputs["Scale"].default_value = grain_stretch
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 7.5, 8.0, 0.62
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])

    lo_c = tuple(max(0.0, c * (1.0 - albedo_var)) for c in base_rgba[:3]) + (1.0,)
    hi_c = tuple(min(1.0, c * (1.0 + albedo_var)) for c in base_rgba[:3]) + (1.0,)
    mx_c = nt.nodes.new("ShaderNodeMix")
    mx_c.data_type = "RGBA"
    mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = lo_c, hi_c
    nt.links.new(ns.outputs["Fac"], mx_c.inputs[0])
    nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = 0.5 * (r_min + r_max)
    bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = float(aniso)

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.25, 0.78
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(r_min), float(r_max)
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(bump_strength), 0.00045
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    prev_n = bmp.outputs["Normal"]
    if maps and (maps.get("displacement") or maps.get("roughness")):
        mp_p = nt.nodes.new("ShaderNodeMapping")
        mp_p.inputs["Scale"].default_value = (2.2, 2.2, 2.2)
        nt.links.new(tc.outputs["Object"], mp_p.inputs["Vector"])
        tx = MPV._box_tex(nt, mp_p.outputs["Vector"], maps.get("displacement") or maps["roughness"], True, blend=0.30)
        bmp2 = nt.nodes.new("ShaderNodeBump")
        bmp2.inputs["Strength"].default_value, bmp2.inputs["Distance"].default_value = 0.14, 0.0008
        nt.links.new(tx.outputs["Color"], bmp2.inputs["Height"])
        nt.links.new(prev_n, bmp2.inputs["Normal"])
        prev_n = bmp2.outputs["Normal"]
    nt.links.new(prev_n, bsdf.inputs["Normal"])
    return mat


def _make_polymer_grip(maps: dict[str, Path] | None, root: Any) -> bpy.types.Material:
    """VDI-30 stippled matte black polymer (`IOR 1.49`, `Plastic013A` + `Noise + Voronoi Smooth F1` micro-bump)."""
    tint = (0.042, 0.045, 0.050, 1.0)
    if maps:
        mat = cc0.build_pbr_material(
            name="Mat_PolymerGrip_VDI30", maps=maps, scale=4.2, box_projection=True, box_blend=0.25,
            normal_strength=0.55, roughness_mult=1.0, tint_rgba=tint, coord_object=root,
        )
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    else:
        mat = bpy.data.materials.new("Mat_PolymerGrip_VDI30")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = tint

    if bsdf is not None:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["IOR"].default_value = 1.49
        _tune_pbr_roughness(nt, bsdf, 0.54, 0.68)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        if root is not None:
            tc.object = root
        ns, vor = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 6.0
        vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 220.0
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        mix_h = nt.nodes.new("ShaderNodeMix")
        mix_h.data_type, mix_h.inputs[0].default_value = "FLOAT", 0.5
        nt.links.new(ns.outputs["Fac"], mix_h.inputs[2])
        nt.links.new(vor.outputs["Distance"], mix_h.inputs[3])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.28, 0.0005
        nt.links.new(mix_h.outputs[0], bmp.inputs["Height"])
        if bsdf.inputs["Normal"].is_linked:
            prev_n = bsdf.inputs["Normal"].links[0].from_socket
            nt.links.remove(bsdf.inputs["Normal"].links[0])
            nt.links.new(prev_n, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_emissive_glow(
    name: str, color: tuple[float, float, float, float], strength: float, shadow_bypass: bool = True,
) -> bpy.types.Material:
    """AgX-calibrated crisp emissive caliper marker with optional shadow-ray bypass (zero whiteout)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = color, float(strength)
    sh_out = MPV.add_shadow_bypass(nt, em.outputs["Emission"]) if shadow_bypass else em.outputs["Emission"]
    nt.links.new(sh_out, out.inputs["Surface"])
    return mat


def _make_amber_digit_mat(
    name: str, base_rgba: tuple[float, float, float, float],
    em_rgba: tuple[float, float, float, float], strength: float,
) -> bpy.types.Material:
    """AgX-calibrated deep amber-gold 3D gate numeral shader (metallic bevels + crisp non-clipping glow)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Emission Color"].default_value = em_rgba
    bsdf.inputs["Emission Strength"].default_value = float(strength)
    nt.links.new(MPV.add_shadow_bypass(nt, bsdf.outputs["BSDF"]), out.inputs["Surface"])
    return mat


def _make_brand_bezel(root: Any) -> bpy.types.Material:
    """Rich matte-satin dark anodized charcoal-gunmetal housing (`Emission=0.0`) for plaques & brand bezel."""
    mat = bpy.data.materials.new("Mat_Brand_CharcoalBezel")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
    if root is not None:
        tc.object = root
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 140.0, 6.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    bsdf.inputs["Base Color"].default_value = (0.028, 0.032, 0.038, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.32
    bsdf.inputs["Emission Strength"].default_value = 0.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.10, 0.00035
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_ground_pbr(
    name: str, maps: dict[str, Path] | None, root: Any, scale: float,
    tint: tuple[float, float, float, float], r_min: float, r_max: float, normal_strength: float,
) -> bpy.types.Material:
    """Outdoor range concrete pad / earthen berm 2K PBR with local-space box projection."""
    if maps:
        mat = cc0.build_pbr_material(
            name=name, maps=maps, scale=scale, box_projection=True, box_blend=0.30,
            normal_strength=normal_strength, roughness_mult=1.0, tint_rgba=tint, coord_object=root,
        )
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            _tune_pbr_roughness(nt, bsdf, r_min, r_max)
            bsdf.inputs["Specular IOR Level"].default_value = 0.28
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Roughness"].default_value = 0.5 * (r_min + r_max)
    return mat


def build_all_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    """Build all 27 S3-11 materials (satin gunmetal bench, dark-anodized stop gates, range, paper, .50 AE & VFX)."""
    root = MPV.unwrap_local_root(local_root)
    m_48b = MPV.resolve_pbr_maps("Metal048B", "2K-JPG", "acg")
    m_46b = MPV.resolve_pbr_maps("Metal046B", "2K-JPG", "acg")
    m_009 = MPV.resolve_pbr_maps("Metal009", "2K-JPG", "acg")
    p_013 = MPV.resolve_pbr_maps("Plastic013A", "2K-JPG", "acg")
    c_pad = MPV.resolve_pbr_maps("concrete_floor_worn_001", "2k", "ph")
    d_brm = MPV.resolve_pbr_maps("dirt_floor", "2k", "ph")

    mats: dict[str, bpy.types.Material] = {
        "gunmetal_bench": _make_brushed_satin_metal(
            "Mat_Gunmetal_Bench", m_48b, root, base_rgba=(0.088, 0.098, 0.112, 1.0),
            metallic=0.82, r_min=0.30, r_max=0.38, aniso=0.52,
            grain_stretch=(1.6, 22.0, 22.0), albedo_var=0.16, bump_strength=0.16,
        ),
        "stainless_rail": _make_brushed_satin_metal(
            "Mat_Stainless_Rail", m_46b, root, base_rgba=(0.78, 0.80, 0.83, 1.0),
            metallic=0.92, r_min=0.18, r_max=0.26, aniso=0.58,
            grain_stretch=(2.4, 28.0, 28.0), albedo_var=0.08, bump_strength=0.10,
        ),
        "fixture_steel": _make_brushed_satin_metal(
            "Mat_Fixture_Steel", m_009, root, base_rgba=(0.140, 0.154, 0.174, 1.0),
            metallic=0.85, r_min=0.26, r_max=0.36, aniso=0.48,
            grain_stretch=(2.0, 18.0, 18.0), albedo_var=0.14, bump_strength=0.16,
        ),
        "polymer_grip": _make_polymer_grip(p_013, root),
        "gold_anodized": _make_brushed_satin_metal(
            "Mat_Gold_Anodized", m_46b, root, base_rgba=(0.78, 0.54, 0.14, 1.0),
            metallic=0.95, r_min=0.21, r_max=0.27, aniso=0.55,
            grain_stretch=(2.4, 26.0, 26.0), albedo_var=0.05, bump_strength=0.10,
        ),
        "gate_digit_gold": _make_amber_digit_mat(
            "Mat_Gate_Digit_Gold", base_rgba=(0.95, 0.68, 0.12, 1.0),
            em_rgba=(1.0, 0.62, 0.06, 1.0), strength=4.6,
        ),
        "gold_glow": _make_emissive_glow("Mat_Gold_CaliperGlow", (1.0, 0.62, 0.06, 1.0), strength=4.2, shadow_bypass=True),
        "cyan_glow": _make_emissive_glow("Mat_Cyan_CaliperGlow", (0.10, 0.78, 1.0, 1.0), strength=4.0, shadow_bypass=True),
        "crimson_accent": _make_pbr_metal(
            "Mat_Crimson_StopBlock", m_46b, root, scale=2.8,
            tint=(0.64, 0.055, 0.055, 1.0), metallic=0.88, r_min=0.22, r_max=0.32,
            aniso=0.48, normal_strength=0.32,
        ),
        "brand_silver": _make_brushed_satin_metal(
            "Mat_Brand_GoyalSMo_Silver", m_46b, root, base_rgba=(0.78, 0.80, 0.82, 1.0),
            metallic=0.85, r_min=0.21, r_max=0.27, aniso=0.50,
            grain_stretch=(2.8, 32.0, 32.0), albedo_var=0.06, bump_strength=0.08,
        ),
        "brand_bezel": _make_brand_bezel(root),
        "concrete_pad": _make_ground_pbr(
            "Mat_Range_ConcretePad", c_pad, root, scale=0.42,
            tint=(0.66, 0.64, 0.61, 1.0), r_min=0.74, r_max=0.88, normal_strength=0.82,
        ),
        "earthen_berm": _make_ground_pbr(
            "Mat_Range_EarthenBerm", d_brm, root, scale=0.32,
            tint=(0.76, 0.68, 0.56, 1.0), r_min=0.84, r_max=0.96, normal_strength=0.95,
        ),
    }
    mats.update(MPV.build_paper_vfx_materials(root))
    return mats
