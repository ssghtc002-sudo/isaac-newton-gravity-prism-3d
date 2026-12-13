"""hero_flame_vfx.py — Curved Roaring Molten Napalm Jet, Multi-Shell AgX Fire Tongues & Soot Wisps (<= 235 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import flamethrower_contract as C  # noqa: E402
import hero_flame_vfx_splash as VS  # noqa: E402
import studio_animation as SA  # noqa: E402


def _set_smooth(mesh: Any) -> None:
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def _link(col: Any, obj: Any, parent: Any | None = None) -> Any:
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def hash_val(seed: float) -> float:
    x = math.sin(seed * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def serpentine_arc_pt(u: float) -> Vector:
    """Clear parabolic gravity-arcing molten napalm centerline with organic viscous liquid undulation (ZERO rigid broomstick!)."""
    p = Vector(C.gel_arc_point(u))
    env = C.smoothstep(0.001, 0.009, u) * (1.0 - 0.80 * C.smoothstep(0.92, 1.0, u))
    whip_y = 0.024 * math.sin(u * 135.0) + 0.012 * math.cos(u * 260.0 + 0.7) + 0.014 * math.sin(u * 42.0)
    # Visible graceful parabolic gravity droop across near-muzzle framing (f=1170) blending smoothly into 100-ft arc
    t_near = C.clamp(u / 0.060, 0.0, 1.0)
    near_drop = -0.175 * (t_near ** 1.75) * (1.0 - C.smoothstep(0.08, 0.34, u))
    whip_z = 0.020 * math.sin(u * 122.0 + 1.1) + 0.010 * math.cos(u * 230.0 - 0.5) + near_drop
    return p + Vector((0.0, env * whip_y, env * whip_z))


def _make_arc_segment_mesh(
    name: str, u0: float, u1: float, r_root: float, r_far: float, mat: Any, col: Any,
    amp: float = 0.24, rings: int = 20, segs: int = 26, seed: float = 0.0,
    z_lift: float = 0.0, flame_crest: bool = False, is_liquid: bool = False,
    open_root: bool = False, taper_end: bool = False, parent: Any | None = None,
    r_mid: float | None = None,
) -> Any:
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat)
    bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap"); up_ref = Vector((0.0, 0.0, 1.0))
    p_start, p_end = serpentine_arc_pt(u0), serpentine_arc_pt(u1)
    tx = (p_end - p_start).normalized(); ty = up_ref.cross(tx)
    ty = ty.normalized() if ty.length > 1e-5 else Vector((0.0, 1.0, 0.0)); tz = tx.cross(ty).normalized()
    rot_m = Matrix((tx, ty, tz)).transposed(); rot_inv = rot_m.transposed(); grid: list[list[Any]] = []
    for ri in range(rings + 1):
        t = ri / float(rings); u = C.lerp(u0, u1, t)
        lift_env = C.smoothstep(0.002, 0.042, u) ** 0.65
        p = serpentine_arc_pt(u) + Vector((0.0, 0.0, z_lift * lift_env))
        tang = (serpentine_arc_pt(min(1.0, u + 0.002)) - serpentine_arc_pt(max(0.0, u - 0.002))).normalized()
        side = tang.cross(up_ref); side = side.normalized() if side.length > 1e-5 else Vector((0.0, 1.0, 0.0)); norm = side.cross(tang).normalized()
        if is_liquid:
            swell = 0.76 + 0.24 * math.sin(u * 420.0 + seed) + 0.16 * math.cos(u * 760.0 - seed * 1.5) + 0.10 * math.sin(u * 1160.0 + seed * 2.3)
        elif flame_crest:
            swell = 0.88 + 0.14 * math.sin(u * 320.0 + seed) + 0.12 * math.cos(u * 580.0 - seed * 1.3) + 0.08 * math.sin(u * 940.0 + seed * 2.1)
        else:
            swell = 0.90 + 0.12 * math.sin(u * 290.0 + seed)
        wall_taper = ((1.0 + 0.24 * C.smoothstep(0.90, 1.0, t)) if is_liquid else (1.0 - 0.76 * C.smoothstep(0.55, 1.0, t))) if taper_end else 1.0
        if r_mid is not None:
            near_r = C.lerp(r_root, r_mid, C.smoothstep(0.010, 0.068, u) ** 0.65)
            base_r = C.lerp(near_r, r_far, C.smoothstep(0.095, 0.85, u))
        else:
            base_r = r_root + (r_far - r_root) * (max(0.0, u) ** 0.48)
        r_u = base_r * swell * wall_taper
        amp_u, row = amp * C.smoothstep(0.004, 0.016, u) * (1.0 if is_liquid else wall_taper), []
        for si in range(segs):
            ang = math.tau * (si / float(segs)) + u * (34.0 if is_liquid else 26.0)
            up_mask = max(0.0, math.sin(ang))
            crest = (1.0 + 0.46 * C.smoothstep(0.012, 0.028, u) * (up_mask ** 1.45) * (0.48 + 0.52 * math.sin(u * 310.0 + ang * 2.0 + seed))) if flame_crest else 1.0
            w = crest * (1.0 + amp_u * (0.52 * math.sin(u * 285.0 + ang * 3.0 + seed) * math.cos(u * 195.0 - ang * 2.0) + 0.34 * math.sin(u * 520.0 + ang * 5.0 - seed) + 0.18 * math.cos(u * 810.0 + ang * 7.0)))
            row.append(bm.verts.new(rot_inv @ ((p - p_start) + (side * math.cos(ang) + norm * math.sin(ang)) * (r_u * w))))
        grid.append(row)
    for ri in range(rings):
        ux0, ux1 = ((ri / float(rings)), ((ri + 1) / float(rings))) if open_root else (1.0, 1.0)
        for si in range(segs):
            sn = (si + 1) % segs; f = bm.faces.new((grid[ri][si], grid[ri + 1][si], grid[ri + 1][sn], grid[ri][sn]))
            for lp, uv in zip(f.loops, ((ux0, 0.0), (ux1, 0.0), (ux1, 0.0), (ux0, 0.0))):
                lp[uv_layer].uv = uv
    for cap in (([bm.faces.new(grid[0][::-1])] if not open_root else []) + [bm.faces.new(grid[rings])]):
        for lp in cap.loops:
            lp[uv_layer].uv = (1.0, 0.0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.location, obj.rotation_euler, obj.visible_shadow = p_start, rot_m.to_euler("XYZ"), False
    if is_liquid and rings >= 36:
        sub = obj.modifiers.new("Subsurf", "SUBSURF"); sub.levels, sub.render_levels = 1, 2
    return _link(col, obj, parent)


def make_billowing_flame_plume(name: str, height: float, rad_x: float, rad_y: float, mat: Any, col: Any, seed: float = 0.0, lean_y: float = 0.0, lean_x: float = -0.10, parent: Any | None = None) -> Any:
    """Ferocious chaotic tapered 3D flame tongue (`UV.y=0..1` jagged wispy tip erosion, ZERO smooth ribbon or balloon edges!)."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    rings, segs, grid = 34, 36, []
    for ri in range(rings + 1):
        u = ri / float(rings)
        waist = 0.78 + 0.22 * math.sin(u * 13.5 + seed) + 0.16 * math.cos(u * 25.0 - seed * 1.4) + 0.10 * math.sin(u * 39.0 + seed * 0.7)
        base_in = max(0.0, u) ** 0.32
        tip_taper = max(0.0, 1.0 - u) ** 0.98
        prof = max(0.003, 1.92 * base_in * tip_taper * waist)
        curl_x = lean_x * (u ** 1.15) + 0.056 * math.sin(u * 9.2 + seed) * (u ** 0.85) + 0.028 * math.cos(u * 18.5 - seed) * u
        curl_y = lean_y * (u ** 1.18) + 0.105 * math.sin(u * 7.8 + seed * 1.7) * (u ** 0.90) + 0.044 * math.cos(u * 16.5 + seed * 0.9) * u
        row = []
        for si in range(segs):
            ang = math.tau * (si / float(segs)) + 1.85 * u * (1.0 if lean_y >= 0.0 else -1.0)
            billow = (1.0 + 0.34 * math.sin(ang * 3.0 + u * 12.5 + seed) + 0.26 * math.cos(ang * 5.0 - u * 18.0 + seed * 1.3)
                      + 0.18 * math.sin(ang * 7.0 + u * 24.0 - seed) + 0.12 * math.cos(ang * 9.0 - u * 31.0 + seed * 0.8))
            dx_v = rad_x * prof * billow * math.cos(ang)
            if dx_v > 0.0 and lean_x < 0.0:
                dx_v *= 0.30  # Flatten +X wall-facing side so wall flames stay cleanly in front of concrete!
            row.append(bm.verts.new((curl_x + dx_v, curl_y + rad_y * prof * billow * math.sin(ang), u * height)))
        grid.append(row)
    for ri in range(rings):
        u0, u1 = ri / float(rings), (ri + 1) / float(rings)
        for si in range(segs):
            sn = (si + 1) % segs; f = bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
            for lp, uv in zip(f.loops, ((1.0, u0), (1.0, u0), (1.0, u1), (1.0, u1))):
                lp[uv_layer].uv = uv
    for cap, uy in ((bm.faces.new(grid[0][::-1]), 0.0), (bm.faces.new(grid[rings]), 1.0)):
        for lp in cap.loops:
            lp[uv_layer].uv = (1.0, uy)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; return _link(col, obj, parent)


