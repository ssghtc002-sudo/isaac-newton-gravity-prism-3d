"""hero_bullet_pressure_vfx.py — High-Contrast 35k PSI Combustion, Burning Embers & 3D Pressure Arrows (<= 340 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bullet_contract as C  # noqa: E402
import bullet_mat_vfx as MV  # noqa: E402
import studio_animation as SA  # noqa: E402


def _make_arrow_mat(
    name: str, root: Any, c_tail: tuple[float, float, float, float], c_tip: tuple[float, float, float, float],
    s_lo: float, s_hi: float, alpha_hi: float = 0.95, axis: str = "X",
) -> bpy.types.Material:
    """High-contrast diegetic 3D pressure arrow shader: crisp electric-cyan/white-gold core + dark Fresnel rim."""
    mat, nt, out = MV._new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    if axis == "Z_ABS":
        grad = MV._mr(nt, MV._math(nt, "ABSOLUTE", MV._math(nt, "SUBTRACT", sep.outputs["Z"], v1=0.5)), 0.0, 0.5, 0.0, 1.0, "SMOOTHSTEP")
    elif axis == "U_TURN":
        z_abs = MV._math(nt, "ABSOLUTE", MV._math(nt, "SUBTRACT", sep.outputs["Z"], v1=0.5))
        grad = MV._mr(nt, z_abs, 0.50, 0.14, 0.25, 1.0, "SMOOTHSTEP")
    else:
        grad = sep.outputs["X"]
    turb = MV._mr(nt, MV._noise(nt, MV._obj_vec(nt, root, (22.0, 36.0, 36.0)), 2.6, detail=4.0, rough=0.50).outputs["Fac"], 0.25, 0.80, 0.80, 1.0, "SMOOTHSTEP")
    hot = MV._math(nt, "MULTIPLY", MV._mr(nt, grad, 0.04, 0.92, 0.35, 1.0, "SMOOTHSTEP"), turb, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    rim = MV._mr(nt, lw.outputs["Facing"], 0.44, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    col_core = MV._mix(nt, "RGBA", hot, c_tail, c_tip)
    col = MV._mix(nt, "RGBA", rim, (0.008, 0.030, 0.048, 1.0), (0.008, 0.030, 0.048, 1.0), a_sock=col_core)
    strength = MV._mix(nt, "FLOAT", rim, s_hi, 0.14, a_sock=MV._mix(nt, "FLOAT", hot, s_lo, s_hi))
    alpha = MV._mr(nt, grad, 0.0, 0.06, max(0.78, alpha_hi - 0.14), alpha_hi, "SMOOTHSTEP")
    MV._emissive_out(nt, alpha, col, strength, out)
    return mat


def build_pressure_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build 5 AgX-calibrated ember & high-contrast diegetic pressure-vector shaders bound to cartridge root."""
    r_cart = MV._pick(local_roots, "cartridge", "hero", "stage1")
    # 1. ~40% dark matte charcoal charred powder (Emission=0) + ~60% blazing molten amber-gold embers (18..32)
    m_emb, nt, out = MV._new_mat("Mat_Bullet_BurningEmber")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_e = MV._noise(nt, MV._obj_vec(nt, r_cart, (165.0, 165.0, 165.0)), 3.8, detail=5.0, rough=0.68).outputs["Fac"]
    rpi = geom.outputs["Random Per Island"] if "Random Per Island" in geom.outputs else n_e
    is_ember = MV._mr(nt, rpi, 0.395, 0.405, 0.0, 1.0, "LINEAR")
    ember_t = MV._mix(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=MV._mr(nt, rpi, 0.405, 0.99, 0.0, 1.0, "SMOOTHSTEP"), b_sock=MV._mr(nt, n_e, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"))
    iv_e = nt.nodes.new("ShaderNodeValue")
    iv_e.name, iv_e.label, iv_e.outputs[0].default_value = "EmberIntensity", "EmberIntensity", 1.0
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.016, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.78, 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.06
    c_em = MV._mix(nt, "RGBA", ember_t, (1.0, 0.42, 0.012, 1.0), (1.0, 0.68, 0.035, 1.0))
    s_raw = MV._math(nt, "MULTIPLY", is_ember, MV._mix(nt, "FLOAT", ember_t, 18.0, 32.0))
    nt.links.new(c_em, bsdf.inputs["Emission Color"])
    nt.links.new(MV._math(nt, "MULTIPLY", s_raw, iv_e.outputs[0]), bsdf.inputs["Emission Strength"])
    MV._shadow_bypass(nt, bsdf.outputs["BSDF"], out)

    # 2. Clean complementary electric-cyan compression wave ring material
    m_ring, rnt, rout = MV._new_mat("Mat_Bullet_PressureRing")
    wisp = MV._mr(rnt, MV._warped_noise(rnt, MV._obj_vec(rnt, r_cart, (24.0, 48.0, 48.0)), 2.2, 0.42, 4.4, detail=5.0, rough=0.58), 0.26, 0.80, 0.42, 1.0, "SMOOTHSTEP")
    r_alpha = MV._math(rnt, "MULTIPLY", MV._math(rnt, "MULTIPLY", wisp, MV._soft_fresnel(rnt, 0.44, 1.35), clamp=True), v1=0.46, clamp=True)
    r_col = MV._mix(rnt, "RGBA", wisp, (0.08, 0.68, 1.0, 1.0), (0.64, 0.94, 1.0, 1.0))
    MV._emissive_out(rnt, r_alpha, r_col, MV._mix(rnt, "FLOAT", wisp, 2.4, 4.4), rout)

    return {
        "burning_ember": m_emb,
        "pressure_ring": m_ring,
        "pressure_arrow": _make_arrow_mat("Mat_Bullet_PressureArrow", r_cart, (0.06, 0.70, 1.0, 1.0), (0.62, 0.95, 1.0, 1.0), 2.8, 4.6, 0.95, "Z_ABS"),
        "seal_block_arrow": _make_arrow_mat("Mat_Bullet_SealBlockArrow", r_cart, (0.08, 0.74, 1.0, 1.0), (0.70, 0.97, 1.0, 1.0), 2.8, 4.8, 0.95, "U_TURN"),
        "thrust_arrow": _make_arrow_mat("Mat_Bullet_ThrustArrow", r_cart, (0.08, 0.72, 1.0, 1.0), (0.68, 0.96, 1.0, 1.0), 2.8, 4.8, 0.95, "X"),
    }


def _add_3d_arrow(
    bm: Any, p0: Vector, p1: Vector, shaft_r: float = 0.0017, head_r: float = 0.0046, head_l: float = 0.0086, segs: int = 20,
) -> None:
    """Append a smooth, precision-machined 3D pressure vector arrow (cylindrical shaft + flush conical head)."""
    dv = p1 - p0
    total_l = dv.length
    if total_l < 1e-5:
        return
    hl = min(head_l, total_l * 0.50)
    sl = max(0.0005, total_l - hl)
    rq = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
    xf = Matrix.Translation(p0) @ rq
    profile = ((0.0, 0.0001), (0.0, shaft_r * 0.92), (sl * 0.06, shaft_r), (sl, shaft_r), (sl, head_r), (total_l, 0.0001))
    rings = [[bm.verts.new(xf @ Vector((r * math.cos(math.tau * k / segs), r * math.sin(math.tau * k / segs), z))) for k in range(segs)] for z, r in profile]
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn])).smooth = (i in (2, 4))


