"""catapult_env_details.py — CVN-73 Island Dispatch, Flight-Deck Padeyes, Parked F-14s & Flanged I-Beam Gallery Machinery (Ep #16, <= 220 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix  # type: ignore[import-not-found]

import catapult_contract as C
import catapult_island as ISL
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_valve_wheel(col: Any, name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], rad: float, mat_red: Any, mat_brass: Any, parent: Any) -> Any:
    """Cast-iron dark iron-red spoked steam handwheel with tapered cylindrical spokes & central hex hub nut."""
    bm = bmesh.new()
    n_seg, n_min, r_tube = 28, 12, rad * 0.135
    rings = []
    for i in range(n_seg):
        th = 2.0 * math.pi * i / n_seg
        ct, st = math.cos(th), math.sin(th)
        rings.append([bm.verts.new(((rad + r_tube * math.cos(2.0 * math.pi * j / n_min)) * ct, (rad + r_tube * math.cos(2.0 * math.pi * j / n_min)) * st, r_tube * math.sin(2.0 * math.pi * j / n_min))) for j in range(n_min)])
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        for j in range(n_min):
            jnext = (j + 1) % n_min
            bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext])).material_index = 0
    for k in range(5):
        sp_m = Matrix.Rotation(2.0 * math.pi * k / 5.0, 4, "Z") @ Matrix.Translation((rad * 0.50, 0.0, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=rad * 0.095, radius2=rad * 0.068, depth=rad * 0.86, matrix=sp_m)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=rad * 0.25, radius2=rad * 0.23, depth=rad * 0.22)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=rad * 0.18, radius2=rad * 0.18, depth=rad * 0.88, matrix=Matrix.Translation((0, 0, -rad * 0.48)))
    nut = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=rad * 0.145, radius2=rad * 0.145, depth=rad * 0.11, matrix=Matrix.Translation((0, 0, rad * 0.14)))
    nut_vs = set(nut["verts"])
    for f in bm.faces:
        if f.calc_center_median().z < -rad * 0.14 or all(v in nut_vs for v in f.verts):
            f.material_index = 1
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat_red)
    me.materials.append(mat_brass)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = loc, Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    es = obj.modifiers.new("Valve_EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(38.0)
    return _link(col, obj, parent)


def build_island_superstructure(col: Any, mats: dict[str, Any], root: Any, make_box: Callable[..., Any], make_cyl: Callable[..., Any], import_glb: Callable[..., Any]) -> Any:
    """Build detailed weathered battleship-grey CVN-73 Nimitz carrier island with '73', bridge glass & open lattice mast."""
    _ = (make_box, make_cyl)
    return ISL.build_cvn73_island(col, mats, root, import_glb)


def build_deck_padeyes(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Recessed circular US Navy flight-deck tie-down padeyes grid across deck (avoiding cutaway opening)."""
    bm = bmesh.new()
    for ix in range(-22, 86, 4):
        for iy in (-9.5, -6.2, -3.2, 2.2, 5.2, 8.5):
            if (-5.0 <= ix <= 23.0 or 86.0 <= ix <= 92.0) and -4.4 <= iy <= 0.4:
                continue
            m_ring = Matrix.Translation((float(ix), float(iy), 0.0015))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=0.115, radius2=0.115, depth=0.006, matrix=m_ring)
    me = bpy.data.meshes.new("Env_Deck_Padeyes_Mesh")
    me.materials.append(mats["brand_subplate_parkerized"])
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Env_Deck_Padeyes", me)
    return _link(col, obj, root)


