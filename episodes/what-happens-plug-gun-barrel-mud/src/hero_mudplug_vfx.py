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
        (1, 0.0), (f_tr - 1, 0.0), (f_tr + 4, 3.8), (f_fire, 11.0), (f_fire + 24, 7.5), (f_fire + 42, 0.0),
    ])
    _set_val_keyframes(mats["propellant_ignition_fire"], "VFX_Phase", [(f_fire - 10, 0.0), (f_pel + 40, 15.0)])
    _set_val_keyframes(mats["propellant_ignition_fire"], "VFX_Intensity", [
        (1, 0.0), (f_fire - 6, 0.0), (f_fire + 6, 1.25), (330, 1.20), (f_imp, 1.10), (f_col, 1.25), (f_pel + 28, 0.35), (f_pel + 65, 0.0),
    ])
    _set_val_keyframes(mats["compressed_air_cushion"], "VFX_Phase", [(420, 0.0), (f_imp + 30, 6.0)])
    _set_val_keyframes(mats["compressed_air_cushion"], "VFX_Intensity", [
        (1, 0.0), (430, 0.0), (485, 0.85), (f_air, 1.10), (f_imp - 2, 1.25), (f_imp + 24, 0.0),
    ])
    _set_val_keyframes(mats["cyan_shockwave"], "VFX_Phase", [(480, 0.0), (f_col + 80, 14.0)])
    _set_val_keyframes(mats["cyan_shockwave"], "VFX_Intensity", [
        (1, 0.0), (480, 0.0), (520, 0.80), (f_air, 0.95), (f_imp, 1.10),
        (f_reb, 1.15), (f_col, 1.25), (965, 1.15), (1035, 0.0),
    ])
    _set_val_keyframes(mats["amber_wave_arrow"], "VFX_Phase", [(640, 0.0), (f_col + 85, 14.0)])
    _set_val_keyframes(mats["amber_wave_arrow"], "VFX_Intensity", [
        (1, 0.0), (650, 0.0), (700, 0.85), (f_reb, 1.05), (f_col, 1.25), (965, 1.20), (1045, 0.0),
    ])
    _set_val_keyframes(mats["pressure_wave_rings"], "VFX_Phase", [(f_col - 10, 0.0), (f_pel + 36, 14.0)])
    _set_val_keyframes(mats["pressure_wave_rings"], "VFX_Intensity", [
        (1, 0.0), (f_col - 8, 0.0), (f_col + 4, 0.95), (960, 1.15),
        (f_blg, 1.20), (f_pel + 6, 1.25), (f_pel + 34, 0.0),
    ])
    _set_val_keyframes(mats["trapped_gas_overpressure"], "VFX_Phase", [(f_col - 10, 0.0), (f_pel + 90, 20.0)])
    _set_val_keyframes(mats["trapped_gas_overpressure"], "VFX_Intensity", [
        (1, 0.0), (f_col - 10, 0.0), (f_col + 8, 0.90), (f_blg, 1.05),
        (f_pel, 1.25), (1258, 1.05), (f_pel + 62, 0.55), (f_pel + 88, 0.0),
    ])
    # Glowing molten sheared tear seams on rupture (f=1222..1265), cooling back to scorched steel by f=1385!
    _set_val_keyframes(mats["barrel_hot_fracture"], "VFX_Intensity", [
        (1, 0.0), (f_blg - 4, 0.0), (f_pel - 2, 0.55), (f_pel + 8, 1.85),
        (1258, 1.45), (1326, 0.32), (1385, 0.14), (C.TOTAL_FRAMES, 0.05),
    ])
    _set_val_keyframes(mats["muzzle_mud_spray"], "VFX_Phase", [(f_pel, 0.0), (f_pel + 120, 6.0)])
    _set_val_keyframes(mats["muzzle_mud_spray"], "VFX_Intensity", [
        (1, 0.0), (f_pel - 2, 0.0), (f_pel + 10, 1.05), (f_pel + 55, 0.72), (f_pel + 110, 0.0),
    ])
    _set_val_keyframes(mats["rupture_smoke_plume"], "VFX_Phase", [(f_pel, 0.0), (C.TOTAL_FRAMES, 11.0)])
    _set_val_keyframes(mats["rupture_smoke_plume"], "VFX_Intensity", [
        (1, 0.0), (f_pel + 4, 0.0), (f_pel + 28, 1.05), (1385, 0.90), (C.TOTAL_FRAMES, 0.62),
    ])
    _set_val_keyframes(mats["incandescent_sparks"], "VFX_Intensity", [
        (1, 0.0), (f_pel - 2, 0.0), (f_pel + 6, 1.35), (f_pel + 52, 0.65), (f_pel + 92, 0.0),
    ])


