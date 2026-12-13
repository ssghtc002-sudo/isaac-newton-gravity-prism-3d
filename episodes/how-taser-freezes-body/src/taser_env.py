"""taser_env.py — Mode B Clean Clinical Ballistics Lab & Staged Crash Mat (100% Ray-Clear, <= 340 lines).

Exports `build_environment(col, mats, local_roots)` assembling:
  - 4K 32-bit `hospital_room_2` HDRI (`strength=1.1`, Mode B `p50=0.62-0.72, p05>=0.28`)
  - Overhead `6000 K` sterile softbox key panels, powder-blue clinical bounce, `8000 K` rim, & macro catchlight
  - Clean tiled clinical ballistics lab floor (`Tiles107`) + flush aluminum distance-lane markers
  - Crisp architectural backdrop walls (`floor_tiles_02`) with double-glazed glass observation strip & lit rear bay
  - Real staged `gym_crash_mat.glb` squarely under the dummy's backward statue fall (`MAT_CENTER`, `MAT_TOP_Z=0.215`)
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
_EP_ROOT = _EP_SRC.parent
_ASSETS_DIR = _EP_ROOT / "assets"
_REPO_SRC = _EP_ROOT.parent.parent / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import taser_contract as C  # noqa: E402


def _world_bbox(root_obj: Any) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    mn, mx = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    found = False
    for obj in (root_obj, *getattr(root_obj, "children_recursive", ())):
        if obj.type == "MESH" and not obj.hide_render:
            for corner in obj.bound_box:
                w = obj.matrix_world @ Vector(corner)
                mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
                mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
                found = True
    if not found:
        p = root_obj.matrix_world.translation
        return p - Vector((0.02, 0.02, 0.02)), p + Vector((0.02, 0.02, 0.02))
    return mn, mx


def _link_box(
    col: Any, name: str, center: tuple[float, float, float], dims: tuple[float, float, float],
    mat: Any, bevel_m: float = 0.004, cast_shadow: bool = True,
) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    if bevel_m > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=float(bevel_m), segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = Vector(center)
    obj.visible_shadow = cast_shadow
    col.objects.link(obj)
    return obj


def _build_world_hdri() -> Any:
    """Mode B 4K `hospital_room_2` 32-bit `.exr` HDRI with glossy-ray attenuation (ZERO ceiling mirror-bars on wet organs!)."""
    hdri_id = C.ASSET_IDS.get("hdri_lab", "hospital_room_2")
    cached_exr = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{hdri_id}_4k.exr"
    override = cached_exr if cached_exr.is_file() and cached_exr.stat().st_size > 0 else None
    try:
        world = cc0.apply_hdri_world(
            asset_id=hdri_id, res="4k", strength=1.1, rot_z_deg=18.0,
            camera_bg_linear=None, exr_path_override=override,
        )
    except Exception:  # noqa: BLE001
        world = cc0.apply_hdri_world(asset_id=hdri_id, res="2k", strength=1.1, rot_z_deg=18.0)
    if world and world.use_nodes:
        nt = world.node_tree
        out_w = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
        bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
        if out_w and bg and bg.inputs["Color"].is_linked:
            src_col = bg.inputs["Color"].links[0].from_socket
            bg_g = nt.nodes.new("ShaderNodeBackground")
            bg_g.inputs["Strength"].default_value = 0.22
            nt.links.new(src_col, bg_g.inputs["Color"])
            lp = nt.nodes.new("ShaderNodeLightPath")
            mx = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs["Fac"])
            nt.links.new(bg.outputs["Background"], mx.inputs[1])
            nt.links.new(bg_g.outputs["Background"], mx.inputs[2])
            for lk in list(out_w.inputs["Surface"].links):
                nt.links.remove(lk)
            nt.links.new(mx.outputs["Shader"], out_w.inputs["Surface"])
    return world


def _new_simple_mat(name: str) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _build_env_aux_materials() -> dict[str, Any]:
    """Architectural glass (shadow-bypassed), brushed aluminum mullions, ceiling softbox glow, & mat piping."""
    out: dict[str, Any] = {}

    # 1. Double-glazed observation window glass with mandatory Shadow Ray -> Transparent bypass
    m_gl, nt_g, bsdf_g, o_g = _new_simple_mat("Mat_Env_ObsGlass")
    bsdf_g.inputs["Base Color"].default_value = (0.86, 0.94, 0.98, 1.0)
    bsdf_g.inputs["Roughness"].default_value = 0.03
    bsdf_g.inputs["IOR"].default_value = 1.50
    tr_key = "Transmission Weight" if "Transmission Weight" in bsdf_g.inputs else "Transmission"
    bsdf_g.inputs[tr_key].default_value = 0.88
    lp = nt_g.nodes.new("ShaderNodeLightPath")
    tr = nt_g.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt_g.nodes.new("ShaderNodeMixShader")
    nt_g.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt_g.links.new(bsdf_g.outputs["BSDF"], mx.inputs[1])
    nt_g.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt_g.links.new(mx.outputs["Shader"], o_g.inputs["Surface"])
    out["obs_glass"] = m_gl

    # 2. Brushed anodized lab aluminum (mullions, baseboard, firing-lane distance strips)
    m_al, _, bsdf_a, _ = _new_simple_mat("Mat_Env_LabAluminum")
    bsdf_a.inputs["Base Color"].default_value = (0.64, 0.68, 0.74, 1.0)
    bsdf_a.inputs["Metallic"].default_value = 0.90
    bsdf_a.inputs["Roughness"].default_value = 0.26
    if "Anisotropic" in bsdf_a.inputs:
        bsdf_a.inputs["Anisotropic"].default_value = 0.45
    out["aluminum"] = m_al

    # 3. Overhead 6000 K clinical LED softbox diffuser panel
    m_led, _, bsdf_l, _ = _new_simple_mat("Mat_Env_SoftboxPanel6000K")
    bsdf_l.inputs["Base Color"].default_value = (0.96, 0.98, 1.00, 1.0)
    bsdf_l.inputs["Roughness"].default_value = 0.25
    bsdf_l.inputs["Emission Color"].default_value = (0.94, 0.97, 1.00, 1.0)
    bsdf_l.inputs["Emission Strength"].default_value = 6.2
    out["softbox_panel"] = m_led

    # 4. Pale powder-blue rear observation corridor wall behind glass strip
    m_cor, _, bsdf_c, _ = _new_simple_mat("Mat_Env_ObsCorridorWall")
    bsdf_c.inputs["Base Color"].default_value = (0.64, 0.77, 0.88, 1.0)
    bsdf_c.inputs["Roughness"].default_value = 0.58
    out["corridor_wall"] = m_cor

    # 5. Dark navy heavy stitched seam piping for `gym_crash_mat.glb`
    m_pip, _, bsdf_p, _ = _new_simple_mat("Mat_Env_CrashMatPiping")
    bsdf_p.inputs["Base Color"].default_value = (0.014, 0.042, 0.145, 1.0)
    bsdf_p.inputs["Roughness"].default_value = 0.48
    if "Specular Tint" in bsdf_p.inputs and bsdf_p.inputs["Specular Tint"].type == "RGBA":
        bsdf_p.inputs["Specular Tint"].default_value = (0.06, 0.10, 0.22, 1.0)
    if "Sheen Tint" in bsdf_p.inputs and bsdf_p.inputs["Sheen Tint"].type == "RGBA":
        bsdf_p.inputs["Sheen Tint"].default_value = (0.03, 0.05, 0.12, 1.0)
    out["mat_piping"] = m_pip

    # 6. Dark glossy clinical telemetry display with subtle cyan/emerald oscilloscope waveform trace
    m_sc, nt_s, bsdf_s, _ = _new_simple_mat("Mat_Env_TelemetryScreen")
    bsdf_s.inputs["Base Color"].default_value = (0.008, 0.013, 0.020, 1.0)
    bsdf_s.inputs["Roughness"].default_value = 0.08
    if "Coat Weight" in bsdf_s.inputs: bsdf_s.inputs["Coat Weight"].default_value = 0.65
    if "Coat Roughness" in bsdf_s.inputs: bsdf_s.inputs["Coat Roughness"].default_value = 0.04
    tc = nt_s.nodes.new("ShaderNodeTexCoord")
    sep = nt_s.nodes.new("ShaderNodeSeparateXYZ"); nt_s.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    wv = nt_s.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "Y"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 4.2, 2.8
    nt_s.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    # Create thin horizontal waveform trace around monitor center Z + faint telemetry grid
    sub_z = nt_s.nodes.new("ShaderNodeMath"); sub_z.operation = "SUBTRACT"
    nt_s.links.new(sep.outputs["Z"], sub_z.inputs[0])
    sc_w = nt_s.nodes.new("ShaderNodeMapRange"); sc_w.inputs["From Min"].default_value, sc_w.inputs["From Max"].default_value = 0.0, 1.0
    sc_w.inputs["To Min"].default_value, sc_w.inputs["To Max"].default_value = -0.06, 0.06
    nt_s.links.new(wv.outputs["Fac"], sc_w.inputs["Value"]); nt_s.links.new(sc_w.outputs["Result"], sub_z.inputs[1])
    ab_z = nt_s.nodes.new("ShaderNodeMath"); ab_z.operation = "ABSOLUTE"; nt_s.links.new(sub_z.outputs["Value"], ab_z.inputs[0])
    tr_line = nt_s.nodes.new("ShaderNodeMapRange"); tr_line.clamp = True; tr_line.interpolation_type = "SMOOTHSTEP"
    tr_line.inputs["From Min"].default_value, tr_line.inputs["From Max"].default_value = 0.0, 0.012
    tr_line.inputs["To Min"].default_value, tr_line.inputs["To Max"].default_value = 0.72, 0.03
    nt_s.links.new(ab_z.outputs["Value"], tr_line.inputs["Value"])
    bsdf_s.inputs["Emission Color"].default_value = (0.06, 0.76, 0.92, 1.0)
    nt_s.links.new(tr_line.outputs["Result"], bsdf_s.inputs["Emission Strength"])
    out["telemetry_screen"] = m_sc
    return out


def _build_lab_architecture(col: Any, mats: dict[str, Any], aux: dict[str, Any]) -> dict[str, Any]:
    """Mode B clinical ballistics lab: tiled floor, walls, glass observation strip, lit corridor, ceiling softboxes."""
    objs: dict[str, Any] = {}
    fl_z = C.LAB_FLOOR_Z

    # 1. Clean tiled clinical ballistics lab floor (`Tiles107`, top exact `Z = 0.0`)
    objs["floor"] = _link_box(col, "Env_LabFloor", (0.20, 2.50, fl_z - 0.06), (13.0, 15.0, 0.12), mats["lab_floor"], 0.004)

    # Flush brushed-aluminum ballistics lane markers at firing station (Y=0.0) and dummy line (Y=2.40)
    objs["lane_strip_0"] = _link_box(col, "Env_LaneStrip_Firing", (0.0, 0.0, fl_z + 0.0012), (2.20, 0.032, 0.0024), aux["aluminum"], 0.0005, False)
    objs["lane_strip_1"] = _link_box(col, "Env_LaneStrip_Target", (0.0, C.DUMMY_STAND_Y, fl_z + 0.0012), (2.20, 0.032, 0.0024), aux["aluminum"], 0.0005, False)

    # 2. Main +X clinical backdrop wall (`X = +3.20 m`) with framed observation glass strip (`Z = 1.12..2.42 m`)
    wx = 3.20
    objs["wall_x_lower"] = _link_box(col, "Env_LabWall_X_Lower", (wx, 2.50, 0.56), (0.18, 15.0, 1.12), mats["lab_wall"], 0.004)
    objs["wall_x_upper"] = _link_box(col, "Env_LabWall_X_Upper", (wx, 2.50, 3.28), (0.18, 15.0, 1.72), mats["lab_wall"], 0.004)
    objs["wall_x_pillar_n"] = _link_box(col, "Env_LabWall_X_PillarNegY", (wx, -3.30, 1.77), (0.18, 3.40, 1.32), mats["lab_wall"], 0.004)
    objs["wall_x_pillar_p"] = _link_box(col, "Env_LabWall_X_PillarPosY", (wx, 8.40, 1.77), (0.18, 3.20, 1.32), mats["lab_wall"], 0.004)

    # Brushed aluminum window sill, header, baseboard, and clean vertical mullions
    objs["win_sill"] = _link_box(col, "Env_ObsWindow_Sill", (wx - 0.05, 2.60, 1.125), (0.22, 8.50, 0.045), aux["aluminum"], 0.003)
    objs["win_head"] = _link_box(col, "Env_ObsWindow_Head", (wx - 0.05, 2.60, 2.415), (0.22, 8.50, 0.045), aux["aluminum"], 0.003)
    objs["baseboard_x"] = _link_box(col, "Env_Baseboard_X", (wx - 0.10, 2.50, 0.055), (0.025, 14.8, 0.11), aux["aluminum"], 0.002)
    mullions = [
        _link_box(col, f"Env_ObsMullion_{i:02d}", (wx - 0.02, my, 1.77), (0.07, 0.055, 1.28), aux["aluminum"], 0.002)
        for i, my in enumerate((-1.55, 0.52, 2.60, 4.68, 6.75), start=1)
    ]
    objs["mullions"] = mullions

    # Shadow-bypassed observation glass pane (`Y = -1.6..+6.8 m`, `Z = 1.14..2.40 m`)
    objs["obs_glass"] = _link_box(col, "Env_ObsGlassStrip", (wx, 2.60, 1.77), (0.016, 8.40, 1.26), aux["obs_glass"], 0.0, cast_shadow=False)

    # Clean brightly-lit observation corridor bay behind glass (`X = 3.30..5.35 m`)
    objs["corridor_back"] = _link_box(col, "Env_ObsCorridor_Back", (5.35, 2.60, 2.00), (0.16, 12.0, 4.20), aux["corridor_wall"], 0.0)
    objs["corridor_floor"] = _link_box(col, "Env_ObsCorridor_Floor", (4.35, 2.60, -0.04), (2.20, 12.0, 0.08), mats["lab_floor"], 0.0)
    cl_strip = _link_box(col, "Env_ObsCorridor_LightStrip", (4.35, 2.60, 3.25), (1.10, 8.20, 0.04), aux["softbox_panel"], 0.0, cast_shadow=False)
    cl_strip.visible_glossy = cl_strip.visible_transmission = False
    objs["corridor_light"] = cl_strip
    objs["corridor_counter"] = _link_box(col, "Env_ObsCorridor_Counter", (4.92, 2.60, 0.88), (0.68, 7.60, 0.06), aux["aluminum"], 0.004, False)
    objs["corridor_pilasters"] = [_link_box(col, f"Env_ObsCorridor_Pilaster_{i:02d}", (5.22, py, 1.95), (0.14, 0.20, 3.90), aux["aluminum"], 0.004, False) for i, py in enumerate((-0.45, 1.55, 3.60, 5.65), start=1)]
    objs["corridor_monitors"] = [_link_box(col, f"Env_ObsCorridor_MonFrame_{i:02d}", (5.23, my, 1.72), (0.06, 0.96, 0.56), aux["mat_piping"], 0.004, False) for i, my in enumerate((0.55, 2.58, 4.62), start=1)] + [_link_box(col, f"Env_ObsCorridor_MonScreen_{i:02d}", (5.19, my, 1.72), (0.012, 0.88, 0.48), aux["telemetry_screen"], 0.0, False) for i, my in enumerate((0.55, 2.58, 4.62), start=1)]

    # 3. Darker architectural +Y end wall with brushed-aluminum wainscot & pilasters (visible in 0315; 0045/0165 100% untouched!)
    w_rear = mats.get("lab_wall_rear", mats["lab_wall"])
    objs["wall_pos_y"] = _link_box(col, "Env_LabWall_PosY", (-1.10, 8.20, 2.10), (9.20, 0.20, 4.20), w_rear, 0.004)
    objs["baseboard_py"] = _link_box(col, "Env_Baseboard_PosY", (-1.10, 8.09, 0.065), (9.00, 0.030, 0.13), aux["aluminum"], 0.002)
    objs["wainscot_py"] = _link_box(col, "Env_WainscotRail_PosY", (-1.10, 8.08, 1.12), (9.00, 0.035, 0.055), aux["aluminum"], 0.002, False)
    objs["rear_pilasters"] = [_link_box(col, f"Env_RearPilaster_{i:02d}", (px, 8.07, 2.05), (0.14, 0.06, 4.00), aux["aluminum"], 0.003, False) for i, px in enumerate((-1.40, 0.35, 2.10), start=1)]
    objs["wall_neg_y"] = _link_box(col, "Env_LabWall_NegY", (-1.10, -3.80, 2.10), (9.20, 0.20, 4.20), mats["lab_wall"], 0.004)

    # 4. Clean clinical ceiling + recessed 6000 K LED softbox panels (`visible_glossy=visible_transmission=False`)
    objs["ceiling"] = _link_box(col, "Env_LabCeiling", (-0.80, 2.20, 3.82), (9.60, 13.0, 0.16), mats["lab_wall"], 0.0, cast_shadow=False)
    panels = []
    for idx, py in enumerate((0.20, 2.40, 4.60), start=1):
        panels.append(_link_box(col, f"Env_CeilingSoftboxBezel_{idx:02d}", (0.10, py, 3.71), (1.88, 1.28, 0.05), aux["aluminum"], 0.003, False))
        diff = _link_box(col, f"Env_CeilingSoftboxDiffuser_{idx:02d}", (0.10, py, 3.68), (1.76, 1.16, 0.02), aux["softbox_panel"], 0.0, False)
        diff.visible_glossy = diff.visible_transmission = False
        panels.append(diff)
    objs["ceiling_panels"] = panels
    return objs


def _stage_crash_mat(col: Any, mats: dict[str, Any], aux: dict[str, Any]) -> Any:
    """Import real `gym_crash_mat.glb` + add stitched vinyl perimeter & fold-panel welt seams (`Z=0..0.215`)."""
    mat_path = _ASSETS_DIR / "gym_crash_mat.glb"
    if mat_path.is_file():
        root = cc0.import_3d_asset(mat_path, root_name="Env_GymCrashMat", collection=col, ground_z0=True)
        root.rotation_mode, root.rotation_euler = "XYZ", Euler((0.0, 0.0, math.pi * 0.5), "XYZ")
        mn, mx = _world_bbox(root)
        sz = C.MAT_TOP_Z / max(mx.z - mn.z, 1e-4)
        if abs(sz - 1.0) > 0.015: root.scale = (root.scale.x, root.scale.y, root.scale.z * sz)
        mn, mx = _world_bbox(root)
        root.location.x += C.MAT_CENTER[0] - 0.5 * (mn.x + mx.x)
        root.location.y += C.MAT_CENTER[1] - 0.5 * (mn.y + mx.y)
        root.location.z += C.LAB_FLOOR_Z - mn.z
        bpy.context.view_layer.update()
        for obj in (root, *getattr(root, "children_recursive", ())):
            if obj.type != "MESH" or obj.data is None: continue
            me = obj.data
            if len(me.materials) == 0: me.materials.append(mats["mat_blue"])
            else:
                for idx, slot in enumerate(obj.material_slots):
                    me.materials[idx] = aux["mat_piping"] if ("piping" in (slot.name or "").lower() or "seam" in (slot.name or "").lower()) else mats["mat_blue"]
        mn, mx = _world_bbox(root)
        cx, cy, sx_m, sy_m = 0.5 * (mn.x + mx.x), 0.5 * (mn.y + mx.y), mx.x - mn.x, mx.y - mn.y
        zt = mx.z - 0.002
        for sn, sc, sd in (
            ("MatSeam_FoldMid", (cx, cy, zt), (sx_m - 0.04, 0.014, 0.006)),
            ("MatSeam_EdgeL", (mn.x + 0.018, cy, zt), (0.014, sy_m - 0.03, 0.008)),
            ("MatSeam_EdgeR", (mx.x - 0.018, cy, zt), (0.014, sy_m - 0.03, 0.008)),
            ("MatSeam_EdgeF", (cx, mn.y + 0.018, zt), (sx_m - 0.03, 0.014, 0.008)),
            ("MatSeam_EdgeB", (cx, mx.y - 0.018, zt), (sx_m - 0.03, 0.014, 0.008)),
        ):
            _link_box(col, sn, sc, sd, aux["mat_piping"], 0.0025, cast_shadow=False)
        return root
    return _link_box(col, "Env_GymCrashMat_Fallback", (C.MAT_CENTER[0], C.MAT_CENTER[1], 0.5 * C.MAT_TOP_Z), (1.60, 2.00, C.MAT_TOP_Z), mats["mat_blue"], 0.03)


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float,
    size_y: float | None = None, shape: str = "RECTANGLE", spread_deg: float = 98.0,
    specular_factor: float = 0.45, diffuse_factor: float = 1.0, allow_glossy: bool = False,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, shape, float(size)
    if shape == "RECTANGLE" and size_y is not None: ld.size_y = float(size_y)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(specular_factor)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diffuse_factor)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_transmission = False, bool(allow_glossy), False
    col.objects.link(obj)
    return obj


def _build_clinical_lights(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Mode B Clinical Lab lighting: 0045/0165 100% locked; sculpted rim/key contrast in 0315 & 1595 + dart metallic glint."""
    c_6000k, c_powder_blue, c_8000k_rim = (0.94, 0.97, 1.00), (0.56, 0.76, 0.96), (0.74, 0.87, 1.00)
    lights = {
        "softbox_taser": _create_area_light(col, "Light_Softbox6000K_Taser", (-0.15, 0.25, 3.40), (0.0, 0.20, 1.32), 260.0, c_6000k, 1.80, 2.20, "RECTANGLE", 96.0, 0.55),
        "softbox_dummy": _create_area_light(col, "Light_Softbox6000K_Dummy", (-0.10, 2.75, 3.40), (0.0, 2.65, 1.10), 255.0, c_6000k, 2.10, 2.80, "RECTANGLE", 104.0, 0.28),
        "bounce_taser": _create_area_light(col, "Light_PowderBlue_Bounce_Taser", (-1.65, -0.35, 0.78), (0.0, 0.20, 1.32), 90.0, c_powder_blue, 1.60, 1.30, "RECTANGLE", 112.0, 0.22),
        "bounce_dummy": _create_area_light(col, "Light_PowderBlue_Bounce_Dummy", (-2.25, 2.45, 0.72), (0.0, 2.65, 1.15), 118.0, c_powder_blue, 2.20, 1.60, "RECTANGLE", 115.0, 0.18),
        "clinical_rim": _create_area_light(col, "Light_ClinicalRim_8000K", (1.85, 1.55, 2.65), (0.0, 1.45, 1.25), 135.0, c_8000k_rim, 1.80, 2.60, "RECTANGLE", 92.0, 0.30),
        "macro_catchlight": _create_area_light(col, "Light_Macro_Catchlight", (-0.56, 1.48, 1.94), (0.0, 2.34, 1.67), 14.0, (0.98, 0.99, 1.00), 0.22, None, "DISK", 42.0, 0.55, 0.08, allow_glossy=True),
        "dart_glint": _create_area_light(col, "Light_Dart_Glint315", (-0.42, 1.35, 1.68), (0.0, 1.60, 1.27), 0.0, (1.00, 0.98, 0.94), 0.18, None, "DISK", 36.0, 1.40, 0.04, allow_glossy=True),
    }
    def _key_e(lobj: Any, pairs: tuple[tuple[int, float], ...]) -> None:
        for f, e in pairs: lobj.data.energy = float(e); lobj.data.keyframe_insert("energy", frame=f)
    _key_e(lights["softbox_dummy"], ((1, 255.0), (200, 255.0), (260, 178.0), (448, 178.0), (464, 170.0), (740, 170.0), (760, 145.0), (1394, 145.0), (1412, 165.0), (1608, 165.0), (1636, 210.0), (C.TOTAL_FRAMES, 210.0)))
    _key_e(lights["bounce_dummy"], ((1, 118.0), (200, 118.0), (260, 56.0), (740, 56.0), (760, 62.0), (1394, 62.0), (1412, 62.0), (C.TOTAL_FRAMES, 62.0)))
    _key_e(lights["clinical_rim"], ((1, 135.0), (200, 135.0), (260, 172.0), (740, 172.0), (760, 72.0), (1394, 72.0), (1412, 168.0), (C.TOTAL_FRAMES, 168.0)))
    _key_e(lights["macro_catchlight"], ((1, 14.0), (736, 14.0), (748, 0.0), (1402, 0.0), (1414, 12.0), (C.TOTAL_FRAMES, 12.0)))
    _key_e(lights["dart_glint"], ((1, 0.0), (275, 0.0), (295, 36.0), (345, 36.0), (370, 0.0), (C.TOTAL_FRAMES, 0.0)))
    if (fl_mat := mats.get("lab_floor")) and fl_mat.use_nodes and (ft_n := fl_mat.node_tree.nodes.get("FloorTone")) is not None:
        for f, v in ((1, 1.0), (200, 1.0), (250, 0.66), (C.TOTAL_FRAMES, 0.66)):
            ft_n.outputs[0].default_value = float(v); ft_n.outputs[0].keyframe_insert("default_value", frame=f)
    return lights


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode B Clinical Ballistics Lab, 4K `hospital_room_2` HDRI, architectural room depth & stitched crash mat."""
    _ = local_roots
    world, aux_mats = _build_world_hdri(), _build_env_aux_materials()
    arch, crash_mat, lights = _build_lab_architecture(col, mats, aux_mats), _stage_crash_mat(col, mats, aux_mats), _build_clinical_lights(col, mats)
    print("[Env] Mode B Clinical Ballistics Lab ready: glossy-safe HDRI + architectural room depth + stitched crash mat", flush=True)
    return {"world": world, "lights": lights, "aux_mats": aux_mats, "architecture": arch, "crash_mat": crash_mat}


build_environment_and_lighting = build_environment
