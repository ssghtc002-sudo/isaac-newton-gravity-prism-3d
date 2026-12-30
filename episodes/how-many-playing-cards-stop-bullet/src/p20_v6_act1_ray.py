"""p20_v6_act1_ray.py — S3-20 V6 Act 1 Collinear Ballistics (Glock, Bullet, Cam & Exit Puffs, <= 210L).

Aligns the entire Act 1 shot (`f1..166`) along ONE continuous straight 3D ray from the pitched Glock
barrel crown `P_muzzle` straight into the exact center of the forehead card `P_fh` (`f132`), with
zero vertical/longitudinal jump at `f74->f75`, inclined rear-3/4 Bullet-Cam (`f1..74`), horizontal
CONSTANT reset at `f167..TOTAL_FRAMES`, and organic exit puffs replacing the rigid vapor cone pipe.
"""
from __future__ import annotations

import math, random
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

import studio_animation as SA  # noqa: E402
import studio_v6_headshot as V6H  # noqa: E402

_HINGE_LOC = Vector((-0.080, 0.0, -0.104))       # Exact Ransom-Rest cradle hinge in glock_root local space
_BARREL_PIVOT_LOC = Vector((-0.020, 0.0, 0.048))  # p20_gun_and_vfx._BARREL_PIVOT_LOCAL
_BARREL_CROWN_IN = Vector((0.1017, 0.0, 0.0))     # p20_gun_and_vfx._BARREL_CROWN_IN_BARREL
_CROWN_REST_LOC = _BARREL_PIVOT_LOC + _BARREL_CROWN_IN


def _prune_range(id_obj: Any, f_lo: int, f_hi: int, paths: tuple[str, ...] | None = None) -> None:
    if (ad := getattr(id_obj, "animation_data", None)) is None or ad.action is None:
        return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if paths and not any(fc.data_path.startswith(p) for p in paths):
            continue
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            if float(f_lo) - 0.1 <= float(fc.keyframe_points[i].co.x) <= float(f_hi) + 0.1:
                fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update()


def _set_interp_range(id_obj: Any, f_lo: int, f_hi: int, interp: str, handle: str | None = None) -> None:
    if (ad := getattr(id_obj, "animation_data", None)) is None or ad.action is None:
        return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in fc.keyframe_points:
            if float(f_lo) - 0.1 <= float(kp.co.x) <= float(f_hi) + 0.1:
                kp.interpolation = interp
                if handle and interp == "BEZIER":
                    kp.handle_left_type = kp.handle_right_type = handle
        fc.update()


