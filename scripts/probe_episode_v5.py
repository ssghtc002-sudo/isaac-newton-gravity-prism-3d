#!/usr/bin/env python3
"""probe_episode_v5.py — Generalized (<4s) Headless Blender 5.3 Read-Only 14-Gate V5 QA Probe (S3-12..S3-21, <=340L)."""
from __future__ import annotations
import argparse, importlib, importlib.util, inspect, json, math, sys, time
from pathlib import Path
from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]
from mathutils import Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_REPO = Path(__file__).resolve().parents[1]
for _p in (_REPO / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # noqa: E402

_P5_BONES = ("head", "neck01", "spine01", "spine02", "spine03", "chest", "jaw", "eye.L", "eye.R", "wrist.L", "wrist.R")
_P5_SKIP = ("glock", "rifle_blast", "bullet_cam", "bullet_flight", "mach_bullet", "xray", "rewind", "clock", "boot_macro", "pcb_shred", "seven_ten", "halves_roll")
_SHAFT_TOKS = ("shaft", "gobo", "beam", "moonbeam", "moon_beam", "sunbeam", "sun_beam", "windowportal", "window_portal", "moonrim", "moon_rim", "moonlight", "sunkey", "sun_key", "volumetric")
_VFX_TOKS = ("vfx", "muzzle", "flash", "spark", "ember", "fire", "flame", "smoke", "plasma", "tracer", "glow", "led", "lamp", "bulb", "neon", "screen", "lcd", "display", "clock", "score", "keyboard", "kbd", "sky", "moon", "sun", "star", "laser", "lens", "ring", "shock", "mach", "shimmer", "rewind", "steam", "mist", "halo", "light", "portal", "window", "phone", "laptop", "emit", "backlit", "heat", "molten", "char", "ash")
_ENV_NON_MATTE = ("glass", "sky", "moon", "water", "mirror", "brass", "bronze", "chrome", "steel", "gold", "copper", "alum", "metal", "neon", "led", "screen", "lamp", "bulb", "emiss", "curtain", "lacquer", "lane", "oil", "tile_gloss")
_RAY_IGN = ("shaft", "dustmote", "smoke", "puff", "feather", "tuft", "mach", "shimmer", "rewind", "volume", "meniscus", "lash", "brow", "hair", "stubble", "high-poly", "sky", "dome", "backdrop", "cyclorama", "mist", "spray", "droplet", "vapor", "steam", "flash", "spark", "lens", "xray", "glass", "window", "portal", "curtain")
_FURN_INC = ("leg", "post", "foot", "base", "stand", "pedestal", "plinth", "nightstand", "credenza", "cabinet", "workbench", "table", "bench", "desk", "safe", "ladder", "chair", "stool")
_FURN_EXC = ("footboard", "headboardmid", "slat", "body", "mid", "top", "plank", "bolt", "tie", "apron", "rail", "inlay", "drawer", "knob", "shade", "bulb", "trim", "molding", "crown", "wall", "ceiling", "shelf", "frame", "art", "sign", "poster", "cable", "cord", "handle", "strap", "latch", "hinge", "glass", "baize", "cloth", "pillow", "mattress", "duvet", "clock", "lamp", "light", "screen", "keyboard", "book", "can", "bar", "card", "chip", "ball", "pin", "sand", "brick", "nokia", "phone", "laptop", "gun", "glock", "bullet", "ransom", "rest", "hero", "driver", "cross", "panel", "back", "seat", "cushion", "door", "lid", "cover", "ring")
_CARD_DIRS = (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1)))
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
    return (min(zs), max(zs)) if zs and all(math.isfinite(z) for z in zs) else None

def _eval_q(fcs: list[Any], fr: float) -> tuple[Quaternion | None, bool]:
    vals = [float(fcs[i].evaluate(fr)) for i in range(4)]
    if not all(math.isfinite(v) for v in vals): return None, False
    q = Quaternion(vals)
    return (q.normalized() if q.magnitude > 1e-8 else Quaternion((1.0, 0.0, 0.0, 0.0))), True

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

def _is_opaque_mat(mat: Any) -> bool:
    if mat is None or not mat.use_nodes or not mat.node_tree: return True
    nds = _walk_nodes(mat.node_tree)
    if any(n.type in ("VOLUME_PRINCIPLED", "VOLUME_SCATTER") for n in nds) and not any(n.type == "BSDF_PRINCIPLED" for n in nds): return False
    bs = [n for n in nds if n.type == "BSDF_PRINCIPLED"]
    if not bs: return not any(n.type in ("BSDF_TRANSPARENT", "BSDF_GLASS", "BSDF_REFRACTION") for n in nds)
    return not any(((al := b.inputs.get("Alpha")) and not al.is_linked and float(al.default_value) < 0.9) or ((tr := b.inputs.get("Transmission Weight")) and not tr.is_linked and float(tr.default_value) > 0.25) for b in bs)

