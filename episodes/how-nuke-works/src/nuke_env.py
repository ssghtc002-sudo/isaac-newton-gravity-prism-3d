"""nuke_env.py — Photoreal High-Altitude Sky, 3D Volumetric Cumulus Clouds, Desert Proving Ground & Lighting (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any
import cc0_assets as cc0
import nuke_contract as C
from studio_animation import smoothstep

_PUFF_LOBES: tuple[tuple[float, float, float, float], ...] = (
    (0.0, 0.05, 0.98, 0.62), (-0.88, 0.14, 0.34, 0.56), (0.90, -0.10, 0.30, 0.58),
    (-0.42, -0.58, 0.54, 0.44), (0.46, 0.52, 0.58, 0.46), (0.05, -0.35, 0.72, 0.40),
)


def _add_light(
    col: Any, name: str, ltype: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float = 1.0, angle_deg: float = 0.8,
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
    obj.location, obj.rotation_euler = loc, tuple(math.radians(a) for a in rot_deg)
    col.objects.link(obj)
    return obj


def _key_point_light(obj: Any, keys: tuple[tuple[int, float, tuple[float, float, float]], ...]) -> None:
    for f, e, col_rgb in keys:
        obj.data.energy, obj.data.color = e, col_rgb
        obj.data.keyframe_insert("energy", frame=f)
        obj.data.keyframe_insert("color", frame=f)


def _build_range_paint_mat() -> Any:
    """Weathered sun-bleached chalk paint blended with desert dust (Blender 5.3 safe ShaderNodeMix)."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new("Mat_Desert_TestRange_Paint")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out, bsdf = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.0, 0.88
    tc, ns = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 0.032, 8.0
    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (0.83, 0.79, 0.71, 1.0), (0.56, 0.46, 0.35, 1.0)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.16, 0.04
    links.new(tc.outputs["Object"], ns.inputs["Vector"])
    links.new(ns.outputs["Fac"], mix.inputs[0])
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    links.new(ns.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _desert_height(lx: float, ly: float) -> float:
    """Multi-frequency dunes + stepped desert mesas + dry river arroyo relief around a flat ground-zero playa."""
    r = math.hypot(lx, ly)
    playa = smoothstep(235.0, 380.0, r)
    dunes = (
        16.0 * math.sin(lx * 0.0075 + ly * 0.0032) * math.cos(ly * 0.0068 - lx * 0.0021)
        + 6.5 * math.sin(lx * 0.0185 - ly * 0.0145)
    )
    m = max(0.0, math.sin(r * 0.0034 - 0.55) * (0.55 + 0.45 * math.cos(lx * 0.0031 + 0.5)) * (0.60 + 0.40 * math.sin(ly * 0.0028)))
    mesas = min(m, 0.38) * 115.0 + max(0.0, min(m - 0.44, 0.34)) * 165.0
    arroyo_dx = lx - 240.0 * math.sin(ly * 0.0026 + 0.8) - 85.0 * math.cos(ly * 0.0062)
    arroyo = -34.0 * math.exp(-((arroyo_dx / 92.0) ** 2))
    r_drop = max(0.0, r - 200.0)
    return playa * (dunes + mesas + arroyo) - 0.000028 * (r_drop * r_drop)


def _build_desert_floor(col: Any, mats: dict[str, Any]) -> Any:
    """72x72 sculpted desert proving ground (size=2400m) curving gently toward the horizon."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new("Env_Desert_Floor")
    mesh.materials.append(mats["desert"])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=72, y_segments=72, size=2400.0)
    for v in bm.verts:
        v.co.z = _desert_height(v.co.x, v.co.y)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Env_Desert_Floor", mesh)
    obj.location = (0.0, 180.0, -218.35)
    col.objects.link(obj)
    for f, z in ((1, -256.35), (145, -218.35), (1965, -218.35), (2050, -194.35), (2100, -256.35)):
        obj.location.z = z
        obj.keyframe_insert("location", index=2, frame=f)
    return obj


def _build_test_range_target(col: Any) -> Any:
    """Weathered white ground-zero desert test-range crosshair & concentric beveled rings at (0, 180, -218)."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]
    from mathutils import Matrix  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new("Env_TestRange_Target")
    mesh.materials.append(_build_range_paint_mat())
    bm = bmesh.new()
    z_bot, z_top, segs = -0.85, 0.25, 72
    z_mid, dz = 0.5 * (z_bot + z_top), z_top - z_bot
    for r_mid, hw in ((42.0, 2.6), (102.0, 3.0), (172.0, 3.3), (248.0, 3.8)):
        r_in, r_out, rv = r_mid - hw, r_mid + hw, []
        for i in range(segs):
            ca, sa = math.cos(2.0 * math.pi * i / segs), math.sin(2.0 * math.pi * i / segs)
            rv.append((
                bm.verts.new((r_in * ca, r_in * sa, z_bot)), bm.verts.new((r_out * ca, r_out * sa, z_bot)),
                bm.verts.new((r_out * ca, r_out * sa, z_top)), bm.verts.new((r_in * ca, r_in * sa, z_top)),
            ))
        for i in range(segs):
            a, b = rv[i], rv[(i + 1) % segs]
            bm.faces.new((a[3], a[2], b[2], b[3]))
            bm.faces.new((a[0], b[0], b[1], a[1]))
            bm.faces.new((a[1], b[1], b[2], a[2]))
            bm.faces.new((a[0], a[3], b[3], b[0]))
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=24, radius1=11.0, radius2=11.0,
        depth=dz, matrix=Matrix.Translation((0.0, 0.0, z_mid)),
    )
    for sx, sy, tx, ty in ((256.0, 5.6, 150.0, 0.0), (256.0, 5.6, -150.0, 0.0), (5.6, 256.0, 0.0, 150.0), (5.6, 256.0, 0.0, -150.0)):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((tx, ty, z_mid)) @ Matrix.Diagonal((sx, sy, dz, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.18, segments=2, affect="EDGES")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Env_TestRange_Target", mesh)
    obj.location = (0.0, 180.0, -218.0)
    col.objects.link(obj)
    for f, z in ((1, -256.0), (145, -218.0), (1965, -218.0), (2050, -194.0), (2100, -256.0)):
        obj.location.z = z
        obj.keyframe_insert("location", index=2, frame=f)
    return obj


def _build_cumulus_cloud(
    col: Any, name: str, pos: tuple[float, float, float], sc: tuple[float, float, float], seed: float, mat: Any,
) -> Any:
    """Single watertight multi-puff cumulus volume domain (zero self-intersecting shells for Principled Volume)."""
    import bmesh  # type: ignore[import-not-found]
    import bpy  # type: ignore[import-not-found]

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        lobe = 1.0 + sum(w * (max(0.0, nx * lx + ny * ly + nz * lz) ** 3) for lx, ly, lz, w in _PUFF_LOBES)
        turb = 0.16 * math.sin(nx * 4.4 + seed) * math.cos(ny * 4.1 - seed * 0.8) + 0.08 * math.sin(nz * 7.8 + nx * 6.2 + seed * 1.9)
        rad = lobe + turb
        pz = nz * rad * 0.92
        v.co = (nx * rad * 1.50, ny * rad * 1.12, pz if pz >= -0.52 else -0.52 + (pz + 0.52) * 0.35)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.scale = pos, sc
    col.objects.link(obj)
    return obj


def _build_volumetric_clouds(col: Any, mats: dict[str, Any]) -> None:
    """6 mid/far volumetric Principled Volume cumulus domains rising in Beat 1 and freezing in Beats 2-5."""
    cloud_specs = (
        ((-14.0, 62.0, -26.0), (12.5, 9.0, 6.2), 24.0, 1.1), ((26.0, 66.0, -16.0), (13.5, 9.5, 6.8), 22.0, 2.4),
        ((12.0, 96.0, 8.0), (18.0, 12.0, 8.2), 18.0, 3.7), ((44.0, 104.0, -30.0), (19.0, 12.5, 8.0), 20.0, 4.9),
        ((-28.0, 108.0, -14.0), (20.0, 13.0, 8.4), 19.0, 6.2), ((18.0, 134.0, -44.0), (28.0, 17.5, 9.5), 15.0, 7.5),
    )
    for i, (pos, sc, dz, seed) in enumerate(cloud_specs):
        c_obj = _build_cumulus_cloud(col, f"Env_Cloud_{i:02d}", pos, sc, seed, mats["cloud"])
        z0, z_frz = pos[2], pos[2] + dz
        for f, z in ((1, z0), (128, z_frz - 2.2), (146, z_frz), (1965, z_frz), (2050, z_frz + 9.0), (2100, z0)):
            c_obj.location.z = z
            c_obj.keyframe_insert("location", index=2, frame=f)


def build_sky_environment(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 32-bit .exr sky world, sculpted desert proving ground, volumetric cumulus clouds, and dynamic lighting."""
    import bpy  # type: ignore[import-not-found]

    scene = bpy.context.scene
    if hasattr(scene, "cycles"):
        scene.cycles.volume_step_rate = 1.5
        scene.cycles.volume_max_steps = 64
        scene.cycles.volume_bounces = max(getattr(scene.cycles, "volume_bounces", 0), 2)

    try:
        cc0.apply_hdri_world(C.ASSET_IDS["hdri_sky"], res="2k", strength=1.15, rot_z_deg=38.0)
    except Exception as exc:  # noqa: BLE001
        print(f"[Env] HDRI fallback sky: {exc}", flush=True)

    sun = _add_light(col, "Light_Sun_Key", "SUN", (0, 0, 20), (42.0, -28.0, 38.0), 4.8, (1.0, 0.95, 0.88), angle_deg=0.8)
    fill = _add_light(col, "Light_Sky_Fill", "AREA", (-4.6, -5.2, 1.8), (74.0, 0.0, -40.0), 165.0, (0.64, 0.82, 1.0), size=4.4)
    rim = _add_light(col, "Light_Back_Rim", "AREA", (3.8, 3.6, 2.4), (116.0, 0.0, 138.0), 310.0, (0.95, 0.98, 1.0), size=3.0)

    int_fill = _add_light(col, "Light_Cutaway_Fill", "AREA", (0.2, -2.4, -0.1), (88.0, 0.0, 4.0), 10.0, (0.92, 0.96, 1.0), size=1.4)
    for f, e in ((1, 10.0), (146, 14.0), (240, 48.0), (680, 36.0), (735, 4.0), (955, 5.0), (1140, 28.0), (1440, 40.0), (1715, 18.0), (1900, 12.0), (2100, 10.0)):
        int_fill.data.energy = e
        int_fill.data.keyframe_insert("energy", frame=f)

    l_s1 = _add_light(col, "Light_Stage1_Flash", "POINT", C.STAGE1_CENTER, (0, 0, 0), 0.0, (1.0, 0.65, 0.20), size=0.14)
    _key_point_light(l_s1, (
        (1, 0.0, (1.0, 0.65, 0.20)), (246, 0.0, (1.0, 0.65, 0.20)), (262, 155.0, (1.0, 0.56, 0.12)),
        (360, 90.0, (0.12, 0.84, 1.0)), (685, 120.0, (0.18, 0.90, 1.0)), (735, 10.0, (0.10, 0.42, 0.95)),
        (955, 22.0, (1.0, 0.60, 0.16)), (1060, 640.0, (1.0, 0.88, 0.50)), (1460, 700.0, (0.62, 0.24, 1.0)),
        (1970, 2400.0, (1.0, 0.78, 0.36)), (2100, 0.0, (1.0, 0.65, 0.20)),
    ))
    l_s2 = _add_light(col, "Light_Stage2_Star", "POINT", C.STAGE2_CENTER, (0, 0, 0), 0.0, (0.55, 0.84, 1.0), size=0.16)
    _key_point_light(l_s2, (
        (1, 0.0, (0.55, 0.84, 1.0)), (735, 0.0, (0.55, 0.84, 1.0)), (955, 0.0, (0.55, 0.84, 1.0)),
        (1455, 0.0, (0.56, 0.20, 1.0)), (1565, 260.0, (0.58, 0.18, 1.0)), (1710, 340.0, (0.26, 0.80, 1.0)),
        (1745, 1550.0, (0.64, 0.90, 1.0)), (1970, 2400.0, (1.0, 0.82, 0.44)), (2065, 0.0, (0.55, 0.84, 1.0)),
        (2100, 0.0, (0.55, 0.84, 1.0)),
    ))

    desert = _build_desert_floor(col, mats)
    target = _build_test_range_target(col)
    _build_volumetric_clouds(col, mats)
    return {"sun": sun, "fill": fill, "rim": rim, "desert": desert, "target": target}
