"""hero_rocket_body.py — Real Staged Aerospace `.glb` Hero Rocket, Jet Engine & Cutaway Animation (S2-28, <= 350 lines).

Imports all verified staged `.glb` assets from `assets/ASSET_MANIFEST.json`:
- `jet_turbofan_engine.glb` (Beat 1A/1B comparison air-breathing jet choking dark at `f=110`)
- `nasa_rs25_vacuum_bell.glb` (Real NASA RS-25 parabolic vacuum bell seated at exact `THROAT_Z=-1.65 -> BELL_EXIT_Z=-3.40`)
- Twin `cryo_turbopump.glb` (Real Raptor CH4 volutes + spinning `36,000 RPM` impeller rotors at `FUEL_PUMP_POS`/`LOX_PUMP_POS`)
- `rocket_thrust_frame.glb`, `cryo_regulator_valve.glb`, `cryo_globe_valve.glb`, `chamber_pressure_gauge.glb`,
  `cryo_flanged_pipes.glb`, `aerospace_harness_cables.glb`, and 4x `nasa_rcs_thruster.glb`.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_rocket_cutaway as CUT
import rocket_contract as C
import rocket_mat_vfx as MV
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _import_glb(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, list[Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.rotation_mode = "XYZ"
    _link(col, root, parent)
    imp_set = set(imported)
    meshes: list[Any] = []
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        obj.rotation_mode = "XYZ"
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set:
            obj.parent = root
        if obj.type == "MESH":
            for poly in obj.data.polygons:
                poly.use_smooth = True
            meshes.append(obj)
    return root, meshes


def _assign_mat(obj: Any, mat: Any) -> None:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _set_shader_val(mat: Any, node_name: str, val: float, frame: int) -> None:
    if mat is None or not mat.use_nodes:
        return
    nd = mat.node_tree.nodes.get(node_name)
    if nd is not None and nd.type == "VALUE":
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=frame)


def _build_jet_comparison(col: Any, mats: dict[str, Any], jet_root: Any) -> dict[str, Any]:
    """Stage `jet_turbofan_engine.glb` at `C.JET_REF_POS` — blades spin in Beat 1A, choke to 0 RPM at `f=110`."""
    j_sub, j_meshes = _import_glb(col, "jet_turbofan_engine.glb", "Hero_JetEngine_Sub", jet_root)
    j_sub.location = Vector((0.0, 0.0, 0.0))
    # Dramatic front-3/4 angle exposing spinning titanium intake blades, brushed gunmetal cowling & dying exhaust sputter
    j_sub.rotation_euler = Euler((math.radians(34.0), math.radians(-22.0), math.radians(14.0)), "XYZ")

    blades = None
    nacelle = None
    for mo in j_meshes:
        mo.name = f"Hero_{mo.name}"
        if "blade" in mo.name.lower():
            blades = mo
            _assign_mat(mo, mats["jet_blades_titanium"])
        else:
            nacelle = mo
            _assign_mat(mo, mats["jet_nacelle_dark"])

    # Animate compressor blades spinning rapidly f=1..109 then grinding to a dead halt by f=150
    if blades is not None:
        base_rx, base_ry = blades.rotation_euler.x, blades.rotation_euler.y
        angle = 0.0
        for f in range(1, 214, 3):
            starve = C.propulsion_state(float(f))["jet_flameout"]
            rpm_fac = max(0.0, 1.0 - starve)
            angle += (3.0 / float(C.FPS)) * 34.0 * rpm_fac
            blades.rotation_euler = Euler((base_rx, base_ry, angle), "XYZ")
            blades.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(blades, "LINEAR", data_paths=("rotation_euler",))

    # Visible Beat 1A only (f=1..109); strictly hidden (CONSTANT hide_render=True) before Beat 1B (f=110+)!
    for obj in [jet_root, j_sub] + j_meshes:
        SA.keyframe_visibility(obj, [(1, 109)], total_frames=C.TOTAL_FRAMES)
    return {"jet_sub": j_sub, "jet_nacelle": nacelle, "jet_blades": blades, "jet_meshes": j_meshes}


def _build_rs25_bell(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Stage real NASA RS-25 parabolic vacuum bell (`nasa_rs25_vacuum_bell.glb`) at `Z = THROAT_Z = -1.65m`."""
    bell_root, bell_meshes = _import_glb(col, "nasa_rs25_vacuum_bell.glb", "Hero_RS25Bell_Root", rkt_root)
    bell_root.location = Vector((0.0, 0.0, C.THROAT_Z))
    bell_mesh = bell_meshes[0] if bell_meshes else None
    if bell_mesh is not None:
        bell_mesh.name = "Hero_NASA_RS25_Vacuum_Bell"
        for i, sl in enumerate(bell_mesh.material_slots):
            if "inner" in sl.name.lower():
                bell_mesh.data.materials[i] = mats["copper_cooling_channels"]
            else:
                bell_mesh.data.materials[i] = mats["bell_inconel_outer"]
    return {"bell_root": bell_root, "bell_mesh": bell_mesh}


