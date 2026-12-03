"""
hero_cuda_zone3.py — Zone 3 (`X = +0.34 m`, Beat 5 `f=1351..1760`) Compact
`quartz_sand` Mound (`r=0.042 m, h=0.022 m`) + Dead Silicon Wafer, Anodized
Green `SINCE 2006` Sled (`0.24 × 0.13 × 0.014 m`), Precision Machined Steel
I-Beam Railway Tracks & Sleepers, and 6 Color-Coded AI Cargo Blocks with
Dark High-Contrast Embossed Labels (`<= 240` lines).
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import chip_contract as C  # noqa: E402
from diorama_utils import (  # noqa: E402
    _get_or_make_mat,
    _make_beveled_box,
    _make_beveled_cylinder,
    _make_embossed_text,
    _make_empty,
    _make_uv_sphere,
    _set_hierarchy_vis_windows,
)


def build_zone3_cuda(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
    font_data: Any,
) -> dict[str, Any]:
    out: dict[str, Any] = {}

    mat_sand = _get_or_make_mat(mats, ("quartz_sand",), "Chip_Sparkling_Quartz_Sand", (0.86, 0.79, 0.65), 0.04, 0.58, 0.25)
    mat_wafer_dead = _get_or_make_mat(mats, ("silicon_die_unpowered",), "Chip_Dead_Silicon_Wafer", (0.24, 0.27, 0.32), 0.88, 0.16, 0.30)
    mat_cuda_green = _get_or_make_mat(mats, ("cuda_green",), "Chip_Anodized_NVIDIA_Green", (0.46, 0.72, 0.04), 0.82, 0.22, 0.45)
    mat_steel_rail = _get_or_make_mat(mats, ("anodized_silver", "brushed_steel"), "Chip_CUDA_Steel_Rail", (0.74, 0.77, 0.80), 0.96, 0.18)
    mat_sleeper = _get_or_make_mat(mats, ("vram_package",), "Chip_CUDA_Dark_Sleeper", (0.12, 0.11, 0.10), 0.06, 0.58)
    mat_ink_dark = _get_or_make_mat(mats, ("label_ink_dark",), "Chip_Label_Ink_Dark", (0.04, 0.05, 0.06), 0.12, 0.30, 0.25)
    mat_letter_bright = _get_or_make_mat(mats, ("label_metal_bright", "anodized_silver"), "Chip_Embossed_Silver_Lettering", (0.95, 0.96, 0.98), 0.80, 0.18)

    # 1. Compact `quartz_sand` Mound (`r = 0.042 m, h = 0.022 m`) + Dead Silicon Wafer (`f=1355..1760`)
    sx, sy, sz = C.SAND_PILE_CENTER
    sand_root = local_roots.get("sand") or _make_empty("Zone3_QuartzSand_Root", col, (sx, sy, sz))
    sand_root.hide_render = sand_root.hide_viewport = False
    out["quartz_sand"] = sand_root

    bm_sand = bmesh.new()
    rng_s = random.Random(1355)
    n_sr, n_ss = 12, 40
    s_rings: list[list[bmesh.types.BMVert]] = []
    tip_v = bm_sand.verts.new((0.0, 0.0, 0.022))
    for ri in range(1, n_sr + 1):
        u = ri / float(n_sr)
        rr = 0.042 * u * (1.0 + 0.05 * math.sin(u * 9.0))
        zz = max(0.0, 0.022 * ((1.0 - u) ** 1.35) + (0.0007 * rng_s.uniform(-1.0, 1.0) if ri < n_sr else 0.0))
        row: list[bmesh.types.BMVert] = []
        for si in range(n_ss):
            ang = si * (2.0 * math.pi / n_ss)
            wob = 1.0 + (0.05 * math.sin(ang * 5.0 + u * 4.0) if ri < n_sr else 0.025 * math.cos(ang * 3.0))
            row.append(bm_sand.verts.new((rr * wob * math.cos(ang), rr * wob * math.sin(ang), 0.0 if ri == n_sr else zz)))
        s_rings.append(row)
    for si in range(n_ss):
        sn = (si + 1) % n_ss
        bm_sand.faces.new((tip_v, s_rings[0][sn], s_rings[0][si]))
    for ri in range(n_sr - 1):
        for si in range(n_ss):
            sn = (si + 1) % n_ss
            bm_sand.faces.new((s_rings[ri][si], s_rings[ri][sn], s_rings[ri + 1][sn], s_rings[ri + 1][si]))
    bm_sand.faces.new(list(reversed(s_rings[-1])))
    for f in bm_sand.faces:
        f.smooth = True
    m_sand = bpy.data.meshes.new("Zone3_QuartzSand_Mesh")
    m_sand.materials.append(mat_sand)
    bm_sand.to_mesh(m_sand)
    bm_sand.free()
    sand_mound = bpy.data.objects.new("Zone3_QuartzSand_Mound", m_sand)
    sand_mound.parent = sand_root
    col.objects.link(sand_mound)

    for gi in range(20):
        g_ang, g_rad = gi * 2.39996, 0.018 + 0.026 * ((gi % 7) / 6.0)
        gz_i = max(0.0010, 0.016 * max(0.0, 1.0 - g_rad / 0.042))
        _make_uv_sphere(f"QuartzGrain_{gi:02d}", col, 0.0014 + 0.0007 * (gi % 3), mat_sand, 8, 6, (g_rad * math.cos(g_ang), g_rad * math.sin(g_ang), gz_i), parent=sand_root)

    # Dead unpowered silicon wafer & bare die resting half-buried in the quartz sand slope
    dead_wafer = _make_beveled_cylinder(
        "Zone3_Dead_Silicon_Wafer", col, radius=0.017, depth=0.0014, mat=mat_wafer_dead,
        verts=48, loc=(-0.010, -0.014, 0.0125), rot_deg=(-24.0, 14.0, -18.0), bevel_w=0.00025, parent=sand_root,
    )
    _make_beveled_box("Zone3_Dead_Silicon_Die", col, (0.013, 0.013, 0.0012), mat_ink_dark, (0.0, 0.0, 0.0010), bevel_w=0.0002, parent=dead_wafer)

    for fr in sorted(set([1355, 1378, 1760] + list(range(1355, 1379)))):
        sc_pop = C._lerp(0.65, 1.0, C._smoothstep(1355.0, 1368.0, float(fr)))
        sand_root.location = (sx, sy, sz + C.spring_drop_z_offset(fr, 1355.0, 20.0, 0.14))
        sand_root.scale = (sc_pop, sc_pop, sc_pop)
        sand_root.keyframe_insert("location", frame=fr)
        sand_root.keyframe_insert("scale", frame=fr)
    _set_hierarchy_vis_windows(sand_root, [(1355, 1760)])

    # 2. Anodized Green `SINCE 2006` Sled (`0.24 × 0.13 × 0.014 m`) + Machined Steel I-Beam Tracks & Sleepers (`f=1411..1760`)
    rx, ry, rz = C.CUDA_RAIL_CENTER
    rail_root = local_roots.get("cuda_rail") or _make_empty("Zone3_CUDA_Railway_Root", col, (rx, ry, rz))
    rail_root.hide_render = rail_root.hide_viewport = False
    out["cuda_railway"] = rail_root

    _make_beveled_box("CUDA_Green_BaseSled", col, (0.240, 0.130, 0.014), mat_cuda_green, (0.0, 0.0, 0.0), bevel_w=0.0020, bevel_segs=3, parent=rail_root, origin_bottom=True)
    sled_plate = _make_beveled_box("CUDA_Front_Nameplate", col, (0.118, 0.0035, 0.0105), mat_ink_dark, (0.0, -0.0652, 0.0070), bevel_w=0.0006, parent=rail_root)
    _make_embossed_text("CUDA_Embossed_SINCE_2006", col, "SINCE 2006", 0.0076, 0.0008, mat_letter_bright, (0.0, -0.0020, 0.0), (90.0, 0.0, 0.0), sled_plate, font_data)

    rail_top_z = 0.025
    rail_gauge_half_y = 0.020
    for sl_i in range(13):
        sl_x = -0.108 + sl_i * 0.018
        _make_beveled_box(f"CUDA_Sleeper_{sl_i:02d}", col, (0.0085, 0.072, 0.0045), mat_sleeper, (sl_x, 0.0, 0.014), bevel_w=0.0005, parent=rail_root, origin_bottom=True)
        for clip_y in (-rail_gauge_half_y, rail_gauge_half_y):
            _make_beveled_box(f"CUDA_TiePlate_{sl_i:02d}_{clip_y:+.2f}", col, (0.0095, 0.0095, 0.0009), mat_ink_dark, (sl_x, clip_y, 0.0182), bevel_w=0.0002, parent=rail_root, origin_bottom=True)

    for r_side, r_y in (("Front", -rail_gauge_half_y), ("Back", rail_gauge_half_y)):
        _make_beveled_box(f"CUDA_RailFoot_{r_side}", col, (0.232, 0.0068, 0.0018), mat_steel_rail, (0.0, r_y, 0.0185), bevel_w=0.0003, parent=rail_root, origin_bottom=True)
        _make_beveled_box(f"CUDA_RailWeb_{r_side}", col, (0.232, 0.0024, 0.0032), mat_steel_rail, (0.0, r_y, 0.0200), bevel_w=0.0002, parent=rail_root, origin_bottom=True)
        _make_beveled_box(f"CUDA_RailHead_{r_side}", col, (0.232, 0.0050, 0.0022), mat_steel_rail, (0.0, r_y, 0.0228), bevel_w=0.0005, parent=rail_root, origin_bottom=True)

    for fr in sorted(set([1410, 1412, 1440, 1760] + list(range(1411, 1441)))):
        rail_root.location = (rx, ry, rz + C.spring_drop_z_offset(fr, 1412.0, 22.0, 0.20))
        rail_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(rail_root, [(1411, 1760)])

    # 3. 6 Color-Coded Anodized AI Cargo Blocks (`C.AI_BLOCKS`) with Razor-Sharp Dark (`label_ink_dark`) Embossed Typography
    ai_block_objs: dict[str, bpy.types.Object] = {}
    wheel_clearance, block_h = 0.0065, 0.0240

    for blk in C.AI_BLOCKS:
        slug, label = str(blk["slug"]), str(blk["label"])
        col_srgb = tuple(blk["col_srgb"])
        slot_x, slot_y, row_idx = blk["slot"]
        drop_f = int(blk["drop_f"])

        mat_blk = _get_or_make_mat(mats, (f"ai_block_{slug}",), f"Chip_AIBlock_Anodized_{slug}", col_srgb, 0.35, 0.28, 0.65)  # type: ignore[arg-type]
        rest_x, rest_y = float(slot_x) - 0.0125, float(slot_y)
        rest_z = rail_top_z + wheel_clearance + int(row_idx) * (block_h + 0.0006)

        blk_root = _make_empty(f"CUDA_AIBlock_{slug}_Root", col, (rx + rest_x, ry + rest_y, rz + rest_z))
        _make_beveled_box(f"CUDA_AIBlock_{slug}_Body", col, (0.082, 0.058, block_h), mat_blk, (0.0, 0.0, 0.0), bevel_w=0.0025, bevel_segs=3, parent=blk_root, origin_bottom=True)

        for px_p in (-0.032, 0.032):
            for py_p in (-0.021, 0.021):
                _make_beveled_cylinder(f"CUDA_AIBlock_{slug}_Pin_{px_p:+.2f}_{py_p:+.2f}", col, 0.0022, 0.0016, mat_steel_rail, 16, (px_p, py_p, block_h), parent=blk_root, origin_bottom=True)

        f_size = 0.0074 if len(label) >= 10 else (0.0096 if len(label) <= 6 else 0.0088)
        _make_embossed_text(
            f"CUDA_AIBlock_{slug}_FrontText", col, label, f_size, 0.0010, mat_ink_dark,
            (0.0, -0.0294, 0.5 * block_h), (90.0, 0.0, 0.0), blk_root, font_data,
        )
        _make_embossed_text(
            f"CUDA_AIBlock_{slug}_TopText", col, label, f_size * 0.95, 0.0008, mat_ink_dark,
            (0.0, 0.0, block_h + 0.0003), (0.0, 0.0, 0.0), blk_root, font_data,
        )

        blk_wheels: list[bpy.types.Object] = []
        if int(row_idx) == 0:
            for wx_a in (-0.026, 0.026):
                axle = _make_empty(f"CUDA_AIBlock_{slug}_Axle_{wx_a:+.2f}", col, (wx_a, 0.0, -0.0022), parent=blk_root)
                _make_beveled_cylinder(f"CUDA_AIBlock_{slug}_AxleRod_{wx_a:+.2f}", col, 0.0016, 0.044, mat_ink_dark, 16, (0.0, 0.0, 0.0), rot_deg=(90.0, 0.0, 0.0), parent=axle)
                for wy_s in (-rail_gauge_half_y, rail_gauge_half_y):
                    _make_beveled_cylinder(f"CUDA_AIBlock_{slug}_WheelTread_{wx_a:+.2f}_{wy_s:+.2f}", col, 0.0043, 0.0032, mat_steel_rail, 24, (0.0, wy_s, 0.0), rot_deg=(90.0, 0.0, 0.0), parent=axle)
                    _make_beveled_cylinder(f"CUDA_AIBlock_{slug}_WheelFlange_{wx_a:+.2f}_{wy_s:+.2f}", col, 0.0058, 0.0012, mat_steel_rail, 24, (0.0, wy_s * 0.90, 0.0), rot_deg=(90.0, 0.0, 0.0), parent=axle)
                blk_wheels.append(axle)

        anim_frames = sorted(set([drop_f - 1, drop_f, drop_f + 24, 1564, 1646, 1760] + list(range(drop_f, drop_f + 25)) + list(range(1565, 1647, 2))))
        for fr in anim_frames:
            glide_x = 0.025 * C._smoothstep(1565.0, 1645.0, float(fr))
            blk_root.location = (rx + rest_x + glide_x, ry + rest_y, rz + rest_z + C.spring_drop_z_offset(fr, float(drop_f), 20.0, 0.17))
            blk_root.keyframe_insert("location", frame=fr)
            for ax in blk_wheels:
                ax.rotation_euler = (0.0, glide_x / 0.0043, 0.0)
                ax.keyframe_insert("rotation_euler", frame=fr)

        _set_hierarchy_vis_windows(blk_root, [(drop_f, 1760)])
        ai_block_objs[slug] = blk_root

    out["ai_blocks"] = ai_block_objs
    return out
