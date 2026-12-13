"""hero_eod_cutaway.py — CNC Hollow Frame, 5 Stepped Polar Kevlar Plies, Rolled Nomex Peel & Flush Scorch (<= 175 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import eod_contract as C
import hero_eod_blast_vfx as BV
import studio_animation as SA


def make_hollow_frame_bm(
    x0: float, x1: float, y_in: float, z_in0: float, z_in1: float,
    y_out: float, z_out0: float, z_out1: float, bev_off: float, bev_segs: int,
) -> Any:
    """1-piece manifold CNC-milled hollow rectangular frame (open straight through x0..x1)."""
    bm = bmesh.new()
    i_pts = ((-y_in, z_in0), (y_in, z_in0), (y_in, z_in1), (-y_in, z_in1))
    o_pts = ((-y_out, z_out0), (y_out, z_out0), (y_out, z_out1), (-y_out, z_out1))
    fi, fo = [bm.verts.new((x1, y, z)) for y, z in i_pts], [bm.verts.new((x1, y, z)) for y, z in o_pts]
    bi, bo = [bm.verts.new((x0, y, z)) for y, z in i_pts], [bm.verts.new((x0, y, z)) for y, z in o_pts]
    for k in range(4):
        nk = (k + 1) % 4
        bm.faces.new((fo[k], fo[nk], fi[nk], fi[k]))
        bm.faces.new((bi[k], bi[nk], bo[nk], bo[k]))
        bm.faces.new((bo[k], bo[nk], fo[nk], fo[k]))
        bm.faces.new((fi[k], fi[nk], bi[nk], bi[k]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bev_edges = [
        e for e in bm.edges
        if not (abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-5 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-5 and abs(e.verts[0].co.y) < y_out - 1e-4)
    ]
    bmesh.ops.bevel(bm, geom=bev_edges, offset=bev_off, segments=bev_segs, affect="EDGES", clamp_overlap=True)
    return bm


def _build_stepped_kevlar_ply(col: Any, plate_root: Any, mats: dict[str, Any], p_idx: int) -> Any:
    """Smooth 48-seg polar annular golden Kevlar ply with visible stepped depth & dramatic shrapnel fiber tenting."""
    bm, x_ply, hy, hz, z_ctr, segs = bmesh.new(), -0.011 + p_idx * 0.0049, 0.083, 0.071, -0.028, 48
    rings: list[list[Any]] = []
    if p_idx == 0:
        ctr_v = bm.verts.new((x_ply, 0.0, z_ctr))
        for rk in range(1, 8):
            u = rk / 7.0
            rv = []
            for s in range(segs):
                cy, cz = math.cos(2.0 * math.pi * s / segs), math.sin(2.0 * math.pi * s / segs)
                t_rect = min(hy / max(1e-6, abs(cy)), hz / max(1e-6, abs(cz)))
                r = C.lerp(1.0 / math.hypot(cy / (hy * 0.72), cz / (hz * 0.72)), t_rect, u * u) * u
                rv.append(bm.verts.new((x_ply, r * cy, z_ctr + r * cz)))
            rings.append(rv)
        for s in range(segs):
            bm.faces.new((ctr_v, rings[0][s], rings[0][(s + 1) % segs]))
    else:
        ry_cut, rz_cut = 0.015 + p_idx * 0.0138, 0.013 + p_idx * 0.0115
        for u in (0.0, 0.22, 0.48, 0.76, 1.0):
            rv = []
            for s in range(segs):
                cy, cz = math.cos(2.0 * math.pi * s / segs), math.sin(2.0 * math.pi * s / segs)
                t_rect = min(hy / max(1e-6, abs(cy)), hz / max(1e-6, abs(cz)))
                rv.append(bm.verts.new((x_ply, C.lerp(ry_cut * cy, t_rect * cy, u), z_ctr + C.lerp(rz_cut * cz, t_rect * cz, u))))
            rings.append(rv)
    for rk in range(len(rings) - 1):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((rings[rk][s], rings[rk + 1][s], rings[rk + 1][ns], rings[rk][ns]))
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0016)
    x_mid = 0.5 * (min(v.co.x for v in bm.verts) + max(v.co.x for v in bm.verts))
    for v in bm.verts:
        v.co.x += x_ply - x_mid
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    k_obj = BV.mesh_from_bm(col, f"EOD_Kevlar_Ply_{p_idx}", bm, [mats["kevlar_weave"]], plate_root)
    k_obj.shape_key_add(name="Basis")
    sk = k_obj.shape_key_add(name="Bulge_Impact")
    for i, v in enumerate(k_obj.data.vertices):
        dy, dz = v.co.y, v.co.z - z_ctr
        r_norm = math.hypot(dy / 0.044, dz / 0.038)
        crease = 1.0 + 0.16 * math.cos(8.0 * math.atan2(dz, dy)) * C.smoothstep(0.14, 0.75, r_norm)
        w = math.exp(-(r_norm * r_norm) * 1.05) * max(0.0, 1.0 - math.hypot(dy / hy, dz / hz)) * crease
        sk.data[i].co = Vector((v.co.x - 0.036 * w * (1.0 - p_idx * 0.05), v.co.y, v.co.z))
    return k_obj


def _build_curved_nomex_peel(col: Any, plate_root: Any, mats: dict[str, Any]) -> Any:
    """Tightly rolled quilted Nomex flap anchored flush along upper-left CNC bezel rim."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=18, y_segments=18, size=1.0)
    for v in bm.verts:
        v.co = Vector((0.0258, v.co.x * 0.088, -0.028 + v.co.y * 0.076))
    bm.normal_update()
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0028)
    x_mid = 0.5 * (min(v.co.x for v in bm.verts) + max(v.co.x for v in bm.verts))
    for v in bm.verts:
        v.co.x += 0.0258 - x_mid
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    flap = BV.mesh_from_bm(col, "EOD_Nomex_Peel_Flap", bm, [mats["nomex_olive"]], plate_root)
    flap.shape_key_add(name="Basis")
    sk = flap.shape_key_add(name="Peel_Open")
    for i, v in enumerate(flap.data.vertices):
        uy, uz = C.clamp((0.088 - v.co.y) / 0.176, 0.0, 1.0), C.clamp((0.048 - v.co.z) / 0.152, 0.0, 1.0)
        peel = C.smoothstep(0.04, 0.94, C.clamp(0.55 * uy + 0.45 * uz, 0.0, 1.0))
        theta, r_roll = peel * math.radians(245.0), 0.0115 * (1.0 - 0.25 * peel)
        ay, az = 0.088 - 0.018 * (1.0 - peel) * uy, 0.048 - 0.016 * (1.0 - peel) * uz
        sk.data[i].co = Vector((
            v.co.x + 0.003 + r_roll * (1.0 - math.cos(theta)) + 0.004 * peel,
            C.lerp(v.co.y, ay + r_roll * math.sin(theta) * 0.45, peel),
            C.lerp(v.co.z, az + r_roll * math.sin(theta) * 0.55 + 0.008 * peel, peel),
        ))
    return flap


