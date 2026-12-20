"""gastank_materials.py — Day-1 Cinema 2K PBR, Stamped Gunmetal Steel, Cold-Bullet Rim & Ballistic VFX Shaders (<= 240 lines)."""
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

import cc0_assets as cc0  # noqa: E402
import gastank_contract as C  # noqa: E402
import gastank_mat_ballistic as MB  # noqa: E402
import gastank_mat_vfx as MV  # noqa: E402
import studio_animation as SA  # noqa: E402


def new_mat(
    name: str, rgba: tuple[float, float, float, float] | None = None, metal: float = 0.0, rough: float = 0.5,
) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if rgba is not None:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def obj_coord(
    nt: Any, root_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> tuple[Any, Any]:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"], mp


def add_shadow_bypass(nt: Any, out: Any, surface_sock: Any) -> Any:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so liquid, vapor, wake & puddle pass sunlight cleanly."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surface_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    return mx


def keyframe_val(val_node: Any, mat: Any, samples: list[tuple[int, float]]) -> None:
    out_sock = val_node.outputs[0]
    for f, v in samples:
        out_sock.default_value = float(v)
        out_sock.keyframe_insert("default_value", frame=int(f))
    ad = getattr(mat.node_tree, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _pbr(
    name: str, src: str, asset_id: str, scale: float, tint: tuple[float, float, float, float],
    metal: float | None = None, rough_mult: float = 1.0, bump: float = 0.35, aniso: float = 0.0, coord_obj: Any = None,
) -> Any:
    try:
        maps = cc0.fetch_polyhaven_pbr(asset_id, res="2k") if src == "ph" else cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG")
        mat = cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=bump, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj,
        )
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if metal is not None:
                bsdf.inputs["Metallic"].default_value = metal
            if aniso > 0.0 and "Anisotropic" in bsdf.inputs:
                bsdf.inputs["Anisotropic"].default_value = aniso
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[gastank_materials] Fallback for {name} ({asset_id}): {exc}", flush=True)
        mat, _, _, _ = new_mat(name, tint, metal or 0.0, 0.5)
        return mat


def _build_tank_front_cutaway_mat(base_steel_mat: Any) -> Any:
    """Clone stamped tank steel/strap with animated alpha dissolve & shadow bypass for CNC cutaway open/close."""
    mat = base_steel_mat.copy()
    mat.name = f"{base_steel_mat.name}_FrontCut"
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    surf_sock = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    v_open = nt.nodes.new("ShaderNodeValue")
    v_open.name = "CutawayOpen"
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(v_open.outputs[0], mx.inputs["Fac"])
    nt.links.new(surf_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    m_sh = nt.nodes.new("ShaderNodeMath")
    m_sh.operation, m_sh.use_clamp = "MULTIPLY", True
    nt.links.new(lp.outputs["Is Shadow Ray"], m_sh.inputs[0])
    nt.links.new(v_open.outputs[0], m_sh.inputs[1])
    mx2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_sh.outputs["Value"], mx2.inputs["Fac"])
    nt.links.new(mx.outputs["Shader"], mx2.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"])

    keyframe_val(v_open, mat, [
        (1, 0.0), (C.EV["cutaway_open_start"], 0.0), (C.EV["cutaway_open_end"], 1.0),
        (C.EV["cutaway_close_start"], 1.0), (C.EV["cutaway_close_end"], 0.0), (C.TOTAL_FRAMES, 0.0),
    ])
    return mat


def _add_galv_grime_breakup(mat: Any, tank_root: Any, grime_str: float = 0.24) -> None:
    """Add subtle noise-masked AO weld-seam grime & stamped galvanized grain breakup without crushing albedo."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
        return
    src_sock = bsdf.inputs["Base Color"].links[0].from_socket
    nt.links.remove(bsdf.inputs["Base Color"].links[0])
    vec, _ = obj_coord(nt, tank_root, (7.5, 7.5, 7.5))
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.2, 6.0, 0.62
    nt.links.new(vec, ns.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.045
    inv_ao = nt.nodes.new("ShaderNodeMath")
    inv_ao.operation, inv_ao.use_clamp, inv_ao.inputs[0].default_value = "SUBTRACT", True, 1.0
    nt.links.new(ao.outputs["AO"], inv_ao.inputs[1])
    msk = nt.nodes.new("ShaderNodeMath")
    msk.operation, msk.use_clamp = "MULTIPLY", True
    nt.links.new(inv_ao.outputs["Value"], msk.inputs[0])
    nt.links.new(ns.outputs["Fac"], msk.inputs[1])
    g_fac = nt.nodes.new("ShaderNodeMath")
    g_fac.operation, g_fac.use_clamp, g_fac.inputs[1].default_value = "MULTIPLY", True, grime_str
    nt.links.new(msk.outputs["Value"], g_fac.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[7].default_value = (0.38, 0.36, 0.34, 1.0)
    nt.links.new(g_fac.outputs["Value"], mx.inputs[0])
    nt.links.new(src_sock, mx.inputs[6])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])


def _add_cold_bullet_rim(mat: Any, peak_str: float = 2.2) -> None:
    """Crisp cool silver-cyan diegetic Fresnel rim accent during Beat 2B glide ('cold metal / no spark')."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.55, 0.05
    lw, cl = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMapRange")
    lw.inputs["Blend"].default_value, cl.clamp = 0.46, True
    nt.links.new(lw.outputs["Facing"], cl.inputs["Value"])
    pw, mul = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    pw.operation, pw.use_clamp, pw.inputs[1].default_value, mul.operation = "POWER", True, 2.0, "MULTIPLY"
    v_rim = nt.nodes.new("ShaderNodeValue")
    v_rim.name = "ColdBulletRim"
    nt.links.new(cl.outputs["Result"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    nt.links.new(v_rim.outputs[0], mul.inputs[1])
    bsdf.inputs["Emission Color"].default_value = (0.55, 0.90, 1.0, 1.0)
    nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    keyframe_val(v_rim, mat, [(1, 0.0), (616, 0.0), (636, peak_str), (748, peak_str), (764, 0.0), (C.TOTAL_FRAMES, 0.0)])


def _build_woven_sock_mat(tank_root: Any) -> Any:
    """Textured woven nylon mesh pickup strainer sock (fine crosshatch weave bump, warm amber-stained ivory)."""
    mat, nt, bsdf, _ = new_mat("Mat_GT_Pickup_Sock", (0.76, 0.67, 0.48, 1.0), 0.0, 0.80)
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.38
    vec, _ = obj_coord(nt, tank_root, (180.0, 180.0, 180.0))
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 2.2
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 2.2
    nt.links.new(vec, wx.inputs["Vector"])
    nt.links.new(vec, wy.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MULTIPLY"
    nt.links.new(wx.outputs["Fac"], mx.inputs[0])
    nt.links.new(wy.outputs["Fac"], mx.inputs[1])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.45, 0.0008
    nt.links.new(mx.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_cutaway_sun_control_mat() -> Any:
    """Shadow-ray-only attenuator across open cutaway window: kills harsh static red-orange sun rectangle in Beat 2."""
    mat = bpy.data.materials.new("Mat_GT_Cutaway_SunControl")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    v_tr = nt.nodes.new("ShaderNodeValue")
    v_tr.name = "SunTransmission"
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"):
        nt.links.new(v_tr.outputs[0], comb.inputs[ch])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(comb.outputs["Color"], tr.inputs["Color"])
    nt.links.new(tr.outputs["BSDF"], out.inputs["Surface"])
    # 0408: soft 0.18 golden warmth; 0540: dimmed 0.03 so vapor pops; 0695: calm 0.02 so bullet+cavitation dominate!
    keyframe_val(v_tr, mat, [
        (1, 1.0), (322, 1.0), (366, 0.18), (408, 0.18), (465, 0.10),
        (510, 0.03), (540, 0.03), (620, 0.02), (695, 0.02), (760, 0.05), (800, 1.0), (C.TOTAL_FRAMES, 1.0),
    ])
    return mat


def build_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all Day-1 2K PBR, satin galvanized steel, detailed pump internals, clear petrol & ballistic VFX shaders."""
    tank_root, wake_root = local_roots.get("tank"), local_roots.get("wake")
    concrete_pad = _pbr("Mat_GT_Concrete_Pad", "ph", C.ASSET_IDS["pbr_concrete_pad"], 0.42, (0.88, 0.85, 0.80, 1.0), 0.0, 1.05, 0.55)
    barrier_conc = _pbr("Mat_GT_Barrier_Conc", "acg", C.ASSET_IDS["pbr_barrier"], 0.65, (0.90, 0.88, 0.84, 1.0), 0.0, 1.08, 0.60)
    # Satin-stamped galvanized automotive steel (`Metal009` lin~(0.29,0.30,0.33), Metallic=0.88, Rough=0.29..0.39)
    tank_steel = _pbr("Mat_GT_Tank_Steel", "acg", C.ASSET_IDS["pbr_tank_steel"], 2.2, (0.98, 0.99, 1.03, 1.0), 0.88, 0.72, 0.26, 0.35, tank_root)
    _add_galv_grime_breakup(tank_steel, tank_root, grime_str=0.26)
    # Stamped dark-silver galvanized inner walls (lin~(0.19,0.20,0.22)) + bright galvanized steel baffle (lin~(0.33,0.35,0.38))
    tank_interior = _pbr("Mat_GT_Tank_Interior", "acg", C.ASSET_IDS["pbr_tank_steel"], 2.6, (0.64, 0.66, 0.69, 1.0), 0.86, 0.78, 0.28, 0.40, tank_root)
    _add_galv_grime_breakup(tank_interior, tank_root, grime_str=0.22)
    baffle_steel = _pbr("Mat_GT_Baffle_Steel", "acg", C.ASSET_IDS["pbr_tank_steel"], 2.8, (1.12, 1.14, 1.18, 1.0), 0.89, 0.68, 0.24, 0.38, tank_root)
    tank_strap = _pbr("Mat_GT_Tank_Strap", "acg", C.ASSET_IDS["pbr_cradle_steel"], 2.8, (0.48, 0.50, 0.54, 1.0), 0.90, 0.78, 0.24, 0.32, tank_root)
    cradle_steel = _pbr("Mat_GT_Cradle_Steel", "acg", C.ASSET_IDS["pbr_cradle_steel"], 2.6, (0.30, 0.32, 0.35, 1.0), 0.82, 0.92, 0.26, 0.0, tank_root)
    tank_cut_edge = _pbr("Mat_GT_Tank_CutEdge", "acg", C.ASSET_IDS["pbr_tank_steel"], 3.2, (1.24, 1.26, 1.30, 1.0), 0.95, 0.48, 0.14, 0.20, tank_root)
    rubber_hose = _pbr("Mat_GT_Rubber", "acg", C.ASSET_IDS["pbr_rubber"], 3.2, (0.14, 0.14, 0.15, 1.0), 0.0, 1.06, 0.28)
    bullet_copper = _pbr("Mat_GT_Bullet_Copper", "acg", C.ASSET_IDS["pbr_copper"], 6.0, (0.96, 0.56, 0.26, 1.0), 0.97, 0.56, 0.10, 0.42)
    _add_cold_bullet_rim(bullet_copper, peak_str=2.2)

    pump_steel, _, _, _ = new_mat("Mat_GT_Pump_Steel", (0.72, 0.75, 0.79, 1.0), 0.95, 0.20)
    spring_steel, _, _, _ = new_mat("Mat_GT_Spring_Steel", (0.44, 0.46, 0.50, 1.0), 0.95, 0.22)
    brass_fit, _, _, _ = new_mat("Mat_GT_Brass_Fitting", (0.78, 0.60, 0.24, 1.0), 0.94, 0.20)
    nylon_tube, _, _, _ = new_mat("Mat_GT_Nylon_Corrugated", (0.76, 0.70, 0.56, 1.0), 0.0, 0.44)
    wire_red, _, _, _ = new_mat("Mat_GT_Wire_Red", (0.24, 0.025, 0.022, 1.0), 0.0, 0.50)
    wire_black, _, _, _ = new_mat("Mat_GT_Wire_Black", (0.035, 0.038, 0.042, 1.0), 0.0, 0.38)
    float_poly, _, _, _ = new_mat("Mat_GT_Float_Polymer", (0.10, 0.11, 0.12, 1.0), 0.0, 0.48)
    brand_stencil, _, b_st, _ = new_mat("Mat_GT_Brand_Stencil", (0.84, 0.82, 0.76, 1.0), 0.0, 0.70)
    if "Specular IOR Level" in b_st.inputs:
        b_st.inputs["Specular IOR Level"].default_value = 0.16
    bullet_lead, _, _, _ = new_mat("Mat_GT_Bullet_Lead", (0.18, 0.19, 0.22, 1.0), 0.94, 0.28)
    _add_cold_bullet_rim(bullet_lead, peak_str=1.35)
    hole_dark, _, _, _ = new_mat("Mat_GT_Hole_Dark", (0.012, 0.012, 0.014, 1.0), 0.20, 0.85)
    barrier_stripe, _, _, _ = new_mat("Mat_GT_Barrier_Stripe", (0.68, 0.44, 0.04, 1.0), 0.0, 0.74)
    pickup_sock = _build_woven_sock_mat(tank_root)
    pistol_slide, _, _, _ = new_mat("Mat_GT_Pistol_Slide", (0.045, 0.048, 0.054, 1.0), 0.90, 0.28)

    mach_rim, muzzle_wake = MB.build_mach_rim_and_wake_mats(wake_root)
    vfx_mats = MV.build_vfx_materials(local_roots)
    return {
        "concrete_pad": concrete_pad, "barrier_conc": barrier_conc, "barrier_stripe": barrier_stripe,
        "tank_steel": tank_steel, "tank_strap": tank_strap,
        "tank_front": _build_tank_front_cutaway_mat(tank_steel),
        "tank_strap_front": _build_tank_front_cutaway_mat(tank_strap),
        "cutaway_sun_control": _build_cutaway_sun_control_mat(),
        "tank_cut_edge": tank_cut_edge, "tank_interior": tank_interior, "baffle_steel": baffle_steel,
        "pump_steel": pump_steel, "spring_steel": spring_steel, "nylon_tube": nylon_tube,
        "wire_red": wire_red, "wire_black": wire_black, "float_poly": float_poly,
        "cradle_steel": cradle_steel, "rubber_hose": rubber_hose, "brass_fitting": brass_fit,
        "brand_stencil": brand_stencil, "pickup_sock": pickup_sock, "bullet_copper": bullet_copper,
        "bullet_lead": bullet_lead, "hole_dark": hole_dark, "pistol_slide": pistol_slide,
        "kinetic_spark": MB.build_kinetic_spark_mat(), "mach_rim": mach_rim, "muzzle_wake": muzzle_wake,
        **vfx_mats,
    }
