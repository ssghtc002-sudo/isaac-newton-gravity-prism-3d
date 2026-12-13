"""hero_railgun_vfx_target.py — Lorentz Electrodynamics, Feathered Mach-7 Plasma Jet & Dart Slipstream (S2-25, <= 350 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_railgun_target as TGT
import railgun_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _set_val_keys(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    vn = mat.node_tree.nodes.get(node_name) if (mat and mat.use_nodes) else None
    if vn is None:
        return
    for fi, val in pairs:
        vn.outputs[0].default_value = float(val)
        vn.outputs[0].keyframe_insert("default_value", frame=int(fi))


def _finish_mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any, *, smooth: bool = True, shadow: bool = False) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = shadow
    return _link(col, obj, parent)


def _make_torus(col: Any, name: str, maj_r: float, min_r: float, mat: Any, parent: Any, *, maj_s: int = 36, min_s: int = 10, curl_sign: float = 1.0) -> Any:
    """Refined thin 3D B-field torus in Y-Z plane with 2 crisp 3D magnetic-curl arrowheads."""
    bm = bmesh.new()
    rings = [
        [
            bm.verts.new((min_r * math.sin(2 * math.pi * j / min_s), (maj_r + min_r * math.cos(2 * math.pi * j / min_s)) * math.cos(2 * math.pi * i / maj_s), (maj_r + min_r * math.cos(2 * math.pi * j / min_s)) * math.sin(2 * math.pi * i / maj_s)))
            for j in range(min_s)
        ]
        for i in range(maj_s)
    ]
    for i in range(maj_s):
        r0, r1 = rings[i], rings[(i + 1) % maj_s]
        for j in range(min_s):
            bm.faces.new((r0[j], r1[j], r1[(j + 1) % min_s], r0[(j + 1) % min_s]))
    # Add 2 small directional right-hand-rule curl arrowheads at front (-Y) and top/bottom tangent points
    for ang in (math.pi, 0.5 * math.pi * curl_sign):
        pos = Vector((0.0, maj_r * math.cos(ang), maj_r * math.sin(ang)))
        tan = Vector((0.0, -math.sin(ang) * curl_sign, math.cos(ang) * curl_sign)).normalized()
        rot = tan.to_track_quat("Z", "X").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=min_r * 2.5, radius2=0.0005, depth=min_r * 6.2, matrix=Matrix.Translation(pos) @ rot)
    return _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)


def _make_chevron(col: Any, name: str, mat: Any, parent: Any) -> Any:
    """Crisp 3D forward-pointing (+X) molten amber-gold Lorentz force arrow nested inside rail bore gap."""
    bm = bmesh.new()
    pts = [(-0.082, 0.017), (-0.008, 0.017), (-0.018, 0.048), (0.082, 0.0), (-0.018, -0.048), (-0.008, -0.017), (-0.082, -0.017)]
    fr = [bm.verts.new((x, -0.013, z)) for x, z in pts]
    bk = [bm.verts.new((x, 0.013, z)) for x, z in pts]
    bm.faces.new(fr)
    bm.faces.new(list(reversed(bk)))
    for i in range(len(pts)):
        jn = (i + 1) % len(pts)
        bm.faces.new((fr[i], fr[jn], bk[jn], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish_mesh(col, name, bm, [mat], parent, smooth=False, shadow=False)


def _make_arc_ribbon(col: Any, name: str, p0: Vector, p1: Vector, rad: float, jag: float, seed: int, mat: Any, parent: Any) -> Any:
    """Crisp multi-segment 3D electrical ribbon/arc tube between `p0` and `p1`."""
    rng, steps, segs = random.Random(seed), 14, 10
    dv = p1 - p0
    u_ax = dv.normalized() if dv.length > 1e-6 else Vector((0, 0, 1))
    t1 = u_ax.cross(Vector((1, 0, 0)) if abs(u_ax.x) < 0.85 else Vector((0, 1, 0))).normalized()
    t2 = u_ax.cross(t1).normalized()
    bm, rings = bmesh.new(), []
    for i in range(steps + 1):
        t = i / steps
        env = math.sin(math.pi * t)
        ctr = p0.lerp(p1, t) + (t1 * rng.uniform(-jag, jag) + t2 * rng.uniform(-jag, jag)) * env
        rh = rad * (0.72 + 0.28 * env)
        rings.append([bm.verts.new(ctr + (t1 * math.cos(2 * math.pi * j / segs) + t2 * math.sin(2 * math.pi * j / segs)) * rh) for j in range(segs)])
    for i in range(steps):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
    return _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)


def _make_open_plume_cone(col: Any, name: str, length: float, r0: float, r1: float, turb: float, seed: int, mat: Any, parent: Any, *, segs: int = 36, rings_n: int = 24) -> Any:
    """Open-ended organically displaced plasma/slipstream cone along +X with `UV.x` axial fade coords."""
    rng = random.Random(seed)
    p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    bm, rings = bmesh.new(), []
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(rings_n + 1):
        u = i / rings_n
        base_r = C.lerp(r0, r1, u ** 0.72) * (1.0 - 0.14 * (u ** 2.6))
        ring = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            wob = 1.0 + turb * (0.55 * math.sin(3.0 * a + u * 7.5 + p1) + 0.45 * math.cos(5.0 * a - u * 11.0 + p2)) * math.sin(math.pi * u)
            rr = max(0.004, base_r * wob)
            ring.append(bm.verts.new((length * u, rr * math.cos(a), rr * math.sin(a))))
        rings.append(ring)
    for i in range(rings_n):
        u0, u1 = i / rings_n, (i + 1) / rings_n
        for j in range(segs):
            jn = (j + 1) % segs
            v0, v1 = j / segs, (j + 1) / segs
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    return _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)


def _add_point_light(col: Any, name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = rgb, radius, 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    # Kill raw circular specular/camera orbs on deck, contactor box, and steel plates!
    obj.visible_glossy = False
    obj.visible_camera = False
    return _link(col, obj, parent)


def _build_electrodynamics(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Color-separated cyan B-field loops w/ curl arrows, molten amber-gold Lorentz arrows, and sleek cyan edge-current ribbons."""
    _set_val_keys(mats["capacitor_charge_glow"], "Cap_Glow_Strength", [
        (fi, 0.35 + 5.2 * C.electrical_circuit_state(float(fi))["cap_glow"] * (0.88 + 0.12 * math.sin(fi * 0.45)))
        for fi in range(1, C.TOTAL_FRAMES + 1, 6)
    ])
    fc = C.EV["contactor_slam"]
    for i in range(3):
        sp = _make_arc_ribbon(col, f"VFX_Contactor_Spark_{i}", Vector((-3.58, -0.075, -1.01 + 0.07 * i)), Vector((-3.55, -0.068, -0.86 - 0.04 * i)), 0.0042, 0.016, 70 + i, mats["contactor_spark"], root)
        SA.keyframe_visibility(sp, ((fc - 1, fc + 32),), total_frames=C.TOTAL_FRAMES)
    _set_val_keys(mats["contactor_spark"], "Contactor_Arc_Strength", [(1, 0.0), (fc - 2, 0.0), (fc, 9.5), (fc + 12, 5.2), (fc + 34, 0.0)])
    lt_c = _add_point_light(col, "VFX_Contactor_Light", (-3.55, -0.22, -0.93), (0.08, 0.65, 1.0), 0.25, root)
    for fi, e in ((1, 0.0), (fc - 2, 0.0), (fc, 180.0), (fc + 10, 90.0), (fc + 34, 0.0)):
        lt_c.data.energy = e; lt_c.data.keyframe_insert("energy", frame=fi)

    # Sleek glowing cyan edge-current ribbons clamped strictly ABOVE capacitor floor plinth (`Z >= -2.20`)!
    import railgun_vfx_circuit as CIRC

    f_r1, f_arm, f_r2, f_end = fc, C.EV["armature_arc_jump"], C.EV["return_rail_complete"], C.EV["cutaway_close"]
    bus_up = _make_arc_ribbon(col, "VFX_Current_BusbarUp", Vector((-3.58, -0.068, -2.20)), Vector((-3.58, -0.068, 2.21)), 0.0068, 0.0020, 11, mats["current_surge_rail1"], root)
    bus_dn = _make_arc_ribbon(col, "VFX_Current_BusbarDown", Vector((-3.37, -0.068, 1.99)), Vector((-3.37, -0.068, -2.20)), 0.0068, 0.0020, 12, mats["current_surge_rail2"], root)
    r1_s = _make_arc_ribbon(col, "VFX_Current_Rail1", Vector((0.0, -0.082, 2.180)), Vector((1.0, -0.082, 2.180)), 0.0058, 0.0014, 13, mats["current_surge_rail1"], root)
    # Move VFX_Current_Rail2 forward (y=-0.082, z=2.020) so it is 100% unoccluded in front of lower copper rail!
    r2_s = _make_arc_ribbon(col, "VFX_Current_Rail2", Vector((0.0, -0.082, 2.020)), Vector((1.0, -0.082, 2.020)), 0.0058, 0.0014, 14, mats["current_surge_rail2"], root)
    r1_s.location, r2_s.location = (-3.58, 0.0, 0.0), (-3.37, 0.0, 0.0)
    for obj, w0 in ((bus_up, f_r1), (r1_s, f_r1 + 4), (r2_s, f_r2), (bus_dn, f_r2)):
        SA.keyframe_visibility(obj, ((w0, f_end),), total_frames=C.TOTAL_FRAMES)

    # Verified right-hand-rule B-field torus loops: Top rail (+X -> curl_sign=+1.0), Bot rail (-X -> curl_sign=-1.0) -> +Y inside bore!
    f_bf, f_lnc = C.EV["magnetic_rings_ignite"], C.EV["lorentz_launch_slam"]
    bf_rings: list[tuple[Any, float]] = []
    for idx, u_frac in enumerate((0.12, 0.28, 0.44, 0.60, 0.76, 0.90)):
        for r_idx, (rz, c_sgn) in enumerate(((C.RAIL_TOP_Z, 1.0), (C.RAIL_BOT_Z, -1.0))):
            tr = _make_torus(col, f"VFX_BField_Ring_{idx}_{r_idx}", 0.092, 0.0046, mats["bfield_ring_glow"], root, curl_sign=c_sgn)
            tr.location = (-3.45 + 0.25 * idx, 0.0, rz)
            SA.keyframe_visibility(tr, ((f_bf - 6, f_end),), total_frames=C.TOTAL_FRAMES)
            bf_rings.append((tr, u_frac))
    arm_rings: list[tuple[Any, float]] = []
    ar = _make_torus(col, "VFX_BField_ArmatureRing_0", 0.118, 0.0048, mats["bfield_ring_glow"], root, curl_sign=1.0)
    ar.location = (C.ARMATURE_START_X - 0.18, 0.0, C.BARREL_Z)
    SA.keyframe_visibility(ar, ((f_bf - 6, f_end),), total_frames=C.TOTAL_FRAMES)
    arm_rings.append((ar, -0.05))

    # Molten amber-gold Lorentz Force thrust arrows positioned 3cm behind armature rear face (`sx_rail - 0.12 - 0.03 - 0.082`)
    chevrons = [_make_chevron(col, f"VFX_Lorentz_Chevron_{idx}", mats["lorentz_force_chevron"], root) for idx in range(4)]
    for idx, ch in enumerate(chevrons):
        f_show = next((f for f in range(f_lnc - 4, f_end + 1) if min(C.projectile_kinematics(float(f))["sled_x"], C.BARREL_MUZZLE_X - 0.06) - 0.232 - 0.18 * idx >= -3.50), f_end + 1)
        SA.keyframe_visibility(ch, ((f_show, f_end),) if f_show <= f_end else (), total_frames=C.TOTAL_FRAMES)

    lt_arm = _add_point_light(col, "VFX_Armature_GlowLight", (C.ARMATURE_START_X, -0.26, C.BARREL_Z + 0.06), (0.08, 0.72, 1.0), 0.12, root)
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_lnc - 4, C.EV["mach7_plasma_crack"] + 8),))
    circ_out = CIRC.build_armature_arcs_and_pulses(col, mats, root, make_arc_fn=_make_arc_ribbon, make_cone_fn=_make_open_plume_cone, kfs=kfs)
    for fi in kfs:
        sx_rail = min(C.projectile_kinematics(float(fi))["sled_x"], C.BARREL_MUZZLE_X - 0.06)
        st = C.electrical_circuit_state(float(fi))
        r1_s.scale, r2_s.scale = (max(0.18, sx_rail + 3.58), 1.0, 1.0), (max(0.12, sx_rail + 3.37), 1.0, 1.0)
        r1_s.keyframe_insert("scale", frame=fi); r2_s.keyframe_insert("scale", frame=fi)
        bf_s = 0.88 + 0.20 * st["bfield_rings"] * (0.92 + 0.08 * math.sin(fi * 0.32))
        for tr, u_frac in bf_rings:
            tr.location.x, tr.scale = C.lerp(-3.50, max(-3.00, sx_rail - 0.16), u_frac), (1.0, bf_s, bf_s)
            tr.keyframe_insert("location", frame=fi); tr.keyframe_insert("scale", frame=fi)
        for ar_o, dx_off in arm_rings:
            ar_o.location, ar_o.scale = (sx_rail + dx_off, 0.0, C.BARREL_Z), (1.0, bf_s, bf_s)
            ar_o.keyframe_insert("location", frame=fi); ar_o.keyframe_insert("scale", frame=fi)
        sc = 0.90 + 0.24 * st["lorentz_arrows"]
        for idx, ch in enumerate(chevrons):
            ch.location, ch.scale = (max(-3.50, sx_rail - 0.232 - 0.18 * idx), -0.020, C.BARREL_Z), (sc, sc, sc)
            ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("scale", frame=fi)
        lt_arm.location = (sx_rail + 0.04, -0.26, C.BARREL_Z + 0.06)
        lt_arm.data.energy = 11.0 * st["armature_arc"] * C.cutaway_state(float(fi))
        lt_arm.keyframe_insert("location", frame=fi); lt_arm.data.keyframe_insert("energy", frame=fi)

    for mk, sn, pn, stk, g, ps in (
        ("current_surge_rail1", "Surge_Strength", "Surge_Phase", "rail1_current", 7.2, -26.0),
        ("current_surge_rail2", "Surge_Strength", "Surge_Phase", "rail2_current", 6.8, 26.0),
        ("armature_plasma_arc", "Arc_Strength", "", "armature_arc", 11.2, 0.0),
        ("bfield_ring_glow", "BField_Strength", "BField_Phase", "bfield_rings", 5.4, 12.0),
        ("lorentz_force_chevron", "Lorentz_Strength", "Lorentz_Phase", "lorentz_arrows", 6.5, -24.0),
    ):
        _set_val_keys(mats[mk], sn, [(fi, g * C.electrical_circuit_state(float(fi))[stk] * (0.92 + 0.08 * math.sin(fi * 0.55) if mk == "armature_plasma_arc" else 1.0)) for fi in range(1, C.TOTAL_FRAMES + 1, 6)])
        if pn:
            _set_val_keys(mats[mk], pn, [(1, 0.0), (C.TOTAL_FRAMES, ps * C.DURATION_S)])
    res = {"bus_up": bus_up, "bus_dn": bus_dn, "r1_stream": r1_s, "r2_stream": r2_s, "bf_rings": [t for t, _ in bf_rings] + [a for a, _ in arm_rings], "chevrons": chevrons, "armature_light": lt_arm}
    res.update(circ_out)
    return res


