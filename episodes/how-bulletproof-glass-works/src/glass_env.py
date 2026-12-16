"""glass_env.py — Mode A Matte Teal Ballistics Studio, Optical Bench & Bokeh Props (<= 340 lines).

Exports `build_environment(col, mats, local_roots)` configuring:
- 4K `studio_small_09.exr` IBL gated by `camera_bg_linear=(0.016, 0.210, 0.286)`
- Softbox key + cyan-white edge rim + polycarbonate rim + warm copper kick + cross-section fill
- Precision machined optical ballistics bench flush beneath Frame_Base_Plinth (`Z = -0.340 m`)
- All 6 real `.glb` lab props staged strictly at `Y >= +0.86 m` in creamy bokeh (100% ray-clear).
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import glass_contract as C  # noqa: E402

# Flush with Frame_Base_Plinth bottom (-PANEL_HALF_Z - FRAME_RAIL_H - 0.042 = -0.340 m)
Z_BENCH_TOP = -C.PANEL_HALF_Z - C.FRAME_RAIL_H - 0.042
Z_BENCH_THICK = 0.060
Z_STUDIO_FLOOR = -1.500


def _link(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _finish_mesh(name: str, bm: bmesh.types.BMesh, mats_list: list[bpy.types.Material], col: bpy.types.Collection) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append material slots BEFORE bm.to_mesh
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return _link(bpy.data.objects.new(name, mesh), col)


def _add_box(bm: bmesh.types.BMesh, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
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


def _add_cyl(bm: bmesh.types.BMesh, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 24, mat_idx: int = 0) -> None:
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


def _build_world() -> bpy.types.World:
    """Mode A Matte Teal Ballistics Studio: 4K `studio_small_09.exr` IBL + teal camera/transmission cyclorama."""
    try:
        world = cc0.apply_hdri_world(
            "studio_small_09", res="4k", strength=0.76, rot_z_deg=28.0,
            camera_bg_linear=C.CYC_TEAL_LINEAR, camera_bg_strength=1.0,
        )
        nt = world.node_tree
        lp = next((n for n in nt.nodes if n.type == "LIGHT_PATH"), None)
        mx = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
        if lp is not None and mx is not None:
            for lk in list(mx.inputs["Fac"].links):
                nt.links.remove(lk)
            n_gt = nt.nodes.new("ShaderNodeMath")
            n_gt.operation = "GREATER_THAN"
            n_gt.inputs[1].default_value = 1.5
            nt.links.new(lp.outputs["Ray Depth"], n_gt.inputs[0])
            n_ct = nt.nodes.new("ShaderNodeMath")
            n_ct.operation, n_ct.use_clamp = "MAXIMUM", True
            nt.links.new(lp.outputs["Is Camera Ray"], n_ct.inputs[0])
            nt.links.new(lp.outputs["Is Transmission Ray"], n_ct.inputs[1])
            n_all = nt.nodes.new("ShaderNodeMath")
            n_all.operation, n_all.use_clamp = "MAXIMUM", True
            nt.links.new(n_ct.outputs["Value"], n_all.inputs[0])
            nt.links.new(n_gt.outputs["Value"], n_all.inputs[1])
            nt.links.new(n_all.outputs["Value"], mx.inputs["Fac"])
            if mx.inputs[2].is_linked:
                bg_cam = mx.inputs[2].links[0].from_node
                tc, d_vm = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
                d_vm.operation = "DISTANCE"
                d_vm.inputs[1].default_value = (0.04, 1.0, -0.02)
                nt.links.new(tc.outputs["Generated"], d_vm.inputs[0])
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
                mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.08, 0.62
                nt.links.new(d_vm.outputs["Value"], mr.inputs["Value"])
                vig = nt.nodes.new("ShaderNodeMix")
                vig.data_type, vig.clamp_factor = "RGBA", True
                vig.inputs[6].default_value = (0.015, 0.178, 0.244, 1.0)
                vig.inputs[7].default_value = (0.006, 0.090, 0.134, 1.0)
                nt.links.new(mr.outputs["Result"], vig.inputs[0])
                c_mix = nt.nodes.new("ShaderNodeMix")
                c_mix.data_type, c_mix.clamp_factor = "RGBA", True
                c_mix.inputs[6].default_value = (0.024, 0.245, 0.318, 1.0)
                nt.links.new(vig.outputs[2], c_mix.inputs[7])
                nt.links.new(lp.outputs["Is Camera Ray"], c_mix.inputs[0])
                nt.links.new(c_mix.outputs[2], bg_cam.inputs["Color"])
        return world
    except Exception as exc:  # noqa: BLE001
        print(f"[glass_env] HDRI offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("BG_TealStudioFallback")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*C.CYC_TEAL_LINEAR, 1.0), 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _make_teal_floor_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new("Mat_BG_Teal_StudioFloor")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.013, 0.168, 0.230, 1.0), 0.88
    for k, v in (
        ("Specular IOR Level", 0.14), ("Specular Tint", (0.08, 0.16, 0.20, 1.0)),
        ("Sheen Weight", 0.0), ("Sheen Tint", (0.02, 0.08, 0.11, 1.0)),
    ):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_optical_bench(col: bpy.types.Collection, mats: dict[str, Any]) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Machined ballistics optical bench (`X = -0.24..+1.56`, `Z = -0.340 m`) strictly clear of Ransom pistol rest."""
    bm = bmesh.new()
    # Heavy optical breadboard slab: X [-0.24..+1.56] (cx=+0.66, w=1.80), Y [-0.14..+1.30], Z [-0.400..-0.340]
    _add_box(bm, (0.66, 0.580, Z_BENCH_TOP - 0.5 * Z_BENCH_THICK), (1.80, 1.44, Z_BENCH_THICK), bev=0.004, segs=3, mat_idx=0)
    _add_box(bm, (0.66, -0.105, Z_BENCH_TOP + 0.0020), (1.72, 0.042, 0.0040), bev=0.0008, segs=2, mat_idx=1)
    _add_box(bm, (0.66, -0.143, Z_BENCH_TOP - 0.030), (1.80, 0.008, 0.044), bev=0.0015, segs=2, mat_idx=2)
    for i in range(-3, 28):
        maj = (i % 5 == 0)
        _add_box(bm, (i * 0.050, -0.116, Z_BENCH_TOP + 0.0044), (0.0016 if maj else 0.0010, 0.012 if maj else 0.007, 0.0008), 0.0, 1, 2)
    _add_box(bm, (0.66, -0.145, Z_BENCH_TOP - Z_BENCH_THICK + 0.004), (1.78, 0.005, 0.006), bev=0.0018, segs=3, mat_idx=1)
    _add_box(bm, (0.66, 0.505, Z_BENCH_TOP - Z_BENCH_THICK - 0.038), (1.56, 1.06, 0.076), bev=0.003, segs=2, mat_idx=1)
    _add_box(bm, (0.66, -0.026, Z_BENCH_TOP - Z_BENCH_THICK - 0.009), (1.58, 0.006, 0.008), bev=0.0022, segs=3, mat_idx=1)
    for lx in (-0.08, 1.40):
        for ly in (0.04, 0.96):
            _add_cyl(bm, (lx, ly, Z_STUDIO_FLOOR + 0.020), (lx, ly, Z_BENCH_TOP - Z_BENCH_THICK - 0.020), 0.038, 0.038, 24, 1)
            _add_cyl(bm, (lx, ly, Z_STUDIO_FLOOR), (lx, ly, Z_STUDIO_FLOOR + 0.026), 0.052, 0.046, 24, 2)
    _add_cyl(bm, (-0.08, 0.50, Z_STUDIO_FLOOR + 0.28), (1.40, 0.50, Z_STUDIO_FLOOR + 0.28), 0.022, 0.022, 20, 1)
    bench = _finish_mesh("Env_BallisticsOpticalBench", bm, [mats["bench_mat"], mats["steel_frame"], mats["rubber_clamp"], mats["stencil_brand"]], col)

    bm_fl = bmesh.new()
    _add_box(bm_fl, (-0.30, 1.20, Z_STUDIO_FLOOR - 0.010), (9.50, 7.50, 0.020), 0.0, 1, 0)
    floor = _finish_mesh("Env_TealStudioFloor", bm_fl, [_make_teal_floor_mat()], col)
    return bench, floor


