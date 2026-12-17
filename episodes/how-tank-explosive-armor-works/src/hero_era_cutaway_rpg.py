"""hero_era_cutaway_rpg.py — In-Place PG-7V Shaped-Charge Cutaway (`0120`) & Deflected/Kinked Copper Jet (`1188, 1410`) (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import era_contract as C
import studio_animation as SA


def _link_cutaway(name: str, bm: Any, mat_list: list[Any], col: Any, parent: Any = None, *, sharp: bool = True) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mat_list:
        me.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if parent is not None:
        ob.parent = parent
    if sharp:
        es = ob.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.use_edge_angle, es.split_angle = True, math.radians(38.0)
        wn = ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL"); wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 100, False
    col.objects.link(ob)
    return ob


def _build_half_annular_shell(
    bm: Any, prof_out: tuple[tuple[float, float], ...], prof_in: tuple[tuple[float, float], ...],
    segs: int = 24, mat_out: int = 0, mat_cut: int = 1, mat_in: int = 0,
) -> None:
    """Solid thick-walled back-half (`y >= 0`, facing `-Y` camera) annular shell between `prof_out` and `prof_in`."""
    n_r = len(prof_out)
    r_out, r_in = [], []
    for ri in range(n_r):
        xo, ro = prof_out[ri]
        xi, r_inner = prof_in[ri]
        ring_o, ring_i = [], []
        for si in range(segs + 1):
            a = math.pi * (si / float(segs))  # sin(a) >= 0 -> back half (+Y), cutaway open toward -Y camera!
            ring_o.append(bm.verts.new((xo, ro * math.sin(a), ro * math.cos(a))))
            ring_i.append(bm.verts.new((xi, r_inner * math.sin(a), r_inner * math.cos(a))))
        r_out.append(ring_o)
        r_in.append(ring_i)
    for ri in range(n_r - 1):
        for si in range(segs):
            fo = bm.faces.new((r_out[ri][si], r_out[ri + 1][si], r_out[ri + 1][si + 1], r_out[ri][si + 1]))
            fo.material_index = mat_out
            fi = bm.faces.new((r_in[ri][si], r_in[ri][si + 1], r_in[ri + 1][si + 1], r_in[ri + 1][si]))
            fi.material_index = mat_in
        # Capped thick CNC cutaway wall faces at `si = 0` (`+Z, y=0`) and `si = segs` (`-Z, y=0`)!
        fc0 = bm.faces.new((r_out[ri][0], r_in[ri][0], r_in[ri + 1][0], r_out[ri + 1][0]))
        fc0.material_index = mat_cut
        fc1 = bm.faces.new((r_out[ri][segs], r_out[ri + 1][segs], r_in[ri + 1][segs], r_in[ri][segs]))
        fc1.material_index = mat_cut
    # End caps at rear (`ri = 0`) and front (`ri = n_r - 1`)
    for si in range(segs):
        fe0 = bm.faces.new((r_out[0][si], r_out[0][si + 1], r_in[0][si + 1], r_in[0][si]))
        fe0.material_index = mat_cut
        fe1 = bm.faces.new((r_out[-1][si], r_in[-1][si], r_in[-1][si + 1], r_out[-1][si + 1]))
        fe1.material_index = mat_cut


def _make_coaxial_lathe(name: str, prof: tuple[tuple[float, float], ...], mat_list: list[Any], col: Any, parent: Any, segs: int = 32, band_fn: Any = None) -> Any:
    bm, rings = bmesh.new(), []
    for x, r in prof:
        rr = max(1e-4, r)
        rings.append([bm.verts.new((x, rr * math.cos(2.0 * math.pi * i / segs), rr * math.sin(2.0 * math.pi * i / segs))) for i in range(segs)])
    for ri in range(len(rings) - 1):
        for i in range(segs):
            f = bm.faces.new((rings[ri][i], rings[ri + 1][i], rings[ri + 1][(i + 1) % segs], rings[ri][(i + 1) % segs]))
            if band_fn is not None:
                f.material_index = band_fn(f.calc_center_median().x)
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    return _link_cutaway(name, bm, mat_list, col, parent=parent)


def build_rpg_shaped_charge_cutaway(col: Any, rpg_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """In-place coaxial PG-7VM cutaway (`f=75..268`, hero `0120`): exact CAD match + HE charge + collapsing copper cone."""
    # 1. Outer Steel Warhead Shell (back half-section, matched 1:1 to coaxial `pg7vm_rocket_full.glb` `Y=0, Z=0`!)
    shell_out = (
        (-0.382, 0.0225), (-0.330, 0.0235), (-0.285, 0.0285), (-0.230, 0.0355),
        (-0.185, 0.0412), (-0.162, 0.0437), (-0.125, 0.0350), (-0.080, 0.0238), (-0.036, 0.0134),
    )
    shell_in = (
        (-0.382, 0.0178), (-0.330, 0.0190), (-0.285, 0.0242), (-0.230, 0.0312),
        (-0.185, 0.0368), (-0.162, 0.0394), (-0.125, 0.0310), (-0.080, 0.0200), (-0.036, 0.0098),
    )
    bm_sh = bmesh.new()
    _build_half_annular_shell(bm_sh, shell_out, shell_in, segs=32, mat_out=0, mat_cut=1, mat_in=1)
    for f in bm_sh.faces:
        if f.material_index == 0 and -0.184 <= f.calc_center_median().x <= -0.158:
            f.material_index = 2
    shell_obj = _link_cutaway(
        "Hero_RPG_CutawayShell", bm_sh,
        [mats["rpg_olive_steel"], mats["era_brick_cut"], mats["rpg_stencil_band"]], col, parent=rpg_root,
    )

    # Coaxial nose probe + brass fuze ring (`-0.036..0.000`) & rear booster motor (`-0.925..-0.382`) during cutaway (`f=75..268`)
    nose_prof = ((-0.036, 0.0134), (-0.0205, 0.0134), (-0.0200, 0.0117), (0.000, 0.0117))
    nose_obj = _make_coaxial_lathe(
        "Hero_RPG_CutawayNose", nose_prof, [mats["rpg_brass_fuze"], mats["rpg_nose_steel"]],
        col, rpg_root, segs=32, band_fn=lambda x: 1 if x >= -0.0202 else 0,
    )
    boost_prof = (
        (-0.925, 0.0192), (-0.908, 0.0192), (-0.774, 0.0103), (-0.617, 0.0103),
        (-0.616, 0.0192), (-0.394, 0.0192), (-0.383, 0.0228),
    )
    boost_obj = _make_coaxial_lathe(
        "Hero_RPG_CutawayBooster", boost_prof, [mats["rpg_gunmetal"], mats["rpg_brass_fuze"]],
        col, rpg_root, segs=32, band_fn=lambda x: 1 if x >= -0.394 else 0,
    )

    # 2. Cast RDX/OKFOL High-Explosive Charge filling the rear chamber behind the inverted copper cone (`x=-0.340..-0.156`)
    he_out = ((-0.335, 0.0184), (-0.285, 0.0236), (-0.230, 0.0306), (-0.185, 0.0362), (-0.160, 0.0386))
    he_in = ((-0.335, 0.0032), (-0.285, 0.0052), (-0.230, 0.0185), (-0.185, 0.0308), (-0.160, 0.0372))
    bm_he = bmesh.new()
    _build_half_annular_shell(bm_he, he_out, he_in, segs=28, mat_out=0, mat_cut=0, mat_in=0)
    he_obj = _link_cutaway("Hero_RPG_ExplosiveCharge", bm_he, [mats["era_explosive_filler"]], col, parent=rpg_root)

    # 3. Inverted Conical Copper Liner (apex pointing REARWARD `-0.278`, open mouth pointing FORWARD `-0.160`!)
    c_out = (
        (-0.278, 0.0062), (-0.256, 0.0120), (-0.232, 0.0188),
        (-0.208, 0.0258), (-0.184, 0.0324), (-0.160, 0.0382),
    )
    c_in = (
        (-0.278, 0.0030), (-0.256, 0.0086), (-0.232, 0.0154),
        (-0.208, 0.0224), (-0.184, 0.0290), (-0.160, 0.0348),
    )
    bm_cu = bmesh.new()
    _build_half_annular_shell(bm_cu, c_out, c_in, segs=28, mat_out=0, mat_cut=0, mat_in=1)
    cone_obj = _link_cutaway("Hero_RPG_InvertedCopperCone", bm_cu, [mats["rpg_copper_liner"], mats["copper_droplet"]], col, parent=rpg_root, sharp=False)
    cone_obj.shape_key_add(name="Basis", from_mix=False)
    sk_col = cone_obj.shape_key_add(name="DetCollapse", from_mix=False)
    for v in sk_col.data:
        u = C.clamp((v.co.x + 0.278) / 0.118, 0.0, 1.0)
        pinch = C.lerp(0.18, 0.72, u ** 1.15)
        v.co.y *= pinch
        v.co.z *= pinch
        v.co.x += 0.028 * (1.0 - u)
    for fr, val in ((74, 0.0), (92, 0.24), (101, 0.42), (120, 0.68), (155, 0.92), (268, 1.0)):
        sk_col.value = float(val); sk_col.keyframe_insert("value", frame=fr)

    # 4. Blazing Molten-Gold Jet Core erupting straight out of the collapsing copper apex through the hollow nose!
    bm_cj = bmesh.new()
    j_prof = (
        (-0.270, 0.0030), (-0.245, 0.0058), (-0.210, 0.0052),
        (-0.155, 0.0044), (-0.080, 0.0040), (0.015, 0.0036),
    )
    rings = [[bm_cj.verts.new((x, r * math.cos(2.0 * math.pi * i / 20), r * math.sin(2.0 * math.pi * i / 20))) for i in range(20)] for x, r in j_prof]
    for ri in range(len(rings) - 1):
        for i in range(20):
            bm_cj.faces.new((rings[ri][i], rings[ri + 1][i], rings[ri + 1][(i + 1) % 20], rings[ri][(i + 1) % 20]))
    bm_cj.faces.new(list(reversed(rings[0]))); bm_cj.faces.new(rings[-1])
    core_jet = _link_cutaway("Hero_RPG_CoreMoltenJet", bm_cj, [mats["copper_spear"]], col, parent=rpg_root, sharp=False)
    core_jet.visible_shadow = False
    for fr, sx, syz in ((75, 0.15, 0.55), (96, 0.65, 0.85), (105, 0.95, 1.00), (120, 1.05, 1.08), (200, 1.05, 0.95), (268, 0.95, 0.78)):
        core_jet.scale = (sx, syz, syz); core_jet.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(core_jet, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # 5. Sweeping Molten Amber-Gold Detonation Wavefront crushing the explosive chamber & cone flanks (`f=75..165`)
    bm_dw = bmesh.new()
    bmesh.ops.create_icosphere(bm_dw, subdivisions=3, radius=1.0)
    for v in bm_dw.verts:
        p = v.co
        warp = 1.0 + 0.14 * math.sin(p.x * 4.0 + p.z * 5.0) * math.cos(p.y * 4.5)
        v.co = Vector((p.x * 0.056 * warp, max(-0.006, (0.014 + p.y * 0.024) * warp), p.z * 0.038 * warp))
    det_wave = _link_cutaway("VFX_RPG_DetWave", bm_dw, [mats["rpg_det_wave"]], col, parent=rpg_root, sharp=False)
    det_wave.visible_shadow = False
    for fr, lx, sc in ((75, -0.325, 0.55), (96, -0.285, 0.92), (120, -0.245, 1.15), (155, -0.205, 1.02), (185, -0.185, 0.45)):
        det_wave.location, det_wave.scale = Vector((lx, 0.0, 0.0)), (sc, sc, sc)
        det_wave.keyframe_insert("location", frame=fr); det_wave.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(det_wave, interp="BEZIER", handle_type="AUTO_CLAMPED")
    m_dw = mats.get("rpg_det_wave")
    nd_dw = m_dw.node_tree.nodes.get("RPG_Det_Strength") if (m_dw and m_dw.use_nodes) else None
    if nd_dw is not None:
        for fr, val in ((74, 0.0), (84, 1.0), (120, 1.15), (155, 0.72), (188, 0.0)):
            nd_dw.outputs[0].default_value = float(val); nd_dw.outputs[0].keyframe_insert("default_value", frame=fr)

    for ob in (shell_obj, nose_obj, boost_obj, he_obj, cone_obj, core_jet):
        SA.keyframe_visibility(ob, ((75, 268),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(det_wave, ((75, 188),), total_frames=C.TOTAL_FRAMES)
    return {"shell": shell_obj, "nose": nose_obj, "booster": boost_obj, "he": he_obj, "cone": cone_obj, "core_jet": core_jet, "det_wave": det_wave}


_SLOPE_RAD = math.radians(30.0)
_RHA_PT = Vector((0.105 * math.cos(_SLOPE_RAD), 0.0, C.JET_AXIS_Z - 0.105 * math.sin(_SLOPE_RAD)))
_RHA_N = Vector((-math.cos(_SLOPE_RAD), 0.0, math.sin(_SLOPE_RAD)))


def _clamp_front_rha(pt: Vector, margin: float = 0.060) -> Vector:
    """Strictly clamp point to front (impact) side of sloped RHA plane: dot(p - rha_center, rha_normal) >= margin."""
    d = (pt - _RHA_PT).dot(_RHA_N)
    return pt + _RHA_N * (margin - d) if d < margin else pt


def _make_tapered_molten_slug_mesh(name: str, mat: Any, seed: float) -> Any:
    """Sculpted variable-thickness tapered molten-copper ballistic streak (blunt hot head -> necked body -> tapered tail)."""
    bm, n_rings, segs, rlist = bmesh.new(), 14, 16, []
    for ri in range(n_rings):
        u = ri / float(n_rings - 1)  # 0.0 = trailing tail, 1.0 = leading hot ballistic head
        x = -0.5 + u
        if u < 0.18:
            rad = 0.22 + 0.44 * (u / 0.18)
        elif u < 0.62:
            rad = 0.66 + 0.16 * math.sin((u - 0.18) * 14.0 + seed)
        elif u < 0.88:
            rad = 0.82 + 0.22 * math.sin(((u - 0.62) / 0.26) * math.pi * 0.5)
        else:
            rad = max(0.14, 1.02 * (1.0 - max(0.0, (u - 0.88) / 0.12) ** 1.6))
        ring = []
        for si in range(segs):
            a = 2.0 * math.pi * si / segs
            wob = 1.0 + 0.11 * math.sin(3.0 * a + u * 7.0 + seed)
            ring.append(bm.verts.new((x, rad * wob * math.cos(a), rad * wob * math.sin(a))))
        rlist.append(ring)
    for ri in range(n_rings - 1):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((rlist[ri][si], rlist[ri + 1][si], rlist[ri + 1][sn], rlist[ri][sn]))
    bm.faces.new(list(reversed(rlist[0]))); bm.faces.new(rlist[-1])
    me = bpy.data.meshes.new(name); me.materials.append(mat)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me


def build_deflected_kinked_jet(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Tight molten gold-white shear flare + 8 segmented ballistic molten-copper slugs deflected 15-35 deg (`1188, 1410`)."""
    f_det = C.EV["era_detonate"]
    out_objs: list[Any] = []

    # 1. Tight molten gold-white shear contact flare right where the straight copper jet strikes the moving flyer plate
    bm_fl = bmesh.new(); bmesh.ops.create_icosphere(bm_fl, subdivisions=3, radius=0.022)
    for v in bm_fl.verts:
        p = v.co
        w = 1.0 + 0.18 * math.sin(p.x * 70.0 + p.z * 60.0) * math.cos(p.y * 55.0)
        v.co = Vector((p.x * 1.15 * w, p.y * 0.65 * w, p.z * 1.25 * w))
    flare = _link_cutaway("VFX_JetShear_Flare", bm_fl, [mats["copper_splash_glow"]], col, sharp=False)
    flare.visible_shadow = False
    for fr in sorted({f_det + 11, 1045, 1108, 1188, 1240, 1275, 1308}):
        st = C.era_sandwich_and_flyer_state(float(fr))
        cx = (-0.019 - st["outer_disp_m"]) / 0.8660254 + 0.005
        if fr <= 1240:
            sc = 0.72 + 0.28 * C.smoothstep(float(f_det + 12), 1188.0, float(fr))
        else:
            sc = C.lerp(1.0, 0.01, C.smoothstep(1240.0, 1308.0, float(fr)))
        flare.location = _clamp_front_rha(Vector((cx, 0.003, C.JET_AXIS_Z)), 0.065)
        flare.rotation_euler = Euler((0.0, math.radians(-24.0), 0.0), "XYZ")
        flare.scale = (sc, sc, sc)
        flare.keyframe_insert("location", frame=fr); flare.keyframe_insert("rotation_euler", frame=fr); flare.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(flare, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(flare, ((f_det + 11, 1308),), total_frames=C.TOTAL_FRAMES)
    out_objs.append(flare)

    # 2. Segmented, variable-thickness ballistic molten-copper slugs deflected 15-35 deg along sliding flyer shear plane
    #    Two non-wrapping ballistic waves (Beat 3B wave around 1188 + Beat 3C wave around 1410) -> 8 crisp streaks per hero frame!
    slug_meshes = [_make_tapered_molten_slug_mesh(f"Mesh_Copper_ShearedStreak_{k}", mats["copper_sheared_slug"], 2.3 * k + 0.7) for k in range(3)]
    # (ang_deg, length_m, rad_m, d_start, d_end, y_off, f_offset)
    streak_specs = (
        (+18.0, 0.064, 0.0042, 0.042, 0.145,  0.004,  0),
        (+24.0, 0.056, 0.0036, 0.088, 0.215, -0.003,  6),
        (+30.0, 0.048, 0.0032, 0.132, 0.275,  0.009, 12),
        (+16.0, 0.072, 0.0045, 0.062, 0.185,  0.014, 18),
        (+34.0, 0.042, 0.0028, 0.155, 0.305, -0.006, 24),
        (+21.0, 0.052, 0.0035, 0.108, 0.245,  0.006, 30),
        (-18.0, 0.046, 0.0030, 0.052, 0.168, -0.005, 10),
        (-26.0, 0.036, 0.0026, 0.092, 0.210,  0.010, 22),
    )
    waves = ((0, 1030, 1300, 1188.0), (1, 1265, 1522, 1410.0))
    for w_idx, wf0, wf1, f_ref in waves:
        st_ref = C.era_sandwich_and_flyer_state(f_ref)
        cx_ref = (-0.019 - st_ref["outer_disp_m"]) / 0.8660254 + 0.008
        span_mult = 1.00 if w_idx == 0 else 1.28
        for s_idx, (ang_d, slen, srad, d0, d1, yoff, foff) in enumerate(streak_specs):
            t0 = wf0 + foff
            t1 = min(wf1, t0 + 215)
            ob = bpy.data.objects.new(f"Hero_Copper_ShearedStreak_W{w_idx}_{s_idx:02d}", slug_meshes[(s_idx + w_idx) % 3])
            ob.scale = (slen, srad, srad)
            ob.visible_shadow = False
            col.objects.link(ob)
            ang_r = math.radians(ang_d + (2.5 if w_idx == 1 else 0.0))
            dir_v = Vector((math.cos(ang_r), 0.04 * math.sin(s_idx * 1.7), math.sin(ang_r))).normalized()
            pitch_base = -ang_r
            for fr, u in ((t0, 0.0), ((t0 + t1) // 2, 0.5), (t1, 1.0)):
                dist = C.lerp(d0, d1 * span_mult, u)
                p_raw = Vector((cx_ref, yoff, C.JET_AXIS_Z)) + dir_v * dist + Vector((0.0, 0.0, -0.018 * u * u))
                p_raw.z = C.clamp(p_raw.z, 1.18, 1.54)
                ob.location = _clamp_front_rha(p_raw, 0.062)
                wob_p = math.radians((6.0 if ang_d > 0 else -7.0) * (u - 0.4))
                ob.rotation_euler = Euler((u * 1.4, pitch_base + wob_p, 0.04 * math.sin(s_idx + u * 2.0)), "XYZ")
                ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr)
            SA.set_fcurve_interp(ob, interp="BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(ob, ((t0, t1),), total_frames=C.TOTAL_FRAMES)
            out_objs.append(ob)
    return out_objs