def _add_curved_u_arrow(
    bm: Any, pts: list[Vector], shaft_r: float = 0.0019, head_r: float = 0.0048, head_l: float = 0.0105, segs: int = 20,
) -> None:
    """Smooth continuous 3D U-turn tube welded flush onto conical arrowhead base (`p_head_base = pts[-1] - t_end * head_l`, 0.000mm gap)."""
    if len(pts) < 4:
        return
    p_tip = pts[-1]
    t_end = (p_tip - pts[-2]).normalized()
    p_head_base = p_tip - t_end * head_l
    shaft_pts: list[Vector] = list(pts[:-1])
    while len(shaft_pts) > 2 and (p_tip - shaft_pts[-1]).dot(t_end) <= head_l + 0.0005:
        shaft_pts.pop()
    shaft_pts.append(p_head_base)

    up = Vector((0.0, 1.0, 0.0))
    rings: list[list[Any]] = []
    n_s = len(shaft_pts)
    for idx, p in enumerate(shaft_pts):
        if idx == 0:
            t = (shaft_pts[1] - p).normalized()
        elif idx == n_s - 1:
            t = t_end
        else:
            t = (shaft_pts[idx + 1] - shaft_pts[idx - 1]).normalized()
        u_ax = t.cross(up)
        u_ax = u_ax.normalized() if u_ax.length > 1e-5 else Vector((0.0, 0.0, 1.0))
        v_ax = u_ax.cross(t).normalized()
        r = shaft_r * (0.86 if idx == 0 else 1.0)
        rings.append([bm.verts.new(p + (u_ax * math.cos(math.tau * k / segs) + v_ax * math.sin(math.tau * k / segs)) * r) for k in range(segs)])

    # Weld conical arrowhead shoulder + sharp tip directly onto the exact final shaft ring frame
    u_end = t_end.cross(up).normalized()
    v_end = u_end.cross(t_end).normalized()
    collar_ring = [bm.verts.new(p_head_base + (u_end * math.cos(math.tau * k / segs) + v_end * math.sin(math.tau * k / segs)) * head_r) for k in range(segs)]
    tip_ring = [bm.verts.new(p_tip + (u_end * math.cos(math.tau * k / segs) + v_end * math.sin(math.tau * k / segs)) * 0.00012) for k in range(segs)]
    all_rings = rings + [collar_ring, tip_ring]

    for i in range(len(all_rings) - 1):
        is_shoulder = (i == len(rings) - 1)
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((all_rings[i][k], all_rings[i + 1][k], all_rings[i + 1][kn], all_rings[i][kn])).smooth = (not is_shoulder)
    bm.faces.new(list(reversed(all_rings[0]))).smooth = False
    bm.faces.new(all_rings[-1]).smooth = False


