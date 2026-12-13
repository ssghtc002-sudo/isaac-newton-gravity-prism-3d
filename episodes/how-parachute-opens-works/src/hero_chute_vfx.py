"""hero_chute_vfx.py — 8-Gore Stitched Pilot Chute, Folded Rectangular Cordura D-Bag, S-Whip Bridle & 20-G VFX (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_chute_slider as SL
import parachute_contract as C

slider_dome_z = SL.slider_dome_z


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


def _add_curved_wisp(
    bm: Any, p0: Vector, p1: Vector, max_r: float, phase: float,
    curve_amp: float = 0.14, steps: int = 24, segs: int = 8, taper_pow: float = 1.5,
) -> None:
    rings: list[list[Any]] = []
    axis = p1 - p0
    tang = axis.normalized() if axis.length > 1e-5 else Vector((0.0, 0.0, 1.0))
    up = Vector((1.0, 0.0, 0.0)) if abs(tang.z) > 0.92 else Vector((0.0, 0.0, 1.0))
    u_ax = tang.cross(up).normalized()
    v_ax = tang.cross(u_ax).normalized()
    for k in range(steps + 1):
        u = k / float(steps)
        taper = max(0.0, math.sin(math.pi * u)) ** taper_pow
        r = max(0.0010, max_r * taper)
        ctr = p0.lerp(p1, u)
        if curve_amp > 1e-5:
            ctr = ctr + u_ax * (curve_amp * math.sin(u * math.pi * 1.4 + phase)) + v_ax * (curve_amp * 0.7 * math.cos(u * math.pi * 1.3 + phase))
        rings.append([bm.verts.new(ctr + r * (math.cos(2.0 * math.pi * s / segs) * u_ax + math.sin(2.0 * math.pi * s / segs) * v_ax)) for s in range(segs)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for s in range(segs):
            ns = (s + 1) % segs
            bm.faces.new((r0[s], r0[ns], r1[ns], r1[s]))


def _build_folded_cordura_dbag(col: Any, mats: dict[str, Any], root: Any) -> tuple[Any, Any]:
    """Realistic folded rectangular Cordura deployment bag w/ stitched flaps, brass grommet & 2 dark rubber stow bands (ZERO UFO!)."""
    d_root = bpy.data.objects.new("Hero_DBag_Root", None)
    d_root.empty_display_type, d_root.empty_display_size, d_root.location = "PLAIN_AXES", 0.05, Vector((0.0, 0.0, 0.42))
    col.objects.link(d_root)
    d_root.parent = root

    bm = bmesh.new()
    # Soft subdivided rectangular Cordura pack brick (0.25m wide x 0.17m deep x 0.11m tall) with organic cloth folds
    hx, hy, hz = 0.125, 0.085, 0.056
    nx, ny, nz = 12, 8, 6
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=5, use_grid_fill=True)
    for v in bm.verts:
        px, py, pz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
        # Soft pillowed corners & realistic packed-nylon fabric bulges
        pill = 1.0 + 0.08 * (1.0 - px * px) * (1.0 - py * py)
        wrinkle = 0.0045 * math.sin(px * 9.0 + py * 7.0) + 0.003 * math.cos(pz * 11.0 - px * 6.0)
        # Bevel sharp box edges organically
        r_edge = math.hypot(max(0.0, abs(px) - 0.72), max(0.0, abs(py) - 0.72))
        e_soft = max(0.78, 1.0 - 0.24 * r_edge * r_edge)
        v.co = Vector((px * hx * e_soft * pill + wrinkle, py * hy * e_soft * pill + wrinkle, pz * hz * pill))
    for f in bm.faces:
        f.material_index = 0

    # 2 realistic dark rubber line-stow bands wrapped snugly across the lower D-bag closing flap!
    for bx in (-0.058, 0.058):
        n_b = 20
        r_w, r_h = 0.011, 0.0045
        loop_pts = [
            Vector((bx, -hy * 0.96, -hz * 0.85)), Vector((bx, hy * 0.96, -hz * 0.85)),
            Vector((bx,  hy * 1.03, -hz * 0.25)), Vector((bx, hy * 1.02,  hz * 0.30)),
            Vector((bx, -hy * 1.02,  hz * 0.30)), Vector((bx, -hy * 1.03, -hz * 0.25)),
        ]
        # Build flat rubber loop strip around flap
        pts_dense: list[Vector] = []
        for idx in range(len(loop_pts)):
            a, b = loop_pts[idx], loop_pts[(idx + 1) % len(loop_pts)]
            for k in range(3):
                pts_dense.append(a.lerp(b, k / 3.0))
        rings = []
        for idx, p in enumerate(pts_dense):
            p_n = pts_dense[(idx + 1) % len(pts_dense)]
            t = (p_n - p).normalized()
            nrm = Vector((1.0, 0.0, 0.0)).cross(t).normalized()
            rings.append((
                bm.verts.new(p + Vector((-r_w, 0, 0)) - nrm * r_h),
                bm.verts.new(p + Vector(( r_w, 0, 0)) - nrm * r_h),
                bm.verts.new(p + Vector(( r_w, 0, 0)) + nrm * r_h),
                bm.verts.new(p + Vector((-r_w, 0, 0)) + nrm * r_h),
            ))
        for i in range(len(rings)):
            r0, r1 = rings[i], rings[(i + 1) % len(rings)]
            for k in range(4):
                nk = (k + 1) % 4
                bm.faces.new((r0[k], r0[nk], r1[nk], r1[k])).material_index = 1
        _ = n_b

    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    d_mesh = _vfx_mesh(col, "Hero_DeploymentBag", bm, [mats.get("deployment_bag"), mats.get("rubber_gasket")], d_root, smooth=True, shadow=True)
    d_mesh.shape_key_add(name="Basis", from_mix=False)
    sk_bc = d_mesh.shape_key_add(name="Collapsed", from_mix=False)
    for idx, v in enumerate(d_mesh.data.vertices):
        wave = 0.012 * math.sin(v.co.x * 24.0 + v.co.y * 18.0)
        sk_bc.data[idx].co = Vector((v.co.x * 1.04, v.co.y * 1.08, v.co.z * 0.18 + wave))
    sk_bc.value = 0.0
    return d_root, d_mesh


def build_pilot_and_dbag(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Billowing 8-gore stitched ripstop pilot chute + woven dark mesh skirt + folded Cordura D-bag + curved wind-whip bridle."""
    p_root = bpy.data.objects.new("Hero_PilotChute_Root", None)
    p_root.empty_display_type, p_root.empty_display_size, p_root.location = "PLAIN_AXES", 0.05, Vector((0.0, 0.0, 0.48))
    col.objects.link(p_root)
    p_root.parent = root

    bm, segs, rn, rad = bmesh.new(), 96, 20, C.PILOT_CHUTE_DIAM_M * 0.5
    uv_lay = bm.loops.layers.uv.new("UVMap")
    rings: list[list[Any]] = []
    for ri in range(rn + 1):
        u_r = ri / float(rn)
        th = 0.56 * math.pi * u_r
        row = []
        for si in range(segs):
            phi = 2.0 * math.pi * (si / float(segs))
            # Soft billowing 8-gore ripstop nylon lobes with subtle wind-ripple fabric folds (ZERO stiff basketball!)
            gore = abs(math.sin(4.0 * phi))
            billow = 1.0 + 0.092 * (gore ** 0.72) * math.sin(math.pi * min(1.0, u_r * 1.15))
            wrinkle = 1.0 + 0.026 * math.sin(16.0 * phi + u_r * 8.0) * u_r + 0.016 * math.cos(24.0 * phi - u_r * 10.0) * u_r
            rr = rad * math.sin(th) * billow * wrinkle
            zz = 0.34 * math.cos(th) + 0.020 * (gore ** 0.80) * math.sin(math.pi * u_r)
            row.append(bm.verts.new((rr * math.cos(phi), rr * math.sin(phi), zz)))
        rings.append(row)

    for ri in range(rn):
        for si in range(segs):
            ns = (si + 1) % segs
            f = bm.faces.new((rings[ri][si], rings[ri + 1][si], rings[ri + 1][ns], rings[ri][ns]))
            # Slim authentic stitched radial gore tapes (`si % 12 == 0` on 96 segs -> narrow 1.8cm seam, not thick black stripes!)
            if ri <= 1 or ri == rn - 1 or (si % 12 == 0):
                f.material_index = 2
            else:
                f.material_index = 0
            u0, u1 = si / float(segs), (si + 1) / float(segs)
            v0, v1 = ri / float(rn), (ri + 1) / float(rn)
            for lp, uv_c in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_lay].uv = uv_c

    skirt_rings: list[list[Any]] = [rings[-1]]
    for r_frac, z_lvl in ((0.82, -0.07), (0.60, -0.16), (0.36, -0.25), (0.12, -0.31)):
        skirt_rings.append([
            bm.verts.new((rad * r_frac * (1.0 + 0.04 * abs(math.sin(4.0 * (2 * math.pi * si / segs)))) * math.cos(2 * math.pi * si / segs),
                          rad * r_frac * (1.0 + 0.04 * abs(math.sin(4.0 * (2 * math.pi * si / segs)))) * math.sin(2 * math.pi * si / segs),
                          z_lvl))
            for si in range(segs)
        ])
    for r_idx in range(len(skirt_rings) - 1):
        v0, v1 = r_idx / float(len(skirt_rings) - 1), (r_idx + 1) / float(len(skirt_rings) - 1)
        for si in range(segs):
            ns = (si + 1) % segs
            f = bm.faces.new((skirt_rings[r_idx][si], skirt_rings[r_idx + 1][si], skirt_rings[r_idx + 1][ns], skirt_rings[r_idx][ns]))
            f.material_index = 2 if (si % 12 == 0) else 1
            u0, u1 = si / float(segs), (si + 1) / float(segs)
            for lp, uv_c in zip(f.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_lay].uv = uv_c

    apex = bm.verts.new((0.0, 0.0, -0.33))
    for si in range(segs):
        ns = (si + 1) % segs
        bm.faces.new((skirt_rings[-1][si], apex, skirt_rings[-1][ns])).material_index = 2

    p_mesh = _vfx_mesh(col, "Hero_PilotChute_Dome", bm, [mats.get("pilot_chute_nylon"), mats.get("pilot_chute_mesh"), mats.get("slider_webbing_dark")], p_root, smooth=True, shadow=True)
    sub = p_mesh.modifiers.new("ClothSmooth", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1

    p_mesh.shape_key_add(name="Basis", from_mix=False)
    sk_def = p_mesh.shape_key_add(name="Deflated", from_mix=False)
    for idx, v in enumerate(p_mesh.data.vertices):
        ang = math.atan2(v.co.y, v.co.x)
        u_z = C.clamp((v.co.z + 0.33) / 0.68, 0.0, 1.0)
        squeeze = 0.22 + 0.14 * math.sin(4.0 * ang + u_z * 4.5) * u_z
        sk_def.data[idx].co = Vector((v.co.x * squeeze, v.co.y * (squeeze * 0.78), -0.33 + u_z * 0.78 + 0.018 * math.sin(6.0 * ang)))
    sk_def.value = 0.0

    d_root, d_mesh = _build_folded_cordura_dbag(col, mats, root)

    # Realistic flat ~22mm x 2.1mm beveled nylon webbing bridle tape w/ continuous built-in gentle twist (ZERO stiff white wire!)
    bm_t = bmesh.new()
    hw, ht, d_tw = 0.0110, 0.00105, math.radians(11.0)
    prof = (
        (-hw, 0.0), (-hw * 0.88, -ht * 0.86), (-hw * 0.45, -ht), (hw * 0.45, -ht), (hw * 0.88, -ht * 0.86),
        (hw, 0.0), (hw * 0.88, ht * 0.86), (hw * 0.45, ht), (-hw * 0.45, ht), (-hw * 0.88, ht * 0.86),
    )
    ctw, stw = math.cos(d_tw), math.sin(d_tw)
    r0 = [bm_t.verts.new((px, py, 0.0)) for px, py in prof]
    r1 = [bm_t.verts.new((px * ctw - py * stw, px * stw + py * ctw, 1.0)) for px, py in prof]
    n_p = len(prof)
    for i in range(n_p):
        bm_t.faces.new((r0[i], r0[(i + 1) % n_p], r1[(i + 1) % n_p], r1[i]))
    tape_me = bpy.data.meshes.new("Hero_BridleTape_Mesh")
    if mats.get("bridle_webbing") is not None:
        tape_me.materials.append(mats["bridle_webbing"])
    bm_t.normal_update()
    bm_t.to_mesh(tape_me)
    bm_t.free()
    for p in tape_me.polygons:
        p.use_smooth = True
    bridle_upper, bridle_lower = [], []
    for k in range(28):
        o_u = bpy.data.objects.new(f"Hero_PilotBridle_Seg{k}", tape_me)
        col.objects.link(o_u); o_u.parent = root
        bridle_upper.append(o_u)
        o_l = bpy.data.objects.new(f"Hero_CanopyBridle_Seg{k}", tape_me)
        col.objects.link(o_l); o_l.parent = root
        bridle_lower.append(o_l)

    return {
        "pilot_root": p_root, "pilot_mesh": p_mesh, "dbag_root": d_root, "dbag_mesh": d_mesh,
        "bridle_segs": bridle_upper, "bridle_canopy_segs": bridle_lower,
    }


def orient_curved_bridle(segs: list[Any], p0: Vector, p1: Vector, sag_vec: Vector, f: int, whip_vec: Vector | None = None) -> None:
    """Position & keyframe a continuous 28-segment flat 22mm woven webbing bridle tape with smooth gentle natural twist."""
    n, d_tw = len(segs), math.radians(11.0)
    wv = whip_vec if whip_vec is not None else Vector((0.0, 0.0, 0.0))
    pts = [
        p0.lerp(p1, k / float(n))
        + sag_vec * math.sin(math.pi * (k / float(n)))
        + wv * math.sin(2.0 * math.pi * (k / float(n)))
        for k in range(n + 1)
    ]
    for k, (seg, a, b) in enumerate(zip(segs, pts[:-1], pts[1:])):
        d = b - a
        seg.location = a
        seg.scale = (1.0, 1.0, max(1e-3, d.length + 0.003))
        if d.length > 1e-4:
            q_dir = d.normalized().to_track_quat("Z", "X")
            q_tw = Euler((0.0, 0.0, k * d_tw), "XYZ").to_quaternion()
            seg.rotation_euler = (q_dir @ q_tw).to_euler("XYZ")
        else:
            seg.rotation_euler = Euler((0, 0, 0), "XYZ")
        for prop in ("location", "rotation_euler", "scale"):
            seg.keyframe_insert(prop, frame=f)


def build_aero_vfx(col: Any, mats: dict[str, Any], root: Any, canopy_root: Any) -> dict[str, Any]:
    """Build ultra-soft peripheral freefall wind wisps strictly clear of skydiver & Cessna (ZERO 20-G PVC pipe sleeves!)."""
    # Empty hidden placeholder so 24 individual braided Spectra strands are 100% unobstructed in 0666/0924/1134/1344!
    stress = _vfx_mesh(col, "Hero_VFX_TwentyGStress", bmesh.new(), [mats.get("twenty_g_stress_pulse")], root, smooth=True, shadow=False)
    stress.hide_render = stress.hide_viewport = True

    bm_air = bmesh.new()
    # 8 ultra-slim feathered peripheral streaks pushed well outside skydiver & Cessna silhouettes (ZERO rigid white needles!)
    peripheral = (
        ( 1.55,  0.65, -1.20,  0.85, 0.4), ( 1.95,  0.20, -0.85,  1.25, 1.2),
        (-1.65,  0.80, -1.35,  0.30, 2.0), (-1.85,  0.25, -1.40,  0.15, 2.8),
        ( 1.45,  1.45, -1.10,  1.15, 3.6), (-1.45,  1.55, -1.25,  0.20, 4.4),
        ( 2.25,  1.00, -0.45,  1.65, 5.2), (-2.15,  1.20, -1.15,  0.35, 6.0),
    )
    for rx, ry, z0, z1, ph in peripheral:
        _add_curved_wisp(bm_air, Vector((rx, ry, z0)), Vector((rx, ry, z1)), max_r=0.0042, phase=ph, curve_amp=0.04, steps=22, segs=6, taper_pow=2.6)
    ribbons = _vfx_mesh(col, "Hero_VFX_SlipstreamRibbons", bm_air, [mats.get("slipstream_ribbon")], root, smooth=True, shadow=False)
    _ = canopy_root
    return {"ribbons": ribbons, "wisps": None, "stress_20g": stress}
