"""hero_bullet_cartridge.py — Flush-Obturating 9mm Case, 3-Leg Anvil, 640 Powder Flakes & True Tangent-Ogive FMJ."""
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

import bullet_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

RADIAL_SEGS = 56


def _add_bevel(obj: Any, width: float = 0.0004, segs: int = 2) -> None:
    mod = obj.modifiers.new("CNC_Bevel", "BEVEL")
    mod.width, mod.segments = float(width), int(segs)
    mod.limit_method, mod.angle_limit, mod.use_clamp_overlap = "ANGLE", math.radians(38.0), True


def _revolved_shell(
    name: str, outer: list[tuple[float, float]], inner: list[tuple[float, float]],
    mats: list[Any], col: Any, phi0: float = 0.0, phi1: float = math.pi,
    segs: int = RADIAL_SEGS, cut_idx: int = 1, bevel_w: float = 0.0004,
    twist_per_m: float = 0.0, twist_x0: float = 0.0, twist_x1: float = 0.0, inner_idx: int = 0,
) -> Any:
    """Build watertight CNC cutaway or 360-deg revolved mesh (optional exact helical edge-loop twist)."""
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm, n_p = bmesh.new(), len(outer)
    og: list[list[Any]] = []
    ig: list[list[Any]] = []
    for k in range(segs + 1):
        phi_k = phi0 + (phi1 - phi0) * (k / float(segs))
        o_row: list[Any] = []
        i_row: list[Any] = []
        for (xo, ro), (xi, ri) in zip(outer, inner):
            tw_o = -twist_per_m * SA.clamp(xo, twist_x0, twist_x1) if twist_per_m != 0.0 else 0.0
            tw_i = -twist_per_m * SA.clamp(xi, twist_x0, twist_x1) if twist_per_m != 0.0 else 0.0
            o_row.append(bm.verts.new((xo, ro * math.sin(phi_k + tw_o), ro * math.cos(phi_k + tw_o))))
            i_row.append(bm.verts.new((xi, ri * math.sin(phi_k + tw_i), ri * math.cos(phi_k + tw_i))))
        og.append(o_row)
        ig.append(i_row)

    def _face(vs: list[Any], midx: int, sm: bool) -> None:
        try:
            f = bm.faces.new(vs)
            f.material_index, f.smooth = midx, sm
        except ValueError:
            pass

    for k in range(segs):
        for i in range(n_p - 1):
            _face([og[k][i], og[k][i + 1], og[k + 1][i + 1], og[k + 1][i]], 0, True)
            _face([ig[k][i + 1], ig[k][i], ig[k + 1][i], ig[k + 1][i + 1]], inner_idx, True)
        _face([og[k][0], og[k + 1][0], ig[k + 1][0], ig[k][0]], 0, False)
        _face([og[k + 1][-1], og[k][-1], ig[k][-1], ig[k + 1][-1]], 0, False)
    if abs((phi1 - phi0) - math.tau) > 1e-3:
        for i in range(n_p - 1):
            _face([og[0][i + 1], og[0][i], ig[0][i], ig[0][i + 1]], cut_idx, False)
            _face([og[segs][i], og[segs][i + 1], ig[segs][i + 1], ig[segs][i]], cut_idx, False)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if bevel_w > 0.0:
        _add_bevel(obj, width=bevel_w, segs=2)
    return obj


