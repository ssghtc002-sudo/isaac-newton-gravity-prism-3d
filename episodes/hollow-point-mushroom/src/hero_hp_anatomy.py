"""hero_hp_anatomy.py — Sculpted Thoracic Osteology, Sternum Impact Fracture & 14 Bone Micro-Splinters (<= 290 lines).

Builds kidney-shaped thoracic vertebrae with real vertebral arches, sharper transverse/spinous processes,
fibrocartilage discs, flattened blade ribs (with anterior cutaway window on f=456..814), AND crisp radial
sternum fracture cracks + 14 aged-ivory bone micro-splinters bursting from the bullet entry at f=370.
"""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_hp_organs
import hero_hp_ragdoll as HRAG
import hollowpoint_contract as C
import studio_animation as SA

_S_THOR = 1.22  # Realistic adult thoracic cavity scale


def _finish_xray_mesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _add_lofted_closed(bm: Any, rings: list[list[Any]], p_start: Vector, p_end: Vector, mat_idx: int = 0) -> None:
    n_c = len(rings[0])
    for i in range(len(rings) - 1):
        for k in range(n_c):
            fc = bm.faces.new((rings[i][k], rings[i][(k + 1) % n_c], rings[i + 1][(k + 1) % n_c], rings[i + 1][k]))
            fc.smooth, fc.material_index = True, mat_idx
    for pt, ring, flip in ((p_start, rings[0], True), (p_end, rings[-1], False)):
        pole = bm.verts.new(pt)
        for k in range(n_c):
            fc = bm.faces.new((pole, ring[(k + 1) % n_c], ring[k]) if flip else (ring[k], ring[(k + 1) % n_c], pole))
            fc.smooth, fc.material_index = True, mat_idx


