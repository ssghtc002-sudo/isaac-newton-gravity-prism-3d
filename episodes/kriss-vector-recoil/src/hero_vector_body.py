"""hero_vector_body.py — Sculpted Non-Boxy KRISS Vector Gen-2 Receiver, Ergonomic Grip, Stock & Cutaway Bezel (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import vector_contract as C


def _mat(mats: dict[str, Any], key: str, fallback: str = "vector_black_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def add_prism_y(
    bm: Any, pts_xz: tuple[tuple[float, float], ...], y0: float, y1: float,
    mi: int = 0, bev: float = 0.0016, segs: int = 2,
) -> None:
    vf = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    vb = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    for f in (bm.faces.new(vf), bm.faces.new(list(reversed(vb)))):
        f.material_index = mi
    for i in range(len(vf)):
        j = (i + 1) % len(vf)
        bm.faces.new((vf[i], vf[j], vb[j], vb[i])).material_index = mi
    if bev > 0.0:
        vset = set(vf) | set(vb)
        bmesh.ops.bevel(
            bm, geom=[e for e in bm.edges if e.verts[0] in vset and e.verts[1] in vset],
            offset=bev, segments=segs, affect="EDGES", clamp_overlap=True,
        )


def add_blocks(
    bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...],
    bev: float = 0.0010, segs: int = 2, xform: Matrix | None = None,
) -> None:
    bverts: set[Any] = set()
    xf = xform if xform is not None else Matrix.Identity(4)
    for loc, dims, mi in specs:
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=xf @ Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
        for v in res["verts"]:
            bverts.add(v)
            for f in v.link_faces:
                f.material_index = mi
    if bev > 0.0:
        bmesh.ops.bevel(
            bm, geom=[e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts],
            offset=bev, segments=segs, affect="EDGES", clamp_overlap=True,
        )


def loft_rings(bm: Any, rings_pts: list[list[tuple[float, float, float]]], mi: int = 0, smooth: bool = True, cap: bool = True) -> None:
    """Loft a smooth watertight sculpted form across arbitrary closed 3D cross-section rings."""
    rings = [[bm.verts.new(p) for p in rp] for rp in rings_pts]
    n_s = len(rings[0])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_s):
            kn = (k + 1) % n_s
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index, f.smooth = mi, smooth
    if cap and len(rings) >= 2:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f1 = bm.faces.new(rings[-1])
        f0.material_index, f1.material_index = mi, mi


def revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 40, xform: Matrix | None = None, arc: tuple[float, float] | None = None) -> None:
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    a0, a1 = (0.0, 2.0 * math.pi) if arc is None else arc
    closed = arc is None
    angs = [a0 + (a1 - a0) * (k / float(segs)) for k in range(segs if closed else segs + 1)]
    rings = [
        [bm.verts.new(pt((x, 0.0, 0.0)))] if (r <= 1e-6 and closed) else [
            bm.verts.new(pt((x, r * math.cos(th), r * math.sin(th)))) for th in angs
        ] for x, r, _ in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs if closed else k + 1
            f = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            f.material_index, f.smooth = mi, sm
    if not closed and len(rings) >= 3:
        for end_k, flip in ((0, True), (segs, False)):
            loop_v = [r[end_k] for r in rings[:-1]]
            bm.faces.new(list(reversed(loop_v)) if flip else loop_v).material_index = prof[0][2]


def add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, segs: int = 28, mi: int = 0) -> None:
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-6:
        return
    q = Vector((1.0, 0.0, 0.0)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    ch = min(0.0005, 0.25 * r)
    revolve_x(bm, ((0.0, 0.0, mi), (0.0, r - ch, mi), (ch, r, mi), (d.length - ch, r, mi), (d.length, r - ch, mi), (d.length, 0.0, mi)), segs=segs, xform=Matrix.Translation(v0) @ q)


def _add_chamfered_upper_receiver(bm: Any) -> None:
    """Sculpted octagonal-chamfered KRISS Vector Gen-2 upper receiver (mi: 0=FDE, 1=BlkPoly, 2=Steel, 4=Ti)."""
    # Multi-station chamfered cross-section along X: tapered nose + angled shoulder chamfers + rear tang
    stations = (
        (-0.148, 0.025, 0.056, 0.0155, 0.0195),
        (-0.140, 0.023, 0.0595, 0.0150, 0.0222),
        (-0.085, 0.022, 0.0600, 0.0152, 0.0225),
        ( 0.045, 0.022, 0.0600, 0.0152, 0.0225),
        ( 0.098, 0.022, 0.0580, 0.0148, 0.0218),
        ( 0.114, 0.020, 0.0490, 0.0135, 0.0195),
        ( 0.118, 0.022, 0.0400, 0.0110, 0.0160),
    )
    rings: list[list[tuple[float, float, float]]] = []
    for x, zb, zt, wt, wm in stations:
        ch = 0.0065
        rings.append([
            (x, -wt, zt), (x, wt, zt), (x, wm, zt - ch), (x, wm, zb + 0.004),
            (x, wm - 0.004, zb), (x, -wm + 0.004, zb), (x, -wm, zb + 0.004), (x, -wm, zt - ch),
        ])
    loft_rings(bm, rings, mi=0, smooth=False, cap=True)

    # Dark polymer upper rail bed, stepped side relief channels & nose cap for crisp Gen-2 two-tone breaks
    add_prism_y(bm, ((-0.142, 0.056), (0.104, 0.056), (0.114, 0.048), (0.102, 0.0615), (-0.142, 0.0615)), -0.0145, 0.0145, 1, 0.0014)
    add_blocks(bm, (
        ((-0.020, -0.0223, 0.044), (0.126, 0.0018, 0.0135), 1),  # Dark recessed brand nameplate bezel
        ((-0.016, -0.0222, 0.030), (0.175, 0.0016, 0.0042), 1),  # Molded lower upper-receiver shadow flute
        (( 0.072, -0.0225, 0.042), (0.048, 0.0024, 0.0065), 2),  # Folding charging handle rail slot
        (( 0.088, -0.0265, 0.042), (0.014, 0.0065, 0.0085), 2),  # Folding steel charging handle arm
        ((-0.008, -0.0218, 0.016), (0.036, 0.0032, 0.0110), 2),  # Ejection port recessed bezel
        ((-0.028, -0.0242, 0.017), (0.008, 0.0048, 0.0115), 1),  # Angled brass deflector wedge
        ((-0.084, -0.0238, 0.015), (0.018, 0.0035, 0.0065), 2),  # Bolt-release paddle
        ((-0.114, -0.0242, 0.030), (0.020, 0.0042, 0.0062), 2),  # Ambidextrous safety wing lever
    ), bev=0.0008)
    add_cyl(bm, (0.094, -0.027, 0.042), (0.094, -0.036, 0.042), 0.0046, segs=24, mi=2)  # Charging knob
    # Molded upper receiver takedown pin bosses & concentric detent pins
    for px, pz in ((-0.130, 0.040), (-0.094, 0.035), (0.044, 0.035), (-0.092, -0.142), (0.004, -0.145), (0.042, -0.028)):
        add_cyl(bm, (px, -0.0234, pz), (px, 0.0234, pz), 0.0044, segs=24, mi=1)
        add_cyl(bm, (px, -0.0244, pz), (px, 0.0244, pz), 0.0026, segs=24, mi=4)


def _add_lower_housing_and_bezel(bm: Any) -> None:
    """Contoured Gen-2 Super-V lower housing, front magwell serrations & CNC titanium cutaway bezel."""
    # Rear/+Y structural lower shell & machined dark interior cavity backplate
    add_prism_y(bm, ((-0.104, 0.024), (0.058, 0.024), (0.040, -0.140), (0.008, -0.159), (-0.092, -0.159), (-0.104, -0.142)), 0.013, 0.022, 0, 0.0024)
    add_prism_y(bm, ((-0.096, 0.022), (0.048, 0.022), (0.032, -0.138), (0.004, -0.153), (-0.088, -0.153), (-0.096, -0.138)), 0.010, 0.014, 1, 0.0006)
    # Recessed CNC internal stiffening ribs on backplate so cavity has real armory machinery depth
    for rz in (-0.042, -0.078, -0.114):
        add_blocks(bm, (((-0.040, 0.011, rz), (0.095, 0.003, 0.005), 2),), bev=0.0004)
    # Contoured front nose block over barrel/magwell + underbarrel tactical Picatinny rail & side cooling recess
    add_prism_y(bm, ((0.046, 0.024), (0.116, 0.024), (0.116, -0.028), (0.096, -0.044), (0.054, -0.044), (0.044, -0.034)), -0.0215, 0.0215, 0, 0.0026)
    add_blocks(bm, (
        ((0.082, 0.0, -0.0465), (0.056, 0.020, 0.0065), 1),        # Underbarrel Picatinny rail base
        ((0.084, -0.0218, -0.006), (0.044, 0.0022, 0.013), 1),     # Sculpted dark polymer nose side relief panel
        ((0.084, -0.0226, -0.006), (0.032, 0.0020, 0.0045), 2),    # Recessed steel slot rib
    ), bev=0.0008)
    for k in range(5):
        add_blocks(bm, (((0.060 + k * 0.0105, 0.0, -0.0505), (0.0052, 0.021, 0.0032), 2),), bev=0.0004, segs=1)
    # Rear spine, bottom dust cap & canted front magwell housing with flared funnel
    add_prism_y(bm, ((-0.104, 0.024), (-0.094, 0.024), (-0.094, -0.154), (-0.104, -0.142)), -0.0215, 0.016, 0, 0.0018)
    add_prism_y(bm, ((-0.096, -0.155), (0.008, -0.155), (0.005, -0.163), (-0.091, -0.163)), -0.021, 0.016, 1, 0.0016)
    add_prism_y(bm, ((0.038, -0.018), (0.058, -0.018), (0.037, -0.146), (0.018, -0.146)), -0.0215, 0.016, 0, 0.0020)
    # Flared beveled magwell funnel collar + 7 horizontal front grip serrations + paddle mag release
    mag_xf = Matrix.Translation((0.035, 0.0, -0.125)) @ Matrix.Rotation(math.radians(-C.MAG_CANT_DEG), 4, "Y")
    add_blocks(bm, (((0.0, 0.0, -0.022), (0.040, 0.038, 0.016), 1),), bev=0.0022, xform=mag_xf)
    for i in range(7):
        u = i / 6.0
        add_blocks(bm, (((0.056 - 0.017 * u, 0.0, -0.042 - 0.084 * u), (0.006, 0.034, 0.0052), 1),), bev=0.0008)
    add_blocks(bm, (((0.044, -0.0225, -0.058), (0.012, 0.0045, 0.024), 2),), bev=0.0010)

    # CNC Grade-5 Titanium cutaway bezel frame + 8 socket-head Torx screws around sapphire window
    add_blocks(bm, (
        ((-0.023, -0.0214, 0.023), (0.156, 0.0042, 0.0058), 4),
        ((-0.044, -0.0214, -0.156), (0.106, 0.0042, 0.0058), 4),
        ((-0.098, -0.0214, -0.066), (0.0062, 0.0042, 0.178), 4),
    ), bev=0.0008)
    add_prism_y(bm, ((0.044, 0.022), (0.050, 0.022), (0.031, -0.144), (0.025, -0.144)), -0.0234, -0.0194, 4, 0.0008)
    for sx, sz in ((-0.096, 0.016), (-0.038, 0.023), (0.022, 0.023), (-0.096, -0.066), (-0.096, -0.146), (-0.044, -0.156), (0.002, -0.152), (0.036, -0.072)):
        add_cyl(bm, (sx, -0.0242, sz), (sx, -0.0202, sz), 0.0022, segs=18, mi=2)


def _add_sculpted_pistol_grip_and_trigger(bm: Any) -> None:
    """Ergonomic lofted Gen-2 pistol grip (14 smooth rings, finger swells, beavertail, stippled rubber & trigger guard)."""
    # Swept curved beavertail tang seamlessly blending upper receiver into grip spine
    add_prism_y(bm, ((-0.156, 0.025), (-0.106, 0.025), (-0.114, -0.008), (-0.148, 0.004)), -0.0155, 0.0155, 0, 0.0032, segs=3)

    # 14 anatomical elliptical cross-sections along ergonomic 23-deg grip spine with 3 sculpted finger swells!
    spine_pts: list[tuple[float, float, float, float]] = []
    for i in range(14):
        u = i / 13.0
        cx = -0.123 - 0.038 * u - 0.005 * math.sin(math.pi * u)
        cz = 0.006 - 0.104 * u
        swell = 0.0024 * math.sin(3.0 * math.pi * max(0.0, (u - 0.14) / 0.78)) if 0.14 <= u <= 0.92 else 0.0
        palm = 0.0032 * math.sin(math.pi * u)
        rx = 0.0168 + 0.0025 * u + swell + palm * 0.55
        ry = 0.0138 + 0.0022 * math.sin(math.pi * u)
        spine_pts.append((cx, cz, rx, ry))

    n_seg = 16
    grip_rings: list[list[tuple[float, float, float]]] = []
    rubber_rings: list[list[tuple[float, float, float]]] = []
    tilt = math.radians(22.0)
    ct, st = math.cos(tilt), math.sin(tilt)
    for idx, (cx, cz, rx, ry) in enumerate(spine_pts):
        ring: list[tuple[float, float, float]] = []
        rring: list[tuple[float, float, float]] = []
        for k in range(n_seg):
            th = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(th), math.sin(th)
            ex = math.copysign(abs(ca) ** 0.82, ca) * rx
            ey = math.copysign(abs(sa) ** 0.82, sa) * ry
            ring.append((cx + ex * ct, ey, cz + ex * st))
            if 2 <= idx <= 11:
                rring.append((cx + (ex * 0.92) * ct, ey * 1.045, cz + (ex * 0.92) * st))
        grip_rings.append(ring)
        if rring:
            rubber_rings.append(rring)
    loft_rings(bm, grip_rings, mi=0, smooth=True, cap=True)
    loft_rings(bm, rubber_rings, mi=3, smooth=True, cap=True)  # Vulcanized rubber grip overmold sleeve!
    # Flared beveled dark-polymer grip floorplate cap translated FIRST, then rotated locally flush with grip base!
    cap_xf = Matrix.Translation((-0.161, 0.0, -0.098)) @ Matrix.Rotation(math.radians(-22.0), 4, "Y")
    add_blocks(bm, (((0.0, 0.0, 0.0), (0.040, 0.029, 0.009), 1),), bev=0.0020, xform=cap_xf)

    # Contoured swept oval trigger guard (10-station lofted tube from grip front to lower housing)
    tg_path = (
        (-0.124, -0.022), (-0.118, -0.026), (-0.108, -0.0275), (-0.097, -0.027),
        (-0.088, -0.022), (-0.084, -0.011), (-0.086, 0.002), (-0.092, 0.012),
    )
    tg_rings: list[list[tuple[float, float, float]]] = []
    for i, (tx, tz) in enumerate(tg_path):
        dx = (tg_path[min(len(tg_path) - 1, i + 1)][0] - tg_path[max(0, i - 1)][0])
        dz = (tg_path[min(len(tg_path) - 1, i + 1)][1] - tg_path[max(0, i - 1)][1])
        ln = max(1e-6, math.hypot(dx, dz))
        nx, nz = -dz / ln, dx / ln
        tg_rings.append([
            (tx + nx * 0.0030 * math.cos(2 * math.pi * k / 10), 0.0072 * math.sin(2 * math.pi * k / 10), tz + nz * 0.0030 * math.cos(2 * math.pi * k / 10))
            for k in range(10)
        ])
    loft_rings(bm, tg_rings, mi=1, smooth=True, cap=True)

    # Curved crescent steel trigger + inner safety blade
    tr_path = ((-0.104, 0.010), (-0.103, 0.001), (-0.106, -0.009), (-0.110, -0.018))
    tr_rings = [
        [(tx + 0.0022 * math.cos(2 * math.pi * k / 8), 0.0034 * math.sin(2 * math.pi * k / 8), tz) for k in range(8)]
        for tx, tz in tr_path
    ]
    loft_rings(bm, tr_rings, mi=2, smooth=True, cap=True)


def _add_folding_skeleton_stock(bm: Any) -> None:
    """Crisp beveled folding skeletonized stock with CNC aluminum hinge knuckle & contoured rubber buttpad."""
    # Machined folding hinge knuckle + vertical steel hinge pin + QD sling socket
    add_prism_y(bm, ((-0.160, 0.020), (-0.144, 0.020), (-0.144, 0.056), (-0.160, 0.056)), -0.0165, 0.0165, 2, 0.0022)
    add_cyl(bm, (-0.154, -0.016, 0.018), (-0.154, -0.016, 0.058), 0.0044, segs=24, mi=4)
    add_cyl(bm, (-0.152, -0.018, 0.038), (-0.152, 0.018, 0.038), 0.0045, segs=20, mi=2)

    # Tapered chamfered I-beam upper strut (two-tone black spine + FDE cheek plates) + angled lower strut
    add_prism_y(bm, ((-0.326, 0.035), (-0.156, 0.039), (-0.156, 0.055), (-0.326, 0.052)), -0.0125, 0.0125, 1, 0.0024, segs=3)
    add_prism_y(bm, ((-0.312, 0.039), (-0.168, 0.042), (-0.168, 0.051), (-0.312, 0.048)), -0.0140, 0.0140, 0, 0.0014)
    add_prism_y(bm, ((-0.326, -0.016), (-0.156, 0.020), (-0.156, 0.030), (-0.326, -0.002)), -0.0105, 0.0105, 1, 0.0020)
    add_prism_y(bm, ((-0.246, 0.004), (-0.232, 0.007), (-0.232, 0.042), (-0.246, 0.041)), -0.0095, 0.0095, 1, 0.0016)
    # Contoured vulcanized rubber buttpad with 6 horizontal traction ribs
    add_prism_y(bm, ((-0.342, -0.024), (-0.322, -0.022), (-0.322, 0.054), (-0.342, 0.054)), -0.0145, 0.0145, 3, 0.0032, segs=3)
    for k in range(6):
        add_blocks(bm, (((-0.343, 0.0, -0.014 + k * 0.0115), (0.003, 0.024, 0.0045), 3),), bev=0.0006)


def _build_brand_engraving(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Vector_Brand_Engraving_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0064, 0.0005, 0.00008, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.06
    if font is not None:
        curve.font = font
    obj = bpy.data.objects.new("Engraving_GoyalSMo_SuperV", curve)
    obj.location, obj.rotation_euler, obj.parent = C.BRAND_POS, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), parent
    obj.data.materials.append(_mat(mats, "brand_white"))
    col.objects.link(obj)
    return obj


def build_receiver_stock_grip(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Assemble sculpted KRISS Vector Gen-2 receiver, ergonomic grip, folding stock, sapphire window & selector."""
    bm = bmesh.new()
    _add_chamfered_upper_receiver(bm)
    _add_lower_housing_and_bezel(bm)
    _add_sculpted_pistol_grip_and_trigger(bm)
    _add_folding_skeleton_stock(bm)
    body = finish_bmesh(
        "Vector_Receiver_Body", bm,
        (_mat(mats, "vector_fde_polymer"), _mat(mats, "vector_polymer_black"), _mat(mats, "vector_black_steel"),
         _mat(mats, "vector_rubber_grip"), _mat(mats, "vector_titanium")),
        col, parent=parent,
    )

    # Flush-mounted beveled sapphire cutaway inspection window (animated via CutawayOpen shader Value)
    bm_s = bmesh.new()
    add_prism_y(bm_s, ((-0.094, 0.020), (0.045, 0.020), (0.040, -0.036), (0.024, -0.140), (0.004, -0.153), (-0.090, -0.153), (-0.094, -0.140)), -0.0226, -0.0196, 0, 0.0012)
    sapphire = finish_bmesh("Vector_Sapphire_Side_Cover", bm_s, _mat(mats, "sapphire_side_cover"), col, parent=parent, cast_shadow=False)

    # Animated Fire-Mode Selector Lever (snaps to FULL AUTO at f=738 synced to audio click!)
    bm_sel = bmesh.new()
    add_cyl(bm_sel, (0.0, -0.004, 0.0), (0.0, 0.003, 0.0), 0.0052, segs=20, mi=0)
    add_blocks(bm_sel, (((0.007, -0.002, 0.0), (0.014, 0.0038, 0.0045), 0), ((0.012, -0.0042, 0.0), (0.003, 0.0012, 0.0025), 1)), bev=0.0005)
    selector = finish_bmesh("Vector_Fire_Selector", bm_sel, (_mat(mats, "vector_black_steel"), _mat(mats, "selector_red")), col, parent=parent)
    selector.location = (-0.118, -0.0235, 0.044)

    engraving = _build_brand_engraving(col, mats, parent)
    return {"body": body, "sapphire_cover": sapphire, "selector": selector, "engraving": engraving}
