"""hero_railgun_vfx_target.py — Clean Translucent Cyan-Blue B-Field Loops (RHR), Luminous Molten-Amber Lorentz Chevrons & Plasma Orchestrator (<= 230 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_railgun_target as TGT
import railgun_contract as C
import railgun_vfx_plasma as PLASMA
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
    bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = shadow
    return _link(col, obj, parent)


def _make_torus(col: Any, name: str, maj_r: float, min_r: float, mat: Any, parent: Any, *, maj_s: int = 44, min_s: int = 12, curl_sign: float = 1.0) -> Any:
    """Sleek clean translucent cyan-blue 3D B-field loop in Y-Z plane with 2 crisp Right-Hand-Rule curl arrowheads."""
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
    # Exact Right-Hand-Rule curl arrowheads: Top rail (+X -> curl_sign=+1.0), Bot rail (-X -> curl_sign=-1.0) -> B points +Y inside bore!
    for ang in (math.pi, 0.5 * math.pi * curl_sign):
        pos = Vector((0.0, maj_r * math.cos(ang), maj_r * math.sin(ang)))
        tan = Vector((0.0, -math.sin(ang) * curl_sign, math.cos(ang) * curl_sign)).normalized()
        rot = tan.to_track_quat("Z", "X").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=min_r * 2.6, radius2=0.0005, depth=min_r * 6.4, matrix=Matrix.Translation(pos) @ rot)
    return _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)


def _make_chevron(col: Any, name: str, mat: Any, parent: Any) -> Any:
    """Luminous beveled 3D swept molten-amber forward (+X) Lorentz thrust chevron nested inside rail bore gap."""
    bm = bmesh.new()
    # Sleek swept V-chevron silhouette pointing +X (clean aerodynamic force vector, zero boxy stick!)
    pts = [(-0.072, 0.056), (-0.018, 0.056), (0.088, 0.0), (-0.018, -0.056), (-0.072, -0.056), (0.016, 0.0)]
    fr = [bm.verts.new((x, -0.014, z)) for x, z in pts]
    bk = [bm.verts.new((x, 0.014, z)) for x, z in pts]
    bm.faces.new(fr)
    bm.faces.new(list(reversed(bk)))
    for i in range(len(pts)):
        jn = (i + 1) % len(pts)
        bm.faces.new((fr[i], fr[jn], bk[jn], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect="EDGES")
    return _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)


def _make_arc_ribbon(col: Any, name: str, p0: Vector, p1: Vector, rad: float, jag: float, seed: int, mat: Any, parent: Any) -> Any:
    """High-res organic branching hot-white/cyan plasma arc filament (28 steps, multi-octave curl + crackle, ZERO flat zig-zag sticks!)."""
    rng, steps, segs = random.Random(seed), 28, 10
    dv = p1 - p0
    u_ax = dv.normalized() if dv.length > 1e-6 else Vector((0, 0, 1))
    t1 = u_ax.cross(Vector((1, 0, 0)) if abs(u_ax.x) < 0.85 else Vector((0, 1, 0))).normalized()
    t2 = u_ax.cross(t1).normalized()
    ph1, ph2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    bm, rings = bmesh.new(), []
    for i in range(steps + 1):
        t = i / steps
        env = math.sin(math.pi * t)
        # Smooth organic plasma S-curl combined with sharp high-frequency ionization kinks
        c1 = (0.58 * math.sin(t * 9.5 + ph1) + 0.28 * math.sin(t * 23.0 + ph2) + rng.uniform(-0.32, 0.32)) * jag * env
        c2 = (0.58 * math.cos(t * 8.5 + ph2) + 0.28 * math.cos(t * 21.0 + ph1) + rng.uniform(-0.32, 0.32)) * jag * env
        ctr = p0.lerp(p1, t) + t1 * c1 + t2 * c2
        # Flared contact roots + pinched intense plasma waist
        rh = rad * (1.25 - 0.52 * env + 0.14 * math.sin(t * 17.0 + ph1))
        rings.append([bm.verts.new(ctr + (t1 * math.cos(2 * math.pi * j / segs) + t2 * math.sin(2 * math.pi * j / segs)) * rh) for j in range(segs)])
    for i in range(steps):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
    return _finish_mesh(col, name, bm, [mat], parent, smooth=True, shadow=False)


def _add_point_light(col: Any, name: str, loc: tuple[float, float, float], rgb: tuple[float, float, float], radius: float, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = rgb, radius, 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_glossy = False
    obj.visible_camera = False
    return _link(col, obj, parent)


def _build_electrodynamics(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """Clean translucent cyan-blue B-field loops (RHR), luminous molten-amber Lorentz chevrons & cyan current ribbons."""
    # Cap industrial cabinet status LEDs strictly <= 3.0 (ZERO bright neon tubes!)
    _set_val_keys(mats["capacitor_charge_glow"], "Cap_Glow_Strength", [
        (fi, 0.65 + 2.35 * C.electrical_circuit_state(float(fi))["cap_glow"] * (0.90 + 0.10 * math.sin(fi * 0.45)))
        for fi in range(1, C.TOTAL_FRAMES + 1, 6)
    ])
    fc = C.EV["contactor_slam"]
    for i in range(4):
        sp = _make_arc_ribbon(col, f"VFX_Contactor_Spark_{i}", Vector((-3.58, -0.075, -1.02 + 0.06 * i)), Vector((-3.55, -0.068, -0.84 - 0.04 * i)), 0.0038, 0.018, 70 + i, mats["contactor_spark"], root)
        SA.keyframe_visibility(sp, ((fc - 1, fc + 32),), total_frames=C.TOTAL_FRAMES)
    _set_val_keys(mats["contactor_spark"], "Contactor_Arc_Strength", [(1, 0.0), (fc - 2, 0.0), (fc, 11.0), (fc + 12, 5.8), (fc + 34, 0.0)])
    lt_c = _add_point_light(col, "VFX_Contactor_Light", (-3.55, -0.22, -0.93), (0.08, 0.65, 1.0), 0.25, root)
    for fi, e in ((1, 0.0), (fc - 2, 0.0), (fc, 180.0), (fc + 10, 90.0), (fc + 34, 0.0)):
        lt_c.data.energy = e; lt_c.data.keyframe_insert("energy", frame=fi)

    import railgun_vfx_circuit as CIRC

    f_r1, f_r2, f_end = fc, C.EV["return_rail_complete"], C.EV["cutaway_close"]
    bus_up = _make_arc_ribbon(col, "VFX_Current_BusbarUp", Vector((-3.58, -0.068, -2.20)), Vector((-3.58, -0.068, 2.21)), 0.0055, 0.0014, 11, mats["current_surge_rail1"], root)
    bus_dn = _make_arc_ribbon(col, "VFX_Current_BusbarDown", Vector((-3.37, -0.068, 1.99)), Vector((-3.37, -0.068, -2.20)), 0.0055, 0.0014, 12, mats["current_surge_rail2"], root)
    r1_s = _make_arc_ribbon(col, "VFX_Current_Rail1", Vector((0.0, -0.082, 2.180)), Vector((1.0, -0.082, 2.180)), 0.0052, 0.0010, 13, mats["current_surge_rail1"], root)
    r2_s = _make_arc_ribbon(col, "VFX_Current_Rail2", Vector((0.0, -0.082, 2.020)), Vector((1.0, -0.082, 2.020)), 0.0052, 0.0010, 14, mats["current_surge_rail2"], root)
    r1_s.location, r2_s.location = (-3.58, 0.0, 0.0), (-3.37, 0.0, 0.0)
    for obj, w0 in ((bus_up, f_r1), (r1_s, f_r1 + 4), (r2_s, f_r2), (bus_dn, f_r2)):
        SA.keyframe_visibility(obj, ((w0, f_end),), total_frames=C.TOTAL_FRAMES)

    # 4 clean, well-spaced translucent cyan-blue RHR B-field pairs (8 loops total -> ZERO clutter, ZERO magenta in f=1020!)
    f_bf, f_lnc = C.EV["magnetic_rings_ignite"], C.EV["lorentz_launch_slam"]
    bf_rings: list[tuple[Any, float]] = []
    for idx, u_frac in enumerate((0.14, 0.38, 0.62, 0.86)):
        for r_idx, (rz, c_sgn) in enumerate(((C.RAIL_TOP_Z, 1.0), (C.RAIL_BOT_Z, -1.0))):
            tr = _make_torus(col, f"VFX_BField_Ring_{idx}_{r_idx}", 0.092, 0.0036, mats["bfield_ring_glow"], root, curl_sign=c_sgn)
            tr.location = (-3.45 + 0.32 * idx, 0.0, rz)
            SA.keyframe_visibility(tr, ((f_bf - 6, f_end),), total_frames=C.TOTAL_FRAMES)
            bf_rings.append((tr, u_frac))

    # 5 luminous molten-amber swept Lorentz Force chevrons surging behind accelerating armature in f=1266!
    chevrons = [_make_chevron(col, f"VFX_Lorentz_Chevron_{idx}", mats["lorentz_force_chevron"], root) for idx in range(5)]
    for idx, ch in enumerate(chevrons):
        f_show = next((f for f in range(f_lnc - 4, f_end + 1) if min(C.projectile_kinematics(float(f))["sled_x"], C.BARREL_MUZZLE_X - 0.06) - 0.22 - 0.16 * idx >= -3.50), f_end + 1)
        SA.keyframe_visibility(ch, ((f_show, f_end),) if f_show <= f_end else (), total_frames=C.TOTAL_FRAMES)

    lt_arm = _add_point_light(col, "VFX_Armature_GlowLight", (C.ARMATURE_START_X, -0.26, C.BARREL_Z + 0.06), (0.08, 0.72, 1.0), 0.12, root)
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_lnc - 4, C.EV["mach7_plasma_crack"] + 8),))
    circ_out = CIRC.build_armature_arcs_and_pulses(col, mats, root, make_arc_fn=_make_arc_ribbon, make_cone_fn=PLASMA._make_billowing_plume, kfs=kfs)
    for fi in kfs:
        sx_rail = min(C.projectile_kinematics(float(fi))["sled_x"], C.BARREL_MUZZLE_X - 0.06)
        st = C.electrical_circuit_state(float(fi))
        r1_s.scale, r2_s.scale = (max(0.18, sx_rail + 3.58), 1.0, 1.0), (max(0.12, sx_rail + 3.37), 1.0, 1.0)
        r1_s.keyframe_insert("scale", frame=fi); r2_s.keyframe_insert("scale", frame=fi)
        bf_s = 0.90 + 0.18 * st["bfield_rings"] * (0.94 + 0.06 * math.sin(fi * 0.32))
        for tr, u_frac in bf_rings:
            tr.location.x, tr.scale = C.lerp(-3.50, max(-3.00, sx_rail - 0.16), u_frac), (1.0, bf_s, bf_s)
            tr.keyframe_insert("location", frame=fi); tr.keyframe_insert("scale", frame=fi)
        sc = 0.92 + 0.26 * st["lorentz_arrows"]
        for idx, ch in enumerate(chevrons):
            ch.location, ch.scale = (max(-3.50, sx_rail - 0.22 - 0.16 * idx), -0.022, C.BARREL_Z), (sc, sc, sc)
            ch.keyframe_insert("location", frame=fi); ch.keyframe_insert("scale", frame=fi)
        lt_arm.location = (sx_rail + 0.04, -0.26, C.BARREL_Z + 0.06)
        lt_arm.data.energy = 24.0 * st["armature_arc"] * C.cutaway_state(float(fi))
        lt_arm.keyframe_insert("location", frame=fi); lt_arm.data.keyframe_insert("energy", frame=fi)

    for mk, sn, pn, stk, g, ps in (
        ("current_surge_rail1", "Surge_Strength", "Surge_Phase", "rail1_current", 10.5, -28.0),
        ("current_surge_rail2", "Surge_Strength", "Surge_Phase", "rail2_current", 9.8, 28.0),
        ("armature_plasma_arc", "Arc_Strength", "", "armature_arc", 15.5, 0.0),
        ("bfield_ring_glow", "BField_Strength", "BField_Phase", "bfield_rings", 6.8, 14.0),
        ("lorentz_force_chevron", "Lorentz_Strength", "Lorentz_Phase", "lorentz_arrows", 13.5, -28.0),
    ):
        _set_val_keys(mats[mk], sn, [(fi, g * C.electrical_circuit_state(float(fi))[stk] * (0.92 + 0.08 * math.sin(fi * 0.55) if mk == "armature_plasma_arc" else 1.0)) for fi in range(1, C.TOTAL_FRAMES + 1, 6)])
        if pn:
            _set_val_keys(mats[mk], pn, [(1, 0.0), (C.TOTAL_FRAMES, ps * C.DURATION_S)])
    res = {"bus_up": bus_up, "bus_dn": bus_dn, "r1_stream": r1_s, "r2_stream": r2_s, "bf_rings": [t for t, _ in bf_rings], "chevrons": chevrons, "armature_light": lt_arm}
    res.update(circ_out)
    return res


def build_railgun_vfx_and_target(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all electrodynamic VFX, Beat-1A pre-charge bore shimmer, 4-layer Mach-7 plasma & 3x RHA steel armor."""
    roots = local_roots if local_roots is not None else {}
    vfx_root = roots.get("vfx") or bpy.data.objects.new("VFX_Railgun_Root", None)
    _link(col, vfx_root)
    roots.setdefault("vfx", vfx_root)
    out: dict[str, Any] = {"vfx_root": vfx_root}
    out.update(_build_electrodynamics(col, mats, vfx_root))
    out.update(PLASMA.build_precharge_and_muzzle_plasma(col, mats, vfx_root, add_point_light_fn=_add_point_light))
    out.update(TGT.build_triple_armor_target(col, mats, roots.get("target") or vfx_root))
    return out