def _solve_pitched_glock_ray(C: Any, p_fh: Vector) -> dict[str, Any]:
    """Fixed-point solve of exact cradle-hinge pitch & yaw so pitched barrel bore aims straight through `p_fh`."""
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler(
        (0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ"
    ).to_matrix().to_4x4()
    theta, yaw_z = 0.0, 0.0
    m_pitch = Matrix.Identity(4)
    p_muz = m_gl @ _CROWN_REST_LOC
    for _ in range(8):
        m_pitch = (
            Matrix.Translation(_HINGE_LOC)
            @ Euler((0.0, -theta, yaw_z), "XYZ").to_matrix().to_4x4()
            @ Matrix.Translation(-_HINGE_LOC)
        )
        p_muz = m_gl @ (m_pitch @ _CROWN_REST_LOC)
        d_dir = (p_fh - p_muz).normalized()
        theta = math.atan2(float(d_dir.z), math.hypot(float(d_dir.x), float(d_dir.y)))
        yaw_z = -math.atan2(float(d_dir.x), float(d_dir.y))
    d_vec = p_fh - p_muz
    return {
        "m_gl": m_gl, "m_pitch": m_pitch, "theta_rad": theta, "yaw_rad": yaw_z,
        "p_muzzle": p_muz, "p_fh": p_fh.copy(), "d_vec": d_vec, "d_dir": d_vec.normalized(),
    }


def _rekey_glock_and_muzzle(C: Any, gun_info: dict[str, Any], ray: dict[str, Any], f_end: int) -> None:
    """Pitch Glock around Ransom-Rest cradle hinge for `f1..166`, CONSTANT reset to horizontal at `f167..tf`."""
    tf, f_s1, f_s2 = int(C.TOTAL_FRAMES), int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])
    gun_root = (gun_info.get("gun_root") if isinstance(gun_info, dict) else None) or bpy.data.objects.get("Hero_V27_GunRoot")
    muz = (gun_info.get("muzzle_root") if isinstance(gun_info, dict) else None) or bpy.data.objects.get("VFX_P20_MuzzleRoot")
    m_gl, m_pitch = ray["m_gl"], ray["m_pitch"]

    def _rec(fr: float) -> tuple[Matrix, float]:
        sl = float(C.gun_slide_recoil(fr))
        w = min(1.0, abs(sl) / 0.036)
        pd, kx = 2.8 * w, -0.0045 * w
        td = 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
        m_r = Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4()
        return m_r, td

    if gun_root is not None:
        _prune_range(gun_root, 1, f_end + 1, ("location", "rotation_euler"))
        gun_root.rotation_mode = "XYZ"
        for fr in list(range(1, min(f_end, f_s1 + 30) + 1)) + [f_end]:
            m_r, _ = _rec(float(fr))
            m_tot = m_pitch @ m_r
            gun_root.location, gun_root.rotation_euler = m_tot.to_translation(), m_tot.to_euler("XYZ")
            gun_root.keyframe_insert("location", frame=fr); gun_root.keyframe_insert("rotation_euler", frame=fr)
        for fr in (f_end + 1, max(f_end + 2, f_s2 - 3)):
            gun_root.location, gun_root.rotation_euler = Vector((0.0, 0.0, 0.0)), Euler((0.0, 0.0, 0.0), "XYZ")
            gun_root.keyframe_insert("location", frame=fr); gun_root.keyframe_insert("rotation_euler", frame=fr)
        _set_interp_range(gun_root, 1, f_end, "BEZIER", "AUTO_CLAMPED")
        SA.set_fcurve_interp(gun_root, "CONSTANT", frames=(f_end,))

    if muz is not None:
        _prune_range(muz, 1, f_end + 1, ("location", "rotation_euler", "rotation_quaternion"))
        muz.rotation_mode = "QUATERNION"
        q_id = Quaternion((1.0, 0.0, 0.0, 0.0))
        for fr in list(range(1, min(f_end, f_s1 + 26) + 1)) + [f_end]:
            m_r, td = _rec(float(fr))
            m_b = m_gl @ m_pitch @ m_r @ Matrix.Translation(_BARREL_PIVOT_LOC) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4()
            muz.location = m_b @ _BARREL_CROWN_IN
            muz.rotation_quaternion = Vector((0.0, 1.0, 0.0)).rotation_difference((m_b.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized())
            muz.keyframe_insert("location", frame=fr); muz.keyframe_insert("rotation_quaternion", frame=fr)
        crown_rest = Vector(gun_info["crown_pos_fn"](1.0)) if (isinstance(gun_info, dict) and callable(gun_info.get("crown_pos_fn"))) else (m_gl @ _CROWN_REST_LOC)
        for fr in (f_end + 1, max(f_end + 2, f_s2 - 3)):
            muz.location, muz.rotation_quaternion = crown_rest, q_id
            muz.keyframe_insert("location", frame=fr); muz.keyframe_insert("rotation_quaternion", frame=fr)
        for fr in (f_s2, tf):
            muz.rotation_quaternion = q_id; muz.keyframe_insert("rotation_quaternion", frame=fr)
        _set_interp_range(muz, 1, f_end, "BEZIER", "AUTO_CLAMPED")
        SA.set_fcurve_interp(muz, "CONSTANT", frames=(f_end,))


def _build_act1_y_fn(p_muz: Vector, p_fh: Vector, f_hit: int, f_end: int):
    y_m, y_fh = float(p_muz.y), float(p_fh.y)
    segs = (
        (2.0, 8.0, y_m, y_m + 0.180),
        (8.0, 22.0, y_m + 0.180, -0.8352),
        (22.0, 74.0, -0.8352, 0.550),
        (74.0, float(f_hit), 0.550, y_fh),
        (float(f_hit), float(f_hit + 3), y_fh, y_fh + 0.048),
        (float(f_hit + 3), float(f_hit + 6), y_fh + 0.048, y_fh + 0.125),
        (float(f_hit + 6), float(f_hit + 10), y_fh + 0.125, y_fh + 0.228),
        (float(f_hit + 10), float(f_hit + 20), y_fh + 0.228, y_fh + 0.480),
        (float(f_hit + 20), float(f_end), y_fh + 0.480, y_fh + 0.800),
    )
    def _y_at(ff: float) -> float:
        if ff < 2.0:
            return y_m - 0.025
        for f0, f1, y0, y1 in segs:
            if f0 <= ff <= f1:
                return SA.lerp(y0, y1, (ff - f0) / max(1e-6, f1 - f0))
        return y_fh + 0.800
    return _y_at


def _rekey_bullet_and_tracker(C: Any, gun_info: dict[str, Any], ray: dict[str, Any], pos_fn: Any, f_end: int) -> None:
    """Re-key `Hero_P20_Bullet` & `VFX_P20_BulletTrackRoot` densely (`f1..166`) on the exact straight ray."""
    tf = int(C.TOTAL_FRAMES)
    bul = (gun_info.get("bullet") if isinstance(gun_info, dict) else None) or bpy.data.objects.get("Hero_P20_Bullet")
    trk = (gun_info.get("bullet_tracker") if isinstance(gun_info, dict) else None) or bpy.data.objects.get("VFX_P20_BulletTrackRoot")
    q_aim = Vector((0.0, 1.0, 0.0)).rotation_difference(ray["d_dir"])
    q_id = Quaternion((1.0, 0.0, 0.0, 0.0))

    if bul is not None:
        _prune_range(bul, 1, f_end, ("location", "rotation_quaternion", "scale"))
        bul.rotation_mode = "QUATERNION"
    if trk is not None:
        _prune_range(trk, 1, f_end, ("location", "rotation_quaternion", "rotation_euler"))
        trk.rotation_mode = "QUATERNION"

    spin, prev_p, prev_q = 0.0, pos_fn(1.0), None
    for fr in range(1, f_end + 1):
        p = pos_fn(float(fr))
        if fr >= 2:
            spin += (p - prev_p).length * (math.tau / 0.14)
        prev_p = p
        q_b = (q_aim @ Matrix.Rotation(spin, 3, "Y").to_quaternion()).normalized()
        if prev_q is not None and q_b.dot(prev_q) < 0.0:
            q_b = -q_b
        prev_q = q_b.copy()
        sc_b = SA.lerp(1.0, 1.38, SA.smoothstep(8.0, 16.0, float(fr))) if fr <= 74 else 1.55
        if bul is not None:
            bul.location, bul.rotation_quaternion, bul.scale = p, q_b, Vector((sc_b, sc_b, sc_b))
            bul.keyframe_insert("location", frame=fr); bul.keyframe_insert("rotation_quaternion", frame=fr); bul.keyframe_insert("scale", frame=fr)
        if trk is not None:
            trk.location, trk.rotation_quaternion = p, q_aim
            trk.keyframe_insert("location", frame=fr); trk.keyframe_insert("rotation_quaternion", frame=fr)

    if trk is not None:
        for fr in (f_end + 1, tf):
            trk.rotation_quaternion = q_id; trk.keyframe_insert("rotation_quaternion", frame=fr)
        _set_interp_range(trk, 1, f_end, "LINEAR")
        SA.set_fcurve_interp(trk, "CONSTANT", frames=(1, f_end))
    if bul is not None:
        _set_interp_range(bul, 1, f_end, "LINEAR")
        SA.set_fcurve_interp(bul, "CONSTANT", frames=(1, f_end))
        SA.set_fcurve_interp(bul, "CONSTANT", frames=(74,), data_paths=("scale",))


def _rekey_shot1_bullet_cam(scene: Any, cam: Any, ray: dict[str, Any], pos_fn: Any) -> None:
    """Re-key Shot 1 Camera (`f1..74`) along the exact inclined straight ray (`NDC X ~ -0.22`, card dead-center)."""
    if cam is None or cam.data is None:
        return
    _prune_range(cam, 1, 74); _prune_range(cam.data, 1, 74)
    cam.rotation_mode = "QUATERNION"
    f_vec = ray["d_dir"]
    r_vec = f_vec.cross(Vector((0.0, 0.0, 1.0))).normalized()
    u_vec = r_vec.cross(f_vec).normalized()
    side_off, back_off, up_off, lead_off, lens_bc, fstop_bc = 0.042, 0.152, 0.010, 0.140, 31.0, 22.0
    ang_b = math.atan2(side_off, back_off)
    theta = max(0.02, ang_b - math.atan(0.22 * 10.125 / lens_bc))
    tgt_side = side_off - (back_off + lead_off) * math.tan(theta)
    gun_loc0, gun_tgt0, gun_lens, gun_fstop = Vector((1.16, -1.46, 1.155)), Vector((0.0, -1.162, 1.128)), 58.0, 11.0
    prev_q = None
    for fr in range(1, 75):
        ff = float(fr)
        k1 = math.exp(-max(0.0, ff - 2.0) * 0.48) * math.sin(max(0.0, ff - 2.0) * 2.4) if 2.0 <= ff <= 14.0 else 0.0
        u_g = SA.clamp((ff - 1.0) / 11.0, 0.0, 1.0)
        g_loc = Vector((gun_loc0.x - 0.012 * u_g, gun_loc0.y + 0.010 * u_g, gun_loc0.z + 0.004 * u_g + 0.005 * k1))
        g_tgt = Vector((gun_tgt0.x, gun_tgt0.y + 0.004 * u_g, gun_tgt0.z + 0.003 * k1))
        g_foc = (g_loc - g_tgt).length
        if fr <= 12:
            loc, tgt, lens_mm, fstop, foc, roll = g_loc, g_tgt, gun_lens, gun_fstop, g_foc, -1.8 * k1
        else:
            bp = pos_fn(ff)
            bc_loc = bp + r_vec * side_off - f_vec * back_off + u_vec * up_off
            bc_tgt = bp + r_vec * tgt_side + f_vec * lead_off + u_vec * up_off
            w, w_t = SA.smoothstep(12.0, 22.0, ff), SA.smoothstep(12.0, 21.0, ff)
            arc = 0.070 * math.sin(math.pi * w)
            loc = g_loc.lerp(bc_loc, w) + r_vec * arc + u_vec * (0.010 * math.sin(math.pi * w))
            tgt = g_tgt.lerp(bc_tgt, w_t)
            lens_mm, fstop = SA.lerp(gun_lens, lens_bc, w), SA.lerp(gun_fstop, fstop_bc, w)
            foc = SA.lerp(g_foc, (bc_loc - bp).length, SA.smoothstep(13.0, 22.0, ff))
            roll = -3.2 * math.sin(math.pi * w) - 1.2 * k1
        fwd = (tgt - loc).normalized()
        q = fwd.to_track_quat("-Z", "Y")
        if abs(roll) > 1e-4:
            q = Matrix.Rotation(math.radians(roll), 3, fwd).to_quaternion() @ q
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q = q.copy()
        cam.location, cam.rotation_quaternion = loc, q
        cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr)
        cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = lens_mm, fstop, max(0.03, foc)
        cam.data.keyframe_insert("lens", frame=fr); cam.data.keyframe_insert("dof.aperture_fstop", frame=fr); cam.data.keyframe_insert("dof.focus_distance", frame=fr)
    _set_interp_range(cam, 1, 73, "BEZIER", "AUTO_CLAMPED")
    _set_interp_range(cam.data, 1, 73, "BEZIER", "AUTO_CLAMPED")
    _cut_paths = {
        cam: ("location", "rotation_quaternion", "rotation_euler"),
        cam.data: ("lens", "dof.focus_distance", "dof.aperture_fstop"),
    }
    for blk, paths in _cut_paths.items():
        if (ad := getattr(blk, "animation_data", None)) is None or ad.action is None:
            continue
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if fc.data_path not in paths:
                continue
            for req_f in (74, 75):
                if not any(abs(float(kp.co.x) - float(req_f)) < 0.01 for kp in fc.keyframe_points):
                    fc.keyframe_points.insert(float(req_f), float(fc.evaluate(float(req_f))), options={"FAST"})
            for kp in fc.keyframe_points:
                if abs(float(kp.co.x) - 74.0) < 0.01:
                    kp.interpolation = "CONSTANT"
            fc.update()
    if scene is not None and hasattr(scene, "render") and hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"


