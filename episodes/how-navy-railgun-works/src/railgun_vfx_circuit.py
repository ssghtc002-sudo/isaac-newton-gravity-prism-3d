"""railgun_vfx_circuit.py — Hot-White/Cyan Plasma Contact Arcs, 20 Directional Cyan Current Chevrons & Screaming Accelerating Plasma/Spark Wake (<= 230 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import railgun_contract as C
import studio_animation as SA


def _finish(col: Any, name: str, bm: Any, mat: Any, parent: Any, *, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    if col not in obj.users_collection:
        col.objects.link(obj)
    obj.parent = parent
    return obj


def _make_flow_chevron(col: Any, name: str, mat: Any, parent: Any, *, axis: str = "+X") -> Any:
    """Crisp 3D glowing electric-cyan directional current-flow V-chevron (`+Z`, `+X`, `-X`, `-Z`) visible on `-Y` faces."""
    bm = bmesh.new()
    # Clean swept V-chevron in X-Z plane pointing +X (extruded along Y so it reads boldly from -Y camera!)
    pts = [(-0.048, 0.036), (-0.014, 0.036), (0.056, 0.0), (-0.014, -0.036), (-0.048, -0.036), (0.010, 0.0)]
    fr = [bm.verts.new((x, -0.008, z)) for x, z in pts]
    bk = [bm.verts.new((x,  0.008, z)) for x, z in pts]
    bm.faces.new(fr)
    bm.faces.new(list(reversed(bk)))
    for i in range(len(pts)):
        jn = (i + 1) % len(pts)
        bm.faces.new((fr[i], fr[jn], bk[jn], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    # Rotate in X-Z plane (about Y axis!) so the chevron ALWAYS faces the -Y camera!
    rot_m = {
        "+X": Matrix.Identity(4),
        "-X": Matrix.Rotation(math.pi, 4, "Y"),
        "+Z": Matrix.Rotation(-math.pi * 0.5, 4, "Y"),
        "-Z": Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    }[axis]
    bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
    return _finish(col, name, bm, mat, parent, smooth=True)


def _make_spark_bar(col: Any, name: str, length: float, rad: float, mat: Any, parent: Any) -> Any:
    bm = bmesh.new()
    m = Matrix.Scale(length, 4, (1, 0, 0)) @ Matrix.Scale(rad, 4, (0, 1, 0)) @ Matrix.Scale(rad, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    return _finish(col, name, bm, mat, parent, smooth=False)


def build_armature_arcs_and_pulses(
    col: Any, mats: dict[str, Any], root: Any, *, make_arc_fn: Any, make_cone_fn: Any, kfs: list[int],
) -> dict[str, Any]:
    """Build 8 branching hot-white/cyan plasma contact arcs, 24 contact sparks, 20 directional cyan chevrons & screaming 72-spark launch wake."""
    f_r1, f_arm, f_r2 = C.EV["contactor_slam"], C.EV["armature_arc_jump"], C.EV["return_rail_complete"]
    f_lnc, f_end = C.EV["lorentz_launch_slam"], C.EV["cutaway_close"]

    # 1. Eight organic branching hot-white/cyan plasma contact arcs across the C-throat armature (primary + forked branches)
    arc_specs = (
        (Vector((-0.100, -0.068, 2.172)), Vector((-0.092, -0.068, 2.028)), 0.0040, 0.016, 21),
        (Vector((-0.056, -0.070, 2.172)), Vector((-0.048, -0.070, 2.028)), 0.0048, 0.018, 22),
        (Vector((-0.010, -0.070, 2.172)), Vector((-0.014, -0.070, 2.028)), 0.0044, 0.016, 23),
        (Vector(( 0.036, -0.068, 2.172)), Vector(( 0.028, -0.068, 2.028)), 0.0036, 0.014, 24),
        # Forked plasma tendrils bridging upper/lower rail contacts into C-throat cavity
        (Vector((-0.095, -0.074, 2.155)), Vector((-0.024, -0.076, 2.095)), 0.0026, 0.014, 25),
        (Vector((-0.044, -0.076, 2.105)), Vector((-0.108, -0.072, 2.036)), 0.0024, 0.013, 26),
        (Vector(( 0.022, -0.074, 2.152)), Vector((-0.046, -0.076, 2.052)), 0.0024, 0.013, 27),
        (Vector((-0.072, -0.076, 2.168)), Vector(( 0.018, -0.074, 2.118)), 0.0022, 0.012, 28),
    )
    arm_arcs = [make_arc_fn(col, f"VFX_Armature_PlasmaArc_{i}", p0, p1, r, j, sd, mats["armature_plasma_arc"], root) for i, (p0, p1, r, j, sd) in enumerate(arc_specs)]
    for aa in arm_arcs:
        SA.keyframe_visibility(aa, ((f_arm - 4, f_end),), total_frames=C.TOTAL_FRAMES)

    # 24 incandescent contact sparks (hot-white/cyan + molten-amber) sizzling out of rail-armature brush interfaces
    rng_m, micro_sparks = random.Random(610), []
    for mi in range(24):
        is_top = (mi < 12)
        z_br = 2.171 if is_top else 2.029
        dx_m = rng_m.uniform(-0.135, 0.065)
        dy_m = rng_m.uniform(-0.088, -0.066)
        mat_ms = mats["armature_plasma_arc"] if (mi % 3 != 0) else mats["armor_spall_sparks"]
        ms = _make_spark_bar(col, f"VFX_Armature_MicroSpark_{mi:02d}", rng_m.uniform(0.028, 0.072), rng_m.uniform(0.0024, 0.0048), mat_ms, root)
        ms.rotation_euler = (0.0, rng_m.uniform(-0.62, 0.62), rng_m.uniform(-0.35, 0.35))
        SA.keyframe_visibility(ms, ((f_arm - 2, f_end),), total_frames=C.TOTAL_FRAMES)
        micro_sparks.append((ms, dx_m, dy_m, z_br, mi))

    # 2. Twenty crisp 3D glowing electric-cyan directional current-flow chevrons along busbars & rails (`f=0792`)
    pulse_defs = [
        ("FeedUp", "+Z", mats["current_surge_rail1"], f_r1, 5),
        ("Rail1Fwd", "+X", mats["current_surge_rail1"], f_r1 + 4, 5),
        ("Rail2Ret", "-X", mats["current_surge_rail2"], f_r2, 5),
        ("RetDown", "-Z", mats["current_surge_rail2"], f_r2, 5),
    ]
    pulses: list[tuple[Any, str, int, int]] = []
    for tag, ax, mt, f0, cnt in pulse_defs:
        for pi in range(cnt):
            po = _make_flow_chevron(col, f"VFX_CurrentChevron_{tag}_{pi}", mt, root, axis=ax)
            SA.keyframe_visibility(po, ((f0, f_end),), total_frames=C.TOTAL_FRAMES)
            pulses.append((po, tag, pi, cnt))

    for fi in kfs:
        sx = min(C.projectile_kinematics(float(fi))["sled_x"], C.BARREL_MUZZLE_X - 0.06)
        t_s = fi / float(C.FPS)
        for idx, aa in enumerate(arm_arcs):
            jit_z = 0.0045 * math.sin(fi * 0.78 + idx * 1.9)
            aa.location = (sx, 0.0, jit_z)
            aa.keyframe_insert("location", frame=fi)
        for ms, dx_m, dy_m, z_br, mi in micro_sparks:
            flick = 0.60 + 0.65 * abs(math.sin(fi * 0.92 + mi * 1.15))
            ms.location = (sx + dx_m - 0.022 * math.sin(fi * 0.68 + mi), dy_m, z_br + (0.008 if z_br > 2.1 else -0.008) * math.sin(fi * 0.95 + mi))
            ms.scale = (flick, flick, flick)
            ms.keyframe_insert("location", frame=fi); ms.keyframe_insert("scale", frame=fi)
        for po, tag, pi, cnt in pulses:
            u = (t_s * 1.35 + pi / float(cnt)) % 1.0
            if tag == "FeedUp":
                po.location = (-3.58, -0.082, C.lerp(-2.05, 2.08, u))
            elif tag == "RetDown":
                po.location = (-3.37, -0.082, C.lerp(1.92, -2.05, u))
            elif tag == "Rail1Fwd":
                po.location = (C.lerp(-3.55, max(-3.00, sx - 0.04), u), -0.090, 2.212)
            else:
                po.location = (C.lerp(max(-3.00, sx - 0.04), -3.37, u), -0.090, 1.988)
            po.keyframe_insert("location", frame=fi)
    for obj in (*arm_arcs, *(m[0] for m in micro_sparks), *(p[0] for p in pulses)):
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location", "scale"))

    # 3. Screaming 3-layer plasma wake behind accelerating armature (top rail, bottom rail & central bore core jet!)
    trails: list[Any] = []
    trail_specs = (
        ("VFX_RailTrail_Top", 2.170, 0.028, 0.008, 0.28, 710, mats["rail_contact_trail"]),
        ("VFX_RailTrail_Bot", 2.030, 0.028, 0.008, 0.28, 711, mats["rail_contact_trail"]),
        ("VFX_RailTrail_Core", 2.100, 0.048, 0.016, 0.32, 712, mats["mach7_plasma_core"]),
    )
    trail_kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_lnc - 2, f_end + 2),))
    for t_nm, tz, r0, r1, tb, sd, tmat in trail_specs:
        tr = make_cone_fn(col, t_nm, 1.0, r0, r1, tb, sd, tmat, root, segs=20, rings_n=16)
        tr.rotation_euler = (0.0, 0.0, math.pi)
        SA.keyframe_visibility(tr, ((f_lnc, f_end),), total_frames=C.TOTAL_FRAMES)
        for fi in trail_kfs:
            if f_lnc <= fi <= f_end:
                sx = min(C.projectile_kinematics(float(fi))["sled_x"], C.BARREL_MUZZLE_X - 0.08)
                t_len = max(0.24, min(2.85, (sx - C.ARMATURE_START_X) * 0.96 + 0.24))
                tr.location = (sx - 0.08, -0.048 if tz != 2.100 else -0.018, tz)
                tr.scale = (t_len, 1.0, 1.0)
                tr.keyframe_insert("location", frame=fi); tr.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(tr, "LINEAR", data_paths=("location", "scale"))
        trails.append(tr)

    # 4. Seventy-two high-velocity screaming rail-contact plasma & molten sparks erupting rearward in f=1266!
    rng_s, rail_sparks = random.Random(740), []
    for si in range(72):
        lane = si % 3
        z0 = 2.170 if lane == 0 else (2.030 if lane == 1 else 2.100 + rng_s.uniform(-0.04, 0.04))
        f0 = f_lnc + int((si / 72.0) * max(1, f_end - f_lnc - 8))
        sx0 = min(C.projectile_kinematics(float(f0))["sled_x"], C.BARREL_MUZZLE_X - 0.10) - 0.06
        mat_sp = mats["armor_spall_sparks"] if (si % 3 != 0) else mats["armature_plasma_arc"]
        sp = _make_spark_bar(col, f"VFX_RailContactSpark_{si:02d}", rng_s.uniform(0.08, 0.26), rng_s.uniform(0.0032, 0.0072), mat_sp, root)
        vx = -rng_s.uniform(5.2, 14.5)
        vy = rng_s.uniform(-1.05, -0.08)
        vz = (rng_s.uniform(-1.9, -0.20) if lane == 0 else (rng_s.uniform(0.20, 1.9) if lane == 1 else rng_s.uniform(-1.4, 1.4)))
        for df in (0, 6, 14, 24, 36):
            fi = min(f_end, f0 + df)
            dt = df / float(C.FPS)
            sp.location = (max(-3.55, sx0 + vx * dt), max(-0.36, -0.068 + vy * dt), C.clamp(z0 + vz * dt, 1.86, 2.34))
            sp.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sp, "LINEAR", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(sp, ((f0, min(f_end, f0 + 34)),), total_frames=C.TOTAL_FRAMES)
        rail_sparks.append(sp)

    return {"arm_arcs": arm_arcs, "micro_sparks": [m[0] for m in micro_sparks], "current_pulses": [p[0] for p in pulses], "rail_trails": trails, "rail_sparks": rail_sparks}