def _in_cam_frustum(scene: Any, cam: Any, pt: Vector) -> bool:
    if cam is None: return True
    co = world_to_camera_view(scene, cam, pt)
    return bool(co.z > 0.08 and -0.15 <= co.x <= 1.15 and -0.15 <= co.y <= 1.15)

def _load_contract(ep_src: Path) -> Any:
    cands = sorted(p for p in ep_src.glob("*_contract.py") if not p.name.startswith("verify_")) if ep_src.is_dir() else []
    if not cands: return None
    spec = importlib.util.spec_from_file_location(cands[0].stem, str(cands[0]))
    if spec is None or spec.loader is None: return None
    mod = importlib.util.module_from_spec(spec); sys.modules[cands[0].stem] = mod; spec.loader.exec_module(mod)
    return mod

def _discover_hero(built: dict[str, Any] | None) -> dict[str, Any]:
    h = (built.get("hero") if isinstance(built, dict) else None) or {}
    rig = h.get("rig") or next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    body = h.get("body") or next((o for o in bpy.data.objects if o.type == "MESH" and ("driver_body" in o.name.lower() or ("hero" in o.name.lower() and "body" in o.name.lower()))), None)
    eyes = h.get("eyes") or next((o for o in bpy.data.objects if o.type == "MESH" and "high-poly" in o.name.lower()), None)
    parts = dict(h.get("parts") or {})
    if not parts.get("shirt"):
        parts["shirt"] = next((o for o in bpy.data.objects if o.type == "MESH" and any(k in o.name.lower() for k in ("shirt", "tshirt", "hoodie", "jacket", "sweater", "polo")) and "under" not in o.name.lower() and not o.name.startswith(("Env_", "Prop_"))), None)
    return {"rig": rig, "body": body, "eyes": eyes, "parts": parts}

