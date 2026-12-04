"""
mat_skin_cells.py — Shared node helpers + Micro-Anatomy, Macrophage & Lymph Shaders
Episode: `tattoo-macrophage-war` (Mode B Clinical Medical + Backlit Biological Macro, Blender 5.3)
V4: tissue-layer shaders moved to `mat_skin_atlas.py` (atlas palette); helpers here are shared by it.
"""
from __future__ import annotations

import os, sys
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

# ── V3 "documentary macro" palette (single retune point; linear RGBA) ──────────
PALETTE: dict[str, tuple[float, float, float, float]] = {
    "epi_peach": (0.80, 0.58, 0.48, 1.0), "epi_peach_lo": (0.74, 0.52, 0.42, 1.0),
    "epi_basal": (0.55, 0.36, 0.28, 1.0), "melanin": (0.20, 0.11, 0.07, 1.0),
    "dermis_rose": (0.62, 0.30, 0.30, 1.0), "dermis_rose_hi": (0.68, 0.36, 0.34, 1.0),
    "dermis_deep": (0.50, 0.17, 0.18, 1.0), "fat": (0.85, 0.66, 0.32, 1.0), "fat_lo": (0.78, 0.57, 0.24, 1.0),
    "collagen": (0.86, 0.78, 0.70, 1.0), "collagen_pink": (0.82, 0.68, 0.64, 1.0),
    "ink": (0.010, 0.012, 0.018, 1.0), "membrane": (0.70, 0.86, 0.88, 1.0), "membrane_rim": (0.82, 0.94, 0.96, 1.0),
    "nucleus": (0.42, 0.36, 0.62, 1.0), "lysosome": (0.95, 0.70, 0.28, 1.0), "lymph": (0.92, 0.88, 0.70, 1.0), "lymph_rim": (0.98, 0.95, 0.82, 1.0),
    "laser_ruby": (1.0, 0.04, 0.01, 1.0), "flash_orange": (1.0, 0.45, 0.10, 1.0), "ash_grey": (0.34, 0.34, 0.35, 1.0),
}; P = PALETTE
EPI_BASAL_Z = (0.165, 0.178)  # local Z of basal band (dermal-epidermal junction -> spinous layer)
DERMIS_DEPTH_Z = (0.0, 0.165)  # local Z: deep reticular -> papillary dermis


def _root(roots: dict[str, Any] | None, *keys: str) -> Any:
    return next((roots[k] for k in keys if roots and roots.get(k) is not None), None)

def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def _bind(nt: Any, sock: Any, src: Any) -> None:
    if isinstance(src, (int, float)): sock.default_value = float(src)
    elif src is not None: nt.links.new(src, sock)

def _set_bsdf(bsdf: Any, **kwargs: Any) -> None:
    for k, v in kwargs.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v

def _set_sss_skin(bsdf: Any, weight: float, scale: float, radius: tuple[float, float, float]) -> None:
    if hasattr(bsdf, "subsurface_method"):
        try: bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception: pass
    _set_bsdf(bsdf, **{"Subsurface Weight": weight, "Subsurface Scale": scale, "Subsurface Radius": radius})

def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    if isinstance(c, bool): clamp, c = c, None
    n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, bool(clamp)
    _bind(nt, n.inputs[0], a); _bind(nt, n.inputs[1], b)
    if c is not None and len(n.inputs) > 2: _bind(nt, n.inputs[2], c)
    return n.outputs["Value"]

def _mix_rgba(nt: Any, fac: Any, c_a: Any, c_b: Any) -> Any:
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.clamp_factor = "RGBA", True
    _bind(nt, m.inputs[0], fac)
    for idx, col in ((6, c_a), (7, c_b)):
        if isinstance(col, tuple): m.inputs[idx].default_value = col
        else: nt.links.new(col, m.inputs[idx])
    return m.outputs[2]

def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]

def _obj_coord(nt: Any, obj_root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_root is not None: tc.object = obj_root
    return tc.outputs["Object"]

def _tex(nt: Any, kind: str, vec: Any = None, attrs: dict[str, Any] | None = None, **inp: Any) -> Any:
    n = nt.nodes.new(kind)
    for k, v in (attrs or {}).items(): setattr(n, k, v)
    for k, v in inp.items(): n.inputs[k].default_value = v
    if vec is not None: nt.links.new(vec, n.inputs["Vector"])
    return n

def _bump(nt: Any, height_sock: Any, strength: float, distance: float, normal_sock: Any = None) -> Any:
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, distance
    nt.links.new(height_sock, b.inputs["Height"])
    if normal_sock is not None: nt.links.new(normal_sock, b.inputs["Normal"])
    return b.outputs["Normal"]

def _wrap_shadow_bypass(nt: Any, surface_sock: Any, out_node: Any) -> None:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surface_sock, mix.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])

def _val_node(nt: Any, name: str, default: float) -> Any:
    n = nt.nodes.new("ShaderNodeValue"); n.name = n.label = name; n.outputs[0].default_value = float(default)
    return n.outputs[0]

