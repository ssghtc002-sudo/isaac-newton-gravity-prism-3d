"""
range_env.py — 2-Stage Multi-Mode Environment, 32-Bit EXR HDRI World IBL & Zero-Leak Lighting TD (v2.0)
for Episode `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
(Blender 5.3.0 Cycles OPTIX, 60 fps, 2100 frames, 35.0 s, V16 Forensic Native-4K Standard).

Public API:
    build_environment(col, mats: dict, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]

Architecture (ONLY 2 Ultra-Polished Zero-Leak Spatial Stages at X = 0.0 m & X = 30.0 m):
  - Unified 32-Bit `.exr` HDRI World (`cc0_assets.apply_hdri_world`):
      * Loads Poly Haven `aircraft_workshop_01` (2k `.exr`) for crisp metallic, copper, eye, and goggle
        reflections across both stages, with `CONSTANT`-keyframed World IBL `Background` strength via
        `C.iter_action_fcurves`:
          - `0.72` in Stage 1 (`f=1..810` & `f=1861..2100` — bright, clean `@zackdfilms` daylight range)
          - `0.50` in Stage 2 (`f=811..1860` — crisp studio IBL on golden Kevlar & copper bullet)
      * Camera rays gated cleanly via `LightPath.Is Camera Ray` (bright daylight sky in Stage 1, exact
        matte teal `#227e92` linear `(0.016, 0.210, 0.286)` in Stage 2).
  - Stage 1 (`STAGE1_ORIGIN = (0, 0, 0)`, Beats 1, 2, 3 `f=1..810` & Beat 7 `f=1861..2100` — Mode C
    Crisp Modern Daylight Proving Range):
      * Clean bright concrete range floor (`concrete_lab`), recessed firing lane markings
        (`range_accent_stripe`), clean architectural acoustic walls (`Y = +2.8 m`, `X = +4.4 m`,
        `X = -4.2 m` — `-Y` 100% unobstructed for all cameras `cam_y < -0.35 m`), charcoal ceiling
        (`Z = 3.4 m`) with 4 bright recessed `5600K` LED troffers (`troffer_led`), wide cool daylight
        architectural skylight (`6500K`), real CC0 props (`old_military_crate`, `plastic_crate_02`),
        and a high-speed Phantom camera on tripod in background (`Y = +1.8 m`).
      * Cinema Lighting Rig:
          - 4 overhead `5600K` troffer softboxes + wide `6500K` skylight + architectural wall wash
          - Dedicated Glock 19 Gen 5 soft key + crisp rim (Beat 1 & seamless Beat 7B loop!)
          - Dedicated 2.20 m Slow-Mo Copper Bullet Runway rig (Beat 2 `f=271..570`)
          - DRAMATIC GUNFIRE MUZZLE FLASH POINT LIGHT at `C.MUZZLE_WORLD`: `0 W` at `f=1..67`, blasts
            `4200 W` fiery orange-gold `(1.0, 0.52, 0.14)` at `EV["gun_fire"]=68`, organically decays
            `68 -> 78 -> 0 W` (strictly `0 W` at `f=1` & `f=2100` for seamless loop!)
          - SWAT Operator Studio-Grade Portrait Rig: clean warm key + subtle cool rim + MOLLE fill +
            dedicated `0.42 m` Eye Catchlight AREA (`58 W`, `diffuse_factor=0.14`, `specular_factor=1.80`)
            tracking `C.operator_eyes_world_at(f)` across Beat 3 recoil & Beat 7 funny finale!
  - Stage 2 (`STAGE2_ORIGIN = (30, 0, 1.35)`, Beats 4, 5, 6 `f=811..1860` — Mode A Clean Matte Teal
    Studio Cyclorama `#227e92`):
      * Seamless curved `teal_cyclorama` sweep wrapping cleanly behind `Y = +1.20 m` and below `Z = 0.85 m`
        (strictly clear of camera on `-Y`!).
      * Clean high-clarity studio 3-point softbox rig: broad overhead `5600K` diffuser softbox +
        warm-gold `3800K` top-front raking light + crisp cool `7200K` back-edge rim + balanced front-right
        fill + matte-teal sweep wash + subtle golden tension flash pulse synced to `EV["layer3_kevlar_hit"]=1140`.

Blender 5.3.0 Compliance:
  - Always appends materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)` (ZERO `.materials.clear()`).
  - Iterates Slotted Action F-curves exclusively via `C.iter_action_fcurves(action)`.
  - Routes `LightPath.Is Shadow Ray -> Transparent BSDF` on all transmissive glass materials.
  - Strict 180-degree camera clearance (`cam_y < -0.35 m`): ZERO walls, props, or lights obstruct cameras.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_THIS_FILE = Path(__file__).resolve()
_EPISODE_SRC = str(_THIS_FILE.parent)
_REPO_ROOT_SRC = str(_THIS_FILE.parents[3] / "src")
for _p in (_EPISODE_SRC, _REPO_ROOT_SRC):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets  # noqa: E402
import explainer_contract as C  # noqa: E402

# 5 Non-Overlapping Window Starts strictly matching C.PRE_CUT_FRAMES = {270, 570, 810, 1860}
WINDOW_CUTS: tuple[tuple[str, int], ...] = (
    ("beat1", 1),      # Stage 1: Glock 19 Gen 5 Macro, Fireball & Slow-Mo Exit (f=1..270)
    ("beat2", 271),    # Stage 1: 5.0s Unbroken Slow-Mo Copper Bullet Tracking (f=271..570)
    ("beat3", 571),    # Stage 1: SWAT Chest Impact, Vest Ripple & Recoil (f=571..810)
    ("stage2", 811),   # Stage 2: Continuous Unbroken 6-Layer Cutaway Glide — Beats 4, 5, 6 (f=811..1860)
    ("beat7", 1861),   # Stage 1: Funny SWAT Survivor Payoff & Exact Frame-1 Loop (f=1861..2100)
)

STAGE1_WINDOWS: tuple[str, ...] = ("beat1", "beat2", "beat3", "beat7")
STAGE2_WINDOWS: tuple[str, ...] = ("stage2",)

# Exact @zackdfilms Mode A matte teal (#227e92) in scene-linear RGB
TEAL_CYC_LINEAR: tuple[float, float, float] = (0.016, 0.210, 0.286)
# Clean bright daylight exterior tone for Stage 1 camera-ray world fallback
STAGE1_DAYLIGHT_BG_LINEAR: tuple[float, float, float] = (0.200, 0.270, 0.360)


# ============================================================================
# 1. BLENDER 5.3 COLLECTION, BMESH, KELVIN & SLOTTED-ACTION HELPERS
# ============================================================================

def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection | None = None) -> bpy.types.Object:
    """Link object exclusively into target collection `col`."""
    target = col if col is not None else bpy.context.scene.collection
    for c in list(obj.users_collection):
        if c != target:
            c.objects.unlink(obj)
    if obj.name not in target.objects:
        target.objects.link(obj)
    return obj


def _make_empty(
    name: str,
    col: bpy.types.Collection,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    display_size: float = 0.25,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = display_size
    emp.location = Vector(location)
    if parent is not None:
        emp.parent = parent
    return _link_obj(emp, col)


def _aim_quat(src: tuple[float, float, float], dst: tuple[float, float, float]) -> Quaternion:
    """Aim local `-Z` axis of a light/prop from `src` toward `dst` with `+Y` up."""
    d = Vector(dst) - Vector(src)
    if d.length < 1e-6:
        return Quaternion((1.0, 0.0, 0.0, 0.0))
    return d.normalized().to_track_quat("-Z", "Y")


def _aim_euler(src: tuple[float, float, float], dst: tuple[float, float, float]) -> Euler:
    return _aim_quat(src, dst).to_euler("XYZ")


def _kelvin_to_rgb(kelvin: float) -> tuple[float, float, float]:
    """Convert correlated color temperature (1800K..12000K) to scene-linear RGB for Cycles AgX."""
    t = max(1800.0, min(12000.0, float(kelvin))) / 100.0
    if t <= 66.0:
        r = 1.0
        g = max(0.0, min(1.0, (99.4708025861 * math.log(max(t, 1.0)) - 161.1195681661) / 255.0))
        if t <= 19.0:
            b = 0.0
        else:
            b = max(0.0, min(1.0, (138.5177312231 * math.log(t - 10.0) - 305.0447927307) / 255.0))
    else:
        r = max(0.0, min(1.0, (329.698727446 * ((t - 60.0) ** -0.1332047592)) / 255.0))
        g = max(0.0, min(1.0, (288.1221695283 * ((t - 60.0) ** -0.0755148492)) / 255.0))
        b = 1.0

    def _s2l(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (_s2l(r), _s2l(g), _s2l(b))


def _finalize_bmesh(
    bm: bmesh.types.BMesh,
    name: str,
    col: bpy.types.Collection,
    materials: list[bpy.types.Material] | None = None,
    smooth: bool = False,
    recalc_normals: bool = True,
    parent: bpy.types.Object | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Convert BMesh -> Mesh -> Object strictly obeying Blender 5.3 material-before-to_mesh rule."""
    if recalc_normals and len(bm.faces) > 0:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    # Blender 5.3 MANDATORY rule: append materials BEFORE bm.to_mesh(mesh)!
    if materials:
        for mat in materials:
            mesh.materials.append(mat)

    bm.to_mesh(mesh)
    bm.free()

    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if parent is not None:
        obj.parent = parent
    return _link_obj(obj, col)


def _add_box(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat_index: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
    bevel_width: float = 0.0,
    bevel_segments: int = 2,
) -> list[bmesh.types.BMFace]:
    """Add an oriented, optionally beveled rectangular solid directly into `bm`."""
    sx, sy, sz = size
    mat_scale = Matrix.Diagonal((sx, sy, sz, 1.0))
    mat_rot = Euler(rot_euler, "XYZ").to_matrix().to_4x4() if rot_euler is not None else Matrix.Identity(4)
    mat_trans = Matrix.Translation(Vector(center))
    xform = mat_trans @ mat_rot @ mat_scale

    res = bmesh.ops.create_cube(bm, size=1.0, matrix=xform)
    vert_set = set(res["verts"])
    faces = [f for f in bm.faces if all(v in vert_set for v in f.verts)]
    for f in faces:
        f.material_index = mat_index

    if bevel_width > 0.0:
        edges = list({e for f in faces for e in f.edges})
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel_width,
            segments=bevel_segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        for f in bev.get("faces", []):
            f.material_index = mat_index
        faces.extend(bev.get("faces", []))
    return faces


