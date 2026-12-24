"""p12_gun_vfx.py — S3-12 AgX Muzzle Fireball, Sparks, Gunsmoke, Mach Cone, Head-Pass & Cyan Rewind Rings (<= 310 lines)."""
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

FLASH_WINS, LIGHT_WINS, SPARK_WINS = ((2, 9), (502, 509)), ((2, 5), (502, 505)), ((2, 11), (502, 511))
SMOKE_WINS, MACH_WINS, HEAD_WINS, REWIND_WINS = ((6, 72), (508, 570)), ((515, 568),), ((198, 235),), ((258, 340),)
_SPARK_SPECS = (
    (0.013, 0.014, 0.054, 0.022, 0.18, 0.96, 0.34, 9.8), (0.016, -0.022, 0.082, 0.030, -0.26, 1.15, 0.42, 10.6),
    (0.012, 0.024, 0.068, 0.016, 0.28, 0.90, 0.22, 9.2), (0.015, -0.018, 0.118, -0.024, -0.20, 1.24, -0.28, 10.0),
    (0.011, -0.028, 0.060, -0.028, -0.32, 0.94, -0.36, 8.9), (0.015, 0.028, 0.106, 0.028, 0.30, 1.16, 0.32, 10.8),
    (0.013, 0.018, 0.094, -0.032, 0.22, 1.04, -0.38, 9.4), (0.017, -0.012, 0.138, 0.018, -0.14, 1.36, 0.22, 10.5),
    (0.011, -0.024, 0.072, 0.012, -0.26, 0.88, 0.16, 8.8), (0.016, -0.020, 0.128, -0.028, -0.24, 1.26, -0.34, 9.7),
    (0.012, 0.010, 0.088, 0.036, 0.14, 1.08, 0.46, 9.5), (0.014, 0.026, 0.112, -0.016, 0.28, 1.20, -0.20, 10.1),
)

def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))
def _kf_val(node: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: node.outputs[0].default_value = float(v); node.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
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
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1]); return _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)
def _shadow_bypass(nt: Any, out: Any, surf: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None); obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.015
    obj.parent, obj.location, obj.hide_render, obj.hide_viewport = parent, Vector(loc), True, True; col.objects.link(obj); return obj
def _finish_fx(name: str, bm: Any, mats: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), blur: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in (mats if isinstance(mats, (list, tuple)) else (mats,)): me.materials.append(m)  # Append BEFORE bm.to_mesh() (Blender 5.3)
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

def _make_agx_fire_mat(name: str, root: Any, s0: float, s1: float, soot_cut: float, max_a: float, n_sc: float, core_pow: float = 2.2) -> bpy.types.Material:
    """AgX-calibrated feathered fireball: |dot(N,I)|^2.2 * warped noise, molten amber-gold ramp, shadow bypass."""
    n_hi = min(0.80, soot_cut + 0.24)
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = root
    ns = _warped_noise(nt, tc.outputs["Object"], 18.0, 0.018, n_sc, 5.5)
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), core_pow, clamp=True)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, _mr(nt, ns, soot_cut, n_hi, 0.0, 1.0), True), max_a, True)
    cr, em = nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeEmission")
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot_cut, (1.0, 0.36, 0.008, 1.0)
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = n_hi, (1.0, 0.68, 0.035, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot_cut, n_hi, s0, s1), em.inputs["Strength"])
    tr_abs, tr_clr, geo = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(_mix(nt, "RGBA", _math(nt, "MULTIPLY", fac, 2.4, True), (1.0, 1.0, 1.0, 1.0), (0.38, 0.08, 0.001, 1.0)), tr_abs.inputs["Color"])
    mx, mx_bf = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr_abs.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr_clr.outputs["BSDF"], mx_bf.inputs[2])
    _shadow_bypass(nt, out, mx_bf.outputs["Shader"]); return mat

