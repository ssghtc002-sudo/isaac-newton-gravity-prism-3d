"""v21_deagle_vfx.py — S3-11 V21 AgX Multi-Shell Feathered Muzzle Fireball, Sparks & Flash Light (<= 140 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA, v21_tp_contract as C  # noqa: E402

FLASH_VIS_WINDOWS, LIGHT_VIS_WINDOWS, SPARK_VIS_WINDOWS = ((2, 6), (610, 615)), ((2, 5), (610, 613)), ((2, 7), (610, 615))
_SPARK_SPECS = (
    (0.012, 0.058, 0.018, 0.032, 0.92, 0.20, 0.44, 9.2), (0.015, 0.088, -0.028, 0.038, 1.12, -0.30, 0.48, 10.2),
    (0.012, 0.072, 0.026, 0.024, 0.88, 0.28, 0.28, 8.8), (0.016, 0.132, -0.020, -0.026, 1.24, -0.22, -0.30, 9.8),
    (0.011, 0.064, -0.032, -0.034, 0.94, -0.32, -0.40, 8.5), (0.015, 0.118, 0.030, 0.032, 1.16, 0.30, 0.36, 10.5),
    (0.013, 0.104, 0.022, -0.038, 1.04, 0.24, -0.44, 9.0), (0.017, 0.152, -0.014, 0.020, 1.38, -0.16, 0.24, 10.4),
    (0.011, 0.078, -0.026, 0.014, 0.86, -0.28, 0.16, 8.6), (0.016, 0.142, -0.022, -0.032, 1.28, -0.26, -0.40, 9.6),
)

def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=fr)
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = f0, f1, t0, t1
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_rgba(nt: Any, fac: Any, a: tuple[float, ...], b: tuple[float, ...]) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", "MIX", True
    nt.links.new(fac, nd.inputs[0]); nd.inputs[6].default_value, nd.inputs[7].default_value = a, b; return nd.outputs[2]
def _noise(nt: Any, vec: Any, scale: float, detail: float = 5.0, rough: float = 0.56) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, nd.inputs["Vector"]); return nd
def _shadow_bypass(nt: Any, out: Any, surf: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _finish_fx(name: str, bm: Any, mat: bpy.types.Material, col: Any, parent: Any, blur: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat)  # Append BEFORE bm.to_mesh() (Blender 5.3)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.visible_shadow = parent, False
    for attr in ("visible_diffuse", "visible_volume_scatter"):
        if hasattr(obj, attr): setattr(obj, attr, False)
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = blur
    col.objects.link(obj); return obj

def _make_agx_fire_mat(name: str, root: Any, s0: float, s1: float, soot_cut: float, max_a: float, n_sc: float, c0: tuple[float, ...] = (1.0, 0.14, 0.0004, 1.0), c1: tuple[float, ...] = (1.0, 0.38, 0.004, 1.0), core_pow: float = 2.15) -> bpy.types.Material:
    """True multi-shell feathered AgX fire w/ warm blue-blocking Transparent tint, deep molten amber-gold ramp & zero hard rim."""
    n_hi = min(0.78, soot_cut + 0.24)
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = root
    nw = _noise(nt, tc.outputs["Object"], 18.0, 4.0, 0.55); w_sc, warp = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    w_sc.operation, w_sc.inputs["Scale"].default_value, warp.operation = "SCALE", 0.018, "ADD"
    nt.links.new(nw.outputs["Color"], w_sc.inputs[0]); nt.links.new(tc.outputs["Object"], warp.inputs[0]); nt.links.new(w_sc.outputs["Vector"], warp.inputs[1])
    ns = _noise(nt, warp.outputs["Vector"], n_sc, 5.5, 0.58); geo, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True), 1e-4), core_pow, clamp=True)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, _mr(nt, ns.outputs["Fac"], soot_cut, n_hi, 0.0, 1.0), clamp=True), max_a, clamp=True)
    cr, em = nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeEmission")
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot_cut, c0
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = n_hi, c1
    nt.links.new(ns.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns.outputs["Fac"], soot_cut, n_hi, s0, s1), em.inputs["Strength"])
    tr_abs, tr_clr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(_mix_rgba(nt, _math(nt, "MULTIPLY", fac, 2.6, clamp=True), (1.0, 1.0, 1.0, 1.0), (0.38, 0.08, 0.001, 1.0)), tr_abs.inputs["Color"])
    mx, mx_bf = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr_abs.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr_clr.outputs["BSDF"], mx_bf.inputs[2])
    _shadow_bypass(nt, out, mx_bf.outputs["Shader"]); return mat

def _make_flame_plume(name: str, cx: float, rx: float, ry: float, rz: float, ay: float, az: float, turb: float, ph: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, uy), max(0.0, 0.5 * (ux + 1.0))
        tr = 1.0 + turb * (0.48 * math.sin(3.0 * ang + 3.4 * ux + ph) + 0.32 * math.cos(5.0 * ang - 4.8 * ux + 1.7 * ph) + 0.20 * math.sin(7.0 * ang + 6.0 * ux - ph))
        tl = 1.0 + turb * 0.45 * (0.55 * math.sin(2.5 * ang + 2.2 * ux + ph) + 0.35 * math.cos(4.0 * ang - 3.6 * ux))
        env = 0.42 + 0.66 * math.sin(math.pi * (u01 ** 0.62)) - 0.28 * (u01 ** 1.8)
        v.co = Vector((cx + rx * ux * tl, ay * (u01 ** 1.4) + ry * uy * env * tr, az * (u01 ** 1.3) + rz * uz * env * tr))
    for f in bm.faces: f.smooth = True
    return _finish_fx(name, bm, mat, col, parent, blur=False)

def build_muzzle_vfx(col: Any, local_root: Any, muzzle_world: tuple[float, float, float], fps: int, tf: int) -> dict[str, Any]:
    """Build multi-shell feathered amber-gold AgX muzzle fireball, point flash & molten sparks for Shot 1 & Shot 2."""
    muz_root = bpy.data.objects.new("Hero_V21_MuzzleFXRoot", None); muz_root.empty_display_type, muz_root.empty_display_size, muz_root.parent = "PLAIN_AXES", 0.015, local_root
    muz_root.location, muz_root.hide_render, muz_root.hide_viewport = Vector(muzzle_world), True, True; col.objects.link(muz_root)
    m_core = _make_agx_fire_mat("Mat_V21_MuzzleCore", muz_root, 7.0, 13.5, 0.38, 0.92, 26.0, (1.0, 0.22, 0.002, 1.0), (1.0, 0.62, 0.020, 1.0), 1.65)
    m_out = _make_agx_fire_mat("Mat_V21_MuzzleOuter", muz_root, 3.2, 6.8, 0.40, 0.86, 34.0, (0.95, 0.08, 0.0002, 1.0), (1.0, 0.34, 0.004, 1.0), 1.95)
    flashes = [_make_flame_plume("Hero_V21_MuzzleFlashCore", 0.054, 0.048, 0.028, 0.028, 0.0008, 0.0010, 0.22, 0.4, m_core, col, muz_root),
               _make_flame_plume("Hero_V21_MuzzleFlashJet", 0.114, 0.102, 0.044, 0.044, -0.0020, 0.0026, 0.28, 2.1, m_out, col, muz_root),
               _make_flame_plume("Hero_V21_MuzzleFlashSideFlare", 0.042, 0.034, 0.038, 0.034, 0.0045, 0.0038, 0.30, 4.3, m_out, col, muz_root)]
    for idx, fl in enumerate(flashes):
        for sf, seq in ((2, ((0, 0.78), (1, 1.00), (2, 0.84), (3, 0.58), (4, 0.32))), (610, ((0, 0.80), (1, 1.00), (2, 0.88), (3, 0.68), (4, 0.46), (5, 0.28)))):
            for off, sc in seq: s = sc * (1.0 + 0.03 * idx); _kf(fl, sf + off, scale=Vector((s, s * 0.96, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(fl, "CONSTANT", frames=[6, 609]); SA.keyframe_visibility(fl, list(FLASH_VIS_WINDOWS), total_frames=tf)
    ld = bpy.data.lights.new("Light_V21_MuzzleFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.36, 0.02), 0.08, 0.0
    m_light = bpy.data.objects.new("Light_V21_MuzzleFlash", ld); m_light.parent, m_light.location = local_root, Vector((float(C.X_MUZZLE) + 0.085, -0.060, 0.005))
    m_light.visible_glossy = False; col.objects.link(m_light)
    for fr, en in ((1, 0.0), (2, 26.0), (3, 26.0), (4, 12.0), (5, 5.0), (6, 0.0), (609, 0.0), (610, 26.0), (611, 26.0), (612, 12.0), (613, 5.0), (614, 0.0), (tf, 0.0)): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(m_light, list(LIGHT_VIS_WINDOWS), total_frames=tf); sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz, em_str) in enumerate(_SPARK_SPECS):
        mat = bpy.data.materials.new(f"Mat_V21_MuzzleSpark_{k:02d}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, tc, sep = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = em_str * 0.65; nt.links.new(_mix_rgba(nt, sep.outputs["X"], (1.0, 0.18, 0.001, 1.0), (1.0, 0.48, 0.006, 1.0)), em.inputs["Color"])
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(_math(nt, "POWER", _math(nt, "MAXIMUM", sep.outputs["X"], 1e-4), 1.25, clamp=True), mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _shadow_bypass(nt, out, mx.outputs["Shader"])
        rs, bm, segs = 0.0011, bmesh.new(), 12; uv_l = bm.loops.layers.uv.verify()
        prof = ((-0.50, 0.05 * rs), (-0.15, 0.34 * rs), (0.22, 0.88 * rs), (0.42, rs), (0.50, 0.09 * rs))
        rings = [[bm.verts.new((ux * ln, rr * math.cos(2.0 * math.pi * s / segs), rr * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)] for ux, rr in prof]
        for i in range(len(rings) - 1):
            u0, u1 = prof[i][0] + 0.5, prof[i + 1][0] + 0.5
            for s in range(segs):
                f = bm.faces.new((rings[i][s], rings[i][(s + 1) % segs], rings[i + 1][(s + 1) % segs], rings[i + 1][s])); f.smooth = True
                for lp, uv in zip(f.loops, ((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0))): lp[uv_l].uv = uv
        sp = _finish_fx(f"Hero_V21_MuzzleSpark_{k:02d}", bm, mat, col, muz_root, blur=True); tc.object = sp
        vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("X", "Z").to_euler("XYZ")
        for sf in (2, 610):
            for off, sx, sr in ((0, 0.65, 0.90), (1, 1.00, 1.05), (3, 0.95, 0.80), (5, 0.50, 0.40)):
                _kf(sp, sf + off, location=(p1 + vel * ((off - 1) / float(fps)) if off >= 1 else p1 * 0.45), scale=Vector((sx, sr, sr)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[7, 609]); SA.keyframe_visibility(sp, list(SPARK_VIS_WINDOWS), total_frames=tf); sparks.append(sp)
    return {"muzzle_root": muz_root, "muzzle_flashes": flashes, "muzzle_light": m_light, "sparks": sparks}