def _probe_p1_p2_p5(scene: Any, rig: Any, body: Any, C: Any, qa_frames: list[int]) -> dict[str, dict[str, Any]]:
    if rig is None:
        err = {"passed": False, "fails": ["Hero armature missing"]}
        return {"P1_wrist_forearm_rom": err, "P2_ik_quat_continuity": err, "P5_anti_freeze": err}
    tf, fps, cuts, cam = int(getattr(C, "TOTAL_FRAMES", scene.frame_end)), float(getattr(C, "FPS", scene.render.fps or 60)), {int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())}, scene.camera
    ad, raw_fc, p2_fails = getattr(rig, "animation_data", None), {}, []
    if ad and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            dp = getattr(fc, "data_path", "")
            for fr in range(1, tf + 1, max(1, tf // 120)):
                if not math.isfinite(float(fc.evaluate(float(fr)))): p2_fails.append(f"NaN/Inf {dp}[{fc.array_index}] @ f={fr}"); break
            if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'): raw_fc.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    qmap = {bn: [d[i] for i in range(4)] for bn, d in raw_fc.items() if len(d) == 4}
    for bn, fcs in qmap.items():
        prev, ok = _eval_q(fcs, 1.0)
        if not ok or prev is None: p2_fails.append(f"f=1 {bn} NaN quat"); continue
        for fr in range(2, tf + 1):
            cur, ok = _eval_q(fcs, float(fr))
            if not ok or cur is None: p2_fails.append(f"f={fr} {bn} NaN quat"); break
            if (fr - 1) not in cuts and ((ang := _q_ang_deg(prev, cur)) > 90.0 or prev.dot(cur) < -0.1):
                p2_fails.append(f"f={fr-1}->{fr} {bn} ang={ang:.1f}deg dot={prev.dot(cur):+.2f}")
                if len(p2_fails) >= 12: break
            prev = cur
        if len(p2_fails) >= 12: break
    p1_skip = [(int(b0), int(b1)) for bn, (b0, b1) in (getattr(C, "BEATS", {}) or {}).items() if any(t in bn.lower() for t in _P5_SKIP)]
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o != rig and not o.hide_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    p1_fails, max_fe, max_wtw, min_tw, max_tw, max_reach = [], 0.0, 0.0, 9.0, -9.0, 0.0
    try:
        arm_lens = {s: (bl.head_local - bu.head_local).length + (bw.head_local - bl.head_local).length
                    for s in ("L", "R") if (bu := rig.data.bones.get(f"upperarm01.{s}")) and (bl := rig.data.bones.get(f"lowerarm01.{s}")) and (bw := rig.data.bones.get(f"wrist.{s}"))}
        for fr in qa_frames:
            scene.frame_set(fr)
            if rig.hide_render or (body is not None and body.hide_render): continue
            in_skip_beat = any(b0 <= fr <= b1 for b0, b1 in p1_skip)
            hb = rig.pose.bones.get("head") or rig.pose.bones.get("chest")
            head_vis = (not in_skip_beat) and (_in_cam_frustum(scene, cam, rig.matrix_world @ hb.head) if hb else True)
            for s in ("L", "R"):
                pw, pl2, pu = rig.pose.bones.get(f"wrist.{s}"), rig.pose.bones.get(f"lowerarm02.{s}"), rig.pose.bones.get(f"upperarm01.{s}")
                if pw and pu and s in arm_lens:
                    if not (all(math.isfinite(v) for v in pw.head) and all(math.isfinite(v) for v in pu.head)): p2_fails.append(f"f={fr} arm.{s} NaN pos"); continue
                    rch = (pw.head - pu.head).length / max(1e-5, arm_lens[s]); max_reach = max(max_reach, rch)
                    if rch > 1.05: p2_fails.append(f"f={fr} arm.{s} IK reach={rch:.4f} > 1.05")
                if in_skip_beat or pw is None or pl2 is None or (not head_vis and not _in_cam_frustum(scene, cam, rig.matrix_world @ pw.head)): continue
                ew, el2 = pw.matrix_basis.to_quaternion().to_euler("YXZ"), pl2.matrix_basis.to_quaternion().to_euler("YXZ")
                fe, tw_l2, tw_w = abs(math.degrees(ew.x)), math.degrees(el2.y), math.degrees(ew.y)
                max_fe, max_wtw = max(max_fe, fe), max(max_wtw, abs(tw_w))
                if fe > 45.0: p1_fails.append(f"f={fr} wrist.{s} |FE|={fe:.1f}deg > 45.0")
                if abs(tw_w) > 25.0: p1_fails.append(f"f={fr} wrist.{s} |twist|={abs(tw_w):.1f}deg > 25.0")
                if abs(tw_w) >= 12.0:
                    tw_tot = tw_l2 + tw_w; ratio = tw_l2 / (tw_tot if abs(tw_tot) >= 1e-4 else (abs(tw_l2) + abs(tw_w)))
                    min_tw, max_tw = min(min_tw, ratio), max(max_tw, ratio)
                    if tw_l2 * tw_w <= 0.0 or ratio < 0.45: p1_fails.append(f"f={fr} lowerarm02.{s} ratio={ratio:.2f} < 0.45 (lo2={tw_l2:+.1f} w={tw_w:+.1f})")
        p5_fails, min_rms, mon, beats_chk = [], 999.0, [b for b in _P5_BONES if b in qmap], 0
        for bname, (b0, b1) in (getattr(C, "BEATS", {}) or {}).items():
            b0, b1 = int(b0), int(b1)
            if (b1 - b0) < 12 or any(t in bname.lower() for t in _P5_SKIP): continue
            in_cam = False
            for f_t in (b0 + (b1 - b0) // 3, (b0 + b1) // 2, b0 + 2 * (b1 - b0) // 3):
                scene.frame_set(f_t)
                if rig.hide_render or (body is not None and body.hide_render): continue
                hb = rig.pose.bones.get("head") or rig.pose.bones.get("chest")
                if _in_cam_frustum(scene, cam, (rig.matrix_world @ hb.head) if hb else Vector(getattr(C, "HERO_EYES_WORLD", (0.0, 1.0, 1.5)))): in_cam = True; break
            if not in_cam: continue
            beats_chk += 1; win = min(int(round(2.0 * fps)), max(2, b1 - b0))
            for w0 in sorted(set(range(b0, max(b0, b1 - win) + 1, 20)) | {max(b0, b1 - win)}):
                w1, sq = min(b1, w0 + win), 0.0
                for fr in range(w0, w1):
                    mx = max((_q_ang_deg(qa, qb) * fps for b in mon if (r1 := _eval_q(qmap[b], float(fr)))[1] and (r2 := _eval_q(qmap[b], float(fr + 1)))[1] and (qa := r1[0]) and (qb := r2[0])), default=0.0)
                    sq += mx * mx
                rms = math.sqrt(sq / max(1, w1 - w0)); min_rms = min(min_rms, rms)
                if rms < 0.15: p5_fails.append(f"{bname} f={w0}..{w1} rms={rms:.3f}deg/s < 0.15")
    finally:
        for o, hv in saved_hv: o.hide_viewport = hv
    tw_rng = [round(min_tw, 3), round(max_tw, 3)] if min_tw <= max_tw else [0.0, 0.0]
    return {"P1_wrist_forearm_rom": {"passed": not p1_fails, "max_fe_deg": round(max_fe, 2), "max_wrist_twist_deg": round(max_wtw, 2), "twist_ratio_rng": tw_rng, "fails": p1_fails[:12]}, "P2_ik_quat_continuity": {"passed": not p2_fails, "max_ik_reach": round(max_reach, 4), "fails": p2_fails[:12]}, "P5_anti_freeze": {"passed": not p5_fails, "beats_checked": beats_chk, "min_rms_deg_s": round(min_rms, 3), "fails": p5_fails[:12]}}

def _probe_p3_cloth(scene: Any, rig: Any, body: Any, shirt: Any, qa_frames: list[int]) -> dict[str, Any]:
    if body is None: return {"passed": False, "fails": ["Hero body mesh missing"]}
    if shirt is None: return {"passed": True, "note": "No upper-body garment mesh found", "fails": []}
    keep = {rig, body, shirt}
    for ob in list(keep):
        while ob is not None and ob.parent is not None: keep.add(ob.parent); ob = ob.parent
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and not o.hide_viewport]
    saved_ss = [(m, m.show_viewport) for o in keep if o for m in getattr(o, "modifiers", ()) if m.type in ("SUBSURF", "CORRECTIVE_SMOOTH") and m.show_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    for m, _ in saved_ss: m.show_viewport = False
    s_frames, fails, worst_p05, max_sd, checked = qa_frames[::max(1, len(qa_frames) // 6)][:6], [], 999.0, 0.0, 0
    try:
        for fr in s_frames:
            scene.frame_set(fr)
            if body.hide_render or shirt.hide_render: continue
            deps = bpy.context.evaluated_depsgraph_get(); bev, sev = body.evaluated_get(deps), shirt.evaluated_get(deps)
            bmw, binv = bev.matrix_world, bev.matrix_world.inverted(); binv_t3 = binv.transposed().to_3x3()
            smw, bvh_b, sm = sev.matrix_world, BVHTree.FromObject(body, deps), sev.to_mesh()
            try:
                if not (nv := len(sm.vertices)): continue
                co = np.empty(nv * 3, dtype=np.float32); sm.vertices.foreach_get("co", co)
                if not np.all(np.isfinite(co)): fails.append(f"f={fr} {shirt.name} NaN/Inf verts"); continue
                if (sp := float(np.max(np.max(co.reshape(-1, 3), axis=0) - np.min(co.reshape(-1, 3), axis=0)))) > 1.85: fails.append(f"f={fr} {shirt.name} explosion span={sp:.2f}m")
                sds = [sd for vi in range(0, nv, max(1, nv // 450)) if (sd := _signed_dist_mm(bvh_b, (pw := smw @ sm.vertices[vi].co), binv @ pw, bmw, binv_t3)) is not None]
                checked += 1
                if sds and (mx := max(abs(x) for x in sds)) > 350.0: max_sd = max(max_sd, mx); fails.append(f"f={fr} {shirt.name} max_dist={mx:.1f}mm > 350mm")
                elif sds: max_sd = max(max_sd, max(abs(x) for x in sds))
                if (clears := sorted(x for x in sds if abs(x) < 45.0)):
                    p05 = clears[max(0, int(0.05 * len(clears)))]; worst_p05 = min(worst_p05, p05)
                    if p05 < 0.8: fails.append(f"f={fr} {shirt.name} p05={p05:+.2f}mm < +0.8mm")
            finally: sev.to_mesh_clear()
    finally:
        for m, sv in saved_ss: m.show_viewport = sv
        for o, hv in saved_hv: o.hide_viewport = hv
    return {"passed": not fails, "checked_frames": checked, "worst_cloth_p05_mm": round(worst_p05, 2), "max_cloth_dist_mm": round(max_sd, 1), "fails": fails[:10]}

def _probe_p4_grounding(scene: Any, C: Any) -> dict[str, Any]:
    ev = getattr(C, "EV", {}) or {}; scene.frame_set(max(1, int(ev.get("shot1_fire", ev.get("fire_1", 1)) or 1))); deps = bpy.context.evaluated_depsgraph_get()
    fl_zs = [zb[1] for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name.startswith("Env_") and any(t in o.name.lower() for t in ("floor", "ground", "patiopad", "maplelane", "asphalt", "deck")) and (zb := _z_bounds(o, deps)) and zb[1] <= 0.20]
    z_fl = max(fl_zs) if fl_zs else 0.0
    surfs = {z_fl} | {float(getattr(C, k)) for k in ("Z_TABLE", "Z_TABLE_TOP", "Z_BENCH", "Z_WORKBENCH", "Z_DESK", "Z_COUNTER", "Z_FLOOR") if hasattr(C, k) and isinstance(getattr(C, k), (int, float))}
    for o in scene.objects:
        if o.type == "MESH" and not o.hide_render and (o.name.startswith(("Env_", "Prop_")) or "anchor" in o.name.lower()) and any(t in o.name.lower() for t in ("table", "bench", "desk", "workbench", "counter", "nightstandtop", "baize", "pedestal", "plinth", "credenza", "anchor")) and (zb := _z_bounds(o, deps)): surfs.add(zb[1])
    fails, checked, worst_mm = [], 0, 0.0
    for rnm in ("V5_RansomRest_Base", "V4_RansomRest_Base"):
        if (rest := bpy.data.objects.get(rnm)) is not None and not rest.hide_render and (zb := _z_bounds(rest, deps)):
            checked += 1; d_mm = min(abs(zb[0] - sz) for sz in surfs) * 1000.0; worst_mm = max(worst_mm, d_mm)
            if d_mm > 15.0: fails.append(f"{rest.name} min_z={zb[0]:.4f} floating ({d_mm:.1f}mm > 15mm)")
    for o in scene.objects:
        low = o.name.lower()
        if o.type != "MESH" or o.hide_render or _has_anim(o) or o.rigid_body is not None or not o.name.startswith(("Env_", "Prop_", "V4_", "V5_")): continue
        if not any(t in low for t in _FURN_INC) or any(t in low for t in _FURN_EXC) or (zb := _z_bounds(o, deps)) is None or (zb[1] - zb[0]) < 0.03: continue
        checked += 1; ref_z = max([sz for sz in surfs if sz <= zb[0] + 0.025] or [z_fl]); gap_mm = (zb[0] - ref_z) * 1000.0; worst_mm = max(worst_mm, max(0.0, gap_mm))
        if gap_mm > 25.0: fails.append(f"{o.name} hover={gap_mm:+.1f}mm (min_z={zb[0]:.4f} vs {ref_z:.4f})")
        elif zb[0] < z_fl - 0.25: fails.append(f"{o.name} sunk min_z={zb[0]:.4f} < floor {z_fl:.4f}")
    return {"passed": not fails, "checked": checked, "floor_z": round(z_fl, 4), "worst_hover_mm": round(worst_mm, 1), "fails": fails[:12]}

def _probe_shaders_curves_lights(scene: Any, deps: Any, hero: dict[str, Any]) -> dict[str, dict[str, Any]]:
    c_fails, min_r, used_mats = [], 1.0, {}
    for ob in bpy.data.objects:
        if ob.type != "CURVES" or (ob.hide_render and not _has_anim(ob)): continue
        for tag, dat in (("base", ob.data), ("eval", ob.evaluated_get(deps).data)):
            if not dat or not (ra := dat.attributes.get("radius")) or not len(ra.data): continue
            arr = np.empty(len(ra.data), dtype=np.float32); ra.data.foreach_get("value", arr)
            mn, bad = float(np.min(arr)), int(np.sum(arr < 1.2e-5)); min_r = min(min_r, mn)
            if bad > 0: c_fails.append(f"{ob.name}[{tag}]: {bad} pts r<1.2e-5 (min={mn:.2e})")
    for ob in scene.objects:
        if ob.type in ("MESH", "CURVES", "CURVE", "FONT") and not (ob.hide_render and not _has_anim(ob)):
            for sl in ob.material_slots:
                if sl.material and sl.material.use_nodes and sl.material.node_tree and "animatic" not in sl.material.name.lower(): used_mats.setdefault(sl.material.name, (sl.material, []))[1].append(ob.name)
    aniso_f, midm_f, em_f, envdr_f, eyes_ob = [], [], [], [], hero.get("eyes")
    eye_mats = {m.name for m in (eyes_ob.data.materials if (eyes_ob and eyes_ob.data) else ()) if m}
    for mn, (mat, owners) in used_mats.items():
        ml, opaque = mn.lower(), _is_opaque_mat(mat)
        is_eye, is_vfx = (mn in eye_mats or "high-poly" in ml or "cottonchamber" in ml), (any(t in ml for t in _VFX_TOKS) or all(any(t in o.lower() for t in _VFX_TOKS) for o in owners))
        is_env = any(o.startswith("Env_") for o in owners) and not any(t in ml for t in _ENV_NON_MATTE)
        for nd in _walk_nodes(mat.node_tree):
            if nd.type == "BSDF_PRINCIPLED":
                an, tg, mt = nd.inputs.get("Anisotropic"), nd.inputs.get("Tangent"), nd.inputs.get("Metallic")
                if an and (an.is_linked or float(an.default_value) > 0.1) and (tg is None or not tg.is_linked): aniso_f.append(f"{mn}.{nd.name}: Aniso={an.default_value:.2f} unlinked Tangent")
                if mt and not mt.is_linked and 0.08 < float(mt.default_value) < 0.84: midm_f.append(f"{mn}({owners[0]}): Metallic={mt.default_value:.2f} in (0.08,0.84)")
                if (es := nd.inputs.get("Emission Strength")) is not None:
                    ev_val = float(es.default_value)
                    if is_eye and (es.is_linked or ev_val > 1e-4): em_f.append(f"{mn}.{nd.name}: eye/xray Emission={ev_val:.3f}")
                    elif opaque and not is_vfx and not es.is_linked and 0.01 <= ev_val <= 0.24: em_f.append(f"{mn}({owners[0]}): fake Emission={ev_val:.3f}")
                rg, tr = nd.inputs.get("Roughness"), nd.inputs.get("Transmission Weight")
                if is_env and (not mt or mt.is_linked or float(mt.default_value) <= 0.5) and (not tr or float(tr.default_value) <= 0.2) and (not rg or rg.is_linked or float(rg.default_value) >= 0.35):
                    if (dr := nd.inputs.get("Diffuse Roughness")) and not dr.is_linked and float(dr.default_value) < 0.25: envdr_f.append(f"{mn}({owners[0]}): DiffuseRough={dr.default_value:.2f}<0.25")
            elif is_eye and nd.type == "EMISSION" and nd.outputs["Emission"].is_linked and (si := nd.inputs.get("Strength")) and (si.is_linked or float(si.default_value) > 1e-4): em_f.append(f"{mn}.{nd.name}: Emission node={si.default_value:.3f}")
    w_vol = bool(scene.world and scene.world.use_nodes and scene.world.node_tree and any(n.type in ("VOLUME_PRINCIPLED", "VOLUME_SCATTER") and any(o.is_linked for o in n.outputs) for n in scene.world.node_tree.nodes))
    shafts = [o.name for o in scene.objects if o.type == "MESH" and not (o.hide_render and not _has_anim(o)) and "smoke" not in o.name.lower() and ("shaft" in o.name.lower() or any(m and m.node_tree and any(n.type in ("VOLUME_PRINCIPLED", "VOLUME_SCATTER") for n in m.node_tree.nodes) for m in (o.data.materials if o.data else ())))]
    vol_f = [f"{lo.name} visible_volume_scatter=True" for lo in scene.objects if (shafts or w_vol) and lo.type == "LIGHT" and not _dead_light(lo) and not any(t in lo.name.lower() for t in _SHAFT_TOKS) and getattr(lo, "visible_volume_scatter", False)]
    eye_ls = [lo for lo in scene.objects if lo.type == "LIGHT" and not _dead_light(lo) and ("catchlight" in lo.name.lower() or ("eye" in lo.name.lower() and "xray" not in lo.name.lower()) or (hasattr(lo, "light_linking") and lo.light_linking.receiver_collection and "eye" in lo.light_linking.receiver_collection.name.lower()))]
    if (b_ob := hero.get("body")) is not None and b_ob.data:
        for bm in (m for m in b_ob.data.materials if m and m.use_nodes and m.node_tree and (".body" in m.name.lower() or "skin" in m.name.lower())):
            bs = next((n for n in bm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bs is not None:
                seen_n, st_n, has_im = set(), [bs.inputs["Base Color"]], False
                while st_n and not has_im:
                    sk = st_n.pop()
                    if not sk.is_linked: continue
                    fn = sk.links[0].from_node
                    if fn in seen_n: continue
                    seen_n.add(fn)
                    if fn.type == "TEX_IMAGE" and fn.image is not None: has_im = True
                    else: st_n.extend([i for i in fn.inputs if i.is_linked])
                if not has_im: em_f.append(f"{bm.name}: skin BaseColor missing TEX_IMAGE (chalk-white bug!)")
    cl_f = ([] if len(eye_ls) == 1 else [f"active_eye_catchlights={len(eye_ls)}!=1 ({[o.name for o in eye_ls]})"]) + [f"{lo.name}!=V5_EyeCatchlight/AREA/DISK" for lo in eye_ls if lo.name != "V5_EyeCatchlight" or lo.data.type != "AREA" or getattr(lo.data, "shape", "") != "DISK"]
    return {"S1_curves_radius": {"passed": not c_fails, "min_radius": float(f"{min_r:.2e}"), "fails": c_fails[:10]}, "S2_aniso_tangent": {"passed": not aniso_f, "fails": aniso_f[:10]}, "S3_mid_metal": {"passed": not midm_f, "fails": midm_f[:10]}, "S4_fake_emission": {"passed": not em_f, "fails": em_f[:10]}, "S5_env_diff_rough": {"passed": not envdr_f, "fails": envdr_f[:10]}, "S6_volume_scatter": {"passed": not vol_f, "shafts": shafts, "world_vol": w_vol, "fails": vol_f[:12]}, "S7_disk_catchlight": {"passed": not cl_f, "lights": [(o.name, getattr(o.data, "shape", "")) for o in eye_ls], "fails": cl_f}}

def _probe_c1_c2(scene: Any, qa_frames: list[int]) -> dict[str, dict[str, Any]]:
    cam, cyc, rnd = scene.camera, scene.cycles, scene.render
    c_fails = [f"{lbl}={got!r}!={exp!r}" for lbl, got, exp in (("use_persistent_data", getattr(rnd, "use_persistent_data", None), True), ("pixel_filter_type", getattr(cyc, "pixel_filter_type", None), "BLACKMAN_HARRIS"), ("cam.sensor_fit", getattr(cam.data, "sensor_fit", None) if cam else None, "VERTICAL"), ("view_transform", getattr(scene.view_settings, "view_transform", None), "AgX"), ("use_compositing", getattr(rnd, "use_compositing", None), True)) if got != exp]
    min_fs = float(cam.data.dof.aperture_fstop) if (cam and cam.data) else 0.0
    if cam and cam.data and (ad := getattr(cam.data, "animation_data", None)) and ad.action and (f_fc := next((fc for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)) if fc.data_path == "dof.aperture_fstop"), None)) is not None:
        min_fs = min(float(f_fc.evaluate(float(fr))) for fr in qa_frames)
    if min_fs < 1.6 - 1e-4: c_fails.append(f"min_fstop={min_fs:.2f} < 1.6")
    comp, comp_trees = getattr(scene, "compositing_node_group", None), [ng.name for ng in bpy.data.node_groups if ng.bl_idname == "CompositorNodeTree"]
    if comp is None: c_fails.append("compositing_node_group is None")
    else:
        if len(comp_trees) != 1: c_fails.append(f"compositor_trees={len(comp_trees)}!=1 ({comp_trees})")
        c_nds = list(comp.nodes)
        if not (any("halation" in n.name.lower() for n in c_nds) or sum(1 for n in c_nds if n.bl_idname == "CompositorNodeGlare") >= 2): c_fails.append("Compositor missing Halation")
        if not any("grain" in n.name.lower() or n.bl_idname == "ShaderNodeTexWhiteNoise" for n in c_nds): c_fails.append("Compositor missing Film Grain")
    def _skip_ray(o: Any) -> bool:
        if o.type != "MESH" or o.hide_render or any(t in o.name.lower() for t in _RAY_IGN): return True
        mats = [sl.material for sl in o.material_slots if sl.material]
        return bool(mats) and not any(_is_opaque_mat(m) for m in mats)
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if not o.hide_viewport and (o.type == "CURVES" or _skip_ray(o))]
    saved_md = [(m, m.show_viewport) for o in bpy.data.objects for m in getattr(o, "modifiers", ()) if m.type in ("SUBSURF", "CORRECTIVE_SMOOTH", "SOLIDIFY", "DISPLACE", "MASK") and m.show_viewport]
    for o, _ in saved_hv: o.hide_viewport = True
    for m, _ in saved_md: m.show_viewport = False
    ray_fails: list[str] = []
    try:
        for fr in qa_frames:
            if cam is None: ray_fails.append("scene.camera is None"); break
            scene.frame_set(fr); deps = bpy.context.evaluated_depsgraph_get()
            c_loc, back_hits = cam.matrix_world.translation.copy(), {}
            for d in _CARD_DIRS:
                ok, _, hnrm, _, hob, _ = scene.ray_cast(deps, c_loc, d, distance=1.5)
                if ok and hob is not None and not _skip_ray(hob) and float(hnrm.dot(d)) > 0.05: back_hits[hob.name] = (back_hits.get(hob.name, (0, hob))[0] + 1, hob)
            for hname, (cnt, hob) in back_hits.items():
                if cnt >= 4 and _is_inside_bvh(BVHTree.FromObject(hob, deps), hob.evaluated_get(deps).matrix_world.inverted() @ c_loc): ray_fails.append(f"f={fr} camera inside {hname} (backfaces={cnt}/6)")
            if len(ray_fails) >= 12: break
    finally:
        for m, sv in saved_md: m.show_viewport = sv
        for o, hv in saved_hv: o.hide_viewport = hv
    return {"C1_cycles53_lock": {"passed": not c_fails, "min_fstop": round(min_fs, 2), "fails": c_fails}, "C2_camera_raycast": {"passed": not ray_fails, "frames_checked": len(qa_frames), "fails": ray_fails[:12]}}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", default=""); ap.add_argument("--builder", default=""); ap.add_argument("--blend", default=""); ap.add_argument("--samples", type=int, default=16); ap.add_argument("--json-out", default="")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []); t_b0 = time.perf_counter()
    ep_src = _REPO / "episodes" / args.slug / "src" if args.slug else Path(".")
    for p in (ep_src, Path(args.builder).parent if args.builder else None):
        if p and p.is_dir() and str(p) not in sys.path: sys.path.insert(0, str(p))
    C, built = _load_contract(ep_src), None
    if args.blend: bpy.ops.wm.open_mainfile(filepath=args.blend); scene = bpy.context.scene
    else:
        if not args.builder: raise SystemExit("Must pass --builder <module> (or --blend <path>)")
        bm = importlib.import_module(Path(args.builder).stem)
        sig, cand = inspect.signature(bm.build_scene), {"samples": args.samples, "scale_pct": 100, "use_8bit": True, "animatic": False, "engine": "CYCLES"}
        built = bm.build_scene(**{k: v for k, v in cand.items() if k in sig.parameters or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())})
        scene = (built.get("scene") if isinstance(built, dict) else None) or bpy.context.scene
    hero = _discover_hero(built); rig, body, shirt = hero["rig"], hero["body"], (hero.get("parts") or {}).get("shirt")
    tf = int(getattr(C, "TOTAL_FRAMES", scene.frame_end)); raw_qa = getattr(C, "QA_HERO_FRAMES", ())
    qa_frames = sorted({max(1, min(tf, int(f))) for f in raw_qa}) if raw_qa else list(range(1, tf + 1, max(1, tf // 36)))
    build_s, t_p0 = time.perf_counter() - t_b0, time.perf_counter()
    scene.frame_set(1); deps1 = bpy.context.evaluated_depsgraph_get()
    gates: dict[str, dict[str, Any]] = {**_probe_p1_p2_p5(scene, rig, body, C, qa_frames), "P3_cloth_clearance": _probe_p3_cloth(scene, rig, body, shirt, qa_frames), "P4_grounding": _probe_p4_grounding(scene, C), **_probe_shaders_curves_lights(scene, deps1, hero), **_probe_c1_c2(scene, qa_frames)}
    probe_s, passed, slug = time.perf_counter() - t_p0, all(g["passed"] for g in gates.values()), args.slug or str(getattr(C, "SLUG", "unknown"))
    report = {"slug": slug, "passed": passed, "build_s": round(build_s, 2), "probe_s": round(probe_s, 3), "gates_passed": sum(g["passed"] for g in gates.values()), "gates_total": len(gates), "gates": gates}
    bar = "=" * 96
    print(f"\n{bar}\nV5 AUTOMATED 14-GATE 3D QA PROBE — {slug} | build={build_s:.2f}s probe={probe_s:.3f}s\n{bar}")
    for k, g in gates.items(): print(f"  [{'PASS' if g['passed'] else 'FAIL'}] {k:22s} | {'OK' if not g.get('fails') else '; '.join(g['fails'][:3])}")
    print(f"{bar}\nOVERALL: {'PASS (14/14)' if passed else 'FAIL'} | {report['gates_passed']}/{len(gates)} gates passed\n{bar}\n--- PROBE_EPISODE_V5_JSON ---\n{json.dumps(report, indent=2)}")
    if args.json_out: out_p = Path(args.json_out); out_p.parent.mkdir(parents=True, exist_ok=True); out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if passed else 1

if __name__ == "__main__": raise SystemExit(main())
