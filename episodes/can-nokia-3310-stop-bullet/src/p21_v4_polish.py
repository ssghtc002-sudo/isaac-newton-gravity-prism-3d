"""p21_v4_polish.py — S3-21 Nokia 3310 V4.3 X-Ray/Breach, Keypad/LCD Shards, Cast-Iron Vise & Rewind Polish."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # noqa: E402

def _upgrade_xray_and_phone3_breach_v43(col: Any, nokia: dict[str, Any], C: Any) -> dict[str, Any]:
    """f0842 X-Ray IOR=1.00 + bezel leak clamp + brushed NiMH/PCB denting + f1116 Phone 3 solid 3D layered breach."""
    tf, mats = int(C.TOTAL_FRAMES), (nokia.get("materials") or {})
    if (mg := bpy.data.materials.get("Mat_V4_BallisticLens_clear")) is not None and mg.use_nodes and mg.node_tree:
        nt = mg.node_tree; nt.nodes.clear()
        out, tr, gl, lw, lp, geo, m1, m_bf, m_sh = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader"))
        tr.inputs["Color"].default_value, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.96, 0.98, 1.0, 1.0), 0.01, 0.04
        for a, b in ((lw.outputs["Fresnel"], m1.inputs[0]), (tr.outputs["BSDF"], m1.inputs[1]), (gl.outputs["BSDF"], m1.inputs[2]), (geo.outputs["Backfacing"], m_bf.inputs[0]), (m1.outputs["Shader"], m_bf.inputs[1]), (tr.outputs["BSDF"], m_bf.inputs[2]), (lp.outputs["Is Shadow Ray"], m_sh.inputs[0]), (m_bf.outputs["Shader"], m_sh.inputs[1]), (tr.outputs["BSDF"], m_sh.inputs[2]), (m_sh.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    for dnm in ("P21_Stack_P1_Damage", "P21_Stack_P2_Damage"):
        if (do := bpy.data.objects.get(dnm)) is not None: SA.keyframe_visibility(do, [(989, int(C.BEATS["6A_PHONE4_REVEAL"][0]) - 1)], total_frames=tf)
    clamped = 0
    for m in bpy.data.materials:
        if not (m and m.use_nodes and m.node_tree): continue
        is_cut, is_xr = ("_P21XRayCut" in m.name), m.name.startswith("Mat_P21_XRay_")
        if is_cut or is_xr:
            for nd in m.node_tree.nodes:
                if nd.type == "MAP_RANGE" and 0.028 <= float(nd.inputs["From Min"].default_value) <= 0.032 and float(nd.inputs["To Min"].default_value) > 0.9 and float(nd.inputs["To Max"].default_value) < 0.1:
                    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = (0.0301, 0.0307) if is_cut else (0.0292, 0.0298); clamped += 1
        if m.name == "Mat_P21_XRay_NiMHBattery":
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_WAVE": nd.bands_direction, nd.inputs["Scale"].default_value, nd.inputs["Distortion"].default_value = "Z", 14.0, 0.25
                elif nd.type == "BSDF_PRINCIPLED": nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value, nd.inputs["Anisotropic"].default_value = 0.90, 0.24, 0.55
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MIX":
                    if not nd.inputs[6].is_linked: nd.inputs[6].default_value = (0.24, 0.28, 0.34, 1.0)
                    if not nd.inputs[7].is_linked: nd.inputs[7].default_value = (0.44, 0.48, 0.54, 1.0)
                elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 0.56) < 0.05: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.06, 0.12
        elif m.name == "Mat_P21_XRay_GreenPCB":
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_WAVE": nd.inputs["Scale"].default_value *= 1.65
                elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["From Min"].default_value) - 0.86) < 0.04: nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = 0.91, 0.96
                elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 0.48) < 0.05: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.06, 0.18
                elif nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MIX" and not nd.inputs[6].is_linked: nd.inputs[6].default_value = (0.014, 0.15, 0.048, 1.0)
        elif m.name in ("Mat_P21_XRay_Polycarb", "Mat_P21_XRay_BackPlate"):
            for nd in m.node_tree.nodes:
                if nd.type == "MAP_RANGE" and abs(float(nd.inputs["To Max"].default_value) - 0.42) < 0.05: nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.05, 0.14
                elif nd.type == "BSDF_PRINCIPLED" and m.name == "Mat_P21_XRay_BackPlate": nd.inputs["Emission Strength"].default_value = 0.06
    for onm in ("Hero_P21_XRay_FrontShell", "Hero_P21_XRay_SteelMidframe", "Hero_P21_XRay_GreenPCB", "Hero_P21_XRay_PCB_SMDs", "Hero_P21_XRay_NiMHBattery", "Hero_P21_XRay_RearShell"):
        if (xo := bpy.data.objects.get(onm)) is not None and xo.data.shape_keys:
            ref = xo.data.shape_keys.key_blocks[0].data
            for kb in xo.data.shape_keys.key_blocks[1:]:
                for i in range(len(ref)):
                    co0, dv = ref[i].co, kb.data[i].co - ref[i].co
                    if dv.length < 1e-6: continue
                    sc = min(1.30, (math.exp(-((co0.z / 0.0092) ** 2)) / max(0.015, math.exp(-((co0.z / 0.0155) ** 2)))) * 1.18)
                    kb.data[i].co = co0 + Vector((dv.x * sc, dv.y * sc, dv.z * sc * 0.85))
    if (old_b := bpy.data.objects.get("V4_P21_Phone3_BreachCore")) is not None: bpy.data.objects.remove(old_b, do_unlink=True)
    bm, nu = bmesh.new(), 24  # Proud y=+0.0176..+0.0146 seals P3_Split hole cleanly behind WedgedSlug (+0.0208)!
    rings = [[bm.verts.new((r * math.cos(a), 0.0176 - 0.0029 * ((r / 0.0108) ** 2), r * math.sin(a))) for k in range(nu) for a in (math.tau * k / nu,)] for r in (0.0032, 0.0062, 0.0088, 0.0108)]
    vc = bm.verts.new((0.0, 0.0179, 0.0))
    for k in range(nu): f = bm.faces.new((vc, rings[0][k], rings[0][(k + 1) % nu])); f.material_index, f.smooth = 0, True
    for ri in range(len(rings) - 1):
        for k in range(nu): f = bm.faces.new((rings[ri][k], rings[ri + 1][k], rings[ri + 1][(k + 1) % nu], rings[ri][(k + 1) % nu])); f.material_index, f.smooth = (3 if (ri == 1 and k in (4, 5, 16, 17)) else 0), True
    for k in range(6):
        a = k * (math.tau / 6.0) + 0.25; ca, sa = math.cos(a), math.sin(a)
        vs = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0082 * ca, 0.0168 + 0.0010 * (k % 2), 0.0082 * sa)) @ Euler((0.42 * sa, -0.42 * ca, a), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.0056, 0.0015, 0.0044, 1.0)))["verts"]
        for f in {fc for u in vs for fc in u.link_faces}: f.material_index, f.smooth = 1, False
    for a, rad, mi in ((0.65, 0.0088, 2), (2.75, 0.0090, 2), (4.65, 0.0086, 2), (2.55, 0.0080, 4)):
        vs = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((rad * math.cos(a), 0.0164, rad * math.sin(a))) @ Euler((0.28 * math.sin(a), -0.30 * math.cos(a), a + 0.4), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((0.0052, 0.0016, 0.0048, 1.0)))["verts"]
        for f in {fc for u in vs for fc in u.link_faces}: f.material_index, f.smooth = mi, False
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00022, segments=1, affect="EDGES", clamp_overlap=True)
    me_b = bpy.data.meshes.new("Mesh_V4_P21_Phone3_BreachCore")
    for mk in ("battery", "steel", "pcb", "copper", "ic"): me_b.materials.append(mats.get(mk) or bpy.data.materials.get("Mat_P21_Nokia_SteelFrame"))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_b); bm.free(); me_b.update()
    breach = bpy.data.objects.new("V4_P21_Phone3_BreachCore", me_b); breach.parent = nokia["phone3"]["root"]; col.objects.link(breach)
    for fr in (1036, 1060, 1080, int(C.EV["bullet_stop"]), tf):
        d_f = float(C.phone3_dent_at(fr)); sc = 0.45 + 0.55 * d_f; breach.scale = (sc, max(0.55, d_f), sc); breach.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(breach, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(breach, [(1036, tf)], total_frames=tf)
    for m_nm, rgba in (("Mat_P21_Nokia_StressPolycarb", (0.065, 0.086, 0.138, 1.0)), ("Mat_P21_Nokia_CharredEdge", (0.022, 0.026, 0.032, 1.0))):
        for m in bpy.data.materials:
            if m.name.startswith(m_nm) and m.use_nodes and m.node_tree and (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None and not bs.inputs["Base Color"].is_linked: bs.inputs["Base Color"].default_value = rgba
    return {"xray_masks_clamped": clamped, "breach_core": breach.name}

def _make_keypad_btn_and_glass_meshes() -> tuple[bpy.types.Mesh, bpy.types.Mesh]:
    def _mk_m(nm: str, rgba: tuple[float, ...], met: float, rgh: float, coat: float = 0.0) -> Any:
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = rgba, met, rgh
        for k, v in (("Coat Weight", coat), ("Coat Roughness", 0.02), ("Specular IOR Level", 0.68 if coat > 0.1 else 0.48)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m
    def _mk_box(nm: str, dims: tuple[float, float, float], bev: float, segs: int, smooth: bool, mat: Any) -> bpy.types.Mesh:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*dims, 1.0)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=segs, affect="EDGES", clamp_overlap=True)
        for f in bm.faces: f.smooth = smooth
        me = bpy.data.meshes.new(nm); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free(); return me
    return (_mk_box("Mesh_P21_V4_KeypadBtn", (0.0072, 0.0046, 0.0026), 0.0008, 2, True, _mk_m("Mat_P21_V4_KeypadPill", (0.58, 0.62, 0.68, 1.0), 0.18, 0.36)),
            _mk_box("Mesh_P21_V4_LCDGlassChip", (0.0078, 0.0056, 0.0014), 0.0003, 1, False, _mk_m("Mat_P21_V4_CrackedLCDChip", (0.08, 0.14, 0.06, 1.0), 0.0, 0.08, coat=0.90)))


def _protect_v3r4_vise_split(env_root: Any = None) -> dict[str, float]:
    """Deep charcoal cast-iron (0.014,0.017,0.022), Met=0.42, Rough=0.56..0.68 & Voronoi+Noise 650 micro-pitting; jaws Met=0.96."""
    res: dict[str, float] = {}
    for m_nm in ("bench_vice_01", "Mat_P21_ViceRiserIron", "Mat_P21_ViceCastIronFallback"):
        if (m := bpy.data.materials.get(m_nm)) is None or not (m.use_nodes and m.node_tree): continue
        nor_img = next((nd.image for nd in m.node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image and "nor" in nd.image.name.lower()), None)
        nt = m.node_tree; nt.nodes.clear()
        out, bs, tc, vor, ns_f, ns_m, ao, m_p1, m_p2, mr_r, mx_c, mx_ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
        if env_root is not None: tc.object = env_root
        vor.feature, vor.inputs["Scale"].default_value, ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = "F1", 650.0, 650.0, 10.0, 0.78
        ns_m.inputs["Scale"].default_value, ns_m.inputs["Detail"].default_value, ns_m.inputs["Roughness"].default_value, ao.samples, ao.inputs["Distance"].default_value = 180.0, 7.0, 0.70, 8, 0.055
        m_p1.data_type, m_p1.inputs[0].default_value, m_p2.data_type, m_p2.inputs[0].default_value = "FLOAT", 0.45, "FLOAT", 0.30
        mr_r.clamp, mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = True, 0.18, 0.82, 0.56, 0.68
        mx_c.data_type, mx_c.clamp_factor, mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = "RGBA", True, (0.014, 0.017, 0.022, 1.0), (0.024, 0.027, 0.032, 1.0)
        mx_ao.data_type, mx_ao.clamp_factor, mx_ao.inputs[6].default_value = "RGBA", True, (0.005, 0.006, 0.008, 1.0)
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.35, 0.0008
        for k, v in (("Base Color", (0.014, 0.017, 0.022, 1.0)), ("Metallic", 0.42), ("Roughness", 0.62), ("Specular IOR Level", 0.24), ("Anisotropic", 0.06), ("Coat Weight", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        for a, b in ((tc.outputs["Object"], vor.inputs["Vector"]), (tc.outputs["Object"], ns_f.inputs["Vector"]), (tc.outputs["Object"], ns_m.inputs["Vector"]), (vor.outputs["Distance"], m_p1.inputs[2]), (ns_f.outputs["Fac"], m_p1.inputs[3]), (m_p1.outputs[0], m_p2.inputs[2]), (ns_m.outputs["Fac"], m_p2.inputs[3]), (m_p2.outputs[0], bmp.inputs["Height"]), (m_p2.outputs[0], mr_r.inputs["Value"]), (mr_r.outputs["Result"], bs.inputs["Roughness"]), (ns_m.outputs["Fac"], mx_c.inputs[0]), (ao.outputs["AO"], mx_ao.inputs[0]), (mx_c.outputs[2], mx_ao.inputs[7]), (mx_ao.outputs[2], bs.inputs["Base Color"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(a, b)
        if nor_img is not None:
            tx, nm = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeNormalMap"); tx.image, nm.inputs["Strength"].default_value = nor_img, 0.45
            nt.links.new(tc.outputs["UV"], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
        res[m_nm] = float(bs.inputs["Metallic"].default_value)
    if (mj := bpy.data.materials.get("Mat_P21_ViceJawSteel")) is not None and mj.use_nodes and (bs := next((n for n in mj.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
        if not bs.inputs["Metallic"].is_linked: bs.inputs["Metallic"].default_value = 0.96
        if not bs.inputs["Roughness"].is_linked: bs.inputs["Roughness"].default_value = 0.20
        res["Mat_P21_ViceJawSteel"] = float(bs.inputs["Metallic"].default_value)
    return res

def _polish_rewind_f491_v43(scene: Any, col: Any, gun: dict[str, Any], C: Any) -> dict[str, Any]:
    """Beat 3A (f489..542): -4.5 deg banked roll -> level wide at f542 + ultra-wispy temporal-fade slipstream (0.0 by f533)."""
    tf, f0, f1 = int(C.TOTAL_FRAMES), int(C.BEATS["3A_REWIND_TRACK"][0]), int(C.BEATS["3A_REWIND_TRACK"][1])
    if (cam := scene.camera) is not None and cam.rotation_mode == "QUATERNION":
        prev_q = None
        for fr in range(f0, f1 + 1):
            loc, tgt, _, _, _, _ = C.camera_pose_tuple(float(fr))
            roll = -3.4 - 1.1 * min(1.0, (fr - f0) / 2.0) if fr <= 526 else -4.5 * max(0.0, 1.0 - (fr - 526) / 14.0)
            fwd = (Vector(tgt) - Vector(loc)).normalized(); q = Matrix.Rotation(math.radians(roll), 3, fwd).to_quaternion() @ fwd.to_track_quat("-Z", "Y")
            if prev_q is not None and prev_q.dot(q) < 0.0: q = -q
            prev_q = q.copy(); cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(cam, "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))
    trk = gun.get("bullet_tracker") or bpy.data.objects.get("VFX_P21_BulletTrackRoot")
    if (old_s := bpy.data.objects.get("V4_P21_RewindSlipstream")) is not None: bpy.data.objects.remove(old_s, do_unlink=True)
    m_sl = bpy.data.materials.get("Mat_V4_P21_RewindSlipstream") or bpy.data.materials.new("Mat_V4_P21_RewindSlipstream")
    m_sl.use_nodes = True; nt = m_sl.node_tree; nt.nodes.clear()
    out, tr, em, lw, tc, mp, ns, mr_n, sep, mr_a, mr_b, m_ax, m_pw, m_al, m_fd, m_cap, fd_v, m_sh, lp, m_sd = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeLayerWeight", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeValue", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value, lw.inputs["Blend"].default_value = (0.95, 0.86, 0.72, 1.0), 1.65, 0.42
    mp.inputs["Scale"].default_value = (24.0, 6.0, 24.0); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 9.0, 5.0, 0.62
    for mr, a, b, c, d in ((mr_n, 0.34, 0.80, 0.0, 1.0), (mr_a, 0.010, 0.030, 0.0, 1.0), (mr_b, 0.030, 0.130, 1.0, 0.0)):
        mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = True, a, b, c, d
    m_ax.operation, m_pw.operation, m_pw.inputs[1].default_value, m_al.operation, m_fd.operation, m_cap.operation, m_cap.use_clamp, m_cap.inputs[1].default_value = "MULTIPLY", "POWER", 2.8, "MULTIPLY", "MULTIPLY", "MULTIPLY", True, 0.065
    for fr, fv in ((1, 0.0), (f0 - 1, 0.0), (f0 + 2, 0.55), (f0 + 7, 0.85), (524, 0.60), (533, 0.0), (tf, 0.0)): fd_v.outputs[0].default_value = float(fv); fd_v.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    bm = bmesh.new(); rings = [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for j in range(36) for a in (math.tau * j / 36.0,)] for i in range(14) for u in (i / 13.0,) for yv in (0.012 + 0.118 * u,) for rad in (0.0052 + 0.017 * u,)]
    for i in range(13):
        for j in range(36): bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % 36], rings[i][(j + 1) % 36])).smooth = True
    me_s = bpy.data.meshes.new("Mesh_V4_P21_RewindSlipstream"); me_s.materials.append(m_sl); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_s); bm.free()
    slip = bpy.data.objects.new("V4_P21_RewindSlipstream", me_s); slip.parent, slip.visible_shadow, slip.visible_diffuse, slip.visible_glossy = trk, False, False, False
    col.objects.link(slip); tc.object = slip; SA.keyframe_visibility(slip, [(f0, 533)], total_frames=tf)
    m_nw = nt.nodes.new("ShaderNodeMath"); m_nw.operation = "MULTIPLY"
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr_n.inputs["Value"]), (sep.outputs["Y"], mr_a.inputs["Value"]), (sep.outputs["Y"], mr_b.inputs["Value"]), (mr_a.outputs["Result"], m_ax.inputs[0]), (mr_b.outputs["Result"], m_ax.inputs[1]), (lw.outputs["Facing"], m_pw.inputs[0]), (m_pw.outputs["Value"], m_al.inputs[0]), (m_ax.outputs["Value"], m_al.inputs[1]), (m_al.outputs["Value"], m_nw.inputs[0]), (mr_n.outputs["Result"], m_nw.inputs[1]), (m_nw.outputs["Value"], m_fd.inputs[0]), (fd_v.outputs[0], m_fd.inputs[1]), (m_fd.outputs["Value"], m_cap.inputs[0]), (m_cap.outputs["Value"], m_sh.inputs[0]), (tr.outputs["BSDF"], m_sh.inputs[1]), (em.outputs["Emission"], m_sh.inputs[2]), (lp.outputs["Is Shadow Ray"], m_sd.inputs[0]), (m_sh.outputs["Shader"], m_sd.inputs[1]), (tr.outputs["BSDF"], m_sd.inputs[2]), (m_sd.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    if (old_l := bpy.data.objects.get("L_P21_V4_RewindShelfFill")) is not None: bpy.data.objects.remove(old_l, do_unlink=True)
    ld = bpy.data.lights.new("L_P21_V4_RewindShelfFill", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", 1.60, 0.90, (0.94, 0.84, 0.70), 0.0
    if hasattr(ld, "spread"): ld.spread = math.radians(95.0)
    if hasattr(ld, "specular_factor"): ld.specular_factor = 0.0
    lo = bpy.data.objects.new("L_P21_V4_RewindShelfFill", ld); lo.location = Vector((-0.18, 0.28, 1.56)); lo.rotation_euler = (Vector((-1.15, 1.85, 1.18)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_glossy = False; col.objects.link(lo)
    for fr, en in ((1, 0.0), (f0 - 1, 0.0), (f0, 32.0), (f1, 32.0), (f1 + 1, 0.0), (tf, 0.0)): ld.energy = en; ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",)); SA.keyframe_visibility(lo, [(f0, f1)], total_frames=tf)
    return {"slipstream": slip.name, "shelf_fill": lo.name}

