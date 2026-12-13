"""catapult_env_details.py — Nimitz/Ford Carrier Island Superstructure, F-14 Wingmen & Gallery Machinery (Ep #16, <= 260 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import catapult_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_spy1_octagon(col: Any, name: str, center: tuple[float, float, float], radius: float, thickness: float, axis: str, mat_frame: Any, mat_face: Any, parent: Any) -> Any:
    """Beveled 8-sided riveted SPY-1 phased-array radar panel flush on island wall (`axis` = '+X' or '+Y')."""
    bm = bmesh.new()
    verts_b, verts_f = [], []
    for i in range(8):
        th = math.radians(22.5 + 45.0 * i)
        u, v = radius * math.cos(th), radius * math.sin(th)
        if axis == "+X":
            verts_b.append(bm.verts.new((0.0, u, v)))
            verts_f.append(bm.verts.new((thickness, u * 0.92, v * 0.92)))
        else:
            verts_b.append(bm.verts.new((u, 0.0, v)))
            verts_f.append(bm.verts.new((u * 0.92, thickness, v * 0.92)))
    f_front = bm.faces.new(verts_f if axis == "+X" else list(reversed(verts_f)))
    f_front.material_index = 1
    bm.faces.new(list(reversed(verts_b)) if axis == "+X" else verts_b).material_index = 0
    for i in range(8):
        j = (i + 1) % 8
        q = (verts_b[i], verts_b[j], verts_f[j], verts_f[i]) if axis == "+X" else (verts_b[j], verts_b[i], verts_f[i], verts_f[j])
        bm.faces.new(q).material_index = 0
        # Perimeter mounting rivets around octagonal SPY-1 bezel
        th_r = math.radians(22.5 + 45.0 * (i + 0.5))
        ru, rv = radius * 0.84 * math.cos(th_r), radius * 0.84 * math.sin(th_r)
        rmat = Matrix.Translation((thickness + 0.03, ru, rv)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y") if axis == "+X" else Matrix.Translation((ru, thickness + 0.03, rv)) @ Matrix.Rotation(-0.5 * math.pi, 4, "X")
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.075, radius2=0.065, depth=0.06, matrix=rmat)
        for v_r in res["verts"]:
            for fc in v_r.link_faces:
                fc.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat_frame)
    me.materials.append(mat_face)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = center
    es = obj.modifiers.new("SPY1_EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(35.0)
    return _link(col, obj, parent)


def _make_satcom_dome(col: Any, name: str, loc: tuple[float, float, float], rad: float, mat_dome: Any, mat_base: Any, make_cyl: Callable[..., Any], parent: Any) -> Any:
    """Naval SATCOM fibreglass radome sphere seated on smooth cylindrical steel pedestal."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=rad)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat_dome)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    dome = bpy.data.objects.new(name, me)
    dome.location = (loc[0], loc[1], loc[2] + rad * 0.85)
    make_cyl(col, f"{name}_Pedestal", (loc[0], loc[1], loc[2] - 0.8), (loc[0], loc[1], loc[2] + rad * 0.25), rad * 0.58, mat_base, parent, segs=24)
    return _link(col, dome, parent)


