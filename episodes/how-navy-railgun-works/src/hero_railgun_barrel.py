"""hero_railgun_barrel.py — Hero 32-MJ Naval Railgun Turret, CNC Shroud Cutaway, Twin Copper Rails & Dart (S2-25, <= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import railgun_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_FONT_PATH = Path(__file__).resolve().parent.parent / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
_CAP_FLOOR_Z = -2.40
_DROP_GLB_MESHES = frozenset({
    "gun_barrel", "gun_body", "lower_support", "magnetic_field",
    "plane.001", "cylinder", "lower_base", "upper_base",
})


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any = None, *, bevel_w: float = 0.008, segs: int = 2, bevel_mat: Any = None, bevel_face_fn: Any = None) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    m = Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=segs, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)
    if bevel_mat is not None:
        me.materials.append(bevel_mat)
        for face in bm.faces:
            if bevel_face_fn is not None and bevel_face_fn(face, cx, cy, cz):
                face.material_index = 1
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = False
    return _link(col, obj, parent)


def _make_cyl(col: Any, name: str, p0: tuple[float, float, float], p1: tuple[float, float, float], radius: float, mat: Any, parent: Any = None, *, segs: int = 28) -> Any:
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=max(1e-4, dv.length))
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4], offset=min(radius * 0.14, 0.004), segments=2, affect="EDGES")
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = 0.5 * (v0 + v1), dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
    return _link(col, obj, parent)


def _make_naval_barbette(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Smooth 48-seg machined cylindrical naval barbette + chamfered bolt flange + 24 hex bolts (ZERO N64 facets)."""
    gm, ch, parts = mats["turret_gunmetal"], mats["piston_chrome"], []
    for nm, z0, z1, r0, r1, bw in (("Hero_Turret_DeckFlange", 0.002, 0.140, 1.40, 1.37, 0.012), ("Hero_Turret_BarbetteDrum", 0.138, 0.425, 1.14, 1.08, 0.014), ("Hero_Turret_BearingRing", 0.422, 0.505, 0.96, 0.94, 0.010)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=r0, radius2=r1, depth=z1 - z0)
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4], offset=bw, segments=2, affect="EDGES")
        me = bpy.data.meshes.new(f"{nm}_Mesh")
        me.materials.append(gm)
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        obj = bpy.data.objects.new(nm, me)
        obj.location = (0.82, 0.0, 0.5 * (z0 + z1))
        obj.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
        parts.append(_link(col, obj, parent))
    bm_b = bmesh.new()
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=6, radius1=0.036, radius2=0.034, depth=0.044, matrix=Matrix.Translation((0.82 + 1.27 * math.cos(ang), 1.27 * math.sin(ang), 0.162)))
    me_b = bpy.data.meshes.new("Hero_Turret_BarbetteBolts_Mesh")
    me_b.materials.append(ch)
    bm_b.to_mesh(me_b); bm_b.free()
    parts.append(_link(col, bpy.data.objects.new("Hero_Turret_BarbetteBolts", me_b), parent))
    return parts


