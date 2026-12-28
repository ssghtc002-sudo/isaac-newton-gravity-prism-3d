"""p18_v5q2_act1_cola.py — S3-18 V5Q4 Ballistic Wave-Decay Cola Crowns, Backlit Mist Plumes, Fine Droplets & Puddles (<=345L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p18_v5_soda_vfx as V5SD, studio_animation as SA, studio_v5_hard_surface as V5HS  # noqa: E402


def _hide_prefix(prefixes: tuple[str, ...]) -> int:
    cnt = 0
    for ob in list(bpy.data.objects):
        if ob.name.startswith(prefixes):
            ob.animation_data_clear(); ob.hide_viewport = ob.hide_render = True; cnt += 1
    return cnt


def _can_active_wins(C: Any, idx: int) -> list[tuple[int, int]]:
    act, in_s, ss, emax = [], False, 1, (636 if idx == 0 else 530)
    for fr in range(200, emax + 1):
        vis = float(C.can_burst_weight(idx, fr)) > 0.005 and (fr <= 528 or (idx == 0 and 624 <= fr <= 636))
        if vis and not in_s: in_s, ss = True, fr
        elif (not vis) and in_s: act.append((ss, fr - 1)); in_s = False
    if in_s: act.append((ss, emax))
    return act


def _ballistic_wave_state(C: Any, idx: int, fr: int) -> tuple[float, float, float, float, float]:
    """True ballistic sequential wave `(sxy_crown, sz_crown, dz_crown, s_mist, s_spray)` with rise(18f)->peak(12f)->collapse(42f)."""
    ev, rew0, rew1 = C.EV, int(C.EV["rewind_start"]), int(C.EV["rewind_end"])
    if fr >= rew0:
        w = max(0.0, float(C.can_burst_weight(idx, fr)))
        if fr <= rew1:
            # Smoothly unwind from end-of-Pass-1 collapsed height at rew0 back to 0 at rew1
            e0 = _ballistic_wave_state(C, idx, rew0 - 1)
            u_r = SA.smoothstep(float(rew0), float(rew1), float(fr))
            fade = max(0.0, 1.0 - SA.smoothstep(0.0, 0.90, u_r + (8 - idx) * 0.06 - 0.25))
            return (0.06 + (e0[0] - 0.06) * fade, 0.05 + (e0[1] - 0.05) * fade, e0[2] * fade, 0.08 + (e0[3] - 0.08) * fade, 0.08 + (e0[4] - 0.08) * fade)
        return (0.08 + 0.92 * (w ** 0.72), 0.06 + 1.02 * (w ** 0.85), 0.012 * w, 0.10 + 0.95 * w, 0.08 + 0.96 * w)
    fh = float(C.can_hit_frame_pass1(idx))
    dt = float(fr) - fh
    if dt <= 0.0:
        return (0.06, 0.05, 0.0, 0.08, 0.06)
    # Rise (0..18f) -> Peak hold (18..30f) -> Gravity collapse (30..82f) -> Low settling wash (82..150f)
    u_rise = SA.smoothstep(0.0, 18.0, dt)
    u_peak = SA.smoothstep(18.0, 30.0, dt)
    u_fall = SA.smoothstep(30.0, 82.0, dt)
    u_tail = SA.smoothstep(82.0, 150.0, dt)
    h_val = u_rise * (1.0 - 0.03 * u_peak) * (1.0 - 0.72 * u_fall) * (1.0 - 0.68 * u_tail)
    sxy = (0.14 + 0.80 * (u_rise ** 0.72) + 0.14 * u_peak) * (1.0 - 0.34 * u_fall) * (1.0 - 0.36 * u_tail)
    sz = max(0.05, 0.04 + 1.10 * h_val)
    dz = 0.024 * u_rise - 0.042 * u_fall - 0.022 * u_tail
    # Fine backlit aerosol mist rises & expands softly as crown peaks then disperses outward
    s_mist = max(0.08, 0.14 + 0.94 * u_rise + 0.24 * u_fall - 0.72 * u_tail)
    # Fine spray droplets arc high on eruption then rain downward & thin out
    s_spray = max(0.08, 0.12 + 0.98 * u_rise + 0.16 * u_peak - 0.56 * u_fall - 0.32 * u_tail)
    return (max(0.10, sxy), sz, dz, s_mist, s_spray)


def _make_cola_explosion_mats() -> tuple[Any, Any, Any, Any]:
    """Deep Beer-Lambert mahogany-amber cola, delicate backlit feathered aerosol mist, subtle foam core & wet tabletop puddle."""
    m_c = bpy.data.materials.get("Mat_VFX_P18_V5Q2_ColaCrown") or bpy.data.materials.new("Mat_VFX_P18_V5Q2_ColaCrown")
    m_c.use_nodes = True; nt = m_c.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tr, lp, va = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeVolumeAbsorption"))
    for k, v in (("Base Color", (0.36, 0.115, 0.018, 1.0)), ("Metallic", 0.0), ("Roughness", 0.028), ("IOR", 1.333), ("Transmission Weight", 0.96), ("Specular IOR Level", 0.58), ("Coat Weight", 0.65), ("Coat Roughness", 0.016)):
        if k in bs.inputs: bs.inputs[k].default_value = v
    tr.inputs["Color"].default_value = (0.58, 0.24, 0.06, 1.0)
    nt.links.new(V5SD._mix_sh(nt, lp.outputs["Is Shadow Ray"], bs.outputs["BSDF"], tr.outputs["BSDF"]), out.inputs["Surface"])
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.20, 0.052, 0.010, 1.0), 42.0
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])

    # Delicate backlit feathered translucent carbonated mist/spray plume (|N.I|^2.45 * 3D noise, peak alpha <= 0.24 — ZERO solid beige bean blobs!)
    m_mist = bpy.data.materials.get("Mat_VFX_P18_V5Q4_ColaMistPlume") or bpy.data.materials.new("Mat_VFX_P18_V5Q4_ColaMistPlume")
    m_mist.use_nodes = True; ntm = m_mist.node_tree; ntm.nodes.clear(); nm_ = ntm.nodes.new
    om, trm, trlm, bsm, lpm, geom, dotm, tcm, n1m, n2m = (nm_(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfTranslucent", "ShaderNodeBsdfPrincipled",
        "ShaderNodeLightPath", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeTexCoord",
        "ShaderNodeTexNoise", "ShaderNodeTexNoise",
    ))
    dotm.operation = "DOT_PRODUCT"
    n1m.inputs["Scale"].default_value, n1m.inputs["Detail"].default_value, n1m.inputs["Distortion"].default_value = 18.0, 6.0, 0.75
    n2m.inputs["Scale"].default_value, n2m.inputs["Detail"].default_value = 46.0, 4.0
    ntm.links.new(geom.outputs["Normal"], dotm.inputs[0]); ntm.links.new(geom.outputs["Incoming"], dotm.inputs[1])
    ntm.links.new(tcm.outputs["Object"], n1m.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], n2m.inputs["Vector"])
    ni_m = V5SD._mm(ntm, "POWER", V5SD._mm(ntm, "MAXIMUM", V5SD._mm(ntm, "ABSOLUTE", dotm.outputs["Value"], True), 1e-4), 2.45, True)
    turb_m = V5SD._mm(ntm, "MULTIPLY", V5SD._mr(ntm, n1m.outputs["Fac"], 0.30, 0.76, 0.0, 1.0), V5SD._mr(ntm, n2m.outputs["Fac"], 0.22, 0.80, 0.35, 1.0), True)
    alf_m = V5SD._mm(ntm, "MULTIPLY", V5SD._mm(ntm, "MULTIPLY", ni_m, turb_m, True), 0.24, True)
    for k, v in (("Base Color", (0.72, 0.44, 0.20, 1.0)), ("Metallic", 0.0), ("Roughness", 0.78), ("Specular IOR Level", 0.14)):
        if k in bsm.inputs: bsm.inputs[k].default_value = v
    trlm.inputs["Color"].default_value = (0.94, 0.68, 0.36, 1.0)
    sh_m = V5SD._mix_sh(ntm, 0.62, bsm.outputs["BSDF"], trlm.outputs["BSDF"])
    ntm.links.new(V5SD._mix_sh(ntm, lpm.outputs["Is Shadow Ray"], V5SD._mix_sh(ntm, alf_m, trm.outputs["BSDF"], sh_m), trm.outputs["BSDF"]), om.inputs["Surface"])

    # Warm translucent fizzy micro-foam for interior can cores only
    m_f = bpy.data.materials.get("Mat_VFX_P18_V5Q2_ColaFoam") or bpy.data.materials.new("Mat_VFX_P18_V5Q2_ColaFoam")
    m_f.use_nodes = True; ntf = m_f.node_tree; ntf.nodes.clear(); nf = ntf.nodes.new
    of, bsf, trlf = nf("ShaderNodeOutputMaterial"), nf("ShaderNodeBsdfPrincipled"), nf("ShaderNodeBsdfTranslucent")
    for k, v in (("Base Color", (0.52, 0.32, 0.14, 1.0)), ("Metallic", 0.0), ("Roughness", 0.56), ("Diffuse Roughness", 0.72), ("Subsurface Weight", 0.28), ("Subsurface Scale", 0.006), ("Specular IOR Level", 0.34)):
        if k in bsf.inputs: bsf.inputs[k].default_value = v
    trlf.inputs["Color"].default_value = (0.64, 0.40, 0.18, 1.0)
    ntf.links.new(V5SD._mix_sh(ntf, 0.22, bsf.outputs["BSDF"], trlf.outputs["BSDF"]), of.inputs["Surface"])

    # Glossy dark mahogany-amber tabletop spilled cola puddle shader
    m_p = bpy.data.materials.get("Mat_VFX_P18_V5Q3_ColaPuddle") or bpy.data.materials.new("Mat_VFX_P18_V5Q3_ColaPuddle")
    m_p.use_nodes = True; ntp = m_p.node_tree; ntp.nodes.clear(); np_ = ntp.nodes.new
    op, bsp, trp, lpp, vap = (np_(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeVolumeAbsorption"))
    for k, v in (("Base Color", (0.14, 0.036, 0.006, 1.0)), ("Metallic", 0.0), ("Roughness", 0.016), ("IOR", 1.333), ("Transmission Weight", 0.84), ("Specular IOR Level", 0.60), ("Coat Weight", 1.0), ("Coat Roughness", 0.010)):
        if k in bsp.inputs: bsp.inputs[k].default_value = v
    trp.inputs["Color"].default_value = (0.35, 0.14, 0.035, 1.0)
    ntp.links.new(V5SD._mix_sh(ntp, lpp.outputs["Is Shadow Ray"], bsp.outputs["BSDF"], trp.outputs["BSDF"]), op.inputs["Surface"])
    vap.inputs["Color"].default_value, vap.inputs["Density"].default_value = (0.18, 0.045, 0.008, 1.0), 48.0
    ntp.links.new(vap.outputs["Volume"], op.inputs["Volume"])
    return m_c, m_mist, m_f, m_p


def _add_fast_blob(bm_t: Any, ctr: Vector, rx: float, ry: float, rz: float, rm: Any = None, nu: int = 8, nv: int = 5, ph_w: float = -1.0) -> None:
    rgs = []
    for iv in range(1, nv):
        th = math.pi * iv / float(nv); st, ct, row = math.sin(th), math.cos(th), []
        for iu in range(nu):
            a = math.tau * iu / float(nu); ux, uy, uz = st * math.cos(a), st * math.sin(a), ct
            w = (1.0 + 0.24 * math.sin(3.0 * a + 3.5 * uz + ph_w) + 0.14 * math.cos(5.0 * a - 4.0 * uz)) if ph_w >= 0.0 else 1.0
            lv = Vector((ux * rx * w, uy * ry * w, uz * rz * w)); row.append(bm_t.verts.new(ctr + (rm @ lv if rm is not None else lv)))
        rgs.append(row)
    p_t = bm_t.verts.new(ctr + (rm @ Vector((0.0, 0.0, rz)) if rm is not None else Vector((0.0, 0.0, rz))))
    p_b = bm_t.verts.new(ctr + (rm @ Vector((0.0, 0.0, -rz)) if rm is not None else Vector((0.0, 0.0, -rz))))
    for iu in range(nu):
        i1 = (iu + 1) % nu; bm_t.faces.new((p_t, rgs[0][iu], rgs[0][i1])).smooth = True; bm_t.faces.new((rgs[-1][i1], rgs[-1][iu], p_b)).smooth = True
    for iv in range(len(rgs) - 1):
        for iu in range(nu): i1 = (iu + 1) % nu; bm_t.faces.new((rgs[iv][iu], rgs[iv + 1][iu], rgs[iv + 1][i1], rgs[iv][i1])).smooth = True


def _add_liquid_tendril(bm: Any, pts: list[Vector], r0: float, n_seg: int = 8, k_seed: int = 0) -> None:
    """Append one smooth closed tapered organic liquid tendril/ligament along 3D curve `pts`."""
    rgs, np_len = [], len(pts)
    for iu, p in enumerate(pts):
        u = iu / float(max(1, np_len - 1)); tan = (pts[min(np_len - 1, iu + 1)] - pts[max(0, iu - 1)]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        b1 = tan.cross(ref).normalized(); b2 = tan.cross(b1).normalized()
        rr = r0 * (0.42 + 0.58 * math.sin(math.pi * (0.06 + 0.88 * u))) * (1.0 - 0.58 * (u ** 1.25)) * (1.0 + 0.18 * math.sin(11.0 * u + k_seed))
        rgs.append([bm.verts.new(p + (b1 * math.cos(a) + b2 * math.sin(a)) * rr) for j in range(n_seg) for a in (math.tau * j / float(n_seg),)])
    for iu in range(np_len - 1):
        for j in range(n_seg): j1 = (j + 1) % n_seg; bm.faces.new((rgs[iu][j], rgs[iu][j1], rgs[iu + 1][j1], rgs[iu + 1][j])).smooth = True
    t0, t1 = (pts[1] - pts[0]).normalized(), (pts[-1] - pts[-2]).normalized()
    v0, v1 = bm.verts.new(pts[0] - t0 * (r0 * 0.45)), bm.verts.new(pts[-1] + t1 * (r0 * 0.35))
    for j in range(n_seg):
        j1 = (j + 1) % n_seg; bm.faces.new((v0, rgs[0][j1], rgs[0][j])).smooth = True; bm.faces.new((rgs[-1][j], rgs[-1][j1], v1)).smooth = True


def _build_tabletop_cola_puddles(col: Any, m_pud: Any, C: Any, tf: int) -> int:
    """3D glossy dark mahogany-amber cola puddles & radial splatter stains seated flush on wooden tabletop Z_TABLE_TOP."""
    for ob in [o for o in list(bpy.data.objects) if o.name.startswith("VFX_P18_V5Q3_TablePuddle")]:
        bpy.data.objects.remove(ob, do_unlink=True)
    zt, ev, created = float(C.Z_TABLE_TOP), C.EV, 0
    specs = (
        (0, 0.115, -0.020, 0.088, 0.072), (1, -0.105, 0.015, 0.082, 0.068), (2, 0.145, 0.010, 0.105, 0.080),
        (4, 0.125, -0.005, 0.118, 0.092), (5, -0.118, 0.012, 0.095, 0.078), (7, 0.138, 0.018, 0.110, 0.084), (8, 0.110, 0.032, 0.086, 0.074),
    )
    for pi, (ci, dx, dy, rx, ry) in enumerate(specs):
        rng, bm, ns, nr = random.Random(9600 + pi), bmesh.new(), 32, 5
        ph = rng.uniform(0.0, math.tau); rgs = []
        for ir in range(1, nr + 1):
            u = ir / float(nr); h_z = 0.0004 + 0.0017 * ((1.0 - (u ** 3.2)) ** 0.55); row = []
            for k in range(ns):
                a = math.tau * k / float(ns)
                w = 1.0 + 0.24 * math.sin(3.0 * a + ph) + 0.16 * math.cos(5.0 * a - 1.4 * ph) + 0.09 * math.sin(7.0 * a + 2.1)
                row.append(bm.verts.new((rx * u * w * math.cos(a), ry * u * w * math.sin(a), h_z)))
            rgs.append(row)
        vc = bm.verts.new((0.0, 0.0, 0.0022))
        for k in range(ns): bm.faces.new((vc, rgs[0][k], rgs[0][(k + 1) % ns])).smooth = True
        for ir in range(nr - 1):
            for k in range(ns):
                k1 = (k + 1) % ns; bm.faces.new((rgs[ir][k], rgs[ir][k1], rgs[ir + 1][k1], rgs[ir + 1][k])).smooth = True
        for _ in range(14):
            a_s, d_s = rng.uniform(0.0, math.tau), rng.uniform(1.05, 1.85)
            rr_s, el_s = rng.uniform(0.0035, 0.0115), rng.uniform(1.15, 2.30)
            cx_s, cy_s, rm_s = rx * d_s * math.cos(a_s), ry * d_s * math.sin(a_s), Matrix.Rotation(a_s, 3, "Z")
            pts_d = [bm.verts.new(Vector((cx_s, cy_s, 0.0006)) + (rm_s @ Vector((rr_s * el_s * math.cos(b), rr_s * math.sin(b), 0.0)))) for b in (math.tau * j / 10.0 for j in range(10))]
            vc_d = bm.verts.new((cx_s, cy_s, 0.0014))
            for j in range(10): bm.faces.new((vc_d, pts_d[j], pts_d[(j + 1) % 10])).smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        nm = f"VFX_P18_V5Q3_TablePuddle_{pi + 1:02d}"
        me = bpy.data.meshes.new(f"Mesh_{nm}"); me.materials.append(m_pud); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nm, me); ob.visible_shadow = False; col.objects.link(ob)
        sub = ob.modifiers.new("SmoothPuddle", "SUBSURF"); sub.levels, sub.render_levels = 0, 2
        ob.location = Vector((dx, float(C.can_center_y(ci)) + dy, zt))
        fh = int(round(C.can_hit_frame_pass1(ci))) + 8
        for fr, sc in ((1, 0.02), (fh, 0.02), (fh + 28, 0.92), (432, 1.08), (int(ev["rewind_start"]), 1.08), (int(ev["rewind_end"]) - 4, 0.02), (636, 0.02), (660, 0.85), (1182, 0.95)):
            ob.scale = Vector((sc, sc, 1.0)); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(fh, int(ev["rewind_end"]) - 6), (637, 1182)], total_frames=tf)
        created += 1
    return created


def _upgrade_act1_explosion_and_varied_cans(col: Any, soda: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Ballistic rise->peak->collapse splash wave, ±18deg twisted asymmetric crowns, backlit mist plumes & 220 fine droplets."""
    hid = _hide_prefix(("V42_P18_ColaArcs_", "VFX_P18_ColaSpray_", "V4_P18_ColaSprayC", "V4_P18_DebrisC11", "VFX_P18_V5Q2_ColaFoam_"))
    for mat in list(bpy.data.materials):
        if "Can_Dark_Interior" in mat.name:
            V5HS.upgrade_metal_pbr_v5(mat, "aluminum_6061", "RADIAL", "Z", bevel_r=0.0004, oil_coat=0.45, r_range=(0.15, 0.28), aniso=0.52, f0_override=(0.76, 0.78, 0.80), f82_override=(0.95, 0.96, 0.98))
    m_cola, m_mist, m_foam, m_pud = _make_cola_explosion_mats()
    cans = list(soda.get("cans") or ()) if isinstance(soda, dict) else [bpy.data.objects.get(f"P18_SodaCan_{i + 1:02d}") for i in range(12)]
    kfs_can = sorted({1, 200, 432, 436, 526, 536, 620, 636, 637, 1014, 1015, tf} | set(range(202, 530, 3)))
    varied = 0
    for idx in range(9):
        ob = cans[idx] if idx < len(cans) else None
        if ob is None or ob.type != "MESH" or not ob.data or not ob.data.shape_keys: continue
        rng, sk = random.Random(9100 + idx), ob.data.shape_keys.key_blocks.get("Burst")
        if sk is not None:
            bias_x, z_off, bulge_m, top_tilt = rng.uniform(-0.008, 0.008), rng.uniform(-0.013, 0.013), rng.uniform(0.82, 1.38), rng.uniform(-0.14, 0.14)
            ph = rng.uniform(0.0, math.tau)
            for vi, kv in enumerate(sk.data):
                bv = ob.data.vertices[vi].co; d = kv.co - bv; z = float(bv.z)
                if d.length > 0.0004:
                    ang = math.atan2(bv.y, bv.x)
                    asym = 1.0 + 0.34 * math.sin(2.0 * ang + ph) + 0.18 * math.cos(3.0 * ang - ph)
                    kv.co = Vector((bv.x + d.x * bulge_m * asym + bias_x * min(1.0, d.length * 45.0), max(-0.0365, min(0.0365, bv.y + d.y * bulge_m)), max(0.002, min(0.116, bv.z + d.z * bulge_m + z_off * min(1.0, d.length * 32.0)))))
                elif z > 0.092:
                    u_t = (z - 0.092) / 0.030; kv.co = Vector((bv.x + bias_x * 0.65 * u_t, bv.y, z + top_tilt * float(bv.x) * u_t))
        rx_a, ry_a, rz_a = math.radians(rng.uniform(-7.5, 7.5)), math.radians(rng.uniform(-9.5, 9.5)), math.radians(rng.uniform(-12.0, 12.0))
        dx_a, dz_a, base_loc = rng.uniform(-0.0055, 0.0055), rng.uniform(0.001, 0.0055), Vector(C.can_pos(idx))
        ob.rotation_mode = "XYZ"
        for fr in kfs_can:
            w = 0.0 if (637 <= fr <= 1014) else float(C.can_burst_weight(idx, fr))
            ob.rotation_euler = Euler((rx_a * w, ry_a * w, rz_a * w), "XYZ")
            ob.location = base_loc + Vector((dx_a * w, 0.0, dz_a * (w ** 0.7)))
            ob.keyframe_insert("rotation_euler", frame=fr); ob.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "rotation_euler"))
        SA.set_fcurve_interp(ob, "CONSTANT", frames=(636, 1014), data_paths=("location", "rotation_euler"))
        varied += 1
    cores = 0
    for idx in range(10):
        par = cans[idx] if idx < len(cans) else None
        if par is None: continue
        nm = f"VFX_P18_V5Q2_CanCore_{idx + 1:02d}"
        if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
        bm, rng = bmesh.new(), random.Random(9200 + idx)
        r_c, z0, z1 = float(C.CAN_RAD) - 0.0042, 0.009, rng.uniform(0.064, 0.084)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=r_c, radius2=r_c * 0.96, depth=z1 - z0, matrix=Matrix.Translation((0.0, 0.0, 0.5 * (z0 + z1))))
        for v in bm.verts:
            if v.co.z > z1 - 0.005: v.co.z += 0.006 * math.sin(3.0 * math.atan2(v.co.y, v.co.x) + idx)
        for f in bm.faces: f.smooth, f.material_index = True, (1 if f.calc_center_median().z > z1 - 0.010 else 0)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        me = bpy.data.meshes.new(f"Mesh_{nm}"); me.materials.append(m_cola); me.materials.append(m_foam); bm.to_mesh(me); bm.free()
        co = bpy.data.objects.new(nm, me); co.parent, co.matrix_parent_inverse, co.visible_shadow = par, Matrix.Identity(4), False; col.objects.link(co)
        SA.keyframe_visibility(co, _can_active_wins(C, idx) if idx < 9 else [(1015, 1182)], total_frames=tf); cores += 1
    # 3) Asymmetric twisted organic crowns (0.65x..1.35x heights, ±18deg tilts) + backlit aerosol mist + 220 fine glistening droplets!
    crowns = 0
    h_mults = (0.86, 1.18, 0.72, 1.28, 0.94, 1.35, 1.24, 1.30, 0.78)
    tilt_degs = ((14.0, -11.0, 18.0), (-16.0, 12.0, -42.0), (11.0, 15.0, 64.0), (-17.5, -9.0, 115.0), (16.5, 13.5, -88.0), (-13.0, 17.0, 35.0), (15.0, -14.0, 148.0), (-18.0, 10.5, -124.0), (12.5, 14.0, 72.0))
    for idx in range(9):
        by, rng, wins = float(C.can_center_y(idx)), random.Random(9450 + idx), _can_active_wins(C, idx)
        kfs = sorted({200, 294, 360, 420, 432, 436, 526, 530, 624, 636} | set(range(202, 530, 3)) | (set(range(622, 637, 2)) if idx == 0 else set()))
        hj, ph = 0.215 * h_mults[idx], rng.uniform(0.0, math.tau)
        rx_t, ry_t, rz_t = (math.radians(d) for d in tilt_degs[idx])
        # (a) Asymmetric ripped-open twisted liquid crown sheet (235..295deg arc -> ZERO uniform tulip bowl!) + 14 varied arched tendrils
        bm_cr, nr, ns = bmesh.new(), 12, 30
        a_arc = math.radians(rng.uniform(230.0, 295.0)); a_start = rng.uniform(0.0, math.tau)
        n_sp = 4 + (idx % 4); tw_r = rng.uniform(-0.85, 0.85); out_r, in_r = [], []
        for ir in range(nr):
            u = ir / float(nr - 1); wt = SA.lerp(0.0052, 0.0028, u)
            r_base = 0.020 + 0.058 * math.sin(0.64 * math.pi * (u ** 0.70))
            ro, ri = [], []
            for k in range(ns + 1):
                v_arc = k / float(ns); edge_t = max(0.0, math.sin(math.pi * v_arc)) ** 0.42
                a = a_start + a_arc * v_arc + tw_r * u
                sp = 0.34 * math.sin(n_sp * a + ph + 1.8 * u) + 0.20 * math.cos((n_sp + 3) * a - 2.2 * u)
                rad = r_base * (0.82 + 0.42 * edge_t) * (1.0 + sp * (0.25 + 0.62 * u))
                zf = -0.010 + u * hj * (0.42 + 0.58 * edge_t * (0.55 + 0.45 * max(0.0, math.sin(n_sp * a + ph)))) - 0.032 * (u ** 2.4)
                xo, yo = 0.024 * math.sin(rx_t) * u, 0.032 * u + 0.020 * math.sin(ry_t) * u
                ro.append(bm_cr.verts.new((rad * math.cos(a) + xo, rad * math.sin(a) + yo, zf)))
                ri.append(bm_cr.verts.new((max(0.006, rad - wt) * math.cos(a) + xo, max(0.006, rad - wt) * math.sin(a) + yo, zf)))
            out_r.append(ro); in_r.append(ri)
        for ir in range(nr - 1):
            for k in range(ns):
                bm_cr.faces.new((out_r[ir][k], out_r[ir][k + 1], out_r[ir + 1][k + 1], out_r[ir + 1][k])).smooth = True
                bm_cr.faces.new((in_r[ir][k + 1], in_r[ir][k], in_r[ir + 1][k], in_r[ir + 1][k + 1])).smooth = True
            bm_cr.faces.new((out_r[ir][0], out_r[ir + 1][0], in_r[ir + 1][0], in_r[ir][0])).smooth = True
            bm_cr.faces.new((in_r[ir][ns], in_r[ir + 1][ns], out_r[ir + 1][ns], out_r[ir][ns])).smooth = True
        for k in range(ns):
            bm_cr.faces.new((out_r[-1][k], out_r[-1][k + 1], in_r[-1][k + 1], in_r[-1][k])).smooth = True
            bm_cr.faces.new((in_r[0][k], in_r[0][k + 1], out_r[0][k + 1], out_r[0][k])).smooth = True
        for kt in range(14):
            az = math.tau * (kt + rng.uniform(-0.32, 0.32)) / 14.0 + 0.55 * idx
            elev, spd = rng.uniform(0.36, 1.38), rng.uniform(0.14, 0.34) * (0.78 + 0.32 * h_mults[idx])
            ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(elev), math.sin(elev)
            pts = [Vector((ca * ce * spd * t, sa * ce * spd * t + 0.028 * t, se * spd * t - 0.135 * t * t + 0.015)) for iu in range(10) for t in (0.14 + 0.86 * (iu / 9.0),)]
            _add_liquid_tendril(bm_cr, pts, rng.uniform(0.0022, 0.0052), n_seg=8, k_seed=kt + idx * 17)
        bmesh.ops.recalc_face_normals(bm_cr, faces=list(bm_cr.faces)); bm_cr.normal_update()
        # (b) Delicate backlit feathered aerosol mist plumes (soft billowing clouds — ZERO chunky beige bean blobs!)
        bm_ms = bmesh.new()
        for km in range(8):
            az, fu = rng.uniform(0.0, math.tau), rng.uniform(0.22, 1.05)
            rl = rng.uniform(0.016, 0.072) * (0.50 + 0.65 * fu)
            ctr = Vector((rl * math.cos(az), rl * math.sin(az) + 0.024 * fu, fu * hj * 0.98 + rng.uniform(0.012, 0.055)))
            _add_fast_blob(bm_ms, ctr, rng.uniform(0.022, 0.044), rng.uniform(0.020, 0.040), rng.uniform(0.026, 0.052), nu=12, nv=7, ph_w=float(km + idx * 5))
        bmesh.ops.recalc_face_normals(bm_ms, faces=list(bm_ms.faces)); bm_ms.normal_update()
        # (c) 220 fine glistening amber spray droplets (0.5..2.0mm velocity-stretched droplets!)
        bm_sp = bmesh.new()
        for _ in range(220):
            az, elev, spd, t = rng.uniform(0.0, math.tau), rng.uniform(0.12, 1.44), rng.uniform(0.14, 0.44) * (0.80 + 0.28 * h_mults[idx]), rng.uniform(0.14, 1.0)
            vx, vy, vz0 = math.cos(az) * math.cos(elev) * spd, math.sin(az) * math.cos(elev) * spd + 0.032, math.sin(elev) * spd
            pos, vel = Vector((vx * t, vy * t, vz0 * t - 0.125 * t * t + 0.016)), Vector((vx, vy, vz0 - 0.250 * t))
            rm_d = (vel.normalized() if vel.length > 1e-4 else Vector((0, 0, 1))).to_track_quat("Z", "Y").to_matrix()
            rad, elong = rng.uniform(0.0005, 0.0020), rng.uniform(1.20, 2.25)
            _add_fast_blob(bm_sp, pos, rad, rad, rad * elong, rm=rm_d, nu=7, nv=4)
        bm_sp.normal_update()
        for kind, nm, bm_x, mat_x, sub_lv in (
            ("crown", f"VFX_P18_V5Q2_ColaCrown_{idx + 1:02d}", bm_cr, m_cola, 2),
            ("mist",  f"VFX_P18_V5Q4_ColaMist_{idx + 1:02d}",  bm_ms, m_mist, 0),
            ("spray", f"VFX_P18_V5Q2_ColaSpray_{idx + 1:02d}", bm_sp, m_cola, 0),
        ):
            if (old := bpy.data.objects.get(nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
            me_x = bpy.data.meshes.new(f"Mesh_{nm}"); me_x.materials.append(mat_x); bm_x.to_mesh(me_x); bm_x.free()
            ob_x = bpy.data.objects.new(nm, me_x); ob_x.visible_shadow = False; col.objects.link(ob_x)
            if kind == "mist": ob_x.visible_diffuse = ob_x.visible_glossy = False
            if sub_lv > 0:
                sub = ob_x.modifiers.new("SmoothCola", "SUBSURF"); sub.levels, sub.render_levels = 0, sub_lv
            ob_x.rotation_mode = "XYZ"
            ob_x.rotation_euler = Euler((rx_t, ry_t, rz_t), "XYZ") if kind == "crown" else Euler((rx_t * 0.5, ry_t * 0.5, rz_t * 0.5), "XYZ")
            for fr in kfs:
                sxy, sz, dz, sm, ss = _ballistic_wave_state(C, idx, fr)
                if kind == "crown":
                    ob_x.scale, ob_x.location = Vector((sxy, sxy, sz)), Vector((0.0, by, float(C.Z_LINE) + dz))
                elif kind == "mist":
                    ob_x.scale, ob_x.location = Vector((sm * 1.10, sm * 1.10, sm * 0.95)), Vector((0.0, by, float(C.Z_LINE) + 0.018 + 0.025 * sm))
                else:
                    ob_x.scale, ob_x.location = Vector((ss * 1.08, ss * 1.08, ss)), Vector((0.0, by, float(C.Z_LINE) + 0.010 + 0.018 * ss))
                ob_x.keyframe_insert("scale", frame=fr); ob_x.keyframe_insert("location", frame=fr)
            SA.set_fcurve_interp(ob_x, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob_x, wins, total_frames=tf)
        crowns += 1
    puddles = _build_tabletop_cola_puddles(col, m_pud, C, tf)
    return {"hidden_legacy": hid, "varied_cans": varied, "cores": cores, "crowns": crowns, "puddles": puddles}


def apply_p18_v5q2_act1_cola(col: Any, soda: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Apply V5Q4 ballistic sequential wave-decay cola crowns, backlit mist plumes, 220 fine droplets & tabletop puddles."""
    return _upgrade_act1_explosion_and_varied_cans(col, soda, C, tf)