def _build_flush_gouge_scorch(col: Any, plate_root: Any, mats: dict[str, Any]) -> Any:
    """Flat flush metallic gouge & charred impact scorch strictly at exact `TECH_CHEST_HIT_POS` contact point."""
    bm, segs = bmesh.new(), 20
    ctr = bm.verts.new((0.0005, 0.0, 0.0))
    ring_in, ring_out = [], []
    c2, s2 = math.cos(-0.45), math.sin(-0.45)
    for s in range(segs):
        a = 2.0 * math.pi * s / segs
        jit = 1.0 + 0.24 * math.sin(a * 5.0 + 0.7) + 0.14 * math.cos(a * 9.0)
        ca, sa = math.cos(a), math.sin(a)
        ry_i, rz_i, ry_o, rz_o = 0.011 * jit, 0.006 * jit, 0.024 * jit, 0.015 * jit
        ring_in.append(bm.verts.new((0.0003, ry_i * ca * c2 - rz_i * sa * s2, ry_i * ca * s2 + rz_i * sa * c2)))
        ring_out.append(bm.verts.new((0.0001, ry_o * ca * c2 - rz_o * sa * s2, ry_o * ca * s2 + rz_o * sa * c2)))
    for s in range(segs):
        ns = (s + 1) % segs
        f_in = bm.faces.new((ctr, ring_in[s], ring_in[ns]))
        f_in.material_index = 1
        f_out = bm.faces.new((ring_in[s], ring_out[s], ring_out[ns], ring_in[ns]))
        f_out.material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    scorch = BV.mesh_from_bm(col, "EOD_Chest_Impact_Scorch", bm, [mats["scorch_char"], mats["chrome_piston"]], plate_root, loc=(0.0276, -0.010, 0.012), shadow=False)
    SA.keyframe_visibility(scorch, [(C.EV["chest_plate_deflect"], 1347)], total_frames=C.TOTAL_FRAMES)
    return scorch