def _build_brass_casing(col: Any, mats: dict[str, Any]) -> Any:
    """9x19mm SAAMI cutaway brass casing with matched X stations (ZERO Y=0 cut crease) & 0.00mm obturation seal."""
    outer = [
        (-0.1915, 0.0492), (-0.1905, 0.0498), (-0.1790, 0.0498), (-0.1775, 0.0436),
        (-0.1680, 0.0436), (-0.1615, 0.0492), (-0.1605, 0.0490), (-0.1535, 0.0489),
        (-0.1460, 0.0488), (-0.1380, 0.0486), (-0.0950, 0.0482), (-0.0466, 0.0479),
        (-0.0150, 0.0477), (0.0000, 0.0476),
    ]
    inner = [
        (-0.1915, C.PRIMER_RADIUS), (-0.1905, C.PRIMER_RADIUS), (-0.1790, C.PRIMER_RADIUS), (-0.1775, C.PRIMER_RADIUS),
        (-0.1680, C.PRIMER_RADIUS), (-0.1615, C.PRIMER_RADIUS), (-0.1605, C.FLASH_HOLE_RADIUS), (-0.1535, C.FLASH_HOLE_RADIUS),
        (-0.1460, C.FLASH_HOLE_RADIUS), (-0.1380, C.CASE_INNER_R), (-0.0950, C.CASE_INNER_R),
        (-0.0466, C.BULLET_RADIUS + 0.0004), (-0.0150, C.BULLET_RADIUS + 0.0003), (0.0000, C.BULLET_RADIUS + 0.0001),
    ]
    case = _revolved_shell(
        "Brass_Case_Cutaway", outer, inner, [mats["brass_case"], mats["brass_cut"], mats["brass_inner_scorched"]], col,
        segs=RADIAL_SEGS, cut_idx=1, bevel_w=0.00035, inner_idx=2,
    )
    basis = case.shape_key_add(name="Basis", from_mix=False)
    swell = case.shape_key_add(name="Obturation_Swell", from_mix=False)
    for idx in range(len(case.data.vertices)):
        co = basis.data[idx].co
        r = math.hypot(co.y, co.z)
        if co.x > -0.1615 and r > 0.024:
            axial = SA.smoothstep(-0.1615, -0.1460, co.x)
            r_nom_out = SA.lerp(0.0488, 0.0476, SA.clamp((co.x + 0.146) / 0.146, 0.0, 1.0))
            dr = max(0.0, (C.CHAMBER_INNER_R + 0.00028) - r_nom_out) * axial
            sc = (r + dr) / max(1e-6, r)
            swell.data[idx].co = Vector((co.x, co.y * sc, co.z * sc))
        else:
            swell.data[idx].co = co.copy()

    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, base_step=6,
        dense_windows=((C.EV["brass_swell"] - 16, C.EV["seal_lock"] + 16), (C.EV["muzzle_exit"] - 2, C.TOTAL_FRAMES)),
    )
    for f in kfs:
        swell.value = SA.clamp(C.brass_swell_radius(float(f)) / max(1e-6, C.BRASS_MAX_SWELL_M), 0.0, 1.0)
        swell.keyframe_insert("value", frame=f)
    return case


