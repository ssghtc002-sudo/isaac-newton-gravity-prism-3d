"""p13_r4_beat6b.py — S3-13 QA-R4 Beat 6B Flush Pack, <=6mm Tight Straps, Radial Smoke, Khakis, Boot Rim & Matte Skin (<=240L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p13_v4_fixes as FIX, p13_v4_upgrade as V4UP  # noqa: E402
import studio_animation as SA, studio_v5_episode_kit as V5KIT  # noqa: E402


def _set_fc(blk: Any, path: str, keys: list[tuple[int, float]], interp: str = "CONSTANT") -> None:
    V5KIT._clear_fc(blk, (path,), SA)
    for fr, val in keys:
        setattr(blk, path, float(val)); blk.keyframe_insert(path, frame=int(fr))
    SA.set_fcurve_interp(blk, interp, data_paths=(path,))


def make_radial_smoke_mat(name: str, root: Any, w_keys: list[tuple[int, float]], scroll_keys: list[tuple[int, float]], max_a: float, pow_ni: float = 3.2) -> bpy.types.Material:
    """Feathered 3D-radial + grazing |N.I|^pow + domain-warped noise smoke shader (ZERO hard geometric silhouette edge)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, mp, nw, sc, add, nm, wn, bs, tr, mx, vd = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeVectorMath"))
    tc.object, sc.operation, add.operation, vd.operation = root, "SCALE", "ADD", "DISTANCE"
    sc.inputs["Scale"].default_value, vd.inputs[1].default_value = 0.045, (0.5, 0.5, 0.5)
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 8.5, 3.5
    nm.inputs["Scale"].default_value, nm.inputs["Detail"].default_value, nm.inputs["Roughness"].default_value = 14.5, 5.5, 0.60
    for fr, zv in scroll_keys: mp.inputs["Location"].default_value = (0.0, 0.0, zv); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
    for fr, wv in w_keys: wn.outputs[0].default_value = float(wv) * max_a; wn.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.76, 0.80, 0.86, 1.0), 0.96
    for a, b in ((tc.outputs["Object"], mp.inputs["Vector"]), (tc.outputs["Generated"], vd.inputs[0]), (mp.outputs["Vector"], nw.inputs["Vector"]), (nw.outputs["Color"], sc.inputs[0]), (mp.outputs["Vector"], add.inputs[0]), (sc.outputs["Vector"], add.inputs[1]), (add.outputs["Vector"], nm.inputs["Vector"])):
        nt.links.new(a, b)
    rad = FIX._mr(nt, vd.outputs["Value"], 0.08, 0.44, 1.0, 0.0)
    alf = FIX._mul(nt, FIX._mul(nt, FIX._mul(nt, FIX._ni_pow_and_bypass(nt, pow_ni, None, out), rad), FIX._mr(nt, nm.outputs["Fac"], 0.36, 0.80)), wn.outputs[0])
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bs.outputs["BSDF"], mx.inputs[2])
    FIX._ni_pow_and_bypass(nt, pow_ni, mx.outputs["Shader"], out); return mat


def _rendered_shirt_bvh(shirt: Any) -> tuple[BVHTree, list[Vector]]:
    """Build world-space BVH of ACTUAL rendered shirt (SOLIDIFY enabled; caller disables SUBSURF for speed)."""
    deps = bpy.context.evaluated_depsgraph_get(); ev = shirt.evaluated_get(deps); me = ev.to_mesh(); mw = ev.matrix_world.copy()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.transform(bm, matrix=mw, verts=bm.verts); bm.normal_update()
    bvh = BVHTree.FromBMesh(bm); pts = [v.co.copy() for v in bm.verts]; bm.free(); ev.to_mesh_clear()
    return bvh, pts


def _local_mesh_bvh(ob: Any) -> BVHTree | None:
    if ob is None or ob.type != "MESH" or not ob.data: return None
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update()
    bvh = BVHTree.FromBMesh(bm); bm.free(); return bvh


