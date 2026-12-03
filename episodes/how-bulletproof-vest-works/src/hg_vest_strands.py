"""
hg_vest_strands.py — Frayed Cordura strands, Kevlar 3D overlay cords,
and Kevlar perimeter binding for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

import vest_contract as C
from hg_vest_collar import _build_sapi_binding_collar
from hg_vest_mats import _get_vest_detail_materials
from hg_vest_panels import _sapi_max_y_at_z, _sapi_z_bounds_at_y


def _build_frayed_strands(
    name: str,
    mat: bpy.types.Material,
    n_strands: int,
    seed: int,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create 3D frayed fiber/yarn tufts bursting around a torn bullet hole (scales 0->1 on tear)."""
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.00080
    curve_data.bevel_resolution = 2
    curve_data.materials.append(mat)

    for i in range(n_strands):
        ang = 2.0 * math.pi * (i / n_strands) + 0.31 * math.sin(i * 2.7 + seed)
        r0 = 0.0165 + 0.003 * math.cos(i * 1.9 + seed)
        L = 0.018 + 0.012 * (0.5 + 0.5 * math.sin(i * 3.1 + seed))
        curl = 0.0055 * math.cos(i * 4.3 + seed)

        sp = curve_data.splines.new("POLY")
        sp.points.add(3)
        pts = [
            (0.0, r0 * math.cos(ang), r0 * math.sin(ang), 1.0),
            (0.38 * L, (r0 + 0.0035) * math.cos(ang), (r0 + 0.0035) * math.sin(ang), 0.9),
            (0.76 * L, (r0 + 0.008) * math.cos(ang + 0.14), (r0 + 0.008) * math.sin(ang + 0.14) + curl, 0.55),
            (1.05 * L, (r0 + 0.012) * math.cos(ang + 0.25), (r0 + 0.012) * math.sin(ang + 0.25) + curl * 1.5, 0.18),
        ]
        for k, (px, py, pz, rad_k) in enumerate(pts):
            sp.points[k].co = (px, py, pz, 1.0)
            sp.points[k].radius = rad_k

    obj = bpy.data.objects.new(name, curve_data)
    col.objects.link(obj)
    return obj




def _build_kevlar_net_overlay_cords(
    parent_panel: bpy.types.Object,
    mat: bpy.types.Material,
    width_y: float,
    height_z: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Overlay real 3D warp & weft braided Kevlar cords across Layer 5 (Catch Mesh), clipped
    precisely to the ergonomic SAPI bulletproof vest chest-plate octagon silhouette with matching
    `Net_Stretch` Shape Key so every thread stretches like a net cone inside the vest outline!
    """
    bm = bmesh.new()
    n_lines = 13
    n_pts = 32
    w_in = width_y * 0.94
    h_in = height_z * 0.94
    half_y = 0.5 * w_in
    half_z = 0.5 * h_in
    half_r = 0.00068

    def _add_cord(pts_3d: list[Vector]) -> None:
        prev_ring = None
        for idx_p, p in enumerate(pts_3d):
            if idx_p < len(pts_3d) - 1:
                tang = (pts_3d[idx_p + 1] - p).normalized()
            else:
                tang = (p - pts_3d[idx_p - 1]).normalized()
            n1 = Vector((1.0, 0.0, 0.0))
            n2 = tang.cross(n1).normalized()
            ring = [
                bm.verts.new(p + n1 * half_r),
                bm.verts.new(p + n2 * half_r),
                bm.verts.new(p - n1 * half_r),
                bm.verts.new(p - n2 * half_r),
            ]
            if prev_ring is not None:
                for k in range(4):
                    nk = (k + 1) % 4
                    bm.faces.new((prev_ring[k], ring[k], ring[nk], prev_ring[nk]))
            prev_ring = ring

    for i in range(n_lines):
        t = -1.0 + 2.0 * (i / (n_lines - 1))

        # Vertical warp cord clipped cleanly to SAPI shoulder & waist bevels
        vy = t * half_y
        z_lo, z_hi = _sapi_z_bounds_at_y(vy, w_in, h_in)
        if z_hi - z_lo > 0.012:
            vx_base = 0.014 * ((vy / (0.5 * width_y)) ** 2) - 0.0032
            pts_v = [Vector((vx_base, vy, C.lerp(z_lo, z_hi, k / float(n_pts - 1)))) for k in range(n_pts)]
            _add_cord(pts_v)

        # Horizontal weft cord clipped cleanly to exact SAPI row width at vz
        vz = t * half_z
        row_hy = _sapi_max_y_at_z(vz, w_in, h_in)
        if row_hy > 0.012:
            pts_h = []
            for k in range(n_pts):
                yy = -row_hy + 2.0 * row_hy * (k / float(n_pts - 1))
                xx = 0.014 * ((yy / (0.5 * width_y)) ** 2) - 0.0035
                pts_h.append(Vector((xx, yy, vz)))
            _add_cord(pts_h)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("L5_KevlarNet_3DCords")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("L5_KevlarNet_3DCords", mesh)
    col.objects.link(obj)
    obj.parent = parent_panel

    sk_b = obj.shape_key_add(name="Basis", from_mix=False)
    sk_s = obj.shape_key_add(name="Net_Stretch", from_mix=False)
    cone_r = 0.092
    for idx, v in enumerate(mesh.vertices):
        co = v.co.copy()
        r = math.hypot(co.y, co.z)
        ang = math.atan2(co.z, co.y)
        if r < cone_r:
            u = 1.0 - (r / cone_r)
            dx = 0.046 * (u ** 1.65) * (1.0 + 0.07 * math.cos(4.0 * ang) * math.sin(u * math.pi))
            radial_pull = 1.0 - 0.18 * (u * (1.0 - 0.55 * u))
            sk_s.data[idx].co = Vector((co.x + dx, co.y * radial_pull, co.z * radial_pull))
        else:
            sk_s.data[idx].co = co
    sk_b.value = 1.0
    sk_s.value = 0.0
    return obj




def _build_kevlar_perimeter_binding(
    panel: bpy.types.Object,
    layer_key: str,
    width_y: float,
    height_z: float,
    thickness: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """
    Add a thin stitched dark-bronze & golden aramid perimeter binding frame around the SAPI octagon
    rim of Layers 2-4 (`L2_Kevlar1`, `L3_Kevlar2`, `L4_Kevlar3`) so every sheet reads as a real
    manufactured ballistic Kevlar panel with crisp silhouette separation.
    """
    dmats = _get_vest_detail_materials(mats)
    frame = _build_sapi_binding_collar(
        name=f"{layer_key}_PerimeterBinding",
        width_y=width_y,
        height_z=height_z,
        thickness=thickness,
        front_proud=0.0016,
        back_proud=0.0014,
        band_w=0.0075,
        out_ext=0.0014,
        chamfer=0.00050,
        binding_mat=dmats["kevlar_binding"],
        stitch_mat=dmats["kevlar_stitch"],
        col=col,
    )
    frame.parent = panel
    frame.location = Vector((0.0, 0.0, 0.0))
    return frame


