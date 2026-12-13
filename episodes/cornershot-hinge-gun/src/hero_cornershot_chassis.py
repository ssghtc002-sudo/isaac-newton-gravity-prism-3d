"""hero_cornershot_chassis.py — Sculpted Ergonomic Polymer Rifle Grip, Curved Stock, CNC Receiver & Recessed LCD Housing (<= 210 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cornershot_contract as C


def mat_or(mats: dict[str, Any], key: str, fallback: str = "hinge_cnc_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.022, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True, recalc: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def add_blocks(bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...], bev: float = 0.0014) -> None:
    bverts: set[Any] = set()
    for loc, dims, mi in specs:
        for v in bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))["verts"]:
            bverts.add(v)
            for f in v.link_faces:
                f.material_index = mi
    edges = [e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts]
    if edges and bev > 0.0:
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def add_revolve(bm: Any, prof: tuple[tuple[float, float], ...], axis: str, c0: float, c1: float, segs: int = 36, mi: int = 0, closed: bool = False) -> None:
    step = 2.0 * math.pi / segs
    pt = ((lambda a, r, k: (a, c0 + r * math.cos(k * step), c1 + r * math.sin(k * step))) if axis == "X"
          else (lambda a, r, k: (c0 + r * math.cos(k * step), a, c1 + r * math.sin(k * step))) if axis == "Y"
          else (lambda a, r, k: (c0 + r * math.cos(k * step), c1 + r * math.sin(k * step), a)))
    rings = [[bm.verts.new(pt(a, 0.0, 0))] if r <= 1e-6 else [bm.verts.new(pt(a, r, k)) for k in range(segs)] for a, r in prof]
    for i in range(len(rings) if closed else (len(rings) - 1)):
        j = (i + 1) % len(rings)
        r0, r1, sm = rings[i], rings[j], abs(prof[j][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[0], r1[kn], r1[k]) if len(r0) == 1 else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k])))
            f.material_index, f.smooth = mi, sm


def add_cyl(bm: Any, axis: str, a0: float, a1: float, c0: float, c1: float, r_in: float, r_out: float, segs: int = 36, mi: int = 0) -> None:
    ch = min(0.0008, 0.22 * (r_out - max(0.0, r_in)), 0.22 * abs(a1 - a0))
    if r_in <= 1e-6:
        add_revolve(bm, ((a0, 0.0), (a0, r_out - ch), (a0 + ch, r_out), (a1 - ch, r_out), (a1, r_out - ch), (a1, 0.0)), axis, c0, c1, segs, mi)
    else:
        add_revolve(bm, ((a0, r_in + ch), (a0 + ch, r_in), (a1 - ch, r_in), (a1, r_in + ch),
                         (a1, r_out - ch), (a1 - ch, r_out), (a0 + ch, r_out), (a0, r_out - ch)), axis, c0, c1, segs, mi, closed=True)


def add_cable_tube(bm: Any, pts: tuple[tuple[float, float, float], ...], rad: float, segs: int = 18, mi: int = 0) -> None:
    vecs, rings = [Vector(p) for p in pts], []
    for i, p in enumerate(vecs):
        t = ((vecs[1] - vecs[0]) if i == 0 else ((vecs[-1] - vecs[-2]) if i == len(vecs) - 1 else (vecs[i + 1] - vecs[i - 1]))).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        u = t.cross(up).normalized(); v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(2.0 * math.pi * k / segs) + v * math.sin(2.0 * math.pi * k / segs)) * rad) for k in range(segs)])
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])); f.material_index, f.smooth = mi, True
    bm.faces.new(list(reversed(rings[0]))).material_index = mi; bm.faces.new(rings[-1]).material_index = mi


def _add_ergonomic_grip(bm: Any, mi: int = 0) -> None:
    """Smoothly sculpted 18-station x 28-seg ergonomic polymer rifle pistol grip (ZERO stair-steps!)."""
    n_s, n_c = 18, 28
    rings: list[list[Any]] = []
    for i in range(n_s):
        t = i / float(n_s - 1)
        cx = -0.194 - 0.044 * t - 0.006 * math.sin(math.pi * t)
        cz = -0.022 - 0.128 * t
        palm = math.exp(-((t - 0.50) / 0.28) ** 2)
        tang = math.exp(-((t - 0.04) / 0.14) ** 2)
        base_lip = 1.0 if t > 0.93 else 0.0
        rx = 0.0215 + 0.0055 * tang + 0.0038 * palm + 0.0032 * base_lip
        ry = 0.0148 + 0.0022 * tang + 0.0024 * palm + 0.0018 * base_lip
        finger_bump = (0.0020 * math.sin(3.0 * math.pi * (t - 0.20) / 0.62)) if (0.20 <= t <= 0.82) else 0.0
        ring = []
        for k in range(n_c):
            th = 2.0 * math.pi * k / float(n_c)
            ct, st = math.cos(th), math.sin(th)
            sx = math.copysign(abs(ct) ** 0.82, ct)
            sy = math.copysign(abs(st) ** 0.84, st)
            dx = rx * sx + (finger_bump * max(0.0, ct) ** 2) - (0.005 * tang * max(0.0, -ct) ** 2)
            ring.append(bm.verts.new((cx + dx * 0.96, ry * sy, cz - dx * 0.26)))
        rings.append(ring)
    for i in range(n_s - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_c):
            kn = (k + 1) % n_c
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])); f.material_index, f.smooth = mi, True
    f_top = bm.faces.new(list(reversed(rings[0]))); f_top.material_index, f_top.smooth = mi, False
    f_bot = bm.faces.new(rings[-1]); f_bot.material_index, f_bot.smooth = mi, False


def _add_curved_trigger_guard(bm: Any, mi: int = 0) -> None:
    """Swept rectangular beveled curved trigger guard bow arching cleanly from grip to lower receiver."""
    pts = ((-0.194, -0.072), (-0.182, -0.078), (-0.166, -0.081), (-0.150, -0.080),
           (-0.136, -0.074), (-0.128, -0.062), (-0.124, -0.044))
    hw, ht, rings = 0.0072, 0.0034, []
    for i, (px, pz) in enumerate(pts):
        p_prev, p_next = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        tx, tz = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        ln = max(1e-6, math.hypot(tx, tz))
        nx, nz = -tz / ln, tx / ln
        rings.append([bm.verts.new((px + nx * ht, -hw, pz + nz * ht)), bm.verts.new((px + nx * ht, hw, pz + nz * ht)),
                      bm.verts.new((px - nx * ht, hw, pz - nz * ht)), bm.verts.new((px - nx * ht, -hw, pz - nz * ht))])
    for i in range(len(rings) - 1):
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])); f.material_index, f.smooth = mi, True
    bm.faces.new(list(reversed(rings[0]))).material_index = mi; bm.faces.new(rings[-1]).material_index = mi


def _add_curved_buttpad(bm: Any, mi: int = 0) -> None:
    """Contoured tactical folding buttstock rubberized recoil pad."""
    n_s, n_c, rings = 10, 20, []
    for i in range(n_s):
        t = i / float(n_s - 1)
        cz, cx = 0.022 - 0.114 * t, -0.432 + 0.007 * math.sin(math.pi * t)
        rx, ry = 0.011 + 0.002 * math.sin(math.pi * t), 0.0175 * (0.86 + 0.14 * math.sin(math.pi * t))
        rings.append([bm.verts.new((cx + rx * math.cos(2.0 * math.pi * k / n_c), ry * math.sin(2.0 * math.pi * k / n_c), cz)) for k in range(n_c)])
    for i in range(n_s - 1):
        for k in range(n_c):
            kn = (k + 1) % n_c
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])); f.material_index, f.smooth = mi, True
    bm.faces.new(list(reversed(rings[0]))).material_index = mi; bm.faces.new(rings[-1]).material_index = mi


def build_rear_chassis_and_lcd(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Build solid sculpted ergonomic grip/stock + Beat-3 X-ray CNC rear receiver housing, recessed LCD & branding."""
    # 1. Solid Sculpted Grip, Folding Buttstock & Picatinny Top Rail (stays crisp solid dark polymer/CNC!)
    bm_solid = bmesh.new()
    add_blocks(bm_solid, (
        ((-0.342, 0.000,  0.010), (0.178, 0.030, 0.022), 1), ((-0.340, 0.000, -0.064), (0.164, 0.020, 0.013), 0),
        ((-0.264, 0.000, -0.010), (0.022, 0.036, 0.044), 2), ((-0.312, 0.000, -0.026), (0.016, 0.020, 0.068), 1),
        ((-0.140, 0.000,  0.025), (0.214, 0.021, 0.006), 1),
        *(((-0.238 + i * 0.0155, 0.0, 0.0305), (0.0098, 0.022, 0.0046), 1) for i in range(13)),
    ), bev=0.0014)
    _add_ergonomic_grip(bm_solid, mi=0)
    _add_curved_buttpad(bm_solid, mi=0)
    add_cyl(bm_solid, "Y", -0.018, 0.018, -0.395, 0.010, 0.0042, 0.0072, segs=24, mi=2)
    rear_solid = finish_bmesh(
        "CS_Rear_Chassis", bm_solid,
        (mat_or(mats, "chassis_polymer"), mat_or(mats, "chassis_anodized"), mat_or(mats, "hinge_cnc_steel")),
        col, parent=root,
    )

    # 2. Rear Receiver Housing & Trigger Guard (animates smoothly into crystal-clear Beat-3 X-ray!)
    bm_rx = bmesh.new()
    add_blocks(bm_rx, (
        ((-0.140, 0.000,  0.003), (0.236, 0.056, 0.040), 1), ((-0.140, 0.000, -0.018), (0.230, 0.052, 0.008), 0),
        ((-0.212, 0.000, -0.024), (0.092, 0.044, 0.022), 0), ((-0.090, 0.012, -0.026), (0.140, 0.026, 0.022), 1),
        ((-0.090, 0.000, -0.042), (0.146, 0.044, 0.009), 1),
        ((-0.090, -0.024, -0.027), (0.142, 0.005, 0.026), 1),
    ), bev=0.0014)
    _add_curved_trigger_guard(bm_rx, mi=0)
    for bx in (-0.234, -0.186, -0.118, -0.022):
        add_cyl(bm_rx, "Y", -0.0294, -0.0265, bx, 0.011, 0.0, 0.0026, segs=6, mi=2)
    rear_rx = finish_bmesh(
        "CS_Rear_Receiver_Housing", bm_rx,
        (mat_or(mats, "xray_receiver_polymer", "chassis_polymer"),
         mat_or(mats, "xray_receiver_anodized", "chassis_anodized"),
         mat_or(mats, "xray_hinge_steel", "hinge_cnc_steel")),
        col, parent=root,
    )

    lcd_rig = make_empty("CS_LCD_Rig", C.LCD_SCREEN_POS, col, parent=root)
    lcd_rig.rotation_euler = Euler((math.radians(6.0), 0.0, math.radians(-10.0)), "XYZ")
    sw, sh = C.LCD_SCREEN_SIZE
    bm_l = bmesh.new()
    add_blocks(bm_l, (
        ((0.0, 0.007, 0.0), (sw + 0.018, 0.014, sh + 0.018), 0), ((0.0, -0.0045, 0.5 * sh + 0.007), (sw + 0.018, 0.013, 0.005), 0),
        ((0.0, -0.0035, -0.5 * sh - 0.007), (sw + 0.018, 0.010, 0.005), 0),
        ((-0.5 * sw - 0.007, -0.0035, 0.0), (0.005, 0.010, sh + 0.012), 0), ((0.5 * sw + 0.007, -0.0035, 0.0), (0.005, 0.010, sh + 0.012), 0),
        ((0.038, 0.025, -0.004), (0.048, 0.010, 0.016), 1),
    ), bev=0.0012)
    for sx, sz in ((-0.5 * sw - 0.0052, -0.5 * sh - 0.0052), (0.5 * sw + 0.0052, -0.5 * sh - 0.0052),
                   (-0.5 * sw - 0.0052, 0.5 * sh + 0.0052), (0.5 * sw + 0.0052, 0.5 * sh + 0.0052)):
        add_cyl(bm_l, "Y", -0.0094, -0.0072, sx, sz, 0.0, 0.0017, segs=6, mi=1)
    lcd_housing = finish_bmesh("CS_LCD_Housing", bm_l, (mat_or(mats, "chassis_anodized"), mat_or(mats, "hinge_cnc_steel")), col, parent=lcd_rig)

    bm_s = bmesh.new(); uv_lay = bm_s.loops.layers.uv.new("UVMap"); hw, hh = 0.5 * sw, 0.5 * sh
    face = bm_s.faces.new([bm_s.verts.new((-hw, -0.0012, -hh)), bm_s.verts.new((hw, -0.0012, -hh)),
                           bm_s.verts.new((hw, -0.0012, hh)), bm_s.verts.new((-hw, -0.0012, hh))])
    for lp, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        lp[uv_lay].uv = uv
    bm_s.normal_update()
    if face.normal.y > 0.0:
        face.normal_flip()
    lcd_panel = finish_bmesh("CS_LCD_Display_Panel", bm_s, mat_or(mats, "lcd_screen"), col, parent=lcd_rig, cast_shadow=False, recalc=False)

    bm_c = bmesh.new()
    add_cable_tube(bm_c, ((-0.128, -0.062, 0.022), (-0.110, -0.052, 0.019), (-0.082, -0.038, 0.015), (-0.052, -0.033, 0.014), (-0.024, -0.028, 0.014)), 0.0030, segs=18, mi=0)
    add_cyl(bm_c, "X", -0.132, -0.122, -0.062, 0.022, 0.0, 0.0048, segs=20, mi=1)
    add_cyl(bm_c, "X", -0.030, -0.020, -0.028, 0.014, 0.0, 0.0048, segs=20, mi=1)
    rear_cable = finish_bmesh("CS_Video_Cable_Rear", bm_c, (mat_or(mats, "chassis_polymer"), mat_or(mats, "hinge_cnc_steel")), col, parent=root)

    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("CS_Brand_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0056, 0.00075, 0.00008, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.06
    if font is not None:
        curve.font = font
    brand = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    brand.location, brand.rotation_euler, brand.parent = (-0.062, -0.0292, -0.004), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), root
    if mat_or(mats, "brand_white") is not None:
        brand.data.materials.append(mat_or(mats, "brand_white"))
    col.objects.link(brand)
    return {"rear_chassis": rear_solid, "rear_receiver": rear_rx,
            "lcd_rig": lcd_rig, "lcd_housing": lcd_housing, "lcd_panel": lcd_panel, "rear_cable": rear_cable, "brand": brand}
