"""hero_rpg_launcher.py — Dark Parkerized RPG-7 Launcher, Ribbed Walnut Heatshield, Unobstructed Stencil & Dark Steel Cradle."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_DIR = Path(__file__).resolve().parents[1]
_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_DIR.parents[1] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import rpg_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

GROUND_Z = -1.42


def _link_obj(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj.name not in col.objects:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _set_smooth(mesh: Any) -> None:
    if mesh.polygons:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()


def _import_glb_asset(glb_path: Path, root_name: str, col: Any, target_max_dim_m: float) -> tuple[Any, list[Any]]:
    """Import GLB via `cc0.import_3d_asset` preserving full internal hierarchy transforms."""
    asset_root = cc0.import_3d_asset(
        glb_path, root_name=root_name, collection=col, target_max_dim_m=target_max_dim_m, ground_z0=False,
    )
    meshes: list[Any] = []
    stack = [asset_root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH":
            meshes.append(cur)
    return asset_root, meshes


def _make_bmesh_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, smooth: bool = True) -> Any:
    """Create mesh object with Blender 5.3 safe order: append material BEFORE bm.to_mesh."""
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh)
    return _link_obj(col, obj, parent)


def _add_tube_segment(bm: Any, x0: float, x1: float, r_out: float, r_in: float, segs: int = 56) -> None:
    """Create a thick machined hollow cylinder concentric with +X (Z=0, Y=0)."""
    v_f_out, v_b_out, v_f_in, v_b_in = [], [], [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        cy, cz = math.cos(ang), math.sin(ang)
        v_f_out.append(bm.verts.new((x1, r_out * cy, r_out * cz)))
        v_b_out.append(bm.verts.new((x0, r_out * cy, r_out * cz)))
        v_f_in.append(bm.verts.new((x1, r_in * cy, r_in * cz)))
        v_b_in.append(bm.verts.new((x0, r_in * cy, r_in * cz)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((v_b_out[i], v_b_out[j], v_f_out[j], v_f_out[i]))
        bm.faces.new((v_f_in[i], v_f_in[j], v_b_in[j], v_b_in[i]))
        bm.faces.new((v_f_out[i], v_f_out[j], v_f_in[j], v_f_in[i]))
        bm.faces.new((v_b_in[i], v_b_in[j], v_b_out[j], v_b_out[i]))


def _strip_glb_front_artifacts(meshes: list[Any], l_root: Any, cutoff_x: float = -0.305) -> None:
    """Remove low-poly GLB front barrel & stray diagonal sight pin (`X > cutoff_x`) so CNC barrel & sights sit 100% clean."""
    bpy.context.view_layer.update()
    inv_l = l_root.matrix_world.inverted()
    for obj in meshes:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        to_local = inv_l @ obj.matrix_world
        kill_faces = [f for f in bm.faces if (to_local @ f.calc_center_median()).x > cutoff_x]
        if kill_faces:
            bmesh.ops.delete(bm, geom=kill_faces, context="FACES")
            bm.normal_update()
            bm.to_mesh(obj.data)
            obj.data.update()
        bm.free()


def _build_launcher_details(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Concentric dark parkerized front barrel, muzzle crown, clean top sights (ZERO diagonal pin!), ribbed walnut heatshield & trigger."""
    bm = bmesh.new()
    # Clean concentric matte parkerized charcoal gunmetal front barrel (-0.315..0.002) + muzzle ring + clamp bands
    _add_tube_segment(bm, -0.315, -0.022, 0.0258, 0.0202, segs=56)
    _add_tube_segment(bm, -0.024, 0.002, 0.0285, 0.0202, segs=56)
    _add_tube_segment(bm, -0.952, -0.892, 0.0440, 0.0375, segs=48)
    _add_tube_segment(bm, -0.618, -0.594, 0.0315, 0.0235, segs=48)
    _add_tube_segment(bm, -0.326, -0.304, 0.0315, 0.0235, segs=48)
    # Machined clamp bolts on heatshield retaining bands
    for bx in (-0.606, -0.315):
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0042, radius2=0.0042, depth=0.012,
            matrix=Matrix.Translation((bx, -0.031, -0.002)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        )
    # Clean authentic RPG-7 front iron sight base + hooded post at X=-0.048 (strictly +Z > 0.025, ZERO diagonal pin!)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.048, 0.0, 0.034)) @ Matrix.Diagonal((0.024, 0.013, 0.018, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.048, 0.0, 0.056)) @ Matrix.Diagonal((0.005, 0.005, 0.026, 1.0)))
    for sy in (-0.009, 0.009):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.048, sy, 0.058)) @ Matrix.Diagonal((0.010, 0.003, 0.030, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.048, 0.0, 0.072)) @ Matrix.Diagonal((0.010, 0.021, 0.003, 1.0)))
    # Top-mounted rear ladder sight block (-0.338, strictly +Z > 0.028)
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.338, 0.0, 0.044)) @ Matrix.Diagonal((0.030, 0.015, 0.032, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.338, 0.0, 0.068)) @ Matrix.Diagonal((0.006, 0.020, 0.022, 1.0)))
    collar = _make_bmesh_obj("RPG7_Machined_Barrel_And_Sights", bm, mats["tube_steel"], col, root)

    # Rich dark walnut/bakelite Soviet ribbed heat shield (-0.596..-0.324) with 14 cooling ribs
    bm_hs = bmesh.new()
    _add_tube_segment(bm_hs, -0.596, -0.324, 0.0288, 0.0225, segs=48)
    for k in range(14):
        ang = 2.0 * math.pi * k / 14.0
        rm = Matrix.Rotation(ang, 4, "X") @ Matrix.Translation((-0.460, 0.0, 0.0302))
        bmesh.ops.create_cube(bm_hs, size=1.0, matrix=rm @ Matrix.Diagonal((0.256, 0.0044, 0.0044, 1.0)))
    heatshield = _make_bmesh_obj(
        "RPG7_Ribbed_Heatshield", bm_hs, mats.get("heatshield_wood", mats["tube_steel"]), col, root,
    )

    # Animated steel trigger blade pivoted at C.TRIGGER_POS
    bm_tr = bmesh.new()
    bmesh.ops.create_cube(bm_tr, size=1.0, matrix=Matrix.Translation((0.0, 0.0, -0.015)) @ Matrix.Diagonal((0.007, 0.006, 0.032, 1.0)))
    bmesh.ops.bevel(bm_tr, geom=list(bm_tr.edges), offset=0.0012, segments=2, affect="EDGES")
    trig = _make_bmesh_obj("RPG7_Trigger", bm_tr, mats["warhead_cut"], col, root)
    trig.location = Vector(C.TRIGGER_POS)
    f_pull = int(C.EV["trigger_pull"])
    for f, deg in ((1, 0.0), (f_pull - 10, 0.0), (f_pull, 22.0), (f_pull + 16, 22.0), (f_pull + 38, 0.0)):
        trig.rotation_euler = Euler((0.0, math.radians(deg), 0.0), "XYZ")
        trig.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(trig, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"collar": collar, "heatshield": heatshield, "trigger": trig}


