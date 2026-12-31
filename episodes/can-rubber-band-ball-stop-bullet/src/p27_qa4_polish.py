"""p27_qa4_polish.py — S3-27 Final qa4 Polish: Zero Cut Smear, Crown Headroom, Deep Navy Shirt, Flush Palm & Probes (<= 290L)."""
from __future__ import annotations

import math
from typing import Any

import bpy, numpy as np  # type: ignore[import-not-found]
from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import studio_animation as SA  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402


def polish_bullet_cam_crown(scene: Any, cam: Any, C_mod: Any) -> None:
    """Raise Bullet-Cam pitch (+4.8deg), widen lens (-4.0mm) & extend f=50..84 chase (zero bullet-over-ball overlap!)."""
    windows = ((16, 26, C_mod.BEATS["1A_GLOCK_WHIP"][1]), (531, 538, C_mod.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    samples: list[tuple[int, Vector, Any, float, float | None]] = []
    for wi, (f0, f_full, f1) in enumerate(windows):
        for fr in range(f0, f1 + 1):
            w = SA.smoothstep(float(f0), float(f_full), float(fr))
            scene.frame_set(fr); bpy.context.view_layer.update()
            loc_new, q0, lens_new = cam.location.copy(), cam.rotation_quaternion.copy(), max(22.0, float(cam.data.lens) - 4.0 * w)
            foc_new: float | None = None
            if wi == 0 and fr >= 50:
                wc, bp = SA.smoothstep(50.0, float(f1), float(fr)), Vector(C_mod.bullet_pos_at(float(fr)))
                loc_new.y = SA.lerp(loc_new.y, bp.y - 0.185, wc)
                loc_new.x = SA.lerp(loc_new.x, 0.062, wc)
                db = max(0.08, bp.y - loc_new.y)
                th = math.atan2(loc_new.x, db) - math.atan(0.22 * 10.125 / lens_new)
                lt = max(0.24, db + 0.14)
                tgt_c = Vector((loc_new.x - math.sin(th) * lt, loc_new.y + math.cos(th) * lt, loc_new.z - 0.012))
                q_c = (tgt_c - loc_new).normalized().to_track_quat("-Z", "Y")
                q0 = q0.slerp(-q_c if q0.dot(q_c) < 0.0 else q_c, wc)
                foc_new = max(0.04, (bp - loc_new).length)
            q_up = (q0 @ Euler((math.radians(4.8 * w), 0.0, 0.0), "XYZ").to_quaternion()).normalized()
            samples.append((fr, loc_new, q_up, lens_new, foc_new))
    prev_q, prev_fr = None, None
    for fr, loc_n, q_new, ln, foc_n in samples:
        if prev_fr is not None and fr > prev_fr + 2:
            prev_q = None
        if prev_q is not None and q_new.dot(prev_q) < 0.0:
            q_new = -q_new
        prev_q, prev_fr = q_new.copy(), fr
        cam.location, cam.rotation_quaternion = loc_n, q_new
        cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr)
        cam.data.lens = ln; cam.data.keyframe_insert("lens", frame=fr)
        if foc_n is not None:
            cam.data.dof.focus_distance = foc_n; cam.data.keyframe_insert("dof.focus_distance", frame=fr)


def apply_deep_charcoal_navy_shirt(shirt: Any) -> None:
    """Override washed sage-grey shirt shader to true deep charcoal-navy linear albedo (0.014, 0.022, 0.038)."""
    if shirt is None or not getattr(shirt, "data", None) or not shirt.data.materials:
        return
    smat = shirt.data.materials[0]
    if smat is None or not smat.use_nodes or not smat.node_tree:
        return
    for nd in smat.node_tree.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
            if nd.inputs[0].is_linked and nd.inputs[0].links[0].from_node.type == "MAP_RANGE" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                nd.inputs[6].default_value = (0.008, 0.013, 0.023, 1.0)
                nd.inputs[7].default_value = (0.018, 0.028, 0.048, 1.0)
            elif nd.inputs[0].is_linked and nd.inputs[0].links[0].from_socket.name == "Backfacing":
                nd.inputs[7].default_value = (0.018, 0.026, 0.042, 1.0)
            elif nd.name == "V5_Cloth_SheenTint":
                nd.inputs[6].default_value = (0.075, 0.110, 0.175, 1.0)
        elif nd.type == "HUE_SAT" and nd.inputs["Color"].is_linked:
            nd.inputs["Saturation"].default_value, nd.inputs["Value"].default_value = 1.06, 0.90
        elif nd.type == "BSDF_PRINCIPLED":
            for k, v in (("Sheen Weight", 0.22), ("Sheen Roughness", 0.62), ("Specular IOR Level", 0.05), ("Diffuse Roughness", 0.86)):
                if k in nd.inputs and not nd.inputs[k].is_linked:
                    nd.inputs[k].default_value = v


def snug_right_wrist_cuff(shirt: Any, body: Any, rig: Any) -> None:
    """Elliptically snug right shirt cuff around wrist skin (+3.4mm clearance -> kills dark wrist-cuff void!)."""
    if shirt is None or body is None or rig is None or shirt.get("_p27_cuff_snugged"):
        return
    b0, b1 = rig.data.bones.get("lowerarm02.R"), rig.data.bones.get("wrist.R")
    if b0 is None or b1 is None:
        return
    p0, p1 = np.array(b0.head_local, np.float32), np.array(b1.head_local, np.float32)
    ax = (p1 - p0) / max(1e-5, float(np.linalg.norm(p1 - p0)))
    u_ref = np.array((0.0, 0.0, 1.0), np.float32)
    b1v = np.cross(ax, u_ref); b1v /= max(1e-5, float(np.linalg.norm(b1v)))
    b2v = np.cross(ax, b1v)

    # Measure true elliptical wrist skin radius in 36 angular bins around forearm axis
    nb_v = len(body.data.vertices)
    bco = np.empty(nb_v * 3, np.float32); body.data.vertices.foreach_get("co", bco); bco = bco.reshape(nb_v, 3)
    bd = bco - p0; bt = bd @ ax; brv = bd - bt[:, None] * ax; br = np.linalg.norm(brv, axis=1)
    bm_m = (bco[:, 0] < -0.35) & (bt >= 0.088) & (bt <= 0.124) & (br < 0.055)
    n_bins = 36
    r_skin_bin = np.full(n_bins, 0.024, dtype=np.float32)
    if np.any(bm_m):
        ang_b = np.arctan2(brv[bm_m] @ b2v, brv[bm_m] @ b1v)
        bi = np.clip(((ang_b + math.pi) / math.tau * n_bins).astype(np.int32), 0, n_bins - 1)
        for k in range(n_bins):
            sub = br[bm_m][bi == k]
            if len(sub):
                r_skin_bin[k] = float(np.percentile(sub, 95))
    # Smooth circular bins slightly
    r_skin_bin = 0.25 * np.roll(r_skin_bin, -1) + 0.50 * r_skin_bin + 0.25 * np.roll(r_skin_bin, 1)

    ns_v = len(shirt.data.vertices)
    sco = np.empty(ns_v * 3, np.float32); shirt.data.vertices.foreach_get("co", sco); sco = sco.reshape(ns_v, 3)
    sd = sco - p0; st = sd @ ax; srv = sd - st[:, None] * ax; sr = np.linalg.norm(srv, axis=1)
    sm_m = (sco[:, 0] < -0.35) & (st >= 0.068) & (st <= 0.132) & (sr < 0.075)
    if np.any(sm_m):
        ang_s = np.arctan2(srv[sm_m] @ b2v, srv[sm_m] @ b1v)
        si = np.clip(((ang_s + math.pi) / math.tau * n_bins).astype(np.int32), 0, n_bins - 1)
        w_t = np.clip((st[sm_m] - 0.068) / 0.044, 0.0, 1.0)
        w_t = w_t * w_t * (3.0 - 2.0 * w_t)
        r_des = np.maximum(r_skin_bin[si] + 0.0036, 0.0235)
        r_new = sr[sm_m] * (1.0 - w_t) + np.minimum(sr[sm_m], r_des) * w_t
        sco[sm_m] = p0 + st[sm_m, None] * ax + srv[sm_m] * (r_new / np.maximum(sr[sm_m], 1e-6))[:, None]
        shirt.data.vertices.foreach_set("co", sco.reshape(-1)); shirt.data.update()
    shirt["_p27_cuff_snugged"] = True


def _set_world_q(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any], loc_tw_y: float = 0.0) -> None:
    if bn not in rig.pose.bones or bn not in rig.data.bones:
        return
    pb, mr = rig.pose.bones[bn], rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion()
    if abs(loc_tw_y) > 1e-5:
        q = q @ Euler((0.0, math.radians(loc_tw_y), 0.0), "XYZ").to_quaternion()
    q.normalize()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def _set_local_q(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any]) -> None:
    if bn not in rig.pose.bones:
        return
    pb = rig.pose.bones[bn]
    q = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def animate_hero_shift_and_flush_palm(rig: Any, C_mod: Any) -> None:
    """Nudge actor +0.10m right in 1B (0 sleeve sliver), place at Y=0.54 in Act 6 & drape flat palm/fingers flush on dome."""
    f_1b0, f_1b1 = C_mod.BEATS["1B_SMALL_BALL_SPLIT"]
    f_cut, tf = C_mod.BEATS["5_CORE_DEAD_STOP"][1], C_mod.TOTAL_FRAMES
    V7HH.clear_fcurves_from(rig, 1, ("location",))
    for fr, loc in (
        (1, C_mod.HERO_ROOT_POS_ACT1), (f_1b0 - 1, C_mod.HERO_ROOT_POS_ACT1),
        (f_1b0, C_mod.HERO_ROOT_POS_1B), (f_1b1, C_mod.HERO_ROOT_POS_1B),
        (f_1b1 + 1, C_mod.HERO_ROOT_POS_ACT1), (f_cut, C_mod.HERO_ROOT_POS_ACT1),
        (f_cut + 1, C_mod.HERO_ROOT_POS), (tf, C_mod.HERO_ROOT_POS),
    ):
        rig.location = Vector(loc); rig.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(rig, "CONSTANT", data_paths=("location",))

    # Calibrated Act-6 right arm + 50/50 local-Y forearm pronation + flat palm + draped fingers on curved R=150mm dome!
    r_bones = (
        "upperarm01.R", "lowerarm01.R", "lowerarm02.R", "wrist.R",
        "finger1-1.R", "finger1-2.R", "finger1-3.R",
        "finger2-1.R", "finger2-2.R", "finger2-3.R",
        "finger3-1.R", "finger3-2.R", "finger3-3.R",
        "finger4-1.R", "finger4-2.R", "finger4-3.R",
        "finger5-1.R", "finger5-2.R", "finger5-3.R",
    )
    V7HH.clear_fcurves_from(rig, f_cut + 1, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in r_bones))
    pq: dict[str, Any] = {}
    # Seed relaxed f=1..1056 on finger bones so Act 6 blends smoothly from relaxed
    for bn in r_bones[4:]:
        _set_local_q(rig, bn, 0.0, 0.0, 0.0, 1, pq); _set_local_q(rig, bn, 0.0, 0.0, 0.0, f_cut, pq)
    f_hs = int(C_mod.EV["headshot_fire"])
    kfs = sorted(set(range(f_cut + 1, f_hs + 18, 2)) | set(range(f_hs + 20, tf + 1, 6)) | {f_cut + 1, 1080, 1095, 1112, 1126, 1160, f_hs - 1, f_hs, f_hs + 1, f_hs + 3, f_hs + 4, f_hs + 8, tf})
    f_drape = {
        2: (-16.0, 14.5, 12.0, -4.0), 3: (-7.5, 15.0, 12.5, 0.0),
        4: (-1.5, 14.0, 11.5, 4.0), 5: (-1.5, 12.5, 10.5, 7.0),
    }
    for fr in kfs:
        t = (fr - 1) / float(C_mod.FPS)
        br = 0.55 * math.sin(math.tau * 0.28 * t)
        rec = SA.smoothstep(float(f_hs + 3), float(f_hs + 16), float(fr))
        hold = SA.smoothstep(float(f_cut + 1), 1078.0, float(fr)) * (1.0 - 0.16 * rec)
        pat = C_mod.pat_press_at(float(fr))
        lift = hold * (1.0 - pat)
        shk = SA.smoothstep(float(f_hs + 3), float(f_hs + 10), float(fr))
        br_r = br * (1.0 - 0.85 * hold)
        _set_world_q(rig, "upperarm01.R", 5.0 - 64.15 * hold - 1.6 * lift - 9.5 * rec + 0.6 * br_r, -32.0 - 3.5 * hold + 4.0 * rec - 1.0 * br_r, -5.6 + 40.1 * hold - 18.0 * rec, fr, pq)
        _set_world_q(rig, "lowerarm01.R", 31.5 - 17.0 * hold - 1.0 * lift + 22.0 * rec, -5.0 * hold, -4.4 + 39.4 * hold - 14.0 * rec, fr, pq, loc_tw_y=-34.5 * hold)
        _set_local_q(rig, "lowerarm02.R", 0.0, -45.5 * hold, 0.0, fr, pq)
        _set_local_q(rig, "wrist.R", 7.2 * hold - 2.2 * lift - 10.0 * rec, 0.0, -4.0 * hold, fr, pq)
        for fi, (c1, c2, c3, sp) in f_drape.items():
            _set_local_q(rig, f"finger{fi}-1.R", c1 * hold + 12.0 * rec, 0.0, sp * hold, fr, pq)
            _set_local_q(rig, f"finger{fi}-2.R", c2 * hold + 14.0 * rec, 0.0, 0.0, fr, pq)
            _set_local_q(rig, f"finger{fi}-3.R", c3 * hold + 10.0 * rec, 0.0, 0.0, fr, pq)
        _set_local_q(rig, "finger1-1.R", -24.0 * hold + 6.0 * rec, -15.0 * hold, -26.5 * hold, fr, pq)
        _set_local_q(rig, "finger1-2.R", -13.5 * hold, 0.0, 0.0, fr, pq)
        _set_local_q(rig, "finger1-3.R", -7.0 * hold, 0.0, 0.0, fr, pq)
    SA.set_fcurve_interp(rig, "BEZIER", frames=list(range(f_cut + 1, tf + 1)), handle_type="AUTO_CLAMPED")


