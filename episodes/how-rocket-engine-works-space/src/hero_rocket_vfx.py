"""hero_rocket_vfx.py — V2.2 Cryo Fluids, Wall-to-Wall Plasma, Mach-Diamond Plume & Beveled Vectors (S2-28, <= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_rocket_vfx_geom as VG
import rocket_contract as C
import studio_animation as SA


def _set_val(mat: Any, node_name: str, value: float, frame: int) -> None:
    if mat is None or not mat.use_nodes:
        return
    nd = mat.node_tree.nodes.get(node_name)
    if nd is not None and nd.type == "VALUE":
        nd.outputs[0].default_value = float(value)
        nd.outputs[0].keyframe_insert("default_value", frame=frame)


def _build_cryo_fluids_and_vapor(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """~82% RP-1/LOX fills with sculpted glossy meniscus, rising LOX bubbles, white rime crystals & offset vapor."""
    fuel_body = VG.build_propellant_with_meniscus("VFX_RP1_Fuel_Body", 2.96, 4.06, 0.855, mats["rp1_fuel_liquid"], col, rkt_root)
    lox_body = VG.build_propellant_with_meniscus("VFX_LOX_Liquid_Body", 0.86, 2.15, 0.855, mats["lox_liquid"], col, rkt_root)
    bubble_root, lox_bubbles = VG.build_lox_boil_bubbles(col, mats, rkt_root)
    SA.keyframe_visibility(lox_bubbles, [(213, 1446)], total_frames=C.TOTAL_FRAMES)

    lox_vapor = VG.open_lathe("VFX_Cryo_Frost_Vapor", [(0.76, 0.988), (1.18, 1.032), (1.72, 1.042), (2.26, 1.012)], 36, mats["cryo_frost_vapor"], col, rkt_root)
    SA.keyframe_visibility(lox_vapor, [(213, 964)], total_frames=C.TOTAL_FRAMES)

    # Pulled cleanly OFF right LOX turbopump face onto upper LOX downcomer & valve zone ONLY (Z=0.14..0.76m)!
    inj_vapor = VG.open_lathe("VFX_Injector_Cryo_Vapor", [(0.14, 0.10), (0.34, 0.14), (0.56, 0.14), (0.76, 0.11)], 28, mats["cryo_frost_vapor"], col, rkt_root)
    inj_vapor.location = Vector((0.78, 0.15, 0.0))
    SA.keyframe_visibility(inj_vapor, [(213, 964)], total_frames=C.TOTAL_FRAMES)

    # Crisp white micro-clustered rime crystals hugging LOX cutaway frost edge & upper LOX downcomer
    cryst_root = bpy.data.objects.new("VFX_CryoCrystals_Root", None)
    cryst_root.rotation_mode = "XYZ"
    VG.link_obj(col, cryst_root, rkt_root)
    bm = bmesh.new()
    for i in range(120):
        ang = i * 2.3999632
        if i < 52:  # Upper LOX downcomer frost rim ONLY (Z=0.18..0.76, clear of right turbopump front face!)
            u = i / 51.0
            z = 0.18 + u * 0.58
            px = 0.78 + 0.08 * math.sin(u * math.pi)
            rad = 0.055 + 0.048 * ((i * 7) % 11) / 10.0
            cx, cy = px + rad * math.cos(ang), 0.14 + rad * math.sin(ang)
            sz = 0.0028 + 0.0028 * ((i * 5) % 7) / 6.0
        else:  # LOX tank cutaway frost edges ONLY (r=0.96..1.03, Z=0.92..2.26)
            u = (i - 52) / 67.0
            z = 0.92 + u * 1.34
            side_a = (-90.0 + 56.5) if (i % 2 == 0) else (270.0 - 56.5)
            rim_a = math.radians(side_a + (((i * 13) % 19) - 9) * 0.65)
            rad = 0.965 + 0.055 * ((i * 3) % 7) / 6.0
            cx, cy = rad * math.cos(rim_a), rad * math.sin(rim_a)
            sz = 0.0030 + 0.0030 * ((i * 3) % 5) / 4.0
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=sz)
        rot_c = Euler((ang * 0.7, ang * 1.1, ang * 0.4), "XYZ").to_matrix()
        for v in ret["verts"]:
            v.co = Vector((cx, cy, z)) + (rot_c @ Vector((v.co.x * 1.35, v.co.y * 0.65, v.co.z * 1.15)))
    cryo_crystals = VG.finish_vfx_mesh("VFX_Cryo_Frost_Crystals", bm, mats["cryo_frost_crystals"], col, cryst_root)
    SA.keyframe_visibility(cryo_crystals, [(213, 964)], total_frames=C.TOTAL_FRAMES)
    return {
        "fuel_body": fuel_body, "lox_body": lox_body, "lox_bubbles": lox_bubbles, "bubble_root": bubble_root,
        "lox_vapor": lox_vapor, "inj_vapor": inj_vapor, "cryo_crystals": cryo_crystals, "cryst_root": cryst_root,
    }


def _build_jet_flameout_vfx(col: Any, mats: dict[str, Any], jet_sub: Any) -> dict[str, Any]:
    """Beat-1A sharp asymmetric coughing flame tongue + dark choke-smoke + embers + sputter light (hidden f=110+)."""
    jm = VG.build_jet_flameout_meshes(col, mats, jet_sub)
    for obj in jm.values():
        SA.keyframe_visibility(obj, [(1, 109)], total_frames=C.TOTAL_FRAMES)
    ld = bpy.data.lights.new("VFX_Jet_Sputter_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.40, 0.05), 0.14, 0.0
    jet_light = bpy.data.objects.new("VFX_Jet_Sputter_Light", ld)
    jet_light.location = Vector((0.0, 0.0, -0.88))
    VG.link_obj(col, jet_light, jet_sub)
    return {**jm, "jet_light": jet_light}


def _build_chamber_and_injector_vfx(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Atomized impinging injector mists + 160 droplets, 3-layer wall-to-wall plasma, calibrated firelight & beveled arrows."""
    inj = VG.build_injector_atomization(col, mats, rkt_root)
    for obj in inj.values():
        SA.keyframe_visibility(obj, [(765, 1446)], total_frames=C.TOTAL_FRAMES)

    # Subtle copper injector-face orifice key light so copper nozzles gleam crisply in Beat 2C (`frame_0816`)
    ld_inj = bpy.data.lights.new("VFX_Injector_Face_Light", type="POINT")
    ld_inj.color, ld_inj.shadow_soft_size, ld_inj.energy = (1.00, 0.72, 0.45), 0.18, 0.0
    inj_light = bpy.data.objects.new("VFX_Injector_Face_Light", ld_inj)
    inj_light.location = Vector((0.0, -0.32, -0.84))
    VG.link_obj(col, inj_light, rkt_root)

    pl = VG.build_chamber_plasma_layers(col, mats, rkt_root)
    for obj in pl.values():
        SA.keyframe_visibility(obj, [(955, 1450)], total_frames=C.TOTAL_FRAMES)

    # Calibrated fire light (260W rich molten amber -> ZERO blowout on 42 brazed copper cooling ribs!)
    ld = bpy.data.lights.new("VFX_Chamber_Fire_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.00, 0.40, 0.04), 0.28, 0.0
    ch_light = bpy.data.objects.new("VFX_Chamber_Fire_Light", ld)
    ch_light.location = Vector((0.0, -0.04, C.CHAMBER_CENTER_Z))
    VG.link_obj(col, ch_light, rkt_root)

    # Crisp beveled silhouette Chamber Pressure Arrows
    bm_p = bmesh.new()
    for sx in (-1.0, 1.0):
        for cz in (-1.04, -1.26):
            VG.add_beveled_arrow_to_bm(bm_p, Vector((sx * 0.24, -0.27, cz)), Vector((sx * 0.44, -0.27, cz)), 0.015, 0.036, 0.072)
    for ux in (-0.15, 0.0, 0.15):
        VG.add_beveled_arrow_to_bm(bm_p, Vector((ux, -0.27, -0.92)), Vector((ux, -0.27, -0.70)), 0.015, 0.036, 0.072)
    press_arrows = VG.finish_vfx_mesh("VFX_Chamber_Pressure_Arrows", bm_p, mats["chamber_pressure_arrows"], col, rkt_root, bevel_w=0.0015)
    SA.keyframe_visibility(press_arrows, [(1000, 1275)], total_frames=C.TOTAL_FRAMES)

    # Crisp beveled silhouette Converging Hourglass Throat Choke Arrows
    bm_t = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_t, Vector((-0.25, -0.24, -1.34)), Vector((-0.10, -0.24, -1.76)), 0.015, 0.036, 0.076)
    VG.add_beveled_arrow_to_bm(bm_t, Vector((0.00, -0.26, -1.34)), Vector((0.00, -0.26, -1.90)), 0.016, 0.038, 0.082)
    VG.add_beveled_arrow_to_bm(bm_t, Vector((0.25, -0.24, -1.34)), Vector((0.10, -0.24, -1.76)), 0.015, 0.036, 0.076)
    throat_arrows = VG.finish_vfx_mesh("VFX_Throat_Choke_Arrows", bm_t, mats["throat_choke_arrows"], col, rkt_root, bevel_w=0.0015)
    SA.keyframe_visibility(throat_arrows, [(1085, 1445)], total_frames=C.TOTAL_FRAMES)

    return {**inj, **pl, "injector_light": inj_light, "chamber_light": ch_light, "pressure_arrows": press_arrows, "throat_arrows": throat_arrows}


