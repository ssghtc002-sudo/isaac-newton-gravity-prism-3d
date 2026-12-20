"""hero_cardoor_ext.py — Single-Span A-Pillar, Stamped Jamb, Sedan Handle, Angular Mirror, Cutaway Cap & Stand (<= 310 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cardoor_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def skin_curve_dx(z: float) -> float:
    """Realistic curved sedan outer door skin contour + crisp horizontal beltline shoulder crease."""
    u = C.clamp((z - C.DOOR_Z_BOT) / max(1e-5, C.DOOR_Z_BELT - C.DOOR_Z_BOT), 0.0, 1.0)
    return -0.018 * math.sin(math.pi * u) - 0.008 * math.exp(-(((u - 0.80) / 0.055) ** 2))


def apillar_y_at_z(z: float) -> float:
    """Exact front Y coordinate inside the sloped A-pillar rubber channel so closed glass sits 100% flush."""
    if z <= 1.158:
        return -0.320
    u = C.clamp((z - 1.158) / 0.256, 0.0, 1.0)
    t = u ** (1.0 / 0.88)
    return -0.335 + 0.352 * t + 0.008


def apply_crisp_normals(obj: Any, angle_deg: float = 30.0) -> Any:
    """Add crisp EdgeSplit sharp-angle separation so flat door panels & frames NEVER shade blobby/pillowy."""
    es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(angle_deg)
    return obj


def finish_bm(
    name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), crisp_deg: float | None = None,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    if crisp_deg is not None:
        apply_crisp_normals(obj, crisp_deg)
    return obj


def add_box_m(bm: Any, loc: tuple[float, float, float], dim: tuple[float, float, float], mat_idx: int = 0, rot_x: float = 0.0) -> None:
    r = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=dim, verts=r["verts"])
    if abs(rot_x) > 1e-6:
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(rot_x, 3, "X"), verts=r["verts"])
    bmesh.ops.translate(bm, vec=loc, verts=r["verts"])
    vset = set(r["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def kf_vis(obj: Any, vis: bool, frame: int) -> None:
    obj.hide_render = obj.hide_viewport = not vis
    obj.keyframe_insert("hide_render", frame=frame)
    obj.keyframe_insert("hide_viewport", frame=frame)


def add_single_span_apillar(bm: Any, mat_paint: int = 0, mat_rubber: int = 1) -> None:
    """Sweep a single-span smooth beveled steel A-pillar extrusion (18 stations, ZERO lumpy caterpillar ripples!)."""
    n_st = 18
    hx, hn, ch = 0.025, 0.017, 0.0045
    prof_steel = (
        (-hx + ch, -hn), (hx - ch, -hn), (hx, -hn + ch), (hx, hn - ch),
        (hx - ch, hn), (-hx + ch, hn), (-hx, hn - ch), (-hx, -hn + ch),
    )
    prof_rub = ((-0.010, -0.008), (0.010, -0.008), (0.010, 0.008), (-0.010, 0.008))
    pts: list[Vector] = []
    for k in range(n_st + 1):
        t = k / float(n_st)
        y = -0.335 + 0.352 * t
        z = 1.158 + 0.256 * (t ** 0.88)
        pts.append(Vector((0.068, y, z)))

    def _sweep(prof: tuple[tuple[float, float], ...], n_off: float, mat_idx: int) -> None:
        rings: list[list[Any]] = []
        for i, p in enumerate(pts):
            tan = (pts[min(n_st, i + 1)] - pts[max(0, i - 1)]).normalized()
            nrm = Vector((0.0, -tan.z, tan.y)).normalized()
            c = p + nrm * n_off
            rings.append([bm.verts.new(c + Vector((px, 0.0, 0.0)) + nrm * pn) for px, pn in prof])
        m = len(prof)
        for i in range(n_st):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(m):
                sn = (s + 1) % m
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index, f.smooth = mat_idx, True
        for cap in (rings[0], list(reversed(rings[-1]))):
            fc = bm.faces.new(cap)
            fc.material_index, fc.smooth = mat_idx, False

    _sweep(prof_steel, 0.0, mat_paint)
    _sweep(prof_rub, -0.020, mat_rubber)


def add_door_jamb_hardware(bm: Any, mat_paint: int = 0, mat_rubber: int = 1, mat_steel: int = 3) -> None:
    """Add stamped hinge pockets, bolted steel door hinges, check-strap slot & rubber wiring boot on front jamb."""
    jy = -0.346
    # Stamped vertical contour ribs framing the hinge recesses
    add_box_m(bm, (0.012, jy + 0.003, 0.850), (0.016, 0.010, 0.560), mat_paint)
    add_box_m(bm, (0.126, jy + 0.003, 0.850), (0.016, 0.010, 0.560), mat_paint)
    # Upper & lower stamped hinge pockets + bolted steel hinge plates & vertical pivot pins
    for hz in (0.680, 1.015):
        add_box_m(bm, (0.068, jy + 0.001, hz), (0.072, 0.010, 0.092), mat_steel)
        add_box_m(bm, (0.068, jy - 0.008, hz), (0.056, 0.012, 0.068), mat_paint)
        pin = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.0065, radius2=0.0065, depth=0.082)
        bmesh.ops.translate(bm, vec=(0.068, jy - 0.016, hz), verts=pin["verts"])
        vset = set(pin["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index, f.smooth = mat_steel, True
        for dz in (-0.024, 0.024):
            hb = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0052, radius2=0.0052, depth=0.010)
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=hb["verts"])
            bmesh.ops.translate(bm, vec=(0.050, jy - 0.014, hz + dz), verts=hb["verts"])
            vh = set(hb["verts"])
            for f in bm.faces:
                if all(v in vh for v in f.verts):
                    f.material_index, f.smooth = mat_steel, False
    # Center recessed check-strap slot + corrugated rubber wiring harness boot
    add_box_m(bm, (0.068, jy - 0.002, 0.848), (0.042, 0.012, 0.036), mat_steel)
    for k in range(3):
        rb = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=0.014, radius2=0.012, depth=0.012)
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=rb["verts"])
        bmesh.ops.translate(bm, vec=(0.068, jy - 0.006 - k * 0.009, 0.905), verts=rb["verts"])
        vr = set(rb["verts"])
        for f in bm.faces:
            if all(v in vr for v in f.verts):
                f.material_index, f.smooth = mat_rubber, True


def build_recessed_door_handle(col: Any, mats: dict[str, Any], parent: Any, loc: tuple[float, float, float]) -> Any:
    """Build sleek modern sedan recessed pull pocket + slim arched body-colored pull strap."""
    bm = bmesh.new()
    cup = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.030, radius2=0.034, depth=0.007)
    bmesh.ops.scale(bm, vec=(1.0, 1.95, 0.56), verts=cup["verts"])
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=cup["verts"])
    bmesh.ops.translate(bm, vec=(0.003, 0.0, 0.0), verts=cup["verts"])
    vset = set(cup["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = 1, True
    n_st = 14
    prof = ((-0.0042, -0.0078), (0.0042, -0.0078), (0.0056, -0.0042), (0.0056, 0.0042), (0.0042, 0.0078), (-0.0042, 0.0078), (-0.0054, 0.0042), (-0.0054, -0.0042))
    rings: list[list[Any]] = []
    for i in range(n_st + 1):
        t = i / float(n_st)
        y = -0.056 + 0.104 * t
        arch = max(0.0, math.sin(math.pi * t)) ** 0.72
        x = -0.001 - 0.017 * arch
        rings.append([bm.verts.new((x + px, y, pz)) for px, pz in prof])
    m = len(prof)
    for i in range(n_st):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(m):
            sn = (s + 1) % m
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = 0, True
    add_box_m(bm, (-0.005, 0.056, 0.0), (0.011, 0.020, 0.016), 0)
    kl = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.0042, radius2=0.0042, depth=0.004)
    bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=kl["verts"])
    bmesh.ops.translate(bm, vec=(-0.011, 0.056, 0.0), verts=kl["verts"])
    vkl = set(kl["verts"])
    for f in bm.faces:
        if all(v in vkl for v in f.verts):
            f.material_index, f.smooth = 2, True
    return finish_bm("Hero_Door_Exterior_Handle", bm, (mats["door_paint_outer"], mats["door_rubber"], mats["cnc_cut_edge"]), col, parent, loc, crisp_deg=32.0)


def build_contoured_side_mirror(col: Any, mats: dict[str, Any], parent: Any, suffix: str = "") -> list[Any]:
    """Sleek aerodynamic modern sedan side mirror: crimson upper cap, VDI-30 black lower bezel/arm, slim 3mm lens slit, aft glass."""
    objs: list[Any] = []
    # 1. Aerodynamic matte-black VDI-30 triangular window-corner sail plate + swept lower neck arm
    bm_s = bmesh.new()
    add_box_m(bm_s, (-0.008, -0.252, C.DOOR_Z_BELT + 0.024), (0.020, 0.084, 0.052), 0, math.radians(22.0))
    add_box_m(bm_s, (-0.044, -0.234, C.DOOR_Z_BELT + 0.032), (0.068, 0.034, 0.016), 0, math.radians(6.0))
    bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.0038, segments=3, affect="EDGES")
    objs.append(finish_bm(f"Hero_Door_Mirror_Sail{suffix}", bm_s, (mats["mirror_bezel"],), col, parent, crisp_deg=36.0))

    # 2. Smooth 12-station aerodynamic sedan mirror shell (ZERO cross-seam bevel cage bars!)
    # mat 0 = door_paint_outer (smooth upper cap), 1 = mirror_bezel (VDI-30 matte-black lower bezel)
    # mat 2 = mirror_glass (recessed aft silvered glass), 3 = mirror_led (slim 3.2mm recessed amber slit)
    bm_m = bmesh.new()
    zc = C.DOOR_Z_BELT + 0.060
    # Smooth sleek wedge profile along X from inner root (-0.036) to swept outer tip (-0.168)
    n_st = 12
    # 18-point closed aerodynamic cross-section in (py_fwd_aft, pz_bot_top) with crisp slim 3.2mm parting slit at front
    prof_u = (
        (-0.98, -0.10), (-0.86, -0.54), (-0.42, -0.86), (0.20, -0.92), (0.82, -0.82), (0.98, -0.64),
        (1.00,  0.00),  (0.98,  0.68),  (0.76,  0.88),  (0.24,  0.96), (-0.36, 0.88), (-0.78, 0.62),
        (-0.96, 0.24),  (-1.00, 0.06),  (-0.96, 0.02),  (-0.96, -0.05),
    )
    rings: list[list[Any]] = []
    for k in range(n_st + 1):
        t = k / float(n_st)
        xs = -0.036 - 0.132 * t
        # Swept back gently toward outer tip (aerodynamic sedan rake) + smooth tip taper
        ys = -0.228 + 0.024 * (t ** 1.25)
        zt = zc + 0.006 * math.sin(math.pi * t) - 0.005 * (t ** 2)
        env = max(0.0, math.sin(math.pi * (0.08 + 0.86 * t))) ** 0.58
        hy = 0.044 * max(0.32, env)
        hz = 0.037 * max(0.30, env) * (1.0 - 0.20 * t)
        rings.append([bm_m.verts.new((xs, ys + py * hy, zt + pz * hz)) for py, pz in prof_u])
    m = len(prof_u)
    for i in range(n_st):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(m):
            sn = (s + 1) % m
            f = bm_m.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            # Upper painted cap (s in 7..13), slim <= 3.2mm recessed amber LED slit (s == 14 on outer half), matte lower bezel (0..6, 15)
            if s == 14 and 3 <= i <= 9:
                f.material_index = 3
            elif 7 <= s <= 13:
                f.material_index = 0
            else:
                f.material_index = 1
            f.smooth = True
    # Smoothly tapered inner & outer rounded end-caps (inner bezel matte-black, outer tip crimson cap)
    for cap_ring, tip_dx, mi in ((rings[0], 0.004, 1), (list(reversed(rings[-1])), -0.006, 0)):
        ctr = sum((v.co for v in cap_ring), Vector((0.0, 0.0, 0.0))) / float(len(cap_ring)) + Vector((tip_dx, 0.0, 0.0))
        vc = bm_m.verts.new(ctr)
        for s in range(len(cap_ring)):
            sn = (s + 1) % len(cap_ring)
            fc = bm_m.faces.new((cap_ring[s], cap_ring[sn], vc))
            fc.material_index, fc.smooth = mi, True
    # Recessed flat silvered mirror glass inset 2.5mm on the aft (+Y) side of housing
    add_box_m(bm_m, (-0.102, -0.179, zc + 0.002), (0.098, 0.004, 0.048), 2, math.radians(-4.0))
    objs.append(
        finish_bm(
            f"Hero_Door_Side_Mirror{suffix}", bm_m,
            (mats["door_paint_outer"], mats["mirror_bezel"], mats["mirror_glass"], mats["mirror_led"]),
            col, parent, crisp_deg=42.0,
        )
    )
    return objs


def build_retracting_cutaway_cap(col: Any, mats: dict[str, Any], parent: Any, sheet_fn: Any) -> list[Any]:
    """Smooth retracting front door cap active ONLY during cutaway opening (`f = 165..244`), hidden before & after."""
    cap_root = bpy.data.objects.new("Hero_Door_Cutaway_Cap_Root", None)
    cap_root.parent = parent
    col.objects.link(cap_root)
    c_out = sheet_fn("Hero_Door_Cap_Outer", C.DOOR_X_OUTER, -0.34, 0.001, 0.0020, True, None, None, 0.0, mats["door_paint_outer"], mats["cnc_cut_edge"], col, cap_root, 20, 24)
    c_in = sheet_fn("Hero_Door_Cap_Inner", C.DOOR_X_INNER, -0.34, 0.001, -0.0018, False, None, None, 0.0, mats["door_steel_inner"], mats["cnc_cut_edge"], col, cap_root, 20, 24)
    bm_c = bmesh.new()
    add_box_m(bm_c, (0.068, -0.336, 0.850), (0.160, 0.018, 0.625), 0)
    add_box_m(bm_c, (0.068, -0.170, C.DOOR_Z_BOT + 0.005), (0.160, 0.342, 0.014), 0)
    add_box_m(bm_c, (0.155, -0.165, 0.850), (0.016, 0.335, 0.600), 2)
    add_door_jamb_hardware(bm_c, mat_paint=0, mat_rubber=1, mat_steel=3)
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0022, segments=2, affect="EDGES")
    c_str = finish_bm("Hero_Door_Cap_Structure", bm_c, (mats["door_paint_outer"], mats["door_rubber"], mats["door_upholstery"], mats["test_rig_steel"]), col, cap_root, crisp_deg=30.0)
    cap_objs = [c_out, c_in, c_str] + build_contoured_side_mirror(col, mats, cap_root, "_Cap")
    for fi in range(1, C.TOTAL_FRAMES + 1, 3):
        u = C.door_cutaway_open(float(fi))
        cap_root.location = (0.0, -0.62 * u, -0.42 * (u ** 1.4))
        cap_root.keyframe_insert("location", frame=fi)
        vis = int(C.EV["cutaway_start"]) <= fi < int(C.EV["cutaway_open"])
        for co in cap_objs:
            kf_vis(co, vis, fi)
    SA.set_fcurve_interp(tuple(cap_objs), "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    return cap_objs


def build_test_stand_and_branding(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Build bolted steel desert proving stand anchored at Z=0 + integrated flush-bolted GOYAL S MO crossbeam."""
    bx, by, bz = C.DOOR_BRAND_POS
    bm = bmesh.new()
    add_box_m(bm, (0.072, 0.36, 0.022), (0.58, 1.18, 0.044))
    add_box_m(bm, (0.072, 0.84, 0.770), (0.18, 0.075, 1.50))
    add_box_m(bm, (0.072, 0.24, 0.515), (0.18, 1.18, 0.052))
    add_box_m(bm, (0.072, 0.440, bz),   (0.110, 0.88, 0.088))
    add_box_m(bm, (bx, by + 0.016, bz), (0.375, 0.032, 0.092))
    add_box_m(bm, (0.072, 0.56, 0.28),  (0.06, 0.62, 0.05), 0, math.radians(-48.0))
    for dx in (-0.162, 0.162):
        for dz in (-0.028, 0.028):
            hb = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0055, radius2=0.0055, depth=0.012)
            bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=hb["verts"])
            bmesh.ops.translate(bm, vec=(bx + dx, by - 0.006, bz + dz), verts=hb["verts"])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect="EDGES")
    for f in bm.faces:
        f.smooth = True
    stand_obj = finish_bm("Hero_Door_Test_Stand", bm, (mats["test_rig_steel"],), col, parent, crisp_deg=30.0)

    bm_p = bmesh.new()
    add_box_m(bm_p, (0.0, 0.0, 0.0), (0.355, 0.010, 0.078))
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.0018, segments=2, affect="EDGES")
    plate_obj = finish_bm("Hero_Door_Brand_Plate", bm_p, (mats["brand_plate"],), col, parent, (bx, by, bz), crisp_deg=30.0)

    txt_d = bpy.data.curves.new("Hero_Door_Brand_Text", type="FONT")
    txt_d.body, txt_d.align_x, txt_d.align_y, txt_d.size, txt_d.extrude = C.DOOR_BRAND_TEXT, "CENTER", "CENTER", 0.042, 0.0020
    txt_d.materials.append(mats["brand_text"])
    txt_o = bpy.data.objects.new("Hero_Door_Brand_Text", txt_d)
    txt_o.location, txt_o.rotation_euler, txt_o.parent = (bx, by - 0.007, bz), (0.5 * math.pi, 0.0, 0.0), parent
    col.objects.link(txt_o)
    return {"stand": stand_obj, "brand_plate": plate_obj, "brand_text": txt_o}
