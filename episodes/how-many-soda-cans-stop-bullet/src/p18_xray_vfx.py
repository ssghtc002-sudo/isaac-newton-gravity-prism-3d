"""p18_xray_vfx.py — S3-18 Organic 3D Hydrodynamic Cavitation Wake, Wake Bubbles & Glossy Radial Cola Spray VFX (<=350L)."""
from __future__ import annotations
import math, random
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]


def build_cavitation_wake(
    col: Any, cav_root: Any, lens_root: Any, C: Any, ap_keys: Any, xc_keys: Any, xw_keys: Any,
    clip_r: float, cs: float, vis: tuple[int, int], tf: int, h: dict[str, Any],
) -> list[bpy.types.Object]:
    """Organic directional 3D hydrodynamic cavitation wake cone + bow wave + trailing spherical micro-bubble stream."""
    _new_mat, _mn, _mr, _mix_c, _kf_sock, _wire_fade, _radial_cone, _finish_mesh = (
        h["new_mat"], h["mn"], h["mr"], h["mix_c"], h["kf_sock"], h["wire_fade"], h["radial_cone"], h["finish_mesh"],
    )

    def _mat_cav(nm: str, col_a: tuple[float, ...], col_b: tuple[float, ...], em_s: float, max_a: float, n_sc: float, y0: float, y1: float) -> Any:
        m, nt, out = _new_mat(nm)
        em, lw, tc, sep, n1, n2, xw = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeLayerWeight", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeValue"))
        tc.object = cav_root; _kf_sock(xw.outputs[0], xw_keys, nt); lw.inputs["Blend"].default_value = 0.42
        n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = n_sc, 6.0
        n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = n_sc * 0.45, 4.0
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        turb = _mn(nt, "MULTIPLY", _mr(nt, n1.outputs["Fac"], 0.22, 0.82, 0.25, 1.0), _mr(nt, n2.outputs["Fac"], 0.20, 0.80, 0.45, 1.0), True)
        ax = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], y0, y0 + 0.016, 0.0, 1.0), _mr(nt, sep.outputs["Y"], y1 - 0.008, y1, 1.0, 0.0), True)
        rim = _mn(nt, "POWER", _mn(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.1, True)
        nt.links.new(_mix_c(nt, turb, col_a, col_b), em.inputs["Color"])
        nt.links.new(_mn(nt, "MULTIPLY", em_s, _mr(nt, xw.outputs[0], 0.0, 1.0, 0.3, 1.0)), em.inputs["Strength"])
        clip = _mr(nt, _radial_cone(nt, lens_root, ap_keys, xc_keys, cs), clip_r - 0.0014, clip_r - 0.0002, 1.0, 0.0)
        alpha = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", rim, turb, True), _mn(nt, "MULTIPLY", ax, max_a, True), True), _mn(nt, "MULTIPLY", clip, xw.outputs[0], True), True)
        _wire_fade(nt, em.outputs["Emission"], out, fac=alpha, cull_bf=True)
        return m

    m_core = _mat_cav("Mat_P18_CavCore", (1.0, 0.72, 0.24, 1.0), (1.0, 0.94, 0.76, 1.0), 3.0, 0.36, 78.0, -0.052, 0.002)
    m_wake = _mat_cav("Mat_P18_CavWake", (0.78, 0.26, 0.03, 1.0), (1.0, 0.68, 0.18, 1.0), 1.8, 0.24, 52.0, -0.068, -0.002)
    m_bow = _mat_cav("Mat_P18_BowWave", (1.0, 0.84, 0.44, 1.0), (1.0, 0.96, 0.84, 1.0), 2.4, 0.22, 95.0, -0.006, 0.011)
    objs: list[bpy.types.Object] = []
    for nm, y0, y1, r_base, r_mid, r_tail, tb, ph, mt in (
        ("Hero_P18_XRay_CavitationCore", -0.002, -0.050, 0.0046, 0.0138, 0.0055, 0.18, 0.5, m_core),
        ("Hero_P18_XRay_CavitationWake", -0.005, -0.066, 0.0062, 0.0215, 0.0110, 0.24, 2.3, m_wake),
    ):
        bm, nu, nv, rgs = bmesh.new(), 22, 32, []
        for iu in range(nu):
            u = iu / float(nu - 1); yv = SA.lerp(y0, y1, u)
            rad = (SA.lerp(r_base, r_mid, math.sin(0.5 * math.pi * min(1.0, u / 0.55))) if u < 0.55 else SA.lerp(r_mid, r_tail, (u - 0.55) / 0.45))
            rgs.append([bm.verts.new((rad * (1.0 + tb * math.sin(4.0 * a + 9.0 * u + ph) + 0.5 * tb * math.cos(7.0 * a - 11.0 * u)) * math.cos(a), yv, rad * (1.0 + tb * math.sin(4.0 * a + 9.0 * u + ph)) * math.sin(a))) for iv in range(nv) for a in (math.tau * iv / float(nv),)])
        for iu in range(nu - 1):
            for iv in range(nv): bm.faces.new((rgs[iu][iv], rgs[iu + 1][iv], rgs[iu + 1][(iv + 1) % nv], rgs[iu][(iv + 1) % nv]))
        o = _finish_mesh(nm, bm, [mt], col, cav_root, shadow=False); o.visible_diffuse = o.visible_glossy = False
        SA.keyframe_visibility(o, [vis], total_frames=tf); objs.append(o)

    bm_b, nu_b, nv_b = bmesh.new(), 12, 32
    rgs_b = [[bm_b.verts.new((0.0108 * math.sin(th) * math.cos(a), -0.003 + 0.0115 * math.cos(th), 0.0108 * math.sin(th) * math.sin(a))) for iv in range(nv_b) for a in (math.tau * iv / float(nv_b),)] for iu in range(1, nu_b) for th in (0.58 * math.pi * iu / float(nu_b),)]
    for iu in range(len(rgs_b) - 1):
        for iv in range(nv_b): bm_b.faces.new((rgs_b[iu][iv], rgs_b[iu + 1][iv], rgs_b[iu + 1][(iv + 1) % nv_b], rgs_b[iu][(iv + 1) % nv_b]))
    bow_o = _finish_mesh("Hero_P18_XRay_BowWave", bm_b, [m_bow], col, cav_root, shadow=False); bow_o.visible_diffuse = bow_o.visible_glossy = False
    SA.keyframe_visibility(bow_o, [vis], total_frames=tf); objs.append(bow_o)

    rng, bm_wb = random.Random(180954), bmesh.new()
    m_wb = h["mat_co2_bubbles"]("Mat_P18_WakeBubbles", lens_root, ap_keys, xc_keys, clip_r, cs)
    for _ in range(95):
        u = rng.uniform(0.04, 1.0); yv = -0.004 - 0.056 * u; rm = 0.004 + 0.016 * math.sin(math.pi * (u ** 0.72))
        ang, rr = rng.uniform(0.0, math.tau), rm * math.sqrt(rng.uniform(0.05, 1.0))
        bmesh.ops.create_icosphere(bm_wb, subdivisions=2, radius=rng.uniform(0.00036, 0.00105), matrix=Matrix.Translation((rr * math.cos(ang), yv, rr * math.sin(ang))))
    wb_o = _finish_mesh("Hero_P18_XRay_WakeBubbles", bm_wb, [m_wb], col, cav_root, shadow=False)
    SA.keyframe_visibility(wb_o, [vis], total_frames=tf); objs.append(wb_o)
    for fr, sxz, sy in ((vis[0], 0.76, 0.86), (660, 0.80, 0.90), (750, 1.02, 1.04), (840, 1.14, 1.10), (954, 1.24, 1.12), (vis[1], 1.18, 1.06)):
        cav_root.scale = Vector((sxz, sy, sxz)); cav_root.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(cav_root, "BEZIER", handle_type="AUTO_CLAMPED")
    return objs


def _add_billow_lobe(bm: Any, center: Vector, radii: tuple[float, float, float], rot_m: Matrix, ph: float, nu: int = 18, nv: int = 12) -> None:
    """Append one sculpted organic billowing mist cloud lobe (smooth normals, harmonic displacement)."""
    rx, ry, rz = radii
    rs = []
    for iv in range(1, nv):
        th = math.pi * iv / float(nv); st, ct = math.sin(th), math.cos(th)
        row = []
        for iu in range(nu):
            a = math.tau * iu / float(nu); ux, uy, uz = st * math.cos(a), ct, st * math.sin(a)
            w = 1.0 + 0.22 * math.sin(3.0 * a + 3.6 * uy + ph) + 0.14 * math.cos(5.0 * a - 4.2 * uy + 1.7 * ph)
            row.append(bm.verts.new(center + (rot_m @ Vector((rx * ux * w, ry * uy * w, rz * uz * w)))))
        rs.append(row)
    p0 = bm.verts.new(center + (rot_m @ Vector((0.0, ry * (1.0 + 0.10 * math.sin(ph)), 0.0))))
    p1 = bm.verts.new(center + (rot_m @ Vector((0.0, -ry * (1.0 + 0.10 * math.cos(ph)), 0.0))))
    for iu in range(nu):
        i1 = (iu + 1) % nu
        bm.faces.new((p0, rs[0][iu], rs[0][i1]))
        bm.faces.new((rs[-1][iu], p1, rs[-1][i1]))
    for iv in range(len(rs) - 1):
        for iu in range(nu):
            i1 = (iu + 1) % nu; bm.faces.new((rs[iv][iu], rs[iv + 1][iu], rs[iv + 1][i1], rs[iv][i1]))


def _add_elongated_droplet(bm: Any, center: Vector, vel: Vector, rad: float, elong: float, ph: float) -> None:
    """Append one irregular elongated translucent liquid droplet stretched organically along its velocity vector."""
    rot_m, ln, nu = vel.normalized().to_track_quat("Y", "Z").to_matrix().to_4x4(), rad * elong, 8
    prof = ((-0.55, 0.16), (-0.30, 0.46), (-0.02, 0.78), (0.24, 1.00), (0.44, 0.84), (0.56, 0.34))
    rs = []
    for uy, pr in prof:
        row = []
        for iu in range(nu):
            a = math.tau * iu / float(nu)
            w = 1.0 + 0.22 * math.sin(2.0 * a + 3.0 * uy + ph) + 0.15 * math.cos(3.0 * a - 4.0 * uy + 1.3 * ph)
            row.append(bm.verts.new(center + (rot_m @ Vector((rad * pr * w * math.cos(a), ln * uy, rad * pr * (0.85 + 0.25 * math.sin(ph)) * w * math.sin(a))))))
        rs.append(row)
    v_tail, v_nose = bm.verts.new(center + (rot_m @ Vector((0.0, -0.66 * ln, 0.0)))), bm.verts.new(center + (rot_m @ Vector((0.0, 0.62 * ln, 0.0))))
    for iu in range(nu):
        i1 = (iu + 1) % nu
        bm.faces.new((v_tail, rs[0][i1], rs[0][iu]))
        bm.faces.new((rs[-1][iu], rs[-1][i1], v_nose))
    for ir in range(len(rs) - 1):
        for iu in range(nu):
            i1 = (iu + 1) % nu; bm.faces.new((rs[ir][iu], rs[ir][i1], rs[ir + 1][i1], rs[ir + 1][iu]))


def _build_cola_mist_and_drop_mats(h: dict[str, Any]) -> tuple[Any, Any]:
    """Build feathered translucent cola mist (`|N.I|^2.2 * 3D_noise`, peak 0.34) & refractive caramel droplet shaders."""
    _new_mat, _mn, _mr, _mix_c, _wire_fade, _set_bsdf = h["new_mat"], h["mn"], h["mr"], h["mix_c"], h["wire_fade"], h["set_bsdf"]
    m_mist, nt_m, out_m = _new_mat("Mat_P18_ColaMistPlume")
    geo, dot, tc, nw, sc, ad, n1, n2, bs_m, trl, mxb = (
        nt_m.nodes.new(t) for t in (
            "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeTexCoord", "ShaderNodeTexNoise",
            "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeTexNoise",
            "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTranslucent", "ShaderNodeMixShader",
        )
    )
    dot.operation, sc.operation, ad.operation, sc.inputs["Scale"].default_value = "DOT_PRODUCT", "SCALE", "ADD", 0.045
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 9.0, 3.5
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Roughness"].default_value = 16.0, 6.0, 0.62
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 38.0, 4.0
    nt_m.links.new(geo.outputs["Normal"], dot.inputs[0]); nt_m.links.new(geo.outputs["Incoming"], dot.inputs[1])
    nt_m.links.new(tc.outputs["Object"], nw.inputs["Vector"]); nt_m.links.new(nw.outputs["Color"], sc.inputs[0])
    nt_m.links.new(tc.outputs["Object"], ad.inputs[0]); nt_m.links.new(sc.outputs["Vector"], ad.inputs[1])
    nt_m.links.new(ad.outputs["Vector"], n1.inputs["Vector"]); nt_m.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    ni_pow = _mn(nt_m, "POWER", _mn(nt_m, "MAXIMUM", _mn(nt_m, "ABSOLUTE", dot.outputs["Value"], True), 1e-4), 2.2, True)
    turb = _mn(nt_m, "MULTIPLY", _mr(nt_m, n1.outputs["Fac"], 0.26, 0.78, 0.0, 1.0), _mr(nt_m, n2.outputs["Fac"], 0.20, 0.82, 0.45, 1.0), True)
    alpha = _mn(nt_m, "MULTIPLY", _mn(nt_m, "MULTIPLY", ni_pow, turb, True), 0.34, True)
    _set_bsdf(bs_m, **{"Base Color": (0.55, 0.24, 0.05, 1.0), "Roughness": 0.78, "Specular IOR Level": 0.14, "Subsurface Weight": 0.22})
    trl.inputs["Color"].default_value, mxb.inputs["Fac"].default_value = (0.76, 0.38, 0.08, 1.0), 0.42
    nt_m.links.new(bs_m.outputs["BSDF"], mxb.inputs[1]); nt_m.links.new(trl.outputs["BSDF"], mxb.inputs[2])
    _wire_fade(nt_m, mxb.outputs["Shader"], out_m, fac=alpha, cull_bf=True)

    m_drop, nt_d, out_d = _new_mat("Mat_P18_ColaDroplets")
    bs_d, tc_d, n_d, va_d = (nt_d.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeVolumeAbsorption"))
    n_d.inputs["Scale"].default_value, n_d.inputs["Detail"].default_value = 42.0, 4.0
    nt_d.links.new(tc_d.outputs["Object"], n_d.inputs["Vector"])
    nt_d.links.new(_mix_c(nt_d, n_d.outputs["Fac"], (0.36, 0.09, 0.010, 1.0), (0.58, 0.21, 0.030, 1.0)), bs_d.inputs["Base Color"])
    _set_bsdf(bs_d, **{"Metallic": 0.0, "Roughness": 0.03, "IOR": 1.34, "Transmission Weight": 0.94, "Specular IOR Level": 0.55, "Coat Weight": 0.50, "Coat Roughness": 0.02})
    _wire_fade(nt_d, bs_d.outputs["BSDF"], out_d)
    va_d.inputs["Color"].default_value, va_d.inputs["Density"].default_value = (0.88, 0.48, 0.02, 1.0), 20.0
    nt_d.links.new(va_d.outputs["Volume"], out_d.inputs["Volume"])
    return m_mist, m_drop


def upgrade_origami_sprays(col: Any, row_root: Any, C: Any, tf: int, h: dict[str, Any]) -> list[bpy.types.Object]:
    """Replace legacy plumes with billowing feathered translucent cola mist + velocity-stretched translucent droplets."""
    _ = row_root
    legacy = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("P18_SodaPlume_") or o.name.startswith("P18_SodaFoam_"))]
    for o in legacy: h["clear_vis"](o); o.hide_render = o.hide_viewport = True
    m_mist, m_drop = _build_cola_mist_and_drop_mats(h)
    sprays: list[bpy.types.Object] = []
    for idx in range(9):
        rng, bm_j, bm_m, by = random.Random(3800 + idx), bmesh.new(), bmesh.new(), float(C.can_center_y(idx))
        # 1) Soft billowing feathered translucent carbonated cola mist plumes (7 overlapping organic lobes)
        _add_billow_lobe(bm_m, Vector((0.0, 0.012, 0.115)), (0.048, 0.092, 0.048), Vector((0.0, 0.10, 1.0)).normalized().to_track_quat("Y", "Z").to_matrix().to_4x4(), 0.7 * idx)
        for k in range(6):
            az, elev, d = math.tau * (k + rng.uniform(-0.22, 0.22)) / 6.0 + 0.42 * idx, rng.uniform(0.32, 1.18), rng.uniform(0.055, 0.125)
            vdir = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev) + 0.14, math.sin(elev))).normalized()
            ctr = vdir * d + Vector((0.0, 0.008, 0.020))
            _add_billow_lobe(bm_m, ctr, (rng.uniform(0.032, 0.052), rng.uniform(0.048, 0.082), rng.uniform(0.030, 0.048)), vdir.to_track_quat("Y", "Z").to_matrix().to_4x4(), rng.uniform(0.0, math.tau))
        # 2) Varied-scale irregular elongated translucent liquid droplets stretched along parabolic velocity vectors
        for md in range(64):
            az, elev = rng.uniform(0.0, math.tau), rng.uniform(0.16, 1.38)
            spd, t = rng.uniform(0.16, 0.30), rng.uniform(0.18, 1.00)
            vx, vy, vz0 = math.cos(az) * math.cos(elev) * spd, math.sin(az) * math.cos(elev) * spd + 0.028, math.sin(elev) * spd
            pos = Vector((vx * t, vy * t, vz0 * t - 0.068 * t * t + 0.012))
            vel = Vector((vx, vy, vz0 - 0.136 * t))
            if vel.length < 1e-4: vel = Vector((0.0, 0.0, 1.0))
            rad = rng.uniform(0.0014, 0.0042) if md < 48 else rng.uniform(0.0036, 0.0054)
            _add_elongated_droplet(bm_j, pos, vel, rad, rng.uniform(2.2, 4.2), rng.uniform(0.0, math.tau))
        j_o = h["finish_mesh"](f"VFX_P18_ColaSpray_{idx + 1:02d}", bm_j, [m_drop], col, None, shadow=False); j_o.location = Vector((0.0, by, float(C.Z_LINE)))
        m_o = h["finish_mesh"](f"VFX_P18_ColaMist_{idx + 1:02d}", bm_m, [m_mist], col, j_o, shadow=False); m_o.visible_diffuse = m_o.visible_glossy = False
        act, in_s, ss, emax = [], False, 1, (636 if idx == 0 else 530)
        for fr in range(200, emax + 1):
            vis = float(C.can_burst_weight(idx, fr)) > 0.005 and (fr <= 528 or (idx == 0 and 624 <= fr <= 636))
            if vis and not in_s: in_s, ss = True, fr
            elif (not vis) and in_s: act.append((ss, fr - 1)); in_s = False
        if in_s: act.append((ss, emax))
        SA.keyframe_visibility(j_o, act, total_frames=tf); SA.keyframe_visibility(m_o, act, total_frames=tf)
        for fr in sorted({200, 432, 436, 526, 530, 624, 636} | set(range(202, 530, 3)) | (set(range(622, 637, 2)) if idx == 0 else set())):
            w = max(0.0, float(C.can_burst_weight(idx, fr))); sxy, sz = 0.08 + 0.96 * (w ** 0.72), 0.06 + 1.05 * (w ** 0.85)
            j_o.scale, j_o.location = Vector((sxy, sxy, sz)), Vector((0.0, by, float(C.Z_LINE) + 0.018 * w))
            j_o.keyframe_insert("scale", frame=fr); j_o.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(j_o, "BEZIER", handle_type="AUTO_CLAMPED"); sprays.append(j_o)
    return sprays


