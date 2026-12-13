"""hero_mg_internals.py — CNC Steel Sear, Bolt Carrier, Gas Piston, S-Cam Feed Lever, 7.62mm Belt & Tumbling Brass (<= 340 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import mg_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

_LINK_SCALE_762, _BELT_PITCH, _BELT_SLOTS = 0.515, 0.0158, 44
_BELT_LUT: list[tuple[float, float, float, float]] = []


def _ensure_belt_lut() -> list[tuple[float, float, float, float]]:
    """Build arc-length lookup table [(s, y, z, rx), ...] from feed tray (0, 0.031) into open ammo box (0.38, -0.465)."""
    if _BELT_LUT:
        return _BELT_LUT
    p0, p1, p2, p3 = (0.0, C.FEED_TRAY_Z), (0.125, C.FEED_TRAY_Z + 0.003), (0.360, -0.075), (0.380, -0.465)
    n, s_acc = 320, 0.0
    prev = p0
    for i in range(n + 1):
        t = i / float(n)
        u = 1.0 - t
        y = (u ** 3) * p0[0] + 3 * (u ** 2) * t * p1[0] + 3 * u * (t ** 2) * p2[0] + (t ** 3) * p3[0]
        z = (u ** 3) * p0[1] + 3 * (u ** 2) * t * p1[1] + 3 * u * (t ** 2) * p2[1] + (t ** 3) * p3[1]
        dy = 3 * (u ** 2) * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * (t ** 2) * (p3[0] - p2[0])
        dz = 3 * (u ** 2) * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * (t ** 2) * (p3[1] - p2[1])
        if i > 0:
            s_acc += math.hypot(y - prev[0], z - prev[1])
        _BELT_LUT.append((s_acc, y, z, math.atan2(dz, max(1e-6, dy))))
        prev = (y, z)
    return _BELT_LUT


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any | None = None, wn: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if wn:
        obj.modifiers.new("WN", "WEIGHTED_NORMAL").weight = 100
    return obj


def _make_box(name: str, b0: tuple[float, float, float], b1: tuple[float, float, float],
              mat: Any, col: Any, parent: Any | None = None, bevel_w: float = 0.001) -> Any:
    bm = bmesh.new()
    xf = Matrix.Translation((0.5 * (b0[0] + b1[0]), 0.5 * (b0[1] + b1[1]), 0.5 * (b0[2] + b1[2]))) @ Matrix.Diagonal((b1[0] - b0[0], b1[1] - b0[1], b1[2] - b0[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=xf)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    return _finish_mesh(name, bm, mat, col, parent, wn=True)


def _make_cyl_x(name: str, x0: float, x1: float, r: float, mat: Any, col: Any,
                y: float = 0.0, z: float = 0.0, segs: int = 28, parent: Any | None = None) -> Any:
    bm = bmesh.new()
    xf = Matrix.Translation((0.5 * (x0 + x1), y, z)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=max(1e-4, x1 - x0), matrix=xf)
    return _finish_mesh(name, bm, mat, col, parent, wn=True)


def _make_extruded_xz(name: str, pts_xz: tuple[tuple[float, float], ...], half_y: float,
                      mat: Any, col: Any, parent: Any | None = None, bevel_w: float = 0.0009) -> Any:
    bm = bmesh.new()
    front = [bm.verts.new((x, -half_y, z)) for x, z in pts_xz]
    back = [bm.verts.new((x, half_y, z)) for x, z in pts_xz]
    bm.faces.new(front); bm.faces.new(list(reversed(back)))
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    return _finish_mesh(name, bm, mat, col, parent, wn=True)


def _make_coil_spring(name: str, axis: str, length: float, r_coil: float, r_wire: float,
                      turns: int, mat: Any, col: Any, parent: Any | None = None) -> Any:
    bm, sp_t, segs = bmesh.new(), 12, 8
    n_pts = turns * sp_t
    rings = []
    for i in range(n_pts + 1):
        u = i / float(n_pts)
        ang = math.tau * turns * u
        ca, sa = math.cos(ang), math.sin(ang)
        if axis == "X":
            ctr, rad = Vector((u * length, r_coil * ca, r_coil * sa)), Vector((0.0, ca, sa))
            tan = Vector((length, -math.tau * turns * r_coil * sa, math.tau * turns * r_coil * ca)).normalized()
        else:
            ctr, rad = Vector((r_coil * ca, r_coil * sa, u * length)), Vector((ca, sa, 0.0))
            tan = Vector((-math.tau * turns * r_coil * sa, math.tau * turns * r_coil * ca, length)).normalized()
        bn = tan.cross(rad).normalized()
        rings.append([bm.verts.new(ctr + (rad * math.cos(math.tau * s / segs) + bn * math.sin(math.tau * s / segs)) * r_wire) for s in range(segs)])
    for i in range(n_pts):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i + 1][s], rings[i + 1][sn], rings[i][sn]))
    return _finish_mesh(name, bm, mat, col, parent, wn=False)


def _load_762_templates(mats: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_EP_ASSETS / "ammo_belt_link.glb"))
    imported = [o for o in bpy.data.objects if o not in before]
    cart_src = next(o for o in imported if o.type == "MESH" and "clip" not in o.name.lower())
    clip_src = next(o for o in imported if o.type == "MESH" and "clip" in o.name.lower())
    xf_n = Matrix.Diagonal((_LINK_SCALE_762, _LINK_SCALE_762, _LINK_SCALE_762, 1.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y") @ Matrix.Translation((0.0106, -0.0005, 0.0))

    def _conv(mname: str, mode: str) -> Any:
        mesh = bpy.data.meshes.new(mname)
        mesh.materials.append(mats["brass_case"]); mesh.materials.append(mats["copper_bullet"])
        bm = bmesh.new(); bm.from_mesh(cart_src.data)
        bmesh.ops.transform(bm, matrix=xf_n @ cart_src.matrix_world, verts=bm.verts)
        if mode == "case": bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > 0.0125], context="VERTS")
        elif mode == "bullet": bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < 0.010], context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for f in bm.faces: f.material_index = 1 if (mode == "bullet" or f.calc_center_median().x > 0.0125) else 0
        bm.to_mesh(mesh); bm.free()
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        return mesh

    live_m, case_m, bul_m = _conv("Mesh_762_Live", "live"), _conv("Mesh_762_SpentCase", "case"), _conv("Mesh_762_Bullet", "bullet")
    link_m = bpy.data.meshes.new("Mesh_M13_Link")
    link_m.materials.append(mats["link_dark"])
    bm = bmesh.new(); bm.from_mesh(clip_src.data)
    bmesh.ops.transform(bm, matrix=xf_n @ clip_src.matrix_world, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces: f.material_index = 0
    bm.to_mesh(link_m); bm.free()
    link_m.polygons.foreach_set("use_smooth", [True] * len(link_m.polygons))
    for o in imported: bpy.data.objects.remove(o, do_unlink=True)
    return live_m, case_m, bul_m, link_m


def _belt_curve_point(s_idx: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """True arc-length parameterized belt curve at constant 15.8mm M13 pitch into open +Y ammo box."""
    arc = s_idx * _BELT_PITCH
    if arc <= 0.0:
        return ((C.FEED_TRAY_X, arc, C.FEED_TRAY_Z), (0.0, 0.0, 0.0))
    lut = _ensure_belt_lut()
    if arc >= lut[-1][0]:
        return ((C.FEED_TRAY_X, lut[-1][1], lut[-1][2] - (arc - lut[-1][0])), (-math.pi * 0.5, 0.0, 0.0))
    lo, hi = 0, len(lut) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if lut[mid][0] <= arc: lo = mid
        else: hi = mid
    s0, y0, z0, r0 = lut[lo]
    s1, y1, z1, r1 = lut[hi]
    t = (arc - s0) / max(1e-8, s1 - s0)
    return ((C.FEED_TRAY_X, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t), (r0 + (r1 - r0) * t, 0.0, 0.0))


def _animate_burst_pool(col: Any, mesh: Any, tag: str, pool_n: int, base_pos: tuple[float, float, float],
                        vx_b: float, vy_b: float, vz_b: float) -> list[Any]:
    objs: list[Any] = []
    for pi in range(pool_n):
        obj = bpy.data.objects.new(f"{tag}_{pi:02d}", mesh)
        col.objects.link(obj); objs.append(obj)
        vis_wins, cut_fs = [], set()
        for shot_idx in range(pi, len(C.BURST_SHOT_FRAMES), pool_n):
            f0, f1 = int(C.BURST_SHOT_FRAMES[shot_idx]) + 2, min(C.TOTAL_FRAMES, int(C.BURST_SHOT_FRAMES[shot_idx]) + 50)
            vis_wins.append((f0, f1)); cut_fs.add(f0 - 1)
            ph = shot_idx * 1.618
            for fi in range(f0, f1 + 1, 2):
                t = (fi - f0) / 48.0
                obj.location = (base_pos[0] - (vx_b + 0.11 * math.sin(ph)) * t,
                                base_pos[1] - (vy_b + 0.10 * math.cos(ph)) * t,
                                base_pos[2] + (vz_b + 0.07 * math.sin(ph * 2.1)) * t - 0.88 * t * t)
                obj.rotation_euler = (0.55 + ph + (18.0 + 4.5 * math.sin(ph)) * t,
                                      -0.75 + ph * 0.7 - (23.0 + 5.5 * math.cos(ph)) * t,
                                      0.95 + ph * 1.3 + (16.5 + 3.5 * math.sin(ph * 1.7)) * t)
                obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(obj, interp="CONSTANT", frames=cut_fs)
        SA.keyframe_visibility(obj, vis_wins, total_frames=C.TOTAL_FRAMES)
    return objs


def build_mg_internals(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & animate CNC sear, curved trigger, M240B bolt carrier, piston, S-cam lever, 44-rd belt & ejectors."""
    root = local_roots.get("hero")
    st, bolt_m, gun_m, sear_m, dk = mats["steel_machined"], mats["steel_bolt"], mats["gunmetal"], mats["sear_steel"], mats["link_dark"]
    hl_bolt, hl_pist, hl_feed = mats["hl_bolt"], mats["hl_piston"], mats["hl_feed"]
    live_m, case_m, bul_m, link_m = _load_762_templates(mats)

    # 1. Curved CNC Trigger Bow + Sculpted Pivoting Steel Sear Lever & Sear Spring
    trig_piv = bpy.data.objects.new("MG_Trigger_Pivot", None)
    trig_piv.location = (-0.112, 0.0, -0.068); col.objects.link(trig_piv); trig_piv.parent = root
    trig_pts = ((-0.003, 0.004), (0.005, 0.004), (0.002, -0.010), (0.004, -0.022), (0.010, -0.031), (0.004, -0.033), (-0.003, -0.023), (-0.005, -0.010))
    _make_extruded_xz("MG_TriggerBow_CNC", trig_pts, 0.0042, st, col, trig_piv, bevel_w=0.0008)
    sear_piv = bpy.data.objects.new("MG_Sear_Pivot", None)
    sear_piv.location = C.SEAR_PIVOT_POS; col.objects.link(sear_piv); sear_piv.parent = root
    sear_pts = ((-0.020, -0.005), (0.036, -0.005), (0.038, 0.002), (0.018, 0.006), (0.014, 0.034), (0.003, 0.035), (0.000, 0.010), (-0.018, 0.006))
    _make_extruded_xz("MG_SearLever_CNC", sear_pts, 0.0085, sear_m, col, sear_piv, bevel_w=0.0010)
    _make_cyl_x("MG_SearPin", -0.012, 0.012, 0.0038, st, col, parent=sear_piv).rotation_euler = (0.0, 0.0, math.pi * 0.5)
    _make_coil_spring("MG_SearSpring", "Z", 0.012, 0.0038, 0.0009, 5, st, col, root).location = (C.SEAR_PIVOT_POS[0] + 0.022, 0.0, C.SEAR_PIVOT_POS[2] - 0.016)

    # 2. Multi-Part Sculpted CNC M240B Bolt Carrier + Contoured Gas Piston Op-Rod
    bolt_root = bpy.data.objects.new("MG_BoltCarrier_Root", None)
    col.objects.link(bolt_root); bolt_root.parent = root
    _make_box("MG_BoltCarrier_Body", (-0.050, -0.014, -0.020), (0.020, 0.019, 0.016), bolt_m, col, bolt_root, bevel_w=0.0014)
    _make_box("MG_BoltCarrier_TopRail", (-0.048, -0.016, 0.008), (0.020, 0.017, 0.017), bolt_m, col, bolt_root, bevel_w=0.0009)
    _make_box("MG_BoltCarrier_BotRail", (-0.048, -0.016, -0.019), (0.018, 0.017, -0.009), bolt_m, col, bolt_root, bevel_w=0.0009)
    _make_box("MG_BoltCarrier_Flute", (-0.040, -0.0154, -0.007), (0.006, -0.0132, 0.006), dk, col, bolt_root, bevel_w=0.0004)
    _make_box("MG_BoltCarrier_FeedLug", (-0.020, -0.007, 0.015), (0.0365, 0.011, 0.0325), bolt_m, col, bolt_root, bevel_w=0.0010)
    cam_slot = _make_box("MG_BoltCarrier_CamSlot", (-0.005, -0.0164, -0.004), (0.017, -0.0138, 0.003), dk, col, bolt_root, bevel_w=0.0004)
    cam_slot.rotation_euler = (0.0, 0.42, 0.0)
    _make_cyl_x("MG_BoltCarrier_CamPin", -0.006, 0.004, 0.0032, st, col, y=-0.0155, z=0.000, parent=bolt_root).rotation_euler = (0.0, 0.0, math.pi * 0.5)
    _make_box("MG_BoltCarrier_SearNotch", (-0.046, -0.012, -0.023), (-0.002, 0.012, -0.018), st, col, bolt_root, bevel_w=0.0007)
    bolt_head = _make_cyl_x("MG_BoltHead_Lock", 0.018, 0.037, 0.0095, st, col, parent=bolt_root)
    _make_box("MG_BoltLock_Lug", (0.022, -0.012, 0.006), (0.034, 0.012, 0.013), hl_bolt, col, bolt_head, bevel_w=0.0007)
    _make_box("MG_Bolt_ExtractorClaw", (0.019, -0.0128, -0.0045), (0.0385, -0.0072, 0.0045), st, col, bolt_head, bevel_w=0.0005)
    _make_cyl_x("MG_FiringPin_Fixed", 0.036, 0.041, 0.0018, hl_bolt, col, parent=bolt_root)

    piston_root = bpy.data.objects.new("MG_GasPiston_Root", None)
    col.objects.link(piston_root); piston_root.parent = root
    _make_cyl_x("MG_PistonHead_Core", -0.038, 0.012, 0.0088, gun_m, col, z=C.GAS_TUBE_Z, parent=piston_root)
    for ri, rx in enumerate((0.006, -0.005, -0.016, -0.027)):
        _make_cyl_x(f"MG_PistonRing_{ri}", rx - 0.0032, rx + 0.0032, 0.0105, st, col, z=C.GAS_TUBE_Z, parent=piston_root)
    _make_cyl_x("MG_OpRod_Shaft", -0.405, -0.036, 0.0054, bolt_m, col, z=C.GAS_TUBE_Z, parent=piston_root)
    # Contoured chamfered CNC steel coupling lug (pulsing ONLY during f=730..1040 -> ZERO permanent yellow cube!)
    lug_pts = ((-0.416, -0.036), (-0.388, -0.036), (-0.386, -0.025), (-0.393, -0.016), (-0.410, -0.016), (-0.417, -0.025))
    _make_extruded_xz("MG_OpRod_CouplingLug", lug_pts, 0.0082, hl_pist, col, piston_root, bevel_w=0.0012)

    # 3. Coiled Drive Spring + Guide Rod + Contoured CNC Steel Feed Lever & Beat-Keyframed Feed Pawls
    spring_obj = _make_coil_spring("MG_DriveSpring", "X", 0.200, 0.0108, 0.0020, 16, st, col, root)
    spring_obj.location = (C.DRIVE_SPRING_REAR_X, 0.0, 0.004)
    _make_cyl_x("MG_DriveSpring_GuideRod", C.DRIVE_SPRING_REAR_X, -0.048, 0.0042, bolt_m, col, z=0.004, parent=root)
    lever_piv = bpy.data.objects.new("MG_FeedLever_Pivot", None)
    lever_piv.location = (C.FEED_TRAY_X - 0.022, 0.010, C.FEED_TRAY_Z + 0.022); col.objects.link(lever_piv); lever_piv.parent = root
    lever_pts = ((-0.010, -0.004), (0.046, -0.005), (0.048, 0.002), (0.024, 0.005), (-0.008, 0.005))
    _make_extruded_xz("MG_FeedLever_Arm", lever_pts, 0.0068, hl_feed, col, lever_piv, bevel_w=0.0008)
    _make_cyl_x("MG_FeedCam_Roller", 0.004, 0.013, 0.0044, hl_feed, col, y=0.001, z=0.0065, parent=lever_piv)
    pawl_pts = ((0.022, -0.002), (0.038, -0.002), (0.036, -0.022), (0.026, -0.023), (0.022, -0.014))
    _make_extruded_xz("MG_FeedPawl_Front", pawl_pts, 0.0075, hl_feed, col, lever_piv, bevel_w=0.0007)
    rear_pawl_pts = ((0.008, -0.002), (0.020, -0.002), (0.019, -0.013), (0.015, -0.019), (0.010, -0.018), (0.008, -0.011))
    _make_extruded_xz("MG_FeedPawl_Rear", rear_pawl_pts, 0.0065, hl_feed, col, lever_piv, bevel_w=0.0008).location = (0.0, -0.004, 0.0)

    # 4. Animate mechanical train across adaptive frames
    mech_kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=((52, 175), (255, 340), (475, 560), (735, 1030), (1125, 1210), (1292, 1635)))
    for fi in mech_kfs:
        ff = float(fi)
        trig_piv.rotation_euler, sear_piv.rotation_euler = (0.0, -0.36 * C.trigger_pull_01(ff), 0.0), (0.0, 0.52 * C.sear_drop_01(ff), 0.0)
        bx = C.bolt_x(ff)
        bolt_root.location = (bx, 0.0, 0.0)
        bolt_head.rotation_euler = (0.78 * C.smoothstep(478.0, 492.0, ff) * (1.0 - C.smoothstep(868.0, 886.0, ff)), 0.0, 0.0)
        piston_root.location = (C.piston_x(ff), 0.0, 0.0)
        spring_obj.scale = (max(0.030, (bx - 0.048) - C.DRIVE_SPRING_REAR_X) / 0.200, 1.0, 1.0)
        lever_piv.rotation_euler = (0.0, 0.0, C.feed_lever_angle_rad(ff))
        for obj, prop in ((trig_piv, "rotation_euler"), (sear_piv, "rotation_euler"), (bolt_root, "location"),
                          (bolt_head, "rotation_euler"), (piston_root, "location"), (spring_obj, "scale"), (lever_piv, "rotation_euler")):
            obj.keyframe_insert(prop, frame=fi)

    # 5. Continuous Arc-Length Linked 7.62mm Belt (44 slots @ 15.8mm pitch draping seamlessly into open ammo box!)
    belt_kfs = sorted({1, 1128} | set(range(1130, 1200, 3)) | {1200, 1375} | set(range(1376, 1558, 2)) | {1560, C.TOTAL_FRAMES})
    belt_objs, wrap_cuts, prev_si = [], set(), -1
    for fi in belt_kfs:
        si = int(math.floor(C.belt_advance_step(float(fi))))
        if prev_si >= 0 and si != prev_si:
            wrap_cuts.add(fi - 1)
        prev_si = si
    for slot in range(_BELT_SLOTS):
        c_obj, l_obj = bpy.data.objects.new(f"MG_BeltCart_{slot:02d}", live_m), bpy.data.objects.new(f"MG_BeltLink_{slot:02d}", link_m)
        col.objects.link(c_obj); col.objects.link(l_obj)
        c_obj.parent, l_obj.parent = root, (root if slot == 0 else c_obj)
        belt_objs.append(c_obj)
        for fi in belt_kfs:
            pos, rot = _belt_curve_point(float(slot) - (C.belt_advance_step(float(fi)) % 1.0))
            c_obj.location, c_obj.rotation_euler = pos, rot
            c_obj.keyframe_insert("location", frame=fi); c_obj.keyframe_insert("rotation_euler", frame=fi)
            if slot == 0:
                l_obj.location, l_obj.rotation_euler = pos, rot
                l_obj.keyframe_insert("location", frame=fi); l_obj.keyframe_insert("rotation_euler", frame=fi)
        if slot == 0:
            SA.keyframe_visibility(c_obj, [(1, 295), (1128, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
            SA.keyframe_visibility(l_obj, [(1, 326), (1128, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
            for fi in (295, 304, 315, 325):
                sp_u = C.smoothstep(298.0, 324.0, float(fi))
                l_obj.location = (C.FEED_TRAY_X - 0.006 * sp_u, -0.012 * sp_u, C.FEED_TRAY_Z + 0.008 * sp_u)
                l_obj.rotation_euler = (-0.38 * sp_u, -0.18 * sp_u, 0.22 * sp_u)
                l_obj.keyframe_insert("location", frame=fi); l_obj.keyframe_insert("rotation_euler", frame=fi)
    if wrap_cuts:
        SA.set_fcurve_interp(belt_objs, interp="CONSTANT", frames=wrap_cuts)

    hero_live, hero_case, hero_bul = (bpy.data.objects.new("MG_HeroRound1_Live", live_m), bpy.data.objects.new("MG_HeroRound1_Case", case_m), bpy.data.objects.new("MG_HeroRound1_Bullet", bul_m))
    for o in (hero_live, hero_case, hero_bul):
        col.objects.link(o); o.parent = root
    for fi in sorted(set(range(296, 880, 2)) | {296, 311, 315, 487, 535, 536, 867, 875}):
        ff = float(fi)
        if ff <= 487.0:
            u = C.clamp((C.bolt_progress_01(ff) - 0.753) / (1.0 - 0.753), 0.0, 1.0)
            pos, pitch = (C.lerp(C.FEED_TRAY_X, 0.098, u), 0.0, C.lerp(C.FEED_TRAY_Z, 0.0, u)), 0.28 * math.sin(math.pi * u)
        elif ff <= 867.0:
            pos, pitch = (0.098, 0.0, 0.0), 0.0
        else:
            u = C.smoothstep(867.0, 876.0, ff)
            pos, pitch = (C.lerp(0.098, C.EJECT_PORT_POS[0], u), C.lerp(0.0, C.EJECT_PORT_POS[1], u), C.lerp(0.0, C.EJECT_PORT_POS[2], u)), 0.0
        for o in (hero_live, hero_case):
            o.location, o.rotation_euler = pos, (0.0, pitch, 0.0)
            o.keyframe_insert("location", frame=fi); o.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(hero_live, [(296, 535)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hero_case, [(536, 875)], total_frames=C.TOTAL_FRAMES)
    for fi in range(536, 834, 2):
        bx = C.bullet_b1_x(float(fi))
        if bx is not None:
            hero_bul.location, hero_bul.rotation_euler = (bx, 0.0, 0.0), ((fi - 536) * 0.45, 0.0, 0.0)
            hero_bul.keyframe_insert("location", frame=fi); hero_bul.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(hero_bul, [(536, 832)], total_frames=C.TOTAL_FRAMES)
    eject_objs: list[Any] = []
    for is_link, m_data, tag in ((False, case_m, "MG_EjectBrass_S1"), (True, link_m, "MG_EjectLink_S1")):
        eo = bpy.data.objects.new(tag, m_data); col.objects.link(eo); eject_objs.append(eo)
        base = C.LINK_EJECT_POS if is_link else C.EJECT_PORT_POS
        for fi in range(876, 1068, 2):
            t = (fi - 876.0) / 180.0; dt = t - (19.0 / 180.0)
            eo.location = (base[0] + (0.72 if is_link else 0.55) * t, base[1] - (0.78 if is_link else 0.95) * t,
                           base[2] + (0.22 if is_link else 0.04) * t - (0.78 if is_link else 0.85) * t * t)
            eo.rotation_euler = ((0.85 if is_link else 0.55) + 14.0 * dt, (-0.65 if is_link else -0.45) - 16.5 * dt, (0.95 if is_link else 0.72) + 11.0 * dt)
            eo.keyframe_insert("location", frame=fi); eo.keyframe_insert("rotation_euler", frame=fi)
        SA.keyframe_visibility(eo, [(876, 1066)], total_frames=C.TOTAL_FRAMES)
    eject_objs.extend(_animate_burst_pool(col, case_m, "MG_BurstBrass", 12, C.EJECT_PORT_POS, 0.30, 0.48, 0.28))
    eject_objs.extend(_animate_burst_pool(col, link_m, "MG_BurstLink", 8, C.LINK_EJECT_POS, 0.22, 0.36, 0.22))
    print(f"[hero_mg_internals] Built CNC sear/bolt/piston/lever, {_BELT_SLOTS}-rd belt & {len(eject_objs)} ejectors.", flush=True)
    return {"trigger": trig_piv, "sear": sear_piv, "bolt": bolt_root, "piston": piston_root,
            "spring": spring_obj, "feed_lever": lever_piv, "hero_bullet": hero_bul, "ejectors": eject_objs}
