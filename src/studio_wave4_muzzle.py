"""studio_wave4_muzzle.py — Blazing AgX Muzzle Fireball + 24 Sparks & Coaxial Golden/Cyan Rewind Trails (<= 120L)."""
from __future__ import annotations

import math
from typing import Any, Callable, Sequence

def _sv(nt: Any, dst: Any, src: Any) -> None:
    if hasattr(src, "node"): nt.links.new(src, dst)
    else: dst.default_value = float(src)
def _mm(nt: Any, op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl; _sv(nt, nd.inputs[0], a)
    if b is not None: _sv(nt, nd.inputs[1], b)
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(v)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))

def _make_fire_mat(name: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float, yl: float) -> Any:
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, sp, nw, vsc, vad, n1, geo, vdt, cr, em, tr, ad, lp, mbf, msh = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    tc.object, vsc.operation, vsc.inputs["Scale"].default_value, vad.operation, vdt.operation = root, "SCALE", 0.024, "ADD", "DOT_PRODUCT"
    for nd, sc, dt, rg in ((nw, 22.0, 3.5, 0.56), (n1, nsc, 5.5, 0.62)): nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, dt, rg
    els = cr.color_ramp.elements; els[0].position, els[0].color = soot, (1.0, 0.24, 0.004, 1.0); els.new(0.5 * (soot + 0.78)).color = (1.0, 0.44, 0.015, 1.0); els[-1].position, els[-1].color = 0.78, (1.0, 0.72, 0.08, 1.0)
    for a, b in ((tc.outputs["Object"], sp.inputs["Vector"]), (tc.outputs["Object"], nw.inputs["Vector"]), (nw.outputs["Color"], vsc.inputs[0]), (tc.outputs["Object"], vad.inputs[0]), (vsc.outputs["Vector"], vad.inputs[1]), (vad.outputs["Vector"], n1.inputs["Vector"]), (geo.outputs["Normal"], vdt.inputs[0]), (geo.outputs["Incoming"], vdt.inputs[1]), (n1.outputs["Fac"], cr.inputs["Fac"]), (cr.outputs["Color"], em.inputs["Color"]), (tr.outputs["BSDF"], ad.inputs[0]), (em.outputs["Emission"], ad.inputs[1])): nt.links.new(a, b)
    edge = _mm(nt, "POWER", _mm(nt, "MAXIMUM", _mm(nt, "ABSOLUTE", vdt.outputs["Value"], cl=True), 1e-4), 1.85, cl=True)
    ax = _mm(nt, "MULTIPLY", _mr(nt, sp.outputs["Y"], -0.004, 0.003, 0.35, 1.0), _mr(nt, sp.outputs["Y"], yl * 0.42, yl * 1.12, 1.0, 0.0), cl=True)
    fac = _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", edge, ax, cl=True), _mr(nt, n1.outputs["Fac"], soot, 0.76, 0.0, 1.0), cl=True), ma, cl=True)
    nt.links.new(_mm(nt, "MULTIPLY", _mr(nt, n1.outputs["Fac"], soot, 0.76, s0, s1), fac), em.inputs["Strength"])
    for a, b in ((geo.outputs["Backfacing"], mbf.inputs["Fac"]), (ad.outputs["Shader"], mbf.inputs[1]), (tr.outputs["BSDF"], mbf.inputs[2]), (lp.outputs["Is Shadow Ray"], msh.inputs["Fac"]), (mbf.outputs["Shader"], msh.inputs[1]), (tr.outputs["BSDF"], msh.inputs[2]), (msh.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    return mat

def build_muzzle_fireball_and_sparks(fx_col: Any, muz: Any, shots: tuple[int, ...], tf: int, prefix: str) -> dict[str, Any]:
    """4-layer feathered AgX amber-gold fireball (Core 22-28) + 24 directional radial crown sparks LIVE on f=1..6."""
    import bmesh, bpy, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    s_wins, flashes, sparks = [(1 if fs <= 2 else fs, min(tf, 6 if fs <= 2 else fs + 5)) for fs in shots], [], []
    for i, (tag, yl, rd, tb, ph, s0, s1, st, ma, nsc) in enumerate((("Core", 0.052, 0.0135, 0.16, 0.4, 22.0, 28.0, 0.30, 0.96, 30.0), ("MidJet", 0.078, 0.0200, 0.22, 2.1, 14.0, 20.0, 0.36, 0.74, 38.0), ("SideCollar", 0.030, 0.0245, 0.25, 3.6, 12.0, 18.0, 0.38, 0.64, 44.0), ("OuterFlare", 0.094, 0.0270, 0.26, 4.8, 6.5, 11.0, 0.44, 0.42, 48.0))):
        mt, bm = _make_fire_mat(f"Mat_{prefix}_Muzzle{tag}", muz, s0, s1, st, ma, nsc, yl), bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            trn, env = 1.0 + tb * (0.55 * math.sin(3.0 * ang + 2.8 * uy + ph) + 0.45 * math.cos(5.0 * ang - 3.4 * uy + ph)), (max(0.0, math.sin(math.pi * (u01 ** 0.50))) ** 0.88) * (1.0 - 0.30 * u01)
            v.co = Vector((rd * ux * env * trn, -0.002 + yl * u01, rd * uz * env * trn))
        [setattr(f, "smooth", True) for f in bm.faces]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new(f"Mesh_{prefix}_Muzzle{tag}"); me.materials.append(mt); bm.to_mesh(me); bm.free()
        fl = bpy.data.objects.new(f"VFX_{prefix}_Muzzle{tag}", me); fl.parent, fl.visible_shadow, fl.visible_diffuse, fl.visible_glossy, fl.cycles.use_motion_blur = muz, False, False, False, False; fx_col.objects.link(fl)
        for fs, (wa, wb) in zip(shots, s_wins): [_kf(fl, min(tf, fr), scale=Vector((sc * (1.0 + 0.02 * i),) * 3)) for fr, sc in (((1, 0.90), (2, 1.24), (3, 1.38), (4, 1.12), (5, 0.62), (6, 0.28)) if fs <= 2 else tuple((fs + o_, sc) for o_, sc in ((0, 1.15), (1, 1.36), (2, 1.12), (3, 0.64), (4, 0.32), (5, 0.14)))) if wa <= fr <= wb]
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, s_wins, total_frames=tf); flashes.append(fl)
    sm = bpy.data.materials.get(f"Mat_{prefix}_MuzzleSpark") or bpy.data.materials.new(f"Mat_{prefix}_MuzzleSpark"); sm.use_nodes = True; snt = sm.node_tree; snt.nodes.clear(); n = snt.nodes.new
    sout, stc, ssp, smx, sem, str_, sad, slp, smsh = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    smx.data_type, smx.clamp_factor, smx.inputs[6].default_value, smx.inputs[7].default_value, sem.inputs["Strength"].default_value = "RGBA", True, (1.0, 0.34, 0.004, 1.0), (1.0, 0.78, 0.10, 1.0), 30.0
    for a, b in ((stc.outputs["UV"], ssp.inputs["Vector"]), (ssp.outputs["X"], smx.inputs[0]), (smx.outputs[2], sem.inputs["Color"]), (str_.outputs["BSDF"], sad.inputs[0]), (sem.outputs["Emission"], sad.inputs[1]), (slp.outputs["Is Shadow Ray"], smsh.inputs["Fac"]), (sad.outputs["Shader"], smsh.inputs[1]), (str_.outputs["BSDF"], smsh.inputs[2]), (smsh.outputs["Shader"], sout.inputs["Surface"])): snt.links.new(a, b)
    for k in range(24):
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); ln, rr0 = 0.0085 + 0.0075 * ((k * 7) % 11) / 10.0, 0.00032 + 0.00018 * (k % 3)
        prof = ((-0.50, 0.08 * rr0), (-0.18, 0.55 * rr0), (0.24, rr0), (0.44, 0.72 * rr0), (0.50, 0.08 * rr0))
        rgs = [[bm.verts.new((rr * math.cos(math.tau * s / 8.0), ux * ln, rr * math.sin(math.tau * s / 8.0))) for s in range(8)] for ux, rr in prof]
        for i in range(4):
            u0, u1 = prof[i][0] + 0.5, prof[i + 1][0] + 0.5
            for s in range(8):
                fc = bm.faces.new((rgs[i][s], rgs[i][(s + 1) % 8], rgs[i + 1][(s + 1) % 8], rgs[i + 1][s])); fc.smooth = True
                for lp_, uv in zip(fc.loops, ((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0))): lp_[uv_l].uv = uv
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new(f"Mesh_{prefix}_Spark_{k:02d}"); me.materials.append(sm); bm.to_mesh(me); bm.free()
        sp = bpy.data.objects.new(f"VFX_{prefix}_Spark_{k:02d}", me); sp.parent, sp.visible_shadow, sp.visible_diffuse, sp.cycles.use_motion_blur = muz, False, False, False; fx_col.objects.link(sp)
        az, cone, spd = k * 2.399963 + 0.25, math.radians(10.0 + 38.0 * ((k % 8) / 7.0)), 0.011 + 0.008 * ((k * 5) % 7) / 6.0
        dv = Vector((math.sin(cone) * math.cos(az), math.cos(cone), math.sin(cone) * math.sin(az))).normalized(); sp.rotation_euler, p0 = dv.to_track_quat("Y", "Z").to_euler("XYZ"), Vector((0.003 * math.sin(cone) * math.cos(az), 0.002, 0.003 * math.sin(cone) * math.sin(az)))
        for wa, wb in s_wins: [_kf(sp, wa + o_, location=p0 + dv * (spd * st_), scale=Vector((sr, sx, sr))) for o_, (st_, sx, sr) in enumerate(((0.5, 0.72, 0.90), (1.3, 1.12, 1.05), (2.4, 1.25, 1.00), (3.6, 1.15, 0.85), (4.8, 0.82, 0.62), (5.8, 0.50, 0.36))) if wa + o_ <= wb]
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp, s_wins, total_frames=tf); sparks.append(sp)
    ml_d = bpy.data.lights.new(f"L_{prefix}_MuzzleFlash_Data", type="POINT"); ml_d.color, ml_d.shadow_soft_size, ml_d.energy = (1.0, 0.44, 0.018), 0.042, 0.0
    if hasattr(ml_d, "diffuse_factor"): ml_d.diffuse_factor = 0.42
    ml = bpy.data.objects.new(f"L_{prefix}_MuzzleFlash", ml_d); ml.parent, ml.location, ml.visible_glossy = muz, Vector((0.0, 0.038, 0.002)), True; fx_col.objects.link(ml)
    en_k = {1: 0.0, tf: 0.0}
    for fs in shots:
        for fr, en in (((1, 95.0), (2, 180.0), (3, 220.0), (4, 130.0), (5, 50.0), (6, 18.0), (7, 0.0)) if fs <= 2 else tuple((fs + o_, e) for o_, e in ((-1, 0.0), (0, 180.0), (1, 220.0), (2, 130.0), (3, 55.0), (4, 20.0), (5, 0.0), (6, 0.0)))):
            if 1 <= fr <= tf: en_k[fr] = max(en_k.get(fr, 0.0), en)
    [_kf(ml_d, fr, energy=en) for fr, en in sorted(en_k.items())]; SA.set_fcurve_interp(ml_d, "CONSTANT"); SA.keyframe_visibility(ml, s_wins, total_frames=tf)
    return {"flashes": flashes, "sparks": sparks, "muzzle_light": ml, "flash_windows": s_wins}

