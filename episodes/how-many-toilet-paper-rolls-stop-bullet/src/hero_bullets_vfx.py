"""hero_bullets_vfx.py — .50 AE 6-Petal Mushrooming JHP, 12-Disc Accordion Plug, Organic Muzzle Shells & 308 TP Snow (<= 340 lines)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
import tp_contract as C  # noqa: E402

JHP_RADIUS, JHP_LEN = 0.00635, 0.0220  # 12.7 mm OD x 22.0 mm OAL authentic .50 AE 300gr JHP

def _ensure_col(scene: bpy.types.Scene, name: str) -> bpy.types.Collection:
    if (col := bpy.data.collections.get(name)) is None:
        col = bpy.data.collections.new(name); scene.collection.children.link(col)
    return col

def _mat(mats: dict[str, Any], keys: tuple[str, ...], fb: str, rgba: tuple[float, ...], met: float, rgh: float, sss: float = 0.0) -> Any:
    for k in keys:
        if mats.get(k) is not None: return mats[k]
    if (m := bpy.data.materials.get(fb)) is None:
        m = bpy.data.materials.new(fb); m.use_nodes = True
        if (b := m.node_tree.nodes.get("Principled BSDF")) is not None:
            b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = rgba, met, rgh
            if sss > 0.0 and "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = sss
    return m

def _feathered_vfx_mat(name: str, ca: tuple[float, ...], cb: tuple[float, ...], strength: float, apow: float, nsc: float, again: float = 1.0) -> bpy.types.Material:
    if (m := bpy.data.materials.get(name)) is not None: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n, lk = nt.nodes.new, nt.links.new
    out, tc, ns, lw, mr, mc = n("ShaderNodeOutputMaterial"), n("ShaderNodeTexCoord"), n("ShaderNodeTexNoise"), n("ShaderNodeLayerWeight"), n("ShaderNodeMapRange"), n("ShaderNodeMix")
    inv, pw, mn, mg = (n("ShaderNodeMath") for _ in range(4))
    tr, ms, lp, sh, core = n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader"), n("ShaderNodeLightPath"), n("ShaderNodeMixShader"), n("ShaderNodeEmission")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, lw.inputs["Blend"].default_value = nsc, 5.0, 0.42
    inv.operation, inv.use_clamp, inv.inputs[0].default_value = "SUBTRACT", True, 1.0
    pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, apow
    mn.operation, mn.use_clamp, mg.operation, mg.use_clamp, mg.inputs[1].default_value = "MULTIPLY", True, "MULTIPLY", True, again
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.34, 0.80
    mc.data_type, mc.inputs[6].default_value, mc.inputs[7].default_value, core.inputs["Strength"].default_value = "RGBA", ca, cb, strength
    for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr.inputs["Value"]), (lw.outputs["Facing"], inv.inputs[1]), (inv.outputs["Value"], pw.inputs[0]), (pw.outputs["Value"], mn.inputs[0]), (mr.outputs["Result"], mn.inputs[1]), (mn.outputs["Value"], mg.inputs[0]), (mr.outputs["Result"], mc.inputs[0]), (mc.outputs[2], core.inputs["Color"]), (mg.outputs["Value"], ms.inputs["Fac"]), (tr.outputs["BSDF"], ms.inputs[1]), (core.outputs["Emission"], ms.inputs[2]), (lp.outputs["Is Shadow Ray"], sh.inputs["Fac"]), (ms.outputs["Shader"], sh.inputs[1]), (tr.outputs["BSDF"], sh.inputs[2]), (sh.outputs["Shader"], out.inputs["Surface"])): lk(a, b)
    return m

def _loft(bm: Any, rings: list[list[Any]], mi: int = 0, smooth: bool = True) -> None:
    ns = len(rings[0])
    for k in range(len(rings) - 1):
        for i in range(ns):
            f = bm.faces.new((rings[k][i], rings[k][(i + 1) % ns], rings[k + 1][(i + 1) % ns], rings[k + 1][i]))
            f.material_index, f.smooth = mi, smooth

def _bm_mesh(name: str, bm: Any, mats_l: list[Any]) -> bpy.types.Mesh:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); mesh = bpy.data.meshes.new(name)
    for m in mats_l: mesh.materials.append(m)
    bm.to_mesh(mesh); bm.free(); mesh.update(); return mesh

def _finish(name: str, bm: Any, mats_l: list[Any], col: Any, parent: Any = None, shadow: bool = True) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, _bm_mesh(f"{name}_Mesh", bm, mats_l)); obj.visible_shadow = shadow
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj

def _kf(obj: Any, fr: int, loc: Any = None, rot: Any = None, sc: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", sc)):
        if val is not None: setattr(obj, attr, val); obj.keyframe_insert(attr, frame=fr)

def _seal(obj: Any, vis: list[tuple[int, int]]) -> None:
    SA.set_fcurve_interp(obj, interp="BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, vis, total_frames=C.TOTAL_FRAMES)


def _build_50ae_jhp_bullet(lane: int, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """64-seg .50 AE 300gr JHP with 6 distinct peeling copper petals (+68% flare) & flattened lead core."""
    m_cop = _mat(mats, ("copper_jacket", "bullet_copper"), "FB_50AE_Copper", (0.86, 0.43, 0.22, 1.0), 0.96, 0.18)
    m_lead = _mat(mats, ("lead_core", "bullet_lead"), "FB_50AE_Lead", (0.28, 0.29, 0.31, 1.0), 0.84, 0.42)
    root = bpy.data.objects.new(f"Hero_50AE_BulletRoot_L{lane}", None)
    col.objects.link(root)

    R, L, n_seg, bm, mush_cos = JHP_RADIUS, JHP_LEN, 64, bmesh.new(), []
    add_v = lambda cb, cm: (mush_cos.append(Vector(cm)) or bm.verts.new(cb))

    # 1. Rear solid copper jacket shank + cannelure + 6 polygonal rifling lands (x = -L .. -0.44*L)
    s_prof = ((-L, R * 0.84), (-L * 0.96, R * 0.985), (-L * 0.82, R), (-L * 0.63, R), (-L * 0.60, R * 0.962), (-L * 0.56, R), (-L * 0.44, R * 0.99))
    s_rings = [[add_v((xv, rr * math.cos(th), rr * math.sin(th)), (mx, rr * rm_s * math.cos(th), rr * rm_s * math.sin(th))) for th in ((2.0 * math.pi * i) / n_seg for i in range(n_seg)) for rr in (rad * (1.0 - 0.022 * (0.5 + 0.5 * math.cos(28.0 * th)) if (-L * 0.625 <= xv <= -L * 0.565) else (1.0 - 0.016 * max(0.0, math.sin(6.0 * th + xv * 38.0)) if (-L * 0.84 <= xv <= -L * 0.45) else 1.0)),)] for xv, rad in s_prof for mx, rm_s in ((-L * 0.72 + (xv + L) * 0.76, 1.06 if xv > -L * 0.55 else 1.01),)]
    _loft(bm, s_rings, 0, True)
    c_base = add_v((-L, 0.0, 0.0), (-L * 0.72, 0.0, 0.0))
    for i in range(n_seg):
        f0 = bm.faces.new((c_base, s_rings[0][(i + 1) % n_seg], s_rings[0][i]))
        f0.material_index, f0.smooth = 1, False

    # 2. Six distinct watertight copper jacket petals peeling outward (+68% radial flare) & curling back
    n_arc, n_st, wall = 6, 7, 0.00115
    for p in range(6):
        th_c, d_th, og, ig = (p * math.pi) / 3.0, math.radians(26.5), [], []
        for j in range(n_st):
            t = j / float(n_st - 1)
            xb, rb, bend = C.lerp(-L * 0.44, 0.0, t), R * (0.99 - 0.43 * (max(0.0, t) ** 1.45)), t * 2.02
            rm_c, xm_c = R * (0.98 + 0.72 * math.sin(min(math.pi * 0.78, bend))), -L * 0.28 + 0.0072 * math.sin(bend) - 0.0046 * (max(0.0, t) ** 2.1)
            ro_row, ri_row = [], []
            for s in range(n_arc + 1):
                sv = (s / float(n_arc)) * 2.0 - 1.0
                th, jag = th_c + sv * d_th * (1.0 - 0.14 * t), (1.0 + 0.08 * math.cos(sv * math.pi * 2.5 + p * 1.1)) if j == n_st - 1 else 1.0
                r_ib, r_om, r_im = max(0.0012, rb - wall * (1.0 - 0.30 * t)), rm_c * jag + wall * 0.45 * math.cos(bend), max(0.0018, rm_c * jag - wall * 0.65 * math.cos(bend))
                x_om, x_im, ct, st_a = xm_c + wall * 0.45 * math.sin(bend) - 0.0012 * sv * sv * t, xm_c - wall * 0.55 * math.sin(bend) - 0.0008 * sv * sv * t, math.cos(th), math.sin(th)
                ro_row.append(add_v((xb, rb * ct, rb * st_a), (x_om, r_om * ct, r_om * st_a)))
                ri_row.append(add_v((xb, r_ib * ct, r_ib * st_a), (x_im, r_im * ct, r_im * st_a)))
            og.append(ro_row); ig.append(ri_row)
        for j in range(n_st - 1):
            for s in range(n_arc):
                bm.faces.new((og[j][s], og[j][s + 1], og[j + 1][s + 1], og[j + 1][s])).smooth = bm.faces.new((ig[j][s + 1], ig[j][s], ig[j + 1][s], ig[j + 1][s + 1])).smooth = True
            bm.faces.new((ig[j][0], og[j][0], og[j + 1][0], ig[j + 1][0])).smooth = bm.faces.new((og[j][n_arc], ig[j][n_arc], ig[j + 1][n_arc], og[j + 1][n_arc])).smooth = False
        for s in range(n_arc):
            bm.faces.new((og[-1][s], og[-1][s + 1], ig[-1][s + 1], ig[-1][s])).smooth = bm.faces.new((ig[0][s], ig[0][s + 1], og[0][s + 1], og[0][s])).smooth = False

    # 3. Exposed central lead core (flattens & mushrooms into compressed metallic slug inside flared petals)
    n_lc = 36
    lc_prof = ((-L * 0.72, R * 0.72, -L * 0.50, R * 0.80), (-L * 0.44, R * 0.74, -L * 0.30, R * 0.98), (-L * 0.22, R * 0.62, -L * 0.14, R * 1.14),
               (-L * 0.06, R * 0.44, -L * 0.04, R * 1.12), (-L * 0.03, R * 0.34, -L * 0.015, R * 0.88), (-L * 0.18, R * 0.16, -L * 0.020, R * 0.36))
    lc_rings = [[add_v((xb, rb * math.cos(th), rb * math.sin(th)), (xm, rm * (1.0 + 0.05 * math.sin(7.0 * th)) * math.cos(th), rm * (1.0 + 0.05 * math.sin(7.0 * th)) * math.sin(th))) for th in ((2.0 * math.pi * i) / n_lc for i in range(n_lc))] for xb, rb, xm, rm in lc_prof]
    _loft(bm, lc_rings, 1, True)
    c_lc = add_v((-L * 0.22, 0.0, 0.0), (-L * 0.012, 0.0, 0.0))
    for i in range(n_lc):
        f1 = bm.faces.new((c_lc, lc_rings[-1][i], lc_rings[-1][(i + 1) % n_lc]))
        f1.material_index, f1.smooth = 1, True

    bullet = _finish(f"Hero_50AE_JHP_L{lane}", bm, [m_cop, m_lead], col, parent=root)
    bullet.shape_key_add(name="Basis", from_mix=False)
    sk = bullet.shape_key_add(name="Mushroom", from_mix=False)
    for idx, co_m in enumerate(mush_cos):
        sk.data[idx].co = co_m
    state_fn = C.bullet1_state_at if lane == 1 else C.bullet2_state_at
    f_fire, f_stop = (C.EV["shot1_fire"], C.EV["lane1_stop_16"]) if lane == 1 else (C.EV["shot2_fire"], C.EV["lane2_stop_26"])
    dense = ((16, 46), (88, 112), (310, 345), (835, 868)) if lane == 1 else ((1134, 1185), (1205, 1226), (1270, 1302))
    for fr in sorted(set([1, max(1, f_fire - 1), f_fire, f_stop, C.TOTAL_FRAMES] + list(range(f_fire, min(C.TOTAL_FRAMES, f_stop + 24) + 1, 2)) + [f for a, b in dense for f in range(max(1, a), min(C.TOTAL_FRAMES, b) + 1)])):
        st = state_fn(float(fr))
        _kf(root, fr, Vector((st["nose_x"], st["y"], st["z"])), Euler((st["spin_rad"] * 2.2, 0.0, 0.0), "XYZ"))
        mr = max(0.0, float(st["mushroom"]))  # L1: f=510 ~41%, f=660 ~66%, f=862 100%; L2: f=1214 ~54%, f=1296 100%
        sk.value = C.clamp(mr ** 1.15, 0.0, 1.0) if lane == 1 else C.clamp(min(1.0, mr / 0.90) ** 0.48, 0.0, 1.0)
        sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp([root, bullet.data.shape_keys], interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(bullet, [(f_fire, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return {"root": root, "mesh": bullet, "shape_key": sk}


def _build_cellulose_brake_plug(lane: int, bullet_root: Any, col: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """12 tightly stacked, jagged-edged accordion-pleated circular paper wads/discs (ZERO smooth meringue)."""
    m_plug = _mat(mats, ("brake_plug_paper", "tp_1ply_outer"), "FB_BrakePlugPaper", (0.91, 0.89, 0.84, 1.0), 0.0, 0.84, sss=0.16)
    bm, n_seg = bmesh.new(), 40
    for d in range(12):
        u = d / 11.0
        xc, tk, rb = C.lerp(-0.0005, 0.0195, u), 0.00118 * (1.0 - 0.16 * u), JHP_RADIUS * (1.42 + 0.30 * math.sin(math.pi * (max(0.0, u) ** 0.75)) - 0.56 * (u ** 1.8))
        rbo, rfo, rbm, rfm = [], [], [], []
        for i in range(n_seg):
            th = (2.0 * math.pi * i) / n_seg
            ro = max(0.0022, rb * (1.0 + 0.15 * math.sin(7.0 * th + d * 1.7) + 0.09 * math.cos(13.0 * th - d * 2.3) + 0.06 * math.sin(21.0 * th + d * 0.9)))
            pl, ct, st_a = 0.00088 * math.sin(5.0 * th + d * 2.1) + 0.00046 * math.cos(11.0 * th - d * 1.3), math.cos(th), math.sin(th)
            rbo.append(bm.verts.new((xc - 0.5 * tk + pl - 0.00145, ro * ct, ro * st_a)))
            rfo.append(bm.verts.new((xc + 0.5 * tk + pl - 0.00145, ro * ct, ro * st_a)))
            rbm.append(bm.verts.new((xc - 0.5 * tk + 0.45 * pl - 0.00045, ro * 0.54 * ct, ro * 0.54 * st_a)))
            rfm.append(bm.verts.new((xc + 0.5 * tk + 0.45 * pl - 0.00045, ro * 0.54 * ct, ro * 0.54 * st_a)))
        cb, cf = bm.verts.new((xc - 0.5 * tk, 0.0, 0.0)), bm.verts.new((xc + 0.5 * tk, 0.0, 0.0))
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((rbo[i], rbo[ni], rfo[ni], rfo[i])).smooth = False  # Crisp torn paper rim
            bm.faces.new((rfm[i], rfm[ni], rfo[ni], rfo[i])).smooth = bm.faces.new((rbo[i], rbo[ni], rbm[ni], rbm[i])).smooth = True
            bm.faces.new((cf, rfm[i], rfm[ni])).smooth = bm.faces.new((cb, rbm[ni], rbm[i])).smooth = True
    plug = _finish(f"Hero_CelluloseBrakePlug_L{lane}", bm, [m_plug], col, parent=bullet_root)
    f0, f_stop, (mx, mr) = (182, C.EV["lane1_stop_16"], (1.02, 1.05)) if lane == 1 else (1188, C.EV["lane2_stop_26"], (0.94, 0.98))
    for fr in sorted(set([1, f0, f_stop, C.TOTAL_FRAMES] + list(range(f0, f_stop + 1, 6)))):
        g = max(0.0, C.smoothstep(float(f0), float(f_stop), float(fr))) ** 0.78
        _kf(plug, fr, sc=Vector((C.lerp(0.15, mx, g), C.lerp(0.24, mr, g), C.lerp(0.24, mr, g))))
    _seal(plug, [(f0, C.TOTAL_FRAMES)])
    return plug


def _add_flame_lobe(bm: Any, p0: Vector, ax_v: Vector, length: float, r_max: float, ph: float, n_u: int = 9, n_th: int = 14) -> None:
    ax = ax_v.normalized(); up = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((0.0, 1.0, 0.0))
    t1 = ax.cross(up).normalized(); t2 = ax.cross(t1).normalized(); rings = []
    for iu in range(1, n_u):
        u = iu / float(n_u); env = math.sin(min(1.0, u / 0.28) * math.pi * 0.5) * (max(0.0, 1.0 - u) ** 1.35)
        ctr = p0 + ax * (u * length) + t1 * (0.0028 * math.sin(u * 4.5 + ph) * u) + t2 * (0.0028 * math.cos(u * 4.1 - ph) * u)
        rings.append([bm.verts.new(ctr + (t1 * math.cos(th) + t2 * math.sin(th)) * max(0.0004, r_max * env * (1.0 + 0.36 * math.sin(3.0 * th + ph + 2.2 * u) + 0.24 * math.cos(5.0 * th - ph)))) for it in range(n_th) for th in ((2.0 * math.pi * it) / float(n_th),)])
    _loft(bm, rings, 0, True); vb, vt = bm.verts.new(p0 - ax * 0.0018), bm.verts.new(p0 + ax * length)
    for it in range(n_th): bm.faces.new((vb, rings[0][(it + 1) % n_th], rings[0][it])).smooth = bm.faces.new((vt, rings[-1][it], rings[-1][(it + 1) % n_th])).smooth = True

def _build_muzzle_vfx(lane: int, y_lane: float, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """3 nested chaotic multi-lobe star/crown plasma blasts (x_max<=6.5cm, visible_diffuse=False) + 64 sparks + 2.2W rim glint."""
    m_fire = mats.get("muzzle_fireball") or _feathered_vfx_mat("FB_AgXFireBlast", (1.0, 0.22, 0.003, 1.0), (1.0, 0.72, 0.06, 1.0), 8.5, 2.6, 26.0, 0.85)
    m_spark = mats.get("muzzle_spark") or mats.get("gold_glow") or _feathered_vfx_mat("FB_MuzzleSpark", (1.0, 0.56, 0.04, 1.0), (1.0, 0.84, 0.24, 1.0), 9.5, 1.4, 30.0)
    f_fire, f_peak, f_end = (C.EV["shot1_fire"], 22, 32) if lane == 1 else (C.EV["shot2_fire"], 1146, 1152)
    root = bpy.data.objects.new(f"VFX_MuzzleRoot_L{lane}", None); root.location = Vector((C.X_MUZZLE + 0.002, y_lane, 0.0)); col.objects.link(root)
    shell_specs = (
        (-0.005, 0.028, 0.011, 5, 0.4, 0.96, ((10, 0.42, 0.026, 0.0072), (82, 0.34, 0.032, 0.0085), (155, 0.48, 0.024, 0.0068), (224, 0.38, 0.030, 0.0080), (302, 0.45, 0.027, 0.0075))),
        (-0.004, 0.039, 0.014, 6, 2.1, 1.00, ((28, 0.36, 0.042, 0.0105), (92, 0.52, 0.036, 0.0095), (144, 0.30, 0.045, 0.0112), (206, 0.48, 0.038, 0.0098), (268, 0.34, 0.044, 0.0110), (332, 0.44, 0.035, 0.0092))),
        (-0.002, 0.059, 0.013, 5, 4.3, 1.02, ((54, 0.32, 0.052, 0.0128), (124, 0.46, 0.044, 0.0112), (186, 0.28, 0.055, 0.0135), (252, 0.44, 0.046, 0.0118), (318, 0.36, 0.050, 0.0125))),
    )
    shells: list[bpy.types.Object] = []
    for idx, (x0, length, r_max, n_fk, ph, s_peak, petals) in enumerate(shell_specs):
        bm_s, n_u, n_th, rings = bmesh.new(), 18, 32, []
        for iu in range(1, n_u):
            u = iu / float(n_u); prof = (0.32 + 0.68 * math.sin(min(1.0, u / 0.28) * math.pi * 0.5)) * (max(0.0, 1.0 - u) ** (1.85 if idx == 2 else 1.45))
            oy, oz = (0.0042 * (u ** 1.4) * math.cos(ph), 0.0042 * (u ** 1.4) * math.sin(ph)) if idx == 2 else (0.0, 0.0)
            rings.append([bm_s.verts.new((x0 + u * length, oy + rad * math.cos(th), oz + rad * math.sin(th))) for it in range(n_th) for th in ((2.0 * math.pi * it) / float(n_th),) for jag in (0.55 + 0.45 * math.sin(n_fk * th + ph + 2.4 * u) * math.cos((n_fk - 2) * th - ph * 0.7),) for rad in (max(0.0004, r_max * prof * (0.45 + 0.95 * jag)),)])
        _loft(bm_s, rings, 0, True); vb, vt = bm_s.verts.new((x0 - 0.002, 0.0, 0.0)), bm_s.verts.new((x0 + length, 0.0042 * math.cos(ph) if idx == 2 else 0.0, 0.0042 * math.sin(ph) if idx == 2 else 0.0))
        for it in range(n_th): bm_s.faces.new((vb, rings[0][(it + 1) % n_th], rings[0][it])).smooth = bm_s.faces.new((vt, rings[-1][it], rings[-1][(it + 1) % n_th])).smooth = True
        for pi, (deg, ax_x, plen, prad) in enumerate(petals):
            phi = math.radians(deg + (19.0 if lane == 2 else 0.0))
            _add_flame_lobe(bm_s, Vector((0.003 + 0.0025 * idx + 0.0015 * (pi % 3), 0.0, 0.0)), Vector((ax_x, math.cos(phi), math.sin(phi))), plen, prad, ph + pi * 1.37)
        sh = _finish(f"VFX_MuzzleFlameShell_L{lane}_{idx}", bm_s, [m_fire], col, root, shadow=False)
        sh.visible_camera = sh.visible_glossy = True; sh.visible_diffuse = sh.visible_shadow = sh.visible_transmission = False
        for fr in range(f_fire - 1, f_end + 2):
            env = 0.02 if (fr < f_fire or fr > f_end) else (C.lerp(0.52, 1.0, C.smoothstep(float(f_fire), float(f_peak), float(fr))) if fr <= f_peak else C.lerp(1.0, 0.08, C.smoothstep(float(f_peak), float(f_end), float(fr))))
            sc_v = max(0.02, s_peak * env); _kf(sh, fr, rot=Euler(((fr - f_fire) * (0.14 + 0.06 * idx), 0.0, 0.0), "XYZ"), sc=Vector((sc_v, sc_v, sc_v)))
        _seal(sh, [(f_fire, f_end)]); shells.append(sh)
    bm_sp = bmesh.new(); sr = [bm_sp.verts.new((0.0, 0.00075 * math.cos(a), 0.00075 * math.sin(a))) for a in ((2.0 * math.pi * i) / 6 for i in range(6))]
    sf, sb = bm_sp.verts.new((0.028, 0.0, 0.0)), bm_sp.verts.new((-0.014, 0.0, 0.0))
    for i in range(6): bm_sp.faces.new((sf, sr[i], sr[(i + 1) % 6])).smooth = bm_sp.faces.new((sb, sr[(i + 1) % 6], sr[i])).smooth = True
    sp_mesh, rng_sp, sparks = _bm_mesh(f"VFX_SparkTpl_L{lane}", bm_sp, [m_spark]), random.Random(8801 if lane == 1 else 8802), []
    for idx in range(64):
        so = bpy.data.objects.new(f"VFX_MuzzleSpark_L{lane}_{idx:02d}", sp_mesh); so.parent = root
        so.visible_camera = so.visible_glossy = True; so.visible_diffuse = so.visible_shadow = so.visible_transmission = False; col.objects.link(so)
        fs0 = f_fire + (idx % (4 if lane == 1 else 7)); cone_a = rng_sp.uniform(0.04, 0.34) if (idx % 11 < 5) else rng_sp.uniform(0.28, 0.82); phi = rng_sp.uniform(0.0, 6.283)
        fs1, spd = min(f_end + (5 if lane == 1 else 6), fs0 + rng_sp.randint(9, 15 if lane == 1 else 16)), rng_sp.uniform(1.45, 3.85) if lane == 1 else rng_sp.uniform(1.35, 3.40)
        vel = Vector((math.cos(cone_a) * spd, math.sin(cone_a) * math.cos(phi) * spd, math.sin(cone_a) * math.sin(phi) * spd))
        so.rotation_euler, l_sc, r_sc = Vector((1.0, 0.0, 0.0)).rotation_difference(vel.normalized()).to_euler("XYZ"), rng_sp.uniform(0.55, 2.25), rng_sp.uniform(0.45, 1.15)
        for fr in sorted(set((fs0, min(fs1, f_peak), max(fs0 + 1, fs1 - 3), fs1))):
            t, fd = max(0.0, (fr - fs0) / float(C.FPS)), max(0.15, 1.0 - C.smoothstep(float(fs1 - 4), float(fs1), float(fr)))
            _kf(so, fr, loc=Vector((0.008, 0.0, 0.0)) + vel * t + Vector((0.0, 0.0, -0.85 * t * t)), sc=Vector((l_sc * fd, r_sc * fd, r_sc * fd)))
        _seal(so, [(fs0, fs1)]); sparks.append(so)
    ld = bpy.data.lights.new(f"Light_MuzzleFlash_L{lane}", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.36, 0.05), 0.015, 0.0
    lobj = bpy.data.objects.new(f"Light_MuzzleFlash_L{lane}", ld); col.objects.link(lobj)
    lobj.location, lobj.visible_camera, lobj.visible_glossy, lobj.visible_transmission = Vector((C.X_MUZZLE + 0.012, y_lane, 0.004)), False, False, False
    for fr, en in ((1, 0.0), (f_fire - 1, 0.0), (f_fire, 1.6), (f_peak, 2.2), (f_peak + 3, 1.0), (f_end, 0.2), (f_end + 2, 0.0), (C.TOTAL_FRAMES, 0.0)):
        if 1 <= fr <= C.TOTAL_FRAMES: ld.energy = en; ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"root": root, "shells": shells, "sparks": sparks, "light": lobj}

def _make_shred_templates(m_shred: Any) -> list[bpy.types.Mesh]:
    """7 varied 3.4-33mm crisp golden-backlit white torn TP snow specks, flakes & curled ribbons (ZERO dust discs/spheres)."""
    specs = (("SnowTpl_FineSpeck", 0.0034, 0.0028, 1, 1, 0.0005, 0.25, 0.32), ("SnowTpl_MicroChip", 0.0054, 0.0045, 2, 2, 0.0012, 0.42, 0.30),
             ("SnowTpl_Confetti", 0.0098, 0.0078, 3, 2, 0.0022, 0.65, 0.28), ("SnowTpl_TornFlake", 0.0165, 0.0138, 4, 3, 0.0036, 0.92, 0.28),
             ("SnowTpl_PerfStrip", 0.0235, 0.0085, 5, 2, 0.0044, 1.45, 0.24), ("SnowTpl_SpiralStrip", 0.0285, 0.0062, 6, 2, 0.0054, 2.35, 0.22),
             ("SnowTpl_RaggedRibbon", 0.0330, 0.0102, 6, 2, 0.0048, 1.55, 0.26))
    meshes: list[bpy.types.Mesh] = []
    for name, lx, ly, nx, ny, curl, twist, jag in specs:
        bm = bmesh.new()
        g = [[bm.verts.new((u * lx * ej, yy * math.cos(u * twist) - zz * math.sin(u * twist), yy * math.sin(u * twist) + zz * math.cos(u * twist))) for iy in range(ny + 1) for v in ((iy / float(ny)) - 0.5,) for ej in (1.0 + jag * math.sin(ix * 2.7 + iy * 3.9) if (ix in (0, nx) or iy in (0, ny)) else 1.0,) for yy, zz in ((v * ly * ej * (1.0 - 0.28 * ((2.0 * abs(u)) ** 1.5)), curl * math.sin(u * math.pi * 2.3) + 0.0014 * math.cos(v * math.pi * 2.0)),)] for ix in range(nx + 1) for u in ((ix / float(nx)) - 0.5,)]
        for ix in range(nx):
            for iy in range(ny): bm.faces.new((g[ix][iy], g[ix + 1][iy], g[ix + 1][iy + 1], g[ix][iy + 1])).smooth = True
        meshes.append(_bm_mesh(name, bm, [m_shred]))
    return meshes

def _hits_plaque16(pt: tuple[float, float, float], cam1214: dict[str, Any]) -> bool:
    px, py, pz = pt
    if 1.62 <= px <= 1.88 and -0.15 <= py <= 0.42 and 0.055 <= pz <= 0.215: return True
    nx, ny, depth = QA.project_world_to_ndc(pt, cam1214["loc"], cam1214["tgt"], cam1214["lens"], cam1214["roll_deg"])
    return depth > 0.05 and (-0.79 <= nx <= 0.05) and (0.15 <= ny <= 0.57)

def _build_snow_shreds(lane: int, y_lane: float, templates: list[bpy.types.Mesh], col: Any) -> list[bpy.types.Object]:
    """Crisp sunlit white torn TP snow (L1 180 locked; L2 causality >= 1175 & 48 tight horizontal +X R16 exit-cone fibers)."""
    rng, z_fl, shreds, g_i, cam1214 = random.Random(5011 if lane == 1 else 5026), C.Z_BENCH_TOP + 0.0025, [], 0, C.camera_pose_at(1214.0)
    waves = ((76, 96, 127, 215, -0.01, 0.17, 0.72, 2.00, 0.98, 5, 0.026), (104, 282, 335, 415, 0.24, 0.78, 0.76, 1.85, 1.28, 5, 0.032)) if lane == 1 else ((56, 1175, 1195, 1236, -0.01, 0.16, 1.80, 2.40, 1.55, 4, 0.042), (48, 1205, 1214, 1260, 1.820, 1.858, 1.45, 2.25, 1.12, 4, 0.014))
    for cnt, fs0, fs1, fmax, xa, xb, grav, drag, spd, step, rad0 in waves:
        is_p16 = (lane == 2 and fs0 >= 1200)
        for i in range(cnt):
            u = i / float(max(1, cnt - 1))
            f_sp = max(fs0, min(fs1, int(C.lerp(float(fs0), float(fs1), u)) + (0 if is_p16 else rng.randint(-1, 1))))
            f_end = min(fmax, max(f_sp + 22, f_sp + rng.randint(46 if is_p16 else 55, 72 if is_p16 else 96)))
            tpl_i = (0, 1, 4, 5, 6, 1, 4, 5)[i % 8] if is_p16 else (g_i % len(templates))
            obj = bpy.data.objects.new(f"VFX_SnowShred_L{lane}_{g_i:03d}", templates[tpl_i])
            sc = (0.58 * (rng.uniform(1.10, 1.55) if tpl_i <= 1 else rng.uniform(0.58, 0.90))) if is_p16 else rng.uniform(0.68, 1.52)
            obj.scale = Vector((sc * 1.18, sc * rng.uniform(0.44, 0.70), sc * 0.85)) if is_p16 else Vector((sc, sc * rng.uniform(0.75, 1.28), sc))
            obj.visible_shadow = False; col.objects.link(obj)
            for _try in range(96 if is_p16 else 1):
                ang, vr = rng.uniform(0.0, 6.283), (rng.uniform(0.14, 0.52) if is_p16 else rng.uniform(0.28, 0.92)) * spd
                vx, vy = (rng.uniform(0.45, 1.42) if is_p16 else rng.uniform(-0.32, 0.78)) * spd, math.cos(ang) * vr * (0.52 if is_p16 else 1.0)
                vz = (math.sin(ang) * vr * 0.34 + rng.uniform(-0.08, 0.24) * spd) if is_p16 else (math.sin(ang) * vr + rng.uniform(0.26, 0.72) * spd)
                r_init = rng.uniform(rad0 * (0.40 if is_p16 else 0.55), rad0 * (1.15 if is_p16 else 1.25))
                p0 = (C.lerp(xa, xb, u) + rng.uniform(-0.008 if is_p16 else -0.025, 0.010 if is_p16 else 0.025), y_lane + math.cos(ang) * r_init, math.sin(ang) * r_init * (0.65 if is_p16 else 0.85) + (rng.uniform(-0.008, 0.016) if is_p16 else 0.014))
                r0, w, ph = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)), (rng.uniform(-14, 14), rng.uniform(-14, 14), rng.uniform(-14, 14)), rng.uniform(0, 6.28)
                if (not is_p16) or all((not _hits_plaque16(pt, cam1214)) and (-0.042 <= pt[2] <= (0.070 if fc == 1214 else 0.072)) and (fc != 1214 or (1.82 <= pt[0] <= 2.02 and not (pt[0] < 1.852 and pt[1] < y_lane - 0.004 and abs(pt[2]) < 0.032))) for fc in (1213, 1214, 1215) if fc >= f_sp for t in ((fc - f_sp) / float(C.FPS),) for di, fl in (((1.0 - math.exp(-drag * t)) / drag, min(1.0, t * 2.2)),) for pt in ((p0[0] + vx * di + 0.006 * math.sin(t * 7.8 + ph) * fl, p0[1] + vy * di + 0.007 * math.cos(t * 6.4 + ph) * fl, max(z_fl, p0[2] + vz * di - 0.5 * grav * t * t)),)):
                    break
            else:
                p0, vx, vy, vz = (C.lerp(1.832, 1.895, u), y_lane + 0.018 * ((i % 3) - 1), -0.014 + 0.014 * (i % 5)), 0.75, 0.06 * ((i % 3) - 1), 0.08
            fl_amp = (0.006, 0.007) if is_p16 else (0.014, 0.016)
            for fr in sorted(set([f_sp, f_end] + list(range(f_sp, f_end + 1, step)) + ([1213, 1214, 1215] if is_p16 else []))):
                if not (f_sp <= fr <= f_end): continue
                t = (fr - f_sp) / float(C.FPS); di, fl = (1.0 - math.exp(-drag * t)) / drag, min(1.0, t * 2.2)
                _kf(obj, fr, Vector((p0[0] + vx * di + fl_amp[0] * math.sin(t * 7.8 + ph) * fl, p0[1] + vy * di + fl_amp[1] * math.cos(t * 6.4 + ph) * fl, max(z_fl, p0[2] + vz * di - 0.5 * grav * t * t))), Euler((r0[0] + w[0] * di, r0[1] + w[1] * di, r0[2] + w[2] * di), "XYZ"))
            _seal(obj, [(f_sp, f_end)]); shreds.append(obj); g_i += 1
    return shreds

def _build_pass16_speed_streaks(col: Any, mats: dict[str, Any]) -> bpy.types.Object:
    """4 slender undulating cyan-white wake filaments tapered BOTH ends (max r~1.35mm, 4.5cm leading fade, bell-curve alpha<=0.38)."""
    m = bpy.data.materials.get("Mat_VFX_SupersonicSlipstream") or bpy.data.materials.new("Mat_VFX_SupersonicSlipstream")
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); n, lk = nt.nodes.new, nt.links.new
    out, tc, sep, mrh, mrt, geo, dot_v = n("ShaderNodeOutputMaterial"), n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeMapRange"), n("ShaderNodeMapRange"), n("ShaderNodeNewGeometry"), n("ShaderNodeVectorMath")
    pwh, pwt, bell, ab, epw, mul, mg = (n("ShaderNodeMath") for _ in range(7))
    cm, em, tr, ms, lp, sh = n("ShaderNodeMix"), n("ShaderNodeEmission"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader"), n("ShaderNodeLightPath"), n("ShaderNodeMixShader")
    dot_v.operation, mrh.clamp, mrt.clamp = "DOT_PRODUCT", True, True
    mrh.inputs["From Min"].default_value, mrh.inputs["From Max"].default_value, mrh.inputs["To Min"].default_value, mrh.inputs["To Max"].default_value = -0.067, -0.022, 1.0, 0.0
    mrt.inputs["From Min"].default_value, mrt.inputs["From Max"].default_value = -0.205, -0.060
    pwh.operation, pwh.use_clamp, pwh.inputs[1].default_value, pwt.operation, pwt.use_clamp, pwt.inputs[1].default_value = "POWER", True, 1.35, "POWER", True, 1.45
    bell.operation, bell.use_clamp, ab.operation, ab.use_clamp = "MULTIPLY", True, "ABSOLUTE", True
    epw.operation, epw.use_clamp, epw.inputs[1].default_value, mul.operation, mul.use_clamp = "POWER", True, 1.65, "MULTIPLY", True
    mg.operation, mg.use_clamp, mg.inputs[1].default_value, cm.data_type, cm.inputs[6].default_value, cm.inputs[7].default_value, em.inputs["Strength"].default_value = "MULTIPLY", True, 0.38, "RGBA", (0.24, 0.86, 1.0, 1.0), (0.74, 0.96, 1.0, 1.0), 3.6
    for a, b in ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], mrh.inputs["Value"]), (sep.outputs["X"], mrt.inputs["Value"]), (mrh.outputs["Result"], pwh.inputs[0]), (mrt.outputs["Result"], pwt.inputs[0]), (pwh.outputs["Value"], bell.inputs[0]), (pwt.outputs["Value"], bell.inputs[1]), (geo.outputs["Normal"], dot_v.inputs[0]), (geo.outputs["Incoming"], dot_v.inputs[1]), (dot_v.outputs["Value"], ab.inputs[0]), (ab.outputs["Value"], epw.inputs[0]), (bell.outputs["Value"], mul.inputs[0]), (epw.outputs["Value"], mul.inputs[1]), (mul.outputs["Value"], mg.inputs[0]), (bell.outputs["Value"], cm.inputs[0]), (cm.outputs[2], em.inputs["Color"]), (mg.outputs["Value"], ms.inputs["Fac"]), (tr.outputs["BSDF"], ms.inputs[1]), (em.outputs["Emission"], ms.inputs[2]), (lp.outputs["Is Shadow Ray"], sh.inputs["Fac"]), (ms.outputs["Shader"], sh.inputs[1]), (tr.outputs["BSDF"], sh.inputs[2]), (sh.outputs["Shader"], out.inputs["Surface"])): lk(a, b)
    bm, n_u, n_seg = bmesh.new(), 28, 10
    for x0, length, r_off, deg, wph, wfq in ((-0.022, 0.132, 0.0085, 24.0, 0.4, 2.3), (-0.022, 0.186, 0.0125, 128.0, 1.9, 2.6), (-0.022, 0.162, 0.0105, 224.0, 3.5, 2.1), (-0.022, 0.122, 0.0145, 318.0, 5.1, 2.8)):
        th0, rings = math.radians(deg), []
        for iu in range(1, n_u):
            u = iu / float(n_u); rad = max(0.00010, 0.00185 * C.smoothstep(0.0, 0.045, u * length) * (max(0.0, 1.0 - u) ** 1.35))
            th_u, rr_u, ew = th0 + 0.35 * u, r_off + 0.0075 * (max(0.0, u) ** 1.25), min(1.0, u * 3.5)
            cy, cz = rr_u * math.cos(th_u) + 0.0030 * ew * math.sin(2.0 * math.pi * wfq * u + wph), rr_u * math.sin(th_u) + 0.0030 * ew * math.cos(2.0 * math.pi * wfq * u + wph * 0.8)
            rings.append([bm.verts.new((x0 - u * length, cy + rad * math.cos(a), cz + rad * math.sin(a))) for a in ((2.0 * math.pi * i) / n_seg for i in range(n_seg))])
        _loft(bm, rings, 0, True); th1, rr1 = th0 + 0.35, r_off + 0.0075
        vf, vb = bm.verts.new((x0, r_off * math.cos(th0), r_off * math.sin(th0))), bm.verts.new((x0 - length - 0.002, rr1 * math.cos(th1) + 0.0030 * math.sin(2.0 * math.pi * wfq + wph), rr1 * math.sin(th1) + 0.0030 * math.cos(2.0 * math.pi * wfq + wph * 0.8)))
        for i in range(n_seg): bm.faces.new((vf, rings[0][i], rings[0][(i + 1) % n_seg])).smooth = bm.faces.new((vb, rings[-1][(i + 1) % n_seg], rings[-1][i])).smooth = True
    streaks = _finish("VFX_Pass16_SpeedStreaks_L2", bm, [m], col, shadow=False); streaks.visible_diffuse = streaks.visible_shadow = streaks.visible_transmission = False
    for fr in range(1202, 1235, 2):
        st, env = C.bullet2_state_at(float(fr)), C.smoothstep(1202.0, 1210.0, float(fr)) * (1.0 - C.smoothstep(1222.0, 1234.0, float(fr)))
        _kf(streaks, fr, loc=Vector((st["nose_x"], C.Y_LANE2, 0.0)), sc=Vector((max(0.05, env), max(0.05, env), max(0.05, env))))
    _seal(streaks, [(1202, 1234)]); return streaks

def build_bullets_and_vfx(scene: bpy.types.Scene, mats: dict[str, Any]) -> dict[str, Any]:
    """Build .50 AE mushrooming JHP bullets, 12-disc accordion brake plugs, star/crown muzzle blasts, 308 TP snow & wakes."""
    col = _ensure_col(scene, "Hero_Bullets_VFX")
    b1, b2 = _build_50ae_jhp_bullet(1, col, mats), _build_50ae_jhp_bullet(2, col, mats)
    plug1, plug2 = _build_cellulose_brake_plug(1, b1["root"], col, mats), _build_cellulose_brake_plug(2, b2["root"], col, mats)
    mf1, mf2 = _build_muzzle_vfx(1, C.Y_LANE1, col, mats), _build_muzzle_vfx(2, C.Y_LANE2, col, mats)
    tpls = _make_shred_templates(_mat(mats, ("snow_shred", "tp_2ply_outer"), "FB_SnowShred", (0.97, 0.96, 0.94, 1.0), 0.0, 0.82, sss=0.25))
    shreds1, shreds2 = _build_snow_shreds(1, C.Y_LANE1, tpls, col), _build_snow_shreds(2, C.Y_LANE2, tpls, col)
    return {"bullet1_root": b1["root"], "bullet2_root": b2["root"], "bullets": [b1, b2], "brake_plugs": [plug1, plug2],
            "muzzle_flashes": [mf1, mf2], "snow_shreds": {"lane1": shreds1, "lane2": shreds2}, "cyan_wake": _build_pass16_speed_streaks(col, mats)}
