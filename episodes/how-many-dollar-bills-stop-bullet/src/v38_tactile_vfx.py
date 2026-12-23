"""v38_tactile_vfx.py — V38 Tactile VFX: Ejected Brass + 8 Muzzle Sparks, Tunnel Gunpowder Smoke & Head Exit Vortex (<= 340 lines)."""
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
import v27_contract as C27  # noqa: E402
import v35_contract as C  # noqa: E402

# 8 forward-outward muzzle spark needles: (len, x1, y1, z1, vx, vy, vz, em_strength); ALL tips MAX NDC X <= +0.85 on f=3 & f=473
_SPARK_SPECS: tuple[tuple[float, float, float, float, float, float, float, float], ...] = (
    (0.0115, 0.009, 0.002, 0.014, 0.46, 0.08, 0.34, 9.5), (0.0125, 0.014, -0.004, 0.022, 0.42, -0.12, 0.46, 8.2),
    (0.0105, 0.018, 0.006, 0.008, 0.36, 0.16, 0.18, 10.0), (0.0130, 0.021, -0.003, -0.007, 0.34, -0.10, -0.16, 8.8),
    (0.0115, 0.016, 0.005, -0.019, 0.40, 0.14, -0.38, 7.6), (0.0120, 0.010, -0.006, -0.025, 0.44, -0.18, -0.48, 6.8),
    (0.0095, 0.024, 0.002, 0.017, 0.30, 0.06, 0.30, 9.2), (0.0100, 0.023, -0.005, -0.015, 0.32, -0.14, -0.28, 7.4),
)


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for attr, val in vals.items():
        setattr(obj, attr, val); obj.keyframe_insert(attr, frame=fr)


