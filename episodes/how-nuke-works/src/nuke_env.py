"""nuke_env.py — High-Altitude Sunlit Desert Air-Burst Sky, Billowy Cumulus Clouds, Fin Vapor Trails & Lighting (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any
import cc0_assets as cc0
import nuke_contract as C
from studio_animation import keyframe_visibility


def _add_light(
    col: Any, name: str, ltype: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float = 1.0, angle_deg: float = 0.9,
) -> Any:
    import bpy  # type: ignore[import-not-found]

    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy, ld.color = energy, color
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


def _build_desert_floor(col: Any, mats: dict[str, Any]) -> Any:
    """Vast 3,400m arid desert proving ground far below with dramatic mesa/dune ridges & test-range target rings."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new("Env_Desert_Floor")
    mesh.materials.append(mats["desert"])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=54, y_segments=54, size=1800.0)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        dunes = 14.0 * math.sin(v.co.x * 0.009) * math.cos(v.co.y * 0.008)
        mesas = 32.0 * max(0.0, math.sin(r * 0.0045 - 0.8)) * (0.5 + 0.5 * math.cos(v.co.x * 0.004))
        # Gently curve edges downward toward Earth horizon so no sharp flat box edge ever shows
        drop = -0.000045 * (r * r)
        v.co.z = dunes + mesas + drop
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Env_Desert_Floor", mesh)
    obj.location = (0.0, 220.0, -245.0)
    col.objects.link(obj)

    for f, z in ((1, -285.0), (145, -230.0), (1965, -230.0), (2050, -202.0), (2100, -285.0)):
        obj.location.z = z
        obj.keyframe_insert("location", index=2, frame=f)
    return obj


def _build_cumulus_cloud(col: Any, name: str, pos: tuple[float, float, float], sc: tuple[float, float, float], seed: float, mat: Any) -> Any:
    """Organic 3D multi-octave displaced cumulus cloud cluster (zero flat pancake disks)."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    puffs = [
        ((0.0, 0.0, 0.2), 1.15), ((-1.1, 0.15, -0.1), 0.88), ((1.15, -0.1, -0.05), 0.92),
        ((0.35, 0.45, 0.58), 0.82), ((-0.45, -0.35, 0.44), 0.76), ((0.0, 0.1, 0.88), 0.65),
    ]
    for offset, rad in puffs:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
        for v in ret["verts"]:
            px, py, pz = v.co.x + offset[0], v.co.y + offset[1], v.co.z + offset[2]
            turb = (
                0.22 * math.sin(px * 2.7 + seed) * math.cos(py * 2.5 - seed)
                + 0.12 * math.sin(pz * 5.2 + px * 3.8 + seed * 1.7)
            )
            v.co = (px * (1.28 + turb), py * (1.10 + turb), max(-0.45, pz * (0.86 + turb)))
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.scale, obj.visible_shadow = pos, sc, False
    col.objects.link(obj)
    return obj


def _build_clouds_and_fin_trails(col: Any, mats: dict[str, Any]) -> None:
    """Distant billowy cumulus cloud deck + 4 delicate aerodynamic vapor trails streaming off tail fin tips."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    cloud_specs = [
        ((-26.0, 58.0, -30.0), (11.0, 8.5, 6.2), 28.0, 1.1),
        ((28.0, 64.0, -18.0), (12.5, 9.0, 6.8), 26.0, 2.4),
        ((-34.0, 92.0, 10.0), (18.0, 12.0, 8.5), 22.0, 3.7),
        ((36.0, 98.0, -34.0), (17.0, 11.0, 8.0), 24.0, 4.9),
        ((4.0, 118.0, -48.0), (26.0, 16.0, 9.5), 18.0, 6.2),
        ((-18.0, 76.0, 24.0), (13.0, 9.0, 6.4), 24.0, 7.5),
    ]
    for i, (pos, sc, dz, seed) in enumerate(cloud_specs):
        c_obj = _build_cumulus_cloud(col, f"Env_Cloud_{i:02d}", pos, sc, seed, mats["cloud"])
        z0, z_frz = pos[2], pos[2] + dz
        for f, z in ((1, z0), (128, z_frz - 2.5), (146, z_frz), (1965, z_frz), (2050, z_frz + 10.0), (2100, z0)):
            c_obj.location.z = z
            c_obj.keyframe_insert("location", index=2, frame=f)


