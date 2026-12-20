"""cardoor_env.py — Mode C Outdoor Sunlit Desert Scrapyard, Cavity Fill, 5600K V8 Rim & Macro Coin Rim (<= 295 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cardoor_contract as C  # noqa: E402
import cc0_assets as A  # noqa: E402


def _finish_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    return obj


def _build_desert_terrain(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Build 128x128 sculpted desert dirt/gravel proving lane flat at Z=0 under test rigs & rolling dunes beyond."""
    bm = bmesh.new()
    n, half = 128, 30.0
    grid: list[list[Any]] = []
    for iy in range(n + 1):
        row = []
        y = -half + (2.0 * half) * (iy / n)
        for ix in range(n + 1):
            x = -half + (2.0 * half) * (ix / n)
            dx_pad = max(0.0, max(-2.5 - x, x - 5.0))
            dy_pad = max(0.0, max(-3.5 - y, y - 3.5))
            d_pad = math.hypot(dx_pad, dy_pad)
            blend = C.smoothstep(0.0, 5.5, d_pad)
            berm = 1.65 * C.smoothstep(4.5, 18.0, y) * (0.75 + 0.25 * math.sin(x * 0.22 + 0.6)) if y > 4.5 else 0.0
            micro = 0.012 * (math.sin(x * 2.1) * math.cos(y * 1.9)) * C.smoothstep(0.2, 2.2, d_pad)
            dunes = blend * (0.68 * math.sin(x * 0.14 + 0.5) * math.cos(y * 0.12 - 0.3) + 0.32 * math.sin(x * 0.31 - y * 0.24))
            z = max(-0.08, berm + dunes + micro) if d_pad > 0.0 else 0.0
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iy in range(n):
        for ix in range(n):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth = True
    return _finish_bm("Env_Desert_Proving_Lane", bm, mats["desert_ground"], col, parent)


def _import_glb_prop(
    filename: str, name: str, loc: tuple[float, float, float], rot_z_deg: float,
    target_max_dim: float, col: Any, parent: Any, override_mat: Any | None = None,
) -> Any | None:
    """Import real GLB prop cleanly (strips stray cameras/lights), scales to real-world size & grounds at loc.z."""
    path = _EP_ASSETS / filename
    if not path.is_file():
        return None
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = [o for o in bpy.data.objects if o not in pre]
    meshes = []
    for o in added:
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "MESH":
            meshes.append(o)
    if not meshes:
        return None
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    sc = target_max_dim / max(1e-4, max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z))
    ctr_xy = Vector((0.5 * (mn.x + mx.x), 0.5 * (mn.y + mx.y), mn.z))

    root = bpy.data.objects.new(name, None)
    root.location, root.rotation_euler, root.parent = loc, (0.0, 0.0, math.radians(rot_z_deg)), parent
    col.objects.link(root)
    for idx, mo in enumerate(meshes):
        bm = bmesh.new()
        bm.from_mesh(mo.data)
        mw = mo.matrix_world
        for v in bm.verts:
            v.co = ((mw @ v.co) - ctr_xy) * sc
        for f in bm.faces:
            f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        new_mesh = bpy.data.meshes.new(f"{name}_M{idx}")
        if override_mat is not None:
            new_mesh.materials.append(override_mat)
        else:
            for m in mo.data.materials:
                if m is not None:
                    new_mesh.materials.append(m)
        bm.to_mesh(new_mesh)
        bm.free()
        obj = bpy.data.objects.new(f"{name}_Part{idx}", new_mesh)
        obj.parent = root
        col.objects.link(obj)
    for o in added:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    return root