def _build_macrophage_membrane(
    name: str, base_rgba: tuple[float, float, float, float], rim_rgba: tuple[float, float, float, float],
    coat: float, rim_gain: float, alpha_node: str | None = None, apop_node: str | None = None, root: Any = None,
) -> Any:
    """Crystal-clear Fresnel macrophage membrane (`0.16 -> 0.90` rim, `Coat 0.92`, ruffled `Noise 38`)."""
    mat, nt, out = _new_mat(name)
    ns = _tex(nt, "ShaderNodeTexNoise", _obj_coord(nt, root), Scale=38.0, Detail=5.0, Roughness=0.58)
    lw = _tex(nt, "ShaderNodeLayerWeight", Blend=0.42); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, Roughness=0.06, IOR=1.37, **{"Coat Weight": coat, "Coat Roughness": 0.04, "Coat IOR": 1.44})
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.14, 0.0005), bsdf.inputs["Normal"])
    fres = _math(nt, "POWER", lw.outputs["Facing"], 1.55, True)
    if apop_node is not None:
        v_apop = _val_node(nt, apop_node, 0.0)
        nt.links.new(_mix_rgba(nt, v_apop, base_rgba, (0.52, 0.46, 0.62, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_mix_rgba(nt, v_apop, rim_rgba, (0.64, 0.56, 0.78, 1.0)), bsdf.inputs["Emission Color"])
    else: bsdf.inputs["Base Color"].default_value, bsdf.inputs["Emission Color"].default_value = base_rgba, rim_rgba
    nt.links.new(_math(nt, "MULTIPLY", fres, rim_gain * 1.45), bsdf.inputs["Emission Strength"])
    edge_vis = _map_range(nt, fres, 0.0, 1.0, 0.16, 0.90)
    fac_sock = _math(nt, "MULTIPLY", edge_vis, _val_node(nt, alpha_node, 1.0), True) if alpha_node else edge_vis
    tr, mix_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mix_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    _wrap_shadow_bypass(nt, mix_a.outputs["Shader"], out); return mat

def build_macrophage_nucleus_mat(root: Any = None) -> Any:
    """Soft stain-violet lobed nucleus (`Emission 1.4`, wet coat) visible inside membrane."""
    mat, nt, out = _new_mat("TMW_MacrophageNucleus")
    vor, lw = _tex(nt, "ShaderNodeTexVoronoi", _obj_coord(nt, root), Scale=34.0), _tex(nt, "ShaderNodeLayerWeight", Blend=0.35)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Base Color"].default_value = P["nucleus"]
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], P["nucleus"], (0.56, 0.48, 0.76, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(_bump(nt, vor.outputs["Distance"], 0.18, 0.0005), bsdf.inputs["Normal"])
    _set_bsdf(bsdf, Roughness=0.16, **{"Emission Strength": 1.4, "Coat Weight": 0.78, "Coat Roughness": 0.07})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def build_macrophage_lysosome_mat() -> Any:
    """Warm-gold lysosome granules (`Coat 0.7`, soft `Emission 0.8`)."""
    mat, nt, out = _new_mat("TMW_MacrophageLysosome"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, Roughness=0.22, **{"Base Color": P["lysosome"], "Emission Color": P["lysosome"],
                                       "Emission Strength": 0.8, "Coat Weight": 0.70, "Coat Roughness": 0.06})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def build_lymph_vessel_wall_mat() -> Any:
    """Glassy lymphatic wall carrying straw-clear lymph (transparent center -> pale straw Fresnel rim)."""
    mat, nt, out = _new_mat("TMW_LymphVesselWall"); lw = _tex(nt, "ShaderNodeLayerWeight", Blend=0.42)
    fres = _math(nt, "POWER", lw.outputs["Facing"], 1.75, True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Base Color"].default_value = P["lymph"]
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], P["lymph"], P["lymph_rim"]), bsdf.inputs["Emission Color"])
    nt.links.new(_math(nt, "MULTIPLY", fres, 0.95), bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, Roughness=0.06, IOR=1.37, **{"Coat Weight": 0.75, "Coat Roughness": 0.04})
    tr, mix_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_map_range(nt, fres, 0.0, 1.0, 0.14, 0.84), mix_a.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    _wrap_shadow_bypass(nt, mix_a.outputs["Shader"], out); return mat

def build_lymph_fluid_particle_mat() -> Any:
    """Straw-clear glowing lymph droplets (`Emission 1.6`, shadow bypass)."""
    mat, nt, out = _new_mat("TMW_LymphFluidParticle"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, Roughness=0.12, **{"Base Color": P["lymph"], "Emission Color": P["lymph"],
                                       "Emission Strength": 1.6, "Coat Weight": 0.60, "Coat Roughness": 0.06})
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out); return mat

