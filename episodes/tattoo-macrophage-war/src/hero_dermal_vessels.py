"""
hero_dermal_vessels.py — V3 Realistic Dermal Microcirculation on the Stage-1 Cutaway Face.
Seeded vessel tree: paired small artery + small vein at the hypodermis boundary → 8 ascending
arteriole/venule pairs → Murray-law branches → one capillary loop per dermal papilla (following
`_papilla_z`), tapered per-point radius + organic wobble, half-relief seated on `Y ≈ NEEDLE_Y`,
open lumen cut-end rings (round thick artery / oval thin vein), 192 Follow-Path RBCs, 72 bpm
arterial pulse and a needle-avoidance bend shape key keyed to `C.needle_z_at(f)` (<= 330 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Callable, Sequence

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as sa  # noqa: E402
import tmw_contract as C  # noqa: E402

STAGE1_VIS: list[tuple[int, int]] = [(1, 600), (1717, C.TOTAL_FRAMES)]
CUT_Y, MM = float(C.SKIN_CUT_Y), 0.001
Z_ART, Z_VEIN, VEIN_ZSCALE = 0.012, 0.0215, 0.76
SITES_X = (-0.225, -0.120, -0.078, -0.040, 0.040, 0.082, 0.125, 0.226)
LUMEN_PAIRS = ((-0.160, 0.052), (0.058, 0.040), (0.158, 0.030))
RBC_PER_ROUTE, RBC_R = 12, 0.00105
PULSE_HZ = 72.0 / 60.0
P3 = tuple[float, float, float]          # (x, z, radius_m) anchor in the cut plane
P4 = tuple[float, float, float, float]   # (x, y, z, radius_m) dense world point


def _mat(mats: dict[str, Any], *keys: str) -> Any:
    return next((mats[k] for k in keys if mats.get(k) is not None), None)


def _seat_y(r: float) -> float:
    """Half-relief seat: thin vessels float just in front of the cut face (~NEEDLE_Y), thick ones half-embed."""
    return CUT_Y - 0.0012 - 0.5 * r


def _catmull(anchors: Sequence[P3], sub: int = 7) -> list[P3]:
    """Uniform Catmull-Rom densify (x, z, r) so tubes & RBC paths share the exact same centreline."""
    pts = [anchors[0], *anchors, anchors[-1]]
    out: list[P3] = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(sub):
            t = s / sub
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in range(3)))  # type: ignore[arg-type]
    out.append(anchors[-1])
    return out


def _dense(anchors: Sequence[P3], seed: int, amp: float, sub: int = 7) -> list[P4]:
    """Densify + organic low-frequency wobble (pinned endpoints keep junctions watertight)."""
    pts, ph = _catmull(anchors, sub), random.Random(seed).uniform(0.0, math.tau)
    n = max(1, len(pts) - 1)
    out: list[P4] = []
    for i, (x, z, r) in enumerate(pts):
        pin = math.sin(math.pi * i / n)
        dx = amp * pin * (math.sin(0.61 * i + ph) + 0.4 * math.sin(1.73 * i - 2.0 * ph))
        dz = amp * pin * 0.7 * math.cos(0.47 * i + 1.3 * ph)
        out.append((x + dx, _seat_y(r) + 0.00015 * pin * math.sin(0.9 * i + ph), z + dz, r))
    return out


def _murray(r_parent: float, r_branch: float) -> float:
    """Murray's law: r_p³ = r_c³ + r_b³ → continuing trunk radius after a side branch leaves."""
    return max(r_parent ** 3 - r_branch ** 3, (0.6 * r_parent) ** 3) ** (1.0 / 3.0)


def _curve_obj(name: str, mat_list: Sequence[Any], splines: Sequence[tuple[list[P4], int]], col: Any, root: Any,
               z_scale: float = 1.0, bevel_res: int = 4, use_path: bool = False) -> Any:
    """POLY-spline tube curve; `bevel_depth = 1 mm` × per-point radius (in mm) so the pulse keys one scalar."""
    cdata = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cdata.dimensions, cdata.bevel_resolution, cdata.resolution_u = "3D", int(bevel_res), 1
    cdata.bevel_depth = 0.0 if use_path else MM
    cdata.use_fill_caps = not use_path
    cdata.use_path = use_path
    for m in mat_list:
        if m is not None: cdata.materials.append(m)
    for pts, mi in splines:
        spl = cdata.splines.new("POLY"); spl.points.add(len(pts) - 1)
        spl.material_index = int(mi) if mi < len(cdata.materials) else 0
        for idx, (x, y, z, r) in enumerate(pts):
            spl.points[idx].co = (float(x), float(y), float(z) / z_scale, 1.0)
            spl.points[idx].radius = float(r / MM)
    obj = bpy.data.objects.new(name, cdata)
    obj.parent, obj.scale, obj.visible_shadow = root, Vector((1.0, 1.0, z_scale)), not use_path
    col.objects.link(obj)
    return obj


