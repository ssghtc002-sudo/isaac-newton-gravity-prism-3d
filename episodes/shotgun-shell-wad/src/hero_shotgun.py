"""hero_shotgun.py — Real Blendkit SPAS-12 Cutaway, Crystal-Sapphire Barrel, 12ga Shell, 4-Petal Wad & 9 Pellets."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import shotgun_contract as C
import studio_animation as SA

_POLYMER_PARTS: frozenset[str] = frozenset({"Part_8_low", "Part_16_low"})
_HIDE_PARTS: frozenset[str] = frozenset({"Part_9_low", "Part_5_low"})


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


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.020, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 48) -> None:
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


def _add_tube_x(
    bm: Any, x0: float, x1: float, r_in: float, r_out: float, z0: float = 0.0,
    segs: int = 44, mi: int = 0, closed_arc: tuple[float, float] | None = None,
    rib_n: int = 0, rib_amp: float = 0.0,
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
        for k in range(segs):
            kn = (k + 1) % segs if closed_arc is None else (k + 1)
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])); f.material_index, f.smooth = mi, sm
    if closed_arc is not None:
        bm.faces.new(list(reversed([r[0] for r in rings]))).material_index = mi
        bm.faces.new([r[-1] for r in rings]).material_index = mi


def _carve_cutaway_world(obj: Any, planes: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...], pred: Callable[[Vector], bool]) -> None:
    mw = obj.matrix_world
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.transform(mw)
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, dist=1e-5)
    del_faces = [f for f in bm.faces if pred(f.calc_center_median())]
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    bm.transform(mw.inverted()); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(obj.data); bm.free(); obj.data.update()


def _world_bbox(objs: list[Any]) -> tuple[float, float, float, float, float, float]:
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" and not o.hide_render for c in o.bound_box]
    return (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))


def _load_and_align_spas12(col: Any, mats: dict[str, Any], sg_root: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["spas12_blendkit_id"], root_name="SPAS12_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = sg_root, "XYZ"
    bk_root.rotation_euler = Euler(tuple(math.radians(a) for a in C.SPAS12_ALIGN_EULER_DEG), "XYZ")
    bk_root.location = Vector(C.SPAS12_WORLD_OFFSET); bpy.context.view_layer.update()
    meshes = [o for o in bk_root.children_recursive if o.type == "MESH"]
    parts = {o.name.split(".")[0]: o for o in meshes}
    for base, o in parts.items():
        _set_mat(o, _mat(mats, "polymer_forend" if base in _POLYMER_PARTS else "receiver_steel"))
    if "Part_9_low" in parts:  # Lock SPAS-12 barrel centerline to bore (Y=0, Z=0) & muzzle (+0.450)
        p9 = parts["Part_9_low"]
        all9 = [p9.matrix_world @ v.co for v in p9.data.vertices]
        mid9 = [p for p in all9 if -0.12 <= p.x <= 0.30] or all9
        bk_root.location.x += C.MUZZLE_X - max(p.x for p in all9)
        bk_root.location.y -= 0.5 * (min(p.y for p in mid9) + max(p.y for p in mid9)) - C.BORE_Y
        bk_root.location.z -= 0.5 * (min(p.z for p in mid9) + max(p.z for p in mid9)) - C.BORE_Z
        bpy.context.view_layer.update()
    for name in _HIDE_PARTS:
        if name in parts:
            parts[name].hide_viewport = parts[name].hide_render = True
    if "Part_18_low" in parts:  # Surgical cutaway keeping -Y brand flat at X=-0.115 intact
        _carve_cutaway_world(
            parts["Part_18_low"],
            (((-0.092, 0.0, 0.0), (1, 0, 0)), ((-0.106, 0.0, 0.0), (1, 0, 0)),
             ((0.0, 0.014, 0.0), (0, 1, 0)), ((0.0, 0.0, -0.0135), (0, 0, 1)), ((0.0, 0.0, -0.0042), (0, 0, 1))),
            lambda c: c.y < 0.014 and ((c.x > -0.092 and c.z > -0.0135) or (c.x > -0.106 and c.z > -0.0042)),
        )
    if "Part_8_low" in parts:
        _carve_cutaway_world(parts["Part_8_low"], (((0.0, 0.014, 0.0), (0, 1, 0)), ((0.0, 0.0, -0.0135), (0, 0, 1))),
                             lambda c: c.y < 0.014 and c.z > -0.0135)
    bpy.context.view_layer.update()
    return {"bk_root": bk_root, "parts": parts, "bbox": _world_bbox(meshes)}


def _build_sapphire_barrel_and_clamps(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    bm_g = bmesh.new()
    ch_in, r_in, r_ck, r_out, r_ch_out, x0, xm = 0.01042, C.BORE_RADIUS, C.CHOKE_RADIUS, C.BARREL_OUTER_R, 0.0138, C.CHAMBER_START_X, C.MUZZLE_X
    _revolve_x(bm_g, (
        (x0, ch_in + 0.0005, 0), (x0 + 0.0006, ch_in, 0), (C.CHAMBER_END_X, ch_in, 0),
        (0.006, r_in, 0), (C.CHOKE_START_X, r_in, 0), (xm - 0.0010, r_ck, 0), (xm, r_ck + 0.0005, 0),
        (xm, r_out - 0.0005, 0), (xm - 0.0010, r_out, 0), (0.006, r_out, 0),
        (-0.006, r_ch_out, 0), (x0 + 0.0008, r_ch_out, 0), (x0, r_ch_out - 0.0006, 0), (x0, ch_in + 0.0005, 0),
    ), segs=48)
    barrel = _finish_bmesh("SG_Sapphire_Barrel", bm_g, _mat(mats, "sapphire_barrel"), col, parent=parent, cast_shadow=False)

    bm_s = bmesh.new()
    _add_tube_x(bm_s, -0.094, -0.080, 0.0106, 0.0144, 0.0, segs=36, mi=0, closed_arc=(math.radians(-15.0), math.radians(195.0)))
    for cx in (0.252, 0.358, 0.426):
        _add_tube_x(bm_s, cx - 0.007, cx + 0.007, r_out - 0.0001, r_out + 0.0024, 0.0, segs=36, mi=0)
        _add_tube_x(bm_s, cx - 0.007, cx + 0.007, 0.0144, 0.0168, -0.0289, segs=36, mi=0)
        bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((cx, 0.0, -0.0144)) @ Matrix.Diagonal((0.013, 0.010, 0.006, 1.0)))
    bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.432, 0.0, 0.0178)) @ Matrix.Diagonal((0.022, 0.011, 0.010, 1.0)))
    for sy in (-0.0052, 0.0052):
        bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.436, sy, 0.0268)) @ Matrix.Diagonal((0.012, 0.0024, 0.014, 1.0)))
    res_b = bmesh.ops.create_uvsphere(bm_s, u_segments=20, v_segments=14, radius=0.0021, matrix=Matrix.Translation((0.436, 0.0, 0.0298)))
    for v in res_b["verts"]:
        for f in v.link_faces:
            f.material_index, f.smooth = 1, True
    return barrel, _finish_bmesh("SG_Barrel_Clamps_Sight", bm_s, (_mat(mats, "receiver_steel"), _mat(mats, "brass_head")), col, parent=parent)


def _build_shell_and_firing_pin(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    x0, br_x1, sh_x1 = C.CHAMBER_START_X, C.CHAMBER_START_X + C.BRASS_HEAD_LEN, C.CHAMBER_END_X
    bm_br = bmesh.new()
    # Machined high-brass head + recessed headstamp channel + inset 209 chrome-nickel primer cup (slot 1)
    _revolve_x(bm_br, (
        (x0 + 0.00015, 0.0, 1), (x0 + 0.00015, 0.00295, 1), (x0 + 0.0005, 0.00315, 1), (x0 + 0.0005, 0.00335, 0),
        (x0, 0.00335, 0), (x0, 0.0056, 0), (x0 + 0.00022, 0.0059, 0), (x0 + 0.00022, 0.0078, 0), (x0, 0.0081, 0),
        (x0, 0.0109, 0), (x0 + 0.0004, 0.01125, 0), (x0 + 0.0018, 0.01125, 0), (x0 + 0.0022, 0.01038, 0),
        (x0 + 0.0052, 0.01038, 0), (x0 + 0.0052, 0.0032, 0), (x0 + 0.0072, 0.0032, 0),
        (x0 + 0.0072, 0.0016, 1), (x0 + 0.0052, 0.0016, 1), (x0 + 0.0052, 0.0, 1),
    ), segs=48)
    arc = (math.radians(-15.0), math.radians(195.0))
    # High-brass sleeve with 2 crisp machined circumferential crimp grooves
    for sx0, sx1, ro in ((x0 + 0.0050, x0 + 0.0088, 0.01036), (x0 + 0.0088, x0 + 0.0097, 0.01008),
                         (x0 + 0.0097, x0 + 0.0128, 0.01036), (x0 + 0.0128, x0 + 0.0137, 0.01008),
                         (x0 + 0.0137, br_x1, 0.01036)):
        _add_tube_x(bm_br, sx0, sx1, 0.00935, ro, 0.0, segs=44, mi=0, closed_arc=arc)
    brass = _finish_bmesh("SG_Shell_Brass_Head", bm_br, (_mat(mats, "brass_head"), _mat(mats, "buckshot_pellet")), col, parent=parent)

    bm_hu = bmesh.new()
    h_arc = (math.radians(-10.0), math.radians(190.0))
    # Ribbed semi-translucent crimson polyethylene hull (32 longitudinal molded flutes + front crimp collar)
    _add_tube_x(bm_hu, br_x1 - 0.0004, sh_x1 - 0.0022, 0.00935, C.SHELL_RADIUS - 0.00018, 0.0,
                segs=72, closed_arc=h_arc, rib_n=32, rib_amp=0.00024)
    _add_tube_x(bm_hu, sh_x1 - 0.0022, sh_x1, 0.00922, C.SHELL_RADIUS - 0.00035, 0.0, segs=48, closed_arc=h_arc)
    hull = _finish_bmesh("SG_Shell_Ruby_Hull", bm_hu, _mat(mats, "shell_ruby_hull"), col, parent=parent, cast_shadow=False)

    bm_pw = bmesh.new()
    _revolve_x(bm_pw, ((x0 + 0.0085, 0.0, 0), (x0 + 0.0085, 0.0090, 0), (C.WAD_START_X - 0.0006, 0.0090, 0), (C.WAD_START_X - 0.0006, 0.0, 0)), segs=32)
    for k in range(36):
        ang = -0.35 - 2.45 * ((k * 0.6180339) % 1.0)
        fx, rad = x0 + 0.010 + 0.0165 * ((k * 0.381966 + 0.17) % 1.0), 0.0086 + 0.0004 * math.sin(k * 2.1)
        m_fl = Matrix.Translation((fx, rad * math.cos(ang), rad * math.sin(ang))) @ Matrix.Rotation(k * 0.7, 4, "X") @ Matrix.Diagonal((0.0014, 0.0009, 0.0014, 1.0))
        bmesh.ops.create_icosphere(bm_pw, subdivisions=1, radius=1.0, matrix=m_fl)
    powder = _finish_bmesh("SG_Powder_Bed", bm_pw, _mat(mats, "powder_bed"), col, parent=parent)

    bm_fp = bmesh.new()
    _revolve_x(bm_fp, ((-0.0260, 0.0, 0), (-0.0260, 0.0034, 0), (-0.0220, 0.0034, 0), (-0.0210, 0.0022, 0),
                       (-0.0080, 0.0022, 0), (-0.0065, 0.00135, 0), (-0.0012, 0.00135, 0), (-0.0004, 0.00085, 0), (0.0, 0.0, 0)), segs=32)
    return {"brass_head": brass, "ruby_hull": hull, "powder_bed": powder, "firing_pin": _finish_bmesh("SG_Firing_Pin", bm_fp, _mat(mats, "receiver_steel"), col, parent=parent)}


def _build_articulated_wad(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    wad_mat, seal_mat, sl, cl = _mat(mats, "wad_polymer"), _mat(mats, "wad_gas_seal", "wad_polymer"), C.WAD_SEAL_LEN, C.WAD_CUSHION_LEN
    wad_root = _make_empty("Wad_Root", (C.WAD_START_X, 0.0, 0.0), col, parent=parent)

    bm_s = bmesh.new()
    _revolve_x(bm_s, ((0.0024, 0.0, 0), (0.0024, 0.0066, 0), (0.0004, 0.0079, 0), (0.0, 0.0085, 0),
                      (0.0, 0.00912, 0), (0.0018, 0.00912, 0), (0.0024, 0.00875, 0), (sl, 0.00875, 0), (sl, 0.0, 0)), segs=48)
    gas_seal = _finish_bmesh("Wad_Gas_Seal", bm_s, seal_mat, col, parent=wad_root)

    bm_c, c_prof = bmesh.new(), [(0.0, 0.0, 0)]
    for i in range(4):
        xa, xb = cl * (i / 4.0), cl * ((i + 1) / 4.0)
        c_prof.extend(((xa, 0.0054, 0), (xa + 0.0004, 0.00865, 0), (0.5 * (xa + xb), 0.00885, 0), (xb - 0.0004, 0.00865, 0), (xb, 0.0054, 0)))
    c_prof.append((cl, 0.0, 0)); _revolve_x(bm_c, tuple(c_prof), segs=44)
    for ang_d in (0.0, 90.0, 180.0, 270.0):
        th = math.radians(ang_d)
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0.5 * cl, 0.0071 * math.cos(th), 0.0071 * math.sin(th))) @ Matrix.Rotation(th, 4, "X") @ Matrix.Diagonal((cl, 0.0018, 0.0022, 1.0)))
    cushion = _finish_bmesh("Wad_Cushion", bm_c, wad_mat, col, parent=wad_root); cushion.location = (sl, 0.0, 0.0)

    cup_base = _make_empty("Wad_Cup_Base", (sl + cl, 0.0, 0.0), col, parent=wad_root)
    bm_b = bmesh.new(); _revolve_x(bm_b, ((-0.0024, 0.0, 0), (-0.0024, 0.00908, 0), (0.0004, 0.00908, 0), (0.0004, 0.0, 0)), segs=48)
    _finish_bmesh("Wad_Cup_Floor", bm_b, wad_mat, col, parent=cup_base)

    petals, r_in, r_out, p_len, arc_segs, half_arc = [], 0.00856, 0.00916, C.WAD_CUP_LEN, 16, math.radians(39.0)
    # Molded axial stiffening ribs + smooth beveled petal edges & tapered lip
    p_stations = ((0.0, r_in + 0.00012, r_out - 0.00010, 0.96, 0.0), (0.0012, r_in, r_out, 1.0, 1.0),
                  (0.012, r_in, r_out, 1.0, 1.0), (p_len - 0.0024, r_in, r_out, 0.98, 0.9),
                  (p_len - 0.0008, r_in + 0.00014, r_out - 0.00012, 0.92, 0.4), (p_len, r_in + 0.00028, r_out - 0.00024, 0.84, 0.0))
    for idx, ang_d in enumerate(C.PETAL_ANGLES_DEG):
        frame_e = _make_empty(f"Wad_Petal_Frame_{idx}", (0.0, 0.0, 0.0), col, parent=cup_base)
        frame_e.rotation_euler = (math.radians(ang_d), 0.0, 0.0)
        bm_p, rings = bmesh.new(), []
        for x_p, ri, ro, aw, rw in p_stations:
            ha = half_arc * aw
            outer_r = []
            for k in range(arc_segs + 1):
                u = -1.0 + 2.0 * k / arc_segs
                th = ha * u
                # Subtle molded central + twin outer ribs + beveled lateral edge taper
                rib = rw * (0.00022 * math.exp(-((u * 3.8) ** 2)) + 0.00014 * math.exp(-(((abs(u) - 0.56) * 5.0) ** 2)))
                edge_bev = 0.00016 * max(0.0, (abs(u) - 0.86) / 0.14)
                rk = ro + rib - edge_bev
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
        petal = _finish_bmesh(f"Wad_Petal_{idx}", bm_p, wad_mat, col, parent=frame_e); petal.location = (0.0, r_out, 0.0)
        petals.append(petal)
    return {"wad_root": wad_root, "gas_seal": gas_seal, "cushion": cushion, "cup_base": cup_base, "petals": petals}


def _build_pellets_and_brand(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], Any]:
    pellets, p_mat = [], _mat(mats, "buckshot_pellet")
    for idx in range(C.PELLET_COUNT):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=C.PELLET_RADIUS)
        for f in bm.faces:
            f.smooth = True
        pellets.append(_finish_bmesh(f"Pellet_{idx}", bm, p_mat, col))
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("SG_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0033, 0.00045, 0.00005, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.03
    if font is not None:
        curve.font = font
    brand = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    brand.location = C.BRAND_RECEIVER_POS  # Flush on uncut Part_18_low -Y flat beneath cutaway shell
    brand.rotation_euler, brand.parent = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), parent
    _set_mat(brand, _mat(mats, "brand_white")); col.objects.link(brand)
    return pellets, brand


def _animate_hero(shell: dict[str, Any], wad: dict[str, Any], pellets: list[Any]) -> None:
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    pin, pw = shell["firing_pin"], shell["powder_bed"]
    for f in SA.collect_adaptive_keyframes(tf, base_step=12, dense_windows=((118, 195),)):
        pin.location = (C.shot_pin_x(float(f)), 0.0, 0.0); pin.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(pin, interp="LINEAR", data_paths=("location",))
    for f in sorted({1, 190, 200, 212, 224, 238, 246, tf}):
        s = max(0.08, 1.0 - SA.smoothstep(194.0, 244.0, float(f)))
        pw.scale = (1.0, s, s); pw.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(pw, interp="LINEAR", data_paths=("scale",)); SA.keyframe_visibility(pw, [(1, 245)], total_frames=tf)

    wad_root, cushion, cup_base, petals = wad["wad_root"], wad["cushion"], wad["cup_base"], wad["petals"]
    prev_e: tuple[float, float, float] | None = None
    for f in SA.collect_adaptive_keyframes(tf, base_step=5, dense_windows=((196, 265), (508, 590), (698, 760))):
        ff = float(f)
        loc, rot = C.wad_tumble_pose(ff)
        prev_e = SA.unwrap_euler_xyz(rot, prev_e)
        wad_root.location, wad_root.rotation_euler = loc, prev_e
        wad_root.keyframe_insert("location", frame=f); wad_root.keyframe_insert("rotation_euler", frame=f)
        cs = C.wad_cushion_scale(ff)
        cushion.scale = (cs, 1.0, 1.0); cushion.keyframe_insert("scale", frame=f)
        cup_base.location = (C.WAD_SEAL_LEN + C.WAD_CUSHION_LEN * cs, 0.0, 0.0); cup_base.keyframe_insert("location", frame=f)
        peel = math.radians(C.petal_open_angle(ff))
        for p in petals:
            p.rotation_euler = (0.0, 0.0, peel); p.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(wad_root, interp="LINEAR", data_paths=lr)
    SA.set_fcurve_interp(cushion, interp="LINEAR", data_paths=("scale",))
    SA.set_fcurve_interp(cup_base, interp="LINEAR", data_paths=("location",))
    for p in petals:
        SA.set_fcurve_interp(p, interp="LINEAR", data_paths=("rotation_euler",))

    pel_kfs = SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=((198, 262), (508, 595)))
    for idx, pel in enumerate(pellets):
        for f in pel_kfs:
            ff = float(f); pel.location = C.pellet_pos(ff, idx); sp = max(0.0, ff - 515.0) * 0.055
            pel.rotation_euler = (sp * (1.0 + 0.15 * idx), sp * (0.6 - 0.12 * (idx % 3)), sp * 0.4)
            pel.keyframe_insert("location", frame=f); pel.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(pel, interp="LINEAR", data_paths=lr)


def build_hero_shotgun(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble aligned Blendkit SPAS-12 cutaway, crystal-sapphire barrel, 12ga shell, 4-petal wad & 9 pellets."""
    sg_root = _make_empty("Hero_Shotgun_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    bk = _load_and_align_spas12(col, mats, sg_root)
    barrel, clamps = _build_sapphire_barrel_and_clamps(col, mats, sg_root)
    shell = _build_shell_and_firing_pin(col, mats, sg_root)
    wad = _build_articulated_wad(col, mats, sg_root)
    pellets, brand = _build_pellets_and_brand(col, mats, sg_root)
    _animate_hero(shell, wad, pellets)
    return {
        "root": sg_root, "bk_root": bk["bk_root"], "parts": bk["parts"], "bbox": bk["bbox"],
        "sapphire_barrel": barrel, "barrel_clamps": clamps, "pellets": pellets, "engraving": brand, **shell, **wad,
    }
