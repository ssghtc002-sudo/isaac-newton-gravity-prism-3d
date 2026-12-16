"""glass_materials.py — Blender 5.3 Dense Frosted Crystalline Cracks, Ice-Cyan Diegetic Pulse & Frame/Bench Shaders (<= 230 lines)."""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets  # noqa: E402
import glass_mat_vfx as MV  # noqa: E402
from glass_mat_highlights import LAYER_PULSE_SCHEDULES, build_highlight_materials, keyframe_val as _keyframe_val  # noqa: E402
from glass_mat_metals import add_pointiness_wear, build_copper_jacket, build_pistol_and_clamp_mats, populate_lead_bsdf  # noqa: E402
from glass_mat_polymers import build_layer_materials  # noqa: E402


def _fetch_pbr_maps(sources: tuple[tuple[str, str, str], ...]) -> dict[str, Path] | None:
    for kind, asset_id, res in sources:
        try:
            maps = (
                cc0_assets.fetch_polyhaven_pbr(asset_id, res=res)
                if kind == "ph"
                else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
            )
            if maps:
                return maps
        except Exception:  # noqa: BLE001
            continue
    return None


def _remap_bsdf_scalar(nt: Any, bsdf: Any, sock_name: str, lo: float, hi: float) -> None:
    inp = bsdf.inputs[sock_name]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.0, 1.0, lo, hi, "LINEAR"), inp)
    else:
        inp.default_value = 0.5 * (lo + hi)


def _set_bsdf_const(nt: Any, bsdf: Any, sock_name: str, val: float) -> None:
    inp = bsdf.inputs[sock_name]
    for lk in list(inp.links):
        nt.links.remove(lk)
    inp.default_value = float(val)


def _build_glass_cracked_layer(
    name: str, glow_node: str, glass_root: Any, keys: tuple[tuple[int, float], ...],
) -> bpy.types.Material:
    """Sapphire-ice crystalline cleavage web w/ per-layer animated electric ice-cyan active fracture highlight."""
    mat, nt, out = MV.new_mat(name, principled=False)
    v_glow = nt.nodes.new("ShaderNodeValue")
    v_glow.name = v_glow.label = glow_node
    v_glow.outputs[0].default_value = 0.0

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vec = MV.obj_vec(nt, glass_root)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 240.0
    nt.links.new(vec, vor.inputs["Vector"])
    n_micro = MV.noise_n(nt, vec, 190.0, detail=7.0, rough=0.68, dist=0.45).outputs["Fac"]
    facet = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", vor.outputs["Distance"], 0.55), MV.math_n(nt, "MULTIPLY", n_micro, 0.45), True)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    fres = lw.outputs["Fresnel"]
    glint_w = MV.math_n(nt, "POWER", fres, 1.45, True)

    attr_u = nt.nodes.new("ShaderNodeAttribute")
    attr_u.attribute_name = "crack_tip_u"
    tip_fade = MV.math_n(nt, "SUBTRACT", 1.0, MV.math_n(nt, "POWER", MV.map_range(nt, attr_u.outputs["Fac"], 0.0, 1.0, 0.0, 1.0, "LINEAR"), 1.40, True), True)
    core_boost = MV.map_range(nt, attr_u.outputs["Fac"], 0.0, 0.24, 0.22, 0.0, "SMOOTHSTEP")

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.88, 0.96, 1.00, 1.0)

    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Color"].default_value, gl.inputs["IOR"].default_value = (0.72, 0.93, 1.00, 1.0), 1.52
    nt.links.new(MV.map_range(nt, facet, 0.15, 0.85, 0.12, 0.20, "LINEAR"), gl.inputs["Roughness"])
    MV.add_bump(nt, facet, gl, 0.28, 0.00018)

    gs = nt.nodes.new("ShaderNodeBsdfGlossy")
    gs.inputs["Color"].default_value = (0.76, 0.96, 1.00, 1.0)
    nt.links.new(MV.map_range(nt, facet, 0.15, 0.85, 0.06, 0.14, "LINEAR"), gs.inputs["Roughness"])
    MV.add_bump(nt, facet, gs, 0.24, 0.00016)

    mx_cleave = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, glint_w, 0.08, 0.88, 0.22, 0.78, "SMOOTHSTEP"), mx_cleave.inputs["Fac"])
    nt.links.new(gl.outputs["BSDF"], mx_cleave.inputs[1])
    nt.links.new(gs.outputs["BSDF"], mx_cleave.inputs[2])

    # Electric ice-cyan active fracture highlight along spiderweb cleavage planes while this glass layer takes the hit
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.34, 0.94, 1.00, 1.0)
    em_w = MV.math_n(nt, "ADD", 0.35, MV.math_n(nt, "MULTIPLY", fres, 0.65, True), True)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", em_w, tip_fade, True), MV.math_n(nt, "MULTIPLY", v_glow.outputs[0], 4.6)), em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mx_cleave.outputs["Shader"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    front_only = MV.math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    op_arm = MV.map_range(nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", fres, 0.65), MV.math_n(nt, "MULTIPLY", facet, 0.35), True), 0.10, 0.90, 0.40, 0.64, "SMOOTHSTEP")
    pulse_op = MV.math_n(nt, "MULTIPLY", v_glow.outputs[0], 0.16, True)
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", op_arm, core_boost, True), pulse_op, True), tip_fade, True), front_only, True)

    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    _keyframe_val(mat, glow_node, keys)
    return mat


