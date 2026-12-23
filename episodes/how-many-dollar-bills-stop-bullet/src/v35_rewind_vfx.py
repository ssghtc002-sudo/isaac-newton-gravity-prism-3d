"""v35_rewind_vfx.py — V35 Head Entry/Exit Air-Shock, Dynamic Chase-Rewind VFX, Time-Ripples & Stack Ring (<= 285 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402


def _load_contract() -> tuple[int, float, float, tuple[float, float, float], Any]:
    try:
        import v35_contract as C  # type: ignore[import-not-found]
        fh = tuple(float(v) for v in getattr(C, "CHAR_FOREHEAD_WORLD", (0.3420, 0.0, 0.0)))
        return (int(getattr(C, "TOTAL_FRAMES", 1188)), float(getattr(C, "STACK_X0", 0.160)),
                float(getattr(C, "SINGLE_BILL_X", 0.020)), (fh[0], fh[1], fh[2]),
                getattr(C, "bullet_x", None) or getattr(C, "v35_bullet_x", None))
    except Exception:
        return 1188, 0.160, 0.020, (0.3420, 0.0, 0.0), None


def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): nd.inputs[i].default_value = float(v)
        else: nt.links.new(v, nd.inputs[i])
    return nd.outputs["Value"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any) -> Any:
    """Blender 5.3 safe ShaderNodeMix (FLOAT: [2],[3]->[0]; RGBA: [6],[7]->[2])."""
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dtype, True
    if isinstance(fac, (int, float)): nd.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, nd.inputs[0])
    idxs, out_i = ((2, 3), 0) if dtype == "FLOAT" else ((6, 7), 2)
    for i, v in zip(idxs, (a, b)):
        if isinstance(v, (int, float, tuple)): nd.inputs[i].default_value = v
        else: nt.links.new(v, nd.inputs[i])
    return nd.outputs[out_i]


def _shadow_bypass(nt: Any, out: Any, surf: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _abs_ni(nt: Any) -> Any:
    geo, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
    return _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)


def _kf_val(node: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys:
        node.outputs[0].default_value = float(v); node.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER")


def _new_mat_local(name: str, local_root: Any) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = local_root
    return mat, nt, out, tc


def _grazing_ring_mat(
    name: str, local_root: Any, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float],
    strength: float, max_alpha: float, fade_keys: list[tuple[int, float]], n_scale: float = 16.0, p_exp: float = 3.0,
    core_feather: bool = False,
) -> bpy.types.Material:
    mat, nt, out, tc = _new_mat_local(name, local_root)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = n_scale, 3.0, 0.55
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    ang = _abs_ni(nt) if core_feather else _math(nt, "SUBTRACT", 1.0, _abs_ni(nt), clamp=True)
    rim = _math(nt, "POWER", _math(nt, "MAXIMUM", ang, 1e-5), p_exp, clamp=True)
    fade = nt.nodes.new("ShaderNodeValue"); _kf_val(fade, fade_keys, nt)
    n_mod = _mix(nt, "FLOAT", ns.outputs["Fac"], 0.68 if core_feather else 0.45, 1.0)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rim, n_mod, True),
                  _math(nt, "MULTIPLY", fade.outputs[0], max_alpha, True), True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(strength)
    nt.links.new(_mix(nt, "RGBA", rim if core_feather else ns.outputs["Fac"], col_a, col_b), em.inputs["Color"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"]); return mat


def _air_puff_mat(name: str, local_root: Any, max_alpha: float, fade_keys: list[tuple[int, float]]) -> bpy.types.Material:
    """Feathered white-cyan air mist puff: |N·I|^2.4 * domain-warped noise (ZERO blood/hard rims)."""
    mat, nt, out, tc = _new_mat_local(name, local_root)
    ns_w = nt.nodes.new("ShaderNodeTexNoise"); ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value = 9.0, 2.5
    nt.links.new(tc.outputs["Object"], ns_w.inputs["Vector"])
    sc_w, warp = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    sc_w.operation, warp.operation, sc_w.inputs["Scale"].default_value = "SCALE", "ADD", 0.045
    nt.links.new(ns_w.outputs["Color"], sc_w.inputs[0]); nt.links.new(tc.outputs["Object"], warp.inputs[0]); nt.links.new(sc_w.outputs["Vector"], warp.inputs[1])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 18.0, 4.0, 0.62
    nt.links.new(warp.outputs["Vector"], ns.inputs["Vector"])
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-5), 2.4, clamp=True)
    fade = nt.nodes.new("ShaderNodeValue"); _kf_val(fade, fade_keys, nt)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, _mix(nt, "FLOAT", ns.outputs["Fac"], 0.15, 1.0), True),
                  _math(nt, "MULTIPLY", fade.outputs[0], max_alpha, True), True)
    diff, em = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeEmission")
    nt.links.new(_mix(nt, "RGBA", ns.outputs["Fac"], (0.62, 0.90, 1.0, 1.0), (0.92, 0.98, 1.0, 1.0)), diff.inputs["Color"])
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.72, 0.93, 1.0, 1.0), 1.25
    mx_sh = nt.nodes.new("ShaderNodeMixShader"); mx_sh.inputs["Fac"].default_value = 0.55
    nt.links.new(diff.outputs["BSDF"], mx_sh.inputs[1]); nt.links.new(em.outputs["Emission"], mx_sh.inputs[2])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(mx_sh.outputs["Shader"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"]); return mat


def _ribbon_mat(
    name: str, local_root: Any, col_head: tuple[float, float, float, float], col_tail: tuple[float, float, float, float],
    strength: float, max_alpha: float, fade_keys: list[tuple[int, float]], edge_pow: float = 0.72,
) -> bpy.types.Material:
    mat, nt, out, tc = _new_mat_local(name, local_root)
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 14.0, 2.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    mr_u = nt.nodes.new("ShaderNodeMapRange"); mr_u.interpolation_type, mr_u.clamp = "SMOOTHSTEP", True
    mr_u.inputs["From Min"].default_value, mr_u.inputs["From Max"].default_value = 0.0, 1.0
    mr_u.inputs["To Min"].default_value, mr_u.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(sep_uv.outputs["X"], mr_u.inputs["Value"])
    edge_v = _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep_uv.outputs["Y"], 0.5)), 2.0), True)
    uv_m = _math(nt, "MULTIPLY", mr_u.outputs["Result"], _math(nt, "POWER", _math(nt, "MAXIMUM", edge_v, 1e-5), edge_pow, True), True)
    fade = nt.nodes.new("ShaderNodeValue"); _kf_val(fade, fade_keys, nt)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", uv_m, _mix(nt, "FLOAT", ns.outputs["Fac"], 0.72, 1.0), True),
                  _math(nt, "MULTIPLY", fade.outputs[0], max_alpha, True), True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(strength)
    nt.links.new(_mix(nt, "RGBA", sep_uv.outputs["X"], col_head, col_tail), em.inputs["Color"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"]); return mat


def _finish(name: str, bm: bmesh.types.BMesh, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}"); me.materials.append(mat)  # append BEFORE bm.to_mesh (Blender 5.3)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.location = parent, Vector(loc)
    for attr in ("visible_shadow", "visible_diffuse", "visible_volume_scatter"):
        if hasattr(obj, attr): setattr(obj, attr, False)
    col.objects.link(obj); return obj


def _make_torus_yz(name: str, r_maj: float, r_min: float, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float]) -> bpy.types.Object:
    """Thin torus in local XY rotated (0, pi/2, 0) so ring lies strictly in world Y-Z plane (ZERO vertical cylinder)."""
    bm, nu, nv = bmesh.new(), 64, 20
    rings = [[bm.verts.new(((r_maj + r_min * math.cos(2.0 * math.pi * j / nv)) * math.cos(2.0 * math.pi * i / nu),
                            (r_maj + r_min * math.cos(2.0 * math.pi * j / nv)) * math.sin(2.0 * math.pi * i / nu),
                            r_min * math.sin(2.0 * math.pi * j / nv)))
              for j in range(nv)] for i in range(nu)]
    for i in range(nu):
        i1 = (i + 1) % nu
        for j in range(nv):
            j1 = (j + 1) % nv
            f = bm.faces.new((rings[i][j], rings[i1][j], rings[i1][j1], rings[i][j1])); f.smooth = True
    obj = _finish(name, bm, mat, col, parent, loc)
    obj.rotation_euler = Euler((0.0, math.pi * 0.5, 0.0), "XYZ"); return obj


def _make_puff(name: str, rx: float, ry: float, rz: float, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float]) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1.0)
    for v in bm.verts:
        w = 1.0 + 0.11 * math.sin(3.7 * v.co.x + 2.3 * v.co.y) * math.cos(4.1 * v.co.z)
        tp = 0.88 + 0.12 * v.co.x; v.co = Vector((v.co.x * rx * w, v.co.y * ry * w * tp, v.co.z * rz * w * tp))
    for f in bm.faces: f.smooth = True
    return _finish(name, bm, mat, col, parent, loc)


def _make_ribbon(name: str, length: float, width: float, rad: float, ang0: float, twist: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap"); n_s = 28; rows = []
    for i in range(n_s + 1):
        u = i / float(n_s); ang = ang0 + twist * u; rr = rad * (1.0 + 0.42 * u)
        hw = 0.5 * width * (1.0 - 0.88 * (u ** 1.15)); cy, cz = rr * math.cos(ang), rr * math.sin(ang)
        rows.append((bm.verts.new((u * length, cy - hw * math.sin(ang), cz + hw * math.cos(ang))),
                     bm.verts.new((u * length, cy + hw * math.sin(ang), cz - hw * math.cos(ang))), u))
    for i in range(n_s):
        a0, a1, u0 = rows[i]; b0, b1, u1 = rows[i + 1]; f = bm.faces.new((a0, b0, b1, a1)); f.smooth = True
        for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))): lp[uv_l].uv = uv
    return _finish(name, bm, mat, col, parent)


def _make_chevron(name: str, rad: float, x_off: float, span_deg: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    """Crisp bold curved diegetic '<<' rewind chevron pair orbiting the bullet -X travel axis."""
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap"); n_s, hs, hw = 24, math.radians(span_deg * 0.5), 0.0052
    for ch_off in (0.0, 0.024):
        rows = [(bm.verts.new((x_off + ch_off + 0.017 * abs(2.0 * (u := i / float(n_s)) - 1.0) - hw, rad * math.cos(-hs + 2.0 * hs * u), rad * math.sin(-hs + 2.0 * hs * u))),
                 bm.verts.new((x_off + ch_off + 0.017 * abs(2.0 * u - 1.0) + hw, rad * math.cos(-hs + 2.0 * hs * u), rad * math.sin(-hs + 2.0 * hs * u))), u)
                for i in range(n_s + 1)]
        for i in range(n_s):
            a0, a1, u0 = rows[i]; b0, b1, u1 = rows[i + 1]; f = bm.faces.new((a0, b0, b1, a1)); f.smooth = True
            for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))): lp[uv_l].uv = uv
    return _finish(name, bm, mat, col, parent)


def _kf_tr(obj: Any, fr: int, loc: Any = None, rot: Any = None, sc: Any = None) -> None:
    for a, v in (("location", loc), ("rotation_euler", rot), ("scale", sc)):
        if v is not None: setattr(obj, a, v); obj.keyframe_insert(a, frame=fr)


def _animate_yz_ring(obj: Any, lx: float, dx: float, r0: float, r1: float, f0: int, f1: int, tf: int) -> None:
    span = max(1.0, float(f1 - f0))
    for fr in sorted({f0, min(f1, f0 + int(span * 0.28)), min(f1, f0 + int(span * 0.68)), f1}):
        u = max(0.0, min(1.0, (fr - f0) / span)); r = r0 + (r1 - r0) * (1.0 - (1.0 - u) ** 2.2)
        _kf_tr(obj, fr, loc=Vector((lx + dx * u, 0.0, 0.0)), rot=Euler((0.0, math.pi * 0.5, 0.0), "XYZ"), sc=Vector((r, r, r * 0.50)))
    SA.set_fcurve_interp(obj, "BEZIER"); SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)


def _animate_implode_ring(obj: Any, pos: tuple[float, float, float], r0: float, r1: float, f0: int, f1: int, tf: int) -> None:
    """Contract Y-Z time-heal ring INWARD cleanly onto forehead hole closure (isotropic tube cross-section)."""
    span = max(1.0, float(f1 - f0))
    for fr in sorted({f0, min(f1, f0 + int(span * 0.25)), min(f1, f0 + int(span * 0.62)), f1}):
        u = max(0.0, min(1.0, (fr - f0) / span)); r = r0 + (r1 - r0) * (u ** 1.05)
        _kf_tr(obj, fr, loc=Vector(pos), rot=Euler((0.0, math.pi * 0.5, 0.0), "XYZ"), sc=Vector((r, r, r)))
    SA.set_fcurve_interp(obj, "BEZIER"); SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)


def build_v35_rewind_vfx(
    scene: Any, col: Any, mats: dict[str, Any], local_root: Any, forehead_world_x: float | None = None,
) -> dict[str, Any]:
    """Build V37 Head Air-Shock, Boosted Electric-Cyan/Ice-White Rewind VFX, Imploding Forehead Heal Rings & Stack Ring."""
    _ = (scene, mats); tf, stack_x0, bill_x, fh_world, bx_fn = _load_contract()
    fh_skin_x = float(forehead_world_x) if forehead_world_x is not None else (fh_world[0] - 0.0095)
    vfx_root = bpy.data.objects.new("VFX_V35_RewindRoot", None)
    vfx_root.parent, vfx_root.hide_render, vfx_root.hide_viewport = local_root, True, True; col.objects.link(vfx_root)
    # 1. Head Entry (X=0.336, f=148..178) & Skull Exit (X=0.514 & 0.546, f=166..214) Y-Z Air-Shock Rings (max_z <= 0.044m)
    m_ent = _grazing_ring_mat("Mat_V35_HeadEntryRing", local_root, (0.74, 0.93, 1.0, 1.0), (1.0, 0.99, 1.0, 1.0),
                              2.6, 0.22, [(147, 0.0), (151, 1.0), (168, 0.65), (178, 0.0)], p_exp=3.0)
    ent_ring = _make_torus_yz("VFX_V35_HeadEntryRing", 1.0, 0.050, m_ent, col, vfx_root, (0.336, 0.0, 0.0))
    _animate_yz_ring(ent_ring, 0.336, 0.008, 0.014, 0.036, 148, 178, tf)
    m_ext = _grazing_ring_mat("Mat_V35_HeadExitRing", local_root, (0.68, 0.90, 1.0, 1.0), (1.0, 0.98, 1.0, 1.0),
                              2.6, 0.22, [(165, 0.0), (170, 1.0), (188, 0.50), (197, 0.0)], p_exp=3.0)
    shock_rings = [ent_ring]
    for idx, (lx, f0) in enumerate(((0.514, 166), (0.546, 170))):
        sr = _make_torus_yz(f"VFX_V35_HeadExitRing_{idx}", 1.0, 0.050, m_ext, col, vfx_root, (lx, 0.0, 0.0))
        _animate_yz_ring(sr, lx, 0.012, 0.018, 0.040, f0, 197, tf); shock_rings.append(sr)  # Strictly hidden f=198..214
    # 2. Feathered white-cyan air-mist puffs strictly behind skull exit (X=0.515..0.575, R=0.014..0.025m, alpha <= 0.16)
    m_puff = _air_puff_mat("Mat_V35_HeadAirPuff", local_root, 0.15, [(165, 0.0), (171, 1.0), (200, 0.65), (214, 0.0)])
    puffs = []
    for idx, (lx, dx, s0, s1, f0) in enumerate(((0.532, 0.016, 0.014, 0.024, 166), (0.544, 0.010, 0.014, 0.020, 170))):
        pf = _make_puff(f"VFX_V35_HeadAirPuff_{idx}", 0.92, 0.86, 0.86, m_puff, col, vfx_root, (lx, 0.0, 0.0))
        for fr in (f0, f0 + 14, 198, 214):
            u = max(0.0, min(1.0, (fr - f0) / max(1.0, 214.0 - f0))); s = s0 + (s1 - s0) * (1.0 - (1.0 - u) ** 2.0)
            _kf_tr(pf, fr, loc=Vector((lx + dx * u, 0.0, 0.0)), sc=Vector((s, s, s)))
        SA.set_fcurve_interp(pf, "BEZIER"); SA.keyframe_visibility(pf, [(f0, 214)], total_frames=tf); puffs.append(pf)
    # 3. Dynamic Chase-Rewind VFX (f=212..342): 8 boosted electric-cyan & ice-white speed ribbons + crisp << chevrons
    rew_root = bpy.data.objects.new("VFX_V35_RewindTrack", None)
    rew_root.parent, rew_root.hide_render, rew_root.hide_viewport = vfx_root, True, True; col.objects.link(rew_root)
    for fr in sorted({*range(212, 343, 3), 244, 268, 342}):
        u = (fr - 212.0) / 130.0
        bx = float(bx_fn(float(fr))) if callable(bx_fn) else (0.58 - 1.106 * (u * u * (3.0 - 2.0 * u)))
        _kf_tr(rew_root, fr, loc=Vector((bx, 0.0, 0.0)))
    SA.set_fcurve_interp(rew_root, "BEZIER")
    m_cyan = _ribbon_mat("Mat_V35_RewindCyan", local_root, (0.38, 0.95, 1.0, 1.0), (0.05, 0.52, 1.0, 1.0),
                         4.2, 0.66, [(211, 0.0), (217, 1.0), (330, 1.0), (342, 0.0)], edge_pow=0.56)
    m_ice = _ribbon_mat("Mat_V35_RewindIceWhite", local_root, (0.95, 0.99, 1.0, 1.0), (0.48, 0.90, 1.0, 1.0),
                        4.2, 0.62, [(211, 0.0), (217, 1.0), (330, 1.0), (342, 0.0)], edge_pow=0.54)
    ribbons = []
    for k in range(8):
        ice = k in (1, 4, 6)
        rb = _make_ribbon(f"VFX_V35_RewindRibbon_{k}", 0.175 + 0.036 * (k % 3), 0.0072 if ice else 0.0062,
                          0.0095 + 0.0042 * (k % 3), 2.0 * math.pi * k / 8.0, 1.55 if k % 2 == 0 else -1.35,
                          m_ice if ice else m_cyan, col, rew_root)
        _kf_tr(rb, 212, rot=Euler((0.0, 0.0, 0.0), "XYZ"))
        _kf_tr(rb, 342, rot=Euler((-2.6 * math.pi if k % 2 == 0 else 2.2 * math.pi, 0.0, 0.0), "XYZ"))
        SA.set_fcurve_interp(rb, "LINEAR"); SA.keyframe_visibility(rb, [(212, 342)], total_frames=tf); ribbons.append(rb)
    m_chev = _ribbon_mat("Mat_V35_RewindChevron", local_root, (0.94, 0.99, 1.0, 1.0), (0.26, 0.88, 1.0, 1.0),
                         3.8, 0.82, [(217, 0.0), (222, 1.0), (328, 1.0), (336, 0.0)], edge_pow=0.35)
    chevrons = []
    for idx, (rad, x_off, a0) in enumerate(((0.032, 0.018, 0.0), (0.044, 0.040, math.pi))):
        ch = _make_chevron(f"VFX_V35_RewindChevron_{idx}", rad, x_off, 104.0, m_chev, col, rew_root)
        for fr, u in ((218, 0.0), (226, 0.07), (328, 0.93), (336, 1.0)):
            s = max(0.30, min(1.0, u * 12.0, (1.0 - u) * 12.0))
            _kf_tr(ch, fr, rot=Euler((a0 - 1.5 * math.pi * u, 0.0, 0.0), "XYZ"), sc=Vector((1.0, s, s)))
        SA.set_fcurve_interp(ch, "BEZIER"); SA.keyframe_visibility(ch, [(218, 336)], total_frames=tf); chevrons.append(ch)
    # 4. Two luminous imploding cyan/ice-white time-heal rings proud (-6mm & -13mm) of actual forehead skin (f=236..249)
    heal_rings = []
    heal_specs = ((-0.006, 0.036, 0.007, 0.086, 7.5, 0.78), (-0.013, 0.044, 0.010, 0.074, 9.0, 0.85))
    for idx, (dx_off, r0, r1, r_min, em_s, max_a) in enumerate(heal_specs):
        m_hr = _grazing_ring_mat(f"Mat_V37_ForeheadHealRing_{idx}", local_root, (0.22, 0.94, 1.0, 1.0), (0.95, 0.99, 1.0, 1.0),
                                 em_s, max_a, [(235, 0.0), (238, 0.95), (244, 1.0), (247, 0.70), (249, 0.0)],
                                 n_scale=22.0, p_exp=1.55, core_feather=True)
        pos_h = (fh_skin_x + dx_off, fh_world[1], fh_world[2])
        hr = _make_torus_yz(f"VFX_V37_ForeheadHealRing_{idx}", 1.0, r_min, m_hr, col, vfx_root, pos_h)
        _animate_implode_ring(hr, pos_h, r0, r1, 236, 249, tf); heal_rings.append(hr)
    # 5. Expanding reverse time-ripple rings proud of actual forehead skin at f=244 & single bill at f=268
    time_ripples = []
    for tag, lx, f_pk, r1 in (("Head", fh_skin_x - 0.002, 244, 0.038), ("Bill", bill_x, 268, 0.040)):
        f0, f1 = f_pk - 8, f_pk + 12
        m_tr = _grazing_ring_mat(f"Mat_V35_TimeRipple_{tag}", local_root, (0.48, 0.95, 1.0, 1.0), (0.92, 0.98, 1.0, 1.0),
                                 3.2, 0.26, [(f0 - 1, 0.0), (f_pk, 1.0), (f_pk + 6, 0.55), (f1, 0.0)], n_scale=20.0, p_exp=2.6)
        tr_ring = _make_torus_yz(f"VFX_V35_TimeRipple_{tag}", 1.0, 0.052, m_tr, col, vfx_root, (lx, 0.0, 0.0))
        _animate_yz_ring(tr_ring, lx, -0.006, 0.012, r1, f0, f1, tf); time_ripples.append(tr_ring)
    # 6. Shot 2 Stack Impact Micro-Ring (f=636..652) at STACK_X0 - 0.002
    m_imp = _grazing_ring_mat("Mat_V35_StackImpactRing", local_root, (1.0, 0.78, 0.36, 1.0), (0.76, 0.94, 1.0, 1.0),
                              3.2, 0.32, [(635, 0.0), (638, 1.0), (646, 0.50), (652, 0.0)], n_scale=24.0, p_exp=2.8)
    imp_ring = _make_torus_yz("VFX_V35_StackImpactRing", 1.0, 0.058, m_imp, col, vfx_root, (stack_x0 - 0.002, 0.0, 0.0))
    _animate_yz_ring(imp_ring, stack_x0 - 0.002, 0.0, 0.009, 0.046, 636, 652, tf)
    return {"root": vfx_root, "shock_rings": shock_rings, "air_puffs": puffs, "rewind_track": rew_root,
            "ribbons": ribbons, "chevrons": chevrons, "heal_rings": heal_rings, "time_ripples": time_ripples, "impact_ring": imp_ring}
