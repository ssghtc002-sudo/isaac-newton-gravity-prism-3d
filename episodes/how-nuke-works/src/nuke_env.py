"""nuke_env.py — High-Altitude Sunlit Desert Air-Burst Sky, Moving Clouds, Wind Streaks & Lighting (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any
import cc0_assets as cc0
import nuke_contract as C
from studio_animation import keyframe_visibility, set_fcurve_interp


def _add_light(
    col: Any, name: str, ltype: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float = 1.0, angle_deg: float = 0.9,
) -> Any:
    import bpy  # type: ignore[import-not-found]

    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "SUN":
        ld.angle = math.radians(angle_deg)
    elif ltype == "AREA":
        ld.size = size
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def _build_desert_floor(col: Any, mat_desert: Any) -> Any:
    """Vast arid desert proving ground far below (Z = -210m) with concentric test-range rings."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new("Env_Desert_Floor")
    mesh.materials.append(mat_desert)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=36, y_segments=36, size=480.0)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        ridge = 8.5 * math.sin(v.co.x * 0.014) * math.cos(v.co.y * 0.012)
        mesa = 14.0 * max(0.0, math.sin(r * 0.008 - 1.2))
        v.co.z = ridge + mesa
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Env_Desert_Floor", mesh)
    obj.location = (0.0, 260.0, -210.0)
    col.objects.link(obj)

    # Animate desert rising slightly during Beat-1 fall then freezing at f=145
    for f, z in ((1, -245.0), (145, -195.0), (1965, -195.0), (2050, -172.0), (2100, -245.0)):
        obj.location.z = z
        obj.keyframe_insert("location", index=2, frame=f)
    return obj


