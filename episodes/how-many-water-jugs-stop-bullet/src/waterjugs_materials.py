"""waterjugs_materials.py — Mode C Sunlit Desert PBR, Lengthwise Timber UV, Satin Copper + Nose Stress Veins, Crystal Water & Feathered Wet Puddles (<= 315 lines)."""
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
import studio_animation as SA  # noqa: E402
import waterjugs_contract as C  # noqa: E402
import waterjugs_mat_vfx  # noqa: E402


def _fetch(kind: str, aid: str) -> dict[str, Path]:
    try:
        return cc0.fetch_polyhaven_pbr(aid, res="2k") if kind == "ph" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
    except Exception as exc:  # noqa: BLE001
        print(f"[waterjugs_materials] {kind} fallback {aid}: {exc}", flush=True)
        return {}


def _remap_roughness(mat: Any, r_min: float, r_max: float) -> None:
    """Clamp/remap PBR roughness socket into authentic satin band [r_min, r_max] (zero mirror-chrome!)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        src = r_in.links[0].from_socket
        nt.links.remove(r_in.links[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 1.0
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = r_min, r_max
        nt.links.new(src, mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], r_in)
    else:
        r_in.default_value = 0.5 * (r_min + r_max)


def _pbr(
    name: str, maps: dict[str, Path], fallback: tuple[float, float, float, float], *,
    scale: float = 1.0, metallic: float = 0.0, rough: float = 1.0, norm: float = 0.85,
    tint: tuple[float, float, float, float] | None = None, coord: Any = None,
    coat: float = 0.0, aniso: float = 0.0, box_proj: bool = True,
    rough_band: tuple[float, float] | None = None,
) -> Any:
    if maps:
        mat = cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=box_proj, box_blend=0.25,
            normal_strength=norm, roughness_mult=rough, tint_rgba=tint, coord_object=coord if box_proj else None,
        )
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if metallic > 0.0:
            bsdf.inputs["Metallic"].default_value = metallic
    else:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = tint or fallback
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = min(0.95, 0.35 * rough)
    if rough_band is not None:
        _remap_roughness(mat, rough_band[0], rough_band[1])
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = coat, 0.06
    if aniso > 0.0 and "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    return mat


def _keyframe_val(nt: Any, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = nt.nodes.get(node_name)
    if nd is None:
        return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    if getattr(nt, "animation_data", None) and nt.animation_data.action:
        SA.set_fcurve_interp(nt, interp="BEZIER", handle_type="AUTO_CLAMPED")


def _inject_556_nose_stress_veins(mat: Any, local_root: Any) -> Any:
    """Crisp bright molten-amber fracture stress veins across 5.56 copper jacket (`f >= 650`, 0.0 on locked frames!)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    if local_root is not None:
        tc.object = local_root
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nose_m = nt.nodes.new("ShaderNodeMapRange")
    nose_m.interpolation_type, nose_m.clamp = "SMOOTHSTEP", True
    nose_m.inputs["From Min"].default_value, nose_m.inputs["From Max"].default_value = -C.B556_LEN * 0.82, -C.B556_LEN * 0.04
    nt.links.new(sep.outputs["X"], nose_m.inputs["Value"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 42.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    crack = nt.nodes.new("ShaderNodeMapRange")
    crack.interpolation_type, crack.clamp = "SMOOTHSTEP", True
    crack.inputs["From Min"].default_value, crack.inputs["From Max"].default_value = 0.0, 0.145
    crack.inputs["To Min"].default_value, crack.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(vor.outputs["Distance"], crack.inputs["Value"])
    v_stress = nt.nodes.new("ShaderNodeValue")
    v_stress.name = v_stress.label = "Nose_Stress_Veins"
    m1, m2, m_str = (nt.nodes.new("ShaderNodeMath") for _ in range(3))
    m1.operation = m2.operation = m_str.operation = "MULTIPLY"
    m_str.inputs[1].default_value = 18.0
    nt.links.new(nose_m.outputs["Result"], m1.inputs[0]); nt.links.new(crack.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0]); nt.links.new(v_stress.outputs[0], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], m_str.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.36, 0.012, 1.0)
    nt.links.new(m_str.outputs["Value"], bsdf.inputs["Emission Strength"])
    _keyframe_val(nt, "Nose_Stress_Veins", [(1, 0.0), (650, 0.0), (760, 1.05), (910, 1.45), (995, 1.75), (997, 0.0), (C.TOTAL_FRAMES, 0.0)])
    return mat


