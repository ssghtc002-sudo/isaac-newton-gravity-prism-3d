"""hero_missile_seeker.py — Beat 1 Macro Product-Shot Seeker Gimbal, Germanium Lens, Copper Coils & 77K Stirling Cryo (<= 240 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import missile_contract as C  # noqa: E402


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
    a0_deg: float, a1_deg: float, col: Any, parent: Any, mat_outer: Any, mat_cut: Any,
) -> Any:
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
    return _link_bm(name, bm, col, parent, [mat_outer, mat_cut], smooth=False)


def _add_curved_tube(bm: Any, pts: list[tuple[float, float, float]], rad: float, segs: int = 12) -> None:
    """Sweep a smooth watertight tubular spline along `pts` (capillary pipe / flex conduit)."""
    rings: list[list[Any]] = []
    for i, p in enumerate(pts):
        p_v = Vector(p)
        t_v = (Vector(pts[min(len(pts) - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t_v.z) < 0.92 else Vector((0.0, 1.0, 0.0))
        u_v = t_v.cross(up).normalized()
        v_v = t_v.cross(u_v).normalized()
        rings.append([
            bm.verts.new(p_v + (u_v * math.cos(2 * math.pi * s / segs) + v_v * math.sin(2 * math.pi * s / segs)) * rad)
            for s in range(segs)
        ])
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i + 1][s], rings[i + 1][sn], rings[i][sn]))


def _build_gimbal_optics(col: Any, parent: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """2-axis gold-anodized IR gimbal cradle, Cassegrain mirror, multi-coated germanium lens & copper coils."""
    yaw_e = bpy.data.objects.new("Seeker_Gimbal_Yaw", None)
    yaw_e.parent, yaw_e.location = parent, Vector((C.SEEKER_EYE_X - 0.012, 0.0, 0.0))
    col.objects.link(yaw_e)
    pitch_e = bpy.data.objects.new("Seeker_Gimbal_Pitch", None)
    pitch_e.parent = yaw_e
    col.objects.link(pitch_e)

    # Outer titanium yaw gimbal ring + bearing trunnions
    _make_x_tube("Seeker_Yaw_Ring", -0.015, 0.015, 0.0462, 0.0412, 48, 0.0, 360.0, col, yaw_e, mats["missile_chassis"], mats["missile_titanium"])
    _make_x_tube("Seeker_Pitch_GoldCradle", -0.012, 0.014, 0.0405, 0.0368, 48, 0.0, 360.0, col, pitch_e, mats["gold_highlight"], mats["missile_titanium"])

    # Parabolic gold-anodized Cassegrain primary mirror + secondary optical spider
    bm_m = bmesh.new()
    segs, rings = 48, 12
    r_verts = [[bm_m.verts.new((-0.016 + 0.017 * ((ri / (rings - 1)) ** 2),
                                (0.012 + 0.025 * (ri / (rings - 1))) * math.cos(2 * math.pi * s / segs),
                                (0.012 + 0.025 * (ri / (rings - 1))) * math.sin(2 * math.pi * s / segs)))
                for s in range(segs)] for ri in range(rings)]
    for ri in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm_m.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    # Precision threaded lens retaining bezel ring
    bmesh.ops.create_cone(bm_m, cap_ends=False, segments=48, radius1=0.0215, radius2=0.0195, depth=0.011,
                          matrix=Matrix.Translation((0.015, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    bmesh.ops.create_cone(bm_m, cap_ends=True, segments=36, radius1=0.013, radius2=0.010, depth=0.005,
                          matrix=Matrix.Translation((0.026, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    _link_bm("Seeker_Cassegrain_Mirrors", bm_m, col, pitch_e, [mats["gold_highlight"]], smooth=True)

    # Multi-coated convex IR Germanium meniscus objective lens (48x16 smooth optical dome!)
    bm_ge = bmesh.new()
    g_segs, g_rings = 48, 14
    g_verts = []
    for ri in range(g_rings):
        u = ri / float(g_rings - 1)
        r_g = 0.0185 * math.sin(u * math.pi * 0.5)
        x_g = 0.018 + 0.0058 * math.cos(u * math.pi * 0.5)
        g_verts.append([bm_ge.verts.new((x_g, r_g * math.cos(2 * math.pi * s / g_segs), r_g * math.sin(2 * math.pi * s / g_segs))) for s in range(g_segs)])
    for ri in range(g_rings - 1):
        for s in range(g_segs):
            sn = (s + 1) % g_segs
            bm_ge.faces.new((g_verts[ri][s], g_verts[ri + 1][s], g_verts[ri + 1][sn], g_verts[ri][sn]))
    bmesh.ops.recalc_face_normals(bm_ge, faces=bm_ge.faces)
    _link_bm("Seeker_Germanium_Lens", bm_ge, col, pitch_e, [mats["germanium_lens"]], smooth=True)

    # 3-vane titanium optical spider + bearing caps
    bm_sp = bmesh.new()
    for i in range(3):
        ang = i * (2.0 * math.pi / 3.0) + 0.4
        m = Matrix.Translation((0.015, 0.024 * math.cos(ang), 0.024 * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Rotation(math.radians(-26.0), 4, "Z")
        bmesh.ops.create_cube(bm_sp, size=1.0, matrix=m @ Matrix.Diagonal((0.022, 0.028, 0.0020, 1.0)))
    for sy in (-0.0435, 0.0435):
        bmesh.ops.create_cone(bm_sp, cap_ends=True, segments=16, radius1=0.0062, radius2=0.0052, depth=0.007,
                              matrix=Matrix.Translation((0.0, sy, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    _link_bm("Seeker_Mirror_Spider", bm_sp, col, pitch_e, [mats["missile_titanium"]], smooth=False)

    # 4 wound copper gimbal torque-motor micro-coils
    bm_co = bmesh.new()
    for sx, sy, sz, rot_ax in ((0.0, -0.040, 0.0, "X"), (0.0, 0.040, 0.0, "X"),
                               (-0.002, 0.0, -0.040, "Y"), (-0.002, 0.0, 0.040, "Y")):
        rm = Matrix.Rotation(math.pi * 0.5, 4, rot_ax)
        bmesh.ops.create_cone(bm_co, cap_ends=True, segments=28, radius1=0.0085, radius2=0.0085, depth=0.010,
                              matrix=Matrix.Translation((sx, sy, sz)) @ rm)
    _link_bm("Seeker_Copper_MicroCoils", bm_co, col, yaw_e, [mats["copper_coil"]], smooth=True)

    # 128x128 InSb focal-plane IR silicon eye
    bm_eye = bmesh.new()
    bmesh.ops.create_uvsphere(bm_eye, u_segments=32, v_segments=20, radius=0.0145,
                              matrix=Matrix.Translation((-0.003, 0.0, 0.0)) @ Matrix.Diagonal((0.35, 1.0, 1.0, 1.0)))
    ir_eye = _link_bm("Seeker_IR_Focal_Eye", bm_eye, col, pitch_e, [mats["ir_sensor_chip"]], smooth=True)
    return yaw_e, pitch_e, ir_eye


def _build_stirling_cryo(col: Any, parent: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """Honed Stirling linear cryo-cooler piston, copper radiator fins, capillary tube & 77K frost crystals."""
    _make_x_tube("Cryo_Stirling_Housing", 1.178, 1.268, 0.031, 0.017, 44, 0.0, 360.0, col, parent, mats["stirling_piston"], mats["missile_cut"])

    # Reciprocating Stirling micro-piston rod (animated at 18 Hz during cryo chill!)
    bm_p = bmesh.new()
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=28, radius1=0.0135, radius2=0.0135, depth=0.072,
                          matrix=Matrix.Translation((1.250, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    bmesh.ops.create_cone(bm_p, cap_ends=True, segments=28, radius1=0.0175, radius2=0.0175, depth=0.012,
                          matrix=Matrix.Translation((1.278, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    piston = _link_bm("Cryo_Stirling_Piston", bm_p, col, parent, [mats["stirling_piston"]], smooth=True)

    # 8 wound-copper heat-rejection radiator fins + curved helium capillary transfer pipe
    bm_cu = bmesh.new()
    for k in range(8):
        bmesh.ops.create_cone(bm_cu, cap_ends=True, segments=40, radius1=0.042, radius2=0.042, depth=0.0028,
                              matrix=Matrix.Translation((1.184 + k * 0.0108, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    cap_pts = [(C.lerp(1.258, 1.385, i / 15.0), -0.028 - 0.008 * math.sin(i / 15.0 * math.pi),
                0.018 + 0.009 * math.cos(i / 15.0 * math.pi * 1.5)) for i in range(16)]
    _add_curved_tube(bm_cu, cap_pts, rad=0.0026, segs=12)
    _link_bm("Cryo_Copper_Radiator_And_Capillary", bm_cu, col, parent, [mats["copper_coil"]], smooth=True)

    # Smooth curved Kapton/gold flex-PCB ribbon harness
    bm_flex = bmesh.new()
    rib = [[bm_flex.verts.new((C.lerp(1.256, 1.402, s / 23.0),
                               -0.037 + 0.006 * math.sin(s / 23.0 * math.pi) + dy,
                               -0.021 - 0.008 * math.sin(s / 23.0 * math.pi * 1.5) + dz))
            for dy, dz in ((-0.0008, -0.0046), (0.0008, -0.0046), (0.0008, 0.0046), (-0.0008, 0.0046))]
           for s in range(24)]
    for s in range(23):
        for k in range(4):
            bm_flex.faces.new((rib[s][k], rib[s + 1][k], rib[s + 1][(k + 1) % 4], rib[s][(k + 1) % 4]))
    _link_bm("Cryo_Gold_FlexPCB", bm_flex, col, parent, [mats["gold_highlight"]], smooth=True)

    # Stainless gimbal actuator linkages & end-connectors
    bm_act = bmesh.new()
    for sz in (-0.028, 0.028):
        bmesh.ops.create_cone(bm_act, cap_ends=True, segments=16, radius1=0.0030, radius2=0.0030, depth=0.135,
                              matrix=Matrix.Translation((1.332, -0.026, sz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for ex, ey, ez in ((1.256, -0.037, -0.021), (1.402, -0.037, -0.013)):
        bmesh.ops.create_cube(bm_act, size=1.0, matrix=Matrix.Translation((ex, ey, ez)) @ Matrix.Diagonal((0.008, 0.005, 0.013, 1.0)))
    _link_bm("Seeker_Gimbal_Actuator_Rods", bm_act, col, parent, [mats["missile_chassis"]], smooth=True)

    # Machined metallic cold-finger sleeve with 9 precision cooling flanges/grooves + rime frost collar
    bm_fr = bmesh.new()
    bmesh.ops.create_cone(bm_fr, cap_ends=True, segments=44, radius1=0.0176, radius2=0.0176, depth=0.128,
                          matrix=Matrix.Translation((1.331, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for k in range(9):
        fx = 1.274 + k * 0.0142
        ret = bmesh.ops.create_cone(bm_fr, cap_ends=True, segments=44, radius1=0.0212, radius2=0.0204, depth=0.0052,
                                    matrix=Matrix.Translation((fx, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
        for v in ret["verts"]:
            for fc in v.link_faces:
                fc.material_index = 0 if k % 2 == 0 else 1
    bmesh.ops.recalc_face_normals(bm_fr, faces=bm_fr.faces)
    frost = _link_bm("Cryo_Cold_Finger_Frost", bm_fr, col, parent, [mats["stirling_piston"], mats["cryo_frost"]], smooth=False)

    # 156 sharp sparkling faceted hexagonal 77K frost-crystal needle clusters (primary + radiating spurs!)
    bm_cr = bmesh.new()
    for i in range(52):
        u = 0.04 + 0.92 * ((i * 0.618034) % 1.0)
        ang0 = (i * 2.399963) + 0.22 * math.sin(i * 1.9)
        cx0 = C.lerp(1.270, 1.392, u)
        rad_base = 0.0196 + 0.0014 * ((i * 0.41) % 1.0)
        for spur in range(3):
            ang = ang0 + (spur - 1) * 0.14
            cx = cx0 + (spur - 1) * 0.0022
            h_c = (0.0056 + 0.0054 * (((i * 3 + spur) * 0.371) % 1.0)) * (1.0 if spur == 1 else 0.78)
            w_c = (0.0011 + 0.0008 * (((i * 3 + spur) * 0.533) % 1.0)) * (1.0 if spur == 1 else 0.75)
            tilt_y = 0.42 * math.sin(i * 2.7 + spur * 1.9) + (spur - 1) * 0.28
            tilt_x = 0.22 * math.cos(i * 1.7 - spur * 1.3)
            m = (Matrix.Translation((cx, rad_base * math.cos(ang), rad_base * math.sin(ang)))
                 @ Matrix.Rotation(ang - math.pi * 0.5, 4, "X")
                 @ Matrix.Rotation(tilt_y, 4, "Y") @ Matrix.Rotation(tilt_x, 4, "X")
                 @ Matrix.Translation((0.0, 0.0, h_c * 0.42)))
            bmesh.ops.create_cone(bm_cr, cap_ends=True, segments=6, radius1=w_c, radius2=0.00014, depth=h_c, matrix=m)
    bmesh.ops.recalc_face_normals(bm_cr, faces=bm_cr.faces)
    crystals = _link_bm("Cryo_Frost_Crystals", bm_cr, col, parent, [mats["cryo_frost"]], smooth=False)
    return piston, frost, crystals


def _build_cutaway_interior_lights(col: Any, parent: Any) -> tuple[Any, Any]:
    """Localized cool-white cutaway bay fill lights (5.5W frost bay + 4.0W coil bay, active f=104..599 only)."""
    import studio_animation as SA  # noqa: E402

    def _make_fill(name: str, loc: Vector, watts: float, soft_r: float) -> Any:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size, ld.energy = (0.88, 0.95, 1.0), soft_r, 0.0
        l_obj = bpy.data.objects.new(name, ld)
        l_obj.parent, l_obj.location = parent, loc
        for attr in ("visible_camera", "visible_transmission"):
            if hasattr(l_obj, attr):
                setattr(l_obj, attr, False)
        col.objects.link(l_obj)
        for f, pwr in ((1, 0.0), (96, 0.0), (104, watts), (599, watts), (600, 0.0), (C.TOTAL_FRAMES, 0.0)):
            ld.energy = float(pwr)
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="CONSTANT", frames=(599,))
        return l_obj

    bay_l = _make_fill("Light_Cutaway_InteriorFill", Vector((1.310, -0.048, 0.016)), 5.5, 0.055)
    coil_l = _make_fill("Light_Cutaway_CoilFill", Vector((1.215, -0.056, 0.012)), 4.0, 0.048)
    return bay_l, coil_l


def build_gimbal_and_cryo(col: Any, parent: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble full Beat 1 macro internals: ribbed chassis, bulkhead, germanium/Cassegrain gimbal, copper coils & cryo."""
    alu_mat = mats.get("bay_satin_alu", mats["missile_chassis"])
    _make_x_tube("Seeker_Chassis_Liner", 1.162, 1.432, 0.0568, 0.0526, 48, -134.0, 126.0, col, parent,
                 mats["missile_chassis"], alu_mat)
    # Satin-anodized aluminum rear bay bulkhead disc at x=1.170 (r=0.053) sealing black void behind copper coils
    bm_bk = bmesh.new()
    bmesh.ops.create_cone(bm_bk, cap_ends=True, segments=48, radius1=0.053, radius2=0.053, depth=0.005,
                          matrix=Matrix.Translation((1.170, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    bmesh.ops.recalc_face_normals(bm_bk, faces=bm_bk.faces)
    _link_bm("Seeker_Rear_Bay_Bulkhead", bm_bk, col, parent, [alu_mat], smooth=False)
    for idx, rx in enumerate((1.178, 1.258, 1.334, 1.396)):
        _make_x_tube(f"Seeker_Chassis_Rib_{idx}", rx, rx + 0.007, 0.0532, 0.0445, 40, -132.0, 124.0, col, parent, mats["missile_chassis"], mats["missile_titanium"])
    yaw_e, pitch_e, ir_eye = _build_gimbal_optics(col, parent, mats)
    piston, frost, crystals = _build_stirling_cryo(col, parent, mats)
    bay_light, coil_light = _build_cutaway_interior_lights(col, parent)
    return {"yaw": yaw_e, "pitch": pitch_e, "ir_eye": ir_eye, "piston": piston,
            "frost_finger": frost, "frost_crystals": crystals, "bay_light": bay_light, "coil_light": coil_light}
