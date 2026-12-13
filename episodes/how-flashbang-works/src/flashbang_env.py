"""flashbang_env.py — Episode #12 Mode D Dark Concrete Tactical Breach Room & Dynamic Lighting (<= 340 lines).

Exports `build_environment(col, mats, local_roots)` assembling:
  - 4K 32-bit `studio_small_09` HDRI (`strength=0.35`) + deep blue-charcoal `sRGB (6,9,20)` shadow mood
  - Reinforced dusty concrete floor (`concrete_floor_worn_001`) + cracked concrete walls, ceiling & beams
  - Real staged `breach_metal_door_frame.glb`, `bunker_caged_lamp.glb`, `breach_work_lamp.glb`,
    `tactical_military_crate.glb`, `tactical_ammo_box.glb`, and quilted tactical crash mat (`top_z=0.180m`)
  - 2200K caged overhead & raking floor searchlight practicals + synced M84 flash burst (100% ray-clear!)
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
import flashbang_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _world_bbox(root_obj: Any) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    mn, mx, found = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9)), False
    for obj in (root_obj, *getattr(root_obj, "children_recursive", ())):
        if obj.type == "MESH" and not obj.hide_render:
            for corner in obj.bound_box:
                w = obj.matrix_world @ Vector(corner)
                mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
                mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z); found = True
    if not found:
        p = root_obj.matrix_world.translation
        return p - Vector((0.02, 0.02, 0.02)), p + Vector((0.02, 0.02, 0.02))
    return mn, mx


def _place_prop(root_obj: Any, center_xy: tuple[float, float], z_surface: float, align_top: bool = False, yaw_deg: float = 0.0, scale_mul: float = 1.0) -> tuple[Vector, Vector]:
    if abs(scale_mul - 1.0) > 1e-5: root_obj.scale = tuple(s * scale_mul for s in root_obj.scale)
    root_obj.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    mn, mx = _world_bbox(root_obj)
    root_obj.location.x += center_xy[0] - 0.5 * (mn.x + mx.x)
    root_obj.location.y += center_xy[1] - 0.5 * (mn.y + mx.y)
    root_obj.location.z += (z_surface - mx.z) if align_top else (z_surface - mn.z)
    return _world_bbox(root_obj)


def _link_bmesh(col: Any, name: str, bm: Any, mat: Any, smooth: bool = False, cast_shadow: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.visible_shadow = cast_shadow; col.objects.link(obj); return obj


def _make_box(col: Any, name: str, center: tuple[float, float, float], dims: tuple[float, float, float], mat: Any, bevel: float = 0.008, segs: int = 2, cast_shadow: bool = True) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    if bevel > 1e-5: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES")
    obj = _link_bmesh(col, name, bm, mat, smooth=False, cast_shadow=cast_shadow); obj.location = Vector(center); return obj


def _build_world_hdri() -> Any:
    """Mode D 4K `studio_small_09` HDRI (`strength=0.85`) + deep blue-charcoal `sRGB (6,9,20)` BG."""
    hdri_id = C.ASSET_IDS.get("hdri_breach", "studio_small_09")
    cached_exr = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{hdri_id}_4k.exr"
    override = cached_exr if cached_exr.is_file() and cached_exr.stat().st_size > 0 else None
    bg_lin = (0.0018, 0.0027, 0.0070)
    try:
        return cc0.apply_hdri_world(asset_id=hdri_id, res="4k", strength=0.85, rot_z_deg=26.0, camera_bg_linear=bg_lin, camera_bg_strength=0.65, exr_path_override=override)
    except Exception:  # noqa: BLE001
        return cc0.apply_hdri_world(asset_id=hdri_id, res="2k", strength=0.85, rot_z_deg=26.0, camera_bg_linear=bg_lin, camera_bg_strength=0.65)


def _patch_lamp_emissive(root_obj: Any, slot_substr: str, color: tuple[float, float, float, float], strength: float) -> None:
    """Give staged practical lamp bulbs/lenses warm 2200K emissive glow without blocking light."""
    em_mat = bpy.data.materials.new(f"Mat_LampGlow_{root_obj.name}"); em_mat.use_nodes = True; nt = em_mat.node_tree; nt.nodes.clear()
    out, em, lp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value, tr.inputs["Color"].default_value = color, float(strength), (1.0, 1.0, 1.0, 1.0)
    for a, b in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (em.outputs["Emission"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    for obj in (root_obj, *getattr(root_obj, "children_recursive", ())):
        if obj.type != "MESH" or obj.data is None: continue
        for idx, slot in enumerate(obj.material_slots):
            if slot_substr in (slot.name or "").lower(): obj.data.materials[idx] = em_mat
            elif slot.material and slot.material.use_nodes and slot.material.node_tree:
                for node in slot.material.node_tree.nodes:
                    if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                        if node.inputs["Emission Strength"].is_linked or node.inputs["Emission Strength"].default_value > 0.0:
                            node.inputs["Emission Strength"].default_value = max(6.0, float(strength) * 0.45)
                            if "Emission Color" in node.inputs and not node.inputs["Emission Color"].is_linked: node.inputs["Emission Color"].default_value = color


def _build_breach_room_shell(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Reinforced concrete breach room (`X=-3.2..+3.2, Y=-2.2..+4.2, Z=0..3.1`), -Y open for HDRI IBL."""
    m_fl, m_wl, m_st = mats["concrete_floor"], mats["concrete_wall"], mats["m84_steel"]
    shell: dict[str, Any] = {
        "floor": _make_box(col, "Env_ConcreteFloor", (0.0, 1.0, -0.075), (7.2, 7.2, 0.15), m_fl, bevel=0.004),
        "wall_back": _make_box(col, "Env_ConcreteWall_Back", (0.0, 4.30, 1.55), (6.8, 0.20, 3.20), m_wl, bevel=0.006),
        "wall_left": _make_box(col, "Env_ConcreteWall_Left", (-3.30, 1.0, 1.55), (0.20, 6.8, 3.20), m_wl, bevel=0.006),
        "wall_right": _make_box(col, "Env_ConcreteWall_Right", (3.30, 1.0, 1.55), (0.20, 6.8, 3.20), m_wl, bevel=0.006),
        "ceiling": _make_box(col, "Env_ConcreteCeiling", (0.0, 1.0, 3.20), (6.8, 6.8, 0.20), m_wl, bevel=0.006),
    }
    beams: list[Any] = [_make_box(col, f"Env_CeilingBeam_{i:02d}", (0.0, by, 3.01), (6.40, 0.22, 0.18), m_wl, bevel=0.008) for i, by in enumerate((0.55, 2.15, 3.65), 1)]
    beams += [_make_box(col, f"Env_WallPilaster_{i:02d}", (px, py, 1.55), (0.18, 0.26, 3.10), m_wl, bevel=0.008) for i, (px, py) in enumerate(((-3.12, 0.85), (-3.12, 2.80), (3.12, 0.85), (3.12, 2.80)), 1)]
    beams += [
        _make_box(col, "Env_SteelCurb_Back", (0.0, 4.17, 0.06), (6.40, 0.06, 0.12), m_st, bevel=0.004),
        _make_box(col, "Env_SteelCurb_Left", (-3.17, 1.0, 0.06), (0.06, 6.40, 0.12), m_st, bevel=0.004),
        _make_box(col, "Env_SteelCurb_Right", (3.17, 1.0, 0.06), (0.06, 6.40, 0.12), m_st, bevel=0.004),
    ]
    shell["structure"] = beams
    return shell


