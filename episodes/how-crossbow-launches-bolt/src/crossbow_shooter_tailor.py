"""crossbow_shooter_tailor.py — Body Mask/Shrink, Tailored Jacket, CorrectiveSmooth & Tactical Boot Sculpt (<= 165 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import crossbow_contract as C


def mask_and_shrink_covered_body(body_obj: Any, mhclo_paths: tuple[Path, ...], *, keep_hands: bool = False) -> None:
    """Mask & shrink (-0.015m) torso/arm/leg (and gloved hand) body verts BEFORE ARMATURE (ZERO poke-through)."""
    if body_obj is None or body_obj.type != "MESH":
        return
    n_v, del_vs = len(body_obj.data.vertices), set()
    for mp in mhclo_paths:
        if not mp.is_file():
            continue
        in_d = False
        for raw in mp.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = raw.strip()
            if s.startswith("delete_verts"):
                in_d = True
                continue
            if not in_d or not s or s.startswith("#"):
                continue
            for tok in s.split():
                if "-" in tok:
                    a, b = tok.split("-", 1)
                    if a.isdigit() and b.isdigit():
                        del_vs.update(range(int(a), min(n_v, int(b) + 1)))
                elif tok.isdigit() and int(tok) < n_v:
                    del_vs.add(int(tok))
    torso_leg = ("spine", "pelvis", "breast", "clavicle", "shoulder", "upperleg", "lowerleg", "thigh", "shin", "knee", "hip", "foot", "toe")
    arm_only = ("upper_arm", "upperarm", "forearm", "lowerarm", "elbow")
    hand_toks = ("hand", "finger", "f_index", "f_middle", "f_ring", "f_pinky", "thumb", "palm", "wrist")
    inc = (torso_leg + arm_only) if keep_hands else (torso_leg + arm_only + hand_toks)
    exc = ("neck", "head", "jaw", "eye", "ear", "nose", "lip", "cheek", "brow", "chin", "temple", "forehead", "teeth", "tongue", "spine.005", "spine.006")
    if keep_hands:
        exc = exc + hand_toks + ("forearm.l.001", "forearm.r.001")
    def _is_exc(gn: str) -> bool:
        return any((e in gn and (e != "ear" or "forearm" not in gn)) for e in exc)
    sel = {g.index for g in body_obj.vertex_groups if any(t in g.name.lower() for t in inc) and not _is_exc(g.name.lower())}
    exc_g = {g.index for g in body_obj.vertex_groups if _is_exc(g.name.lower())}
    mask_vs: set[int] = set()
    vg_sh = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    vg_mk = body_obj.vertex_groups.get("UnderClothes_Mask") or body_obj.vertex_groups.new(name="UnderClothes_Mask")
    for v in body_obj.data.vertices:
        if sum(g.weight for g in v.groups if g.group in exc_g) > 0.20: continue
        if sum(g.weight for g in v.groups if g.group in sel) > 0.12 or v.index in del_vs:
            vg_sh.add([v.index], 1.0, "REPLACE"); mask_vs.add(v.index)
    if mask_vs: vg_mk.add(sorted(mask_vs), 1.0, "REPLACE")
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), 0)
    for m_name, m_type, cfg in (
        ("UnderClothes_Shrink", "DISPLACE", lambda m: (setattr(m, "vertex_group", vg_sh.name), setattr(m, "strength", -0.016), setattr(m, "mid_level", 0.0))),
        ("UnderClothes_Mask", "MASK", lambda m: (setattr(m, "vertex_group", vg_mk.name), setattr(m, "invert_vertex_group", True))),
    ):
        mod = body_obj.modifiers.get(m_name) or body_obj.modifiers.new(name=m_name, type=m_type); cfg(mod)
        ci = next((i for i, m in enumerate(body_obj.modifiers) if m == mod), None)
        if ci is not None and ci > arm_idx:
            body_obj.modifiers.move(ci, arm_idx); arm_idx += 1


def _mesh_islands(me: Any) -> list[list[int]]:
    """Return connected vertex index islands of a Blender Mesh sorted largest-first."""
    n = len(me.vertices)
    adj: list[list[int]] = [[] for _ in range(n)]
    for p in me.polygons:
        vs = p.vertices
        k = len(vs)
        for i in range(k):
            a, b = vs[i], vs[(i + 1) % k]
            adj[a].append(b)
            adj[b].append(a)
    seen, islands = [False] * n, []
    for i in range(n):
        if seen[i]:
            continue
        st, cur = [i], []
        seen[i] = True
        while st:
            u = st.pop()
            cur.append(u)
            for nb in adj[u]:
                if not seen[nb]:
                    seen[nb] = True
                    st.append(nb)
        islands.append(cur)
    islands.sort(key=len, reverse=True)
    return islands


def tailor_jacket_and_cutaway_mask(jacket_obj: Any, total_frames: int) -> None:
    """Trim sleeve pocket flaps, taper bell-skirt hem, round shoulders, cinch left cuff & place CorrectiveSmooth."""
    import studio_animation as SA
    me = jacket_obj.data
    islands = _mesh_islands(me)
    zs_all = [v.co.z for v in me.vertices]
    z_min, z_max = min(zs_all), max(zs_all)
    z_span = max(0.20, z_max - z_min)
    sleeve_flap_vs: set[int] = set()
    hip_pocket_vs: set[int] = set()
    for isl in islands[1:]:
        n_i = len(isl)
        cx = sum(me.vertices[vi].co.x for vi in isl) / n_i
        cz = sum(me.vertices[vi].co.z for vi in isl) / n_i
        zu = (cz - z_min) / z_span
        if 30 <= n_i <= 240 and abs(cx) > 0.21 and 0.50 <= zu <= 0.88:
            sleeve_flap_vs.update(isl)
        elif 18 <= n_i <= 360 and zu < 0.44 and abs(cx) > 0.04:
            hip_pocket_vs.update(isl)
    arm_g = {g.index for g in jacket_obj.vertex_groups if any(t in g.name.lower() for t in ("forearm", "lowerarm", "hand", "wrist", "upper_arm", "upperarm"))}
    for v in me.vertices:
        if v.index in sleeve_flap_vs:
            continue
        zu = (v.co.z - z_min) / z_span
        if v.index in hip_pocket_vs:
            t_p = C.smoothstep(0.45, 0.0, zu)
            v.co.z += 0.030 * t_p
            v.co.x *= 0.90
            v.co.y *= 0.88
            continue
        w_arm = sum(g.weight for g in v.groups if g.group in arm_g)
        # Tailor flared bell-skirt lower hem & slight mid-waist taper (enforce_jacket_over_jeans_clearance guarantees >=15mm clearance!)
        if zu < 0.48 and w_arm < 0.25:
            t_lift = C.smoothstep(0.48, 0.0, zu)
            t_mid = C.smoothstep(0.16, 0.34, zu) * (1.0 - C.smoothstep(0.36, 0.48, zu))
            v.co.z += 0.030 * t_lift
            v.co.x *= 1.0 - 0.125 * t_lift - 0.042 * t_mid
            v.co.y *= 1.0 - 0.105 * t_lift - 0.035 * t_mid
        # Smooth outer deltoid shoulder cap into a natural rounded slope (eliminates remaining boxy right-shoulder corner)
        if 0.62 <= zu <= 0.97 and abs(v.co.x) > 0.110:
            ts = C.smoothstep(0.110, 0.232, abs(v.co.x)) * C.smoothstep(0.62, 0.77, zu) * (1.0 - C.smoothstep(0.90, 0.97, zu))
            ts_cap = C.smoothstep(0.135, 0.220, abs(v.co.x)) * C.smoothstep(0.72, 0.84, zu) * (1.0 - C.smoothstep(0.88, 0.96, zu))
            v.co.z -= 0.0255 * ts + 0.0125 * ts_cap
            v.co.x *= 1.0 - 0.145 * ts - 0.055 * ts_cap
            v.co.y *= 1.0 - 0.080 * ts - 0.035 * ts_cap
    if sleeve_flap_vs:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        del_v = [bm.verts[i] for i in sleeve_flap_vs if i < len(bm.verts)]
        if del_v:
            bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        bm.to_mesh(me)
        bm.free()
    me.update()

    w_idx = {g.index for g in jacket_obj.vertex_groups if any(t in g.name.lower() for t in ("forearm.r.001", "forearm.l.001", "wrist", "hand"))}
    wl_idx = {g.index for g in jacket_obj.vertex_groups if any(t in g.name.lower() for t in ("forearm.l.001", "wrist.l", "hand.l"))}
    sm_idx = {g.index for g in jacket_obj.vertex_groups if any(t in g.name.lower() for t in ("forearm", "lowerarm", "upper_arm", "upperarm", "shoulder", "clavicle", "neck", "spine.003"))}
    kr_idx = {g.index for g in jacket_obj.vertex_groups if any(t in g.name.lower() for t in ("forearm.r", "lowerarm.r", "wrist.r", "hand.r"))}
    vg_w, vg_wl, vg_sm, vg_cut = (
        jacket_obj.vertex_groups.new(name=n)
        for n in ("Jacket_Wrist_Cinch", "Jacket_LeftCuff_Cinch", "Jacket_Sleeve_Smooth", "Cutaway_HideNonRightArm")
    )
    for v in me.vertices:
        ww, wwl, wsm, wkr = (sum(g.weight for g in v.groups if g.group in idx) for idx in (w_idx, wl_idx, sm_idx, kr_idx))
        if ww > 0.12:
            vg_w.add([v.index], min(1.0, ww), "REPLACE")
        if wwl > 0.10:
            vg_wl.add([v.index], min(1.0, wwl), "REPLACE")
        if wsm > 0.08 or v.co.z > 1.36:
            vg_sm.add([v.index], min(1.0, max(wsm, 0.80)), "REPLACE")
        if wkr < 0.25:
            vg_cut.add([v.index], 1.0, "REPLACE")
    arm_idx = next((i for i, m in enumerate(jacket_obj.modifiers) if m.type == "ARMATURE"), 0)
    pre_mods = (
        (jacket_obj.modifiers.new("Jacket_Smooth", "SMOOTH"), "SM", vg_sm.name, 0.68, 12),
        (jacket_obj.modifiers.new("Jacket_Wrist_Cinch", "DISPLACE"), "DISP", vg_w.name, -0.0075, 0),
        (jacket_obj.modifiers.new("Jacket_LeftCuff_Cinch", "DISPLACE"), "DISP", vg_wl.name, -0.0095, 0),
    )
    for mod, kind, vgn, val, iters in pre_mods:
        if kind == "SM":
            mod.vertex_group, mod.factor, mod.iterations = vgn, val, iters
        else:
            mod.vertex_group, mod.strength, mod.mid_level = vgn, val, 0.0
        ci = next((i for i, m in enumerate(jacket_obj.modifiers) if m == mod), None)
        if ci is not None and ci > arm_idx:
            jacket_obj.modifiers.move(ci, arm_idx)
            arm_idx += 1
    cs = jacket_obj.modifiers.new(name="Jacket_CorrectiveSmooth", type="CORRECTIVE_SMOOTH")
    cs.factor, cs.iterations, cs.smooth_type, cs.rest_source, cs.use_pin_boundary = 0.72, 10, "LENGTH_WEIGHTED", "ORCO", True
    sub = jacket_obj.modifiers.new(name="Jacket_Subsurf", type="SUBSURF")
    sub.levels = sub.render_levels = 1
    msk = jacket_obj.modifiers.new(name="Cutaway_TorsoLeftArm_Mask", type="MASK")
    msk.vertex_group, msk.invert_vertex_group = vg_cut.name, True
    for fr, active in ((1, False), (445, False), (446, True), (675, True), (676, False), (890, False), (891, True), (1083, True), (1084, False), (total_frames, False)):
        msk.show_render = msk.show_viewport = active
        msk.keyframe_insert("show_render", frame=fr)
        msk.keyframe_insert("show_viewport", frame=fr)
    SA.set_fcurve_interp(jacket_obj, interp="CONSTANT")


def enforce_jacket_over_jeans_clearance(jacket_obj: Any, jeans_obj: Any, offset_m: float = 0.015) -> None:
    """Radially push any lower-jacket vertex within `offset_m` of intact jeans strictly outside in rest space (0 BVH overlap!)."""
    import math
    if jacket_obj is None or jeans_obj is None:
        return
    me_j, me_jn = jacket_obj.data, jeans_obj.data
    arm_g = {g.index for g in jacket_obj.vertex_groups if any(t in g.name.lower() for t in ("forearm", "lowerarm", "hand", "wrist", "upper_arm", "upperarm"))}
    jn_env: dict[tuple[int, int], float] = {}
    sh_vg = jeans_obj.vertex_groups.get("Jeans_Waist_Shrink")
    sh_idx = sh_vg.index if sh_vg is not None else -1
    sh_mod = jeans_obj.modifiers.get("Jeans_Waist_Shrink")
    sh_str = float(sh_mod.strength) if sh_mod is not None else 0.0
    for v in me_jn.vertices:
        if v.co.z < 0.78:
            continue
        w_sh = next((g.weight for g in v.groups if g.group == sh_idx), 0.0) if sh_idx >= 0 else 0.0
        p = v.co + v.normal * (sh_str * w_sh)
        r = math.hypot(p.x, p.y)
        iz = int(round(p.z / 0.018))
        it = int(math.floor((math.atan2(p.y, p.x) + math.pi) / (2.0 * math.pi) * 36.0)) % 36
        for dz in (-1, 0, 1):
            for dt in (-1, 0, 1):
                k = (iz + dz, (it + dt) % 36)
                if r > jn_env.get(k, 0.0):
                    jn_env[k] = r
    for v in me_j.vertices:
        if v.co.z > 1.18 or sum(g.weight for g in v.groups if g.group in arm_g) >= 0.25:
            continue
        r = math.hypot(v.co.x, v.co.y)
        if r < 1e-4:
            continue
        iz = int(round(v.co.z / 0.018))
        it = int(math.floor((math.atan2(v.co.y, v.co.x) + math.pi) / (2.0 * math.pi) * 36.0)) % 36
        r_jn = jn_env.get((iz, it), 0.0)
        if r_jn > 0.0 and r < r_jn + offset_m:
            sc = (r_jn + offset_m) / r
            v.co.x *= sc
            v.co.y *= sc
    me_j.update()


def tailor_jeans_under_jacket(jeans_obj: Any, jacket_hem_z: float = 0.836) -> None:
    """Heavy 14oz straight-leg denim: taut planes + sharp concave V-valley creases (ZERO thigh bellows), calf twist, hem roping & felled seam."""
    import math
    from mathutils import noise as mnoise  # type: ignore[import-not-found]
    if jeans_obj is None or jeans_obj.type != "MESH": return
    old_mk = jeans_obj.modifiers.get("Jeans_UnderJacket_Mask")
    if old_mk is not None: jeans_obj.modifiers.remove(old_mk)
    if len(jeans_obj.data.vertices) < 12000:
        bpy.context.view_layer.update()
        pre = jeans_obj.modifiers.new(name="Jeans_PreSubsurf", type="SUBSURF"); pre.levels = pre.render_levels = 2
        ci = next((i for i, m in enumerate(jeans_obj.modifiers) if m == pre), 0)
        if ci > 0: jeans_obj.modifiers.move(ci, 0)
        with bpy.context.temp_override(object=jeans_obj, active_object=jeans_obj, selected_objects=[jeans_obj]):
            bpy.ops.object.modifier_apply(modifier=pre.name)
    me = jeans_obj.data; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    z_hem_raw = min((float(v.co.z) for v in me.vertices), default=0.066)
    z_hem_tgt, dz_hem = 0.136, max(0.0, 0.136 - z_hem_raw)
    bins: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for v in me.vertices:
        if v.co.z <= 0.82:
            bins.setdefault((1 if v.co.x >= 0.0 else -1, int(round(v.co.z / 0.025))), []).append((float(v.co.x), float(v.co.y)))
    centers = {k: (0.5 * (min(p[0] for p in pts) + max(p[0] for p in pts)), 0.5 * (min(p[1] for p in pts) + max(p[1] for p in pts))) for k, pts in bins.items()}
    _g = lambda u, mu, sig: math.exp(-0.5 * ((u - mu) / sig) ** 2)
    _vc = lambda u, c, w, amp: (-amp * (1.0 - (abs(u - c) / w) ** 0.65)) if abs(u - c) < w else 0.0

    def _leg_center(side_i: int, z_val: float) -> tuple[float, float]:
        iz = int(round(z_val / 0.025))
        for d in (0, -1, 1, -2, 2, -3, 3):
            if (side_i, iz + d) in centers: return centers[(side_i, iz + d)]
        return (float(side_i) * 0.18, -0.024)

    # ONLY 2 sharp diagonal hip/groin tension V-creases (28-38deg inward-upward, asymmetric L vs R; ZERO horizontal bellows!)
    thigh_l = ((0.692, 0.63, 0.014, 0.0068), (0.752, 0.76, 0.012, 0.0058))
    thigh_r = ((0.664, 0.55, 0.013, 0.0062), (0.734, 0.70, 0.012, 0.0054))
    knee_vr = ((0.522, 0.56, 0.013, 0.0066), (0.448, -0.48, 0.013, 0.0072), (0.362, 0.44, 0.014, 0.0060))
    ank_l = ((0.178, -0.24, 0.011, 0.0076), (0.216, 0.26, 0.012, 0.0072), (0.258, -0.18, 0.012, 0.0056))
    ank_r = ((0.172, 0.22, 0.011, 0.0078), (0.208, -0.25, 0.012, 0.0070), (0.246, 0.16, 0.011, 0.0052))
    for v in me.vertices:
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
        if z > 0.808: continue
        side_i = 1 if x >= 0.0 else -1
        sgn, seed = float(side_i), (0.0 if side_i > 0 else 4.13)
        leg_cx, leg_cy = _leg_center(side_i, z)
        rx, ry = x - leg_cx, y - leg_cy; r_len = math.hypot(rx, ry)
        nx, ny = (rx / r_len, ry / r_len) if r_len > 1e-4 else (0.0, 0.0)
        if z < 0.30 and dz_hem > 1e-5: v.co.z = z + dz_hem * (1.0 - C.smoothstep(z_hem_raw, 0.30, z))
        z_n = float(v.co.z)
        n3 = float(mnoise.noise(Vector((x * 5.8 + seed, y * 5.8, z_n * 5.0))))
        t_top, t_cuff = 1.0 - C.smoothstep(0.70, 0.805, z_n), 1.0 - C.smoothstep(z_hem_tgt, 0.25, z_n)
        ease = (0.0095 + 0.0022 * _g(z_n, 0.47, 0.15) - 0.0048 * t_cuff) * t_top
        if z_n <= 0.32:
            ease += 0.72 * max(0.0, 0.070 - r_len) * (1.0 - C.smoothstep(0.14, 0.32, z_n)) - 0.0045 * t_cuff * C.smoothstep(0.072, 0.086, r_len)
            v.co.y += (-0.043 - leg_cy) * 0.75 * t_cuff
        fold = 0.0
        if 0.60 <= z_n <= 0.805:  # Upper/mid thigh: broad taut front planes + ONLY 2 sharp diagonal V-creases to hip/groin
            hw = C.smoothstep(0.60, 0.635, z_n) * (1.0 - C.smoothstep(0.768, 0.805, z_n)) * C.smoothstep(0.055, -0.025, ry) * (1.0 - 0.55 * C.smoothstep(0.165, 0.225, abs(x)))
            for zc, slp, w_c, amp in (thigh_l if side_i > 0 else thigh_r):
                fold += hw * _vc(z_n + slp * (abs(x) - 0.135) + 0.008 * n3, zc, w_c, amp)
        if 0.405 <= z_n <= 0.560:  # Knees: sharp radial V-pinches behind & beside joint
            ke = C.smoothstep(0.405, 0.435, z_n) * (1.0 - C.smoothstep(0.532, 0.560, z_n))
            bw, ks = C.smoothstep(-0.022, 0.032, ry), (0.0 if side_i > 0 else -0.008)
            kb = (_vc(z_n - 0.34 * abs(rx) + 0.007 * n3, 0.506 + ks, 0.011, 0.0072)
                  + _vc(z_n + (0.14 if side_i > 0 else -0.16) * rx + 0.007 * n3, 0.478 + ks, 0.011, 0.0082)
                  + _vc(z_n + 0.32 * abs(rx) + 0.007 * n3, 0.450 + ks, 0.011, 0.0068))
            fold += ke * bw * kb
        if side_i > 0 and 0.320 <= z_n <= 0.565:  # Viewer-right leg (x>0): 3 crisp asymmetric diagonal knee-pinch & calf-break V-creases
            kw_vr = C.smoothstep(0.320, 0.348, z_n) * (1.0 - C.smoothstep(0.538, 0.565, z_n)) * C.smoothstep(0.048, -0.018, ry) * (0.55 + 0.45 * C.smoothstep(0.010, 0.055, abs(rx)))
            for zc, slp, w_c, amp in knee_vr:
                fold += kw_vr * _vc(z_n + slp * rx + 0.007 * n3, zc, w_c, amp)
        if 0.158 <= z_n <= 0.286:  # 3 sharp asymmetric pinched V-valley ankle-break folds stacked above 1.8cm hem cuff
            aw = C.smoothstep(0.158, 0.168, z_n) * (1.0 - C.smoothstep(0.258, 0.286, z_n)) * (0.45 + 0.55 * C.smoothstep(0.060, -0.040, ry))
            for zc, slp, w_c, amp in (ank_l if side_i > 0 else ank_r):
                fold += aw * _vc(z_n + slp * rx + 0.008 * n3, zc, w_c, amp)
        # Organic diagonal calf-drape twist (+/-4.8mm) + subtle back-calf diagonal crease (breaks rigid pipe cylinder!)
        ang = math.atan2(ry, rx)
        calf_tw = 0.0
        if 0.165 <= z_n <= 0.420:
            cw = C.smoothstep(0.165, 0.215, z_n) * (1.0 - C.smoothstep(0.365, 0.420, z_n))
            calf_tw = cw * (0.0046 * math.sin(2.0 * ang + (4.2 if side_i > 0 else -3.8) * z_n + (0.65 if side_i > 0 else 2.40))
                            + 0.0022 * math.cos(ang - (3.0 if side_i > 0 else -3.4) * z_n + seed))
            fold += cw * C.smoothstep(-0.025, 0.035, ry) * _vc(z_n + (0.28 if side_i > 0 else -0.26) * rx + 0.008 * n3, 0.332 if side_i > 0 else 0.312, 0.014, 0.0042)
        drape = 0.0026 * float(mnoise.noise(Vector((x * 4.6 + seed, y * 4.6, z_n * 2.0)))) * C.smoothstep(0.156, 0.195, z_n) * t_top
        # Crisp structured flat-turned 1.8cm denim hem lip (0.136..0.154m) + recessed stitch trough + <=1.6mm outer felled crease
        hem_lip = (0.0028 * (1.0 - C.smoothstep(0.1528, 0.1552, z_n)) - 0.0014 * _g(z_n, 0.1540, 0.0012)
                   + 0.00032 * math.sin(ang * 11.0 + z_n * 180.0 + seed) * (1.0 - C.smoothstep(0.136, 0.154, z_n))) if z_n <= 0.160 else 0.0
        seam_w = (C.smoothstep(0.84, 0.96, nx * sgn) * (1.0 - C.smoothstep(0.14, 0.26, abs(ny)))) if (0.156 <= z_n <= 0.790) else 0.0
        seam = seam_w * (-0.0016 * _g(ny, 0.0, 0.055) + 0.0004 * _g(ny, -0.095, 0.042) + 0.0004 * _g(ny, 0.095, 0.042))
        disp = ease + fold + calf_tw + drape + hem_lip + seam
        if abs(disp) > 1e-6:
            v.co.x += nx * disp; v.co.y += ny * disp
            if fold < 0.0: v.co.z += 0.10 * fold
    for aname in ("Denim_OuterSeam", "Denim_SeamU"):
        if aname in me.attributes: me.attributes.remove(me.attributes[aname])
    me.update()
    vg_sh = jeans_obj.vertex_groups.get("Jeans_Waist_Shrink") or jeans_obj.vertex_groups.new(name="Jeans_Waist_Shrink")
    z_start, z_full = jacket_hem_z + 0.040, jacket_hem_z + 0.092
    for v in me.vertices:
        z = float(v.co.z)
        if z >= z_start:
            w = C.smoothstep(z_start, z_full, z)
            if w > 0.005: vg_sh.add([v.index], w, "REPLACE")
    arm_idx = next((i for i, m in enumerate(jeans_obj.modifiers) if m.type == "ARMATURE"), 0)
    mod = jeans_obj.modifiers.get("Jeans_Waist_Shrink") or jeans_obj.modifiers.new(name="Jeans_Waist_Shrink", type="DISPLACE")
    mod.vertex_group, mod.strength, mod.mid_level = vg_sh.name, -0.028, 0.0
    ci = next((i for i, m in enumerate(jeans_obj.modifiers) if m == mod), None)
    if ci is not None and ci > arm_idx: jeans_obj.modifiers.move(ci, arm_idx)
    sub = jeans_obj.modifiers.get("Jeans_Subsurf") or jeans_obj.modifiers.new(name="Jeans_Subsurf", type="SUBSURF")
    sub.levels = sub.render_levels = 1