def _build_scrapyard_backstop(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Build distant weathered corrugated scrapyard wall panels & steel fence posts behind the proving lane."""
    objs = []
    bm = bmesh.new()
    for px in (-4.8, -2.4, 0.0, 2.4, 4.8, 7.2):
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.09, 0.09, 2.35), verts=res["verts"])
        bmesh.ops.translate(bm, vec=(px, 6.85, 1.15), verts=res["verts"])
    objs.append(_finish_bm("Env_Scrapyard_Posts", bm, mats["test_rig_steel"], col, parent))

    bm_w = bmesh.new()
    nx, nz, x0, x1 = 72, 6, -5.2, 7.6
    verts = [[bm_w.verts.new((x0 + (x1 - x0) * (ix / nx), 6.94 + 0.032 * math.sin(ix * 1.45), 0.02 + 2.15 * (iz / nz))) for ix in range(nx + 1)] for iz in range(nz + 1)]
    for iz in range(nz):
        for ix in range(nx):
            f = bm_w.faces.new((verts[iz][ix], verts[iz][ix + 1], verts[iz + 1][ix + 1], verts[iz + 1][ix]))
            f.smooth = True
    objs.append(_finish_bm("Env_Scrapyard_Corrugated_Wall", bm_w, mats["scrap_rust"], col, parent))
    return objs


def _make_area(name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], size_x: float, size_y: float, energy: float, color: tuple[float, float, float], col: Any) -> tuple[Any, Any]:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.size_y, ld.energy, ld.color = "RECTANGLE", size_x, size_y, energy, color
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    lo.visible_glossy = False
    lo.visible_transmission = False
    col.objects.link(lo)
    return ld, lo


def _setup_lighting(col: Any) -> dict[str, Any]:
    """Mode C Outdoor Sunlit Desert Scrapyard: 4K kloofendal EXR + 0.9deg golden sun + cavity fill + 5600K V8 rim + coin rim."""
    A.apply_hdri_world(asset_id=C.ASSET_IDS["hdri_sky"], res="4k", strength=1.05, rot_z_deg=42.0)

    sun_data = bpy.data.lights.new("Sun_Desert_Key", type="SUN")
    sun_data.energy, sun_data.color, sun_data.angle = 4.4, (1.0, 0.93, 0.82), math.radians(0.9)
    sun_obj = bpy.data.objects.new("Sun_Desert_Key", sun_data)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(-14.0), math.radians(-38.0))
    col.objects.link(sun_obj)

    _fd, fill_obj = _make_area("Area_Sky_Cutaway_Fill", (0.85, -3.20, 2.35), (66.0, 0.0, 0.0), 3.2, 1.6, 85.0, (0.76, 0.88, 1.0), col)
    _bd, bnc_obj = _make_area("Area_Sand_Bounce", (1.10, -1.60, 0.14), (152.0, 0.0, 0.0), 4.0, 1.2, 38.0, (1.0, 0.84, 0.64), col)

    # Cool-white top rim catchlight along Glock slide serrations & barrel hood in 0024 (f = 1..55)
    p_rim_d, p_rim_o = _make_area("Area_Pistol_Slide_Rim", (C.PISTOL_MUZZLE_X - 0.12, -0.18, C.DOOR_HIT_Z + 0.34), (24.0, 0.0, 0.0), 0.34, 0.09, 44.0, (0.86, 0.94, 1.0), col)
    p_rim_o.visible_glossy = True
    for fi in (1, 46, 62, C.TOTAL_FRAMES):
        p_rim_d.energy = float(44.0 * (1.0 - C.smoothstep(46.0, 62.0, float(fi))))
        p_rim_d.keyframe_insert("energy", frame=fi)

    # Controlled interior cavity fill + angled right inner-wall fill + targeted f=555..625 window motor fill (zero blowout!)
    cav_d, cav_obj = _make_area("Area_Door_Cavity_Interior", (0.075, -0.92, 0.92), (86.0, 0.0, 0.0), 0.44, 0.64, 0.0, (0.90, 0.95, 1.0), col)
    inw_d, inw_obj = _make_area("Area_Door_InnerWall_Fill", (0.015, -0.82, 0.94), (82.0, 0.0, -26.0), 0.36, 0.56, 0.0, (0.92, 0.96, 1.0), col)
    mot_d, mot_obj = _make_area("Area_Door_Motor_Bounce", (0.095, -0.55, 0.80), (84.0, 0.0, 4.0), 0.22, 0.20, 0.0, (1.0, 0.86, 0.62), col)
    for fi in (1, 160, 215, 250, 550, 575, 595, 615, 630, 730, 775, C.TOTAL_FRAMES):
        on_w = C.door_cutaway_open(float(fi)) * (1.0 - C.smoothstep(730.0, 775.0, float(fi)))
        mot_w = C.highlight_weights(float(fi))["window_motor"]
        cav_d.energy = float(10.0 * on_w)
        inw_d.energy = float(5.0 * on_w)
        mot_d.energy = float(3.5 * mot_w)
        cav_d.keyframe_insert("energy", frame=fi)
        inw_d.keyframe_insert("energy", frame=fi)
        mot_d.keyframe_insert("energy", frame=fi)

    # Controlled front-left V8 cast-iron warm bounce fill (preserves deep oily dark cast-iron crevices!)
    _ed, eng_obj = _make_area("Area_Engine_Detail_Fill", (1.42, -1.15, 1.18), (74.0, 0.0, -30.0), 0.90, 0.62, 36.0, (1.0, 0.91, 0.80), col)
    _eb, eng_bnc = _make_area("Area_V8_Warm_Bounce", (1.72, -0.88, 0.56), (132.0, 0.0, -24.0), 0.85, 0.55, 22.0, (1.0, 0.86, 0.68), col)

    # Crisp 5600K directional rim light separating dark oily sand-cast iron V8 & flat pulleys in 0835 / 0948 / 1045!
    rim_d = bpy.data.lights.new("Spot_V8_Cool_Steel_Rim", type="SPOT")
    rim_d.energy, rim_d.color = 310.0, (0.84, 0.92, 1.0)
    rim_d.spot_size, rim_d.spot_blend, rim_d.shadow_soft_size = math.radians(52.0), 0.45, 0.12
    rim_obj = bpy.data.objects.new("Spot_V8_Cool_Steel_Rim", rim_d)
    rim_obj.location = (1.32, 0.42, 1.62)
    rim_obj.rotation_euler = (math.radians(54.0), math.radians(18.0), math.radians(-118.0))
    col.objects.link(rim_obj)

    # Low raking warm grazing rim for dark metallic hammered coin & torn copper rim (ZERO flat top whiteout!)
    coin_d, coin_obj = _make_area("Area_Coin_Macro_Rim", (1.66, -0.36, 0.94), (72.0, 0.0, -64.0), 0.28, 0.18, 0.0, (1.0, 0.86, 0.64), col)
    coin_obj.visible_glossy = True
    for fi in (1, 1005, 1022, 1045, C.TOTAL_FRAMES):
        coin_d.energy = float(10.0 * C.smoothstep(1005.0, 1022.0, float(fi)))
        coin_d.keyframe_insert("energy", frame=fi)

    return {"sun": sun_obj, "fill": fill_obj, "bounce": bnc_obj, "pistol_rim": p_rim_o, "cavity_fill": cav_obj, "inner_wall_fill": inw_obj, "motor_bounce": mot_obj, "engine_fill": eng_obj, "engine_bounce": eng_bnc, "v8_rim": rim_obj, "coin_rim": coin_obj}


def build_environment(col: Any, mats: dict[str, Any], roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble full Mode C Sunlit Desert Scrapyard proving lane with real GLB rocks, barriers & drums."""
    env_root = roots["env"]
    ground = _build_desert_terrain(col, mats, env_root)
    lights = _setup_lighting(col)
    walls = _build_scrapyard_backstop(col, mats, env_root)

    props: list[Any] = []
    prop_specs = (
        ("barrier_glb", "Env_Blast_Barrier_L", (-1.85, 3.85, 0.0), 14.0, 2.20, None),
        ("barrier_glb", "Env_Blast_Barrier_C", (1.25, 4.35, 0.0), -6.0, 2.25, None),
        ("barrier_glb", "Env_Blast_Barrier_R", (4.15, 3.90, 0.0), -18.0, 2.20, None),
        ("barrel_glb", "Env_Scrap_Barrel_01", (-1.15, 2.35, 0.0), 22.0, 0.92, mats["scrap_rust"]),
        ("barrel_glb", "Env_Scrap_Barrel_02", (0.95, 2.65, 0.0), -44.0, 0.90, mats["scrap_rust"]),
        ("barrel_glb", "Env_Scrap_Barrel_03", (3.65, 2.20, 0.0), 68.0, 0.92, mats["scrap_rust"]),
        ("rock_glb", "Env_Desert_Boulder_L", (-3.10, 2.80, -0.04), 18.0, 1.45, mats["desert_rock"]),
        ("rock_glb", "Env_Desert_Boulder_C", (0.40, 5.20, -0.05), 112.0, 1.85, mats["desert_rock"]),
        ("rock_glb", "Env_Desert_Boulder_R", (4.85, 3.40, -0.05), -35.0, 1.65, mats["desert_rock"]),
    )
    for key, nm, loc, rz, dim, omat in prop_specs:
        p = _import_glb_prop(C.ASSET_IDS[key], nm, loc, rz, dim, col, env_root, omat)
        if p is not None:
            props.append(p)
    print(f"[Env] Mode C Sunlit Desert Scrapyard built ({len(props)} GLB props, 5600K V8 rim + macro coin rim).", flush=True)
    return {"ground": ground, "lights": lights, "walls": walls, "props": props}
