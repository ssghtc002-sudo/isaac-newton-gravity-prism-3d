"""hero_cannon_blast_vfx.py — S-Jaw Linstock, 48 Sparks, Downward Vent Jet, Forward Muzzle Blast & Prandtl-Glauert Collar (<= 260 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cannon_contract as C
import studio_animation as SA


def mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
             loc: tuple[float, float, float] = (0.0, 0.0, 0.0), shadow: bool = True, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.visible_shadow = loc, shadow
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()
    return obj


def _organic_lobe(name: str, subdiv: int, radii: tuple[float, float, float], amp: float,
                  seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rx, ry, rz = radii
    for v in bm.verts:
        p = v.co
        n1 = math.sin(p.x * 4.1 + seed) * math.cos(p.y * 4.9 - seed * 0.7) * math.sin(p.z * 4.5 + seed * 1.2)
        n2 = 0.45 * math.sin(p.x * 9.3 - p.y * 8.1 + p.z * 7.7 + seed * 2.3)
        d = 1.0 + amp * (n1 + n2)
        v.co = Vector((p.x * rx * d, p.y * ry * d, p.z * rz * d))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, col, [mat], parent=parent, loc=loc, shadow=False)


def _forward_plume_lobe(name: str, subdiv: int, length_x: float, ry: float, rz: float, amp: float,
                        seed: float, col: Any, mat: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    """Directional +X tapering plume strictly bounded at `local_x >= 0.0` (ZERO clipping behind bulwark)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        p = v.co
        u = max(0.0, min(1.0, 0.5 * (p.x + 1.0)))
        n1 = math.sin(u * 7.2 + seed) * math.cos(p.y * 5.2 - seed * 0.7) * math.sin(p.z * 5.0 + seed * 1.3)
        n2 = 0.42 * math.sin(u * 13.5 - p.y * 8.4 + p.z * 7.9 + seed * 2.1)
        d = 1.0 + amp * (n1 + n2)
        taper = (0.16 + 0.84 * (u ** 0.55)) * max(0.08, math.sin(math.pi * (u ** 0.72))) ** 0.45
        lx = max(0.0, u * length_x * (1.0 + 0.14 * amp * n1))
        v.co = Vector((lx, p.y * ry * taper * d, p.z * rz * taper * d))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, col, [mat], parent=parent, loc=loc, shadow=False)


