"""hero_ak47_parts.py — Solid CNC-Cutaway 45deg Gas Block, Birch Handguard, 3D Trigger & Hammer (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import ak47_contract as C


def _mat(mats: dict[str, Any], key: str, fallback: str = "receiver_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.025, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _add_cutaway_tube_x(
    bm: Any, x0: float, x1: float, r_in: float, r_out: float, z0: float,
    th0_deg: float = -112.0, th1_deg: float = 112.0, segs: int = 36,
    mi_out: int = 0, mi_in: int = 1, mi_cut: int = 2, xform: Matrix | None = None,
) -> None:
    """Watertight thick-walled CNC-cutaway cylinder open toward -Y (`theta=0` is +Y back wall)."""
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    t0, t1 = math.radians(th0_deg), math.radians(th1_deg)
    ths = [t0 + (t1 - t0) * i / float(segs) for i in range(segs + 1)]
    in0 = [bm.verts.new(pt((x0, r_in * math.cos(t), z0 + r_in * math.sin(t)))) for t in ths]
    in1 = [bm.verts.new(pt((x1, r_in * math.cos(t), z0 + r_in * math.sin(t)))) for t in ths]
    ou0 = [bm.verts.new(pt((x0, r_out * math.cos(t), z0 + r_out * math.sin(t)))) for t in ths]
    ou1 = [bm.verts.new(pt((x1, r_out * math.cos(t), z0 + r_out * math.sin(t)))) for t in ths]

    for i in range(segs):
        fo = bm.faces.new((ou0[i], ou0[i + 1], ou1[i + 1], ou1[i]))
        fo.material_index, fo.smooth = mi_out, True
        fi = bm.faces.new((in0[i], in1[i], in1[i + 1], in0[i + 1]))
        fi.material_index, fi.smooth = mi_in, True
        fe0 = bm.faces.new((in0[i], in0[i + 1], ou0[i + 1], ou0[i]))
        fe0.material_index, fe0.smooth = mi_cut, False
        fe1 = bm.faces.new((ou1[i], ou1[i + 1], in1[i + 1], in1[i]))
        fe1.material_index, fe1.smooth = mi_cut, False
    # Razor-sharp CNC-milled longitudinal cross-section faces facing camera (-Y)
    fc0 = bm.faces.new((ou0[0], ou1[0], in1[0], in0[0]))
    fc0.material_index, fc0.smooth = mi_cut, False
    fc1 = bm.faces.new((in0[-1], in1[-1], ou1[-1], ou0[-1]))
    fc1.material_index, fc1.smooth = mi_cut, False


def _sweep_profile_y(bm: Any, spine_xz: list[tuple[float, float, float, float]], half_y: float, mi: int = 0) -> None:
    """Sweep a beveled 3D solid rib along XZ spine `(x, z, thickness, y_scale)` centered on Y=0."""
    rings: list[list[Any]] = []
    n = len(spine_xz)
    for i, (x, z, thk, ysc) in enumerate(spine_xz):
        p_prev = Vector((spine_xz[max(0, i - 1)][0], 0.0, spine_xz[max(0, i - 1)][1]))
        p_next = Vector((spine_xz[min(n - 1, i + 1)][0], 0.0, spine_xz[min(n - 1, i + 1)][1]))
        tang = (p_next - p_prev)
        tang = tang.normalized() if tang.length > 1e-6 else Vector((0.0, 0.0, 1.0))
        nrm = Vector((-tang.z, 0.0, tang.x)).normalized() * (0.5 * thk)
        hy = half_y * ysc
        b = min(hy * 0.28, 0.5 * thk * 0.30)
        c = Vector((x, 0.0, z))
        # Octagonal chamfered cross-section -> genuinely smooth 3D machined steel edges
        pts = (
            c - nrm + Vector((0.0, -hy + b, 0.0)),
            c - nrm * 0.65 + Vector((0.0, -hy, 0.0)),
            c + nrm * 0.65 + Vector((0.0, -hy, 0.0)),
            c + nrm + Vector((0.0, -hy + b, 0.0)),
            c + nrm + Vector((0.0, hy - b, 0.0)),
            c + nrm * 0.65 + Vector((0.0, hy, 0.0)),
            c - nrm * 0.65 + Vector((0.0, hy, 0.0)),
            c - nrm + Vector((0.0, hy - b, 0.0)),
        )
        rings.append([bm.verts.new(p) for p in pts])
    m = len(rings[0])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(m):
            kn = (k + 1) % m
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index, f.smooth = mi, True
    f0 = bm.faces.new(list(reversed(rings[0])))
    f1 = bm.faces.new(rings[-1])
    f0.material_index, f1.material_index = mi, mi


def _add_extruded_poly_y(
    bm: Any, pts_xz: tuple[tuple[float, float], ...], y0: float, y1: float,
    mi_front: int = 2, mi_side: int = 0, bev: float = 0.00035,
) -> None:
    """Solid watertight prism extruded from `y0` (camera-facing CNC cut) to `y1` (+Y back) with chamfered cut edge."""
    n = len(pts_xz)
    vf = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    vb = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    ff = bm.faces.new(vf)
    ff.material_index, ff.smooth = mi_front, False
    fb = bm.faces.new(list(reversed(vb)))
    fb.material_index, fb.smooth = mi_side, False
    fedges: list[Any] = []
    for i in range(n):
        j = (i + 1) % n
        fs = bm.faces.new((vf[i], vb[i], vb[j], vf[j]))
        fs.material_index, fs.smooth = mi_side, False
        e = bm.edges.get((vf[i], vf[j]))
        if e is not None:
            fedges.append(e)
    if bev > 0.0 and fedges:
        bmesh.ops.bevel(bm, geom=fedges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def _add_recessed_bore_band(
    bm: Any, x0: float, x1: float, zc: float, r_in: float, y_back: float,
    segs: int = 24, mi_in: int = 1, mi_out: int = 0,
) -> None:
    """Watertight +Y semicircular inner bore/chamber liner backed by flat forged steel at `Y=y_back` (ZERO Z-bleed)."""
    ths = [-0.5 * math.pi + math.pi * (i / float(segs)) for i in range(segs + 1)]
    in0 = [bm.verts.new((x0, r_in * math.cos(t), zc + r_in * math.sin(t))) for t in ths]
    in1 = [bm.verts.new((x1, r_in * math.cos(t), zc + r_in * math.sin(t))) for t in ths]
    bk0 = [bm.verts.new((x0, y_back, zc + r_in * math.sin(t))) for t in ths]
    bk1 = [bm.verts.new((x1, y_back, zc + r_in * math.sin(t))) for t in ths]
    for i in range(segs):
        fi = bm.faces.new((in0[i], in1[i], in1[i + 1], in0[i + 1]))
        fi.material_index, fi.smooth = mi_in, True
        fo = bm.faces.new((bk0[i], bk0[i + 1], bk1[i + 1], bk1[i]))
        fo.material_index, fo.smooth = mi_out, False
        fe0 = bm.faces.new((in0[i], in0[i + 1], bk0[i + 1], bk0[i]))
        fe0.material_index, fe0.smooth = mi_out, False
        fe1 = bm.faces.new((bk1[i], bk1[i + 1], in1[i + 1], in1[i]))
        fe1.material_index, fe1.smooth = mi_out, False
    for quad in ((in0[0], bk0[0], bk1[0], in1[0]), (in0[-1], in1[-1], bk1[-1], bk0[-1])):
        fq = bm.faces.new(quad)
        fq.material_index, fq.smooth = mi_out, False


def build_cnc_gas_system_and_handguard(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build solid CNC-cutaway dark steel barrel, gas tube, monolithic 45deg gas block & birch handguard."""
    m_tri = (_mat(mats, "gas_block_steel"), _mat(mats, "bore_rifled"), _mat(mats, "cut_edge_steel"))
    bm_tube = bmesh.new()
    # Exact Y=0 CNC half-section dark steel barrel & gas tube stopping flush at gas-block rear (X=0.218)
    _add_cutaway_tube_x(bm_tube, -0.026, 0.218, 0.0049, 0.0085, 0.0, -90.0, 90.0, 40)
    _add_cutaway_tube_x(bm_tube, 0.052, 0.218, 0.0079, 0.0106, C.GAS_TUBE_Z, -90.0, 90.0, 40)
    _add_cutaway_tube_x(bm_tube, -0.030, -0.012, 0.0084, 0.0120, 0.0, -90.0, 90.0, 32)
    tube_obj = _finish_bmesh("AK_CNC_Barrel_GasTube", bm_tube, m_tri, col, parent=parent)

    # Single solid monolithic dark CNC parkerized steel 45deg gas block (X=0.218..0.258, ZERO Jenga planks/clipping)
    bm_gb = bmesh.new()
    x_a, x_b, x_plug = 0.218, 0.258, 0.252
    zb_hi, zg_lo, zg_hi = 0.0049, C.GAS_TUBE_Z - 0.0079, C.GAS_TUBE_Z + 0.0079
    y_blk = 0.0116
    # 1. Lower barrel collar below bore (Z=-0.0114..-0.0049) + upper gas-chamber roof (Z=zg_hi..0.0452)
    _add_extruded_poly_y(bm_gb, ((x_a, -0.0114), (x_b, -0.0114), (x_b, -0.0049), (x_a, -0.0049)), 0.0, y_blk, 2, 0)
    _add_extruded_poly_y(bm_gb, ((x_a, zg_hi), (x_b, zg_hi), (x_b, 0.0452), (x_a, 0.0452)), 0.0, y_blk, 2, 0)
    # 2. Sealed solid front plug closing gas chamber right in front of piston head (X=0.252..0.258)
    _add_extruded_poly_y(bm_gb, ((x_plug, zg_lo), (x_b, zg_lo), (x_b, zg_hi), (x_plug, zg_hi)), 0.0, y_blk, 2, 0)
    # 3. Rear & front solid forged webs flanking the carved 45deg gas port channel (strictly Z in [zb_hi, zg_lo])
    px_lb, px_rb, px_lt, px_rt = 0.2243, 0.2307, 0.2435, 0.2499
    _add_extruded_poly_y(bm_gb, ((x_a, zb_hi), (px_lb, zb_hi), (px_lt, zg_lo), (x_a, zg_lo)), 0.0, y_blk, 2, 0)
    _add_extruded_poly_y(bm_gb, ((px_rb, zb_hi), (x_b, zb_hi), (x_b, zg_lo), (px_rt, zg_lo)), 0.0, y_blk, 2, 0)
    # 4. Recessed dark steel back wall inside the carved 45deg gas port channel (Y=0.0056..y_blk, crisp deep side walls)
    _add_extruded_poly_y(bm_gb, ((px_lb, zb_hi), (px_rb, zb_hi), (px_rt, zg_lo), (px_lt, zg_lo)), 0.0056, y_blk, 1, 0, bev=0.0)
    # 5. Recessed dark rifled bore half-cylinder (Z=-0.0049..+0.0049) & upper gas chamber (Z=zg_lo..zg_hi)
    _add_recessed_bore_band(bm_gb, x_a, x_b, 0.0, 0.0049, y_blk, segs=28, mi_in=1, mi_out=0)
    _add_recessed_bore_band(bm_gb, x_a, x_plug, C.GAS_TUBE_Z, 0.0079, y_blk, segs=28, mi_in=1, mi_out=0)
    # 6. Underside forged bayonet / cleaning-rod lug (dark parkerized steel)
    _add_extruded_poly_y(bm_gb, ((0.226, -0.0168), (0.250, -0.0168), (0.250, -0.0112), (0.226, -0.0112)), 0.0010, 0.0096, 0, 0, bev=0.0004)
    gb_obj = _finish_bmesh("AK_Gas_Block_45", bm_gb, m_tri, col, parent=parent)

    # Real opaque Russian laminated birch wood LOWER handguard (smooth 36-seg sculpted palm-swell cradle)
    bm_hg = bmesh.new()
    nx, nt = 18, 28
    x_a, x_b = 0.070, 0.215
    hg_rings: list[list[Any]] = []
    for ix in range(nx + 1):
        u = ix / float(nx)
        x = x_a + (x_b - x_a) * u
        swell = 1.0 + 0.22 * (max(0.0, math.sin(math.pi * u)) ** 1.3)
        ring: list[Any] = []
        # Outer U-profile from top-left (-Y, Z=-0.001) around rounded bottom (Z=-0.028) to top-right (+Y, Z=-0.001)
        for it in range(nt + 1):
            a = -math.pi + math.pi * (it / float(nt))  # -pi (-Y) -> -pi/2 (-Z) -> 0 (+Y)
            groove = -0.0014 * math.exp(-((a + 0.80 * math.pi) / 0.14) ** 2) * math.sin(math.pi * u)
            ry = (0.0156 * swell + groove) * math.cos(a)
            rz = -0.0015 + (0.0255 * (0.94 + 0.08 * math.sin(math.pi * u))) * math.sin(a)
            ring.append(bm_hg.verts.new((x, ry, rz)))
        # Inner cradle curve (hugging barrel underside cleanly)
        for it in range(nt, -1, -1):
            a = -math.pi + math.pi * (it / float(nt))
            ring.append(bm_hg.verts.new((x, 0.0096 * math.cos(a), -0.0015 + 0.0098 * math.sin(a))))
        hg_rings.append(ring)
    m_r = len(hg_rings[0])
    for ix in range(nx):
        r0, r1 = hg_rings[ix], hg_rings[ix + 1]
        for k in range(m_r):
            kn = (k + 1) % m_r
            bm_hg.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    # Cap front & rear wood ends
    for end_r, rev in ((hg_rings[0], True), (hg_rings[-1], False)):
        half = nt + 1
        for k in range(nt):
            quad = (end_r[k], end_r[k + 1], end_r[m_r - 2 - k], end_r[m_r - 1 - k])
            bm_hg.faces.new(tuple(reversed(quad)) if rev else quad).smooth = False
    hg_obj = _finish_bmesh("AK_Birch_Lower_Handguard", bm_hg, _mat(mats, "walnut_wood"), col, parent=parent)

    # Front & rear dark stamped steel handguard retainer ferrules
    bm_fer = bmesh.new()
    for fx0, fx1 in ((0.064, 0.072), (0.213, 0.221)):
        _add_cutaway_tube_x(bm_fer, fx0, fx1, 0.0092, 0.0168, -0.0095, -180.0, 0.0, 24, mi_out=0, mi_in=0, mi_cut=0)
    fer_obj = _finish_bmesh("AK_Handguard_Ferrules", bm_fer, _mat(mats, "receiver_steel"), col, parent=parent)
    return {"gas_tube": tube_obj, "gas_block": gb_obj, "handguard": hg_obj, "ferrules": fer_obj}


