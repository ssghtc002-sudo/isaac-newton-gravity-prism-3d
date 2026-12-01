"""
lab_env.py — Multi-Stage Environment, 32-Bit EXR HDRI IBL & V16 Multi-Mode Lighting TD
for Episode `bulletproof-jacket-truth`: "How a Bulletproof Jacket Actually Works (The Controversial Truth)"
(Blender 5.3.0 Cycles OPTIX, 60 fps, 1800 frames, 30.0 s).

Public API:
    build_environment(col, mats: dict, total_frames: int = 1800) -> dict[str, Any]

Architecture (5 Non-Overlapping Spatial Stages at X = 0, 20, 40, 60, 80 m — ZERO Light Leak):
  - Unified World Node Tree:
      * Non-camera IBL rays load real Poly Haven 32-bit `.exr` HDRIs (`aircraft_workshop_01` for Beats 1, 5, 6;
        `studio_small_09` for Beats 2, 3, 4) switched cleanly via a `CONSTANT`-keyframed `ShaderNodeMixShader`
        at beat boundaries `1, 301, 601, 901, 1201, 1531`, with clean procedural gradient sky fallback if offline.
      * Camera rays split via `LightPath.Is Camera Ray` into exact `@zackdfilms` 4-mode per-beat backdrops.
  - Stage 1 (`STAGE_LAB = (0, 0, 0)`, Beats 1 & 6 — Mode C Forensic Ballistic Lab):
      * Grounded architectural concrete range (`X: -4.2..+4.2`, `Y: -3.2..+3.8`, `Z: 0.0..3.2`), recessed `0.5m`
        range distance stripes, charcoal drop ceiling with 4 recessed `5600K` LED troffers + calibrated `AREA`
        softboxes, 3D acoustic dark baffles along `+Y`, heavy brushed-steel ballistic workbench (`Y = +1.85`)
        with NIJ clay test block & steel calipers, ballistic observation glass window looking into a warmly lit
        control-room interior (zero black void), Poly Haven CC0 props (`old_military_crate`, `plastic_crate_02`),
        sculpted warm `3200K` Rembrandt side-key (`45°` off camera right) + crisp cool `6500K` edge rim on Officer
        & black tactical vest, `0.42m` softbox eye catchlight (`52W`, `diffuse_factor=0.14`, `specular_factor=1.80`)
        tracking Officer eyes, and `260W` fiery orange `(1.0, 0.50, 0.16)` muzzle flash `POINT` light keyed at `f=58..63`.
  - Stage 2 (`STAGE_KEVLAR = (20, 0, 1.35)`, Beat 2 — Mode A Teal Cyclorama `#227e92`):
      * Seamless curved teal infinity sweep (`Y = +1.4m`, floor `Z = 0.75m`), calibrated warm golden `4200K` key,
        cool cyan `7200K` rim, and crisp `5600K` overhead fiber/slug specular kicker (`p50 ~ 0.50–0.58`).
  - Stage 3 (`STAGE_CLINICAL = (40, 0, 1.35)`, Beat 3 — Mode B High-Key Clinical OR):
      * Curved powder-blue cyclorama + neutral floor (`Z = 0.75m`), calibrated `1.8m × 1.8m` `6000K` overhead surgical
        softbox (`130W`), `7500K` frontal fill (`75W`), ribcage backlight (`70W`), and twin cyclorama washes (`50W` each)
        targeting `@zackdfilms` Mode B Clinical OR (`p50 = 0.62–0.70`, `p05 = 0.30–0.42`, zero crushed blacks).
  - Stage 4 (`STAGE_KNIFE = (60, 0, 1.35)`, Beat 4 — Mode D Warm-Mauve Satin Reflective Macro Stage):
      * Glossy-satin reflective deck (`Z = 1.15m`) + dark matte backdrop (`+Y`), dramatic hard `5800K` blade-bevel
        rim light + localized `2800K` warm kicker on parting golden Kevlar fibers.
  - Stage 5 (`STAGE_CERAMIC = (80, 0, 1.35)`, Beat 5 — Climax High-Speed Ballistic Range):
      * Dark charcoal industrial test bay with recessed cyan metric calibration laser grid (`Emission 3.0`),
        calibrated overhead `5600K` strike-face spotlight (`148W`), and fiery amber `(1.0, 0.42, 0.08)` impact `POINT`
        burst (`180W` peak) + backlight pulsing at `f=1296..1345` for high-contrast 32-shard Voronoi SiC shatter (`p50 ~ 0.42–0.54`).

Blender 5.3.0 Compliance:
  - Always appends materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)` (never `.clear()`).
  - Uses explicit `ShaderNodeMix` socket indices (`inputs[6]`, `inputs[7]`, `outputs[2]` for RGBA).
  - Iterates Slotted Action F-curves exclusively via `C.iter_action_fcurves(action)`.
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
import jacket_contract as C  # noqa: E402

BEAT_CUT_FRAMES: tuple[int, ...] = (1, 301, 601, 901, 1201, 1531)


# ============================================================================
# 1. BLENDER 5.3 COLLECTION, BMESH, COLOR & SLOTTED-ACTION HELPERS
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
    """Aim local `-Z` axis of a light/camera from `src` toward `dst` with `+Y` up."""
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

    # Convert approximate sRGB transfer to scene-linear RGB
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
    verts = res["verts"]
    vert_set = set(verts)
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
    segments: int = 16,
    mat_index: int = 0,
    rot_euler: tuple[float, float, float] | None = None,
    cap_ends: bool = True,
) -> list[bmesh.types.BMFace]:
    mat_rot = Euler(rot_euler, "XYZ").to_matrix().to_4x4() if rot_euler is not None else Matrix.Identity(4)
    xform = Matrix.Translation(Vector(center)) @ mat_rot
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
        matrix=xform,
    )
    vert_set = set(res["verts"])
    faces = [f for f in bm.faces if all(v in vert_set for v in f.verts)]
    for f in faces:
        f.material_index = mat_index
    return faces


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
    visible_beats: tuple[int, ...],
    total_frames: int,
) -> None:
    """Gate object viewport/render visibility to specific beats using `CONSTANT` keyframes."""
    vis_set = set(visible_beats)
    for idx, cut_f in enumerate(BEAT_CUT_FRAMES, start=1):
        if cut_f > total_frames:
            break
        is_vis = idx in vis_set
        obj.hide_viewport = not is_vis
        obj.hide_render = not is_vis
        obj.keyframe_insert("hide_viewport", frame=cut_f)
        obj.keyframe_insert("hide_render", frame=cut_f)
    _set_fcurve_interp(obj, "CONSTANT", prefix="hide_")


def _key_stage_light_energy(
    light_obj: bpy.types.Object,
    active_beats: tuple[int, ...],
    on_energy: float,
    total_frames: int,
) -> None:
    """
    Keyframe light `energy` to `on_energy` on `active_beats` and strictly `0.0` on all inactive beats
    with `CONSTANT` interpolation via `C.iter_action_fcurves` -> ZERO light leak across all 5 stages!
    """
    ld = light_obj.data
    active_set = set(active_beats)
    for beat_idx, cut_f in enumerate(BEAT_CUT_FRAMES, start=1):
        if cut_f > total_frames:
            break
        ld.energy = float(on_energy) if beat_idx in active_set else 0.0
        ld.keyframe_insert("energy", frame=cut_f)
    _set_fcurve_interp(ld, "CONSTANT", prefix="energy")


def _key_pulsed_light_energy(
    light_obj: bpy.types.Object,
    keyframes: list[tuple[int, float, str]],
    total_frames: int,
) -> None:
    """
    Keyframe a pulsed light (`[(frame, energy, interp), ...]`) with exact per-keyframe interpolation
    so beat boundaries remain strictly `CONSTANT` (`0.0`) while impact envelopes decay smoothly.
    """
    ld = light_obj.data
    interp_by_frame: dict[int, str] = {}
    for frame, energy, interp in sorted(keyframes, key=lambda x: x[0]):
        if 1 <= frame <= total_frames:
            ld.energy = float(energy)
            ld.keyframe_insert("energy", frame=frame)
            interp_by_frame[int(frame)] = interp

    ad = getattr(ld, "animation_data", None)
    if ad and ad.action:
        for fc in C.iter_action_fcurves(ad.action):
            if not fc.data_path.startswith("energy"):
                continue
            for kp in fc.keyframe_points:
                kf = int(round(kp.co.x))
                kp.interpolation = interp_by_frame.get(kf, "CONSTANT")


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
    spot_size_deg: float = 42.0,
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
# 2. ARCHITECTURAL DETAIL & DEFENSIVE FALLBACK MATERIALS
# ============================================================================

def _make_simple_principled(
    name: str,
    base_color: tuple[float, float, float],
    roughness: float = 0.5,
    metallic: float = 0.0,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.12,
    sss_weight: float = 0.0,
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
    if "Coat Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Coat Weight"].default_value = coat_weight
        n_bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if sss_weight > 0.0 and "Subsurface Weight" in n_bsdf.inputs:
        n_bsdf.inputs["Subsurface Weight"].default_value = sss_weight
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


def _make_fallback_ballistic_glass() -> bpy.types.Material:
    """Laminated polycarbonate-glass pane with mandatory Cycles Shadow-Ray bypass."""
    mat = bpy.data.materials.new(name="Env_Fallback_BallisticGlass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputMaterial")
    n_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    n_bsdf.inputs["Base Color"].default_value = (0.78, 0.90, 0.88, 1.0)
    n_bsdf.inputs["Roughness"].default_value = 0.035
    n_bsdf.inputs["IOR"].default_value = 1.54
    tr_sock = n_bsdf.inputs.get("Transmission Weight") or n_bsdf.inputs.get("Transmission")
    if tr_sock is not None:
        tr_sock.default_value = 0.92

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
    key: str,
    fallback_factory: Callable[[], bpy.types.Material],
) -> bpy.types.Material:
    mat = mats.get(key)
    if mat is not None:
        return mat
    created = fallback_factory()
    mats[key] = created
    return created


def _ensure_env_materials(mats: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Resolve required studio materials from `mats` and construct clean local architectural accents."""
    resolved: dict[str, bpy.types.Material] = {}
    resolved["concrete_lab"] = _get_mat(
        mats,
        "concrete_lab",
        lambda: _make_simple_principled(
            "Env_Fallback_ConcreteLab",
            (0.145, 0.152, 0.160),
            roughness=0.74,
            noise_scale=6.5,
            bump_strength=0.14,
            bump_distance=0.004,
        ),
    )
    resolved["charcoal_ceiling"] = _get_mat(
        mats,
        "charcoal_ceiling",
        lambda: _make_simple_principled(
            "Env_Fallback_CharcoalCeiling",
            (0.011, 0.012, 0.015),
            roughness=0.86,
            noise_scale=28.0,
            bump_strength=0.08,
            bump_distance=0.002,
        ),
    )
    resolved["troffer_led"] = _get_mat(
        mats,
        "troffer_led",
        lambda: _make_simple_principled(
            "Env_Fallback_TrofferLED",
            (0.95, 0.97, 1.0),
            roughness=0.18,
            emission_color=_kelvin_to_rgb(5600),
            emission_strength=12.0,
        ),
    )
    resolved["brushed_steel"] = _get_mat(
        mats,
        "brushed_steel",
        lambda: _make_simple_principled(
            "Env_Fallback_BrushedSteel",
            (0.56, 0.58, 0.61),
            roughness=0.28,
            metallic=0.94,
            noise_scale=45.0,
            bump_strength=0.04,
            bump_distance=0.001,
        ),
    )
    resolved["ballistic_glass"] = _get_mat(mats, "ballistic_glass", _make_fallback_ballistic_glass)
    resolved["teal_cyclorama"] = _get_mat(
        mats,
        "teal_cyclorama",
        lambda: _make_simple_principled(
            "Env_Fallback_TealCyclorama",
            (0.016, 0.210, 0.286),
            roughness=0.84,
        ),
    )
    resolved["clinical_or_backdrop"] = _get_mat(
        mats,
        "clinical_or_backdrop",
        lambda: _make_simple_principled(
            "Env_Fallback_ClinicalORBackdrop",
            (0.24, 0.50, 0.78),
            roughness=0.78,
        ),
    )
    resolved["satin_mauve_stage"] = _get_mat(
        mats,
        "satin_mauve_stage",
        lambda: _make_simple_principled(
            "Env_Fallback_SatinMauveStage",
            (0.14, 0.095, 0.13),
            roughness=0.28,
            metallic=0.46,
            coat_weight=0.28,
            coat_roughness=0.14,
            noise_scale=65.0,
            bump_strength=0.018,
            bump_distance=0.0006,
        ),
    )

    # Architectural & stage-specific detail accents (always checked in `mats` first)
    resolved["range_stripe"] = _get_mat(
        mats,
        "range_stripe",
        lambda: _make_simple_principled(
            "Env_RangeDistanceStripe",
            (0.54, 0.41, 0.11),
            roughness=0.58,
            noise_scale=18.0,
            bump_strength=0.05,
            bump_distance=0.0015,
        ),
    )
    resolved["range_stripe_white"] = _get_mat(
        mats,
        "range_stripe_white",
        lambda: _make_simple_principled(
            "Env_RangeDistanceStripeMinor",
            (0.46, 0.48, 0.50),
            roughness=0.62,
            noise_scale=18.0,
            bump_strength=0.04,
            bump_distance=0.0015,
        ),
    )
    resolved["acoustic_baffle"] = _get_mat(
        mats,
        "acoustic_baffle",
        lambda: _make_simple_principled(
            "Env_AcousticBaffleDark",
            (0.020, 0.023, 0.028),
            roughness=0.90,
            noise_scale=110.0,
            bump_strength=0.12,
            bump_distance=0.002,
        ),
    )
    resolved["dark_frame_steel"] = _get_mat(
        mats,
        "dark_frame_steel",
        lambda: _make_simple_principled(
            "Env_DarkFrameSteel",
            (0.042, 0.048, 0.056),
            roughness=0.36,
            metallic=0.86,
            noise_scale=35.0,
            bump_strength=0.03,
            bump_distance=0.0008,
        ),
    )
    resolved["control_room_wall"] = _get_mat(
        mats,
        "control_room_wall",
        lambda: _make_simple_principled(
            "Env_ControlRoomWarmWall",
            (0.28, 0.21, 0.15),
            roughness=0.72,
        ),
    )
    resolved["control_warm_lamp"] = _get_mat(
        mats,
        "control_warm_lamp",
        lambda: _make_simple_principled(
            "Env_ControlRoomWarmStrip",
            (1.0, 0.72, 0.36),
            roughness=0.22,
            emission_color=_kelvin_to_rgb(2900),
            emission_strength=6.5,
        ),
    )
    resolved["control_monitor_screen"] = _get_mat(
        mats,
        "control_monitor_screen",
        lambda: _make_simple_principled(
            "Env_ControlMonitorScreen",
            (0.08, 0.32, 0.44),
            roughness=0.12,
            emission_color=(0.14, 0.56, 0.72),
            emission_strength=2.2,
        ),
    )
    resolved["ballistic_clay"] = _get_mat(
        mats,
        "ballistic_clay",
        lambda: _make_simple_principled(
            "Env_BallisticClayNIJ",
            (0.32, 0.29, 0.24),
            roughness=0.48,
            sss_weight=0.08,
            noise_scale=24.0,
            bump_strength=0.09,
            bump_distance=0.002,
        ),
    )
    resolved["clinical_floor"] = _get_mat(
        mats,
        "clinical_floor",
        lambda: _make_simple_principled(
            "Env_ClinicalORNeutralFloor",
            (0.58, 0.62, 0.66),
            roughness=0.40,
            coat_weight=0.14,
            coat_roughness=0.18,
        ),
    )
    resolved["satin_dark_backdrop"] = _get_mat(
        mats,
        "satin_dark_backdrop",
        lambda: _make_simple_principled(
            "Env_SatinStageDarkBackdrop",
            (0.022, 0.017, 0.028),
            roughness=0.78,
        ),
    )
    resolved["ceramic_bay_wall"] = _get_mat(
        mats,
        "ceramic_bay_wall",
        lambda: _make_simple_principled(
            "Env_CeramicRangeCharcoalBay",
            (0.016, 0.020, 0.026),
            roughness=0.66,
            metallic=0.16,
            noise_scale=16.0,
            bump_strength=0.08,
            bump_distance=0.003,
        ),
    )
    resolved["ceramic_laser_cyan"] = _get_mat(
        mats,
        "ceramic_laser_cyan",
        lambda: _make_simple_principled(
            "Env_CeramicLaserCyan",
            (0.05, 0.80, 0.96),
            roughness=0.14,
            emission_color=(0.06, 0.84, 1.00),
            emission_strength=3.0,
        ),
    )
    resolved["fallback_crate_olive"] = _make_simple_principled(
        "Env_FallbackMilitaryCrate",
        (0.11, 0.14, 0.08),
        roughness=0.68,
        noise_scale=18.0,
        bump_strength=0.12,
        bump_distance=0.003,
    )
    resolved["fallback_crate_polymer"] = _make_simple_principled(
        "Env_FallbackPolymerCrate",
        (0.08, 0.11, 0.14),
        roughness=0.44,
        coat_weight=0.08,
        noise_scale=420.0,
        bump_strength=0.08,
        bump_distance=0.0008,
    )
    return resolved