def _iter_tree_meshes(root: bpy.types.Object):
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        cur = obj
        while cur is not None:
            if cur == root:
                yield obj
                break
            cur = cur.parent


def _boost_floodlight_lens(root: bpy.types.Object) -> None:
    """Give far off-axis studio floodlight glass a subtle warm practical bokeh glow."""
    for obj in _iter_tree_meshes(root):
        for slot in obj.material_slots:
            m = slot.material
            if m is None or "glass" not in m.name.lower() or not m.use_nodes:
                continue
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                if "Emission Color" in bsdf.inputs:
                    bsdf.inputs["Emission Color"].default_value = (1.0, 0.90, 0.72, 1.0)
                if "Emission Strength" in bsdf.inputs:
                    bsdf.inputs["Emission Strength"].default_value = 1.8


def _stage_bokeh_props(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    """Import & stage real `.glb` lab instrumentation props strictly at `Y >= +0.90 m`, clear of bullet backdrop."""
    _ = mats
    staged: dict[str, Any] = {}
    hero_aim = Vector((0.15, 0.0, 0.0))

    def _load(fname: str, rname: str, dim_m: float, ground_z0: bool = True) -> bpy.types.Object | None:
        fp = _ASSETS_DIR / fname
        if not fp.is_file():
            return None
        try:
            return cc0.import_3d_asset(fp, root_name=rname, collection=col, target_max_dim_m=dim_m, ground_z0=ground_z0)
        except Exception as exc:  # noqa: BLE001
            print(f"[glass_env] Asset import skipped for {fname}: {exc}", flush=True)
            return None

    opt_tripod = _load("optical_bench_tripod.glb", "Env_OpticalBenchTripod", 0.38, ground_z0=True)
    if opt_tripod is not None:
        opt_tripod.location = Vector((0.76, 1.02, Z_BENCH_TOP))
        opt_tripod.rotation_euler = Euler((0.0, 0.0, math.radians(-142.0)), "XYZ")
        staged["optical_bench_tripod"] = opt_tripod

    cam_pos = Vector((0.76, 1.02, Z_BENCH_TOP + 0.368))
    hs_cam = _load("high_speed_camera.glb", "Env_HighSpeedCamera", 0.34, ground_z0=True)
    if hs_cam is not None:
        d = hero_aim - cam_pos
        hs_cam.location = cam_pos
        hs_cam.rotation_euler = Euler((0.0, 0.0, math.atan2(d.y, d.x) + 0.5 * math.pi), "XYZ")
        staged["high_speed_camera"] = hs_cam

    full_tripod = _load("lab_tripod_full.glb", "Env_LabTripodFull", 1.56, ground_z0=True)
    if full_tripod is not None:
        # Placed well left & deep off-axis so ZERO black vertical pole tangent appears behind the glass frame at f=1450
        full_tripod.location = Vector((-2.85, 2.90, Z_STUDIO_FLOOR))
        full_tripod.rotation_euler = Euler((0.0, 0.0, math.radians(-18.0)), "XYZ")
        staged["lab_tripod_full"] = full_tripod

    # Move yellow worklight tripod far right off-axis so bullet flight backdrop (f=24..36) stays 100% clean teal!
    fl_pos = Vector((3.35, 1.35, Z_STUDIO_FLOOR))
    flood = _load("studio_flood_light.glb", "Env_StudioFloodLight", 1.88, ground_z0=True)
    if flood is not None:
        df = hero_aim - fl_pos
        flood.location = fl_pos
        flood.rotation_euler = Euler((0.0, 0.0, math.atan2(df.y, df.x) + 0.5 * math.pi), "XYZ")
        _boost_floodlight_lens(flood)
        staged["studio_flood_light"] = flood

    return staged


def _create_area_light(
    col: bpy.types.Collection, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size_x: float, size_y: float | None = None,
    spread_deg: float = 64.0, visible_glossy: bool = False, visible_transmission: bool = False,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    if size_y is not None:
        ld.shape, ld.size, ld.size_y = "RECTANGLE", float(size_x), float(size_y)
    else:
        ld.shape, ld.size = "SQUARE", float(size_x)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    d = Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    if hasattr(obj, "visible_transmission"):
        obj.visible_transmission = bool(visible_transmission)
    if hasattr(obj, "visible_glossy"):
        obj.visible_glossy = bool(visible_glossy)
    return _link(obj, col)


def _build_lights(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Calibrated AgX Mode A studio rig: neutral-cool backlight (zero green wash), crisp crack/edge rims & copper kick."""
    return {
        "key_softbox": _create_area_light(col, "Env_Key_Softbox_5400K", (-0.36, -0.62, 0.82), (0.14, 0.04, 0.0), 19.5, (1.00, 0.98, 0.95), 1.05, 0.58, 76.0, visible_glossy=False, visible_transmission=False),
        "bevel_rim_top": _create_area_light(col, "Env_Bevel_RimStrip_6600K", (0.14, -0.14, 0.96), (0.15, 0.02, 0.0), 17.5, (0.94, 0.98, 1.00), 0.78, 0.07, 56.0, visible_glossy=True, visible_transmission=False),
        "glass_backlight": _create_area_light(col, "Env_Glass_Backlight_NeutralIce", (0.15, 0.64, 0.02), (0.15, -0.50, 0.0), 32.0, (0.86, 0.94, 1.00), 0.72, 0.54, 82.0, visible_glossy=False, visible_transmission=False),
        "rim_cyan": _create_area_light(col, "Env_Rim_CyanWhite_7200K", (0.14, 0.68, 0.74), (0.15, 0.06, 0.0), 22.0, (0.84, 0.95, 1.00), 0.94, 0.12, 60.0, visible_glossy=True, visible_transmission=False),
        "crack_grazing_rim": _create_area_light(col, "Env_Crack_GrazingRim_7000K", (-0.48, 0.56, 0.52), (0.14, 0.02, 0.0), 18.0, (0.88, 0.96, 1.00), 0.62, 0.08, 52.0, visible_glossy=True, visible_transmission=False),
        "rim_polycarb": _create_area_light(col, "Env_RearRight_Rim_5200K", (0.92, 0.48, 0.46), (0.28, 0.02, 0.0), 22.0, (0.98, 0.92, 0.84), 0.44, 0.14, 58.0, visible_glossy=True, visible_transmission=False),
        "kick_copper": _create_area_light(col, "Env_Copper_Kick_3600K", (-0.28, -0.44, 0.04), (0.12, 0.0, 0.0), 14.5, (1.00, 0.86, 0.60), 0.36, None, 56.0, visible_glossy=False, visible_transmission=False),
        "fill_cutface": _create_area_light(col, "Env_CrossSection_Fill_6200K", (0.15, -0.62, -0.18), (0.15, 0.0, 0.02), 10.0, (0.92, 0.97, 1.00), 0.85, 0.28, 84.0, visible_glossy=False, visible_transmission=False),
        "pistol_rim": _create_area_light(col, "Env_Pistol_Rim_5600K", (-0.96, 0.44, 0.78), (-0.90, 0.0, -0.06), 14.0, (0.96, 0.99, 1.00), 0.90, 0.12, 58.0, visible_glossy=True, visible_transmission=False),
        "pistol_grazing": _create_area_light(col, "Env_Pistol_Grazing_4200K", (-1.42, -0.82, 0.26), (-0.88, -0.02, -0.10), 4.5, (1.00, 0.92, 0.80), 0.64, 0.12, 58.0, visible_glossy=False, visible_transmission=False),
    }


def build_environment(col: bpy.types.Collection, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode A Matte Teal Ballistics Studio HDRI, optical bench, bokeh instrumentation & lights."""
    _ = local_roots
    world = _build_world()
    bench, floor = _build_optical_bench(col, mats)
    props = _stage_bokeh_props(col, mats)
    lights = _build_lights(col)
    return {"world": world, "bench": bench, "floor": floor, "props": props, "lights": lights}


build_environment_and_lighting = build_environment
