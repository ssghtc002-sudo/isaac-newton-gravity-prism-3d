"""hero_rocket_vfx.py — Cryogenic Fluids, 3,300C Chamber Plasma, Vacuum Plume & Newton Vectors (S2-28, <= 350 lines).

All 13 active VFX shaders bound strictly to local roots passed into `rocket_materials.build_materials(local_roots)`:
- Translucent `-183C` LOX & golden RP-1 cryogenic liquids + frosted vapor wisps
- Beat-1A/1B air-breathing jet engine sputtering & choking flameout exhaust
- High-pressure dual-propellant injector shower spray & `3,300C` AgX molten chamber plasma + dynamic fire light
- Diegetic chamber isotropic pressure arrows, hourglass throat choke arrows & opposing Action/Reaction Newton vectors
- Wide under-expanded vacuum bell exhaust plume + blazing Mach-diamond core + RCS cold-gas attitude puffs.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import rocket_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj

def _finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    me = bpy.data.meshes.new(name + "_Mesh")
    me.materials.append(mat)  # Blender 5.3 rule: append material BEFORE bm.to_mesh()!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    return _link(col, obj, parent)

def _set_val(mat: Any, node_name: str, value: float, frame: int) -> None:
    if mat is None or not mat.use_nodes:
        return
    nd = mat.node_tree.nodes.get(node_name)
    if nd is not None and nd.type == "VALUE":
        nd.outputs[0].default_value = float(value)
        nd.outputs[0].keyframe_insert("default_value", frame=frame)

def _open_lathe(
    name: str, profile_zr: list[tuple[float, float]], segs: int, mat: Any, col: Any, parent: Any,
    *, cap_top: bool = False, cap_bot: bool = False,
) -> Any:
    """Build a smooth open-ended (or optionally capped) revolved lathe shell (`profile_zr` = `(z, r)`)."""
    bm, rings = bmesh.new(), []
    for z, r in profile_zr:
        rings.append([bm.verts.new((r * math.cos(2.0 * math.pi * i / float(segs)), r * math.sin(2.0 * math.pi * i / float(segs)), z)) for i in range(segs)])
    for k in range(len(rings) - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i]))
    if cap_bot and rings:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and rings:
        bm.faces.new(rings[-1])
    return _finish_vfx_mesh(name, bm, mat, col, parent)

def _add_arrow_to_bm(bm: Any, start: Vector, end: Vector, shaft_r: float, head_r: float, head_len: float) -> None:
    """Append a sleek smooth 3D volumetric vector arrow from `start` to `end` into `bm`."""
    vec = end - start
    if vec.length < 1e-4:
        return
    hlen = min(head_len, vec.length * 0.48)
    slen = max(1e-4, vec.length - hlen)
    rot_m = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    ret_s = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=shaft_r, radius2=shaft_r * 0.92, depth=slen)
    for v in ret_s["verts"]:
        v.co = start + (rot_m @ Vector((v.co.x, v.co.y, v.co.z + slen * 0.5)))
    ret_h = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=head_r, radius2=0.002, depth=hlen)
    for v in ret_h["verts"]:
        v.co = start + (rot_m @ Vector((v.co.x, v.co.y, slen + v.co.z + hlen * 0.5)))


def _build_cryo_fluids_and_vapor(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Build jewel RP-1 & `-183C` LOX fluids + tight LOX-only vapor sleeve & micro-clustered frost crystals."""
    fuel_body = _open_lathe("VFX_RP1_Fuel_Body", [(2.96, 0.34), (3.08, 0.72), (3.22, 0.855), (4.18, 0.855), (4.24, 0.84)], 48, mats["rp1_fuel_liquid"], col, rkt_root, cap_top=True, cap_bot=True)
    lox_body = _open_lathe("VFX_LOX_Liquid_Body", [(0.86, 0.34), (0.98, 0.72), (1.12, 0.855), (2.28, 0.855), (2.34, 0.84)], 48, mats["lox_liquid"], col, rkt_root, cap_top=True, cap_bot=True)

    lox_vapor = _open_lathe("VFX_Cryo_Frost_Vapor", [(0.74, 0.985), (1.15, 1.030), (1.75, 1.045), (2.30, 1.015)], 36, mats["cryo_frost_vapor"], col, rkt_root)
    SA.keyframe_visibility(lox_vapor, [(213, 964)], total_frames=C.TOTAL_FRAMES)

    # Tight vapor sleeve strictly around right LOX feedline/pump (X=+0.58, r=0.16..0.24m, clear of center gauge & chamber!)
    inj_vapor = _open_lathe("VFX_Injector_Cryo_Vapor", [(-0.62, 0.16), (-0.40, 0.22), (-0.15, 0.24), (0.14, 0.21), (0.44, 0.16)], 32, mats["cryo_frost_vapor"], col, rkt_root)
    inj_vapor.location = Vector((0.58, 0.04, 0.0))
    SA.keyframe_visibility(inj_vapor, [(213, 1080)], total_frames=C.TOTAL_FRAMES)

    # Micro-clustered frost crystals (3x smaller: sz=0.0025..0.0055m) tightly within 0.04..0.12m of LOX frost rim & LOX line
    cryst_root = bpy.data.objects.new("VFX_CryoCrystals_Root", None)
    cryst_root.rotation_mode = "XYZ"
    _link(col, cryst_root, rkt_root)
    bm = bmesh.new()
    for i in range(128):
        ang = i * 2.3999632
        if i < 68:  # Right LOX feedline & pump sleeve ONLY (X~+0.58..+0.78, Z=-0.56..+0.46)
            u = i / 67.0
            z = -0.56 + u * 1.02
            px = 0.60 + 0.18 * C.smoothstep(-0.20, 0.25, z)
            rad = 0.045 + 0.072 * ((i * 7) % 11) / 10.0
            cx, cy = px + rad * math.cos(ang), 0.04 + rad * math.sin(ang)
            sz = 0.0025 + 0.0028 * ((i * 5) % 7) / 6.0
        else:  # Front LOX tank cutaway frost rim ONLY (r=0.96..1.05 inside hull R=1.15, Z=0.92..2.26)
            u = (i - 68) / 59.0
            z = 0.92 + u * 1.34
            rim_a = math.radians(-146.0 + 112.0 * ((i * 13) % 29) / 28.0)
            rad = 0.96 + 0.085 * ((i * 3) % 7) / 6.0
            cx, cy = rad * math.cos(rim_a), rad * math.sin(rim_a)
            sz = 0.0028 + 0.0027 * ((i * 3) % 5) / 4.0
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=sz)
        rot_c = Euler((ang * 0.7, ang * 1.1, ang * 0.4), "XYZ").to_matrix()
        for v in ret["verts"]:
            v.co = Vector((cx, cy, z)) + (rot_c @ Vector((v.co.x * 1.35, v.co.y * 0.60, v.co.z * 1.15)))
    cryo_crystals = _finish_vfx_mesh("VFX_Cryo_Frost_Crystals", bm, mats["cryo_frost_crystals"], col, cryst_root)
    SA.keyframe_visibility(cryo_crystals, [(213, 1080)], total_frames=C.TOTAL_FRAMES)
    return {"fuel_body": fuel_body, "lox_body": lox_body, "lox_vapor": lox_vapor, "inj_vapor": inj_vapor, "cryo_crystals": cryo_crystals, "cryst_root": cryst_root}