def _build_physical_stencil(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """100% unobstructed physical 3D military stencil 'GOYAL S MO RPG-7' on clean dark gunmetal barrel flank."""
    font_curve = bpy.data.curves.new(name="Stencil_GoyalSMo_Curve", type="FONT")
    font_curve.body = C.BRAND_MARK
    font_curve.align_x = "CENTER"
    font_curve.align_y = "CENTER"
    font_curve.size = 0.0096
    font_curve.space_character = 1.02
    font_curve.extrude = 0.0005
    font_curve.bevel_depth = 0.00010
    font_curve.bevel_resolution = 1
    font_curve.materials.append(mats["stencil_brand"])

    stencil = bpy.data.objects.new("RPG7_Channel_Stencil", font_curve)
    bx, by, bz = C.BRAND_POS
    stencil.location = Vector((bx, min(by, -0.0263), bz))
    stencil.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    return _link_obj(col, stencil, root)


def _build_compact_steel_cradle(col: Any, mats: dict[str, Any], root: Any) -> list[Any]:
    """Compact dark weathered parkerized steel proving-ground cradle strictly below launcher."""
    mount_root = bpy.data.objects.new("Launcher_Test_Mount", None)
    _link_obj(col, mount_root, root)
    objs: list[Any] = [mount_root]

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.47, 0.00, -0.135)) @ Matrix.Diagonal((0.38, 0.046, 0.026, 1.0)))
    for cx in (-0.61, -0.33):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, 0.00, -0.078)) @ Matrix.Diagonal((0.030, 0.056, 0.088, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, 0.00, -0.036)) @ Matrix.Diagonal((0.034, 0.068, 0.016, 1.0)))
        for bz in (-0.052, -0.095, -0.135):
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0068, radius2=0.0065, depth=0.014,
                matrix=Matrix.Translation((cx, -0.033, bz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
            )
            bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.0095, radius2=0.0095, depth=0.004,
                matrix=Matrix.Translation((cx, -0.029, bz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
            )
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.47, 0.00, -0.170)) @ Matrix.Diagonal((0.12, 0.036, 0.052, 1.0)))
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.036, radius2=0.028,
        depth=abs(GROUND_Z) - 0.145, matrix=Matrix.Translation((-0.47, 0.01, (GROUND_Z - 0.145) * 0.5)),
    )
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=32, radius1=0.22, radius2=0.18, depth=0.045,
        matrix=Matrix.Translation((-0.47, 0.01, GROUND_Z + 0.022)),
    )
    for k in range(6):
        ang = k * (math.pi / 3.0)
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.011, radius2=0.010, depth=0.018,
            matrix=Matrix.Translation((-0.47 + 0.155 * math.cos(ang), 0.01 + 0.155 * math.sin(ang), GROUND_Z + 0.048)),
        )
    bmesh.ops.bevel(bm, geom=list(bm.edges)[:20], offset=0.0018, segments=2, affect="EDGES")
    objs.append(_make_bmesh_obj("TestMount_Steel_Cradle", bm, mats["tube_steel"], col, mount_root))

    bm_legs = bmesh.new()
    leg_targets = [(-0.82, 0.34, GROUND_Z + 0.02), (-0.12, 0.36, GROUND_Z + 0.02), (-0.47, 0.48, GROUND_Z + 0.02)]
    hub = Vector((-0.47, 0.01, -0.44))
    for tx, ty, tz in leg_targets:
        p1 = Vector((tx, ty, tz))
        d = p1 - hub
        mid = (hub + p1) * 0.5
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm_legs, cap_ends=True, cap_tris=False, segments=16, radius1=0.018, radius2=0.015,
            depth=d.length, matrix=Matrix.Translation(mid) @ rot,
        )
    objs.append(_make_bmesh_obj("TestMount_Steel_Legs", bm_legs, mats["tube_steel"], col, mount_root))
    return objs


