"""v37_gun_details.py — Real 3D CNC Slide Cuts, Spiral-Fluted Gold TiN Barrel, Chamber Hood, Crest, Sights & Hardware (<= 300 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]


def _finish_obj(
    name: str, bm: Any, mats: list[Any], col: Any, parent: Any, vis_fn: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = True,
) -> bpy.types.Object:
    """Blender 5.3 safe mesh finish: remove old, append materials BEFORE `bm.to_mesh()`, link & keyframe vis."""
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.location, obj.visible_shadow = parent, Vector(loc), shadow
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"):
        obj.cycles.use_motion_blur = False
    col.objects.link(obj)
    vis_fn(obj)
    return obj


def _add_prism_y(
    bm: Any, pts_xz: list[tuple[float, float]], y0: float, y1: float,
    inset: float, mat_idx: int = 0, smooth: bool = False,
) -> None:
    """Extrude a 2D XZ polygon from y0 to y1 with an inward chamfered cap on the y1 outer face."""
    cx = sum(p[0] for p in pts_xz) / float(len(pts_xz))
    cz = sum(p[1] for p in pts_xz) / float(len(pts_xz))
    vb = [bm.verts.new((px, y0, pz)) for px, pz in pts_xz]
    vt = []
    for px, pz in pts_xz:
        dx, dz = px - cx, pz - cz
        d = max(1e-6, math.hypot(dx, dz))
        sc = max(0.15, (d - inset) / d)
        vt.append(bm.verts.new((cx + dx * sc, y1, cz + dz * sc)))
    n = len(pts_xz)
    a, b = (vb, vt) if y1 > y0 else (vt, vb)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((a[i], a[j], b[j], b[i]))
        f.material_index, f.smooth = mat_idx, smooth
    for cap in (vt if y1 > y0 else list(reversed(vt)), list(reversed(vb)) if y1 > y0 else vb):
        fc = bm.faces.new(cap)
        fc.material_index, fc.smooth = mat_idx, smooth


def _add_box_bevel(
    bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    mat_idx: int = 0, bevel: float = 0.00035, segs: int = 2,
) -> None:
    """Add a cleanly beveled watertight rectangular block inside `bm` (post-bevel safe)."""
    sx, sy, sz = max(1e-5, x1 - x0), max(1e-5, y1 - y0), max(1e-5, z1 - z0)
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    edges = list({e for v in ret["verts"] for e in v.link_edges})
    bv = min(bevel, 0.30 * min(sx, sy, sz))
    if bv > 1e-6:
        bmesh.ops.bevel(bm, geom=edges, offset=bv, offset_type="OFFSET", segments=segs, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        c = f.calc_center_median()
        if (x0 - 1e-4) <= c.x <= (x1 + 1e-4) and (y0 - 1e-4) <= c.y <= (y1 + 1e-4) and (z0 - 1e-4) <= c.z <= (z1 + 1e-4):
            f.material_index, f.smooth = mat_idx, True


def _add_pin_y(bm: Any, cx: float, cz: float, y0: float, y1: float, rad: float, mat_idx: int = 0, segs: int = 24) -> None:
    """Add a smooth beveled flush steel pin along Y."""
    mat = Matrix.Translation((cx, 0.5 * (y0 + y1), cz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X")
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=abs(y1 - y0), matrix=mat)
    cap_e = list({e for v in ret["verts"] for e in v.link_edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-5})
    if cap_e:
        bmesh.ops.bevel(bm, geom=cap_e, offset=min(0.00025, 0.20 * rad), segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        c = f.calc_center_median()
        if math.hypot(c.x - cx, c.z - cz) <= rad + 2e-4 and (min(y0, y1) - 2e-4) <= c.y <= (max(y0, y1) + 2e-4):
            f.material_index, f.smooth = mat_idx, True


def _build_slide_serrations(col: Any, slide: Any, mats: dict[str, Any], vis_fn: Any) -> bpy.types.Object:
    """Rear & Forward angled 3D CNC slide serrations (deep yb=0.01035, wide dark grooves & sharp chamfer contrast)."""
    bm = bmesh.new()
    z_bot, z_top, tilt_x = 0.0384, 0.0550, 0.0036
    for side in (-1.0, 1.0):
        yw, yr, yb = side * 0.00926, side * 0.00938, side * 0.01035
        for x_start, count, pitch in ((-0.0872, 6, 0.0044), (0.0402, 6, 0.0048)):
            rib_w = pitch * 0.48
            x_end = x_start + (count - 1) * pitch + rib_w
            bg = [(x_start - 0.0014, z_bot), (x_end + 0.0014, z_bot), (x_end + tilt_x + 0.0014, z_top), (x_start + tilt_x - 0.0014, z_top)]
            _add_prism_y(bm, bg, yw, yr, inset=0.00025, mat_idx=1)
            for i in range(count):
                xa, xb = x_start + i * pitch, x_start + i * pitch + rib_w
                rib = [(xa, z_bot + 0.0003), (xb, z_bot + 0.0003), (xb + tilt_x, z_top - 0.0003), (xa + tilt_x, z_top - 0.0003)]
                _add_prism_y(bm, rib, yr, yb, inset=0.00056, mat_idx=0)
    for nx in (0.022, 0.030, 0.038, 0.046, 0.054):
        _add_box_bevel(bm, nx, nx + 0.0042, -0.0080, 0.0080, 0.0569, 0.05765, mat_idx=1, bevel=0.00022, segs=1)
    return _finish_obj("Hero_V37_SlideSerrations", bm, [mats["slide"], mats["recess"]], col, slide, vis_fn)


def _build_port_window_and_spiral_barrel(col: Any, slide: Any, barrel: Any, mats: dict[str, Any], vis_fn: Any) -> list[bpy.types.Object]:
    """Machined beveled lightning-cut side port window + barrel-parented 3D spiral-fluted Gold TiN barrel + muzzle."""
    bm_w = bmesh.new()
    x0, x1, z0, z1, sl, tr = 0.0092, 0.0358, 0.0444, 0.0540, 0.0022, 0.00145
    for side in (-1.0, 1.0):
        yw, yr, yo = side * 0.00926, side * 0.00938, side * 0.01036
        inner = [(x0 + tr, z0 + tr), (x1 - tr, z0 + tr), (x1 - tr + sl, z1 - tr), (x0 + tr + sl, z1 - tr)]
        _add_prism_y(bm_w, inner, yw, yr, inset=0.00015, mat_idx=1)
        bars = (
            [(x0, z0), (x1, z0), (x1 + sl * 0.16, z0 + tr), (x0 + sl * 0.16, z0 + tr)],
            [(x0 + sl * 0.84, z1 - tr), (x1 + sl * 0.84, z1 - tr), (x1 + sl, z1), (x0 + sl, z1)],
            [(x0, z0), (x0 + tr, z0), (x0 + tr + sl, z1), (x0 + sl, z1)],
            [(x1 - tr, z0), (x1, z0), (x1 + sl, z1), (x1 - tr + sl, z1)],
        )
        for bar in bars:
            _add_prism_y(bm_w, bar, yw, yo, inset=0.00044, mat_idx=0)
    win_obj = _finish_obj("Hero_V37_SlidePortWindow", bm_w, [mats["slide"], mats["recess"]], col, slide, vis_fn)

    # Real 3D sculpted helical spiral-fluted Gold TiN barrel (parented to `barrel`, shader-clipped to slide window)
    bm_s, nu, nv = bmesh.new(), 72, 32
    bx, by, bz = (float(barrel.location.x), float(barrel.location.y), float(barrel.location.z)) if barrel is not None else (0.0, 0.0, 0.0)
    xa, xb, zc, r_cyl, y_ctr = 0.0005, 0.0375, 0.0492, 0.00440, -0.00575
    n_flutes, twist = 5.0, 2.0 * math.pi / 0.0090
    rings, fvals = [], []
    for iu in range(nu + 1):
        x = xa + (xb - xa) * (iu / float(nu))
        rv, rf = [], []
        for iv in range(nv + 1):
            ang = math.pi + (-0.45 * math.pi + 0.90 * math.pi * (iv / float(nv)))
            ft = 0.5 * (1.0 + math.tanh(3.2 * (math.cos(n_flutes * (ang - math.pi) + twist * (x - xa)) - 0.02)))
            rad = r_cyl - 0.00105 * (1.0 - ft)
            z_off = zc + r_cyl * math.sin(ang)
            y_off = min(-0.00942, y_ctr + rad * math.cos(ang))
            rv.append(bm_s.verts.new((x - bx, y_off - by, z_off - bz)))
            rf.append(ft)
        rings.append(rv)
        fvals.append(rf)
    for iu in range(nu):
        for iv in range(nv):
            f = bm_s.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][iv + 1], rings[iu][iv + 1]))
            f.smooth = True
            f.material_index = 0 if 0.25 * (fvals[iu][iv] + fvals[iu + 1][iv] + fvals[iu + 1][iv + 1] + fvals[iu][iv + 1]) >= 0.44 else 1
    sp_mats = [mats.get("spiral_gold", mats["gold_tin"]), mats.get("spiral_flute", mats["gold_flute"])]
    spiral_obj = _finish_obj("Hero_V37_SpiralFlutedBarrel", bm_s, sp_mats, col, barrel or slide, vis_fn, shadow=False)

    # Protruding Gold TiN crowned target muzzle sleeve (parented to barrel)
    bm_m, segs = bmesh.new(), 48
    prof = ((0.0935, 0.00645, 0), (0.1008, 0.00645, 0), (0.1016, 0.00585, 0), (0.1017, 0.00495, 0), (0.1006, 0.00442, 1), (0.0920, 0.00442, 1))
    m_rings = [[bm_m.verts.new((xp, rp * math.cos(2.0 * math.pi * s / segs), rp * math.sin(2.0 * math.pi * s / segs))) for s in range(segs)] for xp, rp, _ in prof]
    for i in range(len(m_rings) - 1):
        mi = prof[i][2]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm_m.faces.new((m_rings[i][s], m_rings[i][sn], m_rings[i + 1][sn], m_rings[i + 1][s]))
            f.smooth, f.material_index = True, mi
    muzzle_obj = _finish_obj("Hero_V37_GoldBarrelMuzzle", bm_m, [mats["gold_tin"], mats["recess"]], col, barrel or slide, vis_fn)
    return [win_obj, spiral_obj, muzzle_obj]


def _build_gold_chamber_hood(col: Any, barrel: Any, gun_root: Any, mats: dict[str, Any], vis_fn: Any) -> bpy.types.Object:
    """Machined Gold TiN Chamber Hood sitting 100% flush inside the top ejection port (zero bump above slide roof)."""
    bm = bmesh.new()
    ox, oz = (0.0, 0.0) if barrel is not None else (-0.020, 0.048)
    _add_box_bevel(bm, ox - 0.0072, ox + 0.0252, -0.00965, 0.00950, oz + 0.0016, oz + 0.00855, mat_idx=1, bevel=0.00035, segs=2)
    _add_box_bevel(bm, ox - 0.0064, ox + 0.0244, -0.00975, 0.00955, oz + 0.0024, oz + 0.00875, mat_idx=0, bevel=0.00065, segs=3)
    return _finish_obj("Hero_V37_GoldChamberHood", bm, [mats["gold_tin"], mats["recess"]], col, barrel or gun_root, vis_fn)


def _build_gold_shield_crest(col: Any, slide: Any, mats: dict[str, Any], vis_fn: Any) -> bpy.types.Object:
    """Warm brushed-gold miniature heraldic shield/crest emblem with 'G' monogram on -Y slide flank."""
    bm = bmesh.new()
    cx, cz = -0.0412, 0.0468
    yw, y_gold, y_field, y_mono = -0.00928, -0.00964, -0.00972, -0.00990
    outer = [
        (cx, cz + 0.0046), (cx + 0.0038, cz + 0.0038), (cx + 0.0037, cz - 0.0004), (cx + 0.0022, cz - 0.0030),
        (cx, cz - 0.0048), (cx - 0.0022, cz - 0.0030), (cx - 0.0037, cz - 0.0004), (cx - 0.0038, cz + 0.0038),
    ]
    _add_prism_y(bm, outer, yw, y_gold, inset=0.00022, mat_idx=0)
    inner = [(cx + 0.72 * (px - cx), cz + 0.72 * (pz - cz)) for px, pz in outer]
    _add_prism_y(bm, inner, y_gold + 0.00008, y_field, inset=0.00010, mat_idx=1)
    for x0, x1, z0, z1 in (
        (cx - 0.0017, cx + 0.0016, cz + 0.0014, cz + 0.0022), (cx - 0.0018, cx - 0.0010, cz - 0.0018, cz + 0.0020),
        (cx - 0.0017, cx + 0.0017, cz - 0.0020, cz - 0.0012), (cx + 0.0009, cx + 0.0017, cz - 0.0018, cz + 0.0002),
        (cx - 0.0002, cx + 0.0017, cz - 0.0003, cz + 0.0004),
    ):
        _add_prism_y(bm, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y_field + 0.00004, y_mono, inset=0.00008, mat_idx=0)
    for sx in (-1.0, 1.0):
        for k in range(5):
            t = -0.78 + 0.39 * k
            lx, lz = cx + sx * (0.0044 + 0.0012 * math.cos(t * 1.4)), cz + 0.0038 * math.sin(t * 1.4)
            leaf = [(lx - 0.00055, lz - 0.00045), (lx + 0.00055, lz - 0.00020), (lx + 0.00045, lz + 0.00055), (lx - 0.00045, lz + 0.00035)]
            _add_prism_y(bm, leaf, yw, y_gold - 0.00006, inset=0.00010, mat_idx=0)
    return _finish_obj("Hero_V37_GoldShieldCrest", bm, [mats["brand_gold"], mats["recess"]], col, slide, vis_fn, shadow=False)


def _build_suppressor_sights(col: Any, slide: Any, mats: dict[str, Any], vis_fn: Any) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Tall beveled Suppressor-Height Matte-Black Steel Sights (flat-shaded planar faces) + crisp tritium dots."""
    bm = bmesh.new()
    _add_box_bevel(bm, -0.0922, -0.0778, -0.0086, 0.0086, 0.0566, 0.0596, mat_idx=0, bevel=0.00050, segs=2)
    _add_box_bevel(bm, -0.0912, -0.0794, -0.0082, -0.0022, 0.0590, 0.0652, mat_idx=0, bevel=0.00055, segs=2)
    _add_box_bevel(bm, -0.0912, -0.0794, 0.0022, 0.0082, 0.0590, 0.0652, mat_idx=0, bevel=0.00055, segs=2)
    _add_box_bevel(bm, 0.0628, 0.0758, -0.0036, 0.0036, 0.0568, 0.0595, mat_idx=0, bevel=0.00040, segs=2)
    _add_box_bevel(bm, 0.0642, 0.0748, -0.0024, 0.0024, 0.0588, 0.0648, mat_idx=0, bevel=0.00048, segs=2)
    for f in bm.faces:
        f.smooth = False
    sights_obj = _finish_obj("Hero_V37_SuppressorSights", bm, [mats.get("sights_matte", mats["black_hw"])], col, slide, vis_fn)
    dot_specs = (
        ("Hero_V37_TritiumFrontDot", Vector((0.0646, -0.0014, 0.0622)), 0.00072, (0.85, 0.85, 1.0), mats["tritium_front"]),
        ("Hero_V37_TritiumRearDot_L", Vector((-0.0908, -0.0052, 0.0622)), 0.00075, (0.82, 1.0, 1.0), mats["tritium_rear"]),
        ("Hero_V37_TritiumRearDot_R", Vector((-0.0908, 0.0052, 0.0622)), 0.00075, (0.82, 1.0, 1.0), mats["tritium_rear"]),
    )
    dots: list[bpy.types.Object] = []
    for dname, dloc, rad, sc, dmat in dot_specs:
        bmd = bmesh.new()
        bmesh.ops.create_uvsphere(bmd, u_segments=24, v_segments=16, radius=rad)
        for v in bmd.verts:
            v.co = Vector((v.co.x * sc[0], v.co.y * sc[1], v.co.z * sc[2]))
        for f in bmd.faces:
            f.smooth = True
        dots.append(_finish_obj(dname, bmd, [dmat], col, slide, vis_fn, loc=tuple(dloc), shadow=False))
    return sights_obj, dots


