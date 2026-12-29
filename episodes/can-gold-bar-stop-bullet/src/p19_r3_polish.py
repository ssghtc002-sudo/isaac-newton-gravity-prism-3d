"""p19_r3_polish.py — S3-19 QA-R3 Polish: Beat 3 BVH SDF Grip, Wardrobe/Hem/Belt/Cuff, Hair/Crater & Floor Cracks (<= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p19_hero_acting as ACT, studio_animation as SA, studio_v5_character as V5CHAR, studio_v5_episode_kit as V5KIT  # noqa: E402

_PALM_BONES = ("wrist.R", "metacarpal1.R", "metacarpal2.R", "metacarpal3.R", "metacarpal4.R", "finger1-1.R")
_ALL_HAND_R = ("wrist.R", "metacarpal1.R", "metacarpal2.R", "metacarpal3.R", "metacarpal4.R", *(f"finger{i}-{s}.R" for i in range(1, 6) for s in (1, 2, 3)))

def _is_inside(bvh: BVHTree, pl: Vector) -> bool:
    hits, org, d = 0, pl.copy(), Vector((0.831, 0.417, 0.369)).normalized()
    for _ in range(12):
        if (loc := bvh.ray_cast(org, d)[0]) is None: break
        hits += 1; org = loc + d * 1e-4
    return (hits % 2) == 1

def _sd_mm(bvh: BVHTree, pw: Vector, mw: Matrix, inv: Matrix, inv_t3: Matrix) -> tuple[float, Vector]:
    pl = inv @ pw; loc_l, nrm_l, _, _ = bvh.find_nearest(pl)
    if loc_l is None: return 999.0, Vector((1.0, 0.0, 0.0))
    diff, nw = pw - (mw @ loc_l), (inv_t3 @ nrm_l).normalized()
    return (-diff.length if (diff.dot(nw) < 0.0 and _is_inside(bvh, pl)) else diff.length) * 1000.0, nw

def _near_bone_pts(body: Any, rig: Any, dg: Any, bone_names: tuple[str, ...], rad: float) -> list[Vector]:
    """Extract evaluated world-space body skin vertices within `rad` of the given bone capsules (MASK-safe)."""
    segs = [(rig.matrix_world @ pb.head, rig.matrix_world @ pb.tail) for bn in bone_names if (pb := rig.pose.bones.get(bn)) is not None]
    if not segs: return []
    xs, ys, zs = [p.x for a, b in segs for p in (a, b)], [p.y for a, b in segs for p in (a, b)], [p.z for a, b in segs for p in (a, b)]
    x0, x1, y0, y1, z0, z1 = min(xs) - rad, max(xs) + rad, min(ys) - rad, max(ys) + rad, min(zs) - rad, max(zs) + rad
    ev = body.evaluated_get(dg); mw, me, r2, pts = ev.matrix_world, ev.to_mesh(), rad * rad, []
    try:
        for v in me.vertices:
            pw = mw @ v.co
            if not (x0 <= pw.x <= x1 and y0 <= pw.y <= y1 and z0 <= pw.z <= z1): continue
            for a, b in segs:
                ab = b - a; l2 = ab.length_squared; t = 0.0 if l2 < 1e-10 else max(0.0, min(1.0, (pw - a).dot(ab) / l2))
                if (pw - (a + ab * t)).length_squared <= r2: pts.append(pw); break
    finally: ev.to_mesh_clear()
    return pts


def _finger_euls(idx: int, curl_deg: float) -> tuple[tuple[str, Euler], ...]:
    if idx == 1:
        return (("finger1-1.R", Euler((math.radians(12.0 + 0.35 * curl_deg), 0.0, math.radians(8.0)), "XYZ")),
                ("finger1-2.R", Euler((math.radians(8.0 + 0.45 * curl_deg), 0.0, 0.0), "XYZ")),
                ("finger1-3.R", Euler((math.radians(6.0 + 0.35 * curl_deg), 0.0, 0.0), "XYZ")))
    sp = {2: -4.0, 3: 1.0, 4: 2.5, 5: 4.5}[idx]
    return ((f"finger{idx}-1.R", Euler((math.radians(curl_deg * 0.36), 0.0, math.radians(sp)), "XYZ")),
            (f"finger{idx}-2.R", Euler((math.radians(curl_deg * 0.40), 0.0, 0.0), "XYZ")),
            (f"finger{idx}-3.R", Euler((math.radians(curl_deg * 0.24), 0.0, 0.0), "XYZ")))


def _set_finger_curl(rig: Any, idx: int, curl_deg: float, fr: int) -> None:
    for bn, eul in _finger_euls(idx, curl_deg):
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(fr))


def refine_beat3_hand_sdf_grip(scene: Any, hero: dict[str, Any], bar: dict[str, Any], C: Any) -> dict[str, Any]:
    """Fast (<1s) BVH 3D SDF palm-clearance (>=2.5mm) + all-finger flush contact (<=2.0mm, zero clip!) across Beat 3."""
    rig, body, gbar = hero.get("rig"), hero.get("body"), bar.get("gold_bar")
    if rig is None or body is None or gbar is None: return {"refined": 0}
    keep = {rig, body, gbar}
    saved_vis = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and o.type in ("MESH", "CURVES", "VOLUME") and not o.hide_viewport]
    for o, _ in saved_vis: o.hide_viewport = True
    try:
        scene.frame_set(528); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        bvh = BVHTree.FromObject(gbar, dg); gev = gbar.evaluated_get(dg)
        gmw = gev.matrix_world.copy(); ginv = gmw.inverted(); ginv_t3 = ginv.transposed().to_3x3()
        import p19_v5_upgrade as V5UP  # noqa: PLC0415
        arig, a3_r_hf = ACT._AnalyticalRig(rig), ((-0.44, 0.36, 0.82), (-0.84, 0.54, -0.06))
        b3_frames, contact_set = (451, 480, 492, 510, 528, 558, 588, 608, 624), {492, 510, 528, 558, 588}
        pq: dict[str, Any] = {}; stats: dict[int, dict[str, float]] = {}
        for fr in b3_frames:  # Pass 1: Lock palm clearance cleanly outside bar (2.5..6.5mm on contact, >=5mm approach/retreat)
            scene.frame_set(fr); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            rig_mw, wr_pb = rig.matrix_world.copy(), rig.pose.bones.get("wrist.R")
            if wr_pb is None: continue
            wr_tgt, pole_w, clav_d = rig_mw @ wr_pb.head, Vector((0.260, 0.240, 0.880)), (1.0, -3.5, 2.0)
            q_base = {pb.name: (pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.to_quaternion()) for pb in rig.pose.bones}
            for _ in range(7):
                dg = bpy.context.evaluated_depsgraph_get()
                p_sds = [_sd_mm(bvh, p, gmw, ginv, ginv_t3) for p in _near_bone_pts(body, rig, dg, _PALM_BONES, 0.032)]
                min_p, req_p = min((s for s, _ in p_sds), default=99.0), (2.6 if fr in contact_set else 5.0)
                if (fr in contact_set and 2.6 <= min_p <= 6.2) or (fr not in contact_set and min_p >= req_p): break
                if min_p < req_p:
                    _, worst_n = min(p_sds, key=lambda t: t[0])
                    step_v = (worst_n * 0.65 + Vector((0.84, -0.54, 0.0)) * 0.35).normalized() * ((req_p - min_p + 0.8) * 0.001)
                else:
                    step_v = Vector((-0.84, 0.54, 0.0)).normalized() * ((min_p - 4.2) * 0.00085)
                wr_tgt = wr_tgt + step_v; q_map = dict(q_base); arig.solve_arm_ik("R", rig_mw, wr_tgt, pole_w, clav_d, a3_r_hf, q_map)
                for bn in ("clavicle.R", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R"):
                    if bn in q_map: ACT._set_q_local(rig, bn, q_map[bn], fr, pq); q_base[bn] = q_map[bn]
                bpy.context.view_layer.update()
        V5UP._fix_forearm_twist_and_rom(rig)  # Lock wrist/forearm ROM BEFORE finger curls!
        for fr in b3_frames:  # Pass 2: Analytical FK sweep + skin-exact nudges on ALL 5 fingers + zero-pen guard!
            scene.frame_set(fr); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            rig_mw, wr_pb = rig.matrix_world.copy(), rig.pose.bones.get("wrist.R")
            q_base = {pb.name: (pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.to_quaternion()) for pb in rig.pose.bones}
            if fr in contact_set:
                for f_idx, c_lo, c_hi, skin_r in ((2, -18.0, 72.0, 7.6), (3, -12.0, 112.0, 7.8), (4, -10.0, 118.0, 7.4), (5, -10.0, 122.0, 6.8), (1, -24.0, 72.0, 9.0)):
                    best_c, best_err, tip_bn = 35.0, 9999.0, f"finger{f_idx}-3.R"
                    for c_try in np.linspace(c_lo, c_hi, 25):
                        qt = dict(q_base)
                        for bn, eul in _finger_euls(f_idx, float(c_try)): qt[bn] = eul.to_quaternion()
                        mt = arig.fk_mat(tip_bn, qt, {}); tip_w, mid_w = rig_mw @ (mt @ Vector((0.0, arig.length[tip_bn], 0.0))), rig_mw @ mt.translation
                        sd_b = min(_sd_mm(bvh, tip_w, gmw, ginv, ginv_t3)[0], _sd_mm(bvh, mid_w, gmw, ginv, ginv_t3)[0])
                        err = abs(sd_b - (skin_r + 1.0)) if sd_b >= skin_r else (150.0 + (skin_r - sd_b) * 25.0)
                        if err < best_err: best_err, best_c = err, float(c_try)
                    _set_finger_curl(rig, f_idx, best_c, fr)
                    for bn, eul in _finger_euls(f_idx, best_c): q_base[bn] = eul.to_quaternion()
                bpy.context.view_layer.update()
                for _ in range(5):
                    dg = bpy.context.evaluated_depsgraph_get(); changed = False
                    for f_idx, c_lo, c_hi in ((2, -26.0, 78.0), (3, -18.0, 118.0), (4, -14.0, 124.0), (5, -14.0, 128.0), (1, -28.0, 78.0)):
                        f_pts = _near_bone_pts(body, rig, dg, (f"finger{f_idx}-1.R", f"finger{f_idx}-2.R", f"finger{f_idx}-3.R"), 0.015)
                        f_min = min((_sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in f_pts), default=99.0)
                        pb1 = rig.pose.bones.get(f"finger{f_idx}-1.R")
                        cur_c = (math.degrees(pb1.rotation_euler.x) - (12.0 if f_idx == 1 else 0.0)) / (0.35 if f_idx == 1 else 0.36) if pb1 else 30.0
                        if f_min < 0.45 and cur_c > c_lo + 0.5:
                            _set_finger_curl(rig, f_idx, max(c_lo, cur_c - max(2.5, (1.0 - f_min) * 3.8)), fr); changed = True
                        elif 1.85 < f_min < 45.0 and cur_c < c_hi - 0.5:
                            _set_finger_curl(rig, f_idx, min(c_hi, cur_c + min(20.0, (f_min - 0.9) * 1.9)), fr); changed = True
                    if not changed: break
                    bpy.context.view_layer.update()
            # Final zero-penetration micro-wrist push (if any proximal knuckle/finger skin still < +0.4mm)
            for _ in range(3):
                dg = bpy.context.evaluated_depsgraph_get()
                h_sds = [_sd_mm(bvh, p, gmw, ginv, ginv_t3) for p in _near_bone_pts(body, rig, dg, _ALL_HAND_R, 0.024)]
                min_h, worst_n = min(h_sds, key=lambda t: t[0]) if h_sds else (99.0, Vector((1.0, 0.0, 0.0)))
                if min_h >= 0.4 or wr_pb is None: break
                wr_cur = rig_mw @ wr_pb.head + (worst_n * 0.75 + Vector((0.84, -0.54, 0.0)) * 0.25).normalized() * ((0.9 - min_h) * 0.001)
                q_map = dict(q_base); arig.solve_arm_ik("R", rig_mw, wr_cur, Vector((0.260, 0.240, 0.880)), (1.0, -3.5, 2.0), a3_r_hf, q_map)
                for bn in ("upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R"):
                    if bn in q_map: ACT._set_q_local(rig, bn, q_map[bn], fr, pq); q_base[bn] = q_map[bn]
                bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            p_fin = _near_bone_pts(body, rig, dg, _PALM_BONES, 0.032); h_fin = _near_bone_pts(body, rig, dg, _ALL_HAND_R, 0.024)
            stats[fr] = {"palm_mm": round(min((_sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in p_fin), default=99.0), 2), "hand_mm": round(min((_sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in h_fin), default=99.0), 2)}
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(624,))
        return {"refined": len(stats), "f528": stats.get(528), "f560": stats.get(560)}
    finally:
        for o, hv in saved_vis: o.hide_viewport = hv
        bpy.context.view_layer.update()


def _build_tailored_hero_belt(hero: dict[str, Any], col: Any, z_belt: float, C: Any) -> bpy.types.Object | None:
    """Contoured 3D espresso leather belt + brushed steel buckle rigged via ARMATURE to match jeans waist 1:1."""
    rig, jeans = hero.get("rig"), (hero.get("parts") or {}).get("jeans")
    if rig is None or jeans is None or jeans.type != "MESH": return None
    if (old := bpy.data.objects.get("Prop_P19_HeroBelt")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    jco = np.array([v.co[:] for v in jeans.data.vertices], np.float32)
    band = jco[(jco[:, 2] >= z_belt - 0.030) & (jco[:, 2] <= z_belt + 0.030)]
    if len(band) < 12: return None
    xc, yc = float(np.mean(band[:, 0])), float(np.mean(band[:, 1]))
    nu, hh, th = 48, 0.017, 0.0045
    ring_in, ring_out = [], []
    for i in range(nu):
        ang = math.tau * i / float(nu); dx, dy = math.cos(ang), math.sin(ang); r_max = 0.125
        for p in band:
            px, py = float(p[0]) - xc, float(p[1]) - yc; da = (math.atan2(py, px) - ang + math.pi) % math.tau - math.pi
            if abs(da) < 0.24: r_max = max(r_max, math.hypot(px, py))
        ring_in.append(r_max + 0.0040); ring_out.append(r_max + 0.0040 + th)
    for _ in range(2):
        ring_in = [0.25 * ring_in[(i - 1) % nu] + 0.50 * ring_in[i] + 0.25 * ring_in[(i + 1) % nu] for i in range(nu)]
        ring_out = [r + th for r in ring_in]
    bm = bmesh.new(); v_grid = []
    for i in range(nu):
        ang = math.tau * i / float(nu); ca, sa = math.cos(ang), math.sin(ang); ri, ro = ring_in[i], ring_out[i]
        v_grid.append([bm.verts.new((xc + ri * ca, yc + ri * sa, z_belt - hh)), bm.verts.new((xc + ro * ca, yc + ro * sa, z_belt - hh)), bm.verts.new((xc + ro * ca, yc + ro * sa, z_belt + hh)), bm.verts.new((xc + ri * ca, yc + ri * sa, z_belt + hh))])
    for i in range(nu):
        ni = (i + 1) % nu
        for k in range(4):
            nk = (k + 1) % 4; f = bm.faces.new((v_grid[i][k], v_grid[ni][k], v_grid[ni][nk], v_grid[i][nk])); f.smooth = (k in (1, 3)); f.material_index = 0
    # Beveled brushed-steel front buckle centered on -Y waist
    y_fr = min(yc + ring_out[i] * math.sin(math.tau * i / float(nu)) for i in range(nu) if math.sin(math.tau * i / float(nu)) < -0.7)
    for c, sz in (((xc, y_fr - 0.0028, z_belt + hh + 0.0018), (0.044, 0.0046, 0.0046)), ((xc, y_fr - 0.0028, z_belt - hh - 0.0018), (0.044, 0.0046, 0.0046)), ((xc - 0.020, y_fr - 0.0028, z_belt), (0.005, 0.0046, 2.0 * hh + 0.007)), ((xc + 0.020, y_fr - 0.0028, z_belt), (0.005, 0.0046, 2.0 * hh + 0.007)), ((xc - 0.004, y_fr - 0.0034, z_belt), (0.0032, 0.0032, 2.0 * hh))):
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*sz, 1.0)))
        for f in {f for v in res["verts"] for f in v.link_faces}: f.material_index, f.smooth = 1, False
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    m_lt = bpy.data.materials.get("Mat_P19_BeltLeather") or bpy.data.materials.new("Mat_P19_BeltLeather")
    m_lt.use_nodes = True; nt = m_lt.node_tree; nt.nodes.clear(); o_l, b_l = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    b_l.inputs["Base Color"].default_value, b_l.inputs["Roughness"].default_value, b_l.inputs["Metallic"].default_value = (0.042, 0.024, 0.014, 1.0), 0.44, 0.0
    if "Specular IOR Level" in b_l.inputs: b_l.inputs["Specular IOR Level"].default_value = 0.42
    nt.links.new(b_l.outputs["BSDF"], o_l.inputs["Surface"])
    m_bk = bpy.data.materials.get("Mat_V5_VaultBrushedStainless") or bpy.data.materials.get("P19_MildSteel_Ref") or m_lt
    me = bpy.data.meshes.new("Mesh_Prop_P19_HeroBelt"); me.materials.append(m_lt); me.materials.append(m_bk)
    bm.to_mesh(me); bm.free(); me.update(); ob = bpy.data.objects.new("Prop_P19_HeroBelt", me); ob.parent = rig; col.objects.link(ob)
    # Copy nearest waist vertex weights from jeans so belt deforms 1:1 with trousers!
    for vg in jeans.vertex_groups: ob.vertex_groups.new(name=vg.name)
    for v in me.vertices:
        di = int(np.argmin(np.sum((jco - np.array(v.co[:], np.float32)) ** 2, axis=1)))
        for g in jeans.data.vertices[di].groups:
            if g.weight > 0.01: ob.vertex_groups[jeans.vertex_groups[g.group].name].add([v.index], g.weight, "REPLACE")
    am = ob.modifiers.new("Armature", "ARMATURE"); am.object = rig; am.use_deform_preserve_volume = True
    SA.keyframe_visibility(ob, [(int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0]), int(C.TOTAL_FRAMES))], total_frames=int(C.TOTAL_FRAMES))
    return ob


def polish_beat6_wardrobe_and_cuff(scene: Any, hero: dict[str, Any], col: Any, C: Any) -> dict[str, Any]:
    """Post-V5 slate-navy shirt vs charcoal trousers contrast, leveled horizontal hem, cuff taper & 3D leather belt."""
    parts = hero.get("parts") or {}; shirt, jeans, rig = parts.get("shirt"), parts.get("jeans"), hero.get("rig")
    if shirt is not None and shirt.data and shirt.data.materials:
        V5CHAR._upgrade_uv_cloth_mat(shirt.data.materials[0], (0.048, 0.092, 0.172), (0.78, 0.86), 0.50, 0.0)
    if jeans is not None and jeans.data and jeans.data.materials:
        V5CHAR._upgrade_uv_cloth_mat(jeans.data.materials[0], (0.015, 0.015, 0.018), (0.82, 0.90), 0.40, 0.0)
    if (rm := bpy.data.materials.get("Mat_P19_CollarRim_Dark")) is not None and rm.use_nodes and (rb := next((x for x in rm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        rb.inputs["Base Color"].default_value = (0.028, 0.056, 0.112, 1.0)
    z_belt = 0.965
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_r3_sculpted"):
        me = shirt.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
        side_m = (np.abs(co[:, 0]) >= 0.12) & (np.abs(co[:, 0]) <= 0.19) & (co[:, 2] < 1.08)
        z_side = float(np.min(co[side_m, 2])) if np.any(side_m) else 0.965
        z_hem = z_side + 0.010; z_belt = z_hem - 0.014
        # 1. Level V-pointed leotard shirttail cleanly to horizontal hem + subtle untucked waist ease
        torso_m = np.abs(co[:, 0]) < 0.21
        low_m = torso_m & (co[:, 2] < z_hem + 0.060)
        if np.any(low_m):
            z_cur = co[low_m, 2]
            t_hem = np.clip((z_hem + 0.060 - z_cur) / 0.12, 0.0, 1.0)
            co[low_m, 2] = np.maximum(z_cur, z_hem - 0.004 * (1.0 - t_hem))
            rad_xy = np.hypot(co[low_m, 0], co[low_m, 1] - 0.01) + 1e-6
            ease = 0.0065 * np.clip((z_hem + 0.075 - co[low_m, 2]) / 0.075, 0.0, 1.0)
            co[low_m, 0] += (co[low_m, 0] / rad_xy) * ease; co[low_m, 1] += ((co[low_m, 1] - 0.01) / rad_xy) * ease
        # 2. Gently relax boxy deltoid shoulder puff downward
        sh_m = (np.abs(co[:, 0]) > 0.135) & (np.abs(co[:, 0]) < 0.235) & (co[:, 2] > 1.41)
        if np.any(sh_m):
            w_sh = np.clip((co[sh_m, 2] - 1.41) / 0.07, 0.0, 1.0) * np.clip((0.235 - np.abs(co[sh_m, 0])) / 0.06, 0.0, 1.0)
            co[sh_m, 2] -= 0.0055 * w_sh
        # 3. Close dark wrist-cuff gap (gentle inward taper at distal sleeve rim keeping >= 38mm forearm clearance)
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            b_lo = rig.data.bones.get(f"lowerarm01.{s}") if (rig and rig.type == "ARMATURE") else None
            b_wr = rig.data.bones.get(f"wrist.{s}") if (rig and rig.type == "ARMATURE") else None
            if b_lo is None or b_wr is None: continue
            p0, p1 = np.array(b_lo.head_local, np.float32), np.array(b_wr.head_local, np.float32)
            ax = p1 - p0; alen = max(1e-5, float(np.linalg.norm(ax))); u_ax = ax / alen
            t_arm = ((co - p0) @ u_ax) / alen; cuff_m = ((co[:, 0] * sgn) > 0.34) & (t_arm > 0.78)
            if np.any(cuff_m):
                proj = p0 + np.outer(t_arm[cuff_m] * alen, u_ax); rad_v = co[cuff_m] - proj
                r_len = np.linalg.norm(rad_v, axis=1, keepdims=True) + 1e-6
                w_cf = np.clip((t_arm[cuff_m] - 0.78) / 0.18, 0.0, 1.0)[:, None]
                r_tgt = np.maximum(0.038, r_len * (1.0 - 0.18 * w_cf))
                co[cuff_m] = proj + rad_v * (r_tgt / r_len)
        me.vertices.foreach_set("co", co.reshape(-1)); me.update(); shirt["_r3_sculpted"] = True
    belt = _build_tailored_hero_belt(hero, col, z_belt, C)
    return {"z_belt": round(z_belt, 4), "belt": belt.name if belt else None}


def polish_hair_kicker_crater_and_cradle_mats(scene: Any, col: Any, hero: dict[str, Any], bar: dict[str, Any], C: Any) -> dict[str, Any]:
    """HUANG espresso hair balance (Mel 0.66..0.76, Rgh 0.30..0.38, Refl 0.50, NO HairOnly kicker), Crater Fill & Nylon/Alum PBR."""
    tf = int(C.TOTAL_FRAMES); parts = hero.get("parts") or {}; hair_tuned = 0
    V5KIT._remove_light(bpy, "L_P19_HeroCrownKicker")
    for key in ("hair", "babyhair"):
        if (ob := parts.get(key)) is None or not getattr(ob, "data", None): continue
        for mat in (ob.data.materials or ()):
            if not (mat and mat.use_nodes and mat.node_tree): continue
            for nd in mat.node_tree.nodes:
                if nd.name == "V5_Hair_MelMR": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.66, 0.76
                elif nd.name == "V5_Hair_RghMR": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.30, 0.38
                elif nd.type == "BSDF_HAIR_PRINCIPLED":
                    for k, v in (("Melanin Redness", 0.28), ("Coat", 0.0), ("Reflection", 0.50), ("Secondary Reflection", 0.45)):
                        if k in nd.inputs and not nd.inputs[k].is_linked: nd.inputs[k].default_value = v
                    hair_tuned += 1
    # Warm grazing crater fill for Beat 4A chunky gold spall droplets & crater lip (625..792)
    V5KIT._remove_light(bpy, "L_P19_CraterGrazingFill")
    ld_cg = bpy.data.lights.new("L_P19_CraterGrazingFill_Data", type="AREA")
    V5KIT._set_attrs(ld_cg, shape="DISK", size=0.14, energy=15.0, use_temperature=True, temperature=3000.0, color=(1.0, 1.0, 1.0), spread=math.radians(82.0))
    lo_cg = bpy.data.objects.new("L_P19_CraterGrazingFill", ld_cg); lo_cg.location = Vector((-0.22, 0.16, 1.24))
    lo_cg.rotation_euler = (Vector((0.0, float(C.Y_BAR_FRONT), float(C.Z_LINE))) - lo_cg.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    V5KIT._set_attrs(lo_cg, visible_camera=False, visible_transmission=False, visible_volume_scatter=False)
    col.objects.link(lo_cg)
    spall_objs = [o for o in bpy.data.objects if o.name.startswith(("VFX_P19_GoldShaving_", "V4_P19_GoldCurl"))]
    ll_cg = V5KIT._reset_ll_col(bpy, "LL_P19_CraterGrazing", (bar.get("gold_bar"), bar.get("petals"), *spall_objs))
    if hasattr(lo_cg, "light_linking"): lo_cg.light_linking.receiver_collection = ll_cg
    SA.keyframe_visibility(lo_cg, [(int(C.BEATS["4A_CLAY_CRATER_PEEL"][0]), int(C.BEATS["4A_CLAY_CRATER_PEEL"][1]))], total_frames=tf)
    if (mn := bpy.data.materials.get("P19_Tactical_Nylon")) is not None and mn.use_nodes and (bs := next((x for x in mn.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)):
        for nd in mn.node_tree.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                nd.inputs[6].default_value, nd.inputs[7].default_value = (0.020, 0.023, 0.028, 1.0), (0.036, 0.042, 0.052, 1.0)
        if not bs.inputs["Base Color"].is_linked: bs.inputs["Base Color"].default_value = (0.026, 0.030, 0.038, 1.0)
        for k, v in (("Roughness", 0.78), ("Sheen Weight", 0.30), ("Specular IOR Level", 0.22)):
            if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
    return {"hair_tuned": hair_tuned, "crater_fill": lo_cg.name}


def build_floor_impact_cracks_and_sync_dust(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Detect exact baked 27-lb gold bar floor impact frame/XY, build radial granite cracks & sync floor dust puff."""
    tf, drop_bar = int(C.TOTAL_FRAMES), bpy.data.objects.get("V4_P19_DroppedGoldBar")
    f_hit, ix, iy = int(getattr(C, "BAR_FLOOR_HIT_FRAME", 1309)), -0.18, 0.36
    if drop_bar is not None and drop_bar.type == "MESH":
        sv_d = [(o, o.hide_viewport) for o in bpy.data.objects if o != drop_bar and o.type in ("MESH", "CURVES", "VOLUME", "ARMATURE") and not o.hide_viewport]
        try:
            [setattr(o, "hide_viewport", True) for o, _ in sv_d]
            for fr in range(1296, 1335):
                scene.frame_set(fr); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
                ev = drop_bar.evaluated_get(dg); mw = ev.matrix_world; me = ev.to_mesh(); pts = [mw @ v.co for v in me.vertices]; ev.to_mesh_clear()
                if pts and min(p.z for p in pts) <= 0.015: f_hit, ix, iy = fr, sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts); break
        finally:
            [setattr(o, "hide_viewport", hv) for o, hv in sv_d]
    if (old := bpy.data.objects.get("V5_P19_FloorImpactCracks")) is not None: bpy.data.objects.remove(old, do_unlink=True)
    bm, zc = bmesh.new(), 0.0007
    def _strip(pts: list[tuple[float, float]], w0: float, w1: float) -> None:
        rows = []
        for idx, (x, y) in enumerate(pts):
            u = idx / float(max(1, len(pts) - 1)); hw = (w0 * (1.0 - u) + w1 * u) * 0.5
            p0, p1 = pts[max(0, idx - 1)], pts[min(len(pts) - 1, idx + 1)]
            tx, ty = p1[0] - p0[0], p1[1] - p0[1]; ln = max(1e-6, math.hypot(tx, ty)); nx, ny = -ty / ln, tx / ln
            rows.append((bm.verts.new((x - nx * hw, y - ny * hw, zc)), bm.verts.new((x + nx * hw, y + ny * hw, zc))))
        [setattr(bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0])), "smooth", False) for i in range(len(rows) - 1)]
    for k in range(10):
        ang = math.tau * k / 10.0 + 0.22 * math.sin(k * 2.7); ln_m = 0.14 + 0.14 * ((k * 5) % 4) / 3.0
        pts = [(ix + (r := ln_m * (s / 6.0)) * math.cos(a := ang + 0.14 * math.sin(s * 1.9 + k)), iy + r * math.sin(a)) for s in range(7)]
        _strip(pts, 0.0042, 0.0005)
        if k % 2 == 0:
            bx, by = pts[3]; ba = ang + (0.58 if k % 4 == 0 else -0.58)
            _strip([(bx + (r := 0.075 * (s / 3.0)) * math.cos(ba + 0.12 * s), by + r * math.sin(ba + 0.12 * s)) for s in range(4)], 0.0024, 0.0004)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    m_ck = bpy.data.materials.get("Mat_P19_FloorCrackFissure") or bpy.data.materials.new("Mat_P19_FloorCrackFissure")
    m_ck.use_nodes = True; nt = m_ck.node_tree; nt.nodes.clear(); o_c, b_c = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    b_c.inputs["Base Color"].default_value, b_c.inputs["Roughness"].default_value, b_c.inputs["Metallic"].default_value = (0.008, 0.009, 0.011, 1.0), 0.90, 0.0
    if "Specular IOR Level" in b_c.inputs: b_c.inputs["Specular IOR Level"].default_value = 0.06
    nt.links.new(b_c.outputs["BSDF"], o_c.inputs["Surface"])
    me = bpy.data.meshes.new("Mesh_V5_P19_FloorImpactCracks"); me.materials.append(m_ck); bm.to_mesh(me); bm.free(); me.update()
    cr_ob = bpy.data.objects.new("V5_P19_FloorImpactCracks", me); cr_ob.visible_shadow = False; col.objects.link(cr_ob)
    SA.keyframe_visibility(cr_ob, [(f_hit, tf)], total_frames=tf)
    if (dust := bpy.data.objects.get("V4_P19_FloorSlamDustSmoke") or bpy.data.objects.get("V4_P19_FloorSlamDust")) is not None: dust.location = Vector((ix, iy, 0.045))
    return {"f_hit": f_hit, "impact_xy": (round(ix, 3), round(iy, 3)), "cracks": cr_ob.name}


def apply_p19_r3_polish(scene: Any, col: Any, hero: dict[str, Any], bar: dict[str, Any], gun: dict[str, Any], C: Any) -> dict[str, Any]:
    """Run all S3-19 QA-R3 polish passes: Beat 3 BVH SDF grip (ROM-locked), hair/crater/nylon polish & baked floor cracks."""
    _ = gun
    return {"beat3_sdf": refine_beat3_hand_sdf_grip(scene, hero, bar, C), "hair_crater": polish_hair_kicker_crater_and_cradle_mats(scene, col, hero, bar, C), "floor_cracks": build_floor_impact_cracks_and_sync_dust(scene, col, C)}
