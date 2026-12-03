"""
workbench_env.py — Workbench & EUV Vacuum Chamber Environment TD for
`impossible-ai-chip` ("Why Is This AI Chip Almost Impossible to Copy?",
V17 Hybrid Photoreal 4K `@zackdfilms × @shirusekaii`).

Builds two spatially isolated, light-tight stages (40.0 m separation along +X):
  1. World 32-Bit `.exr` HDRI (`cc0_assets.apply_hdri_world`):
     - `C.ASSET_IDS["hdri_workshop"]` (`"aircraft_workshop_01"`, fallback `"studio_small_09"`)
       at `res="2k", strength=0.55` with warm studio camera background fallback so metallic
       bevels, rainbow silicon die, and Zeiss mirrors catch hyper-real `.exr` reflections.
  2. Stage 1 (`X = 0.0 m` — Signature `@shirusekaii × @zackdfilms` Photoreal Maker Workbench):
     - Solid oak workbench top (`1.80 m × 0.95 m × 0.045 m`, exact `Z_top = C.DESK_TOP_Z = 0.850 m`,
       `3 mm` beveled edges) + sturdy front/rear legs & under-apron (`mats["desk_wood"]`).
     - Self-healing sky-blue `1 cm` gridded cutting mat (`0.96 m × 0.56 m × 0.004 m`, exact
       `Z_top = C.MAT_TOP_Z = 0.854 m`, beveled `1.5 mm` corners) centered at `(0.0, 0.020, ...)`
       using `mats["cutting_mat"]`.
     - Mint workshop rear wall (`Y = 0.480 m`) + perforated maple Pegboard (`1.45 m × 0.68 m`,
       front face at exact `Y = C.PEGBOARD_Y = 0.440 m`, centered at `Z = 1.300 m`) with real
       3D beveled peg holes & chrome-steel peg hooks (`100%` zero camera-to-hero ray obstruction).
     - Real 3D Poly Haven Hand Tools mounted on the Pegboard (`cc0.load_polyhaven_model`):
       `ph_screwdrivers`, `ph_ratchet`, `ph_wrench`, and `ph_pliers` (with sculpted multi-part
       chrome-vanadium tool fallbacks if offline), auto-oriented & scaled to `18–26 cm` lengths
       at `Y ≈ 0.425–0.435 m, Z = 1.12..1.42 m`.
     - Yellow `M2 SCREWS` Organizer Bin at `C.SCREW_BIN_WORLD` (`(-0.175, 0.095, C.MAT_TOP_Z)`):
       open-top chamfered parts bin (`0.085 × 0.060 × 0.034 m`) using `mats["screw_bin_yellow"]`,
       filled with 10 gleaming steel M2 Phillips screws + physical `0.8 mm` extruded front bin
       label `"M2 SCREWS"`.
     - Stage 1 Cinema Lighting (ON `f=1..630` & `f=1051..1800`, OFF `f=631..1050`, `CONSTANT`):
       3800K overhead desk key `AREA` (`140 W`), 6500K window fill `AREA` (`85 W`), and
       5400K specular rim kicker `AREA` (`95 W`).
  3. Stage 2 (`X = 40.0 m` — Light-Tight Ultra-Macro EUV Vacuum Chamber):
     - Double-walled light-tight brushed-gunmetal vacuum chamber (`2.4 m × 2.4 m × 2.0 m`
       centered at `C.STAGE2_ORIGIN = (40.0, 0.0, 1.20)`) blocking 100% of external Stage 1
       HDRI light, with machined ConFlat (CF) vacuum-port flange rings & socket bolts on the
       dark rear bulkhead (`Y = +0.55 m`) for Beat 3 `f/2.2` optical bokeh highlights.
     - Stage 2 Cinema Lighting (ON `f=631..1050`, OFF otherwise, `CONSTANT`):
       6200K overhead grazing `AREA` (`42 W`), 7500K cool rim `AREA` (`36 W`), and dynamic
       `220,000°C` Plasma Flash `POINT` light at `C.DROPLET_IMPACT_WORLD` (`0 W` -> `18 W`
       orange Laser Pulse 1 at `f=745..760` -> `260 W` violet-cyan EUV flash at `f=876..920`
       via `C.plasma_explosion_strength_at(f)`).

Public API:
  build_environment_and_lighting(
      col: bpy.types.Collection,
      mats: dict[str, bpy.types.Material],
      local_roots: dict[str, bpy.types.Object],
  ) -> dict[str, Any]
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any, Iterator

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# Ensure sibling `chip_contract` and repo-root `src/cc0_assets` are importable locally & in Modal `/tmp`
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))
for _ancestor_idx in (3, 2, 1):
    if len(Path(__file__).resolve().parents) > _ancestor_idx:
        _cand = Path(__file__).resolve().parents[_ancestor_idx] / "src"
        if _cand.is_dir() and str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
            break
if Path("/opt/newton_repo/src").is_dir() and "/opt/newton_repo/src" not in sys.path:
    sys.path.insert(0, "/opt/newton_repo/src")

import cc0_assets as cc0  # noqa: E402
import chip_contract as C  # noqa: E402


# ── Timeline Stage Windows & Color Constants ──

_STAGE1_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.BEATS["beat1"][0], C.BEATS["beat2"][1]),   # 1..630
    (C.BEATS["beat4"][0], C.BEATS["beat6"][1]),   # 1051..1800
)
_STAGE2_WINDOWS: tuple[tuple[int, int], ...] = (
    C.BEATS["beat3"],                             # 631..1050
)

_WARM_STUDIO_BG_LINEAR: tuple[float, float, float] = (0.078, 0.072, 0.064)
_MINT_WALL_LINEAR: tuple[float, float, float] = (0.355, 0.495, 0.445)
_PEGBOARD_MAPLE_LINEAR: tuple[float, float, float] = (0.520, 0.375, 0.215)
_GUNMETAL_DARK_LINEAR: tuple[float, float, float] = (0.032, 0.037, 0.045)
_TITANIUM_RING_LINEAR: tuple[float, float, float] = (0.215, 0.235, 0.265)

_DEJAVU_BOLD_PATHS: tuple[str, ...] = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
)


# ── Blender 5.3.0 Slotted-Action & Transform Helpers ──

def iter_action_fcurves(action: Any) -> Iterator[Any]:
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


def _set_action_interpolation(
    id_block: Any,
    interpolation: str = "CONSTANT",
    data_path_prefix: str = "",
) -> None:
    """Set keyframe interpolation safely across Blender 5.3 Slotted Actions."""
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in iter_action_fcurves(ad.action):
        if data_path_prefix and not fc.data_path.startswith(data_path_prefix):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = interpolation


def _set_frame_range_interpolation(
    id_block: Any,
    data_path_prefix: str,
    frame_start: float,
    frame_end: float,
    interpolation: str,
) -> None:
    """Set keyframe interpolation within `[frame_start, frame_end]` safely across Slotted Actions."""
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in iter_action_fcurves(ad.action):
        if data_path_prefix and not fc.data_path.startswith(data_path_prefix):
            continue
        for kp in fc.keyframe_points:
            if frame_start - 0.01 <= kp.co.x <= frame_end + 0.01:
                kp.interpolation = interpolation


def _link_to_collection(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _aim_euler(
    src: tuple[float, float, float] | Vector,
    dst: tuple[float, float, float] | Vector,
) -> Euler:
    d = Vector(dst) - Vector(src)
    if d.length < 1e-6:
        return Euler((0.0, 0.0, 0.0), "XYZ")
    return d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ")


def _create_area_light(
    col: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size: float,
    shape: str = "SQUARE",
    size_y: float | None = None,
    spread_deg: float = 95.0,
    diffuse_factor: float | None = None,
    specular_factor: float | None = None,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = float(energy)
    ld.color = color
    ld.shape = shape
    ld.size = float(size)
    if shape == "RECTANGLE" and size_y is not None:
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


# ── Local-Space Environment Fallback Materials ──

def _get_or_make_desk_wood_material(
    mats: dict[str, bpy.types.Material],
    coord_obj: bpy.types.Object | None = None,
) -> bpy.types.Material:
    if "desk_wood" in mats and mats["desk_wood"] is not None:
        return mats["desk_wood"]

    pbr_id = C.ASSET_IDS.get("desk_wood_pbr", "wood_table_worn_001")
    try:
        maps = cc0.fetch_polyhaven_pbr(pbr_id, res="2k")
        mat = cc0.build_pbr_material(
            "Mat_Env_DeskWood_Oak",
            maps,
            scale=0.85,
            box_projection=True,
            box_blend=0.25,
            normal_strength=0.85,
            roughness_mult=0.95,
            coord_object=coord_obj,
        )
        mats["desk_wood"] = mat
        return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[workbench_env] Desk PBR {pbr_id!r} offline ({exc}); building procedural oak fallback.", flush=True)

    mat = bpy.data.materials.new("Mat_Env_DeskWood_Fallback")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.14
        bsdf.inputs["Coat Roughness"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if coord_obj is not None:
        tc.object = coord_obj
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 8.5, 6.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Distortion"].default_value = 1.35
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.185, 0.098, 0.044, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.365, 0.215, 0.105, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.001
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mats["desk_wood"] = mat
    return mat


def _get_or_make_cutting_mat_material(
    mats: dict[str, bpy.types.Material],
    coord_obj: bpy.types.Object | None = None,
) -> bpy.types.Material:
    if "cutting_mat" in mats and mats["cutting_mat"] is not None:
        return mats["cutting_mat"]

    mat = bpy.data.materials.new("Mat_Env_CuttingMat_SkyBlue")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.56
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.49
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if coord_obj is not None:
        tc.object = coord_obj
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # 1 cm (0.01 m) crisp self-healing cutting mat grid lines in local Object space
    def _grid_axis_line(sock: Any, period: float, half_line_m: float) -> Any:
        m_div = nt.nodes.new("ShaderNodeMath")
        m_div.operation = "DIVIDE"
        m_div.inputs[1].default_value = period
        nt.links.new(sock, m_div.inputs[0])

        m_flr = nt.nodes.new("ShaderNodeMath")
        m_flr.operation = "FLOOR"
        nt.links.new(m_div.outputs["Value"], m_flr.inputs[0])

        m_sub = nt.nodes.new("ShaderNodeMath")
        m_sub.operation = "SUBTRACT"
        nt.links.new(m_div.outputs["Value"], m_sub.inputs[0])
        nt.links.new(m_flr.outputs["Value"], m_sub.inputs[1])

        m_off = nt.nodes.new("ShaderNodeMath")
        m_off.operation = "SUBTRACT"
        m_off.inputs[1].default_value = 0.5
        nt.links.new(m_sub.outputs["Value"], m_off.inputs[0])

        m_abs = nt.nodes.new("ShaderNodeMath")
        m_abs.operation = "ABSOLUTE"
        nt.links.new(m_off.outputs["Value"], m_abs.inputs[0])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.5 - (half_line_m / period)
        mr.inputs["From Max"].default_value = 0.5
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = 1.0
        nt.links.new(m_abs.outputs["Value"], mr.inputs["Value"])
        return mr.outputs["Result"]

    gx_1cm = _grid_axis_line(sep.outputs["X"], 0.010, 0.00022)
    gy_1cm = _grid_axis_line(sep.outputs["Y"], 0.010, 0.00022)
    gx_5cm = _grid_axis_line(sep.outputs["X"], 0.050, 0.00042)
    gy_5cm = _grid_axis_line(sep.outputs["Y"], 0.050, 0.00042)

    m_minor = nt.nodes.new("ShaderNodeMath")
    m_minor.operation = "MAXIMUM"
    nt.links.new(gx_1cm, m_minor.inputs[0])
    nt.links.new(gy_1cm, m_minor.inputs[1])

    m_minor_w = nt.nodes.new("ShaderNodeMath")
    m_minor_w.operation = "MULTIPLY"
    m_minor_w.inputs[1].default_value = 0.42
    nt.links.new(m_minor.outputs["Value"], m_minor_w.inputs[0])

    m_major = nt.nodes.new("ShaderNodeMath")
    m_major.operation = "MAXIMUM"
    nt.links.new(gx_5cm, m_major.inputs[0])
    nt.links.new(gy_5cm, m_major.inputs[1])

    m_grid = nt.nodes.new("ShaderNodeMath")
    m_grid.operation = "MAXIMUM"
    m_grid.use_clamp = True
    nt.links.new(m_minor_w.outputs["Value"], m_grid.inputs[0])
    nt.links.new(m_major.outputs["Value"], m_grid.inputs[1])

    # Blender 5.3 RGBA ShaderNodeMix: inputs[0]=Factor, inputs[6]=A, inputs[7]=B, outputs[2]=Result
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs[6].default_value = (0.048, 0.245, 0.415, 1.0)
    mix_col.inputs[7].default_value = (0.680, 0.845, 0.920, 1.0)
    nt.links.new(m_grid.outputs["Value"], mix_col.inputs[0])
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mats["cutting_mat"] = mat
    return mat


def _get_or_make_screw_bin_yellow_material(mats: dict[str, bpy.types.Material]) -> bpy.types.Material:
    if "screw_bin_yellow" in mats and mats["screw_bin_yellow"] is not None:
        return mats["screw_bin_yellow"]

    # VDI-30 pebbled industrial yellow polypropylene
    mat = bpy.data.materials.new("Mat_Env_ScrewBin_Yellow")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.820, 0.485, 0.022, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.38
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.49
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 550.0
    noise.inputs["Detail"].default_value = 9.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0005
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mats["screw_bin_yellow"] = mat
    return mat


def _make_mint_wall_material(mats: dict[str, bpy.types.Material]) -> bpy.types.Material:
    for k in ("workshop_wall", "mint_wall", "rear_wall"):
        if k in mats and mats[k] is not None:
            return mats[k]

    mat = bpy.data.materials.new("Mat_Env_Stage1_MintWorkshopWall")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*_MINT_WALL_LINEAR, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.84
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.26
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 42.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0012
    bump.inputs["Strength"].default_value = 0.06
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_maple_pegboard_material(mats: dict[str, bpy.types.Material]) -> bpy.types.Material:
    for k in ("pegboard_maple", "pegboard", "maple_wood"):
        if k in mats and mats[k] is not None:
            return mats[k]

    mat = bpy.data.materials.new("Mat_Env_Stage1_MaplePegboard")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.48
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.12
        bsdf.inputs["Coat Roughness"].default_value = 0.28
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.2, 6.0, 9.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Distortion"].default_value = 0.85
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.385, 0.255, 0.135, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*_PEGBOARD_MAPLE_LINEAR, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0008
    bump.inputs["Strength"].default_value = 0.05
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_steel_hardware_material(mats: dict[str, bpy.types.Material]) -> bpy.types.Material:
    for k in ("chrome_steel", "steel_polished", "brushed_steel", "screw_steel"):
        if k in mats and mats[k] is not None:
            return mats[k]

    mat = bpy.data.materials.new("Mat_Env_ChromeVanadiumSteel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.815, 0.835, 0.865, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.96
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.42
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.15
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_tool_grip_material(
    name: str,
    base_rgba: tuple[float, float, float, float],
    roughness: float = 0.44,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.50
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 380.0
    noise.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0004
    bump.inputs["Strength"].default_value = 0.16
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_bin_label_materials() -> tuple[bpy.types.Material, bpy.types.Material]:
    card_mat = bpy.data.materials.new("Mat_Env_ScrewBin_LabelCard")
    card_mat.use_nodes = True
    cnt = card_mat.node_tree
    cnt.nodes.clear()
    cout = cnt.nodes.new("ShaderNodeOutputMaterial")
    cbsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
    cbsdf.inputs["Base Color"].default_value = (0.018, 0.020, 0.024, 1.0)
    cbsdf.inputs["Roughness"].default_value = 0.52
    cnt.links.new(cbsdf.outputs["BSDF"], cout.inputs["Surface"])

    txt_mat = bpy.data.materials.new("Mat_Env_ScrewBin_LabelText")
    txt_mat.use_nodes = True
    tnt = txt_mat.node_tree
    tnt.nodes.clear()
    tout = tnt.nodes.new("ShaderNodeOutputMaterial")
    tbsdf = tnt.nodes.new("ShaderNodeBsdfPrincipled")
    tbsdf.inputs["Base Color"].default_value = (0.94, 0.95, 0.96, 1.0)
    tbsdf.inputs["Roughness"].default_value = 0.30
    tnt.links.new(tbsdf.outputs["BSDF"], tout.inputs["Surface"])
    return card_mat, txt_mat


def _make_stage2_vacuum_materials(
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Return `(chamber_gunmetal_mat, flange_titanium_mat, viewport_glass_dark_mat)`."""
    chamber_mat = None
    for k in ("vacuum_chamber", "gunmetal_brushed"):
        if k in mats and mats[k] is not None:
            chamber_mat = mats[k]
            break

    if chamber_mat is None:
        chamber_mat = bpy.data.materials.new("Mat_Stage2_BrushedGunmetalChamber")
        chamber_mat.use_nodes = True
        nt = chamber_mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*_GUNMETAL_DARK_LINEAR, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        bsdf.inputs["Roughness"].default_value = 0.32
        if "Anisotropic" in bsdf.inputs:
            bsdf.inputs["Anisotropic"].default_value = 0.48
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (24.0, 24.0, 140.0)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 14.0
        noise.inputs["Detail"].default_value = 8.0
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.0006
        bump.inputs["Strength"].default_value = 0.08
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    flange_mat = bpy.data.materials.new("Mat_Stage2_MachinedVacuumFlange")
    flange_mat.use_nodes = True
    fnt = flange_mat.node_tree
    fnt.nodes.clear()
    fout = fnt.nodes.new("ShaderNodeOutputMaterial")
    fbsdf = fnt.nodes.new("ShaderNodeBsdfPrincipled")
    fbsdf.inputs["Base Color"].default_value = (*_TITANIUM_RING_LINEAR, 1.0)
    fbsdf.inputs["Metallic"].default_value = 0.95
    fbsdf.inputs["Roughness"].default_value = 0.17
    if "Anisotropic" in fbsdf.inputs:
        fbsdf.inputs["Anisotropic"].default_value = 0.55
    if "Coat Weight" in fbsdf.inputs:
        fbsdf.inputs["Coat Weight"].default_value = 0.18
        fbsdf.inputs["Coat Roughness"].default_value = 0.07
    fnt.links.new(fbsdf.outputs["BSDF"], fout.inputs["Surface"])

    port_dark_mat = bpy.data.materials.new("Mat_Stage2_DarkSapphireViewport")
    port_dark_mat.use_nodes = True
    pnt = port_dark_mat.node_tree
    pnt.nodes.clear()
    pout = pnt.nodes.new("ShaderNodeOutputMaterial")
    pbsdf = pnt.nodes.new("ShaderNodeBsdfPrincipled")
    pbsdf.inputs["Base Color"].default_value = (0.006, 0.010, 0.022, 1.0)
    pbsdf.inputs["Metallic"].default_value = 0.15
    pbsdf.inputs["Roughness"].default_value = 0.06
    if "Coat Weight" in pbsdf.inputs:
        pbsdf.inputs["Coat Weight"].default_value = 0.90
        pbsdf.inputs["Coat Roughness"].default_value = 0.03
    pnt.links.new(pbsdf.outputs["BSDF"], pout.inputs["Surface"])

    return chamber_mat, flange_mat, port_dark_mat


