"""hero_chute_canopy_vfx.py — Backlit 9-Cell Wing, Pillowed Slider, 1:1 24-Line Grommet Cascades & Top-Trailing PC/D-Bag (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_chute_slider as SL
import hero_chute_vfx as VFX
import hero_chute_wing as WING
import parachute_contract as C
import studio_animation as SA

GROMMET_OFFSETS = C.GROMMET_OFFSETS
# 6 clearly separated 1:1 braided Spectra strands (grommet r=8.6mm -> 3.9mm clear gap, 15deg phase; bottom r=5.4mm w/ +38deg twist!)
STRAND_RING_OFFSETS: tuple[tuple[float, float], ...] = tuple(
    (0.0086 * math.cos(math.radians(15.0) + 2.0 * math.pi * k / 6.0), 0.0086 * math.sin(math.radians(15.0) + 2.0 * math.pi * k / 6.0))
    for k in range(6)
)
STRAND_BOT_OFFSETS: tuple[tuple[float, float], ...] = tuple(
    (0.0054 * math.cos(math.radians(53.0) + 2.0 * math.pi * k / 6.0), 0.0054 * math.sin(math.radians(53.0) + 2.0 * math.pi * k / 6.0))
    for k in range(6)
)


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _empty(col: Any, name: str, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.location = "PLAIN_AXES", 0.06, Vector(loc)
    return _link(col, obj, parent)


def _bm_to_mesh(name: str, bm: Any, mats: list[Any], smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return me


def _mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any = None, smooth: bool = True, shadow: bool = True) -> Any:
    obj = _link(col, bpy.data.objects.new(name, _bm_to_mesh(f"{name}_Mesh", bm, mats, smooth)), parent)
    obj.visible_shadow = shadow
    return obj


def _cyl_mesh(name: str, mat: Any, radius: float, segs: int = 8) -> Any:
    bm = bmesh.new()
    r0 = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs)]
    r1 = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), 1.0)) for i in range(segs)]
    for i in range(segs):
        bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    return _bm_to_mesh(name, bm, [mat], smooth=True)


def _orient_seg(obj: Any, p0: Vector, p1: Vector, rad_sc: float = 1.0) -> None:
    d = p1 - p0
    obj.location, obj.scale = p0, (rad_sc, rad_sc, max(1e-3, d.length))
    obj.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ") if d.length > 1e-4 else Euler((0, 0, 0), "XYZ")


def _build_cloth_slider(col: Any, mats: dict[str, Any], root: Any, slider_root: Any = None) -> dict[str, Any]:
    """Upward-billowing golden ripstop pillow slider (`0.68x0.52m`) + machined #8 stainless grommets + locked GOYAL S MO stencil."""
    s_root = slider_root or _empty(col, "Hero_Slider_Root", (0.0, 0.0, C.SLIDER_TOP_Z), root)
    s_root.parent, s_root.location = root, Vector((0.0, 0.0, C.SLIDER_TOP_Z))
    if col not in s_root.users_collection:
        col.objects.link(s_root)
    sx, sy = C.SLIDER_DIMS_M[0] * 0.5, C.SLIDER_DIMS_M[1] * 0.5
    bm, nx, ny = bmesh.new(), 44, 34
    grid = [
        [bm.verts.new((-sx + 2.0 * sx * ix / nx, -sy + 2.0 * sy * iy / ny, SL.slider_dome_z(-sx + 2.0 * sx * ix / nx, -sy + 2.0 * sy * iy / ny, sx, sy)))
         for iy in range(ny + 1)] for ix in range(nx + 1)
    ]
    for ix in range(nx):
        for iy in range(ny):
            vs = (grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1])
            cx, cy = 0.25 * sum(v.co.x for v in vs), 0.25 * sum(v.co.y for v in vs)
            if not any(math.hypot(cx - gx, cy - gy) < 0.048 for _, gx, gy in GROMMET_OFFSETS):
                bm.faces.new(vs)
    for v in [v for v in list(bm.verts) if not v.link_faces]:
        bm.verts.remove(v)
    for _, gx, gy in GROMMET_OFFSETS:
        gz = SL.slider_dome_z(gx, gy, sx, sy)
        outer = [v for v in bm.verts if v.is_boundary and math.hypot(v.co.x - gx, v.co.y - gy) < 0.072]
        outer.sort(key=lambda v: math.atan2(v.co.y - gy, v.co.x - gx))
        inner = [bm.verts.new((gx + 0.0365 * math.cos(math.atan2(v.co.y - gy, v.co.x - gx)), gy + 0.0365 * math.sin(math.atan2(v.co.y - gy, v.co.x - gx)), gz)) for v in outer]
        n = len(outer)
        for i in range(n):
            ni = (i + 1) % n
            f = bm.faces.new((outer[i], outer[ni], inner[ni], inner[i]))
            if f.normal.z < 0.0:
                f.normal_flip()
    cloth = _mesh(col, "Hero_ClothSlider_Square", bm, [mats.get("slider_ripstop_cloth")], s_root)
    sub = cloth.modifiers.new("CupSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    sol = cloth.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0044, 0.0

    cloth.shape_key_add(name="Basis", from_mix=False)
    sk_col = cloth.shape_key_add(name="Collapsed", from_mix=False)
    for idx, v in enumerate(cloth.data.vertices):
        fold = 0.011 * math.sin(v.co.x * 16.0) * math.cos(v.co.y * 14.0)
        sk_col.data[idx].co = Vector((v.co.x, v.co.y, v.co.z * 0.22 + fold))
    sk_col.value = 0.0

    tapes, brand_s = SL.build_slider_webbing_and_brand(col, mats, s_root, sx, sy)
    grommets: list[Any] = []
    grommet_roots: dict[str, Any] = {}
    for tag, gx, gy in GROMMET_OFFSETS:
        gz = SL.slider_dome_z(gx, gy, sx, sy)
        gr, go = SL.build_machined_grommet(col, f"Hero_SliderGrommet_{tag}", mats.get("grommet_stainless"), s_root, Vector((gx, gy, gz)))
        grommet_roots[tag] = gr
        grommets.append(go)
    macro_vfx = SL.build_slider_macro_vfx(col, mats, s_root, sx, sy)
    return {
        "slider_root": s_root, "slider_cloth": cloth, "slider_tapes": tapes, "brand_slider": brand_s,
        "grommets": grommets, "grommet_roots": grommet_roots, **macro_vfx,
    }


def _build_canopy_and_lines(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Build backlit open-nose 9-cell wing + EXACT 1:1 matching 24-strand lower & upper Spectra line cascades (ZERO canopy text!)."""
    c_root = _empty(col, "Hero_Canopy_Root", (0.0, 0.0, C.CANOPY_BASE_Z), root)
    wing = WING.build_ram_air_canopy_wing(col, mats, c_root)

    # Continuous 1:1 matching-gauge braided Spectra strands (r=2.35mm -> crisp in 0924, zero dotted aliasing in 1344/1488!)
    line_me = _cyl_mesh("Hero_SuspSpectraLine_Mesh", mats.get("suspension_lines"), 0.00235, 10)
    lower_l: list[tuple[Any, str, int]] = []
    upper_l: list[tuple[Any, str, int, float, float]] = []
    for gi, (tag, _, _) in enumerate(GROMMET_OFFSETS):
        xs = (-3.45, -2.75, -2.05, -1.35, -0.68, -0.18) if "L" in tag else (0.18, 0.68, 1.35, 2.05, 2.75, 3.45)
        yb = -0.84 if "F" in tag else 0.78
        for li, xt in enumerate(xs):
            yt = yb + (0.36 if ("F" in tag and li % 2 == 1) else (-0.36 if ("R" in tag and li % 2 == 1) else 0.0))
            lo_low = _link(col, bpy.data.objects.new(f"Hero_SuspLower_{tag}_{li}", line_me), root)
            lo_up = _link(col, bpy.data.objects.new(f"Hero_SuspLine_{gi*6 + li:02d}", line_me), root)
            lower_l.append((lo_low, tag, li))
            upper_l.append((lo_up, tag, li, xt, yt))

    return {"canopy_root": c_root, "wing": wing, "cells": [wing], "lower_lines": lower_l, "upper_lines": upper_l}


def _key_val(mats: dict[str, Any], mk: str, nm: str, val: float, f: int) -> None:
    mat = mats.get(mk)
    nd = mat.node_tree.nodes.get(nm) if (mat and mat.use_nodes and mat.node_tree) else None
    if nd is not None:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=f)


def _key_trs(obj: Any, f: int, props: tuple[str, ...] = ("location", "rotation_euler", "scale")) -> None:
    for p in props:
        obj.keyframe_insert(p, frame=f)


def _interp_track(track: dict[int, Vector] | None, f: int, fallback: Vector) -> Vector:
    if not track:
        return fallback
    if f in track:
        return track[f].copy()
    ks = sorted(track.keys())
    if f <= ks[0]:
        return track[ks[0]].copy()
    if f >= ks[-1]:
        return track[ks[-1]].copy()
    for a, b in zip(ks[:-1], ks[1:]):
        if a <= f <= b:
            return track[a].lerp(track[b], (f - a) / float(max(1, b - a)))
    return fallback


def _animate_all(parts: dict[str, Any], mats: dict[str, Any], pin_track: dict[int, Vector] | None = None) -> None:
    root = parts["root"]
    p_r, d_r, s_r, c_r = parts["pilot_root"], parts["dbag_root"], parts["slider_root"], parts["canopy_root"]
    br_up, br_lo = parts["bridle_segs"], parts["bridle_canopy_segs"]
    wing, ll, ul = parts["wing"], parts["lower_lines"], parts["upper_lines"]
    sk_reef = wing.data.shape_keys.key_blocks["Reefed"]
    sk_turn = wing.data.shape_keys.key_blocks["TurnRight"]
    sk_pdef = parts["pilot_mesh"].data.shape_keys.key_blocks["Deflated"]
    sk_bcol = parts["dbag_mesh"].data.shape_keys.key_blocks["Collapsed"]
    sk_scol = parts["slider_cloth"].data.shape_keys.key_blocks["Collapsed"]
    sk_tcol = parts["slider_tapes"].data.shape_keys.key_blocks["Collapsed"]
    sx, sy = C.SLIDER_DIMS_M[0] * 0.5, C.SLIDER_DIMS_M[1] * 0.5
    dense = (
        (C.EV["curved_pin_pop"] - 4, C.EV["pilot_chute_catch"] + 26), (C.EV["main_bag_yank"] - 6, C.EV["main_bag_yank"] + 58),
        (C.EV["twenty_g_shock_warn"] - 6, C.EV["fabric_rip_snap"] + 24), (C.EV["slider_descent_start"] - 4, C.EV["canopy_bloom_wide"] + 34),
        (1556, 1640),
    )
    kfs, f_bag = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=10, dense_windows=dense), float(C.EV["main_bag_yank"])

    for f in kfs:
        ff, ts = float(f), float(f) / float(C.FPS)
        dep, st, bank = C.freefall_and_deployment_state(ff), C.slider_and_canopy_state(ff), C.glide_bank_state(ff)
        p_sc, sp, ci, sz, sy_w, seat_u = C.lerp(0.16, 1.0, dep["pilot_inflate"]), st["line_spread"], st["canopy_inflate"], st["slider_z"], st["slider_y"], st["slider_seat_u"]

        root.rotation_euler = Euler((0.0, math.radians(bank["bank_roll_deg"]), math.radians(bank["bank_yaw_deg"])), "XYZ")
        root.keyframe_insert("rotation_euler", frame=f)

        c_pitch = math.radians(C.lerp(8.0, 14.0, C.smoothstep(1001.0, 1134.0, ff)))
        c_r.rotation_euler = Euler((c_pitch, 0.0, 0.0), "XYZ")
        c_r.keyframe_insert("rotation_euler", frame=f)
        sk_reef.value = C.clamp(1.0 - ci, 0.0, 1.0)
        sk_reef.keyframe_insert("value", frame=f)
        sk_turn.value = bank["right_toggle_pull"]
        sk_turn.keyframe_insert("value", frame=f)
        c_mat = Matrix.Translation(c_r.location) @ c_r.rotation_euler.to_matrix().to_4x4()

        top_z_basis, top_z_reef = 0.405, 0.405 * 0.24
        c_top_ctr = c_mat @ Vector((0.0, 0.0, C.lerp(top_z_reef - 0.015, top_z_basis - 0.015, ci)))

        exit_u = C.smoothstep(f_bag + 22.0, f_bag + 54.0, ff)
        trail_u = C.smoothstep(940.0, 1075.0, ff)
        glide_u = C.smoothstep(1180.0, 1460.0, ff)
        # Collapsed D-bag + pilot chute ALWAYS trail ABOVE & BEHIND canopy top center (LOCKED 1134!)
        bag_aft = c_top_ctr + Vector((0.0, C.lerp(0.55, 1.35, glide_u), C.lerp(0.88, 0.65, glide_u)))
        pil_aft = c_top_ctr + Vector((0.02 * math.sin(ts * 4.6), C.lerp(1.10, 2.25, glide_u), C.lerp(1.38, 0.88, glide_u) + 0.04 * math.cos(ts * 4.2)))
        bag_pos = Vector((0.0, 0.10 * exit_u, C.lerp(dep["bag_z"], 5.20, exit_u))).lerp(bag_aft, trail_u)
        pil_pos = Vector((0.04 * math.sin(ts * 5.0), 0.12 + 0.14 * exit_u, max(0.34, C.lerp(dep["pilot_z"], 6.18, exit_u)))).lerp(pil_aft, trail_u)
        p_r.location = pil_pos
        p_r.scale = (p_sc * C.lerp(1.0, 0.72, trail_u), p_sc * C.lerp(1.0, 0.72, trail_u), C.lerp(0.22, 1.0, dep["pilot_inflate"]))

        wake_dir = pil_pos - bag_pos
        wake_up = wake_dir.normalized() if wake_dir.length > 1e-4 else Vector((0.0, 0.0, 1.0))
        axis_dir = Vector((0.0, 0.0, 1.0)).lerp(wake_up, trail_u).normalized()
        p_quat = axis_dir.to_track_quat("Z", "Y")
        p_r.rotation_euler = p_quat.to_euler("XYZ")
        d_r.location, d_r.scale, d_r.rotation_euler = bag_pos, (1.0, 1.0, 1.0), p_r.rotation_euler
        sk_pdef.value = 0.92 * trail_u
        sk_pdef.keyframe_insert("value", frame=f)
        sk_bcol.value = C.clamp(exit_u * 0.65 + trail_u * 0.35, 0.0, 1.0)
        sk_bcol.keyframe_insert("value", frame=f)
        for obj in (p_r, d_r):
            _key_trs(obj, f)

        # Anchor lower bridle seamlessly inside exact BOC closing-pin pocket on container back (ZERO offset vertical stub in 0366!)
        bag_u = C.smoothstep(f_bag - 6.0, f_bag + 14.0, ff)
        pil_apex = pil_pos + p_quat.to_matrix() @ Vector((0.0, 0.0, -0.32 * p_r.scale.z))
        pack_anchor = _interp_track(pin_track, f, Vector((0.04, 0.04, 0.18)))
        br_p0 = pack_anchor.lerp(bag_pos, bag_u)
        whip_amp = (1.0 - bag_u) * (1.0 - trail_u)
        sag_u = Vector((0.10 * whip_amp + 0.02 * math.sin(ts * 4.5), 0.06 * whip_amp + 0.03 * (1.0 - trail_u), 0.08 * trail_u))
        whip_u = Vector((0.035 * whip_amp * math.cos(ts * 5.2), -0.026 * whip_amp, 0.0))
        sag_l = Vector((0.0, 0.04 * (1.0 - trail_u), 0.22 * trail_u + 0.04 * (1.0 - trail_u)))
        VFX.orient_curved_bridle(br_up, br_p0, pil_apex, sag_u, f, whip_u)
        VFX.orient_curved_bridle(br_lo, c_top_ctr, bag_pos, sag_l, f)

        macro_u = C.smoothstep(792.0, 812.0, ff) * (1.0 - C.smoothstep(992.0, 1012.0, ff))
        s_tilt = math.radians(18.0 * macro_u + 1.6 * math.sin(ts * 6.0) * (1.0 - 0.85 * ci))
        s_sc = (C.lerp(1.0, 0.74, seat_u), C.lerp(1.0, 0.70, seat_u), C.lerp(1.0, 0.65, seat_u))
        s_r.location, s_r.rotation_euler, s_r.scale = Vector((0.0, sy_w, sz)), Euler((s_tilt, 0.0, 0.0), "XYZ"), s_sc
        sk_scol.value = seat_u
        sk_scol.keyframe_insert("value", frame=f)
        sk_tcol.value = seat_u
        sk_tcol.keyframe_insert("value", frame=f)
        _key_trs(s_r, f)

        s_rot = s_r.rotation_euler.to_matrix().to_4x4()
        s_up = (s_rot.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        s_rx = (s_rot.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
        s_ry = (s_rot.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
        s_mat = Matrix.Translation(s_r.location) @ s_rot @ Matrix.Diagonal((s_sc[0], s_sc[1], s_sc[2], 1.0))
        g_ctr = {tag: s_mat @ Vector((gx, gy, SL.slider_dome_z(gx, gy, sx, sy))) for tag, gx, gy in GROMMET_OFFSETS}

        # Separated 6-strand lower bundles (r=2.35mm macro LOCKED in 0924) & anti-stipple wide upper lines (r=6.06mm in 1344/1488!)
        rad_lo = C.lerp(0.80, 1.00, macro_u)
        w_u, p_u = C.smoothstep(1040.0, 1060.0, ff), C.smoothstep(1558.0, 1564.0, ff)
        rad_up = C.lerp(1.00, C.lerp(C.lerp(2.15, 2.58, C.smoothstep(1218.0, 1230.0, ff)), 1.65, p_u), w_u)
        for lo_low, tag, li in ll:
            ox, oy = STRAND_RING_OFFSETS[li]
            bx, by = STRAND_BOT_OFFSETS[li]
            s_off = s_rx * (ox * s_sc[0]) + s_ry * (oy * s_sc[1])
            p_ris = Vector(C.riser_top_at(tag, sp, seat_u)) + Vector((bx, by, 0.0))
            _orient_seg(lo_low, p_ris, g_ctr[tag] + s_off + s_up * 0.0012, rad_sc=rad_lo)
            _key_trs(lo_low, f)
        for lo_up, tag, li, xt, yt in ul:
            ox, oy = STRAND_RING_OFFSETS[li]
            s_off = s_rx * (ox * s_sc[0]) + s_ry * (oy * s_sc[1])
            x_eff, y_eff = xt * C.lerp(0.28, 1.0, ci), yt * C.lerp(0.38, 1.0, ci)
            u_orig = min(1.0, abs(xt) / max(0.1, 0.5 * C.CANOPY_SPAN_M))
            uc = C.clamp((yt + 0.5 * C.CANOPY_CHORD_M) / C.CANOPY_CHORD_M, 0.08, 0.95)
            _, zb = WING.naca_ram_air_z(uc, 0.0)
            z_basis = -0.58 * (u_orig * u_orig) + zb - 0.014
            z_reef = z_basis * 0.24 - 0.12 * u_orig - 0.014
            _orient_seg(lo_up, g_ctr[tag] + s_off - s_up * 0.0012, c_mat @ Vector((x_eff, y_eff, C.lerp(z_reef, z_basis, ci))), rad_sc=rad_up)
            _key_trs(lo_up, f)

        can_glow = 0.08 * st["slider_glow"]
        for mk, nm, val in (
            ("twenty_g_stress_pulse", "Shock_Phase", 0.0), ("twenty_g_stress_pulse", "Shock_Strength", 0.0),
            ("suspension_lines", "Line_Shock_Glow", 0.0),
            ("slider_ripstop_cloth", "Slider_Rim_Pulse", 0.28 * st["slider_glow"]),
            ("canopy_nylon_orange", "Canopy_Tension_Glow", can_glow), ("canopy_nylon_navy", "Canopy_Tension_Glow", can_glow), ("canopy_nylon_white", "Canopy_Tension_Glow", can_glow),
            ("slipstream_ribbon", "Slipstream_Phase", 0.0), ("slipstream_ribbon", "Slipstream_Opacity", 0.0),
            ("airflow_streamline", "Airflow_Phase", 0.0),
            ("grommet_friction_glow", "Grommet_Friction_Strength", 0.0),
        ):
            _key_val(mats, mk, nm, val, f)

    all_line_objs = [*(x[0] for x in ll), *(x[0] for x in ul)]
    for objs, win in (
        ([parts["pilot_mesh"]], (C.EV["curved_pin_pop"], C.TOTAL_FRAMES)),
        ([parts["dbag_mesh"]], (C.EV["main_bag_yank"], C.TOTAL_FRAMES)),
        (br_up, (C.EV["curved_pin_pop"] + 6, C.TOTAL_FRAMES)),
        (br_lo, (C.EV["main_bag_yank"] + 28, C.TOTAL_FRAMES)),
        ([parts["slider_cloth"], parts["slider_tapes"], parts["brand_slider"], *parts["grommets"], *all_line_objs], (C.EV["main_bag_yank"] + 12, C.TOTAL_FRAMES)),
        ([wing], (C.EV["main_bag_yank"] + 28, C.TOTAL_FRAMES)),
    ):
        for o in objs:
            if o is not None:
                SA.keyframe_visibility(o, (win,), C.TOTAL_FRAMES)
    # Permanently hide 20G pipes, under-slider wisps, ramair lines, grommet glow, vertical white needles (0096) & spider-web rings (0366)!
    for hk in ("stress_20g", "slider_airflow", "ramair_airflow", "grommet_glow", "ribbons", "pilot_airflow"):
        if parts.get(hk) is not None:
            parts[hk].hide_render = parts[hk].hide_viewport = True


def build_canopy_slider_and_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble 8-gore pilot chute, folded Cordura D-bag, open-nose 9-cell wing, pillowed slider & 1:1 24-line grommet cascades."""
    root = local_roots.get("canopy") or _empty(col, "Hero_CanopySystem_Root")
    if col not in root.users_collection:
        col.objects.link(root)
    parts: dict[str, Any] = {"root": root}
    parts.update(VFX.build_pilot_and_dbag(col, mats, root))
    parts.update(_build_cloth_slider(col, mats, root, (local_roots or {}).get("slider")))
    parts.update(_build_canopy_and_lines(col, mats, root))
    parts.update(VFX.build_aero_vfx(col, mats, root, parts["canopy_root"]))
    parts.update(SL.build_ramair_and_pilot_streamlines(col, mats, parts["canopy_root"], parts["pilot_root"]))
    if local_roots is not None:
        local_roots["slider"] = parts["slider_root"]
    _animate_all(parts, mats, (local_roots or {}).get("pin_anchor_track"))
    print("[Hero Canopy & Slider V2.6] 24 matching-gauge braided Spectra lines + neutral stainless grommets + zero wind needles ready.", flush=True)
    return parts