def _sample_tight_strap(bvh: BVHTree, pts_w: list[Vector], hoist_inv: Matrix, rig_mw: Matrix, sgn: float, pack_ref: tuple[BVHTree, Matrix] | None = None) -> tuple[list[Vector], Vector]:
    """Two-sided BVH-snapped full-loop strap conforming tightly to rendered shirt (<=6mm everywhere) & anchored into pack."""
    rinv = rig_mw.inverted(); pts_r = [rinv @ p for p in pts_w if abs((rinv @ p).x) <= 0.26]
    def _slice_c(z0: float) -> tuple[float, float]:
        sl = [p for p in pts_r if abs(p.z - z0) < 0.032 and abs(p.x) < 0.16]
        return (sum(p.x for p in sl) / len(sl), sum(p.y for p in sl) / len(sl)) if sl else (0.0, -0.04)
    def _sh_z(x0: float, yl: float, yh: float, fb: float) -> float:
        zs = [p.z for p in pts_r if abs(p.x - x0) < 0.024 and yl <= p.y <= yh]
        return (max(zs) + 0.005) if zs else fb
    def _surf_y(x0: float, z0: float, want_max: bool, fb: float) -> float:
        ys = [p.y for p in pts_r if abs(p.x - x0) < 0.028 and abs(p.z - z0) < 0.030]
        return ((max(ys) + 0.005) if want_max else (min(ys) - 0.005)) if ys else fb
    def _side_x(xc: float, z0: float, y0: float, fb: float) -> float:
        xs = [(p.x - xc) * sgn for p in pts_r if abs(p.z - z0) < 0.038 and abs(p.y - y0) < 0.050 and (p.x - xc) * sgn < 0.21]
        return xc + sgn * (max(xs) + 0.005) if xs else fb

    xc_top, yc_top = _slice_c(1.38); x_s = xc_top + sgn * 0.106
    z_top = _sh_z(x_s, yc_top - 0.08, yc_top + 0.08, 1.44)
    z_hi, z_mid, z_lo, z_un = z_top - 0.085, z_top - 0.175, z_top - 0.255, z_top - 0.280
    xc_hi, yc_hi = _slice_c(z_hi); xc_mid, yc_mid = _slice_c(z_mid); xc_un, yc_un = _slice_c(z_un)
    x_side = _side_x(xc_un, z_un, yc_un + 0.01, xc_un + sgn * 0.168)
    ctrl_r = [
        Vector((xc_top + sgn * 0.088, _surf_y(xc_top + sgn * 0.088, z_top - 0.052, True, yc_top + 0.08), z_top - 0.052)),
        Vector((xc_top + sgn * 0.102, _surf_y(xc_top + sgn * 0.102, z_top - 0.014, True, yc_top + 0.05), z_top - 0.010)),
        Vector((x_s, yc_top - 0.012, z_top + 0.006)),
        Vector((xc_hi + sgn * 0.112, _surf_y(xc_hi + sgn * 0.112, z_hi, False, yc_hi - 0.11), z_hi)),
        Vector((xc_mid + sgn * 0.116, _surf_y(xc_mid + sgn * 0.116, z_mid, False, yc_mid - 0.11), z_mid)),
        Vector((xc_un + sgn * 0.132, _surf_y(xc_un + sgn * 0.132, z_lo, False, yc_un - 0.09), z_lo)),
        Vector((x_side, yc_un - 0.032, z_un)), Vector((x_side, yc_un + 0.030, z_un - 0.004)),
        Vector((xc_un + sgn * 0.140, _surf_y(xc_un + sgn * 0.140, z_un - 0.006, True, yc_un + 0.08), z_un - 0.006)),
        Vector((xc_un + sgn * 0.114, _surf_y(xc_un + sgn * 0.114, z_un - 0.006, True, yc_un + 0.09), z_un - 0.006)),
    ]
    pts_cl = FIX._catmull([rig_mw @ p for p in ctrl_r], steps=4)
    def _axis_pt(p_w: Vector) -> Vector:
        pr = rinv @ p_w; xc, yc = _slice_c(min(pr.z, z_top - 0.14))
        return rig_mw @ Vector((xc, yc, min(pr.z, z_top - 0.14)))
    nrms_w = [Vector((0.0, -1.0, 0.0))] * len(pts_cl)
    for _pass in range(4):
        for i in range(len(pts_cl)):
            pw = pts_cl[i]; loc, nrm, _, _ = bvh.find_nearest(pw)
            rad_v = pw - _axis_pt(pw); rad_d = rad_v.normalized() if rad_v.length > 1e-4 else Vector((sgn, 0.0, 0.0))
            if loc is not None and nrm is not None and nrm.length > 1e-5:
                out_d = nrm.normalized() if nrm.dot(rad_d) > 0.0 else (-nrm.normalized() if (-nrm).dot(rad_d) > 0.25 else rad_d)
                pts_cl[i] = loc + out_d * 0.0048; nrms_w[i] = out_d
        if _pass < 3:
            pts_cl = [pts_cl[0]] + [0.22 * pts_cl[i - 1] + 0.56 * pts_cl[i] + 0.22 * pts_cl[i + 1] for i in range(1, len(pts_cl) - 1)] + [pts_cl[-1]]
    if pack_ref is not None:
        pbvh, pmw = pack_ref; pinv, pm3 = pmw.inverted(), pmw.to_3x3()
        for end_i in (0, len(pts_cl) - 1):
            ploc, pnrm, _, _ = pbvh.find_nearest(pinv @ pts_cl[end_i])
            if ploc is not None:
                nw = (pm3 @ pnrm).normalized() if (pnrm and pnrm.length > 1e-5) else Vector()
                pts_cl[end_i] = (pmw @ ploc) - nw * 0.010
    for _ in range(2):
        nrms_w = [nrms_w[0]] + [(0.25 * nrms_w[i - 1] + 0.50 * nrms_w[i] + 0.25 * nrms_w[i + 1]).normalized() for i in range(1, len(nrms_w) - 1)] + [nrms_w[-1]]
    pts_l, h3, verts = [hoist_inv @ p for p in pts_cl], hoist_inv.to_3x3(), []
    for idx, pt in enumerate(pts_l):
        u = idx / float(len(pts_l) - 1); tan = (pts_l[min(len(pts_l) - 1, idx + 1)] - pts_l[max(0, idx - 1)]).normalized()
        nd = (h3 @ nrms_w[idx]); nrm = nd - tan * nd.dot(tan); nrm = nrm.normalized() if nrm.length > 1e-4 else Vector((0.0, -1.0, 0.0))
        lat = tan.cross(nrm); lat = lat.normalized() if lat.length > 1e-4 else Vector((1.0, 0.0, 0.0)); nrm = lat.cross(tan).normalized()
        w_h, t_h = (0.021 if u < 0.72 else SA.lerp(0.021, 0.015, (u - 0.72) / 0.28)), (0.0033 if u < 0.72 else SA.lerp(0.0033, 0.0026, (u - 0.72) / 0.28))
        for k in range(16):
            sx, sy = FIX._se(2.0 * math.pi * k / 16.0, 0.45); verts.append(pt + lat * (w_h * sx) + nrm * (t_h * sy))
    return verts, pts_cl[min(len(pts_cl) - 1, 16)]


