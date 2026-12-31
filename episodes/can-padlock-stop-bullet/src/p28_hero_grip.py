"""p28_hero_grip.py — S3-28 Act-6 Lighting Rebalance, Tailored Cuffs, Natural Acting & Rigid Hand-Locked Padlock/Key IK (<= 335L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import bpy  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # noqa: E402
import studio_rig_ik as RIK  # noqa: E402
from studio_wave4_sets import _add_kelvin_light  # noqa: E402


def _kf_const_energy(lo: Any, pairs: list[tuple[int, float]]) -> None:
    if lo is None or lo.type != "LIGHT" or lo.data is None: return
    lo.data.animation_data_clear()
    for fr, en in pairs: lo.data.energy = float(en); lo.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))


def _clear_fcurves_range(id_block: Any, f_min: int, f_max: int, data_paths: tuple[str, ...] | None = None) -> None:
    import studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in V7HH._iter_fcs(ad.action, getattr(ad, "action_slot", None)):
        if data_paths is None or fc.data_path in data_paths:
            for kp in reversed(list(fc.keyframe_points)):
                if float(f_min) - 0.1 <= kp.co.x <= float(f_max) + 0.1: fc.keyframe_points.remove(kp)
            fc.update()


def hide_hero_during_firing_lane(scene: Any, hero: dict[str, Any], C: Any) -> int:
    scene.frame_set(1172); bpy.context.view_layer.update(); cnt = 0
    for ob in hero.get("objects") or ():
        if ob is None or ob.type not in ("MESH", "CURVES") or ob.hide_render: continue
        for fr, hid in ((1, True), (1116, True), (1117, False), (C.STACK_DROP_FRAME, False)):
            ob.hide_render = hid; ob.keyframe_insert("hide_render", frame=fr)
        SA.set_fcurve_interp(ob, "CONSTANT", data_paths=("hide_render",)); cnt += 1
    return cnt


def rebalance_act6_lighting_and_backdrop(scene: Any, env_col: Any, env: dict[str, Any], hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Cut Act-6 hero key ~50%, cut f=1245 flash ~61% (<=7W 2800K), boost BackdropWallWash 3.5x (~225W) + ched pool!"""
    tf = C.TOTAL_FRAMES
    for nm, (e15, e6) in {
        "L_W4_KeySoftbox": (115.0, 0.0), "L_W4_GlockKey": (45.0, 0.0), "L_W4_GlockRim": (18.0, 0.0),
        "L_W4_HeroBaseKey": (24.5, 0.0), "L_W4_CoolRim": (68.0, 14.0), "L_W4_WideFill": (14.0, 5.0),
    }.items():
        if (lo := bpy.data.objects.get(nm)) is not None: _kf_const_energy(lo, [(1, e15), (1116, e15), (1117, e6), (tf, e6)])

    if (hr := bpy.data.objects.get("L_W4_HeroHairRim")) is not None:
        hr.location = Vector((-0.34, -0.09, 2.26))
        hr.rotation_euler = (Vector(C.HERO_EYES_WORLD) - hr.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        _kf_const_energy(hr, [(1, 0.0), (1116, 0.0), (1117, 22.0), (tf, 22.0)])

    soft_key = _add_kelvin_light(env_col, "L_P28_HeroSoftKey", "AREA", (-1.34, -1.82, 2.18), (-0.25, -0.78, 1.54), energy=0.0, kelvin=3200.0, sx=1.25, sy=0.95, spread_deg=56.0, glossy=False, spec_fac=0.22, diff_fac=0.88)
    _kf_const_energy(soft_key, [(1, 0.0), (1116, 0.0), (1117, 16.5), (tf, 16.5)])

    if (hf := bpy.data.objects.get("L_V6_HeadshotFlash")) is not None and hf.data is not None:
        if hasattr(hf.data, "use_temperature"): hf.data.use_temperature, hf.data.temperature, hf.data.color = True, 2600.0, (1.0, 1.0, 1.0)
        else: hf.data.color = (1.0, 0.58, 0.20)
        hf.visible_glossy = hf.visible_camera = hf.visible_transmission = False
        if hasattr(hf.data, "specular_factor"): hf.data.specular_factor = 0.0
        hf.data.animation_data_clear()
        for fr_l, e_l in ((1, 0.0), (1244, 0.0), (1245, 2.0), (1246, 1.2), (1248, 0.4), (1250, 0.0), (tf, 0.0)):
            hf.data.energy = float(e_l); hf.data.keyframe_insert("energy", frame=fr_l)
        SA.set_fcurve_interp(hf.data, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(hf.data, "CONSTANT", frames=[1, 1244], data_paths=("energy",))
    if (hbr := bpy.data.objects.get("L_V6_HeadBulletRim")) is not None and hbr.data is not None:
        hbr.data.energy = 2.4
        if (hb_bul := bpy.data.objects.get("V6_Headshot_Bullet")) is not None and hasattr(hbr, "light_linking"):
            ll_hb = bpy.data.collections.get("LL_P28_HeadBulletOnly") or bpy.data.collections.new("LL_P28_HeadBulletOnly")
            if hb_bul.name not in ll_hb.objects: ll_hb.objects.link(hb_bul)
            hbr.light_linking.receiver_collection = ll_hb

    ll_bg = bpy.data.collections.get("LL_P28_BackdropOnly") or bpy.data.collections.new("LL_P28_BackdropOnly")
    for ob in [env.get(k) for k in ("warehouse_gate", "right_door_leaf", "hasp_strap", "walls", "bollard", "floor")] + list(env.get("chains") or ()):
        if ob is not None and ob.name not in ll_bg.objects: ll_bg.objects.link(ob)

    bg_wash = _add_kelvin_light(env_col, "L_P28_BackdropWallWash", "AREA", (-0.62, -0.58, 2.02), (-0.58, 0.06, 1.68), energy=0.0, kelvin=5200.0, sx=2.90, sy=1.85, spread_deg=114.0, glossy=False, spec_fac=0.0, diff_fac=1.0)
    if hasattr(bg_wash, "light_linking"): bg_wash.light_linking.receiver_collection = ll_bg
    _kf_const_energy(bg_wash, [(1, 0.0), (1116, 0.0), (1117, 225.0), (tf, 225.0)])

    ched_pool = _add_kelvin_light(env_col, "L_P28_ChedBackWallPool", "AREA", (-0.62, -0.32, 1.72), (-0.58, 0.06, 1.56), energy=0.0, kelvin=5600.0, sx=1.05, sy=0.85, spread_deg=76.0, glossy=False, spec_fac=0.0, diff_fac=1.0)
    if hasattr(ched_pool, "light_linking"): ched_pool.light_linking.receiver_collection = ll_bg
    _kf_const_energy(ched_pool, [(1, 0.0), (1241, 0.0), (1242, 240.0), (tf, 240.0)])

    ll_pk = bpy.data.collections.get("LL_P28_HeldLockOnly") or bpy.data.collections.new("LL_P28_HeldLockOnly")
    for nm in ("P28_BoronHeldBody", "P28_BoronHeldBody_Shackle", "P28_HeldImpactCrater", "P28_BrassKey"):
        if (ob := bpy.data.objects.get(nm)) is not None and ob.name not in ll_pk.objects: ll_pk.objects.link(ob)
    lock_rim = _add_kelvin_light(env_col, "L_P28_HeldLockSpec", "AREA", (0.28, -1.24, 1.78), C.PADLOCK_HELD_POS, energy=0.0, kelvin=4200.0, sx=0.40, sy=0.26, spread_deg=56.0, glossy=True, spec_fac=1.35, diff_fac=0.50)
    if hasattr(lock_rim, "light_linking"): lock_rim.light_linking.receiver_collection = ll_pk
    _kf_const_energy(lock_rim, [(1, 0.0), (1116, 0.0), (1117, 16.0), (tf, 16.0)])
    return {"hero_soft_key": soft_key, "backdrop_wash": bg_wash, "ched_pool": ched_pool, "held_lock_spec": lock_rim}


def polish_act6_ched_sightline_and_matte(scene: Any, hero: dict[str, Any], cam: Any, act6_lights: dict[str, Any], C: Any) -> dict[str, Any]:
    """Enforce ultra-matte ched bore (Rough=0.96, Spec=0.0) & align post-recoil settle + camera sightline through rear head/hair."""
    import studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    from studio_wave4_hero import _set_bone_q  # type: ignore[import-not-found]
    rig, tf, f_shot, f_imp = hero["rig"], C.TOTAL_FRAMES, C.EV["headshot_fire"], C.EV["headshot_fire"] + 3
    if (mat := bpy.data.materials.get("Mat_V7_HeadHole_InnerBore")) is not None and mat.use_nodes and mat.node_tree:
        if (bs := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            bs.inputs["Roughness"].default_value = 0.96
            for sk_n in ("Specular IOR Level", "Coat Weight", "Sheen Weight"):
                if sk_n in bs.inputs: bs.inputs[sk_n].default_value = 0.0
    for mat in bpy.data.materials:
        if not (mat and mat.use_nodes and mat.node_tree): continue
        if (zl := mat.node_tree.nodes.get("V7HH_ZLim")) is not None: zl.inputs[1].default_value = 0.28
        if any(t in mat.name.lower() for t in ("hair", "scalp")) and (rh := mat.node_tree.nodes.get("V7HH_RHole")) is not None:
            rh.inputs["To Max"].default_value = max(float(rh.inputs["To Max"].default_value), 0.0155)
    if rig is not None:
        bns = ("head", "neck01", "neck02", "spine02", "spine03", "spine04", "jaw")
        V7HH.clear_fcurves_from(rig, f_imp + 7, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in bns))
        scene.frame_set(f_imp + 5); bpy.context.view_layer.update()
        pq = {bn: rig.pose.bones[bn].rotation_quaternion.copy().normalized() for bn in bns if bn in rig.pose.bones}
        for fr in sorted(set(range(f_imp + 9, tf + 1, 6)) | {f_imp + 9, f_imp + 14, tf}):
            u, dt = C.smoothstep(float(f_imp + 7), float(f_imp + 17), float(fr)), (fr - f_imp) / float(C.FPS)
            hx, nx, sx = -13.0 * (1.0 - u) + (-1.8 + 0.45 * math.sin(dt * 10.5)) * u, -5.0 * (1.0 - u) + (-0.6 + 0.20 * math.sin(dt * 8.0)) * u, -3.4 * (1.0 - u) + (-0.5 + 0.18 * math.sin(dt * 4.5)) * u
            for bn, rx, ry, rz in (("head", hx, 0.25 * math.sin(dt * 7.5) * u, 0.25 * math.cos(dt * 6.0) * u), ("neck01", nx * 0.6, 0.0, 0.0), ("neck02", nx * 0.4, 0.0, 0.0), ("spine04", sx * 0.25, 0.0, 0.0), ("spine03", sx * 0.42, 0.0, 0.0), ("spine02", sx * 0.33, 0.0, 0.0), ("jaw", 9.6 - 0.6 * u + 0.45 * math.sin(dt * 11.0), 0.0, 0.0)):
                _set_bone_q(rig, bn, rx, ry, rz, fr, pq)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    ax, cam_ang, hit_ob = bpy.data.objects.get("V7_HeadHole_Axis"), 99.0, "NONE"
    if ax is not None and cam is not None:
        scene.frame_set(1260); bpy.context.view_layer.update()
        ax_m = ax.matrix_world; ax_dir = (ax_m.to_3x3() @ Vector((0, 0, 1))).normalized()
        p_mid = ax_m.translation.copy(); dist_c = max(0.76, (cam.matrix_world.translation - p_mid).length)
        tgt_cam_loc, tgt_look, use_q = p_mid - ax_dir * dist_c, p_mid - Vector((0.0, 0.0, 0.118)), (cam.rotation_mode == "QUATERNION")
        scene.frame_set(1253); bpy.context.view_layer.update()
        loc0, q0, lens0 = cam.location.copy(), (cam.rotation_quaternion.copy() if use_q else cam.rotation_euler.to_quaternion()), float(cam.data.lens)
        V7HH.clear_fcurves_from(cam, 1255, ("location", "rotation_quaternion", "rotation_euler"))
        V7HH.clear_fcurves_from(cam.data, 1255, ("lens", "dof.focus_distance", "dof.aperture_fstop"))
        prev_q, prev_e = q0.copy(), (cam.rotation_euler.copy() if not use_q else None)
        for fr in sorted(set(range(1255, tf + 1, 4)) | {1255, 1258, 1262, tf}):
            u, drift = C.smoothstep(1254.0, 1260.0, float(fr)), 0.014 * C.clamp01((fr - 1260.0) / float(max(1, tf - 1260)))
            loc = loc0.lerp(tgt_cam_loc + ax_dir * drift, u)
            q = q0.slerp((tgt_look - loc).normalized().to_track_quat("-Z", "Y"), u).normalized()
            if q.dot(prev_q) < 0.0: q = -q
            prev_q, cam.location = q.copy(), loc; cam.keyframe_insert("location", frame=fr)
            if use_q: cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
            else: prev_e = q.to_euler(cam.rotation_mode, prev_e); cam.rotation_euler = prev_e; cam.keyframe_insert("rotation_euler", frame=fr)
            cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = lens0 + (48.0 - lens0) * u, 5.6, max(0.25, (loc - p_mid).length)
            for dp in ("lens", "dof.focus_distance", "dof.aperture_fstop"): cam.data.keyframe_insert(dp, frame=fr)
        V7HH.set_const_fcurves(cam, ("location", "rotation_euler", "rotation_quaternion"), {f_shot - 1})
        V7HH.set_const_fcurves(cam.data, ("lens", "dof.focus_distance", "dof.aperture_fstop"), {f_shot - 1})
        if hasattr(scene.render, "motion_blur_position"): scene.render.motion_blur_position = "START"
        scene.frame_set(1265); bpy.context.view_layer.update()
        ax_d2, p_m2 = (ax.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(), ax.matrix_world.translation
        ray_d = (p_m2 - cam.matrix_world.translation).normalized(); cam_ang = math.degrees(ax_d2.angle(ray_d))
        hit, hloc, _, _, hob, _ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), ax.matrix_world @ Vector((0, 0, 0.13)), ray_d, distance=3.0)
        if hit and hob is not None:
            hit_ob = hob.name
            if (cp := act6_lights.get("ched_pool")) is not None:
                cp.location = hloc - ray_d * 0.34; cp.rotation_euler = (hloc - cp.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    return {"ched_ang_deg": round(cam_ang, 2), "ched_bg_hit": hit_ob}


def polish_act6_acting_and_cuffs(scene: Any, hero: dict[str, Any], C: Any) -> dict[str, float]:
    """Seal gaping wrist cuffs + lower EyeWide looking down at lock (f1117..1154) -> relaxed smug smirk (f1155..1241)."""
    rig, body, shirt, cuff_r_max = hero["rig"], hero["body"], hero.get("shirt"), 0.0
    _ss = lambda e0, e1, x: ((t := np.clip((x - float(e0)) / max(1e-8, float(e1 - e0)), 0.0, 1.0)) * t * (3.0 - 2.0 * t)).astype(np.float32)
    if shirt is not None and shirt.type == "MESH" and rig is not None:
        me = shirt.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b0, b1 = rig.data.bones.get(f"lowerarm02.{s}"), rig.data.bones.get(f"wrist.{s}")
            if not (b0 and b1): continue
            p0, p1 = np.array(b0.head_local, np.float32), np.array(b1.head_local, np.float32); ax_v = (p1 - p0) / max(1e-4, float(np.linalg.norm(p1 - p0)))
            d = co - p0; t_all = d @ ax_v; rv = d - t_all[:, None] * ax_v; rr = np.linalg.norm(rv, axis=1)
            cm = ((co[:, 0] * sgn) > 0.36) & (t_all > 0.058) & (t_all < 0.135) & (rr < 0.075)
            if np.any(cm):
                tm, rm, rvm = t_all[cm], rr[cm], rv[cm]; w_tp = _ss(0.062, 0.112, tm)
                r_tgt = np.where(tm > 0.110, np.minimum(rm * (1.0 - w_tp) + np.minimum(rm, np.float32(0.0276)) * w_tp, np.float32(0.0266)), rm * (1.0 - w_tp) + np.minimum(rm, np.float32(0.0276)) * w_tp)
                co[cm] = p0 + tm[:, None] * ax_v + rvm * (r_tgt / np.maximum(rm, np.float32(1e-6)))[:, None]
                cuff_r_max = max(cuff_r_max, float(np.max(r_tgt[tm > 0.100])) * 1000.0 if np.any(tm > 0.100) else 0.0)
        me.vertices.foreach_set("co", co.reshape(-1)); me.update()
        if body is not None and (vg := body.vertex_groups.get("W4_BodyShrink")) is not None:
            bme = body.data; nb = len(bme.vertices); bco = np.empty(nb * 3, np.float32); bme.vertices.foreach_get("co", bco); bco = bco.reshape(nb, 3)
            for s, sgn in (("L", 1.0), ("R", -1.0)):
                b0, b1 = rig.data.bones.get(f"lowerarm02.{s}"), rig.data.bones.get(f"wrist.{s}")
                if not (b0 and b1): continue
                p0, p1 = np.array(b0.head_local, np.float32), np.array(b1.head_local, np.float32); ax_v = (p1 - p0) / max(1e-4, float(np.linalg.norm(p1 - p0)))
                d = bco - p0; t_all = d @ ax_v; rr = np.linalg.norm(d - t_all[:, None] * ax_v, axis=1)
                for vi in np.flatnonzero(((bco[:, 0] * sgn) > 0.36) & (t_all > 0.072) & (t_all < 0.135) & (rr < 0.065)):
                    vg.add([int(vi)], float(max(0.0, 1.0 - (t_all[vi] - 0.072) / 0.030)) * 0.45, "REPLACE")
    if body is not None and body.data.shape_keys is not None:
        sk = body.data.shape_keys; _clear_fcurves_range(sk, 1117, 1241)
        for fr, mp in (
            (1117, {"FACS_EyeWide_L": 0.03, "FACS_EyeWide_R": 0.03, "FACS_Smirk_Cheeky": 0.38, "FACS_Smile_Big": 0.05, "FACS_BrowUp_Outer": 0.10}),
            (1152, {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_Smirk_Cheeky": 0.46, "FACS_Smile_Big": 0.07, "FACS_BrowUp_Outer": 0.14}),
            (1166, {"FACS_EyeWide_L": 0.07, "FACS_EyeWide_R": 0.07, "FACS_Smirk_Cheeky": 0.68, "FACS_Smile_Big": 0.14, "FACS_BrowUp_Outer": 0.22}),
            (1203, {"FACS_EyeWide_L": 0.07, "FACS_EyeWide_R": 0.07, "FACS_Smirk_Cheeky": 0.68, "FACS_Smile_Big": 0.14, "FACS_BrowUp_Outer": 0.22}),
            (1207, {"FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02, "FACS_Blink_Both": 0.92, "FACS_Smirk_Cheeky": 0.66, "FACS_Smile_Big": 0.12}),
            (1213, {"FACS_EyeWide_L": 0.07, "FACS_EyeWide_R": 0.07, "FACS_Smirk_Cheeky": 0.70, "FACS_Smile_Big": 0.14, "FACS_BrowUp_Outer": 0.22}),
            (1241, {"FACS_EyeWide_L": 0.07, "FACS_EyeWide_R": 0.07, "FACS_Smirk_Cheeky": 0.70, "FACS_Smile_Big": 0.14, "FACS_BrowUp_Outer": 0.22}),
        ):
            for kb in sk.key_blocks:
                if kb.name != "Basis": kb.value = float(mp.get(kb.name, 0.0)); kb.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(sk, "BEZIER", handle_type="AUTO_CLAMPED")
    if rig is not None:
        from studio_wave4_hero import _set_bone_q  # noqa: E402
        _clear_fcurves_range(rig, 1117, 1241, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in ("head", "orbicularis03.L", "orbicularis03.R")))
        pq: dict[str, Any] = {}
        for fr, h_xyz, lid in ((1117, (5.8, -0.6, 1.8), 4.6), (1148, (6.2, -0.4, 2.2), 4.8), (1154, (4.8, 0.2, 2.6), 3.6), (1166, (-1.0, 1.2, 3.6), 0.8), (1203, (-0.8, 1.4, 3.8), 0.8), (1207, (-0.6, 1.4, 3.8), 13.8), (1213, (-1.0, 1.2, 3.6), 0.8), (1241, (-0.8, 1.4, 3.8), 0.8)):
            _set_bone_q(rig, "head", h_xyz[0], h_xyz[1], h_xyz[2], fr, pq)
            _set_bone_q(rig, "orbicularis03.L", lid, 0.0, 0.0, fr, pq); _set_bone_q(rig, "orbicularis03.R", lid, 0.0, 0.0, fr, pq)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    return {"cuff_r_max_mm": round(cuff_r_max, 1)}


def _set_finger_euler(rig: Any, side: str, curls: tuple[float, float, float, float], thumb_xyz: tuple[tuple[float, float, float], ...], splays: tuple[float, float, float, float], fr: int) -> None:
    sgn = 1.0 if side == "L" else -1.0
    for slot, f_idx in enumerate((2, 3, 4, 5)):
        base, sp = curls[slot], splays[slot] * sgn
        for seg, mult in ((1, 0.85), (2, 1.15), (3, 0.78)):
            if (pb := rig.pose.bones.get(f"finger{f_idx}-{seg}.{side}")) is not None:
                pb.rotation_mode = "XYZ"; pb.rotation_euler = Euler((math.radians(base * mult), 0.0, math.radians(sp if seg == 1 else 0.0)), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=fr)
    for seg_i, (rx, ry, rz) in enumerate(thumb_xyz, start=1):
        if (pb := rig.pose.bones.get(f"finger1-{seg_i}.{side}")) is not None:
            pb.rotation_mode = "XYZ"; pb.rotation_euler = Euler((math.radians(rx), math.radians(ry * sgn), math.radians(rz * sgn)), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=fr)


def _orient_forearm_and_wrist(rig: Any, side: str, target_fdir_w: Vector, target_thumb_up_w: Vector, twist_extra_deg: float, pq: dict[str, Any], fr: int) -> None:
    pb_fa, pb_wr = rig.pose.bones.get(f"lowerarm02.{side}"), rig.pose.bones.get(f"wrist.{side}")
    if pb_fa is None or pb_wr is None: return
    RIK._set_pb_quat(pb_fa, Matrix.Identity(3).to_quaternion(), pq, fr); RIK._set_pb_quat(pb_wr, Matrix.Identity(3).to_quaternion(), pq, fr)
    bpy.context.view_layer.update()
    m1, m2, m4 = rig.pose.bones.get(f"metacarpal1.{side}"), rig.pose.bones.get(f"metacarpal2.{side}"), rig.pose.bones.get(f"metacarpal4.{side}")
    w_h = rig.matrix_world @ pb_wr.head; cur_f = ((rig.matrix_world @ (m2.tail if m2 else pb_wr.tail)) - w_h).normalized()
    cur_u = (((rig.matrix_world @ m1.tail) - (rig.matrix_world @ m4.tail)) - cur_f * ((rig.matrix_world @ m1.tail) - (rig.matrix_world @ m4.tail)).dot(cur_f)).normalized() if (m1 and m4) else Vector((0.0, 0.0, 1.0))
    cur_p = (cur_f.cross(cur_u) if side == "L" else cur_u.cross(cur_f)).normalized(); cur_u = (cur_p.cross(cur_f) if side == "L" else cur_f.cross(cur_p)).normalized()
    tgt_f = target_fdir_w.normalized(); tgt_u = target_thumb_up_w - tgt_f * target_thumb_up_w.dot(tgt_f)
    tgt_u = tgt_u.normalized() if tgt_u.length > 1e-5 else Vector((0.0, 0.0, 1.0))
    tgt_p = (tgt_f.cross(tgt_u) if side == "L" else tgt_u.cross(tgt_f)).normalized(); tgt_u = (tgt_p.cross(tgt_f) if side == "L" else tgt_f.cross(tgt_p)).normalized()
    r_delta_w = Matrix((tgt_u, tgt_f, tgt_p)).transposed() @ Matrix((cur_u, cur_f, cur_p)).transposed().transposed()
    if abs(twist_extra_deg) > 1e-4: r_delta_w = Matrix.Rotation(math.radians(twist_extra_deg), 3, tgt_f) @ r_delta_w
    m_wr_w = (rig.matrix_world @ pb_wr.matrix).to_3x3()
    e_yxz = (m_wr_w.inverted() @ r_delta_w @ m_wr_w).to_quaternion().normalized().to_euler("YXZ")
    RIK._set_pb_quat(pb_fa, Euler((0.0, float(e_yxz.y) * 0.62, 0.0), "XYZ").to_quaternion().normalized(), pq, fr); bpy.context.view_layer.update()
    m_wr2 = (rig.matrix_world @ pb_wr.matrix).to_3x3(); er = (m_wr2.inverted() @ r_delta_w @ m_wr_w).to_quaternion().normalized().to_euler("YXZ")
    cl = lambda v, lo, hi: max(lo, min(hi, v))
    RIK._set_pb_quat(pb_wr, Euler((cl(er.x, math.radians(-42.0), math.radians(42.0)), cl(er.y, math.radians(-38.0), math.radians(38.0)), cl(er.z, math.radians(-24.0), math.radians(24.0))), "YXZ").to_quaternion().normalized(), pq, fr)
    bpy.context.view_layer.update()


def solve_act6_padlock_and_key_grips(scene: Any, rig: Any, props: dict[str, Any], C: Any) -> dict[str, Any]:
    """Zero-penetration left wrap (thumb out of shroud!) + RIGID wrist.L bone-parenting + offset right key-face pinch (0 poke-through!)."""
    held_root, key_ob = props["boron_held_root"], props["boron_held_key"]
    bw, bd, bh = C.BORON_DIMS; hx, hy, hz = 0.5 * bw, 0.5 * bd, 0.5 * bh
    idx_pinch_local = Vector((-0.004, -0.0074, -hz - 0.0360 * 1.35))
    act6_kfs = sorted({1117, 1132, 1146, 1152, 1158, 1164, 1168, 1172, 1180, 1192, 1212, 1236, 1240, 1242, 1244, 1246, 1248, 1250, 1254, 1260, 1272, 1292, C.TOTAL_FRAMES})
    base_p, base_r = Vector(C.PADLOCK_HELD_POS), tuple(math.radians(a) for a in C.PADLOCK_HELD_ROT_DEG)
    def _target_mw(fr: int) -> Matrix:
        t, pop_w = (fr - 1117) / float(C.FPS), C.smoothstep(1172.0, 1192.0, float(fr))
        loc = base_p + Vector((0.0, -0.006 * pop_w, 0.0030 * math.sin(math.tau * 0.28 * t) + 0.007 * pop_w))
        return Matrix.Translation(loc) @ Euler((base_r[0] - math.radians(3.0 * pop_w), base_r[1], base_r[2] + math.radians(3.5 * pop_w)), "XYZ").to_matrix().to_4x4()
    import studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    V7HH.clear_fcurves_from(rig, 1116, tuple(f'pose.bones["{b}.{s}"].rotation_quaternion' for s in ("L", "R") for b in ("upperarm01", "lowerarm01", "lowerarm02", "wrist")))
    saved_h = [(o, o.hide_viewport) for o in bpy.data.objects if o.type in ("MESH", "CURVES", "VOLUME") and o != key_ob and not o.hide_viewport]
    for o, _ in saved_h: o.hide_viewport = True
    try:
        pq: dict[str, Any] = {}
        for fr in act6_kfs:
            scene.frame_set(fr); bpy.context.view_layer.update()
            mw_l = _target_mw(fr); rot_l = mw_l.to_3x3()
            _set_finger_euler(rig, "L", curls=(44.0, 48.0, 52.0, 56.0), thumb_xyz=((30.0, 22.0, -24.0), (20.0, 8.0, -6.0), (12.0, 0.0, 0.0)), splays=(0.8, 0.0, -0.6, -1.2), fr=fr)
            l_palm_tgt, l_pole = mw_l @ Vector((hx + 0.036, hy + 0.016, -0.034)), rig.matrix_world @ Vector((0.36, 0.14, 1.06))
            l_fdir, l_th_up = (rot_l @ Vector((-0.92, 0.16, -0.26))).normalized(), (rot_l @ Vector((0.02, 0.10, 0.99))).normalized()
            l_wr_tgt = l_palm_tgt - l_fdir * 0.052 + Vector((0.008, 0.008, -0.012))
            for _ in range(3):
                RIK.solve_two_bone_ik_world(rig, "upperarm01.L", "lowerarm01.L", "wrist.L", l_wr_tgt, l_pole, ("lowerarm02.L",), pq, fr)
                _orient_forearm_and_wrist(rig, "L", l_fdir, l_th_up, 0.0, pq, fr)
                m2_l, wr_l = rig.pose.bones.get("metacarpal2.L"), rig.pose.bones["wrist.L"]
                palm_cur = rig.matrix_world @ (0.5 * (m2_l.head + m2_l.tail)) if m2_l else (rig.matrix_world @ wr_l.tail)
                l_wr_tgt = (rig.matrix_world @ wr_l.head) + (l_palm_tgt - palm_cur)
        scene.frame_set(1170); bpy.context.view_layer.update()
        held_root.animation_data_clear(); pb_wl = rig.pose.bones["wrist.L"]
        held_root.parent, held_root.parent_type, held_root.parent_bone = rig, "BONE", "wrist.L"
        held_root.matrix_parent_inverse = (rig.matrix_world @ pb_wl.matrix @ Matrix.Translation((0.0, pb_wl.length, 0.0))).inverted() @ _target_mw(1170)
        held_root.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
        for fr in act6_kfs:
            scene.frame_set(fr); bpy.context.view_layer.update()
            mw_l = held_root.matrix_world; rot_l = mw_l.to_3x3(); kt = C.smoothstep(1146.0, 1168.0, float(fr))
            w_kclr = C.smoothstep(1236.0, 1242.0, float(fr))
            _set_finger_euler(rig, "R", curls=(28.0 + 4.0 * w_kclr, 78.0, 84.0, 88.0), thumb_xyz=((24.0, -14.0, -22.0), (18.0, 0.0, 0.0), (14.0, 0.0, 0.0)), splays=(-1.0, -2.0, -2.5, -3.0), fr=fr)
            idx_tgt_loc = idx_pinch_local + Vector((-0.0020, -0.0075, -0.0115)) * w_kclr
            p_idx_w, r_pole = key_ob.matrix_world @ idx_tgt_loc, rig.matrix_world @ Vector((-0.38, 0.12, 1.04))
            r_fdir, r_th_up = (rot_l @ Vector((0.86, -0.26, 0.44))).normalized(), (rot_l @ Vector((-0.24, -0.28, 0.93))).normalized()
            r_wr_tgt = p_idx_w - r_fdir * 0.098 + Vector((-0.014, -0.008, -0.022))
            for _ in range(4):
                RIK.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", r_wr_tgt, r_pole, ("lowerarm02.R",), pq, fr)
                _orient_forearm_and_wrist(rig, "R", r_fdir, r_th_up, -35.0 + 90.0 * kt, pq, fr)
                r_wr_tgt = (rig.matrix_world @ rig.pose.bones["wrist.R"].head) + (p_idx_w - (rig.matrix_world @ rig.pose.bones["finger2-3.R"].tail))
    finally:
        for o, hv in saved_h: o.hide_viewport = hv
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=[1116])
    return probe_p28_grip_and_lighting(scene, rig, props, C)


def _box_sdf_mm(p: Vector, c: Vector, h: Vector) -> float:
    dx, dy, dz = abs(p.x - c.x) - h.x, abs(p.y - c.y) - h.y, abs(p.z - c.z) - h.z
    return (max(dx, dy, dz) if max(dx, dy, dz) <= 0.0 else Vector((max(0.0, dx), max(0.0, dy), max(0.0, dz))).length) * 1000.0


def probe_p28_grip_and_lighting(scene: Any, rig: Any, props: dict[str, Any], C: Any) -> dict[str, Any]:
    held_root, key_ob, shk_ob = props["boron_held_root"], props["boron_held_key"], props["boron_held_shackle"]
    bw, bd, bh = C.BORON_DIMS; hx, hy, hz = 0.5 * bw, 0.5 * bd, 0.5 * bh
    boxes = ((Vector((0.0, 0.0, 0.0)), Vector((hx, hy, hz))), (Vector((-0.0282, 0.0, hz + 0.0055)), Vector((0.0042, hy - 0.0016, 0.0055))), (Vector((+0.0282, 0.0, hz + 0.0055)), Vector((0.0042, hy - 0.0016, 0.0055))))
    min_l_clr, max_l_z, worst_bn = 999.0, -999.0, ""
    for fr in (1170, 1246, 1260):
        scene.frame_set(fr); bpy.context.view_layer.update(); inv_l = held_root.matrix_world.inverted()
        for fi in (1, 2, 3, 4, 5):
            for seg in (1, 2, 3):
                if (pb := rig.pose.bones.get(f"finger{fi}-{seg}.L")) is None: continue
                pl = inv_l @ (rig.matrix_world @ pb.tail)
                d_mm = min(_box_sdf_mm(pl, c, h) for c, h in boxes)
                if d_mm < min_l_clr: min_l_clr, worst_bn = d_mm, f"f{fi}-{seg}@{fr}"
                max_l_z = max(max_l_z, pl.z * 1000.0)
    scene.frame_set(1246); bpy.context.view_layer.update()
    i_loc = key_ob.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones["finger2-3.R"].tail)
    scene.frame_set(1245); bpy.context.view_layer.update()
    f1245 = float(bpy.data.objects["L_V6_HeadshotFlash"].data.energy) if "L_V6_HeadshotFlash" in bpy.data.objects else 0.0
    scene.frame_set(1314); bpy.context.view_layer.update()
    return {"min_l_clr_mm": round(min_l_clr, 2), "max_l_z_mm": round(max_l_z, 1), "worst_l": worst_bn, "r_idx_y_mm": round(i_loc.y * 1000.0, 2), "key_deg": round(math.degrees(key_ob.rotation_euler.z), 1), "shk_lift_mm": round(float(shk_ob.location.z) * 1000.0, 1), "flash_1245_w": round(f1245, 2)}
