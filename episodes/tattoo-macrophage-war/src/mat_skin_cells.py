"""
mat_skin_cells.py — Biological Skin Layers, Collagen, Macrophage Membranes & Lymph Shaders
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


def build_epidermis_top_mat(skin_root: Any = None) -> Any:
    """Warm peach AgX skin using Poly Haven `leather_red_02` pore normal/roughness + SSS."""
    c_a, c_b = (0.56, 0.30, 0.21, 1.0), (0.68, 0.39, 0.28, 1.0)
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(ASSET_IDS["pbr_skin_pores"], res="2k")
        pore_maps = {k: v for k, v in maps.items() if k in ("normal", "roughness")}
        if not pore_maps:
            raise RuntimeError("Missing pore normal/roughness maps")
        mat = cc0_assets.build_pbr_material(
            "TMW_EpidermisTop", pore_maps, scale=8.5, box_projection=True, box_blend=0.25,
            normal_strength=0.34, roughness_mult=1.0, tint_rgba=(0.62, 0.35, 0.24, 1.0), coord_object=skin_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 34.0, 6.0
        nt.links.new(_obj_coord(nt, skin_root), ns.inputs["Vector"])
        nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], c_a, c_b), bsdf.inputs["Base Color"])
        r_inp = bsdf.inputs["Roughness"]
        if r_inp.is_linked:
            src = r_inp.links[0].from_socket; nt.links.remove(r_inp.links[0])
            nt.links.new(_map_range(nt, src, 0.0, 1.0, 0.42, 0.54), r_inp)
        else:
            r_inp.default_value = 0.48
        _set_sss_skin(bsdf, 0.34, 0.012, (1.0, 0.36, 0.20))
        _set_bsdf(bsdf, **{"Specular IOR Level": 0.44, "Coat Weight": 0.06, "Coat Roughness": 0.36})
        return mat
    except Exception:
        mat, nt, out = _new_mat("TMW_EpidermisTop")
        vec = _obj_coord(nt, skin_root)
        vor, ns = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise")
        vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 135.0
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 36.0, 8.0
        nt.links.new(vec, vor.inputs["Vector"]); nt.links.new(vec, ns.inputs["Vector"])
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], c_a, c_b), bsdf.inputs["Base Color"])
        nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.2, 0.8, 0.43, 0.53), bsdf.inputs["Roughness"])
        nt.links.new(_bump(nt, _math(nt, "MULTIPLY_ADD", vor.outputs["Distance"], 0.65, ns.outputs["Fac"]), 0.28, 0.0007), bsdf.inputs["Normal"])
        _set_sss_skin(bsdf, 0.34, 0.012, (1.0, 0.36, 0.20))
        _set_bsdf(bsdf, **{"Specular IOR Level": 0.44, "Coat Weight": 0.06, "Coat Roughness": 0.36})
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat


def build_epidermis_flake_mat(skin_root: Any = None) -> Any:
    """Drier warm-tan flaking keratin tiles (`Rough 0.72, SSS 0.14`)."""
    mat, nt, out = _new_mat("TMW_EpidermisFlake")
    vec = _obj_coord(nt, skin_root)
    ns, vor = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, vor.inputs["Scale"].default_value = 48.0, 6.0, 85.0
    nt.links.new(vec, ns.inputs["Vector"]); nt.links.new(vec, vor.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], (0.64, 0.44, 0.31, 1.0), (0.76, 0.56, 0.41, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.2, 0.8, 0.67, 0.77), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, _math(nt, "MULTIPLY_ADD", vor.outputs["Distance"], 0.45, ns.outputs["Fac"]), 0.24, 0.0005), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.14, 0.006, (1.0, 0.46, 0.28))
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.30, "Coat Weight": 0.0})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_dermis_tissue_mat(skin_root: Any = None, cut_face: bool = False) -> Any:
    """Clean non-gore backlit rose-terracotta dermis (`SSS 0.48, Coat 0.18`) or laminated cut face."""
    mat, nt, out = _new_mat("TMW_DermisCutFace" if cut_face else "TMW_DermisTissue")
    vec = _obj_coord(nt, skin_root)
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (32.0 if cut_face else 24.0), 6.0
    nt.links.new(vec, ns.inputs["Vector"])
    h_sock = ns.outputs["Fac"]
    if cut_face:
        tw = nt.nodes.new("ShaderNodeTexWave"); tw.wave_type, tw.bands_direction = "BANDS", "DIAGONAL"
        tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value = 26.0, 3.2
        nt.links.new(vec, tw.inputs["Vector"])
        h_sock = _math(nt, "MULTIPLY_ADD", tw.outputs["Fac"], 0.45, ns.outputs["Fac"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    c_a = (0.48, 0.15, 0.15, 1.0) if cut_face else (0.46, 0.14, 0.14, 1.0)
    c_b = (0.58, 0.21, 0.20, 1.0) if cut_face else (0.55, 0.19, 0.19, 1.0)
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], c_a, c_b), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, h_sock, 0.24 if cut_face else 0.16, 0.0007), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.44 if cut_face else 0.48, 0.015, (1.0, 0.26, 0.16))
    _set_bsdf(bsdf, Roughness=0.40 if cut_face else 0.42, **{"Coat Weight": 0.20 if cut_face else 0.18, "Coat Roughness": 0.14})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_hypodermis_fat_mat(skin_root: Any = None) -> Any:
    """Rich golden-amber subcutaneous adipose lobules (`SSS 0.42, Coat 0.22`)."""
    mat, nt, out = _new_mat("TMW_HypodermisFat")
    vec = _obj_coord(nt, skin_root)
    vor, ns = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise")
    vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value = 22.0, 18.0
    nt.links.new(vec, vor.inputs["Vector"]); nt.links.new(vec, ns.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], (0.64, 0.36, 0.07, 1.0), (0.82, 0.54, 0.14, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, _math(nt, "SUBTRACT", 1.0, vor.outputs["Distance"], True), 0.38, 0.0016), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.42, 0.015, (1.0, 0.56, 0.14))
    _set_bsdf(bsdf, Roughness=0.36, **{"Coat Weight": 0.22, "Coat Roughness": 0.12})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_collagen_fiber_mat(root: Any = None) -> Any:
    """Pearlescent warm-cream 3D collagen strands (`SSS 0.30, Rough 0.32, Coat 0.25`)."""
    mat, nt, out = _new_mat("TMW_CollagenFiber")
    tw, lw = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeLayerWeight")
    tw.inputs["Scale"].default_value, tw.inputs["Distortion"].default_value, lw.inputs["Blend"].default_value = 42.0, 1.8, 0.35
    nt.links.new(_obj_coord(nt, root), tw.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], (0.72, 0.58, 0.46, 1.0), (0.88, 0.78, 0.66, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, tw.outputs["Fac"], 0.18, 0.0005), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.30, 0.010, (1.0, 0.52, 0.36))
    _set_bsdf(bsdf, Roughness=0.32, **{"Coat Weight": 0.25, "Coat Roughness": 0.11, "Sheen Weight": 0.22})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_macrophage_membrane(
    name: str, base_rgba: tuple[float, float, float, float], rim_rgba: tuple[float, float, float, float],
    coat: float, rim_gain: float, alpha_node: str | None = None, apop_node: str | None = None, root: Any = None,
) -> Any:
    """Crystal-translucent gelatinous macrophage membrane (clear center -> vivid cyan Fresnel rim)."""
    mat, nt, out = _new_mat(name)
    ns, lw = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeLayerWeight")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = 22.0, 4.0, 0.42
    nt.links.new(_obj_coord(nt, root), ns.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, Roughness=0.07, IOR=1.37, **{"Coat Weight": coat, "Coat Roughness": 0.04, "Coat IOR": 1.44})
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.12, 0.0005), bsdf.inputs["Normal"])
    fres = _math(nt, "POWER", lw.outputs["Facing"], 1.55, True)
    rim = _math(nt, "MULTIPLY", fres, rim_gain * 1.45)
    if apop_node is not None:
        v_apop = _val_node(nt, apop_node, 0.0)
        nt.links.new(_mix_rgba(nt, v_apop, base_rgba, (0.52, 0.46, 0.62, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_mix_rgba(nt, v_apop, rim_rgba, (0.64, 0.56, 0.78, 1.0)), bsdf.inputs["Emission Color"])
    else:
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Emission Color"].default_value = base_rgba, rim_rgba
    nt.links.new(rim, bsdf.inputs["Emission Strength"])
    # Crystal-clear center (20% opacity) -> vivid opaque-glowing Fresnel rim (88% opacity) so internal ink & nucleus shine through!
    edge_vis = _map_range(nt, fres, 0.0, 1.0, 0.18, 0.88)
    fac_sock = edge_vis
    if alpha_node is not None:
        fac_sock = _math(nt, "MULTIPLY", edge_vis, _val_node(nt, alpha_node, 1.0), True)
    tr, mix_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mix_a.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    _wrap_shadow_bypass(nt, mix_a.outputs["Shader"], out)
    return mat


def build_macrophage_nucleus_mat(root: Any = None) -> Any:
    """Deep glowing sapphire-violet lobed nucleus (`Emission 3.6`, wet coat) visible inside membrane."""
    mat, nt, out = _new_mat("TMW_MacrophageNucleus")
    vor, lw = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeLayerWeight")
    vor.inputs["Scale"].default_value, lw.inputs["Blend"].default_value = 34.0, 0.35
    nt.links.new(_obj_coord(nt, root), vor.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.10, 0.14, 0.62, 1.0)
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], (0.14, 0.24, 0.96, 1.0), (0.48, 0.22, 1.0, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(_bump(nt, vor.outputs["Distance"], 0.18, 0.0005), bsdf.inputs["Normal"])
    _set_bsdf(bsdf, Roughness=0.16, **{"Emission Strength": 3.6, "Coat Weight": 0.78, "Coat Roughness": 0.07})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_lymph_vessel_wall_mat() -> Any:
    """Crystal-clear glass-teal lymphatic capillary (transparent center -> luminous Fresnel rim)."""
    mat, nt, out = _new_mat("TMW_LymphVesselWall")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    fres = _math(nt, "POWER", lw.outputs["Facing"], 1.75, True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.36, 0.74, 0.78, 1.0)
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], (0.28, 0.78, 0.88, 1.0), (0.98, 0.82, 0.38, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(_math(nt, "MULTIPLY", fres, 1.35), bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, Roughness=0.06, IOR=1.37, **{"Coat Weight": 0.75, "Coat Roughness": 0.04})
    tr, mix_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_map_range(nt, fres, 0.0, 1.0, 0.14, 0.84), mix_a.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_a.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    _wrap_shadow_bypass(nt, mix_a.outputs["Shader"], out)
    return mat


def build_lymph_fluid_particle_mat() -> Any:
    """Warm golden glowing lymph droplets (`Emission 3.0`, shadow bypass)."""
    mat, nt, out = _new_mat("TMW_LymphFluidParticle")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, Roughness=0.12, **{"Base Color": (1.0, 0.84, 0.36, 1.0), "Emission Color": (1.0, 0.80, 0.28, 1.0),
                                       "Emission Strength": 3.0, "Coat Weight": 0.60, "Coat Roughness": 0.06})
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def build_skin_cell_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble all 12 biological skin, collagen, macrophage & lymphatic materials."""
    skin_r = _root(local_roots, "skin", "skin_root", "stage1_root", "stage1")
    s2_r = _root(local_roots, "stage2_root", "stage2", "cavern_root")
    m1_r = _root(local_roots, "m1", "m1_root", "macrophage_m1", "stage2_root")
    m2_r = _root(local_roots, "m2", "m2_root", "macrophage_m2", "stage2_root")
    return {
        "epidermis_top": build_epidermis_top_mat(skin_r),
        "epidermis_flake": build_epidermis_flake_mat(skin_r),
        "dermis_tissue": build_dermis_tissue_mat(skin_r, cut_face=False),
        "dermis_cut_face": build_dermis_tissue_mat(skin_r, cut_face=True),
        "hypodermis_fat": build_hypodermis_fat_mat(skin_r),
        "collagen_fiber": build_collagen_fiber_mat(s2_r or skin_r),
        "macrophage_m1_membrane": _build_macrophage_membrane(
            "TMW_MacrophageM1", (0.14, 0.82, 0.86, 1.0), (0.20, 0.95, 1.0, 1.0),
            0.85, 1.50, alpha_node="M1_Alpha", apop_node="M1_ApopMix", root=m1_r,
        ),
        "macrophage_m2_membrane": _build_macrophage_membrane(
            "TMW_MacrophageM2", (0.10, 0.90, 0.88, 1.0), (0.14, 1.0, 0.96, 1.0),
            0.88, 1.85, alpha_node="M2_Alpha", apop_node=None, root=m2_r,
        ),
        "macrophage_patrol": _build_macrophage_membrane(
            "TMW_MacrophagePatrol", (0.18, 0.58, 0.84, 1.0), (0.24, 0.76, 0.98, 1.0),
            0.78, 1.05, alpha_node=None, apop_node=None, root=s2_r,
        ),
        "macrophage_nucleus": build_macrophage_nucleus_mat(m1_r or s2_r),
        "lymph_vessel_wall": build_lymph_vessel_wall_mat(),
        "lymph_fluid_particle": build_lymph_fluid_particle_mat(),
    }
