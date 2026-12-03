"""
mat_ink_laser.py — Obsidian Tattoo Ink, Surgical Steel, Picosecond Laser & Studio Stage Shaders
Episode: `tattoo-macrophage-war` (Mode B Clinical Medical + Backlit Biological Macro, Blender 5.3)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import bpy


def _ensure_studio_src() -> None:
    here = Path(__file__).resolve().parent
    cands = [here, *(p / "src" for p in here.parents), Path.cwd() / "src", Path("/opt/newton_repo/src")]
    if env_src := os.environ.get("STUDIO_SRC"):
        cands.insert(1, Path(env_src))
    for p in cands:
        if (p / "cc0_assets.py").is_file() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_studio_src()
import cc0_assets  # noqa: E402
from tmw_contract import ASSET_IDS  # noqa: E402


def _root(roots: dict[str, Any] | None, *keys: str) -> Any:
    return next((roots[k] for k in keys if roots and roots.get(k) is not None), None)

def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def _bind(nt: Any, sock: Any, src: Any) -> None:
    if isinstance(src, (int, float)):
        sock.default_value = float(src)
    elif src is not None:
        nt.links.new(src, sock)

def _set_bsdf(bsdf: Any, **kwargs: Any) -> None:
    for k, v in kwargs.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v

def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    if isinstance(c, bool):
        clamp, c = c, None
    n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, bool(clamp)
    _bind(nt, n.inputs[0], a); _bind(nt, n.inputs[1], b)
    if c is not None and len(n.inputs) > 2:
        _bind(nt, n.inputs[2], c)
    return n.outputs["Value"]

def _mix_rgba(nt: Any, fac: Any, c_a: Any, c_b: Any) -> Any:
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.clamp_factor = "RGBA", True
    _bind(nt, m.inputs[0], fac)
    for idx, col in ((6, c_a), (7, c_b)):
        if isinstance(col, tuple):
            m.inputs[idx].default_value = col
        else:
            nt.links.new(col, m.inputs[idx])
    return m.outputs[2]

def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]

def _obj_coord(nt: Any, obj_root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_root is not None:
        tc.object = obj_root
    return tc.outputs["Object"]

def _bump(nt: Any, height_sock: Any, strength: float, distance: float) -> Any:
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, distance
    nt.links.new(height_sock, b.inputs["Height"])
    return b.outputs["Normal"]

def _wrap_shadow_bypass(nt: Any, surface_sock: Any, out_node: Any) -> None:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surface_sock, mix.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])

def _val_node(nt: Any, name: str, default: float) -> Any:
    n = nt.nodes.new("ShaderNodeValue"); n.name = n.label = name; n.outputs[0].default_value = float(default)
    return n.outputs[0]


def build_tattoo_ink_boulder_mat(ink_root: Any = None) -> Any:
    """Glossy obsidian-indigo ink boulder (`Rough 0.15, Coat 0.80`, Voronoi crags + indigo Fresnel)."""
    mat, nt, out = _new_mat("TMW_TattooInkBoulder")
    vec = _obj_coord(nt, ink_root)
    vor1, vor2 = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value, vor2.feature, vor2.inputs["Scale"].default_value = 38.0, "DISTANCE_TO_EDGE", 64.0
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    nt.links.new(vec, vor1.inputs["Vector"]); nt.links.new(vec, vor2.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, vor1.outputs["Distance"], (0.012, 0.022, 0.062, 1.0), (0.022, 0.038, 0.098, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, vor1.outputs["Distance"], 0.1, 0.8, 0.12, 0.18), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, _math(nt, "MULTIPLY_ADD", vor2.outputs["Distance"], 0.45, vor1.outputs["Distance"]), 0.42, 0.0014), bsdf.inputs["Normal"])
    bsdf.inputs["Emission Color"].default_value = (0.08, 0.16, 0.46, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 2.5, True), 0.42), bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, **{"Coat Weight": 0.80, "Coat Roughness": 0.06, "Specular IOR Level": 0.62})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_tattoo_ink_surface_mat(skin_root: Any = None) -> Any:
    """Matte dark-indigo dried pigment on outer epidermis."""
    mat, nt, out = _new_mat("TMW_TattooInkSurface")
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 75.0, 6.0
    nt.links.new(_obj_coord(nt, skin_root), ns.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], (0.014, 0.024, 0.064, 1.0), (0.026, 0.044, 0.105, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.2, 0.8, 0.62, 0.74), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.18, 0.0005), bsdf.inputs["Normal"])
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.34, "Coat Weight": 0.05})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_needle_steel_mat(needle_root: Any = None) -> Any:
    """Polished surgical stainless steel (`Metallic 0.98, Rough 0.12, Anisotropic 0.55`)."""
    mat, nt, out = _new_mat("TMW_NeedleSteel")
    mp, ns = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value = (24.0, 24.0, 140.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 4.0, 5.0
    nt.links.new(_obj_coord(nt, needle_root), mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, **{"Base Color": (0.86, 0.89, 0.93, 1.0), "Metallic": 0.98, "Anisotropic": 0.55,
                       "Anisotropic Rotation": 0.25, "Coat Weight": 0.14, "Coat Roughness": 0.05})
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.2, 0.8, 0.10, 0.15), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.04, 0.0002), bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_tattoo_grip_metal_mat(grip_root: Any = None) -> Any:
    """Machined brushed slate-steel with Poly Haven `metal_plate` PBR grain + fallback."""
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(ASSET_IDS["pbr_metal_grip"], res="2k")
        mat = cc0_assets.build_pbr_material(
            "TMW_TattooGripMetal", maps, scale=3.6, box_projection=True, box_blend=0.25,
            normal_strength=0.40, roughness_mult=0.65, tint_rgba=(0.36, 0.40, 0.46, 1.0), coord_object=grip_root,
        )
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for sock_name, mode in (("Metallic", "MAX"), ("Roughness", "MAP")):
                inp = bsdf.inputs[sock_name]
                if inp.is_linked:
                    src = inp.links[0].from_socket; nt.links.remove(inp.links[0])
                    nt.links.new(_math(nt, "MAXIMUM", src, 0.92, True) if mode == "MAX" else _map_range(nt, src, 0.0, 1.0, 0.18, 0.32), inp)
                else:
                    inp.default_value = 0.92 if mode == "MAX" else 0.24
            _set_bsdf(bsdf, Anisotropic=0.48, **{"Anisotropic Rotation": 0.25, "Coat Weight": 0.10, "Coat Roughness": 0.12})
        return mat
    except Exception:
        mat, nt, out = _new_mat("TMW_TattooGripMetal")
        mp, ns = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value = (18.0, 18.0, 90.0)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 5.0, 6.0
        nt.links.new(_obj_coord(nt, grip_root), mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf(bsdf, **{"Base Color": (0.34, 0.38, 0.44, 1.0), "Metallic": 0.92, "Roughness": 0.24,
                           "Anisotropic": 0.48, "Anisotropic Rotation": 0.25, "Coat Weight": 0.10})
        nt.links.new(_bump(nt, ns.outputs["Fac"], 0.09, 0.0004), bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat


def build_laser_nozzle_body_mat(nozzle_root: Any = None) -> Any:
    """Clinical titanium-white & brushed steel medical laser handpiece."""
    mat, nt, out = _new_mat("TMW_LaserNozzleBody")
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 44.0, 5.0
    nt.links.new(_obj_coord(nt, nozzle_root), ns.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, **{"Base Color": (0.85, 0.89, 0.93, 1.0), "Metallic": 0.35, "Roughness": 0.24,
                       "Anisotropic": 0.30, "Coat Weight": 0.55, "Coat Roughness": 0.08})
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.05, 0.0003), bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_laser_beam_1064_mat(laser_root: Any = None) -> Any:
    """Ruby-gold `1064 nm` picosecond beam driven by `Laser_Strength` (0=invisible, shadow bypass)."""
    mat, nt, out = _new_mat("TMW_LaserBeam1064")
    v_str = _val_node(nt, "Laser_Strength", 0.0)
    lw, tw = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeTexWave")
    lw.inputs["Blend"].default_value, tw.wave_type, tw.bands_direction = 0.38, "BANDS", "Z"
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 24.0, 0.6
    nt.links.new(_obj_coord(nt, laser_root), tw.inputs["Vector"])
    em, tr, mix = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], (1.0, 0.94, 0.82, 1.0), (1.0, 0.20, 0.06, 1.0)), em.inputs["Color"])
    pulse = _map_range(nt, tw.outputs["Fac"], 0.0, 1.0, 0.85, 1.15)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", v_str, 14.0), pulse), em.inputs["Strength"])
    nt.links.new(_math(nt, "MINIMUM", _math(nt, "MAXIMUM", v_str, 0.0, True), 1.0, True), mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1]); nt.links.new(em.outputs["Emission"], mix.inputs[2])
    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out)
    return mat


def build_shockwave_ring_mat(shock_root: Any = None) -> Any:
    """Golden-cyan photoacoustic shock ring driven by `Shock_Strength` (0=invisible, shadow bypass)."""
    mat, nt, out = _new_mat("TMW_ShockwaveRing")
    v_str = _val_node(nt, "Shock_Strength", 0.0)
    lw, ns = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeTexNoise")
    lw.inputs["Blend"].default_value, ns.inputs["Scale"].default_value = 0.40, 26.0
    nt.links.new(_obj_coord(nt, shock_root), ns.inputs["Vector"])
    em, tr, mix = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], (1.0, 0.78, 0.26, 1.0), (0.24, 0.94, 1.0, 1.0)), em.inputs["Color"])
    rim = _math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 1.35, True), _map_range(nt, ns.outputs["Fac"], 0.1, 0.9, 0.72, 1.0), True)
    nt.links.new(_math(nt, "MULTIPLY", v_str, 6.5), em.inputs["Strength"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MINIMUM", v_str, 1.0, True), rim, True), mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1]); nt.links.new(em.outputs["Emission"], mix.inputs[2])
    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out)
    return mat


def build_studio_backdrop_mat(stage1_root: Any = None) -> Any:
    """Bright Mode B clinical powder-teal matte backdrop (`(0.34, 0.64, 0.76)`, subtle vertical lift)."""
    mat, nt, out = _new_mat("TMW_StudioBackdrop")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_obj_coord(nt, stage1_root), sep.inputs["Vector"])
    col = _mix_rgba(nt, _map_range(nt, sep.outputs["Z"], -0.45, 0.65, 0.0, 1.0), (0.28, 0.56, 0.69, 1.0), (0.40, 0.70, 0.82, 1.0))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _set_bsdf(bsdf, Roughness=0.88, **{"Specular IOR Level": 0.18, "Emission Strength": 0.12})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_dermal_cavern_bg_mat(stage2_root: Any = None) -> Any:
    """Bright warm backlit peach-coral dermal alcove dome (`Emission 0.36`, clean medical macro)."""
    mat, nt, out = _new_mat("TMW_DermalCavernBG")
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 6.5, 4.0
    nt.links.new(_obj_coord(nt, stage2_root), ns.inputs["Vector"])
    col = _mix_rgba(nt, ns.outputs["Fac"], (0.80, 0.40, 0.36, 1.0), (0.88, 0.49, 0.44, 1.0))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _set_bsdf(bsdf, Roughness=0.62, **{"Subsurface Weight": 0.25, "Emission Strength": 0.36, "Specular IOR Level": 0.30})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_ink_laser_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble all 9 ink, needle, grip, laser, shockwave & studio/cavern backdrop materials."""
    s1_r = _root(local_roots, "stage1_root", "stage1", "skin", "skin_root")
    s2_r = _root(local_roots, "stage2_root", "stage2", "cavern_root")
    return {
        "tattoo_ink_boulder": build_tattoo_ink_boulder_mat(_root(local_roots, "ink", "ink_root", "boulder_root", "stage2_root")),
        "tattoo_ink_surface": build_tattoo_ink_surface_mat(s1_r),
        "needle_steel": build_needle_steel_mat(_root(local_roots, "needle", "needle_root", "stage1_root")),
        "tattoo_grip_metal": build_tattoo_grip_metal_mat(_root(local_roots, "grip", "grip_root", "needle_root", "stage1_root")),
        "laser_nozzle_body": build_laser_nozzle_body_mat(_root(local_roots, "laser", "laser_root", "nozzle_root", "stage2_root")),
        "laser_beam_1064": build_laser_beam_1064_mat(_root(local_roots, "laser", "laser_root", "stage2_root")),
        "shockwave_ring": build_shockwave_ring_mat(_root(local_roots, "shock", "shock_root", "ink_root", "stage2_root")),
        "studio_backdrop": build_studio_backdrop_mat(s1_r),
        "dermal_cavern_bg": build_dermal_cavern_bg_mat(s2_r),
    }
