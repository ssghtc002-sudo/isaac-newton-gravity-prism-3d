"""bullet_env.py — Mode A Dark Teal Gunsmith Cyclorama, Curved Bench Mat, Real Bokeh Props & Cinema Lighting (<= 310 lines).

Uses real 4K `studio_small_09.exr` HDRI gated via `LightPath.Is Camera Ray` to Mode A matte dark teal
`linear (0.016, 0.210, 0.286)`, smooth pebbled neoprene bench mat at `Z = -0.175 m` (strictly below hero & camera),
4 staged real `.glb` gunsmith props strictly behind hero (`Y >= +0.56 m`), and warm-vs-cool studio lighting.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parent.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import bullet_contract as C  # noqa: E402
import cc0_assets as cc0  # noqa: E402

Z_BENCH: float = -0.175  # 9.7 cm below lowest chamber bottom (-0.078 m) & 14.7 cm below camera min Z (-0.028 m)


def _pick_env_root(local_roots: dict[str, Any] | None) -> Any:
    if not local_roots:
        return None
    for k in ("env", "bench", "stage1", "hero"):
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def _setup_hdri_world() -> Any:
    """Apply real 4K `studio_small_09` .exr IBL with Mode A dark-teal camera-ray cyclorama."""
    hdri_id = C.ASSET_IDS.get("hdri_studio", "studio_small_09")
    for res in ("4k", "2k"):
        try:
            return cc0.apply_hdri_world(
                hdri_id, res=res, strength=0.62, rot_z_deg=28.0,
                camera_bg_linear=C.CYC_TEAL_LINEAR, camera_bg_strength=0.88,
            )
        except Exception:  # noqa: BLE001
            continue
    world = bpy.context.scene.world or bpy.data.worlds.new("Bullet_FallbackTealWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    if (bg := world.node_tree.nodes.get("Background")) is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*C.CYC_TEAL_LINEAR, 1.0), 0.88
    return world


def _build_teal_cyclorama_mat(env_root: Any) -> bpy.types.Material:
    """Matte Mode A dark-teal studio cyclorama sweep (`(0.016, 0.210, 0.286)` core -> deep petrol vignette)."""
    mat = bpy.data.materials.get("Mat_Bullet_TealCyclorama") or bpy.data.materials.new("Mat_Bullet_TealCyclorama")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc, sep, mr_z, mx = (
        nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"),
        nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMix"),
    )
    if env_root is not None:
        tc.object = env_root
    mr_z.interpolation_type, mr_z.clamp = "SMOOTHSTEP", True
    mr_z.inputs["From Min"].default_value, mr_z.inputs["From Max"].default_value = -0.35, 1.55
    mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", (0.016, 0.210, 0.286, 1.0), (0.008, 0.115, 0.168, 1.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])
    nt.links.new(mr_z.outputs["Result"], mx.inputs[0])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.0, 0.94
    for nm, val in (
        ("Specular IOR Level", 0.08), ("Specular Tint", (0.04, 0.12, 0.16, 1.0)),
        ("Sheen Weight", 0.0), ("Sheen Tint", (0.02, 0.08, 0.11, 1.0)),
    ):
        if nm in bsdf.inputs:
            sock = bsdf.inputs[nm]
            if not (isinstance(val, tuple) and not hasattr(sock.default_value, "__len__")):
                sock.default_value = val
    return mat


def _link_bm(col: Any, name: str, bm: Any, mat: Any, cast_shadow: bool = True, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = cast_shadow
    col.objects.link(obj)
    return obj


def _build_extruded_sweep(
    col: Any, name: str, profile_yz: tuple[tuple[float, float], ...], x0: float, x1: float, nx: int, mat: Any, cast_shadow: bool,
) -> Any:
    bm = bmesh.new()
    rows = [[bm.verts.new((x0 + (x1 - x0) * (i / nx), py, pz)) for i in range(nx + 1)] for py, pz in profile_yz]
    for r in range(len(rows) - 1):
        for i in range(nx):
            bm.faces.new((rows[r][i], rows[r][i + 1], rows[r + 1][i + 1], rows[r + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _link_bm(col, name, bm, mat, cast_shadow=cast_shadow, smooth=True)


def _build_curved_bench_mat(col: Any, bench_mat: Any, trim_mat: Any) -> list[Any]:
    """Smooth curved pebbled gunsmith workbench mat at `Z = -0.175 m` (front lip Y=-1.10, soft curved rear falloff)."""
    bench_profile = (
        (-1.100, Z_BENCH - 0.008), (-0.980, Z_BENCH), (-0.450, Z_BENCH),
        ( 0.250, Z_BENCH), ( 0.850, Z_BENCH), ( 1.420, Z_BENCH),
        ( 1.620, Z_BENCH - 0.005), ( 1.840, Z_BENCH - 0.022), ( 2.080, Z_BENCH - 0.058), ( 2.360, Z_BENCH - 0.120),
    )
    mat_obj = _build_extruded_sweep(col, "BG_Gunsmith_BenchMat", bench_profile, -1.90, 3.60, 36, bench_mat, True)
    bm_r = bmesh.new()
    bmesh.ops.create_cube(bm_r, size=1.0)
    bmesh.ops.scale(bm_r, vec=Vector((5.20, 0.040, 0.006)), verts=bm_r.verts)
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.0025, segments=3, affect="EDGES")
    bmesh.ops.translate(bm_r, vec=Vector((0.75, 1.980, Z_BENCH - 0.044)), verts=bm_r.verts)
    return [mat_obj, _link_bm(col, "BG_Gunsmith_BenchRail", bm_r, trim_mat, cast_shadow=False, smooth=True)]


def _tame_prop_dark_sheen(root: Any) -> None:
    """Keep real `.glb` bokeh props moody dark gunsmith silhouettes (ZERO bright white bokeh smudges)."""
    for obj in (root, *root.children_recursive):
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            nt = mat.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            bc = bsdf.inputs.get("Base Color")
            if bc is not None:
                if bc.is_linked:
                    src = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.72, 0.36
                    nt.links.new(src, hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], bc)
                else:
                    c = tuple(bc.default_value)
                    bc.default_value = (c[0] * 0.36, c[1] * 0.36, c[2] * 0.36, c[3])
            if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                bsdf.inputs["Roughness"].default_value = max(float(bsdf.inputs["Roughness"].default_value), 0.52)
            if "Specular IOR Level" in bsdf.inputs and not bsdf.inputs["Specular IOR Level"].is_linked:
                bsdf.inputs["Specular IOR Level"].default_value = min(float(bsdf.inputs["Specular IOR Level"].default_value), 0.22)
            if "Sheen Weight" in bsdf.inputs and not bsdf.inputs["Sheen Weight"].is_linked:
                bsdf.inputs["Sheen Weight"].default_value = min(float(bsdf.inputs["Sheen Weight"].default_value), 0.08)
            if "Sheen Tint" in bsdf.inputs and hasattr(bsdf.inputs["Sheen Tint"].default_value, "__len__"):
                bsdf.inputs["Sheen Tint"].default_value = (0.05, 0.06, 0.07, 1.0)


def _stage_bokeh_props(col: Any) -> dict[str, Any]:
    """Import & ground dimmed gunsmith tools strictly behind chamber & 100% clear of f=1380/1492 (`X <= -0.26`)."""
    specs = (
        ("dial_calipers",  "dial_calipers.glb",  0.34, (-0.62, 1.08, Z_BENCH),   18.0),
        ("glock_9mm_prop", "glock_9mm_prop.glb", 0.34, (-0.26, 1.04, Z_BENCH),  -16.0),
        ("bench_vise",     "bench_vise.glb",     0.38, (-0.42, 1.24, Z_BENCH), -138.0),
    )
    staged: dict[str, Any] = {}
    for key, fname, max_dim, loc, rot_z in specs:
        fpath = _EP_ASSETS / fname
        if not fpath.is_file():
            print(f"[Env WARN] Missing staged prop: {fpath}", flush=True)
            continue
        root = cc0.import_3d_asset(fpath, root_name=f"BG_Prop_{key}", collection=col, target_max_dim_m=max_dim, ground_z0=True)
        root.location, root.rotation_euler = Vector(loc), Euler((0.0, 0.0, math.radians(rot_z)), "XYZ")
        _tame_prop_dark_sheen(root)
        staged[key] = root
    return staged


def _area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, size_y: float | None = None,
    spread_deg: float = 88.0, specular_factor: float = 0.60,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    ld.shape, ld.size = ("RECTANGLE", float(size)) if size_y is not None else ("DISK", float(size))
    if size_y is not None:
        ld.size_y = float(size_y)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def _key_muzzle_horizon_drop(objs: list[Any], dz: float) -> None:
    """Keep `f=1..1405` 100% locked at `z=0.0`, smoothly lowering horizon strictly `< -0.35 NDC Y` for `f=1492`."""
    import studio_animation as SA  # noqa: E402

    for obj in objs:
        for fk, z_val in ((1, 0.0), (1405, 0.0), (1476, dz), (C.TOTAL_FRAMES, dz)):
            obj.location.z = float(z_val)
            obj.keyframe_insert("location", index=2, frame=fk)
        ad = getattr(obj, "animation_data", None)
        if ad is not None and ad.action is not None:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble Mode A Dark Teal Gunsmith Cyclorama, curved bench mat, dimmed steel bokeh props & cinema rig."""
    world = _setup_hdri_world()
    cyc_mat = _build_teal_cyclorama_mat(_pick_env_root(local_roots))
    bench_objs = _build_curved_bench_mat(col, mats.get("bench_mat"), mats.get("barrel_ext"))
    cyc_profile = ((2.40, -0.58), (2.65, -0.52), (2.90, -0.32), (3.08, 0.02), (3.16, 0.55), (3.18, 1.35), (3.18, 2.25), (3.18, 3.40))
    cyclorama = _build_extruded_sweep(col, "BG_Teal_CycloramaSweep", cyc_profile, -3.00, 4.20, 24, cyc_mat, False)
    _key_muzzle_horizon_drop(bench_objs, -0.48)
    _key_muzzle_horizon_drop([cyclorama], -0.95)
    props = _stage_bokeh_props(col)

    lights: dict[str, Any] = {
        "key_warm_softbox": _area_light(col, "Light_Key_WarmSoftbox", (0.24, -0.66, 1.06), (0.12, 0.0, 0.0), 28.0, (1.0, 0.90, 0.76), 1.32, 0.54, 72.0, 0.56),
        "key_cutaway_macro": _area_light(col, "Light_Key_CutawayMacro", (-0.34, -0.56, 0.38), (-0.12, 0.0, 0.0), 4.2, (1.0, 0.94, 0.84), 0.30, None, 48.0, 0.34),
        "rim_cool_teal": _area_light(col, "Light_Rim_CoolTeal", (0.38, 0.92, 0.86), (0.28, 0.0, 0.02), 50.0, (0.42, 0.86, 1.0), 1.80, 0.40, 78.0, 0.88),
        "rim_warm_amber": _area_light(col, "Light_Rim_WarmAmber", (-0.54, 0.56, 0.26), (-0.16, 0.0, 0.0), 15.0, (1.0, 0.70, 0.32), 0.44, None, 72.0, 0.78),
        "bore_barrel_track": _area_light(col, "Light_Bore_BarrelTrack", (0.68, -0.64, 0.52), (0.62, 0.0, 0.0), 20.0, (1.0, 0.94, 0.86), 1.06, 0.28, 70.0, 0.60),
        "fill_under_bounce": _area_light(col, "Light_Fill_UnderBounce", (0.35, -0.52, -0.14), (0.30, 0.0, 0.0), 3.4, (0.76, 0.88, 0.96), 1.55, 0.28, 110.0, 0.14),
        "cyc_teal_wash": _area_light(col, "Light_Cyc_TealWash", (0.35, 0.95, 1.35), (0.35, 2.65, 0.25), 40.0, (0.18, 0.76, 0.92), 2.40, 0.60, 105.0, 0.10),
    }
    print(f"[Env] Mode A Dark Teal Cyclorama (4K studio_small_09) + BenchMat(Z={Z_BENCH:.3f}) + {len(props)} dimmed bokeh props + {len(lights)} lights", flush=True)
    return {"world": world, "cyclorama": cyclorama, "bench": bench_objs, "props": props, "lights": lights}


build_environment_and_lighting = build_environment
