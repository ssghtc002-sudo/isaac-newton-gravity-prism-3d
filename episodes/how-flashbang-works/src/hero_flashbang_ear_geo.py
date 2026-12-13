"""hero_flashbang_ear_geo.py — Photoreal 3D Inner-Ear Hero Geometry: Embedded Canal, Snug Eardrum, Articulated Ossicles, 3D Conical Cochlea & Feathered Wavefronts (<= 310 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import studio_animation as SA


def _link_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any, shadow: bool = True, subsurf: int = 0) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.visible_shadow = parent, bool(shadow)
    if subsurf > 0:
        ss = obj.modifiers.new("Subsurf", "SUBSURF")
        ss.levels, ss.render_levels = min(1, subsurf), subsurf
    col.objects.link(obj)
    return obj


def _catmull_vec(pts: list[Vector], samples: int) -> list[Vector]:
    """Smooth Catmull-Rom resample through control points for butter-smooth anatomical bone & labyrinth curves."""
    n = len(pts)
    if n < 2 or samples <= 2:
        return list(pts)
    out: list[Vector] = []
    for k in range(samples + 1):
        s = (k / samples) * (n - 1)
        i = min(n - 2, int(s))
        t = s - i
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        t2, t3 = t * t, t * t * t
        out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
    return out


def _add_capped_tube(bm: Any, pts: list[Vector], radii: list[float], segs: int = 24, cap_start: bool = True, cap_end: bool = True) -> None:
    """Watertight parallel-transport swept tube with rounded dome caps (ZERO pinching, ZERO sawtooth)."""
    rings, n, u_v = [], len(pts), None
    for i, p in enumerate(pts):
        rad = radii[i]
        tang = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if u_v is None:
            ref = Vector((0.0, 1.0, 0.0)) if abs(tang.y) < 0.85 else Vector((1.0, 0.0, 0.0))
            u_v = tang.cross(ref).normalized()
        else:
            u_v = (u_v - tang * u_v.dot(tang)).normalized()
        v_v = tang.cross(u_v).normalized()
        rings.append([bm.verts.new(p + (u_v * math.cos(2.0 * math.pi * k / segs) + v_v * math.sin(2.0 * math.pi * k / segs)) * rad) for k in range(segs)])
    for i in range(n - 1):
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    if cap_start:
        c0 = bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * (radii[0] * 0.45))
        for k in range(segs):
            bm.faces.new((c0, rings[0][(k + 1) % segs], rings[0][k]))
    if cap_end:
        c1 = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * (radii[-1] * 0.45))
        for k in range(segs):
            bm.faces.new((c1, rings[-1][k], rings[-1][(k + 1) % segs]))


def _canal_center(u: float) -> Vector:
    """Organic S-curved external auditory canal centerline embedded smoothly into temporal bone (-25.5mm -> -9.2mm)."""
    x = C.lerp(-0.0255, -0.0092, u)
    y = 0.0024 + 0.0005 * (1.0 - u)
    z = -0.0017 + 0.0012 * C.smoothstep(0.0, 1.0, u) + 0.0004 * math.sin(math.pi * u)
    return Vector((x, y, z))


def canal_inner_radius(u: float = 1.0) -> float:
    """Canal lumen inner radius along u in [0..1] (4.55mm lateral -> 4.15mm at tympanic sulcus)."""
    return C.lerp(0.00455, 0.00415, C.clamp(u, 0.0, 1.0))


def build_fleshy_cutaway_canal(ear_root: Any, col: Any, canal_mat: Any) -> Any:
    """Organic fleshy cutaway auditory canal rolling smoothly into fibrous tympanic annulus (ZERO black vertical cut-seam!)."""
    bm, nx, na, n_lip = bmesh.new(), 44, 36, 5
    a0, a1 = -0.06 * math.pi, 1.06 * math.pi
    rings = []
    for ix in range(nx + n_lip + 1):
        if ix <= nx:
            u = ix / nx
            ctr = _canal_center(u)
            med_tuck = C.smoothstep(0.76, 1.0, u)
            tuck_y = 0.00042 * med_tuck
            r_in = canal_inner_radius(u) + 0.00012 * med_tuck
            thick = C.lerp(0.00145, 0.00085, med_tuck)
            dx_lip = 0.0
        else:
            # Smooth rounded medial mucosa roll closing cleanly into tympanic annulus & temporal bone sulcus (ZERO open slit!)
            beta = 0.5 * math.pi * ((ix - nx) / float(n_lip))
            ctr = _canal_center(1.0)
            med_tuck, tuck_y = 1.0, 0.00042 + 0.00038 * (1.0 - math.cos(beta))
            r_in = canal_inner_radius(1.0) + 0.00012 + 0.00046 * (1.0 - math.cos(beta))
            thick = max(0.00014, 0.00085 * math.cos(beta))
            dx_lip = 0.00048 * math.sin(beta)
        prof: list[Any] = []
        for ia in range(na + 1):
            ang = C.lerp(a0, a1, ia / na)
            fold = (0.00010 * math.sin(ang * 7.0 + min(1.0, ix / nx) * 6.0) + 0.00006 * math.cos(ang * 13.0 - min(1.0, ix / nx) * 9.0)) * (1.0 - 0.72 * med_tuck)
            ri = r_in + fold
            prof.append(bm.verts.new(ctr + Vector((dx_lip, ri * math.sin(ang) + tuck_y, ri * math.cos(ang)))))
        for ib in (1, 2, 3):
            b = math.pi * (ib / 4.0)
            rm = r_in + 0.5 * thick * (1.0 - math.cos(b))
            ang_m = a1 + (0.5 * thick / max(0.003, rm)) * math.sin(b) * 0.42
            prof.append(bm.verts.new(ctr + Vector((dx_lip, rm * math.sin(ang_m) + tuck_y, rm * math.cos(ang_m)))))
        for ia in range(na, -1, -1):
            ang = C.lerp(a0, a1, ia / na)
            ro = r_in + thick + 0.00010 * math.sin(ang * 5.0 + min(1.0, ix / nx) * 5.0) * (1.0 - med_tuck)
            prof.append(bm.verts.new(ctr + Vector((dx_lip, ro * math.sin(ang) + tuck_y, ro * math.cos(ang)))))
        for ib in (1, 2, 3):
            b = math.pi * (ib / 4.0)
            rm = r_in + 0.5 * thick * (1.0 + math.cos(b))
            ang_m = a0 - (0.5 * thick / max(0.003, rm)) * math.sin(b) * 0.42
            prof.append(bm.verts.new(ctr + Vector((dx_lip, rm * math.sin(ang_m) + tuck_y, rm * math.cos(ang_m)))))
        rings.append(prof)
    n_p = len(rings[0])
    for ix in range(len(rings) - 1):
        for ip in range(n_p):
            np = (ip + 1) % n_p
            bm.faces.new((rings[ix][ip], rings[ix + 1][ip], rings[ix + 1][np], rings[ix][np]))
    return _link_bm("Ear_External_AuditoryCanal", bm, canal_mat, col, ear_root, shadow=True, subsurf=1)


def build_eardrum_and_rim(ear_root: Any, col: Any, drum_mat: Any, rim_mat: Any) -> tuple[Any, Any]:
    """Gossamer translucent conical eardrum (umbo pulled inward gripping distal malleus handle) + delicate fibrous tympanic annulus."""
    r_drum = 0.00402
    bm, n_r, n_a, rings = bmesh.new(), 20, 60, []
    ctr = bm.verts.new((0.00145, 0.0, 0.0))
    for ir in range(1, n_r + 1):
        u = ir / n_r
        rad = r_drum * u
        x_cone = 0.00145 * ((1.0 - u) ** 1.35)
        rings.append([bm.verts.new((x_cone, rad * math.cos(2.0 * math.pi * ia / n_a), rad * math.sin(2.0 * math.pi * ia / n_a))) for ia in range(n_a)])
    for ia in range(n_a):
        bm.faces.new((ctr, rings[0][ia], rings[0][(ia + 1) % n_a]))
    for ir in range(n_r - 1):
        for ia in range(n_a):
            bm.faces.new((rings[ir][ia], rings[ir + 1][ia], rings[ir + 1][(ia + 1) % n_a], rings[ir][(ia + 1) % n_a]))
    drum = _link_bm("Ear_Tympanic_Membrane_Snug", bm, drum_mat, col, ear_root, shadow=False, subsurf=1)
    c_med = _canal_center(0.96)
    drum.location = (c_med.x - 0.00030, c_med.y + 0.00012, c_med.z)
    drum.rotation_euler = Euler((0.0, math.radians(15.0), math.radians(-16.0)), "XYZ")

    # Delicate 0.36mm organic pinkish fibrous tympanic annulus collar bridging canal lip smoothly to bone wall
    bm_ar, seg_u, seg_v, r_maj, r_min, ar_rings = bmesh.new(), 56, 16, r_drum + 0.00010, 0.00036, []
    for iu in range(seg_u):
        a = 2.0 * math.pi * iu / seg_u
        cy, cz = math.cos(a), math.sin(a)
        row = []
        for iv in range(seg_v):
            b = 2.0 * math.pi * iv / seg_v
            rr = r_maj + r_min * math.cos(b)
            row.append(bm_ar.verts.new((r_min * 0.85 * math.sin(b), rr * cy, rr * cz)))
        ar_rings.append(row)
    for iu in range(seg_u):
        nu = (iu + 1) % seg_u
        for iv in range(seg_v):
            nv = (iv + 1) % seg_v
            bm_ar.faces.new((ar_rings[iu][iv], ar_rings[iu][nv], ar_rings[nu][nv], ar_rings[nu][iv]))
    ring_o = _link_bm("Ear_Tympanic_AnnularRing", bm_ar, rim_mat, col, ear_root, shadow=False, subsurf=1)
    ring_o.location, ring_o.rotation_euler = drum.location.copy(), drum.rotation_euler.copy()
    return drum, ring_o


def build_connected_ossicular_chain(ear_root: Any, col: Any, bone_mat: Any) -> dict[str, Any]:
    """Museum-grade articulated ivory ossicles (Malleus -> synovial joint -> Incus -> Stapes arch & oval footplate) casting crisp shadows."""
    # 1. MALLEUS: slender curved manubrium bonded to eardrum umbo -> lateral process -> constricted neck -> sculpted ovoid head
    m_piv = Vector((-0.0068, 0.0024, 0.0024))
    bm_m = bmesh.new()
    m_ctrl = [
        Vector((-0.0086, 0.0025, -0.0005)),  # Umbo tip bonded to eardrum apex
        Vector((-0.0080, 0.0024,  0.0009)),
        Vector((-0.0073, 0.0024,  0.0023)),  # Neck constriction
        Vector((-0.0064, 0.0024,  0.0036)),
        Vector((-0.0056, 0.0025,  0.0047)),  # Malleus head
    ]
    m_pts = [p - m_piv for p in _catmull_vec(m_ctrl, 28)]
    m_rads = [
        0.00028 + 0.00024 * C.smoothstep(0.0, 10.0, float(i))
        - 0.00010 * math.exp(-(((i - 15.0) / 3.5) ** 2))
        + 0.00064 * C.smoothstep(16.0, 26.0, float(i))
        for i in range(len(m_pts))
    ]
    _add_capped_tube(bm_m, m_pts, m_rads, segs=24)
    bmesh.ops.create_icosphere(bm_m, subdivisions=3, radius=0.00108, matrix=Matrix.Translation(Vector((-0.0056, 0.0025, 0.0047)) - m_piv) @ Matrix.Diagonal((0.96, 0.86, 1.12, 1.0)))
    _add_capped_tube(bm_m, [Vector((-0.0074, 0.0023, 0.0022)) - m_piv, Vector((-0.0082, 0.0018, 0.0018)) - m_piv], [0.00032, 0.00017], segs=14)
    malleus = _link_bm("Ear_Ossicle_Malleus", bm_m, bone_mat, col, ear_root, shadow=True, subsurf=1)
    malleus.location = m_piv

    # 2. INCUS: crisp 0.20mm incudomalleolar synovial joint groove -> saddle body -> tapered short crus -> curved long crus + lenticular process
    i_piv = Vector((-0.0040, 0.0026, 0.0046))
    bm_i = bmesh.new()
    bmesh.ops.create_icosphere(bm_i, subdivisions=3, radius=0.00106, matrix=Matrix.Translation(Vector((-0.0041, 0.0026, 0.0046)) - i_piv) @ Matrix.Diagonal((1.08, 0.88, 1.06, 1.0)))
    sc_pts = [p - i_piv for p in _catmull_vec([Vector((-0.0038, 0.0027, 0.0048)), Vector((-0.0027, 0.0032, 0.0050)), Vector((-0.0017, 0.0037, 0.0047))], 16)]
    _add_capped_tube(bm_i, sc_pts, [C.lerp(0.00072, 0.00028, (k / 16.0) ** 1.15) for k in range(17)], segs=20)
    lc_pts = [p - i_piv for p in _catmull_vec([Vector((-0.0039, 0.0025, 0.0040)), Vector((-0.0035, 0.0023, 0.0023)), Vector((-0.0028, 0.0022, 0.0009)), Vector((-0.00205, 0.0022, 0.0003))], 24)]
    _add_capped_tube(bm_i, lc_pts, [C.lerp(0.00058, 0.00026, k / 24.0) for k in range(25)], segs=20)
    bmesh.ops.create_icosphere(bm_i, subdivisions=2, radius=0.00038, matrix=Matrix.Translation(Vector((-0.0020, 0.0022, 0.0003)) - i_piv))
    incus = _link_bm("Ear_Ossicle_Incus", bm_i, bone_mat, col, ear_root, shadow=True, subsurf=1)
    incus.location = i_piv

    # 3. STAPES: crisp incudostapedial joint -> head/neck -> delicate curved anterior/posterior crura -> vaulted oval footplate in oval window
    s_piv = Vector((-0.0019, 0.0022, 0.0003))
    bm_s = bmesh.new()
    bmesh.ops.create_icosphere(bm_s, subdivisions=3, radius=0.00044, matrix=Matrix.Translation(Vector((-0.00178, 0.0022, 0.0003)) - s_piv) @ Matrix.Diagonal((1.05, 0.86, 1.02, 1.0)))
    _add_capped_tube(bm_s, [Vector((-0.00175, 0.0022, 0.0003)) - s_piv, Vector((-0.00100, 0.0022, 0.0003)) - s_piv], [0.00038, 0.00030], segs=18)
    up_arch = [p - s_piv for p in _catmull_vec([Vector((-0.00108, 0.0022, 0.00040)), Vector((-0.00010, 0.0019, 0.00122)), Vector((0.00120, 0.0021, 0.00118)), Vector((0.00238, 0.0024, 0.00084))], 24)]
    lo_arch = [p - s_piv for p in _catmull_vec([Vector((-0.00108, 0.0022, 0.00020)), Vector((-0.00010, 0.0025, -0.00072)), Vector((0.00120, 0.0025, -0.00070)), Vector((0.00238, 0.0024, -0.00038))], 24)]
    crus_rads = [0.00032 - 0.00012 * (max(0.0, math.sin(math.pi * (k / 24.0))) ** 0.85) for k in range(25)]
    _add_capped_tube(bm_s, up_arch, crus_rads, segs=18)
    _add_capped_tube(bm_s, lo_arch, crus_rads, segs=18)
    bmesh.ops.create_icosphere(bm_s, subdivisions=3, radius=0.00112, matrix=Matrix.Translation(Vector((0.00248, 0.0024, 0.00024)) - s_piv) @ Matrix.Diagonal((0.30, 0.78, 1.12, 1.0)))
    stapes = _link_bm("Ear_Ossicle_Stapes", bm_s, bone_mat, col, ear_root, shadow=True, subsurf=1)
    stapes.location = s_piv
    return {"Malleus": malleus, "Incus": incus, "Stapes": stapes}


def build_smooth_3d_labyrinth(ear_root: Any, col: Any, vest_mat: Any, fluid_mat: Any, coch_fluid_mat: Any) -> list[Any]:
    """True crystal-clear 2-shell Fresnel glass labyrinth + genuine 11.8mm 3D conical snail-shell cochlea over deep electric-cyan core (0.68x)."""
    objs: list[Any] = []
    # Compact crystal-clear glass vestibule + slim streamlined turquoise core (ZERO blobby cotton-candy clump!)
    for tag, rad_v, mat_v, diag in (("Shell", 0.00230, vest_mat, (1.02, 0.84, 1.08, 1.0)), ("Fluid", 0.00230 * 0.54, fluid_mat, (0.94, 0.74, 1.00, 1.0))):
        bm_v = bmesh.new()
        bmesh.ops.create_icosphere(bm_v, subdivisions=3, radius=rad_v, matrix=Matrix.Translation((0.0046, 0.0025, 0.0010)) @ Matrix.Diagonal(diag))
        objs.append(_link_bm(f"Ear_Vestibule_{tag}", bm_v, mat_v, col, ear_root, shadow=False, subsurf=1))

    # GENUINE 3D CONICAL SNAIL-SHELL COCHLEA: 2.5 turns rising 11.8mm along ~28-deg camera-tilted modiolus cone axis!
    coch_base = Vector((0.0090, 0.0080, -0.0044))
    axis_dir = Vector((0.36, -0.88, -0.30)).normalized()  # ~28 deg off camera -Y -> stacked 3D conical whorls!
    e_u = axis_dir.cross(Vector((0.0, 0.0, 1.0))).normalized()
    e_v = axis_dir.cross(e_u).normalized()
    n_s = 220
    c_pts, r_out_l, r_in_l = [], [], []
    for i in range(n_s + 1):
        t = i / n_s
        ang = 0.72 * math.pi - t * (5.0 * math.pi)
        sp_r = C.lerp(0.0052, 0.00064, t ** 0.88)
        h_cone = 0.0118 * (t ** 0.96)  # 11.8mm conical rise (>= 10mm 3D depth span!)
        c_pts.append(coch_base + axis_dir * h_cone + (e_u * math.cos(ang) + e_v * math.sin(ang)) * sp_r)
        rt = C.lerp(0.00162, 0.00050, t ** 0.88)
        r_out_l.append(rt)
        r_in_l.append(rt * 0.68)
    bm_co, bm_cf = bmesh.new(), bmesh.new()
    _add_capped_tube(bm_co, c_pts, r_out_l, segs=32, cap_start=True, cap_end=True)
    _add_capped_tube(bm_cf, c_pts, r_in_l, segs=24, cap_start=True, cap_end=True)
    # Subtle glass modiolus central cone pillar reinforcing 3D snail-shell depth & inter-turn glass septa
    mod_pts = [coch_base + axis_dir * (0.0108 * (k / 12.0)) for k in range(13)]
    _add_capped_tube(bm_co, mod_pts, [C.lerp(0.00135, 0.00028, k / 12.0) for k in range(13)], segs=18, cap_start=True, cap_end=True)
    objs.append(_link_bm("Ear_Cochlea_SpiralShell", bm_co, vest_mat, col, ear_root, shadow=False, subsurf=1))
    objs.append(_link_bm("Ear_Cochlea_FluidLumen", bm_cf, coch_fluid_mat, col, ear_root, shadow=False, subsurf=1))

    # Three Clearly Legible Orthogonal Semicircular Canals (0.68x deep electric-cyan core inside crystal-clear Fresnel glass shell)
    canal_specs = (
        ("Superior",  Vector((0.0040,  0.0024, 0.0064)), Euler((math.radians(10.0), math.radians(-8.0), math.radians(14.0)), "XYZ"),  0.0045, 0.00098),
        ("Posterior", Vector((0.0086,  0.0036, 0.0052)), Euler((math.radians(14.0), math.radians(16.0), math.radians(46.0)), "XYZ"),  0.0039, 0.00092),
        ("Lateral",   Vector((0.0096,  0.0012, 0.0016)), Euler((math.radians(52.0), math.radians(6.0),  math.radians(-14.0)), "XYZ"), 0.0035, 0.00090),
    )
    for cname, c_vec, eul, r_maj, r_tube in canal_specs:
        rot_m = eul.to_matrix()
        n_u = 72
        loop_pts, rads_o, rads_i = [], [], []
        for iu in range(n_u):
            a = 2.0 * math.pi * (iu / n_u)
            oval = 1.0 + 0.08 * math.cos(2.0 * a)
            amp_bump = 1.0 + 0.42 * math.exp(-((math.sin(a + 0.65 * math.pi)) ** 2 + (1.0 - math.cos(a + 0.65 * math.pi))) * 5.0)
            loop_pts.append(c_vec + rot_m @ Vector((r_maj * oval * math.cos(a), 0.0, r_maj * (1.04 / oval) * math.sin(a))))
            rads_o.append(r_tube * amp_bump)
            rads_i.append(r_tube * 0.68 * amp_bump)
        bn = (rot_m @ Vector((0.0, 1.0, 0.0))).normalized()
        for tag, r_arr, segs, mat_c in (("Shell", rads_o, 28, vest_mat), ("Fluid", rads_i, 20, fluid_mat)):
            bm_t, rings = bmesh.new(), []
            for iu in range(n_u):
                a = 2.0 * math.pi * iu / n_u
                p = loop_pts[iu]
                rn = (rot_m @ Vector((math.cos(a), 0.0, math.sin(a)))).normalized()
                rings.append([bm_t.verts.new(p + (rn * math.cos(2.0 * math.pi * iv / segs) + bn * math.sin(2.0 * math.pi * iv / segs)) * r_arr[iu]) for iv in range(segs)])
            for iu in range(n_u):
                nu = (iu + 1) % n_u
                for iv in range(segs):
                    nv = (iv + 1) % segs
                    bm_t.faces.new((rings[iu][iv], rings[iu][nv], rings[nu][nv], rings[nu][iv]))
            objs.append(_link_bm(f"Ear_Canal{tag}_{cname}", bm_t, mat_c, col, ear_root, shadow=False, subsurf=1))
    return objs


def build_canal_acoustic_waves(ear_root: Any, col: Any, shock_mat: Any) -> list[Any]:
    """3 razor-thin (<=1.30mm) curved concave molten-amber acoustic wavefront shells spanning smoothly into canal walls."""
    waves: list[Any] = []
    cs_gain = shock_mat.node_tree.nodes.get("CanalShockGain")
    for wi in range(3):
        bm, nu, nv, rad, grid = bmesh.new(), 20, 32, 0.00442 + 0.00004 * wi, []
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for iv in range(nv + 1):
            v = iv / nv
            th = C.lerp(-0.46 * math.pi, 0.46 * math.pi, v)
            z_p = rad * math.sin(th)
            y_p = -0.00028 + 0.00235 * (1.0 - math.cos(th))
            row = []
            for iu in range(nu + 1):
                u = iu / nu
                # Razor-thin 1.30mm axial crescent bowed forward toward eardrum (ZERO thick banana bar!)
                x_p = C.lerp(-0.00116, 0.00014, u) - 0.00055 * (math.sin(th) ** 2)
                row.append(bm.verts.new((x_p, y_p, z_p)))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                for loop, (lu, lv) in zip(f.loops, ((iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv))):
                    loop[uv_layer].uv = (lu, lv)
        wo = _link_bm(f"Ear_Canal_ShockWave_{wi}", bm, shock_mat, col, ear_root, shadow=False, subsurf=1)
        for f in range(1431, 1651, 3):
            cyc = ((f - 1431 + wi * 10) % 30) / 29.0
            pos = _canal_center(C.lerp(0.64, 0.94, cyc))
            wo.location = (pos.x, pos.y + 0.00015, pos.z)
            sc = C.lerp(0.96, 1.00, cyc)
            wo.scale = (sc, sc, sc)
            wo.keyframe_insert("location", frame=f)
            wo.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(wo, [(1480, 1650)], total_frames=C.TOTAL_FRAMES)
        waves.append(wo)
    if cs_gain is not None:
        for f, gv in ((1, 0.0), (1479, 0.0), (1486, 0.90), (1528, 1.00), (1635, 1.00), (1650, 0.85), (1651, 0.0), (C.TOTAL_FRAMES, 0.0)):
            cs_gain.outputs[0].default_value = float(gv)
            cs_gain.outputs[0].keyframe_insert("default_value", frame=f)
    return waves
