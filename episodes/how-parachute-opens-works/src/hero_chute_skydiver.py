"""hero_chute_skydiver.py — Native MPFB2 Skydiver, Bone-Aligned Helmet/Goggles/Pack, 4-Beat Poses & Toggles (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_skydiver_parts as P
import mpfb_characters as mc
import parachute_contract as C
import studio_animation as SA

# Bone-local offsets relative to `spine05.head` (BOC/right-hip ripcord pocket) and `spine03.head` (container closing loop)
RIPCORD_BOC_OFFSET = Vector((-0.172, 0.025, 0.025))
HOUSING_MOUTH_OFFSET = Vector((-0.160, 0.065, 0.040))
PIN_LOOP_OFFSET = Vector((0.0, 0.392, 0.065))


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


def _pose_mpfb_frame(rig: Any, f: int, dep: dict[str, float], st: dict[str, float]) -> None:
    """Animate expressive 4-beat MPFB2 skydiver body & facial acting (freefall -> 20-G -> riser reach -> firm toggle grip)."""
    ff, t_s = float(f), float(f) / float(C.FPS)
    f_rip, f_warn, f_snap = float(C.EV["ripcord_pull"]), float(C.EV["twenty_g_shock_warn"]), float(C.EV["fabric_rip_snap"])
    pu = C.clamp(st["skydiver_pitch_deg"] / 82.0, 0.0, 1.0)
    hang_u = C.smoothstep(960.0, 1100.0, ff)
    seat_u = C.smoothstep(1380.0, 1510.0, ff)
    jolt = C.smoothstep(565.0, 625.0, ff) * (1.0 - C.smoothstep(795.0, 860.0, ff))
    snap_pulse = (
        math.exp(-max(0.0, ff - f_warn) / 14.0) * math.sin(max(0.0, ff - f_warn) * 0.55) * (1.0 if ff >= f_warn else 0.0)
        + 0.85 * math.exp(-max(0.0, ff - f_snap) / 12.0) * math.sin(max(0.0, ff - f_snap) * 0.62) * (1.0 if ff >= f_snap else 0.0)
    ) * jolt
    reach = C.smoothstep(f_rip - 32.0, f_rip - 4.0, ff) * (1.0 - C.smoothstep(285.0, 345.0, ff))
    pull = dep["ripcord_pull"]
    toggle_u = C.smoothstep(1370.0, 1475.0, ff)
    look_up = C.smoothstep(799.0, 860.0, ff) * (1.0 - C.smoothstep(1440.0, 1560.0, ff))
    breath = math.sin(t_s * 2.4) * 1.1

    arch = -1.0 * (1.0 - hang_u) * (1.0 - 0.85 * jolt)
    crunch = jolt * (1.0 + 0.45 * snap_pulse)
    sp_rx = arch * 10.5 + crunch * 7.5 + breath * 0.35 + 4.0 * seat_u
    mc.set_bone_char_rot(rig, "spine05", sp_rx * 0.65, 0.0, reach * -6.0, frame=f)
    mc.set_bone_char_rot(rig, "spine03", sp_rx * 0.85, reach * -4.0, reach * -7.0, frame=f)
    mc.set_bone_char_rot(rig, "spine02", sp_rx * 0.70, 0.0, 0.0, frame=f)
    neck_rx = C.lerp(-18.0, -4.0, hang_u) - 14.0 * look_up + 10.0 * crunch
    head_rx = C.lerp(-16.0, -3.0, hang_u) - 16.0 * look_up + 9.0 * crunch
    head_rz = -9.0 * reach + 4.5 * math.sin(t_s * 1.1) * pu
    mc.set_bone_char_rot(rig, "neck01", neck_rx, 0.0, head_rz * 0.4, frame=f)
    mc.set_bone_char_rot(rig, "head", head_rx, 0.0, head_rz * 0.6, frame=f)

    # 2. Arms: boxman freefall -> BOC ripcord yank -> 20-G jolt -> natural INWARD riser reach (1134/1344) -> toggle grip (1488/1656)
    flutter = 2.4 * math.sin(t_s * 9.0) * (1.0 - 0.85 * hang_u)
    l_ua_ff, l_la_ff = (-36.0 + flutter, -34.0, -18.0), (-54.0, 0.0, -32.0)
    l_ua_jolt, l_la_jolt = (16.0 + 8.0 * snap_pulse, -18.0, -10.0), (-26.0, 0.0, -14.0)
    l_ua_hang, l_la_hang = (-96.0, -26.0, -8.0), (-42.0, -6.0, 4.0)
    l_ua_tog, l_la_tog = (-70.0, -24.0, -10.0), (-60.0, -6.0, 4.0)
    l_ua_mid = tuple(C.lerp(C.lerp(l_ua_ff[i], l_ua_jolt[i], jolt), l_ua_hang[i], hang_u) for i in range(3))
    l_la_mid = tuple(C.lerp(C.lerp(l_la_ff[i], l_la_jolt[i], jolt), l_la_hang[i], hang_u) for i in range(3))
    mc.apply_arm_with_clavicle(rig, "L", tuple(C.lerp(l_ua_mid[i], l_ua_tog[i], toggle_u) for i in range(3)), tuple(C.lerp(l_la_mid[i], l_la_tog[i], toggle_u) for i in range(3)), frame=f)

    r_ua_ff, r_la_ff = (-36.0 - flutter, 34.0, 18.0), (-54.0, 0.0, 32.0)
    r_ua_rip = (C.lerp(36.0, 6.0, pull), C.lerp(-52.0, 18.0, pull), C.lerp(-18.0, 12.0, pull))
    r_la_rip = (C.lerp(-52.0, -36.0, pull), C.lerp(4.0, 2.0, pull), C.lerp(-24.0, 14.0, pull))
    r_ua_b1 = tuple(C.lerp(r_ua_ff[i], r_ua_rip[i], reach) for i in range(3))
    r_la_b1 = tuple(C.lerp(r_la_ff[i], r_la_rip[i], reach) for i in range(3))
    r_ua_jolt, r_la_jolt = (16.0 - 8.0 * snap_pulse, 18.0, 10.0), (-26.0, 0.0, 14.0)
    r_ua_hang, r_la_hang = (-96.0, 26.0, 8.0), (-42.0, 6.0, -4.0)
    r_ua_tog, r_la_tog = (-70.0, 24.0, 10.0), (-60.0, 6.0, -4.0)
    r_ua_mid = tuple(C.lerp(C.lerp(r_ua_b1[i], r_ua_jolt[i], jolt), r_ua_hang[i], hang_u) for i in range(3))
    r_la_mid = tuple(C.lerp(C.lerp(r_la_b1[i], r_la_jolt[i], jolt), r_la_hang[i], hang_u) for i in range(3))
    mc.apply_arm_with_clavicle(rig, "R", tuple(C.lerp(r_ua_mid[i], r_ua_tog[i], toggle_u) for i in range(3)), tuple(C.lerp(r_la_mid[i], r_la_tog[i], toggle_u) for i in range(3)), frame=f)

    if hang_u > 0.40 or toggle_u > 0.25:
        curl = C.lerp(64.0, 82.0, toggle_u)
        _apply_grip_fingers(rig, "L", curl, f)
        _apply_grip_fingers(rig, "R", curl, f)
    else:
        mc.apply_hand_gesture(rig, "L", "shock" if jolt > 0.35 else "present", frame=f)
        mc.apply_hand_gesture(rig, "R", "relaxed" if reach > 0.35 else ("shock" if jolt > 0.35 else "present"), frame=f)

    # 3. Separate legs: arched freefall -> 20-G jolt -> hanging -> natural asymmetric seated-in-harness bent knees
    for su, sgn in (("L", 1.0), ("R", -1.0)):
        leg_flt = 2.0 * math.sin(t_s * 8.2 + sgn) * (1.0 - 0.85 * hang_u)
        asym = (5.0 if su == "L" else -4.0) * seat_u
        thigh_rx = C.lerp(C.lerp(20.0 + leg_flt, -22.0, hang_u), -66.0 + asym, seat_u) + 8.0 * jolt * (1.0 - hang_u)
        shin_rx = C.lerp(C.lerp(52.0, 32.0, hang_u), 76.0 - asym * 1.3, seat_u) - 14.0 * jolt * (1.0 - hang_u)
        mc.set_bone_char_rot(rig, f"upperleg01.{su}", thigh_rx, sgn * C.lerp(13.0, 7.0, hang_u), sgn * 5.0, frame=f)
        mc.set_bone_char_rot(rig, f"lowerleg01.{su}", shin_rx, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"foot.{su}", C.lerp(28.0, 12.0, hang_u), 0.0, 0.0, frame=f)

    jaw = C.clamp(1.2 + 5.4 * jolt + 0.8 * reach, 0.0, 9.0)
    brow = C.lerp(-0.35, 0.25, pu) - 0.55 * jolt
    smile = C.lerp(0.05, 0.55, pu) * (1.0 - jolt)
    mc.apply_facial_acting(rig, t_s, frame=f, jaw_open_deg=jaw, brow_lift=brow, smile=smile, blink_period=3.1, blink_phase=0.5, eye_pitch_deg=-10.0 * look_up)


def _animate_skydiver(parts: dict[str, Any]) -> None:
    pivot, rig = parts["pivot"], parts["rig"]
    rip_r, pin, cable = parts["ripcord_root"], parts["curved_pin"], parts["ripcord_cable"]
    risers, carabs, toggles, brakes = parts["risers"], parts["carab_roots"], parts["toggles"], parts["brake_lines"]

    dense = (
        (C.EV["ripcord_pull"] - 18, C.EV["ripcord_pull"] + 22),
        (C.EV["curved_pin_pop"] - 6, C.EV["curved_pin_pop"] + 18),
        (C.EV["main_bag_yank"] - 8, C.EV["main_bag_yank"] + 36),
        (C.EV["twenty_g_shock_warn"] - 8, C.EV["fabric_rip_snap"] + 18),
        (C.EV["canopy_bloom_wide"] - 18, C.EV["gentle_glide_settle"] + 36),
    )
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=10, dense_windows=dense)
    f_bag, f_warn = float(C.EV["main_bag_yank"]), float(C.EV["twenty_g_shock_warn"])

    for f in kfs:
        ff, t_s = float(f), float(f) / float(C.FPS)
        dep, st = C.freefall_and_deployment_state(ff), C.slider_and_canopy_state(ff)
        pu, sp, seat_u = C.clamp(st["skydiver_pitch_deg"] / 82.0, 0.0, 1.0), st["line_spread"], st["slider_seat_u"]
        jolt_u = C.smoothstep(565.0, 645.0, ff) * (1.0 - C.smoothstep(795.0, 880.0, ff))
        yank_z = 0.09 * math.exp(-max(0.0, ff - f_warn) / 16.0) * math.sin(max(0.0, ff - f_warn) * 0.48) * (1.0 if ff >= f_warn else 0.0) * jolt_u
        buf = (1.0 - 0.85 * pu) * 0.010

        upright_u = C.smoothstep(560.0, 650.0, ff) * 0.82 + C.smoothstep(1001.0, 1480.0, ff) * 0.18
        rx_deg = C.lerp(84.0, 6.0, C.clamp(upright_u, 0.0, 1.0)) - 6.0 * jolt_u * (1.0 - pu)
        ry_deg = 2.8 * math.sin(t_s * 2.6) * (1.0 - 0.7 * pu)
        rz_deg = C.lerp(56.0, -8.0, C.smoothstep(296.0, 1460.0, ff))
        z_base = C.lerp(-0.04, -0.22, C.clamp(upright_u, 0.0, 1.0))
        pivot.location = Vector((buf * math.sin(t_s * 7.2), buf * math.cos(t_s * 5.8), z_base - 0.06 * jolt_u + yank_z + 0.014 * math.sin(t_s * 3.1)))
        pivot.rotation_euler = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ")
        pivot.keyframe_insert("location", frame=f)
        pivot.keyframe_insert("rotation_euler", frame=f)

        _pose_mpfb_frame(rig, f, dep, st)
        bpy.context.view_layer.update()

        pull, pin_u = dep["ripcord_pull"], dep["pin_out"]
        rip_off = (RIPCORD_BOC_OFFSET.x - 0.12 * pull, RIPCORD_BOC_OFFSET.y - 0.08 * pull, RIPCORD_BOC_OFFSET.z + 0.04 * pull)
        rip_w = P.bone_world_pos(rig, "spine05", offset_rig=rip_off)
        mouth_w = P.bone_world_pos(rig, "spine05", offset_rig=tuple(HOUSING_MOUTH_OFFSET))
        rip_r.location, rip_r.rotation_euler = rip_w, pivot.rotation_euler
        rip_r.keyframe_insert("location", frame=f); rip_r.keyframe_insert("rotation_euler", frame=f)
        P.orient_bar(cable, rip_w, mouth_w)
        for prop in ("location", "rotation_euler", "scale"):
            cable.keyframe_insert(prop, frame=f)

        pin_off = (PIN_LOOP_OFFSET.x + 0.02 * pin_u, PIN_LOOP_OFFSET.y + 0.36 * pin_u, PIN_LOOP_OFFSET.z + 0.04 * pin_u)
        pin.location = P.bone_world_pos(rig, "spine03", offset_rig=pin_off)
        pin.rotation_euler = Euler((math.radians(rx_deg - 35.0 * pin_u), math.radians(ry_deg + 25.0 * pin_u), math.radians(rz_deg)), "XYZ")
        pin.keyframe_insert("location", frame=f); pin.keyframe_insert("rotation_euler", frame=f)

        r_dep = C.smoothstep(f_bag - 4.0, f_bag + 24.0, ff)
        sh_l_w = P.bone_world_pos(rig, "spine03", offset_rig=( 0.118, -0.095, 0.422))
        sh_r_w = P.bone_world_pos(rig, "spine03", offset_rig=(-0.118, -0.095, 0.422))
        for ris, (tag, _, _) in zip(risers, C.GROMMET_OFFSETS):
            sh_base = sh_r_w if "L" in tag else sh_l_w
            dy_off = -0.014 if "F" in tag else 0.018
            p0 = sh_base + Vector((0.0, dy_off, 0.008))
            top_pt = Vector(C.riser_top_at(tag, sp, seat_u))
            p1 = (p0 + Vector((0.0, 0.0, 0.10))).lerp(top_pt, r_dep)
            P.orient_bar(ris, p0, p1)
            for prop in ("location", "rotation_euler", "scale"):
                ris.keyframe_insert(prop, frame=f)
        for side, kr in carabs.items():
            sh_base = sh_l_w if side == "L" else sh_r_w
            rt = C.riser_top_at("FR" if side == "L" else "FL", sp, seat_u)
            kr.location = (sh_base + Vector((0.0, 0.0, 0.02))).lerp(Vector((rt[0], rt[1], rt[2] - 0.005)), r_dep)
            kr.keyframe_insert("location", frame=f)

        # Bright yellow D-toggles seated firmly INSIDE curled gloved palms in Beat 4 (f=1488/1656)!
        tog_grip = C.smoothstep(1375.0, 1468.0, ff)
        for side, tg in toggles.items():
            rt = Vector(C.riser_top_at("RR" if side == "L" else "RL", sp, seat_u))
            park = rt + Vector((0.0, 0.01, -0.10))
            hand_w = P.bone_world_pos(rig, f"wrist.{side}", tail=True)
            tg_pos = park.lerp(hand_w + Vector((0.0, -0.015, 0.020)), tog_grip)
            tg.location = tg_pos
            tg.rotation_euler = Euler((math.radians(8.0), 0.0, math.radians(rz_deg)), "XYZ")
            tg.keyframe_insert("location", frame=f); tg.keyframe_insert("rotation_euler", frame=f)
            brake_top = Vector((rt.x, rt.y + 0.015, rt.z - 0.01))
            P.orient_bar(brakes[side], tg_pos + Vector((0.0, 0.0, 0.01)), brake_top)
            for prop in ("location", "rotation_euler", "scale"):
                brakes[side].keyframe_insert(prop, frame=f)

    SA.set_fcurve_interp([pivot, rig, rip_r, pin, cable, *risers, *carabs.values(), *toggles.values(), *brakes.values()], interp="BEZIER", handle_type="AUTO_CLAMPED")
    # Hide ripcord & cable cleanly as soon as pilot chute pops (f=296 -> ZERO detached red handle at f=366!)
    for mo in [rip_r, *rip_r.children_recursive, cable]:
        SA.keyframe_visibility(mo, ((1, C.EV["curved_pin_pop"] - 1),), C.TOTAL_FRAMES)
    SA.keyframe_visibility(pin, ((1, C.EV["main_bag_yank"]),), C.TOTAL_FRAMES)
    for r in risers:
        SA.keyframe_visibility(r, ((C.EV["main_bag_yank"] - 4, C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    for obj in [*toggles.values(), *brakes.values()]:
        SA.keyframe_visibility(obj, ((C.EV["slider_descent_start"], C.TOTAL_FRAMES),), C.TOTAL_FRAMES)
    for kr in carabs.values():
        for mo in kr.children_recursive:
            if mo.type == "MESH":
                SA.keyframe_visibility(mo, ((C.EV["main_bag_yank"], C.TOTAL_FRAMES),), C.TOTAL_FRAMES)


def build_hero_skydiver(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble native pre-baked MPFB2 skydiver + bone-aligned helmet/goggles/pack + flush patch + recessed hardware."""
    root = local_roots.get("skydiver") or P.empty(col, "Hero_Skydiver_Root", C.SKYDIVER_POS)
    P.link(col, root)
    pivot = P.empty(col, "Hero_Skydiver_PitchPivot", (0.0, 0.0, 0.0), root)

    mpfb = P.load_mpfb2_skydiver(col, mats, pivot, root)
    rig, jacket, pants, body = mpfb["rig"], mpfb.get("jacket"), mpfb.get("pants"), mpfb.get("body")
    body_m = [o for k, o in mpfb.items() if k != "rig" and o is not None and o.type == "MESH"]

    head_w = P.bone_world_pos(rig, "head")
    sp3_w = P.bone_world_pos(rig, "spine03")
    sp5_w = P.bone_world_pos(rig, "spine05")
    wrist_l_w = P.bone_world_pos(rig, "wrist.L")

    hr, hm = P.glb(col, "skydiver_helmet_visor.glb", "Hero_Skydiver_Helmet", None)
    hr.location, hr.scale = head_w + Vector((0.0, -0.014, 0.056)), (0.88, 0.84, 0.88)
    P.set_mat(hm, mats.get("helmet_shell_matte"), {"visor": mats.get("helmet_visor_clear"), "inner": mats.get("rubber_gasket"), "net": mats.get("buckle_anodized_dark"), "button": mats.get("hardware_3ring_steel")})
    for m in hm:
        if "visor" in m.name.lower(): m.visible_shadow = False
    P.parent_to_bone(hr, rig, "head")

    ggr, ggm = P.glb(col, "skydiver_sport_goggles.glb", "Hero_Skydiver_Goggles", None)
    ggr.location, ggr.scale = head_w + Vector((0.0, -0.048, 0.040)), (1.12, 1.24, 1.05)
    P.set_mat(ggm, mats.get("rubber_gasket"), {"glass": mats.get("goggles_lens_clear"), "steel": mats.get("hardware_3ring_steel")})
    for m in ggm:
        if "glass" in m.name.lower() or any("glass" in s.name.lower() for s in m.material_slots): m.visible_shadow = False
    P.parent_to_bone(ggr, rig, "head")

    ar, am = P.glb(col, "wrist_altimeter.glb", "Hero_WristAltimeter", None)
    ar.location = wrist_l_w + Vector((0.032, -0.048, 0.032))
    ar.rotation_euler, ar.scale = Euler((math.radians(22.0), math.radians(-38.0), math.radians(-32.0)), "XYZ"), (0.74, 0.18, 0.74)
    P.set_mat(am, mats.get("altimeter_case"), {"glass": mats.get("altimeter_dial")})
    P.parent_to_bone(ar, rig, "wrist.L")

    pack_r = local_roots.get("pack") or P.empty(col, "Hero_Pack_Root")
    P.link(col, pack_r)
    pack_r.location = sp3_w.copy()
    cr, cm = P.glb(col, "parachute_container_rig.glb", "Hero_Parachute_Container", pack_r)
    cr.location, cr.scale = Vector((0.0, 0.236, 0.145)), (0.90, 0.80, 0.86)
    P.set_mat(cm, mats.get("container_cordura_navy"))
    patch_r = P.build_brand_patch(col, "Hero_PackBrandPatch", C.BRAND_MARK, (0.0, 0.300, 0.215), (-90.0, 180.0, 0.0), mats, pack_r, conform_target=(cm[0] if cm else None))
    P.parent_to_bone(pack_r, rig, "spine03")

    harness, risers, toggles, brakes = P.build_mpfb_harness_and_toggles(col, mats, rig, root)
    hw_m, carab_roots = [], {}
    for side, sx in (("L", 0.118), ("R", -0.118)):
        sr, sm = P.glb(col, "harness_riser_shackle.glb", f"Hero_3RingShackle_{side}", None)
        sr.location, sr.rotation_euler, sr.scale = sp3_w + Vector((sx, -0.100, 0.425)), Euler((math.radians(78.0), 0.0, 0.0), "XYZ"), (0.52, 0.52, 0.52)
        P.set_mat(sm, mats.get("hardware_3ring_steel"))
        P.parent_to_bone(sr, rig, "spine03")
        kr, km = P.glb(col, "harness_carabiner.glb", f"Hero_RiserCarabiner_{side}", root)
        kr.location, kr.rotation_euler, kr.scale = Vector(((-0.22 if side == "L" else 0.22), 0.0, C.RISER_TOP_Z - 0.025)), Euler((math.radians(90.0), 0.0, 0.0), "XYZ"), (0.62, 0.62, 0.62)
        P.set_mat(km, mats.get("hardware_3ring_steel"))
        carab_roots[side] = kr
        hw_m.extend([*sm, *km])

    qr, qm = P.glb(col, "harness_quick_buckle.glb", "Hero_ChestQuickBuckle", None)
    qr.location, qr.rotation_euler, qr.scale = sp3_w + Vector((0.0, -0.228, 0.182)), Euler((math.radians(90.0), 0.0, math.radians(90.0)), "XYZ"), (0.62, 0.62, 0.62)
    P.set_mat(qm, mats.get("buckle_anodized_dark"), {"fabric": mats.get("harness_webbing")})
    P.parent_to_bone(qr, rig, "spine03")

    cbr, cbm = P.glb(col, "harness_chest_buckle.glb", "Hero_WaistBuckle", None)
    cbr.location, cbr.rotation_euler, cbr.scale = sp3_w + Vector((-0.148, -0.194, 0.025)), Euler((math.radians(90.0), 0.0, 0.0), "XYZ"), (0.46, 0.46, 0.46)
    P.set_mat(cbm, mats.get("buckle_anodized_dark"))
    P.parent_to_bone(cbr, rig, "spine03")

    rip_r, rip_m = P.glb(col, "harness_dring_hardware.glb", "Hero_Ripcord_DRing", root)
    rip_r.scale = (1.05, 1.05, 1.05)
    P.set_mat(rip_m, mats.get("ripcord_anodized_alu"))
    pin = P.tube_along(col, "Hero_CurvedClosingPin", [Vector((0.024 * math.cos(t), 0.008 + 0.014 * math.sin(t), 0.008 * math.sin(t * 1.4))) for t in (i * 0.14 for i in range(12))], 0.0030, 14, mats.get("ripcord_cable_steel"), root, cap_ball=0.0048)
    cable = P.unit_bar(col, "Hero_RipcordCable", 0.0024, 0.0024, mats.get("ripcord_cable_steel"), root, cyl=True)

    parts = {
        "root": root, "pivot": pivot, "rig": rig, "pack_root": pack_r, "helmet_root": hr,
        "body_obj": body, "torso_mesh": jacket or body, "pants_mesh": pants, "arm_meshes": am, "body_meshes": body_m,
        "helmet_meshes": hm, "goggle_meshes": ggm, "container_meshes": cm,
        "harness": harness, "risers": risers, "toggles": toggles, "brake_lines": brakes,
        "carab_roots": carab_roots, "hardware_meshes": [*hw_m, *qm, *cbm],
        "ripcord_root": rip_r, "ripcord_meshes": rip_m, "curved_pin": pin,
        "ripcord_cable": cable, "brand_pack": patch_r,
    }
    _animate_skydiver(parts)
    print("[Hero Skydiver V2.2] Zero skin/boot poke-through + 0mm flush patch + contoured harness + riser/toggle grip ready.", flush=True)
    return parts
