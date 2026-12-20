"""hero_cardoor.py — Crimson Closed Sedan Door, Organic Curled Metallic Petals, Slim Seals & Contoured Armrest (<= 295 lines)."""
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
import hero_cardoor_interior as HCI  # noqa: E402
import hero_vfx_sparks as HVS  # noqa: E402
import studio_animation as SA  # noqa: E402


def _inner_curve_dx(z: float) -> float:
    u = C.clamp((z - C.DOOR_Z_BOT) / max(1e-5, C.DOOR_Z_BELT - C.DOOR_Z_BOT), 0.0, 1.0)
    return 0.006 * math.sin(math.pi * u)


def _build_curved_door_sheet(
    name: str, x_base: float, y0: float, y1: float, thick_x: float, is_outer: bool,
    hole_y: float | None, hole_z: float | None, hole_r: float,
    mat_face: Any, mat_cut: Any, col: Any, parent: Any, ny: int = 38, nz: int = 36,
    mat_back: Any | None = None,
) -> Any:
    """Build smooth curved automotive sheet metal with circular-projected aperture & crisp sharp perimeter edges."""
    bm, verts = bmesh.new(), []
    for iz in range(nz + 1):
        z = C.DOOR_Z_BOT + (C.DOOR_Z_BELT - C.DOOR_Z_BOT) * (iz / nz)
        row = []
        for iy in range(ny + 1):
            y = y0 + (y1 - y0) * (iy / ny)
            yv, zv = y, z
            if hole_y is not None and hole_z is not None:
                dy, dz = yv - hole_y, zv - hole_z
                d = math.hypot(dy, dz)
                if 0.002 < d < hole_r * 1.15:
                    s = hole_r / max(1e-5, d)
                    yv, zv = max(y0, hole_y + dy * s), hole_z + dz * s
            dx = HCE.skin_curve_dx(zv) if is_outer else _inner_curve_dx(zv)
            row.append(bm.verts.new((x_base + dx, yv, zv)))
        verts.append(row)
    for iz in range(nz):
        for iy in range(ny):
            v00, v10, v11, v01 = verts[iz][iy], verts[iz][iy + 1], verts[iz + 1][iy + 1], verts[iz + 1][iy]
            if hole_y is not None and hole_z is not None:
                cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
                cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)
                if math.hypot(cy - hole_y, cz - hole_z) < hole_r * 0.96:
                    continue
            f = bm.faces.new((v00, v10, v11, v01))
            f.smooth, f.material_index = True, 0
    mat_tuple = (mat_face, mat_cut, mat_back) if mat_back is not None else (mat_face, mat_cut)
    obj = HCE.finish_bm(name, bm, mat_tuple, col, parent)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness, sol.offset, sol.material_offset_rim = abs(thick_x), (1.0 if thick_x > 0 else -1.0), 1
    if mat_back is not None:
        sol.material_offset = 2
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.0005, 2
    HCE.apply_crisp_normals(obj, 30.0)
    return obj


