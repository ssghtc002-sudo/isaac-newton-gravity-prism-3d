#!/usr/bin/env python3
"""probe_p12_v5.py — Fast (<3s) Headless Blender 5.3 Read-Only V5 QA Probe for S3-12 Pillows (<= 300L, ZERO render)."""
from __future__ import annotations
import argparse, json, math, sys, time
from pathlib import Path
from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
[sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import p12_contract as C, studio_animation as SA  # noqa: E402

_P1_FRAMES = (90, 120, 160, 200, 480, 510, 554, 594, 974, 1050, 1098, 1134, 1150, 1182, 1208, 1296, 1326, 1350, 1410)
_P3_TARGETS = ((120, "Hero_P12_SinglePillow"), (450, "Hero_P12_SinglePillow"), (1098, "Hero_P12_StackPillow_07"), (1350, "Prop_P12_Duvet"))
_P5_BEATS = ("1B_BED_PANIC_SINGLE", "1C_PILLOW_EXIT_HEAD", "3_SEVEN_PILLOW_STACK", "5_BULGE_MACRO", "6A_STARE_BULGE", "6C_DUVET_SLEEP")
_P5_BONES = ("head", "neck01", "jaw", "eye.L", "eye.R", "wrist.L", "wrist.R")
_SHAFT_TOKS = ("shaft", "gobo", "moonbeam", "moon_beam", "sunbeam", "sun_beam", "windowportal", "window_portal")
_SHAFT_EXACT = {"l_p12_moonrim", "l_p12_moon_rim", "l_p12_moonlight"}
_RAY_IGNORE = ("shaft", "dustmote", "smoke", "puff", "feather", "tuft", "mach", "shimmer", "rewind", "volume", "meniscus", "lash", "brow", "hair", "stubble", "high-poly")
_has_anim = lambda d: bool((ad := getattr(d, "animation_data", None)) and (ad.action or ad.drivers))
_dead_light = lambda o: bool(o.hide_render and o.data.energy <= 1e-6 and not _has_anim(o) and not _has_anim(o.data))
_q_ang_deg = lambda a, b: math.degrees(2.0 * math.acos(min(1.0, abs(float(a.dot(b))))))

def _walk_nodes(nt: Any, seen: set[int] | None = None) -> list[Any]:
    if nt is None or (ptr := int(nt.as_pointer())) in (seen := set() if seen is None else seen): return []
    seen.add(ptr); out = list(nt.nodes)
    for nd in list(nt.nodes):
        if nd.type == "GROUP" and getattr(nd, "node_tree", None): out.extend(_walk_nodes(nd.node_tree, seen))
    return out
def _z_bounds(ob: Any, deps: Any) -> tuple[float, float] | None:
    ev = ob.evaluated_get(deps)
    if ev is None or not getattr(ev, "bound_box", None): return None
    zs = [(ev.matrix_world @ Vector(c)).z for c in ev.bound_box]
    return (min(zs), max(zs)) if zs else None
def _eval_q(fcs: list[Any], fr: float) -> Quaternion:
    q = Quaternion((fcs[0].evaluate(fr), fcs[1].evaluate(fr), fcs[2].evaluate(fr), fcs[3].evaluate(fr)))
    return q.normalized() if q.magnitude > 1e-8 else Quaternion((1.0, 0.0, 0.0, 0.0))
def _is_inside_bvh(bvh: BVHTree, pt: Vector) -> bool:
    hits, origin, d = 0, pt.copy(), Vector((0.831, 0.417, 0.369)).normalized()
    for _ in range(12):
        if (loc := bvh.ray_cast(origin, d)[0]) is None: break
        hits += 1; origin = loc + d * 1e-4
    return (hits % 2) == 1
def _signed_dist_mm(bvh: BVHTree, pw: Vector, pl: Vector, mw: Any, inv_t3: Any) -> float | None:
    loc_l, nrm_l, _, _ = bvh.find_nearest(pl)
    if loc_l is None: return None
    diff = pw - (mw @ loc_l); dw = diff.length
    return (dw if diff.dot(inv_t3 @ nrm_l) >= 0.0 or not _is_inside_bvh(bvh, pl) else -dw) * 1000.0

def _probe_p1_p2_p5(scene: Any, rig: Any) -> dict[str, dict[str, Any]]:
    if rig is None:
        err = {"passed": False, "fails": ["Hero armature missing"]}
        return {"P1_wrist_forearm_rom": err, "P2_ik_quat_continuity": err, "P5_anti_freeze": err}
    cuts, tf, fps = set(int(x) for x in C.HARD_CUT_PRE_FRAMES), int(C.TOTAL_FRAMES), float(C.FPS)
    ad, raw_fc = getattr(rig, "animation_data", None), {}
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            dp = getattr(fc, "data_path", "")
            if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'):
                raw_fc.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    qmap = {bn: [d[i] for i in range(4)] for bn, d in raw_fc.items() if len(d) == 4}
    p2_fails: list[str] = []
    for bn, fcs in qmap.items():
        prev = _eval_q(fcs, 1.0)
        for fr in range(2, tf + 1):
            cur = _eval_q(fcs, float(fr))
            if (fr - 1) not in cuts and ((ang := _q_ang_deg(prev, cur)) > 90.0 or prev.dot(cur) < -0.1):
                p2_fails.append(f"f={fr-1}->{fr} {bn} ang={ang:.1f}deg dot={prev.dot(cur):+.2f}")
                if len(p2_fails) >= 12: break
            prev = cur
        if len(p2_fails) >= 12: break
    p5_fails, min_rms, mon = [], 999.0, [b for b in _P5_BONES if b in qmap]
    for bname in _P5_BEATS:
        b0, b1 = (int(x) for x in C.BEATS[bname]); win = min(int(round(2.0 * fps)), max(2, b1 - b0))
        for w0 in sorted(set(range(b0, max(b0, b1 - win) + 1, 20)) | {max(b0, b1 - win)}):
            w1 = min(b1, w0 + win)
            sq = sum(max((_q_ang_deg(_eval_q(qmap[b], float(fr)), _eval_q(qmap[b], float(fr + 1))) * fps for b in mon), default=0.0) ** 2 for fr in range(w0, w1))
            rms = math.sqrt(sq / max(1, w1 - w0)); min_rms = min(min_rms, rms)
            if rms < 0.15: p5_fails.append(f"{bname} f={w0}..{w1} rms={rms:.3f}deg/s < 0.15")
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o != rig and not o.hide_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    p1_fails, max_fe, min_tw, max_tw, max_reach = [], 0.0, 9.0, -9.0, 0.0
    try:
        arm_lens = {s: (bl.head_local - bu.head_local).length + (bw.head_local - bl.head_local).length
                    for s in ("L", "R") if (bu := rig.data.bones.get(f"upperarm01.{s}")) and (bl := rig.data.bones.get(f"lowerarm01.{s}")) and (bw := rig.data.bones.get(f"wrist.{s}"))}
        for fr in _P1_FRAMES:
            scene.frame_set(fr)
            for s in ("L", "R"):
                pw, pl2, pu = rig.pose.bones.get(f"wrist.{s}"), rig.pose.bones.get(f"lowerarm02.{s}"), rig.pose.bones.get(f"upperarm01.{s}")
                if pw and pu and s in arm_lens:
                    rch = (pw.head - pu.head).length / max(1e-5, arm_lens[s]); max_reach = max(max_reach, rch)
                    if rch > 0.996: p2_fails.append(f"f={fr} arm.{s} IK reach={rch:.4f} > 0.995")
                if pw is None or pl2 is None: continue
                ew, el2 = pw.matrix_basis.to_quaternion().to_euler("YXZ"), pl2.matrix_basis.to_quaternion().to_euler("YXZ")
                fe = abs(math.degrees(ew.x)); max_fe = max(max_fe, fe)
                if fe > 45.0: p1_fails.append(f"f={fr} wrist.{s} |FE|={fe:.1f}deg > 45.0")
                tw_l2, tw_w = math.degrees(el2.y), math.degrees(ew.y); tw_tot = tw_l2 + tw_w
                if abs(tw_tot) >= 12.0 or abs(tw_w) >= 15.0:
                    ratio = tw_l2 / (tw_tot if abs(tw_tot) >= 1e-4 else (abs(tw_l2) + abs(tw_w)))
                    min_tw, max_tw = min(min_tw, ratio), max(max_tw, ratio)
                    if not (0.45 <= ratio <= 0.75): p1_fails.append(f"f={fr} lowerarm02.{s} ratio={ratio:.2f} !in [0.45,0.75] (lo2={tw_l2:+.1f} w={tw_w:+.1f})")
    finally:
        for o, hv in saved_hv: o.hide_viewport = hv
    return {
        "P1_wrist_forearm_rom": {"passed": not p1_fails, "max_fe_deg": round(max_fe, 2), "twist_ratio_rng": [round(min_tw, 3), round(max_tw, 3)], "fails": p1_fails[:12]},
        "P2_ik_quat_continuity": {"passed": not p2_fails, "max_ik_reach": round(max_reach, 4), "fails": p2_fails[:12]},
        "P5_anti_freeze": {"passed": not p5_fails, "min_rms_deg_s": round(min_rms, 3), "fails": p5_fails[:12]},
    }

def _probe_p3_bvh(scene: Any, rig: Any, body: Any, shirt: Any) -> dict[str, Any]:
    if body is None: return {"passed": False, "fails": ["Hero body mesh missing"]}
    hand_g = {g.index for g in body.vertex_groups if any(k in g.name.lower() for k in ("finger", "metacarpal", "hand", "thumb"))}
    keep = {rig, body, shirt} | {bpy.data.objects.get(pn) for _, pn in _P3_TARGETS}
    for ob in list(keep):
        while ob is not None and ob.parent is not None: keep.add(ob.parent); ob = ob.parent
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and not o.hide_viewport]
    saved_ss = [(m, m.show_viewport) for o in keep if o for m in getattr(o, "modifiers", ()) if m.type in ("SUBSURF", "CORRECTIVE_SMOOTH") and m.show_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    for m, _ in saved_ss: m.show_viewport = False
    fails, worst_hand_mm, worst_cloth_mm = [], 999.0, 999.0
    try:
        for fr, pname in _P3_TARGETS:
            scene.frame_set(fr); deps = bpy.context.evaluated_depsgraph_get()
            bev = body.evaluated_get(deps); bm = bev.to_mesh(preserve_all_data_layers=True, depsgraph=deps)
            bmw, binv = bev.matrix_world, bev.matrix_world.inverted(); binv_t3 = binv.transposed().to_3x3()
            try:
                if (prop := bpy.data.objects.get(pname)) is not None and not prop.hide_render and len(bm.vertices):
                    pev = prop.evaluated_get(deps); pmw, pinv, bvh_p = pev.matrix_world, pev.matrix_world.inverted(), BVHTree.FromObject(prop, deps)
                    pinv_t3 = pinv.transposed().to_3x3()
                    co = np.empty(len(bm.vertices) * 3, dtype=np.float32); bm.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
                    m_bp = np.array(pinv @ bmw, dtype=np.float32); pl_all = co @ m_bp[:3, :3].T + m_bp[:3, 3]
                    bmin = np.array([min(c[i] for c in pev.bound_box) - 0.05 for i in range(3)], dtype=np.float32)
                    bmax = np.array([max(c[i] for c in pev.bound_box) + 0.05 for i in range(3)], dtype=np.float32)
                    pen_mm = 999.0
                    for vi in np.flatnonzero(np.all((pl_all >= bmin) & (pl_all <= bmax), axis=1))[::2]:
                        v = bm.vertices[int(vi)]
                        if sum(g.weight for g in v.groups if g.group in hand_g) <= 0.35: continue
                        pw = bmw @ v.co
                        if (sd := _signed_dist_mm(bvh_p, pw, pinv @ pw, pmw, pinv_t3)) is not None: pen_mm = min(pen_mm, sd)
                    if pen_mm < 900.0:
                        worst_hand_mm = min(worst_hand_mm, pen_mm)
                        if pen_mm < -2.5: fails.append(f"f={fr} hand_vs_{pname} pen={pen_mm:+.2f}mm < -2.5mm")
                if shirt is not None and not shirt.hide_render:
                    sev = shirt.evaluated_get(deps); sm = sev.to_mesh(); smw, bvh_b = sev.matrix_world, BVHTree.FromObject(body, deps)
                    try:
                        clears = [sd for vi in range(0, len(sm.vertices), 12) if (sd := _signed_dist_mm(bvh_b, (pw := smw @ sm.vertices[vi].co), binv @ pw, bmw, binv_t3)) is not None and abs(sd) < 45.0]
                        if clears:
                            clears.sort(); p05 = clears[max(0, int(0.05 * len(clears)))]; worst_cloth_mm = min(worst_cloth_mm, p05)
                            if p05 < 0.8: fails.append(f"f={fr} cloth_over_skin p05={p05:+.2f}mm < +0.8mm")
                    finally: sev.to_mesh_clear()
            finally: bev.to_mesh_clear()
    finally:
        for m, sv in saved_ss: m.show_viewport = sv
        for o, hv in saved_hv: o.hide_viewport = hv
    return {"passed": not fails, "worst_hand_mm": round(worst_hand_mm, 2), "worst_cloth_p05_mm": round(worst_cloth_mm, 2), "fails": fails}

def _probe_p4_grounding(scene: Any, deps: Any) -> dict[str, Any]:
    _ = scene; fails, checked = [], 0
    fl, ns_top = bpy.data.objects.get("Env_P12_Floor"), bpy.data.objects.get("Prop_P12_NightstandTop")
    z_fl = z[1] if (fl and (z := _z_bounds(fl, deps))) else 0.0
    z_ns = z[1] if (ns_top and (z := _z_bounds(ns_top, deps))) else 0.580
    def _chk(name: str, tgt_z: float) -> None:
        nonlocal checked
        if (ob := bpy.data.objects.get(name)) is None or ob.hide_render or (zb := _z_bounds(ob, deps)) is None: return
        checked += 1
        if abs(zb[0] - tgt_z) > 0.005: fails.append(f"{name} min_z={zb[0]:.4f} vs {tgt_z:.4f} ({(zb[0]-tgt_z)*1000:+.1f}mm)")
    for nm in ("Prop_P12_BedLegFL", "Prop_P12_BedLegFR", "Prop_P12_HeadboardPostL", "Prop_P12_HeadboardPostR", "Prop_P12_NightstandHW"): _chk(nm, z_fl)
    for nm in ("Prop_P12_LampBase", "Prop_P12_NightstandBook_01"): _chk(nm, z_ns)
    if (clk := bpy.data.objects.get("V4_P12_Clock314_Asset")) is not None:
        czs = [zb[0] for c in clk.children_recursive if c.type == "MESH" and not c.hide_render and (zb := _z_bounds(c, deps))]
        if czs:
            checked += 1
            if abs(min(czs) - z_ns) > 0.005: fails.append(f"Clock314 min_z={min(czs):.4f} vs {z_ns:.4f} ({(min(czs)-z_ns)*1000:+.1f}mm)")
    if (rest := next((ob for n in ("V4_RansomRest_Base", "Prop_P12_BallisticRest") if (ob := bpy.data.objects.get(n)) and not ob.hide_render), None)) and (zb := _z_bounds(rest, deps)):
        checked += 1; anc = bpy.data.objects.get("V4_RansomRest_Anchor")
        z_ref = za[1] if (anc and not anc.hide_render and (za := _z_bounds(anc, deps))) else z_fl
        if abs(zb[0] - z_fl) > 0.005 and abs(zb[0] - z_ref) > 0.005: fails.append(f"{rest.name} min_z={zb[0]:.4f} floating (ref={z_ref:.4f})")
    return {"passed": not fails, "checked": checked, "fails": fails}

def _probe_shaders_curves_lights(scene: Any, deps: Any, hero: dict[str, Any]) -> dict[str, dict[str, Any]]:
    c_fails, min_r = [], 1.0
    for ob in bpy.data.objects:
        if ob.type != "CURVES" or (ob.hide_render and not _has_anim(ob)): continue
        for tag, dat in (("base", ob.data), ("eval", ob.evaluated_get(deps).data)):
            if not dat or not (ra := dat.attributes.get("radius")) or not len(ra.data): continue
            arr = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", arr)
            mn, bad = float(np.min(arr)), int(np.sum(arr < 1.2e-5)); min_r = min(min_r, mn)
            if bad > 0: c_fails.append(f"{ob.name}[{tag}]: {bad} pts r<1.2e-5 (min={mn:.2e})")
    used_mats: dict[str, tuple[Any, list[str]]] = {}
    for ob in scene.objects:
        if ob.type in ("MESH", "CURVES", "CURVE", "FONT") and not (ob.hide_render and not _has_anim(ob)):
            for sl in ob.material_slots:
                if sl.material and sl.material.use_nodes and sl.material.node_tree and not sl.material.name.startswith("Mat_P12_Animatic_"):
                    used_mats.setdefault(sl.material.name, (sl.material, []))[1].append(ob.name)
    aniso_f, midm_f, em_f, envdr_f, eyes_ob = [], [], [], [], hero.get("eyes")
    eye_mats = {m.name for m in (eyes_ob.data.materials if (eyes_ob and eyes_ob.data) else ()) if m}
    for mn, (mat, owners) in used_mats.items():
        is_ex = mn in eye_mats or mn == "Mat_P12_XRay_CottonChamber" or "high-poly" in mn.lower()
        is_env = any(o.startswith("Env_") for o in owners) and not any(k in mn.lower() for k in ("glass", "sky", "moon", "curtain", "brass", "bronze"))
        for nd in _walk_nodes(mat.node_tree):
            if nd.type == "BSDF_PRINCIPLED":
                an, tg, mt = nd.inputs.get("Anisotropic"), nd.inputs.get("Tangent"), nd.inputs.get("Metallic")
                if an and (an.is_linked or float(an.default_value) > 0.1) and (tg is None or not tg.is_linked): aniso_f.append(f"{mn}.{nd.name}: Aniso={an.default_value:.2f} unlinked Tangent")
                if mt and not mt.is_linked and 0.15 < float(mt.default_value) < 0.80: midm_f.append(f"{mn}({owners[0]}): Metallic={mt.default_value:.2f} unmasked")
                if is_ex and (es := nd.inputs.get("Emission Strength")) and (es.is_linked or float(es.default_value) > 1e-4): em_f.append(f"{mn}.{nd.name}: fake Emission={es.default_value:.3f}")
                if is_env and (not mt or mt.is_linked or float(mt.default_value) <= 0.5) and (not (tr := nd.inputs.get("Transmission Weight")) or float(tr.default_value) <= 0.2):
                    if (dr := nd.inputs.get("Diffuse Roughness")) and not dr.is_linked and float(dr.default_value) < 0.5: envdr_f.append(f"{mn}({owners[0]}): DiffuseRough={dr.default_value:.2f}<0.5")
            elif is_ex and nd.type == "EMISSION" and nd.outputs["Emission"].is_linked and (si := nd.inputs.get("Strength")) and (si.is_linked or float(si.default_value) > 1e-4):
                em_f.append(f"{mn}.{nd.name}: Emission node={si.default_value:.3f}")
    shafts = [o.name for o in scene.objects if o.type == "MESH" and not (o.hide_render and not _has_anim(o)) and "smoke" not in o.name.lower() and ("shaft" in o.name.lower() or any(m and m.node_tree and any(n.type in ("VOLUME_PRINCIPLED", "VOLUME_SCATTER") for n in m.node_tree.nodes) for m in (o.data.materials if o.data else ())))]
    vol_f = [f"{lo.name} visible_volume_scatter=True" for lo in scene.objects if shafts and lo.type == "LIGHT" and not _dead_light(lo) and not (lo.name.lower() in _SHAFT_EXACT or any(t in lo.name.lower() for t in _SHAFT_TOKS)) and getattr(lo, "visible_volume_scatter", False)]
    eye_ls = [lo for lo in scene.objects if lo.type == "LIGHT" and not _dead_light(lo) and ("catchlight" in lo.name.lower() or ("eye" in lo.name.lower() and "xray" not in lo.name.lower()) or (hasattr(lo, "light_linking") and lo.light_linking.receiver_collection and "eye" in lo.light_linking.receiver_collection.name.lower()))]
    cl_f = ([] if len(eye_ls) == 1 else [f"active_eye_catchlights={len(eye_ls)}!=1 ({[o.name for o in eye_ls]})"]) + [f"{lo.name}: {lo.data.type}/{getattr(lo.data,'shape','')}!=AREA/DISK" for lo in eye_ls if lo.data.type != "AREA" or getattr(lo.data, "shape", "") != "DISK"]
    return {
        "S1_curves_radius": {"passed": not c_fails, "min_radius": float(f"{min_r:.2e}"), "fails": c_fails[:10]},
        "S2_aniso_tangent": {"passed": not aniso_f, "fails": aniso_f[:10]}, "S3_mid_metal": {"passed": not midm_f, "fails": midm_f[:10]},
        "S4_fake_emission": {"passed": not em_f, "fails": em_f[:10]}, "S5_env_diff_rough": {"passed": not envdr_f, "fails": envdr_f[:10]},
        "S6_volume_scatter": {"passed": not vol_f, "shafts": shafts, "fails": vol_f[:12]},
        "S7_disk_catchlight": {"passed": not cl_f, "lights": [(o.name, getattr(o.data, "shape", "")) for o in eye_ls], "fails": cl_f},
    }

def _probe_cycles_and_optics(scene: Any, rig: Any) -> dict[str, dict[str, Any]]:
    cam, cyc, rnd = scene.camera, scene.cycles, scene.render
    c_fails = [f"{lbl}={got!r}!={exp!r}" for lbl, got, exp in (
        ("cam.sensor_fit", getattr(cam.data, "sensor_fit", None) if cam else None, "VERTICAL"), ("use_persistent_data", getattr(rnd, "use_persistent_data", None), True),
        ("use_animated_seed", getattr(cyc, "use_animated_seed", None), True), ("volume_biased", getattr(cyc, "volume_biased", None), True),
        ("denoising_use_gpu", getattr(cyc, "denoising_use_gpu", None), True), ("denoising_quality", getattr(cyc, "denoising_quality", None), "HIGH"),
        ("pixel_filter_type", getattr(cyc, "pixel_filter_type", None), "BLACKMAN_HARRIS"),
    ) if got != exp]
    def _eye_mid() -> Vector:
        el, er = (rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")) if rig else (None, None)
        return 0.5 * ((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) if (el and er) else Vector(C.HERO_EYES_WORLD)
    probes = (
        (4, "1A_glock", lambda: Vector((0.0, C.Y_MUZZLE - 0.05, C.Z_LINE)), ("goyal", "glock", "bullet", "ransom", "shooter")),
        (42, "1A_bcam", lambda: Vector(C.bullet_pos_at(42.0)), ("bullet", "goyal", "glock")), (120, "1B_face", _eye_mid, ("hero_driver", "goyal", "body", "eye")),
        (296, "1C_face", _eye_mid, ("hero_driver", "goyal", "body", "eye", "singlepillow")), (534, "3_stack", _eye_mid, ("hero_driver", "goyal", "body", "eye")),
        (664, "4A_bcam", lambda: Vector(C.bullet_pos_at(664.0)), ("bullet", "goyal", "glock")), (796, "4B_xray", lambda: Vector(C.bullet_pos_at(796.0)), ("bullet", "xray", "stackpillow", "snowball", "cotton")),
        (1098, "5_bulge", lambda: Vector((0.0, C.Y_BULLET_STOP, C.Z_LINE)), ("stackpillow_07", "bullet", "hero_driver", "goyal")),
        (1150, "6A_stare", _eye_mid, ("hero_driver", "goyal", "body", "eye")), (1248, "6B_clock", lambda: Vector(C.CLOCK_FACE_CENTER), ("clock", "alarm", "display", "digital")),
        (1350, "6C_sleep", _eye_mid, ("hero_driver", "goyal", "body", "eye", "duvet")),
    )
    saved_cv = [(o, o.hide_viewport) for o in bpy.data.objects if not o.hide_viewport and (o.type == "CURVES" or any(t in o.name.lower() for t in _RAY_IGNORE + ("jeans", "teeth", "tongue", "spline", "pockets", "scalp")))]
    saved_md = [(m, m.show_viewport) for o in bpy.data.objects for m in getattr(o, "modifiers", ()) if m.type in ("SUBSURF", "CORRECTIVE_SMOOTH", "SOLIDIFY", "DISPLACE", "MASK") and m.show_viewport]
    for o, _ in saved_cv: o.hide_viewport = True
    for m, _ in saved_md: m.show_viewport = False
    opt_fails, max_foc_pct = [], 0.0
    try:
        for fr, tag, tgt_fn, allow_toks in probes:
            scene.frame_set(fr); deps = bpy.context.evaluated_depsgraph_get()
            c_loc, tgt = cam.matrix_world.translation.copy(), tgt_fn(); vec = tgt - c_loc; dist = vec.length
            if dist < 0.02: opt_fails.append(f"f={fr}({tag}) cam on target"); continue
            d_dir, origin, rem = vec.normalized(), c_loc + vec.normalized() * 0.02, dist - 0.04
            for _ in range(8):
                if rem <= 0.03: break
                ok, hloc, _, _, hob, _ = scene.ray_cast(deps, origin, d_dir, distance=rem)
                if not ok or hob is None: break
                hl = hob.name.lower()
                if any(t in hl for t in allow_toks) or any(t in hl for t in _RAY_IGNORE) or hob.hide_render:
                    step = (hloc - origin).length + 0.008; origin += d_dir * step; rem -= step; continue
                opt_fails.append(f"f={fr}({tag}) occluded by {hob.name} @ {(hloc-c_loc).length:.2f}m (hero={dist:.2f}m)"); break
            fdist = float(cam.data.dof.focus_distance); foc_pct = abs(fdist - dist) / max(0.05, dist) * 100.0; max_foc_pct = max(max_foc_pct, foc_pct)
            if foc_pct > 12.0: opt_fails.append(f"f={fr}({tag}) focus={fdist:.3f}m vs hero={dist:.3f}m ({foc_pct:.1f}%>12%)")
    finally:
        for m, sv in saved_md: m.show_viewport = sv
        for o, hv in saved_cv: o.hide_viewport = hv
    return {"C1_cycles53_lock": {"passed": not c_fails, "fails": c_fails}, "C2_raycast_focus": {"passed": not opt_fails, "max_focus_err_pct": round(max_foc_pct, 2), "fails": opt_fails}}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=""); ap.add_argument("--samples", type=int, default=16); ap.add_argument("--json-out", default="")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []); t_b0 = time.perf_counter()
    if args.blend:
        bpy.ops.wm.open_mainfile(filepath=args.blend); scene = bpy.context.scene
        rig = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
        body = next((o for o in bpy.data.objects if o.type == "MESH" and "driver_body" in o.name.lower()), None)
        shirt = next((o for o in bpy.data.objects if o.type == "MESH" and "shirt" in o.name.lower() and "under" not in o.name.lower()), None)
        hero = {"rig": rig, "body": body, "eyes": next((o for o in bpy.data.objects if o.type == "MESH" and "high-poly" in o.name.lower()), None), "parts": {"shirt": shirt}}
    else:
        import build_pillows_scene  # noqa: E402
        built = build_pillows_scene.build_scene(samples=args.samples, scale_pct=100, use_8bit=True, animatic=False, engine="CYCLES")
        scene, hero = built["scene"], built["hero"]; rig, body, shirt = hero["rig"], hero["body"], (hero.get("parts") or {}).get("shirt")
    build_s, t_p0 = time.perf_counter() - t_b0, time.perf_counter()
    scene.frame_set(1); deps1 = bpy.context.evaluated_depsgraph_get()
    p4_g, sh_g = _probe_p4_grounding(scene, deps1), _probe_shaders_curves_lights(scene, deps1, hero)
    gates: dict[str, dict[str, Any]] = {**_probe_p1_p2_p5(scene, rig), "P3_bvh_hand_cloth": _probe_p3_bvh(scene, rig, body, shirt), "P4_grounding": p4_g, **sh_g, **_probe_cycles_and_optics(scene, rig)}
    probe_s, passed = time.perf_counter() - t_p0, all(g["passed"] for g in gates.values())
    report = {"slug": C.SLUG, "passed": passed, "build_s": round(build_s, 2), "probe_s": round(probe_s, 3), "gates": gates}
    bar = "=" * 96
    print(f"\n{bar}\nS3-12 V5 AUTOMATED 3D QA PROBE — {C.SLUG} | build={build_s:.2f}s probe={probe_s:.3f}s\n{bar}")
    for k, g in gates.items(): print(f"  [{'PASS' if g['passed'] else 'FAIL'}] {k:22s} | {'OK' if not g.get('fails') else '; '.join(g['fails'][:3])}")
    print(f"{bar}\nOVERALL: {'PASS (0 P0/P1)' if passed else 'FAIL'} | {sum(g['passed'] for g in gates.values())}/{len(gates)} gates passed\n{bar}\n--- PROBE_P12_V5_JSON ---\n{json.dumps(report, indent=2)}")
    if args.json_out: Path(args.json_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if passed else 1

if __name__ == "__main__": raise SystemExit(main())
