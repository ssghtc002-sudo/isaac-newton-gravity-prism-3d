"""hero_shotgun_trigger.py — Machined SPAS-12 Cutaway Trigger, Guard, Gold Sear, Internal Hammer & Chrome Firing Pin."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import shotgun_contract as C
import studio_animation as SA


def _mat(mats: dict[str, Any], key: str, fallback: str = "receiver_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.location, obj.rotation_mode = parent, loc, "XYZ"
    col.objects.link(obj)
    return obj


def _add_box(bm: Any, center: tuple[float, float, float], size: tuple[float, float, float], mi: int = 0, bevel: float = 0.0005) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*size, 1.0)))
    verts = set(res["verts"])
    edges = [e for e in bm.edges if e.verts[0] in verts and e.verts[1] in verts]
    if bevel > 0.0 and edges:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    cx, cy, cz = center
    hx, hy, hz = size[0] * 0.55, size[1] * 0.55, size[2] * 0.55
    for f in bm.faces:  # Re-query faces after bevel (Blender 5.3 rule)
        c = f.calc_center_median()
        if abs(c.x - cx) <= hx and abs(c.y - cy) <= hy and abs(c.z - cz) <= hz:
            f.material_index = mi


def _extrude_xz_profile(bm: Any, pts_xz: list[tuple[float, float]], half_y: float, mi: int = 0, bevel: float = 0.00055) -> None:
    """Create a beveled machined steel part from a 2D (X, Z) contour extruded symmetrically along Y."""
    v_back = [bm.verts.new((x, half_y, z)) for x, z in pts_xz]
    v_front = [bm.verts.new((x, -half_y, z)) for x, z in pts_xz]
    n = len(pts_xz)
    bm.faces.new(v_back); bm.faces.new(list(reversed(v_front)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_front[i], v_front[j], v_back[j], v_back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        f.material_index, f.smooth = mi, True


def _revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 40) -> None:
    step = 2.0 * math.pi / segs
    rings = [
        [bm.verts.new((x, 0.0, 0.0))] if r <= 1e-6
        else [bm.verts.new((x, r * math.cos(k * step), r * math.sin(k * step))) for k in range(segs)]
        for x, r, _ in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            f.material_index, f.smooth = mi, sm


def _add_helix_x(bm: Any, x0: float, x1: float, r_coil: float, r_wire: float, turns: float = 8.5, steps: int = 96, segs: int = 10, mi: int = 0) -> None:
    """Build a genuine smooth 3D helical spring centered along local +X."""
    rings = []
    for i in range(steps + 1):
        u, th = i / float(steps), 2.0 * math.pi * turns * (i / float(steps))
        center = Vector((x0 + (x1 - x0) * u, r_coil * math.cos(th), r_coil * math.sin(th)))
        tang = Vector(((x1 - x0), -2.0 * math.pi * turns * r_coil * math.sin(th), 2.0 * math.pi * turns * r_coil * math.cos(th))).normalized()
        bn = tang.cross(Vector((0.0, math.cos(th), math.sin(th)))).normalized()
        rad = bn.cross(tang).normalized()
        rings.append([bm.verts.new(center + (rad * math.cos(2.0 * math.pi * j / segs) + bn * math.sin(2.0 * math.pi * j / segs)) * r_wire) for j in range(segs)])
    for i in range(steps):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])); f.material_index, f.smooth = mi, True
    bm.faces.new(list(reversed(rings[0]))).material_index = mi
    bm.faces.new(rings[-1]).material_index = mi


def _sweep_guard_curve(bm: Any, pts_xz: list[tuple[float, float]], half_y: float, half_t: float, mi: int = 0) -> None:
    """Sweep a chamfered 8-vertex tactical trigger guard cross-section along an (X, Z) spline."""
    ch = min(half_y, half_t) * 0.34
    sec = ((-half_y + ch, -half_t), (half_y - ch, -half_t), (half_y, -half_t + ch), (half_y, half_t - ch),
           (half_y - ch, half_t), (-half_y + ch, half_t), (-half_y, half_t - ch), (-half_y, -half_t + ch))
    rings, n = [], len(pts_xz)
    for i, (px, pz) in enumerate(pts_xz):
        p0, p1 = pts_xz[max(0, i - 1)], pts_xz[min(n - 1, i + 1)]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        tl = max(1e-6, math.hypot(tx, tz))
        nx, nz = -tz / tl, tx / tl
        rings.append([bm.verts.new((px + nx * ot, oy, pz + nz * ot)) for oy, ot in sec])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(len(sec)):
            kn = (k + 1) % len(sec)
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])); f.material_index, f.smooth = mi, True
    bm.faces.new(list(reversed(rings[0]))).material_index = mi
    bm.faces.new(rings[-1]).material_index = mi


def _build_fcg_housing_and_guard(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Machined lower-receiver cutaway FCG pocket, dark brand rail, stainless cross-pins & SPAS-12 trigger guard."""
    bm_h = bmesh.new()
    for c, s, mi, bv in (
        ((-0.130,  0.0145, -0.0185), (0.100, 0.013, 0.066), 1, 0.0004),  # Dark interior FCG backplate
        ((-0.205,  0.0060, -0.0120), (0.056, 0.018, 0.048), 1, 0.0004),  # Left ejection-port dark inner liner
        ((-0.130,  0.0075,  0.0132), (0.098, 0.025, 0.0048), 0, 0.0005), # Recessed top cutaway lip
        ((-0.177,  0.0065, -0.0185), (0.005, 0.028, 0.066), 0, 0.0005),  # Recessed rear bulkhead
        ((-0.161,  0.0065, -0.0498), (0.034, 0.028, 0.0046), 0, 0.0005), # Rear bottom deck
        ((-0.098,  0.0065, -0.0498), (0.036, 0.028, 0.0046), 0, 0.0005), # Front bottom deck
        ((-0.130,  0.0135, -0.0498), (0.032, 0.015, 0.0046), 1, 0.0004), # Trigger slot rear bridge
        ((-0.0825, 0.0085, -0.0295), (0.005, 0.022, 0.043), 0, 0.0004),  # Front breech face
        ((-0.1060, 0.0095,  0.0064), (0.048, 0.011, 0.0036), 1, 0.0003), # Darkened firing-pin upper cradle
        ((-0.1060, 0.0095, -0.0064), (0.048, 0.011, 0.0036), 1, 0.0003), # Darkened firing-pin lower cradle
        ((-0.0555, -0.0246, -0.0178), (0.048, 0.0024, 0.0086), 1, 0.0005), # Matte-dark brand nameplate bar
    ):
        _add_box(bm_h, c, s, mi=mi, bevel=bv)
    housing = _finish("SG_FCG_Housing", bm_h, (_mat(mats, "receiver_steel"), _mat(mats, "fcg_cavity_dark"), _mat(mats, "hammer_steel")), col, parent=parent)

    bm_p = bmesh.new()
    for (px, _, pz), rad in ((C.HAMMER_PIVOT, 0.0026), (C.SEAR_PIVOT, 0.0020), (C.TRIGGER_PIVOT, 0.0022)):
        res = bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=28, radius1=rad, radius2=rad, depth=0.020,
                                    matrix=Matrix.Translation((px, 0.0005, pz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        for v in res["verts"]:
            for f in v.link_faces:
                f.smooth = True
    pins = _finish("SG_FCG_Cross_Pins", bm_p, _mat(mats, "chrome_firing_pin"), col, parent=parent)

    ctrl = [(-0.087, -0.049), (-0.090, -0.068), (-0.096, -0.086), (-0.106, -0.0925),
            (-0.128, -0.0940), (-0.150, -0.0925), (-0.161, -0.086), (-0.168, -0.068), (-0.172, -0.049)]
    pts: list[tuple[float, float]] = []
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = ctrl[max(0, i - 1)], ctrl[i], ctrl[min(len(ctrl) - 1, i + 1)], ctrl[min(len(ctrl) - 1, i + 2)]
        for s in range(5):
            t = s / 5.0; t2, t3 = t * t, t * t * t
            pts.append((
                0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
            ))
    pts.append(ctrl[-1])
    bm_g = bmesh.new(); _sweep_guard_curve(bm_g, pts, half_y=0.0050, half_t=0.0017, mi=0)
    for rad, depth, mi in ((0.0024, 0.0114, 1), (0.0016, 0.0128, 2)):
        res = bmesh.ops.create_cone(bm_g, cap_ends=True, cap_tris=False, segments=24, radius1=rad, radius2=rad, depth=depth,
                                    matrix=Matrix.Translation((-0.093, 0.0, -0.058)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index, f.smooth = mi, True
    guard = _finish("SG_Trigger_Guard", bm_g, (_mat(mats, "blued_steel_dark"), _mat(mats, "safety_red"), _mat(mats, "chrome_firing_pin")), col, parent=parent)
    return {"fcg_housing": housing, "fcg_pins": pins, "trigger_guard": guard}


def _build_trigger_sear_hammer(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build grooved SPAS-12 trigger + trigger-bar, polished gold-brass sear & brushed steel internal hammer."""
    bm_t = bmesh.new()
    trig_pts = [
        (-0.0055, 0.0020), (-0.0035, 0.0068), (0.0040, 0.0095), (0.0155, 0.0112),
        (0.0165, 0.0072), (0.0070, 0.0045), (0.0048, -0.0030), (0.0028, -0.0120),
        (0.0016, -0.0220), (0.0034, -0.0315), (0.0072, -0.0385), (0.0042, -0.0410),
        (-0.0018, -0.0345), (-0.0046, -0.0240), (-0.0044, -0.0130), (-0.0055, -0.0040),
    ]
    _extrude_xz_profile(bm_t, trig_pts, half_y=0.0039, mi=0, bevel=0.00065)
    for k in range(6):
        u = k / 5.0
        _add_box(bm_t, (0.0033 - 0.0013 * math.sin(math.pi * u) + 0.0030 * u * u, 0.0, -0.0125 - 0.0215 * u),
                 (0.0012, 0.0072, 0.0010), mi=0, bevel=0.00018)
    trigger = _finish("SG_Trigger", bm_t, _mat(mats, "trigger_highlight_steel"), col, parent=parent, loc=C.TRIGGER_PIVOT)

    bm_s = bmesh.new()
    sear_pts = [
        (-0.0168, 0.0036), (-0.0042, 0.0046), (0.0040, 0.0042), (0.0162, 0.0026),
        (0.0168, -0.0018), (0.0050, -0.0040), (-0.0012, -0.0085), (-0.0088, -0.0082),
        (-0.0098, -0.0022), (-0.0168, -0.0018),
    ]
    _extrude_xz_profile(bm_s, sear_pts, half_y=0.0035, mi=0, bevel=0.00045)
    sear = _finish("SG_Gold_Sear", bm_s, _mat(mats, "sear_gold_brass"), col, parent=parent, loc=C.SEAR_PIVOT)

    bm_ss = bmesh.new()
    _add_helix_x(bm_ss, 0.0, 0.012, r_coil=0.0022, r_wire=0.00042, turns=5.5, steps=54, segs=8, mi=0)
    bmesh.ops.rotate(bm_ss, verts=bm_ss.verts, matrix=Matrix.Rotation(-math.pi * 0.5, 3, "Y"))
    _finish("SG_Sear_Spring", bm_ss, _mat(mats, "brass_head"), col, parent=parent, loc=(-0.098, 0.0, -0.047))

    bm_hm = bmesh.new()
    hammer_pts = [
        (-0.0074, -0.0048), (-0.0076, 0.0048), (-0.0054, 0.0175), (-0.0058, 0.0325),
        (-0.0032, 0.0392), (0.0078, 0.0392), (0.0084, 0.0278), (0.0038, 0.0245),
        (0.0048, 0.0075), (0.0086, 0.0022), (0.0092, -0.0052), (0.0040, -0.0078), (-0.0035, -0.0076),
    ]
    _extrude_xz_profile(bm_hm, hammer_pts, half_y=0.0044, mi=0, bevel=0.0006)
    hammer = _finish("SG_Internal_Hammer", bm_hm, _mat(mats, "hammer_steel"), col, parent=parent, loc=C.HAMMER_PIVOT)

    bm_ms = bmesh.new()
    _add_helix_x(bm_ms, 0.0, 0.030, r_coil=0.0036, r_wire=0.00068, turns=8.0, steps=84, segs=10, mi=0)
    _revolve_x(bm_ms, ((0.0, 0.0, 1), (0.0, 0.0016, 1), (0.029, 0.0016, 1), (0.029, 0.0, 1)), segs=18)
    mainspring = _finish("SG_Hammer_Mainspring", bm_ms, (_mat(mats, "hammer_steel"), _mat(mats, "receiver_steel")),
                         col, parent=parent, loc=(-0.172, 0.0, -0.036))
    return {"trigger": trigger, "sear": sear, "hammer": hammer, "hammer_mainspring": mainspring}


def _build_chrome_firing_pin(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Gleaming mirror-chrome firing pin + 9-turn helical return spring aligned along bore (Y=0, Z=0)."""
    bm_fp = bmesh.new()
    _revolve_x(bm_fp, (
        (-0.0255, 0.0, 0), (-0.0255, 0.0045, 0), (-0.0218, 0.0045, 0), (-0.0208, 0.0024, 0),
        (-0.0120, 0.0024, 0), (-0.0114, 0.0038, 0), (-0.0094, 0.0038, 0), (-0.0086, 0.0018, 0),
        (-0.0014, 0.0016, 0), (-0.0004, 0.0010, 0), (0.0, 0.0, 0),
    ), segs=40)
    pin = _finish("SG_Firing_Pin", bm_fp, _mat(mats, "chrome_firing_pin"), col, parent=parent)
    bm_sp = bmesh.new()
    _add_helix_x(bm_sp, -0.028, 0.0, r_coil=0.0031, r_wire=0.00048, turns=9.0, steps=96, segs=10, mi=0)
    pin_spring = _finish("SG_Firing_Pin_Spring", bm_sp, _mat(mats, "hammer_steel"), col, parent=parent, loc=(-0.0835, 0.0, 0.0))
    return {"firing_pin": pin, "firing_pin_spring": pin_spring}


def _build_fcg_fill_light(col: Any) -> Any:
    """Subtle Beat-1 cavity fill illuminating cutaway trigger/sear/hammer/pin without washing out dark steel."""
    ld = bpy.data.lights.new("Light_FCG_Cutaway_Fill", type="AREA")
    ld.color, ld.shape, ld.size = (1.0, 0.94, 0.84), "DISK", 0.22
    if hasattr(ld, "spread"):
        ld.spread = math.radians(46.0)
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = 0.24
    lo = bpy.data.objects.new("Light_FCG_Cutaway_Fill", ld)
    lo.location = Vector((-0.128, -0.340, -0.055))
    lo.rotation_euler = (Vector((-0.128, 0.0, -0.026)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(lo, "visible_camera"):
        lo.visible_camera = False
    col.objects.link(lo)
    for f, pwr in ((1, 0.42), (185, 0.42), (242, 0.0), (C.TOTAL_FRAMES, 0.0)):
        ld.energy = pwr; ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    return lo


def _key_shader_pulse(mat: Any, node_name: str, keys: tuple[tuple[int, float], ...]) -> None:
    if mat is None or not mat.use_nodes:
        return
    node = mat.node_tree.nodes.get(node_name)
    if node is None:
        return
    for f, val in keys:
        node.outputs[0].default_value = float(val); node.outputs[0].keyframe_insert("default_value", frame=int(f))


def _animate_fcg(parts: dict[str, Any], mats: dict[str, Any]) -> None:
    """Choreograph trigger pull -> gold sear snap -> hammer swing -> chrome pin strike & gold highlight pulses."""
    tf = C.TOTAL_FRAMES
    kfs = SA.collect_adaptive_keyframes(tf, base_step=12, dense_windows=((16, 195),))
    trig, sear, ham = parts["trigger"], parts["sear"], parts["hammer"]
    ms, pin, psp = parts["hammer_mainspring"], parts["firing_pin"], parts["firing_pin_spring"]
    for f in kfs:
        ff = float(f)
        trig.rotation_euler = (0.0, math.radians(C.trigger_angle_deg(ff)), 0.0); trig.keyframe_insert("rotation_euler", frame=f)
        sear.rotation_euler = (0.0, math.radians(C.sear_angle_deg(ff)), 0.0); sear.keyframe_insert("rotation_euler", frame=f)
        ha = C.hammer_angle_deg(ff)
        ham.rotation_euler = (0.0, math.radians(ha), 0.0); ham.keyframe_insert("rotation_euler", frame=f)
        ms.scale = (0.68 + 0.56 * C.clamp((ha + 56.0) / 94.0, 0.0, 1.0), 1.0, 1.0); ms.keyframe_insert("scale", frame=f)
        px = C.shot_pin_x(ff)
        pin.location = (px, 0.0, 0.0); pin.keyframe_insert("location", frame=f)
        psp.scale = (max(0.0055, (-0.0835) - (px - 0.0094)) / 0.028, 1.0, 1.0); psp.keyframe_insert("scale", frame=f)
    for obj, dp in ((trig, ("rotation_euler",)), (sear, ("rotation_euler",)), (ham, ("rotation_euler",)),
                    (ms, ("scale",)), (pin, ("location",)), (psp, ("scale",))):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=dp)
    _key_shader_pulse(mats.get("trigger_highlight_steel"), "Trigger_Glow",
                      ((1, 0.0), (16, 0.0), (42, 1.85), (95, 2.15), (118, 2.35), (132, 0.0), (tf, 0.0)))
    _key_shader_pulse(mats.get("sear_gold_brass"), "Sear_Glow",
                      ((1, 0.0), (112, 0.0), (122, 1.65), (138, 0.0), (tf, 0.0)))
    _key_shader_pulse(mats.get("powder_bed"), "Powder_Ignite_Glow",
                      ((1, 0.0), (153, 0.0), (156, 15.0), (168, 24.0), (195, 30.0), (225, 22.0), (246, 0.0), (tf, 0.0)))


def build_trigger_and_fcg(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Assemble and animate the complete Beat-1 cutaway SPAS-12 trigger, guard, sear, hammer & chrome firing pin."""
    parts = {
        **_build_fcg_housing_and_guard(col, mats, parent),
        **_build_trigger_sear_hammer(col, mats, parent),
        **_build_chrome_firing_pin(col, mats, parent),
        "fcg_fill_light": _build_fcg_fill_light(col),
    }
    _animate_fcg(parts, mats)
    return parts