def _build_cloud_cluster(col: Any, name: str, base_pos: tuple[float, float, float], scale: tuple[float, float, float], mat: Any) -> Any:
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    puffs = [
        ((0.0, 0.0, 0.0), 1.0),
        ((-0.9, 0.2, -0.1), 0.78),
        ((0.95, -0.15, -0.05), 0.82),
        ((0.25, 0.55, 0.35), 0.72),
        ((-0.4, -0.45, 0.22), 0.65),
    ]
    for offset, rad in puffs:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        for v in ret["verts"]:
            v.co.x = v.co.x * 1.45 + offset[0]
            v.co.y = v.co.y * 1.15 + offset[1]
            v.co.z = v.co.z * 0.52 + offset[2]
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = base_pos
    obj.scale = scale
    obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def _build_rushing_clouds_and_wind(col: Any, mats: dict[str, Any]) -> None:
    """High-altitude cumulus clouds & aerodynamic wind streaks rushing upward during Beat-1 drop."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    cloud_specs = [
        ((-12.0, 26.0, -22.0), (7.5, 5.2, 3.6), 34.0),
        ((14.0, 32.0, -10.0), (9.0, 6.0, 4.0), 30.0),
        ((-22.0, 48.0, 4.0), (13.0, 8.0, 5.2), 26.0),
        ((24.0, 52.0, -26.0), (12.0, 7.5, 4.8), 28.0),
        ((0.0, 64.0, -34.0), (18.0, 10.0, 5.6), 24.0),
        ((-16.0, 38.0, 16.0), (8.5, 5.5, 3.4), 32.0),
        ((18.0, 42.0, 14.0), (8.8, 5.8, 3.6), 30.0),
        ((-6.0, 82.0, -14.0), (22.0, 12.0, 6.2), 18.0),
    ]
    for i, (pos, sc, travel_z) in enumerate(cloud_specs):
        c_obj = _build_cloud_cluster(col, f"Env_Cloud_{i:02d}", pos, sc, mats["cloud"])
        z0 = pos[2]
        z_frz = z0 + travel_z
        for f, z in ((1, z0), (128, z_frz - 3.0), (146, z_frz), (1965, z_frz), (2050, z_frz + 12.0), (2100, z0)):
            c_obj.location.z = z
            c_obj.keyframe_insert("location", index=2, frame=f)

    # Translucent vertical aerodynamic slipstream wind streaks around falling bomb (f=1..146)
    streak_mesh = bpy.data.meshes.new("Env_WindStreak_Mesh")
    streak_mesh.materials.append(mats["wind_streak"])
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=8, radius1=0.002, radius2=0.012, depth=1.65)
    bm.to_mesh(streak_mesh)
    bm.free()

    for i in range(14):
        ang = (i / 14.0) * math.tau + 0.25
        rad = 0.62 + (i % 4) * 0.42
        x = rad * math.cos(ang)
        y = rad * math.sin(ang) + 0.25
        z_start = -4.2 + (i % 5) * 1.4
        obj = bpy.data.objects.new(f"Env_WindStreak_{i:02d}", streak_mesh)
        obj.location = (x, y, z_start)
        obj.visible_shadow = False
        col.objects.link(obj)
        for f in range(1, 149, 4):
            phase = ((f * 0.24) + i * 0.37) % 1.0
            obj.location.z = -3.6 + 8.0 * phase
            obj.keyframe_insert("location", index=2, frame=f)
        keyframe_visibility(obj, [(1, True), (148, False), (1975, True), (2055, False)])
        set_fcurve_interp((obj,), interp="LINEAR", frames=range(1, 149, 4))


def build_sky_environment(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 32-bit .exr sky world, sunlit desert floor, moving clouds, and heroic 3-point + internal lighting."""
    try:
        hdri_path = cc0.fetch_polyhaven_hdri(C.ASSET_IDS["hdri_sky"], res="2k")
        cc0.apply_hdri_world(hdri_path, strength=1.18, rotation_z_deg=42.0)
    except Exception as exc:  # noqa: BLE001
        print(f"[Env] HDRI fallback sky: {exc}", flush=True)

    # Heroic high-altitude sunlight + cool sky fill + rim light
    sun = _add_light(col, "Light_Sun_Key", "SUN", (0, 0, 20), (42.0, -28.0, 38.0), 4.2, (1.0, 0.96, 0.90), angle_deg=0.9)
    fill = _add_light(col, "Light_Sky_Fill", "AREA", (-4.5, -5.0, 1.6), (76.0, 0.0, -40.0), 165.0, (0.68, 0.84, 1.0), size=4.2)
    rim = _add_light(col, "Light_Back_Rim", "AREA", (3.8, 3.6, 2.2), (118.0, 0.0, 138.0), 260.0, (0.94, 0.97, 1.0), size=3.2)

    # Dedicated subtle interior cutaway inspection fill so every bevel/bolt inside reads cleanly
    int_fill = _add_light(col, "Light_Cutaway_Fill", "AREA", (0.2, -2.4, -0.1), (88.0, 0.0, 4.0), 32.0, (0.92, 0.96, 1.0), size=1.4)
    for f, e in ((1, 8.0), (148, 12.0), (245, 42.0), (700, 36.0), (1140, 22.0), (1440, 34.0), (1900, 12.0)):
        int_fill.data.energy = e
        int_fill.data.keyframe_insert("energy", frame=f)

    # Dynamic core detonation practical lights (Stage 1 fission flash + Stage 2 miniature star)
    l_s1 = _add_light(col, "Light_Stage1_Flash", "POINT", C.STAGE1_CENTER, (0, 0, 0), 0.0, (1.0, 0.72, 0.28), size=0.14)
    for f, e, col_rgb in (
        (1, 0.0, (1.0, 0.65, 0.20)),
        (246, 0.0, (1.0, 0.65, 0.20)),
        (262, 180.0, (1.0, 0.62, 0.16)),
        (360, 140.0, (0.30, 0.90, 1.0)),
        (685, 220.0, (0.35, 0.94, 1.0)),
        (820, 260.0, (1.0, 0.70, 0.22)),
        (1060, 820.0, (1.0, 0.92, 0.68)),
        (1460, 960.0, (0.72, 0.42, 1.0)),
        (1970, 2400.0, (1.0, 0.88, 0.56)),
        (2100, 0.0, (1.0, 0.65, 0.20)),
    ):
        l_s1.data.energy = e
        l_s1.data.color = col_rgb
        l_s1.data.keyframe_insert("energy", frame=f)
        l_s1.data.keyframe_insert("color", frame=f)

    l_s2 = _add_light(col, "Light_Stage2_Star", "POINT", C.STAGE2_CENTER, (0, 0, 0), 0.0, (0.55, 0.84, 1.0), size=0.16)
    for f, e, col_rgb in (
        (1, 0.0, (0.55, 0.84, 1.0)),
        (1455, 0.0, (0.60, 0.30, 1.0)),
        (1560, 280.0, (0.64, 0.28, 1.0)),
        (1710, 320.0, (0.40, 0.84, 1.0)),
        (1745, 1650.0, (0.86, 0.96, 1.0)),
        (1970, 2800.0, (1.0, 0.95, 0.78)),
        (2065, 0.0, (0.55, 0.84, 1.0)),
    ):
        l_s2.data.energy = e
        l_s2.data.color = col_rgb
        l_s2.data.keyframe_insert("energy", frame=f)
        l_s2.data.keyframe_insert("color", frame=f)

    desert = _build_desert_floor(col, mats["desert"])
    _build_rushing_clouds_and_wind(col, mats)
    return {"sun": sun, "fill": fill, "rim": rim, "desert": desert}
