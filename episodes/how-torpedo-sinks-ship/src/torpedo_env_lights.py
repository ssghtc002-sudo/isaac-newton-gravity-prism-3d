"""torpedo_env_lights.py — Glare-Free Maritime Daylight Sun, Beat-1 Macro Rig & Blast Lights (V2.2, <= 170 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import torpedo_contract as C
import torpedo_mat_vfx as MV


def _aim_object(obj: Any, loc: tuple[float, float, float], tgt: tuple[float, float, float]) -> None:
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")


def _make_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float | None = None,
    spread_deg: float = 100.0, shape: str | None = None,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    ld.shape, ld.size = (shape or ("RECTANGLE" if sy is not None else "SQUARE")), float(sx)
    if sy is not None and ld.shape == "RECTANGLE":
        ld.size_y = float(sy)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    _aim_object(obj, loc, tgt)
    obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _make_point_light(col: Any, name: str, loc: tuple[float, float, float], energy: float, color: tuple[float, float, float], radius: float) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy, ld.color, ld.shadow_soft_size = float(energy), color, float(radius)
    obj = bpy.data.objects.new(name, ld)
    obj.location, obj.visible_camera = Vector(loc), False
    col.objects.link(obj)
    return obj


def _keyframe_b1_tracking_lights(
    key_l: Any, fill_l: Any, rim_l: Any, hull_l: Any, keel_crim_l: Any,
    flux_l: Any, keel_flux_l: Any, bay_l: Any, bay_in_l: Any,
) -> None:
    for f in sorted(set(range(1, 661, 15)) | {1, 244, 360, 396, 454, 495, 578, 636, 660}):
        tx, _, tz = C.torpedo_pose(float(f))["loc"]
        _aim_object(key_l, (tx + 2.0, -9.5, tz + 0.45), (tx + 0.4, 0.0, tz - 0.12))
        _aim_object(fill_l, (tx - 1.4, -6.4, tz - 1.4), (tx + 0.2, 0.0, tz))
        _aim_object(rim_l, (tx - 1.8, 9.5, tz + 0.45), (tx + 0.5, 0.0, tz - 0.12))
        _aim_object(hull_l, (tx + 2.0, -20.0, 2.0), (tx, -6.5, -1.0))
        _aim_object(keel_crim_l, (tx + 1.4, -10.8, -11.4), (tx + 1.2, -2.6, -6.9))
        for obj in (key_l, fill_l, rim_l, hull_l, keel_crim_l):
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)

    for obj, e_on in ((key_l, 720.0), (fill_l, 185.0), (rim_l, 880.0), (hull_l, 2600.0)):
        for f, e in ((1, e_on), (660, e_on), (661, 0.0), (C.TOTAL_FRAMES, 0.0)):
            obj.data.energy = e
            obj.data.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(obj.data, "CONSTANT", frames=(660, 661), data_paths=("energy",))

    # Beat-1B Crimson Keel Fill: strictly 0.0 during 0096/0270 (f<=360) -> warm curved red keel continuity on 0495!
    for f, e in ((1, 0.0), (360, 0.0), (415, 2200.0), (660, 2200.0), (661, 0.0), (C.TOTAL_FRAMES, 0.0)):
        keel_crim_l.data.energy = e
        keel_crim_l.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(keel_crim_l.data, "CONSTANT", frames=(660, 661), data_paths=("energy",))

    for f in sorted(set(range(388, 780, 6)) | {1, 388, 430, 454, 495, 622, 654, 740, 772, 776, C.TOTAL_FRAMES}):
        tx, _, tz = C.torpedo_pose(float(min(f, 772)))["loc"]
        open_u, flux_s = C.nose_cutaway_open(float(f)), C.magnetic_flux_strength(float(f))
        flux_l.location = Vector((tx + 1.74, -0.36, tz + 0.54))
        flux_l.keyframe_insert("location", frame=f)
        flux_l.data.energy = 26.0 * flux_s
        flux_l.data.keyframe_insert("energy", frame=f)
        _aim_object(keel_flux_l, (tx + 1.76, -0.65, C.SHIP_KEEL_Z - 1.05), (tx + 1.76, -0.15, C.SHIP_KEEL_Z + 0.10))
        keel_flux_l.keyframe_insert("location", frame=f)
        keel_flux_l.keyframe_insert("rotation_euler", frame=f)
        keel_flux_l.data.energy = 110.0 * flux_s
        keel_flux_l.data.keyframe_insert("energy", frame=f)
        _aim_object(bay_l, (tx + 1.66, -0.92, tz - 0.02), (tx + 1.66, 0.0, tz))
        bay_l.keyframe_insert("location", frame=f)
        bay_l.keyframe_insert("rotation_euler", frame=f)
        bay_l.data.energy = 46.0 * open_u
        bay_l.data.keyframe_insert("energy", frame=f)
        bay_in_l.location = Vector((tx + 1.72, -0.14, tz + 0.08))
        bay_in_l.keyframe_insert("location", frame=f)
        bay_in_l.data.energy = 14.0 * open_u
        bay_in_l.data.keyframe_insert("energy", frame=f)


def _keyframe_blast_lights(blast_l: Any, keel_bounce_l: Any) -> None:
    """V2.4: Recessed under-keel warm-amber blast & subtle deep-aqua subsea bounce (ZERO salmon-pink red-hull spotlight stains!)."""
    det_f, jet_f, snap_f = C.EV["warhead_detonate"], C.EV["water_hammer_jet"], C.EV["keel_snap"]
    dense = set(range(det_f - 2, det_f + 46, 2)) | set(range(jet_f - 6, jet_f + 92, 4))
    kfs = sorted(dense | set(range(det_f, 1880, 18)) | {1, det_f - 2, det_f, C.EV["bubble_heave_peak"], 1010, 1120, 1140, 1290, jet_f - 2, jet_f, 1440, 1620, 1700, snap_f, 1740, 1840, C.TOTAL_FRAMES})
    for f in kfs:
        ff = float(f)
        flash, bub, jet = C.detonation_flash_intensity(ff), C.gas_bubble_state(ff), C.water_hammer_jet_state(ff)
        if ff < float(jet_f - 4):
            fade_warm = 1.0 - C.smoothstep(935.0, 1060.0, ff)
            e = (54000.0 * flash + 8500.0 * bub["glow"]) * fade_warm
            col = (1.0, 0.40 + 0.10 * flash, 0.02 + 0.02 * flash) if flash > 0.16 else (1.0, 0.64, 0.18)
            cx, cy, cz = bub["center"] if bub["visible"] else C.DET_POS
            pos = (cx, 1.2, min(-11.8, cz - 1.2))
            cool_u = C.smoothstep(1080.0, 1210.0, ff)
            e_kb = (11500.0 * flash + 3600.0 * bub["glow"]) * fade_warm + 4200.0 * cool_u
            col_kb = (0.22, 0.68, 0.86) if cool_u > 0.18 else ((1.0, 0.42, 0.02) if flash > 0.2 else (0.58, 0.82, 0.90))
        elif ff < float(snap_f):
            # Subtle deep-aqua subsea fill strictly recessed beneath keel (Y=+1.8, Z<=-15.5) -> ZERO pink red-hull wash!
            churn_floor = 0.45 * C.smoothstep(1540.0, 1680.0, ff)
            inten = max(churn_floor, jet["intensity"])
            e, col = 5200.0 * inten, (0.20, 0.66, 0.86)
            e_kb, col_kb = 3200.0 * inten, (0.24, 0.70, 0.88)
            pos = (0.0, 1.8, min(-15.5, C.lerp(-18.5, -15.5, jet["intensity"])))
        else:
            # Post-snap recessed subsea cavitation bounce strictly behind/below severed keels (ZERO camera-side pink spot!)
            breach_u = C.smoothstep(float(snap_f), float(snap_f + 35), ff)
            e, col = 4600.0 * breach_u, (0.18, 0.64, 0.84)
            e_kb, col_kb = 3400.0 * breach_u, (0.22, 0.68, 0.86)
            pos = (0.0, 2.2, -16.8)
        blast_l.location = Vector(pos)
        blast_l.keyframe_insert("location", frame=f)
        blast_l.data.energy, blast_l.data.color = e, col
        blast_l.data.keyframe_insert("energy", frame=f)
        blast_l.data.keyframe_insert("color", frame=f)
        keel_bounce_l.data.energy, keel_bounce_l.data.color = e_kb, col_kb
        keel_bounce_l.data.keyframe_insert("energy", frame=f)
        keel_bounce_l.data.keyframe_insert("color", frame=f)


def build_subsea_lighting(col: Any) -> dict[str, Any]:
    """Crisp maritime daylight sun (Beats 2-4) + glare-free subsea fills (ALL large AREA lights visible_glossy=False!)."""
    sun_d = bpy.data.lights.new("Light_Subsea_Sun", type="SUN")
    sun_d.energy, sun_d.angle, sun_d.color = 3.2, math.radians(1.1), (0.86, 0.93, 1.0)
    sun_o = bpy.data.objects.new("Light_Subsea_Sun", sun_d)
    sun_o.rotation_euler = Vector((-0.34, 0.42, -0.84)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    col.objects.link(sun_o)
    for f, e, col_s in ((1, 3.2, (0.78, 0.90, 0.98)), (660, 3.2, (0.78, 0.90, 0.98)), (661, 5.2, (1.0, 0.96, 0.90)), (C.TOTAL_FRAMES, 5.2, (1.0, 0.96, 0.90))):
        sun_d.energy, sun_d.color = e, col_s
        sun_d.keyframe_insert("energy", frame=f)
        sun_d.keyframe_insert("color", frame=f)
    SA.set_fcurve_interp(sun_d, "CONSTANT", frames=(660, 661))

    b1_key = _make_area_light(col, "Light_B1_Macro_Key", (-24.0, -9.5, -7.50), (-25.0, 0.0, -8.15), 720.0, (0.68, 0.90, 1.0), 2.4, spread_deg=38.0)
    b1_fill = _make_area_light(col, "Light_B1_Macro_Fill", (-26.0, -6.4, -8.8), (-25.0, 0.0, -7.3), 185.0, (0.24, 0.58, 0.78), 5.2, spread_deg=110.0)
    b1_rim = _make_area_light(col, "Light_B1_Macro_Rim", (-27.0, 9.5, -7.50), (-25.0, 0.0, -8.15), 880.0, (0.42, 0.86, 1.0), 3.2, spread_deg=40.0)
    b1_hull = _make_area_light(col, "Light_B1_Hull_Caustic", (-23.0, -20.0, 2.0), (-25.0, -6.5, -1.0), 2600.0, (0.66, 0.86, 0.98), 20.0, 8.0, spread_deg=95.0)
    b1_keel_crim = _make_area_light(col, "Light_B1_Keel_CrimsonFill", (-7.4, -10.8, -11.4), (-7.6, -2.6, -6.9), 0.0, (0.96, 0.84, 0.76), 10.5, 4.2, spread_deg=72.0)
    ship_top = _make_area_light(col, "Light_Ship_Top_Caustic", (0.0, -8.0, 24.0), (0.0, 0.0, 2.0), 16000.0, (0.80, 0.88, 0.96), 112.0, 32.0, spread_deg=118.0)
    ship_fill = _make_area_light(col, "Light_Ship_Starboard_Fill", (0.0, -38.0, -10.5), (0.0, 0.0, -6.5), 62000.0, (0.36, 0.66, 0.82), 118.0, 28.0, spread_deg=118.0)
    ship_rim = _make_area_light(col, "Light_Ship_Abyssal_Rim", (0.0, 38.0, -6.5), (0.0, 0.0, -7.0), 20000.0, (0.28, 0.76, 0.96), 108.0, 24.0, spread_deg=105.0)

    for lo in (b1_key, b1_fill, b1_rim, b1_hull, b1_keel_crim, ship_top, ship_fill, ship_rim):
        lo.visible_glossy = False
        lo.visible_transmission = False
    for obj, e_b1, e_wide in ((ship_top, 5500.0, 16000.0), (ship_fill, 12000.0, 62000.0), (ship_rim, 5200.0, 20000.0)):
        for f, e in ((1, e_b1), (660, e_b1), (661, e_wide), (C.TOTAL_FRAMES, e_wide)):
            obj.data.energy = e
            obj.data.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(obj.data, "CONSTANT", frames=(660, 661), data_paths=("energy",))

    flux_l = _make_point_light(col, "Light_Magnetic_Flux", (0.0, -0.36, C.TORPEDO_DET_Z), 0.0, (0.06, 0.78, 1.0), 0.25)
    keel_flux_l = _make_area_light(col, "Light_Magnetic_KeelBounce", (0.0, -0.65, C.SHIP_KEEL_Z - 1.05), (0.0, -0.15, C.SHIP_KEEL_Z + 0.10), 0.0, (0.04, 0.84, 1.0), 1.35, spread_deg=52.0, shape="DISK")
    bay_l = _make_area_light(col, "Light_Nose_Cutaway_Key", (0.0, -0.92, C.TORPEDO_DET_Z), (0.0, 0.0, C.TORPEDO_DET_Z), 0.0, (1.0, 0.88, 0.70), 0.65, 0.24, spread_deg=40.0)
    bay_in_l = _make_point_light(col, "Light_Nose_Cutaway_Rim", (0.0, -0.14, C.TORPEDO_DET_Z), 0.0, (1.0, 0.80, 0.52), 0.06)
    blast_l = _make_point_light(col, "Light_Detonation_Blast", (0.0, 1.2, -12.0), 0.0, (1.0, 0.42, 0.02), 3.0)
    blast_l.data.use_nodes = True
    bnt = blast_l.data.node_tree
    bem = next((n for n in bnt.nodes if n.type == "EMISSION"), None)
    if bem is not None:
        bg = bnt.nodes.new("ShaderNodeNewGeometry")
        bsep = bnt.nodes.new("ShaderNodeSeparateXYZ")
        bnt.links.new(bg.outputs["Incoming"], bsep.inputs["Vector"])
        bnt.links.new(MV.map_range(bnt, bsep.outputs["Z"], -0.88, -0.35, 0.08, 1.0, "SMOOTHSTEP"), bem.inputs["Strength"])
    keel_bounce_l = _make_area_light(col, "Light_Keel_BlastBounce", (0.0, 1.4, -16.2), (0.0, 0.8, -8.5), 0.0, (1.0, 0.42, 0.02), 14.0, 6.0, spread_deg=62.0)
    for lo in (flux_l, keel_flux_l, keel_bounce_l, blast_l):
        lo.visible_glossy = False
        lo.visible_transmission = False
    for lo in (bay_l, bay_in_l):
        lo.visible_glossy = True
    _keyframe_b1_tracking_lights(b1_key, b1_fill, b1_rim, b1_hull, b1_keel_crim, flux_l, keel_flux_l, bay_l, bay_in_l)
    _keyframe_blast_lights(blast_l, keel_bounce_l)
    return {"sun": sun_o, "b1_key": b1_key, "b1_fill": b1_fill, "b1_rim": b1_rim, "b1_hull": b1_hull,
            "b1_keel_crim": b1_keel_crim, "ship_top": ship_top, "ship_fill": ship_fill, "ship_rim": ship_rim,
            "magnetic_flux": flux_l, "keel_flux": keel_flux_l, "bay_key": bay_l,
            "detonation_blast": blast_l, "keel_bounce": keel_bounce_l}