def _build_frame_hardware(col: Any, frame: Any, gun_root: Any, mats: dict[str, Any], vis_fn: Any) -> bpy.types.Object:
    """Matte-black extended mag baseplate (+1.5mm Z seated flush), slide-stop, takedown bar, mag release & pins."""
    bm = bmesh.new()
    _add_box_bevel(bm, -0.0956, -0.0582, -0.0106, 0.0106, -0.0709, -0.0643, mat_idx=0, bevel=0.00110, segs=3)
    _add_box_bevel(bm, -0.0964, -0.0574, -0.0110, 0.0110, -0.0691, -0.0657, mat_idx=0, bevel=0.00055, segs=2)
    _add_box_bevel(bm, -0.0448, -0.0298, -0.0124, -0.0098, 0.0318, 0.0364, mat_idx=0, bevel=0.00050, segs=2)
    for rz in (0.0328, 0.0340, 0.0352):
        _add_box_bevel(bm, -0.0432, -0.0315, -0.0128, -0.0121, rz, rz + 0.00055, mat_idx=0, bevel=0.00012, segs=1)
    _add_box_bevel(bm, 0.0022, 0.0094, -0.0116, 0.0116, 0.0282, 0.0350, mat_idx=0, bevel=0.00045, segs=2)
    for rx in (0.0036, 0.0056, 0.0076):
        _add_box_bevel(bm, rx, rx + 0.0008, -0.0120, -0.0113, 0.0290, 0.0342, mat_idx=0, bevel=0.00012, segs=1)
    mag_pts = [(-0.0510, 0.0032), (-0.0481, 0.0111), (-0.0344, 0.0061), (-0.0373, -0.0018)]
    _add_prism_y(bm, mag_pts, -0.0094, -0.0125, inset=0.00038, mat_idx=0)
    for t in (0.20, 0.40, 0.60, 0.80):
        px, pz = -0.0496 + 0.0137 * t, 0.0072 - 0.0050 * t
        rib = [(px - 0.0004 - 0.0011, pz + 0.0001 - 0.0031), (px - 0.0004 + 0.0011, pz + 0.0001 + 0.0031),
               (px + 0.0004 + 0.0011, pz - 0.0001 + 0.0031), (px + 0.0004 - 0.0011, pz - 0.0001 - 0.0031)]
        _add_prism_y(bm, rib, -0.0124, -0.01285, inset=0.00012, mat_idx=0)
    _add_pin_y(bm, -0.0222, 0.0296, -0.0109, 0.0109, 0.00205, mat_idx=0, segs=24)
    _add_pin_y(bm, -0.0112, 0.0338, -0.0108, 0.0108, 0.00175, mat_idx=0, segs=24)
    _add_pin_y(bm, -0.0725, 0.0284, -0.0108, 0.0108, 0.00160, mat_idx=0, segs=24)
    return _finish_obj("Hero_V37_FrameHardware", bm, [mats["black_hw"]], col, frame or gun_root, vis_fn)


