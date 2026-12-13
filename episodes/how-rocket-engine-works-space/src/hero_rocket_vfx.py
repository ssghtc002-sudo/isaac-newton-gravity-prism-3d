"""hero_rocket_vfx.py — V2.3 Cryo Mist, 36k RPM Swirl, AgX Chamber, 3-Shell Silky Plume & Sleek Chevrons (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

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
    """~82% jewel RP-1/LOX fills with meniscus, refractive micro-bubbles, feathered wispy cryo-vapor & impeller swirls."""
    fuel_body = VG.build_propellant_with_meniscus("VFX_RP1_Fuel_Body", 2.96, 4.06, 0.855, mats["rp1_fuel_liquid"], col, rkt_root)
    lox_body = VG.build_propellant_with_meniscus("VFX_LOX_Liquid_Body", 0.86, 2.15, 0.855, mats["lox_liquid"], col, rkt_root)
    bubble_root, lox_bubbles = VG.build_lox_boil_bubbles(col, mats, rkt_root)
    SA.keyframe_visibility(lox_bubbles, [(213, 1446)], total_frames=C.TOTAL_FRAMES)

    # Multi-shell feathered wispy -183C cryo-vapor mist clinging softly along LOX tank rim & frosted downcomer (ZERO pixel dots!)
    lox_vapor = VG.open_lathe("VFX_Cryo_Frost_Vapor", [(0.74, 0.985), (1.18, 1.032), (1.72, 1.044), (2.28, 1.010)], 36, mats["cryo_frost_vapor"], col, rkt_root)
    SA.keyframe_visibility(lox_vapor, [(213, 964)], total_frames=C.TOTAL_FRAMES)

    inj_vapor = VG.open_lathe("VFX_Injector_Cryo_Vapor", [(0.14, 0.085), (0.34, 0.135), (0.56, 0.142), (0.76, 0.105)], 28, mats["cryo_frost_vapor"], col, rkt_root)
    inj_vapor.location = Vector((0.78, 0.15, 0.0))
    SA.keyframe_visibility(inj_vapor, [(213, 964)], total_frames=C.TOTAL_FRAMES)

    pipe_mist = VG.open_lathe("VFX_LOX_Downcomer_Mist", [(0.12, 0.115), (0.36, 0.185), (0.60, 0.178), (0.80, 0.130)], 28, mats["cryo_frost_vapor"], col, rkt_root)
    pipe_mist.location = Vector((0.80, 0.14, 0.0))
    SA.keyframe_visibility(pipe_mist, [(213, 964)], total_frames=C.TOTAL_FRAMES)

    # Twin 36,000 RPM high-speed rotational swirl motion-streak discs inside turbopump cutaway windows
    swirl_fuel = VG.build_impeller_swirl_disc("VFX_Fuel_Impeller_Swirl", C.FUEL_PUMP_POS, mats["impeller_swirl_fuel"], col, rkt_root)
    swirl_lox = VG.build_impeller_swirl_disc("VFX_LOX_Impeller_Swirl", C.LOX_PUMP_POS, mats["impeller_swirl_lox"], col, rkt_root)
    SA.keyframe_visibility(swirl_fuel, [(715, 1446)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(swirl_lox, [(715, 1446)], total_frames=C.TOTAL_FRAMES)

    return {
        "fuel_body": fuel_body, "lox_body": lox_body, "lox_bubbles": lox_bubbles, "bubble_root": bubble_root,
        "lox_vapor": lox_vapor, "inj_vapor": inj_vapor, "pipe_mist": pipe_mist,
        "swirl_fuel": swirl_fuel, "swirl_lox": swirl_lox,
    }


def _build_jet_flameout_vfx(col: Any, mats: dict[str, Any], jet_sub: Any) -> dict[str, Any]:
    """Beat-1A multi-shell feathered AgX dying amber/soot flameout + thin streaked ember sparks (hidden f=110+)."""
    jm = VG.build_jet_flameout_meshes(col, mats, jet_sub)
    for obj in jm.values():
        SA.keyframe_visibility(obj, [(1, 109)], total_frames=C.TOTAL_FRAMES)
    ld = bpy.data.lights.new("VFX_Jet_Sputter_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.38, 0.03), 0.16, 0.0
    jet_light = bpy.data.objects.new("VFX_Jet_Sputter_Light", ld)
    jet_light.location = Vector((0.0, 0.0, -0.90))
    VG.link_obj(col, jet_light, jet_sub)
    return {**jm, "jet_light": jet_light}


def _build_chamber_and_injector_vfx(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Atomized injector mist + micro-streaks, AgX 6-12 chamber plasma, warm copper chamber bounce & sleek chevron vectors."""
    inj = VG.build_injector_atomization(col, mats, rkt_root)
    for obj in inj.values():
        SA.keyframe_visibility(obj, [(765, 1446)], total_frames=C.TOTAL_FRAMES)

    # Dim warm copper metallic bounce inside cutaway chamber so 42 curved copper ribs read clearly in 0560 & 0816!
    ld_inj = bpy.data.lights.new("VFX_Injector_Face_Light", type="POINT")
    ld_inj.color, ld_inj.shadow_soft_size, ld_inj.energy = (1.00, 0.62, 0.30), 0.24, 0.0
    inj_light = bpy.data.objects.new("VFX_Injector_Face_Light", ld_inj)
    inj_light.location = Vector((0.0, -0.34, -1.04))
    VG.link_obj(col, inj_light, rkt_root)

    pl = VG.build_chamber_plasma_layers(col, mats, rkt_root)
    for obj in pl.values():
        SA.keyframe_visibility(obj, [(955, 1450)], total_frames=C.TOTAL_FRAMES)

    # Calibrated warm molten amber firelight (165W -> zero copper dome blowout!)
    ld = bpy.data.lights.new("VFX_Chamber_Fire_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.00, 0.38, 0.03), 0.28, 0.0
    ch_light = bpy.data.objects.new("VFX_Chamber_Fire_Light", ld)
    ch_light.location = Vector((0.0, -0.06, C.CHAMBER_CENTER_Z))
    VG.link_obj(col, ch_light, rkt_root)

    # 3D beveled volumetric-glow Chamber Pressure Arrows (4 horizontal amber-gold + 3 upward white-cyan; hidden before Beat 6!)
    bm_p = bmesh.new()
    for sx in (-1.0, 1.0):
        for cz in (-1.04, -1.25):
            VG.add_beveled_arrow_to_bm(bm_p, Vector((sx * 0.21, -0.32, cz)), Vector((sx * 0.44, -0.32, cz)), 0.017, 0.042, 0.080, mat_idx=0)
    for ux in (-0.16, 0.0, 0.16):
        VG.add_beveled_arrow_to_bm(bm_p, Vector((ux, -0.32, -0.95)), Vector((ux, -0.32, -0.73)), 0.017, 0.042, 0.080, mat_idx=1)
    press_arrows = VG.finish_vfx_mesh("VFX_Chamber_Pressure_Arrows", bm_p, [mats["chamber_pressure_arrows"], mats["newton_reaction_arrow"]], col, rkt_root)
    SA.keyframe_visibility(press_arrows, [(1000, 1245)], total_frames=C.TOTAL_FRAMES)

    # 3 downward exhaust-escape arrows shortened cleanly INSIDE open throat cutaway ABOVE bell lip (100% unclipped; hidden before 1308!)
    bm_t = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_t, Vector((-0.245, -0.26, -1.34)), Vector((-0.095, -0.26, -1.625)), 0.017, 0.044, 0.088)
    VG.add_beveled_arrow_to_bm(bm_t, Vector((0.000, -0.27, -1.32)), Vector((0.000, -0.27, -1.655)), 0.020, 0.050, 0.096)
    VG.add_beveled_arrow_to_bm(bm_t, Vector((0.245, -0.26, -1.34)), Vector((0.095, -0.26, -1.625)), 0.017, 0.044, 0.088)
    throat_arrows = VG.finish_vfx_mesh("VFX_Throat_Choke_Arrows", bm_t, mats["throat_choke_arrows"], col, rkt_root)
    SA.keyframe_visibility(throat_arrows, [(1085, 1245)], total_frames=C.TOTAL_FRAMES)

    return {**inj, **pl, "injector_light": inj_light, "chamber_light": ch_light, "pressure_arrows": press_arrows, "throat_arrows": throat_arrows}