def build_chest_plate_and_cutaway(col: Any, parent: Any, mats: dict[str, Any], z_off: float = 0.0) -> dict[str, Any]:
    """20deg CNC ceramic plate, 58mm recessed obsidian cavity liner, 5 stepped Kevlar plies & weathered stencil (`space=1.12`)."""
    plate_root = bpy.data.objects.new("EOD_ChestPlate_Pivot", None)
    plate_root.parent = parent
    plate_root.location = Vector((C.TECH_CHEST_POS[0], C.TECH_CHEST_POS[1], C.TECH_CHEST_POS[2] + z_off))
    plate_root.rotation_euler = Euler((0.0, math.radians(-C.CHEST_PLATE_ANGLE_DEG), 0.0), "XYZ")
    col.objects.link(plate_root)

    plate_obj = BV.mesh_from_bm(col, "EOD_Ceramic_Chest_Plate", make_hollow_frame_bm(-0.016, 0.016, 0.088, -0.104, 0.048, 0.150, -0.160, 0.160, 0.005, 3), [mats["ceramic_chest_plate"]], plate_root)

    bm_cav = bmesh.new()
    y_c, z0_c, z1_c, x_bk, x_fr = 0.087, -0.103, 0.047, -0.106, -0.018
    cb = [bm_cav.verts.new((x_bk, y, z)) for y, z in ((-y_c, z0_c), (y_c, z0_c), (y_c, z1_c), (-y_c, z1_c))]
    cf = [bm_cav.verts.new((x_fr, y, z)) for y, z in ((-y_c, z0_c), (y_c, z0_c), (y_c, z1_c), (-y_c, z1_c))]
    bm_cav.faces.new(cb)
    for k in range(4):
        nk = (k + 1) % 4
        bm_cav.faces.new((cb[k], cf[k], cf[nk], cb[nk]))
    bmesh.ops.solidify(bm_cav, geom=list(bm_cav.faces), thickness=0.003)
    bmesh.ops.recalc_face_normals(bm_cav, faces=list(bm_cav.faces))
    cavity_obj = BV.mesh_from_bm(col, "EOD_Cutaway_Cavity_Liner", bm_cav, [mats["cutaway_cavity"]], plate_root)

    bm_bt = bmesh.new()
    for by in (-0.118, 0.118):
        for bz in (-0.128, 0.122):
            bmesh.ops.create_cone(bm_bt, cap_ends=True, segments=6, radius1=0.008, radius2=0.008, depth=0.008, matrix=Matrix.Translation((0.0202, by, bz)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
    bolts_obj = BV.mesh_from_bm(col, "EOD_ChestPlate_Bolts", bm_bt, [mats["parkerized_steel"]], plate_root, smooth=False)

    txt_data = bpy.data.curves.new("EOD_Brand_Stencil_Curve", type="FONT")
    txt_data.body, txt_data.size, txt_data.extrude, txt_data.bevel_depth = C.BRAND_MARK, 0.0110, 0.00035, 0.00004
    txt_data.align_x, txt_data.align_y, txt_data.space_character, txt_data.space_word = "CENTER", "CENTER", 1.12, 1.22
    txt_data.materials.append(mats["stencil_brand"])
    brand_obj = bpy.data.objects.new("EOD_Brand_Stencil", txt_data)
    brand_obj.parent, brand_obj.location = plate_root, Vector((0.0168, 0.0, 0.098))
    brand_obj.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(90.0)), "XYZ")
    col.objects.link(brand_obj)

    frame_obj = BV.mesh_from_bm(col, "EOD_Cutaway_CNC_Bezel", make_hollow_frame_bm(0.0162, 0.0230, 0.088, -0.104, 0.048, 0.102, -0.118, 0.062, 0.0014, 2), [mats["parkerized_steel"]], plate_root)
    return {
        "root": plate_root, "plate": plate_obj, "cavity": cavity_obj, "bolts": bolts_obj,
        "brand": brand_obj, "frame": frame_obj, "scorch": _build_flush_gouge_scorch(col, plate_root, mats),
        "kevlar_plies": [_build_stepped_kevlar_ply(col, plate_root, mats, p_idx) for p_idx in range(5)],
        "flap": _build_curved_nomex_peel(col, plate_root, mats),
    }
