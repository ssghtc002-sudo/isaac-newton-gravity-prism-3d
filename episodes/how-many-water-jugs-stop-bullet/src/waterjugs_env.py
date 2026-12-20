"""waterjugs_env.py — Mode C Sunlit Desert Proving Range, 4K HDRI, Ray-Cast Grounded Boulders, Horizontal Timber UVs & GOYAL S MO (<= 310 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import waterjugs_contract as C  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _assign_plank_uvs(bm: Any, faces: list[Any], *, long_axis: str = "X", scale: float = 1.15) -> None:
    """Assign explicit lengthwise wood-plank UVs (V along plank length, U across width) — ZERO vertical edge stripes!"""
    uv_layer = bm.loops.layers.uv.verify()
    for f in faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if long_axis == "X":
                if az >= ax and az >= ay:
                    uv = (co.y * scale * 1.45, co.x * scale)
                elif ay >= ax:
                    uv = (co.z * scale * 1.45, co.x * scale)
                else:
                    uv = (co.y * scale * 1.45, co.z * scale * 1.45)
            elif long_axis == "Y":
                if az >= ax and az >= ay:
                    uv = (co.x * scale * 1.45, co.y * scale)
                elif ax >= ay:
                    uv = (co.z * scale * 1.45, co.y * scale)
                else:
                    uv = (co.x * scale * 1.45, co.z * scale * 1.45)
            else:
                uv = ((co.x if ay >= ax else co.y) * scale * 1.45, co.z * scale)
            lp[uv_layer].uv = uv


def _add_box(
    bm: Any, center: tuple[float, float, float], dims: tuple[float, float, float],
    bev: float = 0.0, segs: int = 2, mat_idx: int = 0, uv_axis: str | None = None,
) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=min(bev, 0.28 * min(dims)), segments=segs, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    new_faces = []
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)
            new_faces.append(f)
    if uv_axis is not None:
        bmesh.ops.recalc_face_normals(bm, faces=new_faces)
        _assign_plank_uvs(bm, new_faces, long_axis=uv_axis)


def _add_cyl(
    bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float],
    r0: float, r1: float, segs: int = 24, mat_idx: int = 0,
) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=axis.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _make_area_light(
    name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float],
    sx: float, sy: float, energy: float, color: tuple[float, float, float], col: Any,
) -> Any:
    """Bounce/fill AREA light strictly invisible to camera, glossy, and transmission rays (zero glare bars!)."""
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.size_y, ld.energy, ld.color = "RECTANGLE", sx, sy, energy, color
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    lo.visible_camera = False
    lo.visible_glossy = False
    lo.visible_transmission = False
    col.objects.link(lo)
    return lo


def _setup_world_and_lighting(col: Any) -> dict[str, Any]:
    """Mode C Bright Sunlit Desert Proving Range: 4K kloofendal EXR + crisp 0.9deg sun + sky-water rim fills."""
    try:
        world = cc0.apply_hdri_world(asset_id=C.ASSET_IDS["hdri_sky"], res="4k", strength=1.15, rot_z_deg=34.0)
    except Exception as exc:  # noqa: BLE001
        print(f"[waterjugs_env] HDRI fallback ({exc})", flush=True)
        world = bpy.context.scene.world or bpy.data.worlds.new("DesertSkyFallback")
        bpy.context.scene.world, world.use_nodes = world, True
        nt = world.node_tree
        nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.48, 0.68, 0.92, 1.0), 1.15
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("Sun_Desert_Key", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 4.9, (1.00, 0.95, 0.85), math.radians(0.85)
    sun_o = bpy.data.objects.new("Sun_Desert_Key", sun_d)
    sun_o.rotation_euler = (math.radians(44.0), math.radians(-16.0), math.radians(-34.0))
    col.objects.link(sun_o)

    bounce = _make_area_light("Fill_DesertBounce", (0.35, -1.65, -0.78), (118.0, 0.0, 0.0), 2.8, 1.4, 80.0, (1.00, 0.88, 0.74), col)
    rim_top = _make_area_light("Rim_SkyWaterGlow", (0.38, 1.45, 0.72), (-118.0, 0.0, 0.0), 2.8, 1.3, 195.0, (0.76, 0.93, 1.00), col)
    rim_bot = _make_area_light("Rim_BotRowSkyGlow", (0.42, 1.15, -0.18), (-92.0, 0.0, 0.0), 2.4, 0.9, 130.0, (0.74, 0.92, 1.00), col)
    front_fill = _make_area_light("Fill_FrontSoft", (-0.85, -2.10, 0.35), (78.0, 0.0, -28.0), 1.8, 1.2, 65.0, (0.95, 0.98, 1.00), col)
    return {"world": world, "sun": sun_o, "bounce": bounce, "rim": rim_top, "rim_bot": rim_bot, "front_fill": front_fill}


def _build_desert_terrain(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    """128x128 sculpted desert dirt floor flat under proving bench + distant rolling rocky sunlit desert berm."""
    bm = bmesh.new()
    n, half = 128, 34.0
    grid: list[list[Any]] = []
    for iy in range(n + 1):
        row = []
        y = -half + (2.0 * half) * (iy / n)
        for ix in range(n + 1):
            x = -half + (2.0 * half) * (ix / n)
            dx_pad = max(0.0, max(-3.2 - x, x - 4.6))
            dy_pad = max(0.0, max(-4.2 - y, y - 3.6))
            d_pad = math.hypot(dx_pad, dy_pad)
            blend = C.smoothstep(0.0, 6.0, d_pad)
            berm = 1.95 * C.smoothstep(4.8, 17.5, y) * (0.76 + 0.24 * math.sin(x * 0.21 + 0.5)) if y > 4.8 else 0.0
            dunes = blend * (0.62 * math.sin(x * 0.13 + 0.4) * math.cos(y * 0.11 - 0.25) + 0.26 * math.sin(x * 0.28 - y * 0.22))
            micro = 0.014 * math.sin(x * 2.3) * math.cos(y * 1.9) * C.smoothstep(0.3, 2.5, d_pad)
            z = C.Z_GROUND + (max(-0.06, berm + dunes + micro) if d_pad > 0.0 else 0.0)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iy in range(n):
        for ix in range(n):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix])).smooth = True
    ground = _finish_mesh("Env_Desert_DirtFloor", bm, [mats["desert_ground"]], col, parent)

    bm_b = bmesh.new()
    nx, ny = 96, 28
    bgrid: list[list[Any]] = []
    for iy in range(ny + 1):
        v = iy / ny
        y = 7.4 + v * 11.2
        prof = max(0.0, math.sin(math.pi * v)) ** 1.32
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = -14.5 + u * 30.0
            ridge = 2.42 * prof * (
                0.74 + 0.24 * math.sin(x * 0.30 + 0.5) + 0.14 * math.cos(x * 0.78)
                + 0.05 * math.sin(x * 1.55 + y * 0.75) + 0.025 * math.cos(x * 2.8 - y * 1.4)
            )
            z = C.Z_GROUND - 0.10 + ridge
            row.append(bm_b.verts.new((x, y, z)))
        bgrid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm_b.faces.new((bgrid[iy][ix], bgrid[iy][ix + 1], bgrid[iy + 1][ix + 1], bgrid[iy + 1][ix])).smooth = True
    berm = _finish_mesh("Env_Desert_BackstopBerm", bm_b, [mats["desert_berm"]], col, parent)
    return ground, berm


def _sample_terrain_z(ground: Any, berm: Any, x: float, y: float) -> float:
    """Exact downward ray_cast against both terrain floor & rocky backstop berm (zero floating props!)."""
    zs = [C.Z_GROUND]
    for surf in (ground, berm):
        inv = surf.matrix_world.inverted()
        orig = inv @ Vector((x, y, C.Z_GROUND + 14.0))
        hit, loc, _nrm, _idx = surf.ray_cast(orig, Vector((0.0, 0.0, -1.0)))
        if hit:
            zs.append((surf.matrix_world @ loc).z)
    return max(zs)


def _build_dual_tier_range_bench(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Weathered horizontal-grain timber + dark-steel dual-tier proving-range bench & flush 3D GOYAL S MO stencil."""
    bm = bmesh.new()
    cx = C.RACK_CENTER_X
    span_x = C.RACK_X1 - C.RACK_X0
    th = C.SHELF_THICK

    for z_top in (C.Z_BOT_SHELF, C.Z_TOP_SHELF):
        zc = z_top - 0.5 * th
        for py in (-0.072, 0.000, +0.072):
            _add_box(bm, (cx, py, zc), (span_x + 0.03, 0.068, th), bev=0.0035, segs=2, mat_idx=0, uv_axis="X")
        for sy in (-0.098, +0.098):
            _add_box(bm, (cx, sy, z_top - th - 0.015), (span_x + 0.01, 0.028, 0.030), bev=0.002, segs=2, mat_idx=1)

    for ux in (C.RACK_X0 + 0.014, C.RACK_X1 - 0.014):
        for uy in (-0.098, +0.098):
            _add_box(bm, (ux, uy, 0.5 * (C.Z_GROUND + 0.055 + C.Z_BOT_SHELF - th)), (0.042, 0.042, (C.Z_BOT_SHELF - th) - (C.Z_GROUND + 0.055)), bev=0.003, segs=2, mat_idx=1)
            _add_box(bm, (ux, uy, 0.5 * (C.Z_BOT_SHELF + C.Z_TOP_SHELF - th)), (0.034, 0.034, (C.Z_TOP_SHELF - th) - C.Z_BOT_SHELF), bev=0.0025, segs=2, mat_idx=1)
            _add_box(bm, (ux, uy, C.Z_GROUND + 0.062), (0.088, 0.088, 0.014), bev=0.002, segs=2, mat_idx=2)
        _add_box(bm, (ux, 0.0, C.Z_GROUND + 0.028), (0.125, 0.420, 0.056), bev=0.004, segs=2, mat_idx=0, uv_axis="Y")
        _add_box(bm, (ux, 0.0, C.Z_GROUND + 0.25), (0.026, 0.210, 0.028), bev=0.002, segs=2, mat_idx=1)

    _add_box(bm, (cx, 0.0, C.Z_GROUND + 0.25), (span_x - 0.03, 0.032, 0.032), bev=0.002, segs=2, mat_idx=1)

    rail_y = C.RAIL_FRONT_Y + 0.012
    _add_box(bm, (cx, rail_y, C.RAIL_Z), (span_x + 0.01, 0.024, 0.060), bev=0.0025, segs=2, mat_idx=1)
    _add_box(bm, (cx, +0.098, C.RAIL_Z), (span_x + 0.01, 0.022, 0.044), bev=0.002, segs=2, mat_idx=1)
    for bx in (C.RACK_X0 + 0.026, C.RACK_X1 - 0.026):
        for bz in (C.RAIL_Z - 0.017, C.RAIL_Z + 0.017):
            _add_cyl(bm, (bx, C.RAIL_FRONT_Y - 0.004, bz), (bx, C.RAIL_FRONT_Y + 0.004, bz), 0.0055, 0.0055, 6, 2)

    bench = _finish_mesh(
        "Hero_DualTier_RangeBench", bm,
        [mats["bench_timber"], mats["rack_steel"], mats["steel_plate"]], col, parent,
    )

    fc = bpy.data.curves.new("Brand_GoyalSMo_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_TEXT, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 0.0360, 0.0016, 0.00035
    fc.space_character, fc.space_word = 1.08, 1.55
    f_obj = bpy.data.objects.new("Hero_Brand_GoyalSMo", fc)
    f_obj.location = Vector(C.BRAND_POS)
    f_obj.rotation_euler = Euler((0.5 * math.pi, 0.0, 0.0), "XYZ")
    f_obj.parent = parent
    f_obj.data.materials.append(mats["brand_silver"])
    col.objects.link(f_obj)
    return {"bench": bench, "brand": f_obj}


def _build_grounded_desert_boulders_and_posts(
    col: Any, mats: dict[str, Any], parent: Any, ground: Any, berm: Any,
) -> dict[str, Any]:
    """Ray-cast embedded weathered sandstone boulders & dry timber range posts (ZERO Play-Doh bushes, ZERO floating rocks!)."""
    bpy.context.view_layer.update()
    boulders: list[Any] = []
    # (x, y, sx, sy, sz, yaw_deg) — all ray-cast snapped & embedded 15-22cm DEEP into terrain/berm!
    rock_specs = (
        (-2.65, 5.4, 0.44, 0.34, 0.24, 18.0), (-1.45, 7.6, 0.68, 0.52, 0.38, -24.0),
        (2.15, 5.8, 0.52, 0.38, 0.26, 42.0), (3.65, 8.8, 0.82, 0.58, 0.44, -15.0),
        (-0.55, 10.6, 0.96, 0.68, 0.50, 12.0), (1.75, 11.4, 0.88, 0.64, 0.46, -38.0),
        (-3.75, 9.8, 0.84, 0.62, 0.42, 29.0), (4.45, 10.5, 0.90, 0.66, 0.48, -52.0),
        (-0.95, 4.7, 0.28, 0.22, 0.16, 65.0), (0.85, 5.1, 0.32, 0.24, 0.17, -40.0),
        (-1.85, 6.3, 0.36, 0.28, 0.20, 11.0), (2.85, 7.1, 0.46, 0.34, 0.24, -68.0),
    )
    for idx, (rx, ry, sx, sy, sz, yaw_d) in enumerate(rock_specs):
        z_surf = _sample_terrain_z(ground, berm, rx, ry)
        embed = max(0.14, 0.45 * sz)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        c_y, s_y = math.cos(math.radians(yaw_d)), math.sin(math.radians(yaw_d))
        for v in bm.verts:
            p = v.co
            # Smooth 3-octave weathered desert sandstone displacement (zero angular stepped low-poly facets!)
            oct1 = 0.14 * math.cos(p.x * 3.1 + idx * 1.3) * math.sin(p.y * 3.4 - idx)
            oct2 = 0.08 * math.sin(p.z * 5.2 + p.x * 2.4 + idx) + 0.05 * math.cos(p.y * 6.4 - p.z * 4.8)
            oct3 = 0.032 * math.sin(p.x * 11.5 - p.y * 10.2 + p.z * 8.0 + idx)
            disp = 1.0 + oct1 + oct2 + oct3
            lz = (p.z * 0.72 if p.z > 0.0 else p.z * 1.18) * sz * disp
            lx = p.x * sx * disp
            ly = p.y * sy * disp
            v.co = Vector((lx * c_y - ly * s_y, lx * s_y + ly * c_y, lz))
        for f_bm in bm.faces:
            f_bm.smooth = True
        b_obj = _finish_mesh(f"Env_DesertBoulder_{idx:02d}", bm, [mats["desert_boulder"]], col, parent)
        b_obj.location = Vector((rx, ry, z_surf + sz * 0.34 - embed * 0.55))
        boulders.append(b_obj)

    # Dry weathered timber range fence posts (embedded >= 20cm below exact ray_cast terrain surface!)
    posts: list[Any] = []
    bm_f = bmesh.new()
    post_xs = (-3.6, -1.7, +2.3, +4.2)
    post_zs = [_sample_terrain_z(ground, berm, px, 6.8) for px in post_xs]
    for idx, (px, pz) in enumerate(zip(post_xs, post_zs)):
        post_h = 0.74
        _add_box(bm_f, (px, 6.8, pz - 0.22 + 0.5 * post_h), (0.082, 0.082, post_h), bev=0.005, segs=2, mat_idx=0, uv_axis="Z")
    # Horizontal timber rails spanning each post pair
    for i0, i1 in ((0, 1), (2, 3)):
        x_mid = 0.5 * (post_xs[i0] + post_xs[i1])
        z_rail = 0.5 * (post_zs[i0] + post_zs[i1]) + 0.36
        _add_box(bm_f, (x_mid, 6.76, z_rail), (abs(post_xs[i1] - post_xs[i0]) + 0.16, 0.036, 0.078), bev=0.003, segs=2, mat_idx=0, uv_axis="X")
    fence = _finish_mesh("Env_Range_TimberPosts", bm_f, [mats["bench_timber"]], col, parent)
    posts.append(fence)
    return {"boulders": boulders, "posts": posts}


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full Mode C sunlit desert proving range, 4K HDRI, grounded boulders, horizontal-grain bench & GOYAL S MO."""
    lights = _setup_world_and_lighting(col)
    ground, berm = _build_desert_terrain(col, mats, local_roots["stage"])
    bench_info = _build_dual_tier_range_bench(col, mats, local_roots["rack"])
    bg_props = _build_grounded_desert_boulders_and_posts(col, mats, local_roots["stage"], ground, berm)
    return {"lights": lights, "ground": ground, "berm": berm, "bench": bench_info, "bg_props": bg_props}
