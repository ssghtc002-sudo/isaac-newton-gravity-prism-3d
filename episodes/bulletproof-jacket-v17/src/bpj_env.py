"""
bpj_env.py — Environment & Multi-Mode Lighting TD for `bulletproof-jacket-v17`
("How 1 Inch of Armor Stops an AK-47 Bullet", V17 Real-Asset & Native-4K Standard).

Builds two spatially isolated, light-tight stages (40.0 m separation along +X):
  1. World 32-bit `.exr` HDRI IBL (`sunset_in_the_chalk_quarry`, fallback `kloppenheim_06_puresky`)
     at `res="2k"`, `strength=0.62`, `rot_z_deg=142.0` (with offline procedural golden-hour fallback).
  2. Stage 1 (`X = 0.0 m`, Beats 1 & 6 — Mode C Golden-Hour Military Proving Range):
     - Poly Haven 2K box-projected `stony_dirt_path` terrain spanning `[-18..+18] m`, strictly flat
       around `SHOOTER_POS` and `DEFENDER_POS` with gentle distant desert hills behind `Y > 8 m`.
     - Real Poly Haven 3D scanned props (`old_military_crate`, `wooden_military_crate`,
       `ammo_box`, `metal_jerrycan_green`) strictly behind `Y >= 2.2 m` (zero camera obstruction).
     - Subtle golden rim-lit airborne dust motes (`visible_shadow = False`).
     - Stage 1 lighting (keyframed ON `f=1..300, 2041..2280`, OFF `f=301..2040` with `CONSTANT` keys):
       118 deg golden-hour rim `SUN`, warm Rembrandt key `AREA`, cool sky shadow fill `AREA`,
       specular-only eye catchlight `DISK`, and dynamic AK-47 muzzle blast `POINT` (`0 -> 650 W -> 0`).
  3. Stage 2 (`X = 40.0 m`, Beats 2, 3, 4 & 5 — Mode A/D Illuminated Living-Chest Studio):
     - Watertight, light-tight matte dark-teal architectural studio chamber (`3.8 x 3.8 x 3.2 m`
       centered at `(40.0, 0.0, 1.37)`) blocking 100% of external outdoor HDRI/sun light.
     - Curved vertical+radial dark-teal studio gradient backdrop behind `Y = +1.4 m`.
     - Four dedicated macro `AREA` lights (keyframed ON `f=301..2040`, OFF otherwise with `CONSTANT` keys):
       5800K overhead surgical softbox, 3400K warm golden rim-kick, 6800K crisp clinical rim,
       and 5200K soft front-lower fill.

Public API:
  build_environment_and_lighting(col: bpy.types.Collection) -> dict[str, Any]
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any, Iterator

import bmesh
import bpy
from mathutils import Euler, Vector

# Ensure sibling `bpj_contract` and repo-root `src/cc0_assets` are importable locally & in Modal `/tmp`
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))
for _ancestor_idx in (3, 2, 1):
    if len(Path(__file__).resolve().parents) > _ancestor_idx:
        _cand = Path(__file__).resolve().parents[_ancestor_idx] / "src"
        if _cand.is_dir() and str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
            break

import bpj_contract as C  # noqa: E402
import cc0_assets as cc0  # noqa: E402


# ── Constants ──

_DARK_TEAL_LINEAR: tuple[float, float, float] = (0.008, 0.036, 0.048)  # Matte #13343d
_DARK_TEAL_EDGE_LINEAR: tuple[float, float, float] = (0.003, 0.013, 0.019)
_DARK_TEAL_HALO_LINEAR: tuple[float, float, float] = (0.017, 0.064, 0.084)

_STAGE1_WINDOWS: tuple[tuple[int, int], ...] = (C.BEATS["beat1"], C.BEATS["beat6"])
_STAGE2_WINDOWS: tuple[tuple[int, int], ...] = ((C.BEATS["beat2"][0], C.BEATS["beat5"][1]),)


# ── Blender 5.3 Safe Helpers ──

def _iter_action_fcurves(action: Any) -> Iterator[Any]:
    """Blender 4.x & 5.3.0 Slotted Actions safe FCurve iterator."""
    if action is None:
        return
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try:
            for fc in action.fcurves:
                yield fc
            return
        except Exception:  # noqa: BLE001
            pass
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", ()):
                for cbag in getattr(strip, "channelbags", ()):
                    for fc in getattr(cbag, "fcurves", ()):
                        yield fc


def _set_action_interpolation(id_block: Any, interpolation: str = "CONSTANT", data_path_prefix: str = "") -> None:
    """Set keyframe interpolation safely across Blender 5.3 Slotted Actions."""
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in _iter_action_fcurves(ad.action):
        if data_path_prefix and not fc.data_path.startswith(data_path_prefix):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = interpolation


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _aim_euler(src: tuple[float, float, float] | Vector, dst: tuple[float, float, float] | Vector) -> Euler:
    d = Vector(dst) - Vector(src)
    if d.length < 1e-6:
        return Euler((0.0, 0.0, 0.0), "XYZ")
    return d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ")


def _link_to_collection(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _keyframe_light_windows(
    light_obj: bpy.types.Object,
    on_energy: float,
    active_windows: tuple[tuple[int, int], ...],
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """
    Keyframe a light ON during `active_windows` and OFF (`energy=0.0`, `hide_render=True`)
    elsewhere using strict `CONSTANT` keyframes (Blender 5.3 Slotted Actions safe).
    """
    light_data = light_obj.data
    frames: set[int] = {1, total_frames}
    for f0, f1 in active_windows:
        if f0 > 1:
            frames.add(f0 - 1)
        frames.add(f0)
        frames.add(f1)
        if f1 < total_frames:
            frames.add(f1 + 1)

    for f in sorted(frames):
        is_on = any(f0 <= f <= f1 for f0, f1 in active_windows)
        light_data.energy = float(on_energy if is_on else 0.0)
        light_data.keyframe_insert("energy", frame=f)
        light_obj.hide_render = not is_on
        light_obj.hide_viewport = not is_on
        light_obj.keyframe_insert("hide_render", frame=f)
        light_obj.keyframe_insert("hide_viewport", frame=f)

    _set_action_interpolation(light_data, "CONSTANT", "energy")
    _set_action_interpolation(light_obj, "CONSTANT", "hide_")


def _keyframe_object_windows(
    obj: bpy.types.Object,
    active_windows: tuple[tuple[int, int], ...],
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """Keyframe `hide_render` / `hide_viewport` with strict `CONSTANT` interpolation."""
    frames: set[int] = {1, total_frames}
    for f0, f1 in active_windows:
        if f0 > 1:
            frames.add(f0 - 1)
        frames.add(f0)
        frames.add(f1)
        if f1 < total_frames:
            frames.add(f1 + 1)

    for f in sorted(frames):
        vis = any(f0 <= f <= f1 for f0, f1 in active_windows)
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert("hide_render", frame=f)
        obj.keyframe_insert("hide_viewport", frame=f)

    _set_action_interpolation(obj, "CONSTANT", "hide_")


def _create_area_light(
    col: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    shape: str = "RECTANGLE",
    size: float = 0.8,
    size_y: float = 0.6,
    spread_deg: float = 95.0,
    diffuse_factor: float | None = None,
    specular_factor: float | None = None,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = float(energy)
    ld.color = color
    ld.shape = shape
    ld.size = float(size)
    if shape == "RECTANGLE":
        ld.size_y = float(size_y)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    if diffuse_factor is not None and hasattr(ld, "diffuse_factor"):
        ld.diffuse_factor = float(diffuse_factor)
    if specular_factor is not None and hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)

    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(location)
    obj.rotation_euler = _aim_euler(location, target)
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    _link_to_collection(obj, col)
    return obj


# ── 1. 32-Bit `.exr` HDRI World ──

def _build_world_hdri() -> bpy.types.World:
    """
    Load 32-bit `.exr` HDRI (`sunset_in_the_chalk_quarry`, fallback `kloppenheim_06_puresky`)
    at `res="2k"`, `strength=0.62`, `rot_z_deg=142.0`. Falls back cleanly to a warm procedural
    golden-hour Nishita sky if completely offline.
    """
    primary_id = C.ASSET_IDS.get("hdri_stage1", "sunset_in_the_chalk_quarry")
    fallback_id = C.ASSET_IDS.get("hdri_stage1_fallback", "kloppenheim_06_puresky")

    for asset_id in (primary_id, fallback_id):
        try:
            world = cc0.apply_hdri_world(
                asset_id=asset_id,
                res="2k",
                strength=0.62,
                rot_z_deg=142.0,
            )
            print(f"[bpj_env] Loaded 32-bit EXR HDRI world: {asset_id} (2k, strength=0.62, rot_z=142deg)", flush=True)
            return world
        except Exception as exc:  # noqa: BLE001
            print(f"[bpj_env] HDRI {asset_id!r} unavailable ({exc}); trying fallback...", flush=True)

    # Offline procedural golden-hour sky fallback (never fails offline)
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("BPJ_GoldenHourFallbackWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_bg = nt.nodes.new("ShaderNodeBackground")
    n_bg.inputs["Strength"].default_value = 0.55

    n_sky = nt.nodes.new("ShaderNodeTexSky")
    n_sky.sky_type = "NISHITA"
    if hasattr(n_sky, "sun_elevation"):
        n_sky.sun_elevation = math.radians(14.0)
    if hasattr(n_sky, "sun_rotation"):
        n_sky.sun_rotation = math.radians(142.0)
    if hasattr(n_sky, "air_density"):
        n_sky.air_density = 1.6
    if hasattr(n_sky, "dust_density"):
        n_sky.dust_density = 2.4

    nt.links.new(n_sky.outputs["Color"], n_bg.inputs["Color"])
    nt.links.new(n_bg.outputs["Background"], n_out.inputs["Surface"])
    print("[bpj_env] Applied offline procedural Nishita golden-hour world fallback.", flush=True)
    return world


# ── 2. Stage 1 — Mode C Golden-Hour Military Proving Range (X = 0.0 m) ──

def _make_fallback_desert_dirt_material() -> bpy.types.Material:
    """Offline procedural arid stony-dirt PBR material matching `stony_dirt_path` look."""
    mat = bpy.data.materials.new("Mat_Stage1_StonyDirt_Fallback")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 0.35
    n_macro.inputs["Detail"].default_value = 10.0
    n_macro.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_gravel = nt.nodes.new("ShaderNodeTexNoise")
    n_gravel.inputs["Scale"].default_value = 6.5
    n_gravel.inputs["Detail"].default_value = 12.0
    n_gravel.inputs["Roughness"].default_value = 0.78
    nt.links.new(tc.outputs["Object"], n_gravel.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.14, 0.10, 0.065, 1.0)
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = (0.27, 0.19, 0.12, 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (0.37, 0.28, 0.18, 1.0)
    nt.links.new(n_macro.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(n_gravel.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_stage1_terrain(col: bpy.types.Collection) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Build Stage 1 Poly Haven 2K PBR terrain (`stony_dirt_path`, `box_projection=True`) spanning
    `[-18..+18] m`, strictly flat around `SHOOTER_POS` (`-1.65, 0, 0`) and `DEFENDER_POS`
    (`1.35, 0, 0`), with gentle distant desert hills behind `Y > 8 m`, plus grounded 3D desert pebbles.
    """
    ground_id = C.ASSET_IDS.get("ground_pbr", "stony_dirt_path")
    try:
        dirt_maps = cc0.fetch_polyhaven_pbr(ground_id, res="2k")
        dirt_mat = cc0.build_pbr_material(
            "Mat_Stage1_StonyDirt",
            dirt_maps,
            scale=0.38,
            box_projection=True,
            box_blend=0.25,
            normal_strength=1.15,
            roughness_mult=1.06,
            tint_rgba=(0.95, 0.85, 0.70, 1.0),
        )
        print(f"[bpj_env] Loaded Poly Haven 2K PBR terrain: {ground_id}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[bpj_env] Terrain PBR {ground_id!r} unavailable ({exc}); using procedural fallback.", flush=True)
        dirt_mat = _make_fallback_desert_dirt_material()

    # `bmesh.ops.create_grid(size=18.0)` produces exact half-extent [-18.0 .. +18.0] m in X and Y
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=96, y_segments=96, size=18.0)

    sx, sy, _ = C.SHOOTER_POS
    dx, dy, _ = C.DEFENDER_POS

    for v in bm.verts:
        vx, vy = v.co.x, v.co.y
        # Keep the entire proving-range lane around Shooter, Defender, camera corridor & crate zone flat
        d_shooter = math.hypot(vx - sx, vy - sy)
        d_defender = math.hypot(vx - dx, vy - dy)
        in_flat_lane = (-3.2 <= vx <= 3.8) and (-2.8 <= vy <= 4.2)

        if in_flat_lane or d_shooter < 1.35 or d_defender < 1.35:
            flat_fac = 0.0
        else:
            edge_dist = min(
                d_shooter - 1.35,
                d_defender - 1.35,
                max(0.0, max(-3.2 - vx, vx - 3.8, -2.8 - vy, vy - 4.2)),
            )
            flat_fac = _smoothstep(0.0, 2.6, edge_dist)

        undulation = (
            math.sin(vx * 0.55 + 0.3) * math.cos(vy * 0.48 - 0.25) * 0.042
            + math.sin(vx * 1.9 + vy * 1.5) * 0.014
        )

        # Gentle distant desert hills strictly behind Y > 8.0 m
        hill = 0.0
        if vy > 8.0:
            hf = (vy - 8.0) / 10.0
            ridge = (
                2.35
                + 1.15 * math.sin(vx * 0.24 + 0.7)
                + 0.65 * math.cos(vx * 0.52 - 0.4)
                + 0.35 * math.sin(vx * 0.95 + vy * 0.35)
            )
            hill = (hf ** 1.65) * max(0.25, ridge)

        v.co.z = undulation * flat_fac + hill

    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new("Stage1_RangeTerrain_Mesh")
    mesh.materials.append(dirt_mat)
    bm.to_mesh(mesh)
    bm.free()

    terrain_obj = bpy.data.objects.new("Stage1_RangeTerrain", mesh)
    terrain_obj.location = Vector(C.STAGE1_ORIGIN)
    _link_to_collection(terrain_obj, col)

    # Subtle grounded 3D desert pebbles (never under boots or camera rays)
    pebble_mat = bpy.data.materials.new("Mat_Stage1_DesertPebbles")
    pebble_mat.use_nodes = True
    pnt = pebble_mat.node_tree
    pbsdf = next(n for n in pnt.nodes if n.type == "BSDF_PRINCIPLED")
    pbsdf.inputs["Base Color"].default_value = (0.21, 0.17, 0.125, 1.0)
    pbsdf.inputs["Roughness"].default_value = 0.91
    if "Specular IOR Level" in pbsdf.inputs:
        pbsdf.inputs["Specular IOR Level"].default_value = 0.20

    rng = random.Random(1707)
    bm_p = bmesh.new()
    for _ in range(84):
        px = rng.uniform(-3.8, 4.2)
        py = rng.uniform(-0.6, 5.4)
        if math.hypot(px - sx, py - sy) < 0.65 or math.hypot(px - dx, py - dy) < 0.65:
            continue
        r = rng.uniform(0.012, 0.042)
        res = bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=r)
        scx, scy, scz = rng.uniform(0.8, 1.45), rng.uniform(0.8, 1.45), rng.uniform(0.32, 0.58)
        for v in res["verts"]:
            v.co.x = v.co.x * scx + px
            v.co.y = v.co.y * scy + py
            v.co.z = v.co.z * scz + r * scz * 0.30
    for f in bm_p.faces:
        f.smooth = True

    pmesh = bpy.data.meshes.new("Stage1_DesertPebbles_Mesh")
    pmesh.materials.append(pebble_mat)
    bm_p.to_mesh(pmesh)
    bm_p.free()

    pebbles_obj = bpy.data.objects.new("Stage1_DesertPebbles", pmesh)
    _link_to_collection(pebbles_obj, col)
    return terrain_obj, pebbles_obj


