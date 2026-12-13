"""hero_chute_vfx.py — Subdivided Pilot Chute/D-Bag/Curved Bridle, Cupped Slider Webbing & Smooth AgX Gold 20-G Sleeves (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import parachute_contract as C


def _vfx_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any, *, smooth: bool = True, shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = shadow
    if col not in obj.users_collection:
        col.objects.link(obj)
    obj.parent = parent
    return obj


def slider_dome_z(x: float, y: float, sx: float, sy: float) -> float:
    """Organic upward aerodynamic cupping dome + subtle fabric edge ripple shared by cloth, webbing & grommets."""
    ux = min(1.0, abs(x) / max(1e-4, sx))
    uy = min(1.0, abs(y) / max(1e-4, sy))
    cup = 0.068 * max(0.0, 1.0 - ux * ux) * max(0.0, 1.0 - uy * uy)
    ripple = 0.0045 * math.sin(ux * math.pi * 3.0) * math.cos(uy * math.pi * 2.0) * max(0.0, 1.0 - 0.65 * ux * uy)
    return cup + ripple


def _add_curved_wisp(
    bm: Any, p0: Vector, p1: Vector, max_r: float, phase: float,
    curve_amp: float = 0.14, steps: int = 24, segs: int = 8, taper_pow: float = 1.5,
) -> None:
    """Build a smooth continuous tapered 3D tube/sleeve between `p0` and `p1` (ZERO discrete rings/dashes!)."""
    rings: list[list[Any]] = []
    axis = (p1 - p0)
    tang = axis.normalized() if axis.length > 1e-5 else Vector((0.0, 0.0, 1.0))
    up = Vector((1.0, 0.0, 0.0)) if abs(tang.z) > 0.92 else Vector((0.0, 0.0, 1.0))
    u_ax = tang.cross(up).normalized()
    v_ax = tang.cross(u_ax).normalized()
    for k in range(steps + 1):
        u = k / float(steps)
        taper = max(0.0, math.sin(math.pi * u)) ** taper_pow
        r = max(0.0012, max_r * taper)
        ctr = p0.lerp(p1, u)
        if curve_amp > 1e-5:
            ctr = ctr + u_ax * (curve_amp * math.sin(u * math.pi * 1.4 + phase)) + v_ax * (curve_amp * 0.7 * math.cos(u * math.pi * 1.3 + phase))
        rings.append([bm.verts.new(ctr + r * (math.cos(2.0 * math.pi * s / segs) * u_ax + math.sin(2.0 * math.pi * s / segs) * v_ax)) for s in range(segs)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))


def build_slider_webbing_tapes(col: Any, mats: dict[str, Any], s_root: Any, sx: float, sy: float) -> Any:
    """Cupped 3D dark webbing perimeter + X-straps clipped cleanly CLEAR of all 4 brass grommet apertures + grommet rings."""
    bm_w = bmesh.new()

    def _near_grommet(px: float, py: float, rad: float = 0.032) -> bool:
        return any(math.hypot(px - gx, py - gy) < rad for _, gx, gy in C.GROMMET_OFFSETS)

    def _add_tape(p0: tuple[float, float], p1: tuple[float, float], w: float, z_lift: float = 0.0045, segs: int = 36) -> None:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        ln = max(1e-5, math.hypot(dx, dy))
        nx_v, ny_v = -dy / ln * (0.5 * w), dx / ln * (0.5 * w)
        prev = None
        for k in range(segs + 1):
            u = k / float(segs)
            px, py = p0[0] + dx * u, p0[1] + dy * u
            if _near_grommet(px, py, 0.031):
                prev = None
                continue
            zd = slider_dome_z(px, py, sx, sy) + z_lift
            v0 = bm_w.verts.new((px - nx_v, py - ny_v, zd))
            v1 = bm_w.verts.new((px + nx_v, py + ny_v, zd))
            if prev is not None:
                f = bm_w.faces.new((prev[0], prev[1], v1, v0))
                if f.normal.z < 0.0:
                    f.normal_flip()
            prev = (v0, v1)

    for p0, p1, w, zl in (
        ((-sx + 0.015, -sy), (-sx + 0.015, sy), 0.032, 0.0042),
        (( sx - 0.015, -sy), ( sx - 0.015, sy), 0.032, 0.0042),
        ((-sx, -sy + 0.015), ( sx, -sy + 0.015), 0.032, 0.0042),
        ((-sx,  sy - 0.015), ( sx,  sy - 0.015), 0.032, 0.0042),
        ((-sx + 0.052, -sy + 0.044), ( sx - 0.052,  sy - 0.044), 0.034, 0.0058),
        ((-sx + 0.052,  sy - 0.044), ( sx - 0.052, -sy + 0.044), 0.034, 0.0058),
        ((-sx + 0.016, 0.0), ( sx - 0.016, 0.0), 0.022, 0.0050),
        ((0.0, -sy + 0.016), (0.0,  sy - 0.016), 0.022, 0.0050),
    ):
        _add_tape(p0, p1, w, z_lift=zl)

    # Reinforced stitched webbing collars surrounding (NEVER blocking!) each of the 4 brass grommets
    r_in, r_out, r_segs = 0.0305, 0.041, 20
    for _, gx, gy in C.GROMMET_OFFSETS:
        vi = [bm_w.verts.new((gx + r_in * math.cos(2 * math.pi * k / r_segs), gy + r_in * math.sin(2 * math.pi * k / r_segs), slider_dome_z(gx, gy, sx, sy) + 0.0052)) for k in range(r_segs)]
        vo = [bm_w.verts.new((gx + r_out * math.cos(2 * math.pi * k / r_segs), gy + r_out * math.sin(2 * math.pi * k / r_segs), slider_dome_z(gx, gy, sx, sy) + 0.0050)) for k in range(r_segs)]
        for k in range(r_segs):
            nk = (k + 1) % r_segs
            f = bm_w.faces.new((vi[k], vo[k], vo[nk], vi[nk]))
            if f.normal.z < 0.0:
                f.normal_flip()

    tapes = _vfx_mesh(col, "Hero_Slider_WebbingTapes", bm_w, [mats.get("slider_webbing_dark") or mats.get("harness_webbing")], s_root, smooth=True, shadow=True)
    tsol = tapes.modifiers.new("Solidify", "SOLIDIFY")
    tsol.thickness, tsol.offset = 0.0055, -0.45
    tapes.shape_key_add(name="Basis", from_mix=False)
    sk_col = tapes.shape_key_add(name="Collapsed", from_mix=False)
    for idx, v in enumerate(tapes.data.vertices):
        fold = 0.010 * math.sin(v.co.x * 16.0) * math.cos(v.co.y * 14.0)
        sk_col.data[idx].co = Vector((v.co.x, v.co.y, v.co.z * 0.22 + fold))
    sk_col.value = 0.0
    return tapes


def build_pilot_and_dbag(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Subdivided cloth 8-gore pilot chute (with Deflated shape key) + soft wrinkled D-bag + curved fabric bridle strips."""
    p_root = bpy.data.objects.new("Hero_PilotChute_Root", None)
    p_root.empty_display_type, p_root.empty_display_size, p_root.location = "PLAIN_AXES", 0.05, Vector((0.0, 0.0, 0.48))
    col.objects.link(p_root); p_root.parent = root

    bm, segs, rn, rad = bmesh.new(), 48, 16, C.PILOT_CHUTE_DIAM_M * 0.5
    rings: list[list[Any]] = []
    for ri in range(rn + 1):
        th = 0.54 * math.pi * (ri / float(rn))
        u_r = ri / float(rn)
        row = []
        for si in range(segs):
            phi = 2.0 * math.pi * (si / float(segs))
            gore = abs(math.sin(4.0 * phi))
            seam_tuck = 1.0 + 0.068 * (gore ** 0.75) * u_r
            wrinkle = 1.0 + 0.022 * math.sin(12.0 * phi + u_r * 7.5) * u_r + 0.015 * math.cos(16.0 * phi - u_r * 9.0) * u_r
            rr = rad * math.sin(th) * seam_tuck * wrinkle
            zz = 0.34 * math.cos(th) + 0.012 * gore * math.sin(math.pi * u_r)
            row.append(bm.verts.new((rr * math.cos(phi), rr * math.sin(phi), zz)))
        rings.append(row)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for si in range(segs):
            ns = (si + 1) % segs
            bm.faces.new((r0[si], r1[si], r1[ns], r0[ns])).material_index = 0 if r1[si].co.z > 0.04 else 1

    # Open-mesh lower skirt + 8 tapered support load tapes converging cleanly to bridle apex
    skirt_mid = [bm.verts.new((rad * 0.56 * math.cos(2 * math.pi * si / segs), rad * 0.56 * math.sin(2 * math.pi * si / segs), -0.14)) for si in range(segs)]
    apex = bm.verts.new((0.0, 0.0, -0.32))
    for si in range(segs):
        ns = (si + 1) % segs
        bm.faces.new((rings[-1][si], skirt_mid[si], skirt_mid[ns], rings[-1][ns])).material_index = 1
        bm.faces.new((skirt_mid[si], apex, skirt_mid[ns])).material_index = 1
    p_mesh = _vfx_mesh(col, "Hero_PilotChute_Dome", bm, [mats.get("pilot_chute_nylon"), mats.get("pilot_chute_mesh")], p_root, smooth=True, shadow=True)
    sub = p_mesh.modifiers.new("ClothSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1

    p_mesh.shape_key_add(name="Basis", from_mix=False)
    sk_def = p_mesh.shape_key_add(name="Deflated", from_mix=False)
    for idx, v in enumerate(p_mesh.data.vertices):
        ang = math.atan2(v.co.y, v.co.x)
        u_z = C.clamp((v.co.z + 0.32) / 0.66, 0.0, 1.0)
        squeeze = 0.34 + 0.24 * math.sin(4.0 * ang + u_z * 4.5) * u_z
        sk_def.data[idx].co = Vector((v.co.x * squeeze, v.co.y * (squeeze * 0.85), -0.32 + u_z * 0.78 + 0.025 * math.sin(6.0 * ang)))
    sk_def.value = 0.0

    # Sculpted soft wrinkled Cordura deployment bag (NOT a rigid grey cube!) with Collapsed shape key
    d_root = bpy.data.objects.new("Hero_DBag_Root", None)
    d_root.empty_display_type, d_root.empty_display_size, d_root.location = "PLAIN_AXES", 0.05, Vector((0.0, 0.0, 0.42))
    col.objects.link(d_root); d_root.parent = root
    bm_d = bmesh.new()
    for v in bmesh.ops.create_icosphere(bm_d, subdivisions=3, radius=1.0)["verts"]:
        p = v.co
        fold = 1.0 + 0.08 * math.sin(p.x * 7.5 + p.y * 5.0) + 0.05 * math.cos(p.z * 8.0)
        v.co = Vector((p.x * 0.175 * fold, p.y * 0.125 * fold, p.z * 0.092 * fold))
    d_mesh = _vfx_mesh(col, "Hero_DeploymentBag", bm_d, [mats.get("deployment_bag")], d_root, smooth=True, shadow=True)
    d_mesh.shape_key_add(name="Basis", from_mix=False)
    sk_bc = d_mesh.shape_key_add(name="Collapsed", from_mix=False)
    for idx, v in enumerate(d_mesh.data.vertices):
        wave = 0.016 * math.sin(v.co.x * 22.0 + v.co.y * 18.0)
        sk_bc.data[idx].co = Vector((v.co.x * 1.08, v.co.y * 1.15, v.co.z * 0.24 + wave))
    sk_bc.value = 0.0

    # Continuous multi-segment flat fabric bridle webbing strips (4 smooth curved segments lower + 4 upper)
    bm_t = bmesh.new()
    for v in bmesh.ops.create_cube(bm_t, size=1.0)["verts"]:
        v.co = Vector((v.co.x * 0.024, v.co.y * 0.0030, v.co.z + 0.5))
    bmesh.ops.bevel(bm_t, geom=list(bm_t.edges), offset=0.0008, segments=1, affect="EDGES")
    tape_me = bpy.data.meshes.new("Hero_BridleTape_Mesh")
    if mats.get("bridle_webbing") is not None:
        tape_me.materials.append(mats["bridle_webbing"])
    bm_t.normal_update(); bm_t.to_mesh(tape_me); bm_t.free()
    bridle_upper = []
    bridle_lower = []
    for k in range(4):
        o_u = bpy.data.objects.new(f"Hero_PilotBridle_Seg{k}", tape_me)
        col.objects.link(o_u); o_u.parent = root; bridle_upper.append(o_u)
        o_l = bpy.data.objects.new(f"Hero_CanopyBridle_Seg{k}", tape_me)
        col.objects.link(o_l); o_l.parent = root; bridle_lower.append(o_l)

    return {
        "pilot_root": p_root, "pilot_mesh": p_mesh, "dbag_root": d_root, "dbag_mesh": d_mesh,
        "bridle_segs": bridle_upper, "bridle_canopy_segs": bridle_lower,
    }


def orient_curved_bridle(segs: list[Any], p0: Vector, p1: Vector, sag_vec: Vector, f: int) -> None:
    """Position & keyframe a continuous multi-segment curved fabric bridle tape between `p0` and `p1`."""
    n = len(segs)
    pts = [p0.lerp(p1, k / float(n)) + sag_vec * math.sin(math.pi * (k / float(n))) for k in range(n + 1)]
    for seg, a, b in zip(segs, pts[:-1], pts[1:]):
        d = b - a
        seg.location = a
        seg.scale = (1.0, 1.0, max(1e-3, d.length + 0.004))
        seg.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ") if d.length > 1e-4 else Euler((0, 0, 0), "XYZ")
        for prop in ("location", "rotation_euler", "scale"):
            seg.keyframe_insert(prop, frame=f)


def build_aero_vfx(col: Any, mats: dict[str, Any], root: Any, canopy_root: Any) -> dict[str, Any]:
    """Build 4 smooth continuous AgX molten-gold 20-G tension sleeves (ZERO ladder-rungs!) + subtle freefall wisps."""
    bm_20g = bmesh.new()
    sx, sy = C.SLIDER_DIMS_M[0] * 0.5, C.SLIDER_DIMS_M[1] * 0.5
    for tag, gx, gy in C.GROMMET_OFFSETS:
        p0 = Vector(C.riser_top_at(tag, 0.24, 0.0)) + Vector((0.0, 0.0, 0.04))
        p1 = Vector((gx, gy, C.SLIDER_TOP_Z + slider_dome_z(gx, gy, sx, sy) - 0.03))
        _add_curved_wisp(bm_20g, p0, p1, max_r=0.018, phase=0.0, curve_amp=0.0, steps=32, segs=16, taper_pow=0.35)
    stress = _vfx_mesh(col, "Hero_VFX_TwentyGStress", bm_20g, [mats.get("twenty_g_stress_pulse")], root, smooth=True, shadow=False)

    bm_air = bmesh.new()
    for i in range(8):
        ang = (2.0 * math.pi * i / 8.0) + 0.35
        rad = 1.05 + 0.38 * (i % 2)
        rx, ry = rad * math.cos(ang), 0.25 + rad * math.sin(ang) * 0.68
        z0 = -1.20 + 0.35 * (i % 3)
        z1 = z0 + 1.85 + 0.30 * (i % 2)
        _add_curved_wisp(bm_air, Vector((rx, ry, z0)), Vector((rx, ry, z1)), max_r=0.015, phase=ang, curve_amp=0.18, steps=22, segs=6, taper_pow=1.5)
    ribbons = _vfx_mesh(col, "Hero_VFX_SlipstreamRibbons", bm_air, [mats.get("slipstream_ribbon")], root, smooth=True, shadow=False)
    return {"ribbons": ribbons, "wisps": None, "stress_20g": stress}
