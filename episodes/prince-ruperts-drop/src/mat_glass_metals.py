"""
mat_glass_metals.py — Real Poly Haven 2K PBRs, Metals & Blender 5.3 Dispersion Glass
Episode: `prince-ruperts-drop` (Mode D — Nocturnal Optical Polariscope Studio)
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
        if (p / "studio_vfx.py").is_file() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_studio_src()
import cc0_assets  # noqa: E402
import studio_vfx  # noqa: E402
from prd_contract import ASSET_IDS, DROP_TAIL_TIP_X  # noqa: E402


def _root(roots: dict[str, Any] | None, *keys: str) -> Any:
    return next((roots[k] for k in keys if roots and roots.get(k) is not None), None)

def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")

def _set_bsdf(bsdf: Any, **kwargs: Any) -> None:
    for k, v in kwargs.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v

def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, clamp
    for idx, src in ((0, a), (1, b)):
        if isinstance(src, (int, float)):
            n.inputs[idx].default_value = float(src)
        elif src is not None:
            nt.links.new(src, n.inputs[idx])
    return n.outputs["Value"]

def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]

def _wrap_shadow_bypass(nt: Any, surface_sock: Any, out_node: Any) -> None:
    lp, tr, mix = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surface_sock, mix.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])

def _obj_coord(nt: Any, obj_root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_root is not None:
        tc.object = obj_root
    return tc.outputs["Object"]


def build_slate_bench_mat(bench_root: Any = None) -> Any:
    """Dark charcoal-slate optical bench (Poly Haven `slate_floor` 2K + fallback)."""
    tint = (0.18, 0.20, 0.24, 1.0)
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(ASSET_IDS["pbr_bench_slate"], res="2k")
        mat = cc0_assets.build_pbr_material(
            "PRD_SlateBench", maps, scale=1.8, box_projection=True, box_blend=0.25,
            normal_strength=0.65, roughness_mult=0.82, tint_rgba=tint, coord_object=bench_root,
        )
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            _set_bsdf(bsdf, **{"Coat Weight": 0.08, "Coat Roughness": 0.28, "Specular IOR Level": 0.48})
        return mat
    except Exception:
        mat, nt, out = _new_mat("PRD_SlateBench")
        vec = _obj_coord(nt, bench_root)
        n1, v1 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexVoronoi")
        n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 12.0, 8.0, 0.62
        v1.inputs["Scale"].default_value = 26.0
        nt.links.new(vec, n1.inputs["Vector"]); nt.links.new(vec, v1.inputs["Vector"])
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type, mix_c.clamp_factor = "RGBA", True
        mix_c.inputs[6].default_value, mix_c.inputs[7].default_value = (0.040, 0.046, 0.056, 1.0), (0.075, 0.084, 0.102, 1.0)
        nt.links.new(n1.outputs["Fac"], mix_c.inputs[0])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.26, 0.002
        nt.links.new(_math(nt, "MULTIPLY_ADD", v1.outputs["Distance"], 0.35, n1.outputs["Fac"]), bmp.inputs["Height"])
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(_map_range(nt, n1.outputs["Fac"], 0.2, 0.8, 0.34, 0.52), bsdf.inputs["Roughness"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        _set_bsdf(bsdf, **{"Coat Weight": 0.08, "Coat Roughness": 0.28, "Specular IOR Level": 0.48})
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat


def build_steel_clamp_mat(clamp_root: Any = None) -> Any:
    """Anisotropic dark machined lab steel (Poly Haven `metal_plate` 2K + fallback)."""
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(ASSET_IDS["pbr_clamp_steel"], res="2k")
        mat = cc0_assets.build_pbr_material(
            "PRD_SteelClamp", maps, scale=3.0, box_projection=True, box_blend=0.25,
            normal_strength=0.45, roughness_mult=0.60, tint_rgba=(0.34, 0.37, 0.42, 1.0), coord_object=clamp_root,
        )
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for sock_name, target in (("Metallic", "MAX"), ("Roughness", "MAP")):
                inp = bsdf.inputs[sock_name]
                if inp.is_linked:
                    src = inp.links[0].from_socket
                    nt.links.remove(inp.links[0])
                    out_s = _math(nt, "MAXIMUM", src, 0.92, True) if target == "MAX" else _map_range(nt, src, 0.0, 1.0, 0.18, 0.30)
                    nt.links.new(out_s, inp)
                else:
                    inp.default_value = 0.92 if target == "MAX" else 0.24
            _set_bsdf(bsdf, Anisotropic=0.50, **{"Anisotropic Rotation": 0.25, "Coat Weight": 0.10, "Coat Roughness": 0.14})
        return mat
    except Exception:
        mat, nt, out = _new_mat("PRD_SteelClamp")
        mp, ns, bmp = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        mp.inputs["Scale"].default_value = (18.0, 18.0, 95.0)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 4.5, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.0004
        nt.links.new(_obj_coord(nt, clamp_root), mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf(bsdf, **{"Base Color": (0.28, 0.31, 0.36, 1.0), "Metallic": 0.92, "Roughness": 0.24,
                           "Anisotropic": 0.50, "Anisotropic Rotation": 0.25, "Coat Weight": 0.10})
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat


def _build_metal_mat(
    name: str, rgba: tuple[float, float, float, float], metallic: float,
    r_lo: float, r_hi: float, bump_str: float, bump_dist: float, noise_scale: float,
    extra: dict[str, Any], root: Any = None,
) -> Any:
    mat, nt, out = _new_mat(name)
    ns, bmp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = noise_scale, 6.5
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bump_str, bump_dist
    nt.links.new(_obj_coord(nt, root), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, **{"Base Color": rgba, "Metallic": metallic, **extra})
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_bullet_copper_mat(bullet_root: Any = None) -> Any:
    """Warm gleaming copper jacket (`Metallic 1.0, Rough 0.14, Coat 0.15`)."""
    return _build_metal_mat(
        "PRD_BulletCopper", (0.92, 0.50, 0.26, 1.0), 1.0, 0.11, 0.17, 0.04, 0.00025, 55.0,
        {"Anisotropic": 0.35, "Coat Weight": 0.15, "Coat Roughness": 0.06}, bullet_root,
    )


def build_bullet_lead_mat(bullet_root: Any = None) -> Any:
    """Matte sheared dark lead core (`Metallic 0.88, Rough 0.42`)."""
    return _build_metal_mat("PRD_BulletLead", (0.26, 0.28, 0.30, 1.0), 0.88, 0.36, 0.48, 0.16, 0.0005, 75.0, {}, bullet_root)


def build_crystal_drop_mat(drop_root: Any = None) -> Any:
    """Hero Blender 5.3 Dispersion glass + keyframeable Mach-5 axial crack wavefront."""
    mat = studio_vfx.build_tir_dispersion_glass_mat(
        "PRD_CrystalDrop", ior=1.52, dispersion=0.075, roughness=0.018, tint_rgb=(0.94, 0.98, 1.0),
    )
    nt = mat.node_tree
    pristine = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bypass = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"].links[0].from_node
    vec = _obj_coord(nt, drop_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    v_wave = nt.nodes.new("ShaderNodeValue"); v_wave.name = v_wave.label = "CrackWaveX"; v_wave.outputs[0].default_value = float(DROP_TAIL_TIP_X)
    v_act = nt.nodes.new("ShaderNodeValue"); v_act.name = v_act.label = "CrackActive"; v_act.outputs[0].default_value = 0.0

    dx = _math(nt, "SUBTRACT", sep.outputs["X"], v_wave.outputs[0])
    behind = _math(nt, "MULTIPLY", _map_range(nt, dx, -0.003, 0.010, 0.0, 1.0), v_act.outputs[0], True)
    wave_band = _math(nt, "MULTIPLY", _map_range(nt, _math(nt, "ABSOLUTE", dx), 0.0, 0.014, 1.0, 0.0), v_act.outputs[0], True)

    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 115.0
    nt.links.new(vec, vor.inputs["Vector"])
    vein = _map_range(nt, vor.outputs["Distance"], 0.0, 0.16, 1.0, 0.18)
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.55, 0.0012
    nt.links.new(vein, bmp.inputs["Height"])

    frost = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(frost, **{"Base Color": (0.86, 0.96, 1.0, 1.0), "Roughness": 0.42, "IOR": 1.52,
                        "Transmission Weight": 0.58, "Coat Weight": 0.55, "Coat Roughness": 0.08,
                        "Emission Color": (0.78, 0.96, 1.0, 1.0)})
    nt.links.new(_math(nt, "MULTIPLY", vein, 0.48), frost.inputs["Emission Strength"]); nt.links.new(bmp.outputs["Normal"], frost.inputs["Normal"])

    mix_s, em_w, add_w = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(behind, mix_s.inputs["Fac"]); nt.links.new(pristine.outputs["BSDF"], mix_s.inputs[1]); nt.links.new(frost.outputs["BSDF"], mix_s.inputs[2])
    em_w.inputs["Color"].default_value = (0.84, 0.98, 1.0, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", wave_band, 2.4), em_w.inputs["Strength"])
    nt.links.new(mix_s.outputs["Shader"], add_w.inputs[0]); nt.links.new(em_w.outputs["Emission"], add_w.inputs[1])
    nt.links.new(add_w.outputs["Shader"], bypass.inputs[1])
    return mat


def build_cold_water_mat(beaker_root: Any = None) -> Any:
    """Crystal quench water (`IOR 1.333, Rough 0.02, Dispersion 0.03`, shadow bypass)."""
    mat = studio_vfx.build_tir_dispersion_glass_mat("PRD_ColdWater", ior=1.333, dispersion=0.03, roughness=0.02, tint_rgb=(0.90, 0.97, 1.0))
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    ns, bmp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 18.0, 4.0
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.03, 0.0005
    nt.links.new(_obj_coord(nt, beaker_root), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat

def build_beaker_glass_mat() -> Any:
    """Lab borosilicate glass (`IOR 1.47, Rough 0.02`, shadow bypass)."""
    return studio_vfx.build_tir_dispersion_glass_mat("PRD_BeakerGlass", ior=1.47, dispersion=0.015, roughness=0.02, tint_rgb=(0.96, 0.99, 1.0))

def build_glass_shard_mat() -> Any:
    """Sparkling beveled Voronoi crystal shard (`IOR 1.52, Dispersion 0.08`, cyan Fresnel glint)."""
    mat = studio_vfx.build_tir_dispersion_glass_mat("PRD_GlassShard", ior=1.52, dispersion=0.08, roughness=0.04, tint_rgb=(0.94, 0.98, 1.0))
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bypass = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"].links[0].from_node
    lw, em, add = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    lw.inputs["Blend"].default_value, em.inputs["Color"].default_value = 0.28, (0.55, 0.94, 1.0, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 3.2, True), 0.65), em.inputs["Strength"])
    nt.links.new(bsdf.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], bypass.inputs[1])
    return mat

def build_glass_powder_mat(drop_root: Any = None) -> Any:
    """Glistening fine sugar-like crystal powder (`Rough 0.22, Coat 0.9, Emission 0.25`)."""
    mat, nt, out = _new_mat("PRD_GlassPowder")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 260.0
    nt.links.new(_obj_coord(nt, drop_root), vor.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, **{"Base Color": (0.93, 0.97, 1.0, 1.0), "Roughness": 0.22, "IOR": 1.52, "Transmission Weight": 0.42,
                       "Coat Weight": 0.90, "Coat Roughness": 0.04, "Emission Color": (0.86, 0.96, 1.0, 1.0)})
    nt.links.new(_map_range(nt, vor.outputs["Distance"], 0.0, 0.35, 0.34, 0.16), bsdf.inputs["Emission Strength"])
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat

def build_glass_metal_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble all 9 bench, metal, glass, water, shard & powder materials."""
    return {
        "slate_bench": build_slate_bench_mat(_root(local_roots, "bench", "bench_root", "stage1_root", "stage1")),
        "steel_clamp": build_steel_clamp_mat(_root(local_roots, "clamp", "clamp_root", "stage1_root", "stage1")),
        "bullet_copper": build_bullet_copper_mat(_root(local_roots, "bullet", "bullet_root")),
        "bullet_lead": build_bullet_lead_mat(_root(local_roots, "bullet", "bullet_root")),
        "crystal_drop": build_crystal_drop_mat(_root(local_roots, "drop", "drop_root")),
        "cold_water": build_cold_water_mat(_root(local_roots, "beaker", "water", "stage2_root", "stage2")),
        "beaker_glass": build_beaker_glass_mat(),
        "glass_shard": build_glass_shard_mat(),
        "glass_powder": build_glass_powder_mat(_root(local_roots, "drop", "drop_root")),
    }
