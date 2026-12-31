"""p28_cutaway_vfx.py — S3-28 Solid Stacked Laminated-Steel CNC Cutaway, Bishop-Frame Tubes & Progressive Pancaking (<= 330L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # noqa: E402
from studio_wave4_sets import _add_box, _add_kelvin_light, _bm_finish, build_shatter_debris_burst  # noqa: E402
from p28_qa4_fx import build_post_impact_splat_chunks_and_smoke  # noqa: E402


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items():
        setattr(obj, a, v)
        obj.keyframe_insert(a, frame=int(fr))


def set_crisp_cnc_normals(obj: Any) -> None:
    """Eliminate pillow/soap-bar shading on beveled hard-surface steel/brass meshes via face-area WeightedNormal."""
    if obj is None or obj.type != "MESH" or obj.data is None:
        return
    mod = obj.modifiers.get("CNC_WeightedNormal") or obj.modifiers.new("CNC_WeightedNormal", "WEIGHTED_NORMAL")
    mod.mode, mod.weight, mod.keep_sharp = "FACE_AREA", 100, False


def add_cyl(bm: Any, p0: Sequence[float], p1: Sequence[float], r0: float, r1: float, segs: int = 32, mi: int = 0) -> None:
    v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
    if dv.length < 1e-6: return
    xf = Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=dv.length, matrix=xf)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def add_tube_path(bm: Any, pts: Sequence[Vector], rad: float, segs: int = 24, mi: int = 0, closed: bool = False) -> None:
    """Twist-free parallel-transport (Bishop) tube builder — ZERO 90-degree reference flips or sawtooth Z-fighting!"""
    n = len(pts)
    if n < 2: return
    tangents: list[Vector] = []
    for i in range(n):
        t = (pts[(i + 1) % n] - pts[i - 1]) if closed else ((pts[1] - pts[0]) if i == 0 else ((pts[-1] - pts[-2]) if i == n - 1 else (pts[i + 1] - pts[i - 1])))
        tangents.append(t.normalized() if t.length > 1e-6 else Vector((0.0, 0.0, 1.0)))
    t0 = tangents[0]
    ref = Vector((1.0, 0.0, 0.0)) if abs(t0.x) < 0.85 else Vector((0.0, 0.0, 1.0))
    u_cur = (ref - t0 * ref.dot(t0)).normalized()
    rings = []
    for i, c in enumerate(pts):
        t = tangents[i]
        if i > 0:
            # Smooth Bishop parallel transport: rotate u_cur along minimal geodesic from tangents[i-1] -> t
            u_proj = u_cur - t * u_cur.dot(t)
            u_cur = u_proj.normalized() if u_proj.length > 1e-5 else (Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.85 else Vector((0.0, 1.0, 0.0))).cross(t).normalized()
        v = t.cross(u_cur).normalized()
        rings.append([bm.verts.new(c + (rad * math.cos(math.tau * k / segs)) * u_cur + (rad * math.sin(math.tau * k / segs)) * v) for k in range(segs)])
    end = n if closed else (n - 1)
    for i in range(end):
        ni = (i + 1) % n
        for k in range(segs):
            nk = (k + 1) % segs
            f = bm.faces.new((rings[i][k], rings[ni][k], rings[ni][nk], rings[i][nk]))
            f.material_index, f.smooth = mi, True
    if not closed:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            f = bm.faces.new(list(reversed(ring)) if rev else ring)
            f.material_index, f.smooth = mi, True


def u_shackle_pts(span_x: float, leg_h: float, arc_r: float, z0: float, n_arc: int = 44, cut_x: bool = False, toe_z_off: float = 0.0) -> list[Vector]:
    """Build smooth U-shackle centerline; optional `toe_z_off > 0` shortens free right toe for real open-air unlock clearance!"""
    hx = 0.5 * span_x
    pts = [Vector((-hx, 0.0, z0)), Vector((-hx, 0.0, z0 + leg_h))]
    for i in range(1, n_arc):
        a = math.pi - math.pi * (i / float(n_arc))
        p = Vector((arc_r * math.cos(a), 0.0, z0 + leg_h + arc_r * math.sin(a)))
        if not cut_x or p.x <= 0.0012: pts.append(p)
    if not cut_x:
        z_toe = min(z0 + leg_h - 0.002, z0 + float(toe_z_off))
        pts.extend([Vector((hx, 0.0, z0 + leg_h)), Vector((hx, 0.0, z_toe))])
    return pts


def make_emit_mat(name: str, rgb: Sequence[float], strength: float) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*map(float, rgb[:3]), 1.0), float(strength)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"]); return mat


def build_impact_crater_mesh(col: Any, name: str, mats: dict[str, Any], parent: Any, y_face: float) -> Any:
    """Real visible concave metallic impact crater (1.37mm dish proud of flat armor face) + displaced steel lip + copper smear."""
    bm, n_ang = bmesh.new(), 48
    prof = (
        (0.0096, -0.00008, 0), (0.0082, -0.00085, 0), (0.0070, -0.00145, 1),
        (0.0058, -0.00095, 2), (0.0040, -0.00035, 1), (0.0018, -0.00012, 1),
    )
    rings = []
    for r, dy, _mi in prof:
        rings.append([bm.verts.new((r * math.cos(a) * (1.0 + 0.06 * math.sin(3 * a + 0.4) + 0.04 * math.cos(7 * a)), y_face + dy, r * math.sin(a) * (1.0 - 0.05 * math.cos(5 * a)))) for i in range(n_ang) for a in (math.tau * i / n_ang,)])
    c_pit = bm.verts.new((0.0, y_face - 0.00008, 0.0))
    for k in range(len(rings) - 1):
        mi = prof[k + 1][2]
        for i in range(n_ang):
            j = (i + 1) % n_ang
            f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
            f.material_index, f.smooth = mi, True
    for i in range(n_ang):
        f = bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n_ang], c_pit))
        f.material_index, f.smooth = 1, True
    ob = _bm_finish(col, name, bm, [mats["boron"], mats["cut"], mats["copper"]], smooth=True)
    ob.parent = parent
    return ob


def build_solid_cnc_cutaway(col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """100% Solid Stacked Laminated-Steel CNC Cutaway: brushed-steel core & backing (0 void), ±X shackle shroud, 5-pin brass stack."""
    piv_z = C.HASP_PIVOT_WORLD[2]
    root = bpy.data.objects.new("P28_Cutaway_Root", None)
    root.location = Vector((0.0, 0.0, piv_z)); root.rotation_mode = "XYZ"; col.objects.link(root)
    body_off = Vector((0.0, 0.0, C.Z_LINE - piv_z))
    bw, bd, bh = C.BORON_DIMS; hx, hy, hz = 0.5 * bw, 0.5 * bd, 0.5 * bh

    bm_pl = bmesh.new(); n_pl = 10; ph = bh / float(n_pl)
    for i in range(n_pl):
        zp = body_off.z - hz + (i + 0.5) * ph
        _add_box(bm_pl, (-0.5 * (hx + 0.0115), 0.0, zp), (hx - 0.0115, bd, ph - 0.00045), mi=0)
        _add_box(bm_pl, (-0.006575, -0.010675, zp), (0.00985, 0.01065, ph - 0.00045), mi=0)
        _add_box(bm_pl, (-0.006575, 0.01430, zp), (0.00985, 0.00340, ph - 0.00045), mi=0)
        if i == 0 or i >= 8:
            _add_box(bm_pl, (-0.006575, 0.003625, zp), (0.00985, 0.01785, ph - 0.00045), mi=0)
    # Solid machined brushed-steel left-45% armor core + inner cavity backing/liners (ZERO coplanar Z-fight & ZERO black void!)
    _add_box(bm_pl, (-0.00080, -0.010175, body_off.z), (0.00160, 0.01145, bh - 0.0012), mi=2)
    _add_box(bm_pl, (-0.00655, -0.004775, body_off.z - 0.00285), (0.00980, 0.00105, 0.0393), mi=2)
    _add_box(bm_pl, (-0.00655, 0.01220, body_off.z - 0.00285), (0.00980, 0.00070, 0.0393), mi=2)
    _add_box(bm_pl, (-0.008225, 0.00380, body_off.z + 0.01365), (0.00645, 0.01600, 0.0062), mi=2)
    # Disjoint CNC machined cut-rim plates at x in [-1.60, 0.00]mm
    _add_box(bm_pl, (-0.00080, 0.01395, body_off.z), (0.00160, 0.00390, bh - 0.0012), mi=1)
    _add_box(bm_pl, (-0.00080, 0.003775, body_off.z - 0.0248), (0.00160, 0.01635, 0.0052), mi=1)
    _add_box(bm_pl, (-0.00080, 0.003775, body_off.z + 0.0221), (0.00160, 0.01635, 0.0106), mi=1)
    # Exact ±X outboard shackle shroud matching P28_BoronGateBody (f=525/575): x in [-32.4..-24.0]mm (+1.5mm clear of shackle leg!)
    _add_box(bm_pl, (-0.0282, 0.0, body_off.z + hz + 0.0055), (0.0084, bd - 0.0032, 0.0110), mi=0)
    for ry in (-0.0095, 0.0095):
        add_cyl(bm_pl, (-0.0255, ry, body_off.z - hz - 0.0004), (-0.0255, ry, body_off.z + hz + 0.0004), 0.0024, 0.0024, 24, mi=1)
    bmesh.ops.bevel(bm_pl, geom=[e for e in bm_pl.edges if e.calc_length() > 0.0025], offset=0.00045, segments=2, affect="EDGES", clamp_overlap=True)
    plates = _bm_finish(col, "P28_CutawayLaminatedPlates", bm_pl, [mats["boron"], mats["cut"], mats["steel_core"]], smooth=True)
    plates.parent = root; set_crisp_cnc_normals(plates)

    bm_p = bmesh.new()
    _add_box(bm_p, (-0.0076, 0.0038, body_off.z - 0.006), (0.0074, 0.0160, 0.0330), mi=2)
    add_cyl(bm_p, (-0.0044, -0.0006, body_off.z - hz + 0.0022), (-0.0044, -0.0006, body_off.z + 0.0105), 0.0038, 0.0038, 28, mi=0)
    for i, kp_h in enumerate((0.0028, 0.0040, 0.0024, 0.0044, 0.0031)):
        zp, xc = body_off.z - hz + 0.0075 + i * 0.0052, -0.0024
        _add_box(bm_p, (-0.0038, 0.0072, zp - 0.0025), (0.0058, 0.0102, 0.0010), mi=2)
        add_cyl(bm_p, (xc, 0.0014, zp), (xc, 0.0014 + kp_h, zp), 0.00125, 0.00125, 18, mi=0)
        add_cyl(bm_p, (xc, 0.0018 + kp_h, zp), (xc, 0.0046 + kp_h, zp), 0.00125, 0.00125, 18, mi=0)
        y_sp0, y_sp1 = 0.0048 + kp_h, 0.0124
        h_pts = [Vector((xc + 0.00105 * math.cos(math.tau * 4.0 * k / 28.0), y_sp0 + (y_sp1 - y_sp0) * (k / 28.0), zp + 0.00105 * math.sin(math.tau * 4.0 * k / 28.0))) for k in range(29)]
        add_tube_path(bm_p, h_pts, 0.00026, segs=8, mi=1)
    pins = _bm_finish(col, "P28_CutawayBrassPins", bm_p, [mats["brass"], mats["bronze"], mats["brass_dark"]], smooth=True)
    pins.parent = root

    # Brushed hardened boron-steel 64-seg shackle + locking ball bearings (ZERO Vantablack OptiX Bevel NaN!)
    bm_s = bmesh.new()
    s_pts = [p + body_off for p in u_shackle_pts(0.034, 0.029, 0.0170, hz - 0.008, n_arc=48, cut_x=True)]
    add_tube_path(bm_s, s_pts, 0.0055, segs=64, mi=0)
    add_cyl(bm_s, (-0.0044, -0.0006, body_off.z + 0.0105), (-0.0044, -0.0006, body_off.z + 0.0205), 0.0052, 0.0052, 32, mi=1)
    for bx in (-0.0112, -0.0012):
        bmesh.ops.create_uvsphere(bm_s, u_segments=24, v_segments=16, radius=0.0030, matrix=Matrix.Translation((bx, 0.000, body_off.z + hz - 0.0055)))
    shk_balls = _bm_finish(col, "P28_CutawayShackleBalls", bm_s, [mats["shackle"], mats["cut"]], smooth=True)
    shk_balls.parent = root

    crater_cut = build_impact_crater_mesh(col, "P28_CutawayImpactCrater", mats, root, y_face=-hy)
    crater_cut.location = Vector((0.0, 0.0, body_off.z))
    for fr in (576, 749, 752, 756, 762, 932):
        sc = C.smoothstep(749.0, 762.0, float(fr))
        _kf(crater_cut, fr, scale=Vector((max(0.01, sc), max(0.01, sc), max(0.01, sc))))
    SA.set_fcurve_interp(crater_cut, "BEZIER", handle_type="AUTO_CLAMPED")

    # Dedicated 1.8W warm-neutral cutaway cavity fill light (visible_glossy=False, active f=576..935)
    cav_fill = _add_kelvin_light(col, "L_P28_CutawayCavityFill", "AREA", (0.24, -0.02, C.Z_LINE + 0.03), (0.0, -0.004, C.Z_LINE), energy=0.0, kelvin=4000.0, sx=0.24, sy=0.22, spread_deg=85.0, glossy=False, spec_fac=0.0, diff_fac=1.0)
    for fr_l, e_l in ((1, 0.0), (575, 0.0), (576, 1.8), (935, 1.8), (936, 0.0), (C.TOTAL_FRAMES, 0.0)):
        _kf(cav_fill.data, fr_l, energy=e_l)
    SA.set_fcurve_interp(cav_fill.data, "CONSTANT", data_paths=("energy",))
    SA.keyframe_visibility(cav_fill, [(576, 935)], total_frames=C.STACK_DROP_FRAME)

    # Multi-axis living steel pendulum swing recoil across f=750..932!
    for fr in sorted(set(range(748, 933, 3)) | {576, 749, 750, 754, 760, 932}):
        rx, ry, rz = C.boron_recoil_angles_deg(fr)
        _kf(root, fr, rotation_euler=Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ"))
    SA.set_fcurve_interp(root, "BEZIER", handle_type="AUTO_CLAMPED")

    cut_objs = [plates, pins, shk_balls]
    for ob in cut_objs:
        SA.keyframe_visibility(ob, [(C.EV["cutaway_start"], C.EV["cutaway_end"])], total_frames=C.STACK_DROP_FRAME)
    SA.keyframe_visibility(crater_cut, [(750, C.EV["cutaway_end"])], total_frames=C.STACK_DROP_FRAME)
    return {"root": root, "objs": cut_objs + [crater_cut], "crater": crater_cut, "cavity_fill": cav_fill}


def _build_progressive_deform_slug(col: Any, C: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    """High-res 9mm copper-lead slug: clean ogive at impact -> progressive pancake + 7 thick curled copper petals flush in crater!"""
    bm, nu, nv = bmesh.new(), 48, 22
    L, R = C.BULLET_LEN, C.BULLET_RAD
    rings = []
    for iv in range(nv):
        v = iv / float(nv - 1); y = -L * (1.0 - v)
        r = R * (0.90 + 0.10 * (v / 0.08)) if v < 0.08 else (R if v < 0.62 else R * max(0.03, math.sqrt(max(0.0, 1.0 - ((v - 0.62) / 0.38) ** 1.85))))
        rings.append([bm.verts.new((r * math.cos(math.tau * iu / nu), y, r * math.sin(math.tau * iu / nu))) for iu in range(nu)])
    cb, cf = bm.verts.new((0.0, -L, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for iv in range(nv - 1):
        mi = 1 if iv >= nv - 5 else 0
        for iu in range(nu):
            jn = (iu + 1) % nu
            f = bm.faces.new((rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][jn], rings[iv][jn]))
            f.material_index, f.smooth = mi, True
    for iu in range(nu):
        jn = (iu + 1) % nu
        bm.faces.new((cb, rings[0][jn], rings[0][iu])).material_index = 1
        bm.faces.new((cf, rings[-1][iu], rings[-1][jn])).material_index = 1
    slug = _bm_finish(col, "P28_DeformSlug", bm, [mats["copper"], mats["lead"]], smooth=True, loc=(0.0, C.Y_STOP, C.Z_LINE))
    sk_base = slug.shape_key_add(name="Basis", from_mix=False)
    sk_mid = slug.shape_key_add(name="SK_NoseFlatten", from_mix=False)
    sk_flat = slug.shape_key_add(name="SK_JacketPeelSplatter", from_mix=False)
    sk_mid.value = sk_flat.value = 0.0

    rng = random.Random(2842)
    ang_noise = [1.0 + 0.14 * math.sin(3.0 * a + 0.5) + 0.11 * math.cos(7.0 * a - 0.9) + 0.07 * math.sin(11.0 * a + 1.7) + rng.uniform(-0.04, 0.04) for iu in range(nu) for a in (math.tau * iu / nu,)]
    for vi, co in enumerate(sk_base.data):
        x, y, z = float(co.co.x), float(co.co.y), float(co.co.z)
        rad = math.hypot(x, z); ang = math.atan2(z, x)
        v = max(0.0, min(1.0, (y + L) / L))
        an = ang_noise[int((ang % math.tau) / math.tau * nu) % nu]
        r_m = rad * (1.0 + 0.72 * (v ** 1.35) * an) + (0.0014 * v * an if rad > 1e-4 else 0.0)
        y_m = -0.58 * L * (1.0 - v) ** 1.25 - 0.0004 * (1.0 - v)
        sk_mid.data[vi].co = Vector((r_m * math.cos(ang) if rad > 1e-5 else 0.0, min(-0.0002, y_m), r_m * math.sin(ang) if rad > 1e-5 else 0.0))
        r_f = (0.0015 + 0.0056 * (v ** 0.55) + 0.0010 * (1.0 - v)) * an if rad > 1e-5 else 0.0
        curl_y = -0.00135 * ((1.0 - v) ** 1.15) - 0.00045 * (v ** 1.8) * (0.6 + 0.4 * math.sin(5.0 * ang + 0.8))
        sk_flat.data[vi].co = Vector((r_f * math.cos(ang), min(-0.00012, curl_y), r_f * math.sin(ang)))

    peels: list[Any] = []
    for pi, pa in enumerate((0.22, 1.12, 2.04, 2.92, 3.84, 4.76, 5.62)):
        bmp = bmesh.new(); rr = random.Random(2850 + pi)
        plen, pw, n_s, n_w, rows = rr.uniform(0.0036, 0.0048), rr.uniform(0.0024, 0.0034), 10, 4, []
        curl_amp = rr.uniform(0.00105, 0.00140)
        for s in range(n_s):
            u = s / float(n_s - 1); rad_p = 0.0032 + plen * (u ** 0.82)
            yb_c = -0.00016 - curl_amp * math.sin(math.pi * (u ** 0.85)) - 0.00022 * u
            da_max = (0.5 * pw * (0.85 + 0.35 * math.sin(math.pi * u) - 0.40 * (u ** 2.2))) / max(0.0032, rad_p)
            rows.append([bmp.verts.new((rad_p * math.cos(pa + tw * da_max), yb_c - 0.00032 * (1.0 - tw * tw) * (1.0 - 0.45 * u), rad_p * math.sin(pa + tw * da_max))) for iw in range(n_w) for tw in (-1.0 + 2.0 * (iw / float(n_w - 1)),)])
        for s in range(n_s - 1):
            for iw in range(n_w - 1):
                f = bmp.faces.new((rows[s][iw], rows[s][iw + 1], rows[s + 1][iw + 1], rows[s + 1][iw])); f.smooth = True
        bmesh.ops.solidify(bmp, geom=list(bmp.faces), thickness=0.00135)
        bmesh.ops.recalc_face_normals(bmp, faces=list(bmp.faces))
        bmesh.ops.bevel(bmp, geom=[e for e in bmp.edges if e.calc_length() > 0.0008], offset=0.00020, segments=1, affect="EDGES", clamp_overlap=True)
        peels.append(_bm_finish(col, f"P28_CopperPeel_{pi:02d}", bmp, [mats["copper"]], smooth=True, loc=(0.0, C.Y_STOP, C.Z_LINE)))

    piv_w = Vector(C.HASP_PIVOT_WORLD)
    rel_face = Vector((0.0, C.Y_STOP, C.Z_LINE)) - piv_w
    kfs = sorted({1, 747, 1071} | set(range(748, 766, 1)) | set(range(768, 933, 4)) | {932} | set(range(1072, 1084, 1)) | set(range(1086, 1117, 3)) | {1116})
    for fr in kfs:
        p = C.pancake_progress_at(fr)
        sk_mid.value = C.smoothstep(0.0, 0.55, p) * (1.0 - 0.85 * C.smoothstep(0.45, 1.0, p))
        sk_flat.value = C.smoothstep(0.32, 1.0, p)
        sk_mid.keyframe_insert("value", frame=fr); sk_flat.keyframe_insert("value", frame=fr)
        rx, ry, rz = C.boron_recoil_angles_deg(fr)
        rot_r = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
        loc_r = piv_w + (rot_r.to_matrix() @ rel_face)
        _kf(slug, fr, location=loc_r, rotation_euler=rot_r)
        peel_s = C.smoothstep(0.30, 1.0, p)
        for pi, pob in enumerate(peels):
            sc = max(0.01, peel_s * (0.92 + 0.14 * ((pi % 3) / 2.0)))
            _kf(pob, fr, location=loc_r, rotation_euler=rot_r, scale=Vector((sc, sc, sc)))
    SA.set_fcurve_interp([sk_mid.id_data, slug] + peels, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(slug, [(748, 932), (1072, 1116)], total_frames=C.STACK_DROP_FRAME)
    for pob in peels: SA.keyframe_visibility(pob, [(751, 932), (1074, 1116)], total_frames=C.STACK_DROP_FRAME)
    return slug, peels


def build_pancake_and_sparks(col: Any, C: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Progressive deforming 9mm slug, curled peels, shrapnel, hot sparks + slow-mo falling splat chunks & curling smoke."""
    slug, peels = _build_progressive_deform_slug(col, C, mats)
    shrap_cut = build_shatter_debris_burst(col, "P28_CopperShrapCut", (0.0, C.Y_STOP - 0.002, C.Z_LINE), 22, mat=mats["copper"], f_impact=C.EV["shrapnel_spray"] - 2, f_end=932, vel_dir=(0.22, -0.42, 0.12), spread=1.25, size_range=(0.0018, 0.0062), seed=2808)
    shrap_stop = build_shatter_debris_burst(col, "P28_CopperShrapStop", (0.0, C.Y_STOP - 0.002, C.Z_LINE), 20, mat=mats["copper"], f_impact=C.EV["bullet_stop"], f_end=1116, vel_dir=(0.18, -0.48, 0.15), spread=1.25, size_range=(0.0018, 0.0062), seed=2809)
    post_fx = build_post_impact_splat_chunks_and_smoke(col, C, mats)

    m_spk = make_emit_mat("Mat_P28_ImpactSpark", (1.0, 0.64, 0.14), 20.0)
    sparks: list[Any] = []
    for tag, f0, f1, cnt, orig, y_bias, sd in (
        ("Brass", C.EV["brass_lock_hit"], 172, 24, (0.0, -0.011, C.Z_LINE), 0.35, 2805),
        ("Cut", C.EV["shrapnel_spray"] - 2, 860, 22, (0.0, C.Y_STOP - 0.002, C.Z_LINE), -0.45, 2811),
        ("Stop", C.EV["bullet_stop"], 1116, 22, (0.0, C.Y_STOP - 0.002, C.Z_LINE), -0.48, 2822),
    ):
        rr, p0 = random.Random(sd), Vector(orig)
        clusters = (0.35, 1.85, 3.65, 5.20)
        for i in range(cnt):
            bms = bmesh.new(); lh, rm = rr.uniform(0.0028, 0.0082), rr.uniform(0.00018, 0.00030)
            vt, vb = bms.verts.new((0, 0, lh)), bms.verts.new((0, 0, -lh))
            rg = [bms.verts.new((rm * math.cos(math.tau * k / 6), rm * math.sin(math.tau * k / 6), 0.0)) for k in range(6)]
            for k in range(6): bms.faces.new((rg[k], rg[(k + 1) % 6], vt)); bms.faces.new((rg[(k + 1) % 6], rg[k], vb))
            ob = _bm_finish(col, f"P28_Spark_{tag}_{i:02d}", bms, [m_spk], smooth=False, loc=p0)
            ob.visible_shadow = False; ob.rotation_mode = "QUATERNION"
            ang = (rr.choice(clusters) + rr.gauss(0.0, 0.38)) if rr.random() < 0.70 else rr.uniform(0.0, math.tau)
            spd = rr.uniform(0.85, 2.65)
            vel = Vector((math.cos(ang), y_bias * rr.uniform(0.45, 1.15), math.sin(ang))).normalized() * spd
            f_st = min(f1 - 4, f0 + (0 if i < 12 else rr.choice((1, 1, 2, 3))))
            p_start = p0 + vel.normalized() * rr.uniform(0.0045, 0.0155) + Vector((rr.uniform(-0.004, 0.004), rr.uniform(-0.002, 0.002), rr.uniform(-0.004, 0.004)))
            life = rr.randint(14, max(18, min(48, f1 - f_st))); f_end_s = min(f1, f_st + life)
            for fr in sorted(set(range(f_st, f_end_s + 1, 3)) | {f_st, f_end_s}):
                dt = (fr - f_st) / 60.0; pos = p_start + vel * dt + Vector((0.0, 0.0, -4.2 * dt * dt))
                vc = vel + Vector((0.0, 0.0, -8.4 * dt)); sc = max(0.12, 1.0 - (fr - f_st) / float(life))
                _kf(ob, fr, location=pos, rotation_quaternion=Vector((0, 0, 1)).rotation_difference(vc.normalized()), scale=Vector((sc, sc, sc * 1.15)))
            SA.keyframe_visibility(ob, [(f_st, f_end_s)], total_frames=C.STACK_DROP_FRAME); sparks.append(ob)
    return {"pancake": slug, "peels": peels, "shrapnel": shrap_cut + shrap_stop, "sparks": sparks, **post_fx}
