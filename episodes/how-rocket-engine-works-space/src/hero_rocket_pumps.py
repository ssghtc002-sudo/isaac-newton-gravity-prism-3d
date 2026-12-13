"""hero_rocket_pumps.py — Octagonal Titanium Thrust Truss, Spiral-Scroll Cutaway Turbopumps & Clamped Rear Harnesses (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import rocket_contract as C


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _finish(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any, bevel_w: float = 0.0) -> Any:
    me = bpy.data.meshes.new(name + "_Mesh")
    for m in mats_list:
        me.materials.append(m)  # Blender 5.3 rule: append materials BEFORE bm.to_mesh()!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    _link(col, obj, parent)
    if bevel_w > 0.0:
        bv = obj.modifiers.new("CNC_Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_w, 2, "ANGLE", math.radians(32.0)
    return obj


def _add_strut(bm: Any, p0: Vector, p1: Vector, r0: float, r1: float, segs: int = 12, mat_idx: int = 0) -> None:
    vec = p1 - p0
    if vec.length < 1e-4:
        return
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix()
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=vec.length)
    mid = (p0 + p1) * 0.5
    vset = set(ret["verts"])
    for v in ret["verts"]:
        v.co = mid + (rot @ v.co)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def _add_poly_ring(bm: Any, z0: float, z1: float, r_in: float, r_out: float, sides: int, ang_off: float, mat_idx: int = 0) -> None:
    b_in, b_out, t_in, t_out = [], [], [], []
    for i in range(sides):
        a = ang_off + 2.0 * math.pi * i / float(sides)
        ca, sa = math.cos(a), math.sin(a)
        b_in.append(bm.verts.new((r_in * ca, r_in * sa, z0)))
        b_out.append(bm.verts.new((r_out * ca, r_out * sa, z0)))
        t_in.append(bm.verts.new((r_in * ca, r_in * sa, z1)))
        t_out.append(bm.verts.new((r_out * ca, r_out * sa, z1)))
    for i in range(sides):
        i2 = (i + 1) % sides
        for quad in (
            (b_out[i], b_out[i2], t_out[i2], t_out[i]),
            (b_in[i2], b_in[i], t_in[i], t_in[i2]),
            (t_in[i], t_out[i], t_out[i2], t_in[i2]),
            (b_out[i], b_in[i], b_in[i2], b_out[i2]),
        ):
            bm.faces.new(quad).material_index = mat_idx


def build_octagonal_thrust_truss(col: Any, mats: dict[str, Any], rkt_root: Any) -> list[Any]:
    """Build true machined octagonal titanium thrust truss + diagonal load struts connecting LOX dome, pumps & chamber."""
    bm = bmesh.new()
    off = math.pi / 8.0
    # 1. Main upper octagonal titanium ring beam (Z=0.44..0.52m, r=0.62..0.77m: clear of valves & downcomers)
    _add_poly_ring(bm, 0.44, 0.52, 0.62, 0.77, 8, off, mat_idx=0)
    _add_poly_ring(bm, 0.52, 0.54, 0.64, 0.75, 8, off, mat_idx=1)
    # 2. Upper LOX-dome thrust mount collar (Z=0.67..0.722m, strictly below LOX dome Z>=0.75m) + 8 diagonal struts
    _add_poly_ring(bm, 0.67, 0.722, 0.36, 0.46, 8, off, mat_idx=0)
    for k in range(8):
        a = off + 2.0 * math.pi * k / 8.0
        _add_strut(bm, Vector((0.68 * math.cos(a), 0.68 * math.sin(a), 0.52)), Vector((0.41 * math.cos(a), 0.41 * math.sin(a), 0.68)), 0.022, 0.020, 10, 0)
        # Perimeter hex flange bolts around octagonal ring
        _add_strut(bm, Vector((0.72 * math.cos(a), 0.72 * math.sin(a), 0.535)), Vector((0.72 * math.cos(a), 0.72 * math.sin(a), 0.562)), 0.014, 0.014, 6, 1)

    # 3. Lower chamber-dome gimbal thrust collar (Z=-0.605..-0.545m, strictly above chamber Z<=-0.65m)
    _add_poly_ring(bm, -0.605, -0.545, 0.31, 0.41, 16, 0.0, mat_idx=0)
    # 4. Rear & flank diagonal chamber-load V-struts (strictly behind pumps Y>0.24m -> 0 BVH overlap!)
    for az_deg in (38.0, 72.0, 108.0, 142.0):
        ar = math.radians(az_deg)
        p_top = Vector((0.68 * math.cos(ar), 0.68 * math.sin(ar), 0.45))
        p_bot = Vector((0.36 * math.cos(ar), 0.36 * math.sin(ar), -0.56))
        _add_strut(bm, p_top, p_bot, 0.024, 0.022, 12, 0)
        # Cross X-brace web between adjacent rear struts for aerospace truss stiffness
    for a0, a1 in ((38.0, 72.0), (72.0, 108.0), (108.0, 142.0)):
        r0, r1 = math.radians(a0), math.radians(a1)
        _add_strut(bm, Vector((0.66 * math.cos(r0), 0.66 * math.sin(r0), 0.42)), Vector((0.42 * math.cos(r1), 0.42 * math.sin(r1), -0.40)), 0.013, 0.013, 8, 1)
        _add_strut(bm, Vector((0.66 * math.cos(r1), 0.66 * math.sin(r1), 0.42)), Vector((0.42 * math.cos(r0), 0.42 * math.sin(r0), -0.40)), 0.013, 0.013, 8, 1)

    # 5. Twin diagonal turbopump structural mount yokes (connecting upper ring down behind each pump pad)
    for sx in (-1.0, 1.0):
        _add_strut(bm, Vector((sx * 0.56, 0.36, 0.45)), Vector((sx * 0.56, 0.245, -0.04)), 0.020, 0.018, 10, 0)
        _add_strut(bm, Vector((sx * 0.36, 0.30, -0.55)), Vector((sx * 0.55, 0.245, -0.18)), 0.018, 0.016, 10, 0)
        _add_strut(bm, Vector((sx * 0.56, 0.245, -0.20)), Vector((sx * 0.56, 0.245, -0.02)), 0.032, 0.032, 12, 1)

    truss = _finish("Hero_Rocket_Thrust_Frame", bm, [mats["titanium_alloy"], mats["cnc_cutaway_bevel"]], col, rkt_root, bevel_w=0.002)
    return [truss]


def _build_single_volute_housing(side: str, pos: tuple[float, float, float], mirror: float, accent_mat: Any, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """Machined spiral-scroll centrifugal volute casing with chamfered cutaway front window, bolts & dark cavity."""
    bm = bmesh.new()
    n_ang, n_prof = 44, 14
    rings = []
    # Archimedean spiral scroll expanding around X-Z plane (front facing -Y!)
    for i in range(n_ang + 1):
        u = i / float(n_ang)
        th = -0.35 * math.pi + u * 2.05 * math.pi
        r_c = 0.145 + 0.052 * u
        r_t = 0.026 + 0.026 * u
        cx, cz = mirror * r_c * math.cos(th), r_c * math.sin(th)
        rx_dir, rz_dir = mirror * math.cos(th), math.sin(th)
        ring = []
        for s in range(n_prof):
            ph = 2.0 * math.pi * s / float(n_prof)
            dr, dy = r_t * math.cos(ph), r_t * math.sin(ph)
            ring.append(bm.verts.new((cx + dr * rx_dir, dy, cz + dr * rz_dir)))
        rings.append(ring)
    for k in range(n_ang):
        for s in range(n_prof):
            s2 = (s + 1) % n_prof
            bm.faces.new((rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s])).material_index = 0

    # Tangential discharge diffuser snout exiting downward toward discharge pipe
    _add_strut(bm, Vector((mirror * 0.08, 0.01, -0.15)), Vector((mirror * 0.02, 0.03, -0.23)), 0.052, 0.044, 18, 0)
    # Top bolted axial/radial intake flange connecting cleanly under downcomer
    _add_strut(bm, Vector((mirror * 0.14, 0.02, 0.12)), Vector((mirror * 0.16, 0.03, 0.21)), 0.056, 0.052, 18, 0)
    _add_strut(bm, Vector((mirror * 0.16, 0.03, 0.19)), Vector((mirror * 0.16, 0.03, 0.215)), 0.072, 0.072, 18, 1)

    # Front chamfered cutaway window bezel (`cnc_cutaway_bevel`) + color-coded rim accent (`amber`/`cyan`)
    for r_in, r_out, y0, y1, m_i in (
        (0.132, 0.166, -0.092, -0.058, 1),  # CNC chamfered front cutaway window collar
        (0.144, 0.156, -0.098, -0.086, 3),  # Luminous amber (fuel) / cyan (LOX) anodized rim accent ring
        (0.160, 0.190, -0.062, -0.032, 0),  # Outer bolted stainless flange ring
    ):
        segs = 36
        f_i, f_o, b_i, b_o = [], [], [], []
        for j in range(segs):
            a = 2.0 * math.pi * j / float(segs)
            ca, sa = math.cos(a), math.sin(a)
            f_i.append(bm.verts.new((r_in * ca, y0, r_in * sa)))
            f_o.append(bm.verts.new((r_out * ca, y0, r_out * sa)))
            b_i.append(bm.verts.new((r_in * ca, y1, r_in * sa)))
            b_o.append(bm.verts.new((r_out * ca, y1, r_out * sa)))
        for j in range(segs):
            j2 = (j + 1) % segs
            for q in ((f_i[j], f_o[j], f_o[j2], f_i[j2]), (b_o[j], b_i[j], b_i[j2], b_o[j2]), (f_o[j], b_o[j], b_o[j2], f_o[j2]), (b_i[j], f_i[j], f_i[j2], b_i[j2])):
                bm.faces.new(q).material_index = m_i

    # 12 machined stainless hex perimeter bolts around front flange
    for b in range(12):
        a = 2.0 * math.pi * b / 12.0
        bx, bz = 0.175 * math.cos(a), 0.175 * math.sin(a)
        _add_strut(bm, Vector((bx, -0.078, bz)), Vector((bx, -0.052, bz)), 0.011, 0.011, 6, 1)

    # Deep pitch-obsidian dark volute cavity backing (`Y=+0.055..+0.075`) + rear stainless turbine drive barrel
    _add_strut(bm, Vector((0.0, 0.055, 0.0)), Vector((0.0, 0.076, 0.0)), 0.146, 0.146, 32, 2)
    _add_strut(bm, Vector((0.0, 0.076, 0.0)), Vector((0.0, 0.195, 0.0)), 0.122, 0.102, 28, 4)
    _add_strut(bm, Vector((0.0, 0.185, 0.0)), Vector((0.0, 0.205, 0.0)), 0.128, 0.128, 28, 1)

    mats_list = [mats["turbopump_stainless"], mats["cnc_cutaway_bevel"], mats["chamber_obsidian_liner"], accent_mat, mats["titanium_alloy"]]
    obj = _finish(f"Hero_{side}_Volute_Housing", bm, mats_list, col, parent, bevel_w=0.0015)
    obj.location = Vector(pos)
    return obj


def _build_single_swept_impeller(side: str, pos: tuple[float, float, float], mirror: float, accent_mat: Any, mats: dict[str, Any], col: Any, parent: Any) -> Any:
    """Curved 3D backswept logarithmic-spiral centrifugal impeller rotor with amber/cyan rim accent."""
    bm = bmesh.new()
    # Tapered inducer nosecone + central hub + back shroud disc (local Y = spin axis facing -Y camera!)
    _add_strut(bm, Vector((0.0, -0.068, 0.0)), Vector((0.0, -0.018, 0.0)), 0.014, 0.040, 24, 0)
    _add_strut(bm, Vector((0.0, -0.018, 0.0)), Vector((0.0, 0.036, 0.0)), 0.042, 0.048, 24, 2)
    _add_strut(bm, Vector((0.0, 0.022, 0.0)), Vector((0.0, 0.038, 0.0)), 0.118, 0.118, 32, 2)

    # 9 sculpted curved 3D backswept spiral centrifugal blades (zero blocky cubes!)
    n_blades = 9
    for b in range(n_blades):
        a0 = 2.0 * math.pi * b / float(n_blades)
        sec_f, sec_b = [], []
        for s in range(6):
            u = s / 5.0
            r = 0.034 + 0.084 * u
            ang = a0 + mirror * 0.92 * (u ** 1.25)
            th_t = 0.0045 * (1.0 - 0.35 * u)
            ca, sa = math.cos(ang), math.sin(ang)
            nx, nz = -sa, ca
            y_front = -0.044 + 0.018 * u
            y_back = 0.022
            p_fl = bm.verts.new((r * ca + nx * th_t, y_front, r * sa + nz * th_t))
            p_fr = bm.verts.new((r * ca - nx * th_t, y_front, r * sa - nz * th_t))
            p_bl = bm.verts.new((r * ca + nx * th_t, y_back, r * sa + nz * th_t))
            p_br = bm.verts.new((r * ca - nx * th_t, y_back, r * sa - nz * th_t))
            sec_f.append((p_fl, p_fr))
            sec_b.append((p_bl, p_br))
        for s in range(5):
            bm.faces.new((sec_f[s][0], sec_f[s + 1][0], sec_b[s + 1][0], sec_b[s][0])).material_index = 0
            bm.faces.new((sec_f[s + 1][1], sec_f[s][1], sec_b[s][1], sec_b[s + 1][1])).material_index = 0
            bm.faces.new((sec_f[s][0], sec_f[s][1], sec_f[s + 1][1], sec_f[s + 1][0])).material_index = 1 if s >= 3 else 0
            bm.faces.new((sec_b[s][1], sec_b[s][0], sec_b[s + 1][0], sec_b[s + 1][1])).material_index = 0
        bm.faces.new((sec_f[0][1], sec_f[0][0], sec_b[0][0], sec_b[0][1])).material_index = 0
        bm.faces.new((sec_f[-1][0], sec_f[-1][1], sec_b[-1][1], sec_b[-1][0])).material_index = 1

    # Thin outer amber/cyan tip-shroud accent ring (`r = 0.116..0.123m`)
    segs = 32
    ri_f, ro_f, ri_b, ro_b = [], [], [], []
    for j in range(segs):
        a = 2.0 * math.pi * j / float(segs)
        ca, sa = math.cos(a), math.sin(a)
        ri_f.append(bm.verts.new((0.115 * ca, -0.028, 0.115 * sa)))
        ro_f.append(bm.verts.new((0.123 * ca, -0.028, 0.123 * sa)))
        ri_b.append(bm.verts.new((0.115 * ca, -0.016, 0.115 * sa)))
        ro_b.append(bm.verts.new((0.123 * ca, -0.016, 0.123 * sa)))
    for j in range(segs):
        j2 = (j + 1) % segs
        for q in ((ri_f[j], ro_f[j], ro_f[j2], ri_f[j2]), (ro_b[j], ri_b[j], ri_b[j2], ro_b[j2]), (ro_f[j], ro_b[j], ro_b[j2], ro_f[j2]), (ri_b[j], ri_f[j], ri_f[j2], ri_b[j2])):
            bm.faces.new(q).material_index = 1

    obj = _finish(f"Hero_{side}_Impeller_Rotor", bm, [mats["cryo_tank_aluminum"], accent_mat, mats["titanium_alloy"]], col, parent, bevel_w=0.0)
    obj.location = Vector((pos[0], pos[1] - 0.012, pos[2]))
    obj.rotation_mode = "XYZ"
    return obj


def build_spiral_scroll_turbopumps(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, list[Any]]:
    """Build both machined spiral-scroll cutaway turbopumps with curved 3D swept impellers & amber/cyan accents."""
    housings, rotors = [], []
    for side, pos, mirror, acc_key in (
        ("Fuel", C.FUEL_PUMP_POS, -1.0, "pump_accent_amber"),
        ("LOX", C.LOX_PUMP_POS, 1.0, "pump_accent_cyan"),
    ):
        housings.append(_build_single_volute_housing(side, pos, mirror, mats[acc_key], mats, col, rkt_root))
        rotors.append(_build_single_swept_impeller(side, pos, mirror, mats[acc_key], mats, col, rkt_root))
    return {"pump_housings": housings, "pump_rotors": rotors}


def _spline(name: str, pts: list[tuple[float, float, float]], r: float, mat: Any, col: Any, parent: Any) -> Any:
    cd = bpy.data.curves.new(name + "_Curve", type="CURVE")
    cd.dimensions, cd.bevel_depth, cd.bevel_resolution, cd.resolution_u = "3D", r, 5, 10
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts):
        sp.points[i].co = (x, y, z, 1.0)
    sp.use_smooth = True
    cd.materials.append(mat)
    return _link(col, bpy.data.objects.new(name, cd), parent)


def build_clamped_rear_harnesses(col: Any, mats: dict[str, Any], rkt_root: Any) -> dict[str, list[Any]]:
    """Braided aerospace splines clamped flush onto rear inner hull wall (`r=1.06m`) & downcomers — ZERO floating parts!"""
    harnesses: list[Any] = []
    r_wall = 1.064  # Flush inside main_shell r_in=1.095m with 15mm+ BVH clearance from wall & 280mm from truss
    specs = (
        ("Hero_Rear_Braided_Harness_L", 118.0, 0.015, mats["braided_cryo_hose"], (-0.42, 0.05, 0.55, 1.45, 2.55)),
        ("Hero_Rear_Braided_Harness_C", 90.0, 0.017, mats["cryo_seals_rubber"], (-0.44, 0.00, 0.50, 1.50, 2.58)),
        ("Hero_Rear_Braided_Harness_R", 62.0, 0.015, mats["braided_cryo_hose"], (-0.42, 0.05, 0.55, 1.45, 2.55)),
    )
    bm_cl = bmesh.new()
    for nm, az_deg, rad, mat, z_list in specs:
        ar = math.radians(az_deg)
        ca, sa = math.cos(ar), math.sin(ar)
        pts = [(r_wall * ca, r_wall * sa, z) for z in z_list]
        harnesses.append(_spline(nm, pts, rad, mat, col, rkt_root))
        # Machined titanium P-clamps anchoring each braided spline cleanly to the rear hull wall
        for zc in (-0.30, 0.30, 1.15, 2.15):
            p0 = Vector(((r_wall - 0.022) * ca, (r_wall - 0.022) * sa, zc))
            p1 = Vector(((r_wall + 0.024) * ca, (r_wall + 0.024) * sa, zc))
            _add_strut(bm_cl, p0, p1, rad + 0.010, rad + 0.010, 10, 0)
    clamps = _finish("Hero_Rear_Harness_Clamps", bm_cl, [mats["titanium_alloy"]], col, rkt_root, bevel_w=0.001)
    harnesses.append(clamps)
    return {"cryo_pipes": [], "harness": harnesses}