def _build_trigger_safety_blade(col: Any, trigger: Any, mats: dict[str, Any], vis_fn: Any) -> bpy.types.Object | None:
    """Razor-slim 3D Crimson-Red center trigger safety blade (y=+-0.00055, 85%+ matte-black shoe visible)."""
    if trigger is None:
        return None
    bm = bmesh.new()
    prof_xz = [
        (-0.0034, -0.0084), (-0.0010, -0.0088), (-0.0004, -0.0128),
        (0.0014, -0.0168), (0.0059, -0.0206), (0.0046, -0.0218),
        (0.0000, -0.0172), (-0.0022, -0.0128),
    ]
    _add_prism_y(bm, prof_xz, -0.00055, 0.00055, inset=0.00014, mat_idx=0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00010, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces:
        f.material_index, f.smooth = 0, True
    return _finish_obj("Hero_V37_TriggerSafetyBlade", bm, [mats["crimson_blade"]], col, trigger, vis_fn, shadow=False)


def build_v37_gun_details(col: Any, gun: dict[str, Any], mats: dict[str, Any], vis_fn: Any) -> dict[str, Any]:
    """Build all real 3D CNC slide cuts, spiral-fluted TiN barrel, hood, crest, sights, hardware & safety blade."""
    slide, frame, barrel, trigger = gun.get("slide"), gun.get("frame"), gun.get("barrel"), gun.get("trigger")
    gun_root = gun.get("gun_root") or frame or slide
    out: dict[str, Any] = {"sight_dots": []}
    if slide is not None:
        out["serrations"] = _build_slide_serrations(col, slide, mats, vis_fn)
        win_obj, spiral_obj, muzzle_obj = _build_port_window_and_spiral_barrel(col, slide, barrel, mats, vis_fn)
        out["port_window"], out["spiral_barrel"], out["barrel_muzzle"] = win_obj, spiral_obj, muzzle_obj
        out["shield_crest"] = _build_gold_shield_crest(col, slide, mats, vis_fn)
        sights_obj, dots = _build_suppressor_sights(col, slide, mats, vis_fn)
        out["suppressor_sights"], out["sight_dots"] = sights_obj, dots
    if barrel is not None or gun_root is not None:
        out["gold_chamber_hood"] = _build_gold_chamber_hood(col, barrel, gun_root, mats, vis_fn)
    if frame is not None or gun_root is not None:
        out["frame_hardware"] = _build_frame_hardware(col, frame, gun_root, mats, vis_fn)
    out["trigger_safety_blade"] = _build_trigger_safety_blade(col, trigger, mats, vis_fn)
    return out
