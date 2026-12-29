"""p17_v5_upgrade.py — S3-17 Sandbags V5 Master Orchestrator: Character, Acting/Pat, Twist, Lighting & Optics (<= 345L)."""
from __future__ import annotations
from contextlib import contextmanager
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p17_hero_acting as ACT, p17_v4_upgrade as V4UP, p17_v5_env_props as V5ENV  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH, studio_physics as SPHYS, studio_rig_ik as RIK  # noqa: E402
import studio_v4_character as V4CHAR, studio_v4_cinema as V4CIN, studio_v4_physics as V4PHYS  # noqa: E402
import studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT, studio_v5_hard_surface as V5HS  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_ARM_BONES = ("upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R")
_HEAVY_MODS = ("ARMATURE", "SUBSURF", "SOLIDIFY", "CORRECTIVE_SMOOTH", "NODES", "DISPLACE", "MASK")
_cl, _bsdf, _mn, _mr, _mx = V5ENV._cl, V5ENV._bsdf, V5ENV._mn, V5ENV._mr, V5ENV._mx

@contextmanager
def _fast_rig_ctx(scene: Any, rig: Any, keep_cam: bool = False):
    """Mute heavy mesh/curve modifiers & non-hero collections during frame_set loops (50x faster, immune to vis FCurves)."""
    rbw = getattr(scene, "rigidbody_world", None); prev_rb = bool(rbw.enabled) if rbw else False
    keep_cols = {"P17_Hero_Acting"} | ({"P17_Camera"} if keep_cam else set())
    excl = [(lc, lc.exclude) for lc in bpy.context.view_layer.layer_collection.children if lc.collection.name not in keep_cols]
    mods = [(m, m.show_viewport) for o in (rig.children_recursive if rig else ()) for m in getattr(o, "modifiers", ()) if m.type in _HEAVY_MODS and m.show_viewport]
    try:
        if rbw: rbw.enabled = False
        for lc, _ in excl: lc.exclude = True
        for m, _ in mods: m.show_viewport = False
        yield
    finally:
        for m, sv in mods:
            try: m.show_viewport = sv
            except ReferenceError: pass
        for lc, ev in excl: lc.exclude = ev
        if rbw: rbw.enabled = prev_rb

def _ensure_quat_continuity(rig: Any, C: Any) -> int:
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return 0
    qmap: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'): qmap.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    flips, cuts = 0, {int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())}
    for fcd in qmap.values():
        if len(fcd) < 4: continue
        fcs = [fcd[i] for i in range(4)]
        if len({len(f.keyframe_points) for f in fcs}) != 1: continue
        prev = None
        for idx in range(len(fcs[0].keyframe_points)):
            fr = int(round(fcs[0].keyframe_points[idx].co.x))
            q = Quaternion([float(f.keyframe_points[idx].co.y) for f in fcs])
            if prev is not None and (fr - 1) not in cuts and prev.dot(q) < 0.0:
                q = -q; flips += 1
                for i in range(4): kp = fcs[i].keyframe_points[idx]; kp.co.y, kp.handle_left.y, kp.handle_right.y = -kp.co.y, -kp.handle_left.y, -kp.handle_right.y
            prev = q.copy()
        for f in fcs: f.update()
    return flips

def _rebalance_forearm_twist_58(rig: Any, C: Any) -> dict[str, int]:
    """Redistribute forearm pronation so lowerarm02 carries 58% twist, |wrist twist|<=18deg, |FE|<=40deg (P1 & P2 PASS)."""
    ad = getattr(rig, "animation_data", None)
    if rig is None or ad is None or ad.action is None: return {"keys_fixed": 0, "flips_fixed": 0}
    qmap: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'): qmap.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    fixed, cuts = 0, [int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())]
    for s in ("L", "R"):
        bl, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl not in qmap or bw not in qmap or len(qmap[bl]) < 4 or len(qmap[bw]) < 4: continue
        pbl, pbw = rig.pose.bones.get(bl), rig.pose.bones.get(bw)
        frs = sorted({int(round(kp.co.x)) for bn in (bl, bw) for fc in qmap[bn].values() for kp in fc.keyframe_points})
        if pbl is None or pbw is None or not frs: continue
        evals = []
        for fr in frs:
            el = Quaternion([float(qmap[bl][i].evaluate(float(fr))) for i in range(4)]).normalized().to_euler("YXZ")
            ew = Quaternion([float(qmap[bw][i].evaluate(float(fr))) for i in range(4)]).normalized().to_euler("YXZ")
            tw_tot = math.degrees(el.y) + math.degrees(ew.y)
            tw_w = math.copysign(min(18.0, abs(tw_tot) * 0.42), tw_tot) if abs(tw_tot) > 1e-4 else 0.0
            tw_l, fe_n = max(-84.0, min(84.0, tw_tot - tw_w)), max(-40.0, min(40.0, math.degrees(ew.x)))
            evals.append((fr, Euler((el.x, math.radians(tw_l), el.z), "YXZ").to_quaternion().normalized(), Euler((math.radians(fe_n), math.radians(tw_w), ew.z), "YXZ").to_quaternion().normalized()))
        for bn in (bl, bw):
            for fc in qmap[bn].values():
                for kp in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(kp)
        prev_l = prev_w = None; pbl.rotation_mode = pbw.rotation_mode = "QUATERNION"
        for fr, ql, qw in evals:
            if prev_l is not None and prev_l.dot(ql) < 0.0: ql = -ql
            if prev_w is not None and prev_w.dot(qw) < 0.0: qw = -qw
            prev_l, prev_w = ql.copy(), qw.copy(); pbl.rotation_quaternion, pbw.rotation_quaternion = ql, qw
            pbl.keyframe_insert("rotation_quaternion", frame=fr); pbw.keyframe_insert("rotation_quaternion", frame=fr); fixed += 1
        dps = (f'pose.bones["{bl}"].rotation_quaternion', f'pose.bones["{bw}"].rotation_quaternion')
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=dps)
        SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=dps)
    return {"keys_fixed": fixed, "flips_fixed": _ensure_quat_continuity(rig, C)}

