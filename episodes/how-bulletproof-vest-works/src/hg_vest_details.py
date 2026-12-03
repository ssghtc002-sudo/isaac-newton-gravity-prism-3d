"""
hg_vest_details.py — Layer 1 Cordura vest carrier details (MOLLE webbing, Velcro,
hardware, and stitching) for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

import vest_contract as C
from hg_utils import _set_visibility_window
from hg_vest_collar import _add_curved_front_strip, _build_sapi_binding_collar
from hg_vest_mats import _get_vest_detail_materials
from hg_vest_panels import _sapi_max_y_at_z, _sapi_plate_dims


def _build_l1_vest_carrier_details(
    panel: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build parented 3D tactical bulletproof jacket carrier front details on Layer 1 (`L1_OuterFabric`),
    moving 100% synchronously with Layer 1 and sharing its exact visibility window (`s2_0..b4b_1`):
      a) 3.5mm raised beveled matte-black stitched Cordura perimeter binding collar around SAPI rim.
      b) 3 horizontal raised matte-black MOLLE webbing straps (`z = -0.072, -0.044, +0.056`),
         split cleanly around the central `r = 0.036 m` tear impact zone so the bullet tears unobstructed!
      c) Dark velvety Velcro chest patch panel (`z = +0.056..+0.088`) matching the Officer's POLICE vest.
    """
    spec0 = C.LAYER_SPECS[0]
    w_y = float(spec0["width_y"])
    h_z = float(spec0["height_z"])
    thick = float(spec0["thickness"])
    dmats = _get_vest_detail_materials(mats)
    details: list[bpy.types.Object] = []

    # (a) 3.5mm Beveled Matte-Black Stitched Cordura Perimeter Binding Collar
    collar = _build_sapi_binding_collar(
        name="L1_Vest_BindingCollar",
        width_y=w_y,
        height_z=h_z,
        thickness=thick,
        front_proud=0.0035,
        back_proud=0.0022,
        band_w=0.0105,
        out_ext=0.0022,
        chamfer=0.0010,
        binding_mat=dmats["binding_black"],
        stitch_mat=dmats["stitch_dark"],
        col=col,
    )
    collar.parent = panel
    collar.location = Vector((0.0, 0.0, 0.0))
    details.append(collar)

    # (b) 3 Horizontal Raised Matte-Black MOLLE Webbing Straps (`z = -0.072, -0.044, +0.056`) + PALS bar-tacks
    bm_molle = bmesh.new()
    collar_inset = 0.0100
    molle_proud = 0.0026

    # Strap 1: Lower-bottom full curved MOLLE row (`z = -0.072`, h=16mm -> r_min = 0.064m >> 0.036m)
    z1_lo, z1_hi = -0.080, -0.064
    y1_lim = min(_sapi_max_y_at_z(z1_lo, w_y, h_z), _sapi_max_y_at_z(z1_hi, w_y, h_z)) - collar_inset
    _add_curved_front_strip(
        bm_molle, w_y, thick, -y1_lim, +y1_lim, z1_lo, z1_hi,
        x_embed=0.0006, x_proud=molle_proud, chamfer=0.00065, n_seg_y=16, mat_idx=0,
    )
    for bt_y in (-0.064, -0.032, 0.0, 0.032, 0.064):
        if abs(bt_y) < y1_lim - 0.006:
            _add_curved_front_strip(
                bm_molle, w_y, thick, bt_y - 0.0011, bt_y + 0.0011, z1_lo + 0.0014, z1_hi - 0.0014,
                x_embed=-0.0020, x_proud=molle_proud + 0.00055, chamfer=0.00025, n_seg_y=2, mat_idx=1,
            )

    # Strap 2: Mid-lower MOLLE row (`z = -0.044`, h=15mm) — SPLIT cleanly around central `r = 0.036m` tear zone!
    z2_lo, z2_hi = -0.0515, -0.0365
    y2_lim = min(_sapi_max_y_at_z(z2_lo, w_y, h_z), _sapi_max_y_at_z(z2_hi, w_y, h_z)) - collar_inset
    split_gap = 0.0385  # Strictly clear of central r=0.036m impact & 8-petal tear expansion!
    for y_a, y_b in ((-y2_lim, -split_gap), (+split_gap, +y2_lim)):
        _add_curved_front_strip(
            bm_molle, w_y, thick, y_a, y_b, z2_lo, z2_hi,
            x_embed=0.0006, x_proud=molle_proud, chamfer=0.00065, n_seg_y=8, mat_idx=0,
        )
    for bt_y in (-0.066, -split_gap - 0.0022, +split_gap + 0.0022, +0.066):
        _add_curved_front_strip(
            bm_molle, w_y, thick, bt_y - 0.0011, bt_y + 0.0011, z2_lo + 0.0014, z2_hi - 0.0014,
            x_embed=-0.0020, x_proud=molle_proud + 0.00055, chamfer=0.00025, n_seg_y=2, mat_idx=1,
        )

    # Strap 3: Upper chest curved MOLLE row (`z = +0.056`, h=14mm -> r_min = 0.049m > 0.036m)
    z3_lo, z3_hi = +0.0490, +0.0630
    y3_lim = min(_sapi_max_y_at_z(z3_lo, w_y, h_z), _sapi_max_y_at_z(z3_hi, w_y, h_z)) - collar_inset
    _add_curved_front_strip(
        bm_molle, w_y, thick, -y3_lim, +y3_lim, z3_lo, z3_hi,
        x_embed=0.0006, x_proud=molle_proud, chamfer=0.00060, n_seg_y=14, mat_idx=0,
    )
    for bt_y in (-0.058, +0.058):
        if abs(bt_y) < y3_lim - 0.004:
            _add_curved_front_strip(
                bm_molle, w_y, thick, bt_y - 0.0011, bt_y + 0.0011, z3_lo + 0.0014, z3_hi - 0.0014,
                x_embed=-0.0020, x_proud=molle_proud + 0.00055, chamfer=0.00025, n_seg_y=2, mat_idx=1,
            )

    bmesh.ops.recalc_face_normals(bm_molle, faces=bm_molle.faces)
    molle_mesh = bpy.data.meshes.new("L1_Vest_MOLLE_Webbing")
    molle_mesh.materials.append(dmats["molle_black"])
    molle_mesh.materials.append(dmats["stitch_dark"])
    bm_molle.to_mesh(molle_mesh)
    bm_molle.free()
    for p in molle_mesh.polygons:
        p.use_smooth = True

    molle_obj = bpy.data.objects.new("L1_Vest_MOLLE_Webbing", molle_mesh)
    col.objects.link(molle_obj)
    molle_obj.parent = panel
    molle_obj.location = Vector((0.0, 0.0, 0.0))
    details.append(molle_obj)

    # (c) Dark Velcro Chest Patch Panel (`z = +0.056..+0.088`) matching Officer's black POLICE vest
    bm_vel = bmesh.new()
    zv_lo, zv_hi = 0.056, 0.088
    yv_half = min(0.048, _sapi_max_y_at_z(zv_hi, w_y, h_z) - collar_inset - 0.0055)
    vel_proud = 0.0036  # 1.0mm proud of upper MOLLE strap so zero Z-fighting where they meet!
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half, +yv_half, zv_lo, zv_hi,
        x_embed=0.0005, x_proud=vel_proud, chamfer=0.00075, n_seg_y=12, mat_idx=0,
    )
    # Crisp sewn perimeter stitch border inset 2.4mm inside the Velcro chest patch
    sb_in = 0.0024
    sb_w = 0.0011
    sb_proud = vel_proud + 0.00042
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half + sb_in, +yv_half - sb_in, zv_hi - sb_in - sb_w, zv_hi - sb_in,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=10, mat_idx=1,
    )
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half + sb_in, +yv_half - sb_in, zv_lo + sb_in, zv_lo + sb_in + sb_w,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=10, mat_idx=1,
    )
    _add_curved_front_strip(
        bm_vel, w_y, thick, -yv_half + sb_in, -yv_half + sb_in + sb_w, zv_lo + sb_in, zv_hi - sb_in,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=2, mat_idx=1,
    )
    _add_curved_front_strip(
        bm_vel, w_y, thick, +yv_half - sb_in - sb_w, +yv_half - sb_in, zv_lo + sb_in, zv_hi - sb_in,
        x_embed=-0.0030, x_proud=sb_proud, chamfer=0.00022, n_seg_y=2, mat_idx=1,
    )

    bmesh.ops.recalc_face_normals(bm_vel, faces=bm_vel.faces)
    vel_mesh = bpy.data.meshes.new("L1_Vest_VelcroPatch")
    vel_mesh.materials.append(dmats["velcro_loop"])
    vel_mesh.materials.append(dmats["stitch_dark"])
    bm_vel.to_mesh(vel_mesh)
    bm_vel.free()
    for p in vel_mesh.polygons:
        p.use_smooth = True

    vel_obj = bpy.data.objects.new("L1_Vest_VelcroPatch", vel_mesh)
    col.objects.link(vel_obj)
    vel_obj.parent = panel
    vel_obj.location = Vector((0.0, 0.0, 0.0))
    details.append(vel_obj)

    # Share exact Layer 1 visibility window (`s2_0..b4b_1`)!
    s2_0 = int(C.BEATS["beat3_layers_labels"][0])  # 295
    b4b_1 = int(C.SUB_SHOTS["4B_tear_l3"][1])      # 854
    for det_obj in details:
        _set_visibility_window(det_obj, s2_0, b4b_1)

    return details


