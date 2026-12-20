"""armor_env.py — V4 Calibrated Mode D Torchlit Armory, Planked Ironwood Bench (ZERO Foreground Rail/Bolts), Gunmetal Stand & Glare-Free `GOYAL S MO` (<= 330 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import armor_contract as C  # noqa: E402
import cc0_assets as cc0  # noqa: E402


def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _build_world() -> Any:
    """Indoor 4K `studio_small_09.exr` HDRI (V5 calibrated strength=0.50, clamped <=1.25, dark armory camera-ray gate)."""
    try:
        world = cc0.apply_hdri_world(
            C.ASSET_IDS["hdri_armory"], res="4k", strength=0.50, rot_z_deg=124.0,
            camera_bg_linear=(0.003, 0.004, 0.007), camera_bg_strength=0.45,
        )
        nt = world.node_tree
        n_env = next((n for n in nt.nodes if n.type == "TEX_ENVIRONMENT"), None)
        n_bg_ibl = next((n for n in nt.nodes if n.type == "BACKGROUND" and n.inputs["Color"].is_linked), None)
        n_mix_cam = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)
        n_lp = next((n for n in nt.nodes if n.type == "LIGHT_PATH"), None)
        if n_env and n_bg_ibl and n_mix_cam and n_lp:
            n_clamp = nt.nodes.new("ShaderNodeVectorMath")
            n_clamp.operation = "MINIMUM"
            n_clamp.inputs[1].default_value = (1.25, 1.25, 1.25)
            nt.links.new(n_env.outputs["Color"], n_clamp.inputs[0])
            nt.links.new(n_clamp.outputs["Vector"], n_bg_ibl.inputs["Color"])
            n_bg_tr = nt.nodes.new("ShaderNodeBackground")
            n_bg_tr.inputs["Color"].default_value = (0.032, 0.022, 0.014, 1.0)
            n_bg_tr.inputs["Strength"].default_value = 0.36
            n_mix_tr = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(n_lp.outputs["Is Transmission Ray"], n_mix_tr.inputs["Fac"])
            nt.links.new(n_bg_ibl.outputs["Background"], n_mix_tr.inputs[1])
            nt.links.new(n_bg_tr.outputs["Background"], n_mix_tr.inputs[2])
            nt.links.new(n_mix_tr.outputs["Shader"], n_mix_cam.inputs[1])
        return world
    except Exception as exc:  # noqa: BLE001
        print(f"[armor_env] HDRI offline fallback ({exc})", flush=True)
    world = bpy.context.scene.world or bpy.data.worlds.new("World_MedievalArmory")
    bpy.context.scene.world, world.use_nodes = world, True
    nt = world.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.010, 0.012, 0.018, 1.0), 0.55
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def _add_area_light(
    col: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float],
    energy: float, color: tuple[float, float, float], size: float, size_y: float | None = None,
    spread_deg: float = 64.0, visible_glossy: bool = False,
) -> Any:
    ldata = bpy.data.lights.new(name, type="AREA")
    ldata.energy, ldata.color = energy, color
    ldata.shape = "RECTANGLE" if size_y else "DISK"
    ldata.size = size
    if size_y:
        ldata.size_y = size_y
    if hasattr(ldata, "spread"):
        ldata.spread = math.radians(spread_deg)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    lobj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lobj.visible_camera = False
    lobj.visible_glossy = visible_glossy
    lobj.visible_transmission = False
    col.objects.link(lobj)
    return lobj


def _add_point_light(
    col: Any, name: str, loc: tuple[float, float, float], energy: float,
    color: tuple[float, float, float], radius: float = 0.045, visible_glossy: bool = True,
) -> Any:
    ldata = bpy.data.lights.new(name, type="POINT")
    ldata.energy, ldata.color, ldata.shadow_soft_size = energy, color, radius
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    lobj.visible_camera = False
    lobj.visible_glossy = visible_glossy
    lobj.visible_transmission = False
    col.objects.link(lobj)
    return lobj


def _animate_torch_flicker(lobj: Any, base_e: float, amp: float, phase: float) -> None:
    for f in range(1, C.TOTAL_FRAMES + 1, 12):
        t = f / float(C.FPS)
        flick = math.sin(t * 5.8 + phase) * 0.6 + math.sin(t * 11.3 + phase * 1.7) * 0.4
        lobj.data.energy = max(3.0, base_e + amp * flick)
        lobj.data.keyframe_insert("energy", frame=f)


def _keyframe_energy(lobj: Any, pairs: tuple[tuple[int, float], ...]) -> None:
    for f, val in pairs:
        lobj.data.energy = float(val)
        lobj.data.keyframe_insert("energy", frame=f)


def _build_lighting(col: Any) -> list[Any]:
    """V5 Calibrated Mode D Armory: ALL broad AREA lights `visible_glossy=False` + 1 tight 0.14m flute glint pin (ZERO washout!)."""
    key_steel = _add_area_light(col, "Key_Steel_5800K", (-0.92, -0.82, 0.72), (0.00, 0.0, 0.00), 13.0, (0.88, 0.94, 1.00), 0.58, None, 56.0, False)
    flute_rake = _add_area_light(col, "Rake_Flute_Specular", (-0.48, 0.46, 0.64), (0.00, 0.0, 0.00), 10.0, (0.84, 0.91, 1.00), 0.44, None, 50.0, False)
    fill_cool = _add_area_light(col, "Fill_Macro_Steel", (-0.42, -1.12, 0.14), (0.02, 0.0, -0.02), 3.4, (0.84, 0.90, 1.00), 0.72, None, 70.0, False)
    rim_top = _add_area_light(col, "Rim_Slate_Top", (0.20, 0.28, 1.04), (0.04, 0.0, 0.02), 9.0, (0.80, 0.88, 1.00), 0.54, None, 56.0, False)
    # Single small tight 0.14m rim pin for crisp Gothic flute specular glints (ZERO giant white glossy cards!)
    flute_pin = _add_area_light(col, "Glint_Flute_Pin", (-0.58, 0.42, 0.80), (0.00, 0.0, 0.00), 5.5, (0.90, 0.95, 1.00), 0.14, None, 36.0, True)

    # Glare-free diffuse fill on gunmetal stand, `GOYAL S MO` & pancake shelf
    brand_fill = _add_area_light(col, "Fill_Stand_Base", (-0.44, -0.78, -0.08), C.BRAND_POS, 5.2, (0.94, 0.96, 1.00), 0.44, None, 60.0, False)
    shelf_rim = _add_area_light(col, "Rim_Pancake_Shelf", (-0.36, -0.44, 0.05), C.PANCAKE_REST_POS, 3.0, (1.00, 0.84, 0.66), 0.28, None, 48.0, False)

    # Flickering 2300K side-wall torchlight bounce + stone vault depth (`visible_glossy=False` across all broad area cards)
    torch_l = _add_area_light(col, "Rim_Torch_Amber_L", (-0.74, 0.78, 0.42), (0.02, 0.0, 0.00), 14.0, (1.00, 0.40, 0.09), 0.52, None, 64.0, False)
    torch_r = _add_area_light(col, "Rim_Torch_Amber_R", (0.84, 0.66, 0.38), (0.08, 0.0, -0.02), 12.0, (1.00, 0.38, 0.08), 0.52, None, 64.0, False)
    wall_wash_l = _add_area_light(col, "Wall_Torch_Wash", (-0.42, 0.90, 0.26), (-0.38, 1.56, 0.18), 30.0, (1.00, 0.45, 0.12), 0.84, 0.64, 86.0, False)
    wall_wash_r = _add_area_light(col, "Wall_Torch_Wash_R", (1.10, 0.68, 0.34), (1.72, 1.48, 0.22), 44.0, (1.00, 0.42, 0.11), 0.92, 0.72, 90.0, False)
    _animate_torch_flicker(torch_l, 14.0, 2.5, 0.0)
    _animate_torch_flicker(torch_r, 12.0, 2.2, 2.1)
    _animate_torch_flicker(wall_wash_l, 30.0, 4.0, 4.2)
    _animate_torch_flicker(wall_wash_r, 44.0, 5.5, 1.3)

    # Calibrated Shot 1A macro accent (4.5W aimed strictly at bullet side so dark fluted Gothic steel reads cleanly behind!)
    hook_acc = _add_area_light(col, "Key_Hook_Bullet_Steel", (-0.22, -0.34, 0.16), (-0.088, 0.00, 0.00), 4.5, (0.94, 0.96, 1.00), 0.22, None, 44.0, False)
    _keyframe_energy(hook_acc, ((1, 4.5), (77, 4.5), (79, 0.0), (C.TOTAL_FRAMES, 0.0)))

    # Sculpted warm cortical bone & muted blue-grey cartilage lighting for Beat 2B/3 (f<=1060 locked!)
    rib_key = _add_area_light(col, "Key_Rib_Cutaway", (-0.08, -0.72, 0.48), (0.08, -0.02, 0.00), 0.8, (0.96, 0.90, 0.80), 0.42, None, 54.0, False)
    rib_back = _add_area_light(col, "Back_Rib_Glow", (0.28, 0.48, 0.12), (0.08, -0.02, 0.00), 1.4, (0.96, 0.66, 0.40), 0.44, None, 56.0, False)
    _keyframe_energy(rib_key, ((1, 0.8), (838, 0.8), (842, 5.5), (1060, 5.5), (1064, 2.2), (C.TOTAL_FRAMES, 2.2)))
    _keyframe_energy(rib_back, ((1, 1.4), (838, 1.4), (842, 5.2), (1060, 5.2), (1064, 4.4), (C.TOTAL_FRAMES, 4.4)))

    # Dedicated specular-only wet-marrow glint pin (visible_diffuse=False -> wet Coat glints ONLY, ZERO salmon diffuse wash; 0.0W at f<=930 & f>=1061!)
    snap_pt = _add_point_light(col, "Accent_Rib_Snap_Marrow", (0.036, -0.215, 0.030), 0.0, (1.00, 0.80, 0.66), radius=0.025, visible_glossy=True)
    snap_pt.visible_diffuse = False
    _keyframe_energy(snap_pt, ((1, 0.0), (916, 0.0), (930, 0.0), (945, 1.8), (986, 1.8), (1015, 1.8), (1058, 1.4), (1061, 0.0), (C.TOTAL_FRAMES, 0.0)))

    # Tight transient molten amber-gold steel-contact flash (f=191..206)
    imp_pt = _add_point_light(col, "Flash_Impact_Spark", (-0.024, -0.014, 0.006), 0.0, (1.00, 0.42, 0.04), radius=0.014, visible_glossy=True)
    _keyframe_energy(imp_pt, ((1, 0.0), (190, 0.0), (193, 24.0), (197, 14.0), (206, 0.0), (C.TOTAL_FRAMES, 0.0)))

    return [
        key_steel, flute_rake, fill_cool, rim_top, flute_pin, brand_fill, shelf_rim,
        torch_l, torch_r, wall_wash_l, wall_wash_r, hook_acc, rib_key, rib_back, snap_pt, imp_pt,
    ]


def _add_box(bm: Any, ctr: tuple[float, float, float], dims: tuple[float, float, float], mat_idx: int, bev: float = 0.003) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(res)
    for v in res:
        v.co = Vector((v.co.x * dims[0] + ctr[0], v.co.y * dims[1] + ctr[1], v.co.z * dims[2] + ctr[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        bres = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
        vset.update(bres.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _add_hex_bolt(bm: Any, ctr: tuple[float, float, float], radius: float, height: float, mat_idx: int) -> None:
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=radius, radius2=radius, depth=height)["verts"]
    vset = set(res)
    for v in res:
        v.co = Vector((v.co.x + ctr[0], v.co.y + ctr[1], v.co.z + ctr[2]))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, False


def _add_extruded_poly(bm: Any, xy_pts: list[tuple[float, float]], z0: float, z1: float, mat_idx: int, bev: float = 0.004) -> None:
    bot = [bm.verts.new((x, y, z0)) for x, y in xy_pts]
    top = [bm.verts.new((x, y, z1)) for x, y in xy_pts]
    vset = set(bot) | set(top)
    n = len(xy_pts)
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        bres = bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
        vset.update(bres.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def _build_armory_vault(col: Any, mats: dict[str, Any], env_root: Any) -> list[Any]:
    """Heavy dark planked medieval ironwood bench (ZERO foreground chrome rail/bolts!) + dressed ashlar Gothic stone vault."""
    objs: list[Any] = []

    # 7 beveled heavy dark medieval ironwood planks with crisp dark shadow seams + dark sub-plank backing (ZERO rail/bolts!)
    bm_t = bmesh.new()
    plank_w = 0.282
    for pi in range(7):
        py = -0.88 + pi * (plank_w + 0.006)
        _add_box(bm_t, (0.14, py, C.Z_BENCH_TOP - 0.070), (3.00, plank_w, 0.14), mat_idx=0, bev=0.007)
    _add_box(bm_t, (0.14, 0.0, C.Z_BENCH_TOP - 0.078), (2.98, 2.02, 0.12), mat_idx=0, bev=0.0)
    objs.append(_finish_mesh("Armory_Ironwood_Bench", bm_t, [mats["armory_bench"]], col, env_root))

    # Medieval ashlar stone vaulted rear & right walls with Gothic pilasters & carved cornice
    bm_w = bmesh.new()
    _add_box(bm_w, (0.14, 1.66, 0.45), (5.40, 0.24, 3.60), mat_idx=0, bev=0.0)
    _add_box(bm_w, (2.25, 0.20, 0.45), (0.24, 3.20, 3.60), mat_idx=0, bev=0.0)
    for px in (-1.38, -0.54, 0.56, 1.38, 2.02):
        _add_box(bm_w, (px, 1.46, 0.45), (0.26, 0.22, 3.40), mat_idx=0, bev=0.012)
        _add_box(bm_w, (px, 1.42, 0.88), (0.32, 0.26, 0.10), mat_idx=0, bev=0.008)
    for py in (-0.35, 0.55, 1.32):
        _add_box(bm_w, (2.06, py, 0.45), (0.22, 0.26, 3.40), mat_idx=0, bev=0.012)
        _add_box(bm_w, (2.02, py, 0.86), (0.26, 0.32, 0.10), mat_idx=0, bev=0.008)
    _add_box(bm_w, (2.04, 0.48, 0.94), (0.22, 2.40, 0.16), mat_idx=0, bev=0.010)
    _add_box(bm_w, (0.14, 1.44, 0.96), (5.30, 0.22, 0.14), mat_idx=0, bev=0.010)
    _add_box(bm_w, (0.14, 1.48, -0.22), (5.30, 0.18, 0.18), mat_idx=0, bev=0.008)
    objs.append(_finish_mesh("Armory_Stone_Vault", bm_w, [mats["armory_stone"]], col, env_root))
    return objs


def _build_forged_stand_and_brand(col: Any, mats: dict[str, Any], stand_root: Any) -> list[Any]:
    """Dark forged gunmetal iron armor stand + dark matte gunmetal plaque + glare-free matte silver `GOYAL S MO`."""
    objs: list[Any] = []
    cx = 0.5 * (C.TORSO_X0 + C.TORSO_X1)
    yaw = math.radians(C.BRAND_NORMAL_YAW_DEG)
    nx, ny = math.sin(yaw), -math.cos(yaw)

    bm = bmesh.new()
    _add_box(bm, (cx - 0.048, 0.0, C.Z_BENCH_TOP + 0.0135), (0.40, 0.37, 0.027), mat_idx=0, bev=0.004)
    for bx in (cx - 0.210, cx + 0.115):
        for by in (-0.152, 0.152):
            _add_hex_bolt(bm, (bx, by, C.Z_BENCH_TOP + 0.029), 0.009, 0.008, mat_idx=0)

    bx_p, by_p = C.BRAND_POS[0], C.BRAND_POS[1]
    rhs = bx_p * nx + by_p * ny - 0.008
    x_min, x_max, y_min, y_max = -0.112, 0.258, -0.168, 0.155
    y_cham_l = (rhs - x_min * nx) / ny
    x_cham_r = (rhs - y_min * ny) / nx
    plinth_poly = [(x_min, y_cham_l), (x_cham_r, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)]
    _add_extruded_poly(bm, plinth_poly, C.Z_BENCH_TOP + 0.027, C.Z_STAND_SHELF, mat_idx=0, bev=0.004)

    # Recessed low-profile dark gunmetal torso cradle flush with plinth shelf (ZERO stubby rib-mount blocks!)
    _add_box(bm, (cx + 0.005, 0.0, C.Z_STAND_SHELF + 0.002), (0.16, 0.20, 0.008), mat_idx=0, bev=0.002)
    objs.append(_finish_mesh("Hero_Forged_Armor_Stand", bm, [mats["stand_steel"]], col, stand_root))

    # Dark matte gunmetal nameplate backing (`Roughness 0.64`) + tarnished antique-brass rivets
    bm_p = bmesh.new()
    _add_box(bm_p, (0.0, 0.0, 0.0), (0.132, 0.008, 0.032), mat_idx=0, bev=0.002)
    for rx_r in (-0.059, 0.059):
        res_r = bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=0.0020)["verts"]
        rset = set(res_r)
        for v in res_r:
            v.co = Vector((v.co.x + rx_r, v.co.y * 0.35 - 0.0038, v.co.z))
        for f in bm_p.faces:
            if all(v in rset for v in f.verts):
                f.material_index, f.smooth = 1, True
    plaque = _finish_mesh("Hero_Stand_Brand_Plaque", bm_p, [mats["brand_plaque"], mats["buckle_brass"]], col, stand_root)
    plaque.location = (bx_p - nx * 0.004, by_p - ny * 0.004, C.BRAND_POS[2])
    plaque.rotation_euler = Euler((0.0, 0.0, yaw), "XYZ")
    objs.append(plaque)

    # Physical 3D extruded neutral matte silver `GOYAL S MO` strictly proud on dark matte plaque (`Roughness 0.38, Em 0.0`)
    fdata = bpy.data.curves.new("Hero_Stand_Brand_Text_Curve", type="FONT")
    fdata.body, fdata.align_x, fdata.align_y = C.BRAND_TEXT, "CENTER", "CENTER"
    fdata.size, fdata.space_character = 0.0168, 1.06
    fdata.extrude, fdata.bevel_depth, fdata.bevel_resolution = 0.0014, 0.00025, 2
    font_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    if font_path.is_file():
        fdata.font = bpy.data.fonts.load(str(font_path))
    fobj = bpy.data.objects.new("Hero_Stand_Brand_GOYAL_S_MO", fdata)
    fobj.data.materials.append(mats["brand_silver"])
    fobj.parent = stand_root
    col.objects.link(fobj)
    fobj.location = (bx_p + nx * 0.0028, by_p + ny * 0.0028, C.BRAND_POS[2])
    fobj.rotation_euler = Euler((math.radians(90.0), 0.0, yaw), "XYZ")
    objs.append(fobj)
    return objs


def build_environment(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V4 calibrated HDRI world, Mode D flickering torchlit lighting, stone vault, planked bench & gunmetal stand."""
    world = _build_world()
    lights = _build_lighting(col)
    vault = _build_armory_vault(col, mats, roots["env"])
    stand = _build_forged_stand_and_brand(col, mats, roots["stand"])
    return {"world": world, "lights": lights, "vault": vault, "stand": stand}