def _build_headstamp(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Dark oxidized debossed CNC headstamp `GOYAL S MO  9MM` with balanced kerning (100% unobstructed)."""
    r_mid = 0.0366
    glyphs = (("G", 154.0), ("O", 145.5), ("Y", 137.0), ("A", 128.5), ("L", 120.5), ("S", 107.0), ("M", 93.0), ("O", 83.5), ("9", 52.0), ("M", 42.5), ("M", 32.0))
    objs: list[Any] = []
    for idx, (ch, deg) in enumerate(glyphs):
        phi = math.radians(deg)
        sp, cp = math.sin(phi), math.cos(phi)
        rot_m = Matrix(((0.0, 0.0, -1.0, 0.0), (-cp, sp, 0.0, 0.0), (sp, cp, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
        fc = bpy.data.curves.new(f"Headstamp_Ch_{idx:02d}", type="FONT")
        fc.body, fc.size, fc.extrude, fc.bevel_depth, fc.bevel_resolution = ch, 0.0086, 0.00018, 0.00004, 2
        fc.align_x, fc.align_y = "CENTER", "CENTER"
        fc.materials.append(mats["headstamp_dark"])
        obj = bpy.data.objects.new(f"Headstamp_{idx:02d}_{ch}", fc)
        obj.matrix_world, obj.parent = Matrix.Translation(Vector((C.CASE_BASE_X - 0.00006, r_mid * sp, r_mid * cp))) @ rot_m, parent
        col.objects.link(obj)
        objs.append(obj)
    return objs


def _build_boxer_primer(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Flush-dented Boxer cup crushing granular priming cake straight against 3-legged brass anvil (ZERO air gap)."""
    rc, w, dent_max = C.PRIMER_RADIUS - 0.0003, 0.0024, C.PIN_STRIKE_X - C.PIN_REST_X
    cup = _revolved_shell(
        "Boxer_Primer_Cup",
        [(-0.1912, 0.0000), (-0.1912, 0.0028), (-0.1912, 0.0056), (-0.1912, 0.0084), (-0.1912, 0.0116), (-0.1912, 0.0148), (-0.1912, rc - 0.0014), (-0.1895, rc), (-0.1622, rc)],
        [(-0.1886, 0.0000), (-0.1886, 0.0028), (-0.1886, 0.0056), (-0.1886, 0.0084), (-0.1886, 0.0116), (-0.1886, 0.0148), (-0.1886, rc - w), (-0.1872, rc - w), (-0.1622, rc - w)],
        [mats["primer_cup"], mats["brass_cut"]], col, segs=48, cut_idx=1, bevel_w=0.00022,
    )
    bc, cc = cup.shape_key_add(name="Basis", from_mix=False), cup.shape_key_add(name="Primer_Crush", from_mix=False)
    for idx in range(len(cup.data.vertices)):
        co = bc.data[idx].co
        r = math.hypot(co.y, co.z)
        dent = dent_max * (1.0 - SA.smoothstep(0.0020, 0.0148, r)) if (co.x < -0.1850 and r < 0.0148) else 0.0
        cc.data[idx].co = Vector((co.x + dent, co.y, co.z))

    r_pel, x_p0, x_p1 = rc - w - 0.0003, -0.1884, C.ANVIL_X0 - 0.0020
    p_rs = (0.0001, 0.0028, 0.0056, 0.0084, 0.0118, 0.0152, r_pel)
    pellet = _revolved_shell(
        "Primer_Explosive_Pellet",
        [(x_p0, r) for r in p_rs], [(x_p1, r) for r in p_rs],
        [mats["primer_compound"], mats["primer_compound"]], col, segs=48, cut_idx=1, bevel_w=0.00014,
    )
    bp, pp = pellet.shape_key_add(name="Basis", from_mix=False), pellet.shape_key_add(name="Pellet_Pinch", from_mix=False)
    for idx in range(len(pellet.data.vertices)):
        co = bp.data[idx].co
        r = math.hypot(co.y, co.z)
        if co.x < (x_p0 + x_p1) * 0.5:
            dent = dent_max * (1.0 - SA.smoothstep(0.0020, 0.0148, r))
            pp.data[idx].co = Vector((co.x + dent, co.y, co.z))
        else:
            wrap = 0.0020 * (1.0 - SA.smoothstep(0.0022, 0.0095, r))
            pp.data[idx].co = Vector((co.x + wrap, co.y, co.z))

    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, base_step=8,
        dense_windows=((C.EV["pin_strike"] - 2, C.EV["primer_crush"] + 10), (C.EV["pellet_pinch"] - 4, C.EV["primer_spark"] + 10)),
    )
    for f in kfs:
        d = C.primer_crush_depth(float(f))
        cc.value = pp.value = d
        cc.keyframe_insert("value", frame=f)
        pp.keyframe_insert("value", frame=f)
    SA.keyframe_visibility(pellet, [(1, C.EV["primer_spark"] + 24)], total_frames=C.TOTAL_FRAMES)

    # Smooth machined 3-legged Boxer brass anvil seated directly against crushed pellet nose
    mesh_a = bpy.data.meshes.new("Boxer_Anvil_3Leg")
    mesh_a.materials.append(mats["anvil_brass"])
    bm = bmesh.new()
    ax0 = C.ANVIL_X0 - 0.0020
    nose_pts = [
        (ax0, 0.0005), (ax0 + 0.0007, 0.0026), (ax0 + 0.0020, 0.0048),
        (ax0 + 0.0038, 0.0068), (ax0 + 0.0060, 0.0082), (ax0 + 0.0072, 0.0068), (ax0 + 0.0076, 0.0005),
    ]
    a_segs = 36
    a_rings = [[bm.verts.new((x, r * math.sin(math.tau * k / a_segs), r * math.cos(math.tau * k / a_segs))) for k in range(a_segs)] for x, r in nose_pts]
    for i in range(len(a_rings) - 1):
        for k in range(a_segs):
            kn = (k + 1) % a_segs
            bm.faces.new([a_rings[i][k], a_rings[i + 1][k], a_rings[i + 1][kn], a_rings[i][kn]]).smooth = True
    bm.faces.new(list(reversed(a_rings[0]))).smooth = bm.faces.new(a_rings[-1]).smooth = True

    for deg in (30.0, 90.0, 150.0):
        ang = math.radians(deg)
        sp, cp = math.sin(ang), math.cos(ang)
        p0, p1 = Vector((ax0 + 0.0054, 0.0064 * sp, 0.0064 * cp)), Vector((C.ANVIL_X1 - 0.0002, 0.0178 * sp, 0.0178 * cp))
        dv = p1 - p0
        rq = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((p0 + p1) * 0.5) @ rq @ Matrix.Diagonal((0.0036, 0.0044, dv.length, 1.0)))
        for v in ret["verts"]:
            for ef in v.link_faces:
                ef.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh_a)
    bm.free()
    anvil = bpy.data.objects.new("Boxer_Anvil_3Leg", mesh_a)
    col.objects.link(anvil)
    _add_bevel(anvil, width=0.0003, segs=2)
    return {"cup": cup, "pellet": pellet, "anvil": anvil}


