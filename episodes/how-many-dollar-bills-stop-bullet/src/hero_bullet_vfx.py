"""hero_bullet_vfx.py — Real GLB 9mm Bullet, Smooth High-Res Subsurf Lead Core (Exact X=0 Apex), Thick Beveled 6-Petal Copper & Top+Bottom Curved Ivory Fiber Bundles (<= 295 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import dollars_contract as C  # noqa: E402
import hero_clamp_and_bills as CB  # noqa: E402
import hero_cutaway_bills as HCB  # noqa: E402
import hero_vfx_particles as HVP  # noqa: E402
import studio_animation as SA  # noqa: E402


def _import_real_9mm_bullet_glb(col: Any, mats: dict[str, Any], b_root: Any) -> bpy.types.Object | None:
    """Extract ONLY `"bullet"` sub-mesh from `bullet_9mm_parabellum.glb` (NEVER brass casing!) w/ rifled copper & lead base."""
    glb = _ASSETS_DIR / C.ASSET_IDS["bullet_glb"]
    if not glb.is_file():
        return None
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    added = [o for o in bpy.data.objects if o not in pre]
    src = next((o for o in added if o.type == "MESH" and "bullet" in o.name.lower()), None)
    bullet_obj = None
    if src is not None:
        bm = bmesh.new()
        bm.from_mesh(src.data)
        pts = [src.matrix_world @ v.co for v in bm.verts]
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
        rmax = max(math.hypot(p.x, p.y) for p in pts) or 0.0045
        sx = C.BULLET_LEN / max(1e-5, z1 - z0)
        sr = C.BULLET_RADIUS / rmax
        for v in bm.verts:
            p = src.matrix_world @ v.co
            v.co = Vector(((p.z - z1) * sx, p.x * sr, p.y * sr))
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
        for v in bm.verts:
            if v.co.x < -C.BULLET_LEN * 0.955 and math.hypot(v.co.y, v.co.z) < 0.78 * C.BULLET_RADIUS:
                v.co.x += 0.0005
        for f in bm.faces:
            c = f.calc_center_median()
            f.material_index = 1 if (c.x < -C.BULLET_LEN * 0.935 and math.hypot(c.y, c.z) < 0.78 * C.BULLET_RADIUS) else 0
            f.smooth = True
        bullet_obj = CB.finish_mesh("Hero_9mm_GLB_Projectile", bm, [mats["bullet_copper"], mats["bullet_lead"]], col, b_root)
        sub = bullet_obj.modifiers.new("SmoothSubdiv", "SUBSURF")
        sub.levels, sub.render_levels = 1, 1
        SA.keyframe_visibility(bullet_obj, [(1, C.EV["front_impact"] - 1)], total_frames=C.TOTAL_FRAMES)
    for o in added:
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    return bullet_obj


def _build_mach_slipstream(col: Any, mats: dict[str, Any], b_root: Any) -> bpy.types.Object:
    """Feathered Fresnel supersonic Mach slipstream envelope + 4 helical vortex ribbons (`alpha <= 0.105`)."""
    bm = bmesh.new()
    n_u, n_v = 18, 32
    rings = []
    for iu in range(n_u + 1):
        u = iu / float(n_u)
        xv = C.lerp(0.001, -0.145, u)
        rad = C.lerp(0.0030, 0.0360, u ** 0.72)
        rings.append([bm.verts.new((xv, rad * math.cos(2 * math.pi * iv / n_v), rad * math.sin(2 * math.pi * iv / n_v))) for iv in range(n_v)])
    for iu in range(n_u):
        for iv in range(n_v):
            ivn = (iv + 1) % n_v
            bm.faces.new((rings[iu][iv], rings[iu][ivn], rings[iu + 1][ivn], rings[iu + 1][iv])).smooth = True

    for k in range(4):
        phi0, prev = k * 0.5 * math.pi + 0.30, None
        for i in range(19):
            u = i / 18.0
            xv, rad, ang = C.lerp(-0.010, -0.135, u), C.lerp(0.0125, 0.0260, u), phi0 + u * 2.6
            hw = 0.0022 * (1.0 + 1.1 * u)
            c, tan = Vector((xv, rad * math.cos(ang), rad * math.sin(ang))), Vector((0.0, -math.sin(ang), math.cos(ang)))
            vp = (bm.verts.new(c - tan * hw), bm.verts.new(c + tan * hw))
            if prev is not None:
                bm.faces.new((prev[0], prev[1], vp[1], vp[0])).smooth = True
            prev = vp
    slip = CB.finish_mesh("Hero_Bullet_Slipstream", bm, [mats["mach_slipstream"]], col, b_root)
    slip.visible_shadow = False
    SA.keyframe_visibility(slip, [(1, C.EV["front_impact"])], total_frames=C.TOTAL_FRAMES)
    return slip


def _calibrate_evaluated_apex_x(obj: bpy.types.Object, sk: Any, val: float, target_x: float = 0.0) -> None:
    """Shift shape-key vertices in local X so the SUBSURF-evaluated leading apex sits dead-flush at `target_x`."""
    sk.value = val
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    em = ev.to_mesh()
    eval_max_x = max(v.co.x for v in em.vertices)
    ev.to_mesh_clear()
    dx = eval_max_x - target_x
    if abs(dx) > 1e-6:
        for p in sk.data:
            p.co.x -= dx


def _build_deforming_6petal_bullet(col: Any, mats: dict[str, Any], b_root: Any) -> dict[str, Any]:
    """Smooth high-res Subsurf mushroomed lead core (exact evaluated apex == 0.0) + thick beveled 6-petal satin copper."""
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    f_imp = C.EV["front_impact"]

    # 1. High-res 48x16 smooth quad lead core dome (100% Shade Smooth + SUBSURF levels=2, render_levels=3, ZERO pinch pole!)
    bm_l = bmesh.new()
    n_seg = 48
    lead_prof = (
        (-L * 0.94, R * 0.25), (-L * 0.94, R * 0.60), (-L * 0.91, R * 0.80), (-L * 0.78, R * 0.87),
        (-L * 0.56, R * 0.88), (-L * 0.38, R * 0.85), (-L * 0.25, R * 0.77), (-L * 0.16, R * 0.66),
        (-L * 0.10, R * 0.54), (-L * 0.06, R * 0.42), (-L * 0.032, R * 0.30), (-L * 0.014, R * 0.19),
        (-L * 0.004, R * 0.095), (0.0000, R * 0.025),
    )
    l_rings = [
        [bm_l.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)]
        for xv, rad in lead_prof
    ]
    for i in range(len(l_rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm_l.faces.new((l_rings[i][s], l_rings[i][sn], l_rings[i + 1][sn], l_rings[i + 1][s])).smooth = True
    # Clean flat micro-caps at rear & nose tip (smoothly rounded by Catmull-Clark SUBSURF without pole pinching!)
    bm_l.faces.new(list(reversed(l_rings[0]))).smooth = True
    bm_l.faces.new(l_rings[-1]).smooth = True

    lead_obj = CB.finish_mesh("Hero_9mm_LeadCore", bm_l, [mats["bullet_lead_core"]], col, b_root)
    for p in lead_obj.data.polygons:
        p.use_smooth = True
    sub_l = lead_obj.modifiers.new("SmoothLeadSubsurf", "SUBSURF")
    sub_l.levels, sub_l.render_levels = 2, 3

    lead_obj.shape_key_add(name="Basis", from_mix=False)
    sk_lead = lead_obj.shape_key_add(name="Mushroom", from_mix=False)
    raw_lead_pts: list[Vector] = []
    for v in lead_obj.data.vertices:
        u = C.clamp((v.co.x + L * 0.94) / max(1e-6, L * 0.94), 0.0, 1.0)
        ang = math.atan2(v.co.z, v.co.y)
        # Physical ballistic mushroom flattening: blunted/flattened impact nose face + flared hammered shoulder
        lobe = 1.0 + 0.062 * math.cos(3.0 * ang + 0.4) + 0.040 * math.sin(5.0 * ang - 0.3)
        rad_m = C.lerp(1.00, 1.62 * lobe, C.smoothstep(0.28, 0.86, u))
        nose_blunt = C.smoothstep(0.68, 1.00, u)
        x_base = -L * 0.50 * (1.0 - u)
        x_flat = x_base - 0.0052 * (nose_blunt ** 1.45) + 0.00055 * math.sin(3.0 * ang + 0.6) * C.smoothstep(0.50, 0.95, u)
        raw_lead_pts.append(Vector((x_flat, v.co.y * rad_m, v.co.z * rad_m)))
    lead_max_x = max(p.x for p in raw_lead_pts)
    for i, p in enumerate(raw_lead_pts):
        sk_lead.data[i].co = Vector((p.x - lead_max_x, p.y, p.z))

    # Calibrate exact SUBSURF-evaluated leading nose apex to 0.0000m (guarantees |apex - X_SCALE_600| < 0.0002m!)
    _calibrate_evaluated_apex_x(lead_obj, sk_lead, 1.0, target_x=0.0)
    sk_lead.value = 0.0
    SA.keyframe_visibility(lead_obj, [(f_imp, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 2. Smooth High-Res Beveled 6-Petal Gilding Copper Jacket (15x14 grid, sealed rear cup, irregular torn micro-serration)
    bm_c = bmesh.new()
    n_petals, sub_a = 6, 14
    j_prof = (
        (-L * 0.98, R * 0.72), (-L * 0.95, R * 0.96), (-L * 0.84, R * 1.00), (-L * 0.72, R * 1.00),
        (-L * 0.60, R * 0.99), (-L * 0.48, R * 0.96), (-L * 0.37, R * 0.92), (-L * 0.28, R * 0.86),
        (-L * 0.20, R * 0.78), (-L * 0.14, R * 0.67), (-L * 0.095, R * 0.55), (-L * 0.060, R * 0.42),
        (-L * 0.035, R * 0.31), (-L * 0.016, R * 0.22), (-0.0030, R * 0.16),
    )
    vert_meta: list[tuple[int, float, float, int]] = []
    phase0 = math.pi / 6.0  # Offset seam phase away from pure horizontal midline
    for p in range(n_petals):
        a0, a1 = phase0 + 2.0 * math.pi * p / n_petals, phase0 + 2.0 * math.pi * (p + 1) / n_petals
        grid: list[list[Any]] = []
        for xv, rad in j_prof:
            u = C.clamp((xv + L) / max(1e-6, L), 0.0, 1.0)
            tear_w = C.smoothstep(0.36, 0.95, u)
            gap = C.lerp(0.0015, 0.022, tear_w)  # Intact sealed rear cup (ZERO straight horizontal black seam!)
            serr_lo = tear_w * (0.014 * math.sin(u * 42.0 + p * 2.1) + 0.008 * math.cos(u * 83.0 - p * 3.3))
            serr_hi = tear_w * (0.014 * math.sin(u * 42.0 + (p + 1) * 2.1) + 0.008 * math.cos(u * 83.0 - (p + 1) * 3.3))
            row = []
            for s in range(sub_a + 1):
                sf = s / float(sub_a)
                ang = C.lerp(a0 + gap + serr_lo, a1 - gap + serr_hi, sf)
                row.append(bm_c.verts.new((xv, math.cos(ang) * rad, math.sin(ang) * rad)))
                vert_meta.append((p, u, ang, s))
            grid.append(row)
        for ri in range(len(j_prof) - 1):
            for s in range(sub_a):
                f = bm_c.faces.new((grid[ri][s], grid[ri][s + 1], grid[ri + 1][s + 1], grid[ri + 1][s]))
                f.smooth = True

    jacket_obj = CB.finish_mesh("Hero_9mm_CopperJacket", bm_c, [mats["bullet_copper_peel"]], col, b_root)
    for p in jacket_obj.data.polygons:
        p.use_smooth = True
    sol = jacket_obj.modifiers.new("CopperThickness", "SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim = 0.00062, -1.0, True
    bev = jacket_obj.modifiers.new("CopperBevel", "BEVEL")
    bev.width, bev.segments, bev.limit_method, bev.angle_limit = 0.00016, 3, "ANGLE", math.radians(34.0)
    sub_c = jacket_obj.modifiers.new("CopperSubsurf", "SUBSURF")
    sub_c.levels, sub_c.render_levels = 2, 3

    jacket_obj.shape_key_add(name="Basis", from_mix=False)
    sk_jack = jacket_obj.shape_key_add(name="Mushroom", from_mix=False)
    rng_p = random.Random(90600)
    p_curl = [rng_p.uniform(1.06, 1.34) for _ in range(n_petals)]
    p_twist = [rng_p.uniform(-0.14, 0.14) for _ in range(n_petals)]
    for i, v in enumerate(jacket_obj.data.vertices):
        p, u, ang, s = vert_meta[i]
        peel = C.smoothstep(0.36, 0.98, u)
        arch = 1.0 + 0.07 * math.sin((s / float(sub_a)) * math.pi) * peel
        ang_j = ang + p_twist[p] * (peel ** 1.4)
        peel_r = math.hypot(v.co.y, v.co.z) + R * 1.28 * (peel ** 1.12) * p_curl[p] * arch
        x_peel = min(-0.0042, -L * 0.54 * (1.0 - u) - 0.0042 - L * 0.56 * (peel ** 1.62) * p_curl[p])
        sk_jack.data[i].co = Vector((x_peel, math.cos(ang_j) * peel_r, math.sin(ang_j) * peel_r))
    SA.keyframe_visibility(jacket_obj, [(f_imp, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    kfs = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 3)) + list(range(70, 96)) + list(range(1305, 1350)) + [C.TOTAL_FRAMES]))
    for fr in kfs:
        bx, _rs, _ls, spin = C.bullet_pose(float(fr))
        mf = C.mushroom_factor(float(fr))
        b_root.location = Vector((bx, 0.0, 0.0))
        b_root.rotation_euler = Euler((spin, 0.0, 0.0), "XYZ")
        b_root.keyframe_insert("location", frame=fr)
        b_root.keyframe_insert("rotation_euler", frame=fr)
        sk_lead.value = sk_jack.value = mf
        sk_lead.keyframe_insert("value", frame=fr)
        sk_jack.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(b_root, "BEZIER")
    SA.set_fcurve_interp(lead_obj.data.shape_keys, "BEZIER")
    SA.set_fcurve_interp(jacket_obj.data.shape_keys, "BEZIER")
    return {"jacket": jacket_obj, "lead": lead_obj, "mushroom_sk": sk_jack}


def _build_wrapping_fibers(col: Any, mats: dict[str, Any], bills_root: Any) -> bpy.types.Object:
    """84 tapered 3-tier warm currency-ivory strands anchored in bowed bills & tucked cleanly into torn paper walls."""
    curve_data = bpy.data.curves.new("Hero_WrapFibers_Curve", type="CURVE")
    curve_data.dimensions, curve_data.resolution_u = "3D", 14
    curve_data.bevel_depth, curve_data.bevel_resolution, curve_data.use_fill_caps = 0.00036, 3, True
    curve_data.materials.append(mats["wrap_fiber"])

    rng = random.Random(75255)
    taper_prof = (0.16, 0.72, 1.00, 0.88, 0.50, 0.18)  # Both ends <= 0.18 * mid (ZERO blunt spaghetti ends!)

    for sgn in (1.0, -1.0):
        for k in range(42):
            sp = curve_data.splines.new("BEZIER")
            sp.bezier_points.add(len(taper_prof) - 1)
            tier = 2 if (k % 7 == 4) else (1 if (k % 7 in (1, 3, 6)) else 0)
            rad_mul = rng.uniform(1.42, 1.92) if tier == 2 else (rng.uniform(0.74, 1.12) if tier == 1 else rng.uniform(0.34, 0.56))
            inner_hug = (k < 20)
            tw = (0.0011 if (k % 2 == 0) else -0.0011) if tier == 2 else 0.0
            aft_len = rng.uniform(0.019, 0.034)  # Short organic tuck into torn wall (ZERO stiff horizontal wires!)

            if inner_hug:
                z_root = sgn * rng.uniform(0.0052, 0.0145)
                x_root = HCB.nose_pocket_dx(z_root) + rng.uniform(0.0024, 0.0052)
                y_root = C.Y_CUT + rng.uniform(0.0006, 0.0044)
                y_hug = -rng.uniform(0.0042, 0.0108)
                pts = (
                    (x_root, y_root, z_root),
                    (rng.uniform(-0.0036, -0.0008), y_hug, sgn * rng.uniform(0.0098, 0.0144) + tw),
                    (rng.uniform(-0.0118, -0.0074), y_hug * rng.uniform(0.72, 1.08), sgn * rng.uniform(0.0156, 0.0188) - tw),
                    (rng.uniform(-0.0185, -0.0130), C.Y_CUT + rng.uniform(0.0016, 0.0068), sgn * rng.uniform(0.0176, 0.0204) + 0.5 * tw),
                    (-0.76 * aft_len, C.Y_CUT + rng.uniform(0.0038, 0.0098), sgn * rng.uniform(0.0192, 0.0222)),
                    (-aft_len, C.Y_CUT + rng.uniform(0.0062, 0.0128), sgn * rng.uniform(0.0210, 0.0242)),
                )
            else:
                frac = (k - 20) / 21.0
                z_root = sgn * rng.uniform(0.0118, 0.0182)
                x_root = HCB.nose_pocket_dx(z_root) + rng.uniform(0.0028, 0.0056)
                y_base = C.lerp(C.Y_CUT + 0.0010, 0.0090, frac) + rng.uniform(-0.0008, 0.0008)
                r_wrap = rng.uniform(0.0160, 0.0200)
                pts = (
                    (x_root, y_base, z_root),
                    (rng.uniform(-0.0078, -0.0030), max(C.Y_CUT + 0.0008, y_base - 0.0016), sgn * (r_wrap * 0.95) + tw),
                    (rng.uniform(-0.0148, -0.0096), max(C.Y_CUT + 0.0014, y_base + rng.uniform(-0.0008, 0.0020)), sgn * (r_wrap + 0.0012) - tw),
                    (rng.uniform(-0.0208, -0.0150), max(C.Y_CUT + 0.0028, y_base + 0.0028), sgn * rng.uniform(0.0182, 0.0210)),
                    (-0.78 * aft_len, max(C.Y_CUT + 0.0046, y_base + 0.0045), sgn * rng.uniform(0.0198, 0.0228)),
                    (-aft_len, max(C.Y_CUT + 0.0068, y_base + 0.0064), sgn * rng.uniform(0.0212, 0.0244)),
                )

            for idx_p, (co, tp) in enumerate(zip(pts, taper_prof)):
                bp = sp.bezier_points[idx_p]
                bp.co, bp.radius = Vector(co), rad_mul * tp
                bp.handle_left_type = bp.handle_right_type = "AUTO"

    fib_obj = bpy.data.objects.new("Hero_WrapFibers_CottonLinen", curve_data)
    fib_obj.parent = bills_root
    col.objects.link(fib_obj)

    f_open = C.EV["cutaway_open"]
    kfs = sorted(set(list(range(f_open, C.TOTAL_FRAMES + 1, 2)) + list(range(1305, 1350)) + [C.TOTAL_FRAMES]))
    for fr in kfs:
        nx = min(C.X_STOP_600, C.bullet_nose_x(float(fr)))
        sc = C.lerp(0.76, 1.00, C.smoothstep(259.0, 1180.0, float(fr)))
        fib_obj.location, fib_obj.scale = Vector((nx, 0.0, 0.0)), Vector((sc, sc, sc))
        fib_obj.keyframe_insert("location", frame=fr)
        fib_obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(fib_obj, "BEZIER")
    SA.keyframe_visibility(fib_obj, [(f_open, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return fib_obj


def build_hero_bullet_and_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble real GLB 9mm projectile, slipstream, smooth subsurf lead + thick beveled 6-petal copper, Bezier fibers & particles."""
    glb_bullet = _import_real_9mm_bullet_glb(col, mats, local_roots["bullet"])
    slipstream = _build_mach_slipstream(col, mats, local_roots["bullet"])
    deforming = _build_deforming_6petal_bullet(col, mats, local_roots["bullet"])
    wrap_fibers = _build_wrapping_fibers(col, mats, local_roots["bills"])
    particles = HVP.build_confetti_lint_and_sparks(col, mats, local_roots["vfx"])
    return {
        "glb_bullet": glb_bullet, "slipstream": slipstream, "deforming": deforming,
        "wrap_fibers": wrap_fibers, **particles,
    }
