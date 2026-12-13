"""hero_torpedo.py — Smooth Matte Mk-48 ADCAP Torpedo, Shrouded Pump-Jet & Camera-Facing CNC Cutaway (<= 340 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import torpedo_contract as C  # noqa: E402

ASSETS_DIR = _EP_SRC.parent / "assets"
PROPELLER_GLB = ASSETS_DIR / "marine_propeller_real.glb"
_ROT_Y90 = Matrix.Rotation(math.pi * 0.5, 4, "Y")

# Cutaway window bounds (facing -Y camera side: ang in [0, 2*pi], 122..238 deg centered at 180 deg -> cos=-1)
CUT_X0, CUT_X1 = 0.86, 2.22
CUT_A0, CUT_A1 = math.radians(122.0), math.radians(238.0)


def _hull_radius(x: float) -> float:
    """Authentic continuous Mk-48 ADCAP outer hull radius profile along X in [-2.84, +2.90]m."""
    r = C.TORPEDO_RADIUS_M
    if x < -1.60:
        u = C.clamp((x + 2.84) / 1.24, 0.0, 1.0)
        return r * (0.18 + 0.82 * (u ** 0.58))
    if x > 2.28:
        u = C.clamp((x - 2.28) / 0.62, 0.0, 1.0)
        return r * max(0.14, max(0.0, math.cos(u * math.pi * 0.47)) ** 0.78)
    return r


def _set_smooth_weighted(obj: Any, add_weighted: bool = True) -> None:
    if obj.type != "MESH" or obj.data is None:
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if add_weighted:
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True


def _import_glb_meshes(glb_path: Path, col: Any) -> list[Any]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    meshes: list[Any] = []
    for o in [obj for obj in bpy.data.objects if obj not in before]:
        if o.type == "MESH":
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
            meshes.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    return meshes


def _create_bmesh_obj(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any, weighted: bool = False) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mat_list:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    _set_smooth_weighted(obj, add_weighted=weighted)
    return obj


def _make_cyl(name: str, x: float, y: float, z: float, r1: float, r2: float, depth: float, segs: int, mat: Any, col: Any, parent: Any) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth, matrix=Matrix.Translation((x, y, z)) @ _ROT_Y90)
    return _create_bmesh_obj(name, bm, [mat], col, parent)


def _build_lathe_hull(name: str, mats: dict[str, Any], col: Any, parent: Any, with_cutaway: bool) -> Any:
    """Build silky-smooth 64x76 continuous Mk-48 hull (zero caterpillar seams); optionally carve -Y CNC window."""
    xs = (
        [C.lerp(-2.84, -1.60, i / 20.0) for i in range(20)]
        + [C.lerp(-1.60, CUT_X0, i / 28.0) for i in range(28)]
        + [C.lerp(CUT_X0, CUT_X1, i / 18.0) for i in range(18)]
        + [C.lerp(CUT_X1, 2.90, i / 17.0) for i in range(18)]
    )
    na = 64
    bm = bmesh.new()
    rings = [
        [bm.verts.new((x, _hull_radius(x) * math.cos(2.0 * math.pi * ia / na), _hull_radius(x) * math.sin(2.0 * math.pi * ia / na))) for ia in range(na)]
        for x in xs
    ]

    for ix in range(len(xs) - 1):
        xm = 0.5 * (xs[ix] + xs[ix + 1])
        for ia in range(na):
            ia2 = (ia + 1) % na
            am = 2.0 * math.pi * (ia + 0.5) / float(na)
            if with_cutaway and (CUT_X0 <= xm <= CUT_X1) and (CUT_A0 <= am <= CUT_A1):
                continue
            bm.faces.new((rings[ix][ia], rings[ix + 1][ia], rings[ix + 1][ia2], rings[ix][ia2])).material_index = 0

    # Cap flat sonar nose face & tail hub cleanly
    nose_c = bm.verts.new((2.90, 0.0, 0.0))
    tail_c = bm.verts.new((-2.84, 0.0, 0.0))
    for ia in range(na):
        ia2 = (ia + 1) % na
        bm.faces.new((rings[-1][ia], nose_c, rings[-1][ia2])).material_index = 1
        bm.faces.new((rings[0][ia2], tail_c, rings[0][ia])).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    obj = _create_bmesh_obj(name, bm, [mats["torpedo_olive"], mats["torpedo_cut"]], col, parent, weighted=False)
    if with_cutaway:
        sol = obj.modifiers.new("SolidWall", "SOLIDIFY")
        sol.thickness, sol.offset, sol.material_offset_rim, sol.material_offset = 0.024, -1.0, 1, 1
        bev = obj.modifiers.new("CNCBevel", "BEVEL")
        bev.width, bev.segments, bev.limit_method, bev.angle_limit = 0.004, 2, "ANGLE", math.radians(38.0)
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    return obj


def _build_cutaway_hatch(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Curved solid CNC outer hatch matching the exact -Y cutaway window (smooth slide-open/close)."""
    bm = bmesh.new()
    sx, sa = 14, 18
    g_out, g_in = [], []
    for ix in range(sx + 1):
        x = C.lerp(CUT_X0, CUT_X1, ix / float(sx))
        ro, ri = _hull_radius(x) + 0.001, _hull_radius(x) - 0.022
        r_o, r_i = [], []
        for ia in range(sa + 1):
            ang = C.lerp(CUT_A0, CUT_A1, ia / float(sa))
            r_o.append(bm.verts.new((x, ro * math.cos(ang), ro * math.sin(ang))))
            r_i.append(bm.verts.new((x, ri * math.cos(ang), ri * math.sin(ang))))
        g_out.append(r_o)
        g_in.append(r_i)
    for ix in range(sx):
        for ia in range(sa):
            bm.faces.new((g_out[ix][ia], g_out[ix + 1][ia], g_out[ix + 1][ia + 1], g_out[ix][ia + 1])).material_index = 0
            bm.faces.new((g_in[ix][ia + 1], g_in[ix + 1][ia + 1], g_in[ix + 1][ia], g_in[ix][ia])).material_index = 1
    for ix in range(sx):
        for ia in (0, sa):
            vs = (g_out[ix][ia], g_in[ix][ia], g_in[ix + 1][ia], g_out[ix + 1][ia])
            bm.faces.new(vs if ia == 0 else tuple(reversed(vs))).material_index = 1
    for ia in range(sa):
        for ix in (0, sx):
            vs = (g_out[ix][ia], g_out[ix][ia + 1], g_in[ix][ia + 1], g_in[ix][ia])
            bm.faces.new(vs if ix == 0 else tuple(reversed(vs))).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _create_bmesh_obj("Torpedo_Nose_Hatch", bm, [mats["torpedo_olive"], mats["torpedo_cut"]], col, parent, weighted=True)