def build_trigger_hammer_and_rails(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build smoothly beveled 3D curved AK-47 trigger, sculpted notched hammer, coiled spring & oversized rails."""
    # 1. Sculpted 3D Curved AK-47 Trigger Blade + Sear Hook (pivoted at (-0.108, 0.0, -0.034))
    trig_piv = _make_empty("AK_Trigger_Pivot", (-0.108, 0.0, -0.034), col, parent=parent)
    bm_t = bmesh.new()
    trig_spine = [
        (0.012,  0.008, 0.0046, 1.15), (0.005,  0.005, 0.0054, 1.25), (0.000,  0.000, 0.0058, 1.30),
        (-0.002, -0.005, 0.0048, 1.05), (-0.004, -0.010, 0.0042, 0.95), (-0.005, -0.014, 0.0038, 0.90),
        (-0.003, -0.018, 0.0036, 0.85), (0.001, -0.021, 0.0034, 0.80), (0.004, -0.023, 0.0028, 0.72),
    ]
    _sweep_profile_y(bm_t, trig_spine, half_y=0.0036, mi=0)
    bmesh.ops.create_cone(
        bm_t, cap_ends=True, segments=20, radius1=0.0036, radius2=0.0036, depth=0.012,
        matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    trig_obj = _finish_bmesh("AK_Curved_Trigger", bm_t, _mat(mats, "trigger_hammer_steel"), col, parent=trig_piv)

    # 2. Sculpted 3D Notched AK-47 Hammer + Machined Pivot Boss + Coiled Wire Mainspring
    ham_piv = _make_empty("AK_Hammer_Pivot", (-0.088, 0.0, -0.024), col, parent=parent)
    bm_h = bmesh.new()
    ham_spine = [
        (-0.003, -0.002, 0.0068, 1.25), (0.001,  0.004, 0.0062, 1.10), (0.004,  0.010, 0.0058, 1.02),
        (0.006,  0.015, 0.0064, 1.05), (0.009,  0.019, 0.0082, 1.15), (0.014,  0.022, 0.0096, 1.22),
        (0.019,  0.021, 0.0076, 1.12), (0.021,  0.017, 0.0050, 0.95),
    ]
    _sweep_profile_y(bm_h, ham_spine, half_y=0.0044, mi=0)
    # Rear disconnector hook lug + machined pivot hub & cross-pin
    _sweep_profile_y(bm_h, [(0.003, 0.016, 0.0048, 0.90), (-0.003, 0.019, 0.0040, 0.85), (-0.006, 0.017, 0.0032, 0.80)], half_y=0.0036, mi=0)
    bmesh.ops.create_cone(
        bm_h, cap_ends=True, segments=24, radius1=0.0054, radius2=0.0054, depth=0.0115,
        matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    ham_obj = _finish_bmesh("AK_Internal_Hammer", bm_h, _mat(mats, "trigger_hammer_steel"), col, parent=ham_piv)

    # 3D Coiled Twisted-Wire Hammer Mainspring around hammer pivot boss
    bm_sp = bmesh.new()
    turns, steps, segs, cr, wr = 4.5, 90, 8, 0.0074, 0.00095
    s_rings: list[list[Any]] = []
    for i in range(steps + 1):
        u = i / float(steps)
        th = 2.0 * math.pi * turns * u
        y_off = -0.0068 + 0.0136 * u
        rad = Vector((math.cos(th), 0.0, math.sin(th)))
        tang = Vector((-cr * math.sin(th), 0.0136 / (2.0 * math.pi * turns), cr * math.cos(th))).normalized()
        bn = tang.cross(rad).normalized()
        c = Vector((cr * math.cos(th), y_off, cr * math.sin(th)))
        s_rings.append([bm_sp.verts.new(c + (rad * math.cos(2.0 * math.pi * k / segs) + bn * math.sin(2.0 * math.pi * k / segs)) * wr) for k in range(segs)])
    for i in range(len(s_rings) - 1):
        r0, r1 = s_rings[i], s_rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm_sp.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    bm_sp.faces.new(list(reversed(s_rings[0])))
    bm_sp.faces.new(s_rings[-1])
    hspring_obj = _finish_bmesh("AK_Hammer_Spring", bm_sp, _mat(mats, "spring_steel"), col, parent=ham_piv)

    # 3. Oversized AK-47 Receiver Guide Rails (smoothly beveled machined steel for crisp Fresnel bevel highlight)
    bm_r = bmesh.new()
    bverts: set[Any] = set()
    for loc, dims in (((-0.078, -0.0138, 0.0055), (0.212, 0.0032, 0.0034)), ((-0.078, 0.0138, 0.0055), (0.212, 0.0032, 0.0034))):
        res = bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
        bverts.update(res["verts"])
    bmesh.ops.bevel(bm_r, geom=[e for e in bm_r.edges if e.verts[0] in bverts and e.verts[1] in bverts], offset=0.00075, segments=3, affect="EDGES", clamp_overlap=True)
    for f in bm_r.faces:
        f.smooth = True
    rails_obj = _finish_bmesh("AK_Oversized_Rails", bm_r, _mat(mats, "rail_steel"), col, parent=parent)
    return {"trigger_pivot": trig_piv, "trigger": trig_obj, "hammer_pivot": ham_piv, "hammer": ham_obj, "hammer_spring": hspring_obj, "rails": rails_obj}