def build_coaxial_rewind_trails(fx_col: Any, bullet_pos_fn: Callable[[float], Sequence[float]], d_dir: Any, rw_range: tuple[int, int] | None, tf: int, prefix: str) -> list[Any]:
    """Subtle translucent golden/cyan coaxial rewind ribbons + 5 Fresnel ripple rings around the reversing bullet."""
    if not rw_range or int(rw_range[1]) <= int(rw_range[0]): return []
    import bmesh, bpy, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    rw0, rw1 = max(1, int(rw_range[0])), min(tf, int(rw_range[1])); span, q_dir = max(6, rw1 - rw0), Vector((0.0, 1.0, 0.0)).rotation_difference(d_dir)
    trk = bpy.data.objects.new(f"VFX_{prefix}_RewindTrack", None); trk.rotation_mode, trk.rotation_quaternion = "QUATERNION", q_dir; fx_col.objects.link(trk)
    [_kf(trk, fr, location=Vector(bullet_pos_fn(float(fr)))) for fr in sorted(set(range(rw0, rw1 + 1, 2)) | {rw0, rw1})]; SA.set_fcurve_interp(trk, "BEZIER", handle_type="AUTO_CLAMPED")
    def _tmat(nm: str, c0: tuple[float, ...], c1: tuple[float, ...], em_s: float, max_a: float, ring: bool = False) -> Any:
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, tc, sp, ns, mxc, em, tr, mxa, lp, mxs, fd = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeValue"))
        tc.object, ns.inputs["Scale"].default_value, mxc.data_type, mxc.clamp_factor, em.inputs["Strength"].default_value, mxc.inputs[6].default_value, mxc.inputs[7].default_value = trk, 16.0, "RGBA", True, em_s, c0, c1
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["UV"], sp.inputs["Vector"])
        for fr, vl in ((1, 0.0), (max(1, rw0 - 1), 0.0), (min(rw1, rw0 + 3), 1.0), (max(rw0, rw1 - 4), 1.0), (min(tf, rw1 + 1), 0.0), (tf, 0.0)): fd.outputs[0].default_value = float(vl); fd.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        if ring: lw = n("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.30; env = _mm(nt, "POWER", _mm(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.2, cl=True); nt.links.new(lw.outputs["Facing"], mxc.inputs[0])
        else: ev = _mm(nt, "SUBTRACT", 1.0, _mm(nt, "MULTIPLY", _mm(nt, "ABSOLUTE", _mm(nt, "SUBTRACT", sp.outputs["Y"], 0.5)), 2.0), cl=True); env = _mm(nt, "MULTIPLY", _mr(nt, sp.outputs["X"], 0.0, 1.0, 1.0, 0.0), _mm(nt, "POWER", _mm(nt, "MAXIMUM", ev, 1e-4), 0.72, cl=True), cl=True); nt.links.new(sp.outputs["X"], mxc.inputs[0])
        al = _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", env, _mr(nt, ns.outputs["Fac"], 0.2, 0.8, 0.65, 1.0), cl=True), _mm(nt, "MULTIPLY", fd.outputs[0], max_a, cl=True), cl=True)
        for a, b in ((mxc.outputs[2], em.inputs["Color"]), (al, mxa.inputs["Fac"]), (tr.outputs["BSDF"], mxa.inputs[1]), (em.outputs["Emission"], mxa.inputs[2]), (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mxa.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
        return m
    mg, mc, mr_, objs = _tmat(f"Mat_{prefix}_RewGold", (1.0, 0.74, 0.22, 1.0), (1.0, 0.42, 0.05, 1.0), 3.4, 0.36), _tmat(f"Mat_{prefix}_RewCyan", (0.42, 0.92, 1.0, 1.0), (0.12, 0.54, 0.98, 1.0), 3.2, 0.34), _tmat(f"Mat_{prefix}_RewRing", (1.0, 0.76, 0.28, 1.0), (0.34, 0.88, 1.0, 1.0), 3.2, 0.30, ring=True), []
    for k in range(6):
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); ln, wd, rad, a0, tw = 0.19 + 0.03 * (k % 3), 0.0062, 0.011 + 0.0045 * (k % 3), math.tau * k / 6.0, (1.45 if k % 2 == 0 else -1.35)
        rows = [(bm.verts.new((rr * math.cos(a) - hw * math.sin(a), u * ln, rr * math.sin(a) + hw * math.cos(a))), bm.verts.new((rr * math.cos(a) + hw * math.sin(a), u * ln, rr * math.sin(a) - hw * math.cos(a))), u) for i in range(25) for u in (i / 24.0,) for a, rr, hw in ((a0 + tw * u, rad * (1.0 + 0.48 * u), 0.5 * wd * (1.0 - 0.86 * (u ** 1.1))),)]
        for i in range(24):
            a_, b_, u0 = rows[i]; c_, d_, u1 = rows[i + 1]; fc = bm.faces.new((a_, c_, d_, b_)); fc.smooth = True
            for lp_, uv in zip(fc.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))): lp_[uv_l].uv = uv
        me = bpy.data.meshes.new(f"Mesh_{prefix}_RewRibbon_{k}"); me.materials.append(mg if k % 2 == 0 else mc); bm.normal_update(); bm.to_mesh(me); bm.free()
        rb = bpy.data.objects.new(f"VFX_{prefix}_RewRibbon_{k}", me); rb.parent, rb.visible_shadow, rb.visible_diffuse, rb.visible_glossy, rb.cycles.use_motion_blur = trk, False, False, False, False; fx_col.objects.link(rb)
        _kf(rb, rw0, rotation_euler=Euler((0.0, 0.0, 0.0), "XYZ")); _kf(rb, rw1, rotation_euler=Euler((0.0, (-2.2 if k % 2 == 0 else 2.0) * math.pi, 0.0), "XYZ")); SA.set_fcurve_interp(rb, "LINEAR"); SA.keyframe_visibility(rb, [(rw0, rw1)], total_frames=tf); objs.append(rb)
    for i in range(5):
        fa = min(rw1 - 2, rw0 + int(i * span * 0.16)); fb = min(rw1, fa + max(10, int(span * 0.50))); bm = bmesh.new()
        grid = [[bm.verts.new(((0.044 + 0.0024 * math.cos(b)) * math.cos(a), 0.0024 * math.sin(b), (0.044 + 0.0024 * math.cos(b)) * math.sin(a))) for j in range(12) for b in (math.tau * j / 12.0,)] for s in range(48) for a in (math.tau * s / 48.0,)]
        [setattr(bm.faces.new((grid[s][j], grid[(s + 1) % 48][j], grid[(s + 1) % 48][(j + 1) % 12], grid[s][(j + 1) % 12])), "smooth", True) for s in range(48) for j in range(12)]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new(f"Mesh_{prefix}_ShimmerRing_{i:02d}"); me.materials.append(mr_); bm.to_mesh(me); bm.free()
        ro = bpy.data.objects.new(f"VFX_{prefix}_ShimmerRing_{i:02d}", me); ro.visible_shadow, ro.visible_diffuse, ro.visible_glossy, ro.rotation_mode, ro.rotation_quaternion, ro.cycles.use_motion_blur = False, False, False, "QUATERNION", q_dir, False; fx_col.objects.link(ro)
        [_kf(ro, fr, location=Vector(bullet_pos_fn(float(fr))) + d_dir * (0.090 - 0.200 * u), scale=Vector(((0.50 + 0.85 * u) * (1.0 - 0.30 * SA.smoothstep(0.80, 1.0, u)), 1.0, (0.50 + 0.85 * u) * (1.0 - 0.30 * SA.smoothstep(0.80, 1.0, u))))) for fr in sorted(set(range(fa, fb + 1, 2)) | {fb}) for u in ((fr - fa) / float(max(1, fb - fa)),)]
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, [(fa, fb)], total_frames=tf); objs.append(ro)
    return objs
