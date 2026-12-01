"""
range_env.py — 4-Stage Multi-Mode Environment, 32-Bit EXR HDRI World IBL & Zero-Leak Lighting TD
for Episode `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Actually Works (All 7 Layers Explained)"
(Blender 5.3.0 Cycles OPTIX, 60 fps, 2700 frames, 45.0 s, V16 Forensic Native-4K Standard).

Public API:
    build_environment(col, mats: dict, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]

Architecture (4 Non-Overlapping Spatial Stages at X = 0, 25, 50, 75 m — ZERO Light Leak):
  - Unified 32-Bit `.exr` HDRI World (`cc0_assets.apply_hdri_world`):
      * Loads Poly Haven `aircraft_workshop_01` (2k `.exr`) for rich metallic, eye, glass, and weapon
        reflections across all 4 stages, with `CONSTANT`-keyframed World IBL `Background` strength:
          - `0.55` in Mode C Stage 1 (Beats 1 & 7) & Stage 4 Ballistic Chamber (Beats 5 & 6)
          - `0.38` in Stage 2 (Beat 2) & Stage 3 (Beats 3 & 4) macro stages so studio key/rim lights dominate
      * Splits `LightPath.Is Camera Ray` into clean per-beat backdrop tones (never overexposed).
  - Stage 1 (`X = 0.0 m`, Beats 1 `f=1..300` & 7 `f=2521..2700` — Mode C Ballistic Proving Range):
      * Textured concrete floor (`concrete_lab`), recessed 0.5 m range lane stripes, back acoustic ballistic
        walls (`X = +4.0 m`, `X = -4.2 m`, `Y = +2.6 m` — `-Y` 100% open for cameras), charcoal drop ceiling
        (`Z = 3.40 m`) with 3 recessed `5600K` LED troffers (`troffer_led`), recessed `6800K` cool daylight
        glass skylight, warm `3000K` practical range sconces, real Poly Haven CC0 props (`old_military_crate`,
        `plastic_crate_02`), high-speed Phantom cinema camera on tripod (`Y = +1.70 m`), dedicated `0.42 m`
        Eye Catchlight AREA (`52 W`, `diffuse_factor=0.14`, `specular_factor=1.75`) tracking SWAT Operator
        eyes, crisp Glock 19 Gen 5 Beat-1A macro key/rim, and `f=59..64` orange muzzle flash POINT pulse.
  - Stage 2 (`X = 25.0 m`, Beat 2 `f=301..720` — Mode A Cobalt-Teal Studio Cyclorama):
      * Seamless curved cobalt-teal cyclorama sweep (`cobalt_teal_cyclorama`) behind `Y = +1.8 m`, crisp
        overhead softbox, warm golden `3400K` rim light, subtle cool blue `7800K` edge kicker, and controlled
        front fill sculpting all 7 floating exploded armor layers cleanly.
  - Stage 3 (`X = 50.0 m`, Beats 3 `f=721..1230` & 4 `f=1231..1680` — Mode D Dark Satin Macro Stage):
      * Reflective satin macro stage floor (`satin_macro_stage` at `Z = 1.12 m`), dark charcoal curved backdrop
        (`Y = +1.40 m`), high-contrast dual warm-amber & cool-cyan rim softboxes, overhead sculpting strip,
        satin-deck graze sheen, and subtle Beat-3 stress-wave core pulse making 240+ golden 3D Kevlar fibers,
        copper mushrooming slug, and warm-tan NIJ Roma Plastilina #1 clay dent read cinema-grade.
  - Stage 4 (`X = 75.0 m`, Beats 5 `f=1681..2070` & 6 `f=2071..2520` — High-Contrast Ballistic Lab Chamber):
      * Covers all 3 sub-benches (`4A Y=0.0`, `4B Y=+0.90`, `4C Y=-0.95`) with dedicated `CONSTANT`-keyed
        light pools switching cleanly across Beat 5A (`1681..1875`), Beat 5B (`1876..2070`), and Beat 6
        (`2071..2520`), dark ballistic baffle walls behind `+Y` & `+X` + visibility-gated cross-bench baffle
        screens so sparks, AR500 upward spall spray, and 36 glowing SiC ceramic shards pop with razor contrast.

Blender 5.3.0 Compliance:
  - Always appends materials to `mesh.materials` BEFORE `bm.to_mesh(mesh)` (never `.materials.clear()`).
  - Iterates Slotted Action F-curves exclusively via `C.iter_action_fcurves(action)`.
  - Routes `LightPath.Is Shadow Ray -> Transparent BSDF` on all transmissive glass materials.
  - Strict 180-degree clearance: ALL walls, props, and fixtures stay strictly clear of cameras (`cam_y < -0.45 m`).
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

# 8 Non-Overlapping Window Starts covering all 7 Beats + Stage 4A / 4B / 4C sub-bench switches
WINDOW_CUTS: tuple[tuple[str, int], ...] = (
    ("beat1", 1),        # Stage 1: Mode C Proving Range (f=1..300)
    ("beat2", 301),      # Stage 2: Mode A Cobalt-Teal Cyclorama (f=301..720)
    ("beat3", 721),      # Stage 3: Mode D Dark Satin Kevlar Stress-Wave (f=721..1230)
    ("beat4", 1231),     # Stage 3: Mode D Dark Satin Mushrooming & NIJ Clay (f=1231..1680)
    ("beat5a", 1681),    # Stage 4A: Rifle Lab — 5.56mm vs Soft Kevlar (f=1681..1875)
    ("beat5b", 1876),    # Stage 4B: Rifle Lab — AR500 Steel Upward Spall (f=1876..2070)
    ("beat6", 2071),     # Stage 4C: Climax — Level IV SiC Ceramic Dwell & Shatter (f=2071..2520)
    ("beat7", 2521),     # Stage 1: Mode C Proving Range Survivor & Loop (f=2521..2700)
)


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
    with `CONSTANT` interpolation via `C.iter_action_fcurves` -> ZERO light leak across all 4 stages!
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
    receive strictly `0.0` (`CONSTANT`) while impact envelopes ramp smoothly inside their active beat.
    """
    ld = light_obj.data
    merged: dict[int, tuple[float, str]] = {cut_f: (0.0, "CONSTANT") for _w, cut_f in WINDOW_CUTS if cut_f <= total_frames}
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
    tint_rgb: tuple[float, float, float] = (0.82, 0.92, 0.96),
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
    """Resolve required studio materials from `mats` with calibrated V16 defensive fallbacks."""
    r: dict[str, bpy.types.Material] = {}

    # Core required materials from explainer_materials.py
    r["concrete_lab"] = _get_mat(
        mats,
        ("concrete_lab", "concrete_floor"),
        lambda: _make_simple_principled(
            "Env_Fallback_ConcreteLab",
            (0.140, 0.146, 0.156),
            roughness=0.72,
            noise_scale=6.5,
            bump_strength=0.14,
            bump_distance=0.004,
        ),
    )
    r["charcoal_ceiling"] = _get_mat(
        mats,
        "charcoal_ceiling",
        lambda: _make_simple_principled(
            "Env_Fallback_CharcoalCeiling",
            (0.011, 0.012, 0.016),
            roughness=0.86,
            noise_scale=28.0,
            bump_strength=0.08,
            bump_distance=0.002,
        ),
    )
    r["troffer_led"] = _get_mat(
        mats,
        "troffer_led",
        lambda: _make_simple_principled(
            "Env_Fallback_TrofferLED",
            (0.95, 0.97, 1.00),
            roughness=0.18,
            emission_color=_kelvin_to_rgb(5600),
            emission_strength=11.0,
        ),
    )
    r["cobalt_teal_cyclorama"] = _get_mat(
        mats,
        ("cobalt_teal_cyclorama", "teal_cyclorama"),
        lambda: _make_simple_principled(
            "Env_Fallback_CobaltTealCyclorama",
            (0.011, 0.148, 0.228),  # Deep cobalt-teal (#1a6d85)
            roughness=0.84,
        ),
    )
    r["satin_macro_stage"] = _get_mat(
        mats,
        ("satin_macro_stage", "satin_mauve_stage"),
        lambda: _make_simple_principled(
            "Env_Fallback_SatinMacroStage",
            (0.068, 0.056, 0.076),
            roughness=0.27,
            metallic=0.48,
            coat_weight=0.28,
            coat_roughness=0.12,
            noise_scale=72.0,
            bump_strength=0.016,
            bump_distance=0.0005,
        ),
    )
    r["brushed_steel"] = _get_mat(
        mats,
        ("brushed_steel", "steel_brushed"),
        lambda: _make_simple_principled(
            "Env_Fallback_BrushedSteel",
            (0.54, 0.56, 0.60),
            roughness=0.28,
            metallic=0.94,
            noise_scale=45.0,
            bump_strength=0.04,
            bump_distance=0.001,
        ),
    )
    r["ballistic_glass"] = _get_mat(
        mats,
        ("ballistic_glass", "skylight_glass"),
        lambda: _make_shadow_bypass_glass("Env_Fallback_BallisticGlass", (0.78, 0.90, 0.96), 0.035, 1.54, 0.92),
    )

    # Architectural & stage-specific accents
    r["dark_frame_steel"] = _get_mat(
        mats,
        "dark_frame_steel",
        lambda: _make_simple_principled(
            "Env_DarkFrameSteel",
            (0.036, 0.042, 0.050),
            roughness=0.36,
            metallic=0.86,
            noise_scale=35.0,
            bump_strength=0.03,
            bump_distance=0.0008,
        ),
    )
    r["acoustic_baffle"] = _get_mat(
        mats,
        "acoustic_baffle",
        lambda: _make_simple_principled(
            "Env_AcousticBallisticBaffle",
            (0.018, 0.021, 0.026),
            roughness=0.90,
            noise_scale=115.0,
            bump_strength=0.13,
            bump_distance=0.0022,
        ),
    )
    r["range_stripe"] = _get_mat(
        mats,
        "range_stripe",
        lambda: _make_simple_principled(
            "Env_RangeDistanceStripeMajor",
            (0.52, 0.39, 0.10),
            roughness=0.58,
            noise_scale=18.0,
            bump_strength=0.05,
            bump_distance=0.0015,
        ),
    )
    r["range_stripe_white"] = _get_mat(
        mats,
        "range_stripe_white",
        lambda: _make_simple_principled(
            "Env_RangeDistanceStripeMinor",
            (0.44, 0.46, 0.49),
            roughness=0.62,
            noise_scale=18.0,
            bump_strength=0.04,
            bump_distance=0.0015,
        ),
    )
    r["skylight_daylight"] = _get_mat(
        mats,
        "skylight_daylight",
        lambda: _make_simple_principled(
            "Env_SkylightDaylightPlenum_6800K",
            (0.76, 0.88, 1.00),
            roughness=0.25,
            emission_color=_kelvin_to_rgb(6800),
            emission_strength=5.2,
        ),
    )
    r["warm_sconce_bulb"] = _get_mat(
        mats,
        "warm_sconce_bulb",
        lambda: _make_simple_principled(
            "Env_WarmRangeSconce_3000K",
            (1.00, 0.72, 0.36),
            roughness=0.22,
            emission_color=_kelvin_to_rgb(3000),
            emission_strength=8.5,
        ),
    )
    r["phantom_body"] = _get_mat(
        mats,
        "phantom_body",
        lambda: _make_simple_principled(
            "Env_PhantomCameraBody",
            (0.022, 0.025, 0.030),
            roughness=0.38,
            metallic=0.32,
            coat_weight=0.10,
            noise_scale=280.0,
            bump_strength=0.06,
            bump_distance=0.0006,
        ),
    )
    r["phantom_accent"] = _get_mat(
        mats,
        "phantom_accent",
        lambda: _make_simple_principled(
            "Env_PhantomCineGoldAccent",
            (0.76, 0.56, 0.16),
            roughness=0.22,
            metallic=0.92,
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
        lambda: _make_shadow_bypass_glass("Env_PhantomLensGlass", (0.24, 0.42, 0.68), 0.018, 1.62, 0.88),
    )
    r["satin_dark_backdrop"] = _get_mat(
        mats,
        "satin_dark_backdrop",
        lambda: _make_simple_principled(
            "Env_Stage3_DarkCharcoalBackdrop",
            (0.015, 0.016, 0.022),
            roughness=0.84,
            noise_scale=45.0,
            bump_strength=0.03,
            bump_distance=0.001,
        ),
    )
    r["chamber_baffle_wall"] = _get_mat(
        mats,
        "chamber_baffle_wall",
        lambda: _make_simple_principled(
            "Env_Stage4_BallisticBaffleWall",
            (0.014, 0.017, 0.023),
            roughness=0.72,
            metallic=0.14,
            noise_scale=24.0,
            bump_strength=0.08,
            bump_distance=0.0025,
        ),
    )
    r["chamber_laser_cyan"] = _get_mat(
        mats,
        "chamber_laser_cyan",
        lambda: _make_simple_principled(
            "Env_Stage4_CalibrationLaserCyan",
            (0.05, 0.78, 0.96),
            roughness=0.14,
            emission_color=(0.06, 0.82, 1.00),
            emission_strength=2.8,
        ),
    )
    r["fallback_crate_olive"] = _make_simple_principled(
        "Env_FallbackMilitaryCrate",
        (0.11, 0.14, 0.08),
        roughness=0.68,
        noise_scale=18.0,
        bump_strength=0.12,
        bump_distance=0.003,
    )
    r["fallback_crate_polymer"] = _make_simple_principled(
        "Env_FallbackPolymerCrate",
        (0.08, 0.11, 0.14),
        roughness=0.44,
        coat_weight=0.08,
        noise_scale=420.0,
        bump_strength=0.08,
        bump_distance=0.0008,
    )
    return r


# ============================================================================
# 3. 32-BIT `.exr` HDRI WORLD (`cc0_assets.apply_hdri_world`) + PER-BEAT KEYS
# ============================================================================

def _build_world_hdri(total_frames: int) -> tuple[bpy.types.World, str]:
    """
    Configure the 32-bit Poly Haven `.exr` HDRI world (`aircraft_workshop_01`, 2k `.exr`) via
    `cc0_assets.apply_hdri_world(...)`, then keyframe World `Background` IBL strength cleanly:
      - `0.55` in Mode C Stage 1 (Beats 1 & 7) and Stage 4 Ballistic Chamber (Beats 5 & 6)
      - `0.38` in Stage 2 (Beat 2) and Stage 3 (Beats 3 & 4) macro stages so studio lights dominate
    Camera rays are gated via `LightPath.Is Camera Ray` to clean per-beat backdrop colors (`CONSTANT`).
    """
    hdri_status = "exr:aircraft_workshop_01_2k"
    n_bg_ibl: bpy.types.Node | None = None
    n_bg_cam: bpy.types.Node | None = None

    try:
        world = cc0_assets.apply_hdri_world(
            asset_id="aircraft_workshop_01",
            res="2k",
            strength=0.55,
            rot_z_deg=35.0,
            camera_bg_linear=(0.010, 0.014, 0.022),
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
        elems[0].color = (0.03, 0.036, 0.048, 1.0)
        elems[1].position = 0.52
        elems[1].color = (0.18, 0.21, 0.26, 1.0)
        e2 = elems.new(1.0)
        e2.color = (0.56, 0.63, 0.72, 1.0)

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

    # Per-window schedule: (frame, ibl_strength, cam_bg_linear_rgb, cam_bg_strength)
    world_schedule: list[tuple[int, float, tuple[float, float, float], float]] = [
        (1,    0.55, (0.010, 0.014, 0.022), 1.00),  # Beat 1  — Stage 1 Mode C Proving Range
        (301,  0.38, (0.011, 0.148, 0.228), 1.00),  # Beat 2  — Stage 2 Mode A Cobalt-Teal (#1a6d85)
        (721,  0.38, (0.012, 0.012, 0.018), 1.00),  # Beat 3  — Stage 3 Mode D Dark Satin Stress-Wave
        (1231, 0.38, (0.012, 0.012, 0.018), 1.00),  # Beat 4  — Stage 3 Mode D Cutaway & NIJ Clay
        (1681, 0.55, (0.008, 0.011, 0.018), 1.00),  # Beat 5A — Stage 4A Rifle Lab (5.56mm vs Soft Kevlar)
        (1876, 0.55, (0.008, 0.011, 0.018), 1.00),  # Beat 5B — Stage 4B Rifle Lab (AR500 Steel Spall)
        (2071, 0.55, (0.006, 0.009, 0.016), 1.00),  # Beat 6  — Stage 4C Climax (Level IV SiC Ceramic)
        (2521, 0.55, (0.010, 0.014, 0.022), 1.00),  # Beat 7  — Stage 1 Mode C Proving Range Finale & Loop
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
    cove_radius: float = 0.62,
    cove_segs: int = 24,
    side_wing_curve: float = 0.65,
) -> bpy.types.Object:
    """Build a seamless studio infinity sweep (floor -> smooth quarter-cove -> back wall + subtle wings)."""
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

    x_cols = 20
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
    Build a high-speed Phantom Flex4K/VEO ballistic range cinema camera mounted on a twin-tube
    heavy-duty fluid-head tripod (`Z = 0.00` seated feet, `Z ≈ 1.36 m` lens boreline).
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

    # Central bowl collar & mid-level spreader hub
    _add_cylinder(bm, (0.0, 0.0, crown_z), radius=0.076, depth=0.065, segments=18, mat_index=1)
    _add_cylinder(bm, (0.0, 0.0, mid_z), radius=0.042, depth=0.036, segments=14, mat_index=1)

    for leg_i in range(3):
        ang = math.radians(leg_i * 120.0 + 30.0)
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca  # tangent offset for twin upper tubes

        foot_pt = (foot_r * ca, foot_r * sa, 0.015)
        mid_pt = (mid_r * ca, mid_r * sa, mid_z)
        # Twin upper carbon/anodized tubes + single lower telescoping leg
        for side in (-0.018, 0.018):
            top_pt = (crown_r * ca + side * ta, crown_r * sa + side * tb, crown_z - 0.015)
            mid_side = (mid_r * ca + side * 0.65 * ta, mid_r * sa + side * 0.65 * tb, mid_z)
            _add_strut(bm, top_pt, mid_side, radius=0.010, segments=10, mat_index=0)
        _add_strut(bm, mid_pt, foot_pt, radius=0.012, segments=10, mat_index=1)
        # Mid-level spreader strut + lock clamp + rubber footpad
        _add_strut(bm, (0.0, 0.0, mid_z), mid_pt, radius=0.007, segments=8, mat_index=1)
        _add_cylinder(bm, mid_pt, radius=0.024, depth=0.042, segments=12, mat_index=1)
        _add_cylinder(bm, (foot_pt[0], foot_pt[1], 0.012), radius=0.022, depth=0.024, segments=12, mat_index=0)

    # ── 2) Fluid Head, Quick-Release Plate & Pan Handle ──
    head_z = 1.23
    _add_box(bm, (0.0, 0.0, head_z), (0.14, 0.11, 0.10), mat_index=1, bevel_width=0.006)
    _add_box(bm, (0.01, 0.0, head_z + 0.058), (0.20, 0.095, 0.020), mat_index=2, bevel_width=0.003)
    # Pan handle extending rearward (-X) and angled downward
    _add_strut(bm, (-0.06, 0.055, head_z + 0.01), (-0.34, 0.085, head_z - 0.14), radius=0.0085, segments=10, mat_index=1)
    _add_strut(bm, (-0.28, 0.079, head_z - 0.105), (-0.35, 0.087, head_z - 0.145), radius=0.014, segments=10, mat_index=0)

    # ── 3) Iconic Boxy Phantom Flex4K/VEO High-Speed Body (center Z = 1.375) ──
    body_z = 1.375
    _add_box(bm, (-0.01, 0.0, body_z), (0.24, 0.145, 0.155), mat_index=0, bevel_width=0.008, bevel_segments=2)
    # Recessed anodized cooling vent plates on both sides
    for sy in (-0.074, 0.074):
        _add_box(bm, (-0.02, sy, body_z), (0.16, 0.008, 0.095), mat_index=1, bevel_width=0.002)
        for vx in (-0.06, -0.03, 0.00, 0.03):
            _add_box(bm, (vx, sy * 1.04, body_z), (0.010, 0.005, 0.065), mat_index=2)
    # Top cinema carry handle + rail posts
    _add_box(bm, (-0.01, 0.0, body_z + 0.125), (0.19, 0.028, 0.024), mat_index=1, bevel_width=0.004)
    _add_box(bm, (-0.08, 0.0, body_z + 0.098), (0.024, 0.024, 0.048), mat_index=1, bevel_width=0.002)
    _add_box(bm, (0.06, 0.0, body_z + 0.098), (0.024, 0.024, 0.048), mat_index=1, bevel_width=0.002)
    # Rear V-mount battery pack + BNC high-speed sync connectors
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
    # Front-top glowing red high-speed REC tally LED
    _add_box(bm, (0.108, 0.038, body_z + 0.058), (0.010, 0.024, 0.014), mat_index=5, bevel_width=0.001)

    # ── 4) Telephoto Cine Prime Lens, Gold Focus Ring, Matte Box & Front Glass ──
    lens_y_rot = (0.0, math.pi * 0.5, 0.0)
    # PL lens mount flange
    _add_cylinder(bm, (0.122, 0.0, body_z), radius=0.046, depth=0.026, segments=22, mat_index=2, rot_euler=lens_y_rot)
    # Main telephoto barrel
    _add_cylinder(bm, (0.205, 0.0, body_z), radius=0.041, depth=0.145, segments=24, mat_index=0, rot_euler=lens_y_rot)
    # Cine focus/iris toothed accent rings
    _add_cylinder(bm, (0.178, 0.0, body_z), radius=0.0445, depth=0.016, segments=24, mat_index=3, rot_euler=lens_y_rot)
    _add_cylinder(bm, (0.228, 0.0, body_z), radius=0.044, depth=0.014, segments=24, mat_index=1, rot_euler=lens_y_rot)
    # Front flared matte-box hood
    _add_box(bm, (0.295, 0.0, body_z), (0.055, 0.132, 0.098), mat_index=0, bevel_width=0.004)
    # Optical front glass element (with Cycles shadow-ray bypass)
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
# 5. STAGE 1 — MODE C BALLISTIC PROVING RANGE (`X = 0.0 m`, Beats 1 & 7)
# ============================================================================

def _build_stage1_range(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any], dict[str, Any]]:
    """
    Stage 1 (`STAGE1_ORIGIN = (0, 0, 0)`, Beats 1 `f=1..300` & 7 `f=2521..2700` — Mode C Proving Range):
      - Textured concrete floor (`concrete_lab`), back acoustic ballistic walls at `X = +4.0 m` and
        `Y = +2.6 m` (plus `-X = -4.2 m` left concrete wall; `-Y` completely open for cameras!)
      - Charcoal drop ceiling (`Z = 3.40 m`) with 3 recessed `5600K` LED troffers (`troffer_led`)
      - Recessed `6800K` cool daylight glass skylight + warm `3000K` practical range sconces
      - Real CC0 props (`old_military_crate`, `plastic_crate_02`) + high-speed Phantom camera on tripod (`Y = +1.70 m`)
      - Dedicated `0.42 m` Eye Catchlight AREA (`52 W`, `diffuse_factor=0.14`, `specular_factor=1.75`)
        tracking SWAT Operator eyes + crisp key/rim for Glock 19 Gen 5 in Beat 1A & seamless Beat 7B loop!
    """
    root = _make_empty("Stage1_ProvingRange_Root", col, location=C.STAGE1_ORIGIN)
    objs: dict[str, Any] = {}
    cc0_props: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    x_min, x_max = -4.20, 4.00
    y_min, y_max = -3.40, 2.60
    z_floor, z_ceil = C.RANGE_FLOOR_Z, C.RANGE_CEILING_Z  # 0.00 .. 3.40 m
    room_w = x_max - x_min
    room_d = y_max - y_min
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    wall_t = 0.22

    # ── 1A. Textured Concrete Range Shell (`X = -4.2..+4.0`, `Y = -3.4..+2.6`, `-Y` 100% OPEN) ──
    bm_shell = bmesh.new()
    # Concrete floor slab (Z: -0.18..0.00)
    _add_box(bm_shell, (cx, cy, z_floor - 0.09), (room_w + 0.30, room_d + 0.30, 0.18), mat_index=0)
    # Back ballistic wall (`Y = +2.60 m`), Right ballistic wall (`X = +4.00 m`), Left wall (`X = -4.20 m`)
    _add_box(bm_shell, (cx, y_max + 0.5 * wall_t, 0.5 * z_ceil), (room_w + 0.36, wall_t, z_ceil), mat_index=0)
    _add_box(bm_shell, (x_max + 0.5 * wall_t, cy, 0.5 * z_ceil), (wall_t, room_d + 0.36, z_ceil), mat_index=0)
    _add_box(bm_shell, (x_min - 0.5 * wall_t, cy, 0.5 * z_ceil), (wall_t, room_d + 0.36, z_ceil), mat_index=0)

    # Structural pilasters along `+Y`, `+X`, and `-X` walls for rich architectural depth
    for px in (-4.05, -2.10, 0.00, 2.05, 3.85):
        _add_box(bm_shell, (px, y_max - 0.07, 0.5 * z_ceil), (0.20, 0.14, z_ceil), mat_index=0, bevel_width=0.008)
    for py in (-2.0, -0.2, 1.4, 2.45):
        _add_box(bm_shell, (x_max - 0.08, py, 0.5 * z_ceil), (0.16, 0.22, z_ceil), mat_index=0, bevel_width=0.008)
        _add_box(bm_shell, (x_min + 0.08, py, 0.5 * z_ceil), (0.16, 0.22, z_ceil), mat_index=0, bevel_width=0.008)

    # Dark anodized steel baseboard kickplates & safety rails (mat_index=1)
    _add_box(bm_shell, (cx, y_max - 0.015, 0.07), (room_w, 0.03, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_shell, (x_max - 0.015, cy, 0.07), (0.03, room_d, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_shell, (x_min + 0.015, cy, 0.07), (0.03, room_d, 0.14), mat_index=1, bevel_width=0.003)
    _add_box(bm_shell, (cx, y_max - 0.05, 1.08), (room_w - 0.20, 0.045, 0.055), mat_index=1, bevel_width=0.004)
    _add_box(bm_shell, (x_max - 0.05, cy, 1.08), (0.045, room_d - 0.20, 0.055), mat_index=1, bevel_width=0.004)

    objs["range_shell"] = _finalize_bmesh(
        bm_shell,
        name="Env_Range_ConcreteShell",
        col=col,
        materials=[m["concrete_lab"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # ── 1B. Acoustic Ballistic Rubber Baffles along `Y = +2.60 m` & `X = +4.00 m` ──
    bm_baffles = bmesh.new()
    # Back wall acoustic baffle bays between pilasters (Z: 0.42..3.04)
    for bx0, bx1 in ((-3.88, -2.26), (-1.94, -0.16), (0.16, 1.90), (2.20, 3.70)):
        bw = bx1 - bx0
        bcx = 0.5 * (bx0 + bx1)
        _add_box(bm_baffles, (bcx, y_max - 0.025, 1.73), (bw + 0.04, 0.026, 2.64), mat_index=1, bevel_width=0.003)
        n_slats = max(12, int(bw / 0.095))
        pitch = bw / float(n_slats)
        for i in range(n_slats):
            sx = bx0 + (i + 0.5) * pitch
            depth_y = 0.068 if (i % 2 == 0) else 0.046
            _add_box(
                bm_baffles,
                (sx, y_max - 0.036 - 0.5 * depth_y, 1.73),
                (pitch * 0.62, depth_y, 2.52),
                mat_index=0,
                bevel_width=0.004,
            )

    # Right ballistic stop-wall (`X = +4.00 m`) heavy angled rubber/steel backstop chevrons (Y: -1.6..+2.3)
    for by0, by1 in ((-1.75, -0.38), (-0.02, 1.22), (1.58, 2.32)):
        bd = by1 - by0
        bcy = 0.5 * (by0 + by1)
        _add_box(bm_baffles, (x_max - 0.026, bcy, 1.73), (0.028, bd + 0.04, 2.64), mat_index=1, bevel_width=0.003)
        n_slats = max(8, int(bd / 0.10))
        pitch = bd / float(n_slats)
        for i in range(n_slats):
            sy = by0 + (i + 0.5) * pitch
            depth_x = 0.066 if (i % 2 == 0) else 0.046
            _add_box(
                bm_baffles,
                (x_max - 0.036 - 0.5 * depth_x, sy, 1.73),
                (depth_x, pitch * 0.62, 2.52),
                mat_index=0,
                bevel_width=0.004,
            )

    objs["acoustic_baffles"] = _finalize_bmesh(
        bm_baffles,
        name="Env_Range_AcousticBallisticBaffles",
        col=col,
        materials=[m["acoustic_baffle"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # ── 1C. Recessed Range Floor Distance Stripes (0.5 m firing corridor markings) ──
    bm_stripes = bmesh.new()
    lane_half_y = 1.18
    for ly in (-lane_half_y, lane_half_y):
        _add_box(bm_stripes, (-0.10, ly, 0.0018), (7.40, 0.040, 0.0036), mat_index=0, bevel_width=0.0008)
    for step_idx in range(-7, 8):
        rx = step_idx * 0.50
        is_major = (step_idx % 2 == 0)
        stripe_w = 0.046 if is_major else 0.024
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
        name="Env_Range_FloorStripes",
        col=col,
        materials=[m["range_stripe"], m["range_stripe_white"]],
        smooth=False,
        parent=root,
    )

    # ── 1D. Charcoal Drop Ceiling (`Z = 3.40 m`) + 3 Recessed 5600K LED Troffers + 6800K Skylight ──
    bm_ceil = bmesh.new()
    # Ceiling slab split cleanly around recessed skylight aperture (`X: -1.65..+1.65`, `Y: +1.25..+2.15`)
    sky_x0, sky_x1 = -1.65, 1.65
    sky_y0, sky_y1 = 1.25, 2.15
    sky_cx = 0.5 * (sky_x0 + sky_x1)
    sky_cy = 0.5 * (sky_y0 + sky_y1)
    sky_w = sky_x1 - sky_x0
    sky_d = sky_y1 - sky_y0

    # Front slab (`Y: y_min..sky_y0`), Back slab (`Y: sky_y1..y_max`), Left & Right piers around skylight
    _add_box(bm_ceil, (cx, 0.5 * (y_min + sky_y0), z_ceil + 0.08), (room_w + 0.30, sky_y0 - y_min + 0.15, 0.14), mat_index=0)
    _add_box(bm_ceil, (cx, 0.5 * (sky_y1 + y_max), z_ceil + 0.08), (room_w + 0.30, y_max - sky_y1 + 0.15, 0.14), mat_index=0)
    _add_box(bm_ceil, (0.5 * (x_min + sky_x0), sky_cy, z_ceil + 0.08), (sky_x0 - x_min + 0.15, sky_d, 0.14), mat_index=0)
    _add_box(bm_ceil, (0.5 * (sky_x1 + x_max), sky_cy, z_ceil + 0.08), (x_max - sky_x1 + 0.15, sky_d, 0.14), mat_index=0)

    # Suspended ceiling T-grid framework (mat_index=1)
    for gx in (-4.0, -2.5, -1.0, 0.5, 2.0, 3.5):
        _add_box(bm_ceil, (gx, cy, z_ceil - 0.008), (0.044, room_d, 0.022), mat_index=1)
    for gy in (-2.8, -1.4, 0.0, 1.25, 2.15):
        _add_box(bm_ceil, (cx, gy, z_ceil - 0.008), (room_w, 0.044, 0.022), mat_index=1)

    # 3 Recessed 5600K LED Troffer Housings directly along the proving range firing corridor
    troffer_positions: list[tuple[float, float]] = [
        (-1.65, -0.05),
        (0.05, -0.05),
        (1.75, -0.05),
    ]
    troffer_w, troffer_d = 1.18, 0.44
    for tx, ty in troffer_positions:
        ft = 0.044
        _add_box(bm_ceil, (tx, ty - 0.5 * troffer_d, z_ceil - 0.018), (troffer_w + 0.08, ft, 0.05), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx, ty + 0.5 * troffer_d, z_ceil - 0.018), (troffer_w + 0.08, ft, 0.05), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx - 0.5 * troffer_w, ty, z_ceil - 0.018), (ft, troffer_d + 0.04, 0.05), mat_index=1, bevel_width=0.003)
        _add_box(bm_ceil, (tx + 0.5 * troffer_w, ty, z_ceil - 0.018), (ft, troffer_d + 0.04, 0.05), mat_index=1, bevel_width=0.003)
        for lx in (-0.30, 0.0, 0.30):
            _add_box(bm_ceil, (tx + lx, ty, z_ceil - 0.014), (0.014, troffer_d - 0.02, 0.022), mat_index=1)

    # Recessed Daylight Skylight Deep Mullion Coffer & Glass Frame (mat_index=1) + Glazing (mat_index=2)
    _add_box(bm_ceil, (sky_cx, sky_y0, z_ceil + 0.14), (sky_w + 0.12, 0.08, 0.32), mat_index=1, bevel_width=0.004)
    _add_box(bm_ceil, (sky_cx, sky_y1, z_ceil + 0.14), (sky_w + 0.12, 0.08, 0.32), mat_index=1, bevel_width=0.004)
    _add_box(bm_ceil, (sky_x0, sky_cy, z_ceil + 0.14), (0.08, sky_d + 0.08, 0.32), mat_index=1, bevel_width=0.004)
    _add_box(bm_ceil, (sky_x1, sky_cy, z_ceil + 0.14), (0.08, sky_d + 0.08, 0.32), mat_index=1, bevel_width=0.004)
    for mx in (-0.82, 0.0, 0.82):
        _add_box(bm_ceil, (mx, sky_cy, z_ceil + 0.10), (0.048, sky_d - 0.04, 0.09), mat_index=1, bevel_width=0.003)
    # Laminated skylight glass pane (shadow-ray bypass)
    _add_box(bm_ceil, (sky_cx, sky_cy, z_ceil + 0.12), (sky_w - 0.04, sky_d - 0.04, 0.022), mat_index=2)

    objs["range_ceiling"] = _finalize_bmesh(
        bm_ceil,
        name="Env_Range_CharcoalCeilingAndSkylight",
        col=col,
        materials=[m["charcoal_ceiling"], m["dark_frame_steel"], m["ballistic_glass"]],
        smooth=False,
        parent=root,
    )

    # Emissive 5600K LED Troffer Diffusers + 6800K Skylight Sky Plenum + 3000K Warm Range Sconces (gated to Beats 1 & 7!)
    bm_emissive = bmesh.new()
    # Slot 0: 3 recessed 5600K LED troffers (`troffer_led`)
    for tx, ty in troffer_positions:
        _add_box(bm_emissive, (tx, ty, z_ceil - 0.002), (troffer_w - 0.03, troffer_d - 0.03, 0.014), mat_index=0)
    # Slot 1: Cool 6800K daylight sky plenum above skylight glazing (zero black void!)
    _add_box(bm_emissive, (sky_cx, sky_cy, z_ceil + 0.32), (sky_w - 0.02, sky_d - 0.02, 0.024), mat_index=1)
    # Slot 2 + Slot 3 (dark housing): Warm 3000K Practical Range Wall Sconces along `+Y = 2.52` & `X = +3.92`
    sconce_back_xs = (-2.10, 0.00, 2.05)
    for sx in sconce_back_xs:
        _add_box(bm_emissive, (sx, y_max - 0.16, 2.48), (0.34, 0.09, 0.11), mat_index=3, bevel_width=0.004)
        _add_box(bm_emissive, (sx, y_max - 0.21, 2.48), (0.28, 0.026, 0.068), mat_index=2, bevel_width=0.002)
    # Right wall warm sconce (`X = +3.92, Y = 0.72, Z = 2.48`)
    _add_box(bm_emissive, (x_max - 0.16, 0.72, 2.48), (0.09, 0.34, 0.11), mat_index=3, bevel_width=0.004)
    _add_box(bm_emissive, (x_max - 0.21, 0.72, 2.48), (0.026, 0.28, 0.068), mat_index=2, bevel_width=0.002)

    emissive_obj = _finalize_bmesh(
        bm_emissive,
        name="Env_Range_TroffersSkylightAndSconces",
        col=col,
        materials=[m["troffer_led"], m["skylight_daylight"], m["warm_sconce_bulb"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )
    _key_visibility(emissive_obj, visible_windows=("beat1", "beat7"), total_frames=total_frames)
    objs["range_emissives"] = emissive_obj

    # ── 1E. High-Speed Phantom Range Camera Prop on Tripod (`Y = +1.70 m`) ──
    objs["phantom_camera"] = _build_phantom_camera_tripod(
        name="Env_Range_PhantomHighSpeedCamera",
        col=col,
        m=m,
        location=(0.22, 1.70, 0.00),
        yaw_deg=-64.0,  # Local +X lens aimed downrange toward SWAT Operator chest (1.03, 0.0, 1.35)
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
        mil_crate.location = Vector((2.18, 1.62, 0.0))
        mil_crate.rotation_euler = Euler((0.0, 0.0, math.radians(-18.0)), "XYZ")
        cc0_props["old_military_crate"] = mil_crate
    except Exception as exc:  # noqa: BLE001
        print(f"[range_env] Offline fallback for CC0 'old_military_crate': {exc}", flush=True)
        cc0_props["old_military_crate"] = _build_fallback_crate(
            "Env_Range_Fallback_MilitaryCrate",
            col=col,
            mat=m["fallback_crate_olive"],
            trim_mat=m["dark_frame_steel"],
            dims=(0.82, 0.46, 0.40),
            location=(2.18, 1.62, 0.0),
            yaw_deg=-18.0,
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
        plas_crate.location = Vector((-2.15, 1.55, 0.0))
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
            location=(-2.15, 1.55, 0.0),
            yaw_deg=15.0,
            parent=root,
        )

    # ── 1G. Stage 1 Mode C Lighting Rig (Active ONLY Beats 1 & 7 -> ZERO Light Leak) ──
    s1_active = ("beat1", "beat7")

    # 1) 3 Overhead 5600K Troffer Softboxes beneath the recessed LED fixtures
    troffer_energies = (44.0, 42.0, 44.0)
    troffer_lights: list[bpy.types.Object] = []
    for idx, ((tx, ty), energy) in enumerate(zip(troffer_positions, troffer_energies), start=1):
        lt = _make_light(
            name=f"Env_Range_TrofferSoftbox_{idx}",
            light_type="AREA",
            col=col,
            location=(tx, ty, z_ceil - 0.12),
            target=(tx, ty, 0.0),
            color=_kelvin_to_rgb(5600),
            energy=energy,
            parent=root,
            shape="RECTANGLE",
            size=troffer_w,
            size_y=troffer_d,
            spread_deg=88.0,
        )
        _key_stage_light_energy(lt, s1_active, on_energy=energy, total_frames=total_frames)
        troffer_lights.append(lt)
    lights["troffer_softboxes"] = troffer_lights

    # 2) Cool 6800K Daylight Glass Skylight Softbox streaming cleanly into proving range
    skylight_lt = _make_light(
        name="Env_Range_DaylightSkylight_6800K",
        light_type="AREA",
        col=col,
        location=(sky_cx, sky_cy, z_ceil - 0.06),
        target=(0.0, 0.40, 0.80),
        color=_kelvin_to_rgb(6800),
        energy=62.0,
        parent=root,
        shape="RECTANGLE",
        size=sky_w - 0.15,
        size_y=sky_d - 0.12,
        spread_deg=96.0,
    )
    _key_stage_light_energy(skylight_lt, s1_active, on_energy=62.0, total_frames=total_frames)
    lights["skylight_daylight"] = skylight_lt

    # 3) Warm 3000K Practical Range Lamp Rim Wash (Warm-Inside vs Cool-Skylight Mode C Contrast!)
    warm_practical_rim = _make_light(
        name="Env_Range_WarmPracticalRim_3000K",
        light_type="AREA",
        col=col,
        location=(0.05, 2.22, 2.42),
        target=(-0.10, 0.00, 1.35),
        color=_kelvin_to_rgb(3000),
        energy=88.0,
        parent=root,
        shape="RECTANGLE",
        size=2.40,
        size_y=0.40,
        spread_deg=78.0,
    )
    _key_stage_light_energy(warm_practical_rim, s1_active, on_energy=88.0, total_frames=total_frames)
    lights["warm_practical_rim"] = warm_practical_rim

    # 4) Sculpted Warm 3200K Rembrandt Side-Key modeling SWAT Operator face, FAST helmet & MOLLE vest
    op_rembrandt = _make_light(
        name="Env_Range_SWAT_RembrandtKey_3200K",
        light_type="AREA",
        col=col,
        location=(1.82, -1.58, 2.18),
        target=C.OPERATOR_CHEST_WORLD,
        color=_kelvin_to_rgb(3200),
        energy=68.0,
        parent=root,
        shape="RECTANGLE",
        size=0.84,
        size_y=0.72,
        spread_deg=66.0,
    )
    _key_stage_light_energy(op_rembrandt, s1_active, on_energy=68.0, total_frames=total_frames)
    lights["operator_rembrandt_key"] = op_rembrandt

    # 5) Crisp Cool 6500K Edge Rim carving SWAT Operator profile, helmet rail & black MOLLE vest
    op_cool_rim = _make_light(
        name="Env_Range_SWAT_CoolEdgeRim_6500K",
        light_type="AREA",
        col=col,
        location=(0.05, 1.32, 2.24),
        target=(1.10, 0.00, 1.48),
        color=_kelvin_to_rgb(6500),
        energy=84.0,
        parent=root,
        shape="RECTANGLE",
        size=0.44,
        size_y=1.12,
        spread_deg=58.0,
    )
    _key_stage_light_energy(op_cool_rim, s1_active, on_energy=84.0, total_frames=total_frames)
    lights["operator_cool_edge_rim"] = op_cool_rim

    # 6) Crisp Beat-1A & Loop-7B Glock 19 Gen 5 Macro Key (`5400K`) + Hard Anisotropic Slide Rim (`6800K`)
    glock_key = _make_light(
        name="Env_Range_GlockMacroKey_5400K",
        light_type="AREA",
        col=col,
        location=(-0.38, -1.36, 1.78),
        target=(-0.68, 0.00, 1.37),
        color=_kelvin_to_rgb(5400),
        energy=46.0,
        parent=root,
        shape="RECTANGLE",
        size=0.68,
        size_y=0.42,
        spread_deg=54.0,
    )
    _key_stage_light_energy(glock_key, s1_active, on_energy=46.0, total_frames=total_frames)
    lights["glock_macro_key"] = glock_key

    glock_rim = _make_light(
        name="Env_Range_GlockSteelRim_6800K",
        light_type="AREA",
        col=col,
        location=(-0.92, 0.88, 1.88),
        target=(-0.68, 0.00, 1.38),
        color=_kelvin_to_rgb(6800),
        energy=72.0,
        parent=root,
        shape="RECTANGLE",
        size=0.58,
        size_y=0.22,
        spread_deg=48.0,
    )
    _key_stage_light_energy(glock_rim, s1_active, on_energy=72.0, total_frames=total_frames)
    lights["glock_steel_rim"] = glock_rim

    # 7) Dedicated 0.42m Eye Catchlight AREA (`52 W`, `diffuse_factor=0.14`, `specular_factor=1.75`)
    #    aimed cleanly at SWAT Operator's eyes (tracking Beat-1C recoil & Beat-7 steady survivor gaze!)
    eye_cl_pos = (0.36, -1.16, 1.73)
    eye_catch = _make_light(
        name="Env_Range_SWAT_EyeCatchlight",
        light_type="AREA",
        col=col,
        location=eye_cl_pos,
        target=C.OPERATOR_EYES_WORLD,
        color=_kelvin_to_rgb(5600),
        energy=52.0,
        parent=root,
        shape="DISK",
        size=0.42,
        spread_deg=60.0,
        diffuse_factor=0.14,
        specular_factor=1.75,
        visible_camera=False,
    )
    _key_stage_light_energy(eye_catch, s1_active, on_energy=52.0, total_frames=total_frames)
    eye_catch.rotation_mode = "QUATERNION"
    for f in (1, 198, 204, 214, 224, 240, 260, 285, 300, 2521, total_frames):
        if f <= total_frames:
            eye_catch.rotation_quaternion = _aim_quat(eye_cl_pos, C.operator_eyes_world_at(f))
            eye_catch.keyframe_insert("rotation_quaternion", frame=f)
    _set_fcurve_interp(eye_catch, "LINEAR", prefix="rotation_quaternion")
    lights["operator_eye_catchlight"] = eye_catch

    # 8) Fiery Orange Muzzle Flash POINT Light (`260 W` peak at `EV["gun_fire"] = 60`, strictly 0.0 at f=1 & f=2700)
    muzzle_pt = (C.MUZZLE_WORLD[0] + 0.055, C.MUZZLE_WORLD[1], C.MUZZLE_WORLD[2])
    muzzle_flash = _make_light(
        name="Env_Range_MuzzleFlash_Point",
        light_type="POINT",
        col=col,
        location=muzzle_pt,
        color=(1.00, 0.50, 0.16),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.052,
    )
    gf = int(C.EV["gun_fire"])  # 60
    _key_pulsed_light_energy(
        muzzle_flash,
        keyframes=[
            (gf - 2, 0.0, "CONSTANT"),
            (gf - 1, 130.0, "LINEAR"),
            (gf,     260.0, "LINEAR"),
            (gf + 1, 210.0, "LINEAR"),
            (gf + 2, 135.0, "LINEAR"),
            (gf + 3, 62.0, "LINEAR"),
            (gf + 4, 20.0, "LINEAR"),
            (gf + 5, 0.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["muzzle_flash"] = muzzle_flash

    return root, objs, cc0_props, lights


# ============================================================================
# 6. STAGE 2 — MODE A COBALT-TEAL STUDIO CYCLORAMA (`X = 25.0 m`, Beat 2)
# ============================================================================

def _build_stage2_cyclorama(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 2 (`STAGE2_ORIGIN = (25.0, 0.0, 1.35)`, Beat 2 `f=301..720` — Mode A Cobalt-Teal Cyclorama):
      - Smooth seamless curved cyclorama sweep (`cobalt_teal_cyclorama`) behind `Y = +1.8 m`
      - Crisp overhead softbox + warm golden rim light sculpting the 7 floating exploded armor layers
        + subtle blue edge kicker + controlled front fill so every layer's texture pops!
    """
    sx, sy, sz = C.STAGE2_ORIGIN
    root = _make_empty("Stage2_CobaltTealBench_Root", col, location=(sx, sy, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # Seamless curved cobalt-teal studio cyclorama sweep behind Y = +1.80 m (100% clear of cam Y = -1.58..-1.92)
    objs["cobalt_teal_sweep"] = _build_curved_cyclorama(
        name="Env_Stage2_CobaltTealCyclorama",
        col=col,
        mat=m["cobalt_teal_cyclorama"],
        parent=root,
        width_x=8.40,
        floor_z=0.65,
        y_front=-2.35,
        y_back=1.80,
        wall_top_z=3.85,
        cove_radius=0.68,
        cove_segs=26,
        side_wing_curve=0.62,
    )

    s2_active = ("beat2",)

    # 1) Crisp Overhead Softbox (`5600K`, 84 W) sculpting all 7 floating armor layers cleanly along +X
    overhead_box = _make_light(
        name="Env_Stage2_OverheadSoftbox_5600K",
        light_type="AREA",
        col=col,
        location=(0.00, -0.18, 2.70),
        target=(0.00, 0.00, sz),
        color=_kelvin_to_rgb(5600),
        energy=84.0,
        parent=root,
        shape="RECTANGLE",
        size=1.65,
        size_y=0.72,
        spread_deg=76.0,
    )
    _key_stage_light_energy(overhead_box, s2_active, on_energy=84.0, total_frames=total_frames)
    lights["overhead_softbox"] = overhead_box

    # 2) Warm Golden Rim Light (`3400K`, 92 W) sculpting Cordura weave, golden Kevlar, SiC ceramic & EVA edges
    warm_gold_rim = _make_light(
        name="Env_Stage2_WarmGoldenRim_3400K",
        light_type="AREA",
        col=col,
        location=(1.02, 0.86, 1.98),
        target=(0.00, 0.00, sz),
        color=_kelvin_to_rgb(3400),
        energy=92.0,
        parent=root,
        shape="RECTANGLE",
        size=1.35,
        size_y=0.60,
        spread_deg=66.0,
    )
    _key_stage_light_energy(warm_gold_rim, s2_active, on_energy=92.0, total_frames=total_frames)
    lights["warm_golden_rim"] = warm_gold_rim

    # 3) Subtle Cool Blue Edge Kicker (`7800K`, 64 W) on `-X` side separating every exploded plate silhouette
    blue_kicker = _make_light(
        name="Env_Stage2_BlueEdgeKicker_7800K",
        light_type="AREA",
        col=col,
        location=(-1.08, 0.68, 1.74),
        target=(0.00, 0.00, sz),
        color=_kelvin_to_rgb(7800),
        energy=64.0,
        parent=root,
        shape="RECTANGLE",
        size=0.98,
        size_y=0.58,
        spread_deg=64.0,
    )
    _key_stage_light_energy(blue_kicker, s2_active, on_energy=64.0, total_frames=total_frames)
    lights["blue_edge_kicker"] = blue_kicker

    # 4) Controlled Front-3/4 Fill (`5200K`, 34 W) keeping front layer textures legible without flattening contrast
    front_fill = _make_light(
        name="Env_Stage2_FrontTextureFill_5200K",
        light_type="AREA",
        col=col,
        location=(-0.58, -1.68, 1.66),
        target=(0.00, 0.00, sz),
        color=_kelvin_to_rgb(5200),
        energy=34.0,
        parent=root,
        shape="RECTANGLE",
        size=1.30,
        size_y=0.72,
        spread_deg=86.0,
    )
    _key_stage_light_energy(front_fill, s2_active, on_energy=34.0, total_frames=total_frames)
    lights["front_fill"] = front_fill

    # 5) Even Cyclorama Sweep Wash (`5600K`, 38 W) maintaining rich saturated cobalt-teal gradient
    cyc_wash = _make_light(
        name="Env_Stage2_CycloramaWash_5600K",
        light_type="AREA",
        col=col,
        location=(0.00, 0.60, 2.55),
        target=(0.00, 1.80, 1.45),
        color=_kelvin_to_rgb(5600),
        energy=38.0,
        parent=root,
        shape="RECTANGLE",
        size=2.20,
        size_y=0.85,
        spread_deg=110.0,
    )
    _key_stage_light_energy(cyc_wash, s2_active, on_energy=38.0, total_frames=total_frames)
    lights["cyclorama_wash"] = cyc_wash

    return root, objs, lights


# ============================================================================
# 7. STAGE 3 — MODE D DARK SATIN MACRO STAGE (`X = 50.0 m`, Beats 3 & 4)
# ============================================================================

def _build_stage3_macro(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 3 (`STAGE3_ORIGIN = (50.0, 0.0, 1.35)`, Beats 3 `f=721..1230` & 4 `f=1231..1680` — Mode D Satin Macro):
      - Reflective satin macro stage floor (`satin_macro_stage` top plane strictly at `Z = 1.12 m`)
      - Dark charcoal curved backdrop at `Y = +1.40 m` (100% clear of Beat 3/4 cameras at `Y = -0.66..-1.04 m`)
      - High-contrast dual warm-amber & cool-cyan rim softboxes + overhead sculpting strip + satin graze
        making the 240+ golden 3D Kevlar fibers, glowing stress-wave pulse, copper mushrooming slug,
        and warm-tan NIJ Roma Plastilina #1 clay dent (`34 mm < 44 mm`) look cinema-grade!
    """
    sx, sy, sz = C.STAGE3_ORIGIN
    root = _make_empty("Stage3_SatinMacro_Root", col, location=(sx, sy, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # ── 3A. Reflective Satin Macro Stage Floor Deck (top reflective surface strictly at Z = 1.12 m) ──
    bm_deck = bmesh.new()
    _add_box(bm_deck, (0.0, -0.05, 1.09), (7.60, 3.90, 0.06), mat_index=0, bevel_width=0.008, bevel_segments=3)
    # Sleek beveled dark anodized front trim & recessed calibration rail behind hero
    _add_box(bm_deck, (0.0, -1.98, 1.09), (7.64, 0.05, 0.066), mat_index=1, bevel_width=0.004)
    _add_box(bm_deck, (0.0, 0.62, 1.122), (4.80, 0.022, 0.006), mat_index=1, bevel_width=0.001)
    objs["satin_deck"] = _finalize_bmesh(
        bm_deck,
        name="Env_Stage3_SatinMacroDeck",
        col=col,
        materials=[m["satin_macro_stage"], m["dark_frame_steel"]],
        smooth=False,
        parent=root,
    )

    # ── 3B. Dark Charcoal Curved Backdrop at `Y = +1.40 m` ──
    objs["dark_backdrop"] = _build_curved_cyclorama(
        name="Env_Stage3_DarkCharcoalBackdrop",
        col=col,
        mat=m["satin_dark_backdrop"],
        parent=root,
        width_x=7.60,
        floor_z=1.11,
        y_front=0.92,
        y_back=1.40,
        wall_top_z=3.48,
        cove_radius=0.32,
        cove_segs=18,
        side_wing_curve=0.52,
    )

    # ── 3C. Stage 3 High-Contrast Dual-Rim Macro Lighting Rig (Active ONLY Beats 3 & 4) ──
    # 1) Warm-Amber Rim Softbox (`3100K`) carving golden 3D Kevlar weave, copper mushrooming slug & warm tan clay
    warm_amber_rim = _make_light(
        name="Env_Stage3_WarmAmberRim_3100K",
        light_type="AREA",
        col=col,
        location=(-0.58, 0.62, 1.78),
        target=(0.02, 0.00, sz),
        color=_kelvin_to_rgb(3100),
        energy=112.0,
        parent=root,
        shape="RECTANGLE",
        size=0.74,
        size_y=0.34,
        spread_deg=54.0,
    )
    _key_stage_light_energy(
        warm_amber_rim,
        {"beat3": 112.0, "beat4": 96.0},
        total_frames=total_frames,
    )
    lights["warm_amber_rim"] = warm_amber_rim

    # 2) Cool-Cyan Rim Softbox (`7800K`) separating transverse Kevlar cone, trauma foam, 3D mesh & clay rim
    cool_cyan_rim = _make_light(
        name="Env_Stage3_CoolCyanRim_7800K",
        light_type="AREA",
        col=col,
        location=(0.64, 0.66, 1.80),
        target=(0.04, 0.00, sz),
        color=_kelvin_to_rgb(7800),
        energy=102.0,
        parent=root,
        shape="RECTANGLE",
        size=0.76,
        size_y=0.36,
        spread_deg=56.0,
    )
    _key_stage_light_energy(
        cool_cyan_rim,
        {"beat3": 102.0, "beat4": 92.0},
        total_frames=total_frames,
    )
    lights["cool_cyan_rim"] = cool_cyan_rim

    # 3) Overhead Sculpting Strip (`5200K`) — slightly lifted in Beat 4 so 34mm clay dent & 44mm caliper shine
    top_strip = _make_light(
        name="Env_Stage3_OverheadMacroStrip_5200K",
        light_type="AREA",
        col=col,
        location=(0.04, -0.22, 2.28),
        target=(0.04, 0.00, sz),
        color=_kelvin_to_rgb(5200),
        energy=56.0,
        parent=root,
        shape="RECTANGLE",
        size=0.86,
        size_y=0.22,
        spread_deg=56.0,
    )
    _key_stage_light_energy(
        top_strip,
        {"beat3": 56.0, "beat4": 74.0},
        total_frames=total_frames,
    )
    lights["overhead_macro_strip"] = top_strip

    # 4) Controlled Front-Left Macro Fill (`4300K`) revealing copper ogive & deep NIJ clay cavity shading
    front_macro_fill = _make_light(
        name="Env_Stage3_FrontMacroFill_4300K",
        light_type="AREA",
        col=col,
        location=(-0.50, -1.24, 1.54),
        target=(0.05, 0.00, sz),
        color=_kelvin_to_rgb(4300),
        energy=28.0,
        parent=root,
        shape="RECTANGLE",
        size=0.78,
        size_y=0.44,
        spread_deg=72.0,
    )
    _key_stage_light_energy(
        front_macro_fill,
        {"beat3": 28.0, "beat4": 40.0},
        total_frames=total_frames,
    )
    lights["front_macro_fill"] = front_macro_fill

    # 5) Low Grazing Satin-Floor Sheen Accent (`3800K`) activating reflections on the Z = 1.12 m satin deck
    deck_graze = _make_light(
        name="Env_Stage3_SatinFloorSheen_3800K",
        light_type="AREA",
        col=col,
        location=(-1.05, -0.68, 1.26),
        target=(0.04, 0.14, 1.12),
        color=_kelvin_to_rgb(3800),
        energy=24.0,
        parent=root,
        shape="RECTANGLE",
        size=0.84,
        size_y=0.24,
        spread_deg=68.0,
    )
    _key_stage_light_energy(
        deck_graze,
        {"beat3": 24.0, "beat4": 22.0},
        total_frames=total_frames,
    )
    lights["satin_floor_sheen"] = deck_graze

    # 6) Subtle Warm-Gold Stress-Wave Impact Core POINT Pulse (`EV["stress_wave_launch"]=786..1170` Beat 3 only)
    wave_pulse = _make_light(
        name="Env_Stage3_StressWaveCorePulse",
        light_type="POINT",
        col=col,
        location=(-0.035, -0.065, sz),
        color=(1.00, 0.72, 0.22),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.045,
    )
    sw_start = int(C.EV["stress_wave_launch"])  # 786
    sw_peak = int(C.EV["stress_wave_peak"])     # 1050
    _key_pulsed_light_energy(
        wave_pulse,
        keyframes=[
            (sw_start - 4, 0.0, "CONSTANT"),
            (sw_start + 8, 28.0, "LINEAR"),
            (sw_peak,      34.0, "LINEAR"),
            (1190,         18.0, "LINEAR"),
            (1230,         8.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["stress_wave_core_pulse"] = wave_pulse

    return root, objs, lights


# ============================================================================
# 8. STAGE 4 — HIGH-CONTRAST BALLISTIC LAB CHAMBER (`X = 75.0 m`, Beats 5 & 6)
# ============================================================================

def _build_stage4_chamber(
    col: bpy.types.Collection,
    m: dict[str, bpy.types.Material],
    total_frames: int,
) -> tuple[bpy.types.Object, dict[str, Any], dict[str, Any]]:
    """
    Stage 4 (`X = 75.0 m`, Beats 5A `1681..1875`, 5B `1876..2070`, Beat 6 `2071..2520`):
      - Covers all 3 sub-benches:
          * 4A (`Y = 0.00`, `beat5a`): 5.56mm M855 green-tip slices soft Kevlar
          * 4B (`Y = +0.90`, `beat5b`): Raw AR500 steel fiery upward spall past witness mannequin neck
          * 4C (`Y = -0.95`, `beat6`): CLIMAX Level IV SiC ceramic dwell + 36-shard Voronoi shatter + UHMWPE
      - Dark ballistic baffle walls behind `+Y` (`+2.35 m`) & `+X` (`+3.20 m`) plus visibility-gated
        per-sub-bench dark baffle screens (zero cross-bench photobombing, 100% camera clearance!).
      - Dedicated `CONSTANT`-keyed spotlight/area pools switching cleanly across 5A, 5B, and 6.
    """
    sx = C.STAGE4_SOFT_ORIGIN[0]  # 75.00 m
    sz = C.STAGE4_SOFT_ORIGIN[2]  # 1.35 m
    y_4a = C.STAGE4_SOFT_ORIGIN[1]     #  0.00 m
    y_4b = C.STAGE4_STEEL_ORIGIN[1]    # +0.90 m
    y_4c = C.STAGE4_CERAMIC_ORIGIN[1]  # -0.95 m

    root = _make_empty("Stage4_BallisticChamber_Root", col, location=(sx, 0.0, 0.0))
    objs: dict[str, Any] = {}
    lights: dict[str, Any] = {}

    # ── 4A. Main Dark Ballistic Chamber Shell (`+Y = +2.35 m`, `+X = +3.20 m`, `-Y` 100% OPEN) ──
    bm_bay = bmesh.new()
    x_min, x_max = -3.60, 3.20
    y_min, y_max = -3.30, 2.35
    z_floor, z_ceil = 0.72, 3.36
    bay_w = x_max - x_min
    bay_d = y_max - y_min
    bay_h = z_ceil - z_floor
    cx = 0.5 * (x_min + x_max)
    cy = 0.5 * (y_min + y_max)
    cz = 0.5 * (z_floor + z_ceil)

    # Dark armored floor deck, back wall (`+Y`), right wall (`+X`), left wall (`-X`), overhead gantry slab
    _add_box(bm_bay, (cx, cy, z_floor - 0.06), (bay_w, bay_d, 0.12), mat_index=0)
    _add_box(bm_bay, (cx, y_max + 0.09, cz), (bay_w + 0.36, 0.18, bay_h), mat_index=0)
    _add_box(bm_bay, (x_max + 0.09, cy, cz), (0.18, bay_d + 0.24, bay_h), mat_index=0)
    _add_box(bm_bay, (x_min - 0.09, cy, cz), (0.18, bay_d + 0.24, bay_h), mat_index=0)
    _add_box(bm_bay, (cx, cy, z_ceil + 0.08), (bay_w + 0.36, bay_d + 0.24, 0.16), mat_index=0)

    # Dark ballistic acoustic/steel baffles along `+Y = +2.35 m` & `+X = +3.20 m` (mat_index=2) + steel ribs (mat_index=1)
    for rx in (-3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0):
        _add_box(bm_bay, (rx, y_max - 0.04, cz), (0.075, 0.08, bay_h), mat_index=1, bevel_width=0.004)
        _add_box(bm_bay, (rx, cy, z_ceil - 0.05), (0.085, bay_d - 0.20, 0.09), mat_index=1, bevel_width=0.004)
    # Ribbed dark acoustic baffles between ribs on `+Y` back wall
    for i in range(44):
        bx = -3.30 + (i + 0.5) * (6.20 / 44.0)
        dy_b = 0.062 if (i % 2 == 0) else 0.042
        _add_box(bm_bay, (bx, y_max - 0.03 - 0.5 * dy_b, cz), (0.082, dy_b, bay_h - 0.22), mat_index=2, bevel_width=0.003)
    # Ribbed dark baffles along `+X = +3.20 m` right wall
    for i in range(32):
        by = -2.60 + (i + 0.5) * (4.70 / 32.0)
        dx_b = 0.062 if (i % 2 == 0) else 0.042
        _add_box(bm_bay, (x_max - 0.03 - 0.5 * dx_b, by, cz), (dx_b, 0.085, bay_h - 0.22), mat_index=2, bevel_width=0.003)

    objs["chamber_shell"] = _finalize_bmesh(
        bm_bay,
        name="Env_Stage4_BallisticChamberShell",
        col=col,
        materials=[m["chamber_baffle_wall"], m["dark_frame_steel"], m["acoustic_baffle"]],
        smooth=False,
        parent=root,
    )

    # ── 4B. Visibility-Gated Per-Sub-Bench Dark Baffle Screens (Zero Cross-Bench Photobombing!) ──
    # Screen for 4A (at local Y = +0.56 m, strictly between 4A Y=0.0 and 4B Y=+0.90; visible ONLY in beat5a)
    bm_s4a = bmesh.new()
    _add_box(bm_s4a, (0.0, 0.58, cz), (6.40, 0.04, bay_h), mat_index=0)
    for i in range(36):
        bx = -2.80 + (i + 0.5) * (5.60 / 36.0)
        dy_b = 0.045 if (i % 2 == 0) else 0.028
        _add_box(bm_s4a, (bx, 0.56 - 0.5 * dy_b, cz), (0.09, dy_b, bay_h - 0.20), mat_index=1, bevel_width=0.003)
    screen_4a = _finalize_bmesh(
        bm_s4a,
        name="Env_Stage4A_IsolationBaffle",
        col=col,
        materials=[m["chamber_baffle_wall"], m["acoustic_baffle"]],
        smooth=False,
        parent=root,
    )
    _key_visibility(screen_4a, visible_windows=("beat5a",), total_frames=total_frames)
    objs["baffle_4a"] = screen_4a

    # Screen for 4C Climax (at local Y = -0.18 m, 0.77 m behind 4C Y=-0.95; visible ONLY in beat6)
    # Includes subtle recessed cyan metric boreline laser lines at Z = 1.35 m for razor-sharp shatter contrast!
    bm_s4c = bmesh.new()
    _add_box(bm_s4c, (0.0, -0.16, cz), (6.40, 0.04, bay_h), mat_index=0)
    for i in range(36):
        bx = -2.80 + (i + 0.5) * (5.60 / 36.0)
        dy_b = 0.044 if (i % 2 == 0) else 0.028
        _add_box(bm_s4c, (bx, -0.18 - 0.5 * dy_b, cz), (0.088, dy_b, bay_h - 0.20), mat_index=1, bevel_width=0.003)
    # Recessed horizontal cyan boreline calibration strip + vertical 0.25 m vernier ticks (mat_index=2)
    laser_y = -0.228
    _add_box(bm_s4c, (0.0, laser_y, sz), (4.20, 0.004, 0.0055), mat_index=2)
    for lz in (1.05, 1.65):
        _add_box(bm_s4c, (0.0, laser_y, lz), (4.20, 0.004, 0.0032), mat_index=2)
    for idx in range(-8, 9):
        lx = idx * 0.25
        _add_box(bm_s4c, (lx, laser_y, sz), (0.0036 if idx % 2 else 0.0055, 0.004, 0.92), mat_index=2)
    screen_4c = _finalize_bmesh(
        bm_s4c,
        name="Env_Stage4C_ClimaxBaffleAndLaserGrid",
        col=col,
        materials=[m["chamber_baffle_wall"], m["acoustic_baffle"], m["chamber_laser_cyan"]],
        smooth=False,
        parent=root,
    )
    _key_visibility(screen_4c, visible_windows=("beat6",), total_frames=total_frames)
    objs["baffle_4c"] = screen_4c

    # ── 4C. Sub-Bench 4A Lighting Pool (`beat5a: f=1681..1875`, target Y = 0.00) ──
    s4a_active = ("beat5a",)
    l4a_spot = _make_light(
        name="Env_Stage4A_OverheadSpot_5800K",
        light_type="SPOT",
        col=col,
        location=(-0.06, y_4a - 0.24, 2.66),
        target=(0.00, y_4a, sz),
        color=_kelvin_to_rgb(5800),
        energy=132.0,
        parent=root,
        spot_size_deg=36.0,
        spot_blend=0.30,
        shadow_soft_size=0.036,
    )
    _key_stage_light_energy(l4a_spot, s4a_active, on_energy=132.0, total_frames=total_frames)
    lights["4a_overhead_spot"] = l4a_spot

    l4a_rim = _make_light(
        name="Env_Stage4A_CoolEdgeRim_7200K",
        light_type="AREA",
        col=col,
        location=(0.66, y_4a + 0.38, 1.78),
        target=(0.02, y_4a, sz),
        color=_kelvin_to_rgb(7200),
        energy=82.0,
        parent=root,
        shape="RECTANGLE",
        size=0.68,
        size_y=0.46,
        spread_deg=60.0,
    )
    _key_stage_light_energy(l4a_rim, s4a_active, on_energy=82.0, total_frames=total_frames)
    lights["4a_cool_rim"] = l4a_rim

    l4a_fill = _make_light(
        name="Env_Stage4A_TrackingFill_5200K",
        light_type="AREA",
        col=col,
        location=(-0.72, y_4a - 0.96, 1.64),
        target=(0.00, y_4a, sz),
        color=_kelvin_to_rgb(5200),
        energy=46.0,
        parent=root,
        shape="RECTANGLE",
        size=0.84,
        size_y=0.44,
        spread_deg=76.0,
    )
    _key_stage_light_energy(l4a_fill, s4a_active, on_energy=46.0, total_frames=total_frames)
    lights["4a_tracking_fill"] = l4a_fill

    # Subtle pierce/tear friction flash at EV["soft_kevlar_pierce"]=1764..EV["soft_kevlar_exit"]=1818
    l4a_pierce = _make_light(
        name="Env_Stage4A_PierceFlash_Point",
        light_type="POINT",
        col=col,
        location=(0.02, y_4a - 0.08, sz + 0.01),
        color=(1.00, 0.58, 0.20),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.048,
    )
    f_pierce = int(C.EV["soft_kevlar_pierce"])  # 1764
    f_exit = int(C.EV["soft_kevlar_exit"])      # 1818
    _key_pulsed_light_energy(
        l4a_pierce,
        keyframes=[
            (f_pierce - 3, 0.0, "CONSTANT"),
            (f_pierce,     72.0, "LINEAR"),
            (f_exit,       44.0, "LINEAR"),
            (f_exit + 24,  0.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["4a_pierce_flash"] = l4a_pierce

    # ── 4D. Sub-Bench 4B Lighting Pool (`beat5b: f=1876..2070`, target Y = +0.90 AR500 Steel & Mannequin) ──
    s4b_active = ("beat5b",)
    l4b_spot = _make_light(
        name="Env_Stage4B_OverheadSpot_5800K",
        light_type="SPOT",
        col=col,
        location=(-0.10, y_4b - 0.28, 2.72),
        target=(0.00, y_4b, 1.44),
        color=_kelvin_to_rgb(5800),
        energy=138.0,
        parent=root,
        spot_size_deg=38.0,
        spot_blend=0.32,
        shadow_soft_size=0.038,
    )
    _key_stage_light_energy(l4b_spot, s4b_active, on_energy=138.0, total_frames=total_frames)
    lights["4b_overhead_spot"] = l4b_spot

    l4b_rim = _make_light(
        name="Env_Stage4B_SteelMannequinRim_7400K",
        light_type="AREA",
        col=col,
        location=(0.72, y_4b + 0.68, 2.02),
        target=(0.00, y_4b, 1.48),
        color=_kelvin_to_rgb(7400),
        energy=80.0,
        parent=root,
        shape="RECTANGLE",
        size=0.72,
        size_y=0.72,
        spread_deg=62.0,
    )
    _key_stage_light_energy(l4b_rim, s4b_active, on_energy=80.0, total_frames=total_frames)
    lights["4b_steel_rim"] = l4b_rim

    l4b_fill = _make_light(
        name="Env_Stage4B_FrontFill_5200K",
        light_type="AREA",
        col=col,
        location=(-0.64, y_4b - 1.25, 1.66),
        target=(0.00, y_4b, 1.44),
        color=_kelvin_to_rgb(5200),
        energy=42.0,
        parent=root,
        shape="RECTANGLE",
        size=0.90,
        size_y=0.58,
        spread_deg=76.0,
    )
    _key_stage_light_energy(l4b_fill, s4b_active, on_energy=42.0, total_frames=total_frames)
    lights["4b_front_fill"] = l4b_fill

    # Fiery AR500 Upward Spall Flash POINT (`EV["steel_spall_hit"]=1944` -> `EV["steel_spall_neck_pass"]=1992`)
    l4b_spall = _make_light(
        name="Env_Stage4B_AR500SpallBurst_Point",
        light_type="POINT",
        col=col,
        location=(-0.05, y_4b - 0.12, sz + 0.08),
        color=(1.00, 0.44, 0.09),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.058,
    )
    f_spall = int(C.EV["steel_spall_hit"])        # 1944
    f_neck = int(C.EV["steel_spall_neck_pass"])   # 1992
    _key_pulsed_light_energy(
        l4b_spall,
        keyframes=[
            (f_spall - 2, 0.0, "CONSTANT"),
            (f_spall,     195.0, "LINEAR"),
            (f_spall + 12, 165.0, "LINEAR"),
            (f_neck,      112.0, "LINEAR"),
            (f_neck + 32, 34.0, "LINEAR"),
            (2060,        10.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["4b_spall_burst"] = l4b_spall

    # ── 4E. Sub-Bench 4C CLIMAX Lighting Pool (`beat6: f=2071..2520`, target Y = -0.95 SiC Ceramic) ──
    s4c_active = ("beat6",)
    l4c_spot = _make_light(
        name="Env_Stage4C_CeramicOverheadSpot_5600K",
        light_type="SPOT",
        col=col,
        location=(-0.08, y_4c - 0.24, 2.66),
        target=(0.00, y_4c, sz),
        color=_kelvin_to_rgb(5600),
        energy=146.0,
        parent=root,
        spot_size_deg=34.0,
        spot_blend=0.28,
        shadow_soft_size=0.032,
    )
    _key_stage_light_energy(l4c_spot, s4c_active, on_energy=146.0, total_frames=total_frames)
    lights["4c_overhead_spot"] = l4c_spot

    l4c_track_fill = _make_light(
        name="Env_Stage4C_RifleTrackingFill_6400K",
        light_type="AREA",
        col=col,
        location=(-0.80, y_4c - 1.12, 1.72),
        target=(-0.10, y_4c, sz),
        color=_kelvin_to_rgb(6400),
        energy=52.0,
        parent=root,
        shape="RECTANGLE",
        size=0.90,
        size_y=0.46,
        spread_deg=78.0,
    )
    _key_stage_light_energy(l4c_track_fill, s4c_active, on_energy=52.0, total_frames=total_frames)
    lights["4c_rifle_tracking_fill"] = l4c_track_fill

    l4c_uhmwpe_rim = _make_light(
        name="Env_Stage4C_UHMWPE_CyanRim_7400K",
        light_type="AREA",
        col=col,
        location=(0.72, y_4c - 0.46, 1.66),
        target=(0.06, y_4c, sz),
        color=_kelvin_to_rgb(7400),
        energy=54.0,
        parent=root,
        shape="RECTANGLE",
        size=0.58,
        size_y=0.66,
        spread_deg=64.0,
    )
    _key_stage_light_energy(l4c_uhmwpe_rim, s4c_active, on_energy=54.0, total_frames=total_frames)
    lights["4c_uhmwpe_cyan_rim"] = l4c_uhmwpe_rim

    # Two-Phase Climax Amber Backlight AREA (`ceramic_dwell_start=2148` -> `ceramic_shatter_hit=2178` -> `2280`)
    l4c_amber_back = _make_light(
        name="Env_Stage4C_ShatterAmberBacklight",
        light_type="AREA",
        col=col,
        location=(0.32, y_4c + 0.56, 1.38),
        target=(-0.02, y_4c - 0.04, sz),
        color=(1.00, 0.42, 0.08),
        energy=0.0,
        parent=root,
        shape="RECTANGLE",
        size=0.68,
        size_y=0.58,
        spread_deg=76.0,
    )
    f_dwell = int(C.EV["ceramic_dwell_start"])   # 2148
    f_shat = int(C.EV["ceramic_shatter_hit"])    # 2178
    f_catch = int(C.EV["uhmwpe_catch_peak"])     # 2280
    _key_pulsed_light_energy(
        l4c_amber_back,
        keyframes=[
            (2071,        14.0, "CONSTANT"),
            (f_dwell - 2, 14.0, "LINEAR"),
            (f_dwell + 8, 92.0, "LINEAR"),       # Phase 1: SiC Dwell & Tip Erosion sparks glow
            (f_shat - 1,  96.0, "LINEAR"),
            (f_shat,      182.0, "LINEAR"),      # Phase 2: 36-Shard Voronoi Shatter detonation!
            (f_shat + 10, 174.0, "LINEAR"),
            (f_shat + 38, 118.0, "LINEAR"),
            (f_catch,     32.0, "LINEAR"),
            (f_catch + 50, 16.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["4c_shatter_amber_backlight"] = l4c_amber_back

    # Localized Plasma Dwell & Voronoi Shard Spark POINT Burst lighting every glowing shard facet
    l4c_spark = _make_light(
        name="Env_Stage4C_DwellAndShatterSpark_Point",
        light_type="POINT",
        col=col,
        location=(-0.058, y_4c - 0.082, sz + 0.014),
        color=(1.00, 0.45, 0.09),
        energy=0.0,
        parent=root,
        shadow_soft_size=0.052,
    )
    _key_pulsed_light_energy(
        l4c_spark,
        keyframes=[
            (f_dwell - 2, 0.0, "CONSTANT"),
            (f_dwell + 4, 115.0, "LINEAR"),      # Intense SiC dwell tip-erosion plasma
            (f_shat - 1,  122.0, "LINEAR"),
            (f_shat,      205.0, "LINEAR"),      # Peak Voronoi shatter blast
            (f_shat + 10, 168.0, "LINEAR"),
            (f_shat + 34, 88.0, "LINEAR"),
            (f_shat + 66, 26.0, "LINEAR"),
            (f_catch + 10, 0.0, "CONSTANT"),
        ],
        total_frames=total_frames,
    )
    lights["4c_dwell_shatter_spark"] = l4c_spark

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
    Build the complete 4-Stage Multi-Mode Environment (`X = 0, 25, 50, 75 m`),
    32-Bit `.exr` HDRI World IBL (`aircraft_workshop_01`), Poly Haven CC0 Range Props,
    High-Speed Phantom Camera Prop, and Zero-Light-Leak `CONSTANT`-Keyed Lighting Rig
    for `how-bulletproof-jacket-works-explained`.
    """
    mats_dict: dict[str, Any] = mats if mats is not None else {}
    resolved_mats = _ensure_env_materials(mats_dict)

    world, hdri_status = _build_world_hdri(total_frames=total_frames)

    s1_root, s1_objs, s1_cc0, s1_lights = _build_stage1_range(col, resolved_mats, total_frames=total_frames)
    s2_root, s2_objs, s2_lights = _build_stage2_cyclorama(col, resolved_mats, total_frames=total_frames)
    s3_root, s3_objs, s3_lights = _build_stage3_macro(col, resolved_mats, total_frames=total_frames)
    s4_root, s4_objs, s4_lights = _build_stage4_chamber(col, resolved_mats, total_frames=total_frames)

    print(
        f"[range_env] Built 4 zero-leak stages (X=0, 25, 50, 75 m) | HDRI={hdri_status} | "
        f"CC0 Props={list(s1_cc0.keys())}",
        flush=True,
    )

    return {
        "world": world,
        "hdri_status": hdri_status,
        "stages": {
            "stage1_range": s1_root,
            "stage2_cyclorama": s2_root,
            "stage3_macro": s3_root,
            "stage4_chamber": s4_root,
        },
        "objects": {
            "stage1": s1_objs,
            "stage2": s2_objs,
            "stage3": s3_objs,
            "stage4": s4_objs,
        },
        "cc0_props": s1_cc0,
        "lights": {
            "stage1": s1_lights,
            "stage2": s2_lights,
            "stage3": s3_lights,
            "stage4": s4_lights,
        },
    }