def build_deck_speed_markers(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """High-contrast carrier deck distance hash ticks & recessed amber launch guide lights (streak crisply at shutter=0.62!)."""
    bm_wh, bm_yl, bm_lt = bmesh.new(), bmesh.new(), bmesh.new()
    for ix in range(10, 88, 3):
        fx = float(ix)
        for sy in (-2.55, 2.25):
            m_wh = Matrix.Translation((fx, sy, 0.0022)) @ Matrix.Diagonal((0.42, 0.72, 0.003, 1.0))
            bmesh.ops.create_cube(bm_wh, size=1.0, matrix=m_wh)
        for sy in (-1.02, 1.02):
            m_yl = Matrix.Translation((fx + 1.5, sy, 0.0024)) @ Matrix.Diagonal((0.26, 0.34, 0.003, 1.0))
            bmesh.ops.create_cube(bm_yl, size=1.0, matrix=m_yl)
    for ix in range(12, 88, 4):
        fx = float(ix)
        for sy in (-3.60, -1.65, 1.65):
            m_lt = Matrix.Translation((fx, sy, 0.0045)) @ Matrix.Diagonal((0.28, 0.14, 0.008, 1.0))
            bmesh.ops.create_cube(bm_lt, size=1.0, matrix=m_lt)
    out: list[Any] = []
    for nm, bm, mt in (
        ("Env_Deck_SpeedTicksWhite", bm_wh, mats["deck_stripe_white"]),
        ("Env_Deck_SpeedTicksYellow", bm_yl, mats["deck_stripe_yellow"]),
        ("Env_Deck_SpeedGuideLights", bm_lt, mats["deck_speed_light"]),
    ):
        me = bpy.data.meshes.new(f"{nm}_Mesh")
        me.materials.append(mt)
        bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me)
        o.visible_shadow = False
        SA.keyframe_visibility(o, ((1391, 1810), (1911, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
        out.append(_link(col, o, root))
    return out


def build_parked_wingmen(col: Any, mats: dict[str, Any], root: Any, import_glb: Callable[..., Any]) -> list[Any]:
    """Import parked F-14 wingmen on port apron, hidden during below-deck cutaway (f=786..1390) & bow water-brake (f=1811..1910)."""
    wingmen: list[Any] = []
    scorch_m = mats["jbd_scorch_steel"]
    ext_vis = ((1, C.EV["cutaway_dive"] - 1), (1391, 1810), (1911, C.TOTAL_FRAMES))
    for idx, (wx, wy, yaw_deg) in enumerate(((-36.0, 26.5, -112.0), (36.0, 34.5, -135.0)), start=1):
        w_root, w_meshes = import_glb(col, "f14_tomcat_carrier_jet.glb", f"Env_Parked_F14_{idx}", root)
        w_root.location, w_root.rotation_euler = (wx, wy, 0.0), Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
        SA.keyframe_visibility(w_root, ext_vis, total_frames=C.TOTAL_FRAMES)
        for m_obj in w_meshes:
            mn = m_obj.name.lower()
            if any(k in mn for k in ("afterburner", "decal", "aim-")):
                m_obj.hide_viewport = m_obj.hide_render = True
                continue
            SA.keyframe_visibility(m_obj, ext_vis, total_frames=C.TOTAL_FRAMES)
            for si, sl in enumerate(m_obj.material_slots):
                sn = sl.name.lower()
                if "canopy" in sn or "glass" in sn:
                    m_obj.data.materials[si] = mats["jet_canopy_glass"]
                elif any(k in sn for k in ("exhaust", "burner", "engine", "turbine", "nozzle", "plug", "inner")):
                    m_obj.data.materials[si] = scorch_m
                elif "radome" in sn:
                    m_obj.data.materials[si] = mats["jet_radome_dark"]
                elif "nacelle" in sn or "leading" in sn:
                    m_obj.data.materials[si] = mats["jet_wing_panel"]
                else:
                    m_obj.data.materials[si] = mats["jet_airframe_grey"]
            if "rear" in mn and "fuselage" in mn:
                sc_idx = next((i for i, m in enumerate(m_obj.data.materials) if m == scorch_m), -1)
                if sc_idx < 0:
                    sc_idx = len(m_obj.data.materials)
                    m_obj.data.materials.append(scorch_m)
                for p in m_obj.data.polygons:
                    if p.center.y >= 7.15:
                        p.material_index = sc_idx
        wingmen.append(w_root)
    return wingmen


def _add_floor_ibeam(col: Any, name: str, rx: float, y0: float, y1: float, floor_z: float, mat: Any, parent: Any, make_box: Callable[..., Any]) -> None:
    """True beveled steel I-beam cross-member (bottom flange + narrow web + top flange) across full machinery bay floor."""
    make_box(col, f"{name}_Web", (rx - 0.028, rx + 0.028, y0, y1, floor_z + 0.020, floor_z + 0.115), mat, parent, uv_scale=0.35, bevel_w=0.004)
    make_box(col, f"{name}_Top", (rx - 0.095, rx + 0.095, y0, y1, floor_z + 0.108, floor_z + 0.132), mat, parent, uv_scale=0.35, bevel_w=0.005)
    make_box(col, f"{name}_Bot", (rx - 0.095, rx + 0.095, y0, y1, floor_z - 0.002, floor_z + 0.022), mat, parent, uv_scale=0.35, bevel_w=0.004)


def build_gallery_machinery(col: Any, mats: dict[str, Any], gal: Any, floor_z: float, make_box: Callable[..., Any], make_cyl: Callable[..., Any], import_glb: Callable[..., Any], make_stencil: Callable[..., Any]) -> None:
    """Populate enclosed dark below-deck machinery room (`Z=-1.42`) with full-span flanged I-beams, pipes, valves & nameplate."""
    bh, pipe_m, br_m, rd_m = mats["trough_bulkhead"], mats["steam_pipe_insulated"], mats["brass_valve"], mats["valve_wheel_red"]
    # Full-span beveled steel I-beam cross-members from Y=-6.20..+2.65 across breech AND bow water-brake bay (ZERO lower-third void!)
    rib_xs = [round(-5.2 + 1.2 * k, 2) for k in range(24)] + [85.4, 86.2, 87.0, 87.8, 88.6, 89.4, 90.2, 91.0, 91.42]
    for ri, rx in enumerate(rib_xs):
        _add_floor_ibeam(col, f"Env_Gal_FloorRib_{ri:02d}", rx, -6.20, 2.65, floor_z, bh, gal, make_box)
    # Longitudinal industrial steel stringer rails & bow hydraulic return pipes grounding lower third of f=1868!
    for sy_s in (-4.40, -2.65, -1.25):
        make_box(col, f"Env_Gal_BowStringer_{int(abs(sy_s)*100)}", (84.0, 92.2, sy_s - 0.08, sy_s + 0.08, floor_z, floor_z + 0.14), bh, gal, uv_scale=0.35, bevel_w=0.006)
    make_cyl(col, "Env_Gal_BowReturnPipe_1", (85.0, -3.40, floor_z + 0.18), (91.50, -3.40, floor_z + 0.18), 0.11, pipe_m, gal, segs=20)
    make_cyl(col, "Env_Gal_BowReturnPipe_2", (85.0, -2.05, floor_z + 0.16), (91.50, -2.05, floor_z + 0.16), 0.09, pipe_m, gal, segs=18)

    for rx in (-4.0, 0.0, 4.0, 8.0, 12.0, 16.0, 20.0, 32.0, 48.0, 64.0, 80.0, 86.8, 88.4, 89.8, 91.28):
        make_box(col, f"Env_Gal_Rib_{int(rx*10)}", (rx - 0.10, rx + 0.10, 2.38, 2.66, floor_z, -0.18), bh, gal)

    # Pressurized longitudinal headers + transverse steam crossover pipes & brass/red valves
    make_cyl(col, "Env_Gal_SteamHeaderHi", (-7.5, 2.12, -0.54), (91.2, 2.12, -0.54), 0.14, pipe_m, gal)
    make_cyl(col, "Env_Gal_SteamHeaderLo", (-7.5, 2.12, -1.16), (91.2, 2.12, -1.16), 0.17, pipe_m, gal)
    make_cyl(col, "Env_Gal_FloorPipeNear", (-6.0, -1.35, floor_z + 0.14), (22.5, -1.35, floor_z + 0.14), 0.095, pipe_m, gal, segs=18)
    for ci, cx in enumerate((-2.20, -0.55, 1.35, 3.80, 7.60, 12.40, 17.60, 87.20), start=1):
        make_cyl(col, f"Env_Gal_CrossPipe_{ci}", (cx, -1.38, floor_z + 0.16), (cx, 2.10, floor_z + 0.16), 0.082, pipe_m, gal, segs=18)
        make_cyl(col, f"Env_Gal_BrassCollar_{ci}", (cx, -1.05, floor_z + 0.16), (cx, -0.82, floor_z + 0.16), 0.115, br_m, gal, segs=16)
        _make_valve_wheel(col, f"Env_Gal_RedValve_{ci}", (cx, -1.18, floor_z + 0.34), (90.0, 0.0, 0.0), 0.135, rd_m, br_m, gal)

    # PRESERVED: Dark parkerized steel bolted nameplate for razor-sharp "CAT-1 // GOYAL S MO" contrast
    bx, by, bz = C.BRAND_SUB_POS
    make_box(col, "Env_Brand_SubPlate", (bx - 0.30, bx + 0.30, by - 0.004, by + 0.007, bz - 0.056, bz + 0.056), mats["brand_subplate_parkerized"], gal, bevel_w=0.004)
    make_stencil(col, "Env_Brand_SubStencil", C.BRAND_MARK, (bx, by - 0.006, bz), (90.0, 0.0, 0.0), 0.048, mats["stencil_brand"], gal)
    for r_i, (rx_o, rz_o) in enumerate(((-0.26, 0.038), (0.26, 0.038), (-0.26, -0.038), (0.26, -0.038)), start=1):
        make_cyl(col, f"Env_Brand_SubBolt_{r_i}", (bx + rx_o, by - 0.009, bz + rz_o), (bx + rx_o, by - 0.003, bz + rz_o), 0.006, mats["piston_chrome"], gal, segs=6)

    for i, vx in enumerate((-1.6, 5.2), start=1):
        vr, _ = import_glb(col, "steam_catapult_valve.glb", f"Env_SteamValve_{i}", gal)
        vr.location = (vx, 1.48, floor_z + 0.02)
    for i, (px, py) in enumerate(((1.8, 1.58), (10.4, 1.58), (88.4, 1.42)), start=1):
        pr, pmeshes = import_glb(col, "hydraulic_steam_piston.glb", f"Env_HydraulicPiston_{i}", gal)
        pr.location, pr.rotation_euler = (px, py, floor_z + 0.02), Euler((0.0, 0.0, math.radians(-18.0)), "XYZ")
        for m_obj in pmeshes:
            for si, sl in enumerate(m_obj.material_slots):
                m_obj.data.materials[si] = mats["piston_chrome"] if sl.name == "Metal" else mats["cyl_outer_steel"]
    for i, gx in enumerate((0.55, 3.20), start=1):
        gr, _ = import_glb(col, "steam_pressure_gauge.glb", f"Env_PressureGauge_{i}", gal)
        gr.location, gr.rotation_euler = (gx, 1.24, -0.76), Euler((0.0, 0.0, math.pi), "XYZ")
        make_cyl(col, f"Env_GaugeRiser_{i}", (gx, 1.24, floor_z), (gx, 1.24, -0.76), 0.024, br_m, gal, segs=16)
    for i, lx in enumerate((-2.4, 1.6, 6.2, 11.5, 17.0, 88.0, 90.2), start=1):
        make_box(col, f"Env_WorklampHood_{i}", (lx - 0.17, lx + 0.17, 2.28, 2.52, -0.355, -0.23), mats["cyl_outer_steel"], gal, bevel_w=0.006)
        make_box(col, f"Env_WorklampBody_{i}", (lx - 0.13, lx + 0.13, 2.33, 2.49, -0.40, -0.355), mats["worklamp_cage_glow"], gal)