def _add_cutaway_ring(
    bm: Any, x_pos: float, radius: float, tube_r: float, y_min: float = 0.0018, segs: int = 34, t_segs: int = 10,
) -> None:
    """Append a sleek 180-deg cutaway pressurized shock-ring (`Y >= y_min`, tapered tips, zero clipping)."""
    rings: list[list[Any]] = []
    for i in range(segs + 1):
        u = i / float(segs)
        phi = SA.lerp(0.06, math.pi - 0.06, u)
        taper = max(0.22, max(0.0, math.sin(math.pi * u)) ** 0.45)
        tr = tube_r * taper
        cy, cz = radius * math.sin(phi), radius * math.cos(phi)
        ry, rz = math.sin(phi), math.cos(phi)
        row = []
        for k in range(t_segs):
            a = math.tau * k / t_segs
            ox, orad = tr * math.cos(a), tr * math.sin(a)
            row.append(bm.verts.new((x_pos + ox, max(y_min, cy + orad * ry), cz + orad * rz)))
        rings.append(row)
    for i in range(segs):
        for k in range(t_segs):
            kn = (k + 1) % t_segs
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn])).smooth = True


def _finish_vfx_mesh(name: str, bm: Any, mat: Any, col: Any) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _set_vfx_intensity_curve(mat: Any, keys: tuple[tuple[int, float], ...]) -> None:
    if mat is None or mat.node_tree is None or "VFXIntensity" not in mat.node_tree.nodes:
        return
    sock = mat.node_tree.nodes["VFXIntensity"].outputs[0]
    for fk, val in keys:
        sock.default_value = float(val)
        sock.keyframe_insert("default_value", frame=int(fk))


