"""hero_crossbow_trigger.py — CNC Receiver, Pebbled Grip & Authentic Interlocking Trigger Box (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import hero_crossbow_cnc as CNC
import studio_animation as SA

INTACT_WINDOWS = ((1, 445), (676, 890), (1084, C.TOTAL_FRAMES))
CUTAWAY_WINDOWS = ((446, 675), (891, 1083))

# Exact mechanical pivot axles (local to Crossbow_Hero_Root at Z=1.380)
P_LATCH = Vector((-0.0790, 0.0, -0.0155))
P_SEAR = Vector((-0.1040, 0.0, -0.0355))
P_TRIG = Vector((-0.1260, 0.0, -0.0585))


def _make_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any, loc: Vector | None = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.parent = parent
    if loc is not None:
        obj.location = loc.copy()
    col.objects.link(obj)
    return obj


def _extrude_xz_profile(
    pts_xz: list[tuple[float, float]], half_y: float, bevel_w: float = 0.00055,
    highlight_pred: Any = None,
) -> Any:
    """Extrude a clean closed 2D `(x, z)` mechanical cam/lever profile along `[-half_y, +half_y]` with CNC bevels."""
    bm = bmesh.new()
    v_f = [bm.verts.new((x, -half_y, z)) for x, z in pts_xz]
    v_b = [bm.verts.new((x, +half_y, z)) for x, z in pts_xz]
    n = len(pts_xz)
    bm.faces.new(tuple(v_f))
    bm.faces.new(tuple(reversed(v_b)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_f[i], v_f[j], v_b[j], v_b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES", clamp_overlap=True)
    if highlight_pred is not None:
        for f in bm.faces:
            if highlight_pred(f.calc_center_median()):
                f.material_index = 1
    return bm


def _add_axle_boss(bm: Any, half_y: float, r_outer: float, mat_idx: int = 0) -> None:
    """Add a crisp flat-faced CNC pivot bushing collar on both faces of an internal lever."""
    rot_x = Matrix.Rotation(math.radians(90.0), 4, "X")
    res = bmesh.ops.create_cone(
        bm, cap_ends=True, segments=28, radius1=r_outer, radius2=r_outer,
        depth=half_y * 2.0 + 0.0012, matrix=rot_x,
    )
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def _build_latch_claw(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Hardened 4140 stainless steel string-latch claw with deep U-notch behind bowstring & bottom sear ledge."""
    pts = [
        (-0.0115,  0.0020), (-0.0105,  0.0145), (-0.0060,  0.0230),
        ( 0.0075,  0.0242), ( 0.0168,  0.0205), ( 0.0162,  0.0180),
        ( 0.0095,  0.0190), ( 0.0068,  0.0176), ( 0.0066,  0.0132),
        ( 0.0110,  0.0122), ( 0.0172,  0.0116), ( 0.0178,  0.0078),
        ( 0.0142, -0.0035), ( 0.0075, -0.0110), ( 0.0015, -0.0124),
        (-0.0018, -0.0124), (-0.0022, -0.0098), (-0.0088, -0.0085),
    ]
    bm = _extrude_xz_profile(
        pts, half_y=0.0070, bevel_w=0.00045,
        highlight_pred=lambda c: (c.x > 0.0060 and 0.0118 < c.z < 0.0200) or (c.z < -0.0108 and -0.0032 < c.x < 0.0032),
    )
    _add_axle_boss(bm, 0.0070, 0.0054, mat_idx=0)
    return _make_mesh(col, "Crossbow_Latch_Claw", bm, [mats["hardened_steel_sear"], mats["contact_amber_highlight"]], parent, loc=P_LATCH, smooth=False)