def _make_quilted_mat_section(
    col: Any, name: str, cx: float, cy: float, w: float, ln: float, h: float,
    mat: Any, dimple_xy: tuple[float, float] = (0.03, 2.70),
) -> Any:
    """Softly pillowed/crowned quilted foam mat section with subtle torso compression dimple."""
    bm, nx, ny = bmesh.new(), 24, 14
    top_g: list[list[Any]] = []
    bot_g: list[list[Any]] = []
    for iy in range(ny + 1):
        v = iy / ny; y = cy + (v - 0.5) * ln; sy = math.sin(math.pi * v)
        t_row, b_row = [], []
        for ix in range(nx + 1):
            u = ix / nx; x = cx + (u - 0.5) * w; sx = math.sin(math.pi * u)
            crown = 0.006 * ((sx * sy) ** 0.55) - 0.003 * (1.0 - min(sx, sy))
            dx, dy = x - dimple_xy[0], y - dimple_xy[1]
            dimple = -0.009 * math.exp(-(dx * dx / 0.085 + dy * dy / 0.16))
            z_top = h + crown + dimple
            t_row.append(bm.verts.new((x, y, z_top)))
            b_row.append(bm.verts.new((x, y, 0.0)))
        top_g.append(t_row); bot_g.append(b_row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]))
            bm.faces.new((bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1]))
    for ix in range(nx):
        bm.faces.new((bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1], top_g[0][ix]))
        bm.faces.new((top_g[ny][ix], top_g[ny][ix + 1], bot_g[ny][ix + 1], bot_g[ny][ix]))
    for iy in range(ny):
        bm.faces.new((top_g[iy][0], bot_g[iy][0], bot_g[iy + 1][0], top_g[iy + 1][0]))
        bm.faces.new((bot_g[iy][nx], top_g[iy][nx], top_g[iy + 1][nx], bot_g[iy + 1][nx]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    obj = _link_bmesh(col, name, bm, mat, smooth=True, cast_shadow=True)
    mod_b = obj.modifiers.new("Bevel", "BEVEL")
    mod_b.width, mod_b.segments, mod_b.limit_method, mod_b.angle_limit = 0.010, 3, "ANGLE", math.radians(38.0)
    mod_e = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod_e.use_edge_angle, mod_e.split_angle = True, math.radians(38.0)
    return obj


def _build_tactical_drop_mat(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Single continuous sleek dark tactical crash mat (`top_z = 0.085m`) + wall stencil."""
    h, cx, cy = C.MAT_TOP_Z, C.MAT_CENTER[0], 2.860
    mat_vinyl = mats.get("crash_mat", mats["boot_leather"])
    body = _make_quilted_mat_section(col, "Env_TacticalCrashMat_Main", cx, cy, 1.56, 1.94, h, mat_vinyl)
    trim: list[Any] = [
        _make_box(col, f"Env_CrashMat_Handle_{idx}", (cx + sx, cy, 0.5 * h), (0.018, 0.24, 0.026), mats["bdu_fabric"], bevel=0.004)
        for idx, sx in enumerate((-0.78, 0.78), start=1)
    ]
    # Second in-world 3D branding stencil ("GOYAL S MO / BREACH BAY 04") centered for front-3/4 Beat-4 camera
    curve = bpy.data.curves.new("Env_WallStencil_Font", type="FONT")
    curve.body, curve.align_x, curve.align_y = "GOYAL S MO\nBREACH BAY 04", "CENTER", "CENTER"
    curve.size, curve.space_line, curve.extrude = 0.105, 1.12, 0.004
    tmp = bpy.data.objects.new("Env_WallStencil_Tmp", curve); col.objects.link(tmp); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = "Env_WallStencil_Mesh"; me.materials.append(mats["stencil_brand"])
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.curves.remove(curve)
    st_wall = bpy.data.objects.new("Env_WallStencil_GoyalSMo", me)
    st_wall.location, st_wall.rotation_euler, st_wall.visible_shadow = (-0.46, 4.19, 1.44), Euler((math.radians(90.0), 0.0, 0.0), "XYZ"), False
    col.objects.link(st_wall)
    return {"mat_body": body, "mat_sections": [body], "mat_trim": trim, "wall_stencil": st_wall}


def _stage_breach_props(col: Any) -> dict[str, Any]:
    """Import & ground real staged `.glb` breach props (right-side crates >= X=1.92m for clear splayed boots)."""
    staged: dict[str, Any] = {}

    door_p = _ASSETS_DIR / "breach_metal_door_frame.glb"
    if door_p.is_file():
        door = cc0.import_3d_asset(door_p, root_name="Env_BreachMetalDoor", collection=col, ground_z0=True)
        _place_prop(door, (1.35, 4.00), C.FLOOR_Z, align_top=False, yaw_deg=0.0)
        staged["breach_door"] = door

    caged_p = _ASSETS_DIR / "bunker_caged_lamp.glb"
    if caged_p.is_file():
        lamp_b = cc0.import_3d_asset(caged_p, root_name="Env_CagedLamp_Breach", collection=col, ground_z0=True)
        _place_prop(lamp_b, (0.15, 1.95), 3.03, align_top=True, yaw_deg=0.0, scale_mul=1.15)
        _patch_lamp_emissive(lamp_b, "bulb", (1.0, 0.54, 0.18, 1.0), 16.0)
        staged["caged_lamp_breach"] = lamp_b

        lamp_h = cc0.import_3d_asset(caged_p, root_name="Env_CagedLamp_Hero", collection=col, ground_z0=True)
        _place_prop(lamp_h, (-0.35, 0.15), 3.03, align_top=True, yaw_deg=90.0, scale_mul=1.05)
        _patch_lamp_emissive(lamp_h, "bulb", (1.0, 0.54, 0.18, 1.0), 14.0)
        staged["caged_lamp_hero"] = lamp_h

    work_p = _ASSETS_DIR / "breach_work_lamp.glb"
    if work_p.is_file():
        wlamp = cc0.import_3d_asset(work_p, root_name="Env_BreachWorkLamp", collection=col, ground_z0=True)
        _place_prop(wlamp, (1.42, 1.18), C.FLOOR_Z, align_top=False, yaw_deg=52.0, scale_mul=1.25)
        _patch_lamp_emissive(wlamp, "glass", (1.0, 0.58, 0.20, 1.0), 22.0)
        staged["work_lamp"] = wlamp

    crate_p = _ASSETS_DIR / "tactical_military_crate.glb"
    crate_a_top_z = C.FLOOR_Z + 0.18
    if crate_p.is_file():
        c_a = cc0.import_3d_asset(crate_p, root_name="Env_MilitaryCrate_Right", collection=col, ground_z0=True)
        _, mx_a = _place_prop(c_a, (2.08, 2.48), C.FLOOR_Z, align_top=False, yaw_deg=-24.0, scale_mul=1.35)
        crate_a_top_z = float(mx_a.z)
        staged["crate_right"] = c_a

        c_b = cc0.import_3d_asset(crate_p, root_name="Env_MilitaryCrate_FarLeft", collection=col, ground_z0=True)
        _place_prop(c_b, (-1.85, 3.18), C.FLOOR_Z, align_top=False, yaw_deg=18.0, scale_mul=1.35)
        staged["crate_left"] = c_b

    ammo_p = _ASSETS_DIR / "tactical_ammo_box.glb"
    if ammo_p.is_file():
        a_top = cc0.import_3d_asset(ammo_p, root_name="Env_AmmoBox_CrateTop", collection=col, ground_z0=True)
        _place_prop(a_top, (1.98, 2.42), crate_a_top_z, align_top=False, yaw_deg=14.0, scale_mul=1.12)
        staged["ammo_box_top"] = a_top

        a_fl = cc0.import_3d_asset(ammo_p, root_name="Env_AmmoBox_Floor", collection=col, ground_z0=True)
        _place_prop(a_fl, (1.92, 3.16), C.FLOOR_Z, align_top=False, yaw_deg=-36.0, scale_mul=1.12)
        staged["ammo_box_floor"] = a_fl

    return staged


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, spread_deg: float = 95.0, spec: float = 0.45, diff: float = 1.0,
) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size = float(energy), color, "DISK", float(size)
    if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    col.objects.link(obj); return obj


def _create_spot_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], spot_deg: float = 68.0, blend: float = 0.45, radius: float = 0.06,
) -> Any:
    ld = bpy.data.lights.new(name, type="SPOT")
    ld.energy, ld.color, ld.shadow_soft_size = float(energy), color, float(radius)
    ld.spot_size, ld.spot_blend = math.radians(spot_deg), float(blend)
    obj, d = bpy.data.objects.new(name, ld), Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    if hasattr(obj, "visible_camera"): obj.visible_camera = False
    col.objects.link(obj); return obj


def _keyframe_light_window(light_obj: Any, on_energy: float, windows: tuple[tuple[int, ...], ...]) -> None:
    ld = light_obj.data
    frames: set[int] = {1, C.TOTAL_FRAMES}
    for w in windows:
        frames.update(f for f in (w[0] - 1, w[0], w[1], w[1] + 1) if 1 <= f <= C.TOTAL_FRAMES)
    for f in sorted(frames):
        mul = 0.0
        for w in windows:
            if w[0] <= f <= w[1]:
                mul = float(w[2]) if len(w) >= 3 else 1.0
                break
        ld.energy = float(on_energy * mul); ld.keyframe_insert("energy", frame=f)
        light_obj.hide_render = light_obj.hide_viewport = (mul <= 0.0)
        light_obj.keyframe_insert("hide_render", frame=f); light_obj.keyframe_insert("hide_viewport", frame=f)
    SA.set_fcurve_interp((ld, light_obj), interp="CONSTANT")


def _build_mode_d_lights(col: Any) -> dict[str, Any]:
    """High-contrast Mode D cinema lighting: hard M84 blast, pinpoint eye glint, dimmed room_wins & warm blast rim."""
    amber_2200k, cool_teal = (1.0, 0.56, 0.20), (0.18, 0.72, 0.96)
    room_wins = ((1, 801, 1.0), (1034, 1110, 0.18), (1315, 1430, 0.20), (1651, C.TOTAL_FRAMES, 1.0))
    lights: dict[str, Any] = {
        "caged_breach": _create_area_light(col, "Light_CagedLamp_Breach", (0.15, 1.95, 2.66), (0.0, 2.15, 0.75), 110.0, amber_2200k, 0.44, 102.0, 0.65),
        "caged_hero": _create_area_light(col, "Light_CagedLamp_Hero", (-0.32, 0.12, 2.66), (0.0, 0.0, 1.05), 88.0, amber_2200k, 0.38, 90.0, 0.80),
        "work_lamp_spot": _create_spot_light(col, "Light_WorkLamp_Raking", (1.28, 1.24, 0.18), (-0.12, 2.05, 0.92), 165.0, (1.0, 0.62, 0.26), 66.0, 0.48, 0.05),
        "cool_shadow_rim": _create_area_light(col, "Light_CoolTeal_ArchRim", (-2.25, 0.95, 1.95), (0.10, 1.45, 1.25), 95.0, cool_teal, 1.45, 110.0, 0.55),
        "hero_macro_key": _create_area_light(col, "Light_Hero_MacroKey", (-0.44, -0.46, 1.38), (0.0, 0.0, 1.05), 78.0, (1.0, 0.86, 0.68), 0.44, 72.0, 0.78),
        "hero_right_fill": _create_area_light(col, "Light_Hero_FrontRightFill", (0.38, -0.42, 1.18), (0.0, 0.0, 1.05), 52.0, (1.0, 0.92, 0.80), 0.38, 70.0, 0.68),
        "hero_cool_rim": _create_area_light(col, "Light_Hero_CoolRim", (0.34, 0.34, 1.28), (0.0, 0.0, 1.05), 72.0, (0.32, 0.78, 1.0), 0.36, 68.0, 0.88),
        "char_blast_rim": _create_area_light(col, "Light_Char_BlastRimKey", (-0.38, 1.10, 1.48), C.CHAR_FACE_POS, 65.0, (1.0, 0.78, 0.42), 0.42, 72.0, 0.65),
        "char_flash_blast": _create_area_light(col, "Light_Char_7MCdBlast", (0.58, 1.00, 1.86), C.CHAR_FACE_POS, 14.0, (1.0, 0.88, 0.72), 0.34, 62.0, 0.55),
        "char_eye_catch": _create_area_light(col, "Light_Char_EyeCatch", (-0.18, 1.42, 1.84), C.CHAR_EYE_R_POS, 12.0, (1.0, 0.98, 0.94), 0.06, 55.0, 1.80, diff=0.0),
        "char_ear_key": _create_area_light(col, "Light_Char_EarProfileKey", (-0.42, 1.38, 1.90), C.CHAR_FACE_POS, 15.0, (1.0, 0.80, 0.58), 0.42, 68.0, 0.45),
        "char_ear_cyan_rim": _create_area_light(col, "Light_Char_EarCyanShock", (-0.44, 2.26, 1.78), C.CHAR_EAR_R_POS, 12.0, (0.14, 0.84, 1.0), 0.28, 52.0, 0.35),
        "beat4_mat_key": _create_area_light(col, "Light_Beat4_MatKey", (-0.52, 2.18, 2.28), (0.14, 2.65, 0.28), 75.0, (1.0, 0.74, 0.44), 0.95, 74.0, 0.28),
        "beat4_cool_rim": _create_area_light(col, "Light_Beat4_CoolRim", (1.45, 3.55, 1.42), (0.05, 2.75, 0.32), 90.0, (0.34, 0.80, 1.0), 0.85, 74.0, 0.42),
        "beat4_m84_fill": _create_area_light(col, "Light_Beat4_M84Fill", (-0.88, 1.48, 0.76), C.M84_BEAT4_POS, 48.0, (1.0, 0.84, 0.64), 0.40, 64.0, 0.55),
    }
    ld_bp = bpy.data.lights.new("Light_M84_BlastPoint", type="POINT")
    ld_bp.color, ld_bp.energy, ld_bp.shadow_soft_size = (1.0, 0.89, 0.66), 0.0, 0.016
    bp_obj = bpy.data.objects.new("Light_M84_BlastPoint", ld_bp); bp_obj.location = (0.0, 0.052, 1.055)
    if hasattr(bp_obj, "visible_camera"): bp_obj.visible_camera = False
    col.objects.link(bp_obj); lights["m84_blast_point"] = bp_obj
    for f, en in ((1, 0.0), (801, 0.0), (803, 340.0), (845, 250.0), (925, 130.0), (1033, 52.0), (1034, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ld_bp.energy = float(en); ld_bp.keyframe_insert("energy", frame=f)
        bp_obj.hide_render = bp_obj.hide_viewport = (en <= 0.0)
        bp_obj.keyframe_insert("hide_render", frame=f); bp_obj.keyframe_insert("hide_viewport", frame=f)

    for k, en in (("caged_breach", 110.0), ("caged_hero", 88.0), ("work_lamp_spot", 165.0), ("cool_shadow_rim", 95.0)):
        _keyframe_light_window(lights[k], en, room_wins)
    for k, en in (("hero_macro_key", 78.0), ("hero_right_fill", 52.0), ("hero_cool_rim", 72.0)):
        _keyframe_light_window(lights[k], en, ((1, 801),))
    _keyframe_light_window(lights["char_blast_rim"], 65.0, ((802, 1033),))
    _keyframe_light_window(lights["char_flash_blast"], 14.0, ((1034, 1110),))
    _keyframe_light_window(lights["char_eye_catch"], 12.0, ((1034, 1110),))
    for k, en in (("char_ear_key", 15.0), ("char_ear_cyan_rim", 12.0)):
        _keyframe_light_window(lights[k], en, ((1315, 1430),))
    for k, en in (("beat4_mat_key", 75.0), ("beat4_cool_rim", 90.0), ("beat4_m84_fill", 48.0)):
        _keyframe_light_window(lights[k], en, ((1651, C.TOTAL_FRAMES),))
    return lights


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble Mode D Dark Concrete Tactical Breach Room, 4K HDRI, real staged props, crash mat & lights."""
    _ = local_roots
    world = _build_world_hdri()
    shell = _build_breach_room_shell(col, mats)
    drop_mat = _build_tactical_drop_mat(col, mats)
    props = _stage_breach_props(col)
    lights = _build_mode_d_lights(col)
    print(f"[Env] Mode D Breach Room ready: 4K studio_small_09 + {len(props)} staged GLBs + crash mat + {len(lights)} lights", flush=True)
    return {"world": world, "shell": shell, "drop_mat": drop_mat, "props": props, "lights": lights}


build_environment_and_lighting = build_environment
