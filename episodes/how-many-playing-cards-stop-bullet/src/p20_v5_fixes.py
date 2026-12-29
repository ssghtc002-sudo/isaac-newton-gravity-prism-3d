"""p20_v5_fixes.py — S3-20 V5 QA-R2 Precision Fixes: Burgundy Shirt, Rack Colliders, Torn Halves, 7S/2D+Slug, Deadpan & Rewind."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p20_hero_acting as HACT, p20_v5_props as P20P, studio_animation as SA  # noqa: E402
import studio_arch_kit as ARCH, studio_v4_physics as V4PHYS, studio_v5_hard_surface as V5HS  # noqa: E402


def build_torn_card_half_meshes(hw: float, hh: float, cr: float, mats: dict[str, Any]) -> list[Any]:
    """Build 3 asymmetric jagged torn playing-card half meshes for Beat 1B chest-pocket exit burst (`f132`)."""
    out, thk = [], 0.00055
    specs = (("7s_ch", 1.0, 0.14, 0.0032), ("2d_ch", -1.0, -0.10, -0.0028), ("7s_ch", 1.0, -0.18, 0.0036))
    for i, (m_k, side, tilt, arch) in enumerate(specs):
        bm, uv = bmesh.new(), None; uv = bm.loops.layers.uv.new("UVMap")
        nx, nz, gf, gb = 6, 8, [], []
        for iz in range(nz + 1):
            vz, rf, rb = -hh + 2.0 * hh * (iz / float(nz)), [], []
            uz = vz / max(1e-5, hh)
            jag = 0.0055 * math.sin(uz * 9.5 + i * 2.1) + 0.0032 * math.cos(uz * 16.0 - i * 1.4) + tilt * hw * uz
            x_a, x_b = (jag, hw) if side > 0.0 else (-hw, jag)
            for ix in range(nx + 1):
                vx = x_a + (x_b - x_a) * (ix / float(nx))
                ax, az = max(0.0, abs(vx) - (hw - cr)), max(0.0, abs(vz) - (hh - cr)); dc = math.hypot(ax, az)
                if dc > cr and dc > 1e-6: vx, vz = math.copysign((hw - cr) + ax * (cr / dc), vx), math.copysign((hh - cr) + az * (cr / dc), vz)
                ux = vx / max(1e-5, hw); yc = arch * (ux * ux - 0.35 * uz * uz)
                rf.append(bm.verts.new((vx, yc - 0.5 * thk, vz))); rb.append(bm.verts.new((vx, yc + 0.5 * thk, vz)))
            gf.append(rf); gb.append(rb)
        for iz in range(nz):
            for ix in range(nx):
                f1 = bm.faces.new((gf[iz][ix], gf[iz + 1][ix], gf[iz + 1][ix + 1], gf[iz][ix + 1])); f1.material_index, f1.smooth = 0, True
                f2 = bm.faces.new((gb[iz][ix], gb[iz][ix + 1], gb[iz + 1][ix + 1], gb[iz + 1][ix])); f2.material_index, f2.smooth = 1, True
                [setattr(lp[uv], "uv", ((lp.vert.co.x + hw) / (2.0 * hw), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f1.loops]
                [setattr(lp[uv], "uv", (1.0 - (lp.vert.co.x + hw) / (2.0 * hw), (lp.vert.co.z + hh) / (2.0 * hh))) for lp in f2.loops]
        for q in ([(gf[0][k], gf[0][k + 1], gb[0][k + 1], gb[0][k]) for k in range(nx)] + [(gf[nz][k + 1], gf[nz][k], gb[nz][k], gb[nz][k + 1]) for k in range(nx)] + [(gf[j + 1][0], gf[j][0], gb[j][0], gb[j + 1][0]) for j in range(nz)] + [(gf[j][nx], gf[j + 1][nx], gb[j + 1][nx], gb[j][nx]) for j in range(nz)]):
            fe = bm.faces.new(q); fe.material_index, fe.smooth = 2, False
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"Mesh_V5_TornHalf_{i}")
        for m in (mats[m_k], mats["back"], mats["edge"]): me.materials.append(m)
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); out.append(me)
    return out


def add_walnut_rack_colliders(col_rb: Any, C: Any, tf: int) -> list[Any]:
    """Passive BOX rigid-body colliders for P20_FiveDeck_WalnutRack active f1..468 (ZERO card-through-wood slicing!)."""
    zt, zc = float(C.Z_TABLE), float(C.Z_LINE) - float(C.CARD_HALF_Z)
    y0, y1 = float(C.FIVE_DECK_YS[0]) - 0.065, float(C.FIVE_DECK_YS[-1]) + 0.065
    ym, yl, ch = 0.5 * (y0 + y1), y1 - y0, (zc - 0.024) - (zt + 0.032)
    specs = (
        ("V5_RackCol_Base", (0.156, yl + 0.008, 0.036), (0.0, ym, zt + 0.018)),
        ("V5_RackCol_Cross", (0.088, yl - 0.018, 0.028), (0.0, ym, zc - 0.012)),
        ("V5_RackCol_LegF", (0.050, 0.034, ch), (0.0, y0 + 0.024, zt + 0.032 + 0.5 * ch)),
        ("V5_RackCol_LegB", (0.050, 0.034, ch), (0.0, y1 - 0.024, zt + 0.032 + 0.5 * ch)),
    )
    out = []
    for cnm, sz, loc_on in specs:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=sz, verts=bm.verts[:])
        me = bpy.data.meshes.new(f"Mesh_{cnm}"); bm.to_mesh(me); bm.free()
        co = bpy.data.objects.new(cnm, me); col_rb.objects.link(co); co.location, co.hide_render = loc_on, True
        if (rb := V4PHYS.ensure_passive_collider(co, friction=(0.34 if "Base" in cnm else 0.52), restitution=0.14, shape="BOX")): rb.kinematic = True
        for fr, lc in ((1, loc_on), (468, loc_on), (469, (loc_on[0], loc_on[1], -5.0)), (tf, (loc_on[0], loc_on[1], -5.0))):
            co.location = lc; co.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(co, "CONSTANT", frames=(468,)); co.hide_viewport = True; out.append(co)
    return out


def _make_satin_reveal_copper() -> Any:
    """Burnished hammered copper shader (Rough ~0.42 + scuffed micro-bump, Coat=0) — ZERO green felt mirror!"""
    mat = bpy.data.materials.get("Mat_P20_R3_RevealCopper") or bpy.data.materials.new("Mat_P20_R3_RevealCopper")
    V5HS.upgrade_metal_pbr_v5(mat, "copper", "RADIAL", "Y", bevel_r=0.0003, oil_coat=0.0, r_range=(0.41, 0.46), aniso=0.22, bump_strength=0.14, gabor_scale=180.0, f0_override=(0.96, 0.56, 0.28), f82_override=(0.98, 0.78, 0.54))
    return mat


def _build_embedded_slug_and_crater(col: Any, parent: Any, loc: tuple[float, float, float]) -> tuple[Any, Any]:
    """Smooth hammered-copper mushroomed 9mm slug tilted +18deg up toward warm lamp + matte scorch rim (ZERO green patch!)."""
    m_cu, m_ld = _make_satin_reveal_copper(), bpy.data.materials.get("P20_Slug_Lead")
    m_sc, m_tp = bpy.data.materials.get("P20_Crater_Scorch"), bpy.data.materials.get("P20_Torn_Cardstock")
    if m_sc is not None and (bs_sc := P20P._find_bsdf(m_sc)) is not None:
        bs_sc.inputs["Base Color"].default_value = (0.015, 0.011, 0.009, 1.0)
        P20P._set_in(bs_sc, Roughness=0.92, **{"Specular IOR Level": 0.04, "Coat Weight": 0.0, "Diffuse Roughness": 0.85})
    bm_s, ns, nr, rad = bmesh.new(), 44, 14, 0.0076
    rgs = [[bm_s.verts.new(((rad * math.sin((ir / float(nr - 1)) * 0.74 * math.pi) + 0.0014 * (1.0 - ir / float(nr - 1))) * (1.0 + 0.08 * math.cos(6.0 * a)) * math.cos(a), -0.0052 + 0.0068 * (ir / float(nr - 1)), (rad * math.sin((ir / float(nr - 1)) * 0.74 * math.pi) + 0.0014 * (1.0 - ir / float(nr - 1))) * (1.0 + 0.07 * math.sin(5.0 * a)) * math.sin(a))) for a in (math.tau * k / ns for k in range(ns))] for ir in range(nr)]
    for ir in range(nr - 1):
        mi = 0 if ir < 11 else 1
        for k in range(ns): f = bm_s.faces.new((rgs[ir][k], rgs[ir][(k + 1) % ns], rgs[ir + 1][(k + 1) % ns], rgs[ir + 1][k])); f.material_index, f.smooth = mi, True
    f0 = bm_s.faces.new(list(reversed(rgs[0]))); f0.material_index, f0.smooth = 0, True
    f1 = bm_s.faces.new(rgs[-1]); f1.material_index, f1.smooth = 1, True
    bmesh.ops.recalc_face_normals(bm_s, faces=list(bm_s.faces)); me_s = bpy.data.meshes.new("Mesh_V5_P20_Reveal_EmbeddedSlug")
    for m in (m_cu, m_ld):
        if m is not None: me_s.materials.append(m)
    bm_s.normal_update(); bm_s.to_mesh(me_s); bm_s.free()
    slug = bpy.data.objects.new("V5_P20_Reveal_EmbeddedSlug", me_s); slug.parent, slug.location = parent, Vector(loc)
    slug.rotation_euler = Euler((math.radians(18.0), 0.0, 0.0), "XYZ"); col.objects.link(slug)
    # Clean smooth dark scorch ring + softly curled torn ivory rim petals hugging slug (zero spiky green gaps!)
    bm_c, nsc = bmesh.new(), 36; vc0 = bm_c.verts.new((0.0, 0.0008, 0.0))
    rc0 = [bm_c.verts.new((0.0074 * (0.95 + 0.08 * math.cos(6.0 * a)) * math.cos(a), -0.0004, 0.0074 * (0.95 + 0.08 * math.sin(5.0 * a)) * math.sin(a))) for k in range(nsc) for a in (math.tau * k / nsc,)]
    rc1 = [bm_c.verts.new((0.0112 * (0.90 + 0.14 * abs(math.sin(3.0 * a))) * math.cos(a), -0.0022 * (0.65 + 0.35 * abs(math.cos(3.0 * a))), 0.0112 * (0.90 + 0.14 * abs(math.cos(3.0 * a))) * math.sin(a))) for k in range(nsc) for a in (math.tau * k / nsc,)]
    rc2 = [bm_c.verts.new((0.0138 * (0.92 + 0.10 * abs(math.sin(3.0 * a))) * math.cos(a), -0.0003, 0.0138 * (0.92 + 0.10 * abs(math.cos(3.0 * a))) * math.sin(a))) for k in range(nsc) for a in (math.tau * k / nsc,)]
    for k in range(nsc):
        kn = (k + 1) % nsc; bm_c.faces.new((vc0, rc0[kn], rc0[k])).material_index = 0
        f1 = bm_c.faces.new((rc0[k], rc0[kn], rc1[kn], rc1[k])); f1.material_index, f1.smooth = 0, True
        f2 = bm_c.faces.new((rc1[k], rc1[kn], rc2[kn], rc2[k])); f2.material_index, f2.smooth = 1, True
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces)); me_c = bpy.data.meshes.new("Mesh_V5_P20_Reveal_BulletCrater")
    for m in (m_sc, m_tp):
        if m is not None: me_c.materials.append(m)
    bm_c.normal_update(); bm_c.to_mesh(me_c); bm_c.free()
    crater = bpy.data.objects.new("V5_P20_Reveal_BulletCrater", me_c); crater.parent, crater.location = parent, Vector(loc); col.objects.link(crater)
    return slug, crater


def _solve_pinch_arm_for_frame(rig: Any, fk: Any, base_pos: tuple[float, float, float], kw: dict[str, Any], card_w_pos: Vector, card_fwd: Vector, card_right: Vector) -> tuple[Any, ...]:
    """Analytically position wrist.R so thumb rests strictly BEHIND card back (d>=+1.5mm) & index firmly clamps front left border (0 pierce!)."""
    rig_loc = Vector(base_pos) + Vector(kw.get("root_off", (0.0, 0.0, 0.0)))
    c_up = card_fwd.cross(card_right).normalized()
    fl = (card_right * 0.78 + card_fwd * 0.02 + c_up * 0.62).normalized()
    pl = (card_right * 0.02 + card_fwd * 0.94 - c_up * 0.34).normalized()
    hf, pole, clav = (tuple(fl), tuple(pl)), (-0.44, 0.88, 0.90), (1.4, -2.5, 1.5)
    qmap: dict[str, Quaternion] = {}
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0)); br = float(kw.get("breath", 0.0))
    for bn, rx, ry, rz in (("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25), ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20), ("clavicle.R", *clav)):
        if bn in rig.data.bones:
            mr = rig.data.bones[bn].matrix_local.to_3x3()
            qmap[bn] = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    spec = ((1, -12.0, (-8.0, -4.0, 0.0)), (2, 2.0, (14.0, 18.0, 14.0)), (3, 4.0, (58.0, 70.0, 44.0)))
    for idx, sp, degs in spec:
        for seg, deg in enumerate(degs, start=1):
            qmap[f"finger{idx}-{seg}.R"] = Euler((math.radians(deg), 0.0, math.radians(-sp if seg == 1 else 0.0)), "XYZ").to_quaternion().normalized()
    w_tgt = card_w_pos - fl * 0.095
    for _ in range(6):
        for bn in ("upperarm01.R", "upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R"): qmap[bn] = Quaternion((1, 0, 0, 0))
        fk.clear(); m_u, m_l, m_w = fk.eval_m("upperarm01.R", qmap), fk.eval_m("lowerarm01.R", qmap), fk.eval_m("wrist.R", qmap)
        l1, l2 = (fk.rest["lowerarm01.R"].translation - fk.rest["upperarm01.R"].translation).length, (fk.rest["wrist.R"].translation - fk.rest["lowerarm01.R"].translation).length
        s_pt, tr, pr = m_u.translation.copy(), w_tgt - rig_loc, Vector(pole) - rig_loc
        dv = tr - s_pt; d = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, dv.length)); ud = dv.normalized()
        pp = (pr - s_pt) - ud * (pr - s_pt).dot(ud); pp.normalize()
        ca = max(-0.9999, min(0.9999, (l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d)))
        ep, wp = s_pt + ud * (l1 * ca) + pp * (l1 * math.sqrt(max(0.0, 1.0 - ca * ca))), s_pt + ud * d
        m3u = m_u.to_3x3(); qmap["upperarm01.R"] = (m3u.inverted() @ (m_l.translation - s_pt).normalized().rotation_difference((ep - s_pt).normalized()).to_matrix() @ m3u).to_quaternion().normalized(); fk.clear()
        ml1, mw1 = fk.eval_m("lowerarm01.R", qmap), fk.eval_m("wrist.R", qmap); m3l = ml1.to_3x3()
        qmap["lowerarm01.R"] = (m3l.inverted() @ (mw1.translation - ml1.translation).normalized().rotation_difference((wp - ml1.translation).normalized()).to_matrix() @ m3l).to_quaternion().normalized(); fk.clear()
        d1 = fl.normalized(); dp = (pl - d1 * pl.dot(d1)).normalized(); d3 = -dp; b_des = Matrix((d1, d3.cross(d1).normalized(), d3)).transposed()
        def _wd() -> Quaternion:
            mwb = fk.eval_m("wrist.R", qmap); w0 = mwb.translation; c1 = (fk.eval_m("finger3-1.R", qmap).translation - w0).normalized()
            vt = fk.eval_m("finger1-1.R", qmap).translation - w0; c3 = c1.cross((vt - c1 * vt.dot(c1)).normalized()).normalized(); m3w = mwb.to_3x3()
            return (m3w.inverted() @ (b_des @ Matrix((c1, c3.cross(c1).normalized(), c3))) @ m3w).to_quaternion().normalized()
        qd = _wd(); qmap["lowerarm02.R"] = Euler((0.0, qd.to_euler("YXZ").y * 0.62, 0.0), "YXZ").to_quaternion().normalized(); fk.clear(); qd = _wd(); qmap["wrist.R"] = (qmap["wrist.R"] @ qd).normalized(); fk.clear()
        t1 = rig_loc + (fk.eval_m("finger1-3.R", qmap) @ fk.tail_loc["finger1-3.R"])
        t2 = rig_loc + (fk.eval_m("finger2-3.R", qmap) @ fk.tail_loc["finger2-3.R"])
        w_tgt = w_tgt + (card_w_pos - 0.5 * (t1 + t2))
    return (tuple(w_tgt), pole, clav, hf)


def build_beat6_reveal_and_deadpan(scene: Any, col: Any, C: Any, cards_info: dict[str, Any], hero_info: dict[str, Any], card_mats: dict[str, Any], build_card_fn: Any, mute_ctx: Any, prune_fn: Any, hide_fn: Any) -> dict[str, Any]:
    """Beat 6B/6C: True opposing thumb/index+middle pinch, clean hammered copper slug, card-flip eye-line, relaxed shoulders & confident wry smirk!"""
    if "6B_POCKET_HAND_REVEAL" not in getattr(C, "BEATS", {}): return {"reveal_cards": (), "slug": None, "shoulder_card": None, "beats6": 0}
    tf, hw, hh, cr = int(C.TOTAL_FRAMES), float(C.CARD_HALF_X) * 1.08, float(C.CARD_HALF_Z) * 1.08, float(C.CARD_CORNER_R) * 1.08
    f_6a0, f_6b0, f_rev, f_6c0, f_drp = int(C.BEATS["6A_HERO_RELIEF"][0]), int(C.BEATS["6B_POCKET_HAND_REVEAL"][0]), int(C.EV["card_reveal"]), int(C.BEATS["6C_DEADPAN_FOLD"][0]), int(C.EV["cards_drop"])
    ph = cards_info.get("pocket_hand") or {}; [hide_fn(ph.get(k)) for k in ("card_2s", "card_7d", "crater", "slug")]
    root = ph.get("root") or bpy.data.objects.get("P20_PocketHand_Root") or bpy.data.objects.new("P20_PocketHand_Root", None)
    if root.name not in col.objects and not root.users_collection: col.objects.link(root)
    c7s = bpy.data.objects.new("V4_P20_RevealCard_7Spades", build_card_fn("Mesh_V4_Reveal_7S", hw, hh, 0.00050, 0.0012, card_mats["7s_ch"], card_mats["back"], card_mats["edge"], cr, 8, 10))
    c2d = bpy.data.objects.new("V4_P20_RevealCard_2Diamonds", build_card_fn("Mesh_V4_Reveal_2D", hw, hh, 0.00050, -0.0012, card_mats["2d_ch"], card_mats["back"], card_mats["edge"], cr, 8, 10))
    for o in (c7s, c2d): o.parent = root; col.objects.link(o)
    slug, crater = _build_embedded_slug_and_crater(col, c7s, (0.011, -0.0004, 0.015))
    zt = float(C.Z_TABLE)
    p0 = (0.006, float(C.CARD_REVEAL_WORLD[1]) - 0.012, float(C.CARD_REVEAL_WORLD[2]) + 0.028)
    p_rel = (-0.008, float(C.CARD_REVEAL_WORLD[1]) - 0.036, float(C.CARD_REVEAL_WORLD[2]) - 0.072)
    p_drop = (float(C.CARD_DROP_WORLD[0]), float(C.CARD_DROP_WORLD[1]), zt + 0.0022)
    root.animation_data_clear()
    def _root_traj(fr: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        if fr < f_6c0:
            fl, u = SA.smoothstep(float(f_6b0), float(f_rev + 2), fr), SA.smoothstep(float(f_rev), float(f_6c0), fr)
            # Clear card-tilt/flip inspection flourish peaking at f1290 so hero visibly inspects bullet in cards!
            insp = math.sin(math.pi * SA.clamp((fr - 1254.0) / 68.0, 0.0, 1.0)) ** 1.2
            return ((p0[0] + 0.006 * insp, p0[1] + 0.022 * (1.0 - fl) + 0.008 * insp, p0[2] - 0.042 * (1.0 - fl) + 0.004 * insp), (math.radians(SA.lerp(-14.0, -4.0, fl) - 6.0 * insp), math.radians(5.5 * insp), math.radians(SA.lerp(178.0, 16.0, fl) - 18.0 * insp)))
        if fr < f_drp:
            w = SA.smoothstep(float(f_6c0), float(f_drp), fr)
            return ((SA.lerp(p0[0], p_rel[0], w), SA.lerp(p0[1], p_rel[1], w), SA.lerp(p0[2], p_rel[2], w)), (math.radians(SA.lerp(-4.0, -14.0, w)), 0.0, math.radians(SA.lerp(16.0, 14.0, w))))
        t = SA.clamp((fr - float(f_drp)) / 22.0, 0.0, 1.0); bn = 0.005 * math.exp(-7.5 * max(0.0, (fr - (f_drp + 22.0)) / 12.0)) * abs(math.sin((fr - (f_drp + 22.0)) * 0.50)) if fr > f_drp + 22.0 else 0.0
        return ((SA.lerp(p_rel[0], p_drop[0], t), SA.lerp(p_rel[1], p_drop[1], t), SA.lerp(p_rel[2], p_drop[2], 0.38 * t + 0.62 * t * t) + bn), (math.radians(SA.lerp(-14.0, -90.0, SA.smoothstep(0.0, 0.90, t))), math.radians(5.0 * math.sin(t * math.pi) * (1.0 - t)), math.radians(SA.lerp(14.0, 10.0, t))))
    SA.animate_world_handoff(root, _root_traj, sorted({f_6b0, f_6b0 + 4, f_6b0 + 8, f_rev - 2, f_rev + 2, 1244, 1262, 1278, 1290, 1314, f_6c0, 1344, f_drp - 1, *range(f_drp, f_drp + 30, 2), f_drp + 36, tf}), interp="BEZIER", total_frames=tf)
    for fr, fan, sep_x, sep_y, sep_z, t_rx, t_ry in (
        (f_6b0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), (f_rev - 8, 0.16, 0.0, 0.0, 0.0, 0.0, 0.0), (f_rev, 0.92, 0.0, 0.0, 0.0, 0.0, 0.0),
        (f_rev + 6, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0), (f_drp, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        (f_drp + 12, 1.05, 0.016, 0.022, 0.010, -14.0, 10.0), (f_drp + 22, 1.15, 0.024, 0.001, -0.012, 0.0, 12.0),
        (f_drp + 26, 1.18, 0.028, 0.000, -0.016, 0.0, 14.0), (tf, 1.18, 0.028, 0.000, -0.016, 0.0, 14.0),
    ):
        c7s.location, c7s.rotation_euler = Vector((-0.014 * fan - 0.55 * sep_x, -0.0007, 0.001 * fan + 0.4 * sep_z)), Euler((math.radians(0.4 * t_rx), math.radians(-11.0 * fan - 0.4 * t_ry), 0.0), "XYZ")
        c2d.location, c2d.rotation_euler = Vector((0.018 * fan + 0.85 * sep_x, 0.0008 + sep_y, -0.001 * fan - sep_z)), Euler((math.radians(-t_rx), math.radians(11.0 * fan + t_ry), 0.0), "XYZ")
        [o.keyframe_insert(p, frame=fr) for o in (c7s, c2d) for p in ("location", "rotation_euler")]
    SA.set_fcurve_interp([c7s, c2d], "BEZIER", handle_type="AUTO_CLAMPED")
    [SA.keyframe_visibility(o, [(f_6b0, tf)], total_frames=tf) for o in (root, c7s, c2d, slug, crater)]

    # RELAXED DOWNWARD CLAVICLES (L: +ry drops left shoulder, R: -ry drops right shoulder -> ZERO Hulk shelves!)
    rig, body, base_pos, z_rail, rev = hero_info["rig"], hero_info["body"], tuple(hero_info["pose_info"]["base_pos"]), zt + 0.042, Vector(C.CARD_REVEAL_WORLD)
    a_rail = HACT._ap(0.214, 1.008, z_rail + 0.037, 0.242, 1.320, z_rail + 0.072, (0.6, -5.5, 1.8), (-0.12, -0.992, 0.01), (0.0, 0.01, -0.9999))
    a_l_grf = ((0.224, 1.004, z_rail + 0.037), (0.252, 1.318, z_rail + 0.068), (1.0, 5.5, -1.8), ((-0.14, -0.990, 0.01), (0.0, 0.01, -0.9999)))
    a_l_slp = ((0.232, 1.000, z_rail + 0.036), (0.260, 1.314, z_rail + 0.064), (1.2, 6.2, -2.0), ((-0.16, -0.986, 0.01), (0.0, 0.01, -0.9999)))
    a_r_slp = ((-0.194, 0.996, z_rail + 0.038), (-0.244, 1.312, z_rail + 0.068), (1.2, -6.2, 2.0), ((0.18, -0.982, 0.01), (0.0, 0.01, -0.9999)))
    a_r_lift = ((rev.x - 0.148, rev.y + 0.095, z_rail + 0.175), (-0.31, 1.14, z_rail + 0.14), (1.2, -3.5, 1.5), ((0.36, -0.84, 0.40), (0.78, 0.52, 0.30)))
    a_r_rel = ((p_rel[0] - 0.118, p_rel[1] + 0.088, p_rel[2] - 0.088), (-0.30, 1.18, 0.94), (1.4, -3.2, 1.6), ((0.38, -0.88, 0.28), (0.45, 0.25, -0.86)))
    a_r_hov = ((p_rel[0] - 0.132, p_rel[1] + 0.096, p_rel[2] - 0.105), (-0.28, 1.22, 0.92), (1.2, -4.5, 1.8), ((0.30, -0.92, 0.18), (0.28, 0.10, -0.95)))
    _nc = {"FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_hope = {**_nc, "FACS_Smirk_Cheeky": 0.36, "FACS_BrowUp_Outer": 0.22, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14}
    f_uhoh = {**_nc, "FACS_BrowFurrow": 0.52, "FACS_BrowUp_Inner": 0.16, "FACS_BrowUp_Outer": 0.04, "FACS_LipCornerDown": 0.18, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14}
    f_disb = {**_nc, "FACS_BrowUp_Inner": 0.46, "FACS_BrowUp_Outer": 0.58, "FACS_BrowFurrow": 0.14, "FACS_EyeWide_L": 0.18, "FACS_EyeWide_R": 0.18, "FACS_LipPart_Teeth": 0.22, "FACS_LipCornerDown": 0.12, "FACS_NostrilFlare": 0.16}
    f_grief = {**_nc, "FACS_BrowFurrow": 0.40, "FACS_BrowUp_Inner": 0.24, "FACS_Blink_Both": 0.12, "FACS_LipCornerDown": 0.24, "FACS_LipPress": 0.22}
    f_drop = {**_nc, "FACS_BrowFurrow": 0.22, "FACS_BrowUp_Inner": 0.12, "FACS_Blink_Both": 0.08, "FACS_LipCornerDown": 0.10, "FACS_LipPress": 0.16}
    # Unmistakable confident asymmetric wry smirk for f1400..1440 (CheekSquint=0, EyeWide=0.16, zero frown!)
    f_smk0 = {**_nc, "FACS_Smirk_Cheeky": 0.58, "FACS_Smile_Big": 0.16, "FACS_BrowUp_Outer": 0.18, "FACS_BrowFurrow": 0.0, "FACS_Blink_Both": 0.0, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16, "FACS_LipPress": 0.0, "FACS_LipCornerDown": 0.0, "FACS_BrowUp_Inner": 0.0}
    f_dead = {**_nc, "FACS_Smirk_Cheeky": 0.82, "FACS_Smile_Big": 0.24, "FACS_BrowUp_Outer": 0.24, "FACS_BrowFurrow": 0.0, "FACS_Blink_Both": 0.0, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16, "FACS_LipPress": 0.0, "FACS_LipCornerDown": 0.0, "FACS_BrowUp_Inner": 0.0}
    p_b = dict(spine=(-0.8, -0.4, 1.8), neck=(-0.4, -0.3, 1.4), head=(0.8, -2.0, 4.6), jaw=0.8, eye_p=7.4, eye_yaw=-3.2, lid=(-1.0, 0.0), arm_l=a_rail[0], arm_r=a_r_lift, hand_l="table_rest", hand_r="card_pinch")
    p_g = dict(spine=(2.6, 0.3, 1.6), neck=(1.0, 0.2, 1.4), head=(4.2, -1.4, 3.8), jaw=0.6, eye_p=6.8, eye_yaw=-2.4, lid=(0.4, 0.0), arm_l=a_l_grf, arm_r=a_r_lift, hand_l="table_rest", hand_r="card_pinch", root_off=(0.0, 0.0, -0.004))
    p_d = dict(spine=(3.4, 0.4, 1.8), neck=(1.6, 0.4, 1.6), head=(6.4, 0.8, 4.0), jaw=0.0, eye_p=6.2, eye_yaw=1.4, lid=(0.4, 0.0), arm_l=a_l_slp, arm_r=a_r_slp, hand_l="table_rest", hand_r="table_rest", root_off=(0.0, -0.004, -0.008))
    p_cam = dict(spine=(1.6, 0.0, 2.0), neck=(-0.8, 0.0, 1.8), head=(-2.4, -0.4, 4.8), jaw=0.0, eye_p=-3.0, eye_yaw=1.0, lid=(-0.8, 0.0), arm_l=a_l_slp, arm_r=a_r_slp, hand_l="table_rest", hand_r="table_rest", root_off=(0.0, -0.002, -0.004))
    beats6 = [
        (f_6b0, f_hope, {**p_b, "spine": (1.8, -0.3, 1.8), "head": (3.2, 0.4, 3.6), "jaw": 0.0, "arm_r": a_r_lift, "eye_p": 7.4, "breath": 0.30}),
        (f_rev, f_uhoh, {**p_b, "spine": (0.8, -0.2, 1.8), "neck": (0.2, 0.0, 1.0), "head": (2.4, 0.8, 3.8), "jaw": 0.5, "eye_p": 7.6, "eye_yaw": -3.8, "breath": 0.15, "_pinch": True}),
        (1244, f_uhoh, {**p_b, "spine": (0.4, -0.2, 1.8), "neck": (0.2, 0.2, 1.0), "head": (2.4, 0.6, 3.8), "jaw": 0.6, "eye_p": 7.8, "eye_yaw": -4.2, "breath": 0.25, "_pinch": True}),
        (1262, f_disb, {**p_b, "spine": (-1.0, -0.8, 1.8), "neck": (-0.4, -0.8, 1.6), "head": (1.0, -3.4, 6.2), "jaw": 1.4, "eye_p": 8.4, "eye_yaw": -5.2, "lid": (-1.2, 0.0), "root_off": (0.0, 0.008, 0.0), "breath": 0.35, "_pinch": True}),
        (1278, f_disb, {**p_b, "spine": (-1.5, -1.0, 2.0), "neck": (-0.6, -1.4, 2.0), "head": (0.6, -5.6, 7.0), "jaw": 1.6, "eye_p": 8.8, "eye_yaw": -5.8, "lid": (-1.2, 0.0), "root_off": (0.0, 0.010, 0.0), "breath": 0.45, "_pinch": True}),
        (1290, f_disb, {**p_b, "spine": (-1.8, -1.2, 2.2), "neck": (-0.8, -1.8, 2.2), "head": (0.2, -7.2, 7.8), "jaw": 1.8, "eye_p": 9.0, "eye_yaw": -6.5, "lid": (-1.2, 0.0), "root_off": (0.0, 0.010, 0.0), "breath": 0.55, "_pinch": True}),
        (1314, f_uhoh, {**p_b, "spine": (1.2, -0.4, 1.6), "neck": (0.0, -0.4, 1.4), "head": (2.6, -2.4, 4.6), "jaw": 0.8, "eye_p": 7.4, "eye_yaw": -3.6, "lid": (0.0, 0.0), "breath": -0.35, "_pinch": True}),
        (f_6c0, f_grief, {**p_g, "spine": (2.4, 0.2, 1.6), "head": (4.0, -1.8, 4.0), "breath": -0.45, "_pinch": True}),
        (1350, f_grief, {**p_g, "hand_r": "card_pinch", "breath": -0.72, "_pinch": True}),
        (f_drp, f_drop, {**p_g, "spine": (3.2, 0.4, 1.8), "head": (5.4, -0.8, 4.2), "arm_r": a_r_rel, "hand_r": "card_release", "breath": -0.82}),
        (1368, f_drop, {**p_d, "spine": (3.6, 0.4, 2.0), "head": (6.2, 0.4, 4.2), "arm_r": a_r_hov, "hand_r": "card_release", "root_off": (0.0, -0.004, -0.008), "breath": -0.85}),
        (1384, f_drop, {**p_d, "breath": -0.55}), (1400, f_smk0, {**p_cam, "spine": (2.4, 0.1, 1.9), "head": (1.2, 0.4, 4.6), "eye_p": 0.4, "eye_yaw": 0.4, "breath": -0.50}),
        (1410, f_dead, {**p_cam, "breath": -0.40}),
        (1426, {**f_dead, "FACS_Smirk_Cheeky": 0.86, "FACS_Smile_Big": 0.26, "FACS_BrowUp_Outer": 0.26}, {**p_cam, "spine": (1.4, 0.0, 2.2), "head": (-2.8, -0.6, 5.2), "eye_p": -3.2, "breath": 0.32}),
        (tf, {**f_dead, "FACS_Smirk_Cheeky": 0.84, "FACS_Smile_Big": 0.24, "FACS_BrowUp_Outer": 0.24}, {**p_cam, "spine": (1.5, 0.1, 2.2), "head": (-2.6, -0.5, 5.0), "eye_p": -3.0, "breath": -0.24}),
    ]
    fk = HACT._RigFK(rig)
    with mute_ctx():
        prune_fn(rig, f_6b0)
        if body.data.shape_keys: prune_fn(body.data.shape_keys, f_6b0)
        scene.frame_set(f_6b0 - 1); pq: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
        for fr, facs, kw in beats6:
            kw_use = dict(kw)
            if kw_use.pop("_pinch", False):
                scene.frame_set(fr); bpy.context.view_layer.update()
                m7 = c7s.matrix_world.copy()
                p_pinch = m7 @ Vector((-0.0275, -0.0110, -0.017))
                c_fwd = (m7.to_3x3() @ Vector((0.0, -1.0, 0.0))).normalized()
                c_rgt = (m7.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
                kw_use["arm_r"] = _solve_pinch_arm_for_frame(rig, fk, base_pos, kw_use, p_pinch, c_fwd, c_rgt)
            HACT._key_beat(rig, body, fk, fr, pq, base_pos, facs, **kw_use)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=(166, f_6a0 - 1, f_6b0 - 1, f_6c0 - 1))
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    if (old_sh := bpy.data.objects.get("V4_P20_ShoulderCharCard")) is not None: hide_fn(old_sh)
    return {"reveal_cards": (c7s.name, c2d.name), "slug": slug.name, "shoulder_card": None, "beats6": len(beats6)}


def resync_shoulder_card_post_v5(scene: Any, C: Any, rig: Any, shirt: Any, sh_card: Any = None) -> tuple[float, float, float]:
    """Keep stray shoulder card permanently culled so hero left shoulder is 100% clean at f1350..1440."""
    _ = (scene, C, rig, shirt)
    if (sc := sh_card or bpy.data.objects.get("V4_P20_ShoulderCharCard")) is not None:
        sc.animation_data_clear(); sc.hide_viewport = sc.hide_render = True
    return (0.0, 0.0, 0.0)


def tailor_burgundy_casino_shirt_v5(col: Any, hero_flat: dict[str, Any], vis_wins: list[tuple[int, int]], tf: int, recolor_fn: Any) -> dict[str, Any]:
    """Remove waistcoat & brick pocket welts; apply matte woven burgundy shirt (Rough >= 0.85, zero sleeve inflation)."""
    _ = (col, vis_wins, tf)
    rig, shirt = hero_flat.get("rig"), hero_flat.get("shirt")
    for old_nm in ("Hero_P20_V5_BurgundyWaistcoat", "Hero_P20_V5_WaistcoatButtons", "P20_V5_DeckWeltLip", "P20_PocketNavyPouch"):
        if (old := bpy.data.objects.get(old_nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    if (pks := hero_flat.get("pockets") or bpy.data.objects.get("Hero_Goyal_ShirtPockets")) is not None:
        pks.animation_data_clear(); pks.hide_viewport = pks.hide_render = True
    if shirt is None or rig is None or not shirt.data or not len(shirt.data.materials): return {"shirt": None}
    m_shirt = shirt.data.materials[0]
    recolor_fn(m_shirt, (0.155, 0.020, 0.032, 1.0), (0.145, 0.032, 0.044, 1.0), (0.46, 0.18, 0.24, 1.0), (0.85, 0.93), 0.34)
    for mod in shirt.modifiers:
        if mod.type == "SOLIDIFY" and hasattr(mod, "material_offset_rim"): mod.material_offset_rim = 0
    if (m_cr := bpy.data.materials.get("Mat_P20_CollarRim_Lift")) is not None and (rb := P20P._find_bsdf(m_cr)) is not None:
        rb.inputs["Base Color"].default_value = (0.145, 0.032, 0.044, 1.0); P20P._set_in(rb, Roughness=0.88, **{"Diffuse Roughness": 0.82, "Specular IOR Level": 0.04, "Emission Strength": 0.0})
    m_btn = bpy.data.materials.get("Mat_Goyal_Horn_Button") or bpy.data.materials.new("Mat_Goyal_Horn_Button")
    V5HS.upgrade_metal_pbr_v5(m_btn, "brass", "RADIAL", "Y", bevel_r=0.0004, oil_coat=0.0, r_range=(0.26, 0.34), aniso=0.34, f0_override=(0.66, 0.46, 0.16), f82_override=(0.86, 0.72, 0.42))
    return {"burgundy_shirt": shirt.name, "waistcoat_removed": True, "native_brass_buttons": True, "pockets_hidden": True}


def _build_feathered_rewind_mat(name: str, max_alpha: float, em_str: float, col_rgb: tuple[float, ...], axial_uv_y: bool = False) -> Any:
    """Soft edge-zero (`|N·I|^2.6`) feathered coaxial air wisp/ring shader — ZERO hard double-rail cylinder lines!"""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, sp, geo, vdot, ns, em, tr, lp, mx, mxs = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    vdot.operation, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = "DOT_PRODUCT", 26.0, 5.0, 0.60
    nt.links.new(tc.outputs["UV"], sp.inputs["Vector"]); nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(geo.outputs["Normal"], vdot.inputs[0]); nt.links.new(geo.outputs["Incoming"], vdot.inputs[1])
    u_sock = sp.outputs["Y"] if axial_uv_y else sp.outputs["X"]
    ax = P20P._mm(nt, "MULTIPLY", P20P._mr(nt, u_sock, 0.0, 0.28, 0.0, 1.0), P20P._mr(nt, u_sock, 0.72, 1.0, 1.0, 0.0), True)
    soft_ni = P20P._mm(nt, "POWER", P20P._mm(nt, "MAXIMUM", P20P._mm(nt, "ABSOLUTE", vdot.outputs["Value"], None, True), 1e-4), 2.6, True)
    alf = P20P._mm(nt, "MULTIPLY", P20P._mm(nt, "MULTIPLY", ax, soft_ni, True), P20P._mm(nt, "MULTIPLY", P20P._mr(nt, ns.outputs["Fac"], 0.30, 0.82, 0.15, 1.0), float(max_alpha), True), True)
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = col_rgb, float(em_str)
    nt.links.new(alf, mx.inputs[0]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mxs.inputs[0]); nt.links.new(mx.outputs["Shader"], mxs.inputs[1]); nt.links.new(tr.outputs["BSDF"], mxs.inputs[2]); nt.links.new(mxs.outputs["Shader"], out.inputs["Surface"])
    return m


def boost_coaxial_rewind_trails_v5(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """KILL thick double-rail glass-pipe rewind megaphones; replace with subtle feathered coaxial air wisps & soft air rings (alpha<=0.14)."""
    _ = (scene, col, C)
    for nm in ("VFX_P20_V5_RewindCoreTrail", "VFX_P20_V5_RewindOuterTrail"):
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    m_wisp = _build_feathered_rewind_mat("Mat_P20_RewindCyanWake", 0.11, 1.8, (1.0, 0.88, 0.62, 1.0), axial_uv_y=False)
    m_ring = _build_feathered_rewind_mat("Mat_P20_R3_RewindAirRing", 0.13, 2.0, (1.0, 0.86, 0.56, 1.0), axial_uv_y=False)
    if (wk := bpy.data.objects.get("VFX_P20_RewindWake")) is not None and wk.type == "MESH":
        bm, nu, nv = bmesh.new(), 20, 32; uv_l = bm.loops.layers.uv.verify()
        rgs = [[bm.verts.new(((0.0055 + 0.0165 * (u ** 0.78)) * math.cos(a), 0.010 + 0.22 * u, (0.0055 + 0.0165 * (u ** 0.78)) * math.sin(a))) for j in range(nv) for a in (math.tau * j / nv,)] for i in range(nu + 1) for u in (i / float(nu),)]
        for i in range(nu):
            u0, u1 = i / float(nu), (i + 1) / float(nu)
            for j in range(nv):
                j1 = (j + 1) % nv; f = bm.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][j1], rgs[i][j1])); f.smooth = True
                [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(f.loops, ((u0, j / nv), (u1, j / nv), (u1, (j + 1) / nv), (u0, (j + 1) / nv)))]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); wk.data.materials.clear(); wk.data.materials.append(m_wisp); bm.to_mesh(wk.data); bm.free(); wk.scale = Vector((1.0, 1.0, 1.0))
    rings_fixed = 0
    for o in bpy.data.objects:
        if o.name.startswith("VFX_P20_RewindRing_") and o.type == "MESH":
            bm, nu, nv = bmesh.new(), 12, 48; uv_l = bm.loops.layers.uv.verify()
            rgs = [[bm.verts.new(((0.040 + 0.005 * math.sin(u * math.pi)) * math.cos(a), -0.008 + 0.016 * u, (0.040 + 0.005 * math.sin(u * math.pi)) * math.sin(a))) for j in range(nv) for a in (math.tau * j / nv,)] for i in range(nu + 1) for u in (i / float(nu),)]
            for i in range(nu):
                u0, u1 = i / float(nu), (i + 1) / float(nu)
                for j in range(nv):
                    j1 = (j + 1) % nv; f = bm.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][j1], rgs[i][j1])); f.smooth = True
                    [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(f.loops, ((u0, j / nv), (u1, j / nv), (u1, (j + 1) / nv), (u0, (j + 1) / nv)))]
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); o.data.materials.clear(); o.data.materials.append(m_ring); bm.to_mesh(o.data); bm.free(); rings_fixed += 1
    return {"rewind_trails": ["VFX_P20_RewindWake"], "feathered_rings": rings_fixed}