def _add_cylinder(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    radius: float,
    depth: float,
    segments: int = 18,
    mat_index: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
    cap_ends: bool = True,
    radius2: float | None = None,
) -> list[bmesh.types.BMFace]:
    mat_rot = Euler(rot_euler, "XYZ").to_matrix().to_4x4() if rot_euler is not None else Matrix.Identity(4)
    xform = Matrix.Translation(Vector(center)) @ mat_rot
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius if radius2 is None else radius2,
        depth=depth,
        matrix=xform,
    )
    vert_set = set(res["verts"])
    faces = [f for f in bm.faces if all(v in vert_set for v in f.verts)]
    for f in faces:
        f.material_index = mat_index
    return faces


def _add_strut(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    segments: int = 10,
    mat_index: int = 0,
) -> list[bmesh.types.BMFace]:
    """Add a cylinder connecting two arbitrary 3D points `p0 -> p1`."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-6:
        return []
    mid = 0.5 * (v0 + v1)
    rot_q = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())
    return _add_cylinder(
        bm,
        center=(mid.x, mid.y, mid.z),
        radius=radius,
        depth=length,
        segments=segments,
        mat_index=mat_index,
        rot_euler=tuple(rot_q.to_euler("XYZ")),
    )


def _set_fcurve_interp(anim_target: Any, interp: str = "CONSTANT", prefix: str | None = None) -> None:
    """Set keyframe interpolation on Blender 5.3 Slotted Actions (and 4.x Actions) via `C.iter_action_fcurves`."""
    ad = getattr(anim_target, "animation_data", None)
    if not ad or not ad.action:
        return
    for fc in C.iter_action_fcurves(ad.action):
        if prefix is not None and not fc.data_path.startswith(prefix):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def _key_visibility(
    obj: bpy.types.Object,
    visible_windows: tuple[str, ...],
    total_frames: int,
) -> None:
    """Gate object viewport/render visibility to specific named windows using `CONSTANT` keyframes."""
    vis_set = set(visible_windows)
    for win_name, cut_f in WINDOW_CUTS:
        if cut_f > total_frames:
            break
        is_vis = win_name in vis_set
        obj.hide_viewport = not is_vis
        obj.hide_render = not is_vis
        obj.keyframe_insert("hide_viewport", frame=cut_f)
        obj.keyframe_insert("hide_render", frame=cut_f)
    _set_fcurve_interp(obj, "CONSTANT", prefix="hide_")


def _key_stage_light_energy(
    light_obj: bpy.types.Object,
    energy_by_window: dict[str, float] | tuple[str, ...],
    on_energy: float = 0.0,
    total_frames: int = C.TOTAL_FRAMES,
) -> None:
    """
    Keyframe light `energy` cleanly per window and strictly `0.0` outside active windows
    with `CONSTANT` interpolation via `C.iter_action_fcurves` -> ZERO light leak across stages!
    """
    ld = light_obj.data
    if isinstance(energy_by_window, dict):
        lookup = energy_by_window
    else:
        lookup = {w: float(on_energy) for w in energy_by_window}

    for win_name, cut_f in WINDOW_CUTS:
        if cut_f > total_frames:
            break
        ld.energy = float(lookup.get(win_name, 0.0))
        ld.keyframe_insert("energy", frame=cut_f)
    _set_fcurve_interp(ld, "CONSTANT", prefix="energy")


def _key_pulsed_light_energy(
    light_obj: bpy.types.Object,
    keyframes: list[tuple[int, float, str]],
    total_frames: int,
) -> None:
    """
    Keyframe a pulsed light (`[(frame, energy, interp), ...]`) ensuring all inactive stage windows
    and loop endpoints (`f=1`, `f=total_frames`) receive strictly `0.0` (`CONSTANT`) while impact
    envelopes decay organically inside their active beat.
    """
    ld = light_obj.data
    merged: dict[int, tuple[float, str]] = {
        cut_f: (0.0, "CONSTANT") for _w, cut_f in WINDOW_CUTS if cut_f <= total_frames
    }
    merged[1] = (0.0, "CONSTANT")
    merged[total_frames] = (0.0, "CONSTANT")

    for frame, energy, interp in keyframes:
        if 1 <= frame <= total_frames:
            merged[int(frame)] = (float(energy), interp)

    for frame in sorted(merged.keys()):
        energy, _interp = merged[frame]
        ld.energy = energy
        ld.keyframe_insert("energy", frame=frame)

    ad = getattr(ld, "animation_data", None)
    if ad and ad.action:
        for fc in C.iter_action_fcurves(ad.action):
            if not fc.data_path.startswith("energy"):
                continue
            for kp in fc.keyframe_points:
                kf = int(round(kp.co.x))
                kp.interpolation = merged.get(kf, (0.0, "CONSTANT"))[1]


def _make_light(
    name: str,
    light_type: str,
    col: bpy.types.Collection,
    location: tuple[float, float, float],
    target: tuple[float, float, float] | None = None,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    energy: float = 100.0,
    parent: bpy.types.Object | None = None,
    shape: str = "RECTANGLE",
    size: float = 1.0,
    size_y: float = 1.0,
    spread_deg: float | None = None,
    spot_size_deg: float = 40.0,
    spot_blend: float = 0.35,
    shadow_soft_size: float = 0.05,
    diffuse_factor: float | None = None,
    specular_factor: float | None = None,
    visible_camera: bool = False,
    visible_transmission: bool = True,
) -> bpy.types.Object:
    """Create a physically tuned Cycles light aimed cleanly at `target`."""
    ld = bpy.data.lights.new(name=f"{name}_Data", type=light_type)
    ld.color = color
    ld.energy = float(energy)
    if light_type == "AREA":
        ld.shape = shape
        ld.size = float(size)
        if shape == "RECTANGLE":
            ld.size_y = float(size_y)
        if spread_deg is not None and hasattr(ld, "spread"):
            ld.spread = math.radians(float(spread_deg))
    elif light_type == "SPOT":
        ld.spot_size = math.radians(float(spot_size_deg))
        ld.spot_blend = float(spot_blend)
        ld.shadow_soft_size = float(shadow_soft_size)
    elif light_type == "POINT":
        ld.shadow_soft_size = float(shadow_soft_size)

    if diffuse_factor is not None and hasattr(ld, "diffuse_factor"):
        ld.diffuse_factor = float(diffuse_factor)
    if specular_factor is not None and hasattr(ld, "specular_factor"):
        ld.specular_factor = float(specular_factor)

    obj = bpy.data.objects.new(name=name, object_data=ld)
    obj.location = Vector(location)
    if target is not None:
        obj.rotation_euler = _aim_euler(location, target)
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = visible_camera
    if hasattr(obj, "visible_transmission"):
        obj.visible_transmission = visible_transmission
    if parent is not None:
        obj.parent = parent
    return _link_obj(obj, col)


# ============================================================================
# 2. ARCHITECTURAL & DEFENSIVE FALLBACK MATERIALS
# ============================================================================

def _make_simple_principled(
    name: str,
    base_color: tuple[float, float, float],
    roughness: float = 0.5,
    metallic: float = 0.0,
    spec_ior_level: float | None = None,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.12,
    emission_color: tuple[float, float, float] | None = None,
    emission_strength: float = 0.0,
    noise_scale: float = 0.0,
    bump_strength: float = 0.0,
    bump_distance: float = 0.002,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    n_bsdf.inputs["Roughness"].default_value = roughness
    n_bsdf.inputs["Metallic"].default_value = metallic
    if spec_ior_level is not None and "Specular IOR Level" in n_bsdf.inputs:
        n_bsdf.inputs["Specular IOR Level"].default_value = spec_ior_level
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = coat_weight
        n_bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if emission_color is not None and emission_strength > 0.0:
        n_bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        n_bsdf.inputs["Emission Strength"].default_value = emission_strength

    if noise_scale > 0.0 and bump_strength > 0.0:
        n_tc = nt.nodes.new("ShaderNodeTexCoord")
        n_noise = nt.nodes.new("ShaderNodeTexNoise")
        n_noise.inputs["Scale"].default_value = noise_scale
        n_noise.inputs["Detail"].default_value = 6.0
        n_noise.inputs["Roughness"].default_value = 0.62
        n_bump = nt.nodes.new("ShaderNodeBump")
        n_bump.inputs["Strength"].default_value = bump_strength
        n_bump.inputs["Distance"].default_value = bump_distance
        nt.links.new(n_tc.outputs["Object"], n_noise.inputs["Vector"])
        nt.links.new(n_noise.outputs["Fac"], n_bump.inputs["Height"])
        nt.links.new(n_bump.outputs["Normal"], n_bsdf.inputs["Normal"])

    nt.links.new(n_bsdf.outputs["BSDF"], n_out.inputs["Surface"])
    return mat


def _make_shadow_bypass_glass(
    name: str,
    tint_rgb: tuple[float, float, float] = (0.86, 0.94, 0.98),
    roughness: float = 0.03,
    ior: float = 1.52,
    transmission: float = 0.94,
) -> bpy.types.Material:
    """Laminated architectural/optical glass with mandatory Cycles Shadow-Ray bypass."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = (*tint_rgb, 1.0)
    n_bsdf.inputs["Roughness"].default_value = roughness
    n_bsdf.inputs["IOR"].default_value = ior
    tr_sock = n_bsdf.inputs.get("Transmission Weight") or n_bsdf.inputs.get("Transmission")
    if tr_sock is not None:
        tr_sock.default_value = transmission

    n_lp = nt.nodes.new("ShaderNodeLightPath")
    n_tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    n_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(n_lp.outputs["Is Shadow Ray"], n_mix.inputs["Fac"])
    nt.links.new(n_bsdf.outputs["BSDF"], n_mix.inputs[1])
    nt.links.new(n_tr.outputs["BSDF"], n_mix.inputs[2])
    nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])
    return mat