def _animate_launcher_recoil(root: Any) -> None:
    """Animate subtle recoilless tube kick at EV['booster_fire'] from rpg_contract.launcher_recoil_offset."""
    f0 = int(C.EV["booster_fire"])
    frames = sorted({1, f0 - 2} | set(range(f0, f0 + 68, 2)) | {C.TOTAL_FRAMES})
    for f in frames:
        dx, pitch_deg = C.launcher_recoil_offset(float(f))
        root.location = Vector((dx, 0.0, 0.0))
        root.rotation_euler = Euler((0.0, math.radians(-pitch_deg), 0.0), "XYZ")
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(root, interp="BEZIER", handle_type="AUTO_CLAMPED")


def build_launcher(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble dark parkerized RPG-7 launcher, walnut heatshield, 100% unobstructed stencil & dark steel cradle."""
    l_root = bpy.data.objects.new("RPG7_Launcher_Root", None)
    _link_obj(col, l_root, local_roots.get("launcher"))

    glb_path = _EP_DIR / "assets" / "rpg7_launcher.glb"
    glb_root, meshes = _import_glb_asset(glb_path, "Hero_RPG7_Root", col, C.LAUNCHER_LEN_M)
    glb_root.parent = l_root
    glb_root.scale = Vector((0.58, 1.0, 0.58))
    glb_root.location = Vector((-0.475, 0.0, 0.0205))
    glb_root.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")
    _strip_glb_front_artifacts(meshes, l_root, cutoff_x=-0.305)
    for obj in meshes:
        if obj.data.materials:
            obj.data.materials[0] = mats["tube_steel"]
        else:
            obj.data.materials.append(mats["tube_steel"])
        _set_smooth(obj.data)

    details = _build_launcher_details(col, mats, l_root)
    stencil = _build_physical_stencil(col, mats, l_root)
    mount = _build_compact_steel_cradle(col, mats, local_roots.get("stage"))
    _animate_launcher_recoil(l_root)

    return {
        "root": l_root, "glb_root": glb_root, "meshes": meshes,
        "stencil": stencil, "details": details, "mount": mount, "station": [],
    }
