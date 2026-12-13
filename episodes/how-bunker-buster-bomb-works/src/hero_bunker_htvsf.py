"""hero_bunker_htvsf.py — Cylindrical 242-deg Forged Nose/Tritonal+Brass Booster & Crisp HTVSF Electronics (<= 348 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import bunker_contract as C
import studio_animation as SA


def add_solid_nose_half(
    bm: Any, outer_zr: list[tuple[float, float]], cav_z: float, ri: float,
    segs: int = 48, a0: float = -0.54, a1: float = math.pi + 0.54,
) -> None:
    """Watertight 242-deg curved forged steel nose cutaway (`a0..a1`) with gleaming radial CNC wall faces (ZERO flat card)."""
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
        [bm.verts.new((r * math.cos(a0 + (a1 - a0) * si / segs), r * math.sin(a0 + (a1 - a0) * si / segs), z)) for z, r in prof]
        for si in range(segs + 1)
    ]
    n_p = len(prof)
    n_in = n_p - cav_idx
    in_rings = [
        [bm.verts.new((ri * math.cos(a0 + (a1 - a0) * si / segs), ri * math.sin(a0 + (a1 - a0) * si / segs), prof[cav_idx + k][0])) for k in range(n_in)]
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

    for pi in range(cav_idx - 1):
        _fquad((rings[-1][pi], v_mid[pi], v_mid[pi + 1], rings[-1][pi + 1]))
        _fquad((v_mid[pi], rings[0][pi], rings[0][pi + 1], v_mid[pi + 1]))
    p_tr = cav_idx - 1
    _fquad((rings[-1][p_tr], v_mid[p_tr], in_rings[-1][0], rings[-1][cav_idx]))
    _fquad((v_mid[p_tr], v_cav, in_rings[-1][0]))
    _fquad((v_mid[p_tr], in_rings[0][0], v_cav))
    _fquad((v_mid[p_tr], rings[0][p_tr], rings[0][cav_idx], in_rings[0][0]))
    for k in range(n_in - 1):
        pi = cav_idx + k
        _fquad((rings[-1][pi], in_rings[-1][k], in_rings[-1][k + 1], rings[-1][pi + 1]))
        _fquad((in_rings[0][k], rings[0][pi], rings[0][pi + 1], in_rings[0][k + 1]))


def add_solid_half_cyl(
    bm: Any, z0: float, z1: float, rad: float, y_off: float = 0.002, segs: int = 48,
    grooves_z: tuple[float, ...] = (0.96, 1.48, 2.00, 2.52),
) -> None:
    """Recessed cast Tritonal/PBXN-109 charge block with dark charge seams & central machined brass booster tube (mat_idx=2)."""
    prof: list[tuple[float, float, float, bool]] = [(z0, rad, y_off, True), (z0 + 0.010, rad, y_off, False)]
    for gz in grooves_z:
        if z0 + 0.05 < gz < z1 - 0.05:
            prof.extend((
                (gz - 0.008, rad, y_off, False),
                (gz - 0.004, rad - 0.003, y_off + 0.006, True),
                (gz + 0.004, rad - 0.003, y_off + 0.006, True),
                (gz + 0.008, rad, y_off, False),
            ))
    prof.extend(((z1 - 0.010, rad, y_off, False), (z1, rad, y_off, True)))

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
    for pi in range(n_p - 1):
        mi = 1 if (prof[pi][3] or prof[pi + 1][3]) else 0
        ff = bm.faces.new((rings[-1][pi], rings[0][pi], rings[0][pi + 1], rings[-1][pi + 1]))
        ff.material_index, ff.smooth = mi, False

    # Internal machined brass central booster tube + retention collars nestled cleanly in front of charge cut face!
    tube_y = y_off - 0.022
    _add_cyl(bm, (0.0, tube_y, 0.5 * (z0 + z1)), 0.021, 0.021, (z1 - z0) - 0.05, segs=24, mat_idx=2)
    for zc in (0.64, 1.12, 1.94, 2.48, 2.90):
        if z0 + 0.05 < zc < z1 - 0.05:
            _add_cyl(bm, (0.0, tube_y, zc), 0.026, 0.026, 0.028, segs=24, mat_idx=2)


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
    p = [
        bm.verts.new((side_x * r_in, y_c, z0)), bm.verts.new((side_x * r_out, y_c, z0 + 0.14)),
        bm.verts.new((side_x * r_out, y_c, z1)), bm.verts.new((side_x * r_in, y_c, z1 - 0.02)),
        bm.verts.new((side_x * (r_in + 0.015), y_c - thick, 0.5 * (z0 + z1))),
        bm.verts.new((side_x * (r_out - 0.012), y_c - thick * 0.55, 0.5 * (z0 + 0.14 + z1))),
        bm.verts.new((side_x * (r_in + 0.015), y_c + thick, 0.5 * (z0 + z1))),
        bm.verts.new((side_x * (r_out - 0.012), y_c + thick * 0.55, 0.5 * (z0 + 0.14 + z1))),
    ]
    for idxs in ((0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 2, 5), (1, 0, 6, 7), (7, 6, 3, 2), (0, 3, 6), (2, 1, 7)):
        try:
            f = bm.faces.new([p[i] for i in idxs]); f.material_index, f.smooth = mat_idx, False
        except ValueError:
            pass


def build_gbu28_machined_hardware(
    col: Any, parent: Any, mats: dict[str, Any], *,
    cut_open_f: int, cut_sealed_f: int, link_bm: Any, add_box: Any,
) -> dict[str, Any]:
    """External steel suspension lugs, bolted collar flanges/hex bolts, canard actuators & Paveway seeker gimbal."""
    bm_b = bmesh.new()
    flange_rings = (
        (0.952, 0.197, 11, -24.0, 204.0), (1.008, 0.197, 11, -24.0, 204.0),
        (1.342, 0.193, 12, 15.0, 345.0), (1.758, 0.193, 12, 15.0, 345.0),
        (3.002, 0.197, 11, -24.0, 204.0), (3.064, 0.168, 9, -18.0, 198.0),
    )
    for z_r, r_b, cnt, d0, d1 in flange_rings:
        for i in range(cnt):
            ang = math.radians(d0 + (d1 - d0) * (i / max(1, cnt - 1)))
            nx, ny = math.cos(ang), math.sin(ang)
            loc = ((r_b + 0.0045) * nx, (r_b + 0.0045) * ny, z_r)
            rot = Vector((nx, ny, 0.0)).to_track_quat("Z", "Y").to_euler("XYZ")
            _add_cyl(bm_b, loc, 0.0082, 0.0076, 0.009, segs=6, rot_xyz=(rot.x, rot.y, rot.z), mat_idx=0)
            _add_cyl(bm_b, (r_b * nx, r_b * ny, z_r), 0.0110, 0.0110, 0.003, segs=12, rot_xyz=(rot.x, rot.y, rot.z), mat_idx=1)
    bolts = link_bm("Hero_GBU28_HexBolts", bm_b, [mats["gbu_bolt_steel"], mats["gbu_brass_ring"]], col, parent=parent, smooth=False)

    bm_l = bmesh.new()
    for z_lug in (1.44, 2.22):
        for ang_deg in (20.0, 160.0):
            ang = math.radians(ang_deg)
            nx, ny = math.cos(ang), math.sin(ang)
            xf = Matrix.Translation((0.184 * nx, 0.184 * ny, z_lug)) @ Matrix.Rotation(ang - math.pi * 0.5, 4, "Z")
            for (x0, x1), (y0, y1), (z0, z1) in (
                ((-0.024, 0.024), (-0.002, 0.008), (-0.044, 0.044)),
                ((-0.012, 0.012), (0.006, 0.021), (-0.032, -0.018)),
                ((-0.012, 0.012), (0.006, 0.021), (0.018, 0.032)),
                ((-0.011, 0.011), (0.014, 0.023), (-0.032, 0.032)),
            ):
                res = bmesh.ops.create_cube(bm_l, size=1.0)
                m = xf @ Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
                bmesh.ops.transform(bm_l, matrix=m, verts=res["verts"])
    lugs = link_bm("Hero_GBU28_SuspensionLugs", bm_l, [mats["gbu_bolt_steel"]], col, parent=parent, smooth=False, bevel_m=0.0014)

    bm_c = bmesh.new()
    for sx in (-1.0, 1.0):
        _add_canard_blade(bm_c, sx, 0.275, 0.625, 0.088, 0.206, 0.016, 0.0075, mat_idx=0)
        _add_cyl(bm_c, (sx * 0.132, 0.018, 0.440), 0.016, 0.016, 0.088, segs=14, mat_idx=2)
        _add_cyl(bm_c, (sx * 0.148, 0.018, 0.440), 0.011, 0.011, 0.018, segs=12, rot_xyz=(0.0, math.pi * 0.5, 0.0), mat_idx=1)
    canards = link_bm("Hero_GBU28_CanardSeeker", bm_c, [mats["gbu_tail_steel"], mats["gbu_brass_ring"], mats["gbu_bolt_steel"]], col, parent=parent, smooth=False, edge_split_deg=38.0)

    for obj in (bolts, lugs):
        SA.keyframe_visibility(obj, ((cut_open_f, cut_sealed_f - 1),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(canards, (), total_frames=C.TOTAL_FRAMES)
    return {"bolts": bolts, "lugs": lugs, "canards": canards}


def _add_feathered_wave_ribbon(bm: Any, maj_r: float, half_w: float, y_pos: float, seg_u: int = 64) -> None:
    uv = bm.loops.layers.uv.verify()
    r_in, r_out = max(0.02, maj_r - half_w), maj_r + half_w
    inner = [bm.verts.new((r_in * math.cos(2.0 * math.pi * i / seg_u), y_pos, r_in * math.sin(2.0 * math.pi * i / seg_u))) for i in range(seg_u)]
    outer = [bm.verts.new((r_out * math.cos(2.0 * math.pi * i / seg_u), y_pos, r_out * math.sin(2.0 * math.pi * i / seg_u))) for i in range(seg_u)]
    for i in range(seg_u):
        j, u0, u1 = (i + 1) % seg_u, i / float(seg_u), (i + 1) / float(seg_u)
        f = bm.faces.new((inner[i], inner[j], outer[j], outer[i])); f.smooth = True
        for lp, coord in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))): lp[uv].uv = coord


def _add_core_pulse_disc(bm: Any, half_sz: float, y_pos: float, z_ctr: float) -> None:
    uv = bm.loops.layers.uv.verify()
    vs = [bm.verts.new((sx * half_sz, y_pos, z_ctr + sz * half_sz)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    for lp, coord in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))): lp[uv].uv = coord


def _add_wire_seg(bm: Any, pts: list[tuple[float, float, float]], r: float, mat_idx: int) -> None:
    for a, b in zip(pts[:-1], pts[1:]):
        va, vb = Vector(a), Vector(b); d = vb - va
        if d.length < 1e-4: continue
        rot, mid = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ"), 0.5 * (va + vb)
        _add_cyl(bm, (mid.x, mid.y, mid.z), r, r, d.length + r * 0.4, segs=10, rot_xyz=(rot.x, rot.y, rot.z), mat_idx=mat_idx)


def build_htvsf_electronics(col: Any, fuze_root: Any, mats: dict[str, Any], *, cut_open_f: int, cut_sealed_f: int, link_bm: Any, add_box: Any, set_mat_val: Any) -> dict[str, Any]:
    """Deep forest-green FR-4 HTVSF PCB: matte-black QFP IC, 8-pin gold leads, metallic SMDs, copper buses & braided wires."""
    bm_p = bmesh.new(); add_box(bm_p, -0.082, 0.082, 0.012, 0.028, -0.220, 0.260, bevel=0.0025)
    pcb = link_bm("Hero_HTVSF_PCB", bm_p, [mats["htvsf_pcb"]], col, parent=fuze_root)

    bm_ic = bmesh.new(); add_box(bm_ic, -0.036, 0.036, -0.008, 0.009, -0.055, 0.055, bevel=0.0022)
    _add_cyl(bm_ic, (-0.024, -0.0088, 0.042), 0.0042, 0.0042, 0.0014, segs=12, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=1)
    old_f = set(bm_ic.faces)
    add_box(bm_ic, -0.024, 0.024, -0.0092, -0.0081, -0.006, 0.006, bevel=0.0002)
    add_box(bm_ic, -0.018, 0.014, -0.0092, -0.0081, -0.020, -0.013, bevel=0.0002)
    for f in bm_ic.faces:
        if f not in old_f: f.material_index = 1
    ic = link_bm("Hero_HTVSF_IC_Chip", bm_ic, [mats["htvsf_ic_chip"], mats.get("htvsf_ic_etch") or mats["htvsf_cradle_alloy"]], col, parent=fuze_root)

    bm_cr = bmesh.new(); add_box(bm_cr, -0.086, 0.086, 0.033, 0.056, -0.236, 0.272, bevel=0.003)
    for sx in (-0.074, 0.074):
        for sz in (-0.205, 0.242): _add_cyl(bm_cr, (sx, 0.0305, sz), 0.0085, 0.0085, 0.004, segs=6, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=1)
    _add_cyl(bm_cr, (0.0, -0.001, 0.106), 0.021, 0.019, 0.022, segs=24, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=1)
    _add_cyl(bm_cr, (0.0, -0.013, 0.106), 0.011, 0.011, 0.005, segs=18, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    for sx in (-0.058, 0.058): _add_cyl(bm_cr, (sx, 0.002, -0.158), 0.012, 0.012, 0.014, segs=16, rot_xyz=(math.pi * 0.5, 0.0, 0.0), mat_idx=0)
    _add_cyl(bm_cr, (0.0, 0.018, -0.262), 0.014, 0.010, 0.048, segs=16, mat_idx=1)
    _add_wire_seg(bm_cr, [(-0.042, 0.004, -0.214), (-0.052, 0.006, -0.246), (-0.030, 0.014, -0.278), (-0.012, 0.018, -0.302)], 0.0048, 2)
    _add_wire_seg(bm_cr, [(0.042, 0.004, -0.214), (0.052, 0.006, -0.246), (0.030, 0.014, -0.278), (0.012, 0.018, -0.302)], 0.0048, 2)
    cradle = link_bm("Hero_HTVSF_ShockCradle", bm_cr, [mats["htvsf_cradle_alloy"], mats["gbu_brass_ring"], mats.get("htvsf_wire_braid") or mats["gbu_brass_ring"]], col, parent=fuze_root)

    bm_g = bmesh.new()
    for sx in (-1.0, 1.0):
        for zi in range(8):
            zp = -0.044 + zi * 0.0126
            add_box(bm_g, sx * 0.038, sx * 0.055, -0.003, 0.009, zp - 0.0022, zp + 0.0022, bevel=0.0004)
    for sz in (-1.0, 1.0):
        for xi in range(5):
            xp = -0.026 + xi * 0.013
            add_box(bm_g, xp - 0.0022, xp + 0.0022, -0.003, 0.009, sz * 0.058, sz * 0.077, bevel=0.0004)
    for xi in range(8):
        xp = -0.049 + xi * 0.014
        add_box(bm_g, xp - 0.0024, xp + 0.0024, 0.002, 0.0095, -0.214, -0.188, bevel=0.0004)
    leads = link_bm("Hero_HTVSF_Gold_Leads", bm_g, [mats["htvsf_gold_leads"]], col, parent=fuze_root)

    bm_smd = bmesh.new()
    for sx in (-1.0, 1.0):
        for zp in (-0.122, -0.094, -0.066, 0.088, 0.116, 0.144, 0.212):
            old_s = set(bm_smd.faces); add_box(bm_smd, sx * 0.059, sx * 0.073, 0.001, 0.0095, zp - 0.0052, zp + 0.0052, bevel=0.0005)
            for f in bm_smd.faces:
                if f not in old_s: f.material_index = 0
            old_c = set(bm_smd.faces)
            add_box(bm_smd, sx * 0.056, sx * 0.059, 0.0008, 0.0096, zp - 0.0054, zp + 0.0054, bevel=0.0003)
            add_box(bm_smd, sx * 0.073, sx * 0.076, 0.0008, 0.0096, zp - 0.0054, zp + 0.0054, bevel=0.0003)
            for f in bm_smd.faces:
                if f not in old_c: f.material_index = 1
    add_box(bm_smd, -0.018, 0.018, 0.000, 0.0095, -0.104, -0.086, bevel=0.001)
    smd = link_bm("Hero_HTVSF_SMD_Parts", bm_smd, [mats["htvsf_smd_ceramic"], mats["htvsf_solder_silver"]], col, parent=fuze_root)

    bm_tr = bmesh.new()
    for lx in (-0.048, -0.022, 0.0, 0.022, 0.048): add_box(bm_tr, lx - 0.0022, lx + 0.0022, 0.0094, 0.0110, 0.082, 0.152, bevel=0.0)
    for lx in (-0.036, -0.016, 0.0, 0.016, 0.036): add_box(bm_tr, lx - 0.0022, lx + 0.0022, 0.0094, 0.0110, -0.184, -0.080, bevel=0.0)
    for sx in (-1.0, 1.0):
        add_box(bm_tr, sx * 0.049, sx * 0.053, 0.0094, 0.0110, -0.184, 0.158, bevel=0.0)
        add_box(bm_tr, sx * 0.062, sx * 0.066, 0.0094, 0.0110, -0.155, 0.215, bevel=0.0)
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
    for ri_idx, (base_r, hw) in enumerate(((0.30, 0.026), (0.36, 0.034)), start=1):
        bm_r = bmesh.new(); _add_feathered_wave_ribbon(bm_r, base_r, hw, -0.022 - 0.004 * ri_idx, seg_u=64)
        sonar_rings.append(link_bm(f"VFX_HTVSF_Sonar_Ring_{ri_idx}", bm_r, [mats["htvsf_telemetry_pulse"]], col, parent=fuze_root))
    bm_cp = bmesh.new(); _add_core_pulse_disc(bm_cp, 0.040, -0.024, -0.145)
    core_pulse = link_bm("VFX_HTVSF_Core_Pulse", bm_cp, [mats["htvsf_core_pulse"]], col, parent=fuze_root)

    for obj in (pcb, ic, cradle, leads, smd, traces, bezels, *leds.values()):
        SA.keyframe_visibility(obj, ((cut_open_f, cut_sealed_f - 1),), total_frames=C.TOTAL_FRAMES)
    f_sw, fa = int(C.EV["shockwave_measure"]), int(C.EV["fuze_amber_arm"])
    for rng in sonar_rings:
        SA.keyframe_visibility(rng, ((718, cut_sealed_f - 1),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(core_pulse, ((fa - 4, cut_sealed_f - 1),), total_frames=C.TOTAL_FRAMES)
    for idx in (1, 2, 3):
        fp = int(C.EV[f"floor_{idx}_ping"])
        set_mat_val(mats[f"htvsf_led_floor_{idx}"], "LED_Strength", ((1, 0.15), (725, 0.35), (740, 1.8 if idx == 1 else 0.25), (765, 0.25), (fp - 2, 0.25), (fp + 2, 18.0), (fp + 14, 10.0), (cut_sealed_f, 0.15)))
    set_mat_val(mats["htvsf_led_arm"], "LED_Strength", ((1, 0.10), (fa - 8, 0.20), (fa + 4, 24.0), (1605, 28.0), (cut_sealed_f, 0.10)))
    ring_events = (
        (736, 0.31, 2.2), (f_sw, 0.40, 2.8), (int(C.EV["open_air_drop"]), 0.42, 3.0), (int(C.EV["decel_drop_beep"]), 0.43, 3.2),
        (int(C.EV["floor_1_ping"]), 0.44, 3.4), (int(C.EV["floor_2_ping"]), 0.44, 3.6),
        (int(C.EV["floor_3_ping"]), 0.45, 3.8), (fa, 0.44, 4.0), (1598, 0.44, 3.8),
    )
    str_keys, tr_keys = [(1, 0.0), (716, 0.0)], [(1, 0.1), (654, 0.4), (740, 1.2)]
    for fe, r_max, s_pk in ring_events:
        str_keys.extend(((fe - 2, 0.35), (fe + 2, s_pk), (fe + 20, 0.5)))
        tr_keys.extend(((fe - 2, 0.5), (fe + 2, min(3.4, s_pk * 0.85)), (fe + 18, 0.7)))
        for idx_r, (rng, base_r, lag) in enumerate(zip(sonar_rings, (0.30, 0.36), (0, 5))):
            s0, s1 = 0.22 / base_r, min(0.48, r_max - 0.03 * idx_r) / base_r
            for df, sc in ((-2 + lag, s0), (10 + lag, s1), (22 + lag, s0)):
                rng.scale = (sc, 1.0, sc); rng.keyframe_insert("scale", frame=fe + df)
    str_keys.extend(((1605, 3.6), (cut_sealed_f, 0.0))); tr_keys.extend(((1605, 3.8), (cut_sealed_f, 0.1)))
    for rng in sonar_rings: SA.set_fcurve_interp(rng, interp="BEZIER", data_paths=("scale",))
    amber_keys = ((1, 0.0), (fa - 6, 0.0), (fa + 2, 1.0), (cut_sealed_f, 1.0))
    set_mat_val(mats["htvsf_telemetry_pulse"], "Pulse_Strength", tuple(sorted(set(str_keys))))
    set_mat_val(mats["htvsf_telemetry_pulse"], "Pulse_Amber_Mix", amber_keys)
    set_mat_val(mats["htvsf_core_pulse"], "Core_Pulse_Strength", ((1, 0.0), (fa - 4, 0.0), (1605, 2.6), (cut_sealed_f, 0.0)))
    set_mat_val(mats["htvsf_core_pulse"], "Core_Amber_Mix", amber_keys)
    set_mat_val(mats["htvsf_copper_traces"], "Trace_Strength", tuple(sorted(set(tr_keys))))
    set_mat_val(mats["htvsf_copper_traces"], "Trace_Amber_Mix", amber_keys)
    # Keep fiberglass solder-mask emission strictly 0.0 so deep forest-green FR-4 PCB never washes to pale mint!
    set_mat_val(mats["htvsf_pcb"], "PCB_Trace_Glow", ((1, 0.0), (cut_sealed_f, 0.0)))
    return {"pcb": pcb, "ic": ic, "cradle": cradle, "leads": leads, "smd": smd, "traces": traces, "bezels": bezels, "leds": leds, "sonar_rings": sonar_rings, "core_pulse": core_pulse}