def _make_mach_crescent(rad: float, bow_x: float, thick: float, seg_phi: int = 28) -> Any:
    """Smooth parabolic Mach shockwave crescent bowl strictly inside bore (bows toward +X by `bow_x`)."""
    bm = bmesh.new()
    rings = []
    prof = ((0.18, 1.00), (0.55, 0.72), (0.86, 0.30), (1.00, 0.00))
    for side in (-0.5, 0.5):
        for ru, xu in prof:
            rr = rad * ru
            xx = bow_x * xu + side * thick
            rings.append([bm.verts.new((xx, rr * math.sin(2.0 * math.pi * k / seg_phi), rr * math.cos(2.0 * math.pi * k / seg_phi))) for k in range(seg_phi)])
    for base in (0, 4):
        for i in range(3):
            for k in range(seg_phi):
                kn = (k + 1) % seg_phi
                vs = [rings[base + i][k], rings[base + i + 1][k], rings[base + i + 1][kn], rings[base + i][kn]]
                bm.faces.new(vs if base == 4 else list(reversed(vs))).smooth = True
    for k in range(seg_phi):
        kn = (k + 1) % seg_phi
        bm.faces.new([rings[3][k], rings[7][k], rings[7][kn], rings[3][kn]]).smooth = True
        bm.faces.new([rings[0][kn], rings[4][kn], rings[4][k], rings[0][k]]).smooth = True
    return bm


def _make_chevron_arrow(direction: float = -1.0, length: float = 0.0068, height: float = 0.0030, depth: float = 0.0012) -> Any:
    """Sleek 3D extruded chevron-arrow strictly inside bore (`height=3.0mm < BORE_R=3.95mm`)."""
    bm = bmesh.new()
    d, w, h = float(direction), length, height
    pts_xz = [
        (d * 0.55 * w, 0.0), (-d * 0.35 * w, h), (-d * 0.55 * w, h * 0.72),
        (d * 0.02 * w, 0.0), (-d * 0.55 * w, -h * 0.72), (-d * 0.35 * w, -h),
    ]
    v_f = [bm.verts.new((px, -0.5 * depth, pz)) for px, pz in pts_xz]
    v_b = [bm.verts.new((px,  0.5 * depth, pz)) for px, pz in pts_xz]
    bm.faces.new(v_f if d > 0 else list(reversed(v_f))).smooth = False
    bm.faces.new(list(reversed(v_b)) if d > 0 else v_b).smooth = False
    n = len(pts_xz)
    for i in range(n):
        in_ = (i + 1) % n
        bm.faces.new([v_f[i], v_b[i], v_b[in_], v_f[in_]]).smooth = False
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