def _build_act1_head_marks_and_puffs(
    col: Any, C: Any, ray: dict[str, Any], hc_root: Any, q_r0: Quaternion, f_hit: int, f_end: int,
) -> int:
    """Build ray-aligned entry/exit marks, shock rings & organic exit puffs (ZERO rigid vapor cone pipe!)."""
    tf, p_fh, d_dir = int(C.TOTAL_FRAMES), ray["p_fh"], ray["d_dir"]
    q_ray = Vector((0.0, 0.0, 1.0)).rotation_difference(d_dir)
    m_ring = V6H._make_shock_mat("Mat_V6_Act1HeadShock", (1.0, 0.94, 0.84), 0.25, 1.5)
    m_puff = V6H._make_shock_mat("Mat_V6_Act1HeadExitPuff", (0.96, 0.93, 0.88), 0.11, 0.28)
    m_hole = bpy.data.materials.get("Mat_V6_CleanSilhouetteHole") or bpy.data.materials.new("Mat_V6_CleanSilhouetteHole")
    m_hole.use_nodes = True
    bh = next(n for n in m_hole.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bh.inputs["Base Color"].default_value, bh.inputs["Roughness"].default_value = (0.012, 0.010, 0.010, 1.0), 0.92

    def _mk_cone(nm: str, mat: Any, loc: Vector, q: Quaternion, r1: float, r2: float, dp: float, segs: int, cap: bool, shd: bool, par: Any = None) -> Any:
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dp)
        me = bpy.data.meshes.new(f"Mesh_{nm}"); me.materials.append(mat); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); ob.parent = par
        ob.location, ob.rotation_mode, ob.rotation_quaternion, ob.visible_shadow = loc, "QUATERNION", q, shd
        col.objects.link(ob); return ob

    q_inv = q_r0.inverted()
    for tag, ds, fr_s in (("Entry", 0.038, f_hit + 3), ("Exit", 0.212, f_hit + 8)):
        mk = _mk_cone(f"V6_Act1_Head{tag}Mark", m_hole, q_inv @ (d_dir * ds), q_inv @ q_ray, 0.009, 0.009, 0.010, 24, True, True, par=hc_root)
        SA.keyframe_visibility(mk, [(fr_s, f_end)], total_frames=tf)
        for ri in range(2):
            off = 0.020 * (ri + 1) if ds > 0.1 else -0.012
            ob_r = _mk_cone(f"V6_Act1_HeadShock_{tag}_{ri}", m_ring, p_fh + d_dir * (ds + off), q_ray, 0.020, 0.026, 0.006, 36, False, False)
            for fr_r, sc in ((fr_s + ri * 2, 0.45), (fr_s + ri * 2 + 8, 2.3), (min(f_end, fr_s + ri * 2 + 22), 4.0)):
                ob_r.scale = (sc, sc, 1.0); ob_r.keyframe_insert("scale", frame=fr_r)
            SA.keyframe_visibility(ob_r, [(fr_s + ri * 2, min(f_end, fr_s + 26))], total_frames=tf)

    rng = random.Random(20601)
    for pi in range(5):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=rng.uniform(0.012, 0.020))
        for v in bm_p.verts:
            v.co.x *= rng.uniform(0.84, 1.20); v.co.y *= rng.uniform(0.84, 1.22); v.co.z *= rng.uniform(0.78, 1.14)
        for f in bm_p.faces:
            f.smooth = True
        me_p = bpy.data.meshes.new(f"Mesh_V6_Act1_ExitPuff_{pi:02d}"); me_p.materials.append(m_puff); bm_p.to_mesh(me_p); bm_p.free()
        ob_p = bpy.data.objects.new(f"V6_Act1_ExitPuff_{pi:02d}", me_p); ob_p.visible_shadow = False; col.objects.link(ob_p)
        base_d, f_on = 0.228 + 0.048 * pi, f_hit + 7 + (pi % 2)
        f_off = min(f_end, f_on + 24)
        for fr_p, dt_p, sc_p in ((f_on, 0.0, 0.48), (min(f_end, f_on + 9), 0.045, 1.45), (f_off, 0.11, 2.30)):
            ob_p.location = p_fh + d_dir * (base_d + dt_p * 1.15) + Vector((0.0, 0.0, dt_p * 0.55))
            ob_p.scale = (sc_p, sc_p, sc_p * 0.85)
            ob_p.keyframe_insert("location", frame=fr_p); ob_p.keyframe_insert("scale", frame=fr_p)
        SA.set_fcurve_interp(ob_p, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob_p, [(f_on, f_off)], total_frames=tf)

    ld = bpy.data.lights.new("L_V6_Act1_HeadFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size = (1.0, 0.68, 0.28), 0.08
    lo = bpy.data.objects.new("L_V6_Act1_HeadFlash", ld); lo.location = p_fh + Vector((0.28, -0.18, 0.08)); col.objects.link(lo)
    for fr_l, en in ((1, 0.0), (f_hit - 1, 0.0), (f_hit, 95.0), (f_hit + 3, 35.0), (f_hit + 6, 0.0), (tf, 0.0)):
        ld.energy = en; ld.keyframe_insert("energy", frame=fr_l)
    SA.set_fcurve_interp(ld, "CONSTANT")
    return 5


def align_act1_ballistics_and_vfx(
    scene: Any, col: Any, C: Any, gun_info: dict[str, Any], cam: Any, hc_root: Any, fh_pos0: Vector, q_r0: Quaternion,
) -> dict[str, Any]:
    """Master Act 1 (`f1..166`) collinear alignment: Glock pitch, bullet+tracker, Shot 1 Bullet-Cam & exit puffs."""
    f_hit, f_end = int(C.EV["deck1_hit"]), int(C.BEATS["1B_POCKET_DECK_SHRED"][1])
    ray = _solve_pitched_glock_ray(C, fh_pos0)
    p_muz, d_vec = ray["p_muzzle"], ray["d_vec"]
    dy_tot = float(d_vec.y)
    y_fn = _build_act1_y_fn(p_muz, fh_pos0, f_hit, f_end)

    def _pos_at(ff: float) -> Vector:
        if ff < 2.0:
            return p_muz - 0.025 * ray["d_dir"]
        return p_muz + ((y_fn(ff) - float(p_muz.y)) / dy_tot) * d_vec

    _rekey_glock_and_muzzle(C, gun_info, ray, f_end)
    _rekey_bullet_and_tracker(C, gun_info, ray, _pos_at, f_end)
    _rekey_shot1_bullet_cam(scene, cam, ray, _pos_at)
    n_puffs = _build_act1_head_marks_and_puffs(col, C, ray, hc_root, q_r0, f_hit, f_end)
    return {
        "pitch_deg": round(math.degrees(ray["theta_rad"]), 3),
        "muzzle_xyz": tuple(round(v, 4) for v in p_muz),
        "forehead_xyz": tuple(round(v, 4) for v in fh_pos0),
        "exit_puffs": n_puffs,
        "mb_pos": getattr(getattr(scene, "render", None), "motion_blur_position", ""),
    }