def tune_studio_and_act6_lights(env: dict[str, Any], cav_lights: dict[str, Any], gun: dict[str, Any], hero: dict[str, Any], C_mod: Any) -> None:
    """Protect Acts 1-5 lighting, balance Act-6 frontal keys (-35% vs QA5), kill glossy glare & light-link hair rim."""
    f0, f1, tf = C_mod.BEATS["4B_SOLID_CUTAWAY_SNAP"][0], C_mod.BEATS["5_CORE_DEAD_STOP"][1], C_mod.TOTAL_FRAMES
    lights = env.get("lights") or {}
    # Cutaway raking dip (f0..f1) + Act-6 balanced frontal key/fill (-35% vs QA5 for zero blown face/hand at f=1193..1200)
    for k, m_cut, m_act6 in (
        ("rim", 0.14, 0.72), ("fill", 0.18, 0.45), ("key", 0.52, 0.42),
        ("hero_base_key", 0.12, 0.42), ("side_wall_wash", 1.00, 0.62),
    ):
        lo = lights.get(k)
        if lo is None or lo.data is None:
            continue
        e0 = float(lo.data.energy)
        V7HH.clear_fcurves_from(lo.data, 1, ("energy",))
        for fr, ev in ((1, e0), (f0 - 1, e0), (f0, e0 * m_cut), (f1, e0 * m_cut), (f1 + 1, e0 * m_act6), (tf, e0 * m_act6)):
            lo.data.energy = ev; lo.data.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))
    # Disable glossy/specular reflection on ALL wide studio/frontal lights (zero cornea pupil wash or desk glare!)
    for k in ("key", "hero_base_key", "fill", "rim", "side_wall_wash", "back_wall_wash", "hero_back_glow"):
        if (lo := lights.get(k)) is not None and lo.data is not None:
            lo.visible_glossy = False
            if hasattr(lo.data, "specular_factor"):
                lo.data.specular_factor = 0.0
    # Mute off-screen Glock lights during Act 6 (f=1057..1266)
    for k in ("glock_key", "glock_rim"):
        if (lo := gun.get(k)) is not None and lo.data is not None:
            e0 = float(lo.data.energy)
            for fr, ev in ((1, e0), (f1, e0), (f1 + 1, 0.0), (tf, 0.0)):
                lo.data.energy = ev; lo.data.keyframe_insert("energy", frame=fr)
            SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))
    # Light-link HeroHairRim strictly to hero meshes (keeps crisp blonde hair rim, ZERO specular patch on desk!)
    if (hr := hero.get("hair_rim")) is not None and hasattr(hr, "light_linking"):
        ll_h = bpy.data.collections.get("LL_P27_HeroHairOnly") or bpy.data.collections.new("LL_P27_HeroHairOnly")
        for ob in (hero.get("hair"), hero.get("babyhair"), hero.get("body"), hero.get("shirt")):
            if ob is not None and ob.name not in ll_h.objects:
                ll_h.objects.link(ob)
        hr.light_linking.receiver_collection = ll_h
    # Macro raking cavity lights strictly f0..f1
    ctr = Vector(C_mod.P_GIANT)
    for k, off, en, spr in (("key", Vector((0.17, -0.34, 0.25)), 2.1, 66.0), ("rim", Vector((0.15, 0.30, 0.15)), 1.8, 58.0)):
        if (lo := cav_lights.get(k)) is not None and lo.data is not None:
            lo.location = ctr + off
            lo.rotation_euler = (ctr - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            if hasattr(lo.data, "spread"):
                lo.data.spread = math.radians(spr)
            for fr, ev in ((1, 0.0), (f0 - 1, 0.0), (f0, en), (f1, en), (f1 + 1, 0.0), (tf, 0.0)):
                lo.data.energy = ev; lo.data.keyframe_insert("energy", frame=fr)
            SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))


def lock_all_hard_cuts_zero_smear(scene: Any, cam: Any, rig: Any, gun: dict[str, Any], C_mod: Any) -> None:
    """Enforce START shutter & CONSTANT on ALL hard-cut frames across camera, rig & bullet (ZERO cut smear!)."""
    cuts = set(int(c) for c in C_mod.HARD_CUT_PRE_FRAMES)
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    V7HH.set_const_fcurves(cam, ("location", "rotation_quaternion", "rotation_euler"), cuts)
    V7HH.set_const_fcurves(cam.data, ("lens", "dof.focus_distance", "dof.aperture_fstop"), cuts)
    SA.set_fcurve_interp([rig, gun.get("bullet"), gun.get("bullet_tracker")], "CONSTANT", frames=cuts)
    if (cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None:
        SA.set_fcurve_interp(cl, "CONSTANT", frames=cuts)


def run_qa4_dry_run_probes(res: dict[str, Any], C_mod: Any) -> int:
    """Delegate unified QA4 + QA5 dry-run probes to p27_qa5_polish (keeps every module <= 350L)."""
    import p27_qa5_polish as P27_QA5  # noqa: E402
    return P27_QA5.run_qa5_dry_run_probes(res, C_mod)
