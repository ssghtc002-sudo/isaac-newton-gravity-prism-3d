"""nuke_env.py — V5 4K Sky HDRI, Mojave/Trinity Proving Ground, Distant Haze Wisps & Cinema Lighting (<= 320 lines)."""
from __future__ import annotations

import math
from typing import Any
import cc0_assets as cc0
import nuke_contract as C
from studio_animation import smoothstep


def _add_light(
    col: Any, name: str, ltype: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float = 1.0, angle_deg: float = 0.65,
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


def _key_z_loop(obj: Any, z_keys: tuple[tuple[int, float], ...]) -> None:
    for f, z in z_keys:
        obj.location.z = z
        obj.keyframe_insert("location", index=2, frame=f)


def _build_dust_mat(
    name: str, col_a: tuple[float, float, float], col_b: tuple[float, float, float],
    scale: float = 0.045, rough: float = 0.92, metallic: float = 0.0,
    bump_str: float = 0.20, dust_bias: tuple[float, float] = (0.20, 0.85),
) -> Any:
    """Weathered desert-blended shader (Blender 5.3 safe ShaderNodeMix RGBA [6],[7]->[2])."""
    import bpy  # type: ignore[import-not-found]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out, bsdf = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, rough
    tc, ns, mr = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeMapRange")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, 9.0, 0.62
    mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.26, 0.74
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = dust_bias
    mix, bump = nodes.new("ShaderNodeMix"), nodes.new("ShaderNodeBump")
    mix.data_type, mix.inputs[6].default_value, mix.inputs[7].default_value = "RGBA", (*col_a, 1.0), (*col_b, 1.0)
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = bump_str, 0.05
    for src, dst in (
        (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]),
        (mr.outputs["Result"], mix.inputs[0]), (mix.outputs[2], bsdf.inputs["Base Color"]),
        (ns.outputs["Fac"], bump.inputs["Height"]), (bump.outputs["Normal"], bsdf.inputs["Normal"]),
        (bsdf.outputs["BSDF"], out.inputs["Surface"]),
    ):
        links.new(src, dst)
    return mat


def _desert_height(lx: float, ly: float) -> float:
    """Mojave/Trinity terrain: flat central playa (r<180m), winding canyons, stepped mesas & horizon ridges."""
    r = math.hypot(lx, ly)
    if r <= 176.0:
        return 0.0
    playa = smoothstep(176.0, 315.0, r)
    dunes = (
        14.0 * math.sin(lx * 0.0068 + ly * 0.0034) * math.cos(ly * 0.0062 - lx * 0.0025)
        + 6.2 * math.sin(lx * 0.0175 - ly * 0.0135) + 2.8 * math.cos(lx * 0.036 + ly * 0.029)
    )
    arr1_dx = lx - 140.0 - 235.0 * math.sin(ly * 0.0027 + 0.65) - 75.0 * math.cos(ly * 0.0061)
    arr2_dx = (lx * 0.68 + ly * 0.73) - 410.0 - 115.0 * math.sin((ly * 0.68 - lx * 0.73) * 0.0042)
    arroyo = -46.0 * math.exp(-((arr1_dx / 76.0) ** 2)) - 26.0 * math.exp(-((arr2_dx / 62.0) ** 2))
    m_raw = (
        0.50 + 0.34 * math.sin(lx * 0.0026 + 0.55) * math.cos(ly * 0.0024 - 0.35)
        + 0.22 * math.sin(r * 0.0039 - 1.15) * math.cos(lx * 0.0048 - ly * 0.0036)
    )
    mesa_band = smoothstep(320.0, 560.0, r) * (1.0 - smoothstep(1480.0, 1880.0, r))
    mesas = mesa_band * (
        50.0 * smoothstep(0.38, 0.48, m_raw) + 58.0 * smoothstep(0.58, 0.68, m_raw) + 48.0 * smoothstep(0.76, 0.85, m_raw)
    )
    ang = math.atan2(ly, lx)
    rim = smoothstep(1380.0, 1840.0, r) * (1.0 - smoothstep(2360.0, 2600.0, r))
    ridge1 = 1.0 - abs(math.sin(ang * 5.0 + r * 0.0020 + 0.45))
    ridge2 = 1.0 - abs(math.cos(ang * 11.0 - r * 0.0034 + 1.10))
    ridges = rim * (145.0 * (ridge1 ** 1.55) + 82.0 * (ridge2 ** 1.75) + 38.0)
    return playa * (dunes + arroyo) + mesas + ridges - 42.0 * smoothstep(2380.0, 2600.0, r)