def _build_vacuum_plume_and_newton_vectors(
    col: Any, mats: dict[str, Any], rkt_root: Any, plume_root: Any,
) -> dict[str, Any]:
    """3-shell noiseless silky parabolic vacuum plume (Outer + Mid + Gaussian-Node Core) & sleek Newton chevron vectors."""
    outer_prof = [
        (z - C.THROAT_Z, r) for z, r in (
            (-1.78, 0.21), (-2.30, 0.48), (-2.88, 0.72), (-3.40, 0.91),
            (-4.00, 1.32), (-4.75, 1.80), (-5.65, 2.30), (-6.70, 2.74),
            (-7.95, 3.12), (-9.30, 3.38), (-10.60, 3.52), (-11.70, 3.60),
        )
    ]
    mid_prof = [
        (z - C.THROAT_Z, r) for z, r in (
            (-1.76, 0.20), (-2.30, 0.44), (-2.88, 0.66), (-3.40, 0.84),
            (-4.05, 1.12), (-4.90, 1.44), (-5.90, 1.76), (-7.10, 2.02),
            (-8.40, 2.18), (-9.65, 2.26),
        )
    ]
    plume_outer = VG.open_lathe("VFX_Vacuum_Plume_Outer", outer_prof, 64, mats["vacuum_plume_outer"], col, plume_root)
    plume_outer.location = Vector((0.0, 0.0, C.THROAT_Z))
    plume_mid = VG.open_lathe("VFX_Vacuum_Plume_Mid", mid_prof, 64, mats["vacuum_plume_mid"], col, plume_root)
    plume_mid.location = Vector((0.0, 0.0, C.THROAT_Z))
    plume_core = VG.build_mach_diamond_plume_core(col, mats, plume_root)

    ld = bpy.data.lights.new("VFX_Plume_Glow_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.54, 0.20), 0.75, 2100.0
    plume_light = bpy.data.objects.new("VFX_Plume_Glow_Light", ld)
    plume_light.location = Vector((0.0, -0.25, -4.15))
    VG.link_obj(col, plume_light, plume_root)

    # Beat-4 bold single-head 3D tapered glowing Newton Action (downward amber-gold) & Reaction (upward cyan-white) arrows
    bm_act = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_act, Vector((1.54, -0.10, -3.50)), Vector((1.54, -0.10, -6.15)), 0.088, 0.245, 0.62)
    action_arrow = VG.finish_vfx_mesh("VFX_Newton_Action_Arrow", bm_act, mats["newton_action_arrow"], col, plume_root)
    SA.keyframe_visibility(action_arrow, [(1452, 1740)], total_frames=C.TOTAL_FRAMES)

    bm_react = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_react, Vector((-1.54, -0.10, 0.95)), Vector((-1.54, -0.10, 3.60)), 0.088, 0.245, 0.62)
    reaction_arrow = VG.finish_vfx_mesh("VFX_Newton_Reaction_Arrow", bm_react, mats["newton_reaction_arrow"], col, rkt_root)
    SA.keyframe_visibility(reaction_arrow, [(1452, 1740)], total_frames=C.TOTAL_FRAMES)

    # Single bold 3D upward thrust arrow cleanly ABOVE the solid gimbal ring (Z=-0.515..-0.255; hidden before 1308!)
    bm_dome = bmesh.new()
    VG.add_beveled_arrow_to_bm(bm_dome, Vector((0.0, -0.44, -0.515)), Vector((0.0, -0.44, -0.255)), 0.028, 0.072, 0.115)
    dome_arrow = VG.finish_vfx_mesh("VFX_Newton_Dome_Reaction_Arrow", bm_dome, mats["newton_reaction_arrow"], col, rkt_root)
    SA.keyframe_visibility(dome_arrow, [(1105, 1245)], total_frames=C.TOTAL_FRAMES)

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
        "plume_outer": plume_outer, "plume_mid": plume_mid, "plume_core": plume_core, "plume_light": plume_light,
        "action_arrow": action_arrow, "reaction_arrow": reaction_arrow, "dome_arrow": dome_arrow, "rcs_puffs": rcs_puffs,
    }