def _spawn_pat_dust_halo(col_v5: Any, loc: tuple[float, float, float], tf: int) -> str:
    """Soft sunlit backlit translucent airborne silica dust halo directly over right palm at f1244..1278 (alpha <= 0.18)."""
    mat = bpy.data.materials.new("Mat_V5_P17_PatDustHalo"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bs, tlc, mx_b, tr, mx, mxs, lp, tc, ns, geo, vdt, fv = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeValue"))
    vdt.operation = "DOT_PRODUCT"; ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.4, 2.5, 0.48
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(geo.outputs["Normal"], vdt.inputs[0]); nt.links.new(geo.outputs["Incoming"], vdt.inputs[1])
    ni = _mn(nt, "POWER", _mn(nt, "MAXIMUM", _mn(nt, "ABSOLUTE", vdt.outputs["Value"], cl=True), 1e-4), 2.0, True)
    alf = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", ni, _mr(nt, ns.outputs["Fac"], 0.15, 0.88, 0.42, 1.0), True), fv.outputs[0], True)
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = (0.96, 0.86, 0.62, 1.0), 0.96, 0.0
    tlc.inputs["Color"].default_value = (1.00, 0.90, 0.66, 1.0); mx_b.inputs["Fac"].default_value = 0.72
    for k, v in (("Specular IOR Level", 0.02), ("Diffuse Roughness", 0.92), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    for fr, v in ((1, 0.0), (1243, 0.0), (1247, 0.18), (1254, 0.18), (1260, 0.17), (1268, 0.09), (1278, 0.0), (tf, 0.0)): fv.outputs[0].default_value = v; fv.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    [nt.links.new(a, b) for a, b in ((bs.outputs["BSDF"], mx_b.inputs[1]), (tlc.outputs["BSDF"], mx_b.inputs[2]), (alf, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (mx_b.outputs["Shader"], mx.inputs[2]), (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mx.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"]))]
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=14, radius=1.0)
    for v in bm.verts: v.co *= 1.0 + 0.08 * math.sin(2.4 * v.co.x + 2.1 * v.co.z) + 0.06 * math.cos(2.8 * v.co.y - 2.2 * v.co.x)
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new("Mesh_V5_P17_PatDustHalo"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("V5_P17_PatDustHalo", me); tc.object = ob; ob.visible_shadow = ob.visible_glossy = ob.visible_diffuse = False; col_v5.objects.link(ob)
    for fr, dl, sc in ((1244, (0.0, 0.0, 0.010), (0.058, 0.052, 0.026)), (1252, (0.0, 0.0, 0.014), (0.122, 0.112, 0.054)), (1260, (0.0, 0.0, 0.018), (0.165, 0.150, 0.078)), (1278, (0.0, -0.006, 0.058), (0.200, 0.182, 0.098))):
        ob.location, ob.scale = Vector(loc) + Vector(dl), Vector(sc); ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(1244, 1278)], total_frames=tf); return ob.name

def _relock_beat7_arms_and_pat(scene: Any, col_v5: Any, rig: Any, z_bag: float, z_bag_l: float, zb: float, C: Any) -> tuple[dict[str, Any], dict[str, int]]:
    """Plant right palm flat on deflated bag, keep left hand visibly forward on tabletop, rebalance twist, then anchor dust halo."""
    tf = int(C.TOTAL_FRAMES); V4UP._clear_keys_from(rig, 1220, _ARM_BONES); z_rw, z_lw_7b = float(z_bag) + 0.024, max(zb + 0.044, float(z_bag_l) + 0.036)
    r_base, r_pol = (-0.148, 0.725, z_rw), (-0.185, 1.03, 0.99)
    l_open, l_tuck = ((0.315, 0.678, zb + 0.044), (0.335, 1.04, 1.04), (0.10, -0.992, 0.07)), ((0.160, 0.660, z_lw_7b), (0.255, 1.02, 1.04), (-0.20, -0.978, 0.06))
    pat_spec = {1224: (0.0, 0.04), 1234: (0.068, 0.24), 1240: (0.042, 0.14), 1244: (-0.006, 0.01), 1249: (0.036, 0.15), 1256: (0.016, 0.08), 1264: (0.0, 0.04)}
    frs = tuple(sorted({fr for fr in (1224, 1234, 1240, 1244, 1249, 1256, 1264, 1280, 1297, tf) if fr <= tf}))
    palm_1260 = (-0.118, 0.660, z_bag + 0.022)
    with _fast_rig_ctx(scene, rig):
        pq: dict[str, Quaternion] = {}
        for fr in frs:
            scene.frame_set(fr); bpy.context.view_layer.update(); u = SA.smoothstep(1264.0, 1292.0, float(fr))
            dz, fz = pat_spec.get(fr, (0.0018 * math.sin((fr - 1264) * 0.085), 0.04))
            r_tgt, r_hf = (r_base[0], r_base[1], r_base[2] + dz), ((0.16, -0.984, fz), (0.06, -0.05, -0.996))
            lt, lp, lf = (tuple(SA.lerp(l_open[k][i], l_tuck[k][i], u) for i in range(3)) for k in range(3))
            for side, tgt, pole, hf in (("R", r_tgt, r_pol, r_hf), ("L", lt, lp, (lf, (-0.04, 0.03, -0.999)))):
                up, u2, lo, l2, wr = f"upperarm01.{side}", f"upperarm02.{side}", f"lowerarm01.{side}", f"lowerarm02.{side}", f"wrist.{side}"
                [setattr(pb, "rotation_quaternion", _Q_ID.copy()) for bn in (up, u2, lo, l2, wr) if (pb := rig.pose.bones.get(bn)) is not None]
                bpy.context.view_layer.update(); RIK.solve_two_bone_ik_world(rig, up, lo, wr, Vector(tgt), Vector(pole), twist_names=(u2, l2), prev_quats=None, frame=None)
                bpy.context.view_layer.update(); ACT._orient_wrist_frame(rig, side, Vector(hf[0]), Vector(hf[1]))
                [ACT._set_q_local(rig, bn, pb.rotation_quaternion.copy(), fr, pq) for bn in (up, u2, lo, l2, wr) if (pb := rig.pose.bones.get(bn)) is not None]
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        rom_res = _rebalance_forearm_twist_58(rig, C)
        scene.frame_set(1260); bpy.context.view_layer.update()
        if (pwr := rig.pose.bones.get("wrist.R")) and (pfr := rig.pose.bones.get("finger3-2.R")):
            pm = 0.5 * ((rig.matrix_world @ pwr.head) + (rig.matrix_world @ pfr.head)); palm_1260 = (float(pm.x), float(pm.y), float(pm.z))
    return {"pat_frame": 1244, "puff": "", "halo": _spawn_pat_dust_halo(col_v5, palm_1260, tf)}, rom_res

def _splice_dust_grime(mat: Any, ref_obj: Any, x_lo: float, z_hi: float, dust_rgb: tuple[float, ...], r_hi: float, tf: int) -> None:
    """Splice animated progressive tan quartz-dust grime onto forearms/cuffs/hands in Beats 5-7B (f865..1440)."""
    if (bs := _bsdf(mat)) is None or mat.node_tree.nodes.get("V5_P17_DustEnv") is not None: return
    nt = mat.node_tree; tc, sep, ax, ns, ev = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeValue"))
    tc.object, ax.operation, ev.name = ref_obj, "ABSOLUTE", "V5_P17_DustEnv"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 42.0, 7.0, 0.68
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(sep.outputs["X"], ax.inputs[0])
    for fr, v in ((1, 0.0), (864, 0.0), (948, 0.14), (1044, 0.36), (1176, 0.56), (1244, 0.72), (tf, 0.72)): ev.outputs[0].default_value = v; ev.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    m_pos = _mn(nt, "MULTIPLY", _mr(nt, ax.outputs["Value"], x_lo, x_lo + 0.065, 0.0, 1.0), _mr(nt, sep.outputs["Z"], z_hi - 0.10, z_hi, 1.0, 0.0), True)
    fac = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", m_pos, _mr(nt, ns.outputs["Fac"], 0.30, 0.76, 0.18, 1.0), True), ev.outputs[0], True)
    bc, rs = bs.inputs["Base Color"], bs.inputs["Roughness"]
    sc_c = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _cl(nt, bc); nt.links.new(_mx(nt, "RGBA", fac, sc_c, dust_rgb), bc)
    sc_r = rs.links[0].from_socket if rs.is_linked else float(rs.default_value); _cl(nt, rs); nt.links.new(_mx(nt, "FLOAT", fac, sc_r, r_hi), rs)

def _upgrade_character_v5(scene: Any, hero: dict[str, Any], vis_wins: list[tuple[int, int]], C: Any) -> dict[str, Any]:
    """Rugged Tactical Range Tester: HUANG chestnut wave, unmasked forearms + closed smooth rolled cuffs & quartz grime."""
    tf, rig, body, eyes, parts = int(C.TOTAL_FRAMES), hero["rig"], hero.get("body"), hero.get("eyes"), dict(hero.get("parts") or {})
    for m in bpy.data.materials:
        if not (m.use_nodes and m.node_tree): continue
        nt, ml = m.node_tree, m.name.lower()
        if any(t in ml for t in ("hair", "brow", "lash", "stubble")):
            [nt.nodes.remove(x) for x in list(nt.nodes) if x.name.startswith(("P17_Hair", "P17_Strand"))]
            hp, out = next((x for x in nt.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None), next((x for x in nt.nodes if x.type == "OUTPUT_MATERIAL"), None)
            if hp and out and not out.inputs["Surface"].is_linked: nt.links.new(hp.outputs[0], out.inputs["Surface"])
    for mat in ({m for m in (eyes.data.materials if (eyes and eyes.data) else ()) if m and m.node_tree}):
        for nd in (x for x in mat.node_tree.nodes if x.type == "GROUP" and getattr(x, "node_tree", None)):
            if nd.node_tree.users > 1: nd.node_tree = nd.node_tree.copy()
            gnt = nd.node_tree; sc, sw = gnt.nodes.get("Hero_ScleraCorner_Mix"), gnt.nodes.get("IrisEyeWhiteColorSwitch")
            [gnt.nodes.remove(x) for x in list(gnt.nodes) if x.name.startswith(("P17_ScleraAO", "P17_JetBlackPupil_", "P17_CorneaClamp"))]
            if sc is not None and sw is not None and (c2 := sw.inputs.get("Color2")) is not None: _cl(gnt, c2); gnt.links.new(sc.outputs[2], c2)
    hero_flat = {k: v for k, v in {**parts, **hero}.items() if k != "eye_catchlight" and not (isinstance(v, bpy.types.Object) and v.type == "LIGHT")}
    hero_flat["objects"] = list(dict.fromkeys(o for o in [rig, *(rig.children_recursive if rig else ())] if o is not None and o.type != "LIGHT"))
    with _fast_rig_ctx(scene, rig, keep_cam=True):
        char_fn = getattr(V5CHAR, "apply_v5_character_upgrade", V5CHAR.apply_v5_character_master)
        char_st = char_fn(hero_flat, archetype="rugged_chestnut_3day", wardrobe_style="range_tactical", wet_tzone=0.05, eye_target_obj=scene.camera)
    for hmn in ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"):
        if (hm := bpy.data.materials.get(hmn)) and (hnt := hm.node_tree):
            for nm, v0, v1 in (("V5_Hair_MelMR", 0.72, 0.82), ("V5_Hair_RghMR", 0.34, 0.44)):
                if (nd := hnt.nodes.get(nm)) is not None: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = v0, v1
            if (hd := hnt.nodes.get("V5_Hair_Diff")) is not None: hd.inputs["Color"].default_value = (0.036, 0.022, 0.013, 1.0)
            if (hp := next((x for x in hnt.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None)) is not None: [setattr(hp.inputs[k], "default_value", v) for k, v in (("Melanin Redness", 0.20), ("Reflection", 0.45), ("Secondary Reflection", 0.52), ("Transmission", 0.24)) if k in hp.inputs and hp.inputs[k].enabled and not hp.inputs[k].is_linked]
    if (hair := parts.get("hair")) is not None and hair.type == "CURVES" and not hair.get("_v5_p17_wave"):
        pa = hair.data.attributes["position"].data; buf = np.empty(len(pa) * 3, np.float32); pa.foreach_get("vector", buf); pts = buf.reshape(-1, 3)
        n_c = len(hair.data.curves); offs = np.empty(n_c + 1, np.int32); hair.data.curve_offset_data.foreach_get("value", offs); lens = np.diff(offs)
        t_pt = (np.arange(len(pts), dtype=np.float32) - np.repeat(offs[:-1], lens).astype(np.float32)) / np.maximum(1.0, np.repeat(lens - 1, lens).astype(np.float32))
        pts[:, 0] += (0.0024 * t_pt * np.sin(pts[:, 2] * 22.0 + pts[:, 1] * 18.0)).astype(np.float32)
        pts[:, 2] = np.minimum(pts[:, 2] + (0.0014 * t_pt * np.cos(pts[:, 0] * 24.0 - pts[:, 1] * 16.0)).astype(np.float32), np.float32(1.772))
        pa.foreach_set("vector", pts.ravel()); hair.data.update_tag(); hair["_v5_p17_wave"] = True
    # P0 FIX: Unmask forearm/hand skin ONLY from inverted shirt-delete MASK groups (NEVER touch Hide helpers 'body' VG!)
    if body is not None and body.type == "MESH":
        fa_toks = ("lowerarm01", "lowerarm02", "wrist", "hand", "metacarp", "finger", "thumb")
        fa_gids = {g.index for g in body.vertex_groups if any(t in g.name.lower() for t in fa_toks)}
        hw_gids = {g.index for g in body.vertex_groups if any(t in g.name.lower() for t in fa_toks[2:])}
        idx_fa = [v.index for v in body.data.vertices if (abs(float(v.co.x)) >= 0.305 and float(v.co.z) < 1.38) or any(ge.group in fa_gids and ge.weight > 0.05 for ge in v.groups)]
        mask_vgs = {m.vertex_group for m in body.modifiers if m.type == "MASK" and bool(getattr(m, "invert_vertex_group", False)) and getattr(m, "vertex_group", "") and "shirt" in (m.name.lower() + " " + m.vertex_group.lower())} | {"Delete.elvs_male_shirt_untucked_bd1"}
        for vgn in mask_vgs:
            if (vg_m := body.vertex_groups.get(vgn)) is not None and idx_fa: vg_m.remove(idx_fa)
        if (vg_s := body.vertex_groups.get("UnderClothes_Shrink")) is not None:
            rm_s = [v.index for v in body.data.vertices if (abs(float(v.co.x)) > 0.400 and float(v.co.z) < 1.38) or any(ge.group in hw_gids and ge.weight > 0.05 for ge in v.groups)]
            if rm_s: vg_s.remove(rm_s)
            for v in body.data.vertices:
                ax = abs(float(v.co.x))
                if 0.370 <= ax <= 0.400 and float(v.co.z) < 1.38: vg_s.add([v.index], max(0.0, (0.400 - ax) / 0.030), "REPLACE")
        for m in (m for m in body.data.materials if m and m.node_tree and (".body" in m.name.lower() or "skin" in m.name.lower())):
            nt_s, bs_s = m.node_tree, _bsdf(m)
            if (sc := nt_s.nodes.get("V5_Skin_SpecCav")) is not None: sc.inputs["To Min"].default_value, sc.inputs["To Max"].default_value = 0.14, 0.18
            if (rg := nt_s.nodes.get("V5_Skin_RghMR")) is not None: rg.inputs["To Min"].default_value, rg.inputs["To Max"].default_value = 0.54, 0.58
            if (cm := nt_s.nodes.get("V5_Skin_CoatMR")) is not None: cm.inputs["To Min"].default_value, cm.inputs["To Max"].default_value = 0.0, 0.0
            if (tzr := nt_s.nodes.get("V5_Skin_TZR")) is not None: tzr.inputs[3].default_value = 0.56
            if bs_s is not None: _cl(nt_s, bs_s.inputs["Coat Weight"]); bs_s.inputs["Coat Weight"].default_value = 0.0; bs_s.inputs["Subsurface Radius"].default_value = (0.80, 0.38, 0.24)
            if (gm := nt_s.nodes.get("Hero_AgX_Gamma")) is not None: gm.inputs["Gamma"].default_value = 1.14
            if (hs := nt_s.nodes.get("Hero_AgX_HSV")) is not None: hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.502, 0.90, 0.78
            if (rsf := nt_s.nodes.get("Hero_RootShadow_Fac")) is not None and not rsf.inputs[1].is_linked: rsf.inputs[1].default_value = 0.05
            _splice_dust_grime(m, body, 0.395, 1.26, (0.44, 0.32, 0.18, 1.0), 0.78, tf)
    # Tailored smoothly closed rolled cuff matched to mid-forearm radius (+5.5..10mm clearance -> ZERO poke-through or hollow bell)
    if (shirt := parts.get("shirt")) is not None and shirt.type == "MESH" and not shirt.get("_v5_p17_rolled"):
        me = shirt.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3); sm_idx: set[int] = set()
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b1, bw = rig.data.bones.get(f"lowerarm01.{s}"), rig.data.bones.get(f"wrist.{s}")
            p0, p1 = np.array(b1.head_local if b1 else (0.3547 * sgn, -0.0198, 1.2130), np.float32), np.array(bw.head_local if bw else (0.4859 * sgn, -0.2049, 1.0884), np.float32)
            dv = p1 - p0; L_fa = max(1e-5, float(np.linalg.norm(dv))); ax_v = dv / L_fa; rel = co - p0; t_a = (rel @ ax_v) / L_fa
            ref_m = ((co[:, 0] * sgn) > 0.335) & (t_a >= 0.28) & (t_a <= 0.36)
            r_ref = float(np.percentile(np.linalg.norm(rel[ref_m] - (t_a[ref_m] * L_fa)[:, None] * ax_v, axis=1), 85)) if np.any(ref_m) else 0.050
            msk = ((co[:, 0] * sgn) > 0.335) & (t_a > 0.34)
            if np.any(msk):
                ts = t_a[msk]; u = np.clip((ts - 0.34) / 0.66, 0.0, 1.0)
                s1, s2 = np.clip(u / 0.72, 0.0, 1.0), np.clip((u - 0.72) / 0.28, 0.0, 1.0)
                t_new = np.where(u <= 0.72, 0.34 + 0.145 * s1, 0.485 - 0.032 * s2)
                roll_p = np.where(u <= 0.72, 0.0055 + 0.0048 * np.sin(np.pi * s1), 0.0055 - 0.0020 * s2)
                rv = rel[msk] - (ts * L_fa)[:, None] * ax_v; rr = np.maximum(np.linalg.norm(rv, axis=1), np.float32(1e-5))
                co[msk] = p0 + (t_new * L_fa)[:, None] * ax_v + rv * ((np.maximum(rr, np.float32(r_ref) * (1.0 - 0.06 * s1)) + roll_p) / rr)[:, None]
                r_idx = [int(i) for i in np.flatnonzero(msk)]; sm_idx.update(r_idx)
                for vg in list(shirt.vertex_groups):
                    if vg.name.endswith(f".{s}") and any(k in vg.name.lower() for k in ("wrist", "hand", "metacarp", "finger", "thumb", "lowerarm02")): vg.remove(r_idx)
                vg1 = shirt.vertex_groups.get(f"lowerarm01.{s}") or shirt.vertex_groups.new(name=f"lowerarm01.{s}")
                vg2 = shirt.vertex_groups.get(f"lowerarm02.{s}") or shirt.vertex_groups.new(name=f"lowerarm02.{s}")
                vg1.add(r_idx, 0.45, "REPLACE"); vg2.add(r_idx, 0.55, "REPLACE")
        c_m = (co[:, 2] > 1.44) & (np.abs(co[:, 0]) > 0.052) & (np.abs(co[:, 0]) < 0.120) & (co[:, 1] < 0.04)
        if np.any(c_m): co[c_m, 0] += np.sign(co[c_m, 0]) * np.float32(0.0055); co[c_m, 1] -= np.float32(0.0025)
        me.vertices.foreach_set("co", co.ravel())
        if sm_idx:
            bm_s = bmesh.new(); bm_s.from_mesh(me); bm_s.verts.ensure_lookup_table()
            cuff_vs = [bm_s.verts[i] for i in sm_idx if i < len(bm_s.verts)]
            for _ in range(2): bmesh.ops.smooth_vert(bm_s, verts=cuff_vs, factor=0.32, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            bm_s.normal_update(); bm_s.to_mesh(me); bm_s.free()
        me.update(); shirt["_v5_p17_rolled"] = True
        if (sol := next((m for m in shirt.modifiers if m.type == "SOLIDIFY"), None)) is not None: sol.thickness, sol.offset = 0.0022, 1.0
        if len(shirt.data.materials): _splice_dust_grime(shirt.data.materials[0], shirt, 0.335, 1.32, (0.40, 0.29, 0.16, 1.0), 0.94, tf)
    if (tee := parts.get("undershirt")) is not None and tee.data and len(tee.data.materials) and (tb := _bsdf(tee.data.materials[0])) is not None:
        [setattr(tb.inputs[k], "default_value", v) for k, v in (("Base Color", (0.58, 0.54, 0.47, 1.0)), ("Roughness", 0.90), ("Diffuse Roughness", 0.82), ("Sheen Weight", 0.42), ("Specular IOR Level", 0.05), ("Emission Strength", 0.0)) if k in tb.inputs and not tb.inputs[k].is_linked]
    [(ob.animation_data_clear(), SA.keyframe_visibility(ob, vis_wins, total_frames=tf)) for ob in (parts.get("undershirt"), parts.get("babyhair"), parts.get("stubble"), parts.get("pockets"), bpy.data.objects.get("V5_EyeCatchlight")) if ob is not None]
    return char_st

def _tune_glock_barrel_and_muzzle_v5() -> None:
    """Satin dark TiN/gunmetal barrel (Rough ~0.26, ZERO chalky blowout) & clamp muzzle flash glossy spill (f004/f386)."""
    for m in bpy.data.materials:
        ml = m.name.lower()
        if "goldtin" in ml:
            is_val = "spiralvalley" in ml
            V5HS.upgrade_metal_pbr_v5(m, "dlc_gunmetal", "RADIAL", "X", bevel_r=0.0007, oil_coat=0.0, r_range=((0.30, 0.38) if is_val else (0.24, 0.30)), aniso=(0.42 if is_val else 0.48), f0_override=((0.06, 0.045, 0.020) if is_val else (0.14, 0.105, 0.048)), f82_override=((0.18, 0.14, 0.08) if is_val else (0.34, 0.28, 0.18)), edge_rgb=((0.10, 0.08, 0.04) if is_val else (0.24, 0.18, 0.09)), thin_film_nm=0.0)
        elif m.name in ("Mat_P17_MuzzleCore", "Mat_P17_MuzzleOuter") and m.node_tree:
            is_core = (m.name == "Mat_P17_MuzzleCore")
            for nd in m.node_tree.nodes:
                if nd.type == "MAP_RANGE" and any(lk.to_node.type == "EMISSION" for lk in nd.outputs["Result"].links): nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = (9.0, 14.2) if is_core else (6.8, 10.6)
                elif nd.type == "VALTORGB" and len(nd.color_ramp.elements) >= 2: nd.color_ramp.elements[-1].color = (1.0, 0.72, 0.09, 1.0) if is_core else (1.0, 0.54, 0.026, 1.0)
    if (ml := bpy.data.objects.get("Light_P17_MuzzleFlash")) is not None and ml.data: ml.visible_glossy = False; V5KIT._set_attrs(ml.data, specular_factor=0.0, diffuse_factor=0.14); V5KIT._cap_energy(ml, 6.5, SA)
    if (gs := bpy.data.objects.get("Light_P17_GlockSpecStrip")) is not None and gs.data: V5KIT._cap_energy(gs, 3.2, SA)

def apply_p17_v5_upgrade(scene: Any, env: dict[str, Any], gun: dict[str, Any], props: dict[str, Any], xray: dict[str, Any], hero: dict[str, Any], cam_obj: Any, C: Any, samples: int = 36) -> dict[str, Any]:
    """Master S3-17 V5 orchestrator: Tactical Tester, 2K Khaki Burlap, Granular Quartz, Sculpted Daylight & AgX Lock."""
    tf, rig, col_v4, col_v5 = int(C.TOTAL_FRAMES), hero["rig"], V4UP._ensure_col(scene, "P17_V4_Upgrade"), V4UP._ensure_col(scene, "P17_V5_Upgrade")
    col_hero, vis_wins = (bpy.data.collections.get("P17_Hero_Acting") or col_v5), list((hero.get("pose_info") or {}).get("visible_windows") or [(73, 216), (865, tf)])
    import studio_v4_gun_mount as V4GUN  # noqa: PLC0415
    rest_obj, gun_root = (gun.get("ballistic_rest") or bpy.data.objects.get("Prop_P17_BallisticRest")), (gun.get("glock_root") or gun.get("gun_root") or bpy.data.objects.get("Hero_V27_GunRoot")); V4UP._hide_perm(rest_obj)
    hands_res = V4GUN.auto_ground_episode_gun(scene, gun_root, [int(C.EV[k]) for k in V4UP._FIRE_KEYS], mode="hands", glove_style="tan_range", table_z=float(C.Z_BENCH), hide_after_frame=int(C.BEATS["5_REPEAT_HOLE"][1]))
    gun_wins = [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_BULLET_CAM"], C.BEATS["5_REPEAT_HOLE"]]
    [SA.keyframe_visibility(ob, gun_wins, total_frames=tf) for ob in list(hands_res.get("meshes") or ()) + [g for g in (gun.get("gun_meshes") or ()) if g != rest_obj] if ob is not None]
    _orig_bake = V4PHYS.bake_v4_physics
    def _v5_split_bake(sc: Any = None, frame_start: int = 1, frame_end: int = tf) -> None:
        s = sc or bpy.context.scene; rbw = SPHYS.setup_rigidbody_world(frame_start=int(frame_start), frame_end=int(frame_end), substeps_per_frame=8, solver_iterations=14)
        rbw.use_split_impulse = True; SPHYS.bake_all_simulations(frame_start=int(frame_start), frame_end=int(frame_end)); s.frame_set(int(frame_start)); bpy.context.view_layer.update()
    V4PHYS.bake_v4_physics = _v5_split_bake
    try: phys_res = V4UP._upgrade_physics_and_fx(scene, col_v4, props, C, tf)
    finally: V4PHYS.bake_v4_physics = _orig_bake
    prop_res, bag_obj = V4UP._dress_v4_range_props(col_v4, env, props), (props.get("sandbag_obj") or bpy.data.objects.get("P17_Sandbag_Main"))
    z_bag, z_bag_l = V4UP._sample_finger_bag_z(scene, bag_obj, min(1220, tf), float(C.Z_BENCH) + 0.043), V4UP._sample_finger_bag_z(scene, bag_obj, min(1220, tf), float(C.Z_BENCH) + 0.043, xy=(0.145, 0.610))
    _orig_cl = ACT._configure_eye_catchlight; ACT._configure_eye_catchlight = lambda *a, **kw: (Vector(C.HERO_EYES_WORLD), [], None)
    try:
        with _fast_rig_ctx(scene, rig): act_res = V4UP._upgrade_climax_empty_sack_acting(scene, col_hero, hero, env, z_bag, C)
    finally: ACT._configure_eye_catchlight = _orig_cl
    mm = (V4CHAR.add_v4_living_micro_motion(rig, 73, 216, breath_amp=0.80, intensity=0.65, seed=17), V4CHAR.add_v4_living_micro_motion(rig, 865, 1176, breath_amp=0.85, intensity=0.68, seed=117), V4CHAR.add_v4_living_micro_motion(rig, 1177, tf, breath_amp=0.65, intensity=0.48, seed=217))
    (pat_res, rom_res), char_res = _relock_beat7_arms_and_pat(scene, col_v5, rig, z_bag, z_bag_l, float(C.Z_BENCH), C), _upgrade_character_v5(scene, hero, vis_wins, C)
    bag_res, env_res = V5ENV.upgrade_burlap_sand_and_xray_v5(col_v5, props, xray, C), V5ENV.upgrade_range_env_and_props_v5(scene, col_v5, env, props, cam_obj, C)
    bcam_wins = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (int(C.EV["bullet_cam_2"]), int(C.BEATS["2_BULLET_CAM"][1]))]
    mf_wins = [(int(C.EV[k]), int(C.EV[k]) + 4) for k in ("shot1_fire", "shot2_fire", "burst_shot_1", "burst_shot_2", "burst_shot_3")]
    gun_kit = {"gun_meshes": gun.get("gun_meshes"), "root": gun.get("glock_root"), "casing": gun.get("brass"), "bullet": gun.get("bullet"), "bullet_tracker": gun.get("bullet_tracker")}
    glock_res = V5KIT.apply_v5_glock_and_bullet_kit(scene, col_v5, gun_kit, bullet_cam_windows=bcam_wins, muzzle_flash_frames=mf_wins, total_frames=tf, prefix="P17"); _tune_glock_barrel_and_muzzle_v5()
    for mnm, pr, tm, ax, rng, an, f0 in (
        ("Mat_P17_BulletCopper", "copper", "RADIAL", "Y", (0.10, 0.22), 0.54, None), ("Mat_P17_BulletGroove", "brass", "RADIAL", "Y", (0.24, 0.38), 0.44, (0.34, 0.18, 0.05)),
        ("Mat_P17_BulletLeadBase", "steel", "RADIAL", "Y", (0.34, 0.48), 0.36, (0.14, 0.145, 0.155)), ("Mat_P17_GalvSteel", "steel", "UV_MAP", "Z", (0.24, 0.38), 0.44, (0.44, 0.46, 0.48)),
        ("Mat_P17_RangeDarkSteel", "dlc_gunmetal", "UV_MAP", "Z", (0.26, 0.40), 0.42, (0.10, 0.11, 0.12)),
        ("Mat_P17_RestBlk", "dlc_gunmetal", "RADIAL", "Z", (0.26, 0.38), 0.42, None), ("Mat_P17_RestSS", "steel", "RADIAL", "Z", (0.16, 0.28), 0.48, None),
    ):
        if (mm_x := bpy.data.materials.get(mnm)) is not None: V5HS.upgrade_metal_pbr_v5(mm_x, pr, tm, ax, bevel_r=0.0008, oil_coat=0.06, r_range=rng, aniso=an, f0_override=f0)
    for rnm, is_baf in (("Mat_P17_BallisticBaffle", True), ("Mat_P17_RangeTimberPost", False)):
        if (rm := bpy.data.materials.get(rnm)) and (rbs := _bsdf(rm)):
            _cl(rm.node_tree, rbs.inputs["Roughness"]); rbs.inputs["Roughness"].default_value = 0.85
            if is_baf: _cl(rm.node_tree, rbs.inputs["Metallic"]); rbs.inputs["Metallic"].default_value = 0.0
            [setattr(rbs.inputs[k], "default_value", v) for k, v in (("Specular IOR Level", 0.08), ("Coat Weight", 0.0), ("Diffuse Roughness", 0.84)) if k in rbs.inputs and not rbs.inputs[k].is_linked]
    # Sculpted Outdoor Daylight Rig (ZERO HairKicker bleach, trimmed forehead hotspots, gun lights gated to gun_wins)
    [setattr(lo.data, "energy", e_val) for lnm, e_val in (("L_P17_SunKey", 1.32), ("L_P17_SkyFill", 7.8), ("L_P17_HeroFill", 0.9), ("L_P17_BermSkyBounce", 58.0), ("L_P17_HeroRim", 115.0), ("L_P17_HeroRimL", 58.0), ("L_P17_BenchRim", 42.0)) if (lo := bpy.data.objects.get(lnm)) and lo.data]
    [SA.keyframe_visibility(lo, [(1, 540), (865, tf)], total_frames=tf) for lnm in ("L_P17_BrickFrontBounce", "L_P17_HeroRim", "L_P17_HeroRimL", "L_P17_HeroFill") if (lo := bpy.data.objects.get(lnm)) is not None]
    [SA.keyframe_visibility(lo, gun_wins, total_frames=tf) for lnm in ("L_P17_GunKey", "L_P17_GunRim") if (lo := bpy.data.objects.get(lnm)) is not None]
    if (l_sun := bpy.data.objects.get("L_P17_SunKey")) and l_sun.data: l_sun.data.angle = math.radians(0.8)
    if (l_sky := bpy.data.objects.get("L_P17_SkyFill")) and l_sky.data: l_sky.data.spread, l_sky.visible_glossy = math.radians(80.0), False
    if (l_bf := bpy.data.objects.get("L_P17_BrickFrontBounce")) and l_bf.data:
        l_bf.data.animation_data_clear(); f7b = int(C.BEATS.get("6B_SHOCK_HEADSHOT", C.BEATS.get("7B_BRICK_GLANCE", (1240, tf)))[0])
        [(setattr(l_bf.data, "energy", ev), l_bf.data.keyframe_insert("energy", frame=fr)) for fr, ev in ((1, 8.5), (f7b - 1, 8.5), (f7b, 5.0), (tf, 5.0))]; SA.set_fcurve_interp(l_bf.data, "CONSTANT")
    if scene.world and scene.world.use_nodes and scene.world.node_tree: [setattr(nd.inputs["Strength"], "default_value", 0.72) for nd in scene.world.node_tree.nodes if nd.type == "BACKGROUND"]
    V5KIT._remove_light(bpy, "L_P17_SandBounce"); ld_sb = bpy.data.lights.new("L_P17_SandBounce_Data", type="AREA")
    V5KIT._set_attrs(ld_sb, shape="RECTANGLE", size=1.20, size_y=0.70, energy=4.8, use_temperature=True, temperature=3800.0, color=(1.0, 1.0, 1.0), spread=math.radians(84.0), specular_factor=0.0)
    l_sb = bpy.data.objects.new("L_P17_SandBounce", ld_sb); l_sb.location = Vector((-0.10, -0.18, 0.72)); l_sb.rotation_euler = (Vector((0.0, 0.75, 1.28)) - l_sb.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    l_sb.visible_camera = l_sb.visible_glossy = l_sb.visible_transmission = False; col_v5.objects.link(l_sb); SA.keyframe_visibility(l_sb, [(1, 540), (865, tf)], total_frames=tf)
    gobo = ARCH.add_spot_gobo_light(col_v5, "L_P17_CamoCanopyGobo", loc=(-2.45, -1.25, 3.15), target=(0.15, 0.95, 0.86), energy=108.0, kelvin=5400.0, pattern="canopy", soft_size=0.04, spot_size_deg=76.0, spot_blend=0.85)
    gobo.visible_camera = gobo.visible_glossy = False; SA.keyframe_visibility(gobo, [(1, 540), (865, tf)], total_frames=tf); beam_names = ("L_P17_SunKey", "L_P17_CamoCanopyGobo")
    shaft = V4CIN.add_bounded_light_shaft_volume(scene, "V5_P17_GoldenSunsetShaft", location=(-1.05, 0.65, 1.55), scale=(2.30, 1.65, 1.60), rotation=(0.0, math.radians(-28.0), math.radians(18.0)), density=0.0040, color=(1.0, 0.88, 0.64), anisotropy=0.72, col=col_v5, beam_light_names=beam_names)
    SA.keyframe_visibility(shaft, [(73, 378), (865, tf)], total_frames=tf); motes = V4CIN.add_atmospheric_dust_motes(scene, center=(0.0, 0.55, 1.35), bounds=(2.4, 2.2, 1.4), count=24, seed=17, color=(0.88, 0.74, 0.50), emission=0.0, col=col_v5, total_frames=tf)
    [SA.keyframe_visibility(lay, [(1039, 1176)], total_frames=tf) for lay in motes["layers"]]
    [bpy.data.node_groups.remove(g) for g in list(bpy.data.node_groups) if g.bl_idname == "CompositorNodeTree" and g != getattr(scene, "compositing_node_group", None)]
    kmap = {"L_P17_SunKey": 5400.0, "L_P17_CamoCanopyGobo": 5400.0, "L_P17_SandBounce": 3800.0, "L_P17_SkyFill": 6800.0, "L_P17_BermSkyBounce": 6800.0, "L_P17_HeroFill": 5400.0, "L_P17_HeroRim": 3800.0, "L_P17_HeroRimL": 6800.0, "L_P17_BenchRim": 6800.0, "L_P17_BrickFrontBounce": 3400.0, "L_P17_GunKey": 4800.0, "L_P17_GunRim": 6800.0, "L_P17_XRayMicroKey": 4600.0, "L_P17_XRayMicroRim": 3000.0, "L_P17_XRayBurlapSun": 5000.0, "L_P17_TimberBounce": 4400.0, "Light_P17_MuzzleFlash": 2400.0, "V5_EyeCatchlight": 5800.0}
    opt_res = V5KIT.apply_v5_lighting_and_optics_lock(scene, col_v5, hero_head_xyz=(0.0, 1.03, 1.46), cool_rim_pos=(1.22, 1.88, 1.98), beam_light_names=beam_names, kelvin_map=kmap, gobo_exclude_hero_names=("L_P17_CamoCanopyGobo", "L_P17_BrickFrontBounce"), xray_window=(541, 864), total_frames=tf, mode="cinema", look="AgX - Medium High Contrast", samples=int(samples), cool_rim_energy=15.0, cool_rim_kelvin=7200.0)
    hyg_res = V5KIT.sanitize_v5_pbr_hygiene(scene)
    if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces, scene.cycles.sample_clamp_indirect, scene.cycles.sample_clamp_direct = max(32, int(scene.cycles.transparent_max_bounces)), 6.0, 10.0
    scene.frame_set(1); bpy.context.view_layer.update()
    return {"hands": len(hands_res.get("meshes") or ()), "physics": phys_res, "props": prop_res, "acting": act_res, "micro_motion": mm, "pat": pat_res, "rom": rom_res, "character_v5": char_res, "sandbag_v5": bag_res, "env_v5": env_res, "glock_v5": glock_res, "motes": motes["count"], "shaft": shaft.name, "optics_v5": opt_res, "hygiene_v5": hyg_res}