# ============================================================================
# 3. UNIFIED 32-BIT EXR HDRI WORLD IBL + PER-BEAT CAMERA-RAY BACKDROP
# ============================================================================

def _wire_gradient_sky_fallback(
    nt: bpy.types.NodeTree,
    n_coord: bpy.types.Node,
    stop0_rgba: tuple[float, float, float, float],
    stop1_rgba: tuple[float, float, float, float],
    stop2_rgba: tuple[float, float, float, float],
    loc_x: float,
    loc_y: float,
) -> bpy.types.NodeSocket:
    """Clean procedural vertical gradient fallback used ONLY when offline / EXR fetch unavailable."""
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_sep.location = (loc_x, loc_y)
    n_map = nt.nodes.new("ShaderNodeMapRange")
    n_map.location = (loc_x + 160, loc_y)
    n_map.inputs["From Min"].default_value = -0.35
    n_map.inputs["From Max"].default_value = 0.85
    n_ramp = nt.nodes.new("ShaderNodeValToRGB")
    n_ramp.location = (loc_x + 340, loc_y)
    elems = n_ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = stop0_rgba
    elems[1].position = 0.52
    elems[1].color = stop1_rgba
    e2 = elems.new(1.0)
    e2.color = stop2_rgba

    nt.links.new(n_coord.outputs["Generated"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_map.inputs["Value"])
    nt.links.new(n_map.outputs["Result"], n_ramp.inputs["Fac"])
    return n_ramp.outputs["Color"]


def _build_world_hdri(total_frames: int) -> tuple[bpy.types.World, dict[str, str]]:
    """
    Build unified Blender 5.3 World shader:
      - Non-camera IBL rays reflect real 32-bit Poly Haven `.exr` HDRIs:
          * Beats 1, 5, 6 -> `aircraft_workshop_01` (2k exr)
          * Beats 2, 3, 4 -> `studio_small_09` (2k exr)
      - Camera rays receive clean `@zackdfilms` 4-mode per-beat backdrop colors via `LightPath.Is Camera Ray`.
      - All beat transitions strictly `CONSTANT` via `C.iter_action_fcurves`.
    """
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("BulletproofJacket_V16_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_out.location = (960, 0)
    n_coord = nt.nodes.new("ShaderNodeTexCoord")
    n_coord.location = (-900, 0)

    hdri_status: dict[str, str] = {}

    def _build_hdri_branch(
        asset_id: str,
        rot_z_deg: float,
        loc_y: float,
        fallback_stops: tuple[
            tuple[float, float, float, float],
            tuple[float, float, float, float],
            tuple[float, float, float, float],
        ],
    ) -> bpy.types.Node:
        n_bg = nt.nodes.new("ShaderNodeBackground")
        n_bg.location = (80, loc_y)
        try:
            exr_path = cc0_assets.fetch_polyhaven_hdri(asset_id=asset_id, res="2k", fmt="exr")
            n_map = nt.nodes.new("ShaderNodeMapping")
            n_map.location = (-620, loc_y)
            n_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_z_deg))
            n_env = nt.nodes.new("ShaderNodeTexEnvironment")
            n_env.location = (-340, loc_y)
            n_env.image = bpy.data.images.load(str(exr_path), check_existing=True)
            nt.links.new(n_coord.outputs["Generated"], n_map.inputs["Vector"])
            nt.links.new(n_map.outputs["Vector"], n_env.inputs["Vector"])
            nt.links.new(n_env.outputs["Color"], n_bg.inputs["Color"])
            hdri_status[asset_id] = f"exr:{exr_path.name}"
        except Exception as exc:  # noqa: BLE001
            print(f"[lab_env] Offline fallback gradient sky for HDRI {asset_id!r}: {exc}", flush=True)
            col_out = _wire_gradient_sky_fallback(
                nt, n_coord, fallback_stops[0], fallback_stops[1], fallback_stops[2], -620, loc_y
            )
            nt.links.new(col_out, n_bg.inputs["Color"])
            hdri_status[asset_id] = "fallback_gradient"
        return n_bg

    # Branch A (Fac=0.0): Industrial/Forensic reflections (`aircraft_workshop_01`) for Beats 1, 5, 6
    n_bg_workshop = _build_hdri_branch(
        asset_id="aircraft_workshop_01",
        rot_z_deg=35.0,
        loc_y=260.0,
        fallback_stops=(
            (0.03, 0.035, 0.045, 1.0),
            (0.18, 0.21, 0.25, 1.0),
            (0.55, 0.62, 0.70, 1.0),
        ),
    )

    # Branch B (Fac=1.0): Crisp Studio Softbox reflections (`studio_small_09`) for Beats 2, 3, 4
    n_bg_studio = _build_hdri_branch(
        asset_id="studio_small_09",
        rot_z_deg=-25.0,
        loc_y=-40.0,
        fallback_stops=(
            (0.06, 0.08, 0.10, 1.0),
            (0.32, 0.36, 0.42, 1.0),
            (0.88, 0.90, 0.94, 1.0),
        ),
    )

    # Switch between the 2 real `.exr` HDRIs via keyframed MixShader
    n_ibl_mix = nt.nodes.new("ShaderNodeMixShader")
    n_ibl_mix.location = (360, 120)
    nt.links.new(n_bg_workshop.outputs["Background"], n_ibl_mix.inputs[1])
    nt.links.new(n_bg_studio.outputs["Background"], n_ibl_mix.inputs[2])

    # Camera-ray backdrop node (clean 4-mode tones per beat)
    n_bg_cam = nt.nodes.new("ShaderNodeBackground")
    n_bg_cam.location = (360, -260)

    # Split Camera Rays vs IBL Reflections/Diffuse Rays
    n_lp = nt.nodes.new("ShaderNodeLightPath")
    n_lp.location = (360, -480)
    n_cam_mix = nt.nodes.new("ShaderNodeMixShader")
    n_cam_mix.location = (680, 0)
    nt.links.new(n_lp.outputs["Is Camera Ray"], n_cam_mix.inputs["Fac"])
    nt.links.new(n_ibl_mix.outputs["Shader"], n_cam_mix.inputs[1])
    nt.links.new(n_bg_cam.outputs["Background"], n_cam_mix.inputs[2])
    nt.links.new(n_cam_mix.outputs["Shader"], n_out.inputs["Surface"])

    # Per-beat World schedule: (cut_frame, hdri_fac, workshop_str, studio_str, cam_rgb_linear, cam_str)
    #   hdri_fac: 0.0 -> aircraft_workshop_01 (Beats 1, 5, 6); 1.0 -> studio_small_09 (Beats 2, 3, 4)
    beat_world_schedule: list[tuple[int, float, float, float, tuple[float, float, float], float]] = [
        (1, 0.0, 0.55, 0.00, (0.012, 0.016, 0.024), 1.00),     # Beat 1 — Mode C Dark Forensic Lab
        (301, 1.0, 0.00, 0.68, (0.016, 0.210, 0.286), 1.00),   # Beat 2 — Mode A Teal Cyclorama (#227e92, p50 ~ 0.50-0.58)
        (601, 1.0, 0.00, 0.58, (0.140, 0.340, 0.580), 0.78),   # Beat 3 — Mode B Clinical OR Powder-Blue (p50=0.62-0.70, p05=0.30-0.42)
        (901, 1.0, 0.00, 0.58, (0.020, 0.014, 0.026), 1.00),   # Beat 4 — Mode D Dark Satin Macro Stage
        (1201, 0.0, 0.46, 0.00, (0.008, 0.012, 0.020), 1.00),  # Beat 5 — Climax Dark Tactical Range (p50 ~ 0.42-0.54)
        (1531, 0.0, 0.58, 0.00, (0.012, 0.016, 0.024), 1.00),  # Beat 6 — Mode C Dark Forensic Lab Finale
    ]

    for f, hdr_fac, ws_str, st_str, cam_rgb, cam_str in beat_world_schedule:
        if f > total_frames:
            break
        n_ibl_mix.inputs["Fac"].default_value = hdr_fac
        n_ibl_mix.inputs["Fac"].keyframe_insert("default_value", frame=f)

        n_bg_workshop.inputs["Strength"].default_value = ws_str
        n_bg_workshop.inputs["Strength"].keyframe_insert("default_value", frame=f)

        n_bg_studio.inputs["Strength"].default_value = st_str
        n_bg_studio.inputs["Strength"].keyframe_insert("default_value", frame=f)

        n_bg_cam.inputs["Color"].default_value = (*cam_rgb, 1.0)
        n_bg_cam.inputs["Color"].keyframe_insert("default_value", frame=f)

        n_bg_cam.inputs["Strength"].default_value = cam_str
        n_bg_cam.inputs["Strength"].keyframe_insert("default_value", frame=f)

    # Strictly CONSTANT interpolation across all World shader node F-curves (Blender 5.3 Slotted Actions)
    _set_fcurve_interp(nt, "CONSTANT")
    _set_fcurve_interp(world, "CONSTANT")
    return world, hdri_status