def make_viscous_splat(name: str, scale_xyz: tuple[float, float, float], mat: Any, col: Any, subdiv: int = 4, amp: float = 0.08, seed: float = 0.0, bulbous_drip: bool = False, smooth_pool: bool = False, parent: Any | None = None) -> Any:
    """Ultra-thin flush-seated pitted pitch-black petroleum-tar film or slender gravity-stretched oily rivulet (ZERO cutout edge!)."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        p = v.co
        if smooth_pool:
            ang = math.atan2(p.z, p.y)
            lobe = 0.72 + 0.26 * math.sin(ang * 2.0 + seed) + 0.20 * math.cos(ang * 3.0 - seed * 1.4) + 0.16 * math.sin(ang * 5.0 + seed * 2.2) + 0.11 * math.cos(ang * 7.0 - seed * 0.9) + 0.08 * math.sin(ang * 11.0 + seed * 1.7)
            pit = 1.0 + amp * (0.55 * math.sin(p.y * 9.5 + seed) * math.cos(p.z * 8.8 - seed) + 0.35 * math.sin(p.y * 19.0 - p.z * 17.0 + seed))
            meniscus = (max(0.0, -p.x)) ** 0.85
            v.co = Vector((-meniscus * scale_xyz[0] * max(0.35, pit), p.y * lobe * scale_xyz[1], p.z * lobe * scale_xyz[2]))
        elif bulbous_drip:
            u_dn = C.clamp(0.5 * (1.0 - p.z), 0.0, 1.0)  # 0 at top -> 1 at tapering gravity tip
            width = max(0.08, (1.05 - 0.58 * u_dn) * (1.0 - 0.62 * C.smoothstep(0.76, 1.0, u_dn)) + 0.16 * math.sin(u_dn * 11.0 + seed) * (1.0 - u_dn))
            meander = 0.26 * math.sin(p.z * 3.4 + seed) * (1.0 - p.z * p.z)
            meniscus = (max(0.0, -p.x)) ** 0.82
            v.co = Vector((-meniscus * scale_xyz[0] * (0.45 + 0.55 * width), (p.y * width + meander) * scale_xyz[1], p.z * scale_xyz[2]))
        else:
            d = 1.0 + amp * 0.55 * math.sin(p.y * 4.2 + seed) * math.cos(p.z * 4.2 - seed)
            v.co = Vector((p.x * scale_xyz[0] * d, p.y * scale_xyz[1] * d, p.z * scale_xyz[2] * d))
    for f in bm.faces:
        for lp in f.loops:
            lp[uv_layer].uv = (1.0, 0.0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False
    if smooth_pool or bulbous_drip:
        sub = obj.modifiers.new("Subsurf", "SUBSURF"); sub.levels, sub.render_levels = 1, 2
    return _link(col, obj, parent)


def make_soot_wisp(name: str, height: float, radius: float, mat: Any, col: Any, seed: float, drift_x: float = -0.14) -> Any:
    """Closed tapered dark hydrocarbon smoke plume with full UVMap (uv.y=0..1) fading cleanly to alpha=0.0."""
    mesh = bpy.data.meshes.new(name); mesh.materials.append(mat); bm = bmesh.new(); uv_layer = bm.loops.layers.uv.new("UVMap")
    rings, segs, grid = 20, 20, []
    for ri in range(rings + 1):
        u = ri / float(rings)
        r = max(0.02 * radius, radius * (0.20 + 1.38 * math.sin(math.pi * (u ** 0.78)) * (1.0 - 0.28 * u)))
        dx, dy = drift_x * u + 0.14 * u * math.sin(u * 4.0 + seed), 0.18 * u * math.cos(u * 3.4 - seed)
        grid.append([bm.verts.new((dx + r * math.cos(math.tau * s / segs + 1.8 * u), dy + r * math.sin(math.tau * s / segs + 1.8 * u), u * height)) for s in range(segs)])
    for ri in range(rings):
        u0, u1 = ri / float(rings), (ri + 1) / float(rings)
        for si in range(segs):
            sn = (si + 1) % segs; f = bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
            for lp, uv in zip(f.loops, ((si / segs, u0), (sn / segs, u0), (sn / segs, u1), (si / segs, u1))):
                lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); _set_smooth(mesh)
    obj = bpy.data.objects.new(name, mesh); obj.visible_shadow = False; return _link(col, obj, None)


def make_point_light(name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, col: Any, spec_fac: float = 0.24, hide_glossy: bool = False) -> Any:
    ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.energy, ld.shadow_soft_size = rgb, 0.0, radius
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = float(spec_fac)
    lo = bpy.data.objects.new(name, ld); lo.location = loc
    if hide_glossy and hasattr(lo, "visible_glossy"):
        lo.visible_glossy = False
    return _link(col, lo, None)


def _build_gel_rope_arc(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], list[Any], list[Any], list[Any]]:
    """Gravity-arcing beaded dark crude-tar core + seamless pilot-to-fire transition + rich dark charcoal upper soot wisps."""
    cores, flames, wisps, veils, n_segs = [], [], [], [], 24
    f_ign, f_hit = float(C.EV["muzzle_ignite"]), float(C.EV["concrete_splash"])
    liq_mat, core_mat = mats["burning_liquid_core"], mats["burning_gel_core"]
    veil_mat = mats.get("burning_gel_veil", mats["burning_gel_rope"])
    plume_soot_mat = mats.get("plume_soot_wisp", mats["soot_wisp"])
    for idx in range(n_segs):
        u0 = 0.0 if idx == 0 else max(0.0, idx / float(n_segs) - 0.005)
        u1 = min(1.0, (idx + 1) / float(n_segs) + 0.005)
        # Delay flame bloom past blue pilot cone (~0.35-0.45m) so pressurized pitch-black crude-tar jet is unmistakable!
        u0_c, u0_f, u0_v = (0.0115, 0.0138, 0.0168) if idx == 0 else (u0, u0, u0)
        u1_f = 0.9960 if idx == n_segs - 1 else u1
        f_on, f_off = int(round(C.lerp(f_ign, f_hit, u0))), min(C.TOTAL_FRAMES, int(round(1605.0 + 65.0 * u1)) + 4)
        hi_r = 68 if idx in (0, n_segs - 1) else (38 if idx in (1, n_segs - 2) else 20)
        s_liq = mats.get("muzzle_tar_jet", liq_mat) if idx < 2 else liq_mat
        s_core = mats.get("muzzle_gel_core", core_mat) if idx < 2 else core_mat
        s_rope = mats.get("muzzle_gel_rope", mats["burning_gel_rope"]) if idx < 2 else mats["burning_gel_rope"]
        s_veil = mats.get("muzzle_gel_veil", veil_mat) if idx < 2 else veil_mat
        liq = _make_arc_segment_mesh(f"VFX_LiquidFuelCore_{idx:02d}", u0, u1, 0.0155, 0.036, s_liq, col, amp=0.34, rings=hi_r, segs=32, seed=2.3 + idx * 0.8, z_lift=0.0, is_liquid=True, open_root=(idx == 0), taper_end=(idx == n_segs - 1), parent=parent, r_mid=0.025)
        hot_core = _make_arc_segment_mesh(f"VFX_BurningRopeCore_{idx:02d}", u0_c, u1_f, 0.020, 0.056, s_core, col, amp=0.40, rings=hi_r, segs=32, seed=1.1 + idx * 0.9, z_lift=0.036, flame_crest=True, open_root=(idx == 0), taper_end=(idx == n_segs - 1), parent=parent, r_mid=0.115)
        flame = _make_arc_segment_mesh(f"VFX_BurningRope_{idx:02d}", u0_f, u1_f, 0.030, 0.112, s_rope, col, amp=0.46, rings=hi_r, segs=32, seed=0.4 + idx * 0.7, z_lift=0.092, flame_crest=True, open_root=(idx == 0), taper_end=(idx == n_segs - 1), parent=parent, r_mid=0.205)
        veil = _make_arc_segment_mesh(f"VFX_BurningOuterVeil_{idx:02d}", u0_v, u1_f, 0.040, 0.165, s_veil, col, amp=0.50, rings=hi_r, segs=32, seed=3.7 + idx * 1.1, z_lift=0.155, flame_crest=True, open_root=(idx == 0), taper_end=(idx == n_segs - 1), parent=parent, r_mid=0.270)
        for obj in (hot_core, flame, veil):
            if hasattr(obj, "visible_glossy"):
                obj.visible_glossy = False
        for obj in (liq, hot_core, flame, veil):
            SA.keyframe_visibility(obj, [(f_on, f_off)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set([f_on, min(C.TOTAL_FRAMES, f_on + 8), f_off - 10, f_off]) | set(range(f_on, f_off, 16))):
            ramp = C.smoothstep(float(f_on), float(f_on + 8), float(fi))
            tail = 1.0 - C.smoothstep(float(f_off - 10), float(f_off), float(fi))
            rad_s = max(0.10, tail * (0.45 + 0.55 * ramp))
            sc = (max(0.08, ramp), rad_s, rad_s)
            for obj in (liq, hot_core, flame, veil):
                obj.scale = sc; obj.keyframe_insert("scale", frame=fi)
        cores.extend((liq, hot_core)); flames.append(flame); veils.append(veil)

    # 8 staggered forward-swept chaotic flame licks starting cleanly past exposed black crude-tar jet (integrated dark soot tips!)
    for ti, (u_t, h_t, rx_t, ry_t, dz_t, lx_t, ry_deg, use_core) in enumerate((
        (0.0102, 0.17, 0.036, 0.032,  0.018, +0.16, 50.0, False),
        (0.0132, 0.34, 0.085, 0.078,  0.010, +0.24, 34.0, True),
        (0.0172, 0.52, 0.125, 0.110,  0.025, +0.30, 32.0, False),
        (0.0225, 0.68, 0.155, 0.135,  0.035, +0.34, 30.0, True),
        (0.0290, 0.80, 0.180, 0.155,  0.040, +0.36, 28.0, False),
        (0.0365, 0.90, 0.200, 0.175,  0.045, +0.36, 28.0, False),
        (0.0455, 0.98, 0.215, 0.185,  0.040, +0.38, 26.0, True),
        (0.0555, 1.04, 0.220, 0.190,  0.035, +0.36, 26.0, False),
    )):
        f_on = int(round(C.lerp(f_ign, f_hit, u_t)))
        px, py, pz = serpentine_arc_pt(u_t)
        t_mat = mats.get("muzzle_tongue_core", core_mat) if (use_core and ti < 3) else mats.get("arc_tongue_fire", mats["burning_gel_rope"])
        tg = make_billowing_flame_plume(
            f"VFX_ArcBillowTongue_{ti:02d}", h_t, rx_t, ry_t, t_mat, col,
            seed=5.2 + ti * 1.9, lean_y=0.07 * math.sin(ti * 1.7), lean_x=lx_t, parent=parent,
        )
        tg.location, tg.rotation_euler = (px, py, pz + dz_t), (0.0, math.radians(ry_deg), 0.0)
        if hasattr(tg, "visible_glossy"):
            tg.visible_glossy = False
        SA.keyframe_visibility(tg, [(f_on, 1620)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(f_on, 1621, 12)) | {f_on, 1170, 1620}):
            pulse = 0.88 + 0.18 * math.sin(fi * 0.52 + ti * 1.4)
            ramp = C.smoothstep(float(f_on), float(f_on + 8), float(fi)) * (1.0 - C.smoothstep(1595.0, 1620.0, float(fi)))
            s_v = max(0.05, ramp * pulse)
            tg.scale = (s_v, s_v, max(0.05, ramp * (0.90 + 0.16 * math.cos(fi * 0.45 + ti))))
            tg.keyframe_insert("scale", frame=fi)
        veils.append(tg)

    # Mid-flight arc trail soot wisps ONLY for f >= 1380 (ZERO detached floating ovoid smoke blobs in f=1170; wall smoke untouched!)
    for si, (u_s, h_s, r_s, z_off) in enumerate((
        (0.160, 0.90, 0.185, 0.28), (0.280, 0.96, 0.200, 0.22),
        (0.420, 1.05, 0.220, 0.18), (0.580, 1.15, 0.240, 0.16), (0.740, 1.20, 0.250, 0.16), (0.880, 1.15, 0.240, 0.16),
    )):
        f_on = max(1380, int(round(C.lerp(f_ign, f_hit, u_s))) + 4)
        px, py, pz = serpentine_arc_pt(u_s)
        wisp = make_soot_wisp(f"VFX_SootWisp_{si:02d}", h_s, r_s, plume_soot_mat, col, si * 1.7 + 0.5, drift_x=0.28)
        wisp.location = (px, py, pz + z_off)
        SA.keyframe_visibility(wisp, [(min(C.TOTAL_FRAMES, f_on), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        for fi in sorted(set(range(f_on, C.TOTAL_FRAMES + 1, 24)) | {min(C.TOTAL_FRAMES, f_on), C.TOTAL_FRAMES}):
            wisp.location = (px + 0.04 * math.sin(fi * 0.04 + si), py + 0.05 * math.sin(fi * 0.05 + si), pz + z_off + 0.06 * math.sin(fi * 0.07 + si))
            wisp.keyframe_insert("location", frame=fi)
        wisps.append(wisp)
    return cores, flames, wisps, veils


def build_flame_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    arc_root, wall_root = local_roots.get("vfx") or local_roots.get("hero"), local_roots.get("hero")
    cores, flames, wisps, veils = _build_gel_rope_arc(col, mats, arc_root)
    splash = VS.build_concrete_splash_and_drips(col, mats, wall_root, sys.modules[__name__])
    sparks = VS.build_sparks_and_droplets(col, mats, sys.modules[__name__])
    print(f"[hero_flame_vfx] Built {len(flames)} curved molten napalm segs, {len(veils)} organic veils, {len(wisps)} soot wisps & {len(sparks)} sparks.", flush=True)
    return {
        "gel_cores": cores, "flame_segments": flames, "arc_tongues": veils,
        "soot_wisps": wisps, "muzzle_roar": flames[0], "sparks": sparks,
        "lights": (splash["wall_light"],), **splash,
    }
