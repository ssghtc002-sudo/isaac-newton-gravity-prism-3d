"""p14_v4_choreo.py — S3-14 V4.2 Beat 1A Hold, Beat 6A/6B Comedic Progression & Shirt-Polygon Flush Harness Conform (<= 220L)."""
from __future__ import annotations

import math, sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p14_hero_acting as HACT, studio_animation as SA, studio_v4_character as V4CHAR  # noqa: E402


@contextmanager
def mute_heavy_modifiers() -> Any:
    """Temporarily mute non-RigidBody viewport modifiers during frame-stepping / Bullet bake."""
    saved = [(m, m.show_viewport) for o in bpy.data.objects if o.rigid_body is None for m in getattr(o, "modifiers", ()) if m.show_viewport]
    for m, _ in saved: m.show_viewport = False
    try: yield
    finally:
        for m, sv in saved: m.show_viewport = sv


def prune_fcurves(id_obj: Any, min_frame: int, max_frame: int | None = None, path_tokens: tuple[str, ...] = ()) -> None:
    """Remove keyframes in `[min_frame, max_frame]` (optionally filtered by data_path substrings)."""
    ad = getattr(id_obj, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if path_tokens and not any(t in fc.data_path for t in path_tokens): continue
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            x = fc.keyframe_points[i].co.x
            if x >= float(min_frame) - 0.1 and (max_frame is None or x <= float(max_frame) + 0.1):
                fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update()


def _eval_shirt_mesh(scene: Any, shirt: Any, fr: int) -> tuple[list[Vector], list[tuple[int, ...]]]:
    scene.frame_set(int(fr)); bpy.context.view_layer.update()
    ev = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); me.transform(ev.matrix_world)
    vs, ps = [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]; ev.to_mesh_clear()
    return vs, ps


def _shirt_torso_arm_indices(shirt: Any) -> tuple[list[int], list[int]]:
    """Split base shirt vertices into pure torso (zero sleeves/shoulders) vs detached arm limbs."""
    vg = [g.name.lower() for g in shirt.vertex_groups]
    arm_all = ("upperarm", "lowerarm", "wrist", "hand", "finger", "thumb", "elbow", "shoulder", "clavicle")
    arm_limb = ("upperarm02", "lowerarm", "wrist", "hand", "elbow")
    tor_toks = ("spine", "pelvis", "chest", "neck", "breast", "rib", "waist")
    t_vi, a_vi = [], []
    for v in shirt.data.vertices:
        tw = sum(g.weight for g in v.groups if g.group < len(vg) and any(t in vg[g.group] for t in tor_toks))
        aw = sum(g.weight for g in v.groups if g.group < len(vg) and any(t in vg[g.group] for t in arm_all))
        lw = sum(g.weight for g in v.groups if g.group < len(vg) and any(t in vg[g.group] for t in arm_limb))
        if tw > 0.25 and aw < 0.15: t_vi.append(v.index)
        if lw > 0.25: a_vi.append(v.index)
    return t_vi, a_vi


def _eval_shirt_base_world(scene: Any, shirt: Any, fr: int) -> list[Vector]:
    """Evaluate posed Armature+CorrectiveSmooth shirt verts with 1:1 base-index correspondence (mutes Solidify/Subsurf)."""
    sv = [(m, m.show_viewport) for m in shirt.modifiers if m.type in ("SOLIDIFY", "SUBSURF") and m.show_viewport]
    for m, _ in sv: m.show_viewport = False
    try:
        scene.frame_set(int(fr)); bpy.context.view_layer.update()
        ev = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); mw = ev.matrix_world
        vs = [mw @ v.co for v in me.vertices]; ev.to_mesh_clear(); return vs
    finally:
        for m, st in sv: m.show_viewport = st


