"""railgun_vfx_circuit.py — Branching Armature Plasma Filaments, Directional Circuit Pulses & Sliding Rail Sparks (S2-25, <= 210 lines)."""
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
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    if col not in obj.users_collection:
        col.objects.link(obj)
    obj.parent = parent
    return obj


def _make_pulse_dart(col: Any, name: str, mat: Any, parent: Any, *, axis: str = "+X") -> Any:
    """Glowing directional current pulse dart (`+Z`, `+X`, `-X`, `-Z`) riding along copper busbars & rails."""
    bm = bmesh.new()
    # Sleek tapered glowing current pulse needle with arrowhead flare (length 0.14m, radius 0.015m)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.014, radius2=0.001, depth=0.075, matrix=Matrix.Translation((0.0, 0.0, 0.0375)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.004, radius2=0.009, depth=0.070, matrix=Matrix.Translation((0.0, 0.0, -0.035)))
    rot_m = {
        "+Z": Matrix.Identity(4),
        "-Z": Matrix.Rotation(math.pi, 4, "X"),
        "+X": Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        "-X": Matrix.Rotation(-math.pi * 0.5, 4, "Y"),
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
    """Build 6 branching cyan-white armature filaments, 8 micro-sparks, 12 directional circuit pulses & 30 launch sparks + 2 trails."""
    f_r1, f_arm, f_r2 = C.EV["contactor_slam"], C.EV["armature_arc_jump"], C.EV["return_rail_complete"]
    f_lnc, f_end = C.EV["lorentz_launch_slam"], C.EV["cutaway_close"]

    # 1. Six branching incandescent cyan-white plasma filaments across the C-throat armature (3 main + 3 forks)
    arc_specs = (
        (Vector((-0.092, -0.068, 2.172)), Vector((-0.088, -0.068, 2.028)), 0.0042, 0.014, 21),
        (Vector((-0.042, -0.070, 2.172)), Vector((-0.038, -0.070, 2.028)), 0.0046, 0.016, 22),
        (Vector(( 0.015, -0.068, 2.172)), Vector(( 0.012, -0.068, 2.028)), 0.0038, 0.013, 23),
        # Forked branches arcing into the recessed rear C-throat plasma cavity & side contacts
        (Vector((-0.090, -0.072, 2.135)), Vector((-0.022, -0.074, 2.092)), 0.0028, 0.012, 24),
        (Vector((-0.040, -0.074, 2.098)), Vector((-0.105, -0.070, 2.042)), 0.0026, 0.011, 25),
        (Vector(( 0.012, -0.072, 2.142)), Vector((-0.048, -0.074, 2.055)), 0.0026, 0.011, 26),
    )
    arm_arcs = [make_arc_fn(col, f"VFX_Armature_PlasmaArc_{i}", p0, p1, r, j, sd, mats["armature_plasma_arc"], root) for i, (p0, p1, r, j, sd) in enumerate(arc_specs)]
    for aa in arm_arcs:
        SA.keyframe_visibility(aa, ((f_arm - 4, f_end),), total_frames=C.TOTAL_FRAMES)

    # 8 rail-contact micro-sparks sizzling at the top/bottom armature brush contact interfaces
    rng_m, micro_sparks = random.Random(610), []
    for mi in range(8):
        z_br = 2.171 if mi < 4 else 2.029
        dx_m = rng_m.uniform(-0.115, 0.055)
        ms = _make_spark_bar(col, f"VFX_Armature_MicroSpark_{mi}", rng_m.uniform(0.024, 0.052), rng_m.uniform(0.0026, 0.0044), mats["armature_plasma_arc"], root)
        ms.rotation_euler = (0.0, rng_m.uniform(-0.45, 0.45), rng_m.uniform(-0.25, 0.25))
        SA.keyframe_visibility(ms, ((f_arm - 2, f_end),), total_frames=C.TOTAL_FRAMES)
        micro_sparks.append((ms, dx_m, z_br, mi))

    # 2. Animated glowing directional current pulses along Feed (+Z), Rail 1 (+X), Rail 2 (-X), Return (-Z)
    pulse_defs = [
        ("FeedUp", "+Z", mats["current_surge_rail1"], f_r1, 3),
        ("Rail1Fwd", "+X", mats["current_surge_rail1"], f_r1 + 4, 3),
        ("Rail2Ret", "-X", mats["current_surge_rail2"], f_r2, 3),
        ("RetDown", "-Z", mats["current_surge_rail2"], f_r2, 3),
    ]
    pulses: list[tuple[Any, str, int, int]] = []
    for tag, ax, mt, f0, cnt in pulse_defs:
        for pi in range(cnt):
            po = _make_pulse_dart(col, f"VFX_CurrentPulse_{tag}_{pi}", mt, root, axis=ax)
            SA.keyframe_visibility(po, ((f0, f_end),), total_frames=C.TOTAL_FRAMES)
            pulses.append((po, tag, pi, cnt))

    # Animate armature arcs, micro-sparks & traveling directional pulses on adaptive keyframes
    for fi in kfs:
        sx = min(C.projectile_kinematics(float(fi))["sled_x"], C.BARREL_MUZZLE_X - 0.06)
        t_s = fi / float(C.FPS)
        for idx, aa in enumerate(arm_arcs):
            jit_z = 0.004 * math.sin(fi * 0.72 + idx * 1.9)
            aa.location = (sx, 0.0, jit_z)
            aa.keyframe_insert("location", frame=fi)
        for ms, dx_m, z_br, mi in micro_sparks:
            flick = 0.65 + 0.55 * abs(math.sin(fi * 0.85 + mi * 1.3))
            ms.location = (sx + dx_m - 0.015 * math.sin(fi * 0.6 + mi), -0.074, z_br + (0.004 if z_br > 2.1 else -0.004) * math.sin(fi * 0.9 + mi))
            ms.scale = (flick, flick, flick)
            ms.keyframe_insert("location", frame=fi)
            ms.keyframe_insert("scale", frame=fi)
        for po, tag, pi, cnt in pulses:
            u = (t_s * 1.45 + pi / float(cnt)) % 1.0
            if tag == "FeedUp":
                po.location = (-3.58, -0.074, C.lerp(-2.12, 2.16, u))
            elif tag == "RetDown":
                po.location = (-3.37, -0.074, C.lerp(1.96, -2.12, u))
            elif tag == "Rail1Fwd":
                po.location = (C.lerp(-3.55, max(-3.00, sx - 0.04), u), -0.086, 2.180)
            else:
                po.location = (C.lerp(max(-3.00, sx - 0.04), -3.37, u), -0.086, 2.020)
            po.keyframe_insert("location", frame=fi)
    for obj in (*arm_arcs, *(m[0] for m in micro_sparks), *(p[0] for p in pulses)):
        SA.set_fcurve_interp(obj, "LINEAR", data_paths=("location", "scale"))

    # 3. Two heated cyan-amber plasma contact trail streaks behind accelerating sled (f=1237..1326)
    trails: list[Any] = []
    for t_nm, tz in (("VFX_RailTrail_Top", 2.172), ("VFX_RailTrail_Bot", 2.028)):
        tr = make_cone_fn(col, t_nm, 1.0, 0.018, 0.006, 0.14, 710 if tz > 2.1 else 711, mats["rail_contact_trail"], root, segs=16, rings_n=12)
        tr.rotation_euler = (0.0, 0.0, math.pi)  # Points -X rearward from sled!
        SA.keyframe_visibility(tr, ((f_lnc, f_end),), total_frames=C.TOTAL_FRAMES)
        for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_lnc - 2, f_end + 2),)):
            if f_lnc <= fi <= f_end:
                sx = min(C.projectile_kinematics(float(fi))["sled_x"], C.BARREL_MUZZLE_X - 0.08)
                t_len = max(0.18, min(2.45, (sx - C.ARMATURE_START_X) * 0.92 + 0.18))
                tr.location = (sx - 0.08, -0.064, tz)
                tr.scale = (t_len, 1.0, 1.0)
                tr.keyframe_insert("location", frame=fi)
                tr.keyframe_insert("scale", frame=fi)
        SA.set_fcurve_interp(tr, "LINEAR", data_paths=("location", "scale"))
        trails.append(tr)

    # 4. Thirty sliding rail-contact plasma sparks erupting rearward behind accelerating sled (f=1237..1326)
    rng_s, rail_sparks = random.Random(740), []
    for si in range(30):
        is_top = (si % 2 == 0)
        z0 = 2.172 if is_top else 2.028
        f0 = f_lnc + int((si / 30.0) * max(1, f_end - f_lnc - 10))
        sx0 = min(C.projectile_kinematics(float(f0))["sled_x"], C.BARREL_MUZZLE_X - 0.10) - 0.06
        mat_sp = mats["armor_spall_sparks"] if (si % 3 != 0) else mats["armature_plasma_arc"]
        sp = _make_spark_bar(col, f"VFX_RailContactSpark_{si:02d}", rng_s.uniform(0.055, 0.165), rng_s.uniform(0.0030, 0.0062), mat_sp, root)
        vx = -rng_s.uniform(4.2, 11.5)
        vy = rng_s.uniform(-0.85, -0.10)
        vz = (rng_s.uniform(-1.6, -0.25) if is_top else rng_s.uniform(0.25, 1.6))
        for df in (0, 6, 14, 24, 36):
            fi = min(f_end, f0 + df)
            dt = df / float(C.FPS)
            sp.location = (max(-3.55, sx0 + vx * dt), max(-0.34, -0.068 + vy * dt), C.clamp(z0 + vz * dt, 1.88, 2.32))
            sp.rotation_euler = Vector((vx, vy, vz)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi)
            sp.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sp, "LINEAR", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(sp, ((f0, min(f_end, f0 + 34)),), total_frames=C.TOTAL_FRAMES)
        rail_sparks.append(sp)

    return {"arm_arcs": arm_arcs, "micro_sparks": [m[0] for m in micro_sparks], "current_pulses": [p[0] for p in pulses], "rail_trails": trails, "rail_sparks": rail_sparks}
