"""
hg_vest_details.py — Layer 1 `POLICE` tactical carrier vest front details (binding collar,
shoulder buckle straps, 3 lower MOLLE pouches, Velcro bar + 3D `POLICE` lettering, and Beat 3
matching blackened bullet entry rip mark) for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Euler, Vector

import vest_contract as C
from hg_labels import _load_bold_label_font
from hg_utils import _set_visibility_window
from hg_vest_collar import (
    _add_curved_front_strip,
    _build_sapi_binding_collar,
    _build_shoulder_buckle_straps,
)
from hg_vest_mats import _get_vest_detail_materials
from hg_vest_panels import _sapi_max_y_at_z


def _make_simple_pbr_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float,
    spec: float = 0.30,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    if emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_l1_entry_rip_mark(
    panel: bpy.types.Object,
    thickness: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Matching blackened Beat 3 bullet-entry rip crater at `(0,0)` on L1 (`f=295..582`)."""
    scorch_mat = _make_simple_pbr_mat("Mat_L1_EntryScorch", (0.005, 0.005, 0.006, 1.0), 0.96, spec=0.05)
    lip_mat = mats.get("nylon") or _make_simple_pbr_mat("Mat_L1_EntryLip", (0.012, 0.014, 0.018, 1.0), 0.84, spec=0.18)
    kevlar_peek = mats.get("kevlar_1") or _make_simple_pbr_mat("Mat_L1_EntryKevlar", (0.58, 0.36, 0.03, 1.0), 0.56)

    x_surf = -0.5 * thickness
    bm = bmesh.new()
    n_seg = 28

    # 1. Outer blackened gunpowder scorch smudge ring (r = 0.0092..0.021m)
    r_sc_in, r_sc_out, r_core = [], [], []
    v_ctr = bm.verts.new((x_surf - 0.00075, 0.0, 0.0))
    for i in range(n_seg):
        th = 2.0 * math.pi * i / n_seg
        ro = 0.0195 * (1.0 + 0.16 * math.sin(5.0 * th + 0.4) + 0.10 * math.cos(9.0 * th - 0.7))
        rc = 0.0072 * (1.0 + 0.12 * math.sin(7.0 * th + 0.3))
        r_sc_in.append(bm.verts.new((x_surf - 0.00055, 0.0092 * math.cos(th), 0.0092 * math.sin(th))))
        r_sc_out.append(bm.verts.new((x_surf - 0.00035, ro * math.cos(th), ro * math.sin(th))))
        r_core.append(bm.verts.new((x_surf - 0.00070, rc * math.cos(th), rc * math.sin(th))))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm.faces.new((r_sc_in[i], r_sc_out[i], r_sc_out[ni], r_sc_in[ni])).material_index = 0
        bm.faces.new((v_ctr, r_core[i], r_core[ni])).material_index = 2

    # 2. 7-flap jagged curled blackened Cordura tear collar surrounding golden Kevlar peek
    for k in range(7):
        a0, a1 = 2.0 * math.pi * (k / 7.0) + 0.06, 2.0 * math.pi * ((k + 0.86) / 7.0)
        am = 0.5 * (a0 + a1)
        rb = 0.0108 + 0.0012 * math.sin(k * 2.3)
        rt = 0.0068 + 0.0014 * math.cos(k * 3.1)
        cx = x_surf - (0.0022 + 0.0011 * (k % 2))
        vb0 = bm.verts.new((x_surf - 0.0005, rb * math.cos(a0), rb * math.sin(a0)))
        vb1 = bm.verts.new((x_surf - 0.0005, rb * math.cos(a1), rb * math.sin(a1)))
        vt0 = bm.verts.new((cx, rt * math.cos(a0 + 0.08), rt * math.sin(a0 + 0.08)))
        vt1 = bm.verts.new((cx, rt * math.cos(a1 - 0.08), rt * math.sin(a1 - 0.08)))
        vtm = bm.verts.new((cx - 0.0007, (rt - 0.0012) * math.cos(am), (rt - 0.0012) * math.sin(am)))
        bm.faces.new((vb0, vt0, vtm, vb1)).material_index = 1
        bm.faces.new((vb1, vtm, vt1)).material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("L1_Beat3_EntryRipMark")
    for m in (scorch_mat, lip_mat, kevlar_peek):
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    obj = bpy.data.objects.new("L1_Beat3_EntryRipMark", mesh)
    col.objects.link(obj)
    obj.parent = panel
    obj.visible_shadow = False
    _set_visibility_window(obj, int(C.BEATS["beat3_layers_labels"][0]), int(C.BEATS["beat3_layers_labels"][1]))
    return obj