def _point_light(name: str, loc: tuple[float, float, float], color: tuple[float, float, float],
                 radius: float, col: Any, parent: Any) -> Any:
    ld = bpy.data.lights.new(name, type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = color, radius, 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_tube_along(bm: Any, pts: list[Vector], radii: list[float], n_rad: int = 12, twist: float = 0.0) -> None:
    n = len(pts)
    uv_l = bm.loops.layers.uv.verify()
    rings = []
    arc = 0.0
    for i, p in enumerate(pts):
        if i > 0:
            arc += (p - pts[i - 1]).length
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        n1 = t.cross(Vector((0.0, 0.0, 1.0)))
        if n1.length < 1e-4:
            n1 = t.cross(Vector((1.0, 0.0, 0.0)))
        n1.normalize()
        n2 = t.cross(n1).normalized()
        r0 = radii[i]
        rings.append([
            bm.verts.new(p + (n1 * math.cos(2.0 * math.pi * j / n_rad) + n2 * math.sin(2.0 * math.pi * j / n_rad))
                         * r0 * (1.0 + twist * math.cos(3.0 * (2.0 * math.pi * j / n_rad) + 38.0 * arc)))
            for j in range(n_rad)
        ])
    for i in range(n - 1):
        for j in range(n_rad):
            j2 = (j + 1) % n_rad
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
            for lp, uv in zip(f.loops, ((i * 0.25, j / n_rad), ((i + 1) * 0.25, j / n_rad), ((i + 1) * 0.25, (j + 1) / n_rad), (i * 0.25, (j + 1) / n_rad))):
                lp[uv_l].uv = uv


def build_linstock_and_ignition(col: Any, mats: dict[str, Any], hero_root: Any) -> dict[str, Any]:
    """S-jaw forged iron linstock + curved slow-match + 48 fine ballistic sparks + downward vent jet."""
    bm_p = bmesh.new()
    bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=22, radius1=0.016, radius2=0.004, depth=0.009)
    for i in range(36):
        ang = i * 2.39996
        rr = 0.004 + 0.014 * ((i * 0.618034) % 1.0)
        bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=0.0014 + 0.0005 * ((i * 0.7548) % 1.0),
                                   matrix=Matrix.Translation((rr * math.cos(ang), rr * math.sin(ang), -0.003 + 0.0035 * (1.0 - rr / 0.018))))
    prime = mesh_obj("Cannon_PrimingPowder", bm_p, col, [mats["black_powder"]], parent=hero_root, loc=(C.TOUCHHOLE_X, 0.0, C.TOUCHHOLE_TOP_Z + 0.004), smooth=False)
    SA.keyframe_visibility(prime, [(1, 565)], total_frames=C.TOTAL_FRAMES)

    lroot = bpy.data.objects.new("Cannon_Linstock_Root", None)
    lroot.parent = hero_root
    col.objects.link(lroot)
    bm_ls, bm_jaws, bm_sm = bmesh.new(), bmesh.new(), bmesh.new()
    bmesh.ops.create_cone(bm_ls, cap_ends=True, cap_tris=False, segments=20, radius1=0.013, radius2=0.010, depth=0.52,
                          matrix=Matrix.Translation((-0.25, -0.15, 0.25)) @ Euler((math.radians(-30.0), math.radians(-42.0), 0.0), "XYZ").to_matrix().to_4x4())
    mesh_obj("Cannon_Linstock_Staff", bm_ls, col, [mats["ramrod_wood"]], parent=lroot)

    # Forged dark-iron S-shaped linstock jaws/fork gripping slow-match cord
    bmesh.ops.create_cone(bm_jaws, cap_ends=True, cap_tris=False, segments=18, radius1=0.014, radius2=0.011, depth=0.055,
                          matrix=Matrix.Translation((-0.095, -0.058, 0.098)) @ Euler((math.radians(-30.0), math.radians(-42.0), 0.0), "XYZ").to_matrix().to_4x4())
    for side in (-1.0, 1.0):
        j_pts = [Vector((-0.082, -0.050, 0.086)), Vector((-0.068, -0.042 + side * 0.018, 0.072)),
                 Vector((-0.046, -0.028 + side * 0.020, 0.052)), Vector((-0.032, -0.018 + side * 0.007, 0.036))]
        _add_tube_along(bm_jaws, j_pts, [0.0045, 0.0042, 0.0038, 0.0032], n_rad=8)
    bmesh.ops.create_cone(bm_jaws, cap_ends=True, cap_tris=False, segments=10, radius1=0.0035, radius2=0.0035, depth=0.034,
                          matrix=Matrix.Translation((-0.044, -0.026, 0.050)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    bmesh.ops.recalc_face_normals(bm_jaws, faces=bm_jaws.faces)
    mesh_obj("Cannon_Linstock_Jaws", bm_jaws, col, [mats["iron_ball"]], parent=lroot)

    # Curved, gently twisted braided slow-match cord running through jaws down to ember tip
    sm_pts = [
        Vector((-0.135, -0.070, 0.118)), Vector((-0.105, -0.065, 0.088)), Vector((-0.074, -0.052, 0.078)),
        Vector((-0.048, -0.030, 0.054)), Vector((-0.030, -0.017, 0.036)), Vector((-0.018, -0.008, 0.022)),
        Vector((-0.008, -0.003, 0.011)), Vector((0.0, 0.0, 0.003)),
    ]
    _add_tube_along(bm_sm, sm_pts, [0.0062, 0.0062, 0.0062, 0.0060, 0.0058, 0.0055, 0.0050, 0.0042], n_rad=12, twist=0.14)
    bmesh.ops.recalc_face_normals(bm_sm, faces=bm_sm.faces)
    mesh_obj("Cannon_SlowMatch_Cord", bm_sm, col, [mats.get("hemp_rope_uv") or mats["hemp_rope"]], parent=lroot)

    ember = _organic_lobe("VFX_MatchEmber_Tip", 3, (0.0082, 0.0078, 0.0095), 0.22, 1.9, col, mats["match_ember"], lroot, (0.0, 0.0, 0.002))
    mlight = _point_light("Light_MatchEmber", (0.0, -0.014, 0.014), (1.0, 0.54, 0.12), 0.022, col, lroot)
    for f in sorted(set(range(454, 712, 4)) | {455, 468, 532, 545, 595, 710}):
        vis, pos = C.slow_match_tip(float(f))
        lroot.location, mlight.data.energy = pos, (12.0 if vis else 0.0)
        lroot.keyframe_insert("location", frame=f)
        mlight.data.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp((lroot, mlight.data), interp="BEZIER", handle_type="AUTO_CLAMPED")
    for o in (lroot, ember, *lroot.children):
        SA.keyframe_visibility(o, [(455, 710)], total_frames=C.TOTAL_FRAMES)

    flare = _organic_lobe("VFX_Touchhole_Flare", 3, (0.024, 0.020, 0.044), 0.28, 3.4, col, mats["touchhole_flame"], hero_root, (C.TOUCHHOLE_X, 0.0, C.TOUCHHOLE_TOP_Z + 0.026))
    tlight = _point_light("Light_Touchhole_Spark", (C.TOUCHHOLE_X, -0.04, C.TOUCHHOLE_TOP_Z + 0.05), (1.0, 0.44, 0.06), 0.036, col, hero_root)

    # 48 fine 1.5-2.5mm asymmetric velocity-aligned ballistic spark streaks
    bm_sp = bmesh.new()
    for i in range(48):
        ang = (i * 2.399963 + 0.37 * math.sin(i * 1.9)) % (2.0 * math.pi)
        elev = math.radians(14.0 + 66.0 * ((i * 0.618034 + 0.17) % 1.0))
        dist = 0.024 + 0.165 * (((i * 0.754877) % 1.0) ** 1.15)
        vdir = Vector((math.cos(elev) * math.cos(ang), math.cos(elev) * math.sin(ang), math.sin(elev))).normalized()
        rad = 0.00085 + 0.00040 * ((i * 0.56984) % 1.0)
        slen = 0.012 + 0.022 * ((i * 0.4317) % 1.0)
        rot_m = vdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=6, radius1=rad * 0.45, radius2=rad,
                              depth=slen, matrix=Matrix.Translation(vdir * dist) @ rot_m)
    sparks = mesh_obj("VFX_Touchhole_Sparks", bm_sp, col, [mats["spark_amber"]], parent=hero_root, loc=(C.TOUCHHOLE_X, 0.0, C.TOUCHHOLE_TOP_Z + 0.008), shadow=False)

    # Tight turbulent downward-jetting flame stream strictly recessed inside vent channel (local_z in [-0.074, 0.0])
    bm_j = bmesh.new()
    bmesh.ops.create_icosphere(bm_j, subdivisions=3, radius=1.0)
    for v in bm_j.verts:
        p = v.co
        u = max(0.0, min(1.0, 0.5 * (1.0 - p.z)))
        turb = 1.0 + 0.24 * math.sin(u * 18.0 + p.x * 7.0) * math.cos(p.y * 7.5 - u * 11.0)
        rj = (0.0056 - 0.0028 * u) * max(0.20, math.sin(math.pi * (u ** 0.65))) ** 0.35 * turb
        v.co = Vector((p.x * rj, p.y * rj, -u * 0.074))
    bmesh.ops.recalc_face_normals(bm_j, faces=bm_j.faces)
    jet = mesh_obj("VFX_Vent_FlameJet", bm_j, col, [mats["touchhole_flame"]], parent=hero_root, loc=(C.TOUCHHOLE_X, -0.001, C.TOUCHHOLE_TOP_Z - 0.003), shadow=False)

    for f in sorted(set(range(528, 700, 3)) | {530, 532, 545, 575, 695}):
        g = C.touchhole_spark_intensity(float(f))
        s = max(0.01, 0.14 + 1.15 * g)
        flare.scale = (s, s, s * (1.05 + 0.28 * math.sin(f * 0.9)))
        sparks.scale = (max(0.01, 0.22 + 1.15 * g),) * 2 + (max(0.01, 0.28 + 1.25 * g),)
        tlight.data.energy = 26.0 * g
        flare.keyframe_insert("scale", frame=f)
        sparks.keyframe_insert("scale", frame=f)
        tlight.data.keyframe_insert("energy", frame=f)
    for f in sorted(set(range(670, 965, 4)) | {672, 708, 744, 820, 840, 960}):
        d = C.vent_flame_jet_depth(float(f))
        jet.scale = (max(0.05, 0.55 + 0.55 * d), max(0.05, 0.55 + 0.55 * d), max(0.02, d))
        jet.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp((flare, sparks, jet, tlight.data), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(flare, [(530, 695)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(sparks, [(530, 695)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(jet, [(672, 960)], total_frames=C.TOTAL_FRAMES)
    return {"linstock": lroot, "flare": flare, "jet": jet}


def _build_supersonic_wake(col: Any, mats: dict[str, Any], env_root: Any, m_exit: int) -> dict[str, Any]:
    """Velocity-locked 2-layer delicate wispy smoke wake + 42 crisp micro ember flecks trailing hot cannonball (ZERO flat cone/pancakes)."""
    wake_mat = mats.get("ballistic_wake") or mats["residual_smoke"]
    ember_mat = mats.get("muzzle_ember") or mats["spark_amber"]
    wakes: list[Any] = []
    for idx, (nm, length_x, r_max, seed) in enumerate((
        ("VFX_Ballistic_SmokeInner", 0.78, 0.068, 2.3),
        ("VFX_Ballistic_SmokeOuter", 1.04, 0.112, 6.7),
    )):
        bm_w = bmesh.new()
        bmesh.ops.create_icosphere(bm_w, subdivisions=4, radius=1.0)
        for v in bm_w.verts:
            p = v.co
            u = max(0.0, min(1.0, 0.5 * (1.0 - p.x)))
            taper = (0.28 + 0.72 * (u ** 0.65)) * (max(0.08, math.sin(math.pi * (u ** 0.72))) ** 0.48)
            turb = 1.0 + 0.28 * math.sin(u * 13.0 + p.y * 5.2 + seed) * math.cos(p.z * 5.4 - u * 9.0 + seed * 0.7)
            v.co = Vector((-0.072 - u * length_x, p.y * r_max * taper * turb, p.z * r_max * taper * turb))
        bmesh.ops.recalc_face_normals(bm_w, faces=bm_w.faces)
        wakes.append(mesh_obj(nm, bm_w, col, [wake_mat], parent=env_root, shadow=False))

    # 42 tiny needle-thin velocity-aligned glowing spark/ember flecks streaming in the turbulent slipstream
    bm_ef = bmesh.new()
    for i in range(42):
        ang = (i * 2.399963) % (2.0 * math.pi)
        u_d = (i * 0.618034) % 1.0
        lx = -0.095 - 0.88 * (u_d ** 0.90)
        rr = (0.018 + 0.078 * ((i * 0.754877) % 1.0)) * (0.35 + 0.65 * u_d)
        rad = 0.0011 + 0.0009 * ((i * 0.56984) % 1.0)
        slen = 0.022 + 0.026 * ((i * 0.4317) % 1.0)
        vdir = Vector((1.0, 0.12 * math.cos(ang), 0.12 * math.sin(ang) - 0.06 * u_d)).normalized()
        rot_m = vdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm_ef, cap_ends=True, cap_tris=False, segments=6, radius1=rad * 0.32, radius2=rad,
            depth=slen, matrix=Matrix.Translation((lx, rr * math.cos(ang), rr * math.sin(ang))) @ rot_m,
        )
    bmesh.ops.recalc_face_normals(bm_ef, faces=bm_ef.faces)
    flecks = mesh_obj("VFX_Ballistic_EmberFlecks", bm_ef, col, [ember_mat], parent=env_root, shadow=False)

    f_end = C.TARGET_IMPACT_F - 3
    for f in sorted(set(range(m_exit + 8, f_end + 1, 3)) | {m_exit + 8, 1054, 1134, 1194, 1196, f_end}):
        _, bx0 = C.cannonball_pose(float(f))
        by0, bz0 = C.cannonball_yz(float(f))
        _, bx1 = C.cannonball_pose(float(min(f + 1, f_end + 1)))
        by1, bz1 = C.cannonball_yz(float(min(f + 1, f_end + 1)))
        vel = Vector((bx1 - bx0, by1 - by0, bz1 - bz0))
        rot = vel.normalized().to_track_quat("X", "Z").to_euler("XYZ") if vel.length > 1e-5 else Euler((0.0, 0.0, 0.0), "XYZ")
        g = C.smoothstep(float(m_exit + 8), float(m_exit + 32), float(f))
        for idx, wk in enumerate(wakes):
            wk.location = (bx0, by0, bz0)
            wk.rotation_euler = Euler((rot.x + (0.14 if idx else -0.10) * (f - m_exit), rot.y, rot.z), "XYZ")
            sc = max(0.06, (0.48 + 0.52 * g) * (1.0 + 0.06 * math.sin(f * 0.35 + idx * 2.0)))
            wk.scale = (sc, sc, sc)
            wk.keyframe_insert("location", frame=f); wk.keyframe_insert("rotation_euler", frame=f); wk.keyframe_insert("scale", frame=f)
        flecks.location, flecks.rotation_euler = (bx0, by0, bz0), rot
        f_sc = max(0.06, 0.55 + 0.45 * g)
        flecks.scale = (f_sc, f_sc, f_sc)
        flecks.keyframe_insert("location", frame=f); flecks.keyframe_insert("rotation_euler", frame=f); flecks.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp([*wakes, flecks], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for obj in (*wakes, flecks):
        SA.keyframe_visibility(obj, [(m_exit + 8, f_end)], total_frames=C.TOTAL_FRAMES)
    return {"wake": wakes[0], "wake_outer": wakes[1], "ballistic_embers": flecks}


def _build_breech_pressure_arcs(col: Any, mat: Any, hero_root: Any) -> list[Any]:
    """3 glowing amber-gold expanding gas pressure-wave arcs pulsing forward behind wadding & iron ball (f=756..1002)."""
    arcs: list[Any] = []
    for idx in range(3):
        bm, n_c, n_p = bmesh.new(), 24, 10
        r_mid, r_t = 0.058, 0.0038
        rings = [
            [bm.verts.new((0.006 * math.cos(2.0 * math.pi * ip / n_p),
                           (r_mid + r_t * math.sin(2.0 * math.pi * ip / n_p)) * math.cos(math.radians(-85.0 + 170.0 * ic / n_c)),
                           (r_mid + r_t * math.sin(2.0 * math.pi * ip / n_p)) * math.sin(math.radians(-85.0 + 170.0 * ic / n_c))))
             for ip in range(n_p)]
            for ic in range(n_c + 1)
        ]
        for ic in range(n_c):
            for ip in range(n_p):
                ip2 = (ip + 1) % n_p
                bm.faces.new((rings[ic][ip], rings[ic + 1][ip], rings[ic + 1][ip2], rings[ic][ip2]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        arc = mesh_obj(f"VFX_Breech_PressWave_{idx}", bm, col, [mat], parent=hero_root, loc=(0.24, 0.0, C.BORE_Z), shadow=False)
        for f in sorted(set(range(754, 1004, 4)) | {756, 840, 888, 984, 1002}):
            g = C.breech_gas_expansion(float(f))
            phase = ((float(f) - 756.0) / 56.0 + idx / 3.0) % 1.0
            ax = 0.14 + 0.24 * phase
            sc = max(0.04, (0.48 + 0.58 * phase) * (0.35 + 0.65 * g))
            arc.location = (ax, 0.0, C.BORE_Z)
            arc.scale = (1.0 + 0.6 * g, sc, sc)
            arc.keyframe_insert("location", frame=f); arc.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(arc, interp="BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(arc, [(756, 1002)], total_frames=C.TOTAL_FRAMES)
        arcs.append(arc)
    return arcs


def build_breech_muzzle_and_sonic_vfx(col: Any, mats: dict[str, Any], hero_root: Any, env_root: Any) -> dict[str, Any]:
    """Roaring AgX molten breech ignition + pressure waves + burning powder embers + solid-muzzle blast & ballistic wake."""
    import hero_muzzle_vfx as MVFX

    m_exit = C.EV["muzzle_exit"]
    breech = [
        _organic_lobe(f"VFX_BreechGas_{i}", 4, (0.105, 0.044, 0.056), 0.30, 2.5 + i * 3.1, col, mats["breech_blast"],
                      hero_root, (0.085 + i * 0.100, -0.032 - i * 0.006, C.BORE_Z + (i - 1) * 0.010))
        for i in range(3)
    ]
    bm_be = bmesh.new()
    for i in range(44):
        ang = (i * 2.399963) % (2.0 * math.pi)
        ux = -0.14 + 0.30 * ((i * 0.618034) % 1.0)
        rz = (0.012 + 0.052 * ((i * 0.754877) % 1.0)) * math.sin(ang)
        ry = -0.042 - 0.024 * ((i * 0.56984) % 1.0)
        rad = 0.0014 + 0.0012 * ((i * 0.4317) % 1.0)
        vdir = Vector((0.75 + 0.4 * math.cos(ang), -0.35, math.sin(ang))).normalized()
        rot_m = vdir.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_be, cap_ends=True, cap_tris=False, segments=6, radius1=rad * 0.45, radius2=rad,
                              depth=0.009 + 0.014 * ((i * 0.317) % 1.0), matrix=Matrix.Translation((ux, ry, rz)) @ rot_m)
    b_embers = mesh_obj("VFX_Breech_Embers", bm_be, col, [mats["spark_amber"]], parent=hero_root, loc=(0.19, 0.0, C.BORE_Z), shadow=False)

    blight = _point_light("Light_Breech_Blast", (0.18, -0.10, C.BORE_Z + 0.02), (1.0, 0.36, 0.02), 0.08, col, hero_root)
    for f in sorted(set(range(742, 1016, 4)) | {744, 840, 888, 984, 1002, 1012}):
        g = C.breech_gas_expansion(float(f))
        blight.data.energy = 22.0 * g
        blight.data.keyframe_insert("energy", frame=f)
        em_g = C.smoothstep(744.0, 825.0, float(f)) * (1.0 if f <= 1002 else max(0.0, 1.0 - (f - 1002.0) / 10.0))
        b_embers.scale = (max(0.02, 0.35 + 0.75 * em_g), max(0.02, 0.35 + 0.75 * em_g), max(0.02, 0.35 + 0.75 * em_g))
        b_embers.keyframe_insert("scale", frame=f)
        for i, lb in enumerate(breech):
            g_i = C.smoothstep(744.0 + i * 22.0, 848.0 + i * 30.0, float(f)) * (1.0 if f <= 1002 else max(0.0, 1.0 - (f - 1002.0) / 14.0))
            sc = max(0.01, 0.16 + 0.94 * g_i)
            lb.scale = (sc * (1.12 + 0.18 * g), min(1.04, sc), min(1.04, sc))
            lb.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp([blight.data, b_embers, *breech], interp="BEZIER", handle_type="AUTO_CLAMPED")
    for lb in (*breech, b_embers):
        SA.keyframe_visibility(lb, [(744, 1008)], total_frames=C.TOTAL_FRAMES)

    press_arcs = _build_breech_pressure_arcs(col, mats["bore_shock_ring"], hero_root)
    muzzle_out = MVFX.build_layered_muzzle_and_outro_vfx(col, mats, hero_root, env_root, m_exit)
    wake_out = _build_supersonic_wake(col, mats, env_root, m_exit)
    return {"breech_gas": breech, "breech_embers": b_embers, "breech_press_arcs": press_arcs, **wake_out, **muzzle_out}