def build_sky_environment(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 32-bit .exr sunlit sky world, vast desert proving ground, billowy clouds, and heroic lighting."""
    try:
        cc0.apply_hdri_world(C.ASSET_IDS["hdri_sky"], res="2k", strength=1.18, rot_z_deg=42.0)
    except Exception as exc:  # noqa: BLE001
        print(f"[Env] HDRI fallback sky: {exc}", flush=True)

    sun = _add_light(col, "Light_Sun_Key", "SUN", (0, 0, 20), (42.0, -28.0, 38.0), 4.5, (1.0, 0.96, 0.90), angle_deg=0.9)
    fill = _add_light(col, "Light_Sky_Fill", "AREA", (-4.5, -5.0, 1.6), (76.0, 0.0, -40.0), 175.0, (0.68, 0.84, 1.0), size=4.2)
    rim = _add_light(col, "Light_Back_Rim", "AREA", (3.8, 3.6, 2.2), (118.0, 0.0, 138.0), 280.0, (0.94, 0.97, 1.0), size=3.2)

    int_fill = _add_light(col, "Light_Cutaway_Fill", "AREA", (0.2, -2.4, -0.1), (88.0, 0.0, 4.0), 36.0, (0.92, 0.96, 1.0), size=1.4)
    for f, e in ((1, 12.0), (148, 16.0), (245, 48.0), (680, 38.0), (740, 6.0), (970, 8.0), (1140, 26.0), (1440, 38.0), (1900, 14.0)):
        int_fill.data.energy = e
        int_fill.data.keyframe_insert("energy", frame=f)

    l_s1 = _add_light(col, "Light_Stage1_Flash", "POINT", C.STAGE1_CENTER, (0, 0, 0), 0.0, (1.0, 0.72, 0.28), size=0.14)
    for f, e, col_rgb in (
        (1, 0.0, (1.0, 0.65, 0.20)), (246, 0.0, (1.0, 0.65, 0.20)), (262, 140.0, (1.0, 0.58, 0.14)),
        (360, 85.0, (0.12, 0.82, 1.0)), (685, 110.0, (0.16, 0.88, 1.0)), (735, 18.0, (0.12, 0.45, 0.95)),
        (955, 45.0, (1.0, 0.62, 0.16)), (1060, 620.0, (1.0, 0.88, 0.52)), (1460, 680.0, (0.62, 0.24, 1.0)),
        (1970, 2200.0, (1.0, 0.78, 0.36)), (2100, 0.0, (1.0, 0.65, 0.20)),
    ):
        l_s1.data.energy, l_s1.data.color = e, col_rgb
        l_s1.data.keyframe_insert("energy", frame=f)
        l_s1.data.keyframe_insert("color", frame=f)

    l_s2 = _add_light(col, "Light_Stage2_Star", "POINT", C.STAGE2_CENTER, (0, 0, 0), 0.0, (0.55, 0.84, 1.0), size=0.16)
    for f, e, col_rgb in (
        (1, 0.0, (0.55, 0.84, 1.0)), (1455, 0.0, (0.56, 0.20, 1.0)), (1560, 240.0, (0.58, 0.18, 1.0)),
        (1710, 320.0, (0.28, 0.78, 1.0)), (1745, 1450.0, (0.62, 0.88, 1.0)), (1970, 2200.0, (1.0, 0.82, 0.44)),
        (2065, 0.0, (0.55, 0.84, 1.0)),
    ):
        l_s2.data.energy, l_s2.data.color = e, col_rgb
        l_s2.data.keyframe_insert("energy", frame=f)
        l_s2.data.keyframe_insert("color", frame=f)

    desert = _build_desert_floor(col, mats)
    _build_clouds_and_fin_trails(col, mats)
    return {"sun": sun, "fill": fill, "rim": rim, "desert": desert}
