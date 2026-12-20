"""hero_hydro_splash.py — V5 Jagged Tapered PET Petals, Asymmetric Ragged Perforated Aerated Splash Sheets, Thin Broken Arcs & 432+ Sunlit Droplets (<= 340 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import waterjugs_contract as C  # noqa: E402


def _finish(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_thin_arc(bm: Any, pts: list[Vector], radii: list[float], n_seg: int = 8) -> None:
    """Build thin broken UV-mapped ballistic liquid ligament (radius <= 2.4mm -> diameter <= 4.8mm)."""
    uv_layer = bm.loops.layers.uv.verify()
    v_rings = []
    for k, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, k + 1)] - pts[max(0, k - 1)]).normalized()
        rot = tang.to_track_quat("Z", "Y").to_matrix()
        r = radii[k]
        v_rings.append([bm.verts.new(p + rot @ Vector((r * math.cos(2 * math.pi * i / n_seg), r * math.sin(2 * math.pi * i / n_seg), 0.0))) for i in range(n_seg)])
    n_k = max(1, len(v_rings) - 1)
    for k in range(n_k):
        v0, v1 = k / float(n_k), (k + 1) / float(n_k)
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            f_bm = bm.faces.new((v_rings[k][i], v_rings[k][ni], v_rings[k + 1][ni], v_rings[k + 1][i]))
            f_bm.smooth = True
            for lp, uv in zip(f_bm.loops, ((0.5, v0), (0.5, v0), (0.5, v1), (0.5, v1))):
                lp[uv_layer].uv = uv
    for end_pt, ring, rev in ((pts[0] - (pts[1] - pts[0]).normalized() * radii[0], v_rings[0], True), (pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1], v_rings[-1], False)):
        tip = bm.verts.new(end_pt)
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            tri = (tip, ring[ni], ring[i]) if rev else (tip, ring[i], ring[ni])
            f_bm = bm.faces.new(tri)
            f_bm.smooth = True
            for lp in f_bm.loops:
                lp[uv_layer].uv = (0.5, 0.05 if rev else 0.92)


def build_torn_peeled_jug(
    jug_idx: int, rings: list[tuple[float, float, float]],
    squircle_fn: Callable[[float, float, float, float], tuple[float, float]],
    mat_torn: Any, col: Any, j_root: Any,
) -> list[Any]:
    """Rooted irregular jagged tapered PET petals strictly inside [RACK_X0, RACK_X1] (w_row = p_w * (1 - 0.90 * v**1.25))."""
    f_burst = C.top_jug_burst_frame(jug_idx)
    r_w = 0.5 * C.JUG_W
    objs: list[Any] = []
    z_cut = 0.082 if jug_idx == 0 else 0.102
    base_rings = [r for r in rings if r[0] <= z_cut]

    bm_b = bmesh.new()
    n_seg = 48
    v_rings = []
    for r_i, (z, rad, p) in enumerate(base_rings):
        is_rim = (r_i == len(base_rings) - 1)
        ring = []
        for i in range(n_seg):
            th = (2.0 * math.pi * i) / n_seg
            rad_flare = rad * (1.06 if is_rim else (1.02 if r_i == len(base_rings) - 2 else 1.0))
            x, y = squircle_fn(th, rad_flare, rad_flare, p)
            if is_rim:
                asym = (-0.018 * math.sin(th + 0.6)) if jug_idx == 0 else (+0.022 * math.cos(th - 0.8))
                z_jag = max(0.042, z + asym + 0.015 * math.sin(th * 5.0 + jug_idx * 2.1) + 0.009 * math.cos(th * 9.0 - jug_idx))
            else:
                z_jag = z
            ring.append(bm_b.verts.new((x, y, z_jag)))
        v_rings.append(ring)
    for r in range(len(v_rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm_b.faces.new((v_rings[r][i], v_rings[r][ni], v_rings[r + 1][ni], v_rings[r + 1][i])).smooth = True
    c0 = bm_b.verts.new((0.0, 0.0, 0.002))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        bm_b.faces.new((c0, v_rings[0][ni], v_rings[0][i])).smooth = True
    torn_base = _finish(f"Hero_JugTornBase_Top_{jug_idx + 1}", bm_b, mat_torn, col, j_root)
    SA.keyframe_visibility(torn_base, [(f_burst, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    objs.append(torn_base)

    # 10 irregular jagged tapered outward-peeled PET petals rooted along torn rim, flaring cleanly from f=586 onward!
    for k in range(10):
        ang = (k * 2.0 * math.pi / 10.0) + (0.22 if jug_idx == 0 else 0.46) + 0.12 * math.sin(k * 2.7 + jug_idx)
        left_side_j1 = (jug_idx == 0) and (math.cos(ang) < -0.15)
        front_cap_zone = (math.sin(ang) < -0.35) and (math.cos(ang) > 0.15)
        bm_p = bmesh.new()
        nu, nv = 6, 9
        if left_side_j1:
            p_h = 0.036 + 0.012 * ((k * 3) % 3) / 2.0
        elif front_cap_zone:
            p_h = 0.048 + 0.014 * ((k + 1) % 3) / 2.0
        else:
            p_h = 0.052 + 0.032 * (((k * 3 + jug_idx * 2) % 5) / 4.0)
        p_w = 0.036 + 0.011 * ((k + jug_idx) % 2)
        skew = 0.006 * math.sin(k * 2.3 + jug_idx * 1.7)
        grid = []
        for iv in range(nv + 1):
            v = iv / float(nv)
            w_row = p_w * (1.0 - 0.90 * (v ** 1.25))  # Sharp organic jagged tapered tear tip!
            y_curl = (0.011 if left_side_j1 else 0.020) * (v ** 1.65)
            row = []
            for iu in range(nu + 1):
                u_c = (iu / float(nu)) - 0.5
                notch = 1.0 + 0.16 * math.sin(v * 11.0 + k * 2.1 + iu * 1.5) * v
                x_v = u_c * w_row * notch + skew * (v ** 1.3)
                z_cur = v * p_h - 0.006 * (v ** 3.0) + 0.008 * math.sin(iu * 2.3 + k * 1.9 + jug_idx) * (v ** 1.35)
                row.append(bm_p.verts.new((x_v, y_curl, max(0.0, z_cur))))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                bm_p.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu])).smooth = True
        bmesh.ops.solidify(bm_p, geom=list(bm_p.faces), thickness=0.0010)
        for f_bm in bm_p.faces:
            f_bm.smooth = True
        petal = _finish(f"Hero_TopJug{jug_idx + 1}_Petal{k}", bm_p, mat_torn, col, j_root)
        px, py = squircle_fn(ang, r_w * 0.96, r_w * 0.96, 3.8)
        asym = (-0.014 * math.sin(ang + 0.6)) if jug_idx == 0 else (+0.018 * math.cos(ang - 0.8))
        z_root = max(0.068, z_cut + asym + 0.008 * math.sin(ang * 5.0 + jug_idx * 2.1) - 0.004)
        petal.location = Vector((px, py, z_root))
        SA.keyframe_visibility(petal, [(f_burst, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        drape_tilt = (0.48 + 0.07 * (k % 2)) if left_side_j1 else (0.76 + 0.20 * math.sin(k * 1.9 + jug_idx))
        for df, tilt in ((0, 0.30), (10, drape_tilt * 0.68), (36, drape_tilt * 0.96), (120, drape_tilt), (320, drape_tilt * 1.02), (620, drape_tilt * 1.03)):
            fi = min(C.TOTAL_FRAMES, f_burst + df)
            petal.rotation_euler = Euler((-tilt, 0.0, ang - 0.5 * math.pi), "XYZ")
            petal.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(petal, interp="BEZIER", handle_type="AUTO_CLAMPED")
        objs.append(petal)
    return objs


def _build_organic_liquid_eruption(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Narrow fragmented translucent liquid ribbons + stretched clear refractive ligaments + airy mist (ZERO white feathers!)."""
    objs: list[Any] = []
    for j_idx in range(2):
        xc, fb = C.JUG_XS[j_idx], C.top_jug_burst_frame(j_idx)
        rng = random.Random(30521 + j_idx * 251)
        h_mult = 1.02 if j_idx == 0 else 0.78
        x_cap = +0.15 if j_idx == 0 else +0.060  # Keeps >=15mm sunlit gap before Top Jug #3 wall (+0.255)
        lean_x = -0.036 if j_idx == 0 else -0.028
        # 1. 10 Narrow fragmented translucent liquid ribbons per jug (span 0.16-0.34 rad -> ZERO wide feather blades!)
        for s_k in range(10):
            ang0 = (s_k * 2.0 * math.pi / 10.0) + rng.uniform(-0.20, 0.20) + (0.18 if j_idx == 0 else 0.65)
            span, r_base, r_top = rng.uniform(0.16, 0.34), rng.uniform(0.020, 0.042), rng.uniform(0.058, 0.120) * (1.0 if j_idx == 0 else 0.84)
            h_sheet, curl_out = rng.uniform(0.11, 0.24) * h_mult, rng.uniform(0.008, 0.028)
            bm_s = bmesh.new()
            uv_layer = bm_s.loops.layers.uv.new("UVMap")
            nu, nv = 9, 10
            grid = []
            for iv in range(nv + 1):
                v = iv / float(nv)
                row = []
                for iu in range(nu + 1):
                    u = iu / float(nu)
                    th = ang0 + (u - 0.5) * span * (0.82 + 0.36 * v)
                    jag_h = 1.0 + 0.24 * math.sin(u * 11.0 + s_k * 2.3 + j_idx) * (v ** 1.2) + 0.14 * math.cos(u * 19.0 - s_k) * v
                    r_v = C.lerp(r_base, r_top, v ** 0.86) * (1.0 + 0.18 * math.sin(v * 8.0 + u * 6.0 + s_k)) + curl_out * (v ** 2.0)
                    row.append(bm_s.verts.new((min(x_cap, r_v * math.cos(th) + lean_x * v), r_v * math.sin(th) * (0.90 if j_idx == 0 else 1.0), h_sheet * (1.35 * v - 0.50 * v * v) * jag_h)))
                grid.append(row)
            for iv in range(nv):
                for iu in range(nu):
                    f_bm = bm_s.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                    f_bm.smooth = True
                    for lp, uv in zip(f_bm.loops, ((iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv))):
                        lp[uv_layer].uv = uv
            sh = _finish(f"Hero_VFX_SplashSheet_J{j_idx + 1}_{s_k:02d}", bm_s, mats["water_spray"], col, parent)
            f_end = min(890, fb + rng.randint(235, 272))
            SA.keyframe_visibility(sh, [(fb, f_end)], total_frames=C.TOTAL_FRAMES)
            for df, sx, sz, dz in ((0, 0.18, 0.16, 0.0), (10, 0.94, 1.02, 0.016), (42, 1.08, 1.06, 0.028), (115, 1.02, 0.58, 0.002), (175, 0.84, 0.34, -0.018), (245, 0.48, 0.06, -0.046)):
                fi = min(f_end, fb + df)
                sh.location, sh.scale = Vector((xc, 0.0, C.Z_TOP_LINE - 0.018 + dz)), (sx, sx, sz)
                sh.keyframe_insert("location", frame=fi); sh.keyframe_insert("scale", frame=fi)
            SA.set_fcurve_interp(sh, interp="BEZIER", handle_type="AUTO_CLAMPED")
            objs.append(sh)

        # 2. 16 Stretched clear refractive liquid ligaments (pure Glass IOR=1.333 water_jet, beaded radius 1.0-2.1mm!)
        for k in range(16):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            if j_idx == 1 and math.cos(ang) > 0.35: ang = math.pi - ang
            r0_off, z0_off, arc_len, peak_z, rad_base = rng.uniform(0.026, 0.072), rng.uniform(0.028, 0.135) * h_mult, rng.uniform(0.048, 0.125), rng.uniform(0.055, 0.165) * h_mult, rng.uniform(0.0011, 0.0021)
            bm_a, pts, rads = bmesh.new(), [], []
            for iv in range(11):
                v = iv / 10.0
                r_out = r0_off + arc_len * v
                pts.append(Vector((min(x_cap, r_out * math.cos(ang) + lean_x * 0.6 * v), r_out * math.sin(ang) * 0.90, z0_off + peak_z * (1.28 * v - 0.96 * v * v))))
                rads.append(max(0.0006, rad_base * (1.0 - 0.55 * abs(v - 0.45)) * (0.55 + 0.55 * abs(math.sin(v * 13.0 + k)))))
            _add_thin_arc(bm_a, pts, rads, n_seg=7)
            arc = _finish(f"Hero_VFX_SplashArc_J{j_idx + 1}_{k:02d}", bm_a, mats["water_jet"], col, parent)
            f_st, f_end = fb + rng.randint(2, 16), min(890, fb + rng.randint(238, 278))
            SA.keyframe_visibility(arc, [(f_st, f_end)], total_frames=C.TOTAL_FRAMES)
            for df, sc_xy, sc_z, dz in ((0, 0.35, 0.35, 0.0), (12, 1.0, 1.05, 0.022), (62, 1.16, 1.06, 0.046), (155, 1.18, 0.62, -0.012), (250, 0.85, 0.14, -0.062)):
                fi = min(f_end, f_st + df)
                arc.location, arc.scale = Vector((xc, 0.0, C.Z_TOP_LINE + dz)), (sc_xy, sc_xy, sc_z)
                arc.keyframe_insert("location", frame=fi); arc.keyframe_insert("scale", frame=fi)
            SA.set_fcurve_interp(arc, interp="BEZIER", handle_type="AUTO_CLAMPED")
            objs.append(arc)

        # 3. 2 Subtle airy zero-emission core spray mist plumes (<=0.34 opacity, strictly feathered inside silhouette!)
        for m_k in range(2):
            ang = m_k * math.pi + (0.45 if j_idx == 0 else 1.35)
            bm_m = bmesh.new()
            bmesh.ops.create_uvsphere(bm_m, u_segments=28, v_segments=18, radius=1.0)
            rx, rz = (0.056 + 0.014 * m_k) * (1.0 if j_idx == 0 else 0.82), (0.078 + 0.024 * m_k) * h_mult
            for v in bm_m.verts:
                p = v.co
                w = 1.0 + 0.16 * math.sin(p.x * 4.5 + m_k + j_idx) * math.cos(p.z * 5.2 - j_idx)
                v.co = Vector((min(x_cap, p.x * rx * w), p.y * rx * 0.86 * w, (p.z + 0.45) * rz * w))
            for f_bm in bm_m.faces: f_bm.smooth = True
            mist = _finish(f"Hero_VFX_SprayMist_J{j_idx + 1}_{m_k}", bm_m, mats["water_foam"], col, parent)
            f_end_m = min(880, fb + 220 + m_k * 16)
            SA.keyframe_visibility(mist, [(fb, f_end_m)], total_frames=C.TOTAL_FRAMES)
            ox, oy = math.cos(ang) * 0.020 + lean_x * 0.3, math.sin(ang) * 0.018
            for df, sc_xy, sc_z, dz in ((0, 0.20, 0.20, 0.0), (10, 0.94, 1.02, 0.020), (46, 1.08, 1.06, 0.036), (145, 0.96, 0.48, 0.002), (225, 0.40, 0.06, -0.032)):
                fi = min(f_end_m, fb + df)
                mist.location, mist.scale = Vector((xc + ox * sc_xy, oy * sc_xy, C.Z_TOP_LINE + 0.015 + dz)), (sc_xy, sc_xy, sc_z)
                mist.keyframe_insert("location", frame=fi); mist.keyframe_insert("scale", frame=fi)
            SA.set_fcurve_interp(mist, interp="BEZIER", handle_type="AUTO_CLAMPED")
            objs.append(mist)
    return objs


