"""hero_taser_thorax.py — Round-5 Dark Thoracic Cavity Liner, Spine T3-T11, Diaphragm Dome, Full Rib Arches & Tapered Sternum."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix  # type: ignore[import-not-found]

import hero_taser_muscles as MUSC
import studio_animation as SA
import taser_contract as C


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, smooth: bool = True) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", False
    col.objects.link(obj)
    return obj


def _make_capped_tube(
    name: str, pts: list[tuple[float, float, float, float]], bevel_r: float,
    mat: Any, col: Any, parent: Any, bevel_obj: Any = None,
) -> Any:
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.resolution_u, cu.use_fill_caps = "3D", 14, True
    if bevel_obj is not None:
        cu.bevel_mode, cu.bevel_object = "OBJECT", bevel_obj
    else:
        cu.bevel_depth, cu.bevel_resolution = float(bevel_r), 6
    cu.materials.append(mat)
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    sp.use_endpoint_u, sp.order_u = True, min(4, len(pts))
    for i, (x, y, z, rad) in enumerate(pts):
        sp.points[i].co, sp.points[i].radius = (x, y, z, 1.0), float(rad)
    obj = bpy.data.objects.new(name, cu)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def build_thoracic_cavity_spine_diaphragm(pivot_root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Close white background bleed with dark thoracic cavity liner, spine T3-T11 & dark-crimson diaphragm dome."""
    parts: list[Any] = []

    # 1. Contoured organic thoracic cavity liner: wide across mid-ribs + clean cap inside collar at f=1076
    bm, nz, nu, rows = bmesh.new(), 26, 32, []
    for iz in range(nz + 1):
        vz = float(iz) / float(nz)
        z = 0.985 + 0.455 * vz  # Smoothly reaches Z=1.440 behind manubrium (safely inside jacket collar at f=1076)
        top_taper = C.smoothstep(1.440, 1.335, z)
        bot_taper = 0.72 + 0.28 * C.smoothstep(0.985, 1.120, z)
        mid_bell = max(0.0, math.sin(math.pi * C.clamp((z - 1.02) / 0.36, 0.0, 1.0))) ** 0.55
        rx = max(0.038, (0.144 + 0.032 * mid_bell) * bot_taper * (0.28 + 0.72 * top_taper))
        y_back = 0.116 + 0.014 * mid_bell
        y_front = 0.004 + 0.048 * (1.0 - top_taper)
        row = []
        for iu in range(nu + 1):
            u = float(iu) / float(nu)
            th = 0.03 * math.pi + 0.94 * math.pi * u
            x = -rx * math.cos(th)
            s_th = math.sin(th)
            y = y_front + (y_back - y_front) * (max(0.0, s_th) ** 0.85)
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for iz in range(nz):
        for iu in range(nu):
            bm.faces.new((rows[iz][iu], rows[iz][iu + 1], rows[iz + 1][iu + 1], rows[iz + 1][iu]))
    v_top = bm.verts.new((0.0, 0.080, 1.442))
    v_bot = bm.verts.new((0.0, 0.058, 0.983))
    for iu in range(nu):
        bm.faces.new((rows[-1][iu], rows[-1][iu + 1], v_top))
        bm.faces.new((rows[0][iu + 1], rows[0][iu], v_bot))
    liner = _finish_mesh("Thorax_Cavity_Liner", bm, mats["cavity_liner"], col, parent=pivot_root)
    SA.keyframe_visibility(liner, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
    parts.append(liner)

    # 1b. Full Posterior Cardiac Backdrop Shell (f=1174..1384): 100% seals top-of-frame & upper chest behind clavicles/aorta in f=1265!
    bm_up, nz_u, nu_u, rows_u = bmesh.new(), 20, 28, []
    for iz in range(nz_u + 1):
        vz = float(iz) / float(nz_u)
        z = 1.220 + 0.440 * vz  # Z = 1.220..1.660 -> covers up to NDC Y > +1.50 in f=1265!
        row_u = []
        for iu in range(nu_u + 1):
            u = float(iu) / float(nu_u)
            th = 0.04 * math.pi + 0.92 * math.pi * u
            x = 0.02 - 0.27 * math.cos(th)  # X = -0.25..+0.29 -> covers full NDC X [-1.8, +1.5]
            y = 0.036 + 0.118 * (max(0.0, math.sin(th)) ** 0.72) + 0.012 * math.sin(vz * math.pi)
            row_u.append(bm_up.verts.new((x, y, z)))
        rows_u.append(row_u)
    for iz in range(nz_u):
        for iu in range(nu_u):
            bm_up.faces.new((rows_u[iz][iu], rows_u[iz][iu + 1], rows_u[iz + 1][iu + 1], rows_u[iz + 1][iu]))
    cardiac_back = _finish_mesh("Thorax_Cardiac_PosteriorBackdrop", bm_up, mats["cavity_liner"], col, parent=pivot_root)
    SA.keyframe_visibility(cardiac_back, [(1174, 1384)], total_frames=C.TOTAL_FRAMES)
    parts.append(cardiac_back)

    # 2. Thoracic Spine T1-T11 (vertebral bodies + transverse processes + intervertebral fibrocartilage discs)
    bm_sp, bm_dc = bmesh.new(), bmesh.new()
    for idx in range(11):
        z = 1.472 - idx * 0.034
        y_c = 0.072 + 0.012 * math.sin((idx / 10.0) * math.pi)
        r_body = 0.0155 + 0.0028 * (idx / 10.0)
        bmesh.ops.create_cone(
            bm_sp, cap_ends=True, cap_tris=False, segments=18,
            radius1=r_body, radius2=r_body * 0.96, depth=0.025,
            matrix=Matrix.Translation((0.0, y_c, z)),
        )
        for sx in (-1.0, 1.0):
            bmesh.ops.create_cube(
                bm_sp, size=1.0,
                matrix=Matrix.Translation((sx * 0.024, y_c + 0.010, z + 0.002))
                @ Matrix.Diagonal((0.022, 0.010, 0.009, 1.0)),
            )
        if idx < 10:
            bmesh.ops.create_cone(
                bm_dc, cap_ends=True, cap_tris=False, segments=18,
                radius1=r_body * 1.02, radius2=r_body * 1.02, depth=0.0085,
                matrix=Matrix.Translation((0.0, y_c, z - 0.017)),
            )
    spine = _finish_mesh("Thorax_Spine_T1_T11", bm_sp, mats["bone_rib"], col, parent=pivot_root)
    discs = _finish_mesh("Thorax_Spine_Discs", bm_dc, mats["cartilage"], col, parent=pivot_root)
    for so in (spine, discs):
        SA.keyframe_visibility(so, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
        parts.append(so)

    # 3. Curved Dark-Crimson Diaphragm Dome sitting directly beneath the heart & lungs
    bm_d, nr, nt, rings = bmesh.new(), 10, 28, []
    v_ctr = bm_d.verts.new((0.0, 0.010, 1.216))
    for ir in range(1, nr + 1):
        rr = float(ir) / float(nr)
        ring = []
        for it in range(nt):
            th = (it / float(nt)) * math.tau
            x = 0.148 * rr * math.cos(th)
            y = 0.016 + 0.082 * rr * math.sin(th)
            cupola = 0.014 * math.exp(-(((abs(x) - 0.058) / 0.042) ** 2)) * (1.0 - 0.35 * rr)
            z = 1.216 - 0.068 * (rr ** 1.75) + cupola - 0.018 * max(0.0, math.sin(th)) * rr
            ring.append(bm_d.verts.new((x, y, z)))
        rings.append(ring)
    for it in range(nt):
        itn = (it + 1) % nt
        bm_d.faces.new((v_ctr, rings[0][it], rings[0][itn]))
    for ir in range(nr - 1):
        for it in range(nt):
            itn = (it + 1) % nt
            bm_d.faces.new((rings[ir][it], rings[ir + 1][it], rings[ir + 1][itn], rings[ir][itn]))
    diaph = _finish_mesh("Thorax_Diaphragm_Dome", bm_d, mats["diaphragm"], col, parent=pivot_root)
    SA.keyframe_visibility(diaph, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
    parts.append(diaph)
    return parts


def _build_sternum_plate(
    name: str, profile: list[tuple[float, float, float]], thickness: float, bevel_m: float,
    mat: Any, col: Any, parent: Any,
) -> Any:
    """Build tapered sculpted anatomical sternum plate with jugular notch & smooth curvature."""
    bm, rows_f, rows_b, nx = bmesh.new(), [], [], 7
    for z, hw, notch in profile:
        rf, rb = [], []
        for ix in range(nx):
            s = -1.0 + 2.0 * (float(ix) / float(nx - 1))
            x = s * hw
            zz = z - notch * (1.0 - s * s)
            yb = MUSC.torso_y(x, zz, +0.007)
            crown = 0.0024 * (1.0 - s * s)
            rf.append(bm.verts.new((x, yb - 0.5 * thickness - crown, zz)))
            rb.append(bm.verts.new((x, yb + 0.5 * thickness, zz)))
        rows_f.append(rf)
        rows_b.append(rb)
    nz = len(profile)
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            bm.faces.new((rows_f[iz][ix], rows_f[iz][ix + 1], rows_f[iz + 1][ix + 1], rows_f[iz + 1][ix]))
            bm.faces.new((rows_b[iz][ix], rows_b[iz + 1][ix], rows_b[iz + 1][ix + 1], rows_b[iz][ix + 1]))
    for ix in range(nx - 1):
        bm.faces.new((rows_f[0][ix], rows_b[0][ix], rows_b[0][ix + 1], rows_f[0][ix + 1]))
        bm.faces.new((rows_f[-1][ix], rows_f[-1][ix + 1], rows_b[-1][ix + 1], rows_b[-1][ix]))
    for iz in range(nz - 1):
        bm.faces.new((rows_f[iz][0], rows_f[iz + 1][0], rows_b[iz + 1][0], rows_b[iz][0]))
        bm.faces.new((rows_f[iz][-1], rows_b[iz][-1], rows_b[iz + 1][-1], rows_f[iz + 1][-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_m, segments=3, affect="EDGES", clamp_overlap=True)
    return _finish_mesh(name, bm, mat, col, parent=parent)


def build_costal_ribs(pivot_root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build full anterior-to-posterior rib arches wrapping to spine + tapered sternum + costal cartilages."""
    prof_cu = bpy.data.curves.new("Rib_Oval_Profile_Curve", "CURVE")
    prof_cu.dimensions = "2D"
    psp = prof_cu.splines.new("POLY")
    psp.use_cyclic_u = True
    psp.points.add(17)
    for k in range(18):
        th = (k / 18.0) * math.tau
        psp.points[k].co = (0.0034 * math.cos(th), 0.0082 * math.sin(th), 0.0, 1.0)
    prof_obj = bpy.data.objects.new("Rib_Oval_Profile", prof_cu)
    prof_obj.hide_render = prof_obj.hide_viewport = True
    col.objects.link(prof_obj)

    ribs: list[Any] = []
    rib_specs = (
        (2, 1.384, 0.138, -0.078, 0.72, 0.76),
        (3, 1.344, 0.148, -0.081, 0.80, 0.82),
        (4, 1.300, 0.154, -0.082, 0.82, 0.84),
        (5, 1.254, 0.156, -0.080, 0.74, 0.78),
        (6, 1.208, 0.150, -0.078, 0.36, 0.36),
        (7, 1.164, 0.142, -0.074, 0.46, 0.46),
        (8, 1.124, 0.132, -0.068, 0.64, 0.64),
    )
    for r_idx, zc, rx, yf, a0_r, a0_l in rib_specs:
        for side, sgn, a0 in (("R", -1.0, a0_r), ("L", 1.0, a0_l)):
            pts = []
            for i in range(18):
                u = float(i) / 17.0
                ang = a0 + (2.92 - a0) * u
                taper = min(1.0, 0.62 + 2.2 * u) * min(1.0, 0.66 + 2.0 * (1.0 - u))
                pts.append((
                    sgn * rx * math.sin(ang),
                    yf + 0.088 * (1.0 - math.cos(ang)),
                    zc - 0.020 * math.sin(ang * 0.85) + 0.018 * u,
                    taper * (0.90 + 0.15 * math.sin(math.pi * u)),
                ))
            robj = _make_capped_tube(f"Rib_{r_idx}_{side}", pts, 0.0052, mats["bone_rib"], col, pivot_root, bevel_obj=prof_obj)
            SA.keyframe_visibility(robj, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
            ribs.append(robj)

    for side, sgn in (("R", -1.0), ("L", 1.0)):
        c_pts = [
            (0.0, -0.081, 1.222, 0.86),
            (sgn * 0.022, -0.080, 1.206, 0.84),
            (sgn * 0.052, -0.074, 1.182, 0.78),
            (sgn * 0.082, -0.058, 1.150, 0.64),
        ]
        cobj = _make_capped_tube(f"CostalCartilage_{side}", c_pts, 0.0046, mats["cartilage"], col, pivot_root)
        SA.keyframe_visibility(cobj, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
        ribs.append(cobj)

    manub = _build_sternum_plate(
        "Sternum_Manubrium",
        [(1.384, 0.013, 0.0), (1.396, 0.018, 0.0), (1.414, 0.025, 0.001), (1.430, 0.027, 0.003), (1.440, 0.021, 0.006)],
        0.0078, 0.0020, mats["bone_rib"], col, pivot_root,
    )
    xiph = _build_sternum_plate(
        "Sternum_Xiphoid",
        [(1.182, 0.0030, 0.0), (1.196, 0.0085, 0.0), (1.212, 0.0135, 0.0), (1.226, 0.0155, 0.0), (1.236, 0.0140, 0.0)],
        0.0072, 0.0018, mats["bone_rib"], col, pivot_root,
    )
    for so in (manub, xiph):
        SA.keyframe_visibility(so, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
        ribs.append(so)
    return ribs
