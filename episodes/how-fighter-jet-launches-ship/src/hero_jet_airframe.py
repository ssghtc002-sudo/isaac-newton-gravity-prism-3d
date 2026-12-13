"""hero_jet_airframe.py — High-Detail 25.6k-Vert F/A-18E Super Hornet, Tapered Airfoils/Tails & Detailed Carrier Gear (Ep #16, <= 275 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import catapult_contract as C
import hero_jet_cockpit as JC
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


def _taper_airfoils_and_tails(bm: Any) -> None:
    """Taper wings, horizontal stabilizers AND twin vertical tails to crisp aerodynamic foils + bevel edges (zero cardboard slabs!)."""
    # Note: in raw GLB local space: +Y is nose (-9.15..+9.15), +-X is span (-6.36..+6.36), +Z is up (0..3.47)
    for v in bm.verts:
        ax, y, z = abs(v.co.x), v.co.y, v.co.z
        # 1. Main wings & horizontal stabs (Z in 0.86..1.14)
        if 0.86 <= z <= 1.14:
            if ax >= 1.72 and -5.20 <= y <= 2.40:
                z_mid = 1.0035
                s = max(0.0, min(1.0, (ax - 1.72) / (6.36 - 1.72)))
                y_le, y_te = 1.65 - 0.80 * (ax - 1.72), -3.35 - 0.12 * (ax - 1.72)
                cu = max(0.0, min(1.0, (y - y_te) / max(0.6, y_le - y_te)))
                span_f = 0.96 - 0.72 * (s ** 0.85)
                chord_f = 0.20 + 0.80 * (max(0.0, math.sin(math.pi * cu)) ** 0.55)
                v.co.z = z_mid + (z - z_mid) * span_f * chord_f
            elif ax >= 1.48 and y < -5.20:
                z_mid = 1.0005
                s = max(0.0, min(1.0, (ax - 1.48) / (4.15 - 1.48)))
                y_le, y_te = -5.70 - 0.68 * (ax - 1.48), -8.35 - 0.30 * (ax - 1.48)
                cu = max(0.0, min(1.0, (y - y_te) / max(0.5, y_le - y_te)))
                span_f = 0.88 - 0.68 * (s ** 0.85)
                chord_f = 0.18 + 0.82 * (max(0.0, math.sin(math.pi * cu)) ** 0.55)
                v.co.z = z_mid + (z - z_mid) * span_f * chord_f
        # 2. Canted twin vertical tails (Z >= 1.38, Y <= -3.6, ax >= 0.45): taper leading/trailing chord edges!
        elif z >= 1.38 and y <= -3.60 and ax >= 0.45:
            h_u = max(0.0, min(1.0, (z - 1.38) / (3.47 - 1.38)))
            y_le = -4.25 - 1.15 * h_u
            y_te = -7.65 - 0.20 * h_u
            cu = max(0.0, min(1.0, (y - y_te) / max(0.45, y_le - y_te)))
            x_center = 1.12 + 0.62 * h_u
            sx = 1.0 if v.co.x >= 0.0 else -1.0
            dx = ax - x_center
            taper_f = (0.94 - 0.46 * (h_u ** 0.85)) * (0.24 + 0.76 * (max(0.0, math.sin(math.pi * cu)) ** 0.55))
            v.co.x = sx * (x_center + dx * taper_f)

    sharp_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(52.0)
        and (
            (abs(0.5 * (e.verts[0].co.x + e.verts[1].co.x)) >= 1.80 and 0.84 <= 0.5 * (e.verts[0].co.z + e.verts[1].co.z) <= 1.16)
            or (0.5 * (e.verts[0].co.z + e.verts[1].co.z) >= 1.42 and 0.5 * (e.verts[0].co.y + e.verts[1].co.y) <= -3.80)
        )
    ]
    if sharp_edges:
        bmesh.ops.bevel(bm, geom=sharp_edges, offset=0.010, segments=2, affect="EDGES", clamp_overlap=True)


def _polish_fa18_airframe(mesh_obj: Any, mats: dict[str, Any]) -> None:
    """Weld seams, strip jagged canopy & raw nozzle stubs, taper wings/stabs/tails, bisect axial radome & add EdgeSplit."""
    can_idxs: set[int] = set()
    air_idx, noz_idx = 0, -1
    for i, sl in enumerate(mesh_obj.material_slots):
        sn = sl.name.lower()
        if any(k in sn for k in ("canopy", "glass")):
            can_idxs.add(i)
            mesh_obj.data.materials[i] = mats["jet_canopy_glass"]
        elif "nozzle" in sn or "exhaust" in sn:
            noz_idx = i
            mesh_obj.data.materials[i] = mats["jet_nozzle_titanium"]
        elif "radome" in sn:
            mesh_obj.data.materials[i] = mats["jet_radome_dark"]
        else:
            air_idx = i
            mesh_obj.data.materials[i] = mats["jet_airframe_grey"]
    # Ensure dedicated radome slot exists on fa18_super_hornet.glb (3 slots -> append 4th for radome!)
    rad_idx = next((i for i, m in enumerate(mesh_obj.data.materials) if m == mats["jet_radome_dark"]), -1)
    if rad_idx < 0:
        rad_idx = len(mesh_obj.data.materials)
        mesh_obj.data.materials.append(mats["jet_radome_dark"])

    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0008)

    # Delete raw faceted canopy & raw nozzle stubs (replaced by sculpted 36x28 bubble canopy & 16-petal F414 nozzles)
    dead = []
    for f in bm.faces:
        c = f.calc_center_median()
        if f.material_index in can_idxs:
            dead.append(f)
        elif 1.32 <= c.y <= 5.48 and abs(c.x) <= 0.56 and c.z >= 1.60:
            dead.append(f)
        elif c.y < -8.08 and abs(c.x) < 1.12 and c.z < 1.12:
            dead.append(f)
    if dead:
        bmesh.ops.delete(bm, geom=dead, context="FACES")

    _taper_airfoils_and_tails(bm)
    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        plane_co=Vector((0.0, _RADOME_CUT_Y, 0.0)),
        plane_no=Vector((0.0, 1.0, 0.0)),
    )
    for f in bm.faces:
        c = f.calc_center_median()
        if f.material_index in (air_idx, rad_idx):
            f.material_index = rad_idx if c.y > _RADOME_CUT_Y else air_idx
        if noz_idx >= 0 and c.y < -7.65 and abs(c.x) < 1.12 and c.z < 1.16:
            f.material_index = noz_idx
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh_obj.data)
    bm.free()
    for p in mesh_obj.data.polygons:
        p.use_smooth = True
    mesh_obj.data.update()
    es = mesh_obj.modifiers.new("FA18_EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle, es.use_edge_sharp = True, math.radians(34.0), True


def _build_nose_wheel_well(col: Any, mats: dict[str, Any], ab_root: Any, make_box: Callable[..., Any], make_cyl: Callable[..., Any]) -> list[Any]:
    """Recessed nose wheel-well (`Z=1.48..1.72`) + hydraulic actuators + slim beveled naval gear doors."""
    ww_m, gry_m, wht_m, ch_m = mats["wheel_well_dark"], mats["jet_airframe_grey"], mats["gear_strut_white"], mats["gear_oleo_chrome"]
    make_box(col, "Hero_NoseBay_Ceiling", (4.45, 5.52, -0.20, 0.20, 1.66, 1.72), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallL", (4.45, 5.52, 0.17, 0.20, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallR", (4.45, 5.52, -0.20, -0.17, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallFwd", (5.48, 5.52, -0.20, 0.20, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_box(col, "Hero_NoseBay_WallAft", (4.45, 4.49, -0.20, 0.20, 1.48, 1.70), ww_m, ab_root, bevel_w=0.003)
    make_cyl(col, "Hero_NoseBay_ActuatorL", (4.65, 0.12, 1.62), (5.00, 0.09, 1.44), 0.018, 0.016, ch_m, ab_root, segs=14)
    make_cyl(col, "Hero_NoseBay_ActuatorR", (4.65, -0.12, 1.62), (5.00, -0.09, 1.44), 0.018, 0.016, ch_m, ab_root, segs=14)

    doors: list[Any] = []
    for side, sy, sign in (("L", 0.20, 1.0), ("R", -0.20, -1.0)):
        piv = _link(col, bpy.data.objects.new(f"Hero_NoseBay_DoorPivot_{side}", None), ab_root)
        piv.location = (4.98, sy, 1.46)
        make_box(col, f"Hero_NoseBay_DoorOuter_{side}", (-0.52, 0.52, -0.004, 0.004, -0.145, 0.0), gry_m, piv, bevel_w=0.002)
        make_box(col, f"Hero_NoseBay_DoorInner_{side}", (-0.50, 0.50, -0.006 * sign, -0.002 * sign, -0.138, -0.006), wht_m, piv, bevel_w=0.0015)
        make_box(col, f"Hero_NoseBay_DoorRim_{side}", (-0.52, 0.52, -0.005, 0.005, -0.150, -0.142), mats["deck_stripe_red"], piv, bevel_w=0.0015)
        for fi in (1, 1940, 1965, 1995, 2008, C.TOTAL_FRAMES):
            ang = sign * C.lerp(-14.0, 90.0, C.smoothstep(1945.0, 2005.0, float(fi)))
            piv.rotation_euler = Euler((math.radians(ang), 0.0, 0.0), "XYZ")
            piv.keyframe_insert("rotation_euler", frame=fi)
        doors.append(piv)
    return doors


def _reparent_preserve(obj: Any, new_parent: Any) -> None:
    mw = obj.matrix_world.copy()
    obj.parent = new_parent
    obj.matrix_parent_inverse = new_parent.matrix_world.inverted()
    obj.matrix_world = mw


def _add_gear_hydraulic_details(col: Any, mats: dict[str, Any], nose_piv: Any, main_piv_l: Any, main_piv_r: Any, piv_z: float, make_box: Callable[..., Any], make_cyl: Callable[..., Any]) -> None:
    """Add braided hydraulic hoses, bolt collars, scissor torque links, nose taxi light & main gear doors."""
    hose_m, dk_m, ch_m, gry_m, wht_m = mats["gear_tire_rubber"], mats["shuttle_forged_steel"], mats["gear_oleo_chrome"], mats["jet_airframe_grey"], mats["gear_strut_white"]
    # Nose gear gland collar, braided hydraulic lines, scissor bolts & forward taxi-light housing
    make_cyl(col, "Hero_NoseGear_GlandCollar", (0.0, 0.0, 0.90 - piv_z), (0.0, 0.0, 0.98 - piv_z), 0.114, 0.114, dk_m, nose_piv, segs=24)
    for hx, hy in ((-0.088, 0.055), (0.088, 0.055), (-0.072, -0.068)):
        make_cyl(col, f"Hero_NoseGear_HydHose_{int((hx+1)*100)}_{int((hy+1)*100)}", (hx, hy, 1.38 - piv_z), (hx * 0.92, hy * 0.95, 0.44 - piv_z), 0.011, 0.011, hose_m, nose_piv, segs=10)
    for bz in (0.94, 0.56, 0.36):
        make_cyl(col, f"Hero_NoseGear_ClampRing_{int(bz*100)}", (0.0, 0.0, bz - 0.018 - piv_z), (0.0, 0.0, bz + 0.018 - piv_z), 0.098, 0.098, dk_m, nose_piv, segs=20)
    make_cyl(col, "Hero_NoseGear_TaxiLight", (0.0, 0.08, 1.06 - piv_z), (0.0, 0.18, 1.06 - piv_z), 0.056, 0.048, dk_m, nose_piv, segs=18)

    # Detailed main landing gear struts, collars, torque-link scissors, hydraulic lines & bay doors
    for side, mx, mpiv in (("L", -1.55, main_piv_l), ("R", 1.55, main_piv_r)):
        px, sgn = mpiv.location.x, (-1.0 if side == "L" else 1.0)
        make_cyl(col, f"Hero_MainGear_Upper_{side}", (mx * 0.80 - px, -0.03, 0.84 - piv_z), (mx * 0.72 - px, 0.0, 0.0), 0.108, 0.122, wht_m, mpiv, segs=22)
        make_cyl(col, f"Hero_MainGear_Collar_{side}", (mx * 0.80 - px, -0.03, 0.80 - piv_z), (mx * 0.80 - px, -0.03, 0.92 - piv_z), 0.128, 0.128, dk_m, mpiv, segs=22)
        make_cyl(col, f"Hero_MainGear_Oleo_{side}", (mx * 0.94 - px, -0.03, 0.32 - piv_z), (mx * 0.80 - px, -0.03, 0.86 - piv_z), 0.074, 0.082, ch_m, mpiv, segs=22)
        make_cyl(col, f"Hero_MainGear_Brace_{side}", (mx * 0.74 - px, 0.46, 1.38 - piv_z), (mx * 0.92 - px, -0.03, 0.44 - piv_z), 0.046, 0.050, wht_m, mpiv, segs=16)
        make_cyl(col, f"Hero_MainGear_HydLine_{side}", (mx * 0.84 - px, -0.11, 1.24 - piv_z), (mx * 0.94 - px, -0.10, 0.38 - piv_z), 0.013, 0.013, hose_m, mpiv, segs=10)
        make_box(col, f"Hero_MainGear_Scissor_{side}", (mx * 0.86 - px - 0.03, mx * 0.86 - px + 0.03, -0.26, -0.05, 0.50 - piv_z, 0.72 - piv_z), dk_m, mpiv, bevel_w=0.005)
        make_cyl(col, f"Hero_MainGear_Hub_{side}", (mx - 0.13 - px, -0.03, 0.32 - piv_z), (mx + 0.13 - px, -0.03, 0.32 - piv_z), 0.175, 0.175, mats["gear_wheel_aluminum"], mpiv, segs=22)
        # Beveled main gear bay door hugging outer strut side
        dx_d = mx * 0.98 - px + sgn * 0.24
        make_box(col, f"Hero_MainGear_Door_{side}", (dx_d - 0.022, dx_d + 0.022, -0.46, 0.44, 0.78 - piv_z, 1.44 - piv_z), gry_m, mpiv, bevel_w=0.008)
        make_box(col, f"Hero_MainGear_DoorTrim_{side}", (dx_d - 0.025, dx_d + 0.025, -0.46, 0.44, 0.76 - piv_z, 0.79 - piv_z), mats["deck_stripe_red"], mpiv, bevel_w=0.002)


def build_airframe_and_gear(
    col: Any, mats: dict[str, Any], jet_root: Any,
    make_box: Callable[..., Any], make_cyl: Callable[..., Any], import_glb: Callable[..., Any],
) -> dict[str, Any]:
    """Import 25.6k-vert F/A-18E Super Hornet + sculpted bubble canopy/pilot/HUD + 16-petal F414 nozzles + detailed carrier gear."""
    air_root, air_meshes = import_glb(col, "fa18_super_hornet.glb", "Hero_FA18_Airframe_Root", jet_root)
    air_root.location, air_root.rotation_euler = (GEAR_SHIFT_X, 0.0, BELLY_LIFT_Z), Euler((0.0, 0.0, -0.5 * math.pi), "XYZ")
    for m_obj in air_meshes:
        _polish_fa18_airframe(m_obj, mats)

    ab_root = _link(col, bpy.data.objects.new("Hero_FA18_SprungMount", None), air_root)
    ab_root.location, ab_root.rotation_euler = (0.0, -GEAR_SHIFT_X, -BELLY_LIFT_Z), Euler((0.0, 0.0, 0.5 * math.pi), "XYZ")
    JC.build_cockpit_and_nozzles(col, ab_root, mats, GEAR_SHIFT_X, BELLY_LIFT_Z)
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

    make_cyl(col, "Hero_NoseGear_UpperTrunnion", (0.0, 0.0, 0.942 - piv_z), (0.0, 0.0, 0.0), 0.092, 0.108, mats["gear_strut_white"], nose_piv)
    make_cyl(col, "Hero_NoseGear_OleoChrome", (0.0, 0.0, 0.412 - piv_z), (0.0, 0.0, 0.94 - piv_z), 0.068, 0.068, mats["gear_oleo_chrome"], nose_piv)
    make_box(col, "Hero_NoseGear_LaunchClevis", (-0.11, 0.11, -0.10, 0.14, 0.28 - piv_z, 0.41 - piv_z), mats["shuttle_forged_steel"], nose_piv, bevel_w=0.008)
    make_box(col, "Hero_NoseGear_HoldbackLug", (-0.075, 0.075, -0.16, -0.04, 0.26 - piv_z, 0.38 - piv_z), mats["holdback_steel"], nose_piv, bevel_w=0.006)
    make_cyl(col, "Hero_NoseGear_Axle", (-0.24, 0.0, 0.235 - piv_z), (0.24, 0.0, 0.235 - piv_z), 0.042, 0.042, mats["gear_oleo_chrome"], nose_piv)
    _add_gear_hydraulic_details(col, mats, nose_piv, main_piv_l, main_piv_r, piv_z, make_box, make_cyl)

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