def _load_stage1_props(col: bpy.types.Collection) -> dict[str, bpy.types.Object | None]:
    """
    Load real Poly Haven 3D scanned military proving-range props strictly behind `Y >= 2.2 m`
    so they enrich golden-hour bokeh without ever obstructing camera rays (`Y <= -0.35 m`).
    """
    prop_specs: tuple[tuple[str, str, tuple[float, float, float], float, float], ...] = (
        ("old_military_crate", "PH_OldMilitaryCrate", (2.42, 3.05, 0.0), -22.0, 0.88),
        ("wooden_military_crate", "PH_WoodenMilitaryCrate", (-0.62, 3.35, 0.0), 16.0, 0.96),
        ("ammo_box", "PH_AmmoBox", (1.76, 2.55, 0.0), 28.0, 0.36),
        ("metal_jerrycan_green", "PH_MetalJerrycanGreen", (2.94, 2.48, 0.0), -42.0, 0.46),
    )

    loaded: dict[str, bpy.types.Object | None] = {}
    for asset_id, root_name, loc, rot_z_deg, target_dim in prop_specs:
        assert loc[1] >= 2.2, f"Stage 1 prop {asset_id} violates Y >= 2.2 m clearance: {loc}"
        try:
            root = cc0.load_polyhaven_model(
                asset_id=asset_id,
                res="2k",
                root_name=root_name,
                collection=col,
                target_max_dim_m=target_dim,
                ground_z0=True,
            )
            root.location = Vector(loc)
            root.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
            loaded[asset_id] = root
            print(f"[bpj_env] Placed Poly Haven prop {asset_id} at {loc}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[bpj_env] Offline/warning: could not load Poly Haven prop {asset_id!r}: {exc}", flush=True)
            loaded[asset_id] = None

    return loaded