# ── 1. World 32-Bit `.exr` HDRI (`cc0_assets.apply_hdri_world`) ──

def _build_world_hdri() -> bpy.types.World:
    """
    Load `C.ASSET_IDS["hdri_workshop"]` (`"aircraft_workshop_01"`, fallback `"studio_small_09"`)
    at `res="2k", strength=0.55` with warm studio camera background fallback so metallic bevels,
    silicon die, and Zeiss mirrors catch hyper-real `.exr` reflections.
    """
    primary_id = C.ASSET_IDS.get("hdri_workshop", "aircraft_workshop_01")
    fallback_id = C.ASSET_IDS.get("hdri_studio", "studio_small_09")

    for asset_id in (primary_id, fallback_id):
        try:
            world = cc0.apply_hdri_world(
                asset_id=asset_id,
                res="2k",
                strength=0.55,
                rot_z_deg=32.0,
                camera_bg_linear=_WARM_STUDIO_BG_LINEAR,
                camera_bg_strength=1.0,
            )
            print(
                f"[workbench_env] Loaded 32-bit EXR HDRI world: {asset_id} (2k, strength=0.55)",
                flush=True,
            )
            return world
        except Exception as exc:  # noqa: BLE001
            print(f"[workbench_env] HDRI {asset_id!r} unavailable ({exc}); trying fallback...", flush=True)

    # Offline procedural warm sunlit workshop IBL + warm camera background fallback
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("StudioWorkshopFallbackWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    n_lp = nt.nodes.new("ShaderNodeLightPath")

    n_sky = nt.nodes.new("ShaderNodeTexSky")
    n_sky.sky_type = "NISHITA"
    if hasattr(n_sky, "sun_elevation"):
        n_sky.sun_elevation = math.radians(28.0)
    if hasattr(n_sky, "sun_rotation"):
        n_sky.sun_rotation = math.radians(38.0)

    n_bg_ibl = nt.nodes.new("ShaderNodeBackground")
    n_bg_ibl.inputs["Strength"].default_value = 0.55
    nt.links.new(n_sky.outputs["Color"], n_bg_ibl.inputs["Color"])

    n_bg_cam = nt.nodes.new("ShaderNodeBackground")
    n_bg_cam.inputs["Color"].default_value = (*_WARM_STUDIO_BG_LINEAR, 1.0)
    n_bg_cam.inputs["Strength"].default_value = 1.0

    n_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(n_lp.outputs["Is Camera Ray"], n_mix.inputs["Fac"])
    nt.links.new(n_bg_ibl.outputs["Background"], n_mix.inputs[1])
    nt.links.new(n_bg_cam.outputs["Background"], n_mix.inputs[2])
    nt.links.new(n_mix.outputs["Shader"], n_out.inputs["Surface"])

    print("[workbench_env] Applied offline procedural workshop world fallback.", flush=True)
    return world


# ── 2. Stage 1 — Photoreal Maker Workbench, Cutting Mat, Pegboard & M2 Bin (`X = 0.0 m`) ──

def _append_box_to_bmesh(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    dims: tuple[float, float, float],
    bevel_offset: float = 0.0,
    bevel_segs: int = 2,
    mat_idx: int = 0,
) -> list[bmesh.types.BMVert]:
    """Create an axis-aligned box inside `bm`, optionally bevel its edges, and tag `material_index`."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    sx, sy, sz = dims
    cx, cy, cz = center
    vert_set = set(verts)
    faces = [f for f in bm.faces if all(v in vert_set for v in f.verts)]
    edges = [e for e in bm.edges if all(v in vert_set for v in e.verts)]

    for v in verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz

    for f in faces:
        f.material_index = mat_idx
        f.smooth = bevel_offset > 0.0

    if bevel_offset > 0.0 and edges:
        bev = bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=bevel_offset,
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
        for f in bev.get("faces", ()):
            f.material_index = mat_idx
            f.smooth = True
    return verts


def _build_oak_workbench(
    col: bpy.types.Collection,
    desk_mat: bpy.types.Material,
) -> bpy.types.Object:
    """
    Solid oak workbench top (`1.80 m × 0.95 m × 0.045 m`, exact top surface `Z = C.DESK_TOP_Z = 0.850 m`,
    `3 mm` beveled edges) + sturdy front/rear legs & apron frame.
    """
    bm = bmesh.new()

    top_thick = 0.045
    # Local origin placed at `(0.0, 0.020, C.DESK_TOP_Z - top_thick * 0.5)` so top surface is exact Z = 0.850 m!
    origin = Vector((0.0, 0.020, C.DESK_TOP_Z - top_thick * 0.5))

    # Main 1.80 x 0.95 x 0.045 m butcher-block oak tabletop: exact local Z in [-0.0225, +0.0225] -> world Z_top = 0.850 m
    _append_box_to_bmesh(
        bm,
        center=(0.0, 0.0, 0.0),
        dims=(1.800, 0.950, top_thick),
        bevel_offset=0.003,
        bevel_segs=3,
    )

    # Four sturdy 78 mm x 78 mm solid oak legs reaching down to workshop floor (Z = 0.0 m)
    leg_h = C.DESK_TOP_Z - top_thick
    leg_cz_local = -top_thick * 0.5 - leg_h * 0.5
    for lx in (-0.805, 0.805):
        for ly in (-0.385, 0.385):
            _append_box_to_bmesh(
                bm,
                center=(lx, ly, leg_cz_local),
                dims=(0.078, 0.078, leg_h),
                bevel_offset=0.0025,
                bevel_segs=2,
            )

    # Front, rear & side under-desk structural oak apron rails + lower stretcher bars
    apron_h = 0.068
    apron_cz = -top_thick * 0.5 - apron_h * 0.5
    for ay in (-0.385, 0.385):
        _append_box_to_bmesh(
            bm,
            center=(0.0, ay, apron_cz),
            dims=(1.532, 0.034, apron_h),
            bevel_offset=0.002,
            bevel_segs=2,
        )
    for ax in (-0.805, 0.805):
        _append_box_to_bmesh(
            bm,
            center=(ax, 0.0, apron_cz),
            dims=(0.034, 0.692, apron_h),
            bevel_offset=0.002,
            bevel_segs=2,
        )

    mesh = bpy.data.meshes.new("Stage1_OakWorkbench_Mesh")
    mesh.materials.append(desk_mat)
    bm.to_mesh(mesh)
    bm.free()

    desk_obj = bpy.data.objects.new("Stage1_OakWorkbench", mesh)
    desk_obj.location = origin
    _link_to_collection(desk_obj, col)
    return desk_obj


def _build_cutting_mat(
    col: bpy.types.Collection,
    mat_cutting: bpy.types.Material,
) -> bpy.types.Object:
    """
    Self-healing sky-blue gridded cutting mat (`0.96 m × 0.56 m × 0.004 m`, exact top surface
    `Z = C.MAT_TOP_Z = 0.854 m`, rounded corners + `1.5 mm` beveled edges) centered at `(0.0, 0.020, ...)`.
    """
    w = 0.960
    d = 0.560
    thick = 0.004
    hw = w * 0.5
    hd = d * 0.5
    ht = thick * 0.5
    corner_r = 0.010
    corner_segs = 5

    bm = bmesh.new()

    # Rounded-corner 2D profile in XY so corners have smooth radiused fillets + 1.5mm top/bottom edge bevel
    pts_xy: list[tuple[float, float]] = []
    corners = (
        (hw - corner_r, hd - corner_r, 0.0),
        (-hw + corner_r, hd - corner_r, math.pi * 0.5),
        (-hw + corner_r, -hd + corner_r, math.pi),
        (hw - corner_r, -hd + corner_r, math.pi * 1.5),
    )
    for cx, cy, a0 in corners:
        for s in range(corner_segs + 1):
            ang = a0 + (math.pi * 0.5) * (s / float(corner_segs))
            pts_xy.append((cx + corner_r * math.cos(ang), cy + corner_r * math.sin(ang)))

    # Subtle 1.5mm edge chamfer while preserving exact flat top plane at z = +ht (world Z = C.MAT_TOP_Z = 0.854 m)
    bev = 0.0015
    ring_bot = [bm.verts.new((px * ((hw - bev) / hw), py * ((hd - bev) / hd), -ht)) for px, py in pts_xy]
    ring_mid_lo = [bm.verts.new((px, py, -ht + 0.0008)) for px, py in pts_xy]
    ring_mid_hi = [bm.verts.new((px, py, ht - 0.0012)) for px, py in pts_xy]
    ring_top = [
        bm.verts.new((px * ((hw - bev) / hw), py * ((hd - bev) / hd), ht))
        for px, py in pts_xy
    ]

    n_pts = len(pts_xy)
    for rings_pair in ((ring_bot, ring_mid_lo), (ring_mid_lo, ring_mid_hi), (ring_mid_hi, ring_top)):
        r0, r1 = rings_pair
        for i in range(n_pts):
            j = (i + 1) % n_pts
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.smooth = True

    f_top = bm.faces.new(ring_top)
    f_top.smooth = False
    f_bot = bm.faces.new(list(reversed(ring_bot)))
    f_bot.smooth = False

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    # Clean planar metric UVs [0..1] across 0.96m x 0.56m in case shader reads UV instead of Object
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        for loop in face.loops:
            vx, vy = loop.vert.co.x, loop.vert.co.y
            loop[uv_layer].uv = ((vx + hw) / w, (vy + hd) / d)

    mesh = bpy.data.meshes.new("Stage1_SkyBlueCuttingMat_Mesh")
    mesh.materials.append(mat_cutting)
    bm.to_mesh(mesh)
    bm.free()

    mat_obj = bpy.data.objects.new("Stage1_SkyBlueCuttingMat", mesh)
    mat_obj.location = Vector((0.0, 0.020, C.MAT_TOP_Z - ht))  # Top face exact Z = C.MAT_TOP_Z = 0.854 m!
    _link_to_collection(mat_obj, col)
    return mat_obj


def _build_workshop_wall_and_floor(
    col: bpy.types.Collection,
    wall_mat: bpy.types.Material,
    desk_mat: bpy.types.Material,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Mint workshop rear wall strictly at `Y = 0.480 m` (`>= C.PEGBOARD_Y`) + warm workshop floor at `Z = 0.0 m`.
    """
    bm_w = bmesh.new()
    # Rear wall front face at exact Y = 0.480 m (`Y in [0.480, 0.540]`, `X in [-2.80, +2.80]`, `Z in [0.0, 2.90]`)
    _append_box_to_bmesh(
        bm_w,
        center=(0.0, 0.510, 1.450),
        dims=(5.600, 0.060, 2.900),
        bevel_offset=0.0,
    )
    wall_mesh = bpy.data.meshes.new("Stage1_MintWorkshopWall_Mesh")
    wall_mesh.materials.append(wall_mat)
    bm_w.to_mesh(wall_mesh)
    bm_w.free()

    wall_obj = bpy.data.objects.new("Stage1_MintWorkshopWall", wall_mesh)
    _link_to_collection(wall_obj, col)

    # Subtle matte dark-slate workshop floor at Z = 0.0 m for realistic under-desk bounce
    floor_mat = bpy.data.materials.new("Mat_Env_Stage1_WorkshopFloor")
    floor_mat.use_nodes = True
    fnt = floor_mat.node_tree
    fbsdf = next(n for n in fnt.nodes if n.type == "BSDF_PRINCIPLED")
    fbsdf.inputs["Base Color"].default_value = (0.095, 0.102, 0.110, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.72

    bm_f = bmesh.new()
    _append_box_to_bmesh(
        bm_f,
        center=(0.0, -0.80, -0.020),
        dims=(5.600, 2.800, 0.040),
        bevel_offset=0.0,
        mat_idx=0,
    )
    # Trim dado rail along wall at Z = 0.875 m, Y = 0.474..0.480 m (`>= 0.440 m`)
    _append_box_to_bmesh(
        bm_f,
        center=(0.0, 0.476, 0.876),
        dims=(2.400, 0.010, 0.036),
        bevel_offset=0.0015,
        bevel_segs=2,
        mat_idx=1,
    )
    floor_mesh = bpy.data.meshes.new("Stage1_WorkshopFloor_Mesh")
    floor_mesh.materials.append(floor_mat)
    floor_mesh.materials.append(desk_mat)
    bm_f.to_mesh(floor_mesh)
    bm_f.free()

    floor_obj = bpy.data.objects.new("Stage1_WorkshopFloor", floor_mesh)
    _link_to_collection(floor_obj, col)
    return wall_obj, floor_obj


def _build_perforated_pegboard(
    col: bpy.types.Collection,
    pegboard_mat: bpy.types.Material,
    desk_mat: bpy.types.Material,
) -> bpy.types.Object:
    """
    Perforated maple Pegboard (`1.45 m × 0.68 m`, front face at exact `Y = C.PEGBOARD_Y = 0.440 m`,
    centered at `Z = 1.300 m`) with 510 real 3D beveled circular peg holes + framed maple border
    & rear wall standoffs (`Y in [0.440, 0.480] m`).
    """
    board_w = 1.450
    board_h = 0.680
    board_t = 0.012
    cols = 34
    rows = 15
    pitch = 0.038  # 38 mm pitch -> inner perforated grid 1.292 m x 0.570 m
    inner_hw = 0.5 * cols * pitch     # 0.646 m
    inner_hh = 0.5 * rows * pitch     # 0.285 m
    outer_hw = 0.5 * board_w          # 0.725 m
    outer_hh = 0.5 * board_h          # 0.340 m

    r_lip = 0.0042      # 4.2 mm outer chamfer radius on front face (y = 0.0)
    r_bore = 0.0032     # 3.2 mm inner peg hole bore radius
    chamfer_y = 0.0010  # 1.0 mm 45-deg front hole chamfer

    bm = bmesh.new()

    # Local space: front face at y = 0.0 (world Y = C.PEGBOARD_Y = 0.440 m), back at y = +board_t
    # Share cell boundary vertices across the 34x15 perforated lattice for 100% manifold geometry
    grid_v_cache: dict[tuple[int, int], bmesh.types.BMVert] = {}

    def _grid_vert(ix2: int, iz2: int) -> bmesh.types.BMVert:
        key = (ix2, iz2)
        v = grid_v_cache.get(key)
        if v is None:
            vx = -inner_hw + ix2 * (pitch * 0.5)
            vz = -inner_hh + iz2 * (pitch * 0.5)
            v = bm.verts.new((vx, 0.0, vz))
            grid_v_cache[key] = v
        return v

    ring_angles = tuple(k * (math.pi * 0.25) for k in range(8))
    cos_sin = tuple((math.cos(a), math.sin(a)) for a in ring_angles)

    for ir in range(rows):
        iz0 = ir * 2
        cz = -inner_hh + (ir + 0.5) * pitch
        for ic in range(cols):
            ix0 = ic * 2
            cx = -inner_hw + (ic + 0.5) * pitch

            # 8 perimeter vertices of cell counter-clockwise from +X midpoint (normal = -Y)
            perim = (
                _grid_vert(ix0 + 2, iz0 + 1),  # 0 deg (+hx, 0)
                _grid_vert(ix0 + 2, iz0 + 2),  # 45 deg (+hx, +hz)
                _grid_vert(ix0 + 1, iz0 + 2),  # 90 deg (0, +hz)
                _grid_vert(ix0, iz0 + 2),      # 135 deg (-hx, +hz)
                _grid_vert(ix0, iz0 + 1),      # 180 deg (-hx, 0)
                _grid_vert(ix0, iz0),          # 225 deg (-hx, -hz)
                _grid_vert(ix0 + 1, iz0),      # 270 deg (0, -hz)
                _grid_vert(ix0 + 2, iz0),      # 315 deg (+hx, -hz)
            )

            lip_ring = [bm.verts.new((cx + r_lip * ca, 0.0, cz + r_lip * sa)) for ca, sa in cos_sin]
            cham_ring = [bm.verts.new((cx + r_bore * ca, chamfer_y, cz + r_bore * sa)) for ca, sa in cos_sin]
            back_ring = [bm.verts.new((cx + r_bore * ca, board_t, cz + r_bore * sa)) for ca, sa in cos_sin]

            for k in range(8):
                kn = (k + 1) & 7
                f_face = bm.faces.new((perim[k], perim[kn], lip_ring[kn], lip_ring[k]))
                f_face.material_index = 0
                f_face.smooth = False

                f_bev = bm.faces.new((lip_ring[k], lip_ring[kn], cham_ring[kn], cham_ring[k]))
                f_bev.material_index = 0
                f_bev.smooth = True

                f_bore = bm.faces.new((cham_ring[k], cham_ring[kn], back_ring[kn], back_ring[k]))
                f_bore.material_index = 0
                f_bore.smooth = True

    # Rear backing closure around outer edge + solid beveled oak/maple perimeter frame (y >= 0.0!)
    frame_d = 0.018  # y in [0.000, +0.018] so front of frame sits flush at exact Y = C.PEGBOARD_Y = 0.440 m!
    side_w = outer_hw - inner_hw
    tb_h = outer_hh - inner_hh

    for sx_sign in (-1.0, 1.0):
        _append_box_to_bmesh(
            bm,
            center=(sx_sign * (inner_hw + side_w * 0.5), frame_d * 0.5, 0.0),
            dims=(side_w, frame_d, board_h),
            bevel_offset=0.002,
            bevel_segs=2,
            mat_idx=1,
        )
    for sz_sign in (-1.0, 1.0):
        _append_box_to_bmesh(
            bm,
            center=(0.0, frame_d * 0.5, sz_sign * (inner_hh + tb_h * 0.5)),
            dims=(inner_hw * 2.0, frame_d, tb_h),
            bevel_offset=0.002,
            bevel_segs=2,
            mat_idx=1,
        )

    # 6 rear mounting spacer blocks bridging pegboard (`y = 0.012`) to rear wall (`y = 0.040`, world Y = 0.480 m)
    for sx in (-0.66, 0.0, 0.66):
        for sz in (-0.28, 0.28):
            _append_box_to_bmesh(
                bm,
                center=(sx, 0.026, sz),
                dims=(0.045, 0.028, 0.045),
                bevel_offset=0.001,
                bevel_segs=1,
                mat_idx=1,
            )

    mesh = bpy.data.meshes.new("Stage1_MaplePegboard_Mesh")
    mesh.materials.append(pegboard_mat)
    mesh.materials.append(desk_mat)
    bm.to_mesh(mesh)
    bm.free()

    peg_obj = bpy.data.objects.new("Stage1_MaplePegboard", mesh)
    peg_obj.location = Vector((0.0, C.PEGBOARD_Y, 1.300))
    _link_to_collection(peg_obj, col)
    return peg_obj


def _build_pegboard_hooks(
    col: bpy.types.Collection,
    steel_mat: bpy.types.Material,
    hook_slots_xz: tuple[tuple[float, float, float], ...],
) -> bpy.types.Object:
    """
    Build real chrome-vanadium steel dual-prong pegboard L-hooks at each tool mount slot.
    `hook_slots_xz`: `(x_world, z_world, prong_span_x)`.
    """
    bm = bmesh.new()
    wire_r = 0.0021

    for hx, hz, span_x in hook_slots_xz:
        offsets = (-span_x * 0.5, span_x * 0.5) if span_x > 1e-4 else (0.0,)
        for ox in offsets:
            px = hx + ox
            # Horizontal shank emerging from pegboard hole (Y = 0.448 -> 0.418 m)
            shank = bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=10,
                radius1=wire_r,
                radius2=wire_r,
                depth=0.032,
            )
            for v in shank["verts"]:
                # Rotate cylinder from Z-axis to Y-axis
                vy_new = 0.433 + v.co.z
                vz_new = hz - v.co.y
                v.co.x = px + v.co.x
                v.co.y = vy_new
                v.co.z = vz_new

            # Upturned front keeper tip at Y = 0.418 m
            tip = bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=10,
                radius1=wire_r,
                radius2=wire_r * 0.85,
                depth=0.013,
            )
            for v in tip["verts"]:
                v.co.x += px
                v.co.y += 0.418
                v.co.z += hz + 0.006

    for f in bm.faces:
        f.smooth = True

    mesh = bpy.data.meshes.new("Stage1_PegboardSteelHooks_Mesh")
    mesh.materials.append(steel_mat)
    bm.to_mesh(mesh)
    bm.free()

    hooks_obj = bpy.data.objects.new("Stage1_PegboardSteelHooks", mesh)
    _link_to_collection(hooks_obj, col)
    return hooks_obj