def _get_mat(
    mats: dict[str, Any],
    keys: str | tuple[str, ...],
    fallback_factory: Callable[[], bpy.types.Material],
) -> bpy.types.Material:
    key_list = (keys,) if isinstance(keys, str) else keys
    for k in key_list:
        mat = mats.get(k)
        if mat is not None:
            return mat
    created = fallback_factory()
    mats[key_list[0]] = created
    return created


def _ensure_env_materials(mats: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Resolve required v2.0 studio materials from `mats` with clean V16 `@zackdfilms` fallbacks."""
    r: dict[str, bpy.types.Material] = {}

    # Core required materials from explainer_materials.py
    r["concrete_lab"] = _get_mat(
        mats,
        ("concrete_lab", "concrete_floor"),
        lambda: _make_simple_principled(
            "Env_Fallback_ConcreteLab",
            (0.245, 0.255, 0.268),  # Clean bright architectural concrete (zero muddy shadows!)
            roughness=0.66,
            noise_scale=5.5,
            bump_strength=0.11,
            bump_distance=0.003,
        ),
    )
    r["range_accent_stripe"] = _get_mat(
        mats,
        ("range_accent_stripe", "range_stripe"),
        lambda: _make_simple_principled(
            "Env_Fallback_RangeAccentStripe",
            (0.68, 0.48, 0.08),
            roughness=0.52,
            noise_scale=20.0,
            bump_strength=0.04,
            bump_distance=0.0012,
        ),
    )
    r["range_stripe_white"] = _get_mat(
        mats,
        "range_stripe_white",
        lambda: _make_simple_principled(
            "Env_RangeDistanceStripeMinor",
            (0.62, 0.65, 0.68),
            roughness=0.56,
            noise_scale=20.0,
            bump_strength=0.03,
            bump_distance=0.0012,
        ),
    )
    r["charcoal_ceiling"] = _get_mat(
        mats,
        "charcoal_ceiling",
        lambda: _make_simple_principled(
            "Env_Fallback_CharcoalCeiling",
            (0.011, 0.012, 0.016),  # Mode C charcoal ceiling (#15161a)
            roughness=0.86,
            noise_scale=26.0,
            bump_strength=0.07,
            bump_distance=0.002,
        ),
    )
    r["troffer_led"] = _get_mat(
        mats,
        "troffer_led",
        lambda: _make_simple_principled(
            "Env_Fallback_TrofferLED",
            (0.96, 0.98, 1.00),
            roughness=0.18,
            emission_color=_kelvin_to_rgb(5600),
            emission_strength=12.0,
        ),
    )
    r["teal_cyclorama"] = _get_mat(
        mats,
        ("teal_cyclorama", "cobalt_teal_cyclorama"),
        lambda: _make_simple_principled(
            "Env_Fallback_TealCyclorama",
            TEAL_CYC_LINEAR,  # Exact @zackdfilms matte teal #227e92 -> (0.016, 0.210, 0.286)
            roughness=0.90,
            metallic=0.0,
            spec_ior_level=0.08,
        ),
    )
    r["brushed_steel"] = _get_mat(
        mats,
        ("brushed_steel", "steel_brushed"),
        lambda: _make_simple_principled(
            "Env_Fallback_BrushedSteel",
            (0.56, 0.59, 0.63),
            roughness=0.26,
            metallic=0.94,
            noise_scale=45.0,
            bump_strength=0.04,
            bump_distance=0.001,
        ),
    )
    r["ballistic_glass"] = _get_mat(
        mats,
        ("ballistic_glass", "skylight_glass"),
        lambda: _make_shadow_bypass_glass("Env_Fallback_BallisticGlass", (0.84, 0.93, 0.98), 0.03, 1.52, 0.93),
    )

    # Clean architectural Stage 1 accents (light-toned for instant black Glock & SWAT vest contrast!)
    r["wall_architectural"] = _get_mat(
        mats,
        "wall_architectural",
        lambda: _make_simple_principled(
            "Env_Range_ArchitecturalConcreteWall",
            (0.290, 0.305, 0.325),  # Clean bright architectural concrete
            roughness=0.74,
            noise_scale=6.5,
            bump_strength=0.09,
            bump_distance=0.003,
        ),
    )
    r["acoustic_slat_light"] = _get_mat(
        mats,
        "acoustic_slat_light",
        lambda: _make_simple_principled(
            "Env_Range_CleanAcousticSlat",
            (0.185, 0.200, 0.222),  # Crisp modern warm-slate architectural acoustic slat
            roughness=0.84,
            noise_scale=95.0,
            bump_strength=0.10,
            bump_distance=0.002,
        ),
    )
    r["acoustic_backing"] = _get_mat(
        mats,
        "acoustic_backing",
        lambda: _make_simple_principled(
            "Env_Range_AcousticShadowBacking",
            (0.055, 0.062, 0.072),  # Subtle shadow-reveal backing between architectural slats
            roughness=0.90,
            noise_scale=85.0,
            bump_strength=0.08,
            bump_distance=0.002,
        ),
    )
    r["dark_frame_steel"] = _get_mat(
        mats,
        "dark_frame_steel",
        lambda: _make_simple_principled(
            "Env_DarkFrameSteel",
            (0.048, 0.055, 0.064),
            roughness=0.34,
            metallic=0.86,
            noise_scale=38.0,
            bump_strength=0.03,
            bump_distance=0.0008,
        ),
    )
    r["skylight_daylight"] = _get_mat(
        mats,
        "skylight_daylight",
        lambda: _make_simple_principled(
            "Env_SkylightDaylightPlenum_6500K",
            (0.84, 0.92, 1.00),
            roughness=0.22,
            emission_color=_kelvin_to_rgb(6500),
            emission_strength=6.8,
        ),
    )
    r["phantom_body"] = _get_mat(
        mats,
        "phantom_body",
        lambda: _make_simple_principled(
            "Env_PhantomCameraBody",
            (0.028, 0.032, 0.038),
            roughness=0.36,
            metallic=0.35,
            coat_weight=0.12,
            noise_scale=280.0,
            bump_strength=0.05,
            bump_distance=0.0006,
        ),
    )
    r["phantom_accent"] = _get_mat(
        mats,
        "phantom_accent",
        lambda: _make_simple_principled(
            "Env_PhantomCineGoldAccent",
            (0.80, 0.60, 0.18),
            roughness=0.20,
            metallic=0.94,
        ),
    )
    r["phantom_tally_red"] = _get_mat(
        mats,
        "phantom_tally_red",
        lambda: _make_simple_principled(
            "Env_PhantomTallyLED",
            (1.00, 0.06, 0.04),
            roughness=0.14,
            emission_color=(1.00, 0.08, 0.04),
            emission_strength=7.5,
        ),
    )
    r["phantom_lens_glass"] = _get_mat(
        mats,
        "phantom_lens_glass",
        lambda: _make_shadow_bypass_glass("Env_PhantomLensGlass", (0.24, 0.44, 0.72), 0.018, 1.62, 0.88),
    )
    r["fallback_crate_olive"] = _make_simple_principled(
        "Env_FallbackMilitaryCrate",
        (0.14, 0.17, 0.10),
        roughness=0.66,
        noise_scale=18.0,
        bump_strength=0.11,
        bump_distance=0.003,
    )
    r["fallback_crate_polymer"] = _make_simple_principled(
        "Env_FallbackPolymerCrate",
        (0.10, 0.14, 0.18),
        roughness=0.44,
        coat_weight=0.08,
        noise_scale=420.0,
        bump_strength=0.08,
        bump_distance=0.0008,
    )
    return r


# ============================================================================
# 3. 32-BIT `.exr` HDRI WORLD (`cc0_assets.apply_hdri_world`) + PER-STAGE KEYS
# ============================================================================

def _build_world_hdri(total_frames: int) -> tuple[bpy.types.World, str]:
    """
    Configure the 32-bit Poly Haven `.exr` HDRI world (`aircraft_workshop_01`, 2k `.exr`) via
    `cc0_assets.apply_hdri_world(...)`, then keyframe World `Background` IBL strength with `CONSTANT`
    interpolation via `C.iter_action_fcurves`:
      - `0.72` in Stage 1 (`f=1..810` & `f=1861..2100` — bright, clean `@zackdfilms` daylight range)
      - `0.50` in Stage 2 (`f=811..1860` — crisp studio IBL on golden Kevlar & copper bullet)
    Camera rays are cleanly gated via `LightPath.Is Camera Ray` (bright daylight tone in Stage 1,
    exact matte teal `#227e92` linear `(0.016, 0.210, 0.286)` in Stage 2).
    """
    hdri_status = "exr:aircraft_workshop_01_2k"
    n_bg_ibl: bpy.types.Node | None = None
    n_bg_cam: bpy.types.Node | None = None

    try:
        world = cc0_assets.apply_hdri_world(
            asset_id="aircraft_workshop_01",
            res="2k",
            strength=0.72,
            rot_z_deg=28.0,
            camera_bg_linear=STAGE1_DAYLIGHT_BG_LINEAR,
            camera_bg_strength=1.0,
        )
        nt = world.node_tree
        for node in nt.nodes:
            if node.type == "BACKGROUND":
                if node.inputs["Color"].is_linked:
                    n_bg_ibl = node
                else:
                    n_bg_cam = node
    except Exception as exc:  # noqa: BLE001
        print(f"[range_env] Offline gradient fallback for HDRI 'aircraft_workshop_01': {exc}", flush=True)
        hdri_status = "fallback_gradient"
        scene = bpy.context.scene
        world = scene.world or bpy.data.worlds.new("ExplainerProvingRange_World")
        scene.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()

        n_out = nt.nodes.new("ShaderNodeOutputWorld")
        n_coord = nt.nodes.new("ShaderNodeTexCoord")
        n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        n_map = nt.nodes.new("ShaderNodeMapRange")
        n_map.inputs["From Min"].default_value = -0.35
        n_map.inputs["From Max"].default_value = 0.85
        n_ramp = nt.nodes.new("ShaderNodeValToRGB")
        elems = n_ramp.color_ramp.elements
        elems[0].position = 0.0
        elems[0].color = (0.08, 0.09, 0.11, 1.0)
        elems[1].position = 0.50
        elems[1].color = (0.32, 0.36, 0.42, 1.0)
        e2 = elems.new(1.0)
        e2.color = (0.76, 0.84, 0.94, 1.0)

        n_bg_ibl = nt.nodes.new("ShaderNodeBackground")
        n_bg_cam = nt.nodes.new("ShaderNodeBackground")
        n_lp = nt.nodes.new("ShaderNodeLightPath")
        n_mix = nt.nodes.new("ShaderNodeMixShader")

        nt.links.new(n_coord.outputs["Generated"], n_sep.inputs["Vector"])
        nt.links.new(n_sep.outputs["Z"], n_map.inputs["Value"])
        nt.links.new(n_map.outputs["Result"], n_ramp.inputs["Fac"])
        nt.links.new(n_ramp.outputs["Color"], n_bg_ibl.inputs["Color"])
        nt.links.new(n_lp.outputs["Is Camera Ray"], n_mix.inputs["Fac"])
        nt.links.new(n_bg_ibl.outputs["Background"], n_mix.inputs[1])
        nt.links.new(n_bg_cam.outputs["Background"], n_mix.inputs[2])
        nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])

    # Per-stage schedule: (frame, ibl_strength, cam_bg_linear_rgb, cam_bg_strength)
    world_schedule: list[tuple[int, float, tuple[float, float, float], float]] = [
        (1,    0.72, STAGE1_DAYLIGHT_BG_LINEAR, 1.00),  # Stage 1: Beats 1, 2, 3 (f=1..810)
        (811,  0.50, TEAL_CYC_LINEAR,           1.00),  # Stage 2: Beats 4, 5, 6 (f=811..1860, #227e92)
        (1861, 0.72, STAGE1_DAYLIGHT_BG_LINEAR, 1.00),  # Stage 1: Beat 7 & exact Frame-1 loop (f=1861..2100)
    ]

    for frame, ibl_str, cam_rgb, cam_str in world_schedule:
        if frame > total_frames:
            break
        if n_bg_ibl is not None:
            n_bg_ibl.inputs["Strength"].default_value = ibl_str
            n_bg_ibl.inputs["Strength"].keyframe_insert("default_value", frame=frame)
        if n_bg_cam is not None:
            n_bg_cam.inputs["Color"].default_value = (*cam_rgb, 1.0)
            n_bg_cam.inputs["Color"].keyframe_insert("default_value", frame=frame)
            n_bg_cam.inputs["Strength"].default_value = cam_str
            n_bg_cam.inputs["Strength"].keyframe_insert("default_value", frame=frame)

    _set_fcurve_interp(world.node_tree, "CONSTANT")
    _set_fcurve_interp(world, "CONSTANT")
    return world, hdri_status


# ============================================================================
# 4. REUSABLE ARCHITECTURAL PROP BUILDERS (CYCLORAMA, CRATES, PHANTOM CAMERA)
# ============================================================================

def _build_curved_cyclorama(
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    parent: bpy.types.Object,
    width_x: float,
    floor_z: float,
    y_front: float,
    y_back: float,
    wall_top_z: float,
    cove_radius: float = 0.42,
    cove_segs: int = 28,
    side_wing_curve: float = 0.45,
) -> bpy.types.Object:
    """Build a seamless studio infinity sweep (floor -> smooth quarter-cove -> back wall + gentle wings)."""
    bm = bmesh.new()
    y_cove_start = y_back - cove_radius
    z_cove_center = floor_z + cove_radius

    profile_yz: list[tuple[float, float]] = [
        (y_front, floor_z),
        (y_cove_start, floor_z),
    ]
    for i in range(1, cove_segs + 1):
        ang = -0.5 * math.pi + (0.5 * math.pi) * (i / float(cove_segs))
        py = y_cove_start + cove_radius * math.cos(ang)
        pz = z_cove_center + cove_radius * math.sin(ang)
        profile_yz.append((py, pz))
    profile_yz.append((y_back, wall_top_z))

    x_cols = 24
    half_w = 0.5 * width_x
    rings: list[list[bmesh.types.BMVert]] = []
    for ix in range(x_cols + 1):
        u = (ix / float(x_cols)) * 2.0 - 1.0
        px = u * half_w
        wing_pull = side_wing_curve * (abs(u) ** 3.2)
        col_verts: list[bmesh.types.BMVert] = []
        for py, pz in profile_yz:
            wall_blend = max(0.0, min(1.0, (py - y_cove_start) / max(cove_radius, 1e-4)))
            wy = py - wing_pull * wall_blend
            col_verts.append(bm.verts.new((px, wy, pz)))
        rings.append(col_verts)

    for ix in range(x_cols):
        r0 = rings[ix]
        r1 = rings[ix + 1]
        for ip in range(len(profile_yz) - 1):
            f = bm.faces.new((r0[ip], r1[ip], r1[ip + 1], r0[ip + 1]))
            f.material_index = 0

    return _finalize_bmesh(
        bm,
        name=name,
        col=col,
        materials=[mat],
        smooth=True,
        recalc_normals=False,
        parent=parent,
    )


def _build_fallback_crate(
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
    trim_mat: bpy.types.Material,
    dims: tuple[float, float, float],
    location: tuple[float, float, float],
    yaw_deg: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """Beveled multi-part fallback crate built ONLY when Poly Haven download is offline."""
    w, d, h = dims
    bm = bmesh.new()
    _add_box(bm, (0.0, 0.0, 0.5 * h), (w, d, h), mat_index=0, bevel_width=0.008, bevel_segments=2)
    _add_box(bm, (0.0, 0.0, h - 0.03), (w + 0.025, d + 0.025, 0.06), mat_index=0, bevel_width=0.005)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_box(
                bm,
                (sx * (0.5 * w - 0.02), sy * (0.5 * d - 0.02), 0.5 * h),
                (0.055, 0.055, h + 0.005),
                mat_index=1,
                bevel_width=0.003,
            )
    for sx in (-0.28 * w, 0.28 * w):
        _add_box(bm, (sx, -0.5 * d - 0.012, h - 0.075), (0.05, 0.02, 0.09), mat_index=1, bevel_width=0.002)

    return _finalize_bmesh(
        bm,
        name=name,
        col=col,
        materials=[mat, trim_mat],
        smooth=False,
        parent=parent,
        location=location,
        rotation=(0.0, 0.0, math.radians(yaw_deg)),
    )


def _build_phantom_camera_tripod(
    name: str,
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    location: tuple[float, float, float],
    yaw_deg: float,
    parent: bpy.types.Object,
) -> bpy.types.Object:
    """
    Build a high-speed Phantom Flex4K/VEO ballistic proving-range cinema camera mounted on a
    heavy-duty twin-tube fluid-head tripod (`Z = 0.00` seated feet, `Z ≈ 1.375 m` lens boreline).
    Local `+X` is forward (lens pointing axis).
    """
    bm = bmesh.new()
    # Material slots: 0=phantom_body, 1=dark_frame_steel, 2=brushed_steel,
    #                 3=phantom_accent, 4=phantom_lens_glass, 5=phantom_tally_red

    # ── 1) Heavy-Duty Twin-Tube Tripod Legs seated strictly at Z = 0.00 ──
    crown_z = 1.14
    foot_r = 0.36
    crown_r = 0.068
    mid_z = 0.56
    mid_r = 0.22

    _add_cylinder(bm, (0.0, 0.0, crown_z), radius=0.076, depth=0.065, segments=18, mat_index=1)
    _add_cylinder(bm, (0.0, 0.0, mid_z), radius=0.042, depth=0.036, segments=14, mat_index=1)

    for leg_i in range(3):
        ang = math.radians(leg_i * 120.0 + 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca

        foot_pt = (foot_r * ca, foot_r * sa, 0.015)
        mid_pt = (mid_r * ca, mid_r * sa, mid_z)
        for side in (-0.018, 0.018):
            top_pt = (crown_r * ca + side * ta, crown_r * sa + side * tb, crown_z - 0.015)
            mid_side = (mid_r * ca + side * 0.65 * ta, mid_r * sa + side * 0.65 * tb, mid_z)
            _add_strut(bm, top_pt, mid_side, radius=0.010, segments=10, mat_index=0)
        _add_strut(bm, mid_pt, foot_pt, radius=0.012, segments=10, mat_index=1)
        _add_strut(bm, (0.0, 0.0, mid_z), mid_pt, radius=0.007, segments=8, mat_index=1)
        _add_cylinder(bm, mid_pt, radius=0.024, depth=0.042, segments=12, mat_index=1)
        _add_cylinder(bm, (foot_pt[0], foot_pt[1], 0.012), radius=0.022, depth=0.024, segments=12, mat_index=0)

    # ── 2) Fluid Head, Quick-Release Plate & Pan Handle ──
    head_z = 1.23
    _add_box(bm, (0.0, 0.0, head_z), (0.14, 0.11, 0.10), mat_index=1, bevel_width=0.006)
    _add_box(bm, (0.01, 0.0, head_z + 0.058), (0.20, 0.095, 0.020), mat_index=2, bevel_width=0.003)
    _add_strut(bm, (-0.06, 0.055, head_z + 0.01), (-0.34, 0.085, head_z - 0.14), radius=0.0085, segments=10, mat_index=1)
    _add_strut(bm, (-0.28, 0.079, head_z - 0.105), (-0.35, 0.087, head_z - 0.145), radius=0.014, segments=10, mat_index=0)

    # ── 3) Iconic Boxy Phantom Flex4K/VEO High-Speed Body (center Z = 1.375) ──
    body_z = 1.375
    _add_box(bm, (-0.01, 0.0, body_z), (0.24, 0.145, 0.155), mat_index=0, bevel_width=0.008, bevel_segments=2)
    for sy in (-0.074, 0.074):
        _add_box(bm, (-0.02, sy, body_z), (0.16, 0.008, 0.095), mat_index=1, bevel_width=0.002)
        for vx in (-0.06, -0.03, 0.00, 0.03):
            _add_box(bm, (vx, sy * 1.04, body_z), (0.010, 0.005, 0.065), mat_index=2)
    _add_box(bm, (-0.01, 0.0, body_z + 0.125), (0.19, 0.028, 0.024), mat_index=1, bevel_width=0.004)
    _add_box(bm, (-0.08, 0.0, body_z + 0.098), (0.024, 0.024, 0.048), mat_index=1, bevel_width=0.002)
    _add_box(bm, (0.06, 0.0, body_z + 0.098), (0.024, 0.024, 0.048), mat_index=1, bevel_width=0.002)
    _add_box(bm, (-0.158, 0.0, body_z - 0.006), (0.056, 0.105, 0.128), mat_index=1, bevel_width=0.005)
    for bz in (-0.035, 0.015):
        _add_cylinder(
            bm,
            (-0.132, 0.058, body_z + bz),
            radius=0.008,
            depth=0.020,
            segments=10,
            mat_index=2,
            rot_euler=(0.0, math.pi * 0.5, 0.0),
        )
    _add_box(bm, (0.108, 0.038, body_z + 0.058), (0.010, 0.024, 0.014), mat_index=5, bevel_width=0.001)

    # ── 4) Telephoto Cine Prime Lens, Gold Focus Ring, Matte Box & Front Glass ──
    lens_y_rot = (0.0, math.pi * 0.5, 0.0)
    _add_cylinder(bm, (0.122, 0.0, body_z), radius=0.046, depth=0.026, segments=22, mat_index=2, rot_euler=lens_y_rot)
    _add_cylinder(bm, (0.205, 0.0, body_z), radius=0.041, depth=0.145, segments=24, mat_index=0, rot_euler=lens_y_rot)
    _add_cylinder(bm, (0.178, 0.0, body_z), radius=0.0445, depth=0.016, segments=24, mat_index=3, rot_euler=lens_y_rot)
    _add_cylinder(bm, (0.228, 0.0, body_z), radius=0.044, depth=0.014, segments=24, mat_index=1, rot_euler=lens_y_rot)
    _add_box(bm, (0.295, 0.0, body_z), (0.055, 0.132, 0.098), mat_index=0, bevel_width=0.004)
    _add_cylinder(bm, (0.278, 0.0, body_z), radius=0.037, depth=0.012, segments=22, mat_index=4, rot_euler=lens_y_rot)

    return _finalize_bmesh(
        bm,
        name=name,
        col=col,
        materials=[
            m["phantom_body"],
            m["dark_frame_steel"],
            m["brushed_steel"],
            m["phantom_accent"],
            m["phantom_lens_glass"],
            m["phantom_tally_red"],
        ],
        smooth=False,
        parent=parent,
        location=location,
        rotation=(0.0, 0.0, math.radians(yaw_deg)),
    )


# ============================================================================
# 5. STAGE 1 — CRISP MODERN DAYLIGHT PROVING RANGE (`X = 0.0 m`, Mode C)
# ============================================================================

def _build_stage1_range(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any], dict[str, Any]]:
    """
    Stage 1 (`STAGE1_ORIGIN = (0, 0, 0)`, Beats 1, 2, 3 `f=1..810` & Beat 7 `f=1861..2100`):
      - Clean bright concrete range floor (`concrete_lab`) & recessed firing lane markings
        (`range_accent_stripe`) across the 2.20 m slow-mo flight corridor.
      - Clean architectural acoustic back wall (`Y = +2.8 m`, `X = +4.4 m`, `X = -4.2 m` — `-Y` 100% open!).
      - Charcoal drop ceiling (`Z = 3.4 m`, `charcoal_ceiling`) with 4 bright recessed `5600K` LED
        troffers (`troffer_led`) & wide cool daylight architectural skylight (`6500K`).
      - Real Poly Haven CC0 props (`old_military_crate`, `plastic_crate_02`) + high-speed Phantom camera
        on tripod in background (`Y = +1.8 m`).
      - Bright clean cinema lighting rig: Glock 19 Gen 5 Beat-1 macro rig, 2.20 m Beat-2 slow-mo copper
        bullet runway rig, dramatic `4200 W` gunfire muzzle flash POINT light (`f=68..78`), and studio-grade
        SWAT Operator portrait lighting with dedicated `0.42 m` Eye Catchlight AREA (`58 W`,
        `diffuse_factor=0.14`, `specular_factor=1.80`) tracking `C.operator_eyes_world_at(f)`.
    """
    root = _make_empty("Stage1_ProvingRange_Root", col, location=C.STAGE1_ORIGIN)
    objs: dict[str, Any] = {}
    cc0_props: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    x_min, x_max = -4.20, 4.40
    y_min, y_max = -3.40, 2.80
    z_floor, z_ceil = C.RANGE_FLOOR_Z, C.RANGE_CEILING_Z  # 0.00 .. 3.40 m
    room_w = x_max - x_min
    room_d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    wall_t = 0.22

    # ── 1A. Clean Bright Concrete Floor (`concrete_lab`) & Architectural Walls (`-Y` 100% OPEN) ──
    bm_floor = bmesh.new()
    _add_box(bm_floor, (cx, cy, z_floor - 0.09), (room_w + 0.30, room_d + 0.30, 0.18), mat_index=0)
    objs["range_floor"] = _finalize_bmesh(
        bm_floor,
        name="Env_Range_ConcreteFloor",
        col=col,
        materials=[m["concrete_lab"]],
        smooth=False,
        parent=root,
    )

    bm_walls = bmesh.new()
    # Back wall (`Y = +2.80 m`), Right wall (`X = +4.40 m`), Left wall (`X = -4.20 m`)
    _add_box(bm_walls, (cx, y_max + 0.5 * wall_t, 0.5 * z_ceil), (room_w + 0.36, wall_t, z_ceil), mat_index=0)
    _add_box(bm_walls, (x_max + 0.5 * wall_t, cy, 0.5 * z_ceil), (wall_t, room_d + 0.36, z_ceil), mat_index=0)
    _add_box(bm_walls, (x_min - 0.5 * wall_t, cy, 0.5 * z_ceil), (wall_t, room_d + 0.36, z_ceil), mat_index=0)

    # Clean architectural concrete structural pilasters along `+Y`, `+X`, and `-X`
    for px in (-4.05, -2.00, 0.10, 2.20, 4.25):
        _add_box(bm_walls, (px, y_max - 0.07, 0.5 * z_ceil), (0.20, 0.14, z_ceil), mat_index=0, bevel_width=0.008)
    for py in (-2.0, -0.2, 1.4, 2.65):
        _add_box(bm_walls, (x_max - 0.08, py, 0.5 * z_ceil), (0.16, 0.22, z_ceil), mat_index=0, bevel_width=0.008)
        _add_box(bm_walls, (x_min + 0.08, py, 0.5 * z_ceil), (0.16, 0.22, z_ceil), mat_index=0, bevel_width=0.008)

    # Sleek anodized baseboard kickplates & horizontal datum rail (mat_index=1)
    _add_box(bm_walls, (cx, y_max - 0.015, 0.07), (room_w, 0.03, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_walls, (x_max - 0.015, cy, 0.07), (0.03, room_d, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_walls, (x_min + 0.015, cy, 0.07), (0.03, room_d, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_walls, (cx, y_max - 0.045, 1.06), (room_w - 0.20, 0.04, 0.048), mat_index=1, bevel_width=0.004)
    _add_box(bm_walls, (x_max - 0.045, cy, 1.06), (0.04, room_d - 0.20, 0.048), mat_index=1, bevel_width=0.004)

    objs["range_walls"] = _finalize_bmesh(
        bm_walls,
        name="Env_Range_ArchitecturalWalls",
        col=col,
        materials=[m["wall_architectural"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # ── 1B. Clean Architectural Acoustic Slat Bays along `Y = +2.80 m` & `X = +4.40 m` ──
    bm_baffles = bmesh.new()
    # Back wall acoustic bays between pilasters (Z: 0.44..3.06 — clean bright contrast behind black gear!)
    for bx0, bx1 in ((-3.88, -2.18), (-1.82, -0.08), (0.28, 2.02), (2.38, 4.08)):
        bw = bx1 - bx0
        bcx = 0.5 * (bx0 + bx1)
        _add_box(bm_baffles, (bcx, y_max - 0.022, 1.75), (bw + 0.03, 0.024, 2.62), mat_index=1, bevel_width=0.003)
        n_slats = max(14, int(bw / 0.105))
        pitch = bw / float(n_slats)
        for i in range(n_slats):
            sx = bx0 + (i + 0.5) * pitch
            depth_y = 0.056 if (i % 2 == 0) else 0.038
            _add_box(
                bm_baffles,
                (sx, y_max - 0.034 - 0.5 * depth_y, 1.75),
                (pitch * 0.64, depth_y, 2.50),
                mat_index=0,
                bevel_width=0.004,
            )

    # Right ballistic stop-wall (`X = +4.40 m`) clean architectural acoustic panels
    for by0, by1 in ((-1.75, -0.38), (-0.02, 1.22), (1.58, 2.48)):
        bd = by1 - by0
        bcy = 0.5 * (by0 + by1)
        _add_box(bm_baffles, (x_max - 0.022, bcy, 1.75), (0.024, bd + 0.03, 2.62), mat_index=1, bevel_width=0.003)
        n_slats = max(8, int(bd / 0.105))
        pitch = bd / float(n_slats)
        for i in range(n_slats):
            sy = by0 + (i + 0.5) * pitch
            depth_x = 0.056 if (i % 2 == 0) else 0.038
            _add_box(
                bm_baffles,
                (x_max - 0.034 - 0.5 * depth_x, sy, 1.75),
                (depth_x, pitch * 0.64, 2.50),
                mat_index=0,
                bevel_width=0.004,
            )

    objs["acoustic_baffles"] = _finalize_bmesh(
        bm_baffles,
        name="Env_Range_AcousticWallPanels",
        col=col,
        materials=[m["acoustic_slat_light"], m["acoustic_backing"]],
        smooth=False,
        parent=root,
    )

    # ── 1C. Recessed Firing Lane Markings (`range_accent_stripe`, 0.5 m corridor ticks) ──
    bm_stripes = bmesh.new()
    lane_half_y = 1.18
    for ly in (-lane_half_y, lane_half_y):
        _add_box(bm_stripes, (0.05, ly, 0.0018), (7.60, 0.042, 0.0036), mat_index=0, bevel_width=0.0008)
    for step_idx in range(-7, 9):
        rx = step_idx * 0.50
        is_major = (step_idx % 2 == 0)
        stripe_w = 0.044 if is_major else 0.022
        mat_idx = 0 if is_major else 1
        _add_box(
            bm_stripes,
            (rx, 0.0, 0.0016),
            (stripe_w, 2.0 * lane_half_y - 0.08, 0.0032),
            mat_index=mat_idx,
            bevel_width=0.0006,
        )
    objs["range_stripes"] = _finalize_bmesh(
        bm_stripes,
        name="Env_Range_FiringLaneMarkings",
        col=col,
        materials=[m["range_accent_stripe"], m["range_stripe_white"]],
        smooth=False,
        parent=root,
    )

    # ── 1D. Charcoal Ceiling (`Z = 3.40 m`) + 4 Bright 5600K LED Troffers + 6500K Daylight Skylight ──
    bm_ceil = bmesh.new()
    # Wide architectural skylight coffer (`X: -2.40..+2.40`, `Y: +1.35..+2.35`)
    sky_x0, sky_x1 = -2.40, 2.40
    sky_y0, sky_y1 = 1.35, 2.35
    sky_cx = 0.5 * (sky_x0 + sky_x1)
    sky_cy = 0.5 * (sky_y0 + sky_y1)
    sky_w = sky_x1 - sky_x0
    sky_d = sky_y1 - sky_y0

    # Charcoal drop-ceiling slabs framing the skylight cleanly
    _add_box(bm_ceil, (cx, 0.5 * (y_min + sky_y0), z_ceil + 0.08), (room_w + 0.30, sky_y0 - y_min + 0.14, 0.14), mat_index=0)
    _add_box(bm_ceil, (cx, 0.5 * (sky_y1 + y_max), z_ceil + 0.08), (room_w + 0.30, y_max - sky_y1 + 0.14, 0.14), mat_index=0)
    _add_box(bm_ceil, (0.5 * (x_min + sky_x0), sky_cy, z_ceil + 0.08), (sky_x0 - x_min + 0.14, sky_d, 0.14), mat_index=0)
    _add_box(bm_ceil, (0.5 * (sky_x1 + x_max), sky_cy, z_ceil + 0.08), (x_max - sky_x1 + 0.14, sky_d, 0.14), mat_index=0)

    # Suspended ceiling T-grid framework (mat_index=1)
    for gx in (-4.0, -2.8, -1.4, 0.0, 1.4, 2.8, 4.2):
        _add_box(bm_ceil, (gx, cy, z_ceil - 0.008), (0.042, room_d, 0.020), mat_index=1)
    for gy in (-2.8, -1.4, 0.0, 1.35, 2.35):
        _add_box(bm_ceil, (cx, gy, z_ceil - 0.008), (room_w, 0.042, 0.020), mat_index=1)

    # 4 Bright Recessed 5600K LED Troffer Housings evenly spanning the firing corridor
    troffer_positions: list[tuple[float, float]] = [
        (-2.10, -0.05),
        (-0.70, -0.05),
        (0.70, -0.05),
        (2.10, -0.05),
    ]
    troffer_w, troffer_d = 1.08, 0.42
    for tx, ty in troffer_positions:
        ft = 0.042
        _add_box(bm_ceil, (tx, ty - 0.5 * troffer_d, z_ceil - 0.018), (troffer_w + 0.08, ft, 0.048), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx, ty + 0.5 * troffer_d, z_ceil - 0.018), (troffer_w + 0.08, ft, 0.048), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx - 0.5 * troffer_w, ty, z_ceil - 0.018), (ft, troffer_d + 0.04, 0.048), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx + 0.5 * troffer_w, ty, z_ceil - 0.018), (ft, troffer_d + 0.04, 0.048), mat_index=1, bevel_width=0.003)
        for lx in (-0.28, 0.0, 0.28):
            _add_box(bm_ceil, (tx + lx, ty, z_ceil - 0.014), (0.014, troffer_d - 0.02, 0.020), mat_index=1)

    # Recessed 6500K Daylight Architectural Skylight Coffer, Mullions & Shadow-Bypass Glass
    _add_box(bm_ceil, (sky_cx, sky_y0, z_ceil + 0.14), (sky_w + 0.12, 0.08, 0.32), mat_index=1, bevel_width=0.004)
    _add_box(bm_ceil, (sky_cx, sky_y1, z_ceil + 0.14), (sky_w + 0.12, 0.08, 0.32), mat_index=1, bevel_width=0.004)
    _add_box(bm_ceil, (sky_x0, sky_cy, z_ceil + 0.14), (0.08, sky_d + 0.08, 0.32), mat_index=1, bevel_width=0.004)
    _add_box(bm_ceil, (sky_x1, sky_cy, z_ceil + 0.14), (0.08, sky_d + 0.08, 0.32), mat_index=1, bevel_width=0.004)
    for mx in (-1.20, 0.0, 1.20):
        _add_box(bm_ceil, (mx, sky_cy, z_ceil + 0.10), (0.048, sky_d - 0.04, 0.09), mat_index=1, bevel_width=0.003)
    _add_box(bm_ceil, (sky_cx, sky_cy, z_ceil + 0.12), (sky_w - 0.04, sky_d - 0.04, 0.020), mat_index=2)

    objs["range_ceiling"] = _finalize_bmesh(
        bm_ceil,
        name="Env_Range_CharcoalCeilingAndSkylight",
        col=col,
        materials=[m["charcoal_ceiling"], m["dark_frame_steel"], m["ballistic_glass"]],
        smooth=False,
        parent=root,
    )

    # Emissive 5600K LED Troffer Diffusers (4x) + Bright 6500K Daylight Sky Plenum (gated strictly to Stage 1!)
    bm_emissive = bmesh.new()
    for tx, ty in troffer_positions:
        _add_box(bm_emissive, (tx, ty, z_ceil - 0.002), (troffer_w - 0.03, troffer_d - 0.03, 0.014), mat_index=0)
    _add_box(bm_emissive, (sky_cx, sky_cy, z_ceil + 0.32), (sky_w - 0.02, sky_d - 0.02, 0.024), mat_index=1)

    emissive_obj = _finalize_bmesh(
        bm_emissive,
        name="Env_Range_TroffersAndSkylightPlenum",
        col=col,
        materials=[m["troffer_led"], m["skylight_daylight"]],
        smooth=False,
        parent=root,
    )
    _key_visibility(emissive_obj, visible_windows=STAGE1_WINDOWS, total_frames=total_frames)
    objs["range_emissives"] = emissive_obj

    # ── 1E. High-Speed Phantom Range Camera Prop on Tripod (`Y = +1.80 m`) ──
    objs["phantom_camera"] = _build_phantom_camera_tripod(
        name="Env_Range_PhantomHighSpeedCamera",
        col=col,
        m=m,
        location=(0.08, 1.80, 0.00),
        yaw_deg=-58.0,  # Local +X lens aimed downrange toward flight corridor & SWAT chest
        parent=root,
    )

    # ── 1F. Real Poly Haven CC0 3D Props (`old_military_crate` & `plastic_crate_02`) ──
    try:
        mil_crate = cc0_assets.load_polyhaven_model(
            "old_military_crate",
            res="2k",
            root_name="Env_Range_CC0_MilitaryCrate",
            collection=col,
            target_max_dim_m=0.82,
            ground_z0=True,
        )
        mil_crate.parent = root
        mil_crate.location = Vector((2.48, 1.92, 0.0))
        mil_crate.rotation_euler = Euler((0.0, 0.0, math.radians(-16.0)), "XYZ")
        cc0_props["old_military_crate"] = mil_crate
    except Exception as exc:  # noqa: BLE001
        print(f"[range_env] Offline fallback for CC0 'old_military_crate': {exc}", flush=True)
        cc0_props["old_military_crate"] = _build_fallback_crate(
            "Env_Range_Fallback_MilitaryCrate",
            col=col,
            mat=m["fallback_crate_olive"],
            trim_mat=m["dark_frame_steel"],
            dims=(0.82, 0.46, 0.40),
            location=(2.48, 1.92, 0.0),
            yaw_deg=-16.0,
            parent=root,
        )

    try:
        plas_crate = cc0_assets.load_polyhaven_model(
            "plastic_crate_02",
            res="2k",
            root_name="Env_Range_CC0_PlasticCrate",
            collection=col,
            target_max_dim_m=0.56,
            ground_z0=True,
        )
        plas_crate.parent = root
        plas_crate.location = Vector((-2.35, 1.85, 0.0))
        plas_crate.rotation_euler = Euler((0.0, 0.0, math.radians(15.0)), "XYZ")
        cc0_props["plastic_crate_02"] = plas_crate
    except Exception as exc:  # noqa: BLE001
        print(f"[range_env] Offline fallback for CC0 'plastic_crate_02': {exc}", flush=True)
        cc0_props["plastic_crate_02"] = _build_fallback_crate(
            "Env_Range_Fallback_PlasticCrate",
            col=col,
            mat=m["fallback_crate_polymer"],
            trim_mat=m["dark_frame_steel"],
            dims=(0.56, 0.38, 0.33),
            location=(-2.35, 1.85, 0.0),
            yaw_deg=15.0,
            parent=root,
        )

    # ── 1G. Stage 1 Crisp Modern Daylight Lighting Rig (Strictly 0.0 W in Stage 2!) ──

    # 1) 4 Bright Overhead 5600K Troffer Softboxes beneath the recessed LED fixtures
    troffer_lights: list[bpy.types.Object] = []
    for idx, (tx, ty) in enumerate(troffer_positions, start=1):
        lt = _make_light(
            name=f"Env_Range_TrofferSoftbox_{idx}",
            light_type="AREA",
            col=col,
            location=(tx, ty, z_ceil - 0.12),
            target=(tx, ty, 0.0),
            color=_kelvin_to_rgb(5600),
            energy=76.0,
            parent=root,
            shape="RECTANGLE",
            size=troffer_w,
            size_y=troffer_d,
            spread_deg=96.0,
        )
        _key_stage_light_energy(lt, STAGE1_WINDOWS, on_energy=76.0, total_frames=total_frames)
        troffer_lights.append(lt)
    lights["troffer_softboxes"] = troffer_lights

    # 2) Wide Cool Daylight Architectural Skylight Softbox (`6500K`, 215 W) — zero dark muddy shadows!
    skylight_lt = _make_light(
        name="Env_Range_DaylightSkylight_6500K",
        light_type="AREA",
        col=col,
        location=(sky_cx, sky_cy, z_ceil - 0.06),
        target=(0.0, 0.35, 0.85),
        color=_kelvin_to_rgb(6500),
        energy=215.0,
        parent=root,
        shape="RECTANGLE",
        size=sky_w - 0.20,
        size_y=sky_d - 0.10,
        spread_deg=104.0,
    )
    _key_stage_light_energy(skylight_lt, STAGE1_WINDOWS, on_energy=215.0, total_frames=total_frames)
    lights["skylight_daylight"] = skylight_lt

    # 3) Clean Architectural Back-Wall Daylight Wash (`5800K`, 92 W) for razor silhouette separation
    backwall_wash = _make_light(
        name="Env_Range_BackWallDaylightWash_5800K",
        light_type="AREA",
        col=col,
        location=(0.10, 1.48, 2.86),
        target=(0.10, 2.75, 1.50),
        color=_kelvin_to_rgb(5800),
        energy=92.0,
        parent=root,
        shape="RECTANGLE",
        size=4.80,
        size_y=0.46,
        spread_deg=96.0,
    )
    _key_stage_light_energy(backwall_wash, STAGE1_WINDOWS, on_energy=92.0, total_frames=total_frames)
    lights["backwall_wash"] = backwall_wash

    # 4) Glock 19 Gen 5 Macro Sculpting Rig (Beat 1 `f=1..270` & identical in Beat 7 `f=1861..2100` for seamless loop!)
    glock_aim = (
        0.5 * (C.GUN_GRIP_WORLD[0] + C.MUZZLE_WORLD[0]),  # -1.06 m
        0.00,
        0.5 * (C.GUN_GRIP_WORLD[2] + C.MUZZLE_WORLD[2]),  # 1.355 m
    )
    glock_windows = ("beat1", "beat7")

    glock_key = _make_light(
        name="Env_Range_GlockSoftKey_5400K",
        light_type="AREA",
        col=col,
        location=(-0.54, -1.28, 1.84),
        target=glock_aim,
        color=_kelvin_to_rgb(5400),
        energy=72.0,
        parent=root,
        shape="RECTANGLE",
        size=0.74,
        size_y=0.46,
        spread_deg=56.0,
    )
    _key_stage_light_energy(glock_key, glock_windows, on_energy=72.0, total_frames=total_frames)
    lights["glock_macro_key"] = glock_key

    glock_rim = _make_light(
        name="Env_Range_GlockCrispRim_6800K",
        light_type="AREA",
        col=col,
        location=(-1.28, 0.92, 1.94),
        target=(glock_aim[0] + 0.04, 0.00, glock_aim[2] + 0.02),
        color=_kelvin_to_rgb(6800),
        energy=106.0,
        parent=root,
        shape="RECTANGLE",
        size=0.68,
        size_y=0.24,
        spread_deg=50.0,
    )
    _key_stage_light_energy(glock_rim, glock_windows, on_energy=106.0, total_frames=total_frames)
    lights["glock_steel_rim"] = glock_rim

    # 5) Beat 2 (`f=271..570`) 2.20 m Slow-Mo Spinning Copper Bullet Runway Rig (-0.78 -> +1.14 m)
    runway_mid_x = 0.18
    runway_mid_z = 1.365
    runway_windows = ("beat2",)

    runway_top_strip = _make_light(
        name="Env_Range_BulletRunwayTopSpec_5200K",
        light_type="AREA",
        col=col,
        location=(runway_mid_x, -0.32, 2.08),
        target=(runway_mid_x, 0.00, runway_mid_z),
        color=_kelvin_to_rgb(5200),
        energy=148.0,
        parent=root,
        shape="RECTANGLE",
        size=2.55,
        size_y=0.26,
        spread_deg=64.0,
    )
    _key_stage_light_energy(runway_top_strip, runway_windows, on_energy=148.0, total_frames=total_frames)
    lights["bullet_runway_top"] = runway_top_strip

    runway_warm_fill = _make_light(
        name="Env_Range_BulletRunwayCopperFill_3800K",
        light_type="AREA",
        col=col,
        location=(runway_mid_x, -1.16, 1.04),
        target=(runway_mid_x, 0.00, runway_mid_z),
        color=_kelvin_to_rgb(3800),
        energy=88.0,
        parent=root,
        shape="RECTANGLE",
        size=2.45,
        size_y=0.30,
        spread_deg=74.0,
    )
    _key_stage_light_energy(runway_warm_fill, runway_windows, on_energy=88.0, total_frames=total_frames)
    lights["bullet_runway_warm_fill"] = runway_warm_fill

    runway_cool_rim = _make_light(
        name="Env_Range_BulletRunwayBackRim_7000K",
        light_type="AREA",
        col=col,
        location=(runway_mid_x, 0.86, 1.78),
        target=(runway_mid_x, 0.00, runway_mid_z),
        color=_kelvin_to_rgb(7000),
        energy=138.0,
        parent=root,
        shape="RECTANGLE",
        size=2.55,
        size_y=0.28,
        spread_deg=62.0,
    )
    _key_stage_light_energy(runway_cool_rim, runway_windows, on_energy=138.0, total_frames=total_frames)
    lights["bullet_runway_cool_rim"] = runway_cool_rim

    # 6) DRAMATIC GUNFIRE MUZZLE FLASH POINT LIGHT at C.MUZZLE_WORLD
    #    Strictly 0 W at f=1..67, blasts 4200 W bright fiery orange-gold (1.0, 0.52, 0.14) at EV["gun_fire"]=68,
    #    decays organically 68 -> 78 -> 0 W (strictly 0 W at f=1 & f=2100 for exact seamless loop!).
    muzzle_pt = (C.MUZZLE_WORLD[0] + 0.035, C.MUZZLE_WORLD[1], C.MUZZLE_WORLD[2])
    muzzle_flash = _make_light(
        name="Env_Range_MuzzleFlash_Point",
        light_type="POINT",
        col=col,
        location=muzzle_pt,
        color=(1.00, 0.52, 0.14),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.055,
    )
    gf = int(C.EV["gun_fire"])  # 68
    _key_pulsed_light_energy(
        muzzle_flash,
        keyframes=[
            (1,       0.0,    "CONSTANT"),
            (gf - 1,  0.0,    "CONSTANT"),  # Strictly 0 W through f=67
            (gf,      4200.0, "LINEAR"),    # Peak fiery orange-gold blast at f=68!
            (gf + 1,  3100.0, "LINEAR"),
            (gf + 2,  2050.0, "LINEAR"),
            (gf + 3,  1280.0, "LINEAR"),
            (gf + 4,  760.0,  "LINEAR"),
            (gf + 6,  320.0,  "LINEAR"),
            (gf + 8,  110.0,  "LINEAR"),
            (gf + 10, 0.0,    "CONSTANT"),  # Organic decay completes cleanly at f=78 -> 0 W
        ],
        total_frames=total_frames,
    )
    lights["muzzle_flash"] = muzzle_flash

    # 7) SWAT Operator Studio-Grade Portrait Rig (Beat 3 impact & Beat 7 funny finale, plus active in Beat 1 for loop parity)
    swat_windows = ("beat1", "beat3", "beat7")

    op_warm_key = _make_light(
        name="Env_Range_SWAT_WarmStudioKey_3600K",
        light_type="AREA",
        col=col,
        location=(0.48, -1.52, 2.08),
        target=(1.26, 0.00, 1.48),
        color=_kelvin_to_rgb(3600),
        energy=116.0,
        parent=root,
        shape="RECTANGLE",
        size=0.96,
        size_y=0.80,
        spread_deg=66.0,
    )
    _key_stage_light_energy(op_warm_key, swat_windows, on_energy=116.0, total_frames=total_frames)
    lights["operator_warm_key"] = op_warm_key

    op_cool_rim = _make_light(
        name="Env_Range_SWAT_CoolPortraitRim_6800K",
        light_type="AREA",
        col=col,
        location=(1.94, 1.06, 2.22),
        target=(1.30, 0.00, 1.50),
        color=_kelvin_to_rgb(6800),
        energy=118.0,
        parent=root,
        shape="RECTANGLE",
        size=0.52,
        size_y=1.16,
        spread_deg=58.0,
    )
    _key_stage_light_energy(op_cool_rim, swat_windows, on_energy=118.0, total_frames=total_frames)
    lights["operator_cool_rim"] = op_cool_rim

    op_vest_fill = _make_light(
        name="Env_Range_SWAT_VestDetailFill_5400K",
        light_type="AREA",
        col=col,
        location=(0.34, -1.24, 1.18),
        target=C.OPERATOR_CHEST_WORLD,
        color=_kelvin_to_rgb(5400),
        energy=38.0,
        parent=root,
        shape="RECTANGLE",
        size=0.82,
        size_y=0.44,
        spread_deg=72.0,
    )
    _key_stage_light_energy(op_vest_fill, swat_windows, on_energy=38.0, total_frames=total_frames)
    lights["operator_vest_fill"] = op_vest_fill

    # Dedicated 0.42 m Eye Catchlight AREA (58 W, diffuse_factor=0.14, specular_factor=1.80)
    # tracking C.operator_eyes_world_at(f) across Beat 3 recoil & Beat 7 funny finale!
    eye_cl_pos = (0.58, -1.10, 1.72)
    eye_catch = _make_light(
        name="Env_Range_SWAT_EyeCatchlight",
        light_type="AREA",
        col=col,
        location=eye_cl_pos,
        target=C.OPERATOR_EYES_WORLD,
        color=_kelvin_to_rgb(5600),
        energy=58.0,
        parent=root,
        shape="DISK",
        size=0.42,
        spread_deg=56.0,
        diffuse_factor=0.14,
        specular_factor=1.80,
        visible_camera=False,
    )
    _key_stage_light_energy(eye_catch, swat_windows, on_energy=58.0, total_frames=total_frames)
    eye_catch.rotation_mode = "QUATERNION"
    eye_track_frames = (
        1,
        571, 595, 600, 612, 624, 648, 685, 740, 810,
        1861, 1900, 1945, 1990, 2045, total_frames,
    )
    for f in eye_track_frames:
        if f <= total_frames:
            eye_catch.rotation_quaternion = _aim_quat(eye_cl_pos, C.operator_eyes_world_at(f))
            eye_catch.keyframe_insert("rotation_quaternion", frame=f)
    _set_fcurve_interp(eye_catch, "LINEAR", prefix="rotation_quaternion")
    lights["operator_eye_catchlight"] = eye_catch

    return root, objs, cc0_props, lights


# ============================================================================
# 6. STAGE 2 — SIGNATURE `@zackdfilms` MATTE TEAL CYCLORAMA (`X = 30.0 m`, Mode A)
# ============================================================================

def _build_stage2_cyclorama(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 2 (`STAGE2_ORIGIN = (30.0, 0.0, 1.35)`, Beats 4, 5, 6 `f=811..1860` — Mode A Matte Teal):
      - Seamless curved `teal_cyclorama` (`#227e92`) infinity sweep wrapping cleanly behind `Y = +1.20 m`
        (`y_back = 1.28 m`) and below `Z = 0.85 m` (`floor_z = 0.82 m`), 100% clear of camera on `-Y`!
      - Clean high-clarity studio 3-point softbox rig + cyclorama wash + subtle golden tension flash
        pulse synced to `EV["layer3_kevlar_hit"] = 1140` (strictly `0.0 W` in Stage 1!).
    """
    sx, sy, sz = C.STAGE2_ORIGIN  # (30.0, 0.0, 1.35)
    root = _make_empty("Stage2_TealCutawayStudio_Root", col, location=(sx, sy, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # 6-layer cutaway spans local X = 0.000..0.148 m (center X = 0.074 m, Z = 1.35 m)
    hero_cx = 0.074

    # ── 2A. Seamless Curved Matte Teal Cyclorama Sweep (`#227e92`) ──
    # Wraps cleanly behind Y = +1.20 m (`y_back=1.28`) & strictly below Z = 0.85 m (`floor_z=0.82`).
    # Camera glides along Y = -1.06..-1.14, Z = 1.318..1.312 -> 100% unobstructed & zero floor edge visible!
    objs["teal_cyclorama_sweep"] = _build_curved_cyclorama(
        name="Env_Stage2_TealCycloramaSweep",
        col=col,
        mat=m["teal_cyclorama"],
        parent=root,
        width_x=6.40,
        floor_z=0.82,
        y_front=-1.95,
        y_back=1.28,
        wall_top_z=3.65,
        cove_radius=0.42,
        cove_segs=28,
        side_wing_curve=0.45,
    )

    # ── 2B. Clean High-Clarity Studio 3-Point Softbox Rig (Active ONLY Stage 2 `f=811..1860`!) ──

    # 1) Broad Overhead 5600K Diffuser Softbox sculpting all 6 cutaway layers & gaps cleanly
    overhead_box = _make_light(
        name="Env_Stage2_OverheadDiffuser_5600K",
        light_type="AREA",
        col=col,
        location=(hero_cx, -0.14, 2.40),
        target=(hero_cx, 0.00, sz),
        color=_kelvin_to_rgb(5600),
        energy=102.0,
        parent=root,
        shape="RECTANGLE",
        size=1.48,
        size_y=0.66,
        spread_deg=82.0,
    )
    _key_stage_light_energy(overhead_box, STAGE2_WINDOWS, on_energy=102.0, total_frames=total_frames)
    lights["overhead_softbox"] = overhead_box

    # 2) Warm-Gold 3800K Top-Front Raking Light making 30-ply golden Kevlar threads & copper bullet sparkle!
    warm_rake = _make_light(
        name="Env_Stage2_WarmGoldRakingKey_3800K",
        light_type="AREA",
        col=col,
        location=(hero_cx - 0.56, -0.78, 1.84),
        target=(hero_cx - 0.01, 0.00, sz),
        color=_kelvin_to_rgb(3800),
        energy=86.0,
        parent=root,
        shape="RECTANGLE",
        size=0.84,
        size_y=0.42,
        spread_deg=64.0,
    )
    _key_stage_light_energy(warm_rake, STAGE2_WINDOWS, on_energy=86.0, total_frames=total_frames)
    lights["warm_gold_rake"] = warm_rake

    # 3) Crisp Cool 7200K Back-Edge Rim separating Cordura, UHMWPE, perforated foam & 3D hex mesh from teal sweep
    cool_rim = _make_light(
        name="Env_Stage2_CoolBackEdgeRim_7200K",
        light_type="AREA",
        col=col,
        location=(hero_cx + 0.18, 0.72, 1.88),
        target=(hero_cx + 0.01, 0.00, sz),
        color=_kelvin_to_rgb(7200),
        energy=118.0,
        parent=root,
        shape="RECTANGLE",
        size=1.28,
        size_y=0.44,
        spread_deg=60.0,
    )
    _key_stage_light_energy(cool_rim, STAGE2_WINDOWS, on_energy=118.0, total_frames=total_frames)
    lights["cool_back_rim"] = cool_rim

    # 4) Controlled Front-Right Fill (`5400K`, 34 W) keeping rear layers & 3D obsidian plaques razor-legible
    front_fill = _make_light(
        name="Env_Stage2_FrontTextureFill_5400K",
        light_type="AREA",
        col=col,
        location=(hero_cx + 0.58, -0.92, 1.48),
        target=(hero_cx + 0.02, 0.00, sz),
        color=_kelvin_to_rgb(5400),
        energy=34.0,
        parent=root,
        shape="RECTANGLE",
        size=0.80,
        size_y=0.48,
        spread_deg=78.0,
    )
    _key_stage_light_energy(front_fill, STAGE2_WINDOWS, on_energy=34.0, total_frames=total_frames)
    lights["front_fill"] = front_fill

    # 5) Smooth Matte-Teal Cyclorama Wash (`5600K`, 48 W) maintaining luminous `#227e92` studio backdrop
    cyc_wash = _make_light(
        name="Env_Stage2_TealCycloramaWash_5600K",
        light_type="AREA",
        col=col,
        location=(hero_cx, 0.36, 2.32),
        target=(hero_cx, 1.28, 1.32),
        color=_kelvin_to_rgb(5600),
        energy=48.0,
        parent=root,
        shape="RECTANGLE",
        size=2.30,
        size_y=0.72,
        spread_deg=108.0,
    )
    _key_stage_light_energy(cyc_wash, STAGE2_WINDOWS, on_energy=48.0, total_frames=total_frames)
    lights["cyclorama_wash"] = cyc_wash

    # 6) Subtle Golden Tension Flash Pulse POINT synced to EV["layer3_kevlar_hit"] = 1140
    kevlar_rel_x = float(C.SIX_LAYERS["kevlar_30ply"]["rel_x"])  # 0.044 m
    tension_pulse = _make_light(
        name="Env_Stage2_KevlarTensionFlash_Point",
        light_type="POINT",
        col=col,
        location=(kevlar_rel_x, -0.085, sz),
        color=(1.00, 0.74, 0.20),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.048,
    )
    f_hit = int(C.EV["layer3_kevlar_hit"])       # 1140
    f_wave = int(C.EV["stress_wave_peak"])       # 1350
    f_mush = int(C.EV["bullet_mushroom_peak"])   # 1470
    f_stop = int(C.EV["layer4_uhmwpe_stop"])     # 1575
    _key_pulsed_light_energy(
        tension_pulse,
        keyframes=[
            (f_hit - 4,  0.0,  "CONSTANT"),
            (f_hit,      58.0, "LINEAR"),   # Crisp golden tension ignition on Kevlar catch!
            (f_hit + 14, 38.0, "LINEAR"),
            (f_wave,     44.0, "LINEAR"),   # Resonant golden spiderweb tension wave peak
            (f_mush,     26.0, "LINEAR"),   # Flattened copper mushroom sustain
            (f_stop,     8.0,  "LINEAR"),   # Load hands off cleanly to UHMWPE backer
            (f_stop + 60, 0.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["kevlar_tension_pulse"] = tension_pulse

    return root, objs, lights


# ============================================================================
# 7. MASTER PUBLIC ENTRYPOINT
# ============================================================================

def build_environment(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build the complete 2-Stage Multi-Mode Environment (`X = 0.0 m` Mode C Proving Range &
    `X = 30.0 m` Mode A `#227e92` Matte Teal Cyclorama), 32-Bit `.exr` HDRI World IBL
    (`aircraft_workshop_01`), Poly Haven CC0 Range Props, High-Speed Phantom Camera Prop,
    and Zero-Light-Leak `CONSTANT`-Keyed Lighting Rig for `how-bulletproof-jacket-works-explained` v2.0.
    """
    mats_dict: dict[str, Any] = mats if mats is not None else {}
    resolved_mats = _ensure_env_materials(mats_dict)

    world, hdri_status = _build_world_hdri(total_frames=total_frames)

    s1_root, s1_objs, s1_cc0, s1_lights = _build_stage1_range(col, resolved_mats, total_frames=total_frames)
    s2_root, s2_objs, s2_lights = _build_stage2_cyclorama(col, resolved_mats, total_frames=total_frames)

    print(
        f"[range_env] Built 2 zero-leak stages (X=0.0 m Mode C, X=30.0 m Mode A #227e92) | "
        f"HDRI={hdri_status} | CC0 Props={list(s1_cc0.keys())}",
        flush=True,
    )

    return {
        "world": world,
        "hdri_status": hdri_status,
        "stages": {
            "stage1_range": s1_root,
            "stage2_cyclorama": s2_root,
        },
        "objects": {
            "stage1": s1_objs,
            "stage2": s2_objs,
        },
        "cc0_props": s1_cc0,
        "lights": {
            "stage1": s1_lights,
            "stage2": s2_lights,
        },
    }
