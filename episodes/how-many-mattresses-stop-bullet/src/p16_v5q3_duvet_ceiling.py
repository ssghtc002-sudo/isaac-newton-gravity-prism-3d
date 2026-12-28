"""p16_v5q3_duvet_ceiling.py — S3-16 QA-R3 Clean Quilted Navy Duvet, Head-Cradle Pillow, Off-White Ceiling & Frontal Key Trim (<= 220L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p16_bedroom_env as BENV, p16_hero_shaders as HSH, p16_mattresses_ladder as MLAD, p16_v5q2_polish as Q2P, studio_animation as SA  # noqa: E402


def _rebuild_duvet_material(mat: Any, duvet_obj: Any) -> None:
    """Rich woven deep-navy quilted cotton PBR (linear (0.014,0.028,0.068), Rough 0.86, Sheen 0.45 deep-navy tint, crisp weave normal!)."""
    if mat is None: return
    maps, weave_im = MLAD._load_pbr_maps("duvet"), HSH._resolve_weave_norm()
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bs, tc, mp, sep = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ"))
    tc.object = duvet_obj; mp.inputs["Scale"].default_value = (9.5, 9.5, 9.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    sx = MLAD._mn(nt, "ABSOLUTE", MLAD._mn(nt, "SINE", MLAD._mn(nt, "MULTIPLY", sep.outputs["X"], math.pi / 0.22)))
    sy = MLAD._mn(nt, "ABSOLUTE", MLAD._mn(nt, "SINE", MLAD._mn(nt, "MULTIPLY", MLAD._mn(nt, "ADD", sep.outputs["Y"], 0.14), math.pi / 0.22)))
    stitch_m = MLAD._mn(nt, "SUBTRACT", 1.0, MLAD._mn(nt, "MULTIPLY", MLAD._mr(nt, sx, 0.0, 0.12, 0.0, 1.0), MLAD._mr(nt, sy, 0.0, 0.12, 0.0, 1.0), True), True)
    st_top = MLAD._mn(nt, "MULTIPLY", stitch_m, MLAD._mr(nt, sep.outputs["Z"], -0.008, 0.012, 0.0, 1.0), True)

    def _box(key: str, nc: bool) -> Any | None:
        fp = maps.get(key)
        if not fp or not Path(fp).is_file(): return None
        ti = n("ShaderNodeTexImage"); ti.image = bpy.data.images.load(str(fp), check_existing=True)
        ti.image.colorspace_settings.name = "Non-Color" if nc else "sRGB"; ti.projection, ti.projection_blend = "BOX", 0.25
        nt.links.new(mp.outputs["Vector"], ti.inputs["Vector"]); return ti.outputs["Color"]

    ns_w = n("ShaderNodeTexNoise"); ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value = 120.0, 7.0
    nt.links.new(mp.outputs["Vector"], ns_w.inputs["Vector"]); weave_f = ns_w.outputs["Fac"]
    if (alb := _box("albedo", False)) is not None:
        bw = n("ShaderNodeRGBToBW"); nt.links.new(alb, bw.inputs["Color"])
        weave_f = MLAD._mr(nt, bw.outputs["Val"], 0.14, 0.86, 0.0, 1.0)
    col_b = MLAD._mix_c(nt, weave_f, (0.010, 0.020, 0.050, 1.0), (0.018, 0.036, 0.086, 1.0))
    col_s = MLAD._mix_c(nt, MLAD._mn(nt, "MULTIPLY", st_top, 0.55, True), col_b, (0.005, 0.010, 0.028, 1.0))
    ao = n("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value = 8, 0.14
    nt.links.new(MLAD._mix_c(nt, 0.45, col_s, ao.outputs["Color"], blend="MULTIPLY"), bs.inputs["Base Color"])
    if (rgh := _box("roughness", True)) is not None: nt.links.new(MLAD._mr(nt, rgh, 0.0, 1.0, 0.82, 0.90), bs.inputs["Roughness"])
    else: bs.inputs["Roughness"].default_value = 0.86
    for k, v in (("Metallic", 0.0), ("Diffuse Roughness", 0.82), ("Specular IOR Level", 0.07), ("Sheen Weight", 0.45), ("Sheen Roughness", 0.56), ("Sheen Tint", (0.035, 0.072, 0.170, 1.0)), ("Emission Strength", 0.0)):
        if k in bs.inputs: bs.inputs[k].default_value = v

    norm_prev: Any = None
    if weave_im is not None:
        ti_n = n("ShaderNodeTexImage"); ti_n.image = weave_im; ti_n.image.colorspace_settings.name = "Non-Color"
        ti_n.projection, ti_n.projection_blend = "BOX", 0.25; nt.links.new(mp.outputs["Vector"], ti_n.inputs["Vector"])
        nm = n("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.15; nt.links.new(ti_n.outputs["Color"], nm.inputs["Color"]); norm_prev = nm.outputs["Normal"]
    elif (nrm := _box("normal", True)) is not None:
        nm = n("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.10; nt.links.new(nrm, nm.inputs["Color"]); norm_prev = nm.outputs["Normal"]
    bmp = n("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.36, 0.0018
    nt.links.new(MLAD._mn(nt, "SUBTRACT", MLAD._mn(nt, "MULTIPLY", weave_f, 0.35), MLAD._mn(nt, "MULTIPLY", st_top, 0.72), True), bmp.inputs["Height"])
    if norm_prev is not None: nt.links.new(norm_prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])


def fix_duvet_and_pillows_q3(props: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Rebuild P16_Tower_Duvet snugly hugging M3 left corner (+6cm inward trim, 0 cantilever!), covering rear M3 corner & soft pillows."""
    duv = props.get("tower_duvet") or bpy.data.objects.get("P16_Tower_Duvet")
    cx, cy, z_top, f_fl = float(C.TOWER_CENTER_XY[0]), float(C.TOWER_CENTER_XY[1]), float(C.Z_TOWER_TOP), int(C.EV["bed_top_flop"])
    st = {"duvet_rebuilt": False, "m3_sag": False, "pillow_cradle": False}
    if duv is not None and duv.type == "MESH":
        bm, nx, ny, hx, hy, rc = bmesh.new(), 64, 52, 0.868, 0.578, 0.082
        def _wrap(s: float, rad: float, drop: float) -> tuple[float, float, float]:
            if s <= 0.34:
                a = (s / 0.34) * (0.5 * math.pi)
                return rad * math.sin(a), 0.009 - 0.022 * (1.0 - math.cos(a)), math.sin(a)
            t = (s - 0.34) / 0.66
            return rad - 0.002 * t, 0.009 - 0.022 - drop * t, 1.0
        top_g, bot_g = [], []
        for iy in range(ny + 1):
            v, rt, rb = -1.0 + 2.0 * iy / float(ny), [], []
            for ix in range(nx + 1):
                u = -1.0 + 2.0 * ix / float(nx)
                m = max(abs(u), abs(v))
                if m < 1e-9:
                    bx, by, zb, dr, nx_o, ny_o = 0.0, 0.0, 0.009, 0.0, 0.0, 0.0
                else:
                    ux, vy = u / m, v / m
                    ax, ay = abs(ux) * hx, abs(vy) * hy
                    qx, qy = max(0.0, ax - (hx - rc)), max(0.0, ay - (hy - rc))
                    if qx > 0.0 and qy > 0.0:
                        rr = math.hypot(qx, qy)
                        ax, ay = (hx - rc) + rc * (qx / rr), (hy - rc) + rc * (qy / rr)
                        nx_o, ny_o = math.copysign(qx / rr, u), math.copysign(qy / rr, v)
                    elif abs(ux) >= abs(vy):
                        nx_o, ny_o = math.copysign(1.0, u), 0.0
                    else:
                        nx_o, ny_o = 0.0, math.copysign(1.0, v)
                    if m <= 0.80:
                        t = m / 0.80
                        bx, by, zb, dr = math.copysign(ax * t, u), math.copysign(ay * t, v), 0.009, 0.0
                    else:
                        s = (m - 0.80) / 0.20
                        w_bk = SA.smoothstep(0.25, 0.85, ny_o)
                        out_r, zb, dr = _wrap(s, 0.015, SA.lerp(0.118, 0.068, w_bk))
                        wave = (0.0038 * (0.5 + 0.5 * math.sin(9.0 * math.copysign(ax, u) + 0.5)) + 0.0022 * (0.5 + 0.5 * math.cos(11.0 * math.copysign(ay, v) - 0.3))) * dr * (1.0 - 0.8 * w_bk)
                        hw = (0.007 * math.sin(7.0 * math.copysign(ax, u) + 0.4) + 0.003 * math.cos(12.0 * math.copysign(ay, v))) * (dr ** 1.4) * (1.0 - w_bk)
                        bx = math.copysign(ax, u) + nx_o * (out_r + wave)
                        by = math.copysign(ay, v) + ny_o * (out_r + wave)
                        zb += hw
                qu, qv = abs(math.sin(math.pi * bx / 0.22)), abs(math.sin(math.pi * (by + 0.14) / 0.22))
                bfl = ((max(0.0, qu * qv) ** 0.52) * 0.020 - 0.0035 * (1.0 - SA.smoothstep(0.0, 0.16, min(qu, qv)))) * (1.0 - dr)
                th, nz_t = (0.014 - 0.005 * dr) + bfl, max(0.0, 1.0 - 0.88 * dr)
                rb.append(bm.verts.new((bx, by, zb))); rt.append(bm.verts.new((bx + th * nx_o * dr, by + th * ny_o * dr, zb + th * nz_t)))
            bot_g.append(rb); top_g.append(rt)
        for iy in range(ny):
            for ix in range(nx):
                for q in ((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]), (bot_g[iy][ix], bot_g[iy + 1][ix], bot_g[iy + 1][ix + 1], bot_g[iy][ix + 1])): bm.faces.new(q).smooth = True
        for ix in range(nx): bm.faces.new((bot_g[0][ix], bot_g[0][ix + 1], top_g[0][ix + 1], top_g[0][ix])).smooth = True; bm.faces.new((top_g[ny][ix], top_g[ny][ix + 1], bot_g[ny][ix + 1], bot_g[ny][ix])).smooth = True
        for iy in range(ny): bm.faces.new((top_g[iy][0], top_g[iy + 1][0], bot_g[iy + 1][0], bot_g[iy][0])).smooth = True; bm.faces.new((bot_g[iy][nx], bot_g[iy + 1][nx], top_g[iy + 1][nx], top_g[iy][nx])).smooth = True
        Q2P._replace_mesh_from_bm(duv, bm)
        duv.shape_key_add(name="Basis", from_mix=False); sk = duv.shape_key_add(name="SeatedWeight", from_mix=False)
        for idx, vt in enumerate(duv.data.vertices):
            it = SA.smoothstep(-0.008, 0.014, vt.co.z)
            d_body = ((vt.co.x - (-0.08 - cx)) / 0.56) ** 2 + ((vt.co.y - (1.08 - cy)) / 0.30) ** 2
            d_feet = ((vt.co.x - (0.72 - cx)) / 0.22) ** 2 + ((vt.co.y - (1.04 - cy)) / 0.24) ** 2
            sag = (0.054 * math.exp(-d_body) + 0.022 * math.exp(-d_feet)) * it
            bolster = 0.014 * math.exp(-((math.sqrt(d_body) - 1.12) / 0.30) ** 2) * it
            sk.data[idx].co = Vector((vt.co.x, vt.co.y, vt.co.z - sag + bolster))
        for fr, vl in ((1, 0.0), (f_fl - 6, 0.0), (f_fl - 2, 0.48), (f_fl, 1.0), (f_fl + 6, 0.86), (f_fl + 12, 0.96), (f_fl + 22, 0.94), (tf, 0.94)):
            sk.value = vl; sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(duv.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        _rebuild_duvet_material(bpy.data.materials.get("Mat_P16_TowerDuvet"), duv); st["duvet_rebuilt"] = True

    if (m3 := bpy.data.objects.get("P16_Tower_M3")) is not None and m3.type == "MESH" and m3.data.shape_keys and (sk_s := m3.data.shape_keys.key_blocks.get("FlopCornerSag")):
        mw, inv = m3.matrix_world, m3.matrix_world.inverted()
        for idx, vt in enumerate(m3.data.vertices):
            pw = mw @ vt.co
            d_b = ((pw.x + 0.08) / 0.62) ** 2 + ((pw.y - 1.08) / 0.36) ** 2
            d_f = ((pw.x - 0.63) / 0.24) ** 2 + ((pw.y - 1.04) / 0.28) ** 2
            sag = (0.066 * math.exp(-d_b) + 0.028 * math.exp(-d_f)) * SA.smoothstep(z_top - 0.16, z_top - 0.02, pw.z)
            sk_s.data[idx].co = inv @ Vector((pw.x, pw.y, pw.z - sag))
        if m3.data.shape_keys.animation_data: m3.data.shape_keys.animation_data_clear()
        for fr, vl in ((1, 0.0), (f_fl - 6, 0.0), (f_fl - 2, 0.48), (f_fl, 1.0), (f_fl + 6, 0.86), (f_fl + 12, 0.96), (f_fl + 22, 0.94), (tf, 0.94)):
            sk_s.value = vl; sk_s.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(m3.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        st["m3_sag"] = True

    # Soften BOTH pillows into organic rounded-corner plush pillows resting cleanly ON TOP of extended navy duvet!
    for pnm, ploc, prot, add_dent in (
        ("P16_Tower_Pillow_L", Vector((-0.56, 1.24, z_top + 0.018)), Euler((-0.03, 0.0, math.radians(-12.0)), "XYZ"), True),
        ("P16_Tower_Pillow_R", Vector((0.36, 1.48, z_top + 0.022)), Euler((-0.08, 0.0, math.radians(-3.0)), "XYZ"), False),
    ):
        if (pl := bpy.data.objects.get(pnm)) is None or pl.type != "MESH": continue
        bmp, pnx, pny, pg_t, pg_b = bmesh.new(), 28, 20, [], []
        for iy in range(pny + 1):
            v, rt, rb = -1.0 + 2.0 * iy / pny, [], []
            for ix in range(pnx + 1):
                u = -1.0 + 2.0 * ix / pnx
                # Soft organic corner taper (pulls sharp rectangular corners inward ~16% & rounds profile plushly!)
                r_c = math.hypot(u, v)
                sc_c = 1.0 - 0.16 * SA.smoothstep(0.82, 1.42, r_c)
                uu, vv = u * sc_c, v * sc_c
                dm = max(0.0, 1.0 - min(1.0, (abs(u) ** 2.1 + abs(v) ** 2.1))) ** 0.56
                wr = 0.0032 * math.sin(3.0 * math.pi * u) * math.cos(2.5 * math.pi * v) * dm
                z_mid = 0.044 * (0.28 + 0.72 * dm)
                vt = bmp.verts.new((0.275 * uu, 0.175 * vv, z_mid + 0.072 * dm + wr))
                rt.append(vt); rb.append(vt if (ix in (0, pnx) or iy in (0, pny)) else bmp.verts.new((0.275 * uu, 0.175 * vv, max(0.002, z_mid - 0.044 * dm - 0.4 * wr))))
            pg_t.append(rt); pg_b.append(rb)
        for iy in range(pny):
            for ix in range(pnx):
                for q in ((pg_t[iy][ix], pg_t[iy][ix + 1], pg_t[iy + 1][ix + 1], pg_t[iy + 1][ix]), (pg_b[iy][ix], pg_b[iy + 1][ix], pg_b[iy + 1][ix + 1], pg_b[iy][ix + 1])):
                    bmp.faces.new(q).smooth = True
        Q2P._replace_mesh_from_bm(pl, bmp)
        pl.animation_data_clear(); pl.location, pl.rotation_euler = ploc, prot
        if add_dent:
            pl.shape_key_add(name="Basis", from_mix=False)
            sk_h = pl.shape_key_add(name="HeadDent", from_mix=False)
            for idx, vt in enumerate(pl.data.vertices):
                r2, top_w = (vt.co.x / 0.145) ** 2 + (vt.co.y / 0.115) ** 2, SA.smoothstep(0.042, 0.092, vt.co.z)
                sk_h.data[idx].co = Vector((vt.co.x, vt.co.y, vt.co.z - 0.050 * math.exp(-r2) * top_w + 0.011 * math.exp(-((math.sqrt(r2) - 1.22) / 0.34) ** 2) * top_w))
            for fr, vl in ((1, 0.0), (f_fl - 6, 0.0), (f_fl, 0.85), (f_fl + 4, 1.0), (f_fl + 10, 0.88), (f_fl + 18, 0.94), (tf, 0.94)):
                sk_h.value = vl; sk_h.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(pl.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
            st["pillow_cradle"] = True
        SA.keyframe_visibility(pl, [(int(C.TOWER_SWAP_FRAME), tf)], total_frames=tf)
    return st


def _scale_light_in_windows(name: str, windows: list[tuple[int, int, float]], tf: int) -> bool:
    """Attenuate a light strictly inside target frame windows without altering any already-approved QA-R2 beats!"""
    lo = bpy.data.objects.get(name)
    if lo is None or lo.type != "LIGHT" or lo.data is None: return False
    ld, ad = lo.data, getattr(lo.data, "animation_data", None)
    fc = next((f for f in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)) if f.data_path == "energy"), None) if (ad and ad.action) else None
    def _base(fr: int) -> float: return float(fc.evaluate(float(fr))) if fc is not None else float(ld.energy)
    sample_fs = {1, tf}
    if fc is not None: sample_fs.update(int(round(kp.co.x)) for kp in fc.keyframe_points)
    for fa, fb, _ in windows: sample_fs.update((max(1, fa - 1), fa, fb, min(tf, fb + 1)))
    keys = []
    for fr in sorted(sample_fs):
        mul = 1.0
        for fa, fb, m in windows:
            if fa <= fr <= fb: mul *= m
        keys.append((fr, _base(fr) * mul))
    ld.animation_data_clear()
    for fr, en in keys: ld.energy = en; ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, interp="CONSTANT", data_paths=("energy",))
    return True