def _build_procedural_fallback_tool(
    col: bpy.types.Collection,
    tool_kind: str,
    root_name: str,
    steel_mat: bpy.types.Material,
    grip_mat: bpy.types.Material,
) -> bpy.types.Object:
    """
    Sculpted multi-part chrome-vanadium + cushioned-grip fallback hand tool (oriented vertically
    along Z, flat in Y) if Poly Haven network fetch is unavailable.
    """
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.05
    _link_to_collection(root, col)

    bm = bmesh.new()

    if tool_kind == "screwdrivers":
        # Two precision workshop screwdrivers side-by-side (21 cm & 18.5 cm)
        for sx, h_len, s_len in ((-0.022, 0.095, 0.115), (0.022, 0.085, 0.100)):
            # Fluted ergonomic handle (top, mat_idx=1)
            hdl = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=14,
                radius1=0.0125, radius2=0.0145, depth=h_len,
            )
            hdl_set = set(hdl["verts"])
            for v in hdl["verts"]:
                ang = math.atan2(v.co.y, v.co.x)
                flute = 1.0 - 0.10 * max(0.0, math.cos(6.0 * ang))
                v.co.x = sx + v.co.x * flute
                v.co.y = v.co.y * 0.78 * flute
                v.co.z += 0.055
            for f in bm.faces:
                if all(v in hdl_set for v in f.verts):
                    f.material_index = 1
                    f.smooth = True

            # Chrome shaft + Phillips tip (bottom, mat_idx=0)
            shf = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=12,
                radius1=0.0018, radius2=0.0032, depth=s_len,
            )
            shf_set = set(shf["verts"])
            for v in shf["verts"]:
                v.co.x += sx
                v.co.z += 0.055 - h_len * 0.5 - s_len * 0.5 + 0.004
            for f in bm.faces:
                if all(v in shf_set for v in f.verts):
                    f.material_index = 0
                    f.smooth = True

    elif tool_kind == "ratchet":
        # Teardrop socket ratchet head at top + tapered chrome shank + contoured grip at bottom (24 cm)
        head = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=20,
            radius1=0.021, radius2=0.021, depth=0.016,
        )
        head_set = set(head["verts"])
        for v in head["verts"]:
            vy_new = v.co.z
            vz_new = 0.095 + v.co.y
            v.co.y = vy_new
            v.co.z = vz_new
        for f in bm.faces:
            if all(v in head_set for v in f.verts):
                f.material_index = 0
                f.smooth = True

        shank = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.0065, radius2=0.0085, depth=0.135,
        )
        shank_set = set(shank["verts"])
        for v in shank["verts"]:
            v.co.y *= 0.55
            v.co.z += 0.018
        for f in bm.faces:
            if all(v in shank_set for v in f.verts):
                f.material_index = 0
                f.smooth = True

        grip = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=14,
            radius1=0.0115, radius2=0.0105, depth=0.088,
        )
        grip_set = set(grip["verts"])
        for v in grip["verts"]:
            v.co.y *= 0.72
            v.co.z -= 0.082
        for f in bm.faces:
            if all(v in grip_set for v in f.verts):
                f.material_index = 1
                f.smooth = True

    elif tool_kind == "wrench":
        # Forged chrome combination wrench: I-beam shank + upper open jaw + lower ring eye (21 cm)
        _append_box_to_bmesh(
            bm, center=(0.0, 0.0, 0.0), dims=(0.015, 0.006, 0.155),
            bevel_offset=0.0018, bevel_segs=2, mat_idx=0,
        )
        for side_x in (-0.011, 0.011):
            _append_box_to_bmesh(
                bm, center=(side_x, 0.0, 0.090), dims=(0.008, 0.007, 0.032),
                bevel_offset=0.0015, bevel_segs=2, mat_idx=0,
            )
        ring = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=18,
            radius1=0.016, radius2=0.016, depth=0.007,
        )
        ring_set = set(ring["verts"])
        for v in ring["verts"]:
            vy_new = v.co.z
            vz_new = -0.088 + v.co.y
            v.co.y = vy_new
            v.co.z = vz_new
        for f in bm.faces:
            if all(v in ring_set for v in f.verts):
                f.material_index = 0
                f.smooth = True

    else:
        # Tongue-and-groove slip-joint pliers: twin vinyl-dipped curved handles + serrated offset jaws (22.5 cm)
        for sx in (-1.0, 1.0):
            hdl = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=12,
                radius1=0.0065, radius2=0.0078, depth=0.135,
            )
            hdl_set = set(hdl["verts"])
            for v in hdl["verts"]:
                bend = 0.018 * (1.0 - (v.co.z + 0.068) / 0.135)
                v.co.x = v.co.x * 0.85 + sx * (0.014 + bend)
                v.co.y *= 0.65
                v.co.z -= 0.035
            for f in bm.faces:
                if all(v in hdl_set for v in f.verts):
                    f.material_index = 1
                    f.smooth = True

        _append_box_to_bmesh(
            bm, center=(0.0, 0.0, 0.048), dims=(0.032, 0.011, 0.042),
            bevel_offset=0.002, bevel_segs=2, mat_idx=0,
        )
        for jx in (-0.009, 0.009):
            _append_box_to_bmesh(
                bm, center=(jx + 0.005, 0.0, 0.086), dims=(0.010, 0.009, 0.038),
                bevel_offset=0.0015, bevel_segs=2, mat_idx=0,
            )

    mesh = bpy.data.meshes.new(f"{root_name}_FallbackMesh")
    mesh.materials.append(steel_mat)
    mesh.materials.append(grip_mat)
    bm.to_mesh(mesh)
    bm.free()

    m_obj = bpy.data.objects.new(f"{root_name}_Fallback", mesh)
    m_obj.parent = root
    _link_to_collection(m_obj, col)
    return root


