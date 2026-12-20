"""katana_env.py — V2 Mode D Dojo Bay (Feathered Specular Studio Cards, Right Shoji Wing, Sleek CNC Vise & Cedar Wash, <= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_REPO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import katana_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _link(obj: Any, col: Any) -> Any:
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def _finish_mesh(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    return _link(obj, col)


def _add_box(bm: Any, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=min(bev, 0.25 * min(dims)), segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 24, mat_idx: int = 0) -> None:
    a, b = Vector(p0), Vector(p1)
    axis = b - a
    if axis.length < 1e-6:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=axis.length)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _assign_tree_mat(root_obj: Any, mat: Any) -> None:
    for obj in [root_obj, *root_obj.children_recursive]:
        if obj.type == "MESH" and obj.data is not None:
            if not obj.data.materials:
                obj.data.materials.append(mat)
            else:
                for i in range(len(obj.data.materials)):
                    obj.data.materials[i] = mat


def _build_world() -> Any:
    """V3 Mode D Dojo Bay: 4K `studio_small_09.exr` IBL (strength=1.48, rot=58 deg) for high-contrast liquid metallic reflections."""
    try:
        return cc0.apply_hdri_world(
            "studio_small_09", res="4k", strength=1.48, rot_z_deg=58.0,
            camera_bg_linear=C.DOJO_BG_LINEAR, camera_bg_strength=1.0,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[katana_env] HDRI offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("Katana_DojoModeD")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (*C.DOJO_BG_LINEAR, 1.0), 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _build_specular_softbox_cards(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Feathered radial-gradient studio scrims (`visible_glossy=True` ONLY), incl. dedicated Beat 3 oblique steel sweep cards."""
    specs = (
        ("Env_SpecCard_FrontLeft", (-1.35, -1.75, 0.95), (0.02, 0.0, 0.08), 1.45, 1.05, "studio_spec_card", None),
        ("Env_SpecCard_FrontRight", (1.55, -1.65, 0.35), (0.05, 0.0, 0.04), 1.30, 0.95, "studio_spec_card", None),
        ("Env_SpecCard_RearFar", (-0.85, 1.25, 0.82), (0.02, 0.0, 0.05), 1.35, 0.90, "studio_spec_card", None),
        # Dedicated Beat 3 oblique reflection cards (f=793..1236) aligned to f=835 (+X,-Y,-Z) & f=975/1140 (-X,-Y,-Z) mirror vectors!
        ("Env_SpecCard_Beat3_FrontEdge", (1.35, -1.30, -0.16), (0.04, 0.0, 0.05), 1.35, 1.65, "studio_spec_card_b3", (793, C.TOTAL_FRAMES)),
        ("Env_SpecCard_Beat3_RearOblique", (-1.15, -1.45, -0.12), (0.04, 0.0, 0.06), 1.75, 1.75, "studio_spec_card_b3", (793, C.TOTAL_FRAMES)),
        ("Env_SpecCard_Beat3_EdgeGleam", (-1.45, -0.55, 0.02), (0.00, 0.0, 0.04), 0.65, 1.45, "studio_spec_card_b3", (793, C.TOTAL_FRAMES)),
    )
    cards: list[Any] = []
    for name, loc, tgt, sx, sy, mat_key, vis_win in specs:
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        v0 = bm.verts.new((-0.5 * sx, -0.5 * sy, 0.0))
        v1 = bm.verts.new((0.5 * sx, -0.5 * sy, 0.0))
        v2 = bm.verts.new((0.5 * sx, 0.5 * sy, 0.0))
        v3 = bm.verts.new((-0.5 * sx, 0.5 * sy, 0.0))
        f = bm.faces.new((v0, v1, v2, v3))
        f.material_index, f.smooth = 0, False
        for lp, uvc in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            lp[uv_layer].uv = uvc
        card = _finish_mesh(name, bm, [mats[mat_key]], col)
        card.location = Vector(loc)
        d = Vector(tgt) - Vector(loc)
        card.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        card.visible_camera = False
        card.visible_shadow = False
        card.visible_diffuse = False
        card.visible_transmission = False
        card.visible_glossy = True
        if vis_win is not None:
            SA.keyframe_visibility(card, [vis_win], total_frames=C.TOTAL_FRAMES)
        cards.append(card)
    return cards


