"""hero_bunker_htvsf.py — High-Detail GBU-28 Machined Hardware, Canards/Seeker & HTVSF Micro-Electronics (<= 345 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def add_solid_nose_half(bm: Any, outer_zr: list[tuple[float, float]], cav_z: float, ri: float, segs: int = 48) -> None:
    """Watertight solid forged nose cutaway (`0..pi`) with clean separate quad strips on `Y=0` (ZERO concave N-gon)."""
    prof: list[tuple[float, float]] = []
    cav_idx = -1
    for i, (z, r) in enumerate(outer_zr):
        if i > 0 and cav_idx < 0 and prof[-1][0] < cav_z < z:
            z0, r0 = prof[-1]
            t = (cav_z - z0) / max(1e-6, z - z0)
            cav_idx = len(prof)
            prof.append((cav_z, r0 + (r - r0) * t))
        if abs(z - cav_z) < 1e-5:
            cav_idx = len(prof)
        prof.append((z, r))
    if cav_idx < 0:
        cav_idx = min(len(prof) - 2, max(1, len(prof) // 2))

    z_bot = prof[0][0]
    rings = [
        [bm.verts.new((r * math.cos(math.pi * si / segs), r * math.sin(math.pi * si / segs), z)) for z, r in prof]
        for si in range(segs + 1)
    ]
    n_p = len(prof)
    n_in = n_p - cav_idx
    in_rings = [
        [bm.verts.new((ri * math.cos(math.pi * si / segs), ri * math.sin(math.pi * si / segs), prof[cav_idx + k][0])) for k in range(n_in)]
        for si in range(segs + 1)
    ]
    v_bot, v_cav = bm.verts.new((0.0, 0.0, z_bot)), bm.verts.new((0.0, 0.0, prof[cav_idx][0]))
    v_mid = [v_bot] + [bm.verts.new((0.0, 0.0, prof[pi][0])) for pi in range(1, cav_idx)] + [v_cav]

    for si in range(segs):
        r0, r1, ir0, ir1 = rings[si], rings[si + 1], in_rings[si], in_rings[si + 1]
        for pi in range(n_p - 1):
            f = bm.faces.new((r0[pi], r1[pi], r1[pi + 1], r0[pi + 1])); f.material_index, f.smooth = 0, True
        for k in range(n_in - 1):
            fi = bm.faces.new((ir0[k], ir1[k], ir1[k + 1], ir0[k + 1])); fi.material_index, fi.smooth = 0, True
        ft = bm.faces.new((r0[-1], r1[-1], ir1[-1], ir0[-1])); ft.material_index, ft.smooth = 1, False
        fb = bm.faces.new((v_bot, r1[0], r0[0])); fb.material_index, fb.smooth = 1, False
        fc = bm.faces.new((v_cav, ir0[0], ir1[0])); fc.material_index, fc.smooth = 1, False

    def _fquad(verts: tuple[Any, ...]) -> None:
        f = bm.faces.new(verts); f.material_index, f.smooth = 1, False

    # Solid forged steel horizontal quad strips below `cav_z` (100% outward -Y normals, ZERO N-gons)
    for pi in range(cav_idx - 1):
        _fquad((rings[-1][pi], v_mid[pi], v_mid[pi + 1], rings[-1][pi + 1]))
        _fquad((v_mid[pi], rings[0][pi], rings[0][pi + 1], v_mid[pi + 1]))
    p_tr = cav_idx - 1
    _fquad((rings[-1][p_tr], v_mid[p_tr], in_rings[-1][0], rings[-1][cav_idx]))
    _fquad((v_mid[p_tr], v_cav, in_rings[-1][0]))
    _fquad((v_mid[p_tr], in_rings[0][0], v_cav))
    _fquad((v_mid[p_tr], rings[0][p_tr], rings[0][cav_idx], in_rings[0][0]))
    # Separate left & right forged wall quad strips above `cav_z`
    for k in range(n_in - 1):
        pi = cav_idx + k
        _fquad((rings[-1][pi], in_rings[-1][k], in_rings[-1][k + 1], rings[-1][pi + 1]))
        _fquad((in_rings[0][k], rings[0][pi], rings[0][pi + 1], in_rings[0][k + 1]))


def add_solid_half_cyl(
    bm: Any, z0: float, z1: float, rad: float, y_off: float = 0.002, segs: int = 48,
    grooves_z: tuple[float, ...] = (0.96, 1.48, 2.00, 2.52),
) -> None:
    """Cast PBXN-109 half-cylinder (`0..pi`) with visible recessed dark front charge-block seams & liner bands."""
    # Each entry: (z, outer_rad, front_y, is_liner_seam)
    prof: list[tuple[float, float, float, bool]] = [(z0, rad - 0.003, y_off + 0.008, True), (z0 + 0.014, rad, y_off, False)]
    for gz in grooves_z:
        if z0 + 0.05 < gz < z1 - 0.05:
            prof.extend((
                (gz - 0.018, rad, y_off, False),
                (gz - 0.009, rad - 0.006, y_off + 0.016, True),
                (gz + 0.009, rad - 0.006, y_off + 0.016, True),
                (gz + 0.018, rad, y_off, False),
            ))
    prof.extend(((z1 - 0.014, rad, y_off, False), (z1, rad - 0.003, y_off + 0.008, True)))

    rings = []
    for si in range(segs + 1):
        ang = math.pi * si / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for z, r, yf, _ in prof:
            yv = yf if (si == 0 or si == segs) else max(yf, y_off + r * sa)
            ring.append(bm.verts.new((r * ca, yv, z)))
        rings.append(ring)

    vb, vt = bm.verts.new((0.0, prof[0][2], z0)), bm.verts.new((0.0, prof[-1][2], z1))
    n_p = len(prof)
    for si in range(segs):
        r0, r1 = rings[si], rings[si + 1]
        for pi in range(n_p - 1):
            mi = 1 if (prof[pi][3] and prof[pi + 1][3]) else 0
            f = bm.faces.new((r0[pi], r1[pi], r1[pi + 1], r0[pi + 1])); f.material_index, f.smooth = mi, True
        fb = bm.faces.new((vb, r1[0], r0[0])); fb.material_index, fb.smooth = 1, False
        ft = bm.faces.new((vt, r0[-1], r1[-1])); ft.material_index, ft.smooth = 1, False
    # Clean horizontal front quad strips showing recessed dark charge-block seams across Y=0.002 cut face
    for pi in range(n_p - 1):
        mi = 1 if (prof[pi][3] or prof[pi + 1][3]) else 0
        ff = bm.faces.new((rings[-1][pi], rings[0][pi], rings[0][pi + 1], rings[-1][pi + 1]))
        ff.material_index, ff.smooth = mi, False


def _add_cyl(bm: Any, loc: tuple[float, float, float], r1: float, r2: float, depth: float, *, segs: int = 12, rot_xyz: tuple[float, float, float] = (0.0, 0.0, 0.0), mat_idx: int = 0) -> None:
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    xf = Matrix.Translation(loc) @ Euler(rot_xyz, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xf, verts=res["verts"])
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = segs > 8


def _add_canard_blade(bm: Any, side_x: float, z0: float, z1: float, r_in: float, r_out: float, y_c: float, thick: float, mat_idx: int = 0) -> None:
    """Swept trapezoidal beveled diamond-airfoil laser-guidance canard fin strictly inside borehole R<=0.207m."""
    p = [
        bm.verts.new((side_x * r_in, y_c, z0)),
        bm.verts.new((side_x * r_out, y_c, z0 + 0.14)),
        bm.verts.new((side_x * r_out, y_c, z1)),
        bm.verts.new((side_x * r_in, y_c, z1 - 0.02)),
        bm.verts.new((side_x * (r_in + 0.015), y_c - thick, 0.5 * (z0 + z1))),
        bm.verts.new((side_x * (r_out - 0.012), y_c - thick * 0.55, 0.5 * (z0 + 0.14 + z1))),
        bm.verts.new((side_x * (r_in + 0.015), y_c + thick, 0.5 * (z0 + z1))),
        bm.verts.new((side_x * (r_out - 0.012), y_c + thick * 0.55, 0.5 * (z0 + 0.14 + z1))),
    ]
    tris = (
        (0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5),
        (1, 0, 6, 7), (7, 6, 3, 2), (0, 3, 6), (2, 1, 7),
    )
    for idxs in tris:
        try:
            f = bm.faces.new([p[i] for i in idxs])
            f.material_index, f.smooth = mat_idx, False
        except ValueError:
            pass


def build_gbu28_machined_hardware(
    col: Any, parent: Any, mats: dict[str, Any], *,
    cut_open_f: int, cut_sealed_f: int, link_bm: Any, add_box: Any,
) -> dict[str, Any]:
    """External steel suspension lugs, bolted collar flanges/hex bolts, canard actuators & Paveway seeker gimbal."""
    # 1. Radial CNC hex bolts on nose/stencil/casing/tail flanges + axial cutaway seam bolts (strictly R <= 0.206m)
    bm_b = bmesh.new()
    flange_rings = (
        (0.952, 0.197, 9, 14.0, 166.0), (1.008, 0.197, 9, 14.0, 166.0),
        (1.342, 0.193, 12, 15.0, 345.0), (1.758, 0.193, 12, 15.0, 345.0),
        (3.002, 0.197, 9, 14.0, 166.0), (3.064, 0.168, 7, 18.0, 162.0),
    )
    for z_r, r_b, cnt, d0, d1 in flange_rings:
        for i in range(cnt):
            ang = math.radians(d0 + (d1 - d0) * (i / max(1, cnt - 1)))
            nx, ny = math.cos(ang), math.sin(ang)
            loc = ((r_b + 0.0045) * nx, (r_b + 0.0045) * ny, z_r)
            rot = Vector((nx, ny, 0.0)).to_track_quat("Z", "Y").to_euler("XYZ")
            _add_cyl(bm_b, loc, 0.0082, 0.0076, 0.009, segs=6, rot_xyz=(rot.x, rot.y, rot.z), mat_idx=0)
            _add_cyl(bm_b, (r_b * nx, r_b * ny, z_r), 0.0110, 0.0110, 0.003, segs=12, rot_xyz=(rot.x, rot.y, rot.z), mat_idx=1)
    for sx in (-1.0, 1.0):
        for zb in (0.952, 1.010, 1.240, 1.980, 2.340, 2.700, 3.002):
            _add_cyl(bm_b, (sx * 0.151, -0.0025, zb), 0.0068, 0.0062, 0.005, segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    bolts = link_bm("Hero_GBU28_HexBolts", bm_b, [mats["gbu_bolt_steel"], mats["gbu_brass_ring"]], col, parent=parent, smooth=False)

    # 2. External NATO forged steel suspension lugs + bolted saddle plates on upper & lower casing shoulders (R <= 0.207m)
    bm_l = bmesh.new()
    for z_lug in (1.44, 2.22):
        for ang_deg in (20.0, 160.0):
            ang = math.radians(ang_deg)
            nx, ny = math.cos(ang), math.sin(ang)
            rot_z = ang - math.pi * 0.5
            xf = Matrix.Translation((0.184 * nx, 0.184 * ny, z_lug)) @ Matrix.Rotation(rot_z, 4, "Z")
            # Saddle baseplate + twin forged stanchions + cross lifting bail
            parts = (
                ((-0.024, 0.024), (-0.002, 0.008), (-0.044, 0.044)),
                ((-0.012, 0.012), (0.006, 0.021), (-0.032, -0.018)),
                ((-0.012, 0.012), (0.006, 0.021), (0.018, 0.032)),
                ((-0.011, 0.011), (0.014, 0.023), (-0.032, 0.032)),
            )
            for (x0, x1), (y0, y1), (z0, z1) in parts:
                res = bmesh.ops.create_cube(bm_l, size=1.0)
                m = xf @ Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
                bmesh.ops.transform(bm_l, matrix=m, verts=res["verts"])
    lugs = link_bm("Hero_GBU28_SuspensionLugs", bm_l, [mats["gbu_bolt_steel"]], col, parent=parent, smooth=False, bevel_m=0.0014)

    # 3. Laser-guidance canard actuator fins + servo pods + Paveway optical seeker gimbal bezel (R <= 0.207m)
    bm_c = bmesh.new()
    for sx in (-1.0, 1.0):
        _add_canard_blade(bm_c, sx, 0.255, 0.625, 0.082, 0.206, 0.016, 0.0075, mat_idx=0)
        _add_cyl(bm_c, (sx * 0.132, 0.018, 0.440), 0.016, 0.016, 0.088, segs=14, rot_xyz=(0.0, 0.0, 0.0), mat_idx=2)
        _add_cyl(bm_c, (sx * 0.148, 0.018, 0.440), 0.011, 0.011, 0.018, segs=12, rot_xyz=(0.0, math.pi * 0.5, 0.0), mat_idx=1)
    # Paveway optical seeker brass gimbal ring, titanium trunnion yoke & bolted retention collar (Z=0.06..0.22)
    _add_cyl(bm_c, (0.0, -0.016, 0.092), 0.049, 0.049, 0.016, segs=24, mat_idx=1)
    _add_cyl(bm_c, (0.0, -0.016, 0.172), 0.064, 0.058, 0.022, segs=24, mat_idx=2)
    for sx in (-1.0, 1.0):
        _add_cyl(bm_c, (sx * 0.052, -0.016, 0.092), 0.007, 0.007, 0.016, segs=8, rot_xyz=(0.0, math.pi * 0.5, 0.0), mat_idx=2)
    for i in range(8):
        ang = 2.0 * math.pi * (i / 8.0)
        _add_cyl(bm_c, (0.061 * math.cos(ang), -0.016 + 0.061 * math.sin(ang), 0.172), 0.0045, 0.0045, 0.008, segs=6, rot_xyz=(0.0, math.pi * 0.5, ang), mat_idx=1)
    canards = link_bm("Hero_GBU28_CanardSeeker", bm_c, [mats["gbu_tail_steel"], mats["gbu_brass_ring"], mats["gbu_bolt_steel"]], col, parent=parent, smooth=False, edge_split_deg=38.0)

    for obj in (bolts, lugs):
        SA.keyframe_visibility(obj, ((cut_open_f, cut_sealed_f - 1),), total_frames=C.TOTAL_FRAMES)
    # Delicate nose seeker gimbal & guidance canards shear off at concrete slab impact (f=455)
    SA.keyframe_visibility(canards, ((cut_open_f, int(C.EV["concrete_impact"]) - 1),), total_frames=C.TOTAL_FRAMES)
    return {"bolts": bolts, "lugs": lugs, "canards": canards}


def _add_sonar_torus(bm: Any, maj_r: float, min_r: float, y_pos: float, seg_u: int = 48, seg_v: int = 10) -> None:
    """Thin circular sonar ring in the XZ plane at `y=y_pos` (ZERO solid sphere fill, ZERO slab intersection)."""
    rings = [
        [bm.verts.new(((maj_r + min_r * math.cos(2.0 * math.pi * iv / seg_v)) * math.cos(2.0 * math.pi * iu / seg_u),
                       y_pos + min_r * math.sin(2.0 * math.pi * iv / seg_v),
                       (maj_r + min_r * math.cos(2.0 * math.pi * iv / seg_v)) * math.sin(2.0 * math.pi * iu / seg_u)))
         for iv in range(seg_v)]
        for iu in range(seg_u)
    ]
    for iu in range(seg_u):
        r0, r1 = rings[iu], rings[(iu + 1) % seg_u]
        for iv in range(seg_v):
            jv = (iv + 1) % seg_v
            f = bm.faces.new((r0[iv], r1[iv], r1[jv], r0[jv])); f.smooth = True


def build_htvsf_electronics(
    col: Any, fuze_root: Any, mats: dict[str, Any], *,
    cut_open_f: int, cut_sealed_f: int, link_bm: Any, add_box: Any, set_mat_val: Any,
) -> dict[str, Any]:
    """High-detail HTVSF shock-cradle, PCB, piezo accelerometer, IC, gold leads, SMD caps, traces, LEDs & sonar rings."""
    bm_p = bmesh.new(); add_box(bm_p, -0.082, 0.082, 0.012, 0.028, -0.220, 0.260, bevel=0.0025)
    pcb = link_bm("Hero_HTVSF_PCB", bm_p, [mats["htvsf_pcb"]], col, parent=fuze_root)
    bm_ic = bmesh.new(); add_box(bm_ic, -0.036, 0.036, -0.008, 0.009, -0.055, 0.055, bevel=0.0020)
    ic = link_bm("Hero_HTVSF_IC_Chip", bm_ic, [mats["htvsf_ic_chip"]], col, parent=fuze_root)

    # Machined aerospace shock-isolation cradle behind PCB (Y=0.032..0.072, R<=0.104 < CutTailBay ri=0.112 -> 0 BVH!)
    bm_cr = bmesh.new()
    add_box(bm_cr, -0.086, 0.086, 0.033, 0.056, -0.236, 0.272, bevel=0.003)
    for sx in (-0.074, 0.074):
        for sz in (-0.205, 0.242):
            _add_cyl(bm_cr, (sx, 0.0305, sz), 0.0085, 0.0085, 0.004, segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=1)
    _add_cyl(bm_cr, (0.0, 0.001, 0.106), 0.019, 0.017, 0.018, segs=20, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=1)
    _add_cyl(bm_cr, (0.0, -0.009, 0.106), 0.011, 0.011, 0.005, segs=16, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    for sx in (-0.058, 0.058):
        _add_cyl(bm_cr, (sx, 0.002, -0.158), 0.012, 0.012, 0.014, segs=16, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    _add_cyl(bm_cr, (0.0, 0.018, -0.262), 0.014, 0.010, 0.048, segs=16, mat_idx=1)
    cradle = link_bm("Hero_HTVSF_ShockCradle", bm_cr, [mats["htvsf_cradle_alloy"], mats["gbu_brass_ring"]], col, parent=fuze_root)

    bm_g = bmesh.new()
    for sx in (-1.0, 1.0):
        for zi in range(6):
            zp = -0.042 + zi * 0.0168
            add_box(bm_g, sx * 0.038, sx * 0.056, -0.003, 0.009, zp - 0.003, zp + 0.003, bevel=0.0005)
    for sz in (-1.0, 1.0):
        for xi in range(4):
            xp = -0.024 + xi * 0.016
            add_box(bm_g, xp - 0.003, xp + 0.003, -0.003, 0.009, sz * 0.058, sz * 0.078, bevel=0.0005)
    for xi in range(6):
        xp = -0.040 + xi * 0.016
        add_box(bm_g, xp - 0.0028, xp + 0.0028, 0.003, 0.010, -0.214, -0.188, bevel=0.0004)
    leads = link_bm("Hero_HTVSF_Gold_Leads", bm_g, [mats["htvsf_gold_leads"]], col, parent=fuze_root)

    bm_smd = bmesh.new()
    for sx in (-1.0, 1.0):
        for zp in (-0.115, -0.084, -0.056, 0.088, 0.116, 0.210):
            add_box(bm_smd, sx * 0.058, sx * 0.074, 0.001, 0.0095, zp - 0.006, zp + 0.006, bevel=0.0006)
    add_box(bm_smd, -0.018, 0.018, 0.000, 0.0095, -0.104, -0.086, bevel=0.001)
    smd = link_bm("Hero_HTVSF_SMD_Parts", bm_smd, [mats["htvsf_smd_ceramic"]], col, parent=fuze_root)

    bm_tr = bmesh.new()
    for lx in (-0.048, 0.0, 0.048):
        add_box(bm_tr, lx - 0.0032, lx + 0.0032, 0.0094, 0.0112, 0.082, 0.148, bevel=0.0)
    for lx in (-0.024, 0.0, 0.024):
        add_box(bm_tr, lx - 0.0032, lx + 0.0032, 0.0094, 0.0112, -0.128, -0.080, bevel=0.0)
    for sx in (-1.0, 1.0):
        add_box(bm_tr, sx * 0.049, sx * 0.055, 0.0094, 0.0112, -0.155, 0.158, bevel=0.0)
    traces = link_bm("Hero_HTVSF_Copper_Traces", bm_tr, [mats["htvsf_copper_traces"]], col, parent=fuze_root)

    def _led(name: str, loc: tuple[float, float, float], rad: float, mat: Any) -> Any:
        bm_l = bmesh.new(); bmesh.ops.create_uvsphere(bm_l, u_segments=20, v_segments=12, radius=rad)
        return link_bm(name, bm_l, [mat], col, parent=fuze_root, loc=loc)

    leds = {
        "floor_1": _led("Hero_HTVSF_LED_1", (-0.048, -0.006, 0.168), 0.014, mats["htvsf_led_floor_1"]),
        "floor_2": _led("Hero_HTVSF_LED_2", (0.000, -0.006, 0.168), 0.014, mats["htvsf_led_floor_2"]),
        "floor_3": _led("Hero_HTVSF_LED_3", (0.048, -0.006, 0.168), 0.014, mats["htvsf_led_floor_3"]),
        "arm": _led("Hero_HTVSF_LED_Arm", (0.000, -0.012, -0.145), 0.020, mats["htvsf_led_arm"]),
    }
    bm_bz = bmesh.new()
    for (bx, by, bz), br in (((-0.048, -0.001, 0.168), 0.0175), ((0.0, -0.001, 0.168), 0.0175), ((0.048, -0.001, 0.168), 0.0175), ((0.0, -0.003, -0.145), 0.0245)):
        res = bmesh.ops.create_cone(bm_bz, cap_ends=False, segments=20, radius1=br, radius2=br + 0.002, depth=0.008)
        bmesh.ops.transform(bm_bz, matrix=Matrix.Translation((bx, by, bz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"), verts=res["verts"])
    bezels = link_bm("Hero_HTVSF_LED_Bezels", bm_bz, [mats["gbu_tail_steel"]], col, parent=fuze_root)

    sonar_rings: list[Any] = []
    for ri_idx, base_r in enumerate((0.32, 0.36), start=1):
        bm_r = bmesh.new(); _add_sonar_torus(bm_r, base_r, 0.0050, -0.018, seg_u=48, seg_v=10)
        sonar_rings.append(link_bm(f"VFX_HTVSF_Sonar_Ring_{ri_idx}", bm_r, [mats["htvsf_telemetry_pulse"]], col, parent=fuze_root))

    for obj in (pcb, ic, cradle, leads, smd, traces, bezels, leds["floor_1"], leds["floor_2"], leds["floor_3"], leds["arm"]):
        SA.keyframe_visibility(obj, ((cut_open_f, cut_sealed_f - 1),), total_frames=C.TOTAL_FRAMES)
    f_sw, fa = int(C.EV["shockwave_measure"]), int(C.EV["fuze_amber_arm"])
    for rng in sonar_rings:
        SA.keyframe_visibility(rng, ((718, cut_sealed_f - 1),), total_frames=C.TOTAL_FRAMES)

    for idx in (1, 2, 3):
        fp = int(C.EV[f"floor_{idx}_ping"])
        set_mat_val(mats[f"htvsf_led_floor_{idx}"], "LED_Strength", ((1, 0.15), (725, 0.45), (740, 1.8 if idx == 1 else 0.45), (765, 0.35), (fp - 2, 0.25), (fp + 2, 26.0), (fp + 14, 14.0), (cut_sealed_f, 0.15)))
    set_mat_val(mats["htvsf_led_arm"], "LED_Strength", ((1, 0.10), (fa - 8, 0.20), (fa + 4, 34.0), (1605, 38.0), (cut_sealed_f, 0.10)))

    ring_events = (
        (736, 0.28, 7.5), (f_sw, 0.42, 11.0), (int(C.EV["open_air_drop"]), 0.44, 12.0), (int(C.EV["decel_drop_beep"]), 0.45, 13.0),
        (int(C.EV["floor_1_ping"]), 0.46, 15.0), (int(C.EV["floor_2_ping"]), 0.46, 16.0),
        (int(C.EV["floor_3_ping"]), 0.47, 17.0), (fa, 0.46, 20.0), (1598, 0.44, 18.0),
    )
    str_keys: list[tuple[int, float]] = [(1, 0.0), (716, 0.0)]
    tr_keys: list[tuple[int, float]] = [(1, 0.4), (654, 1.8), (740, 9.5)]
    for fe, r_max, s_pk in ring_events:
        str_keys.extend(((fe - 2, 1.0), (fe + 2, s_pk), (fe + 20, 1.4)))
        tr_keys.extend(((fe - 2, 2.0), (fe + 2, s_pk * 0.85), (fe + 18, 2.8)))
        for idx_r, (rng, base_r, lag) in enumerate(zip(sonar_rings, (0.32, 0.36), (0, 5))):
            s0, s1 = 0.14 / base_r, min(0.46, r_max - 0.04 * idx_r) / base_r
            for df, sc in ((-2 + lag, s0), (10 + lag, s1), (22 + lag, s0)):
                rng.scale = (sc, 1.0, sc); rng.keyframe_insert("scale", frame=fe + df)
    str_keys.extend(((1605, 18.0), (cut_sealed_f, 0.0)))
    tr_keys.extend(((1605, 14.0), (cut_sealed_f, 0.4)))
    for rng in sonar_rings:
        SA.set_fcurve_interp(rng, interp="BEZIER", data_paths=("scale",))
    set_mat_val(mats["htvsf_telemetry_pulse"], "Pulse_Strength", tuple(sorted(set(str_keys))))
    set_mat_val(mats["htvsf_telemetry_pulse"], "Pulse_Amber_Mix", ((1, 0.0), (fa - 6, 0.0), (fa + 2, 1.0), (cut_sealed_f, 1.0)))
    set_mat_val(mats["htvsf_copper_traces"], "Trace_Strength", tuple(sorted(set(tr_keys))))
    set_mat_val(mats["htvsf_copper_traces"], "Trace_Amber_Mix", ((1, 0.0), (fa - 6, 0.0), (fa + 2, 1.0), (cut_sealed_f, 1.0)))
    set_mat_val(mats["htvsf_pcb"], "PCB_Trace_Glow", ((1, 0.0), (654, 0.8), (740, 2.8), (f_sw, 3.8), (1296, 4.6), (1605, 3.6), (cut_sealed_f, 0.0)))
    return {"pcb": pcb, "ic": ic, "cradle": cradle, "leads": leads, "smd": smd, "traces": traces, "bezels": bezels, "leds": leds, "sonar_rings": sonar_rings}