def _build_stage1_dust_motes(col: bpy.types.Collection) -> bpy.types.Object:
    """
    Subtle golden airborne dust motes across `X in [-1.4, +1.8]`, `Y in [-0.4, +2.8]`,
    `Z in [0.8, 2.2]` (`visible_shadow = False`), softly rim-lit in golden-hour light.
    """
    mat = bpy.data.materials.new("Mat_Stage1_GoldenDustMotes")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.82, 0.50, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.74, 0.36, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 1.35

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.42
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    rng = random.Random(1747)
    bm = bmesh.new()
    for _ in range(130):
        mx = rng.uniform(-1.4, 1.8)
        my = rng.uniform(-0.4, 2.8)
        mz = rng.uniform(0.8, 2.2)
        # Keep immediate muzzle/eye macro axis uncluttered within 8 cm
        if math.hypot(mx - C.AK47_MUZZLE_WORLD[0], my) < 0.12 and abs(mz - 1.37) < 0.12:
            continue
        r = rng.uniform(0.0016, 0.0044)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        sx, sy, sz = rng.uniform(0.7, 1.35), rng.uniform(0.7, 1.35), rng.uniform(0.55, 1.15)
        for v in res["verts"]:
            v.co.x = v.co.x * sx + mx
            v.co.y = v.co.y * sy + my
            v.co.z = v.co.z * sz + mz

    mesh = bpy.data.meshes.new("Stage1_GoldenDustMotes_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()

    dust_obj = bpy.data.objects.new("Stage1_GoldenDustMotes", mesh)
    if hasattr(dust_obj, "visible_shadow"):
        dust_obj.visible_shadow = False
    _link_to_collection(dust_obj, col)

    # Gentle atmospheric golden-hour breeze drift across Beat 1 and Beat 6
    b1_1 = C.BEATS["beat1"][1]
    b6_0 = C.BEATS["beat6"][0]
    dust_obj.location = Vector((0.0, 0.0, 0.0))
    dust_obj.keyframe_insert("location", frame=1)
    dust_obj.location = Vector((0.06, 0.02, 0.025))
    dust_obj.keyframe_insert("location", frame=b1_1)
    dust_obj.location = Vector((0.02, -0.01, 0.005))
    dust_obj.keyframe_insert("location", frame=b6_0)
    dust_obj.location = Vector((0.08, 0.02, 0.03))
    dust_obj.keyframe_insert("location", frame=C.TOTAL_FRAMES)

    _keyframe_object_windows(dust_obj, _STAGE1_WINDOWS)
    return dust_obj


def _build_stage1_lighting(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """
    Build Stage 1 Golden-Hour Range lighting (keyframed ON Beat 1 & Beat 6,
    OFF during Stage 2 with `CONSTANT` keyframes) + dynamic AK-47 muzzle blast `POINT`.
    """
    # 1. Low 118 deg Golden-Hour rim SUN
    sun_d = bpy.data.lights.new("Stage1_GoldenHourSun", type="SUN")
    sun_d.energy = 3.2
    sun_d.color = (1.0, 0.72, 0.38)
    sun_d.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("Stage1_GoldenHourSun", sun_d)
    sun_obj.location = Vector((0.0, 0.0, 8.0))
    sun_obj.rotation_euler = Euler((math.radians(72.0), 0.0, math.radians(118.0)), "XYZ")
    _link_to_collection(sun_obj, col)
    _keyframe_light_windows(sun_obj, 3.2, _STAGE1_WINDOWS)

    # 2. Soft warm Rembrandt key AREA (14 W) aimed at Defender face & vest (sculptural golden shadow modeling)
    defender_face_vest = (1.26, -0.02, 1.48)
    key_obj = _create_area_light(
        col=col,
        name="Stage1_RembrandtWarmKey",
        location=(0.35, -1.65, 2.05),
        target=defender_face_vest,
        energy=14.0,
        color=(1.0, 0.84, 0.62),
        shape="RECTANGLE",
        size=1.10,
        size_y=1.35,
        spread_deg=72.0,
    )
    _keyframe_light_windows(key_obj, 14.0, _STAGE1_WINDOWS)

    # 2B. Dedicated AK-47 Steel & Bullet Tracking Rim Light (18 W) so Frame 1 & Beat 1B copper gleam!
    ak_rim_obj = _create_area_light(
        col=col,
        name="Stage1_AK47SteelRim",
        location=(-0.35, -0.55, 1.98),
        target=(0.10, 0.0, 1.37),
        energy=18.0,
        color=(1.0, 0.86, 0.66),
        shape="RECTANGLE",
        size=1.80,
        size_y=0.45,
        spread_deg=85.0,
    )
    _keyframe_light_windows(ak_rim_obj, 18.0, ((1, C.SUBSHOTS["1B"][1]), (C.EV["loop_whip_start"], C.TOTAL_FRAMES)))

    # 3. Cool sky shadow fill AREA (7 W)
    fill_obj = _create_area_light(
        col=col,
        name="Stage1_CoolSkyFill",
        location=(2.35, -1.25, 1.65),
        target=(1.28, -0.02, 1.45),
        energy=7.0,
        color=(0.60, 0.79, 1.0),
        shape="RECTANGLE",
        size=1.80,
        size_y=1.60,
        spread_deg=110.0,
    )
    _keyframe_light_windows(fill_obj, 7.0, _STAGE1_WINDOWS)

    # 4. Specular-only eye catchlight DISK (`diffuse_factor=0.0`, `specular_factor=2.2`)
    catch_loc = (0.62, -1.16, C.DEFENDER_EYES_WORLD[2] + 0.14)
    catch_obj = _create_area_light(
        col=col,
        name="Stage1_EyeCatchlight",
        location=catch_loc,
        target=C.DEFENDER_EYES_WORLD,
        energy=28.0,
        color=(1.0, 0.94, 0.84),
        shape="DISK",
        size=0.36,
        spread_deg=52.0,
        diffuse_factor=0.0,
        specular_factor=2.2,
    )
    if hasattr(catch_obj.data, "use_shadow"):
        catch_obj.data.use_shadow = False
    _keyframe_light_windows(catch_obj, 28.0, _STAGE1_WINDOWS)

    # 5. Dynamic AK-47 muzzle blast POINT light (`0 -> 130 W -> 0` around EV["ak47_fire"] — zero highlight blowout!)
    f_fire = int(C.EV["ak47_fire"])
    muzzle_d = bpy.data.lights.new("Stage1_AK47MuzzleBlast", type="POINT")
    muzzle_d.energy = 0.0
    muzzle_d.color = (1.0, 0.56, 0.16)
    muzzle_d.shadow_soft_size = 0.045
    muzzle_obj = bpy.data.objects.new("Stage1_AK47MuzzleBlast", muzzle_d)
    muzzle_obj.location = Vector(C.AK47_MUZZLE_WORLD)
    if hasattr(muzzle_obj, "visible_camera"):
        muzzle_obj.visible_camera = False
    _link_to_collection(muzzle_obj, col)

    pulse_keys: tuple[tuple[int, float], ...] = (
        (1, 0.0),
        (max(1, f_fire - 2), 0.0),
        (max(1, f_fire - 1), 55.0),
        (f_fire, 130.0),
        (f_fire + 1, 95.0),
        (f_fire + 2, 65.0),
        (f_fire + 4, 30.0),
        (f_fire + 6, 10.0),
        (f_fire + 8, 0.0),
        (C.BEATS["beat2"][0], 0.0),
        (C.BEATS["beat6"][0], 0.0),
        (C.TOTAL_FRAMES, 0.0),
    )
    for kf, energy_val in pulse_keys:
        muzzle_d.energy = float(energy_val)
        muzzle_d.keyframe_insert("energy", frame=kf)
    _set_action_interpolation(muzzle_d, "LINEAR", "energy")
    _keyframe_object_windows(muzzle_obj, ((max(1, f_fire - 2), f_fire + 8),))

    return {
        "sun": sun_obj,
        "key": key_obj,
        "fill": fill_obj,
        "catchlight": catch_obj,
        "muzzle_blast": muzzle_obj,
    }


# ── 3. Stage 2 — Mode A/D Illuminated Living-Chest Studio (X = 40.0 m) ──

def _make_stage2_chamber_material() -> bpy.types.Material:
    """Matte dark-teal architectural interior (`#13343d` linear `(0.008, 0.036, 0.048)`)."""
    mat = bpy.data.materials.new("Mat_Stage2_TealStudioChamber")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*_DARK_TEAL_LINEAR, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Subtle local-space architectural matte plaster micro-texture
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_stage2_backdrop_material() -> bpy.types.Material:
    """
    Subtle local-space vertical + radial dark-teal studio gradient backdrop behind `Y = +1.4 m`.
    Camera rays see the clean graded dark-teal halo so golden Kevlar, white UHMWPE, dark
    Boron-Carbide ceramic, crimson heart, and steel chef knife pop with crisp rim separation;
    diffuse/glossy bounce rays see matte dark-teal Principled BSDF (never washing out shadows).
    """
    mat = bpy.data.materials.new("Mat_Stage2_TealStudioBackdrop")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # 100% local Object-space coordinates centered on the backdrop object at (40.0, 1.46, 1.37)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Vertical gradient: normalized |Z| / 1.45 -> 0 at hero eye level (Z=1.37), 1 at top/bottom edges
    m_z_abs = nt.nodes.new("ShaderNodeMath")
    m_z_abs.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Z"], m_z_abs.inputs[0])

    m_z_norm = nt.nodes.new("ShaderNodeMapRange")
    m_z_norm.clamp = True
    m_z_norm.inputs["From Min"].default_value = 0.0
    m_z_norm.inputs["From Max"].default_value = 1.45
    m_z_norm.inputs["To Min"].default_value = 1.0
    m_z_norm.inputs["To Max"].default_value = 0.0
    m_z_norm.interpolation_type = "SMOOTHSTEP"
    nt.links.new(m_z_abs.outputs["Value"], m_z_norm.inputs["Value"])

    # Horizontal radial falloff: normalized |X| / 1.65 -> 1 behind hero axis, 0 at side edges
    m_x_abs = nt.nodes.new("ShaderNodeMath")
    m_x_abs.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["X"], m_x_abs.inputs[0])

    m_x_norm = nt.nodes.new("ShaderNodeMapRange")
    m_x_norm.clamp = True
    m_x_norm.inputs["From Min"].default_value = 0.0
    m_x_norm.inputs["From Max"].default_value = 1.65
    m_x_norm.inputs["To Min"].default_value = 1.0
    m_x_norm.inputs["To Max"].default_value = 0.0
    m_x_norm.interpolation_type = "SMOOTHSTEP"
    nt.links.new(m_x_abs.outputs["Value"], m_x_norm.inputs["Value"])

    m_pool = nt.nodes.new("ShaderNodeMath")
    m_pool.operation = "MULTIPLY"
    nt.links.new(m_z_norm.outputs["Result"], m_pool.inputs[0])
    nt.links.new(m_x_norm.outputs["Result"], m_pool.inputs[1])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*_DARK_TEAL_EDGE_LINEAR, 1.0)
    mid_el = ramp.color_ramp.elements.new(0.45)
    mid_el.color = (*_DARK_TEAL_LINEAR, 1.0)
    ramp.color_ramp.elements[2].position = 1.0
    ramp.color_ramp.elements[2].color = (*_DARK_TEAL_HALO_LINEAR, 1.0)
    nt.links.new(m_pool.outputs["Value"], ramp.inputs["Fac"])

    # Matte Principled BSDF for diffuse/glossy lighting interactions
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Controlled camera-ray-only self-lit studio gradient so backdrop never falls into crushed black
    emis = nt.nodes.new("ShaderNodeEmission")
    emis.inputs["Strength"].default_value = 0.62
    nt.links.new(ramp.outputs["Color"], emis.inputs["Color"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emis.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_stage2_studio(col: bpy.types.Collection) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Build Stage 2 watertight light-tight matte dark-teal studio chamber (`3.8 x 3.8 x 3.2 m`
    centered at `(40.0, 0.0, 1.37)`) + curved vertical studio gradient backdrop behind `Y = +1.4 m`.
    """
    cx, cy, cz = C.STAGE2_ORIGIN  # (40.0, 0.0, 1.37)

    # 1. Watertight double-shell light-tight chamber (inner 3.8x3.8x3.2 m, outer 4.04x4.04x3.44 m)
    chamber_mat = _make_stage2_chamber_material()
    bm = bmesh.new()

    # Inner shell (normals pointing inward toward the studio interior)
    inner = bmesh.ops.create_cube(bm, size=1.0)
    for v in inner["verts"]:
        v.co.x *= 3.80
        v.co.y *= 3.80
        v.co.z *= 3.20
    inner_faces = list(bm.faces)
    bmesh.ops.reverse_faces(bm, faces=inner_faces)

    # Outer shell (normals pointing outward — blocks 100% of external Stage 1 HDRI & Sun rays!)
    outer = bmesh.ops.create_cube(bm, size=1.0)
    for v in outer["verts"]:
        v.co.x *= 4.04
        v.co.y *= 4.04
        v.co.z *= 3.44

    chamber_mesh = bpy.data.meshes.new("Stage2_StudioChamber_Mesh")
    chamber_mesh.materials.append(chamber_mat)
    bm.to_mesh(chamber_mesh)
    bm.free()

    chamber_obj = bpy.data.objects.new("Stage2_StudioChamber", chamber_mesh)
    chamber_obj.location = Vector((cx, cy, cz))
    if hasattr(chamber_obj, "visible_shadow"):
        chamber_obj.visible_shadow = True
    _link_to_collection(chamber_obj, col)

    # 2. Curved cyclorama gradient backdrop behind Y = +1.4 m (`visible_shadow = False`)
    backdrop_mat = _make_stage2_backdrop_material()
    bm_bg = bmesh.new()
    segs_x, segs_z = 24, 12
    half_w, half_h = 1.72, 1.48

    verts_grid: list[list[Any]] = []
    for iz in range(segs_z + 1):
        row = []
        fz = -1.0 + 2.0 * (iz / float(segs_z))
        vz = fz * half_h
        for ix in range(segs_x + 1):
            fx = -1.0 + 2.0 * (ix / float(segs_x))
            vx = fx * half_w
            # Gentle studio cyclorama curve strictly at Y >= +1.40 m relative to Stage 2 center
            vy = 0.08 - 0.06 * (fx * fx)
            row.append(bm_bg.verts.new((vx, vy, vz)))
        verts_grid.append(row)

    for iz in range(segs_z):
        for ix in range(segs_x):
            f = bm_bg.faces.new(
                (
                    verts_grid[iz][ix],
                    verts_grid[iz][ix + 1],
                    verts_grid[iz + 1][ix + 1],
                    verts_grid[iz + 1][ix],
                )
            )
            f.smooth = True

    bg_mesh = bpy.data.meshes.new("Stage2_StudioBackdrop_Mesh")
    bg_mesh.materials.append(backdrop_mat)
    bm_bg.to_mesh(bg_mesh)
    bm_bg.free()

    backdrop_obj = bpy.data.objects.new("Stage2_StudioBackdrop", bg_mesh)
    backdrop_obj.location = Vector((cx, cy + 1.44, cz))
    if hasattr(backdrop_obj, "visible_shadow"):
        backdrop_obj.visible_shadow = False
    _link_to_collection(backdrop_obj, col)

    return chamber_obj, backdrop_obj


def _build_stage2_lighting(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """
    Build Stage 2 dedicated macro studio lights (keyframed ON `f=301..2040`, OFF otherwise
    with strict `CONSTANT` keyframes). Balanced for 0.45m macro inverse-square distance!
    """
    # 1. Cool-white overhead surgical softbox AREA (5800K, 6.0 W)
    s2_overhead = _create_area_light(
        col=col,
        name="Stage2_OverheadSurgicalSoftbox",
        location=(39.96, -0.35, 2.08),
        target=(40.03, 0.02, 1.37),
        energy=6.0,
        color=(0.965, 0.985, 1.000),
        shape="RECTANGLE",
        size=0.68,
        size_y=0.44,
        spread_deg=82.0,
    )
    _keyframe_light_windows(s2_overhead, 6.0, _STAGE2_WINDOWS)

    # 2. Warm golden rim-kick AREA (3400K, 4.2 W) grazing Kevlar splines & copper petals
    s2_warm_rim = _create_area_light(
        col=col,
        name="Stage2_WarmGoldenRimKick",
        location=(39.68, -0.25, 1.66),
        target=(40.02, 0.02, 1.37),
        energy=4.2,
        color=(1.000, 0.720, 0.380),
        shape="RECTANGLE",
        size=0.38,
        size_y=0.46,
        spread_deg=76.0,
    )
    _keyframe_light_windows(s2_warm_rim, 4.2, _STAGE2_WINDOWS)

    # 3. Crisp clinical rim AREA (6800K, 4.5 W) highlighting wet NIH HRA heart & Z-Anatomy ribs
    s2_clinical_rim = _create_area_light(
        col=col,
        name="Stage2_CrispClinicalRim",
        location=(40.32, 0.35, 1.58),
        target=(40.07, 0.01, 1.37),
        energy=4.5,
        color=(0.840, 0.925, 1.000),
        shape="RECTANGLE",
        size=0.34,
        size_y=0.44,
        spread_deg=75.0,
    )
    _keyframe_light_windows(s2_clinical_rim, 4.5, _STAGE2_WINDOWS)

    # 4. Soft front-lower fill AREA (5200K, 2.0 W) so zero layer falls into crushed black
    s2_fill = _create_area_light(
        col=col,
        name="Stage2_FrontLowerFill",
        location=(39.96, -0.78, 1.24),
        target=(40.03, 0.01, 1.37),
        energy=2.0,
        color=(1.000, 0.930, 0.845),
        shape="RECTANGLE",
        size=0.65,
        size_y=0.42,
        spread_deg=105.0,
    )
    _keyframe_light_windows(s2_fill, 2.0, _STAGE2_WINDOWS)

    # 5. Subtle wet-pericardium specular kicker DISK aimed at photoreal Blendkit Heart (`652dce3c`)
    s2_heart_spec = _create_area_light(
        col=col,
        name="Stage2_HeartWetSpecular",
        location=(C.LAYER_X["beating_heart"] - 0.14, -0.34, C.STAGE2_CENTER_Z + 0.16),
        target=(C.LAYER_X["beating_heart"], 0.0, C.STAGE2_CENTER_Z),
        energy=2.8,
        color=(1.0, 0.96, 0.92),
        shape="DISK",
        size=0.14,
        spread_deg=48.0,
        diffuse_factor=0.15,
        specular_factor=2.4,
    )
    if hasattr(s2_heart_spec.data, "use_shadow"):
        s2_heart_spec.data.use_shadow = False
    _keyframe_light_windows(s2_heart_spec, 2.8, ((C.BEATS["beat2"][0], C.BEATS["beat4"][1]),))

    return {
        "overhead_softbox": s2_overhead,
        "warm_golden_rim": s2_warm_rim,
        "clinical_rim": s2_clinical_rim,
        "front_lower_fill": s2_fill,
        "heart_wet_specular": s2_heart_spec,
    }


# ── Public Entrypoint ──

def build_environment_and_lighting(col: bpy.types.Collection) -> dict[str, Any]:
    """
    Build the complete V17 dual-stage environment and multi-mode Cycles lighting rig
    for `bulletproof-jacket-v17`.
    """
    world = _build_world_hdri()

    terrain_obj, pebbles_obj = _build_stage1_terrain(col)
    stage1_props = _load_stage1_props(col)
    dust_obj = _build_stage1_dust_motes(col)
    stage1_lights = _build_stage1_lighting(col)

    chamber_obj, backdrop_obj = _build_stage2_studio(col)
    stage2_lights = _build_stage2_lighting(col)

    return {
        "world": world,
        "stage1": {
            "terrain": terrain_obj,
            "pebbles": pebbles_obj,
            "props": stage1_props,
            "dust_motes": dust_obj,
            "lights": stage1_lights,
        },
        "stage2": {
            "chamber": chamber_obj,
            "backdrop": backdrop_obj,
            "lights": stage2_lights,
        },
        "lights": {
            "stage1_sun": stage1_lights["sun"],
            "stage1_key": stage1_lights["key"],
            "stage1_fill": stage1_lights["fill"],
            "stage1_catchlight": stage1_lights["catchlight"],
            "stage1_muzzle_blast": stage1_lights["muzzle_blast"],
            "stage2_overhead": stage2_lights["overhead_softbox"],
            "stage2_warm_rim": stage2_lights["warm_golden_rim"],
            "stage2_clinical_rim": stage2_lights["clinical_rim"],
            "stage2_fill": stage2_lights["front_lower_fill"],
        },
    }