def _build_dojo_architecture(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Walnut workbench + rear & right-wing Shou-Sugi-Ban charred cedar slats + 2700K Shoji screens (zero Shot 1A void!)."""
    # 1. Heavy oiled dark walnut ballistic workbench
    bm_b = bmesh.new()
    zt, th = C.Z_BENCH_TOP, 0.082
    _add_box(bm_b, (0.04, 0.36, zt - 0.5 * th), (2.20, 1.24, th), bev=0.006, segs=3, mat_idx=0)
    _add_box(bm_b, (0.04, -0.18, zt - 0.004), (1.96, 0.032, 0.010), bev=0.002, segs=2, mat_idx=1)
    for lx in (-0.88, 0.96):
        for ly in (-0.14, 0.84):
            _add_box(bm_b, (lx, ly, 0.5 * (zt - th + C.Z_DOJO_FLOOR)), (0.075, 0.075, (zt - th) - C.Z_DOJO_FLOOR), bev=0.004, segs=2, mat_idx=1)
    bench = _finish_mesh("Env_Walnut_Bench", bm_b, [mats["walnut_bench"], mats["vise_steel"]], col)

    # 2. Rear (Y=+1.54m) & Right-Wing (X=+1.95m) Shou-Sugi-Ban charred cedar vertical slat walls
    bm_w = bmesh.new()
    _add_box(bm_w, (0.0, 1.54, 0.15), (5.20, 0.05, 3.30), bev=0.0, segs=1, mat_idx=0)
    for i in range(42):
        sx = -2.46 + i * 0.120
        if (-1.28 <= sx <= -0.34) or (0.34 <= sx <= 1.28):
            continue
        _add_box(bm_w, (sx, 1.46, 0.15), (0.092, 0.036, 3.25), bev=0.004, segs=2, mat_idx=0)
    _add_box(bm_w, (0.0, 1.43, 1.18), (5.20, 0.065, 0.095), bev=0.005, segs=2, mat_idx=0)
    _add_box(bm_w, (0.0, 1.43, -0.46), (5.20, 0.065, 0.095), bev=0.005, segs=2, mat_idx=0)
    # Right-wing wall at X=+1.98m framing warm Shoji bokeh directly behind Shot 1A macro bullet & katana edge!
    _add_box(bm_w, (2.02, 0.35, 0.15), (0.05, 2.55, 3.30), bev=0.0, segs=1, mat_idx=0)
    for j in range(20):
        sy = -0.82 + j * 0.120
        if 0.22 <= sy <= 1.14:
            continue
        _add_box(bm_w, (1.94, sy, 0.15), (0.036, 0.092, 3.25), bev=0.004, segs=2, mat_idx=0)
    _add_box(bm_w, (1.91, 0.35, 1.18), (0.065, 2.55, 0.095), bev=0.005, segs=2, mat_idx=0)
    _add_box(bm_w, (1.91, 0.35, -0.46), (0.065, 2.55, 0.095), bev=0.005, segs=2, mat_idx=0)
    wall = _finish_mesh("Env_Dojo_ShouSugiBanWall", bm_w, [mats["dojo_charred_cedar"]], col)

    # 3. Rear twin warm 2700K Shoji screens + Right-wing Shoji screen (kumiko lattice framing)
    bm_s = bmesh.new()
    for cx in (-0.81, 0.81):
        _add_box(bm_s, (cx, 1.44, 0.36), (0.86, 0.012, 1.54), bev=0.0, segs=1, mat_idx=1)
        for ox in (-0.44, 0.44):
            _add_box(bm_s, (cx + ox, 1.41, 0.36), (0.042, 0.048, 1.60), bev=0.003, segs=2, mat_idx=0)
        for oz in (-0.42, 1.14):
            _add_box(bm_s, (cx, 1.41, oz), (0.92, 0.048, 0.042), bev=0.003, segs=2, mat_idx=0)
        for ox in (-0.22, 0.0, 0.22):
            _add_box(bm_s, (cx + ox, 1.415, 0.36), (0.016, 0.022, 1.54), bev=0.002, segs=1, mat_idx=0)
        for k in range(5):
            _add_box(bm_s, (cx, 1.415, -0.18 + k * 0.27), (0.86, 0.022, 0.016), bev=0.002, segs=1, mat_idx=0)
    # Right-wing warm 2700K Shoji screen at X=+1.94m, Y=+0.68m for Shot 1A & Beat 3A creamy bokeh!
    cy_r = 0.68
    _add_box(bm_s, (1.94, cy_r, 0.28), (0.012, 0.88, 1.54), bev=0.0, segs=1, mat_idx=1)
    for oy in (-0.45, 0.45):
        _add_box(bm_s, (1.91, cy_r + oy, 0.28), (0.048, 0.042, 1.60), bev=0.003, segs=2, mat_idx=0)
    for oz in (-0.50, 1.06):
        _add_box(bm_s, (1.91, cy_r, oz), (0.048, 0.94, 0.042), bev=0.003, segs=2, mat_idx=0)
    for oy in (-0.22, 0.0, 0.22):
        _add_box(bm_s, (1.915, cy_r + oy, 0.28), (0.022, 0.016, 1.54), bev=0.002, segs=1, mat_idx=0)
    for k in range(5):
        _add_box(bm_s, (1.915, cy_r, -0.26 + k * 0.27), (0.022, 0.88, 0.016), bev=0.002, segs=1, mat_idx=0)
    shoji = _finish_mesh("Env_Dojo_ShojiScreens", bm_s, [mats["dojo_charred_cedar"], mats["shoji_paper_glow"]], col)

    # 4. Matte dark slate dojo floor
    bm_f = bmesh.new()
    _add_box(bm_f, (0.0, 0.40, C.Z_DOJO_FLOOR - 0.02), (6.4, 6.4, 0.04), bev=0.0, segs=1, mat_idx=0)
    floor = _finish_mesh("Env_Dojo_SlateFloor", bm_f, [mats["dojo_floor"]], col)
    return {"bench": bench, "wall": wall, "shoji": shoji, "floor": floor}


def _build_precision_vise_and_brand(col: Any, mats: dict[str, Any], vise_root: Any) -> dict[str, Any]:
    """Sleek CNC-chamfered low-profile vise (`Z=-0.440..-0.295`, exposing 10.2cm silk tsuka!) + integrated GOYAL S MO front plate."""
    staged: dict[str, Any] = {}
    # Tuck real machinist_bench_vise.glb low & oriented rearward (+Y) strictly below VISE_JAW_TOP_Z (zero protruding shiny front ball!)
    vise_glb = _ASSETS_DIR / C.ASSET_IDS["vise_glb"]
    if vise_glb.is_file():
        try:
            vh = cc0.import_3d_asset(vise_glb, root_name="Env_PrecisionVise_Base", collection=col, target_max_dim_m=0.16, ground_z0=True)
            vh.location = Vector((0.042, 0.038, C.Z_BENCH_TOP))
            vh.rotation_euler = Euler((0.0, 0.0, math.radians(172.0)), "XYZ")
            vh.parent = vise_root
            _assign_tree_mat(vh, mats["vise_steel"])
            staged["vise_glb"] = vh
        except Exception as exc:  # noqa: BLE001
            print(f"[katana_env] Vise GLB fallback ({exc})", flush=True)

    # Sleek CNC-chamfered low-profile billet vise strictly within Z = -0.440 .. -0.295 (C.VISE_JAW_TOP_Z)
    bm = bmesh.new()
    # 1. Bolted chamfered CNC baseplate anchored to walnut bench (Z = -0.440..-0.412)
    _add_box(bm, (0.036, 0.0, C.Z_BENCH_TOP + 0.014), (0.270, 0.215, 0.028), bev=0.005, segs=3, mat_idx=0)
    for bx in (-0.078, 0.150):
        for by in (-0.082, 0.082):
            _add_cyl(bm, (bx, by, C.Z_BENCH_TOP + 0.026), (bx, by, C.Z_BENCH_TOP + 0.038), 0.008, 0.008, 6, 1)
    # 2. Integrated low-profile CNC main body block (Z = -0.412..-0.330, crisp machined chamfers)
    _add_box(bm, (0.036, -0.002, -0.371), (0.196, 0.172, 0.082), bev=0.006, segs=3, mat_idx=0)
    # 3. Twin sleek CNC-beveled clamping jaws gripping lower tsuka cleanly up to exact Z = -0.2950!
    for sy in (-1.0, 1.0):
        _add_box(bm, (0.040, sy * 0.046, -0.318), (0.142, 0.052, 0.046), bev=0.005, segs=3, mat_idx=0)
        _add_box(bm, (0.040, sy * 0.024, -0.311), (0.104, 0.014, 0.032), bev=0.003, segs=2, mat_idx=1)
    # Side CNC socket tension screws on +X flank (clean industrial look, zero awkward front ball knob!)
    for sz in (-0.318, -0.365):
        _add_cyl(bm, (0.125, 0.0, sz), (0.154, 0.0, sz), 0.011, 0.011, 6, 1)

    # 4. Flush chamfered front brand bezel integrated into CNC body at C.BRAND_POS (`Z = -0.365`)
    px, py, pz = C.BRAND_POS
    _add_box(bm, (px, py + 0.014, pz), (0.176, 0.022, 0.044), bev=0.004, segs=3, mat_idx=0)
    for sx in (-0.076, 0.076):
        _add_cyl(bm, (px + sx, py + 0.002, pz), (px + sx, py + 0.012, pz), 0.0040, 0.0040, 6, 1)

    vise_jaws = _finish_mesh("Hero_PrecisionVise_Jaws", bm, [mats["vise_steel"], mats["katana_spine_mirror"]], col, vise_root)
    staged["vise_jaws"] = vise_jaws

    # Neutral brushed silver laser-etched "GOYAL S MO" (EXACTLY Emission=0, strictly below subtitle band!)
    fc = bpy.data.curves.new("Brand_Vise_Curve", type="FONT")
    fc.body, fc.align_x, fc.align_y = C.BRAND_TEXT, "CENTER", "CENTER"
    fc.size, fc.extrude, fc.bevel_depth = 0.0185, 0.0009, 0.00025
    fc.space_character, fc.space_word = 1.06, 1.65
    brand_obj = bpy.data.objects.new("Hero_Brand_ViseText", fc)
    brand_obj.location = Vector((px, py + 0.0026, pz))
    brand_obj.rotation_euler = Euler((0.5 * math.pi, 0.0, 0.0), "XYZ")
    brand_obj.data.materials.append(mats["brand_laser_silver"])
    brand_obj.parent = vise_root
    _link(brand_obj, col)
    staged["brand_text"] = brand_obj
    return staged


def _create_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], sx: float, sy: float | None = None,
    spread_deg: float = 64.0,
) -> Any:
    """Create AREA light strictly enforcing `visible_camera=False, visible_glossy=False, visible_transmission=False`."""
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color = float(energy), color
    if sy is not None:
        ld.shape, ld.size, ld.size_y = "RECTANGLE", float(sx), float(sy)
    else:
        ld.shape, ld.size = "SQUARE", float(sx)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    d = Vector(tgt) - Vector(loc)
    obj.location = Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler((0.0, 0.0, 0.0), "XYZ")
    for attr in ("visible_camera", "visible_glossy", "visible_transmission"):
        if hasattr(obj, attr):
            setattr(obj, attr, False)
    return _link(obj, col)


def _build_lights(col: Any) -> dict[str, Any]:
    """V2 Mode D Lighting Rig: Cool 6200K Edge Key, Warm 2700K Shoji Rims, Grazing Cedar Wall-Wash & Vise/Tsuka Fill."""
    lights = {
        "key_steel_6200k": _create_area_light(col, "Env_Key_SteelEdge_6200K", (-0.64, -0.90, 0.78), (0.02, 0.0, 0.04), 54.0, (0.86, 0.94, 1.00), 0.95, 0.42, 68.0),
        "shoji_rim_left": _create_area_light(col, "Env_ShojiRim_Left_2700K", (-0.95, 1.05, 0.48), (-0.02, 0.0, 0.02), 48.0, (1.00, 0.64, 0.28), 0.72, 1.15, 74.0),
        "shoji_rim_right": _create_area_light(col, "Env_ShojiRim_Right_2700K", (0.98, 1.02, 0.50), (0.06, 0.0, 0.02), 50.0, (1.00, 0.66, 0.30), 0.72, 1.15, 74.0),
        "top_hamon_6000k": _create_area_light(col, "Env_Top_HamonKey_6000K", (0.06, -0.18, 1.02), (0.04, 0.0, 0.02), 36.0, (0.90, 0.96, 1.00), 0.85, 0.16, 56.0),
        "copper_kick": _create_area_light(col, "Env_Copper_Kick_3800K", (-0.42, -0.56, -0.14), (0.02, 0.0, 0.0), 22.0, (1.00, 0.84, 0.60), 0.46, 0.32, 62.0),
        "front_fill": _create_area_light(col, "Env_Front_ViseFill_5400K", (-0.18, -1.18, -0.12), (0.02, 0.0, -0.26), 30.0, (0.95, 0.97, 1.00), 0.95, 0.62, 82.0),
        # Warm grazing wall-washes illuminating Shou-Sugi-Ban charred cedar slats across rear, left-margin & right-wing (> sRGB 12)!
        "cedar_wall_wash": _create_area_light(col, "Env_CedarWallWash_2900K", (0.0, 0.85, 0.96), (0.0, 1.48, 0.06), 74.0, (1.00, 0.68, 0.34), 3.80, 0.55, 118.0),
        "cedar_wing_wash": _create_area_light(col, "Env_CedarWingWash_2900K", (1.28, 0.20, 0.92), (1.94, 0.25, 0.04), 52.0, (1.00, 0.68, 0.34), 0.45, 1.85, 102.0),
        "left_cedar_bounce": _create_area_light(col, "Env_LeftCedarBounce_2800K", (1.24, 0.26, 0.28), (1.94, 0.14, 0.02), 96.0, (1.00, 0.66, 0.32), 0.65, 2.05, 122.0),
    }
    fill_ld = lights["front_fill"].data
    for fr, en in ((1, 30.0), (536, 30.0), (537, 12.0), (792, 12.0), (793, 30.0), (C.TOTAL_FRAMES, 30.0)):
        fill_ld.energy = float(en)
        fill_ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(fill_ld, "CONSTANT")
    return lights


def build_environment(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V2 Mode D Dojo Bay, feathered studio specular cards, sleek CNC vise, GOYAL S MO plate & lights."""
    world = _build_world()
    arch = _build_dojo_architecture(col, mats)
    cards = _build_specular_softbox_cards(col, mats)
    vise = _build_precision_vise_and_brand(col, mats, local_roots["vise"])
    lights = _build_lights(col)
    return {"world": world, "arch": arch, "spec_cards": cards, "vise": vise, "lights": lights}
