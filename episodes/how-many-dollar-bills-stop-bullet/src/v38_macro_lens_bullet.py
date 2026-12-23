"""v38_macro_lens_bullet.py — V38 Live 9mm Bullet-Catch & 18 Kevlar-Like Snare Strands Inside Circular X-Ray Lens (f=536..622, <= 280 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import dollars_mat_vfx as MVFX  # noqa: E402
import studio_animation as SA  # noqa: E402

# Macro lens bullet & tightened circular aperture constants (strictly inside r_mid = 12.6mm scan lens)
_VIS_WIN = (536, 622)
_BULLET_LEN, _BULLET_RAD, _BULLET_Y = 0.0100, 0.0033, -0.0006
_LENS_CLIP_IN, _LENS_CLIP_OUT = 0.0120, 0.0124
_SAMPLE_FRAMES = (536, 546, 556, 568, 580, 592, 604, 614, 622)


def _clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0) if e1 != e0 else (1.0 if x >= e1 else 0.0)
    return t * t * (3.0 - 2.0 * t)
def _links(nt: Any, *pairs: tuple[Any, Any]) -> None:
    for s_o, d_i in pairs: nt.links.new(s_o, d_i)
def _kf_sock(sock: Any, keys: tuple[tuple[int, Any], ...]) -> None:
    for fr, v in keys: sock.default_value = v; sock.keyframe_insert("default_value", frame=fr)
def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.60) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, ns.inputs["Vector"]); return ns
def _bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float) -> None:
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    _links(nt, (height, bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]))


def bullet_tip_x_at(frame: float) -> float:
    """Decelerating bullet nose X offset (m) relative to FIBER_MACRO_CENTER across f=536..622 (zero left-edge crop @ f=556)."""
    ff = float(frame)
    if ff <= 536.0: return -0.0092
    if ff <= 556.0: return -0.0092 + 0.0078 * (1.0 - (1.0 - (ff - 536.0) / 20.0) ** 1.65)  # -> -1.4mm (base=-11.4mm, uncropped!)
    if ff <= 604.0: return -0.0014 + 0.0050 * (1.0 - (1.0 - (ff - 556.0) / 48.0) ** 1.95)  # -> +3.6mm (centered @ f=604 Linen)
    return 0.0036 + 0.0008 * (1.0 - (1.0 - _clamp((ff - 604.0) / 18.0, 0.0, 1.0)) ** 2.40)  # -> +4.4mm arrested @ f=622


def bullet_spin_at(frame: float) -> float:
    """Smooth decelerating axial spin (rad) about +X travel axis across f=536..622."""
    return 2.0 * math.pi * 2.45 * (1.0 - (1.0 - _clamp((float(frame) - 536.0) / 86.0, 0.0, 1.0)) ** 1.75)


def _ogive_radius(dx_from_tip: float) -> float:
    """Exact 9mm bullet outer radius (m) at signed distance dx_from_tip <= 0 behind nose apex."""
    if dx_from_tip > 0.0 or dx_from_tip < -_BULLET_LEN: return 0.0
    og_len = 0.44 * _BULLET_LEN
    if dx_from_tip >= -og_len:
        u = _clamp(1.0 + dx_from_tip / og_len, 0.0, 1.0)
        return _BULLET_RAD * max(0.03, (max(0.0, 1.0 - (u ** 2.05))) ** 0.50)
    if dx_from_tip < -0.94 * _BULLET_LEN:
        return _BULLET_RAD * (1.0 - 0.16 * _clamp((-dx_from_tip - 0.94 * _BULLET_LEN) / (0.06 * _BULLET_LEN), 0.0, 1.0))
    return _BULLET_RAD


def _wire_lens_aperture_clip(
    nt: Any, bsdf_out: Any, mat_out: Any, root_obj: Any, center: Vector, shadow_free: bool = False,
) -> None:
    """Clip bullet & snare strands cleanly at circular X-ray portal boundary (r=12.0..12.4mm) with zero floating tips."""
    n = nt.nodes.new
    tc, sep, comb, dist = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeCombineXYZ"), n("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    if root_obj is not None: tc.object = root_obj
    comb.inputs["Y"].default_value, dist.inputs[1].default_value = 0.0, (float(center.x), 0.0, float(center.z))
    _links(nt, (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], comb.inputs["X"]),
           (sep.outputs["Z"], comb.inputs["Z"]), (comb.outputs["Vector"], dist.inputs[0]))
    in_lens = MVFX._mr(nt, dist.outputs["Value"], _LENS_CLIP_IN, _LENS_CLIP_OUT, 1.0, 0.0, smooth=True)
    tr, mx = n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader")
    _links(nt, (in_lens, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf_out, mx.inputs[2]))
    if shadow_free: MVFX.shadow_bypass(nt, mx.outputs["Shader"], mat_out)
    else: nt.links.new(mx.outputs["Shader"], mat_out.inputs["Surface"])


def _build_bullet_materials(root_obj: Any, center: Vector) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """3-slot gleaming macro copper jacket, deep machined rifling grooves & charred impact tip."""
    m_cu, nt, out = MVFX._new_mat("Mat_V38_MacroBulletCopper")
    bsdf, tc, mp, ao = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeAmbientOcclusion")
    tc.name, mp.inputs["Scale"].default_value, ao.only_local, ao.inputs["Distance"].default_value = "BulletLocalTC", (3.5, 28.0, 28.0), True, 0.005
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns_b, ns_p = _noise(nt, mp.outputs["Vector"], 185.0, 7.0, 0.62), _noise(nt, tc.outputs["Object"], 34.0, 6.0, 0.68)
    pat = MVFX._math(nt, "MULTIPLY_ADD", MVFX._mr(nt, ns_p.outputs["Fac"], 0.30, 0.76, 0.0, 1.0, True), 0.68, MVFX._math(nt, "MULTIPLY", ns_b.outputs["Fac"], 0.32), clamp=True)
    nt.links.new(MVFX._mix_rgba(nt, pat, (0.94, 0.50, 0.12, 1.0), (0.38, 0.16, 0.038, 1.0)), ao.inputs["Color"])
    nt.links.new(MVFX._mix_rgba(nt, 1.0, ao.outputs["Color"], MVFX._mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.52, 1.0, True), blend="MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.56
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.22, 0.09
    nt.links.new(MVFX._mr(nt, pat, 0.12, 0.88, 0.12, 0.25, True), bsdf.inputs["Roughness"])
    _bump(nt, MVFX._math(nt, "MULTIPLY_ADD", ns_b.outputs["Fac"], 0.62, MVFX._math(nt, "MULTIPLY", ns_p.outputs["Fac"], 0.38)), bsdf, 0.16, 0.00010)
    _wire_lens_aperture_clip(nt, bsdf.outputs["BSDF"], out, root_obj, center)

    m_gr, nt_g, out_g = MVFX._new_mat("Mat_V38_MacroBulletGroove")
    bsdf_g, tc_g = nt_g.nodes.new("ShaderNodeBsdfPrincipled"), nt_g.nodes.new("ShaderNodeTexCoord"); tc_g.name = "BulletLocalTC"
    ns_g = _noise(nt_g, tc_g.outputs["Object"], 160.0, 6.0, 0.60)
    nt_g.links.new(MVFX._mix_rgba(nt_g, ns_g.outputs["Fac"], (0.048, 0.030, 0.015, 1.0), (0.125, 0.078, 0.034, 1.0)), bsdf_g.inputs["Base Color"])
    bsdf_g.inputs["Metallic"].default_value, bsdf_g.inputs["Roughness"].default_value = 0.88, 0.42
    _bump(nt_g, ns_g.outputs["Fac"], bsdf_g, 0.22, 0.00012); _wire_lens_aperture_clip(nt_g, bsdf_g.outputs["BSDF"], out_g, root_obj, center)

    m_ch, nt_c, out_c = MVFX._new_mat("Mat_V38_MacroBulletCharTip")
    bsdf_c, tc_c, sep_c, lw_c = nt_c.nodes.new("ShaderNodeBsdfPrincipled"), nt_c.nodes.new("ShaderNodeTexCoord"), nt_c.nodes.new("ShaderNodeSeparateXYZ"), nt_c.nodes.new("ShaderNodeLayerWeight")
    tc_c.name, lw_c.inputs["Blend"].default_value = "BulletLocalTC", 0.36
    nt_c.links.new(tc_c.outputs["Object"], sep_c.inputs["Vector"])
    ns_c = _noise(nt_c, tc_c.outputs["Object"], 240.0, 7.0, 0.62)
    char_m = MVFX._math(nt_c, "MULTIPLY", MVFX._mr(nt_c, sep_c.outputs["X"], -0.0018, -0.00015, 0.0, 1.0, True), MVFX._mr(nt_c, ns_c.outputs["Fac"], 0.18, 0.85, 0.65, 1.0, True), clamp=True)
    c_core = MVFX._mix_rgba(nt_c, char_m, (0.86, 0.44, 0.10, 1.0), (0.052, 0.030, 0.018, 1.0))
    nt_c.links.new(MVFX._mix_rgba(nt_c, MVFX._mr(nt_c, lw_c.outputs["Fresnel"], 0.14, 0.84, 0.0, 0.48, True), c_core, (0.98, 0.62, 0.18, 1.0)), bsdf_c.inputs["Base Color"])
    bsdf_c.inputs["Metallic"].default_value = 0.92; nt_c.links.new(MVFX._mr(nt_c, char_m, 0.0, 1.0, 0.13, 0.35, True), bsdf_c.inputs["Roughness"])
    _bump(nt_c, ns_c.outputs["Fac"], bsdf_c, 0.20, 0.00010); _wire_lens_aperture_clip(nt_c, bsdf_c.outputs["BSDF"], out_c, root_obj, center)
    return m_cu, m_gr, m_ch


def _build_macro_lens_bullet(col: Any, plane_root: Any, root_obj: Any, center: Vector, tf: int) -> tuple[bpy.types.Object, tuple[Any, ...]]:
    """Build smooth 64-seg rifled 9mm copper-gold bullet nose entering circular lens across f=536..622."""
    mats = _build_bullet_materials(root_obj, center)
    L, R, n_seg, twist, hw_g, bv_g, gd_g = _BULLET_LEN, _BULLET_RAD, 64, 2.0 * math.pi / 0.062, 0.00018, 0.00005, 0.00025
    prof: list[tuple[float, float, int]] = [(-1.00 * L, 0.84 * R, 1), (-0.985 * L, 0.91 * R, 0), (-0.94 * L, R, 0), (-0.86 * L, R, 0)]
    for g_frac, x_next in ((-0.78, -0.68), (-0.58, -0.47)):
        gc = g_frac * L
        prof.extend([(gc - hw_g - bv_g, R, 0), (gc - hw_g, R - 0.00004, 1), (gc - hw_g * 0.68, R - gd_g, 1),
                     (gc + hw_g * 0.68, R - gd_g, 1), (gc + hw_g, R - 0.00004, 0), (gc + hw_g + bv_g, R, 0), (x_next * L, R, 0)])
    prof.append((-0.440 * L, R, 0))
    prof.extend([(-0.440 * L * (1.0 - u), _ogive_radius(-0.440 * L * (1.0 - u)), 2 if u >= 0.62 else 0)
                 for u in (0.08, 0.18, 0.28, 0.39, 0.50, 0.60, 0.70, 0.79, 0.86, 0.92, 0.96, 0.99, 1.00)])

    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); rings = []
    for xv, base_r, _mi in prof:
        rw = (_smoothstep(-0.92 * L, -0.87 * L, xv) * (1.0 - _smoothstep(-0.46 * L, -0.43 * L, xv))) if base_r >= (R - 0.00004) else 0.0
        rings.append([bm.verts.new((xv, rad * math.cos(a), rad * math.sin(a))) for s in range(n_seg)
                      for a in (2.0 * math.pi * s / float(n_seg),) for cs in (math.cos(6.0 * (a - twist * (xv + L))),)
                      for rad in (base_r + rw * (-0.00009 * _smoothstep(0.18, 0.48, cs) + 0.000018 * math.exp(-((cs - 0.14) / 0.10) ** 2.0)),)])
    for i in range(len(rings) - 1):
        u0, u1, mi = _clamp((prof[i][0] + L) / L, 0.0, 1.0), _clamp((prof[i + 1][0] + L) / L, 0.0, 1.0), prof[i][2]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s])); f.smooth, f.material_index = True, mi
            for lp, uv in zip(f.loops, ((u0, s / n_seg), (u0, (s + 1) / n_seg), (u1, (s + 1) / n_seg), (u1, s / n_seg))): lp[uv_l].uv = uv
    bm.faces.new(rings[-1]).material_index = 2; bm.faces.new(list(reversed(rings[0]))).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    me = bpy.data.meshes.new("Hero_V38_MacroLensBullet_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new("Hero_V38_MacroLensBullet", me); obj.parent = plane_root; col.objects.link(obj)
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = False
    for m in mats:
        if (tc_n := m.node_tree.nodes.get("BulletLocalTC")) is not None: tc_n.object = obj

    for fr in sorted(set(list(range(536, 623, 2)) + list(_SAMPLE_FRAMES))):
        ff, spin = float(fr), bullet_spin_at(float(fr))
        wob = math.radians(0.90) * (1.0 - _smoothstep(560.0, 616.0, ff))
        obj.location, obj.rotation_euler = Vector((bullet_tip_x_at(ff), _BULLET_Y, 0.0)), Euler((spin, wob * math.sin(spin * 0.7), wob * math.cos(spin * 0.7)), "XYZ")
        obj.keyframe_insert("location", frame=fr); obj.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [_VIS_WIN], total_frames=tf)
    return obj, mats


def _build_snare_strand_materials(root_obj: Any, center: Vector, tf: int) -> tuple[bpy.types.Material, bpy.types.Material]:
    """Tactile edge-to-edge snare strand mats clipped cleanly at circular rim: gold Cotton (f=556) vs crisp cyan Linen (f=604)."""
    out_mats = []
    for name, base_c, em_c, rough, coat, em_keys in (
        ("Mat_V38_SnareCotton", (0.38, 0.16, 0.015, 1.0), (1.00, 0.56, 0.03, 1.0), 0.52, 0.0,
         ((1, 0.0), (534, 0.0), (544, 2.8), (556, 3.2), (574, 2.6), (586, 0.75), (604, 0.55), (622, 0.45), (626, 0.0), (tf, 0.0))),
        ("Mat_V38_SnareLinen", (0.014, 0.24, 0.36, 1.0), (0.08, 0.88, 1.00, 1.0), 0.24, 0.65,
         ((1, 0.0), (534, 0.0), (544, 0.15), (556, 0.18), (576, 0.55), (590, 1.85), (604, 2.10), (618, 1.85), (624, 0.0), (tf, 0.0))),
    ):
        mat, nt, out = MVFX._new_mat(name)
        bsdf, lw, em_val = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = base_c, rough, 0.42
        if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = coat
        if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.55 if coat == 0.0 else 0.15
        _bump(nt, _noise(nt, MVFX.obj_vec(nt, root_obj), 740.0, 6.0, 0.65).outputs["Fac"], bsdf, 0.18, 0.00009)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = em_c
            nt.links.new(MVFX._math(nt, "MULTIPLY", em_val.outputs[0], MVFX._mr(nt, lw.outputs["Facing"], 0.0, 0.85, 1.0, 0.34, True)), bsdf.inputs["Emission Strength"])
        _wire_lens_aperture_clip(nt, bsdf.outputs["BSDF"], out, root_obj, center, shadow_free=True)
        _kf_sock(em_val.outputs[0], em_keys); SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        out_mats.append(mat)
    return out_mats[0], out_mats[1]


# 18 snare specs (ALL endpoints past r>=15.2mm, clipped smoothly at r=12.0..12.4mm; rad 0.14..0.19mm; Linen wav>=0.0007):
# (mat_idx[0=10 Cotton, 1=8 Linen], mode[0=behind +Y, +1=front upper parted, -1=front lower parted],
#  x0, z0, x1, z1, rad_m, dx_catch_or_dip, wav, phase, y_base)
_SNARE_SPECS: tuple[tuple[int, int, float, float, float, float, float, float, float, float, float], ...] = (
    # 6 Cotton BEHIND bullet (+Y, full top-to-bottom rim-to-rim)
    (0,  0, -0.0086,  0.0156, -0.0054, -0.0158, 0.00018, -0.0068, 0.00088, 0.4,  0.0006),
    (0,  0, -0.0052,  0.0160, -0.0080, -0.0156, 0.00016, -0.0046, 0.00094, 1.5,  0.0008),
    (0,  0, -0.0042,  0.0162, -0.0014, -0.0162, 0.00019, -0.0028, 0.00082, 2.3,  0.0005),
    (0,  0, -0.0012,  0.0162, -0.0048, -0.0160, 0.00017, -0.0016, 0.00090, 3.4,  0.0009),
    (0,  0, -0.0024,  0.0162,  0.0018, -0.0162, 0.00016, -0.0008, 0.00086, 4.5,  0.0007),
    (0,  0,  0.0022,  0.0160, -0.0006, -0.0162, 0.00017,  0.0002, 0.00080, 5.4,  0.0010),
    # 4 Cotton FOREGROUND symmetrically parted above (+1) / below (-1) copper ogive apex
    (0,  1, -0.0124,  0.0108,  0.0132,  0.0102, 0.00018,  0.0022, 0.00092, 0.9, -0.0016),
    (0,  1, -0.0092,  0.0144,  0.0150,  0.0064, 0.00016,  0.0036, 0.00084, 2.8, -0.0019),
    (0, -1, -0.0124, -0.0108,  0.0132, -0.0102, 0.00018,  0.0022, 0.00092, 1.9, -0.0016),
    (0, -1, -0.0092, -0.0144,  0.0150, -0.0064, 0.00016,  0.0036, 0.00084, 3.9, -0.0019),
    # 4 Linen BEHIND bullet (+Y, full top-to-bottom rim-to-rim, natural wave >= 0.0007)
    (1,  0, -0.0032,  0.0162, -0.0006, -0.0162, 0.00016, -0.0038, 0.00074, 0.7,  0.0007),
    (1,  0,  0.0004,  0.0162, -0.0024, -0.0162, 0.00017, -0.0020, 0.00078, 1.8,  0.0009),
    (1,  0,  0.0016,  0.0160,  0.0038, -0.0158, 0.00015, -0.0006, 0.00072, 3.1,  0.0006),
    (1,  0,  0.0044,  0.0156,  0.0018, -0.0160, 0.00016,  0.0006, 0.00082, 4.4,  0.0008),
    # 4 Linen FOREGROUND symmetrically parted above (+1) / below (-1) copper ogive apex
    (1,  1, -0.0138,  0.0086,  0.0144,  0.0080, 0.00016,  0.0018, 0.00076, 1.2, -0.0015),
    (1,  1, -0.0074,  0.0150,  0.0156,  0.0042, 0.00014,  0.0030, 0.00080, 3.5, -0.0018),
    (1, -1, -0.0138, -0.0086,  0.0144, -0.0080, 0.00016,  0.0018, 0.00076, 2.4, -0.0015),
    (1, -1, -0.0074, -0.0150,  0.0156, -0.0042, 0.00014,  0.0030, 0.00080, 4.8, -0.0018),
)


def _eval_strand_centerline(spec: tuple[Any, ...], frame: float, n_pts: int = 24) -> list[Vector]:
    """Compute exact 3D points of one edge-to-edge snare strand (behind +Y wrap OR foreground symmetric parting around ogive)."""
    _mi, mode, x0, z0, x1, z1, rad, param, wav, ph, yb = spec
    x_tip = bullet_tip_x_at(frame)
    pts: list[Vector] = []
    if mode == 0:
        x_mid = 0.5 * (x0 + x1)
        bow_x = max(0.0, (x_tip + param) - x_mid)
        taut = _smoothstep(0.0, 0.0024, bow_x)
        for i in range(n_pts):
            s, sin_s = i / float(n_pts - 1), math.sin(math.pi * i / float(n_pts - 1))
            z = z0 + (z1 - z0) * s + 0.00024 * taut * (sin_s ** 1.8)
            x = x0 + (x1 - x0) * s + wav * (1.0 - 0.40 * taut) * math.sin(2.5 * math.pi * s + ph) * sin_s + bow_x * (sin_s ** 1.35)
            dx, y = x - x_tip, yb + 0.00025 * sin_s
            r_b = _ogive_radius(dx) if (-_BULLET_LEN <= dx <= 0.0) else 0.0
            if r_b > 0.0 and abs(z) < (r_wrap := r_b + rad + 0.00022) + 0.0028:
                w_x = _smoothstep(0.0002, -0.0002, dx) * _smoothstep(-_BULLET_LEN - 0.0005, -_BULLET_LEN + 0.0006, dx)
                y_t = min(0.0041, _BULLET_Y + math.sqrt(max(0.0, r_wrap * r_wrap - z * z))) if abs(z) < r_wrap else (_BULLET_Y + 0.0012)
                w_t = w_x if abs(z) < r_wrap else (_smoothstep(r_wrap + 0.0028, r_wrap, abs(z)) * w_x)
                y = max(y, y + (y_t - y) * w_t)
            pts.append(Vector((x, y, z)))
        return pts

    sgn = float(mode)  # +1.0 upper foreground cradle, -1.0 lower foreground cradle (parted symmetrically clear of nose!)
    adv = _smoothstep(536.0, 608.0, float(frame))
    for i in range(n_pts):
        s, sin_s = i / float(n_pts - 1), math.sin(math.pi * i / float(n_pts - 1))
        x = x0 + (x1 - x0) * s + 0.0008 * adv * (sin_s ** 1.6)
        z_lin = z0 + (z1 - z0) * s
        z_dip = sgn * param
        z = z_lin + (z_dip - z_lin) * (sin_s ** 1.35) + wav * 0.65 * math.sin(2.5 * math.pi * s + ph) * sin_s
        dx = x - x_tip
        r_b = _ogive_radius(dx) if (-_BULLET_LEN <= dx <= 0.0) else 0.0
        nose_pad = 0.0016 * _smoothstep(0.0022, 0.0, dx) * _smoothstep(-0.0004, 0.0001, dx) if dx > -0.0004 else 0.0
        r_clr = max(r_b, nose_pad)
        if r_clr > 0.0:
            z_req = r_clr + rad + 0.00038 + 0.00035 * (param / 0.0036)
            if sgn * z < z_req: z = sgn * z_req
        y = yb - 0.00045 * sin_s * (1.0 if (-_BULLET_LEN <= dx <= 0.0012) else 0.35)
        pts.append(Vector((x, y, z)))
    return pts


def _tube_verts_for_frame(frame: float, n_pts: int = 24, n_rad: int = 8) -> list[Vector]:
    """Generate deterministic ordered 3D vertices for all 18 uniform-thickness snare strands (ZERO pointed tip taper!)."""
    verts: list[Vector] = []
    for spec in _SNARE_SPECS:
        rad, pts = float(spec[6]), _eval_strand_centerline(spec, frame, n_pts=n_pts)
        for i, p in enumerate(pts):
            t_vec = (pts[min(n_pts - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
            n1 = t_vec.cross(Vector((0.0, -1.0, 0.0)))
            n1 = (n1 if n1.length >= 1e-6 else Vector((1.0, 0.0, 0.0))).normalized(); n2 = t_vec.cross(n1).normalized()
            for j in range(n_rad):
                ang = 2.0 * math.pi * j / float(n_rad); verts.append(p + (n1 * math.cos(ang) + n2 * math.sin(ang)) * rad)
    return verts


def _build_macro_snare_strands(col: Any, plane_root: Any, root_obj: Any, center: Vector, tf: int) -> tuple[bpy.types.Object, tuple[Any, Any]]:
    """Build 18 animated 3D edge-to-edge catching strands (10 behind + 8 foreground parted) clipped at circular scan rim."""
    m_cot, m_lin = _build_snare_strand_materials(root_obj, center, tf)
    n_pts, n_rad, stride = 24, 8, 24 * 8
    bm = bmesh.new(); bm_verts = [bm.verts.new(co) for co in _tube_verts_for_frame(_SAMPLE_FRAMES[0], n_pts, n_rad)]
    for s_idx, spec in enumerate(_SNARE_SPECS):
        base, mi = s_idx * stride, int(spec[0])
        for i in range(n_pts - 1):
            r0, r1 = base + i * n_rad, base + (i + 1) * n_rad
            for j in range(n_rad):
                jn = (j + 1) % n_rad
                f = bm.faces.new((bm_verts[r0 + j], bm_verts[r0 + jn], bm_verts[r1 + jn], bm_verts[r1 + j])); f.smooth, f.material_index = True, mi
        bm.faces.new([bm_verts[base + j] for j in reversed(range(n_rad))]).material_index = mi
        bm.faces.new([bm_verts[base + (n_pts - 1) * n_rad + j] for j in range(n_rad)]).material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    me = bpy.data.meshes.new("Hero_V38_MacroSnareStrands_Mesh")
    me.materials.append(m_cot); me.materials.append(m_lin)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new("Hero_V38_MacroSnareStrands", me); obj.parent, obj.visible_shadow = plane_root, False; col.objects.link(obj)
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = False
    obj.shape_key_add(name="Basis", from_mix=False)
    for k, fr in enumerate(_SAMPLE_FRAMES[1:]):
        sk = obj.shape_key_add(name=f"SK_{fr}", from_mix=False)
        for idx, co in enumerate(_tube_verts_for_frame(float(fr), n_pts, n_rad)): sk.data[idx].co = co
        for m, fr_m in enumerate(_SAMPLE_FRAMES): sk.value = 1.0 if (m == k + 1) else 0.0; sk.keyframe_insert("value", frame=fr_m)
    SA.set_fcurve_interp(obj.data.shape_keys, "LINEAR"); SA.keyframe_visibility(obj, [_VIS_WIN], total_frames=tf)
    return obj, (m_cot, m_lin)


def build_v38_macro_lens_bullet_catch(scene: Any, col: Any, plane_root: Any, root_obj: Any, center: Vector, tf: int) -> dict[str, Any]:
    """Build live 9mm copper bullet nose + 18 animated edge-to-edge catching strands strictly inside circular X-ray lens."""
    _ = scene
    bullet_obj, bullet_mats = _build_macro_lens_bullet(col, plane_root, root_obj, center, tf)
    strands_obj, strand_mats = _build_macro_snare_strands(col, plane_root, root_obj, center, tf)
    return {"macro_lens_bullet": bullet_obj, "macro_snare_strands": strands_obj, "bullet_mats": bullet_mats, "strand_mats": strand_mats}