def _build_turbopumps(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Instance twin real `cryo_turbopump.glb` volutes + spinning rotors at `FUEL_PUMP_POS` & `LOX_PUMP_POS`."""
    rotors: list[Any] = []
    housings: list[Any] = []
    for side, pos, rz in (("Fuel", C.FUEL_PUMP_POS, 0.0), ("LOX", C.LOX_PUMP_POS, math.pi)):
        pr, pmeshes = _import_glb(col, "cryo_turbopump.glb", f"Hero_{side}_Turbopump_Root", rkt_root)
        pr.location = Vector(pos)
        pr.scale = Vector((1.40, 1.40, 1.40))
        pr.rotation_euler = Euler((0.0, 0.0, rz), "XYZ")
        for mo in pmeshes:
            mo.name = f"Hero_{side}_{mo.name}"
            if "rotor" in mo.name.lower() or "impeller" in mo.name.lower():
                _assign_mat(mo, mats["cryo_tank_aluminum"])
                rotors.append(mo)
            else:
                _assign_mat(mo, mats["turbopump_stainless"])
                housings.append(mo)
    return {"pump_rotors": rotors, "pump_housings": housings}


def _build_hardware_details(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Mount real thrust bulkhead, cryo regulator/globe valves, pressure gauges, pipe fittings, harness & 4x RCS."""
    # 1. Intertank Aft Thrust Bulkhead Frame (Z=0.44m, compact Z-scale -> zero overlap with pumps or LOX tank!)
    tf_r, tf_m = _import_glb(col, "rocket_thrust_frame.glb", "Hero_ThrustFrame_Root", rkt_root)
    tf_r.location = Vector((0.0, 0.0, 0.44))
    tf_r.scale = Vector((0.82, 0.82, 0.072))
    for mo in tf_m:
        mo.name = "Hero_Rocket_Thrust_Frame"
        for i, sl in enumerate(mo.material_slots):
            low = sl.name.lower()
            if "foil" in low:
                mo.data.materials[i] = mats["mli_gold_foil"]
            elif "copper" in low:
                mo.data.materials[i] = mats["copper_manifold"]
            elif "aluminum" in low:
                mo.data.materials[i] = mats["cryo_tank_aluminum"]
            else:
                mo.data.materials[i] = mats["titanium_alloy"]

    # 2. Cryo Regulator Valve mounted cleanly on center intertank manifold (real brushed steel/brass PBR!)
    reg_r, reg_m = _import_glb(col, "cryo_regulator_valve.glb", "Hero_CryoRegulator_Root", rkt_root)
    reg_r.location = Vector((0.0, -0.18, 0.04))
    reg_r.scale = Vector((0.82, 0.82, 0.82))
    for mo in reg_m:
        mo.name = "Hero_Cryo_Regulator_Valve"
        if len(mo.data.materials) == 0:
            mo.data.materials.append(mats["turbopump_stainless"])
        else:
            for i, sl in enumerate(mo.material_slots):
                if "glass" in sl.name.lower():
                    mo.data.materials[i] = mats["gauge_glass"]
                else:
                    mo.data.materials[i] = mats["gold_anodized_fittings"] if i % 2 else mats["turbopump_stainless"]

    # 3. Twin Inline Main Propellant Shutoff Globe Valves above Fuel & LOX turbopumps (20mm clear of thrust frame)
    valves: list[Any] = []
    for side, vx in (("Fuel", -0.78), ("LOX", 0.78)):
        vr, vm = _import_glb(col, "cryo_globe_valve.glb", f"Hero_{side}_GlobeValve_Root", rkt_root)
        vr.location = Vector((vx, 0.06, 0.15))
        vr.scale = Vector((0.52, 0.52, 0.52))
        vr.rotation_euler = Euler((0.0, math.radians(90.0), 0.0), "XYZ")
        for mo in vm:
            mo.name = f"Hero_{side}_Cryo_Globe_Valve"
            for i in range(len(mo.data.materials)):
                mo.data.materials[i] = mats["copper_manifold"] if i % 2 else mats["turbopump_stainless"]
            valves.append(mo)

    # 4. Center 100-Bar Turbopump Pressure Gauge (connected via regulator tap line, 100% clear of X=0 dome arrow)
    gauges: list[Any] = []
    gr, gm = _import_glb(col, "chamber_pressure_gauge.glb", "Hero_Turbopump_Gauge_Root", rkt_root)
    gr.location = Vector((0.0, -0.42, -0.20))
    gr.scale = Vector((1.05, 1.05, 1.05))
    for mo in gm:
        mo.name = "Hero_Turbopump_Pressure_Gauge"
        if len(mo.data.materials) == 0:
            mo.data.materials.append(mats["gold_anodized_fittings"])
        else:
            for i, sl in enumerate(mo.material_slots):
                low = sl.name.lower()
                if "glass" in low:
                    mo.data.materials[i] = mats["gauge_glass"]
                elif "dial" in low or "face" in low:
                    mo.data.materials[i] = mats["turbopump_stainless"]
                else:
                    mo.data.materials[i] = mats["gold_anodized_fittings"] if i % 2 == 0 else mats["copper_manifold"]
        gauges.append(mo)

    # 5. Selected Cryo Flanged Wheel Valve & Couplers + Rear Avionics Harness Cables (+Y raceway, 0 overlaps)
    pr, pm = _import_glb(col, "cryo_flanged_pipes.glb", "Hero_CryoPipes_Root", rkt_root)
    pr.location = Vector((0.0, 0.50, -0.22))
    pr.scale = Vector((0.42, 0.42, 0.42))
    cryo_pipes: list[Any] = []
    for mo in pm:
        if mo.name in ("Pipe_Wheel_Valve", "Pipe_Tee_Manifold", "Pipe_Flange_Coupler"):
            mo.name = f"Hero_{mo.name}"
            _assign_mat(mo, mats["turbopump_stainless"])
            cryo_pipes.append(mo)
        else:
            bpy.data.objects.remove(mo, do_unlink=True)

    hr, hm = _import_glb(col, "aerospace_harness_cables.glb", "Hero_AvionicsHarness_Root", rkt_root)
    hr.location = Vector((0.0, 0.74, -0.10))
    hr.scale = Vector((0.48, 0.48, 0.48))
    for mo in hm:
        mo.name = f"Hero_{mo.name}"

    # 6. Four Real NASA Space Shuttle RCS Attitude Vernier Thrusters around stationary main fairing collar
    rcs_list: list[Any] = []
    for idx, az_deg in enumerate((-22.0, 202.0, 38.0, 142.0)):
        rr, rm = _import_glb(col, "nasa_rcs_thruster.glb", f"Hero_RCS_Root_{idx}", rkt_root)
        a = math.radians(az_deg)
        rr.location = Vector(((C.R_HULL + 0.015) * math.cos(a), (C.R_HULL + 0.015) * math.sin(a), 0.52))
        # Orient nozzle -Z pointing radially outward from hull
        out_dir = Vector((math.cos(a), math.sin(a), -0.18)).normalized()
        rr.rotation_euler = out_dir.to_track_quat("-Z", "Y").to_euler("XYZ")
        rr.scale = Vector((0.72, 0.72, 0.72))
        for mo in rm:
            mo.name = f"Hero_NASA_RCS_Thruster_{idx}"
            _assign_mat(mo, mats["bell_inconel_weathered"])
            rcs_list.append(mo)
    return {
        "thrust_frame": tf_m, "regulator": reg_m, "valves": valves,
        "gauges": gauges, "cryo_pipes": cryo_pipes, "harness": hm, "rcs": rcs_list,
    }


def _animate_rocket_mechanisms(
    rkt_root: Any,
    cut_info: dict[str, Any],
    pump_info: dict[str, Any],
    mats: dict[str, Any],
) -> None:
    """Animate orbital Beat-4 thrust acceleration, CNC cutaway door closure, turbopump spin & bell thermal glow."""
    # 1. Rocket orbital acceleration across Earth's horizon in Beat 4 (stationary f=1..1456, accelerating f=1456..1950)
    rkt_root.location = Vector((0.0, 0.0, 0.0))
    rkt_root.keyframe_insert("location", frame=1)
    rkt_root.keyframe_insert("location", frame=C.EV["newton_recoil_surge"])
    for f in range(C.EV["newton_recoil_surge"] + 6, C.TOTAL_FRAMES + 1, 6):
        rkt_root.location = Vector(C.rocket_orbital_offset(float(f)))
        rkt_root.keyframe_insert("location", frame=f)
    rkt_root.location = Vector(C.rocket_orbital_offset(float(C.TOTAL_FRAMES)))
    rkt_root.keyframe_insert("location", frame=C.TOTAL_FRAMES)

    # 2. Retractable CNC Fairing + Chamber Cutaway Door (100% SEALED Beats 1 & 4; cleanly retracted & hidden Beats 2-3)
    door_root = cut_info["door_root"]
    door_meshes = [cut_info["fairing_door"], cut_info["chamber_door"], cut_info["stencil_main"], *cut_info.get("door_extras", [])]
    door_frames = sorted(
        {1, C.EV["cutaway_open"] - 1, C.EV["cutaway_close"], C.TOTAL_FRAMES}
        | set(range(C.EV["cutaway_open"], C.EV["cutaway_open"] + 30, 2))
        | set(range(C.EV["cutaway_close"] - 28, C.EV["cutaway_close"] + 1, 2))
    )
    for f in door_frames:
        cs = C.cutaway_state(float(f))
        door_root.location = Vector((2.65 * cs, -0.14 * min(1.0, cs * 3.0), 0.0))
        door_root.keyframe_insert("location", frame=f)
    # Hide fully-retracted door during Beats 2-3 (f=244..1420) so zero stray geometry in peripheral shots
    for dm in door_meshes:
        SA.keyframe_visibility(dm, [(1, 243), (1421, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 3. Twin 36,000 RPM Turbopump Rotors + Front CNC Impeller Wheels
    for f in range(1, C.TOTAL_FRAMES + 1, 8):
        ang = C.propulsion_state(float(f))["turbopump_angle_rad"]
        for r_idx, rot in enumerate(pump_info["pump_rotors"]):
            sign = 1.0 if r_idx == 0 else -1.0
            rot.rotation_euler = Euler((0.0, 0.0, sign * ang), "XYZ")
            rot.keyframe_insert("rotation_euler", frame=f)
        for w_idx, whl in enumerate(cut_info["impeller_wheels"]):
            sign = 1.0 if w_idx == 0 else -1.0
            whl.rotation_euler = Euler((math.radians(90.0), sign * ang, 0.0), "XYZ")
            whl.keyframe_insert("rotation_euler", frame=f)
    for obj in pump_info["pump_rotors"] + cut_info["impeller_wheels"]:
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("rotation_euler",))

    # 4. Radiative Inconel Bell (0.0 Beat 2 -> 1.4..2.6 hot burn) & Copper Throat Glow (0.0 -> 1.2..2.4)
    glow_frames = sorted(set(range(1, C.TOTAL_FRAMES + 1, 12)) | set(C.QA_HERO_FRAMES) | {C.TOTAL_FRAMES})
    for f in glow_frames:
        ps = C.propulsion_state(float(f))
        bell_glow = 0.0 if (240 <= f <= 964) else min(2.6, 2.0 * ps["plume_power"] + 0.55 * ps["bell_supersonic"])
        cu_glow = 0.0 if (f <= 964) else min(2.4, 1.65 * ps["chamber_burn"] + 0.70 * ps["throat_choke"])
        _set_shader_val(mats["bell_inconel_outer"], "Bell_Heat_Glow", bell_glow, f)
        _set_shader_val(mats["copper_cooling_channels"], "Copper_Heat_Glow", cu_glow, f)


def build_hero_rocket_and_jet(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full Hero Orbital Upper-Stage Rocket, Beat-1 Comparison Jet Engine & all animations."""
    rkt_root = local_roots["rocket"]
    jet_root = local_roots["jet"]
    cut_info = CUT.build_rocket_cutaway_structures(col, mats, rkt_root)
    jet_info = _build_jet_comparison(col, mats, jet_root)
    bell_info = _build_rs25_bell(col, mats, rkt_root)
    pump_info = _build_turbopumps(col, mats, rkt_root)
    hw_info = _build_hardware_details(col, mats, rkt_root)
    _animate_rocket_mechanisms(rkt_root, cut_info, pump_info, mats)
    return {
        "rocket_root": rkt_root, "jet_root": jet_root,
        "cutaway": cut_info, "jet": jet_info, "bell": bell_info,
        "turbopumps": pump_info, "hardware": hw_info,
    }