def _make_teardrop_y(name: str, cy: float, rx: float, ry: float, rz: float, ax: float, az: float, turb: float, ph: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
        tr = 1.0 + turb * (0.48 * math.sin(3.0 * ang + 3.4 * uy + ph) + 0.32 * math.cos(5.0 * ang - 4.8 * uy + 1.7 * ph) + 0.20 * math.sin(7.0 * ang + 6.0 * uy - ph))
        tl = 1.0 + turb * 0.45 * (0.55 * math.sin(2.5 * ang + 2.2 * uy + ph) + 0.35 * math.cos(4.0 * ang - 3.6 * uy))
        env = 0.42 + 0.66 * math.sin(math.pi * (u01 ** 0.62)) - 0.28 * (u01 ** 1.8)
        v.co = Vector((ax * (u01 ** 1.4) + rx * ux * env * tr, cy + ry * uy * tl, az * (u01 ** 1.3) + rz * uz * env * tr))
    for f in bm.faces: f.smooth = True
    return _finish_fx(name, bm, mat, col, parent)

def _build_muzzle_fire_and_sparks(col: Any, muz_pos: tuple[float, float, float], fps: int, tf: int) -> dict[str, Any]:
    muz_root = _make_empty("VFX_P12_MuzzleFXRoot", muz_pos, col)
    m_core = _make_agx_fire_mat("Mat_P12_MuzzleCore", muz_root, 9.2, 12.0, 0.44, 0.92, 26.0, 2.2)
    m_out = _make_agx_fire_mat("Mat_P12_MuzzleOuter", muz_root, 5.8, 9.6, 0.44, 0.84, 34.0, 2.2)
    flashes = [_make_teardrop_y("VFX_P12_MuzzleCore", 0.042, 0.025, 0.044, 0.025, 0.0008, 0.0010, 0.22, 0.4, m_core, col, muz_root),
               _make_teardrop_y("VFX_P12_MuzzleJet", 0.098, 0.042, 0.095, 0.042, -0.0018, 0.0024, 0.28, 2.1, m_out, col, muz_root),
               _make_teardrop_y("VFX_P12_MuzzleSideFlare", 0.032, 0.040, 0.032, 0.036, 0.0040, 0.0034, 0.30, 4.3, m_out, col, muz_root)]
    for idx, fl in enumerate(flashes):
        for sf in (2, 502):
            for off, sc in ((0, 0.72), (1, 1.00), (2, 0.94), (3, 0.76), (5, 0.48), (7, 0.24)):
                s = sc * (1.0 + 0.04 * idx); _kf(fl, sf + off, scale=Vector((s * 0.96, s, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(fl, "CONSTANT", frames=[9, 501]); SA.keyframe_visibility(fl, list(FLASH_WINS), total_frames=tf)
    # 2600K warm muzzle point light (420W peak f2..5 & f502..505, 0W otherwise)
    ld = bpy.data.lights.new("Light_P12_MuzzleFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.44, 0.08), 0.06, 0.0
    m_light = bpy.data.objects.new("Light_P12_MuzzleFlash", ld); m_light.location, m_light.visible_glossy = Vector((muz_pos[0], muz_pos[1] + 0.055, muz_pos[2] + 0.008)), False
    col.objects.link(m_light)
    for fr, en in ((1, 0.0), (2, 420.0), (3, 420.0), (4, 260.0), (5, 110.0), (6, 0.0), (501, 0.0), (502, 420.0), (503, 420.0), (504, 260.0), (505, 110.0), (506, 0.0), (tf, 0.0)): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(m_light, list(LIGHT_WINS), total_frames=tf)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz, em_str) in enumerate(_SPARK_SPECS):
        mat = bpy.data.materials.new(f"Mat_P12_Spark_{k:02d}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, tc, sep = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = em_str
        nt.links.new(_mix(nt, "RGBA", sep.outputs["X"], (1.0, 0.34, 0.006, 1.0), (1.0, 0.70, 0.04, 1.0)), em.inputs["Color"])
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(_math(nt, "POWER", _math(nt, "MAXIMUM", sep.outputs["X"], 1e-4), 1.25, True), mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _shadow_bypass(nt, out, mx.outputs["Shader"])
        rs, bm, segs = 0.0010, bmesh.new(), 12; uv_l = bm.loops.layers.uv.verify()
        prof = ((-0.50, 0.06 * rs), (-0.15, 0.36 * rs), (0.22, 0.90 * rs), (0.42, rs), (0.50, 0.10 * rs))
        rings = [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(segs) for a in (2.0 * math.pi * s / segs,)] for uy, rr in prof]
        _loft_uv(bm, rings, uv_l)
        sp = _finish_fx(f"VFX_P12_MuzzleSpark_{k:02d}", bm, mat, col, muz_root, blur=True); tc.object = sp
        vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf in (2, 502):
            for off, sy, sr in ((0, 0.65, 0.90), (1, 1.00, 1.05), (4, 0.92, 0.78), (7, 0.62, 0.50), (9, 0.32, 0.28)):
                _kf(sp, sf + off, location=(p1 + vel * ((off - 1) / float(fps)) if off >= 1 else p1 * 0.45), scale=Vector((sr, sy, sr)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[11, 501]); SA.keyframe_visibility(sp, list(SPARK_WINS), total_frames=tf); sparks.append(sp)
    return {"muzzle_root": muz_root, "muzzle_flashes": flashes, "muzzle_light": m_light, "sparks": sparks}

def _build_muzzle_smoke(col: Any, smoke_pos: tuple[float, float, float], tf: int) -> bpy.types.Object:
    """Wispy rising curling gunsmoke plume from muzzle (f6..72 & f508..570) w/ feathered warped noise & shadow bypass."""
    s_root = _make_empty("VFX_P12_GunsmokeRoot", smoke_pos, col)
    def _smat(nm: str, max_a: float, c_pow: float, c0: tuple[float, ...], c1: tuple[float, ...]) -> bpy.types.Material:
        mat = bpy.data.materials.new(nm); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = s_root
        mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        for fr, z_off in ((6, 0.0), (36, -0.09), (72, -0.20), (508, 0.0), (540, -0.09), (570, -0.20)):
            mp.inputs["Location"].default_value = (0.0, 0.0, z_off); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "LINEAR"); SA.set_fcurve_interp(nt, "CONSTANT", frames=[72, 507])
        wisp = _mr(nt, _warped_noise(nt, mp.outputs["Vector"], 12.0, 0.048, 22.0, 5.5), 0.32, 0.68, 0.08, 1.0)
        core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), c_pow, True)
        sep, geo = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        u_env = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.12, 0.0, 1.0), _mr(nt, sep.outputs["X"], 0.58, 1.0, 1.0, 0.0), True)
        fade = nt.nodes.new("ShaderNodeValue")
        _kf_val(fade, [(5, 0.0), (10, 0.85), (26, 1.0), (56, 0.52), (72, 0.0), (507, 0.0), (512, 0.85), (528, 1.0), (554, 0.52), (570, 0.0)], nt)
        alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, wisp, True), u_env, True), _math(nt, "MULTIPLY", fade.outputs[0], max_a, True), True)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Roughness"].default_value = 0.92; nt.links.new(_mix(nt, "RGBA", wisp, c0, c1), bsdf.inputs["Base Color"])
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.01
        tr, mx, mx_bf = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
        nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2])
        _shadow_bypass(nt, out, mx_bf.outputs["Shader"]); return mat
    m0 = _smat("Mat_P12_GunsmokeCore", 0.44, 1.55, (0.20, 0.22, 0.25, 1.0), (0.44, 0.46, 0.50, 1.0))
    m1 = _smat("Mat_P12_GunsmokeVeil", 0.22, 1.90, (0.28, 0.30, 0.34, 1.0), (0.52, 0.54, 0.58, 1.0))
    bm, nu, nv = bmesh.new(), 40, 28; uv_l = bm.loops.layers.uv.verify()
    for mid, h_tot, r0, re, dy, ax, ay, ph in ((0, 0.24, 0.009, 0.044, 0.052, 0.015, 0.010, 0.3), (1, 0.28, 0.015, 0.068, 0.064, 0.020, 0.014, 1.4)):
        rings = [[bm.verts.new((ax * math.sin(4.4 * u + ph) * (u ** 0.78) + r_u * lb * math.cos(a), dy * (u ** 1.1) + ay * math.cos(3.6 * u + ph) * (u ** 0.8) + r_u * lb * math.sin(a), h_tot * u))
                  for j in range(nv) for a in (-2.0 * math.pi * j / nv,) for lb in (1.0 + 0.24 * math.sin(3.0 * a + 4.6 * u + ph) + 0.14 * math.cos(5.0 * a - 3.4 * u),)]
                 for i in range(nu + 1) for u in (i / float(nu),) for r_u in (r0 + re * (u ** 0.75),)]
        _loft_uv(bm, rings, uv_l, mat_idx=mid)
    smoke = _finish_fx("VFX_P12_GunsmokePlume", bm, [m0, m1], col, s_root, recalc=False)
    for sf, ef in SMOKE_WINS:
        for t, sc, dz, rz in ((0.0, (0.42, 0.42, 0.28), 0.0, 0.0), (0.28, (0.86, 0.86, 0.78), 0.008, 0.14), (0.65, (1.12, 1.12, 1.15), 0.018, 0.30), (1.0, (1.30, 1.30, 1.38), 0.028, 0.46)):
            _kf(smoke, int(round(sf + (ef - sf) * t)), location=Vector((0.0, 0.0, dz)), scale=Vector(sc), rotation_euler=Euler((0.0, 0.0, rz), "XYZ"))
    SA.set_fcurve_interp(smoke, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(smoke, "CONSTANT", frames=[72, 507]); SA.keyframe_visibility(smoke, list(SMOKE_WINS), total_frames=tf)
    return smoke

def _build_mach_cone(bullet: bpy.types.Object, col: Any, tf: int) -> bpy.types.Object:
    """Grazing LayerWeight(Facing)^3.8 Bullet-Cam Mach-Wake Cone (f515..568 ONLY, alpha<=0.14, 0 veil over nose!)."""
    mat = bpy.data.materials.new("Mat_P12_MachCone"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, sep, lw = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeLayerWeight")
    geo, mp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping"); lw.inputs["Blend"].default_value, mp.inputs["Scale"].default_value = 0.50, (32.0, 7.0, 32.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns = _noise(nt, mp.outputs["Vector"], 8.0, 6.0, 0.65).outputs["Fac"]; fade = nt.nodes.new("ShaderNodeValue")
    _kf_val(fade, [(514, 0.0), (518, 0.85), (524, 1.0), (560, 1.0), (566, 0.25), (568, 0.0)], nt)
    fres = _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 3.8, True)
    ax_n, ax_t = _mr(nt, sep.outputs["Y"], -0.028, -0.012, 1.0, 0.0), _mr(nt, sep.outputs["Y"], -0.096, -0.028, 0.0, 1.0)
    alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax_n, ax_t, True), _mr(nt, ns, 0.25, 0.78, 0.28, 1.0), True), True), 0.13, True), fade.outputs[0], True)
    em, tr, add_s, mx_bf = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value = (0.52, 0.86, 1.0, 1.0); nt.links.new(_math(nt, "MULTIPLY", alf, 1.6), em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_s.inputs[0]); nt.links.new(em.outputs["Emission"], add_s.inputs[1])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(add_s.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2]); _shadow_bypass(nt, out, mx_bf.outputs["Shader"])
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    rings = [[bm.verts.new((rad * math.cos(a), -0.011 - u * 0.087, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(18) for u in (iu / 17.0,) for rad in (0.0072 + 0.025 * (u ** 0.9),)]
    _loft_uv(bm, rings, uv_l); bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P12_MachCone", bm, mat, col, bullet, blur=True, recalc=False); tc.object = mach
    SA.keyframe_visibility(mach, list(MACH_WINS), total_frames=tf); return mach

def _ring_fresnel_mat(name: str, ref_obj: Any, c0: tuple[float, ...], c1: tuple[float, ...], strength: float, max_a: float, fade_keys: list[tuple[int, float]], soft_rim: bool = True) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, sep = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); tc.object = ref_obj
    lw, geo, fade = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeValue")
    lw.inputs["Blend"].default_value = 0.50; nt.links.new(tc.outputs["UV"], sep.inputs["Vector"]); _kf_val(fade, fade_keys, nt)
    u_env = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.30, 0.0, 1.0), _mr(nt, sep.outputs["X"], 0.60, 1.0, 1.0, 0.0), True)
    fw = _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4)
    if soft_rim:
        omf = _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", 1.0, fw, True), 1e-4)
        fres = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", fw, 1.6, True), _math(nt, "POWER", omf, 2.0, True), True), 9.5, True)
    else: fres = _math(nt, "POWER", fw, 2.4, True)
    ns = _warped_noise(nt, tc.outputs["Object"], 18.0, 0.012, 42.0, 4.5)
    alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, u_env, True), _mr(nt, ns, 0.20, 0.85, 0.38, 1.0), True), _math(nt, "MULTIPLY", fade.outputs[0], max_a, True), True)
    em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(_mix(nt, "RGBA", u_env, c0, c1), em.inputs["Color"]); em.inputs["Strength"].default_value = float(strength)
    mx, mx_bf = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2])
    _shadow_bypass(nt, out, mx_bf.outputs["Shader"]); return mat

