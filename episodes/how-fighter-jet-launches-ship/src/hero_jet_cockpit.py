"""hero_jet_cockpit.py — Sculpted F/A-18E Bubble Canopy, Dark Tactical Naval Pilot, HUD & 16-Petal F414 Nozzles (Ep #16, <= 290 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

# Measured F/A-18E fuselage sill stations in pure airframe space (+X nose, Z=0 belly)
_CANOPY_STATIONS: tuple[tuple[float, float, float, float], ...] = (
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
    pts = _CANOPY_STATIONS
    f = max(0.0, min(1.0, u)) * (len(pts) - 1)
    i = min(len(pts) - 2, int(f))
    t = f - i
    s = t * t * (3.0 - 2.0 * t)
    p0, p1 = pts[i], pts[i + 1]
    return tuple(p0[k] + (p1[k] - p0[k]) * s for k in range(4))  # type: ignore[return-value]


def _link_bm(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = True, edge_split_deg: float = 0.0) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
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
        mod.use_edge_angle, mod.split_angle = True, math.radians(edge_split_deg)
    return obj


def _build_bubble_glass(col: Any, parent: Any, mats: dict[str, Any], x_off: float, z_off: float) -> Any:
    """Pristine 36x28 smooth teardrop polycarbonate canopy dome seated cleanly above sill rail."""
    bm = bmesh.new()
    n_u, n_v = 36, 28
    rings: list[list[Any]] = []
    for iu in range(n_u):
        x, hw, zs, zc = _sample_profile(iu / (n_u - 1))
        hw_g = hw * 0.94
        z_base = zs + z_off + 0.025
        h_dome = max(0.03, (zc - zs) + 0.015)
        row: list[Any] = []
        for iv in range(n_v):
            ang = math.pi * iv / (n_v - 1)
            row.append(bm.verts.new((x + x_off, hw_g * math.cos(ang), z_base + h_dome * (max(0.0, math.sin(ang)) ** 0.86))))
        rings.append(row)
    for iu in range(n_u - 1):
        for iv in range(n_v - 1):
            bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv + 1], rings[iu][iv + 1]))
    for end_row, rev in ((rings[0], True), (rings[-1], False)):
        c_v = bm.verts.new((end_row[0].co.x, 0.0, min(v.co.z for v in end_row)))
        for iv in range(n_v - 1):
            bm.faces.new((end_row[iv + 1], end_row[iv], c_v) if rev else (end_row[iv], end_row[iv + 1], c_v))
    obj = _link_bm(col, "Hero_FA18_CanopyGlass", bm, mats["jet_canopy_glass"], parent, smooth=True)
    obj.visible_shadow = False
    return obj


def _build_cockpit_and_pilot(col: Any, parent: Any, mats: dict[str, Any], x_off: float, z_off: float) -> list[Any]:
    """Matte-dark cockpit tub, sill rail, windscreen bow, Martin-Baker headbox, dark-helmeted naval aviator & green HUD."""
    dk_m = mats["wheel_well_dark"]
    rad_m = mats["jet_radome_dark"]
    helm_m = mats["jet_helmet_dark"]
    vis_m = mats["jet_visor_dark"]
    out: list[Any] = []

    # 1. Solid dark cockpit tub & perimeter sill frame rail (zero gaps)
    bm_t = bmesh.new()
    n_s, t_rings = 22, []
    for i in range(n_s):
        x, hw, zs, _ = _sample_profile(i / (n_s - 1))
        xp, zb = x + x_off, zs + z_off
        w_out, w_in = hw + 0.032, hw * 0.84
        pts = (
            (xp, w_out, zb + 0.055), (xp, w_out + 0.025, zb - 0.045),
            (xp, w_in, zb - 0.34), (xp, -w_in, zb - 0.34),
            (xp, -w_out - 0.025, zb - 0.045), (xp, -w_out, zb + 0.055),
            (xp, -w_in, zb + 0.030), (xp, w_in, zb + 0.030),
        )
        t_rings.append([bm_t.verts.new(p) for p in pts])
    mp = len(t_rings[0])
    for i in range(n_s - 1):
        for j in range(mp):
            jn = (j + 1) % mp
            bm_t.faces.new((t_rings[i][j], t_rings[i + 1][j], t_rings[i + 1][jn], t_rings[i][jn]))
    bm_t.faces.new(list(reversed(t_rings[0])))
    bm_t.faces.new(t_rings[-1])
    out.append(_link_bm(col, "Hero_Canopy_SillFrame", bm_t, rad_m, parent, smooth=True, edge_split_deg=36.0))

    # 2. Forward windscreen bow arch & aft canopy hoop hugging bubble dome
    for nm, u_bow, tilt_x, rad_t in (("Hero_Canopy_WindscreenBow", 0.69, -0.18, 0.032), ("Hero_Canopy_AftHoop", 0.14, 0.14, 0.028)):
        bm_b = bmesh.new()
        x0, hw, zs, zc = _sample_profile(u_bow)
        hw_b, zb, hd = hw * 0.96, zs + z_off + 0.02, (zc - zs) + 0.022
        arch_rings = []
        for iv in range(19):
            ang = math.pi * iv / 18.0
            ca, sa = math.cos(ang), max(0.0, math.sin(ang))
            px, py, pz = x0 + x_off + tilt_x * sa, hw_b * ca, zb + hd * (sa ** 0.86)
            row = []
            for k in range(8):
                ka = 2.0 * math.pi * k / 8.0
                row.append(bm_b.verts.new((px + rad_t * math.cos(ka), py + ca * rad_t * math.sin(ka), pz + sa * rad_t * math.sin(ka))))
            arch_rings.append(row)
        for iv in range(18):
            for k in range(8):
                kn = (k + 1) % 8
                bm_b.faces.new((arch_rings[iv][k], arch_rings[iv + 1][k], arch_rings[iv + 1][kn], arch_rings[iv][kn]))
        out.append(_link_bm(col, nm, bm_b, rad_m, parent, smooth=True))

    # 3. Martin-Baker SJU-17 ejection seat back, headbox, glare shield & pilot dark flight-suit shoulders
    bm_i = bmesh.new()
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((2.76 + x_off, 0.0, 1.82 + z_off)) @ Matrix.Rotation(math.radians(-16.0), 4, "Y") @ Matrix.Diagonal((0.24, 0.44, 0.64, 1.0)))
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((2.68 + x_off, 0.0, 2.13 + z_off)) @ Matrix.Rotation(math.radians(-14.0), 4, "Y") @ Matrix.Diagonal((0.20, 0.30, 0.20, 1.0)))
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((3.04 + x_off, 0.0, 1.66 + z_off)) @ Matrix.Diagonal((0.36, 0.56, 0.24, 1.0)))
    bmesh.ops.create_cube(bm_i, size=1.0, matrix=Matrix.Translation((4.52 + x_off, 0.0, 1.70 + z_off)) @ Matrix.Rotation(math.radians(12.0), 4, "Y") @ Matrix.Diagonal((0.72, 0.56, 0.24, 1.0)))
    bmesh.ops.bevel(bm_i, geom=list(bm_i.edges), offset=0.015, segments=2, affect="EDGES", clamp_overlap=True)
    out.append(_link_bm(col, "Hero_FA18_CockpitTub", bm_i, dk_m, parent, smooth=True))

    # 4. Dark tactical naval flight helmet (matte olive-charcoal, NEVER white sphere!) + glossy smoked wraparound visor + O2 mask
    bm_h = bmesh.new()
    bmesh.ops.create_icosphere(bm_h, subdivisions=3, radius=0.145, matrix=Matrix.Translation((3.08 + x_off, 0.0, 1.96 + z_off)) @ Matrix.Diagonal((1.12, 0.94, 1.02, 1.0)))
    # Helmet visor brow housing & side earcups for realistic silhouette
    bmesh.ops.create_icosphere(bm_h, subdivisions=2, radius=0.132, matrix=Matrix.Translation((3.12 + x_off, 0.0, 2.02 + z_off)) @ Matrix.Diagonal((1.05, 0.92, 0.65, 1.0)))
    out.append(_link_bm(col, "Hero_FA18_PilotHelmet", bm_h, helm_m, parent, smooth=True))

    bm_v = bmesh.new()
    bmesh.ops.create_icosphere(bm_v, subdivisions=3, radius=0.136, matrix=Matrix.Translation((3.14 + x_off, 0.0, 1.945 + z_off)) @ Matrix.Diagonal((1.04, 0.96, 0.72, 1.0)))
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=14, radius1=0.056, radius2=0.032, depth=0.13, matrix=Matrix.Translation((3.21 + x_off, 0.0, 1.86 + z_off)) @ Matrix.Rotation(math.radians(74.0), 4, "Y"))
    bmesh.ops.create_cone(bm_v, cap_ends=True, segments=12, radius1=0.022, radius2=0.022, depth=0.18, matrix=Matrix.Translation((3.20 + x_off, 0.0, 1.75 + z_off)) @ Matrix.Rotation(math.radians(18.0), 4, "Y"))
    out.append(_link_bm(col, "Hero_FA18_PilotVisor", bm_v, vis_m, parent, smooth=True))

    # 5. Green-tinted angled HUD combiner glass + dual titanium frame struts
    bm_hud = bmesh.new()
    bmesh.ops.create_cube(bm_hud, size=1.0, matrix=Matrix.Translation((4.24 + x_off, 0.0, 1.92 + z_off)) @ Matrix.Rotation(math.radians(-42.0), 4, "Y") @ Matrix.Diagonal((0.010, 0.24, 0.22, 1.0)))
    hud_obj = _link_bm(col, "Hero_FA18_HudGlass", bm_hud, mats["hud_green"], parent, smooth=False)
    hud_obj.visible_shadow = False
    out.append(hud_obj)
    return out


def _add_conical_petal(bm: Any, x0: float, x1: float, r0_in: float, r0_out: float, r1_in: float, r1_out: float, ang_c: float, half_ang: float, sy: float, nz: float, n_sub: int = 4) -> None:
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


def build_f414_nozzles_and_markings(col: Any, parent: Any, mats: dict[str, Any], x_off: float, z_off: float) -> list[Any]:
    """Sealed aft twin-nacelle fairing, heat-scorched titanium engine shrouds, 16-petal F414 nozzles & low-vis US Navy tail/flank trim."""
    rot_y90 = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    nozzle_y, nozzle_z = 0.555, 0.70 + z_off
    out: list[Any] = []

    # 1. Aft twin-nacelle fairing bridge + dark weathered heat-scorched metallic titanium aft engine bay shrouds
    bm_br, bm_ti = bmesh.new(), bmesh.new()
    bmesh.ops.create_cube(bm_br, size=1.0, matrix=Matrix.Translation((-7.52 + x_off, 0.0, 0.74 + z_off)) @ Matrix.Diagonal((0.68, 1.12, 0.70, 1.0)))
    bmesh.ops.create_cube(bm_ti, size=1.0, matrix=Matrix.Translation((-7.92 + x_off, 0.0, 0.72 + z_off)) @ Matrix.Diagonal((0.56, 1.10, 0.68, 1.0)))
    for sy in (nozzle_y, -nozzle_y):
        bmesh.ops.create_cone(bm_br, cap_ends=True, segments=48, radius1=0.470, radius2=0.515, depth=0.54, matrix=Matrix.Translation((-7.50 + x_off, sy, nozzle_z)) @ rot_y90)
        bmesh.ops.create_cone(bm_ti, cap_ends=True, segments=48, radius1=0.456, radius2=0.492, depth=0.62, matrix=Matrix.Translation((-7.86 + x_off, sy, nozzle_z)) @ rot_y90)
    out.append(_link_bm(col, "Hero_FA18_AftNacelleBridge", bm_br, mats["jet_airframe_grey"], parent, smooth=True, edge_split_deg=36.0))
    out.append(_link_bm(col, "Hero_FA18_AftEngineShroud", bm_ti, mats["jet_aft_titanium"], parent, smooth=True, edge_split_deg=36.0))

    for side, sy in (("L", nozzle_y), ("R", -nozzle_y)):
        # Titanium shroud collar
        bm_sh = bmesh.new()
        segs, r_fo, r_fi, r_ao, r_ai = 48, [], [], [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            r_fo.append(bm_sh.verts.new((-7.98 + x_off, sy + 0.458 * ca, nozzle_z + 0.458 * sa)))
            r_fi.append(bm_sh.verts.new((-7.98 + x_off, sy + 0.415 * ca, nozzle_z + 0.415 * sa)))
            r_ao.append(bm_sh.verts.new((-8.30 + x_off, sy + 0.422 * ca, nozzle_z + 0.422 * sa)))
            r_ai.append(bm_sh.verts.new((-8.30 + x_off, sy + 0.392 * ca, nozzle_z + 0.392 * sa)))
        for i in range(segs):
            j = (i + 1) % segs
            bm_sh.faces.new((r_fo[i], r_ao[i], r_ao[j], r_fo[j]))
            bm_sh.faces.new((r_fi[j], r_ai[j], r_ai[i], r_fi[i]))
            bm_sh.faces.new((r_ai[i], r_ai[j], r_ao[j], r_ao[i]))
            bm_sh.faces.new((r_fo[i], r_fo[j], r_fi[j], r_fi[i]))
        out.append(_link_bm(col, f"Hero_Nozzle_Shroud_{side}", bm_sh, mats["jet_aft_titanium"], parent, smooth=True, edge_split_deg=34.0))

        # Continuous inner titanium seal liner
        bm_lin = bmesh.new()
        bmesh.ops.create_cone(bm_lin, cap_ends=False, segments=48, radius1=0.342, radius2=0.386, depth=0.62, matrix=Matrix.Translation((-8.54 + x_off, sy, nozzle_z)) @ rot_y90)
        out.append(_link_bm(col, f"Hero_Nozzle_InnerLiner_{side}", bm_lin, mats["jbd_scorch_steel"], parent, smooth=True))

        # 16 smooth beveled weathered titanium turkey-feather petals
        bm_p = bmesh.new()
        for ip in range(16):
            _add_conical_petal(bm_p, -8.24 + x_off, -8.86 + x_off, 0.389, 0.400, 0.345, 0.356, ip * (2.0 * math.pi / 16.0), math.radians(10.5), sy, nozzle_z, n_sub=4)
        bmesh.ops.recalc_face_normals(bm_p, faces=list(bm_p.faces))
        bmesh.ops.bevel(bm_p, geom=[e for e in bm_p.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(52.0)], offset=0.0028, segments=2, affect="EDGES", clamp_overlap=True)
        out.append(_link_bm(col, f"Hero_Nozzle_Petals_{side}", bm_p, mats["jet_nozzle_titanium"], parent, smooth=True, edge_split_deg=38.0))

        # Deep matte soot liner + recessed flameholder glow ring (driven by Flameholder_Glow value)
        bm_in = bmesh.new()
        bmesh.ops.create_cone(bm_in, cap_ends=True, segments=36, radius1=0.320, radius2=0.368, depth=0.86, matrix=Matrix.Translation((-8.38 + x_off, sy, nozzle_z)) @ rot_y90)
        out.append(_link_bm(col, f"Hero_Nozzle_SootInterior_{side}", bm_in, mats["jet_nozzle_soot"], parent, smooth=True))

        bm_fh = bmesh.new()
        for r_ring in (0.17, 0.255):
            for k in range(24):
                a = 2.0 * math.pi * k / 24.0
                bmesh.ops.create_cube(bm_fh, size=1.0, matrix=Matrix.Translation((-8.20 + x_off, sy + r_ring * math.cos(a), nozzle_z + r_ring * math.sin(a))) @ Matrix.Rotation(a, 4, "X") @ Matrix.Diagonal((0.06, 0.024, 0.048, 1.0)))
        bmesh.ops.create_cone(bm_fh, cap_ends=True, segments=24, radius1=0.11, radius2=0.02, depth=0.22, matrix=Matrix.Translation((-8.18 + x_off, sy, nozzle_z)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Y"))
        out.append(_link_bm(col, f"Hero_Nozzle_Flameholder_{side}", bm_fh, mats["flameholder_glow"], parent, smooth=True))

    # 2. Recessed dark intakes, low-vis US Navy flank/rudder seams, squadron tail tip trim & wing flap fairings
    bm_int, bm_mk, bm_fl, bm_tm = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    for sgn in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((2.05 + x_off, sgn * 0.84, 0.90 + z_off)) @ Matrix.Rotation(math.radians(14.0 * sgn), 4, "X") @ Matrix.Diagonal((0.36, 0.44, 0.42, 1.0)))
        bmesh.ops.create_cube(bm_mk, size=1.0, matrix=Matrix.Translation((-4.20 + x_off, sgn * 1.18, 0.72 + z_off)) @ Matrix.Diagonal((0.92, 0.022, 0.14, 1.0)))
        # Subtle low-vis forward flank star-bar & tactical grey panel accent
        bmesh.ops.create_cube(bm_mk, size=1.0, matrix=Matrix.Translation((1.15 + x_off, sgn * 1.04, 1.08 + z_off)) @ Matrix.Diagonal((0.68, 0.018, 0.12, 1.0)))
        # Canted vertical tail rudder hinge seam line + low-vis squadron tail tip band (hugs exact 16.5 deg canted fin!)
        rot_cant = Matrix.Rotation(math.radians(-16.5 * sgn), 4, "X")
        bmesh.ops.create_cube(bm_tm, size=1.0, matrix=Matrix.Translation((-7.08 + x_off, sgn * 1.42, 2.40 + z_off)) @ rot_cant @ Matrix.Rotation(math.radians(-6.0), 4, "Y") @ Matrix.Diagonal((0.024, 0.138, 1.84, 1.0)))
        bmesh.ops.create_cube(bm_tm, size=1.0, matrix=Matrix.Translation((-6.55 + x_off, sgn * 1.66, 3.24 + z_off)) @ rot_cant @ Matrix.Diagonal((2.28, 0.128, 0.14, 1.0)))
        for fy in (2.25, 3.65):
            bmesh.ops.create_cone(bm_fl, cap_ends=True, segments=14, radius1=0.048, radius2=0.016, depth=0.72, matrix=Matrix.Translation((-3.52 + x_off, sgn * fy, 0.88 + z_off)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Y"))
    out.append(_link_bm(col, "Hero_FA18_IntakeDepth", bm_int, mats["jet_nozzle_soot"], parent, smooth=False))
    out.append(_link_bm(col, "Hero_FA18_LowVisMarkings", bm_mk, mats["jet_wing_panel"], parent, smooth=False))
    out.append(_link_bm(col, "Hero_FA18_TailTrim", bm_tm, mats["island_radar_panel"], parent, smooth=False))
    out.append(_link_bm(col, "Hero_FA18_FlapFairings", bm_fl, mats["jet_airframe_grey"], parent, smooth=True))
    return out


def build_cockpit_and_nozzles(col: Any, parent: Any, mats: dict[str, Any], x_off: float, z_off: float) -> list[Any]:
    """Assemble smooth blown bubble canopy, dark-helmeted pilot + HUD, and 16-petal weathered F414 exhaust nozzles."""
    return (
        [_build_bubble_glass(col, parent, mats, x_off, z_off)]
        + _build_cockpit_and_pilot(col, parent, mats, x_off, z_off)
        + build_f414_nozzles_and_markings(col, parent, mats, x_off, z_off)
    )
