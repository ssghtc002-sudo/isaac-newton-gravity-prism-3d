"""hero_flashbang_vfx.py — Volumetric Flaring Vent Cones, Delicate Feathered Cyan Shock Arcs, Warm Halo & Sparks."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import flashbang_contract as C
import studio_animation as SA


def _bm_to_obj(name: str, bm: Any, mat: Any, col: Any, parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.update(); obj = bpy.data.objects.new(name, me); obj.location, obj.visible_shadow = loc, False
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj


def _make_optical_ring_bm(rad: float, tube_r: float = 0.0012, n_u: int = 48, n_v: int = 10) -> Any:
    """Thin open-lathe/torus optical shockwave ring."""
    bm, grid = bmesh.new(), []
    for iu in range(n_u):
        u = 2.0 * math.pi * iu / n_u; cu, su = math.cos(u), math.sin(u)
        row = []
        for iv in range(n_v):
            v = 2.0 * math.pi * iv / n_v; rr = rad + tube_r * math.cos(v)
            row.append(bm.verts.new((rr * cu, tube_r * 0.65 * math.sin(v), rr * su)))
        grid.append(row)
    for iu in range(n_u):
        nu = (iu + 1) % n_u
        for iv in range(n_v):
            nv = (iv + 1) % n_v
            bm.faces.new((grid[iu][iv], grid[nu][iv], grid[nu][nv], grid[iu][nv]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _make_shock_arc_bm(rad: float, tube_r: float = 0.0016, arc_deg: float = 115.0, n_u: int = 32, n_v: int = 10) -> Any:
    """Delicate curved open acoustic shock-front crescent arc with feathered tapered tips (ZERO closed hula-hoops!)."""
    bm, grid = bmesh.new(), []
    half = math.radians(arc_deg * 0.5)
    for iu in range(n_u + 1):
        s = iu / n_u
        u = C.lerp(-half, half, s)
        taper = max(0.08, max(0.0, math.sin(math.pi * s)) ** 0.75)
        rt = tube_r * taper
        # Curved wavefront bow in XZ plane, gently bowed along travel +Y
        cu, su = math.cos(u), math.sin(u)
        bow_y = -0.22 * rad * (1.0 - cu)
        row = []
        for iv in range(n_v):
            v = 2.0 * math.pi * iv / n_v
            rr = rad + rt * math.cos(v)
            row.append(bm.verts.new((rr * su * 0.55, bow_y + rt * 0.65 * math.sin(v), rr * cu - rad * 0.72)))
        grid.append(row)
    for iu in range(n_u):
        for iv in range(n_v):
            nv = (iv + 1) % n_v
            bm.faces.new((grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][nv], grid[iu][nv]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _make_flame_plume_bm(seed: int, r0: float = 0.0044, r_max: float = 0.0175, length: float = 0.088, n_z: int = 20, n_a: int = 24) -> Any:
    """Shorter wider-flaring volumetric supersonic vent cone with turbulent shock diamonds & flared crown."""
    bm, rings = bmesh.new(), []
    for iz in range(n_z + 1):
        t = iz / n_z; z = t * length
        env = r0 + (r_max - r0) * (t ** 0.52) * (1.0 - 0.16 * (t ** 2.2))
        if t > 0.62:
            mt = (t - 0.62) / 0.38
            env += r_max * 0.32 * math.sin(math.pi * mt) * (1.0 - 0.25 * mt)
        if iz == n_z:
            env = r_max * 0.22
        row = []
        for ia in range(n_a):
            ang = 2.0 * math.pi * ia / n_a
            j1 = 0.24 * math.sin(ang * 3.0 + t * 12.0 + seed * 1.7) * math.cos(ang * 2.0 - t * 8.5 + seed)
            j2 = 0.14 * math.sin(ang * 5.0 - t * 17.0 + seed * 2.9)
            r = max(0.0010, env * (1.0 + (t ** 0.72) * (j1 + j2)))
            wob_x = 0.0028 * (t ** 1.25) * math.sin(t * 9.0 + seed * 2.1)
            wob_y = 0.0028 * (t ** 1.25) * math.cos(t * 7.5 + seed * 1.3)
            row.append(bm.verts.new((r * math.cos(ang) + wob_x, r * math.sin(ang) + wob_y, z)))
        rings.append(row)
    for iz in range(n_z):
        for ia in range(n_a):
            na = (ia + 1) % n_a
            bm.faces.new((rings[iz][ia], rings[iz][na], rings[iz + 1][na], rings[iz + 1][ia]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def _make_warm_halo_mat() -> Any:
    """Soft volumetric warm amber-gold bloom halo around detonating M84 (shadow-bypassed)."""
    mat = bpy.data.materials.get("Mat_FB_VFX_WarmHalo") or bpy.data.materials.new("Mat_FB_VFX_WarmHalo")
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tr, em, lp, lw, pw, mul_a, mx_e, mx_s = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    gv = nt.nodes.new("ShaderNodeValue"); gv.name, gv.outputs[0].default_value = "WarmHaloGain", 1.0
    lw.inputs["Blend"].default_value = 0.48
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation, inv.use_clamp, inv.inputs[0].default_value = "SUBTRACT", True, 1.0
    pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, 2.4
    mul_a.operation, mul_a.use_clamp = "MULTIPLY", True
    sc_a = nt.nodes.new("ShaderNodeMath"); sc_a.operation, sc_a.use_clamp, sc_a.inputs[1].default_value = "MULTIPLY", True, 0.24
    em.inputs["Color"].default_value = (1.0, 0.62, 0.14, 1.0)
    em_s = nt.nodes.new("ShaderNodeMath"); em_s.operation, em_s.inputs[1].default_value = "MULTIPLY", 10.5
    for a, b in ((lw.outputs["Facing"], inv.inputs[1]), (inv.outputs[0], pw.inputs[0]), (pw.outputs[0], sc_a.inputs[0]), (sc_a.outputs[0], mul_a.inputs[0]), (gv.outputs[0], mul_a.inputs[1]), (gv.outputs[0], em_s.inputs[0]), (em_s.outputs[0], em.inputs["Strength"]), (mul_a.outputs[0], mx_e.inputs["Fac"]), (tr.outputs["BSDF"], mx_e.inputs[1]), (em.outputs["Emission"], mx_e.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (mx_e.outputs["Shader"], mx_s.inputs[1]), (tr.outputs["BSDF"], mx_s.inputs[2]), (mx_s.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def build_beat4_post_smoke(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build 3 slim gunsmoke wisps curling around the grounded foreground Beat-4 M84."""
    smokes: list[Any] = []
    for si, (sx, sy, rad, ht) in enumerate(((-0.015, 0.003, 0.016, 0.26), (0.014, -0.005, 0.018, 0.30), (0.0, 0.008, 0.014, 0.22))):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=24, radius1=rad * 0.42, radius2=rad * 1.45, depth=ht, matrix=Matrix.Translation((0.0, 0.0, ht * 0.5)))
        for v in bm.verts:
            v.co.x += 0.012 * math.sin(v.co.z * 24.0 + si * 2.1); v.co.y += 0.010 * math.cos(v.co.z * 20.0 + si * 1.4)
        sm = _bm_to_obj(f"M84_PostBlast_Smoke_{si}", bm, mats["post_smoke"], col, loc=(C.M84_BEAT4_POS[0] + sx, C.M84_BEAT4_POS[1] + sy, C.M84_BEAT4_POS[2] + 0.018))
        for f in range(1651, C.TOTAL_FRAMES + 1, 12):
            u = (f - 1651.0) / 149.0
            sm.rotation_euler = Euler((0.0, 0.0, math.radians(35.0 * u * (1 if si % 2 == 0 else -1))), "XYZ")
            sm.scale = (0.85 + 0.35 * u, 0.85 + 0.35 * u, 0.72 + 0.45 * u)
            sm.keyframe_insert("rotation_euler", frame=f); sm.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(sm, [(1651, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        smokes.append(sm)
    return smokes


def _build_char_direct_impact_vfx(col: Any, mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """Build off-axis 7M-cd eye rays (f=1034..1110) & delicate feathered cyan 175-dB ear arcs (f=1315..1430)."""
    eye_beams, char_ear_waves = [], []
    ray_mat = mats["photon_ray"]
    for bi, (ox, oz) in enumerate(((-0.022, 0.010), (0.018, 0.008), (-0.014, -0.010))):
        a = Vector((C.CHAR_EYE_R_POS[0] + ox * 1.4, 1.712, C.CHAR_EYE_R_POS[2] + oz * 1.4))
        b = Vector((C.CHAR_EYE_R_POS[0] + ox * 0.18, 1.824, C.CHAR_EYE_R_POS[2] + oz * 0.18))
        dv = b - a; ln = dv.length; bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=20, radius1=0.0042, radius2=0.0010, depth=ln, matrix=Matrix.Translation((0.0, 0.0, ln * 0.5)))
        rb = _bm_to_obj(f"Char_EyeFlash_Streak_{bi}", bm, ray_mat, col, loc=tuple(a))
        rb.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler("XYZ")
        for f in (1034, 1055, 1072, 1095, 1110):
            u = C.smoothstep(1034.0, 1104.0, float(f))
            rb.scale = (0.65 + 0.55 * u, 0.65 + 0.55 * u, 0.85 + 0.18 * u); rb.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(rb, [(1034, 1110)], total_frames=C.TOTAL_FRAMES)
        eye_beams.append(rb)

    # 3 thin curved open cyan 175-dB shock-front arcs tightly focused on ear canal path (EarWaveGain=1.0, tube_r=0.0016m!)
    ew_mat = mats.get("ear_wave_175db", mats["sound_wave_175db"])
    p0, p1 = Vector((-0.235, 1.812, 1.678)), Vector((-0.090, 1.900, 1.677))
    w_rot = (p1 - p0).normalized().to_track_quat("Y", "Z").to_euler("XYZ")
    ew_g = ew_mat.node_tree.nodes.get("EarWaveGain")
    if ew_g is not None:
        for f, gv in ((1, 0.0), (1314, 0.0), (1315, 1.0), (1430, 1.0), (1431, 1.0), (1650, 1.0), (1651, 0.0), (C.TOTAL_FRAMES, 0.0)):
            ew_g.outputs[0].default_value = float(gv); ew_g.outputs[0].keyframe_insert("default_value", frame=f)
    for wi in range(3):
        bm = _make_shock_arc_bm(rad=0.028, tube_r=0.0016, arc_deg=118.0, n_u=32, n_v=10)
        cw = _bm_to_obj(f"Char_175dB_EarWave_{wi}", bm, ew_mat, col)
        cw.rotation_euler = w_rot
        f_a = 1315 + wi * 18
        vis_w: list[tuple[int, int]] = []
        for cyc_off in (0, 54):
            fs, fe = f_a + cyc_off, min(1430, f_a + cyc_off + 46)
            if fs >= 1430:
                continue
            vis_w.append((fs, fe))
            span = max(1.0, float(fe - fs))
            for f in sorted(set(list(range(fs, fe + 1, 4)) + [fe])):
                u = C.clamp((f - fs) / span, 0.0, 1.0)
                cw.location = tuple(p0.lerp(p1, u))
                sc = C.lerp(1.12, 0.44, u)
                cw.scale = (sc, 1.0, sc)
                cw.keyframe_insert("location", frame=f); cw.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(cw, interp="LINEAR")
        SA.keyframe_visibility(cw, vis_w, total_frames=C.TOTAL_FRAMES)
        char_ear_waves.append(cw)
    return eye_beams, char_ear_waves


def build_vent_jets_waves_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build 18 wider-flaring volumetric vent cones + warm bloom halo + delicate cyan inner-ear arcs & sparks."""
    vfx_root = bpy.data.objects.new("Root_Flashbang_VFX", None); vfx_root.location = C.GRENADE_POS; col.objects.link(vfx_root)
    jets, waves, ear_waves, sparks = [], [], [], []

    # 18 shorter wider-flaring volumetric supersonic vent cones (r_max up to 0.0185m, len 0.042..0.112m)
    for ti, z_raw in enumerate(C.VENT_ROW_Z):
        z_off = min(float(z_raw), 0.022)
        for hi in range(6):
            idx_j = ti * 6 + hi
            yaw_jit = math.radians(10.0 * math.sin(idx_j * 2.37 + 0.5))
            pitch_jit = math.radians(10.0 * math.cos(idx_j * 1.91 + 0.9))
            ang = math.radians(30.0 + hi * 60.0) + yaw_jit
            dx, dy = math.cos(ang), math.sin(ang)
            j_len = C.lerp(0.042, 0.112, 0.5 + 0.5 * math.sin(idx_j * 1.73 + 0.4))
            j_rmax = C.lerp(0.0138, 0.0185, 0.5 + 0.5 * math.cos(idx_j * 2.11))
            bm = _make_flame_plume_bm(idx_j, r0=0.0044, r_max=j_rmax, length=j_len)
            obj = _bm_to_obj(f"M84_VentJet_{ti}_{hi}", bm, mats["vent_jet"], col, parent=vfx_root, loc=(dx * 0.0135, dy * 0.0135, z_off))
            d_vec = Vector((dx * math.cos(pitch_jit), dy * math.cos(pitch_jit), math.sin(pitch_jit))).normalized()
            obj.rotation_euler = d_vec.to_track_quat("Z", "Y").to_euler("XYZ"); jets.append(obj)
    vj_gain = mats["vent_jet"].node_tree.nodes.get("VentJetGain")
    for f in sorted(set([1, 801, 802, 806, 815, 835, 845, 870, 925, 965, 1005, 1033, 1034, C.TOTAL_FRAMES])):
        vs = C.vent_jet_scale(float(f))
        for idx, j in enumerate(jets):
            flk = 0.72 + 0.30 * abs(math.sin(f * 0.75 + idx * 1.27))
            w_sc = max(0.02, 0.78 + 0.34 * vs)
            j.scale = (w_sc, w_sc, max(0.01, vs * flk)); j.keyframe_insert("scale", frame=f)
        if vj_gain is not None: vj_gain.outputs[0].default_value = float(1.55 * vs if (802 <= f <= 1033) else 0.0); vj_gain.outputs[0].keyframe_insert("default_value", frame=f)
    for j in jets: SA.keyframe_visibility(j, [(802, 1033)], total_frames=C.TOTAL_FRAMES)

    # Blazing incandescent golden-white central flash core + soft warm amber-gold bloom halo
    bm_fl = bmesh.new(); bmesh.ops.create_icosphere(bm_fl, subdivisions=3, radius=0.025)
    for v in bm_fl.verts:
        v.co *= 1.0 + 0.14 * math.sin(v.co.x * 240.0 + v.co.z * 180.0) * math.cos(v.co.y * 210.0)
    b_flash = _bm_to_obj("M84_Blast_CentralFlash", bm_fl, mats["blast_flash"], col, parent=vfx_root)
    bf_gain = mats["blast_flash"].node_tree.nodes.get("BlastFlashGain")
    bm_hl = bmesh.new(); bmesh.ops.create_icosphere(bm_hl, subdivisions=3, radius=0.062)
    halo_mat = _make_warm_halo_mat(); wh_g = halo_mat.node_tree.nodes.get("WarmHaloGain")
    b_halo = _bm_to_obj("M84_Blast_WarmHalo", bm_hl, halo_mat, col, parent=vfx_root)
    for f, sc, gn in ((1, 0.01, 0.0), (801, 0.01, 0.0), (802, 1.45, 1.0), (806, 1.65, 1.0), (820, 1.42, 0.92), (845, 1.28, 0.86), (875, 0.96, 0.54), (915, 0.52, 0.16), (955, 0.10, 0.0), (C.TOTAL_FRAMES, 0.01, 0.0)):
        b_flash.scale = (sc, sc, sc * 1.48); b_flash.keyframe_insert("scale", frame=f)
        b_halo.scale = (sc * 1.15, sc * 1.15, sc * 1.25); b_halo.keyframe_insert("scale", frame=f)
        if bf_gain is not None: bf_gain.outputs[0].default_value = float(gn); bf_gain.outputs[0].keyframe_insert("default_value", frame=f)
        if wh_g is not None: wh_g.outputs[0].default_value = float(gn * 0.95); wh_g.outputs[0].keyframe_insert("default_value", frame=f)
    SA.keyframe_visibility(b_flash, [(802, 955)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(b_halo, [(802, 955)], total_frames=C.TOTAL_FRAMES)

    # 3 soft expanding warm-white/cyan optical pressure wave rings around M84
    sw_gain = mats["sound_wave_175db"].node_tree.nodes.get("SoundWaveGain")
    if sw_gain is not None:
        for f, v in ((1, 0.0), (801, 0.0), (805, 1.0), (845, 0.85), (890, 0.25), (930, 0.0), (C.TOTAL_FRAMES, 0.0)):
            sw_gain.outputs[0].default_value = float(v); sw_gain.outputs[0].keyframe_insert("default_value", frame=f)
    for wi in range(3):
        bm = _make_optical_ring_bm(rad=0.055, tube_r=0.0023, n_u=64, n_v=18)
        w = _bm_to_obj(f"M84_OpticalShockRing_{wi}", bm, mats["sound_wave_175db"], col, parent=vfx_root)
        w.rotation_euler = Euler((math.radians(8.0 * (wi - 1)), math.radians(6.0 * wi), math.radians(-10.0)), "XYZ")
        waves.append(w); f0 = 802 + wi * 16
        for f in sorted(set([f0, f0 + 10, f0 + 28, min(1033, f0 + 48)])):
            u = C.clamp((f - f0) / 48.0, 0.0, 1.0); r = 0.82 + 1.85 * u
            w.scale = (r, 1.0, r); w.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(w, [(f0, min(1033, f0 + 46))], total_frames=C.TOTAL_FRAMES)

    # 3 delicate feathered cyan pressure-wave arcs cleanly inside 86mm frame hitting tympanic membrane (strictly x < -0.095!)
    ew_mat = mats.get("ear_wave_175db", mats["sound_wave_175db"])
    ew_cycles = (((1492, 1554), (1592, 1650)), ((1512, 1574), (1608, 1650)), ((1532, 1594), (1620, 1650)))
    for ei, cycs in enumerate(ew_cycles):
        bm = _make_shock_arc_bm(rad=0.0056, tube_r=0.00028, arc_deg=108.0, n_u=28, n_v=10)
        ew = _bm_to_obj(f"Ear_175dB_Ring_{ei}", bm, ew_mat, col)
        ew.rotation_euler = Euler((0.0, 0.0, math.radians(-82.0)), "XYZ"); ear_waves.append(ew)
        vis_wins: list[tuple[int, int]] = []
        for f0, f1 in cycs:
            vis_wins.append((f0, f1)); span = max(1.0, float(f1 - f0))
            for f in sorted(set(list(range(f0, f1 + 1, 3)) + [f1])):
                u = C.clamp((f - f0) / span, 0.0, 1.0); s = C.lerp(0.62, 1.05, u)
                ew.location = (C.lerp(-0.1045, -0.0968, u), C.lerp(1.834, 1.842, u), C.EARDRUM_POS[2] - 0.001)
                ew.scale = (s, s, s)
                ew.keyframe_insert("location", frame=f); ew.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(ew, interp="LINEAR")
        SA.keyframe_visibility(ew, vis_wins, total_frames=C.TOTAL_FRAMES)

    # 16 delay fuse sparks + 48 dense incandescent amber blast spark streaks
    for si in range(16):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0013)
        sp = _bm_to_obj(f"M84_FuseSpark_{si:02d}", bm, mats["fuse_spark"], col, parent=vfx_root); sparks.append(sp)
        ang = si * 2.39996; vx, vy, vz = 0.016 * math.cos(ang), -0.018 - 0.012 * abs(math.sin(ang)), 0.014 * math.sin(si * 1.7)
        for f in range(220, 380, 4):
            cyc = ((f - 220 + si * 3) % 16) / 15.0; ez = C.fuse_ember_z(float(f)) - C.GRENADE_POS[2]; sc = max(0.05, 1.0 - cyc)
            sp.location, sp.scale = (vx * cyc, -0.002 + vy * cyc, ez + vz * cyc - 0.018 * cyc * cyc), (sc, sc * 2.4, sc)
            sp.keyframe_insert("location", frame=f); sp.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(sp, [(220, 378)], total_frames=C.TOTAL_FRAMES)
    for bi in range(48):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.00110)
        bs = _bm_to_obj(f"M84_BlastSpark_{bi:02d}", bm, mats["fuse_spark"], col, parent=vfx_root); sparks.append(bs)
        row_i = bi % 3; z0 = min(float(C.VENT_ROW_Z[row_i]), 0.0215)
        ang = math.radians(30.0 + (bi % 6) * 60.0 + ((bi // 6) - 3.5) * 7.8); dx, dy = math.cos(ang), math.sin(ang)
        z_vel = 0.048 * math.sin(bi * 1.73 + 0.4)
        bs.rotation_euler = Vector((dx, dy, 0.22 * math.sin(bi * 1.73 + 0.4))).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
        for f in range(802, 1022, 4):
            cyc = ((f - 802 + bi * 3) % 20) / 19.0; dist = 0.020 + (0.16 + 0.09 * (bi % 3)) * cyc; sc = max(0.10, 1.25 - cyc)
            bs.location = (dx * dist, dy * dist, z0 + z_vel * cyc - 0.032 * cyc * cyc)
            bs.scale = (sc * 0.72, sc * 0.72, sc * 7.2)
            bs.keyframe_insert("location", frame=f); bs.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(bs, [(802, 1020)], total_frames=C.TOTAL_FRAMES)

    eye_beams, char_ear_waves = _build_char_direct_impact_vfx(col, mats)
    return {"root": vfx_root, "vent_jets": jets, "sound_waves": waves, "ear_waves": ear_waves, "char_ear_waves": char_ear_waves, "char_eye_beams": eye_beams, "sparks": sparks, "blast_flash": b_flash, "blast_halo": b_halo}


def build_smooth_caps_and_fasteners(root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Smooth 56-seg beveled cylinder end caps (bevel 0.8mm, segs=3) + machined hex fasteners & collar seam."""
    objs: list[Any] = []
    for tag, zc in (("Top", 0.0445), ("Bot", -0.0445)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=56, radius1=0.0218, radius2=0.0218, depth=0.0075, matrix=Matrix.Translation((0.0, 0.0, zc)))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0008, segments=3, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        obj = _bm_to_obj(f"M84_SmoothCap_{tag}", bm, mats["m84_steel"], col, parent=root)
        obj.visible_shadow = True
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT"); mod.use_edge_angle, mod.split_angle = True, math.radians(34.0)
        objs.append(obj)
    bm_f = bmesh.new()
    for zc in (0.0412, -0.0412):
        for fi in range(6):
            ang = math.radians(30.0 + fi * 60.0)
            m_pos = Matrix.Translation((0.0216 * math.cos(ang), 0.0216 * math.sin(ang), zc)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.radians(90.0), 4, "Y")
            bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=6, radius1=0.0014, radius2=0.0014, depth=0.0014, matrix=m_pos)
    bmesh.ops.recalc_face_normals(bm_f, faces=list(bm_f.faces))
    f_obj = _bm_to_obj("M84_Collar_Fasteners", bm_f, mats["m84_cut"], col, parent=root)
    f_obj.visible_shadow = True
    objs.append(f_obj)
    return objs
