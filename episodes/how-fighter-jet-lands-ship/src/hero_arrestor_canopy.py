"""hero_arrestor_canopy.py — Smooth Sculpted F/A-18E Bubble Canopy, Cockpit Tub & Airframe EdgeSplit (Ep #17, <= 160 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

# Measured F/A-18E fuselage sill stations in airframe-origin space (+X nose, Z=0 belly)
_CANOPY_STATIONS: tuple[tuple[float, float, float, float], ...] = (
    # (x, half_width_y, z_sill, z_crest)
    (1.20, 0.45, 1.66, 2.06),
    (1.60, 0.52, 1.58, 2.18),
    (2.15, 0.55, 1.54, 2.28),
    (2.75, 0.56, 1.53, 2.35),
    (3.30, 0.56, 1.53, 2.38),
    (3.90, 0.54, 1.54, 2.32),
    (4.40, 0.51, 1.56, 2.18),
    (4.95, 0.45, 1.59, 1.98),
    (5.35, 0.38, 1.63, 1.84),
    (5.60, 0.24, 1.67, 1.74),
)


def _sample_profile(u: float) -> tuple[float, float, float, float]:
    """Piecewise-smooth Catmull/linear interpolation along F/A-18E canopy stations."""
    pts = _CANOPY_STATIONS
    f = max(0.0, min(1.0, u)) * (len(pts) - 1)
    i = min(len(pts) - 2, int(f))
    t = f - i
    s = t * t * (3.0 - 2.0 * t)
    p0, p1 = pts[i], pts[i + 1]
    return tuple(p0[k] + (p1[k] - p0[k]) * s for k in range(4))  # type: ignore[return-value]


def _link_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = True, edge_split_deg: float = 0.0) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.parent = parent
    if edge_split_deg > 0.0:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(edge_split_deg)
    return obj


def _build_bubble_glass(col: Any, jet_root: Any, mats: dict[str, Any], z_off: float) -> Any:
    """Pristine 36x28 smooth teardrop polycarbonate canopy dome seated cleanly above sill rail."""
    bm = bmesh.new()
    n_u, n_v = 36, 28
    rings: list[list[Any]] = []
    for iu in range(n_u):
        u = iu / (n_u - 1)
        x, hw, zs, zc = _sample_profile(u)
        hw_g = hw * 0.94
        z_base = zs + z_off + 0.025
        h_dome = max(0.03, (zc - zs) + 0.015)
        row: list[Any] = []
        for iv in range(n_v):
            ang = math.pi * iv / (n_v - 1)  # 0 (+Y) -> pi (-Y)
            ca, sa = math.cos(ang), math.sin(ang)
            y = hw_g * ca
            # Slight F/A-18E omega/bubble tuck at sill, broad rounded crown
            z = z_base + h_dome * (sa ** 0.86)
            row.append(bm.verts.new((x, y, z)))
        rings.append(row)
    for iu in range(n_u - 1):
        for iv in range(n_v - 1):
            bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv + 1], rings[iu][iv + 1]))
    # Cap aft & nose ends cleanly
    for end_row, rev in ((rings[0], True), (rings[-1], False)):
        cx = end_row[0].co.x
        cz = min(v.co.z for v in end_row)
        c_v = bm.verts.new((cx, 0.0, cz))
        for iv in range(n_v - 1):
            bm.faces.new((end_row[iv + 1], end_row[iv], c_v) if rev else (end_row[iv], end_row[iv + 1], c_v))
    obj = _link_bm(col, "Hero_Canopy_BubbleGlass", bm, mats["jet_canopy_glass"], jet_root, smooth=True)
    obj.visible_shadow = False
    return obj


def _build_sill_frame_and_tub(col: Any, jet_root: Any, mats: dict[str, Any], z_off: float) -> list[Any]:
    """Build matte-dark cockpit tub, beveled perimeter sill frame rail, windscreen bow & pilot silhouette."""
    dark_m, black_m = mats["jet_airframe_dark"], mats["jet_tire_rubber"]
    out: list[Any] = []

    # 1. Solid dark cockpit tub sealing fuselage cutout completely (zero see-through gaps)
    bm_t = bmesh.new()
    n_s = 22
    t_rings: list[list[Any]] = []
    for i in range(n_s):
        x, hw, zs, _ = _sample_profile(i / (n_s - 1))
        zb = zs + z_off
        w_out, w_in = hw + 0.032, hw * 0.84
        pts = (
            (x, w_out, zb + 0.055), (x, w_out + 0.025, zb - 0.045),
            (x, w_in, zb - 0.34), (x, -w_in, zb - 0.34),
            (x, -w_out - 0.025, zb - 0.045), (x, -w_out, zb + 0.055),
            (x, -w_in, zb + 0.030), (x, w_in, zb + 0.030),
        )
        t_rings.append([bm_t.verts.new(p) for p in pts])
    m_p = len(t_rings[0])
    for i in range(n_s - 1):
        for j in range(m_p):
            jn = (j + 1) % m_p
            bm_t.faces.new((t_rings[i][j], t_rings[i + 1][j], t_rings[i + 1][jn], t_rings[i][jn]))
    bm_t.faces.new(list(reversed(t_rings[0])))
    bm_t.faces.new(t_rings[-1])
    out.append(_link_bm(col, "Hero_Canopy_SillFrame", bm_t, dark_m, jet_root, smooth=True, edge_split_deg=36.0))

    # 2. Forward windscreen bow arch (X=4.36) + aft canopy hoop (X=1.75) hugging bubble dome
    for nm, u_bow, tilt_x, rad_t in (("Hero_Canopy_WindscreenBow", 0.69, -0.18, 0.032), ("Hero_Canopy_AftHoop", 0.14, 0.14, 0.028)):
        bm_b = bmesh.new()
        x0, hw, zs, zc = _sample_profile(u_bow)
        hw_b, zb, hd = hw * 0.96, zs + z_off + 0.02, (zc - zs) + 0.022
        arch_rings: list[list[Any]] = []
        for iv in range(19):
            ang = math.pi * iv / 18.0
            ca, sa = math.cos(ang), math.sin(ang)
            px, py, pz = x0 + tilt_x * sa, hw_b * ca, zb + hd * (sa ** 0.86)
            ny, nz = ca, sa
            row = []
            for k in range(8):
                ka = 2.0 * math.pi * k / 8.0
                dx, dr = rad_t * math.cos(ka), rad_t * math.sin(ka)
                row.append(bm_b.verts.new((px + dx, py + ny * dr, pz + nz * dr)))
            arch_rings.append(row)
        for iv in range(18):
            for k in range(8):
                kn = (k + 1) % 8
                bm_b.faces.new((arch_rings[iv][k], arch_rings[iv + 1][k], arch_rings[iv + 1][kn], arch_rings[iv][kn]))
        out.append(_link_bm(col, nm, bm_b, dark_m, jet_root, smooth=True))

    # 3. Detailed cockpit interior visible through smoked clear glass: ejection seat, white HGU-68 pilot helmet, visor & HUD!
    bm_i = bmesh.new()
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((2.80, 0.0, 1.80 + z_off)) @ Matrix.Rotation(math.radians(-16.0), 4, "Y") @ Matrix.Diagonal((0.24, 0.44, 0.62, 1.0)))
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((3.04, 0.0, 1.66 + z_off)) @ Matrix.Diagonal((0.36, 0.56, 0.24, 1.0)))
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((4.52, 0.0, 1.69 + z_off)) @ Matrix.Rotation(math.radians(12.0), 4, "Y") @ Matrix.Diagonal((0.72, 0.56, 0.22, 1.0)))
    out.append(_link_bm(col, "Hero_Cockpit_Interior", bm_i, dark_m, jet_root, smooth=True))

    bm_h = bmesh.new()
    bmesh.ops.create_icosphere(bm_h, subdivisions=3, radius=0.175, matrix=Matrix.Translation((3.12, 0.0, 1.97 + z_off)) @ Matrix.Diagonal((1.08, 0.94, 1.02, 1.0)))
    out.append(_link_bm(col, "Hero_Pilot_Helmet", bm_h, mats.get("deck_paint_white", dark_m), jet_root, smooth=True))

    bm_v = bmesh.new()
    bmesh.ops.create_icosphere(bm_v, subdivisions=2, radius=0.145, matrix=Matrix.Translation((3.21, 0.0, 1.96 + z_off)) @ Matrix.Diagonal((0.95, 0.96, 0.68, 1.0)))
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=12, radius1=0.055, radius2=0.032, depth=0.12, matrix=Matrix.Translation((3.28, 0.0, 1.88 + z_off)) @ Matrix.Rotation(math.radians(72.0), 4, "Y"))
    out.append(_link_bm(col, "Hero_Pilot_VisorMask", bm_v, black_m, jet_root, smooth=True))

    bm_hud = bmesh.new()
    bmesh.ops.create_cube(bm_hud, size=1.0, matrix=Matrix.Translation((4.22, 0.0, 1.91 + z_off)) @ Matrix.Rotation(math.radians(-42.0), 4, "Y") @ Matrix.Diagonal((0.012, 0.24, 0.22, 1.0)))
    hud_obj = _link_bm(col, "Hero_Cockpit_HUD_Combiner", bm_hud, mats.get("hud_green", mats["jet_canopy_glass"]), jet_root, smooth=False)
    hud_obj.visible_shadow = False
    out.append(hud_obj)
    return out


def _taper_airfoil_mesh(bm: Any, m_to_jet: Matrix, z_off: float) -> None:
    """Smoothly taper F/A-18E main wings & horizontal stabilizers from root to thin aerodynamic edges + bevel slabs."""
    inv_m = m_to_jet.inverted()
    for v in bm.verts:
        p = m_to_jet @ v.co
        ay, za = abs(p.y), p.z - z_off
        if not (0.86 <= za <= 1.14):
            continue
        if ay >= 1.72 and -5.20 <= p.x <= 2.40:
            z_mid = 1.0035
            s = max(0.0, min(1.0, (ay - 1.72) / (6.36 - 1.72)))
            x_le = 1.65 - 0.80 * (ay - 1.72)
            x_te = -3.35 - 0.12 * (ay - 1.72)
            cu = max(0.0, min(1.0, (p.x - x_te) / max(0.6, x_le - x_te)))
            span_f = 0.96 - 0.72 * (s ** 0.85)
            chord_f = 0.20 + 0.80 * (max(0.0, math.sin(math.pi * cu)) ** 0.55)
            new_z = z_mid + (za - z_mid) * span_f * chord_f + z_off
            v.co = inv_m @ Vector((p.x, p.y, new_z))
        elif ay >= 1.48 and p.x < -5.20:
            z_mid = 1.0005
            s = max(0.0, min(1.0, (ay - 1.48) / (4.15 - 1.48)))
            x_le = -5.70 - 0.68 * (ay - 1.48)
            x_te = -8.35 - 0.30 * (ay - 1.48)
            cu = max(0.0, min(1.0, (p.x - x_te) / max(0.5, x_le - x_te)))
            span_f = 0.88 - 0.68 * (s ** 0.85)
            chord_f = 0.18 + 0.82 * (max(0.0, math.sin(math.pi * cu)) ** 0.55)
            new_z = z_mid + (za - z_mid) * span_f * chord_f + z_off
            v.co = inv_m @ Vector((p.x, p.y, new_z))
    sharp_wing_edges = []
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(52.0):
            mid = m_to_jet @ (0.5 * (e.verts[0].co + e.verts[1].co))
            if abs(mid.y) >= 1.85 and 0.86 <= (mid.z - z_off) <= 1.14:
                sharp_wing_edges.append(e)
    if sharp_wing_edges:
        bmesh.ops.bevel(bm, geom=sharp_wing_edges, offset=0.010, segments=2, affect="EDGES", clamp_overlap=True)


def _add_conical_petal(bm: Any, x0: float, x1: float, r0_in: float, r0_out: float, r1_in: float, r1_out: float, ang_c: float, half_ang: float, sy: float, nz: float, n_sub: int = 3) -> None:
    """Build one clean curved conical-frustum nozzle petal shell with exact radial thickness & zero overlap."""
    r0i, r0o, r1i, r1o = [], [], [], []
    for k in range(n_sub + 1):
        a = ang_c + half_ang * (-1.0 + 2.0 * k / n_sub)
        ca, sa = math.cos(a), math.sin(a)
        r0i.append(bm.verts.new((x0, sy + r0_in * ca, nz + r0_in * sa)))
        r0o.append(bm.verts.new((x0, sy + r0_out * ca, nz + r0_out * sa)))
        r1i.append(bm.verts.new((x1, sy + r1_in * ca, nz + r1_in * sa)))
        r1o.append(bm.verts.new((x1, sy + r1_out * ca, nz + r1_out * sa)))
    for k in range(n_sub):
        bm.faces.new((r0o[k], r1o[k], r1o[k + 1], r0o[k + 1]))
        bm.faces.new((r0i[k + 1], r1i[k + 1], r1i[k], r0i[k]))
        bm.faces.new((r0o[k], r0o[k + 1], r0i[k + 1], r0i[k]))
        bm.faces.new((r1i[k], r1i[k + 1], r1o[k + 1], r1o[k]))
    bm.faces.new((r0o[0], r0i[0], r1i[0], r1o[0]))
    bm.faces.new((r0i[n_sub], r0o[n_sub], r1o[n_sub], r1i[n_sub]))


def _build_f414_nozzles(col: Any, jet_root: Any, mats: dict[str, Any]) -> list[Any]:
    """Sealed aft twin-nacelle fairing, 16 smooth beveled weathered titanium petals, continuous liner & glowing flameholder."""
    rot_y90 = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    nozzle_y, nozzle_z = 0.555, 0.48
    out: list[Any] = []
    # 0. Smooth aft twin-nacelle fairing bridge sealing dark gap seam between rear fuselage & nozzles (X=-7.52..-8.26)
    bm_br = bmesh.new()
    bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((-7.86, 0.0, 0.52)) @ Matrix.Diagonal((0.76, 1.12, 0.70, 1.0)))
    for sy in (nozzle_y, -nozzle_y):
        bmesh.ops.create_cone(bm_br, cap_ends=True, segments=48, radius1=0.455, radius2=0.505, depth=0.72, matrix=Matrix.Translation((-7.88, sy, nozzle_z)) @ rot_y90)
    out.append(_link_bm(col, "Hero_AftNacelle_SeamBridge", bm_br, mats["jet_airframe_grey"], jet_root, smooth=True, edge_split_deg=36.0))

    for side, sy in (("Port", nozzle_y), ("Stbd", -nozzle_y)):
        # 1. Smooth 48-seg beveled titanium shroud adapter collar (X=-7.98..-8.30)
        bm_sh = bmesh.new()
        segs = 48
        r_f_o, r_f_i, r_a_o, r_a_i = [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            r_f_o.append(bm_sh.verts.new((-7.98, sy + 0.458 * ca, nozzle_z + 0.458 * sa)))
            r_f_i.append(bm_sh.verts.new((-7.98, sy + 0.415 * ca, nozzle_z + 0.415 * sa)))
            r_a_o.append(bm_sh.verts.new((-8.30, sy + 0.422 * ca, nozzle_z + 0.422 * sa)))
            r_a_i.append(bm_sh.verts.new((-8.30, sy + 0.392 * ca, nozzle_z + 0.392 * sa)))
        for i in range(segs):
            j = (i + 1) % segs
            bm_sh.faces.new((r_f_o[i], r_a_o[i], r_a_o[j], r_f_o[j]))
            bm_sh.faces.new((r_f_i[j], r_a_i[j], r_a_i[i], r_f_i[i]))
            bm_sh.faces.new((r_a_i[i], r_a_i[j], r_a_o[j], r_a_o[i]))
            bm_sh.faces.new((r_f_o[i], r_f_o[j], r_f_i[j], r_f_i[i]))
        out.append(_link_bm(col, f"Hero_Nozzle_TitaniumShroud_{side}", bm_sh, mats["jet_nozzle_titanium"], jet_root, smooth=True, edge_split_deg=34.0))
        # 2. Continuous smooth 48-seg inner titanium seal cone (eliminates alternating black/silver triangle gaps!)
        bm_lin = bmesh.new()
        bmesh.ops.create_cone(bm_lin, cap_ends=False, segments=48, radius1=0.342, radius2=0.386, depth=0.62, matrix=Matrix.Translation((-8.54, sy, nozzle_z)) @ rot_y90)
        out.append(_link_bm(col, f"Hero_Nozzle_InnerLiner_{side}", bm_lin, mats["jet_nozzle_gunmetal"], jet_root, smooth=True))
        # 3. 16 smooth beveled weathered titanium turkey-feather petals (tight 22.5deg pitch, only 3mm radial step!)
        bm_out_p = bmesh.new()
        for ip in range(16):
            ang = ip * (2.0 * math.pi / 16.0)
            _add_conical_petal(bm_out_p, -8.24, -8.86, 0.389, 0.400, 0.345, 0.356, ang, math.radians(10.5), sy, nozzle_z, n_sub=5)
        bmesh.ops.recalc_face_normals(bm_out_p, faces=bm_out_p.faces)
        bmesh.ops.bevel(bm_out_p, geom=[e for e in bm_out_p.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(52.0)], offset=0.0028, segments=2, affect="EDGES", clamp_overlap=True)
        out.append(_link_bm(col, f"Hero_Nozzle_TurkeyFeathers_{side}", bm_out_p, mats["jet_nozzle_titanium"], jet_root, smooth=True, edge_split_deg=38.0))
        # 4. Deep matte carbon soot interior liner + recessed glowing inner flameholder ring & center turbine cone!
        bm_in = bmesh.new()
        bmesh.ops.create_cone(bm_in, cap_ends=True, segments=36, radius1=0.320, radius2=0.368, depth=0.86, matrix=Matrix.Translation((-8.38, sy, nozzle_z)) @ rot_y90)
        out.append(_link_bm(col, f"Hero_Nozzle_SootInterior_{side}", bm_in, mats.get("jet_nozzle_soot", mats["jet_tire_rubber"]), jet_root, smooth=True))
        bm_fh = bmesh.new()
        for r_ring in (0.17, 0.255):
            for k in range(24):
                a = 2.0 * math.pi * k / 24.0
                bmesh.ops.create_cube(bm_fh, size=1.0, matrix=Matrix.Translation((-8.20, sy + r_ring * math.cos(a), nozzle_z + r_ring * math.sin(a))) @ Matrix.Rotation(a, 4, "X") @ Matrix.Diagonal((0.06, 0.024, 0.048, 1.0)))
        bmesh.ops.create_cone(bm_fh, cap_ends=True, segments=24, radius1=0.11, radius2=0.02, depth=0.22, matrix=Matrix.Translation((-8.18, sy, nozzle_z)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Y"))
        out.append(_link_bm(col, f"Hero_Nozzle_Flameholder_{side}", bm_fh, mats.get("flameholder_glow", mats["afterburner_core"]), jet_root, smooth=True))

    # 5. Detailed F/A-18E rectangular intake cowling lips, splitter plates, compressor spinners & recessed dark throats
    bm_int, bm_lip, bm_fan = bmesh.new(), bmesh.new(), bmesh.new()
    for sy in (-0.84, 0.84):
        sgn = 1.0 if sy > 0 else -1.0
        rot_x = Matrix.Rotation(math.radians(14.0 * sgn), 4, "X")
        bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((2.02, sy, 0.68)) @ rot_x @ Matrix.Diagonal((0.36, 0.44, 0.42, 1.0)))
        bmesh.ops.create_cube(bm_lip, size=1.0, matrix=Matrix.Translation((2.24, sy - sgn * 0.23, 0.68)) @ rot_x @ Matrix.Diagonal((0.42, 0.04, 0.46, 1.0)))
        for dz_l in (-0.22, 0.22):
            bmesh.ops.create_cube(bm_lip, size=1.0, matrix=Matrix.Translation((2.26, sy, 0.68 + dz_l)) @ rot_x @ Matrix.Diagonal((0.38, 0.48, 0.042, 1.0)))
        bmesh.ops.create_cone(bm_fan, cap_ends=True, segments=18, radius1=0.14, radius2=0.04, depth=0.20, matrix=Matrix.Translation((2.16, sy, 0.68)) @ rot_y90)
    out.append(_link_bm(col, "Hero_Intake_DarkDepth", bm_int, mats.get("jet_nozzle_soot", mats["jet_tire_rubber"]), jet_root, smooth=False))
    out.append(_link_bm(col, "Hero_Intake_CowlingLips", bm_lip, mats["jet_airframe_dark"], jet_root, smooth=True, edge_split_deg=36.0))
    out.append(_link_bm(col, "Hero_Intake_CompressorSpinners", bm_fan, mats["jet_nozzle_titanium"], jet_root, smooth=True))
    return out


def _build_flaps_and_markings(col: Any, jet_root: Any, mats: dict[str, Any], z_off: float) -> list[Any]:
    """Drooped 36deg F/A-18E trailing-edge flaps, low-vis markings, wingtip Red/Green nav lights & tail strobes."""
    out: list[Any] = []
    bm_fl, bm_mk = bmesh.new(), bmesh.new()
    for sgn in (1.0, -1.0):
        m_fl = Matrix.Translation((-3.78, sgn * 2.98, 0.86 + z_off)) @ Euler((0.0, math.radians(36.0), math.radians(-8.0 * sgn)), "XYZ").to_matrix().to_4x4()
        bmesh.ops.create_cube(bm_fl, size=1.0, matrix=m_fl @ Matrix.Diagonal((0.86, 2.38, 0.068, 1.0)))
        for fy in (2.25, 3.65):
            bmesh.ops.create_cone(bm_fl, cap_ends=True, segments=14, radius1=0.048, radius2=0.016, depth=0.72, matrix=Matrix.Translation((-3.52, sgn * fy, 0.88 + z_off)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Y"))
        bmesh.ops.create_cube(bm_mk, size=1.0, matrix=Matrix.Translation((-4.20, sgn * 1.18, 0.72 + z_off)) @ Matrix.Diagonal((0.92, 0.022, 0.14, 1.0)))
    bmesh.ops.bevel(bm_fl, geom=[e for e in bm_fl.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(50.0)], offset=0.008, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(_link_bm(col, "Hero_Drooped_TrailingFlaps", bm_fl, mats["jet_airframe_grey"], jet_root, smooth=True, edge_split_deg=34.0))
    out.append(_link_bm(col, "Hero_LowVis_NavalMarkings", bm_mk, mats.get("jet_lowvis_marking", mats["jet_airframe_dark"]), jet_root, smooth=False))
    # Wingtip Navigation Lights (Port Red Y=+6.22m, Starboard Green Y=-6.22m) & Twin Tail Anti-Collision Strobes
    for nm, pos, m_key in (("Hero_NavLight_PortRed", (-2.65, 6.22, 1.00 + z_off), "nav_light_red"), ("Hero_NavLight_StbdGreen", (-2.65, -6.22, 1.00 + z_off), "nav_light_green"), ("Hero_TailStrobe_Port", (-7.10, 2.10, 3.55 + z_off), "nav_light_strobe"), ("Hero_TailStrobe_Stbd", (-7.10, -2.10, 3.55 + z_off), "nav_light_strobe")):
        bm_n = bmesh.new()
        bmesh.ops.create_icosphere(bm_n, subdivisions=2, radius=0.062, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((1.45, 0.85, 0.85, 1.0)))
        n_obj = _link_bm(col, nm, bm_n, mats.get(m_key, mats["landing_light"]), jet_root, smooth=True)
        n_obj.visible_shadow = False; out.append(n_obj)
    return out


def clean_fa18_airframe_and_canopy(col: Any, jet_root: Any, airframe: Any, air_meshes: list[Any], mats: dict[str, Any], z_off: float) -> list[Any]:
    """Weld STL seams, taper wings/stabs, strip jagged canopy & nozzle stubs, seat bubble canopy, F414 nozzles & nav lights."""
    bpy.context.view_layer.update()
    inv_jet = jet_root.matrix_world.inverted()
    for m in air_meshes:
        canopy_idxs = {i for i, s in enumerate(m.material_slots) if s.material and any(k in s.material.name.lower() for k in ("canopy", "glass"))}
        bm = bmesh.new(); bm.from_mesh(m.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0006)
        m_to_jet = inv_jet @ m.matrix_world
        dead = []
        for f in bm.faces:
            c = m_to_jet @ f.calc_center_median(); cz_air = c.z - z_off
            if f.material_index in canopy_idxs or (1.32 <= c.x <= 5.48 and abs(c.y) <= 0.56 and cz_air >= 1.60) or (c.x < -8.08 and abs(c.y) < 1.12 and cz_air < 1.12):
                dead.append(f)
        if dead: bmesh.ops.delete(bm, geom=dead, context="FACES")
        _taper_airfoil_mesh(bm, m_to_jet, z_off)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(m.data); bm.free()
        for p in m.data.polygons: p.use_smooth = True
        mod = m.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle, mod.split_angle, mod.use_edge_sharp = True, math.radians(34.0), True
        for idx, _ in enumerate(m.material_slots): m.data.materials[idx] = mats["jet_airframe_grey"]
    return [_build_bubble_glass(col, jet_root, mats, z_off), *_build_sill_frame_and_tub(col, jet_root, mats, z_off), *_build_f414_nozzles(col, jet_root, mats), *_build_flaps_and_markings(col, jet_root, mats, z_off)]

