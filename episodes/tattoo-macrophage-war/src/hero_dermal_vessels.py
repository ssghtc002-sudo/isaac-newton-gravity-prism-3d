"""
hero_dermal_vessels.py — V4 "Anatomical Atlas" Dermal Microcirculation on the Stage-1 Cutaway Face.
Geometry comes from `hero_vessel_trees` (zero-bpy): deep plexus where a red artery and a blue vein intertwine
(helical crossing), 8 alternating arterial (red) / venous (blue) fractal trees (trunk → 4 Murray generations →
0.25–0.4 mm capillary twigs under the papillae) + tight hairpin loops on a subset of arterial terminals.
This module turns it into POLY-spline tube curves (half-relief on the cut face), open lumen cut-end rings,
192 Follow-Path RBCs (scarlet arterial / dark venous), a 72 bpm arterial pulse on `bevel_depth` and the
`Needle_Bend` avoidance shape key keyed to `C.needle_z_at(f)` (<= 330 lines).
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

import hero_vessel_trees as VT  # noqa: E402
import studio_animation as sa  # noqa: E402
import tmw_contract as C  # noqa: E402

STAGE1_VIS: list[tuple[int, int]] = [(1, 600), (1717, C.TOTAL_FRAMES)]
CUT_Y, MM = float(C.SKIN_CUT_Y), 0.001
VEIN_ZSCALE = 0.86
RBC_PER_ROUTE, RBC_R = 12, 0.00105
PULSE_HZ = 72.0 / 60.0
CAP_GEN = 3            # generations >= CAP_GEN render as capillary twigs
CORE_GEN = 1           # generations <= CORE_GEN get a darker blood core
P4 = tuple[float, float, float, float]   # (x, y, z, radius_m) dense local point


def _mat(mats: dict[str, Any], *keys: str) -> Any:
    return next((mats[k] for k in keys if mats.get(k) is not None), None)


def _curve_obj(name: str, mat_list: Sequence[Any], splines: Sequence[tuple[list[P4], int]], col: Any, root: Any,
               z_scale: float = 1.0, bevel_res: int = 3, use_path: bool = False) -> Any:
    """POLY-spline tube curve; `bevel_depth = 1 mm` × per-point radius (in mm) so the pulse keys one scalar."""
    cdata = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cdata.dimensions, cdata.bevel_resolution, cdata.resolution_u = "3D", int(bevel_res), 1
    cdata.bevel_depth = 0.0 if use_path else MM
    cdata.use_fill_caps = not use_path
    cdata.use_path = use_path
    for m in mat_list:
        if m is not None: cdata.materials.append(m)
    for pts, mi in splines:
        if len(pts) < 2:
            continue
        spl = cdata.splines.new("POLY"); spl.points.add(len(pts) - 1)
        spl.material_index = int(mi) if mi < len(cdata.materials) else 0
        for idx, (x, y, z, r) in enumerate(pts):
            spl.points[idx].co = (float(x), float(y), float(z) / z_scale, 1.0)
            spl.points[idx].radius = float(r / MM)
    obj = bpy.data.objects.new(name, cdata)
    obj.parent, obj.scale, obj.visible_shadow = root, Vector((1.0, 1.0, z_scale)), not use_path
    col.objects.link(obj)
    return obj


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


def _build_lumen_rings(col: Any, mats: dict[str, Any], root: Any, sites: Sequence[tuple[float, float]]) -> Any:
    """Paired transverse cut ends: round thick 3-layer artery (adventitia/media/intima) vs collapsed thin oval vein."""
    bm, y0 = bmesh.new(), CUT_Y - 0.0016
    for k, (x, z) in enumerate(sites):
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

def _rbc_mesh(name: str, mat: Any) -> Any:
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
    mesh = bpy.data.meshes.new(name)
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
    """Scarlet RBCs ride up arterial plexus → trunk → gen-1; dark RBCs ride venous gen-1 → trunk → plexus.
    Route ends dive behind the opaque cut face, so the Follow-Path wrap-around is never on camera."""
    meshes = {"art": _rbc_mesh("TMW_RBC_Mesh", _mat(mats, "rbc", "vessel_arteriole")),
              "ven": _rbc_mesh("TMW_RBC_Venous_Mesh", _mat(mats, "rbc_venous", "rbc", "vessel_venule"))}
    rng, routes, cells = random.Random(7272), [], []
    for rd in lay["routes"]:
        rt = _curve_obj(f"TMW_Vessel_RBCRoute_{len(routes):02d}", [], [(rd["pts"], 0)], col, root, use_path=True)
        # route: un-bevelled path (renders nothing) kept render-visible so the depsgraph always evaluates it
        routes.append(rt)
        period = rng.uniform(420.0, 600.0) if rd["kind"] == "art" else rng.uniform(560.0, 760.0)
        scl = sa.clamp(0.70 * rd["r_min"] / RBC_R, 0.5, 1.0)   # always fits inside the narrowest lumen on the route
        for k in range(RBC_PER_ROUTE):
            rbc = bpy.data.objects.new(f"TMW_Vessel_RBC_{len(cells):03d}", meshes[rd["kind"]])
            col.objects.link(rbc)
            con = rbc.constraints.new("FOLLOW_PATH")
            con.target, con.use_fixed_location, con.use_curve_follow = rt, True, False
            rbc.rotation_euler = (math.radians(90.0 + rng.uniform(-28.0, 28.0)), rng.uniform(-0.4, 0.4), rng.uniform(0.0, math.tau))  # face-on to camera
            rbc.scale = Vector((scl, scl, scl))
            _cycle_offset(rbc, con, (k + rng.uniform(0.0, 0.6)) / RBC_PER_ROUTE, period)
            sa.keyframe_visibility(rbc, STAGE1_VIS, C.TOTAL_FRAMES)
            cells.append(rbc)
    return routes, cells


# ── Tree → curve-object grouping ────────────────────────────────────────────

def _group_splines(lay: dict[str, Any]) -> dict[str, list[tuple[list[P4], int]]]:
    """Split segments by kind & generation: arterioles / venules (gen < CAP_GEN), capillary twigs + hairpins, blood core."""
    g: dict[str, list[tuple[list[P4], int]]] = {"arterioles": [], "venules": [], "caps": [], "core": []}
    for t in lay["trees"]:
        art = t["kind"] == "art"
        for s in t["segs"]:
            if s["gen"] >= CAP_GEN:
                g["caps"].append((s["pts"], 0 if art else 1))
            else:
                g["arterioles" if art else "venules"].append((s["pts"], 0))
            if s["gen"] <= CORE_GEN:
                g["core"].append(([(x, y + 0.45 * r, z, 0.5 * r) for x, y, z, r in s["pts"]], 0 if art else 1))
        for h in t["hairpins"]:
            g["caps"] += [(h["cap_a"], 0), (h["cap_v"], 1)]
    return g


def build_dermal_vessels(col: Any, mats: dict[str, Any], root: Any, papilla_fn: Callable[[float, float], float]) -> dict[str, Any]:
    """Build the V4 atlas dermal microcirculation (Stage-1 visibility windows identical to V2/V3)."""
    lay = VT.build_layout(papilla_fn)
    pl = lay["plexus"]
    art = _curve_obj("TMW_Vessel_SmallArtery", [_mat(mats, "vessel_small_artery")], [(pl["artery"], 0)], col, root, bevel_res=4)
    vein = _curve_obj("TMW_Vessel_SmallVein", [_mat(mats, "vessel_small_vein")], [(list(reversed(pl["vein"])), 0)], col, root,
                      z_scale=VEIN_ZSCALE, bevel_res=4)
    g = _group_splines(lay)
    arterioles = _curve_obj("TMW_Vessel_Arterioles", [_mat(mats, "vessel_arteriole")], g["arterioles"], col, root, bevel_res=4)
    venules = _curve_obj("TMW_Vessel_Venules", [_mat(mats, "vessel_venule")], g["venules"], col, root, bevel_res=4)
    caps = _curve_obj("TMW_Vessel_Capillaries", [_mat(mats, "vessel_capillary_art"), _mat(mats, "vessel_capillary_ven")],
                      g["caps"], col, root, bevel_res=3)
    core = _curve_obj("TMW_Vessel_BloodCore", [_mat(mats, "blood_arterial"), _mat(mats, "blood_venous")], g["core"], col, root, bevel_res=3)
    _key_pulse(art, 0.04); _key_pulse(arterioles, 0.02)
    rings = _build_lumen_rings(col, mats, root, lay["lumens"])
    routes, rbcs = _build_rbcs(col, mats, root, lay)
    _add_needle_bend([arterioles, caps, venules, core, *routes])
    for obj in (art, vein, arterioles, caps, venules, core, rings): sa.keyframe_visibility(obj, STAGE1_VIS, C.TOTAL_FRAMES)
    return {"vessel_small_artery": art, "vessel_small_vein": vein, "vessel_arterioles": arterioles, "vessel_capillaries": caps,
            "vessel_venules": venules, "vessel_blood_core": core, "vessel_lumen_rings": rings, "vessel_rbc_routes": routes, "vessel_rbcs": rbcs}


def vessel_layout_stats(papilla_fn: Callable[[float, float], float]) -> dict[str, int]:
    """Zero-render QA helper: tree / segment / hairpin / control-point counts for the current layout."""
    return VT.layout_stats(VT.build_layout(papilla_fn))
