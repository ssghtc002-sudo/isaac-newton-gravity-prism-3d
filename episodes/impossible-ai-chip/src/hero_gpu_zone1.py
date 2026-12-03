"""
hero_gpu_zone1.py — Zone 1 (`X = -0.34 m`) Blendkit RTX 3090 PCB, `814 mm²`
Iridescent Silicon Die & Golden Nano-Grid, 3-Fan Brushed Cooler, Phillips
Screwdriver + Arcing M2 Screw & Digital Caliper (`<= 310` lines).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import chip_contract as C  # noqa: E402
from diorama_utils import (  # noqa: E402
    _get_or_make_mat,
    _make_beveled_box,
    _make_beveled_cylinder,
    _make_embossed_text,
    _make_empty,
    _normalize_hierarchy_to_box,
    _set_hierarchy_vis_windows,
    _world_bbox,
)


def _strip_giant_meshes(root_obj: Any, limit_m: float = 18.0) -> None:
    bpy.context.view_layer.update()
    for o in list(getattr(root_obj, "children_recursive", ())):
        if o.type == "MESH" and max(o.dimensions.x, o.dimensions.y) > limit_m:
            bpy.data.objects.remove(o, do_unlink=True)


def build_zone1_gpu(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
    font_data: Any,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    gx, gy = C.GPU_CENTER_XY
    pcb_base_z = C.MAT_TOP_Z + 0.008

    mat_pcb = _get_or_make_mat(mats, ("pcb_green", "gpu_pcb"), "Chip_GPU_PCB_Emerald", (0.04, 0.16, 0.11), 0.08, 0.34, 0.35)
    mat_vram = _get_or_make_mat(mats, ("vram_package", "vram_epoxy"), "Chip_VRAM_Epoxy", (0.055, 0.058, 0.064), 0.05, 0.40)
    mat_gold = _get_or_make_mat(mats, ("gold_contacts", "brass_weight"), "Chip_Gold_Contacts", (0.95, 0.76, 0.38), 1.0, 0.16)
    mat_nanogrid = _get_or_make_mat(
        mats, ("silicon_nanogrid",), "Chip_Silicon_NanoGrid_Gold", (0.98, 0.80, 0.36), 0.95, 0.14,
        emission_srgb=(1.0, 0.76, 0.28), emission_strength=1.65,
    )
    mat_silicon = _get_or_make_mat(mats, ("silicon_die",), "Chip_Hero_Silicon_Die", (0.24, 0.34, 0.56), 0.96, 0.035, 1.0, ior=3.88)
    mat_alu_dark = _get_or_make_mat(mats, ("anodized_gunmetal",), "Chip_Anodized_Gunmetal", (0.16, 0.175, 0.20), 0.92, 0.24, 0.20)
    mat_alu_silver = _get_or_make_mat(mats, ("anodized_silver",), "Chip_Brushed_Aluminum", (0.76, 0.78, 0.81), 0.95, 0.20)
    mat_copper = _get_or_make_mat(mats, ("copper_heatpipe",), "Chip_Copper_Heatpipe", (0.88, 0.48, 0.30), 1.0, 0.18)
    mat_red_trim = _get_or_make_mat(mats, ("cooler_red_trim",), "Chip_Cooler_Red_Accent", (0.82, 0.11, 0.13), 0.78, 0.22, 0.65)
    mat_lcd_bg = _get_or_make_mat(mats, ("caliper_lcd_bg",), "Chip_Caliper_LCD_BG", (0.14, 0.22, 0.18), 0.05, 0.18, 0.80)
    mat_lcd_txt = _get_or_make_mat(
        mats, ("caliper_lcd_text",), "Chip_Caliper_LCD_Digits", (0.72, 0.98, 0.84), 0.1, 0.25,
        emission_srgb=(0.55, 0.96, 0.76), emission_strength=1.35,
    )

    out["gpu_root"] = local_roots.get("gpu") or _make_empty("Root_Zone1_GPU", col, (gx, gy, C.MAT_TOP_Z))

    # 1. Standoffs + Real Blendkit RTX 3090 PCB + Emerald Substrate + 10 GDDR6X VRAM + Gold PCIe Fingers
    for sx_o in (-0.112, 0.112):
        for sy_o in (-0.046, 0.046):
            _make_beveled_cylinder(f"GPU_Standoff_{sx_o:+.2f}_{sy_o:+.2f}", col, 0.0045, 0.008, mat_vram, 24, (gx + sx_o, gy + sy_o, C.MAT_TOP_Z), origin_bottom=True)

    pcb_loaded = None
    try:
        pcb_loaded = cc0.load_blendkit_model(C.ASSET_IDS["gpu_pcb_blendkit"], root_name="Zone1_Blendkit_RTX3090_PCB", collection=col, target_max_dim_m=None, ground_z0=False)
        _strip_giant_meshes(pcb_loaded)
        _normalize_hierarchy_to_box(pcb_loaded, (0.260, 0.115, 0.012), center_xy=(gx, gy), bottom_z=pcb_base_z, uniform_fit=True, align_longest_to_x=True)
        mn_p, mx_p = _world_bbox(pcb_loaded)
        if mx_p.z > C.GPU_DIE_WORLD[2] - 0.0012:
            pcb_loaded.scale.z *= min(1.0, max(0.35, (C.GPU_PCB_Z - pcb_base_z) / max(mx_p.z - mn_p.z, 1e-4)))
            mn_p2, _ = _world_bbox(pcb_loaded)
            pcb_loaded.location.z += pcb_base_z - mn_p2.z
            bpy.context.view_layer.update()
    except Exception as exc:  # noqa: BLE001
        print(f"[Zone1GPU] Blendkit PCB fallback activated: {exc}", flush=True)

    pcb_board = _make_beveled_box("GPU_Emerald_PCB_Board", col, (0.260, 0.115, 0.0032), mat_pcb, (gx, gy, C.GPU_PCB_Z - 0.0030), bevel_w=0.0008, origin_bottom=True)
    out["gpu_pcb"] = pcb_loaded or pcb_board

    _make_beveled_box("GPU_PCIe_Tab", col, (0.088, 0.009, 0.0022), mat_pcb, (gx - 0.032, gy - 0.060, C.GPU_PCB_Z - 0.0025), bevel_w=0.0005, origin_bottom=True)
    for fi in range(28):
        _make_beveled_box(f"GPU_PCIe_GoldFinger_{fi:02d}", col, (0.0017, 0.0072, 0.0025), mat_gold, (gx - 0.072 + fi * 0.00285, gy - 0.0605, C.GPU_PCB_Z - 0.0026), bevel_w=0.0002, origin_bottom=True)

    sub_z = C.GPU_PCB_Z + 0.0002
    _make_beveled_box("GPU_Organic_Substrate", col, (0.052, 0.052, 0.0026), mat_pcb, (gx, gy, sub_z), bevel_w=0.0007, origin_bottom=True)
    for b_nm, b_dims, b_off in (
        ("N", (0.051, 0.0042, 0.0012), (0.0, 0.023, 0.0026)),
        ("S", (0.051, 0.0042, 0.0012), (0.0, -0.023, 0.0026)),
        ("E", (0.0042, 0.042, 0.0012), (0.023, 0.0, 0.0026)),
        ("W", (0.0042, 0.042, 0.0012), (-0.023, 0.0, 0.0026)),
    ):
        _make_beveled_box(f"GPU_Stiffener_{b_nm}", col, b_dims, mat_alu_silver, (gx + b_off[0], gy + b_off[1], sub_z + b_off[2]), bevel_w=0.0003, origin_bottom=True)

    for ci in range(8):
        off = -0.014 + ci * 0.0040
        for tag, cx_o, cy_o, rz in (("T", off, 0.0175, 0.0), ("B", off, -0.0175, 0.0), ("L", -0.0175, off, 90.0), ("R", 0.0175, off, 90.0)):
            _make_beveled_box(f"GPU_SMD_{tag}_{ci:02d}", col, (0.0020, 0.0011, 0.0010), mat_gold, (gx + cx_o, gy + cy_o, sub_z + 0.0026), rot_deg=(0.0, 0.0, rz), bevel_w=0.0002, origin_bottom=True)

    vram_offsets = ((-0.038, -0.022), (-0.038, -0.007), (-0.038, 0.008), (-0.038, 0.023), (0.038, -0.022), (0.038, -0.007), (0.038, 0.008), (0.038, 0.023), (-0.010, 0.037), (0.010, 0.037))
    for vi, (vx, vy) in enumerate(vram_offsets):
        _make_beveled_box(f"GPU_GDDR6X_VRAM_{vi:02d}", col, (0.0125, 0.0135, 0.0022), mat_vram, (gx + vx, gy + vy, sub_z), bevel_w=0.0004, origin_bottom=True)
    for pi in range(8):
        py_v = -0.042 + pi * 0.012
        _make_beveled_box(f"GPU_VRM_L_{pi:02d}", col, (0.0085, 0.0085, 0.0048), mat_alu_dark, (gx - 0.068, gy + py_v, sub_z), bevel_w=0.0006, origin_bottom=True)
        _make_beveled_box(f"GPU_VRM_R_{pi:02d}", col, (0.0085, 0.0085, 0.0048), mat_alu_dark, (gx + 0.068, gy + py_v, sub_z), bevel_w=0.0006, origin_bottom=True)
    for cap_i in range(6):
        _make_beveled_cylinder(f"GPU_SolidCap_{cap_i:02d}", col, 0.0032, 0.0062, mat_alu_silver, 24, (gx + 0.086, gy - 0.035 + cap_i * 0.014, sub_z), origin_bottom=True)

    # 2. Hero `814 mm²` Iridescent Silicon Die & Golden Tensor-Core Nano-Grid
    dx, dy, dz = C.GPU_DIE_WORLD
    out["silicon_die"] = _make_beveled_box("Hero_Silicon_Die_814mm2", col, (0.0285, 0.0285, 0.0018), mat_silicon, (dx, dy, dz - 0.0009), bevel_w=0.00025, bevel_segs=3, origin_bottom=True)

    bm_grid = bmesh.new()
    die_top_z = dz + 0.00092
    for spine_y in (-0.0011, 0.0011):
        ret = bmesh.ops.create_cube(bm_grid, size=1.0)
        for v in ret["verts"]:
            v.co = Vector((dx + v.co.x * 0.0256, dy + spine_y + v.co.y * 0.00085, die_top_z + (v.co.z + 0.5) * 0.00014))
    for ix in range(12):
        bx_g = dx - 0.0121 + ix * 0.0022
        for iy in range(12):
            by_g = dy - 0.0124 + iy * 0.00225
            if abs(by_g - dy) < 0.0020:
                continue
            ret = bmesh.ops.create_cube(bm_grid, size=1.0)
            bw, bz_g = (0.00165 if (ix + iy) % 3 != 0 else 0.00145), 0.00012 + 0.00005 * ((ix * 3 + iy) % 3)
            for v in ret["verts"]:
                v.co = Vector((bx_g + v.co.x * bw, by_g + v.co.y * 0.00155, die_top_z + (v.co.z + 0.5) * bz_g))
    mesh_grid = bpy.data.meshes.new("Hero_Silicon_Die_NanoGrid_Mesh")
    mesh_grid.materials.append(mat_nanogrid)
    bm_grid.to_mesh(mesh_grid)
    bm_grid.free()
    nanogrid_obj = bpy.data.objects.new("Hero_Silicon_Die_NanoGrid", mesh_grid)
    col.objects.link(nanogrid_obj)
    out["silicon_nanogrid"] = nanogrid_obj

    # 3. 3-Fan Brushed Anodized Cooler (`C.gpu_cooler_lift_z_at`, visible `1..80` & `1651..1800`)
    cooler_root = _make_empty("Zone1_GPU_Cooler_Root", col, (gx, gy, C.GPU_PCB_Z + C.gpu_cooler_lift_z_at(1)))
    out["gpu_cooler"] = cooler_root
    _make_beveled_box("GPU_Cooler_FinStack_Base", col, (0.252, 0.106, 0.015), mat_alu_silver, (0.0, 0.0, 0.003), bevel_w=0.0008, parent=cooler_root, origin_bottom=True)

    bm_fins = bmesh.new()
    for fin_i in range(38):
        fx = -0.122 + fin_i * 0.0066
        for v in bmesh.ops.create_cube(bm_fins, size=1.0)["verts"]:
            v.co = Vector((fx + v.co.x * 0.0014, v.co.y * 0.112, 0.011 + v.co.z * 0.015))
    m_fins = bpy.data.meshes.new("GPU_Cooler_Fins_Mesh")
    m_fins.materials.append(mat_alu_silver)
    bm_fins.to_mesh(m_fins)
    bm_fins.free()
    fins_obj = bpy.data.objects.new("GPU_Cooler_Fins", m_fins)
    fins_obj.parent = cooler_root
    col.objects.link(fins_obj)

    for hp_i, hp_y in enumerate((-0.034, -0.012, 0.012, 0.034)):
        _make_beveled_cylinder(f"GPU_Cooler_Heatpipe_{hp_i}", col, 0.0030, 0.258, mat_copper, 20, (0.0, hp_y, 0.0075), rot_deg=(0.0, 90.0, 0.0), parent=cooler_root)
    for sy_r in (-0.053, 0.053):
        _make_beveled_box(f"GPU_Cooler_Rail_{sy_r:+.3f}", col, (0.265, 0.012, 0.014), mat_alu_dark, (0.0, sy_r, 0.018), bevel_w=0.0012, parent=cooler_root, origin_bottom=True)
        _make_beveled_box(f"GPU_Cooler_RedTrim_{sy_r:+.3f}", col, (0.258, 0.0034, 0.0036), mat_red_trim, (0.0, sy_r * 1.07, 0.025), bevel_w=0.0006, parent=cooler_root, origin_bottom=True)
    for sx_c in (-0.126, 0.126):
        _make_beveled_box(f"GPU_Cooler_EndCap_{sx_c:+.3f}", col, (0.013, 0.118, 0.014), mat_alu_dark, (sx_c, 0.0, 0.018), bevel_w=0.0012, parent=cooler_root, origin_bottom=True)

    fan_hubs: list[bpy.types.Object] = []
    for fan_idx, fan_x in enumerate((-0.084, 0.0, 0.084)):
        bm_ring = bmesh.new()
        bmesh.ops.create_circle(bm_ring, cap_ends=False, radius=0.043, segments=40)
        ext = bmesh.ops.extrude_edge_only(bm_ring, edges=bm_ring.edges[:])
        for v in [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]:
            v.co.x *= 1.11
            v.co.y *= 1.11
        bmesh.ops.solidify(bm_ring, geom=bm_ring.faces[:], thickness=0.009)
        for v in bm_ring.verts:
            v.co.x += fan_x
            v.co.z += 0.022
        for f in bm_ring.faces:
            f.smooth = True
        m_ring = bpy.data.meshes.new(f"GPU_FanBezel_{fan_idx}_Mesh")
        m_ring.materials.append(mat_alu_dark)
        bm_ring.to_mesh(m_ring)
        bm_ring.free()
        o_ring = bpy.data.objects.new(f"GPU_FanBezel_{fan_idx}", m_ring)
        o_ring.parent = cooler_root
        col.objects.link(o_ring)

        fan_hub = _make_beveled_cylinder(f"GPU_FanHub_{fan_idx}", col, 0.013, 0.007, mat_alu_dark, 28, (fan_x, 0.0, 0.025), parent=cooler_root)
        _make_beveled_cylinder(f"GPU_FanBadge_{fan_idx}", col, 0.0075, 0.0012, mat_red_trim if fan_idx == 1 else mat_alu_silver, 24, (0.0, 0.0, 0.004), parent=fan_hub)
        bm_bl = bmesh.new()
        for bi in range(9):
            m_rot = Matrix.Rotation(bi * (2.0 * math.pi / 9.0), 4, "Z") @ Matrix.Translation((0.0245, 0.0, 0.0)) @ Matrix.Rotation(math.radians(28.0), 4, "X")
            for v in bmesh.ops.create_cube(bm_bl, size=1.0)["verts"]:
                v.co = m_rot @ Vector((v.co.x * 0.025, v.co.y * 0.011, v.co.z * 0.0013))
        m_bl = bpy.data.meshes.new(f"GPU_FanBlades_{fan_idx}_Mesh")
        m_bl.materials.append(mat_vram)
        bm_bl.to_mesh(m_bl)
        bm_bl.free()
        o_bl = bpy.data.objects.new(f"GPU_FanBlades_{fan_idx}", m_bl)
        o_bl.parent = fan_hub
        col.objects.link(o_bl)
        fan_hubs.append(fan_hub)

    cooler_frames = sorted(set([1, 80, 81, 1650, 1651, 1752, C.TOTAL_FRAMES] + list(range(1, 81, 3)) + list(range(1651, C.TOTAL_FRAMES + 1, 3))))
    for fr in cooler_frames:
        u = C._smoothstep(12.0, 76.0, float(fr)) if 1 < fr <= 80 else ((1.0 - C._smoothstep(1655.0, 1785.0, float(fr))) if 1651 <= fr < C.TOTAL_FRAMES else 0.0)
        cooler_root.location = (gx, gy + 0.024 * u, C.GPU_PCB_Z + C.gpu_cooler_lift_z_at(fr))
        cooler_root.rotation_euler = (math.radians(-6.0 * u), 0.0, 0.0)
        cooler_root.keyframe_insert("location", frame=fr)
        cooler_root.keyframe_insert("rotation_euler", frame=fr)
        for fi_idx, fh in enumerate(fan_hubs):
            fh.rotation_euler = (0.0, 0.0, math.radians((fr - 1) * 0.8 * (1 if fi_idx != 1 else -1)))
            fh.keyframe_insert("rotation_euler", frame=fr)
    _set_hierarchy_vis_windows(cooler_root, [(1, 80), (1651, C.TOTAL_FRAMES)])

    # 4. Spinning Phillips Screwdriver & Arcing M2 Screw (`C.SCREW_BIN_WORLD`)
    bx, by, bz = C.SCREW_BIN_WORLD
    screw_start, screw_end = (-0.235, -0.045, C.GPU_PCB_Z + 0.022), (bx + 0.002, by + 0.001, bz + 0.0055)
    m2_screw = _make_empty("Zone1_Hero_M2_Screw", col, screw_start)
    _make_beveled_cylinder("Hero_M2_Shaft", col, 0.0013, 0.0055, mat_alu_silver, 20, (0.0, 0.0, 0.0), parent=m2_screw, origin_bottom=True)
    _make_beveled_cylinder("Hero_M2_Head", col, 0.0028, 0.0018, mat_alu_silver, 24, (0.0, 0.0, 0.0055), parent=m2_screw, origin_bottom=True)
    _make_beveled_box("Hero_M2_SlotX", col, (0.0036, 0.0006, 0.0006), mat_vram, (0.0, 0.0, 0.0072), bevel_w=0.0001, parent=m2_screw)
    _make_beveled_box("Hero_M2_SlotY", col, (0.0006, 0.0036, 0.0006), mat_vram, (0.0, 0.0, 0.0072), bevel_w=0.0001, parent=m2_screw)
    out["m2_screw"] = m2_screw

    driver_pivot = _make_empty("Zone1_Screwdriver_TipPivot", col, (screw_start[0], screw_start[1], screw_start[2] + 0.0075))
    out["screwdriver"] = driver_pivot
    try:
        drv = cc0.load_blendkit_model(C.ASSET_IDS["screwdriver_blendkit"], root_name="Zone1_Blendkit_Screwdriver", collection=col, target_max_dim_m=0.175, ground_z0=False)
        _strip_giant_meshes(drv)
        mn_d, mx_d = _world_bbox(drv)
        dd = mx_d - mn_d
        if dd.x >= dd.y and dd.x >= dd.z:
            drv.rotation_euler = (0.0, math.radians(90.0), 0.0)
        elif dd.y >= dd.x and dd.y >= dd.z:
            drv.rotation_euler = (math.radians(-90.0), 0.0, 0.0)
        mn_d, mx_d = _world_bbox(drv)
        drv.parent = driver_pivot
        drv.matrix_parent_inverse = Matrix.Identity(4)
        drv.location = (-0.5 * (mn_d.x + mx_d.x), -0.5 * (mn_d.y + mx_d.y), -mn_d.z)
        bpy.context.view_layer.update()
    except Exception as exc:  # noqa: BLE001
        print(f"[Zone1GPU] Blendkit Screwdriver fallback activated: {exc}", flush=True)
        _make_beveled_cylinder("Driver_Shaft", col, 0.0022, 0.075, mat_alu_silver, 20, (0.0, 0.0, 0.004), parent=driver_pivot, origin_bottom=True)
        _make_beveled_cylinder("Driver_TipCone", col, 0.0009, 0.004, mat_alu_dark, 16, (0.0, 0.0, 0.0), parent=driver_pivot, origin_bottom=True, r_top_scale=2.4)
        _make_beveled_cylinder("Driver_Handle", col, 0.0115, 0.088, mat_red_trim, 24, (0.0, 0.0, 0.079), bevel_w=0.0025, parent=driver_pivot, origin_bottom=True)
        _make_beveled_cylinder("Driver_Collar", col, 0.0125, 0.012, mat_vram, 24, (0.0, 0.0, 0.079), parent=driver_pivot, origin_bottom=True)

    for fr in sorted(set([1, 18, 52, 80, 1751, C.TOTAL_FRAMES] + list(range(1, 81, 2)) + list(range(1751, C.TOTAL_FRAMES + 1, 2)))):
        if fr <= 18:
            u_un = C._smoothstep(1.0, 18.0, float(fr))
            s_loc = (screw_start[0], screw_start[1], screw_start[2] + 0.012 * u_un)
            s_pitch, s_spin = 0.0, -720.0 * u_un
            d_loc, d_spin = (s_loc[0], s_loc[1], s_loc[2] + 0.0075), -720.0 * u_un
        elif fr <= 80:
            u_arc = C._smoothstep(18.0, 52.0, float(fr))
            arc_h = (0.068 * math.sin(math.pi * u_arc)) if fr <= 52 else 0.0
            s_loc = (C._lerp(screw_start[0], screw_end[0], u_arc), C._lerp(screw_start[1], screw_end[1], u_arc), C._lerp(screw_start[2] + 0.012, screw_end[2], u_arc) + arc_h)
            s_pitch, s_spin = 180.0 * u_arc, -720.0 - 360.0 * u_arc
            u_dl = C._smoothstep(18.0, 68.0, float(fr))
            d_loc, d_spin = (screw_start[0] + 0.035 * u_dl, screw_start[1] + 0.015 * u_dl, screw_start[2] + 0.0195 + 0.145 * u_dl), -720.0 - 180.0 * u_dl
        else:
            u_ret = C._smoothstep(1751.0, float(C.TOTAL_FRAMES), float(fr))
            s_loc = (screw_start[0], screw_start[1], C._lerp(screw_start[2] + 0.025, screw_start[2], u_ret))
            s_pitch, s_spin = 0.0, C._lerp(-360.0, 0.0, u_ret)
            d_loc = (C._lerp(screw_start[0] + 0.040, screw_start[0], u_ret), C._lerp(screw_start[1] + 0.015, screw_start[1], u_ret), C._lerp(screw_start[2] + 0.140, screw_start[2] + 0.0075, u_ret))
            d_spin = C._lerp(-360.0, 0.0, u_ret)
        m2_screw.location, m2_screw.rotation_euler = s_loc, (math.radians(s_pitch), 0.0, math.radians(s_spin))
        m2_screw.keyframe_insert("location", frame=fr)
        m2_screw.keyframe_insert("rotation_euler", frame=fr)
        driver_pivot.location, driver_pivot.rotation_euler = d_loc, (0.0, 0.0, math.radians(d_spin))
        driver_pivot.keyframe_insert("location", frame=fr)
        driver_pivot.keyframe_insert("rotation_euler", frame=fr)
    _set_hierarchy_vis_windows(driver_pivot, [(1, 80), (1751, C.TOTAL_FRAMES)])
    _set_hierarchy_vis_windows(m2_screw, [(1, 80), (1751, C.TOTAL_FRAMES)])

    # 5. Digital Caliper (`"814 mm²"` Readout, Visible `81..192`)
    caliper_root = _make_empty("Zone1_DigitalCaliper_Root", col, (dx, dy, dz))
    out["digital_caliper"] = caliper_root
    try:
        cal_loaded = cc0.load_blendkit_model(C.ASSET_IDS["caliper_blendkit"], root_name="Zone1_Blendkit_DigitalCaliper", collection=col, target_max_dim_m=None, ground_z0=False)
        _strip_giant_meshes(cal_loaded)
        _normalize_hierarchy_to_box(cal_loaded, (0.165, 0.055, 0.012), center_xy=(dx + 0.032, dy + 0.022), bottom_z=dz - 0.001, uniform_fit=True, align_longest_to_x=True)
        cal_loaded.parent = caliper_root
        cal_loaded.matrix_parent_inverse = caliper_root.matrix_world.inverted()
    except Exception as exc:  # noqa: BLE001
        print(f"[Zone1GPU] Blendkit Caliper fallback activated: {exc}", flush=True)

    _make_beveled_box("Caliper_ScaleBeam", col, (0.145, 0.013, 0.0032), mat_alu_silver, (0.048, 0.028, 0.0025), bevel_w=0.0005, parent=caliper_root)
    _make_beveled_box("Caliper_FixedJaw_Left", col, (0.0065, 0.044, 0.0034), mat_alu_silver, (-0.0178, 0.010, 0.0018), bevel_w=0.0005, parent=caliper_root)
    caliper_slider = _make_empty("Caliper_SlidingCarriage", col, (0.018, 0.0, 0.0), parent=caliper_root)
    _make_beveled_box("Caliper_SlidingJaw_Right", col, (0.0065, 0.044, 0.0034), mat_alu_silver, (0.0178, 0.010, 0.0018), bevel_w=0.0005, parent=caliper_slider)
    lcd_housing = _make_beveled_box("Caliper_LCD_Housing", col, (0.048, 0.021, 0.0085), mat_vram, (0.032, 0.027, 0.0068), rot_deg=(-32.0, 0.0, 0.0), bevel_w=0.0010, parent=caliper_slider)
    _make_beveled_box("Caliper_LCD_Window", col, (0.039, 0.0125, 0.0012), mat_lcd_bg, (0.0, -0.001, 0.0042), bevel_w=0.0003, parent=lcd_housing)
    _make_embossed_text("Caliper_LCD_Readout_814mm2", col, "814 mm²", 0.0074, 0.00045, mat_lcd_txt, (0.0, -0.001, 0.0050), (0.0, 0.0, 0.0), lcd_housing, font_data)
    _make_beveled_cylinder("Caliper_LockScrew", col, 0.0028, 0.0055, mat_gold, 20, (0.032, 0.036, 0.012), rot_deg=(-32.0, 0.0, 0.0), parent=caliper_slider)

    for fr in range(81, 193, 2):
        caliper_slider.location = (0.022 * (1.0 - C._smoothstep(81.0, 108.0, float(fr))), 0.0, 0.0)
        caliper_slider.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(caliper_root, [(81, 192)])
    return out