def _build_vacuum_plume_and_newton_vectors(
    col: Any, mats: dict[str, Any], rkt_root: Any, plume_root: Any,
) -> dict[str, Any]:
    """Convex parabolic vacuum sheath, sculpted Mach-diamond core, beveled dome arrow & Beat-4 Newton vectors."""
    outer_prof = [
        (z - C.THROAT_Z, r) for z, r in (
            (-1.78, 0.21), (-2.30, 0.46), (-2.88, 0.70), (-3.40, 0.89),
            (-3.95, 1.24), (-4.65, 1.66), (-5.50, 2.08), (-6.50, 2.44),
            (-7.70, 2.74), (-9.10, 2.94), (-10.50, 3.04), (-11.80, 3.08),
        )
    ]
    plume_outer = VG.open_lathe("VFX_Vacuum_Plume_Outer", outer_prof, 64, mats["vacuum_plume_outer"], col, plume_root)
    plume_outer.location = Vector((0.0, 0.0, C.THROAT_Z))
    plume_core = VG.build_mach_diamond_plume_core(col, mats, plume_root)

    ld = bpy.data.lights.new("VFX_Plume_Glow_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.56, 0.22), 0.75, 2200.0
    plume_light = bpy.data.objects.new("VFX_Plume_Glow_Light", ld)
    plume_light.location = Vector((0.0, -0.25, -4.15))
    VG.link_obj(col, plume_light, plume_root)

    # Beat-4 opposing beveled silhouette Newton Action & Reaction vectors
    bm_act = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_act, Vector((1.52, -0.10, -3.45)), Vector((1.52, -0.10, -6.20)), 0.062, 0.158, 0.46)
    action_arrow = VG.finish_vfx_mesh("VFX_Newton_Action_Arrow", bm_act, mats["newton_action_arrow"], col, plume_root, bevel_w=0.004)
    SA.keyframe_visibility(action_arrow, [(1452, 1740)], total_frames=C.TOTAL_FRAMES)

    bm_react = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_react, Vector((-1.52, -0.10, 0.85)), Vector((-1.52, -0.10, 3.65)), 0.062, 0.158, 0.46)
    reaction_arrow = VG.finish_vfx_mesh("VFX_Newton_Reaction_Arrow", bm_react, mats["newton_reaction_arrow"], col, rkt_root, bevel_w=0.004)
    SA.keyframe_visibility(reaction_arrow, [(1452, 1740)], total_frames=C.TOTAL_FRAMES)

    bm_dome = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_dome, Vector((0.0, -0.45, -0.66)), Vector((0.0, -0.45, -0.36)), 0.024, 0.056, 0.105)
    dome_arrow = VG.finish_vfx_mesh("VFX_Newton_Dome_Reaction_Arrow", bm_dome, mats["newton_reaction_arrow"], col, rkt_root, bevel_w=0.002)
    SA.keyframe_visibility(dome_arrow, [(1105, 1445)], total_frames=C.TOTAL_FRAMES)

    rcs_puffs: list[Any] = []
    for idx, az_deg in enumerate((-22.0, 202.0)):
        a = math.radians(az_deg)
        out_dir = Vector((math.cos(a), math.sin(a), -0.18)).normalized()
        puff = VG.open_lathe(f"VFX_RCS_Puff_{idx}", [(-0.20, 0.04), (-0.45, 0.11), (-0.82, 0.21), (-1.18, 0.29), (-1.45, 0.34)], 28, mats["rcs_coldgas_puff"], col, rkt_root)
        puff.location = Vector(((C.R_HULL + 0.015) * math.cos(a), (C.R_HULL + 0.015) * math.sin(a), 0.52))
        puff.rotation_mode = "XYZ"
        puff.rotation_euler = out_dir.to_track_quat("-Z", "Y").to_euler("XYZ")
        SA.keyframe_visibility(puff, [(140, 208), (1685, 1875)], total_frames=C.TOTAL_FRAMES)
        rcs_puffs.append(puff)

    return {
        "plume_outer": plume_outer, "plume_core": plume_core, "plume_light": plume_light,
        "action_arrow": action_arrow, "reaction_arrow": reaction_arrow, "dome_arrow": dome_arrow, "rcs_puffs": rcs_puffs,
    }