# ============================================================================
# 4. STAGE 1 — MODE C FORENSIC BALLISTIC LAB (`X = 0.0`, Beats 1 & 6)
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
    cove_radius: float = 0.55,
    cove_segs: int = 20,
    side_wing_curve: float = 0.65,
) -> bpy.types.Object:
    """Build a seamless studio infinity sweep (floor -> smooth quarter-cove -> back wall + wrapped wings)."""
    bm = bmesh.new()

    # Profile in local (Y, Z) from front floor edge -> cove tangent -> quarter arc -> vertical wall top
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

    # Horizontal X ribs with subtle forward-curving side wings so oblique camera rays never escape
    x_cols = 18
    half_w = 0.5 * width_x
    rings: list[list[bmesh.types.BMVert]] = []
    for ix in range(x_cols + 1):
        u = (ix / float(x_cols)) * 2.0 - 1.0  # -1..+1
        px = u * half_w
        wing_pull = side_wing_curve * (abs(u) ** 3.2)
        col_verts: list[bmesh.types.BMVert] = []
        for py, pz in profile_yz:
            # Pull vertical wall edges gently forward (-Y) on far left/right wings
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
    # Main body seated at Z=0
    _add_box(bm, (0.0, 0.0, 0.5 * h), (w, d, h), mat_index=0, bevel_width=0.008, bevel_segments=2)
    # Recessed top lid rim
    _add_box(bm, (0.0, 0.0, h - 0.03), (w + 0.025, d + 0.025, 0.06), mat_index=0, bevel_width=0.005)
    # Corner reinforcements & clasps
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


