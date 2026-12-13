"""hero_missile.py — AIM-9X Smooth Sapphire Dome, Cassegrain Cryo Cutaway, Hex Bolts & 52mm JVC Vanes (<= 340 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_DIR = _EP_SRC.parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _set_mat(obj: Any, mat: Any) -> None:
    if obj.type != "MESH" or mat is None:
        return
    mats = obj.data.materials
    if not mats: mats.append(mat)
    else:
        for i in range(len(mats)): mats[i] = mat


def _link_bm(name: str, bm: Any, col: Any, parent: Any, materials: list[Any], smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in materials:
        if m is not None: mesh.materials.append(m)
    bm.normal_update(); bm.to_mesh(mesh); bm.free()
    if smooth: mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent; col.objects.link(obj)
    return obj


def _make_x_tube(
    name: str, x0: float, x1: float, r_out: float, r_in: float, segs: int,
    a0_deg: float, a1_deg: float, col: Any, parent: Any, mat_outer: Any, mat_cut: Any, bevel: bool = True
) -> Any:
    """Solid wall-thickness cylindrical sleeve or C-section cutaway along +X (zero birdcage)."""
    bm = bmesh.new()
    full = abs((a1_deg - a0_deg) - 360.0) < 1e-3
    ang = [math.radians(a0_deg + (a1_deg - a0_deg) * (i / segs)) for i in range(segs if full else segs + 1)]
    ro0 = [bm.verts.new((x0, r_out * math.cos(t), r_out * math.sin(t))) for t in ang]
    ro1 = [bm.verts.new((x1, r_out * math.cos(t), r_out * math.sin(t))) for t in ang]
    ri0 = [bm.verts.new((x0, r_in * math.cos(t), r_in * math.sin(t))) for t in ang]
    ri1 = [bm.verts.new((x1, r_in * math.cos(t), r_in * math.sin(t))) for t in ang]
    for i in range(segs):
        j = (i + 1) % segs if full else (i + 1)
        for verts, mi, sm in (((ro0[i], ro1[i], ro1[j], ro0[j]), 0, True), ((ri0[j], ri1[j], ri1[i], ri0[i]), 1, True),
                              ((ri0[i], ro0[i], ro0[j], ri0[j]), 1, False), ((ro1[i], ri1[i], ri1[j], ro1[j]), 1, False)):
            fc = bm.faces.new(verts); fc.material_index, fc.smooth = mi, sm
    if not full:
        for idx, rev in ((0, False), (-1, True)):
            vs = (ri0[idx], ri1[idx], ro1[idx], ro0[idx]) if rev else (ro0[idx], ro1[idx], ri1[idx], ri0[idx])
            bm.faces.new(vs).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _link_bm(name, bm, col, parent, [mat_outer, mat_cut], smooth=False)
    if bevel:
        bev = obj.modifiers.new("CNC_Bevel", "BEVEL")
        bev.width, bev.segments, bev.limit_method, bev.angle_limit = 0.0012, 2, "ANGLE", math.radians(38.0)
    return obj


def _trim_aim9x_glb(glb_root: Any, mat_body: Any) -> None:
    """Trim GLB nose past Y=+0.96m (for CNC cutaway) & aft of Y=-1.158m (zero Z-fighting on aft shroud)."""
    for ch in glb_root.children_recursive:
        if ch.type != "MESH":
            continue
        _set_mat(ch, mat_body)
        bm = bmesh.new(); bm.from_mesh(ch.data)
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                               plane_co=(0.0, 0.960, 0.0), plane_no=(0.0, 1.0, 0.0), clear_outer=True)
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                               plane_co=(0.0, -1.158, 0.0), plane_no=(0.0, -1.0, 0.0), clear_outer=True)
        kill = [f for f in bm.faces if f.calc_center_median().y < -1.10
                and math.hypot(f.calc_center_median().x, f.calc_center_median().z) > 0.067]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.normal_update(); bm.to_mesh(ch.data); bm.free()
        ch.data.polygons.foreach_set("use_smooth", [True] * len(ch.data.polygons))


def _build_smooth_sapphire_dome(col: Any, parent: Any, mat_dome: Any) -> Any:
    """Smooth 64x32 UV-sphere thin-walled optical sapphire hemisphere (Solidify 2.2mm, IOR 1.45, ZERO facets)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=0.0635,
                              matrix=Matrix.Translation((1.442, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    kill = [f for f in bm.faces if f.calc_center_median().x < 1.4415]
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    dome = _link_bm("AIM9X_Sapphire_OpticalDome", bm, col, parent, [mat_dome], smooth=True)
    sol = dome.modifiers.new("Sapphire_Wall", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0022, -1.0
    dome.visible_shadow = False
    return dome


def _build_collar_and_stencil(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Satin titanium collar, recessed hex fasteners, 8-window laser fuse ring & GOYAL S MO stencil."""
    _make_x_tube("AIM9X_Titanium_Collar", 0.958, 1.162, 0.0638, 0.0565, 64, 0.0, 360.0, col, parent, mats["missile_titanium"], mats["missile_cut"])
    _make_x_tube("AIM9X_Dome_Bezel", 1.428, 1.444, 0.0642, 0.0585, 64, 0.0, 360.0, col, parent, mats["missile_titanium"], mats["missile_cut"])
    _make_x_tube("AIM9X_HE_Yellow_Band", 0.500, 0.545, 0.0644, 0.0630, 48, 0.0, 360.0, col, parent, mats["gold_highlight"], mats["missile_titanium"], False)
    _make_x_tube("AIM9X_Laser_Fuse_Collar", C.LASER_FUSE_X - 0.032, C.LASER_FUSE_X + 0.032, 0.0643, 0.0590, 48, 0.0, 360.0, col, parent, mats["missile_titanium"], mats["missile_cut"])

    bm_b = bmesh.new()
    for bx in (0.972, 1.150, 1.435):
        for i in range(12):
            ang = i * (2.0 * math.pi / 12.0)
            m = Matrix.Translation((bx, 0.0639 * math.cos(ang), 0.0639 * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Rotation(math.pi * 0.5, 4, "Z")
            bmesh.ops.create_cone(bm_b, cap_ends=True, segments=6, radius1=0.0024, radius2=0.0020, depth=0.0022, matrix=m)
    _link_bm("AIM9X_Collar_HexFasteners", bm_b, col, parent, [mats["missile_chassis"]], smooth=False)

    bm_w = bmesh.new()
    for i in range(8):
        ang = i * (math.pi * 0.25) + math.pi * 0.125
        m = Matrix.Translation((C.LASER_FUSE_X, 0.0638 * math.cos(ang), 0.0638 * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X")
        bmesh.ops.create_cube(bm_w, size=1.0, matrix=m @ Matrix.Diagonal((0.022, 0.004, 0.011, 1.0)))
    _link_bm("AIM9X_Laser_Windows", bm_w, col, parent, [mats["laser_fuse_fan"]], smooth=False)

    fcurve = bpy.data.curves.new("Brand_Stencil_Font", type="FONT")
    fcurve.body, fcurve.size, fcurve.extrude, fcurve.bevel_depth = C.BRAND_MARK, 0.0090, 0.00055, 0.00012
    fcurve.align_x, fcurve.align_y = "CENTER", "CENTER"
    fcurve.materials.append(mats["stencil_brand"])
    stencil = bpy.data.objects.new("Brand_Stencil_GOYAL_S_MO", fcurve)
    stencil.parent, stencil.location = parent, Vector(C.BRAND_LOCAL_POS)
    stencil.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    col.objects.link(stencil)
    return stencil


def _build_gimbal_and_cryo(col: Any, parent: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Ribbed metallic chassis bulkhead, Cassegrain parabolic IR mirror, gimbal linkages, gold flex-PCB & rime cryo."""
    _make_x_tube("Seeker_Chassis_Liner", 1.162, 1.432, 0.0568, 0.0526, 48, -134.0, 126.0, col, parent, mats["missile_chassis"], mats["missile_cut"], False)
    for idx, rx in enumerate((1.178, 1.258, 1.334, 1.396)):
        _make_x_tube(f"Seeker_Chassis_Rib_{idx}", rx, rx + 0.007, 0.0532, 0.0445, 40, -132.0, 124.0, col, parent, mats["missile_chassis"], mats["missile_titanium"], False)

    yaw_e = bpy.data.objects.new("Seeker_Gimbal_Yaw", None)
    yaw_e.parent, yaw_e.location = parent, Vector((C.SEEKER_EYE_X - 0.012, 0.0, 0.0))
    col.objects.link(yaw_e)
    pitch_e = bpy.data.objects.new("Seeker_Gimbal_Pitch", None)
    pitch_e.parent = yaw_e; col.objects.link(pitch_e)

    _make_x_tube("Seeker_Yaw_Ring", -0.014, 0.014, 0.0455, 0.0410, 48, 0.0, 360.0, col, yaw_e, mats["missile_chassis"], mats["missile_titanium"], False)
    bm_m = bmesh.new()
    segs, rings = 48, 10
    r_verts = [[bm_m.verts.new((-0.016 + 0.016 * ((ri / (rings - 1)) ** 2),
                                (0.013 + 0.026 * (ri / (rings - 1))) * math.cos(2 * math.pi * s / segs),
                                (0.013 + 0.026 * (ri / (rings - 1))) * math.sin(2 * math.pi * s / segs)))
                for s in range(segs)] for ri in range(rings)]
    for ri in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm_m.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    bmesh.ops.create_cone(bm_m, cap_ends=True, segments=32, radius1=0.013, radius2=0.010, depth=0.005,
                          matrix=Matrix.Translation((0.024, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    _link_bm("Seeker_Cassegrain_Mirrors", bm_m, col, pitch_e, [mats["gold_highlight"]], smooth=True)

    bm_sp = bmesh.new()
    for i in range(3):
        ang = i * (2.0 * math.pi / 3.0) + 0.4
        m = Matrix.Translation((0.014, 0.024 * math.cos(ang), 0.024 * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Rotation(math.radians(-26.0), 4, "Z")
        bmesh.ops.create_cube(bm_sp, size=1.0, matrix=m @ Matrix.Diagonal((0.022, 0.028, 0.0022, 1.0)))
    _link_bm("Seeker_Mirror_Spider", bm_sp, col, pitch_e, [mats["missile_titanium"]], smooth=False)

    bm_eye = bmesh.new()
    bmesh.ops.create_uvsphere(bm_eye, u_segments=32, v_segments=20, radius=0.015, matrix=Matrix.Translation((-0.004, 0.0, 0.0)) @ Matrix.Diagonal((0.35, 1.0, 1.0, 1.0)))
    ir_eye = _link_bm("Seeker_IR_Focal_Eye", bm_eye, col, pitch_e, [mats["ir_sensor_chip"]], smooth=True)

    _make_x_tube("Cryo_Stirling_Compressor", 1.182, 1.268, 0.030, 0.016, 40, 0.0, 360.0, col, parent, mats["missile_chassis"], mats["missile_cut"], False)
    bm_fins = bmesh.new()
    for k in range(7):
        bmesh.ops.create_cone(bm_fins, cap_ends=True, segments=36, radius1=0.041, radius2=0.041, depth=0.0032,
                              matrix=Matrix.Translation((1.188 + k * 0.0115, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    # Continuous smooth curved Kapton/copper flex-ribbon harness + machined end-connectors (ZERO stair-step cubes!)
    rib = [[bm_fins.verts.new((C.lerp(1.258, 1.402, s / 23.0),
                               -0.037 + 0.006 * math.sin(s / 23.0 * math.pi) + dy,
                               -0.021 - 0.008 * math.sin(s / 23.0 * math.pi * 1.5) + dz))
            for dy, dz in ((-0.0008, -0.0048), (0.0008, -0.0048), (0.0008, 0.0048), (-0.0008, 0.0048))]
           for s in range(24)]
    for s in range(23):
        for k in range(4):
            bm_fins.faces.new((rib[s][k], rib[s + 1][k], rib[s + 1][(k + 1) % 4], rib[s][(k + 1) % 4]))
    _link_bm("Cryo_Copper_And_FlexPCB", bm_fins, col, parent, [mats["gold_highlight"]], smooth=True)

    bm_act = bmesh.new()
    for sz in (-0.028, 0.028):
        bmesh.ops.create_cone(bm_act, cap_ends=True, segments=16, radius1=0.0032, radius2=0.0032, depth=0.135,
                              matrix=Matrix.Translation((1.332, -0.026, sz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for ex, ey, ez in ((1.258, -0.037, -0.021), (1.402, -0.037, -0.013)):
        bmesh.ops.create_cube(bm_act, size=1.0, matrix=Matrix.Translation((ex, ey, ez)) @ Matrix.Diagonal((0.008, 0.005, 0.013, 1.0)))
    _link_bm("Seeker_Gimbal_Actuator_Rods", bm_act, col, parent, [mats["missile_chassis"]], smooth=True)

    # Macro-displaced crystalline rime-ice crust (0.8-2.0mm real silhouette frost so OIDN preserves crunch!)
    bm_fr = bmesh.new()
    f_segs, f_rings = 44, 24
    fr = [[bm_fr.verts.new((C.lerp(1.268, 1.394, ri / (f_rings - 1)),
                            (0.0202 + (max(0.0, math.sin(math.pi * ri / (f_rings - 1))) ** 0.35) * max(
                                0.0008, 0.0014 + 0.0007 * math.sin(2 * math.pi * s / f_segs * 7.0 + ri * 0.95)
                                + 0.0005 * math.cos(2 * math.pi * s / f_segs * 11.0 - ri * 1.35))) * math.cos(2 * math.pi * s / f_segs),
                            (0.0202 + (max(0.0, math.sin(math.pi * ri / (f_rings - 1))) ** 0.35) * max(
                                0.0008, 0.0014 + 0.0007 * math.sin(2 * math.pi * s / f_segs * 7.0 + ri * 0.95)
                                + 0.0005 * math.cos(2 * math.pi * s / f_segs * 11.0 - ri * 1.35))) * math.sin(2 * math.pi * s / f_segs)))
           for s in range(f_segs)] for ri in range(f_rings)]
    for ri in range(f_rings - 1):
        for s in range(f_segs):
            bm_fr.faces.new((fr[ri][s], fr[ri + 1][s], fr[ri + 1][(s + 1) % f_segs], fr[ri][(s + 1) % f_segs]))
    bm_fr.faces.new(list(reversed(fr[0]))); bm_fr.faces.new(fr[-1])
    bmesh.ops.recalc_face_normals(bm_fr, faces=bm_fr.faces)
    frost = _link_bm("Cryo_Cold_Finger_Frost", bm_fr, col, parent, [mats["cryo_frost"]], smooth=True)
    return {"yaw": yaw_e, "pitch": pitch_e, "ir_eye": ir_eye, "frost_finger": frost}


def _build_tail_fins_and_vanes(col: Any, parent: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """4x animated carbon rear servo fins & 4x sculpted 52mm tapered tungsten-copper JVC exhaust vanes."""
    _make_x_tube("AIM9X_Aft_Actuator_Shroud", -1.495, -1.160, 0.0638, 0.0540, 48, 0.0, 360.0, col, parent, mats["missile_titanium"], mats["missile_cut"])
    bm_noz = bmesh.new()
    bmesh.ops.create_cone(bm_noz, cap_ends=False, segments=48, radius1=0.056, radius2=0.042, depth=0.075,
                          matrix=Matrix.Translation((-1.482, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    _link_bm("AIM9X_Rocket_Nozzle", bm_noz, col, parent, [mats["tungsten_vane"]], smooth=True)

    fin_pivots: list[Any] = []
    for idx, deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        rad = math.radians(deg)
        piv = bpy.data.objects.new(f"AIM9X_ServoFin_Pivot_{idx}", None)
        piv.parent, piv.location = parent, Vector((C.FIN_REAR_X, 0.062 * math.cos(rad), 0.062 * math.sin(rad)))
        piv.rotation_mode, piv.rotation_euler = "ZYX", Euler((rad, 0.0, 0.0), "ZYX")
        col.objects.link(piv)
        bm_f = bmesh.new()
        pts = [(-0.115, 0.000), (0.115, 0.000), (0.040, 0.144), (-0.115, 0.134)]
        vt = [bm_f.verts.new((px, py, 0.0044)) for px, py in pts]
        vb = [bm_f.verts.new((px, py, -0.0044)) for px, py in pts]
        bm_f.faces.new(vt); bm_f.faces.new(list(reversed(vb)))
        for i in range(4):
            j = (i + 1) % 4
            bm_f.faces.new((vt[i], vb[i], vb[j], vt[j]))
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        fin_obj = _link_bm(f"AIM9X_Carbon_Fin_{idx}", bm_f, col, piv, [mats["carbon_fin"]], smooth=False)
        bev = fin_obj.modifiers.new("Fin_Bevel", "BEVEL"); bev.width, bev.segments = 0.0014, 2
        fin_pivots.append(piv)

    # 4 sculpted tapered tungsten-copper JVC vanes seated flush inside nozzle rim (piv r=48mm, hinge<=58mm, aft<=34mm)
    vane_pivots: list[Any] = []
    for idx, deg in enumerate((0.0, 90.0, 180.0, 270.0)):
        rad = math.radians(deg)
        piv = bpy.data.objects.new(f"AIM9X_JVC_Vane_Pivot_{idx}", None)
        piv.parent, piv.location = parent, Vector((C.JVC_VANE_X, 0.048 * math.cos(rad), 0.048 * math.sin(rad)))
        piv.rotation_mode, piv.rotation_euler = "ZYX", Euler((rad, 0.0, 0.0), "ZYX")
        col.objects.link(piv)
        bm_v = bmesh.new()
        prof = ((0.004, 0.004, 0.0038), (-0.034, 0.002, 0.0028), (-0.028, -0.036, 0.0016), (0.002, -0.030, 0.0022))
        vt, vb = [bm_v.verts.new(p) for p in prof], [bm_v.verts.new((p[0], p[1], -p[2])) for p in prof]
        bm_v.faces.new(vt); bm_v.faces.new(list(reversed(vb)))
        for i in range(4):
            j = (i + 1) % 4
            bm_v.faces.new((vt[i], vb[i], vb[j], vt[j]))
        bmesh.ops.create_cone(bm_v, cap_ends=True, segments=16, radius1=0.0065, radius2=0.0058, depth=0.010,
                              matrix=Matrix.Translation((-0.010, 0.005, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
        v_obj = _link_bm(f"AIM9X_Tungsten_Vane_{idx}", bm_v, col, piv, [mats["tungsten_vane"]], smooth=False)
        bev = v_obj.modifiers.new("Vane_Bevel", "BEVEL"); bev.width, bev.segments = 0.0010, 2
        vane_pivots.append(piv)
    return {"fin_pivots": fin_pivots, "vane_pivots": vane_pivots}


def _animate_missile(root: Any, hatch: Any, gimbal: dict[str, Any], tail: dict[str, Any]) -> None:
    """Bake missile trajectory, CNC cutaway hatch seal, gimbal tracking, frost & fin/vane flutter."""
    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=5,
        dense_windows=[(90, 160), (288, 410), (1405, 1445), (1475, 1955)],
    )
    prev_rot: tuple[float, float, float] | None = None
    for fi in kfs:
        ff = float(fi)
        pose = C.missile_pose(ff)
        root.location = Vector(pose["loc"])
        prev_rot = SA.unwrap_euler_xyz(pose["rot_rad"], prev_rot)
        root.rotation_mode, root.rotation_euler = "XYZ", Euler(prev_rot, "XYZ")
        root.keyframe_insert("location", frame=fi)
        root.keyframe_insert("rotation_euler", frame=fi)

        op = C.cutaway_open_factor(ff)
        hatch.location = Vector((0.0, -0.34 * op, 0.44 * op))
        hatch.rotation_euler = Euler((math.radians(-38.0 * op), 0.0, 0.0), "XYZ")
        hatch.keyframe_insert("location", frame=fi)
        hatch.keyframe_insert("rotation_euler", frame=fi)

        gy, gp = C.seeker_gimbal_rad(ff)
        gimbal["yaw"].rotation_euler = Euler((0.0, 0.0, gy), "XYZ")
        gimbal["pitch"].rotation_euler = Euler((0.0, -gp, 0.0), "XYZ")
        gimbal["yaw"].keyframe_insert("rotation_euler", frame=fi)
        gimbal["pitch"].keyframe_insert("rotation_euler", frame=fi)

        sc = 0.78 + 0.34 * C.cryo_chill_factor(ff)
        gimbal["frost_finger"].scale = Vector((1.0, sc, sc))
        gimbal["frost_finger"].keyframe_insert("scale", frame=fi)

        ctrl = C.control_deflections_rad(ff)
        for idx, piv in enumerate(tail["fin_pivots"]):
            defl = ctrl["fin_pitch_rad"] if idx % 2 == 0 else ctrl["fin_yaw_rad"]
            piv.rotation_euler = Euler((math.radians(45.0 + idx * 90.0), defl, 0.0), "ZYX")
            piv.keyframe_insert("rotation_euler", frame=fi)
        for idx, piv in enumerate(tail["vane_pivots"]):
            sign = 1.0 if idx in (0, 1) else -1.0
            v_ang = ctrl["vane_deflect_rad"] if idx % 2 == 0 else (ctrl["fin_yaw_rad"] * 1.25)
            piv.rotation_euler = Euler((math.radians(idx * 90.0), sign * v_ang, 0.0), "ZYX")
            piv.keyframe_insert("rotation_euler", frame=fi)

    blast_end = int(C.EV["tail_blast"])
    SA.keyframe_visibility(hatch, [(1, 150), (1410, blast_end)], total_frames=C.TOTAL_FRAMES)
    for ch in root.children_recursive:
        if ch.type in ("MESH", "FONT") and ch is not hatch:
            SA.keyframe_visibility(ch, [(1, blast_end)], total_frames=C.TOTAL_FRAMES)


def build_missile(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble hero AIM-9X Sidewinder with smooth 64x32 sapphire dome, Cassegrain cryo cutaway & 52mm JVC vanes."""
    root = local_roots["missile"]
    root.hide_viewport = root.hide_render = False

    body_glb = cc0_assets.import_3d_asset(
        _EP_DIR / "assets" / "aim9x_sidewinder.glb", root_name="AIM9X_Body_GLB",
        collection=col, target_max_dim_m=None, ground_z0=False,
    )
    body_glb.parent = root
    body_glb.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")
    _trim_aim9x_glb(body_glb, mats["missile_white"])

    dome = _build_smooth_sapphire_dome(col, root, mats["sapphire_dome"])
    _make_x_tube("AIM9X_CNC_Cutaway_Sleeve", 1.160, 1.442, 0.0635, 0.0575, 56, -136.0, 128.0, col, root, mats["missile_white"], mats["missile_cut"])
    hatch = _make_x_tube("AIM9X_CNC_Cutaway_Hatch", 1.160, 1.442, 0.0636, 0.0576, 28, 128.0, 224.0, col, root, mats["missile_white"], mats["missile_cut"])
    stencil = _build_collar_and_stencil(col, root, mats)
    gimbal = _build_gimbal_and_cryo(col, root, mats)
    tail = _build_tail_fins_and_vanes(col, root, mats)
    _animate_missile(root, hatch, gimbal, tail)
    return {"root": root, "body_glb": body_glb, "dome": dome, "hatch": hatch, "stencil": stencil, "gimbal": gimbal, "tail": tail}
