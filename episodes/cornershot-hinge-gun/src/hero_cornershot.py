"""hero_cornershot.py — CornerShot 63° Articulated Chassis, Blendkit Glock, Linkage & LCD (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import cornershot_contract as C
import studio_animation as SA


def _mat(mats: dict[str, Any], key: str, fallback: str = "hinge_cnc_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.022, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _add_blocks(bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...], bev: float = 0.0014) -> None:
    bverts: set[Any] = set()
    for loc, dims, mi in specs:
        for v in bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))["verts"]:
            bverts.add(v)
            for f in v.link_faces:
                f.material_index = mi
    edges = [e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts]
    if edges and bev > 0.0:
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def _add_revolve(bm: Any, prof: tuple[tuple[float, float], ...], axis: str, c0: float, c1: float, segs: int = 36, mi: int = 0, closed: bool = False) -> None:
    step = 2.0 * math.pi / segs
    pt = (lambda a, r, k: (a, c0 + r * math.cos(k * step), c1 + r * math.sin(k * step))) if axis == "X" else (
        lambda a, r, k: (c0 + r * math.cos(k * step), c1 + r * math.sin(k * step), a)
    )
    rings = [[bm.verts.new(pt(a, 0.0, 0))] if r <= 1e-6 else [bm.verts.new(pt(a, r, k)) for k in range(segs)] for a, r in prof]
    for i in range(len(rings) if closed else (len(rings) - 1)):
        j = (i + 1) % len(rings)
        r0, r1, sm = rings[i], rings[j], abs(prof[j][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[0], r1[kn], r1[k]) if len(r0) == 1 else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k])))
            f.material_index, f.smooth = mi, sm


def _add_cyl(bm: Any, axis: str, a0: float, a1: float, c0: float, c1: float, r_in: float, r_out: float, segs: int = 36, mi: int = 0) -> None:
    ch = min(0.0008, 0.22 * (r_out - max(0.0, r_in)), 0.22 * abs(a1 - a0))
    if r_in <= 1e-6:
        _add_revolve(bm, ((a0, 0.0), (a0, r_out - ch), (a0 + ch, r_out), (a1 - ch, r_out), (a1, r_out - ch), (a1, 0.0)), axis, c0, c1, segs, mi)
    else:
        _add_revolve(bm, ((a0, r_in + ch), (a0 + ch, r_in), (a1 - ch, r_in), (a1, r_in + ch),
                          (a1, r_out - ch), (a1 - ch, r_out), (a0 + ch, r_out), (a0, r_out - ch)), axis, c0, c1, segs, mi, closed=True)


def _add_cable_tube(bm: Any, pts: tuple[tuple[float, float, float], ...], rad: float, segs: int = 18, mi: int = 0) -> None:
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


def _build_rear_chassis_and_lcd(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    bm = bmesh.new()
    _add_blocks(bm, (
        ((-0.140, 0.000,  0.003), (0.232, 0.057, 0.040), 0), ((-0.212, 0.000, -0.024), (0.092, 0.048, 0.022), 0),
        ((-0.090, 0.012, -0.026), (0.140, 0.028, 0.024), 0), ((-0.090, 0.000, -0.042), (0.145, 0.046, 0.010), 0),
        ((-0.160, 0.000, -0.078), (0.068, 0.016, 0.007), 0), ((-0.128, 0.000, -0.056), (0.008, 0.016, 0.042), 0),
        ((-0.200, 0.000, -0.056), (0.014, 0.026, 0.044), 0), ((-0.346, 0.000,  0.009), (0.184, 0.034, 0.024), 0),
        ((-0.430, 0.000, -0.034), (0.020, 0.036, 0.114), 0), ((-0.344, 0.000, -0.068), (0.172, 0.024, 0.016), 0),
        ((-0.305, 0.000, -0.028), (0.018, 0.026, 0.072), 0), ((-0.140, 0.000,  0.026), (0.210, 0.021, 0.007), 1),
        *(((-0.236 + i * 0.0155, 0.0, 0.031), (0.0095, 0.022, 0.0045), 1) for i in range(13)),
    ), bev=0.0014)
    for i in range(5):
        u = i / 4.0
        m_g = Matrix.Translation((-0.205 - 0.034 * u, 0.0, -0.044 - 0.104 * u)) @ Matrix.Rotation(math.radians(-18.0), 4, "Y") @ Matrix.Diagonal((0.046 + 0.004 * u, 0.031 + 0.003 * u, 0.026, 1.0))
        for v in bmesh.ops.create_cube(bm, size=1.0, matrix=m_g)["verts"]:
            for f in v.link_faces:
                f.material_index = 0
    for bx in (-0.235, -0.180, -0.105, -0.042):
        _add_cyl(bm, "Z", -0.002, 0.004, bx, -0.0285, 0.0, 0.0032, segs=18, mi=1)
    rear_obj = _finish_bmesh("CS_Rear_Chassis", bm, (_mat(mats, "chassis_polymer"), _mat(mats, "hinge_cnc_steel")), col, parent=root)

    trig_rig = _make_empty("CS_Rear_Trigger_Rig", C.REAR_TRIGGER_POS, col, parent=root)
    bm_t = bmesh.new()
    _add_blocks(bm_t, (((0.002, 0.0, -0.016), (0.0085, 0.008, 0.034), 0), ((0.005, 0.0, 0.008), (0.010, 0.010, 0.016), 0)), bev=0.0011)
    _add_cyl(bm_t, "Z", -0.003, 0.003, 0.0, 0.0, 0.0, 0.0042, segs=20, mi=0)
    rear_trig = _finish_bmesh("CS_Rear_Trigger", bm_t, _mat(mats, "glock_slide_steel"), col, parent=trig_rig)

    lcd_rig = _make_empty("CS_LCD_Rig", C.LCD_SCREEN_POS, col, parent=root)
    lcd_rig.rotation_euler = Euler((math.radians(6.0), 0.0, math.radians(-10.0)), "XYZ")
    sw, sh = C.LCD_SCREEN_SIZE
    bm_l = bmesh.new()
    _add_blocks(bm_l, (
        ((0.0, 0.007, 0.0), (sw + 0.014, 0.014, sh + 0.014), 0), ((0.0, -0.004, 0.5 * sh + 0.006), (sw + 0.014, 0.012, 0.004), 0),
        ((-0.5 * sw - 0.006, -0.002, 0.0), (0.004, 0.008, sh + 0.008), 0), ((0.5 * sw + 0.006, -0.002, 0.0), (0.004, 0.008, sh + 0.008), 0),
        ((0.036, 0.025, -0.004), (0.048, 0.010, 0.016), 1),
    ), bev=0.0012)
    for sx, sz in ((-0.46 * sw, -0.46 * sh), (0.46 * sw, -0.46 * sh), (-0.46 * sw, 0.46 * sh), (0.46 * sw, 0.46 * sh)):
        _add_cyl(bm_l, "X", sx - 0.002, sx + 0.002, -0.0005, sz, 0.0, 0.0020, segs=12, mi=1)
    lcd_housing = _finish_bmesh("CS_LCD_Housing", bm_l, (_mat(mats, "chassis_polymer"), _mat(mats, "hinge_cnc_steel")), col, parent=lcd_rig)

    bm_s = bmesh.new(); uv_lay = bm_s.loops.layers.uv.new("UVMap"); hw, hh = 0.5 * sw, 0.5 * sh
    face = bm_s.faces.new([bm_s.verts.new((-hw, -0.0008, -hh)), bm_s.verts.new((hw, -0.0008, -hh)), bm_s.verts.new((hw, -0.0008, hh)), bm_s.verts.new((-hw, -0.0008, hh))])
    for lp, uv in zip(face.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        lp[uv_lay].uv = uv
    lcd_panel = _finish_bmesh("CS_LCD_Display_Panel", bm_s, _mat(mats, "lcd_screen"), col, parent=lcd_rig)

    bm_c = bmesh.new()
    _add_cable_tube(bm_c, ((-0.128, -0.062, 0.022), (-0.110, -0.052, 0.019), (-0.082, -0.038, 0.015), (-0.052, -0.033, 0.014), (-0.024, -0.028, 0.014)), 0.0030, segs=18, mi=0)
    _add_cyl(bm_c, "X", -0.132, -0.122, -0.062, 0.022, 0.0, 0.0048, segs=20, mi=1)
    _add_cyl(bm_c, "X", -0.030, -0.020, -0.028, 0.014, 0.0, 0.0048, segs=20, mi=1)
    rear_cable = _finish_bmesh("CS_Video_Cable_Rear", bm_c, (_mat(mats, "chassis_polymer"), _mat(mats, "hinge_cnc_steel")), col, parent=root)

    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("CS_Brand_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0052, 0.0008, 0.00008, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.05
    if font is not None:
        curve.font = font
    brand = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    brand.location, brand.rotation_euler, brand.parent = C.BRAND_POS, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), root
    if _mat(mats, "brand_white") is not None:
        brand.data.materials.append(_mat(mats, "brand_white"))
    col.objects.link(brand)
    return {"rear_chassis": rear_obj, "rear_trig_rig": trig_rig, "rear_trigger": rear_trig,
            "lcd_rig": lcd_rig, "lcd_housing": lcd_housing, "lcd_panel": lcd_panel, "rear_cable": rear_cable, "brand": brand}


def _build_hinge_and_linkage(col: Any, mats: dict[str, Any], root: Any, front_pivot: Any) -> dict[str, Any]:
    bm_h = bmesh.new()
    for z0, z1, ri, ro in (
        (C.HINGE_Z_MIN - 0.004, C.HINGE_Z_MAX + 0.004, 0.0, 0.011), (C.HINGE_Z_MAX - 0.012, C.HINGE_Z_MAX, 0.010, C.HINGE_RADIUS),
        (C.HINGE_Z_MIN, C.HINGE_Z_MIN + 0.010, 0.010, C.HINGE_RADIUS), (C.HINGE_Z_MAX, C.HINGE_Z_MAX + 0.007, 0.0, 0.019),
        (C.HINGE_Z_MIN - 0.006, C.HINGE_Z_MIN, 0.0, 0.019),
    ):
        _add_cyl(bm_h, "Z", z0, z1, 0.0, 0.0, ri, ro, segs=48, mi=0)
    for k in range(6):
        ang = k * (math.pi / 3.0) + 0.25
        _add_cyl(bm_h, "Z", C.HINGE_Z_MAX - 0.001, C.HINGE_Z_MAX + 0.003, 0.024 * math.cos(ang), 0.024 * math.sin(ang), 0.0, 0.0026, segs=12, mi=0)
    hinge_steel = _finish_bmesh("CS_Hinge_CNC_Steel", bm_h, _mat(mats, "hinge_cnc_steel"), col, parent=root)

    bm_d = bmesh.new()
    _add_cyl(bm_d, "Z", C.HINGE_Z_MAX - 0.010, C.HINGE_Z_MAX + 0.012, 0.0, -0.020, 0.0, 0.0052, segs=24, mi=0)
    _add_cyl(bm_d, "Z", C.HINGE_Z_MAX + 0.009, C.HINGE_Z_MAX + 0.015, 0.0, -0.020, 0.0, 0.0078, segs=24, mi=0)
    detent_pin = _finish_bmesh("CS_Hinge_Detent_Latch", bm_d, _mat(mats, "linkage_chrome"), col, parent=root)

    bm_g = bmesh.new()
    _add_cyl(bm_g, "Z", C.HINGE_Z_MIN + 0.009, C.HINGE_Z_MAX - 0.011, 0.0, 0.0, 0.0272, C.HINGE_RADIUS, segs=48, mi=0)
    sapphire = _finish_bmesh("CS_Sapphire_Hinge_Cover", bm_g, _mat(mats, "sapphire_hinge_cover"), col, parent=root, cast_shadow=False)

    cam_rig = _make_empty("CS_Hinge_BellCrank_Rig", (0.0, 0.0, -0.026), col, parent=root)
    bm_cam = bmesh.new()
    _add_cyl(bm_cam, "Z", -0.008, 0.008, 0.0, 0.0, 0.0112, 0.0225, segs=44, mi=0)
    _add_blocks(bm_cam, (((-0.016, -0.008, 0.0), (0.018, 0.009, 0.011), 0), ((0.016, -0.008, 0.0), (0.018, 0.009, 0.011), 0)), bev=0.0012)
    for cx in (-0.018, 0.018):
        _add_cyl(bm_cam, "Z", -0.009, 0.009, cx, -0.014, 0.0, 0.0038, segs=20, mi=0)
    bell_crank = _finish_bmesh("CS_Hinge_BellCrank", bm_cam, _mat(mats, "linkage_chrome"), col, parent=cam_rig)

    bm_rp = bmesh.new()
    _add_cyl(bm_rp, "X", -0.156, -0.016, -0.014, -0.026, 0.0, 0.0036, segs=24, mi=0)
    _add_blocks(bm_rp, (((-0.156, -0.007, -0.026), (0.012, 0.018, 0.009), 0), ((-0.018, -0.014, -0.026), (0.012, 0.010, 0.010), 0)), bev=0.0010)
    rear_rod = _finish_bmesh("CS_Rear_Pushrod", bm_rp, _mat(mats, "linkage_chrome"), col, parent=root)

    bm_fp = bmesh.new()
    _add_cyl(bm_fp, "X", 0.016, 0.168, -0.015, -0.026, 0.0, 0.0036, segs=24, mi=0)
    _add_blocks(bm_fp, (((0.018, -0.014, -0.026), (0.012, 0.010, 0.010), 0), ((0.168, -0.015, -0.040), (0.008, 0.008, 0.032), 0), ((0.174, -0.008, -0.054), (0.012, 0.018, 0.007), 0)), bev=0.0010)
    front_rod = _finish_bmesh("CS_Front_Linkage_Bar", bm_fp, _mat(mats, "linkage_chrome"), col, parent=front_pivot)
    return {"hinge_steel": hinge_steel, "detent_pin": detent_pin, "sapphire": sapphire,
            "cam_rig": cam_rig, "bell_crank": bell_crank, "rear_rod": rear_rod, "front_rod": front_rod}


def _build_front_carriage_and_optics(col: Any, mats: dict[str, Any], front_pivot: Any) -> dict[str, Any]:
    bm = bmesh.new()
    _add_blocks(bm, (
        ((0.034, 0.000, -0.043), (0.038, 0.046, 0.016), 1), ((0.184,  0.000, -0.040), (0.304, 0.038, 0.010), 0),
        ((0.184, 0.021, -0.016), (0.296, 0.008, 0.046), 0), ((0.184, -0.019, -0.034), (0.280, 0.005, 0.012), 1),
        ((0.326, 0.000, -0.043), (0.026, 0.038, 0.036), 1), ((0.286,  0.000, -0.044), (0.106, 0.032, 0.022), 0),
        ((0.302, 0.000, -0.058), (0.074, 0.018, 0.013), 1),
    ), bev=0.0014)
    ox, oy, oz = C.OPTIC_LENS_LOCAL; lx, ly, lz = C.LASER_EMITTER_LOCAL
    _add_cyl(bm, "X", ox - 0.020, ox - 0.002, oy, oz, 0.0, 0.0115, segs=36, mi=1)
    _add_cyl(bm, "X", lx - 0.016, lx - 0.002, ly, lz, 0.0, 0.0058, segs=28, mi=1)
    for cx in (0.068, 0.145, 0.228, 0.305):
        _add_cyl(bm, "Z", -0.039, -0.029, cx, -0.020, 0.0, 0.0028, segs=12, mi=1)
    _add_cable_tube(bm, ((0.236, -0.016, -0.044), (0.160, -0.022, -0.044), (0.080, -0.024, -0.042), (0.022, -0.024, -0.036)), 0.0028, segs=16, mi=0)
    cradle = _finish_bmesh("CS_Front_Cradle", bm, (_mat(mats, "chassis_polymer"), _mat(mats, "hinge_cnc_steel")), col, parent=front_pivot)

    bm_o = bmesh.new()
    dome = tuple((ox - 0.003 + 0.0042 * math.sin(0.5 * math.pi * i / 7.0), 0.0094 * math.cos(0.5 * math.pi * i / 7.0)) for i in range(8))
    _add_revolve(bm_o, ((ox - 0.003, 0.0), *dome), "X", oy, oz, segs=36, mi=0)
    _add_cyl(bm_o, "X", lx - 0.003, lx + 0.001, ly, lz, 0.0, 0.0036, segs=24, mi=0)
    optic_lens = _finish_bmesh("CS_Optic_Lens", bm_o, _mat(mats, "optic_lens"), col, parent=front_pivot, cast_shadow=False)
    return {"front_cradle": cradle, "optic_lens": optic_lens}


def _extract_submesh(src_uv: Any, face_list: list[Any], name: str, mat: Any, col: Any, parent: Any, offset: Vector = Vector((0, 0, 0))) -> Any:
    bm = bmesh.new(); uv_dst = bm.loops.layers.uv.new("UVMap") if src_uv is not None else None; vmap: dict[int, Any] = {}
    for f in face_list:
        nvs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = bm.verts.new(v.co - offset)
            nvs.append(vmap[v.index])
        try:
            nf = bm.faces.new(nvs); nf.smooth = f.smooth
            if uv_dst is not None:
                for lp_s, lp_d in zip(f.loops, nf.loops):
                    lp_d[uv_dst].uv = lp_s[src_uv].uv
        except ValueError:
            pass
    return _finish_bmesh(name, bm, mat, col, parent=parent)


def _load_and_split_glock(col: Any, mats: dict[str, Any], front_pivot: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["pistol_blendkit_id"], root_name="Glock_BK_Tmp", collection=col, ground_z0=False)
    src_obj = max((o for o in bk_root.children_recursive if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    m_shift = Matrix.Translation((C.GLOCK_MOUNT_X, 0.0, 0.0)) @ Matrix(C.GLOCK_CANON_ROWS)
    bm = bmesh.new(); bm.from_mesh(src_obj.data); bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = m_shift @ v.co
    src_uv = bm.loops.layers.uv.active
    groups: dict[str, list[Any]] = {"barrel": [], "trigger": [], "slide": [], "frame_poly": [], "frame_steel": []}
    visited: set[int] = set()
    for v in bm.verts:
        if v.index in visited:
            continue
        stack, comp = [v], []; visited.add(v.index)
        while stack:
            cur = stack.pop(); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index); stack.append(ov)
        xs, ys, zs = [c.co.x for c in comp], [c.co.y for c in comp], [c.co.z for c in comp]
        x0, x1, y_mid, z0, z1 = min(xs), max(xs), 0.5 * (min(ys) + max(ys)), min(zs), max(zs)
        tag = ("barrel" if (x1 > 0.324 and z0 > -0.016 and z1 < 0.016)
               else "trigger" if (x0 >= 0.150 and x1 <= 0.195 and z0 < -0.065 and z1 > -0.042 and abs(y_mid) < 0.006)
               else "slide" if ((len(comp) > 3000 and z0 > -0.040) or (z0 >= -0.020 and z1 >= 0.002 and x1 < 0.326) or (x1 < 0.070 and z0 > -0.022))
               else ("frame_poly" if z0 < -0.100 else "frame_steel"))
        seen_f: set[int] = set()
        for cv in comp:
            for f in cv.link_faces:
                if f.index not in seen_f:
                    seen_f.add(f.index); groups[tag].append(f)

    slide_rig = _make_empty("Front_Glock_Slide_Rig", (0.0, 0.0, 0.0), col, parent=front_pivot)
    trig_rig = _make_empty("Front_Glock_Trigger_Rig", C.GLOCK_TRIGGER_LOCAL, col, parent=front_pivot)
    parts = {
        "frame_poly": _extract_submesh(src_uv, groups["frame_poly"], "Glock_Frame_Polymer", _mat(mats, "chassis_polymer"), col, front_pivot),
        "frame_steel": _extract_submesh(src_uv, groups["frame_steel"], "Glock_Frame_Steel", _mat(mats, "glock_slide_steel"), col, front_pivot),
        "barrel": _extract_submesh(src_uv, groups["barrel"], "Glock_Barrel", _mat(mats, "hinge_cnc_steel"), col, front_pivot),
        "slide": _extract_submesh(src_uv, groups["slide"], "Glock_Slide", _mat(mats, "glock_slide_steel"), col, slide_rig),
        "trigger": _extract_submesh(src_uv, groups["trigger"], "Glock_Trigger", _mat(mats, "glock_slide_steel"), col, trig_rig, Vector(C.GLOCK_TRIGGER_LOCAL)),
    }
    bm.free()
    for tmp in [*list(bk_root.children_recursive), bk_root]:
        mdata = tmp.data if tmp.type == "MESH" else None
        bpy.data.objects.remove(tmp, do_unlink=True)
        if mdata is not None and mdata.users == 0:
            bpy.data.meshes.remove(mdata)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in parts.values() for c in o.bound_box]
    bbox = (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))
    return {"parts": parts, "slide_rig": slide_rig, "trigger_rig": trig_rig, "bbox": bbox}


def _animate_cornershot(root: Any, front_pivot: Any, rear: dict[str, Any], hinge: dict[str, Any], glock: dict[str, Any]) -> None:
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=6, dense_windows=((24, 52), (195, 220), (500, 700), (752, 882)))
    for f in kfs:
        ff = float(f); h_rad, lk = math.radians(C.hinge_angle_deg(ff)), C.linkage_stroke(ff)
        root.location = (C.chassis_recoil_x(ff), 0.0, 0.0); root.keyframe_insert("location", frame=f)
        front_pivot.rotation_euler = (0.0, 0.0, h_rad); front_pivot.keyframe_insert("rotation_euler", frame=f)
        hinge["detent_pin"].location = (0.0, 0.0, C.hinge_latch_retract_m(ff)); hinge["detent_pin"].keyframe_insert("location", frame=f)
        rear["rear_trig_rig"].rotation_euler = (0.0, math.radians(24.0) * C.rear_trigger_t(ff), 0.0); rear["rear_trig_rig"].keyframe_insert("rotation_euler", frame=f)
        hinge["rear_rod"].location = (C.LINKAGE_STROKE_M * lk, 0.0, 0.0); hinge["rear_rod"].keyframe_insert("location", frame=f)
        hinge["cam_rig"].rotation_euler = (0.0, 0.0, 0.5 * h_rad + math.radians(34.0) * lk); hinge["cam_rig"].keyframe_insert("rotation_euler", frame=f)
        hinge["front_rod"].location = (-C.LINKAGE_STROKE_M * lk, 0.0, 0.0); hinge["front_rod"].keyframe_insert("location", frame=f)
        glock["trigger_rig"].rotation_euler = (0.0, math.radians(26.0) * C.front_trigger_t(ff), 0.0); glock["trigger_rig"].keyframe_insert("rotation_euler", frame=f)
        glock["slide_rig"].location = (C.slide_recoil_m(ff), 0.0, 0.0); glock["slide_rig"].keyframe_insert("location", frame=f)
    for obj, paths in ((root, ("location",)), (front_pivot, ("rotation_euler",)), (hinge["detent_pin"], ("location",)),
                       (rear["rear_trig_rig"], ("rotation_euler",)), (hinge["rear_rod"], ("location",)), (hinge["cam_rig"], ("rotation_euler",)),
                       (hinge["front_rod"], ("location",)), (glock["trigger_rig"], ("rotation_euler",)), (glock["slide_rig"], ("location",))):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)


def build_hero_cornershot(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble CornerShot rear stock/LCD, 63° sapphire CNC hinge, chrome linkage & pivoting Blendkit Glock."""
    root = _make_empty("Hero_CornerShot_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    front_pivot = _make_empty("Front_Pivot_Empty", C.HINGE_POS, col, parent=root)
    rear = _build_rear_chassis_and_lcd(col, mats, root)
    hinge = _build_hinge_and_linkage(col, mats, root, front_pivot)
    front = _build_front_carriage_and_optics(col, mats, front_pivot)
    glock = _load_and_split_glock(col, mats, front_pivot)
    _animate_cornershot(root, front_pivot, rear, hinge, glock)
    return {"root": root, "front_pivot": front_pivot, "glock_parts": glock["parts"],
            "glock_slide_rig": glock["slide_rig"], "glock_trigger_rig": glock["trigger_rig"], "glock_bbox": glock["bbox"],
            **rear, **hinge, **front}