def _build_capillary_mat(name: str, rgba: tuple[float, float, float, float], sss: float, coat: float, radius: tuple[float, float, float], skin_root: Any = None) -> Any:
    mat, nt, out = _new_mat(name)
    ns = _tex(nt, "ShaderNodeTexNoise", _obj_coord(nt, skin_root), Scale=36.0, Detail=4.0); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, Roughness=0.25, **{"Base Color": rgba, "Coat Weight": coat, "Coat Roughness": 0.08, "Specular IOR Level": 0.52})
    _set_sss_skin(bsdf, sss, 0.012, radius); nt.links.new(_bump(nt, ns.outputs["Fac"], 0.10, 0.0003), bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def build_capillary_artery_mat(skin_root: Any = None) -> Any:
    """Oxygenated crimson-coral micro-vessel (`SSS 0.30, Coat 0.65`)."""
    return _build_capillary_mat("TMW_CapillaryArtery", (0.76, 0.06, 0.07, 1.0), 0.30, 0.65, (1.0, 0.18, 0.12), skin_root)

def build_capillary_vein_mat(skin_root: Any = None) -> Any:
    """Soft deep blue-violet micro-vessel (`SSS 0.25, Coat 0.60`)."""
    return _build_capillary_mat("TMW_CapillaryVein", (0.10, 0.22, 0.66, 1.0), 0.25, 0.60, (0.24, 0.38, 1.0), skin_root)

def build_hair_follicle_mat(skin_root: Any = None) -> Any:
    """Deep chestnut-brown glossy keratin hair & follicle (`Rough 0.28, Coat 0.45`)."""
    mat, nt, out = _new_mat("TMW_HairFollicle")
    tw = _tex(nt, "ShaderNodeTexWave", _obj_coord(nt, skin_root), {"wave_type": "BANDS", "bands_direction": "Z"}, Scale=72.0, Distortion=1.4)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, tw.outputs["Fac"], (0.09, 0.045, 0.025, 1.0), (0.13, 0.065, 0.036, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, tw.outputs["Fac"], 0.14, 0.0003), bsdf.inputs["Normal"])
    _set_bsdf(bsdf, Roughness=0.28, Anisotropic=0.40, **{"Coat Weight": 0.45, "Coat Roughness": 0.12, "Specular IOR Level": 0.54})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def build_sweat_gland_mat(skin_root: Any = None) -> Any:
    """Pearlescent soft-rose coiled eccrine gland (`SSS 0.40, Coat 0.40`)."""
    mat, nt, out = _new_mat("TMW_SweatGland")
    lw, vor = _tex(nt, "ShaderNodeLayerWeight", Blend=0.35), _tex(nt, "ShaderNodeTexVoronoi", _obj_coord(nt, skin_root), Scale=48.0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], (0.84, 0.56, 0.54, 1.0), (0.94, 0.72, 0.68, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, vor.outputs["Distance"], 0.16, 0.0004), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.40, 0.012, (1.0, 0.42, 0.34))
    _set_bsdf(bsdf, Roughness=0.28, **{"Coat Weight": 0.40, "Coat Roughness": 0.10, "Sheen Weight": 0.25})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def build_skin_cell_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble the 13 cell / micro-anatomy / macrophage / lymphatic materials.

    V4: tissue-layer shaders (`epidermis_*`, `stratum_corneum`, `dermis_*`, `hypodermis_fat`, `adipocyte`,
    `muscle_fiber`, `deep_fascia`, `collagen_fiber`) live in `mat_skin_atlas.build_skin_atlas_materials`.
    """
    skin_r = _root(local_roots, "skin", "skin_root", "stage1_root", "stage1")
    s2_r = _root(local_roots, "stage2_root", "stage2", "cavern_root")
    m1_r = _root(local_roots, "m1", "m1_root", "macrophage_m1", "stage2_root")
    m2_r = _root(local_roots, "m2", "m2_root", "macrophage_m2", "stage2_root")
    return {
        "macrophage_m1_membrane": _build_macrophage_membrane("TMW_MacrophageM1", P["membrane"], P["membrane_rim"], 0.92, 1.00, "M1_Alpha", "M1_ApopMix", m1_r),
        "macrophage_m2_membrane": _build_macrophage_membrane("TMW_MacrophageM2", P["membrane"], P["membrane_rim"], 0.92, 1.20, "M2_Alpha", None, m2_r),
        "macrophage_patrol": _build_macrophage_membrane("TMW_MacrophagePatrol", (0.66, 0.82, 0.86, 1.0), P["membrane_rim"], 0.82, 0.80, None, None, s2_r),
        "macrophage_nucleus": build_macrophage_nucleus_mat(m1_r or s2_r),
        "macrophage_lysosome": build_macrophage_lysosome_mat(), "lymph_vessel_wall": build_lymph_vessel_wall_mat(),
        "lymph_fluid_particle": build_lymph_fluid_particle_mat(),
        "capillary_artery": build_capillary_artery_mat(skin_r), "capillary_vein": build_capillary_vein_mat(skin_r),
        "hair_follicle": build_hair_follicle_mat(skin_r), "sweat_gland": build_sweat_gland_mat(skin_r),
    }
