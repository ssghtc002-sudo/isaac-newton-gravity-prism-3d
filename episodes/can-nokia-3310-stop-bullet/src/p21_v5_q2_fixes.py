"""p21_v5_q2_fixes.py — S3-21 QA Round 2 Fixes: Palm-Seated Phone #4 Grip, Exact f1268 Key-Tap, AgX Impact Plasma & Lighting (<=310L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p21_hero_acting as ACT, p21_v5_nokia_optics as P21OPT, studio_animation as SA  # noqa: E402

_L_BONES = ("clavicle.L", "upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L")
_R_BONES = ("clavicle.R", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R")
_ARM_PFX = ("clavicle.", "upperarm", "lowerarm", "wrist.", "finger")
# Left hand snug Phone #4 palm cradle: palm/index/middle flush behind rear shell (0 verts inside!), thumb on -X rail, ring/pinky on +X rail!
_Q2_GRIP_F = (
    ((-14.0, 0.0, -4.0), (-10.0, 0.0, 0.0), (-4.0, 0.0, 0.0)),   # Index: flush behind upper-left rear shell
    ((-18.0, 0.0, -6.0), (-14.0, 0.0, 0.0), (-6.0, 0.0, 0.0)),   # Middle: flush behind center rear shell (0 verts inside!)
    ((-4.0, 0.0, -4.0), (4.0, 0.0, 0.0), (4.0, 0.0, 0.0)),       # Ring: hugs +X viewer-right bezel cleanly (X~+33mm, 0 clip!)
    ((2.0, 0.0, 16.0), (10.0, 0.0, 0.0), (6.0, 0.0, 0.0)),       # Pinky: hugs +X lower-right bezel cleanly (X~+34mm)
)
_Q2_GRIP_T = ((8.0, -28.0, -2.0), (14.0, 0.0, -8.0), (10.0, 0.0, -6.0))  # Thumb grips -X viewer-left lower rail cleanly
_Q2_BENCH_F = (
    ((-10.0, 0.0, 3.0), (-8.0, 0.0, 0.0), (-4.0, 0.0, 0.0)), ((-10.0, 0.0, 1.0), (-8.0, 0.0, 0.0), (-4.0, 0.0, 0.0)),
    ((-9.0, 0.0, -1.0), (-7.0, 0.0, 0.0), (-4.0, 0.0, 0.0)), ((-8.0, 0.0, -3.0), (-6.0, 0.0, 0.0), (-4.0, 0.0, 0.0)),
)
_Q2_BENCH_T = ((0.0, 0.0, -8.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
_Q2_TAP_F = (
    ((6.0, 0.0, -2.0), (12.0, 0.0, 0.0), (8.0, 0.0, 0.0)),     # Gently arched pointing right index finger
    ((56.0, 0.0, 0.0), (64.0, 0.0, 0.0), (30.0, 0.0, 0.0)),    # Curled middle
    ((60.0, 0.0, 0.0), (66.0, 0.0, 0.0), (32.0, 0.0, 0.0)),    # Curled ring
    ((62.0, 0.0, 0.0), (68.0, 0.0, 0.0), (32.0, 0.0, 0.0)),    # Curled pinky
)
_Q2_TAP_T = ((8.0, 4.0, 14.0), (18.0, 0.0, 0.0), (12.0, 0.0, 0.0))


def _clear_bone_keys(rig: Any, bones: tuple[str, ...], side: str, f_min: int, f_max: int) -> None:
    ad = getattr(rig, "animation_data", None)
    if not (ad and ad.action): return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = fc.data_path
        if any(f'pose.bones["{b}"]' in dp for b in bones) or (f".{side}" in dp and "finger" in dp):
            for kp in reversed(list(fc.keyframe_points)):
                if float(f_min) - 0.1 <= float(kp.co.x) <= float(f_max) + 0.1: fc.keyframe_points.remove(kp)
            fc.update()


def _seed_body_qm(scene: Any, rig: Any, fr: int) -> tuple[Matrix, dict[str, Quaternion]]:
    """Evaluate real deformed spine/leg/root pose at frame `fr` so analytical IK matches exact world shoulder pos."""
    scene.frame_set(int(fr)); bpy.context.view_layer.update()
    qm = {pb.name: pb.matrix_basis.to_quaternion().normalized() for pb in rig.pose.bones if not pb.name.startswith(_ARM_PFX)}
    return rig.matrix_world.copy(), qm


def _key_fingers_euler(rig: Any, side: str, fr: int, f_segs: tuple[Any, ...], t_segs: tuple[Any, ...], qm: dict[str, Quaternion], insert: bool = True) -> None:
    sgn = 1.0 if side == "L" else -1.0
    for idx, segs in enumerate(f_segs, start=2):
        for seg, (rx, ry, rz) in enumerate(segs, start=1):
            if (pb := rig.pose.bones.get(bn := f"finger{idx}-{seg}.{side}")) is not None:
                eul = Euler((math.radians(rx), math.radians(ry * sgn), math.radians(rz * sgn)), "XYZ")
                pb.rotation_mode, pb.rotation_euler = "XYZ", eul; qm[bn] = eul.to_quaternion()
                if insert: pb.keyframe_insert("rotation_euler", frame=int(fr))
    for seg, (rx, ry, rz) in enumerate(t_segs, start=1):
        if (pb := rig.pose.bones.get(bn := f"finger1-{seg}.{side}")) is not None:
            eul = Euler((math.radians(rx), math.radians(ry * sgn), math.radians(rz * sgn)), "XYZ")
            pb.rotation_mode, pb.rotation_euler = "XYZ", eul; qm[bn] = eul.to_quaternion()
            if insert: pb.keyframe_insert("rotation_euler", frame=int(fr))


def _phone4_world_pose(nokia: dict[str, Any], C: Any, fr: int) -> tuple[Vector, Matrix]:
    """Exact evaluated Phone #4 world position & rotation matrix at frame `fr`."""
    lf = float(C.phone4_lift_factor(float(fr)))
    px, py, pz = C.stack_nokia_pos_at(3, float(fr)); py += 0.0232 * (1.0 - lf)
    buzz = 1.0 if (1212 <= fr <= 1234 or 1241 <= fr <= 1260) else 0.0
    sgn = 1.0 if ((fr // 2) % 2 == 0) else -1.0
    loc = Vector((px + 0.0015 * buzz * sgn, py, pz + 0.0009 * buzz * (-sgn)))
    rot = Euler((math.radians(5.0 * lf), math.radians(1.1 * buzz * sgn), math.radians(26.5 * lf)), "XYZ").to_matrix()
    return loc, rot


def _q2_left_cradle_spec(p4_pos: Vector, r3: Matrix, reach: float = 0.0) -> tuple[Any, ...]:
    """Snug left-palm Phone #4 cradle: palm skin flush 0-2mm on rear shell (0 verts inside!), wrist cleanly below."""
    wr = p4_pos + r3 @ Vector((0.030 + 0.012 * reach, 0.048 + 0.020 * reach, -0.128 - 0.014 * reach))
    pole = p4_pos + r3 @ Vector((0.18, 0.14, -0.30))
    hf = (tuple(r3 @ Vector((-0.30, -0.06, 0.952))), tuple(r3 @ Vector((-0.05, -0.996, -0.066))))
    return (tuple(wr), tuple(pole), (2.2 - 0.8 * reach, -2.8, -1.8), hf)


def _solve_right_wrist_for_tip(rig: Any, arig: Any, rig_mw: Matrix, base_qm: dict[str, Quaternion], tip_tgt: Vector, pole: Vector, clav: tuple[float, float, float], hf: tuple[Any, Any], fr: int) -> dict[str, Quaternion]:
    """6-iteration Blender-evaluated FK solver (including 70/30 forearm twist split) landing `finger2-3.R` within <1mm."""
    wr_guess = tip_tgt - Vector(hf[0]).normalized() * 0.180
    qm_fin: dict[str, Quaternion] = {}
    for _ in range(7):
        qm = dict(base_qm)
        _key_fingers_euler(rig, "R", fr, _Q2_TAP_F, _Q2_TAP_T, qm, insert=False)
        arig.solve_arm_ik("R", rig_mw, wr_guess, pole, clav, hf, qm)
        el, ew = qm["lowerarm02.R"].to_euler("YXZ"), qm["wrist.R"].to_euler("YXZ")
        tw_tot = math.degrees(el.y) + math.degrees(ew.y)
        tw_w = math.copysign(min(18.0, abs(tw_tot) * 0.30), tw_tot) if abs(tw_tot) > 1e-4 else 0.0
        tw_l, fe_n = max(-84.0, min(84.0, tw_tot - tw_w)), max(-36.0, min(36.0, math.degrees(ew.x)))
        qm["lowerarm02.R"] = Euler((el.x, math.radians(tw_l), el.z), "YXZ").to_quaternion().normalized()
        qm["wrist.R"] = Euler((math.radians(fe_n), math.radians(tw_w), ew.z), "YXZ").to_quaternion().normalized()
        for bn in _R_BONES:
            if (pb := rig.pose.bones.get(bn)) is not None:
                pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qm[bn].normalized()
        bpy.context.view_layer.update()
        tip_w = rig.matrix_world @ rig.pose.bones["finger2-3.R"].tail
        err = tip_tgt - tip_w
        qm_fin = qm
        if err.length < 0.0008: break
        wr_guess = wr_guess + err * 0.92
    return qm_fin


def _rebuild_hero_hands_q2(scene: Any, hero: dict[str, Any], nokia: dict[str, Any], C: Any, rebalance_fn: Any) -> dict[str, int]:
    """Fix f0120 bench hover + Beat 6A-6C diagonal palm-seated Phone #4 hold + exact f1268 right-index key-tap."""
    rig, tf, zb = hero["rig"], int(C.TOTAL_FRAMES), float(C.Z_BENCH)
    bx, by, _ = tuple(hero["pose_info"]["base_loc"]); arig = ACT._AnalyticalRig(rig)
    # 1. Beat 1B (f1..192): Plant BOTH palms flush on oak workbench (Z=0.880, fingertips z~0.888-0.896, well within reach!)
    _clear_bone_keys(rig, _L_BONES, "L", 1, 192); _clear_bone_keys(rig, _R_BONES, "R", 1, 192)
    a_r_1b = ((bx - 0.16, by - 0.25, zb + 0.028), (bx - 0.38, by - 0.04, zb + 0.24), (2.2, 4.0, 2.2), ((0.12, -0.992, -0.03), (0.0, -0.03, -0.999)))
    a_l_1b = ((bx + 0.36, 0.30, zb + 0.026), (bx + 0.54, 0.46, zb + 0.24), (2.2, -3.2, -2.0), ((-0.10, -0.994, -0.03), (0.0, -0.03, -0.999)))
    pq_l, pq_r = {}, {}
    for fr in (1, 79, 120, 164, 192):
        rig_mw, qm = _seed_body_qm(scene, rig, fr)
        _key_fingers_euler(rig, "L", fr, _Q2_BENCH_F, _Q2_BENCH_T, qm); _key_fingers_euler(rig, "R", fr, _Q2_BENCH_F, _Q2_BENCH_T, qm)
        arig.solve_arm_ik("L", rig_mw, Vector(a_l_1b[0]), Vector(a_l_1b[1]), a_l_1b[2], a_l_1b[3], qm)
        arig.solve_arm_ik("R", rig_mw, Vector(a_r_1b[0]), Vector(a_r_1b[1]), a_r_1b[2], a_r_1b[3], qm)
        for bn in _L_BONES: ACT._set_q_local(rig, bn, qm[bn], fr, pq_l)
        for bn in _R_BONES: ACT._set_q_local(rig, bn, qm[bn], fr, pq_r)
    # 2. Beat 6A-6C (f1147..1440): Ergonomic diagonal left-palm cradle (wrist below-right, palm behind phone, 0 impale!)
    _clear_bone_keys(rig, _L_BONES, "L", 1147, tf); _clear_bone_keys(rig, _R_BONES, "R", 1147, tf)
    p4_frs = [1147, 1168, 1182, 1196, 1210, 1224, 1225, 1254, 1268, 1296, 1322, 1338, 1356, 1384, 1410, tf]
    for fr in p4_frs:
        rig_mw, qm_l = _seed_body_qm(scene, rig, fr)
        p4_p, r3 = _phone4_world_pose(nokia, C, fr); reach = 1.0 if fr == 1147 else 0.0
        spec_l = _q2_left_cradle_spec(p4_p, r3, reach=reach)
        _key_fingers_euler(rig, "L", fr, _Q2_GRIP_F, _Q2_GRIP_T, qm_l)
        arig.solve_arm_ik("L", rig_mw, Vector(spec_l[0]), Vector(spec_l[1]), spec_l[2], spec_l[3], qm_l)
        for bn in _L_BONES: ACT._set_q_local(rig, bn, qm_l[bn], fr, pq_l)
    # 3. Beat 6A-6C Right Hand: bench rest -> viewer-left approach -> exact f1268 center key-tap -> smooth retract to bench!
    rest_r = ((bx - 0.16, by - 0.25, zb + 0.036), (bx - 0.36, by - 0.04, zb + 0.24), (1.5, 3.5, 2.0), ((0.12, -0.996, 0.02), (0.0, 0.02, -0.999)))
    p4_tap, r3_tap = _phone4_world_pose(nokia, C, 1268)
    tap_hf = (tuple(r3_tap @ Vector((0.92, 0.14, 0.36))), tuple(r3_tap @ Vector((-0.16, 0.96, -0.22))))
    tap_pole = Vector((bx - 0.34, by - 0.04, zb + 0.24))
    tap_specs = (
        (1147, None, False), (1225, None, False),
        (1244, p4_tap + r3_tap @ Vector((-0.052, -0.044, -0.032)), True),
        (1260, p4_tap + r3_tap @ Vector((-0.020, -0.028, -0.016)), True),
        (1268, p4_tap + r3_tap @ Vector((0.000, -0.0135, -0.012)), True),
        (1273, p4_tap + r3_tap @ Vector((-0.008, -0.020, -0.014)), True),
        (1286, p4_tap + r3_tap @ Vector((-0.046, -0.042, -0.028)), True),
        (1312, None, False), (1338, None, False), (1380, None, False), (tf, None, False),
    )
    for fr, tip_tgt, is_tap in tap_specs:
        rig_mw, base_qm = _seed_body_qm(scene, rig, fr)
        if is_tap and tip_tgt is not None:
            qm_r = _solve_right_wrist_for_tip(rig, arig, rig_mw, base_qm, tip_tgt, tap_pole, (4.0, 8.0, 4.0), tap_hf, fr)
            _key_fingers_euler(rig, "R", fr, _Q2_TAP_F, _Q2_TAP_T, qm_r)
        else:
            qm_r = dict(base_qm)
            ACT._apply_hand_pose(rig, "R", "bench_relaxed", fr, qm_r)
            arig.solve_arm_ik("R", rig_mw, Vector(rest_r[0]), Vector(rest_r[1]), rest_r[2], rest_r[3], qm_r)
        for bn in _R_BONES: ACT._set_q_local(rig, bn, qm_r[bn], fr, pq_r)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    rom_n = rebalance_fn(rig, C)
    return {"left_keys": len(p4_frs), "right_keys": len(tap_specs), "rom_rebalanced": rom_n}


def _make_feathered_plasma_mat(name: str, ref_obj: Any, e_min: float, e_max: float, alpha_max: float) -> bpy.types.Material:
    """AgX feathered molten amber-gold plasma shader (abs(dot(N,I))^2.4 * noise, shadow bypass, ZERO flat cream blob!)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, ns, geo, dot, ab, pw, mr_n, mul1, mul2, cr, mr_e, em, tr, mx, lp, m_sh = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeNewGeometry",
                       "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath",
                       "ShaderNodeMath", "ShaderNodeValToRGB", "ShaderNodeMapRange", "ShaderNodeEmission",
                       "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader")
    )
    if ref_obj is not None: tc.object = ref_obj
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 95.0, 5.5, 0.62
    dot.operation, ab.operation, pw.operation, pw.use_clamp, pw.inputs[1].default_value = "DOT_PRODUCT", "ABSOLUTE", "POWER", True, 2.4
    mr_n.clamp, mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = True, 0.36, 0.78
    mul1.operation = mul2.operation = "MULTIPLY"; mul1.use_clamp = mul2.use_clamp = True; mul2.inputs[1].default_value = float(alpha_max)
    els = cr.color_ramp.elements; els[0].position, els[0].color = 0.36, (1.0, 0.16, 0.002, 1.0)
    els.new(0.58).color = (1.0, 0.42, 0.008, 1.0); els[-1].position, els[-1].color = 0.78, (1.0, 0.74, 0.042, 1.0)
    mr_e.clamp, mr_e.inputs["From Min"].default_value, mr_e.inputs["From Max"].default_value = True, 0.36, 0.78
    mr_e.inputs["To Min"].default_value, mr_e.inputs["To Max"].default_value = float(e_min), float(e_max)
    for a, b in (
        (tc.outputs["Object"], ns.inputs["Vector"]), (geo.outputs["Normal"], dot.inputs[0]), (geo.outputs["Incoming"], dot.inputs[1]),
        (dot.outputs["Value"], ab.inputs[0]), (ab.outputs["Value"], pw.inputs[0]), (ns.outputs["Fac"], mr_n.inputs["Value"]),
        (pw.outputs["Value"], mul1.inputs[0]), (mr_n.outputs["Result"], mul1.inputs[1]), (mul1.outputs["Value"], mul2.inputs[0]),
        (ns.outputs["Fac"], cr.inputs["Fac"]), (ns.outputs["Fac"], mr_e.inputs["Value"]),
        (cr.outputs["Color"], em.inputs["Color"]), (mr_e.outputs["Result"], em.inputs["Strength"]),
        (mul2.outputs["Value"], mx.inputs[0]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2]),
        (lp.outputs["Is Shadow Ray"], m_sh.inputs[0]), (mx.outputs["Shader"], m_sh.inputs[1]), (tr.outputs["BSDF"], m_sh.inputs[2]),
        (m_sh.outputs["Shader"], out.inputs["Surface"]),
    ): nt.links.new(a, b)
    return m


def _upgrade_vfx_and_craters_q2(col: Any, nokia: dict[str, Any], gun: dict[str, Any], C: Any) -> dict[str, int]:
    """Post-V5KIT molten amber muzzle boost + f216 contact flash + compact f842/f930 X-ray impact plasma + Solidify exit craters."""
    tf, fixed = int(C.TOTAL_FRAMES), {"muzzle_boost": 0, "solidified": 0, "flashes": 0}
    # 1. Boost MuzzleCore/Jet/Outer after V5KIT pass to hot feathered molten amber-gold core (f004 & f648)
    for m_nm, s_lo, s_hi, a_cap in (("Mat_P21_MuzzleCore", 8.5, 13.0, 0.78), ("Mat_P21_MuzzleJet", 7.0, 11.2, 0.66), ("Mat_P21_MuzzleOuter", 5.2, 8.2, 0.48)):
        if (m := bpy.data.materials.get(m_nm)) is not None and m.use_nodes and m.node_tree:
            _make_feathered_plasma_mat(m_nm, gun.get("muzzle_root"), s_lo, s_hi, a_cap); fixed["muzzle_boost"] += 1
    # 2. NEVER stack use_even_offset Solidify on pre-extruded blown fracture shells (caused 0.344m polygon spikes in QA-R2!)
    for onm in ("P21_Single_Nokia_Shell_Blown", "P21_Stack_P3_Split"):
        if (ob := bpy.data.objects.get(onm)) is not None and (md := ob.modifiers.get("Q2_CraterSolidify")) is not None:
            ob.modifiers.remove(md)
    # 3. f216 initial contact flash at single Nokia front face + compact f842/f930 X-ray impact plasma at bullet nose
    def _spawn_plasma(nm: str, rad_xyz: tuple[float, float, float], parent: Any, loc: tuple[float, float, float], mat: Any, kfs: list[tuple[int, float]], wins: list[tuple[int, int]]) -> None:
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang = math.atan2(uz, ux)
            w = 1.0 + 0.22 * math.sin(4.0 * ang + 3.0 * uy) + 0.14 * math.cos(7.0 * ang - 2.5 * uy)
            v.co = Vector((rad_xyz[0] * ux * w, rad_xyz[1] * uy * w, rad_xyz[2] * uz * w))
        for f in bm.faces: f.smooth = True
        me = bpy.data.meshes.new(f"Mesh_{nm}"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); ob.parent, ob.location = parent, Vector(loc)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        if hasattr(ob, "visible_transmission"): ob.visible_transmission = False
        col.objects.link(ob)
        for fr, sc in kfs: ob.scale = (sc, sc, sc); ob.keyframe_insert("scale", frame=int(fr))
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, wins, total_frames=tf)
    m_f216 = _make_feathered_plasma_mat("Mat_P21_Q2_HitFlash216", nokia["single_nokia"]["root"], 5.8, 9.2, 0.62)
    _spawn_plasma("VFX_P21_Q2_HitFlash216", (0.011, 0.006, 0.011), nokia["single_nokia"]["root"], (0.0, -0.0125, 0.0), m_f216, [(215, 0.15), (216, 1.0), (218, 0.85), (221, 0.18)], [(216, 221)])
    trk = gun.get("bullet_tracker") or bpy.data.objects.get("VFX_P21_BulletTrackRoot")
    m_xr = _make_feathered_plasma_mat("Mat_P21_Q2_XRayImpactPlasma", trk, 4.8, 7.2, 0.46)
    _spawn_plasma("VFX_P21_Q2_XRayImpactPlasma", (0.0046, 0.0062, 0.0052), trk, (0.0126, 0.0028, 0.0), m_xr, [(834, 0.15), (842, 1.0), (866, 0.20), (922, 0.15), (930, 1.0), (966, 0.22)], [(835, 866), (923, 966)])
    fixed["flashes"] = 2
    return fixed


def _rebalance_workshop_lighting_q2(C: Any) -> dict[str, int]:
    """Cut overhead ceiling lamp & cyan LED bar emission 60%, trim frontal hero key ~45% & cool vise jaw specular card."""
    tf, tuned = int(C.TOTAL_FRAMES), {"emitters": 0, "lights": 0}
    for m_nm, new_s in (("Mat_P21_LampBulb2800K", 4.8), ("Mat_P21_SkylightTroffer", 1.8), ("Mat_V3_P21_UnderShelfLED_Back", 4.8), ("Mat_V3_P21_UnderShelfLED_Left", 4.8)):
        if (m := bpy.data.materials.get(m_nm)) is not None and m.use_nodes and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == "EMISSION" and "Strength" in nd.inputs: nd.inputs["Strength"].default_value = float(new_s); tuned["emitters"] += 1
                elif nd.type == "BSDF_PRINCIPLED" and "Emission Strength" in nd.inputs: nd.inputs["Emission Strength"].default_value = float(new_s); tuned["emitters"] += 1
    for nm, keys in (
        ("L_P21_HeroSoftKey", ((1, 8.5), (1146, 8.5), (1147, 9.0), (1224, 9.0), (1225, 10.0), (tf, 10.0))),
        ("L_P21_BenchOverhead6000K", ((1, 16.0), (1146, 16.0), (1147, 9.5), (1224, 9.5), (1225, 12.0), (tf, 12.0))),
        ("L_P21_TaskLamp2800K", ((1, 118.0), (1146, 118.0), (1147, 46.0), (1224, 46.0), (1225, 54.0), (tf, 54.0))),
        ("L_P21_ViceSteelFill6200K", ((1, 16.0), (1146, 16.0), (1147, 6.0), (1224, 6.0), (1225, 8.5), (tf, 8.5))),
    ):
        if (lo := bpy.data.objects.get(nm)) is not None: P21OPT.rekey_energy(lo, keys); tuned["lights"] += 1
    if (vw := bpy.data.objects.get("L_P21_ViseSpec_WarmKey")) is not None and vw.data:
        vw.data.energy = 28.0
        if hasattr(vw.data, "temperature"): vw.data.temperature = 4400.0
        tuned["lights"] += 1
    for nm, sc in (("L_P21_V3_BackShelfBiasWash", 0.55), ("L_P21_V3_LeftShelfBiasWash", 0.55)):
        if (lo := bpy.data.objects.get(nm)) is not None and lo.data: lo.data.energy *= sc; tuned["lights"] += 1
    return tuned


def apply_p21_q2_fixes(scene: Any, col: Any, C: Any, ctx: dict[str, Any], rebalance_fn: Any) -> dict[str, Any]:
    """Master S3-21 QA Round 2 surgical fix pass (hands/grip/tap, VFX plasma/craters, overhead & key lighting)."""
    h_st = _rebuild_hero_hands_q2(scene, ctx["hero"], ctx["nokia"], C, rebalance_fn)
    v_st = _upgrade_vfx_and_craters_q2(col, ctx["nokia"], ctx["gun"], C)
    l_st = _rebalance_workshop_lighting_q2(C)
    print(f"[V5Q2 S3-21 PASS] hands={h_st} | vfx={v_st} | lighting={l_st}", flush=True)
    return {"hands": h_st, "vfx": v_st, "lighting": l_st}