def _build_sear_lever(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Interlocking machined tool-steel sear lever with underside spring pad, front latch nose & rear trigger cam pad."""
    pts = [
        (-0.0315, -0.0052), (-0.0315,  0.0004), (-0.0080,  0.0042),
        ( 0.0085,  0.0052), ( 0.0192,  0.0066), ( 0.0226,  0.0068),
        ( 0.0268,  0.0052), ( 0.0262,  0.0006), ( 0.0185, -0.0016),
        ( 0.0130, -0.0024), ( 0.0065, -0.0046), (-0.0070, -0.0048), (-0.0205, -0.0056),
    ]
    bm = _extrude_xz_profile(
        pts, half_y=0.0062, bevel_w=0.00042,
        highlight_pred=lambda c: (c.x > 0.0185 and c.z > 0.0035) or (c.x < -0.020 and c.z < -0.0035),
    )
    _add_axle_boss(bm, 0.0062, 0.0052, mat_idx=0)
    return _make_mesh(col, "Crossbow_Sear_Lever", bm, [mats["cnc_cutaway_bevel"], mats["contact_amber_highlight"]], parent, loc=P_SEAR, smooth=False)


def _build_trigger_blade(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Dark CNC tactical trigger blade with rear spring-seat shoulder & upper cam lobe contacting sear tail."""
    pts = [
        (-0.0072,  0.0030), (-0.0108,  0.0138), (-0.0078,  0.0166),
        (-0.0022,  0.0162), ( 0.0048,  0.0072), ( 0.0056, -0.0045),
        ( 0.0050, -0.0145), ( 0.0074, -0.0255), ( 0.0124, -0.0365),
        ( 0.0108, -0.0398), ( 0.0052, -0.0362), (-0.0002, -0.0245),
        (-0.0034, -0.0125), (-0.0058, -0.0065), (-0.0058, -0.0018),
    ]
    bm = _extrude_xz_profile(
        pts, half_y=0.0048, bevel_w=0.00042,
        highlight_pred=lambda c: c.z > 0.0138 and c.x < -0.001,
    )
    _add_axle_boss(bm, 0.0048, 0.0046, mat_idx=0)
    return _make_mesh(col, "Crossbow_Trigger_Blade", bm, [mats["anodized_gunmetal"], mats["contact_amber_highlight"]], parent, loc=P_TRIG, smooth=False)


def _build_cnc_receiver_and_grip(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build sleek dark parkerized CNC billet receiver (VDI-30 polymer side panels, milled Picatinny slots) & AR grip."""
    bm_r = bmesh.new()
    # Sleek tapered CNC billet housing (NO grey brick, NO bright silver pasted plate!)
    for pos, dim, rot_y, mi in (
        ((-0.074, 0.0, -0.024), (0.196, 0.038, 0.072), 0.0, 0),    # slim parkerized billet core
        ((-0.074, 0.0,  0.016), (0.188, 0.022, 0.014), 0.0, 0),    # beveled upper rail bridge
        (( 0.016, 0.0, -0.036), (0.036, 0.036, 0.048), 14.0, 0),   # chamfered front nose taper into rail
        ((-0.166, 0.0, -0.026), (0.024, 0.040, 0.070), 0.0, 0),    # rear recoil lug collar
        ((-0.074, -0.0188, -0.024), (0.144, 0.0014, 0.042), 0.0, 0),  # flush parkerized cutaway cover plate L (1:1 gunmetal!)
        ((-0.074,  0.0188, -0.024), (0.144, 0.0014, 0.042), 0.0, 0),  # flush parkerized cutaway cover plate R (1:1 gunmetal!)
        ((-0.074, 0.0,  0.0245), (0.190, 0.0205, 0.0045), 0.0, 0), # continuous MIL-STD-1913 Picatinny dovetail base
    ):
        res = bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Rotation(math.radians(rot_y), 4, "Y") @ Matrix.Diagonal((*dim, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    # Crisp CNC-milled Picatinny cross-ribs with clean recoil slots (NOT LEGO pegs!)
    for k in range(15):
        rx = -0.160 + k * 0.0124
        res = bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((rx, 0.0, 0.0282)) @ Matrix.Diagonal((0.0068, 0.0212, 0.0034, 1.0)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 0
    bmesh.ops.bevel(bm_r, geom=list(bm_r.edges), offset=0.0009, segments=2, affect="EDGES", clamp_overlap=True)
    # Recessed flush parkerized Torx cover screws (exact 1:1 dark parkerized gunmetal receiver material!)
    rot_x = Matrix.Rotation(math.radians(90.0), 4, "X")
    for sy in (-1.0, 1.0):
        for sx, sz in ((-0.140, -0.008), (-0.074, -0.008), (-0.008, -0.008), (-0.140, -0.040), (-0.074, -0.040), (-0.008, -0.040)):
            res = bmesh.ops.create_cone(bm_r, cap_ends=True, segments=16, radius1=0.0022, radius2=0.0022, depth=0.0008, matrix=Matrix.Translation((sx, sy * 0.0196, sz)) @ rot_x)
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = 0
    receiver = _make_mesh(col, "Crossbow_CNC_Receiver", bm_r, [mats["anodized_gunmetal"], mats["tactical_polymer"], mats["dark_anodized_bolt"]], parent, smooth=False)
    SA.keyframe_visibility(receiver, INTACT_WINDOWS, total_frames=C.TOTAL_FRAMES)

    # Oversized beveled tactical trigger guard
    bm_g = bmesh.new()
    guard_pts = [
        Vector((-0.162, 0.0, -0.064)), Vector((-0.162, 0.0, -0.106)),
        Vector((-0.150, 0.0, -0.115)), Vector((-0.095, 0.0, -0.115)),
        Vector((-0.082, 0.0, -0.104)), Vector((-0.080, 0.0, -0.064)),
    ]
    for i in range(len(guard_pts) - 1):
        p0, p1 = guard_pts[i], guard_pts[i + 1]
        mid, d = 0.5 * (p0 + p1), p1 - p0
        bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation(mid) @ Matrix.Rotation(math.atan2(-d.z, d.x), 4, "Y") @ Matrix.Diagonal((d.length + 0.006, 0.011, 0.0065, 1.0)))
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    guard = _make_mesh(col, "Crossbow_CNC_TriggerGuard", bm_g, [mats["anodized_gunmetal"]], parent, smooth=True)

    # Ergonomic dark VDI-30 pebbled polymer pistol grip
    bm_p = bmesh.new()
    n_st, n_seg = 18, 24
    rings: list[list[Any]] = []
    for i in range(n_st + 1):
        u = i / float(n_st)
        cz = C.lerp(-0.064, -0.184, u)
        cx = -0.178 - 0.044 * u - 0.007 * math.sin(math.pi * u)
        rx = C.lerp(0.025, 0.021, u) + 0.003 * math.sin(math.pi * u * 1.4)
        ry = C.lerp(0.0165, 0.0155, u) + 0.0022 * math.sin(math.pi * u)
        row = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / float(n_seg)
            swell = 0.0024 * math.sin(u * 3.0 * math.pi) if math.cos(a) > 0.35 else 0.0
            row.append(bm_p.verts.new((cx + (rx + swell) * math.cos(a), ry * math.sin(a), cz)))
        rings.append(row)
    for i in range(n_st):
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_p.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))
    bm_p.faces.new(tuple(reversed(rings[0]))); bm_p.faces.new(tuple(rings[-1]))
    pistol_grip = _make_mesh(col, "Crossbow_Polymer_PistolGrip", bm_p, [mats["tactical_polymer"]], parent, smooth=True)

    # Forward angled polymer foregrip positioned lower under rail (`Z=-0.078`) for lowered left support hand
    bm_f = bmesh.new()
    bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((0.205, 0.0, -0.078)) @ Matrix.Diagonal((0.156, 0.032, 0.028, 1.0)))
    bmesh.ops.bevel(bm_f, geom=list(bm_f.edges), offset=0.0035, segments=2, affect="EDGES", clamp_overlap=True)
    foregrip = _make_mesh(col, "Crossbow_Polymer_Foregrip", bm_f, [mats["tactical_polymer"]], parent, smooth=True)
    return {"receiver": receiver, "guard": guard, "pistol_grip": pistol_grip, "foregrip": foregrip}


def _add_linear_spring(bm: Any, p0: Vector, p1: Vector, rad: float = 0.0032, wire_r: float = 0.00062, turns: float = 6.5, mat_idx: int = 0) -> None:
    """Append a real 3D helical compression wire spring with flat ground end-coils between `p0` and `p1`."""
    axis = p1 - p0
    length = axis.length
    if length < 1e-5:
        return
    z_dir = axis.normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(z_dir.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    x_dir = z_dir.cross(ref).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    steps, segs = int(turns * 12), 8
    rings: list[list[Any]] = []
    for i in range(steps + 1):
        u = i / float(steps)
        th = u * turns * 2.0 * math.pi
        r_vec = x_dir * math.cos(th) + y_dir * math.sin(th)
        ctr = p0 + z_dir * (u * length) + r_vec * rad
        row = [bm.verts.new(ctr + r_vec * (wire_r * math.cos(2 * math.pi * k / segs)) + z_dir * (wire_r * math.sin(2 * math.pi * k / segs))) for k in range(segs)]
        rings.append(row)
    for i in range(steps):
        for k in range(segs):
            k2 = (k + 1) % segs
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]))
            f.material_index = mat_idx


def _build_anchored_spring(
    col: Any, name: str, mats: dict[str, Any], parent: Any,
    anchor: Vector, end_offset: Vector, rad: float, wire_r: float, turns: float,
) -> Any:
    """Build compression coil spring with machined base pocket cup, inner steel guide pin & top plunger cap."""
    bm = bmesh.new()
    axis = end_offset.normalized()
    rot_q = axis.to_track_quat("Z", "Y").to_matrix().to_4x4()
    length = end_offset.length
    # Machined pocket base collar seated cleanly against housing wall/floor (mat 1 = steel)
    res_b = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=rad + 0.0014, radius2=rad + 0.0010, depth=0.0022, matrix=Matrix.Translation(axis * 0.0012) @ rot_q)
    # Central steel guide pin running 62% up inside coil (prevents buckling, visually grounds spring!)
    res_g = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=rad * 0.44, radius2=rad * 0.40, depth=length * 0.62, matrix=Matrix.Translation(axis * (length * 0.32)) @ rot_q)
    # Machined top contact plunger cap seated flush against sear/trigger lever
    res_t = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=rad + 0.0008, radius2=rad + 0.0004, depth=0.0018, matrix=Matrix.Translation(axis * (length - 0.0010)) @ rot_q)
    for res in (res_b, res_g, res_t):
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1
    _add_linear_spring(bm, axis * 0.0022, axis * (length - 0.0018), rad=rad, wire_r=wire_r, turns=turns, mat_idx=0)
    return _make_mesh(col, name, bm, [mats["spring_steel"], mats["cnc_cutaway_bevel"]], parent, loc=anchor, smooth=False)


def build_trigger_assembly(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """Build CNC receiver, grip, cutaway housing, milled pocket liner, interlocking internals, stainless pins & anchored springs."""
    ext = _build_cnc_receiver_and_grip(col, mats, hero_root)

    # Stepped CNC cutaway housing pocket (visible ONLY during Beat 2A & 3A cutaway windows)
    bm = bmesh.new()
    for pos, dim in (
        ((-0.0725,  0.0220, -0.0410), (0.195, 0.007, 0.0560)), ((-0.0725,  0.0220,  0.0135), (0.195, 0.007, 0.0065)),
        ((-0.1285,  0.0220,  0.0005), (0.083, 0.007, 0.0240)), ((-0.0725, -0.01875, 0.01665), (0.195, 0.0065, 0.0043)),
        ((-0.0725,  0.02050, 0.01665), (0.195, 0.0100, 0.0043)), ((-0.1550, -0.00175, -0.0660), (0.014, 0.0405, 0.0080)),
        ((-0.0420, -0.00175, -0.0660), (0.114, 0.0405, 0.0080)), ((-0.1650, -0.00175, -0.02725), (0.010, 0.0405, 0.0855)),
        (( 0.0200, -0.00175, -0.04650), (0.010, 0.0405, 0.0470)),
    ):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*dim, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        f.material_index = 1 if (f.normal.y < -0.70 and f.calc_center_median().y < -0.013) else 0
    cut_box = _make_mesh(col, "Crossbow_Trigger_CutawayHousing", bm, [mats["anodized_gunmetal"], mats["cnc_cutaway_bevel"]], hero_root, smooth=False)

    # Full recessed CNC-milled pocket backplate + stepped internal ribs & pivot bearing bosses (strictly Y>=0.0150, 0 BVH overlap!)
    bm_o, rot_xo = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "X")
    for pos, dim in (
        ((-0.0725, 0.0168, -0.0365), (0.1720, 0.0014, 0.0475)), ((-0.0725, 0.0168, 0.0121), (0.1720, 0.0014, 0.0028)),
        ((-0.1245, 0.0168, -0.0010), (0.0680, 0.0014, 0.0240)), ((-0.1578, 0.0002, -0.0235), (0.0014, 0.0308, 0.0730)),
        (( 0.0128, 0.0002, -0.0420), (0.0014, 0.0308, 0.0365)), ((-0.0425, 0.0002, -0.0600), (0.1090, 0.0308, 0.0014)),
        # Subtle CNC milled step ribs & recessed pocket frame along backplate (Y=0.0156 -> 0.0012m relief!)
        ((-0.0480, 0.0156, -0.0365), (0.0038, 0.0012, 0.0440)), ((-0.1380, 0.0156, -0.0180), (0.0038, 0.0012, 0.0480)),
        ((-0.0725, 0.0156, -0.0565), (0.1560, 0.0012, 0.0032)), ((-0.0200, 0.0156, -0.0165), (0.0540, 0.0012, 0.0032)),
    ):
        bmesh.ops.create_cube(bm_o, size=1.0, matrix=Matrix.Translation(pos) @ Matrix.Diagonal((*dim, 1.0)))
    for p_ax, r_b in ((P_LATCH, 0.0105), (P_SEAR, 0.0092), (P_TRIG, 0.0082)):
        bmesh.ops.create_cone(bm_o, cap_ends=True, segments=24, radius1=r_b, radius2=r_b, depth=0.0014, matrix=Matrix.Translation((p_ax.x, 0.0156, p_ax.z)) @ rot_xo)
    obs_liner = _make_mesh(col, "Crossbow_Trigger_ObsidianLiner", bm_o, [mats["obsidian_liner"]], hero_root, smooth=False)

    # Flat-faced machined stainless pivot pins + dark retaining E-clip circlips (ZERO glossy black spheres!)
    bm_a, rot_x = bmesh.new(), Matrix.Rotation(math.radians(90.0), 4, "X")
    for p_ax, hy, r_pin in ((P_LATCH, 0.0078, 0.0033), (P_SEAR, 0.0070, 0.0030), (P_TRIG, 0.0056, 0.0028)):
        for cy, dep, r, mi in (
            (-hy - 0.0018, 0.0020, r_pin, 0),            # brushed stainless front pin head
            ( hy + 0.0034, 0.0052, r_pin, 0),            # rear axle shank
            (-hy - 0.0022, 0.0006, r_pin * 1.48, 1),     # dark parkerized retaining circlip / E-clip ring
            (-hy - 0.0030, 0.0005, r_pin * 0.52, 1),     # recessed hex/Torx center bore
        ):
            res = bmesh.ops.create_cone(bm_a, cap_ends=True, segments=24, radius1=r, radius2=r, depth=dep, matrix=Matrix.Translation((p_ax.x, cy, p_ax.z)) @ rot_x)
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = mi
    axles = _make_mesh(col, "Crossbow_Trigger_AxlePins", bm_a, [mats["brushed_aluminum_rail"], mats["anodized_gunmetal"]], hero_root, smooth=False)

    # Coaxial torsion springs seated cleanly around front of pivot collars
    bm_sp = bmesh.new()
    CNC.add_coil_spring(bm_sp, P_LATCH.x, -0.0098, P_LATCH.z, rad=0.0062, wire_r=0.00068, turns=2.5, span_y=0.0014)
    CNC.add_coil_spring(bm_sp, P_SEAR.x, -0.0090, P_SEAR.z, rad=0.0058, wire_r=0.00068, turns=2.5, span_y=0.0014)
    CNC.add_coil_spring(bm_sp, P_TRIG.x, -0.0076, P_TRIG.z, rad=0.0048, wire_r=0.00064, turns=2.0, span_y=0.0012)
    springs = _make_mesh(col, "Crossbow_Trigger_Springs", bm_sp, [mats["spring_steel"]], hero_root, smooth=True)

    # Physically anchored sear & trigger linear compression springs with machined pockets & steel guide pins (ZERO floating!)
    # Sear underside at X=-0.088 is Z=-0.0378; floor liner top is Z=-0.0593 -> anchor Z=-0.0588, length=0.0204 (0.4mm clean BVH gap!)
    sear_spring = _build_anchored_spring(col, "Crossbow_Sear_ReturnSpring", mats, hero_root, Vector((-0.0880, 0.0, -0.0588)), Vector((0.0, 0.0, 0.0204)), rad=0.0032, wire_r=0.00062, turns=6.0)
    # Rear wall liner face is X=-0.1571; trigger rear shoulder at Z=-0.0628 is X=-0.1318 -> anchor X=-0.1566, length=0.0243
    trig_spring = _build_anchored_spring(col, "Crossbow_Trigger_ReturnSpring", mats, hero_root, Vector((-0.1566, 0.0, -0.0628)), Vector((0.0243, 0.0, 0.0)), rad=0.0029, wire_r=0.00058, turns=6.5)

    nut = _build_latch_claw(col, mats, hero_root)
    sear = _build_sear_lever(col, mats, hero_root)
    blade = _build_trigger_blade(col, mats, hero_root)
    for obj in (cut_box, obs_liner, axles, springs, sear_spring, trig_spring):
        SA.keyframe_visibility(obj, CUTAWAY_WINDOWS, total_frames=C.TOTAL_FRAMES)
    trg_map = {"trigger_rolling_nut": nut, "trigger_sear_lever": sear, "trigger_blade_tactical": blade}
    return {
        "cut_box": cut_box, "obs_liner": obs_liner, "axles": axles, "springs": springs,
        "sear_spring": sear_spring, "trig_spring": trig_spring, "trg_map": trg_map, **ext,
    }