def _build_powder_bed(col: Any, mats: dict[str, Any]) -> list[Any]:
    """2,600 dense dark graphite smokeless powder granules gravity-settled along lower 75% of case cavity."""
    rng = random.Random(91907)
    zones = (
        ("Powder_Bed_Rear", C.POWDER_X0 + 0.0010, -0.1120, 920, C.EV["powder_ignite"] + 6, 708),
        ("Powder_Bed_Mid", -0.1120, -0.0790, 880, C.EV["powder_ignite"] + 36, 768),
        ("Powder_Bed_Front", -0.0790, C.POWDER_X1 - 0.0010, 800, C.EV["gas_roar"] + 10, 823),
    )
    objs: list[Any] = []
    for zname, x0, x1, target_n, fb0, fb1 in zones:
        mesh = bpy.data.meshes.new(zname)
        mesh.materials.append(mats["powder_grain"])
        bm, placed, tries = bmesh.new(), 0, 0
        for ix in range(6):
            xc = SA.lerp(x0 + 0.002, x1 - 0.002, ix / 5.0)
            rm_c = (C.CASE_INNER_R - 0.0032) if xc > -0.138 else SA.lerp(0.0110, C.CASE_INNER_R - 0.0034, (xc - C.POWDER_X0) / 0.008)
            for jz in range(3):
                zc = SA.lerp(-rm_c * 0.62, rm_c * 0.12, jz / 2.0)
                yc = SA.lerp(0.010, max(0.012, math.sqrt(max(1e-6, rm_c * rm_c - zc * zc)) * 0.68), 0.55)
                bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0072, matrix=Matrix.Translation((xc, yc, zc)))
        hex_sc = tuple((math.cos(math.tau * k / 6.0), math.sin(math.tau * k / 6.0)) for k in range(6))
        while placed < target_n and tries < target_n * 18:
            tries += 1
            x = rng.uniform(x0, x1)
            rm = (C.CASE_INNER_R - 0.0014) if x > -0.138 else SA.lerp(0.0115, C.CASE_INNER_R - 0.0016, (x - C.POWDER_X0) / 0.008)
            z = SA.lerp(-rm, min(rm, rm * (0.46 + 0.08 * math.sin(x * 46.0) + rng.uniform(-0.05, 0.05))), rng.random() ** 1.24)
            y_lim = math.sqrt(max(0.0, rm * rm - z * z))
            if y_lim < 0.0016:
                continue
            y = rng.uniform(0.0005, min(y_lim, 0.014)) if (rng.random() < 0.42) else rng.uniform(0.0008, y_lim)
            rg, h_tg = rng.uniform(0.00105, 0.00175), rng.uniform(0.00030, 0.00052)
            m_xf = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "X") @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Y")
            v_bot = [bm.verts.new(m_xf @ Vector((rg * cx, rg * cy, -h_tg))) for cx, cy in hex_sc]
            v_top = [bm.verts.new(m_xf @ Vector((rg * 0.90 * cx, rg * 0.90 * cy, h_tg))) for cx, cy in hex_sc]
            bm.faces.new(v_bot[::-1])
            bm.faces.new(v_top)
            for k in range(6):
                bm.faces.new((v_bot[k], v_bot[(k + 1) % 6], v_top[(k + 1) % 6], v_top[k]))
            placed += 1
        piv = Vector(((x0 + x1) * 0.5, 0.016, -0.012))
        bmesh.ops.translate(bm, verts=bm.verts, vec=-piv)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(zname, mesh)
        obj.location = piv
        col.objects.link(obj)
        f_mid = int(SA.lerp(fb0, fb1, 0.56))
        for fk, sv in ((1, 1.0), (fb0, 1.0), (fb0 + 20, 1.02), (f_mid, 0.58), (fb1, 0.05)):
            obj.scale = (sv, sv, sv)
            obj.keyframe_insert("scale", frame=fk)
        SA.keyframe_visibility(obj, [(1, fb1 + 1)], total_frames=C.TOTAL_FRAMES)
        objs.append(obj)
    return objs


