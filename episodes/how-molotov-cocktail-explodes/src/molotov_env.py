"""molotov_env.py — Mode D Navy-Indigo Dusk Proving Yard Environment (Ep #21, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import molotov_contract as C
import molotov_materials as MM

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
VEC3 = tuple[float, float, float]


def _grade_dusk_world_indigo(world: Any) -> None:
    """Grade 4K dusk HDRI into rich deep navy-indigo Mode D twilight contrast."""
    if world is None or not world.use_nodes or world.node_tree is None:
        return
    nt = world.node_tree
    env = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None)
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if env is None or bg is None:
        return
    for lk in list(bg.inputs["Color"].links):
        nt.links.remove(lk)
    gam = nt.nodes.new("ShaderNodeGamma"); gam.inputs["Gamma"].default_value = 1.24
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 1.18, 0.78
    tint = nt.nodes.new("ShaderNodeMix")
    tint.data_type, tint.blend_type, tint.inputs[0].default_value = "RGBA", "MULTIPLY", 0.80
    tint.inputs[7].default_value = (0.24, 0.38, 0.90, 1.0)
    nt.links.new(env.outputs["Color"], gam.inputs["Color"])
    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], tint.inputs[6])
    nt.links.new(tint.outputs[2], bg.inputs["Color"])


def _setup_world() -> Any:
    scene = bpy.context.scene
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(24, int(getattr(scene.cycles, "transparent_max_bounces", 24)))
    for aid in ("qwantani_dusk_2_puresky", "kloppenheim_02_puresky", C.ASSET_IDS["hdri_dusk"]):
        for res in ("4k", "2k"):
            try:
                w = cc0.apply_hdri_world(aid, res=res, strength=0.34, rot_z_deg=118.0)
                _grade_dusk_world_indigo(w)
                return w
            except Exception:  # noqa: BLE001
                continue
    world = scene.world or bpy.data.worlds.new("Molotov_Dusk_Fallback")
    scene.world, world.use_nodes = world, True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.015, 0.035, 0.11, 1.0), 0.34
    return world


def _strip_stray_cameras_lights(root: Any) -> None:
    stack = list(root.children)
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(cur, do_unlink=True)


def _strip_rubble_base_disk(root: Any, z_cut: float = 0.095, outer_r: float = 1.06, outer_z_cut: float = 0.145) -> int:
    """Delete flat circular photogrammetry skirt faces (`z_local < z_cut` / outer rim) so ONLY jagged rubble emerges."""
    removed_total, stack = 0, [root]
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        bm = bmesh.new(); bm.from_mesh(cur.data)
        kill_faces = [
            fc for fc in bm.faces
            if (fc.calc_center_median().z < z_cut)
            or (math.hypot(fc.calc_center_median().x, fc.calc_center_median().y) > outer_r and fc.calc_center_median().z < outer_z_cut)
        ]
        removed_total += len(kill_faces)
        if kill_faces:
            bmesh.ops.delete(bm, geom=kill_faces, context="FACES")
            le = [e for e in bm.edges if not e.link_faces]
            if le: bmesh.ops.delete(bm, geom=le, context="EDGES")
            lv = [v for v in bm.verts if not v.link_faces]
            if lv: bmesh.ops.delete(bm, geom=lv, context="VERTS")
        if bm.verts:
            min_z = min(v.co.z for v in bm.verts)
            for v in bm.verts: v.co.z -= min_z
        bm.to_mesh(cur.data); bm.free(); cur.data.update()
    root["rubble_disk_stripped"] = int(removed_total)
    return removed_total


def _tune_glb_materials(root: Any, override_mat: Any = None, slot_map: dict[str, Any] | None = None, preserve_wire: bool = False) -> None:
    stack = [root]
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None:
            continue
        if preserve_wire:
            for m in cur.data.materials:
                if m is not None and "wire" in m.name.lower(): MM.preserve_chainlink_wire_alpha(m)
        if slot_map:
            for idx, m in enumerate(cur.data.materials):
                if m is not None and m.name in slot_map and slot_map[m.name] is not None: cur.data.materials[idx] = slot_map[m.name]
            continue
        if override_mat is not None:
            if cur.data.materials:
                for idx in range(len(cur.data.materials)): cur.data.materials[idx] = override_mat
            else: cur.data.materials.append(override_mat)
            continue
        for slot in cur.material_slots:
            mat = slot.material
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mat and mat.use_nodes and mat.node_tree) else None
            if bsdf is not None and "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.02


def _ground_root_to_z(root: Any, target_z: float) -> None:
    bpy.context.view_layer.update()
    min_z, stack = 1e9, [root]
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type == "MESH" and not cur.hide_render:
            for c in cur.bound_box: min_z = min(min_z, (cur.matrix_world @ Vector(c)).z)
    if min_z < 1e8:
        root.location.z += target_z - min_z
        bpy.context.view_layer.update()


def _import_glb(
    col: Any, filename: str, name: str, loc: VEC3, rot_deg: VEC3 = (0.0, 0.0, 0.0), scale: float | VEC3 = 1.0,
    ground_z: float | None = 0.0, override_mat: Any = None, slot_map: dict[str, Any] | None = None, preserve_wire: bool = False,
) -> Any:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.15
    col.objects.link(root)
    for obj in imported:
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj)
        if obj.parent is None: obj.parent = root
    _strip_stray_cameras_lights(root)
    root.location, root.rotation_euler = Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    root.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    _tune_glb_materials(root, override_mat=override_mat, slot_map=slot_map, preserve_wire=preserve_wire)
    if ground_z is not None: _ground_root_to_z(root, ground_z)
    return root


def _dup_root(col: Any, src: Any, name: str, loc: VEC3, rot_deg: VEC3 = (0.0, 0.0, 0.0), scale: float | VEC3 = 1.0) -> Any:
    dup = bpy.data.objects.new(name, None)
    dup.empty_display_type, dup.empty_display_size = "PLAIN_AXES", 0.15
    dup.location, dup.rotation_euler = Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    dup.scale = scale if isinstance(scale, tuple) else (scale, scale, scale)
    col.objects.link(dup)

    def _clone(p_src: Any, p_dst: Any) -> None:
        for ch in p_src.children:
            cp = ch.copy(); cp.name, cp.parent = f"{name}_{ch.name}", p_dst
            col.objects.link(cp); _clone(ch, cp)

    _clone(src, dup)
    return dup


def _make_bevel_box(col: Any, name: str, center: VEC3, dims: VEC3, mat: Any, bevel_w: float = 0.015) -> Any:
    mesh = bpy.data.meshes.new(name)
    if mat is not None: mesh.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0)))
    if bevel_w > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.smooth = False
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    col.objects.link(obj)
    return obj


def _build_ground_and_wall(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    asphalt = _make_bevel_box(col, "ProvingYard_Asphalt_Floor", (2.0, 2.0, -0.075), (48.0, 48.0, 0.15), mats["asphalt_pad"], 0.0)
    apron = _make_bevel_box(col, "ProvingYard_Concrete_Apron", (3.0, -1.0, -0.023), (24.0, 20.0, 0.05), mats["concrete_apron"], 0.012)
    impact_root = bpy.data.objects.new("Impact_Scorch_Root", None)
    impact_root.empty_display_type, impact_root.empty_display_size = "SPHERE", 0.25
    impact_root.location = Vector((C.WALL_X, 0.0, C.WALL_IMPACT_POS[2]))
    col.objects.link(impact_root)
    MM.bind_material_coord_object(mats["concrete_target_wall"], impact_root, "Scorch_Coord")
    MM.bind_material_coord_object(mats["concrete_apron"], impact_root, "Puddle_Coord")
    MM.bind_material_coord_object(mats["asphalt_pad"], impact_root, "Puddle_Coord")

    wx = C.WALL_X + 0.5 * C.WALL_THICKNESS_M
    wall = _make_bevel_box(col, "ProvingYard_Target_Wall", (wx, 0.0, 0.5 * C.WALL_HEIGHT_M), (C.WALL_THICKNESS_M, C.WALL_WIDTH_M, C.WALL_HEIGHT_M), mats["concrete_target_wall"], 0.018)
    for idx, py in enumerate((-3.62, -1.88, 1.88, 3.62)):
        _make_bevel_box(col, f"Target_Wall_Pilaster_{idx}", (wx + 0.02, py, 2.11), (0.58, 0.34, 4.22), mats["concrete_pilaster"], 0.014)
    _make_bevel_box(col, "Target_Wall_Coping", (wx + 0.01, 0.0, C.WALL_HEIGHT_M + 0.07), (0.60, C.WALL_WIDTH_M + 0.14, 0.14), mats["concrete_pilaster"], 0.012)

    # Flush painted in-world channel stencil "GOYAL S MO\nTEST WALL 04" (extrude=0.0002, visible_shadow=False, Emission=0.0)
    fc = bpy.data.curves.new(name="Brand_Wall_Stencil_Curve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_WALL_STENCIL, 0.145, 0.0002, 0.0
    fc.align_x, fc.align_y, fc.space_line = "CENTER", "CENTER", 1.15
    stencil = bpy.data.objects.new("Brand_Wall_Stencil", fc)
    stencil.data.materials.append(mats["wall_stencil_paint"])
    stencil.location, stencil.visible_shadow = Vector(C.BRAND_WALL_POS), False
    stencil.rotation_euler = Euler((math.radians(90.0), 0.0, math.radians(-90.0)), "XYZ")
    col.objects.link(stencil)
    return {"asphalt": asphalt, "apron": apron, "wall": wall, "impact_root": impact_root, "wall_stencil": stencil}


def _place_glb_dressing(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    t0 = _import_glb(col, "concrete_barrier_target.glb", "Target_Barrier_S", (5.84, -1.65, 0.0), (0.0, 0.0, 90.0))
    _dup_root(col, t0, "Target_Barrier_N", (5.84, 1.65, 0.0), (0.0, 0.0, 90.0))

    cb0 = _import_glb(col, "cinder_block.glb", "Cinder_Pier_0_0", (5.98, 2.28, 0.0), (0.0, 0.0, 90.0))
    block_h, block_l = 0.2043, 0.408
    for row in range(5):
        n_blk, y_off = (3 if row < 4 else 2), (0.204 if (row % 2 == 1) else 0.0)
        for ci in range(n_blk):
            if not (row == 0 and ci == 0):
                _dup_root(col, cb0, f"Cinder_Pier_{row}_{ci}", (5.98, 2.28 + y_off + ci * block_l, row * block_h), (0.0, 0.0, 90.0))
    for row in range(3):
        for ci in range(2):
            _dup_root(col, cb0, f"Cinder_South_{row}_{ci}", (5.98, -2.52 - ci * block_l - (0.14 if row % 2 else 0.0), row * block_h), (0.0, 0.0, 90.0))

    bl0 = _import_glb(col, "concrete_barrier_low.glb", "Perimeter_Barrier_0", (-2.40, 4.95, 0.0), override_mat=mats["concrete_pilaster"])
    for i, (bx, by, rz) in enumerate(((-2.35, 5.35, 10.0), (3.15, 5.25, 0.0), (4.45, 5.05, 0.0), (5.55, 4.95, 0.0), (-3.75, 2.55, 76.0), (6.38, -4.65, 90.0)), 1):
        _dup_root(col, bl0, f"Perimeter_Barrier_{i}", (bx, by, 0.0), (0.0, 0.0, rz))

    sb0 = _import_glb(col, "sandbag_barricade.glb", "Sandbag_Berm_0", (-1.60, 3.85, 0.0), (0.0, 0.0, 8.0), override_mat=mats["sandbag_burlap"])
    for i, (sx, sy, rz) in enumerate(((2.45, 4.35, -6.0), (4.45, 3.75, -18.0), (5.72, -4.25, 72.0)), 1):
        _dup_root(col, sb0, f"Sandbag_Berm_{i}", (sx, sy, 0.0), (0.0, 0.0, rz))

    # Strip circular photogrammetry pancake skirt BEFORE duplicating so ONLY jagged 3D rubble emerges from ground!
    rb0 = _import_glb(col, "concrete_rubble_pile.glb", "Rubble_Pile_N", (4.95, 2.35, 0.0), (0.0, 0.0, 18.0), scale=(0.62, 0.62, 0.56), ground_z=None)
    stripped_n = _strip_rubble_base_disk(rb0, z_cut=0.095, outer_r=1.06, outer_z_cut=0.145)
    _ground_root_to_z(rb0, -0.012)
    _dup_root(col, rb0, "Rubble_Pile_S", (4.95, -2.55, rb0.location.z), (0.0, 0.0, -34.0), scale=(0.60, 0.60, 0.54))
    _dup_root(col, rb0, "Rubble_Pile_Back", (3.65, 4.35, rb0.location.z), (0.0, 0.0, 62.0), scale=(0.58, 0.58, 0.52))

    dr0 = _import_glb(col, "steel_oil_drum.glb", "Oil_Drum_0", (-1.82, 3.25, 0.0), (0.0, 0.0, 22.0))
    for i, (dx, dy, rz) in enumerate(((-1.18, 3.58, -40.0), (2.35, 3.45, 85.0), (4.82, 2.95, 14.0), (5.38, 3.35, -65.0)), 1):
        _dup_root(col, dr0, f"Oil_Drum_{i}", (dx, dy, 0.0), (0.0, 0.0, rz))

    cr0 = _import_glb(col, "wooden_range_crate.glb", "Range_Crate_0", (-2.45, 2.25, 0.0), (0.0, 0.0, 14.0))
    _dup_root(col, cr0, "Range_Crate_1", (-1.42, 1.85, 0.0), (0.0, 0.0, -18.0))
    _dup_root(col, cr0, "Range_Crate_2", (2.95, 3.15, 0.0), (0.0, 0.0, -24.0))

    # Perimeter fence: darken bright white posts to weathered galvanized steel + preserve wire alpha
    fn0 = _import_glb(col, "chainlink_fence_panel.glb", "Fence_Back_0", (-5.60, 6.45, 0.0),
                      slot_map={"modular_chainlink_fence_posts": mats["fence_galv_steel"]}, preserve_wire=True)
    for i in range(1, 15): _dup_root(col, fn0, f"Fence_Back_{i}", (-5.60 + i * 0.934, 6.45, 0.0))
    for i in range(12): _dup_root(col, fn0, f"Fence_Right_{i}", (7.85, 5.95 - i * 0.934, 0.0), (0.0, 0.0, 90.0))

    # Continuous nocturnal concrete range retaining wall + soft 2600K bokeh behind bottle (ZERO pitch-black void box on 0054/0300/0620!)
    _make_bevel_box(col, "Range_Back_Retaining_Wall", (0.80, 7.55, 1.32), (17.0, 0.35, 2.64), mats["concrete_pilaster"], 0.015)
    for bi, (bx, bz) in enumerate(((-0.95, 1.62), (-0.36, 1.88), (0.42, 1.76), (1.05, 1.54))):
        _make_bevel_box(col, f"Range_Bokeh_Lamp_{bi}", (bx, 6.28, bz), (0.075, 0.04, 0.075), mats["floodlight_glass"], 0.008)

    # Mid-range yardage stanchions + subtle dim 2600K beacon markers (Z=2.52m, non-competing on f=0855)
    for idx, sx in enumerate((2.35, 3.45, 4.55)):
        _make_bevel_box(col, f"Range_Stanchion_{idx}", (sx, 5.55, 1.38), (0.08, 0.08, 2.76), mats["fence_galv_steel"], 0.008)
        _make_bevel_box(col, f"Range_Beacon_{idx}", (sx, 5.49, 2.52), (0.09, 0.04, 0.06), mats["floodlight_glass"], 0.005)

    wl_l = _import_glb(col, "tripod_worklight.glb", "Tripod_Worklight_Left", (-1.35, 3.15, 0.0), (0.0, 0.0, -24.0),
                       slot_map={"flood_lights_glass": mats["floodlight_glass"]})
    wl_r = _dup_root(col, wl_l, "Tripod_Worklight_Right", (4.25, 4.15, 0.0), (0.0, 0.0, 36.0))
    wl_m = _dup_root(col, wl_l, "Tripod_Worklight_Mid", (2.65, 5.45, 0.0), (0.0, 0.0, 15.0))
    return {"target_barrier": t0, "cinder_proto": cb0, "rubble_proto": rb0, "rubble_stripped_faces": stripped_n, "fence_proto": fn0, "worklights": (wl_l, wl_r, wl_m)}


def _aim_obj(obj: Any, target: VEC3) -> None:
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def _build_mode_d_lights(col: Any) -> dict[str, Any]:
    lights: dict[str, Any] = {}
    sun_d = bpy.data.lights.new("Light_Dusk_Rim_Sun", type="SUN")
    sun_d.color, sun_d.energy, sun_d.angle = (0.48, 0.68, 1.0), 0.42, math.radians(2.2)
    sun = bpy.data.objects.new("Light_Dusk_Rim_Sun", sun_d); sun.location = Vector((-4.5, 6.5, 7.5))
    _aim_obj(sun, (2.5, 0.0, 1.2)); col.objects.link(sun); lights["dusk_sun"] = sun

    # AREA lights: ALL visible_camera=False, visible_glossy=False, visible_transmission=False (ZERO vertical mirror-bar slicing GOYAL S MO!)
    for name, loc, tgt, col_rgb, en, sz, sz_y, gloss in (
        ("Light_Dusk_Sky_Fill", (2.4, -5.8, 5.2), (2.4, 0.5, 1.3), (0.36, 0.54, 0.94), 32.0, 6.0, 0.0, False),
        ("Light_Bottle_Rim_Area", (-1.45, 1.15, 1.85), (0.0, 0.0, 1.48), (0.64, 0.84, 1.0), 62.0, 0.08, 0.95, False),
        ("Light_Bottle_Backlight", (0.08, 0.72, 1.48), (0.0, 0.0, 1.46), (1.0, 0.68, 0.22), 185.0, 0.65, -1.0, False),
        ("Light_Launcher_Steel_Graze", (0.52, -0.78, 1.06), (0.0, 0.0, 1.18), (0.72, 0.80, 0.94), 42.0, 0.22, 0.72, False),
        ("Light_Bg_Range_Wash", (0.20, 4.40, 2.55), (0.20, 7.40, 1.35), (1.0, 0.56, 0.20), 135.0, 3.80, 1.40, False),
    ):
        ld = bpy.data.lights.new(name, type="AREA"); ld.color, ld.energy, ld.size = col_rgb, en, sz
        if sz_y > 0.0: ld.shape, ld.size_y = "RECTANGLE", sz_y
        elif sz_y < 0.0: ld.shape = "DISK"
        lo = bpy.data.objects.new(name, ld); lo.location = Vector(loc)
        lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = gloss
        _aim_obj(lo, tgt); col.objects.link(lo); lights[name] = lo

    # SPOT lights: ALL visible_camera=False; front bottle/clamp spots have visible_glossy=False (rely on 4K HDRI for curved glass!)
    for name, loc, tgt, col_rgb, en, deg, rad, blend, gloss in (
        ("Light_Bottle_Emboss_Graze", (-0.46, -0.62, 1.58), (0.0, -0.036, 1.466), (0.88, 0.92, 0.96), 42.0, 34.0, 0.055, 0.56, False),
        ("Light_Launcher_Clamp_Rim", (-0.58, -0.62, 1.12), (0.0, 0.0, 1.24), (0.68, 0.80, 0.96), 34.0, 34.0, 0.08, 0.58, False),
        ("Light_Worklight_Left_Spot", (-1.32, 3.05, 1.57), (0.0, 0.0, 1.42), (1.0, 0.58, 0.22), 115.0, 92.0, 0.28, 0.85, False),
        ("Light_Worklight_Right_Spot", (4.22, 4.05, 1.57), (4.85, 0.30, 0.65), (1.0, 0.60, 0.24), 68.0, 122.0, 0.48, 0.96, False),
        ("Light_Worklight_Mid_Spot", (2.60, 5.35, 1.57), (1.40, 0.0, 1.35), (1.0, 0.58, 0.22), 76.0, 94.0, 0.32, 0.88, False),
        ("Light_Bottle_Throw_Rim", (2.0, 0.95, 2.35), (2.4, 0.0, 1.85), (1.0, 0.72, 0.28), 0.0, 46.0, 0.10, 0.52, True),
    ):
        sd = bpy.data.lights.new(name, type="SPOT"); sd.color, sd.energy = col_rgb, en
        sd.spot_size, sd.spot_blend, sd.shadow_soft_size = math.radians(deg), blend, rad
        so = bpy.data.objects.new(name, sd); so.location = Vector(loc)
        so.visible_camera = False; so.visible_glossy = gloss
        so.visible_transmission = (name == "Light_Bottle_Throw_Rim")
        _aim_obj(so, tgt); col.objects.link(so); lights[name] = so
    lights["throw_rim"] = lights["Light_Bottle_Throw_Rim"]

    # ALL POINT lights: visible_camera=False, visible_glossy=False, visible_transmission=False (ZERO white porch-light orb!)
    for key, name, loc, en, rad, rgb in (
        ("wick_practical", "Light_Wick_Practical", (0.0, -0.04, 1.74), 5.0, 0.045, (1.0, 0.38, 0.05)),
        ("vapor_backlight", "Light_Vapor_Backlight", (5.32, 0.68, 1.98), 0.0, 0.46, (1.0, 0.76, 0.42)),
        ("fireball_practical", "Light_Fireball_Practical", (5.65, 0.0, 1.55), 0.0, 0.30, (1.0, 0.34, 0.04)),
        ("fireball_ground_fill", "Light_Fireball_Ground_Fill", (4.85, -0.65, 0.82), 0.0, 0.42, (1.0, 0.34, 0.04)),
        ("fireball_yard_bounce", "Light_Fireball_Yard_Bounce", (3.85, 1.45, 1.40), 0.0, 0.55, (1.0, 0.34, 0.04)),
    ):
        pd = bpy.data.lights.new(name, type="POINT"); pd.color, pd.energy, pd.shadow_soft_size = rgb, en, rad
        po = bpy.data.objects.new(name, pd); po.location = Vector(loc)
        po.visible_camera = False
        po.visible_glossy = po.visible_transmission = (key == "vapor_backlight")
        col.objects.link(po); lights[key] = po
    return lights


def build_molotov_environment(mats: dict[str, Any] | None = None) -> dict[str, Any]:
    mats = mats if mats is not None else MM.build_molotov_materials()
    col = bpy.data.collections.get("Env_Proving_Yard") or bpy.data.collections.new("Env_Proving_Yard")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    world, struct = _setup_world(), _build_ground_and_wall(col, mats)
    return {
        "collection": col, "world": world, "materials": mats,
        "impact_root": struct["impact_root"], "target_wall": struct["wall"],
        "wall_stencil": struct["wall_stencil"], "asphalt": struct["asphalt"],
        "apron": struct["apron"], "props": _place_glb_dressing(col, mats), "lights": _build_mode_d_lights(col),
    }