def _add_tube_spline(bm: Any, pts: list[Vector], r0: float, r1: float, n_c: int = 8, mat_idx: int = 0) -> None:
    """Loft closed anatomical bone process/arch along a 3D spine curve."""
    rings, n_p = [], len(pts)
    for i, p in enumerate(pts):
        u = i / float(max(1, n_p - 1))
        rad = C.lerp(r0, r1, u)
        t_v = (pts[min(n_p - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        ref = Vector((1.0, 0.0, 0.0)) if abs(t_v.x) < 0.8 else Vector((0.0, 0.0, 1.0))
        n_v = t_v.cross(ref).normalized()
        b_v = t_v.cross(n_v).normalized()
        rings.append([bm.verts.new(p + (n_v * math.cos(2.0 * math.pi * k / n_c) + b_v * math.sin(2.0 * math.pi * k / n_c)) * rad) for k in range(n_c)])
    _add_lofted_closed(bm, rings, pts[0], pts[-1], mat_idx=mat_idx)


def _sternum_y(z_rel: float) -> float:
    """Anatomical anterior sternum depth (local -Y) sloping smoothly backward toward upper manubrium."""
    u = C.clamp((z_rel + 0.078 * _S_THOR) / (0.160 * _S_THOR), 0.0, 1.0)
    return C.lerp(-0.084 * _S_THOR, -0.056 * _S_THOR, u ** 1.38)


def _add_rib_arc(bm: Any, rz: float, rx_w: float, ry_d: float, h_rib: float, t_rib: float, side: float, attach_sternum: bool) -> None:
    """Build flattened anatomical oval-blade rib (`height:thickness ~ 1.85:1`) with smooth floating-rib tip taper."""
    y_ant, y_post = _sternum_y(rz - 0.010 * _S_THOR), 0.075 * _S_THOR
    y_mid, ry_eff, n_u, n_c = 0.5 * (y_ant + y_post), min(ry_d, 0.5 * (y_post - y_ant)), 36, 14
    pts: list[Vector] = []
    for iu in range(n_u + 1):
        u = iu / float(n_u)
        ang = C.lerp(0.05 * math.pi, 0.965 * math.pi if attach_sternum else 0.77 * math.pi, u)
        px = side * rx_w * math.sin(ang) * (0.91 + 0.09 * math.sin(math.pi * u))
        py = y_mid + ry_eff * math.cos(ang)
        drop = (-0.017 * math.sin(math.pi * (u ** 0.85)) - 0.009 * u) * _S_THOR
        pz = rz + drop + ((0.007 * _S_THOR * ((u - 0.75) / 0.25) ** 2) if (attach_sternum and u > 0.75) else 0.0)
        if attach_sternum and u > 0.88:
            blend = C.smoothstep(0.88, 1.0, u)
            px, py = C.lerp(px, side * 0.012 * _S_THOR, blend), C.lerp(py, _sternum_y(pz), blend)
        pts.append(Vector((px, py, pz)))
    rings = []
    for iu, pt in enumerate(pts):
        u = iu / float(n_u)
        t_v, b_v = (pts[min(n_u, iu + 1)] - pts[max(0, iu - 1)]).normalized(), Vector((0.0, 0.0, 1.0))
        n_v = t_v.cross(b_v).normalized()
        taper = (1.0 - 0.16 * (u ** 2) - 0.14 * ((1.0 - u) ** 2)) if attach_sternum else ((1.0 - 0.15 * ((1.0 - u) ** 2)) * C.lerp(1.0, 0.24, C.smoothstep(0.68, 1.0, u)))
        rings.append([bm.verts.new(pt + n_v * (t_rib * taper * (1.0 - 0.10 * math.sin(2.0 * math.pi * k / n_c)) * math.cos(2.0 * math.pi * k / n_c)) + b_v * (h_rib * taper * math.sin(2.0 * math.pi * k / n_c))) for k in range(n_c)])
    end_pt = pts[-1] + (pts[-1] - pts[-2]).normalized() * (0.002 * _S_THOR if not attach_sternum else 0.0)
    _add_lofted_closed(bm, rings, pts[0], end_pt, mat_idx=0)


def _add_thoracic_vertebra(bm: Any, zc: float, y_sp: float, s: float, add_disc: bool, w_sc: float = 1.0, seed: float = 0.0) -> None:
    """Sculpted kidney-shaped vertebra with organic cortical striations, neural arch, sharp processes & fibrocartilage disc."""
    n_c, v_rings, ws = 24, [], w_sc * s
    for kz, rx_s, ry_s in ((-0.0098, 0.0168, 0.0135), (-0.0066, 0.0132, 0.0108), (0.0, 0.0121, 0.0099), (0.0066, 0.0132, 0.0108), (0.0098, 0.0168, 0.0135)):
        ring = []
        for k in range(n_c):
            th = 2.0 * math.pi * k / n_c
            post_indent, ant_keel = 1.0 - 0.18 * (max(0.0, math.sin(th)) ** 2.2), 1.0 + 0.08 * (max(0.0, -math.sin(th)) ** 3.0)
            ridge = 1.0 + 0.030 * math.sin(7.0 * th + seed) * (1.0 - 0.35 * abs(kz) / 0.010) + 0.018 * math.cos(13.0 * th - kz * 180.0 + seed)
            foramen = 1.0 - 0.045 * math.exp(-((kz / 0.0032) ** 2)) * (max(0.0, -math.sin(th)) ** 6.0)
            ring.append(bm.verts.new((rx_s * ws * ridge * math.cos(th), y_sp + ry_s * ws * post_indent * ant_keel * ridge * foramen * math.sin(th), zc + kz * s * (0.92 + 0.08 * w_sc))))
        v_rings.append(ring)
    _add_lofted_closed(bm, v_rings, Vector((0.0, y_sp, zc - 0.0102 * s)), Vector((0.0, y_sp, zc + 0.0102 * s)), mat_idx=0)
    for side in (-1.0, 1.0):
        _add_tube_spline(bm, [Vector((side * 0.0105 * ws, y_sp + 0.0075 * ws, zc + 0.0025 * s)), Vector((side * 0.0115 * ws, y_sp + 0.0165 * ws, zc + 0.0010 * s)), Vector((side * 0.0075 * ws, y_sp + 0.0225 * ws, zc - 0.0025 * s)), Vector((0.0, y_sp + 0.0245 * ws, zc - 0.0055 * s))], 0.0038 * ws, 0.0027 * ws, n_c=8, mat_idx=0)
        _add_tube_spline(bm, [Vector((side * 0.0110 * ws, y_sp + 0.0135 * ws, zc + 0.0018 * s)), Vector((side * 0.0205 * ws, y_sp + 0.0195 * ws, zc + 0.0004 * s)), Vector((side * 0.0305 * ws, y_sp + 0.0238 * ws, zc - 0.0018 * s))], 0.0039 * ws, 0.0015 * ws, n_c=8, mat_idx=0)
    _add_tube_spline(bm, [Vector((0.0, y_sp + 0.0220 * ws, zc - 0.0020 * s)), Vector((0.0, y_sp + 0.0310 * ws, zc - 0.0090 * s)), Vector((0.0, y_sp + 0.0385 * ws, zc - 0.0175 * s))], 0.0037 * ws, 0.0012 * ws, n_c=8, mat_idx=0)
    if add_disc:
        zd = zc + 0.01475 * s
        d_rings = [[bm.verts.new((rx_d * ws * math.cos(2.0 * math.pi * k / n_c), y_sp + ry_d * ws * (1.0 - 0.16 * max(0.0, math.sin(2.0 * math.pi * k / n_c)) ** 2.2) * math.sin(2.0 * math.pi * k / n_c), zd + kz * s)) for k in range(n_c)] for kz, rx_d, ry_d in ((-0.0044, 0.0144, 0.0114), (0.0, 0.0151, 0.0120), (0.0044, 0.0144, 0.0114))]
        _add_lofted_closed(bm, d_rings, Vector((0.0, y_sp, zd - 0.0046 * s)), Vector((0.0, y_sp, zd + 0.0046 * s)), mat_idx=1)


def _add_contoured_sternum(bm: Any, s: float) -> None:
    """Anatomical contoured sternum: hexagonal manubrium + jugular notch + Angle of Louis + scalloped costal notches."""
    # (z_rel, half_width, half_thick, angle_of_louis_bump, jugular_dip)
    st_profile = (
        ( 0.084 * s, 0.0240 * s, 0.0048 * s, 0.0,     0.0045 * s),
        ( 0.072 * s, 0.0272 * s, 0.0054 * s, 0.0,     0.0015 * s),
        ( 0.056 * s, 0.0195 * s, 0.0050 * s, 0.0012 * s, 0.0),
        ( 0.048 * s, 0.0168 * s, 0.0052 * s, 0.0018 * s, 0.0),
        ( 0.036 * s, 0.0182 * s, 0.0048 * s, 0.0005 * s, 0.0),
        ( 0.022 * s, 0.0164 * s, 0.0046 * s, 0.0,     0.0),
        ( 0.008 * s, 0.0184 * s, 0.0046 * s, 0.0,     0.0),
        (-0.008 * s, 0.0158 * s, 0.0044 * s, 0.0,     0.0),
        (-0.022 * s, 0.0172 * s, 0.0042 * s, 0.0,     0.0),
        (-0.038 * s, 0.0138 * s, 0.0038 * s, 0.0,     0.0),
        (-0.054 * s, 0.0096 * s, 0.0032 * s, 0.0,     0.0),
        (-0.068 * s, 0.0048 * s, 0.0022 * s, 0.0,     0.0),
        (-0.080 * s, 0.0018 * s, 0.0014 * s, 0.0,     0.0),
    )
    n_c, st_rings = 24, []
    for zs, wx, ty, louis, jug in st_profile:
        ring = []
        for k in range(n_c):
            th = 2.0 * math.pi * k / n_c
            ct, st = math.cos(th), math.sin(th)
            # Flattened beveled anterior/posterior slab (`|sin|^0.72` creates crisp beveled cortical borders!)
            bevel_y = math.copysign(abs(st) ** 0.72, st)
            ant_arch = -0.0012 * s * (ct * ct) if st < 0 else 0.0
            louis_off = -louis * max(0.0, -st)
            z_eff = zs - jug * math.exp(-((ct / 0.45) ** 2))
            ring.append(bm.verts.new((wx * ct, _sternum_y(z_eff) + ty * bevel_y + ant_arch + louis_off, z_eff)))
        st_rings.append(ring)
    _add_lofted_closed(bm, st_rings, Vector((0.0, _sternum_y(0.080 * s), 0.079 * s)), Vector((0.0, _sternum_y(-0.082 * s), -0.082 * s)), mat_idx=0)


def _build_clavicles(col: Any, mats: dict[str, Any], xray_root: Any) -> Any:
    """Anatomical S-curved left & right clavicles joining manubrium clavicular notches to shoulders (continuous f=910 frame!)."""
    bm, s = bmesh.new(), _S_THOR
    y_man = _sternum_y(0.082 * s) + 0.002 * s
    for side in (-1.0, 1.0):
        pts, n_u, n_c = [], 20, 12
        for i in range(n_u + 1):
            u = i / float(n_u)
            px = side * C.lerp(0.015 * s, 0.116 * s, u)
            # Classic anatomical S-curve: medial 2/3 sweeps anteriorly (-Y), lateral 1/3 sweeps posteriorly (+Y) to acromion
            py = y_man - 0.014 * s * math.sin(math.pi * min(1.0, u / 0.65)) + 0.068 * s * (u ** 1.65)
            pz = (0.076 + 0.010 * u + 0.003 * math.sin(math.pi * u)) * s
            pts.append(Vector((px, py, pz)))
        rings = []
        for i, pt in enumerate(pts):
            u = i / float(n_u)
            t_v = (pts[min(n_u, i + 1)] - pts[max(0, i - 1)]).normalized()
            up_v = Vector((0.0, 0.0, 1.0))
            n_v = t_v.cross(up_v).normalized()
            b_v = n_v.cross(t_v).normalized()
            # Thicker sternal head, slender midshaft, flattened acromial blade
            r_ap = (0.0064 * (1.0 - u) ** 2 + 0.0044 * 2.0 * u * (1.0 - u) + 0.0068 * (u ** 2)) * s
            r_si = (0.0062 * (1.0 - u) ** 2 + 0.0042 * 2.0 * u * (1.0 - u) + 0.0034 * (u ** 2)) * s
            rings.append([bm.verts.new(pt + n_v * (r_ap * math.cos(2.0 * math.pi * k / n_c)) + b_v * (r_si * math.sin(2.0 * math.pi * k / n_c))) for k in range(n_c)])
        _add_lofted_closed(bm, rings, pts[0], pts[-1], mat_idx=0)
    clav_obj = _finish_xray_mesh("Actor_XRay_Clavicles", bm, (mats.get("xray_bone"),), col, xray_root)
    return clav_obj


def _build_anatomical_ribcage_and_spine(col: Any, mats: dict[str, Any], xray_root: Any) -> tuple[Any, Any, Any]:
    """Build aged-ivory sculpted thoracic/cervical spine, contoured sternum, clavicles & flattened blade ribs."""
    bm_base, bm_front = bmesh.new(), bmesh.new()
    s, y_sp = _S_THOR, 0.076 * _S_THOR
    # 7 thoracic vertebrae (T2..T8) cleanly seated inside jacket collar (world Z <= 1.491m, ZERO neck poke-out!)
    for iv in range(7):
        zc = (-0.092 + iv * 0.0292) * s
        w_sc = 1.0 if iv <= 5 else 0.94
        _add_thoracic_vertebra(bm_base, zc, y_sp, s, add_disc=(iv < 6), w_sc=w_sc, seed=iv * 1.7)

    _add_contoured_sternum(bm_base, s)

    rib_specs = (
        ( 0.076 * s, 0.086 * s, 0.068 * s, 0.0056 * s, 0.0030 * s, True,  False),
        ( 0.052 * s, 0.097 * s, 0.076 * s, 0.0062 * s, 0.0033 * s, True,  True),
        ( 0.025 * s, 0.102 * s, 0.081 * s, 0.0064 * s, 0.0034 * s, True,  True),
        (-0.004 * s, 0.103 * s, 0.082 * s, 0.0064 * s, 0.0034 * s, True,  True),
        (-0.034 * s, 0.100 * s, 0.079 * s, 0.0060 * s, 0.0032 * s, True,  True),
        (-0.068 * s, 0.091 * s, 0.073 * s, 0.0054 * s, 0.0029 * s, False, False),
    )
    for rz, rx_w, ry_d, h_rib, t_rib, attach_st, is_cutaway in rib_specs:
        _add_rib_arc(bm_base, rz, rx_w, ry_d, h_rib, t_rib, side=-1.0, attach_sternum=attach_st)
        _add_rib_arc(bm_front if is_cutaway else bm_base, rz, rx_w, ry_d, h_rib, t_rib, side=1.0, attach_sternum=attach_st)

    mat_bone, mat_cart = mats.get("xray_bone"), mats.get("xray_cartilage") or mats.get("xray_bone")
    base_obj = _finish_xray_mesh("Actor_XRay_Ribcage", bm_base, (mat_bone, mat_cart), col, xray_root)
    front_obj = _finish_xray_mesh("Actor_XRay_Ribcage_FrontWindow", bm_front, (mat_bone,), col, xray_root)
    clav_obj = _build_clavicles(col, mats, xray_root)
    return base_obj, front_obj, clav_obj


def _build_sternum_fracture_burst(col: Any, mats: dict[str, Any], xray_root: Any, hero_parent: Any) -> tuple[Any, list[Any]]:
    """3D recessed beveled sternum impact fracture crater with reddish-brown spongy marrow + 18 jagged bone micro-splinters."""
    tf = C.TOTAL_FRAMES
    hx, hz = -0.005, 0.009
    bm_c = bmesh.new()
    # 1. Recessed 3D impact crater bowl (mat 0 = chipped ivory bevel rim, mat 1 = recessed dark reddish-brown spongy marrow!)
    n_c = 20
    crater_rings = []
    for rad, dy_off, is_lip in ((0.0115, -0.0054, True), (0.0092, -0.0068, True), (0.0068, -0.0032, False), (0.0034, -0.0014, False)):
        ring = []
        for k in range(n_c):
            th = 2.0 * math.pi * k / n_c
            jag = 1.0 + 0.22 * math.sin(5.0 * th + 0.4) + 0.14 * math.cos(9.0 * th - 0.8)
            px = C.clamp(hx + rad * jag * math.cos(th), -0.019, 0.019)
            pz = hz + rad * jag * 1.15 * math.sin(th)
            ring.append(bm_c.verts.new((px, _sternum_y(pz) + dy_off, pz)))
        crater_rings.append((ring, 0 if is_lip else 1))
    for i in range(len(crater_rings) - 1):
        r0, r1, mi = crater_rings[i][0], crater_rings[i + 1][0], crater_rings[i + 1][1]
        for k in range(n_c):
            fc = bm_c.faces.new((r0[k], r0[(k + 1) % n_c], r1[(k + 1) % n_c], r1[k]))
            fc.smooth, fc.material_index = True, mi
    pole = bm_c.verts.new((hx, _sternum_y(hz) - 0.0010, hz))
    for k in range(n_c):
        fc = bm_c.faces.new((crater_rings[-1][0][k], crater_rings[-1][0][(k + 1) % n_c], pole))
        fc.smooth, fc.material_index = True, 1

    # 2. 7 beveled 3D jagged radiating fracture clefts showing spongy marrow interior + raised cortical edges
    for i in range(7):
        ang = math.radians(i * (360.0 / 7.0) + 14.0 * math.sin(i * 2.1))
        length = 0.016 + 0.013 * ((i * 5) % 4) / 3.0
        pts_m, pts_l, pts_r = [], [], []
        for step in range(8):
            u = step / 7.0
            jag = 0.0016 * math.sin(step * 2.9 + i) * math.sin(math.pi * u)
            dx = (0.005 + length * u) * math.cos(ang) - jag * math.sin(ang)
            dz = (0.005 + length * u) * math.sin(ang) + jag * math.cos(ang)
            w_half = C.lerp(0.0015, 0.00018, u ** 0.85)
            nx, nz = -math.sin(ang) * w_half, math.cos(ang) * w_half
            px, pz = C.clamp(hx + dx, -0.019, 0.019), hz + dz
            ys = _sternum_y(pz)
            pts_m.append(bm_c.verts.new((px, ys - 0.0036, pz)))
            pts_l.append(bm_c.verts.new((C.clamp(px + nx, -0.020, 0.020), ys - 0.0058, pz + nz)))
            pts_r.append(bm_c.verts.new((C.clamp(px - nx, -0.020, 0.020), ys - 0.0058, pz - nz)))
        for step in range(7):
            for quad in ((pts_l[step], pts_m[step], pts_m[step + 1], pts_l[step + 1]), (pts_m[step], pts_r[step], pts_r[step + 1], pts_m[step + 1])):
                fc = bm_c.faces.new(quad)
                fc.smooth, fc.material_index = False, 1

    m_bone, m_marrow = mats.get("xray_bone"), mats.get("bone_marrow") or mats.get("bone_crack")
    cracks = _finish_xray_mesh("Actor_Sternum_Fracture_Crater", bm_c, (m_bone, m_marrow), col, xray_root)
    for f in (352, 358, 366, 370, 382, tf):
        sc = max(0.08, C.smoothstep(352.0, 370.0, float(f)))
        cracks.scale = (sc, 1.0, sc)
        cracks.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(cracks, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(cracks, [(352, 814)], total_frames=tf)

    # 3. 18 sharp jagged angular aged-ivory bone micro-splinters bursting right from sternum impact @ f=370
    splinters, entry_w = [], Vector((0.068, C.BORE_Y, C.BORE_Z))
    for i in range(18):
        bm_s = bmesh.new()
        l_s = 0.0042 + 0.0040 * ((i * 3) % 5) / 4.0
        w_s = 0.0014 + 0.0011 * ((i * 7) % 4) / 3.0
        t_s = 0.0006 + 0.0005 * ((i * 5) % 3) / 2.0
        # Sharp asymmetric chipped bone shard prism (ZERO rounded beans!)
        vs = [
            bm_s.verts.new((-l_s, -w_s * 0.4, -t_s)), bm_s.verts.new((-l_s * 0.6, w_s, -t_s * 0.5)),
            bm_s.verts.new((l_s, 0.0, 0.0)), bm_s.verts.new((-l_s * 0.2, -w_s * 0.8, t_s)),
            bm_s.verts.new((0.0, w_s * 0.5, t_s * 0.8)),
        ]
        bmesh.ops.convex_hull(bm_s, input=vs)
        so = _finish_xray_mesh(f"VFX_Sternum_Splinter_{i:02d}", bm_s, (m_bone,), col, hero_parent)
        for p in so.data.polygons:
            p.use_smooth = False
        phi, cone, spd = (i * 2.39996 + 0.35) % (2.0 * math.pi), 0.22 + 0.74 * ((i * 5) % 7) / 6.0, 0.14 + 0.20 * ((i * 3) % 6) / 5.0
        v_dir = Vector(((-0.55 if i % 3 == 0 else 0.72) * math.cos(cone * 0.45) * spd, (-0.35 + 0.85 * math.cos(phi)) * math.sin(cone) * spd, math.sin(phi) * math.sin(cone) * spd))
        for f in (356, 362, 370, 382, 402, 428):
            dt, sc = max(0.0, (f - 356.0) / 60.0), max(0.15, (1.0 - (f - 356.0) / 76.0) ** 0.75)
            p = entry_w + Vector((0.0, 0.004 * math.cos(phi), 0.004 * math.sin(phi))) + v_dir * (0.035 + 0.85 * dt) + Vector((0.0, 0.0, -0.12 * dt * dt))
            so.location, so.rotation_euler, so.scale = tuple(p), (phi + 9.0 * dt, 6.5 * dt + i * 0.4, 5.0 * dt), (sc, sc, sc)
            for attr in ("location", "rotation_euler", "scale"):
                so.keyframe_insert(attr, frame=f)
        SA.set_fcurve_interp(so, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(so, [(356, 428)], total_frames=tf)
        splinters.append(so)
    return cracks, splinters


def _build_thoracic_cavity_backdrop(col: Any, mats: dict[str, Any], xray_root: Any) -> Any:
    """Curved dark-maroon parietal pleura posterior wall behind ribs/spine on f=340..825 (ZERO black cavity void!)."""
    bm, nu, nv, r_wall = bmesh.new(), 24, 20, 0.158 * _S_THOR
    grid = [[bm.verts.new(((r_wall + 0.004 * math.sin(24.0 * C.lerp(-0.195, 0.195, iv / float(nv)))) * math.cos(math.radians(C.lerp(66.0, 222.0, iu / float(nu)))), (r_wall + 0.004 * math.sin(24.0 * C.lerp(-0.195, 0.195, iv / float(nv)))) * math.sin(math.radians(C.lerp(66.0, 222.0, iu / float(nu)))), C.lerp(-0.195, 0.195, iv / float(nv)))) for iu in range(nu + 1)] for iv in range(nv + 1)]
    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])).smooth = True
    obj = _finish_xray_mesh("Actor_XRay_Thoracic_Backdrop", bm, (mats.get("thoracic_pleura_backdrop"),), col, xray_root)
    SA.keyframe_visibility(obj, [(340, 814)], total_frames=C.TOTAL_FRAMES)
    return obj


def build_xray_internal_anatomy(col: Any, mats: dict[str, Any], parent: Any, arm: Any = None) -> dict[str, Any]:
    """Assemble bone-locked aged-ivory ribcage/spine/clavicles, pleura backdrop, sternum crater & NIH organs (hidden @856)."""
    xray_root = bpy.data.objects.new("Actor_XRay_Anatomy_Root", None)
    xray_root.empty_display_type, xray_root.empty_display_size = "PLAIN_AXES", 0.03
    yaw_r = math.radians(C.ACTOR_YAW_DEG)
    back_dx, back_dy = -math.sin(yaw_r), math.cos(yaw_r)
    rec540 = C.actor_recoil_t(540.0)
    xray_root.location = (C.XRAY_CENTER[0] + back_dx * (0.022 * rec540), C.XRAY_CENTER[1] + back_dy * (0.022 * rec540), C.XRAY_CENTER[2] - 0.010 * rec540)
    xray_root.rotation_euler, xray_root.parent = Euler((0.0, 0.0, yaw_r), "XYZ"), parent
    col.objects.link(xray_root)
    if arm is not None:
        HRAG.lock_object_to_thorax_bone(xray_root, arm, ref_frame=540)
    bones_base, bones_front, clavicles = _build_anatomical_ribcage_and_spine(col, mats, xray_root)
    for obj in (bones_base, bones_front, clavicles):
        for f in (285, 295, 325, 355, 855):
            s = max(0.05, C.smoothstep(285.0, 355.0, float(f)))
            obj.scale = (s, s, s); obj.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(bones_base, [(286, 814)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(clavicles, [(286, 814)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(bones_front, [(286, 455)], total_frames=C.TOTAL_FRAMES)
    backdrop = _build_thoracic_cavity_backdrop(col, mats, xray_root)
    cracks, splinters = _build_sternum_fracture_burst(col, mats, xray_root, parent)
    organs = hero_hp_organs.build_nih_xray_organs(col, mats, xray_root, parent)
    return {"xray_root": xray_root, "ribcage": bones_base, "ribcage_front": bones_front, "clavicles": clavicles, "thoracic_backdrop": backdrop, "sternum_cracks": cracks, "sternum_splinters": splinters, **organs}
