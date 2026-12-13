"""hero_jet_airframe.py — Polished F/A-18E Super Hornet, Clean Axial Radome, Nose Wheel Well & Hinged Gear Retraction (Ep #16, <= 210 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import catapult_contract as C
import studio_animation as SA

GEAR_SHIFT_X = -0.30  # Shifts raw nose axle (Y=+5.20) to exact local X=+4.90 (C.JET_NOSE_OFFSET_X)
BELLY_LIFT_Z = 1.15
_RADOME_CUT_Y = 7.46


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _polish_fa18_airframe(col: Any, mesh_obj: Any, mats: dict[str, Any]) -> Any:
    """Weld seams, bisect clean axial radome cutoff, separate smooth SUBSURF blown canopy & add 34-deg fuselage EDGE_SPLIT."""
    air_map = {
        "FA18_Airframe_NavalGrey": mats["jet_airframe_grey"],
        "FA18_Canopy_TintedGlass": mats["jet_canopy_glass"],
        "FA18_Exhaust_Nozzles_Titanium": mats["jet_nozzle_titanium"],
        "FA18_Intake_Radome_Dark": mats["jet_radome_dark"],
    }
    air_idx, can_idx, rad_idx = 0, 1, 3
    for i, sl in enumerate(mesh_obj.material_slots):
        if sl.name == "FA18_Airframe_NavalGrey": air_idx = i
        elif sl.name == "FA18_Canopy_TintedGlass": can_idx = i
        elif sl.name == "FA18_Intake_Radome_Dark": rad_idx = i
        mesh_obj.data.materials[i] = air_map.get(sl.name, mats["jet_airframe_grey"])

    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0025)

    # Extract canopy faces into a dedicated smooth SUBSURF blown optical glass dome (zero faceted EDGE_SPLIT!)
    can_faces = [f for f in bm.faces if f.material_index == can_idx]
    can_obj = None
    if can_faces:
        bm_c = bmesh.new()
        vmap: dict[int, Any] = {}
        for f in can_faces:
            nv = []
            for v in f.verts:
                if v.index not in vmap:
                    vmap[v.index] = bm_c.verts.new(v.co)
                nv.append(vmap[v.index])
            try:
                bm_c.faces.new(nv)
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm_c, verts=list(bm_c.verts), dist=0.004)
        bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces))
        me_c = bpy.data.meshes.new("Hero_FA18_CanopyGlass_Mesh")
        me_c.materials.append(mats["jet_canopy_glass"])
        bm_c.to_mesh(me_c); bm_c.free()
        for p in me_c.polygons:
            p.use_smooth = True
        can_obj = bpy.data.objects.new("Hero_FA18_CanopyGlass", me_c)
        can_obj.visible_shadow = False
        sub = can_obj.modifiers.new("Canopy_SmoothSubsurf", "SUBSURF")
        sub.levels, sub.render_levels = 1, 2
        _link(col, can_obj, mesh_obj)
        bmesh.ops.delete(bm, geom=can_faces, context="FACES")

    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        plane_co=Vector((0.0, _RADOME_CUT_Y, 0.0)),
        plane_no=Vector((0.0, 1.0, 0.0)),
    )
    for f in bm.faces:
        if f.material_index in (air_idx, rad_idx):
            f.material_index = rad_idx if f.calc_center_median().y > _RADOME_CUT_Y else air_idx
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh_obj.data); bm.free()
    for p in mesh_obj.data.polygons:
        p.use_smooth = True
    mesh_obj.data.update()
    es = mesh_obj.modifiers.new("FA18_EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(34.0)
    return can_obj


def _build_cockpit_interior(col: Any, mats: dict[str, Any], ab_root: Any, make_box: Callable[..., Any], make_cyl: Callable[..., Any]) -> None:
    """Detailed cockpit tub, Martin-Baker ejection seat, pilot helmet, glare shield & HUD visible through blown canopy."""
    dk_m, gry_m, yw_m, ch_m = mats["wheel_well_dark"], mats["jet_radome_dark"], mats["holdback_band_yellow"], mats["gear_oleo_chrome"]
    make_box(col, "Hero_FA18_CockpitTub", (1.60, 4.85, -0.34, 0.34, 2.26, 2.66), dk_m, ab_root, bevel_w=0.03)
    make_box(col, "Hero_FA18_GlareShield", (3.88, 5.10, -0.32, 0.32, 2.62, 2.80), gry_m, ab_root, bevel_w=0.025)
    make_box(col, "Hero_FA18_SeatBack", (2.48, 2.82, -0.20, 0.20, 2.64, 3.14), dk_m, ab_root, bevel_w=0.02)
    make_box(col, "Hero_FA18_SeatHeadrest", (2.54, 2.78, -0.15, 0.15, 3.12, 3.24), yw_m, ab_root, bevel_w=0.015)
    make_box(col, "Hero_FA18_PilotShoulders", (2.78, 3.14, -0.22, 0.22, 2.68, 2.90), gry_m, ab_root, bevel_w=0.035)
    # Smooth aviator flight helmet + smoked visor silhouette
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.132)
    me = bpy.data.meshes.new("Hero_FA18_PilotHelmet_Mesh")
    me.materials.append(mats["gear_strut_white"])
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    helm = bpy.data.objects.new("Hero_FA18_PilotHelmet", me)
    helm.location = (2.96, 0.0, 3.04)
    _link(col, helm, ab_root)
    make_box(col, "Hero_FA18_PilotVisor", (3.02, 3.11, -0.095, 0.095, 2.99, 3.09), dk_m, ab_root, bevel_w=0.015)
    # Canopy windscreen bow arch + HUD combiner frame
    make_cyl(col, "Hero_FA18_HudPostL", (4.30, 0.09, 2.78), (4.42, 0.09, 3.00), 0.010, 0.010, ch_m, ab_root, segs=10)
    make_cyl(col, "Hero_FA18_HudPostR", (4.30, -0.09, 2.78), (4.42, -0.09, 3.00), 0.010, 0.010, ch_m, ab_root, segs=10)
    hud = make_box(col, "Hero_FA18_HudGlass", (4.35, 4.37, -0.09, 0.09, 2.82, 3.00), mats["jet_canopy_glass"], ab_root, bevel_w=0.002)
    hud.rotation_euler = Euler((0.0, math.radians(-32.0), 0.0), "XYZ")
    hud.visible_shadow = False


def _build_nose_wheel_well(col: Any, mats: dict[str, Any], ab_root: Any, make_box: Callable[..., Any], make_cyl: Callable[..., Any]) -> list[Any]:
    """Recessed nose wheel-well tucked cleanly inside fuselage belly (`Z=1.48..1.72`) + slim angled naval gear doors."""
    ww_m, gry_m, wht_m, ch_m = mats["wheel_well_dark"], mats["jet_airframe_grey"], mats["gear_strut_white"], mats["gear_oleo_chrome"]
    make_box(col, "Hero_NoseBay_Ceiling", (4.45, 5.52, -0.20, 0.20, 1.66, 1.72), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallL", (4.45, 5.52, 0.17, 0.20, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallR", (4.45, 5.52, -0.20, -0.17, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallFwd", (5.48, 5.52, -0.20, 0.20, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallAft", (4.45, 4.49, -0.20, 0.20, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_cyl(col, "Hero_NoseBay_ActuatorL", (4.65, 0.12, 1.62), (5.00, 0.09, 1.44), 0.018, 0.016, ch_m, ab_root, segs=14)
    make_cyl(col, "Hero_NoseBay_ActuatorR", (4.65, -0.12, 1.62), (5.00, -0.09, 1.44), 0.018, 0.016, ch_m, ab_root, segs=14)

    # Slim 8mm beveled composite nose gear doors hinged flush into lower belly seam (Z=1.46, angled cleanly outward 14 deg)
    doors: list[Any] = []
    for side, sy, sign in (("L", 0.20, 1.0), ("R", -0.20, -1.0)):
        piv = _link(col, bpy.data.objects.new(f"Hero_NoseBay_DoorPivot_{side}", None), ab_root)
        piv.location = (4.98, sy, 1.46)
        make_box(col, f"Hero_NoseBay_DoorOuter_{side}", (-0.52, 0.52, -0.004, 0.004, -0.145, 0.0), gry_m, piv, bevel_w=0.002)
        make_box(col, f"Hero_NoseBay_DoorInner_{side}", (-0.50, 0.50, -0.006 * sign, -0.002 * sign, -0.138, -0.006), wht_m, piv, bevel_w=0.0015)
        make_box(col, f"Hero_NoseBay_DoorRim_{side}", (-0.52, 0.52, -0.005, 0.005, -0.150, -0.142), mats["deck_stripe_red"], piv, bevel_w=0.0015)
        for fi in (1, 1940, 1965, 1995, 2008, C.TOTAL_FRAMES):
            u_cls = C.smoothstep(1945.0, 2005.0, float(fi))
            ang = sign * C.lerp(-14.0, 90.0, u_cls)
            piv.rotation_euler = Euler((math.radians(ang), 0.0, 0.0), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=fi)
        doors.append(piv)
    return doors


def _reparent_preserve(obj: Any, new_parent: Any) -> None:
    mw = obj.matrix_world.copy()
    obj.parent = new_parent
    obj.matrix_parent_inverse = new_parent.matrix_world.inverted()
    obj.matrix_world = mw


def build_airframe_and_gear(
    col: Any, mats: dict[str, Any], jet_root: Any,
    make_box: Callable[..., Any], make_cyl: Callable[..., Any], import_glb: Callable[..., Any],
) -> dict[str, Any]:
    """Import & polish F/A-18E Super Hornet + blown canopy + cockpit + nose wheel well + hinged landing gear."""
    air_root, air_meshes = import_glb(col, "fa18_super_hornet_real.glb", "Hero_FA18_Airframe_Root", jet_root)
    air_root.location, air_root.rotation_euler = (GEAR_SHIFT_X, 0.0, BELLY_LIFT_Z), Euler((0.0, 0.0, -0.5 * math.pi), "XYZ")
    for m_obj in air_meshes:
        _polish_fa18_airframe(col, m_obj, mats)

    ab_root = _link(col, bpy.data.objects.new("Hero_FA18_SprungMount", None), air_root)
    ab_root.location, ab_root.rotation_euler = (0.0, -GEAR_SHIFT_X, -BELLY_LIFT_Z), Euler((0.0, 0.0, 0.5 * math.pi), "XYZ")
    _build_cockpit_interior(col, mats, ab_root, make_box, make_cyl)
    bay_doors = _build_nose_wheel_well(col, mats, ab_root, make_box, make_cyl)

    gear_root, gear_meshes = import_glb(col, "jet_landing_gear_real.glb", "Hero_FA18_Gear_Root", jet_root)
    gear_root.location, gear_root.rotation_euler = (GEAR_SHIFT_X, 0.0, 0.0), Euler((0.0, 0.0, -0.5 * math.pi), "XYZ")
    gear_map = {
        "LandingGear_GroovedTire_Rubber": mats["gear_tire_rubber"],
        "LandingGear_Oleo_WhiteSteel": mats["gear_strut_white"],
        "LandingGear_WheelHub_Aluminum": mats["gear_wheel_aluminum"],
    }
    for m_obj in gear_meshes:
        for i, sl in enumerate(m_obj.material_slots):
            m_obj.data.materials[i] = gear_map.get(sl.name, mats["gear_strut_white"])

    # 3 Full-Scale Rigid Hinged Retraction Pivots (ZERO Z-squashing / shrunken tires!)
    ny, piv_z = 5.20, 1.48
    nose_piv = _link(col, bpy.data.objects.new("Hero_NoseGear_Pivot", None), gear_root)
    nose_piv.location = (0.0, ny, piv_z)
    main_piv_l = _link(col, bpy.data.objects.new("Hero_MainGear_Pivot_L", None), gear_root)
    main_piv_l.location = (-1.12, -1.82, piv_z)
    main_piv_r = _link(col, bpy.data.objects.new("Hero_MainGear_Pivot_R", None), gear_root)
    main_piv_r.location = (1.12, -1.82, piv_z)
    bpy.context.view_layer.update()

    for m_obj in gear_meshes:
        nm = m_obj.name.lower()
        if "nose" in nm:
            _reparent_preserve(m_obj, nose_piv)
        elif nm.endswith("_l") or "_l." in nm:
            _reparent_preserve(m_obj, main_piv_l)
        else:
            _reparent_preserve(m_obj, main_piv_r)

    # Custom carrier nose-gear oleo, clevis & holdback lug built directly on Hero_NoseGear_Pivot
    make_cyl(col, "Hero_NoseGear_UpperTrunnion", (0.0, 0.0, 0.942 - piv_z), (0.0, 0.0, 0.0), 0.092, 0.108, mats["gear_strut_white"], nose_piv)
    make_cyl(col, "Hero_NoseGear_OleoChrome", (0.0, 0.0, 0.412 - piv_z), (0.0, 0.0, 0.94 - piv_z), 0.068, 0.068, mats["gear_oleo_chrome"], nose_piv)
    make_box(col, "Hero_NoseGear_LaunchClevis", (-0.11, 0.11, -0.10, 0.14, 0.28 - piv_z, 0.41 - piv_z), mats["shuttle_forged_steel"], nose_piv, bevel_w=0.008)
    make_box(col, "Hero_NoseGear_HoldbackLug", (-0.075, 0.075, -0.16, -0.04, 0.26 - piv_z, 0.38 - piv_z), mats["holdback_steel"], nose_piv, bevel_w=0.006)
    make_cyl(col, "Hero_NoseGear_Axle", (-0.24, 0.0, 0.235 - piv_z), (0.24, 0.0, 0.235 - piv_z), 0.042, 0.042, mats["gear_oleo_chrome"], nose_piv)

    for side, mx, mpiv in (("L", -1.55, main_piv_l), ("R", 1.55, main_piv_r)):
        px = mpiv.location.x
        make_cyl(col, f"Hero_MainGear_Upper_{side}", (mx * 0.80 - px, -0.03, 0.84 - piv_z), (mx * 0.72 - px, 0.0, 0.0), 0.105, 0.118, mats["gear_strut_white"], mpiv, segs=20)
        make_cyl(col, f"Hero_MainGear_Oleo_{side}", (mx * 0.94 - px, -0.03, 0.32 - piv_z), (mx * 0.80 - px, -0.03, 0.86 - piv_z), 0.074, 0.082, mats["gear_oleo_chrome"], mpiv, segs=20)
        make_cyl(col, f"Hero_MainGear_Brace_{side}", (mx * 0.74 - px, 0.46, 1.38 - piv_z), (mx * 0.92 - px, -0.03, 0.44 - piv_z), 0.044, 0.048, mats["gear_strut_white"], mpiv, segs=16)
        make_cyl(col, f"Hero_MainGear_Hub_{side}", (mx - 0.13 - px, -0.03, 0.32 - piv_z), (mx + 0.13 - px, -0.03, 0.32 - piv_z), 0.17, 0.17, mats["gear_wheel_aluminum"], mpiv, segs=20)

    # Full-scale rotational retraction after liftoff (f=1910..1995): nose folds FORWARD/UP, mains fold AFT/INWARD/UP
    for fi in (1, 1909, 1910, 1930, 1955, 1978, 1995, 2040):
        u_ret = C.smoothstep(1910.0, 1995.0, float(fi))
        nose_piv.rotation_euler = Euler((math.radians(-92.0 * u_ret), 0.0, 0.0), "XYZ")
        main_piv_l.rotation_euler = Euler((math.radians(86.0 * u_ret), math.radians(24.0 * u_ret), 0.0), "XYZ")
        main_piv_r.rotation_euler = Euler((math.radians(86.0 * u_ret), math.radians(-24.0 * u_ret), 0.0), "XYZ")
        for pv in (nose_piv, main_piv_l, main_piv_r):
            pv.keyframe_insert("rotation_euler", frame=fi)

    SA.keyframe_visibility(gear_root, ((1, 1995),), total_frames=C.TOTAL_FRAMES)
    for g_ch in gear_root.children_recursive:
        SA.keyframe_visibility(g_ch, ((1, 1995),), total_frames=C.TOTAL_FRAMES)
    return {
        "air_root": air_root, "sprung_mount": ab_root, "air_meshes": air_meshes,
        "gear_root": gear_root, "gear_meshes": gear_meshes, "bay_doors": bay_doors,
    }
