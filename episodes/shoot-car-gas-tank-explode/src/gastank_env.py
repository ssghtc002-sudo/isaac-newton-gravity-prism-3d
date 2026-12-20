"""gastank_env.py — Mode C Golden-Hour Proving Ground, Extended Jersey Barriers, Interior Cutaway & Cold-Bullet Lights (<= 260 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import gastank_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_box(bm: Any, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.004, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 32, mat_idx: int = 0) -> None:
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


def _kf_energy(light_data: Any, samples: list[tuple[int, float]]) -> None:
    for f, e in samples:
        light_data.energy = float(e)
        light_data.keyframe_insert("energy", frame=int(f))
    if light_data.animation_data and light_data.animation_data.action:
        for fc in SA.iter_action_fcurves(light_data.animation_data.action, getattr(light_data.animation_data, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _build_world_and_lights(col: Any, wake_root: Any) -> dict[str, Any]:
    """Mode C Golden-Hour Proving Ground + interior cutaway petrol backlight + tracking cold-bullet specular rims."""
    try:
        world = cc0.apply_hdri_world(C.ASSET_IDS["hdri_outdoor"], res="4k", strength=0.92, rot_z_deg=118.0)
    except Exception as exc:  # noqa: BLE001
        print(f"[gastank_env] HDRI fallback ({exc})", flush=True)
        world = bpy.context.scene.world or bpy.data.worlds.new("BG_GoldenProvingGround")
        bpy.context.scene.world, world.use_nodes = world, True
        nt = world.node_tree
        nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.34, 0.44, 0.58, 1.0), 0.9
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm low-angle golden sun (1.0-deg angular diameter) casting crisp shadows across proving-ground concrete
    sun_d = bpy.data.lights.new("Sun_GoldenHour", type="SUN")
    sun_d.energy, sun_d.color, sun_d.angle = 4.6, (1.0, 0.85, 0.62), math.radians(1.0)
    sun_o = bpy.data.objects.new("Sun_GoldenHour", sun_d)
    sun_o.rotation_euler = Euler((math.radians(70.0), math.radians(14.0), math.radians(-32.0)), "XYZ")
    col.objects.link(sun_o)

    # Cool sky-bounce fill (ALL visibility flags False -> zero mirror-bar glare or floating light discs!)
    fill_d = bpy.data.lights.new("Sky_Fill_Area", type="AREA")
    fill_d.shape, fill_d.size, fill_d.size_y = "RECTANGLE", 3.6, 2.2
    fill_d.energy, fill_d.color = 46.0, (0.68, 0.81, 1.0)
    fill_o = bpy.data.objects.new("Sky_Fill_Area", fill_d)
    fill_o.location = (1.6, -2.4, 2.2)
    fill_o.rotation_euler = (Vector(C.TANK_CENTER) - fill_o.location).to_track_quat("-Z", "Y").to_euler()
    fill_o.visible_camera = fill_o.visible_glossy = fill_o.visible_transmission = False
    col.objects.link(fill_o)

    # Dedicated front-3/4 soft sky bounce lighting stamped galvanized steel ribs, pinch-seam, straps & crater!
    f34_d = bpy.data.lights.new("Tank_Front34_Bounce", type="AREA")
    f34_d.shape, f34_d.size, f34_d.size_y = "RECTANGLE", 3.2, 1.8
    f34_d.energy, f34_d.color = 64.0, (0.86, 0.91, 1.0)
    f34_o = bpy.data.objects.new("Tank_Front34_Bounce", f34_d)
    f34_o.location = (-1.45, -2.15, 1.48)
    f34_o.rotation_euler = (Vector(C.TANK_CENTER) - f34_o.location).to_track_quat("-Z", "Y").to_euler()
    f34_o.visible_camera = f34_o.visible_glossy = f34_o.visible_transmission = False
    col.objects.link(f34_o)

    # Transient molten-amber impact spark bounce illuminating galvanized steel entry crater at f=128
    sp_d = bpy.data.lights.new("Impact_Spark_Bounce", type="POINT")
    sp_d.shadow_soft_size, sp_d.color, sp_d.energy = 0.025, (1.0, 0.64, 0.18), 0.0
    sp_o = bpy.data.objects.new("Impact_Spark_Bounce", sp_d)
    sp_o.location = (C.TANK_X0 - 0.055, C.HOLE_Y - 0.035, C.HOLE_Z + 0.015)
    sp_o.visible_camera = sp_o.visible_glossy = sp_o.visible_transmission = False
    col.objects.link(sp_o)
    f_imp = C.EV["bullet_impact"]
    _kf_energy(sp_d, [(1, 0.0), (f_imp - 1, 0.0), (f_imp, 18.0), (f_imp + 2, 14.0), (f_imp + 6, 0.0), (C.TOTAL_FRAMES, 0.0)])

    # Beat 2A warm golden-amber interior liquid backlight: peaks at f=408, dims cleanly at 0540 & stays calm at 0695!
    in_d = bpy.data.lights.new("Cutaway_Interior_BackGlow", type="AREA")
    in_d.shape, in_d.size, in_d.size_y = "RECTANGLE", 0.56, 0.14
    in_d.energy, in_d.color = 0.0, (1.0, 0.80, 0.36)
    in_o = bpy.data.objects.new("Cutaway_Interior_BackGlow", in_d)
    in_o.location = (0.0, -0.055, 0.825)
    in_o.rotation_euler = (Vector((0.0, 0.16, 0.77)) - in_o.location).to_track_quat("-Z", "Y").to_euler()
    in_o.visible_camera = in_o.visible_glossy = in_o.visible_transmission = False
    col.objects.link(in_o)
    _kf_energy(in_d, [
        (1, 0.0), (322, 0.0), (366, 15.5), (408, 19.0), (465, 10.0),
        (510, 3.2), (540, 3.2), (615, 3.8), (695, 4.4), (762, 4.4), (800, 0.0), (C.TOTAL_FRAMES, 0.0),
    ])

    # Beat 2B upper vapor headspace diegetic highlight: crisp cool ice-cyan pulse peaking at f=540, OFF at 0408, subtle at 0695!
    vp_d = bpy.data.lights.new("Cutaway_Vapor_CyanKey", type="AREA")
    vp_d.shape, vp_d.size, vp_d.size_y = "RECTANGLE", 0.58, 0.07
    vp_d.energy, vp_d.color = 0.0, (0.48, 0.90, 1.0)
    vp_o = bpy.data.objects.new("Cutaway_Vapor_CyanKey", vp_d)
    vp_o.location = (0.0, -0.115, 0.990)
    vp_o.rotation_euler = (Vector((0.0, 0.12, 0.935)) - vp_o.location).to_track_quat("-Z", "Y").to_euler()
    vp_o.visible_camera = vp_o.visible_glossy = vp_o.visible_transmission = False
    col.objects.link(vp_o)
    _kf_energy(vp_d, [
        (1, 0.0), (465, 0.0), (508, 14.5), (540, 18.5), (605, 12.0),
        (648, 1.8), (695, 1.5), (762, 1.2), (800, 0.0), (C.TOTAL_FRAMES, 0.0),
    ])

    # Beat 2 soft interior front fill (inside cutaway plane y=-0.184 so sun-control never attenuates it; ZERO glare!)
    cf_d = bpy.data.lights.new("Cutaway_Front_Fill", type="AREA")
    cf_d.shape, cf_d.size, cf_d.size_y = "RECTANGLE", 0.60, 0.24
    cf_d.energy, cf_d.color = 0.0, (0.96, 0.97, 1.0)
    cf_o = bpy.data.objects.new("Cutaway_Front_Fill", cf_d)
    cf_o.location = (-0.04, -0.184, 0.845)
    cf_o.rotation_euler = (Vector((0.0, 0.08, 0.82)) - cf_o.location).to_track_quat("-Z", "Y").to_euler()
    cf_o.visible_camera = cf_o.visible_glossy = cf_o.visible_transmission = False
    col.objects.link(cf_o)
    _kf_energy(cf_d, [
        (1, 0.0), (322, 0.0), (366, 12.0), (408, 13.0), (470, 9.0),
        (515, 6.2), (540, 6.2), (620, 9.5), (695, 10.5), (762, 10.5), (800, 0.0), (C.TOTAL_FRAMES, 0.0),
    ])

    # Dedicated bullet & cavitation wake accent lights (stay inside y > -0.195 during Beat 2B glide!)
    bk_d = bpy.data.lights.new("Bullet_Copper_Key", type="POINT")
    bk_d.shadow_soft_size, bk_d.color, bk_d.energy = 0.016, (1.0, 0.91, 0.76), 0.0
    bk_o = bpy.data.objects.new("Bullet_Copper_Key", bk_d)
    bk_o.location = (0.022, -0.068, 0.052)
    bk_o.visible_camera = bk_o.visible_glossy = bk_o.visible_transmission = False
    bk_o.parent = wake_root
    col.objects.link(bk_o)
    _kf_energy(bk_d, [(1, 0.0), (618, 0.0), (636, 3.4), (748, 3.4), (762, 0.0), (C.TOTAL_FRAMES, 0.0)])

    br_d = bpy.data.lights.new("Bullet_Cold_Rim", type="POINT")
    br_d.shadow_soft_size, br_d.color, br_d.energy = 0.014, (0.58, 0.88, 1.0), 0.0
    br_o = bpy.data.objects.new("Bullet_Cold_Rim", br_d)
    br_o.location = (-0.024, -0.062, -0.046)
    br_o.visible_camera = br_o.visible_glossy = br_o.visible_transmission = False
    br_o.parent = wake_root
    col.objects.link(br_o)
    _kf_energy(br_d, [(1, 0.0), (618, 0.0), (636, 2.4), (748, 2.4), (762, 0.0), (C.TOTAL_FRAMES, 0.0)])

    # Pin-sharp micro point sparkle for cavitation flutes & 220 micro-bubbles (small POINT radius=12mm -> crisp glints, ZERO mirror bars!)
    bs_d = bpy.data.lights.new("Bullet_Cavitation_Sparkle", type="POINT")
    bs_d.shadow_soft_size, bs_d.color, bs_d.energy = 0.012, (0.96, 0.98, 1.0), 0.0
    bs_o = bpy.data.objects.new("Bullet_Cavitation_Sparkle", bs_d)
    bs_o.location = (-0.065, -0.062, 0.048)
    bs_o.visible_camera = False
    bs_o.visible_glossy = bs_o.visible_transmission = True
    bs_o.parent = wake_root
    col.objects.link(bs_o)
    _kf_energy(bs_d, [(1, 0.0), (618, 0.0), (636, 2.2), (748, 2.2), (762, 0.0), (C.TOTAL_FRAMES, 0.0)])

    return {
        "world": world, "sun": sun_o, "fill": fill_o, "front34": f34_o, "impact_bounce": sp_o,
        "cutaway_interior": in_o, "cutaway_vapor": vp_o, "cutaway_front": cf_o,
        "bullet_key": bk_o, "bullet_rim": br_o, "bullet_sparkle": bs_o,
    }


def _build_concrete_proving_pad(col: Any, mats: dict[str, Any]) -> Any:
    """64m x 64m weathered concrete proving-ground pad flat at Z=0 across hero & barrier zone."""
    bm = bmesh.new()
    nx, ny, span = 48, 48, 64.0
    grid: list[list[Any]] = []
    for iy in range(ny + 1):
        row = []
        y = -14.0 + (iy / float(ny)) * span
        for ix in range(nx + 1):
            x = -span * 0.5 + (ix / float(nx)) * span
            r = math.hypot(x, y - 2.0)
            z = 0.0
            if r > 18.0:
                u = min(1.0, (r - 18.0) / 14.0)
                z = (0.04 * math.sin(x * 0.35) * math.cos(y * 0.28) + 0.16 * u * u) * u
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.material_index, f.smooth = 0, True
    return _finish_mesh("Env_Concrete_ProvingPad", bm, [mats["concrete_pad"]], col)


def _build_jersey_barriers(col: Any, mats: dict[str, Any]) -> Any:
    """Tightly-butted concrete Jersey barrier wall (ZERO vertical sky slits!) + wide-bay safety bollards."""
    bm = bmesh.new()
    prof = ((-0.30, 0.0), (0.30, 0.0), (0.30, 0.08), (0.14, 0.25), (0.09, 0.81), (-0.09, 0.81), (-0.14, 0.25), (-0.30, 0.08))
    # Continuous curved polyline nodes spaced 2.75m -> each block extends +/-1.42m so adjacent blocks butt tightly (ZERO gaps!)
    pts = [
        (-16.8, 9.2), (-14.1, 8.85), (-11.4, 8.5), (-8.6, 8.2), (-5.8, 7.9), (-3.0, 7.7),
        (-0.2, 7.6), (2.6, 7.7), (5.4, 7.9), (8.2, 8.3), (11.0, 8.7), (13.8, 9.1), (16.6, 9.5),
    ]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        seg_len = math.hypot(x1 - x0, y1 - y0)
        hl = 0.5 * seg_len + 0.06  # 6cm overlap at joint eliminates ALL vertical sky slits from every camera angle!
        yaw = math.atan2(y1 - y0, x1 - x0)
        tr = Matrix.Translation((cx, cy, 0.0)) @ Matrix.Rotation(yaw, 4, "Z")
        r0 = [bm.verts.new(tr @ Vector((-hl, py, pz))) for py, pz in prof]
        r1 = [bm.verts.new(tr @ Vector((hl, py, pz))) for py, pz in prof]
        n = len(prof)
        for k in range(n):
            nk = (k + 1) % n
            f = bm.faces.new((r0[k], r1[k], r1[nk], r0[nk]))
            f.material_index, f.smooth = 0, False
        bm.faces.new(list(reversed(r0))).material_index = 0
        bm.faces.new(r1).material_index = 0
        _add_box(bm, (cx, cy, 0.822), (0.42, 0.14, 0.024), bev=0.004, segs=2, mat_idx=1)

    # Wide proving-ground test-bay bollards (clear of 0036 bullet, 0128 impact, 0260/0868/0990 stand legs & GOYAL S MO!)
    for bx in (-12.5, -9.5, -6.5, -4.4, 6.0, 9.0, 12.0):
        _add_cyl(bm, (bx, 5.8, 0.0), (bx, 5.8, 0.88), 0.055, 0.055, segs=24, mat_idx=1)
        _add_cyl(bm, (bx, 5.8, 0.88), (bx, 5.8, 0.91), 0.055, 0.035, segs=24, mat_idx=2)
    return _finish_mesh("Env_ProvingYard_Barriers", bm, [mats["barrier_conc"], mats["barrier_stripe"], mats["cradle_steel"]], col)


def _build_pistol_firing_stand(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Mount real `pistol_glock_9mm.glb` on a steel proving-ground stand at X = PISTOL_MUZZLE_X aiming +X."""
    objs: list[Any] = []
    bm = bmesh.new()
    sx, sy = C.PISTOL_MUZZLE_X - 0.14, C.HOLE_Y
    _add_box(bm, (sx, sy, 0.018), (0.42, 0.36, 0.036), bev=0.005, segs=2, mat_idx=0)
    _add_cyl(bm, (sx, sy, 0.036), (sx, sy, 0.72), 0.028, 0.024, segs=24, mat_idx=0)
    _add_box(bm, (sx, sy, 0.735), (0.14, 0.09, 0.05), bev=0.004, segs=2, mat_idx=0)
    objs.append(_finish_mesh("Env_Pistol_Stand", bm, [mats["cradle_steel"]], col))

    glb = _EP_ASSETS / C.ASSET_IDS["pistol_glb"]
    if glb.is_file():
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.data.objects if o not in pre]
        for o in added:
            if o.type == "MESH":
                o.scale = (1.15, 1.15, 1.15)
                o.rotation_euler = Euler((math.radians(90.0), math.radians(-90.0), 0.0), "XYZ")
                o.location = (C.PISTOL_MUZZLE_X - 0.16, C.HOLE_Y, C.HOLE_Z - 0.02)
                if len(o.data.materials) == 0:
                    o.data.materials.append(mats["pistol_slide"])
                else:
                    for idx in range(len(o.data.materials)):
                        o.data.materials[idx] = mats["pistol_slide"]
                objs.append(o)
    return objs


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode C Golden-Hour Proving Ground environment with extended barriers & interior cutaway lights."""
    lights = _build_world_and_lights(col, local_roots["wake"])
    pad = _build_concrete_proving_pad(col, mats)
    barriers = _build_jersey_barriers(col, mats)
    pistol_stand = _build_pistol_firing_stand(col, mats)
    return {"lights": lights, "pad": pad, "barriers": barriers, "pistol_stand": pistol_stand}