def _new_mat_shadow(name: str, local_root: Any) -> tuple[Any, Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, lp, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    return mat, nt, out, lp, tc


def _wire_shadow_bypass(nt: Any, lp: Any, shader_out: Any, tr_bsdf: Any, out_node: Any) -> None:
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_out, mx.inputs[1]); nt.links.new(tr_bsdf, mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out_node.inputs["Surface"])


def _build_tir_proof_pet(
    name: str, local_root: Any, *, is_window: bool = False, torn_stress: bool = False,
    window_keys: list[tuple[int, float]] | None = None,
) -> Any:
    """TIR-proof PET plastic. `is_window=True` ONLY opens front belly window (shoulders/necks stay 100% solid!)."""
    mat, nt, out, lp, tc = _new_mat_shadow(name, local_root)
    noise, bump = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = (44.0 if torn_stress else 34.0), 5.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = (0.075 if torn_stress else 0.022), 0.0005
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"]); nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tr, gl = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy")
    tr.inputs["Color"].default_value = (0.988, 0.997, 1.0, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.95, 0.985, 1.0, 1.0), (0.095 if torn_stress else 0.036)
    nt.links.new(bump.outputs["Normal"], gl.inputs["Normal"])
    fres, mr = nt.nodes.new("ShaderNodeFresnel"), nt.nodes.new("ShaderNodeMapRange")
    fres.inputs["IOR"].default_value, mr.clamp = 1.50, True
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = (0.14 if torn_stress else 0.055), (0.68 if torn_stress else 0.54)
    nt.links.new(bump.outputs["Normal"], fres.inputs["Normal"]); nt.links.new(fres.outputs["Fac"], mr.inputs["Value"])
    fac_sock = mr.outputs["Result"]
    if is_window:
        v_cut, inv, mul = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        v_cut.name = v_cut.label = "Cutaway_Fac"
        inv.operation, inv.inputs[1].default_value, inv.inputs[2].default_value = "MULTIPLY_ADD", (-0.98 if window_keys else -0.95), 1.0
        mul.operation = "MULTIPLY"
        nt.links.new(v_cut.outputs[0], inv.inputs[0]); nt.links.new(fac_sock, mul.inputs[0]); nt.links.new(inv.outputs["Value"], mul.inputs[1])
        fac_sock = mul.outputs["Value"]
    mx_pet = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mx_pet.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_pet.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx_pet.inputs[2])
    cur = mx_pet.outputs["Shader"]
    if is_window:
        geom, mx_bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(cur, mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2])
        cur = mx_bf.outputs["Shader"]
        _keyframe_val(nt, "Cutaway_Fac", window_keys or [(1, 0.0), (618, 0.0), (634, 1.0), (1140, 1.0), (1158, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _wire_shadow_bypass(nt, lp, cur, tr.outputs["BSDF"], out)
    return mat


def _build_crystal_water(
    name: str, local_root: Any, is_cutaway: bool = False,
    clear_keys: list[tuple[int, float]] | None = None, vol_keys: list[tuple[int, float]] | None = None,
) -> Any:
    """Crystal-clear sunlit water (IOR=1.333, Transmission=0.96, crisp sky-aqua tint — zero muddy tan jars!)."""
    mat, nt, out, lp, tc = _new_mat_shadow(name, local_root)
    noise, bump = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 22.0, 3.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.014, 0.0005
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"]); nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.84, 0.968, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = 0.012, 1.333
    bsdf.inputs["Transmission Weight"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.96, 0.65
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    tr_sh = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_sh.inputs["Color"].default_value = (0.92, 0.985, 1.0, 1.0) if clear_keys else (0.88, 0.975, 1.0, 1.0)
    surf = bsdf.outputs["BSDF"]
    if is_cutaway:
        v_cut, mx_c = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMixShader")
        v_cut.name = v_cut.label = "Water_Clear"
        nt.links.new(v_cut.outputs[0], mx_c.inputs["Fac"]); nt.links.new(surf, mx_c.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mx_c.inputs[2])
        surf = mx_c.outputs["Shader"]
        _keyframe_val(nt, "Water_Clear", clear_keys or [(1, 0.0), (618, 0.0), (634, 0.48), (1140, 0.48), (1158, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _wire_shadow_bypass(nt, lp, surf, tr_sh.outputs["BSDF"], out)
    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.inputs["Color"].default_value, v_abs.inputs["Density"].default_value = (0.55, 0.91, 1.0, 1.0), 1.35
    if vol_keys:
        v_den = nt.nodes.new("ShaderNodeValue")
        v_den.name = v_den.label = "Water_VolDensity"
        nt.links.new(v_den.outputs[0], v_abs.inputs["Density"])
        _keyframe_val(nt, "Water_VolDensity", vol_keys)
    nt.links.new(v_abs.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_feathered_wet_mat(
    name: str, local_root: Any, albedo: tuple[float, float, float, float], rough: float, peak_alpha: float,
) -> Any:
    """Organic feathered wet-sand / wet-wood splatter with ZERO hard perimeter cutout (alpha -> 0 at boundary!)."""
    mat, nt, out, lp, tc = _new_mat_shadow(name, local_root)
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation, sub.inputs[1].default_value = "SUBTRACT", (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs["Generated"], sub.inputs[0])
    sep, comb, r_len = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ"), nt.nodes.new("ShaderNodeVectorMath")
    r_len.operation = "LENGTH"
    nt.links.new(sub.outputs["Vector"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], comb.inputs["X"]); nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], r_len.inputs[0])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Roughness"].default_value = 7.5, 6.0, 0.65
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    n_off, r_pert = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    n_off.operation, n_off.inputs[1].default_value, n_off.inputs[2].default_value = "MULTIPLY_ADD", 0.24, -0.10
    r_pert.operation = "ADD"
    nt.links.new(noise.outputs["Fac"], n_off.inputs[0]); nt.links.new(r_len.outputs["Value"], r_pert.inputs[0]); nt.links.new(n_off.outputs["Value"], r_pert.inputs[1])
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type, fade.clamp = "SMOOTHSTEP", True
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 0.20, 0.47
    fade.inputs["To Min"].default_value, fade.inputs["To Max"].default_value = peak_alpha, 0.0
    nt.links.new(r_pert.outputs["Value"], fade.inputs["Value"])
    bsdf, tr = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = albedo, rough, 1.333
    bsdf.inputs["Specular IOR Level"].default_value, bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.85, 0.95, 0.035
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fade.outputs["Result"], mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _wire_shadow_bypass(nt, lp, mx.outputs["Shader"], tr.outputs["BSDF"], out)
    return mat


def _build_hero_9mm_copper_petal(local_root: Any) -> Any:
    """Deep warm high-contrast metallic copper petals (0.92, 0.36, 0.10, Rough 0.14) with dark bronze underside crevices."""
    mat = bpy.data.materials.new("Mat_Bullet_9mm_HeroPetal")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, ao, geom = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeNewGeometry")
    if local_root is not None:
        tc.object = local_root
    ao.inputs["Distance"].default_value, ao.inputs["Color"].default_value = 0.018, (0.92, 0.36, 0.10, 1.0)
    mx_crev, mr_ao = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMapRange")
    mx_crev.data_type, mr_ao.clamp = "RGBA", True
    mx_crev.inputs[6].default_value, mx_crev.inputs[7].default_value = (0.28, 0.085, 0.020, 1.0), (0.92, 0.36, 0.10, 1.0)
    mr_ao.inputs["From Min"].default_value, mr_ao.inputs["From Max"].default_value = 0.25, 0.88
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"]); nt.links.new(mr_ao.outputs["Result"], mx_crev.inputs[0])
    mx_bf = nt.nodes.new("ShaderNodeMix")
    mx_bf.data_type, mx_bf.inputs[7].default_value = "RGBA", (0.36, 0.11, 0.025, 1.0)
    nt.links.new(geom.outputs["Backfacing"], mx_bf.inputs[0]); nt.links.new(mx_crev.outputs[2], mx_bf.inputs[6])
    nt.links.new(mx_bf.outputs[2], bsdf.inputs["Base Color"])
    ns, bmp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 64.0, 5.0
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.14, 0.0004
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Anisotropic"].default_value = 0.98, 0.14, 0.50
    bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.35, 0.04
    return mat


def build_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    m_dirt, m_berm = _fetch("ph", C.ASSET_IDS["pbr_dirt"]), _fetch("ph", C.ASSET_IDS["pbr_berm"])
    m_wood, m_plate = _fetch("ph", C.ASSET_IDS["pbr_timber"]), _fetch("ph", C.ASSET_IDS["pbr_steel_plate"])
    m_cop, m_dark = _fetch("acg", C.ASSET_IDS["pbr_copper"]), _fetch("acg", C.ASSET_IDS["pbr_dark_steel"])
    m_silv, m_plas = _fetch("acg", C.ASSET_IDS["pbr_silver"]), _fetch("acg", C.ASSET_IDS["pbr_plastic"])

    copper_556 = _pbr(
        "Mat_Bullet_556_Copper", m_cop, (0.98, 0.56, 0.26, 1.0), scale=14.0, metallic=0.98,
        norm=0.34, tint=(1.00, 0.62, 0.30, 1.0), coord=local_roots["bullet_556"], aniso=0.55, rough_band=(0.18, 0.24),
    )
    _inject_556_nose_stress_veins(copper_556, local_roots["bullet_556"])
    copper_9mm_petal = _build_hero_9mm_copper_petal(local_roots["bullet_9mm"])
    lead_9mm_face = _pbr(
        "Mat_Bullet_9mm_HeroLeadFace", m_silv, (0.76, 0.80, 0.85, 1.0), scale=20.0, metallic=0.96,
        norm=0.18, tint=(0.76, 0.80, 0.85, 1.0), coord=local_roots["bullet_9mm"], coat=0.45, aniso=0.25, rough_band=(0.10, 0.14),
    )
    bot_win_keys = [(1, 0.0), (910, 0.0), (932, 0.98), (C.TOTAL_FRAMES, 0.98)]
    bot_wat_keys = [(1, 0.0), (910, 0.0), (932, 0.86), (C.TOTAL_FRAMES, 0.86)]
    bot_vol_keys = [(1, 1.35), (910, 1.35), (932, 0.42), (C.TOTAL_FRAMES, 0.42)]

    mats: dict[str, Any] = {
        "desert_ground": _pbr("Mat_Desert_DirtFloor", m_dirt, (0.48, 0.37, 0.25, 1.0), scale=0.42, rough=1.08, norm=0.95, tint=(0.94, 0.87, 0.76, 1.0), coord=local_roots["stage"]),
        "desert_berm": _pbr("Mat_Desert_BermRock", m_berm, (0.44, 0.33, 0.23, 1.0), scale=0.34, rough=1.12, norm=0.95, tint=(0.90, 0.78, 0.64, 1.0), coord=local_roots["stage"]),
        "desert_boulder": _pbr("Mat_Desert_Boulder", m_berm, (0.42, 0.31, 0.22, 1.0), scale=0.72, rough=1.15, norm=1.15, tint=(0.82, 0.69, 0.56, 1.0), coord=local_roots["stage"]),
        "bench_timber": _pbr("Mat_RangeBench_Timber", m_wood, (0.34, 0.24, 0.15, 1.0), scale=1.00, rough=1.05, norm=0.82, tint=(0.84, 0.74, 0.62, 1.0), box_proj=False),
        "rack_steel": _pbr("Mat_RangeRack_DarkSteel", m_dark, (0.14, 0.15, 0.17, 1.0), scale=2.60, metallic=0.90, rough=0.88, norm=0.65, tint=(0.30, 0.32, 0.35, 1.0), coord=local_roots["rack"], aniso=0.35),
        "steel_plate": _pbr("Mat_RangeRack_Brackets", m_plate, (0.22, 0.24, 0.27, 1.0), scale=2.20, metallic=0.88, rough=0.86, norm=0.60, tint=(0.56, 0.58, 0.61, 1.0), coord=local_roots["rack"]),
        "brand_silver": _pbr("Mat_Brand_BrushedSilver", m_silv, (0.72, 0.74, 0.76, 1.0), scale=4.50, metallic=0.78, rough=1.15, norm=0.30, tint=(0.76, 0.78, 0.80, 1.0), coord=local_roots["rack"], aniso=0.40),
        "copper_556": copper_556,
        "copper_9mm": _pbr("Mat_Bullet_9mm_Copper", m_cop, (0.90, 0.50, 0.22, 1.0), scale=14.0, metallic=0.97, norm=0.34, tint=(0.94, 0.54, 0.25, 1.0), coord=local_roots["bullet_9mm"], aniso=0.52, rough_band=(0.20, 0.26)),
        "copper_9mm_petal": copper_9mm_petal,
        "lead_9mm_face": lead_9mm_face,
        "copper_shard": _pbr("Mat_Frag_GleamingCopper", m_cop, (1.00, 0.64, 0.32, 1.0), scale=16.0, metallic=0.98, norm=0.30, tint=(1.00, 0.66, 0.34, 1.0), coord=local_roots["vfx"], coat=0.25, aniso=0.50, rough_band=(0.15, 0.21)),
        "lead_core": _pbr("Mat_Fragment_ShearedLead", m_silv, (0.88, 0.90, 0.95, 1.0), scale=18.0, metallic=0.95, norm=0.36, tint=(0.92, 0.94, 0.98, 1.0), coord=local_roots["vfx"], coat=0.20, aniso=0.30, rough_band=(0.19, 0.27)),
        "cap_blue": _pbr("Mat_JugCap_RifleBlue", m_plas, (0.04, 0.22, 0.78, 1.0), scale=9.0, rough=0.70, norm=0.32, tint=(0.06, 0.26, 0.86, 1.0), coord=local_roots["jugs"], coat=0.25),
        "cap_red": _pbr("Mat_JugCap_PistolRed", m_plas, (0.76, 0.07, 0.05, 1.0), scale=9.0, rough=0.70, norm=0.32, tint=(0.82, 0.08, 0.06, 1.0), coord=local_roots["jugs"], coat=0.25),
        "pet_jug": _build_tir_proof_pet("Mat_PET_WaterJug", local_roots["jugs"], is_window=False),
        "pet_jug_window": _build_tir_proof_pet("Mat_PET_CutawayWindow", local_roots["jugs"], is_window=True),
        "pet_bot_hero_window": _build_tir_proof_pet("Mat_PET_BotHeroWindow", local_roots["jugs"], is_window=True, window_keys=bot_win_keys),
        "pet_torn": _build_tir_proof_pet("Mat_PET_TornPetals", local_roots["jugs"], torn_stress=True),
        "jug_water": _build_crystal_water("Mat_Crystal_Water", local_roots["jugs"], is_cutaway=False),
        "jug_water_cutaway": _build_crystal_water("Mat_Crystal_Water_Cutaway", local_roots["jugs"], is_cutaway=True),
        "water_bot_hero_clear": _build_crystal_water("Mat_Crystal_Water_BotHero", local_roots["jugs"], is_cutaway=True, clear_keys=bot_wat_keys, vol_keys=bot_vol_keys),
        "wet_puddle": _build_feathered_wet_mat("Mat_Wet_SandSplatter", local_roots["stage"], (0.11, 0.076, 0.048, 1.0), rough=0.17, peak_alpha=0.82),
        "wet_wood": _build_feathered_wet_mat("Mat_Wet_TimberGloss", local_roots["rack"], (0.068, 0.044, 0.028, 1.0), rough=0.15, peak_alpha=0.74),
    }
    mats.update(waterjugs_mat_vfx.build_vfx_materials(local_roots))
    return mats