def fix_beat6b_and_skin(scene: Any, col: Any, C: Any, ctx: dict[str, Any], pack_fx: dict[str, Any]) -> dict[str, Any]:
    """Hide belt, flush pack, <=6mm tight straps, soft radial smoke, warm khaki chinos, cheek tame, boot rim & matte skin."""
    tf, hero_info, lap_info = int(C.TOTAL_FRAMES), ctx["hero"], ctx["laptops"]
    hf = {**(hero_info.get("parts") or {}), **hero_info}
    rig, body, shirt, jeans, boots = hf.get("rig"), hf.get("body"), hf.get("shirt"), hf.get("jeans"), hf.get("boots")
    if (belt := bpy.data.objects.get("Prop_P13_HeroWaistBelt")) is not None: belt.animation_data_clear(); belt.hide_render = belt.hide_viewport = True

    hoist_root = lap_info.get("hoist_pack_root") or bpy.data.objects.get("P13_HoistPack_Root")
    pack_sh = bpy.data.objects.get("P13_Hoist_PackShell")
    pack_bvh_l = _local_mesh_bvh(pack_sh)
    b6_seq, s_frs = (pack_fx.get("b6_seq") or []), (1260, 1288, 1326, 1350, 1380, tf)
    if rig and shirt and hoist_root:
        keep_v = {rig, shirt, hoist_root, bpy.data.objects.get("V4_P13_CanvasStrap_L"), bpy.data.objects.get("V4_P13_CanvasStrap_R")}
        saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o not in keep_v and o.type in ("MESH", "CURVES") and not o.hide_viewport]
        sh_subs = [(m, m.show_viewport) for m in shirt.modifiers if m.type == "SUBSURF" and m.show_viewport]
        rbw = getattr(scene, "rigidbody_world", None); rbw_en = getattr(rbw, "enabled", False) if rbw else False
        for o, _ in saved_hv: o.hide_viewport = True
        for m, _ in sh_subs: m.show_viewport = False
        if rbw and rbw_en: rbw.enabled = False
        try:
            hoist_root.animation_data_clear(); cached_bvh: dict[int, tuple[BVHTree, list[Vector]]] = {}
            for fr, _rb, _cl in b6_seq:
                scene.frame_set(fr); bpy.context.view_layer.update(); bvh, pts_w = _rendered_shirt_bvh(shirt)
                if fr in s_frs: cached_bvh[fr] = (bvh, pts_w)
                rmw, rinv = rig.matrix_world.copy(), rig.matrix_world.inverted()
                pr = [rinv @ p for p in pts_w if abs((rinv @ p).x) < 0.085]
                y_hi = max((p.y for p in pr if 1.32 <= p.z <= 1.39), default=-0.02)
                y_lo = max((p.y for p in pr if 1.09 <= p.z <= 1.16), default=0.08)
                pitch = max(0.0, min(math.radians(32.0), math.atan2(y_lo - y_hi, 0.23)))
                rot_e = Euler((pitch, math.radians(-0.8 if pitch > 0.15 else 0.0), float(rig.rotation_euler.z)), "XYZ")
                front_off = rot_e.to_matrix() @ Vector((0.0, -0.050, 0.016))
                hoist_root.location = (rmw @ Vector((0.0, 0.5 * (y_hi + y_lo) - 0.010, 1.240))) - front_off; hoist_root.rotation_euler = rot_e
                hoist_root.keyframe_insert("location", frame=fr); hoist_root.keyframe_insert("rotation_euler", frame=fr)
            SA.set_fcurve_interp(hoist_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(hoist_root, "CONSTANT", frames=(1236,))
            def _snap_pass(use_cache: bool) -> None:
                by_s: dict[str, list[Any]] = {"L": [], "R": []}
                for fr in s_frs:
                    scene.frame_set(fr); bpy.context.view_layer.update()
                    bvh, pts_w = (cached_bvh.get(fr) if use_cache else None) or _rendered_shirt_bvh(shirt)
                    pref = (pack_bvh_l, pack_sh.matrix_world.copy()) if (pack_bvh_l and pack_sh) else None
                    h_inv, rmw = hoist_root.matrix_world.inverted(), rig.matrix_world.copy()
                    for side, sgn in (("L", 1.0), ("R", -1.0)): by_s[side].append(_sample_tight_strap(bvh, pts_w, h_inv, rmw, sgn, pref)[0])
                for side in ("L", "R"):
                    st, p_vs = bpy.data.objects.get(f"V4_P13_CanvasStrap_{side}"), by_s[side]
                    if st is None or st.type != "MESH" or not st.data.shape_keys or len(p_vs[0]) != len(st.data.vertices): continue
                    kbs = st.data.shape_keys.key_blocks
                    for idx, v in enumerate(p_vs[0]): st.data.vertices[idx].co = v; kbs["Basis"].data[idx].co = v
                    for si, fr in enumerate(s_frs[1:]):
                        if (sk := kbs.get(f"Fit_{fr}")) is not None:
                            for idx, v in enumerate(p_vs[si + 1]): sk.data[idx].co = v
                    st.data.update()
            _snap_pass(True); shirt.hide_viewport = True; pq: dict[str, Quaternion] = {}
            for fr, r_back, (cl_l, cl_r) in b6_seq:
                scene.frame_set(fr); bpy.context.view_layer.update(); r3 = rig.matrix_world.to_3x3()
                if (s_l := V4UP._eval_strap_grip("L", 16)) is not None:
                    gl = s_l + r3 @ Vector((-0.008, -0.010, 0.0))
                    V4UP._ik_to_grip(rig, "L", gl, tuple(gl + r3 @ Vector((0.24, 0.22, -0.14))), fr, pq, (cl_l, -1.6, -1.6), (tuple(r3 @ Vector((-0.92, -0.10, 0.32))), tuple(r3 @ Vector((-0.22, 0.96, 0.14)))))
                if not r_back and (s_r := V4UP._eval_strap_grip("R", 16)) is not None:
                    gr = s_r + r3 @ Vector((0.008, -0.010, 0.0))
                    V4UP._ik_to_grip(rig, "R", gr, tuple(gr + r3 @ Vector((-0.24, 0.22, -0.14))), fr, pq, (cl_r, 1.6, 1.6), (tuple(r3 @ Vector((0.92, -0.10, 0.32))), tuple(r3 @ Vector((0.22, 0.96, 0.14)))))
            SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(774, 1236))
            shirt.hide_viewport = False; _snap_pass(False)
        finally:
            shirt.hide_viewport = False
            if rbw and rbw_en: rbw.enabled = True
            for m, sv in sh_subs: m.show_viewport = sv
            for o, hv in saved_hv: o.hide_viewport = hv

    # Re-anchor & soften Beat 6B smoke (radial falloff + low density wispy plumes, ZERO hard silhouette edge!)
    scene.frame_set(1350); bpy.context.view_layer.update()
    bp = lap_info.get("hoist_backpack") or bpy.data.objects.get("P13_Hoist_Backpack")
    zw = (bp or hoist_root).matrix_world @ Vector((0.068, 0.024, 0.408)) if (bp or hoist_root) else Vector(pack_fx["zip_world"])
    d_zw = zw - Vector(pack_fx["zip_world"])
    if (w_rt := bpy.data.objects.get("V4_P13_PackSmokeWispRoot")) is not None:
        w_rt.location = zw
        make_radial_smoke_mat("Mat_P13_PackSmokeWisp", w_rt, [(1264, 0.0), (1288, 0.65), (1326, 0.95), (tf, 1.0)], [(1266, 0.0), (tf, -1.15)], max_a=0.19, pow_ni=3.2)
    for c_nm, d_peak in (("V4_P13_PackSmoke_CurlA", 1.55), ("V4_P13_PackSmoke_CurlB", 1.70), ("V4_P13_PackSmoke_CurlC", 1.45)):
        if (co := bpy.data.objects.get(c_nm)) is not None:
            if co.animation_data and co.animation_data.action:
                for fc in SA.iter_action_fcurves(co.animation_data.action, getattr(co.animation_data, "action_slot", None)):
                    if fc.data_path == "location" and 0 <= fc.array_index < 3:
                        dv = float(d_zw[fc.array_index])
                        for kp in fc.keyframe_points: kp.co.y += dv; kp.handle_left.y += dv; kp.handle_right.y += dv
            if co.data and co.data.materials and (nt := co.data.materials[0].node_tree) is not None:
                for nd in nt.nodes:
                    if nd.type == "TEX_NOISE": nd.inputs["Scale"].default_value, nd.inputs["Distortion"].default_value = 3.8, 2.1
                    elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["From Max"].default_value) - 0.72) < 0.05:
                        nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.05, 0.58
                    elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["From Min"].default_value) - 0.26) < 0.05:
                        nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.36, 0.82
                if nt.animation_data and nt.animation_data.action:
                    for fc in SA.iter_action_fcurves(nt.animation_data.action, getattr(nt.animation_data, "action_slot", None)):
                        if "V4_PlumeDensity" in fc.data_path:
                            pk = max((kp.co.y for kp in fc.keyframe_points), default=1.0)
                            if pk > 1e-4:
                                fac = d_peak / pk
                                for kp in fc.keyframe_points: kp.co.y *= fac; kp.handle_left.y *= fac; kp.handle_right.y *= fac
    if (l_sb := bpy.data.objects.get("L_P13_PackSmoke_VolumetricBeam")) is not None: V5KIT._cap_energy(l_sb, 24.0, SA)

    # Warm khaki chinos contrasting cleanly vs slate-indigo shirt
    if jeans is not None and jeans.data and jeans.data.materials and (mj := jeans.data.materials[0]) is not None and mj.node_tree:
        ntj = mj.node_tree
        if (bsj := next((x for x in ntj.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            for lk in list(bsj.inputs["Base Color"].links) + list(bsj.inputs["Roughness"].links): ntj.links.remove(lk)
            ao, aom = ntj.nodes.new("ShaderNodeAmbientOcclusion"), ntj.nodes.new("ShaderNodeMix")
            ao.samples, ao.inputs["Distance"].default_value = 8, 0.09
            aom.data_type, aom.blend_type, aom.clamp_factor, aom.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.55
            aom.inputs[6].default_value = (0.18, 0.145, 0.095, 1.0)
            ntj.links.new(ao.outputs["Color"], aom.inputs[7]); ntj.links.new(aom.outputs[2], bsj.inputs["Base Color"])
            bsj.inputs["Roughness"].default_value, bsj.inputs["Metallic"].default_value = 0.86, 0.0
            for k, v in (("Specular IOR Level", 0.12), ("Diffuse Roughness", 0.78), ("Sheen Weight", 0.24), ("Sheen Roughness", 0.75)):
                if k in bsj.inputs: bsj.inputs[k].default_value = v
            if (st_s := bsj.inputs.get("Sheen Tint")) is not None:
                for lk in list(st_s.links): ntj.links.remove(lk)
                st_s.default_value = (0.28, 0.23, 0.16, 1.0)
    if (jst := hf.get("jeans_stitch")) is not None: jst.animation_data_clear(); jst.hide_render = jst.hide_viewport = True

    # Tame Beat 6B cheek specular & add subtle low warm boot rim on viewer's-right boot (f1440)
    b4b0, b4b1 = C.BEATS["4B_XRAY_FLATTEN"]
    if (l_cr := bpy.data.objects.get("L_V5_HeroCoolRim")) is not None and l_cr.data:
        _set_fc(l_cr.data, "energy", [(1, 16.0), (b4b0 - 1, 16.0), (b4b0, 0.0), (b4b1, 0.0), (b4b1 + 1, 16.0), (1236, 16.0), (1237, 7.5), (tf, 7.5)])
    if (l_pr := bpy.data.objects.get("L_P13_Beat6BPackRim")) is not None and hasattr(l_pr, "light_linking"):
        pack_ll = [bpy.data.objects.get(nm) for nm in ("P13_Hoist_PackShell", "P13_Hoist_ZipperPulls", "V4_P13_CanvasStrap_L", "V4_P13_CanvasStrap_R", "V4_P13_PackSmokeWisp_A", "V4_P13_PackSmokeWisp_B")]
        l_pr.light_linking.receiver_collection = V5KIT._reset_ll_col(bpy, "LL_P13_Beat6BPackOnly", [o for o in pack_ll if o is not None])
    V5KIT._remove_light(bpy, "L_P13_Beat6BBootRim")
    if boots is not None:
        ld_b = bpy.data.lights.new("L_P13_Beat6BBootRim_Data", type="AREA"); ld_b.shape, ld_b.size, ld_b.energy = "SQUARE", 0.36, 0.0
        for k, v in (("use_temperature", True), ("temperature", 3400.0), ("spread", math.radians(82.0)), ("diffuse_factor", 0.85), ("specular_factor", 0.70)):
            if hasattr(ld_b, k): setattr(ld_b, k, v)
        lo_b = bpy.data.objects.new("L_P13_Beat6BBootRim", ld_b); lo_b.location = Vector((0.64, 1.82, 0.36))
        lo_b.rotation_euler = (Vector((0.18, 1.57, 0.05)) - lo_b.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo_b.visible_camera = lo_b.visible_transmission = False
        if hasattr(lo_b, "visible_volume_scatter"): lo_b.visible_volume_scatter = False
        if hasattr(lo_b, "light_linking"): lo_b.light_linking.receiver_collection = V5KIT._reset_ll_col(bpy, "LL_P13_BootsOnly", [boots])
        col.objects.link(lo_b); _set_fc(ld_b, "energy", [(1, 0.0), (1236, 0.0), (1237, 11.0), (tf, 11.0)]); FIX.set_vis_clean(lo_b, [(1237, tf)], tf)

    # Matte skin (Roughness 0.50, Spec <= 0.24, Coat <= 0.02, preserve TEX_IMAGE) + HUANG-safe hair lock
    sk_n = 0
    for m in ({m for m in body.data.materials if m and m.node_tree} if (body and body.data) else ()):
        low, nt = m.name.lower(), m.node_tree
        if any(t in low for t in ("nail", "brow", "lash", "eye", "teeth", "tongue", "lip")) or not any(t in low for t in (".body", ".ear", "skin")): continue
        if (rmr := nt.nodes.get("V5_Skin_RghMR")) is not None: rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.50, 0.56
        if (tzr := nt.nodes.get("V5_Skin_TZR")) is not None: tzr.inputs[3].default_value = 0.49
        if (cmr := nt.nodes.get("V5_Skin_CoatMR")) is not None: cmr.inputs["To Min"].default_value, cmr.inputs["To Max"].default_value = 0.0, 0.02
        if (bs := next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)) is not None:
            sp_in = bs.inputs["Specular IOR Level"]
            if sp_in.is_linked and sp_in.links[0].from_node.name != "R4_SkinSpecClamp":
                src = sp_in.links[0].from_socket; nt.links.remove(sp_in.links[0])
                cl = nt.nodes.new("ShaderNodeClamp"); cl.name = "R4_SkinSpecClamp"; cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = 0.14, 0.24
                nt.links.new(src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], sp_in)
            elif not sp_in.is_linked: sp_in.default_value = 0.24
        sk_n += 1
    for key in ("hair", "babyhair"):
        if (ob := hf.get(key)) is not None and ob.type == "CURVES":
            for m in (ob.data.materials or ()):
                if not (m and m.node_tree): continue
                if (mm := m.node_tree.nodes.get("V5_Hair_MelMR")) is not None: mm.inputs["To Min"].default_value, mm.inputs["To Max"].default_value = 0.68, 0.76
                if (rm := m.node_tree.nodes.get("V5_Hair_RghMR")) is not None: rm.inputs["To Min"].default_value, rm.inputs["To Max"].default_value = 0.30, 0.38
                if (hp := next((x for x in m.node_tree.nodes if x.type == "BSDF_HAIR_PRINCIPLED"), None)) is not None and not hp.inputs["Reflection"].is_linked:
                    hp.inputs["Reflection"].default_value = min(0.48, float(hp.inputs["Reflection"].default_value))
    return {"belt_hidden": True, "khakis": True, "boot_rim": bool(boots), "skin": sk_n}