def _convex_hull_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    ps = sorted({(round(p[0], 5), round(p[1], 5)) for p in pts})
    if len(ps) <= 2: return ps
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo: list[tuple[float, float]] = []
    for p in ps:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 1e-10: lo.pop()
        lo.append(p)
    hi: list[tuple[float, float]] = []
    for p in reversed(ps):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 1e-10: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _taut_torso_arc(t_loc: list[Vector], a_loc: list[Vector], dz: float, half_w: float, anchor_x: float, yb_loc: float, n_int: int, pad: float = 0.0042, z_tol: float = 0.016) -> list[tuple[float, float, float, float]]:
    """Compute strictly convex CCW taut duct-tape stations [(x, y, nx, ny), ...] around pure torso (0 arm clip, 0 wings!)."""
    tb = [v for v in t_loc if abs(v.z - dz) <= half_w + z_tol and v.y >= yb_loc - 0.015]
    if len(tb) < 16: tb = [v for v in t_loc if abs(v.z - dz) <= half_w + max(z_tol, 0.038) and v.y >= yb_loc - 0.030]
    if not tb: return []
    xs, ys = [v.x for v in tb], [v.y for v in tb]
    xc, yc, min_tx, max_tx, max_ty = sum(xs) / len(xs), 0.5 * (min(ys) + max(ys)), min(xs), max(xs), max(ys)
    ab = [v for v in a_loc if abs(v.z - dz) <= half_w + 0.026 and (yb_loc - 0.03) <= v.y <= (max_ty + 0.04)]
    arm_l = min((v.x for v in ab if v.x > xc + 0.145), default=0.35)
    arm_r = max((v.x for v in ab if v.x < xc - 0.145), default=-0.35)
    x_hi, x_lo = max(max_tx + min(0.0022, pad), min(max_tx + pad, arm_l - 0.0065)), min(min_tx - min(0.0022, pad), max(min_tx - pad, arm_r + 0.0065))
    exp: list[tuple[float, float]] = []
    for v in tb:
        dx, dy = v.x - xc, v.y - yc; r = math.hypot(dx, dy)
        if r < 1e-4: continue
        s = (r + pad) / r
        exp.append((max(x_lo, min(x_hi, xc + dx * s)), max(yb_loc + 0.004, yc + dy * s)))
    p_l, p_r = (-anchor_x, yb_loc + 0.001), (anchor_x, yb_loc + 0.001)
    hull = _convex_hull_ccw([p_l, p_r, *exp])
    nh = len(hull)
    if nh < 3: return []
    i_r = min(range(nh), key=lambda i: (hull[i][0] - p_r[0]) ** 2 + (hull[i][1] - p_r[1]) ** 2)
    i_l = min(range(nh), key=lambda i: (hull[i][0] - p_l[0]) ** 2 + (hull[i][1] - p_l[1]) ** 2)
    arc: list[tuple[float, float]] = []
    k = i_r
    for _ in range(nh + 1):
        arc.append(hull[k])
        if k == i_l: break
        k = (k + 1) % nh
    cum = [0.0]
    for i in range(1, len(arc)): cum.append(cum[-1] + math.hypot(arc[i][0] - arc[i - 1][0], arc[i][1] - arc[i - 1][1]))
    tot = max(1e-6, cum[-1])
    pts_int: list[tuple[float, float]] = []
    for idx in range(n_int):
        target = tot * float(idx + 1) / float(n_int + 1)
        si = next((j for j in range(len(cum) - 1) if cum[j + 1] >= target), len(cum) - 2)
        seg = max(1e-6, cum[si + 1] - cum[si]); f = (target - cum[si]) / seg
        pts_int.append((arc[si][0] + (arc[si + 1][0] - arc[si][0]) * f, arc[si][1] + (arc[si + 1][1] - arc[si][1]) * f))
    full = [p_r, *pts_int, p_l]
    out: list[tuple[float, float, float, float]] = []
    for i in range(1, len(full) - 1):
        da, db = full[i + 1][0] - full[i - 1][0], full[i + 1][1] - full[i - 1][1]; ln = max(1e-6, math.hypot(da, db))
        out.append((full[i][0], full[i][1], db / ln, -da / ln))
    return out