def _import_glb(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, list[Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    _link(col, root, parent)
    imp_set = set(imported)
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set:
            obj.parent = root
    return root, [o for o in imported if o.name in bpy.data.objects and o.type == "MESH"]


def _build_turret_and_cradle(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Import smooth `railgun_turret_mount.glb` legs + 48-seg machined naval barbette & seated hydraulic actuators."""
    t_root, meshes = _import_glb(col, "railgun_turret_mount.glb", "Hero_Turret_Mount", root)
    kept: list[Any] = []
    for mo in meshes:
        low = mo.name.lower()
        if low in _DROP_GLB_MESHES or low.split(".")[0] in _DROP_GLB_MESHES or "piston" in low:
            bpy.data.objects.remove(mo, do_unlink=True)
            continue
        for p in mo.data.polygons: p.use_smooth = True
        mo.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(34.0)
        for i, sl in enumerate(mo.material_slots):
            mo.data.materials[i] = mats["copper_busbar_feed"] if "copper" in sl.name.lower() else mats["turret_gunmetal"]
        kept.append(mo)
    t_root.scale, t_root.location = (0.64, 0.64, 0.90), (1.45, 0.0, C.DECK_Z + 0.002)
    kept.extend(_make_naval_barbette(col, mats, root))

    cradle = bpy.data.objects.new("Hero_Turret_Cradle", None)
    _link(col, cradle, root)
    gm, ch = mats["turret_gunmetal"], mats["piston_chrome"]
    cradle_objs = [
        _make_box(col, "Hero_Cradle_SpineFwd", (-3.18, 1.95, -0.34, 0.34, 1.698, 1.772), gm, cradle, bevel_w=0.010),
        _make_box(col, "Hero_Cradle_SideBeamFar", (-3.96, -3.185, 0.24, 0.36, 1.680, 1.772), gm, cradle, bevel_w=0.008),
        _make_box(col, "Hero_Cradle_SideBeamNear", (-3.96, -3.185, -0.36, -0.24, 1.680, 1.772), gm, cradle, bevel_w=0.008),
        _make_box(col, "Hero_Cradle_SaddleFwd", (0.25, 1.45, -0.44, 0.44, 1.698, 1.772), gm, cradle, bevel_w=0.012),
        _make_box(col, "Hero_Cradle_BreechLug", (-4.04, -3.70, -0.38, 0.38, 1.620, 1.772), gm, cradle, bevel_w=0.010),
        _make_cyl(col, "Hero_RecoilPiston_Near", (-2.65, -0.30, 1.65), (0.85, -0.30, 1.65), 0.042, ch, cradle),
        _make_cyl(col, "Hero_RecoilPiston_Far", (-2.65, 0.30, 1.65), (0.85, 0.30, 1.65), 0.042, ch, cradle),
        _make_cyl(col, "Hero_TrunnionPin_L", (0.82, -0.640, 1.54), (0.82, -0.545, 1.54), 0.082, ch, cradle),
        _make_cyl(col, "Hero_TrunnionPin_R", (0.82, 0.545, 1.54), (0.82, 0.640, 1.54), 0.082, ch, cradle),
        # Properly seated twin naval elevation hydraulic cylinders + chrome rods (barbette -> cradle saddle, 0 BVH overlap)
        _make_cyl(col, "Hero_ElevHydr_CylL", (0.86, -0.22, 0.522), (0.76, -0.22, 1.15), 0.056, gm, cradle),
        _make_cyl(col, "Hero_ElevHydr_CylR", (0.86, 0.22, 0.522), (0.76, 0.22, 1.15), 0.056, gm, cradle),
        _make_cyl(col, "Hero_ElevHydr_RodL", (0.76, -0.22, 1.152), (0.66, -0.22, 1.686), 0.032, ch, cradle),
        _make_cyl(col, "Hero_ElevHydr_RodR", (0.76, 0.22, 1.152), (0.66, 0.22, 1.686), 0.032, ch, cradle),
    ]
    return {"turret_root": t_root, "turret_meshes": kept, "cradle_root": cradle, "cradle_objs": cradle_objs}


def _build_brand_stencil(col: Any, mats: dict[str, Any], parent_door: Any) -> Any:
    """Create physical non-emissive upright `"EMRG // GOYAL S MO"` stencil flush on `-Y` titanium shroud face."""
    fc = bpy.data.curves.new("Hero_Shroud_BrandStencil_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_MARK, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth, fc.space_character = 0.145, 0.0025, 0.0006, 1.06
    if _FONT_PATH.is_file():
        fc.font = bpy.data.fonts.load(str(_FONT_PATH), check_existing=True)
    obj = bpy.data.objects.new("Hero_Shroud_BrandStencil", fc)
    obj.data.materials.append(mats["shroud_stencil"])
    bx, _, bz = C.BRAND_LOCAL_OFFSET
    obj.location = (bx - parent_door.location.x, -0.0345, bz - C.BARREL_Z)
    obj.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    return _link(col, obj, parent_door)


def _build_shroud_and_cutaway(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Thick matte-titanium barrel shroud (`8.60 m`), heavy bolted dark muzzle face & CNC cutaway door."""
    shroud_root = bpy.data.objects.new("Hero_Shroud_Root", None)
    _link(col, shroud_root, root)
    ti, cv, gm, mc, ch = mats["titanium_shroud"], mats["cutaway_bevel_steel"], mats["turret_gunmetal"], mats["muzzle_dark_clamp"], mats["piston_chrome"]
    is_cut_face = lambda f, cx, cy, cz: f.normal.y < -0.55 and (-3.68 <= cx + f.calc_center_median().x <= 3.98)
    main_parts = [
        _make_box(col, "Hero_Shroud_RearWall", (-3.80, 4.80, 0.34, 0.42, 1.78, 2.42), ti, shroud_root, bevel_w=0.014),
        _make_box(col, "Hero_Shroud_TopPlate", (-3.80, 4.80, -0.42, 0.42, 2.345, 2.425), ti, shroud_root, bevel_w=0.012, bevel_mat=cv, bevel_face_fn=is_cut_face),
        _make_box(col, "Hero_Shroud_BotPlateFwd", (-3.25, 4.80, -0.42, 0.42, 1.778, 1.855), ti, shroud_root, bevel_w=0.012, bevel_mat=cv, bevel_face_fn=is_cut_face),
        _make_box(col, "Hero_Shroud_BotPlateFar", (-3.80, -3.255, 0.16, 0.42, 1.778, 1.855), ti, shroud_root, bevel_w=0.008),
        _make_box(col, "Hero_Shroud_BreechBlock", (-4.06, -3.802, -0.42, 0.42, 1.78, 2.42), ti, shroud_root, bevel_w=0.014),
        _make_box(col, "Hero_Shroud_BreechCheek", (-3.80, -3.66, -0.42, -0.352, 1.856, 2.344), ti, shroud_root, bevel_w=0.010),
        _make_box(col, "Hero_Shroud_MuzzleCheek", (3.955, 4.80, -0.42, -0.352, 1.856, 2.344), ti, shroud_root, bevel_w=0.010),
        _make_box(col, "Hero_Shroud_CutRimTop", (-3.66, 3.95, -0.422, -0.352, 2.340, 2.352), cv, shroud_root, bevel_w=0.002),
        _make_box(col, "Hero_Shroud_CutRimBot", (-3.25, 3.95, -0.422, -0.352, 1.848, 1.860), cv, shroud_root, bevel_w=0.002),
        _make_box(col, "Hero_Shroud_CutRimAft", (-3.675, -3.655, -0.422, -0.352, 1.856, 2.344), cv, shroud_root, bevel_w=0.002),
        _make_box(col, "Hero_Shroud_CutRimFwd", (3.948, 3.962, -0.422, -0.352, 1.856, 2.344), cv, shroud_root, bevel_w=0.002),
        _make_box(col, "Hero_Bore_ObsidianLiner", (-3.64, 3.94, 0.270, 0.330, 1.862, 2.338), mats["bore_obsidian_liner"], shroud_root, bevel_w=0.002),
    ]
    # Heavy chamfered dark gunmetal muzzle clamp plates + charred carbon scorch aperture frame + 16 hex bolts
    for ck, cb in (
        ("Top", (4.42, 4.85, -0.465, 0.465, 2.426, 2.478)), ("Bot", (4.42, 4.85, -0.465, 0.465, 1.726, 1.777)),
        ("Near", (4.42, 4.85, -0.465, -0.421, 1.778, 2.425)), ("Far", (4.42, 4.85, 0.421, 0.465, 1.778, 2.425)),
        ("EndNear", (4.76, 4.85, -0.350, -0.115, 1.856, 2.344)), ("EndFar", (4.76, 4.85, 0.115, 0.338, 1.856, 2.344)),
        ("EndTop", (4.76, 4.85, -0.114, 0.114, 2.275, 2.344)), ("EndBot", (4.76, 4.85, -0.114, 0.114, 1.856, 1.925)),
    ):
        main_parts.append(_make_box(col, f"Hero_Shroud_MuzzleCollar_{ck}", cb, mc, shroud_root, bevel_w=0.010))
    for sk, sb in (("Top", (4.846, 4.860, -0.19, 0.19, 2.266, 2.335)), ("Bot", (4.846, 4.860, -0.19, 0.19, 1.865, 1.934)), ("N", (4.846, 4.860, -0.19, -0.106, 1.934, 2.266)), ("F", (4.846, 4.860, 0.106, 0.19, 1.934, 2.266))):
        main_parts.append(_make_box(col, f"Hero_Shroud_MuzzleScorch_{sk}", sb, mats["rha_charred_steel"], shroud_root, bevel_w=0.003))
    bm_mb = bmesh.new()
    for by, bz in ((-0.36, 2.38), (-0.18, 2.38), (0.0, 2.38), (0.18, 2.38), (0.36, 2.38), (-0.36, 1.82), (-0.18, 1.82), (0.0, 1.82), (0.18, 1.82), (0.36, 1.82), (-0.36, 2.20), (-0.36, 2.00), (0.36, 2.20), (0.36, 2.00), (-0.24, 2.10), (0.24, 2.10)):
        bmesh.ops.create_cone(bm_mb, cap_ends=True, cap_tris=False, segments=6, radius1=0.022, radius2=0.020, depth=0.026, matrix=Matrix.Translation((4.862, by, bz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    me_mb = bpy.data.meshes.new("Hero_Shroud_MuzzleBolts_Mesh")
    me_mb.materials.append(ch)
    bm_mb.to_mesh(me_mb); bm_mb.free()
    main_parts.append(_link(col, bpy.data.objects.new("Hero_Shroud_MuzzleBolts", me_mb), shroud_root))
    for rx in (-3.65, -2.55, -1.45, -0.35, 0.75, 1.85, 2.95, 4.15):
        main_parts.append(_make_box(col, f"Hero_Shroud_Rib_{int(rx*10)}", (rx - 0.055, rx + 0.055, -0.435, 0.435, 2.426, 2.462), gm, shroud_root, bevel_w=0.005))

    door = _make_box(col, "Hero_Shroud_CutawayDoor", (-3.650, 3.942, -0.420, -0.360, 1.863, 2.337), ti, shroud_root, bevel_w=0.008)
    stencil = _build_brand_stencil(col, mats, door)
    base_loc = door.location.copy()
    f_op, f_cl = C.EV["cutaway_open"], C.EV["cutaway_close"]
    for fi in sorted({1, f_op - 1, f_op, f_op + 8, f_op + 18, f_op + 26, f_cl - 26, f_cl - 16, f_cl - 6, f_cl, f_cl + 1, C.TOTAL_FRAMES}):
        u = C.cutaway_state(float(fi))
        door.location = (base_loc.x, base_loc.y - 0.068 * (u ** 0.35), base_loc.z + 0.68 * u)
        door.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(door, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
    for obj in (door, stencil):
        SA.keyframe_visibility(obj, ((1, f_op + 25), (f_cl - 25, C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    return {"shroud_root": shroud_root, "shroud_main": main_parts, "cutaway_door": door, "brand_stencil": stencil}


def _build_rails_and_busbars(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Twin parallel burnished copper rails + obsidian bore liner + floor-clamped busbars + flush-seated bolted deck flange."""
    r_root = bpy.data.objects.new("Hero_CopperRails_Root", None)
    _link(col, r_root, root)
    r1_m, r2_m = mats["copper_rail_1"], mats["copper_rail_2"]
    bp1_m, bp2_m = mats["copper_bore_polish"], mats["copper_bore_polish_r2"]
    bf_m, br_m, ins_m, obs_m, gm_m, ch_m = mats["copper_busbar_feed"], mats["copper_busbar_return"], mats["busbar_insulator"], mats["bore_obsidian_liner"], mats["turret_gunmetal"], mats["piston_chrome"]

    # Extend burnished copper rail tips cleanly to X=4.825 so they glint inside the dark scorched muzzle aperture!
    rail1 = _make_box(col, "Hero_CopperRail_1", (-3.64, 4.825, -0.075, 0.075, 2.177, 2.255), r1_m, r_root, bevel_w=0.006)
    rail1_bore = _make_box(col, "Hero_CopperRail_1_Bore", (-3.62, 4.815, -0.070, 0.070, 2.173, 2.1765), bp1_m, r_root, bevel_w=0.001)
    rail2 = _make_box(col, "Hero_CopperRail_2", (-3.45, 4.825, -0.075, 0.075, 1.945, 2.023), r2_m, r_root, bevel_w=0.006)
    rail2_bore = _make_box(col, "Hero_CopperRail_2_Bore", (-3.44, 4.815, -0.070, 0.070, 2.0235, 2.027), bp2_m, r_root, bevel_w=0.001)

    insulators = [
        _make_box(col, "Hero_RailInsulator_Top", (-3.62, 4.70, -0.095, 0.255, 2.262, 2.334), ins_m, r_root, bevel_w=0.005),
        _make_box(col, "Hero_RailInsulator_Bot", (-3.24, 4.70, -0.095, 0.255, 1.866, 1.938), ins_m, r_root, bevel_w=0.005),
        _make_box(col, "Hero_RailInsulator_Back", (-3.44, 4.70, 0.084, 0.262, 1.944, 2.256), obs_m, r_root, bevel_w=0.005),
    ]
    # Vertical busbars strictly clamped ABOVE capacitor bay floor slab (`Z_min = -2.235 >= _CAP_FLOOR_Z + 0.165`) on plinths!
    bus_feed = _make_box(col, "Hero_Busbar_Feed1", (-3.63, -3.53, -0.06, 0.06, _CAP_FLOOR_Z + 0.165, 2.172), bf_m, r_root, bevel_w=0.005)
    bus_ret = _make_box(col, "Hero_Busbar_Return2", (-3.42, -3.32, -0.06, 0.06, _CAP_FLOOR_Z + 0.165, 1.940), br_m, r_root, bevel_w=0.005)
    bus_trunk = _make_box(col, "Hero_Busbar_CapTrunk", (-5.70, -1.45, 0.24, 0.34, -1.48, -1.36), bf_m, r_root, bevel_w=0.006)
    bus_collar = _make_box(col, "Hero_Busbar_DeckCollar", (-3.68, -3.24, -0.080, 0.16, -0.34, -0.165), ins_m, r_root, bevel_w=0.006)
    _make_box(col, "Hero_Busbar_FloorPlinth", (-3.72, -3.23, -0.14, 0.14, _CAP_FLOOR_Z + 0.004, _CAP_FLOOR_Z + 0.160), ins_m, r_root, bevel_w=0.008)
    # 100% FLUSH-SEATED bolted steel deck baseplate + dark rubber sealing gasket (`z0 = 0.000`, ZERO orange under-gap in f=0186!)
    for fk, fb, fm, bw in (
        ("Near", (-3.82, -3.08, -0.125, -0.062, 0.000, 0.048), gm_m, 0.004),
        ("Far", (-3.82, -3.08, 0.062, 0.40, 0.000, 0.048), gm_m, 0.004),
        ("Aft", (-3.82, -3.632, -0.062, 0.062, 0.000, 0.048), gm_m, 0.004),
        ("Fwd", (-3.318, -3.08, -0.062, 0.062, 0.000, 0.048), gm_m, 0.004),
        ("Mid", (-3.528, -3.422, -0.062, 0.062, 0.000, 0.064), ins_m, 0.004),
        # Dark recessed gasket baffle sealing the deck hatch cutout tightly around both busbars (kills bay light leak!)
        ("SealNear", (-3.758, -3.142, -0.087, -0.061, -0.026, 0.004), ins_m, 0.0),
        ("SealFar", (-3.758, -3.142, 0.061, 0.358, -0.026, 0.004), ins_m, 0.0),
        ("SealAft", (-3.758, -3.632, -0.061, 0.061, -0.026, 0.004), ins_m, 0.0),
        ("SealFwd", (-3.318, -3.142, -0.061, 0.061, -0.026, 0.004), ins_m, 0.0),
        ("SealMid", (-3.528, -3.422, -0.061, 0.061, -0.026, 0.004), ins_m, 0.0),
    ):
        _make_box(col, f"Hero_Busbar_DeckFlange_{fk}", fb, fm, r_root, bevel_w=bw)
    bm_fb = bmesh.new()
    for fx, fy in ((-3.74, 0.32), (-3.45, 0.32), (-3.16, 0.32), (-3.74, 0.15), (-3.45, 0.15), (-3.16, 0.15), (-3.74, -0.092), (-3.45, -0.092), (-3.16, -0.092)):
        bmesh.ops.create_cone(bm_fb, cap_ends=True, cap_tris=False, segments=6, radius1=0.017, radius2=0.015, depth=0.020, matrix=Matrix.Translation((fx, fy, 0.056)))
    me_fb = bpy.data.meshes.new("Hero_Busbar_CollarBolts_Mesh"); me_fb.materials.append(ch_m)
    bm_fb.to_mesh(me_fb); bm_fb.free()
    _link(col, bpy.data.objects.new("Hero_Busbar_CollarBolts", me_fb), r_root)

    contactor = _make_box(col, "Hero_Contactor_Blade", (-3.66, -3.48, -0.115, -0.068, -1.08, -0.78), bf_m, r_root, bevel_w=0.005)
    c_rod = _make_cyl(col, "Hero_Contactor_Actuator", (0.0, -0.18, 0.0), (0.0, -0.028, 0.0), 0.022, ch_m, contactor)
    fc = C.EV["contactor_slam"]
    for fi in (1, fc - 20, fc - 12, fc - 6, fc - 2, fc, fc + 4, C.TOTAL_FRAMES):
        u = SA.damped_spring_step(C.clamp((fi - (fc - 14)) / 14.0, 0.0, 1.0), freq_hz=2.8, decay=4.5)
        contactor.location = (-3.57, -0.0915 - 0.14 * (1.0 - u), -0.93)
        contactor.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(contactor, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))

    # Burnished copper rails & busbars with crisp high-voltage electric-cyan/amber current glow (peak 2.15)
    for m_key, state_key, peak_g, phase_dir in (
        ("copper_rail_1", "rail1_current", 2.15, -1.0), ("copper_rail_2", "rail2_current", 2.15, 1.0),
        ("copper_bore_polish", "rail1_current", 1.90, -1.0), ("copper_bore_polish_r2", "rail2_current", 1.90, 1.0),
        ("copper_busbar_feed", "rail1_current", 1.95, -1.0), ("copper_busbar_return", "rail2_current", 1.95, 1.0),
    ):
        nt = mats[m_key].node_tree
        vn_g, vn_p = nt.nodes.get("Rail_Current_Glow"), nt.nodes.get("Rail_Surge_Phase")
        if vn_g and vn_p:
            for fi in range(1, C.TOTAL_FRAMES + 1, 6):
                st = C.electrical_circuit_state(float(fi))
                vn_g.outputs[0].default_value = peak_g * st[state_key]
                vn_p.outputs[0].default_value = phase_dir * (fi / 60.0) * 18.0
                vn_g.outputs[0].keyframe_insert("default_value", frame=fi)
                vn_p.outputs[0].keyframe_insert("default_value", frame=fi)
    return {"rails_root": r_root, "rail1": rail1, "rail2": rail2, "rail_bores": [rail1_bore, rail2_bore], "insulators": insulators, "busbars": [bus_feed, bus_ret, bus_trunk, bus_collar], "contactor": contactor, "contactor_rod": c_rod}


def build_hero_railgun_barrel(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble full naval railgun turret, CNC shroud cutaway, twin copper rails, busbars, sled & tungsten dart."""
    import hero_railgun_projectile as PROJ

    roots = local_roots if local_roots is not None else {}
    root = roots.get("railgun") or bpy.data.objects.new("Hero_Railgun_Root", None)
    _link(col, root)
    roots.setdefault("railgun", root)
    out: dict[str, Any] = {"railgun_root": root}
    out.update(_build_turret_and_cradle(col, mats, root))
    out.update(_build_shroud_and_cutaway(col, mats, root))
    out.update(_build_rails_and_busbars(col, mats, root))
    out.update(PROJ.build_armature_and_dart(col, mats, root, roots, link_fn=_link, make_box_fn=_make_box, import_glb_fn=_import_glb))
    return out