def _orient_and_mount_tool_on_pegboard(
    root: bpy.types.Object,
    target_len_m: float,
    slot_x: float,
    slot_z: float,
    tilt_deg: float = 0.0,
) -> None:
    """
    Auto-orient any imported 3D tool hierarchy so its longest axis hangs vertically (`Z`),
    its thinnest profile lies flat against the pegboard (`Y`), scale to `target_len_m`,
    and place flush on the pegboard (`Y ≈ 0.425–0.435 m`, `Z in [1.12, 1.42] m`).
    """
    root.location = Vector((0.0, 0.0, 0.0))
    root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    root.scale = Vector((1.0, 1.0, 1.0))
    bpy.context.view_layer.update()

    meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and _is_descendant(o, root)]
    if not meshes:
        root.location = Vector((slot_x, 0.428, slot_z))
        return

    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for m_obj in meshes:
        for corner in m_obj.bound_box:
            w = m_obj.matrix_world @ Vector(corner)
            min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)

    dims = [max_v.x - min_v.x, max_v.y - min_v.y, max_v.z - min_v.z]
    thin_idx, mid_idx, long_idx = sorted((0, 1, 2), key=lambda i: dims[i])

    # Build right-handed rotation mapping: mid_idx -> X, thin_idx -> Y, long_idx -> Z
    e_mid = Vector([1.0 if i == mid_idx else 0.0 for i in range(3)])
    e_thin = Vector([1.0 if i == thin_idx else 0.0 for i in range(3)])
    e_long = Vector([1.0 if i == long_idx else 0.0 for i in range(3)])
    if e_mid.cross(e_thin).dot(e_long) < 0.0:
        e_long = -e_long

    rot_base = Matrix((e_mid, e_thin, e_long))
    rot_tilt = Matrix.Rotation(math.radians(tilt_deg), 3, "Y")
    rot_final = rot_tilt @ rot_base

    scale_fac = target_len_m / max(dims[long_idx], 1e-6)
    root.scale = Vector((scale_fac, scale_fac, scale_fac))
    root.rotation_euler = rot_final.to_euler("XYZ")
    bpy.context.view_layer.update()

    # Recompute oriented AABB and snap cleanly onto pegboard hook (`back_y = C.PEGBOARD_Y - 0.003`)
    w_min = Vector((1e9, 1e9, 1e9))
    w_max = Vector((-1e9, -1e9, -1e9))
    for m_obj in meshes:
        for corner in m_obj.bound_box:
            w = m_obj.matrix_world @ Vector(corner)
            w_min.x, w_min.y, w_min.z = min(w_min.x, w.x), min(w_min.y, w.y), min(w_min.z, w.z)
            w_max.x, w_max.y, w_max.z = max(w_max.x, w.x), max(w_max.y, w.y), max(w_max.z, w.z)

    cx = 0.5 * (w_min.x + w_max.x)
    cz = 0.5 * (w_min.z + w_max.z)
    target_back_y = C.PEGBOARD_Y - 0.003  # 0.437 m -> center Y ≈ 0.425..0.431 m!

    # Clamp Z strictly inside [1.12, 1.42] m
    half_h = 0.5 * (w_max.z - w_min.z)
    clamped_z = max(1.12 + half_h, min(1.42 - half_h, slot_z))

    root.location = Vector((
        slot_x - cx,
        target_back_y - w_max.y,
        clamped_z - cz,
    ))
    bpy.context.view_layer.update()