def polish_ceiling_and_hero_lighting_q3(env: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Brighten Env_P16_Ceiling to clean matte warm off-white plaster (NOT concrete!) & tame frontal hero keys -22% in f360/442/612."""
    _ = C; env_root = env.get("env_root")
    if (mc := bpy.data.materials.get("Mat_P16_NightCeiling")) is not None:
        mc.use_nodes = True; nt = mc.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, bs, tc, ns_b, ns_f, mx_c, ao, mr_ao, mx_ao, bmp, bev = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeAmbientOcclusion", "ShaderNodeMapRange", "ShaderNodeMix", "ShaderNodeBump", "ShaderNodeBevel"))
        if env_root is not None: tc.object = env_root
        ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value = 2.0, 3.0
        ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value = 165.0, 4.0
        mx_c.data_type, mx_c.blend_type, mx_c.clamp_factor = "RGBA", "MIX", True
        mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = (0.78, 0.75, 0.71, 1.0), (0.87, 0.84, 0.79, 1.0)
        ao.samples, ao.inputs["Distance"].default_value = 8, 0.32
        mr_ao.clamp, mr_ao.inputs["To Min"].default_value, mr_ao.inputs["To Max"].default_value = True, 0.84, 1.0
        mx_ao.data_type, mx_ao.blend_type, mx_ao.clamp_factor, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", True, 0.70
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value, bev.samples, bev.inputs["Radius"].default_value = 0.035, 0.0005, 4, 0.003
        for s, d in ((tc.outputs["Object"], ns_b.inputs["Vector"]), (tc.outputs["Object"], ns_f.inputs["Vector"]), (ns_b.outputs["Fac"], mx_c.inputs[0]), (ao.outputs["AO"], mr_ao.inputs["Value"]), (mx_c.outputs[2], mx_ao.inputs[6]), (mr_ao.outputs["Result"], mx_ao.inputs[7]), (mx_ao.outputs[2], bs.inputs["Base Color"]), (ns_f.outputs["Fac"], bmp.inputs["Height"]), (bev.outputs["Normal"], bmp.inputs["Normal"]), (bmp.outputs["Normal"], bs.inputs["Normal"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
            nt.links.new(s, d)
        for k, v in (("Metallic", 0.0), ("Roughness", 0.90), ("Diffuse Roughness", 0.86), ("Specular IOR Level", 0.14), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
    if (cb := bpy.data.objects.get("L_P16_CeilingSoftBounce")) is not None and cb.data:
        cb.data.animation_data_clear()
        BENV._kf_energy(cb, ((1, 52.0), (742, 52.0), (743, 0.0), (1176, 0.0), (1177, 56.0), (tf, 56.0)))
    wins = [(337, 504, 0.78), (561, 672, 0.78)]
    trimmed = sum(_scale_light_in_windows(lnm, wins, tf) for lnm in ("L_P16_WarmKey", "L_V4_P16_HeroWarmBounce", "L_V4_P16_HeroMoonFill", "L_P16_MoonRim", "L_P16_MoonShaft", "L_P16_WarmFill"))
    return {"ceiling_clean": True, "frontal_keys_trimmed": trimmed}
