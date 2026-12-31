"""p28_qa4_fx.py — S3-28 Brushed Hardened Boron-Steel Shackle Shader, Floor Pin/Spring Debris & Post-Impact Copper/Smoke FX (<= 240L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any, Sequence

for _p in (Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # noqa: E402
from studio_wave4_sets import _add_box, _bm_finish  # noqa: E402


def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items():
        setattr(obj, a, v)
        obj.keyframe_insert(a, frame=int(fr))


def make_brushed_boron_shackle_mat(
    name: str = "Mat_P28_BoronShackle",
    base_rgb: Sequence[float] = (0.24, 0.26, 0.30),
    metallic: float = 0.95,
    roughness: float = 0.22,
) -> Any:
    """Zero-Bevel/Zero-Gabor OptiX-safe brushed hardened boron steel (eliminates #000000 Vantablack on 64-seg curved shackles!)."""
    if (old := bpy.data.materials.get(name)) is not None:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    out, bs = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled")
    tc, mp, ns, ns_r = n("ShaderNodeTexCoord"), n("ShaderNodeMapping"), n("ShaderNodeTexNoise"), n("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value = (1.5, 1.5, 14.0)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 72.0, 6.0, 0.58
    ns_r.inputs["Scale"].default_value, ns_r.inputs["Detail"].default_value, ns_r.inputs["Roughness"].default_value = 26.0, 4.0, 0.55

    r0, g0, b0 = (float(c) for c in base_rgb[:3])
    mx_c = n("ShaderNodeMix")
    mx_c.data_type, mx_c.clamp_factor = "RGBA", True
    mx_c.inputs[6].default_value = (max(0.0, r0 * 0.86), max(0.0, g0 * 0.86), max(0.0, b0 * 0.86), 1.0)
    mx_c.inputs[7].default_value = (min(1.0, r0 * 1.18), min(1.0, g0 * 1.18), min(1.0, b0 * 1.18), 1.0)

    ao = n("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.010
    mr_ao = n("ShaderNodeMapRange")
    mr_ao.clamp = True
    mr_ao.inputs["To Min"].default_value, mr_ao.inputs["To Max"].default_value = 0.64, 1.0
    mx_ao = n("ShaderNodeMix")
    mx_ao.data_type, mx_ao.blend_type, mx_ao.clamp_factor, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 1.0

    mr_r = n("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value = 0.22, 0.78
    mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = max(0.08, roughness - 0.045), min(0.65, roughness + 0.055)

    bmp = n("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.055, 0.00016

    bs.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.56
    if "Specular Tint" in bs.inputs: bs.inputs["Specular Tint"].default_value = (0.86, 0.88, 0.92, 1.0)
    if "Coat Weight" in bs.inputs: bs.inputs["Coat Weight"].default_value = 0.12
    if "Coat Roughness" in bs.inputs: bs.inputs["Coat Roughness"].default_value = 0.12

    for a, b in (
        (tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]),
        (tc.outputs["Object"], ns_r.inputs["Vector"]), (ns.outputs["Fac"], mx_c.inputs[0]),
        (ao.outputs["AO"], mr_ao.inputs["Value"]), (mx_c.outputs[2], mx_ao.inputs[6]),
        (mr_ao.outputs["Result"], mx_ao.inputs[7]), (mx_ao.outputs[2], bs.inputs["Base Color"]),
        (ns_r.outputs["Fac"], mr_r.inputs["Value"]), (mr_r.outputs["Result"], bs.inputs["Roughness"]),
        (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bs.inputs["Normal"]),
        (bs.outputs["BSDF"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def make_gleaming_brass_key_mat(name: str = "Mat_P28_GleamingBrassKey") -> Any:
    """High-contrast warm machined brass for the 1.35x hero unlock key (zero Bevel NaNs, crisp specular read!)."""
    return make_brushed_boron_shackle_mat(name=name, base_rgb=(0.86, 0.60, 0.16), metallic=0.98, roughness=0.15)


def _add_local_cyl(bm: Any, p0: Sequence[float], p1: Sequence[float], rad: float, segs: int = 16, mi: int = 0) -> None:
    v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
    if dv.length < 1e-6: return
    xf = Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
    vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=dv.length, matrix=xf)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts): f.material_index = mi


def build_floor_brass_debris(col: Any, C: Any, mats: dict[str, Any]) -> list[Any]:
    """6 tumbled brass key/driver pins + 4 bent bronze springs + sheared latch pawl settling on concrete floor (f=112..391)."""
    objs: list[Any] = []
    # Landing coordinates around floor hero zone (0, -0.10, Z_FLOOR) framed cleanly in Beat 2B (f=275..367)!
    specs = (
        ("Pin0", "pin", (-0.032, -0.055, 0.0045), (-0.014, -0.004, 0.0), 0.0085, 0.0022, mats["brass"]),
        ("Pin1", "pin", (+0.022, -0.068, 0.0045), (+0.010, -0.002, 0.0), 0.0072, 0.0022, mats["brass"]),
        ("Pin2", "pin", (-0.006, -0.088, 0.0045), (-0.006, +0.004, 0.0), 0.0092, 0.0022, mats["brass"]),
        ("Pin3", "pin", (+0.045, -0.115, 0.0045), (+0.016, +0.002, 0.0), 0.0068, 0.0022, mats["brass"]),
        ("Pin4", "pin", (-0.050, -0.128, 0.0045), (-0.018, -0.006, 0.0), 0.0080, 0.0022, mats["brass_dark"]),
        ("Pin5", "pin", (+0.012, -0.145, 0.0045), (+0.006, -0.005, 0.0), 0.0075, 0.0022, mats["brass_dark"]),
        ("Spr0", "spr", (-0.020, -0.112, 0.0042), (-0.010, +0.002, 0.0), 0.0120, 0.0018, mats["bronze"]),
        ("Spr1", "spr", (+0.034, -0.086, 0.0042), (+0.012, -0.003, 0.0), 0.0110, 0.0018, mats["bronze"]),
        ("Spr2", "spr", (-0.042, -0.082, 0.0042), (-0.014, +0.003, 0.0), 0.0105, 0.0018, mats["bronze"]),
        ("Spr3", "spr", (+0.004, -0.062, 0.0042), (+0.004, +0.004, 0.0), 0.0115, 0.0018, mats["bronze"]),
        ("Pawl", "pawl", (+0.008, -0.115, 0.0055), (0.0, 0.0, 0.012), 0.0140, 0.0045, mats["shackle"]),
    )
    kfs = sorted(set(range(112, 393, 4)) | {112, 136, 188, 232, 260, 275, 295, 320, 367, 368, 375, 384, 391})
    for idx, (tag, kind, dst, src_off, ln, rd, mat) in enumerate(specs):
        bm = bmesh.new()
        if kind == "pin":
            _add_local_cyl(bm, (-0.5 * ln, 0.0, 0.0), (0.5 * ln, 0.0, 0.0), rd, segs=16, mi=0)
        elif kind == "spr":
            for ti in range(5):
                x0 = -0.5 * ln + ti * (ln / 5.0)
                _add_local_cyl(bm, (x0, 0.0, 0.0), (x0 + ln / 6.5, 0.0, 0.0), rd, segs=12, mi=0)
        else:
            _add_box(bm, (0.0, 0.0, 0.0), (ln, 0.009, 0.0065), mi=0)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0008, segments=2, affect="EDGES", clamp_overlap=True)
        ob = _bm_finish(col, f"P28_Floor{tag}", bm, [mat], smooth=True)
        ob.rotation_mode = "XYZ"
        p_src = Vector((src_off[0], src_off[1], C.Z_LINE + src_off[2]))
        p_dst = Vector(dst)
        ph = 0.7 * idx
        for fr in kfs:
            ff = float(fr)
            if ff >= 368.0:
                t_rw = C.clamp01((ff - 368.0) / 24.0)
                uz = (1.0 - t_rw) ** 4.2
                uxy = (1.0 - t_rw) ** 1.8
                pos = Vector((p_src.x + (p_dst.x - p_src.x) * uxy, p_src.y + (p_dst.y - p_src.y) * uxy, p_src.z + (p_dst.z - p_src.z) * uz))
                rot = Euler((0.2 * uxy, 0.3 * uxy, ph * 1.4 * uxy), "XYZ")
            else:
                # Fall across f=112..246 with bounce & gentle rolling settle f=246..315!
                u_f = C.clamp01((ff - 112.0) / 134.0)
                xy_u = C.smoothstep(0.0, 1.0, min(1.0, u_f * 1.08))
                z_u = u_f * u_f
                z_b = 0.0
                if ff > 246.0:
                    tb = (ff - 246.0) / 60.0
                    z_b = abs(math.sin(tb * 10.5 + ph)) * 0.020 * math.exp(-3.4 * tb)
                roll_t = C.smoothstep(246.0, 318.0, ff)
                pos = Vector((
                    p_src.x + (p_dst.x - p_src.x) * xy_u + 0.008 * math.sin(ph) * roll_t,
                    p_src.y + (p_dst.y - p_src.y) * xy_u - 0.006 * math.cos(ph) * roll_t,
                    max(p_dst.z, p_src.z + (p_dst.z - p_src.z) * z_u) + z_b,
                ))
                spin = (1.0 - roll_t) * (ff - 112.0) * 0.09 + roll_t * (0.4 + 0.25 * math.sin(ph))
                rot = Euler((0.15 * (1.0 - roll_t) * math.sin(spin), spin * (1.0 - roll_t) + 0.05 * math.sin(ph), ph + 0.8 * roll_t), "XYZ")
            _kf(ob, fr, location=pos, rotation_euler=rot)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(112, 391)], total_frames=C.STACK_DROP_FRAME)
        objs.append(ob)
    return objs


def _make_impact_smoke_mat(name: str, alpha: float = 0.13) -> Any:
    if (old := bpy.data.materials.get(name)) is not None:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tr, bs, tc, mp, sep, lw, nw, vad, ns, lp, geo = (n(t) for t in (
        "ShaderNodeOutputMaterial", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord",
        "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeTexNoise",
        "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeLightPath", "ShaderNodeNewGeometry",
    ))
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.34, 0.36, 0.40, 1.0), 0.96
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.0
    if "Emission Strength" in bs.inputs: bs.inputs["Emission Strength"].default_value = 0.0
    lw.inputs["Blend"].default_value = 0.46
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 5.5, 3.0
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 15.0, 6.0, 0.66
    vsc = n("ShaderNodeVectorMath"); vsc.operation, vsc.inputs["Scale"].default_value = "SCALE", 0.24
    vad.operation = "ADD"
    inv, pw, m1, m2, m3, m4, m_bf = (n("ShaderNodeMath") for _ in range(7))
    inv.operation, inv.inputs[0].default_value, pw.operation, pw.inputs[1].default_value = "SUBTRACT", 1.0, "POWER", 3.2
    for m_nd in (m1, m2, m3, m4, m_bf): m_nd.operation, m_nd.use_clamp = "MULTIPLY", True
    m4.inputs[1].default_value = float(alpha)
    bf_inv = n("ShaderNodeMath"); bf_inv.operation, bf_inv.inputs[0].default_value = "SUBTRACT", 1.0
    mr_n, mr_b, mr_t = (n("ShaderNodeMapRange") for _ in range(3))
    for mr, a0, a1, b0, b1 in ((mr_n, 0.46, 0.80, 0.0, 1.0), (mr_b, 0.0, 0.08, 0.0, 1.0), (mr_t, 0.22, 0.86, 1.0, 0.0)):
        mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a0, a1, b0, b1
    mx1, mx2 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader")
    for a, b in (
        (tc.outputs["UV"], sep.inputs["Vector"]), (tc.outputs["UV"], mp.inputs["Vector"]),
        (mp.outputs["Vector"], nw.inputs["Vector"]), (nw.outputs["Color"], vsc.inputs[0]),
        (mp.outputs["Vector"], vad.inputs[0]), (vsc.outputs["Vector"], vad.inputs[1]), (vad.outputs["Vector"], ns.inputs["Vector"]),
        (ns.outputs["Fac"], mr_n.inputs["Value"]), (sep.outputs["Y"], mr_b.inputs["Value"]), (sep.outputs["Y"], mr_t.inputs["Value"]),
        (lw.outputs["Facing"], inv.inputs[1]), (inv.outputs["Value"], pw.inputs[0]), (pw.outputs["Value"], m1.inputs[0]),
        (mr_n.outputs["Result"], m1.inputs[1]), (mr_b.outputs["Result"], m2.inputs[0]), (mr_t.outputs["Result"], m2.inputs[1]),
        (m1.outputs["Value"], m3.inputs[0]), (m2.outputs["Value"], m3.inputs[1]), (m3.outputs["Value"], m4.inputs[0]),
        (geo.outputs["Backfacing"], bf_inv.inputs[1]), (m4.outputs["Value"], m_bf.inputs[0]), (bf_inv.outputs["Value"], m_bf.inputs[1]),
        (m_bf.outputs["Value"], mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (bs.outputs["BSDF"], mx1.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]), (tr.outputs["BSDF"], mx2.inputs[2]),
        (mx2.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat, mp


def build_post_impact_splat_chunks_and_smoke(col: Any, C: Any, mats: dict[str, Any]) -> dict[str, list[Any]]:
    """Slow-mo detaching copper splat chunks under gravity + wispy feathered gunsmoke tendrils (zero opaque cream cones!)."""
    chunks: list[Any] = []
    smokes: list[Any] = []
    for tag, f0, f1, seed in (("Cut", 760, 932, 2861), ("Stop", 1080, 1116, 2862)):
        rng = random.Random(seed)
        for ci in range(5):
            bm = bmesh.new()
            sx, sy, sz = rng.uniform(0.0042, 0.0076), rng.uniform(0.0014, 0.0028), rng.uniform(0.0036, 0.0068)
            pts = [bm.verts.new((rng.uniform(-0.5, 0.5) * sx, rng.uniform(-0.5, 0.5) * sy, rng.uniform(-0.5, 0.5) * sz)) for _ in range(12)]
            bmesh.ops.convex_hull(bm, input=pts)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00025, segments=1, affect="EDGES", clamp_overlap=True)
            ob = _bm_finish(col, f"P28_SplatChunk_{tag}_{ci:02d}", bm, [mats["copper"] if ci < 3 else mats["lead"]], smooth=False)
            ob.rotation_mode = "XYZ"
            f_rel = f0 + ci * (14 if tag == "Cut" else 3)
            p0 = Vector((rng.uniform(-0.006, 0.006), C.Y_STOP - 0.0025, C.Z_LINE + rng.uniform(-0.006, 0.005)))
            vx, vy, vz0 = rng.uniform(-0.022, 0.026), rng.uniform(-0.048, -0.018), rng.uniform(-0.010, 0.014)
            grav = 0.085 if tag == "Cut" else 0.42
            w_rot = Vector((rng.uniform(-5.5, 5.5), rng.uniform(-6.5, 6.5), rng.uniform(-5.0, 5.0)))
            r0 = Vector((rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(-2, 2)))
            for fr in sorted(set(range(f_rel, f1 + 1, 6)) | {f_rel, f1}):
                t = max(0.0, (fr - f_rel) / float(C.FPS))
                _kf(ob, fr, location=p0 + Vector((vx * t, vy * t, vz0 * t - 0.5 * grav * t * t)), rotation_euler=Euler(r0 + w_rot * t, "XYZ"))
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(ob, [(f_rel, f1)], total_frames=C.STACK_DROP_FRAME)
            chunks.append(ob)

    for tag, f0, f1, h_m in (("Cut", 756, 932, 0.092), ("Stop", 1075, 1116, 0.082)):
        for si, (dly, r0, rm, curl, ph, al) in enumerate(((0, 0.0020, 0.0074, 0.011, 0.0, 0.13), (8, 0.0016, 0.0056, -0.009, 2.3, 0.09))):
            mat, mp = _make_impact_smoke_mat(f"Mat_P28_ImpactSmoke_{tag}_{si}", alpha=al)
            bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap"); n_r, n_s, rings = 20, 14, []
            for ir in range(n_r):
                v = ir / float(n_r - 1); env_r = math.sin(math.pi * min(1.0, 0.14 + 0.78 * v))
                rad = (r0 + (rm - r0) * env_r) * (1.0 + 0.22 * math.sin(v * 10.5 + ph))
                cx = curl * math.sin(v * math.pi * 1.85 + ph) * (v ** 0.78)
                cy = -0.016 * (v ** 0.82) + 0.004 * math.cos(v * 7.0 + ph) * v
                cz = h_m * v
                rings.append([bm.verts.new((cx + rad * math.cos(math.tau * k / n_s), cy + rad * 0.82 * math.sin(math.tau * k / n_s), cz)) for k in range(n_s)])
            for ir in range(n_r - 1):
                v0, v1 = ir / float(n_r - 1), (ir + 1) / float(n_r - 1)
                for k in range(n_s):
                    kn = (k + 1) % n_s; f = bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k])); f.smooth = True
                    for lp_bm, uvc in zip(f.loops, ((k / n_s, v0), ((k + 1) / n_s, v0), ((k + 1) / n_s, v1), (k / n_s, v1))): lp_bm[uv_l].uv = uvc
            ob = _bm_finish(col, f"P28_ImpactSmoke_{tag}_{si}", bm, [mat], smooth=True, loc=(0.0, C.Y_STOP - 0.003, C.Z_LINE))
            ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False; ob.rotation_mode = "XYZ"
            fa = min(f1, f0 + dly)
            mp.inputs["Location"].default_value = (0.0, 0.0, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=fa)
            mp.inputs["Location"].default_value = (0.0, -3.2, 0.0); mp.inputs["Location"].keyframe_insert("default_value", frame=max(fa + 4, f1))
            SA.set_fcurve_interp(mat.node_tree, "LINEAR")
            for step in range(6):
                u = step / 5.0; fr = min(f1, int(round(fa + (f1 - fa) * u)))
                g = min(1.0, 0.20 + 0.80 * (min(1.0, (fr - fa) / 26.0) ** 0.72))
                _kf(ob, fr, scale=Vector((0.75 + 0.30 * g, 0.75 + 0.30 * g, g)), rotation_euler=Euler((math.radians(5.5 * math.sin(u * 4.2 + ph)), math.radians(4.8 * math.cos(u * 3.4 + ph)), math.radians(6.5 * math.sin(u * 3.0 - ph))), "XYZ"))
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
            SA.keyframe_visibility(ob, [(fa, f1)], total_frames=C.STACK_DROP_FRAME)
            smokes.append(ob)
    return {"splat_chunks": chunks, "impact_smoke": smokes}