def build_can11_entry_splash_vfx(col: Any, row_root: Any, C: Any, tf: int, h: dict[str, Any]) -> bpy.types.Object:
    """Glossy translucent dark-amber cola splash crown + smooth droplets arcing cleanly AROUND Can 11 bullet entry (f1024)."""
    if (old := bpy.data.objects.get("P18_Can11_EntrySplash")) is not None:
        h["clear_vis"](old); old.hide_render = old.hide_viewport = True
    _new_mat, _wire_fade, _set_bsdf = h["new_mat"], h["wire_fade"], h["set_bsdf"]
    m_sp, nt_s, out_s = _new_mat("Mat_P18_Can11_EntrySplashCola")
    bs_s, va_s = nt_s.nodes.new("ShaderNodeBsdfPrincipled"), nt_s.nodes.new("ShaderNodeVolumeAbsorption")
    _set_bsdf(bs_s, **{"Base Color": (0.55, 0.22, 0.03, 1.0), "Metallic": 0.0, "Roughness": 0.04, "IOR": 1.34, "Transmission Weight": 0.95, "Specular IOR Level": 0.58, "Coat Weight": 0.72, "Coat Roughness": 0.02})
    _wire_fade(nt_s, bs_s.outputs["BSDF"], out_s)
    va_s.inputs["Color"].default_value, va_s.inputs["Density"].default_value = (0.42, 0.12, 0.012, 1.0), 28.0
    nt_s.links.new(va_s.outputs["Volume"], out_s.inputs["Volume"])
    rng, bm, ns = random.Random(181024), bmesh.new(), 12
    # 14 smooth arching dark-amber liquid streams fanning strictly UP (+Z) and DOWN (-Z) outside the bullet corridor (|dz|>=14mm)!
    for k in range(14):
        sgn = 1.0 if (k % 2 == 0) else -1.0
        fan = (k // 2) / 6.0  # 0..1 across fan spread
        az = sgn * (math.radians(38.0) + math.radians(104.0) * fan + rng.uniform(-0.05, 0.05))
        ln, r0, x_arc = rng.uniform(0.024, 0.048), rng.uniform(0.0012, 0.0021), rng.uniform(0.006, 0.016)
        ca, sa, rgs = math.cos(az), math.sin(az), []
        for iu in range(12):
            u = iu / 11.0; rad_d = 0.0168 + ln * u
            cx = -0.001 + x_arc * math.sin(0.85 * math.pi * u) + abs(ca) * 0.0035 * u
            cy = 0.0015 - 0.0040 * (u ** 0.80) + 0.0030 * (k % 3 - 1) * u
            cz = sgn * max(0.0168, abs(sa * rad_d)) + 0.0010 * math.sin(6.0 * u + k)
            rr = r0 * (1.0 - 0.76 * (u ** 1.25)) * (1.0 + 0.10 * math.sin(8.0 * u + k))
            rgs.append([bm.verts.new((cx + rr * math.cos(b), cy + rr * 0.75 * math.sin(b), cz + rr * math.sin(b + 0.7))) for iv in range(ns) for b in (math.tau * iv / float(ns),)])
        for iu in range(11):
            for iv in range(ns): bm.faces.new((rgs[iu][iv], rgs[iu + 1][iv], rgs[iu + 1][(iv + 1) % ns], rgs[iu][(iv + 1) % ns]))
        tip = bm.verts.new((cx, cy, cz + sgn * 0.0012))
        for iv in range(ns): bm.faces.new((rgs[-1][iv], rgs[-1][(iv + 1) % ns], tip))
    for k in range(44):
        sgn = 1.0 if (k % 2 == 0) else -1.0
        d = rng.uniform(0.020, 0.064)
        pos = Vector((rng.uniform(-0.003, 0.018), rng.uniform(-0.004, 0.014), sgn * d))
        vel = Vector((max(0.004, pos.x + 0.004), pos.y - 0.002, pos.z))
        _add_elongated_droplet(bm, pos, vel, rng.uniform(0.0009, 0.0020), rng.uniform(1.8, 3.0), rng.uniform(0.0, math.tau))
    sp_o = h["finish_mesh"]("VFX_P18_Can11_EntrySplash", bm, [m_sp], col, None, shadow=False)
    sub = sp_o.modifiers.new("SmoothLiquid", "SUBSURF"); sub.levels, sub.render_levels = 1, 1
    sp_o.location = Vector((0.0, float(C.Y_CAN11_FRONT) + 0.0008, float(C.Z_LINE)))
    f0 = int(C.EV["can11_entry"])
    SA.keyframe_visibility(sp_o, [(f0 - 4, f0 + 68)], total_frames=tf)
    for fr, sc in ((f0 - 4, 0.16), (f0 - 1, 0.78), (f0, 1.04), (f0 + 8, 1.22), (f0 + 28, 0.94), (f0 + 54, 0.38), (f0 + 68, 0.08)):
        sp_o.scale = Vector((sc, sc, sc)); sp_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(sp_o, "BEZIER", handle_type="AUTO_CLAMPED")
    return sp_o


def build_can11_wake_and_entry_petals(col: Any, rt: Any, m_red: Any, m_sil: Any, m_bub: Any, C: Any, vis: tuple[int, int], tf: int, h: dict[str, Any]) -> dict[str, bpy.types.Object]:
    """Curled torn aluminum entry petals (f1024..1182) + crisp hydrodynamic cavitation wake & bubble trail inside Can 11 (f1131)."""
    _new_mat, _mn, _mr, _mix_c, _wire_fade, _finish_mesh = h["new_mat"], h["mn"], h["mr"], h["mix_c"], h["wire_fade"], h["finish_mesh"]
    r, zl = float(C.CAN_RAD), float(C.Z_LINE) - float(C.Z_TABLE_TOP)
    f_ent, f_stp, f_drp = int(C.EV["can11_entry"]), int(C.EV["bullet_stop"]), int(C.EV["bullet_drop_floor"])
    bm_p, rng_p = bmesh.new(), random.Random(181025)
    for k in range(7):
        az = -0.78 * math.pi + 1.56 * math.pi * (k / 6.0) + rng_p.uniform(-0.08, 0.08)
        ca, sa, ln, w0, rgs = math.cos(az), math.sin(az), rng_p.uniform(0.0085, 0.0135), rng_p.uniform(0.0024, 0.0036), []
        for iu in range(6):
            u = iu / 5.0; w = w0 * (1.0 - 0.72 * (u ** 1.3))
            cx = 0.0022 - 0.0025 * (1.0 - u) + 0.0048 * (u ** 1.2) * (0.4 + 0.6 * abs(ca))
            cy = -r + 0.0018 + (0.0095 if k % 2 == 0 else 0.0045) * (u ** 1.1) - 0.0020 * (u ** 2.0) * (1 if k % 2 else 0)
            cz = zl + sa * (0.0052 + ln * u) + 0.0015 * math.sin(5.0 * u + k)
            rgs.append([bm_p.verts.new((cx + s * 0.0005, cy - s * 0.0003, cz + s * w * ca)) for s in (-1.0, 0.0, 1.0)])
        for iu in range(5):
            for s in range(2): bm_p.faces.new((rgs[iu][s], rgs[iu][s + 1], rgs[iu + 1][s + 1], rgs[iu + 1][s])).material_index = 1 if (iu >= 2 or s == 1) else 0
    pet_o = _finish_mesh("Hero_P18_Can11_EntryPetals", bm_p, [m_red, m_sil], col, rt, shadow=False)
    SA.keyframe_visibility(pet_o, [(f_ent - 2, vis[1])], total_frames=tf)
    for fr, sc in ((f_ent - 2, 0.15), (f_ent, 0.92), (f_ent + 4, 1.0), (vis[1], 1.0)): pet_o.scale = Vector((sc, sc, sc)); pet_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(pet_o, "BEZIER", handle_type="AUTO_CLAMPED")

    m_wk, nt, out = _new_mat("Mat_P18_Can11_CavWake")
    em, lw, tc, sep, n1, n2 = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeLayerWeight", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeTexNoise"))
    tc.object, lw.inputs["Blend"].default_value, n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = rt, 0.44, 68.0, 6.0, 28.0, 4.0
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    turb = _mn(nt, "MULTIPLY", _mr(nt, n1.outputs["Fac"], 0.24, 0.80, 0.28, 1.0), _mr(nt, n2.outputs["Fac"], 0.20, 0.80, 0.45, 1.0), True)
    ax = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -0.029, -0.018, 0.0, 1.0), _mr(nt, sep.outputs["Y"], 0.017, 0.028, 1.0, 0.0), True)
    rim = _mn(nt, "POWER", _mn(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.0, True)
    nt.links.new(_mix_c(nt, turb, (0.96, 0.56, 0.14, 1.0), (1.0, 0.92, 0.70, 1.0)), em.inputs["Color"]); em.inputs["Strength"].default_value = 2.6
    _wire_fade(nt, em.outputs["Emission"], out, fac=_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", rim, turb, True), ax, True), 0.34, True), cull_bf=True)
    bm_w, nu, nv, rgs_w = bmesh.new(), 24, 28, []
    for iu in range(nu):
        u = iu / float(nu - 1); yv = SA.lerp(-0.028, 0.026, u); rad = SA.lerp(0.0042, 0.0125, math.sin(math.pi * (u ** 0.72))) * (1.0 - 0.35 * max(0.0, u - 0.75) / 0.25)
        rgs_w.append([bm_w.verts.new((-0.003 + rad * 0.72 * (1.0 + 0.20 * math.sin(4.0 * a + 8.0 * u)) * math.cos(a), yv, zl + rad * (1.0 + 0.20 * math.sin(4.0 * a + 8.0 * u)) * math.sin(a))) for iv in range(nv) for a in (math.tau * iv / float(nv),)])
    for iu in range(nu - 1):
        for iv in range(nv): bm_w.faces.new((rgs_w[iu][iv], rgs_w[iu + 1][iv], rgs_w[iu + 1][(iv + 1) % nv], rgs_w[iu][(iv + 1) % nv]))
    wake_o = _finish_mesh("VFX_P18_Can11_CavWake", bm_w, [m_wk], col, rt, shadow=False); wake_o.visible_diffuse = wake_o.visible_glossy = False
    SA.keyframe_visibility(wake_o, [(f_ent + 4, f_drp + 12)], total_frames=tf)
    for fr, sx, sy, sz in ((f_ent + 4, 0.35, 0.16, 0.40), (f_ent + 24, 0.75, 0.55, 0.78), (f_stp - 12, 0.96, 0.92, 0.96), (f_stp, 1.0, 1.0, 1.0), (f_drp, 0.85, 0.90, 0.65), (f_drp + 12, 0.35, 0.60, 0.25)):
        wake_o.scale, wake_o.location = Vector((sx, sy, sz)), Vector((0.0, -0.028 * (1.0 - sy), zl * (1.0 - sz))); wake_o.keyframe_insert("scale", frame=fr); wake_o.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(wake_o, "BEZIER", handle_type="AUTO_CLAMPED")

    rng_b, bm_b = random.Random(181131), bmesh.new()
    for _ in range(150):
        u = rng_b.uniform(0.02, 1.0); yv, rm = SA.lerp(-0.028, 0.025, u), 0.0045 + 0.0115 * math.sin(math.pi * (u ** 0.70))
        ang, rr = rng_b.uniform(0.0, math.tau), rm * math.sqrt(rng_b.uniform(0.04, 1.0))
        bmesh.ops.create_icosphere(bm_b, subdivisions=2, radius=rng_b.uniform(0.00038, 0.00125), matrix=Matrix.Translation((max(-0.016, min(0.0018, -0.003 + rr * 0.72 * math.cos(ang))), yv, zl + rr * math.sin(ang))))
    wb_o = _finish_mesh("VFX_P18_Can11_WakeBubbles", bm_b, [m_bub], col, rt, shadow=False); SA.keyframe_visibility(wb_o, [(f_ent + 2, vis[1])], total_frames=tf)
    for fr, sy, dz in ((f_ent + 2, 0.14, 0.0), (f_ent + 28, 0.60, 0.0), (f_stp, 1.0, 0.0), (f_drp, 1.0, 0.008), (vis[1], 1.0, 0.014)):
        wb_o.scale, wb_o.location = Vector((1.0, sy, 1.0)), Vector((0.0, -0.028 * (1.0 - sy), dz)); wb_o.keyframe_insert("scale", frame=fr); wb_o.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(wb_o, "BEZIER", handle_type="AUTO_CLAMPED")
    return {"can11_entry_petals": pet_o, "can11_cav_wake": wake_o, "can11_wake_bubbles": wb_o}


def seat_can11_deadstop(bullet_obj: Any, can12_hero: Any, C: Any, tf: int) -> None:
    """Seat 1.88x mushroomed bullet cleanly INSIDE Can 11's rear dome bulge at f1131 (ZERO protrusion, 0954 untouched!)."""
    f5_0, f5_1 = int(C.BEATS["5_CAN11_DEAD_STOP"][0]), int(C.BEATS["5_CAN11_DEAD_STOP"][1])
    if can12_hero is not None:
        y12 = float(C.Y_CAN12_CENTER)
        for fr, yv in ((1, y12), (f5_0 - 1, y12), (f5_0, y12 + 0.0085), (f5_1, y12 + 0.0085), (min(tf, f5_1 + 1), y12), (tf, y12)):
            can12_hero.location = Vector((0.0, yv, float(C.Z_TABLE_TOP))); can12_hero.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(can12_hero, "CONSTANT")
    f_ent, f_stp, f_drp = int(C.EV["can11_entry"]), int(C.EV["bullet_stop"]), int(C.EV["bullet_drop_floor"])
    if isinstance(bullet_obj, bpy.types.Object) and bullet_obj.data and bullet_obj.data.shape_keys:
        sk_b, sk_f = bullet_obj.data.shape_keys.key_blocks.get("Basis"), bullet_obj.data.shape_keys.key_blocks.get("Flatten")
        sk_m = bullet_obj.data.shape_keys.key_blocks.get("Mushroom") or bullet_obj.shape_key_add(name="Mushroom", from_mix=False)
        L = float(getattr(C, "BULLET_LEN", 0.0155))
        if sk_b is not None and sk_f is not None:
            for i in range(len(sk_b.data)):
                vb, vf = sk_b.data[i].co, sk_f.data[i].co; t, ang = max(0.0, min(1.0, (float(vb.y) + L) / L)), math.atan2(float(vb.z), float(vb.x))
                ex_r = 0.24 * SA.smoothstep(0.32, 0.90, t) * (1.0 + 0.14 * math.sin(6.0 * ang + 0.4))
                dy_m = -0.14 * L * SA.smoothstep(0.45, 1.0, t) - 0.04 * L * (t ** 2) * math.sin(6.0 * ang + 0.4)
                sk_m.data[i].co = Vector((vb.x + vf.x * ex_r, vb.y + dy_m, vb.z + vf.z * ex_r))
            for fr, mv in ((1, 0.0), (f5_0 - 1, 0.0), (f_ent, 0.15), (f_stp - 18, 0.72), (f_stp, 1.0), (f5_1, 1.0), (min(tf, f5_1 + 1), 0.0), (tf, 0.0)):
                sk_m.value = float(mv); sk_m.keyframe_insert("value", frame=int(fr))
            SA.set_fcurve_interp(bullet_obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.set_fcurve_interp(bullet_obj.data.shape_keys, "CONSTANT", frames=[f5_0 - 1, f5_1])
    trk = bpy.data.objects.get("VFX_P18_BulletTrackRoot")
    targets = [o for o in (bullet_obj, trk) if isinstance(o, bpy.types.Object)]
    if not targets: return
    for fr in range(f_ent, f5_1 + 1):
        bx, by, bz = C.bullet_pos_at(float(fr))
        dy = (0.0140 * SA.smoothstep(float(f_ent + 2), float(f_stp), float(fr))) if fr <= f_stp else (0.0140 * (1.0 - SA.smoothstep(float(f_stp), float(f_drp - 10), float(fr))))
        dx = -0.0032 * SA.smoothstep(float(f_ent), float(f_stp - 10), float(fr))
        for o in targets: o.location = Vector((bx + dx, by + dy, bz)); o.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(targets, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(targets, "CONSTANT", frames=[1, max(1, int(C.EV["shot2_fire"]) - 1), f5_1])
