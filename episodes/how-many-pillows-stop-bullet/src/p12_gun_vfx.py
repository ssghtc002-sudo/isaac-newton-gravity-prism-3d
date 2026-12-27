"""p12_gun_vfx.py — S3-12 QA3 Molten Amber Fireball, Delicate Blue-Grey Smoke, Circular Cyan Rewind & Mach Cone (<= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # noqa: E402

# 8 hot molten amber-gold muzzle sparks: (len, x1, y1, z1, vx, vy, vz, em_str) — calibrated strictly |NDC X| <= 0.82!
_SPARK_SPECS = (
    (0.0095, 0.008, 0.014, 0.011, 0.10, 0.30, 0.22, 11.5), (0.0110, -0.010, 0.018, 0.015, -0.14, 0.34, 0.26, 12.2),
    (0.0090, 0.012, 0.016, 0.006, 0.16, 0.28, 0.14, 10.8), (0.0105, -0.009, 0.022, -0.012, -0.12, 0.36, -0.20, 11.8),
    (0.0085, -0.013, 0.015, -0.014, -0.16, 0.26, -0.22, 10.4), (0.0110, 0.013, 0.020, 0.013, 0.16, 0.33, 0.20, 12.4),
    (0.0095, 0.009, 0.019, -0.015, 0.12, 0.31, -0.24, 11.0), (0.0100, -0.006, 0.023, 0.008, -0.09, 0.35, 0.15, 11.6),
)

def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))
def _kf_val(node: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: node.outputs[0].default_value = float(v); node.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b, c)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dtype, True
    if dtype == "RGBA": nd.blend_type = "MIX"
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    idxs, oi = ((2, 3), 0) if dtype == "FLOAT" else ((6, 7), 2)
    for i, v in zip(idxs, (a, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[oi]
def _noise(nt: Any, vec: Any, scale: float, detail: float = 5.5, rough: float = 0.58) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, nd.inputs["Vector"]); return nd
def _warped_noise(nt: Any, vec: Any, w_sc: float, w_amp: float, m_sc: float, det: float = 5.5) -> Any:
    nw = _noise(nt, vec, w_sc, 3.5, 0.55); sc, add = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    sc.operation, add.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", w_amp
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec, add.inputs[0]); nt.links.new(sc.outputs["Vector"], add.inputs[1])
    return _noise(nt, add.outputs["Vector"], m_sc, det, 0.60).outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    geo, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    return _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)
def _shadow_bypass(nt: Any, out: Any, surf: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None); obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.015
    obj.parent, obj.location, obj.hide_render, obj.hide_viewport = parent, Vector(loc), True, True; col.objects.link(obj); return obj

def _finish_fx(name: str, bm: Any, mats: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), blur: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in (mats if isinstance(mats, (list, tuple)) else (mats,)): me.materials.append(m)  # Blender 5.3: append BEFORE bm.to_mesh()
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.location, obj.visible_shadow = parent, Vector(loc), False
    for attr in ("visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        if hasattr(obj, attr): setattr(obj, attr, False)
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = blur
    col.objects.link(obj); return obj

def _loft_uv(bm: Any, rings: list[list[Any]], uv_l: Any, mat_idx: int = 0) -> None:
    nu, nv = len(rings) - 1, len(rings[0])
    for i in range(nu):
        u0, u1 = i / float(max(1, nu)), (i + 1) / float(max(1, nu))
        for j in range(nv):
            j1 = (j + 1) % nv; f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1])); f.smooth, f.material_index = True, mat_idx
            v0, v1 = j / float(nv), (j + 1) / float(nv)
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_l].uv = uv

def _make_agx_fire_mat(name: str, root: Any, s0: float, s1: float, soot_cut: float, max_a: float, n_sc: float, n_hi: float = 0.72) -> bpy.types.Material:
    """Saturated molten amber-gold AgX fireball: |N.I|^1.8 * multi-freq warped noise, 3-stop orange-red ramp & shadow bypass."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = root
    ns_w = _warped_noise(nt, tc.outputs["Object"], 26.0, 0.018, n_sc, 6.0)
    ns = _mix(nt, "FLOAT", 0.32, ns_w, _noise(nt, tc.outputs["Object"], n_sc * 2.1, 6.0, 0.65).outputs["Fac"])
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 1.8, clamp=True)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, _mr(nt, ns, soot_cut, n_hi, 0.0, 1.0), clamp=True), max_a, clamp=True)
    cr, em = nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeEmission"); els = cr.color_ramp.elements
    els[0].position, els[0].color = soot_cut, (1.0, 0.12, 0.002, 1.0)
    els.new(0.5 * (soot_cut + n_hi)).color = (1.0, 0.34, 0.006, 1.0)
    els[-1].position, els[-1].color = n_hi, (1.0, 0.58, 0.018, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot_cut, n_hi, s0, s1), em.inputs["Strength"])
    tr_clr, geo = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeNewGeometry"); tr_clr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx, mx_bf = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr_clr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr_clr.outputs["BSDF"], mx_bf.inputs[2])
    _shadow_bypass(nt, out, mx_bf.outputs["Shader"]); return mat

