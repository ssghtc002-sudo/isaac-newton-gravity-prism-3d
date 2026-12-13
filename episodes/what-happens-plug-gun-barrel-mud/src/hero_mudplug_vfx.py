"""hero_mudplug_vfx.py — Bore Shockwave Collision, Cyan Rebound Waves/Arrows & Rupture VFX Orchestrator (S2-30, <= 350 lines).

Visualizes the complete internal ballistic chain crystal-clearly:
1. 60,000 PSI orange-gold chamber blast & forward propellant wave (`>>>`)
2. Stacked glowing cyan-white compressed-air wave fronts smashing into the wet mud plug (`f=695`)
3. Rebounding cyan shockwaves + directional `< < <` chevrons bouncing backward (`f=761`)
4. Head-on cyan (`<`) vs orange-gold (`>`) collision (`f=911`) -> incandescent pressure-spike bulge (`f=1115`)
5. Catastrophic banana-peel steel rupture (`f=1222`) via `hero_mudplug_rupture_vfx.py`
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import hero_mudplug_rupture_vfx as RV
import mudplug_contract as C
import studio_animation as SA

PIVOT_X = C.VISE_POS[0]  # -0.080


def _set_val_keyframes(mat: Any, node_name: str, kf_pairs: list[tuple[int, float]]) -> None:
    if mat is None or not mat.use_nodes:
        return
    node = mat.node_tree.nodes.get(node_name)
    if node is None:
        return
    sock = node.outputs[0]
    for fi, val in kf_pairs:
        sock.default_value = float(val)
        sock.keyframe_insert("default_value", frame=fi)
    SA.set_fcurve_interp(mat.node_tree, interp="BEZIER")


def _animate_shader_drivers(mats: dict[str, Any]) -> None:
    """Keyframe all VFX `VFX_Phase`, `VFX_Intensity` & `Powder_Ignite_Glow` synced +/-0f to `C.EV` (AgX saturated)."""
    f_tr, f_fire = C.EV["trigger_pull_fire"], C.EV["powder_blast_60k"]
    f_air, f_imp = C.EV["air_crush_squeeze"], C.EV["mud_plug_impact"]
    f_reb, f_col = C.EV["shockwave_rebound"], C.EV["headon_gas_collision"]
    f_blg, f_pel = C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]

    _set_val_keyframes(mats["powder_grains"], "Powder_Ignite_Glow", [
        (1, 0.0), (f_tr - 1, 0.0), (f_tr + 4, 4.2), (f_fire, 10.5), (330, 9.5), (f_fire + 85, 5.0), (f_fire + 108, 0.0),
    ])
    _set_val_keyframes(mats["propellant_ignition_fire"], "VFX_Phase", [(f_fire - 10, 0.0), (f_pel + 40, 18.0)])
    _set_val_keyframes(mats["propellant_ignition_fire"], "VFX_Intensity", [
        (1, 0.0), (f_fire - 6, 0.0), (f_fire + 6, 1.02), (330, 0.98), (f_imp, 0.92), (775, 0.82), (f_col, 1.08), (f_pel + 28, 0.35), (f_pel + 65, 0.0),
    ])
    _set_val_keyframes(mats["compressed_air_cushion"], "VFX_Phase", [(420, 0.0), (f_imp + 30, 6.0)])
    _set_val_keyframes(mats["compressed_air_cushion"], "VFX_Intensity", [
        (1, 0.0), (430, 0.0), (485, 0.85), (f_air, 1.00), (f_imp - 2, 1.10), (f_imp + 24, 0.0),
    ])
    _set_val_keyframes(mats["cyan_shockwave"], "VFX_Phase", [(480, 0.0), (f_col + 80, 14.0)])
    _set_val_keyframes(mats["cyan_shockwave"], "VFX_Intensity", [
        (1, 0.0), (480, 0.0), (520, 0.95), (f_air, 1.05), (f_imp, 1.12),
        (f_reb, 1.18), (775, 1.22), (f_col, 1.18), (965, 1.05), (1035, 0.0),
    ])
    _set_val_keyframes(mats["amber_wave_arrow"], "VFX_Phase", [(640, 0.0), (f_col + 85, 14.0)])
    _set_val_keyframes(mats["amber_wave_arrow"], "VFX_Intensity", [
        (1, 0.0), (650, 0.0), (700, 0.85), (f_reb, 0.98), (f_col, 1.12), (965, 1.08), (1045, 0.0),
    ])
    _set_val_keyframes(mats["pressure_wave_rings"], "VFX_Phase", [(f_col - 10, 0.0), (f_pel + 36, 14.0)])
    _set_val_keyframes(mats["pressure_wave_rings"], "VFX_Intensity", [
        (1, 0.0), (f_col - 8, 0.0), (f_col + 4, 0.92), (960, 1.08),
        (f_blg, 1.15), (f_pel + 6, 1.15), (f_pel + 34, 0.0),
    ])
    _set_val_keyframes(mats["trapped_gas_overpressure"], "VFX_Phase", [(f_col - 10, 0.0), (f_pel + 90, 20.0)])
    _set_val_keyframes(mats["trapped_gas_overpressure"], "VFX_Intensity", [
        (1, 0.0), (f_col - 10, 0.0), (f_col + 8, 0.85), (f_blg, 0.98),
        (f_pel, 1.15), (1258, 1.08), (f_pel + 62, 0.48), (f_pel + 88, 0.0),
    ])
    for bk, peak in (("blast_fire_core", 1.08), ("blast_fire_mid", 1.02), ("blast_fire_outer", 0.96)):
        _set_val_keyframes(mats[bk], "VFX_Phase", [(f_pel - 2, 0.0), (f_pel + 90, 14.0)])
        _set_val_keyframes(mats[bk], "VFX_Intensity", [
            (1, 0.0), (f_pel - 2, 0.0), (f_pel + 6, peak * 1.08), (1258, peak), (f_pel + 62, peak * 0.45), (f_pel + 88, 0.0),
        ])
    _set_val_keyframes(mats["barrel_heat_stress"], "VFX_Intensity", [
        (1, 0.0), (f_col - 12, 0.0), (960, 2.35), (1089, 2.75), (f_blg, 3.10), (f_pel, 2.40), (1300, 0.18), (1385, 0.0),
    ])
    _set_val_keyframes(mats["barrel_micro_crack"], "VFX_Intensity", [
        (1, 0.0), (f_col - 8, 0.0), (935, 0.65), (960, 1.18), (1089, 1.35), (f_blg, 1.48), (f_pel - 1, 1.55), (f_pel + 2, 0.0),
    ])
    _set_val_keyframes(mats["barrel_hot_fracture"], "VFX_Intensity", [
        (1, 0.0), (f_blg - 4, 0.0), (f_pel - 2, 0.45), (f_pel + 8, 1.65),
        (1258, 1.45), (1326, 0.16), (1385, 0.0), (C.TOTAL_FRAMES, 0.0),
    ])
    _set_val_keyframes(mats["peel_steel_charred"], "VFX_Char_Progress", [
        (1, 0.0), (f_pel - 2, 0.0), (f_pel + 24, 0.85), (1258, 0.95), (1385, 1.0), (C.TOTAL_FRAMES, 1.0),
    ])
    _set_val_keyframes(mats["rupture_smoke_plume"], "VFX_Phase", [(f_pel, 0.0), (C.TOTAL_FRAMES, 11.0)])
    _set_val_keyframes(mats["rupture_smoke_plume"], "VFX_Intensity", [
        (1, 0.0), (f_pel - 2, 0.0), (f_pel + 14, 1.00), (1258, 1.00), (1326, 0.96), (1327, 0.64), (1385, 0.60), (C.TOTAL_FRAMES, 0.42),
    ])
    _set_val_keyframes(mats["incandescent_sparks"], "VFX_Intensity", [
        (1, 0.0), (f_pel - 2, 0.0), (f_pel + 6, 1.25), (f_pel + 52, 0.55), (f_pel + 92, 0.0),
    ])


def _make_shock_arc_shell(rad: float, bow_x: float, axial_w: float, seg_phi: int = 28) -> Any:
    """Razor-thin 3D curved meniscus shock-front arc spanning cutaway bore `+Y` with exact UV feathering."""
    bm = bmesh.new()
    uv_lay = bm.loops.layers.uv.new("UVMap")
    n_ax = 6
    grid: list[list[Any]] = []
    for k in range(seg_phi + 1):
        phi = C.lerp(0.10, math.pi - 0.10, k / float(seg_phi))
        sp, cp = math.sin(phi), math.cos(phi)
        row = []
        for i in range(n_ax + 1):
            u = i / float(n_ax)
            ru = 0.55 + 0.45 * math.sin(math.pi * u)
            r = rad * (0.84 + 0.16 * ru)
            x_bow = bow_x * (1.0 - (cp * cp)) + (u - 0.5) * axial_w
            row.append(bm.verts.new((x_bow, r * sp, r * cp)))
        grid.append(row)
    for k in range(seg_phi):
        v0, v1 = k / float(seg_phi), (k + 1) / float(seg_phi)
        for i in range(n_ax):
            u0, u1 = i / float(n_ax), (i + 1) / float(n_ax)
            f = bm.faces.new([grid[k][i], grid[k][i + 1], grid[k + 1][i + 1], grid[k + 1][i]])
            f.smooth = True
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_lay].uv = uv
    return bm


def _make_torus_ring(r_maj: float, r_min: float, seg_maj: int = 32, seg_min: int = 10) -> Any:
    bm = bmesh.new()
    rings = []
    for i in range(seg_maj):
        a = 2.0 * math.pi * i / seg_maj
        sa, ca = math.sin(a), math.cos(a)
        rings.append([bm.verts.new((r_min * math.sin(2.0 * math.pi * j / seg_min), (r_maj + r_min * math.cos(2.0 * math.pi * j / seg_min)) * sa, (r_maj + r_min * math.cos(2.0 * math.pi * j / seg_min)) * ca)) for j in range(seg_min)])
    for i in range(seg_maj):
        in_ = (i + 1) % seg_maj
        for j in range(seg_min):
            jn = (j + 1) % seg_min
            bm.faces.new([rings[i][j], rings[in_][j], rings[in_][jn], rings[i][jn]]).smooth = True
    return bm


def _build_bulge_micro_cracks(col: Any, mats: dict[str, Any], rupt_root: Any) -> Any:
    """7 branching jagged 3D glowing hot-orange stress micro-fracture cracks splitting bulging barrel (`f=960`)."""
    bm = bmesh.new()
    peel_len = C.MUZZLE_X - C.PEEL_ZONE_X[0]
    # (u_start, u_end, z_sign, y_face, jag_seed, rad_half_w) -> cracks on BOTH top & bottom cutaway walls & outer curve!
    specs = (
        (0.24, 0.66,  1.0, -0.0005, 1.3, 0.00070), (0.34, 0.74,  1.0,  0.0002, 2.7, 0.00058),
        (0.42, 0.64,  1.0, -0.0005, 4.1, 0.00050), (0.26, 0.68, -1.0, -0.0005, 5.5, 0.00070),
        (0.36, 0.76, -1.0,  0.0002, 6.9, 0.00058), (0.44, 0.66, -1.0, -0.0005, 8.3, 0.00050),
        (0.30, 0.72,  1.0,  0.0045, 9.7, 0.00062),
    )
    bulge_960 = C.ballistic_state(960.0)["muzzle_bulge"]
    for u0, u1, zs, y_off, seed, hw in specs:
        segs, pts = 16, []
        for k in range(segs + 1):
            t = k / float(segs)
            u = C.lerp(u0, u1, t)
            x_loc = u * peel_len
            bell = math.exp(-(((u - 0.48) / 0.25) ** 2))
            dr = 0.0088 * bulge_960 * bell * C.smoothstep(0.04, 0.24, u) * (1.0 - 0.55 * C.smoothstep(0.84, 1.0, u))
            # Jagged branching path splitting diagonally from bore wall out toward bulging outer wall
            r_base = C.lerp(0.0052, 0.0102, 0.25 + 0.68 * math.sin(math.pi * t)) + dr
            jag_z = (0.0014 * math.sin(t * 21.0 + seed) + 0.0008 * math.cos(t * 43.0 - seed * 2.0)) * math.sin(math.pi * t)
            pts.append(Vector((x_loc, y_off, zs * (r_base + jag_z))))
        for k in range(segs):
            p0, p1 = pts[k], pts[k + 1]
            taper = math.sin(math.pi * (k + 0.5) / float(segs))
            w = hw * (0.35 + 0.85 * taper)
            d = (p1 - p0)
            perp = Vector((-d.z, 0.0, d.x)).normalized() * w if d.length > 1e-6 else Vector((0.0, 0.0, w))
            vs = [bm.verts.new(p0 - perp), bm.verts.new(p1 - perp), bm.verts.new(p1 + perp), bm.verts.new(p0 + perp)]
            try: bm.faces.new(vs).smooth = False
            except ValueError: pass
    cracks = RV.link_vfx(col, "VFX_Bulge_MicroCracks", bm, mats["barrel_micro_crack"], rupt_root)
    f_col, f_blg, f_pel = C.EV["headon_gas_collision"], C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]
    for fi, sc in ((f_col - 6, 0.15), (960, 1.00), (1089, 1.06), (f_blg, 1.12), (f_pel - 1, 1.15)):
        cracks.scale = (1.0, 1.0, sc); cracks.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(cracks, interp="BEZIER")
    SA.keyframe_visibility(cracks, ((f_col - 4, f_pel - 1),), total_frames=C.TOTAL_FRAMES)
    return cracks


def _build_bore_fire_and_air_cushion(col: Any, mats: dict[str, Any], vfx_root: Any) -> dict[str, Any]:
    """Incandescent turbulent AgX propellant plasma extending to bullet base + feathered cyan compressed air glow."""
    bm_jet = bmesh.new()
    bmesh.ops.create_cone(bm_jet, cap_ends=True, cap_tris=False, segments=28, radius1=0.00345, radius2=0.00340, depth=1.0)
    for v in bm_jet.verts:
        rip = 1.0 + 0.05 * math.sin(v.co.z * 26.0 + math.atan2(v.co.y, v.co.x) * 3.0)
        v.co = Vector((v.co.z, v.co.x * rip, v.co.y * rip))
    fire_obj = RV.link_vfx(col, "VFX_Propellant_Fire_Jet", bm_jet, mats["propellant_ignition_fire"], vfx_root)
    f_fire, f_imp, f_col, f_pel = C.EV["powder_blast_60k"], C.EV["mud_plug_impact"], C.EV["headon_gas_collision"], C.EV["banana_peel_rupture"]
    kf_f = sorted(set([f_fire - 6, f_fire, 330, f_imp, 775, f_col, 960, f_pel + 50] + list(range(f_fire, f_col + 16, 8))))
    for fi in kf_f:
        bs = C.ballistic_state(float(fi))
        x_tail = -0.106 if fi < 360 else -0.130
        x_head = max(x_tail + 0.022, min(bs["bullet_x"], C.MUD_PLUG_X[0] - 0.0162) - 0.0155)
        length = max(0.024, x_head - x_tail)
        fire_obj.location = Vector((0.5 * (x_tail + x_head) - PIVOT_X, 0.0, 0.0))
        fire_obj.scale = (length, 1.0, 1.0)
        fire_obj.keyframe_insert("location", frame=fi); fire_obj.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(fire_obj, interp="BEZIER")
    SA.keyframe_visibility(fire_obj, ((f_fire - 4, f_pel + 48),), total_frames=C.TOTAL_FRAMES)

    bm_air = bmesh.new()
    bmesh.ops.create_cone(bm_air, cap_ends=False, cap_tris=False, segments=32, radius1=0.00350, radius2=0.00350, depth=1.0)
    for v in bm_air.verts: v.co = Vector((v.co.z, v.co.x, v.co.y))
    air_obj = RV.link_vfx(col, "VFX_Compressed_Air_Cushion", bm_air, mats["compressed_air_cushion"], vfx_root)
    for fi in sorted(set(list(range(430, f_imp + 18, 6)) + [f_imp - 2, f_imp])):
        bs = C.ballistic_state(float(fi))
        x_lo, x_hi = min(bs["bullet_x"] + 0.016, C.MUD_PLUG_X[0] - 0.008), C.MUD_PLUG_X[0] - 0.0012
        air_obj.location = Vector((0.5 * (x_lo + x_hi) - PIVOT_X, 0.0, 0.0))
        air_obj.scale = (max(0.006, x_hi - x_lo), 1.0, 1.0)
        air_obj.keyframe_insert("location", frame=fi); air_obj.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(air_obj, interp="BEZIER")
    SA.keyframe_visibility(air_obj, ((435, f_imp + 14),), total_frames=C.TOTAL_FRAMES)
    return {"fire_jet": fire_obj, "air_cushion": air_obj}


def _build_bore_shockwave_collision(col: Any, mats: dict[str, Any], vfx_root: Any, rupt_root: Any) -> dict[str, Any]:
    """High-contrast 3D Fresnel shock-front arcs cleanly spaced & strictly behind bullet tail on rebound (`0565/0775/0960`)."""
    f_imp, f_reb = C.EV["mud_plug_impact"], C.EV["shockwave_rebound"]
    f_col, f_blg, f_pel = C.EV["headon_gas_collision"], C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]

    cyan_fronts: list[Any] = []
    for idx in range(3):
        bm = _make_shock_arc_shell(0.00386, 0.0030, 0.0022, seg_phi=28)
        wf = RV.link_vfx(col, f"VFX_AirWave_Front_{idx + 1:02d}", bm, mats["cyan_shockwave"], vfx_root)
        kf_c = sorted(set(list(range(490, f_imp, 12)) + [f_imp - 2, f_imp, f_imp + 6, f_reb, 775, 845, f_col, 960, 990]))
        for fi in kf_c:
            bs = C.ballistic_state(float(fi))
            if fi <= f_imp:
                x_lo = min(bs["bullet_x"] + 0.017, C.MUD_PLUG_X[0] - 0.010)
                x_hi = C.MUD_PLUG_X[0] - 0.0028
                xw = C.lerp(x_lo, x_hi, 0.24 + 0.30 * idx)
                sx = 1.0
            else:
                u_reb = C.smoothstep(float(f_imp + 4), 775.0, float(fi))
                u_col = C.smoothstep(775.0, 960.0, float(fi))
                x_775 = 0.324 + idx * 0.0160
                x_960 = 0.326 + idx * 0.0135
                xw = C.lerp(0.360 + idx * 0.001, x_775, u_reb) if fi <= 775 else C.lerp(x_775, x_960, u_col)
                sx = -1.15
            wf.location = Vector((xw - PIVOT_X, 0.0, 0.0))
            wf.scale = (sx, 1.0, 1.0)
            wf.keyframe_insert("location", frame=fi); wf.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(wf, interp="BEZIER")
        SA.keyframe_visibility(wf, ((492, f_imp), (f_imp + 6, 995)), total_frames=C.TOTAL_FRAMES)
        cyan_fronts.append(wf)

    prop_waves: list[Any] = []
    for idx in range(2):
        pw = RV.link_vfx(col, f"VFX_PropWave_Front_{idx + 1:02d}", _make_shock_arc_shell(0.00384, 0.0028, 0.0020, seg_phi=28), mats["amber_wave_arrow"], vfx_root)
        lag = idx * 0.018
        for fi in (680, f_imp, f_reb, 775, 845, f_col, 960, 1005):
            u = C.smoothstep(680.0, 960.0, float(fi))
            xw = C.lerp(0.240 - lag, 0.310 - lag, u)
            pw.location = Vector((xw - PIVOT_X, 0.0, 0.0))
            pw.scale = (1.10, 1.0, 1.0)
            pw.keyframe_insert("location", frame=fi); pw.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(pw, interp="BEZIER")
        SA.keyframe_visibility(pw, ((685, 1010),), total_frames=C.TOTAL_FRAMES)
        prop_waves.append(pw)

    spike_core = RV.link_vfx(col, "VFX_Collision_Spike_Core", RV.displaced_organic_blob(0.014, 0.0032, subdiv=4, freq=6.4, amp=0.14), mats["pressure_wave_rings"], rupt_root)
    spike_core.location = Vector((0.326 - C.PEEL_ZONE_X[0], 0.0, 0.0))
    for fi, sx, syz in ((f_col - 6, 0.15, 0.25), (f_col + 6, 0.85, 0.90), (960, 1.05, 0.98), (f_blg, 1.20, 1.00), (f_pel - 1, 1.25, 1.02), (f_pel + 6, 1.45, 1.65), (f_pel + 24, 0.35, 0.35)):
        spike_core.scale = (sx, syz, syz); spike_core.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(spike_core, interp="BEZIER")
    SA.keyframe_visibility(spike_core, ((f_col - 4, f_pel + 26),), total_frames=C.TOTAL_FRAMES)

    spike_rings: list[Any] = []
    for idx, xw in enumerate((0.310, 0.328, 0.346), start=1):
        sr = RV.link_vfx(col, f"VFX_Pressure_Spike_Ring_{idx:02d}", _make_torus_ring(0.00345, 0.00038, 32, 10), mats["pressure_wave_rings"], rupt_root)
        sr.location = Vector((xw - C.PEEL_ZONE_X[0], 0.0, 0.0))
        for fi, sc in ((f_col - 2, 0.62), (960, 0.98), (f_blg, 1.00), (f_pel - 1, 1.02), (f_pel + 10, 1.85), (f_pel + 28, 2.35)):
            sr.scale = (1.15, sc, sc); sr.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(sr, interp="BEZIER")
        SA.keyframe_visibility(sr, ((f_col, f_pel + 30),), total_frames=C.TOTAL_FRAMES)
        spike_rings.append(sr)

    bm_hm = bmesh.new()
    bmesh.ops.create_cone(bm_hm, cap_ends=False, cap_tris=False, segments=32, radius1=0.00385, radius2=0.00380, depth=0.115)
    for v in bm_hm.verts: v.co = Vector((v.co.z, v.co.x, v.co.y))
    heat_sleeve = RV.link_vfx(col, "VFX_Bore_Wall_HeatMap", bm_hm, mats["pressure_wave_rings"], rupt_root)
    heat_sleeve.location = Vector((0.332 - C.PEEL_ZONE_X[0], 0.0, 0.0))
    for fi, syz in ((f_col - 2, 0.94), (960, 0.98), (f_blg, 1.00), (f_pel - 1, 1.00), (f_pel + 8, 1.32), (f_pel + 28, 1.45)):
        heat_sleeve.scale = (1.0, syz, syz); heat_sleeve.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(heat_sleeve, interp="BEZIER")
    SA.keyframe_visibility(heat_sleeve, ((f_col, f_pel + 30),), total_frames=C.TOTAL_FRAMES)
    cracks = _build_bulge_micro_cracks(col, mats, rupt_root)
    return {
        "cyan_fronts": cyan_fronts, "rebound_arrows": [], "prop_waves": prop_waves,
        "spike_core": spike_core, "spike_rings": spike_rings, "heat_sleeve": heat_sleeve, "micro_cracks": cracks,
    }


def build_mudplug_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], hero_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble all local-space bore shockwave arcs, 3D micro-cracks, volumetric AgX rupture fire, smoke & shrapnel VFX."""
    del hero_info
    _animate_shader_drivers(mats)
    vfx_root, rupt_root = local_roots["vfx"], local_roots["rupture"]
    lights = RV.build_rupture_flash_lights(col, vfx_root, rupt_root)
    bore = _build_bore_fire_and_air_cushion(col, mats, vfx_root)
    shock = _build_bore_shockwave_collision(col, mats, vfx_root, rupt_root)
    rupture = RV.build_rupture_climax_vfx(col, mats, rupt_root)
    print("[Hero_MudPlug_VFX] High-contrast cyan arcs + turbulent AgX plasma + 3D bulge micro-cracks + molten blast ready", flush=True)
    return {"lights": lights, "bore": bore, "shock": shock, "rupture": rupture}