def _build_jet_flameout_vfx(col: Any, mats: dict[str, Any], jet_sub: Any) -> dict[str, Any]:
    """Build Beat-1A vivid dying molten-orange jet sputter puff & nozzle firelight (hidden f=110+)."""
    prof = [(-0.82, 0.14), (-1.02, 0.21), (-1.30, 0.23), (-1.62, 0.17), (-1.85, 0.06)]
    jet_plume = _open_lathe("VFX_Jet_Flameout_Plume", prof, 36, mats["jet_flameout_sparks"], col, jet_sub)
    SA.keyframe_visibility(jet_plume, [(1, 109)], total_frames=C.TOTAL_FRAMES)
    ld = bpy.data.lights.new("VFX_Jet_Sputter_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.42, 0.06), 0.14, 0.0
    jet_light = bpy.data.objects.new("VFX_Jet_Sputter_Light", ld)
    jet_light.location = Vector((0.0, 0.0, -0.88))
    _link(col, jet_light, jet_sub)
    return {"jet_plume": jet_plume, "jet_light": jet_light}


def _build_chamber_and_injector_vfx(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, Any]:
    """Build 14 slender atomization propellant jet cones, high-contrast 3,300C plasma & sleek non-overlapping arrows."""
    # 1. 14 slender vertical downward-fanning translucent atomization jet cones from copper injector nozzles (Z=-0.74..-1.30m)
    bm_j = bmesh.new()
    segs = 12
    z_steps = (-0.74, -0.84, -0.96, -1.10, -1.22, -1.30)
    for ring_r, n_noz, r_bot in ((0.13, 6, 0.042), (0.27, 8, 0.050)):
        for j in range(n_noz):
            a = 2.0 * math.pi * (j + 0.35) / float(n_noz)
            x0, y0 = ring_r * math.cos(a), ring_r * math.sin(a)
            rings = []
            for k, z in enumerate(z_steps):
                u = k / float(len(z_steps) - 1)
                rc = 0.013 + (r_bot - 0.013) * (u ** 0.82)
                cx, cy = x0 * (1.0 - 0.18 * u), y0 * (1.0 - 0.18 * u)
                rings.append([bm_j.verts.new((cx + rc * math.cos(2.0 * math.pi * s / segs), cy + rc * math.sin(2.0 * math.pi * s / segs), z)) for s in range(segs)])
            for k in range(len(rings) - 1):
                for s in range(segs):
                    s2 = (s + 1) % segs
                    bm_j.faces.new((rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s]))
    inj_spray = _finish_vfx_mesh("VFX_Injector_Spray_Mist", bm_j, mats["injector_spray_mist"], col, rkt_root)
    SA.keyframe_visibility(inj_spray, [(775, 1446)], total_frames=C.TOTAL_FRAMES)

    # 2. High-subdivision organic 3,300C combustion chamber plasma (`Z = -1.55..-0.76m`, strictly inside R=0.40m)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        wob = 1.0 + 0.08 * math.sin(5.2 * x + 3.7 * z) * math.cos(4.8 * y - 2.9 * z)
        r_z = (0.37 if z > -0.35 else max(0.13, 0.37 * (1.0 + (z + 0.35) * 0.90))) * wob
        v.co = Vector((x * r_z, y * r_z, C.CHAMBER_CENTER_Z - 0.04 + z * 0.38))
    plasma = _finish_vfx_mesh("VFX_Chamber_Plasma_3300C", bm, mats["chamber_plasma_3300c"], col, rkt_root)
    SA.keyframe_visibility(plasma, [(955, 1450)], total_frames=C.TOTAL_FRAMES)

    ld = bpy.data.lights.new("VFX_Chamber_Fire_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.46, 0.10), 0.24, 0.0
    ch_light = bpy.data.objects.new("VFX_Chamber_Fire_Light", ld)
    ch_light.location = Vector((0.0, -0.06, C.CHAMBER_CENTER_Z))
    _link(col, ch_light, rkt_root)

    # 3. Sleek 100% NON-OVERLAPPING Chamber Pressure Arrows (`shaft_r=0.013, head_r=0.032`)
    bm_p = bmesh.new()
    for sx in (-1.0, 1.0):
        for cz in (-1.04, -1.26):
            _add_arrow_to_bm(bm_p, Vector((sx * 0.24, -0.26, cz)), Vector((sx * 0.43, -0.26, cz)), 0.013, 0.032, 0.070)
    for ux in (-0.15, 0.0, 0.15):
        _add_arrow_to_bm(bm_p, Vector((ux, -0.26, -0.92)), Vector((ux, -0.26, -0.70)), 0.013, 0.032, 0.070)
    press_arrows = _finish_vfx_mesh("VFX_Chamber_Pressure_Arrows", bm_p, mats["chamber_pressure_arrows"], col, rkt_root)
    SA.keyframe_visibility(press_arrows, [(1000, 1275)], total_frames=C.TOTAL_FRAMES)

    # 4. Sleek NON-OVERLAPPING Converging Hourglass Throat Choke Arrows (`Z=-1.34..-1.90m`)
    bm_t = bmesh.new()
    _add_arrow_to_bm(bm_t, Vector((-0.24, -0.22, -1.34)), Vector((-0.09, -0.22, -1.76)), 0.013, 0.032, 0.074)
    _add_arrow_to_bm(bm_t, Vector((0.00, -0.24, -1.34)), Vector((0.00, -0.24, -1.90)), 0.014, 0.034, 0.080)
    _add_arrow_to_bm(bm_t, Vector((0.24, -0.22, -1.34)), Vector((0.09, -0.22, -1.76)), 0.013, 0.032, 0.074)
    throat_arrows = _finish_vfx_mesh("VFX_Throat_Choke_Arrows", bm_t, mats["throat_choke_arrows"], col, rkt_root)
    SA.keyframe_visibility(throat_arrows, [(1085, 1445)], total_frames=C.TOTAL_FRAMES)

    return {"injector_spray": inj_spray, "chamber_plasma": plasma, "chamber_light": ch_light, "pressure_arrows": press_arrows, "throat_arrows": throat_arrows}


def _build_vacuum_plume_and_newton_vectors(
    col: Any, mats: dict[str, Any], rkt_root: Any, plume_root: Any,
) -> dict[str, Any]:
    """Build convex parabolic vacuum plume, tapered Mach-diamond core, centered X=0 dome arrow & Beat 4 vectors."""
    # Curved parabolic Prandtl-Meyer vacuum bell expansion (NOT a ruler-straight cone!)
    outer_prof = [
        (z - C.THROAT_Z, r) for z, r in (
            (-1.78, 0.21), (-2.30, 0.46), (-2.88, 0.70), (-3.40, 0.89),
            (-3.95, 1.24), (-4.65, 1.66), (-5.50, 2.08), (-6.50, 2.44),
            (-7.70, 2.74), (-9.10, 2.94), (-10.50, 3.04), (-11.80, 3.08),
        )
    ]
    plume_outer = _open_lathe("VFX_Vacuum_Plume_Outer", outer_prof, 64, mats["vacuum_plume_outer"], col, plume_root)
    plume_outer.location = Vector((0.0, 0.0, C.THROAT_Z))

    core_prof = [
        (z - C.THROAT_Z, r) for z, r in (
            (-1.68, 0.17), (-2.25, 0.34), (-2.95, 0.50), (-3.55, 0.58),
            (-4.60, 0.56), (-5.80, 0.44), (-6.90, 0.28), (-7.70, 0.12), (-8.30, 0.03),
        )
    ]
    plume_core = _open_lathe("VFX_Vacuum_Plume_Core", core_prof, 48, mats["vacuum_plume_core"], col, plume_root)
    plume_core.location = Vector((0.0, 0.0, C.THROAT_Z))

    ld = bpy.data.lights.new("VFX_Plume_Glow_Light", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.56, 0.22), 0.75, 2200.0
    plume_light = bpy.data.objects.new("VFX_Plume_Glow_Light", ld)
    plume_light.location = Vector((0.0, -0.25, -4.15))
    _link(col, plume_light, plume_root)

    # Beat 4 opposing Newton Action (exhaust down) & Reaction (thrust up) vectors
    bm_act = bmesh.new()
    _add_arrow_to_bm(bm_act, Vector((1.48, -0.10, -3.45)), Vector((1.48, -0.10, -6.20)), 0.056, 0.145, 0.44)
    action_arrow = _finish_vfx_mesh("VFX_Newton_Action_Arrow", bm_act, mats["newton_action_arrow"], col, plume_root)
    SA.keyframe_visibility(action_arrow, [(1452, 1740)], total_frames=C.TOTAL_FRAMES)

    bm_react = bmesh.new()
    _add_arrow_to_bm(bm_react, Vector((-1.48, -0.10, 0.85)), Vector((-1.48, -0.10, 3.65)), 0.056, 0.145, 0.44)
    reaction_arrow = _finish_vfx_mesh("VFX_Newton_Reaction_Arrow", bm_react, mats["newton_reaction_arrow"], col, rkt_root)
    SA.keyframe_visibility(reaction_arrow, [(1452, 1740)], total_frames=C.TOTAL_FRAMES)

    # Centered X=0.0 upward Newton dome Reaction arrow (clear of pressure gauge seated at Z=-0.20!)
    bm_dome = bmesh.new()
    _add_arrow_to_bm(bm_dome, Vector((0.0, -0.44, -0.66)), Vector((0.0, -0.44, -0.36)), 0.022, 0.052, 0.10)
    dome_arrow = _finish_vfx_mesh("VFX_Newton_Dome_Reaction_Arrow", bm_dome, mats["newton_reaction_arrow"], col, rkt_root)
    SA.keyframe_visibility(dome_arrow, [(1105, 1445)], total_frames=C.TOTAL_FRAMES)

    rcs_puffs: list[Any] = []
    for idx, az_deg in enumerate((-22.0, 202.0)):
        a = math.radians(az_deg)
        out_dir = Vector((math.cos(a), math.sin(a), -0.18)).normalized()
        puff = _open_lathe(f"VFX_RCS_Puff_{idx}", [(-0.20, 0.04), (-0.45, 0.11), (-0.82, 0.21), (-1.18, 0.29), (-1.45, 0.34)], 28, mats["rcs_coldgas_puff"], col, rkt_root)
        puff.location = Vector(((C.R_HULL + 0.015) * math.cos(a), (C.R_HULL + 0.015) * math.sin(a), 0.52))
        puff.rotation_mode = "XYZ"
        puff.rotation_euler = out_dir.to_track_quat("-Z", "Y").to_euler("XYZ")
        SA.keyframe_visibility(puff, [(140, 208), (1685, 1875)], total_frames=C.TOTAL_FRAMES)
        rcs_puffs.append(puff)

    return {"plume_outer": plume_outer, "plume_core": plume_core, "plume_light": plume_light, "action_arrow": action_arrow, "reaction_arrow": reaction_arrow, "dome_arrow": dome_arrow, "rcs_puffs": rcs_puffs}


def _animate_vfx_shaders_and_lights(
    mats: dict[str, Any], cryo_info: dict[str, Any], jet_fx: dict[str, Any], ch_info: dict[str, Any], pl_info: dict[str, Any],
) -> None:
    """Keyframe all 15 VFX shaders, dynamic parabolic vacuum plume, Mach-diamond flutter & calibrated lights."""
    ch_light, pl_light, jet_light = ch_info["chamber_light"].data, pl_info["plume_light"].data, jet_fx["jet_light"].data
    pl_outer, pl_core, cryst_root = pl_info["plume_outer"], pl_info["plume_core"], cryo_info["cryst_root"]

    frames = sorted(set(range(1, C.TOTAL_FRAMES + 1, 6)) | set(range(965, C.TOTAL_FRAMES + 1, 4)) | {1, C.TOTAL_FRAMES} | {v for v in C.EV.values() if 1 <= v <= C.TOTAL_FRAMES} | set(C.QA_HERO_FRAMES))
    for f in frames:
        t = f / float(C.FPS)
        ps = C.propulsion_state(float(f))

        _set_val(mats["lox_liquid"], "LOX_Flow_Phase", t * (0.45 + 1.40 * ps["cryo_flow"]), f)
        _set_val(mats["lox_liquid"], "LOX_Glow_Strength", 0.28 + 0.22 * ps["cryo_flow"], f)
        _set_val(mats["rp1_fuel_liquid"], "Fuel_Flow_Phase", t * (0.38 + 1.25 * ps["cryo_flow"]), f)
        _set_val(mats["rp1_fuel_liquid"], "Fuel_Glow_Strength", 0.26 + 0.18 * ps["cryo_flow"], f)
        _set_val(mats["cryo_frost_vapor"], "Vapor_Phase", -t * 1.05, f)
        cryo_vis = max(0.0, 1.0 - C.smoothstep(945.0, 1070.0, float(f)))
        _set_val(mats["cryo_frost_vapor"], "Cryo_Vapor_Alpha", 0.24 * (0.50 + 0.50 * ps["cryo_flow"]) * cryo_vis, f)
        _set_val(mats["cryo_frost_crystals"], "Cryo_Crystal_Strength", (1.2 + 0.6 * ps["cryo_flow"] + 0.4 * ps["injector_spray"]) * cryo_vis, f)
        cryst_root.location = Vector((0.0, 0.0, -0.025 * math.sin(t * 2.4) - 0.03 * ps["injector_spray"]))
        cryst_root.keyframe_insert("location", frame=f)

        sputter = (0.85 + 0.15 * math.sin(f * 0.65 - 29.6)) * max(0.0, 1.0 - ps["jet_flameout"]) * (1.0 if f <= 109 else 0.0)
        _set_val(mats["jet_flameout_sparks"], "Jet_Sputter_Phase", t * 6.5, f)
        _set_val(mats["jet_flameout_sparks"], "Jet_Flame_Strength", 17.5 * sputter, f)
        jet_light.energy = 240.0 * sputter
        jet_light.keyframe_insert("energy", frame=f)

        _set_val(mats["injector_spray_mist"], "Injector_Phase", t * 7.2, f)
        _set_val(mats["injector_spray_mist"], "Injector_Strength", 3.4 * ps["injector_spray"], f)
        ch_flick = 0.94 + 0.06 * math.sin(t * 31.0) + 0.03 * math.cos(t * 53.0)
        _set_val(mats["chamber_plasma_3300c"], "Chamber_Phase", t * 7.8, f)
        _set_val(mats["chamber_plasma_3300c"], "Chamber_Intensity", 10.5 * ps["chamber_burn"] * ch_flick, f)
        ch_light.energy = 1050.0 * ps["chamber_burn"] * ch_flick
        ch_light.keyframe_insert("energy", frame=f)

        _set_val(mats["chamber_pressure_arrows"], "Pressure_Phase", -t * 4.5, f)
        _set_val(mats["chamber_pressure_arrows"], "Pressure_Arrow_Strength", 5.4 * ps["chamber_burn"], f)
        _set_val(mats["throat_choke_arrows"], "Throat_Phase", t * 6.0, f)
        _set_val(mats["throat_choke_arrows"], "Throat_Arrow_Strength", 6.0 * ps["throat_choke"], f)
        _set_val(mats["newton_action_arrow"], "Action_Phase", t * 5.5, f)
        _set_val(mats["newton_action_arrow"], "Action_Arrow_Strength", 6.4 * ps["bell_supersonic"], f)
        _set_val(mats["newton_reaction_arrow"], "Reaction_Phase", -t * 5.5, f)
        _set_val(mats["newton_reaction_arrow"], "Reaction_Arrow_Strength", (5.8 if f <= 1450 else 6.6) * ps["newton_dome_push"], f)

        pwr, b_exp = ps["plume_power"], ps["bell_supersonic"]
        pl_flick = 0.94 + 0.07 * math.sin(t * 27.0) + 0.04 * math.cos(t * 47.0)
        _set_val(mats["vacuum_plume_outer"], "Plume_Phase", t * 12.8, f)
        _set_val(mats["vacuum_plume_outer"], "Plume_Intensity", 1.05 * pwr * pl_flick, f)
        _set_val(mats["vacuum_plume_core"], "Plume_Core_Phase", t * 15.5, f)
        _set_val(mats["vacuum_plume_core"], "Plume_Diamond_Flutter", 0.22 * math.sin(t * 24.0) + 0.10 * math.cos(t * 43.0), f)
        _set_val(mats["vacuum_plume_core"], "Plume_Core_Strength", 13.0 * pwr * pl_flick, f)
        pl_light.energy = 3200.0 * pwr * pl_flick
        pl_light.keyframe_insert("energy", frame=f)

        o_xy = (0.88 + 0.14 * pwr + 0.07 * b_exp) * (1.0 + 0.036 * math.sin(t * 23.0) + 0.018 * math.cos(t * 39.0))
        o_z = (0.78 + 0.30 * pwr + 0.08 * b_exp) * (1.0 + 0.045 * math.sin(t * 18.0 + 0.7))
        c_xy = (0.84 + 0.18 * pwr + 0.05 * b_exp) * (1.0 + 0.046 * math.sin(t * 31.0 + 1.1) + 0.022 * math.cos(t * 51.0))
        c_z = (0.80 + 0.28 * pwr + 0.10 * b_exp) * (1.0 + 0.054 * math.sin(t * 26.0 + 0.4))
        pl_outer.scale, pl_core.scale = Vector((o_xy, o_xy, o_z)), Vector((c_xy, c_xy, c_z))
        pl_outer.keyframe_insert("scale", frame=f)
        pl_core.keyframe_insert("scale", frame=f)

        rcs_pulse = 1.0 if (145 <= f <= 205 or 1690 <= f <= 1870) else 0.0
        _set_val(mats["rcs_coldgas_puff"], "RCS_Puff_Strength", 3.5 * rcs_pulse, f)

    SA.keyframe_visibility(pl_outer, [(1, 240), (965, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(pl_core, [(1, 240), (965, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)


def build_rocket_vfx(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], hero_info: dict[str, Any],
) -> dict[str, Any]:
    """Build and animate all cryogenic, combustion, vacuum plume, Newton arrow & RCS VFX."""
    rkt_root, plume_root, jet_sub = local_roots["rocket"], local_roots["plume"], hero_info["jet"]["jet_sub"]
    cryo = _build_cryo_fluids_and_vapor(col, mats, rkt_root)
    jet_fx = _build_jet_flameout_vfx(col, mats, jet_sub)
    chamber_fx = _build_chamber_and_injector_vfx(col, mats, rkt_root)
    plume_fx = _build_vacuum_plume_and_newton_vectors(col, mats, rkt_root, plume_root)
    _animate_vfx_shaders_and_lights(mats, cryo, jet_fx, chamber_fx, plume_fx)
    return {"cryo": cryo, "jet_fx": jet_fx, "chamber_fx": chamber_fx, "plume_fx": plume_fx}
