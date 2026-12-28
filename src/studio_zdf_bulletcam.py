"""studio_zdf_bulletcam.py — Plug-and-play 10/10 Ballistics, Mach Cone, Teardrop Muzzle Plume & Zero-Smear Bullet-Cam."""
from __future__ import annotations
import math, random
from typing import Any, Sequence
try:
    import studio_animation as SA
except ImportError:  # pragma: no cover
    from . import studio_animation as SA  # type: ignore[no-redef]

def _new_mat(name: str, empty: bool = False) -> tuple[Any, Any, Any, Any]:
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if empty: return mat, nt, out, None
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf
def _obj_vec(nt: Any, root: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc.object = root
    return tc.outputs["Object"]
def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b, c)):
        if v is not None:
            if isinstance(v, (int, float)): nd.inputs[i].default_value = float(v)
            else: nt.links.new(v, nd.inputs[i])
    return nd.outputs["Value"]
def _mr(nt: Any, s: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(s, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    if isinstance(fac, (int, float)): nd.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, nd.inputs[0])
    for i, v in ((6, a), (7, b)):
        if isinstance(v, tuple): nd.inputs[i].default_value = v
        else: nt.links.new(v, nd.inputs[i])
    return nd.outputs[2]
def _shadow_bypass(nt: Any, sh: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for s, d in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (sh, mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])): nt.links.new(s, d)
def _wire_emit_alpha(nt: Any, out: Any, fac: Any, col: Any, strength: Any) -> None:
    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    if isinstance(col, tuple): em.inputs["Color"].default_value = col
    else: nt.links.new(col, em.inputs["Color"])
    if isinstance(strength, (int, float)): em.inputs["Strength"].default_value = float(strength)
    else: nt.links.new(strength, em.inputs["Strength"])
    for s, d in ((fac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])): nt.links.new(s, d)
    _shadow_bypass(nt, mx.outputs["Shader"], out)

