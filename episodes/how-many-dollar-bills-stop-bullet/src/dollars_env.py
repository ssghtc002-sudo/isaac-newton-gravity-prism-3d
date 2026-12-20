"""dollars_env.py — Mode A Matte Teal Ballistics Studio, 4K `studio_small_09` HDRI, Warm Walnut Bench & Lights (<= 255 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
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
import dollars_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _link(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _finish_mesh(name: str, bm: bmesh.types.BMesh, mats_list: list[Any], col: bpy.types.Collection) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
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
            res = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=segs, affect="EDGES", clamp_overlap=True)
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
    """Mode A Matte Teal Ballistics Studio: 4K `studio_small_09.exr` IBL gated via `LightPath.Is Camera Ray`."""
    try:
        world = cc0.apply_hdri_world(
            C.ASSET_IDS["hdri_studio"], res="4k", strength=0.88, rot_z_deg=28.0,
            camera_bg_linear=C.CYC_TEAL_LINEAR, camera_bg_strength=1.0,
        )
        nt = world.node_tree
        lp = next((n for n in nt.nodes if n.type == "LIGHT_PATH"), None)
        mx = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
        if lp is not None and mx is not None and mx.inputs[2].is_linked:
            bg_cam = mx.inputs[2].links[0].from_node
            tc, d_vm = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
            d_vm.operation = "DISTANCE"
            d_vm.inputs[1].default_value = (0.0, 1.0, 0.0)
            nt.links.new(tc.outputs["Generated"], d_vm.inputs[0])
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.10, 0.74
            nt.links.new(d_vm.outputs["Value"], mr.inputs["Value"])
            vig = nt.nodes.new("ShaderNodeMix")
            vig.data_type, vig.clamp_factor = "RGBA", True
            vig.inputs[6].default_value = (*C.CYC_TEAL_LINEAR, 1.0)
            vig.inputs[7].default_value = (0.007, 0.095, 0.142, 1.0)
            nt.links.new(mr.outputs["Result"], vig.inputs[0])
            nt.links.new(vig.outputs[2], bg_cam.inputs["Color"])
        return world
    except Exception as exc:  # noqa: BLE001
        print(f"[dollars_env] HDRI fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("Dollars_TealStudio")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*C.CYC_TEAL_LINEAR, 1.0), 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _build_walnut_bench(col: bpy.types.Collection, mats: dict[str, Any]) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Heavy 78mm warm American walnut ballistic test bench + steel T-track + matte teal studio floor."""
    bm = bmesh.new()
    zt, th = C.Z_BENCH_TOP, 0.078
    # Beveled warm walnut tabletop (X: -0.96..+1.30, Y: -0.26..+1.18)
    _add_box(bm, (0.17, 0.46, zt - 0.5 * th), (2.26, 1.44, th), bev=0.005, segs=3, mat_idx=0)
    # Recessed brushed-steel ballistic T-track inset along bench front edge
    _add_box(bm, (0.17, -0.215, zt + 0.0018), (2.10, 0.032, 0.0036), bev=0.0008, segs=2, mat_idx=1)
    # Heavy welded dark-gunmetal steel apron & 4 tubular legs
    _add_box(bm, (0.17, 0.46, zt - th - 0.042), (1.98, 1.22, 0.084), bev=0.004, segs=2, mat_idx=2)
    for lx in (-0.72, 1.06):
        for ly in (-0.06, 0.96):
            _add_cyl(bm, (lx, ly, C.Z_STUDIO_FLOOR), (lx, ly, zt - th - 0.024), 0.040, 0.040, 24, 2)
            _add_cyl(bm, (lx, ly, C.Z_STUDIO_FLOOR), (lx, ly, C.Z_STUDIO_FLOOR + 0.026), 0.054, 0.046, 24, 1)
    bench = _finish_mesh("Env_WalnutBallisticBench", bm, [mats["walnut_bench"], mats["clamp_steel"], mats["clamp_gunmetal"]], col)

    bm_fl = bmesh.new()
    _add_box(bm_fl, (0.15, 1.20, C.Z_STUDIO_FLOOR - 0.012), (9.60, 7.60, 0.024), 0.0, 1, 0)
    m_fl = bpy.data.materials.new("Mat_Teal_StudioFloor")
    m_fl.use_nodes = True
    bsdf = next(n for n in m_fl.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.012, 0.165, 0.228, 1.0), 0.88
    floor = _finish_mesh("Env_TealStudioFloor", bm_fl, [m_fl], col)
    return bench, floor