def _make_teardrop_y(name: str, cy: float, rx: float, ry: float, rz: float, turb: float, ph: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    """Organic billowing turbulent fireball shell (rounded multi-harmonic lobes, ZERO pointed white cone silhouette)."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
        tr = 1.0 + turb * (0.45 * math.sin(3.0 * ang + 3.8 * uy + ph) + 0.34 * math.cos(5.0 * ang - 5.2 * uy + 1.7 * ph) + 0.21 * math.sin(7.0 * ang + 2.4 * uy - ph))
        tl = 1.0 + turb * 0.42 * (0.52 * math.sin(2.5 * ang + 2.8 * uy + ph) + 0.36 * math.cos(4.0 * ang - 4.1 * uy) + 0.18 * math.sin(6.0 * ang + 3.2 * uy))
        env = 0.62 + 0.42 * math.sin(math.pi * (u01 ** 0.72))
        v.co = Vector((rx * ux * env * tr, cy + ry * uy * tl, rz * uz * env * tr))
    for f in bm.faces: f.smooth = True
    return _finish_fx(name, bm, mat, col, parent)

def _build_muzzle_fire_and_sparks(col: Any, crown_fn: Any, shots: tuple[int, int], fps: int, tf: int) -> dict[str, Any]:
    """3 nested billowing AgX molten amber-gold plumes flush on crown (f2..5, f626..631) + balanced flash light & sparks."""
    f_s1, f_s2 = shots; flash_wins, light_wins, spark_wins = [(f_s1, f_s1 + 3), (f_s2, f_s2 + 5)], [(f_s1, f_s1 + 4), (f_s2, f_s2 + 6)], [(f_s1, f_s1 + 7), (f_s2, f_s2 + 7)]
    muz_root = _make_empty("VFX_P12_MuzzleFXRoot", crown_fn(1.0), col); crown_kfs: set[int] = {1, tf}
    for sf in shots: crown_kfs.update(range(max(1, sf - 1), min(tf, sf + 32) + 1))
    for fr in sorted(crown_kfs): _kf(muz_root, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(muz_root, "CONSTANT", frames=[f_s1 + 32, max(1, f_s2 - 1)])
    m_core, m_out = _make_agx_fire_mat("Mat_P12_MuzzleCore", muz_root, 5.5, 8.2, 0.40, 0.88, 26.0, 0.72), _make_agx_fire_mat("Mat_P12_MuzzleOuter", muz_root, 4.2, 6.6, 0.44, 0.66, 34.0, 0.74)
    flashes = [_make_teardrop_y("VFX_P12_MuzzleCore", 0.019, 0.018, 0.020, 0.018, 0.28, 0.4, m_core, col, muz_root),
               _make_teardrop_y("VFX_P12_MuzzleJet", 0.030, 0.024, 0.026, 0.024, 0.34, 2.1, m_out, col, muz_root),
               _make_teardrop_y("VFX_P12_MuzzleSideFlare", 0.012, 0.032, 0.017, 0.030, 0.36, 4.3, m_out, col, muz_root)]
    s_curves = (((0, 1.12), (1, 1.28), (2, 1.20), (3, 0.62)), ((0, 1.10), (1, 1.26), (2, 1.24), (3, 1.20), (4, 1.12), (5, 0.58)))
    for idx, fl in enumerate(flashes):
        for sf, curve in zip(shots, s_curves):
            for off, sc in curve:
                s = sc * (1.0 + 0.03 * idx); _kf(fl, sf + off, scale=Vector((s * 0.96, s, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(fl, "CONSTANT", frames=[f_s1 + 3, max(1, f_s2 - 1)])
        SA.keyframe_visibility(fl, flash_wins, total_frames=tf)
    ld = bpy.data.lights.new("Light_P12_MuzzleFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.36, 0.015), 0.022, 0.0
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.14  # Keep molten fireball glow without washing black polymer beige
    if hasattr(ld, "specular_factor"): ld.specular_factor = 1.0
    m_light = bpy.data.objects.new("Light_P12_MuzzleFlash", ld); m_light.parent, m_light.location, m_light.visible_glossy = muz_root, Vector((0.0, 0.040, 0.006)), True
    col.objects.link(m_light); l_keys = [(1, 0.0), (tf, 0.0)]
    l_curves = (((-1, 0.0), (0, 18.0), (1, 20.0), (2, 16.0), (3, 8.0), (4, 3.0), (5, 0.0)), ((-1, 0.0), (0, 18.0), (1, 20.0), (2, 18.0), (3, 16.0), (4, 14.0), (5, 7.0), (6, 2.0), (7, 0.0)))
    for sf, lcv in zip(shots, l_curves): l_keys.extend((max(1, sf + off), en) for off, en in lcv)
    for fr, en in sorted(dict(l_keys).items()): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(m_light, light_wins, total_frames=tf)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz, em_str) in enumerate(_SPARK_SPECS):
        mat = bpy.data.materials.new(f"Mat_P12_Spark_{k:02d}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, tc, sep = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = em_str * 0.72
        nt.links.new(_mix(nt, "RGBA", sep.outputs["X"], (1.0, 0.20, 0.003, 1.0), (1.0, 0.56, 0.018, 1.0)), em.inputs["Color"])
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(_math(nt, "POWER", _math(nt, "MAXIMUM", sep.outputs["X"], 1e-4), 1.20, clamp=True), mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _shadow_bypass(nt, out, mx.outputs["Shader"])
        rs, bm, segs = 0.00075, bmesh.new(), 10; uv_l = bm.loops.layers.uv.verify()
        prof = ((-0.50, 0.06 * rs), (-0.15, 0.36 * rs), (0.22, 0.90 * rs), (0.42, rs), (0.50, 0.10 * rs))
        _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(segs) for a in (2.0 * math.pi * s / segs,)] for uy, rr in prof], uv_l)
        sp = _finish_fx(f"VFX_P12_MuzzleSpark_{k:02d}", bm, mat, col, muz_root, blur=False); tc.object = sp
        vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf in shots:
            for off, sy, sr in ((0, 0.62, 0.88), (1, 1.00, 1.00), (4, 0.86, 0.72), (7, 0.40, 0.34)):
                dt = max(0.0, (off - 1) / float(fps)); t_drag = dt * (1.0 - 0.30 * min(1.0, dt / 0.10))
                _kf(sp, sf + off, location=(p1 + vel * t_drag if off >= 1 else p1 * 0.42), scale=Vector((sr, sy, sr)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[f_s1 + 7, max(1, f_s2 - 1)])
        SA.keyframe_visibility(sp, spark_wins, total_frames=tf); sparks.append(sp)
    return {"muzzle_root": muz_root, "muzzle_flashes": flashes, "muzzle_light": m_light, "sparks": sparks}

def _build_muzzle_and_chamber_smoke(col: Any, muz_root: Any, port_pos: tuple[float, float, float], wins: list[tuple[int, int]], tf: int) -> list[bpy.types.Object]:
    """Delicate low-opacity (alpha<=0.16) curling blue-grey gunsmoke ribbons anchored flush on crown & ejection port."""
    (w1a, w1b), (w2a, w2b) = wins; port_root = _make_empty("VFX_P12_PortSmokeRoot", port_pos, col)
    mat = bpy.data.materials.new("Mat_P12_GunsmokeRibbon"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, mp = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    tc.object = muz_root; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    for fr, z_off in ((w1a, 0.0), (int(0.5 * (w1a + w1b)), -0.11), (w1b, -0.24), (w2a, 0.0), (w2b, -0.07)):
        mp.inputs["Location"].default_value = (0.0, 0.0, z_off); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "LINEAR"); SA.set_fcurve_interp(nt, "CONSTANT", frames=[w1b, max(1, w2a - 1)])
    wisp = _mr(nt, _warped_noise(nt, mp.outputs["Vector"], 18.0, 0.030, 34.0, 5.5), 0.34, 0.74, 0.0, 1.0)
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.4, clamp=True)
    sep, geo = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_env = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.08, 0.0, 1.0), _mr(nt, sep.outputs["X"], 0.42, 1.0, 1.0, 0.0), clamp=True)
    fade = nt.nodes.new("ShaderNodeValue")
    _kf_val(fade, [(max(1, w1a - 1), 0.0), (w1a + 5, 0.85), (w1a + 24, 1.0), (w1b - 14, 0.62), (w1b, 0.28), (w1b + 1, 0.0),
                   (max(1, w2a - 1), 0.0), (w2a + 3, 0.85), (w2b - 3, 0.70), (w2b, 0.0)], nt)
    alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, wisp, clamp=True), u_env, clamp=True), _math(nt, "MULTIPLY", fade.outputs[0], 0.13, clamp=True), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Roughness"].default_value = 0.94
    nt.links.new(_mix(nt, "RGBA", wisp, (0.16, 0.21, 0.28, 1.0), (0.34, 0.40, 0.48, 1.0)), bsdf.inputs["Base Color"])
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.01
    tr, mx, mx_bf = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2])
    _shadow_bypass(nt, out, mx_bf.outputs["Shader"])
    def _ribbon(name: str, parent: Any, loc: tuple[float, float, float], strands: tuple[tuple[float, ...], ...]) -> bpy.types.Object:
        bm, nu, nv = bmesh.new(), 40, 18; uv_l = bm.loops.layers.uv.verify()
        for h_tot, r0, r_end, dy, ax, ay, ph in strands:
            rings = [[bm.verts.new((ax * math.sin(5.2 * u + ph) * (u ** 0.85) + r_u * lb * math.cos(a),
                                    dy * (u ** 1.15) + ay * math.cos(4.2 * u + ph) * (u ** 0.85) + r_u * lb * math.sin(a), h_tot * u))
                      for j in range(nv) for a in (-2.0 * math.pi * j / nv,)
                      for lb in (1.0 + 0.26 * math.sin(3.0 * a + 5.8 * u + ph) + 0.14 * math.cos(5.0 * a - 4.2 * u),)]
                     for i in range(nu + 1) for u in (i / float(nu),) for r_u in (r0 + (r_end - r0) * (u ** 0.72),)]
            _loft_uv(bm, rings, uv_l, mat_idx=0)
        obj = _finish_fx(name, bm, [mat], col, parent, loc=loc, recalc=False)
        for sf, ef in wins:
            for t, sc, rz in ((0.0, (0.58, 0.58, 0.22), 0.0), (0.30, (0.85, 0.85, 0.68), 0.14), (0.72, (0.98, 0.98, 0.96), 0.30), (1.0, (1.06, 1.06, 1.08), 0.42)):
                _kf(obj, int(round(sf + (ef - sf) * t)), location=Vector(loc), scale=Vector(sc), rotation_euler=Euler((0.0, 0.0, rz), "XYZ"))
        SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(obj, "CONSTANT", frames=[w1b, max(1, w2a - 1)])
        SA.keyframe_visibility(obj, wins, total_frames=tf); return obj
    return [_ribbon("VFX_P12_GunsmokePlume", muz_root, (0.0, -0.001, 0.0), ((0.108, 0.0022, 0.0068, 0.015, 0.009, 0.008, 0.4), (0.090, 0.0018, 0.0054, 0.011, -0.008, 0.007, 2.5))),
            _ribbon("VFX_P12_ChamberSmokeWisp", port_root, (0.0, 0.0, -0.002), ((0.082, 0.0018, 0.0050, 0.008, 0.007, 0.006, 1.8),))]

def _make_bullet_tracker(col: Any, C: Any, tf: int) -> bpy.types.Object:
    """Non-spinning world-space tracker locked to C.bullet_pos_at(f) (+Y forward) for MachCone, wake & rewind."""
    trk = _make_empty("VFX_P12_BulletTrackRoot", C.bullet_pos_at(1.0), col)
    f_p1, f_hx = int(C.EV.get("single_pillow_hit", 296)), int(C.EV.get("head_exit", 358))
    f_rw0, f_rw1 = int(C.EV.get("rewind_start", 382)), int(C.EV.get("rewind_end", 460))
    f_s2, f_bc1 = int(C.EV.get("shot2_fire", 626)), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1])
    kfs = set(range(1, tf + 1, 4)) | {1, tf}
    for a, b in ((max(1, f_p1 - 16), min(tf, f_hx + 16)), (max(1, f_rw0 - 4), min(tf, f_rw1 + 8)), (max(1, f_s2 - 2), min(tf, f_bc1 + 4))): kfs.update(range(a, b + 1))
    for fr in sorted(kfs): _kf(trk, fr, location=Vector(C.bullet_pos_at(float(fr))))
    SA.set_fcurve_interp(trk, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(trk, "CONSTANT", frames=[f_rw1, max(1, f_s2 - 1)]); return trk

def _build_mach_and_bcam_lights(trk: Any, col: Any, C: Any, tf: int, rim_lights: list[Any] | None = None) -> tuple[bpy.types.Object, bpy.types.Object, list[bpy.types.Object]]:
    """MachCone, BulletWakeShimmer & light-linked warm brass L_P12_BulletRearBase on Bullet-Cam [(22, 76), (642, 694)]."""
    _ = C; bcam_wins = [(22, 76), (642, 694)]
    def _cone(name: str, wins: list[tuple[int, int]], f_pow: float, max_a: float, col_rgb: tuple[float, ...], y_s: float, y_e: float, r0: float, r1: float) -> bpy.types.Object:
        mat = bpy.data.materials.new(f"Mat_{name}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, tc, sep, lw = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeLayerWeight")
        geo, mp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping"); lw.inputs["Blend"].default_value, mp.inputs["Scale"].default_value = 0.50, (32.0, 7.0, 32.0)
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        ns = _noise(nt, mp.outputs["Vector"], 8.0, 6.0, 0.65).outputs["Fac"]; fade = nt.nodes.new("ShaderNodeValue")
        f_keys: dict[int, float] = {1: 0.0, tf: 0.0}
        for w0, w1 in wins: f_keys.update({max(1, w0 - 1): 0.0, w0 + 3: 0.90, w0 + 7: 1.0, max(w0 + 7, w1 - 4): 1.0, w1: 0.0})
        _kf_val(fade, sorted(f_keys.items()), nt)
        fres = _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), f_pow, clamp=True)
        ax_n, ax_t = _mr(nt, sep.outputs["Y"], y_s - 0.012, y_s, 1.0, 0.0), _mr(nt, sep.outputs["Y"], y_e, y_s - 0.012, 0.0, 1.0)
        alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax_n, ax_t, clamp=True), _mr(nt, ns, 0.24, 0.78, 0.30, 1.0), clamp=True), clamp=True), max_a, clamp=True), fade.outputs[0], clamp=True)
        em, tr, add_s, mx_bf = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
        em.inputs["Color"].default_value = col_rgb; nt.links.new(_math(nt, "MULTIPLY", alf, 1.40), em.inputs["Strength"])
        nt.links.new(tr.outputs["BSDF"], add_s.inputs[0]); nt.links.new(em.outputs["Emission"], add_s.inputs[1])
        nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(add_s.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2]); _shadow_bypass(nt, out, mx_bf.outputs["Shader"])
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
        rings = [[bm.verts.new((rad * math.cos(a), y_s + u * (y_e - y_s), rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(18) for u in (iu / 17.0,) for rad in (r0 + (r1 - r0) * (u ** 0.9),)]
        _loft_uv(bm, rings, uv_l); bm.normal_update()
        for f in bm.faces:
            c = f.calc_center_median()
            if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
        obj = _finish_fx(name, bm, mat, col, trk, blur=True, recalc=False); tc.object = obj; SA.keyframe_visibility(obj, wins, total_frames=tf); return obj
    ll_b = bpy.data.collections.get("LL_P12_BulletOnly") or bpy.data.collections.new("LL_P12_BulletOnly")
    if (bul := bpy.data.objects.get("Hero_V27_Bullet")) is not None and bul.name not in ll_b.objects: ll_b.objects.link(bul)
    rb_ld = bpy.data.lights.new("L_P12_BulletRearBase_Data", type="AREA"); rb_ld.shape, rb_ld.size, rb_ld.energy = "SQUARE", 0.22, 0.0
    if hasattr(rb_ld, "use_temperature"): rb_ld.use_temperature, rb_ld.color = False, (1.0, 0.62, 0.30)
    if hasattr(rb_ld, "spread"): rb_ld.spread = math.radians(80.0)
    if hasattr(rb_ld, "diffuse_factor"): rb_ld.diffuse_factor = 0.20
    rb_lo = bpy.data.objects.new("L_P12_BulletRearBase", rb_ld); rb_lo.parent, rb_lo.location = trk, Vector((-0.065, -0.155, -0.055))
    rb_lo.rotation_euler = (Vector((0.0, -0.008, 0.0)) - rb_lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    rb_lo.visible_camera, rb_lo.visible_diffuse, rb_lo.visible_glossy = False, True, True
    if hasattr(rb_lo, "visible_volume_scatter"): rb_lo.visible_volume_scatter = False
    if hasattr(rb_lo, "light_linking"): rb_lo.light_linking.receiver_collection = ll_b
    col.objects.link(rb_lo)
    for fr, en in ((1, 0.0), (21, 0.0), (22, 0.16), (76, 0.16), (77, 0.0), (641, 0.0), (642, 0.16), (694, 0.16), (695, 0.0), (tf, 0.0)): _kf(rb_ld, fr, energy=en)
    SA.set_fcurve_interp(rb_ld, "CONSTANT"); SA.keyframe_visibility(rb_lo, bcam_wins, total_frames=tf)
    return (_cone("VFX_P12_MachCone", bcam_wins, 3.8, 0.065, (0.58, 0.88, 1.0, 1.0), -0.0235, -0.108, 0.0076, 0.030),
            _cone("VFX_P12_BulletWakeShimmer", bcam_wins, 3.6, 0.070, (0.78, 0.90, 1.0, 1.0), -0.0175, -0.078, 0.0058, 0.022), list(rim_lights or ()) + [rb_lo])

def _torus_fresnel_mat(name: str, ref_obj: Any, c0: tuple[float, ...], c1: tuple[float, ...], strength: float, max_a: float, fade_keys: list[tuple[int, float]], f_pow: float = 2.6, inner_w: float = 0.22) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, lw = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeLayerWeight")
    tc.object, lw.inputs["Blend"].default_value = ref_obj, 0.50; fade = nt.nodes.new("ShaderNodeValue"); _kf_val(fade, fade_keys, nt)
    fw = _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4); rim = _math(nt, "POWER", fw, f_pow, clamp=True)
    inner = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", 1.0, fw, clamp=True), 1e-4), 1.6, clamp=True), inner_w, clamp=True)
    ns = _mr(nt, _warped_noise(nt, tc.outputs["Object"], 20.0, 0.008, 44.0, 4.0), 0.15, 0.85, 0.42 if inner_w < 0.05 else 0.72, 1.0)
    alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "ADD", rim, inner, clamp=True), ns, clamp=True), _math(nt, "MULTIPLY", fade.outputs[0], max_a, clamp=True), clamp=True)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix(nt, "RGBA", rim, c0, c1), em.inputs["Color"]); em.inputs["Strength"].default_value = float(strength)
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _shadow_bypass(nt, out, mx.outputs["Shader"]); return mat

def _make_torus_xz(name: str, r_maj: float, r_min: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    bm, nu, nv = bmesh.new(), 64, 24
    rings = [[bm.verts.new(((r_maj + r_min * math.cos(2.0 * math.pi * j / nv)) * math.cos(2.0 * math.pi * i / nu), r_min * math.sin(2.0 * math.pi * j / nv),
                            (r_maj + r_min * math.cos(2.0 * math.pi * j / nv)) * math.sin(2.0 * math.pi * i / nu))) for j in range(nv)] for i in range(nu)]
    for i in range(nu):
        for j in range(nv): bm.faces.new((rings[i][j], rings[(i + 1) % nu][j], rings[(i + 1) % nu][(j + 1) % nv], rings[i][(j + 1) % nv])).smooth = True
    return _finish_fx(name, bm, mat, col, parent, recalc=True)

def _make_helical_ribbon_y(name: str, length: float, width: float, rad: float, ang0: float, twist: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    bm, n_s = bmesh.new(), 28; uv_l = bm.loops.layers.uv.verify(); rows = []
    for i in range(n_s + 1):
        u = i / float(n_s); ang, rr, hw = ang0 + twist * u, rad * (1.0 + 0.25 * u), 0.5 * width * (1.0 - 0.85 * (u ** 1.15)); cx, cz = rr * math.cos(ang), rr * math.sin(ang)
        rows.append((bm.verts.new((cx - hw * math.sin(ang), u * length, cz + hw * math.cos(ang))), bm.verts.new((cx + hw * math.sin(ang), u * length, cz - hw * math.cos(ang))), u))
    for i in range(n_s):
        a0, a1, u0 = rows[i]; b0, b1, u1 = rows[i + 1]; f = bm.faces.new((a0, b0, b1, a1)); f.smooth = True
        for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))): lp[uv_l].uv = uv
    return _finish_fx(name, bm, mat, col, parent, recalc=False)

def _build_head_shock_and_rewind(col: Any, trk: Any, C: Any, tf: int) -> dict[str, Any]:
    """Subtle forehead shock ring (f342..358, alpha x0.55) & legible x1.45 rewind shimmer rings/ribbons (f382..460)."""
    f_he, f_hx, f_rw0, f_rw1 = int(C.EV.get("head_entry", 342)), int(C.EV.get("head_exit", 358)), int(C.EV.get("rewind_start", 382)), int(C.EV.get("rewind_end", 460))
    b2_a, b2_b = int(C.BEATS["2_REWIND_TRACK"][0]), int(C.BEATS["2_REWIND_TRACK"][1])
    hp_root, hp_end = _make_empty("VFX_P12_HeadPassRoot", tuple(float(v) for v in C.HERO_FACE_IMPACT_WORLD), col), f_hx + 6
    m_hp = _torus_fresnel_mat("Mat_P12_HeadPassShock", hp_root, (1.0, 0.62, 0.22, 1.0), (1.0, 0.92, 0.72, 1.0), 2.8, 0.132, [(f_he - 1, 0.0), (f_he, 0.90), (int(0.5 * (f_he + f_hx)), 1.0), (f_hx, 0.72), (hp_end, 0.0)], f_pow=2.6)
    hp_rings: list[bpy.types.Object] = []
    for idx, (rm, rt, s0, s1) in enumerate(((0.022, 0.0022, 0.45, 1.50), (0.030, 0.0020, 0.36, 1.65))):
        rg = _make_torus_xz(f"VFX_P12_HeadPassRing_{idx}", rm, rt, m_hp, col, hp_root)
        for fr, sc in ((f_he, s0), (int(0.5 * (f_he + f_hx)), 1.02), (f_hx, s1 * 0.88), (hp_end, s1)): _kf(rg, fr, scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(rg, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rg, [(f_he, hp_end)], total_frames=tf); hp_rings.append(rg)
    rw_win, span_f = [(f_rw0, f_rw1)], max(1, f_rw1 - f_rw0)
    m_rw = _torus_fresnel_mat("Mat_P12_RewindShimmer", trk, (0.90, 0.94, 1.00, 1.0), (1.00, 0.96, 0.88, 1.0), 2.4, 0.19, [(f_rw0 - 2, 0.0), (f_rw0, 0.95), (int(0.5 * (f_rw0 + f_rw1)), 1.00), (f_rw1 - 4, 0.95), (f_rw1, 0.88), (f_rw1 + 1, 0.0)], f_pow=2.4, inner_w=0.0)
    rw_rings: list[bpy.types.Object] = []
    for k in range(5):
        rg = _make_torus_xz(f"VFX_P12_RewindShimmer_{k}", 0.064 + 0.022 * k, 0.72 * (0.0092 + 0.00090 * k), m_rw, col, trk); wraps, prev_p = [], -1.0
        for fr in range(f_rw0, f_rw1 + 1):
            u, by = (fr - f_rw0) / float(span_f), float(C.bullet_pos_at(float(fr))[1]); p = (u * 3.2 + k / 5.0) % 1.0
            if prev_p > 0.7 and p < 0.3: wraps.append(fr - 1)
            prev_p, env, ef = p, (0.78 + 0.36 * math.sin(math.pi * p)) * (1.0 + 0.28 * math.sin(math.pi * u)), 1.0 - 0.12 * SA.smoothstep(f_rw1 - 6, f_rw1, fr)
            _kf(rg, fr, location=Vector((0.0, max(SA.lerp(0.28, -0.22, p), (float(C.Y_MUZZLE) + 0.016 + 0.016 * k) - by), 0.0)), scale=Vector((env * ef, ef, env * ef)))
        SA.set_fcurve_interp(rg, "LINEAR")
        if wraps: SA.set_fcurve_interp(rg, "CONSTANT", frames=wraps)
        SA.keyframe_visibility(rg, rw_win, total_frames=tf); rw_rings.append(rg)
    m_rb = bpy.data.materials.new("Mat_P12_RewindRibbonShimmer"); m_rb.use_nodes = True; ntr = m_rb.node_tree; ntr.nodes.clear()
    outr, tcr, sepr = ntr.nodes.new("ShaderNodeOutputMaterial"), ntr.nodes.new("ShaderNodeTexCoord"), ntr.nodes.new("ShaderNodeSeparateXYZ"); ntr.links.new(tcr.outputs["UV"], sepr.inputs["Vector"])
    u_a = _math(ntr, "MULTIPLY", _mr(ntr, sepr.outputs["X"], 0.0, 0.14, 0.0, 1.0), _mr(ntr, sepr.outputs["X"], 0.44, 1.0, 1.0, 0.0), clamp=True)
    v_a = _math(ntr, "SUBTRACT", 1.0, _math(ntr, "MULTIPLY", _math(ntr, "ABSOLUTE", _math(ntr, "SUBTRACT", sepr.outputs["Y"], 0.5)), 2.0), clamp=True)
    emr, trr, mxr = ntr.nodes.new("ShaderNodeEmission"), ntr.nodes.new("ShaderNodeBsdfTransparent"), ntr.nodes.new("ShaderNodeMixShader"); emr.inputs["Strength"].default_value = 5.5
    ntr.links.new(_mix(ntr, "RGBA", sepr.outputs["X"], (1.00, 0.96, 0.90, 1.0), (0.86, 0.92, 1.00, 1.0)), emr.inputs["Color"])
    ntr.links.new(_math(ntr, "MULTIPLY", _math(ntr, "MULTIPLY", u_a, v_a, clamp=True), 0.42, clamp=True), mxr.inputs["Fac"])
    ntr.links.new(trr.outputs["BSDF"], mxr.inputs[1]); ntr.links.new(emr.outputs["Emission"], mxr.inputs[2]); _shadow_bypass(ntr, outr, mxr.outputs["Shader"])
    rw_streaks: list[bpy.types.Object] = []
    for k in range(4):
        rb = _make_helical_ribbon_y(f"VFX_P12_RewindRibbon_{k:02d}", 0.230 + 0.026 * (k % 2), 0.0145, 0.032 + 0.011 * k, 0.5 * math.pi * k + 0.25, 1.45 if k % 2 == 0 else -1.35, m_rb, col, trk)
        rb.location = Vector((0.0, 0.018, 0.0)); tw = (-2.2 if k % 2 == 0 else 2.0) * math.pi
        for fr, s in ((f_rw0, 1.0), (f_rw1 - 6, 1.0), (f_rw1, 0.86)): _kf(rb, fr, rotation_euler=Euler((0.0, tw * (fr - f_rw0) / float(span_f), 0.0), "XYZ"), scale=Vector((s, s, s)))
        SA.set_fcurve_interp(rb, "LINEAR"); SA.keyframe_visibility(rb, rw_win, total_frames=tf); rw_streaks.append(rb)
    rw_ld = bpy.data.lights.new("Light_P12_RewindShimmerFill_Data", type="POINT"); rw_ld.color, rw_ld.shadow_soft_size, rw_ld.energy = (0.88, 0.94, 1.0), 0.14, 0.0
    if hasattr(rw_ld, "diffuse_factor"): rw_ld.diffuse_factor = 0.0
    rw_light = bpy.data.objects.new("Light_P12_RewindShimmerFill", rw_ld); rw_light.parent, rw_light.location, rw_light.visible_diffuse, rw_light.visible_glossy = trk, Vector((0.30, -0.06, 0.08)), False, True
    col.objects.link(rw_light)
    for fr, en in ((1, 0.0), (max(1, b2_a - 1), 0.0), (b2_a, 1.2), (f_rw0, 1.8), (f_rw1 - 4, 2.0), (f_rw1, 1.6), (b2_b, 0.0), (tf, 0.0)): _kf(rw_ld, fr, energy=en)
    SA.set_fcurve_interp(rw_ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rw_light, [(b2_a, b2_b)], total_frames=tf)
    return {"head_pass_root": hp_root, "head_pass_rings": hp_rings, "rewind_root": trk, "rewind_rings": rw_rings, "rewind_streaks": rw_streaks, "rewind_light": rw_light}

def build_gun_vfx(scene: Any, col: Any, C: Any, gun_info: dict[str, Any]) -> dict[str, Any]:
    """Build R3 molten amber fireball, balanced flash light, BulletRearBase light, smoke, Mach cone & shock/rewind rings."""
    _ = scene; fps, tf = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440))
    muz_fb = tuple(float(v) for v in gun_info.get("muzzle_loc", (0.0, float(C.Y_MUZZLE), float(C.Z_LINE))))
    crown_fn, port_pos = gun_info.get("crown_pos_fn") or (lambda _f: muz_fb), tuple(float(v) for v in gun_info.get("eject_port_world", (0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008)))
    f_s1, f_s2 = int(C.EV.get("shot1_fire", 2)), int(C.EV.get("shot2_fire", 626))
    s1_end, s2_end = int(C.BEATS["1A_GLOCK_MACRO"][1]), min(int(C.EV.get("bullet_cam_2", f_s2 + 18)) + 1, int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))
    mf = _build_muzzle_fire_and_sparks(col, crown_fn, (f_s1, f_s2), fps, tf)
    smokes = _build_muzzle_and_chamber_smoke(col, mf["muzzle_root"], port_pos, [(f_s1 + 2, s1_end), (f_s2 + 2, s2_end)], tf)
    trk = gun_info.get("bullet_tracker") or _make_bullet_tracker(col, C, tf)
    mach, wake, bcam_lights = _build_mach_and_bcam_lights(trk, col, C, tf, rim_lights=gun_info.get("bullet_rim_lights"))
    rings = _build_head_shock_and_rewind(col, trk, C, tf)
    return {**mf, "gunsmoke": smokes[0], "gunsmoke_wisps": smokes, "bullet_tracker": trk, "mach_cone": mach, "bullet_wake": wake, "bcam_lights": bcam_lights, **rings}