def _is_descendant(obj: bpy.types.Object, ancestor: bpy.types.Object) -> bool:
    cur = obj.parent
    while cur is not None:
        if cur == ancestor:
            return True
        cur = cur.parent
    return False


def _load_pegboard_hand_tools(
    col: bpy.types.Collection,
    steel_mat: bpy.types.Material,
) -> tuple[dict[str, bpy.types.Object], bpy.types.Object]:
    """
    Load 4 real 3D Poly Haven hand tools onto the pegboard (`Y ≈ 0.425 m, Z = 1.12..1.42 m`),
    with sculpted procedural metal tool fallbacks if any network download fails.
    """
    grip_red = _make_tool_grip_material("Mat_Env_ToolGrip_Red", (0.62, 0.045, 0.035, 1.0))
    grip_blue = _make_tool_grip_material("Mat_Env_ToolGrip_Blue", (0.035, 0.215, 0.520, 1.0))
    grip_dark = _make_tool_grip_material("Mat_Env_ToolGrip_Charcoal", (0.045, 0.048, 0.055, 1.0))

    # (contract_key, default_ph_id, fallback_kind, root_name, slot_x, slot_z, target_len_m, tilt_deg, hook_span, grip)
    specs = (
        (
            "ph_screwdrivers", "screwdrivers_02", "screwdrivers", "Stage1_PH_Screwdrivers",
            -0.415, 1.255, 0.215, -1.5, 0.044, grip_red,
        ),
        (
            "ph_pliers", "tongue_groove_pliers", "pliers", "Stage1_PH_Pliers",
            -0.145, 1.270, 0.225, 2.0, 0.038, grip_blue,
        ),
        (
            "ph_ratchet", "ratchet_wrench", "ratchet", "Stage1_PH_Ratchet",
            0.155, 1.265, 0.240, -1.0, 0.028, grip_dark,
        ),
        (
            "ph_wrench", "combination_wrench", "wrench", "Stage1_PH_Wrench",
            0.425, 1.250, 0.205, 1.5, 0.000, grip_red,
        ),
    )

    loaded_tools: dict[str, bpy.types.Object] = {}
    hook_slots: list[tuple[float, float, float]] = []

    for c_key, def_id, fb_kind, r_name, sx, sz, tgt_len, tilt, h_span, g_mat in specs:
        asset_id = C.ASSET_IDS.get(c_key, def_id)
        tool_root: bpy.types.Object | None = None
        try:
            tool_root = cc0.load_polyhaven_model(
                asset_id=asset_id,
                res="2k",
                root_name=r_name,
                collection=col,
                target_max_dim_m=None,
                ground_z0=False,
            )
            print(f"[workbench_env] Loaded Poly Haven pegboard tool: {asset_id}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(
                f"[workbench_env] Poly Haven tool {asset_id!r} unavailable ({exc}); using sculpted fallback.",
                flush=True,
            )
            tool_root = _build_procedural_fallback_tool(col, fb_kind, r_name, steel_mat, g_mat)

        _orient_and_mount_tool_on_pegboard(
            root=tool_root,
            target_len_m=tgt_len,
            slot_x=sx,
            slot_z=sz,
            tilt_deg=tilt,
        )
        loaded_tools[c_key] = tool_root
        hook_slots.append((sx, sz + tgt_len * 0.30, h_span))

    hooks_obj = _build_pegboard_hooks(col, steel_mat, tuple(hook_slots))
    return loaded_tools, hooks_obj