def _stage_studio_props(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    """Stage real GLB coaxial 9mm test pistol far left (`X=-0.62m`) + bokeh studio gear (`Y>=+1.05m`)."""
    staged: dict[str, Any] = {}

    def _load(fname: str, rname: str, dim_m: float, ground_z0: bool = True) -> Any:
        fp = _ASSETS_DIR / fname
        if not fp.is_file():
            return None
        try:
            return cc0.import_3d_asset(fp, root_name=rname, collection=col, target_max_dim_m=dim_m, ground_z0=ground_z0)
        except Exception as exc:  # noqa: BLE001
            print(f"[dollars_env] {fname} skipped: {exc}", flush=True)
            return None

    pistol = _load(C.ASSET_IDS["pistol_glb"], "Env_BallisticPistol9mm", 0.34, ground_z0=False)
    if pistol is not None:
        pistol.location = Vector((-0.62, 0.0, -0.022))
        pistol.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(-90.0)), "XYZ")
        staged["pistol"] = pistol

    bm_pm = bmesh.new()
    _add_box(bm_pm, (-0.66, 0.0, C.Z_BENCH_TOP + 0.024), (0.13, 0.11, 0.048), bev=0.003, segs=2, mat_idx=0)
    _add_cyl(bm_pm, (-0.66, 0.0, C.Z_BENCH_TOP + 0.048), (-0.66, 0.0, -0.090), 0.018, 0.016, 24, 1)
    staged["pistol_mount"] = _finish_mesh("Env_PistolMount", bm_pm, [mats["clamp_gunmetal"], mats["clamp_steel"]], col)

    cam_bg = _load(C.ASSET_IDS["camera_glb"], "Env_BokehHighSpeedCam", 0.30, ground_z0=True)
    if cam_bg is not None:
        cam_bg.location = Vector((0.94, 1.12, C.Z_BENCH_TOP + 0.34))
        cam_bg.rotation_euler = Euler((0.0, 0.0, math.radians(-142.0)), "XYZ")
        staged["high_speed_cam"] = cam_bg

    tripod = _load(C.ASSET_IDS["tripod_glb"], "Env_BokehTripod", 0.36, ground_z0=True)
    if tripod is not None:
        tripod.location = Vector((0.94, 1.12, C.Z_BENCH_TOP))
        staged["tripod"] = tripod

    flood = _load(C.ASSET_IDS["flood_glb"], "Env_BokehFloodlight", 0.72, ground_z0=True)
    if flood is not None:
        flood.location = Vector((-0.78, 1.32, C.Z_BENCH_TOP))
        flood.rotation_euler = Euler((0.0, 0.0, math.radians(-32.0)), "XYZ")
        staged["flood"] = flood
    return staged


def _create_area_light(
    col: bpy.types.Collection, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size_x: float, size_y: float, spread_deg: float = 68.0,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    ld.shape, ld.size, ld.size_y = "RECTANGLE", float(size_x), float(size_y)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    d = Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    # Day-1 Guardrail: ALL AREA/POINT lights visible_camera=False, visible_glossy=False, visible_transmission=False!
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(obj, attr):
            setattr(obj, attr, False)
    return _link(obj, col)


def _build_lights(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Mode A Matte Teal Studio 6-light ballistic macro rig (ALL lights invisible to camera/glossy/transmission)."""
    cx = C.STACK_CX
    cav_fill = _create_area_light(
        col, "Env_Cavity_RakingFill", (cx, -0.46, -0.095), (cx, 0.008, 0.002),
        0.0, (1.00, 0.95, 0.86), 0.36, 0.045, 58.0,
    )
    f_open = int(C.EV["cutaway_open"])
    ld = cav_fill.data
    for fr, en in ((1, 0.0), (f_open - 1, 0.0), (f_open, 2.4), (C.TOTAL_FRAMES, 2.4)):
        ld.energy = float(en)
        ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "CONSTANT")

    return {
        "warm_key_4800k": _create_area_light(
            col, "Env_Key_Warm4800K", (cx - 0.72, -1.15, 0.88), (cx, 0.0, -0.02),
            72.0, (1.00, 0.94, 0.86), 1.10, 0.65, 66.0,
        ),
        "overhead_softbox": _create_area_light(
            col, "Env_Overhead_Softbox", (cx + 0.08, -0.22, 1.32), (cx, 0.0, 0.0),
            54.0, (0.98, 0.98, 0.96), 1.40, 0.55, 76.0,
        ),
        "front_fill_cool": _create_area_light(
            col, "Env_FrontFill_Cool", (cx + 0.52, -1.35, 0.14), (cx, 0.0, -0.03),
            30.0, (0.86, 0.95, 1.00), 1.25, 0.52, 84.0,
        ),
        "copper_rim_back": _create_area_light(
            col, "Env_Rim_WarmBack", (cx + 0.18, 0.96, 0.76), (cx, 0.0, 0.02),
            66.0, (1.00, 0.92, 0.80), 1.35, 0.28, 60.0,
        ),
        "macro_left_kick": _create_area_light(
            col, "Env_MacroLeft_Kick", (-0.82, -0.58, 0.56), (-0.04, 0.0, 0.0),
            7.5, (1.00, 0.96, 0.88), 0.72, 0.42, 62.0,
        ),
        "cavity_raking_fill": cav_fill,
    }


def build_environment(col: bpy.types.Collection, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode A Matte Teal Studio HDRI, warm walnut ballistic bench, GLB props & studio lights."""
    world = _build_world()
    bench, floor = _build_walnut_bench(col, mats)
    props = _stage_studio_props(col, mats)
    lights = _build_lights(col)
    return {"world": world, "bench": bench, "floor": floor, "props": props, "lights": lights}