def _build_pumpjet_and_fins(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any, list[Any]]:
    """Build shrouded Mk-48 pump-jet ring, 4 hydrodynamic tail fins & real sculpted contra-rotating bronze props."""
    parts: list[Any] = []
    # 1. Annular shrouded pump-jet duct (X=-2.84..-2.44m, R=0.256m, solid wall thickness)
    bm_sh = bmesh.new()
    segs = 48
    r_out, r_in = 0.258, 0.236
    x0, x1 = -2.84, -2.42
    ro0 = [bm_sh.verts.new((x0, r_out * math.cos(2 * math.pi * i / segs), r_out * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    ro1 = [bm_sh.verts.new((x1, r_out * math.cos(2 * math.pi * i / segs), r_out * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    ri0 = [bm_sh.verts.new((x0, r_in * math.cos(2 * math.pi * i / segs), r_in * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    ri1 = [bm_sh.verts.new((x1, r_in * math.cos(2 * math.pi * i / segs), r_in * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm_sh.faces.new((ro0[i], ro1[i], ro1[j], ro0[j]))
        bm_sh.faces.new((ri0[j], ri1[j], ri1[i], ri0[i]))
        bm_sh.faces.new((ro0[j], ri0[j], ri0[i], ro0[i]))
        bm_sh.faces.new((ro1[i], ri1[i], ri1[j], ro1[j]))
    bmesh.ops.recalc_face_normals(bm_sh, faces=list(bm_sh.faces))
    parts.append(_create_bmesh_obj("Torpedo_PumpJet_Shroud", bm_sh, [mats["torpedo_olive"]], col, parent, weighted=True))

    # 2. Four cruciform tail stabilizer fins bridging fuselage to shroud
    bm_fin = bmesh.new()
    for ang_deg in (0.0, 90.0, 180.0, 270.0):
        m = Matrix.Rotation(math.radians(ang_deg), 4, "X") @ Matrix.Translation((-2.38, 0.0, 0.165)) @ Matrix.Diagonal((0.48, 0.022, 0.18, 1.0))
        bmesh.ops.create_cube(bm_fin, size=1.0, matrix=m)
    parts.append(_create_bmesh_obj("Torpedo_Tail_Fins", bm_fin, [mats["torpedo_cut"]], col, parent, weighted=True))

    # 3. Real sculpted 4-blade `marine_propeller_real.glb` contra-rotating bronze screws inside shroud
    props: list[Any] = []
    scl = 0.43 / 5.18
    for idx, (px, my) in enumerate(((-2.56, 1.0), (-2.72, -1.0))):
        imported = _import_glb_meshes(PROPELLER_GLB, col)
        if not imported:
            raise RuntimeError(f"Failed to import {PROPELLER_GLB}")
        p_obj = imported[0]
        p_obj.name = f"Torpedo_Propeller_{'Fore' if idx == 0 else 'Aft'}"
        p_obj.data.transform(Matrix.Diagonal((scl, scl * my, scl, 1.0)) @ _ROT_Y90 @ p_obj.matrix_world)
        if my < 0.0:
            p_obj.data.flip_normals()
        p_obj.matrix_world = Matrix.Identity(4)
        p_obj.data.update()
        _set_smooth_weighted(p_obj, add_weighted=False)
        if len(p_obj.data.materials) == 0:
            p_obj.data.materials.append(mats["bronze_prop"])
        else:
            p_obj.data.materials[0] = mats["bronze_prop"]
        p_obj.parent, p_obj.location = parent, (px, 0.0, 0.0)
        props.append(p_obj)
    return props[0], props[1], parts


def _build_internal_fuse_bay(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """High-contrast CNC magnetic-fuse bay: dark liner, titanium bulkheads, 3 glowing copper coils, emerald PCB & wiring."""
    bay_objs: list[Any] = []
    # Dark interior backing chamber on +Y half so coils & PCB pop cleanly
    bm_liner = bmesh.new()
    bmesh.ops.create_cone(
        bm_liner, cap_ends=True, cap_tris=False, segments=32, radius1=0.226, radius2=0.214, depth=1.50,
        matrix=Matrix.Translation((1.54, 0.0, 0.0)) @ _ROT_Y90,
    )
    bmesh.ops.bisect_plane(
        bm_liner, geom=list(bm_liner.verts) + list(bm_liner.edges) + list(bm_liner.faces),
        plane_co=(1.54, 0.02, 0.0), plane_no=(0.0, 1.0, 0.0), clear_inner=True, clear_outer=False,
    )
    bay_objs.append(_create_bmesh_obj("Torpedo_Bay_Liner", bm_liner, [mats["keel_steel"]], col, parent))

    # Machined titanium transverse bulkheads + PBXN-103 main charge + brass booster + permalloy core
    for idx, (bx, rad) in enumerate(((0.84, 0.242), (1.26, 0.238), (2.23, 0.232))):
        bay_objs.append(_make_cyl(f"Torpedo_Bulkhead_{idx}", bx, 0.0, 0.0, rad, rad, 0.036, 36, mats["torpedo_cut"], col, parent))
    warhead = _make_cyl("Torpedo_PBXN103_Warhead", 1.05, 0.0, 0.0, 0.208, 0.208, 0.36, 32, mats["warhead_charge"], col, parent)
    bay_objs.append(warhead)
    bay_objs.append(_make_cyl("Torpedo_Booster_Detonator", 1.32, -0.02, 0.01, 0.056, 0.044, 0.14, 24, mats["bronze_prop"], col, parent))
    bay_objs.append(_make_cyl("Torpedo_Fluxgate_Core", 1.78, -0.03, 0.03, 0.048, 0.048, 0.86, 24, mats["torpedo_cut"], col, parent))

    # 3 lush multi-turn 3D copper fluxgate solenoid coils facing camera cleanly
    coil_objs: list[Any] = []
    for c_idx, cx in enumerate((1.48, 1.76, 2.04)):
        cd = bpy.data.curves.new(f"Flux_Coil_{c_idx}", "CURVE")
        cd.dimensions, cd.bevel_depth, cd.bevel_resolution = "3D", 0.015, 6
        sp = cd.splines.new("POLY")
        turns, total_pts = 7, 112
        sp.points.add(total_pts - 1)
        for i in range(total_pts):
            t = i / float(total_pts - 1)
            ang = 2.0 * math.pi * turns * t
            sp.points[i].co = ((cx - 0.095) + 0.19 * t, -0.03 + 0.102 * math.cos(ang), 0.03 + 0.102 * math.sin(ang), 1.0)
        cd.materials.append(mats["copper_coil"])
        co = bpy.data.objects.new(f"Torpedo_Magnetic_Coil_{c_idx}", cd)
        co.parent = parent
        col.objects.link(co)
        coil_objs.append(co)
        coil_objs.append(_make_cyl(f"Torpedo_Coil_Collar_{c_idx}", cx, -0.03, 0.03, 0.122, 0.122, 0.018, 28, mats["bronze_prop"], col, parent))

    # Military emerald-green PCB + dark IC chips tilted toward -Y camera + 4 copper/gold 3D spline signal conduits
    bm_pcb = bmesh.new()
    pcb_rot = Matrix.Rotation(math.radians(22.0), 4, "X")
    bmesh.ops.create_cube(bm_pcb, size=1.0, matrix=Matrix.Translation((1.74, -0.075, -0.118)) @ pcb_rot @ Matrix.Diagonal((0.82, 0.16, 0.018, 1.0)))
    bay_objs.append(_create_bmesh_obj("Torpedo_Fuse_PCB", bm_pcb, [mats["torpedo_pcb"]], col, parent))
    bm_ic = bmesh.new()
    for ix in (1.46, 1.66, 1.86, 2.04):
        bmesh.ops.create_cube(bm_ic, size=1.0, matrix=Matrix.Translation((ix, -0.088, -0.100)) @ pcb_rot @ Matrix.Diagonal((0.085, 0.075, 0.022, 1.0)))
    bay_objs.append(_create_bmesh_obj("Torpedo_PCB_ICs", bm_ic, [mats["keel_steel"]], col, parent))

    for w_idx, z_off in enumerate((-0.095, -0.045, 0.105, 0.140)):
        wd = bpy.data.curves.new(f"Fuse_Wire_{w_idx}", "CURVE")
        wd.dimensions, wd.bevel_depth, wd.bevel_resolution = "3D", 0.0085, 4
        sp = wd.splines.new("BEZIER")
        pts = ((1.26, -0.08, z_off * 0.6), (1.52, -0.14, z_off), (1.84, -0.13, z_off * 0.85), (2.16, -0.07, z_off * 0.45))
        sp.bezier_points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.bezier_points[i].co = p
            sp.bezier_points[i].handle_left_type = sp.bezier_points[i].handle_right_type = "AUTO"
        wd.materials.append(mats["copper_coil"] if w_idx % 2 == 0 else mats["bronze_prop"])
        wo = bpy.data.objects.new(f"Torpedo_Fuse_Conduit_{w_idx}", wd)
        wo.parent = parent; col.objects.link(wo); bay_objs.append(wo)

    # Crisp grazing specular AREA key on wound copper coils & tilted emerald PCB (visible_glossy=True)
    ld = bpy.data.lights.new("Torpedo_FuseBay_SpecKey", type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y = 0.0, (1.0, 0.92, 0.78), "RECTANGLE", 0.94, 0.14
    if hasattr(ld, "spread"):
        ld.spread = math.radians(36.0)
    spec_key = bpy.data.objects.new("Torpedo_FuseBay_SpecKey", ld)
    spec_key.parent, spec_key.location = parent, Vector((1.76, -0.54, 0.25))
    spec_key.rotation_euler = (Vector((1.76, -0.03, -0.04)) - spec_key.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    spec_key.visible_camera = False; spec_key.visible_glossy = True
    col.objects.link(spec_key)
    return {"bay_objs": bay_objs, "coils": coil_objs, "warhead": warhead, "spec_key": spec_key}

def _build_hull_stencil(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Official in-world naval tactical stencil `GOYAL S MO MK-48` on starboard Mk-48 hull."""
    fc = bpy.data.curves.new("Torpedo_Brand_Stencil", "FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_MARK, 0.084, 0.0024, 0.0005
    fc.align_x, fc.align_y, fc.space_character = "CENTER", "CENTER", 1.06
    fc.materials.append(mats["stencil_brand"])
    obj = bpy.data.objects.new("Torpedo_Brand_Stencil", fc)
    obj.parent, obj.location = parent, Vector(C.BRAND_LOCAL_POS)
    obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    col.objects.link(obj)
    return obj

def build_hero_torpedo(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & animate smooth matte Mk-48 ADCAP Torpedo with shrouded pump-jet & camera-facing CNC nose cutaway."""
    root = local_roots.get("torpedo") or bpy.data.objects.new("Torpedo_Root", None)
    if root.name not in col.objects: col.objects.link(root)
    local_roots["torpedo"] = root; root.hide_render = root.hide_viewport = False

    hull_closed = _build_lathe_hull("Torpedo_Hull_Closed", mats, col, root, with_cutaway=False)
    hull_cut = _build_lathe_hull("Torpedo_Hull_Cutaway", mats, col, root, with_cutaway=True)
    hatch = _build_cutaway_hatch(col, mats, root)
    bay = _build_internal_fuse_bay(col, mats, root)
    spec_key = bay["spec_key"]
    brand = _build_hull_stencil(col, mats, root)
    prop_fore, prop_aft, tail_parts = _build_pumpjet_and_fins(col, mats, root)

    det_end = int(C.EV["warhead_detonate"]) + 2
    kfs = SA.collect_adaptive_keyframes(
        total_frames=det_end, base_step=4,
        dense_windows=((168, 456), (384, 434), (618, 660), (det_end - 6, det_end)),
    )
    for fi in kfs:
        pose = C.torpedo_pose(float(fi))
        root.location, root.rotation_euler = Vector(pose["loc"]), Euler((0.0, -float(pose["pitch_rad"]), 0.0), "XYZ")
        root.keyframe_insert("location", frame=fi); root.keyframe_insert("rotation_euler", frame=fi)

        pr = float(pose["prop_rot_rad"])
        prop_fore.rotation_euler, prop_aft.rotation_euler = Euler((pr, 0.0, 0.0), "XYZ"), Euler((-pr, 0.0, 0.0), "XYZ")
        prop_fore.keyframe_insert("rotation_euler", frame=fi); prop_aft.keyframe_insert("rotation_euler", frame=fi)

        open_u = C.nose_cutaway_open(float(fi))
        hatch.location = Vector((0.0, -0.28 * open_u, 0.42 * open_u))
        hatch.rotation_euler = Euler((math.radians(-48.0 * open_u), 0.0, 0.0), "XYZ")
        hatch.keyframe_insert("location", frame=fi); hatch.keyframe_insert("rotation_euler", frame=fi)
        spec_key.data.energy = 38.0 * open_u; spec_key.data.keyframe_insert("energy", frame=fi)

    # Seamless closed hull before/after cutaway; crisp CNC open cutaway during f=388..654
    SA.keyframe_visibility(hull_closed, [(1, 387), (655, det_end)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hull_cut, [(388, 654)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hatch, [(388, 416), (628, 654)], total_frames=C.TOTAL_FRAMES)
    for o in [root, brand, prop_fore, prop_aft, *tail_parts]:
        SA.keyframe_visibility(o, [(1, det_end)], total_frames=C.TOTAL_FRAMES)
    for o in [*bay["bay_objs"], *bay["coils"], spec_key]:
        SA.keyframe_visibility(o, [(388, 654)], total_frames=C.TOTAL_FRAMES)
    return {
        "root": root, "hull_body": hull_closed, "hull_cut": hull_cut, "hatch": hatch,
        "brand": brand, "prop_fore": prop_fore, "prop_aft": prop_aft, "bay": bay,
    }
