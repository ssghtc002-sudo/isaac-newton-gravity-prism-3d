"""hero_taser_vfx.py — V3 Multi-Layered Cyan-White Plasma Arcs (Em 22), Cyan Bounce Lights (15-18W), Zero Stray Shoulder Arcs & N2 Plumes."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import studio_animation as SA
import taser_contract as C


def _det_rand(seed: int) -> float:
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return (x - math.floor(x)) * 2.0 - 1.0


def _chest_front_y(x: float, z: float, y_ref: float, proud: float = 0.005) -> float:
    """Contoured anterior fitted-jersey surface relative to welded chest probe Y."""
    y_ctr = y_ref + 0.36 * ((z - 1.22) ** 2) + (0.60 * ((z - 1.32) ** 2) if z > 1.32 else 0.0)
    return y_ctr + 1.85 * (x * x) - proud


def _fractal_surface_pts(
    p0: Vector, p1: Vector, depth: int, jitter: float, seed: int, y_ref: float, hug_surface: bool = True, proud: float = 0.006,
) -> list[Vector]:
    """Recursive midpoint-displacement high-voltage jagged plasma filament hugging the anterior jersey."""
    pts, step_j = [p0.copy(), p1.copy()], jitter
    seg_dir = (p1 - p0).normalized() if (p1 - p0).length > 1e-6 else Vector((0.0, 0.0, -1.0))
    perp_xz = Vector((-seg_dir.z, 0.0, seg_dir.x))
    if perp_xz.length < 1e-4: perp_xz = Vector((1.0, 0.0, 0.0))
    else: perp_xz.normalize()
    for lvl in range(depth):
        nxt = [pts[0]]
        for i in range(len(pts) - 1):
            mid = (pts[i] + pts[i + 1]) * 0.5
            k = seed * 997 + lvl * 137 + i * 41
            off = perp_xz * (_det_rand(k) * step_j) + Vector((_det_rand(k + 19) * step_j * 0.25, -abs(_det_rand(k + 11)) * step_j * 0.22, _det_rand(k + 29) * step_j * 0.22))
            cand = mid + off
            if hug_surface:
                cand.x = C.clamp(cand.x, -0.145, 0.145)
                y_surf = _chest_front_y(cand.x, cand.z, y_ref, proud=proud)
                cand.y = min(cand.y, y_surf)
            nxt.append(cand); nxt.append(pts[i + 1])
        pts, step_j = nxt, step_j * 0.56
    return pts


def _make_poly_bolt(
    name: str, pts: list[Vector], radius_m: float, mat: Any, col: Any, parent: Any, taper: bool = False,
) -> Any:
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", float(radius_m), 4
    cu.materials.append(mat)
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    n_last = max(1, len(pts) - 1)
    for i, p in enumerate(pts):
        u = float(i) / float(n_last)
        sp.points[i].co = (p.x, p.y, p.z, 1.0)
        sp.points[i].radius = max(0.05, 1.0 - 0.94 * (u ** 0.85)) if taper else (0.76 + 0.30 * math.sin(math.pi * u))
    obj = bpy.data.objects.new(name, cu); obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _build_fractal_lightning_bolt(
    tag: str, p_up: Vector, p_lo: Vector, y_ref: float, seed: int, core_r: float, sheath_r: float, corona_r: float,
    jitter: float, n_forks: int, core_mat: Any, sheath_mat: Any, corona_mat: Any, col: Any, parent: Any,
    wins: list[tuple[int, int]],
) -> list[Any]:
    """Build 3-layer high-voltage cyan-white plasma arc (Core + Electric-Cyan Sheath + Feathered Corona) strictly between chest probes."""
    bend_x = _det_rand(seed * 13 + 7) * 0.028
    bend_z = 0.5 * (p_up.z + p_lo.z) + _det_rand(seed * 17 + 3) * 0.032
    p_mid = Vector((C.clamp(0.5 * (p_up.x + p_lo.x) + bend_x, -0.11, 0.11), _chest_front_y(bend_x, bend_z, y_ref, proud=0.007), bend_z))
    pts_top = _fractal_surface_pts(p_up, p_mid, depth=5, jitter=jitter, seed=seed, y_ref=y_ref)
    pts_bot = _fractal_surface_pts(p_mid, p_lo, depth=5, jitter=jitter, seed=seed + 53, y_ref=y_ref)
    main_pts = pts_top + pts_bot[1:]

    created = [
        _make_poly_bolt(f"{tag}_Core", main_pts, core_r, core_mat, col, parent, taper=False),
        _make_poly_bolt(f"{tag}_Sheath", main_pts, sheath_r, sheath_mat, col, parent, taper=False),
    ]
    if corona_r > 0.0 and corona_mat is not None:
        created.append(_make_poly_bolt(f"{tag}_Corona", main_pts, corona_r, corona_mat, col, parent, taper=False))
    n_m = len(main_pts)
    for fi in range(n_forks):
        frac = C.clamp(0.10 + 0.80 * (0.5 + 0.5 * _det_rand(seed * 31 + fi * 43)), 0.08, 0.90)
        idx = max(2, min(n_m - 3, int(frac * (n_m - 1))))
        root_p = main_pts[idx]
        sgn = -1.0 if (_det_rand(seed * 19 + fi * 67) < 0.0) else 1.0
        z_dir = -1.0 if (_det_rand(seed * 23 + fi * 17) < 0.65) else 1.0
        ang_deg = 24.0 + 38.0 * abs(_det_rand(seed * 41 + fi * 29))
        length = 0.028 + 0.044 * abs(_det_rand(seed * 59 + fi * 13))
        dx, dz = sgn * length * math.sin(math.radians(ang_deg)), z_dir * length * math.cos(math.radians(ang_deg))
        end_x, end_z = C.clamp(root_p.x + dx, -0.132, 0.132), C.clamp(root_p.z + dz, p_lo.z - 0.012, p_up.z + 0.020)
        end_p = Vector((end_x, _chest_front_y(end_x, end_z, y_ref, proud=0.005), end_z))
        f_pts = _fractal_surface_pts(root_p, end_p, depth=3, jitter=jitter * 0.45, seed=seed * 29 + fi * 71, y_ref=y_ref, proud=0.005)
        f_cr = C.clamp(core_r * (0.36 + 0.14 * abs(_det_rand(seed + fi * 11))), 0.00026, 0.00052)
        created.append(_make_poly_bolt(f"{tag}_Fork{fi}_Core", f_pts, f_cr, core_mat, col, parent, taper=True))
        created.append(_make_poly_bolt(f"{tag}_Fork{fi}_Sheath", f_pts, f_cr * 2.1, sheath_mat, col, parent, taper=True))
    for o in created:
        SA.keyframe_visibility(o, wins, total_frames=C.TOTAL_FRAMES)
    return created


def _build_scorch_smoke_wisp(
    name: str, hub: Any, col: Any, mat: Any, seed: int, height_m: float, rad0: float, rad1: float,
) -> Any:
    bm, n_ring, n_seg, rings = bmesh.new(), 20, 28, []
    for ir in range(n_ring + 1):
        u = float(ir) / float(n_ring); z = height_m * u
        cx, cy = 0.012 * (u ** 1.35) * math.sin(u * 5.6 + seed), -0.005 - 0.014 * (u ** 1.15) + 0.006 * math.cos(u * 4.8 + seed)
        rad, ring = rad0 + (rad1 - rad0) * (u ** 0.78), []
        for k in range(n_seg):
            th = (k / float(n_seg)) * math.tau
            billow = 0.52 * math.sin(th * 3.0 + u * 9.5 + seed) + 0.34 * math.cos(th * 5.0 - u * 13.0 + seed)
            rr = max(0.0010, rad * (1.0 + 0.32 * u * billow))
            ring.append(bm.verts.new((cx + rr * math.cos(th), cy + rr * math.sin(th), z)))
        rings.append(ring)
    for ir in range(n_ring):
        for k in range(n_seg):
            kn = (k + 1) % n_seg; bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k])).smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat); bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.visible_shadow = hub, False; col.objects.link(obj)
    SA.keyframe_visibility(obj, [(430, 748), (1402, 1680)], total_frames=C.TOTAL_FRAMES)
    for f in (430, 495, 680, 748, 1402, 1486, 1525, 1566, 1595, 1640, 1680):
        ff = float(f); grow = C.smoothstep(430.0, 520.0, ff) if f <= 748 else (0.70 * (1.0 - 0.75 * C.smoothstep(1608.0, 1680.0, ff)))
        sway, tip_rad = 0.14 * math.sin(ff * 0.055 + seed), math.radians(C.dummy_tip_angle_deg(ff))
        obj.scale = (max(0.05, grow), max(0.05, grow), max(0.05, grow * (0.85 + 0.20 * math.sin(ff * 0.04 + seed))))
        obj.rotation_euler = (tip_rad + sway, 0.08 * math.cos(ff * 0.05 + seed), 0.10 * sway)
        obj.keyframe_insert("scale", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
    return obj


def _build_microsparks_and_coronas(
    arc_root: Any, p_up: Vector, p_lo: Vector, col: Any, mats: dict[str, Any],
) -> tuple[list[Any], list[Any]]:
    """Crisp branching electric corona micro-sparks at BOTH probe tips across 0495/0836/1076/1595 (ZERO marshmallow spheres!)."""
    extras, sparks = [], []
    for s_idx, (tag, pt) in enumerate((("Upper", p_up), ("Lower", p_lo))):
        hub = bpy.data.objects.new(f"Probe_Corona_{tag}", None); hub.parent, hub.location = arc_root, tuple(pt); col.objects.link(hub)
        for si in range(16):
            ang = -math.pi + (si / 16.0) * math.tau + _det_rand(s_idx * 97 + si * 37) * 0.32
            d0 = 0.0018 + 0.0045 * abs(_det_rand(s_idx * 109 + si * 29))
            streak_l = 0.0075 + 0.0110 * abs(_det_rand(s_idx * 131 + si * 19))
            y0 = -0.002 - 0.004 * abs(_det_rand(s_idx * 137 + si * 17))
            p0 = Vector((math.cos(ang) * d0, y0, math.sin(ang) * d0))
            dir_v = Vector((math.cos(ang), -0.40 - 0.25 * abs(_det_rand(si * 23)), math.sin(ang))).normalized()
            jag = Vector((_det_rand(si * 53) * 0.0024, -0.0012, _det_rand(si * 71) * 0.0024))
            p_mid = p0 + dir_v * (streak_l * 0.48) + jag
            p_end = p0 + dir_v * streak_l
            sp_mat = mats["pulse_19hz_core"] if (si % 2 == 0) else mats["spark_penetration"]
            sp_obj = _make_poly_bolt(f"MicroSpark_{tag}_{si}", [p0, p_mid, p_end], 0.00028 + 0.00018 * abs(_det_rand(si * 11)), sp_mat, col, hub, taper=True)
            wins_sp = [(420, 1174), (1402, 1608)] if (si % 2 == 0) else [(420, 740), (820, 1174), (1460, 1608)]
            SA.keyframe_visibility(sp_obj, wins_sp, total_frames=C.TOTAL_FRAMES)
            extras.append(sp_obj)
        bm_e = bmesh.new(); bmesh.ops.create_icosphere(bm_e, subdivisions=2, radius=0.0040)
        for v in bm_e.verts: v.co.y *= 0.24
        for fc in bm_e.faces: fc.smooth = True
        me_e = bpy.data.meshes.new(f"ScorchEmber_{tag}_Mesh"); me_e.materials.append(mats["scorch_ember"]); bm_e.to_mesh(me_e); bm_e.free(); me_e.update()
        emb = bpy.data.objects.new(f"ScorchEmber_{tag}", me_e); emb.parent, emb.location, emb.visible_shadow = hub, (0.0, 0.001, 0.0), False; col.objects.link(emb)
        SA.keyframe_visibility(emb, [(420, 748), (1402, 1650)], total_frames=C.TOTAL_FRAMES); extras.append(emb)
        extras.append(_build_scorch_smoke_wisp(f"ScorchSmoke_{tag}_0", hub, col, mats["scorch_smoke"], s_idx * 31 + 17, 0.085, 0.0036, 0.018))
        for f in range(420, 1612, 1):
            ff = float(f); amp = max(C.arc_50kv_intensity(ff) * 1.10, 0.65 + 0.55 * C.pulse_19hz_wave(ff) if (748 <= f <= 1174) else C.pulse_19hz_wave(ff), 0.90 if (1402 <= f <= 1608) else 0.0)
            s = max(0.01, amp); hub.scale = (s, s, s); hub.keyframe_insert("scale", frame=f)
        sparks.append(hub)
    return extras, sparks


def _build_50kv_and_19hz_lightning(
    pivot_root: Any, col: Any, mats: dict[str, Any], actor_info: dict[str, Any], probe_anchors: dict[str, Any],
) -> dict[str, Any]:
    """Build razor-thin multi-layered jagged lightning splines + crisp royal-blue (0.14, 0.44, 1.0) tight bounce lights."""
    p_up = probe_anchors.get("p_up_piv")
    p_lo = probe_anchors.get("p_lo_piv")
    if p_up is None or p_lo is None:
        p_up = Vector((C.DART_UPPER_HIT[0], C.DART_UPPER_HIT[1] - C.DUMMY_STAND_Y - 0.004, C.DART_UPPER_HIT[2]))
        p_lo = Vector((C.DART_LOWER_HIT[0], C.DART_LOWER_HIT[1] - C.DUMMY_STAND_Y - 0.004, C.DART_LOWER_HIT[2]))
    else:
        p_up = Vector((p_up.x, p_up.y - 0.004, p_up.z))
        p_lo = Vector((p_lo.x, p_lo.y - 0.004, p_lo.z))
    y_ref = 0.5 * (p_up.y + p_lo.y)

    arc_root = bpy.data.objects.new("Chest_Arc_WeldedRoot", None)
    arc_root.parent, arc_root.location = pivot_root, (0.0, 0.0, 0.0)
    col.objects.link(arc_root)
    arm = actor_info.get("armature")
    bn_u, off_u = probe_anchors.get("bone_upper"), probe_anchors.get("off_upper")
    if arm is not None and bn_u and off_u is not None:
        pb_u = arm.pose.bones.get(bn_u)
        if pb_u is not None:
            scene = bpy.context.scene
            for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=12, dense_windows=((420, 430), (744, 816), (1484, 1618))):
                if f < 420: continue
                scene.frame_set(f); bpy.context.view_layer.update()
                cur_piv = pivot_root.matrix_world.inverted() @ (arm.matrix_world @ pb_u.matrix @ off_u)
                xr_dy = 0.014 * C.xray_opacity(float(f))
                arc_root.location = cur_piv - Vector((p_up.x, p_up.y + 0.004, p_up.z)) + Vector((0.0, xr_dy, 0.0))
                arc_root.keyframe_insert("location", frame=f)

    arcs: list[Any] = []
    # 1. Razor-thin multi-layered 50,000 V jagged lightning splines (`0495`: core 0.95-1.25mm + thin 2.1mm royal-blue Fresnel halo)
    for idx in range(4):
        wins = [(f, min(730, f + 1)) for f in range(420 + idx * 2, 730, 8)] + ([(494, 496)] if idx in (0, 1, 2) else [])
        cr = 0.00120 if idx == 0 else (0.00090 if idx == 1 else 0.00065)
        arcs.extend(_build_fractal_lightning_bolt(f"Arc50kV_{idx}", p_up, p_lo, y_ref, 107 + idx * 43, cr, cr * 1.95, 0.0, 0.036, 7, mats["arc_50kv_core"], mats["arc_50kv"], None, col, arc_root, wins))

    # 2. Beat-4 19Hz razor-thin jagged lightning splines (`1595`: ZERO toothpaste tube!)
    b4_crests = [f for f in range(1402, 1609) if (f % 3 == 0) or C.pulse_19hz_wave(float(f)) >= 0.30]
    for idx in range(4):
        wins = [(f, min(1608, f + 1)) for i, f in enumerate(b4_crests) if i % 4 == idx]
        if idx in (0, 1, 2): wins.extend(((1485, 1487), (1565, 1567), (1594, 1596)))
        if wins:
            cr = 0.00110 if idx == 0 else (0.00085 if idx == 1 else 0.00060)
            arcs.extend(_build_fractal_lightning_bolt(f"Pulse19Hz_Chest_{idx}", p_up, p_lo, y_ref, 313 + idx * 59, cr, cr * 1.95, 0.0, 0.032 + 0.005 * idx, 6, mats["pulse_19hz_core"], mats["pulse_19hz"], None, col, arc_root, wins))

    pen_extras, sparks = _build_microsparks_and_coronas(arc_root, p_up, p_lo, col, mats)
    arcs.extend(pen_extras)

    # 3 Crisp Electric Royal-Blue (`0.14, 0.44, 1.00`, ZERO green cast!) tight-falloff lights + subtle X-ray probe pulse in 0836/1076
    p_mid = (p_up + p_lo) * 0.5
    arc_lights = []
    for nm, pt, e_ext, e_xray in (
        ("Light_Arc_Upper", p_up + Vector((-0.025, -0.055, 0.005)), 12.0, 4.5),
        ("Light_Arc_Mid",   p_mid + Vector((-0.035, -0.075, 0.000)), 16.0, 0.0),
        ("Light_Arc_Lower", p_lo + Vector((-0.025, -0.055, -0.005)), 11.0, 4.5),
    ):
        ld = bpy.data.lights.new(nm, "POINT"); ld.shadow_soft_size = 0.032
        ld.color = (0.14, 0.44, 1.00)
        if hasattr(ld, "specular_factor"): ld.specular_factor = 0.55
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location = arc_root, tuple(pt)
        if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
        col.objects.link(lo)
        for f in sorted(set(range(418, 1614, 1)) | {1, C.TOTAL_FRAMES}):
            ff = float(f)
            a50, p19 = C.arc_50kv_intensity(ff), C.pulse_19hz_wave(ff)
            if 748 <= f <= 1174:
                ld.energy = e_xray * (0.55 + 0.65 * p19)
            elif 1175 <= f <= 1396 or f > 1608:
                ld.energy = 0.0
            else:
                p_ext = max(a50, 0.88 if (1402 <= f <= 1608) else p19)
                ld.energy = e_ext * p_ext
            ld.keyframe_insert("energy", frame=f)
        arc_lights.append(lo)
    return {"arcs": arcs, "sparks": sparks, "arc_light": arc_lights[0]}


def _build_nitrogen_gas_burst(col: Any, mats: dict[str, Any]) -> list[Any]:
    puffs: list[Any] = []
    for idx, (r0, r1, depth, off_y, disp) in enumerate(((0.004, 0.020, 0.145, 0.044, 0.003), (0.006, 0.034, 0.215, 0.080, 0.005), (0.009, 0.050, 0.265, 0.108, 0.007))):
        bm, n_ring, n_seg, rings = bmesh.new(), 26, 56, []
        for ir in range(n_ring + 1):
            u = float(ir) / float(n_ring); y, rad, ring = -0.5 * depth + depth * u, r0 + (r1 - r0) * (u ** 0.80), []
            for k in range(n_seg):
                th = (k / float(n_seg)) * math.tau
                billow = 0.55 * math.sin(th * 4.0 + u * 13.0 + idx * 1.7) + 0.35 * math.cos(th * 7.0 - u * 19.0 + idx * 2.3) + 0.28 * math.sin(th * 11.0 + u * 27.0 - idx)
                rr = max(0.0012, rad + disp * (0.25 + 0.85 * u) * billow)
                ring.append(bm.verts.new((rr * math.cos(th), y + disp * 0.42 * u * math.cos(th * 5.0 + u * 15.0 + idx), rr * math.sin(th))))
            rings.append(ring)
        for ir in range(n_ring):
            for k in range(n_seg):
                kn = (k + 1) % n_seg; bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k])).smooth = True
        me = bpy.data.meshes.new(f"Taser_N2_Jet_{idx}_Mesh"); me.materials.append(mats["nitrogen_puff"]); bm.to_mesh(me); bm.free(); me.update()
        obj = bpy.data.objects.new(f"Taser_N2_Jet_{idx}", me); obj.visible_shadow = False; col.objects.link(obj)
        for f in range(136, 216, 2):
            ff = float(f); u, inten = C.clamp((ff - 138.0) / 72.0, 0.0, 1.0), C.nitrogen_burst_intensity(ff)
            sx, sy = (0.40 + 0.50 * u) * max(0.02, inten), (0.35 + 0.80 * u) * max(0.02, inten)
            obj.location, obj.scale = (0.0, C.MUZZLE_Y - 0.025 + off_y + (0.10 + 0.03 * idx) * u, C.MUZZLE_Z), (sx, sy, sx)
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(obj, [(138, 214)], total_frames=C.TOTAL_FRAMES); puffs.append(obj)
    ld = bpy.data.lights.new("Light_N2_Burst", "POINT"); ld.color, ld.shadow_soft_size = (0.58, 0.86, 1.0), 0.045
    lo = bpy.data.objects.new("Light_N2_Burst", ld); lo.location = (-0.04, 0.11, C.MUZZLE_Z); col.objects.link(lo)
    for f in (1, 136, 138, 148, 165, 184, 214, C.TOTAL_FRAMES):
        ld.energy = 9.0 * C.nitrogen_burst_intensity(float(f)); ld.keyframe_insert("energy", frame=f)
    return puffs


def _animate_vfx_shader_hooks(mats: dict[str, Any]) -> None:
    """Keyframe V4 VFX hooks (vivid cyan arcs, continuous cyan nerves, AgX amber-gold SA-node 4.5-6.8)."""
    def _key_val(mkey: str, nname: str, pairs: list[tuple[int, float]]) -> None:
        mat = mats.get(mkey); node = mat.node_tree.nodes.get(nname) if (mat and mat.use_nodes) else None
        if node is not None:
            for f, v in pairs: node.outputs[0].default_value = float(v); node.outputs[0].keyframe_insert("default_value", frame=f)

    fr_arc = sorted(set(range(418, 1614, 1)) | {1, C.TOTAL_FRAMES})
    _key_val("arc_50kv", "ArcGain", [(f, C.arc_50kv_intensity(float(f))) for f in fr_arc])
    _key_val("arc_50kv_core", "ArcGain", [(f, C.arc_50kv_intensity(float(f))) for f in fr_arc])
    _key_val("spark_penetration", "SparkGain", [(f, max(C.arc_50kv_intensity(float(f)), (0.85 + 0.45 * C.pulse_19hz_wave(float(f))) if (716 <= f <= 1174) else 0.0, 0.85 if (1402 <= f <= 1608) else 0.0) if 420 <= f <= 1608 else 0.0) for f in fr_arc])
    p19_pairs = [(f, (max(0.95 * C.arc_50kv_intensity(float(f)), C.pulse_19hz_wave(float(f))) if f < 716 else (0.78 + 0.65 * C.pulse_19hz_wave(float(f)) if f <= 1174 else (0.95 + 0.60 * C.pulse_19hz_wave(float(f)) if 1402 <= f <= 1608 else 0.0))) if 420 <= f <= 1608 else 0.0) for f in fr_arc]
    for mk in ("pulse_19hz", "pulse_19hz_core", "probe_halo_19hz"): _key_val(mk, "Pulse19Gain", p19_pairs)
    _key_val("scorch_smoke", "SmokeGain", [(1, 0.0), (428, 0.0), (470, 0.85), (720, 0.95), (748, 0.0), (1400, 0.0), (1430, 0.75), (1608, 0.70), (1680, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _key_val("scorch_ember", "EmberGain", [(1, 0.0), (419, 0.0), (450, 1.0), (740, 0.85), (748, 0.0), (1401, 0.0), (1410, 0.95), (1608, 0.85), (1650, 0.0), (C.TOTAL_FRAMES, 0.0)])
    nerve_pairs = [(f, (1.18 + 0.48 * C.pulse_19hz_wave(float(f))) * C.lerp(1.0, 0.78, C.smoothstep(1164.0, 1190.0, float(f)) * (1.0 - C.smoothstep(1370.0, 1394.0, float(f))))) for f in range(740, 1420, 1)]
    _key_val("nerve_pulse_19hz", "PulseGain", nerve_pairs)
    _key_val("nerve_pulse_19hz", "PulsePhase", [(740, 0.0), (1420, 38.0)])
    _key_val("nerve_1265_royal", "PulsePhase", [(1170, 0.0), (1386, 12.0)])
    _key_val("nerve_1265_royal", "PulseGain1265", [(f, 0.90 + 0.10 * C.pulse_19hz_wave(float(f))) for f in range(1170, 1388, 2)])
    tet_pairs = [(f, C.smoothstep(744.0, 800.0, float(f)) * (1.0 - C.smoothstep(1390.0, 1414.0, float(f))) * C.lerp(1.10 + 0.95 * C.pulse_19hz_wave(float(f)), 0.35, C.smoothstep(1160.0, 1186.0, float(f)) * (1.0 - C.smoothstep(1372.0, 1392.0, float(f))))) for f in range(740, 1420, 1)]
    for mk in ("muscle_tissue", "muscle_pec", "muscle_rectus", "muscle_oblique"): _key_val(mk, "TetanyGlow", tet_pairs)
    _key_val("nitrogen_puff", "PuffGain", [(f, C.nitrogen_burst_intensity(float(f))) for f in (1, 136, 138, 146, 154, 165, 174, 192, 214, C.TOTAL_FRAMES)])
    _key_val("taser_trigger", "TriggerGlow", [(1, 0.0), (24, 0.0), (45, 2.40), (66, 2.10), (104, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _key_val("nitrogen_steel", "N2Glow", [(1, 0.0), (20, 0.35), (45, 0.88), (128, 1.15), (144, 1.65), (176, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _key_val("copper_wire", "WireCharge", [(f, 0.28 * C.arc_50kv_intensity(float(f)) + 0.36 * C.pulse_19hz_wave(float(f)) + (0.30 if 1402 <= f <= 1608 else 0.0)) for f in fr_arc])
    _key_val("heart_tissue", "HeartPulse", [(f, 0.18 + 3.2 * max(0.0, C.heart_beat_scale(float(f)) - 0.992)) for f in range(740, 1420, 2)])
    _key_val("sa_node_gold", "HeartPulse", [(f, 0.88 + 3.2 * max(0.0, C.heart_beat_scale(float(f)) - 0.992)) for f in range(920, 1420, 2)])


def build_vfx(
    pivot_root: Any, col: Any, mats: dict[str, Any],
    actor_info: dict[str, Any] | None = None, probe_anchors: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble V3 multi-layered cyan-white plasma arcs, 15-18W cyan bounce lights, golden SA-node & N2 plumes."""
    arc = _build_50kv_and_19hz_lightning(pivot_root, col, mats, actor_info or {}, probe_anchors or {})
    puffs = _build_nitrogen_gas_burst(col, mats)
    _animate_vfx_shader_hooks(mats)
    return {**arc, "n2_puffs": puffs}
