"""p18_v5q4_can11_cnc.py — S3-18 V5Q4 Zero-Zipper CNC Can #11, Crisp Trapped Bullet & Opaque X-Ray Metallic Petals (<=230L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p18_v5_soda_vfx as V5SD, studio_animation as SA  # noqa: E402


def build_xray_metallic_breach_petals(col: Any, row_root: Any, walls_o: Any, C: Any, vis4: tuple[int, int], tf: int) -> int:
    """Opaque brushed-metallic torn aluminum breach petals curling cleanly in front of recessed X-ray cola (0 plastic V-fins!)."""
    nm = "Hero_P18_XRay_BreachPetals"
    if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    m_red = bpy.data.materials.get("Mat_P18_XRay_Red") or (walls_o.data.materials[0] if walls_o and len(walls_o.data.materials) else None)
    m_sil = bpy.data.materials.get("Mat_P18_XRay_Silver") or (walls_o.data.materials[1] if walls_o and len(walls_o.data.materials) > 1 else m_red)
    if m_sil is None: return 0
    r, zl = float(C.CAN_RAD), float(C.Z_LINE)
    wall_ys = [(f"PetalEnt_{i:02d}", float(C.can_center_y(i)) - r, i) for i in range(11)] + [(f"PetalExt_{i:02d}", float(C.can_center_y(i)) + r, i + 20) for i in range(10)]
    active_walls = []
    for kn, yw, sd in wall_ys:
        f_hit = next((fr for fr in range(vis4[0], vis4[1] + 1) if float(C.bullet_pos_at(float(fr))[1]) >= yw + 0.0012), vis4[1] + 5)
        if f_hit <= vis4[1]: active_walls.append((kn, yw, sd, f_hit))
    if not active_walls: return 0
    bm = bmesh.new(); groups: list[tuple[str, int, list[tuple[Any, Vector]]]] = []
    for kn, yw, sd, f_hit in active_walls:
        rng = random.Random(18954 + sd); g_verts: list[tuple[Any, Vector]] = []
        for kp in range(8):
            sgn, slot = (1.0 if (kp % 2 == 0) else -1.0), kp // 2
            z_off = sgn * (0.0046 + 0.0015 * slot + rng.uniform(-0.0004, 0.0005))
            x_hide = -0.0006 - 0.0004 * (slot / 3.0)
            x_base = 0.0009 - 0.0022 * (slot / 3.0) + rng.uniform(-0.0002, 0.0002)
            ln, w0, th = rng.uniform(0.0072, 0.0124) * (1.0 - 0.14 * slot), rng.uniform(0.0022, 0.0034), 0.00065
            curl_z, curl_x = sgn * rng.uniform(0.0042, 0.0076), rng.uniform(0.0007, 0.0018)
            rgs_f, rgs_b = [], []
            for iu in range(5):
                u = iu / 4.0; ww = w0 * (1.0 - 0.74 * (u ** 1.25))
                b_pt = Vector((x_hide, yw, zl + z_off))
                t_pt = Vector((x_base + curl_x * (u ** 0.9) - 0.0005 * (u ** 2.0), yw + 0.0006 + ln * (u ** 0.95), zl + z_off + curl_z * (u ** 1.15) + 0.0008 * math.sin(6.0 * u + kp)))
                row_f, row_b = [], []
                for s_w in (-1.0, 0.0, 1.0):
                    off_w = Vector((s_w * ww * 0.45, 0.0, s_w * ww * 0.35 * (1.0 if slot % 2 == 0 else -1.0)))
                    vf = bm.verts.new(b_pt + off_w * 0.02); vb = bm.verts.new(b_pt + off_w * 0.02 - Vector((th * 0.02, 0.0, 0.0)))
                    g_verts.append((vf, t_pt + off_w)); g_verts.append((vb, t_pt + off_w - Vector((th, 0.0, 0.0))))
                    row_f.append(vf); row_b.append(vb)
                rgs_f.append(row_f); rgs_b.append(row_b)
            for iu in range(4):
                for s in range(2):
                    bm.faces.new((rgs_f[iu][s], rgs_f[iu][s + 1], rgs_f[iu + 1][s + 1], rgs_f[iu + 1][s])).material_index = 1
                    bm.faces.new((rgs_b[iu][s + 1], rgs_b[iu][s], rgs_b[iu + 1][s], rgs_b[iu + 1][s + 1])).material_index = 0
                bm.faces.new((rgs_f[iu][0], rgs_f[iu + 1][0], rgs_b[iu + 1][0], rgs_b[iu][0])).material_index = 1
                bm.faces.new((rgs_f[iu][2], rgs_b[iu][2], rgs_b[iu + 1][2], rgs_f[iu + 1][2])).material_index = 1
            for s in range(2): bm.faces.new((rgs_f[-1][s], rgs_f[-1][s + 1], rgs_b[-1][s + 1], rgs_b[-1][s])).material_index = 1
        groups.append((kn, f_hit, g_verts))
    bm.verts.index_update()
    idx_groups = [(kn, f_hit, [(v.index, tgt) for v, tgt in gv]) for kn, f_hit, gv in groups]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces: f.smooth = True
    bm.normal_update(); me = bpy.data.meshes.new(f"Mesh_{nm}")
    me.materials.append(m_red); me.materials.append(m_sil); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(nm, me); ob.parent, ob.visible_shadow = row_root, False
    if hasattr(ob, "cycles") and hasattr(ob.cycles, "use_motion_blur"): ob.cycles.use_motion_blur = False
    col.objects.link(ob); ob.shape_key_add(name="Basis", from_mix=False)
    for kn, f_hit, ivs in idx_groups:
        sk = ob.shape_key_add(name=kn, from_mix=False)
        for vi, tgt_co in ivs:
            if vi < len(sk.data): sk.data[vi].co = tgt_co
        for fr in sorted({vis4[0], max(vis4[0], f_hit - 1), min(vis4[1], f_hit + 4), vis4[1]}):
            sk.value = SA.smoothstep(float(f_hit - 1), float(f_hit + 4), float(fr)); sk.keyframe_insert("value", frame=fr)
    if me.shape_keys: SA.set_fcurve_interp(me.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(ob, [vis4], total_frames=tf)
    return len(idx_groups)


def rebuild_can11_cnc_cutaway(xray: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Can #11: Zero-zipper explicitly-chamfered CNC wall, >=4.2mm cola clearance, glare-free label & crisp trapped bullet."""
    shell_o = xray.get("can11_shell") or bpy.data.objects.get("Hero_P18_Can11_CutawayShell")
    soda_o = xray.get("can11_soda") or bpy.data.objects.get("Hero_P18_Can11_SodaInterior")
    if shell_o is None or shell_o.type != "MESH": return {"rebuilt": False}
    for o in (shell_o, soda_o):
        if o is not None and (m := o.modifiers.get("V42_SmoothBulge")) is not None: o.modifiers.remove(m)
    r, h, zl_l, wt, n_seg = float(C.CAN_RAD), float(C.CAN_HEIGHT), float(C.Z_LINE) - float(C.Z_TABLE_TOP), 0.0016, 96
    z_win0, z_win1 = 0.0115, 0.0790
    m_src = bpy.data.materials.get("P18_Can12_Held_Lacquer_6B") or bpy.data.materials.get("P18_Can_Body_Lacquer")
    m_red = m_src.copy() if m_src is not None else shell_o.data.materials[0]
    m_red.name = "Mat_V5Q2_Can11_CNCLacquer"
    if m_red.use_nodes and m_red.node_tree:
        nt_r = m_red.node_tree
        if (bs_r := next((nd for nd in nt_r.nodes if nd.type == "BSDF_PRINCIPLED"), None)) is not None:
            for sk_n, val in (("Coat Roughness", 0.22), ("Roughness", 0.28), ("Coat Weight", 0.32)):
                if (sk := bs_r.inputs.get(sk_n)) is not None: V5SD._cl(nt_r, sk); sk.default_value = float(val)
    m_sil = bpy.data.materials.get("P18_Can_Raw_Aluminum") or shell_o.data.materials[1]
    m_in = bpy.data.materials.get("Mat_P18_Can11_InnerDarkAlum") or shell_o.data.materials[2]
    bm = bmesh.new(); uv_lay = bm.loops.layers.uv.verify()
    bot_p = [(0.0072, 0.0155, 1), (0.0018, 0.0238, 1), (0.0000, 0.0256, 1), (0.0012, 0.0278, 1), (0.0064, 0.0316, 0), (0.0092, r, 0), (z_win0, r, 0)]
    top_p = [(z_win1, r, 0), (0.0880, r, 0), (0.0970, r, 0), (h - 0.0165, r, 0), (h - 0.0125, r * 0.965, 0), (h - 0.0082, r * 0.900, 0), (h - 0.0044, r * 0.822, 1), (h - 0.0020, r * 0.818, 1), (h - 0.0004, r * 0.842, 1), (h, r * 0.815, 1), (h - 0.0025, r * 0.775, 1), (h - 0.0048, r * 0.760, 1)]
    def _lathe_360(prof: list[tuple[float, float, int]], cap_bot: bool, cap_top: bool) -> list[list[Any]]:
        rs = [[bm.verts.new((rr * math.cos(math.tau * k / n_seg), rr * math.sin(math.tau * k / n_seg), z)) for k in range(n_seg)] for z, rr, _ in prof]
        for i in range(len(rs) - 1):
            for k in range(n_seg):
                f = bm.faces.new((rs[i][k], rs[i][(k + 1) % n_seg], rs[i + 1][(k + 1) % n_seg], rs[i + 1][k])); f.smooth, f.material_index = True, prof[i + 1][2]
        if cap_bot:
            c0 = bm.verts.new((0.0, 0.0, 0.0076))
            for k in range(n_seg): f = bm.faces.new((c0, rs[0][(k + 1) % n_seg], rs[0][k])); f.smooth, f.material_index = True, 1
        if cap_top:
            c1 = bm.verts.new((0.0, 0.0, h - 0.0046))
            for k in range(n_seg): f = bm.faces.new((c1, rs[-1][k], rs[-1][(k + 1) % n_seg])); f.smooth, f.material_index = True, 1
        return rs
    rb_360 = _lathe_360(bot_p, True, False); rt_360 = _lathe_360(top_p, False, True)
    for z_l, r_out_ring, up_n in ((z_win0, rb_360[-1], True), (z_win1, rt_360[0], False)):
        ri = [bm.verts.new(((r - wt) * math.cos(math.tau * k / n_seg), (r - wt) * math.sin(math.tau * k / n_seg), z_l)) for k in range(n_seg)]
        c_in = bm.verts.new((0.0, 0.0, z_l))
        for k in range(n_seg):
            k1 = (k + 1) % n_seg
            q = (r_out_ring[k], r_out_ring[k1], ri[k1], ri[k]); bm.faces.new(q if up_n else q[::-1]).material_index = 1
            t = (c_in, ri[k], ri[k1]); bm.faces.new(t if up_n else t[::-1]).material_index = 2
    # Explicitly chamfered single-piece CNC U-wall (0 horizontal-rung bevels -> 0 zipper Z-fighting!)
    nz_m, ns_m, ch, r_in = 28, 64, 0.00030, r - wt
    da_o, da_i = math.asin(min(0.5, ch / r)), math.asin(min(0.5, ch / r_in))
    loop_pts: list[tuple[float, float, int, bool]] = [(r * math.cos(a), r * math.sin(a), 0, True) for s in range(ns_m + 1) for a in (SA.lerp(0.5 * math.pi + da_o, 1.5 * math.pi - da_o, s / float(ns_m)),)]
    loop_pts.extend(((0.0, -(r - ch), 1, False), (0.0, -(r_in + ch), 1, False)))
    loop_pts.extend([(r_in * math.cos(a), r_in * math.sin(a), 2, True) for s in range(ns_m + 1) for a in (SA.lerp(1.5 * math.pi - da_i, 0.5 * math.pi + da_i, s / float(ns_m)),)])
    loop_pts.extend(((0.0, r_in + ch, 1, False), (0.0, r - ch, 1, False)))
    n_lp = len(loop_pts); zs_m = [SA.lerp(z_win0, z_win1, j / float(nz_m)) for j in range(nz_m + 1)]
    rings = [[bm.verts.new((px, py, z)) for px, py, _, _ in loop_pts] for z in zs_m]
    for iz in range(nz_m):
        for j in range(n_lp):
            j1 = (j + 1) % n_lp; f = bm.faces.new((rings[iz][j], rings[iz][j1], rings[iz + 1][j1], rings[iz + 1][j]))
            m0, s0, m1, s1 = loop_pts[j][2], loop_pts[j][3], loop_pts[j1][2], loop_pts[j1][3]
            f.material_index, f.smooth = (1 if (m0 == 1 or m1 == 1) else m0), bool(s0 and s1)
    import p18_soda_cans as _SCANS  # noqa: PLC0415
    _SCANS._add_pull_tab(bm, 1); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    inv_h, u_shift = 1.0 / (0.114 - 0.011), (1060.0 / 2048.0) - (math.radians(-15.0) / math.tau)
    for f in bm.faces:
        us = [((math.atan2(l.vert.co.y, l.vert.co.x) / math.tau) + u_shift) % 1.0 for l in f.loops]; wrap = (max(us) - min(us)) > 0.5
        for l, u in zip(f.loops, us): l[uv_lay].uv = (u + 1.0 if (wrap and u < 0.5) else u, max(0.08, min(0.96, (float(l.vert.co.z) - 0.011) * inv_h)))
    bm.normal_update(); me = shell_o.data; shell_o.shape_key_clear()
    for si, m in enumerate((m_red, m_sil, m_in)):
        if si < len(me.materials): me.materials[si] = m
        else: me.materials.append(m)
    bm.to_mesh(me); bm.free(); me.update(); shell_o.shape_key_add(name="Basis", from_mix=False)
    sk_dent, sk_ent = shell_o.shape_key_add(name="Rear_Dent", from_mix=False), shell_o.shape_key_add(name="Front_Entry", from_mix=False)
    for idx_v, v in enumerate(me.vertices):
        if z_win0 + 0.0005 < float(v.co.z) < z_win1 - 0.0005:
            if float(v.co.y) > r * 0.45:
                y_w = SA.smoothstep(r * 0.45, r * 0.85, float(v.co.y)); dm = math.exp(-((math.hypot(v.co.x, v.co.z - zl_l) / 0.0148) ** 2)) * y_w
                sk_dent.data[idx_v].co = Vector((v.co.x, v.co.y + 0.0092 * dm, v.co.z + (v.co.z - zl_l) * 0.06 * dm))
            if float(v.co.y) < -r * 0.50:
                y_w = SA.smoothstep(-r * 0.50, -r * 0.85, float(v.co.y)); dz = float(v.co.z) - zl_l; w = math.exp(-((math.hypot(v.co.x, dz) / 0.0125) ** 2)) * y_w
                sk_ent.data[idx_v].co = Vector((v.co.x - 0.0018 * w, v.co.y + 0.0102 * w, v.co.z + (1.0 if dz >= 0.0 else -1.0) * 0.0054 * w))
    vis5 = (int(C.BEATS["5_CAN11_DEAD_STOP"][0]), int(C.BEATS["5_CAN11_DEAD_STOP"][1]))
    f_ent, f_stp, f_drp = int(C.EV["can11_entry"]), int(C.EV["bullet_stop"]), int(C.EV["bullet_drop_floor"])
    for sk, keys in ((sk_ent, ((vis5[0], 0.0), (f_ent - 5, 0.0), (f_ent, 0.88), (f_ent + 6, 1.0), (vis5[1], 1.0))), (sk_dent, ((vis5[0], 0.0), (f_stp - 18, 0.0), (f_stp - 6, 0.45), (f_stp, 1.0), (vis5[1], 1.0)))):
        for fr, val in keys: sk.value = float(val); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(me.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    # Watertight D-cylinder cola >= 4.2mm radial clearance from r_in, strictly x <= -0.0034, flush lower floor z_win0+0.6mm!
    r_soda, x_cut = r_in - 0.0042, -0.0034
    if soda_o is not None and soda_o.type == "MESH" and soda_o.data:
        bm_s = bmesh.new(); z_lo_s, z_hi_s, ny, nz = z_win0 + 0.0006, z_win1 - 0.0048, 36, 24
        half_y = math.sqrt(max(1e-6, r_soda * r_soda - x_cut * x_cut))
        a_lo, a_hi = math.atan2(-half_y, x_cut) + math.tau, math.atan2(half_y, x_cut)
        fr_g = [[bm_s.verts.new((x_cut, SA.lerp(-half_y, half_y, iy / float(ny)), SA.lerp(z_lo_s, z_hi_s, iz / float(nz)))) for iy in range(ny + 1)] for iz in range(nz + 1)]
        bk_g = [[fr_g[iz][0]] + [bm_s.verts.new((r_soda * math.cos(a), r_soda * math.sin(a), SA.lerp(z_lo_s, z_hi_s, iz / float(nz)))) for iy in range(1, ny) for a in (SA.lerp(a_lo, a_hi, iy / float(ny)),)] + [fr_g[iz][ny]] for iz in range(nz + 1)]
        for iz in range(nz):
            for iy in range(ny):
                bm_s.faces.new((fr_g[iz][iy], fr_g[iz][iy + 1], fr_g[iz + 1][iy + 1], fr_g[iz + 1][iy]))
                bm_s.faces.new((bk_g[iz][iy + 1], bk_g[iz][iy], bk_g[iz + 1][iy], bk_g[iz + 1][iy + 1]))
        for iy in range(ny):
            z_w = 0.0010 * math.sin(iy * 0.85); fr_g[nz][iy].co.z += z_w
            if 0 < iy < ny: bk_g[nz][iy].co.z += z_w * 0.6
            if iy == 0: bm_s.faces.new((fr_g[nz][0], fr_g[nz][1], bk_g[nz][1])); bm_s.faces.new((fr_g[0][0], bk_g[0][1], fr_g[0][1]))
            elif iy == ny - 1: bm_s.faces.new((fr_g[nz][iy], fr_g[nz][ny], bk_g[nz][iy])); bm_s.faces.new((bk_g[0][iy], fr_g[0][ny], fr_g[0][iy]))
            else: bm_s.faces.new((fr_g[nz][iy], fr_g[nz][iy + 1], bk_g[nz][iy + 1], bk_g[nz][iy])); bm_s.faces.new((bk_g[0][iy], bk_g[0][iy + 1], fr_g[0][iy + 1], fr_g[0][iy]))
        bmesh.ops.recalc_face_normals(bm_s, faces=list(bm_s.faces))
        for f in bm_s.faces: f.smooth = True
        bm_s.normal_update(); ms = soda_o.data; soda_o.shape_key_clear(); bm_s.to_mesh(ms); bm_s.free(); ms.update()
        soda_o.shape_key_add(name="Basis", from_mix=False)
        sk_sl, sk_se = soda_o.shape_key_add(name="Impact_Slosh", from_mix=False), soda_o.shape_key_add(name="Entry_Clear", from_mix=False)
        for i, v in enumerate(ms.vertices):
            sk_sl.data[i].co = Vector((v.co.x, v.co.y, v.co.z + 0.0018 * SA.smoothstep(z_hi_s - 0.012, z_hi_s, float(v.co.z)) * math.sin(float(v.co.y) * 85.0)))
            if float(v.co.y) < -r_soda * 0.30:
                yw = SA.smoothstep(-r_soda * 0.30, -r_soda * 0.85, float(v.co.y)); dz = float(v.co.z) - zl_l; w = math.exp(-((math.hypot(v.co.x, dz) / 0.0155) ** 2)) * yw
                sk_se.data[i].co = Vector((v.co.x, v.co.y + 0.0120 * w, v.co.z))
        for fr, val in ((vis5[0], 0.0), (f_stp, 1.0), (f_drp, 0.55), (vis5[1], 0.25)): sk_sl.value = float(val); sk_sl.keyframe_insert("value", frame=fr)
        for fr, val in ((vis5[0], 0.0), (f_ent - 5, 0.0), (f_ent, 0.88), (f_ent + 6, 1.0), (vis5[1], 1.0)): sk_se.value = float(val); sk_se.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(ms.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    if (cb := bpy.data.objects.get("Hero_P18_Can11_CO2Bubbles")) is not None and cb.type == "MESH" and cb.data:
        sc_r, z_lo_b, z_hi_b = (r_soda - 0.0015) / max(1e-4, r - 0.0022), z_win0 + 0.002, z_win1 - 0.004
        def _clamp_b(verts: Any) -> None:
            for v in verts:
                v.co.x = min(x_cut - 0.0008, float(v.co.x) * sc_r); v.co.y *= sc_r
                v.co.z = z_lo_b + max(0.0, min(1.0, (float(v.co.z) - 0.010) / 0.095)) * (z_hi_b - z_lo_b)
        _clamp_b(cb.data.vertices)
        if cb.data.shape_keys:
            for kb in cb.data.shape_keys.key_blocks: _clamp_b(kb.data)
        cb.data.update()
    if (wk := bpy.data.objects.get("VFX_P18_Can11_CavWake")) is not None and wk.type == "MESH" and wk.data:
        for v in wk.data.vertices:
            if float(v.co.y) > 0.016: v.co.y = 0.016
            if float(v.co.x) > -0.0015: v.co.x = -0.0015
        wk.data.update()
    targs = [o for o in (bpy.data.objects.get("Hero_P18_Bullet"), bpy.data.objects.get("VFX_P18_BulletTrackRoot")) if isinstance(o, bpy.types.Object)]
    for fr in range(f_ent, vis5[1] + 1):
        bx, by, bz = C.bullet_pos_at(float(fr))
        dy = (0.0112 * SA.smoothstep(float(f_ent + 2), float(f_stp), float(fr))) if fr <= f_stp else (0.0112 * (1.0 - SA.smoothstep(float(f_stp), float(f_drp - 8), float(fr))))
        dx = 0.0024 * SA.smoothstep(float(f_ent), float(f_stp - 14), float(fr))
        for o in targs: o.location = Vector((bx + dx, by + dy, bz)); o.keyframe_insert("location", frame=fr)
    if targs:
        SA.set_fcurve_interp(targs, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(targs, "CONSTANT", frames=[1, max(1, int(C.EV["shot2_fire"]) - 1), vis5[1]])
    return {"rebuilt": True, "verts": len(me.vertices), "r_shell_in_mm": round(r_in * 1000.0, 2), "r_soda_mm": round(r_soda * 1000.0, 2), "radial_clear_mm": round((r_in - r_soda) * 1000.0, 2)}