def _build_radial_swell_pressure(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Phase A (f=735..874): Single crisp wave of radial `↑↓` pressure arrows + shock-rings (hidden by f=876)."""
    f0, f1, period, x_piv = 735, 874, 42.0, -0.096
    xs_arr = (-0.132, -0.108, -0.084, -0.060)
    xs_rng = (-0.122, -0.094, -0.066)
    bm_a = bmesh.new()
    for x in xs_arr:
        for sz in (-1.0, 1.0):
            _add_3d_arrow(bm_a, Vector((x - x_piv, 0.0014, sz * 0.011)), Vector((x - x_piv, 0.0014, sz * 0.042)), 0.0018, 0.0048, 0.0086)
    ao = _finish_vfx_mesh("VFX_Radial_Pressure_Arrows_0", bm_a, mats["pressure_arrow"], col)
    ao.location = (x_piv, 0.0, 0.0)

    bm_r = bmesh.new()
    for x in xs_rng:
        _add_cutaway_ring(bm_r, x - x_piv, C.CASE_INNER_R - 0.0022, 0.00125, y_min=0.0022)
    ro = _finish_vfx_mesh("VFX_Radial_Shock_Rings_0", bm_r, mats["pressure_ring"], col)
    ro.location = (x_piv, 0.0, 0.0)

    SA.keyframe_visibility(ao, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(ro, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    for f in range(f0, f1 + 1, 2):
        env = SA.smoothstep(f0, f0 + 16, float(f)) * (1.0 - SA.smoothstep(f1 - 16, f1, float(f)))
        u = ((float(f) - f0) / period) % 1.0
        pulse = max(0.0, math.sin(math.pi * u)) ** 0.42
        sz_a = max(0.002, SA.lerp(0.46, 1.02, u ** 0.65) * (0.72 + 0.28 * pulse) * env)
        sc_y = max(0.002, (0.84 + 0.18 * pulse) * env)
        ao.scale = (max(0.002, env), sc_y, sz_a)
        sr_r = max(0.002, SA.lerp(0.36, 1.00, u ** 0.72) * env)
        ro.scale = (max(0.002, env), sr_r, sr_r)
        ao.keyframe_insert("scale", frame=f)
        ro.keyframe_insert("scale", frame=f)
    _set_vfx_intensity_curve(mats["pressure_arrow"], ((1, 0.0), (f0 - 2, 0.0), (f0 + 14, 1.0), (f1 - 14, 1.0), (f1 + 1, 0.0), (C.TOTAL_FRAMES, 0.0)))
    return {"radial_arrows": [ao], "radial_rings": [ro]}


def _build_rear_seal_block(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Phase B (f=878..1074): Obturation seal collar + ONE upper & ONE lower smooth 22-pt 180-deg U-turn arrow."""
    f0, f1, x_piv = 878, 1074, -0.112
    # 1. Sleek electric-amber brass-to-steel obturation seal lock collar + upper/lower contact seam
    bm_s = bmesh.new()
    for sz in (-1.0, 1.0):
        z0, z1 = sz * (C.CHAMBER_INNER_R - 0.0012), sz * (C.CHAMBER_INNER_R + 0.0012)
        f_front = [bm_s.verts.new((-0.158, -0.0005, z0)), bm_s.verts.new((-0.001, -0.0005, z0)), bm_s.verts.new((-0.001, -0.0005, z1)), bm_s.verts.new((-0.158, -0.0005, z1))]
        bm_s.faces.new(f_front if sz > 0 else list(reversed(f_front)))
        in_z = sz * C.CHAMBER_INNER_R
        f_in = [bm_s.verts.new((-0.158, -0.0005, in_z)), bm_s.verts.new((-0.001, -0.0005, in_z)), bm_s.verts.new((-0.001, 0.0034, in_z)), bm_s.verts.new((-0.158, 0.0034, in_z))]
        bm_s.faces.new(f_in if sz > 0 else list(reversed(f_in)))
    _add_cutaway_ring(bm_s, -0.151, C.CHAMBER_INNER_R - 0.0006, 0.0018, y_min=0.0002, segs=36, t_segs=10)
    seal = _finish_vfx_mesh("VFX_Obturation_Seal_Glow", bm_s, mats["obturation_glow"], col)
    sf0, sf1 = C.EV["brass_swell"] - 10, C.EV["bullet_shove"] + 28
    SA.keyframe_visibility(seal, [(sf0, sf1)], total_frames=C.TOTAL_FRAMES)
    _set_vfx_intensity_curve(
        mats["obturation_glow"],
        ((1, 0.0), (sf0 - 2, 0.0), (C.EV["brass_swell"] + 20, 0.85), (C.EV["seal_lock"], 1.20), (C.EV["pressure_peak"], 1.30), (f1, 0.95), (sf1 + 2, 0.0), (C.TOTAL_FRAMES, 0.0)),
    )

    # 2. ONE crisp upper + ONE crisp lower smooth continuous 22-point circular 180-deg U-turn arrow (apex x=-0.144)
    bm_u = bmesh.new()
    xc, r_arc, y_a = -0.132, 0.012, 0.0014
    for sz in (-1.0, 1.0):
        zc = sz * 0.024
        pts: list[Vector] = [Vector((SA.lerp(-0.072, xc, i / 4.0) - x_piv, y_a, sz * 0.036)) for i in range(5)]
        for k in range(1, 13):
            th = math.pi * (k / 12.0)
            pts.append(Vector((xc - r_arc * math.sin(th) - x_piv, y_a, zc + sz * r_arc * math.cos(th))))
        for i in range(1, 6):
            pts.append(Vector((SA.lerp(xc, -0.070, i / 5.0) - x_piv, y_a, sz * 0.012)))
        _add_curved_u_arrow(bm_u, pts, shaft_r=0.0020, head_r=0.0050, head_l=0.0105, segs=20)
    u_obj = _finish_vfx_mesh("VFX_Rear_Bounce_UTurn_0", bm_u, mats["seal_block_arrow"], col)
    SA.keyframe_visibility(u_obj, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    for f in range(f0, f1 + 1, 2):
        env = SA.smoothstep(f0, f0 + 14, float(f)) * (1.0 - SA.smoothstep(f1 - 14, f1, float(f)))
        osc = math.sin((float(f) - f0) * 0.14)
        u_obj.location = (x_piv + 0.0022 * osc, 0.0, 0.0)
        sc = max(0.002, (0.95 + 0.05 * osc) * env)
        u_obj.scale = (sc, sc, sc)
        u_obj.keyframe_insert("location", frame=f)
        u_obj.keyframe_insert("scale", frame=f)
    _set_vfx_intensity_curve(mats["seal_block_arrow"], ((1, 0.0), (f0 - 2, 0.0), (f0 + 12, 1.0), (f1 - 12, 1.0), (f1 + 1, 0.0), (C.TOTAL_FRAMES, 0.0)))
    return {"seal_glow": seal, "rear_bounce": [u_obj]}


def _build_forward_thrust_pressure(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Phase C (f=1080..1310): Single crisp wave of 3 bold 35k PSI `→` thrust arrows + compression wave rings."""
    f0, f1, period = 1080, 1310, 44.0
    bm_a = bmesh.new()
    for z_off, sr, hr, hl, x_len in ((0.0, 0.0023, 0.0058, 0.0115, 0.038), (0.024, 0.0018, 0.0046, 0.0092, 0.032), (-0.024, 0.0018, 0.0046, 0.0092, 0.032)):
        _add_3d_arrow(bm_a, Vector((-x_len, 0.0014, z_off)), Vector((-0.003, 0.0014, z_off)), sr, hr, hl)
    ao = _finish_vfx_mesh("VFX_Thrust_35kPSI_Arrows_0", bm_a, mats["thrust_arrow"], col)

    bm_r = bmesh.new()
    for x_rel, rad in ((-0.012, 0.038), (-0.028, 0.034), (-0.044, 0.029)):
        _add_cutaway_ring(bm_r, x_rel, rad, 0.00125, y_min=0.0022)
    ro = _finish_vfx_mesh("VFX_Thrust_Wave_Rings_0", bm_r, mats["pressure_ring"], col)

    SA.keyframe_visibility(ao, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(ro, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
    for f in range(f0, f1 + 1, 2):
        env = SA.smoothstep(f0, f0 + 16, float(f)) * (1.0 - SA.smoothstep(f1 - 18, f1, float(f)))
        u = ((float(f) - f0) / period) % 1.0
        pulse = max(0.0, math.sin(math.pi * u)) ** 0.44
        bx, _ = C.bullet_pose(float(f))
        ao.location = (bx - SA.lerp(0.030, 0.002, u ** 0.80), 0.0, 0.0)
        ro.location = (bx - SA.lerp(0.036, 0.003, u ** 0.85), 0.0, 0.0)
        sc = max(0.002, (0.84 + 0.18 * pulse) * env)
        ao.scale = (sc, sc, sc)
        ro.scale = (max(0.002, (0.72 + 0.28 * pulse) * env), max(0.002, SA.lerp(0.76, 1.00, u) * env), max(0.002, SA.lerp(0.76, 1.00, u) * env))
        for o in (ao, ro):
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
    _set_vfx_intensity_curve(mats["thrust_arrow"], ((1, 0.0), (f0 - 2, 0.0), (f0 + 14, 1.0), (f1 - 16, 1.0), (f1 + 1, 0.0), (C.TOTAL_FRAMES, 0.0)))
    _set_vfx_intensity_curve(mats["pressure_ring"], ((1, 0.0), (733, 0.0), (751, 0.90), (875, 0.0), (1078, 0.0), (1096, 1.0), (f1 - 16, 0.95), (f1 + 1, 0.0), (C.TOTAL_FRAMES, 0.0)))
    return {"thrust_arrows": [ao], "thrust_rings": [ro]}


def build_chamber_pressure_vfx(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble strictly non-overlapping 3-phase diegetic 35k PSI pressure arrows, rings & obturation seal."""
    return {
        **_build_radial_swell_pressure(col, mats),
        **_build_rear_seal_block(col, mats),
        **_build_forward_thrust_pressure(col, mats),
    }
