"""hero_shotgun_shell.py — Cutaway 12ga Shell, Granular Powder Bed, Articulated 4-Petal Wad, 9 Pellets & Brand."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix  # type: ignore[import-not-found]

import shotgun_contract as C


def _mat(mats: dict[str, Any], key: str, fallback: str = "receiver_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _set_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type not in ("MESH", "FONT", "CURVE"):
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.020, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def finish_bmesh(
    name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True,
    bevel: float = 0.0, split_deg: float = 0.0, silver_bevel_idx: int = -1,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(34.0)]
        if sharp:
            res = bmesh.ops.bevel(bm, geom=sharp, offset=bevel, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
            if silver_bevel_idx >= 0:
                for f in res.get("faces", ()):
                    if any(ef.material_index == silver_bevel_idx for e in f.edges for ef in e.link_faces if ef is not f):
                        f.material_index = silver_bevel_idx
    if split_deg > 0.0:
        ang = math.radians(split_deg)
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > ang]
        if sharp:
            bmesh.ops.split_edges(bm, edges=sharp)
        for f in bm.faces:
            f.smooth = True
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 48) -> None:
    step = 2.0 * math.pi / segs
    rings = [
        [bm.verts.new((x, 0.0, 0.0))] if r <= 1e-6
        else [bm.verts.new((x, r * math.cos(k * step), r * math.sin(k * step))) for k in range(segs)]
        for x, r, _ in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            f.material_index, f.smooth = mi, sm


def revolve_profile_x(
    bm: Any, prof: list[tuple[float, float]], segs: int = 48, arc: tuple[float, float] | None = None,
    seg_mats: tuple[int, ...] | None = None, cap_mat: int = 0, z0: float = 0.0,
) -> None:
    """Revolve closed 2D `(x, r)` loop around +X with per-segment materials & silver CNC cutaway caps."""
    m = len(prof)
    a0, a1, closed = (0.0, 2.0 * math.pi, True) if arc is None else (arc[0], arc[1], False)
    n_r = segs if closed else segs + 1
    rings = [
        [bm.verts.new((x, r * math.cos(a0 + (a1 - a0) * k / segs), z0 + r * math.sin(a0 + (a1 - a0) * k / segs)))
         for x, r in prof]
        for k in range(n_r)
    ]
    for k in range(segs):
        r0, r1 = rings[k], rings[(k + 1) % segs if closed else k + 1]
        for j in range(m):
            fc = bm.faces.new((r0[j], r1[j], r1[(j + 1) % m], r0[(j + 1) % m]))
            if seg_mats is not None:
                fc.material_index = seg_mats[j % len(seg_mats)]
    if not closed:
        bm.faces.new(list(reversed(rings[0]))).material_index = cap_mat
        bm.faces.new(rings[-1]).material_index = cap_mat


def _add_tube_x(
    bm: Any, x0: float, x1: float, r_in: float, r_out: float, z0: float = 0.0,
    segs: int = 44, mi: int = 0, closed_arc: tuple[float, float] | None = None,
    rib_n: int = 0, rib_amp: float = 0.0, inner_mi: int | None = None,
) -> None:
    ch = min(0.00045, 0.25 * max(1e-5, r_out - r_in))
    prof = ((x0, r_in + ch, 0.0), (x0 + ch, r_in, 0.0), (x1 - ch, r_in, 0.0), (x1, r_in + ch, 0.0),
            (x1, r_out - ch, 0.5), (x1 - ch, r_out, 1.0), (x0 + ch, r_out, 1.0), (x0, r_out - ch, 0.5))
    angs = [2.0 * math.pi * k / segs for k in range(segs)] if closed_arc is None else [
        closed_arc[0] + (closed_arc[1] - closed_arc[0]) * k / segs for k in range(segs + 1)
    ]
    rings = [
        [bm.verts.new((x, (r + rib_amp * rw * math.cos(rib_n * th)) * math.cos(th),
                       z0 + (r + rib_amp * rw * math.cos(rib_n * th)) * math.sin(th))) for th in angs]
        for x, r, rw in prof
    ]
    for i, r0 in enumerate(rings):
        r1, sm = rings[(i + 1) % len(rings)], abs(prof[(i + 1) % len(prof)][0] - prof[i][0]) >= 1e-5
        f_mi = inner_mi if (inner_mi is not None and i in (0, 1, 2)) else mi
        for k in range(segs):
            kn = (k + 1) % segs if closed_arc is None else (k + 1)
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])); f.material_index, f.smooth = f_mi, sm
    if closed_arc is not None:
        bm.faces.new(list(reversed([r[0] for r in rings]))).material_index = mi
        bm.faces.new([r[-1] for r in rings]).material_index = mi


def build_shell_and_powder(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build cutaway 12ga high-brass head, ribbed ruby polyethylene hull & exposed granular powder bed."""
    x0, br_x1, sh_x1 = C.CHAMBER_START_X, C.CHAMBER_START_X + C.BRASS_HEAD_LEN, C.CHAMBER_END_X
    bm_br = bmesh.new()
    revolve_x(bm_br, (
        (x0 + 0.00015, 0.0, 1), (x0 + 0.00015, 0.00295, 1), (x0 + 0.0005, 0.00315, 1), (x0 + 0.0005, 0.00335, 0),
        (x0, 0.00335, 0), (x0, 0.0056, 0), (x0 + 0.00022, 0.0059, 0), (x0 + 0.00022, 0.0078, 0), (x0, 0.0081, 0),
        (x0, 0.0109, 0), (x0 + 0.0004, 0.01125, 0), (x0 + 0.0018, 0.01125, 0), (x0 + 0.0022, 0.01038, 0),
        (x0 + 0.0050, 0.01038, 0), (x0 + 0.0050, 0.0032, 0), (x0 + 0.0070, 0.0032, 0),
        (x0 + 0.0070, 0.0016, 1), (x0 + 0.0050, 0.0016, 1), (x0 + 0.0050, 0.0, 1),
    ), segs=48)
    s_arc = (math.radians(-100.0), math.radians(102.0))  # Open -Y cutaway window matching steel barrel
    for sx0, sx1, ro in ((x0 + 0.0050, x0 + 0.0088, 0.01036), (x0 + 0.0088, x0 + 0.0097, 0.01008),
                         (x0 + 0.0097, x0 + 0.0128, 0.01036), (x0 + 0.0128, x0 + 0.0137, 0.01008), (x0 + 0.0137, br_x1, 0.01036)):
        _add_tube_x(bm_br, sx0, sx1, 0.00935, ro, 0.0, segs=44, mi=0, closed_arc=s_arc)
    brass = finish_bmesh("SG_Shell_Brass_Head", bm_br, (_mat(mats, "brass_head"), _mat(mats, "hammer_steel")), col, parent=parent)

    bm_hu = bmesh.new()
    _add_tube_x(bm_hu, br_x1 - 0.0004, sh_x1 - 0.0022, 0.00935, C.SHELL_RADIUS - 0.00018, 0.0,
                segs=72, closed_arc=s_arc, rib_n=32, rib_amp=0.00024, inner_mi=1)
    _add_tube_x(bm_hu, sh_x1 - 0.0022, sh_x1, 0.00922, C.SHELL_RADIUS - 0.00035, 0.0, segs=48, closed_arc=s_arc, inner_mi=1)
    hull = finish_bmesh("SG_Shell_Ruby_Hull", bm_hu, (_mat(mats, "shell_ruby_hull"), _mat(mats, "shell_hull_char")), col, parent=parent, cast_shadow=True)

    bm_pw = bmesh.new()
    revolve_profile_x(bm_pw, [(x0 + 0.0075, 0.0090), (C.WAD_START_X - 0.0006, 0.0090), (C.WAD_START_X - 0.0006, 0.0018), (x0 + 0.0075, 0.0018)],
                      segs=28, arc=(math.radians(-88.0), math.radians(88.0)))
    for k in range(48):
        fx = x0 + 0.0085 + 0.0185 * ((k * 0.381966 + 0.11) % 1.0)
        fz = -0.0072 + 0.0144 * ((k * 0.6180339) % 1.0)
        fy = -0.0018 - 0.0024 * math.sin(k * 1.9)
        m_fl = Matrix.Translation((fx, fy, fz)) @ Matrix.Rotation(k * 0.7, 4, "X") @ Matrix.Diagonal((0.0014, 0.0009, 0.0014, 1.0))
        bmesh.ops.create_icosphere(bm_pw, subdivisions=1, radius=1.0, matrix=m_fl)
    powder = finish_bmesh("SG_Powder_Bed", bm_pw, _mat(mats, "powder_bed"), col, parent=parent)
    return {"brass_head": brass, "ruby_hull": hull, "powder_bed": powder}


