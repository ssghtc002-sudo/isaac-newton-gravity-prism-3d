"""hero_phone_layers.py — Optically Flat OLED/Glass, Curved Swelling Battery & Rear Glass, & Perforated Cutaway Layers (<= 335 lines)."""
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
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import iphones_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402

Y_CUT = -0.0040  # Cutaway cross-section plane in Beat 2 & 3 (bullet travels at Y=0.0, protruding cleanly!)
HOLE_HALF_Z = 0.0155  # Physical bullet perforation channel half-height in cutaway layers


def finish_mesh(name: str, bm: bmesh.types.BMesh, mats_list: list[Any], col: Any, parent: Any = None) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _rounded_rect_pts(y0: float, y1: float, z0: float, z1: float, corner_r: float, segs: int) -> list[tuple[float, float]]:
    r = min(corner_r, 0.42 * (y1 - y0), 0.42 * (z1 - z0))
    pts: list[tuple[float, float]] = []
    corners = (
        (y1 - r, z1 - r, 0.0, 0.5 * math.pi),
        (y0 + r, z1 - r, 0.5 * math.pi, math.pi),
        (y0 + r, z0 + r, math.pi, 1.5 * math.pi),
        (y1 - r, z0 + r, 1.5 * math.pi, 2.0 * math.pi),
    )
    for cy, cz, a0, a1 in corners:
        for s in range(segs):
            ang = a0 + (a1 - a0) * (s / float(segs))
            pts.append((cy + r * math.cos(ang), cz + r * math.sin(ang)))
    return pts


