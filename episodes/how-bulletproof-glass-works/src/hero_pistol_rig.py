"""hero_pistol_rig.py — Dark Nitrided 9mm Glock, Chamfered Ransom Rest w/ Knurled Thumbscrews, AgX Plasma Burst & CNC 9mm Brass (<= 330 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_ASSETS = _EP_SRC.parent / "assets"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_bm(name: str, bm: Any, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    return obj


def _extract_island(name: str, faces: list[Any], xf: Matrix, mat: Any, col: Any, parent: Any, pivot: Vector | None = None) -> Any:
    """Extract GLB island relative to `pivot`, split sharp CNC edges (>34 deg) so flat slide stays deep matte-black, & assign shader."""
    bm, vmap, off = bmesh.new(), {}, pivot or Vector((0.0, 0.0, 0.0))
    for f in faces:
        nv = [vmap.setdefault(v.index, bm.verts.new((xf @ v.co) - off)) for v in f.verts]
        try:
            nf = bm.faces.new(nv)
            nf.smooth, nf.material_index = True, 0
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(34.0)]
    if sharp:
        bmesh.ops.split_edges(bm, edges=sharp)
    return _finish_bm(name, bm, mat, col, parent, (0.0, 0.0, 0.0))


def _load_and_split_glock(col: Any, mats: dict[str, Any], p_root: Any) -> dict[str, Any]:
    """Import `pistol_glock_9mm.glb`, strip GLB slots, split slide/barrel/frame/trigger & align muzzle bore to `(PISTOL_MUZZLE_X,0,0)`."""
    glb = _EP_ASSETS / C.ASSET_IDS["pistol_glb"]
    if not glb.is_file():
        raise FileNotFoundError(f"Missing required pistol asset: {glb}")
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre]
    src_obj = max((o for o in added if o.type == "MESH"), key=lambda o: len(o.data.polygons))

    bm_src = bmesh.new()
    bm_src.from_mesh(src_obj.data)
    bmesh.ops.remove_doubles(bm_src, verts=bm_src.verts, dist=1e-5)
    bm_src.faces.ensure_lookup_table()
    vis, islands = set(), []
    for f in bm_src.faces:
        if f.index in vis:
            continue
        st, isl = [f], []
        vis.add(f.index)
        while st:
            cf = st.pop()
            isl.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in vis:
                        vis.add(nf.index)
                        st.append(nf)
        islands.append(isl)
    islands.sort(key=len, reverse=True)

    rot = Euler(tuple(math.radians(a) for a in C.PISTOL_ALIGN_EULER_DEG), "XYZ").to_matrix().to_4x4()
    mw0 = Matrix.Scale(C.PISTOL_MACRO_SCALE, 4) @ rot @ src_obj.matrix_world
    barrel_isl = max(islands[:6], key=lambda isl: max((mw0 @ v.co).x for f in isl for v in f.verts))
    bpts = [mw0 @ v.co for f in barrel_isl for v in f.verts]
    b_xmax = max(p.x for p in bpts)
    front_b = [p for p in bpts if p.x > b_xmax - 0.025]
    shift = Vector((
        C.PISTOL_MUZZLE_X - b_xmax,
        -0.5 * (min(p.y for p in front_b) + max(p.y for p in front_b)),
        -0.5 * (min(p.z for p in front_b) + max(p.z for p in front_b)),
    ))
    xf, mx = Matrix.Translation(shift) @ mw0, C.PISTOL_MUZZLE_X

    buckets: dict[str, list[Any]] = {k: [] for k in ("frame", "slide", "barrel", "trigger", "metal")}
    for idx, isl in enumerate(islands):
        pts = [xf @ v.co for f in isl for v in f.verts]
        x0, x1, z0, z1 = min(p.x for p in pts), max(p.x for p in pts), min(p.z for p in pts), max(p.z for p in pts)
        if isl is barrel_isl:
            key = "barrel"
        elif idx == 0 or z0 < -0.42:
            key = "frame"
        elif idx == 1 or z1 > 0.038 or (z0 > 0.001 and x1 < mx - 0.30):
            key = "slide"
        elif (mx - 0.56) < x0 and x1 < (mx - 0.36) and -0.24 < z0 < -0.14:
            key = "trigger"
        else:
            key = "metal"
        buckets[key].extend(isl)

    slide_rig, barrel_rig, trig_rig = (bpy.data.objects.new(n, None) for n in ("Pistol_Slide_Rig", "Pistol_Barrel_Rig", "Pistol_Trigger_Rig"))
    for rg, loc in ((slide_rig, (0.0, 0.0, 0.0)), (barrel_rig, (mx - 0.34, 0.0, -0.02)), (trig_rig, (mx - 0.45, 0.0, -0.105))):
        rg.location, rg.parent = loc, p_root
        rg.hide_render = rg.hide_viewport = True
        col.objects.link(rg)

    m_slide, m_poly, m_barrel = mats.get("pistol_slide"), mats.get("pistol_polymer"), mats.get("pistol_barrel") or mats.get("steel_frame")
    parts = {
        "slide": _extract_island("Hero_Pistol_Slide", buckets["slide"], xf, m_slide, col, slide_rig),
        "barrel": _extract_island("Hero_Pistol_Barrel", buckets["barrel"], xf, m_barrel, col, barrel_rig, Vector(barrel_rig.location)),
        "frame": _extract_island("Hero_Pistol_Frame", buckets["frame"], xf, m_poly, col, p_root),
        "metal": _extract_island("Hero_Pistol_Hardware", buckets["metal"], xf, m_slide, col, p_root),
        "trigger": _extract_island("Hero_Pistol_Trigger", buckets["trigger"], xf, m_poly, col, trig_rig, Vector(trig_rig.location)),
    }
    bm_src.free()
    for o in added:
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    return {"slide_rig": slide_rig, "barrel_rig": barrel_rig, "trig_rig": trig_rig, "parts": parts}


def _add_box(bm: Any, c: tuple[float, float, float], d: tuple[float, float, float], bev: float = 0.005, segs: int = 3) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0)
    vset = set(res["verts"])
    for v in res["verts"]:
        v.co = Vector((v.co.x * d[0] + c[0], v.co.y * d[1] + c[1], v.co.z * d[2] + c[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=min(bev, 0.25 * min(d)), segments=segs, affect="EDGES", clamp_overlap=True)


def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, segs: int = 24) -> None:
    a, b = Vector(p0), Vector(p1)
    ax = b - a
    if ax.length < 1e-5:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=ax.length)
    for v in res["verts"]:
        v.co = xf @ v.co


def _add_knurled_thumbscrew(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r: float, flutes: int = 18) -> None:
    """Machined chamfered knurled thumbscrew drum with alternating ridge/valley flutes."""
    a, b = Vector(p0), Vector(p1)
    ax = b - a
    if ax.length < 1e-5:
        return
    xf = Matrix.Translation(0.5 * (a + b)) @ ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    h, n = ax.length, flutes * 2
    rings = [
        [bm.verts.new(xf @ Vector((math.cos(2.0 * math.pi * k / n) * r * rs * (1.0 if (k % 2 == 0 or rs < 0.95) else 0.91),
                                   math.sin(2.0 * math.pi * k / n) * r * rs * (1.0 if (k % 2 == 0 or rs < 0.95) else 0.91), zi)))
         for k in range(n)]
        for zi, rs in ((-0.5 * h, 0.86), (-0.42 * h, 1.0), (0.42 * h, 1.0), (0.5 * h, 0.86))
    ]
    for j in range(len(rings) - 1):
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((rings[j][k], rings[j][kn], rings[j + 1][kn], rings[j + 1][k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def _build_ransom_clamp(col: Any, mats: dict[str, Any], p_root: Any) -> list[Any]:
    """Chamfered dark-anodized machined aluminum Ransom ballistic rest w/ knurled thumbscrews (0 collisions)."""
    mx, z_fl = C.PISTOL_MUZZLE_X, -1.500
    bm_st, bm_hw, bm_rb = bmesh.new(), bmesh.new(), bmesh.new()

    _add_box(bm_st, (mx - 0.56, 0.0, z_fl + 0.035), (0.92, 0.34, 0.070), 0.006, 3)
    _add_box(bm_st, (mx - 0.62, 0.0, -1.030), (0.42, 0.22, 0.880), 0.006, 3)
    _add_box(bm_st, (mx - 0.58, 0.0, -0.565), (0.68, 0.24, 0.065), 0.005, 3)
    for sy in (-1.0, 1.0):
        _add_box(bm_st, (mx - 0.64, sy * 0.082, -0.370), (0.34, 0.036, 0.340), 0.005, 3)
        _add_box(bm_st, (mx - 0.64, sy * 0.104, -0.370), (0.28, 0.008, 0.260), 0.002, 2)
        _add_box(bm_rb, (mx - 0.64, sy * 0.059, -0.350), (0.30, 0.010, 0.280), 0.002, 2)
        _add_box(bm_st, (mx - 0.22, sy * 0.068, -0.215), (0.18, 0.024, 0.068), 0.004, 3)
    _add_box(bm_st, (mx - 0.22, 0.0, -0.402), (0.14, 0.16, 0.270), 0.005, 3)
    _add_box(bm_st, (mx - 0.22, 0.0, -0.258), (0.18, 0.165, 0.026), 0.004, 3)
    for tx, tz in ((mx - 0.76, -0.545), (mx - 0.48, -0.545), (mx - 0.22, -0.258)):
        _add_cyl(bm_hw, (tx, -0.132, tz), (tx, 0.132, tz), 0.010, 24)
        for sy in (-1.0, 1.0):
            _add_knurled_thumbscrew(bm_hw, (tx, sy * 0.128, tz), (tx, sy * 0.164, tz), 0.029, flutes=18)
    _add_knurled_thumbscrew(bm_hw, (mx - 1.04, 0.0, -0.545), (mx - 0.90, 0.0, -0.545), 0.032, flutes=20)

    for bm in (bm_st, bm_hw, bm_rb):
        for f in bm.faces:
            f.smooth = False
    return [
        _finish_bm("Ransom_Clamp_Steel", bm_st, mats.get("ransom_anodized") or mats.get("steel_frame"), col, p_root),
        _finish_bm("Ransom_Clamp_Hardware", bm_hw, mats.get("pistol_barrel"), col, p_root),
        _finish_bm("Ransom_Clamp_Pads", bm_rb, mats.get("rubber_clamp"), col, p_root),
    ]


def _build_breech_chamber(col: Any, mats: dict[str, Any], p_root: Any) -> Any:
    """Dark recessed inner breech cavity block exposed cleanly inside the open ejection port when slide cycles f=29..62."""
    mx = C.PISTOL_MUZZLE_X
    bm = bmesh.new()
    _add_box(bm, (mx - 0.435, 0.0, -0.002), (0.095, 0.042, 0.044), 0.002, 2)
    for f in bm.faces:
        f.smooth = False
    return _finish_bm("Hero_Pistol_Breech_Block", bm, mats.get("rubber_clamp") or mats.get("pistol_polymer"), col, p_root)


def _build_ejected_casing(col: Any, mats: dict[str, Any], p_root: Any) -> Any:
    """Crisp CNC-turned cylindrical 9x19mm Parabellum brass casing (hidden inside closed breech at f<=28; ejects cleanly f=29..120)."""
    bm, n_seg, L, R_rim, R_base, R_mouth, R_in = bmesh.new(), 48, 0.082, 0.0216, 0.0215, 0.0209, 0.0185
    prof = (
        (-0.50 * L, 0.0005), (-0.50 * L, 0.0095), (-0.49 * L, 0.0095), (-0.50 * L, R_rim * 0.96),
        (-0.48 * L, R_rim), (-0.43 * L, R_rim), (-0.41 * L, R_rim * 0.84), (-0.35 * L, R_rim * 0.84),
        (-0.33 * L, R_base), (-0.10 * L, R_base * 0.988), (0.48 * L, R_mouth), (0.50 * L, R_mouth),
        (0.50 * L, R_in), (0.18 * L, R_in * 0.96), (0.16 * L, 0.0005),
    )
    rings = [[bm.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)] for xv, rad in prof]
    for i in range(len(rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(38.0)]
    if sharp:
        bmesh.ops.split_edges(bm, edges=sharp)
    casing = _finish_bm("Hero_Ejected_9mm_Casing", bm, mats.get("brass_casing"), col, p_root)
    for fi in range(28, 124, 2):
        pos, rot = C.casing_pose(float(fi))
        casing.location, casing.rotation_euler = pos, Euler(rot, "XYZ")
        casing.keyframe_insert("location", frame=fi)
        casing.keyframe_insert("rotation_euler", frame=fi)
    SA.keyframe_visibility(casing, [(29, 120)], total_frames=C.TOTAL_FRAMES)
    return casing


def build_hero_pistol_rig(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble dark nitrided 9mm Glock in chamfered Ransom rest + feathered AgX muzzle blast, blowback & f=29+ brass ejection."""
    from hero_pistol_vfx import build_muzzle_vfx  # noqa: PLC0415

    p_root = local_roots.get("pistol") or local_roots.get("hero")
    glock = _load_and_split_glock(col, mats, p_root)
    breech = _build_breech_chamber(col, mats, p_root)
    clamp_parts, vfx, casing = _build_ransom_clamp(col, mats, p_root), build_muzzle_vfx(col, mats, p_root), _build_ejected_casing(col, mats, p_root)

    slide_rig, barrel_rig, trig_rig = glock["slide_rig"], glock["barrel_rig"], glock["trig_rig"]
    for fi in range(1, 76, 2):
        ff = float(fi)
        sdx = C.pistol_slide_dx(ff)
        slide_rig.location = (sdx, 0.0, 0.0)
        slide_rig.keyframe_insert("location", frame=fi)
        barrel_rig.rotation_euler = Euler((0.0, -math.radians(3.4 * min(1.0, abs(sdx) / max(1e-5, abs(C.PISTOL_SLIDE_STROKE_M)))), 0.0), "XYZ")
        barrel_rig.keyframe_insert("rotation_euler", frame=fi)
        trig_rig.rotation_euler = Euler((0.0, math.radians(C.pistol_trigger_deg(ff)), 0.0), "XYZ")
        trig_rig.keyframe_insert("rotation_euler", frame=fi)
    return {"root": p_root, "glock": glock, "breech": breech, "clamp": clamp_parts, "vfx": vfx, "casing": casing}