def _build_steel_frame(frame_root: Any) -> bpy.types.Material:
    """Machined parkerized gunmetal test frame (`0.068..0.098`, `Metallic 0.86`, `Rough 0.28..0.38`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Steel_Frame", principled=True)
    n_brush = MV.noise_n(nt, MV.obj_vec(nt, frame_root, (14.0, 85.0, 85.0)), 3.2, detail=7.0, rough=0.60).outputs["Fac"]
    n_micro = MV.noise_n(nt, MV.obj_vec(nt, frame_root), 180.0, detail=6.0, rough=0.65).outputs["Fac"]
    g = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", n_brush, 0.65), MV.math_n(nt, "MULTIPLY", n_micro, 0.35), True)
    nt.links.new(MV.mix_n(nt, "RGBA", g, (0.068, 0.074, 0.084, 1.0), (0.098, 0.106, 0.120, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, g, 0.2, 0.8, 0.28, 0.38), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.86), (("Specular IOR Level",), 0.42), (("Anisotropic",), 0.40), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.24, 0.26, 0.30, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    add_pointiness_wear(nt, bsdf, (0.28, 0.31, 0.35, 1.0), 0.518, 0.576, 0.30)
    MV.add_bump(nt, g, bsdf, 0.10, 0.00022)
    return mat


def _build_rubber_clamp(frame_root: Any) -> bpy.types.Material:
    """Matte black neoprene/EPDM rubber clamping gaskets (`Rubber004` 2K PBR)."""
    maps = _fetch_pbr_maps((("acg", "Rubber004", "2K-JPG"), ("ph", "rubber_tiles", "2k")))
    if maps:
        mat = cc0_assets.build_pbr_material(
            "Mat_BG_Rubber_Clamp", maps, scale=4.5, box_projection=True, box_blend=0.25,
            normal_strength=0.65, roughness_mult=1.15, tint_rgba=(0.055, 0.060, 0.068, 1.0), coord_object=frame_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _remap_bsdf_scalar(nt, bsdf, "Roughness", 0.62, 0.78)
    else:
        mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Rubber_Clamp", principled=True)
        peb = MV.noise_n(nt, MV.obj_vec(nt, frame_root), 560.0, detail=8.0, rough=0.68).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", peb, (0.018, 0.020, 0.024, 1.0), (0.032, 0.035, 0.040, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(MV.map_range(nt, peb, 0.2, 0.8, 0.60, 0.74), bsdf.inputs["Roughness"])
        MV.add_bump(nt, peb, bsdf, 0.35, 0.0005)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level",), 0.24), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.14, 0.15, 0.18, 1.0), sheen_tint=(0.03, 0.035, 0.04, 1.0))
    return mat


def _build_stencil_brand(frame_root: Any) -> bpy.types.Material:
    """Brushed satin silver/machined aluminum CNC branding (`Metallic 0.85`, `Rough 0.28`, `Emission 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Stencil_Brand", principled=True)
    n = MV.noise_n(nt, MV.obj_vec(nt, frame_root, (18.0, 180.0, 180.0)), 6.0, detail=5.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.76, 0.78, 0.80, 1.0)), (("Metallic",), 0.85), (("Roughness",), 0.28),
        (("Anisotropic",), 0.45), (("Emission Strength",), 0.0),
    ))
    MV.add_bump(nt, n, bsdf, 0.025, 0.00004)
    return mat


def _build_bench_mat(bench_root: Any) -> bpy.types.Material:
    """Dark machined gunsmith optical bench (`concrete_floor_02` / `Metal009` 2K PBR)."""
    maps = _fetch_pbr_maps((("ph", "concrete_floor_02", "2k"), ("acg", "Metal009", "2K-JPG"), ("acg", "Metal048B", "2K-JPG")))
    if maps:
        mat = cc0_assets.build_pbr_material(
            "Mat_BG_Optical_Bench", maps, scale=1.6, box_projection=True, box_blend=0.25,
            normal_strength=0.45, roughness_mult=1.25, tint_rgba=(0.13, 0.16, 0.19, 1.0), coord_object=bench_root,
        )
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        _remap_bsdf_scalar(nt, bsdf, "Roughness", 0.46, 0.62)
        _set_bsdf_const(nt, bsdf, "Metallic", 0.30)
    else:
        mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Optical_Bench", principled=True)
        n = MV.noise_n(nt, MV.obj_vec(nt, bench_root), 14.0, detail=7.0, rough=0.62).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", n, (0.028, 0.036, 0.044, 1.0), (0.048, 0.058, 0.070, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(MV.map_range(nt, n, 0.2, 0.8, 0.46, 0.60), bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value = 0.30
        MV.add_bump(nt, n, bsdf, 0.12, 0.001)
    add_pointiness_wear(nt, bsdf, (0.12, 0.14, 0.18, 1.0), 0.518, 0.578, 0.30)
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.30), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.set_dark_tint_defaults(bsdf, spec_tint=(0.16, 0.19, 0.24, 1.0), sheen_tint=(0.03, 0.035, 0.045, 1.0))
    return mat


def _build_spacer_fin(frame_root: Any) -> bpy.types.Material:
    """Machined satin titanium/aluminum layer-divider spacer fins inside top/bottom clamping jaws."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Spacer_Fin", principled=True)
    n = MV.noise_n(nt, MV.obj_vec(nt, frame_root, (24.0, 140.0, 140.0)), 4.0, detail=5.0, rough=0.50).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.62, 0.67, 0.72, 1.0)), (("Metallic",), 0.90), (("Roughness",), 0.24),
        (("Anisotropic",), 0.42), (("Specular IOR Level",), 0.55), (("Emission Strength",), 0.0),
    ))
    MV.add_bump(nt, n, bsdf, 0.04, 0.00008)
    return mat


def _build_lead_core() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_BG_Lead_Core", principled=True)
    populate_lead_bsdf(nt, bsdf, with_grit=False)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all surface, 7-ply Sapphire-Ice vs Amber-Gold cutaway, per-layer pulse/ring, crack, pistol & VFX shaders."""
    glass_root = MV.pick_root(local_roots, "glass", "hero", "stage1")
    poly_root = MV.pick_root(local_roots, "polycarb", "glass", "hero")
    frame_root = MV.pick_root(local_roots, "frame", "hero", "stage1")
    bench_root = MV.pick_root(local_roots, "bench", "env", "stage1", "hero")
    pistol_root = MV.pick_root(local_roots, "pistol", "hero", "stage1")

    mats: dict[str, Any] = build_layer_materials(glass_root, poly_root)
    mats.update(build_highlight_materials(glass_root, poly_root))
    mats.update({
        "glass_cracked_l1": _build_glass_cracked_layer(
            "Mat_BG_Crack_L1", "CrackL1Glow", glass_root, LAYER_PULSE_SCHEDULES["L1_outer_glass"],
        ),
        "glass_cracked_l3": _build_glass_cracked_layer(
            "Mat_BG_Crack_L3", "CrackL3Glow", glass_root, LAYER_PULSE_SCHEDULES["L3_mid_glass"],
        ),
        "glass_cracked_l5": _build_glass_cracked_layer(
            "Mat_BG_Crack_L5", "CrackL5Glow", glass_root, LAYER_PULSE_SCHEDULES["L5_inner_glass"],
        ),
        "steel_frame": _build_steel_frame(frame_root),
        "spacer_fin": _build_spacer_fin(frame_root),
        "rubber_clamp": _build_rubber_clamp(frame_root),
        "copper_jacket": build_copper_jacket(),
        "lead_core": _build_lead_core(),
        "stencil_brand": _build_stencil_brand(frame_root),
        "bench_mat": _build_bench_mat(bench_root),
    })
    mats["glass_cracked"] = mats["glass_cracked_l3"]
    mats.update(build_pistol_and_clamp_mats(pistol_root))
    mats.update(MV.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
