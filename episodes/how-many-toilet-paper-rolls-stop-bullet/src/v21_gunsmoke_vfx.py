"""v21_gunsmoke_vfx.py — S3-11 V21 Rising Curling Charcoal-Slate Tunnel Gunsmoke from Roll #16 Cutaway (<= 120 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA, v21_tp_contract as C  # noqa: E402

def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mix_rgba(nt: Any, fac: Any, a: tuple[float, ...], b: tuple[float, ...]) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", "MIX", True
    nt.links.new(fac, nd.inputs[0]); nd.inputs[6].default_value, nd.inputs[7].default_value = a, b; return nd.outputs[2]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"]); return mr.outputs["Result"]
def _warped_noise(nt: Any, vec_out: Any, w_sc: float, w_amp: float, m_sc: float, det: float = 5.5) -> Any:
    nw, ns = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = w_sc, 3.0; nt.links.new(vec_out, nw.inputs["Vector"])
    sc, add = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"); sc.operation, add.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", w_amp
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec_out, add.inputs[0]); nt.links.new(sc.outputs["Vector"], add.inputs[1])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = m_sc, det, 0.62
    nt.links.new(add.outputs["Vector"], ns.inputs["Vector"]); return ns.outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    geo, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1]); return _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)
def _shadow_bypass(nt: Any, out: Any, surf: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _kf_tr(obj: Any, fr: int, loc: Any = None, rot: Any = None, sc: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", sc)):
        if val is not None: setattr(obj, attr, val); obj.keyframe_insert(attr, frame=int(fr))

def build_tunnel_smoke(col: Any, local_root: Any, tf: int) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Visible rising curling charcoal-slate gunsmoke emerging from Roll #16 open cutaway cavity (f=1050..1104)."""
    smoke_root = bpy.data.objects.new("VFX_V21_TunnelSmokeRoot", None)
    smoke_root.empty_display_type, smoke_root.empty_display_size, smoke_root.parent = "PLAIN_AXES", 0.015, local_root
    smoke_root.location, smoke_root.hide_render, smoke_root.hide_viewport = Vector((0.274, -0.005, 0.004)), True, True
    col.objects.link(smoke_root)
    for fr in (1050, 1058, 1062, 1066, 1082, 1098, 1104):
        _kf_tr(smoke_root, fr, loc=Vector((0.274 + C.stack_kick_x(float(fr)), -0.005, 0.004)))
    SA.set_fcurve_interp(smoke_root, "BEZIER", handle_type="AUTO_CLAMPED")

    def _smoke_mat(nm: str, max_a: float, core_p: float, warp_amp: float, c0: tuple[float, ...], c1: tuple[float, ...]) -> bpy.types.Material:
        mat = bpy.data.materials.new(nm); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = smoke_root
        mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        for fr, z_off in ((1050, 0.0), (1062, -0.032), (1082, -0.088), (1095, -0.128), (1104, -0.155)):
            mp.inputs["Location"].default_value = (0.0, 0.0, z_off); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
        wisp_n = _mr(nt, _warped_noise(nt, mp.outputs["Vector"], 14.0, warp_amp, 26.0, 5.5), 0.30, 0.64, 0.12, 1.0)
        core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), core_p, True)
        sep_uv, geo = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
        u_env = _math(nt, "MULTIPLY", _mr(nt, sep_uv.outputs["X"], 0.0, 0.10, 0.0, 1.0), _mr(nt, sep_uv.outputs["X"], 0.62, 1.0, 1.0, 0.0), True)
        fade = nt.nodes.new("ShaderNodeValue")
        for fr, v in ((1049, 0.0), (1054, 0.72), (1062, 1.00), (1085, 0.98), (1095, 0.92), (1104, 0.25), (1105, 0.0)):
            fade.outputs[0].default_value = float(v); fade.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, wisp_n, True), u_env, True), _math(nt, "MULTIPLY", fade.outputs[0], max_a, True), True)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Roughness"].default_value = 0.92
        nt.links.new(_mix_rgba(nt, wisp_n, c0, c1), bsdf.inputs["Base Color"])
        if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.01
        if "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (0.0, 0.0, 0.0, 1.0), 0.0
        tr, mx, mx_bf = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
        nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2])
        _shadow_bypass(nt, out, mx_bf.outputs["Shader"]); return mat

    m_plume = _smoke_mat("Mat_V21_TunnelSmoke", 0.72, 1.45, 0.052, (0.035, 0.040, 0.048, 1.0), (0.14, 0.15, 0.17, 1.0))
    m_veil = _smoke_mat("Mat_V21_TunnelSmokeVeil", 0.36, 1.85, 0.058, (0.11, 0.13, 0.16, 1.0), (0.26, 0.28, 0.32, 1.0))
    bm, nu, nv = bmesh.new(), 44, 28; uv_l = bm.loops.layers.uv.verify()
    for mid, h_tot, r_b, r_e, dx, ax, ay, ph in ((0, 0.135, 0.007, 0.030, -0.028, 0.011, 0.006, 0.30), (1, 0.155, 0.012, 0.048, -0.032, 0.013, 0.007, 0.15)):
        rings = [[bm.verts.new((cx + r_u * lb * math.cos(a), cy + r_u * lb * math.sin(a), h_tot * u)) for iv in range(nv) for a in (-2.0 * math.pi * iv / nv,)
                  for lb in (1.0 + 0.24 * math.sin(3.0 * a + 4.8 * u + ph) + 0.14 * math.cos(5.0 * a - 3.6 * u + 1.1),)]
                 for iu in range(nu + 1) for u in (iu / float(nu),) for cx in (dx * (u ** 1.15) + ax * math.sin(4.2 * u + ph) * (u ** 0.76),)
                 for cy in (ay * math.cos(3.6 * u + ph + 0.2) * (u ** 0.80),) for r_u in (r_b + r_e * (u ** 0.74),)]
        for i in range(nu):
            u0, u1 = i / float(nu), (i + 1) / float(nu)
            for j in range(nv):
                j1 = (j + 1) % nv; f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1])); f.smooth, f.material_index = True, mid
                v0, v1 = j / float(nv), (j + 1) / float(nv)
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_l].uv = uv
    me = bpy.data.meshes.new("Mesh_VFX_V21_TunnelSmoke")
    for m in (m_plume, m_veil): me.materials.append(m)  # Append BEFORE bm.to_mesh() (Blender 5.3)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    smoke_obj = bpy.data.objects.new("VFX_V21_TunnelSmoke", me); smoke_obj.parent = smoke_root
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        if hasattr(smoke_obj, attr): setattr(smoke_obj, attr, False)
    if hasattr(smoke_obj, "cycles") and hasattr(smoke_obj.cycles, "use_motion_blur"): smoke_obj.cycles.use_motion_blur = False
    col.objects.link(smoke_obj)
    for fr, sc, dz, rz in ((1050, (0.48, 0.48, 0.36), 0.0, 0.0), (1062, (0.82, 0.82, 0.72), 0.0014, 0.06), (1080, (1.04, 1.04, 1.02), 0.0028, 0.16), (1095, (1.18, 1.18, 1.22), 0.0042, 0.28), (1104, (1.26, 1.26, 1.30), 0.0052, 0.36)):
        _kf_tr(smoke_obj, fr, loc=Vector((0.0, 0.0, dz)), sc=Vector(sc), rot=Euler((0.0, 0.0, rz), "XYZ"))
    SA.set_fcurve_interp(smoke_obj, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(smoke_obj, [(1050, 1104)], total_frames=tf)
    return smoke_root, smoke_obj