def _build_police_chest_letters(
    panel: bpy.types.Object,
    width_y: float,
    thickness: float,
    vel_proud: float,
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Mount curved-conformed 3D matte-white `POLICE` lettering (`DejaVuSans-Bold`) on L1."""
    font_db = _load_bold_label_font()
    white_mat = _make_simple_pbr_mat(
        "Mat_Vest_Police_White", (0.86, 0.88, 0.90, 1.0), roughness=0.58, spec=0.22, emission_strength=0.08
    )
    half_y = 0.5 * width_y
    z_center = 0.0715
    objs: list[bpy.types.Object] = []
    for idx, (ch, vy) in enumerate((("P", +0.0365), ("O", +0.0218), ("L", +0.0072), ("I", -0.0044), ("C", -0.0172), ("E", -0.0328))):
        cdata = bpy.data.curves.new(name=f"L1_Vest_PoliceChar_{idx}_{ch}", type="FONT")
        cdata.body = ch
        if font_db is not None:
            cdata.font = font_db
        cdata.align_x = "CENTER"
        cdata.align_y = "CENTER"
        cdata.size = 0.0205
        cdata.extrude = 0.00085
        cdata.bevel_depth = 0.00018
        cdata.bevel_resolution = 2
        cdata.materials.append(white_mat)

        l_obj = bpy.data.objects.new(f"L1_Vest_PoliceChar_{idx}_{ch}", cdata)
        col.objects.link(l_obj)
        l_obj.parent = panel
        x_vel = 0.014 * ((vy / half_y) ** 2) - 0.5 * thickness - vel_proud - 0.0006
        yaw = -0.5 * math.pi - math.atan(0.028 * vy / (half_y * half_y))
        l_obj.location = Vector((x_vel, vy, z_center))
        l_obj.rotation_mode = "XYZ"
        l_obj.rotation_euler = Euler((0.5 * math.pi, 0.0, yaw), "XYZ")
        l_obj.visible_shadow = False
        objs.append(l_obj)
    return objs


def _build_l1_vest_carrier_details(
    panel: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """
    Build parented 3D `POLICE` tactical carrier vest front details on Layer 1 (`L1_OuterFabric`):
      a) Stitched matte-black Cordura SAPI perimeter binding collar.
      b) Sculpted arched shoulder straps with matte-polymer side-release buckles.
      c) Upper MOLLE webbing + 3 sculpted lower tactical MOLLE pouch ridges + buckle clips.
      d) Dark Velcro chest patch bar + curved 3D matte-white `POLICE` lettering.
      e) Matching blackened Beat 3 bullet entry rip mark (`f=295..582`, hidden before Beat 4).
    """
    spec0 = C.LAYER_SPECS[0]
    w_y, h_z, thick = float(spec0["width_y"]), float(spec0["height_z"]), float(spec0["thickness"])
    dmats = _get_vest_detail_materials(mats)
    buckle_mat = _make_simple_pbr_mat("Mat_Vest_Polymer_Buckle", (0.016, 0.018, 0.022, 1.0), 0.36, spec=0.44)
    details: list[bpy.types.Object] = []

    # (a) Perimeter Binding Collar & (b) Shoulder Buckle Straps
    collar = _build_sapi_binding_collar(
        "L1_Vest_BindingCollar", w_y, h_z, thick, 0.0035, 0.0022, 0.0105, 0.0022, 0.0010,
        dmats["binding_black"], dmats["stitch_dark"], col,
    )
    collar.parent = panel
    details.append(collar)

    straps = _build_shoulder_buckle_straps(
        "L1_Vest_ShoulderStraps", w_y, h_z, thick,
        dmats["molle_black"], buckle_mat, dmats["stitch_dark"], col,
    )
    straps.parent = panel
    details.append(straps)

    # (c) Upper Chest MOLLE Webbing + 3 Sculpted Lower Tactical MOLLE Pouch Ridges + Buckles
    bm_molle = bmesh.new()
    collar_inset = 0.0100
    molle_proud = 0.0026

    z_u0, z_u1 = 0.0445, 0.0555
    yu_lim = min(_sapi_max_y_at_z(z_u0, w_y, h_z), _sapi_max_y_at_z(z_u1, w_y, h_z)) - collar_inset
    _add_curved_front_strip(bm_molle, w_y, thick, -yu_lim, +yu_lim, z_u0, z_u1, 0.0006, molle_proud, 0.00055, 14, 0)
    for bt_y in (-0.054, 0.0, +0.054):
        if abs(bt_y) < yu_lim - 0.005:
            _add_curved_front_strip(
                bm_molle, w_y, thick, bt_y - 0.0011, bt_y + 0.0011, z_u0 + 0.0012, z_u1 - 0.0012,
                -0.0020, molle_proud + 0.00055, 0.00025, 2, 1,
            )

    z_m0, z_m1 = -0.0420, -0.0365
    ym_lim = min(_sapi_max_y_at_z(z_m0, w_y, h_z), _sapi_max_y_at_z(z_m1, w_y, h_z)) - collar_inset
    for y_a, y_b in ((-ym_lim, -0.0385), (+0.0385, +ym_lim)):
        _add_curved_front_strip(bm_molle, w_y, thick, y_a, y_b, z_m0, z_m1, 0.0006, molle_proud, 0.00045, 6, 0)

    # 3 Lower Tactical MOLLE Pouches (`z = -0.0955..-0.0442`, clear of central r=0.036m tear zone!)
    for py0, py1 in ((-0.084, -0.033), (-0.026, +0.026), (+0.033, +0.084)):
        yc = 0.5 * (py0 + py1)
        _add_curved_front_strip(bm_molle, w_y, thick, py0, py1, -0.0955, -0.0475, 0.0008, 0.0110, 0.0018, 6, 0)
        _add_curved_front_strip(bm_molle, w_y, thick, py0 + 0.0012, py1 - 0.0012, -0.0565, -0.0442, -0.0080, 0.0132, 0.0012, 6, 0)
        for rz0, rz1 in ((-0.0885, -0.0800), (-0.0725, -0.0640)):
            _add_curved_front_strip(bm_molle, w_y, thick, py0 + 0.0020, py1 - 0.0020, rz0, rz1, -0.0095, 0.0126, 0.0005, 4, 1)
        _add_curved_front_strip(bm_molle, w_y, thick, yc - 0.0062, yc + 0.0062, -0.0700, -0.0545, -0.0105, 0.0154, 0.0008, 3, 2)

    bmesh.ops.recalc_face_normals(bm_molle, faces=bm_molle.faces)
    molle_mesh = bpy.data.meshes.new("L1_Vest_MOLLE_Webbing")
    for m in (dmats["molle_black"], dmats["stitch_dark"], buckle_mat):
        molle_mesh.materials.append(m)
    bm_molle.to_mesh(molle_mesh)
    bm_molle.free()
    for p in molle_mesh.polygons:
        p.use_smooth = True
    molle_obj = bpy.data.objects.new("L1_Vest_MOLLE_Webbing", molle_mesh)
    col.objects.link(molle_obj)
    molle_obj.parent = panel
    details.append(molle_obj)

    # (d) Dark Velcro Chest Patch Bar + Crisp 3D Matte-White `POLICE` Lettering
    bm_vel = bmesh.new()
    zv_lo, zv_hi = 0.056, 0.088
    yv_half = min(0.050, _sapi_max_y_at_z(zv_hi, w_y, h_z) - collar_inset - 0.0035)
    vel_proud = 0.0038
    _add_curved_front_strip(bm_vel, w_y, thick, -yv_half, +yv_half, zv_lo, zv_hi, 0.0005, vel_proud, 0.00075, 12, 0)
    sb_in, sb_w, sb_p = 0.0022, 0.0011, vel_proud + 0.00042
    for sy0, sy1, sz0, sz1, nsy in (
        (-yv_half + sb_in, +yv_half - sb_in, zv_hi - sb_in - sb_w, zv_hi - sb_in, 10),
        (-yv_half + sb_in, +yv_half - sb_in, zv_lo + sb_in, zv_lo + sb_in + sb_w, 10),
        (-yv_half + sb_in, -yv_half + sb_in + sb_w, zv_lo + sb_in, zv_hi - sb_in, 2),
        (+yv_half - sb_in - sb_w, +yv_half - sb_in, zv_lo + sb_in, zv_hi - sb_in, 2),
    ):
        _add_curved_front_strip(bm_vel, w_y, thick, sy0, sy1, sz0, sz1, -0.0030, sb_p, 0.00022, nsy, 1)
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
    details.append(vel_obj)

    details.extend(_build_police_chest_letters(panel, w_y, thick, vel_proud, col))

    s2_0 = int(C.BEATS["beat3_layers_labels"][0])  # 295
    b4b_1 = int(C.SUB_SHOTS["4B_tear_l3"][1])      # 854
    for det_obj in details:
        _set_visibility_window(det_obj, s2_0, b4b_1)

    # (e) Matching Blackened Beat 3 Bullet Entry Rip Mark (strictly `295..582`!)
    details.append(_build_l1_entry_rip_mark(panel, thick, mats, col))
    return details
