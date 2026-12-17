"""hero_chute_skydiver.py — Native MPFB2 Skydiver, Contoured Rig, Snug Harness, Boxman & Pitch-and-Throw Poses (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_skydiver_parts as P
import hero_skydiver_rig as RIG
import mpfb_characters as mc
import parachute_contract as C
import studio_animation as SA
import studio_rig_ik as rig_ik

# Bone-local offsets relative to `spine03.head` (right MLW ripcord pocket — ZERO orange hip-poke in 0096!)
RIPCORD_BOC_OFFSET = Vector((-0.155, -0.155, 0.100))
HOUSING_MOUTH_OFFSET = Vector((-0.145, -0.125, 0.130))


def _apply_grip_fingers(rig: Any, side: str, curl_deg: float, frame: int) -> None:
    """Wrap all 4 fingers + opposed thumb firmly around risers (1134/1344) or yellow D-toggles (1488/1656)."""
    has_f5 = f"finger5-1.{side}" in rig.pose.bones
    for f_idx in ((2, 3, 4, 5) if has_f5 else (1, 2, 3, 4)):
        for seg, mult in ((1, 0.85), (2, 1.12), (3, 0.88)):
            pb = rig.pose.bones.get(f"finger{f_idx}-{seg}.{side}")
            if pb is not None:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(curl_deg * mult), 0.0, 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=frame)
    for bname, mult in ((f"finger1-1.{side}", 0.55), (f"finger1-2.{side}", 0.95), (f"finger1-3.{side}", 0.90), (f"thumb02.{side}", 0.90), (f"thumb03.{side}", 1.0)):
        pb = rig.pose.bones.get(bname)
        if pb is not None:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((math.radians(curl_deg * 0.60 * mult), 0.0, 0.0), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=frame)


def _pose_mpfb_frame(rig: Any, f: int, dep: dict[str, float], st: dict[str, float], bank: dict[str, float]) -> None:
    """Expressive 4-beat skydiver acting: boxman -> athletic BOC throw (366) -> visceral 20-G recoil (666) -> riser/toggle grip."""
    ff, t_s = float(f), float(f) / float(C.FPS)
    f_rip, f_pin = float(C.EV["ripcord_pull"]), float(C.EV["curved_pin_pop"])
    f_warn, f_snap = float(C.EV["twenty_g_shock_warn"]), float(C.EV["fabric_rip_snap"])
    pu = C.clamp(st["skydiver_pitch_deg"] / 82.0, 0.0, 1.0)
    hang_u = C.smoothstep(960.0, 1100.0, ff)
    seat_u = C.smoothstep(1380.0, 1510.0, ff)
    jolt = C.smoothstep(565.0, 620.0, ff) * (1.0 - C.smoothstep(795.0, 860.0, ff))
    snap_pulse = (
        math.exp(-max(0.0, ff - f_warn) / 14.0) * math.sin(max(0.0, ff - f_warn) * 0.55) * (1.0 if ff >= f_warn else 0.0)
        + 0.85 * math.exp(-max(0.0, ff - f_snap) / 12.0) * math.sin(max(0.0, ff - f_snap) * 0.62) * (1.0 if ff >= f_snap else 0.0)
    ) * jolt
    reach = C.smoothstep(f_rip - 32.0, f_rip - 4.0, ff) * (1.0 - C.smoothstep(f_pin - 18.0, f_pin + 12.0, ff))
    throw_u = C.smoothstep(f_pin - 10.0, f_pin + 26.0, ff) * (1.0 - C.smoothstep(415.0, 485.0, ff))
    pull, r_turn = dep["ripcord_pull"], bank["right_toggle_pull"]
    toggle_u = C.smoothstep(1370.0, 1475.0, ff)
    look_up = C.smoothstep(799.0, 860.0, ff) * (1.0 - C.smoothstep(1440.0, 1560.0, ff))
    breath = math.sin(t_s * 2.4) * 1.1

    arch = -1.0 * (1.0 - hang_u) * (1.0 - jolt)
    crunch = jolt * (1.12 + 0.52 * snap_pulse)
    sp_rx = arch * 11.0 + crunch * 17.5 + breath * 0.35 + 4.0 * seat_u
    sp_twist = -6.0 * reach - 7.5 * throw_u - 6.0 * r_turn - 6.5 * jolt
    mc.set_bone_char_rot(rig, "spine05", sp_rx * 0.65, 0.0, sp_twist * 0.55, frame=f)
    mc.set_bone_char_rot(rig, "spine03", sp_rx * 0.85, -4.0 * reach - 4.0 * throw_u - 4.2 * jolt, sp_twist * 0.75, frame=f)
    mc.set_bone_char_rot(rig, "spine02", sp_rx * 0.65, 0.0, 0.0, frame=f)
    # 0666 visceral 20x body-weight whiplash: head tucked/jarred down into chest harness absorbing opening shock!
    neck_rx = C.lerp(-18.0, -4.0, hang_u) - 14.0 * look_up + 24.0 * crunch - 4.0 * throw_u
    head_rx = C.lerp(-16.0, -3.0, hang_u) - 16.0 * look_up + 20.0 * crunch - 5.0 * throw_u
    head_rz = -9.0 * reach - 14.0 * throw_u - 12.0 * r_turn - 6.0 * jolt + 4.0 * math.sin(t_s * 1.1) * pu
    mc.set_bone_char_rot(rig, "neck01", neck_rx, 0.0, head_rz * 0.4, frame=f)
    mc.set_bone_char_rot(rig, "head", head_rx, 0.0, head_rz * 0.6, frame=f)

    flutter = 2.4 * math.sin(t_s * 9.0) * (1.0 - 0.85 * hang_u)
    l_ua_ff, l_la_ff = (-22.0 + flutter, -48.0, -6.0), (-54.0, 0.0, 0.0)
    l_ua_thr, l_la_thr = (-34.0 + flutter, -50.0, -8.0), (-38.0, 0.0, 0.0)
    l_ua_b1 = tuple(C.lerp(l_ua_ff[i], l_ua_thr[i], throw_u) for i in range(3))
    l_la_b1 = tuple(C.lerp(l_la_ff[i], l_la_thr[i], throw_u) for i in range(3))
    # Visceral 20x recoil in 0666: BOTH arms yanked/braced hard onto chest harness straps & risers (shoulder jerk!)
    l_ua_jolt, l_la_jolt = (-76.0 + 9.0 * snap_pulse, -16.0, -15.0), (-86.0, 6.0, 22.0)
    l_ua_hang, l_la_hang = (-96.0, -24.0, -8.0), (-42.0, -6.0, 4.0)
    l_ua_tog, l_la_tog = (-74.0, -24.0, -10.0), (-56.0, -6.0, 4.0)
    l_ua_mid = tuple(C.lerp(C.lerp(l_ua_b1[i], l_ua_jolt[i], jolt), l_ua_hang[i], hang_u) for i in range(3))
    l_la_mid = tuple(C.lerp(C.lerp(l_la_b1[i], l_la_jolt[i], jolt), l_la_hang[i], hang_u) for i in range(3))
    mc.apply_arm_with_clavicle(rig, "L", tuple(C.lerp(l_ua_mid[i], l_ua_tog[i], toggle_u) for i in range(3)), tuple(C.lerp(l_la_mid[i], l_la_tog[i], toggle_u) for i in range(3)), frame=f)

    r_ua_ff, r_la_ff = (-22.0 - flutter, 48.0, 6.0), (-54.0, 0.0, 0.0)
    r_ua_rip = (C.lerp(36.0, 12.0, pull), C.lerp(14.0, 38.0, pull), C.lerp(-16.0, 8.0, pull))
    r_la_rip = (C.lerp(-54.0, -34.0, pull), 2.0, C.lerp(18.0, -8.0, pull))
    r_ua_thr, r_la_thr = (-12.0 - flutter, 70.0, 14.0), (-24.0, 0.0, 0.0)
    r_ua_r = tuple(C.lerp(r_ua_ff[i], r_ua_rip[i], reach) for i in range(3))
    r_la_r = tuple(C.lerp(r_la_ff[i], r_la_rip[i], reach) for i in range(3))
    r_ua_b1 = tuple(C.lerp(r_ua_r[i], r_ua_thr[i], throw_u) for i in range(3))
    r_la_b1 = tuple(C.lerp(r_la_r[i], r_la_thr[i], throw_u) for i in range(3))
    r_ua_jolt, r_la_jolt = (-70.0 - 9.0 * snap_pulse, 18.0, 15.0), (-80.0, -6.0, -22.0)
    r_ua_hang, r_la_hang = (-96.0, 24.0, 8.0), (-42.0, 6.0, -4.0)
    r_ua_tog = (C.lerp(-70.0, -36.0, r_turn), 24.0, 10.0)
    r_la_tog = (C.lerp(-60.0, -84.0, r_turn), 6.0, -4.0)
    r_ua_mid = tuple(C.lerp(C.lerp(r_ua_b1[i], r_ua_jolt[i], jolt), r_ua_hang[i], hang_u) for i in range(3))
    r_la_mid = tuple(C.lerp(C.lerp(r_la_b1[i], r_la_jolt[i], jolt), r_la_hang[i], hang_u) for i in range(3))
    mc.apply_arm_with_clavicle(rig, "R", tuple(C.lerp(r_ua_mid[i], r_ua_tog[i], toggle_u) for i in range(3)), tuple(C.lerp(r_la_mid[i], r_la_tog[i], toggle_u) for i in range(3)), frame=f)

    if hang_u > 0.40 or toggle_u > 0.25 or jolt > 0.35:
        curl = 78.0 if jolt > 0.35 else C.lerp(72.0, 84.0, toggle_u)
        _apply_grip_fingers(rig, "L", curl, f)
        _apply_grip_fingers(rig, "R", curl, f)
    else:
        mc.apply_hand_gesture(rig, "L", "present", frame=f)
        mc.apply_hand_gesture(rig, "R", "present" if throw_u > 0.35 else ("relaxed" if reach > 0.35 else "present"), frame=f)

    # Legs: boxman arch -> trailing swept legs lagging under violent 20x upward deceleration (0666) -> hanging -> seated glide
    for su, sgn in (("L", 1.0), ("R", -1.0)):
        leg_flt = 2.0 * math.sin(t_s * 8.2 + sgn) * (1.0 - 0.85 * hang_u)
        asym_j = (14.0 if su == "L" else 24.0) * jolt
        asym = (5.0 if su == "L" else -4.0) * seat_u
        th_ff_jolt = C.lerp(20.0 + leg_flt, asym_j + 4.0 * snap_pulse, jolt)
        sh_ff_jolt = C.lerp(52.0, 38.0 + (16.0 if su == "R" else 0.0), jolt)
        thigh_rx = C.lerp(C.lerp(th_ff_jolt, -24.0 + (5.0 if su == "L" else -3.0), hang_u), -66.0 + asym, seat_u)
        shin_rx = C.lerp(C.lerp(sh_ff_jolt, 34.0 + (6.0 if su == "L" else -4.0), hang_u), 76.0 - asym * 1.3, seat_u)
        mc.set_bone_char_rot(rig, f"upperleg01.{su}", thigh_rx, sgn * C.lerp(13.0, 7.0, max(hang_u, jolt)), sgn * 6.0, frame=f)
        mc.set_bone_char_rot(rig, f"lowerleg01.{su}", shin_rx, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"foot.{su}", C.lerp(C.lerp(28.0, 36.0, jolt), 14.0, hang_u), 0.0, 0.0, frame=f)

    # LOCKED CLOSED JAW (`jaw = 0.0 deg` ALWAYS — kills pink tongue/chin clipping in 1134 & 1344!)
    brow = C.lerp(-0.35, 0.25, pu) - 0.55 * jolt
    smile = C.lerp(0.05, 0.35, pu) * (1.0 - jolt)
    mc.apply_facial_acting(rig, t_s, frame=f, jaw_open_deg=0.0, brow_lift=brow, smile=smile, blink_period=3.1, blink_phase=0.5, eye_pitch_deg=-10.0 * look_up)
    mc.set_bone_char_rot(rig, "jaw", 0.0, 0.0, 0.0, frame=f)


def _animate_skydiver(parts: dict[str, Any], local_roots: dict[str, Any] | None = None) -> None:
    root, pivot, rig = parts["root"], parts["pivot"], parts["rig"]
    rip_r, pin, cable = parts["ripcord_root"], parts["curved_pin"], parts["ripcord_cable"]
    risers, carabs, toggles, brakes = parts["risers"], parts["carab_roots"], parts["toggles"], parts["brake_lines"]
    pin_local = parts["pin_local_offset"]
    pin_track: dict[int, Vector] = {}

    dense = (
        (C.EV["ripcord_pull"] - 18, C.EV["ripcord_pull"] + 22),
        (C.EV["curved_pin_pop"] - 6, C.EV["curved_pin_pop"] + 18),
        (C.EV["main_bag_yank"] - 8, C.EV["main_bag_yank"] + 36),
        (C.EV["twenty_g_shock_warn"] - 8, C.EV["fabric_rip_snap"] + 18),
        (C.EV["canopy_bloom_wide"] - 18, C.EV["gentle_glide_settle"] + 36),
        (1556, 1640),
    )
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=10, dense_windows=dense)
    f_bag, f_warn, f_snap = float(C.EV["main_bag_yank"]), float(C.EV["twenty_g_shock_warn"]), float(C.EV["fabric_rip_snap"])
    ik_prev: dict[str, Any] = {}

    for f in kfs:
        ff, t_s = float(f), float(f) / float(C.FPS)
        dep, st, bank = C.freefall_and_deployment_state(ff), C.slider_and_canopy_state(ff), C.glide_bank_state(ff)
        pu, sp, seat_u = C.clamp(st["skydiver_pitch_deg"] / 82.0, 0.0, 1.0), st["line_spread"], st["slider_seat_u"]
        jolt_u = C.smoothstep(565.0, 625.0, ff) * (1.0 - C.smoothstep(795.0, 880.0, ff))
        yank_z = (
            0.13 * math.exp(-max(0.0, ff - f_warn) / 16.0) * math.sin(max(0.0, ff - f_warn) * 0.50) * (1.0 if ff >= f_warn else 0.0)
            + 0.10 * math.exp(-max(0.0, ff - f_snap) / 14.0) * math.sin(max(0.0, ff - f_snap) * 0.56) * (1.0 if ff >= f_snap else 0.0)
        ) * jolt_u
        buf = (1.0 - 0.85 * pu) * 0.010

        root.rotation_euler = Euler((0.0, math.radians(bank["bank_roll_deg"]), math.radians(bank["bank_yaw_deg"])), "XYZ")
        root.keyframe_insert("rotation_euler", frame=f)

        upright_u = C.smoothstep(560.0, 635.0, ff) * 0.94 + C.smoothstep(1001.0, 1480.0, ff) * 0.06
        rx_deg = C.lerp(84.0, 5.0, C.clamp(upright_u, 0.0, 1.0)) - 3.6 * jolt_u * (1.0 - pu)
        ry_deg = 2.8 * math.sin(t_s * 2.6) * (1.0 - 0.7 * pu)
        rz_deg = C.lerp(56.0, -10.0, C.smoothstep(296.0, 650.0, ff) * 0.85 + C.smoothstep(650.0, 1460.0, ff) * 0.15)
        z_base = C.lerp(-0.04, -0.22, C.clamp(upright_u, 0.0, 1.0))
        pivot.location = Vector((buf * math.sin(t_s * 7.2), buf * math.cos(t_s * 5.8), z_base - 0.04 * jolt_u + yank_z + 0.014 * math.sin(t_s * 3.1)))
        pivot.rotation_euler = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ")
        pivot.keyframe_insert("location", frame=f); pivot.keyframe_insert("rotation_euler", frame=f)

        _pose_mpfb_frame(rig, f, dep, st, bank)
        bpy.context.view_layer.update()

        inv_r = root.matrix_world.inverted()
        pull, pin_u = dep["ripcord_pull"], dep["pin_out"]
        rip_off = (RIPCORD_BOC_OFFSET.x - 0.10 * pull, RIPCORD_BOC_OFFSET.y - 0.08 * pull, RIPCORD_BOC_OFFSET.z + 0.04 * pull)
        rip_l = inv_r @ P.bone_world_pos(rig, "spine03", offset_rig=rip_off)
        mouth_l = inv_r @ P.bone_world_pos(rig, "spine03", offset_rig=tuple(HOUSING_MOUTH_OFFSET))
        rip_r.location, rip_r.rotation_euler = rip_l, pivot.rotation_euler
        rip_r.keyframe_insert("location", frame=f); rip_r.keyframe_insert("rotation_euler", frame=f)
        P.orient_bar(cable, rip_l, mouth_l)
        for prop in ("location", "rotation_euler", "scale"): cable.keyframe_insert(prop, frame=f)

        # Record exact container closing-pin pocket position for seamless bridle attachment in Beat 1B (`0366`)!
        if f <= 520:
            pin_track[f] = inv_r @ P.bone_world_pos(rig, "spine03", offset_rig=(pin_local[0], pin_local[1] - 0.018, pin_local[2]))
        pin_off = (pin_local[0] + 0.01 * pin_u, pin_local[1] + 0.14 * pin_u, pin_local[2] + 0.02 * pin_u)
        pin.location = inv_r @ P.bone_world_pos(rig, "spine03", offset_rig=pin_off)
        pin.rotation_euler = Euler((math.radians(rx_deg - 35.0 * pin_u), math.radians(ry_deg + 25.0 * pin_u), math.radians(rz_deg)), "XYZ")
        pin.keyframe_insert("location", frame=f); pin.keyframe_insert("rotation_euler", frame=f)

        r_dep = C.smoothstep(f_bag - 4.0, f_bag + 24.0, ff)
        sh_l_l = inv_r @ P.bone_world_pos(rig, "spine03", offset_rig=( 0.114, -0.095, 0.405))
        sh_r_l = inv_r @ P.bone_world_pos(rig, "spine03", offset_rig=(-0.114, -0.095, 0.405))
        riser_segs: dict[str, tuple[Vector, Vector]] = {}
        for ris, (tag, _, _) in zip(risers, C.GROMMET_OFFSETS):
            sh_base = sh_r_l if "L" in tag else sh_l_l
            dy_off = -0.014 if "F" in tag else 0.018
            p0 = sh_base + Vector((0.0, dy_off, 0.008))
            top_pt = Vector(C.riser_top_at(tag, sp, seat_u))
            p1 = (p0 + Vector((0.0, 0.0, 0.10))).lerp(top_pt, r_dep)
            riser_segs[tag] = (p0, p1)
            P.orient_bar(ris, p0, p1)
            for prop in ("location", "rotation_euler", "scale"): ris.keyframe_insert(prop, frame=f)
        for tag, kr in carabs.items():
            p0, p1 = riser_segs[tag]
            kr.location = p1 + Vector((0.0, 0.0, -0.004))
            kr.keyframe_insert("location", frame=f)

        # Closed-loop 2-bone IK snapping BOTH hands firmly onto left/right risers in Beat 3 (1001..1418 — LOCKED 1134!)
        if 995.0 <= ff <= 1418.0:
            for side, r_tag, sgn in (("L", "FR", 1.0), ("R", "FL", -1.0)):
                p0_l, p1_l = riser_segs[r_tag]
                grip_l = p0_l.lerp(p1_l, 0.70) + Vector((0.0, -0.012, -0.052))
                sh_w = P.bone_world_pos(rig, f"upperarm01.{side}")
                tgt_w = root.matrix_world @ grip_l
                pole_w = sh_w + (root.matrix_world.to_3x3() @ Vector((sgn * 0.34, -0.42, -0.06)))
                rig_ik.solve_two_bone_ik_world(
                    rig, f"upperarm01.{side}", f"lowerarm01.{side}", f"wrist.{side}",
                    tgt_w, pole_w, twist_names=(f"upperarm02.{side}", f"lowerarm02.{side}"), prev_quats=ik_prev, frame=f,
                )
            bpy.context.view_layer.update()

        tog_grip = C.smoothstep(1375.0, 1468.0, ff)
        for side, tg in toggles.items():
            rt = Vector(C.riser_top_at("RR" if side == "L" else "RL", sp, seat_u))
            park = rt + Vector((0.0, 0.01, -0.10))
            hand_l = inv_r @ P.bone_world_pos(rig, f"wrist.{side}", tail=True)
            tg_pos = park.lerp(hand_l + Vector((0.0, -0.015, 0.020)), tog_grip)
            tg.location, tg.rotation_euler = tg_pos, Euler((math.radians(8.0), 0.0, math.radians(rz_deg)), "XYZ")
            tg.keyframe_insert("location", frame=f); tg.keyframe_insert("rotation_euler", frame=f)
            P.orient_bar(brakes[side], tg_pos + Vector((0.0, 0.0, 0.01)), Vector((rt.x, rt.y + 0.015, rt.z - 0.01)))
            for prop in ("location", "rotation_euler", "scale"): brakes[side].keyframe_insert(prop, frame=f)

    if local_roots is not None:
        local_roots["pin_anchor_track"] = pin_track
    SA.set_fcurve_interp([root, pivot, rig, rip_r, pin, cable, *risers, *carabs.values(), *toggles.values(), *brakes.values()], interp="BEZIER", handle_type="AUTO_CLAMPED")
    # Ripcord on reach beat (`f>=115`), pin hides after pop (`f<=312`), 3-ring shackles stay tucked until risers deploy (`f>=435` — ZERO floating J-clip in 0366!)
    for mo in [rip_r, *rip_r.children_recursive, cable]: SA.keyframe_visibility(mo, ((115, C.EV["curved_pin_pop"] - 1),), C.TOTAL_FRAMES)
    SA.keyframe_visibility(pin, ((1, C.EV["curved_pin_pop"] + 16),), C.TOTAL_FRAMES)
    for r in [*risers, *parts.get("shackle_meshes", [])]: SA.keyframe_visibility(r, ((C.EV["main_bag_yank"] - 4, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    for obj in [*toggles.values(), *brakes.values()]: SA.keyframe_visibility(obj, ((C.EV["slider_descent_start"], C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    for kr in carabs.values():
        for mo in kr.children_recursive:
            if mo.type == "MESH": SA.keyframe_visibility(mo, ((C.EV["main_bag_yank"], C.TOTAL_FRAMES),), C.TOTAL_FRAMES)


def build_hero_skydiver(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble native pre-baked MPFB2 skydiver + contoured UPT container rig + snug dark Cordura harness + 4 quick-links."""
    root = local_roots.get("skydiver") or P.empty(col, "Hero_Skydiver_Root", C.SKYDIVER_POS)
    P.link(col, root)
    pivot = P.empty(col, "Hero_Skydiver_PitchPivot", (0.0, 0.0, 0.0), root)

    mpfb = P.load_mpfb2_skydiver(col, mats, pivot, root)
    rig, jacket, pants, body = mpfb["rig"], mpfb.get("jacket"), mpfb.get("pants"), mpfb.get("body")
    body_m = [o for k, o in mpfb.items() if k != "rig" and o is not None and o.type == "MESH"]

    head_w, sp3_w, wrist_l_w = P.bone_world_pos(rig, "head"), P.bone_world_pos(rig, "spine03"), P.bone_world_pos(rig, "wrist.L")

    # Flush profile helmet chin-bar & tucked dark smoke goggles seated cleanly inside eye-port (ZERO protrusion in 0096, clean in 0366!)
    hr, hm = P.glb(col, "skydiver_helmet_visor.glb", "Hero_Skydiver_Helmet", None)
    hr.location, hr.scale = head_w + Vector((0.0, -0.018, 0.044)), (0.87, 0.87, 0.87)
    P.set_mat(hm, mats.get("helmet_shell_matte"), {"visor": mats.get("helmet_visor_clear"), "inner": mats.get("rubber_gasket"), "net": mats.get("buckle_anodized_dark"), "button": mats.get("hardware_3ring_steel")})
    for m in hm: m.visible_shadow = False
    P.parent_to_bone(hr, rig, "head")

    ggr, ggm = P.glb(col, "skydiver_sport_goggles.glb", "Hero_Skydiver_Goggles", None)
    ggr.location = head_w + Vector((0.0, -0.026, 0.068))
    ggr.rotation_euler = Euler((math.radians(-4.0), 0.0, 0.0), "XYZ")
    ggr.scale = (1.12, 1.04, 1.22)
    P.set_mat(ggm, mats.get("rubber_gasket"), {"glass": mats.get("goggles_lens_clear"), "steel": mats.get("hardware_3ring_steel")})
    for m in ggm: m.visible_shadow = False
    P.parent_to_bone(ggr, rig, "head")

    ar, am = P.build_snug_wrist_altimeter(col, mats, wrist_l_w)
    P.parent_to_bone(ar, rig, "wrist.L")

    pack_r = local_roots.get("pack") or P.empty(col, "Hero_Pack_Root")
    P.link(col, pack_r); pack_r.location = sp3_w.copy()
    c_info = RIG.build_contoured_container_rig(col, mats, pack_r, jacket, sp3_w)
    cm, patch_r = c_info["container_meshes"], c_info["brand_pack"]
    P.parent_to_bone(pack_r, rig, "spine03")

    h_info, risers, toggles, brakes = P.build_mpfb_harness_and_toggles(col, mats, rig, root, jacket=jacket, pants=pants)
    hw_m, shackle_m, carab_roots = [], [], {}
    for side, s_pos in (("L", h_info["shackle_l_pos"]), ("R", h_info["shackle_r_pos"])):
        sr, sm = P.glb(col, "harness_riser_shackle.glb", f"Hero_3RingShackle_{side}", None)
        sr.location, sr.rotation_euler, sr.scale = s_pos, Euler((math.radians(78.0), 0.0, 0.0), "XYZ"), (0.42, 0.42, 0.42)
        P.set_mat(sm, mats.get("hardware_3ring_steel"))
        P.parent_to_bone(sr, rig, "spine03")
        hw_m.extend(sm); shackle_m.extend(sm)
    for tag, gx, gy in C.GROMMET_OFFSETS:
        kr, km = P.glb(col, "harness_carabiner.glb", f"Hero_RiserQuickLink_{tag}", root)
        kr.location, kr.rotation_euler, kr.scale = Vector((gx * 0.78, gy * 0.65, C.RISER_TOP_Z - 0.01)), Euler((math.radians(90.0), 0.0, 0.0), "XYZ"), (0.62, 0.62, 0.62)
        P.set_mat(km, mats.get("hardware_3ring_steel"))
        carab_roots[tag] = kr
        hw_m.extend(km)

    qr, qm = P.glb(col, "harness_quick_buckle.glb", "Hero_ChestQuickBuckle", None)
    qr.location, qr.rotation_euler, qr.scale = h_info["chest_buckle_pos"], Euler((math.radians(90.0), 0.0, math.radians(90.0)), "XYZ"), (0.50, 0.50, 0.50)
    P.set_mat(qm, mats.get("buckle_anodized_dark"), {"fabric": mats.get("harness_chest_webbing")})
    P.parent_to_bone(qr, rig, "spine03")

    rip_r, rip_m = P.glb(col, "harness_dring_hardware.glb", "Hero_Ripcord_DRing", root)
    rip_r.scale = (1.05, 1.05, 1.05); P.set_mat(rip_m, mats.get("ripcord_anodized_alu"))
    pin = P.tube_along(col, "Hero_CurvedClosingPin", [Vector((0.024 * math.cos(t), 0.008 + 0.014 * math.sin(t), 0.008 * math.sin(t * 1.4))) for t in (i * 0.14 for i in range(12))], 0.0030, 14, mats.get("ripcord_cable_steel"), root, cap_ball=0.0048)
    cable = P.unit_bar(col, "Hero_RipcordCable", 0.0024, 0.0024, mats.get("ripcord_cable_steel"), root, cyl=True)

    parts = {
        "root": root, "pivot": pivot, "rig": rig, "pack_root": pack_r, "helmet_root": hr,
        "body_obj": body, "torso_mesh": jacket or body, "pants_mesh": pants, "arm_meshes": am, "body_meshes": body_m,
        "helmet_meshes": hm, "goggle_meshes": ggm, "container_meshes": cm, "shackle_meshes": shackle_m,
        "harness": h_info["harness"], "leg_straps": h_info["leg_straps"], "risers": risers, "toggles": toggles,
        "brake_lines": brakes, "carab_roots": carab_roots, "hardware_meshes": [*hw_m, *qm],
        "ripcord_root": rip_r, "ripcord_meshes": rip_m, "curved_pin": pin,
        "ripcord_cable": cable, "brand_pack": patch_r, "pin_local_offset": c_info["pin_local_offset"],
    }
    _animate_skydiver(parts, local_roots)
    print("[Hero Skydiver V2.7] Flush profile helmet/goggles + taut thigh straps + non-clipping side straps + smooth sleeves ready.", flush=True)
    return parts
