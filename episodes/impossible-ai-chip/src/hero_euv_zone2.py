"""
hero_euv_zone2.py — Zone 2 (`X = 0.00 m`) Miniature `1:87` ASML EUV Machine,
Normalized `0.125 m` Neoplan Double-Decker Bus, `180t` Brass Calibration Weight
& Beat 4 Germany-Map Multilayer Zeiss Mirror (`<= 320` lines).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import chip_contract as C  # noqa: E402
from diorama_utils import (  # noqa: E402
    _get_or_make_mat,
    _make_beveled_box,
    _make_beveled_cylinder,
    _make_curved_pipe,
    _make_embossed_text,
    _make_empty,
    _make_uv_sphere,
    _normalize_hierarchy_to_box,
    _set_hierarchy_vis_windows,
    _set_vis_windows,
    _world_bbox,
)

# 24-vertex silhouette outline of Germany (normalized in [-1, +1] X/Y, North = +Y, East = +X)
_GERMANY_OUTLINE_24: tuple[tuple[float, float], ...] = (
    (-0.14, 0.96), (0.12, 0.88), (0.48, 0.86), (0.64, 0.70), (0.68, 0.44), (0.80, 0.16),
    (0.56, 0.04), (0.34, -0.12), (0.66, -0.36), (0.52, -0.58), (0.42, -0.84), (0.10, -0.95),
    (-0.20, -0.92), (-0.42, -0.84), (-0.66, -0.82), (-0.62, -0.46), (-0.80, -0.34), (-0.86, -0.14),
    (-0.90, 0.14), (-0.82, 0.38), (-0.66, 0.54), (-0.60, 0.76), (-0.34, 0.74), (-0.24, 0.84),
)


def _build_germany_relief_mesh(name: str, radius_scale: float, thickness: float, mat: bpy.types.Material) -> bpy.types.Mesh:
    bm = bmesh.new()
    f_bot = bm.faces.new([bm.verts.new((px * radius_scale * 0.82, py * radius_scale, 0.0)) for px, py in _GERMANY_OUTLINE_24])
    f_bot.normal_update()
    if f_bot.normal.z > 0.0:
        f_bot.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f_bot])
    for v in [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z += thickness
    rim = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - thickness) < 1e-5 and abs(e.verts[1].co.z - thickness) < 1e-5]
    if rim:
        bmesh.ops.bevel(bm, geom=rim, offset=0.00035, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def build_zone2_euv(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
    font_data: Any,
) -> dict[str, Any]:
    out: dict[str, Any] = {}

    mat_white = _get_or_make_mat(mats, ("euv_cleanroom_white",), "Chip_ASML_Cleanroom_White", (0.91, 0.93, 0.95), 0.12, 0.22, 0.65)
    mat_blue = _get_or_make_mat(mats, ("asml_blue",), "Chip_ASML_Accent_Blue", (0.08, 0.30, 0.68), 0.65, 0.24, 0.50)
    mat_steel = _get_or_make_mat(mats, ("anodized_silver", "brushed_steel"), "Chip_EUV_Brushed_Steel", (0.68, 0.71, 0.75), 0.95, 0.22)
    mat_dark_ch = _get_or_make_mat(mats, ("anodized_gunmetal",), "Chip_EUV_Internal_Chamber", (0.11, 0.13, 0.16), 0.90, 0.28)
    mat_copper = _get_or_make_mat(mats, ("copper_heatpipe",), "Chip_EUV_Cryo_Copper", (0.88, 0.50, 0.30), 1.0, 0.17)
    mat_brass = _get_or_make_mat(mats, ("brass_weight", "gold_contacts"), "Chip_Turned_Brass_180T", (0.92, 0.73, 0.34), 1.0, 0.18)
    mat_zeiss = _get_or_make_mat(mats, ("zeiss_mirror",), "Chip_Zeiss_Multilayer_Mirror", (0.76, 0.93, 0.99), 1.0, 0.012, 1.0)
    mat_zeiss_rel = _get_or_make_mat(
        mats, ("zeiss_germany_relief",), "Chip_Zeiss_Germany_Relief", (0.45, 0.88, 0.98), 0.96, 0.025, 1.0,
        emission_srgb=(0.22, 0.72, 0.95), emission_strength=0.35,
    )
    mat_euv_violet = _get_or_make_mat(
        mats, ("euv_beam_violet",), "Chip_EUV_13_5nm_Violet_Glow", (0.62, 0.28, 1.0), 0.0, 0.15,
        emission_srgb=(0.64, 0.32, 1.0), emission_strength=5.2, transmission=0.65, alpha=0.55,
    )
    mat_led_green = _get_or_make_mat(
        mats, ("status_led_green", "cuda_green"), "Chip_Status_LED_Green", (0.18, 0.92, 0.42),
        emission_srgb=(0.18, 0.95, 0.42), emission_strength=2.8,
    )
    mat_silicon = _get_or_make_mat(mats, ("silicon_die",), "Chip_Hero_Silicon_Die")

    # 1. Miniature `1:87` ASML TWINSCAN EUV Lithography Machine (`f=301..1760`)
    ex, ey, ez = C.EUV_MINI_CENTER
    euv_root = local_roots.get("euv") or _make_empty("Zone2_ASML_EUV_Root", col, (ex, ey, ez))
    out["euv_machine"] = euv_root

    _make_beveled_box("EUV_Base_Plinth", col, (0.175, 0.115, 0.012), mat_dark_ch, (0.0, 0.0, 0.0), bevel_w=0.0014, parent=euv_root, origin_bottom=True)
    for fx_f in (-0.076, 0.0, 0.076):
        for fy_f in (-0.048, 0.048):
            _make_beveled_cylinder(f"EUV_Foot_{fx_f:+.2f}_{fy_f:+.2f}", col, 0.0055, 0.004, mat_brass, 20, (fx_f, fy_f, 0.0), parent=euv_root, origin_bottom=True)

    _make_beveled_box("EUV_SourceCabinet_L", col, (0.048, 0.108, 0.094), mat_white, (-0.061, 0.0, 0.012), bevel_w=0.0018, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_SourceLouver_L", col, (0.034, 0.003, 0.052), mat_steel, (-0.061, -0.0545, 0.026), bevel_w=0.0005, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_TopCornice", col, (0.173, 0.112, 0.006), mat_blue, (0.0, 0.0, 0.104), bevel_w=0.0010, parent=euv_root, origin_bottom=True)
    _make_beveled_cylinder("EUV_StatusTower", col, 0.0032, 0.014, mat_led_green, 18, (-0.074, -0.044, 0.110), parent=euv_root, origin_bottom=True)

    _make_beveled_box("EUV_WaferHandler_R", col, (0.038, 0.108, 0.092), mat_white, (0.066, 0.0, 0.012), bevel_w=0.0018, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_FOUP_Pod", col, (0.018, 0.036, 0.034), mat_steel, (0.088, -0.018, 0.034), bevel_w=0.0012, parent=euv_root, origin_bottom=True)

    _make_beveled_box("EUV_Bay_BackWall", col, (0.084, 0.014, 0.092), mat_dark_ch, (0.005, 0.047, 0.012), bevel_w=0.0012, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_Bay_Ceiling", col, (0.084, 0.106, 0.008), mat_steel, (0.005, 0.0, 0.096), bevel_w=0.0010, parent=euv_root, origin_bottom=True)
    _make_beveled_box("EUV_Bay_Floor", col, (0.084, 0.104, 0.006), mat_steel, (0.005, 0.0, 0.012), bevel_w=0.0008, parent=euv_root, origin_bottom=True)

    _make_beveled_box("EUV_Internal_WaferChuck", col, (0.034, 0.034, 0.009), mat_brass, (0.016, 0.002, 0.018), bevel_w=0.0008, parent=euv_root, origin_bottom=True)
    _make_beveled_cylinder("EUV_Internal_300mmWafer", col, 0.0135, 0.0012, mat_silicon, 36, (0.016, 0.002, 0.0272), parent=euv_root, origin_bottom=True)
    _make_uv_sphere("EUV_Internal_PlasmaSpark", col, 0.0055, mat_euv_violet, 20, 14, (-0.020, 0.005, 0.046), parent=euv_root)

    for m_idx, (mx_i, my_i, mz_i, m_rot) in enumerate((
        (-0.022, 0.014, 0.068, (28.0, 18.0, 0.0)),
        (0.004, 0.010, 0.082, (-18.0, -14.0, 0.0)),
        (0.018, 0.006, 0.060, (16.0, 12.0, 0.0)),
    )):
        _make_beveled_cylinder(f"EUV_Internal_ZeissMirror_{m_idx}", col, 0.0095, 0.0024, mat_zeiss, 28, (mx_i, my_i, mz_i), rot_deg=m_rot, parent=euv_root)

    beam_pts = [(-0.020, 0.005, 0.046), (-0.022, 0.014, 0.068), (0.004, 0.010, 0.082), (0.018, 0.006, 0.060), (0.016, 0.002, 0.028)]
    for seg_i in range(len(beam_pts) - 1):
        p0, p1 = Vector(beam_pts[seg_i]), Vector(beam_pts[seg_i + 1])
        dv = p1 - p0
        seg_obj = _make_beveled_cylinder(
            f"EUV_Internal_LaserSeg_{seg_i}", col, 0.00085, dv.length, mat_euv_violet, 16,
            tuple(0.5 * (p0 + p1)), bevel_w=0.0, parent=euv_root, cap_ends=False,
        )
        seg_obj.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
        seg_obj.visible_shadow = False
    for p_idx, p_pts in enumerate((
        [(-0.072, -0.056, 0.032), (-0.072, -0.058, 0.088), (-0.038, -0.058, 0.088)],
        [(-0.050, -0.056, 0.028), (-0.050, -0.058, 0.076), (-0.038, -0.058, 0.076)],
        [(0.054, -0.056, 0.030), (0.054, -0.058, 0.084), (0.078, -0.058, 0.084)],
    )):
        _make_curved_pipe(f"EUV_CryoPipe_{p_idx}", col, p_pts, 0.0018, mat_copper if p_idx != 1 else mat_brass, parent=euv_root)

    euv_door = _make_empty("EUV_Sliding_Cutaway_Door", col, (0.005, -0.053, 0.014), parent=euv_root)
    _make_beveled_box("EUV_Sliding_Door_Panel", col, (0.084, 0.0065, 0.086), mat_white, (0.0, 0.0, 0.0), bevel_w=0.0012, parent=euv_door, origin_bottom=True)
    _make_beveled_box("EUV_Sliding_Door_Handle", col, (0.0045, 0.0045, 0.032), mat_steel, (-0.032, -0.0042, 0.028), bevel_w=0.0008, parent=euv_door, origin_bottom=True)
    _make_beveled_box("EUV_Sliding_Door_AccentStripe", col, (0.078, 0.0015, 0.005), mat_blue, (0.0, -0.0038, 0.068), bevel_w=0.0004, parent=euv_door, origin_bottom=True)
    _make_embossed_text("EUV_Door_Embossed_Badge", col, "ASML EUV", 0.0095, 0.0008, mat_blue, (0.0, -0.0042, 0.052), (90.0, 0.0, 0.0), euv_door, font_data)

    for fr in sorted(set([301, 304, 332, 474, 546, 1760] + list(range(301, 336)) + list(range(474, 550, 2)))):
        euv_root.location = (ex, ey, ez + C.spring_drop_z_offset(fr, 304.0, 24.0, 0.22))
        euv_root.keyframe_insert("location", frame=fr)
        dx_sl = C.euv_door_slide_x_at(fr)
        euv_door.location = (0.005 + dx_sl, -0.053 - (0.006 if dx_sl > 0.002 else 0.0), 0.014)
        euv_door.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(euv_root, [(301, 1760)])

    # 2. `1:87` Neoplan Skyliner Double-Decker Bus (`max(dims) == 0.125 m` along X, `f=335..1760`)
    bus_x, bus_y, bus_z = C.BUS_MINI_CENTER
    bus_root = _make_empty("Zone2_ScaleBus_Root", col, (bus_x, bus_y, bus_z))
    out["scale_bus"] = bus_root

    try:
        bus_loaded = cc0.load_blendkit_model(
            C.ASSET_IDS["bus_blendkit"],
            root_name="Zone2_Blendkit_Neoplan_Bus",
            collection=col,
            target_max_dim_m=None,
            ground_z0=False,
        )
        bpy.context.view_layer.update()
        for o in list(getattr(bus_loaded, "children_recursive", ())):
            if o.type == "MESH" and (
                max(o.dimensions.x, o.dimensions.y) > 18.0
                or (o.dimensions.z < 0.05 and max(o.dimensions.x, o.dimensions.y) > 14.5)
            ):
                bpy.data.objects.remove(o, do_unlink=True)
        mn_b, mx_b = _normalize_hierarchy_to_box(
            bus_loaded,
            target_dims=(0.125, 0.125, 0.125),
            center_xy=(bus_x, bus_y),
            bottom_z=bus_z,
            uniform_fit=True,
            align_longest_to_x=True,
        )
        # Guarantee exact `max(dims) == 0.125 m` along X
        d_b = mx_b - mn_b
        if abs(max(d_b.x, d_b.y, d_b.z) - 0.125) > 1e-5:
            s_fix = 0.125 / max(d_b.x, d_b.y, d_b.z, 1e-6)
            bus_loaded.scale = (bus_loaded.scale.x * s_fix, bus_loaded.scale.y * s_fix, bus_loaded.scale.z * s_fix)
            mn_b, mx_b = _world_bbox(bus_loaded)
            bus_loaded.location = (
                bus_loaded.location.x + bus_x - 0.5 * (mn_b.x + mx_b.x),
                bus_loaded.location.y + bus_y - 0.5 * (mn_b.y + mx_b.y),
                bus_loaded.location.z + bus_z - mn_b.z,
            )
            bpy.context.view_layer.update()
        bus_loaded.parent = bus_root
        bus_loaded.matrix_parent_inverse = bus_root.matrix_world.inverted()
        bus_root.rotation_euler = (0.0, 0.0, math.radians(16.0))
    except Exception as exc:  # noqa: BLE001
        print(f"[Zone2EUV] Blendkit Scale Bus fallback activated: {exc}", flush=True)
        mat_bus_y = _get_or_make_mat(mats, ("bus_body",), "Chip_Bus_Coach_Yellow", (0.92, 0.68, 0.12), 0.35, 0.22, 0.85)
        mat_bus_g = _get_or_make_mat(mats, ("glass_visor", "bus_glass"), "Chip_Bus_Glass", (0.08, 0.12, 0.16), 0.1, 0.06, 1.0)
        _make_beveled_box("Bus_Fallback_Body", col, (0.125, 0.028, 0.038), mat_bus_y, (0.0, 0.0, 0.005), bevel_w=0.0025, parent=bus_root, origin_bottom=True)
        _make_beveled_box("Bus_Fallback_UpperGlass", col, (0.116, 0.029, 0.011), mat_bus_g, (0.0, 0.0, 0.029), bevel_w=0.0008, parent=bus_root, origin_bottom=True)
        _make_beveled_box("Bus_Fallback_LowerGlass", col, (0.112, 0.029, 0.010), mat_bus_g, (0.0, 0.0, 0.013), bevel_w=0.0008, parent=bus_root, origin_bottom=True)
        for wx_b in (-0.039, 0.029, 0.042):
            for wy_b in (-0.013, 0.013):
                _make_beveled_cylinder(f"Bus_Wheel_{wx_b:+.2f}_{wy_b:+.2f}", col, 0.0058, 0.0038, mat_dark_ch, 20, (wx_b, wy_b, 0.0058), rot_deg=(90.0, 0.0, 0.0), parent=bus_root)
        bus_root.rotation_euler = (0.0, 0.0, math.radians(16.0))

    for fr in sorted(set([334, 336, 366, 1760] + list(range(335, 366)))):
        bus_root.location = (bus_x, bus_y, bus_z + C.spring_drop_z_offset(fr, 336.0, 22.0, 0.19))
        bus_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(bus_root, [(335, 1760)])

    # 3. Brass `180t` Calibration Weight (`f=347..1760`)
    wx, wy, wz = C.WEIGHT_180T_CENTER
    weight_root = _make_empty("Zone2_BrassWeight_180t_Root", col, (wx, wy, wz))
    out["weight_180t"] = weight_root
    _make_beveled_cylinder("Weight180t_MainBody", col, 0.026, 0.033, mat_brass, 48, (0.0, 0.0, 0.0), bevel_w=0.0018, parent=weight_root, origin_bottom=True)
    _make_beveled_cylinder("Weight180t_Neck", col, 0.0095, 0.0055, mat_brass, 32, (0.0, 0.0, 0.033), bevel_w=0.0006, parent=weight_root, origin_bottom=True)
    _make_beveled_cylinder("Weight180t_KnurledKnob", col, 0.0155, 0.0065, mat_brass, 36, (0.0, 0.0, 0.038), bevel_w=0.0012, parent=weight_root, origin_bottom=True)
    _make_beveled_box("Weight180t_FrontPlate", col, (0.031, 0.003, 0.014), mat_dark_ch, (0.0, -0.0248, 0.0165), bevel_w=0.0006, parent=weight_root)
    _make_embossed_text("Weight180t_EmbossedText", col, "180t", 0.0096, 0.0009, mat_brass, (0.0, -0.0266, 0.0165), (90.0, 0.0, 0.0), weight_root, font_data)

    for fr in sorted(set([346, 348, 376, 1760] + list(range(347, 376)))):
        weight_root.location = (wx, wy, wz + C.spring_drop_z_offset(fr, 348.0, 22.0, 0.20))
        weight_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(weight_root, [(347, 1760)])

    # 4. Beat 4 Tilted Circular `zeiss_mirror` Disc + 24-Vertex Germany Map + `"< 0.1 mm"` Micrometer Bridge (`f=1051..1760`)
    gmx, gmy, gmz = C.GERMANY_MIRROR_CENTER
    gm_root = _make_empty("Zone2_GermanyMirror_Root", col, (gmx, gmy, gmz + 0.012))
    gm_root.rotation_euler = (math.radians(-12.0), 0.0, 0.0)
    out["germany_mirror"] = gm_root

    _make_beveled_cylinder("GermanyMirror_OpticalMountBase", col, 0.068, 0.008, mat_dark_ch, 64, (0.0, 0.0, -0.008), bevel_w=0.0012, parent=gm_root, origin_bottom=True)
    _make_beveled_cylinder("GermanyMirror_ZeissDisc", col, 0.065, 0.0065, mat_zeiss, 72, (0.0, 0.0, 0.0), bevel_w=0.0006, parent=gm_root, origin_bottom=True)

    gm_mesh = _build_germany_relief_mesh("GermanyMirror_MapRelief_Mesh", radius_scale=0.052, thickness=0.0025, mat=mat_zeiss_rel)
    gm_relief_obj = bpy.data.objects.new("GermanyMirror_MapRelief", gm_mesh)
    gm_relief_obj.parent = gm_root
    gm_relief_obj.location = (0.0, 0.0, 0.0065)
    col.objects.link(gm_relief_obj)

    _make_uv_sphere("GermanyMirror_MicroSpeck", col, 0.00095, mat_brass, 16, 12, (0.004, -0.006, 0.0094), parent=gm_root)
    gauge_bridge = _make_empty("GermanyMirror_MicroGauge_Bridge", col, (0.004, -0.006, 0.0090), parent=gm_root)
    _make_beveled_box("MicroGauge_LegL", col, (0.004, 0.006, 0.013), mat_brass, (-0.020, 0.0, 0.0), bevel_w=0.0004, parent=gauge_bridge, origin_bottom=True)
    _make_beveled_box("MicroGauge_LegR", col, (0.004, 0.006, 0.013), mat_brass, (0.020, 0.0, 0.0), bevel_w=0.0004, parent=gauge_bridge, origin_bottom=True)
    _make_beveled_box("MicroGauge_CrossBeam", col, (0.046, 0.0065, 0.0045), mat_brass, (0.0, 0.0, 0.013), bevel_w=0.0005, parent=gauge_bridge, origin_bottom=True)
    _make_beveled_cylinder("MicroGauge_FeelerPin", col, 0.0008, 0.014, mat_steel, 16, (0.0, 0.0, 0.0012), parent=gauge_bridge, origin_bottom=True)
    _make_beveled_cylinder("MicroGauge_Thimble", col, 0.0032, 0.008, mat_brass, 24, (0.0, 0.0, 0.0175), parent=gauge_bridge, origin_bottom=True)

    gauge_plate = _make_beveled_box("MicroGauge_ReadoutPlate", col, (0.038, 0.0035, 0.0098), mat_dark_ch, (0.0, -0.0038, 0.0185), rot_deg=(-18.0, 0.0, 0.0), bevel_w=0.0005, parent=gauge_bridge)
    _make_embossed_text("MicroGauge_Embossed_0_1mm", col, "< 0.1 mm", 0.0056, 0.0005, mat_brass, (0.0, -0.0020, 0.0), (90.0, 0.0, 0.0), gauge_plate, font_data)

    gm_beam = _make_curved_pipe("GermanyMirror_13_5nm_Beam", col, [(-0.048, -0.012, 0.072), (-0.008, -0.012, 0.0095), (0.036, -0.022, 0.078)], 0.0018, mat_euv_violet, parent=gm_root)

    for fr in sorted(set([1051, 1054, 1082, 1760] + list(range(1051, 1082)))):
        gm_root.location = (gmx, gmy, gmz + 0.012 + C.spring_drop_z_offset(fr, 1054.0, 22.0, 0.16))
        gm_root.keyframe_insert("location", frame=fr)
    _set_hierarchy_vis_windows(gm_root, [(1051, 1760)])
    _set_vis_windows(gm_beam, [(1051, 1350)])
    return out
