"""v35_scene_props.py — V35 Prop Re-Baker + Full-Frame 105mm Cotton/Linen Fiber Jungle & Rewind Mechanics (<= 345 lines)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import v27_bill_teardown as V27B, v27_contract as C27, v27_hero_gun_bullet as V27G, v27_stack_xray as V27S, v35_contract as C  # noqa: E402

_PIVOT_W, _EJECT_L = Vector(C.GUN_PIVOT_WORLD), Vector((-0.004, -0.0095, 0.056))
_MUZZLE_L = Vector((C.GUN_MUZZLE_X, C.Y_AXIS, C.Z_AXIS)) - _PIVOT_W
_DX_STACK, _DOME_PEAK, _DOME_R, _TF = C.STACK_X0 - C27.STACK_X0, 0.0185, 0.0240, C.TOTAL_FRAMES
_LR = int(C.EV.get("loop_gun_return", _TF - 10))
_RIP, _UNRIP = C.EV["bill_rip_1"], C.EV["rewind_bill_restore"]
_F2, _STK0, _STK1 = C.EV["fire_2"], C.EV["auto_stack_start"], C.EV["stack_settled"]
_DIVE0, _CUT0 = C.EV.get("fiber_dive_start", 518), C.EV["cutaway_open"]
_IMP, _STOP, _END = C.EV["front_impact"], C.EV["bullet_dead_stop"], C.EV["loop_whip_start"] - 1
_FIBER_CTR = Vector(getattr(C, "FIBER_MACRO_CENTER", (C.STACK_CX, 0.0, 0.0)))
# Rotate V27 Y-Z fiber weave +90 deg Z to face -Y camera squarely at FIBER_MACRO_CENTER (X:0.193..0.259, Z:-0.031..+0.032)
_FIB_X_MID, _FIB_SX, _FIB_SY, _FIB_SZ = 0.02185, 1.00, 1.12, 0.96
_DROP_Z, _CASCADE_X_CAP = float(getattr(C, "STACK_PAYOFF_DROP_Z", -0.0360)), 0.2835

def _clr(*idbs: Any) -> None:
    for idb in idbs:
        if idb is not None and getattr(idb, "animation_data", None) is not None: idb.animation_data_clear()
def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for attr, val in vals.items(): setattr(obj, attr, val); obj.keyframe_insert(attr, frame=fr)
def _sk_map(obj: Any) -> dict[str, Any]:
    return dict(obj.data.shape_keys.key_blocks) if (obj and obj.data and getattr(obj.data, "shape_keys", None)) else {}
def _const_jump(idb: Any, frames: list[int]) -> None:
    SA.set_fcurve_interp(idb, "BEZIER"); SA.set_fcurve_interp(idb, "CONSTANT", frames=frames)
def _payoff_dz(ff: float) -> float:
    return 0.0 if (ff <= 950.0 or ff > float(_END)) else _DROP_Z * C.smoothstep(950.0, 990.0, ff)
def _bill_ox(rx: float, ry: float, rz: float, hw: float, hh: float) -> float:
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    return 0.00014 * abs(cy * cz) + hw * abs(sx * sy * cz - cx * sz) + hh * abs(cx * sy * cz + sx * sz)
def _bill_eff_f(ff: float) -> float: return (174.0 + (ff - _RIP)) if ff <= 212.0 else (174.0 + (_UNRIP - ff))
def _piecewise(tf: float, pts: tuple[tuple[float, float], ...]) -> float:
    if tf <= pts[0][0]: return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts[:-1], pts[1:]):
        if tf <= t1: return C.lerp(v0, v1, C.smoothstep(t0, t1, tf))
    return pts[-1][1]

def _key_ballistic(obj: Any, f0: int, f1: int, p0: Vector, vel: Vector, spn: Vector, drag: float, grav: float, step: int, rev: bool = False, fade: bool = False) -> None:
    for fr in sorted(set(list(range(f0, f1 + 1, step)) + [f1])):
        t = ((f1 - fr) if rev else (fr - f0)) / float(C.FPS)
        kw: dict[str, Any] = {"location": p0 + vel * ((1.0 - math.exp(-drag * t)) / drag) + Vector((0.0, 0.0, -grav * t * t)),
                              "rotation_euler": Euler((spn.x * t, spn.y * t, spn.z * t), "XYZ")}
        if fade:
            u = C.clamp((fr - f0) / float(max(1, f1 - f0)), 0.0, 1.0)
            sc_f = C.smoothstep(0.0, 0.10, u) * (1.0 - 0.85 * C.smoothstep(0.72, 1.0, u)); kw["scale"] = Vector((sc_f, sc_f, sc_f))
        _kf(obj, fr, **kw)

def _v35_gun_pose(ff: float) -> tuple[float, float, float, float]:
    """`(root_dx, pitch_deg, slide_dx, trig_deg)` across Shot 1, rewind snap-forward, Shot 2 & exact f=1==f=TOTAL_FRAMES loop."""
    if 295.0 <= ff <= 345.0:
        w_s, w_r = 1.0 - C.smoothstep(322.0, 342.0, ff), 1.0 - C.smoothstep(300.0, 338.0, ff)
        return (-0.0320 * w_r, 12.0 * w_r, -0.0285 * w_s, 10.0 + 14.0 * w_s)
    dx_r, p_deg = C.gun_free_recoil_pose(ff)
    trig = 24.0 if (2.0 <= ff <= 25.0 or 472.0 <= ff <= 495.0) else (20.0 if (25.0 < ff <= 52.0 or 495.0 < ff <= 514.0) else 10.0)
    return (dx_r, p_deg, C.gun_slide_recoil(ff), trig)

def _rekey_gun_and_vfx(gun: dict[str, Any]) -> list[str]:
    root, frame, slide, barrel, trig, brand = gun["gun_root"], gun["frame"], gun["slide"], gun["barrel"], gun["trigger"], gun["brand"]
    _clr(root, frame, slide, barrel, trig, brand)
    kfs = sorted(set(list(range(1, 53, 2)) + list(range(296, 346, 3)) + list(range(464, 515, 2))
                     + [1, 2, 5, 9, 25, 38, 52, 294, 295, 322, 342, 345, 463, 464, 471, 472, 475, 479, 495, 502, 514, _LR - 1, _LR, _TF]))
    for fr in kfs:
        dx_r, p_deg, s_dx, t_deg = _v35_gun_pose(float(fr))
        _kf(root, fr, location=_PIVOT_W + Vector((dx_r, 0.0, 0.0)), rotation_euler=Euler((0.0, -math.radians(p_deg), 0.0), "XYZ"))
        if slide: _kf(slide, fr, location=Vector((s_dx, 0.0, 0.0)))
        if barrel: _kf(barrel, fr, rotation_euler=Euler((0.0, -math.radians(2.2 * C.clamp(abs(s_dx) / 0.0285, 0.0, 1.0)), 0.0), "XYZ"))
        if trig: _kf(trig, fr, rotation_euler=Euler((0.0, math.radians(t_deg), 0.0), "XYZ"))
    for o in (root, slide, barrel, trig):
        if o: _const_jump(o, [52, 294, 345, 463, 514, _LR - 1])
    for o in (frame, slide, barrel, trig, brand):
        if o: SA.keyframe_visibility(o, list(C.GUN_VIS_WINDOWS), total_frames=_TF)
    names = [o.name for o in (root, slide, barrel, trig) if o]
    for idx, fl in enumerate(gun["muzzle_flashes"]):
        _clr(fl)
        for sf, seq in ((2, ((0, 0.68), (1, 0.85), (2, 0.76), (3, 0.42))), (_F2, ((0, 0.70), (1, 0.85), (2, 0.85), (3, 0.85), (4, 0.85), (5, 0.70), (6, 0.40)))):
            for off, sc in seq: s = min(0.92, sc * (1.0 + 0.04 * idx)); _kf(fl, sf + off, scale=Vector((s, s * 0.96, s * 0.96)))
        _const_jump(fl, [5, _F2 - 1]); SA.keyframe_visibility(fl, [(2, 5), (_F2, _F2 + 6)], total_frames=_TF); names.append(fl.name)
    ml = gun["muzzle_light"]; _clr(ml, ml.data)
    for fr, en in ((1, 0.0), (2, 30.0), (3, 45.0), (4, 24.0), (5, 10.0), (6, 0.0), (_F2 - 1, 0.0), (_F2, 32.0),
                   (_F2 + 1, 45.0), (_F2 + 2, 42.0), (_F2 + 3, 45.0), (_F2 + 4, 45.0), (_F2 + 5, 26.0), (_F2 + 6, 10.0), (_F2 + 7, 0.0), (_TF, 0.0)):
        _kf(ml.data, fr, energy=en)
    SA.set_fcurve_interp(ml.data, "CONSTANT"); SA.keyframe_visibility(ml, [(2, 5), (_F2, _F2 + 6)], total_frames=_TF); names.append(ml.name)
    shk = gun["shock_ring"]; _clr(shk)
    for sf, seq in ((2, ((0, 0.45, 0.003), (1, 1.42, 0.022), (2, 2.35, 0.044))), (_F2, ((0, 0.45, 0.003), (2, 1.05, 0.014), (4, 1.55, 0.026), (6, 2.40, 0.046)))):
        for off, sc, dx in seq: _kf(shk, sf + off, location=_MUZZLE_L + Vector((dx, 0.0, 0.0)), scale=Vector((1.0, sc, sc)))
    _const_jump(shk, [4, _F2 - 1]); SA.keyframe_visibility(shk, [(2, 4), (_F2, _F2 + 6)], total_frames=_TF); names.append(shk.name)
    for wi, w_obj in enumerate(gun["smoke_wisps"]):
        _clr(w_obj); orig = (_MUZZLE_L + Vector((0.010, 0.0, 0.004)), _MUZZLE_L + Vector((0.018, -0.003, -0.002)), _EJECT_L)[wi]
        for sf, o0 in ((2, 4), (_F2, 7)):
            for doff, sc, dz, rz in ((0, 0.25, 0.0, 0.0), (7, 1.05, 0.014, 0.28), (16, 1.30, 0.030, 0.58), (22, 0.05, 0.040, 0.80)):
                _kf(w_obj, sf + o0 + doff, location=orig + Vector((0.008 * dz, 0.0, dz)), scale=Vector((sc, sc, sc)), rotation_euler=Euler((0.0, 0.0, rz * (1 if wi % 2 == 0 else -1)), "XYZ"))
        _const_jump(w_obj, [28, _F2 + 6]); SA.keyframe_visibility(w_obj, [(6, 28), (_F2 + 7, _F2 + 29)], total_frames=_TF); names.append(w_obj.name)
    rng_g = random.Random(27009)
    for k, sp in enumerate(gun["powder_glints"]):
        _clr(sp); az, cone, spd = rng_g.uniform(0.0, 2.0 * math.pi), rng_g.uniform(0.10, 0.56), rng_g.uniform(0.60, 1.25)
        vel, dur = Vector((math.cos(cone), math.sin(cone) * math.cos(az), math.sin(cone) * math.sin(az))) * spd, min(12, 7 + (k % 6))
        for sf in (2, _F2):
            for off in (0, 4, dur): _kf(sp, sf + off, location=_MUZZLE_L + vel * (off / float(C.FPS)))
        _const_jump(sp, [2 + dur, _F2 - 1]); SA.keyframe_visibility(sp, [(2, 2 + dur), (_F2, _F2 + dur)], total_frames=_TF); names.append(sp.name)
    cas = gun["casing"]; _clr(cas); c_orig = _PIVOT_W + _EJECT_L
    for si, sf in enumerate((2, _F2)):
        v_use = Vector((-1.12, -0.52, 0.78)) if si == 0 else Vector((-1.04, -0.58, 0.84))
        for off in range(2, 28, 2):
            dt = (off - 2) / float(C.FPS); t_eff = dt if off <= 10 else (8.0 / float(C.FPS) + (off - 10) * 0.55 / float(C.FPS))
            spn = (26.0 if si == 0 else 29.5) * 2.0 * math.pi * t_eff
            _kf(cas, sf + off, location=c_orig + v_use * t_eff + Vector((0.0, 0.0, -1.55 * t_eff * t_eff)), rotation_euler=Euler((0.4 + 0.38 * spn, 0.3 + spn, 0.6 - 0.52 * spn), "XYZ"))
    _const_jump(cas, [28, _F2 + 1]); SA.keyframe_visibility(cas, [(4, 28), (_F2 + 2, _F2 + 26)], total_frames=_TF); names.append(cas.name)
    return names

def _rekey_bullet(gun: dict[str, Any]) -> list[str]:
    bul = gun["bullet"]; _clr(bul, bul.data.shape_keys)
    sk_m = _sk_map(bul).get("MushroomDeform")
    if sk_m:
        for fr in sorted(set([1, _IMP - 1, _IMP] + list(range(_IMP + 2, _STOP + 1, 6)) + [822, _STOP, _END, _TF])):
            sk_m.value = C.smoothstep(float(_IMP), 822.0, float(fr)); sk_m.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(bul.data.shape_keys, "BEZIER")
    kfs = sorted(set(list(range(1, 343, 2)) + list(range(472, 636, 8)) + list(range(636, 956, 2)) + list(range(950, 994, 2))
                     + [76, 78, 82, 148, 152, 158, 168, 198, 212, 244, 268, 272, 341, 342, 471, 472, 912, 924, 934, 948, 990, 1020, 1075, 1095, _END, _END + 1, _TF]))
    for fr in kfs:
        ff = float(fr); bx, spin = float(C.bullet_x(ff)), float(C.bullet_spin_rad(ff))
        dx_w = bx + (float(C.stack_kick_x(ff)) if ff >= float(_IMP) else 0.0)
        wob = math.radians(1.2) * C.smoothstep(144.0, 152.0, ff) * (1.0 - C.smoothstep(176.0, 192.0, ff))
        if ff < float(_IMP): rot, sc = Euler((spin, wob * math.sin(spin * 0.5), wob * math.cos(spin * 0.5)), "XYZ"), Vector((1.0, 1.0, 1.0))
        else: ms, (pitch, yaw) = C.bullet_mushroom_scale(ff), C.bullet_tilt_rad(ff); rot, sc = Euler((spin, pitch, yaw), "XYZ"), Vector((ms[0], ms[1], ms[2]))
        _kf(bul, fr, location=Vector((dx_w, 0.0004 * wob * math.cos(spin * 0.5), _payoff_dz(ff) + 0.0004 * wob * math.sin(spin * 0.5))), rotation_euler=rot, scale=sc)
    _const_jump(bul, [342, 471, _END]); SA.keyframe_visibility(bul, [(2, 341), (_F2, _END)], total_frames=_TF)
    return [bul.name]

def _rekey_single_bill(single: dict[str, Any]) -> list[str]:
    tent_pts = ((160.0, 0.0), (168.0, 0.92), (174.0, 1.00), (178.0, 0.42), (182.0, 0.24), (194.0, 0.14), (225.0, 0.06))
    bill, center, sf = single["single_bill"], single["intact_center"], single["stretch_fibers"]
    for o in (bill, center, sf): _clr(o, o.data.shape_keys)
    bsk, csk, ssk = _sk_map(bill), _sk_map(center), _sk_map(sf)
    for fr in sorted(set([1, 62, 64, 72, 77, 78, 82, 86, 98, 130, 198, 212, 268, 272, 282, 286, 345, _LR, _TF] + list(range(86, 136, 4)) + list(range(236, 286, 3)))):
        tf = 1.0 if fr >= _LR else _bill_eff_f(float(fr)); tv = _piecewise(tf, tent_pts)
        if "tent_cone" in bsk: bsk["tent_cone"].value = tv; bsk["tent_cone"].keyframe_insert("value", frame=fr)
        if "tent_cone" in csk: csk["tent_cone"].value = min(1.0, tv) if tf <= 174.0 else 1.0; csk["tent_cone"].keyframe_insert("value", frame=fr)
        dt = max(0.0, (tf - 182.0) / float(C.FPS))
        amp = 0.0 if (tf < 182.0 or tf > 226.0) else math.exp(-dt * 4.5) * C.smoothstep(182.0, 186.0, tf) * (1.0 - C.smoothstep(214.0, 226.0, tf))
        if "fabric_ripple" in bsk:
            bsk["fabric_ripple"].value = amp * math.cos(dt * 28.0); bsk["fabric_ripple"].keyframe_insert("value", frame=fr)
            bsk["fabric_ripple_phase"].value = -amp * math.sin(dt * 28.0); bsk["fabric_ripple_phase"].keyframe_insert("value", frame=fr)
    for o in (bill, center): SA.set_fcurve_interp(o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(bill, [(1, _STK0 - 1), (_LR, _TF)], total_frames=_TF)
    SA.keyframe_visibility(center, [(1, _RIP - 1), (_UNRIP, _STK0 - 1), (_LR, _TF)], total_frames=_TF)
    names = [bill.name, center.name, sf.name]
    for fr, v_st, v_sn in ((71, 0.0, 0.0), (72, 0.15, 0.0), (78, 1.0, 0.0), (80, 0.35, 0.72), (83, 0.0, 1.0), (84, 0.0, 1.0),
                           (261, 0.0, 1.0), (263, 0.0, 1.0), (266, 0.35, 0.72), (268, 1.0, 0.0), (274, 0.0, 0.0)):
        ssk["Stretched"].value, ssk["Snapped"].value = v_st, v_sn
        ssk["Stretched"].keyframe_insert("value", frame=fr); ssk["Snapped"].keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(sf.data.shape_keys, "BEZIER"); SA.keyframe_visibility(sf, [(72, 84), (262, 274)], total_frames=_TF)
    rng_p, dx_rim = random.Random(27007), V27B._tent_dx(V27B._R_OPEN)
    for i, (hinge, petal, fuzz) in enumerate(zip(single["hinges"], single["petals"], single["petal_fuzz"])):
        _clr(hinge, petal, fuzz)
        th, d_off = (2.0 * math.pi * i / float(V27B._N_PETALS)) + rng_p.uniform(-0.07, 0.07), rng_p.uniform(-3.0, 4.0)
        p_pts = ((174.0, 42.0 + d_off * 0.4), (176.0, 76.0 + d_off * 0.6), (178.0, 98.0 + abs(d_off)),
                 (182.0, 108.0 + d_off), (188.0, 90.0 + d_off * 0.5), (194.0, 93.5 + d_off * 0.5), (225.0, 92.0 + d_off * 0.4))
        for fr in (77, 78, 82, 86, 92, 128, 198, 212, 250, 258, 263, 267):
            tf = _bill_eff_f(float(fr))
            _kf(hinge, fr, location=Vector((C.X_SINGLE_BILL + dx_rim * _piecewise(tf, tent_pts), V27B._R_OPEN * math.cos(th), V27B._R_OPEN * math.sin(th))))
            _kf(petal, fr, rotation_euler=Euler((0.0, 0.0, math.radians(_piecewise(tf, p_pts))), "XYZ"))
        SA.set_fcurve_interp(hinge, "BEZIER"); SA.set_fcurve_interp(petal, "BEZIER")
        for o in (petal, fuzz): SA.keyframe_visibility(o, [(_RIP, _UNRIP - 1)], total_frames=_TF)
        names.extend([hinge.name, petal.name, fuzz.name])
    chad = single["paper_chad"]; _clr(chad)
    for f0, f1, rev in ((_RIP, 132, False), (236, _UNRIP - 1, True)):
        for fr in range(f0, f1 + 1, 4):
            u = C.clamp(((f1 - fr) if rev else (fr - f0)) / float(max(1, f1 - f0)), 0.0, 1.0)
            _kf(chad, fr, location=Vector((min(float(C.bullet_x(float(fr))), C.X_SINGLE_BILL + 0.05) + 0.0028 + 0.024 * (u ** 1.35), 0.024 * (u ** 1.25), 0.021 * (u ** 1.15))), rotation_euler=Euler((u * 1.1, u * 3.4, u * 2.2), "XYZ"))
    _const_jump(chad, [132, 235]); SA.keyframe_visibility(chad, [(_RIP, 132), (236, _UNRIP - 1)], total_frames=_TF); names.append(chad.name)
    rng_c = random.Random(27052)
    for idx, sh in enumerate(single["single_confetti"]):
        _clr(sh); ang, r_sp = (2.0 * math.pi * idx / 36.0) + rng_c.uniform(-0.18, 0.18), rng_c.uniform(0.007, 0.014)
        p0 = Vector((C.X_SINGLE_BILL + rng_c.uniform(0.002, 0.012), r_sp * math.cos(ang), r_sp * math.sin(ang)))
        rad = rng_c.uniform(0.06, 0.18) if idx < 24 else rng_c.uniform(0.08, 0.21)
        vel, spn = Vector((rng_c.uniform(0.05, 0.19), rad * math.cos(ang), rad * math.sin(ang))), Vector((rng_c.uniform(-11, 11), rng_c.uniform(-11, 11), rng_c.uniform(-11, 11)))
        d_f = (idx % 6) * 2; f0, f1, r0, r1 = _RIP + d_f, min(136, _RIP + d_f + 46), max(226, _UNRIP - 38 - d_f // 2), _UNRIP - 1
        _key_ballistic(sh, f0, f1, p0, vel, spn, 3.1, 0.14, 8); _key_ballistic(sh, r0, r1, p0, vel, spn, 3.1, 0.14, 8, rev=True)
        _const_jump(sh, [f1, r0 - 1]); SA.keyframe_visibility(sh, [(f0, f1), (r0, r1)], total_frames=_TF)
    return names

def _build_fiber_backdrop(col: Any, local_root: Any) -> bpy.types.Object:
    """Deep olive-emerald linen substrate at Y=+0.014m (visible ONLY f=518..624, zero blue grid behind macro!)."""
    mat = bpy.data.materials.new("Mat_V35_FiberBackdrop"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tr, tc = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeTexCoord")
    wx, wz, ns, bmp = n("ShaderNodeTexWave"), n("ShaderNodeTexWave"), n("ShaderNodeTexNoise"), n("ShaderNodeBump")
    m_wv, m_all, cmix, fade_mx, lp, sh_mx = n("ShaderNodeMath"), n("ShaderNodeMath"), n("ShaderNodeMix"), n("ShaderNodeMixShader"), n("ShaderNodeLightPath"), n("ShaderNodeMixShader")
    tc.object, fade_mx.name, cmix.data_type = local_root, "BackdropFade", "RGBA"
    for w, d, s, dist in ((wx, "X", 240.0, 2.4), (wz, "Z", 260.0, 2.8)): w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, s, dist
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 180.0, 8.0, 0.70
    m_wv.operation, m_all.operation, m_all.use_clamp, m_wv.inputs[1].default_value, m_all.inputs[1].default_value = "MULTIPLY_ADD", "MULTIPLY_ADD", True, 0.55, 0.60
    cmix.inputs[6].default_value, cmix.inputs[7].default_value = (0.006, 0.017, 0.010, 1.0), (0.018, 0.044, 0.023, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.94, 0.03, 0.36, 0.0004
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.35
    for fr, a in ((1, 0.0), (518, 1.0), (621, 1.0), (622, 0.55), (623, 0.22), (624, 0.0), (_TF, 0.0)): fade_mx.inputs["Fac"].default_value = a; fade_mx.inputs["Fac"].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    for s_o, d_i in ((tc.outputs["Object"], wx.inputs["Vector"]), (tc.outputs["Object"], wz.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]),
                     (wx.outputs["Fac"], m_wv.inputs[0]), (wz.outputs["Fac"], m_wv.inputs[2]), (ns.outputs["Fac"], m_all.inputs[0]), (m_wv.outputs["Value"], m_all.inputs[2]),
                     (m_all.outputs["Value"], cmix.inputs[0]), (cmix.outputs[2], bsdf.inputs["Base Color"]), (m_all.outputs["Value"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]),
                     (tr.outputs["BSDF"], fade_mx.inputs[1]), (bsdf.outputs["BSDF"], fade_mx.inputs[2]), (lp.outputs["Is Shadow Ray"], sh_mx.inputs["Fac"]),
                     (fade_mx.outputs["Shader"], sh_mx.inputs[1]), (tr.outputs["BSDF"], sh_mx.inputs[2]), (sh_mx.outputs["Shader"], out.inputs["Surface"])): nt.links.new(s_o, d_i)
    bm = bmesh.new(); hw_x, hh_z = 0.095, 0.115
    bm.faces.new([bm.verts.new((-hw_x, 0.0, -hh_z)), bm.verts.new((hw_x, 0.0, -hh_z)), bm.verts.new((hw_x, 0.0, hh_z)), bm.verts.new((-hw_x, 0.0, hh_z))]).smooth = True
    mesh = bpy.data.meshes.new("Hero_V35_FiberBackdrop_Mesh"); mesh.materials.append(mat); bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    bg = bpy.data.objects.new("Hero_V35_FiberBackdrop", mesh); bg.parent = local_root; col.objects.link(bg)
    bg.location, bg.visible_shadow = Vector((_FIBER_CTR.x, _FIBER_CTR.y + 0.0140, _FIBER_CTR.z)), False
    for fr, sc in ((518, (0.66, 1.0, 0.28)), (519, (0.66, 1.0, 0.28)), (520, (1.0, 1.0, 1.0)), (621, (1.0, 1.0, 1.0)), (622, (0.66, 1.0, 0.28)), (624, (0.66, 1.0, 0.28))): _kf(bg, fr, scale=Vector(sc))
    _const_jump(bg, [519, 621]); SA.keyframe_visibility(bg, [(_DIVE0, 624)], total_frames=_TF); return bg

def _rekey_macro_fibers(single: dict[str, Any], mats: dict[str, Any], col: Any, local_root: Any) -> tuple[list[str], bpy.types.Object]:
    """Full-frame 105mm fiber jungle centered at FIBER_MACRO_CENTER (X:0.193..0.259, Z:-0.031..+0.032) + crisp Cotton/Linen glow."""
    bg, all_objs = _build_fiber_backdrop(col, local_root), [*single["macro_cotton"], *single["macro_linen"], single["macro_sec_red"], single["macro_sec_blue"]]
    loc_fib, rot_fib, sc_fib = Vector((_FIBER_CTR.x, _FIBER_CTR.y - _FIB_SX * _FIB_X_MID, _FIBER_CTR.z)), Euler((0.0, 0.0, 0.5 * math.pi), "XYZ"), Vector((_FIB_SX, _FIB_SY, _FIB_SZ))
    for o in all_objs: _clr(o); o.location, o.rotation_euler, o.scale = loc_fib, rot_fib, sc_fib; SA.keyframe_visibility(o, [(_DIVE0, 624)], total_frames=_TF)
    for key, mp, em, fn, a, b, dfn in (("cotton_fiber", 1.00, 3.40, C.cotton_highlight_strength, 524, 586, C.linen_highlight_strength), ("linen_fiber", 1.00, 3.60, C.linen_highlight_strength, 576, 634, C.cotton_highlight_strength),
                                       ("sec_red", 1.00, 3.60, C.linen_highlight_strength, 576, 634, C.cotton_highlight_strength), ("sec_blue", 1.00, 3.60, C.linen_highlight_strength, 576, 634, C.cotton_highlight_strength)):
        mat = mats.get(key); nt = mat.node_tree if (mat and getattr(mat, "use_nodes", False) and mat.node_tree) else None
        if nt is None: continue
        _clr(nt); hm, he, dm = nt.nodes.get("HighlightMix"), nt.nodes.get("HighlightEmission"), nt.nodes.get("DimMix")
        if he and "Strength" in he.inputs: he.inputs["Strength"].default_value = em
        for nd, pk, ev, seq in ((hm, mp, fn, (1, 524, *range(a, b + 1, 2), 634, _TF)), (dm, 0.82, dfn, (1, 524, *range(526, 635, 2), 634, _TF))):
            if nd is None or ev is None: continue
            for fr in sorted(set(seq)): nd.inputs[0].default_value = float(pk * ev(float(fr))); nd.inputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    return [o.name for o in all_objs] + [bg.name], bg

def _rekey_stack_and_catch(stack: dict[str, Any]) -> list[str]:
    sr = stack["shot_stack_root"]; _clr(sr)
    for fr in sorted(set([1, _IMP - 1, _IMP] + list(range(_IMP, _IMP + 42, 2)) + list(range(916, 994, 2)) + [990, 1020, 1075, 1095, _END, _END + 1, _TF])):
        ff = float(fr); _kf(sr, fr, location=Vector((_DX_STACK + float(C.stack_kick_x(ff)), 0.0, _payoff_dz(ff))))
    SA.set_fcurve_interp(sr, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sr, "CONSTANT", frames=[_END]); names = [sr.name]
    hw, hh, L, dur = C.BILL_HALF_W, C.BILL_HALF_H, C.STACK_LEN_X, 16
    for k, bo in enumerate(stack["cascade_bills"]):
        _clr(bo); uk, side = k / 95.0, (-1.0 if k % 2 == 0 else 1.0)
        fk0 = int(round(C.lerp(float(_STK0), float(_STK1 - dur), uk)))
        x_land = C.lerp(min(C27.STACK_X1 - 0.0005, _CASCADE_X_CAP - 0.0002 - _DX_STACK), C27.STACK_X0 + 0.0005, uk)
        y_fan = side * (0.115 + 0.025 * math.sin(k * 0.41))
        for st in range(9):
            u, rem = st / 8.0, 1.0 - st / 8.0; s = C.smoothstep(0.0, 1.0, u) * 0.72 + u * 0.28
            rx, ry, rz = side * 0.42 * (rem ** 1.22), -0.34 * (rem ** 1.25), -side * 0.38 * (rem ** 1.20)
            lx = min(C.lerp(x_land - 0.095, x_land, s), _CASCADE_X_CAP - _DX_STACK - _bill_ox(rx, ry, rz, hw, hh))
            az = -0.095 * (rem ** 1.25) - 0.018 * math.sin(math.pi * u) + 0.005 * math.sin(2.0 * math.pi * u + k * 0.23) * rem
            _kf(bo, int(round(C.lerp(float(fk0), float(fk0 + dur), u))),
                location=Vector((lx, y_fan * (rem ** 1.38) + 0.010 * math.sin(1.5 * math.pi * u + k * 0.25) * rem, az)), rotation_euler=Euler((rx, ry, rz), "XYZ"))
        SA.set_fcurve_interp(bo, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(bo, [(fk0, min(_STK1, fk0 + dur + 2))], total_frames=_TF)
    grow, straps = stack["grow_core"], stack["build_straps"]; _clr(grow, straps)
    for fr in [358, 366] + list(range(374, _STK1, 8)) + [_STK1]:
        _kf(grow, fr, scale=Vector((C.clamp((fr - 358.0) / float(_STK1 - 358.0), 0.015, 1.0), 1.0, 1.0)))
    for fr, syz in ((450, 1.16), (457, 0.990), (_STK1, 1.00)): _kf(straps, fr, scale=Vector((1.0, syz, syz)))
    for o, win in ((grow, [(358, _STK1)]), (straps, [(450, _STK1)])):
        SA.set_fcurve_interp(o, "BEZIER"); SA.keyframe_visibility(o, win, total_frames=_TF); names.append(o.name)
    solid, entry, cut, fhalf = stack["stack_solid"], stack["entry_hole"], stack["stack_cutaway"], stack["front_slice_half"]
    uncut, cav, plug, lip, wrap = stack["uncut_slot"], stack["cavity"], stack["paper_plug"], stack["lip_fibers"], stack["wrap_fibers"]
    _clr(solid, solid.data.shape_keys, entry, cut, cut.data.shape_keys, fhalf, uncut, uncut.data.shape_keys, cav, plug, lip, wrap)
    # Hide ALL 3 stack meshes during extreme macro dive (f=520..621); re-reveal StackCutaway cleanly at f=622!
    SA.keyframe_visibility(solid, [(_STK1 + 1, 519)], total_frames=_TF)
    SA.keyframe_visibility(entry, [(_IMP, _END)], total_frames=_TF); SA.keyframe_visibility(cut, [(_CUT0, _END)], total_frames=_TF)
    for fr in range(_CUT0, _CUT0 + 14, 2):
        w = max(0.005, 1.0 - C.smoothstep(float(_CUT0), float(_CUT0 + 12), float(fr)))
        _kf(fhalf, fr, location=Vector((0.0, -hw * (1.0 - w), 0.0)), scale=Vector((1.0, w, 1.0)))
    SA.set_fcurve_interp(fhalf, "BEZIER"); SA.keyframe_visibility(fhalf, [(_CUT0, _CUT0 + 12)], total_frames=_TF)
    sk_s, sk_c, sk_u = _sk_map(solid).get("RearBulge"), _sk_map(cut).get("RearBulge"), _sk_map(uncut)
    for fr in sorted(set([_CUT0, _IMP - 1, _IMP] + list(range(_IMP, 848, 4)) + list(range(848, 956, 2)) + [970, 985, 1080, _END])):
        ff = float(fr); bulge = float(C.dome_bulge_m(ff))
        bx_w = C.clamp(float(C.bullet_x(ff)), C.STACK_X0 + 0.0004, C.STACK_X1 + bulge - 0.0025) if ff >= float(_IMP) else (C.STACK_X0 + 0.0004)
        p_sc = C.lerp(0.48, 1.00, max(0.0, C.clamp((bx_w - C.STACK_X0) / max(1e-5, C.BULLET_REST_X - C.STACK_X0), 0.0, 1.0)) ** 0.72)
        plug_w = max(bx_w + 0.0018 + 0.0028 * p_sc, min(bx_w + 0.0022 + 0.0028 * p_sc, C.STACK_X1 + bulge - 0.0010))
        if sk_c: sk_c.value = (0.82 * bulge) / _DOME_PEAK; sk_c.keyframe_insert("value", frame=fr)
        if sk_s: sk_s.value = bulge / _DOME_PEAK; sk_s.keyframe_insert("value", frame=fr)
        if "Advance" in sk_u: sk_u["Advance"].value = (min(bx_w + 0.0050, C.STACK_X1 - 0.0006) - C.STACK_X0) / L; sk_u["Advance"].keyframe_insert("value", frame=fr)
        if "RearBulge" in sk_u: sk_u["RearBulge"].value = (0.82 * bulge) / _DOME_PEAK; sk_u["RearBulge"].keyframe_insert("value", frame=fr)
        _kf(cav, fr, scale=Vector((max(0.015, (min(bx_w + 0.0056, C.STACK_X1 + 0.0012) - C.STACK_X0) / L), 1.0, 1.0)))
        _kf(plug, fr, location=Vector((plug_w - _DX_STACK, 0.0, 0.0)), scale=Vector((p_sc, p_sc, p_sc)))
        _kf(wrap, fr, location=Vector((bx_w - _DX_STACK, 0.0, 0.0)))
    for o in (solid.data.shape_keys, cut.data.shape_keys, uncut.data.shape_keys, cav, plug, wrap): SA.set_fcurve_interp(o, "BEZIER")
    for o in (uncut, cav, plug, lip, wrap): SA.keyframe_visibility(o, [(_IMP, _END)], total_frames=_TF)
    names.extend([solid.name, entry.name, cut.name, fhalf.name, uncut.name, cav.name, plug.name, lip.name, wrap.name])
    for i, sh in enumerate(stack["catch_sheets"]):
        _clr(sh.data.shape_keys); xc_w, sk = C.STACK_X1 + 0.00025 + i * 0.00070, _sk_map(sh)["DomeBulge"]
        for fr in sorted(set([803, 804] + list(range(808, 906, 4)) + list(range(906, 956, 2)) + [970, 985, 1080, _END])):
            kick_p = max(0.0, float(C.stack_kick_x(float(fr))))
            b_i = min(float(C.dome_bulge_m(float(fr) - 0.85 * i)) * (1.0 + 0.03 * (i / 5.0)), max(0.0, C.REAR_BULGE_X_MAX - kick_p - xc_w))
            sk.value = b_i / _DOME_PEAK; sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(sh.data.shape_keys, "BEZIER"); SA.keyframe_visibility(sh, [(804, _END)], total_frames=_TF); names.append(sh.name)
    web = stack["catch_web"]; _clr(web); x_anc_w = C.STACK_X1 - 0.0105
    for fr in sorted(set(list(range(816, 906, 4)) + list(range(906, 956, 2)) + [970, 985, 1080, _END])):
        ff = float(fr); bulge, bx_w = float(C.dome_bulge_m(ff)), float(C.bullet_x(ff))
        tip_w = min(max(bx_w + 0.0022, C.STACK_X1 + 0.56 * bulge), C.STACK_X1 + bulge - 0.0006)
        syz = C.clamp(1.06 - 0.14 * (bulge / _DOME_PEAK), 0.88, 1.08); _kf(web, fr, scale=Vector((C.clamp((tip_w - x_anc_w) / 0.0105, 0.36, 2.50), syz, syz)))
    SA.set_fcurve_interp(web, "BEZIER"); SA.keyframe_visibility(web, [(816, _END)], total_frames=_TF); names.append(web.name)
    rng_b, rng_s, rng_d = random.Random(27612), random.Random(29630), random.Random(30941)
    for idx, sh in enumerate(stack["entry_backsplash"]):
        _clr(sh); f0, f1 = _IMP + (idx % 6) + (4 if idx >= 44 else 0), min(724, _IMP + 50 + (idx % 34))
        ang, r_sp, rad = (2.0 * math.pi * idx / 56.0) + rng_b.uniform(-0.16, 0.16), rng_b.uniform(0.004, 0.009), rng_b.uniform(0.06, 0.19)
        p0 = Vector((C.STACK_X0 + float(C.stack_kick_x(float(f0))) - rng_b.uniform(0.0008, 0.003), r_sp * math.cos(ang), r_sp * math.sin(ang)))
        _key_ballistic(sh, f0, f1, p0, Vector((-rng_b.uniform(0.09, 0.30), rad * math.cos(ang), rad * math.sin(ang))), Vector((rng_b.uniform(-15, 15), rng_b.uniform(-15, 15), rng_b.uniform(-15, 15))), 3.4, 0.18, 8)
        SA.set_fcurve_interp(sh, "BEZIER"); SA.keyframe_visibility(sh, [(f0, f1)], total_frames=_TF)
    for idx, sh in enumerate(stack["cutaway_spray"]):
        _clr(sh); f0 = int(round(C.lerp(646.0, 780.0, idx / 23.0))); f1, sgn = min(804, f0 + 24), (1.0 if idx % 2 == 0 else -1.0)
        p0 = Vector((C.clamp(float(C.bullet_x(float(f0))), C.STACK_X0 + 0.015, C.STACK_X1 - 0.014) - _DX_STACK - rng_s.uniform(0.001, 0.004), rng_s.uniform(-0.003, 0.002), sgn * rng_s.uniform(0.002, 0.005)))
        _key_ballistic(sh, f0, f1, p0, Vector((-rng_s.uniform(0.048, 0.138), -rng_s.uniform(0.018, 0.056), sgn * rng_s.uniform(0.014, 0.046))), Vector((rng_s.uniform(-20, 20), rng_s.uniform(-20, 20), rng_s.uniform(-20, 20))), 4.0, 0.10, 6)
        SA.set_fcurve_interp(sh, "BEZIER"); SA.keyframe_visibility(sh, [(f0, f1)], total_frames=_TF)
    dust_root = stack.get("catch_dust")
    if dust_root:
        _clr(dust_root); [(_kf(dust_root, fr, location=Vector((0.0, 0.0, _payoff_dz(float(fr)))))) for fr in [1, 950, *range(952, 976, 2), _END, _END + 1, _TF]]
        SA.set_fcurve_interp(dust_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(dust_root, "CONSTANT", frames=[_END])
    for idx, fl in enumerate(stack["catch_dust_flecks"]):
        _clr(fl); f0, f1 = _STOP + (idx % 4), min(972, _STOP + 30 + (idx % 16))
        ang, r_rim, rad = (2.0 * math.pi * idx / 24.0) + rng_d.uniform(-0.18, 0.18), rng_d.uniform(0.010, 0.024), rng_d.uniform(0.055, 0.145)
        x_rim = C.STACK_X1 + 0.0038 + float(C.stack_kick_x(float(f0))) + float(C.dome_bulge_m(float(f0))) * math.exp(-((r_rim / _DOME_R) ** 2))
        _key_ballistic(fl, f0, f1, Vector((x_rim, r_rim * math.cos(ang), r_rim * math.sin(ang))), Vector((rng_d.uniform(0.015, 0.068), rad * math.cos(ang), rad * math.sin(ang))), Vector((rng_d.uniform(-24, 24), rng_d.uniform(-24, 24), rng_d.uniform(-24, 24))), 5.2, 0.06, 5, fade=True)
        SA.set_fcurve_interp(fl, "BEZIER"); SA.keyframe_visibility(fl, [(f0, f1)], total_frames=_TF)
    return names

def build_v35_scene_props(scene: Any, col: Any, mats: dict[str, Any], local_root: Any) -> dict[str, Any]:
    """Build all V35 props reusing V27 sculpted geometry, full-frame 105mm fiber jungle & clean `v35_contract` f-curves."""
    gun = V27G.build_v27_gun_and_bullet(scene, col, mats, local_root)
    single = V27B.build_v27_single_bill_and_macro(scene, col, mats, local_root)
    stack = V27S.build_v27_stack_and_xray(scene, col, mats, local_root)
    fib_names, fib_bg = _rekey_macro_fibers(single, mats, col, local_root)
    rekeyed = [*_rekey_gun_and_vfx(gun), *_rekey_bullet(gun), *_rekey_single_bill(single), *fib_names, *_rekey_stack_and_catch(stack)]
    return {"gun_bullet": gun, "single_macro": single, "stack_xray": stack, "fiber_backdrop": fib_bg, "rekeyed_objects": rekeyed}
