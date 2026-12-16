"""hero_launcher_m203.py — Hero M4 Carbine + M203 40mm Launcher, Transparent X-Ray Glass, Glowing Rifling & Brand Stencil (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import grenade_contract as C
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
INTACT_WINDOWS = ((1, 110), (864, 1050), (1258, C.TOTAL_FRAMES))
CUTAWAY_WINDOWS = ((111, 863), (1051, 1257))
POLYMER_KEYS = ("polymer", "grip", "handguard", "stock", "green", "plastic")


def _strip_cameras_lights(root: Any) -> None:
    stack = list(root.children)
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(cur, do_unlink=True)

def _map_slots(root: Any, mats: dict[str, Any], default_metal: str = "anodized_steel") -> list[Any]:
    meshes, stack = [], [root]
    while stack:
        cur = stack.pop(); stack.extend(cur.children)
        if cur.type != "MESH" or cur.data is None: continue
        meshes.append(cur)
        if not cur.data.materials: cur.data.materials.append(mats[default_metal]); continue
        for idx, mat in enumerate(cur.data.materials):
            nm = mat.name.lower() if mat is not None else ""
            if any(k in nm for k in POLYMER_KEYS): cur.data.materials[idx] = mats["handguard_polymer"]
            elif "barrel" in nm or "parkerized" in nm: cur.data.materials[idx] = mats["parkerized_steel"] if default_metal == "parkerized_steel" else mats["anodized_steel"]
            elif any(k in nm for k in ("hardware", "extractor", "spring")): cur.data.materials[idx] = mats["spring_steel"]
            else: cur.data.materials[idx] = mats[default_metal]
    return meshes

def _box(bm: Any, loc: tuple[float, float, float], dim: tuple[float, float, float]) -> None:
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dim, 1.0)))

def _make_mesh(col: Any, name: str, bm: Any, mat_list: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if smooth:
        for poly in me.polygons: poly.use_smooth = True
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj)
    return obj

def _key_mat_val(mat: Any, node_name: str, keys: list[tuple[int, float]]) -> None:
    nd = mat.node_tree.nodes.get(node_name) if (mat is not None and mat.use_nodes) else None
    if nd is not None:
        for f, val in keys:
            nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=int(f))

def _build_lathe_arc(bm: Any, prof_out: list[tuple[float, float]], prof_in: list[tuple[float, float]], deg0: float, deg1: float, segs: int = 44, m_out: int = 0, m_in: int = 1, m_cut: int = 2) -> None:
    a0, a1, n = math.radians(deg0), math.radians(deg1), len(prof_out)
    vo = [[bm.verts.new((x, r * math.cos(C.lerp(a0, a1, s / segs)), r * math.sin(C.lerp(a0, a1, s / segs)))) for s in range(segs + 1)] for x, r in prof_out]
    vi = [[bm.verts.new((x, r * math.cos(C.lerp(a0, a1, s / segs)), r * math.sin(C.lerp(a0, a1, s / segs)))) for s in range(segs + 1)] for x, r in prof_in]
    for i in range(n - 1):
        for s in range(segs):
            bm.faces.new((vo[i][s], vo[i + 1][s], vo[i + 1][s + 1], vo[i][s + 1])).material_index = m_out
            bm.faces.new((vi[i][s + 1], vi[i + 1][s + 1], vi[i + 1][s], vi[i][s])).material_index = m_in
        bm.faces.new((vi[i][0], vi[i + 1][0], vo[i + 1][0], vo[i][0])).material_index = m_cut
        bm.faces.new((vo[i][segs], vo[i + 1][segs], vi[i + 1][segs], vi[i][segs])).material_index = m_cut
    for s in range(segs):
        bm.faces.new((vi[0][s], vo[0][s], vo[0][s + 1], vi[0][s + 1])).material_index = m_cut
        bm.faces.new((vo[-1][s], vi[-1][s], vi[-1][s + 1], vo[-1][s + 1])).material_index = m_cut
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

def _build_arc_shell(bm: Any, x0: float, x1: float, r_in: float, r_out: float, deg0: float, deg1: float, segs: int = 44, nx: int = 8, m_out: int = 0, m_in: int = 1, m_cut: int = 2) -> None:
    xs = [C.lerp(x0, x1, ix / float(nx)) for ix in range(nx + 1)]
    _build_lathe_arc(bm, [(x, r_out) for x in xs], [(x, r_in) for x in xs], deg0, deg1, segs, m_out, m_in, m_cut)

def _add_helix_x(bm: Any, x0: float, x1: float, yc: float, zc: float, r_coil: float, r_wire: float, turns: float = 6.5, seg_t: int = 14) -> None:
    n, prev = int(turns * seg_t), None
    for i in range(n + 1):
        u = i / float(n); ang = 2.0 * math.pi * turns * u
        cx, rad, ax = Vector((C.lerp(x0, x1, u), yc + r_coil * math.cos(ang), zc + r_coil * math.sin(ang))), Vector((0.0, math.cos(ang), math.sin(ang))), Vector((1.0, 0.0, 0.0))
        ring = [bm.verts.new(cx + r_wire * (math.cos(2.0 * math.pi * k / 6) * rad + math.sin(2.0 * math.pi * k / 6) * ax)) for k in range(6)]
        if prev is not None:
            for k in range(6): bm.faces.new((prev[k], ring[k], ring[(k + 1) % 6], prev[(k + 1) % 6]))
        prev = ring
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

def _mesh_extents_in_parent(meshes: list[Any], parent: Any, x_min_filter: float | None = None) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    inv_p, bmin, bmax = parent.matrix_world.inverted(), Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for obj in meshes:
        if obj.type != "MESH" or obj.data is None: continue
        pts = [inv_p @ obj.matrix_world @ Vector(c) for c in obj.bound_box]
        if x_min_filter is not None and max(p.x for p in pts) < x_min_filter: continue
        for p in pts:
            for k in range(3): bmin[k], bmax[k] = min(bmin[k], p[k]), max(bmax[k], p[k])
    return bmin, bmax

def _build_shooting_rest(col: Any, mats: dict[str, Any], stand_root: Any, recoil_root: Any) -> list[Any]:
    bm = bmesh.new()
    for loc, dim in (((-0.28, 0.10, 0.020), (1.10, 0.36, 0.030)), ((-0.74, 0.12, 0.630), (0.046, 0.046, 1.20)), ((0.16, 0.12, 0.630), (0.046, 0.046, 1.20)), ((-0.74, 0.065, 1.230), (0.052, 0.16, 0.034)), ((0.16, 0.065, 1.230), (0.052, 0.16, 0.034)), ((-0.29, 0.12, 0.56), (0.92, 0.034, 0.034)), ((-0.29, 0.04, 1.230), (0.98, 0.054, 0.032)), ((-0.755, 0.007, 1.390), (0.036, 0.072, 0.310))):
        _box(bm, loc, dim)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0022, segments=2, affect="EDGES")
    base_obj = _make_mesh(col, "Hero_Range_TestStand", bm, [mats["anodized_steel"]], parent=stand_root, smooth=False)

    bm_c = bmesh.new()
    for loc, dim in (((-0.20, 0.02, -0.178), (0.78, 0.058, 0.026)), ((-0.54, 0.007, -0.106), (0.064, 0.064, 0.126)), ((-0.54, 0.007, -0.046), (0.092, 0.106, 0.010)), ((-0.54, -0.0415, -0.004), (0.088, 0.010, 0.074)), ((-0.54, 0.0555, -0.004), (0.088, 0.010, 0.074)), ((0.14, 0.0, -0.102), (0.052, 0.052, 0.136)), ((0.14, 0.0, -0.0355), (0.074, 0.080, 0.009)), ((0.14, -0.0345, -0.012), (0.070, 0.0075, 0.040)), ((0.14, 0.0345, -0.012), (0.070, 0.0075, 0.040)), ((-0.684, 0.007, 0.048), (0.010, 0.066, 0.156))):
        _box(bm_c, loc, dim)
    rot_y = Matrix.Rotation(math.radians(90.0), 4, "Y")
    for z_rod in (0.008, 0.088):
        bmesh.ops.create_cone(bm_c, cap_ends=True, segments=14, radius1=0.0055, radius2=0.0055, depth=0.068, matrix=Matrix.Translation((-0.718, 0.007, z_rod)) @ rot_y)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0014, segments=2, affect="EDGES")
    cradle_obj = _make_mesh(col, "Hero_Recoil_Cradle", bm_c, [mats["parkerized_steel"]], parent=recoil_root, smooth=False)

    bm_pad = bmesh.new(); _box(bm_pad, (-0.671, 0.007, 0.048), (0.016, 0.062, 0.152))
    bmesh.ops.bevel(bm_pad, geom=list(bm_pad.edges), offset=0.0025, segments=2, affect="EDGES")
    pad_obj = _make_mesh(col, "Hero_Recoil_ShoulderPad", bm_pad, [mats["buffer_rubber"]], parent=recoil_root, smooth=True)
    bm_sp = bmesh.new(); _add_helix_x(bm_sp, -0.742, -0.688, 0.007, 0.048, r_coil=0.014, r_wire=0.0024, turns=6.5, seg_t=14)
    buf_spring = _make_mesh(col, "Hero_Recoil_BufferSpring", bm_sp, [mats["spring_steel"]], parent=recoil_root, smooth=True)
    for obj in (base_obj, cradle_obj, pad_obj, buf_spring):
        SA.keyframe_visibility(obj, INTACT_WINDOWS, total_frames=C.TOTAL_FRAMES)
    return [base_obj, cradle_obj, pad_obj, buf_spring]


def _build_receiver_and_collar(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any, Any]:
    bm_i, rx90 = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "X")
    # Stepped, contoured M203 receiver body + chamfered top bridge + barrel-latch boss + side rails + cross-pins
    for loc, dim in (((-0.058, 0.0, 0.004), (0.114, 0.044, 0.052)), ((-0.064, 0.0, -0.029), (0.096, 0.036, 0.028)), ((-0.092, 0.0, 0.034), (0.046, 0.040, 0.022)), ((-0.004, 0.0, 0.008), (0.018, 0.047, 0.040)), ((-0.054, -0.0228, 0.012), (0.082, 0.004, 0.012)), ((-0.054, 0.0228, 0.012), (0.082, 0.004, 0.012)), ((-0.014, -0.0235, -0.006), (0.026, 0.005, 0.016))):
        _box(bm_i, loc, dim)
    for px, pz, pr, pd in ((-0.008, -0.006, 0.0048, 0.052), (-0.076, -0.030, 0.0030, 0.042), (-0.044, -0.020, 0.0026, 0.042)):
        bmesh.ops.create_cone(bm_i, cap_ends=True, segments=14, radius1=pr, radius2=pr, depth=pd, matrix=Matrix.Translation((px, 0.0, pz)) @ rx90)
    bmesh.ops.bevel(bm_i, geom=list(bm_i.edges), offset=0.0018, segments=2, affect="EDGES")
    recv_intact = _make_mesh(col, "M203_Intact_ReceiverHousing", bm_i, [mats["anodized_steel"]], parent=parent, smooth=False)

    bm_c = bmesh.new()
    # Clean non-overlapping C-channel (ZERO coplanar Z-fighting faces on left receiver cutaway block)
    for loc, dim in (((-0.062, 0.0145, 0.003), (0.105, 0.015, 0.0376)), ((-0.062, 0.0, -0.031), (0.105, 0.044, 0.030)), ((-0.062, 0.0, 0.035), (0.105, 0.044, 0.026))):
        _box(bm_c, loc, dim)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0014, segments=2, affect="EDGES")
    recv_cut = _make_mesh(col, "M203_Cutaway_Receiver", bm_c, [mats["receiver_cutaway_steel"]], parent=parent, smooth=False)

    bm_cl = bmesh.new()
    _box(bm_cl, (-0.006, 0.0, 0.0568), (0.216, 0.048, 0.0196))
    for bx in (-0.085, -0.025, 0.035, 0.085):
        bmesh.ops.create_cone(bm_cl, cap_ends=True, segments=6, radius1=0.0046, radius2=0.0046, depth=0.052, matrix=Matrix.Translation((bx, 0.0, 0.057)) @ rx90)
    bmesh.ops.bevel(bm_cl, geom=list(bm_cl.edges), offset=0.0012, segments=2, affect="EDGES")
    collar = _make_mesh(col, "M203_M4_MountCollar", bm_cl, [mats["anodized_steel"]], parent=parent, smooth=False)
    return recv_intact, recv_cut, collar


def _build_cutaway_barrel_and_rifling(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """CNC M203 cutaway back-half + front Transparent X-Ray Glass shell + glowing 6-groove rifling spirals."""
    bm = bmesh.new()
    b_out = [(0.000, 0.0242), (0.0036, 0.0242), (0.0038, 0.0238), (0.050, 0.0238), (0.180, 0.0238), (C.BARREL_LEN_M, 0.0238)]
    b_in = [(0.000, 0.0218), (0.0036, 0.0218), (0.0038, 0.02042), (0.050, 0.02042), (0.180, 0.02042), (C.BARREL_LEN_M, 0.02042)]
    _build_lathe_arc(bm, b_out, b_in, -108.0, 108.0, segs=44, m_out=0, m_in=1, m_cut=2)
    barrel_cut = _make_mesh(col, "M203_Cutaway_Barrel", bm, [mats["anodized_steel"], mats["cnc_cutaway_steel"], mats["cnc_cutaway_steel"]], parent=parent, smooth=True)

    # Crystal-clear front -Y Fresnel Transparent X-Ray Barrel Shell (deg 110..250 -> 0 BVH overlap with back shell!)
    bm_xr = bmesh.new()
    _build_arc_shell(bm_xr, 0.0040, C.BARREL_LEN_M, 0.02065, 0.02375, 110.0, 250.0, segs=36, nx=10, m_out=0, m_in=0, m_cut=0)
    barrel_xray = _make_mesh(col, "M203_XRay_BarrelGlass", bm_xr, [mats["xray_glass"]], parent=parent, smooth=True)

    # 6 bright glowing helical rifling lands (`r_land=0.01955` vs bore `0.02042`, pulsing cyan on f=700..860 & f=1050..1260)
    bm_r, r_bore, r_land, n_steps = bmesh.new(), 0.02040, 0.01955, 28
    for g in range(6):
        base_ang, prev_ring = math.radians(-105.0 + g * 36.0), None
        for ix in range(n_steps + 1):
            u = ix / float(n_steps)
            x, ang = C.lerp(0.048, C.BARREL_LEN_M - 0.002, u), base_ang + u * math.radians(82.0)
            if not (math.radians(-102.0) <= ang <= math.radians(102.0)):
                prev_ring = None; continue
            da = 0.046
            pts = ((x, r_bore * math.cos(ang - da), r_bore * math.sin(ang - da)), (x, r_land * math.cos(ang - da * 0.62), r_land * math.sin(ang - da * 0.62)), (x, r_land * math.cos(ang + da * 0.62), r_land * math.sin(ang + da * 0.62)), (x, r_bore * math.cos(ang + da), r_bore * math.sin(ang + da)))
            cur_ring = [bm_r.verts.new(p) for p in pts]
            if prev_ring is not None:
                for k in range(3):
                    bm_r.faces.new((prev_ring[k], cur_ring[k], cur_ring[k + 1], prev_ring[k + 1]))
            prev_ring = cur_ring
    bmesh.ops.recalc_face_normals(bm_r, faces=list(bm_r.faces))
    rifling_obj = _make_mesh(col, "M203_Cutaway_Rifling6Groove", bm_r, [mats["rifling_glow"]], parent=parent, smooth=False)
    _key_mat_val(mats["rifling_glow"], "Rifling_Glow", [(1, 0.0), (680, 0.0), (740, 1.35), (840, 1.50), (863, 0.0), (1048, 0.0), (1066, 3.8), (1152, 4.8), (1242, 3.6), (1259, 0.0)])
    _key_mat_val(mats["xray_glass"], "XRay_Rim_Strength", [(1, 0.0), (110, 0.0), (126, 1.75), (846, 1.75), (864, 0.0), (1050, 0.0), (1066, 1.85), (1244, 1.85), (1258, 0.0), (1262, 1.75), (1446, 1.75), (1467, 0.0)])

    bm_o = bmesh.new()
    _build_arc_shell(bm_o, 0.0042, 0.0475, 0.02010, 0.02034, -102.0, 102.0, segs=32, nx=4, m_out=0, m_in=0, m_cut=0)
    obsidian_obj = _make_mesh(col, "M203_Cutaway_ObsidianLiner", bm_o, [mats["obsidian_liner"]], parent=parent, smooth=True)

    bm_h = bmesh.new()
    _build_arc_shell(bm_h, 0.056, 0.224, 0.0242, 0.0294, -105.0, 105.0, segs=36, nx=16, m_out=0, m_in=0, m_cut=1)
    handguard_cut = _make_mesh(col, "M203_Cutaway_Handguard", bm_h, [mats["handguard_polymer"], mats["cnc_cutaway_steel"]], parent=parent, smooth=True)

    bm_bf = bmesh.new()
    _build_arc_shell(bm_bf, -0.009, -0.0005, 0.0036, 0.0245, -108.0, 108.0, segs=32, nx=2, m_out=0, m_in=1, m_cut=1)
    breech_wall = _make_mesh(col, "M203_Cutaway_BreechFace", bm_bf, [mats["anodized_steel"], mats["cnc_cutaway_steel"]], parent=parent, smooth=False)

    bm_rl = bmesh.new()
    bmesh.ops.create_cube(bm_rl, size=1.0, matrix=Matrix.Translation((0.042, 0.0, 0.0365)) @ Matrix.Diagonal((0.242, 0.034, 0.022, 1.0)))
    bmesh.ops.bevel(bm_rl, geom=list(bm_rl.edges), offset=0.0018, segments=2, affect="EDGES")
    rail_cut = _make_mesh(col, "M203_Cutaway_TopRail", bm_rl, [mats["anodized_steel"]], parent=parent, smooth=False)
    return [barrel_cut, rifling_obj, obsidian_obj, handguard_cut, breech_wall, rail_cut, barrel_xray]


def _build_trigger_and_firing_pin(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Curved ergonomic M203 trigger guard bow, early-squeeze trigger blade & amber-pulsing firing pin."""
    bm_g = bmesh.new()
    bow_pts = ((-0.106, -0.042), (-0.106, -0.092), (-0.100, -0.103), (-0.088, -0.107), (-0.062, -0.106), (-0.046, -0.097), (-0.037, -0.080), (-0.034, -0.060), (-0.036, -0.042))
    hy, ht, rings = 0.0078, 0.0030, []
    for i, (px, pz) in enumerate(bow_pts):
        p0, p1 = bow_pts[max(0, i - 1)], bow_pts[min(len(bow_pts) - 1, i + 1)]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        inv = 1.0 / max(1e-6, math.hypot(tx, tz))
        nx, nz = -tz * inv, tx * inv
        rings.append([bm_g.verts.new((px + s * nx * ht, y, pz + s * nz * ht)) for s, y in ((-1, -hy), (1, -hy), (1, hy), (-1, hy))])
    for i in range(len(rings) - 1):
        for k in range(4):
            nk = (k + 1) % 4
            bm_g.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][nk], rings[i][nk]))
    bm_g.faces.new(rings[0][::-1]); bm_g.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm_g, faces=list(bm_g.faces))
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.0010, segments=2, affect="EDGES")
    guard = _make_mesh(col, "M203_Trigger_Guard", bm_g, [mats["anodized_steel"]], parent=parent, smooth=True)

    trig_piv = bpy.data.objects.new("M203_Trigger_Pivot", None)
    trig_piv.location, trig_piv.parent = Vector((-0.076, 0.0, -0.044)), parent
    col.objects.link(trig_piv)
    bm_t = bmesh.new()
    _box(bm_t, (0.002, 0.0, -0.025), (0.009, 0.010, 0.050))
    bmesh.ops.bevel(bm_t, geom=list(bm_t.edges), offset=0.0018, segments=2, affect="EDGES")
    trig_mesh = _make_mesh(col, "M203_Trigger_Blade", bm_t, [mats["trigger_pin_pulse"]], parent=trig_piv, smooth=True)

    bm_p, rot_y = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "Y")
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=20, radius1=0.0031, radius2=0.0031, depth=0.026, matrix=Matrix.Translation((-0.0283, 0.0, 0.0)) @ rot_y)
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=20, radius1=0.0024, radius2=0.0009, depth=0.008, matrix=Matrix.Translation((-0.0113, 0.0, 0.0)) @ rot_y)
    pin_obj = _make_mesh(col, "M203_Firing_Pin", bm_p, [mats["trigger_pin_pulse"]], parent=parent, smooth=True)

    for f in sorted(set(range(1, 130, 2)) | {1, 12, C.EV["trigger_pull_click"], C.EV["firing_pin_ignite"], C.TOTAL_FRAMES}):
        st = C.trigger_and_firing_pin_state(float(f))
        trig_piv.rotation_euler, pin_obj.location = Euler((0.0, math.radians(-st["trigger_deg"]), 0.0), "XYZ"), Vector((st["pin_travel_m"], 0.0, 0.0))
        trig_piv.keyframe_insert("rotation_euler", frame=f); pin_obj.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp((trig_piv, pin_obj), interp="BEZIER", handle_type="AUTO_CLAMPED")
    _key_mat_val(mats["trigger_pin_pulse"], "Pulse_Emit", [(1, 0.0), (14, 1.4), (54, 3.0), (73, 4.0), (91, 4.4), (118, 2.8), (132, 0.0)])
    return {"guard": guard, "trigger_pivot": trig_piv, "trigger_mesh": trig_mesh, "firing_pin": pin_obj}