def _hide_legacy(obj: Any) -> None:
    if obj is None:
        return
    if getattr(obj, "animation_data", None) is not None:
        obj.animation_data_clear()
    obj.hide_render = obj.hide_viewport = True


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    if (old := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.parent, obj.location = "PLAIN_AXES", 0.015, parent, Vector(loc)
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _finish_mesh(
    name: str, bm: bmesh.types.BMesh, mats: list[Any], col: Any, parent: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = False, mb: bool = False,
) -> bpy.types.Object:
    if (old := bpy.data.objects.get(name)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats:
        if m is not None:
            me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh()
    bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.location, obj.visible_shadow = parent, Vector(loc), shadow
    if not shadow:
        for attr in ("visible_diffuse", "visible_volume_scatter"):
            if hasattr(obj, attr):
                setattr(obj, attr, False)
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"):
        obj.cycles.use_motion_blur = mb
    col.objects.link(obj)
    return obj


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


def _warped_noise(nt: Any, vec_out: Any, w_sc: float, w_amp: float, m_sc: float, det: float = 5.0) -> Any:
    nw, ns = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = w_sc, 3.0
    nt.links.new(vec_out, nw.inputs["Vector"])
    sc, add = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    sc.operation, add.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", w_amp
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec_out, add.inputs[0]); nt.links.new(sc.outputs["Vector"], add.inputs[1])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = m_sc, det, 0.62
    nt.links.new(add.outputs["Vector"], ns.inputs["Vector"])
    return ns.outputs["Fac"]


def _make_brass_mats(tc_nodes: list[Any]) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Local-space machined 9mm brass (Met 0.96, Rough 0.14), spent silver primer & charred hollow interior."""
    def _metal(name: str, c0: tuple[float, ...], c1: tuple[float, ...], met: float, rough: float, scale: float) -> bpy.types.Material:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord")
        mp, ns, bmp = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        mp.inputs["Scale"].default_value = (12.0, 2.0, 2.0)
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = scale, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.04, 0.00005
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        nt.links.new(_mix(nt, "RGBA", ns.outputs["Fac"], c0, c1), bsdf.inputs["Base Color"])
        nt.links.new(_mix(nt, "FLOAT", ns.outputs["Fac"], max(0.06, rough - 0.025), min(0.95, rough + 0.030)), bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value = met
        if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.45
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); tc_nodes.append(tc)
        return mat
    return (
        _metal("Mat_V38_EjectBrass", (0.86, 0.63, 0.18, 1.0), (0.98, 0.78, 0.28, 1.0), 0.96, 0.14, 180.0),
        _metal("Mat_V38_SpentPrimer", (0.58, 0.56, 0.52, 1.0), (0.72, 0.70, 0.66, 1.0), 0.92, 0.24, 220.0),
        _metal("Mat_V38_BrassHollowSoot", (0.018, 0.015, 0.012, 1.0), (0.042, 0.032, 0.020, 1.0), 0.22, 0.76, 260.0),
    )


def _build_eject_brass(col: Any, gun: dict[str, Any], local_root: Any) -> bpy.types.Object:
    """Upgrade #2a: Precision 48-seg 9mm spent brass casing kicking UP-RIGHT out of Gold TiN port (f=3..12 & 473..482)."""
    _hide_legacy(gun.get("casing"))
    tc_nodes: list[Any] = []
    m_brass, m_primer, m_soot = _make_brass_mats(tc_nodes)
    L, R, segs = 0.0222, 0.00578, 48
    prof = (
        (-0.50 * L, 0.0005, 1), (-0.50 * L, 0.36 * R, 1), (-0.49 * L, 0.42 * R, 1), (-0.50 * L, 0.45 * R, 0),
        (-0.50 * L, 0.96 * R, 0), (-0.48 * L, 1.00 * R, 0), (-0.42 * L, 1.00 * R, 0), (-0.40 * L, 0.84 * R, 0),
        (-0.34 * L, 0.84 * R, 0), (-0.31 * L, 0.99 * R, 0), (-0.26 * L, 0.99 * R, 0), (0.48 * L, 0.95 * R, 0),
        (0.50 * L, 0.92 * R, 0), (0.50 * L, 0.81 * R, 2), (0.46 * L, 0.79 * R, 2), (-0.24 * L, 0.76 * R, 2), (-0.25 * L, 0.0004, 2),
    )
    bm = bmesh.new()
    rings = [[bm.verts.new((xp, rp * math.cos(2.0 * math.pi * s / segs), rp * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)] for xp, rp, _ in prof]
    for i in range(len(rings) - 1):
        mi = prof[i][2]
        for s in range(segs):
            sn = (s + 1) % segs; f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.smooth, f.material_index = True, mi
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    casing = _finish_mesh("Hero_V38_EjectBrass", bm, [m_brass, m_primer, m_soot], col, local_root, shadow=True, mb=False)
    for tc in tc_nodes: tc.object = casing

    # Emerges ~19mm UP-RIGHT of Gold TiN port (-0.610, -0.002, 0.009) at f=3 & f=473 -> crisp spinning arc
    p0 = Vector((-0.5990, -0.0080, 0.0250))
    for si, f0 in enumerate((3, 473)):
        vel, sp_r = (Vector((0.28, -0.14, 0.44)), 20.5) if si == 0 else (Vector((0.27, -0.15, 0.45)), 22.0)
        for off in range(10):
            t = off / float(C.FPS); ang = sp_r * 2.0 * math.pi * t
            _kf(casing, f0 + off, location=p0 + vel * t + Vector((0.0, 0.0, -1.60 * t * t)),
                rotation_euler=Euler((0.55 + 0.34 * ang, -0.78 + 0.92 * ang, 0.42 - 0.58 * ang), "XYZ"))
    SA.set_fcurve_interp(casing, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(casing, "CONSTANT", frames=[12, 472])
    SA.keyframe_visibility(casing, [(3, 12), (473, 482)], total_frames=C.TOTAL_FRAMES)
    return casing


def _build_muzzle_sparks(col: Any, gun: dict[str, Any], local_root: Any) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Upgrade #2b: 8 crisp hot AgX amber-gold spark needles (f=2..7 & 472..477, strictly hidden f>=8 & f>=478)."""
    for old_sp in gun.get("powder_glints", []): _hide_legacy(old_sp)
    sp_root = _make_empty("Hero_V38_MuzzleSparks", (C.GUN_MUZZLE_X, C.Y_AXIS, C.Z_AXIS), col, local_root)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz, em_str) in enumerate(_SPARK_SPECS):
        mat = bpy.data.materials.new(f"Mat_V38_MuzzleSpark_{k:02d}"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, tc, sep = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = em_str
        nt.links.new(_mix(nt, "RGBA", sep.outputs["X"], (1.0, 0.36, 0.005, 1.0), (1.0, 0.65, 0.020, 1.0)), em.inputs["Color"])
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(_math(nt, "POWER", _math(nt, "MAXIMUM", sep.outputs["X"], 1e-4), 0.45, True), mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
        _shadow_bypass(nt, out, mx.outputs["Shader"])

        bm, segs = bmesh.new(), 12; uv_l = bm.loops.layers.uv.verify()
        prof = ((-0.50, 0.00004), (-0.20, 0.00024), (0.20, 0.00048), (0.42, 0.00038), (0.50, 0.00004))
        rings = [[bm.verts.new((u_x * ln, rr * math.cos(2.0 * math.pi * s / segs), rr * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)] for u_x, rr in prof]
        for i in range(len(rings) - 1):
            u0, u1 = prof[i][0] + 0.5, prof[i + 1][0] + 0.5
            for s in range(segs):
                sn = (s + 1) % segs; f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s])); f.smooth = True
                for lp, uv in zip(f.loops, ((u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0))): lp[uv_l].uv = uv
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        sp = _finish_mesh(f"Hero_V38_MuzzleSpark_{k:02d}", bm, [mat], col, sp_root, shadow=False, mb=False)
        tc.object = sp; vel, p_f1 = Vector((vx, vy, vz)), Vector((x1, y1, z1))
        sp.rotation_euler = vel.to_track_quat("X", "Z").to_euler("XYZ")
        for sf in (2, 472):
            for off, sc_x, sc_r in ((0, 0.45, 0.85), (1, 1.00, 1.00), (3, 1.12, 0.82), (5, 0.65, 0.42)):
                _kf(sp, sf + off, location=(p_f1 + vel * ((off - 1) / float(C.FPS)) if off >= 1 else p_f1 * 0.35), scale=Vector((sc_x, sc_r, sc_r)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(sp, "CONSTANT", frames=[7, 471])
        SA.keyframe_visibility(sp, [(2, 7), (472, 477)], total_frames=C.TOTAL_FRAMES); sparks.append(sp)
    return sp_root, sparks


def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, mr.inputs["Value"]); return mr.outputs["Result"]


def _build_tunnel_smoke(col: Any, stack: dict[str, Any]) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Upgrade #3: Slender curling wispy grey-white gunpowder smoke ribbon anchored inside tunnel mouth (f=922..1065)."""
    smoke_root = _make_empty("VFX_V38_TunnelSmokeRoot", (C27.STACK_X1 - 0.012, -0.006, 0.002), col, stack["shot_stack_root"])
    mat = bpy.data.materials.new("Mat_V38_TunnelSmoke"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, mp = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    tc.object = smoke_root; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    for fr, z_off in ((922, 0.0), (960, -0.055), (1020, -0.140), (1065, -0.205)):
        mp.inputs["Location"].default_value = (0.0, 0.0, z_off); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
    noise_f = _warped_noise(nt, mp.outputs["Vector"], 22.0, 0.032, 42.0, 5.5)
    wisp_n = _map_range(nt, noise_f, 0.34, 0.74, 0.0, 1.0)
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.4, True)
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    u_env = _math(nt, "MULTIPLY", _map_range(nt, sep_uv.outputs["X"], 0.0, 0.07, 0.0, 1.0),
                  _map_range(nt, sep_uv.outputs["X"], 0.48, 1.0, 1.0, 0.0), True)
    fade = nt.nodes.new("ShaderNodeValue")
    for fr, fv in ((921, 0.0), (924, 0.68), (926, 0.85), (955, 0.95), (1020, 0.85), (1052, 0.38), (1065, 0.0)):
        fade.outputs[0].default_value = fv; fade.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    raw_a = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, wisp_n, True), u_env, True)
    alpha = _math(nt, "MULTIPLY", raw_a, _math(nt, "MULTIPLY", fade.outputs[0], 0.13, True), True)  # Stacked opacity <= 0.16

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Roughness"].default_value = 0.90
    nt.links.new(_mix(nt, "RGBA", wisp_n, (0.46, 0.50, 0.54, 1.0), (0.74, 0.78, 0.82, 1.0)), bsdf.inputs["Base Color"])
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.02
    if "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (0.62, 0.66, 0.70, 1.0), 0.04
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"])

    bm, nu, nv = bmesh.new(), 40, 20; uv_l = bm.loops.layers.uv.verify()
    wisps = ((0.112, 0.0030, 0.020, -0.036, 0.0, 1.0), (0.100, 0.0025, 0.017, -0.032, 2.1, -0.85), (0.088, 0.0022, 0.014, -0.028, 4.2, 1.1))
    for h_tot, r_base, amp_xy, drift_x, ph, sgn in wisps:
        rings = [[bm.verts.new((cx + r_u * lb * math.cos(a), cy + r_u * lb * math.sin(a), h_tot * u))
                  for iv in range(nv) for a in (2.0 * math.pi * iv / nv,)
                  for lb in (1.0 + 0.28 * math.sin(3.0 * a + 6.0 * u + ph) + 0.15 * math.cos(5.0 * a - 4.5 * u),)]
                 for iu in range(nu + 1) for u in (iu / float(nu),)
                 for cx in (drift_x * (u ** 1.25) + amp_xy * math.sin(5.2 * u + ph) * (u ** 0.85),)
                 for cy in (0.45 * amp_xy * sgn * math.cos(4.4 * u + ph) * (u ** 0.85),)
                 for r_u in (r_base * (0.42 + 0.62 * (u ** 0.55) + 0.36 * math.sin(math.pi * (u ** 0.82))),)]
        for iu in range(nu):
            u0, u1 = iu / float(nu), (iu + 1) / float(nu)
            for iv in range(nv):
                ivn = (iv + 1) % nv; f = bm.faces.new((rings[iu][iv], rings[iu][ivn], rings[iu + 1][ivn], rings[iu + 1][iv])); f.smooth = True
                for lp, uv in zip(f.loops, ((u0, iv / nv), (u0, (iv + 1) / nv), (u1, (iv + 1) / nv), (u1, iv / nv))): lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    smoke_obj = _finish_mesh("VFX_V38_TunnelSmoke", bm, [mat], col, smoke_root, shadow=False, mb=False)
    for fr, sc, dz, rz in ((922, (0.55, 0.55, 0.34), 0.0, 0.0), (926, (0.68, 0.68, 0.48), 0.0005, 0.03), (960, (0.88, 0.88, 0.82), 0.0018, 0.10),
                           (1020, (1.02, 1.02, 1.04), 0.0032, 0.18), (1065, (1.12, 1.12, 1.16), 0.0040, 0.24)):
        _kf(smoke_obj, fr, location=Vector((0.0, 0.0, dz)), scale=Vector(sc), rotation_euler=Euler((0.0, 0.0, rz), "XYZ"))
    SA.set_fcurve_interp(smoke_obj, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(smoke_obj, [(922, 1065)], total_frames=C.TOTAL_FRAMES)
    return smoke_root, smoke_obj


def _build_head_exit_blast(col: Any, local_root: Any) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Upgrade #5a: Airy feathered translucent white-ice supersonic air-vortex puff along +X at f=198..214 (ZERO gore!)."""
    ex = C.CHAR_SKULL_EXIT_WORLD
    blast_root = _make_empty("VFX_V38_HeadExitBlastRoot", (ex[0] - 0.002, ex[1], 0.0), col, local_root)
    mat = bpy.data.materials.new("Mat_V38_HeadExitBlast"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = blast_root
    noise_f = _warped_noise(nt, tc.outputs["Object"], 20.0, 0.024, 38.0, 5.0)
    vapor_n = _map_range(nt, noise_f, 0.30, 0.72, 0.0, 1.0)
    sep_o = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep_o.inputs["Vector"])
    x_env = _math(nt, "MULTIPLY", _map_range(nt, sep_o.outputs["X"], 0.0, 0.006, 0.25, 1.0),
                  _map_range(nt, sep_o.outputs["X"], 0.018, 0.053, 1.0, 0.0), True)
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.6, True)
    fade = nt.nodes.new("ShaderNodeValue")
    for fr, fv in ((197, 0.0), (198, 0.78), (204, 1.00), (209, 0.86), (212, 0.50), (214, 0.0)):
        fade.outputs[0].default_value = fv; fade.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    raw_a = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, vapor_n, True), x_env, True)
    alpha = _math(nt, "MULTIPLY", raw_a, _math(nt, "MULTIPLY", fade.outputs[0], 0.18, True), True)  # Strictly <= 0.22 airy mist

    diff, em, mx_sh = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix(nt, "RGBA", vapor_n, (0.90, 0.96, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0)), diff.inputs["Color"])
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value, mx_sh.inputs["Fac"].default_value = (0.86, 0.96, 1.0, 1.0), 1.85, 0.82
    nt.links.new(diff.outputs["BSDF"], mx_sh.inputs[1]); nt.links.new(em.outputs["Emission"], mx_sh.inputs[2])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(mx_sh.outputs["Shader"], mx.inputs[2])
    _shadow_bypass(nt, out, mx.outputs["Shader"])

    # Wide airy supersonic exit-vortex (outer puff + inner jet + rolling collar; max X=0.5616 < bullet tail 0.563)
    bm = bmesh.new()
    for l_tot, r_max, ph, tw in ((0.053, 0.046, 0.4, 2.4), (0.045, 0.028, 2.3, -2.0)):
        nu, nv = 30, 36
        rings = [[bm.verts.new((u * l_tot, rad * fl * math.cos(a), rad * fl * math.sin(a)))
                  for iv in range(nv) for a in (2.0 * math.pi * iv / nv,)
                  for fl in (1.0 + 0.18 * math.sin(6.0 * a + tw * u + ph) + 0.10 * math.cos(9.0 * a - 3.5 * u),)]
                 for iu in range(nu + 1) for u in (iu / float(nu),)
                 for rad in (0.0080 + r_max * (max(0.0, math.sin(math.pi * (u ** 0.68))) ** 0.82),)]
        for iu in range(nu):
            for iv in range(nv):
                ivn = (iv + 1) % nv; bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][ivn], rings[iu][ivn])).smooth = True
    nu_t, nv_t, r_maj, r_min = 40, 18, 0.034, 0.0130
    t_rings = [[bm.verts.new((0.024 + r_min * w_t * math.sin(phi), (r_maj + r_min * w_t * math.cos(phi)) * math.cos(th),
                              (r_maj + r_min * w_t * math.cos(phi)) * math.sin(th))) for j in range(nv_t) for phi in (2.0 * math.pi * j / nv_t,)]
               for i in range(nu_t) for th in (2.0 * math.pi * i / nu_t,) for w_t in (1.0 + 0.16 * math.sin(5.0 * th + 0.8),)]
    for i in range(nu_t):
        i1 = (i + 1) % nu_t
        for j in range(nv_t):
            j1 = (j + 1) % nv_t; bm.faces.new((t_rings[i][j], t_rings[i1][j], t_rings[i1][j1], t_rings[i][j1])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    blast_obj = _finish_mesh("VFX_V38_HeadExitBlast", bm, [mat], col, blast_root, shadow=False, mb=False)
    for fr, sc, rx in ((198, (0.86, 0.84, 0.84), 0.0), (204, (1.00, 1.00, 1.00), 0.18), (214, (1.05, 1.12, 1.12), 0.40)):
        _kf(blast_obj, fr, scale=Vector(sc), rotation_euler=Euler((rx, 0.0, 0.0), "XYZ"))
    SA.set_fcurve_interp(blast_obj, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(blast_obj, [(198, 214)], total_frames=C.TOTAL_FRAMES)
    return blast_root, blast_obj


def build_v38_tactile_vfx(scene: Any, col: Any, props: dict[str, Any], local_root: Any) -> dict[str, Any]:
    """Build V38 Upgrades #2 (Ejected Brass + 8 Muzzle Sparks), #3 (Tunnel Smoke) & #5a (Head Exit Blast)."""
    _ = scene
    casing = _build_eject_brass(col, props["gun_bullet"], local_root)
    spark_root, sparks = _build_muzzle_sparks(col, props["gun_bullet"], local_root)
    smoke_root, smoke_obj = _build_tunnel_smoke(col, props["stack_xray"])
    blast_root, blast_obj = _build_head_exit_blast(col, local_root)
    return {
        "eject_brass": casing, "muzzle_sparks_root": spark_root, "muzzle_sparks": sparks,
        "tunnel_smoke_root": smoke_root, "tunnel_smoke": smoke_obj,
        "head_exit_blast_root": blast_root, "head_exit_blast": blast_obj,
    }