def _build_m2_screws_organizer_bin(
    col: bpy.types.Collection,
    bin_yellow_mat: bpy.types.Material,
    steel_mat: bpy.types.Material,
) -> dict[str, Any]:
    """
    Yellow `M2 SCREWS` Organizer Bin at `C.SCREW_BIN_WORLD` (`(-0.175, 0.095, C.MAT_TOP_Z)`):
    open-top chamfered workshop parts bin (`0.085 × 0.060 × 0.034 m`) using `mats["screw_bin_yellow"]`,
    filled with 10 tiny gleaming steel M2 screws inside + physical `0.8 mm` extruded front label `"M2 SCREWS"`.
    """
    bx, by, bz = C.SCREW_BIN_WORLD  # (-0.175, 0.095, 0.854)
    root = bpy.data.objects.new("Stage1_ScrewBin_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.03
    root.location = Vector((bx, by, bz))
    _link_to_collection(root, col)

    card_mat, txt_mat = _make_bin_label_materials()

    # 1. Open-top chamfered workshop organizer bin (0.085 x 0.060 x 0.034 m, local Z in [0.0, 0.034])
    w, d, h = 0.085, 0.060, 0.034
    hw, hd = w * 0.5, d * 0.5
    wall_t = 0.0028
    front_h = 0.0215  # Angled front picking lip height (leaves open top mouth while housing M2 SCREWS label!)

    bm_bin = bmesh.new()
    # Floor slab
    _append_box_to_bmesh(
        bm_bin, center=(0.0, 0.0, wall_t * 0.5), dims=(w, d, wall_t),
        bevel_offset=0.0007, bevel_segs=2, mat_idx=0,
    )
    # Rear full-height wall (+Y)
    _append_box_to_bmesh(
        bm_bin, center=(0.0, hd - wall_t * 0.5, h * 0.5), dims=(w, wall_t, h),
        bevel_offset=0.0008, bevel_segs=2, mat_idx=0,
    )
    # Left & Right side walls: full height in rear 62%, stepped picking lip in front 38%
    rear_d = d * 0.62
    front_d = d - rear_d
    for sx_sign in (-1.0, 1.0):
        wx = sx_sign * (hw - wall_t * 0.5)
        _append_box_to_bmesh(
            bm_bin,
            center=(wx, hd - rear_d * 0.5, h * 0.5),
            dims=(wall_t, rear_d, h),
            bevel_offset=0.0008,
            bevel_segs=2,
            mat_idx=0,
        )
        _append_box_to_bmesh(
            bm_bin,
            center=(wx, -hd + front_d * 0.5, front_h * 0.5),
            dims=(wall_t, front_d, front_h),
            bevel_offset=0.0008,
            bevel_segs=2,
            mat_idx=0,
        )
        # Exterior side stacking rib
        _append_box_to_bmesh(
            bm_bin,
            center=(sx_sign * (hw + 0.0008), 0.004, h * 0.68),
            dims=(0.0018, rear_d * 0.78, 0.0032),
            bevel_offset=0.0005,
            bevel_segs=1,
            mat_idx=0,
        )

    # Front (-Y) picking lip wall (`y = -hd + wall_t*0.5`, height `front_h`)
    _append_box_to_bmesh(
        bm_bin,
        center=(0.0, -hd + wall_t * 0.5, front_h * 0.5),
        dims=(w, wall_t, front_h),
        bevel_offset=0.0008,
        bevel_segs=2,
        mat_idx=0,
    )
    # Upper perimeter stacking rim along rear & rear-sides
    _append_box_to_bmesh(
        bm_bin,
        center=(0.0, hd, h - 0.0014),
        dims=(w + 0.0024, 0.0024, 0.0028),
        bevel_offset=0.0005,
        bevel_segs=1,
        mat_idx=0,
    )
    # Molded recessed dark label backing plate flush on front (-Y) wall (`mat_idx=1`)
    label_z = front_h * 0.52
    _append_box_to_bmesh(
        bm_bin,
        center=(0.0, -hd - 0.0002, label_z),
        dims=(0.064, 0.0008, 0.0125),
        bevel_offset=0.0003,
        bevel_segs=1,
        mat_idx=1,
    )

    bin_mesh = bpy.data.meshes.new("Stage1_ScrewBin_Mesh")
    bin_mesh.materials.append(bin_yellow_mat)
    bin_mesh.materials.append(card_mat)
    bm_bin.to_mesh(bin_mesh)
    bm_bin.free()

    bin_obj = bpy.data.objects.new("Stage1_ScrewBin_Body", bin_mesh)
    bin_obj.parent = root
    _link_to_collection(bin_obj, col)

    # 2. Physical 0.8 mm extruded front bin label `"M2 SCREWS"` (real molded bin label on front wall!)
    label_curve = bpy.data.curves.new("Stage1_ScrewBin_LabelFont", type="FONT")
    label_curve.body = "M2 SCREWS"
    label_curve.size = 0.0068
    label_curve.extrude = 0.0004      # 2 * 0.0004 m = exact 0.8 mm physical extrusion!
    label_curve.bevel_depth = 0.00007
    label_curve.bevel_resolution = 2
    label_curve.align_x = "CENTER"
    label_curve.align_y = "CENTER"

    for fp in _DEJAVU_BOLD_PATHS:
        if Path(fp).is_file():
            try:
                label_curve.font = bpy.data.fonts.load(fp, check_existing=True)
                break
            except Exception:  # noqa: BLE001
                pass

    label_curve.materials.append(txt_mat)
    label_obj = bpy.data.objects.new("Stage1_ScrewBin_LabelText", label_curve)
    label_obj.parent = root
    # +90 deg around X maps FONT +Y -> +Z (up) and +Z extrusion -> -Y (front of bin facing camera!)
    label_obj.location = Vector((0.0, -hd - 0.0007, label_z))
    label_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    _link_to_collection(label_obj, col)

    # 3. 10 tiny gleaming steel M2 Phillips machine screws resting inside the bin cavity
    bm_screws = bmesh.new()
    rng = random.Random(202617)
    screw_poses: list[tuple[float, float, float, float, float]] = [
        (-0.026, -0.012, 0.0048, 0.42, 1.48),
        (-0.015, -0.004, 0.0048, -0.85, 1.52),
        (-0.003, -0.013, 0.0048, 1.15, 1.46),
        (0.011, -0.008, 0.0048, 2.20, 1.50),
        (0.025, -0.011, 0.0048, -1.65, 1.47),
        (-0.022, 0.010, 0.0048, 2.75, 1.51),
        (-0.008, 0.012, 0.0049, -0.25, 1.45),
        (0.006, 0.009, 0.0048, 0.92, 1.53),
        (0.021, 0.011, 0.0048, -2.35, 1.49),
        (0.000, 0.001, 0.0062, 1.68, 1.38),
    ]

    for sx, sy, sz, yaw, tilt_x in screw_poses:
        rot_m = Euler((tilt_x, rng.uniform(-0.2, 0.2), yaw), "XYZ").to_matrix()
        pos_v = Vector((sx, sy, sz))

        # Pan head (Ø3.8mm x 1.4mm) + cross-slot groove + M2x5.5mm threaded shaft
        head = bmesh.ops.create_cone(
            bm_screws, cap_ends=True, cap_tris=False, segments=14,
            radius1=0.0019, radius2=0.0016, depth=0.0014,
        )
        shaft = bmesh.ops.create_cone(
            bm_screws, cap_ends=True, cap_tris=False, segments=10,
            radius1=0.0010, radius2=0.00095, depth=0.0055,
        )
        for v in head["verts"]:
            v.co.z += 0.0028
            v.co = (rot_m @ v.co) + pos_v
        for v in shaft["verts"]:
            # Subtle helical/annular thread modulation along shaft
            ring_mod = 1.0 + 0.09 * math.sin(v.co.z * (2.0 * math.pi / 0.00045))
            v.co.x *= ring_mod
            v.co.y *= ring_mod
            v.co.z -= 0.0006
            v.co = (rot_m @ v.co) + pos_v

    for f in bm_screws.faces:
        f.smooth = True

    screws_mesh = bpy.data.meshes.new("Stage1_ScrewBin_M2Screws_Mesh")
    screws_mesh.materials.append(steel_mat)
    bm_screws.to_mesh(screws_mesh)
    bm_screws.free()

    screws_obj = bpy.data.objects.new("Stage1_ScrewBin_M2Screws", screws_mesh)
    screws_obj.parent = root
    _link_to_collection(screws_obj, col)

    return {
        "root": root,
        "body": bin_obj,
        "label": label_obj,
        "screws": screws_obj,
    }


def _build_stage1_lighting(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """
    Stage 1 Cinema Lighting (keyframed ON `1..630` and `1051..1800`, OFF `631..1050` with `CONSTANT` keys):
      - Warm `3800K` articulated overhead desk key `AREA` (`140 W`, `size=0.65 m` at `(-0.25, -0.45, 1.65)`).
      - Crisp `6500K` workshop window fill `AREA` (`85 W`, `size=0.90 m` at `(0.55, -0.55, 1.55)`).
      - Specular `5400K` rim kicker `AREA` (`95 W`, `size=0.55 m` at `(0.0, 0.36, 1.48)`).
    """
    s1_key = _create_area_light(
        col=col,
        name="Stage1_OverheadDeskKey_3800K",
        location=(-0.25, -0.45, 1.65),
        target=(-0.06, 0.01, C.MAT_TOP_Z + 0.03),
        energy=140.0,
        color=(1.000, 0.825, 0.640),  # Warm 3800K articulated desk lamp
        size=0.65,
        shape="SQUARE",
        spread_deg=92.0,
    )
    _keyframe_light_windows(s1_key, 140.0, _STAGE1_WINDOWS)

    s1_fill = _create_area_light(
        col=col,
        name="Stage1_WorkshopWindowFill_6500K",
        location=(0.55, -0.55, 1.55),
        target=(0.04, 0.02, C.MAT_TOP_Z + 0.04),
        energy=85.0,
        color=(0.945, 0.978, 1.000),  # Crisp 6500K skylight fill
        size=0.90,
        shape="SQUARE",
        spread_deg=108.0,
    )
    _keyframe_light_windows(s1_fill, 85.0, _STAGE1_WINDOWS)

    s1_rim = _create_area_light(
        col=col,
        name="Stage1_SpecularRimKicker_5400K",
        location=(0.0, 0.36, 1.48),
        target=(0.0, -0.02, C.MAT_TOP_Z + 0.04),
        energy=95.0,
        color=(1.000, 0.968, 0.920),  # Specular 5400K rim kicker
        size=0.55,
        shape="SQUARE",
        spread_deg=88.0,
    )
    _keyframe_light_windows(s1_rim, 95.0, _STAGE1_WINDOWS)

    return {
        "desk_key": s1_key,
        "window_fill": s1_fill,
        "rim_kicker": s1_rim,
    }


# ── 3. Stage 2 — Light-Tight Ultra-Macro EUV Vacuum Chamber & Plasma Lighting (`X = 40.0 m`) ──

def _build_stage2_vacuum_chamber(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Enclosed light-tight brushed-gunmetal vacuum chamber (`2.4 m × 2.4 m × 2.0 m` centered at
    `C.STAGE2_ORIGIN = (40.0, 0.0, 1.20)`) blocking 100% of external Stage 1 HDRI light, plus
    machined ConFlat (CF) vacuum-port rings on the dark rear bulkhead (`Y = +0.55 m`) for Beat 3 bokeh!
    """
    cx, cy, cz = C.STAGE2_ORIGIN  # (40.0, 0.0, 1.20)
    chamber_mat, flange_mat, port_dark_mat = _make_stage2_vacuum_materials(mats)

    # 1. Watertight double-shell enclosure (`2.40 x 2.40 x 2.00 m` inner + `2.56 x 2.56 x 2.16 m` outer)
    bm_ch = bmesh.new()

    inner = bmesh.ops.create_cube(bm_ch, size=1.0)
    for v in inner["verts"]:
        v.co.x *= 2.40
        v.co.y *= 2.40
        v.co.z *= 2.00
    inner_faces = list(bm_ch.faces)
    bmesh.ops.reverse_faces(bm_ch, faces=inner_faces)

    outer = bmesh.ops.create_cube(bm_ch, size=1.0)
    for v in outer["verts"]:
        v.co.x *= 2.56
        v.co.y *= 2.56
        v.co.z *= 2.16

    ch_mesh = bpy.data.meshes.new("Stage2_EUV_VacuumChamber_Mesh")
    ch_mesh.materials.append(chamber_mat)
    bm_ch.to_mesh(ch_mesh)
    bm_ch.free()

    chamber_obj = bpy.data.objects.new("Stage2_EUV_VacuumChamber", ch_mesh)
    chamber_obj.location = Vector((cx, cy, cz))
    if hasattr(chamber_obj, "visible_shadow"):
        chamber_obj.visible_shadow = True
    _link_to_collection(chamber_obj, col)

    # 2. Dark rear UHV bulkhead wall (`Y = +0.55 m`) + machined ConFlat vacuum-port flange rings & socket bolts
    bm_p = bmesh.new()

    # Rear bulkhead structural plate (`X` local `[-0.95..+0.95]`, `Z` local `[-0.85..+0.85]` at `Y_world = +0.565 m`)
    _append_box_to_bmesh(
        bm_p,
        center=(0.06, 0.022, 0.0),
        dims=(1.92, 0.028, 1.72),
        bevel_offset=0.0,
        mat_idx=0,
    )

    # Subtle horizontal UHV stiffening ribs across rear bulkhead
    for rz in (-0.25, 0.25):
        _append_box_to_bmesh(
            bm_p,
            center=(0.06, 0.004, rz),
            dims=(1.60, 0.012, 0.022),
            bevel_offset=0.002,
            bevel_segs=2,
            mat_idx=0,
        )

    def _add_cf_vacuum_port(px: float, pz: float, outer_r: float, inner_r: float, n_bolts: int) -> None:
        segs = 40
        # Recessed dark viewport glass disc (`mat_idx = 2`)
        disc = bmesh.ops.create_cone(
            bm_p, cap_ends=True, cap_tris=False, segments=segs,
            radius1=inner_r, radius2=inner_r, depth=0.006,
        )
        disc_set = set(disc["verts"])
        for v in disc["verts"]:
            vy_new = 0.006 + v.co.z
            vz_new = pz + v.co.y
            v.co.x += px
            v.co.y = vy_new
            v.co.z = vz_new
        for f in bm_p.faces:
            if all(v in disc_set for v in f.verts):
                f.material_index = 2
                f.smooth = True

        # Machined ConFlat stepped titanium ring with 45-deg specular bevel (`mat_idx = 1`)
        # Profile points in (radius, local_y) where local_y = 0.0 is world Y = +0.550 m
        prof = (
            (inner_r, 0.008),
            (inner_r, -0.006),
            (inner_r + 0.004, -0.010),
            (outer_r - 0.004, -0.010),
            (outer_r, -0.006),
            (outer_r, 0.008),
        )
        rings: list[list[bmesh.types.BMVert]] = []
        for pr, py in prof:
            ring_v = []
            for s in range(segs):
                ang = (2.0 * math.pi * s) / float(segs)
                ring_v.append(bm_p.verts.new((px + pr * math.cos(ang), py, pz + pr * math.sin(ang))))
            rings.append(ring_v)

        for ri in range(len(rings) - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm_p.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = 1
                f.smooth = True

        # Socket-head cap bolts arranged around the bolt circle (`mat_idx = 1`)
        bolt_r = 0.5 * (inner_r + outer_r)
        bolt_head_r = max(0.0035, (outer_r - inner_r) * 0.16)
        for bi in range(n_bolts):
            ang = (2.0 * math.pi * bi) / float(n_bolts) + 0.18
            bx_l = px + bolt_r * math.cos(ang)
            bz_l = pz + bolt_r * math.sin(ang)
            bolt = bmesh.ops.create_cone(
                bm_p, cap_ends=True, cap_tris=False, segments=8,
                radius1=bolt_head_r, radius2=bolt_head_r * 0.92, depth=0.0055,
            )
            bolt_set = set(bolt["verts"])
            for v in bolt["verts"]:
                vy_new = -0.012 + v.co.z
                vz_new = bz_l + v.co.y
                v.co.x += bx_l
                v.co.y = vy_new
                v.co.z = vz_new
            for f in bm_p.faces:
                if all(v in bolt_set for v in f.verts):
                    f.material_index = 1
                    f.smooth = True

    # Positioned right across Beat 3A/3B background sightlines at Y = +0.55 m for rich 6-blade bokeh!
    _add_cf_vacuum_port(px=0.105, pz=-0.035, outer_r=0.155, inner_r=0.112, n_bolts=16)
    _add_cf_vacuum_port(px=-0.085, pz=0.115, outer_r=0.076, inner_r=0.052, n_bolts=10)
    _add_cf_vacuum_port(px=0.255, pz=-0.165, outer_r=0.084, inner_r=0.058, n_bolts=12)

    bmesh.ops.recalc_face_normals(bm_p, faces=list(bm_p.faces))

    ports_mesh = bpy.data.meshes.new("Stage2_EUV_VacuumPorts_Mesh")
    ports_mesh.materials.append(chamber_mat)
    ports_mesh.materials.append(flange_mat)
    ports_mesh.materials.append(port_dark_mat)
    bm_p.to_mesh(ports_mesh)
    bm_p.free()

    ports_obj = bpy.data.objects.new("Stage2_EUV_VacuumPorts", ports_mesh)
    ports_obj.location = Vector((cx, cy + 0.550, cz))
    _link_to_collection(ports_obj, col)

    return chamber_obj, ports_obj


def _plasma_flash_energy_and_color_at(frame: int) -> tuple[float, tuple[float, float, float]]:
    """
    Compute exact `(energy_watts, linear_rgb)` for the Stage 2 dynamic plasma flash `POINT` light:
      - `f < 631` or `f > 1050` or `f <= 743`: `0.0 W`
      - `f = 745..760` (Laser Pulse 1 flattening molten tin into pancake): brief `18 W` orange pulse
      - `f = 874..1050` (Laser Pulse 2 `220,000°C` `13.5 nm` EUV plasma): surges to `260 W` violet-cyan
        flash across `f = 876..920` via `C.plasma_explosion_strength_at(f)`.
    """
    violet_euv = (0.58, 0.44, 1.00)
    orange_pulse1 = (1.00, 0.40, 0.10)

    if frame < 631 or frame > 1050 or frame <= 743:
        return 0.0, violet_euv

    # Laser Pulse 1 (`f = 744..762`): crisp 18 W warm orange-crimson laser-tin strike pulse
    if frame <= 762:
        if frame == 744:
            return 8.5, orange_pulse1
        if frame <= 747:
            return 18.0, orange_pulse1
        t_decay = min(1.0, max(0.0, (frame - 747.0) / 14.0))
        s = 1.0 - (t_decay * t_decay * (3.0 - 2.0 * t_decay))
        return 18.0 * s, orange_pulse1

    if frame < 874:
        return 0.0, violet_euv

    # Laser Pulse 2 (`f = 874..1050`): 220,000°C violet-cyan 13.5nm EUV plasma star (`260 W` peak!)
    strength = C.plasma_explosion_strength_at(frame)
    if 876 <= frame <= 920:
        # Rapid surge at f=876 (`EV["laser_pulse_2_plasma"]`) holding 260 W brilliance across 882..920
        ramp = min(1.0, (frame - 874.0) / 6.0)
        strength = max(strength, ramp)
    return 260.0 * strength, violet_euv


def _build_stage2_lighting(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """
    Stage 2 Cinema Lighting (ON `f=631..1050`, OFF otherwise with `CONSTANT` keys):
      - Crisp `6200K` overhead specular grazing `AREA` (`42 W`, `size=0.35 m` at `(40.0, -0.18, 1.58)`).
      - Cool `7500K` rim `AREA` (`36 W`, `size=0.30 m` at `(40.28, 0.22, 1.34)`).
      - Dynamic `220,000°C` Plasma Flash `POINT` Light at `C.DROPLET_IMPACT_WORLD` (`radius=0.015 m`).
    """
    s2_overhead = _create_area_light(
        col=col,
        name="Stage2_OverheadSpecularGrazing_6200K",
        location=(40.00, -0.18, 1.58),
        target=C.DROPLET_IMPACT_WORLD,
        energy=42.0,
        color=(0.955, 0.980, 1.000),
        size=0.35,
        shape="SQUARE",
        spread_deg=82.0,
    )
    _keyframe_light_windows(s2_overhead, 42.0, _STAGE2_WINDOWS)

    s2_rim = _create_area_light(
        col=col,
        name="Stage2_CoolRim_7500K",
        location=(40.28, 0.22, 1.34),
        target=(40.02, 0.02, 1.21),
        energy=36.0,
        color=(0.835, 0.915, 1.000),
        size=0.30,
        shape="SQUARE",
        spread_deg=78.0,
    )
    _keyframe_light_windows(s2_rim, 36.0, _STAGE2_WINDOWS)

    # Dynamic 220,000°C Plasma Flash POINT Light at C.DROPLET_IMPACT_WORLD
    pt_data = bpy.data.lights.new("Stage2_EUV_PlasmaFlash_Point", type="POINT")
    pt_data.color = (0.58, 0.44, 1.00)
    pt_data.energy = 0.0
    if hasattr(pt_data, "shadow_soft_size"):
        pt_data.shadow_soft_size = 0.015

    pt_obj = bpy.data.objects.new("Stage2_EUV_PlasmaFlash_Point", pt_data)
    pt_obj.location = Vector(C.DROPLET_IMPACT_WORLD)
    _link_to_collection(pt_obj, col)
    _keyframe_object_windows(pt_obj, _STAGE2_WINDOWS)

    # Sample boundary CONSTANT keys outside Stage 2 + dense frame keys across Pulse 1 & Pulse 2
    key_frames: set[int] = {1, 630, 631, 743, 763, 873, 1050, 1051, C.TOTAL_FRAMES}
    key_frames.update(range(744, 763))
    key_frames.update(range(874, 926))
    key_frames.update(range(930, 1051, 5))

    for f in sorted(key_frames):
        e_val, col_rgb = _plasma_flash_energy_and_color_at(f)
        pt_data.energy = float(e_val)
        pt_data.color = col_rgb
        pt_data.keyframe_insert("energy", frame=f)
        pt_data.keyframe_insert("color", frame=f)

    # Strict CONSTANT cutoffs outside Stage 2 & smooth LINEAR curves during active laser/plasma pulses
    _set_action_interpolation(pt_data, "CONSTANT", "energy")
    _set_action_interpolation(pt_data, "CONSTANT", "color")
    _set_frame_range_interpolation(pt_data, "energy", 743, 762, "LINEAR")
    _set_frame_range_interpolation(pt_data, "energy", 874, 1049, "LINEAR")

    return {
        "overhead_grazing": s2_overhead,
        "cool_rim": s2_rim,
        "plasma_flash": pt_obj,
    }


# ── Public Entrypoint ──

def build_environment_and_lighting(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    local_roots: dict[str, bpy.types.Object],
) -> dict[str, Any]:
    """
    Build the complete V17 `@shirusekaii × @zackdfilms` Maker Workbench (Stage 1),
    Ultra-Macro EUV Vacuum Chamber (Stage 2), 32-bit `.exr` HDRI IBL, and multi-stage
    Cycles lighting rig for `episodes/impossible-ai-chip/`.
    """
    mats_dict = mats if mats is not None else {}
    roots_dict = local_roots if local_roots is not None else {}

    world = _build_world_hdri()

    desk_coord = roots_dict.get("desk") or roots_dict.get("workbench")
    mat_coord = roots_dict.get("cutting_mat")

    desk_mat = _get_or_make_desk_wood_material(mats_dict, coord_obj=desk_coord)
    cutting_mat_shader = _get_or_make_cutting_mat_material(mats_dict, coord_obj=mat_coord)
    screw_bin_mat = _get_or_make_screw_bin_yellow_material(mats_dict)
    wall_mat = _make_mint_wall_material(mats_dict)
    pegboard_mat = _make_maple_pegboard_material(mats_dict)
    steel_mat = _make_steel_hardware_material(mats_dict)

    # Stage 1: Maker Workbench, Sky-Blue Cutting Mat, Mint Wall, Maple Pegboard + Tools & M2 Screws Bin
    desk_obj = _build_oak_workbench(col, desk_mat)
    cutting_mat_obj = _build_cutting_mat(col, cutting_mat_shader)
    wall_obj, floor_obj = _build_workshop_wall_and_floor(col, wall_mat, desk_mat)
    pegboard_obj = _build_perforated_pegboard(col, pegboard_mat, desk_mat)
    pegboard_tools, hooks_obj = _load_pegboard_hand_tools(col, steel_mat)
    screw_bin_info = _build_m2_screws_organizer_bin(col, screw_bin_mat, steel_mat)
    stage1_lights = _build_stage1_lighting(col)

    # Stage 2: Light-Tight EUV Vacuum Chamber + Machined Port Flange Rings & Dynamic Plasma Lighting
    chamber_obj, ports_obj = _build_stage2_vacuum_chamber(col, mats_dict)
    stage2_lights = _build_stage2_lighting(col)

    return {
        "world": world,
        "desk": desk_obj,
        "cutting_mat": cutting_mat_obj,
        "rear_wall": wall_obj,
        "floor": floor_obj,
        "pegboard": pegboard_obj,
        "pegboard_hooks": hooks_obj,
        "pegboard_tools": pegboard_tools,
        "screw_bin": screw_bin_info["root"],
        "screw_bin_info": screw_bin_info,
        "vacuum_chamber": chamber_obj,
        "vacuum_ports": ports_obj,
        "stage1": {
            "desk": desk_obj,
            "cutting_mat": cutting_mat_obj,
            "rear_wall": wall_obj,
            "floor": floor_obj,
            "pegboard": pegboard_obj,
            "pegboard_hooks": hooks_obj,
            "tools": pegboard_tools,
            "screw_bin": screw_bin_info,
            "lights": stage1_lights,
        },
        "stage2": {
            "chamber": chamber_obj,
            "vacuum_ports": ports_obj,
            "lights": stage2_lights,
        },
        "lights": {
            "stage1_desk_key": stage1_lights["desk_key"],
            "stage1_window_fill": stage1_lights["window_fill"],
            "stage1_rim_kicker": stage1_lights["rim_kicker"],
            "stage2_overhead_grazing": stage2_lights["overhead_grazing"],
            "stage2_cool_rim": stage2_lights["cool_rim"],
            "stage2_plasma_flash": stage2_lights["plasma_flash"],
        },
    }
