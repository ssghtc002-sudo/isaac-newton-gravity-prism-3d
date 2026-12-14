"""hero_missile.py — AIM-9X TIR-Proof Sapphire Dome, Flush CNC Cutaway, Matte Brand Stencil & JVC Vanes (<= 260 lines)."""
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
import hero_missile_seeker as SEEKER  # noqa: E402
import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _set_mat(obj: Any, mat: Any) -> None:
    if obj.type != "MESH" or mat is None:
        return
    mats = obj.data.materials
    if not mats:
        mats.append(mat)
    else:
        for i in range(len(mats)):
            mats[i] = mat


def _link_bm(name: str, bm: Any, col: Any, parent: Any, materials: list[Any], smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in materials:
        if m is not None:
            mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _make_x_tube(
    name: str, x0: float, x1: float, r_out: float, r_in: float, segs: int,
    a0_deg: float, a1_deg: float, col: Any, parent: Any, mat_outer: Any, mat_cut: Any, bevel: bool = True,
) -> Any:
    """Solid wall-thickness cylindrical sleeve or C-section cutaway along +X."""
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
            fc = bm.faces.new(verts)
            fc.material_index, fc.smooth = mi, sm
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
        bm = bmesh.new()
        bm.from_mesh(ch.data)
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                               plane_co=(0.0, 0.960, 0.0), plane_no=(0.0, 1.0, 0.0), clear_outer=True)
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                               plane_co=(0.0, -1.158, 0.0), plane_no=(0.0, -1.0, 0.0), clear_outer=True)
        kill = [f for f in bm.faces if f.calc_center_median().y < -1.10
                and math.hypot(f.calc_center_median().x, f.calc_center_median().z) > 0.067]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.normal_update()
        bm.to_mesh(ch.data)
        bm.free()
        ch.data.polygons.foreach_set("use_smooth", [True] * len(ch.data.polygons))


