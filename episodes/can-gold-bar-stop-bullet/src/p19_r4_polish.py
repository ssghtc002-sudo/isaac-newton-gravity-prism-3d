"""p19_r4_polish.py — S3-19 QA-R4 Character Grip & Surface-Locked Straps + Floor Tails Orchestrator (<=285L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p19_hero_acting as ACT, p19_r3_polish as R3P, p19_r4_props as R4PR, studio_animation as SA  # noqa: E402

_ALL_HAND_R = ("wrist.R", "metacarpal1.R", "metacarpal2.R", "metacarpal3.R", "metacarpal4.R", *(f"finger{i}-{s}.R" for i in range(1, 6) for s in (1, 2, 3)))
_PALM_R = ("wrist.R", "metacarpal1.R", "metacarpal2.R", "metacarpal3.R", "metacarpal4.R")


def _closed_finger_euls(idx: int, curl_deg: float, splay_override: float | None = None, mcp_deg: float | None = None) -> tuple[tuple[str, Euler], ...]:
    if idx == 1:
        sp = -26.0 if splay_override is None else splay_override
        return (("finger1-1.R", Euler((math.radians(8.0 + 0.38 * curl_deg), math.radians(14.0), math.radians(sp)), "XYZ")),
                ("finger1-2.R", Euler((math.radians(8.0 + 0.36 * curl_deg), 0.0, 0.0), "XYZ")),
                ("finger1-3.R", Euler((math.radians(6.0 + 0.28 * curl_deg), 0.0, 0.0), "XYZ")))
    sp = ({2: -1.0, 3: 0.0, 4: 0.8, 5: 1.8}[idx]) if splay_override is None else splay_override
    c1 = (curl_deg * 0.34) if mcp_deg is None else mcp_deg
    rem = max(0.0, curl_deg - c1)
    return ((f"finger{idx}-1.R", Euler((math.radians(c1), 0.0, math.radians(sp)), "XYZ")),
            (f"finger{idx}-2.R", Euler((math.radians(rem * 0.62), 0.0, 0.0), "XYZ")),
            (f"finger{idx}-3.R", Euler((math.radians(rem * 0.38), 0.0, 0.0), "XYZ")))


def _key_finger(rig: Any, idx: int, curl_deg: float, fr: int, sp: float | None = None, mcp_deg: float | None = None) -> None:
    for bn, eul in _closed_finger_euls(idx, curl_deg, sp, mcp_deg):
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", eul; pb.keyframe_insert("rotation_euler", frame=int(fr))


def fix_beat3_closed_grip_and_clean_face(scene: Any, hero: dict[str, Any], bar: dict[str, Any], C: Any) -> dict[str, Any]:
    """Close index/middle/ring/pinky naturally together on +X gold chamfer (0..1.5mm), thumb on front-right chamfer & hide stray nub."""
    for nm in ("P19_Gold_ScratchGroove", "P19_Gold_ScratchCurl"):
        if (ob := bpy.data.objects.get(nm)) is not None:
            ob.animation_data_clear(); ob.hide_render = ob.hide_viewport = True
    rig, body, gbar = hero.get("rig"), hero.get("body"), bar.get("gold_bar")
    if rig is None or body is None or gbar is None: return {"fixed": 0}
    keep = {rig, body, gbar}
    sv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and o.type in ("MESH", "CURVES", "VOLUME") and not o.hide_viewport]
    for o, _ in sv: o.hide_viewport = True
    try:
        scene.frame_set(528); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        bvh = BVHTree.FromObject(gbar, dg); gev = gbar.evaluated_get(dg)
        gmw = gev.matrix_world.copy(); ginv = gmw.inverted(); ginv_t3 = ginv.transposed().to_3x3()
        import p19_v5_upgrade as V5UP  # noqa: PLC0415
        arig, pq = ACT._AnalyticalRig(rig), {}
        hframe = ((-0.16, 0.94, 0.30), (-0.98, -0.18, -0.02))
        pole_w, clav_d = Vector((0.26, 0.14, 1.00)), (1.0, -3.5, 2.0)
        b3_frames, contact_set = (451, 480, 492, 510, 528, 558, 588, 608, 624), {492, 510, 528, 558, 588}
        stats: dict[int, dict[str, Any]] = {}
        for fr in b3_frames:
            scene.frame_set(fr); bpy.context.view_layer.update()
            for fi, cv in ((2, 22.0), (3, 22.0), (4, 23.0), (5, 24.0), (1, 18.0)): _key_finger(rig, fi, cv if fr in contact_set else 14.0, fr)
            rig_mw = rig.matrix_world.copy(); w_sc = float(C.fingernail_scratch_at(fr))
            off_x = 0.028 if fr in (451, 624) else (0.014 if fr in (480, 608) else 0.0)
            wr_tgt = Vector((0.088 + off_x, 0.333 - off_x * 0.3, 1.152 - 0.012 * w_sc))
            q_base = {pb.name: (pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.to_quaternion()) for pb in rig.pose.bones}
            for _ in range(8):
                q_map = dict(q_base); arig.solve_arm_ik("R", rig_mw, wr_tgt, pole_w, clav_d, hframe, q_map)
                for bn in ("clavicle.R", "upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R"):
                    if bn in q_map: ACT._set_q_local(rig, bn, q_map[bn], fr, pq); q_base[bn] = q_map[bn]
                bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
                h_sds = [R3P._sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in R3P._near_bone_pts(body, rig, dg, _ALL_HAND_R, 0.022)]
                min_h, req_h = min(h_sds, default=99.0), (2.2 if fr in contact_set else 10.0)
                if (fr in contact_set and 2.2 <= min_h <= 3.6) or (fr not in contact_set and min_h >= req_h): break
                if min_h < req_h: wr_tgt = wr_tgt + Vector((1.0, 0.0, 0.0)) * ((req_h - min_h + 0.4) * 0.001)
                else: wr_tgt = wr_tgt + Vector((-1.0, 0.0, 0.0)) * min(0.014, (min_h - 2.8) * 0.00085)
        V5UP._fix_forearm_twist_and_rom(rig)
        for fr in b3_frames:
            scene.frame_set(fr); bpy.context.view_layer.update(); rig_mw = rig.matrix_world.copy()
            c_base = 22.0 if fr in contact_set else 14.0
            curls = {2: c_base, 3: c_base, 4: c_base + 1.0, 5: c_base + 2.0, 1: 18.0 if fr in contact_set else 10.0}
            if fr in contact_set:
                for _ in range(12):
                    dg = bpy.context.evaluated_depsgraph_get()
                    f_mins = {fi: min((R3P._sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in R3P._near_bone_pts(body, rig, dg, (f"finger{fi}-1.R", f"finger{fi}-2.R", f"finger{fi}-3.R"), 0.015)), default=99.0) for fi in (2, 3, 4, 5)}
                    avg_d, min_d = sum(f_mins.values()) / 4.0, min(f_mins.values())
                    if min_d < 0.45: c_base = max(4.0, c_base - max(1.5, (0.80 - min_d) * 2.8))
                    elif avg_d > 1.15: c_base = min(84.0, c_base + min(10.0, (avg_d - 0.75) * 2.0))
                    else: break
                    for fi, off in ((2, 0.0), (3, 0.0), (4, 1.0), (5, 2.0)): curls[fi] = max(4.0, min(86.0, c_base + off)); _key_finger(rig, fi, curls[fi], fr)
                    bpy.context.view_layer.update()
                mcp_lock = c_base * 0.34
                for _ in range(16):
                    dg = bpy.context.evaluated_depsgraph_get(); changed = False
                    for fi in (2, 3, 4, 5):
                        f_pts = R3P._near_bone_pts(body, rig, dg, (f"finger{fi}-1.R", f"finger{fi}-2.R", f"finger{fi}-3.R"), 0.015)
                        f_min = min((R3P._sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in f_pts), default=99.0)
                        lo, hi = max(4.0, c_base - 8.0), min(112.0, c_base + 52.0)
                        if f_min < 0.42 and curls[fi] > lo + 0.3:
                            curls[fi] = max(lo, curls[fi] - max(1.2, (0.75 - f_min) * 2.8)); _key_finger(rig, fi, curls[fi], fr, mcp_deg=mcp_lock); changed = True
                        elif f_min > 1.18 and curls[fi] < hi - 0.3:
                            curls[fi] = min(hi, curls[fi] + min(10.0, (f_min - 0.72) * 2.4)); _key_finger(rig, fi, curls[fi], fr, mcp_deg=mcp_lock); changed = True
                    if not changed: break
                    bpy.context.view_layer.update()
                best_t = (999.0, 20.0, -26.0)
                for sp_t in (-44.0, -34.0, -24.0, -14.0, -4.0):
                    for cv_t in range(-12, 72, 6):
                        _key_finger(rig, 1, float(cv_t), fr, sp=sp_t); bpy.context.view_layer.update()
                        dg = bpy.context.evaluated_depsgraph_get()
                        d1 = min((R3P._sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in R3P._near_bone_pts(body, rig, dg, ("finger1-1.R", "finger1-2.R", "finger1-3.R"), 0.015)), default=99.0)
                        sc_t = abs(d1 - 0.75) + (100.0 if d1 < 0.38 else 0.0)
                        if sc_t < best_t[0]: best_t = (sc_t, float(cv_t), sp_t)
                _key_finger(rig, 1, best_t[1], fr, sp=best_t[2]); bpy.context.view_layer.update()
            wr_pb = rig.pose.bones.get("wrist.R")
            q_base = {pb.name: (pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.to_quaternion()) for pb in rig.pose.bones}
            for _ in range(6):
                dg = bpy.context.evaluated_depsgraph_get()
                h_sds = [R3P._sd_mm(bvh, p, gmw, ginv, ginv_t3) for p in R3P._near_bone_pts(body, rig, dg, _ALL_HAND_R, 0.022)]
                min_h, worst_n = min(h_sds, key=lambda t: t[0]) if h_sds else (99.0, Vector((1.0, 0.0, 0.0)))
                if min_h >= 0.30 or wr_pb is None: break
                wr_cur = rig_mw @ wr_pb.head + (worst_n * 0.72 + Vector((1.0, 0.0, 0.0)) * 0.28).normalized() * ((0.50 - min_h) * 0.001)
                q_map = dict(q_base); arig.solve_arm_ik("R", rig_mw, wr_cur, pole_w, clav_d, hframe, q_map)
                for bn in ("upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R"):
                    if bn in q_map: ACT._set_q_local(rig, bn, q_map[bn], fr, pq); q_base[bn] = q_map[bn]
                bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            stats[fr] = {f"f{fi}": round(min((R3P._sd_mm(bvh, p, gmw, ginv, ginv_t3)[0] for p in R3P._near_bone_pts(body, rig, dg, (f"finger{fi}-1.R", f"finger{fi}-2.R", f"finger{fi}-3.R"), 0.015)), default=99.0), 2) for fi in (1, 2, 3, 4, 5)}
        V5UP._fix_forearm_twist_and_rom(rig)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(624,))
        return {"f528": stats.get(528), "f558": stats.get(558)}
    finally:
        for o, hv in sv: o.hide_viewport = hv
        bpy.context.view_layer.update()


def _add_normal_ribbon(bm: Any, pts: list[Vector], nrms: list[Vector], hw: float, th: float, mi: int = 0, b_idx: int = -1, edge_lr: list[tuple[Vector, Vector, Vector, Vector]] | None = None) -> list[list[Any]]:
    """Loft flat surface-hugging nylon strap ribbon aligned strictly to shirt surface normals (zero twisted edges!)."""
    rings = []
    for i, (p, n) in enumerate(zip(pts, nrms)):
        if edge_lr is not None:
            p_l, n_l, p_r, n_r = edge_lr[i]
            rings.append([bm.verts.new(p_l - n_l * th), bm.verts.new(p_r - n_r * th), bm.verts.new(p_r + n_r * th), bm.verts.new(p_l + n_l * th)])
        else:
            t = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            n_o = (n - t * n.dot(t)); n_o = n_o.normalized() if n_o.length > 1e-5 else Vector((0.0, -1.0, 0.0))
            u = t.cross(n_o).normalized()
            rings.append([bm.verts.new(p - u * hw - n_o * th), bm.verts.new(p + u * hw - n_o * th), bm.verts.new(p + u * hw + n_o * th), bm.verts.new(p - u * hw + n_o * th)])
    for i in range(len(rings) - 1):
        for k in range(4):
            nk = (k + 1) % 4; f = bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k])); f.material_index, f.smooth = mi, (k in (0, 2))
    bm.faces.new(tuple(reversed(rings[0]))).material_index = mi; bm.faces.new(tuple(rings[-1])).material_index = mi
    if 0 < b_idx < len(pts) - 1:
        p, n = pts[b_idx], nrms[b_idx]; t = (pts[b_idx + 1] - pts[b_idx - 1]).normalized()
        n_o = (n - t * n.dot(t)).normalized(); pb = p + n_o * 0.0005
        for dl, dhw, dth, bmi in ((0.0072, 0.0024, 0.0004, 1), (0.0020, 0.0010, 0.0007, 2)):
            _add_normal_ribbon(bm, [pb - t * dl, pb + t * dl], [n_o, n_o], hw + dhw, th + dth, bmi, -1)
    return rings


def rebuild_surface_locked_straps_and_floor_tails(scene: Any, col: Any, hero: dict[str, Any], bar: dict[str, Any], C: Any) -> dict[str, Any]:
    """Outer-torso BVH-locked dual shoulder straps + narrow sternum strap (|X|<=0.105m, 0 arm clip, <=5mm gap on 1140..1283) + floor tails."""
    c_root, c_straps, shirt, rig = bar.get("chest_root"), bar.get("chest_straps"), (hero.get("parts") or {}).get("shirt"), hero.get("rig")
    if c_root is None or c_straps is None or shirt is None: return {"straps": 0}
    tf, b6_0, f_snap = int(C.TOTAL_FRAMES), int((C.BEATS.get("6B_SHOCK_HEADSHOT") or C.BEATS["6A_ARMOR_STRAP_HERO"])[0]), int(getattr(C, "STRAP_SNAP_FRAME", 1284))
    sample_frs = (b6_0, 1150, 1162, 1175, 1188, 1200, 1212, 1224, 1236, 1248, 1260, 1268, 1274, f_snap - 1)
    arm_gids = {g.index for g in shirt.vertex_groups if any(t in g.name.lower() for t in ("upperarm", "lowerarm", "wrist", "hand", "finger", "metacarpal"))}
    keep = {shirt, rig, c_root}
    sv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep and o.type in ("MESH", "CURVES", "VOLUME") and not o.hide_viewport]
    sampled: dict[int, list[tuple[list[Vector], list[Vector], list[tuple[Vector, Vector, Vector, Vector]]]]] = {}
    try:
        [setattr(o, "hide_viewport", True) for o, _ in sv]
        for fr in sample_frs:
            scene.frame_set(fr); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            smw, sinv = shirt.matrix_world.copy(), shirt.matrix_world.inverted(); sinv_t3 = sinv.transposed().to_3x3()
            cmw, cinv = c_root.matrix_world.copy(), c_root.matrix_world.inverted(); cinv3 = cinv.to_3x3()
            sev = shirt.evaluated_get(dg); sme = sev.to_mesh()
            t_w = [smw @ v.co for v in sme.vertices]
            is_t = [sum(g.weight for g in v.groups if g.group in arm_gids) < 0.45 for v in sme.vertices]
            t_pts = [p for p, ok in zip(t_w, is_t) if ok]
            ch_pts = [p for p in t_pts if abs(p.z - cmw.translation.z) < 0.14] or t_pts
            xc = 0.5 * (min(p.x for p in ch_pts) + max(p.x for p in ch_pts))
            yc = 0.5 * (min(p.y for p in ch_pts) + max(p.y for p in ch_pts))
            z_hi = cmw.translation.z + 0.14
            out_polys = [
                list(p.vertices) for p in sme.polygons
                if all(is_t[vi] for vi in p.vertices)
                and ((pc := smw @ p.center) - Vector((xc, yc, min(pc.z, z_hi)))).dot((sinv_t3 @ p.normal).normalized()) > 0.01
            ]
            sev.to_mesh_clear()
            bvh = BVHTree.FromPolygons(t_w, out_polys)
            def _proj(pw: Vector, off_m: float = 0.0020) -> tuple[Vector, Vector]:
                loc, nrm, _, _ = bvh.find_nearest(pw)
                nw = nrm.normalized() if nrm is not None and nrm.length > 1e-5 else Vector((0.0, -1.0, 0.0))
                return (loc + nw * off_m if loc is not None else pw), nw
            def _pack_ribbon(w_pts: list[Vector], w_nrms: list[Vector], hw: float, off_m: float) -> tuple[list[Vector], list[Vector], list[tuple[Vector, Vector, Vector, Vector]]]:
                elr = []
                for i, (p, n) in enumerate(zip(w_pts, w_nrms)):
                    t = (w_pts[min(len(w_pts) - 1, i + 1)] - w_pts[max(0, i - 1)]).normalized()
                    n_o = (n - t * n.dot(t)); n_o = n_o.normalized() if n_o.length > 1e-5 else Vector((0.0, -1.0, 0.0))
                    u = t.cross(n_o).normalized()
                    p_l, n_l = _proj(p - u * hw, off_m); p_r, n_r = _proj(p + u * hw, off_m)
                    elr.append((cinv @ p_l, (cinv3 @ n_l).normalized(), cinv @ p_r, (cinv3 @ n_r).normalized()))
                return [cinv @ p for p in w_pts], [(cinv3 @ n).normalized() for n in w_nrms], elr
            ribbons: list[tuple[list[Vector], list[Vector], list[tuple[Vector, Vector, Vector, Vector]]]] = []
            sh_world: list[list[Vector]] = []
            for sx in (1.0, -1.0):
                top_pts = [p for p in t_pts if 0.068 <= sx * (p.x - xc) <= 0.112 and p.z > cmw.translation.z + 0.06]
                z_top = max((p.z for p in top_pts), default=cmw.translation.z + 0.22)
                y_crest = sum(p.y for p in top_pts if p.z > z_top - 0.025) / max(1, sum(1 for p in top_pts if p.z > z_top - 0.025))
                p_anc = cmw @ Vector((sx * 0.044, 0.024, 0.068)); p_bk = cmw @ Vector((sx * 0.072, 0.240, -0.020))
                p_a0, n_a0 = _proj(p_anc, 0.0020)
                w_pts, w_nrms = [p_a0], [n_a0]
                for k in range(1, 17):
                    u = k / 16.0; xw = xc + sx * (0.044 + 0.046 * (math.sin(math.pi * min(1.0, u * 1.10)) ** 0.72))
                    if u <= 0.50:
                        v = u / 0.50; zw = p_a0.z * (1.0 - v) + (z_top + 0.003) * v; yw = (p_a0.y - 0.010) * (1.0 - v) + (y_crest - 0.012) * v
                    else:
                        v = (u - 0.50) / 0.50; zw = (z_top + 0.003) * (1.0 - v) + p_bk.z * v; yw = (y_crest + 0.012) * (1.0 - v) + (p_bk.y + 0.024) * v
                    pp, nn = _proj(Vector((xw, yw, zw)), 0.0020); w_pts.append(pp); w_nrms.append(nn)
                for _ in range(3):
                    for k in range(1, len(w_pts) - 1): w_pts[k], w_nrms[k] = _proj(0.25 * w_pts[k - 1] + 0.50 * w_pts[k] + 0.25 * w_pts[k + 1], 0.0020)
                sh_world.append(w_pts); ribbons.append(_pack_ribbon(w_pts, w_nrms, 0.0115, 0.0020))
            # Narrow upper-sternum cross-strap strictly between the two shoulder straps (|X| <= 0.095m, 0 arm/forearm/side-rib contact!)
            p_l, p_r = sh_world[0][3], sh_world[1][3]
            x_pts, x_nrms = [], []
            for k in range(9):
                u = k / 8.0; q = p_l.lerp(p_r, u)
                pp, nn = _proj(Vector((q.x, q.y - 0.008, q.z)), 0.0022); x_pts.append(pp); x_nrms.append(nn)
            for _ in range(2):
                for k in range(1, len(x_pts) - 1): x_pts[k], x_nrms[k] = _proj(0.25 * x_pts[k - 1] + 0.50 * x_pts[k] + 0.25 * x_pts[k + 1], 0.0022)
            ribbons.append(_pack_ribbon(x_pts, x_nrms, 0.0080, 0.0022))
            sampled[fr] = ribbons
    finally:
        [setattr(o, "hide_viewport", hv) for o, hv in sv]
    def _build_verts(fr: int) -> list[Vector]:
        bm = bmesh.new()
        for idx, (pts, nrms, elr) in enumerate(sampled[fr]):
            hw, th, bi = (0.0115, 0.0011, 4) if idx < 2 else (0.0080, 0.0010, 4)
            _add_normal_ribbon(bm, pts, nrms, hw, th, 0, b_idx=bi, edge_lr=elr)
        bm.verts.ensure_lookup_table(); cos = [v.co.copy() for v in bm.verts]
        if fr == b6_0:
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
            if c_straps.data.shape_keys: c_straps.data.shape_keys.animation_data_clear(); [c_straps.shape_key_remove(kb) for kb in list(c_straps.data.shape_keys.key_blocks)[::-1]]
            bm.to_mesh(c_straps.data); c_straps.data.update()
        bm.free(); return cos
    _build_verts(b6_0); c_straps.shape_key_add(name="Basis", from_mix=False)
    sk_list = []
    for fr in sample_frs[1:]:
        cos = _build_verts(fr); sk = c_straps.shape_key_add(name=f"Strap_{fr}", from_mix=False)
        for vi, co in enumerate(cos):
            if vi < len(sk.data): sk.data[vi].co = co
        sk_list.append((fr, sk))
    for _, (fr_t, sk) in enumerate(sk_list):
        for fr in sample_frs: sk.value = 1.0 if fr == fr_t else 0.0; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(c_straps.data.shape_keys, "LINEAR"); SA.keyframe_visibility(c_straps, [(b6_0, f_snap - 1)], total_frames=tf)
    drop_cr = bpy.data.objects.get("V5_P19_DroppedCradle")
    cr_pos = {}
    for fr in (1284, 1290, 1298, 1308, 1316, 1335):
        scene.frame_set(fr); bpy.context.view_layer.update()
        cr_pos[fr] = drop_cr.matrix_world.translation.copy() if drop_cr else Vector((0.10, 0.42, 0.04))
    m_ny = bpy.data.materials.get("P19_Tactical_Nylon")
    m_st = bpy.data.materials.get("P19_MildSteel_Ref") or bpy.data.materials.get("P19_ToolSteel_Dark") or m_ny
    tails = []
    for side, sgn, off_fl, yaw_fl in (("L", 1.0, Vector((0.15, -0.05, 0.0)), 0.55), ("R", -1.0, Vector((-0.09, 0.14, 0.0)), -1.15)):
        nm = f"V5_P19_SnappedStrapTail_{side}"
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        bm_t = bmesh.new()
        p_air = [Vector((0.020 * math.sin(u * 2.8) * sgn, -0.030 * u, 0.14 - 0.28 * u)) for u in np.linspace(0.0, 1.0, 12)]
        n_air = [Vector((0.0, -1.0, 0.15)).normalized() for _ in p_air]
        _add_normal_ribbon(bm_t, p_air, n_air, 0.0125, 0.0017, 0, b_idx=4); bmesh.ops.recalc_face_normals(bm_t, faces=list(bm_t.faces)); bm_t.normal_update()
        me_t = bpy.data.meshes.new(f"Mesh_{nm}"); [me_t.materials.append(m) for m in (m_ny, m_st, m_st) if m is not None]; bm_t.to_mesh(me_t); bm_t.free()
        ob_t = bpy.data.objects.new(nm, me_t); col.objects.link(ob_t); ob_t.shape_key_add(name="Basis", from_mix=False)
        bm_f = bmesh.new()
        p_fl = [Vector(((u - 0.5) * 0.28, 0.028 * math.sin(u * 4.4) * sgn, 0.0022)) for u in np.linspace(0.0, 1.0, 12)]
        n_fl = [Vector((0.0, 0.0, 1.0)) for _ in p_fl]
        _add_normal_ribbon(bm_f, p_fl, n_fl, 0.0125, 0.0017, 0, b_idx=4); bm_f.verts.ensure_lookup_table()
        sk_f = ob_t.shape_key_add(name="FloorFlat", from_mix=False)
        for vi, v in enumerate(bm_f.verts):
            if vi < len(sk_f.data): sk_f.data[vi].co = v.co.copy()
        bm_f.free()
        c_end = Vector((cr_pos[1335].x + off_fl.x, cr_pos[1335].y + off_fl.y, 0.001))
        for fr, loc, rot, fv in (
            (f_snap, Vector((sgn * 0.095, 0.695, 1.18)), Euler((0.12, 0.0, sgn * 0.2), "XYZ"), 0.0),
            (1290, Vector((cr_pos[1290].x + sgn * 0.065, cr_pos[1290].y - 0.045, cr_pos[1290].z + 0.06)), Euler((0.25, sgn * 0.35, sgn * 0.3), "XYZ"), 0.08),
            (1304, Vector((cr_pos[1308].x + off_fl.x * 0.65, cr_pos[1308].y + off_fl.y * 0.65, 0.28)), Euler((0.35, 0.0, yaw_fl * 0.6), "XYZ"), 0.45),
            (1316, c_end, Euler((0.0, 0.0, yaw_fl), "XYZ"), 1.0), (tf, c_end, Euler((0.0, 0.0, yaw_fl), "XYZ"), 1.0),
        ):
            ob_t.location, ob_t.rotation_euler, sk_f.value = loc, rot, fv
            ob_t.keyframe_insert("location", frame=fr); ob_t.keyframe_insert("rotation_euler", frame=fr); sk_f.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(ob_t, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(ob_t.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob_t, [(f_snap, tf)], total_frames=tf); tails.append(ob_t.name)
    return {"straps_keys": len(sample_frs), "floor_tails": tails}


def apply_p19_r4_polish(scene: Any, col: Any, hero: dict[str, Any], bar: dict[str, Any], gun: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Execute all QA-R4 surgical geometry/rig/PBR passes (keeps HUANG hair safe & all files <= 350L)."""
    _ = xray
    return {
        "beat3_grip": fix_beat3_closed_grip_and_clean_face(scene, hero, bar, C),
        "mushroom": R4PR.enhance_bullet_mushroom_flare(gun),
        "wardrobe_r4": R4PR.fix_shirt_hem_belt_contrast_and_elbows(scene, col, hero, C),
        "straps_r4": rebuild_surface_locked_straps_and_floor_tails(scene, col, hero, bar, C),
        "cracks_r4": R4PR.rebuild_recessed_granite_cracks_under_bar(scene, col, C),
        "steel_r4": R4PR.unify_steel_bar_box_pbr(bar),
    }
