"""v36_stack_and_stop.py — V37 Crisp 6-Bundle Stacking + Visceral 1.50x Bullet Mushroom/44-Ribbon Snare/Luminous Lint (<= 350 lines)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import v27_contract as C27, v35_contract as C  # noqa: E402

_DX_STACK = C.STACK_X0 - C27.STACK_X0
_IMP, _STOP = int(C.EV["front_impact"]), int(C.EV["bullet_dead_stop"])
_HW, _HH, _L, _DOME_PEAK, _DOME_R = C.BILL_HALF_W, C.BILL_HALF_H, C.STACK_LEN_X, 0.0185, 0.0240
_PKT_THICK, _PKT_GAP = _L / 6.0, 0.0040
_PKT_STAGE_X0_W, _PKT_MAX_X_P1 = 0.2770, 0.2888
_SNARE_X_ORI_L, _SNARE_LOCAL_X_CAP = C27.STACK_X1 - 0.0155, 0.0225  # Guarantees world max_X <= 0.3045m (<= 0.3115m)

def _tf() -> int: return int(C.TOTAL_FRAMES)
def _end() -> int: return int(C.EV["loop_whip_start"]) - 1
def _clr(*idbs: Any) -> None:
    for idb in idbs:
        if idb is not None and getattr(idb, "animation_data", None) is not None: idb.animation_data_clear()
def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for attr, val in vals.items(): setattr(obj, attr, val); obj.keyframe_insert(attr, frame=fr)
def _box_ox(rx: float, ry: float, rz: float, hx: float, hy: float, hz: float) -> float:
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    return hx * abs(cy * cz) + hy * abs(sx * sy * cz - cx * sz) + hz * abs(cx * sy * cz + sx * sz)
def _ease_out_back(u: float, s: float = 1.15) -> float:
    t = C.clamp(u, 0.0, 1.0) - 1.0; return 1.0 + (s + 1.0) * (t ** 3) + s * (t ** 2)
def _finish_mesh(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mat_list:
        if m is not None: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def _uv_grid(bm: Any, uv_l: Any, p00: tuple[float, float, float], pu: tuple[float, float, float],
             pv: tuple[float, float, float], nu: int, nv: int, mi: int, uv_fn: Any, smooth: bool = True) -> None:
    g = [[bm.verts.new((p00[0] + (iu / nu) * pu[0] + (iv / nv) * pv[0], p00[1] + (iu / nu) * pu[1] + (iv / nv) * pv[1],
                        p00[2] + (iu / nu) * pu[2] + (iv / nv) * pv[2])) for iv in range(nv + 1)] for iu in range(nu + 1)]
    for iu in range(nu):
        for iv in range(nv):
            f = bm.faces.new((g[iu][iv], g[iu + 1][iv], g[iu + 1][iv + 1], g[iu][iv + 1])); f.material_index, f.smooth = mi, smooth
            for lp in f.loops: lp[uv_l].uv = uv_fn(lp.vert.co)

def _build_bundle_mesh(name: str, idx: int, mats: dict[str, Any], col: Any, parent: Any) -> bpy.types.Object:
    """Crisp 100-bill currency packet (0.0220m x 0.1560m x 0.0663m) w/ micro-chamfered rims & exact bill/edge UVs."""
    hx, ch, u0, u1 = 0.5 * _PKT_THICK, 0.00032, (5 - idx) / 6.0, (6 - idx) / 6.0
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    ux = lambda x: C.lerp(u0, u1, (x + hx) / _PKT_THICK)
    for p00, pu, pv, nu, nv, mi, fn in (
        ((-hx, _HW - ch, -_HH + ch), (0, -2 * (_HW - ch), 0), (0, 0, 2 * (_HH - ch)), 2, 2, 0, lambda c: (1.0 - (c.y + _HW) / (2 * _HW), (c.z + _HH) / (2 * _HH))),
        ((hx, -_HW + ch, -_HH + ch), (0, 2 * (_HW - ch), 0), (0, 0, 2 * (_HH - ch)), 2, 2, 0, lambda c: ((c.y + _HW) / (2 * _HW), (c.z + _HH) / (2 * _HH))),
        ((-hx + ch, -_HW, -_HH + ch), (_PKT_THICK - 2 * ch, 0, 0), (0, 0, 2 * (_HH - ch)), 4, 2, 1, lambda c: (ux(c.x), (c.z + _HH) / (2 * _HH))),
        ((hx - ch, _HW, -_HH + ch), (-(_PKT_THICK - 2 * ch), 0, 0), (0, 0, 2 * (_HH - ch)), 4, 2, 1, lambda c: (ux(c.x), (c.z + _HH) / (2 * _HH))),
        ((-hx + ch, -_HW + ch, _HH), (_PKT_THICK - 2 * ch, 0, 0), (0, 2 * (_HW - ch), 0), 4, 2, 1, lambda c: (ux(c.x), (c.y + _HW) / (2 * _HW))),
        ((-hx + ch, _HW - ch, -_HH), (_PKT_THICK - 2 * ch, 0, 0), (0, -2 * (_HW - ch), 0), 4, 2, 1, lambda c: (ux(c.x), (c.y + _HW) / (2 * _HW))),
    ): _uv_grid(bm, uv_l, p00, pu, pv, nu, nv, mi, fn, False)
    for sx in (-1.0, 1.0):
        xo, xi = sx * hx, sx * (hx - ch)
        vo = [bm.verts.new(p) for p in ((xo, -_HW + ch, -_HH + ch), (xo, _HW - ch, -_HH + ch), (xo, _HW - ch, _HH - ch), (xo, -_HW + ch, _HH - ch))]
        vi = [bm.verts.new(p) for p in ((xi, -_HW, -_HH), (xi, _HW, -_HH), (xi, _HW, _HH), (xi, -_HW, _HH))]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((vo[k], vo[kn], vi[kn], vi[k]) if sx > 0 else (vo[kn], vo[k], vi[k], vi[kn])); f.material_index, f.smooth = 1, True
            for lp in f.loops: lp[uv_l].uv = (ux(lp.vert.co.x), (lp.vert.co.z + _HH) / (2 * _HH))
    for sy, sz in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
        ya, yb, za, zb = sy * (_HW - ch), sy * _HW, sz * (_HH - ch), sz * _HH
        p = [bm.verts.new((-hx + ch, ya, zb)), bm.verts.new((hx - ch, ya, zb)), bm.verts.new((hx - ch, yb, za)), bm.verts.new((-hx + ch, yb, za))]
        f = bm.faces.new(p if (sy * sz > 0) else list(reversed(p))); f.material_index, f.smooth = 1, True
        for lp in f.loops: lp[uv_l].uv = (ux(lp.vert.co.x), (lp.vert.co.y + _HW) / (2 * _HW))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return _finish_mesh(name, bm, [mats["bill_front"], mats["bill_edge"]], col, parent)

def _upgrade_part_a_stacking(col: Any, stack: dict[str, Any], mats: dict[str, Any]) -> list[bpy.types.Object]:
    """Part A (f=342..464): 6 crisp 100-bill bundles + 48 Vegas riffle cards + airtight compression + taut straps."""
    sr, grow, tf = stack["shot_stack_root"], stack.get("grow_core"), _tf()
    if grow is not None: _clr(grow); grow.hide_render = grow.hide_viewport = True
    bundles: list[bpy.types.Object] = []
    stage_x_w = [_PKT_STAGE_X0_W - i * (_PKT_THICK + _PKT_GAP) for i in range(6)]
    final_x_w = [C.STACK_X1 - (i + 0.5) * _PKT_THICK for i in range(6)]
    starts, hx = [346 + i * 11 for i in range(6)], 0.5 * _PKT_THICK
    for i in range(6):
        bo, f0, f1, side = _build_bundle_mesh(f"Hero_V36_BuildBundle_{i}", i, mats, col, sr), starts[i], starts[i] + 16, (-1.0 if i % 2 == 0 else 1.0)
        x_st, x_fn = stage_x_w[i], final_x_w[i]
        for fr in sorted(set(list(range(f0, f1 + 1, 2)) + [f1, 420, 424])):
            u = C.clamp((fr - f0) / float(f1 - f0), 0.0, 1.0); rem = 1.0 - u
            rx, ry, rz = side * math.radians(5.0) * (rem ** 1.8), math.radians(-8.0) * (rem ** 1.6), -side * math.radians(6.0) * (rem ** 1.8)
            xw = min(C.lerp(x_st - 0.068, x_st, _ease_out_back(u, 0.38)), _PKT_MAX_X_P1 - _box_ox(rx, ry, rz, hx, _HW, _HH))
            yw, zw = side * 0.082 * (1.0 - _ease_out_back(u, 1.20)), -0.048 * (rem ** 1.5) + 0.010 * math.sin(math.pi * u) * rem
            _kf(bo, fr, location=Vector((xw - _DX_STACK, yw, zw)), rotation_euler=Euler((rx, ry, rz), "XYZ"), scale=Vector((1.0, 1.0, 1.0)))
        for fr in (428, 432, 436, 440, 442, 444, 446, 448, 450, 464):
            if fr <= 442:
                xw = C.lerp(x_st, x_fn, C.smoothstep(424.0, 442.0, float(fr)) ** 1.35) + (0.00035 if fr == 442 else 0.0)
                sc = Vector((0.986, 1.007, 1.007)) if fr == 442 else Vector((1.0, 1.0, 1.0))
            elif fr == 444: xw, sc = x_fn - 0.0012 - i * 0.00028, Vector((1.008, 0.996, 0.996))
            elif fr == 446: xw, sc = x_fn + 0.00020, Vector((0.995, 1.002, 1.002))
            elif fr == 448: xw, sc = x_fn - 0.00012, Vector((1.001, 1.0, 1.0))
            else: xw, sc = x_fn, Vector((1.0, 1.0, 1.0))
            _kf(bo, fr, location=Vector((xw - _DX_STACK, 0.0, 0.0)), rotation_euler=Euler((0.0, 0.0, 0.0), "XYZ"), scale=sc)
        SA.set_fcurve_interp(bo, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(bo, [(f0, 464)], total_frames=tf); bundles.append(bo)

    for idx, bo in enumerate(stack.get("cascade_bills", [])):
        _clr(bo)
        if idx >= 48: bo.hide_render = bo.hide_viewport = True; continue
        pi, cj = idx // 8, idx % 8
        fc0, side = starts[pi] + 2 + cj, (-1.0 if (idx % 2 == 0) else 1.0)
        fc1, x_lead_w, ang_fan = min(422, fc0 + 7), stage_x_w[pi] - hx - 0.00025 * (cj + 1), (cj - 3.5) * 0.065
        for st in range(5):
            u, rem = st / 4.0, 1.0 - st / 4.0
            rx, ry, rz = side * 0.20 * (rem ** 1.4), -0.24 * (rem ** 1.5), ang_fan * (rem ** 1.3)
            xw = min(C.lerp(x_lead_w - 0.032, x_lead_w, C.smoothstep(0.0, 1.0, u)), _PKT_MAX_X_P1 - _box_ox(rx, ry, rz, 0.00014, _HW, _HH))
            _kf(bo, int(round(C.lerp(float(fc0), float(fc1), u))),
                location=Vector((xw - _DX_STACK, side * (0.026 + 0.004 * cj) * (rem ** 1.5), -0.024 * (rem ** 1.4) + 0.007 * math.sin(math.pi * u))),
                rotation_euler=Euler((rx, ry, rz), "XYZ"))
        SA.set_fcurve_interp(bo, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(bo, [(fc0, min(424, fc1 + 1))], total_frames=tf)

    straps = stack.get("build_straps")
    if straps is not None:
        _clr(straps)
        for fr, syz in ((446, 1.24), (452, 0.985), (456, 1.006), (460, 1.000), (464, 1.000)): _kf(straps, fr, scale=Vector((1.0, syz, syz)))
        SA.set_fcurve_interp(straps, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(straps, [(446, 464)], total_frames=tf)
    return bundles

def _upgrade_bullet_mushroom_and_scorch(gun: dict[str, Any], mats: dict[str, Any]) -> None:
    """Boost MushroomDeform peak to 1.50 (blunted flattened copper nose) + deep heat-blued & charred friction scorch."""
    bul, end_f, tf = gun.get("bullet"), _end(), _tf()
    if bul is None: return
    L, R = C.BULLET_LEN, C.BULLET_RADIUS
    sks = bul.data.shape_keys.key_blocks if getattr(bul.data, "shape_keys", None) else None
    sk_m = sks.get("MushroomDeform") if sks else None
    if sk_m is not None:
        _clr(bul.data.shape_keys); sk_m.slider_min, sk_m.slider_max = 0.0, 1.8
        for idx, v in enumerate(bul.data.vertices):
            vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z)
            ang, rad_n = math.atan2(vz, vy), C.clamp(math.hypot(vy, vz) / R, 0.0, 1.0)
            t_nose, w_flare = C.smoothstep(-0.48 * L, 0.0, vx), C.smoothstep(-0.50 * L, -0.16 * L, vx)
            lobe = 0.082 * math.sin(6.0 * ang + 0.5) + 0.052 * math.cos(5.0 * ang - 1.2) + 0.028 * math.sin(11.0 * ang + 1.9)
            dx = -0.0044 * (t_nose ** 1.24) * (1.0 + 0.16 * rad_n * (1.0 + lobe))
            r_sc = 1.0 + 0.27 * w_flare * (1.0 + lobe) * (1.0 - 0.16 * C.smoothstep(-0.08 * L, 0.0, vx))
            sk_m.data[idx].co = Vector((vx + dx, vy * r_sc, vz * r_sc))
        for fr in sorted(set([1, _IMP - 1, _IMP] + list(range(_IMP + 2, _STOP + 1, 6)) + [822, 912, _STOP, end_f, min(tf, end_f + 1), tf])):
            ff = float(fr)
            sk_m.value = 0.0 if (ff < float(_IMP) or ff > float(end_f)) else (1.02 * C.smoothstep(float(_IMP), 822.0, ff) + 0.48 * C.smoothstep(822.0, float(_STOP), ff))
            sk_m.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(bul.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(bul.data.shape_keys, "CONSTANT", frames=[end_f])

    mat = (bul.data.materials[0] if len(bul.data.materials) > 0 else None) or mats.get("bullet_copper_hero")
    if mat is None or not getattr(mat, "use_nodes", False) or mat.node_tree is None: return
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None or nt.nodes.get("V36_HeatScorchFac") is not None: return
    n = nt.nodes.new
    tc, sep, mr_x, ns = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeMapRange"), n("ShaderNodeTexNoise")
    tc.object = bul; mr_x.clamp = True; mr_x.inputs["From Min"].default_value, mr_x.inputs["From Max"].default_value = -0.0125, -0.0010
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 240.0, 7.0, 0.65
    m_mod, m_sc, val_s, cr_s, c_mix, r_add = n("ShaderNodeMath"), n("ShaderNodeMath"), n("ShaderNodeValue"), n("ShaderNodeValToRGB"), n("ShaderNodeMix"), n("ShaderNodeMath")
    m_mod.operation, m_sc.operation, m_sc.use_clamp, val_s.name, m_mod.inputs[1].default_value = "MULTIPLY_ADD", "MULTIPLY", True, "V36_HeatScorchFac", 0.30
    el = cr_s.color_ramp.elements
    el[0].position, el[0].color = 0.08, (0.145, 0.072, 0.036, 1.0)
    el[1].position, el[1].color = 0.84, (0.014, 0.012, 0.016, 1.0)
    e_mid = cr_s.color_ramp.elements.new(0.46); e_mid.color = (0.042, 0.068, 0.168, 1.0)  # Heat-blued 330C oxidation band
    c_mix.data_type, r_add.operation, r_add.use_clamp, r_add.inputs[1].default_value = "RGBA", "MULTIPLY_ADD", True, 0.34
    bc_in, rg_in = bsdf.inputs["Base Color"], bsdf.inputs["Roughness"]
    if bc_in.is_linked: nt.links.new(bc_in.links[0].from_socket, c_mix.inputs[6])
    else: c_mix.inputs[6].default_value = tuple(bc_in.default_value)
    if rg_in.is_linked: nt.links.new(rg_in.links[0].from_socket, r_add.inputs[2])
    else: r_add.inputs[2].default_value = float(rg_in.default_value)
    for s_o, d_i in ((tc.outputs["Object"], sep.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (sep.outputs["X"], mr_x.inputs["Value"]),
                     (ns.outputs["Fac"], m_mod.inputs[0]), (mr_x.outputs["Result"], m_mod.inputs[2]), (m_mod.outputs["Value"], m_sc.inputs[0]),
                     (val_s.outputs["Value"], m_sc.inputs[1]), (m_sc.outputs["Value"], cr_s.inputs["Fac"]), (m_sc.outputs["Value"], c_mix.inputs[0]),
                     (cr_s.outputs["Color"], c_mix.inputs[7]), (c_mix.outputs[2], bc_in), (m_sc.outputs["Value"], r_add.inputs[0]), (r_add.outputs["Value"], rg_in)):
        nt.links.new(s_o, d_i)
    for fr, sv in ((1, 0.0), (_IMP - 1, 0.0), (_IMP, 0.0), (720, 0.48), (822, 0.82), (912, 0.99), (_STOP, 1.0), (end_f, 1.0), (min(tf, end_f + 1), 0.0), (tf, 0.0)):
        val_s.outputs[0].default_value = sv; val_s.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(nt, "CONSTANT", frames=[end_f])

def _upgrade_catch_dome(col: Any, stack: dict[str, Any], mats: dict[str, Any]) -> list[str]:
    """Rebuild 6 shadowless zero-lag catch_sheets + 4 stepped inner bill layers (92%/72%/50%/28% bulge) to seal rear-dome crescent."""
    updated, end_f, tf, sr, x_inner_base = [], _end(), _tf(), stack["shot_stack_root"], C27.STACK_X1 + 0.00285
    kfs = sorted(set([fr for fr in ([803, 804] + list(range(808, 882, 4)) + list(range(882, 956, 2)) + [970, 985, 1060]) if fr <= end_f] + [end_f]))

    def _build_sheet_mesh(m_name: str, xc_l: float, ht: float, m_list: list[Any], nu_y: int, nv_z: int, y0: float = 0.0) -> bpy.types.Mesh:
        bm, dy = bmesh.new(), _HW - y0; uv_l = bm.loops.layers.uv.verify()
        for p00, pu, pv, nu, nv, mi, fn in (
            ((xc_l - ht, _HW, -_HH), (0, -dy, 0), (0, 0, 2 * _HH), nu_y, nv_z, 0, lambda c: (1.0 - (c.y + _HW) / (2 * _HW), (c.z + _HH) / (2 * _HH))),
            ((xc_l + ht, y0, -_HH), (0, dy, 0), (0, 0, 2 * _HH), nu_y, nv_z, 0, lambda c: ((c.y + _HW) / (2 * _HW), (c.z + _HH) / (2 * _HH))),
            ((xc_l - ht, y0, -_HH), (2 * ht, 0, 0), (0, 0, 2 * _HH), 1, nv_z, 1, lambda c: ((c.x - C27.STACK_X0) / _L, (c.z + _HH) / (2 * _HH))),
            ((xc_l - ht, y0, _HH), (2 * ht, 0, 0), (0, dy, 0), 1, nu_y, 1, lambda c: ((c.x - C27.STACK_X0) / _L, (c.y + _HW) / (2 * _HW))),
            ((xc_l - ht, _HW, -_HH), (2 * ht, 0, 0), (0, -dy, 0), 1, nu_y, 1, lambda c: ((c.x - C27.STACK_X0) / _L, (c.y + _HW) / (2 * _HW))),
            ((xc_l + ht, _HW, -_HH), (-2 * ht, 0, 0), (0, 0, 2 * _HH), 1, nv_z, 1, lambda c: ((c.x - C27.STACK_X0) / _L, (c.z + _HH) / (2 * _HH))),
        ): _uv_grid(bm, uv_l, p00, pu, pv, nu, nv, mi, fn, smooth=True)
        me = bpy.data.meshes.new(m_name)
        for m in m_list: me.materials.append(m)
        bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
        for p in me.polygons: p.use_smooth = True
        return me
    def _anim_sheet(obj: bpy.types.Object, xc_w: float, r_d: float, phase: float, rip_a: float, amp: float, lag: float, cap: float) -> None:
        obj.shape_key_add(name="Basis", from_mix=False)
        sk = obj.shape_key_add(name="DomeBulge", from_mix=False); sk.slider_min, sk.slider_max = -0.2, 1.6
        for idx, v in enumerate(obj.data.vertices):
            co = v.co.copy(); r, th = math.hypot(co.y, co.z), math.atan2(co.z, co.y); g = math.exp(-((r / r_d) ** 2))
            ec = C.smoothstep(0.0, 0.0065, _HH - abs(co.z)) * C.smoothstep(0.0, 0.0080, _HW - co.y)
            dx = (_DOME_PEAK * g + rip_a * math.cos(8.0 * th + phase) * C.smoothstep(0.0040, 0.0110, r) * math.exp(-((r / 0.0280) ** 2))) * ec
            pull = 1.0 - 0.028 * g * (1.0 - g) * ec; sk.data[idx].co = Vector((co.x + dx, co.y * pull, co.z * pull))
        for fr in kfs:
            b = min(float(C.dome_bulge_m(float(fr) - lag)) * amp, max(0.0, C.REAR_BULGE_X_MAX - cap - max(0.0, float(C.stack_kick_x(float(fr)))) - xc_w))
            sk.value = b / _DOME_PEAK; sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(obj, [(804, end_f)], total_frames=tf); updated.append(obj.name)
    for i, sh in enumerate(stack.get("catch_sheets", [])):
        old_me, m_list = sh.data, [m for m in sh.data.materials]; xc_l = C27.STACK_X1 + 0.00300 + i * 0.00015
        sh.data = _build_sheet_mesh(f"Hero_V36_CatchSheet_{i}_Mesh", xc_l, 0.00007, m_list, 52, 44); sh.visible_shadow = False
        if old_me.users == 0: bpy.data.meshes.remove(old_me)
        _anim_sheet(sh, xc_l + _DX_STACK, _DOME_R + 0.0005 * i, 0.35 * i, 0.00035, 0.90 + 0.02 * i, 0.0, 0.0001 + 0.00015 * (5 - i))
    m_edge, inner_sheets = mats.get("bill_edge") or mats.get("bill_front"), []
    for k, (x_off, amp_k) in enumerate(((-0.0005, 0.92), (-0.0015, 0.72), (-0.0026, 0.50), (-0.0036, 0.28))):
        xc_l = x_inner_base + x_off
        sh_in = bpy.data.objects.new(f"Hero_V37_InnerDomeSheet_{k}", _build_sheet_mesh(f"Hero_V37_InnerDomeSheet_{k}_Mesh", xc_l, 0.00055, [m_edge, m_edge], 44, 36, y0=-0.00022))
        sh_in.parent, sh_in.visible_shadow = sr, False; col.objects.link(sh_in)
        _anim_sheet(sh_in, xc_l + _DX_STACK, _DOME_R - 0.0005 * k, 0.55 * (k + 1), 0.00022, amp_k, 0.0, 0.00150 + 0.00060 * k); inner_sheets.append(sh_in)
    stack["v37_inner_dome_sheets"] = inner_sheets
    for uo in (o for o in (stack.get("uncut_slot"), bpy.data.objects.get("Hero_V27_UncutSlot")) if o is not None): uo.visible_shadow, uo.location.y = False, 0.00012
    if (cut := stack.get("stack_cutaway")) is not None and cut.data:
        for p in cut.data.polygons: p.use_smooth = True
    return updated

def _make_fiber_mat(name: str, local_root: Any, col_rgba: tuple[float, float, float, float], rough: float, sss: float, sheen: float = 0.72, em_col: tuple[float, float, float, float] | None = None, em_str: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, ns, bmp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeTexNoise"), n("ShaderNodeBump")
    tc.object = local_root; ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 280.0, 6.0, 0.65
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = col_rgba, rough
    for k, v in (("Specular IOR Level", 0.10), ("Sheen Weight", sheen), ("Sheen Roughness", 0.56), ("Subsurface Weight", sss), ("Subsurface Scale", 0.0009)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if em_col is not None and em_str > 0.0 and "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = em_col, em_str
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.24, 0.00022
    for s_o, d_i in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])): nt.links.new(s_o, d_i)
    return mat

def _build_snare_web(col: Any, stack: dict[str, Any], local_root: Any) -> bpy.types.Object:
    """44 curved 3D elastic cotton/linen snare ribbons (incl. 12 backlit bright-cream nose strands, max_X<=0.3115m)."""
    sr, rng, end_f, tf = stack["shot_stack_root"], random.Random(37044), _end(), _tf()
    m_cot = _make_fiber_mat("Mat_V36_SnareCotton", local_root, (0.90, 0.86, 0.78, 1.0), 0.78, 0.30, sheen=0.78)
    m_lin = _make_fiber_mat("Mat_V36_SnareLinen", local_root, (0.78, 0.76, 0.65, 1.0), 0.70, 0.24, sheen=0.72)
    m_hi = _make_fiber_mat("Mat_V37_SnareCreamHi", local_root, (0.98, 0.95, 0.88, 1.0), 0.72, 0.48, sheen=0.88, em_col=(1.00, 0.95, 0.82, 1.0), em_str=0.22)
    bm, n_st, vert_meta = bmesh.new(), 15, []

    def _add_ribbon(pts_b: list[Vector], pts_s: list[Vector], hw_r: float, ht_r: float, tw: float, mi: int) -> None:
        rings: list[list[Any]] = []
        for i in range(n_st):
            u, pb, ps = i / float(n_st - 1), pts_b[i], pts_s[i]
            tb, ts = (pts_b[min(n_st - 1, i + 1)] - pts_b[max(0, i - 1)]).normalized(), (pts_s[min(n_st - 1, i + 1)] - pts_s[max(0, i - 1)]).normalized()
            ref = Vector((0.0, 0.0, 1.0)) if abs(tb.z) < 0.85 else Vector((1.0, 0.0, 0.0))
            n1b = tb.cross(ref).normalized(); n2b = tb.cross(n1b).normalized(); n1s = ts.cross(ref).normalized(); n2s = ts.cross(n1s).normalized()
            ca, sa, w_s, ring = math.cos(tw * u), math.sin(tw * u), hw_r * (0.60 + 0.40 * math.sin(math.pi * u)), []
            for a_c in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi):
                lu, lv = w_s * math.cos(a_c), ht_r * math.sin(a_c); du, dv = lu * ca - lv * sa, lu * sa + lv * ca
                vb, vs = pb + n1b * du + n2b * dv, ps + n1s * du + n2s * dv
                vb.x, vs.x = min(vb.x, 0.0065), min(vs.x, _SNARE_LOCAL_X_CAP); ring.append(bm.verts.new(vb)); vert_meta.append((vb, vs))
            rings.append(ring)
        for i in range(n_st - 1):
            for k in range(4):
                kn = (k + 1) % 4; f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn])); f.material_index, f.smooth = mi, True

    for k in range(44):  # 16 slings + 10 collars + 6 tethers + 12 high-tension backlit bright-cream nose strands
        hw_r, ht_r, tw, pts_b, pts_s = rng.uniform(0.000175, 0.000275 if k >= 32 else 0.000255), rng.uniform(0.000050, 0.000075), rng.uniform(-1.1, 1.1), [], []
        if k < 16:
            a0 = (2.0 * math.pi * k / 16.0) + rng.uniform(-0.12, 0.12); a1 = a0 + math.pi + rng.uniform(-0.28, 0.28); r0, r1 = rng.uniform(0.0115, 0.0168), rng.uniform(0.0115, 0.0168)
            p0, p1 = Vector((rng.uniform(-0.0085, 0.0035), max(-0.0018, r0 * math.cos(a0)), r0 * math.sin(a0))), Vector((rng.uniform(-0.0085, 0.0035), max(-0.0018, r1 * math.cos(a1)), r1 * math.sin(a1)))
            ym, zm, xb_m, xs_m, mi = rng.uniform(-0.0055, 0.0068), rng.uniform(-0.0068, 0.0068), rng.uniform(0.0010, 0.0030), rng.uniform(0.0110, 0.0175), k % 2
            for i in range(n_st):
                u = i / float(n_st - 1); w = max(0.0, math.sin(math.pi * u)) ** 1.15; yb, zb = C.lerp(p0.y, p1.y, u), C.lerp(p0.z, p1.z, u)
                pts_b.append(Vector((C.lerp(p0.x, p1.x, u) + xb_m * w, C.lerp(yb, ym, 0.65 * w), C.lerp(zb, zm, 0.65 * w)))); pts_s.append(Vector((C.lerp(p0.x, p1.x, u) + xs_m * w, C.lerp(yb, ym, 0.78 * w), C.lerp(zb, zm, 0.78 * w))))
        elif k < 26:
            j, a_s, span, mi = k - 16, rng.uniform(-2.1, -0.4), rng.uniform(2.0, 3.3), k % 2
            r_b, r_s, xb, xs = rng.uniform(0.0072, 0.0094), rng.uniform(0.0088, 0.0108), rng.uniform(-0.0045, 0.0010), rng.uniform(0.0045, 0.0105) + 0.0004 * (j % 3)
            for i in range(n_st):
                u = i / float(n_st - 1); a, w = a_s + span * u, math.sin(math.pi * u)
                pts_b.append(Vector((xb + 0.0012 * w, r_b * math.cos(a), r_b * math.sin(a)))); pts_s.append(Vector((xs + 0.0028 * w, r_s * math.cos(a), r_s * math.sin(a))))
        elif k < 32:
            j, mi = k - 26, k % 2; ang = C.lerp(-1.15, 1.15, j / 5.0) + rng.uniform(-0.08, 0.08); r_in, r_out = rng.uniform(0.0032, 0.0068), rng.uniform(0.0110, 0.0165)
            for i in range(n_st):
                u = i / float(n_st - 1); arc = 0.0016 * math.sin(math.pi * u)
                pts_b.append(Vector((C.lerp(0.0005, 0.0040, u) + arc, C.lerp(r_in * math.cos(ang), max(0.0015, r_out * math.cos(ang)), u), C.lerp(r_in * math.sin(ang), r_out * math.sin(ang), u))))
                pts_s.append(Vector((C.lerp(0.0125, 0.0205, u) + arc, C.lerp(r_in * 0.85 * math.cos(ang), max(0.0015, r_out * math.cos(ang)), u), C.lerp(r_in * 0.85 * math.sin(ang), r_out * math.sin(ang), u))))
        else:
            j, mi = k - 32, 2; z_sgn = -1.0 if (j % 2 == 0) else 1.0; a_ang = C.lerp(-1.05, 1.05, j / 11.0) + rng.uniform(-0.07, 0.07)
            p0, p1 = Vector((rng.uniform(-0.0065, 0.0010), rng.uniform(-0.0115, -0.0030), z_sgn * rng.uniform(0.0095, 0.0145))), Vector((rng.uniform(-0.0040, 0.0035), rng.uniform(0.0065, 0.0145), -z_sgn * rng.uniform(0.0065, 0.0125)))
            ym, zm, xs_peak = rng.uniform(-0.0068, 0.0022), 0.0048 * math.sin(a_ang * 1.4), rng.uniform(0.0128, 0.0188)
            for i in range(n_st):
                u = i / float(n_st - 1); w = max(0.0, math.sin(math.pi * u)) ** 1.05; yb, zb = C.lerp(p0.y, p1.y, u), C.lerp(p0.z, p1.z, u)
                pts_b.append(Vector((C.lerp(p0.x, p1.x, u) + 0.0022 * w, C.lerp(yb, ym, 0.55 * w), C.lerp(zb, zm, 0.55 * w)))); pts_s.append(Vector((C.lerp(p0.x, p1.x, u) + xs_peak * w, C.lerp(yb, ym, 0.82 * w), C.lerp(zb, zm, 0.82 * w))))
        _add_ribbon(pts_b, pts_s, hw_r, ht_r, tw, mi)

    snare = _finish_mesh("Hero_V36_SnareWeb", bm, [m_cot, m_lin, m_hi], col, sr); snare.location, snare.visible_shadow = Vector((_SNARE_X_ORI_L, 0.0, 0.0)), False
    for p in snare.data.polygons: p.use_smooth = True
    snare.shape_key_add(name="Basis", from_mix=False); sk = snare.shape_key_add(name="SnareStretch", from_mix=False); sk.slider_min, sk.slider_max = -0.1, 1.4
    for idx, (_vb, vs) in enumerate(vert_meta): sk.data[idx].co = vs
    for fr in sorted(set([fr for fr in (list(range(804, 908, 4)) + list(range(908, 956, 2)) + [912, 924, 934, 948, 990]) if fr <= end_f] + [end_f])):
        ff = float(fr)
        if ff <= 912.0: val = 0.08 + 0.92 * (C.clamp((float(C.bullet_x(ff)) - 0.2680) / max(1e-5, C.BULLET_PEAK_X - 0.2680), 0.0, 1.0) ** 0.85)
        elif ff <= 924.0: val = C.lerp(1.00, 0.94, C.smoothstep(912.0, 924.0, ff))
        elif ff <= 934.0: val = C.lerp(0.94, 0.48, C.smoothstep(924.0, 934.0, ff))
        elif ff <= 948.0: u = (ff - 934.0) / 14.0; val = C.lerp(0.48, 0.635, C.smoothstep(934.0, 944.0, ff)) + 0.028 * math.sin(2.0 * math.pi * u) * math.exp(-2.2 * u) * (1.0 - C.smoothstep(944.0, 948.0, ff))
        else: val = 0.635
        sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(snare.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(snare, [(804, end_f)], total_frames=tf)
    old_web = stack.get("catch_web")
    if old_web is not None and getattr(old_web.data, "bevel_depth", None) is not None: old_web.data.bevel_depth = 0.00010
    return snare

def _boost_cotton_lint_puffs(col: Any, stack: dict[str, Any], local_root: Any) -> int:
    """40 luminous rim-lit cotton-lint flecks (Base=(0.98,0.96,0.90), Emission=0.35) bursting off rear dome seam @ f=924."""
    end_f, tf = _end(), _tf()
    m_lint = _make_fiber_mat("Mat_V36_CottonLint", local_root, (0.98, 0.96, 0.90, 1.0), 0.78, 0.65, sheen=0.85, em_col=(1.00, 0.98, 0.92, 1.0), em_str=0.35)
    dust_root, flecks, rng = stack.get("catch_dust") or local_root, list(stack.get("catch_dust_flecks", [])), random.Random(37924)
    while len(flecks) < 40:
        idx, bm = len(flecks), bmesh.new(); ln, wd, crl = rng.uniform(0.0018, 0.0038), rng.uniform(0.00055, 0.00120), rng.uniform(0.00040, 0.00100)
        vs = [[bm.verts.new(((i / 3.0 - 0.5) * ln, s * 0.5 * wd, crl * math.sin(math.pi * i / 1.5))) for s in (-1.0, 1.0)] for i in range(4)]
        for i in range(3): bm.faces.new((vs[i][0], vs[i + 1][0], vs[i + 1][1], vs[i][1])).smooth = True
        flecks.append(_finish_mesh(f"Hero_V36_CatchLint_{idx:02d}", bm, [m_lint], col, dust_root))
    stack["catch_dust_flecks"] = flecks
    for idx, fl in enumerate(flecks):
        _clr(fl); fl.visible_shadow = False
        if fl.data and len(fl.data.materials) > 0: fl.data.materials[0] = m_lint
        f0 = 920 + (idx % 6); f1 = min(end_f, min(964, f0 + rng.randint(26, 40))); ang, r_rim = (2.0 * math.pi * idx / 40.0) + rng.uniform(-0.15, 0.15), rng.uniform(0.011, 0.025)
        x_rim = min(0.3090, C.STACK_X1 + 0.0024 + float(C.stack_kick_x(float(f0))) + float(C.dome_bulge_m(float(f0))) * math.exp(-((r_rim / _DOME_R) ** 2)))
        p0, rad_spd = Vector((x_rim, r_rim * math.cos(ang), r_rim * math.sin(ang))), rng.uniform(0.052, 0.128)
        vel, spn = Vector((rng.uniform(-0.016, 0.006), rad_spd * math.cos(ang), rad_spd * math.sin(ang))), Vector((rng.uniform(-24, 24), rng.uniform(-24, 24), rng.uniform(-24, 24)))
        for fr in sorted(set(list(range(f0, f1 + 1, 5)) + [f0 + 2, f1])):
            t, u = (fr - f0) / float(C.FPS), C.clamp((fr - f0) / float(max(1, f1 - f0)), 0.0, 1.0)
            sc_f = 1.32 * C.smoothstep(0.0, 0.10, u) * (1.0 - 0.88 * C.smoothstep(0.68, 1.0, u))
            _kf(fl, fr, location=p0 + vel * ((1.0 - math.exp(-6.0 * t)) / 6.0) + Vector((0.0, 0.0, -0.03 * t * t)), rotation_euler=Euler((spn.x * t, spn.y * t, spn.z * t), "XYZ"), scale=Vector((sc_f, sc_f, sc_f)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, [(f0, f1)], total_frames=tf)
    return len(flecks)

def apply_v36_stack_and_stop_upgrades(scene: Any, col: Any, gun: dict[str, Any], stack: dict[str, Any], mats: dict[str, Any], local_root: Any) -> dict[str, Any]:
    """Upgrade V37 stacking + visceral bullet arrest (1.50x mushroom, heat-blued scorch, 44 snare ribbons, luminous lint)."""
    _ = scene; bundles = _upgrade_part_a_stacking(col, stack, mats); _upgrade_bullet_mushroom_and_scorch(gun, mats)
    dome_names = _upgrade_catch_dome(col, stack, mats); snare_web = _build_snare_web(col, stack, local_root)
    n_lint = _boost_cotton_lint_puffs(col, stack, local_root); stack["v36_build_bundles"], stack["v36_snare_web"] = bundles, snare_web
    return {"build_bundles": bundles, "snare_web": snare_web, "upgraded_dome_sheets": dome_names, "cotton_lint_count": n_lint}