def _build_bore_fire_and_air_cushion(col: Any, mats: dict[str, Any], vfx_root: Any) -> dict[str, Any]:
    """Rich fuller 60,000 PSI chamber-to-bore propellant flame jet (`rad_yz=0.0039m`) & Fresnel compressed air column."""
    fire_obj = RV.link_vfx(col, "VFX_Propellant_Fire_Jet", RV.displaced_organic_blob(0.50, 0.0039, subdiv=4, amp=0.08), mats["propellant_ignition_fire"], vfx_root)
    f_fire, f_imp, f_col, f_pel = C.EV["powder_blast_60k"], C.EV["mud_plug_impact"], C.EV["headon_gas_collision"], C.EV["banana_peel_rupture"]
    kf_f = sorted(set([f_fire - 6, f_fire, 330, f_imp, f_col, f_pel + 50] + list(range(f_fire, f_col + 16, 8))))
    for fi in kf_f:
        bs = C.ballistic_state(float(fi))
        x_tail = -0.132
        x_head = max(x_tail + 0.022, min(bs["bullet_x"] - 0.015, bs["gas_front_x"]))
        length = max(0.024, x_head - x_tail)
        cx = 0.5 * (x_tail + x_head)
        fire_obj.location = Vector((cx - PIVOT_X, 0.0, 0.0))
        fire_obj.scale = (length, 0.96, 0.96)  # stays cleanly inside 0.0040m bore wall!
        fire_obj.keyframe_insert("location", frame=fi); fire_obj.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(fire_obj, interp="BEZIER")
    SA.keyframe_visibility(fire_obj, ((f_fire - 4, f_pel + 48),), total_frames=C.TOTAL_FRAMES)

    bm_air = bmesh.new()
    bmesh.ops.create_cone(bm_air, cap_ends=False, cap_tris=False, segments=32, radius1=0.00365, radius2=0.00365, depth=1.0)
    for v in bm_air.verts:
        v.co = Vector((v.co.z, v.co.x, v.co.y))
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
    """Separated cyan rebound (`<`) vs amber incoming (`>`) at f=775 -> clean head-on in-bore collision at f=960."""
    f_imp, f_reb = C.EV["mud_plug_impact"], C.EV["shockwave_rebound"]
    f_col, f_blg, f_pel = C.EV["headon_gas_collision"], C.EV["steel_bulge_groan"], C.EV["banana_peel_rupture"]

    # 1. 4 Stacked Saturated Cyan Wave Fronts (strictly inside bore r=0.0036m; at f=775 clearly on right X=0.356..0.378!)
    cyan_fronts: list[Any] = []
    for idx in range(4):
        bm = _make_mach_crescent(0.00360, 0.0032, 0.00055, seg_phi=28)
        wf = RV.link_vfx(col, f"VFX_AirWave_Front_{idx + 1:02d}", bm, mats["cyan_shockwave"], vfx_root)
        kf_c = sorted(set(list(range(490, f_imp, 12)) + [f_imp - 2, f_imp, f_imp + 8, f_reb, 775, 845, f_col, 960, 990]))
        for fi in kf_c:
            bs = C.ballistic_state(float(fi))
            if fi <= f_imp:
                x_lo = min(bs["bullet_x"] + 0.017, C.MUD_PLUG_X[0] - 0.010)
                x_hi = C.MUD_PLUG_X[0] - 0.0025
                xw = C.lerp(x_lo, x_hi, 0.22 + 0.23 * idx)
                sx = 0.90 + 0.20 * C.smoothstep(520.0, float(f_imp), float(fi))
            else:
                u = C.smoothstep(float(f_imp + idx * 6), 960.0, float(fi))
                xw = C.lerp(C.MUD_PLUG_X[0] - 0.003 - idx * 0.002, 0.324 + idx * 0.0065, u)
                sx = -1.15 - 0.15 * u  # concave curvature rebounds cleanly -X
            wf.location = Vector((xw - PIVOT_X, 0.0, 0.0))
            wf.scale = (sx, 1.0, 1.0)
            wf.keyframe_insert("location", frame=fi); wf.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(wf, interp="BEZIER")
        SA.keyframe_visibility(wf, ((492, 995),), total_frames=C.TOTAL_FRAMES)
        cyan_fronts.append(wf)

    # 2. 3 Directional Cyan Rebound Chevrons strictly inside bore (`< < <` on right @ f=775, colliding @ f=960)
    reb_arrows: list[Any] = []
    for idx in range(3):
        arr = RV.link_vfx(col, f"VFX_Rebound_Arrow_{idx + 1:02d}", _make_chevron_arrow(-1.0, 0.0068, 0.0030, 0.0012), mats["cyan_shockwave"], vfx_root)
        off = idx * 0.0105
        for fi in (f_imp + 2, f_reb, 775, 845, f_col, 960, 990):
            u = C.smoothstep(float(f_imp + 4), 960.0, float(fi))
            xw = C.lerp(C.MUD_PLUG_X[0] - 0.006 - off * 0.35, 0.328 + off, u)
            arr.location = Vector((xw - PIVOT_X, -0.0018, 0.0))
            arr.scale = (1.0, 1.0, 1.0)
            arr.keyframe_insert("location", frame=fi); arr.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(arr, interp="BEZIER")
        SA.keyframe_visibility(arr, ((f_imp + 4, 995),), total_frames=C.TOTAL_FRAMES)
        reb_arrows.append(arr)

    # 3. 2 Forward Amber Propellant Wave Fronts + Chevrons (`> >` clearly separated on left X~0.275 @ f=775 -> head-on @ 0.312 @ f=960!)
    prop_waves: list[Any] = []
    for idx in range(2):
        pw = RV.link_vfx(col, f"VFX_PropWave_Front_{idx + 1:02d}", _make_mach_crescent(0.00365, 0.0034, 0.00058, seg_phi=28), mats["amber_wave_arrow"], vfx_root)
        pa = RV.link_vfx(col, f"VFX_PropWave_Arrow_{idx + 1:02d}", _make_chevron_arrow(+1.0, 0.0068, 0.0030, 0.0012), mats["amber_wave_arrow"], vfx_root)
        lag = idx * 0.0115
        for fi in (665, f_imp, f_reb, 775, 845, f_col, 960, 1005):
            u = C.smoothstep(670.0, 960.0, float(fi))
            xw = C.lerp(0.215 - lag, 0.312 - lag, u)
            pw.location = Vector((xw - PIVOT_X, 0.0, 0.0))
            pw.scale = (1.05 + 0.15 * u, 1.0, 1.0)
            pw.keyframe_insert("location", frame=fi); pw.keyframe_insert("scale", frame=fi)
            pa.location = Vector((xw - 0.006 - PIVOT_X, -0.0018, 0.0))
            pa.scale = (1.0, 1.0, 1.0)
            pa.keyframe_insert("location", frame=fi); pa.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(pw, interp="BEZIER"); SA.set_fcurve_interp(pa, interp="BEZIER")
        SA.keyframe_visibility(pw, ((670, 1010),), total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(pa, ((670, 1010),), total_frames=C.TOTAL_FRAMES)
        prop_waves.extend((pw, pa))

    # 4. In-Bore Head-On Collision Core + Stress Rings + HeatMap (STRICTLY <= 0.0040m rad_yz for ALL f < 1222!)
    spike_core = RV.link_vfx(col, "VFX_Collision_Spike_Core", RV.displaced_organic_blob(0.014, 0.0032, subdiv=4, freq=6.4, amp=0.14), mats["amber_wave_arrow"], rupt_root)
    spike_core.location = Vector((0.319 - C.PEEL_ZONE_X[0], 0.0, 0.0))
    for fi, sx, syz in ((f_col - 6, 0.15, 0.25), (f_col + 6, 0.85, 0.90), (960, 1.05, 1.00), (f_blg, 1.20, 1.02), (f_pel - 1, 1.25, 1.04), (f_pel + 6, 1.45, 1.65), (f_pel + 24, 0.35, 0.35)):
        spike_core.scale = (sx, syz, syz)
        spike_core.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(spike_core, interp="BEZIER")
    SA.keyframe_visibility(spike_core, ((f_col - 4, f_pel + 26),), total_frames=C.TOTAL_FRAMES)

    spike_rings: list[Any] = []
    for idx, xw in enumerate((0.308, 0.319, 0.332), start=1):
        sr = RV.link_vfx(col, f"VFX_Pressure_Spike_Ring_{idx:02d}", _make_torus_ring(0.0033, 0.00048, 32, 10), mats["pressure_wave_rings"], rupt_root)
        sr.location = Vector((xw - C.PEEL_ZONE_X[0], 0.0, 0.0))
        for fi, sc in ((f_col - 2, 0.60), (960, 0.95), (f_blg, 1.00), (f_pel - 1, 1.02), (f_pel + 10, 1.85), (f_pel + 28, 2.35)):
            sr.scale = (1.10, sc, sc)
            sr.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(sr, interp="BEZIER")
        SA.keyframe_visibility(sr, ((f_col, f_pel + 30),), total_frames=C.TOTAL_FRAMES)
        spike_rings.append(sr)

    bm_hm = bmesh.new()
    bmesh.ops.create_cone(bm_hm, cap_ends=False, cap_tris=False, segments=32, radius1=0.00385, radius2=0.00380, depth=0.115)
    for v in bm_hm.verts:
        v.co = Vector((v.co.z, v.co.x, v.co.y))
    heat_sleeve = RV.link_vfx(col, "VFX_Bore_Wall_HeatMap", bm_hm, mats["pressure_wave_rings"], rupt_root)
    heat_sleeve.location = Vector((0.326 - C.PEEL_ZONE_X[0], 0.0, 0.0))
    for fi, syz in ((f_col - 2, 0.94), (960, 0.98), (f_blg, 1.00), (f_pel - 1, 1.00), (f_pel + 8, 1.32), (f_pel + 28, 1.45)):
        heat_sleeve.scale = (1.0, syz, syz)
        heat_sleeve.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(heat_sleeve, interp="BEZIER")
    SA.keyframe_visibility(heat_sleeve, ((f_col, f_pel + 30),), total_frames=C.TOTAL_FRAMES)
    return {
        "cyan_fronts": cyan_fronts, "rebound_arrows": reb_arrows, "prop_waves": prop_waves,
        "spike_core": spike_core, "spike_rings": spike_rings, "heat_sleeve": heat_sleeve,
    }


def build_mudplug_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], hero_info: dict[str, Any]) -> dict[str, Any]:
    """Assemble all local-space bore shockwave collision, 480W rupture flash, tight seam jets & shrapnel VFX."""
    del hero_info
    _animate_shader_drivers(mats)
    vfx_root, rupt_root = local_roots["vfx"], local_roots["rupture"]
    lights = RV.build_rupture_flash_lights(col, vfx_root, rupt_root)
    bore = _build_bore_fire_and_air_cushion(col, mats, vfx_root)
    shock = _build_bore_shockwave_collision(col, mats, vfx_root, rupt_root)
    rupture = RV.build_rupture_climax_vfx(col, mats, rupt_root)
    print("[Hero_MudPlug_VFX] 480W rupture flash + tight seam jets + 18 shrapnel + in-bore cyan/amber collision ready", flush=True)
    return {"lights": lights, "bore": bore, "shock": shock, "rupture": rupture}