def _build_smooth_sapphire_dome(col: Any, parent: Any, mat_dome: Any) -> Any:
    """Smooth 64x32 thin-walled TIR-proof optical sapphire hemisphere (Solidify 1.8mm, shadow=False)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=0.0635,
                              matrix=Matrix.Translation((1.442, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    kill = [f for f in bm.faces if f.calc_center_median().x < 1.4415]
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    dome = _link_bm("AIM9X_Sapphire_OpticalDome", bm, col, parent, [mat_dome], smooth=True)
    sol = dome.modifiers.new("Sapphire_Wall", "SOLIDIFY")
    sol.thickness, sol.offset = 0.0018, -1.0
    dome.visible_shadow = False
    return dome


def _build_collar_and_stencil(col: Any, parent: Any, mats: dict[str, Any]) -> Any:
    """Satin titanium collar, recessed hex fasteners, 8-window laser fuse ring & matte GOYAL S MO stencil."""
    _make_x_tube("AIM9X_Titanium_Collar", 0.958, 1.164, 0.0638, 0.0565, 64, 0.0, 360.0, col, parent, mats["missile_titanium"], mats["missile_cut"])
    _make_x_tube("AIM9X_Dome_Bezel", 1.428, 1.444, 0.0642, 0.0585, 64, 0.0, 360.0, col, parent, mats["missile_titanium"], mats["missile_cut"])
    _make_x_tube("AIM9X_HE_Yellow_Band", 0.500, 0.545, 0.0644, 0.0630, 48, 0.0, 360.0, col, parent, mats["gold_highlight"], mats["missile_titanium"], False)
    _make_x_tube("AIM9X_Laser_Fuse_Collar", C.LASER_FUSE_X - 0.032, C.LASER_FUSE_X + 0.032, 0.0643, 0.0590, 48, 0.0, 360.0, col, parent, mats["missile_titanium"], mats["missile_cut"])

    bm_b = bmesh.new()
    for bx in (0.972, 1.154, 1.435):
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

    # Crisp 2-line matte aerospace stencil seated cleanly inside |NDC X| <= 0.80 on dark titanium collar!
    fcurve = bpy.data.curves.new("Brand_Stencil_Font", type="FONT")
    fcurve.body = "GOYAL S MO\nAIM-9X"
    fcurve.size, fcurve.extrude, fcurve.bevel_depth = 0.0086, 0.00050, 0.00010
    fcurve.space_line = 1.08
    fcurve.align_x, fcurve.align_y = "CENTER", "CENTER"
    fcurve.materials.append(mats["stencil_brand"])
    stencil = bpy.data.objects.new("Brand_Stencil_GOYAL_S_MO", fcurve)
    stencil.parent, stencil.location = parent, Vector(C.BRAND_LOCAL_POS)
    stencil.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    col.objects.link(stencil)
    return stencil


def _build_tail_fins_and_vanes(col: Any, parent: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """4x animated carbon rear servo fins & 4x sculpted tapered tungsten-copper JVC exhaust vanes."""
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
        bm_f.faces.new(vt)
        bm_f.faces.new(list(reversed(vb)))
        for i in range(4):
            j = (i + 1) % 4
            bm_f.faces.new((vt[i], vb[i], vb[j], vt[j]))
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        fin_obj = _link_bm(f"AIM9X_Carbon_Fin_{idx}", bm_f, col, piv, [mats["carbon_fin"]], smooth=False)
        bev = fin_obj.modifiers.new("Fin_Bevel", "BEVEL")
        bev.width, bev.segments = 0.0014, 2
        fin_pivots.append(piv)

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
        bm_v.faces.new(vt)
        bm_v.faces.new(list(reversed(vb)))
        for i in range(4):
            j = (i + 1) % 4
            bm_v.faces.new((vt[i], vb[i], vb[j], vt[j]))
        bmesh.ops.create_cone(bm_v, cap_ends=True, segments=16, radius1=0.0065, radius2=0.0058, depth=0.010,
                              matrix=Matrix.Translation((-0.010, 0.005, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
        v_obj = _link_bm(f"AIM9X_Tungsten_Vane_{idx}", bm_v, col, piv, [mats["tungsten_vane"]], smooth=False)
        bev = v_obj.modifiers.new("Vane_Bevel", "BEVEL")
        bev.width, bev.segments = 0.0010, 2
        vane_pivots.append(piv)
    return {"fin_pivots": fin_pivots, "vane_pivots": vane_pivots}


def _animate_missile(
    root: Any, closed_shell: Any, cutaway_sleeve: Any, hatch: Any, gimbal: dict[str, Any], tail: dict[str, Any]
) -> None:
    """Bake missile flight, seamless closed nose swap, gimbal, Stirling piston/crystals & fin/vane flutter."""
    kfs = SA.collect_adaptive_keyframes(
        C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=5,
        dense_windows=[(90, 160), (288, 360), (1405, 1445), (1475, 1955)],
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

        # Machined cold-finger sleeve stays rigid; 156 frost-crystal needles bloom fully by f=336 (f=340 hero!)
        c_sc = 0.04 + 0.96 * C.smoothstep(290.0, 336.0, ff)
        gimbal["frost_crystals"].scale = Vector((1.0, c_sc, c_sc))
        gimbal["frost_crystals"].keyframe_insert("scale", frame=fi)
        stroke = 0.0042 * math.sin(ff * 0.95) * C.smoothstep(285.0, 310.0, ff) * (1.0 - C.smoothstep(540.0, 598.0, ff))
        gimbal["piston"].location = Vector((stroke, 0.0, 0.0))
        gimbal["piston"].keyframe_insert("location", frame=fi)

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
    SA.keyframe_visibility(closed_shell, [(1, 97), (1434, blast_end)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(cutaway_sleeve, [(98, 1433)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(hatch, [(98, 150), (1410, 1433)], total_frames=C.TOTAL_FRAMES)
    special = {closed_shell, cutaway_sleeve, hatch}
    for ch in root.children_recursive:
        if ch.type in ("MESH", "FONT") and ch not in special:
            SA.keyframe_visibility(ch, [(1, blast_end)], total_frames=C.TOTAL_FRAMES)


def build_missile(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble hero AIM-9X Sidewinder with TIR-proof sapphire dome, seamless closed nose & macro seeker."""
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
    closed_shell = _make_x_tube("AIM9X_Nose_Closed_Shell", 1.160, 1.442, 0.0635, 0.0575, 64, 0.0, 360.0, col, root, mats["missile_white"], mats["missile_cut"], bevel=False)
    cutaway_sleeve = _make_x_tube("AIM9X_CNC_Cutaway_Sleeve", 1.160, 1.442, 0.0635, 0.0575, 56, -136.0, 128.0, col, root, mats["missile_white"], mats["missile_cut"])
    hatch = _make_x_tube("AIM9X_CNC_Cutaway_Hatch", 1.160, 1.442, 0.0635, 0.0575, 28, 127.6, 224.4, col, root, mats["missile_white"], mats["missile_cut"])
    stencil = _build_collar_and_stencil(col, root, mats)
    gimbal = SEEKER.build_gimbal_and_cryo(col, root, mats)
    tail = _build_tail_fins_and_vanes(col, root, mats)
    _animate_missile(root, closed_shell, cutaway_sleeve, hatch, gimbal, tail)
    return {"root": root, "body_glb": body_glb, "dome": dome, "closed_shell": closed_shell,
            "cutaway_sleeve": cutaway_sleeve, "hatch": hatch, "stencil": stencil, "gimbal": gimbal, "tail": tail}