def _animate_vfx_shaders_and_lights(
    mats: dict[str, Any], cryo_info: dict[str, Any], jet_fx: dict[str, Any], ch_info: dict[str, Any], pl_info: dict[str, Any],
) -> None:
    """Keyframe all V2.2 VFX shaders, rising LOX bubbles, wall-to-wall plasma, Mach-diamond core & lights."""
    ch_light, pl_light, jet_light = ch_info["chamber_light"].data, pl_info["plume_light"].data, jet_fx["jet_light"].data
    inj_light = ch_info["injector_light"].data
    pl_outer, pl_core = pl_info["plume_outer"], pl_info["plume_core"]
    cryst_root, bubble_root = cryo_info["cryst_root"], cryo_info["bubble_root"]

    frames = sorted(set(range(1, C.TOTAL_FRAMES + 1, 6)) | set(range(965, C.TOTAL_FRAMES + 1, 4)) | {1, C.TOTAL_FRAMES} | {v for v in C.EV.values() if 1 <= v <= C.TOTAL_FRAMES} | set(C.QA_HERO_FRAMES))
    for f in frames:
        t = f / float(C.FPS)
        ps = C.propulsion_state(float(f))

        _set_val(mats["lox_liquid"], "LOX_Flow_Phase", t * (0.45 + 1.40 * ps["cryo_flow"]), f)
        _set_val(mats["lox_liquid"], "LOX_Glow_Strength", 0.10 + 0.06 * ps["cryo_flow"], f)
        _set_val(mats["rp1_fuel_liquid"], "Fuel_Flow_Phase", t * (0.38 + 1.25 * ps["cryo_flow"]), f)
        _set_val(mats["rp1_fuel_liquid"], "Fuel_Glow_Strength", 0.10 + 0.05 * ps["cryo_flow"], f)
        # Gentle rising LOX boil-off bubbles loop within liquid column
        bubble_root.location = Vector((0.0, 0.0, 0.06 * math.sin(t * 1.8) + 0.03 * ps["cryo_flow"]))
        bubble_root.keyframe_insert("location", frame=f)

        _set_val(mats["cryo_frost_vapor"], "Vapor_Phase", -t * 1.05, f)
        cryo_vis = max(0.0, 1.0 - C.smoothstep(920.0, 964.0, float(f)))
        _set_val(mats["cryo_frost_vapor"], "Cryo_Vapor_Alpha", 0.18 * (0.50 + 0.50 * ps["cryo_flow"]) * cryo_vis, f)
        _set_val(mats["cryo_frost_crystals"], "Cryo_Crystal_Strength", (1.2 + 0.5 * ps["cryo_flow"]) * cryo_vis, f)
        cryst_root.location = Vector((0.0, 0.0, -0.018 * math.sin(t * 2.2)))
        cryst_root.keyframe_insert("location", frame=f)

        sputter = (0.85 + 0.15 * math.sin(f * 0.65 - 29.6)) * max(0.0, 1.0 - ps["jet_flameout"]) * (1.0 if f <= 109 else 0.0)
        _set_val(mats["jet_flameout_sparks"], "Jet_Sputter_Phase", t * 7.2, f)
        _set_val(mats["jet_flameout_sparks"], "Jet_Flame_Strength", 18.5 * sputter, f)
        _set_val(mats["jet_choke_smoke"], "Jet_Smoke_Alpha", 0.65 * (1.0 if f <= 109 else 0.0), f)
        _set_val(mats["jet_choke_smoke"], "Jet_Smoke_Glow", 1.8 * sputter, f)
        _set_val(mats["jet_flameout_embers"], "Jet_Ember_Strength", 22.0 * sputter, f)
        jet_light.energy = 240.0 * sputter
        jet_light.keyframe_insert("energy", frame=f)

        _set_val(mats["injector_spray_mist"], "Injector_Phase", t * 7.5, f)
        _set_val(mats["injector_spray_mist"], "Injector_Strength", 3.8 * ps["injector_spray"], f)
        _set_val(mats["injector_droplets"], "Injector_Droplet_Strength", 6.4 * ps["injector_spray"], f)
        inj_vis = 1.0 if (719 <= f <= 1020) else 0.0
        inj_light.energy = 60.0 * inj_vis
        inj_light.keyframe_insert("energy", frame=f)

        ch_flick = 0.94 + 0.06 * math.sin(t * 31.0) + 0.03 * math.cos(t * 53.0)
        _set_val(mats["chamber_plasma_3300c"], "Chamber_Phase", t * 8.2, f)
        _set_val(mats["chamber_plasma_3300c"], "Chamber_Intensity", 9.6 * ps["chamber_burn"] * ch_flick, f)
        _set_val(mats["chamber_plasma_core"], "Chamber_Core_Intensity", 15.8 * ps["chamber_burn"] * ch_flick, f)
        # Lowered chamber firelight (260W) -> 42 brazed copper cooling ribs gleam rich metallic copper!
        ch_light.energy = 260.0 * ps["chamber_burn"] * ch_flick
        ch_light.keyframe_insert("energy", frame=f)

        _set_val(mats["chamber_pressure_arrows"], "Pressure_Phase", -t * 4.5, f)
        _set_val(mats["chamber_pressure_arrows"], "Pressure_Arrow_Strength", 4.6 * ps["chamber_burn"], f)
        _set_val(mats["throat_choke_arrows"], "Throat_Phase", t * 6.0, f)
        _set_val(mats["throat_choke_arrows"], "Throat_Arrow_Strength", 4.8 * ps["throat_choke"], f)
        _set_val(mats["newton_action_arrow"], "Action_Phase", t * 5.5, f)
        _set_val(mats["newton_action_arrow"], "Action_Arrow_Strength", 5.2 * ps["bell_supersonic"], f)
        _set_val(mats["newton_reaction_arrow"], "Reaction_Phase", -t * 5.5, f)
        _set_val(mats["newton_reaction_arrow"], "Reaction_Arrow_Strength", (4.8 if f <= 1450 else 5.4) * ps["newton_dome_push"], f)

        pwr, b_exp = ps["plume_power"], ps["bell_supersonic"]
        pl_flick = 0.94 + 0.07 * math.sin(t * 27.0) + 0.04 * math.cos(t * 47.0)
        _set_val(mats["vacuum_plume_outer"], "Plume_Phase", t * 13.5, f)
        _set_val(mats["vacuum_plume_outer"], "Plume_Intensity", 1.12 * pwr * pl_flick, f)
        _set_val(mats["vacuum_plume_core"], "Plume_Core_Phase", t * 16.5, f)
        _set_val(mats["vacuum_plume_core"], "Plume_Core_Strength", 13.8 * pwr * pl_flick, f)
        pl_light.energy = 2900.0 * pwr * pl_flick
        pl_light.keyframe_insert("energy", frame=f)

        o_xy = (0.88 + 0.14 * pwr + 0.07 * b_exp) * (1.0 + 0.036 * math.sin(t * 23.0) + 0.018 * math.cos(t * 39.0))
        o_z = (0.78 + 0.30 * pwr + 0.08 * b_exp) * (1.0 + 0.045 * math.sin(t * 18.0 + 0.7))
        c_xy = (0.86 + 0.16 * pwr + 0.05 * b_exp) * (1.0 + 0.044 * math.sin(t * 31.0 + 1.1) + 0.020 * math.cos(t * 51.0))
        c_z = (0.82 + 0.26 * pwr + 0.10 * b_exp) * (1.0 + 0.050 * math.sin(t * 26.0 + 0.4))
        pl_outer.scale, pl_core.scale = Vector((o_xy, o_xy, o_z)), Vector((c_xy, c_xy, c_z))
        pl_outer.keyframe_insert("scale", frame=f); pl_core.keyframe_insert("scale", frame=f)

        rcs_pulse = 1.0 if (145 <= f <= 205 or 1690 <= f <= 1870) else 0.0
        _set_val(mats["rcs_coldgas_puff"], "RCS_Puff_Strength", 3.5 * rcs_pulse, f)

    SA.keyframe_visibility(pl_outer, [(1, 240), (965, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(pl_core, [(1, 240), (965, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)


def build_rocket_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], hero_info: dict[str, Any],
) -> dict[str, Any]:
    """Build and animate all V2.2 cryogenic, combustion, Mach-diamond plume, beveled arrow & RCS VFX."""
    rkt_root, plume_root, jet_sub = local_roots["rocket"], local_roots["plume"], hero_info["jet"]["jet_sub"]
    cryo = _build_cryo_fluids_and_vapor(col, mats, rkt_root)
    jet_fx = _build_jet_flameout_vfx(col, mats, jet_sub)
    chamber_fx = _build_chamber_and_injector_vfx(col, mats, rkt_root)
    plume_fx = _build_vacuum_plume_and_newton_vectors(col, mats, rkt_root, plume_root)
    _animate_vfx_shaders_and_lights(mats, cryo, jet_fx, chamber_fx, plume_fx)
    return {"cryo": cryo, "jet_fx": jet_fx, "chamber_fx": chamber_fx, "plume_fx": plume_fx}
