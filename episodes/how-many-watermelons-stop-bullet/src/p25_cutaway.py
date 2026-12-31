"""p25_cutaway.py — S3-25 V7 Subsurf-L2 Quad-Grid Watermelon Cutaway, Continuous Radial Shader & Grounded Spray (<= 330L)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p25_env_materials as P25ENV  # noqa: E402
import p25_melons_vfx as P25M  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_sets as W4S  # noqa: E402
import studio_wave4_shaders as W4SH  # noqa: E402


def _kf(ob: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items():
        setattr(ob, a, v); ob.keyframe_insert(a, frame=int(fr))


def _build_cutaway_unified_mat(name: str, C: Any) -> Any:
    """Continuous LOCAL-SPACE RADIAL shader (ZERO Minecraft stairs!): dark-green rind -> cream pith -> #6B0A10 ruby flesh."""
    ry, rz = float(C.MELON_HALF_Y), float(C.MELON_RAD)
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj=None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    yn, zn = W4SH._math(nt, "DIVIDE", sep.outputs["Y"], ry), W4SH._math(nt, "DIVIDE", sep.outputs["Z"], rz)
    rho = W4SH._math(nt, "SQRT", W4SH._math(nt, "ADD", W4SH._math(nt, "MULTIPLY", yn, yn), W4SH._math(nt, "MULTIPLY", zn, zn)))

    n_fib, n_mac, n_edge = W4SH._noise(nt, vec, 58.0, 6.0, 0.68), W4SH._noise(nt, vec, 22.0, 5.0, 0.58), W4SH._noise(nt, vec, 36.0, 5.0, 0.62)
    v_cell = W4SH._voronoi(nt, vec, 780.0).outputs["Distance"]
    pat = W4SH._mix_flt(nt, 0.38, v_cell, n_fib)

    rind_w = W4SH._mr(nt, rho, 0.946, 0.960, 0.0, 1.0, smooth=True)
    rho_org = W4SH._math(nt, "ADD", rho, W4SH._mr(nt, n_edge, 0.2, 0.8, -0.014, 0.014))
    pith_w = W4SH._math(nt, "MULTIPLY", W4SH._mr(nt, rho_org, 0.848, 0.882, 0.0, 1.0, smooth=True), W4SH._math(nt, "SUBTRACT", 1.0, rind_w, clamp=True), clamp=True)
    cav_w = W4SH._mr(nt, sep.outputs["X"], -0.0165, -0.0058, 1.0, 0.0, smooth=True)

    flesh_rgb = W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.40, n_mac, pat), (0.085, 0.0020, 0.0036), (0.148, 0.0032, 0.0055))
    cav_rgb = W4SH._mix_rgb(nt, pat, (0.028, 0.0006, 0.0011), (0.064, 0.0015, 0.0025))
    pith_rgb = W4SH._mix_rgb(nt, W4SH._mr(nt, rho, 0.855, 0.955, 0.0, 1.0, smooth=True), (0.43, 0.44, 0.31), (0.28, 0.36, 0.20))
    rind_rgb, n_mott, _nw, n_dimp = P25ENV.build_rind_color_nodes(nt, vec)

    col_ao, _ = W4SH._ao_mul(nt, W4SH._mix_rgb(nt, rind_w, W4SH._mix_rgb(nt, pith_w, W4SH._mix_rgb(nt, cav_w, flesh_rgb, cav_rgb), pith_rgb), rind_rgb), dist=0.022, ao_lo=0.38)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mix_flt(nt, rind_w, W4SH._mix_flt(nt, pith_w, W4SH._mix_flt(nt, cav_w, W4SH._mr(nt, n_fib, 0.2, 0.8, 0.12, 0.19), 0.09), 0.54), W4SH._mr(nt, n_mott, 0.2, 0.8, 0.32, 0.46)), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._mix_flt(nt, rind_w, W4SH._mix_flt(nt, pith_w, W4SH._mix_flt(nt, cav_w, 0.82, 0.96), 0.16), 0.34), bsdf.inputs["Coat Weight"])
    nt.links.new(W4SH._mix_flt(nt, rind_w, W4SH._mix_flt(nt, pith_w, W4SH._mix_flt(nt, cav_w, W4SH._mr(nt, v_cell, 0.1, 0.85, 0.05, 0.09), 0.032), 0.22), 0.16), bsdf.inputs["Coat Roughness"])
    nt.links.new(W4SH._mix_flt(nt, rind_w, W4SH._mix_flt(nt, pith_w, W4SH._mix_flt(nt, cav_w, 0.28, 0.16), 0.14), 0.07), bsdf.inputs["Subsurface Weight"])
    nt.links.new(W4SH._bump(nt, W4SH._mix_flt(nt, rind_w, W4SH._mix_flt(nt, pith_w, pat, n_edge), n_dimp), W4SH._mix_flt(nt, rind_w, W4SH._mix_flt(nt, pith_w, W4SH._mix_flt(nt, cav_w, 0.26, 0.38), 0.14), 0.14), 0.00048), bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs:
        nt.links.new(W4SH._bump(nt, n_mac, 0.07, 0.00032), bsdf.inputs["Coat Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    W4SH._set(bsdf, **{"Metallic": 0.0, "IOR": 1.34, "Diffuse Roughness": 0.32, "Specular IOR Level": 0.45, "Subsurface Scale": 0.0065, "Subsurface Radius": (0.95, 0.035, 0.030), "Subsurface IOR": 1.34, "Subsurface Anisotropy": 0.62, "Coat IOR": 1.34})
    return mat


def _find_frame_for_y(C: Any, y_target: float, f0: int, f1: int) -> float:
    lo, hi = float(f0), float(f1)
    if C.bullet_pos_at(lo)[1] >= y_target: return lo
    if C.bullet_pos_at(hi)[1] <= y_target: return hi
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if C.bullet_pos_at(mid)[1] < y_target: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)


def _key_melon_recoil_shudder(ob: Any, cy: float, f_ent: int, f_ex: int, is_m5: bool, C: Any) -> None:
    """Physical rind impact recoil shudder (damped spring Y-jolt + elastic micro-pulse) at entry & exit of each melon."""
    f0, f1 = int(C.CUTAWAY_RANGE[0]), int(C.CUTAWAY_RANGE[1])
    impacts = [(f_ent, 0.0055 if not is_m5 else 0.0042)] + ([] if is_m5 else [(f_ex, 0.0042)])
    kfs = {f0, f1}
    for fi, _ in impacts:
        kfs.update(range(max(f0, fi - 1), min(f1, fi + 22) + 1, 2)); kfs.update((max(f0, fi - 1), min(f1, fi + 22)))
    for fr in sorted(kfs):
        dy = sc_d = 0.0
        for fi, amp in impacts:
            if fi <= fr <= fi + 22:
                u = (fr - fi) / 22.0; env = math.exp(-3.8 * u) * (1.0 - u)
                dy += amp * env * math.sin(math.pi * u * 2.6 + 0.35); sc_d += 0.015 * env * math.sin(math.pi * u * 3.2)
        _kf(ob, fr, location=Vector((0.0, cy + dy, C.Z_LINE)), scale=Vector((1.0 + sc_d * 0.6, 1.0 - sc_d * 0.5, 1.0 + sc_d * 0.8)))
    SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")


def _build_sculpted_cut_melon(col: Any, idx: int, cy: float, mats: dict[str, Any], mat_unified: Any, C: Any) -> tuple[Any, list[Any]]:
    """Build pure-quad Subsurf-L2 half-melon (168-seg smooth elliptical rim, ZERO pole slivers, ZERO Minecraft bands!)."""
    rx, ry, rz, nu_y, nv_z, n_lat = C.MELON_RAD, C.MELON_HALF_Y, C.MELON_RAD, 48, 36, 12
    bm, grid, ab_grid = bmesh.new(), [], []
    for iy in range(nu_y + 1):
        u = (iy / float(nu_y)) * 2.0 - 1.0
        col_v, col_ab = [], []
        for iz in range(nv_z + 1):
            vr = (iz / float(nv_z)) * 2.0 - 1.0; v = 0.72 * vr + 0.28 * (vr ** 3)
            a, b = u * math.sqrt(max(0.0, 1.0 - 0.5 * v * v)), v * math.sqrt(max(0.0, 1.0 - 0.5 * u * u))
            yv, zv, rho = ry * a, max(-rz, rz * b), math.hypot(a, b)
            xv = (-0.0010 - 0.0016 * SA.smoothstep(0.955, 1.0, rho)) if rho >= 0.955 else (SA.lerp(-0.0028, -0.0013, SA.smoothstep(0.862, 0.955, rho)) if rho >= 0.862 else -0.0032)
            col_v.append(bm.verts.new((xv, yv, zv))); col_ab.append((a, b))
        grid.append(col_v); ab_grid.append(col_ab)
    for iy in range(nu_y):
        for iz in range(nv_z):
            bm.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1])).material_index = 0

    perim_v = [grid[iy][0] for iy in range(nu_y)] + [grid[nu_y][iz] for iz in range(nv_z)] + [grid[iy][nv_z] for iy in range(nu_y, 0, -1)] + [grid[0][iz] for iz in range(nv_z, 0, -1)]
    perim_ab = [ab_grid[iy][0] for iy in range(nu_y)] + [ab_grid[nu_y][iz] for iz in range(nv_z)] + [ab_grid[iy][nv_z] for iy in range(nu_y, 0, -1)] + [ab_grid[0][iz] for iz in range(nv_z, 0, -1)]
    np_len, dome_rings = len(perim_v), [perim_v]
    for il in range(1, n_lat):
        phi = (il / float(n_lat)) * (0.48 * math.pi); cp, sp = math.cos(phi), math.sin(phi)
        dome_rings.append([bm.verts.new((-rx * sp, ry * a * cp, max(-rz, rz * b * cp))) for a, b in perim_ab])
    v_back_c = bm.verts.new((-rx, 0.0, 0.0))
    for r0, r1 in zip(dome_rings, dome_rings[1:]):
        for k in range(np_len): bm.faces.new((r0[(k + 1) % np_len], r0[k], r1[k], r1[(k + 1) % np_len])).material_index = 1
    for k in range(np_len): bm.faces.new((dome_rings[-1][(k + 1) % np_len], dome_rings[-1][k], v_back_c)).material_index = 1

    rng_s = random.Random(2570 + idx)
    for ring_s, cnt in ((0.48, 8), (0.68, 12)):
        for k in range(cnt):
            ang = math.tau * (k + 0.31 * idx) / float(cnt) + rng_s.uniform(-0.08, 0.08)
            sy, sz = ry * ring_s * math.cos(ang), rz * ring_s * math.sin(ang)
            if abs(sz) >= 0.042 and abs(sy) <= ry * 0.78:
                P25M.add_teardrop_seed(bm, Vector((-0.0036, sy, sz)), Euler((ang + math.pi * 0.5, 0.0, math.pi * 0.5), "XYZ"), mi=2, sc=1.05)

    ob = W4S._bm_finish(col, f"Hero_P25_CutMelon_{idx + 1}", bm, [mat_unified, mats["rind"], mats["seed"]], smooth=True, loc=(0.0, cy, C.Z_LINE))
    sub = ob.modifiers.new("Subsurf_CutMelon", "SUBSURF"); sub.levels, sub.render_levels = 0, 2
    ob.shape_key_add(name="Basis", from_mix=False)

    is_m5, n_seg = (idx == 4), 6
    y_stop_loc = (C.Y_BULLET_STOP - cy) if is_m5 else ry
    y_span = y_stop_loc + ry
    r_peak, d_peak, bulge_max = (0.0155 if is_m5 else 0.040 - 0.0035 * idx), (0.018 if is_m5 else 0.039 - 0.0030 * idx), (0.002 if is_m5 else 0.0090 - 0.0011 * idx)
    sk_list, f_cut0, f_cut1 = [], int(C.CUTAWAY_RANGE[0]), int(C.CUTAWAY_RANGE[1])
    for s_i in range(n_seg):
        sk = ob.shape_key_add(name=f"Carve_{s_i}", from_mix=False)
        ya, yb = -ry + y_span * (s_i / float(n_seg)), -ry + y_span * ((s_i + 1) / float(n_seg))
        ym, half_w = 0.5 * (ya + yb), max(0.010, yb - ya)
        for vi, v in enumerate(ob.data.vertices):
            p = v.co.copy()
            if (s_i == 0 and p.y <= ym) or (s_i == n_seg - 1 and (not is_m5) and p.y >= ym): wy = 1.0
            else:
                wy = max(0.0, 1.0 - abs(p.y - ym) / half_w); wy = wy * wy * (3.0 - 2.0 * wy)
            if (is_m5 and p.y > y_stop_loc + 0.008) or wy <= 1e-4:
                sk.data[vi].co = p; continue
            ua = SA.clamp((p.y + ry) / max(1e-5, y_span), 0.0, 1.0)
            if is_m5:
                er = r_peak * (0.68 + 0.32 * math.sin(math.pi * ua)) * (1.0 - 0.38 * (ua ** 2.2))
                ed = d_peak * (0.72 + 0.28 * math.sin(math.pi * ua)) * (1.0 - 0.22 * (ua ** 2.2))
            else:
                s_u = max(0.0, math.sin(math.pi * ua)) ** 0.65
                er, ed = r_peak * (0.48 + 0.52 * s_u), d_peak * (0.52 + 0.48 * s_u)
            if p.x > -0.010 and abs(p.z) < er * 1.12:
                rzn = min(1.0, abs(p.z) / max(1e-5, er))
                jag = 1.0 + 0.12 * math.sin(58.0 * p.y + 72.0 * p.z + idx) * math.cos(44.0 * p.y - 60.0 * p.z)
                p.x -= wy * ed * (max(0.0, math.cos(0.5 * math.pi * rzn)) ** 0.72) * jag
                if abs(p.z) > 0.004: p.z += math.copysign(wy * 0.0042 * math.sin(math.pi * rzn), p.z)
            elif p.x <= -0.010 and abs(p.z) > 0.050:
                p.z = max(-rz, p.z + math.copysign(wy * bulge_max * (abs(p.z) / rz), p.z)); p.x -= wy * bulge_max * 0.60
            sk.data[vi].co = p
        fa = max(f_cut0, int(round(_find_frame_for_y(C, cy + ya - 0.008, f_cut0, int(C.EV["bullet_stop"])))))
        fb = max(fa + 3, min(f_cut1, int(round(_find_frame_for_y(C, cy + yb + 0.004, f_cut0, int(C.EV["bullet_stop"])) + (9 if not is_m5 else 4)))))
        marks = [(1, 0.0), (f_cut0 - 1, 0.0), (f_cut0, 0.18), (fb, 1.0), (f_cut1, 1.0)] if (idx == 0 and s_i == 0) else [(1, 0.0), (max(1, fa - 1), 0.0), (fb, 1.0), (f_cut1, 1.0)]
        for fr, vl in marks: sk.value = float(vl); sk.keyframe_insert("value", frame=int(fr))
        sk_list.append(sk)

    SA.set_fcurve_interp(ob.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    _key_melon_recoil_shudder(ob, cy, int(round(_find_frame_for_y(C, cy - ry, f_cut0, int(C.EV["bullet_stop"])))), int(round(_find_frame_for_y(C, cy + y_stop_loc, f_cut0, int(C.EV["bullet_stop"])))), is_m5, C)
    SA.keyframe_visibility(ob, [(f_cut0, f_cut1)], total_frames=int(C.TOTAL_FRAMES))
    return ob, sk_list


def _build_cutaway_hydro_bursts(col: Any, mats: dict[str, Any], C: Any) -> list[Any]:
    """Physically grounded radial droplets, ragged pulp, seeds & soft mist erupting from entry/exit holes (ZERO origami wings!)."""
    tf, f_cut0, f_cut1, rng, fx_objs = int(C.TOTAL_FRAMES), int(C.CUTAWAY_RANGE[0]), int(C.CUTAWAY_RANGE[1]), random.Random(2655), []
    for idx, cy in enumerate(C.MELON_CENTERS_Y):
        is_m5, y_ent = (idx == 4), cy - C.MELON_HALF_Y
        y_ex = C.Y_BULLET_STOP if is_m5 else (cy + C.MELON_HALF_Y)
        f_ent = int(round(_find_frame_for_y(C, y_ent, f_cut0, int(C.EV["bullet_stop"]))))
        f_mid = int(round(_find_frame_for_y(C, cy, f_cut0, int(C.EV["bullet_stop"]))))
        f_ex = int(round(_find_frame_for_y(C, y_ex, f_cut0, int(C.EV["bullet_stop"]))))

        for mi_i, (ym0, fm0, d_drift) in enumerate([(y_ent, f_ent, Vector((0.05, -0.09, 0.04)))] + ([] if is_m5 else [(y_ex, f_ex, Vector((0.06, 0.11, 0.04)))])):
            bm_m = bmesh.new(); bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=0.030)
            for v in bm_m.verts: v.co *= 1.0 + 0.25 * math.sin(24.0 * v.co.x + idx) * math.cos(22.0 * v.co.z)
            mo = W4S._bm_finish(col, f"VFX_P25_CutMist_{idx + 1}_{mi_i}", bm_m, [mats["aerosol"]], smooth=True); mo.visible_shadow = False
            fm_end = min(f_cut1, fm0 + 36)
            for fr in sorted({fm0, min(fm_end, fm0 + 5), min(fm_end, fm0 + 18), fm_end}):
                u = (fr - fm0) / float(max(1, fm_end - fm0))
                sc = max(0.001, (0.28 + 0.95 * math.sin(math.pi * min(1.0, u))) * (1.0 - 0.98 * (u ** 2.2)))
                _kf(mo, fr, location=Vector((0.012, ym0, C.Z_LINE)) + d_drift * (u ** 0.7), scale=Vector((sc, sc, sc)))
            SA.set_fcurve_interp(mo, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(mo, [(fm0, fm_end)], total_frames=tf); fx_objs.append(mo)

        for pi in range(50 if not is_m5 else 32):
            kind, bm_p = ("Seed" if (pi % 6 == 0) else ("Pulp" if (pi % 5 == 1) else "Drop")), bmesh.new()
            if kind == "Seed": P25M.add_teardrop_seed(bm_p, Vector(), Euler(), mi=0, sc=1.0); mat_p = mats["seed"]
            elif kind == "Pulp": P25M.add_ragged_pulp_chunk(bm_p, rng.uniform(0.0032, 0.0088), rng); mat_p = mats["flesh"]
            else:
                rr = rng.uniform(0.0016, 0.0048)
                bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=1.0, matrix=Matrix.Diagonal((rr, rr * rng.uniform(1.6, 2.5), rr, 1.0))); mat_p = mats["juice"]
            ob = W4S._bm_finish(col, f"VFX_P25_CutPart_{idx + 1}_{pi:02d}", bm_p, [mat_p], smooth=(kind != "Pulp")); ob.visible_shadow = (kind != "Drop")
            slot = pi % 3
            f0 = f_ent if slot == 0 else (f_mid if (slot == 1 or is_m5) else f_ex)
            y0 = y_ent if slot == 0 else (cy if (slot == 1 or is_m5) else y_ex)
            orig = Vector((0.006, y0 + rng.uniform(-0.012, 0.012), C.Z_LINE + rng.uniform(-0.012, 0.012)))
            vy = rng.uniform(-0.28, -0.05) if slot == 0 else (rng.uniform(-0.14, 0.18) if slot == 1 else rng.uniform(0.08, 0.34))
            vel = Vector((rng.uniform(0.04, 0.22), vy, rng.uniform(-0.12, 0.32))) * (0.55 if is_m5 else 1.0)
            base_r, wrot = Vector((0.0, 1.0, 0.0)).rotation_difference(vel.normalized()).to_euler("XYZ"), Vector((rng.uniform(-12, 12), rng.uniform(-12, 12), rng.uniform(-12, 12)))
            for fr in sorted(set(range(f0, min(f_cut1, f0 + 48) + 1, 6)) | {f0, min(f_cut1, f0 + 2), min(f_cut1, f0 + 60), f_cut1}):
                t = (fr - f0) / 60.0; drag = (1.0 - math.exp(-3.0 * t)) / 3.0
                p = orig + vel * drag + Vector((0.0, 0.0, -1.35 * t * t))
                p.x, p.z = min(0.18, p.x), max(C.Z_TABLE + 0.005, min(C.Z_LINE + 0.12, p.z))
                sc = SA.smoothstep(float(f0), float(f0 + 2), float(fr)) * 0.85 + 0.15
                _kf(ob, fr, location=p, rotation_euler=(base_r if kind == "Drop" else Euler(wrot * min(t, 0.6), "XYZ")), scale=Vector((sc, sc, sc)))
            SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f0, f_cut1)], total_frames=tf); fx_objs.append(ob)
    return fx_objs


def build_solid_cutaway_row(col: Any, mats: dict[str, Any], C: Any) -> dict[str, Any]:
    """Assemble V7 Subsurf-L2 Smooth Radial Cutaway Row (Melons #1-#5) + impact shudder + grounded hydro spray."""
    mat_unified = _build_cutaway_unified_mat("Mat_P25_CutawayUnified", C)
    cut_melons, sk_map = [], {}
    for idx, cy in enumerate(C.MELON_CENTERS_Y):
        ob, sks = _build_sculpted_cut_melon(col, idx, cy, mats, mat_unified, C)
        cut_melons.append(ob); sk_map[idx] = sks
    return {"cutaway_melons": cut_melons, "shape_keys": sk_map, "cutaway_fx": _build_cutaway_hydro_bursts(col, mats, C), "mat_cutflesh": mat_unified}