def _build_ballistic_water_droplets(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """432 clear glossy refractive droplets (Glass IOR=1.333) + 12 Jug #3 entry beads — absorbed on impact (ZERO shelf/sand beads!)."""
    rng = random.Random(30588)
    drops: list[Any] = []
    g = 2.75
    for d_i in range(432):
        j_idx = d_i % 2
        xc, fb = C.JUG_XS[j_idx], C.top_jug_burst_frame(j_idx) + rng.randint(0, 14)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        if j_idx == 1 and math.cos(ang) > 0.35:
            ang = math.pi - ang
        rad = rng.uniform(0.0014, 0.0033) if (d_i % 3 != 0) else rng.uniform(0.0033, 0.0056)
        elong = rng.uniform(1.30, 2.05)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
        for v in bm.verts: v.co.z *= elong
        for f_bm in bm.faces: f_bm.smooth = True
        drop = _finish(f"Hero_VFX_SplashDrop_{d_i:03d}", bm, mats["water_droplet"], col, parent)

        is_high_fall = (d_i % 3 == 0)
        spd_xy = rng.uniform(0.04, 0.24) if is_high_fall else rng.uniform(0.12, 0.56)
        vx = math.cos(ang) * spd_xy + (-0.06 if j_idx == 0 else -0.04)
        vy = math.sin(ang) * spd_xy * 0.76
        vz0 = rng.uniform(1.18, 1.92) if is_high_fall else (rng.uniform(0.62, 1.68) * (1.08 if j_idx == 0 else 0.84))
        z0, x0, y0 = C.Z_TOP_LINE + rng.uniform(-0.01, 0.08), xc + rng.uniform(-0.028, 0.028), rng.uniform(-0.024, 0.024)
        # Compute exact airborne end frame when droplet hits shelf or ground (ZERO static landed beads!)
        f_land = fb + (rng.randint(365, 445) if is_high_fall else rng.randint(270, 360))
        for df_t in range(4, 460, 4):
            t_s = df_t / 60.0
            xt, yt = x0 + vx * t_s, y0 + vy * t_s
            if j_idx == 1 and xt > 0.244: xt = 0.244 - 0.15 * (xt - 0.244)
            z_fl = (C.Z_TOP_SHELF + 0.008) if ((C.RACK_X0 <= xt <= C.RACK_X1) and abs(yt) <= 0.108) else (C.Z_GROUND + 0.060)
            if (z0 + vz0 * t_s - 0.5 * g * t_s * t_s) <= z_fl:
                f_land = fb + df_t
                break
        f_end = min(C.TOTAL_FRAMES, f_land)
        for df in (0, 12, 32, 68, 125, 195, 275, 340, 420):
            fi = min(f_end, fb + df)
            t = (fi - fb) / 60.0
            x_cur = x0 + vx * t
            if j_idx == 1 and x_cur > 0.244: x_cur = 0.244 - 0.15 * (x_cur - 0.244)
            drop.location = Vector((x_cur, y0 + vy * t, z0 + vz0 * t - 0.5 * g * t * t))
            drop.keyframe_insert("location", frame=fi)
            if fi >= f_end:
                break
        SA.set_fcurve_interp(drop, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
        SA.keyframe_visibility(drop, [(fb, f_end)], total_frames=C.TOTAL_FRAMES)
        drops.append(drop)

    f_j3, x_j3_in = C.EV["rifle_jug3_hit"], C.JUG_XS[2] - 0.5 * C.JUG_W - 0.003
    for k in range(12):
        ang = k * 2.0 * math.pi / 12.0 + rng.uniform(-0.15, 0.15)
        bm_s = bmesh.new(); bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=rng.uniform(0.0020, 0.0038))
        for f_bm in bm_s.faces: f_bm.smooth = True
        sp = _finish(f"Hero_VFX_Jug3EntryDrop_{k}", bm_s, mats["water_droplet"], col, parent)
        vz_j = 0.18 * math.sin(ang)
        t_hit = (vz_j + math.sqrt(vz_j * vz_j + 4.0 * 0.65 * (C.Z_TOP_LINE - (C.Z_TOP_SHELF + 0.008)))) / (2.0 * 0.65)
        f_end_j = min(C.TOTAL_FRAMES, f_j3 + int(t_hit * 60.0))
        for df in (0, 12, 34, 72, 130, 210):
            fi = min(f_end_j, f_j3 + df); t = (fi - f_j3) / 60.0
            sp.location = Vector((x_j3_in - (0.09 + 0.04 * (k % 3)) * t, 0.13 * math.cos(ang) * t, C.Z_TOP_LINE + vz_j * t - 0.65 * t * t))
            sp.keyframe_insert("location", frame=fi)
            if fi >= f_end_j: break
        SA.set_fcurve_interp(sp, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
        SA.keyframe_visibility(sp, [(f_j3, f_end_j)], total_frames=C.TOTAL_FRAMES)
        drops.append(sp)
    return drops


def _build_wet_bench_and_sand_puddles(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Organic feathered damp glossy wet-wood & darkened wet-sand patches (ZERO white hail dots!)."""
    puddles = []
    specs = (
        ("Env_WetWood_TopJ12", (0.08, -0.01, C.Z_TOP_SHELF + 0.0010), (0.24, 0.105), 582, 760, "wet_wood"),
        ("Env_WetWood_BotJ12", (0.14, -0.03, C.Z_BOT_SHELF + 0.0010), (0.24, 0.102), 480, 760, "wet_wood"),
        ("Env_WetWood_BotJ35", (0.52, -0.03, C.Z_BOT_SHELF + 0.0010), (0.34, 0.102), 925, 1340, "wet_wood"),
        ("Env_WetPuddle_DesertJ12", (0.04, -0.14, C.Z_GROUND + 0.0022), (0.44, 0.34), 630, 1120, "wet_puddle"),
        ("Env_WetPuddle_DesertMid", (0.42, -0.16, C.Z_GROUND + 0.0022), (0.40, 0.28), 860, 1340, "wet_puddle"),
        ("Env_WetPuddle_SplatterA", (-0.18, -0.30, C.Z_GROUND + 0.0022), (0.20, 0.16), 650, 980, "wet_puddle"),
        ("Env_WetPuddle_SplatterB", (0.68, -0.22, C.Z_GROUND + 0.0022), (0.22, 0.15), 1180, 1380, "wet_puddle"),
    )
    for name, loc, (rx, ry), f_start, f_full, m_key in specs:
        bm, n_seg = bmesh.new(), 36
        c0 = bm.verts.new((0.0, 0.0, 0.0))
        ring = [bm.verts.new((rx * (1.0 + 0.18 * math.sin(6 * math.pi * i / n_seg + rx * 11.0) + 0.08 * math.cos(14 * math.pi * i / n_seg)) * math.cos(2 * math.pi * i / n_seg), ry * (1.0 + 0.18 * math.sin(6 * math.pi * i / n_seg + rx * 11.0) + 0.08 * math.cos(14 * math.pi * i / n_seg)) * math.sin(2 * math.pi * i / n_seg), 0.0)) for i in range(n_seg)]
        for i in range(n_seg): bm.faces.new((c0, ring[i], ring[(i + 1) % n_seg])).smooth = True
        p = _finish(name, bm, mats[m_key], col, parent); p.location = Vector(loc)
        for fi, sc in ((f_start, 0.08), (f_full, 1.0), (C.TOTAL_FRAMES, 1.06)):
            p.scale = (sc, sc, 1.0); p.keyframe_insert("scale", frame=min(C.TOTAL_FRAMES, fi))
        SA.set_fcurve_interp(p, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
        SA.keyframe_visibility(p, [(f_start, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        puddles.append(p)
    return puddles


def build_hero_hydro_splash(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    return {
        "ribbons": _build_organic_liquid_eruption(col, mats, local_roots["vfx"]),
        "droplets": _build_ballistic_water_droplets(col, mats, local_roots["vfx"]),
        "puddles": _build_wet_bench_and_sand_puddles(col, mats, local_roots["stage"]),
    }