def add_act1_bullet_nose_deform(bullet: Any, C: Any) -> Any:
    """Deform Act-1 bullet nose cleanly after brass-lock impact (f112..188); strictly 0.000 on f1..111 & Shot 2/Cutaway f410..1314!"""
    if bullet is None or bullet.type != "MESH" or bullet.data is None:
        return None
    sk_base = bullet.data.shape_keys.key_blocks[0] if bullet.data.shape_keys else bullet.shape_key_add(name="Basis", from_mix=False)
    sk = bullet.shape_key_add(name="SK_Act1NoseFlat", from_mix=False)
    sk.value = 0.0
    for vi, co in enumerate(sk_base.data):
        x, y, z = float(co.co.x), float(co.co.y), float(co.co.z)
        if y > 0.0018:
            u = min(1.0, (y - 0.0018) / 0.0060); ang = math.atan2(z, x)
            asym = 1.0 + 0.08 * math.sin(3.0 * ang + 0.5) + 0.05 * math.cos(5.0 * ang - 0.8)
            r_sc = 1.0 + 0.24 * (u ** 1.15) * asym
            sk.data[vi].co = Vector((x * r_sc, y - 0.0026 * (u ** 1.35), z * r_sc))
    for fr, vl in ((1, 0.0), (111, 0.0), (118, 0.88), (188, 0.88), (368, 0.85), (386, 0.0), (410, 0.0), (538, 0.0), (660, 0.0), (C.TOTAL_FRAMES, 0.0)):
        sk.value = float(vl); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(sk.id_data, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(sk.id_data, "CONSTANT", frames=[111, 367, 410])
    return sk


def polish_p28_rewind_trails(gun: dict[str, Any], C: Any) -> int:
    """Replace opaque paper-triangle rewind ribbons with delicate translucent Fresnel wisps (alpha <= 0.16, zero hard edges)."""
    trk = bpy.data.objects.get("VFX_P28_RewindTrack")
    rw0, rw1, tf = C.EV["rewind_start"], C.EV["rewind_end"], C.TOTAL_FRAMES
    specs = (
        ("Mat_P28_RewGold", (1.0, 0.78, 0.32, 1.0), (1.0, 0.48, 0.10, 1.0), 1.65, 0.16, False),
        ("Mat_P28_RewCyan", (0.48, 0.90, 1.0, 1.0), (0.18, 0.62, 0.98, 1.0), 1.55, 0.15, False),
        ("Mat_P28_RewRing", (1.0, 0.80, 0.38, 1.0), (0.42, 0.90, 1.0, 1.0), 1.60, 0.14, True),
    )
    patched = 0
    for nm, c0, c1, em_s, max_a, is_ring in specs:
        mat = bpy.data.materials.get(nm)
        if mat is None: continue
        mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, tc, sp, ns, mxc, em, tr, mxa, lp, mxs, fd, lw = (n(t) for t in (
            "ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise",
            "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader",
            "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeValue", "ShaderNodeLayerWeight",
        ))
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = trk, 24.0, 5.0
        mxc.data_type, mxc.clamp_factor, mxc.inputs[6].default_value, mxc.inputs[7].default_value = "RGBA", True, c0, c1
        em.inputs["Strength"].default_value, lw.inputs["Blend"].default_value = float(em_s), (0.28 if is_ring else 0.45)
        for fr, vl in ((1, 0.0), (max(1, rw0 - 1), 0.0), (min(rw1, rw0 + 4), 1.0), (max(rw0, rw1 - 5), 1.0), (min(tf, rw1 + 1), 0.0), (tf, 0.0)):
            fd.outputs[0].default_value = float(vl); fd.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        mr_n = n("ShaderNodeMapRange"); mr_n.clamp, mr_n.interpolation_type = True, "SMOOTHSTEP"
        mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value = 0.36, 0.80
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["UV"], sp.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], mr_n.inputs["Value"])
        m_a, m_b, m_c = (n("ShaderNodeMath") for _ in range(3))
        for m_nd in (m_a, m_b, m_c): m_nd.operation, m_nd.use_clamp = "MULTIPLY", True
        if is_ring:
            pw = n("ShaderNodeMath"); pw.operation, pw.inputs[1].default_value, pw.use_clamp = "POWER", 2.6, True
            nt.links.new(lw.outputs["Facing"], pw.inputs[0]); nt.links.new(lw.outputs["Facing"], mxc.inputs[0]); env_out = pw.outputs["Value"]
        else:
            mr_h, mr_t = n("ShaderNodeMapRange"), n("ShaderNodeMapRange")
            for mr, a0, a1, b0, b1 in ((mr_h, 0.0, 0.18, 0.0, 1.0), (mr_t, 0.30, 1.0, 1.0, 0.0)):
                mr.clamp, mr.interpolation_type = True, "SMOOTHSTEP"
                mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a0, a1, b0, b1
            nt.links.new(sp.outputs["X"], mr_h.inputs["Value"]); nt.links.new(sp.outputs["X"], mr_t.inputs["Value"]); nt.links.new(sp.outputs["X"], mxc.inputs[0])
            sv, av, mv, iv, pv, ivf, pvf, mu1, mu2 = (n("ShaderNodeMath") for _ in range(9))
            sv.operation, sv.inputs[1].default_value = "SUBTRACT", 0.5; av.operation = "ABSOLUTE"
            mv.operation, mv.inputs[1].default_value = "MULTIPLY", 2.0; iv.operation, iv.inputs[0].default_value, iv.use_clamp = "SUBTRACT", 1.0, True
            pv.operation, pv.inputs[1].default_value, pv.use_clamp = "POWER", 2.2, True
            ivf.operation, ivf.inputs[0].default_value, ivf.use_clamp = "SUBTRACT", 1.0, True
            pvf.operation, pvf.inputs[1].default_value, pvf.use_clamp = "POWER", 1.8, True
            mu1.operation = mu2.operation = "MULTIPLY"; mu1.use_clamp = mu2.use_clamp = True
            for a, b in ((sp.outputs["Y"], sv.inputs[0]), (sv.outputs["Value"], av.inputs[0]), (av.outputs["Value"], mv.inputs[0]), (mv.outputs["Value"], iv.inputs[1]), (iv.outputs["Value"], pv.inputs[0]), (lw.outputs["Facing"], ivf.inputs[1]), (ivf.outputs["Value"], pvf.inputs[0]), (mr_h.outputs["Result"], mu1.inputs[0]), (mr_t.outputs["Result"], mu1.inputs[1]), (pv.outputs["Value"], mu2.inputs[0]), (pvf.outputs["Value"], mu2.inputs[1])): nt.links.new(a, b)
            mu3 = n("ShaderNodeMath"); mu3.operation, mu3.use_clamp = "MULTIPLY", True
            nt.links.new(mu1.outputs["Value"], mu3.inputs[0]); nt.links.new(mu2.outputs["Value"], mu3.inputs[1]); env_out = mu3.outputs["Value"]
        m_c.inputs[1].default_value = float(max_a)
        m_d = n("ShaderNodeMath"); m_d.operation, m_d.use_clamp = "MULTIPLY", True
        for a, b in ((env_out, m_a.inputs[0]), (mr_n.outputs["Result"], m_a.inputs[1]), (m_a.outputs["Value"], m_b.inputs[0]), (fd.outputs[0], m_b.inputs[1]), (m_b.outputs["Value"], m_c.inputs[0]), (m_c.outputs["Value"], m_d.inputs[0]), (lp.outputs["Is Camera Ray"], m_d.inputs[1]), (mxc.outputs[2], em.inputs["Color"]), (m_d.outputs["Value"], mxa.inputs["Fac"]), (tr.outputs["BSDF"], mxa.inputs[1]), (em.outputs["Emission"], mxa.inputs[2]), (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mxa.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
        patched += 1
    return patched