def conform_two_books_tape_v5(scene: Any, shirt: Any, two_root: Any, two_tape: Any) -> dict[str, int]:
    """Conform Beat 1B chest duct-tape bands tautly around pure torso across all recoil keyframes (0 air gap, 0 arm clip)."""
    if not (scene and shirt and two_root and two_tape and two_tape.data.shape_keys): return {"conformed": 0}
    from bpy_extras.object_utils import world_to_camera_view as _w2c  # type: ignore[import-not-found]
    shirt.hide_viewport = two_tape.hide_viewport = False
    t_vi, a_vi = _shirt_torso_arm_indices(shirt)
    sks, mverts = two_tape.data.shape_keys, two_tape.data.vertices
    [two_tape.shape_key_remove(kb) for kb in list(sks.key_blocks) if kb.name != "Basis"]
    sks.animation_data_clear()
    n_v, basis_d = len(mverts), sks.key_blocks["Basis"].data
    band_sz, g_sz = max(1, n_v // 2), max(1, (n_v // 2) // 4)
    yb_loc, anchor_x, hw, thk, slot_lut, moved = 1.202 - 1.330, 0.1112, 0.015, 0.0012, ((2, 3), (0, 1), (1, 3), (2, 0)), 0

    def _write(fr: int, sk_d: Any, is_b: bool) -> None:
        nonlocal moved
        vs_w = _eval_shirt_base_world(scene, shirt, fr); inv_r = two_root.matrix_world.inverted()
        t_loc, a_loc, dzs = [inv_r @ vs_w[i] for i in t_vi], [inv_r @ vs_w[i] for i in a_vi], (-0.100, -0.046)
        if 156 <= fr <= 220:
            vs_r, _ = _eval_shirt_mesh(scene, shirt, fr); inv_r, mw_r = two_root.matrix_world.inverted(), two_root.matrix_world
            r_all = [inv_r @ v for v in vs_r]
            tx0, tx1 = min(v.x for v in t_loc if -0.16 <= v.z <= 0.02), max(v.x for v in t_loc if -0.16 <= v.z <= 0.02)
            r_tor = [v for v in r_all if (tx0 - 0.008) <= v.x <= (tx1 + 0.008) and -0.16 <= v.z <= 0.02] or t_loc
            arcs_lo = {bi: _taut_torso_arc(r_tor, a_loc, dz - hw, 0.002, anchor_x, yb_loc, 19, pad=0.0032, z_tol=0.012) for bi, dz in enumerate(dzs)}
            arcs_hi = {bi: _taut_torso_arc(r_tor, a_loc, dz + hw, 0.002, anchor_x, yb_loc, 19, pad=0.0032, z_tol=0.012) for bi, dz in enumerate(dzs)}
            if (cam := getattr(scene, "camera", None)) is not None:
                cl = inv_r @ cam.matrix_world.translation; vc = Vector((cl.x, cl.y)).normalized(); din = (Vector((vc.y, -vc.x)) - 0.25 * vc).normalized()
                for arcs_d, z_off in ((arcs_lo, -hw), (arcs_hi, hw)):
                    for bi, dz in enumerate(dzs):
                        ze, arc = dz + z_off, arcs_d[bi]
                        if not arc: continue
                        tb_z = [v for v in t_loc if abs(v.z - ze) <= 0.012 and v.x > 0.0]
                        sl_z = [v for v in r_tor if abs(v.z - ze) <= 0.008 and 0.0 < v.x <= max((v.x for v in tb_z), default=tx1) + 0.003] or tb_z
                        u_lim = min(max((_w2c(scene, cam, mw_r @ v).x for v in sl_z), default=0.9), max((_w2c(scene, cam, mw_r @ v).x for v in tb_z), default=0.9)) - 0.0095
                        for si, (px, py, oa, ob) in enumerate(arc):
                            if px <= 0.02: continue
                            for _ in range(4):
                                if (du := _w2c(scene, cam, mw_r @ Vector((px + oa * thk, py + ob * thk, ze))).x - u_lim) <= 0.0: break
                                stp = min(0.035, max(0.002, du * 1.45)); px, py = px + din.x * stp, max(yb_loc + 0.003, py + din.y * stp)
                            arc[si] = (px, py, oa, ob)
        else:
            arcs_lo = arcs_hi = {bi: _taut_torso_arc(t_loc, a_loc, dz, hw, anchor_x, yb_loc, 19, pad=0.0042) for bi, dz in enumerate(dzs)}
        for vi in range(n_v):
            bi, loc_i = (0 if vi < band_sz else 1), vi % band_sz; grp, st = loc_i // g_sz, (loc_i % g_sz) // 2
            if not (6 <= st <= 24) or not arcs_lo[bi] or not arcs_hi[bi]: continue
            px0, py0, oa0, ob0 = arcs_lo[bi][st - 6]; px1, py1, oa1, ob1 = arcs_hi[bi][st - 6]; dz = dzs[bi]
            nco = (Vector((px0, py0, dz - hw)), Vector((px1, py1, dz + hw)), Vector((px0 + oa0 * thk, py0 + ob0 * thk, dz - hw)), Vector((px1 + oa1 * thk, py1 + ob1 * thk, dz + hw)))[slot_lut[grp][loc_i % 2]]
            sk_d[vi].co = nco; moved += 1
            if is_b: mverts[vi].co = nco

    _write(90, basis_d, True)
    pose_frs, tf, kbs = (166, 170, 172, 182, 190), int(scene.frame_end), []
    for fr in pose_frs:
        kb = two_tape.shape_key_add(name=f"V5_TwoTape_{fr}", from_mix=False); _write(fr, kb.data, False); kbs.append((fr, kb))
    for fr_k, kb in kbs:
        for kf in sorted({1, 90, 155, *pose_frs, 193, tf}):
            kb.value = 1.0 if (kf == fr_k or (fr_k == pose_frs[-1] and 190 <= kf <= 192)) else 0.0; kb.keyframe_insert("value", frame=int(kf))
    SA.set_fcurve_interp(sks, "LINEAR"); two_tape.data.update()
    return {"conformed": moved, "keys": len(pose_frs)}


def conform_harness_multiframe(scene: Any, C: Any, rig: Any, shirt: Any, harness: Any, mroot: Any) -> dict[str, int]:
    """Conform Beat 6A/6B torso-wrap duct-tape bands tautly around pure torso (0 arm/bicep/wrist clip, 0 folded wings!)."""
    import p14_v3_qa_details as V3QA
    bands = V3QA._TORSO_BANDS.get(harness.name) if harness is not None else None
    if not (scene and rig and shirt and harness and mroot and bands and harness.data.shape_keys): return {"tracked": 0}
    rig.hide_viewport = shirt.hide_viewport = harness.hide_viewport = False
    t_vi, a_vi = _shirt_torso_arm_indices(shirt)
    sks = harness.data.shape_keys
    for kb in list(sks.key_blocks):
        if kb.name != "Basis": harness.shape_key_remove(kb)
    sks.animation_data_clear()
    basis_d, mverts = sks.key_blocks["Basis"].data, harness.data.vertices
    yb_loc = float(C.Y_STACK_BACK) - 0.5 * (float(C.Y_STACK_FRONT) + float(C.Y_STACK_BACK))

    def _write_frame(fr: int, sk_d: Any, is_basis: bool) -> None:
        vs_w = _eval_shirt_base_world(scene, shirt, fr); inv_m = mroot.matrix_world.inverted()
        t_loc, a_loc = [inv_m @ vs_w[i] for i in t_vi], [inv_m @ vs_w[i] for i in a_vi]
        for dz_t, w_t, thk_t, stations in bands:
            hw, n_int = 0.5 * w_t, len(stations) - 3
            arc = _taut_torso_arc(t_loc, a_loc, dz_t, hw, 0.104, yb_loc, n_int, pad=0.0042)
            if len(arc) != n_int: continue
            for idx_s in range(3, len(stations)):
                px, py, oa, ob = arc[idx_s - 3]
                c_il, c_ih = Vector((px, py, dz_t - hw)), Vector((px, py, dz_t + hw))
                c_ol, c_oh = Vector((px + oa * thk_t, py + ob * thk_t, dz_t - hw)), Vector((px + oa * thk_t, py + ob * thk_t, dz_t + hw))
                for grp, co in zip(stations[idx_s], (c_il, c_ih, c_ol, c_oh)):
                    for vi in grp:
                        sk_d[vi].co = co
                        if is_basis: mverts[vi].co = co

    _write_frame(1204, basis_d, True)
    pose_frs, tf, kbs = (1272, 1290, 1320, 1350, 1380, 1410, 1440), int(C.TOTAL_FRAMES), []
    for fr in pose_frs:
        kb = harness.shape_key_add(name=f"V5_Conform_{fr}", from_mix=False); _write_frame(fr, kb.data, False); kbs.append((fr, kb))
    knots = (1204, *pose_frs)
    for idx, (fr_k, kb) in enumerate(kbs):
        for kf in sorted({1, *knots, tf}):
            kb.value = 1.0 if (kf == fr_k or (idx == len(kbs) - 1 and kf >= fr_k)) else 0.0
            kb.keyframe_insert("value", frame=int(kf))
    SA.set_fcurve_interp(sks, "LINEAR"); harness.data.update()
    return {"tracked": len(pose_frs), "torso_bands": len(bands)}


def choreograph_v4_climax_and_hold(scene: Any, C: Any, hero_info: dict[str, Any], books_info: dict[str, Any]) -> dict[str, Any]:
    """Beat 1A hold + Beat 4A hero hide + Beat 6A/6B firm 38-lb book-side grip (0 hover, 0 corner clip) + flush torso tape."""
    rig, body, mroot = hero_info["rig"], hero_info["body"], books_info["stack_motion_root"]
    shirt, harness = (hero_info.get("parts") or {}).get("shirt"), books_info.get("stack_harness")
    base_pos, tf, f_6a0, f_6b0 = tuple(hero_info["pose_info"]["base_pos"]), int(C.TOTAL_FRAMES), int(C.BEATS["6A_PROUD_REVEAL"][0]), int(C.BEATS["6B_HEAVY_WALK_PAYOFF"][0])
    vis_wins = [(1, int(C.BEATS["1C_SIX_BOOKS_RIP"][0]) - 1), (int(C.BEATS["3_EIGHT_BOOK_STACK"][0]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][0]) - 1), (f_6a0, tf)]

    f_conf = {"FACS_Smirk_Cheeky": 0.34, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_BrowUp_Inner": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_proud = {"FACS_Smile_Big": 0.58, "FACS_Smirk_Cheeky": 0.40, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.24, "FACS_LipPart_Teeth": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_step = {"FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.56, "FACS_BrowUp_Outer": 0.30, "FACS_JawOpen_Gasp": 0.26, "FACS_LipPart_Teeth": 0.16, "FACS_NostrilFlare": 0.32, "FACS_NeckTension": 0.48, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_stag = {"FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.40, "FACS_BrowFurrow": 0.56, "FACS_JawOpen_Gasp": 0.38, "FACS_LipPart_Teeth": 0.22, "FACS_NoseScrunch": 0.16, "FACS_NostrilFlare": 0.48, "FACS_NeckTension": 0.72, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_slmp = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowFurrow": 0.86, "FACS_LipPress": 0.64, "FACS_NoseScrunch": 0.22, "FACS_JawOpen_Gasp": 0.0, "FACS_LipPart_Teeth": 0.0, "FACS_NostrilFlare": 0.28, "FACS_NeckTension": 0.58, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    def _mix_f(a: dict[str, float], b: dict[str, float], t: float) -> dict[str, float]:
        return {k: a.get(k, 0.0) * (1.0 - t) + b.get(k, 0.0) * t for k in set(a) | set(b)}

    def _arm_spec(mw_b: Matrix, p_w: Vector, pole_w: Vector, clav: tuple[float, float, float], sgn: float, tilt_z: float = -0.04) -> tuple[Any, ...]:
        # Palm strictly parallel to rotated +-X book wall in stack local frame (0 penetration even through +-9deg twist!)
        r3 = mw_b.to_3x3()
        fwd_w = (r3 @ Vector((0.02 * sgn, -0.998, tilt_z))).normalized()
        plm_w = (r3 @ Vector((-0.998 * sgn, -0.02, 0.04))).normalized()
        return (tuple(p_w), tuple(pole_w), clav, (tuple(fwd_w), tuple(plm_w)))

    prune_fcurves(rig, 1, path_tokens=("hide_viewport", "hide_render"))
    rig.hide_viewport = rig.hide_render = False
    # 1. Beat 1A (f1..78): Background hero holds the 2 phone books with BOTH hands (+ silver duct tape) -> 0 floating book on f0030!
    a_hold2 = HACT._ap(0.156, 1.148, 1.232, 0.34, 1.30, 1.15, (4.5, 3.0, 3.0), (0.02, -0.998, 0.02), (-0.998, -0.02, 0.0))
    a_hips = HACT._ap(0.285, 1.255, 1.015, 0.44, 1.39, 1.16, (2.0, 2.0, 2.5), (-0.12, -0.88, -0.45), (-0.92, 0.15, -0.35))
    prune_fcurves(rig, 1, 79); scene.frame_set(80); rig.hide_viewport = False
    pq1: dict[str, Quaternion] = {}
    for fr, br in ((1, -0.45), (45, 0.55), (78, 0.15)):
        HACT._key_beat(rig, body, fr, pq1, base_pos, f_conf, spine=(1.0, 0.0, 0.0), neck=(0.5, 0.0, 0.0), head=(1.2, 0.0, 3.0), jaw=0.0, eye_p=2.0, eye_yaw=-1.5, lid=(-1.5, 0.0), breath=br, arm_l=a_hold2[0], arm_r=a_hold2[1], hand_l="present", hand_r="present")
    HACT._key_beat(rig, body, 79, pq1, base_pos, f_conf, spine=(0.6, 0.0, -1.0), neck=(0.5, 0.0, 0.0), head=(1.0, 0.5, 4.0), jaw=0.0, eye_p=2.0, eye_yaw=-1.5, lid=(-1.5, 0.0), breath=-0.50, arm_l=a_hips[0], arm_r=a_hips[1], hand_l="relaxed", hand_r="relaxed")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=(78,))

    # 2. Measure exact upright chest Y at f1230 (modifiers ON) with 18mm clearance so Book #8 rear exit bulge reads cleanly without clipping!
    prune_fcurves(rig, f_6a0)
    if body.data.shape_keys: prune_fcurves(body.data.shape_keys, f_6a0)
    scene.frame_set(f_6a0); rig.hide_viewport = False
    pq: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
    a_tmp = HACT._ap(0.195, 1.045, 1.225, 0.36, 1.26, 1.15, (4.5, 3.0, 3.0), (0.02, -0.998, 0.02), (-0.998, -0.02, 0.0))
    HACT._key_beat(rig, body, 1230, pq, base_pos, f_proud, spine=(-1.8, 0.0, 0.0), neck=(0.0, 0.0, 1.0), head=(4.2, 0.4, 4.6), jaw=1.0, eye_p=5.0, eye_yaw=-2.0, lid=(-2.2, 0.0), breath=0.55, arm_l=a_tmp[0], arm_r=a_tmp[1], hand_l="present", hand_r="present", root_off=(0.0, 0.055, 0.002))
    vs_c, _ = _eval_shirt_mesh(scene, shirt, 1230) if shirt is not None else ([], [])
    chest_ys = [v.y for v in vs_c if abs(v.x) < 0.08 and abs(v.z - float(C.Z_STACK_CENTER)) < 0.06 and v.y < 1.32]
    y_chest = min(chest_ys) if chest_ys else 1.215
    y_mroot0 = y_chest - 0.5 * float(C.N_BOOKS) * float(C.BOOK_THICK) - 0.017
    sp_ref = rig.pose.bones.get("spine02") or rig.pose.bones.get("spine01")
    m_off = (rig.matrix_world @ sp_ref.matrix).inverted() @ Matrix.Translation((0.0, y_mroot0, float(C.Z_STACK_CENTER)))

    # 3. Beat 6A (1195..1270) & Beat 6B (1273..1440): BOTH hands firmly grip the +-X sides/lower edges of the 38-lb book stack!
    with mute_heavy_modifiers():
        prune_fcurves(rig, f_6a0)
        if body.data.shape_keys: prune_fcurves(body.data.shape_keys, f_6a0)
        rig.hide_viewport = False; pq = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}

        def _spine_mroot_world(ro: tuple[float, float, float], sp: tuple[float, float, float]) -> Matrix:
            rig.location = Vector(base_pos) + Vector(ro)
            for bn, r in (("spine05", 0.28), ("spine04", 0.28), ("spine03", 0.26), ("spine02", 0.18)):
                if (pb := rig.pose.bones.get(bn)) is not None:
                    mr = rig.data.bones[bn].matrix_local.to_3x3()
                    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", (mr.inverted() @ Euler((math.radians(sp[0] * r), math.radians(sp[1] * r), math.radians(sp[2] * r)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
            bpy.context.view_layer.update(); return (rig.matrix_world @ sp_ref.matrix) @ m_off

        for fr, spx, hdx, hdz, ep in ((1195, -1.6, 4.6, 4.0, 5.2), (1222, -2.2, 3.8, 4.6, 4.4), (1230, -1.8, 4.2, 4.6, 4.8), (1248, -2.0, 4.0, 5.0, 4.8), (1270, -1.2, 4.4, 4.2, 5.0)):
            mw_b = _spine_mroot_world((0.0, 0.055, 0.002), (spx, 0.0, 0.0))
            al = _arm_spec(mw_b, mw_b @ Vector((0.195, 0.048, -0.020)), mw_b @ Vector((0.38, 0.25, -0.10)), (4.5, -3.0, -3.0), 1.0, -0.02)
            ar = _arm_spec(mw_b, mw_b @ Vector((-0.195, 0.048, -0.020)), mw_b @ Vector((-0.38, 0.25, -0.10)), (4.5, 3.0, 3.0), -1.0, -0.02)
            HACT._key_beat(rig, body, fr, pq, base_pos, f_proud, spine=(spx, 0.0, 0.0), neck=(0.0, 0.0, 1.0), head=(hdx, 0.4, hdz), jaw=1.0, eye_p=ep, eye_yaw=-2.0, lid=(-2.2, 0.0), breath=0.60, arm_l=al, arm_r=ar, hand_l="present", hand_r="present", root_off=(0.0, 0.055, 0.002))

        kfs_6b = (1273, 1284, 1296, 1308, 1320, 1332, 1344, 1350, 1362, 1374, 1388, 1400, 1410, 1425, tf)
        for fr in kfs_6b:
            ff = float(fr); w_st, w_sg, w_sl = SA.smoothstep(1273.0, 1320.0, ff), SA.smoothstep(1320.0, 1350.0, ff), SA.smoothstep(1362.0, 1408.0, ff)
            pitch = -1.2 + 15.2 * w_st + 12.0 * w_sg + 0.5 * w_sl
            sway_y, twist_z = (3.8 * w_st - 9.0 * w_sg) * (1.0 - 0.85 * w_sl), (-3.2 * w_st + 7.8 * w_sg) * (1.0 - 0.85 * w_sl)
            dx, dy, dz = (0.024 * w_st - 0.056 * w_sg) * (1.0 - 0.90 * w_sl), 0.055 - 0.048 * w_st - 0.052 * w_sg - 0.015 * w_sl, 0.002 - 0.042 * w_st - 0.050 * w_sg - 0.016 * w_sl
            lift_l, kb = math.sin(SA.clamp((ff - 1276.0) / 36.0, 0.0, 1.0) * math.pi), 6.0 + 13.0 * w_st + 11.0 * w_sg + 4.5 * w_sl
            ll_x, lr_x = min(36.0, kb + 14.0 * lift_l), min(36.0, kb)
            mw_b = _spine_mroot_world((dx, dy, dz), (pitch, sway_y, twist_z))
            sh_l, sh_r = (rig.matrix_world @ rig.pose.bones["upperarm01.L"].head), (rig.matrix_world @ rig.pose.bones["upperarm01.R"].head)
            # Hands ALWAYS grip the sides/lower edges of the 38-lb stack (ZERO air hover, ZERO Book #1 front-left corner clip!)
            zg = -0.026 - 0.036 * w_st - 0.018 * w_sg + 0.008 * w_sl
            yg = 0.052 + 0.012 * w_sg
            wl_grp, wr_grp = mw_b @ Vector((0.185, yg, zg)), mw_b @ Vector((-0.185, yg, zg))
            pl_grp, pr_grp = sh_l + Vector((0.20, 0.04, -0.28)), sh_r + Vector((-0.20, 0.04, -0.28))
            tz_h = -0.03 - 0.06 * w_st
            al = _arm_spec(mw_b, wl_grp, pl_grp, (5.0 + 4.5 * w_sl, -3.0, -2.5), 1.0, tz_h)
            ar = _arm_spec(mw_b, wr_grp, pr_grp, (5.0 + 4.5 * w_sl, 3.0, 2.5), -1.0, tz_h)
            facs = _mix_f(f_proud, f_step, w_st) if fr <= 1320 else (_mix_f(f_step, f_stag, w_sg) if fr <= 1362 else _mix_f(f_stag, f_slmp, w_sl))
            h_p, h_r, h_z = -4.5 * w_st - 10.0 * w_sg + 4.0 * w_sl, -2.5 * w_st - 1.5 * w_sg + 6.5 * w_sl, 4.5 + 3.5 * w_sg - 12.0 * w_sl
            jaw_d = (1.0 + 2.8 * w_st + 1.6 * w_sg) * (1.0 - w_sl) + 0.8 * w_sl
            lid_u = (-2.2 - 0.6 * w_sg) * (1.0 - w_sl) + 2.4 * w_sl
            HACT._key_beat(rig, body, fr, pq, base_pos, facs, spine=(pitch, sway_y, twist_z), neck=(-3.5 * w_st - 3.5 * w_sg + 1.5 * w_sl, -1.5 * w_sg * (1.0 - w_sl), -1.0), head=(h_p, h_r, h_z), jaw=jaw_d, eye_p=(4.0 - 2.0 * w_sg + 3.5 * w_sl), eye_yaw=(-2.0 + 4.5 * w_sg - 7.5 * w_sl), lid=(lid_u, 0.0), breath=0.55 * math.sin((ff - f_6b0) * 0.11), arm_l=al, arm_r=ar, hand_l="present", hand_r="present", leg_l=(-ll_x, 2.5 * w_sg * (1.0 - w_sl), 3.0, ll_x * 1.92, -ll_x * 0.92), leg_r=(-lr_x, 2.5 * w_sg * (1.0 - w_sl), -3.0, lr_x * 1.92, -lr_x * 0.92), root_off=(dx, dy, dz))

        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        micro = V4CHAR.add_v4_living_micro_motion(rig, start_frame=1, end_frame=f_6a0 - 1, breath_amp=0.65, intensity=0.72, seed=14)
        prune_fcurves(mroot, f_6a0); mroot.rotation_mode = "XYZ"
        for fr in sorted(set(range(f_6a0, tf + 1, 4)) | {f_6a0, 1204, 1230, 1272, 1290, 1320, 1350, 1380, 1410, 1440, tf}):
            scene.frame_set(int(fr)); rig.hide_viewport = False; bpy.context.view_layer.update()
            loc, quat, _ = ((rig.matrix_world @ sp_ref.matrix) @ m_off).decompose()
            mroot.location, mroot.rotation_euler = loc, quat.to_euler("XYZ")
            mroot.keyframe_insert("location", frame=fr); mroot.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(mroot, "BEZIER", handle_type="AUTO_CLAMPED")

    conf = conform_harness_multiframe(scene, C, rig, shirt, harness, mroot)
    SA.keyframe_visibility(rig, vis_wins, total_frames=tf)
    if shirt is not None: SA.keyframe_visibility(shirt, vis_wins, total_frames=tf)
    if harness is not None: SA.keyframe_visibility(harness, [(f_6a0, tf)], total_frames=tf)
    return {"keyframes_6b": len(kfs_6b), "micro": micro, "harness_conform": conf, "max_pitch_deg": 26.5}