def _animate_vfx_shaders_and_lights(
    mats: dict[str, Any], cryo_info: dict[str, Any], jet_fx: dict[str, Any], ch_info: dict[str, Any], pl_info: dict[str, Any],
) -> None:
    """Keyframe all V2.3 VFX shaders, rising LOX micro-bubbles, impeller swirls, AgX plasma, silky plume & lights."""
    ch_light, pl_light, jet_light = ch_info["chamber_light"].data, pl_info["plume_light"].data, jet_fx["jet_light"].data
    inj_light = ch_info["injector_light"].data
    pl_outer, pl_mid, pl_core = pl_info["plume_outer"], pl_info["plume_mid"], pl_info["plume_core"]
    bubble_root = cryo_info["bubble_root"]

    frames = sorted(set(range(1, C.TOTAL_FRAMES + 1, 6)) | set(range(965, C.TOTAL_FRAMES + 1, 4)) | {1, C.TOTAL_FRAMES} | {v for v in C.EV.values() if 1 <= v <= C.TOTAL_FRAMES} | set(C.QA_HERO_FRAMES))
    for f in frames:
        t = f / float(C.FPS)
        ps = C.propulsion_state(float(f))

        _set_val(mats["lox_liquid"], "LOX_Flow_Phase", t * (0.45 + 1.40 * ps["cryo_flow"]), f)
        _set_val(mats["lox_liquid"], "LOX_Glow_Strength", 0.040 + 0.020 * ps["cryo_flow"], f)
        _set_val(mats["rp1_fuel_liquid"], "Fuel_Flow_Phase", t * (0.38 + 1.25 * ps["cryo_flow"]), f)
        _set_val(mats["rp1_fuel_liquid"], "Fuel_Glow_Strength", 0.032 + 0.018 * ps["cryo_flow"], f)
        bubble_root.location = Vector((0.0, 0.0, 0.06 * math.sin(t * 1.8) + 0.03 * ps["cryo_flow"]))
        bubble_root.keyframe_insert("location", frame=f)

        _set_val(mats["cryo_frost_vapor"], "Vapor_Phase", -t * 1.05, f)
        cryo_vis = max(0.0, 1.0 - C.smoothstep(920.0, 964.0, float(f)))
        _set_val(mats["cryo_frost_vapor"], "Cryo_Vapor_Alpha", 0.20 * (0.50 + 0.50 * ps["cryo_flow"]) * cryo_vis, f)

        # 36,000 RPM turbopump rotational swirl streak animation
        rpm_n = ps["turbopump_rpm_norm"]
        _set_val(mats["impeller_swirl_fuel"], "Swirl_Fuel_Phase", t * 28.0, f)
        _set_val(mats["impeller_swirl_fuel"], "Swirl_Fuel_Strength", 0.92 * rpm_n, f)
        _set_val(mats["impeller_swirl_lox"], "Swirl_LOX_Phase", -t * 28.0, f)
        _set_val(mats["impeller_swirl_lox"], "Swirl_LOX_Strength", 0.92 * rpm_n, f)

        sputter = (0.85 + 0.15 * math.sin(f * 0.65 - 29.6)) * max(0.0, 1.0 - ps["jet_flameout"]) * (1.0 if f <= 109 else 0.0)
        _set_val(mats["jet_flameout_sparks"], "Jet_Sputter_Phase", t * 7.2, f)
        _set_val(mats["jet_flameout_sparks"], "Jet_Flame_Strength", 9.8 * sputter, f)
        _set_val(mats["jet_flameout_sparks"], "Jet_Flame_Alpha", min(1.0, 1.05 * sputter), f)
        _set_val(mats["jet_choke_smoke"], "Jet_Smoke_Alpha", 0.50 * (1.0 if f <= 109 else 0.0), f)
        _set_val(mats["jet_choke_smoke"], "Jet_Smoke_Glow", 0.60 * sputter, f)
        _set_val(mats["jet_flameout_embers"], "Jet_Ember_Strength", 8.0 * sputter, f)
        _set_val(mats["jet_flameout_embers"], "Jet_Ember_Alpha", min(1.0, 0.95 * sputter), f)
        jet_light.energy = 140.0 * sputter
        jet_light.keyframe_insert("energy", frame=f)

        _set_val(mats["injector_spray_mist"], "Injector_Phase", t * 7.5, f)
        _set_val(mats["injector_spray_mist"], "Injector_Strength", 3.2 * ps["injector_spray"], f)
        _set_val(mats["injector_spray_mist"], "Injector_Alpha", min(1.0, ps["injector_spray"]), f)
        _set_val(mats["injector_droplets"], "Injector_Droplet_Strength", 2.6 * ps["injector_spray"], f)
        _set_val(mats["injector_droplets"], "Injector_Alpha", 0.72 * ps["injector_spray"], f)
        # Warm metallic copper bounce light inside cutaway chamber in 0360/0560 (38W) and 0816 (74W)
        inj_e = 74.0 if (719 <= f <= 964) else (38.0 if (213 <= f <= 718) else 0.0)
        inj_light.energy = inj_e
        inj_light.keyframe_insert("energy", frame=f)

        ch_flick = 0.94 + 0.06 * math.sin(t * 31.0) + 0.03 * math.cos(t * 53.0)
        _set_val(mats["chamber_plasma_3300c"], "Chamber_Phase", t * 8.2, f)
        _set_val(mats["chamber_plasma_3300c"], "Chamber_Intensity", 5.8 * ps["chamber_burn"] * ch_flick, f)
        _set_val(mats["chamber_plasma_core"], "Chamber_Core_Intensity", 8.8 * ps["chamber_burn"] * ch_flick, f)
        ch_light.energy = 165.0 * ps["chamber_burn"] * ch_flick
        ch_light.keyframe_insert("energy", frame=f)

        ch_fade = 1.0 - C.smoothstep(1224.0, 1244.0, float(f))
        _set_val(mats["chamber_pressure_arrows"], "Pressure_Phase", -t * 2.5, f)
        _set_val(mats["chamber_pressure_arrows"], "Pressure_Arrow_Strength", 3.6 * ps["chamber_burn"] * ch_fade, f)
        _set_val(mats["throat_choke_arrows"], "Throat_Phase", t * 3.0, f)
        _set_val(mats["throat_choke_arrows"], "Throat_Arrow_Strength", 3.6 * ps["throat_choke"] * ch_fade, f)
        _set_val(mats["newton_action_arrow"], "Action_Phase", t * 2.8, f)
        _set_val(mats["newton_action_arrow"], "Action_Arrow_Strength", 3.4 * ps["bell_supersonic"], f)
        _set_val(mats["newton_reaction_arrow"], "Reaction_Phase", -t * 2.8, f)
        react_s = (3.4 * ps["chamber_burn"] * ch_fade) if f <= 1450 else (3.5 * ps["newton_dome_push"])
        _set_val(mats["newton_reaction_arrow"], "Reaction_Arrow_Strength", react_s, f)

        pwr, b_exp = ps["plume_power"], ps["bell_supersonic"]
        pl_flick = 0.95 + 0.05 * math.sin(t * 25.0) + 0.025 * math.cos(t * 43.0)
        for pmat in (mats["vacuum_plume_outer"], mats["vacuum_plume_mid"]):
            _set_val(pmat, "Plume_Phase", t * 11.0, f)
            _set_val(pmat, "Plume_Intensity", 1.05 * pwr * pl_flick, f)
        _set_val(mats["vacuum_plume_core"], "Plume_Core_Strength", 9.0 * pwr * pl_flick, f)
        _set_val(mats["vacuum_plume_core"], "Plume_Core_Alpha", min(0.94, 0.92 * pwr), f)
        pl_light.energy = 2400.0 * pwr * pl_flick
        pl_light.keyframe_insert("energy", frame=f)

        o_xy = (0.88 + 0.14 * pwr + 0.06 * b_exp) * (1.0 + 0.028 * math.sin(t * 22.0))
        o_z = (0.80 + 0.28 * pwr + 0.08 * b_exp) * (1.0 + 0.036 * math.sin(t * 17.0 + 0.7))
        c_xy = (0.88 + 0.14 * pwr + 0.05 * b_exp) * (1.0 + 0.032 * math.sin(t * 28.0 + 1.1))
        c_z = (0.84 + 0.24 * pwr + 0.08 * b_exp) * (1.0 + 0.038 * math.sin(t * 24.0 + 0.4))
        pl_outer.scale, pl_mid.scale, pl_core.scale = Vector((o_xy, o_xy, o_z)), Vector((o_xy, o_xy, o_z)), Vector((c_xy, c_xy, c_z))
        for po in (pl_outer, pl_mid, pl_core):
            po.keyframe_insert("scale", frame=f)

        rcs_pulse = 1.0 if (145 <= f <= 205 or 1690 <= f <= 1870) else 0.0
        _set_val(mats["rcs_coldgas_puff"], "RCS_Puff_Strength", 3.5 * rcs_pulse, f)

    for po in (pl_outer, pl_mid, pl_core):
        SA.keyframe_visibility(po, [(1, 240), (965, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)


def build_rocket_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], hero_info: dict[str, Any],
) -> dict[str, Any]:
    """Build and animate all V2.3 cryogenic, swirl, AgX combustion, 3-shell silky plume, sleek chevron & RCS VFX."""
    rkt_root, plume_root, jet_sub = local_roots["rocket"], local_roots["plume"], hero_info["jet"]["jet_sub"]
    cryo = _build_cryo_fluids_and_vapor(col, mats, rkt_root)
    jet_fx = _build_jet_flameout_vfx(col, mats, jet_sub)
    chamber_fx = _build_chamber_and_injector_vfx(col, mats, rkt_root)
    plume_fx = _build_vacuum_plume_and_newton_vectors(col, mats, rkt_root, plume_root)
    _animate_vfx_shaders_and_lights(mats, cryo, jet_fx, chamber_fx, plume_fx)
    return {"cryo": cryo, "jet_fx": jet_fx, "chamber_fx": chamber_fx, "plume_fx": plume_fx}