def _build_brand_stencil(col: Any, mats: dict[str, Any], parent: Any) -> tuple[Any, Any]:
    bm_b = bmesh.new()
    _box(bm_b, (0.145, -0.0235, 0.015), (0.118, 0.012, 0.013))
    bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.0010, segments=2, affect="EDGES")
    rib = _make_mesh(col, "M203_Brand_ShroudPlate", bm_b, [mats["handguard_polymer"]], parent=parent, smooth=False)
    fc = bpy.data.curves.new(name="M203_Brand_TextCurve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth, fc.align_x, fc.align_y, fc.space_character = C.BRAND_MARK, 0.0076, 0.00045, 0.00010, "CENTER", "CENTER", 1.03
    txt_obj = bpy.data.objects.new("M203_Brand_Stencil", fc)
    txt_obj.location, txt_obj.rotation_euler, txt_obj.parent = Vector((0.145, -0.0296, 0.015)), Euler((math.radians(90.0), 0.0, 0.0), "XYZ"), parent
    col.objects.link(txt_obj); txt_obj.data.materials.append(mats["stencil_brand"])
    return rib, txt_obj


def build_hero_m203(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    stand_root = bpy.data.objects.new("Hero_Launcher_StandRoot", None)
    stand_root.empty_display_type, stand_root.empty_display_size = "PLAIN_AXES", 0.15
    col.objects.link(stand_root)

    recoil_root = bpy.data.objects.new("Launcher_Recoil_Root", None)
    recoil_root.empty_display_type, recoil_root.empty_display_size = "PLAIN_AXES", 0.12
    recoil_root.location, recoil_root.parent = Vector(C.BREECH_POS), stand_root
    col.objects.link(recoil_root)
    if local_roots is not None:
        local_roots["launcher"] = recoil_root
        local_roots.setdefault("hero", recoil_root)

    stand_objs = _build_shooting_rest(col, mats, stand_root, recoil_root)

    m203_root = cc0.import_3d_asset(ASSETS_DIR / "m203_grenade_launcher.glb", root_name="Hero_M203_Launcher", collection=col, ground_z0=False)
    _strip_cameras_lights(m203_root)
    m203_root.parent, m203_root.rotation_euler = recoil_root, Euler((0.0, 0.0, math.radians(90.0)), "XYZ")
    m203_meshes = _map_slots(m203_root, mats, default_metal="anodized_steel")
    barrel_glb = next((o for o in m203_meshes if "Barrel" in o.name), m203_meshes[0])
    bpy.context.view_layer.update()
    inv_r = recoil_root.matrix_world.inverted()
    b_pts = [inv_r @ barrel_glb.matrix_world @ v.co for v in barrel_glb.data.vertices]
    bx0, bx1 = min(p.x for p in b_pts), max(p.x for p in b_pts)
    mid_zs = [p.z for p in b_pts if abs(p.x - 0.5 * (bx0 + bx1)) < 0.025]
    bore_z = 0.5 * (min(mid_zs) + max(mid_zs))
    s_m203 = C.BARREL_LEN_M / max(0.05, bx1 - bx0)
    m203_root.scale, m203_root.location = (s_m203, s_m203, s_m203), Vector((-bx0 * s_m203, 0.0, -bore_z * s_m203))
    _, m203_max = _mesh_extents_in_parent(m203_meshes, recoil_root)

    m4_root = cc0.import_3d_asset(ASSETS_DIR / "m4_carbine.glb", root_name="Hero_M4_Carbine", collection=col, ground_z0=False)
    _strip_cameras_lights(m4_root)
    m4_root.parent = recoil_root
    m4_root.rotation_euler, m4_root.scale, m4_root.location = Euler((0.0, 0.0, math.radians(90.0)), "XYZ"), (0.90, 0.90, 0.90), Vector((-0.165, 0.0, 0.0))
    m4_meshes = _map_slots(m4_root, mats, default_metal="parkerized_steel")
    fore_min, _ = _mesh_extents_in_parent(m4_meshes, recoil_root, x_min_filter=-0.10)
    m4_root.location.z += max(0.028, float(m203_max.z) + 0.002) - float(fore_min.z)
    bpy.context.view_layer.update()

    recv_intact, recv_cut, collar = _build_receiver_and_collar(col, mats, recoil_root)
    intact_swap = [*m203_meshes, recv_intact]
    for obj in intact_swap:
        SA.keyframe_visibility(obj, INTACT_WINDOWS, total_frames=C.TOTAL_FRAMES)

    cutaway_objs = [*_build_cutaway_barrel_and_rifling(col, mats, recoil_root), recv_cut]
    for obj in cutaway_objs:
        SA.keyframe_visibility(obj, CUTAWAY_WINDOWS, total_frames=C.TOTAL_FRAMES)

    mech = _build_trigger_and_firing_pin(col, mats, recoil_root)
    brand_rib, brand_stencil = _build_brand_stencil(col, mats, recoil_root)
    for obj in (brand_rib, brand_stencil):
        SA.keyframe_visibility(obj, INTACT_WINDOWS, total_frames=C.TOTAL_FRAMES)

    bx, by, bz = C.BREECH_POS
    for f in sorted(set([1, 868, 934] + list(range(935, 1051, 2)) + [1051, C.TOTAL_FRAMES])):
        st = C.recoil_and_launch_state(float(f))
        recoil_root.location, recoil_root.rotation_euler = Vector((bx + st["recoil_x_m"], by, bz)), Euler((0.0, math.radians(-st["shoulder_push_deg"]), 0.0), "XYZ")
        recoil_root.keyframe_insert("location", frame=f); recoil_root.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(recoil_root, interp="BEZIER", handle_type="AUTO_CLAMPED")

    print(f"[Hero M203] Assembled M4 + M203 + Transparent X-Ray Glass + Glowing Rifling & Amber Trigger/Pin + `{C.BRAND_MARK}`", flush=True)
    return {
        "stand_root": stand_root, "recoil_root": recoil_root, "stand_objs": stand_objs,
        "m4_root": m4_root, "m4_meshes": m4_meshes, "m203_root": m203_root, "m203_meshes": m203_meshes,
        "intact_swap": intact_swap, "cutaway_objs": cutaway_objs, "collar": collar,
        "mech": mech, "brand_rib": brand_rib, "brand_stencil": brand_stencil,
    }