def _make_valve_wheel(col: Any, name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], rad: float, mat_red: Any, mat_brass: Any, parent: Any) -> Any:
    """Cast-iron dark iron-red spoked steam handwheel with tapered cylindrical spokes & central hex hub nut."""
    bm = bmesh.new()
    n_seg, n_min, r_tube = 28, 12, rad * 0.135
    rings = []
    for i in range(n_seg):
        th = 2.0 * math.pi * i / n_seg
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(n_min):
            ph = 2.0 * math.pi * j / n_min
            rr = rad + r_tube * math.cos(ph)
            ring.append(bm.verts.new((rr * ct, rr * st, r_tube * math.sin(ph))))
        rings.append(ring)
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        for j in range(n_min):
            jnext = (j + 1) % n_min
            bm.faces.new((rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext])).material_index = 0
    # 5 smooth cast-iron tapered cylindrical spokes (ZERO cube spokes!)
    for k in range(5):
        ang = 2.0 * math.pi * k / 5.0
        sp_m = Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((rad * 0.50, 0.0, 0.0)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=rad * 0.095, radius2=rad * 0.068, depth=rad * 0.86, matrix=sp_m)
    # Cast-iron central hub boss + brass stem + crisp central hex hub nut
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
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = loc, Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    es = obj.modifiers.new("Valve_EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(38.0)
    return _link(col, obj, parent)


def build_island_superstructure(col: Any, mats: dict[str, Any], root: Any, make_box: Callable[..., Any], make_cyl: Callable[..., Any], import_glb: Callable[..., Any]) -> Any:
    """Seat smooth weathered Nimitz/Ford island tower aft/port with recessed bridge glass, louvers, SPY-1, domes & whips."""
    isl_root, isl_meshes = import_glb(col, "carrier_island_tower.glb", "Env_Carrier_Island_Root", root)
    isl_root.location, isl_root.rotation_euler, isl_root.scale = (-31.5, 45.0, 0.0), Euler((0.0, 0.0, -0.5 * math.pi), "XYZ"), (0.68, 0.68, 0.68)
    tower_mesh = None
    for m_obj in isl_meshes:
        if "tower" in m_obj.name.lower():
            tower_mesh = m_obj
        for i, sl in enumerate(m_obj.material_slots):
            sn = sl.name.lower()
            m_obj.data.materials[i] = mats["island_bridge_glass"] if any(k in sn for k in ("glass", "window", "bridge")) else (mats["island_radar_panel"] if "radar" in sn else mats["carrier_hull_grey"])
        for p in m_obj.data.polygons:
            p.use_smooth = True
        m_obj.data.update()
        es = m_obj.modifiers.new("Island_EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle = True, math.radians(35.0)

    # Strictly flush recessed bridge windows inside verified flat tower faces (+X wall X=7.14, +Y wall Y=9.53)
    frm_m, gls_m, rad_m = mats["island_window_frame"], mats["island_bridge_glass"], mats["island_radar_panel"]
    bridge_specs = (
        (1, "+X", (7.05, 7.16, 0.60, 10.60, 17.50, 19.10), 6),
        (2, "+X", (7.05, 7.16, 0.60, 10.20, 21.60, 23.20), 6),
        (3, "+X", (7.05, 7.16, -7.20, 7.20, 31.10, 32.50), 7),
        (4, "+Y", (-7.10, 6.10, 9.43, 9.54, 31.10, 32.50), 7),
    )
    for bi, axis, bb, n_mul in bridge_specs:
        x0, x1, y0, y1, z0, z1 = bb
        make_box(col, f"Env_Island_BridgeGlass_{bi}", bb, gls_m, isl_root, uv_scale=0.25)
        if axis == "+X":
            make_box(col, f"Env_Island_WinFrameTop_{bi}", (7.02, 7.24, y0 - 0.14, y1 + 0.14, z1, z1 + 0.22), frm_m, isl_root)
            make_box(col, f"Env_Island_WinFrameBot_{bi}", (7.02, 7.24, y0 - 0.14, y1 + 0.14, z0 - 0.22, z0), frm_m, isl_root)
            for k in range(n_mul + 1):
                my = C.lerp(y0, y1, k / float(n_mul))
                make_box(col, f"Env_Island_Mullion_{bi}_{k}", (7.04, 7.22, my - 0.08, my + 0.08, z0, z1), frm_m, isl_root)
        else:
            make_box(col, f"Env_Island_WinFrameTop_{bi}", (x0 - 0.14, x1 + 0.14, 9.40, 9.62, z1, z1 + 0.22), frm_m, isl_root)
            make_box(col, f"Env_Island_WinFrameBot_{bi}", (x0 - 0.14, x1 + 0.14, 9.40, 9.62, z0 - 0.22, z0), frm_m, isl_root)
            for k in range(n_mul + 1):
                mx = C.lerp(x0, x1, k / float(n_mul))
                make_box(col, f"Env_Island_Mullion_{bi}_{k}", (mx - 0.08, mx + 0.08, 9.42, 9.60, z0, z1), frm_m, isl_root)

    # Dark metallic intake louvers on +X island wall for realistic naval carrier architectural detail
    for li, (ly0, ly1, lz0) in enumerate(((-6.40, -1.60, 12.20), (-6.40, -1.60, 18.20), (1.40, 6.20, 12.20)), start=1):
        make_box(col, f"Env_Island_LouverBox_{li}", (7.04, 7.22, ly0, ly1, lz0, lz0 + 2.40), frm_m, isl_root)
        for sl_i in range(6):
            sz = lz0 + 0.22 + sl_i * 0.38
            make_box(col, f"Env_Island_LouverSlat_{li}_{sl_i}", (7.14, 7.34, ly0 + 0.10, ly1 - 0.10, sz, sz + 0.10), rad_m, isl_root)

    # Perimeter catwalk decks + safety railings anchored flush on +X (X=7.14) and +Y (Y=9.53) faces
    for ci, (z_cw, y0, y1) in enumerate(((16.75, 0.20, 11.40), (20.90, 0.20, 11.00), (30.35, -7.60, 7.60)), start=1):
        make_box(col, f"Env_Island_CatwalkX_{ci}", (7.10, 8.38, y0, y1, z_cw - 0.18, z_cw), rad_m, isl_root)
        make_box(col, f"Env_Island_RailTopX_{ci}", (8.28, 8.38, y0, y1, z_cw + 0.96, z_cw + 1.06), rad_m, isl_root)
        make_box(col, f"Env_Island_RailMidX_{ci}", (8.28, 8.38, y0, y1, z_cw + 0.48, z_cw + 0.56), rad_m, isl_root)
        for k in range(6):
            sy = C.lerp(y0 + 0.2, y1 - 0.2, k / 5.0)
            make_box(col, f"Env_Island_PostX_{ci}_{k}", (8.28, 8.38, sy - 0.05, sy + 0.05, z_cw, z_cw + 1.02), rad_m, isl_root)
    make_box(col, "Env_Island_CatwalkY_Top", (-7.40, 6.40, 9.48, 10.68, 30.17, 30.35), rad_m, isl_root)
    make_box(col, "Env_Island_RailTopY_Top", (-7.40, 6.40, 10.58, 10.68, 31.31, 31.41), rad_m, isl_root)
    make_box(col, "Env_Island_RailMidY_Top", (-7.40, 6.40, 10.58, 10.68, 30.83, 30.91), rad_m, isl_root)

    # Phased-array SPY-1 radar octagons flush on +X and +Y walls (BVH-verified bow face Y)
    bow_y = 10.85
    if tower_mesh is not None:
        bpy.context.view_layer.update()
        bvh = BVHTree.FromObject(tower_mesh, bpy.context.evaluated_depsgraph_get())
        hit, _, _, _ = bvh.ray_cast(Vector((-0.5, 20.0, 26.8)), Vector((0.0, -1.0, 0.0)))
        if hit is not None:
            bow_y = float(hit.y) - 0.05
    _make_spy1_octagon(col, "Env_Island_SPY1_Deck", (7.12, 4.60, 26.80), 2.35, 0.28, "+X", rad_m, mats["island_spy1_face"], isl_root)
    _make_spy1_octagon(col, "Env_Island_SPY1_Bow", (-0.50, bow_y, 26.80), 2.35, 0.28, "+Y", rad_m, mats["island_spy1_face"], isl_root)

    # Smooth high-segment mast, yardarms, 6 HF/UHF communication whips & 3 SATCOM dish domes
    make_cyl(col, "Env_Island_RadarMast", (0.0, 0.0, 36.2), (0.0, 0.0, 44.2), 2.35, rad_m, isl_root, segs=28, r1=1.35)
    make_cyl(col, "Env_Island_YardarmX", (-6.8, 0.0, 40.6), (6.8, 0.0, 40.6), 0.34, rad_m, isl_root, segs=18)
    make_cyl(col, "Env_Island_YardarmY", (0.0, -5.6, 41.8), (0.0, 5.6, 41.8), 0.28, rad_m, isl_root, segs=18)
    for wi, (wx, wy, wz0, wz1) in enumerate((
        (6.4, 7.6, 33.8, 43.2), (6.4, -7.2, 33.8, 42.4), (-6.8, 7.4, 33.8, 43.8),
        (-6.8, -7.2, 33.8, 42.0), (4.6, 0.0, 40.6, 49.5), (-4.6, 0.0, 40.6, 48.8),
    ), start=1):
        make_cyl(col, f"Env_Island_CommWhip_{wi}", (wx, wy, wz0), (wx, wy, wz1), 0.075, rad_m, isl_root, segs=12, r1=0.022)
    for di, (dx, dy, dz, dr) in enumerate(((4.2, -5.4, 34.4, 1.15), (-4.4, 5.6, 34.4, 1.05), (4.2, 6.2, 34.4, 0.95)), start=1):
        _make_satcom_dome(col, f"Env_Island_SatcomDome_{di}", (dx, dy, dz), dr, mats["satcom_radome_white"], rad_m, make_cyl, isl_root)
    # Crisp painted white US Navy hull number "78" mounted flush on Haze Grey island +X flight-deck face
    hn_c = bpy.data.curves.new("Env_Island_HullNum_Curve", type="FONT")
    hn_c.body, hn_c.size, hn_c.extrude, hn_c.align_x, hn_c.align_y = "78", 5.8, 0.04, "CENTER", "CENTER"
    hn_o = bpy.data.objects.new("Env_Island_HullNum_78", hn_c)
    hn_o.location, hn_o.rotation_euler = (7.22, -2.60, 26.80), Euler((0.5 * math.pi, 0.0, 0.5 * math.pi), "XYZ")
    hn_o.data.materials.append(mats["stencil_brand"])
    _link(col, hn_o, isl_root)
    return isl_root


def build_parked_wingmen(col: Any, mats: dict[str, Any], root: Any, import_glb: Callable[..., Any]) -> list[Any]:
    """Import parked F-14 wingmen on port apron, hidden during below-deck cutaway (f=786..1390) & bow water-brake (f=1811..1910)."""
    wingmen: list[Any] = []
    scorch_m = mats["jbd_scorch_steel"]
    ext_vis = ((1, C.EV["cutaway_dive"] - 1), (1391, 1810), (1911, C.TOTAL_FRAMES))
    for idx, (wx, wy, yaw_deg) in enumerate(((-36.0, 34.5, -112.0), (38.0, 38.5, -135.0)), start=1):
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


def build_gallery_machinery(col: Any, mats: dict[str, Any], gal: Any, floor_z: float, make_box: Callable[..., Any], make_cyl: Callable[..., Any], import_glb: Callable[..., Any], make_stencil: Callable[..., Any]) -> None:
    """Populate raised dark below-deck gallery (`Z=-1.42`) with floor ribs to X=91.44, crossover pipes, iron-red valves & nameplate."""
    bh, pipe_m, br_m, rd_m = mats["trough_bulkhead"], mats["steam_pipe_insulated"], mats["brass_valve"], mats["valve_wheel_red"]
    rib_xs = [round(-5.2 + 1.2 * k, 2) for k in range(24)] + [85.4, 86.2, 87.0, 87.8, 88.6, 89.4, 90.2, 91.0, 91.36]
    for ri, rx in enumerate(rib_xs):
        y_min = -1.65 if rx >= 86.0 else -6.10
        make_box(col, f"Env_Gal_FloorRib_{ri:02d}", (rx - 0.08, rx + 0.08, y_min, 2.65, floor_z, floor_z + 0.11), bh, gal, uv_scale=0.35)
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

    # Dark parkerized steel bolted nameplate for razor-sharp "CAT-1 // GOYAL S MO" contrast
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
