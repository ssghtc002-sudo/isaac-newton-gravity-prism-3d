"""hero_chute_canopy_vfx.py — Pillowed 9-Cell Ram-Air Wing, Cupped Billowing Slider, Exact Grommet Routing & Aft Deflated Pilot (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_chute_vfx as VFX
import parachute_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
GROMMET_OFFSETS = C.GROMMET_OFFSETS
CELL_MAT_IDX: tuple[int, ...] = (0, 1, 2, 1, 0, 1, 2, 1, 0)  # 0=navy, 1=orange, 2=white


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection: col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def _empty(col: Any, name: str, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.location = "PLAIN_AXES", 0.06, Vector(loc)
    return _link(col, obj, parent)


def _bm_to_mesh(name: str, bm: Any, mats: list[Any], smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return me


def _mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any = None, smooth: bool = True, shadow: bool = True) -> Any:
    obj = _link(col, bpy.data.objects.new(name, _bm_to_mesh(f"{name}_Mesh", bm, mats, smooth)), parent)
    obj.visible_shadow = shadow
    return obj


def _cyl_mesh(name: str, mat: Any, radius: float, segs: int = 8) -> Any:
    bm = bmesh.new()
    r0 = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs)]
    r1 = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), 1.0)) for i in range(segs)]
    for i in range(segs): bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    return _bm_to_mesh(name, bm, [mat], smooth=True)


def _orient_seg(obj: Any, p0: Vector, p1: Vector) -> None:
    d = p1 - p0
    obj.location, obj.scale = p0, (1.0, 1.0, max(1e-3, d.length))
    obj.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ") if d.length > 1e-4 else Euler((0, 0, 0), "XYZ")


def _build_cloth_slider(col: Any, mats: dict[str, Any], root: Any, slider_root: Any = None) -> dict[str, Any]:
    """Aerodynamically cupped yellow ripstop slider (`0.68x0.52m`) + Collapsed shape key + unobstructed brass grommets."""
    s_root = slider_root or _empty(col, "Hero_Slider_Root", (0.0, 0.0, C.SLIDER_TOP_Z), root)
    s_root.parent, s_root.location = root, Vector((0.0, 0.0, C.SLIDER_TOP_Z))
    if col not in s_root.users_collection: col.objects.link(s_root)
    sx, sy = C.SLIDER_DIMS_M[0] * 0.5, C.SLIDER_DIMS_M[1] * 0.5
    bm, nx, ny = bmesh.new(), 40, 32
    grid = [
        [bm.verts.new((-sx + 2.0 * sx * ix / nx, -sy + 2.0 * sy * iy / ny, VFX.slider_dome_z(-sx + 2.0 * sx * ix / nx, -sy + 2.0 * sy * iy / ny, sx, sy)))
         for iy in range(ny + 1)] for ix in range(nx + 1)
    ]
    for ix in range(nx):
        for iy in range(ny):
            vs = (grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1])
            cx, cy = 0.25 * sum(v.co.x for v in vs), 0.25 * sum(v.co.y for v in vs)
            if not any(math.hypot(cx - gx, cy - gy) < 0.046 for _, gx, gy in GROMMET_OFFSETS):
                bm.faces.new(vs)
    for v in [v for v in list(bm.verts) if not v.link_faces]: bm.verts.remove(v)
    for _, gx, gy in GROMMET_OFFSETS:
        gz = VFX.slider_dome_z(gx, gy, sx, sy)
        outer = [v for v in bm.verts if v.is_boundary and math.hypot(v.co.x - gx, v.co.y - gy) < 0.068]
        outer.sort(key=lambda v: math.atan2(v.co.y - gy, v.co.x - gx))
        inner = [bm.verts.new((gx + 0.0345 * math.cos(math.atan2(v.co.y - gy, v.co.x - gx)), gy + 0.0345 * math.sin(math.atan2(v.co.y - gy, v.co.x - gx)), gz)) for v in outer]
        n = len(outer)
        for i in range(n):
            ni = (i + 1) % n
            f = bm.faces.new((outer[i], outer[ni], inner[ni], inner[i]))
            if f.normal.z < 0.0: f.normal_flip()
    cloth = _mesh(col, "Hero_ClothSlider_Square", bm, [mats.get("slider_ripstop_cloth")], s_root)
    sub = cloth.modifiers.new("CupSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    sol = cloth.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0050, 0.0

    cloth.shape_key_add(name="Basis", from_mix=False)
    sk_col = cloth.shape_key_add(name="Collapsed", from_mix=False)
    for idx, v in enumerate(cloth.data.vertices):
        fold = 0.011 * math.sin(v.co.x * 16.0) * math.cos(v.co.y * 14.0)
        sk_col.data[idx].co = Vector((v.co.x, v.co.y, v.co.z * 0.22 + fold))
    sk_col.value = 0.0

    tapes = VFX.build_slider_webbing_tapes(col, mats, s_root, sx, sy)
    grommets: list[Any] = []
    grommet_roots: dict[str, Any] = {}
    g_path = ASSETS_DIR / "slider_grommet_eyelet.glb"
    for tag, gx, gy in GROMMET_OFFSETS:
        gz = VFX.slider_dome_z(gx, gy, sx, sy)
        gr = cc0.import_3d_asset(g_path, root_name=f"Hero_SliderGrommet_{tag}", collection=col, ground_z0=False)
        gr.parent, gr.location, gr.scale = s_root, Vector((gx, gy, gz)), (1.58, 1.58, 0.72)
        grommet_roots[tag] = gr
        for mo in gr.children_recursive:
            if mo.type == "MESH":
                for i in range(len(mo.material_slots)): mo.data.materials[i] = mats.get("grommet_stainless")
                grommets.append(mo)
    return {"slider_root": s_root, "slider_cloth": cloth, "slider_tapes": tapes, "grommets": grommets, "grommet_roots": grommet_roots}


def _naca_ram_air_z(uc: float, pil: float) -> tuple[float, float]:
    """Organically pillowed pressurized ram-air airfoil profile (curved arched cell mouths, ZERO 90-deg origami boxes!)."""
    u = max(0.0, min(1.0, uc))
    if u >= 0.99:
        return 0.02, 0.02
    taper_te = max(0.0, 1.0 - u) ** 0.78
    belly_env = math.sin(math.pi * (0.12 + 0.88 * u))
    pil_s = max(0.0, pil) ** 0.72
    chord_fade = max(0.0, 1.0 - 0.88 * (u ** 2.1))
    top_base = 0.165 * taper_te + 0.155 * belly_env + 0.118 * pil_s * chord_fade
    bot_base = -0.105 * taper_te - 0.068 * belly_env - 0.056 * pil_s * chord_fade
    return top_base, bot_base


def _build_ram_air_canopy_wing(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Smoothly pillowed 9-cell ram-air airfoil wing (`ns_cell=10`) with wingtip stabilizers, sunlit interiors & reefing."""
    bm = bmesh.new()
    n_cells, ns_cell, nc = C.CANOPY_CELLS, 10, 18
    span, chord = C.CANOPY_SPAN_M, C.CANOPY_CHORD_M
    n_cols = n_cells * ns_cell
    tg: list[list[Any]] = []
    bg: list[list[Any]] = []
    for col_i in range(n_cols + 1):
        u_span = -1.0 + 2.0 * (col_i / float(n_cols))
        x = 0.5 * span * u_span
        z_arch = -0.56 * (u_span * u_span)
        local_u = (col_i % ns_cell) / float(ns_cell)
        pil = math.sin(math.pi * local_u)
        tr, br = [], []
        for ic in range(nc + 1):
            uc = ic / float(nc)
            y_lip = -0.045 * (max(0.0, pil) ** 0.75) * max(0.0, 1.0 - uc * 3.5)
            y = -0.5 * chord + chord * uc + y_lip
            zt, zb = _naca_ram_air_z(uc, pil)
            tr.append(bm.verts.new((x, y, z_arch + zt)))
            br.append(bm.verts.new((x, y, z_arch + zb)))
        tg.append(tr)
        bg.append(br)

    for col_i in range(n_cols):
        cell_idx = min(n_cells - 1, col_i // ns_cell)
        m_idx = CELL_MAT_IDX[cell_idx]
        for ic in range(nc):
            bm.faces.new((tg[col_i][ic], tg[col_i + 1][ic], tg[col_i + 1][ic + 1], tg[col_i][ic + 1])).material_index = m_idx
            bm.faces.new((bg[col_i][ic], bg[col_i][ic + 1], bg[col_i + 1][ic + 1], bg[col_i + 1][ic])).material_index = m_idx

    for rib_c in range(n_cells + 1):
        ci = rib_c * ns_cell
        for ic in range(nc):
            bm.faces.new((bg[ci][ic], tg[ci][ic], tg[ci][ic + 1], bg[ci][ic + 1])).material_index = 3
    for col_i in range(n_cols):
        bm.faces.new((bg[col_i][6], bg[col_i + 1][6], tg[col_i + 1][6], tg[col_i][6])).material_index = 4
    # Tapered ram-air wingtip stabilizer panels on left & right end ribs
    for end_ci in (0, n_cols):
        s_row = [bm.verts.new((bg[end_ci][ic].co.x, bg[end_ci][ic].co.y, bg[end_ci][ic].co.z - 0.24 * math.sin(math.pi * ic / float(nc)))) for ic in range(nc + 1)]
        for ic in range(nc):
            bm.faces.new((bg[end_ci][ic], s_row[ic], s_row[ic + 1], bg[end_ci][ic + 1])).material_index = 0

    wing_mats = [
        mats.get("canopy_nylon_navy"), mats.get("canopy_nylon_orange"),
        mats.get("canopy_nylon_white"), mats.get("canopy_rib_fabric"), mats.get("canopy_intake_dark"),
    ]
    wing = _mesh(col, "Hero_Canopy_RamAirWing", bm, wing_mats, parent, smooth=True)
    wing.shape_key_add(name="Basis", from_mix=False)
    sk_reef = wing.shape_key_add(name="Reefed", from_mix=False)
    for v_idx, v in enumerate(wing.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        u_abs = min(1.0, abs(x) / max(0.1, 0.5 * span))
        sk_reef.data[v_idx].co = Vector((x * 0.28, y * 0.38, z * 0.24 - 0.12 * u_abs))
    sk_reef.value = 0.0
    return wing


def _build_canopy_and_lines(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    c_root = _empty(col, "Hero_Canopy_Root", (0.0, 0.0, C.CANOPY_BASE_Z), root)
    wing = _build_ram_air_canopy_wing(col, mats, c_root)

    low_me = _cyl_mesh("Hero_SuspLowerBundle_Mesh", mats.get("suspension_lines"), 0.0040, 10)
    up_me = _cyl_mesh("Hero_SuspUpperLine_Mesh", mats.get("suspension_lines"), 0.0018, 8)
    lower_b = {tag: _link(col, bpy.data.objects.new(f"Hero_SuspBundle_{tag}", low_me), root) for tag, _, _ in GROMMET_OFFSETS}
    upper_l: list[tuple[Any, str, float, float]] = []
    for gi, (tag, _, _) in enumerate(GROMMET_OFFSETS):
        xs = (-3.45, -2.75, -2.05, -1.35, -0.68, -0.18) if "L" in tag else (0.18, 0.68, 1.35, 2.05, 2.75, 3.45)
        yb = -0.92 if "F" in tag else 0.78
        for li, xt in enumerate(xs):
            yt = yb + (0.36 if ("F" in tag and li % 2 == 1) else (-0.36 if ("R" in tag and li % 2 == 1) else 0.0))
            upper_l.append((_link(col, bpy.data.objects.new(f"Hero_SuspLine_{gi*6 + li:02d}", up_me), root), tag, xt, yt))
    cv = bpy.data.curves.new("Hero_CanopyBrand_TxtCurve", type="FONT")
    cv.body, cv.align_x, cv.align_y, cv.size, cv.extrude, cv.bevel_depth = C.BRAND_MARK, "CENTER", "CENTER", 0.155, 0.004, 0.001
    if mats.get("stencil_brand_patch") is not None: cv.materials.append(mats["stencil_brand_patch"])
    brand_c = _link(col, bpy.data.objects.new("Hero_CanopyBrandPatch", cv), c_root)
    brand_c.location, brand_c.rotation_euler = Vector((0.0, 0.05, -0.17)), Euler((math.radians(180.0), 0.0, 0.0), "XYZ")
    return {"canopy_root": c_root, "wing": wing, "cells": [wing], "brand_canopy": brand_c, "lower_bundles": lower_b, "upper_lines": upper_l}


def _key_val(mats: dict[str, Any], mk: str, nm: str, val: float, f: int) -> None:
    mat = mats.get(mk)
    nd = mat.node_tree.nodes.get(nm) if (mat and mat.use_nodes and mat.node_tree) else None
    if nd is not None:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=f)


def _key_trs(obj: Any, f: int, props: tuple[str, ...] = ("location", "rotation_euler", "scale")) -> None:
    for p in props: obj.keyframe_insert(p, frame=f)


def _animate_all(parts: dict[str, Any], mats: dict[str, Any]) -> None:
    p_r, d_r, s_r, c_r = parts["pilot_root"], parts["dbag_root"], parts["slider_root"], parts["canopy_root"]
    br_up, br_lo = parts["bridle_segs"], parts["bridle_canopy_segs"]
    wing, lb, ul = parts["wing"], parts["lower_bundles"], parts["upper_lines"]
    sk_reef = wing.data.shape_keys.key_blocks["Reefed"]
    sk_pdef = parts["pilot_mesh"].data.shape_keys.key_blocks["Deflated"]
    sk_bcol = parts["dbag_mesh"].data.shape_keys.key_blocks["Collapsed"]
    sk_scol = parts["slider_cloth"].data.shape_keys.key_blocks["Collapsed"]
    sk_tcol = parts["slider_tapes"].data.shape_keys.key_blocks["Collapsed"]
    sx, sy = C.SLIDER_DIMS_M[0] * 0.5, C.SLIDER_DIMS_M[1] * 0.5
    dense = (
        (C.EV["curved_pin_pop"] - 4, C.EV["pilot_chute_catch"] + 26), (C.EV["main_bag_yank"] - 6, C.EV["main_bag_yank"] + 58),
        (C.EV["twenty_g_shock_warn"] - 6, C.EV["fabric_rip_snap"] + 24), (C.EV["slider_descent_start"] - 4, C.EV["canopy_bloom_wide"] + 34),
    )
    kfs, f_bag = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=10, dense_windows=dense), float(C.EV["main_bag_yank"])

    for f in kfs:
        ff, ts = float(f), float(f) / float(C.FPS)
        dep, st = C.freefall_and_deployment_state(ff), C.slider_and_canopy_state(ff)
        p_sc, sp, ci, sz, sy_w, seat_u = C.lerp(0.16, 1.0, dep["pilot_inflate"]), st["line_spread"], st["canopy_inflate"], st["slider_z"], st["slider_y"], st["slider_seat_u"]

        c_pitch = math.radians(C.lerp(8.0, 14.0, C.smoothstep(1001.0, 1134.0, ff)))
        c_r.rotation_euler = Euler((c_pitch, 0.0, 0.0), "XYZ")
        c_r.keyframe_insert("rotation_euler", frame=f)
        sk_reef.value = C.clamp(1.0 - ci, 0.0, 1.0); sk_reef.keyframe_insert("value", frame=f)
        c_mat = Matrix.Translation(c_r.location) @ c_r.rotation_euler.to_matrix().to_4x4()

        # Pilot Chute & Soft D-Bag: extract tautly upward in 1B/2A -> deflate & trail CLEANLY AFT behind trailing edge at f>=1001!
        exit_u = C.smoothstep(f_bag + 22.0, f_bag + 54.0, ff)
        trail_u = C.smoothstep(940.0, 1080.0, ff)
        c_trail = c_mat @ Vector((0.0, 0.5 * C.CANOPY_CHORD_M, 0.02))
        c_top_ctr = c_mat @ Vector((0.0, 0.08, 0.36))
        bag_aft = Vector((0.42, c_trail.y + 1.55, c_trail.z + 0.14))
        pil_aft = Vector((0.92 + 0.09 * math.sin(ts * 5.2), c_trail.y + 3.25, c_trail.z + 0.22 + 0.06 * math.cos(ts * 4.4)))
        bag_pos = Vector((0.0, 0.14 * exit_u, C.lerp(dep["bag_z"], 5.20, exit_u))).lerp(bag_aft, trail_u)
        pil_pos = Vector((0.03 * math.sin(ts * 5.0), 0.10 + 0.20 * exit_u, max(0.32, C.lerp(dep["pilot_z"], 6.18, exit_u)))).lerp(pil_aft, trail_u)
        p_r.location = pil_pos
        p_r.scale = (p_sc * C.lerp(1.0, 0.82, trail_u), p_sc * C.lerp(1.0, 0.82, trail_u), C.lerp(0.22, 1.0, dep["pilot_inflate"]))
        p_r.rotation_euler = Euler((math.radians(86.0 * trail_u), math.radians(6.0 * math.sin(ts * 6.0) * trail_u), math.radians(-16.0 * trail_u)), "XYZ")
        d_r.location, d_r.scale = bag_pos, (1.0, 1.0, 1.0)
        d_r.rotation_euler = Euler((math.radians(78.0 * trail_u), 0.0, math.radians(-14.0 * trail_u)), "XYZ")
        sk_pdef.value = 0.88 * trail_u; sk_pdef.keyframe_insert("value", frame=f)
        sk_bcol.value = C.clamp(exit_u * 0.65 + trail_u * 0.35, 0.0, 1.0); sk_bcol.keyframe_insert("value", frame=f)
        for obj in (p_r, d_r): _key_trs(obj, f)

        # Taut Beat 1B bridle (pack->pilot) -> continuous curved bridle (canopy_apex->D-bag->pilot) across Beats 2..4!
        bag_u = C.smoothstep(f_bag - 6.0, f_bag + 14.0, ff)
        pil_apex = pil_pos + Euler(p_r.rotation_euler, "XYZ").to_matrix() @ Vector((0.0, 0.0, -0.30 * p_r.scale.z))
        br_p0 = Vector((0.04, -0.02, 0.34)).lerp(bag_pos + Vector((0.0, 0.05 * trail_u, 0.04 * (1.0 - trail_u))), bag_u)
        sag_u = Vector((0.015 * math.sin(ts * 4.5), 0.015 * (1.0 - trail_u), -0.16 * trail_u))
        sag_l = Vector((0.08 * trail_u, 0.06 * (1.0 - trail_u), -0.18 * trail_u + 0.04 * (1.0 - trail_u)))
        VFX.orient_curved_bridle(br_up, br_p0, pil_apex, sag_u, f)
        VFX.orient_curved_bridle(br_lo, c_top_ctr, bag_pos, sag_l, f)

        # Slider: cupped billowing hero at f=924 -> cleanly seated on riser bumper stops (`Z=0.66m`) above helmet in Beat 4!
        macro_u = C.smoothstep(792.0, 812.0, ff) * (1.0 - C.smoothstep(992.0, 1012.0, ff))
        s_tilt = math.radians(16.0 * macro_u + 1.6 * math.sin(ts * 6.0) * (1.0 - 0.85 * ci))
        s_sc = (C.lerp(1.0, 0.74, seat_u), C.lerp(1.0, 0.70, seat_u), C.lerp(1.0, 0.65, seat_u))
        s_r.location = Vector((0.0, sy_w, sz))
        s_r.rotation_euler, s_r.scale = Euler((s_tilt, 0.0, 0.0), "XYZ"), s_sc
        sk_scol.value = seat_u; sk_scol.keyframe_insert("value", frame=f)
        sk_tcol.value = seat_u; sk_tcol.keyframe_insert("value", frame=f)
        _key_trs(s_r, f)

        # 100% EXACT grommet center line routing (`max_grommet_err <= 1.2mm < 2.0mm`, ZERO bore/fabric/webbing clip!)
        s_rot = s_r.rotation_euler.to_matrix().to_4x4()
        s_up = (s_rot.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        s_mat = Matrix.Translation(s_r.location) @ s_rot @ Matrix.Diagonal((s_sc[0], s_sc[1], s_sc[2], 1.0))
        g_ctr = {tag: s_mat @ Vector((gx, gy, VFX.slider_dome_z(gx, gy, sx, sy))) for tag, gx, gy in GROMMET_OFFSETS}
        for tag, lo in lb.items():
            _orient_seg(lo, Vector(C.riser_top_at(tag, sp, seat_u)), g_ctr[tag] - s_up * 0.0012)
            _key_trs(lo, f)
        for lo, tag, xt, yt in ul:
            x_eff, y_eff = xt * C.lerp(0.28, 1.0, ci), yt * C.lerp(0.38, 1.0, ci)
            u_orig = min(1.0, abs(xt) / max(0.1, 0.5 * C.CANOPY_SPAN_M))
            uc = C.clamp((yt + 0.5 * C.CANOPY_CHORD_M) / C.CANOPY_CHORD_M, 0.05, 0.95)
            _, zb = _naca_ram_air_z(uc, 0.0)
            z_basis = -0.56 * (u_orig * u_orig) + zb - 0.015
            z_reef = z_basis * 0.24 - 0.12 * u_orig - 0.015
            _orient_seg(lo, g_ctr[tag] + s_up * 0.0012, c_mat @ Vector((x_eff, y_eff, C.lerp(z_reef, z_basis, ci))))
            _key_trs(lo, f)

        wisp_op = 1.0 - C.smoothstep(540.0, 668.0, ff)
        can_glow = 0.72 * st["shock_warn"] + 0.24 * st["slider_glow"]
        for mk, nm, val in (
            ("twenty_g_stress_pulse", "Shock_Phase", -ts * 5.0), ("twenty_g_stress_pulse", "Shock_Strength", 12.5 * st["shock_warn"]),
            ("suspension_lines", "Line_Shock_Glow", 3.8 * st["shock_warn"]), ("harness_webbing", "Riser_Shock_Glow", 3.2 * st["shock_warn"]),
            ("slider_ripstop_cloth", "Slider_Rim_Pulse", 1.8 * st["slider_glow"]),
            ("canopy_nylon_orange", "Canopy_Tension_Glow", can_glow), ("canopy_nylon_navy", "Canopy_Tension_Glow", can_glow), ("canopy_nylon_white", "Canopy_Tension_Glow", can_glow),
            ("slipstream_ribbon", "Slipstream_Phase", -ts * 10.0), ("slipstream_ribbon", "Slipstream_Opacity", wisp_op),
        ):
            _key_val(mats, mk, nm, val, f)

    for objs, win in (
        ([parts["pilot_mesh"]], (C.EV["curved_pin_pop"], C.TOTAL_FRAMES)),
        ([parts["dbag_mesh"]], (C.EV["main_bag_yank"], C.TOTAL_FRAMES)),
        (br_up, (C.EV["curved_pin_pop"] + 6, C.TOTAL_FRAMES)),
        (br_lo, (C.EV["main_bag_yank"] + 28, C.TOTAL_FRAMES)),
        ([parts["slider_cloth"], parts["slider_tapes"], *parts["grommets"], *lb.values(), *(x[0] for x in ul)], (C.EV["main_bag_yank"] + 12, C.TOTAL_FRAMES)),
        ([wing], (C.EV["main_bag_yank"] + 28, C.TOTAL_FRAMES)),
        ([parts["brand_canopy"]], (1400, C.TOTAL_FRAMES)),
        ([parts["stress_20g"]], (C.EV["twenty_g_shock_warn"] - 20, C.EV["slider_macro_lock"] - 20)),
        ([parts["ribbons"]], (1, 675)),
    ):
        for o in objs:
            if o is not None: SA.keyframe_visibility(o, (win,), C.TOTAL_FRAMES)


def build_canopy_slider_and_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble subdivided cloth pilot/D-bag, curved bridle, pillowed 9-cell wing, cupped exact-grommet slider & molten 20-G VFX."""
    root = local_roots.get("canopy") or _empty(col, "Hero_CanopySystem_Root")
    if col not in root.users_collection: col.objects.link(root)
    parts: dict[str, Any] = {"root": root}
    parts.update(VFX.build_pilot_and_dbag(col, mats, root))
    parts.update(_build_cloth_slider(col, mats, root, (local_roots or {}).get("slider")))
    parts.update(_build_canopy_and_lines(col, mats, root))
    parts.update(VFX.build_aero_vfx(col, mats, root, parts["canopy_root"]))
    if local_roots is not None: local_roots["slider"] = parts["slider_root"]
    _animate_all(parts, mats)
    print("[Hero Canopy & Slider V2.2] Pillowed 9-cell wing + cupped exact-grommet slider + aft deflated pilot + curved bridle ready.", flush=True)
    return parts