def _build_desert_floor(col: Any, mats: dict[str, Any]) -> Any:
    """128x128 Mojave/Trinity proving ground (size=2600m) with exact Beat-1/Beat-6 altitude loop keyframes."""
    import bmesh, bpy  # type: ignore[import-not-found]
    mesh = bpy.data.meshes.new("Env_Desert_Floor")
    mesh.materials.append(mats["desert"])
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=128, y_segments=128, size=2600.0)
    for v in bm.verts:
        v.co.z = _desert_height(v.co.x, v.co.y)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("Env_Desert_Floor", mesh)
    obj.location = (0.0, 180.0, -218.35)
    col.objects.link(obj)
    _key_z_loop(obj, ((1, -256.35), (145, -218.35), (1965, -218.35), (2050, -194.35), (2100, -256.35)))
    return obj


def _build_test_range_target(col: Any) -> Any:
    """Subtle sun-faded dusty chalk target rings (hw=1.3..1.8m) & short cardinal ticks at (0, 180, -218)."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Matrix  # type: ignore[import-not-found]
    mesh = bpy.data.meshes.new("Env_TestRange_Target")
    mesh.materials.append(_build_dust_mat(
        "Mat_Desert_TestRange_Paint", (0.62, 0.55, 0.45), (0.41, 0.30, 0.21),
        scale=0.042, rough=0.93, bump_str=0.22, dust_bias=(0.38, 0.90),
    ))
    bm, z_bot, z_top, segs = bmesh.new(), -0.50, 0.14, 72
    z_mid, dz = 0.5 * (z_bot + z_top), z_top - z_bot
    for r_mid, hw in ((48.0, 1.3), (104.0, 1.5), (162.0, 1.8)):
        r_in, r_out, rv = r_mid - hw, r_mid + hw, []
        for i in range(segs):
            ca, sa = math.cos(math.tau * i / segs), math.sin(math.tau * i / segs)
            rv.append((
                bm.verts.new((r_in * ca, r_in * sa, z_bot)), bm.verts.new((r_out * ca, r_out * sa, z_bot)),
                bm.verts.new((r_out * ca, r_out * sa, z_top)), bm.verts.new((r_in * ca, r_in * sa, z_top)),
            ))
        for i in range(segs):
            a, b = rv[i], rv[(i + 1) % segs]
            for quad in ((a[3], a[2], b[2], b[3]), (a[0], b[0], b[1], a[1]), (a[1], b[1], b[2], a[2]), (a[0], a[3], b[3], b[0])):
                bm.faces.new(quad)
    for dist in (76.0, 134.0, 174.0):
        for sx, sy, tx, ty in ((16.0, 1.5, dist, 0.0), (16.0, 1.5, -dist, 0.0), (1.5, 16.0, 0.0, dist), (1.5, 16.0, 0.0, -dist)):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((tx, ty, z_mid)) @ Matrix.Diagonal((sx, sy, dz, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.10, segments=2, affect="EDGES")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Env_TestRange_Target", mesh)
    obj.location = (0.0, 180.0, -218.0)
    col.objects.link(obj)
    _key_z_loop(obj, ((1, -256.0), (145, -218.0), (1965, -218.0), (2050, -194.0), (2100, -256.0)))
    return obj


def _add_road_strip(bm: Any, mat_idx: int, ctrl: list[tuple[float, float]], half_w: float) -> None:
    """Subdivided terrain-hugging caliche dirt access road ribbon with +Z outward normals."""
    pts: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in zip(ctrl, ctrl[1:]):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / 22.0))
        pts.extend((x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps) for k in range(steps))
    pts.append(ctrl[-1])
    rings = []
    for i, (x, y) in enumerate(pts):
        nx, ny = pts[min(i + 1, len(pts) - 1)]
        px, py = pts[max(i - 1, 0)]
        tx, ty = nx - px, ny - py
        tl = math.hypot(tx, ty) or 1.0
        rx, ry = ty / tl, -tx / tl
        lx, ly, rrx, rry = x - rx * half_w, y - ry * half_w, x + rx * half_w, y + ry * half_w
        rings.append((bm.verts.new((lx, ly, _desert_height(lx, ly) - 0.14)), bm.verts.new((rrx, rry, _desert_height(rrx, rry) - 0.14))))
    for i in range(len(rings) - 1):
        bm.faces.new((rings[i][0], rings[i][1], rings[i + 1][1], rings[i + 1][0])).material_index = mat_idx


def _build_trinity_site(col: Any, parent_target: Any, mats: dict[str, Any]) -> Any:
    """Miniature 3D Trinity 30m steel Zero Tower, concrete calibration bunker, instrumentation hut & dirt roads."""
    import bmesh, bpy  # type: ignore[import-not-found]
    from mathutils import Matrix, Vector  # type: ignore[import-not-found]

    def cube(idx: int, mat: Any) -> None:
        for v in bmesh.ops.create_cube(bm, size=1.0, matrix=mat)["verts"]:
            for f in v.link_faces:
                f.material_index = idx

    def box(idx: int, pos: tuple[float, float, float], sz: tuple[float, float, float], yaw: float = 0.0) -> None:
        cube(idx, Matrix.Translation(pos) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Diagonal((*sz, 1.0)))

    def strut(idx: int, p0: tuple[float, float, float], p1: tuple[float, float, float], w: float) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        if d.length > 1e-4:
            dn = d.normalized()
            rot = dn.to_track_quat("Z", "X" if abs(dn.y) > 0.95 else "Y").to_matrix().to_4x4()
            cube(idx, Matrix.Translation(0.5 * (v0 + v1)) @ rot @ Matrix.Diagonal((w, w, d.length, 1.0)))

    mat_road = _build_dust_mat("Mat_Desert_Dirt_Road", (0.47, 0.36, 0.26), (0.31, 0.22, 0.15), scale=0.06, rough=0.94, bump_str=0.22)
    mat_conc = _build_dust_mat("Mat_Trinity_Concrete", (0.45, 0.42, 0.37), (0.29, 0.26, 0.22), scale=0.14, rough=0.86, bump_str=0.16)
    mat_steel = mats.get("hardware") or _build_dust_mat("Mat_Trinity_Steel", (0.28, 0.29, 0.31), (0.16, 0.16, 0.17), scale=0.22, rough=0.40, metallic=0.88)
    mesh = bpy.data.meshes.new("Env_Trinity_Site")
    for m in (mat_road, mat_conc, mat_steel):
        mesh.materials.append(m)
    bm = bmesh.new()
    _add_road_strip(bm, 0, [(0.0, 0.0), (22.0, 14.0), (44.0, 28.0)], 2.4)
    tiers, signs = ((0.0, 4.2), (6.0, 3.7), (12.0, 3.2), (18.0, 2.7), (24.0, 2.2), (30.0, 1.8)), ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for sx, sy in signs:
        box(1, (sx * 4.2, sy * 4.2, 0.35), (1.4, 1.4, 1.1))
        strut(2, (sx * 4.2, sy * 4.2, 0.2), (sx * 1.8, sy * 1.8, 30.2), 0.46)
        strut(2, (sx * 1.9, sy * 1.9, 28.0), (sx * 18.0, sy * 18.0, -0.2), 0.14)
    for (z0, h0), (z1, h1) in zip(tiers, tiers[1:]):
        for ci in range(4):
            a, b = signs[ci], signs[(ci + 1) % 4]
            p00, p01, p10, p11 = (a[0] * h0, a[1] * h0, z0), (b[0] * h0, b[1] * h0, z0), (a[0] * h1, a[1] * h1, z1), (b[0] * h1, b[1] * h1, z1)
            strut(2, p10, p11, 0.30); strut(2, p00, p11, 0.22); strut(2, p01, p10, 0.22)
    for idx, pos, sz, yaw in (
        (1, (0.0, 0.0, -0.04), (13.0, 13.0, 0.42), 0.0), (2, (0.0, 0.0, 30.35), (5.2, 5.2, 0.50), 0.0),
        (2, (0.0, 0.0, 32.30), (3.8, 3.8, 3.40), 0.0), (1, (44.0, 28.0, 0.0), (22.0, 16.0, 0.38), -24.0),
        (1, (44.0, 28.0, 2.0), (15.5, 10.2, 4.1), -24.0), (2, (49.0, 24.5, 5.2), (0.45, 0.45, 7.2), 0.0),
        (1, (-34.0, 48.0, 1.4), (9.0, 6.2, 3.0), 18.0),
    ):
        box(idx, pos, sz, yaw)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Env_Trinity_Site", mesh)
    obj.parent = parent_target
    col.objects.link(obj)
    return obj


def _build_volumetric_clouds(col: Any, mats: dict[str, Any]) -> None:
    """4K photographic HDRI provides crisp sunlit sky clouds; keep zero muddy foreground volume blobs."""
    return None


def build_sky_environment(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 4K Poly Haven sky HDRI, Mojave/Trinity proving ground, distant haze wisps & dramatic cinema lighting."""
    import bpy  # type: ignore[import-not-found]
    scene = bpy.context.scene
    if hasattr(scene, "cycles"):
        scene.cycles.volume_step_rate, scene.cycles.volume_max_steps, scene.cycles.volume_bounces = 2.0, 48, 1
    for res in ("4k", "2k"):
        try:
            cc0.apply_hdri_world(C.ASSET_IDS["hdri_sky"], res=res, strength=1.22, rot_z_deg=24.0)
            break
        except Exception as exc:  # noqa: BLE001
            print(f"[Env] HDRI {res} fallback: {exc}", flush=True)

    sun = _add_light(col, "Light_Sun_Key", "SUN", (0, 0, 20), (54.0, -18.0, 46.0), 5.6, (1.0, 0.94, 0.85), angle_deg=0.65)
    fill = _add_light(col, "Light_Sky_Fill", "AREA", (-4.6, -5.2, 1.8), (74.0, 0.0, -40.0), 175.0, (0.56, 0.78, 1.0), size=4.6)
    rim = _add_light(col, "Light_Back_Rim", "AREA", (3.8, 3.6, 2.4), (116.0, 0.0, 138.0), 380.0, (1.0, 0.97, 0.92), size=3.0)
    int_fill = _add_light(col, "Light_Cutaway_Fill", "AREA", (0.2, -2.4, -0.1), (88.0, 0.0, 4.0), 8.0, (0.92, 0.96, 1.0), size=1.4)
    for f, e in ((1, 8.0), (146, 12.0), (240, 34.0), (685, 34.0), (725, 2.0), (1030, 2.0), (1140, 34.0), (1440, 34.0), (1715, 20.0), (1865, 10.0), (2100, 8.0)):
        int_fill.data.energy = e
        int_fill.data.keyframe_insert("energy", frame=f)

    l_s1 = _add_light(col, "Light_Stage1_Flash", "POINT", C.STAGE1_CENTER, (0, 0, 0), 0.0, (1.0, 0.62, 0.16), size=0.14)
    _key_point_light(l_s1, (
        (1, 0.0, (1.0, 0.62, 0.16)), (244, 0.0, (1.0, 0.62, 0.16)), (250, 175.0, (1.0, 0.54, 0.10)),
        (365, 115.0, (0.10, 0.86, 1.0)), (685, 155.0, (0.16, 0.92, 1.0)), (730, 8.0, (0.06, 0.24, 0.82)),
        (980, 12.0, (0.08, 0.30, 0.88)), (1060, 680.0, (1.0, 0.86, 0.48)), (1220, 180.0, (1.0, 0.72, 0.32)),
        (1460, 920.0, (0.74, 0.42, 1.0)), (1620, 420.0, (0.64, 0.34, 1.0)), (1970, 3200.0, (1.0, 0.86, 0.52)),
        (2060, 0.0, (1.0, 0.62, 0.16)), (2100, 0.0, (1.0, 0.62, 0.16)),
    ))
    l_s2 = _add_light(col, "Light_Stage2_Star", "POINT", C.STAGE2_CENTER, (0, 0, 0), 0.0, (0.55, 0.84, 1.0), size=0.16)
    _key_point_light(l_s2, (
        (1, 0.0, (0.55, 0.84, 1.0)), (1455, 0.0, (0.56, 0.20, 1.0)), (1565, 320.0, (0.58, 0.16, 1.0)),
        (1710, 460.0, (0.28, 0.82, 1.0)), (1745, 1800.0, (0.72, 0.92, 1.0)), (1958, 1250.0, (0.96, 0.92, 0.84)),
        (1970, 2800.0, (1.0, 0.84, 0.48)), (2065, 0.0, (0.55, 0.84, 1.0)), (2100, 0.0, (0.55, 0.84, 1.0)),
    ))
    l_desert = _add_light(col, "Light_Desert_Flash", "POINT", (0.0, 180.0, -68.0), (0, 0, 0), 0.0, (1.0, 0.72, 0.36), size=12.0)
    _key_point_light(l_desert, (
        (1, 0.0, (1.0, 0.72, 0.36)), (1964, 0.0, (1.0, 0.72, 0.36)), (1970, 8500000.0, (1.0, 0.86, 0.56)),
        (1995, 11500000.0, (1.0, 0.70, 0.32)), (2030, 6200000.0, (1.0, 0.54, 0.20)),
        (2055, 0.0, (1.0, 0.72, 0.36)), (2100, 0.0, (1.0, 0.72, 0.36)),
    ))
    desert = _build_desert_floor(col, mats)
    target = _build_test_range_target(col)
    site = _build_trinity_site(col, target, mats)
    _build_volumetric_clouds(col, mats)
    return {"sun": sun, "fill": fill, "rim": rim, "desert": desert, "target": target, "trinity_site": site, "desert_flash": l_desert}
