"""hero_eod_cutaway.py — Flush Carrier Shroud, 7 Unmistakably Stepped Recessed Kevlar Plies & Strictly Clamped Fibers (<= 230 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_blast_vfx as BV
import hero_eod_hex_plate as HP
import studio_animation as SA


def make_hollow_frame_bm(
    x0: float, x1: float, y_in: float, z_in0: float, z_in1: float,
    y_out: float, z_out0: float, z_out1: float, bev_off: float, bev_segs: int,
) -> Any:
    """Pure 8-quad rectangular hollow frame beveling ONLY >=30deg structural edges (ZERO diagonal face creases!)."""
    bm = bmesh.new()
    ys = (-y_out, -y_in, y_in, y_out)
    zs = (z_out0, z_in0, z_in1, z_out1)
    vf = [[bm.verts.new((x1, y, z)) for y in ys] for z in zs]
    vb = [[bm.verts.new((x0, y, z)) for y in ys] for z in zs]
    for iz in range(3):
        for iy in range(3):
            if iz == 1 and iy == 1:
                continue
            bm.faces.new((vf[iz][iy], vf[iz][iy + 1], vf[iz + 1][iy + 1], vf[iz + 1][iy]))
            bm.faces.new((vb[iz][iy], vb[iz + 1][iy], vb[iz + 1][iy + 1], vb[iz][iy + 1]))
    for iy in range(3):
        bm.faces.new((vb[0][iy], vb[0][iy + 1], vf[0][iy + 1], vf[0][iy]))
        bm.faces.new((vf[3][iy], vf[3][iy + 1], vb[3][iy + 1], vb[3][iy]))
    for iz in range(3):
        bm.faces.new((vf[iz][0], vf[iz + 1][0], vb[iz + 1][0], vb[iz][0]))
        bm.faces.new((vb[iz][3], vb[iz + 1][3], vf[iz + 1][3], vf[iz][3]))
    bm.faces.new((vf[1][1], vf[1][2], vb[1][2], vb[1][1]))
    bm.faces.new((vb[2][1], vb[2][2], vf[2][2], vf[2][1]))
    bm.faces.new((vb[1][1], vb[2][1], vf[2][1], vf[1][1]))
    bm.faces.new((vf[1][2], vf[2][2], vb[2][2], vb[1][2]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    sharp_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < 0.85]
    if sharp_edges and bev_off > 0.0:
        bmesh.ops.bevel(bm, geom=sharp_edges, offset=bev_off, segments=max(2, bev_segs), affect="EDGES", clamp_overlap=True)
    return bm


def _build_stepped_kevlar_ply(col: Any, plate_root: Any, mats: dict[str, Any], p_idx: int) -> Any:
    """7 unmistakably stepped recessed Kevlar plies: front 4 tiered perimeter ledges + inner 3 torn/concave trampoline pocket."""
    bm = bmesh.new()
    # p_idx 0 (deepest intact catcher) -> 6 (frontmost stepped terrace), 4.5mm pitch with 2.4mm ply = crisp 2.1mm dark shadow crevices!
    x_ply = -0.0205 + p_idx * 0.0045
    hy_out, hz_out, z_ctr = 0.083, 0.071, -0.028
    nu = nv = 34 if p_idx <= 2 else 28
    bmesh.ops.create_grid(bm, x_segments=nu, y_segments=nv, size=1.0)
    for v in bm.verts:
        uy, uz = v.co.x, v.co.y
        yarn = 0.00050 * math.sin(uy * 32.0 * math.pi + p_idx) * math.cos(uz * 28.0 * math.pi)
        v.co = Vector((x_ply + yarn, uy * hy_out, z_ctr + uz * hz_out))

    # Front 4 plies (p_idx = 6, 5, 4, 3): crisp stair-stepped rectangular cutaway openings revealing ALL 7 golden layers!
    terrace_cuts = {6: (0.070, 0.058), 5: (0.062, 0.051), 4: (0.054, 0.044), 3: (0.046, 0.037)}
    tear_radii = {2: 0.030, 1: 0.017, 0: 0.0}
    if p_idx in terrace_cuts:
        cy_cut, cz_cut = terrace_cuts[p_idx]
        del_f = [f for f in bm.faces if abs(f.calc_center_median().y) < cy_cut and abs(f.calc_center_median().z - z_ctr) < cz_cut]
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context="FACES")
    else:
        tear_r = tear_radii[p_idx]
        if tear_r > 0.0:
            del_f = []
            for f in bm.faces:
                c = f.calc_center_median()
                dy, dz = c.y, c.z - z_ctr
                ang = math.atan2(dz, dy)
                r_j = tear_r * (1.0 + 0.24 * math.sin(ang * 5.0 + p_idx * 1.6) + 0.14 * math.cos(ang * 9.0 - p_idx))
                if math.hypot(dy, dz) < r_j:
                    del_f.append(f)
            if del_f:
                bmesh.ops.delete(bm, geom=del_f, context="FACES")

    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0024)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    mat_ply = mats["kevlar_weave"] if (p_idx % 2 == 0) else mats["kevlar_weave_alt"]
    k_obj = BV.mesh_from_bm(col, f"EOD_Kevlar_Ply_{p_idx}", bm, [mat_ply], plate_root)
    k_obj.shape_key_add(name="Basis")
    sk = k_obj.shape_key_add(name="Bulge_Impact")
    tear_r = tear_radii.get(p_idx, 0.0)
    for i, v in enumerate(k_obj.data.vertices):
        if p_idx >= 3:
            # Stepped perimeter ledges flex subtly inward at inner edge while staying razor-crisp & strictly inside bezel!
            dy, dz = v.co.y, v.co.z - z_ctr
            r_in = math.hypot(dy / 0.056, dz / 0.046)
            flex = 0.006 * max(0.0, 1.0 - r_in * 0.65)
            sk.data[i].co = Vector((v.co.x - flex, v.co.y, v.co.z))
            continue
        dy, dz = v.co.y, v.co.z - z_ctr
        r_m = math.hypot(dy, dz)
        r_norm = math.hypot(dy / 0.052, dz / 0.044)
        ang = math.atan2(dz, dy)
        warp_pull = 1.0 + 0.28 * (abs(math.cos(2.0 * ang)) ** 1.4) * C.smoothstep(0.05, 0.85, r_norm)
        rad_fold = 1.0 + 0.18 * math.cos(10.0 * ang + p_idx * 0.8) * C.smoothstep(0.14, 0.78, r_norm)
        edge_clamp = max(0.0, 1.0 - max(abs(dy) / (hy_out * 0.86), abs(dz) / (hz_out * 0.86)) ** 2.6)
        w = math.exp(-(r_norm * r_norm) * 1.05) * edge_clamp * warp_pull * rad_fold
        # Torn inner plies peel/curl inward into the concave trampoline pocket around the shrapnel!
        peel_in = -0.0075 * math.exp(-((r_m - tear_r) / 0.0085) ** 2) if (tear_r > 0.0) else 0.0
        depth = 0.046 * (0.94 + 0.03 * p_idx)
        pull = 0.0046 * w * C.smoothstep(0.05, 0.65, r_norm)
        sk.data[i].co = Vector((v.co.x - depth * w + peel_in, v.co.y - pull * math.cos(ang), v.co.z - pull * math.sin(ang)))
    return k_obj


def _clamp_window_pt(x: float, y: float, z: float, z_ctr: float = -0.028) -> Vector:
    """HARD clamp strictly INSIDE inner Kevlar aperture so ZERO fibers or stress ripples can EVER touch the black bezel!"""
    return Vector((
        C.clamp(x, -0.058, 0.004),
        C.clamp(y, -0.043, 0.043),
        z_ctr + C.clamp(z - z_ctr, -0.034, 0.034),
    ))


def _build_frayed_kevlar_and_rings(col: Any, plate_root: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    """64 strictly clamped pulled golden aramid threads snagging shrapnel + inner tensile ripples (ZERO bezel clipping!)."""
    bm, z_ctr = bmesh.new(), -0.028
    for idx in range(64):
        ang = 2.0 * math.pi * idx / 64.0 + 0.14 * math.sin(idx * 2.9)
        ca, sa = math.cos(ang), math.sin(ang)
        r0 = 0.009 + (idx % 5) * 0.0044
        l_seg = 0.011 + (idx % 4) * 0.0038
        x0 = -0.030 + (idx % 4) * 0.0048
        snag_lift = 0.008 if (idx % 3 == 0) else 0.003
        pts = [
            _clamp_window_pt(x0 - 0.008, r0 * ca, z_ctr + r0 * sa, z_ctr),
            _clamp_window_pt(x0 + snag_lift, (r0 + l_seg * 0.52) * ca + 0.0018 * math.sin(idx), z_ctr + (r0 + l_seg * 0.52) * sa, z_ctr),
            _clamp_window_pt(x0 + snag_lift + 0.004, (r0 + l_seg) * ca, z_ctr + (r0 + l_seg) * sa + 0.0016 * math.cos(idx), z_ctr),
        ]
        rad = 0.00044 + (idx % 3) * 0.00014
        for k in range(2):
            p0, p1 = pts[k], pts[k + 1]
            d = p1 - p0
            if d.length < 1e-5:
                continue
            m = Matrix.Translation(0.5 * (p0 + p1)) @ d.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=rad, radius2=rad * 0.42, depth=d.length, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    fib = BV.mesh_from_bm(col, "EOD_Kevlar_Frayed_Fibers", bm, [mats["kevlar_weave"]], plate_root, shadow=False)
    SA.keyframe_visibility(fib, [(C.EV["kevlar_shrapnel_catch"], 734)], total_frames=C.TOTAL_FRAMES)

    rings: list[Any] = []
    for r_i, (r_maj, x_base, amp) in enumerate(((0.022, -0.028, 0.0028), (0.035, -0.015, 0.0032))):
        bm_r, maj_s, min_s, r_min = bmesh.new(), 48, 8, 0.00062
        rg = []
        for i in range(maj_s):
            a = 2.0 * math.pi * i / maj_s
            wave = 1.0 + 0.12 * math.sin(a * 4.0 + r_i * 1.3) + 0.06 * math.cos(a * 7.0 - r_i)
            rr_c = r_maj * wave
            xc = x_base + amp * math.cos(a * 4.0 + r_i)
            row = []
            for j in range(min_s):
                b = 2.0 * math.pi * j / min_s
                pt = _clamp_window_pt(xc + r_min * math.sin(b), (rr_c + r_min * math.cos(b)) * math.cos(a), z_ctr + (rr_c + r_min * math.cos(b)) * 0.84 * math.sin(a), z_ctr)
                row.append(bm_r.verts.new(pt))
            rg.append(row)
        for i in range(maj_s):
            ni = (i + 1) % maj_s
            for j in range(min_s):
                bm_r.faces.new((rg[i][j], rg[ni][j], rg[ni][(j + 1) % min_s], rg[i][(j + 1) % min_s]))
        bmesh.ops.recalc_face_normals(bm_r, faces=list(bm_r.faces))
        ro = BV.mesh_from_bm(col, f"VFX_Kevlar_KineticRing_{r_i}", bm_r, [mats["kevlar_kinetic_ring"]], plate_root, shadow=False)
        SA.keyframe_visibility(ro, [(C.EV["kevlar_shrapnel_catch"], 734)], total_frames=C.TOTAL_FRAMES)
        rings.append(ro)
    return fib, rings


def _build_solid_cnc_cover_hatch(col: Any, plate_root: Any, mats: dict[str, Any]) -> Any:
    """Retained cutaway transition hatch (hidden in 0054/1812 so 3D boron-carbide hex tile array always reads!)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0252, 0.0, -0.028)) @ Matrix.Diagonal((0.0036, 0.172, 0.148, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0012, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    hatch = BV.mesh_from_bm(col, "EOD_Nomex_Peel_Flap", bm, [mats["ceramic_chest_plate"]], plate_root, smooth=False)
    hatch.shape_key_add(name="Basis")
    sk = hatch.shape_key_add(name="Peel_Open")
    for i, v in enumerate(hatch.data.vertices):
        sk.data[i].co = Vector((v.co.x - 0.004, v.co.y, v.co.z + 0.162))
    SA.keyframe_visibility(hatch, [(511, 514)], total_frames=C.TOTAL_FRAMES)
    return hatch


def build_chest_plate_and_cutaway(col: Any, parent: Any, mats: dict[str, Any], z_off: float = 0.0) -> dict[str, Any]:
    """Pure-quad charcoal chest blast shield flush into vest + 7 stepped recessed Kevlar plies + 3D cratered hex array."""
    plate_root = bpy.data.objects.new("EOD_ChestPlate_Pivot", None)
    plate_root.parent = parent
    plate_root.location = Vector((C.TECH_CHEST_POS[0], C.TECH_CHEST_POS[1], C.TECH_CHEST_POS[2] + z_off))
    plate_root.rotation_euler = Euler((0.0, math.radians(-C.CHEST_PLATE_ANGLE_DEG), 0.0), "XYZ")
    col.objects.link(plate_root)

    shroud_obj = BV.mesh_from_bm(col, "EOD_ChestPlate_Carrier_Shroud", make_hollow_frame_bm(-0.116, -0.0165, 0.088, -0.104, 0.048, 0.146, -0.156, 0.156, 0.007, 2), [mats["tactical_pad"]], plate_root)
    plate_obj = BV.mesh_from_bm(col, "EOD_Ceramic_Chest_Plate", make_hollow_frame_bm(-0.016, 0.016, 0.088, -0.104, 0.048, 0.150, -0.160, 0.160, 0.0045, 3), [mats["ceramic_chest_plate"]], plate_root, smooth=False)

    bm_cav = bmesh.new()
    y_c, z0_c, z1_c, x_bk, x_fr = 0.087, -0.103, 0.047, -0.114, -0.022
    cb = [bm_cav.verts.new((x_bk, y, z)) for y, z in ((-y_c, z0_c), (y_c, z0_c), (y_c, z1_c), (-y_c, z1_c))]
    cf = [bm_cav.verts.new((x_fr, y, z)) for y, z in ((-y_c, z0_c), (y_c, z0_c), (y_c, z1_c), (-y_c, z1_c))]
    bm_cav.faces.new(cb)
    for k in range(4):
        bm_cav.faces.new((cb[k], cf[k], cf[(k + 1) % 4], cb[(k + 1) % 4]))
    bmesh.ops.solidify(bm_cav, geom=list(bm_cav.faces), thickness=0.003)
    bmesh.ops.recalc_face_normals(bm_cav, faces=list(bm_cav.faces))
    cavity_obj = BV.mesh_from_bm(col, "EOD_Cutaway_Cavity_Liner", bm_cav, [mats["cutaway_cavity"]], plate_root)

    # Recessed high-density blast-impulse damping foam layer behind deepest Kevlar ply (x=-0.050..-0.036, zero Kevlar clip!)
    bm_fm = bmesh.new()
    bmesh.ops.create_cube(bm_fm, size=1.0, matrix=Matrix.Translation((-0.056, 0.0, -0.028)) @ Matrix.Diagonal((0.012, 0.166, 0.144, 1.0)))
    bmesh.ops.bevel(bm_fm, geom=list(bm_fm.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm_fm, faces=list(bm_fm.faces))
    foam_obj = BV.mesh_from_bm(col, "EOD_Cutaway_BlastFoam", bm_fm, [mats["blast_foam"]], plate_root, smooth=False)

    # Slim perimeter Nomex & ceramic lips leaving a wide 0.077 x 0.065 aperture exposing ALL 7 stepped golden Kevlar plies!
    tier1_nomex = BV.mesh_from_bm(col, "EOD_Cutaway_Tier1_Nomex", make_hollow_frame_bm(0.0115, 0.0156, 0.082, -0.098, 0.042, 0.087, -0.103, 0.047, 0.0009, 2), [mats["nomex_olive"]], plate_root, smooth=False)
    tier2_cer = BV.mesh_from_bm(col, "EOD_Cutaway_Tier2_Ceramic", make_hollow_frame_bm(0.0086, 0.0112, 0.077, -0.093, 0.037, 0.082, -0.098, 0.042, 0.0008, 2), [mats["ceramic_chest_plate"]], plate_root, smooth=False)

    bm_bt = bmesh.new()
    for by in (-0.118, 0.118):
        for bz in (-0.128, 0.122):
            bmesh.ops.create_cone(bm_bt, cap_ends=True, segments=18, radius1=0.0110, radius2=0.0105, depth=0.0022, matrix=Matrix.Translation((0.0172, by, bz)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
            ret = bmesh.ops.create_cone(bm_bt, cap_ends=True, segments=6, radius1=0.0084, radius2=0.0080, depth=0.0068, matrix=Matrix.Translation((0.0212, by, bz)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
            bmesh.ops.bevel(bm_bt, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.0009, segments=2, affect="EDGES", clamp_overlap=True)
    bolts_obj = BV.mesh_from_bm(col, "EOD_ChestPlate_Bolts", bm_bt, [mats["bolt_steel"]], plate_root, smooth=False)

    txt_data = bpy.data.curves.new("EOD_Brand_Stencil_Curve", type="FONT")
    txt_data.body, txt_data.size, txt_data.extrude, txt_data.bevel_depth = C.BRAND_MARK, 0.0110, 0.00035, 0.00004
    txt_data.align_x, txt_data.align_y, txt_data.space_character, txt_data.space_word = "CENTER", "CENTER", 1.12, 1.22
    txt_data.materials.append(mats["stencil_brand"])
    brand_obj = bpy.data.objects.new("EOD_Brand_Stencil", txt_data)
    brand_obj.parent, brand_obj.location, brand_obj.rotation_euler = plate_root, Vector((0.0168, 0.0, 0.098)), Euler((math.radians(90.0), 0.0, math.radians(90.0)), "XYZ")
    col.objects.link(brand_obj)

    frame_obj = BV.mesh_from_bm(col, "EOD_Cutaway_CNC_Bezel", make_hollow_frame_bm(0.0162, 0.0230, 0.088, -0.104, 0.048, 0.102, -0.118, 0.062, 0.0016, 3), [mats["parkerized_steel"]], plate_root, smooth=False)
    fibers, kev_rings = _build_frayed_kevlar_and_rings(col, plate_root, mats)
    scorch_objs = HP.build_battle_damage_scorch(col, plate_root, mats)
    return {
        "root": plate_root, "shroud": shroud_obj, "plate": plate_obj, "cavity": cavity_obj, "blast_foam": foam_obj,
        "bolts": bolts_obj, "brand": brand_obj, "frame": frame_obj, "tier1": tier1_nomex, "tier2": tier2_cer,
        "fibers": fibers, "kevlar_rings": kev_rings, "scorch": scorch_objs[0], "scorch_objs": scorch_objs,
        "kevlar_plies": [_build_stepped_kevlar_ply(col, plate_root, mats, p_idx) for p_idx in range(7)],
        "flap": _build_solid_cnc_cover_hatch(col, plate_root, mats), **HP.build_hex_ceramic_strike_plate(col, plate_root, mats),
    }