def _build_mach7_plume_and_slipstream(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Incandescent amber-gold Mach-7 jet + soft feathered Mach shock-diamond halo + 128 radial sparks + clean dart wake."""
    f_ex = C.EV["mach7_plasma_crack"]
    plume = _make_open_plume_cone(col, "VFX_Mach7_MuzzlePlume", 1.82, 0.082, 0.28, 0.18, 301, mats["mach7_plasma_plume"], root)
    core = _make_open_plume_cone(col, "VFX_Mach7_MuzzleCore", 1.38, 0.044, 0.11, 0.12, 302, mats["mach7_plasma_core"], root)
    shock = _make_open_plume_cone(col, "VFX_Mach7_ShockCone", 2.05, 0.095, 0.42, 0.08, 305, mats["mach7_shock_envelope"], root)
    plume.location = core.location = shock.location = C.MUZZLE_EXIT_POS
    SA.keyframe_visibility(plume, ((f_ex - 1, f_ex + 165),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(core, ((f_ex - 1, f_ex + 140),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(shock, ((f_ex - 1, f_ex + 150),), total_frames=C.TOTAL_FRAMES)

    rng_m, m_arcs = random.Random(410), []
    for i in range(8):
        ang = 2.0 * math.pi * i / 8.0 + rng_m.uniform(-0.20, 0.20)
        dist_x, rad_out = rng_m.uniform(0.85, 1.75), rng_m.uniform(0.14, 0.30)
        p0 = Vector(C.MUZZLE_EXIT_POS) + Vector((0.02, 0.05 * math.cos(ang), 0.05 * math.sin(ang)))
        p1 = Vector(C.MUZZLE_EXIT_POS) + Vector((dist_x, rad_out * math.cos(ang), rad_out * math.sin(ang)))
        arc = _make_arc_ribbon(col, f"VFX_Muzzle_CopperArc_{i}", p0, p1, rng_m.uniform(0.0040, 0.0068), 0.052, 420 + i, mats["muzzle_copper_arc"], root)
        SA.keyframe_visibility(arc, ((f_ex - 1, f_ex + 108),), total_frames=C.TOTAL_FRAMES)
        m_arcs.append(arc)

    # 128 molten amber sparks emitted radially into BOTH upward (even) and downward (odd) cones from muzzle exit!
    m_sparks = []
    for si in range(128):
        is_up = (si % 2 == 0)
        ang = rng_m.uniform(0.22, math.pi - 0.22) if is_up else rng_m.uniform(math.pi + 0.22, 2.0 * math.pi - 0.22)
        tier = si % 3
        spd = rng_m.uniform(3.6, 6.8) if tier == 0 else (rng_m.uniform(6.2, 10.4) if tier == 1 else rng_m.uniform(9.0, 14.2))
        s_len = rng_m.uniform(0.032, 0.078) if tier == 0 else (rng_m.uniform(0.078, 0.148) if tier == 1 else rng_m.uniform(0.14, 0.24))
        s_rad = rng_m.uniform(0.0024, 0.0048) if tier == 0 else rng_m.uniform(0.0044, 0.0078)
        cone_s = rng_m.uniform(0.18, 0.56)
        vx = spd * rng_m.uniform(0.76, 1.0)
        vy = math.cos(ang) * spd * cone_s * 0.72
        vz = math.sin(ang) * spd * cone_s + (rng_m.uniform(0.85, 2.15) if is_up else -rng_m.uniform(0.35, 1.25))
        sp = TGT._make_spark_streak(col, f"VFX_Muzzle_Spark_{si:03d}", s_len, s_rad, mats["armor_spall_sparks"], root)
        f0 = f_ex + (si % 38)
        for df in (0, 10, 24, 44, 72, 104):
            fi, dt = min(C.TOTAL_FRAMES, f0 + df), df / float(C.FPS)
            sp.location = (C.BARREL_MUZZLE_X + 0.05 + vx * dt, vy * dt, max(0.25, C.BARREL_Z + vz * dt - 1.2 * dt * dt))
            sp.rotation_euler = Vector((vx, vy, vz - 2.4 * dt)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sp, "LINEAR", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(sp, ((f0, min(C.TOTAL_FRAMES, f0 + 102)),), total_frames=C.TOTAL_FRAMES)
        m_sparks.append(sp)

    slip = _make_open_plume_cone(col, "VFX_Dart_Slipstream", 1.15, 0.022, 0.082, 0.10, 303, mats["dart_slipstream"], root, segs=24, rings_n=18)
    tail = _make_open_plume_cone(col, "VFX_Dart_PlasmaTail", 1.45, 0.032, 0.112, 0.14, 304, mats["mach7_plasma_plume"], root, segs=24, rings_n=18)
    slip.rotation_euler = tail.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")
    SA.keyframe_visibility(slip, ((f_ex, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(tail, ((f_ex, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    lt_m = _add_point_light(col, "VFX_Muzzle_FlashLight", (5.45, -0.45, C.BARREL_Z), (1.0, 0.56, 0.16), 0.45, root)
    for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_ex - 2, f_ex + 80),)):
        pk = C.projectile_kinematics(float(fi))
        pf = pk["plasma"]
        plume.scale = (0.30 + 0.90 * pf, 0.35 + 0.76 * pf, 0.35 + 0.76 * pf)
        core.scale = (0.28 + 0.84 * pf, 0.30 + 0.72 * pf, 0.30 + 0.72 * pf)
        shock.scale = (0.35 + 0.85 * pf, 0.40 + 0.72 * pf, 0.40 + 0.72 * pf)
        plume.keyframe_insert("scale", frame=fi); core.keyframe_insert("scale", frame=fi); shock.keyframe_insert("scale", frame=fi)
        slip.location = (pk["dart_x"] + 0.03, 0.0, C.BARREL_Z)
        tail.location = (pk["dart_x"] - 0.02, 0.0, C.BARREL_Z)
        slip.keyframe_insert("location", frame=fi); tail.keyframe_insert("location", frame=fi)
        lt_m.data.energy = 6800.0 * pf
        lt_m.data.keyframe_insert("energy", frame=fi)
    _set_val_keys(mats["mach7_plasma_plume"], "Plume_Intensity", [(fi, 0.48 + 0.92 * C.projectile_kinematics(float(fi))["plasma"]) for fi in range(f_ex - 4, C.TOTAL_FRAMES + 1, 6)])
    _set_val_keys(mats["mach7_shock_envelope"], "Shock_Strength", [(fi, 1.4 * C.projectile_kinematics(float(fi))["plasma"]) for fi in range(f_ex - 4, C.TOTAL_FRAMES + 1, 6)])
    _set_val_keys(mats["muzzle_copper_arc"], "Muzzle_Arc_Strength", [(fi, 14.0 * C.projectile_kinematics(float(fi))["plasma"]) for fi in range(f_ex - 4, C.TOTAL_FRAMES + 1, 6)])
    return {"muzzle_plume": plume, "muzzle_core": core, "muzzle_shock": shock, "muzzle_arcs": m_arcs, "muzzle_sparks": m_sparks, "dart_slipstream": slip, "dart_tail": tail, "muzzle_light": lt_m}


def build_railgun_vfx_and_target(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all electrodynamic VFX, feathered Mach-7 plasma jet, dart slipstream, and 3x 100mm RHA steel armor."""
    roots = local_roots if local_roots is not None else {}
    vfx_root = roots.get("vfx") or bpy.data.objects.new("VFX_Railgun_Root", None)
    _link(col, vfx_root)
    roots.setdefault("vfx", vfx_root)
    out: dict[str, Any] = {"vfx_root": vfx_root}
    out.update(_build_electrodynamics(col, mats, vfx_root))
    out.update(_build_mach7_plume_and_slipstream(col, mats, vfx_root))
    out.update(TGT.build_triple_armor_target(col, mats, roots.get("target") or vfx_root))
    return out
