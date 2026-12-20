"""hero_cardoor_interior.py — Flush Closed A-Pillar Glass, Hairline Cracks, Curved Acoustic Mat & Anchored Crash Beam (<= 345 lines)."""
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

import cardoor_contract as C  # noqa: E402
import hero_cardoor_ext as HCE  # noqa: E402
import hero_cardoor_glass as HCG  # noqa: E402
import studio_animation as SA  # noqa: E402


_finish_bm = HCE.finish_bm
_add_box_m = HCE.add_box_m
_kf_vis = HCE.kf_vis
_build_closed_glass_pane = HCG.build_closed_glass_pane
_build_glass_pane = HCG.build_glass_pane
_build_spiderweb_cracks = HCG.build_spiderweb_cracks
_build_shatter_glass_cubes = HCG.build_shatter_glass_cubes


def _build_debris_burst(
    prefix: str, origin: tuple[float, float, float], f_start: int, f_end: int,
    count: int, mat_a: Any, mat_b: Any, col: Any, parent: Any, seed: int,
    x_clamp: tuple[float, float] | None = None, size_scale: float = 1.0,
) -> list[Any]:
    """Build flying paint micro-flakes, bare-steel spall & dark vinyl splinters with strict cavity X-clamp."""
    rng, pieces = random.Random(seed), []
    for i in range(count):
        bm = bmesh.new()
        sx = rng.uniform(0.0007, 0.0014) * size_scale
        sy = rng.uniform(0.0026, 0.0058) * size_scale
        sz = rng.uniform(0.0022, 0.0050) * size_scale
        _add_box_m(bm, (0.0, 0.0, 0.0), (sx, sy, sz), 0)
        obj = _finish_bm(f"{prefix}_{i:02d}", bm, (mat_a if i % 2 == 0 else mat_b,), col, parent)
        vel = Vector((rng.uniform(0.06, 0.22), rng.uniform(-0.02, 0.10), rng.uniform(-0.14, 0.15)))
        spin = Vector((rng.uniform(-12.0, 12.0), rng.uniform(-12.0, 12.0), rng.uniform(-12.0, 12.0)))
        for fi in sorted({1, max(1, f_start - 1), f_start, f_start + 12, (f_start + f_end) // 2, f_end, min(C.TOTAL_FRAMES, f_end + 1)}):
            vis = f_start <= fi <= f_end
            _kf_vis(obj, vis, fi)
            if vis:
                t = (fi - f_start) / float(C.FPS)
                p = Vector(origin) + vel * t + Vector((0.0, 0.0, -0.18 * t * t))
                if x_clamp is not None:
                    p.x = C.clamp(p.x, x_clamp[0], x_clamp[1])
                obj.location = (p.x, max(0.003, p.y), max(C.DOOR_Z_BOT + 0.012, p.z))
                obj.rotation_euler = (spin.x * t, spin.y * t, spin.z * t)
                obj.keyframe_insert("location", frame=fi)
                obj.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
        if x_clamp is not None:
            SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location",))
        pieces.append(obj)
    return pieces


def _build_curved_acoustic_mat(mat: Any, col: Any, parent: Any) -> Any:
    """Embossed matte-black butyl pad 100% flush to inner face of outer skin (`x_outer_skin(z) + 0.0025`, above beam!)."""
    bm, ny, nz = bmesh.new(), 18, 18
    y0, y1, z0, z1 = 0.14, 0.62, 0.768, 0.945
    verts: list[list[Any]] = []
    for iz in range(nz + 1):
        z = z0 + (z1 - z0) * (iz / nz)
        xv = C.DOOR_X_OUTER + HCE.skin_curve_dx(z) + 0.0025
        verts.append([bm.verts.new((xv, y0 + (y1 - y0) * (iy / ny), z)) for iy in range(ny + 1)])
    for iz in range(nz):
        for iy in range(ny):
            f = bm.faces.new((verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]))
            f.smooth, f.material_index = True, 0
    obj = _finish_bm("Hero_Door_Acoustic_Mat", bm, (mat,), col, parent, crisp_deg=35.0)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0022, 1.0
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.0006, 2
    return obj


def _build_hollow_crash_beam(mats: dict[str, Any], col: Any, parent: Any) -> tuple[Any, Any]:
    """Hollow corrugated C-channel beam (`x >= 0.021`) + thin 3mm interior dark-steel L-bracket (recessed >= 30mm!)."""
    bm = bmesh.new()
    cx, cz = 0.036, 0.720
    prof = (
        (cx - 0.014, cz - 0.024), (cx + 0.010, cz - 0.024), (cx + 0.015, cz - 0.012),
        (cx + 0.004, cz - 0.007), (cx + 0.004, cz + 0.007), (cx + 0.015, cz + 0.012),
        (cx + 0.010, cz + 0.024), (cx - 0.014, cz + 0.024),
    )
    ny, y0, y1 = 16, 0.006, 0.725
    rings = [[bm.verts.new((px, y0 + (y1 - y0) * (iy / ny), pz)) for px, pz in prof] for iy in range(ny + 1)]
    for iy in range(ny):
        r0, r1 = rings[iy], rings[iy + 1]
        for s in range(len(prof) - 1):
            f = bm.faces.new((r0[s], r0[s + 1], r1[s + 1], r1[s]))
            f.material_index, f.smooth = 0, False
    beam = _finish_bm("Hero_Door_Crash_Beam", bm, (mats["door_galv"], mats["cnc_cut_edge"]), col, parent)
    sol = beam.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset, sol.material_offset_rim = 0.0024, 0.0, 1
    es = beam.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(30.0)

    # P0-1: Thin 3mm stamped dark-steel L-brackets/gussets welded STRICTLY to interior (+X) side of beam (`x >= 0.024`!)
    bm_br = bmesh.new()
    for by0, by_len in ((0.026, 0.036), (0.722, 0.034)):
        # Vertical interior web plate hugging +X side of beam (`x = 0.0525`, 3mm thick)
        _add_box_m(bm_br, (cx + 0.017, by0, cz), (0.0030, by_len, 0.054), 0)
        # Upper & lower 3mm stamped gusset flanges tying cleanly inward to inner door frame (`x = 0.026..0.068`)
        _add_box_m(bm_br, (cx + 0.011, by0, cz + 0.026), (0.042, by_len, 0.0030), 0)
        _add_box_m(bm_br, (cx + 0.011, by0, cz - 0.026), (0.042, by_len, 0.0030), 0)
    bracket = _finish_bm("Hero_Door_Crash_Beam_Bracket", bm_br, (mats["test_rig_steel"],), col, parent, crisp_deg=30.0)
    return beam, bracket


def _build_convoluted_wiring_loom(pts_ctrl: tuple[tuple[float, float, float], ...], mat: Any, col: Any, parent: Any) -> Any:
    """Real 3D annular-ribbed matte-black convoluted nylon wiring loom (ZERO bright white/cyan strip!)."""
    ctrl = [Vector(p) for p in pts_ctrl]
    m, n_rings = len(ctrl) - 1, 76
    pts: list[Vector] = []
    for k in range(n_rings + 1):
        u = (k / float(n_rings)) * m
        seg = min(m - 1, int(u))
        t = u - seg
        p0, p1, p2, p3 = ctrl[max(0, seg - 1)], ctrl[seg], ctrl[seg + 1], ctrl[min(m, seg + 2)]
        t2, t3 = t * t, t * t * t
        pts.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
    bm, n_seg = bmesh.new(), 14
    rings: list[list[Any]] = []
    prev_u: Vector | None = None
    for i, p in enumerate(pts):
        tan = (pts[1] - pts[0]).normalized() if i == 0 else ((pts[-1] - pts[-2]).normalized() if i == len(pts) - 1 else (pts[i + 1] - pts[i - 1]).normalized())
        if prev_u is None:
            up = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))
            u_ax = tan.cross(up).normalized()
        else:
            u_ax = (prev_u - tan * prev_u.dot(tan)).normalized()
        prev_u = u_ax
        v_ax = tan.cross(u_ax).normalized()
        # Crisp annular convolution bellows ridges (alternating 4.1mm trough & 5.2mm rib crest)
        rad = 0.00465 + 0.00055 * (1.0 if (i % 2 == 0) else -1.0)
        rings.append([bm.verts.new(p + (u_ax * math.cos(2.0 * math.pi * s / n_seg) + v_ax * math.sin(2.0 * math.pi * s / n_seg)) * rad) for s in range(n_seg)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth, f.material_index = True, 0
    return _finish_bm("Hero_Door_Wiring_Loom", bm, (mat,), col, parent, crisp_deg=48.0)


def build_door_interior_and_glass(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build flush closed glass, hairline cracks, flush butyl mat, recessed crash-beam L-bracket & matte black loom."""
    objs: dict[str, Any] = {}
    glass_closed = _build_closed_glass_pane(mats, col, parent)
    glass_ok = _build_glass_pane("Hero_Door_Window_Intact", False, mats, col, parent)
    glass_hit = _build_glass_pane("Hero_Door_Window_Shattered", True, mats, col, parent)
    for fi in (1, C.EV["cutaway_start"] - 1, C.EV["cutaway_start"], C.DOOR_GLASS_HIT_FRAME - 1, C.DOOR_GLASS_HIT_FRAME, C.TOTAL_FRAMES):
        _kf_vis(glass_closed, fi < C.EV["cutaway_start"], fi)
        _kf_vis(glass_ok, C.EV["cutaway_start"] <= fi < C.DOOR_GLASS_HIT_FRAME, fi)
        _kf_vis(glass_hit, fi >= C.DOOR_GLASS_HIT_FRAME, fi)
    SA.set_fcurve_interp((glass_closed, glass_ok, glass_hit), "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    objs["glass_closed"], objs["glass_intact"], objs["glass_shattered"] = glass_closed, glass_ok, glass_hit
    objs["spiderweb"] = _build_spiderweb_cracks(mats, col, parent)
    objs["glass_shards"] = _build_shatter_glass_cubes(mats, col, parent)

    # P0-3: Dark crimson-paint & bare-steel micro-flakes around bullet nose in 0265 (ZERO bright pink confetti!)
    objs["entry_debris"] = _build_debris_burst("VFX_Door_Entry_Spall", (0.004, 0.006, C.DOOR_HIT_Z), 256, 338, 16, mats["paint_flake_dark"], mats["sheared_steel"], col, parent, 265, x_clamp=(C.DOOR_X_OUTER + 0.004, 0.044), size_scale=0.62)
    objs["exit_debris"] = _build_debris_burst("VFX_Door_Exit_Spall", (C.DOOR_X_INNER + 0.018, 0.008, C.DOOR_HIT_Z), C.DOOR_INNER_PIERCE_FRAME, 755, 28, mats["sheared_steel"], mats["door_vinyl_shred"], col, parent, 695)
    objs["crash_beam"], objs["crash_bracket"] = _build_hollow_crash_beam(mats, col, parent)

    bm_reg = bmesh.new()
    _add_box_m(bm_reg, (C.DOOR_WINDOW_X, 0.36, 0.818), (0.018, 0.58, 0.022), 0)
    _add_box_m(bm_reg, (0.080, 0.44, 0.84), (0.014, 0.032, 0.56), 0)
    for pz in (0.58, 1.09):
        sh = bmesh.ops.create_cone(bm_reg, cap_ends=True, cap_tris=False, segments=24, radius1=0.018, radius2=0.018, depth=0.010)
        bmesh.ops.rotate(bm_reg, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=sh["verts"])
        bmesh.ops.translate(bm_reg, vec=(0.080, 0.44, pz), verts=sh["verts"])
    for ang_deg in (28.0, -28.0):
        _add_box_m(bm_reg, (0.092, 0.34, 0.72), (0.006, 0.44, 0.022), 0, math.radians(ang_deg))
    piv = bmesh.ops.create_cone(bm_reg, cap_ends=True, cap_tris=False, segments=18, radius1=0.010, radius2=0.010, depth=0.018)
    bmesh.ops.rotate(bm_reg, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=piv["verts"])
    bmesh.ops.translate(bm_reg, vec=(0.092, 0.34, 0.72), verts=piv["verts"])
    for ang_deg in (34.0, -34.0):
        _add_box_m(bm_reg, (C.DOOR_X_INNER - 0.007, 0.48, 0.86), (0.008, 0.54, 0.028), 0, math.radians(ang_deg))
    for f in bm_reg.faces:
        f.smooth = True
    objs["regulator"] = _finish_bm("Hero_Door_Regulator_Track", bm_reg, (mats["door_galv"],), col, parent, crisp_deg=30.0)
    objs["acoustic_mat"] = _build_curved_acoustic_mat(mats["door_acoustic"], col, parent)

    mx, my, mz = C.DOOR_MOTOR_POS
    bm_m = bmesh.new()
    c1 = bmesh.ops.create_cone(bm_m, cap_ends=True, cap_tris=False, segments=32, radius1=0.031, radius2=0.031, depth=0.112)
    bmesh.ops.rotate(bm_m, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=c1["verts"])
    bmesh.ops.translate(bm_m, vec=(mx, my, mz), verts=c1["verts"])
    for dy in (-0.034, -0.010, 0.014, 0.036):
        cr = bmesh.ops.create_cone(bm_m, cap_ends=True, cap_tris=False, segments=32, radius1=0.0348, radius2=0.0348, depth=0.0058)
        bmesh.ops.rotate(bm_m, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=cr["verts"])
        bmesh.ops.translate(bm_m, vec=(mx, my + dy, mz), verts=cr["verts"])
    _add_box_m(bm_m, (mx, my + 0.088, mz + 0.010), (0.044, 0.072, 0.068), 0)
    _add_box_m(bm_m, (mx + 0.005, my - 0.062, mz - 0.008), (0.022, 0.024, 0.024), 1)
    for dy, dz in ((0.064, 0.036), (0.110, 0.036), (0.088, -0.020)):
        hb = bmesh.ops.create_cone(bm_m, cap_ends=True, cap_tris=False, segments=6, radius1=0.0055, radius2=0.0055, depth=0.054)
        bmesh.ops.rotate(bm_m, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=hb["verts"])
        bmesh.ops.translate(bm_m, vec=(mx, my + dy, mz + dz), verts=hb["verts"])
    for f in bm_m.faces:
        f.smooth = True
    objs["motor"] = _finish_bm("Hero_Door_Window_Motor", bm_m, (mats["motor_housing"], mats["door_epdm_seal"]), col, parent, crisp_deg=30.0)

    bm_cu = bmesh.new()
    cu = bmesh.ops.create_cone(bm_cu, cap_ends=True, cap_tris=False, segments=32, radius1=0.0335, radius2=0.0335, depth=0.024)
    bmesh.ops.rotate(bm_cu, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=cu["verts"])
    bmesh.ops.translate(bm_cu, vec=(mx, my - 0.022, mz), verts=cu["verts"])
    for f in bm_cu.faces:
        f.smooth = True
    objs["motor_copper"] = _finish_bm("Hero_Door_Motor_Copper", bm_cu, (mats["motor_copper"],), col, parent, crisp_deg=30.0)

    def _make_cable(name: str, pts: tuple[tuple[float, float, float], ...], radius: float, mat: Any) -> Any:
        crv = bpy.data.curves.new(name, type="CURVE")
        crv.dimensions, crv.bevel_depth, crv.bevel_resolution = "3D", radius, 6
        sp = crv.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, pt in enumerate(pts):
            sp.points[i].co = (*pt, 1.0)
        crv.materials.append(mat)
        o = bpy.data.objects.new(name, crv)
        o.parent = parent
        col.objects.link(o)
        return o

    objs["wiring_loom"] = _build_convoluted_wiring_loom(((mx + 0.005, my - 0.068, mz - 0.010), (0.106, 0.095, 0.720), (0.114, 0.240, 0.615), (0.120, 0.520, 0.610), (0.122, 0.720, 0.660)), mats["wire_loom"], col, parent)
    objs["lift_cable"] = _make_cable("Hero_Door_Regulator_Cable", ((mx, my + 0.088, mz + 0.010), (0.080, 0.44, 0.58), (0.080, 0.44, 1.09), (mx, my + 0.088, mz + 0.032)), 0.0014, mats["door_galv"])
    return objs