# ── Vessel tree layout (pure geometry) ─────────────────────────────────────

def _layout(papilla_fn: Callable[[float, float], float]) -> dict[str, Any]:
    rng = random.Random(4096)
    art_a: list[P3] = []; vein_a: list[P3] = []
    r_art = 2.8 * MM
    for x in (-0.258, *SITES_X, 0.258):
        r_vein = sa.lerp(3.2 * MM, 2.8 * MM, (x + 0.258) / 0.516)   # drains leftward: widest at the exit
        art_a.append((x, Z_ART + 0.0012 * math.sin(31.0 * x), r_art)); vein_a.append((x + 0.004, Z_VEIN + 0.0010 * math.cos(27.0 * x), r_vein))
        if x in SITES_X: r_art = _murray(r_art, 1.15 * MM)   # effective Murray share (plexus keeps feeding onward)
    trunk = {"artery": _dense(art_a, 11, 0.0010, 9), "vein": _dense(list(reversed(vein_a)), 12, 0.0010, 9)}
    sites = []
    for i, xs in enumerate(SITES_X):
        w = [rng.uniform(-0.0035, 0.0035) for _ in range(4)]
        xv = xs + 0.0080
        art = _dense([(xs, Z_ART, 1.70 * MM), (xs + w[0], 0.045, 1.60 * MM), (xs - w[1], 0.080, 1.50 * MM), (xs, 0.116, 1.40 * MM)], 100 + i, 0.0012)
        ven = _dense([(xv, 0.118, 1.80 * MM), (xv + w[2], 0.080, 1.95 * MM), (xv - w[3], 0.045, 2.10 * MM), (xv, Z_VEIN, 2.20 * MM)], 200 + i, 0.0012)
        rb = 1.40 * MM / 2.0 ** (1.0 / 3.0)
        loops = []
        for side in (0, 1):
            lr, sgn = random.Random(9000 + 17 * i + side), (-1.0 if side == 0 else 1.0)
            width, lean, rs = lr.uniform(0.0022, 0.0034), lr.uniform(-0.0045, 0.0045), lr.uniform(0.85, 1.30)
            xa = xs + sgn * lr.uniform(0.010, 0.016) - (width if side == 0 else 0.0)
            xd, xm, z0 = xa + width, xa + 0.5 * width, lr.uniform(0.130, 0.140)
            zt = papilla_fn(xm, C.NEEDLE_Y) - lr.uniform(0.0045, 0.013)
            zm, ra, rv, sd = z0 + lr.uniform(0.45, 0.7) * (zt - z0), 0.72 * MM * rs, 0.82 * MM * rs, 400 + 2 * i + side
            a_br = _dense([(xs, 0.116, 1.40 * MM), (xs + 0.55 * (xa - xs), 0.5 * (0.116 + z0), 1.25 * MM), (xa, z0, rb)], 300 + 2 * i + side, 0.0005, 5)
            cap_a = _dense([(xa, z0, 1.10 * ra), (xa + 0.3 * lean - lr.uniform(0.0, 0.0012), zm, ra), (xa + 0.8 * lean - 0.0007, zt - 0.0032, 0.95 * ra),
                            (xm + lean, zt, 0.92 * ra)], sd, 0.0008, 7)
            cap_v = _dense([(xm + lean, zt, 0.92 * ra), (xd + 0.8 * lean + 0.0008, zt - 0.0030, rv), (xd + 0.3 * lean + lr.uniform(0.0, 0.0014), zm, 1.05 * rv),
                            (xd, z0, 1.15 * rv)], sd + 100, 0.0008, 7)
            twig = None
            if lr.random() < 0.45:   # seeded anastomosis bridge / bulge (non-identical loops)
                pa, pv = cap_a[len(cap_a) * 2 // 5], cap_v[len(cap_v) * 3 // 5]
                twig = _dense([(pa[0], pa[2], 0.6 * ra), (xm + 0.5 * lean + sgn * lr.uniform(0.002, 0.006), 0.5 * (pa[2] + pv[2]) - 0.002, 0.5 * ra),
                               (pv[0], pv[2], 0.6 * rv)], sd + 200, 0.0006, 6)
            v_br = _dense([(xd, z0, 1.40 * MM), (xd + 0.5 * (xv - xd), 0.5 * (0.118 + z0), 1.60 * MM), (xv, 0.118, 1.80 * MM)], 600 + 2 * i + side, 0.0005, 5)
            loops.append({"a_br": a_br, "cap_a": cap_a, "cap_v": cap_v, "v_br": v_br, "twig": twig})
        sites.append({"x": xs, "art": art, "ven": ven, "loops": loops})
    return {"trunk": trunk, "sites": sites}


def _bend_dx(x: float, z: float) -> float:
    """Needle-avoidance displacement: vessels near the needle path (X≈NEEDLE_X) bow sideways away from it."""
    dx = x - C.NEEDLE_X
    return math.copysign(0.0065, dx if abs(dx) > 1e-6 else 1.0) * math.exp(-(dx * dx) / (0.034 ** 2)) * math.exp(-((z - 0.122) ** 2) / (0.045 ** 2))


def _needle_depth(f: float) -> float:
    return sa.clamp((C.PEN_NOZZLE_TIP_Z - C.needle_z_at(f)) / (C.PEN_NOZZLE_TIP_Z - C.NEEDLE_PUNCH_Z), 0.0, 1.0)


def _add_needle_bend(objs: Sequence[Any]) -> None:
    """`Needle_Bend` shape key (nearest vessels sway away) keyed to `needle_z_at(f)` through Beat 1."""
    frames = sorted(set(range(1, 243, 2)) | {1, 52, 78, 192, 242, 300, 600, 1717, C.TOTAL_FRAMES})
    for obj in objs:
        obj.shape_key_add(name="Basis", from_mix=False)
        kb = obj.shape_key_add(name="Needle_Bend", from_mix=False)
        zs = obj.scale.z
        k = 0
        for spl in obj.data.splines:
            for p in spl.points:
                x, y, z = p.co[0], p.co[1], p.co[2] * zs
                kb.data[k].co = Vector((x + _bend_dx(x, z), y, p.co[2])); k += 1
        for fr in frames:
            kb.value = float(_needle_depth(fr)); kb.keyframe_insert("value", frame=fr)


def _key_pulse(obj: Any, amp: float) -> None:
    """72 bpm systolic pulse on `bevel_depth` (sharp upstroke, slow diastolic decay)."""
    cd = obj.data
    for fr in sorted(set(range(1, 601, 4)) | set(range(1717, C.TOTAL_FRAMES + 1, 4)) | {600, C.TOTAL_FRAMES}):
        ph = (fr / float(C.FPS) * PULSE_HZ) % 1.0
        wave = math.exp(-((ph - 0.12) ** 2) / 0.006) + 0.35 * math.exp(-((ph - 0.42) ** 2) / 0.010)
        cd.bevel_depth = MM * (1.0 + amp * (2.0 * min(1.0, wave) - 0.7))
        cd.keyframe_insert("bevel_depth", frame=fr)


# ── Lumen cut-end cross-sections (open rings on the cut plane) ─────────────

def _ring_tube(bm: Any, cx: float, cz: float, y0: float, ro: tuple[float, float], ri: tuple[float, float], mi: int, segs: int = 32) -> None:
    depth = (CUT_Y + 0.0015) - y0
    def ring(rx: float, rz: float, y: float) -> list[Any]:
        return [bm.verts.new((cx + rx * math.cos(math.tau * j / segs), y, cz + rz * math.sin(math.tau * j / segs))) for j in range(segs)]
    of, ob, inf, inb = ring(*ro, y0), ring(*ro, y0 + depth), ring(*ri, y0), ring(*ri, y0 + depth)
    for j in range(segs):
        jn = (j + 1) % segs
        for quad in ((of[j], inf[j], inf[jn], of[jn]), (of[j], of[jn], ob[jn], ob[j]), (inf[j], inb[j], inb[jn], inf[jn])):
            bm.faces.new(quad).material_index = mi


def _disc(bm: Any, cx: float, cz: float, y: float, rx: float, rz: float, mi: int, segs: int = 32) -> None:
    c = bm.verts.new((cx, y, cz))
    rim = [bm.verts.new((cx + rx * math.cos(math.tau * j / segs), y, cz + rz * math.sin(math.tau * j / segs))) for j in range(segs)]
    for j in range(segs):
        bm.faces.new((c, rim[j], rim[(j + 1) % segs])).material_index = mi


def _build_lumen_rings(col: Any, mats: dict[str, Any], root: Any) -> Any:
    """Paired transverse cut ends: round thick 3-layer artery (adventitia/media/intima) vs collapsed thin oval vein."""
    bm, y0 = bmesh.new(), CUT_Y - 0.0016
    for k, (x, z) in enumerate(LUMEN_PAIRS):
        s = 1.0 - 0.12 * k
        _ring_tube(bm, x, z, y0, (2.3 * MM * s, 2.3 * MM * s), (1.9 * MM * s, 1.9 * MM * s), 0)            # adventitia
        _ring_tube(bm, x, z, y0 - 0.0001, (1.9 * MM * s, 1.9 * MM * s), (1.15 * MM * s, 1.15 * MM * s), 1)  # thick media
        _ring_tube(bm, x, z, y0 - 0.0002, (1.15 * MM * s, 1.15 * MM * s), (0.95 * MM * s, 0.95 * MM * s), 0)  # intima
        _disc(bm, x, z, y0 + 0.0007, 0.96 * MM * s, 0.96 * MM * s, 2)
        vx, vz = x + 0.0068 * s, z + 0.0004
        _ring_tube(bm, vx, vz, y0, (3.0 * MM * s, 1.55 * MM * s), (2.65 * MM * s, 1.18 * MM * s), 0)       # thin oval wall
        _disc(bm, vx, vz, y0 + 0.0009, 2.66 * MM * s, 1.19 * MM * s, 3)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("TMW_Vessel_LumenRings_Mesh")
    for m in (_mat(mats, "vessel_intima", "dermis_cut_face"), _mat(mats, "vessel_media", "vessel_small_artery", "dermis_cut_face"),
              _mat(mats, "blood_arterial", "vessel_small_artery"), _mat(mats, "blood_venous", "vessel_small_vein")):
        if m is not None: mesh.materials.append(m)   # BEFORE bm.to_mesh (Blender 5.3 rule)
    bm.to_mesh(mesh); bm.free()
    for poly in mesh.polygons: poly.use_smooth = abs(poly.normal.y) < 0.9
    obj = bpy.data.objects.new("TMW_Vessel_LumenRings", mesh)
    obj.parent = root
    col.objects.link(obj)
    return obj


# ── Red blood cells (Follow-Path on hidden circuit routes, Cycles F-modifier) ─

def _rbc_mesh(mat: Any) -> Any:
    """Evans–Fung biconcave disc (radius `RBC_R`, local +Z = disc axis)."""
    bm, segs, nr = bmesh.new(), 14, 5
    def half_t(u: float) -> float:
        return RBC_R * math.sqrt(max(0.0, 1.0 - u * u)) * (0.12 + 2.0 * u * u - 4.49 * u ** 4 * 0.62)
    top, bot = [bm.verts.new((0.0, 0.0, half_t(0.0)))], [bm.verts.new((0.0, 0.0, -half_t(0.0)))]
    rings_t, rings_b = [], []
    for k in range(1, nr + 1):
        u = k / nr
        rt = [bm.verts.new((u * RBC_R * math.cos(math.tau * j / segs), u * RBC_R * math.sin(math.tau * j / segs), max(0.0, half_t(u)))) for j in range(segs)]
        rings_t.append(rt)
        rings_b.append(rt if k == nr else [bm.verts.new((v.co.x, v.co.y, -v.co.z)) for v in rt])
    for c, rings, flip in ((top[0], rings_t, False), (bot[0], rings_b, True)):
        for j in range(segs):
            jn = (j + 1) % segs
            f = (c, rings[0][j], rings[0][jn]); bm.faces.new(tuple(reversed(f)) if flip else f)
            for k in range(nr - 1):
                q = (rings[k][j], rings[k + 1][j], rings[k + 1][jn], rings[k][jn]); bm.faces.new(tuple(reversed(q)) if flip else q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("TMW_RBC_Mesh")
    if mat is not None: mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free()
    for poly in mesh.polygons: poly.use_smooth = True
    return mesh


def _cycle_offset(rbc: Any, con: Any, phase: float, period: float) -> None:
    dp = f'constraints["{con.name}"].offset_factor'
    f0 = 1.0 - phase * period
    for fr, val in ((f0, 0.0), (f0 + period, 1.0)):
        con.offset_factor = val; rbc.keyframe_insert(data_path=dp, frame=fr)
    ad = rbc.animation_data
    for fc in sa.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if fc.data_path == dp:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            fc.modifiers.new(type="CYCLES")


def _build_rbcs(col: Any, mats: dict[str, Any], root: Any, lay: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    mesh, rng = _rbc_mesh(_mat(mats, "rbc", "vessel_arteriole")), random.Random(7272)
    routes, cells = [], []
    art, vein = lay["trunk"]["artery"], lay["trunk"]["vein"]
    for s in lay["sites"]:
        for lp in s["loops"]:
            pts = [p for p in art if p[0] < s["x"]] + s["art"] + lp["a_br"][1:] + lp["cap_a"][1:] + lp["cap_v"][1:] + lp["v_br"][1:] + s["ven"][1:] \
                + [p for p in vein if p[0] < s["x"]]
            pts = [(x, y - 0.85 * r, z, r) for x, y, z, r in pts]   # ride right behind/grazing front glassy wall for clear visibility
            rt = _curve_obj(f"TMW_Vessel_RBCRoute_{len(routes):02d}", [], [(pts, 0)], col, root, use_path=True)
            # route: un-bevelled path (renders nothing) kept render-visible so the depsgraph always evaluates it
            routes.append(rt)
            period = rng.uniform(560.0, 760.0)
            for k in range(RBC_PER_ROUTE):
                rbc = bpy.data.objects.new(f"TMW_Vessel_RBC_{len(cells):03d}", mesh)
                col.objects.link(rbc)
                con = rbc.constraints.new("FOLLOW_PATH")
                con.target, con.use_fixed_location, con.use_curve_follow = rt, True, False
                rbc.rotation_euler = (math.radians(90.0 + rng.uniform(-28.0, 28.0)), rng.uniform(-0.4, 0.4), rng.uniform(0.0, math.tau))  # face-on to camera
                _cycle_offset(rbc, con, (k + rng.uniform(0.0, 0.6)) / RBC_PER_ROUTE, period)
                sa.keyframe_visibility(rbc, STAGE1_VIS, C.TOTAL_FRAMES)
                cells.append(rbc)
    return routes, cells


def build_dermal_vessels(col: Any, mats: dict[str, Any], root: Any, papilla_fn: Callable[[float, float], float]) -> dict[str, Any]:
    """Build the 5-tier V3 dermal microcirculation (Stage-1 visibility windows identical to V2 capillaries)."""
    lay = _layout(papilla_fn)
    art = _curve_obj("TMW_Vessel_SmallArtery", [_mat(mats, "vessel_small_artery")], [(lay["trunk"]["artery"], 0)], col, root, bevel_res=6)
    vein = _curve_obj("TMW_Vessel_SmallVein", [_mat(mats, "vessel_small_vein")], [(lay["trunk"]["vein"], 0)], col, root, z_scale=VEIN_ZSCALE, bevel_res=6)
    S = lay["sites"]
    arterioles = _curve_obj("TMW_Vessel_Arterioles", [_mat(mats, "vessel_arteriole")],
                            [(s["art"], 0) for s in S] + [(lp["a_br"], 0) for s in S for lp in s["loops"]], col, root)
    caps = _curve_obj("TMW_Vessel_Capillaries", [_mat(mats, "vessel_capillary_art"), _mat(mats, "vessel_capillary_ven")],
                      [(lp[k], mi) for s in S for lp in s["loops"] for k, mi in (("cap_a", 0), ("cap_v", 1))]
                      + [(lp["twig"], 0) for s in S for lp in s["loops"] if lp["twig"]], col, root, bevel_res=4)
    venules = _curve_obj("TMW_Vessel_Venules", [_mat(mats, "vessel_venule")],
                         [(s["ven"], 0) for s in S] + [(lp["v_br"], 0) for s in S for lp in s["loops"]], col, root)
    core_spl = [(s["art"], 0) for s in S] + [(s["ven"], 1) for s in S] + [(lp[k], mi) for s in S for lp in s["loops"]
                for k, mi in (("a_br", 0), ("cap_a", 0), ("cap_v", 1), ("v_br", 1))]
    core = _curve_obj("TMW_Vessel_BloodCore", [_mat(mats, "blood_arterial"), _mat(mats, "blood_venous")],
                      [([(x, y + 0.45 * r, z, 0.5 * r) for x, y, z, r in pts], mi) for pts, mi in core_spl], col, root, bevel_res=3)
    _key_pulse(art, 0.04); _key_pulse(arterioles, 0.02)
    rings = _build_lumen_rings(col, mats, root)
    routes, rbcs = _build_rbcs(col, mats, root, lay)
    _add_needle_bend([arterioles, caps, venules, core, *routes])
    for obj in (art, vein, arterioles, caps, venules, core, rings): sa.keyframe_visibility(obj, STAGE1_VIS, C.TOTAL_FRAMES)
    return {"vessel_small_artery": art, "vessel_small_vein": vein, "vessel_arterioles": arterioles, "vessel_capillaries": caps,
            "vessel_venules": venules, "vessel_blood_core": core, "vessel_lumen_rings": rings, "vessel_rbc_routes": routes, "vessel_rbcs": rbcs}
