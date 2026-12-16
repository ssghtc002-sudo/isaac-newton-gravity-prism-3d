"""hero_cannon_body.py — 1776 24-Pdr Cast-Bronze Naval Cannon, CNC Cutaway, Oak Carriage & Hemp Rope (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import studio_animation as SA

_BARREL_PROFILE: tuple[tuple[float, float], ...] = (
    (-0.220, 0.004), (-0.215, 0.030), (-0.200, 0.052), (-0.182, 0.056), (-0.164, 0.044),
    (-0.152, 0.034), (-0.140, 0.032), (-0.126, 0.036), (-0.105, 0.072), (-0.068, 0.118),
    (-0.035, 0.142), (-0.022, 0.156), (0.000, 0.158), (0.022, 0.156), (0.032, 0.146),
    (0.052, 0.145), (0.060, 0.145), (0.068, 0.145), (0.120, 0.144), (0.135, 0.151), (0.150, 0.151), (0.162, 0.143),
    (0.420, 0.142), (0.540, 0.141), (0.580, 0.147), (0.600, 0.147), (0.618, 0.139),
    (0.760, 0.138), (1.000, 0.135), (1.180, 0.133), (1.340, 0.130), (1.365, 0.138),
    (1.385, 0.138), (1.402, 0.127), (1.850, 0.116), (2.300, 0.105), (2.330, 0.113),
    (2.350, 0.113), (2.370, 0.104), (2.460, 0.104), (2.520, 0.118), (2.580, 0.135),
    (2.625, 0.130), (2.658, 0.114), (2.680, 0.108),
)


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
              loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()
    return obj


def _add_cone(bm: Any, loc: tuple[float, float, float], r1: float, r2: float, depth: float,
              segs: int = 20, axis: str = "Z") -> set[Any]:
    rot = Matrix.Rotation(math.pi * 0.5, 4, "X" if axis == "Y" else "Y") if axis in ("X", "Y") else Matrix.Identity(4)
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2,
                                depth=depth, matrix=Matrix.Translation(loc) @ rot)
    return set(res["verts"])


def _add_beveled_box(bm: Any, center: tuple[float, float, float], size: tuple[float, float, float], bevel: float = 0.008) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*size, 1.0)))
    verts = set(res["verts"])
    edges = [e for e in bm.edges if e.verts[0] in verts and e.verts[1] in verts]
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=edges, offset=min(bevel, min(size) * 0.22), segments=2, affect="EDGES")


def _add_trunnions(bm: Any, cut_stbd: bool) -> None:
    zc = C.BORE_Z - 0.018
    for sign in ((1.0,) if cut_stbd else (1.0, -1.0)):
        _add_cone(bm, (C.TRUNNION_X, sign * 0.2515, zc), 0.060, 0.058, 0.273, segs=36, axis="Y")
        _add_cone(bm, (C.TRUNNION_X, sign * 0.145, zc), 0.072, 0.068, 0.055, segs=36, axis="Y")


def _add_lathe(bm: Any, prof: list[tuple[float, float]], segs: int, phi0: float, phi1: float,
               r_in: float, closed: bool, cap0: bool = True, cap1: bool = True,
               vent_gap: tuple[float, float] | None = None) -> None:
    n_p, n_a = len(prof), (segs if closed else segs + 1)
    og, ig = [], []
    for x, ro in prof:
        phis = [(2.0 * math.pi * ia / segs) if closed else (phi0 + (phi1 - phi0) * (ia / float(segs))) for ia in range(n_a)]
        og.append([bm.verts.new((x, ro * math.cos(p), C.BORE_Z + ro * math.sin(p))) for p in phis])
        if r_in > 0.0:
            ig.append([bm.verts.new((x, r_in * math.cos(p), C.BORE_Z + r_in * math.sin(p))) for p in phis])

    def _f(vs: tuple[Any, ...], mi: int) -> None:
        try: bm.faces.new(vs).material_index = mi
        except ValueError: pass

    for ix in range(n_p - 1):
        for ia in range(segs):
            ia2 = (ia + 1) % segs if closed else (ia + 1)
            _f((og[ix][ia], og[ix + 1][ia], og[ix + 1][ia2], og[ix][ia2]), 0)
            if r_in > 0.0:
                _f((ig[ix][ia2], ig[ix + 1][ia2], ig[ix + 1][ia], ig[ix][ia]), 0)
        if not closed and r_in > 0.0:
            _f((og[ix][0], ig[ix][0], ig[ix + 1][0], og[ix + 1][0]), 1)
            if not (vent_gap and prof[ix][0] >= vent_gap[0] - 1e-4 and prof[ix + 1][0] <= vent_gap[1] + 1e-4):
                _f((ig[ix][-1], og[ix][-1], og[ix + 1][-1], ig[ix + 1][-1]), 1)
    if r_in > 0.0:
        mi = 1 if not closed else 0
        for ia in range(segs):
            ia2 = (ia + 1) % segs if closed else (ia + 1)
            if cap0: _f((ig[0][ia], og[0][ia], og[0][ia2], ig[0][ia2]), mi)
            if cap1: _f((og[-1][ia], ig[-1][ia], ig[-1][ia2], og[-1][ia2]), mi)
    else:
        if cap0: bm.faces.new(og[0][::-1]).material_index = 0
        if cap1: bm.faces.new(og[-1]).material_index = 0


def _add_arc_cap(bm: Any, x: float, r_in: float, r_out: float, phi0: float, phi1: float, segs: int, mi: int = 1) -> None:
    """Cap ONLY an exposed cutaway transition arc (zero internal bulkhead walls)."""
    phis = [phi0 + (phi1 - phi0) * (i / float(segs)) for i in range(segs + 1)]
    ov = [bm.verts.new((x, r_out * math.cos(p), C.BORE_Z + r_out * math.sin(p))) for p in phis]
    iv = [bm.verts.new((x, r_in * math.cos(p), C.BORE_Z + r_in * math.sin(p))) for p in phis]
    for i in range(segs):
        try: bm.faces.new((iv[i], ov[i], ov[i + 1], iv[i + 1])).material_index = mi
        except ValueError: pass


def _add_half_tube(bm: Any, cx: float, z0: float, z1: float, r_in: float, r_out: float, segs: int = 20) -> None:
    """Open recessed semicircular dark-iron channel (`phi in [-90,+90]` into +Y, 100% open to -Y camera)."""
    ths = [-math.pi * 0.5 + math.pi * (i / float(segs)) for i in range(segs + 1)]
    o0, i0 = [bm.verts.new((cx + r_out * math.sin(t), r_out * math.cos(t), z0)) for t in ths], [bm.verts.new((cx + r_in * math.sin(t), r_in * math.cos(t), z0)) for t in ths]
    o1, i1 = [bm.verts.new((cx + r_out * math.sin(t), r_out * math.cos(t), z1)) for t in ths], [bm.verts.new((cx + r_in * math.sin(t), r_in * math.cos(t), z1)) for t in ths]
    for i in range(segs):
        for quad in ((o0[i], o1[i], o1[i + 1], o0[i + 1]), (i0[i + 1], i1[i + 1], i1[i], i0[i]),
                     (i1[i], o1[i], o1[i + 1], i1[i + 1]), (o0[i], i0[i], i0[i + 1], o0[i + 1])):
            bm.faces.new(quad)
    bm.faces.new((o0[0], i0[0], i1[0], o1[0]))
    bm.faces.new((i0[-1], o0[-1], o1[-1], i1[-1]))


def _build_barrels(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Build 64-seg CNC cutaway barrel (f=1..1002) and 100% sealed exterior barrel (f=1003..1560)."""
    m_br, m_cut, m_iron = mats["bronze_cannon"], mats["bronze_cut"], mats["iron_ball"]
    rear_p = [p for p in _BARREL_PROFILE if p[0] <= 0.0001]
    breech_p = [p for p in _BARREL_PROFILE if 0.0 <= p[0] <= 0.5401]
    chase_p = [p for p in _BARREL_PROFILE if 0.540 <= p[0] <= 2.5201]
    muzzle_p, full_p = [p for p in _BARREL_PROFILE if p[0] >= 2.5199], [p for p in _BARREL_PROFILE if p[0] >= 0.0]

    bm_cut = bmesh.new()
    _add_lathe(bm_cut, rear_p, 64, 0.0, 2.0 * math.pi, 0.0, closed=True)
    _add_lathe(bm_cut, breech_p, 44, -math.pi * 0.5, math.pi * 0.5, C.BORE_R_M, closed=False, cap0=False, cap1=False, vent_gap=(0.052, 0.068))
    _add_lathe(bm_cut, chase_p, 56, -math.pi * 0.5, math.radians(158.0), C.BORE_R_M, closed=False, cap0=False, cap1=False)
    _add_lathe(bm_cut, muzzle_p, 64, 0.0, 2.0 * math.pi, C.BORE_R_M, closed=True, cap0=False, cap1=True)
    _add_arc_cap(bm_cut, 0.540, C.BORE_R_M, 0.141, math.pi * 0.5, math.radians(158.0), 16, mi=1)
    _add_arc_cap(bm_cut, 2.520, C.BORE_R_M, 0.118, math.radians(158.0), math.radians(270.0), 22, mi=1)
    _add_trunnions(bm_cut, cut_stbd=True)
    bmesh.ops.remove_doubles(bm_cut, verts=bm_cut.verts, dist=0.0002)
    bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces)
    cut_obj = _mesh_obj("Cannon_Barrel_Cutaway", bm_cut, col, [m_br, m_cut], parent=root)
    bev = cut_obj.modifiers.new("CNC_Cutaway_Bevel", type="BEVEL")
    bev.width, bev.segments, bev.limit_method, bev.angle_limit, bev.use_clamp_overlap = 0.0025, 2, "ANGLE", math.radians(52.0), True
    es = cut_obj.modifiers.new("Sharp_Cut_Normals", type="EDGE_SPLIT")
    es.use_edge_angle, es.split_angle = True, math.radians(35.0)

    bm_vent = bmesh.new()
    _add_half_tube(bm_vent, C.TOUCHHOLE_X, C.BORE_Z + C.BORE_R_M, C.TOUCHHOLE_TOP_Z, 0.0072, 0.0096, segs=20)
    _add_half_tube(bm_vent, C.TOUCHHOLE_X, C.TOUCHHOLE_TOP_Z, C.TOUCHHOLE_TOP_Z + 0.007, 0.0072, 0.0185, segs=24)
    bmesh.ops.recalc_face_normals(bm_vent, faces=bm_vent.faces)
    vent_liner = _mesh_obj("Cannon_Touchhole_VentChannel", bm_vent, col, [mats.get("vent_soot_iron") or m_iron], parent=root)
    es_v = vent_liner.modifiers.new("Vent_EdgeSplit", type="EDGE_SPLIT")
    es_v.use_edge_angle, es_v.split_angle = True, math.radians(38.0)

    bm_seal = bmesh.new()
    _add_lathe(bm_seal, rear_p, 64, 0.0, 2.0 * math.pi, 0.0, closed=True)
    _add_lathe(bm_seal, full_p, 64, 0.0, 2.0 * math.pi, C.BORE_R_M, closed=True, cap0=False)
    _add_trunnions(bm_seal, cut_stbd=False)
    bmesh.ops.recalc_face_normals(bm_seal, faces=bm_seal.faces)
    seal_obj = _mesh_obj("Cannon_Barrel_Sealed", bm_seal, col, [m_br, m_cut], parent=root)

    # V2 Transparent/Fresnel X-Ray Glass-Bronze Barrel active f=995..1042 (trunnions & lugs hidden cleanly during X-ray, return solid f=1043!)
    bm_xray = bmesh.new()
    _add_lathe(bm_xray, rear_p, 64, 0.0, 2.0 * math.pi, 0.0, closed=True)
    _add_lathe(bm_xray, full_p, 64, 0.0, 2.0 * math.pi, C.BORE_R_M, closed=True, cap0=False)
    bmesh.ops.recalc_face_normals(bm_xray, faces=bm_xray.faces)
    xray_obj = _mesh_obj("Cannon_Barrel_XRay", bm_xray, col, [mats.get("bronze_xray") or m_br], parent=root)
    xray_obj.visible_shadow = False

    SA.keyframe_visibility(cut_obj, [(1, C.XRAY_START_F - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(vent_liner, [(1, C.XRAY_START_F - 1)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(xray_obj, [(C.XRAY_START_F, C.XRAY_END_F)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(seal_obj, [(C.XRAY_END_F + 1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"cutaway": cut_obj, "xray": xray_obj, "sealed": seal_obj, "vent_liner": vent_liner}


def _build_brand_crest(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Dark patinated bronze plaque + crisp satin-brass 'GOYAL S MO • 1776' cast relief at phi=138deg."""
    from pathlib import Path
    bx, phi, r_pad = C.BRAND_POS[0], math.radians(138.0), 0.134
    bm_pad = bmesh.new()
    _add_beveled_box(bm_pad, (0.0, 0.0, 0.0), (0.435, 0.022, 0.062), bevel=0.004)
    bmesh.ops.recalc_face_normals(bm_pad, faces=bm_pad.faces)
    pad = _mesh_obj("Cannon_Brand_Plaque", bm_pad, col, [mats.get("brand_plaque") or mats["bronze_cannon"]], parent=root,
                    loc=(bx, r_pad * math.cos(phi), C.BORE_Z + r_pad * math.sin(phi)), smooth=False)
    pad.rotation_euler = Euler((math.radians(-42.0), 0.0, 0.0), "XYZ")

    fdata = bpy.data.curves.new("Cannon_Brand_Font", "FONT")
    fp = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    if fp.is_file():
        fdata.font = bpy.data.fonts.load(str(fp), check_existing=True)
    fdata.body, fdata.size, fdata.extrude = C.BRAND_MARK, 0.034, 0.0052
    fdata.bevel_depth, fdata.bevel_resolution = 0.0010, 2
    fdata.align_x, fdata.align_y, fdata.space_character = "CENTER", "CENTER", 1.04
    fobj = bpy.data.objects.new("Cannon_Brand_Tmp", fdata)
    col.objects.link(fobj)
    bpy.context.view_layer.update()
    tmp_me = bpy.data.meshes.new_from_object(fobj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new()
    bm.from_mesh(tmp_me)
    bpy.data.meshes.remove(tmp_me)
    bpy.data.objects.remove(fobj, do_unlink=True)
    bpy.data.curves.remove(fdata)
    for v in bm.verts:
        v.co = Vector((float(v.co.x), -0.0128 - float(v.co.z), float(v.co.y)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    relief = _mesh_obj("Cannon_Brand_Relief", bm, col, [mats["stencil_brand"]], parent=pad, smooth=False)
    vis_spans = [(1, C.XRAY_START_F - 1), (C.XRAY_END_F + 1, C.TOTAL_FRAMES)]
    SA.keyframe_visibility(pad, vis_spans, total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(relief, vis_spans, total_frames=C.TOTAL_FRAMES)
    return relief


def _uv_oak_horizontal_x(bm: Any, uv_scale: float = 0.72) -> None:
    """Assign 90deg-rotated horizontal-X plank UVs (`V` along X so `brown_planks_03` seams run strictly horizontal)."""
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for lp in f.loops:
            c = lp.vert.co
            u, v = (c.z, c.y) if ax >= ay and ax >= az else ((c.z, c.x) if ay >= az else (c.y, c.x))
            lp[uv_l].uv = (u * uv_scale, v * uv_scale)


def _add_cheek_ringbolt(bm: Any, loc: tuple[float, float, float], sign: float) -> None:
    """Forged iron breeching ringbolt (backplate + torus ring) mounted on outer carriage cheek."""
    x0, y0, z0 = loc
    _add_cone(bm, (x0, y0 - sign * 0.018, z0), 0.044, 0.040, 0.022, segs=18, axis="Y")
    segs, nr, r_maj, r_min = 20, 10, 0.050, 0.012
    loops = [
        [bm.verts.new((x0 + (r_maj + r_min * math.cos(2.0 * math.pi * j / nr)) * math.cos(2.0 * math.pi * i / segs),
                       y0 + sign * 0.018 + r_min * math.sin(2.0 * math.pi * j / nr),
                       z0 + (r_maj + r_min * math.cos(2.0 * math.pi * j / nr)) * math.sin(2.0 * math.pi * i / segs))) for j in range(nr)]
        for i in range(segs)
    ]
    for i in range(segs):
        a, b = loops[i], loops[(i + 1) % segs]
        for j in range(nr):
            bm.faces.new((a[j], b[j], b[(j + 1) % nr], a[(j + 1) % nr]))


def _add_bolt_with_washer(bm: Any, loc: tuple[float, float, float], sign: float) -> None:
    x0, y0, z0 = loc
    _add_cone(bm, (x0, y0, z0), 0.024, 0.024, 0.008, segs=14, axis="Y")
    _add_cone(bm, (x0, y0 + sign * 0.010, z0), 0.014, 0.012, 0.016, segs=6, axis="Y")


def _build_oak_carriage_and_wheels(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """4-step chamfered tarred-oak gun carriage (horiz-X UVs), iron side-straps, cheek ringbolts & hidden cutaway cap-square."""
    m_oak, m_iron = mats["oak_carriage"], mats["iron_ball"]
    bm_oak, bm_iron, bm_cap_near = bmesh.new(), bmesh.new(), bmesh.new()
    steps = ((1.310, 0.540, 0.240, 0.932), (0.770, 0.540, 0.240, 0.765),
             (0.270, 0.460, 0.240, 0.635), (-0.120, 0.320, 0.240, 0.495))
    for sign in (-1.0, 1.0):
        yc = sign * C.CARRIAGE_HALF_W
        # Two-strake horizontal cheek timber with 4mm chamfered seam + stepped upper brackets
        _add_beveled_box(bm_oak, (0.650, yc, 0.365), (1.860, 0.114, 0.246), bevel=0.009)
        for xc, lx, z0, z1 in steps:
            if z1 > 0.498:
                _add_beveled_box(bm_oak, (xc, yc, 0.5 * (0.492 + z1)), (lx, 0.110, z1 - 0.492), bevel=0.010)
        # Chamfered bracket step gussets & angled rear trail bevel
        for gx, gz, gw, gh in ((1.04, 0.83, 0.09, 0.14), (0.50, 0.69, 0.09, 0.11), (0.04, 0.56, 0.09, 0.11)):
            res_g = bmesh.ops.create_cube(bm_oak, size=1.0, matrix=Matrix.Translation((gx, yc, gz)) @ Matrix.Diagonal((gw, 0.104, gh, 1.0)))
            for v in res_g["verts"]:
                if v.co.x < gx and v.co.z > gz:
                    v.co.z -= gh * 0.78
        # Separate near-side (-Y) cap-square & lock-pins so cutaway (f=1..1002) is 100% unobstructed
        cap_bm = bm_cap_near if sign < 0.0 else bm_iron
        _add_beveled_box(cap_bm, (C.TRUNNION_X, yc, C.BORE_Z + 0.046), (0.205, 0.098, 0.022), bevel=0.003)
        for bx_off in (-0.082, 0.082):
            _add_cone(cap_bm, (C.TRUNNION_X + bx_off, yc, C.BORE_Z - 0.04), 0.012, 0.012, 0.22, segs=16, axis="Z")
        # Forged dark-iron side reinforcement straps, breeching ringbolt & recessed bolt washers
        for sx, sz0, sz1 in ((1.38, 0.25, 0.92), (0.76, 0.25, 0.75), (0.24, 0.25, 0.62)):
            _add_beveled_box(bm_iron, (sx, yc + sign * 0.059, 0.5 * (sz0 + sz1)), (0.042, 0.012, sz1 - sz0), bevel=0.002)
        _add_beveled_box(bm_iron, (0.64, yc + sign * 0.059, 0.36), (1.76, 0.011, 0.036), bevel=0.002)
        _add_cheek_ringbolt(bm_iron, (-0.08, sign * 0.425, 0.56), sign)
        for bx, bz in ((-0.16, 0.36), (0.24, 0.36), (0.24, 0.56), (0.76, 0.36), (0.76, 0.68), (1.38, 0.36), (1.38, 0.80)):
            _add_bolt_with_washer(bm_iron, (bx, yc + sign * 0.062, bz), sign)

    _add_beveled_box(bm_oak, (1.34, 0.0, 0.56), (0.28, 0.58, 0.34), bevel=0.009)
    _add_beveled_box(bm_oak, (0.26, 0.0, 0.56), (0.90, 0.58, 0.16), bevel=0.008)
    _add_beveled_box(bm_oak, (0.22, 0.0, 0.665), (0.58, 0.36, 0.09), bevel=0.006)
    for ax_x in (C.AXLE_FRONT_X, C.AXLE_REAR_X):
        _add_beveled_box(bm_oak, (ax_x, 0.0, C.WHEEL_R_M), (0.20, 0.78, 0.17), bevel=0.008)
        _add_cone(bm_oak, (ax_x, 0.0, C.WHEEL_R_M), 0.062, 0.060, 1.08, segs=28, axis="Y")
        for sign in (-1.0, 1.0):
            _add_cone(bm_iron, (ax_x, sign * 0.515, C.WHEEL_R_M), 0.012, 0.010, 0.14, segs=12, axis="Z")
    res_q = bmesh.ops.create_cube(bm_oak, size=1.0, matrix=Matrix.Translation((0.20, 0.0, 0.761)) @ Matrix.Diagonal((0.34, 0.24, 0.122, 1.0)))
    for v in res_q["verts"]:
        if v.co.x > 0.20 and v.co.z > 0.761:
            v.co.z -= 0.008
    _add_cone(bm_iron, (-0.01, 0.0, 0.762), 0.014, 0.018, 0.12, segs=16, axis="X")

    _uv_oak_horizontal_x(bm_oak, uv_scale=0.72)
    bmesh.ops.recalc_face_normals(bm_oak, faces=bm_oak.faces)
    bmesh.ops.recalc_face_normals(bm_iron, faces=bm_iron.faces)
    bmesh.ops.recalc_face_normals(bm_cap_near, faces=bm_cap_near.faces)
    carriage = _mesh_obj("Cannon_Oak_Carriage", bm_oak, col, [m_oak], parent=root, smooth=False)
    hardware = _mesh_obj("Cannon_Carriage_Ironwork", bm_iron, col, [m_iron], parent=root)
    cap_near = _mesh_obj("Cannon_CapSquare_NearSide", bm_cap_near, col, [m_iron], parent=root)
    SA.keyframe_visibility(cap_near, [(C.XRAY_END_F + 1, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    wheels: list[Any] = []
    for wname, wx, wy in (("Cannon_Wheel_FR", C.AXLE_FRONT_X, -0.435), ("Cannon_Wheel_FL", C.AXLE_FRONT_X, 0.435),
                          ("Cannon_Wheel_RR", C.AXLE_REAR_X, -0.435), ("Cannon_Wheel_RL", C.AXLE_REAR_X, 0.435)):
        bm_w = bmesh.new()
        _add_cone(bm_w, (0.0, 0.0, 0.0), C.WHEEL_R_M, C.WHEEL_R_M, 0.108, segs=48, axis="Y")
        iron_v = _add_cone(bm_w, (0.0, 0.0, 0.0), 0.082, 0.078, 0.126, segs=28, axis="Y")
        for ang in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi):
            iron_v |= _add_cone(bm_w, (0.135 * math.cos(ang), 0.0, 0.135 * math.sin(ang)), 0.015, 0.015, 0.118, segs=10, axis="Y")
        for f in bm_w.faces:
            if all(v in iron_v for v in f.verts):
                f.material_index = 1
        _uv_oak_horizontal_x(bm_w, uv_scale=1.15)
        bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
        wheels.append(_mesh_obj(wname, bm_w, col, [m_oak, m_iron], parent=root, loc=(wx, wy, C.WHEEL_R_M)))
    return {"carriage": carriage, "hardware": hardware, "cap_near": cap_near, "wheels": wheels}


def build_hero_cannon_body(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble recoiling 24-pdr bronze cannon (cutaway+sealed), relief brand, oak carriage, wheels & UV rope."""
    import hero_cannon_rope as ROPE

    root, env_root = local_roots.get("hero"), local_roots.get("env")
    barrels = _build_barrels(col, mats, root)
    brand = _build_brand_crest(col, mats, root)
    carr = _build_oak_carriage_and_wheels(col, mats, root)
    rope = ROPE.build_breeching_rope(col, mats, env_root)

    kfs = sorted(set(range(1000, C.TOTAL_FRAMES + 1, 4)) | set(range(1468, 1530, 2)) | {1, 1002, 1003, 1266, 1288, 1478, 1512, C.TOTAL_FRAMES})
    for f in kfs:
        root.location = (C.carriage_recoil_x(float(f)), 0.0, 0.0)
        root.keyframe_insert("location", frame=f)
        wy = C.carriage_wheel_rot_y(float(f))
        for w in carr["wheels"]:
            w.rotation_euler = Euler((0.0, wy, 0.0), "XYZ")
            w.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp([root, *carr["wheels"]], interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"root": root, "barrels": barrels, "brand": brand, "rope": rope, **carr}