def _make_y_ring(name: str, r_in: float, r_out: float, sweep_y: float, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    bm, nu, nv = bmesh.new(), 14, 64; uv_l = bm.loops.layers.uv.verify()
    rings = [[bm.verts.new((rr * math.cos(a), sweep_y * (u ** 1.3), rr * math.sin(a))) for j in range(nv) for a in (2.0 * math.pi * j / nv,)]
             for i in range(nu + 1) for u in (i / float(nu),) for rr in (r_in + (r_out - r_in) * (u ** 0.88),)]
    _loft_uv(bm, rings, uv_l); bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
    return _finish_fx(name, bm, mat, col, parent, loc=loc, recalc=False)

def _build_head_pass_and_rewind(col: Any, y_muz: float, y_fh: float, z_line: float, tf: int) -> dict[str, Any]:
    # 1. PG-13 Stylized Warm-Amber Head-Pass Energy Ring (f198..235, zero gore!)
    hp_root = _make_empty("VFX_P12_HeadPassRoot", (0.0, y_fh, z_line), col)
    m_hp = _ring_fresnel_mat("Mat_P12_HeadPassAmber", hp_root, (1.0, 0.50, 0.10, 1.0), (1.0, 0.80, 0.34, 1.0), 3.2, 0.28, [(197, 0.0), (202, 0.85), (212, 1.0), (226, 0.42), (235, 0.0)], soft_rim=True)
    hp_rings: list[bpy.types.Object] = []
    for idx, (ri, ro, sw, s0, s1) in enumerate(((0.018, 0.044, -0.016, 0.28, 1.48), (0.026, 0.062, -0.024, 0.22, 1.72))):
        rg = _make_y_ring(f"VFX_P12_HeadPassRing_{idx}", ri, ro, sw, m_hp, col, hp_root)
        for fr, sc in ((198, s0), (212, 1.00), (224, s1 * 0.88), (235, s1)): _kf(rg, fr, scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(rg, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rg, list(HEAD_WINS), total_frames=tf); hp_rings.append(rg)
    # 2. 5 Coaxial Cyan-Blue Rewind Rings pulsing & scrolling backward from forehead to M1911 muzzle (f258..340)
    rw_root = _make_empty("VFX_P12_RewindRingsRoot", (0.0, 0.0, z_line), col)
    m_rw = _ring_fresnel_mat("Mat_P12_RewindCyan", rw_root, (0.0, 0.32, 1.0, 1.0), (0.14, 0.86, 1.0, 1.0), 3.8, 0.42, [(257, 0.0), (263, 0.90), (298, 1.0), (332, 0.78), (340, 0.0)], soft_rim=False)
    rw_rings: list[bpy.types.Object] = []
    span = y_fh - y_muz
    for k in range(5):
        r_in, r_out = 0.020 + 0.005 * k, 0.046 + 0.007 * k
        rg = _make_y_ring(f"VFX_P12_RewindRing_{k}", r_in, r_out, 0.022, m_rw, col, rw_root)
        y_start = y_fh - 0.14 * k * span; y_end = y_muz + 0.04 * (4 - k) * span
        for fr in range(258, 341, 2):
            u = (fr - 258.0) / 82.0; yy = SA.lerp(y_start, y_end, SA.smoothstep(0.0, 1.0, u))
            pulse = 1.0 + 0.16 * math.sin(2.0 * math.pi * (u * 3.0 + 0.2 * k))
            _kf(rg, fr, location=Vector((0.0, yy, 0.0)), scale=Vector((pulse, 1.0, pulse)), rotation_euler=Euler((0.0, u * (2.5 if k % 2 == 0 else -2.5) * math.pi, 0.0), "XYZ"))
        SA.set_fcurve_interp(rg, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rg, list(REWIND_WINS), total_frames=tf); rw_rings.append(rg)
    return {"head_pass_root": hp_root, "head_pass_rings": hp_rings, "rewind_root": rw_root, "rewind_rings": rw_rings}

def build_gun_vfx(scene: Any, col: Any, C: Any, gun_info: dict[str, Any]) -> dict[str, Any]:
    """Build AgX muzzle fireball/sparks/light, wispy gunsmoke, Bullet-Cam Mach cone, Head-Pass & Cyan Rewind rings."""
    _ = scene; fps, tf = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1350))
    y_muz, z_line = float(getattr(C, "Y_MUZZLE", -1.35)), float(getattr(C, "Z_LINE", 1.28))
    y_fh = float(getattr(C, "Y_FOREHEAD", 1.16))
    mf = _build_muzzle_fire_and_sparks(col, (0.0, y_muz + 0.02, z_line), fps, tf)
    smoke = _build_muzzle_smoke(col, (0.0, y_muz + 0.015, z_line + 0.008), tf)
    mach = _build_mach_cone(gun_info["bullet"], col, tf)
    rings = _build_head_pass_and_rewind(col, y_muz, y_fh, z_line, tf)
    return {**mf, "gunsmoke": smoke, "mach_cone": mach, **rings}