def add_rounded_prism_x(
    bm: bmesh.types.BMesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    corner_r: float, corner_segs: int = 7, mat_idx: int = 0, bevel_w: float = 0.0012,
    flat_caps: bool = True, inset_caps: float = 0.0,
) -> None:
    """Create rounded-corner slab along X with optically flat cap normals + optional coplanar inset perimeter loop."""
    pts_yz = _rounded_rect_pts(y0, y1, z0, z1, corner_r, corner_segs)
    ring0 = [bm.verts.new((x0, py, pz)) for py, pz in pts_yz]
    ring1 = [bm.verts.new((x1, py, pz)) for py, pz in pts_yz]
    n = len(pts_yz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
    bm.faces.new(list(reversed(ring0)))
    bm.faces.new(ring1)
    vset = set(ring0) | set(ring1)
    if bevel_w > 1e-5:
        side_edges = [
            e for e in bm.edges
            if e.verts[0] in vset and e.verts[1] in vset and abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-5
        ]
        if side_edges:
            res = bmesh.ops.bevel(bm, geom=side_edges, offset=min(bevel_w, 0.34 * (x1 - x0)), segments=3, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    bm.normal_update()
    if inset_caps > 1e-5:
        caps = [f for f in bm.faces if all(v in vset for v in f.verts) and abs(f.normal.x) > 0.95]
        if caps:
            res_in = bmesh.ops.inset_individual(bm, faces=caps, thickness=inset_caps, depth=0.0, use_even_offset=True)
            for f_new in res_in.get("faces", ()):
                vset.update(f_new.verts)
        bm.normal_update()
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            # Strictly Shade Flat on coplanar X faces so glass/OLED has ZERO diagonal triangulation crease!
            f.smooth = (not flat_caps) or (abs(f.normal.x) < 0.85)


def add_hollow_frame_x(
    bm: bmesh.types.BMesh, x0: float, x1: float, hw: float, hh: float, wall: float,
    corner_r: float = 0.024, segs: int = 7, mat_idx: int = 0, bevel_w: float = 0.0015,
) -> None:
    """Build a TRUE HOLLOW perimeter titanium frame ring (open window in center for glossy OLED screen)."""
    out_pts = _rounded_rect_pts(-hw, hw, -hh, hh, corner_r, segs)
    in_pts = _rounded_rect_pts(-hw + wall, hw - wall, -hh + wall, hh - wall, max(0.004, corner_r - wall), segs)
    n = len(out_pts)
    o0 = [bm.verts.new((x0, py, pz)) for py, pz in out_pts]
    o1 = [bm.verts.new((x1, py, pz)) for py, pz in out_pts]
    i0 = [bm.verts.new((x0, py, pz)) for py, pz in in_pts]
    i1 = [bm.verts.new((x1, py, pz)) for py, pz in in_pts]
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new((o0[k], o0[kn], o1[kn], o1[k]))
        bm.faces.new((i0[kn], i0[k], i1[k], i1[kn]))
        bm.faces.new((o0[kn], o0[k], i0[k], i0[kn]))
        bm.faces.new((o1[k], o1[kn], i1[kn], i1[k]))
    vset = set(o0) | set(o1) | set(i0) | set(i1)
    if bevel_w > 1e-5:
        o_set = set(o0) | set(o1)
        edges = [
            e for e in bm.edges
            if e.verts[0] in o_set and e.verts[1] in o_set and abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-5
        ]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=min(bevel_w, 0.30 * (x1 - x0)), segments=2, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    bm.normal_update()
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = (abs(f.normal.x) < 0.90)


def add_box(bm: bmesh.types.BMesh, center: tuple[float, float, float], dims: tuple[float, float, float], bev: float = 0.0012, segs: int = 2, mat_idx: int = 0) -> None:
    verts = bmesh.ops.create_cube(bm, size=1.0)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = Vector((v.co.x * dims[0] + center[0], v.co.y * dims[1] + center[1], v.co.z * dims[2] + center[2]))
    if bev > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        if edges:
            res = bmesh.ops.bevel(bm, geom=edges, offset=min(bev, 0.28 * min(dims)), segments=segs, affect="EDGES", clamp_overlap=True)
            vset.update(res.get("verts", ()))
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, (bev > 0.0)


def add_cyl_x(bm: bmesh.types.BMesh, x0: float, x1: float, y: float, z: float, r0: float, r1: float, segs: int = 28, mat_idx: int = 0) -> None:
    depth = max(1e-5, x1 - x0)
    xf = Matrix.Translation((0.5 * (x0 + x1), y, z)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y")
    verts = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=depth)["verts"]
    vset = set(verts)
    for v in verts:
        v.co = xf @ v.co
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, True


def add_subdiv_slab(bm: bmesh.types.BMesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, nx: int, ny: int, nz: int, mat_idx: int = 0) -> None:
    vg = {
        (ix, iy, iz): bm.verts.new((C.lerp(x0, x1, ix / float(nx)), C.lerp(y0, y1, iy / float(ny)), C.lerp(z0, z1, iz / float(nz))))
        for ix in range(nx + 1) for iy in range(ny + 1) for iz in range(nz + 1)
        if ix in (0, nx) or iy in (0, ny) or iz in (0, nz)
    }
    for iy in range(ny):
        for iz in range(nz):
            bm.faces.new((vg[(0, iy, iz)], vg[(0, iy, iz + 1)], vg[(0, iy + 1, iz + 1)], vg[(0, iy + 1, iz)]))
            bm.faces.new((vg[(nx, iy, iz)], vg[(nx, iy + 1, iz)], vg[(nx, iy + 1, iz + 1)], vg[(nx, iy, iz + 1)]))
    for ix in range(nx):
        for iz in range(nz):
            bm.faces.new((vg[(ix, 0, iz)], vg[(ix + 1, 0, iz)], vg[(ix + 1, 0, iz + 1)], vg[(ix, 0, iz + 1)]))
            bm.faces.new((vg[(ix, ny, iz)], vg[(ix, ny, iz + 1)], vg[(ix + 1, ny, iz + 1)], vg[(ix + 1, ny, iz)]))
    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((vg[(ix, iy, 0)], vg[(ix, iy + 1, 0)], vg[(ix + 1, iy + 1, 0)], vg[(ix + 1, iy, 0)]))
            bm.faces.new((vg[(ix, iy, nz)], vg[(ix + 1, iy, nz)], vg[(ix + 1, iy + 1, nz)], vg[(ix, iy + 1, nz)]))
    for f in bm.faces:
        f.material_index, f.smooth = mat_idx, True


def pillow_bulge_dx(y: float, z: float, hw: float, max_dx: float) -> float:
    """Smooth curved pregnant-pillow bulge (`0.0` at rack slot `z <= -0.132` -> ZERO slot clipping!)."""
    if z <= -0.132:
        return 0.0
    uz = C.clamp((z - 0.010) / 0.142, -1.0, 1.0)
    uy = C.clamp(y / max(1e-4, hw - 0.008), -1.0, 1.0)
    ez = 0.5 * (1.0 + math.cos(math.pi * uz))
    ey = 0.5 * (1.0 + math.cos(math.pi * uy))
    return max_dx * (ez ** 1.12) * (0.28 + 0.72 * ey)


def _keyframe_swell(obj: bpy.types.Object, sk: Any, idx: int) -> None:
    for fr in list(range(1, C.TOTAL_FRAMES + 1, 6)) + [C.TOTAL_FRAMES]:
        sk.value = C.battery_swell_factor(idx, float(fr))
        sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER")


def build_swelling_battery(
    idx: int, name_suffix: str, col: Any, mat: Any, parent: Any, y0: float, y1: float,
    allow_swell: bool = True, z_bounds: tuple[float, float] | None = None,
) -> tuple[bpy.types.Object, Any]:
    """Subdivided dark Li-ion pouch; strictly ZERO Swell shape keys on Phones #5-#7 (`idx > 3`)!"""
    x0, x1 = C.LAYER_BOUNDS["lithium_bat"]
    z0, z1 = z_bounds if z_bounds is not None else (-C.PHONE_HALF_H + 0.016, C.PHONE_HALF_H - 0.022)
    bm = bmesh.new()
    add_subdiv_slab(bm, x0, x1, y0, y1, z0, z1, 3, 12, 18 if z_bounds is None else 8, 0)
    bat_obj = finish_mesh(f"Hero_Phone{idx + 1}_{name_suffix}", bm, [mat], col, parent)
    if (not allow_swell) or idx > 3:
        return bat_obj, None
    bat_obj.shape_key_add(name="Basis", from_mix=False)
    sk = bat_obj.shape_key_add(name="Swell", from_mix=False)
    sk.value = 0.0
    cx, hw = 0.5 * (x0 + x1), C.PHONE_HALF_W
    for i, v in enumerate(bat_obj.data.vertices):
        bulge = pillow_bulge_dx(v.co.y, v.co.z, hw, 0.0215)
        dx = bulge if v.co.x >= cx else -0.22 * bulge
        dy = (-0.0055 if v.co.y < 0.0 else 0.0035) * (bulge / 0.0215)
        sk.data[i].co = Vector((v.co.x + dx, v.co.y + dy, v.co.z))
    _keyframe_swell(bat_obj, sk, idx)
    return bat_obj, sk


def build_swelling_rear_glass(idx: int, col: Any, mats: dict[str, Any], parent: Any, vis_ranges: list[tuple[int, int]]) -> bpy.types.Object:
    """Subdivided frosted rear glass; curved swelling ONLY on Phones #1-#4, dent ONLY on #5, ZERO mods on #6-#7!"""
    hh, hw = C.PHONE_HALF_H, C.PHONE_HALF_W
    bx0, bx1 = C.LAYER_BOUNDS["back_glass"]
    bm = bmesh.new()
    add_subdiv_slab(bm, bx0, bx1, -hw + 0.004, hw - 0.004, -hh + 0.004, hh - 0.004, 2, 16, 24, 0)
    add_rounded_prism_x(bm, bx1 - 0.001, bx1 + 0.0065, 0.006, hw - 0.012, hh - 0.092, hh - 0.012, 0.014, 6, 0, 0.0011)
    for ly, lz in ((0.026, hh - 0.032), (0.026, hh - 0.070), (0.060, hh - 0.051)):
        add_cyl_x(bm, bx1 + 0.0055, bx1 + 0.0115, ly, lz, 0.0155, 0.0150, 28, 1)
        add_cyl_x(bm, bx1 + 0.0095, bx1 + 0.0124, ly, lz, 0.0115, 0.0115, 24, 2)
    add_cyl_x(bm, bx1 + 0.0058, bx1 + 0.0085, 0.060, hh - 0.076, 0.0062, 0.0062, 20, 2)
    rg = finish_mesh(f"Hero_Phone{idx + 1}_RearGlass", bm, [mats["back_glass"], mats["chassis_titanium"], mats["camera_lens"]], col, parent)
    SA.keyframe_visibility(rg, vis_ranges, C.TOTAL_FRAMES)
    if idx <= 3:
        rg.shape_key_add(name="Basis", from_mix=False)
        sk = rg.shape_key_add(name="Swell", from_mix=False)
        sk.value = 0.0
        max_b = 0.0220 - 0.0012 * idx
        for i, v in enumerate(rg.data.vertices):
            sk.data[i].co = Vector((v.co.x + pillow_bulge_dx(v.co.y, v.co.z, hw, max_b), v.co.y, v.co.z))
        _keyframe_swell(rg, sk, idx)
    elif idx == 4:
        rg.shape_key_add(name="Basis", from_mix=False)
        sk = rg.shape_key_add(name="BulletDent", from_mix=False)
        sk.value = 0.0
        for i, v in enumerate(rg.data.vertices):
            r = math.hypot(v.co.y, v.co.z)
            dent = 0.0072 * (max(0.0, 1.0 - (r / 0.046) ** 2) ** 1.5) if r < 0.046 else 0.0
            sk.data[i].co = Vector((v.co.x + dent, v.co.y, v.co.z))
        for fr, val in ((1, 0.0), (864, 0.0), (865, 1.0), (C.TOTAL_FRAMES, 1.0)):
            sk.value = val
            sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(rg.data.shape_keys, "CONSTANT")
    return rg


def build_front_display_intact(idx: int, col: Any, mats: dict[str, Any], parent: Any, vis_ranges: list[tuple[int, int]]) -> dict[str, Any]:
    """Optically flat cover glass & Shade-Flat inset OLED display (ZERO diagonal triangulation crease!)."""
    hw, hh = C.PHONE_HALF_W, C.PHONE_HALF_H
    gx0, gx1 = C.LAYER_BOUNDS["front_glass"]
    ox0, ox1 = C.LAYER_BOUNDS["oled_screen"]
    f_imp = C.phone_impact_frame(idx)

    bm_gl = bmesh.new()
    add_rounded_prism_x(bm_gl, gx0, gx1, -hw + 0.0035, hw - 0.0035, -hh + 0.0035, hh - 0.0035, 0.020, 7, 0, 0.0005, flat_caps=True, inset_caps=0.0024)
    fg = finish_mesh(f"Hero_Phone{idx + 1}_FrontGlass_Full", bm_gl, [mats["front_glass_intact"]], col, parent)

    bm_bz = bmesh.new()
    add_hollow_frame_x(bm_bz, ox0 - 0.0002, ox1, hw - 0.0052, hh - 0.0052, 0.0046, 0.019, 6, 0, 0.0002)
    add_rounded_prism_x(bm_bz, ox0 - 0.00035, ox0 + 0.0002, -0.022, 0.022, hh - 0.031, hh - 0.018, 0.0064, 6, 1, 0.0, flat_caps=True)
    add_cyl_x(bm_bz, ox0 - 0.00042, ox0 + 0.0001, 0.012, hh - 0.0245, 0.0032, 0.0032, 20, 2)
    bezel = finish_mesh(f"Hero_Phone{idx + 1}_Bezel_DynamicIsland", bm_bz, [mats["screen_bezel"], mats["dynamic_island"], mats["camera_lens"]], col, parent)

    bm_ol = bmesh.new()
    add_rounded_prism_x(bm_ol, ox0, ox1, -hw + 0.0072, hw - 0.0072, -hh + 0.0072, hh - 0.0072, 0.016, 6, 0, 0.0, flat_caps=True, inset_caps=0.0022)
    oled_lit = finish_mesh(f"Hero_Phone{idx + 1}_OLED_Full_Lit", bm_ol, [mats["oled_lit"]], col, parent)

    oled_dim = None
    if f_imp < 9000:
        bm_od = bmesh.new()
        add_rounded_prism_x(bm_od, ox0, ox1, -hw + 0.0072, hw - 0.0072, -hh + 0.0072, hh - 0.0072, 0.016, 6, 0, 0.0, flat_caps=True, inset_caps=0.0022)
        oled_dim = finish_mesh(f"Hero_Phone{idx + 1}_OLED_Full_Dim", bm_od, [mats["oled_dim"]], col, parent)

    def _clip(lo: int, hi: int) -> list[tuple[int, int]]:
        return [(max(a, lo), min(b, hi)) for a, b in vis_ranges if max(a, lo) <= min(b, hi)]

    SA.keyframe_visibility(fg, vis_ranges, C.TOTAL_FRAMES)
    SA.keyframe_visibility(bezel, vis_ranges, C.TOTAL_FRAMES)
    if f_imp < 9000 and oled_dim is not None:
        SA.keyframe_visibility(oled_lit, _clip(1, f_imp + 3), C.TOTAL_FRAMES)
        SA.keyframe_visibility(oled_dim, _clip(f_imp + 4, C.TOTAL_FRAMES), C.TOTAL_FRAMES)
    else:
        SA.keyframe_visibility(oled_lit, vis_ranges, C.TOTAL_FRAMES)
    return {"front_glass": fg, "bezel": bezel, "oled_lit": oled_lit, "oled_dim": oled_dim}