def make_fmj_copper_mat(name: str = "Mat_ZDF_FMJ_Copper", local_root: Any = None) -> Any:
    """Gleaming metallic spun copper FMJ (`(0.74,0.26,0.09)`, `Met=0.98`, `Rough=0.14..0.18`, `Aniso=0.55`, rifling micro-bump, `Em=0`)."""
    mat, nt, _out, bsdf = _new_mat(name)
    vec, sep, mp = _obj_vec(nt, local_root), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.6, 22.0, 22.0)
    nt.links.new(vec, sep.inputs["Vector"]); nt.links.new(vec, mp.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 65.0, 6.0, 0.58
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    at2 = _math(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"])
    rif = _mr(nt, _math(nt, "SINE", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY_ADD", sep.outputs["X"], 140.0, at2), 6.0)), 0.45, 0.85)
    nt.links.new(_mix_rgba(nt, _mr(nt, ns.outputs["Fac"], 0.22, 0.78), (0.68, 0.23, 0.078, 1.0), (0.80, 0.29, 0.102, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Base Color"].default_value = (0.74, 0.26, 0.09, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Emission Strength"].default_value = 0.98, 0.0
    nt.links.new(_mr(nt, ns.outputs["Fac"], 0.20, 0.80, 0.14, 0.18), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.55
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.22, 0.00022
    nt.links.new(_math(nt, "MULTIPLY_ADD", rif, 0.65, _math(nt, "MULTIPLY", ns.outputs["Fac"], 0.35)), bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); return mat

def make_fired_pewter_lead_base_mat(name: str = "Mat_ZDF_FiredPewterLead", local_root: Any = None, bullet_radius: float = 0.00451) -> Any:
    """True dark fired metallic pewter-lead base (`lin 0.007..0.044`, swaging rings, 260 Voronoi dimples, carbon soot & dark collar)."""
    mat, nt, _out, bsdf = _new_mat(name)
    vec, sep = _obj_vec(nt, local_root), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    r_b = max(1e-5, float(bullet_radius))
    r_d = _math(nt, "SQRT", _math(nt, "MULTIPLY_ADD", sep.outputs["Y"], sep.outputs["Y"], _math(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    swg = _mr(nt, _math(nt, "SINE", _math(nt, "MULTIPLY", r_d, 1900.0 * (0.00451 / r_b))), -1.0, 1.0, 0.0, 1.0, True)
    vor, soot = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise")
    vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Smoothness"].default_value = "SMOOTH_F1", 260.0, 0.42
    soot.inputs["Scale"].default_value, soot.inputs["Detail"].default_value, soot.inputs["Roughness"].default_value = 135.0, 5.0, 0.62
    nt.links.new(vec, vor.inputs["Vector"]); nt.links.new(vec, soot.inputs["Vector"])
    rel = _mr(nt, _math(nt, "MULTIPLY_ADD", _mr(nt, vor.outputs["Distance"], 0.10, 0.72), 0.55, _math(nt, "MULTIPLY", swg, 0.45), clamp=True), 0.15, 0.85)
    colr = _mr(nt, r_d, 0.72 * r_b, 0.98 * r_b, 1.0, 0.20, True)
    cln = _math(nt, "MULTIPLY", _mr(nt, _mr(nt, soot.outputs["Fac"], 0.28, 0.72), 0.22, 0.78, 0.15, 1.0), colr, clamp=True)
    pw = _mix_rgba(nt, _math(nt, "MULTIPLY", rel, cln, clamp=True), (0.007, 0.008, 0.010, 1.0), (0.044, 0.048, 0.056, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, max(0.003, 1.35 * r_b)
    nt.links.new(pw, ao.inputs["Color"])
    nt.links.new(_mix_rgba(nt, 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.22, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    nt.links.new(_mr(nt, cln, 0.0, 1.0, 0.30, 0.94), bsdf.inputs["Metallic"])
    nt.links.new(_mr(nt, _math(nt, "MULTIPLY", rel, cln, clamp=True), 0.0, 1.0, 0.48, 0.22), bsdf.inputs["Roughness"])
    bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.35
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.38, 0.00026
    nt.links.new(_math(nt, "MULTIPLY", rel, colr), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); return mat

def build_grazing_mach_cone(name: str, col: Any, parent: Any, bullet_radius: float, bullet_len: float, visible_ranges: Sequence[tuple[int, int]], total_frames: int) -> Any:
    """Pure grazing-edge `LayerWeight(Facing)^3.8` Mach cone (`alpha<=0.13`, `0.00` veil over bullet) + 5 trailing wispy vapor filaments."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    R, L = float(bullet_radius), float(bullet_len)
    x_tip, x_tail = 0.06 * L, -4.1 * L
    m_cone, nt, out, _ = _new_mat(f"{name}_ConeMat", empty=True)
    vec, sep, lw = _obj_vec(nt, parent), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50; nt.links.new(vec, sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], x_tail, -0.12 * L, 0.0, 1.0, True), _mr(nt, sep.outputs["X"], x_tip, -0.26 * L, 0.0, 1.0, True))
    mp, ns = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (2.0, 28.0, 28.0), 42.0, 4.0
    nt.links.new(vec, mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    cfac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax, _math(nt, "POWER", lw.outputs["Facing"], 3.8, clamp=True)), _mr(nt, ns.outputs["Fac"], 0.22, 0.85, 0.55, 1.0, True)), 0.13, clamp=True)
    _wire_emit_alpha(nt, out, cfac, (0.80, 0.95, 1.0, 1.0), 1.65)
    m_fil, fnt, fout, _ = _new_mat(f"{name}_FilamentMat", empty=True)
    ftc, fsep, fns = fnt.nodes.new("ShaderNodeTexCoord"), fnt.nodes.new("ShaderNodeSeparateXYZ"), fnt.nodes.new("ShaderNodeTexNoise")
    fns.inputs["Scale"].default_value, fns.inputs["Detail"].default_value = 55.0, 4.0
    fnt.links.new(ftc.outputs["UV"], fsep.inputs["Vector"]); fnt.links.new(_obj_vec(fnt, parent), fns.inputs["Vector"])
    ev = _math(fnt, "POWER", _mr(fnt, _math(fnt, "ABSOLUTE", _math(fnt, "SUBTRACT", fsep.outputs["Y"], 0.5)), 0.0, 0.5, 1.0, 0.0, True), 2.0, clamp=True)
    tu = _math(fnt, "MULTIPLY", _mr(fnt, fsep.outputs["X"], 0.0, 0.22, 0.0, 1.0, True), _mr(fnt, fsep.outputs["X"], 0.98, 0.24, 0.0, 1.0, True))
    _wire_emit_alpha(fnt, fout, _math(fnt, "MULTIPLY", _math(fnt, "MULTIPLY", _math(fnt, "MULTIPLY", ev, tu), _mr(fnt, fns.outputs["Fac"], 0.28, 0.84, 0.18, 1.0, True)), 0.09, clamp=True), (0.82, 0.95, 1.0, 1.0), 1.55)
    bm, n_u, n_v = bmesh.new(), 24, 48; uv_l = bm.loops.layers.uv.verify()
    rings = [[bm.verts.new((SA.lerp(x_tip, x_tail, iu / n_u), SA.lerp(0.26 * R, 4.65 * R, (iu / n_u) ** 0.78) * math.cos(2.0 * math.pi * iv / n_v), SA.lerp(0.26 * R, 4.65 * R, (iu / n_u) ** 0.78) * math.sin(2.0 * math.pi * iv / n_v))) for iv in range(n_v)] for iu in range(n_u + 1)]
    for iu in range(n_u):
        u0, u1 = iu / float(n_u), (iu + 1) / float(n_u)
        for iv in range(n_v):
            ivn = (iv + 1) % n_v
            f = bm.faces.new((rings[iu][iv], rings[iu][ivn], rings[iu + 1][ivn], rings[iu + 1][iv])); f.material_index, f.smooth = 0, True
            for lp, uv in zip(f.loops, ((u0, iv / n_v), (u0, (iv + 1) / n_v), (u1, (iv + 1) / n_v), (u1, iv / n_v))): lp[uv_l].uv = uv
    for k in range(5):
        phi0, prev, pu = k * (2.0 * math.pi / 5.0) + 0.18, None, 0.0
        for i in range(29):
            u = i / 28.0; xv, rad, ang = SA.lerp(-0.72 * L, x_tail, u), SA.lerp(1.24 * R, 3.65 * R, u ** 0.85), phi0 + u * 7.6
            hw, c, tan = 0.055 * R * (1.0 + 0.85 * u), Vector((xv, rad * math.cos(ang), rad * math.sin(ang))), Vector((0.0, -math.sin(ang), math.cos(ang)))
            vp = (bm.verts.new(c - tan * hw), bm.verts.new(c + tan * hw))
            if prev is not None:
                f = bm.faces.new((prev[0], prev[1], vp[1], vp[0])); f.material_index, f.smooth = 1, True
                for lp, uv in zip(f.loops, ((pu, 0.0), (pu, 1.0), (u, 1.0), (u, 0.0))): lp[uv_l].uv = uv
            prev, pu = vp, u
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh"); mesh.materials.append(m_cone); mesh.materials.append(m_fil); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh); obj.parent = parent
    obj.visible_camera = obj.visible_glossy = True; obj.visible_diffuse = obj.visible_shadow = obj.visible_transmission = False
    col.objects.link(obj); SA.keyframe_visibility(obj, list(visible_ranges), total_frames=int(total_frames)); return obj

def _make_plume_shell_mat(name: str, root: Any, n_sc: float, warp: float, gain: float, c0: tuple[float, ...], c1: tuple[float, ...], s0: float, s1: float) -> Any:
    mat, nt, out, _ = _new_mat(name, empty=True)
    vec, nw, ns = _obj_vec(nt, root), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value, nw.inputs["Roughness"].default_value = n_sc * 0.5, 4.0, 0.58
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = n_sc, 7.0, 0.66
    vs, va = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"); vs.operation, vs.inputs["Scale"].default_value, va.operation = "SCALE", warp, "ADD"
    for s, d in ((vec, nw.inputs["Vector"]), (nw.outputs["Color"], vs.inputs[0]), (vec, va.inputs[0]), (vs.outputs["Vector"], va.inputs[1]), (va.outputs["Vector"], ns.inputs["Vector"])): nt.links.new(s, d)
    geo, dot_v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot_v.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot_v.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot_v.inputs[1])
    core = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "ABSOLUTE", dot_v.outputs["Value"], clamp=True), 2.2, clamp=True), _mr(nt, ns.outputs["Fac"], 0.24, 0.78, 0.32, 1.0))
    heat = _mr(nt, core, 0.08, 0.88, 0.0, 1.0)
    _wire_emit_alpha(nt, out, _math(nt, "MULTIPLY", core, gain, clamp=True), _mix_rgba(nt, heat, c0, c1), _mr(nt, heat, 0.0, 1.0, s0, s1)); return mat

def build_teardrop_muzzle_plume(name_prefix: str, col: Any, parent: Any, visible_ranges: Sequence[tuple[int, int]], total_frames: int, scale: float = 1.0, n_sparks: int = 48) -> dict[str, Any]:
    """3 nested smooth `24x40` teardrop shells (`|N·I|^2.2*noise`, 15->9 AgX gold) + sparks clamped strictly inside `visible_ranges`."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    tf, sc, ranges = int(total_frames), float(scale), [(max(1, int(a)), min(int(total_frames), int(b))) for a, b in visible_ranges if int(b) >= int(a)]
    root = bpy.data.objects.new(f"{name_prefix}_Root", None); root.parent = parent; col.objects.link(root)
    c_core, c_gold, c_amb = (1.0, 0.90, 0.45, 1.0), (1.0, 0.68, 0.12, 1.0), (1.0, 0.42, 0.015, 1.0)
    specs = ((-0.010, 0.052, 0.019, 0.020, 0.4, 0.08, _make_plume_shell_mat(f"{name_prefix}_CoreMat", root, 28.0, 0.045, 0.94, c_gold, c_core, 13.0, 15.0)),
             (-0.008, 0.068, 0.032, 0.035, 2.1, 0.12, _make_plume_shell_mat(f"{name_prefix}_MidMat", root, 24.0, 0.065, 0.82, c_amb, c_core, 9.0, 15.0)),
             (-0.005, 0.078, 0.044, 0.048, 4.0, 0.14, _make_plume_shell_mat(f"{name_prefix}_HaloMat", root, 18.0, 0.080, 0.46, c_amb, c_gold, 8.2, 9.0)))
    shells: list[Any] = []
    for idx, (x0, ln, ry, rz, ph, turb, sh_mat) in enumerate(specs):
        bm, rings = bmesh.new(), []
        for iu in range(1, 24):
            u = iu / 24.0; prof = (max(0.0, math.sin(u * math.pi)) ** 0.72) * (1.0 - 0.18 * u)
            rings.append([bm.verts.new(((x0 + u * ln) * sc, ry * sc * prof * (1.0 + turb * (0.6 * math.sin(3 * th + ph + 2.6 * u) + 0.4 * math.cos(5 * th - ph + 1.8 * u))) * math.cos(th), rz * sc * prof * (1.0 + turb * (0.6 * math.sin(3 * th + ph + 2.6 * u) + 0.4 * math.cos(5 * th - ph + 1.8 * u))) * math.sin(th))) for it in range(40) for th in ((2.0 * math.pi * it) / 40.0,)])
        for k in range(len(rings) - 1):
            for i in range(40): bm.faces.new((rings[k][i], rings[k][(i + 1) % 40], rings[k + 1][(i + 1) % 40], rings[k + 1][i])).smooth = True
        vb, vt = bm.verts.new((x0 * sc, 0.0, 0.0)), bm.verts.new(((x0 + ln) * sc, 0.0, 0.0))
        for i in range(40): bm.faces.new((vb, rings[0][(i + 1) % 40], rings[0][i])).smooth = bm.faces.new((vt, rings[-1][i], rings[-1][(i + 1) % 40])).smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new(f"{name_prefix}_Shell{idx}_Mesh"); mesh.materials.append(sh_mat); bm.to_mesh(mesh); bm.free(); mesh.update()
        sh = bpy.data.objects.new(f"{name_prefix}_Shell{idx}", mesh); sh.parent, sh.visible_camera, sh.visible_glossy = root, True, True
        sh.visible_diffuse = sh.visible_shadow = sh.visible_transmission = False; col.objects.link(sh)
        for f0, f1 in ranges:
            fp = f0 + max(1, (f1 - f0) // 3)
            for fr in range(f0, f1 + 1):
                env = SA.lerp(0.55, 1.0, SA.smoothstep(float(f0), float(fp), float(fr))) if fr <= fp else SA.lerp(1.0, 0.12, SA.smoothstep(float(fp), float(f1), float(fr)))
                sh.rotation_euler, sh.scale = Euler(((fr - f0) * (0.10 + 0.05 * idx), 0.0, 0.0), "XYZ"), Vector((env, env, env))
                sh.keyframe_insert("rotation_euler", frame=fr); sh.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(sh, interp="BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, ranges, total_frames=tf); shells.append(sh)
    m_sp, snt, sout, _ = _new_mat(f"{name_prefix}_SparkMat", empty=True)
    sem = snt.nodes.new("ShaderNodeEmission"); sem.inputs["Color"].default_value, sem.inputs["Strength"].default_value = (1.0, 0.72, 0.14, 1.0), 15.0
    _shadow_bypass(snt, sem.outputs["Emission"], sout)
    bm_sp = bmesh.new(); sr = [bm_sp.verts.new((0.0, 0.00075 * sc * math.cos(a), 0.00075 * sc * math.sin(a))) for a in ((2.0 * math.pi * i) / 6 for i in range(6))]
    sf, sb = bm_sp.verts.new((0.022 * sc, 0.0, 0.0)), bm_sp.verts.new((-0.008 * sc, 0.0, 0.0))
    for i in range(6): bm_sp.faces.new((sf, sr[i], sr[(i + 1) % 6])).smooth = bm_sp.faces.new((sb, sr[(i + 1) % 6], sr[i])).smooth = True
    bmesh.ops.recalc_face_normals(bm_sp, faces=list(bm_sp.faces))
    sp_mesh = bpy.data.meshes.new(f"{name_prefix}_Spark_Mesh"); sp_mesh.materials.append(m_sp); bm_sp.to_mesh(sp_mesh); bm_sp.free(); sp_mesh.update()
    rng, sparks = random.Random(sum(ord(c) for c in name_prefix) + 8801), []
    for idx in range(int(n_sparks)):
        so = bpy.data.objects.new(f"{name_prefix}_Spark_{idx:02d}", sp_mesh); so.parent, so.visible_camera, so.visible_glossy = root, True, True
        so.visible_diffuse = so.visible_shadow = so.visible_transmission = False; col.objects.link(so)
        cone_a, phi, spd = rng.uniform(0.08, 0.82), rng.uniform(0.0, 6.283), rng.uniform(1.4, 3.6) * sc
        vel = Vector((math.cos(cone_a) * spd, math.sin(cone_a) * math.cos(phi) * spd, math.sin(cone_a) * math.sin(phi) * spd))
        so.rotation_euler = Vector((1.0, 0.0, 0.0)).rotation_difference(vel.normalized()).to_euler("XYZ")
        l_sc, r_sc, sp_vis = rng.uniform(0.55, 1.65), rng.uniform(0.50, 1.15), []
        for f0, f1 in ranges:
            span = max(0, f1 - f0); fs0 = min(f1, f0 + (idx % max(1, min(3, span + 1))))
            fs1 = min(f1, fs0 + rng.randint(max(1, span // 2), max(1, span))); sp_vis.append((fs0, fs1))
            for fr in sorted({fs0, (fs0 + fs1) // 2, fs1}):
                t, fd = max(0.0, (fr - fs0) / 60.0), max(0.15, 1.0 - SA.smoothstep(float(max(fs0, fs1 - 3)), float(fs1), float(fr)))
                so.location = Vector((-0.004 * sc, 0.0, 0.0)) + vel * t + Vector((0.0, 0.0, -0.85 * t * t))
                so.scale = Vector((l_sc * fd, r_sc * fd, r_sc * fd)); so.keyframe_insert("location", frame=fr); so.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(so, interp="BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(so, sp_vis, total_frames=tf); sparks.append(so)
    return {"root": root, "shells": shells, "sparks": sparks}

def dead_center_bulletcam_pose(bullet_loc: Sequence[float], dist: float = 0.22, az_deg: float = 26.0, el_deg: float = 6.0) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Pure-Python dead-center Bullet-Cam (`cam_tgt == bullet_loc`, exact `d(cam - bullet)/df == (0,0,0)` zero smear)."""
    bx, by, bz = float(bullet_loc[0]), float(bullet_loc[1]), float(bullet_loc[2])
    az, el, d = math.radians(float(az_deg)), math.radians(float(el_deg)), float(dist)
    return ((bx - d * math.cos(el) * math.sin(az), by - d * math.cos(el) * math.cos(az), bz + d * math.sin(el)), (bx, by, bz))