def _build_fmj_bullet(col: Any, mats: dict[str, Any], bullet_root: Any) -> dict[str, Any]:
    """Exact C1-tangent 9mm FMJ with 144x36 HELIX-ALIGNED topology (ZERO diagonal sawtooth rifling grooves!)."""
    bl, br, jt, x_og0, r_tip = C.BULLET_LEN, C.BULLET_RADIUS, 0.0056, 0.0660, 0.0135
    x_c, dx = bl - r_tip, (bl - r_tip) - x_og0
    r_arc = (dx * dx + br * br - r_tip * r_tip) / (2.0 * (br - r_tip))
    th_end = math.atan2(dx, r_arc - br)
    rad_per_m, pitch = (2.0 * math.pi * C.RIFLING_TURNS) / C.BARREL_LEN, math.tau / C.RIFLING_LANDS
    outer: list[tuple[float, float]] = [(0.000, br - 0.0014), (0.003, br - 0.0002), (0.006, br)] + [(SA.lerp(0.006, x_og0, s / 36.0), br) for s in range(1, 37)]
    inner: list[tuple[float, float]] = [(0.000, br - jt), (0.003, br - jt), (0.006, br - jt)] + [(SA.lerp(0.006, x_og0, s / 36.0), br - jt) for s in range(1, 37)]
    for s in range(1, 25):
        th = th_end * (s / 24.0)
        x, r = x_og0 + r_arc * math.sin(th), max(0.0008, br - r_arc * (1.0 - math.cos(th)))
        outer.append((x, r))
        inner.append((min(x, bl - jt * 1.05), max(0.0005, r - jt)))
    for s in range(1, 13):
        ang = SA.lerp(th_end, math.pi * 0.5, s / 12.0)
        x, r = x_c + r_tip * math.sin(ang), max(0.0003, r_tip * math.cos(ang))
        outer.append((x, r))
        inner.append((min(x - jt * 0.85, bl - jt * 1.10), max(0.0002, r * 0.50)))

    # 144 segs (24/pitch) helically sheared along exact 1:10 RH twist so groove walls follow exact quad loops!
    jacket = _revolved_shell(
        "Bullet_Copper_Jacket", outer, inner, [mats["copper_jacket"], mats["brass_cut"]], col,
        phi0=0.0, phi1=math.tau, segs=144, cut_idx=1, bevel_w=0.0, twist_per_m=rad_per_m, twist_x0=0.006, twist_x1=x_og0,
    )
    bj, eg = jacket.shape_key_add(name="Basis", from_mix=False), jacket.shape_key_add(name="Rifling_Engrave", from_mix=False)
    for idx in range(len(jacket.data.vertices)):
        co = bj.data[idx].co
        r = math.hypot(co.y, co.z)
        if 0.006 <= co.x <= x_og0 + 0.001 and r > br - 0.0022:
            d_phi = abs(((math.atan2(co.y, co.z) + rad_per_m * co.x + 0.5 * pitch) % pitch) - 0.5 * pitch)
            groove = 1.0 - SA.smoothstep(0.075, 0.115, d_phi)
            ax = SA.smoothstep(0.006, 0.011, co.x) * (1.0 - SA.smoothstep(0.050, x_og0, co.x))
            sc = (r - 0.00065 * groove * ax) / max(1e-6, r)
            eg.data[idx].co = Vector((co.x, co.y * sc, co.z * sc))
        else:
            eg.data[idx].co = co.copy()

    r_lead = br - jt - 0.0001
    core = _revolved_shell(
        "Bullet_Lead_Core", [(0.000, r_lead), (0.006, r_lead)], [(0.000, 0.0000), (0.006, 0.0000)],
        [mats["lead_core"], mats["lead_core"]], col, phi0=0.0, phi1=math.tau, segs=56, cut_idx=1, bevel_w=0.00015,
    )
    jacket.parent = core.parent = bullet_root
    rs_sock = mats["copper_jacket"].node_tree.nodes["RiflingScore"].outputs[0] if ("RiflingScore" in mats["copper_jacket"].node_tree.nodes) else None
    bullet_root.rotation_mode = "XYZ"
    for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=5, dense_windows=((C.EV["bullet_shove"] - 2, C.TOTAL_FRAMES),)):
        bx, spin_rad = C.bullet_pose(float(f))
        bullet_root.location, bullet_root.rotation_euler = (bx, 0.0, 0.0), (spin_rad, 0.0, 0.0)
        bullet_root.keyframe_insert("location", frame=f)
        bullet_root.keyframe_insert("rotation_euler", frame=f)
        ev = SA.smoothstep(C.EV["rifling_enter"], C.EV["rifling_bite"], float(f))
        eg.value = ev
        eg.keyframe_insert("value", frame=f)
        if rs_sock is not None:
            rs_sock.default_value = ev
            rs_sock.keyframe_insert("default_value", frame=f)
    return {"jacket": jacket, "core": core, "root": bullet_root}


def build_hero_cartridge(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble cutaway 9mm case, debossed headstamp, 3-leg Boxer primer, 2,600 granules & helix-aligned FMJ."""
    case = _build_brass_casing(col, mats)
    return {"case": case, "headstamp": _build_headstamp(col, mats, case), "primer": _build_boxer_primer(col, mats), "powder": _build_powder_bed(col, mats), "bullet": _build_fmj_bullet(col, mats, local_roots["bullet"])}