def build_articulated_wad(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build articulated 12ga HDPE wad: gas seal, crushable accordion cushion & 4 ribbed hinged petals."""
    wad_mat, seal_mat, sl, cl = _mat(mats, "wad_polymer"), _mat(mats, "wad_gas_seal", "wad_polymer"), C.WAD_SEAL_LEN, C.WAD_CUSHION_LEN
    wad_root = make_empty("Wad_Root", (C.WAD_START_X, 0.0, 0.0), col, parent=parent)

    bm_s = bmesh.new()
    revolve_x(bm_s, ((0.0024, 0.0, 0), (0.0024, 0.0066, 0), (0.0004, 0.0079, 0), (0.0, 0.0085, 0),
                     (0.0, 0.00912, 0), (0.0018, 0.00912, 0), (0.0024, 0.00875, 0), (sl, 0.00875, 0), (sl, 0.0, 0)), segs=48)
    gas_seal = finish_bmesh("Wad_Gas_Seal", bm_s, seal_mat, col, parent=wad_root)

    bm_c, c_prof = bmesh.new(), [(0.0, 0.0, 0)]
    for i in range(4):
        xa, xb = cl * (i / 4.0), cl * ((i + 1) / 4.0)
        c_prof.extend(((xa, 0.0054, 0), (xa + 0.0004, 0.00865, 0), (0.5 * (xa + xb), 0.00885, 0), (xb - 0.0004, 0.00865, 0), (xb, 0.0054, 0)))
    c_prof.append((cl, 0.0, 0)); revolve_x(bm_c, tuple(c_prof), segs=44)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        th = math.radians(ang_d)
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0.5 * cl, 0.0071 * math.cos(th), 0.0071 * math.sin(th))) @ Matrix.Rotation(th, 4, "X") @ Matrix.Diagonal((cl, 0.0018, 0.0022, 1.0)))
    cushion = finish_bmesh("Wad_Cushion", bm_c, wad_mat, col, parent=wad_root); cushion.location = (sl, 0.0, 0.0)

    cup_base = make_empty("Wad_Cup_Base", (sl + cl, 0.0, 0.0), col, parent=wad_root)
    cf_x = C.WAD_CUP_FLOOR_X
    bm_b = bmesh.new(); revolve_x(bm_b, ((-0.0024, 0.0, 0), (-0.0024, 0.00908, 0), (cf_x, 0.00908, 0), (cf_x, 0.0, 0)), segs=48)
    finish_bmesh("Wad_Cup_Floor", bm_b, wad_mat, col, parent=cup_base)

    petals, r_in, r_out, p_len, arc_segs, half_arc = [], C.WAD_CUP_INNER_R, 0.00916, C.WAD_CUP_LEN, 16, math.radians(39.0)
    p_stations = ((0.0, r_in + 0.00012, r_out - 0.00010, 0.96, 0.0), (0.0012, r_in, r_out, 1.0, 1.0),
                  (0.012, r_in, r_out, 1.0, 1.0), (p_len - 0.0024, r_in, r_out, 0.98, 0.9),
                  (p_len - 0.0008, r_in + 0.00014, r_out - 0.00012, 0.92, 0.4), (p_len, r_in + 0.00028, r_out - 0.00024, 0.84, 0.0))
    for idx, ang_d in enumerate(C.PETAL_ANGLES_DEG):
        frame_e = make_empty(f"Wad_Petal_Frame_{idx}", (0.0, 0.0, 0.0), col, parent=cup_base)
        frame_e.rotation_euler = (math.radians(ang_d), 0.0, 0.0)
        bm_p, rings = bmesh.new(), []
        for x_p, ri, ro, aw, rw in p_stations:
            ha = half_arc * aw
            outer_r = []
            for k in range(arc_segs + 1):
                u = -1.0 + 2.0 * k / arc_segs
                th = ha * u
                rib = rw * (0.00022 * math.exp(-((u * 3.8) ** 2)) + 0.00014 * math.exp(-(((abs(u) - 0.56) * 5.0) ** 2)))
                rk = ro + rib - 0.00016 * max(0.0, (abs(u) - 0.86) / 0.14)
                outer_r.append(bm_p.verts.new((x_p, rk * math.cos(th) - r_out, rk * math.sin(th))))
            inner_r = [bm_p.verts.new((x_p, ri * math.cos(ha - 2.0 * ha * k / arc_segs) - r_out, ri * math.sin(ha - 2.0 * ha * k / arc_segs))) for k in range(arc_segs + 1)]
            rings.append(outer_r + inner_r)
        n_loop = len(rings[0])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(n_loop):
                kn = (k + 1) % n_loop
                bm_p.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
        bm_p.faces.new(list(reversed(rings[0]))); bm_p.faces.new(rings[-1])
        petal = finish_bmesh(f"Wad_Petal_{idx}", bm_p, wad_mat, col, parent=frame_e); petal.location = (0.0, r_out, 0.0)
        petals.append(petal)
    return {"wad_root": wad_root, "gas_seal": gas_seal, "cushion": cushion, "cup_base": cup_base, "petals": petals}


def build_pellets_and_brand(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], Any]:
    """Build 9 gleaming 00-buckshot steel pellets + 3D engraved `GOYAL S MO 12GA` receiver stencil."""
    pellets, p_mat = [], _mat(mats, "buckshot_pellet")
    for idx in range(C.PELLET_COUNT):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=C.PELLET_RADIUS)
        for f in bm.faces:
            f.smooth = True
        pellets.append(finish_bmesh(f"Pellet_{idx}", bm, p_mat, col))
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("SG_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0038, 0.00045, 0.00005, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.03
    if font is not None:
        curve.font = font
    brand = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    brand.location, brand.rotation_euler, brand.parent = C.BRAND_RECEIVER_POS, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), parent
    _set_mat(brand, _mat(mats, "brand_white")); col.objects.link(brand)
    return pellets, brand
