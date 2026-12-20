"""collide_materials.py — Day-1 Cinema 2K PBR Metals, Rifled Copper FMJ, Oxidized Lead & Matte Branding (<= 260 lines)."""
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
import collide_contract as C  # noqa: E402
import collide_mat_vfx as MV  # noqa: E402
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


def obj_coord(nt: Any, root_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> tuple[Any, Any]:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"], mp


def keyframe_val(val_node: Any, mat: Any, samples: list[tuple[int, float]]) -> None:
    sock = val_node.outputs[0]
    for f, v in samples:
        sock.default_value = float(v)
        sock.keyframe_insert("default_value", frame=int(f))
    ad = getattr(mat.node_tree, "animation_data", None)
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _pbr(
    name: str, asset_id: str, scale: float, tint: tuple[float, float, float, float],
    metal: float | None = None, rough_mult: float = 1.0, bump: float = 0.35, aniso: float = 0.0, coord_obj: Any = None,
) -> Any:
    try:
        maps = cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG")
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
        print(f"[collide_materials] Fallback for {name} ({asset_id}): {exc}", flush=True)
        mat, _, _, _ = new_mat(name, tint, metal or 0.0, 0.45)
        return mat


def _build_rifled_copper_mat(name: str, root_obj: Any, heat_cool: bool = False) -> Any:
    """Warm lustrous gilding-metal copper FMJ jacket with real rifling land-and-groove micro-scoring."""
    mat = _pbr(
        name, C.ASSET_IDS["pbr_copper"], scale=9.0, tint=(0.94, 0.50, 0.25, 1.0),
        metal=0.97, rough_mult=0.62, bump=0.26, aniso=0.52, coord_obj=root_obj,
    )
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return mat
    # Local-space rifling engraving bands along bullet circumference (subtle metallic glint!)
    vec, _ = obj_coord(nt, root_obj, (18.0, 58.0, 58.0))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
    wv.inputs["Scale"].default_value = 3.2
    wv.inputs["Distortion"].default_value = 0.65
    wv.inputs["Detail"].default_value = 2.0
    nt.links.new(vec, wv.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.22, 0.00045
    nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    if heat_cool:
        # Subtle cooling molten-amber thermal rim on deformed copper collar fading cleanly to dark metal
        v_h = nt.nodes.new("ShaderNodeValue")
        v_h.name = "ThermalRim"
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.28
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, 2.4
        nt.links.new(lw.outputs["Facing"], pw.inputs[0])
        ml = nt.nodes.new("ShaderNodeMath")
        ml.operation = "MULTIPLY"
        nt.links.new(pw.outputs["Value"], ml.inputs[0])
        nt.links.new(v_h.outputs[0], ml.inputs[1])
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.34, 0.012, 1.0)
        nt.links.new(ml.outputs["Value"], bsdf.inputs["Emission Strength"])
        keyframe_val(v_h, mat, [
            (1, 0.0), (C.EV["impact_slam"], 0.0), (C.EV["impact_slam"] + 24, 1.35),
            (C.EV["cutaway_close_end"], 0.95), (C.EV["drop_release"], 0.55),
            (C.EV["tray_impact"], 0.14), (C.EV["tray_settle"], 0.02), (C.TOTAL_FRAMES, 0.0),
        ])
    return mat


def _build_oxidized_lead_mat(name: str, root_obj: Any, heat_cool: bool = False) -> Any:
    """True metallic pewter-lead PBR: M=0.88-0.96, neutral gunmetal pits to bright sheared silvery ridges, radial streaks."""
    mat, nt, bsdf, _ = new_mat(name, (0.11, 0.11, 0.115, 1.0), metal=0.92, rough=0.30)
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.48
    vec, _ = obj_coord(nt, root_obj, (42.0, 42.0, 42.0))
    vec_flow, _ = obj_coord(nt, root_obj, (8.0, 82.0, 82.0))

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 12.0, 10.0, 0.68
    nt.links.new(vec, ns.inputs["Vector"])

    ns_flow = nt.nodes.new("ShaderNodeTexNoise")
    ns_flow.inputs["Scale"].default_value, ns_flow.inputs["Detail"].default_value, ns_flow.inputs["Distortion"].default_value = 9.5, 8.0, 2.2
    nt.links.new(vec_flow, ns_flow.inputs["Vector"])

    vor_c = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_c.inputs["Scale"].default_value = 34.0
    nt.links.new(vec, vor_c.inputs["Vector"])
    vor_f = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_f.inputs["Scale"].default_value = 108.0
    nt.links.new(vec, vor_f.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 12, 0.015

    # Combine radial extrusion flow + noise into sharp sheared-ridge mask (ZERO blue clay!)
    ridge_f = nt.nodes.new("ShaderNodeMath")
    ridge_f.operation, ridge_f.use_clamp = "MULTIPLY_ADD", True
    ridge_f.inputs[1].default_value = 0.58
    nt.links.new(ns_flow.outputs["Fac"], ridge_f.inputs[0])
    nt.links.new(ns.outputs["Fac"], ridge_f.inputs[2])
    ridge_m = nt.nodes.new("ShaderNodeMapRange")
    ridge_m.interpolation_type, ridge_m.clamp = "SMOOTHSTEP", True
    ridge_m.inputs["From Min"].default_value, ridge_m.inputs["From Max"].default_value = 0.42, 0.92
    nt.links.new(ridge_f.outputs["Value"], ridge_m.inputs["Value"])

    # Neutral dark gunmetal-pewter oxidized pits -> bright sheared silvery-lead ridges (ZERO blue tint!)
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.045, 0.045, 0.048, 1.0)
    col.inputs[7].default_value = (0.240, 0.240, 0.250, 1.0)
    nt.links.new(ridge_m.outputs["Result"], col.inputs[0])

    col_ao = nt.nodes.new("ShaderNodeMix")
    col_ao.data_type, col_ao.blend_type = "RGBA", "MULTIPLY"
    col_ao.inputs[0].default_value = 0.68
    nt.links.new(col.outputs[2], col_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], col_ao.inputs[7])
    nt.links.new(col_ao.outputs[2], bsdf.inputs["Base Color"])

    # Real metallic pewter-lead: oxidized pits M=0.88, R=0.48 -> sheared high-strain ridges M=0.96, R=0.19
    rmp_m = nt.nodes.new("ShaderNodeMapRange")
    rmp_m.clamp = True
    rmp_m.inputs["To Min"].default_value, rmp_m.inputs["To Max"].default_value = 0.88, 0.96
    nt.links.new(ridge_m.outputs["Result"], rmp_m.inputs["Value"])
    nt.links.new(rmp_m.outputs["Result"], bsdf.inputs["Metallic"])

    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.clamp = True
    rmp_r.inputs["To Min"].default_value, rmp_r.inputs["To Max"].default_value = 0.48, 0.19
    nt.links.new(ridge_m.outputs["Result"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Crisp irregular hammered dings + directional plastic-extrusion flow streaks
    b_mix = nt.nodes.new("ShaderNodeMath")
    b_mix.operation, b_mix.inputs[1].default_value = "MULTIPLY_ADD", 0.52
    nt.links.new(vor_c.outputs["Distance"], b_mix.inputs[0])
    nt.links.new(ns_flow.outputs["Fac"], b_mix.inputs[2])
    b_tot = nt.nodes.new("ShaderNodeMath")
    b_tot.operation, b_tot.inputs[1].default_value = "MULTIPLY_ADD", 0.24
    nt.links.new(vor_f.outputs["Distance"], b_tot.inputs[0])
    nt.links.new(b_mix.outputs["Value"], b_tot.inputs[2])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.58, 0.00075
    nt.links.new(b_tot.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    if heat_cool:
        v_h = nt.nodes.new("ShaderNodeValue")
        v_h.name = "LeadCooling"
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.28
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, 3.2
        nt.links.new(lw.outputs["Facing"], pw.inputs[0])
        ml = nt.nodes.new("ShaderNodeMath")
        ml.operation = "MULTIPLY"
        nt.links.new(pw.outputs["Value"], ml.inputs[0])
        nt.links.new(v_h.outputs[0], ml.inputs[1])
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.30, 0.008, 1.0)
        nt.links.new(ml.outputs["Value"], bsdf.inputs["Emission Strength"])
        keyframe_val(v_h, mat, [
            (1, 0.0), (C.EV["weld_lock"], 0.48), (C.EV["cutaway_close_end"], 0.26),
            (C.EV["drop_release"], 0.08), (C.EV["tray_impact"], 0.0), (C.TOTAL_FRAMES, 0.0),
        ])
    return mat


def _build_scorched_lead_base_mat(name: str, root_obj: Any) -> Any:
    """Uniformly rough matte dark charcoal-pewter cast lead base with gritty carbon-fouling patches (ZERO eyeball!)."""
    mat, nt, bsdf, _ = new_mat(name, (0.042, 0.043, 0.046, 1.0), metal=0.72, rough=0.74)
    vec, _ = obj_coord(nt, root_obj, (1.0, 1.0, 1.0))

    # Irregular multi-scale carbon-fouling patches (ZERO concentric radial dot gradient!)
    ns_foul = nt.nodes.new("ShaderNodeTexNoise")
    ns_foul.inputs["Scale"].default_value, ns_foul.inputs["Detail"].default_value = 48.0, 8.0
    ns_foul.inputs["Roughness"].default_value, ns_foul.inputs["Distortion"].default_value = 0.68, 1.2
    nt.links.new(vec, ns_foul.inputs["Vector"])

    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs[6].default_value = (0.035, 0.035, 0.038, 1.0)  # Dark carbon-fouled charcoal-pewter
    col.inputs[7].default_value = (0.055, 0.055, 0.058, 1.0)  # Matte dark cast pewter-lead
    nt.links.new(ns_foul.outputs["Fac"], col.inputs[0])
    nt.links.new(col.outputs[2], bsdf.inputs["Base Color"])

    rmp_r = nt.nodes.new("ShaderNodeMapRange")
    rmp_r.clamp = True
    rmp_r.inputs["To Min"].default_value, rmp_r.inputs["To Max"].default_value = 0.82, 0.65
    nt.links.new(ns_foul.outputs["Fac"], rmp_r.inputs["Value"])
    nt.links.new(rmp_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Coarse cast-lead micro-pitting bump
    ns_pit = nt.nodes.new("ShaderNodeTexNoise")
    ns_pit.inputs["Scale"].default_value, ns_pit.inputs["Detail"].default_value = 260.0, 9.0
    nt.links.new(vec, ns_pit.inputs["Vector"])
    vor_pit = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_pit.inputs["Scale"].default_value = 180.0
    nt.links.new(vec, vor_pit.inputs["Vector"])
    pmix = nt.nodes.new("ShaderNodeMath")
    pmix.operation, pmix.inputs[1].default_value = "MULTIPLY_ADD", 0.45
    nt.links.new(vor_pit.outputs["Distance"], pmix.inputs[0])
    nt.links.new(ns_pit.outputs["Fac"], pmix.inputs[2])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.56, 0.00055
    nt.links.new(pmix.outputs["Value"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_materials(roots: dict[str, Any]) -> dict[str, Any]:
    """Build complete cinema material suite for S3-04 high-speed ballistics chronography bay."""
    env_root, crush_root, lump_root = roots["env"], roots["crush"], roots["lump"]

    copper_fmj = _build_rifled_copper_mat("Mat_BC_Copper_FMJ", roots["bullet_l"], heat_cool=False)
    lead_core = _build_oxidized_lead_mat("Mat_BC_Lead_Core", crush_root, heat_cool=False)
    lead_base = _build_scorched_lead_base_mat("Mat_BC_Lead_Base", crush_root)
    fused_copper = _build_rifled_copper_mat("Mat_BC_Fused_Copper", lump_root, heat_cool=True)
    fused_lead = _build_oxidized_lead_mat("Mat_BC_Fused_Lead", lump_root, heat_cool=True)
    fused_lead_base = _build_scorched_lead_base_mat("Mat_BC_Fused_Lead_Base", lump_root)

    steel_tray = _pbr(
        "Mat_BC_Steel_Tray", C.ASSET_IDS["pbr_steel_tray"], scale=6.5, tint=(0.28, 0.31, 0.36, 1.0),
        metal=0.96, rough_mult=0.58, bump=0.26, aniso=0.68, coord_obj=env_root,
    )
    # Fine directional X brushed-steel micro-grain catching the grazing finale rim highlight
    st_nt = steel_tray.node_tree
    st_bsdf = next((n for n in st_nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if st_bsdf is not None:
        st_v, _ = obj_coord(st_nt, env_root, (6.0, 140.0, 40.0))
        st_n = st_nt.nodes.new("ShaderNodeTexNoise")
        st_n.inputs["Scale"].default_value, st_n.inputs["Detail"].default_value = 18.0, 6.0
        st_nt.links.new(st_v, st_n.inputs["Vector"])
        st_b = st_nt.nodes.new("ShaderNodeBump")
        st_b.inputs["Strength"].default_value, st_b.inputs["Distance"].default_value = 0.16, 0.0003
        st_nt.links.new(st_n.outputs["Fac"], st_b.inputs["Height"])
        if st_bsdf.inputs["Normal"].is_linked:
            st_nt.links.new(st_bsdf.inputs["Normal"].links[0].from_socket, st_b.inputs["Normal"])
        st_nt.links.new(st_b.outputs["Normal"], st_bsdf.inputs["Normal"])

    anodized_rail = _pbr(
        "Mat_BC_Anodized_Rail", C.ASSET_IDS["pbr_anodized_rail"], scale=6.0, tint=(0.10, 0.13, 0.18, 1.0),
        metal=0.84, rough_mult=1.10, bump=0.18, aniso=0.32, coord_obj=env_root,
    )
    barrel_blued = _pbr(
        "Mat_BC_Barrel_Blued", C.ASSET_IDS["pbr_steel_tray"], scale=8.0, tint=(0.10, 0.13, 0.19, 1.0),
        metal=0.96, rough_mult=0.52, bump=0.20, aniso=0.54, coord_obj=env_root,
    )
    tunnel_wall = _pbr(
        "Mat_BC_Tunnel_Wall", C.ASSET_IDS["pbr_tunnel_wall"], scale=1.4, tint=(0.044, 0.064, 0.098, 1.0),
        metal=0.0, rough_mult=1.25, bump=0.32, coord_obj=env_root,
    )
    brand_silver, _, b_bsdf, _ = new_mat("Mat_BC_Brand_Silver", (0.76, 0.79, 0.83, 1.0), metal=0.72, rough=0.46)
    b_bsdf.inputs["Emission Strength"].default_value = 0.0  # Strictly matte laser-etched, ZERO glow!

    chrome_bolt, _, _, _ = new_mat("Mat_BC_Chrome_Bolt", (0.74, 0.77, 0.81, 1.0), metal=0.98, rough=0.20)
    bore_black, _, _, _ = new_mat("Mat_BC_Bore_Black", (0.015, 0.018, 0.024, 1.0), metal=0.55, rough=0.72)
    scale_tick, _, _, _ = new_mat("Mat_BC_Scale_Tick", (0.52, 0.56, 0.62, 1.0), metal=0.55, rough=0.50)

    chrono_gate_glow, _, cg_bsdf, _ = new_mat("Mat_BC_Chrono_Gate_Glow", (0.14, 0.36, 0.62, 1.0), metal=0.0, rough=0.35)
    cg_bsdf.inputs["Emission Color"].default_value = (0.14, 0.36, 0.62, 1.0)
    cg_bsdf.inputs["Emission Strength"].default_value = 0.22

    mats: dict[str, Any] = {
        "copper_fmj": copper_fmj, "lead_core": lead_core, "lead_base": lead_base,
        "fused_copper": fused_copper, "fused_lead": fused_lead, "fused_lead_base": fused_lead_base,
        "steel_tray": steel_tray, "anodized_rail": anodized_rail, "barrel_blued": barrel_blued,
        "bore_black": bore_black, "tunnel_wall": tunnel_wall, "brand_silver": brand_silver,
        "chrome_bolt": chrome_bolt, "scale_tick": scale_tick, "chrono_gate_glow": chrono_gate_glow,
    }
    mats.update(MV.build_vfx_materials(roots, copper_fmj, lead_core, lead_base, crush_root))
    return mats