def _build_stage1_lab(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any], dict[str, Any]]:
    """
    Stage 1 (`STAGE_LAB = (0, 0, 0)`, Beats 1 & 6 — Mode C Forensic Ballistic Lab):
    Room bounds X: -4.2..+4.2, Y: -3.2..+3.8, Z: 0.0..3.2 (`-Y` camera bay open for unobstructed sightlines
    & rich 32-bit `aircraft_workshop_01.exr` reflections on Glock steel and Officer eyes).
    """
    root = _make_empty("Stage1_ForensicLab_Root", col, location=C.STAGE_LAB)
    objs: dict[str, Any] = {}
    cc0_props: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    x_min, x_max = -4.20, 4.20
    y_min, y_max = -3.20, 3.80
    z_floor, z_ceil = C.LAB_FLOOR_Z, C.LAB_CEILING_Z
    room_w = x_max - x_min
    room_d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)

    # ── 1A. Concrete Architectural Shell (Floor, +Y Wall w/ Observation Window Cutout, -X/+X Walls) ──
    bm_shell = bmesh.new()
    # Floor slab (Z: -0.18..0.00)
    _add_box(bm_shell, (cx, cy, z_floor - 0.09), (room_w + 0.30, room_d + 0.30, 0.18), mat_index=0)

    # Left (-X) concrete wall & Right (+X) concrete wall
    wall_t = 0.22
    _add_box(bm_shell, (x_min - 0.5 * wall_t, cy, 0.5 * z_ceil), (wall_t, room_d + 0.30, z_ceil), mat_index=0)
    _add_box(bm_shell, (x_max + 0.5 * wall_t, cy, 0.5 * z_ceil), (wall_t, room_d + 0.30, z_ceil), mat_index=0)

    # +Y Back Concrete Wall with TRUE architectural opening for Ballistic Observation Window
    # Window aperture: X in [-1.45, +1.75], Z in [1.05, 2.38]
    win_x0, win_x1 = -1.45, 1.75
    win_z0, win_z1 = 1.05, 2.38
    back_y = y_max + 0.5 * wall_t
    # Lower dado beneath window
    _add_box(bm_shell, (cx, back_y, 0.5 * win_z0), (room_w + 0.30, wall_t, win_z0), mat_index=0)
    # Upper header above window
    hdr_h = z_ceil - win_z1
    _add_box(bm_shell, (cx, back_y, win_z1 + 0.5 * hdr_h), (room_w + 0.30, wall_t, hdr_h), mat_index=0)
    # Left concrete pier beside window
    left_w = win_x0 - (x_min - 0.15)
    _add_box(
        bm_shell,
        ((x_min - 0.15) + 0.5 * left_w, back_y, 0.5 * (win_z0 + win_z1)),
        (left_w, wall_t, win_z1 - win_z0),
        mat_index=0,
    )
    # Right concrete pier beside window
    right_w = (x_max + 0.15) - win_x1
    _add_box(
        bm_shell,
        (win_x1 + 0.5 * right_w, back_y, 0.5 * (win_z0 + win_z1)),
        (right_w, wall_t, win_z1 - win_z0),
        mat_index=0,
    )

    # Structural concrete pilasters along -X, +X, and +Y for architectural depth & shadows
    for py in (-2.0, 0.0, 2.0, 3.65):
        _add_box(bm_shell, (x_min + 0.08, py, 0.5 * z_ceil), (0.16, 0.24, z_ceil), mat_index=0, bevel_width=0.008)
        _add_box(bm_shell, (x_max - 0.08, py, 0.5 * z_ceil), (0.16, 0.24, z_ceil), mat_index=0, bevel_width=0.008)
    for px in (-4.05, -1.58, 1.88, 4.05):
        _add_box(bm_shell, (px, y_max - 0.07, 0.5 * z_ceil), (0.20, 0.14, z_ceil), mat_index=0, bevel_width=0.008)

    # Dark anodized steel baseboard kickplates & side safety bumper rails (mat_index=1)
    _add_box(bm_shell, (cx, y_max - 0.015, 0.07), (room_w, 0.03, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_shell, (x_min + 0.015, cy, 0.07), (0.03, room_d, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_shell, (x_max - 0.015, cy, 0.07), (0.03, room_d, 0.14), mat_index=1, bevel_width=0.003)
    # Side wall industrial conduit pipes + range safety handrails
    for sx in (x_min + 0.05, x_max - 0.05):
        _add_box(bm_shell, (sx, cy, 1.12), (0.05, room_d - 0.2, 0.055), mat_index=1, bevel_width=0.004)
        _add_box(bm_shell, (sx, cy, 2.72), (0.04, room_d - 0.2, 0.04), mat_index=1, bevel_width=0.003)

    objs["lab_shell"] = _finalize_bmesh(
        bm_shell,
        name="Env_Lab_ConcreteShell",
        col=col,
        materials=[m["concrete_lab"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # ── 1B. Recessed Range Distance Stripes (0.5m increments across firing corridor) ──
    bm_stripes = bmesh.new()
    lane_half_y = 1.32
    # Longitudinal range lane boundary lines
    for ly in (-lane_half_y, lane_half_y):
        _add_box(bm_stripes, (0.0, ly, 0.0018), (7.60, 0.042, 0.0036), mat_index=0, bevel_width=0.0008)
    # Transverse 0.5m range increment stripes from X = -3.5 to +3.5
    for step_idx in range(-7, 8):
        rx = step_idx * 0.50
        is_major = (step_idx % 2 == 0)
        stripe_w = 0.048 if is_major else 0.026
        mat_idx = 0 if is_major else 1
        _add_box(
            bm_stripes,
            (rx, 0.0, 0.0016),
            (stripe_w, 2.0 * lane_half_y - 0.08, 0.0032),
            mat_index=mat_idx,
            bevel_width=0.0006,
        )
        # Side tick notches at lane margins
        for ly in (-lane_half_y - 0.14, lane_half_y + 0.14):
            _add_box(bm_stripes, (rx, ly, 0.0016), (0.030, 0.16, 0.0032), mat_index=mat_idx, bevel_width=0.0006)
    objs["range_stripes"] = _finalize_bmesh(
        bm_stripes,
        name="Env_Lab_RangeDistanceStripes",
        col=col,
        materials=[m["range_stripe"], m["range_stripe_white"]],
        smooth=False,
        parent=root,
    )

    # ── 1C. Dark Charcoal Drop Ceiling (`Z = 3.20`) + 4 Recessed 5600K LED Troffers ──
    bm_ceil = bmesh.new()
    # Main dark charcoal ceiling slab (recessed above troffer housings)
    _add_box(bm_ceil, (cx, cy, z_ceil + 0.09), (room_w + 0.30, room_d + 0.30, 0.14), mat_index=0)
    # Suspended charcoal ceiling T-grid framework (mat_index=1)
    for gx in (-4.0, -2.6, -1.2, 0.0, 1.2, 2.6, 4.0):
        _add_box(bm_ceil, (gx, cy, z_ceil - 0.008), (0.045, room_d, 0.024), mat_index=1)
    for gy in (-3.0, -1.8, -0.6, 0.6, 1.8, 3.0):
        _add_box(bm_ceil, (cx, gy, z_ceil - 0.008), (room_w, 0.045, 0.024), mat_index=1)

    troffer_positions = [
        (-1.45, -0.15),
        (1.25, -0.15),
        (-1.45, 1.95),
        (1.25, 1.95),
    ]
    troffer_w, troffer_d = 1.16, 0.42
    for tx, ty in troffer_positions:
        # Chamfered recessed aluminum/dark-steel perimeter trim
        frame_t = 0.045
        _add_box(bm_ceil, (tx, ty - 0.5 * troffer_d, z_ceil - 0.018), (troffer_w + 0.08, frame_t, 0.05), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx, ty + 0.5 * troffer_d, z_ceil - 0.018), (troffer_w + 0.08, frame_t, 0.05), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx - 0.5 * troffer_w, ty, z_ceil - 0.018), (frame_t, troffer_d + 0.04, 0.05), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx + 0.5 * troffer_w, ty, z_ceil - 0.018), (frame_t, troffer_d + 0.04, 0.05), mat_index=1, bevel_width=0.003)
        # Fine center cross-louver bars for anti-toy architectural realism
        for lx in (-0.30, 0.0, 0.30):
            _add_box(bm_ceil, (tx + lx, ty, z_ceil - 0.014), (0.014, troffer_d - 0.02, 0.022), mat_index=1)

    objs["lab_ceiling"] = _finalize_bmesh(
        bm_ceil,
        name="Env_Lab_CharcoalDropCeiling",
        col=col,
        materials=[m["charcoal_ceiling"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # Separate emissive LED troffer diffuser mesh so we can gate it cleanly to Beats 1 & 6
    bm_led = bmesh.new()
    for tx, ty in troffer_positions:
        _add_box(bm_led, (tx, ty, z_ceil - 0.002), (troffer_w - 0.03, troffer_d - 0.03, 0.014), mat_index=0)
    led_obj = _finalize_bmesh(
        bm_led,
        name="Env_Lab_TrofferLED_Panels",
        col=col,
        materials=[m["troffer_led"]],
        smooth=False,
        parent=root,
    )
    _key_visibility(led_obj, visible_beats=(1, 6), total_frames=total_frames)
    objs["troffer_panels"] = led_obj

    # ── 1D. Acoustic Dark Baffles along +Y Back Wall ──
    bm_baffles = bmesh.new()
    # Left bank (X: -3.90..-1.75, Z: 0.52..2.92) & Right bank (X: +2.02..+3.90, Z: 0.52..2.92)
    for bank_x0, bank_x1 in ((-3.88, -1.75), (2.04, 3.88)):
        bw = bank_x1 - bank_x0
        bcx = 0.5 * (bank_x0 + bank_x1)
        # Dark steel backing rail frame
        _add_box(bm_baffles, (bcx, y_max - 0.025, 1.72), (bw + 0.06, 0.028, 2.44), mat_index=1, bevel_width=0.003)
        num_slats = max(14, int(bw / 0.095))
        pitch = bw / float(num_slats)
        for i in range(num_slats):
            sx = bank_x0 + (i + 0.5) * pitch
            # Alternating depth ribbed acoustic wedges catching raking rim light
            depth_y = 0.068 if (i % 2 == 0) else 0.048
            _add_box(
                bm_baffles,
                (sx, y_max - 0.035 - 0.5 * depth_y, 1.72),
                (pitch * 0.62, depth_y, 2.34),
                mat_index=0,
                bevel_width=0.004,
            )
    # Upper acoustic header baffles spanning above the observation window (Z: 2.52..3.06)
    num_hdr = 42
    hdr_pitch = 7.60 / float(num_hdr)
    for i in range(num_hdr):
        sx = -3.80 + (i + 0.5) * hdr_pitch
        _add_box(
            bm_baffles,
            (sx, y_max - 0.055, 2.79),
            (hdr_pitch * 0.58, 0.055, 0.50),
            mat_index=0,
            bevel_width=0.003,
        )
    objs["acoustic_baffles"] = _finalize_bmesh(
        bm_baffles,
        name="Env_Lab_AcousticBaffles",
        col=col,
        materials=[m["acoustic_baffle"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # ── 1E. Ballistic Observation Glass Window + Warmly Lit Control-Room Interior (NEVER Black Void!) ──
    bm_win = bmesh.new()
    win_cx = 0.5 * (win_x0 + win_x1)
    win_cz = 0.5 * (win_z0 + win_z1)
    win_w = win_x1 - win_x0
    win_h = win_z1 - win_z0
    # Heavy armored perimeter steel frame & deep chamfered window sill (mat_index=0)
    _add_box(bm_win, (win_cx, y_max + 0.02, win_z0 + 0.02), (win_w + 0.14, 0.28, 0.07), mat_index=0, bevel_width=0.005)
    _add_box(bm_win, (win_cx, y_max + 0.02, win_z1 - 0.02), (win_w + 0.14, 0.26, 0.06), mat_index=0, bevel_width=0.004)
    _add_box(bm_win, (win_x0 + 0.02, y_max + 0.02, win_cz), (0.07, 0.26, win_h), mat_index=0, bevel_width=0.004)
    _add_box(bm_win, (win_x1 - 0.02, y_max + 0.02, win_cz), (0.07, 0.26, win_h), mat_index=0, bevel_width=0.004)
    # 2 intermediate vertical armored mullions splitting window into 3 bays
    for mx in (win_x0 + win_w / 3.0, win_x0 + 2.0 * win_w / 3.0):
        _add_box(bm_win, (mx, y_max + 0.03, win_cz), (0.055, 0.14, win_h - 0.06), mat_index=0, bevel_width=0.004)
    # Thick laminated ballistic glass pane (`38mm` polycarbonate-glass sandwich, mat_index=1)
    _add_box(bm_win, (win_cx, y_max + 0.04, win_cz), (win_w - 0.06, 0.038, win_h - 0.06), mat_index=1)
    objs["observation_window"] = _finalize_bmesh(
        bm_win,
        name="Env_Lab_ObservationWindow",
        col=col,
        materials=[m["dark_frame_steel"], m["ballistic_glass"]],
        smooth=False,
        parent=root,
    )

    # Warm control-room interior room behind the ballistic glass (`Y = 3.95..5.65`)
    bm_ctrl = bmesh.new()
    ctrl_y0, ctrl_y1 = y_max + 0.22, y_max + 1.85
    ctrl_cy = 0.5 * (ctrl_y0 + ctrl_y1)
    ctrl_d = ctrl_y1 - ctrl_y0
    ctrl_w = win_w + 1.40
    # Warm-toned rear wall, side walls, floor & ceiling of control booth (mat_index=0)
    _add_box(bm_ctrl, (win_cx, ctrl_y1 + 0.08, 1.55), (ctrl_w, 0.16, 3.10), mat_index=0)
    _add_box(bm_ctrl, (win_cx - 0.5 * ctrl_w, ctrl_cy, 1.55), (0.16, ctrl_d, 3.10), mat_index=0)
    _add_box(bm_ctrl, (win_cx + 0.5 * ctrl_w, ctrl_cy, 1.55), (0.16, ctrl_d, 3.10), mat_index=0)
    _add_box(bm_ctrl, (win_cx, ctrl_cy, 3.02), (ctrl_w, ctrl_d, 0.14), mat_index=0)
    _add_box(bm_ctrl, (win_cx, ctrl_cy, 0.00), (ctrl_w, ctrl_d, 0.14), mat_index=0)
    # Observation console desk & overhead equipment shelf (mat_index=1)
    _add_box(bm_ctrl, (win_cx, ctrl_y0 + 0.52, 0.92), (win_w - 0.10, 0.68, 0.055), mat_index=1, bevel_width=0.004)
    _add_box(bm_ctrl, (win_cx, ctrl_y1 - 0.18, 2.08), (win_w + 0.40, 0.34, 0.045), mat_index=1, bevel_width=0.003)
    # Dual forensic telemetry monitors angled on control desk (bezel mat_index=1, glowing screen mat_index=3)
    for mon_x, yaw in ((win_cx - 0.55, 0.14), (win_cx + 0.38, -0.16)):
        _add_box(bm_ctrl, (mon_x, ctrl_y0 + 0.62, 1.24), (0.54, 0.035, 0.32), mat_index=1, rot_euler=(0.0, 0.0, yaw), bevel_width=0.004)
        _add_box(bm_ctrl, (mon_x, ctrl_y0 + 0.598, 1.24), (0.50, 0.008, 0.28), mat_index=3, rot_euler=(0.0, 0.0, yaw))
        _add_box(bm_ctrl, (mon_x, ctrl_y0 + 0.64, 1.03), (0.06, 0.05, 0.18), mat_index=1)
    # Warm 2900K practical under-shelf glow strip (mat_index=2)
    _add_box(bm_ctrl, (win_cx, ctrl_y1 - 0.16, 2.04), (win_w + 0.20, 0.045, 0.022), mat_index=2)

    ctrl_obj = _finalize_bmesh(
        bm_ctrl,
        name="Env_Lab_ControlRoomInterior",
        col=col,
        materials=[
            m["control_room_wall"],
            m["dark_frame_steel"],
            m["control_warm_lamp"],
            m["control_monitor_screen"],
        ],
        smooth=False,
        parent=root,
    )
    _key_visibility(ctrl_obj, visible_beats=(1, 6), total_frames=total_frames)
    objs["control_room"] = ctrl_obj

    # ── 1F. Heavy Brushed-Steel Ballistic Workbench at Y = +1.85 w/ Test Blocks & Calipers ──
    bm_bench = bmesh.new()
    wb_x, wb_y = 0.00, 1.85
    wb_w, wb_d, wb_h = 2.08, 0.78, 0.88
    top_t = 0.055
    # Heavy brushed-steel tabletop (mat_index=0) + raised backsplash lip
    _add_box(bm_bench, (wb_x, wb_y, wb_h - 0.5 * top_t), (wb_w, wb_d, top_t), mat_index=0, bevel_width=0.004, bevel_segments=3)
    _add_box(bm_bench, (wb_x, wb_y + 0.5 * wb_d - 0.015, wb_h + 0.032), (wb_w, 0.03, 0.065), mat_index=0, bevel_width=0.003)
    # Welded dark steel frame legs seated strictly at Z = 0.00 + cross stretchers + lower shelf (mat_index=1)
    leg_h = wb_h - top_t
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lx = wb_x + sx * (0.5 * wb_w - 0.065)
            ly = wb_y + sy * (0.5 * wb_d - 0.065)
            _add_box(bm_bench, (lx, ly, 0.5 * leg_h), (0.062, 0.062, leg_h), mat_index=1, bevel_width=0.003)
            # Heavy steel leveling footpad on Z=0 for crisp contact AO shadow
            _add_cylinder(bm_bench, (lx, ly, 0.012), radius=0.045, depth=0.024, segments=14, mat_index=0)
    # Side & longitudinal apron beams + lower equipment shelf
    _add_box(bm_bench, (wb_x, wb_y - 0.5 * wb_d + 0.065, leg_h - 0.04), (wb_w - 0.14, 0.045, 0.065), mat_index=1)
    _add_box(bm_bench, (wb_x, wb_y + 0.5 * wb_d - 0.065, leg_h - 0.04), (wb_w - 0.14, 0.045, 0.065), mat_index=1)
    _add_box(bm_bench, (wb_x, wb_y, 0.22), (wb_w - 0.14, wb_d - 0.14, 0.032), mat_index=1, bevel_width=0.003)

    # Prop 1 on Workbench: NIJ Roma Plastilina Ballistic Clay Test Block inside Steel Box Frame
    clay_x, clay_y = wb_x - 0.50, wb_y + 0.02
    clay_w, clay_d, clay_h = 0.36, 0.28, 0.24
    _add_box(bm_bench, (clay_x, clay_y, wb_h + 0.5 * clay_h + 0.012), (clay_w, clay_d, clay_h), mat_index=2, bevel_width=0.006)
    # Open steel retention frame around clay block
    _add_box(bm_bench, (clay_x, clay_y, wb_h + 0.008), (clay_w + 0.05, clay_d + 0.05, 0.016), mat_index=0, bevel_width=0.002)
    for sx in (-1.0, 1.0):
        _add_box(bm_bench, (clay_x + sx * (0.5 * clay_w + 0.014), clay_y, wb_h + 0.5 * clay_h + 0.012), (0.022, clay_d + 0.04, clay_h + 0.01), mat_index=0, bevel_width=0.002)
    _add_box(bm_bench, (clay_x, clay_y + 0.5 * clay_d + 0.014, wb_h + 0.5 * clay_h + 0.012), (clay_w + 0.05, 0.022, clay_h + 0.01), mat_index=0, bevel_width=0.002)

    # Prop 2 on Workbench: Precision Brushed-Steel Vernier Calipers resting diagonally at (+0.16, 1.72, 0.88)
    cal_x, cal_y, cal_z = wb_x + 0.16, wb_y - 0.12, wb_h + 0.006
    cal_rot = (0.0, 0.0, math.radians(-22.0))
    _add_box(bm_bench, (cal_x, cal_y, cal_z), (0.28, 0.018, 0.005), mat_index=0, rot_euler=cal_rot, bevel_width=0.0008)
    _add_box(bm_bench, (cal_x - 0.105, cal_y - 0.028, cal_z), (0.024, 0.072, 0.005), mat_index=0, rot_euler=cal_rot, bevel_width=0.0008)
    _add_box(bm_bench, (cal_x - 0.042, cal_y - 0.050, cal_z), (0.024, 0.072, 0.005), mat_index=0, rot_euler=cal_rot, bevel_width=0.0008)
    # Digital readout housing on caliper slider
    _add_box(bm_bench, (cal_x - 0.015, cal_y - 0.006, cal_z + 0.007), (0.072, 0.034, 0.012), mat_index=1, rot_euler=cal_rot, bevel_width=0.0015)

    # Prop 3 on Workbench: Steel Ballistic Test Witness Blocks & Ceramic Sample Holder (+0.62, 1.90, 0.88)
    blk_x, blk_y = wb_x + 0.62, wb_y + 0.04
    _add_box(bm_bench, (blk_x, blk_y, wb_h + 0.014), (0.34, 0.24, 0.028), mat_index=1, bevel_width=0.003)
    _add_box(bm_bench, (blk_x - 0.07, blk_y + 0.02, wb_h + 0.115), (0.12, 0.032, 0.175), mat_index=0, bevel_width=0.003)
    _add_box(bm_bench, (blk_x + 0.08, blk_y - 0.03, wb_h + 0.085), (0.11, 0.045, 0.115), mat_index=0, rot_euler=(0.0, 0.0, math.radians(15.0)), bevel_width=0.003)

    objs["workbench"] = _finalize_bmesh(
        bm_bench,
        name="Env_Lab_BallisticWorkbench",
        col=col,
        materials=[m["brushed_steel"], m["dark_frame_steel"], m["ballistic_clay"]],
        smooth=False,
        parent=root,
    )

    # ── 1G. Real Poly Haven CC0 3D Props (`old_military_crate` & `plastic_crate_02`) ──
    try:
        mil_crate = cc0_assets.load_polyhaven_model(
            "old_military_crate",
            res="2k",
            root_name="Env_Lab_CC0_MilitaryCrate",
            collection=col,
            target_max_dim_m=0.85,
            ground_z0=True,
        )
        mil_crate.parent = root
        mil_crate.location = Vector((2.25, 1.55, 0.0))
        mil_crate.rotation_euler = Euler((0.0, 0.0, math.radians(-16.0)), "XYZ")
        cc0_props["old_military_crate"] = mil_crate
    except Exception as exc:  # noqa: BLE001
        print(f"[lab_env] Offline fallback for CC0 'old_military_crate': {exc}", flush=True)
        cc0_props["old_military_crate"] = _build_fallback_crate(
            "Env_Lab_Fallback_MilitaryCrate",
            col=col,
            mat=m["fallback_crate_olive"],
            trim_mat=m["dark_frame_steel"],
            dims=(0.85, 0.48, 0.42),
            location=(2.25, 1.55, 0.0),
            yaw_deg=-16.0,
            parent=root,
        )

    try:
        plas_crate = cc0_assets.load_polyhaven_model(
            "plastic_crate_02",
            res="2k",
            root_name="Env_Lab_CC0_PlasticCrate",
            collection=col,
            target_max_dim_m=0.58,
            ground_z0=True,
        )
        plas_crate.parent = root
        plas_crate.location = Vector((-2.35, 1.45, 0.0))
        plas_crate.rotation_euler = Euler((0.0, 0.0, math.radians(14.0)), "XYZ")
        cc0_props["plastic_crate_02"] = plas_crate
    except Exception as exc:  # noqa: BLE001
        print(f"[lab_env] Offline fallback for CC0 'plastic_crate_02': {exc}", flush=True)
        cc0_props["plastic_crate_02"] = _build_fallback_crate(
            "Env_Lab_Fallback_PlasticCrate",
            col=col,
            mat=m["fallback_crate_polymer"],
            trim_mat=m["dark_frame_steel"],
            dims=(0.58, 0.40, 0.34),
            location=(-2.35, 1.45, 0.0),
            yaw_deg=14.0,
            parent=root,
        )

    # ── 1H. Stage 1 Multi-Layer Mode C Lighting Rig (Active ONLY Beats 1 & 6 -> ZERO Light Leak) ──
    # 1) 4 Cool 6000K Overhead Troffer Softboxes directly beneath recessed LED fixtures (-42% vs R1 so face never washes out)
    troffer_energies = (44.0, 45.0, 33.5, 33.5)
    troffer_lights: list[bpy.types.Object] = []
    for idx, ((tx, ty), energy) in enumerate(zip(troffer_positions, troffer_energies), start=1):
        lt = _make_light(
            name=f"Env_Lab_TrofferSoftbox_{idx}",
            light_type="AREA",
            col=col,
            location=(tx, ty, z_ceil - 0.10),
            target=(tx, ty, 0.0),
            color=_kelvin_to_rgb(6000),
            energy=energy,
            parent=root,
            shape="RECTANGLE",
            size=troffer_w,
            size_y=troffer_d,
            spread_deg=90.0,
        )
        _key_stage_light_energy(lt, active_beats=(1, 6), on_energy=energy, total_frames=total_frames)
        troffer_lights.append(lt)
    lights["troffer_softboxes"] = troffer_lights

    # 2) Sculpted Warm 3200K Rembrandt Side-Key (45° off camera right) modeling Officer's face, vest & Beat-6 plate
    rembrandt_key = _make_light(
        name="Env_Lab_Officer_RembrandtKey_3200K",
        light_type="AREA",
        col=col,
        location=(1.72, -1.64, 2.16),
        target=(1.02, -0.01, 1.48),
        color=_kelvin_to_rgb(3200),
        energy=68.0,
        parent=root,
        shape="RECTANGLE",
        size=0.82,
        size_y=0.72,
        spread_deg=68.0,
    )
    _key_stage_light_energy(rembrandt_key, active_beats=(1, 6), on_energy=68.0, total_frames=total_frames)
    lights["officer_rembrandt_key"] = rembrandt_key

    # 3) Crisp Cool 6500K Edge Rim (camera-left rear-3/4) carving Officer's profile & black tactical vest MOLLE edges
    cool_edge_rim = _make_light(
        name="Env_Lab_Officer_CoolEdgeRim_6500K",
        light_type="AREA",
        col=col,
        location=(-0.22, 1.38, 2.24),
        target=(1.02, -0.01, 1.46),
        color=_kelvin_to_rgb(6500),
        energy=88.0,
        parent=root,
        shape="RECTANGLE",
        size=0.42,
        size_y=1.15,
        spread_deg=58.0,
    )
    _key_stage_light_energy(cool_edge_rim, active_beats=(1, 6), on_energy=88.0, total_frames=total_frames)
    lights["officer_cool_edge_rim"] = cool_edge_rim

    # 4) Warm 3200K Practical Tungsten Architectural Rims separating Shooter & Officer back-right from Concrete Wall
    rim_main = _make_light(
        name="Env_Lab_TungstenRim_Main",
        light_type="AREA",
        col=col,
        location=(0.05, 2.35, 2.48),
        target=(-0.10, 0.00, 1.35),
        color=_kelvin_to_rgb(3200),
        energy=95.0,
        parent=root,
        shape="RECTANGLE",
        size=2.10,
        size_y=0.45,
        spread_deg=76.0,
    )
    _key_stage_light_energy(rim_main, active_beats=(1, 6), on_energy=95.0, total_frames=total_frames)
    lights["tungsten_rim_main"] = rim_main

    rim_officer = _make_light(
        name="Env_Lab_TungstenRim_Officer",
        light_type="AREA",
        col=col,
        location=(2.70, 1.25, 2.15),
        target=C.OFFICER_CHEST_WORLD,
        color=_kelvin_to_rgb(3200),
        energy=42.0,
        parent=root,
        shape="RECTANGLE",
        size=0.95,
        size_y=0.55,
        spread_deg=64.0,
    )
    _key_stage_light_energy(rim_officer, active_beats=(1, 6), on_energy=42.0, total_frames=total_frames)
    lights["tungsten_rim_officer"] = rim_officer

    # 5) Subtle Camera-Side Glock & Range Fill (5400K) preserving Rembrandt shadow ratio on Officer's face
    key_fill = _make_light(
        name="Env_Lab_HeroFillKey",
        light_type="AREA",
        col=col,
        location=(-0.35, -2.55, 2.12),
        target=(-0.45, 0.00, 1.36),
        color=_kelvin_to_rgb(5400),
        energy=34.0,
        parent=root,
        shape="RECTANGLE",
        size=1.45,
        size_y=0.95,
        spread_deg=78.0,
    )
    _key_stage_light_energy(key_fill, active_beats=(1, 6), on_energy=34.0, total_frames=total_frames)
    lights["hero_fill_key"] = key_fill

    # 6) Warm 2800K Control-Room Interior Fill behind Ballistic Observation Glass
    ctrl_fill = _make_light(
        name="Env_Lab_ControlRoomWarmFill",
        light_type="AREA",
        col=col,
        location=(win_cx, ctrl_cy + 0.15, 2.45),
        target=(win_cx, ctrl_cy, 1.05),
        color=_kelvin_to_rgb(2800),
        energy=95.0,
        parent=root,
        shape="RECTANGLE",
        size=1.80,
        size_y=0.75,
        spread_deg=110.0,
    )
    _key_stage_light_energy(ctrl_fill, active_beats=(1, 6), on_energy=95.0, total_frames=total_frames)
    lights["control_room_fill"] = ctrl_fill

    # 7) V16 0.42m Softbox Eye Catchlight (`52W, diffuse_factor=0.14, specular_factor=1.80`) tracking Officer Eyes
    eye_cl_pos = (0.30, -1.12, 1.72)
    eye_catch = _make_light(
        name="Env_Lab_Officer_EyeCatchlight",
        light_type="AREA",
        col=col,
        location=eye_cl_pos,
        target=C.OFFICER_EYES_WORLD,
        color=_kelvin_to_rgb(5600),
        energy=52.0,
        parent=root,
        shape="DISK",
        size=0.42,
        spread_deg=62.0,
        diffuse_factor=0.14,
        specular_factor=1.80,
    )
    _key_stage_light_energy(eye_catch, active_beats=(1, 6), on_energy=52.0, total_frames=total_frames)
    # Track Officer eye recoil during Beat 1C impact cleanly
    eye_catch.rotation_mode = "QUATERNION"
    for f in (1, 196, 206, 216, 232, 250, 270, 300, 1531, total_frames):
        if f <= total_frames:
            eye_catch.rotation_quaternion = _aim_quat(eye_cl_pos, C.officer_eyes_world_at(f))
            eye_catch.keyframe_insert("rotation_quaternion", frame=f)
    _set_fcurve_interp(eye_catch, "LINEAR", prefix="rotation_quaternion")
    lights["officer_eye_catchlight"] = eye_catch

    # 8) Fiery Orange Muzzle Flash POINT Light (`260W` peak, `(1.0, 0.50, 0.16)` strictly at `f=58..63` — zero slide blowout!)
    muzzle_pos = (C.MUZZLE_WORLD[0] + 0.06, C.MUZZLE_WORLD[1], C.MUZZLE_WORLD[2])
    muzzle_flash = _make_light(
        name="Env_Lab_MuzzleFlash_Point",
        light_type="POINT",
        col=col,
        location=muzzle_pos,
        color=(1.00, 0.50, 0.16),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.055,
    )
    _key_pulsed_light_energy(
        muzzle_flash,
        keyframes=[
            (1, 0.0, "CONSTANT"),
            (57, 0.0, "CONSTANT"),
            (58, 260.0, "LINEAR"),
            (59, 245.0, "LINEAR"),
            (60, 200.0, "LINEAR"),
            (61, 135.0, "LINEAR"),
            (62, 72.0, "LINEAR"),
            (63, 28.0, "LINEAR"),
            (64, 0.0, "CONSTANT"),
            (301, 0.0, "CONSTANT"),
            (601, 0.0, "CONSTANT"),
            (901, 0.0, "CONSTANT"),
            (1201, 0.0, "CONSTANT"),
            (1531, 0.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["muzzle_flash"] = muzzle_flash

    return root, objs, cc0_props, lights


# ============================================================================
# 5. STAGE 2 — MODE A TEAL CYCLORAMA (`X = 20.0`, Beat 2: 301..600)
# ============================================================================

def _build_stage2_kevlar(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 2 (`STAGE_KEVLAR = (20, 0, 1.35)`, Beat 2 — Mode A `@zackdfilms` Teal Cyclorama `#227e92`):
    Curved matte teal sweep behind `+Y` (`Y = +1.4m`) and floor below (`Z = 0.75m`), lit with warm golden
    4200K key, cool cyan 7200K rim, and crisp overhead kicker separating golden 3D Kevlar fibers & copper slug.
    """
    sx, sy, sz = C.STAGE_KEVLAR
    root = _make_empty("Stage2_TealKevlar_Root", col, location=(sx, sy, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # Seamless curved matte teal sweep (Y = +1.4m back wall, floor Z = 0.75m)
    objs["teal_sweep"] = _build_curved_cyclorama(
        name="Env_Stage2_TealCycloramaSweep",
        col=col,
        mat=m["teal_cyclorama"],
        parent=root,
        width_x=7.20,
        floor_z=0.75,
        y_front=-1.90,
        y_back=1.40,
        wall_top_z=3.45,
        cove_radius=0.58,
        cove_segs=24,
        side_wing_curve=0.68,
    )

    # 1) Warm Golden Key AREA (`4200K`, -45% vs R1) illuminating copper 9mm ogive & golden 3D Kevlar aramid fibers
    key_gold = _make_light(
        name="Env_Stage2_WarmGoldenKey",
        light_type="AREA",
        col=col,
        location=(-0.88, -1.18, 2.10),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(4200),
        energy=66.0,
        parent=root,
        shape="RECTANGLE",
        size=0.92,
        size_y=0.68,
        spread_deg=80.0,
    )
    _key_stage_light_energy(key_gold, active_beats=(2,), on_energy=66.0, total_frames=total_frames)
    lights["warm_golden_key"] = key_gold

    # 2) Cool Cyan Rim AREA (`7200K`, -45% vs R1) chiseling rear weave trampoline cone & mushrooming bullet rim
    rim_cyan = _make_light(
        name="Env_Stage2_CoolCyanRim",
        light_type="AREA",
        col=col,
        location=(0.95, 0.72, 1.92),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(7200),
        energy=81.0,
        parent=root,
        shape="RECTANGLE",
        size=0.88,
        size_y=0.56,
        spread_deg=70.0,
    )
    _key_stage_light_energy(rim_cyan, active_beats=(2,), on_energy=81.0, total_frames=total_frames)
    lights["cool_cyan_rim"] = rim_cyan

    # 3) Crisp Top Kicker (`5600K`, -45% vs R1) laying a sharp specular ribbon across individual 3D Kevlar splines & slug
    top_kick = _make_light(
        name="Env_Stage2_TopFiberKicker",
        light_type="AREA",
        col=col,
        location=(-0.05, 0.16, 2.48),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(5600),
        energy=58.0,
        parent=root,
        shape="RECTANGLE",
        size=0.78,
        size_y=0.24,
        spread_deg=56.0,
    )
    _key_stage_light_energy(top_kick, active_beats=(2,), on_energy=58.0, total_frames=total_frames)
    lights["top_kicker"] = top_kick

    # 4) Soft Radial Teal Backdrop Wash (`5400K`, -45% vs R1) keeping #227e92 sweep rich & saturated
    cyc_wash = _make_light(
        name="Env_Stage2_TealSweepWash",
        light_type="AREA",
        col=col,
        location=(0.0, 0.42, 2.38),
        target=(0.0, 1.40, 1.42),
        color=_kelvin_to_rgb(5400),
        energy=32.0,
        parent=root,
        shape="RECTANGLE",
        size=1.80,
        size_y=0.85,
        spread_deg=110.0,
    )
    _key_stage_light_energy(cyc_wash, active_beats=(2,), on_energy=32.0, total_frames=total_frames)
    lights["cyclorama_wash"] = cyc_wash

    return root, objs, lights


# ============================================================================
# 6. STAGE 3 — MODE B HIGH-KEY CLINICAL OR (`X = 40.0`, Beat 3: 601..900)
# ============================================================================

def _build_stage3_clinical(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 3 (`STAGE_CLINICAL = (40, 0, 1.35)`, Beat 3 — Mode B High-Key Clinical OR):
    Bright powder-blue curved cyclorama + bright neutral floor (`Z = 0.75m`), huge `1.8m × 1.8m` `6000K`
    overhead surgical softbox, strong `7500K` frontal fill, gentle backlight behind ribcage, and dedicated
    cyclorama wash so ZERO crushed blacks occur (strictly hits `p50 = 0.62–0.72` and `p05 >= 0.28`).
    """
    sx, sy, sz = C.STAGE_CLINICAL
    root = _make_empty("Stage3_ClinicalOR_Root", col, location=(sx, sy, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # Bright powder-blue curved cyclorama behind +Y (`Y = +1.55m`)
    objs["clinical_cyclorama"] = _build_curved_cyclorama(
        name="Env_Stage3_ClinicalPowderBlueSweep",
        col=col,
        mat=m["clinical_or_backdrop"],
        parent=root,
        width_x=7.60,
        floor_z=0.745,
        y_front=-2.10,
        y_back=1.55,
        wall_top_z=3.60,
        cove_radius=0.62,
        cove_segs=24,
        side_wing_curve=0.72,
    )

    # Bright neutral high-key clinical floor deck (`Z = 0.75m`) boosting upward wrap fill into ribcage
    bm_floor = bmesh.new()
    _add_box(bm_floor, (0.0, -0.45, 0.735), (6.80, 2.80, 0.03), mat_index=0, bevel_width=0.008)
    objs["clinical_floor"] = _finalize_bmesh(
        bm_floor,
        name="Env_Stage3_ClinicalNeutralFloor",
        col=col,
        materials=[m["clinical_floor"]],
        smooth=False,
        parent=root,
    )

    # 1) Overhead `1.8m × 1.8m` `6000K` Surgical Softbox (130W calibrated Mode B exposure)
    overhead_or = _make_light(
        name="Env_Stage3_OverheadSurgicalSoftbox",
        light_type="AREA",
        col=col,
        location=(0.0, -0.05, 2.75),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(6000),
        energy=130.0,
        parent=root,
        shape="RECTANGLE",
        size=1.80,
        size_y=1.80,
        spread_deg=126.0,
    )
    _key_stage_light_energy(overhead_or, active_beats=(3,), on_energy=130.0, total_frames=total_frames)
    lights["overhead_surgical_softbox"] = overhead_or

    # 2) Clean `7500K` Frontal Clinical Fill (75W — keeps p05=0.30..0.42 without washing out rib modeling)
    front_fill = _make_light(
        name="Env_Stage3_FrontalClinicalFill",
        light_type="AREA",
        col=col,
        location=(-0.22, -1.78, 1.56),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(7500),
        energy=75.0,
        parent=root,
        shape="RECTANGLE",
        size=1.65,
        size_y=1.25,
        spread_deg=132.0,
    )
    _key_stage_light_energy(front_fill, active_beats=(3,), on_energy=75.0, total_frames=total_frames)
    lights["frontal_fill"] = front_fill

    # 3) Gentle Translucent Backlight behind Ribcage & Heart (`5600K`, 70W)
    back_rib = _make_light(
        name="Env_Stage3_RibcageBacklight",
        light_type="AREA",
        col=col,
        location=(0.12, 0.96, 1.44),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(5600),
        energy=70.0,
        parent=root,
        shape="RECTANGLE",
        size=1.15,
        size_y=0.92,
        spread_deg=112.0,
        visible_transmission=False,
    )
    _key_stage_light_energy(back_rib, active_beats=(3,), on_energy=70.0, total_frames=total_frames)
    lights["ribcage_backlight"] = back_rib

    # 4) Twin Even Cyclorama Backdrop Washes (`6500K`, 50W each) for clean Mode B powder-blue p50=0.62..0.70
    cyc_washes: list[bpy.types.Object] = []
    for idx, wx in enumerate((-1.20, 1.20), start=1):
        cw = _make_light(
            name=f"Env_Stage3_BackdropWash_{idx}",
            light_type="AREA",
            col=col,
            location=(wx, 0.48, 2.42),
            target=(wx * 0.85, 1.55, 1.48),
            color=_kelvin_to_rgb(6500),
            energy=50.0,
            parent=root,
            shape="RECTANGLE",
            size=1.75,
            size_y=1.05,
            spread_deg=124.0,
            visible_transmission=False,
        )
        _key_stage_light_energy(cw, active_beats=(3,), on_energy=50.0, total_frames=total_frames)
        cyc_washes.append(cw)
    lights["cyclorama_washes"] = cyc_washes

    return root, objs, lights


# ============================================================================
# 7. STAGE 4 — MODE D WARM-MAUVE SATIN REFLECTIVE STAGE (`X = 60.0`, Beat 4: 901..1200)
# ============================================================================

def _build_stage4_knife(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 4 (`STAGE_KNIFE = (60, 0, 1.35)`, Beat 4 — Mode D Warm-Mauve Satin Reflective Macro Stage):
    Sleek glossy-satin reflective deck (`Z = 1.15m`) catching crisp blade & golden Kevlar reflections beneath,
    dark backdrop behind `+Y`, dramatic hard `5800K` rim catching steel blade bevel + warm localized `2800K`
    kicker on the parting golden Kevlar fibers.
    """
    sx, sy, sz = C.STAGE_KNIFE
    root = _make_empty("Stage4_SatinKnife_Root", col, location=(sx, sy, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # Glossy-satin reflective deck strictly seated with top reflective plane at Z = 1.15m
    bm_deck = bmesh.new()
    _add_box(bm_deck, (0.0, 0.05, 1.12), (7.20, 4.20, 0.06), mat_index=0, bevel_width=0.008, bevel_segments=3)
    # Subtle beveled dark anodized edge trim framing the hero macro plinth
    _add_box(bm_deck, (0.0, -2.02, 1.12), (7.24, 0.05, 0.066), mat_index=1, bevel_width=0.004)
    objs["satin_deck"] = _finalize_bmesh(
        bm_deck,
        name="Env_Stage4_SatinMauveDeck",
        col=col,
        materials=[m["satin_mauve_stage"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # Dark matte curved backdrop behind `+Y` (`Y = +1.85m`)
    objs["dark_backdrop"] = _build_curved_cyclorama(
        name="Env_Stage4_DarkVelvetBackdrop",
        col=col,
        mat=m["satin_dark_backdrop"],
        parent=root,
        width_x=7.40,
        floor_z=1.10,
        y_front=1.20,
        y_back=1.85,
        wall_top_z=3.65,
        cove_radius=0.35,
        cove_segs=16,
        side_wing_curve=0.75,
    )

    # 1) Dramatic High-Contrast Hard Rim Light (`5800K`) catching the mirror-honed steel blade bevel
    blade_rim = _make_light(
        name="Env_Stage4_BladeHardRim_5800K",
        light_type="AREA",
        col=col,
        location=(0.56, 0.62, 1.88),
        target=(-0.02, 0.0, sz),
        color=_kelvin_to_rgb(5800),
        energy=185.0,
        parent=root,
        shape="RECTANGLE",
        size=0.58,
        size_y=0.14,
        spread_deg=46.0,
    )
    _key_stage_light_energy(blade_rim, active_beats=(4,), on_energy=185.0, total_frames=total_frames)
    lights["blade_hard_rim"] = blade_rim

    # 2) Warm Localized `2800K` Kicker focused tightly on the parting golden Kevlar fibers & stopped 9mm
    warm_kicker = _make_light(
        name="Env_Stage4_KevlarWarmKicker_2800K",
        light_type="SPOT",
        col=col,
        location=(-0.50, -0.82, 1.64),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(2800),
        energy=118.0,
        parent=root,
        spot_size_deg=38.0,
        spot_blend=0.45,
        shadow_soft_size=0.042,
    )
    _key_stage_light_energy(warm_kicker, active_beats=(4,), on_energy=118.0, total_frames=total_frames)
    lights["kevlar_warm_kicker"] = warm_kicker

    # 3) Low Grazing Satin-Deck Sheen Accent (`4400K`) activating warm-mauve metallic reflections at Z=1.15m
    deck_graze = _make_light(
        name="Env_Stage4_SatinDeckSheen",
        light_type="AREA",
        col=col,
        location=(-1.15, -0.92, 1.34),
        target=(0.05, 0.12, 1.15),
        color=_kelvin_to_rgb(4400),
        energy=36.0,
        parent=root,
        shape="RECTANGLE",
        size=0.88,
        size_y=0.28,
        spread_deg=70.0,
    )
    _key_stage_light_energy(deck_graze, active_beats=(4,), on_energy=36.0, total_frames=total_frames)
    lights["satin_deck_sheen"] = deck_graze

    # 4) Slim Top Specular Strip (`6200K`) running along the knife spine & flattened 9mm jacket
    spine_strip = _make_light(
        name="Env_Stage4_TopBladeStrip",
        light_type="AREA",
        col=col,
        location=(-0.12, -0.14, 2.24),
        target=(-0.03, 0.0, sz),
        color=_kelvin_to_rgb(6200),
        energy=52.0,
        parent=root,
        shape="RECTANGLE",
        size=0.68,
        size_y=0.09,
        spread_deg=54.0,
    )
    _key_stage_light_energy(spine_strip, active_beats=(4,), on_energy=52.0, total_frames=total_frames)
    lights["top_blade_strip"] = spine_strip

    return root, objs, lights


# ============================================================================
# 8. STAGE 5 — CLIMAX HIGH-SPEED BALLISTIC RANGE (`X = 80.0`, Beat 5: 1201..1530)
# ============================================================================

def _build_stage5_ceramic(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 5 (`STAGE_CERAMIC = (80, 0, 1.35)`, Beat 5 — Climax High-Speed Ballistic Range):
    Dark charcoal industrial test bay with recessed cyan metric calibration laser lines (`Emission 3.0`) on
    back wall, hard `5600K` overhead spotlight slicing down onto the SiC ceramic strike face, and intense warm
    amber backlight pulsing across `f=1296..1345` for the 32-shard Voronoi shatter explosion.
    """
    sx, sy, sz = C.STAGE_CERAMIC
    root = _make_empty("Stage5_CeramicRange_Root", col, location=(sx, sy, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # ── 5A. Dark Charcoal Industrial Test Bay Shell (`Y = +1.75` back wall, floor `Z = 0.75`) ──
    bm_bay = bmesh.new()
    bay_w = 7.60
    bay_y_back = 1.75
    bay_floor_z = 0.75
    bay_ceil_z = 3.28
    # Industrial floor deck, back wall, side armor walls, overhead ceiling bay (mat_index=0)
    _add_box(bm_bay, (0.0, -0.10, bay_floor_z - 0.06), (bay_w, 4.40, 0.12), mat_index=0)
    _add_box(bm_bay, (0.0, bay_y_back + 0.09, 0.5 * (bay_floor_z + bay_ceil_z)), (bay_w, 0.18, bay_ceil_z - bay_floor_z), mat_index=0)
    _add_box(bm_bay, (-0.5 * bay_w - 0.09, -0.10, 0.5 * (bay_floor_z + bay_ceil_z)), (0.18, 4.40, bay_ceil_z - bay_floor_z), mat_index=0)
    _add_box(bm_bay, (0.5 * bay_w + 0.09, -0.10, 0.5 * (bay_floor_z + bay_ceil_z)), (0.18, 4.40, bay_ceil_z - bay_floor_z), mat_index=0)
    _add_box(bm_bay, (0.0, -0.10, bay_ceil_z + 0.08), (bay_w + 0.36, 4.40, 0.16), mat_index=0)

    # Heavy dark-steel ballistic gantry ribs & instrumentation rails (mat_index=1)
    for rx in (-3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0):
        _add_box(bm_bay, (rx, bay_y_back - 0.04, 0.5 * (bay_floor_z + bay_ceil_z)), (0.075, 0.08, bay_ceil_z - bay_floor_z), mat_index=1, bevel_width=0.004)
        _add_box(bm_bay, (rx, 0.0, bay_ceil_z - 0.06), (0.09, 3.60, 0.10), mat_index=1, bevel_width=0.004)
    # Recessed horizontal calibration channels along back wall
    for rz in (0.98, 2.18):
        _add_box(bm_bay, (0.0, bay_y_back - 0.03, rz), (bay_w - 0.30, 0.06, 0.055), mat_index=1, bevel_width=0.003)

    objs["ceramic_bay"] = _finalize_bmesh(
        bm_bay,
        name="Env_Stage5_IndustrialTestBay",
        col=col,
        materials=[m["ceramic_bay_wall"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # ── 5B. Recessed Cyan Metric Calibration Laser Lines (`Emission 3.0`) on Back Wall ──
    bm_laser = bmesh.new()
    laser_y = bay_y_back - 0.006
    # Vertical metric lines every 0.25m across X = -2.25..+2.25
    for idx in range(-9, 10):
        lx = idx * 0.25
        is_meter = (idx % 4 == 0)
        line_w = 0.0065 if is_meter else 0.0038
        _add_box(bm_laser, (lx, laser_y, 1.55), (line_w, 0.005, 1.18), mat_index=0)
    # Horizontal datum lines (center boreline strictly aligned to hero Z = 1.35m!)
    for lz, lh in ((1.05, 0.0042), (1.35, 0.0068), (1.65, 0.0042), (1.95, 0.0042)):
        _add_box(bm_laser, (0.0, laser_y, lz), (4.60, 0.005, lh), mat_index=0)
    # Fine 5cm Vernier metric ticks along the Z = 1.35m boreline axis
    for tick_i in range(-36, 37):
        if tick_i % 5 == 0:
            continue
        tx = tick_i * 0.05
        _add_box(bm_laser, (tx, laser_y, 1.35), (0.0028, 0.004, 0.042), mat_index=0)

    laser_obj = _finalize_bmesh(
        bm_laser,
        name="Env_Stage5_CyanMetricLaserGrid",
        col=col,
        materials=[m["ceramic_laser_cyan"]],
        smooth=False,
        parent=root,
    )
    _key_visibility(laser_obj, visible_beats=(5,), total_frames=total_frames)
    objs["cyan_laser_grid"] = laser_obj

    # ── 5C. Stage 5 High-Speed Climax Lighting Rig (Active ONLY Beat 5: 1201..1530) ──
    # 1) Overhead `5600K` Hard Spotlight slicing straight down onto the SiC ceramic strike face (-55% vs R1)
    overhead_spot = _make_light(
        name="Env_Stage5_OverheadHardSpot_5600K",
        light_type="SPOT",
        col=col,
        location=(-0.08, -0.22, 2.66),
        target=(0.0, 0.0, sz),
        color=_kelvin_to_rgb(5600),
        energy=148.0,
        parent=root,
        spot_size_deg=34.0,
        spot_blend=0.28,
        shadow_soft_size=0.032,
    )
    _key_stage_light_energy(overhead_spot, active_beats=(5,), on_energy=148.0, total_frames=total_frames)
    lights["overhead_hard_spot"] = overhead_spot

    # 2) Fiery Amber Backlight Pulsing (`f=1296..1345`, -55% vs R1) for high-contrast Voronoi shatter
    amber_back = _make_light(
        name="Env_Stage5_ShatterAmberBacklight",
        light_type="AREA",
        col=col,
        location=(0.34, 0.58, 1.38),
        target=(-0.02, -0.05, sz),
        color=(1.00, 0.42, 0.08),
        energy=0.0,
        parent=root,
        shape="RECTANGLE",
        size=0.68,
        size_y=0.58,
        spread_deg=76.0,
    )
    _key_pulsed_light_energy(
        amber_back,
        keyframes=[
            (1, 0.0, "CONSTANT"),
            (301, 0.0, "CONSTANT"),
            (601, 0.0, "CONSTANT"),
            (901, 0.0, "CONSTANT"),
            (1201, 14.0, "CONSTANT"),
            (1295, 14.0, "LINEAR"),
            (1296, 153.0, "LINEAR"),   # EV["ceramic_shatter_hit"] = 1296
            (1304, 171.0, "LINEAR"),   # Fiery fracture cone flash
            (1318, 128.0, "LINEAR"),
            (1325, 106.0, "LINEAR"),   # High-contrast dramatic glow at preview frame f=1325
            (1336, 52.0, "LINEAR"),
            (1345, 16.0, "CONSTANT"),
            (1531, 0.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["shatter_amber_backlight"] = amber_back

    # 3) Localized Fiery Amber Impact Spark POINT Burst (`180W` peak, `(1.0, 0.42, 0.08)`) igniting Voronoi shard bevels
    shatter_spark = _make_light(
        name="Env_Stage5_ImpactSparkPulse",
        light_type="POINT",
        col=col,
        location=(-0.065, -0.085, sz + 0.015),
        color=(1.00, 0.42, 0.08),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.055,
    )
    _key_pulsed_light_energy(
        shatter_spark,
        keyframes=[
            (1, 0.0, "CONSTANT"),
            (301, 0.0, "CONSTANT"),
            (601, 0.0, "CONSTANT"),
            (901, 0.0, "CONSTANT"),
            (1201, 0.0, "CONSTANT"),
            (1295, 0.0, "CONSTANT"),
            (1296, 180.0, "LINEAR"),
            (1302, 155.0, "LINEAR"),
            (1316, 82.0, "LINEAR"),
            (1325, 48.0, "LINEAR"),
            (1340, 0.0, "CONSTANT"),
            (1531, 0.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["impact_spark_pulse"] = shatter_spark

    # 4) Cool High-Speed Front-Side Rifle Tracking Fill (`6400K`) illuminating incoming 5.56mm & vortex rings
    rifle_fill = _make_light(
        name="Env_Stage5_RifleTrackingFill",
        light_type="AREA",
        col=col,
        location=(-0.78, -1.16, 1.72),
        target=(-0.12, 0.0, sz),
        color=_kelvin_to_rgb(6400),
        energy=54.0,
        parent=root,
        shape="RECTANGLE",
        size=0.92,
        size_y=0.46,
        spread_deg=82.0,
    )
    _key_stage_light_energy(rifle_fill, active_beats=(5,), on_energy=54.0, total_frames=total_frames)
    lights["rifle_tracking_fill"] = rifle_fill

    # 5) Crisp Cyan Edge Rim (`7400K`) separating white-cyan UHMWPE debris-catcher backer without clipping
    uhmwpe_rim = _make_light(
        name="Env_Stage5_UHMWPE_CyanRim",
        light_type="AREA",
        col=col,
        location=(0.68, -0.44, 1.66),
        target=(0.06, 0.0, sz),
        color=_kelvin_to_rgb(7400),
        energy=48.0,
        parent=root,
        shape="RECTANGLE",
        size=0.56,
        size_y=0.66,
        spread_deg=66.0,
    )
    _key_stage_light_energy(uhmwpe_rim, active_beats=(5,), on_energy=48.0, total_frames=total_frames)
    lights["uhmwpe_cyan_rim"] = uhmwpe_rim

    return root, objs, lights


# ============================================================================
# 9. MASTER PUBLIC ENTRYPOINT
# ============================================================================

def build_environment(
    col: bpy.types.Collection,
    mats: dict[str, Any],
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """
    Build the complete 5-Stage Multi-Mode Environment, Unified 32-Bit `.exr` HDRI World IBL,
    Poly Haven CC0 Lab Props, and Zero-Light-Leak Beat-Gated Lighting Rig for `bulletproof-jacket-truth`.
    """
    mats_dict: dict[str, Any] = mats if mats is not None else {}
    resolved_mats = _ensure_env_materials(mats_dict)

    world, hdri_status = _build_world_hdri(total_frames=total_frames)

    s1_root, s1_objs, s1_cc0, s1_lights = _build_stage1_lab(col, resolved_mats, total_frames=total_frames)
    s2_root, s2_objs, s2_lights = _build_stage2_kevlar(col, resolved_mats, total_frames=total_frames)
    s3_root, s3_objs, s3_lights = _build_stage3_clinical(col, resolved_mats, total_frames=total_frames)
    s4_root, s4_objs, s4_lights = _build_stage4_knife(col, resolved_mats, total_frames=total_frames)
    s5_root, s5_objs, s5_lights = _build_stage5_ceramic(col, resolved_mats, total_frames=total_frames)

    print(
        f"[lab_env] Built 5 non-overlapping stages (X=0..80m) | HDRIs={hdri_status} | "
        f"CC0 Props={list(s1_cc0.keys())}",
        flush=True,
    )

    return {
        "world": world,
        "hdri_status": hdri_status,
        "stages": {
            "stage1_lab": s1_root,
            "stage2_kevlar": s2_root,
            "stage3_clinical": s3_root,
            "stage4_knife": s4_root,
            "stage5_ceramic": s5_root,
        },
        "objects": {
            "stage1": s1_objs,
            "stage2": s2_objs,
            "stage3": s3_objs,
            "stage4": s4_objs,
            "stage5": s5_objs,
        },
        "cc0_props": s1_cc0,
        "lights": {
            "stage1": s1_lights,
            "stage2": s2_lights,
            "stage3": s3_lights,
            "stage4": s4_lights,
            "stage5": s5_lights,
        },
    }