def _build_seamless_closed_door(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """100% single-piece seamless closed door (`f = 1..164`) with crimson paint, stamped jamb & slim rubber seals."""
    objs: list[Any] = []
    outer = _build_curved_door_sheet(
        "Hero_Door_Closed_Seamless", C.DOOR_X_OUTER, -0.34, C.DOOR_Y1, 0.0024, True,
        None, None, 0.0, mats["door_paint_outer"], mats["cnc_cut_edge"], col, parent, ny=52, nz=40,
    )
    outer.shape_key_add(name="Basis", from_mix=False)
    sk_dent = outer.shape_key_add(name="ImpactDent", from_mix=False)
    for idx, v in enumerate(outer.data.vertices):
        dent = 0.013 * math.exp(-((math.hypot(v.co.y, v.co.z - C.DOOR_HIT_Z) / 0.032) ** 2))
        sk_dent.data[idx].co = Vector((v.co.x + dent, v.co.y, v.co.z))
    for fi in range(1, 172, 2):
        sk_dent.value = float(C.door_outer_dent(float(fi)))
        sk_dent.keyframe_insert("value", frame=fi)
    objs.append(outer)

    bm_sc = bmesh.new()
    x_hit = C.DOOR_X_OUTER + HCE.skin_curve_dx(C.DOOR_HIT_Z) + 0.008
    rc = bmesh.ops.create_cone(bm_sc, cap_ends=True, cap_tris=False, segments=28, radius1=0.017, radius2=0.010, depth=0.006)
    bmesh.ops.rotate(bm_sc, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=rc["verts"])
    bmesh.ops.translate(bm_sc, vec=(x_hit, 0.0, C.DOOR_HIT_Z), verts=rc["verts"])
    for f in bm_sc.faces:
        f.smooth = True
    crater = HCE.finish_bm("Hero_Door_Closed_Impact_Ring", bm_sc, (mats["door_scorch"],), col, parent)
    for fi in (1, C.EV["door_outer_hit"] - 1, C.EV["door_outer_hit"], C.EV["cutaway_start"] - 1, C.EV["cutaway_start"]):
        HCE.kf_vis(crater, C.EV["door_outer_hit"] <= fi < C.EV["cutaway_start"], fi)
    SA.set_fcurve_interp(crater, "CONSTANT", data_paths=("hide_render", "hide_viewport"))

    bm_c = bmesh.new()
    HCE.add_box_m(bm_c, (0.068, -0.336, 0.850), (0.160, 0.018, 0.625), 0)
    HCE.add_box_m(bm_c, (0.068, -0.170, C.DOOR_Z_BOT + 0.005), (0.160, 0.345, 0.014), 0)
    HCE.add_box_m(bm_c, (0.155, -0.165, 0.850), (0.016, 0.335, 0.600), 2)
    HCE.add_door_jamb_hardware(bm_c, mat_paint=0, mat_rubber=1, mat_steel=3)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0020, segments=2, affect="EDGES")
    HCE.add_single_span_apillar(bm_c, mat_paint=0, mat_rubber=1)
    objs.append(
        HCE.finish_bm(
            "Hero_Door_Closed_Structure", bm_c,
            (mats["door_paint_outer"], mats["door_rubber"], mats["door_upholstery"], mats["test_rig_steel"]),
            col, parent, crisp_deg=30.0,
        )
    )
    objs.append(_build_epdm_beltline_seals("Hero_Door_Beltline_Closed", -0.34, C.DOOR_Y1, mats["door_epdm_seal"], col, parent))
    objs.extend(HCE.build_contoured_side_mirror(col, mats, parent))

    for fi in (1, C.EV["cutaway_start"] - 1, C.EV["cutaway_start"], C.TOTAL_FRAMES):
        for o in objs:
            HCE.kf_vis(o, fi < C.EV["cutaway_start"], fi)
    SA.set_fcurve_interp(tuple(objs), "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    return objs


def _build_epdm_beltline_seals(name: str, y0: float, y1: float, mat_epdm: Any, col: Any, parent: Any) -> Any:
    """Dedicated single-material solid matte-black EPDM window beltline wiper seals (ZERO coral-pink hollow tubes!)."""
    bm = bmesh.new()
    ym, yl = 0.5 * (y0 + y1), (y1 - y0)
    for sx, lip_dir in ((0.007, 1.0), (0.137, -1.0)):
        # Low-profile solid EPDM mounting trim + angled flexible wiper lip kissing the tempered glass
        HCE.add_box_m(bm, (sx, ym, C.DOOR_Z_BELT + 0.003), (0.0075, yl, 0.0095), 0)
        HCE.add_box_m(bm, (sx + lip_dir * 0.0055, ym, C.DOOR_Z_BELT + 0.006), (0.0055, yl, 0.0040), 0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0010, segments=2, affect="EDGES")
    for f in bm.faces:
        f.material_index, f.smooth = 0, True
    return HCE.finish_bm(name, bm, (mat_epdm,), col, parent, crisp_deg=35.0)


def _build_jagged_forward_petals(
    name: str, center: tuple[float, float, float], n_petals: int,
    mat_cavity_face: Any, mat_rim: Any, mat_back_face: Any, mat_scorch: Any | None,
    col: Any, parent: Any, peel_fn: Any, seed: int,
    thickness: float = 0.0012, len_range: tuple[float, float] = (0.012, 0.027), r_hole: float = 0.0145,
) -> list[Any]:
    """Organic 8-seg rolled torn metallic/vinyl petals (`1.2mm` Solidify, explicit `+X` cavity-facing normals!)."""
    rng, petals = random.Random(seed), []
    if mat_scorch is not None:
        bm_sr = bmesh.new()
        for k in range(16):
            a0, a1 = math.radians(-86.0 + k * (172.0 / 16)), math.radians(-86.0 + (k + 1) * (172.0 / 16))
            v0 = bm_sr.verts.new((0.0006, math.cos(a0) * r_hole, math.sin(a0) * r_hole))
            v1 = bm_sr.verts.new((0.0006, math.cos(a1) * r_hole, math.sin(a1) * r_hole))
            v2 = bm_sr.verts.new((0.0006, math.cos(a1) * (r_hole + 0.008), math.sin(a1) * (r_hole + 0.008)))
            v3 = bm_sr.verts.new((0.0006, math.cos(a0) * (r_hole + 0.008), math.sin(a0) * (r_hole + 0.008)))
            bm_sr.faces.new((v0, v1, v2, v3)).smooth = True
        scorch_ring = HCE.finish_bm(f"{name}_ScorchRing", bm_sr, (mat_scorch,), col, parent, center)
        for fi in range(1, C.TOTAL_FRAMES + 1, 3):
            HCE.kf_vis(scorch_ring, float(peel_fn(float(fi))) > 0.01, fi)
        SA.set_fcurve_interp(scorch_ring, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
        petals.append(scorch_ring)

    for idx in range(n_petals):
        ang = math.radians(-78.0 + idx * (156.0 / max(1, n_petals - 1))) + rng.uniform(-0.14, 0.14)
        plen = rng.uniform(len_range[0], len_range[1]) * (0.64 if idx % 3 == 0 else (1.10 if idx % 2 == 1 else 0.88))
        w0 = rng.uniform(0.0030, 0.0056)
        twist, curl = rng.uniform(-0.36, 0.36), rng.uniform(0.58, 1.12)
        crinkle = rng.uniform(-0.0018, 0.0018)
        bm, rings_b, rings_p, n_steps = bmesh.new(), [], [], 8
        for st in range(n_steps + 1):
            s = st / float(n_steps)
            jag = 1.0 + rng.uniform(-0.22, 0.22) * (1.0 - 0.35 * s)
            w = max(0.00045, w0 * ((1.0 - 0.84 * (s ** 0.86)) * jag))
            arc_th = curl * (s ** 1.32)
            x_ctr = plen * (s * math.cos(arc_th * 0.62))
            z_ctr = plen * (0.24 * s + 0.52 * (s ** 1.65) * curl)
            row_b, row_p = [], []
            for lat in (-1.0, 0.0, 1.0):
                y_l = lat * w
                cup = 0.0018 * (lat * lat) * s + crinkle * math.sin(math.pi * s) * lat
                x_p = x_ctr + cup
                z_p = z_ctr + y_l * twist * s
                row_b.append(bm.verts.new((0.0, y_l, +plen * 0.08 * s)))
                row_p.append((x_p, y_l * (1.0 + 0.14 * s) + 0.0018 * twist * s * s, z_p))
            rings_b.append(row_b)
            rings_p.append(row_p)
        for st in range(n_steps):
            for c_i in range(2):
                f = bm.faces.new((rings_b[st][c_i], rings_b[st][c_i + 1], rings_b[st + 1][c_i + 1], rings_b[st + 1][c_i]))
                f.smooth, f.material_index = True, 0
        # Enforce deterministic +X (cavity-facing) normal on every face WITHOUT random recalc_face_normals flips!
        bm.normal_update()
        for f in bm.faces:
            if f.normal.x < 0.0:
                f.normal_flip()
        mesh = bpy.data.meshes.new(f"{name}_{idx}")
        for m_item in (mat_cavity_face, mat_rim, mat_back_face):
            mesh.materials.append(m_item)
        bm.to_mesh(mesh)
        bm.free()
        p_loc = (center[0], max(0.002, center[1] + math.cos(ang) * r_hole), center[2] + math.sin(ang) * r_hole)
        obj = bpy.data.objects.new(f"{name}_{idx}", mesh)
        obj.location, obj.parent = p_loc, parent
        obj.rotation_euler = Matrix.Rotation(ang - 0.5 * math.pi, 4, "X").to_euler("XYZ")
        col.objects.link(obj)
        sol = obj.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness, sol.offset = thickness, -1.0
        sol.material_offset_rim, sol.material_offset = 1, 2
        HCE.apply_crisp_normals(obj, 36.0)
        obj.shape_key_add(name="Basis", from_mix=False)
        sk = obj.shape_key_add(name="PeeledForward", from_mix=False)
        for v_i, pt in enumerate([pt for row in rings_p for pt in row]):
            sk.data[v_i].co = Vector(pt)
        for fi in range(1, C.TOTAL_FRAMES + 1, 3):
            p = float(peel_fn(float(fi)))
            HCE.kf_vis(obj, p > 0.005, fi)
            sk.value = p
            sk.keyframe_insert("value", frame=fi)
        SA.set_fcurve_interp(obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
        petals.append(obj)
    return petals


def _build_contoured_armrest(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Sculpt contoured automotive interior armrest bolster & rounded lower map-pocket trim (ZERO raw cubes!)."""
    bm = bmesh.new()
    prof_arm = ((-0.004, -0.022), (0.032, -0.018), (0.042, -0.005), (0.042, 0.012), (0.030, 0.022), (-0.004, 0.022))
    ys_arm = (0.20, 0.25, 0.36, 0.48, 0.58, 0.62)
    rings = []
    for k, yv in enumerate(ys_arm):
        sc = 0.68 if k in (0, len(ys_arm) - 1) else (1.05 if k in (2, 3) else 0.94)
        rings.append([bm.verts.new((0.156 + px * sc, yv, 0.822 + pz * sc)) for px, pz in prof_arm])
    m = len(prof_arm)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for s in range(m):
            sn = (s + 1) % m
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = 0, True
    for cap in (rings[0], list(reversed(rings[-1]))):
        bm.faces.new(cap).material_index = 0
    HCE.add_box_m(bm, (0.178, 0.31, 0.842), (0.022, 0.095, 0.006), 1)
    HCE.add_box_m(bm, (0.167, 0.43, 0.650), (0.024, 0.40, 0.078), 0)
    HCE.add_box_m(bm, (0.175, 0.43, 0.692), (0.014, 0.39, 0.014), 1, math.radians(-12.0))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0055, segments=3, affect="EDGES")
    return HCE.finish_bm("Hero_Door_Interior_Armrest", bm, (mats["door_upholstery"], mats["door_rubber"]), col, parent, crisp_deg=38.0)


def _build_exit_upholstery_dust(col: Any, mat: Any, parent: Any, origin: tuple[float, float, float]) -> Any:
    """Low-alpha (`0.08`) upholstery dust shifted slightly behind bullet nose so copper bullet stays razor-crisp."""
    bm = bmesh.new()
    HVS.add_fire_lobe(bm, (0.014, 0.004, 0.004), (0.032, 0.022, 0.022), 1.1, 0, 0.20)
    HVS.add_fire_lobe(bm, (0.034, -0.006, -0.005), (0.028, 0.020, 0.019), 2.7, 0, 0.14)
    dust = HVS.finish_bm("VFX_Door_Exit_Upholstery_Dust", bm, (mat,), col, parent, origin, no_shadow=True)
    f0, f1 = C.DOOR_INNER_PIERCE_FRAME + 12, 755
    for fi in (1, f0 - 1, f0, 670, 695, 725, f1, f1 + 2, C.TOTAL_FRAMES):
        vis = f0 <= fi <= f1
        HCE.kf_vis(dust, vis, fi)
        if vis:
            u = C.clamp((fi - f0) / float(max(1, f1 - f0)), 0.0, 1.0)
            dust.location = (origin[0] + 0.030 * u, origin[1] + 0.004 * u, origin[2] + 0.008 * u)
            sc = 0.38 + 0.68 * u
            dust.scale = (sc, sc, sc)
            dust.keyframe_insert("location", frame=fi)
            dust.keyframe_insert("scale", frame=fi)
    SA.set_fcurve_interp(dust, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    return dust


def build_hero_cardoor(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Station 1 Crimson Door (f<165), Crisp Cutaway, Raw Metallic Petals, EPDM Seals & Dust."""
    d_root = roots["door"]
    closed_objs = _build_seamless_closed_door(col, mats, d_root)
    cap_objs = HCE.build_retracting_cutaway_cap(col, mats, d_root, _build_curved_door_sheet)

    outer_cut = _build_curved_door_sheet(
        "Hero_Door_Outer_Skin", C.DOOR_X_OUTER, C.DOOR_Y0, C.DOOR_Y1, 0.0020, True,
        0.004, C.DOOR_HIT_Z, 0.0145, mats["door_paint_outer"], mats["cnc_cut_edge"], col, d_root,
        mat_back=mats["door_primer_dark"],
    )
    belt_cut = _build_epdm_beltline_seals("Hero_Door_Beltline_Seals", C.DOOR_Y0, C.DOOR_Y1, mats["door_epdm_seal"], col, d_root)
    for fi in (1, C.EV["cutaway_start"] - 1, C.EV["cutaway_start"], C.TOTAL_FRAMES):
        HCE.kf_vis(outer_cut, fi >= C.EV["cutaway_start"], fi)
        HCE.kf_vis(belt_cut, fi >= C.EV["cutaway_start"], fi)
    SA.set_fcurve_interp((outer_cut, belt_cut), "CONSTANT", data_paths=("hide_render", "hide_viewport"))

    inner_solid = _build_curved_door_sheet("Hero_Door_Inner_Solid", C.DOOR_X_INNER, C.DOOR_Y0, C.DOOR_Y1, -0.0018, False, None, None, 0.0, mats["door_steel_inner"], mats["cnc_cut_edge"], col, d_root)
    inner_pierced = _build_curved_door_sheet("Hero_Door_Inner_Pierced", C.DOOR_X_INNER, C.DOOR_Y0, C.DOOR_Y1, -0.0018, False, 0.004, C.DOOR_HIT_Z, 0.0160, mats["door_steel_inner"], mats["cnc_cut_edge"], col, d_root)
    uphol_solid = _build_curved_door_sheet("Hero_Door_Upholstery_Solid", C.DOOR_X_INNER + 0.014, C.DOOR_Y0, C.DOOR_Y1 - 0.01, -0.009, False, None, None, 0.0, mats["door_upholstery"], mats["door_vinyl_shred"], col, d_root)
    uphol_pierced = _build_curved_door_sheet("Hero_Door_Upholstery_Pierced", C.DOOR_X_INNER + 0.014, C.DOOR_Y0, C.DOOR_Y1 - 0.01, -0.009, False, 0.004, C.DOOR_HIT_Z, 0.0185, mats["door_upholstery"], mats["door_vinyl_shred"], col, d_root)
    for fi in (1, C.DOOR_INNER_PIERCE_FRAME - 1, C.DOOR_INNER_PIERCE_FRAME, C.TOTAL_FRAMES):
        HCE.kf_vis(inner_solid, fi < C.DOOR_INNER_PIERCE_FRAME, fi)
        HCE.kf_vis(uphol_solid, fi < C.DOOR_INNER_PIERCE_FRAME, fi)
        HCE.kf_vis(inner_pierced, fi >= C.DOOR_INNER_PIERCE_FRAME, fi)
        HCE.kf_vis(uphol_pierced, fi >= C.DOOR_INNER_PIERCE_FRAME, fi)
    SA.set_fcurve_interp((inner_solid, uphol_solid, inner_pierced, uphol_pierced), "CONSTANT", data_paths=("hide_render", "hide_viewport"))

    armrest = _build_contoured_armrest(col, mats, d_root)

    bm_f = bmesh.new()
    for pos, dim, mi in (
        # Dark e-coat primer on interior cavity floor & rear wall; crimson paint on exterior upper window arch
        ((0.072, 0.39, C.DOOR_Z_BOT + 0.004), (0.155, 0.78, 0.012), 2), ((0.072, C.DOOR_Y1 - 0.005, 0.85), (0.155, 0.014, 0.63), 2),
        ((0.068, 0.76, 1.29), (0.052, 0.044, 0.27), 0), ((0.068, 0.38, C.DOOR_Z_TOP - 0.012), (0.052, 0.79, 0.032), 0),
        ((0.068, 0.735, 1.285), (0.022, 0.018, 0.25), 1), ((0.068, 0.38, C.DOOR_Z_TOP - 0.028), (0.022, 0.75, 0.014), 1),
    ):
        HCE.add_box_m(bm_f, pos, dim, mi)
    bmesh.ops.bevel(bm_f, geom=list(bm_f.edges), offset=0.0018, segments=2, affect="EDGES", material=-1)
    frame_obj = HCE.finish_bm("Hero_Door_Window_Frame", bm_f, (mats["door_paint_outer"], mats["door_epdm_seal"], mats["door_primer_dark"]), col, d_root, crisp_deg=30.0)

    handle = HCE.build_recessed_door_handle(col, mats, d_root, (C.DOOR_X_OUTER + HCE.skin_curve_dx(1.03) - 0.002, 0.54, 1.03))

    x_out_hit, x_in_hit = C.DOOR_X_OUTER + HCE.skin_curve_dx(C.DOOR_HIT_Z), C.DOOR_X_INNER + _inner_curve_dx(C.DOOR_HIT_Z)
    # V8 P0-1: All torn entry-petal faces & rim = raw bare metallic sheared_steel (zero salmon-pink bleed from any angle!)
    entry_petals = _build_jagged_forward_petals("Hero_Door_Entry_Petal", (x_out_hit, 0.004, C.DOOR_HIT_Z), 9, mats["sheared_steel"], mats["sheared_steel"], mats["sheared_steel"], mats["door_scorch"], col, d_root, C.door_entry_peel, 101, 0.0012, (0.012, 0.027), 0.0145)
    exit_steel = _build_jagged_forward_petals("Hero_Door_Exit_Steel_Petal", (x_in_hit + 0.002, 0.004, C.DOOR_HIT_Z), 8, mats["sheared_steel"], mats["sheared_steel"], mats["door_steel_inner"], None, col, d_root, C.door_exit_peel, 202, 0.0010, (0.012, 0.026), 0.0155)
    exit_vinyl = _build_jagged_forward_petals("Hero_Door_Exit_Vinyl_Shred", (x_in_hit + 0.015, 0.004, C.DOOR_HIT_Z), 9, mats["door_vinyl_shred"], mats["door_scorch"], mats["door_vinyl_shred"], mats["door_scorch"], col, d_root, C.door_exit_peel, 309, 0.0012, (0.015, 0.032), 0.0175)
    exit_dust = _build_exit_upholstery_dust(col, mats["upholstery_dust"], d_root, (x_in_hit + 0.012, 0.004, C.DOOR_HIT_Z))

    interior = HCI.build_door_interior_and_glass(col, mats, d_root)
    rig = HCE.build_test_stand_and_branding(col, mats, d_root)
    return {
        "closed": closed_objs, "cap": cap_objs, "outer": outer_cut, "inner": inner_pierced, "frame": frame_obj,
        "beltline": belt_cut, "armrest": armrest, "handle": handle, "entry_petals": entry_petals,
        "exit_petals": exit_steel + exit_vinyl, "exit_dust": exit_dust, "interior": interior, "rig": rig,
    }
